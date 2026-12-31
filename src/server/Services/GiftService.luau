--!strict
-- Counts play time and hands out a gift every Economy.gift.interval seconds of it.
-- Gifts do not pile up: the next countdown starts when the last gift is claimed.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Economy = require(Shared.Config.Economy)
local Stats = require(Shared.Logic.Stats)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local ProfileOps = require(script.Parent.ProfileOps)

local SECONDS_PER_DAY = 86400
local SYNC_EVERY = 60 -- seconds; clients count on by themselves in between

local GiftService = {}

local countedTo: { [Player]: number } = {} -- os.clock up to which play time is booked
local syncedAt: { [Player]: number } = {}

-- Books whole seconds of play time.
local function count(player: Player, profile: Types.Profile)
	local from = countedTo[player]
	if from == nil then
		return
	end
	local seconds = math.floor(os.clock() - from)
	if seconds < 1 then
		return
	end
	countedTo[player] = from + seconds
	local wasReady = profile.stats.playtime >= profile.gift.nextAt
	profile.stats.playtime += seconds
	local isReady = profile.stats.playtime >= profile.gift.nextAt
	if isReady ~= wasReady or os.clock() - (syncedAt[player] or 0) >= SYNC_EVERY then
		syncedAt[player] = os.clock()
		ProfileOps.changed(player, "stats")
	end
end

local function claim(player: Player): any
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	count(player, profile)
	local left = profile.gift.nextAt - profile.stats.playtime
	if left > 0 then
		return { ok = false, error = "locked", left = left }
	end

	local list = Economy.gift.list
	local reward = list[profile.gift.count % #list + 1]
	profile.gift.count += 1
	profile.gift.day = math.floor(os.time() / SECONDS_PER_DAY)
	profile.gift.nextAt = profile.stats.playtime + Economy.gift.interval
	ProfileOps.changed(player, "gift")
	ProfileOps.changed(player, "stats")
	local amount = reward.stardust * Economy.rocketMult[Stats.of(profile.gear, nil).rocketTier + 1]
	ProfileOps.addStardust(player, profile, amount)
	if reward.treat and reward.count > 0 then
		ProfileOps.addTreat(player, profile, reward.treat, reward.count)
	end
	return {
		ok = true,
		amount = amount,
		treat = reward.treat,
		count = reward.count,
		left = Economy.gift.interval,
		stardust = profile.stardust,
	}
end

function GiftService.init()
	ProfileOps.ready:Connect(function(player: Player, _profile: Types.Profile)
		countedTo[player] = os.clock()
		syncedAt[player] = os.clock()
	end)
	ProfileOps.releasing:Connect(function(player: Player, profile: Types.Profile)
		count(player, profile)
		countedTo[player] = nil
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		countedTo[player] = nil
		syncedAt[player] = nil
	end)
end

function GiftService.start()
	NetPort.on("Gift.Claim", claim)
	task.spawn(function()
		while true do
			task.wait(1)
			for _, player in Players:GetPlayers() do
				local profile = ProfileOps.get(player)
				if profile then
					count(player, profile)
				end
			end
		end
	end)
end

return table.freeze(GiftService)
