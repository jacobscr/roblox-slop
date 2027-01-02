--!strict
-- The one definition of luck. The same OddsTable drives the server roll and every odds display.

local Types = require(script.Parent.Parent.Types)
local Rarities = require(script.Parent.Parent.Config.Rarities)
local Aliens = require(script.Parent.Parent.Config.Aliens)
local Sites = require(script.Parent.Parent.Config.Sites)
local Conditions = require(script.Parent.Parent.Config.Conditions)
local Economy = require(script.Parent.Parent.Config.Economy)

local Luck = {}

-- Builds the source list from game state. completedSites = number of claimed "site:" rewards.
function Luck.sources(
	stats: Types.GearStats,
	weatherId: string?,
	buddyNear: boolean,
	completedSites: number,
	spotLuck: number?,
	traceLuck: number?,
	freshLuck: number?
): Types.LuckSources
	local weatherLuck = 0
	if weatherId then
		local weather = Conditions.weather.byId[weatherId]
		if weather then
			weatherLuck = weather.luck
		end
	end
	return {
		scanner = stats.scannerLuck,
		treat = stats.treatLuck,
		weather = weatherLuck,
		buddy = if buddyNear then Economy.luck.buddy else 0,
		index = completedSites * Economy.luck.perCompletedSite,
		hidden = spotLuck or 0,
		trace = traceLuck or 0,
		fresh = freshLuck or 0,
	}
end

-- Sum of all sources, clamped to 0 .. cap. 0.5 means +50 %.
function Luck.total(sources: Types.LuckSources): number
	local sum = (sources.scanner or 0)
		+ (sources.treat or 0)
		+ (sources.weather or 0)
		+ (sources.buddy or 0)
		+ (sources.index or 0)
		+ (sources.hidden or 0)
		+ (sources.trace or 0)
		+ (sources.fresh or 0)
	return math.clamp(sum, 0, Economy.luck.cap)
end

-- Can this alien appear right now?
function Luck.isAvailable(alien: Types.AlienDef, ctx: Types.CatchContext): boolean
	if alien.night and not ctx.night then
		return false
	end
	if alien.golden and not ctx.golden then
		return false
	end
	if alien.weatherOnly then
		local site = Sites.byId[alien.site]
		if site == nil or ctx.weather ~= site.weather then
			return false
		end
	end
	return true
end

-- Tier weight after luck, before normalising.
function Luck.tierWeight(rarity: Types.RarityDef, luck: number): number
	return rarity.baseWeight * (1 + luck * rarity.luckShare)
end

-- The large grounds. Every tier keeps its weight (60/25/10/4/0.9/0.1 without luck). Its species take their share of it, and
-- what they leave over falls to the next lower tier that has somebody, in the end to the commons. So a neighbour that only
-- visits is rarer than at home, and "this tier or better" is never more likely than in the table of the rarities.
local function groundOdds(spot: Types.SpotDef, ctx: Types.CatchContext, luck: number): Types.OddsTable
	local shares = spot.weights :: { [string]: number }
	local aliens: { [string]: number } = {}
	local members: { [string]: { string } } = {}
	local filled: { [string]: number } = {}
	local lowest: string? = nil
	for _, alienId in spot.pool do
		aliens[alienId] = 0
	end
	local totalWeight = 0
	for _, rarity in Rarities.list do
		totalWeight += Luck.tierWeight(rarity, luck)
		local here: { string } = {}
		local sum = 0
		for _, alienId in spot.pool do
			local alien = Aliens.byId[alienId]
			if alien and alien.rarity == rarity.id and Luck.isAvailable(alien, ctx) and (alien.onlyAt ~= "trace" or ctx.trace) then
				table.insert(here, alienId)
				sum += shares[alienId]
			end
		end
		members[rarity.id], filled[rarity.id] = here, sum
		if lowest == nil and #here > 0 then
			lowest = rarity.id
		end
	end
	assert(lowest ~= nil, "Luck.odds: no alien available at " .. spot.id)

	local tiers: { [string]: number } = {}
	local falling = 0
	for index = #Rarities.list, 1, -1 do
		local rarity = Rarities.list[index]
		local weight = Luck.tierWeight(rarity, luck) / totalWeight
		local kept = 0
		if rarity.id == lowest then
			kept = weight + falling
			falling = 0
		elseif #members[rarity.id] > 0 then
			kept = (weight + falling) * math.min(filled[rarity.id], 1)
			falling = weight + falling - kept
		else
			falling += weight
		end
		tiers[rarity.id] = kept
	end
	-- Only if a habitat had no commons: nothing lies lower, so the rest goes to the lowest tier there is.
	tiers[lowest :: string] += falling

	local list: { Types.OddsEntry } = {}
	for _, rarity in Rarities.list do
		for _, alienId in members[rarity.id] do
			local chance = tiers[rarity.id] * shares[alienId] / filled[rarity.id]
			aliens[alienId] = chance
			table.insert(list, { alien = alienId, rarity = rarity.id, chance = chance })
		end
	end
	return { spot = spot.id, luck = luck, tiers = tiers, aliens = aliens, list = list }
end

-- Single places. Tiers without an available alien drop out; normalising hands their share to the others.
-- Without spot.weights a tier keeps its full weight and is split evenly between its available aliens.
-- With them every alien brings its own share of the tier's weight.
function Luck.odds(spotId: string, ctx: Types.CatchContext): Types.OddsTable
	local spot = Sites.spots.byId[spotId]
	assert(spot ~= nil, "Luck.odds: unknown spot " .. tostring(spotId))

	local luck = math.clamp(ctx.luck, 0, Economy.luck.cap)
	if spot.kind == "ground" then
		return groundOdds(spot, ctx, luck)
	end
	local tiers: { [string]: number } = {}
	local aliens: { [string]: number } = {}
	local list: { Types.OddsEntry } = {}

	local shares = spot.weights
	local membersByTier: { [string]: { string } } = {}
	local shareByTier: { [string]: number } = {}
	for _, alienId in spot.pool do
		aliens[alienId] = 0
		local alien = Aliens.byId[alienId]
		if alien and Luck.isAvailable(alien, ctx) then
			local members = membersByTier[alien.rarity]
			if members == nil then
				members = {}
				membersByTier[alien.rarity] = members
			end
			table.insert(members, alienId)
			shareByTier[alien.rarity] = (shareByTier[alien.rarity] or 0) + (if shares then shares[alienId] else 0)
		end
	end

	local function weightOf(rarity: Types.RarityDef): number
		return Luck.tierWeight(rarity, luck) * (if shares then shareByTier[rarity.id] else 1)
	end
	local totalWeight = 0
	for _, rarity in Rarities.list do
		tiers[rarity.id] = 0
		if membersByTier[rarity.id] then
			totalWeight += weightOf(rarity)
		end
	end
	assert(totalWeight > 0, "Luck.odds: no alien available at " .. spotId)

	for _, rarity in Rarities.list do
		local members = membersByTier[rarity.id]
		if members then
			local tierChance = weightOf(rarity) / totalWeight
			tiers[rarity.id] = tierChance
			for _, alienId in members do
				local each = tierChance * (if shares then shares[alienId] / shareByTier[rarity.id] else 1 / #members)
				aliens[alienId] = each
				table.insert(list, { alien = alienId, rarity = rarity.id, chance = each })
			end
		end
	end

	return { spot = spotId, luck = luck, tiers = tiers, aliens = aliens, list = list }
end

return table.freeze(Luck)
