--!strict
-- Bubble Meadow, stage 5: the plan of Meadow3Plan as a natural highland (docs/STIL.md, version B).
-- Built by tools/build_world.py pompom_meadow. Until it replaces the old site it stands on the test stage.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Kit = require(script.Parent.Kit)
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
local Life = require(script.Parent.MeadowLife)
local Town = require(script.Parent.MeadowTown)
local Stir = require(script.Parent.MeadowStir)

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
local channel: Relief3.Shape = { kind = "river", points = river.points, width = 15, wall = 12 }
table.insert(shapes, channel)
table.move(Ground.late, 1, #Ground.late, #shapes + 1, shapes)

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
hold(205, -236, 34) -- the falls keep their steps
hold(205, -186, 34)

local bare: Relief3.Spec = {
	base = 1, discY = Plan.DISC_Y, seed = 11, border = Plan.BORDER, nature = { keep = keep, swell = 8, after = channel }, shapes = shapes,
}
Site.ways = Ground.ways(function(x, z)
	return (Relief3.heightAt(bare, x, z))
end)
local spec = table.clone(bare)
spec.shapes = Relief3.withRoads(shapes, Site.ways :: any, 5)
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
		one.x1, one.x2 = math.min(one.x1, p.X - 14), math.max(one.x2, p.X + 14)
		one.z1, one.z2 = math.min(one.z1, p.Z - 14), math.max(one.z2, p.Z + 14)
	end
	table.insert(ways, one)
end
Site.ways = ways :: any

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
Site.far = { -- model, angle, distance, turn, scale
	{ "far_range_a", 205, 760, 12, 1.25 }, { "far_range_b", 238, 620, -20, 0.95 }, { "far_range_a", 275, 900, 160, 1.6 }, { "far_range_b", 322, 700, 14, 1.15 },
	{ "far_range_a", 2, 820, 190, 1.3 }, { "far_range_b", 48, 900, -14, 1.5 }, { "far_range_b", 96, 660, 174, 0.8 }, { "far_range_a", 128, 860, 8, 1.35 }, { "far_range_b", 165, 800, 196, 1.2 },
} :: { { any } }

function Site.backdrop(context: any)
	local folder = Kit.backdropModel(context)
	local origin = context.origin
	local function far(name: string, at: CFrame, scale: number)
		if Models.has(name) then
			local part = Models.put(folder, name, at, scale, { shadow = false })
			part.CastShadow = false
		else
			Kit.warn(context, "no model " .. name)
		end
	end
	for turn = 0, 3 do
		far("cloud_sea", CFrame.new(origin + v3(0, Site.CLOUD_SEA, 0)) * CFrame.Angles(0, math.rad(90 * turn), 0), 1)
	end
	for _, one in Site.far do
		local angle = math.rad(one[2])
		local at = origin + v3(math.cos(angle) * one[3], Site.CLOUD_SEA, math.sin(angle) * one[3])
		far(one[1], CFrame.lookAt(at, origin * v3(1, 0, 1) + v3(0, at.Y, 0)) * CFrame.Angles(0, math.rad(one[4]), 0), one[5])
	end
end

function Site.terrain(origin: Vector3): { [string]: number }
	return Highland.build(origin, {
		half = 360, bottom = -104, top = 152, seed = 11,
		height = Site.height, water = Site.water, woods = Site.woods, trod = Site.trod,
		solids = Landforms.solids(solids, 11, { icing = 1.4, band = 7 }),
		caves = Site.caves,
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

function Site.growth(context: any): { [string]: number }
	local clear, quiet = table.clone(keep), {}
	Life.reserve({ circles = clear } :: any)
	Town.reserve(clear)
	table.move(Village.keep(), 1, #Village.keep(), #clear + 1, clear)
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
	for _, cave in Site.caves do
		if cave.kind == "tunnel" then
			add(quiet, cave.points[1], 11)
			add(quiet, cave.points[#cave.points], 11)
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
	local site = {
		origin = context.origin, half = 300, seed = 31, height = Site.height, water = Site.water, woods = Site.woods, trod = Site.trod,
		keep = clear, quiet = quiet, zone = Site.zone,
	}
	local folder = context.container:FindFirstChild("Growth")
	if folder then
		folder:Destroy()
	end
	folder = Kit.folder(context.container, "Growth")
	local faces = Growth.faces(site, Kit.folder(folder, "Cliffs"))
	local counts = Growth.plant(site, folder)
	counts.faces = faces
	local low = {}
	for _, fall in Site.falls() do
		if fall.lip.Y - fall.foot < 6 then
			table.insert(low, fall)
		end
	end
	counts.steps = Growth.steps(site, folder, low)
	return counts
end

-- Buildings, signs and everything the game code looks for (docs/TECHNIK.md, section 7). Needs the growth to stand already.
Site.SPOTS = { -- outside the village
	{ id = "meadow_pinwheel", name = "Pinwheel Field", x = -120, z = 212, radius = 15, yaw = -36, sign = { x = -107, z = 208, yaw = -90 } },
	{ id = "meadow_mushroom", name = "Mushroom Ring", x = -174, z = -76, radius = 13, yaw = 100, sign = { x = -187, z = -68, yaw = 32 } },
	{ id = "meadow_grotto", name = "Bubble Grotto", x = 205, z = -204, y = -24, radius = 14, yaw = 180, hidden = true, sign = { x = 214, z = -196, yaw = 138 } },
} :: { Field.Spot }

-- The cave is dark: a research lamp at the entrance side, glowing reeds along the walls.
local function grotto(context: any, habitat: Instance, spot: Field.Spot)
	local before = context.ceiling
	context.ceiling = (spot.y :: number) + 6
	Place.model(context, habitat, "field_lamp", Place.ground(context, spot.x + 10, spot.z + 7, 215, -0.1), { lights = { { "", 44, 1.5 } } })
	local rng = Random.new(5)
	for number = 1, 16 do
		local angle, far = number / 16 * 6.28 + rng:NextNumber(-0.15, 0.15), rng:NextNumber(11, 16)
		local at = Place.ground(context, spot.x + math.cos(angle) * far, spot.z + math.sin(angle) * far, rng:NextNumber(0, 360), -0.15)
		for _, piece in { "glow_reed_leaves", "glow_reed_glow" } do
			Models.put(habitat, piece, at, rng:NextNumber(0.55, 0.85), { shadow = false })
		end
	end
	local pool = Kit.carrier(habitat, "GrottoLight", CFrame.new(context.origin + v3(spot.x, (spot.y :: number) + 7, spot.z)))
	Kit.light(pool, "Light", 40, 0.9, Color3.fromRGB(120, 224, 214))
	context.ceiling = before
end

local COVERS = { "grass_meadow", "grass_sedge", "grass_tall", "grass_tussock", "fern", "flower_nod", "flower_umbel", "ground_creeper", "ground_moss", "ground_rosette", "ground_spiky" }

function Site.quarters(context: any, options: any)
	for _, name in { "BL-03", "Quarters", "Landmark", "Kiosk", "IndexBoard", "LandingPad", "Rocket", "Spawn", "Spots", "AmbientZones", "Life", "Town", "Stir" } do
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
	local folder = Kit.folder(context.container, "Quarters")
	Village.build(context, folder, options)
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
		spot.goals = Village.GOALS
		local _, habitat = Field.spot(context, spots, spot)
		if spot.id == "meadow_grotto" then
			grotto(context, habitat, spot)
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
