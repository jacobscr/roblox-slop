--!strict
-- Frost Lake, second site of Glimmer. Layout, palette and lights come from docs/welt/glimmer_lake.md; the shared
-- pieces are in Kit, everything made of ice is in here.
-- Edit mode only: require(folder.glimmer_lake).build({ stage = "blockout" }) or { stage = "full" }.
-- Rebuilds Workspace.World.glimmer_lake and its terrain box (local x, z -160..160, y -12..48) from scratch.
-- Same seed, same result. Compass angles below: 0 = north (-Z), 90 = east (+X).
--
-- WHAT DIFFERS FROM THE BLUEPRINT
--   The ridge path runs 18 studs north of the kiosk: on the old line it went through the shop and Pip.
--   The comet is 1.25 times as large, its tail is made of overlapping eggs, so the arch is one smooth line.
--   The three shore ramps are terrain, not wedges. Fewer tiny ice pieces, in groups instead of a sprinkle.
--
-- WAITS FOR THE CLIENT (nothing in here is animated by the server)
--   Tag SP_EventOnly   BasePart, invisible as built. While the weather "aurora" runs: Transparency = attribute
--                      EventTransparency. Folder EventDecor: glow on the ice, shadow of the mythic alien in the ridge disc.
--   Tag SP_Aurora      Folder Backdrop/AuroraRig, 16 Beams with Enabled = false. The painted event sky has an aurora of
--                      its own, so the curtain is an extra.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context
type Palette = Kit.Palette
type Rules = Kit.Rules

export type Options = {
	stage: "blockout" | "full",
	rocketLevel: number?, -- 0..3, default 3: nobody gets here with less
}

local rgb = Color3.fromRGB
local v2 = Vector2.new

local SITE_ID = "glimmer_lake"
local ORIGIN = Vector3.new(3000, 0, 3000)
local SEED = 44
local DISC_Y = -3.5

local SNOW = rgb(234, 243, 252)
local SNOW_CAP = rgb(240, 248, 255)
local PATH_SNOW = rgb(196, 216, 236)
local PATH_EDGE = rgb(164, 188, 220)
local JADE = rgb(126, 220, 192)
local JADE_DEEP = rgb(104, 200, 178)
local GLACIER = rgb(142, 210, 208)
local ICE_PALE = rgb(206, 240, 246)
local NIGHT_BLUE = rgb(60, 84, 140)
local VIOLET = rgb(176, 140, 255)
local ROSE = rgb(255, 176, 200)
local ROSE_NIGHT = rgb(200, 110, 150)
local BLUSH = rgb(255, 160, 184)
local INK = rgb(74, 62, 112)
local HAZE = rgb(150, 188, 214)
local SEA = rgb(150, 206, 210)
local PLANET = rgb(140, 120, 235)
local CONTACT = rgb(172, 194, 228)
-- Neon shows a colour much brighter than it is written, so everything that glows has a darker one for the night.
local MINT_NIGHT = rgb(66, 166, 142)
local VIOLET_NIGHT = rgb(118, 84, 190)

local BORDER: { Kit.BorderPoint } = {
	{ x = -34, z = -108, kind = "PackIce", top = -7 },
	{ x = 20, z = -110, kind = "PackIce", top = -7 },
	{ x = 66, z = -90, kind = "IceCliff", top = -7 },
	{ x = 102, z = -66, kind = "IceCliff", top = -7 },
	{ x = 110, z = -20, kind = "IceCliff", top = -7 },
	{ x = 106, z = 36, kind = "SnowHill", top = 14 },
	{ x = 84, z = 78, kind = "SnowHill", top = 14 },
	{ x = 40, z = 106, kind = "SnowHill", top = 14 },
	{ x = -14, z = 108, kind = "SnowHill", top = 14 },
	{ x = -62, z = 96, kind = "SnowHill", top = 14 },
	{ x = -98, z = 58, kind = "SnowHill", top = 14 },
	{ x = -110, z = 0, kind = "SnowHill", top = 14 },
	{ x = -96, z = -60, kind = "PackIce", top = -7 },
}

-- Main and NookArm end on the shore ramps and dive under the ice there.
local PATHS: { Kit.Path } = {
	{ name = "Main", width = 10, points = { v2(8, 84), v2(4, 66), v2(-3.6, 52.7) } },
	{ name = "Ridge", width = 10, points = { v2(4, 64), v2(34, 46), v2(58, 44), v2(74, 44), v2(74, -12) } },
	{ name = "KioskArm", width = 8, points = { v2(6.4, 77), v2(33, 67) } },
	{ name = "PadArm", width = 8, points = { v2(7, 80), v2(-17, 80) } },
	{ name = "BookArm", width = 6, stones = true, points = { v2(22, 75), v2(38, 79.5), v2(49.5, 74) } },
	{ name = "NookArm", width = 6, stones = true, points = { v2(-66, 31.5), v2(-81, 23) } },
}
local LAMPS = {
	v2(-2, 73.6),
	v2(-8.2, 58.4),
	v2(22.9, 61.4),
	v2(45, 37.2),
	v2(58.5, 52),
	v2(81.5, 30),
	v2(66.5, 14),
	v2(81.5, -2),
	v2(-75, 33.2),
}

local LAKE = { x = -14, z = -14, bowl = 64, ice = 142, rimOuter = 140, rimInner = 131 }

local TERRAIN: Kit.TerrainSpec = {
	base = 2,
	discY = DISC_Y,
	seed = SEED,
	shapes = {
		{ kind = "plateau", x = LAKE.x, z = LAKE.z, rx = LAKE.bowl, rz = LAKE.bowl, top = -3, edge = 6 },
		-- Shore ramps, radial, from the snow (y 2) to below the ice.
		{ kind = "ramp", x1 = -2.3, z1 = 61.1, y1 = 2, x2 = -5.05, z2 = 43.3, y2 = -2, width = 12 },
		{ kind = "ramp", x1 = 43.5, z1 = 35.6, y1 = 2, x2 = 29.9, z2 = 23.9, y2 = -2, width = 12 },
		{ kind = "ramp", x1 = -71.5, z1 = 35.6, y1 = 2, x2 = -57.9, z2 = 23.9, y2 = -2, width = 12 },
		-- A wide low bank under the ridge ramp, or its flanks would be two bare walls.
		{ kind = "ramp", x1 = 74, z1 = 44, y1 = 2, x2 = 74, z2 = -12, y2 = 11, width = 30 },
		{ kind = "plateau", x = 76, z = -34, rx = 22, rz = 24, top = 18, edge = 8 },
		{ kind = "ramp", x1 = 74, z1 = 44, y1 = 2, x2 = 74, z2 = -12, y2 = 18, width = 16 },
	},
	border = BORDER,
	-- Slots 32 to 34 belong to this site.
	slots = {
		ground = { slot = 32, material = Enum.Material.Snow, variant = "SP_LakeSnow", studsPerTile = 24, color = SNOW },
		path = { slot = 33, material = Enum.Material.Snow, variant = "SP_LakePath", studsPerTile = 20, color = PATH_SNOW },
		slope = { slot = 34, material = Enum.Material.Glacier, variant = "SP_LakeCliff", studsPerTile = 34, color = GLACIER },
	},
}

local HOLES: Kit.SpotSpec = {
	id = "lake_holes",
	name = "Ice Holes",
	x = -22,
	y = 0,
	z = 8,
	radius = 16,
	anchorY = -0.2,
	anchorYaw = -158,
	sign = { x = -7.5, y = 0, z = 20.3, yaw = -166 },
	accent = ROSE,
}
local RIDGE: Kit.SpotSpec = {
	id = "lake_ridge",
	name = "Aurora Ridge",
	x = 76,
	y = 18,
	z = -34,
	radius = 14,
	anchorY = 18.4,
	anchorYaw = 150,
	sign = { x = 83.6, y = 18, z = -18.8, yaw = 171 },
	accent = VIOLET,
}

local SPAWN = { x = 8, y = 2, z = 84, yaw = 9 }
local PAD = { x = -34, y = 2, z = 80, yaw = 0, rampYaw = -90, rocketYaw = -98 } -- the rocket looks at the spawn
local KIOSK = { x = 40, y = 2, z = 64, yaw = 113 }
local BOOK = { x = 56, y = 2, z = 72, yaw = 103 }
local COMET = { x = -16, y = 0, z = -62, faceTurn = 9.3 } -- the face looks at the spawn, not just south
local HIDEOUT = { x = -88, y = 2, z = 16, yaw = -77 }

local WHITE_PINE: Palette = { trunk = NIGHT_BLUE, leaf = rgb(226, 238, 252), leaf2 = rgb(176, 200, 236) }
local JADE_PINE: Palette = { trunk = NIGHT_BLUE, leaf = rgb(118, 196, 188), leaf2 = rgb(226, 240, 250) }
local BLUE_PINE: Palette = { trunk = NIGHT_BLUE, leaf = rgb(160, 188, 230), leaf2 = rgb(230, 240, 252) }
local PINES = { JADE_PINE, WHITE_PINE, JADE_PINE, BLUE_PINE }
local PILES: { Palette } = { { snow = rgb(232, 242, 253) }, { snow = rgb(208, 224, 246) }, { snow = rgb(222, 235, 251) } }
local LAMP: Palette = { post = NIGHT_BLUE, lamp = ROSE, lampNight = ROSE_NIGHT }
local CHUNKS = { GLACIER, rgb(164, 222, 222), rgb(126, 196, 204) }

local GROUPS: { Kit.Group } = {
	{ name = "PinesWest", template = "T_SnowPine", x = -94, z = -18, radius = 8, count = 4, scaleMin = 0.7, scaleMax = 1.2, scales = { 1.2, 1, 0.9, 0.7 }, palettes = PINES },
	{ name = "PinesSouthWest", template = "T_SnowPine", x = -74, z = 70, radius = 9, count = 4, scaleMin = 0.7, scaleMax = 1.2, scales = { 1.2, 1, 0.9, 0.7 }, palettes = PINES },
	{ name = "PinesSouth", template = "T_SnowPine", x = 60, z = 89, radius = 7, count = 3, scaleMin = 0.7, scaleMax = 1.1, scales = { 1.1, 0.9, 0.7 }, palettes = PINES },
	{ name = "PinesRamp", template = "T_SnowPine", x = 97, z = 42, radius = 7, count = 3, scaleMin = 0.7, scaleMax = 1.1, scales = { 1.1, 0.9, 0.7 }, palettes = PINES },
	{ name = "PilesSouth", template = "T_SnowPile", x = -48, z = 60, radius = 7, count = 4, scaleMin = 0.6, scaleMax = 1.1, scales = { 1.1, 0.8, 0.7, 0.6 }, palettes = PILES },
	{ name = "PilesEast", template = "T_SnowPile", x = 56, z = 30, radius = 5, count = 3, scaleMin = 0.5, scaleMax = 0.9, scales = { 0.9, 0.65, 0.5 }, palettes = PILES },
}

