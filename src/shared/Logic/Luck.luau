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
	spotLuck: number?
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
	return math.clamp(sum, 0, Economy.luck.cap)
end

-- Can this alien appear right now?
function Luck.isAvailable(alien: Types.AlienDef, ctx: Types.CatchContext): boolean
	if alien.night and not ctx.night then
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

-- Tiers without an available alien drop out; normalising hands their share to the others.
-- Without spot.weights a tier keeps its full weight and is split evenly between its available aliens.
-- With them every alien brings its own share of the tier's weight.
function Luck.odds(spotId: string, ctx: Types.CatchContext): Types.OddsTable
	local spot = Sites.spots.byId[spotId]
	assert(spot ~= nil, "Luck.odds: unknown spot " .. tostring(spotId))

	local luck = math.clamp(ctx.luck, 0, Economy.luck.cap)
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
