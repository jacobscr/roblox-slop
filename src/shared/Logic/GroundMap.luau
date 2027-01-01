--!strict
-- Geometry of the large catch grounds. Server and client ask the same functions, so the button never promises something
-- the server refuses. Flat in x and z; a height range keeps caves apart from the meadow above them.

local Types = require(script.Parent.Parent.Types)
local Grounds = require(script.Parent.Parent.Config.Grounds)

type Shape = Types.GroundShape
type Ground = Types.Ground

local STEP = 1 -- studs between two looks along a throw
local FAN = { 0, math.rad(10), math.rad(-10), math.rad(20), math.rad(-20) } -- one need not aim exactly

local GroundMap = {}

-- Building --------------------------------------------------------------------

-- "x,z x,z x,z" -> points, or nil if it is not a polygon.
function GroundMap.parse(text: string): { Vector2 }?
	local points: { Vector2 } = {}
	for word in string.gmatch(text, "%S+") do
		local x, z = string.match(word, "^(%-?[%d%.]+),(%-?[%d%.]+)$")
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

local function outlineOf(shape: Shape): { Vector2 }
	if shape.outline then
		return shape.outline
	end
	local half = assert(shape.half, "GroundMap: a shape needs an outline, a radius or a half size")
	local cos, sin = math.cos(shape.yaw or 0), math.sin(shape.yaw or 0)
	local points: { Vector2 } = {}
	for _, corner in { Vector2.new(-1, -1), Vector2.new(1, -1), Vector2.new(1, 1), Vector2.new(-1, 1) } do
		local x, z = corner.X * half.X, corner.Y * half.Y
		table.insert(points, shape.center + Vector2.new(x * cos + z * sin, z * cos - x * sin))
	end
	return points
end

-- One ground from its parts. `area` adds them up, so overlapping parts count twice; it only orders grounds.
function GroundMap.ground(id: string, habitat: string, parts: { Shape }): Ground
	local low, high = Vector2.new(math.huge, math.huge), Vector2.new(-math.huge, -math.huge)
	local shapes: { Shape } = {}
	local area = 0
	for _, part in parts do
		local shape = table.clone(part)
		if shape.radius then
			local reach = Vector2.new(shape.radius, shape.radius)
			low, high = low:Min(shape.center - reach), high:Max(shape.center + reach)
			area += math.pi * shape.radius * shape.radius
		else
			local outline = outlineOf(shape)
			shape.outline = outline
			for _, point in outline do
				low = low:Min(point)
				high = high:Max(point)
			end
			area += polygonArea(outline)
		end
		table.insert(shapes, shape)
	end
	return { id = id, habitat = habitat, shapes = shapes, low = low, high = high, area = area }
end

-- Measuring ------------------------------------------------------------------

local function segmentDistance(x: number, z: number, a: Vector2, b: Vector2): number
	local dx, dz = b.X - a.X, b.Y - a.Y
	local length = dx * dx + dz * dz
	local t = if length > 0 then math.clamp(((x - a.X) * dx + (z - a.Y) * dz) / length, 0, 1) else 0
	local ox, oz = x - a.X - dx * t, z - a.Y - dz * t
	return math.sqrt(ox * ox + oz * oz)
end

local function shapeDepth(shape: Shape, x: number, z: number): number
	if shape.radius then
		local dx, dz = x - shape.center.X, z - shape.center.Y
		return shape.radius - math.sqrt(dx * dx + dz * dz)
	end
	local points = shape.outline :: { Vector2 }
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

-- Studs to the edge: positive inside, negative outside.
function GroundMap.depth(ground: Ground, x: number, z: number): number
	local best = -math.huge
	for _, shape in ground.shapes do
		best = math.max(best, shapeDepth(shape, x, z))
	end
	return best
end

-- How far a height is above or below the cover; 0 = inside its range.
function GroundMap.gap(ground: Ground, y: number): number
	local best = math.huge
	for _, shape in ground.shapes do
		best = math.min(best, math.max(shape.low - y, y - shape.high, 0))
	end
	return best
end

local function boxDistance(ground: Ground, x: number, z: number): number
	local dx = math.max(ground.low.X - x, x - ground.high.X, 0)
	local dz = math.max(ground.low.Y - z, z - ground.high.Y, 0)
	return math.sqrt(dx * dx + dz * dz)
end

-- The ground around a position. Where two overlap, the one on the player's level wins, then the smaller one.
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
		if best == nil or gap < bestGap or (gap == bestGap and ground.area < best.area) then
			best, bestGap = ground, gap
		end
	end
	return best
end

local function closestOn(ground: Ground, x: number, z: number): Vector2
	local best: Vector2, bestDistance: number = ground.shapes[1].center, math.huge
	local function offer(point: Vector2)
		local distance = (point - Vector2.new(x, z)).Magnitude
		if distance < bestDistance then
			best, bestDistance = point, distance
		end
	end
	for _, shape in ground.shapes do
		if shape.radius then
			local off = Vector2.new(x, z) - shape.center
			offer(shape.center + (if off.Magnitude > 0 then off.Unit else Vector2.new(1, 0)) * shape.radius)
		else
			local points = shape.outline :: { Vector2 }
			local a = points[#points]
			for _, b in points do
				local d = b - a
				local length = d:Dot(d)
				offer(a + d * (if length > 0 then math.clamp((Vector2.new(x, z) - a):Dot(d) / length, 0, 1) else 0))
				a = b
			end
		end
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
	local best, bestGap = y, math.huge
	for _, shape in ground.shapes do
		local height = math.clamp(y, shape.low, shape.high)
		if math.abs(height - y) < bestGap then
			best, bestGap = height, math.abs(height - y)
		end
	end
	return Vector3.new(point.X, best, point.Y)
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
