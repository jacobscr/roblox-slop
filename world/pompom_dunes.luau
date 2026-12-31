--!strict
-- Pink Dunes, the second site on Pompom. Numbers come from docs/welt/pompom_dunes.md; the pieces are in Kit.
-- Edit mode only: require(folder.pompom_dunes).build({ stage = "blockout" }) or { stage = "full" }.
-- Rebuilds Workspace.World.pompom_dunes and its terrain box (x, z -160..160 around ORIGIN) from scratch.
-- Same seed, same result. Compass angles below: 0 = north (-Z), 90 = east (+X).
--
-- For the client, besides what Kit lists:
--   Landmark/SoapFilm     invisible glass disc in the hole; bubble rain fades it to the attribute EventTransparency.
--   Landmark/WindCore, Spots/dunes_rocks/Habitat/DustDevil_*   carry a ParticleEmitter that runs by itself.
--   Eyes and cracks at the Wind Rocks have the colour of the rock by day and only show through SP_Glow.

local CollectionService = game:GetService("CollectionService")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context
type Palette = Kit.Palette
type Rules = Kit.Rules

export type Options = {
	stage: "blockout" | "full",
	rocketLevel: number?, -- 0..3, default 1: nobody gets here with less
}

local rgb = Color3.fromRGB
local v2 = Vector2.new

local SITE_ID = "pompom_dunes"
local ORIGIN = Vector3.new(3000, 0, 0) -- the same as in Config/Sites
local SEED = 22
local DISC_Y = -26

local SAND = rgb(247, 178, 198)
local SHADOW_SAND = rgb(224, 134, 164)
local PATH_SAND = rgb(255, 228, 214)
local PATH_EDGE = rgb(232, 158, 172)
local ROCK_LIGHT = rgb(255, 206, 196)
local ROCK_DARK = rgb(206, 112, 142)
local HOLE = rgb(92, 48, 84)
local GREEN = rgb(92, 206, 160)
local DEEP_GREEN = rgb(58, 168, 136)
local WATER = rgb(96, 214, 224)
local CREAM = rgb(255, 240, 222)
local BARK = rgb(186, 116, 126)
local STRAW = rgb(236, 208, 160)
local LILAC = rgb(190, 150, 255)
local WHITE = rgb(255, 255, 255)
local HAZE = rgb(255, 206, 190)
local PLANET = rgb(255, 150, 170)
local LAMP = rgb(130, 236, 220)
local LAMP_NIGHT = rgb(70, 190, 176)
local CONTACT = rgb(222, 146, 172)

local BORDER: { Kit.BorderPoint } = {
	{ x = -64, z = -70, kind = "DuneHill", top = 18 },
	{ x = -20, z = -96, kind = "SandEdge", top = -24 },
	{ x = 34, z = -104, kind = "SandEdge", top = -24 },
	{ x = 80, z = -88, kind = "LayerRock", top = 16 },
	{ x = 106, z = -40, kind = "LayerRock", top = 16 },
	{ x = 110, z = 24, kind = "LayerRock", top = 16 },
	{ x = 92, z = 62, kind = "DuneHill", top = 18 },
	{ x = 40, z = 84, kind = "DuneHill", top = 18 },
	{ x = -10, z = 106, kind = "DuneHill", top = 18 },
	{ x = -58, z = 104, kind = "DuneHill", top = 18 },
	{ x = -98, z = 84, kind = "DuneHill", top = 18 },
	{ x = -110, z = 40, kind = "DuneHill", top = 18 },
	{ x = -96, z = -20, kind = "DuneHill", top = 18 },
}

local PATHS: { Kit.Path } = {
	{ name = "Main", width = 10, points = { v2(-62, 74), v2(-44, 48), v2(-24, 24) } },
	{ name = "Rocks", width = 10, points = { v2(-42, 46), v2(-10, 42), v2(28, 25.8), v2(57, 19.7), v2(60, 19.1) } },
	-- Leaves the path to the rocks and stays clear of the ring around the oasis.
	{ name = "Ring", width = 8, points = { v2(16.5, 30.7), v2(24, 18), v2(28, -14), v2(28.2, -32), v2(30.2, -52.6) } },
	{ name = "PadArm", width = 8, points = { v2(-64, 70), v2(-76, 58) } },
	{ name = "KioskArm", width = 8, points = { v2(-50, 57), v2(-36, 58.9) } },
	{ name = "BookArm", width = 5, stones = true, points = { v2(-44, 66), v2(-32, 69.5), v2(-20.5, 71.2) } },
	{ name = "NookArm", width = 5, stones = true, points = { v2(-31, 28), v2(-36, 16), v2(-46, -6), v2(-55.5, -23.5) } },
}
local LAMPS = {
	v2(-60.5, 60.2),
	v2(-39.5, 30.5),
	v2(-18, 50.6),
	v2(8, 42.4),
	v2(36, 31.8),
	v2(33.8, 6),
	v2(21, -20),
	v2(36, -36),
	v2(-46.5, 10),
	v2(-54.5, -10),
}

local TERRAIN: Kit.TerrainSpec = {
	base = 0,
	discY = DISC_Y,
	seed = SEED,
	shapes = {
		-- Higher than in the blueprint (5): the dune runs through the hole of the ring, so the lowest stones stand
		-- in real sand and nobody needs a wedge to walk through.
		{ kind = "mound", x = 40, z = -66, rx = 44, rz = 44, height = 10.9 },
		{ kind = "mound", x = -66, z = -28, rx = 46, rz = 18, height = 6 },
		{ kind = "mound", x = -6, z = -56, rx = 40, rz = 15, height = 4 },
		{ kind = "mound", x = 36, z = 66, rx = 36, rz = 13, height = 5 },
		{ kind = "plateau", x = -60, z = -30, rx = 7, rz = 7, top = 5.4, edge = 9 }, -- hideout
		{ kind = "plateau", x = -6, z = 8, rx = 26, rz = 26, top = -3, edge = 16 },
		{ kind = "plateau", x = -6, z = 8, rx = 11, rz = 11, top = -5, edge = 4 },
		{ kind = "plateau", x = 76, z = 18, rx = 27, rz = 27, top = 8, edge = 8 },
		-- Even slopes under the paths, so that their flat plates fit. The order matters where two of them meet.
		{ kind = "ramp", x1 = -37.5, z1 = 40.2, y1 = 0, x2 = -25.5, z2 = 25.8, y2 = -3, width = 16 },
		{ kind = "ramp", x1 = -38, z1 = 45.5, y1 = 0, x2 = -10, z2 = 42, y2 = -2, width = 16 },
		{ kind = "ramp", x1 = -10, z1 = 42, y1 = -2, x2 = 2, z2 = 36.9, y2 = -2.9, width = 16 },
		{ kind = "ramp", x1 = 2, z1 = 36.9, y1 = -2.9, x2 = 15, z2 = 31.3, y2 = -2.9, width = 14 },
		{ kind = "ramp", x1 = 15, z1 = 31.3, y1 = -2.9, x2 = 28, z2 = 25.8, y2 = -1.9, width = 14 },
		{ kind = "ramp", x1 = 28, z1 = 25.8, y1 = -1.9, x2 = 57, z2 = 19.7, y2 = 8, width = 14 }, -- 18.5 degrees
		{ kind = "ramp", x1 = 16, z1 = 30.9, y1 = -2.7, x2 = 24, z2 = 18, y2 = -2.7, width = 11 },
		{ kind = "ramp", x1 = 24, z1 = 18, y1 = -2.7, x2 = 28, z2 = -16, y2 = 0, width = 11 },
		{ kind = "ramp", x1 = 28.2, z1 = -27, y1 = 0, x2 = 30.2, z2 = -52.6, y2 = 7.6, width = 13 },
	},
	border = BORDER,
	slots = { -- the meadow has 23..25
		ground = { slot = 26, material = Enum.Material.Sand, variant = "SP_DunesSand", studsPerTile = 18, color = SAND },
		path = { slot = 27, material = Enum.Material.Salt, variant = "SP_DunesPath", studsPerTile = 20, color = PATH_SAND },
		slope = { slot = 28, material = Enum.Material.Sandstone, variant = "SP_DunesCliff", studsPerTile = 34, color = SHADOW_SAND },
	},
}

