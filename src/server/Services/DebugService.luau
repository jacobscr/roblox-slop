--!strict
-- Studio only. Creates ServerStorage.StarPalsDebug (BindableFunction) so a test script can set up
-- situations: Invoke(action, player, ...). Never exists in a live server and never reaches clients.
-- Actions are listed in docs/test-plan-server.md.

local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Defaults = require(Shared.Logic.Defaults)
local CatchService = require(script.Parent.CatchService)
local ProfileOps = require(script.Parent.ProfileOps)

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
