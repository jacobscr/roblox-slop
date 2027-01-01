--!strict
-- Landforms for "Gelaende Fassung 3": cliffs with ledges, ridges, gorges, a crater lake, rock spires, a mountain with a
-- spiral path, and everything a height field cannot say (floating islands, rock arches, overhangs, falls).
-- Pure numbers up to the last section; only `stampSolids` and `carve` touch Workspace.Terrain. Data: Meadow3Plan.
-- tools/relief3_check.py holds the same formulas in Python. Change both or neither.
--
-- WIRING INTO Kit.terrain (docs/integration/meadow3.md has the whole order of work)
--   1. Kit.TerrainSpec gets one optional field:
--          height: ((x: number, z: number) -> (number, number))?,
--   2. Kit.heightAt starts with one line:
--          if spec.height then return spec.height(x, z) end
--      Kit.terrain, its cliff look and MeadowOutskirts all go through Kit.heightAt, so nothing else changes.
--   3. Meadow3Plan.TERRAIN already carries `height` (it calls Relief3.heightAt) and an empty `shapes` list.
--   4. Caves stay in Kit: Meadow3Plan.CAVES uses Kit's own kinds (dome, tunnel, shaft), Kit.terrain hollows them out.
--   5. Relief3.stampSolids(context.origin, Meadow3Plan.SOLIDS, slots) runs LAST, after paths, props and scenes stand:
--      Kit.ground looks down from above and would otherwise put trees on the floating islands instead of under them.
--
-- ORDER. Shapes are applied one after the other, like in Kit:
--   mound                adds to the ground
--   plateau, ramp, road  pull the ground to their height, up or down
--   ridge, steps, spire, spiral   only raise (they never dig into something higher)
--   river, basin         only lower (they never fill something deeper)
--
-- RESOLUTION. Voxels are 4 studs. A cliff needs `cliff`/`flank`/`wall` of 6 or more, a ledge or ridge 8 or more, a cave
-- roof 7 or more, otherwise it melts. That is also why every edge is a soft curve and not a sharp one.

local Workspace = game:GetService("Workspace")

export type Shape =
	{ kind: "mound", x: number, z: number, rx: number, rz: number, height: number }
	| { kind: "plateau", x: number, z: number, rx: number, rz: number, top: number, edge: number }
	| { kind: "ramp", x1: number, z1: number, y1: number, x2: number, z2: number, y2: number, width: number }
	-- Long hill or wall of rock. The heights of the points are the crest.
	| { kind: "ridge", points: { Vector3 }, width: number, flank: number }
	-- Hill around a line (one point = round) that falls in `count` cliffs with ledges between them, down to `foot`.
	-- `tread` = ledge plus cliff, `cliff` = the steep part of it, `wobble` = how far the edge swings in and out.
	| { kind: "steps", points: { Vector3 }, radius: number, foot: number, count: number, tread: number, cliff: number, wobble: number? }
	-- Gorge or river bed, heights are the floor. With `shelf` the wall has a ledge `up` studs over the floor.
	| { kind: "river", points: { Vector3 }, width: number, wall: number, shelf: { up: number, width: number }? }
	-- Crater: the ground inside drops to `floor`, the wall stands outside the ellipse.
	| { kind: "basin", x: number, z: number, rx: number, rz: number, floor: number, wall: number }
	| { kind: "spire", x: number, z: number, radius: number, top: number, flank: number }
	-- Mountain made of one path that winds up, clockwise on the map. `start` = compass-like angle in degrees, 0 = east,
	-- 90 = south. r1, y1 at the bottom, r2, y2 at the top; `width` of the path, `cliff` between two turns.
	-- Needs (r1 - r2) / turns >= width + cliff and r2 > width / 2 + cliff.
	| Spiral
	-- Bed of a way: cut and fill, so the slope of a way is exactly the slope of its points.
	| { kind: "road", points: { Vector3 }, width: number, shoulder: number }
	| { kind: "bank", at: Vector3, out: Vector3, half: number, reach: number, fall: number } -- end of a bridge: level land in front of it, air below its planks

