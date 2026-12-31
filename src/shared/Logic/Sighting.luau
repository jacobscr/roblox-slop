--!strict
-- Pure rules of the open-world events (sightings, meteor showers, hidden spots). No services, no state.
-- Sightings build on Luck.odds: boost() turns one OddsTable into another, so the server draw and the
-- display on the client still read the same table.

local Types = require(script.Parent.Parent.Types)
local Aliens = require(script.Parent.Parent.Config.Aliens)
local Economy = require(script.Parent.Parent.Config.Economy)
local Rarities = require(script.Parent.Parent.Config.Rarities)
local Sites = require(script.Parent.Parent.Config.Sites)
local WorldEvents = require(script.Parent.Parent.Config.WorldEvents)
local Luck = require(script.Parent.Luck)

export type MeteorClock = {
	phase: "idle" | "warning" | "falling",
	cycle: number, -- counts up, different for every shower of a site
	startsAt: number, -- first impact of this cycle, in the time that was passed in
}
export type MeteorDrop = { delay: number, shards: number }

local EPSILON = 1e-9

local Sighting = {}

-- Sightings ------------------------------------------------------------------

function Sighting.spotId(siteId: string): string
	return siteId .. WorldEvents.sighting.spotSuffix
end

-- The site a sighting spot belongs to; nil for every normal spot.
function Sighting.siteOf(spotId: string): string?
	for _, site in Sites.list do
		if Sighting.spotId(site.id) == spotId then
			return site.id
		end
	end
	return nil
end

-- Species that may show up right now, by tier. Tiers without weight or without an available species are missing.
function Sighting.candidates(siteId: string, ctx: Types.CatchContext): { [string]: { Types.AlienDef } }
	local byTier: { [string]: { Types.AlienDef } } = {}
	for _, alien in Aliens.list do
		local weight = WorldEvents.sighting.tierWeights[alien.rarity] or 0
		if alien.site == siteId and weight > 0 and Luck.isAvailable(alien, ctx) then
			local members = byTier[alien.rarity]
			if members == nil then
				members = {}
				byTier[alien.rarity] = members
			end
			table.insert(members, alien)
		end
	end
	return byTier
end