local OASIS: Kit.SpotSpec = {
	id = "dunes_oasis",
	name = "Oasis",
	x = -6,
	y = -5,
	z = 8,
	radius = 24,
	anchorY = -3.4,
	anchorYaw = 140,
	sign = { x = -11.8, y = -2, z = 34.4, yaw = 128 },
	accent = GREEN,
}
local ROCKS: Kit.SpotSpec = {
	id = "dunes_rocks",
	name = "Wind Rocks",
	x = 76,
	y = 8,
	z = 18,
	radius = 16,
	anchorY = 8.4,
	anchorYaw = 112,
	sign = { x = 62.2, y = 8, z = 33, yaw = 82 },
	accent = ROCK_DARK,
}

local SPAWN = { x = -62, y = 0, z = 74, yaw = -36 }
local PAD = { x = -88, y = 0, z = 46, yaw = 0, rampYaw = -135, rocketYaw = -135 }
-- One stud north of the blueprint: behind it the light of the Wind Rocks stays visible from the spawn.
local KIOSK = { x = -28, y = 0, z = 57, yaw = 106 }
local BOOK = { x = -14, y = 0, z = 71, yaw = 85 }
local RING = { x = 40, y = 5, z = -66, yaw = 144, sand = 10.9 } -- pivot height, and the dune inside the hole
local HIDEOUT = { x = -60, y = 5.4, z = -30, yaw = -121 }
local WATER_TOP = -3.6

local ROCK: Palette = { rock = ROCK_DARK, rock2 = ROCK_LIGHT }
local PALE_ROCK: Palette = { rock = ROCK_LIGHT, rock2 = ROCK_DARK }
local LAYERS = { ROCK, PALE_ROCK }
local CACTUS: Palette = { body = GREEN, bloom = CREAM }
local CACTI = { CACTUS }
local GRASS: { Palette } = { { blade = STRAW }, { blade = rgb(244, 220, 180) } }
local MIXED: { Palette } = { -- for the edge groups, which hold rocks and cacti
	{ rock = ROCK_DARK, rock2 = ROCK_LIGHT, body = GREEN, bloom = CREAM },
	{ rock = ROCK_LIGHT, rock2 = ROCK_DARK, body = GREEN, bloom = CREAM },
}
local PALM: Palette = { trunk = BARK, crown = CREAM, leaf = GREEN }
local BUSH: Palette = { leaf = DEEP_GREEN, tip = GREEN }
local BLOOMING_BUSH: Palette = { leaf = DEEP_GREEN, tip = CREAM }
local REED: Palette = { stem = DEEP_GREEN, head = BARK }
local PEBBLES: { Palette } = { { rock = ROCK_LIGHT }, { rock = rgb(232, 158, 172) } }
local PATH_LAMP: Palette = { post = rgb(150, 92, 142), lamp = LAMP, lampNight = LAMP_NIGHT }

local GROUPS: { Kit.Group } = {
	{ name = "RocksNorth", template = "T_PancakeRock", x = -6, z = -78, radius = 8, count = 3, scaleMin = 0.5, scaleMax = 1.1, scales = { 1.1, 0.8, 0.5 }, palettes = LAYERS },
	{ name = "RocksSouth", template = "T_PancakeRock", x = 62, z = 58, radius = 7, count = 3, scaleMin = 0.5, scaleMax = 1, scales = { 1, 0.7, 0.5 }, palettes = LAYERS },
	{ name = "RocksEast", template = "T_PancakeRock", x = 84, z = -36, radius = 9, count = 3, scaleMin = 0.6, scaleMax = 1.4, scales = { 1.4, 0.9, 0.6 }, palettes = LAYERS },
	{ name = "CactiNorthWest", template = "T_PuffCactus", x = -44, z = -62, radius = 7, count = 5, scaleMin = 0.7, scaleMax = 1.4, palettes = CACTI },
	{ name = "CactiSouth", template = "T_PuffCactus", x = 18, z = 82, radius = 6, count = 5, scaleMin = 0.7, scaleMax = 1.3, palettes = CACTI },
	{ name = "CactiPad", template = "T_PuffCactus", x = -62, z = 96, radius = 5, count = 3, scaleMin = 0.7, scaleMax = 1.2, palettes = CACTI },
	{ name = "GrassWest", template = "T_GrassTuft", x = -74, z = 8, radius = 12, count = 14, scaleMin = 1.2, scaleMax = 1.9, palettes = GRASS, clumps = 3 },
	{ name = "GrassMiddle", template = "T_GrassTuft", x = 52, z = -18, radius = 9, count = 10, scaleMin = 1.2, scaleMax = 1.8, palettes = GRASS, clumps = 2 },
}

-- Small islands on the open sand, each large, medium, small. dx, dz from the centre. The sand between the oasis
-- and the ring stays empty on purpose.
type IslandPiece = { template: string, dx: number, dz: number, scale: number, palette: Palette }
type Island = { name: string, x: number, z: number, shell: Vector2, pieces: { IslandPiece } }
local ISLANDS: { Island } = {
	{
		name = "IslandWest",
		x = -68,
		z = 28,
		shell = v2(-3.6, 3.4),
		pieces = {
			{ template = "T_PancakeRock", dx = -2.5, dz = -1, scale = 0.7, palette = ROCK },
			{ template = "T_PuffCactus", dx = 3.4, dz = 1.4, scale = 1.2, palette = CACTUS },
			{ template = "T_PuffCactus", dx = 0.8, dz = 4.6, scale = 0.7, palette = CACTUS },
			{ template = "T_GrassTuft", dx = 5.8, dz = -1.8, scale = 1.6, palette = GRASS[1] },
		},
	},
	{
		name = "IslandNorthWest", -- low, it lies beside the view to the ring
		x = -26,
		z = -38,
		shell = v2(3.8, 2.6),
		pieces = {
			{ template = "T_PancakeRock", dx = -2, dz = 0, scale = 0.45, palette = PALE_ROCK },
			{ template = "T_PuffCactus", dx = 2.4, dz = -1.6, scale = 0.9, palette = CACTUS },
			{ template = "T_GrassTuft", dx = 1, dz = 3, scale = 1.7, palette = GRASS[2] },
			{ template = "T_GrassTuft", dx = -4.6, dz = 2.4, scale = 1.3, palette = GRASS[1] },
		},
	},
	{
		name = "IslandNorthEast",
		x = 74,
		z = -64,
		shell = v2(-4.2, 2.6),
		pieces = {
			{ template = "T_PuffCactus", dx = -1.5, dz = 0, scale = 1.4, palette = CACTUS },
			{ template = "T_PancakeRock", dx = 5, dz = -1.5, scale = 0.6, palette = ROCK },
			{ template = "T_PuffCactus", dx = 1.8, dz = 3.6, scale = 0.8, palette = CACTUS },
			{ template = "T_GrassTuft", dx = -4.4, dz = -2.4, scale = 1.5, palette = GRASS[1] },
		},
	},
	{
		name = "IslandSouth",
		x = 10,
		z = 60,
		shell = v2(-4.4, -2.2),
		pieces = {
			{ template = "T_PancakeRock", dx = 1.5, dz = 1, scale = 0.75, palette = PALE_ROCK },
			{ template = "T_PuffCactus", dx = -4, dz = 1.8, scale = 1.1, palette = CACTUS },
			{ template = "T_GrassTuft", dx = -1.4, dz = -4.2, scale = 1.7, palette = GRASS[1] },
			{ template = "T_GrassTuft", dx = 1.6, dz = -5.2, scale = 1.3, palette = GRASS[2] },
		},
	},
	{
		name = "IslandSouthEast",
		x = 42,
		z = 48,
		shell = v2(3.6, -3),
		pieces = {
			{ template = "T_PuffCactus", dx = 0, dz = 0, scale = 1.3, palette = CACTUS },
			{ template = "T_PuffCactus", dx = -4, dz = 2.2, scale = 0.8, palette = CACTUS },
			{ template = "T_GrassTuft", dx = -1.8, dz = -3.6, scale = 1.6, palette = GRASS[2] },
		},
	},
	{
		name = "IslandSouthWest",
		x = -34,
		z = 90,
		shell = v2(4.4, -2.4),
		pieces = {
			{ template = "T_PancakeRock", dx = -2, dz = 1.5, scale = 0.8, palette = ROCK },
			{ template = "T_PuffCactus", dx = 4, dz = 1.4, scale = 1.2, palette = CACTUS },
			{ template = "T_GrassTuft", dx = 0.6, dz = -4.4, scale = 1.6, palette = GRASS[1] },
			{ template = "T_GrassTuft", dx = -4.8, dz = -4, scale = 1.3, palette = GRASS[2] },
		},
	},
}

