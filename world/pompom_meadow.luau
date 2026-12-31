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
local PATH_EDGE = rgb(232, 190, 160)
local STONE = rgb(204, 176, 220)
local PINK = rgb(255, 158, 178)
local LIGHT_PINK = rgb(255, 196, 204)
local CREAM = rgb(255, 240, 222)
local LILAC = rgb(190, 150, 255)
local WHITE = rgb(255, 255, 255)
local BARK = rgb(172, 124, 132)
local INK = rgb(74, 62, 112)
local WATER = rgb(120, 226, 240)
local EARTH = rgb(150, 112, 128)
local HAZE = rgb(255, 214, 204)
local PLANET = rgb(255, 150, 170)
local LAMP = rgb(255, 190, 214)
local LAMP_NIGHT = rgb(200, 110, 150)
local RASPBERRY = rgb(214, 84, 130)

local BORDER: { Kit.BorderPoint } = {
	{ x = -30, z = -108, kind = "PompomHill", top = 20 },
	{ x = 30, z = -110, kind = "PompomHill", top = 12 },
	{ x = 74, z = -92, kind = "PompomHill", top = 14 },
	{ x = 104, z = -50, kind = "CloudEdge", top = -34 },
	{ x = 110, z = 0, kind = "CloudEdge", top = -34 },
	{ x = 100, z = 48, kind = "PompomHill", top = 16 },
	{ x = 66, z = 92, kind = "PompomHill", top = 16 },
	{ x = 20, z = 108, kind = "RoundRocks", top = 12 },
	{ x = -36, z = 106, kind = "RoundRocks", top = 12 },
	{ x = -82, z = 84, kind = "PompomHill", top = 12 },
	{ x = -108, z = 30, kind = "PompomHill", top = 22 },
	{ x = -102, z = -36, kind = "PompomHill", top = 14 },
	{ x = -72, z = -86, kind = "PompomHill", top = 24 },
}

local v2 = Vector2.new
local PATHS: { Kit.Path } = {
	{ name = "Main", width = 10, points = { v2(0, 78), v2(4, 54), v2(10, 30), v2(12, 0), v2(13.4, -24), v2(15, -49) } },
	{ name = "KioskArm", width = 8, points = { v2(5, 52), v2(28, 52) } },
	{ name = "PadArm", width = 8, points = { v2(0, 72), v2(-24, 62), v2(-42, 37) } },
	{ name = "PondArm", width = 8, points = { v2(12, 4), v2(27, -9), v2(41, -16) } },
	{ name = "BookArm", width = 6, stones = true, points = { v2(24, 59), v2(36, 63), v2(54, 52) } },
	{ name = "NookArm", width = 6, stones = true, points = { v2(12, -4), v2(-20, -22), v2(-57, -42) } },
}
-- None at the arms to the kiosk and the pad: there they would stand in front of what they lead to.
local LAMPS =
	{ v2(9.7, 65.4), v2(18, 31), v2(4.5, 14), v2(26, 2.5), v2(6, -24), v2(29.5, -19), v2(-20, -15), v2(-44, -29) }

