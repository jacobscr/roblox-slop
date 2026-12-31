--!strict
-- Pip's tutorial, without visuals: which step is on, where the arrow should point, and telling the server
-- when the player has arrived. Steps: 1 walk to the spot, 2 lure, 3 hold, 4 sell, 5 buy, 6 done, 0 hidden.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Gear = require(Shared.Config.Gear)
local Sites = require(Shared.Config.Sites)
local Stats = require(Shared.Logic.Stats)
local Value = require(Shared.Logic.Value)

local Net = require(script.Parent.Parent.Net) :: any
local State = require(script.Parent.Parent.State)
local SpotController = require(script.Parent.SpotController)

export type Target = { kind: "spot" | "kiosk", id: string, position: Vector3 }

local STEP_WALK = 1
local STEP_HOLD = 3
local STEP_SELL = 4
local STEP_BUY = 5
local STEP_DONE = 6
local POLL_SECONDS = 0.3
local REPORT_EVERY = 1.5 -- repeat, in case the server measured the distance a moment too early

local localPlayer = Players.LocalPlayer

local GuideController = {}

-- step 0 = hide everything. The text is Strings "guide.<step>".
GuideController.stepChanged = Signal.new() :: Signal.Signal<number>
-- nil = no arrow. Fires when another target is chosen or it appears after streaming.
GuideController.targetChanged = Signal.new() :: Signal.Signal<Target?>

local started = false
local step = 0
local target: Target? = nil
local lastReport = 0

local function isActive(): boolean
	return step >= STEP_WALK and step <= STEP_BUY
end

local function rootPosition(): Vector3?
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root.Position else nil
end

-- The first spot of the site for newcomers, the nearest one everywhere else.
local function spotTarget(siteId: string): Target?
	local site = Sites.byId[siteId]
	local position = rootPosition()
	if site == nil then
		return nil
	end
	local best: Target? = nil
	local bestDistance = math.huge
	for _, spotId in site.spots do
		local anchor = SpotController.getAnchor(spotId)
		if anchor then
			local distance = if position then (anchor.Position - position).Magnitude else 0
			if spotId == Sites.startSpot then
				distance = -1
			end
			if distance < bestDistance then
				best = { kind = "spot", id = spotId, position = anchor.Position }
				bestDistance = distance
			end
		end
	end
	return best
end

local function kioskTarget(siteId: string): Target?
	local world = workspace:FindFirstChild("World")
	local site = world and world:FindFirstChild(siteId)
	local kiosk = site and site:FindFirstChild("Kiosk")
	if kiosk and kiosk:IsA("PVInstance") and kiosk:FindFirstChildWhichIsA("BasePart", true) then
		return { kind = "kiosk", id = siteId, position = kiosk:GetPivot().Position }
	end
	return nil
end

-- What step 5 needs next: buy a tool, sell first, or catch more because even that is not enough.
local function buyTextKey(): string
	local cheapest = math.huge
	for _, line in Gear.list do
		local tier = Stats.nextTier(State.getGear(), line.id)
		if tier then
			cheapest = math.min(cheapest, tier.price)
		end
	end
	local profile = State.getProfile()
	if profile == nil or profile.stardust >= cheapest then
		return "guide.5"
	elseif profile.stardust + Value.total(profile.backpack) >= cheapest or State.isBackpackFull() then
		return "guide.4"
	end
	return "guide.more"
end

local function chooseTarget(): Target?
	local siteId = State.getSite()
	if step >= STEP_WALK and step <= STEP_HOLD then
		return spotTarget(siteId)
	elseif step == STEP_BUY and buyTextKey() == "guide.more" then
		return spotTarget(siteId)
	elseif step == STEP_SELL or step == STEP_BUY then
		return kioskTarget(siteId)
	end
	return nil
end

local function refreshTarget()
	local new = chooseTarget()
	local old = target
	local same = (new == nil and old == nil)
		or (new ~= nil and old ~= nil and new.kind == old.kind and new.id == old.id and new.position == old.position)
	if same then
		return
	end
	target = new
	GuideController.targetChanged:Fire(new)
end

local function reportArrival()
	if step ~= STEP_WALK or SpotController.getCurrent() == nil then
		return
	end
	local now = os.clock()
	if now - lastReport < REPORT_EVERY then
		return
	end
	lastReport = now
	Net.fire("Guide.Reached", STEP_WALK)
end

local polling = false
local function poll()
	if polling then
		return
	end
	polling = true
	while isActive() do
		refreshTarget()
		reportArrival()
		task.wait(POLL_SECONDS)
	end
	polling = false
end

local function setStep(new: number)
	if step == new then
		return
	end
	step = new
	lastReport = 0
	GuideController.stepChanged:Fire(new)
	refreshTarget()
	if isActive() then
		task.spawn(poll)
	end
end

function GuideController.getStep(): number
	return step
end

-- Strings key for Pip's bubble. In step 5 it changes with the player's money, so ask again after State.changed.
function GuideController.getTextKey(): string
	return if step == STEP_BUY and buyTextKey() == "guide.more" then "guide.more" else "guide." .. step
end

function GuideController.isRunning(): boolean
	return isActive()
end

function GuideController.getTarget(): Target?
	return target
end

function GuideController.skip()
	if isActive() then
		Net.fire("Guide.Skip")
		setStep(0) -- gone at once, the server confirms with Guide.Step(0)
	end
end

function GuideController.start()
	if started then
		return
	end
	started = true
	Net.on("Guide.Step", function(value: any)
		if type(value) == "number" then
			setStep(value)
		end
	end)
	SpotController.spotEntered:Connect(reportArrival)
	-- The profile holds the step too, in case Guide.Step was sent before we listened.
	State.changed:Connect(function(key: string)
		if key ~= "profile" then
			return
		end
		local saved = State.getTutorialStep()
		if saved >= STEP_WALK and saved < STEP_DONE then
			setStep(saved)
		end
	end)
end

return GuideController