type Around = { compass: number, distance: number, size: number }
local function around(compass: number, distance: number, size: number): Around
	return { compass = compass, distance = distance, size = size }
end

-- Oasis. Players arrive from compass 228; everything high stands in the north-west and in the east, so neither the
-- alien nor the hole of the Wind Ring is ever hidden.
local PALMS = {
	around(64, 20.6, 1.15),
	around(84, 19.4, 0.9),
	around(104, 21, 1.1),
	around(124, 19.6, 0.8),
	around(300, 20.5, 1.15),
	around(322, 20, 0.9),
	around(341, 21, 0.8),
}
local BUSHES = {
	around(48, 19.2, 0.95),
	around(74, 21, 0.7),
	around(91, 20.2, 0.7),
	around(112, 20.4, 0.9),
	around(131, 20.6, 0.65),
	around(289, 20.2, 0.7),
	around(311, 20.3, 0.9),
	around(332, 19.4, 0.75),
}
local MOSS = {
	around(42, 17, 1),
	around(64, 17.6, 0.9),
	around(86, 17.2, 1.05),
	around(107, 17.6, 0.9),
	around(127, 17, 0.8),
	around(295, 17.3, 0.9),
	around(316, 17.6, 1.05),
	around(338, 17.1, 0.85),
}
local REEDS = {
	around(318, 15.2, 1.3),
	around(326, 16, 1),
	around(311, 16.2, 0.85),
	around(333, 15.3, 0.75),
	around(88, 15.3, 1.25),
	around(96, 16, 1),
	around(80, 16.1, 0.9),
	around(103, 15.2, 0.75),
	around(146, 15.2, 1.1),
	around(154, 15.9, 0.85),
	around(139, 16, 0.75),
}
local SHORE_STONES = {
	around(20, 14.4, 0.6),
	around(28, 14, 0.4),
	around(13, 14, 0.3),
	around(120, 14.4, 0.6),
	around(128, 14, 0.4),
	around(180, 14.3, 0.5),
	around(188, 13.9, 0.35),
	around(262, 14.4, 0.6),
	around(271, 14, 0.42),
	around(254, 14, 0.32),
}
local FLOATING_LEAVES = { around(48, 9.4, 3), around(286, 9.8, 2.4) }
local LIGHT_FLECKS = { around(20, 7.4, 3), around(152, 8.6, 2.6), around(252, 8.8, 2.2) }
local SNOUT = around(96, 8.2, 1)
local WET_PRINTS = 6

-- Wind Rocks. `size` is the width. All stand in the back, the west is open towards the ramp.
type Pillar = { place: Around, height: number, pale: boolean }
local PILLARS: { Pillar } = {
	{ place = around(80, 21.8, 9), height = 17, pale = false }, -- the largest: cracks and the rocking stone
	{ place = around(40, 20.9, 7.5), height = 12, pale = true },
	{ place = around(8, 20.2, 6), height = 8, pale = false },
	{ place = around(116, 20.7, 7), height = 13.5, pale = true },
	{ place = around(150, 21.2, 8), height = 10, pale = false },
	{ place = around(184, 19.9, 5.5), height = 6.5, pale = true },
}
-- Width and height of each slab as a share of the pillar: worn thin in the middle, a broad head on top.
local SLABS = { v2(1, 0.24), v2(0.74, 0.2), v2(0.88, 0.18), v2(0.62, 0.2), v2(0.82, 0.18) }
local DENS: { { pillar: number, slab: number, turn: number } } = { -- turn in degrees away from the middle of the spot
	{ pillar = 1, slab = 3, turn = 14 },
	{ pillar = 2, slab = 3, turn = -8 },
	{ pillar = 5, slab = 3, turn = 10 },
}
-- Slab, turn, height within the slab (-0.5..0.5), length, tilt.
local CRACKS: { { slab: number, turn: number, up: number, length: number, tilt: number } } = {
	{ slab = 1, turn = -14, up = 0.22, length = 1.9, tilt = 24 },
	{ slab = 1, turn = -20, up = -0.16, length = 1.8, tilt = -22 },
	{ slab = 2, turn = -15, up = 0.18, length = 1.7, tilt = -20 },
	{ slab = 2, turn = -13, up = -0.24, length = 1.6, tilt = 26 },
	{ slab = 4, turn = -8, up = 0, length = 2.6, tilt = 16 },
}
-- They hold the ledge. None at the ramp and none in front of the view from the path.
local RIM_ROCKS = {
	around(304, 31, 0.8),
	around(326, 31.5, 0.6),
	around(349, 31, 0.85),
	around(13, 31.5, 0.65),
	around(37, 31, 0.8),
	around(132, 30.5, 0.65),
	around(157, 31, 0.85),
	around(182, 31.5, 0.6),
	around(206, 31, 0.75),
}
local STEPS = { around(35, 11.6, 0.3), around(66, 12.8, 0.22), around(98, 11.8, 0.26), around(134, 12.4, 0.3), around(168, 11.6, 0.22) }
local ROCK_GRASS: Kit.Group = {
	name = "LedgeGrass",
	template = "T_GrassTuft",
	x = ROCKS.x,
	z = ROCKS.z,
	radius = 20,
	count = 12,
	scaleMin = 1.1,
	scaleMax = 1.6,
	palettes = GRASS,
	clumps = 4,
	spotId = ROCKS.id,
	keepOpen = { from = 205, to = 330 },
	maxDistance = 24,
}

local TUMBLEPUFFS = { v2(-6, -28), v2(6, -44), v2(-52, 34), v2(48, -2), v2(-20, -20) }

local DUNE_GROUPS: Kit.EdgeGroups = {
	template = "T_PancakeRock",
	alternate = "T_PuffCactus",
	count = 13,
	lowTop = 0,
	low = { 0.5 },
	high = { 1.1, 1.5, 0.6 },
	from = 4,
	to = 13,
	palettes = MIXED,
}
type EdgeDecor = { kind: string, spacing: number, layers: { Kit.EdgeLayer } }
local EDGES: { EdgeDecor } = {
	{
		kind = "DuneHill",
		spacing = 22,
		layers = {
			{ template = "T_PuffCactus", perCluster = 1, scaleMin = 1.1, scaleMax = 1.5, from = -5, to = 5, palettes = CACTI },
			{ template = "T_PuffCactus", perCluster = 1, scaleMin = 0.7, scaleMax = 0.95, from = -6, to = 4, palettes = CACTI },
			{ template = "T_PancakeRock", perCluster = 1, scaleMin = 0.35, scaleMax = 0.6, from = -3, to = 5, palettes = LAYERS },
			{ template = "T_GrassTuft", perCluster = 3, scaleMin = 1.2, scaleMax = 1.9, from = -8, to = 6, palettes = GRASS },
		},
	},
	{
		kind = "SandEdge", -- low, the view over the desert stays free
		spacing = 15,
		layers = {
			{ template = "T_PancakeRock", perCluster = 1, scaleMin = 0.3, scaleMax = 0.4, from = 0, to = 2, palettes = LAYERS },
			{ template = "T_GrassTuft", perCluster = 4, scaleMin = 1.1, scaleMax = 1.8, from = -6, to = 1, palettes = GRASS },
		},
	},
	{
		kind = "LayerRock",
		spacing = 15,
		layers = {
			{ template = "T_PancakeRock", perCluster = 1, scaleMin = 1.2, scaleMax = 1.6, from = 3, to = 9, palettes = LAYERS },
			{ template = "T_PancakeRock", perCluster = 2, scaleMin = 0.5, scaleMax = 0.8, from = 0, to = 6, palettes = LAYERS },
			{ template = "T_GrassTuft", perCluster = 3, scaleMin = 1.1, scaleMax = 1.6, from = -6, to = 2, palettes = GRASS },
		},
	},
}