export type Spiral = { kind: "spiral", x: number, z: number, r1: number, r2: number, y1: number, y2: number, turns: number, start: number, width: number, cliff: number }
export type BorderPoint = { x: number, z: number, kind: string, top: number }
-- With `nature` the drawn shapes get what a real highland has: bent outlines, terraces that run out into slopes, soft
-- bumps. Ways keep their exact height, and so does everything inside the `keep` circles. The Python check knows only
-- the drawn shapes.
-- `swell` = height of wide waves in the open land, `after` = the shape before which all bumps come (default: the first way).
export type Nature = { keep: { { x: number, z: number, radius: number } }, swell: number?, after: any }
export type Spec = { base: number, discY: number, seed: number, shapes: { Shape }, border: { BorderPoint }, ragged: boolean?, stacks: { Stack }?, nature: Nature? }
export type Stack = { x: number, z: number, radius: number, top: number } -- rock that broke off and stands alone in the clouds

-- Rock that hangs in the air. With `parts` it is built from parts and stampSolids leaves it out. `top` and the points are heights of the walkable surface.
export type Solid =
	-- Flat bowl of earth: floating island, or an overhang if it sits half inside a cliff. `dome` = how much the middle rises.
	{ kind: "island", id: string, x: number, z: number, top: number, rx: number, rz: number, depth: number, dome: number, slot: string, parts: boolean? }
	-- Bridge of rock, `rise` studs higher in the middle than the straight line; width and thickness = 2 * radius.
	| { kind: "arch", id: string, from: Vector3, to: Vector3, rise: number, radius: number, slot: string, parts: boolean? }
export type Cave = -- the same as Kit.Cave
	{ kind: "dome", x: number, z: number, floor: number, rx: number, ry: number, rz: number }
	| { kind: "tunnel", points: { Vector3 }, width: number, height: number }
	| { kind: "shaft", x: number, z: number, radius: number, from: number, to: number }

export type Road = { name: string, width: number, points: { Vector3 }, stones: boolean?, bed: boolean? }
export type FlatPath = { name: string, width: number, points: { Vector2 }, stones: boolean? } -- the same as Kit.Path
export type Fall = { lip: Vector3, foot: Vector3, drop: number }

local Relief3 = {}

local VOXEL = 4
local SURFACE_OFFSET = 2 -- as in Kit: the rendered surface lies that much above the written one
local SIDE_GROW = 1.5
local ARCH_PIECES = 12

-- Plane geometry -------------------------------------------------------------

local function smoothstep(a: number, b: number, x: number): number
	local t = math.clamp((x - a) / (b - a), 0, 1)
	return t * t * (3 - 2 * t)
end

local function segmentDistance(x: number, z: number, x1: number, z1: number, x2: number, z2: number): (number, number)
	local dx, dz = x2 - x1, z2 - z1
	local square = dx * dx + dz * dz
	local t = if square > 0 then math.clamp(((x - x1) * dx + (z - z1) * dz) / square, 0, 1) else 0
	local ex, ez = x - (x1 + dx * t), z - (z1 + dz * t)
	return math.sqrt(ex * ex + ez * ez), t
end

-- Distance to a line of points and the height of the line at the nearest place.
local function lineDistance(points: { Vector3 }, x: number, z: number): (number, number)
	local first = points[1]
	if #points == 1 then
		return math.sqrt((x - first.X) ^ 2 + (z - first.Z) ^ 2), first.Y
	end
	local nearest, height = math.huge, first.Y
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local side, t = segmentDistance(x, z, a.X, a.Z, b.X, b.Z)
		if side < nearest then
			nearest, height = side, a.Y + (b.Y - a.Y) * t
		end
	end
	return nearest, height
end

local function ellipse(x: number, z: number, cx: number, cz: number, rx: number, rz: number): number
	return math.sqrt(((x - cx) / rx) ^ 2 + ((z - cz) / rz) ^ 2)
end

