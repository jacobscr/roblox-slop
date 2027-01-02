--!strict
-- Bubble Meadow, stage 5: the plan of Meadow3Plan as a natural highland (docs/STIL.md, version B).
-- Built by tools/build_world.py pompom_meadow. Until it replaces the old site it stands on the test stage.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Big = require(script.Parent.Big)
local Kit = require(script.Parent.Kit)
local Lively = require(script.Parent.Lively)
local Plan = require(script.Parent.Meadow3Plan)
local Relief3 = require(script.Parent.Relief3)
local Landforms = require(script.Parent.Landforms)
local Highland = require(script.Parent.Highland)
local Look = require(script.Parent.Look)
local Models = require(script.Parent.Models)
local Ground = require(script.Parent.MeadowGround)
local Growth = require(script.Parent.Growth)
local Field = require(script.Parent.Field)
local Place = require(script.Parent.Place)
local Village = require(script.Parent.MeadowVillage)
local Wilds = require(script.Parent.MeadowWilds)
local Toys = require(script.Parent.MeadowToys)
local Caves = require(script.Parent.MeadowCaves)
local Life = require(script.Parent.MeadowLife)
local Town = require(script.Parent.MeadowTown)
local Stir = require(script.Parent.MeadowStir)
local Tidy = require(script.Parent.Tidy)

local v2, v3 = Vector2.new, Vector3.new

local Site = {}
Site.ORIGIN = Vector3.zero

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
Site.pools = ({
	{ x1 = 186, x2 = 224, z1 = -292, z2 = -229, level = 91.4 }, -- spring
	{ x1 = 180, x2 = 230, z1 = -226, z2 = -209, level = 58 },
	{ x1 = 180, x2 = 230, z1 = -204, z2 = -175, level = 14 },
	{ x1 = 112, x2 = 304, z1 = -172, z2 = 100, level = Site.LAKE },
	{ x1 = 104, x2 = 114, z1 = -247, z2 = -236, level = 54.9, deep = 3 }, -- the ledge of Little Falls
	{ x1 = 48, x2 = 78, z1 = -36, z2 = -8, level = -1.5 }, -- Still Pond
} :: any) :: { { x1: number, x2: number, z1: number, z2: number, level: number, deep: number? } }
local little = { points = bed("LittleStream"), width = 8 }
Site.little = little