-- Higher than in the blueprint: there they ended below the border dunes and nobody would have seen one.
local FAR_DUNES: { Kit.Silhouette } = {
	{ x = -190, y = -72, z = -420, diameter = 300 },
	{ x = -400, y = -77, z = -180, diameter = 290 },
	{ x = -440, y = -72, z = 120, diameter = 280 },
	{ x = -180, y = -74, z = 390, diameter = 280 },
	{ x = 190, y = -74, z = 400, diameter = 280 },
}
type Mesa = { x: number, z: number, width: number, top: number }
local MESAS: { Mesa } = {
	{ x = 430, z = -100, width = 120, top = 66 },
	{ x = 470, z = -400, width = 84, top = 92 },
	{ x = 400, z = 150, width = 130, top = 66 },
}
-- Long flat dunes on the plain beyond the sand edge. x, z, width, height above the plain, depth.
type PlainDune = { x: number, z: number, width: number, height: number, depth: number }
local PLAIN_DUNES: { PlainDune } = {
	{ x = 50, z = -230, width = 170, height = 13, depth = 80 },
	{ x = -50, z = -310, width = 230, height = 19, depth = 110 },
	{ x = 190, z = -330, width = 250, height = 22, depth = 120 },
	{ x = 60, z = -430, width = 280, height = 27, depth = 130 },
	{ x = 330, z = -480, width = 320, height = 30, depth = 150 },
}
local PLAIN = rgb(246, 184, 190)

-- On the line from the arrival camera through the hole. Move it here if it touches the stone.
local PLANET_CENTER = Vector3.new(419, 77, -586)
local PLANET_DIAMETER = 84
local PLANET_TILT = -22
local PLANET_LOOK: Kit.PlanetLook = { ball = rgb(196, 170, 255), band = rgb(226, 208, 255), ring = rgb(255, 236, 206) } -- the same planet as over the meadow

local AMBIENT_ZONES: { Kit.AmbientZone } = {
	{ id = "dunes_wind", x = 0, y = 10, z = 0, radius = 160 },
	{ id = "oasis_water", x = OASIS.x, y = -2, z = OASIS.z, radius = 40 },
	{ id = "ring_hum", x = RING.x, y = 25, z = RING.z, radius = 60 },
	{ id = "rocks_whistle", x = ROCKS.x, y = 14, z = ROCKS.z, radius = 30 },
}

local function newRules(): Rules
	return {
		border = BORDER,
		paths = PATHS,
		spots = { OASIS, ROCKS },
		circles = {
			{ x = SPAWN.x, z = SPAWN.z, radius = 8 },
			{ x = PAD.x, z = PAD.z, radius = 18 }, -- with the ramp
			{ x = KIOSK.x, z = KIOSK.z, radius = 10 },
			{ x = -37.6, z = 53.3, radius = 4 }, -- Pip
			{ x = BOOK.x, z = BOOK.z, radius = 9 },
			{ x = OASIS.sign.x, z = OASIS.sign.z, radius = 5 },
			{ x = ROCKS.sign.x, z = ROCKS.sign.z, radius = 5 },
			{ x = RING.x, z = RING.z, radius = 27 },
			{ x = HIDEOUT.x, z = HIDEOUT.z, radius = 9 },
		},
		placed = {},
	}
end

local function atCompass(spot: Kit.SpotSpec, item: Around): (number, number)
	local angle = math.rad(item.compass)
	return spot.x + math.sin(angle) * item.distance, spot.z - math.cos(angle) * item.distance
end

-- Ground helpers ---------------------------------------------------------------

-- World height of the lowest and the highest ground under a disc around local (x, z).
local function groundRange(context: Context, x: number, z: number, radius: number): (number, number)
	local center: Vector3 = Kit.ground(context, x, z)
	local low, high = center.Y, center.Y
	for index = 1, 12 do
		local angle = index / 12 * 2 * math.pi
		local edge: Vector3 = Kit.ground(context, x + math.sin(angle) * radius, z + math.cos(angle) * radius)
		low, high = math.min(low, edge.Y), math.max(high, edge.Y)
	end
	return low, high
end

-- Frame for a T_PancakeRock whose lowest slab is in the ground all around.
local function rockFrame(context: Context, x: number, z: number, scale: number, yaw: number): CFrame
	local low = groundRange(context, x, z, 5 * scale)
	return Kit.at(Vector3.new(ORIGIN.X + x, low + 0.4 * scale, ORIGIN.Z + z), yaw)
end

-- Kit sinks decor by a rule made for trees and bushes. A flat slab on a dune would still hang in the air on the
-- lower side, so rocks and cacti go down until their underside is in the sand everywhere.
local function seat(context: Context, root: Instance)
	local buried = 0
	for _, item in root:GetDescendants() do
		if not item:IsA("Model") then
			continue
		end
		local slab, body = item:FindFirstChild("Layer_01"), item:FindFirstChild("Body")
		local center: Vector3, underside: number, radius: number, height: number
		if slab and slab:IsA("BasePart") then
			-- An upright cylinder lies on X: Size.X is its height.
			center, radius = slab.Position, slab.Size.Y / 2 * 0.97
			underside = center.Y - slab.Size.X / 2 + 0.3
			height = slab.Size.X / 3.6 * 10.2
		elseif body and body:IsA("BasePart") and item:FindFirstChild("ArmLeft") then
			-- Half way out to its side the egg is still 0.87 of its half height deep.
			center, radius = body.Position, body.Size.X / 4
			underside = center.Y - body.Size.Y / 2 * 0.87 + 0.1
			height = body.Size.Y
		else
			continue
		end
		local low = groundRange(context, center.X - ORIGIN.X, center.Z - ORIGIN.Z, radius)
		local drop = underside - low
		if drop > 0 then
			item:PivotTo(item:GetPivot() - Vector3.new(0, drop, 0))
			if drop > height * 0.6 then
				buried += 1
			end
		end
	end
	if buried > 0 then
		Kit.warn(context, `{root.Name}: {buried} rocks or cacti are more than half in the sand`)
	end
end

-- A soft dome on every stack of slabs: the wind has worn them round.
local function dome(parent: Instance, name: string, slab: BasePart)
	local width = slab.Size.Y
	-- A cylinder lies on X, so its frame is turned back first. It may lean a little, the dome leans with it.
	local top = slab.CFrame * CFrame.Angles(0, 0, math.rad(-90)) * CFrame.new(0, slab.Size.X / 2 - 0.05, 0)
	Kit.carved(parent, name, "HalfBall", Vector3.new(width / 2, width * 0.15, width / 2), top, slab.Color)
end

local function roundTops(root: Instance)
	for _, item in root:GetDescendants() do
		if item:IsA("Model") and not item:FindFirstChild("Dome") then
			local slab = item:FindFirstChild("Layer_04")
			if slab and slab:IsA("BasePart") then
				dome(item, "Dome", slab)
			end
		end
	end
