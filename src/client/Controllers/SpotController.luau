--!strict
-- Knows every streamed-in catch spot and which one the player stands in.
-- World convention: a part (or model containing a part "Zone") with the CollectionService tag "CatchSpot"
-- and the attribute "SpotId"; optional attribute "Radius"; sibling part "AlienAnchor".
-- Away from all of them GroundController says which large ground a throw would reach; then the current spot is its habitat.
-- Polls a handful of distances a few times per second, nothing runs per frame.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Economy = require(Shared.Config.Economy)
local Sites = require(Shared.Config.Sites)
local WorldEvents = require(Shared.Config.WorldEvents)

local State = require(script.Parent.Parent.State)
local GroundController = require(script.Parent.GroundController)

export type Spot = { id: string, zone: BasePart, radius: number, source: Instance }

local TAG = "CatchSpot"
local POLL_SECONDS = 0.15
local BUDDY_EVERY = 7 -- polls, about once per second
local LEAVE_MARGIN = 4 -- studs; must stay below Economy.catch.spotSlack of the server

local localPlayer = Players.LocalPlayer :: Player

local SpotController = {}

SpotController.spotEntered = Signal.new() :: Signal.Signal<string>
SpotController.spotLeft = Signal.new() :: Signal.Signal<string>

local started = false
local spots: { [string]: Spot } = {}
local current: string? = nil

-- In a rocket FlightController knows the place. id nil = no spot here.
export type Override = { id: string?, anchor: () -> CFrame? }
local override: Override? = nil

local function register(instance: Instance)
	if not instance:IsDescendantOf(workspace) then
		return
	end
	local zone: Instance? = instance
	if not instance:IsA("BasePart") then
		zone = instance:FindFirstChild("Zone")
	end
	if zone == nil or not zone:IsA("BasePart") then
		warn(`[StarPals] {instance:GetFullName()} is tagged {TAG} but has no zone part`)
		return
	end
	local id = instance:GetAttribute("SpotId") or zone:GetAttribute("SpotId")
	if type(id) ~= "string" or Sites.spots.byId[id] == nil then
		warn(`[StarPals] {instance:GetFullName()} has an unknown SpotId: {tostring(id)}`)
		return
	end
	local radius = zone:GetAttribute("Radius") or instance:GetAttribute("Radius")
	if type(radius) ~= "number" then
		-- Same rule as the server (WorldMap): an upright cylinder has its height on X.
		local isCylinder = zone:IsA("Part") and zone.Shape == Enum.PartType.Cylinder
		radius = math.max(if isCylinder then zone.Size.Y else zone.Size.X, zone.Size.Z) / 2
	end
	spots[id] = { id = id, zone = zone, radius = radius :: number, source = instance }
end

local function unregister(instance: Instance)
	for id, spot in spots do
		if spot.source == instance then
			spots[id] = nil
			return
		end
	end
end

local function rootPosition(player: Player): Vector3?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root.Position
	end
	return nil
end

-- Horizontal distance, or math.huge when the height does not fit.
local function distanceTo(spot: Spot, position: Vector3): number
	local delta = position - spot.zone.Position
	if math.abs(delta.Y) > Economy.catch.spotHeight then
		return math.huge
	end
	return math.sqrt(delta.X * delta.X + delta.Z * delta.Z)
end

local function setCurrent(id: string?)
	if current == id then
		return
	end
	local old = current
	current = id
	State.setSpot(id)
	if old then
		SpotController.spotLeft:Fire(old)
	end
	if id then
		SpotController.spotEntered:Fire(id)
	end
end

local function poll()
	if override then
		GroundController.clear()
		setCurrent(override.id)
		return
	end
	local position = rootPosition(localPlayer)
	if position == nil then
		GroundController.clear()
		setCurrent(nil)
		return
	end
	-- A catch in a ground stays where it was thrown, whatever the player looks at or walks past.
	local isHeld, habitat = GroundController.getHeld(position)
	if isHeld then
		setCurrent(habitat)
		return
	end
	if current then
		local spot = spots[current]
		if spot and distanceTo(spot, position) <= spot.radius + LEAVE_MARGIN then
			return -- hysteresis: keep the spot until clearly outside
		end
	end
	local best: string? = nil
	local bestDistance = math.huge
	for id, spot in spots do
		local distance = distanceTo(spot, position)
		if distance <= spot.radius and distance < bestDistance then
			best = id
			bestDistance = distance
		end
	end
	if best then
		GroundController.clear()
		setCurrent(best)
	else
		setCurrent(GroundController.update(position))
	end
end

function SpotController.setOverride(value: Override?)
	override = value
	poll()
end

local function pollBuddy()
	local near = false
	local position = rootPosition(localPlayer)
	if position and current then
		for _, player in Players:GetPlayers() do
			if player ~= localPlayer then
				local other = rootPosition(player)
				if other and (other - position).Magnitude <= Economy.luck.buddyRange then
					near = true
					break
				end
			end
		end
	end
	State.setBuddyNear(near)
end

function SpotController.start()
	if started then
		return
	end
	started = true
	CollectionService:GetInstanceAddedSignal(TAG):Connect(register)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(unregister)
	for _, instance in CollectionService:GetTagged(TAG) do
		register(instance)
	end
	task.spawn(function()
		local count = 0
		while true do
			poll()
			count += 1
			if count >= BUDDY_EVERY then
				count = 0
				pollBuddy()
			end
			task.wait(POLL_SECONDS)
		end
	end)
end

function SpotController.getCurrent(): string?
	return current
end

-- Is this the id of a habitat and not of a single place?
function SpotController.isGround(spotId: string?): boolean
	return spotId ~= nil and Sites.habitats.byId[spotId] ~= nil
end

-- The one place of a guest: never the same alien twice.
function SpotController.isSighting(spotId: string): boolean
	local suffix = WorldEvents.sighting.spotSuffix
	return string.sub(spotId, -#suffix) == suffix
end

function SpotController.getSpot(spotId: string): Spot?
	return spots[spotId]
end

-- Where the alien stands: ground position, facing the arrival path. nil while the spot is streamed out.
-- For a habitat: where the treat of this player lands or has landed, facing the player.
function SpotController.getAnchor(spotId: string): CFrame?
	local flying = override
	if flying and flying.id == spotId then
		return flying.anchor()
	end
	if SpotController.isGround(spotId) then
		return GroundController.getAnchor(spotId)
	end
	local spot = spots[spotId]
	if spot == nil then
		return nil
	end
	local parent = if spot.source:IsA("BasePart") then spot.source.Parent else spot.source
	local anchor = parent and parent:FindFirstChild("AlienAnchor")
	if anchor and anchor:IsA("BasePart") then
		return anchor.CFrame
	end
	-- Without an anchor: the zone centre is 6 studs above the ground (docs/welt/README.md, 6.5).
	return CFrame.new(spot.zone.Position - Vector3.new(0, 6, 0))
end

return SpotController
