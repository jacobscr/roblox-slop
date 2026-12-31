--!strict
-- Bubble Meadow, the start site. All numbers come from docs/welt/pompom_meadow.md; the pieces are in Kit.
-- Edit mode only: require(folder.pompom_meadow).build({ stage = "blockout" }) or { stage = "full" }.
-- Rebuilds Workspace.World.pompom_meadow and its terrain box (x, z -160..160, y -48..48) from scratch.
-- Same seed, same result. Compass angles below: 0 = north (-Z), 90 = east (+X).

local CollectionService = game:GetService("CollectionService")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context
type Palette = Kit.Palette
type Rules = Kit.Rules

export type Options = {
	stage: "blockout" | "full",
	rocketLevel: number?, -- 0..3, default 0
}

local rgb = Color3.fromRGB

local SITE_ID = "pompom_meadow"
local ORIGIN = Vector3.zero
local SEED = 11
local DISC_Y = -38

local GRASS = rgb(110, 214, 190)
local SHADOW_GRASS = rgb(78, 184, 170)
local PATH_SAND = rgb(248, 220, 184)
local STONE = rgb(204, 176, 220)
local PINK = rgb(255, 158, 178)
local LIGHT_PINK = rgb(255, 196, 204)
local CREAM = rgb(255, 240, 222)
local LILAC = rgb(190, 150, 255)
local WHITE = rgb(255, 255, 255)
local BARK = rgb(172, 124, 132)
local BARK_LIGHT = rgb(188, 138, 144)
local WATER = rgb(120, 226, 240)
local EARTH = rgb(150, 112, 128)
local INK = rgb(74, 62, 112)
local HAZE = rgb(255, 214, 204)
local PLANET = rgb(255, 150, 170)
local LAMP = rgb(255, 190, 214)

local BORDER: { Kit.BorderPoint } = {
	{ x = -30, z = -108, kind = "PompomHill", top = 16 },
	{ x = 30, z = -110, kind = "PompomHill", top = 16 },
	{ x = 74, z = -92, kind = "PompomHill", top = 16 },
	{ x = 104, z = -50, kind = "CloudEdge", top = -34 },
	{ x = 110, z = 0, kind = "CloudEdge", top = -34 },
	{ x = 100, z = 48, kind = "PompomHill", top = 16 },
	{ x = 66, z = 92, kind = "PompomHill", top = 16 },
	{ x = 20, z = 108, kind = "RoundRocks", top = 12 },
	{ x = -36, z = 106, kind = "RoundRocks", top = 12 },
	{ x = -82, z = 84, kind = "PompomHill", top = 16 },
	{ x = -108, z = 30, kind = "PompomHill", top = 16 },
	{ x = -102, z = -36, kind = "PompomHill", top = 16 },
	{ x = -72, z = -86, kind = "PompomHill", top = 16 },
}

local v2 = Vector2.new
local PATHS: { Kit.Path } = {
	{
		name = "Main",
		width = 10,
		points = { v2(0, 78), v2(4, 54), v2(10, 30), v2(12, 0), v2(14, -38) },
		lamps = { first = 14, every = 26, count = 4 },
	},
	{
		name = "Pond",
		width = 8,
		points = { v2(12, 2), v2(28, -10), v2(41, -18) },
		lamps = { first = 11, every = 14, count = 2 },
	},
	{ name = "KioskArm", width = 8, points = { v2(5, 52), v2(24, 48) }, lamps = { first = 10, every = 26, count = 1 } },
	{ name = "PadArm", width = 8, points = { v2(2, 70), v2(-28, 65) }, lamps = { first = 15, every = 26, count = 1 } },
	{
		name = "NookArm",
		width = 5,
		points = { v2(12, -4), v2(-20, -22), v2(-52, -40) },
		lamps = { first = 26, every = 26, count = 2 },
	},
}

local TERRAIN: Kit.TerrainSpec = {
	base = 0,
	discY = DISC_Y,
	seed = SEED,
	shapes = {
		{ kind = "mound", x = 16, z = -66, rx = 40, rz = 40, height = 7 },
		{ kind = "mound", x = -62, z = -46, rx = 34, rz = 34, height = 5 },
		{ kind = "mound", x = -72, z = 14, rx = 26, rz = 26, height = 3 },
		{ kind = "plateau", x = 62, z = -22, rx = 13, rz = 13, top = -2, edge = 6 },
	},
	border = BORDER,
	paths = PATHS,
	slots = {
		ground = { slot = 23, material = Enum.Material.Grass, variant = "SP_MeadowLawn", studsPerTile = 26, color = GRASS },
		path = { slot = 24, material = Enum.Material.Sand, variant = "SP_MeadowPath", studsPerTile = 20, color = PATH_SAND },
		slope = { slot = 25, material = Enum.Material.Limestone, variant = "SP_MeadowCliff", studsPerTile = 34, color = STONE },
	},
}