end

local function sways(instance: Instance, how: string)
	instance:SetAttribute("Sway", how)
	CollectionService:AddTag(instance, "SP_Sway")
end

type Dust = { rate: number, lifetime: number, size: number, speed: number, spread: number, toward: Enum.NormalId }
local function dust(parent: BasePart, spec: Dust)
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = "Dust"
	emitter.Rate = spec.rate
	emitter.Lifetime = NumberRange.new(spec.lifetime * 0.8, spec.lifetime)
	emitter.Size = NumberSequence.new(spec.size)
	emitter.Speed = NumberRange.new(spec.speed * 0.6, spec.speed)
	emitter.SpreadAngle = Vector2.new(spec.spread, spec.spread)
	emitter.EmissionDirection = spec.toward
	emitter.Color = ColorSequence.new(CREAM)
	emitter.LightEmission = 0.2
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.25, 0.3),
		NumberSequenceKeypoint.new(0.75, 0.3),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.Parent = parent
end

-- Fixed places -----------------------------------------------------------------

local function buildSpawn(context: Context, floors: Folder)
	local at: CFrame = Kit.stand(context, "Spawn", SPAWN.x, SPAWN.y, SPAWN.z, SPAWN.yaw)
	-- A plain part: only the meadow has a SpawnLocation, the server moves travellers here.
	local look: Kit.Look = { transparency = 1, collide = true }
	Kit.part(context.container, "Spawn", "Block", Vector3.new(8, 1, 8), at * CFrame.new(0, -0.15, 0), CREAM, look)
	Kit.part(floors, "SpawnRim", "Upright", Vector3.new(11.5, 1.1, 11.5), at * CFrame.new(0, -0.3, 0), ROCK_DARK)
	Kit.part(floors, "SpawnPlate", "Upright", Vector3.new(10, 1.2, 10), at * CFrame.new(0, -0.25, 0), CREAM)
end

local function buildPadAndRocket(context: Context, rocketLevel: number)
	local at: CFrame = Kit.stand(context, "LandingPad", PAD.x, PAD.y, PAD.z, PAD.yaw)
	Kit.landingPad(context, context.container, at, PAD.rampYaw, PLANET)
	local rocketAt = Kit.at(at.Position + Vector3.new(0, Kit.PAD_TOP + 0.1, 0), PAD.rocketYaw)
	Kit.rocket(context.container, rocketAt, rocketLevel)
end

-- The Wind Ring: 18 worn stones in a circle, 0 degrees is the lowest one. It lies in the X-Y plane of the model, the
-- hole looks at the spawn.
local RING_CENTER = 20 -- height above the pivot
local RING_RADIUS = 19
local STONE_RADIAL = { 8.8, 9.6, 8.4 }
local STONE_DEPTH = { 10, 8.8, 9.6, 8.4 }
local HOLE_WIDTH = 28.4
local CHIMES = { -- x, length of the cord. The middle one is short: below it hangs the planet.
	{ x = -8, length = 2.4, green = false },
	{ x = -4, length = 3, green = true },
	{ x = 0, length = 1.3, green = false },
	{ x = 4, length = 2.2, green = true },
	{ x = 8, length = 3, green = false },
}

