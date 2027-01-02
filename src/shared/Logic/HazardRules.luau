--!strict
-- How air and exposure rise and fall, and what that costs. Pure maths; HazardService measures the world.

local Hazards = require(script.Parent.Parent.Config.Hazards)

export type Meters = { air: number, exposure: number } -- air 1 = full, exposure 1 = full
export type Hit = { cause: string?, damage: number } -- damage as a share of the full health
export type Surroundings = {
	underWater: boolean,
	inLava: boolean,
	threat: Hazards.Threat?, -- the worst one around, see HazardRules.worst
	sheltered: boolean,
	shield: number, -- of the suit: 2 = twice the time
}

local WALK_SPEED = 16
local MIN_SECONDS, MAX_SECONDS = 2, 600

local HazardRules = {}

function HazardRules.fresh(): Meters
	return { air = 1, exposure = 0 }
end

-- A climate part may set its own time; anything else than a sensible number is ignored.
function HazardRules.withSeconds(def: Hazards.Climate, seconds: unknown): Hazards.Climate
	if type(seconds) ~= "number" or seconds ~= seconds then
		return def
	end
	local own = table.clone(def)
	own.seconds = math.clamp(seconds, MIN_SECONDS, MAX_SECONDS)
	return own
end

-- The threat that fills the meter fastest. One that a roof keeps away only counts if nothing else is left.
function HazardRules.worst(threats: { Hazards.Threat }, roof: boolean): (Hazards.Threat?, boolean)
	local worst: Hazards.Threat? = nil
	local open = false
	for _, threat in threats do
		local hits = not (roof and threat.roof)
		if worst == nil or (hits and not open) or (hits == open and threat.seconds < worst.seconds) then
			worst = threat
			open = hits
		end
	end
	return worst, worst ~= nil and not open
end

-- One step of `seconds`. Changes the meters.
function HazardRules.step(meters: Meters, around: Surroundings, seconds: number): Hit
	local hit: Hit = { cause = nil, damage = 0 }
	local function hurt(cause: string, lethal: number)
		local damage = seconds / lethal
		if damage > hit.damage then
			hit.cause = cause
			hit.damage = damage
		end
	end

	if around.underWater then
		meters.air = math.max(0, meters.air - seconds / Hazards.water.air)
		if meters.air <= 0 then
			hurt("water", Hazards.water.lethal)
		end
	else
		meters.air = math.min(1, meters.air + seconds / Hazards.water.recover)
	end

	local threat = around.threat
	if threat and not around.sheltered then
		meters.exposure = math.min(1, meters.exposure + seconds / (threat.seconds * math.max(1, around.shield)))
		if meters.exposure >= 1 then
			hurt(threat.id, threat.lethal)
		end
	else
		meters.exposure = math.max(0, meters.exposure - seconds / Hazards.recover)
	end

	if around.inLava then
		hurt("lava", Hazards.lava.lethal)
	end
	return hit
end

-- Studs a player can walk in the open before dying. For planning a place that only a better suit reaches.
function HazardRules.reach(threat: Hazards.Threat, shield: number): number
	return WALK_SPEED * (threat.seconds * math.max(1, shield) + threat.lethal)
end

return table.freeze(HazardRules)