local FLOWERS: Kit.SpotSpec = {
	id = "meadow_flowers",
	name = "Flower Patch",
	x = -13,
	y = 0,
	z = 36,
	radius = 14,
	anchorY = 0.4,
	anchorYaw = -163,
	sign = { x = -0.9, y = 0, z = 48, yaw = -178 },
	accent = PINK,
}
local POND: Kit.SpotSpec = {
	id = "meadow_pond",
	name = "Bubble Pond",
	x = 62,
	y = -2,
	z = -22,
	radius = 22,
	anchorY = -0.9,
	anchorYaw = 148,
	sign = { x = 52.6, y = 0, z = 1.2, yaw = 115 },
	accent = PINK,
}

local SPAWN = { x = 0, y = 0, z = 78, yaw = -6 }
local PAD = { x = -40, y = 0, z = 64, yaw = 0, rampYaw = -85, rocketYaw = -84 }
local KIOSK = { x = 30, y = 0, z = 46, yaw = 124 }
local BOOK = { x = 45, y = 0, z = 58, yaw = 102 }
local TREE = { x = 16, y = 7, z = -66, yaw = 174 }
local HIDEOUT = { x = -64, y = 4.9, z = -44, yaw = -107 }

local PINK_TREE: Palette = { trunk = BARK, crown = PINK, crown2 = rgb(255, 172, 188), crown3 = LIGHT_PINK }
local PALE_TREE: Palette = { trunk = BARK_LIGHT, crown = LIGHT_PINK, crown2 = rgb(255, 184, 196), crown3 = rgb(255, 224, 226) }
local LILAC_TREE: Palette = { trunk = BARK, crown = LILAC, crown2 = rgb(204, 170, 255), crown3 = rgb(222, 196, 255) }
local TREES = { PINK_TREE, PALE_TREE, LILAC_TREE }
local DARK_BUSH: Palette = { leaf = SHADOW_GRASS, leaf2 = rgb(94, 198, 180), leaf3 = GRASS }
local PALE_BUSH: Palette = { leaf = rgb(94, 200, 180), leaf2 = GRASS, leaf3 = rgb(140, 226, 206) }
local BUSHES = { DARK_BUSH, PALE_BUSH }
local LILAC_FLOWER: Palette = { stem = SHADOW_GRASS, petal = LILAC, center = CREAM }
local WHITE_FLOWER: Palette = { stem = SHADOW_GRASS, petal = WHITE, center = CREAM }
local FLOWERS_MIXED = { LILAC_FLOWER, WHITE_FLOWER, LILAC_FLOWER }
local GRASSES: { Palette } = { { blade = SHADOW_GRASS }, { blade = rgb(92, 196, 176) } }
local ROCKS: { Palette } = { { rock = STONE }, { rock = rgb(190, 164, 212) } }
local REED: Palette = { stem = rgb(70, 168, 150), head = BARK }
local PATH_LAMP: Palette = { post = INK, lamp = rgb(255, 214, 228), lampNight = LAMP }

local GROUPS: { Kit.Group } = {
	{ name = "TreesWest", template = "T_PompomTree", x = -86, z = -8, radius = 9, count = 3, scaleMin = 0.8, scaleMax = 1.2, scales = { 1.2, 1, 0.8 }, palettes = TREES },
	{ name = "TreesNorthWest", template = "T_PompomTree", x = -40, z = -86, radius = 9, count = 3, scaleMin = 0.8, scaleMax = 1.1, scales = { 1.1, 1, 0.8 }, palettes = TREES },
	{ name = "TreesNorthEast", template = "T_PompomTree", x = 70, z = -68, radius = 8, count = 3, scaleMin = 0.7, scaleMax = 1.1, scales = { 1.1, 0.9, 0.7 }, palettes = TREES },
	{ name = "RocksSouth", template = "T_RoundRock", x = -64, z = 88, radius = 5, count = 4, scaleMin = 0.6, scaleMax = 1.6, scales = { 1.6, 1.2, 0.8, 0.6 }, palettes = ROCKS, maxDistance = 7 },
	{ name = "BushesWest", template = "T_PuffBush", x = -84, z = -22, radius = 8, count = 5, scaleMin = 0.8, scaleMax = 1.4, palettes = BUSHES },
	{ name = "BushesNorth", template = "T_PuffBush", x = -22, z = -90, radius = 8, count = 5, scaleMin = 0.8, scaleMax = 1.4, palettes = BUSHES },
	{ name = "BushesKiosk", template = "T_PuffBush", x = 76, z = 58, radius = 8, count = 4, scaleMin = 0.9, scaleMax = 1.3, palettes = BUSHES },
	{ name = "FlowersWest", template = "T_LoopFlower", x = -52, z = 6, radius = 7, count = 9, scaleMin = 0.8, scaleMax = 1.2, palettes = FLOWERS_MIXED, clumps = 2 },
	{ name = "FlowersSouth", template = "T_LoopFlower", x = 70, z = 36, radius = 7, count = 8, scaleMin = 0.8, scaleMax = 1.2, palettes = FLOWERS_MIXED, clumps = 2 },
	{ name = "GrassMiddle", template = "T_GrassTuft", x = 36, z = 4, radius = 8, count = 8, scaleMin = 0.8, scaleMax = 1.1, palettes = GRASSES, clumps = 2 },
	{ name = "GrassWest", template = "T_GrassTuft", x = -34, z = 2, radius = 10, count = 14, scaleMin = 0.8, scaleMax = 1.3, palettes = GRASSES, clumps = 3 },
	{ name = "GrassSouth", template = "T_GrassTuft", x = 64, z = 72, radius = 9, count = 10, scaleMin = 0.8, scaleMax = 1.3, palettes = GRASSES, clumps = 3 },
}

