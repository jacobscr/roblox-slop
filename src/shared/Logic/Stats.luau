--!strict
-- Turns gear levels and the active treat into effective numbers.

local Types = require(script.Parent.Parent.Types)
local Gear = require(script.Parent.Parent.Config.Gear)
local Rarities = require(script.Parent.Parent.Config.Rarities)
local Treats = require(script.Parent.Parent.Config.Treats)
local Economy = require(script.Parent.Parent.Config.Economy)

local Stats = {}

-- Current level of one line; 0 for an unknown line id.
function Stats.level(gear: Types.GearLevels, lineId: string): number
	if lineId == "beamer" then
		return gear.beamer
	elseif lineId == "scanner" then
		return gear.scanner
	elseif lineId == "pack" then
		return gear.pack
	elseif lineId == "rocket" then
		return gear.rocket
	end
	return 0
end

-- Tier data for a 0-based level, or nil when the line or level does not exist.
function Stats.tier(lineId: string, level: number): Types.GearTier?
	local line = Gear.byId[lineId]
	if line == nil then
		return nil
	end
	return line.tiers[level + 1]
end

-- The tier the player would buy next, or nil when maxed or unknown.
function Stats.nextTier(gear: Types.GearLevels, lineId: string): Types.GearTier?
	return Stats.tier(lineId, Stats.level(gear, lineId) + 1)
end

local function ownedTier(lineId: string, level: number): Types.GearTier
	local line = Gear.byId[lineId]
	local clamped = math.clamp(math.floor(level), 0, line.maxTier)
	return line.tiers[clamped + 1]
end

function Stats.of(gear: Types.GearLevels, activeTreat: string?): Types.GearStats
	local beamer = ownedTier("beamer", gear.beamer)
	local scanner = ownedTier("scanner", gear.scanner)
	local pack = ownedTier("pack", gear.pack)
	local rocket = ownedTier("rocket", gear.rocket)

	local scannerLuck = scanner.luck or 0
	local treatLuck = 0
	local lureSteps = 1
	if activeTreat then
		local treat = Treats.byId[activeTreat]
		if treat then
			treatLuck = treat.luck
			lureSteps = treat.lureMult
		end
	end

	local perks: { [string]: boolean } = {}
	for level = 0, beamer.tier do
		local perk = ownedTier("beamer", level).perk
		if perk then
			perks[perk] = true
		end
	end

	return {
		lamp = beamer.tier,
		power = beamer.power or 1,
		grace = beamer.grace or 0.1,
		beat = (beamer.beat or 1.5) * (1 - (scanner.lureSpeed or 0)),
		perks = perks,
		scannerLuck = scannerLuck,
		treatLuck = treatLuck,
		luck = scannerLuck + treatLuck,
		lureSteps = lureSteps,
		capacity = pack.capacity or 15,
		rocketTier = rocket.tier,
	}
end

-- Lamp levels missing for a rarity; 0 = the lamp suits it.
function Stats.lampGap(lamp: number, rarityId: string): number
	return math.max(0, Rarities.byId[rarityId].catch.need - lamp)
end

-- The best rarity a lamp level is made for.
function Stats.madeFor(lamp: number): Types.RarityDef
	local best = Rarities.list[1]
	for _, rarity in Rarities.list do
		if rarity.catch.need <= lamp then
			best = rarity
		end
	end
	return best
end

-- Pity against frustration: after two aliens fled in a row the next one forgives a little more.
function Stats.withFleeStreak(stats: Types.GearStats, fleeStreak: number): Types.GearStats
	if fleeStreak < Economy.catch.fleeStreakForHelp then
		return stats
	end
	local helped = table.clone(stats)
	helped.grace = stats.grace + Economy.catch.fleeStreakGrace
	return helped
end

return table.freeze(Stats)