local function insideBorder(border: { BorderPoint }, x: number, z: number): boolean
	local inside = false
	local previous = border[#border]
	for _, point in border do
		if (point.z > z) ~= (previous.z > z) then
			if x < (previous.x - point.x) * (z - point.z) / (previous.z - point.z) + point.x then
				inside = not inside
			end
		end
		previous = point
	end
	return inside
end

-- Soft bays and noses in a cliff line, the same on every build.
local function swing(x: number, z: number): number
	return math.sin(x / 19 + z / 43) * math.cos(z / 23 - x / 51)
end

-- One evaluator per kind: ground before -> ground after ------------------------

local function raise(height: number, target: number, amount: number): number
	return height + math.max(target - height, 0) * amount
end

local function lower(height: number, target: number, amount: number): number
	return height + math.min(target - height, 0) * amount
end

local function evaluate(shape: Shape, height: number, x: number, z: number, soft: number?): number
	if shape.kind == "mound" then
		return height + shape.height * (1 - smoothstep(0, 1, ellipse(x, z, shape.x, shape.z, shape.rx, shape.rz)))
	elseif shape.kind == "plateau" then
		local out = (ellipse(x, z, shape.x, shape.z, shape.rx, shape.rz) - 1) * math.min(shape.rx, shape.rz)
		return height + (shape.top - height) * (1 - smoothstep(0, shape.edge, out))
	elseif shape.kind == "ramp" then
		local side, t = segmentDistance(x, z, shape.x1, shape.z1, shape.x2, shape.z2)
		local target = shape.y1 + (shape.y2 - shape.y1) * t
		return height + (target - height) * (1 - smoothstep(shape.width / 2, shape.width / 2 + 4, side))
	elseif shape.kind == "ridge" then
		local side, crest = lineDistance(shape.points, x, z)
		return raise(height, crest, 1 - smoothstep(shape.width / 2, shape.width / 2 + shape.flank, side))
	elseif shape.kind == "steps" then
		local side, top = lineDistance(shape.points, x, z)
		local out = side - shape.radius + (shape.wobble or 0) * swing(x, z)
		local rise = (top - shape.foot) / shape.count
		local target = top
		-- `soft` 1 = the terraces melt into one long slope
		local cliff = shape.cliff + (shape.tread * 1.15 - shape.cliff) * (soft or 0)
		for step = 1, shape.count do
			target -= rise * smoothstep(step * shape.tread - cliff, step * shape.tread, out)
		end
		local reach = shape.count * shape.tread
		return raise(height, target, 1 - smoothstep(reach, reach + shape.cliff, out))
	elseif shape.kind == "river" then
		local side, floor = lineDistance(shape.points, x, z)
		local half = shape.width / 2
		local shelf = shape.shelf
		if shelf then
			local foot = half + shape.wall / 2
			local target = floor + shelf.up * smoothstep(half, foot, side)
			return lower(height, target, 1 - smoothstep(foot + shelf.width, foot + shelf.width + shape.wall / 2, side))
		end
		return lower(height, floor, 1 - smoothstep(half, half + shape.wall, side))
	elseif shape.kind == "basin" then
		local out = (ellipse(x, z, shape.x, shape.z, shape.rx, shape.rz) - 1) * math.min(shape.rx, shape.rz)
		return lower(height, shape.floor, 1 - smoothstep(0, shape.wall, out))
	elseif shape.kind == "spire" then
		local side = math.sqrt((x - shape.x) ^ 2 + (z - shape.z) ^ 2)
		return raise(height, shape.top, 1 - smoothstep(shape.radius, shape.radius + shape.flank, side))
	elseif shape.kind == "spiral" then
		local dx, dz = x - shape.x, z - shape.z
		local reach = math.sqrt(dx * dx + dz * dz)
		local part = (math.deg(math.atan2(dz, dx)) - shape.start) % 360 / 360
		-- Every turn is a round plateau that lies on the turn below it.
		for turn = 0, math.ceil(shape.turns) do
			local t = (turn + part) / shape.turns
			if t > 1 then
				break
			end
			local edge = shape.r1 + (shape.r2 - shape.r1) * t + shape.width / 2
			-- a wide wall gets a ledge halfway down, at changing height
			local out = math.clamp((reach - edge) / shape.cliff, 0, 1)
			local half = 0.5 + 0.22 * math.sin(part * 31 + turn * 2)
			local fall = if shape.cliff < 14 then smoothstep(0, 1, out) else half * smoothstep(0, 0.4, out) + (1 - half) * smoothstep(0.62, 1, out)
			height = raise(height, shape.y1 + (shape.y2 - shape.y1) * t, 1 - fall)
		end
		local summit = shape.r2 - shape.width / 2 - shape.cliff
		return raise(height, shape.y2, 1 - smoothstep(summit, summit + shape.cliff, reach))
	elseif shape.kind == "bank" then
		local dx, dz = x - shape.at.X, z - shape.at.Z
		local along, side = dx * shape.out.X + dz * shape.out.Z, math.abs(dx * shape.out.Z - dz * shape.out.X)
		if along >= 0 then
			return height + (shape.at.Y - height) * (1 - smoothstep(shape.half, shape.half + 4, side)) * (1 - smoothstep(shape.reach, shape.reach + 5, along))
		end
		local deck = shape.at.Y + shape.fall * along
		return lower(height, deck - math.clamp((-along - 1) * 0.5, 0, 3.5), (1 - smoothstep(shape.half, shape.half + 3, side)) * (1 - smoothstep(11, 15, -along)))
	else
		local side, target = lineDistance(shape.points, x, z)
		return height + (target - height) * (1 - smoothstep(shape.width / 2, shape.width / 2 + shape.shoulder, side))
	end
end

-- Boxes around the shapes: most of them are far away from any given column.
type Box = { x1: number, x2: number, z1: number, z2: number }
local boxes: { [Shape]: Box } = setmetatable({}, { __mode = "k" }) :: any

local function around(points: { Vector3 }, reach: number): Box
	local box = { x1 = math.huge, x2 = -math.huge, z1 = math.huge, z2 = -math.huge }
	for _, point in points do
		box.x1, box.x2 = math.min(box.x1, point.X - reach), math.max(box.x2, point.X + reach)
		box.z1, box.z2 = math.min(box.z1, point.Z - reach), math.max(box.z2, point.Z + reach)
	end
	return box
end

local function boxOf(shape: Shape): Box
	if shape.kind == "mound" then
		return { x1 = shape.x - shape.rx, x2 = shape.x + shape.rx, z1 = shape.z - shape.rz, z2 = shape.z + shape.rz }
	elseif shape.kind == "plateau" or shape.kind == "basin" then
		local edge = if shape.kind == "plateau" then shape.edge else shape.wall
		local grow = 1 + edge / math.min(shape.rx, shape.rz)
		local rx, rz = shape.rx * grow, shape.rz * grow
		return { x1 = shape.x - rx, x2 = shape.x + rx, z1 = shape.z - rz, z2 = shape.z + rz }
	elseif shape.kind == "ramp" then
		return around({ Vector3.new(shape.x1, 0, shape.z1), Vector3.new(shape.x2, 0, shape.z2) }, shape.width / 2 + 4)
	elseif shape.kind == "ridge" then
		return around(shape.points, shape.width / 2 + shape.flank)
	elseif shape.kind == "steps" then
		return around(shape.points, shape.radius + shape.count * shape.tread + shape.cliff + (shape.wobble or 0))
	elseif shape.kind == "river" then
		return around(shape.points, shape.width / 2 + shape.wall + (if shape.shelf then shape.shelf.width else 0))
	elseif shape.kind == "bank" then
		return around({ shape.at }, shape.half + shape.reach + 16)
	elseif shape.kind == "spire" then
		return around({ Vector3.new(shape.x, 0, shape.z) }, shape.radius + shape.flank)
	elseif shape.kind == "spiral" then
		return around({ Vector3.new(shape.x, 0, shape.z) }, shape.r1 + shape.width / 2 + shape.cliff)
	else
		return around(shape.points, shape.width / 2 + shape.shoulder)
	end
end

-- How far the outline of a kind follows the bending of the land. The path mountain stays exact, its path is its shape.
local BEND: { [string]: number } = { mound = 1, ridge = 0.9, steps = 1.3, plateau = 0.5, river = 0.45, basin = 0.7, spire = 0.5, spiral = 0, ramp = 0, road = 0, bank = 0 }

local function wave(x: number, z: number, size: number, seed: number): number
	return math.clamp(math.noise(x / size, z / size, seed), -1, 1)
end

-- 0 inside the circles, 1 away from them.
local function free(nature: Nature, x: number, z: number): number
	local most = 1
	for _, circle in nature.keep do
		local dx, dz = x - circle.x, z - circle.z
		local reach = circle.radius + 14
		if math.abs(dx) < reach and math.abs(dz) < reach then
			most = math.min(most, smoothstep(circle.radius, reach, math.sqrt(dx * dx + dz * dz)))
		end
	end
	return most
end

-- Where a river, lake or anything else has to follow the bent land: the place to look up for a kind of shape.
function Relief3.bent(spec: Spec, kind: string, x: number, z: number): (number, number)
	local nature = spec.nature
	if not nature then
		return x, z
	end
	local much = BEND[kind] * free(nature, x, z)
	return x + (wave(x, z, 44, spec.seed + 0.3) * 13 + wave(x, z, 17, spec.seed + 4.3) * 4) * much,
		z + (wave(x, z, 44, spec.seed + 8.7) * 13 + wave(x, z, 17, spec.seed + 12.7) * 4) * much
end

-- Height of the ground and distance outside the border (0 inside). The border part is the one of Kit.heightAt.
-- With `ragged` also, outside: studs to the broken edge (negative = still rock) and the height of the land up there, for
-- a wall with real overhangs (Highland.build).
function Relief3.heightAt(spec: Spec, x: number, z: number): (number, number, number?, number?)
	local height = spec.base
	local nature = spec.nature
	local bendX, bendZ, soft, open = 0, 0, 0, 0
	if nature then
		bendX, bendZ = Relief3.bent(spec, "mound", x, z)
		bendX -= x
		bendZ -= z
		open = free(nature, x, z)
		soft = smoothstep(-0.05, 0.4, wave(x, z, 62, spec.seed + 21)) * open
	end
	local bumped = false
	for _, shape in spec.shapes do
		local box = boxes[shape]
		if box == nil then
			box = boxOf(shape)
			boxes[shape] = box
		end
		if nature and not bumped and (shape.kind == "road" or shape == nature.after) then
			-- all landforms are done: bumps now, the beds of the ways on top of them
			bumped = true
			height += (wave(x, z, 33, spec.seed + 30) * 4.2 + wave(x, z, 14, spec.seed + 31) * 1.7 + wave(x, z, 71, spec.seed + 33) * (nature.swell or 0)) * open * smoothstep(-24, -8, height)
		end
		local much = if nature then BEND[shape.kind] else 0
		local px, pz = x + bendX * much, z + bendZ * much
		if px >= box.x1 and px <= box.x2 and pz >= box.z1 and pz <= box.z2 then
			height = evaluate(shape, height, px, pz, soft)
		end
	end
	if insideBorder(spec.border, x, z) then
		return height, 0
	end
	local outside = math.huge
	local sum, weights = 0, 0
	for index, point in spec.border do
		local after = spec.border[index % #spec.border + 1]
		local distance = segmentDistance(x, z, point.x, point.z, after.x, after.z)
		local weight = 1 / (distance + 2) ^ 4
		sum += point.top * weight
		weights += weight
		outside = math.min(outside, distance)
	end
	height += sum / weights * smoothstep(0, 20, outside)
	height += math.noise(x / 22, z / 22, spec.seed) * 4 * smoothstep(6, 16, outside)
	if spec.ragged then -- seen from above no straight edge: tongues and bays, and nothing below them but cloud
		local reach = math.clamp(30 + wave(x, z, 64, spec.seed + 51) * 46 + wave(x, z, 21, spec.seed + 52) * 9, 5, 52)
		local edge, top = outside - reach, height
		for _, stack in spec.stacks or {} do
			local dx, dz = x - stack.x, z - stack.z
			local away = math.sqrt(dx * dx + dz * dz) - stack.radius * (1 + wave(x, z, 15, spec.seed + 53) * 0.5)
			if away < edge then
				edge, top = away, stack.top + wave(x, z, 12, spec.seed + 54) * 4 + math.min(-away, 10) * 0.4
			end
		end
		height = top + (spec.discY - 60 - top) * smoothstep(-8, 9, edge)
		return height, outside, edge, top
	else
		height += (spec.discY - 4 - height) * smoothstep(26, 46, outside)
	end
	return height, outside
end

-- Ways -------------------------------------------------------------------------

-- Points in the middle of the path of a spiral, one every `degrees`.
function Relief3.spiralPoints(shape: Spiral, degrees: number): { Vector3 }
	local points: { Vector3 } = {}
	local count = math.ceil(shape.turns * 360 / degrees)
	for index = 0, count do
		local t = index / count
		local angle = math.rad(shape.start + shape.turns * 360 * t)
		local reach = shape.r1 + (shape.r2 - shape.r1) * t
		table.insert(points, Vector3.new(
			shape.x + math.cos(angle) * reach,
			shape.y1 + (shape.y2 - shape.y1) * t,
			shape.z + math.sin(angle) * reach
		))
	end
	return points
end

-- The landforms plus a bed for every way that does not say bed = false.
function Relief3.withRoads(shapes: { Shape }, roads: { Road }, shoulder: number): { Shape }
	local all = table.clone(shapes)
	for _, road in roads do
		if road.bed ~= false then
			table.insert(all, { kind = "road", points = road.points, width = road.width + 2, shoulder = shoulder })
		end
	end
	return all
end

-- The list for Kit.paths: the ways of the village first, then all roads without their heights.
function Relief3.paths(village: { FlatPath }, roads: { Road }): { FlatPath }
	local all = table.clone(village)
	for _, road in roads do
		local flat: { Vector2 } = {}
		for _, point in road.points do
			table.insert(flat, Vector2.new(point.X, point.Z))
		end
		table.insert(all, { name = road.name, width = road.width, points = flat, stones = road.stones })
	end
	return all
end

-- Water ------------------------------------------------------------------------

-- Surface of a stream: `depth` over the real bed every `step` studs, and never uphill. For Big.stream.
function Relief3.streamLine(spec: Spec, points: { Vector3 }, depth: number, step: number): { Vector3 }
	local line: { Vector3 } = {}
	local lowest = math.huge
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local flat = Vector3.new(b.X - a.X, 0, b.Z - a.Z).Magnitude
		local count = math.max(math.round(flat / step), 1)
		for part = if index == 1 then 0 else 1, count do
			local at = a:Lerp(b, part / count)
			local bed = Relief3.heightAt(spec, at.X, at.Z)
			lowest = math.min(lowest, bed + depth)
			table.insert(line, Vector3.new(at.X, lowest, at.Z))
		end
	end
	return line
end

-- Places where such a line drops by at least `drop` studs on a slope steeper than 45 degrees: one entry per waterfall.
function Relief3.falls(line: { Vector3 }, drop: number): { Fall }
	local found: { Fall } = {}
	local lip: Vector3? = nil
	for index = 1, #line do
		local here, after = line[index], line[index + 1]
		local steep = after ~= nil and here.Y - after.Y > Vector3.new(after.X - here.X, 0, after.Z - here.Z).Magnitude
		if steep then
			lip = lip or here
		elseif lip then
			if lip.Y - here.Y >= drop then
				table.insert(found, { lip = lip, foot = here, drop = lip.Y - here.Y })
			end
			lip = nil
		end
	end
	return found
end

-- Rock in the air ----------------------------------------------------------------

function Relief3.archPoints(from: Vector3, to: Vector3, rise: number, pieces: number): { Vector3 }
	local points = {}
	for index = 0, pieces do
		local t = index / pieces
		table.insert(points, from:Lerp(to, t) + Vector3.new(0, 4 * rise * t * (1 - t), 0))
	end
	return points
end

local function solidBox(solid: Solid): (Vector3, Vector3)
	if solid.kind == "island" then
		return Vector3.new(solid.x - solid.rx, solid.top - solid.depth, solid.z - solid.rz),
			Vector3.new(solid.x + solid.rx, solid.top + solid.dome, solid.z + solid.rz)
	end
	local reach = Vector3.one * solid.radius
	local low = solid.from:Min(solid.to) - reach - Vector3.new(0, solid.radius, 0)
	return low, solid.from:Max(solid.to) + reach + Vector3.new(0, math.max(solid.rise, 0), 0)
end

-- Distance to the rock, negative inside. `line` = archPoints of an arch.
local function solidDistance(solid: Solid, line: { Vector3 }, x: number, y: number, z: number): number
	if solid.kind == "island" then
		local flat = ellipse(x, z, solid.x, solid.z, solid.rx, solid.rz)
		local surface = solid.top + solid.dome * math.max(1 - flat * flat, 0)
		local down = math.max(solid.top - y, 0) / solid.depth
		local bowl = (math.sqrt(flat * flat + down * down) - 1) * math.min(solid.rx, solid.rz, solid.depth)
		return math.max(bowl + SIDE_GROW, y - surface + SURFACE_OFFSET)
	end
	local nearest = math.huge
	for index = 1, #line - 1 do
		local a, b = line[index], line[index + 1]
		local along = b - a
		local offset = Vector3.new(x, y + solid.radius, z) - a -- the points are the walkable top, the middle lies below
		local t = math.clamp(offset:Dot(along) / along:Dot(along), 0, 1)
		nearest = math.min(nearest, (offset - along * t).Magnitude)
	end
	return nearest - solid.radius + SURFACE_OFFSET
end

-- Studio ---------------------------------------------------------------------------

-- Adds islands, arches and overhangs to the finished terrain; what is already there stays. `slots` = TERRAIN.slots.
-- Reads and writes the same channels as Kit.terrain. NOT TESTED: that ReadVoxelChannels knows SolidMaterialIndex.
function Relief3.stampSolids(origin: Vector3, solids: { Solid }, slots: { [string]: { slot: number } })
	local terrain = Workspace.Terrain :: any
	for _, solid in solids do
		if solid.parts then
			continue
		end
		local line = if solid.kind == "arch" then Relief3.archPoints(solid.from, solid.to, solid.rise, ARCH_PIECES) else {}
		local low, high = solidBox(solid)
		-- The grid of Kit.terrain: whole multiples of 4 from the origin of the site.
		local x1, y1, z1 = low.X // VOXEL * VOXEL - VOXEL, low.Y // VOXEL * VOXEL - VOXEL, low.Z // VOXEL * VOXEL - VOXEL
		local corner = Vector3.new(x1, y1, z1)
		local size = Vector3.new(
			math.ceil((high.X - x1) / VOXEL) + 1,
			math.ceil((high.Y - y1) / VOXEL) + 1,
			math.ceil((high.Z - z1) / VOXEL) + 1
		)
		local region = Region3.new(origin + corner, origin + corner + size * VOXEL)
		local channels = terrain:ReadVoxelChannels(region, VOXEL, { "SolidMaterialIndex", "SolidOccupancy" })
		local materials, occupancy = channels.SolidMaterialIndex, channels.SolidOccupancy
		local slot = slots[solid.slot].slot
		for i = 1, size.X do
			for j = 1, size.Y do
				for k = 1, size.Z do
					local x, y, z = x1 + (i - 0.5) * VOXEL, y1 + (j - 0.5) * VOXEL, z1 + (k - 0.5) * VOXEL
					local fill = math.clamp(0.5 - solidDistance(solid, line, x, y, z) / VOXEL, 0, 1)
					if fill > occupancy[i][j][k] then
						occupancy[i][j][k], materials[i][j][k] = fill, slot
					end
				end
			end
		end
		terrain:WriteVoxelChannels(region, VOXEL, { SolidMaterialIndex = materials, SolidOccupancy = occupancy })
		task.wait()
	end
end

-- Balls of air for a cave: only to open or widen one afterwards without a new build of the whole terrain. The normal
-- way is Kit.terrain, which also paints the walls.
function Relief3.carve(origin: Vector3, cave: Cave)
	local terrain = Workspace.Terrain :: Terrain
	local function ball(at: Vector3, radius: number)
		terrain:FillBall(origin + at, radius, Enum.Material.Air)
	end
	if cave.kind == "tunnel" then
		local radius = math.min(cave.width, cave.height) / 2
		for index = 1, #cave.points - 1 do
			local a, b = cave.points[index], cave.points[index + 1]
			local count = math.ceil((b - a).Magnitude / (radius / 2))
			for step = 0, count do
				ball(a:Lerp(b, step / count) + Vector3.new(0, radius, 0), radius)
			end
		end
	elseif cave.kind == "shaft" then
		for y = cave.from + cave.radius, cave.to, cave.radius / 2 do
			ball(Vector3.new(cave.x, y, cave.z), cave.radius)
		end
	else
		-- A chamber: rings of balls that all stand on the floor.
		local radius = cave.ry / 2
		for ring = 0, 3 do
			local reach = ring / 3
			for index = 1, math.max(ring * 8, 1) do
				local angle = index / math.max(ring * 8, 1) * 2 * math.pi
				local x = cave.x + math.cos(angle) * reach * math.max(cave.rx - radius, 0)
				local z = cave.z + math.sin(angle) * reach * math.max(cave.rz - radius, 0)
				ball(Vector3.new(x, cave.floor + radius, z), radius)
			end
		end
	end
end

return table.freeze(Relief3)
