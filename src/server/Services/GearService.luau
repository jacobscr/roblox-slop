--!strict
-- Tools and treats. Shows every player's tool levels to all clients through player attributes.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Gear = require(Shared.Config.Gear)
local Treats = require(Shared.Config.Treats)
local Stats = require(Shared.Logic.Stats)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local ProfileOps = require(script.Parent.ProfileOps)
local WorldMap = require(script.Parent.WorldMap)

local DOUBLE_TAP = 0.4 -- seconds; a double tap must not buy two tiers
local MAX_TREATS_PER_BUY = 99

local ATTRIBUTES: { [string]: string } = {
	beamer = "BeamerLevel",
	scanner = "ScannerLevel",
	pack = "PackLevel",
	suit = "SuitLevel",
	rocket = "RocketLevel",
}

local GearService = {}

local bought: Signal.Signal<Player, string, number> = Signal.new() -- line id, new level
local siteUnlocked: Signal.Signal<Player, string> = Signal.new() -- site id
GearService.bought = bought
GearService.siteUnlocked = siteUnlocked

local lastBuy: { [Player]: number } = {}

local function show(player: Player, profile: Types.Profile)
	for lineId, attribute in ATTRIBUTES do
		player:SetAttribute(attribute, Stats.level(profile.gear, lineId))
	end
end

local function buyGear(player: Player, lineId: unknown): any
	if type(lineId) ~= "string" or Gear.byId[lineId] == nil then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if not WorldMap.isAtKiosk(player, WorldMap.placeOf(player, profile), true) then
		return { ok = false, error = "far" }
	end
	if os.clock() - (lastBuy[player] or -math.huge) < DOUBLE_TAP then
		return { ok = false, error = "rate" }
	end
	local tier = Stats.nextTier(profile.gear, lineId)
	if tier == nil then
		return { ok = false, error = "maxed" }
	end
	if not ProfileOps.trySpend(player, profile, tier.price) then
		return { ok = false, error = "poor" }
	end
	lastBuy[player] = os.clock();
	(profile.gear :: any)[lineId] = tier.tier
	ProfileOps.changed(player, "gear")
	show(player, profile)

	bought:Fire(player, lineId, tier.tier)
	if tier.site then
		siteUnlocked:Fire(player, tier.site)
	end
	return { ok = true, line = lineId, level = tier.tier, stardust = profile.stardust, site = tier.site }
end

local function buyTreat(player: Player, treatId: unknown, count: unknown): any
	if type(treatId) ~= "string" or type(count) ~= "number" then
		return { ok = false, error = "invalid" }
	end
	local treat = Treats.byId[treatId]
	-- The range check also rejects NaN.
	if treat == nil or not (count >= 1 and count <= MAX_TREATS_PER_BUY) or count % 1 ~= 0 then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if not WorldMap.isAtKiosk(player, WorldMap.placeOf(player, profile), true) then
		return { ok = false, error = "far" }
	end
	if not ProfileOps.trySpend(player, profile, treat.price * count) then
		return { ok = false, error = "poor" }
	end
	ProfileOps.addTreat(player, profile, treatId, count)
	return { ok = true, id = treatId, count = profile.treats[treatId], stardust = profile.stardust }
end

local function useTreat(player: Player, treatId: unknown): any
	if treatId ~= nil and (type(treatId) ~= "string" or Treats.byId[treatId] == nil) then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	local id: string? = treatId :: any
	if id and (profile.treats[id] or 0) < 1 then
		return { ok = false, error = "none" }
	end
	if profile.activeTreat ~= id then
		profile.activeTreat = id
		ProfileOps.changed(player, "activeTreat")
	end
	return { ok = true, id = id }
end

function GearService.init()
	ProfileOps.ready:Connect(show)
	Players.PlayerRemoving:Connect(function(player: Player)
		lastBuy[player] = nil
	end)
end

function GearService.start()
	NetPort.on("Gear.Buy", buyGear)
	NetPort.on("Treat.Buy", buyTreat)
	NetPort.on("Treat.Use", useTreat)
end

return table.freeze(GearService)
