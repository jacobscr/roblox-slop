--!strict
-- The client store. Holds a read-only replica of the profile, the world conditions and the current place.
-- Nothing here decides anything of value: the server does. No UI code.
--
-- State.changed(key) fires with
--   a Profile key ("stardust", "gear", "backpack", ...) after Data.Sync,
--   "profile" once when the whole profile arrives,
--   "conditions", "site", "spot", "buddy",
--   "stats" (gear or treat changed) and "odds" (anything that moves the chances at the current spot).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Economy = require(Shared.Config.Economy)
local Sites = require(Shared.Config.Sites)
local Index = require(Shared.Logic.Index)
local Luck = require(Shared.Logic.Luck)
local Stats = require(Shared.Logic.Stats)

local Net = require(script.Parent.Net) :: any
local Request = require(script.Parent.Util.Request)

export type ToastKind = "info" | "success" | "error"
export type Toast = { kind: ToastKind, key: string, values: { [string]: string | number }? }
export type AnnounceInfo = {
	player: string,
	userId: number?,
	alien: string,
	rarity: Types.RarityId,
	z: Types.SizeId,
	sh: boolean?,
	wv: boolean?,
}

local RETRY_SECONDS = 4 -- Data.Request allows 3 calls per 10 s
local DEFAULT_GEAR: Types.GearLevels = { beamer = 0, scanner = 0, pack = 0, suit = 0, rocket = 0 }

-- Keys whose change moves the derived numbers.
local MOVES_STATS: { [string]: boolean } = { gear = true, activeTreat = true }
local MOVES_ODDS: { [string]: boolean } = { gear = true, activeTreat = true, claimed = true }

local State = {}

State.changed = Signal.new() :: Signal.Signal<string>
State.toast = Signal.new() :: Signal.Signal<Toast> -- the UI shows Strings.get(toast.key, toast.values)
State.announced = Signal.new() :: Signal.Signal<AnnounceInfo> -- legendary and mythic catches of anyone

local started = false
local profile: Types.Profile? = nil
local pendingSync: { { key: string, value: any } } = {} -- syncs that beat the first full profile

local conditions: Types.ConditionsState? = nil
local conditionsAt = 0 -- os.clock() when they arrived
local playtimeAt = 0 -- os.clock() when the play time arrived
local spotId: string? = nil
local buddyNear = false

local cachedStats: Types.GearStats? = nil
local cachedOdds: Types.OddsTable? = nil
local cachedGolden = false

local function invalidateOdds()
	cachedOdds = nil
	State.changed:Fire("odds")
end

-- Client side of CatchService.addRule: the display has to use the same rules as the draw.
export type SpotRule = {
	luck: ((spotId: string) -> number)?,
	source: ("hidden" | "trace" | "fresh")?, -- nil = "hidden"
	trace: ((spotId: string) -> boolean)?, -- the next lure there goes where the cover moves
	odds: ((spotId: string, base: Types.OddsTable) -> Types.OddsTable?)?,
}
local rules: { SpotRule } = {}

function State.addRule(rule: SpotRule)
	table.insert(rules, rule)
	invalidateOdds()
end

-- For controllers whose rule changed its mind (sighting started, caught, over).
function State.refreshOdds()
	invalidateOdds()
end

local function spotLuck(forSpot: string?): { [string]: number }
	local sums: { [string]: number } = { hidden = 0, trace = 0, fresh = 0 }
	if forSpot then
		for _, rule in rules do
			sums[rule.source or "hidden"] += if rule.luck then rule.luck(forSpot) else 0
		end
	end
	return sums
end

local function isTrace(forSpot: string): boolean
	for _, rule in rules do
		if rule.trace and rule.trace(forSpot) then
			return true
		end
	end
	return false
end

local function applyKey(key: string, value: any)
	local current = profile
	if current == nil then
		table.insert(pendingSync, { key = key, value = value })
		return
	end
	(current :: any)[key] = value
	if key == "stats" then
		playtimeAt = os.clock()
	end
	if MOVES_STATS[key] then
		cachedStats = nil
	end
	State.changed:Fire(key)
	if MOVES_STATS[key] then
		State.changed:Fire("stats")
	end
	if MOVES_ODDS[key] then
		invalidateOdds()
	end
end

local function applyConditions(value: any)
	if type(value) ~= "table" or type(value.weather) ~= "table" then
		return
	end
	conditions = value
	conditionsAt = os.clock()
	State.changed:Fire("conditions")
	invalidateOdds()
