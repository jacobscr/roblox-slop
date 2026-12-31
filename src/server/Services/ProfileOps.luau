--!strict
-- The only module that talks to DataPort. Every service reads and changes profiles through it.
-- Rule for callers: after get() do not yield until all checks and changes are done.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Defaults = require(Shared.Logic.Defaults)
local DataPort = require(script.Parent.Parent.Ports.DataPort) :: any

local ProfileOps = {}

-- Fires once per player and session, after the profile is loaded.
local ready: Signal.Signal<Player, Types.Profile> = Signal.new()
-- Last chance to change the profile before it is saved and released.
local releasing: Signal.Signal<Player, Types.Profile> = Signal.new()
ProfileOps.ready = ready
ProfileOps.releasing = releasing

local filled: { [any]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local announced: { [Player]: boolean } = {}
local started = false

local function prepare(profile: any): Types.Profile
	if not filled[profile] then
		Defaults.fill(profile)
		filled[profile] = true
	end
	return profile
end

-- nil while the profile is not loaded. The result is the live table.
function ProfileOps.get(player: Player): Types.Profile?
	local profile = DataPort.get(player)
	if profile == nil then
		return nil
	end
	return prepare(profile)
end

-- Yields.
function ProfileOps.waitFor(player: Player, timeout: number): Types.Profile?
	local profile = DataPort.waitFor(player, timeout)
	if profile == nil then
		return nil
	end
	return prepare(profile)
end

-- Reports a changed top-level key. Never throws: the change itself has already happened.
function ProfileOps.changed(player: Player, key: string)
	local good, problem = pcall(DataPort.changed, player, key)
	if not good then
		warn(`[StarPals] DataPort.changed({player.Name}, {key}) failed: {tostring(problem)}`)
	end
end

local function isAmount(amount: number): boolean
	return amount == amount and amount >= 0 and amount < 2 ^ 53 and amount % 1 == 0
end

function ProfileOps.addStardust(player: Player, profile: Types.Profile, amount: number)
	assert(isAmount(amount), "addStardust: bad amount " .. tostring(amount))
	if amount == 0 then
		return
	end
	profile.stardust += amount
	ProfileOps.changed(player, "stardust")
end

-- Takes the money and returns true, or changes nothing and returns false.
function ProfileOps.trySpend(player: Player, profile: Types.Profile, amount: number): boolean
	assert(isAmount(amount), "trySpend: bad amount " .. tostring(amount))
	if profile.stardust < amount then
		return false
	end
	profile.stardust -= amount
	ProfileOps.changed(player, "stardust")
	return true
end

function ProfileOps.addTreat(player: Player, profile: Types.Profile, treatId: string, count: number)
	profile.treats[treatId] = (profile.treats[treatId] or 0) + count
	ProfileOps.changed(player, "treats")
end

local function announce(player: Player)
	if announced[player] or player.Parent ~= Players then
		return
	end
	local profile = ProfileOps.get(player)
	if profile then
		announced[player] = true
		ready:Fire(player, profile)
	end
end

-- Called by DataService after every other service has started.
function ProfileOps.start()
	if started then
		return
	end
	started = true
	DataPort.onLoaded:Connect(function(player: Player, _profile: any)
		announce(player)
	end)
	DataPort.onReleasing:Connect(function(player: Player, profile: any)
		if profile ~= nil then
			releasing:Fire(player, prepare(profile))
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		announced[player] = nil
	end)
	-- Profiles that finished loading before this line.
	for _, player in Players:GetPlayers() do
		announce(player)
	end
end

return table.freeze(ProfileOps)