-- Towards the player's arrival (163 degrees) the bed stays open, so that the alien is never hidden.
local FLOWER_BED: Kit.Group = {
	name = "BedFlower",
	template = "T_LoopFlower",
	x = FLOWERS.x,
	z = FLOWERS.z,
	radius = 11,
	count = 16,
	scaleMin = 0.7,
	scaleMax = 1.1,
	palettes = FLOWERS_MIXED,
	clumps = 5,
	spotId = FLOWERS.id,
	keepOpen = { from = 110, to = 215 },
	maxDistance = 12.4,
}
local FLOWER_GRASS: Kit.Group = {
	name = "BedGrass",
	template = "T_GrassTuft",
	x = FLOWERS.x,
	z = FLOWERS.z,
	radius = 12,
	count = 20,
	scaleMin = 0.8,
	scaleMax = 1.2,
	palettes = GRASSES,
	clumps = 6,
	spotId = FLOWERS.id,
	maxDistance = 13,
}

type Around = { compass: number, distance: number, size: number }
local function around(compass: number, distance: number, size: number): Around
	return { compass = compass, distance = distance, size = size }
end

-- Three clumps, each large, medium, small, in the north, west and north-east of the ring.
local GIANT_FLOWERS = {
	around(-8, 11, 2.4),
	around(10, 12, 1.9),
	around(0, 8.8, 1.6),
	around(-66, 11.2, 2.2),
	around(-86, 10.6, 1.7),
	around(-50, 9, 1.6),
	around(52, 11.2, 2.1),
	around(70, 12, 1.7),
	around(38, 9.4, 1.6),
}
local REEDS = {
	around(350, 17.4, 1.2),
	around(356, 18.2, 0.95),
	around(2, 17.2, 1.05),
	around(345, 18.4, 0.8),
	around(8, 18.3, 0.85),
	around(86, 17.4, 1.15),
	around(92, 18.2, 0.9),
	around(80, 18.3, 0.8),
	around(98, 17.3, 1),
	around(74, 17.4, 0.9),
	around(136, 17.3, 1.1),
	around(142, 18.2, 0.85),
	around(130, 18.3, 0.9),
	around(148, 17.4, 0.8),
}
local SHORE_STONES = {
	around(30, 18, 0.6),
	around(38, 17.6, 0.4),
	around(23, 17.4, 0.3),
	around(112, 18.2, 0.55),
	around(119, 17.4, 0.35),
	around(170, 18, 0.5),
	around(177, 17.3, 0.3),
	around(300, 18, 0.6),
	around(308, 17.5, 0.38),
}
local LILY_PADS = {
	around(86, 11.8, 5),
	around(107, 13.2, 3.2),
	around(2, 12.4, 4.2),
	around(338, 13.2, 3),
	around(252, 12.6, 3.6),
}
local BUBBLE_VENTS = { around(44, 9.4, 2.4), around(160, 9.8, 2.4), around(292, 9, 2.4) }

