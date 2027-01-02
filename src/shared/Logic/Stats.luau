--!strict
-- Turns gear levels and the active treat into effective numbers.

local Types = require(script.Parent.Parent.Types)
local Gear = require(script.Parent.Parent.Config.Gear)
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
	elseif lineId == "suit" then
		return gear.suit or 0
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
	local suit = ownedTier("suit", gear.suit or 0)
	local rocket = ownedTier("rocket", gear.rocket)

	local scannerLuck = scanner.luck or 0
	local lureSpeed = scanner.lureSpeed or 0
	local treatLuck = 0
	if activeTreat then
		local treat = Treats.byId[activeTreat]
		if treat then
			treatLuck = treat.luck
			lureSpeed = 1 - (1 - lureSpeed) * treat.lureMult
		end
	end

	return {
		power = beamer.power or 1,
		grace = beamer.grace or 0.4,
		drainMult = beamer.drainMult or 1,
		scannerLuck = scannerLuck,
		treatLuck = treatLuck,
		luck = scannerLuck + treatLuck,
		lureSpeed = lureSpeed,
		capacity = pack.capacity or 15,
		shield = suit.shield or 1,
		rocketTier = rocket.tier,
	}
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
