--!strict
-- Hidden catch spots on the client: which spots are hidden, which ones this player has found, the fanfare for
-- a discovery, and the luck shown for them. Marks in the world (tag HiddenMark, attribute SpotId) stay
-- invisible until the player has found the spot. The server decides what is found.
--
-- For the UI: isHidden(spotId), isDiscovered(spotId), shouldMark(spotId), discovered(info), attachBanner().

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Sites = require(Shared.Config.Sites)
local WorldEvents = require(Shared.Config.WorldEvents)
local Signs = require(Shared.Logic.Signs)

local Net = require(script.Parent.Parent.Net) :: any
local State = require(script.Parent.Parent.State)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local AudioController = require(script.Parent.AudioController)

export type Discovery = { spot: string, name: string, amount: number, found: number, total: number }

local CONFIG = WorldEvents.hidden
local SPOT_TAG = "CatchSpot"
local SPARKS = 16

local localPlayer = Players.LocalPlayer :: Player

local HiddenSpotController = {}

local discovered: Signal.Signal<Discovery> = Signal.new()
HiddenSpotController.discovered = discovered

local started = false
local bannerAttached = false
local seenHidden: { [string]: boolean } = {} -- learned from the world; stays after streaming out
local emitter: ParticleEmitter? = nil
local emitterPart: Part? = nil

function HiddenSpotController.isHidden(spotId: string): boolean
	local spot = Sites.spots.byId[spotId]
	return seenHidden[spotId] == true or (spot ~= nil and (spot :: any).hidden == true)
end

function HiddenSpotController.isDiscovered(spotId: string): boolean
	local profile = State.getProfile()
	local stamps: { [string]: boolean }? = if profile then (profile :: any).stamps else nil
	return stamps ~= nil and stamps[spotId] == true
end

-- A sign stone may have told of it before it was visited.
local function isTold(spotId: string): boolean
	local profile = State.getProfile()
	return profile ~= nil and Signs.isTold(profile.stones, spotId)
end

-- May signs, maps and the guide show this spot?
function HiddenSpotController.shouldMark(spotId: string): boolean
	return not HiddenSpotController.isHidden(spotId) or HiddenSpotController.isDiscovered(spotId) or isTold(spotId)
end

-- Marks in the world -----------------------------------------------------------

local function applyMark(instance: Instance)
	local spotId = instance:GetAttribute("SpotId")
	if type(spotId) ~= "string" then
		return
	end
	local visible = HiddenSpotController.isDiscovered(spotId)
	if instance:IsA("BasePart") or instance:IsA("Decal") then
		(instance :: any).LocalTransparencyModifier = if visible then 0 else 1
		-- MarkSolid = true: something to stand on, for this player only once the spot is found.
		if instance:IsA("BasePart") and instance:GetAttribute("MarkSolid") == true then
			instance.CanCollide = visible
		end
		-- The text on a hidden sign would float in the air without its plate.
		for _, child in instance:GetChildren() do
			if child:IsA("SurfaceGui") then
				child.Enabled = visible
			end
		end
	elseif
		instance:IsA("LayerCollector")
		or instance:IsA("Beam")
		or instance:IsA("ParticleEmitter")
		or instance:IsA("Light")
		or instance:IsA("ProximityPrompt")
	then
		(instance :: any).Enabled = visible
	end
end

local function applyAllMarks()
	for _, instance in CollectionService:GetTagged(CONFIG.markTag) do
		applyMark(instance)
	end
end

-- Hidden zones -------------------------------------------------------------------

local function register(instance: Instance)
	local zone: Instance? = if instance:IsA("BasePart") then instance else instance:FindFirstChild("Zone")
	if zone == nil then
		return
	end
	local parent = zone.Parent
	local hidden = zone:GetAttribute(CONFIG.attribute) == true
		or (parent ~= nil and parent:GetAttribute(CONFIG.attribute) == true)
	local spotId = instance:GetAttribute("SpotId") or zone:GetAttribute("SpotId")
	if hidden and type(spotId) == "string" and not seenHidden[spotId] then
		seenHidden[spotId] = true
		local refresh = (State :: any).refreshOdds
		if type(refresh) == "function" then
			refresh()
		end
	end
end

-- Discovery ------------------------------------------------------------------------

local function sparkle()
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root == nil or not root:IsA("BasePart") then
		return
	end
	local part, sparks = emitterPart, emitter
	if part == nil or sparks == nil then
		local created = Fx.carrier("DiscoveryPoint")
		local made = Fx.emitter("Discovery", created, {
			texture = nil,
			size = 0.8,
			lifetime = 1.1,
			speed = 15,
			gravity = 9,
			glow = 1,
			fade = 0,
		})
		emitterPart, emitter = created, made
		part, sparks = created, made
	end
	(part :: Part).Position = root.Position;
	(sparks :: ParticleEmitter):Emit(if Motion.isReduced() then SPARKS / 2 else SPARKS)
end

local function onFound(message: any)
	if type(message) ~= "table" or type(message.spot) ~= "string" then
		return
	end
	local spot = Sites.spots.byId[message.spot]
	if spot == nil then
		return
	end
	local info: Discovery = {
		spot = spot.id,
		name = spot.name,
		amount = if type(message.amount) == "number" then message.amount else 0,
		found = if type(message.found) == "number" then message.found else 1,
		total = if type(message.total) == "number" then message.total else 1,
	}
	sparkle()
	AudioController.play("catch.new")
	AudioController.haptic("success")
	if not bannerAttached then
		State.showToast("success", "hidden.found", { name = info.name, amount = info.amount })
	end
	discovered:Fire(info)
end

-- The UI layer calls this once when it shows its own fanfare; then the plain toast stays away.
function HiddenSpotController.attachBanner()
	bannerAttached = true
end

function HiddenSpotController.start()
	if started then
		return
	end
	started = true
	Net.on("Hidden.Found", onFound)

	local addRule = (State :: any).addRule
	if type(addRule) == "function" then
		addRule({
			luck = function(spotId: string): number
				return if HiddenSpotController.isHidden(spotId) then CONFIG.luck else 0
			end,
		})
	else
		warn("[StarPals] State.addRule is missing, hidden spots show too little luck")
	end

	CollectionService:GetInstanceAddedSignal(SPOT_TAG):Connect(register)
	for _, instance in CollectionService:GetTagged(SPOT_TAG) do
		register(instance)
	end
	CollectionService:GetInstanceAddedSignal(CONFIG.markTag):Connect(applyMark)
	applyAllMarks()
	State.changed:Connect(function(key: string)
		if key == "stamps" or key == "profile" then
			applyAllMarks()
		end
	end)
end

return HiddenSpotController