local EDGES: { [string]: { Kit.EdgeLayer } } = {
	PompomHill = {
		{ template = "T_PompomTree", perCluster = 1, scaleMin = 0.9, scaleMax = 1.15, from = 4, to = 16, palettes = TREES },
		{ template = "T_PuffBush", perCluster = 2, scaleMin = 1, scaleMax = 1.6, from = -6, to = 6, palettes = BUSHES },
		{ template = "T_GrassTuft", perCluster = 4, scaleMin = 1, scaleMax = 1.5, from = -8, to = 4, palettes = GRASSES },
	},
	CloudEdge = { -- low, the view over the clouds stays free
		{ template = "T_RoundRock", perCluster = 1, scaleMin = 0.6, scaleMax = 0.9, from = 0, to = 3, palettes = ROCKS },
		{ template = "T_LoopFlower", perCluster = 2, scaleMin = 0.8, scaleMax = 1.1, from = -4, to = 1, palettes = FLOWERS_MIXED },
		{ template = "T_GrassTuft", perCluster = 4, scaleMin = 1, scaleMax = 1.5, from = -5, to = 2, palettes = GRASSES },
	},
	RoundRocks = {
		{ template = "T_RoundRock", perCluster = 1, scaleMin = 1.6, scaleMax = 2.4, from = 1, to = 9, palettes = ROCKS },
		{ template = "T_RoundRock", perCluster = 2, scaleMin = 0.6, scaleMax = 1, from = -3, to = 4, palettes = ROCKS },
		{ template = "T_GrassTuft", perCluster = 4, scaleMin = 1, scaleMax = 1.5, from = -6, to = 4, palettes = GRASSES },
	},
}
local EDGE_ORDER = { "PompomHill", "CloudEdge", "RoundRocks" }

local HILLS: { Kit.Silhouette } = {
	{ x = -330, y = -95, z = -330, diameter = 260 },
	{ x = -90, y = -108, z = -430, diameter = 290 },
	{ x = 210, y = -120, z = -440, diameter = 300 },
	{ x = -430, y = -90, z = 40, diameter = 250 },
	{ x = -260, y = -95, z = 330, diameter = 240 },
	{ x = 160, y = -100, z = 360, diameter = 250 },
}

local CLOUD_WHITE, CLOUD_ROSE, CLOUD_PINK = rgb(255, 250, 250), rgb(255, 238, 241), rgb(255, 226, 232)
local CLOUDS: { Kit.Cloud } = {
	{ x = 205, y = -30, z = -120, size = Vector3.new(90, 22, 60), color = CLOUD_WHITE },
	{ x = 250, y = -30, z = -60, size = Vector3.new(130, 28, 76), color = CLOUD_ROSE },
	{ x = 200, y = -30, z = 10, size = Vector3.new(96, 24, 64), color = CLOUD_WHITE },
	{ x = 262, y = -30, z = 62, size = Vector3.new(124, 30, 72), color = CLOUD_PINK },
	{ x = 212, y = -30, z = 130, size = Vector3.new(100, 24, 62), color = CLOUD_ROSE },
	{ x = 350, y = -30, z = -150, size = Vector3.new(160, 34, 90), color = CLOUD_PINK },
	{ x = 380, y = -30, z = -30, size = Vector3.new(150, 32, 88), color = CLOUD_WHITE },
	{ x = 410, y = -30, z = 80, size = Vector3.new(160, 34, 90), color = CLOUD_ROSE },
	{ x = 340, y = -30, z = 160, size = Vector3.new(140, 30, 80), color = CLOUD_PINK },
}

-- The haze may swallow the planet. Then lower this: distance and diameter shrink together.
local SKY_SCALE = 1
local PLANET_CENTER = Vector3.new(433, 138, -606)
local PLANET_DIAMETER = 150
local PLANET_TILT = -22 -- +22 would show the ring edge-on from the meadow

local AMBIENT_ZONES: { Kit.AmbientZone } = {
	{ id = "meadow_wind", x = 0, y = 10, z = 0, radius = 160 },
	{ id = "pond_bubbles", x = 62, y = 0, z = -22, radius = 40 },
	{ id = "flowers_hum", x = -13, y = 2, z = 36, radius = 25 },
	{ id = "tree_snore", x = 16, y = 17, z = -60, radius = 45 },
}

local function newRules(): Rules
	return {
		border = BORDER,
		paths = PATHS,
		spots = { FLOWERS, POND },
		circles = {
			{ x = SPAWN.x, z = SPAWN.z, radius = 8 },
			{ x = PAD.x, z = PAD.z, radius = 18 }, -- with the ramp
			{ x = KIOSK.x, z = KIOSK.z, radius = 10 },
			{ x = 22.6, z = 46.4, radius = 4 }, -- Pip
			{ x = BOOK.x, z = BOOK.z, radius = 9 },
			{ x = FLOWERS.sign.x, z = FLOWERS.sign.z, radius = 5 },
			{ x = POND.sign.x, z = POND.sign.z, radius = 5 },
			{ x = TREE.x, z = TREE.z, radius = 20 },
			{ x = HIDEOUT.x, z = HIDEOUT.z, radius = 8 },
		},
		placed = {},
	}
