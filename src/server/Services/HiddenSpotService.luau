--!strict
-- Hidden catch spots: more luck while catching there, and a reward with a stamp for the first visit.
-- A spot is hidden when its zone (or the model around it) has the attribute Hidden = true, or when its
-- entry in Config/Sites has hidden = true. The server measures the distance itself; there is no remote from
-- the client. Needs CatchService.addRule and Profile.stamps (docs/integration/world-events.md).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Sites = require(Shared.Config.Sites)
local WorldEvents = require(Shared.Config.WorldEvents)
local Net = require(Shared.Net)
local Sighting = require(Shared.Logic.Sighting)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)
local ProfileOps = require(script.Parent.ProfileOps)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

local CONFIG = WorldEvents.hidden
local REMOTE = "Hidden.Found"

local HiddenSpotService = {}

local discoveredSignal: Signal.Signal<Player, string> = Signal.new() -- spot id
HiddenSpotService.discovered = discoveredSignal

local warned = false

function HiddenSpotService.isHidden(spotId: string): boolean
	local spot = Sites.spots.byId[spotId]
	if spot == nil then
		return false
	end
	if (spot :: any).hidden == true then
		return true
	end
	local zone = WorldMap.zone(spotId)
	if zone == nil then
		return false
	end
	local parent = zone.Parent
	return zone:GetAttribute(CONFIG.attribute) == true
		or (parent ~= nil and parent:GetAttribute(CONFIG.attribute) == true)
end

-- Closer than for catching: inside the ring and on its level.
local function isInside(player: Player, spotId: string): boolean
	local root = WorldMap.root(player)
	local zone = WorldMap.zone(spotId)
	if root == nil or zone == nil then
		return false
	end
	local radius = zone:GetAttribute("Radius")
	local reach = if type(radius) == "number" and radius > 0 then radius else math.max(zone.Size.X, zone.Size.Z) / 2
	local offset = root.Position - zone.Position
	return Vector2.new(offset.X, offset.Z).Magnitude <= reach and math.abs(offset.Y) <= CONFIG.height
end

-- Hidden spots of a site: ids in the order of Config/Sites.
local function hiddenSpots(siteId: string): { string }
	local list: { string } = {}
	for _, spot in Sites.spots.list do
		if spot.site == siteId and HiddenSpotService.isHidden(spot.id) then
			table.insert(list, spot.id)
		end
	end
	return list
end

-- Checks and pays without yielding, and Sighting.discover sets the stamp before anything is paid.
local function visit(player: Player, profile: Types.Profile, spots: { string })
	local stamps: { [string]: boolean }? = (profile :: any).stamps
	if stamps == nil then
		if not warned then
			warned = true
			warn("[StarPals] HiddenSpotService: Profile.stamps is missing, see docs/integration/world-events.md")
		end
		return
	end
	for _, spotId in spots do
		if not stamps[spotId] and isInside(player, spotId) and Sighting.discover(stamps, spotId) then
			ProfileOps.changed(player, "stamps")
			local amount = Sighting.discoveryReward(profile.site)
			ProfileOps.addStardust(player, profile, amount)
			local found = 0
			for _, id in spots do
				if stamps[id] then
					found += 1
				end
			end
			NetPort.fire(player, REMOTE, { spot = spotId, amount = amount, found = found, total = #spots })
			discoveredSignal:Fire(player, spotId)
		end
	end
end

local function step()
	local bySite: { [string]: { string } } = {}
	for _, player in Players:GetPlayers() do
		local profile = ProfileOps.get(player)
		if profile == nil or TravelService.isFlying(player) then
			continue
		end
		local spots = bySite[profile.site]
		if spots == nil then
			spots = hiddenSpots(profile.site)
			bySite[profile.site] = spots
		end
		visit(player, profile, spots)
	end
end

-- How many hidden spots of a site this player has found.
function HiddenSpotService.countFound(profile: Types.Profile, siteId: string): number
	local stamps: { [string]: boolean } = (profile :: any).stamps or {}
	local count = 0
	for _, spotId in hiddenSpots(siteId) do
		if stamps[spotId] then
			count += 1
		end
	end
	return count
end

-- Residents have tasks like "find a hidden spot". Optional: hidden spots work without them.
local function connectResidents()
	local module = script.Parent:FindFirstChild("ResidentService")
	if module == nil or not module:IsA("ModuleScript") then
		return
	end
	local good, service = pcall(function(): any
		return (require :: any)(module)
	end)
	if not good or type(service) ~= "table" then
		return
	end
	if type(service.setDiscoveredCount) == "function" then
		service.setDiscoveredCount(HiddenSpotService.countFound)
	end
	if type(service.onSpotDiscovered) == "function" then
		discoveredSignal:Connect(function(player: Player, spotId: string)
			service.onSpotDiscovered(player, Sites.spots.byId[spotId].site, spotId)
		end)
	end
end

function HiddenSpotService.init()
	connectResidents()
	local addRule = (CatchService :: any).addRule
	assert(type(addRule) == "function", "CatchService.addRule is missing, see docs/integration/world-events.md")
	addRule({
		luck = function(_player: Player, spotId: string): number
			return if HiddenSpotService.isHidden(spotId) then CONFIG.luck else 0
		end,
	})
end

function HiddenSpotService.start()
	assert(Net.byName[REMOTE], "Shared/Net does not know " .. REMOTE)
	task.spawn(function()
		while true do
			task.wait(CONFIG.pollEvery)
			local good, problem = pcall(step)
			if not good then
				warn("[StarPals] HiddenSpotService step failed: " .. tostring(problem))
			end
		end
	end)
end

return table.freeze(HiddenSpotService)
