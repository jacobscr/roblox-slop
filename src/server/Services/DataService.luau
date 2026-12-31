--!strict
-- Answers the client's first question (whole profile + sky) and stores settings.
-- Its start() is what lets players in, so Main starts it last.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Economy = require(Shared.Config.Economy)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local ConditionService = require(script.Parent.ConditionService)
local ProfileOps = require(script.Parent.ProfileOps)

local LOAD_TIMEOUT = 20
-- Settings without a rule; autoCatch has one.
local FREE_SETTINGS: { [string]: boolean } = { tapToggle = true, leftHanded = true, music = true, sounds = true, calm = true }

local DataService = {}

local requested: Signal.Signal<Player> = Signal.new() -- the client is up and listening
DataService.requested = requested

-- Yields until the profile is there.
local function request(player: Player): any
	local profile = ProfileOps.get(player) or ProfileOps.waitFor(player, LOAD_TIMEOUT)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	task.defer(function()
		requested:Fire(player)
	end)
	return { ok = true, profile = profile, conditions = ConditionService.getState() }
end

local function setSetting(player: Player, key: unknown, value: unknown)
	local profile = ProfileOps.get(player)
	if profile == nil or type(value) ~= "boolean" then
		return
	end
	if type(key) == "string" and FREE_SETTINGS[key] then
		(profile.settings :: any)[key] = value
	elseif key == "autoCatch" then
		-- Turning it on needs the unlock; a refused request is answered with the old value.
		profile.settings.autoCatch = value and profile.stats.catches >= Economy.autoCatch.totalCatches
	else
		return
	end
	ProfileOps.changed(player, "settings")
end

function DataService.start()
	NetPort.on("Data.Request", request)
	NetPort.on("Settings.Set", setSetting)
	ProfileOps.start()
end

return table.freeze(DataService)