type ChunkGroup = { name: string, x: number, z: number, radius: number, scales: { number } }
local CHUNK_GROUPS: { ChunkGroup } = {
	{ name = "ChunksNorth", x = 26, z = -78, radius = 8, scales = { 1.2, 0.9, 0.7, 0.55, 0.45, 0.4 } },
	{ name = "ChunksNorthWest", x = -76, z = -66, radius = 7, scales = { 1.2, 0.85, 0.65, 0.5, 0.4 } },
	{ name = "ChunksUnderRidge", x = 52, z = -60, radius = 6, scales = { 1.2, 0.9, 0.7, 0.55, 0.5 } },
}

-- Fixed little scenes on the open snow: large, medium, small. dx, dz from the centre.
-- "Chunk", "Horn" and "SnowPal" are built in this file, the rest are Kit templates.
type CornerPiece = { template: string, dx: number, dz: number, scale: number, palette: Palette? }
type Corner = { name: string, x: number, z: number, pieces: { CornerPiece } }
local CORNERS: { Corner } = {
	{
		name = "CornerSouth",
		x = 28,
		z = 93,
		pieces = {
			{ template = "T_SnowPine", dx = 2, dz = 2, scale = 0.85, palette = JADE_PINE },
			{ template = "T_SnowPile", dx = -4, dz = 3.5, scale = 0.8, palette = PILES[1] },
			{ template = "SnowPal", dx = -3, dz = -3, scale = 1.2 },
			{ template = "Chunk", dx = 5, dz = -3, scale = 0.4 },
		},
	},
	{
		name = "CornerKiosk",
		x = 51,
		z = 53,
		pieces = {
			{ template = "SnowPal", dx = 0, dz = 0, scale = 1.25 },
			{ template = "T_SnowPile", dx = 3.2, dz = 2.2, scale = 0.5, palette = PILES[2] },
			{ template = "Chunk", dx = -2.8, dz = 1.4, scale = 0.35 },
		},
	},
	{
		name = "CornerSouthWest",
		x = -58,
		z = 84,
		pieces = {
			{ template = "T_SnowPine", dx = -3, dz = 1, scale = 0.95, palette = WHITE_PINE },
			{ template = "T_SnowPine", dx = 3, dz = 5, scale = 0.6, palette = JADE_PINE },
			{ template = "T_SnowPile", dx = 1.5, dz = -4, scale = 0.7, palette = PILES[1] },
			{ template = "Chunk", dx = -6, dz = -4.5, scale = 0.45 },
		},
	},
	{
		name = "CornerWest",
		x = -97,
		z = 38,
		pieces = {
			{ template = "T_SnowPine", dx = 0, dz = 0, scale = 0.85, palette = JADE_PINE },
			{ template = "T_SnowPile", dx = 4.5, dz = 4, scale = 0.7, palette = PILES[1] },
			{ template = "Chunk", dx = 5, dz = -1.5, scale = 0.4 },
		},
	},
	{
		name = "CornerEast",
		x = 100,
		z = 10,
		pieces = {
			{ template = "T_SnowPine", dx = 1, dz = 0, scale = 1, palette = JADE_PINE },
			{ template = "T_SnowPine", dx = -2, dz = 7, scale = 0.65, palette = WHITE_PINE },
			{ template = "T_SnowPile", dx = -2.5, dz = -6, scale = 0.8, palette = PILES[1] },
			{ template = "Chunk", dx = 2.5, dz = -7, scale = 0.45 },
		},
	},
	{
		name = "CornerNorthEast",
		x = 84,
		z = -73,
		pieces = {
			{ template = "Horn", dx = 0, dz = 0, scale = 0.75 },
			{ template = "Horn", dx = -3.2, dz = -1.4, scale = 0.45 },
			{ template = "Chunk", dx = 4.6, dz = 2, scale = 0.8 },
			{ template = "Chunk", dx = 2, dz = 3.6, scale = 0.35 },
		},
	},
	{
		name = "CornerNorthWest",
		x = -92,
		z = -46,
		pieces = {
			{ template = "T_SnowPine", dx = -1, dz = 0, scale = 1, palette = JADE_PINE },
			{ template = "T_SnowPine", dx = 4.6, dz = 4, scale = 0.65, palette = BLUE_PINE },
			{ template = "T_SnowPile", dx = 3.5, dz = -4, scale = 0.7, palette = PILES[1] },
		},
	},
	{
		name = "CornerNorth",
		x = -24,
		z = -97,
		pieces = {
			{ template = "Chunk", dx = 0, dz = 0, scale = 1.1 },
			{ template = "Horn", dx = -5, dz = 1, scale = 0.45 },
			{ template = "Chunk", dx = 5, dz = 2, scale = 0.6 },
			{ template = "T_SnowPile", dx = 1, dz = 5, scale = 0.6, palette = PILES[1] },
		},
	},
	{ name = "PalWest", x = -84, z = -8, pieces = { { template = "SnowPal", dx = 0, dz = 0, scale = 1.1 } } },
	{ name = "PalSouthWest", x = -64, z = 60, pieces = { { template = "SnowPal", dx = 0, dz = 0, scale = 1.2 } } },
	{ name = "PalRamp", x = 89, z = 50, pieces = { { template = "SnowPal", dx = 0, dz = 0, scale = 1.15 } } },
}

type Around = { compass: number, distance: number, size: number }
local function around(compass: number, distance: number, size: number): Around
	return { compass = compass, distance = distance, size = size }
end

-- Ice Holes. The arrival side (158 degrees) stays open, so the alien is never hidden.
local SMALL_HOLES = { v2(-8, -6), v2(7, -8) } -- from the middle of the spot
local HOLE_CHUNKS = { -- three groups, each large, medium, small
	around(346, 12.6, 0.62),
	around(356, 11.8, 0.4),
	around(338, 12, 0.3),
	around(74, 12.6, 0.55),
	around(84, 12, 0.38),
	around(65, 12.4, 0.28),
	around(228, 12.4, 0.42),
	around(219, 12.8, 0.3),
}
local HOLE_PILES = { around(6, 19.4, 0.55), around(84, 19, 0.45), around(292, 19.2, 0.5), around(207, 19.4, 0.4) }
local BUCKETS = { around(258, 9.6, 0), around(276, 9.4, 0) }
local HOLE_LANTERN = around(267, 11.6, 0)

-- Aurora Ridge. A half circle of horns in the north and east; the west is open, there is the view over the lake.
local HORNS = { -- size = height
	around(-26, 19, 7),
	around(-3, 19.4, 10),
	around(22, 19.6, 11.6),
	around(48, 19.2, 8.6),
	around(74, 19.2, 10.6),
	around(98, 19, 7.6),
	around(121, 18.8, 6),
}
local SPLINTERS = { -- small, they glow at night
	around(-15, 18, 2.4),
	around(9, 17.6, 1.9),
	around(35, 17.8, 2.6),
	around(61, 17.4, 2),
	around(86, 17.6, 2.4),
	around(110, 17.4, 1.8),
	around(-38, 18.4, 2.2),
	around(133, 18.2, 1.7),
}
local RIDGE_PILES = { around(-40, 21.4, 0.5), around(36, 21.6, 0.6), around(110, 20.4, 0.5), around(215, 18.6, 0.4), around(258, 18.4, 0.35) }
-- The cliff on the lake side: thick columns of glacier ice. Compass from the ridge, width, height of the top.
local GLACIER_COLUMNS = {
	Vector3.new(218, 9, 11.5),
	Vector3.new(236, 11, 15.5),
	Vector3.new(256, 10, 12.5),
	Vector3.new(277, 12, 16),
	Vector3.new(299, 10, 11.5),
	Vector3.new(320, 11, 15),
	Vector3.new(343, 10, 11),
	Vector3.new(8, 10, 13.5),
}

-- Dark clouds in the ice. Discs of one cloud overlap: same colour, same height, so there is no edge between them.
local ICE_CLOUDS = { -- x, z, diameter
	Vector3.new(20, 8, 24),
	Vector3.new(31, 14, 14),
	Vector3.new(-54, -12, 22),
	Vector3.new(-44, -20, 14),
	Vector3.new(24, -36, 20),
	Vector3.new(34, -44, 12),
	Vector3.new(6, 32, 16),
	Vector3.new(-54, 20, 14),
	Vector3.new(14, -64, 18),
	Vector3.new(4, -71, 10),
}
type Crack = { x: number, z: number, yaw: number, length: number }
local ICE_CRACKS: { Crack } = {
	{ x = 14, z = 22, yaw = 60, length = 14 },
	{ x = 36, z = 2, yaw = 10, length = 20 },
	{ x = 12, z = -14, yaw = -40, length = 16 },
	{ x = 40, z = -24, yaw = 75, length = 12 },
	{ x = -48, z = 2, yaw = 25, length = 14 },
	{ x = -64, z = -18, yaw = -30, length = 16 },
	{ x = -52, z = -32, yaw = 50, length = 14 },
	{ x = 30, z = -56, yaw = 110, length = 13 },
	{ x = -12, z = 38, yaw = -65, length = 12 },
	{ x = -44, z = 32, yaw = 80, length = 12 },
}
-- Low drifts over the edge of the ice, compass from the middle of the lake. None at the ramps and under the ridge.
local SHORE_DRIFTS = { 8, 27, 42, 146, 156, 188, 206, 246, 263, 281, 300, 322, 342 }