-- Draws the tier by weight, then a species of it. nil when nothing is available.
function Sighting.pick(rng: Random, siteId: string, ctx: Types.CatchContext): Types.AlienDef?
	local byTier = Sighting.candidates(siteId, ctx)
	local total = 0
	for tier in byTier do
		total += WorldEvents.sighting.tierWeights[tier]
	end
	local left = rng:NextNumber() * total
	local chosen: { Types.AlienDef }? = nil
	for _, rarity in Rarities.list do -- fixed order, so a seed always gives the same alien
		local members = byTier[rarity.id]
		if members ~= nil then
			chosen = members
			left -= WorldEvents.sighting.tierWeights[rarity.id]
			if left < 0 then
				break
			end
		end
	end
	if chosen == nil then
		return nil
	end
	return chosen[rng:NextInteger(1, #chosen)]
end

-- The rule: the featured alien gets featuredChance[tier] (never less than it had), all others share the
-- rest in the proportions of Luck.odds. It also works when night or weather ended meanwhile and the
-- table no longer lists the featured alien, because it still stands there. The input is not changed.
function Sighting.boost(odds: Types.OddsTable, alienId: string): Types.OddsTable
	local alien = Aliens.byId[alienId]
	local wanted = if alien then WorldEvents.sighting.featuredChance[alien.rarity] else nil
	if alien == nil or wanted == nil then
		return odds
	end
	local before = odds.aliens[alienId] or 0
	local others = 1 - before
	local featured = if others > EPSILON then math.max(before, wanted) else 1
	local scale = if others > EPSILON then (1 - featured) / others else 0

	local aliens: { [string]: number } = {}
	for id, chance in odds.aliens do
		aliens[id] = chance * scale
	end
	aliens[alienId] = featured

	local tiers: { [string]: number } = {}
	for tier, chance in odds.tiers do
		tiers[tier] = chance * scale
	end
	tiers[alien.rarity] = ((odds.tiers[alien.rarity] or 0) - before) * scale + featured

	-- Common first, as in Luck.odds.
	local list: { Types.OddsEntry } = {}
	local order = Rarities.byId[alien.rarity].order
	local placed = false
	for _, entry in odds.list do
		if not placed and (entry.alien == alienId or Rarities.byId[entry.rarity].order > order) then
			placed = true
			table.insert(list, { alien = alienId, rarity = alien.rarity, chance = featured })
		end
		if entry.alien ~= alienId and entry.chance * scale > 0 then
			table.insert(list, { alien = entry.alien, rarity = entry.rarity, chance = entry.chance * scale })
		end
	end
	if not placed then
		table.insert(list, { alien = alienId, rarity = alien.rarity, chance = featured })
	end
	return { spot = odds.spot, luck = odds.luck, tiers = tiers, aliens = aliens, list = list }
end

-- Timers ---------------------------------------------------------------------

-- Seconds until the next sighting. isFirst = nothing has happened on this site yet.
function Sighting.nextDelay(rng: Random, isFirst: boolean): number
	local config = WorldEvents.sighting
	if isFirst then
		return rng:NextNumber(config.firstMin, config.firstMax)
	end
	return rng:NextNumber(config.intervalMin, config.intervalMax)
end

-- Time only passes while somebody is there. The sighting is due at 0.
function Sighting.countdown(left: number, deltaTime: number, occupied: boolean): number
	return if occupied then math.max(0, left - deltaTime) else left
end

function Sighting.timeLeft(endsAt: number, now: number): number
	return math.max(0, endsAt - now)
end

-- Where a site stands in its meteor cycle. siteIndex = place in Sites.list, starting with 1.
-- `now` is the global server clock, so every server has its showers at the same moment.
function Sighting.meteorClock(now: number, siteIndex: number): MeteorClock
	local config = WorldEvents.meteor
	local offset = (siteIndex - 1) * config.period / #Sites.list
	local cycle = math.floor((now - offset) / config.period)
	local cycleStart = cycle * config.period + offset
	local inside = now - cycleStart
	local phase: "idle" | "warning" | "falling" = "idle"
	if inside < config.warning then
		phase = "warning"
	elseif inside < config.warning + config.duration then
		phase = "falling"
	end
	return { phase = phase, cycle = cycle, startsAt = cycleStart + config.warning }
end

-- Delays from 0 to `duration` in rising order, spread evenly with a little jitter.
function Sighting.meteorDrops(rng: Random): { MeteorDrop }
	local config = WorldEvents.meteor
	local drops: { MeteorDrop } = {}
	local step = config.duration / math.max(1, config.impacts - 1)
	for index = 1, config.impacts do
		local jitter = rng:NextNumber(-0.35, 0.35) * step
		table.insert(drops, {
			delay = math.clamp((index - 1) * step + jitter, 0, config.duration),
			shards = rng:NextInteger(config.shardsMin, config.shardsMax),
		})
	end
	return drops
end

-- Stardust for touching one impact when no ShardService hands out shards.
function Sighting.meteorDust(shards: number, rocketTier: number): number
	return math.floor(shards * WorldEvents.meteor.dustPerShard * (Economy.worldMult[rocketTier + 1] or 1) + 0.5)
end

-- Hidden spots ----------------------------------------------------------------

-- Sets the stamp. True only for the first call per spot, so the reward cannot be paid twice.
function Sighting.discover(stamps: { [string]: boolean }, spotId: string): boolean
	if stamps[spotId] then
		return false
	end
	stamps[spotId] = true
	return true
end

function Sighting.discoveryReward(siteId: string): number
	return WorldEvents.hidden.rewards[siteId] or 0
end

return table.freeze(Sighting)