end

-- Loading ------------------------------------------------------------------

-- Connects the remotes and keeps asking for the profile until it arrives. Does not yield.
function State.start()
	if started then
		return
	end
	started = true

	Net.on("Data.Sync", function(key: any, value: any)
		if type(key) == "string" then
			applyKey(key, value)
		end
	end)
	Net.on("World.Conditions", applyConditions)
	Net.on("Announce.Catch", function(info: any)
		if type(info) == "table" then
			State.announced:Fire(info)
		end
	end)

	task.spawn(function()
		while profile == nil do
			local reply = Request.call("Data.Request")
			if reply.ok and type(reply.profile) == "table" then
				profile = reply.profile :: any
				cachedStats = nil
				playtimeAt = os.clock()
				-- For every key the last sync is at least as new as the snapshot.
				local late = pendingSync
				pendingSync = {}
				for _, entry in late do
					(profile :: any)[entry.key] = entry.value
				end
				if conditions == nil and reply.conditions ~= nil then
					applyConditions(reply.conditions)
				end
				State.changed:Fire("profile")
				State.changed:Fire("site")
				State.changed:Fire("stats")
				invalidateOdds()
			else
				task.wait(RETRY_SECONDS)
			end
		end
	end)
end

function State.isReady(): boolean
	return profile ~= nil
end

-- Yields until the profile is there.
function State.waitReady()
	while profile == nil do
		State.changed:Wait()
	end
end

-- Profile ------------------------------------------------------------------

-- Read only. nil until the server answered.
function State.getProfile(): Types.Profile?
	return profile
end

function State.getStardust(): number
	return if profile then profile.stardust else 0
end

function State.getGear(): Types.GearLevels
	return if profile then profile.gear else DEFAULT_GEAR
end

function State.getSetting(key: Types.SettingId): boolean
	local value = if profile then (profile.settings :: any)[key] else nil
	return if value == nil then key == "music" or key == "sounds" else value == true
end

-- Changes a setting right away and tells the server; it answers with Data.Sync("settings").
function State.setSetting(key: Types.SettingId, value: boolean)
	local current = profile
	if current == nil or State.getSetting(key) == value then
		return
	end
	local settings: any = table.clone(current.settings)
	settings[key] = value
	current.settings = settings
	State.changed:Fire("settings")
	Net.fire("Settings.Set", key, value)
end

function State.getTutorialStep(): number
	return if profile then profile.tutorial else 0
end

function State.getBackpackCount(): number
	return if profile then #profile.backpack else 0
end

function State.getBackpackCapacity(): number
	return State.getStats().capacity
end

function State.isBackpackFull(): boolean
	return profile ~= nil and State.getBackpackCount() >= State.getBackpackCapacity()
end

-- Has this species ever been caught?
function State.isKnown(alienId: string): boolean
	return profile ~= nil and profile.index[alienId] ~= nil
end

function State.isAutoCatchUnlocked(): boolean
	return profile ~= nil and profile.stats.catches >= Economy.autoCatch.totalCatches
end

-- Derived ------------------------------------------------------------------

function State.getStats(): Types.GearStats
	local cached = cachedStats
	if cached then
		return cached
	end
	local stats = Stats.of(State.getGear(), if profile then profile.activeTreat else nil)
	cachedStats = stats
	return stats
end

-- Luck sources for a site (default: the current one). The buddy bonus is an estimate by the client,
-- the server measures it again when the catch starts.
function State.getLuckSources(siteId: string?, forSpot: string?): Types.LuckSources
	local weather = State.getWeather(siteId)
	local completed = if profile then Index.completedSites(profile.claimed) else 0
	local extra = spotLuck(forSpot)
	return Luck.sources(State.getStats(), weather, buddyNear, completed, extra.hidden, extra.trace, extra.fresh)
end

function State.getLuck(siteId: string?, forSpot: string?): number
	return Luck.total(State.getLuckSources(siteId, forSpot))
end

-- Current chances at a spot (default: the one the player stands in). nil without a spot.
function State.getOdds(forSpot: string?): Types.OddsTable?
	local id = forSpot or spotId
	if id == nil then
		return nil
	end
	local isCurrent = id == spotId
	local golden = State.isGolden()
	if isCurrent and cachedOdds and golden == cachedGolden then
		return cachedOdds
	end
	local spot = Sites.spots.byId[id]
	if spot == nil then
		return nil
	end
	local odds = Luck.odds(id, {
		luck = State.getLuck(spot.site, id),
		night = State.isNight(),
		golden = golden,
		weather = State.getWeather(spot.site),
		trace = isTrace(id),
	})
	for _, rule in rules do
		odds = if rule.odds then rule.odds(id, odds) or odds else odds
	end
	if isCurrent then
		cachedOdds, cachedGolden = odds, golden
	end
	return odds