end

local function atCompass(spot: Kit.SpotSpec, item: Around): (number, number)
	local angle = math.rad(item.compass)
	return spot.x + math.sin(angle) * item.distance, spot.z - math.cos(angle) * item.distance
end

-- Fixed places -----------------------------------------------------------------

local function buildSpawn(context: Context, floors: Folder)
	local at: CFrame = Kit.stand(context, "Spawn", SPAWN.x, SPAWN.y, SPAWN.z, SPAWN.yaw)
	local spawnPart = Instance.new("SpawnLocation")
	spawnPart.Name = "Spawn"
	spawnPart.Size = Vector3.new(8, 1, 8)
	spawnPart.CFrame = at * CFrame.new(0, -0.3, 0)
	spawnPart.Anchored = true
	spawnPart.CanTouch = false
	spawnPart.Transparency = 1 -- the round plate below is what players see
	spawnPart.CastShadow = false
	spawnPart.Neutral = true
	spawnPart.Duration = 0
	spawnPart.Enabled = true
	spawnPart.Parent = context.container
	Kit.part(floors, "SpawnRim", "Upright", Vector3.new(11.5, 1.1, 11.5), at * CFrame.new(0, -0.45, 0), PINK)
	Kit.part(floors, "SpawnPlate", "Upright", Vector3.new(10, 1.2, 10), at * CFrame.new(0, -0.4, 0), CREAM)
end

local function buildPadAndRocket(context: Context, rocketLevel: number)
	local at: CFrame = Kit.stand(context, "LandingPad", PAD.x, PAD.y, PAD.z, PAD.yaw)
	Kit.landingPad(context, context.container, at, PAD.rampYaw, PLANET)
	local rocketAt = Kit.at(at.Position + Vector3.new(0, Kit.PAD_TOP + 0.1, 0), PAD.rocketYaw)
	Kit.rocket(context.container, rocketAt, rocketLevel)
end

local CROWN = {
	{ name = "CrownMain", center = Vector3.new(0, 32, 0), diameter = 26, color = PINK },
	{ name = "CrownLeft", center = Vector3.new(-14, 27, 2), diameter = 18, color = rgb(255, 172, 188) },
	{ name = "CrownRight", center = Vector3.new(13, 28, 3), diameter = 18, color = rgb(255, 172, 188) },
	{ name = "CrownBack", center = Vector3.new(5, 25, 12), diameter = 14, color = PINK },
	{ name = "CrownFront", center = Vector3.new(-5, 25.5, -11), diameter = 14, color = rgb(255, 184, 196) },
	{ name = "CrownTop", center = Vector3.new(3, 42, -1), diameter = 12, color = LIGHT_PINK },
}
local TRUNK = {
	{ x = 0, y = 4, diameter = 11, height = 9, color = BARK },
	{ x = 0, y = 11, diameter = 9.4, height = 9, color = BARK_LIGHT },
	{ x = 0.3, y = 18, diameter = 8.4, height = 9, color = BARK },
	{ x = -0.3, y = 24, diameter = 7.6, height = 8, color = BARK_LIGHT },
}
-- Which crown ball, where the light patch sits on it, and how wide it is.
local HIGHLIGHTS = {
	{ ball = 1, direction = Vector3.new(-0.45, 0.78, -0.42), width = 9 },
	{ ball = 2, direction = Vector3.new(-0.4, 0.85, -0.35), width = 7.4 },
	{ ball = 3, direction = Vector3.new(0.3, 0.85, -0.4), width = 7.4 },
}
local LANTERNS = { -- x, z, length of the string
	Vector3.new(-19, 2, 4),
	Vector3.new(-17, 7, 6),
	Vector3.new(-12, 8, 3.4),
	Vector3.new(-16, -4, 5.2),
	Vector3.new(19, 2, 4.4),
	Vector3.new(16, 8, 3),
	Vector3.new(18, -2.5, 5.6),
	Vector3.new(9, 15, 4),
	Vector3.new(2, 16, 5.4),
	Vector3.new(-10, -12.5, 3.2),
}
local SWING = { x = 13, z = -2, height = 2.2, ropeGap = 2.1 }
local FACE_RADIUS = TRUNK[2].diameter / 2

