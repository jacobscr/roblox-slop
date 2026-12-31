--!strict
-- Backpack: space, adding and selling. Prices come from Logic/Value only.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Stats = require(Shared.Logic.Stats)
local Value = require(Shared.Logic.Value)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local ProfileOps = require(script.Parent.ProfileOps)
local WorldMap = require(script.Parent.WorldMap)

local InventoryService = {}

local sold: Signal.Signal<Player, number, number> = Signal.new() -- number of aliens, Stardust earned
local companionLost: Signal.Signal<Player> = Signal.new() -- the companion was sold
InventoryService.sold = sold
InventoryService.companionLost = companionLost

function InventoryService.capacity(profile: Types.Profile): number
	return Stats.of(profile.gear, nil).capacity
end

function InventoryService.isFull(profile: Types.Profile): boolean
	return #profile.backpack >= InventoryService.capacity(profile)
end

function InventoryService.find(profile: Types.Profile, u: string): Types.CaughtAlien?
	for _, caught in profile.backpack do
		if caught.u == u then
			return caught
		end
	end
	return nil
end

-- The caller checks isFull first.
function InventoryService.add(player: Player, profile: Types.Profile, caught: Types.CaughtAlien)
	table.insert(profile.backpack, caught)
	ProfileOps.changed(player, "backpack")
end

-- Sells every alien for which `wanted` is true. Does not yield.
local function sellWhere(player: Player, profile: Types.Profile, wanted: (Types.CaughtAlien) -> boolean): any
	local kept: { Types.CaughtAlien } = {}
	local leaving: { Types.CaughtAlien } = {}
	for _, caught in profile.backpack do
		table.insert(if wanted(caught) then leaving else kept, caught)
	end
	if #leaving == 0 then
		return { ok = false, error = "none" }
	end

	local amount = Value.total(leaving)
	local lostCompanion = false
	for _, caught in leaving do
		if caught.u == profile.companion then
			lostCompanion = true
		end
	end
	profile.backpack = kept
	profile.stats.sold += #leaving
	ProfileOps.changed(player, "backpack")
	ProfileOps.changed(player, "stats")
	if lostCompanion then
		profile.companion = nil
		ProfileOps.changed(player, "companion")
	end
	ProfileOps.addStardust(player, profile, amount)

	sold:Fire(player, #leaving, amount)
	if lostCompanion then
		companionLost:Fire(player)
	end
	return { ok = true, sold = #leaving, amount = amount, stardust = profile.stardust }
end

-- Unknown and repeated ids are ignored, so an alien can never be paid twice.
-- The companion is sold only here, when the player picked it.
local function sell(player: Player, uList: unknown): any
	if type(uList) ~= "table" then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if not WorldMap.isAtKiosk(player, WorldMap.placeOf(player, profile)) then
		return { ok = false, error = "far" }
	end
	local list = (uList :: any) :: { unknown }
	if #list == 0 or #list > InventoryService.capacity(profile) then
		return { ok = false, error = "invalid" }
	end
	local chosen: { [string]: boolean } = {}
	for index = 1, #list do
		local u = list[index]
		if type(u) ~= "string" then
			return { ok = false, error = "invalid" }
		end
		chosen[u] = true
	end
	return sellWhere(player, profile, function(caught: Types.CaughtAlien): boolean
		return chosen[caught.u] == true
	end)
end

local function sellAll(player: Player): any
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if not WorldMap.isAtKiosk(player, WorldMap.placeOf(player, profile)) then
		return { ok = false, error = "far" }
	end
	local companion = profile.companion
	return sellWhere(player, profile, function(caught: Types.CaughtAlien): boolean
		return caught.u ~= companion
	end)
end

function InventoryService.start()
	NetPort.on("Inv.Sell", sell)
	NetPort.on("Inv.SellAll", sellAll)
end

return table.freeze(InventoryService)