local function buildRing(context: Context)
	Kit.stand(context, "Landmark", RING.x, RING.sand, RING.z, RING.yaw) -- only compares the height of the dune
	local at = Kit.at(ORIGIN + Vector3.new(RING.x, RING.y, RING.z), RING.yaw)
	local model: Model = Kit.model(context.container, "Landmark")
	local middle = at * CFrame.new(0, RING_CENTER, 0)

	-- A smooth core closes the notches between the stones and makes the hole perfectly round.
	local coreKey = Kit.ring(44, HOLE_WIDTH, 7, nil, nil, true)
	local coreAt = middle * CFrame.Angles(math.rad(90), 0, 0)
	local core = Kit.carved(model, "RingCore", coreKey, Vector3.one, coreAt, Kit.mix(ROCK_LIGHT, ROCK_DARK, 0.4))

	local stoneKey = Kit.board(9, 9, 9, 2.4)
	for index = 1, 18 do
		local degrees = (index - 1) * 20
		local angle = math.rad(degrees)
		local radial = STONE_RADIAL[(index - 1) % #STONE_RADIAL + 1]
		local depth = STONE_DEPTH[(index - 1) % #STONE_DEPTH + 1]
		local place = middle
			* CFrame.new(math.sin(angle) * RING_RADIUS, -math.cos(angle) * RING_RADIUS, 0)
			* CFrame.Angles(0, 0, angle)
		local color = if index % 2 == 1 then ROCK_DARK else ROCK_LIGHT
		-- Solid where a player can reach it. The lowest one lies in the sand of the passage.
		local solid = index > 1 and (degrees <= 60 or degrees >= 300)
		Kit.carved(model, string.format("Stone_%02d", index), stoneKey, Vector3.new(1, radial / 9, depth / 9), place, color, { collide = solid })
	end

	for index, foot in { Vector3.new(-18.8, 1, -1.2), Vector3.new(18.8, 1, 1.2), Vector3.new(-25.5, 0.5, -5), Vector3.new(24.5, 0.42, 6.5) } do
		-- x and z in the model, y is the scale
		local place = at * Vector3.new(foot.X, 0, foot.Z)
		local frame = rockFrame(context, place.X - ORIGIN.X, place.Z - ORIGIN.Z, foot.Y, index * 80)
		Kit.prop(context, model, "T_PancakeRock", `Foot_0{index}`, frame, foot.Y, LAYERS[index % 2 + 1])
	end

	for index, chime in CHIMES do
		local rim = math.sqrt((HOLE_WIDTH / 2) ^ 2 - chime.x * chime.x)
		local hook = middle * CFrame.new(chime.x, rim, 0)
		local shell = Kit.model(model, `Chime_0{index}`)
		-- The cord starts inside the stone, so swinging never opens a gap.
		local cordSize = Vector3.new(0.45, chime.length + 1, 0.45)
		local cord = Kit.part(shell, "Cord", "Upright", cordSize, hook * CFrame.new(0, 0.5 - chime.length / 2, 0), CREAM)
		local shellAt = hook * CFrame.new(0, -chime.length - 0.9, 0)
		Kit.part(shell, "Shell", "Egg", Vector3.new(2, 2.4, 1), shellAt, if chime.green then GREEN else CREAM)
		Kit.setPivot(shell, cord, hook)
		sways(shell, "plant")
	end

	local wind = Kit.carrier(model, "WindCore", middle, Vector3.new(26, 26, 2))
	dust(wind, { rate = 8, lifetime = 4, size = 0.35, speed = 5, spread = 8, toward = Enum.NormalId.Front })
	local filmLook: Kit.Look = { material = Enum.Material.Glass, transparency = 1 }
	local film = Kit.part(model, "SoapFilm", "Front", Vector3.new(HOLE_WIDTH, HOLE_WIDTH, 0.2), middle, rgb(226, 214, 255), filmLook)
	film:SetAttribute("EventTransparency", 0.7)

	local lamp = Kit.carrier(model, "RingLight", at * CFrame.new(0, 12, -7))
	Kit.light(lamp, "Light", 28, 0.7, rgb(255, 214, 180))
	Kit.setPivot(model, core, at)
end

-- Damp sand around the pool, the water and its foam.
local function buildWater(context: Context, geometry: Folder)
	Kit.pond(context, geometry, {
		x = OASIS.x,
		z = OASIS.z,
		top = WATER_TOP,
		diameter = 28.4,
		foamOuter = 29.4,
		foamInner = 26.2,
		deep = 15,
		color = WATER,
		deepColor = rgb(58, 182, 206),
		foamColor = rgb(255, 238, 228),
	})
	local _, high = groundRange(context, OASIS.x, OASIS.z, 17.5)
	local top = math.min(high, ORIGIN.Y - 2.8) + 0.08
	local place = CFrame.new(ORIGIN.X + OASIS.x, top - 0.6, ORIGIN.Z + OASIS.z)
	local damp = Kit.carved(geometry, "DampSand", Kit.ring(36.6, 28, 1.2, nil, nil, true), Vector3.one, place, Kit.mix(SAND, SHADOW_SAND, 0.5))
	damp.CastShadow = false
end

-- Every dash gets a dark bed: gold alone is weak on pink sand.
local function beddedRing(spot: Model)
	local ring = spot:FindFirstChild("Ring")
	assert(ring, "a catch spot without a ring")
	local beds: Folder = Kit.folder(spot, "RingBeds")
	for index, dash in ring:GetChildren() do
		if dash:IsA("BasePart") then
			local frame = dash.CFrame * CFrame.new(0, -0.05, 0)
			Kit.carved(beds, string.format("RingBed_%02d", index), "Dash", Vector3.new(1.55, 0.8, 1.8), frame, Kit.INK).CastShadow = false
		end
	end
end

-- Habitats ---------------------------------------------------------------------

local function placeAround(context: Context, parent: Folder, spot: Kit.SpotSpec, template: string, name: string, list: { Around }, palettes: { Palette }, rules: Rules, rng: Random)
	for index, item in list do
		local x, z = atCompass(spot, item)
		local frame = Kit.propFrame(context, template, x, z, item.size, rng:NextNumber(0, 6), rng)
		local palette = Kit.shade(palettes[(index - 1) % #palettes + 1], rng)
		Kit.prop(context, parent, template, string.format("%s_%02d", name, index), frame, item.size, palette)
		Kit.occupy(rules, x, z, Kit.footprint(template, item.size) * 0.6)
	end
end

local function decorateOasis(context: Context, habitat: Folder, rules: Rules, rng: Random)
	for index, item in PALMS do
		local x, z = atCompass(OASIS, item)
		-- The trunk bends towards +X of its frame: over the water.
		local yaw = math.atan2(z - OASIS.z, OASIS.x - x) + rng:NextNumber(-0.35, 0.35)
		local frame = Kit.propFrame(context, "T_PalmPuff", x, z, item.size, yaw, rng)
		local palm = Kit.prop(context, habitat, "T_PalmPuff", `Palm_0{index}`, frame, item.size, Kit.shade(PALM, rng))
		-- Only the crown rocks in the wind, the trunk stands still.
		local puff = palm:FindFirstChild("Crown")
		if puff and puff:IsA("BasePart") then
			local crown = Kit.model(palm, "CrownSway")
			for _, part in palm:GetChildren() do
				if part:IsA("BasePart") and (part == puff or string.sub(part.Name, 1, 4) == "Leaf") then
					part.Parent = crown
				end
			end
			Kit.setPivot(crown, puff, CFrame.new(puff.Position))
			sways(crown, "plant")
		end
		Kit.occupy(rules, x, z, 2)
	end
	placeAround(context, habitat, OASIS, "T_PuffBush", "Bush", BUSHES, { BUSH, BLOOMING_BUSH, BUSH }, rules, rng)
	placeAround(context, habitat, OASIS, "T_Reed", "Reed", REEDS, { REED }, rules, rng)
	placeAround(context, habitat, OASIS, "T_RoundRock", "ShoreStone", SHORE_STONES, PEBBLES, rules, rng)
	for index, item in MOSS do
		local x, z = atCompass(OASIS, item)
		local position: Vector3 = Kit.ground(context, x, z)
		local size = Vector3.new(6, 0.9, 4.6) * item.size
		Kit.part(habitat, `Moss_0{index}`, "Egg", size, Kit.at(position, -item.compass), Kit.mix(GREEN, SAND, 0.12)).CastShadow = false
	end

	local surface = ORIGIN + Vector3.new(0, WATER_TOP, 0)
	for index, item in FLOATING_LEAVES do
		local x, z = atCompass(OASIS, item)
		local frame = CFrame.new(surface + Vector3.new(x, 0.12, z))
		local leaf = Kit.part(habitat, `FloatingLeaf_0{index}`, "Upright", Vector3.new(item.size, 0.3, item.size), frame, GREEN)
		leaf.CastShadow = false
		sways(leaf, "float")
	end
	for index, item in LIGHT_FLECKS do
		local x, z = atCompass(OASIS, item)
		local frame = Kit.at(surface + Vector3.new(x, 0.1, z), item.compass * 3)
		local look: Kit.Look = { transparency = 0.45 }
		local fleck = Kit.part(habitat, `LightFleck_0{index}`, "Egg", Vector3.new(item.size, 0.12, item.size * 0.4), frame, WHITE, look)
		fleck.CastShadow = false
		sways(fleck, "float")
	end

	-- Somebody breathes here: a snout without a face, and bubbles rise from it.
	local snoutX, snoutZ = atCompass(OASIS, SNOUT)
	local snoutAt = Kit.at(surface + Vector3.new(snoutX, 0, snoutZ), OASIS.anchorYaw)
	local snout = Kit.model(habitat, "Snout")
	local nose = Kit.part(snout, "Nose", "Egg", Vector3.new(1.9, 1.5, 2.3), snoutAt, LILAC)
	CollectionService:AddTag(nose, "SP_BubbleVent")
	for index, side in { -1, 1 } do
		local nostril = snoutAt * CFrame.new(0.38 * side, 0.36, -0.86)
		Kit.part(snout, `Nostril_0{index}`, "Ball", Vector3.one * 0.36, nostril, Kit.INK)
	end
	Kit.setPivot(snout, nose, snoutAt)
	sways(snout, "float")

	-- Small wet prints lead out of the water to where the player arrives.
	for index = 1, WET_PRINTS do
		local x, z = atCompass(OASIS, around(204, 14.6 + index * 1.3, 1))
		local side = if index % 2 == 0 then 0.6 else -0.6
		local position: Vector3 = Kit.ground(context, x, z)
		local frame = Kit.at(position + Vector3.new(0, 0.05, 0), -204) * CFrame.new(side, 0, 0)
		Kit.part(habitat, `WetPrint_0{index}`, "Egg", Vector3.new(0.9, 0.34, 1.2), frame, ROCK_DARK)
	end
end

local function buildPillar(context: Context, parent: Folder, name: string, spec: Pillar, rng: Random): (Model, { BasePart })
	local x, z = atCompass(ROCKS, spec.place)
	local width = spec.place.size
	local low, high = groundRange(context, x, z, width / 2)
	local model = Kit.model(parent, name)
	local slabs: { BasePart } = {}
	local y = high
	for index, slab in SLABS do
		local diameter, height = width * slab.X, spec.height * slab.Y
		local bottom = if index == 1 then low - 0.6 else y - 0.1
		local top = y + height
		local shift = if index == 1 then 0 else width * 0.05
		local center = Vector3.new(
			ORIGIN.X + x + rng:NextNumber(-shift, shift),
			(bottom + top) / 2,
			ORIGIN.Z + z + rng:NextNumber(-shift, shift)
		)
		local color = if (index % 2 == 1) == spec.pale then ROCK_LIGHT else ROCK_DARK
		local size = Vector3.new(diameter, top - bottom, diameter)
		table.insert(slabs, Kit.part(model, `Slab_0{index}`, "Upright", size, CFrame.new(center), color, { collide = true }))
		y = top
	end
	dome(model, "Dome", slabs[#slabs])
	Kit.setPivot(model, slabs[1], CFrame.new(ORIGIN.X + x, high, ORIGIN.Z + z))
	return model, slabs
end

-- On the skin of a slab, front (-Z) out of the rock. `turn` 0 looks to the middle of the spot.
local function onSlab(slab: BasePart, turn: number, up: number, out: number): CFrame
	local center = slab.Position
	local yaw = math.atan2(center.X - ORIGIN.X - ROCKS.x, center.Z - ORIGIN.Z - ROCKS.z) + math.rad(turn)
	return CFrame.new(center) * CFrame.Angles(0, yaw, 0) * CFrame.new(0, up * slab.Size.X, -(slab.Size.Y / 2 + out))
end

local function decorateRocks(context: Context, habitat: Folder, rules: Rules, rng: Random)
	local pillars: { { model: Model, slabs: { BasePart } } } = {}
	for index, spec in PILLARS do
		local model, slabs = buildPillar(context, habitat, `Pillar_0{index}`, spec, rng)
		table.insert(pillars, { model = model, slabs = slabs })
		local x, z = atCompass(ROCKS, spec.place)
		Kit.occupy(rules, x, z, spec.place.size / 2)
	end

	for _, den in DENS do
		local pillar = pillars[den.pillar]
		local slab = pillar.slabs[den.slab]
		Kit.part(pillar.model, "Den", "Front", Vector3.new(1.7, 1.7, 0.5), onSlab(slab, den.turn, 0, -0.1), HOLE)
		for eyeIndex, side in { -1, 1 } do
			local eyeAt = onSlab(slab, den.turn, 0, 0.16) * CFrame.new(0.34 * side, 0, 0)
			local eye = Kit.part(pillar.model, `Glimpse_0{eyeIndex}`, "Egg", Vector3.new(0.34, 0.56, 0.14), eyeAt, HOLE)
			Kit.glowsAtNight(eye, rgb(120, 214, 200))
		end
	end
	local largest = pillars[1]
	for index, crack in CRACKS do
		local slab = largest.slabs[crack.slab]
		local frame = onSlab(slab, crack.turn, crack.up, -0.12) * CFrame.Angles(0, 0, math.rad(crack.tilt))
		local part = Kit.part(largest.model, `Crack_0{index}`, "Block", Vector3.new(0.35, crack.length, 0.4), frame, Kit.mix(slab.Color, HOLE, 0.35))
		Kit.glowsAtNight(part, rgb(150, 24, 48))
	end

	-- The rocking stone on the highest head.
	local head = largest.slabs[#SLABS]
	local headTop = head.Position + Vector3.new(0, head.Size.X / 2 + head.Size.Y * 0.15 - 0.15, 0)
	local stone = Kit.part(habitat, "RockingStone", "Egg", Vector3.new(4, 2.8, 3.6), CFrame.new(headTop + Vector3.new(0, 1.3, 0)), ROCK_LIGHT)
	stone.PivotOffset = stone.CFrame:ToObjectSpace(CFrame.new(headTop))
	sways(stone, "plant")

	for index, item in RIM_ROCKS do
		local x, z = atCompass(ROCKS, item)
		local frame = rockFrame(context, x, z, item.size, rng:NextNumber(0, 360))
		Kit.prop(context, habitat, "T_PancakeRock", `RimRock_0{index}`, frame, item.size, Kit.shade(LAYERS[index % 2 + 1], rng))
		Kit.occupy(rules, x, z, 5 * item.size)
	end
	for index, item in STEPS do -- never solid: they would only trip people
		local x, z = atCompass(ROCKS, item)
		local frame = rockFrame(context, x, z, item.size, rng:NextNumber(0, 360))
		Kit.prop(context, habitat, "T_PancakeRock", `Step_0{index}`, frame, item.size, Kit.shade(LAYERS[index % 2 + 1], rng), true)
		Kit.occupy(rules, x, z, 5 * item.size)
	end

	-- A polished bowl with a spiral of three half circles, each starts where the one before ends.
	local ground: Vector3 = Kit.ground(context, ROCKS.x, ROCKS.z)
	local bowl = CFrame.new(ground) * CFrame.Angles(0, math.rad(ROCKS.anchorYaw), 0)
	Kit.part(habitat, "WindBowl", "Egg", Vector3.new(9.6, 0.7, 9.6), bowl, ROCK_DARK)
	local arcs = {
		{ key = Kit.ring(7, 5.8, 0.4, nil, 0), x = 0 },
		{ key = Kit.ring(5, 3.8, 0.4, 0, nil), x = 1 },
		{ key = Kit.ring(3, 1.8, 0.4, nil, 0), x = 0 },
	}
	for index, arc in arcs do
		Kit.carved(habitat, `WindSpiral_0{index}`, arc.key, Vector3.one, bowl * CFrame.new(arc.x, 0.24, 0), ROCK_LIGHT).CastShadow = false
	end

	for index, item in { around(24, 13, 1), around(134, 13, 1) } do
		local x, z = atCompass(ROCKS, item)
		local foot: Vector3 = Kit.ground(context, x, z)
		local devil = Kit.carrier(habitat, `DustDevil_0{index}`, CFrame.new(foot + Vector3.new(0, 0.5, 0)), Vector3.new(2, 1, 2))
		dust(devil, { rate = 5, lifetime = 2.4, size = 0.4, speed = 3, spread = 14, toward = Enum.NormalId.Top })
	end
	Kit.scatter(context, habitat, ROCK_GRASS, rules, rng)
end

-- Shade Sail: a cloth on four posts, two cushions, and the whole oasis with the ring in front. Front (-Z) is the view.
local function buildHideout(context: Context, geometry: Folder)
	local at: CFrame = Kit.stand(context, "Hideout", HIDEOUT.x, HIDEOUT.y, HIDEOUT.z, HIDEOUT.yaw)
	local model = Kit.model(geometry, "Hideout")
	local rug = Kit.part(model, "Rug", "Egg", Vector3.new(11, 0.7, 8), at, ROCK_LIGHT)
	-- The cloth rises towards the front and never cuts into the view.
	local sail = at * CFrame.new(0, 6.6, 0) * CFrame.Angles(math.rad(12), 0, 0)
	Kit.carved(model, "Sail", Kit.board(12.6, 9.4, 0.4, 1.4), Vector3.one, sail * CFrame.Angles(math.rad(90), 0, 0), CREAM)
	Kit.carved(model, "SailStripe", Kit.board(3.4, 9.6, 0.5, 0.6), Vector3.one, sail * CFrame.Angles(math.rad(90), 0, 0), PLANET)
	for index, corner in { v2(-5.4, -3.8), v2(5.4, -3.8), v2(-5.4, 3.8), v2(5.4, 3.8) } do
		local head: Vector3 = sail * Vector3.new(corner.X, 0, corner.Y)
		local foot: Vector3 = Kit.ground(context, head.X - ORIGIN.X, head.Z - ORIGIN.Z)
		local bottom, top = foot.Y - 1, head.Y + 0.5
		local middle = Vector3.new(head.X, (bottom + top) / 2, head.Z)
		Kit.part(model, `Post_0{index}`, "Upright", Vector3.new(0.9, top - bottom, 0.9), CFrame.new(middle), BARK, { collide = true })
		Kit.part(model, `PostBall_0{index}`, "Ball", Vector3.one * 1.4, CFrame.new(head.X, top + 0.2, head.Z), ROCK_DARK)
	end
	for index, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		local color = if index == 1 then rgb(255, 150, 176) else LILAC
		local place = at * CFrame.new(2 * side, 0, 0.8)
		Kit.part(model, "Cushion" .. suffix, "Egg", Vector3.new(3.4, 2, 3), place * CFrame.new(0, 0.85, 0), color)
		local seatPart = Kit.seat(model, "Seat" .. suffix, Vector3.new(2.6, 0.5, 1.8), place * CFrame.new(0, 1.55, 0), color)
		seatPart.Transparency = 1
		seatPart.CastShadow = false
	end
	local lantern = Kit.part(model, "Lantern", "Ball", Vector3.one * 1.8, at * CFrame.new(4.6, 0.9, -0.6), LAMP)
	Kit.glowsAtNight(lantern, LAMP_NIGHT)
	Kit.light(lantern, "Light", 16, 0.6, LAMP)
	Kit.setPivot(model, rug, at)
end

local function buildIslands(context: Context, parent: Folder, rules: Rules, rng: Random)
	for _, island in ISLANDS do
		for index, item in island.pieces do
			local x, z = island.x + item.dx, island.z + item.dz
			local footprint = Kit.footprint(item.template, item.scale)
			if not Kit.isFree(rules, x, z, math.min(footprint, 2.5)) then
				Kit.warn(context, `{island.name}: piece {index} stands in the way`)
			end
			local frame = Kit.propFrame(context, item.template, x, z, item.scale, rng:NextNumber(0, 6), rng)
			Kit.prop(context, parent, item.template, `{island.name}_0{index}`, frame, item.scale, Kit.shade(item.palette, rng))
			Kit.occupy(rules, x, z, footprint)
		end
		local position: Vector3, normal: Vector3 = Kit.ground(context, island.x + island.shell.X, island.z + island.shell.Y)
		local shellAt = Kit.alignUp(position, normal, rng:NextNumber(0, 6))
		Kit.part(parent, `{island.name}_Shell`, "Egg", Vector3.new(2, 1.3, 1.6), shellAt, CREAM)
	end
	-- Balls of cream fluff that rock in the wind.
	for index, place in TUMBLEPUFFS do
		local position: Vector3 = Kit.ground(context, place.X, place.Y)
		local pivot = CFrame.new(position)
		local puff = Kit.part(parent, `Tumblepuff_0{index}`, "Ball", Vector3.one * 1.3, pivot * CFrame.new(0, 0.55, 0), CREAM)
		puff.PivotOffset = puff.CFrame:ToObjectSpace(pivot)
		sways(puff, "plant")
	end
end

-- Kit paints these discs for the lawn of the meadow; here they are the shadow side of the sand.
local function groundContacts(context: Context)
	Kit.contact(context, KIOSK.x, KIOSK.z, 16.1)
	Kit.contact(context, BOOK.x, BOOK.z, 6.9)
	for _, spot in { OASIS, ROCKS } do
		Kit.contact(context, spot.sign.x, spot.sign.z, 3.4)
	end
end

local function tintContacts(context: Context)
	for _, disc in context.contacts:GetChildren() do
		if disc:IsA("BasePart") then
			disc.Color = CONTACT
		end
	end
end

-- Backdrop ---------------------------------------------------------------------

-- The farther away, the nearer to the haze: 300 studs 30 %, 450 studs 50 %, 600 studs 65 %.
local function hazed(color: Color3, x: number, z: number): Color3
	local distance = math.sqrt(x * x + z * z)
	return Kit.mix(color, HAZE, math.clamp(0.3 + (distance - 300) / 300 * 0.35, 0.2, 0.7))
end

local function buildBackdrop(context: Context, full: boolean)
	local model: Model = Kit.backdropModel(context)
	Kit.groundDisc(context, model, DISC_Y, PLAIN)
	if not full then
		return
	end
	local function far(name: string, shape: Kit.ShapeName, size: Vector3, center: Vector3, color: Color3)
		Kit.part(model, name, shape, size, CFrame.new(ORIGIN + center), color).CastShadow = false
	end
	Kit.silhouettes(context, model, FAR_DUNES, Kit.mix(SHADOW_SAND, HAZE, 0.5))
	for index, mesa in MESAS do
		-- Three slabs like the rocks on the site. The lowest goes through the plain.
		local bottom, height = DISC_Y - 6, mesa.top - DISC_Y
		local slabs = { { 1, 0, 0.5, ROCK_DARK }, { 0.86, 0.5, 0.78, ROCK_LIGHT }, { 0.93, 0.78, 1, ROCK_DARK } } :: { { any } }
		for slabIndex, slab in slabs do
			local low = if slabIndex == 1 then bottom else DISC_Y + height * slab[2]
			local top = DISC_Y + height * slab[3]
			local width = mesa.width * slab[1]
			local center = Vector3.new(mesa.x, (low + top) / 2, mesa.z)
			far(`Mesa_0{index}_{slabIndex}`, "Upright", Vector3.new(width, top - low, width), center, hazed(slab[4], mesa.x, mesa.z))
		end
	end
	for index, dune in PLAIN_DUNES do
		local color = hazed(if index % 2 == 1 then SAND else Kit.mix(SAND, SHADOW_SAND, 0.4), dune.x, dune.z)
		local size = Vector3.new(dune.width, dune.height * 2, dune.depth)
		far(`PlainDune_0{index}`, "Egg", size, Vector3.new(dune.x, DISC_Y, dune.z), color)
	end
	Kit.rimClouds(context, model, DISC_Y, { rgb(255, 226, 214), rgb(255, 212, 206) })
	Kit.ringPlanet(context, model, PLANET_CENTER, PLANET_DIAMETER, PLANET_TILT, PLANET_LOOK)
end

local Site = {}

function Site.build(options: Options): Kit.Stats
	local full = options.stage == "full"
	local context: Context = Kit.begin(SITE_ID, ORIGIN)
	local rules = newRules()
	-- Every step has its own random numbers, so that a change in one never moves the pieces of another.
	local function random(step: number): Random
		return Random.new(SEED * 1000 + step)
	end

	Kit.terrain(context, TERRAIN)
	buildBackdrop(context, full)

	local geometry: Folder = Kit.folder(context.container, "Geometry")
	local border: Folder = Kit.folder(geometry, "Border")
	Kit.borderWalls(context, border, BORDER)
	buildSpawn(context, Kit.folder(geometry, "Floors"))
	local pathFolder: Folder = Kit.folder(geometry, "Paths")
	Kit.paths(context, pathFolder, PATHS, TERRAIN.slots.path, PATH_EDGE, random(0))
	buildPadAndRocket(context, options.rocketLevel or 1)
	Kit.kiosk(context, context.container, Kit.stand(context, "Kiosk", KIOSK.x, KIOSK.y, KIOSK.z, KIOSK.yaw))
	Kit.indexBoard(context.container, Kit.stand(context, "IndexBoard", BOOK.x, BOOK.y, BOOK.z, BOOK.yaw))
	buildWater(context, geometry)
	task.wait()
	buildRing(context)

	local spots: Folder = Kit.folder(context.container, "Spots")
	local oasis, oasisHabitat = Kit.spot(context, spots, OASIS)
	local ledge, ledgeHabitat = Kit.spot(context, spots, ROCKS)
	beddedRing(oasis)
	beddedRing(ledge)
	Kit.ambientZones(context, AMBIENT_ZONES)
	task.wait()

	if full then
		groundContacts(context)
		decorateOasis(context, oasisHabitat, rules, random(1))
		decorateRocks(context, ledgeHabitat, rules, random(2))
		buildHideout(context, geometry)
		Kit.pathLamps(context, pathFolder, LAMPS, PATH_LAMP, rules, random(4))
		local props: Folder = Kit.folder(geometry, "Props")
		buildIslands(context, props, rules, random(5))
		for index, group in GROUPS do
			Kit.scatter(context, props, group, rules, random(10 + index))
		end
		Kit.edgeGroups(context, border, BORDER, "DuneHill", DUNE_GROUPS, rules, random(6))
		for index, edge in EDGES do
			Kit.edge(context, border, BORDER, edge.kind, edge.spacing, edge.layers, rules, random(40 + index))
		end
		seat(context, props)
		seat(context, border)
	end
	roundTops(context.container)
	tintContacts(context)

	local stats: Kit.Stats = Kit.stats(context)
	print(string.format(
		"%s: %d instances (10000), %d parts, %d unions, %d lights (12), %d effects, about %d triangles (600000), %d warnings",
		SITE_ID,
		stats.instances,
		stats.parts,
		stats.unions,
		stats.lights,
		stats.effects,
		stats.triangles,
		#stats.warnings
	))
	return stats
end

return Site
