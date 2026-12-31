--!strict
-- Bubble Meadow, stage 5: the plan of Meadow3Plan as a natural highland (docs/STIL.md, version B).
-- Built by tools/build_world.py meadow_highland. Until it replaces the old site it stands on the test stage.

local Kit = require(script.Parent.Kit)
local Plan = require(script.Parent.Meadow3Plan)
local Relief3 = require(script.Parent.Relief3)
local Landforms = require(script.Parent.Landforms)
local Highland = require(script.Parent.Highland)

local v2, v3 = Vector2.new, Vector3.new

local Site = {}
Site.ORIGIN = v3(-3000, 0, -3000)

-- Water ------------------------------------------------------------------------

local function bed(id: string): { Vector3 }
	for _, stream in Plan.WATER.streams do
		if stream.id == id then
			return stream.bed
		end
	end
	error("no stream " .. id)
end
local river = Highland.river(bed("RibbonRiver"), 16, 3.2, 2.8)
Site.river = river
Site.LAKE = -26
-- Still water in a box; only where the ground is lower than the surface. `z2`/`x1` ends at the sill of a fall.
Site.pools = {
	{ x1 = 186, x2 = 224, z1 = -292, z2 = -229, level = 91.4 }, -- spring
	{ x1 = 180, x2 = 230, z1 = -226, z2 = -209, level = 58 },
	{ x1 = 180, x2 = 230, z1 = -204, z2 = -175, level = 14 },
	{ x1 = 112, x2 = 304, z1 = -172, z2 = 100, level = Site.LAKE },
	{ x1 = 48, x2 = 78, z1 = -36, z2 = -8, level = -1.5 }, -- Still Pond
}
local little = { points = bed("LittleStream"), width = 8 }
Site.little = little

local shapes: { Relief3.Shape } = {}
for _, shape in Plan.SHAPES do
	if shape.kind == "river" and shape.width == 16 and #shape.points > 10 then
		table.insert(shapes, { kind = "river", points = river.points, width = 15, wall = 12 })
	elseif shape.kind == "basin" and shape.rz == 92 then
		-- the lake: a shelf to wade on around a deep middle
		table.insert(shapes, shape)
		table.insert(shapes, { kind = "basin", x = 200, z = -22, rx = 34, rz = 44, floor = -37, wall = 24 })
	elseif shape.kind == "plateau" and shape.x == 62 then
		table.insert(shapes, { kind = "plateau", x = 62, z = -22, rx = 11, rz = 11, edge = 7, top = -4.2 })
	else
		table.insert(shapes, shape)
	end
end
-- Sills hold the water back over every fall.
for _, sill in {
	{ v3(196, 90.4, -230), v3(214, 90.4, -230) }, { v3(190, 57, -210), v3(220, 57, -210) }, { v3(190, 13, -176), v3(220, 13, -176) },
} do
	table.insert(shapes, { kind = "ridge", points = sill, width = 4, flank = 5 })
end

local roads: { Relief3.Road } = {}
for _, road in Plan.ROADS do
	local copy = table.clone(road)
	copy.bed = nil
	table.insert(roads, copy)
end

-- Flat or exact places: here nothing bends and nothing bumps.
local keep: { { x: number, z: number, radius: number } } = {}
local function hold(x: number, z: number, radius: number)
	table.insert(keep, { x = x, z = z, radius = radius })
end
for _, slot in Plan.LANDMARK_SLOTS do
	if slot.radius <= 24 then
		hold(slot.x, slot.z, slot.radius * 0.8)
	end
end
for _, list in { Plan.SPOTS, Plan.LANDING_PADS } :: { any } do
	for _, one in list do
		hold(one.x, one.z, one.radius)
	end
end
hold(110, 208, 34) -- reed maze
hold(40, 72, 34) -- market, kiosk and book
hold(-6, 60, 26) -- spawn
hold(-65, 22, 40) -- rocket port
for _, bot in Plan.BOTS do
	hold(bot.x, bot.z, 6)
end
hold(205, -236, 34) -- the falls keep their steps
hold(205, -186, 34)

local spec: Relief3.Spec = {
	base = 0, discY = Plan.DISC_Y, seed = 11, border = Plan.BORDER, nature = { keep = keep },
	shapes = Relief3.withRoads(shapes, roads, 5),
}
Site.spec = spec

