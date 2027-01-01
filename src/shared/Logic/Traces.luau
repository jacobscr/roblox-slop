--!strict
-- Where the cover moves. Pure rules for Services/GroundService.

local Types = require(script.Parent.Parent.Types)
local Grounds = require(script.Parent.Parent.Config.Grounds)
local GroundMap = require(script.Parent.GroundMap)

local RULE = Grounds.trace

local Traces = {}

-- How many at once on a site with this many grounds.
function Traces.count(grounds: number): number
	return math.min(grounds, math.clamp(math.round(grounds / RULE.perGrounds), RULE.min, RULE.max))
end

local function clearOf(point: Vector2, others: { Types.Trace }): boolean
	for _, other in others do
		if (Vector2.new(other.position.X, other.position.Z) - point).Magnitude < RULE.clear then
			return false
		end
	end
	return true
end

-- A point well inside the ground, away from other traces; nil if the dice do not find one.
function Traces.point(rng: Random, ground: Types.Ground, others: { Types.Trace }): Vector2?
	local near: { Types.Trace } = {}
	for _, other in others do
		if GroundMap.gap(ground, other.position.Y) <= Grounds.height then -- a cave does not care about the meadow above it
			table.insert(near, other)
		end
	end
	for try = 1, RULE.tries do
		local x = rng:NextNumber(ground.low.X, ground.high.X)
		local z = rng:NextNumber(ground.low.Y, ground.high.Y)
		-- a narrow ground may have no point with the full margin
		local margin = RULE.margin * (1 - (try - 1) / RULE.tries)
		if GroundMap.depth(ground, x, z) >= margin and clearOf(Vector2.new(x, z), near) then
			return Vector2.new(x, z)
		end
	end
	return nil
end

-- Next ground: none that has a trace, and not the one that just lost it.
function Traces.pick(rng: Random, list: { Types.Ground }, others: { Types.Trace }, last: string?): (Types.Ground?, Vector2?)
	local taken: { [string]: boolean } = {}
	for _, trace in others do
		taken[trace.ground] = true
	end
	if last then
		taken[last] = true
	end
	local free: { Types.Ground } = {}
	for _, ground in list do
		if not taken[ground.id] then
			table.insert(free, ground)
		end
	end
	rng:Shuffle(free)
	for _, ground in free do
		local point = Traces.point(rng, ground, others)
		if point then
			return ground, point
		end
	end
	return nil, nil
end

return table.freeze(Traces)