local EDGE_PINES: Kit.EdgeGroups = {
	template = "T_SnowPine",
	alternate = "T_SnowPine",
	count = 10,
	lowTop = 14,
	low = { 1.3, 1, 0.75 },
	high = { 1.3, 1, 0.75 },
	from = 4,
	to = 15,
	palettes = PINES,
}
type EdgeDecor = { kind: string, spacing: number, layers: { Kit.EdgeLayer } }
local EDGES: { EdgeDecor } = {
	{
		kind = "SnowHill",
		spacing = 16,
		layers = {
			{ template = "T_SnowPile", perCluster = 1, scaleMin = 1, scaleMax = 1.5, from = -4, to = 6, palettes = PILES },
			{ template = "T_SnowPile", perCluster = 1, scaleMin = 0.5, scaleMax = 0.8, from = -6, to = 3, palettes = PILES },
		},
	},
	{
		kind = "IceCliff", -- low, the view over the frozen sea stays free
		spacing = 15,
		layers = {
			{ template = "T_SnowPile", perCluster = 2, scaleMin = 0.5, scaleMax = 0.8, from = -3, to = 2, palettes = PILES },
		},
	},
	{
		kind = "PackIce",
		spacing = 26,
		layers = {
			{ template = "T_SnowPile", perCluster = 1, scaleMin = 0.6, scaleMax = 1, from = -4, to = 2, palettes = PILES },
		},
	},
}
type IceLayer = { shape: "Chunk" | "Horn", perCluster: number, scaleMin: number, scaleMax: number, from: number, to: number }
type IceEdge = { kind: string, spacing: number, layers: { IceLayer } }
local ICE_EDGES: { IceEdge } = {
	{
		kind = "PackIce",
		spacing = 14,
		layers = {
			{ shape = "Chunk", perCluster = 1, scaleMin = 1, scaleMax = 1.6, from = 1, to = 8 },
			{ shape = "Chunk", perCluster = 2, scaleMin = 0.5, scaleMax = 0.8, from = -2, to = 5 },
			{ shape = "Chunk", perCluster = 2, scaleMin = 0.22, scaleMax = 0.35, from = -6, to = 3 },
		},
	},
	{
		kind = "IceCliff",
		spacing = 15,
		layers = {
			{ shape = "Horn", perCluster = 1, scaleMin = 0.3, scaleMax = 0.42, from = 0, to = 3 },
			{ shape = "Chunk", perCluster = 1, scaleMin = 0.4, scaleMax = 0.6, from = -2, to = 3 },
			{ shape = "Chunk", perCluster = 1, scaleMin = 0.2, scaleMax = 0.3, from = -5, to = 2 },
		},
	},
	{
		kind = "SnowHill",
		spacing = 26,
		layers = {
			{ shape = "Chunk", perCluster = 1, scaleMin = 0.45, scaleMax = 0.7, from = -5, to = 3 },
			{ shape = "Chunk", perCluster = 1, scaleMin = 0.22, scaleMax = 0.32, from = -7, to = 2 },
		},
	},
}

-- x, z, width, height of the top above y 0; `far` = share of haze in the colour
type Iceberg = { x: number, z: number, width: number, top: number, far: number }
local ICEBERGS: { Iceberg } = {
	{ x = -150, z = -300, width = 70, top = 32, far = 0.34 },
	{ x = -40, z = -420, width = 110, top = 44, far = 0.46 },
	{ x = 120, z = -360, width = 80, top = 36, far = 0.4 },
	{ x = 300, z = -220, width = 90, top = 41, far = 0.38 },
}
local FLOES = { -- x, z, width; flat pieces of pack ice, fewer and larger far away
	Vector3.new(-64, -172, 24),
	Vector3.new(-30, -196, 18),
	Vector3.new(8, -176, 26),
	Vector3.new(46, -190, 16),
	Vector3.new(84, -168, 24),
	Vector3.new(150, -128, 22),
	Vector3.new(186, -60, 30),
	Vector3.new(176, 24, 22),
	Vector3.new(-116, -188, 30),
	Vector3.new(-6, -250, 40),
	Vector3.new(92, -258, 34),
	Vector3.new(-104, -262, 36),
	Vector3.new(214, -170, 36),
	Vector3.new(250, -20, 40),
}
local DOMES: { Kit.Silhouette } = {
	{ x = -400, y = -114, z = 40, diameter = 300 },
	{ x = -250, y = -118, z = 350, diameter = 300 },
	{ x = 180, y = -122, z = 390, diameter = 300 },
	{ x = -360, y = -112, z = -300, diameter = 290 },
}
-- The haze may swallow the moons. Then lower this: distance and diameter shrink together.
local SKY_SCALE = 1

local AMBIENT_ZONES: { Kit.AmbientZone } = {
	{ id = "lake_wind", x = 0, y = 10, z = 0, radius = 160 },
	{ id = "ice_song", x = -14, y = 0, z = -14, radius = 90 },
	{ id = "holes_water", x = -22, y = 0, z = 8, radius = 25 },
	{ id = "comet_snore", x = -16, y = 8, z = -50, radius = 55 },
	{ id = "nook_fire", x = -83, y = 3, z = 15, radius = 20 },
}

local function newRules(): Rules
	return {
		border = BORDER,
		paths = PATHS,
		spots = { HOLES, RIDGE },
		circles = {
			{ x = SPAWN.x, z = SPAWN.z, radius = 8 },
			{ x = PAD.x, z = PAD.z, radius = 18 }, -- with the ramp
			{ x = KIOSK.x, z = KIOSK.z, radius = 10 },
			{ x = 30, z = 61.5, radius = 4 }, -- Pip
			{ x = BOOK.x, z = BOOK.z, radius = 9 },
			{ x = HOLES.sign.x, z = HOLES.sign.z, radius = 5 },
			{ x = RIDGE.sign.x, z = RIDGE.sign.z, radius = 5 },
			{ x = COMET.x, z = COMET.z, radius = 20 },
			{ x = HIDEOUT.x, z = HIDEOUT.z, radius = 11 },
		},
		placed = {},
	}
end

-- Small helpers ----------------------------------------------------------------

local function atCompass(spot: { x: number, z: number }, item: Around): (number, number)
	local angle = math.rad(item.compass)
	return spot.x + math.sin(angle) * item.distance, spot.z - math.cos(angle) * item.distance
end

-- Rotation whose front (-Z) points along a compass angle.
local function compassTurn(compass: number): CFrame
	return CFrame.Angles(0, -math.rad(compass), 0)
end

-- Frame on the ground at local x, z.
local function onGround(context: Context, x: number, z: number): CFrame
	local position: Vector3 = Kit.ground(context, x, z)
	return CFrame.new(position)
end

local function hasRoom(rules: Rules, x: number, z: number, footprint: number): boolean
	for _, other in rules.placed do
		if math.sqrt((x - other.x) ^ 2 + (z - other.z) ^ 2) < 0.6 * (footprint + other.radius) then
			return false
		end
	end
	return true
end

type Snowflakes = {
	rate: number,
	lifetime: number,
	size: number,
	speed: number,
	direction: Enum.NormalId,
	spread: number,
	drift: Vector3,
	color: Color3,
	clear: number, -- transparency in the middle of its life
}

-- The only thing in this file that moves by itself: a few slow flakes and clouds of breath.
local function flakes(carrier: Part, name: string, spec: Snowflakes): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = name
	emitter.Rate = spec.rate
	emitter.Lifetime = NumberRange.new(spec.lifetime * 0.8, spec.lifetime)
	emitter.Size = NumberSequence.new(spec.size)
	emitter.Speed = NumberRange.new(spec.speed * 0.7, spec.speed)
	emitter.EmissionDirection = spec.direction
	emitter.SpreadAngle = Vector2.new(spec.spread, spec.spread)
	emitter.Acceleration = spec.drift
	emitter.Color = ColorSequence.new(spec.color)
	emitter.LightEmission = 0.2
	emitter.LightInfluence = 0.5
	emitter.Shape = Enum.ParticleEmitterShape.Box
	emitter.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.15, spec.clear),
		NumberSequenceKeypoint.new(0.8, spec.clear),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.Parent = carrier
	return emitter
end

-- Carved ice -------------------------------------------------------------------
-- Kit has no crystal and no ice block, and its carving is private. Two masters are cut here in the same way:
--   Chunk  a block with round corners, like an ice cube that melted a little
--   Horn   round, flat at the bottom, a soft blunt cone at the top (the upper quarter)
-- Every piece is a clone with its own size and colour, so all share two meshes.

type IceShape = "Chunk" | "Horn"
local iceMasters: { [string]: PartOperation } = {}

local function rawBlock(size: Vector3, cframe: CFrame): Part
	local part = Instance.new("Part")
	part.Anchored = true
	part.Size = size
	part.CFrame = cframe
	return part
end

-- A cylinder `length` long along the X axis of `turn`.
local function rawCylinder(length: number, diameter: number, turn: CFrame): Part
	local part = rawBlock(Vector3.new(length, diameter, diameter), turn)
	part.Shape = Enum.PartType.Cylinder
	return part
end

-- parts[1] stands at the origin and is not turned, so the result has straight axes. Uses up `parts`.
local function intersect(parts: { Part }, smooth: number): PartOperation
	local options = {
		CollisionFidelity = Enum.CollisionFidelity.Hull,
		RenderFidelity = Enum.RenderFidelity.Automatic,
		SplitApart = false,
	}
	local result: any = parts[1]
	for index = 2, #parts do
		result = (GeometryService:IntersectAsync(result, { parts[index] }, options) :: any)[1]
		assert(result, "the cut left nothing over")
	end
	for _, part in parts do
		part:Destroy()
	end
	local made = result :: PartOperation
	made.UsePartColor = true
	made.SmoothingAngle = smooth
	return made
end

local STANDING = CFrame.Angles(0, 0, math.rad(90))
local TO_FRONT = CFrame.Angles(0, math.rad(90), 0)

local function iceMaster(shape: IceShape): PartOperation
	local known = iceMasters[shape]
	if known then
		return known
	end
	local made: PartOperation
	if shape == "Chunk" then
		made = intersect({
			rawBlock(Vector3.new(6, 4.6, 5.2), CFrame.identity),
			rawCylinder(8, 6.9, STANDING),
			rawCylinder(9, 6.2, CFrame.identity),
			rawCylinder(9, 6.7, TO_FRONT),
		}, 45)
	else
		-- Blocks standing on one edge cut the cone; their upper edge lies at y 3.3, 0.45 above the blunt tip.
		local parts = {
			rawBlock(Vector3.new(5, 5.7, 5), CFrame.identity),
			rawCylinder(8, 4, STANDING),
		}
		for index = 0, 3 do
			local turn = CFrame.new(0, -2.7, 0) * CFrame.Angles(0, math.rad(index * 45), 0) * CFrame.Angles(0, 0, math.rad(45))
			local side = 6 * math.sqrt(2)
			table.insert(parts, rawBlock(Vector3.new(side, side, 14), turn))
		end
		made = intersect(parts, 60)
	end
	iceMasters[shape] = made
	return made
end

-- `size` as seen, `at` = the middle.
local function ice(
	parent: Instance,
	name: string,
	shape: IceShape,
	size: Vector3,
	at: CFrame,
	color: Color3,
	collide: boolean?
): PartOperation
	local original = iceMaster(shape)
	local turned = original.CFrame.Rotation
	local part = original:Clone()
	part.Name = name
	part.Size = turned:VectorToObjectSpace(size):Abs()
	part.CFrame = at * turned
	part.Color = color
	part.Material = Enum.Material.SmoothPlastic
	part.Reflectance = 0.04
	part.Transparency = 0
	part.Anchored = true
	part.CanCollide = collide == true
	part.CanQuery = collide == true
	part.CanTouch = false
	part.CastShadow = math.max(size.X, size.Y, size.Z) >= 3
	part.Parent = parent
	return part
end

