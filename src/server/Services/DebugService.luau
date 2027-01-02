--!strict
-- Studio only. Creates ServerStorage.StarPalsDebug (BindableFunction) so a test script can set up
-- situations: Invoke(action, player, ...). Never exists in a live server and never reaches clients.
-- Actions are listed in docs/test-plan-server.md.

local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Hazards = require(Shared.Config.Hazards)
local Defaults = require(Shared.Logic.Defaults)
local CatchService = require(script.Parent.CatchService)
local ConditionService = require(script.Parent.ConditionService)
local GroundService = require(script.Parent.GroundService)
local HazardService = require(script.Parent.HazardService)
local MeteorService = require(script.Parent.MeteorService)
local ProfileOps = require(script.Parent.ProfileOps)
local ShardService = require(script.Parent.ShardService)
local SightingService = require(script.Parent.SightingService)
local WorldMap = require(script.Parent.WorldMap)

local DebugService = {}

local actions: { [string]: (Player, any, ...any) -> any } = {
	get = function(_player: Player, profile: any): any
		return profile
	end,
	-- set, key, value: replaces one top-level key
	set = function(player: Player, profile: any, key: any, value: any): any
		profile[key] = value
		ProfileOps.changed(player, key)
		return true
	end,
	-- gear, line, level
	gear = function(player: Player, profile: any, line: any, level: any): any
		profile.gear[line] = level
		ProfileOps.changed(player, "gear")
		return true
	end,
	-- fill, count, alienId?: puts plain aliens into the backpack, ignoring the limit
	fill = function(player: Player, profile: any, count: any, alienId: any): any
		for _ = 1, count do
			table.insert(profile.backpack, {
				u = HttpService:GenerateGUID(false),
				a = alienId or "tuftle",
				z = "normal",
				t = os.time(),
			})
		end
		ProfileOps.changed(player, "backpack")
		return #profile.backpack
	end,
	-- next, alienId, size?, shiny?, variant?: what the next lure brings
	next = function(player: Player, _profile: any, alienId: any, size: any, shiny: any, variant: any): any
		CatchService.forceNext(player, alienId, size, shiny, variant)
		return true
	end,
	-- sighting, alienId?: starts one at the player's site now
	sighting = function(_player: Player, profile: any, alienId: any): any
		return SightingService.force(profile.site, alienId)
	end,
	-- trace: the cover moves near the player, in the nearest ground
	trace = function(player: Player, profile: any): any
		return GroundService.force(player, profile.site)
	end,
	-- grounds: what the server read from the tagged parts
	grounds = function(_player: Player, profile: any): any
		return WorldMap.grounds(profile.site)
	end,
	-- meteor: a shower at the player's site, first impact after the normal warning
	meteor = function(_player: Player, profile: any): any
		return MeteorService.force(profile.site)
	end,
	-- storm, seconds?: turns the clock so that the storm of the player's site begins in that many seconds (default 5)
	storm = function(_player: Player, profile: any, seconds: any): any
		local storm = Hazards.stormAt(profile.site, ConditionService.now())
		if storm == nil then
			return false
		end
		local offset = Workspace:GetAttribute("SP_DebugTimeOffset")
		Workspace:SetAttribute("SP_DebugTimeOffset", (if type(offset) == "number" then offset else 0) + storm.nextIn - (seconds or 5))
		return true
	end,
	-- hazard: the meters of the player
	hazard = function(player: Player, _profile: any): any
		return HazardService.getMeters(player)
	end,
	-- cluster, count?: star shards in front of the player
	cluster = function(player: Player, profile: any, count: any): any
		local character = player.Character
		if character == nil then
			return 0
		end
		local place = character:GetPivot() * Vector3.new(0, 0, -14)
		return ShardService.spawnCluster(profile.site, place, count or 8)
	end,
	-- resync: sends the shards and capsules of the site again
	resync = function(player: Player, _profile: any): any
		ShardService.sync(player)
		return true
	end,
	-- gift: makes the next gift ready
	gift = function(player: Player, profile: any): any
		profile.gift.nextAt = profile.stats.playtime
		ProfileOps.changed(player, "gift")
		return true
	end,
	-- reset: a brand-new profile in the same table; the character stays where it is
	reset = function(player: Player, profile: any): any
		table.clear(profile)
		Defaults.fill(profile)
		for key in profile do
			ProfileOps.changed(player, key)
		end
		ProfileOps.changed(player, "activeTreat") -- nil now, so the loop above misses them
		ProfileOps.changed(player, "companion")
		return true
	end,
}

function DebugService.start()
	if not RunService:IsStudio() then
		return
	end
	local bindable = Instance.new("BindableFunction")
	bindable.Name = "StarPalsDebug"
	bindable.OnInvoke = function(action: any, player: any, ...: any): any
		local run = actions[action]
		local profile = if typeof(player) == "Instance" and player:IsA("Player") then ProfileOps.get(player) else nil
		if run == nil or profile == nil then
			return nil
		end
		return run(player, profile, ...)
	end
	bindable.Parent = ServerStorage
end

return table.freeze(DebugService)