local shapes: { Relief3.Shape } = {}
for index, shape in Plan.SHAPES do
	if index <= 10 then -- the old flat village
		if index == 1 then
			table.move(Ground.land, 1, #Ground.land, 1, shapes)
		end
		if shape.kind ~= "plateau" or shape.x ~= 62 then
			continue
		end
	end
	if shape.kind == "river" and shape.width == 16 and #shape.points > 10 then
		table.insert(shapes, { kind = "river", points = river.points, width = 19, wall = 16 }) -- the bed itself comes after the bumps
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
table.insert(shapes, { kind = "plateau", x = 108.5, z = -241.6, rx = 5, rz = 6, edge = 4, top = 53.6 }) -- ledge between the two Little Falls
table.insert(shapes, { kind = "river", points = { v3(141, -20, 71), v3(146, -20.4, 63), v3(151, -21, 55) }, width = 13, wall = 6 }) -- lip of the river over the lake
-- Sills hold the water back over every fall.
for _, sill in {
	{ v3(196, 90.4, -230), v3(214, 90.4, -230) }, { v3(190, 57, -210), v3(220, 57, -210) }, { v3(190, 13, -176), v3(220, 13, -176) },
} do
	table.insert(shapes, { kind = "ridge", points = sill, width = 4, flank = 5 })
end

table.move(Ground.more, 1, #Ground.more, #shapes + 1, shapes)
for _, flat in { -- level ground for the landmarks of MeadowWilds: x, z, rx, rz, edge, top
	{ -40, -168, 17, 17, 8, 15 }, { -76, -116, 16, 16, 8, 15 }, { -4, -120, 15, 15, 9, 15 }, -- canopy trees
	{ -14, -168, 7, 7, 8, 10.5 }, -- foot of the first stair
	{ -225, -58.7, 11, 10, 5, 47 }, -- hut on the shoulder of the hill
	{ 228, -231, 9, 8, 4, 91.5 }, -- gauge station beside the upper fall
} do
	table.insert(shapes, { kind = "plateau", x = flat[1], z = flat[2], rx = flat[3], rz = flat[4], edge = flat[5], top = flat[6] })
end
local channel: Relief3.Shape = { kind = "river", points = river.points, width = 15, wall = 12 }
table.insert(shapes, channel)
table.move(Ground.late, 1, #Ground.late, #shapes + 1, shapes)
for _, one in Ground.level do
	table.insert(shapes, { kind = "plateau", x = one[1], z = one[2], rx = one[3], rz = one[4], edge = one[5], top = one[6] })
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
hold(44, 53, 20) -- kiosk and index
hold(38, 96, 25) -- market
hold(-4, 64, 16) -- spawn
hold(-66, 22, 40) -- landing terrace
hold(16, -66, 42) -- knoll of the elder tree
hold(-8, 31, 10)
hold(90, 30, 12)
hold(72, 104, 12)
for _, bot in Plan.BOTS do
	hold(bot.x, bot.z, 6)
end
for _, one in Ground.level do
	hold(one[1], one[2], math.max(one[3], one[4]))
end
hold(205, -236, 34) -- the falls keep their steps
hold(205, -186, 34)

-- Broken off the land, only to be seen: x, z, radius, height
local STACKS = {
	{ x = 322, z = -310, radius = 21, top = 2 },
	{ x = -316, z = -304, radius = 25, top = 18 },
	{ x = -338, z = -256, radius = 12, top = -16 },
	{ x = 324, z = 300, radius = 23, top = 4 },
	{ x = 290, z = 336, radius = 13, top = -22 },
	{ x = -318, z = 316, radius = 24, top = 12 },
	{ x = -342, z = 58, radius = 14, top = -14 },
	{ x = 340, z = 126, radius = 13, top = -8 },
	{ x = 40, z = 342, radius = 14, top = -18 },
}
local bare: Relief3.Spec = {
	base = 1, discY = Plan.DISC_Y, seed = 11, border = Plan.BORDER, ragged = true, stacks = STACKS, nature = { keep = keep, swell = 8, after = channel }, shapes = shapes,
}
Site.ways = Ground.ways(function(x, z)
	return (Relief3.heightAt(bare, x, z))
end)
local spec = table.clone(bare)
spec.shapes = Relief3.withRoads(shapes, Site.ways :: any, 5)
table.move(Ground.banks(), 1, #Ground.ends, #spec.shapes + 1, spec.shapes)
Site.spec = spec

function Site.height(x: number, z: number): (number, number)
	return Relief3.heightAt(spec, x, z)
end

function Site.water(x: number, z: number, ground: number): number?
	local bx, bz = Relief3.bent(spec, "river", x, z)
	local level: number? = nil
	for index, brook in { Ground.upper, Ground.lower } do
		local away, along, over = Highland.along(brook.points, bx, bz)
		if away < (if index == 1 then 6 else 10) and not over then
			local surface = Highland.levelOf(brook, along)
			if surface - ground < 3 then -- below a step the old reach would hang in the air
				level = surface
			end
		end
	end
	for _, pool in Site.pools do
		if x > pool.x1 and x < pool.x2 and z > pool.z1 and z < pool.z2 and pool.level - ground < (pool.deep or 40) then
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

-- Every place where water falls: over the lips of the plan and over the sills of the river. tools/falls.py reads the rock there.
export type Fall = { id: string, lip: Vector3, dir: Vector3, width: number, foot: number }
function Site.falls(): { Fall }
	local list: { Fall } = {}
	for _, fall in Plan.WATER.falls do
		local flat = (fall.foot - fall.lip) * v3(1, 0, 1)
		table.insert(list, { id = fall.id, lip = fall.lip, dir = flat.Unit, width = fall.width, foot = fall.foot.Y })
	end
	local function sills(stream: Highland.River, id: string, width: number)
		for index = 1, #stream.reaches - 1 do
			local reach, gone = stream.reaches[index], 0
			for n = 1, #stream.points - 1 do
				local a, b = stream.points[n] * v3(1, 0, 1), stream.points[n + 1] * v3(1, 0, 1)
				local long = (b - a).Magnitude
				if gone + long >= reach.to then
					local at = a:Lerp(b, (reach.to - gone) / math.max(long, 0.01))
					local bx, bz = Relief3.bent(spec, "river", at.X, at.Z)
					at = v3(2 * at.X - bx, reach.level, 2 * at.Z - bz)
					table.insert(list, { id = id .. index, lip = at, dir = (b - a).Unit, width = width, foot = stream.reaches[index + 1].level })
					break
				end
				gone += long
			end
		end
	end
	sills(river, "Sill_", 13)
	sills(Ground.upper, "Brook_a", 6)
	sills(Ground.lower, "Brook_b", 8)
	return list
end

-- Ways -------------------------------------------------------------------------

local ways: { { points: { Vector3 }, half: number, kind: string, x1: number, x2: number, z1: number, z2: number } } = {}
for _, drawn in Site.ways do
	local one = { points = drawn.points, half = drawn.width / 2, kind = drawn.kind, x1 = math.huge, x2 = -math.huge, z1 = math.huge, z2 = -math.huge }
	for _, p in drawn.points do
		one.x1, one.x2 = math.min(one.x1, p.X - 18), math.max(one.x2, p.X + 18)
		one.z1, one.z2 = math.min(one.z1, p.Z - 18), math.max(one.z2, p.Z + 18)
	end
	table.insert(ways, one)
end
Site.ways = ways :: any
Site.trails = table.clone(ways) -- with the bridges: no rock comes through their railings either
for _, one in Ground.ends do
	local a: Vector3, b: Vector3 = one[1], one[2]
	table.insert(Site.trails, {
		points = { a, b }, half = one[3] + 0.5, kind = "bridge",
		x1 = math.min(a.X, b.X) - 18, x2 = math.max(a.X, b.X) + 18, z1 = math.min(a.Z, b.Z) - 18, z2 = math.max(a.Z, b.Z) + 18,
	})
end

function Site.calm(x: number, z: number): number
	local nearest = 99
	for _, one in Ground.ends do
		local at: Vector3, on: Vector3 = one[1], one[2]
		if math.abs(x - at.X) < 30 and math.abs(z - at.Z) < 30 then
			local stop = at + ((on - at) * v3(1, 0, 1)).Unit * 13
			nearest = math.min(nearest, Highland.along({ at, stop }, x, z) - one[3])
		end
	end
	return nearest
end

function Site.trod(x: number, z: number): (number, string)
	local nearest, kind = 99, "earth"
	for _, one in ways do
		if x > one.x1 and x < one.x2 and z > one.z1 and z < one.z2 then
			local far = Highland.along(one.points, x, z) - one.half
			if far < nearest then
				nearest, kind = far, one.kind
			end
		end
	end
	return nearest, kind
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
local MODELLED = { RainbowArch = true, BubbleIsle_1 = true, BubbleIsle_2 = true, BubbleIsle_3 = true, SporeIsle_1 = true, SporeIsle_2 = true, SporeIsle_3 = true, PetalIsle_1 = true, PetalIsle_2 = true, PearlIsle = true }
for _, solid in Plan.SOLIDS do
	if MODELLED[(solid :: any).id] then
		continue -- a mesh, see MeadowWilds
	elseif solid.kind == "arch" then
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
	if copy.kind == "tunnel" and copy.points[1] == v3(24, -7, 206) then -- runs below the loop road: deeper and lower
		copy.points = { v3(24, -7, 206), v3(18, -15.5, 190), v3(16, -16.5, 157) }
		copy.height = 9
	elseif copy.kind == "tunnel" then
		copy.width += 4
		copy.height += 3
	elseif copy.kind == "shaft" then
		copy.radius += 1.5
	end
	table.insert(Site.caves, copy)
end

-- Far scenery -------------------------------------------------------------------
-- The land stands in a sea of cloud, far slate mountains rise out of it. Nothing there can be reached.
Site.CLOUD_SEA = -92
Site.far = { -- model, angle, distance, turn, scale. In groups with open sky between them, near ones in front of far ones
	{ "far_needles", 197, 590, 10, 1.15 }, { "far_range_a", 214, 860, 12, 1.3 },
	{ "far_mesa", 252, 680, -25, 1.25 }, { "far_range_b", 268, 930, 160, 1.45 },
	{ "far_needles", 313, 720, 80, 1.3 }, { "far_range_b", 334, 850, 14, 1.35 },
	{ "far_range_a", 12, 900, 190, 1.35 }, { "far_needles", 27, 640, 150, 1.0 },
	{ "far_mesa", 68, 760, 165, 1.5 }, { "far_range_a", 86, 940, 8, 1.3 },
	{ "far_arch", 126, 1020, -12, 1.5 }, { "far_range_b", 149, 840, 196, 1.3 },
} :: { { any } }

-- Banks of cloud at the feet of the mountains and along the rim of the island: model, x, y, z, yaw, scale
Site.banks = {
	{ "cloud_bank_a", -637, -90, -183, 254, 1.55 },
	{ "cloud_bank_b", -556, -90, -361, 57, 1.55 },
	{ "cloud_bank_b", -358, -90, -412, 41, 1.25 },
	{ "cloud_bank_a", -222, -90, -499, 204, 1.25 },
	{ "cloud_bank_a", -54, -90, -773, 184, 1.90 },
	{ "cloud_bank_b", 174, -90, -755, 347, 1.90 },
	{ "cloud_bank_b", 416, -90, -446, 317, 1.45 },
	{ "cloud_bank_a", 529, -90, -305, 120, 1.45 },
	{ "cloud_bank_a", 713, -90, -88, 97, 1.60 },
	{ "cloud_bank_b", 708, -90, 125, 260, 1.60 },
	{ "cloud_bank_b", 609, -90, 493, 231, 1.80 },
	{ "cloud_bank_a", 438, -90, 649, 34, 1.80 },
	{ "cloud_bank_a", 31, -90, 597, 3, 1.10 },
	{ "cloud_bank_b", -145, -90, 580, 166, 1.10 },
	{ "cloud_bank_b", -366, -90, 660, 151, 1.65 },
	{ "cloud_bank_a", -543, -90, 524, 314, 1.65 },
	{ "cloud_bank_a", -645, -90, 287, 294, 1.50 },
	{ "cloud_bank_b", -701, -90, 86, 97, 1.50 },
	{ "cloud_bank_a", 326, -100, 87, 75, 1.00 },
	{ "cloud_bank_b", 194, -100, 277, 35, 1.15 },
	{ "cloud_bank_a", -29, -100, 337, 355, 1.30 },
	{ "cloud_bank_b", -239, -100, 239, 315, 1.00 },
	{ "cloud_bank_a", -337, -100, 29, 275, 1.15 },
	{ "cloud_bank_b", -277, -100, -194, 235, 1.30 },
	{ "cloud_bank_a", -87, -100, -326, 195, 1.00 },
	{ "cloud_bank_b", 143, -100, -306, 155, 1.15 },
	{ "cloud_bank_a", 306, -100, -143, 115, 1.30 },
}

function Site.backdrop(context: any)
	local folder = Kit.backdropModel(context)
	local origin = context.origin
	local function far(name: string, at: CFrame, scale: number)
		if Models.has(name) then
			local isCloud = string.find(name, "^cloud_") ~= nil
			local part = Models.put(folder, name, at, scale, {
				shadow = false,
				color = if isCloud then Look.now().cloudSea else Look.now().farRock,
				material = Enum.Material.Fabric, -- the one without shine: plastic gleams like glass far away
			})
			part.CastShadow = false
		else
			Kit.warn(context, "no model " .. name)
		end
	end
	for turn = 0, 3 do
		far("cloud_sea", CFrame.new(origin + v3(0, Site.CLOUD_SEA, 0)) * CFrame.Angles(0, math.rad(90 * turn), 0), 1)
		far("cloud_far", CFrame.new(origin + v3(0, Site.CLOUD_SEA, 0)) * CFrame.Angles(0, math.rad(90 * turn), 0), 1)
	end
	for _, one in Site.banks do
		far(one[1], CFrame.new(origin + v3(one[2], one[3], one[4])) * CFrame.Angles(0, math.rad(one[5]), 0), one[6])
	end
	for _, one in Site.far do
		local angle = math.rad(one[2])
		local sunk = if string.find(one[1], "range") then 0 elseif one[1] == "far_needles" then 32 + 30 * one[5] else 30 * one[5] -- steep feet would end in the air between two swells
		local at = origin + v3(math.cos(angle) * one[3], Site.CLOUD_SEA - sunk, math.sin(angle) * one[3])
		far(one[1], CFrame.lookAt(at, origin * v3(1, 0, 1) + v3(0, at.Y, 0)) * CFrame.Angles(0, math.rad(one[4]), 0), one[5])
	end
end

function Site.terrain(origin: Vector3): { [string]: number }
	return Highland.build(origin, {
		half = 360, bottom = -104, top = 152, seed = 11,
		height = Site.height, water = Site.water, woods = Site.woods, trod = Site.trod, calm = Site.calm,
		solids = Landforms.solids(solids, 11, { icing = 1.4, band = 7 }),
		caves = Site.caves, flood = { x = 240, z = -8, radius = 72, level = Site.LAKE },
	})
end

-- Growth -------------------------------------------------------------------------

function Site.zone(x: number, z: number, h: number): string
	if h > 62 then
		return "crest"
	elseif x < -140 and z > -110 and z < 92 then
		return "hill"
	elseif z < -118 and x < 110 then
		return "forest"
	elseif z > 152 then
		return "field"
	elseif h > 34 then
		return "crest"
	end
	return "meadow"
end

-- Growth plans with a rough size for every rock, the big ones are wider. What really reaches into the way of the tram goes,
-- with its far twin, and everything else stays where it is. Other solid things are only named: nobody should cut a tree in half.
local function clearTram(context: Context, folder: Instance): number
	local near = OverlapParams.new()
	near.FilterType, near.RespectCanCollide = Enum.RaycastFilterType.Include, true
	near.FilterDescendantsInstances = { folder }
	local points = Big.curve(Plan.TRAM.points, 3)
	local gone = 0
	for index = 1, #points - 1 do
		local at = context.origin + points[index]
		local ahead = (points[index + 1] - points[index]) * v3(1, 0, 1)
		if ahead.Magnitude < 0.1 then
			continue
		end
		for _, part in workspace:GetPartBoundsInBox(CFrame.lookAlong(at + v3(0, 4, 0), ahead.Unit), v3(5.4, 7, 4), near) do
			local group = part.Parent
			if group == nil then
				continue -- its twin took it along
			end
			if not (string.find(part.Name, "boulder") or string.find(part.Name, "outcrop") or string.find(part.Name, "slab")) then
				warn(string.format("[world] %s stands in the way of the tram at %s", part:GetFullName(), tostring(at)))
				continue
			end
			for _, twin in group:GetChildren() do
				if twin:IsA("BasePart") and (twin.Position - part.Position).Magnitude < 0.5 and twin ~= part then
					twin:Destroy()
				end
			end
			part:Destroy()
			gone += 1
		end
	end
	return gone
end

-- Circles where nothing grows; where no cliff may stand; mouths of the caves; places of the quarters.
local function rooms(): (any, any, any, any)
	local clear, quiet, mouths = table.clone(keep), {}, {}
	Life.reserve({ circles = clear } :: any)
	Town.reserve(clear)
	table.move(Village.keep(), 1, #Village.keep(), #clear + 1, clear)
	local wild = Wilds.keep()
	table.move(wild, 1, #wild, #clear + 1, clear)
	local function add(list: any, at: Vector3, radius: number)
		table.insert(list, { x = at.X, z = at.Z, radius = radius })
	end
	for _, bridge in Plan.BRIDGES do
		add(clear, bridge.points[1], 7)
		add(clear, bridge.points[#bridge.points], 7)
	end
	for _, bridge in Ground.bridges do
		add(clear, bridge.from, 6)
		add(clear, bridge.to, 6)
	end
	for _, deck in Plan.DECKS do
		add(clear, deck.at, 13)
	end
	for _, toy in Plan.LAUNCHES do
		add(clear, toy.from, 6)
		add(clear, toy.to, 6)
	end
	for _, lift in Plan.LIFTS do
		add(clear, lift.from, 6)
	end
	for _, slide in Plan.SLIDES do
		for _, point in slide.points do
			add(clear, point, 7)
		end
	end
	for _, line in Plan.ZIPS do -- deck with its gangway, gate with the ground behind it
		local first, last = line.points[1], line.points[#line.points]
		local way = ((last - first) * v3(1, 0, 1)).Unit
		add(clear, first - way * 3, 10)
		add(clear, last, 10)
		add(clear, last + way * 10, 7)
	end
	for _, cave in Site.caves do
		if cave.kind == "tunnel" then
			add(quiet, cave.points[1], 14)
			add(mouths, cave.points[1], 12)
			add(mouths, cave.points[#cave.points], 12)
			add(quiet, cave.points[#cave.points], 15)
			add(clear, cave.points[1], 8)
			add(clear, cave.points[#cave.points], 8)
		elseif cave.kind == "shaft" then
			add(quiet, v3(cave.x, 0, cave.z), 9)
			add(clear, v3(cave.x, 0, cave.z), 9)
		end
	end
	for _, fall in Site.falls() do
		if fall.lip.Y - fall.foot < 6 then
			continue -- a low step, its stones are laid by Growth.steps
		end
		add(quiet, fall.lip + fall.dir * 6, fall.width * 0.8)
		add(clear, fall.lip + fall.dir * 4, fall.width * 0.7)
	end
	for _, at in Big.curve(Plan.TRAM.points, 9) do -- the tram and the residents come past here
		add(quiet, at, 6)
		add(clear, at, 5.5)
	end
	for _, at in Town.places() do
		add(quiet, at, 9)
		add(clear, at, 4.5)
	end
	for _, at in Life.sightings() do
		add(quiet, at, 21)
	end
	return clear, quiet, mouths, wild
end

function Site.growth(context: any): { [string]: number }
	local clear, quiet, mouths, wild = rooms()
	local site = {
		origin = context.origin, half = 300, seed = 31, caves = Site.caves, height = Site.height, water = Site.water, woods = Site.woods, trod = Site.trod,
		keep = clear, quiet = quiet, zone = Site.zone,
		cliffs = { -- the high bank behind the lighthouse
			{ "cliff_tall", 281, -30, -66, 90, 1.05 }, { "cliff_wide", 283, -30, -36, 80, 1.15 }, { "cliff_narrow", 286, -30, -14, 70, 0.8 }, { "cliff_wide", 285, -4, -50, 86, 0.8 },
		},
	}
	local folder = context.container:FindFirstChild("Growth")
	if folder then
		folder:Destroy()
	end
	folder = Kit.folder(context.container, "Growth")
	local faces = Growth.faces(site, Kit.folder(folder, "Cliffs"))
	faces += Growth.winding(site, Kit.folder(folder, "Winding"), Relief3.spiralPoints(Plan.SPIRAL, 24), v3(Plan.SPIRAL.x, 0, Plan.SPIRAL.z), mouths)
	local counts = Growth.plant(site, folder)
	counts.faces = faces
	counts.tram = clearTram(context, folder)
	local low = {}
	for _, fall in Site.falls() do
		if fall.lip.Y - fall.foot < 6 then
			table.insert(low, fall)
		end
	end
	-- two gaps at cave mouths, where the floor of the cave and the ground outside do not meet: a ramp of earth
	for _, ramp in {
		{ v3(205, -29.8, -161), v3(204, -25.8, -172.5), 9 }, { v3(-58, -4.1, -205), v3(-60, -0.1, -217), 8 },
	} do
		local from, to = context.origin + (ramp[1] :: Vector3), context.origin + (ramp[2] :: Vector3)
		local along = CFrame.lookAt((from + to) / 2, to)
		workspace.Terrain:FillBlock(along * CFrame.new(0, -2, 0), v3(ramp[3] :: number, 4, (to - from).Magnitude), Enum.Material.Ground)
	end
	-- the basin above the grotto: its water stood open beside the fall, a rim of rock keeps it in
	for index, x in { 179, 183, 187, 191, 218.5, 222, 226, 230 } do
		local size = 3.6 + (index * 7 % 4) * 0.35
		workspace.Terrain:FillBall(context.origin + v3(x, 58.4 + (index * 5 % 3) * 0.5, -209.5 - (index % 2)), size, Enum.Material.Rock)
	end
	counts.steps = Growth.steps(site, folder, low)
	for _, part in folder:GetDescendants() do -- the stones of the rapids lay in the way behind the cave
		if part:IsA("BasePart") and string.find(part.Name, "boulder") and ((part.Position - context.origin - v3(-10.6, 0, -211)) * v3(1, 0, 1)).Magnitude < 4.6 then
			part:Destroy()
		end
	end
	counts.shore = Growth.shore(site, folder)
	local busy: { { at: Vector3, radius: number, strict: boolean? } } = {}
	local function hands(at: Vector3, radius: number, strict: boolean?) -- strict: not even a thin face of rock
		table.insert(busy, { at = at, radius = radius, strict = strict })
	end
	for _, one in wild do
		if one.y then
			hands(v3(one.x, one.y, one.z), one.radius * 0.6)
		end
	end
	for _, slide in Plan.SLIDES do
		for index = 2, #slide.points do
			local from, to = slide.points[index - 1], slide.points[index]
			for step = 0, 1, 0.1 do
				hands(from:Lerp(to, step), 6)
			end
		end
	end
	for _, line in Plan.ZIPS do -- the rider hangs 4 under the rope
		for index = 2, #line.points do
			for step = 0, 1, 0.05 do
				hands(line.points[index - 1]:Lerp(line.points[index], step) - v3(0, 4, 0), 6)
			end
		end
	end
	for _, toy in Plan.LAUNCHES do
		hands(toy.from, 8)
		hands(toy.to, 8, true)
		-- the whole flight: up to `arc` above the higher end and down again (ToyController throwTo)
		local peak = math.max(toy.from.Y, toy.to.Y) + toy.arc
		local up, down = math.sqrt(2 * (peak - toy.from.Y)), math.sqrt(2 * (peak - toy.to.Y))
		for step = 0, 1, 0.05 do
			local t = step * (up + down)
			local flat = toy.from:Lerp(toy.to, step)
			hands(v3(flat.X, toy.from.Y + up * t - t * t / 2, flat.Z), 6, true)
		end
	end
	for _, lift in Plan.LIFTS do
		for y = 0, 80, 8 do
			hands(lift.from + v3(0, y, 0), 7)
		end
		for step = 0, 1, 0.25 do -- over the edge and onto the landing place
			hands(v3(lift.from.X, lift.to.Y + 5, lift.from.Z):Lerp(lift.to + v3(0, 3, 0), step), 7, true)
		end
	end
	for _, deck in Plan.DECKS do
		hands(deck.at, 13)
	end
	for _, bridge in Plan.BRIDGES do
		hands(bridge.points[1], 7)
		hands(bridge.points[#bridge.points], 7)
	end
	for _, cave in Site.caves do
		if cave.kind == "tunnel" then
			hands(cave.points[1], 14, true)
			hands(cave.points[#cave.points], 15, true)
		end
	end
	for _, at in Town.places() do
		hands(at, 7)
	end
	for _, at in Life.sightings() do
		hands(at, 20, true)
	end
	for _, at in Big.curve(Plan.TRAM.points, 9) do
		hands(at, 6)
	end
	local solid = {} -- what is flat and built on; the falls and the quarters count in space (busy)
	for _, one in keep do
		if not (one.x == 205 and one.radius == 34) then
			table.insert(solid, one)
		end
	end
	table.move(Village.keep(), 1, #Village.keep(), #solid + 1, solid)
	for _, fall in Site.falls() do
		for y = fall.foot, fall.lip.Y, 6 do
			hands(v3(fall.lip.X, y, fall.lip.Z) + fall.dir * 3, fall.width * 0.5 + 1, true)
		end
	end
	counts.again = Growth.faces(site, Kit.folder(folder, "Cliffs2"), { all = folder, keep = solid, busy = busy })
	counts.patches = Growth.patch(site, Kit.folder(folder, "Patches"), folder, busy, {
		{ x = Plan.SPIRAL.x, z = Plan.SPIRAL.z, radius = 74, fungus = true }, { x = 200, z = -185, radius = 46 },
	})
	counts.tram += clearTram(context, folder)
	return counts
end

-- Buildings, signs and everything the game code looks for (docs/TECHNIK.md, section 7). Needs the growth to stand already.
Site.SPOTS = { -- outside the village
	{ id = "meadow_pinwheel", name = "Windward Field", x = -120, z = 212, radius = 15, yaw = -36, sign = { x = -108.5, z = 210 } },
	{ id = "meadow_mushroom", name = "Mushroom Ring", x = -174, z = -76, radius = 13, yaw = 100, sign = { x = -186, z = -68.5 } },
	{ id = "meadow_grotto", name = "Waterfall Grotto", x = 205, z = -204, y = -24, radius = 14, yaw = 180, hidden = true, sign = { x = 214, z = -196, y = -24 } },
} :: { Field.Spot }

-- Old, torn and fallen mushrooms in a circle: model, x, z, yaw, scale.
local RING = {
	{ "ring_parasol", -164.5, -72.7, 91, 1.0 },
	{ "ring_young", -164.8, -68.7, 92, 1.25 },
	{ "ring_inkcap", -167.6, -65.6, 162, 1.05 },
	{ "ring_fallen", -171.8, -65.6, 4, 1.15 },
	{ "ring_young", -175.7, -63.9, 182, 1.0 },
	{ "ring_parasol", -178.5, -65.0, 53, 0.74 },
	{ "ring_funnel", -181.6, -66.3, 342, 0.95 },
	{ "ring_young", -185.9, -74.4, 218, 1.3 },
	{ "ring_funnel", -184.2, -77.3, 63, 1.3 },
	{ "ring_inkcap", -185.3, -81.0, 256, 0.85 },
	{ "ring_parasol", -181.9, -83.6, 196, 0.95 },
	{ "ring_young", -180.0, -86.4, 310, 1.1 },
	{ "ring_fallen", -175.3, -88.1, 200, 0.95 },
	{ "ring_inkcap", -164.5, -83.4, 18, 1.15 },
	{ "ring_funnel", -162.8, -80.3, 191, 0.85 },
	{ "ring_young", -161.4, -77.8, 108, 1.45 },
}
local GILLS = { glow = Color3.fromRGB(84, 190, 178) }

local function mushroomRing(context: any, habitat: Instance)
	for _, one in RING :: { { any } } do
		local at = Place.ground(context, one[2], one[3], one[4], if one[1] == "ring_fallen" then -0.7 else -0.25)
		Place.model(context, habitat, one[1], at, { scale = one[5], lit = true, tint = GILLS })
	end
end

-- The wind wheel of the station; its rotor turns.
local function windWheel(context: any, habitat: Instance)
	local at = Place.ground(context, -127, 216, -75, -0.3)
	local placed = Place.model(context, habitat, "pinwheel_tower", at, { skip = { "rotor_metal", "rotor_fabric" } })
	local rotor = Place.model(context, placed.model, "pinwheel_tower", placed.anchor("rotor"), { only = { "rotor_metal", "rotor_fabric" }, solid = false })
	for _, part in rotor.pieces do
		part.Anchored = true
		Lively.move(part, { motion = "spin", axis = "Z", speed = 1.1, range = 260 })
	end
end

-- The cave: daylight and water fall through a ring of rock into a basin, glowing mushrooms along the walls.
-- Model, x, y, z, yaw, scale, hangs from the roof. The heights come from the plan; the real rock is found by a ray.
local GROTTO = {
	{ "grotto_flow", 205, -24, -225, 180, 1, false },
	{ "grotto_basin", 205, -24, -219.2, 180, 1, false },
	{ "grotto_skylight", 205, -2.4, -213.5, 180, 1, true },
	{ "grotto_wall_b", 218.4, -24, -221.5, 145, 1.2, false },
	{ "grotto_wall_a", 192.7, -24, -222.1, 212, 1.2, false },
	{ "grotto_wall_c", 227, -24, -210.9, 109, 1.1, false },
	{ "grotto_wall_a", 185.7, -24, -192.1, 304, 1.25, false },
	{ "grotto_wall_c", 222, -24, -189.4, 47, 1.25, false },
	{ "grotto_column", 216.8, -24, -213.8, 30, 1, false },
	{ "grotto_hang_a", 196, -4, -213, 200, 1.15, true },
	{ "grotto_hang_a", 215, -2.9, -199, 60, 1, true },
	{ "grotto_hang_b", 212.5, -2.5, -211, 170, 1, true },
	{ "grotto_hang_b", 194, -3.4, -199, 100, 1.2, true },
	{ "grotto_hang_b", 200.5, -5.6, -190.5, 10, 1, true },
	{ "grotto_stand_a", 196, -24, -218, 190, 1, false },
	{ "grotto_stand_b", 211.8, -24, -218.4, 150, 1, false },
	{ "grotto_stand_b", 223.6, -24, -210.5, 110, 1.1, false },
	{ "grotto_stand_b", 191.5, -24, -192.5, 320, 1.2, false },
	{ "grotto_shrooms_a", 212.9, -24, -220.8, 165, 1, false },
	{ "grotto_shrooms_a", 191.6, -24, -214.6, 220, 1.15, false },
	{ "grotto_shrooms_b", 220, -24, -213.2, 130, 1, false },
	{ "grotto_shrooms_b", 189.2, -24, -195.4, 290, 1.1, false },
	{ "grotto_shrooms_b", 220, -24, -189.8, 50, 1.1, false },
	{ "grotto_moss", 199.4, -24, -215.4, 200, 1, false },
	{ "grotto_moss", 213.6, -24, -216.6, 130, 0.9, false },
	{ "grotto_moss", 221, -24, -192.5, 70, 1, false },
	{ "grotto_moss", 188.4, -24, -198.6, 280, 1, false },
	{ "grotto_threads", 200, -0.6, -206, 15, 1, true },
	{ "grotto_threads", 210, -0.5, -204.5, 340, 1, true },
	{ "grotto_threads", 196.5, -5, -193, 60, 1, true },
}
local CAVE_GLOW = { glow = Color3.fromRGB(84, 200, 186) }
local TOGETHER = { grotto_flow = true, grotto_basin = true } -- the water has to hit the basin

local function grotto(context: any, habitat: Instance, spot: Field.Spot)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace.Terrain :: Instance }
	params.IgnoreWater = true
	local function surface(x: number, z: number, roof: boolean, planned: number): number
		local hit = workspace:Raycast(context.origin + v3(x, -14, z), v3(0, if roof then 30 else -16, 0), params)
		local y = if hit then hit.Position.Y - context.origin.Y else planned
		return if math.abs(y - planned) > 5 then planned else y
	end
	local basin = surface(205, -213, false, -24)
	for _, one in GROTTO :: { { any } } do
		local name, x, z, roof = one[1], one[2], one[4], one[7]
		local y = if TOGETHER[name] then basin - 0.2 elseif roof then surface(x, z, true, one[3]) + 0.4 else surface(x, z, false, one[3]) - 0.2
		local placed = Place.model(context, habitat, name, Kit.at(context.origin + v3(x, y, z), one[5]), {
			scale = one[6], lit = true, tint = if name == "grotto_skylight" then nil else CAVE_GLOW,
			lights = if name == "grotto_shrooms_a" then { { "light", 16, 1 } } else nil,
		})
		for piece, part in placed.pieces do
			if piece == "water" then
				part.Transparency, part.DoubleSided, part.CastShadow = 0.3, true, false
			elseif piece == "leaves" then
				part.DoubleSided = true
			elseif piece == "glow" and name == "grotto_skylight" then -- daylight in a shaft, not a screen
				part.Color, part.Transparency = Color3.fromRGB(150, 176, 178), 0.55
			end
		end
		if name == "grotto_skylight" then
			local lamp = Kit.carrier(placed.model, "Daylight", placed.anchor("light"))
			local spotlight = Instance.new("SpotLight")
			spotlight.Face, spotlight.Angle, spotlight.Range, spotlight.Brightness = Enum.NormalId.Bottom, 80, 44, 3
			spotlight.Color, spotlight.Shadows, spotlight.Parent = Color3.fromRGB(214, 238, 244), false, lamp
		end
	end
	local before = context.ceiling
	context.ceiling = (spot.y :: number) + 6
	local pool = Kit.carrier(habitat, "GrottoLight", CFrame.new(context.origin + v3(spot.x, (spot.y :: number) + 7, spot.z)))
	Kit.light(pool, "Light", 40, 0.55, Color3.fromRGB(150, 214, 210))
	context.ceiling = before
end

local LICHEN = Color3.fromRGB(190, 190, 184) -- what grows on stones is duller than leaves
local CAP_GLOW = Color3.fromRGB(150, 226, 214) -- times the colours of the model
local COVERS = { "grass_meadow", "grass_sedge", "grass_tall", "grass_tussock", "fern", "flower_nod", "flower_umbel", "ground_creeper", "ground_moss", "ground_rosette", "ground_spiky" }

local MOVING = {
	tram_engine = { "metal", "fabric", "glow" }, tram_car = { "metal", "fabric", "glow" },
	survey_balloon = { "fabric", "wood", "metal", "glow" }, reed_boat = { "wood", "fabric", "metal", "glow" },
	track_cart = { "metal", "leaves", "fabric", "glow" }, service_bot = { "metal", "fabric", "glow" },
	rocket = { "metal", "fabric", "glow" }, cloud_bank = { "a", "b" },
	star_shard = { "stone", "glow" }, golden_capsule = { "metal", "glass", "glow" },
}

local ROBOTS = { "carrier", "surveyor", "gardener", "mechanic", "trader", "marshal", "warden", "courier" }
local ROBOT_PIECES = { "metal", "paint", "metal_head", "glow_head", "leg_l", "leg_r", "wheel" }
-- Attribute = anchors of world/anchors/robots.json, the first one that is there. Studs, the robot stands at the origin.
local ROBOT_POINTS = {
	HeadAxis = { "head_axis" }, HipL = { "hip_l" }, HipR = { "hip_r" }, Axle = { "axle" }, Hand = { "hand" }, Top = { "top" },
	Tool = { "spray", "torch" }, -- where water and sparks come out
}

-- Templates of the robots for client/Util/BotModel: Assets.Bots.<kind>. A kind whose meshes are not in stock is left out.
local function robots(assets: Instance)
	local old = assets:FindFirstChild("Bots")
	if old then
		old:Destroy()
	end
	local folder = Kit.folder(assets, "Bots")
	local facts = require(script.Parent.ModelFacts) :: any
	for _, kind in ROBOTS do
		local about = facts["bot_" .. kind]
		if about == nil or not Models.has(`bot_{kind}_metal`) then
			warn(`[StarPals] no model of the robot '{kind}'`)
			continue
		end
		local template = Kit.folder(folder, kind)
		for _, piece in ROBOT_PIECES do
			local name = `bot_{kind}_{piece}`
			local source = Models.original(name)
			if source then
				Models.put(template, name, CFrame.identity, 1, { material = source.Material }).Name = piece
			end
		end
		for attribute, names in ROBOT_POINTS do
			for _, name in names do
				local anchor = about.anchors[name]
				if anchor then
					template:SetAttribute(attribute, v3(anchor.at[1], anchor.at[2], anchor.at[3]))
					break
				end
			end
		end
		local top = template:GetAttribute("Top")
		template:SetAttribute("Height", if typeof(top) == "Vector3" then top.Y else about.size[2])
	end
end

-- The catch grounds: one folder each, read by Shared/GroundScan (where one may catch) and GroundCoverController (what grows there).
-- `Site.GROUNDS` = nil: all of them; a list of ids: only these, for a trial.
Site.GROUNDS = nil :: { string }? -- only these, for a trial; nil = all
local function grounds(context: any)
	local old = context.container:FindFirstChild("Grounds")
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = "Grounds"
	for _, one in require(script.Parent.MeadowGrounds) :: any do
		if Site.GROUNDS and not table.find(Site.GROUNDS, one.id) then
			continue
		end
		local corners = {}
		for index = 1, #one.outline, 2 do
			table.insert(corners, string.format("%.1f,%.1f", one.outline[index] + context.origin.X, one.outline[index + 1] + context.origin.Z))
		end
		local marker = Instance.new("Folder")
		marker.Name = one.id
		for name, value in {
			GroundId = one.id, HabitatId = one.habitat, Title = one.title, Cover = one.cover, Outline = table.concat(corners, ";"),
			MinY = one.low + context.origin.Y, MaxY = one.high + context.origin.Y, Priority = one.priority,
		} do
			marker:SetAttribute(name, value)
		end
		CollectionService:AddTag(marker, "CatchGround")
		marker.Parent = folder
	end
	folder.Parent = context.container -- last, so that nobody reads half of them
end

function Site.quarters(context: any, options: any)
	for _, name in { "BL-03", "Far", "Quarters", "Landmark", "Kiosk", "IndexBoard", "LandingPad", "Rocket", "Spawn", "Spots", "AmbientZones", "Life", "Town", "Stir" } do
		local old = context.container:FindFirstChild(name)
		if old then
			old:Destroy()
		end
	end
	context.container:SetAttribute("GroundCover", true)
	context.container:SetAttribute("Origin", context.origin)
	-- What GroundCoverController lays around the camera
	local assets = ReplicatedStorage.StarPals:FindFirstChild("Assets") or Kit.folder(ReplicatedStorage.StarPals, "Assets")
	local covers = assets:FindFirstChild("GroundCover")
	if covers then
		covers:Destroy()
	end
	covers = Kit.folder(assets, "GroundCover")
	for _, name in COVERS do
		local part = Models.put(covers, name .. "_leaves", CFrame.identity, 1, { shadow = false, color = Look.now().leaf })
		part.Name, part.DoubleSided = name, true
	end
	for name in require(ReplicatedStorage.StarPals.Shared.Logic.Cover).KINDS do -- the tall cover of the catch grounds
		local stone = Look.now().stone
		local stones = Models.has(name .. "_rock")
		if stones then
			Models.put(covers, name .. "_rock", CFrame.identity, 1, { shadow = false, color = stone.color, material = stone.material }).Name = name
		end
		if Models.has(name .. "_leaves") then
			local part = Models.put(covers, name .. "_leaves", CFrame.identity, 1, { shadow = false, color = if stones then LICHEN else Look.now().leaf })
			part.Name, part.DoubleSided = if stones then name .. "_second" else name, true
		end
		if Models.has(name .. "_glow") then
			Models.put(covers, name .. "_glow", CFrame.identity, 1, { shadow = false, color = CAP_GLOW, material = Enum.Material.Neon }).Name = name .. "_second"
		end
	end
	grounds(context)
	local old = ReplicatedStorage.StarPals.Assets:FindFirstChild("Bot") -- for client/Util/BotModel
	if old then
		old:Destroy()
	end
	local bot = Instance.new("Model")
	bot.Name = "Bot"
	for name, piece in { Body = "pip_bot_metal", Head = "pip_bot_metal_head", HeadEye = "pip_bot_glow_head" } do
		Models.put(bot, piece, CFrame.identity, 1, { material = if name == "HeadEye" then Enum.Material.Neon else Enum.Material.SmoothPlastic }).Name = name
	end
	bot.Parent = ReplicatedStorage.StarPals.Assets
	robots(ReplicatedStorage.StarPals.Assets)
	-- What the client moves itself (Util/Stock).
	local moved = ReplicatedStorage.StarPals.Assets:FindFirstChild("Moving")
	if moved then
		moved:Destroy()
	end
	moved = Kit.folder(ReplicatedStorage.StarPals.Assets, "Moving")
	for name, list in MOVING do
		local model = Instance.new("Model")
		model.Name = name
		for _, piece in list do
			local source = Models.original(name .. "_" .. piece) :: MeshPart
			local part = Models.put(model, name .. "_" .. piece, CFrame.identity, 1, { material = source.Material, color = if piece == "leaves" then Look.now().leaf else nil })
			part.Name = piece
			part.DoubleSided = piece == "fabric" or piece == "leaves"
			if piece == "glass" then
				part.Transparency = 0.6
			end
		end
		model.Parent = moved
	end
	local folder = Kit.folder(context.container, "Quarters")
	Village.build(context, folder, options)
	Wilds.build(context, folder)
	Toys.build(context, folder)
	Caves.build(context, folder)
	local at = Kit.at((Kit.ground(context, Village.SPAWN.x, Village.SPAWN.z)), Village.SPAWN.yaw)
	local spawnPart = Instance.new("SpawnLocation")
	spawnPart.Name = "Spawn"
	spawnPart.Size = v3(8, 1, 8)
	spawnPart.CFrame = at * CFrame.new(0, -0.3, 0)
	spawnPart.Anchored, spawnPart.CanTouch, spawnPart.CastShadow, spawnPart.Transparency = true, false, false, 1
	spawnPart.Neutral, spawnPart.Duration, spawnPart.Enabled = true, 0, true
	spawnPart.Parent = context.container
	local spots = Kit.folder(context.container, "Spots")
	Village.spots(context, spots)
	for _, spot in Site.SPOTS do
		local _, habitat = Field.spot(context, spots, spot)
		if spot.id == "meadow_grotto" then
			grotto(context, habitat, spot)
		elseif spot.id == "meadow_mushroom" then
			mushroomRing(context, habitat)
		elseif spot.id == "meadow_pinwheel" then
			windWheel(context, habitat)
		end
	end
	for _, bot in Plan.BOTS do
		Field.bot(context, folder, bot.id, bot.x, bot.z, bot.yaw)
	end
	Kit.ambientZones(context, {
		{ id = "meadow_wind", x = 0, y = 10, z = 0, radius = 420 },
		{ id = "pond_bubbles", x = 56, y = 0, z = -14, radius = 36 },
		{ id = "flowers_hum", x = -8, y = 2, z = 31, radius = 24 },
	})
	local growth = context.container:FindFirstChild("Growth")
	if growth then
		local counts = Tidy.run(context.origin, { growth, context.container:FindFirstChild("Falls") or growth:FindFirstChildOfClass("Model") or growth }, { folder, context.container.Spots, context.container.Landmark }, Site.trails :: any, (rooms()))
		local text = {}
		for name, count in counts do
			table.insert(text, name .. " " .. count)
		end
		Kit.warn(context, "tidy: " .. table.concat(text, ", "))
	end
	if options.still then
		return
	end
	task.wait()
	Life.build(context, context.container)
	Town.build(context, context.container)
	Stir.build(context, context.container, Site :: any, (context.container :: any).Life.Wild, Random.new(80))
end

function Site.build(options: any): any
	local context = Kit.begin("pompom_meadow", Site.ORIGIN)
	context.ceiling = Plan.CEILING
	local clock = os.clock()
	local count = Site.terrain(Site.ORIGIN)
	Kit.warn(context, string.format("terrain %.1f s, %d columns, %d wet, %d rock", os.clock() - clock, count.columns, count.wet, count.rock))
	Kit.borderWalls(context, Kit.folder(Kit.folder(context.container, "Geometry"), "Border"), Plan.BORDER, Plan.WALLS.low, Plan.WALLS.high)
	Site.backdrop(context)
	return Kit.stats(context)
end

return Site