local TERRAIN: Kit.TerrainSpec = {
	base = 0,
	discY = DISC_Y,
	seed = SEED,
	shapes = {
		{ kind = "mound", x = 16, z = -66, rx = 40, rz = 40, height = 7 },
		{ kind = "mound", x = -62, z = -46, rx = 34, rz = 34, height = 5 },
		{ kind = "mound", x = -72, z = 14, rx = 26, rz = 26, height = 3 },
		{ kind = "plateau", x = 62, z = -22, rx = 13, rz = 13, top = -2, edge = 6 },
		{ kind = "plateau", x = -50, z = 22, rx = 15, rz = 15, top = 0, edge = 6 }, -- landing pad
		-- The main path climbs the tree hill in one even slope, so that its flat plates fit.
		{ kind = "ramp", x1 = 13.3, z1 = -24, y1 = 0, x2 = 14.7, z2 = -46, y2 = 3.7, width = 12 },
	},
	border = BORDER,
	slots = {
		ground = { slot = 23, material = Enum.Material.Grass, variant = "SP_MeadowLawn", studsPerTile = 14, color = GRASS },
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
	sign = { x = -24, y = 0, z = 50, yaw = -140 },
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
	sign = { x = 38, y = 0, z = -4, yaw = 135 },
	accent = PINK,
}

local SPAWN = { x = 0, y = 0, z = 78, yaw = -6 }
local PAD = { x = -50, y = 0, z = 22, yaw = 0, rampYaw = -152, rocketYaw = -145 }
local KIOSK = { x = 36, y = 0, z = 50, yaw = 117 }
local BOOK = { x = 61, y = 0, z = 47, yaw = 117 }
local WATER_TOP = -0.6
local TREE = { x = 16, y = 7, z = -66, yaw = 174 }
local HIDEOUT = { x = -64, y = 4.9, z = -44, yaw = -107 }

local PINK_TREE: Palette = { trunk = BARK, crown = rgb(255, 172, 188), crownDark = rgb(244, 138, 166) }
local PALE_TREE: Palette = { trunk = BARK, crown = rgb(255, 206, 210), crownDark = rgb(255, 172, 188) }
local LILAC_TREE: Palette = { trunk = BARK, crown = rgb(206, 174, 255), crownDark = rgb(172, 130, 242) }
local TREES = { PINK_TREE, PALE_TREE, LILAC_TREE }
local BUSH: Palette = { leaf = rgb(58, 160, 158), tip = rgb(110, 214, 190) }
local BLOOMING_BUSH: Palette = { leaf = rgb(58, 160, 158), tip = LIGHT_PINK }
local BUSHES = { BUSH, BUSH, BLOOMING_BUSH, BUSH, BUSH }
-- The centres are never yellow or orange: gold belongs to things the player can use.
local CENTER_NIGHT = rgb(150, 90, 170)
local LILAC_FLOWER: Palette = { stem = SHADOW_GRASS, petal = rgb(168, 118, 255), center = CREAM, centerNight = CENTER_NIGHT }
local PINK_FLOWER: Palette = { stem = SHADOW_GRASS, petal = rgb(255, 128, 164), center = CREAM, centerNight = CENTER_NIGHT }
local WHITE_FLOWER: Palette = { stem = SHADOW_GRASS, petal = WHITE, center = RASPBERRY, centerNight = CENTER_NIGHT }
local FLOWERS_MIXED = { LILAC_FLOWER, WHITE_FLOWER, LILAC_FLOWER, PINK_FLOWER }
local GRASSES: { Palette } = { { blade = rgb(92, 196, 176) }, { blade = rgb(104, 206, 184) } }
local ROCKS: { Palette } = { { rock = STONE }, { rock = rgb(190, 164, 212) } }
local REED: Palette = { stem = rgb(70, 168, 150), head = BARK }
local PATH_LAMP: Palette = { post = rgb(120, 100, 170), lamp = rgb(255, 196, 214), lampNight = LAMP_NIGHT }

local GROUPS: { Kit.Group } = {
	{ name = "TreesWest", template = "T_PompomTree", alternate = "T_PompomTreeTall", x = -86, z = -8, radius = 9, count = 3, scaleMin = 0.7, scaleMax = 1.3, scales = { 1.3, 1, 0.7 }, palettes = TREES },
	{ name = "TreesNorthWest", template = "T_PompomTree", alternate = "T_PompomTreeTall", x = -40, z = -86, radius = 9, count = 3, scaleMin = 0.7, scaleMax = 1.3, scales = { 1.3, 1, 0.7 }, palettes = TREES },
	{ name = "TreesNorthEast", template = "T_PompomTree", alternate = "T_PompomTreeTall", x = 70, z = -68, radius = 8, count = 3, scaleMin = 0.7, scaleMax = 1.3, scales = { 1.3, 1, 0.7 }, palettes = TREES },
	{ name = "RocksSouth", template = "T_RoundRock", x = -64, z = 88, radius = 5, count = 4, scaleMin = 0.6, scaleMax = 1.6, scales = { 1.6, 1.2, 0.8, 0.6 }, palettes = ROCKS, maxDistance = 7 },
	{ name = "BushesWest", template = "T_PuffBush", alternate = "T_PuffBushPlain", x = -84, z = -22, radius = 8, count = 5, scaleMin = 0.8, scaleMax = 1.4, palettes = BUSHES },
	{ name = "BushesNorth", template = "T_PuffBush", alternate = "T_PuffBushPlain", x = -22, z = -90, radius = 8, count = 5, scaleMin = 0.8, scaleMax = 1.4, palettes = BUSHES },
	{ name = "BushesKiosk", template = "T_PuffBush", alternate = "T_PuffBushPlain", x = 76, z = 58, radius = 8, count = 4, scaleMin = 0.9, scaleMax = 1.3, palettes = BUSHES },
	{ name = "FlowersSouth", template = "T_LoopFlower", x = 70, z = 30, radius = 7, count = 9, scaleMin = 0.8, scaleMax = 1.2, palettes = FLOWERS_MIXED, clumps = 2 },
	{ name = "GrassMiddle", template = "T_GrassTuft", x = 40, z = 6, radius = 8, count = 4, scaleMin = 1.2, scaleMax = 1.6, palettes = GRASSES, clumps = 2 },
	{ name = "GrassWest", template = "T_GrassTuft", x = -34, z = 0, radius = 10, count = 7, scaleMin = 1.2, scaleMax = 1.8, palettes = GRASSES, clumps = 2 },
	{ name = "GrassSouth", template = "T_GrassTuft", x = 64, z = 72, radius = 9, count = 5, scaleMin = 1.2, scaleMax = 1.8, palettes = GRASSES, clumps = 2 },
}

-- Small islands on the open lawns: one large, two medium, three small pieces each. dx, dz from the centre.
type LawnPiece = { template: string, dx: number, dz: number, scale: number, palette: Palette }
type Lawn = { name: string, x: number, z: number, pieces: { LawnPiece } }
local LAWNS: { Lawn } = {
	{
		name = "LawnWest",
		x = -72,
		z = 54,
		pieces = {
			{ template = "T_PompomTreeTall", dx = -2, dz = 0, scale = 0.8, palette = PALE_TREE },
			{ template = "T_PuffBush", dx = 4, dz = 3.5, scale = 1, palette = BLOOMING_BUSH },
			{ template = "T_LoopFlower", dx = 4.6, dz = -2, scale = 1.2, palette = WHITE_FLOWER },
			{ template = "T_LoopFlower", dx = 7, dz = -0.4, scale = 0.95, palette = PINK_FLOWER },
		},
	},
	{
		name = "LawnSouthRim",
		x = 60,
		z = 88,
		pieces = {
			{ template = "T_PompomTree", dx = 1, dz = 1, scale = 0.7, palette = PINK_TREE },
			{ template = "T_PuffBush", dx = -5, dz = 1.5, scale = 0.9, palette = BUSH },
			{ template = "T_LoopFlower", dx = -2.6, dz = -4, scale = 1.1, palette = WHITE_FLOWER },
			{ template = "T_LoopFlower", dx = 0.4, dz = -5.4, scale = 0.9, palette = LILAC_FLOWER },
		},
	},
	{
		name = "LawnEast",
		x = 82,
		z = 12,
		pieces = {
			{ template = "T_PompomTree", dx = 1, dz = -1, scale = 0.8, palette = LILAC_TREE },
			{ template = "T_PompomTreeTall", dx = 6.5, dz = 3.5, scale = 0.6, palette = LILAC_TREE },
			{ template = "T_PuffBush", dx = -4.5, dz = 2.5, scale = 1, palette = BLOOMING_BUSH },
			{ template = "T_LoopFlower", dx = -7.2, dz = -1.6, scale = 1.2, palette = WHITE_FLOWER },
			{ template = "T_LoopFlower", dx = -5, dz = -3.6, scale = 0.95, palette = LILAC_FLOWER },
			{ template = "T_LoopFlower", dx = -8.4, dz = 1.4, scale = 0.8, palette = LILAC_FLOWER },
		},
	},
	{
		name = "LawnSouthEast",
		x = 34,
		z = 84,
		pieces = {
			{ template = "T_PompomTree", dx = 2, dz = 1, scale = 0.8, palette = LILAC_TREE },
			{ template = "T_PompomTreeTall", dx = -4, dz = 4.5, scale = 0.6, palette = LILAC_TREE },
			{ template = "T_PuffBush", dx = 6, dz = -3, scale = 1, palette = BUSH },
			{ template = "T_LoopFlower", dx = 0.5, dz = -5, scale = 1.2, palette = PINK_FLOWER },
			{ template = "T_LoopFlower", dx = 2.8, dz = -6.4, scale = 0.95, palette = WHITE_FLOWER },
			{ template = "T_LoopFlower", dx = -2, dz = -3.6, scale = 0.8, palette = PINK_FLOWER },
		},
	},
	{
		name = "LawnSouthWest",
		x = -34,
		z = 82,
		pieces = {
			{ template = "T_PompomTree", dx = -2, dz = 1.5, scale = 0.8, palette = LILAC_TREE },
			{ template = "T_PuffBush", dx = 3, dz = 3.5, scale = 1.05, palette = BLOOMING_BUSH },
			{ template = "T_PompomTreeTall", dx = -8, dz = 5, scale = 0.6, palette = LILAC_TREE },
			{ template = "T_LoopFlower", dx = 1.8, dz = -3.4, scale = 1.2, palette = LILAC_FLOWER },
			{ template = "T_LoopFlower", dx = -0.8, dz = -4.8, scale = 0.95, palette = LILAC_FLOWER },
			{ template = "T_LoopFlower", dx = 4.4, dz = -1.8, scale = 0.8, palette = WHITE_FLOWER },
		},
	},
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
	facing = { yaw = FLOWERS.anchorYaw, spread = 40 },
}
local FLOWER_GRASS: Kit.Group = {
	name = "BedGrass",
	template = "T_GrassTuft",
	x = FLOWERS.x,
	z = FLOWERS.z,
	radius = 12,
	count = 6,
	scaleMin = 1.2,
	scaleMax = 1.8,
	palettes = GRASSES,
	clumps = 1,
	spotId = FLOWERS.id,
	keepOpen = { from = 110, to = 215 },
	maxDistance = 13,
}

type Around = { compass: number, distance: number, size: number }
local function around(compass: number, distance: number, size: number): Around
	return { compass = compass, distance = distance, size = size }
end

-- Three clumps, each large, medium, small, in the north, west and north-east of the ring.
local GIANT_FLOWERS: { { place: Around, palette: Palette } } = {
	{ place = around(-8, 11, 2.4), palette = LILAC_FLOWER },
	{ place = around(10, 12, 1.9), palette = LILAC_FLOWER },
	{ place = around(0, 8.8, 1.6), palette = WHITE_FLOWER },
	{ place = around(-66, 11.2, 2.2), palette = PINK_FLOWER },
	{ place = around(-86, 10.6, 1.7), palette = PINK_FLOWER },
	{ place = around(-50, 9, 1.6), palette = LILAC_FLOWER },
	{ place = around(52, 11.2, 2.1), palette = LILAC_FLOWER },
	{ place = around(70, 12, 1.7), palette = PINK_FLOWER },
	{ place = around(38, 9.4, 1.6), palette = WHITE_FLOWER },
}
local REEDS = {
	around(350, 17.4, 1.2),
	around(357, 18.2, 0.95),
	around(4, 17.2, 0.8),
	around(86, 17.4, 1.15),
	around(94, 18.2, 0.9),
	around(79, 18.3, 0.75),
	around(136, 17.3, 1.1),
	around(143, 18.2, 0.85),
	around(129, 18.3, 0.7),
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
	-- Two groups on the foam itself, where it is seen from the path and from the sign.
	around(236, 17.3, 0.6),
	around(244, 16.9, 0.45),
	around(229, 17, 0.35),
	around(62, 17.3, 0.7),
	around(54, 16.9, 0.4),
	around(69, 17, 0.35),
}
local LILY_PADS = {
	around(86, 11.8, 5),
	around(107, 13.2, 3.2),
	around(2, 12.4, 4.2),
	around(338, 13.2, 3),
	around(252, 12.6, 3.6),
}
local BUBBLE_VENTS = { around(44, 9.4, 1), around(160, 9.8, 1), around(292, 9, 1) }
local GLASS_BLUE = rgb(190, 240, 255)
local BUBBLES: { Kit.Bubble } = { -- never two at the same place, all within 10 studs of the middle
	{ x = 58, y = 24, z = -26, diameter = 5 },
	{ x = 68, y = 17, z = -18, diameter = 4 },
	{ x = 65, y = 20, z = -30, diameter = 3.4 },
	{ x = 55, y = 12, z = -17, diameter = 3 },
	{ x = 70, y = 8, z = -25, diameter = 2.6 },
	{ x = 61, y = 14, z = -13, diameter = 2.2 },
	{ x = 54, y = 5, z = -27, diameter = 1.8 },
}
local BUBBLES_LOW, BUBBLES_HIGH = 3, 28

local EDGE_TREES: Kit.EdgeGroups = {
	template = "T_PompomTree",
	alternate = "T_PompomTreeTall",
	count = 9,
	lowTop = 14,
	low = { 1.6, 1.15, 0.8 },
	high = { 1, 0.85, 0.7 },
	from = 4,
	to = 16,
	palettes = TREES,
}
type EdgeDecor = { kind: string, spacing: number, layers: { Kit.EdgeLayer } }
local EDGES: { EdgeDecor } = {
	{
		kind = "PompomHill",
		spacing = 32,
		layers = {
			{ template = "T_PuffBush", perCluster = 1, scaleMin = 1.2, scaleMax = 1.7, from = -6, to = 6, palettes = BUSHES },
			{ template = "T_PuffBushPlain", perCluster = 1, scaleMin = 0.8, scaleMax = 1.1, from = -6, to = 6, palettes = BUSHES },
			{ template = "T_GrassTuft", perCluster = 2, scaleMin = 1.2, scaleMax = 1.8, from = -8, to = 4, palettes = GRASSES },
		},
	},
	{
		kind = "CloudEdge", -- low, the view over the clouds stays free
		spacing = 14,
		layers = {
			{ template = "T_RoundRock", perCluster = 1, scaleMin = 0.6, scaleMax = 0.9, from = 0, to = 3, palettes = ROCKS },
			{ template = "T_LoopFlower", perCluster = 2, scaleMin = 0.8, scaleMax = 1.1, from = -4, to = 1, palettes = FLOWERS_MIXED },
			{ template = "T_GrassTuft", perCluster = 2, scaleMin = 1.2, scaleMax = 1.8, from = -5, to = 2, palettes = GRASSES },
		},
	},
	{
		kind = "RoundRocks",
		spacing = 17,
		layers = {
			{ template = "T_RoundRock", perCluster = 1, scaleMin = 1.6, scaleMax = 2.4, from = 1, to = 9, palettes = ROCKS },
			{ template = "T_RoundRock", perCluster = 2, scaleMin = 0.6, scaleMax = 1, from = -3, to = 4, palettes = ROCKS },
			{ template = "T_GrassTuft", perCluster = 2, scaleMin = 1.2, scaleMax = 1.8, from = -6, to = 4, palettes = GRASSES },
		},
	},
}

-- Only where the border hills leave them room; behind the south and north-east rim nobody would see one.
local HILLS: { Kit.Silhouette } = {
	{ x = -330, y = -55, z = -330, diameter = 260 },
	{ x = -90, y = -66, z = -430, diameter = 290 },
	{ x = -430, y = -50, z = 40, diameter = 250 },
}
local HILL_COLOR = rgb(176, 190, 214)

local CLOUD_COLORS = { rgb(255, 244, 240), rgb(255, 226, 226) }
local CLOUDS: { Kit.Cloud } = {
	{ x = 206, y = -20, z = -122 },
	{ x = 328, y = -20, z = -82 },
	{ x = 238, y = -20, z = 18 },
	{ x = 345, y = -20, z = 96 },
	{ x = 212, y = -20, z = 148 },
}

-- The haze may swallow the planet. Then lower this: distance and diameter shrink together.
local SKY_SCALE = 1
local PLANET_CENTER = Vector3.new(433, 270, -606)
local PLANET_DIAMETER = 130
local PLANET_TILT = -22 -- +22 would show the ring edge-on from the meadow
local PLANET_LOOK: Kit.PlanetLook = { ball = rgb(196, 170, 255), band = rgb(226, 208, 255), ring = rgb(255, 236, 206) }

local AMBIENT_ZONES: { Kit.AmbientZone } = {
	{ id = "meadow_wind", x = 0, y = 10, z = 0, radius = 160 },
	{ id = "pond_bubbles", x = 62, y = 0, z = -22, radius = 40 },
	{ id = "flowers_hum", x = -13, y = 2, z = 36, radius = 25 },
	{ id = "tree_snore", x = 16, y = 22, z = -58, radius = 45 },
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
			{ x = 25.9, z = 48.2, radius = 4 }, -- Pip
			{ x = BOOK.x, z = BOOK.z, radius = 9 },
			{ x = FLOWERS.sign.x, z = FLOWERS.sign.z, radius = 5 },
			{ x = POND.sign.x, z = POND.sign.z, radius = 5 },
			{ x = TREE.x, z = TREE.z, radius = 28 },
			{ x = HIDEOUT.x, z = HIDEOUT.z, radius = 8 },
		},
		placed = {},
		-- A pink crown behind the coral rocket would swallow it.
		view = {
			eye = v2(SPAWN.x, SPAWN.z),
			target = v2(PAD.x, PAD.z),
			degrees = 15,
			palettes = { LILAC_TREE },
		},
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
	spawnPart.CFrame = at * CFrame.new(0, -0.15, 0)
	spawnPart.Anchored = true
	spawnPart.CanTouch = false
	spawnPart.Transparency = 1 -- the round plate below is what players see
	spawnPart.CastShadow = false
	spawnPart.Neutral = true
	spawnPart.Duration = 0
	spawnPart.Enabled = true
	spawnPart.Parent = context.container
	Kit.part(floors, "SpawnRim", "Upright", Vector3.new(11.5, 1.1, 11.5), at * CFrame.new(0, -0.3, 0), PINK)
	Kit.part(floors, "SpawnPlate", "Upright", Vector3.new(10, 1.2, 10), at * CFrame.new(0, -0.25, 0), CREAM)
end

local function buildPadAndRocket(context: Context, rocketLevel: number)
	local at: CFrame = Kit.stand(context, "LandingPad", PAD.x, PAD.y, PAD.z, PAD.yaw)
	Kit.landingPad(context, context.container, at, PAD.rampYaw, PLANET)
	local rocketAt = Kit.at(at.Position + Vector3.new(0, Kit.PAD_TOP + 0.1, 0), PAD.rocketYaw)
	Kit.rocket(context.container, rocketAt, rocketLevel)
end

-- The sleeping tree is drawn in small numbers and built 1.3 times as large.
local TREE_SCALE = 1.3
local TREE_BARK = rgb(150, 106, 118)
local TRUNK = Vector3.new(13, 64, 13) -- an egg, its lower half is in the hill
-- In studs. Eggs that run out of the trunk, `turn` counted from the front, `dip` degrees down towards the end.
type Root = { turn: number, width: number, height: number, length: number, dip: number }
local ROOTS: { Root } = {
	{ turn = 34, width = 6, height = 3.4, length = 11.5, dip = 20 },
	{ turn = 78, width = 7, height = 4, length = 13, dip = 22 },
	{ turn = 114, width = 5, height = 3, length = 10, dip = 18 },
	{ turn = 152, width = 6.5, height = 3.8, length = 12.5, dip = 21 },
	{ turn = 205, width = 5.5, height = 3.2, length = 11, dip = 19 },
	{ turn = 247, width = 6.2, height = 3.6, length = 11, dip = 21 },
	{ turn = 318, width = 5, height = 3.2, length = 12, dip = 19 },
}
local ROOT_START = 9 -- distance of their middle from the axis
local FLARE = { Vector3.new(18.2, 27, 18.2), Vector3.new(19.6, 15, 19.6), Vector3.new(21.6, 8, 21.6) } -- the trunk widens towards the ground
local SKIRT = rgb(244, 128, 160)
local CROWN = {
	{ name = "CrownMain", center = Vector3.new(0, 33, 0), diameter = 26, color = rgb(255, 150, 176) },
	{ name = "CrownSkirtLeft", center = Vector3.new(-13.5, 27, 0), diameter = 17, color = SKIRT },
	{ name = "CrownSkirtRight", center = Vector3.new(13.5, 27.5, 1), diameter = 18, color = SKIRT },
	{ name = "CrownSkirtFrontLeft", center = Vector3.new(-7, 24.5, -9.5), diameter = 13, color = SKIRT },
	{ name = "CrownSkirtFrontRight", center = Vector3.new(6.5, 25.5, -10), diameter = 14, color = SKIRT },
	{ name = "CrownSkirtBack", center = Vector3.new(1, 26, 11.5), diameter = 16, color = SKIRT },
	{ name = "CrownTopLeft", center = Vector3.new(-7, 41, -2), diameter = 14, color = rgb(255, 190, 204) },
	{ name = "CrownTopRight", center = Vector3.new(6.5, 42.5, -1), diameter = 11, color = rgb(255, 208, 216) },
}
local LANTERNS = { -- x, z, length of the string
	Vector3.new(-17, -2, 4.6),
	Vector3.new(-12, 3.5, 6.4),
	Vector3.new(-9.5, -12, 3.4),
	Vector3.new(18, 0, 5),
	Vector3.new(6, -14, 4),
	Vector3.new(4, 16, 4.6),
}
local FACE: { center: Vector3, radii: Vector3, color: Color3 } = { center = Vector3.new(0, 11.5, -3.9), radii = Vector3.new(4.8, 5.25, 3.35), color = rgb(255, 226, 214) }
local EYE = { x = 2.4, y = 12, side = 1.05, lift = 0.32, tilt = 35 }
local SWING = { x = 13, z = -2, height = 2.2, ropeGap = 2.6 } -- place in small numbers, sizes in studs

-- Height of the lowest leaf above local (x, z) in small numbers, nil outside the crown.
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
	Kit.part(model, "Face", "Egg", FACE.radii * 2 * TREE_SCALE, at * CFrame.new(FACE.center * TREE_SCALE), FACE.color)
	-- Half sunk into the patch, front along its surface normal. `roll` lifts the +X end.
	local function onFace(name: string, x: number, y: number, roll: number, size: Vector3, color: Color3)
		local dx, dy = x / FACE.radii.X, (y - FACE.center.Y) / FACE.radii.Y
		local place = Vector3.new(x, y, FACE.center.Z - FACE.radii.Z * math.sqrt(1 - dx * dx - dy * dy))
		local squares: Vector3 = FACE.radii * FACE.radii
		local normal: Vector3 = (place - FACE.center) / squares
		local frame = CFrame.lookAt(place * TREE_SCALE, place * TREE_SCALE + normal.Unit)
		Kit.part(model, name, "Egg", size * TREE_SCALE, at * frame * CFrame.Angles(0, 0, math.rad(roll)), color)
	end
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		-- Each closed eye is a small "U": the outer pieces rise towards their ends.
		onFace("Eye" .. suffix, EYE.x * side, EYE.y, 0, Vector3.new(1.7, 0.6, 0.5), INK)
		for _, wing in { -1, 1 } do
			local name = `Eye{suffix}{if wing == side then "Outer" else "Inner"}`
			local size = Vector3.new(1.1, 0.55, 0.5)
			onFace(name, EYE.x * side + EYE.side * wing, EYE.y + EYE.lift, EYE.tilt * wing, size, INK)
		end
		onFace("Blush" .. suffix, 3.6 * side, 10.2, 0, Vector3.new(1.8, 1.1, 0.4), rgb(255, 150, 170))
	end
	onFace("Mouth", 0, 10, 0, Vector3.new(1, 1, 0.5), rgb(120, 74, 96))
end

local function buildLanterns(context: Context, model: Model, at: CFrame)
	for index, spot in LANTERNS do
		local bottom = crownBottom(spot.X, spot.Y)
		if bottom == nil then
			Kit.warn(context, `lantern {index} hangs outside the crown`)
			continue
		end
		-- The string starts inside the leaves, so breathing never opens a gap.
		local length = spot.Z + 0.8
		local middle = Vector3.new(spot.X, bottom + 0.8 - length / 2, spot.Y) * TREE_SCALE
		local cord = Vector3.new(0.45, length, 0.45) * TREE_SCALE
		Kit.part(model, `LanternString_0{index}`, "Upright", cord, at * CFrame.new(middle), CREAM)
		local lamp = at * CFrame.new(Vector3.new(spot.X, bottom - spot.Z - 1.2, spot.Y) * TREE_SCALE)
		local look: Kit.Look = { material = Enum.Material.Glass, transparency = 0.4 }
		local part = Kit.part(model, `Lantern_0{index}`, "Ball", Vector3.one * 3 * TREE_SCALE, lamp, GLASS_BLUE, look)
		Kit.glowsAtNight(part, rgb(90, 170, 200))
	end
end

local function buildSwing(context: Context, model: Model, at: CFrame)
	-- The hill falls away under the swing, so its height is measured from the ground there.
	local x, z = SWING.x * TREE_SCALE, SWING.z * TREE_SCALE
	local below = at * Vector3.new(x, 0, z)
	local ground: Vector3 = Kit.ground(context, below.X - ORIGIN.X, below.Z - ORIGIN.Z)
	local boardY = ground.Y - at.Position.Y + SWING.height
	local ropeTop = ((crownBottom(SWING.x, SWING.z) or 20) + 1.5) * TREE_SCALE
	Kit.seat(model, "Swing", Vector3.new(6, 0.7, 2.4), at * CFrame.new(x, boardY, z), CREAM)
	for _, side in { -1, 1 } do
		local rope = at * CFrame.new(x + SWING.ropeGap * side, (boardY + ropeTop) / 2, z)
		local name = "SwingRope" .. (if side < 0 then "Left" else "Right")
		Kit.part(model, name, "Upright", Vector3.new(0.5, ropeTop - boardY, 0.5), rope, CREAM)
	end
end

local function buildTree(context: Context)
	local at: CFrame = Kit.stand(context, "Landmark", TREE.x, TREE.y, TREE.z, TREE.yaw)
	local model: Model = Kit.model(context.container, "Landmark")
	model:SetAttribute("BreathHeight", 39)
	model:SetAttribute("BreathAmount", 0.02)
	model:SetAttribute("BreathSeconds", 5)

	local trunk = Kit.part(model, "Trunk", "Egg", TRUNK * TREE_SCALE, at, TREE_BARK)
	local solidSize = Vector3.new(11, 20, 11) * TREE_SCALE
	local solidAt = at * CFrame.new(0, solidSize.Y / 2, 0)
	Kit.part(model, "TrunkSolid", "Upright", solidSize, solidAt, TREE_BARK, { transparency = 1, collide = true })
	for index, size in FLARE do
		Kit.part(model, `TrunkFlare_0{index}`, "Egg", size, at * CFrame.new(0, -1.2, 0), TREE_BARK)
	end
	for index, root in ROOTS do
		local size = Vector3.new(root.width, root.height, root.length)
		local place = at
			* CFrame.Angles(0, math.rad(root.turn), 0)
			* CFrame.new(0, 0, -ROOT_START)
			* CFrame.Angles(math.rad(-root.dip), 0, 0)
		Kit.part(model, `Root_0{index}`, "Egg", size, place, TREE_BARK)
		local hidden: Kit.Look = { transparency = 1, collide = true }
		Kit.part(model, `RootSolid_0{index}`, "Block", size * Vector3.new(0.7, 0.7, 0.8), place, TREE_BARK, hidden)
	end
	buildFace(model, at)
	for _, ball in CROWN do
		local size = Vector3.one * ball.diameter * TREE_SCALE
		local part = Kit.part(model, ball.name, "Ball", size, at * CFrame.new(ball.center * TREE_SCALE), ball.color)
		CollectionService:AddTag(part, "SP_LandmarkMove")
	end
	buildLanterns(context, model, at)
	buildSwing(context, model, at)

	local lamp = Kit.carrier(model, "CrownLight", at * CFrame.new(Vector3.new(0, 18, -12) * TREE_SCALE))
	Kit.light(lamp, "Light", 36, 0.7, PINK)
	Kit.setPivot(model, trunk, at)
end

local function buildWater(context: Context, geometry: Folder)
	Kit.pond(context, geometry, {
		x = POND.x,
		z = POND.z,
		top = WATER_TOP,
		diameter = 34,
		foamOuter = 34.5,
		foamInner = 32,
		deep = 18,
		color = WATER,
		deepColor = rgb(70, 190, 220),
		foamColor = rgb(236, 250, 246),
	})
end

-- Habitats ---------------------------------------------------------------------

local function decorateFlowers(context: Context, habitat: Folder, rules: Rules, rng: Random)
	local ground: Vector3 = Kit.ground(context, FLOWERS.x, FLOWERS.z)
	Kit.part(habitat, "Mound", "Egg", Vector3.new(7, 1.2, 7), CFrame.new(ground), EARTH)
	Kit.part(habitat, "Burrow", "Upright", Vector3.new(3, 0.1, 3), CFrame.new(ground + Vector3.new(0, 0.6, 0)), rgb(58, 44, 66))

	for index, giant in GIANT_FLOWERS do
		local item = giant.place
		local x, z = atCompass(FLOWERS, item)
		local yaw = math.rad(FLOWERS.anchorYaw + rng:NextNumber(-22, 22))
		local frame = Kit.propFrame(context, "T_GiantFlower", x, z, item.size, yaw, rng)
		local palette = Kit.shade(giant.palette, rng)
		local flower = Kit.prop(context, habitat, "T_GiantFlower", `GiantFlower_0{index}`, frame, item.size, palette)
		flower:SetAttribute("Turn", true)
		Kit.propContact(context, "T_GiantFlower", x, z, item.size)
		Kit.occupy(rules, x, z, Kit.footprint("T_GiantFlower", item.size) * 0.5)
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
	for index, item in REEDS do
		local x, z = atCompass(POND, item)
		local frame = Kit.propFrame(context, "T_Reed", x, z, item.size, rng:NextNumber(0, 6), rng)
		Kit.prop(context, habitat, "T_Reed", string.format("Reed_%02d", index), frame, item.size, Kit.shade(REED, rng))
	end
	for index, item in SHORE_STONES do
		local x, z = atCompass(POND, item)
		local frame = Kit.propFrame(context, "T_RoundRock", x, z, item.size, 0, rng)
		Kit.prop(context, habitat, "T_RoundRock", string.format("ShoreStone_%02d", index), frame, item.size, Kit.shade(ROCKS[index % 2 + 1], rng))
	end
	for index, item in LILY_PADS do
		local x, z = atCompass(POND, item)
		local frame = CFrame.new(ORIGIN.X + x, ORIGIN.Y + WATER_TOP + 0.12, ORIGIN.Z + z)
		local pad = Kit.part(habitat, `LilyPad_0{index}`, "Upright", Vector3.new(item.size, 0.3, item.size), frame, rgb(120, 220, 160))
		pad.CastShadow = false
		pad:SetAttribute("Sway", "float")
		CollectionService:AddTag(pad, "SP_Sway")
	end
	for index, item in BUBBLE_VENTS do
		local x, z = atCompass(POND, item)
		local bottom: Vector3 = Kit.ground(context, x, z)
		local center = CFrame.new(bottom + Vector3.new(0, 0.9 * item.size, 0))
		local size = Vector3.new(3.6, 2.4, 3.6) * item.size
		local vent = Kit.carved(habitat, `BubbleVent_0{index}`, "Vent", size / 2, center, LILAC)
		CollectionService:AddTag(vent, "SP_BubbleVent")
		-- The hole is 0.45 times as wide as the vent, its rim lies at 0.89 of the height.
		local mouth = center * CFrame.new(0, size.Y / 2 * 0.89 - 0.4, 0)
		Kit.part(habitat, `VentMouth_0{index}`, "Upright", Vector3.new(0.46 * size.X, 0.3, 0.46 * size.Z), mouth, rgb(74, 50, 130))
	end
	Kit.bubbles(context, habitat, BUBBLES, BUBBLES_LOW, BUBBLES_HIGH, GLASS_BLUE)
end

local function buildHideout(context: Context, geometry: Folder, rng: Random)
	local at: CFrame = Kit.stand(context, "Hideout", HIDEOUT.x, HIDEOUT.y, HIDEOUT.z, HIDEOUT.yaw)
	local model = Kit.hideout(geometry, at, {
		log = BARK,
		lantern = LAMP,
		lanternNight = LAMP_NIGHT,
		cushions = { rgb(255, 150, 176), LILAC },
		petals = LILAC_FLOWER.petal,
		center = CREAM,
		stem = SHADOW_GRASS,
	})
	for index, bush in { Vector3.new(-3.2, 1.25, 4.6), Vector3.new(1.4, 1.05, 5.4), Vector3.new(4.9, 0.85, 4.2) } do
		local place = at * Vector3.new(bush.X, 0, bush.Z)
		local frame = Kit.propFrame(context, "T_PuffBush", place.X - ORIGIN.X, place.Z - ORIGIN.Z, bush.Y, index * 2, rng)
		Kit.prop(context, model, "T_PuffBush", `Bush_0{index}`, frame, bush.Y, Kit.shade(BUSHES[index % 2 + 1], rng))
	end
end

local function buildLawns(context: Context, parent: Folder, rules: Rules, rng: Random)
	for _, lawn in LAWNS do
		for index, item in lawn.pieces do
			local x, z = lawn.x + item.dx, lawn.z + item.dz
			local footprint = Kit.footprint(item.template, item.scale)
			if not Kit.isFree(rules, x, z, math.min(footprint, 2.5)) then
				Kit.warn(context, `{lawn.name}: piece {index} stands in the way`)
			end
			local frame = Kit.propFrame(context, item.template, x, z, item.scale, rng:NextNumber(0, 6), rng)
			local palette = Kit.shade(item.palette, rng)
			Kit.prop(context, parent, item.template, `{lawn.name}_0{index}`, frame, item.scale, palette)
			Kit.propContact(context, item.template, x, z, item.scale)
			Kit.occupy(rules, x, z, footprint)
		end
	end
end

-- Discs under the fixed things: 1.15 times as wide as what stands on the ground.
local function groundContacts(context: Context)
	for _, item in { { KIOSK.x, KIOSK.z, 16.1 }, { BOOK.x, BOOK.z, 6.9 } } do
		Kit.contact(context, item[1], item[2], item[3])
	end
	for _, spot in { FLOWERS, POND } do
		Kit.contact(context, spot.sign.x, spot.sign.z, 3.4)
	end
end

local function buildBackdrop(context: Context, full: boolean)
	local model: Model = Kit.backdropModel(context)
	Kit.groundDisc(context, model, DISC_Y, Kit.mix(rgb(255, 214, 222), HAZE, 0.3))
	if full then
		Kit.silhouettes(context, model, HILLS, HILL_COLOR)
		Kit.rimClouds(context, model, DISC_Y, { Kit.mix(CLOUD_COLORS[1], HAZE, 0.4), Kit.mix(CLOUD_COLORS[2], HAZE, 0.4) })
		Kit.clouds(context, model, CLOUDS, CLOUD_COLORS)
		Kit.ringPlanet(context, model, PLANET_CENTER * SKY_SCALE, PLANET_DIAMETER * SKY_SCALE, PLANET_TILT, PLANET_LOOK)
	end
end

local Site = {}

function Site.build(options: Options): Kit.Stats
	local full = options.stage == "full"
	local context: Context = Kit.begin(SITE_ID, ORIGIN)
	local rules = newRules()
	-- Every step has its own random numbers, so that a change in one never moves the pieces of another.
	local function random(step: number): Random
		return Random.new(SEED + step)
	end

	Kit.terrain(context, TERRAIN)
	buildBackdrop(context, full)

	local geometry: Folder = Kit.folder(context.container, "Geometry")
	local border: Folder = Kit.folder(geometry, "Border")
	Kit.borderWalls(context, border, BORDER)
	buildSpawn(context, Kit.folder(geometry, "Floors"))
	local pathFolder: Folder = Kit.folder(geometry, "Paths")
	Kit.paths(context, pathFolder, PATHS, TERRAIN.slots.path, PATH_EDGE, random(0))
	buildPadAndRocket(context, options.rocketLevel or 0)
	Kit.kiosk(context, context.container, Kit.stand(context, "Kiosk", KIOSK.x, KIOSK.y, KIOSK.z, KIOSK.yaw))
	Kit.indexBoard(context.container, Kit.stand(context, "IndexBoard", BOOK.x, BOOK.y, BOOK.z, BOOK.yaw))
	buildWater(context, geometry)
	task.wait()
	buildTree(context)

	local spots: Folder = Kit.folder(context.container, "Spots")
	local _, flowerHabitat = Kit.spot(context, spots, FLOWERS)
	local _, pondHabitat = Kit.spot(context, spots, POND)
	Kit.ambientZones(context, AMBIENT_ZONES)
	task.wait()

	if full then
		groundContacts(context)
		decorateFlowers(context, flowerHabitat, rules, random(1))
		decoratePond(context, pondHabitat, random(2))
		buildHideout(context, geometry, random(3))
		Kit.pathLamps(context, pathFolder, LAMPS, PATH_LAMP, rules, random(4))
		local props = Kit.folder(geometry, "Props")
		buildLawns(context, props, rules, random(5))
		for index, group in GROUPS do
			Kit.scatter(context, props, group, rules, random(10 + index))
		end
		Kit.edgeGroups(context, border, BORDER, "PompomHill", EDGE_TREES, rules, random(6))
		for index, edge in EDGES do
			Kit.edge(context, border, BORDER, edge.kind, edge.spacing, edge.layers, rules, random(40 + index))
		end
	end
	return Kit.stats(context)
end

return Site