-- Height of the lowest leaf above local (x, z), nil outside the crown.
local function crownBottom(x: number, z: number): number?
	local lowest: number? = nil
	for _, ball in CROWN do
		local radius = ball.diameter / 2
		local square = radius * radius - (x - ball.center.X) ^ 2 - (z - ball.center.Z) ^ 2
		if square > 0 then
			lowest = math.min(lowest or math.huge, ball.center.Y - math.sqrt(square))
		end
	end
	return lowest
end

local function buildFace(model: Model, at: CFrame)
	local function onTrunk(name: string, degrees: number, height: number, roll: number, size: Vector3, color: Color3)
		local frame = at
			* CFrame.new(0, height, 0)
			* CFrame.Angles(0, math.rad(-degrees), 0)
			* CFrame.new(0, 0, -FACE_RADIUS)
			* CFrame.Angles(0, 0, math.rad(roll))
		Kit.part(model, name, "Egg", size, frame, color)
	end
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		onTrunk("EyeLid" .. suffix, 28 * side, 11, 0, Vector3.new(3, 0.7, 0.6), INK)
		onTrunk("LashOuter" .. suffix, 47 * side, 11.2, 30 * side, Vector3.new(1, 0.5, 0.5), INK)
		onTrunk("LashInner" .. suffix, 42 * side, 10.6, -30 * side, Vector3.new(0.9, 0.5, 0.5), INK)
		onTrunk("Blush" .. suffix, 46 * side, 9.6, 0, Vector3.new(1.9, 1.1, 0.4), rgb(255, 150, 170))
	end
	onTrunk("Mouth", 0, 9.6, 0, Vector3.new(1.1, 1.1, 0.4), rgb(120, 74, 96))
end

local function buildTree(context: Context)
	local at: CFrame = Kit.stand(context, "Landmark", TREE.x, TREE.y, TREE.z, TREE.yaw)
	local model: Model = Kit.model(context.container, "Landmark")
	model:SetAttribute("BreathHeight", 30)
	model:SetAttribute("BreathAmount", 0.02)
	model:SetAttribute("BreathSeconds", 5)

	local foot: Part? = nil
	for index, ring in TRUNK do
		local size = Vector3.new(ring.diameter, ring.height, ring.diameter)
		local frame = at * CFrame.new(ring.x, ring.y, 0)
		local part = Kit.part(model, `Trunk_0{index}`, "Upright", size, frame, ring.color, { collide = index <= 3 })
		foot = foot or part
	end
	for index = 1, 5 do -- the first root is beside the front, below the face nothing sticks out
		local root = at * CFrame.Angles(0, math.rad(index * 72 - 36), 0) * CFrame.new(0, 0.3, -6)
		Kit.part(model, `Root_0{index}`, "Ball", Vector3.one * 5, root, BARK)
	end
	buildFace(model, at)

	for _, ball in CROWN do
		local part = Kit.part(model, ball.name, "Ball", Vector3.one * ball.diameter, at * CFrame.new(ball.center), ball.color)
		CollectionService:AddTag(part, "SP_LandmarkMove")
	end
	for index, patch in HIGHLIGHTS do
		local ball = CROWN[patch.ball]
		local surface: CFrame = Kit.onEgg(ball.center, Vector3.one * ball.diameter / 2, patch.direction)
		local size = Vector3.new(patch.width, 3, patch.width)
		local frame = at * surface * CFrame.new(0, -1.1, 0) -- 0.4 studs stick out
		local part = Kit.part(model, `Highlight_0{index}`, "Egg", size, frame, rgb(255, 224, 226))
		CollectionService:AddTag(part, "SP_LandmarkMove")
	end

	for index, spot in LANTERNS do
		local bottom = crownBottom(spot.X, spot.Y)
		if bottom == nil then
			Kit.warn(context, `lantern {index} hangs outside the crown`)
			continue
		end
		-- The string starts inside the leaves, so breathing never opens a gap.
		local length = spot.Z + 0.8
		local cord = at * CFrame.new(spot.X, bottom + 0.8 - length / 2, spot.Y)
		Kit.part(model, string.format("LanternString_%02d", index), "Upright", Vector3.new(0.3, length, 0.3), cord, CREAM)
		local lamp = at * CFrame.new(spot.X, bottom - spot.Z - 0.9, spot.Y)
		local look = { material = Enum.Material.Glass, transparency = 0.4 }
		local part = Kit.part(model, string.format("Lantern_%02d", index), "Ball", Vector3.one * 2.4, lamp, rgb(190, 240, 255), look)
		Kit.glowsAtNight(part, rgb(190, 240, 255))
	end

	-- The hill falls away under the swing, so its height is measured from the ground there.
	local below = at * Vector3.new(SWING.x, 0, SWING.z)
	local ground: Vector3 = Kit.ground(context, below.X - ORIGIN.X, below.Z - ORIGIN.Z)
	local boardY = ground.Y - at.Position.Y + SWING.height
	local ropeTop = (crownBottom(SWING.x, SWING.z) or 20) + 0.8
	Kit.seat(model, "Swing", Vector3.new(5, 0.5, 2), at * CFrame.new(SWING.x, boardY, SWING.z), CREAM)
	for _, side in { -1, 1 } do
		local rope = at * CFrame.new(SWING.x + SWING.ropeGap * side, (boardY + ropeTop) / 2, SWING.z)
		local name = "SwingRope" .. (if side < 0 then "Left" else "Right")
		Kit.part(model, name, "Upright", Vector3.new(0.3, ropeTop - boardY, 0.3), rope, CREAM)
	end

	local lamp = Kit.carrier(model, "CrownLight", at * CFrame.new(0, 22, -8))
	Kit.light(lamp, "Light", 30, 0.7, PINK)
	Kit.setPivot(model, foot, at)
