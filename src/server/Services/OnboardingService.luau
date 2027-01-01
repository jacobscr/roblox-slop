--!strict
-- Tutorial steps, moved forward by real events only:
-- 1 walk to the spot, 2 lure, 3 hold the beam, 4 sell, 5 buy a tool, 6 done.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Grounds = require(Shared.Config.Grounds)
local Sites = require(Shared.Config.Sites)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)
local DataService = require(script.Parent.DataService)
local GearService = require(script.Parent.GearService)
local InventoryService = require(script.Parent.InventoryService)
local ProfileOps = require(script.Parent.ProfileOps)
local WorldMap = require(script.Parent.WorldMap)

local STEP_WALK, STEP_LURE, STEP_HOLD, STEP_SELL, STEP_BUY, STEP_DONE = 1, 2, 3, 4, 5, 6
local HIDE = 0

local OnboardingService = {}

local function setStep(player: Player, profile: Types.Profile, step: number)
	if profile.tutorial == step then
		return
	end
	profile.tutorial = step
	ProfileOps.changed(player, "tutorial")
	NetPort.fire(player, "Guide.Step", step)
end

-- Moves to `step` if the player is before it.
local function advance(player: Player, step: number)
	local profile = ProfileOps.get(player)
	if profile and profile.tutorial < step then
		setStep(player, profile, step)
	end
end

local function reached(player: Player, step: unknown)
	local profile = ProfileOps.get(player)
	if step ~= STEP_WALK or profile == nil or profile.tutorial ~= STEP_WALK then
		return
	end
	local site = Sites.byId[profile.site]
	if site == nil then
		return
	end
	-- Any spot of the site counts, in case the player walked to the other one.
	for _, spotId in site.spots do
		if WorldMap.isAtSpot(player, spotId) then
			setStep(player, profile, STEP_LURE)
			return
		end
	end
	-- So does any large ground: a newcomer may find the tall grass before the flower patch.
	if WorldMap.isAtGround(player, profile.site, Grounds.reachSlack) then
		setStep(player, profile, STEP_LURE)
	end
end

local function skip(player: Player)
	local profile = ProfileOps.get(player)
	if profile and profile.tutorial < STEP_DONE then
		profile.tutorial = STEP_DONE
		ProfileOps.changed(player, "tutorial")
		NetPort.fire(player, "Guide.Step", HIDE)
	end
end

function OnboardingService.init()
	ProfileOps.ready:Connect(function(player: Player, profile: Types.Profile)
		-- The catch from last time is gone, so lure again.
		if profile.tutorial == STEP_HOLD then
			profile.tutorial = STEP_LURE
			ProfileOps.changed(player, "tutorial")
		end
	end)
	-- The client is listening once it has asked for its data.
	DataService.requested:Connect(function(player: Player)
		local profile = ProfileOps.get(player)
		if profile and profile.tutorial < STEP_DONE then
			NetPort.fire(player, "Guide.Step", profile.tutorial)
		end
	end)
	CatchService.begun:Connect(function(player: Player, _spotId: string)
		advance(player, STEP_HOLD)
	end)
	CatchService.lost:Connect(function(player: Player, _reason: string)
		local profile = ProfileOps.get(player)
		if profile and profile.tutorial == STEP_HOLD then
			setStep(player, profile, STEP_LURE)
		end
	end)
	CatchService.caught:Connect(function(player: Player, _info: CatchService.CaughtInfo)
		advance(player, STEP_SELL)
	end)
	InventoryService.sold:Connect(function(player: Player, _count: number, _amount: number)
		advance(player, STEP_BUY)
	end)
	GearService.bought:Connect(function(player: Player, _lineId: string, _level: number)
		advance(player, STEP_DONE)
	end)
end

function OnboardingService.start()
	NetPort.on("Guide.Reached", reached)
	NetPort.on("Guide.Skip", skip)
end

return table.freeze(OnboardingService)