function Site.height(x: number, z: number): (number, number)
	return Relief3.heightAt(spec, x, z)
end

function Site.water(x: number, z: number, ground: number): number?
	local bx, bz = Relief3.bent(spec, "river", x, z)
	local level: number? = nil
	for _, pool in Site.pools do
		if x > pool.x1 and x < pool.x2 and z > pool.z1 and z < pool.z2 then
			level = pool.level
		end
	end
	local far, s, beyond = Highland.along(little.points, bx, bz)
	if far < 12 and not beyond and x < 200 then
		level = 91.4
	end
	far, s, beyond = Highland.along(river.points, bx, bz)
	if far < 22 and not beyond then
		level = Highland.levelOf(river, s)
	end
	return level
end

-- Ways -------------------------------------------------------------------------

local ways: { { points: { Vector3 }, half: number, x1: number, x2: number, z1: number, z2: number } } = {}
local function way(points: { Vector3 }, width: number)
	local one = { points = points, half = width / 2, x1 = math.huge, x2 = -math.huge, z1 = math.huge, z2 = -math.huge }
	for _, p in points do
		one.x1, one.x2 = math.min(one.x1, p.X - 14), math.max(one.x2, p.X + 14)
		one.z1, one.z2 = math.min(one.z1, p.Z - 14), math.max(one.z2, p.Z + 14)
	end
	table.insert(ways, one)
end
for _, path in Plan.VILLAGE_PATHS do
	local points = {}
	for _, p in path.points do
		table.insert(points, v3(p.X, 0, p.Y))
	end
	way(points, path.width)
end
for _, road in roads do
	way(road.points, road.width)
end

function Site.trod(x: number, z: number): number
	local nearest = 99
	for _, one in ways do
		if x > one.x1 and x < one.x2 and z > one.z1 and z < one.z2 then
			nearest = math.min(nearest, (Highland.along(one.points, x, z)) - one.half)
		end
	end
	return nearest
end

function Site.woods(x: number, z: number): number
	local much = 0
	for _, wood in { { -60, -215, 240, 84 }, { -220, -18, 96, 96 } } do
		local far = math.sqrt(((x - wood[1]) / wood[3]) ^ 2 + ((z - wood[2]) / wood[4]) ^ 2)
		much = math.max(much, math.clamp((1.1 - far) * 2.4, 0, 0.75))
	end
	return much
end

-- Rock in the air ----------------------------------------------------------------

local solids: { Landforms.Solid } = {}
for _, solid in Plan.SOLIDS do
	if solid.kind == "arch" then
		table.insert(solids, { kind = "arch", from = solid.from, to = solid.to, rise = solid.rise, thick = solid.radius * 1.15 })
	else
		table.insert(solids, { kind = "island", x = solid.x, z = solid.z, top = solid.top, rx = solid.rx, rz = solid.rz, depth = solid.depth * 1.25 })
	end
end
Site.solids = solids

-- Wider than drawn: a mouth of three voxels is a square hole.
Site.caves = {} :: { Kit.Cave }
for _, cave in Plan.CAVES do
	local copy: any = table.clone(cave)
	if copy.kind == "tunnel" then
		copy.width += 4
		copy.height += 3
	elseif copy.kind == "shaft" then
		copy.radius += 1.5
	end
	table.insert(Site.caves, copy)
end

function Site.terrain(origin: Vector3): { [string]: number }
	return Highland.build(origin, {
		half = 360, bottom = -104, top = 152, seed = 11,
		height = Site.height, water = Site.water, woods = Site.woods, trod = Site.trod,
		solids = Landforms.solids(solids, 11, { icing = 1.4, band = 7 }),
		caves = Site.caves,
	})
end

function Site.build(options: any): any
	local context = Kit.begin("meadow_highland", Site.ORIGIN)
	context.ceiling = Plan.CEILING
	local clock = os.clock()
	local count = Site.terrain(Site.ORIGIN)
	Kit.warn(context, string.format("terrain %.1f s, %d columns, %d wet, %d rock", os.clock() - clock, count.columns, count.wet, count.rock))
	return Kit.stats(context)
end

return Site