end

-- True when a rarity tier at this spot still holds a species the player never caught.
function State.mayBeNew(forSpot: string, rarity: Types.RarityId): boolean
	local odds = State.getOdds(forSpot)
	if odds == nil then
		return false
	end
	for _, entry in odds.list do
		if entry.rarity == rarity and Aliens.byId[entry.alien] ~= nil and not State.isKnown(entry.alien) then
			return true
		end
	end
	return false
end

-- Gift ---------------------------------------------------------------------

-- Seconds of play time until the next gift, counted on locally. 0 = ready.
function State.getGiftLeft(): number
	if profile == nil then
		return math.huge
	end
	return math.max(0, profile.gift.nextAt - profile.stats.playtime - (os.clock() - playtimeAt))
end

-- Conditions ---------------------------------------------------------------

function State.getConditions(): Types.ConditionsState?
	return conditions
end

function State.isNight(): boolean
	return conditions ~= nil and conditions.night
end

-- The low sun before the night.
function State.isGolden(): boolean
	return conditions ~= nil and not conditions.night and State.getPhaseLeft() <= Conditions.goldSeconds
end

-- Seconds until day and night swap, counted down locally.
function State.getPhaseLeft(): number
	if conditions == nil then
		return 0
	end
	return math.max(0, conditions.phaseLeft - (os.clock() - conditionsAt))
end

-- Id of the weather on the planet of a site (default: the current site), and its seconds left.
function State.getWeather(siteId: string?): (string?, number)
	local site = Sites.byId[siteId or State.getSite()]
	if conditions == nil or site == nil then
		return nil, 0
	end
	local weather = conditions.weather[site.planet]
	if weather == nil then
		return nil, 0
	end
	return weather.id, math.max(0, weather.left - (os.clock() - conditionsAt))
end

-- Seconds until the next weather event on the planet of a site, or nil while nothing is known.
function State.getNextWeather(siteId: string): number?
	local site = Sites.byId[siteId]
	local seconds = if conditions and site then conditions.nextWeather[site.planet] else nil
	return if seconds then math.max(0, seconds - (os.clock() - conditionsAt)) else nil
end

-- Place --------------------------------------------------------------------

local inSpace = false

function State.isInSpace(): boolean
	return inSpace
end

-- Only FlightController calls this. Light, book and weather follow the "site" signal.
function State.setInSpace(on: boolean)
	if inSpace == on then
		return
	end
	inSpace = on
	State.changed:Fire("site")
	invalidateOdds()
end

-- Where the player is, "starsea" in space. The saved landing site is profile.site.
function State.getSite(): string
	if inSpace and Sites.byId.starsea then
		return "starsea"
	end
	local id = if profile then profile.site else Sites.startSite
	return if Sites.byId[id] then id else Sites.startSite
end

-- Only TravelController calls this, once the character stands on the new site.
function State.setSite(siteId: string)
	State.setInSpace(false)
	if profile == nil or profile.site == siteId or Sites.byId[siteId] == nil then
		return
	end
	profile.site = siteId
	State.changed:Fire("site")
	invalidateOdds()
end

function State.getSpot(): string?
	return spotId
end

-- Only SpotController calls this.
function State.setSpot(id: string?)
	if spotId == id then
		return
	end
	spotId = id
	cachedOdds = nil
	State.changed:Fire("spot")
	State.changed:Fire("odds")
end

function State.isBuddyNear(): boolean
	return buddyNear
end

-- Only SpotController calls this.
function State.setBuddyNear(near: boolean)
	if buddyNear == near then
		return
	end
	buddyNear = near
	State.changed:Fire("buddy")
	invalidateOdds()
end

-- Toasts -------------------------------------------------------------------

function State.showToast(kind: ToastKind, key: string, values: { [string]: string | number }?)
	State.toast:Fire({ kind = kind, key = key, values = values })
end

-- For error codes from the server: "full" -> Strings "error.full".
function State.showError(code: string?)
	State.showToast("error", "error." .. (code or "invalid"))
end

return State