-- An ice block on the ground, about a fifth of it below, tilted a little. Scale 1 = 6 studs wide.
local function chunk(
	context: Context,
	parent: Instance,
	name: string,
	x: number,
	z: number,
	scale: number,
	rng: Random,
	ghost: boolean?
): PartOperation
	local frame: CFrame = Kit.propFrame(context, "T_RoundRock", x, z, scale, rng:NextNumber(0, 2 * math.pi), rng)
	local size = Vector3.new(6, 4.6 * rng:NextNumber(0.85, 1.15), 5.2 * rng:NextNumber(0.85, 1.1)) * scale
	local tilt = CFrame.Angles(math.rad(rng:NextNumber(-10, 10)), 0, math.rad(rng:NextNumber(-10, 10)))
	local at = frame * CFrame.new(0, size.Y * 0.27, 0) * tilt
	local color = CHUNKS[rng:NextInteger(1, #CHUNKS)]
	Kit.breathe(context, 1)
	return ice(parent, name, "Chunk", size, at, color, scale >= 0.5 and not ghost)
end

-- A horn on `foot` (a frame on the ground, its Y axis is the way it grows), `sink` studs in the ground.
local function horn(
	parent: Instance,
	name: string,
	foot: CFrame,
	width: number,
	height: number,
	sink: number,
	color: Color3,
	collide: boolean?
): PartOperation
	local size = Vector3.new(width, height + sink, width)
	return ice(parent, name, "Horn", size, foot * CFrame.new(0, (height - sink) / 2, 0), color, collide)
end

-- The top of a horn in a brighter colour. Its cone is steeper and a little higher, so it lies around the tip like a cap.
local function hornTip(parent: Instance, name: string, foot: CFrame, width: number, height: number, sink: number, color: Color3, night: Color3)
	local whole = height + sink
	local size = Vector3.new(width * 0.7, whole * 0.5, width * 0.7)
	local tip = ice(parent, name, "Horn", size, foot * CFrame.new(0, height + whole * 0.02 - size.Y / 2, 0), color)
	tip.CastShadow = false
	Kit.glowsAtNight(tip, night)
end

-- A line in the ice with one bend, thinner towards its end. Lies on the ice, `top` studs above y 0.
local function crack(
	parent: Instance,
	name: string,
	x: number,
	z: number,
	yaw: number,
	bend: number,
	length: number,
	width: number,
	top: number,
	color: Color3
): { Part }
	local parts: { Part } = {}
	local start = CFrame.new(ORIGIN + Vector3.new(x, top - 0.1, z)) * CFrame.Angles(0, math.rad(yaw), 0)
	local first = length * 0.55
	table.insert(parts, Kit.part(parent, name .. "_1", "Block", Vector3.new(width, 0.2, first), start * CFrame.new(0, 0, -first / 2), color))
	local second = length * 0.45
	local after = start * CFrame.new(0, 0, -first + width * 0.4) * CFrame.Angles(0, math.rad(bend), 0)
	table.insert(
		parts,
		Kit.part(parent, name .. "_2", "Block", Vector3.new(width * 0.72, 0.2, second), after * CFrame.new(0, 0, -second / 2), color)
	)
	return parts
end

-- Two snowballs with antennas: a snowman made by somebody who only knows aliens. `at` = on the ground, front -Z.
local function snowPal(parent: Instance, name: string, at: CFrame, scale: number, scarf: Color3)
	local model = Kit.model(parent, name)
	local function add(partName: string, shape: Kit.ShapeName, size: Vector3, offset: CFrame, color: Color3, look: Kit.Look?): Part
		return Kit.part(model, partName, shape, size * scale, at * CFrame.new(offset.Position * scale) * offset.Rotation, color, look)
	end
	local body = add("Body", "Ball", Vector3.one * 3.2, CFrame.new(0, 1.2, 0), rgb(224, 236, 252), { collide = true })
	add("Scarf", "Upright", Vector3.new(2.3, 0.5, 2.3), CFrame.new(0, 2.6, 0), scarf)
	add("Head", "Ball", Vector3.one * 2.4, CFrame.new(0, 3.6, 0), SNOW_CAP)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		add("Button" .. suffix, "Egg", Vector3.new(0.4, 0.55, 0.3), CFrame.new(0.45 * side, 3.75, -1.06), INK)
		add("Blush" .. suffix, "Egg", Vector3.new(0.45, 0.3, 0.2), CFrame.new(0.78 * side, 3.35, -0.88), BLUSH)
		local antenna = at * CFrame.new(Vector3.new(0.5 * side, 4.5, 0) * scale) * CFrame.Angles(0, 0, math.rad(-20 * side))
		horn(model, "Antenna" .. suffix, antenna, 0.55 * scale, 1.3 * scale, 0.3 * scale, GLACIER)
	end
	Kit.setPivot(model, body, at)
end

-- Fixed places -----------------------------------------------------------------

local function buildSpawn(context: Context, floors: Folder)
	local at: CFrame = Kit.stand(context, "Spawn", SPAWN.x, SPAWN.y, SPAWN.z, SPAWN.yaw)
	-- Only the start site has a SpawnLocation; the server moves travellers here itself.
	local place = Kit.part(context.container, "Spawn", "Block", Vector3.new(8, 1, 8), at * CFrame.new(0, -0.15, 0), SNOW, {
		transparency = 1, -- the round plate below is what players see
		collide = true,
	})
	place.CastShadow = false
	Kit.part(floors, "SpawnRim", "Upright", Vector3.new(11.5, 1.1, 11.5), at * CFrame.new(0, -0.3, 0), VIOLET)
	Kit.part(floors, "SpawnPlate", "Upright", Vector3.new(10, 1.2, 10), at * CFrame.new(0, -0.25, 0), rgb(222, 232, 250))
end

local function buildPadAndRocket(context: Context, rocketLevel: number)
	local at: CFrame = Kit.stand(context, "LandingPad", PAD.x, PAD.y, PAD.z, PAD.yaw)
	Kit.landingPad(context, context.container, at, PAD.rampYaw, PLANET)
	local rocketAt = Kit.at(at.Position + Vector3.new(0, Kit.PAD_TOP + 0.1, 0), PAD.rocketYaw)
	Kit.rocket(context.container, rocketAt, rocketLevel)
end

-- Tops above y 0, far enough apart that nothing flickers from the other shore: clouds, cracks, comet cracks, rim.
local CLOUD_TOP, CRACK_TOP, COMET_CRACK_TOP, RIM_TOP = 0.07, 0.14, 0.14, 0.3

-- After the paths: they were laid on the terrain, so their ends run under the ice instead of climbing on it.
local function buildLake(context: Context, geometry: Folder, full: boolean)
	local folder: Folder = Kit.folder(geometry, "Water")
	local surface = CFrame.new(ORIGIN + Vector3.new(LAKE.x, 0, LAKE.z))
	-- Its edge is hidden in the shore: the ground reaches y 0 at radius 67.4, the ice goes on to 71.
	local plate = Kit.part(folder, "LakeIce", "Upright", Vector3.new(LAKE.ice, 2, LAKE.ice), surface * CFrame.new(0, -1, 0), JADE, {
		material = Enum.Material.Ice,
		reflectance = 0.1,
		collide = true,
	})
	-- The friction of plain ground, and it wins over the shoes: nobody slides.
	plate.CustomPhysicalProperties = PhysicalProperties.new(0.9, 0.6, 0.1, 100, 1)
	plate.CastShadow = false
	plate:SetAttribute("LF_Asset", "Materials/ice/ice_jade_005")
	Kit.markGround(context, plate)

	-- Terrain meets the ice in steps of 4 studs. This lip of snow lies over them.
	local rimKey: string = Kit.ring(LAKE.rimOuter, LAKE.rimInner, 0.6, nil, nil, true)
	local rim = Kit.carved(folder, "ShoreRim", rimKey, Vector3.one, surface * CFrame.new(0, RIM_TOP - 0.3, 0), SNOW)
	rim.CastShadow = false
	if not full then
		return
	end

	for index, cloud in ICE_CLOUDS do
		local at = CFrame.new(ORIGIN + Vector3.new(cloud.X, CLOUD_TOP - 0.1, cloud.Y))
		local look: Kit.Look = { material = Enum.Material.Ice }
		Kit.part(folder, string.format("IceCloud_%02d", index), "Upright", Vector3.new(cloud.Z, 0.2, cloud.Z), at, JADE_DEEP, look)
	end
	for index, line in ICE_CRACKS do
		local bend = if index % 2 == 0 then 26 else -22
		crack(folder, string.format("IceCrack_%02d", index), line.x, line.z, line.yaw, bend, line.length, 0.45, CRACK_TOP, ICE_PALE)
	end
	for index, compass in SHORE_DRIFTS do
		local x, z = atCompass(LAKE, around(compass, 68.4 + (index % 3) * 0.6, 0))
		local size = Vector3.new(13 + (index * 5) % 9, 2 + (index % 3) * 0.5, 6 + (index * 3) % 4)
		local at = CFrame.new(ORIGIN + Vector3.new(x, 0.35, z)) * compassTurn(compass)
		local drift = Kit.part(folder, string.format("ShoreDrift_%02d", index), "Egg", size, at, PILES[index % #PILES + 1].snow)
		drift.CastShadow = false
	end
end

-- The Sleepy Comet -------------------------------------------------------------
-- Drawn in the numbers of the blueprint and built 1.25 times as large.

local COMET_SCALE = 1.25
local HEAD_CENTER, HEAD_RADIUS = Vector3.new(0, 5, 0), 9
local TAIL_POINTS = {
	Vector3.new(0, 6, 0),
	Vector3.new(-4.2, 8.6, -1.3),
	Vector3.new(-8.4, 12.5, -2.7),
	Vector3.new(-12.7, 17, -4),
	Vector3.new(-16.9, 22, -5.3),
	Vector3.new(-21.1, 27.4, -6.7),
	Vector3.new(-25.3, 33.2, -8),
	Vector3.new(-29.6, 39.2, -9.3),
	Vector3.new(-33.8, 45.5, -10.7),
	Vector3.new(-38, 52, -12),
}
local TAIL_WIDTHS = { 13.4, 13, 12.2, 11.2, 10, 8.6, 7.2, 5.9, 4.6, 3.4 }
local TAIL_EGGS = 17
local TAIL_FROM = 1 -- still inside the head
local TAIL_END_COLOR = rgb(196, 176, 255)
type Growth = { along: number, side: number, width: number, length: number }
local STRANDS: { Growth } = { -- thin wisps beside the tail; side 1 = front
	{ along = 2.6, side = 1, width = 2.8, length = 13 },
	{ along = 3.6, side = -1, width = 2.6, length = 13 },
	{ along = 4.5, side = 1, width = 2.4, length = 14 },
	{ along = 5.4, side = -1, width = 2.2, length = 12 },
	{ along = 6.3, side = 1, width = 2, length = 12 },
	{ along = 7.2, side = -1, width = 1.8, length = 10 },
}
local ICICLES: { Growth } = { -- under the arch
	{ along = 3.7, side = 1, width = 2.2, length = 5 },
	{ along = 4.4, side = -1, width = 2.6, length = 8 },
	{ along = 5, side = 1, width = 1.8, length = 5.5 },
	{ along = 5.8, side = -1, width = 2.2, length = 7 },
	{ along = 6.6, side = 1, width = 1.6, length = 4.5 },
	{ along = 7.5, side = -1, width = 1.5, length = 5 },
}
local GLINTS = { -- directions from the middle of the head, none of them in the face; the last number is the length
	{ out = Vector3.new(0.9, 0.12, 0.34), length = 3 },
	{ out = Vector3.new(0.88, -0.12, 0.1), length = 2.2 },
	{ out = Vector3.new(0.9, 0.3, -0.35), length = 3.6 },
	{ out = Vector3.new(-0.88, -0.02, 0.42), length = 3 },
	{ out = Vector3.new(-0.95, -0.2, 0.1), length = 2.2 },
	{ out = Vector3.new(0.35, 0.2, -0.9), length = 3.4 },
}

-- Place, direction and width of the tail at `along` (0..9), in blueprint numbers.
local function tailAt(along: number): (Vector3, Vector3, number)
	local index = math.clamp(math.floor(along), 0, #TAIL_POINTS - 2)
	local share = along - index
	local from, to = TAIL_POINTS[index + 1], TAIL_POINTS[index + 2]
	local width = TAIL_WIDTHS[index + 1] + (TAIL_WIDTHS[index + 2] - TAIL_WIDTHS[index + 1]) * share
	return from:Lerp(to, share), (to - from).Unit, width
end

local function buildCometFace(model: Model, at: CFrame)
	local radius = HEAD_RADIUS * COMET_SCALE
	-- Front (-Z) of this frame is the face.
	local face = at * CFrame.new(HEAD_CENTER * COMET_SCALE) * CFrame.Angles(0, math.rad(180 + COMET.faceTurn), 0)
	-- x and y from the middle of the face in studs; half sunk, front along the surface. `roll` lifts the +X end.
	local function onFace(name: string, x: number, y: number, roll: number, size: Vector3, color: Color3)
		local place = Vector3.new(x, y, -math.sqrt(radius * radius - x * x - y * y))
		local frame = CFrame.lookAt(place, place + place.Unit) * CFrame.Angles(0, 0, math.rad(roll))
		local part = Kit.part(model, name, "Egg", size, face * frame, color)
		part.CastShadow = false
		CollectionService:AddTag(part, "SP_LandmarkMove")
	end
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		-- Each closed eye is a small "U", like the eyes of the big tree.
		onFace("EyeLid" .. suffix, 3.7 * side, 2, 0, Vector3.new(2.5, 0.9, 0.8), NIGHT_BLUE)
		for _, wing in { -1, 1 } do
			local name = `EyeLid{suffix}{if wing == side then "Outer" else "Inner"}`
			onFace(name, 3.7 * side + 1.5 * wing, 2.45, 35 * wing, Vector3.new(1.6, 0.82, 0.8), NIGHT_BLUE)
		end
		onFace("Blush" .. suffix, 5.9 * side, -0.4, 0, Vector3.new(2.7, 1.6, 0.6), BLUSH)
	end
	onFace("Mouth", 0, -0.6, 0, Vector3.new(1.5, 1.5, 0.8), NIGHT_BLUE)
end

local function buildComet(context: Context, full: boolean, rng: Random)
	local at: CFrame = Kit.stand(context, "Landmark", COMET.x, COMET.y, COMET.z, 0)
	local model: Model = Kit.model(context.container, "Landmark")
	model:SetAttribute("BreathHeight", HEAD_CENTER.Y * COMET_SCALE)
	model:SetAttribute("BreathAmount", 0.015)
	model:SetAttribute("BreathSeconds", 6)

	local center = HEAD_CENTER * COMET_SCALE
	local radius = HEAD_RADIUS * COMET_SCALE
	local gloss: Kit.Look = { reflectance = 0.06 }
	local head = Kit.part(model, "Head", "Ball", Vector3.one * radius * 2, at * CFrame.new(center), JADE, gloss)
	-- What stops the player does not breathe.
	Kit.part(model, "HeadSolid", "Ball", Vector3.one * radius * 1.98, at * CFrame.new(center), JADE, { transparency = 1, collide = true })
	-- As wide as the head at its lower edge, so it hugs the head and has no brim.
	local cap = Kit.part(model, "SnowCap", "Egg", Vector3.new(19, 13.4, 19), at * CFrame.new(center + Vector3.new(0, 6.3, 0)), SNOW_CAP)
	for _, part in { head, cap } do
		CollectionService:AddTag(part, "SP_LandmarkMove")
	end
	buildCometFace(model, at)

	for index = 0, TAIL_EGGS - 1 do
		local share = index / (TAIL_EGGS - 1)
		local place, along, width = tailAt(TAIL_FROM + (#TAIL_POINTS - 1 - TAIL_FROM) * share)
		-- Three times as long as the way to the next one: the outline has no waist.
		local size = Vector3.new(width, math.max(width, 10.5), width) * COMET_SCALE
		local frame: CFrame = at * Kit.alignUp(place * COMET_SCALE, along, 0)
		Kit.part(model, string.format("Tail_%02d", index + 1), "Egg", size, frame, JADE:Lerp(TAIL_END_COLOR, share), gloss)
	end
	for index, along in { 1.6, 2.6 } do -- a SpecialMesh does not collide in its shape, these do
		local place, _, width = tailAt(along)
		local solid = Vector3.one * width * COMET_SCALE * 0.9
		Kit.part(model, `TailSolid_0{index}`, "Ball", solid, at * CFrame.new(place * COMET_SCALE), JADE, { transparency = 1, collide = true })
	end
	local tipPlace, tipAlong = tailAt(#TAIL_POINTS - 1)
	local tipFoot: CFrame = at * Kit.alignUp(tipPlace * COMET_SCALE, tipAlong, 0)
	horn(model, "TailTip", tipFoot, 3.6, 9, 3, TAIL_END_COLOR)

	local lamp = Kit.carrier(model, "CometLight", at * CFrame.Angles(0, math.rad(COMET.faceTurn), 0) * CFrame.new(0, 10, 16))
	Kit.light(lamp, "Light", 36, 0.8, rgb(150, 255, 225))
	Kit.setPivot(model, head, at * CFrame.Angles(0, math.rad(180 + COMET.faceTurn), 0)) -- front is the face
	if not full then
		return
	end

	for index, wisp in STRANDS do
		local place, along, width = tailAt(wisp.along)
		local out = Vector3.new(0, 0, wisp.side) - along * along.Z * wisp.side -- sideways, square to the tail
		local foot = place * COMET_SCALE + out.Unit * width * COMET_SCALE * 0.36 - along * wisp.length * 0.4
		local lean = (along + out.Unit * math.tan(math.rad(12))).Unit
		local color = ICE_PALE:Lerp(TAIL_END_COLOR, wisp.along / 14)
		local strand = horn(model, `Strand_0{index}`, at * Kit.alignUp(foot, lean, 0), wisp.width, wisp.length, 0, color)
		Kit.glowsAtNight(strand, MINT_NIGHT:Lerp(VIOLET_NIGHT, wisp.along / 9))
	end
	for index, item in ICICLES do
		local place, _, width = tailAt(item.along)
		local half = width * COMET_SCALE / 2
		-- The tail climbs, so it is thicker straight down than across: the foot stays well inside.
		local foot = place * COMET_SCALE + Vector3.new(0, -half * 1.1, item.side * half * 0.3)
		local down = at * CFrame.new(foot) * CFrame.Angles(math.rad(180), 0, 0)
		horn(model, `Icicle_0{index}`, down, item.width, item.length, 1, ICE_PALE)
	end
	for index, along in { 2.3, 3.5, 4.7 } do -- snow on the back of the tail
		local place, direction, width = tailAt(along)
		local up = (Vector3.yAxis - direction * direction.Y).Unit
		local thick = width * COMET_SCALE
		local top: CFrame = at * Kit.alignUp(place * COMET_SCALE + up * thick * 0.46, up, 0)
		Kit.part(model, `TailSnow_0{index}`, "Egg", Vector3.new(thick * 0.8, 2.2, thick * 0.72), top, SNOW_CAP)
	end
	for index, glint in GLINTS do
		local spot: CFrame = Kit.onEgg(center, Vector3.one * radius, glint.out)
		local part = horn(model, `Glint_0{index}`, at * spot, glint.length * 0.5, glint.length, 0.7, ICE_PALE)
		Kit.glowsAtNight(part, MINT_NIGHT)
	end

	-- It came down gently: cracks like a star, a few lifted pieces of ice and snow around it, the face stays free.
	for index = 1, 10 do
		local compass = index * 36 + rng:NextNumber(-9, 9)
		local x, z = atCompass(COMET, around(compass, 8.4, 0))
		local bend = (if index % 2 == 0 then 1 else -1) * rng:NextNumber(16, 28)
		local length = rng:NextNumber(10, 20)
		for _, part in crack(model, string.format("Crack_%02d", index), x, z, -compass, bend, length, 0.65, COMET_CRACK_TOP, rgb(196, 250, 232)) do
			Kit.glowsAtNight(part, MINT_NIGHT)
		end
	end
	for index, item in { around(58, 12.4, 0.7), around(84, 13, 0.5), around(118, 12.4, 0.62), around(236, 12.6, 0.55), around(262, 13.4, 0.7), around(300, 12.6, 0.5), around(20, 12.4, 0.6) } do
		local x, z = atCompass(COMET, item)
		chunk(context, model, `Collar_0{index}`, x, z, item.size, rng)
	end
	for index, item in { around(40, 13.6, 0.9), around(100, 13.6, 0.75), around(250, 14, 0.8), around(330, 13.4, 1) } do
		local x, z = atCompass(COMET, item)
		local frame: CFrame = Kit.propFrame(context, "T_SnowPile", x, z, item.size, -math.rad(item.compass), rng)
		Kit.prop(context, model, "T_SnowPile", `BumpRing_0{index}`, frame, item.size, PILES[1])
	end

	-- Snoring: small flakes out of the mouth.
	local mouth = at
		* CFrame.new(center)
		* CFrame.Angles(0, math.rad(180 + COMET.faceTurn), 0)
		* CFrame.new(0, -0.6, -radius - 0.6)
	flakes(Kit.carrier(model, "Snore", mouth, Vector3.one * 0.8), "Flakes", {
		rate = 2,
		lifetime = 3.5,
		size = 0.45,
		speed = 2,
		direction = Enum.NormalId.Front,
		spread = 16,
		drift = Vector3.new(0, 0.5, 0),
		color = SNOW_CAP,
		clear = 0.15,
	})
end

-- Habitats ---------------------------------------------------------------------

-- Gold on pale ice has little contrast: every dash gets a dark pill underneath. In its own folder, because the client
-- paints everything it finds in Ring.
local function ringShade(context: Context, habitat: Folder, spot: Kit.SpotSpec)
	local folder: Folder = Kit.folder(habitat, "RingShade")
	local count = math.round(2 * math.pi * spot.radius / 4)
	for index = 1, count do
		local angle = (index - 1) / count * 2 * math.pi
		local x, z = spot.x + math.sin(angle) * spot.radius, spot.z - math.cos(angle) * spot.radius
		local position, normal = Kit.ground(context, x, z)
		local frame: CFrame = Kit.alignUp(position, normal, -angle)
		local pill = Kit.carved(folder, string.format("DashRim_%02d", index), "Dash", Vector3.new(1.34, 0.64, 1.7), frame, INK)
		pill.CastShadow = false
	end
end

-- Dark water, a paler disc that bobs (tag SP_Sway, "float") and a lip of snow around it.
local function waterHole(context: Context, habitat: Folder, name: string, x: number, z: number, diameter: number)
	local at: CFrame = onGround(context, x, z)
	local dark = Kit.part(habitat, name .. "Deep", "Upright", Vector3.new(diameter + 0.4, 0.3, diameter + 0.4), at * CFrame.new(0, 0, 0), NIGHT_BLUE)
	local wide = diameter * 0.78
	local water = Kit.part(habitat, name .. "Water", "Upright", Vector3.new(wide, 0.12, wide), at * CFrame.new(0, 0.3, 0), rgb(104, 178, 220))
	water:SetAttribute("Sway", "float")
	CollectionService:AddTag(water, "SP_Sway")
	local lipKey: string = Kit.ring(diameter + 1.8, diameter - 0.1, 1.1)
	local lip = Kit.carved(habitat, name .. "Lip", lipKey, Vector3.one, at, rgb(222, 240, 250))
	for _, part in { dark, water, lip } :: { BasePart } do
		part.CastShadow = false
	end
	flakes(Kit.carrier(habitat, name .. "Steam", at * CFrame.new(0, 0.5, 0), Vector3.new(wide * 0.7, 0.2, wide * 0.7)), "Steam", {
		rate = 1.2,
		lifetime = 3,
		size = 0.7,
		speed = 1,
		direction = Enum.NormalId.Top,
		spread = 8,
		drift = Vector3.new(0.1, 0, 0),
		color = rgb(236, 246, 255),
		clear = 0.6,
	})
end

local function decorateHoles(context: Context, habitat: Folder, rng: Random)
	ringShade(context, habitat, HOLES)
	-- Slide marks: one circle through the middle of all three holes. The holes lie on top of it.
	local track = Kit.ring(15.9, 14.5, 0.2, nil, nil, true)
	local trackAt = CFrame.new(ORIGIN + Vector3.new(HOLES.x - 0.58, CLOUD_TOP - 0.1, HOLES.z - 7.57))
	Kit.carved(habitat, "SlideTrack", track, Vector3.one, trackAt, ICE_PALE).CastShadow = false
	waterHole(context, habitat, "MainHole", HOLES.x, HOLES.z, 8)
	for index, hole in SMALL_HOLES do
		waterHole(context, habitat, `SmallHole_0{index}_`, HOLES.x + hole.X, HOLES.z + hole.Y, 4)
	end

	for index, item in HOLE_CHUNKS do
		local x, z = atCompass(HOLES, item)
		chunk(context, habitat, string.format("HoleIce_%02d", index), x, z, item.size, rng)
	end
	for index, item in HOLE_PILES do
		local x, z = atCompass(HOLES, item)
		local frame: CFrame = Kit.propFrame(context, "T_SnowPile", x, z, item.size, -math.rad(item.compass), rng)
		Kit.prop(context, habitat, "T_SnowPile", `HolePile_0{index}`, frame, item.size, PILES[index % #PILES + 1])
	end
	for index, item in BUCKETS do -- upside down, somebody sat here
		local x, z = atCompass(HOLES, item)
		local at = onGround(context, x, z)
		local color = if index == 1 then NIGHT_BLUE else rgb(150, 126, 226)
		Kit.part(habitat, `Bucket_0{index}`, "Upright", Vector3.new(2, 2, 2), at * CFrame.new(0, 0.9, 0), color, { collide = true })
		Kit.part(habitat, `BucketRim_0{index}`, "Upright", Vector3.new(2.5, 0.4, 2.5), at * CFrame.new(0, 0.2, 0), color:Lerp(SNOW, 0.35))
	end
	local lx, lz = atCompass(HOLES, HOLE_LANTERN)
	local lampAt = onGround(context, lx, lz)
	Kit.part(habitat, "LanternFoot", "Upright", Vector3.new(1.3, 0.7, 1.3), lampAt * CFrame.new(0, 0.2, 0), NIGHT_BLUE)
	local glow = Kit.part(habitat, "LanternGlow", "Egg", Vector3.new(1.3, 1.6, 1.3), lampAt * CFrame.new(0, 1.1, 0), ROSE)
	Kit.glowsAtNight(glow, ROSE_NIGHT)
	Kit.part(habitat, "LanternTop", "Upright", Vector3.new(1, 0.4, 1), lampAt * CFrame.new(0, 1.95, 0), NIGHT_BLUE)
end

local function decorateRidge(context: Context, habitat: Folder, rng: Random)
	ringShade(context, habitat, RIDGE)
	local ground: CFrame = onGround(context, RIDGE.x, RIDGE.z)
	Kit.part(habitat, "MirrorRim", "Upright", Vector3.new(10.4, 1, 10.4), ground * CFrame.new(0, -0.4, 0), ICE_PALE).CastShadow = false
	local mirror = Kit.part(habitat, "Mirror", "Upright", Vector3.new(9, 1, 9), ground * CFrame.new(0, -0.3, 0), rgb(150, 126, 226), { reflectance = 0.1 })
	mirror.CastShadow = false

	for index, item in HORNS do
		local x, z = atCompass(RIDGE, item)
		-- They lean over the ring like fingers.
		local foot = onGround(context, x, z) * compassTurn(item.compass) * CFrame.Angles(math.rad(13 + index % 3 * 3), 0, 0)
		local width = item.size * 0.36
		local color = if index % 2 == 0 then GLACIER:Lerp(VIOLET, 0.55) else GLACIER
		horn(habitat, `Horn_0{index}`, foot, width, item.size, 1.6, color, true)
		local night = if index % 2 == 0 then VIOLET_NIGHT else MINT_NIGHT
		hornTip(habitat, `HornTip_0{index}`, foot, width, item.size, 1.6, if index % 2 == 0 then rgb(206, 184, 255) else ICE_PALE, night)
	end
	for index, item in SPLINTERS do
		local x, z = atCompass(RIDGE, item)
		local lean = CFrame.Angles(math.rad(rng:NextNumber(-20, 20)), 0, math.rad(rng:NextNumber(-20, 20)))
		local part = horn(habitat, `Splinter_0{index}`, onGround(context, x, z) * lean, item.size * 0.42, item.size, 0.5, ICE_PALE:Lerp(VIOLET, 0.3))
		Kit.glowsAtNight(part, if index % 2 == 0 then MINT_NIGHT else VIOLET_NIGHT)
	end
	for index, item in RIDGE_PILES do
		local x, z = atCompass(RIDGE, item)
		local frame: CFrame = Kit.propFrame(context, "T_SnowPile", x, z, item.size, -math.rad(item.compass), rng)
		Kit.prop(context, habitat, "T_SnowPile", `RidgePile_0{index}`, frame, item.size, PILES[index % #PILES + 1])
	end

	-- A fluffy tail beside the largest horn. Somebody hides there; it sways like the plants do.
	local tx, tz = atCompass(RIDGE, around(12.5, 20, 0))
	local hiddenAt = onGround(context, tx, tz) * compassTurn(12.5 + 180)
	local tail = Kit.model(habitat, "HiddenTail")
	local root = Kit.part(tail, "Fluff", "Egg", Vector3.new(1.9, 3.2, 1.9), hiddenAt * CFrame.new(0, 1.2, 0) * CFrame.Angles(0, 0, math.rad(14)), rgb(150, 126, 226))
	Kit.part(tail, "FluffTip", "Egg", Vector3.new(1.4, 1.8, 1.4), hiddenAt * CFrame.new(-0.75, 2.9, 0) * CFrame.Angles(0, 0, math.rad(30)), rgb(240, 232, 255))
	Kit.setPivot(tail, root, hiddenAt)
	tail:SetAttribute("Sway", "plant")
	CollectionService:AddTag(tail, "SP_Sway")

	flakes(Kit.carrier(habitat, "SnowDrift", ground * CFrame.new(-16, 1.5, 0), Vector3.new(6, 2, 30)), "Flakes", {
		rate = 4,
		lifetime = 5,
		size = 0.3,
		speed = 3,
		direction = Enum.NormalId.Left, -- west, over the open edge
		spread = 12,
		drift = Vector3.new(0, -0.5, 0),
		color = SNOW_CAP,
		clear = 0.2,
	})
end

-- The ridge falls straight down to the lake. Columns of ice with snow on top make a cliff of it, all below the edge.
local function buildGlacier(context: Context, geometry: Folder)
	local folder: Folder = Kit.folder(geometry, "Glacier")
	for index, column in GLACIER_COLUMNS do
		local angle = math.rad(column.X)
		local x, z = RIDGE.x + math.sin(angle) * 26, RIDGE.z - math.cos(angle) * 28
		local height = column.Z + 3.4
		local depth = 9 + index % 3
		local at = CFrame.new(ORIGIN + Vector3.new(x, column.Z - height / 2, z)) * compassTurn(column.X) * CFrame.Angles(math.rad(4), 0, 0)
		ice(folder, `Column_0{index}`, "Chunk", Vector3.new(column.Y, height, depth), at, CHUNKS[index % #CHUNKS + 1], true)
		Kit.part(folder, `ColumnSnow_0{index}`, "Egg", Vector3.new(column.Y * 0.8, 2.6, depth * 0.8), at * CFrame.new(0, height / 2 - 0.2, 0), PILES[1].snow)
	end
	Kit.breathe(context, #GLACIER_COLUMNS * 3)
end

-- Cocoa Bench: a log for two behind a wall of snow, a small fire. Front (-Z) is the view over the lake.
local function buildHideout(context: Context, geometry: Folder, rng: Random)
	local at: CFrame = Kit.stand(context, "Hideout", HIDEOUT.x, HIDEOUT.y, HIDEOUT.z, HIDEOUT.yaw)
	local model: Model = Kit.model(geometry, "Hideout")
	local wood = rgb(134, 112, 156)
	local log = Kit.part(model, "Log", "Side", Vector3.new(9, 2, 2), at * CFrame.new(0, 0.35, 0), wood, { collide = true })
	local cushions = { ROSE, rgb(150, 126, 226) }
	for index, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		local place = at * CFrame.new(1.8 * side, 0, 0)
		Kit.part(model, "Cushion" .. suffix, "Egg", Vector3.new(3, 1.2, 2.6), place * CFrame.new(0, 1.35, 0), cushions[index])
		local seat = Kit.seat(model, "Seat" .. suffix, Vector3.new(2.6, 0.5, 1.6), place * CFrame.new(0, 1.55, 0), cushions[index])
		seat.Transparency = 1
		seat.CastShadow = false
		Kit.part(model, "Cut" .. suffix, "Side", Vector3.new(0.2, 1.7, 1.7), at * CFrame.new(4.5 * side, 0.35, 0), wood:Lerp(SNOW, 0.6))
		-- Cups with cocoa, on the outer ends of the log.
		local cup = at * CFrame.new(3.9 * side, 1.75, 0)
		Kit.part(model, "Cup" .. suffix, "Upright", Vector3.new(0.8, 1, 0.8), cup, cushions[3 - index]:Lerp(SNOW, 0.3))
		Kit.part(model, "Cocoa" .. suffix, "Upright", Vector3.new(0.6, 0.1, 0.6), cup * CFrame.new(0, 0.49, 0), rgb(122, 84, 98))
	end
	for index, compass in { 104, 142, 180, 218, 256 } do -- from the bench, 180 = behind it
		local back = at * compassTurn(compass) * CFrame.new(0, 0, -7.6)
		local size = if index == 3 then 1.35 elseif index % 2 == 0 then 1.2 else 1
		local x, z = back.X - ORIGIN.X, back.Z - ORIGIN.Z
		local yaw = math.rad(HIDEOUT.yaw - compass)
		local frame: CFrame = Kit.propFrame(context, "T_SnowPile", x, z, size, yaw, rng)
		Kit.prop(context, model, "T_SnowPile", `SnowWall_0{index}`, frame, size, PILES[index % #PILES + 1])
	end
	-- A little to the side, so the view stays free.
	local fireAt = at * CFrame.new(3.6, 0, -4.6)
	local foot = onGround(context, fireAt.X - ORIGIN.X, fireAt.Z - ORIGIN.Z)
	for index = 1, 3 do
		local turned = foot * CFrame.Angles(0, math.rad(index * 60), 0) * CFrame.new(0, 0.25 + index * 0.1, 0)
		Kit.part(model, `FireLog_0{index}`, "Side", Vector3.new(3, 0.8, 0.8), turned, wood)
	end
	local flame = Kit.part(model, "Flame", "Egg", Vector3.new(1.5, 1.9, 1.5), foot * CFrame.new(0, 1.4, 0), ROSE)
	Kit.glowsAtNight(flame, ROSE_NIGHT)
	Kit.light(flame, "Light", 18, 0.8, ROSE)
	Kit.setPivot(model, log, at)
end

-- Decor ------------------------------------------------------------------------

local function scatterChunks(context: Context, parent: Folder, group: ChunkGroup, rules: Rules, rng: Random)
	local missing = 0
	for index, scale in group.scales do
		local footprint = 3 * scale
		local done = false
		for try = 1, 60 do
			local reach = group.radius * (if index == 1 then 0.25 else 1) * (0.7 + try / 100)
			local distance, angle = reach * math.sqrt(rng:NextNumber()), rng:NextNumber(0, 2 * math.pi)
			local x, z = group.x + math.sin(angle) * distance, group.z + math.cos(angle) * distance
			if
				Kit.borderDistance(BORDER, x, z) < 0
				and hasRoom(rules, x, z, footprint)
				and Kit.isFree(rules, x, z, math.min(footprint, 2.5))
			then
				chunk(context, parent, string.format("%s_%02d", group.name, index), x, z, scale, rng)
				Kit.occupy(rules, x, z, footprint)
				done = true
				break
			end
		end
		if not done then
			missing += 1
		end
	end
	if missing > 0 then
		Kit.warn(context, `{group.name}: no room for {missing} pieces`)
	end
end

local HORN_HEIGHT, HORN_WIDTH = 10, 3.6 -- at scale 1

local function buildCorners(context: Context, parent: Folder, rules: Rules, rng: Random)
	for cornerIndex, corner in CORNERS do
		for index, item in corner.pieces do
			local x, z = corner.x + item.dx, corner.z + item.dz
			local name = `{corner.name}_0{index}`
			local footprint: number
			if item.template == "Chunk" then
				footprint = 3 * item.scale
			elseif item.template == "Horn" then
				footprint = HORN_WIDTH / 2 * item.scale
			elseif item.template == "SnowPal" then
				footprint = 1.6 * item.scale
			else
				footprint = Kit.footprint(item.template, item.scale)
			end
			if not Kit.isFree(rules, x, z, math.min(footprint, 2.5)) then
				Kit.warn(context, `{corner.name}: piece {index} stands in the way`)
			end
			if item.template == "Chunk" then
				chunk(context, parent, name, x, z, item.scale, rng)
			elseif item.template == "Horn" then
				local lean = CFrame.Angles(math.rad(rng:NextNumber(-9, 9)), 0, math.rad(rng:NextNumber(-9, 9)))
				local color = if index == 1 then GLACIER else GLACIER:Lerp(VIOLET, 0.4)
				horn(parent, name, onGround(context, x, z) * lean, HORN_WIDTH * item.scale, HORN_HEIGHT * item.scale, 1.4, color, true)
			elseif item.template == "SnowPal" then
				local at = onGround(context, x, z) * CFrame.new(0, -0.1, 0) * CFrame.Angles(0, math.atan2(x, z), 0) -- looks at the lake
				snowPal(parent, name, at, item.scale, if cornerIndex % 2 == 0 then ROSE else VIOLET)
			else
				local palette = item.palette
				assert(palette, `{corner.name}: piece {index} needs a palette`)
				local frame: CFrame = Kit.propFrame(context, item.template, x, z, item.scale, rng:NextNumber(0, 6), rng)
				Kit.prop(context, parent, item.template, name, frame, item.scale, Kit.shade(palette, rng))
			end
			Kit.occupy(rules, x, z, footprint)
		end
	end
end

-- Kit.edge only knows Kit templates; this is the same idea for ice: small clusters in even steps along the border.
local function iceAlong(context: Context, parent: Folder, edge: IceEdge, rules: Rules, rng: Random)
	local number, missing = 0, 0
	for index, point in BORDER do
		if point.kind ~= edge.kind then
			continue
		end
		local after = BORDER[index % #BORDER + 1]
		local from, to = v2(point.x, point.z), v2(after.x, after.z)
		local length = (to - from).Magnitude
		local along = (to - from) / length
		local outward = v2(along.Y, -along.X)
		local probe = (from + to) / 2 + outward
		if Kit.borderDistance(BORDER, probe.X, probe.Y) < 0 then
			outward = -outward
		end
		local clusters = math.max(math.round(length / edge.spacing), 1)
		for cluster = 1, clusters do
			local center = (cluster - 0.5 + rng:NextNumber(-0.25, 0.25)) * length / clusters
			for layerIndex, layer in edge.layers do
				for piece = 1, layer.perCluster do
					local scale = layer.scaleMin + (layer.scaleMax - layer.scaleMin) * rng:NextNumber() ^ 1.4
					local footprint = if layer.shape == "Chunk" then 3 * scale else HORN_WIDTH / 2 * scale
					local spread = if layerIndex == 1 and piece == 1 then 1 else 6
					local done = false
					for _ = 1, 40 do
						local out = rng:NextNumber(layer.from, layer.to)
						local place = from + along * math.clamp(center + rng:NextNumber(-spread, spread), 0, length) + outward * out
						if hasRoom(rules, place.X, place.Y, footprint) and Kit.isFree(rules, place.X, place.Y, math.min(footprint, 2.5)) then
							number += 1
							local name = string.format("%s_%s_%02d", edge.kind, layer.shape, number)
							if layer.shape == "Chunk" then
								chunk(context, parent, name, place.X, place.Y, scale, rng, out > 0)
							else
								local lean = CFrame.Angles(math.rad(rng:NextNumber(-14, 14)), 0, math.rad(rng:NextNumber(-14, 14)))
								local foot = onGround(context, place.X, place.Y) * lean
								horn(parent, name, foot, HORN_WIDTH * scale * 1.2, HORN_HEIGHT * scale, 1.4, GLACIER)
							end
							Kit.occupy(rules, place.X, place.Y, footprint)
							done = true
							break
						end
					end
					if not done then
						missing += 1
					end
				end
			end
		end
	end
	if missing > 0 then
		Kit.warn(context, `{edge.kind}: no room for {missing} ice pieces`)
	end
end

local function groundContacts(context: Context)
	for _, item in { { KIOSK.x, KIOSK.z, 16.1 }, { BOOK.x, BOOK.z, 6.9 } } do
		Kit.contact(context, item[1], item[2], item[3])
	end
	Kit.contact(context, RIDGE.sign.x, RIDGE.sign.z, 3.4)
end

-- Kit draws its contact discs in the green of the meadow.
local function recolorContacts(context: Context)
	for _, disc in context.contacts:GetChildren() do
		if disc:IsA("BasePart") then
			disc.Color = CONTACT
		end
	end
end

-- Backdrop -----------------------------------------------------------------------

local function far(model: Instance, name: string, shape: Kit.ShapeName, size: Vector3, at: CFrame, color: Color3): Part
	local part = Kit.part(model, name, shape, size, at, color)
	part.CastShadow = false
	return part
end

local function farIce(model: Instance, name: string, size: Vector3, at: CFrame, color: Color3)
	ice(model, name, "Chunk", size, at, color).CastShadow = false
end

local function buildIcebergs(model: Model)
	for index, berg in ICEBERGS do
		local color, snow = GLACIER:Lerp(HAZE, berg.far), SNOW:Lerp(HAZE, berg.far * 0.8)
		local yaw = math.atan2(berg.x, berg.z) -- its broad side looks at the site
		local at = CFrame.new(ORIGIN + Vector3.new(berg.x, 0, berg.z)) * CFrame.Angles(0, yaw, 0)
		-- A broad low block and a higher one on it, both with snow on top and their feet below the sea.
		local side = if index % 2 == 0 then 1 else -1
		local lowTop = berg.top * 0.55
		local low = Vector3.new(berg.width, lowTop + 12, berg.width * 0.7)
		farIce(model, `Iceberg_0{index}_Low`, low, at * CFrame.new(0, lowTop - low.Y / 2, 0), color)
		far(model, `Iceberg_0{index}_LowSnow`, "Egg", Vector3.new(low.X * 0.8, 9, low.Z * 0.8), at * CFrame.new(0, lowTop - 0.6, 0), snow)
		local high = Vector3.new(berg.width * 0.5, berg.top + 8, berg.width * 0.46)
		local highAt = at * CFrame.new(side * berg.width * 0.14, 0, berg.width * 0.08) * CFrame.Angles(0, math.rad(20 * side), math.rad(5 * side))
		farIce(model, `Iceberg_0{index}_High`, high, highAt * CFrame.new(0, berg.top - 3 - high.Y / 2, 0), color:Lerp(SNOW, 0.14))
		far(model, `Iceberg_0{index}_HighSnow`, "Egg", Vector3.new(high.X * 0.8, 7, high.Z * 0.8), highAt * CFrame.new(0, berg.top - 3.6, 0), snow)
	end
end

local function buildMoons(model: Model)
	local moons = {
		{ name = "Pim", center = Vector3.new(-404, 224, -593) * SKY_SCALE, diameter = 80 * SKY_SCALE, color = rgb(214, 240, 236) },
		{ name = "Pam", center = Vector3.new(-487, 305, -500) * SKY_SCALE, diameter = 38 * SKY_SCALE, color = rgb(196, 206, 246) },
	}
	for _, moon in moons do
		far(model, moon.name, "Ball", Vector3.one * moon.diameter, CFrame.new(ORIGIN + moon.center), moon.color)
		-- Three flat craters on the side that looks at the lake.
		local toSite = CFrame.lookAt(Vector3.zero, -moon.center)
		local radius = moon.diameter / 2
		for index, spot in { Vector3.new(-0.42, 0.3, 0.32), Vector3.new(0.36, -0.12, 0.42), Vector3.new(-0.12, -0.5, 0.24) } do
			local direction = toSite:VectorToWorldSpace(Vector3.new(spot.X, spot.Y, -1).Unit)
			local at: CFrame = Kit.onEgg(ORIGIN + moon.center, Vector3.one * radius, direction)
			local wide = spot.Z * radius * 1.5
			far(model, `{moon.name}Crater_0{index}`, "Egg", Vector3.new(wide, radius * 0.06, wide), at, moon.color:Lerp(NIGHT_BLUE, 0.16))
		end
	end
end

-- 16 curtains side by side on a bow behind comet and ridge. Off until a client controller turns them on.
local AURORA_COUNT = 16
local function buildAuroraRig(model: Model)
	local folder: Folder = Kit.folder(model, "AuroraRig")
	CollectionService:AddTag(folder, "SP_Aurora")
	local from, bend, to = v2(-260, -220), v2(-10, -470), v2(280, -120) -- passes (0, -320)
	local home = Vector3.new(0, 80, -300)
	local carrier = Kit.carrier(folder, "Carrier", CFrame.new(ORIGIN + home))
	local mint, violet = rgb(110, 255, 200), rgb(190, 130, 255)
	for index = 1, AURORA_COUNT do
		local share = (index - 1) / (AURORA_COUNT - 1)
		local place = from:Lerp(bend, share):Lerp(bend:Lerp(to, share), share)
		local foot = Vector3.new(place.X, 80 + math.sin(index * 1.9) * 9, place.Y) - home
		local low, high = Instance.new("Attachment"), Instance.new("Attachment")
		low.Name, high.Name = string.format("Low_%02d", index), string.format("High_%02d", index)
		low.Position, high.Position = foot, foot + Vector3.new(0, 170 + math.cos(index * 1.3) * 16, 0)
		low.Parent, high.Parent = carrier, carrier
		local beam = Instance.new("Beam")
		beam.Name = string.format("Curtain_%02d", index)
		beam.Attachment0 = low
		beam.Attachment1 = high
		beam.Width0 = 54
		beam.Width1 = 44
		beam.FaceCamera = true
		beam.Segments = 12
		beam.LightEmission = 1
		beam.LightInfluence = 0
		local tone = 0.5 + 0.5 * math.sin(index * 0.8)
		beam.Color = ColorSequence.new(mint:Lerp(violet, tone * 0.6), violet)
		beam.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.22, 0.6),
			NumberSequenceKeypoint.new(1, 1),
		})
		beam.Enabled = false
		beam.Parent = carrier
	end
end

local function buildBackdrop(context: Context, full: boolean)
	local model: Model = Kit.backdropModel(context)
	local sea = SEA:Lerp(HAZE, 0.3)
	Kit.groundDisc(context, model, DISC_Y, sea) -- the frozen sea
	if not full then
		return
	end
	for index, floe in FLOES do
		local distance = math.sqrt(floe.X * floe.X + floe.Y * floe.Y)
		local color = SNOW:Lerp(SEA, 0.35):Lerp(HAZE, math.clamp(distance / 900, 0, 0.5))
		local size = Vector3.new(floe.Z, 3, floe.Z * 0.72)
		local at = CFrame.new(ORIGIN + Vector3.new(floe.X, DISC_Y - 0.5 + index % 3 * 0.25, floe.Y)) * CFrame.Angles(0, index * 1.1, 0)
		farIce(model, string.format("Floe_%02d", index), size, at, color)
	end
	buildIcebergs(model)
	Kit.silhouettes(context, model, DOMES, SNOW:Lerp(HAZE, 0.5))
	-- Soft banks of snow on the open horizon, north and east: the edge of the disc lies a degree below it.
	for index = 1, 12 do
		local turn = compassTurn(-88 + index * 19)
		local at = CFrame.new(ORIGIN + Vector3.new(0, DISC_Y, 0)) * turn * CFrame.new(0, 0, -860)
		far(model, string.format("FarBank_%02d", index), "Egg", Vector3.new(330, 24 + index % 3 * 8, 70), at, SNOW:Lerp(HAZE, 0.68))
	end
	buildMoons(model)
	buildAuroraRig(model)
end

-- What only shows during the aurora, see the top of the file.
local function buildEventDecor(context: Context)
	local folder: Folder = Kit.folder(context.container, "EventDecor")
	local function hidden(part: BasePart, shown: number)
		part.Transparency = 1
		part.CastShadow = false
		part:SetAttribute("EventTransparency", shown)
		CollectionService:AddTag(part, "SP_EventOnly")
	end
	local glow: Kit.Look = { material = Enum.Material.Neon }
	local colors = { rgb(110, 255, 200), rgb(110, 220, 240), rgb(190, 130, 255), rgb(130, 240, 210) }
	for index, spot in { Vector3.new(20, -26, 52), Vector3.new(-50, -22, 44), Vector3.new(14, 22, 40), Vector3.new(-14, -36, 46) } do
		-- Each at its own height, or they would flicker where they overlap.
		local at = CFrame.new(ORIGIN + Vector3.new(spot.X, 0.16 + index * 0.05, spot.Y))
		hidden(Kit.part(folder, `IceGlow_0{index}`, "Upright", Vector3.new(spot.Z, 0.1, spot.Z), at, colors[index], glow), 0.85)
	end
	local mirror = onGround(context, RIDGE.x, RIDGE.z) * CFrame.new(0, 0.22, 0) * CFrame.Angles(0, math.rad(RIDGE.anchorYaw), 0)
	local shade = rgb(52, 36, 98)
	hidden(Kit.part(folder, "MythicShadow", "Egg", Vector3.new(4.4, 0.1, 5), mirror, shade), 0.35)
	for _, side in { -1, 1 } do
		local horned = mirror * CFrame.new(1.5 * side, 0, -2.6) * CFrame.Angles(0, math.rad(-24 * side), 0)
		hidden(Kit.part(folder, if side < 0 then "MythicHornLeft" else "MythicHornRight", "Egg", Vector3.new(0.9, 0.1, 2.8), horned, shade), 0.35)
	end
end

local function buildSnowfall(context: Context)
	local carrier = Kit.carrier(context.container, "Snowfall", CFrame.new(ORIGIN + Vector3.new(0, 46, 0)), Vector3.new(210, 2, 210))
	flakes(carrier, "Flakes", {
		rate = 9,
		lifetime = 14,
		size = 0.4,
		speed = 3.4,
		direction = Enum.NormalId.Bottom,
		spread = 14,
		drift = Vector3.zero,
		color = SNOW_CAP,
		clear = 0.15,
	})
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
	buildLake(context, geometry, full)
	buildPadAndRocket(context, options.rocketLevel or 3)
	Kit.kiosk(context, context.container, Kit.stand(context, "Kiosk", KIOSK.x, KIOSK.y, KIOSK.z, KIOSK.yaw))
	Kit.indexBoard(context.container, Kit.stand(context, "IndexBoard", BOOK.x, BOOK.y, BOOK.z, BOOK.yaw))
	task.wait()
	buildComet(context, full, random(7))

	local spots: Folder = Kit.folder(context.container, "Spots")
	local _, holesHabitat = Kit.spot(context, spots, HOLES)
	local _, ridgeHabitat = Kit.spot(context, spots, RIDGE)
	Kit.ambientZones(context, AMBIENT_ZONES)
	task.wait()

	if full then
		groundContacts(context)
		decorateHoles(context, holesHabitat, random(1))
		decorateRidge(context, ridgeHabitat, random(2))
		buildGlacier(context, geometry)
		buildHideout(context, geometry, random(3))
		Kit.pathLamps(context, pathFolder, LAMPS, LAMP, rules, random(4))
		local foot = Kit.carrier(pathFolder, "RampLight", onGround(context, 81.5, 30) * CFrame.new(0, 4, 0))
		Kit.light(foot, "Light", 16, 0.6, ROSE)
		local props: Folder = Kit.folder(geometry, "Props")
		buildCorners(context, props, rules, random(5))
		for index, group in GROUPS do
			Kit.scatter(context, props, group, rules, random(10 + index))
		end
		for index, group in CHUNK_GROUPS do
			scatterChunks(context, props, group, rules, random(20 + index))
		end
		Kit.edgeGroups(context, border, BORDER, "SnowHill", EDGE_PINES, rules, random(6))
		for index, edge in ICE_EDGES do
			iceAlong(context, border, edge, rules, random(30 + index))
		end
		for index, edge in EDGES do
			Kit.edge(context, border, BORDER, edge.kind, edge.spacing, edge.layers, rules, random(40 + index))
		end
		buildEventDecor(context)
		buildSnowfall(context)
		recolorContacts(context)
	end
	local stats: Kit.Stats = Kit.stats(context)
	print(
		string.format(
			"[%s] %d instances, %d parts, %d lights, %d effects, %d triangles, %d warnings",
			SITE_ID,
			stats.instances,
			stats.parts,
			stats.lights,
			stats.effects,
			stats.triangles,
			#stats.warnings
		)
	)
	return stats
end

return Site
