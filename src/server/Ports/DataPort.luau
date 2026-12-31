--!strict
-- The only door to player data. LihFolk PlayerData does session lock, retries, autosave and shutdown.
-- get() returns nil until the real profile is loaded; there is never a substitute profile.
-- Change the profile table without yielding, then call changed(player, key): it marks the profile for
-- saving and sends that key to its owner (once per frame, however often it changed).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Shared = ReplicatedStorage:WaitForChild("StarPals"):WaitForChild("Shared")
local Defaults = require(Shared:WaitForChild("Logic"):WaitForChild("Defaults"))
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

local DataPort = {}

DataPort.onLoaded = Signal.new() -- (player, profile)
DataPort.onReleasing = Signal.new() -- (player, profile): last changes, without yielding

local keys: { [string]: boolean } = {}
for _, key in OPTIONAL_KEYS do
	keys[key] = true
end
for key in Defaults.profile() :: any do
	keys[key] = true
end

local started = false
local pending: { [Player]: { [string]: boolean } } = {}

local function flush(player: Player)
	local changed = pending[player]
	pending[player] = nil
	local profile = DataPort.get(player)
	if not changed or not profile then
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
	local list = pending[player]
	if list then
		list[key] = true
	else
		pending[player] = { [key] = true }
		task.defer(flush, player)
	end
end

-- Main calls it once. Loading yields, so services that connect in the same frame miss no profile.
function DataPort.start()
	assert(not started, "DataPort.start called twice")
	started = true

	PlayerData.Configure({
		storeName = STORE_NAME,
		schemaVersion = VERSION,
		migrations = MIGRATIONS,
		keyPrefix = KEY_PREFIX,
	})
	for key in Defaults.profile() :: any do
		PlayerData.RegisterSlice(key, function(): any
			return (Defaults.profile() :: any)[key]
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
		pending[player] = nil
	end)

	PlayerData.Start()
end

return DataPort
