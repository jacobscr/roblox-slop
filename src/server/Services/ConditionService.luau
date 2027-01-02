--!strict
-- Day/night and weather. Pure function of the global server clock, so every server shows the same sky.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Conditions = require(Shared.Config.Conditions)
local Sites = require(Shared.Config.Sites)
local SpaceZones = require(Shared.Config.SpaceZones)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local ProfileOps = require(script.Parent.ProfileOps)

-- Studio only: seconds added to the clock, to test night and weather without waiting.
local DEBUG_OFFSET = "SP_DebugTimeOffset"

export type SiteConditions = { night: boolean, golden: boolean, weather: string? }

local ConditionService = {}

local nightChanged: Signal.Signal<boolean> = Signal.new()
local weatherStarted: Signal.Signal<string, string> = Signal.new() -- weatherId, planetId
local weatherEnded: Signal.Signal<string, string> = Signal.new()
ConditionService.nightChanged = nightChanged
ConditionService.weatherStarted = weatherStarted
ConditionService.weatherEnded = weatherEnded

local function debugOffset(): number
	if RunService:IsStudio() then
		local offset = Workspace:GetAttribute(DEBUG_OFFSET)
		if type(offset) == "number" then
			return offset
		end
	end
	return 0
end

-- The clock that day, weather and storms follow.
function ConditionService.now(): number
	return Workspace:GetServerTimeNow() + debugOffset()
end

function ConditionService.getState(): Types.ConditionsState
	local now = ConditionService.now()
	local inCycle = now % Conditions.cycleLength
	local night = inCycle >= Conditions.dayLength
	local weather: { [string]: { id: string, left: number } } = {}

	local slot = math.floor(now / Conditions.weatherInterval)
	local inSlot = now - slot * Conditions.weatherInterval
	if inSlot < Conditions.weatherDuration then
		local list = Conditions.weather.list
		local def = list[slot % #list + 1]
		weather[def.planet] = { id = def.id, left = Conditions.weatherDuration - inSlot }
	end
	-- The planets take turns, so the next event of a planet is within the next round.
	local nextWeather: { [string]: number } = {}
	for step = 1, #Conditions.weather.list do
		local def = Conditions.weather.list[(slot + step) % #Conditions.weather.list + 1]
		nextWeather[def.planet] = nextWeather[def.planet] or step * Conditions.weatherInterval - inSlot
	end
	-- The Starsea has tides instead, with a clock of their own.
	local tide = SpaceZones.tideAt(now)
	if tide.active then
		weather[SpaceZones.siteId] = { id = tide.active, left = tide.left }
	end
	nextWeather[SpaceZones.siteId] = tide.nextIn
	return {
		night = night,
		phaseLeft = (if night then Conditions.cycleLength else Conditions.dayLength) - inCycle,
		weather = weather,
		nextWeather = nextWeather,
	}
end

-- target = a player (uses the saved site) or a site id. Unknown sites have no weather.
function ConditionService.getContext(target: Player | string): SiteConditions
	local state = ConditionService.getState()
	local siteId: string? = nil
	if type(target) == "string" then
		siteId = target
	else
		local profile = ProfileOps.get(target)
		siteId = if profile then profile.site else nil
	end
	local site = if siteId then Sites.byId[siteId] else nil
	local active = if site then state.weather[site.planet] else nil
	local golden = not state.night and state.phaseLeft <= Conditions.goldSeconds
	return { night = state.night, golden = golden, weather = if active then active.id else nil }
end

function ConditionService.start()
	local last = ConditionService.getState()
	local lastOffset = debugOffset()
	local planets = table.clone(Sites.planets.list)
	table.insert(planets, SpaceZones.planet)

	local function step()
		local state = ConditionService.getState()
		local offset = debugOffset()
		local changed = state.night ~= last.night or offset ~= lastOffset
		local started: { { id: string, planet: string } } = {}
		local ended: { { id: string, planet: string } } = {}
		for _, planet in planets do
			local before = last.weather[planet.id]
			local after = state.weather[planet.id]
			local beforeId = if before then before.id else nil
			local afterId = if after then after.id else nil
			if beforeId ~= afterId then
				changed = true
				if beforeId then
					table.insert(ended, { id = beforeId, planet = planet.id })
				end
				if afterId then
					table.insert(started, { id = afterId, planet = planet.id })
				end
			end
		end
		local nightFlipped = state.night ~= last.night
		last = state
		lastOffset = offset
		if changed then
			NetPort.fireAll("World.Conditions", state)
		end
		if nightFlipped then
			nightChanged:Fire(state.night)
		end
		for _, entry in ended do
			weatherEnded:Fire(entry.id, entry.planet)
		end
		for _, entry in started do
			weatherStarted:Fire(entry.id, entry.planet)
		end
	end

	local function welcome(player: Player)
		NetPort.fire(player, "World.Conditions", ConditionService.getState())
	end
	Players.PlayerAdded:Connect(welcome)
	for _, player in Players:GetPlayers() do
		welcome(player)
	end

	task.spawn(function()
		while true do
			task.wait(1)
			local good, problem = pcall(step)
			if not good then
				warn("[StarPals] ConditionService step failed: " .. tostring(problem))
			end
		end
	end)
end

return table.freeze(ConditionService)
