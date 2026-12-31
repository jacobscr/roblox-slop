--!strict
-- How the tiny creatures move, as pure functions of time and a seed (Config/Critters, CritterController).

local Route = require(script.Parent.Route)

local Flutter = {}

local TAU = 2 * math.pi

-- A fixed place for creature `index` of a zone, spread evenly over the disc.
function Flutter.home(seed: number, index: number, radius: number): Vector3
	local angle = index * 2.39996 + Route.chance(seed, 5) * TAU -- the golden angle never clumps
	local reach = radius * math.sqrt((index - 0.5) % 16 / 16)
	return Vector3.new(math.sin(angle) * reach, 0, math.cos(angle) * reach)
end

-- Lazy loops of something with wings. `size` = studs it strays.
function Flutter.wander(time: number, seed: number, size: number): Vector3
	local a = time * 0.55 + seed * 1.7
	return Vector3.new(
		(math.sin(a) + 0.4 * math.sin(a * 2.3 + seed)) * size * 0.7,
		(math.sin(a * 1.9 + seed) + 0.5 * math.sin(a * 3.7)) * size * 0.16,
		(math.cos(a * 0.8 + seed) + 0.4 * math.sin(a * 1.7)) * size * 0.7
	)
end

-- A fish swims a small round under water and jumps once in a while.
-- Returns the offset from its home (y from the surface), its yaw, its pitch and the number of jumps so far.
function Flutter.fish(time: number, seed: number): (Vector3, number, number, number)
	local period = 5 + Route.chance(seed, 11) * 5
	local round = time / period + Route.chance(seed, 12)
	local u = round % 1
	local angle = time * 0.5 + seed * 2.1
	local x, z = math.sin(angle) * 3, math.cos(angle) * 3
	local yaw = math.atan2(-math.cos(angle), math.sin(angle))
	local air = 1.1 / period
	if u < air then
		local w = u / air
		local height = 3 + Route.chance(seed, 13) * 2.5
		return Vector3.new(x, height * 4 * w * (1 - w) - 0.6, z), yaw, 1.1 * (1 - 2 * w), math.floor(round + 1 - air)
	end
	return Vector3.new(x, -0.6 - 0.3 * math.sin(math.min(1, (u - air) * 6) * math.pi / 2), z), yaw, 0, math.floor(round + 1 - air)
end

-- Bird `index` in a loose arrow that flies towards -Z: offset from the leader.
function Flutter.arrow(index: number, time: number): Vector3
	local row = math.floor(index / 2)
	local side = if index % 2 == 0 then 1 else -1
	return Vector3.new(
		side * row * 3 + 0.7 * math.sin(time * 1.1 + index),
		0.8 * math.sin(time * 0.9 + index * 1.7),
		row * 2.6 + 0.6 * math.sin(time * 0.7 + index * 2.9)
	)
end

-- Way of the flock in passage `index`: a point it crosses halfway and its flat direction.
function Flutter.passage(index: number, seed: number, aims: { Vector3 }, low: number, high: number): (Vector3, Vector3)
	local aim = aims[math.min(#aims, math.floor(Route.chance(index, seed) * #aims) + 1)]
	local angle = Route.chance(index, seed + 1) * TAU
	local height = low + Route.chance(index, seed + 2) * (high - low)
	return Vector3.new(aim.X, height, aim.Z), Vector3.new(math.sin(angle), 0, math.cos(angle))
end

return table.freeze(Flutter)