end

local function buildWater(geometry: Folder)
	local water = Kit.folder(geometry, "Water")
	-- Wider than the pond: its edge ends inside the shore instead of standing free in the basin.
	local size = Vector3.new(38, 0.3, 38)
	local frame = CFrame.new(ORIGIN + Vector3.new(POND.x, -0.75, POND.z))
	local look = { material = Enum.Material.Glass, transparency = 0.35 }
	local pond = Kit.part(water, "PondWater", "Upright", size, frame, WATER, look)
	pond.CastShadow = false
	pond:SetAttribute("LF_Asset", "Materials/water_caustics/water_caustics_cyan_000")
end

-- Habitats ---------------------------------------------------------------------

local function decorateFlowers(context: Context, habitat: Folder, rules: Rules, rng: Random)
	local ground: Vector3 = Kit.ground(context, FLOWERS.x, FLOWERS.z)
	Kit.part(habitat, "Mound", "Egg", Vector3.new(7, 1.2, 7), CFrame.new(ground), EARTH)
	Kit.part(habitat, "Burrow", "Upright", Vector3.new(3, 0.1, 3), CFrame.new(ground + Vector3.new(0, 0.6, 0)), rgb(58, 44, 66))

	for index, item in GIANT_FLOWERS do
		local x, z = atCompass(FLOWERS, item)
		local yaw = math.rad(FLOWERS.anchorYaw + rng:NextNumber(-22, 22))
		local frame = Kit.propFrame(context, "T_LoopFlower", x, z, item.size, yaw, rng)
		local palette = Kit.shade(FLOWERS_MIXED[(index - 1) % #FLOWERS_MIXED + 1], rng)
		local flower = Kit.prop(context, habitat, "T_LoopFlower", `GiantFlower_0{index}`, frame, item.size, palette)
		flower:SetAttribute("Turn", true)
		Kit.occupy(rules, x, z, Kit.footprint("T_LoopFlower", item.size) * 0.5)
	end

	-- Small prints lead from the arrival side to the burrow.
	local arrival = CFrame.new(FLOWERS.x, 0, FLOWERS.z) * CFrame.Angles(0, math.rad(FLOWERS.anchorYaw), 0)
	for index = 1, 4 do
		local side = if index % 2 == 0 then 0.7 else -0.7
		local place = arrival * Vector3.new(side, 0, -3.2 - index * 2)
		local position: Vector3 = Kit.ground(context, place.X, place.Z)
		Kit.part(habitat, `Footprint_0{index}`, "Egg", Vector3.new(0.9, 0.16, 1.2), Kit.at(position, FLOWERS.anchorYaw), EARTH)
	end
	Kit.scatter(context, habitat, FLOWER_BED, rules, rng)
	Kit.scatter(context, habitat, FLOWER_GRASS, rules, rng)
end

local function decoratePond(context: Context, habitat: Folder, rng: Random)
	local waterTop = ORIGIN.Y - 0.6
	for index, item in REEDS do
		local x, z = atCompass(POND, item)
		local frame = Kit.propFrame(context, "T_Reed", x, z, item.size, rng:NextNumber(0, 6), rng)
		Kit.prop(context, habitat, "T_Reed", string.format("Reed_%02d", index), frame, item.size, Kit.shade(REED, rng))
	end
	for index, item in SHORE_STONES do
		local x, z = atCompass(POND, item)
		local frame = Kit.propFrame(context, "T_RoundRock", x, z, item.size, 0, rng)
		Kit.prop(context, habitat, "T_RoundRock", `ShoreStone_0{index}`, frame, item.size, Kit.shade(ROCKS[index % 2 + 1], rng))
	end
	for index, item in LILY_PADS do
		local x, z = atCompass(POND, item)
		local frame = CFrame.new(ORIGIN.X + x, waterTop + 0.12, ORIGIN.Z + z)
		local pad = Kit.part(habitat, `LilyPad_0{index}`, "Upright", Vector3.new(item.size, 0.3, item.size), frame, rgb(120, 220, 160))
		pad.CastShadow = false
		pad:SetAttribute("Sway", "float")
		CollectionService:AddTag(pad, "SP_Sway")
	end
	for index, item in BUBBLE_VENTS do
		local x, z = atCompass(POND, item)
		local bottom: Vector3 = Kit.ground(context, x, z)
		local center = bottom + Vector3.new(0, 0.8, 0)
		local vent = Kit.part(habitat, `BubbleVent_0{index}`, "Ball", Vector3.one * item.size, CFrame.new(center), STONE)
		CollectionService:AddTag(vent, "SP_BubbleVent")
		local mouth = CFrame.new(center + Vector3.new(0, item.size / 2 - 0.05, 0))
		Kit.part(habitat, `VentMouth_0{index}`, "Upright", Vector3.new(1.1, 0.12, 1.1), mouth, INK)
	end
end

local function buildHideout(context: Context, geometry: Folder, rng: Random)
	local at: CFrame = Kit.stand(context, "Hideout", HIDEOUT.x, HIDEOUT.y, HIDEOUT.z, HIDEOUT.yaw)
	local model = Kit.hideout(geometry, at, BARK, LAMP)
	for index, bush in { Vector3.new(-3.2, 1.25, 4.6), Vector3.new(1.4, 1.05, 5.4), Vector3.new(4.9, 0.85, 4.2) } do
		local place = at * Vector3.new(bush.X, 0, bush.Z)
		local frame = Kit.propFrame(context, "T_PuffBush", place.X - ORIGIN.X, place.Z - ORIGIN.Z, bush.Y, index * 2, rng)
		Kit.prop(context, model, "T_PuffBush", `Bush_0{index}`, frame, bush.Y, Kit.shade(BUSHES[index % 2 + 1], rng))
	end
end

local function buildBackdrop(context: Context, full: boolean)
	local model: Model = Kit.backdropModel(context)
	Kit.groundDisc(context, model, DISC_Y, Kit.mix(rgb(255, 214, 222), HAZE, 0.3))
	if full then
		Kit.silhouettes(context, model, HILLS, SHADOW_GRASS, HAZE)
		Kit.clouds(context, model, CLOUDS)
		Kit.ringPlanet(context, model, PLANET_CENTER * SKY_SCALE, PLANET_DIAMETER * SKY_SCALE, PLANET_TILT)
	end
end

local Site = {}

function Site.build(options: Options): Kit.Stats
	local full = options.stage == "full"
	local context: Context = Kit.begin(SITE_ID, ORIGIN)
	local rules = newRules()
	local rng = Random.new(SEED)

	Kit.terrain(context, TERRAIN)
	buildBackdrop(context, full)

	local geometry: Folder = Kit.folder(context.container, "Geometry")
	Kit.borderWalls(context, Kit.folder(geometry, "Border"), BORDER)
	buildSpawn(context, Kit.folder(geometry, "Floors"))
	buildPadAndRocket(context, options.rocketLevel or 0)
	Kit.kiosk(context, context.container, Kit.stand(context, "Kiosk", KIOSK.x, KIOSK.y, KIOSK.z, KIOSK.yaw))
	Kit.indexBoard(context.container, Kit.stand(context, "IndexBoard", BOOK.x, BOOK.y, BOOK.z, BOOK.yaw))
	buildWater(geometry)
	task.wait()
	buildTree(context)

	local spots: Folder = Kit.folder(context.container, "Spots")
	local _, flowerHabitat = Kit.spot(context, spots, FLOWERS)
	local _, pondHabitat = Kit.spot(context, spots, POND)
	Kit.ambientZones(context, AMBIENT_ZONES)
	task.wait()

	if full then
		decorateFlowers(context, flowerHabitat, rules, rng)
		decoratePond(context, pondHabitat, rng)
		buildHideout(context, geometry, rng)
		Kit.pathLamps(context, Kit.folder(geometry, "Paths"), PATHS, PATH_LAMP, rules, rng)
		local props = Kit.folder(geometry, "Props")
		for _, group in GROUPS do
			Kit.scatter(context, props, group, rules, rng)
		end
		local border = geometry:FindFirstChild("Border")
		for _, kind in EDGE_ORDER do
			Kit.edge(context, border, BORDER, kind, EDGES[kind], rules, rng)
		end
	end
	return Kit.stats(context)
end

return Site
