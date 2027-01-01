--!strict
-- Geometry of the large catch grounds. Server and client ask the same functions, so the button never promises something
-- the server refuses. Flat in x and z; a height range keeps caves apart from the meadow above them.

local Types = require(script.Parent.Parent.Types)
local Grounds = require(script.Parent.Parent.Config.Grounds)

type Ground = Types.Ground

local SAME_LEVEL = 4 -- studs; less is no reason to prefer a ground over one that lies inside it
local STEP = 1 -- studs between two looks along a throw
local FAN = { 0, math.rad(10), math.rad(-10), math.rad(20), math.rad(-20) } -- one need not aim exactly

local GroundMap = {}

-- Building --------------------------------------------------------------------

-- "x,z;x,z;x,z" -> points, or nil if it is not a polygon.
function GroundMap.parse(text: string): { Vector2 }?
	local points: { Vector2 } = {}
	for word in string.gmatch(text, "[^;]+") do
		local x, z = string.match(word, "^%s*(%-?[%d%.]+)%s*,%s*(%-?[%d%.]+)%s*$")
		local a, b = tonumber(x), tonumber(z)
		if a == nil or b == nil then
			return nil
		end
		table.insert(points, Vector2.new(a, b))
	end
	return if #points >= 3 then points else nil
end

local function polygonArea(points: { Vector2 }): number
	local sum = 0
	for index, a in points do
		local b = points[index % #points + 1]
		sum += a.X * b.Y - b.X * a.Y
	end
	return math.abs(sum) / 2
end

function GroundMap.ground(id: string, habitat: string, title: string, outline: { Vector2 }, minY: number, maxY: number, priority: number?): Ground
	local low, high = Vector2.new(math.huge, math.huge), Vector2.new(-math.huge, -math.huge)
	for _, point in outline do
		low = low:Min(point)
		high = high:Max(point)
	end
	return {
		id = id, habitat = habitat, title = title, outline = outline, minY = minY, maxY = maxY,
		low = low, high = high, area = polygonArea(outline), priority = priority or 0,
	}
end

-- Measuring ------------------------------------------------------------------

local function segmentDistance(x: number, z: number, a: Vector2, b: Vector2): number
	local dx, dz = b.X - a.X, b.Y - a.Y
	local length = dx * dx + dz * dz
	local t = if length > 0 then math.clamp(((x - a.X) * dx + (z - a.Y) * dz) / length, 0, 1) else 0
	local ox, oz = x - a.X - dx * t, z - a.Y - dz * t
	return math.sqrt(ox * ox + oz * oz)
end

-- Studs to the edge: positive inside, negative outside.
function GroundMap.depth(ground: Ground, x: number, z: number): number
	local points = ground.outline
	local inside, near = false, math.huge
	local a = points[#points]
	for _, b in points do
		if (b.Y > z) ~= (a.Y > z) and x < (a.X - b.X) * (z - b.Y) / (a.Y - b.Y) + b.X then
			inside = not inside
		end
		near = math.min(near, segmentDistance(x, z, a, b))
		a = b
	end
	return if inside then near else -near
end

-- How far a height is above or below the cover; 0 = inside its range.
function GroundMap.gap(ground: Ground, y: number): number
	return math.max(ground.minY - y, y - ground.maxY, 0)
end

local function boxDistance(ground: Ground, x: number, z: number): number
	local dx = math.max(ground.low.X - x, x - ground.high.X, 0)
	local dz = math.max(ground.low.Y - z, z - ground.high.Y, 0)
	return math.sqrt(dx * dx + dz * dz)
end

-- The ground around a position. Only those on the player's level count; of these the highest priority, then the nearest in
-- height (a cave under a meadow), then the smallest.
function GroundMap.at(list: { Ground }, position: Vector3): Ground?
	local best: Ground? = nil
	local bestGap = math.huge
	for _, ground in list do
		if boxDistance(ground, position.X, position.Z) > 0 then
			continue
		end
		local gap = GroundMap.gap(ground, position.Y)
		if gap > Grounds.height or GroundMap.depth(ground, position.X, position.Z) < 0 then
			continue
		end
		local better = best == nil
		if best then
			if ground.priority ~= best.priority then
				better = ground.priority > best.priority
			elseif math.abs(gap - bestGap) > SAME_LEVEL then
				better = gap < bestGap
			else
				better = ground.area < best.area
			end
		end
		if better then
			best, bestGap = ground, gap
		end
	end
	return best
end

local function closestOn(ground: Ground, x: number, z: number): Vector2
	local from = Vector2.new(x, z)
	local points = ground.outline
	local best: Vector2, bestDistance: number = points[1], math.huge
	local a = points[#points]
	for _, b in points do
		local d = b - a
		local length = d:Dot(d)
		local point = a + d * (if length > 0 then math.clamp((from - a):Dot(d) / length, 0, 1) else 0)
		local distance = (point - from).Magnitude
		if distance < bestDistance then
			best, bestDistance = point, distance
		end
		a = b
	end
	return best
end

-- Nearest ground, flat distance to its edge (0 inside) and the point of the edge to walk to. Heights count, so that
-- nobody is sent to a cave right under their feet.
function GroundMap.nearest(list: { Ground }, position: Vector3): (Ground?, number, Vector2?)
	local best: Ground? = nil
	local bestScore, bestDistance = math.huge, math.huge
	for _, ground in list do
		local gap = math.max(GroundMap.gap(ground, position.Y) - Grounds.height, 0)
		if boxDistance(ground, position.X, position.Z) + gap >= bestScore then
			continue
		end
		local distance = math.max(-GroundMap.depth(ground, position.X, position.Z), 0)
		if distance + gap < bestScore then
			best, bestScore, bestDistance = ground, distance + gap, distance
		end
	end
	if best == nil then
		return nil, math.huge, nil
	end
	return best, bestDistance, closestOn(best, position.X, position.Z)
end

-- Throwing ---------------------------------------------------------------------

-- Deepest point of a stretch, if nothing on it keeps the margin.
local function settle(ground: Ground, from: Vector2, way: Vector2, first: number, last: number): Vector2
	local best, bestDepth = from + way * first, -math.huge
	for t = first, last, STEP do
		local point = from + way * t
		local depth = GroundMap.depth(ground, point.X, point.Y)
		if depth >= Grounds.margin then
			best, bestDepth = point, math.huge -- as far as possible
		elseif depth > bestDepth then
			best, bestDepth = point, depth
		end
	end
	return best
end

local function lift(ground: Ground, point: Vector2, y: number): Vector3
	return Vector3.new(point.X, math.clamp(y, ground.minY, ground.maxY), point.Y)
end

-- Where a treat lands that is thrown from `position` towards `look` (any length, height ignored); nil = no ground there.
-- Order: a trace in front, the ground one stands in, the first ground in that direction within `reach`.
function GroundMap.aim(list: { Ground }, position: Vector3, look: Vector3, reach: number, traces: { Types.Trace }?): Types.GroundAim?
	local flat = Vector2.new(look.X, look.Z)
	local way = if flat.Magnitude > 0.01 then flat.Unit else Vector2.new(0, -1)
	local from = Vector2.new(position.X, position.Z)

	local near: { Ground } = {}
	for _, ground in list do
		if boxDistance(ground, from.X, from.Y) <= reach and GroundMap.gap(ground, position.Y) <= Grounds.height then
			table.insert(near, ground)
		end
	end
	if #near == 0 then
		return nil
	end
	local here = GroundMap.at(near, position)

	local found: Types.Trace? = nil
	local foundGround: Ground? = nil
	local foundDistance = math.huge
	for _, trace in traces or {} do
		local to = Vector2.new(trace.position.X, trace.position.Z) - from
		local distance = to.Magnitude
		local along = to:Dot(way)
		local side = math.abs(to.X * way.Y - to.Y * way.X)
		if distance > reach or distance >= foundDistance or side > Grounds.snap or (along < 0 and distance > Grounds.snap) then
			continue
		end
		for _, ground in near do
			if ground.id == trace.ground then
				found, foundGround, foundDistance = trace, ground, distance
			end
		end
	end
	if found and foundGround then
		return { ground = foundGround, point = found.position, inside = here == foundGround, trace = found.id }
	end

	if here then
		local point = settle(here, from, way, 0, Grounds.ahead)
		return { ground = here, point = lift(here, point, position.Y), inside = true }
	end

	for _, turn in FAN do
		local cos, sin = math.cos(turn), math.sin(turn)
		local ray = Vector2.new(way.X * cos - way.Y * sin, way.X * sin + way.Y * cos)
		for t = 0, reach, STEP do
			local spot = from + ray * t
			local ground = GroundMap.at(near, Vector3.new(spot.X, position.Y, spot.Y))
			if ground then
				local point = settle(ground, from, ray, t, math.min(t + Grounds.inward, reach))
				return { ground = ground, point = lift(ground, point, position.Y), inside = false }
			end
		end
	end
	return nil
end

return table.freeze(GroundMap)
