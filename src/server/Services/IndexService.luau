--!strict
-- Alien book rewards. Keys: "spot:<spotId>" and "site:<siteId>".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Economy = require(Shared.Config.Economy)
local Index = require(Shared.Logic.Index)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local ProfileOps = require(script.Parent.ProfileOps)

local IndexService = {}

local claimed: Signal.Signal<Player, string> = Signal.new() -- key
IndexService.claimed = claimed

local function rewardFor(key: string): number?
	local kind = string.sub(key, 1, 5)
	local id = string.sub(key, 6)
	if kind == "spot:" then
		return Economy.indexRewards.spots[id]
	elseif kind == "site:" then
		return Economy.indexRewards.sites[id]
	end
	return nil
end

local function claim(player: Player, key: unknown): any
	if type(key) ~= "string" then
		return { ok = false, error = "invalid" }
	end
	local amount = rewardFor(key)
	if amount == nil then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if profile.claimed[key] then
		return { ok = false, error = "claimed" }
	end
	if not Index.isComplete(profile.index, key) then
		return { ok = false, error = "locked" }
	end
	profile.claimed[key] = true
	ProfileOps.changed(player, "claimed")
	ProfileOps.addStardust(player, profile, amount)
	claimed:Fire(player, key)
	return {
		ok = true,
		key = key,
		amount = amount,
		luck = if string.sub(key, 1, 5) == "site:" then Economy.luck.perCompletedSite else 0,
		stardust = profile.stardust,
	}
end

function IndexService.start()
	NetPort.on("Index.Claim", claim)
end

return table.freeze(IndexService)
