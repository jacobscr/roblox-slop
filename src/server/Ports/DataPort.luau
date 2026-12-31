--!strict
-- The only door to player data. LihFolk PlayerData does session lock, retries, autosave and shutdown.
-- get() returns nil until the real profile is loaded; there is never a substitute profile.
-- Change the profile table without yielding, then call changed(player, key): it marks the profile for
-- saving and sends that key to its owner (once per frame, however often it changed).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Shared = ReplicatedStorage:WaitForChild("StarPals"):WaitForChild("Shared")
local Economy = require(Shared:WaitForChild("Config"):WaitForChild("Economy"))
local Sites = require(Shared:WaitForChild("Config"):WaitForChild("Sites"))
local Types = require(Shared:WaitForChild("Types"))
local Signal = require(ReplicatedStorage:WaitForChild("LihFolk"):WaitForChild("Signal"))
local PlayerData = require(ServerStorage:WaitForChild("LihFolk"):WaitForChild("PlayerData"))
local NetPort = require(script.Parent:WaitForChild("NetPort"))

type Profile = Types.Profile

local STORE_NAME = "StarPals_v1" -- never rename after launch; Studio uses StarPals_v1_STUDIO
local KEY_PREFIX = "User_" -- user id in the key, so Roblox can delete data on request
local VERSION = 1
-- [n] = function(data) turns a version n - 1 profile into version n. Never edit a released step.
local MIGRATIONS: { [number]: PlayerData.Migration } = {}
local OPTIONAL_KEYS = { "activeTreat", "companion" } -- nil in a new profile
local REQUEST_TIMEOUT = 30

local DataPort = {}

DataPort.onLoaded = Signal.new() -- (player, profile)
DataPort.onReleasing = Signal.new() -- (player, profile): last changes, without yielding

function DataPort.newProfile(): Profile
	return {
		version = VERSION,
		stardust = Economy.startStardust,
		gear = { beamer = 0, scanner = 0, pack = 0, rocket = 0 },
		treats = {},
		activeTreat = nil,
		backpack = {},
		companion = nil,
		index = {},
		claimed = {},
		stats = { catches = 0, flees = 0, playtime = 0, sold = 0 },
		tutorial = 0,
		site = Sites.startSite,
		settings = { tapToggle = false, autoCatch = false, leftHanded = false },
		fleeStreak = 0,
		gift = { nextAt = Economy.gift.interval, day = 0, count = 0 },
		quests = { day = 0, list = {} },
	}
end

local keys: { [string]: boolean } = {}
for _, key in OPTIONAL_KEYS do
	keys[key] = true
end
for key in DataPort.newProfile() :: any do
	keys[key] = true
end

local started = false
local synced: { [Player]: boolean } = {} -- the client holds a full copy
local pending: { [Player]: { [string]: boolean } } = {}
local conditionsSource: (() -> Types.ConditionsState)? = nil

local function flush(player: Player)
	local changed = pending[player]
	pending[player] = nil
	local profile = DataPort.get(player)
	if not changed or not profile or not synced[player] then
		return
	end
	for key in changed do
		NetPort.fire(player, "Data.Sync", key, (profile :: any)[key])
	end
end

function DataPort.get(player: Player): Profile?
	local record = PlayerData.Get(player)
	return if record then (record.Data :: any) :: Profile else nil
end

-- Yields. nil after a failed load, a leave or the timeout.
function DataPort.waitFor(player: Player, timeout: number): Profile?
	local record = PlayerData.WaitForProfile(player, timeout)
	return if record then (record.Data :: any) :: Profile else nil
end

function DataPort.changed(player: Player, key: string)
	assert(keys[key], `DataPort.changed: unknown profile key '{key}'`)
	local record = PlayerData.Get(player)
	if not record then
		return
	end
	PlayerData.MarkDirty(record)
	if not synced[player] then
		return -- the client gets everything with Data.Request
	end
	local list = pending[player]
	if list then
		list[key] = true
	else
		pending[player] = { [key] = true }
		task.defer(flush, player)
	end
end

-- ConditionService sets this, so that Data.Request can answer with day, night and weather.
function DataPort.setConditionsSource(source: () -> Types.ConditionsState)
	conditionsSource = source
end

-- Call once, after every service has connected to onLoaded and onReleasing.
function DataPort.start()
	assert(not started, "DataPort.start called twice")
	started = true

	PlayerData.Configure({
		storeName = STORE_NAME,
		schemaVersion = VERSION,
		migrations = MIGRATIONS,
		keyPrefix = KEY_PREFIX,
	})
	for key in DataPort.newProfile() :: any do
		PlayerData.RegisterSlice(key, function(): any
			return (DataPort.newProfile() :: any)[key]
		end)
	end

	PlayerData.Loaded:Connect(function(player: Player, record: PlayerData.Profile)
		record.Data.version = VERSION
		DataPort.onLoaded:Fire(player, record.Data)
	end)
	PlayerData.Releasing:Connect(function(player: Player, record: PlayerData.Profile)
		DataPort.onReleasing:Fire(player, record.Data)
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		synced[player] = nil
		pending[player] = nil
	end)

	NetPort.on("Data.Request", function(player: Player): any
		local profile = DataPort.waitFor(player, REQUEST_TIMEOUT)
		if not profile then
			return { ok = false, error = "loading" }
		end
		synced[player] = true
		pending[player] = nil -- already part of this answer
		return { ok = true, profile = profile, conditions = if conditionsSource then conditionsSource() else nil }
	end)

	PlayerData.Start()
end

return DataPort
