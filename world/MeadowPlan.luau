--!strict
-- Bubble Meadow, the whole site: the numbers of docs/welt/pompom_meadow_gross.md. No code that builds anything.
-- Local studs, north = -Z. Yaw in degrees, front is -Z.

local Kit = require(script.Parent.Kit)

local rgb = Color3.fromRGB
local v2, v3 = Vector2.new, Vector3.new

local Plan = {}

Plan.DISC_Y = -38
Plan.WATER_TOP = -6

Plan.COLORS = {
	grass = rgb(110, 214, 190),
	forest = rgb(78, 184, 170),
	field = rgb(126, 222, 184),
	lakebed = rgb(236, 232, 214),
	grotto = rgb(150, 132, 200),
	sand = rgb(248, 220, 184),
	sandEdge = rgb(232, 190, 160),
	stone = rgb(204, 176, 220),
	water = rgb(120, 226, 240),
	deep = rgb(70, 190, 220),
	cream = rgb(255, 240, 222),
	coral = rgb(255, 138, 128),
	lilac = rgb(190, 150, 255),
	white = rgb(255, 255, 255),
	pink = rgb(255, 158, 178),
	raspberry = rgb(214, 84, 130),
	berry = rgb(226, 104, 150),
	bark = rgb(172, 124, 132),
	pearl = rgb(240, 232, 255),
	violet = rgb(132, 104, 190),
}

-- Every side runs from its point to the next one.
local HILL, CLOUD, ROCKS, SHORE = "PompomHill", "CloudEdge", "RoundRocks", "LakeShore"
Plan.BORDER = {
	{ x = -285, z = -275, kind = HILL, top = 22 },
	{ x = -150, z = -300, kind = HILL, top = 18 },
	{ x = -20, z = -298, kind = HILL, top = 16 },
	{ x = 90, z = -296, kind = ROCKS, top = 14 },
	{ x = 150, z = -298, kind = CLOUD, top = -70 },
	{ x = 250, z = -296, kind = CLOUD, top = -70 },
	{ x = 296, z = -250, kind = CLOUD, top = -70 },
	{ x = 300, z = -172, kind = SHORE, top = -26 },
	{ x = 304, z = -20, kind = SHORE, top = -26 },
	{ x = 300, z = 95, kind = ROCKS, top = 12 },
	{ x = 298, z = 170, kind = HILL, top = 14 },
	{ x = 285, z = 285, kind = HILL, top = 18 },
	{ x = 150, z = 300, kind = HILL, top = 12 },
	{ x = 0, z = 296, kind = CLOUD, top = -34 },
	{ x = -150, z = 302, kind = HILL, top = 16 },
	{ x = -285, z = 285, kind = HILL, top = 20 },
	{ x = -300, z = 150, kind = HILL, top = 14 },
	{ x = -298, z = 20, kind = CLOUD, top = -50 },
	{ x = -302, z = -120, kind = HILL, top = 18 },
} :: { Kit.BorderPoint }

local function mound(x: number, z: number, rx: number, rz: number, height: number): Kit.Shape
	return { kind = "mound", x = x, z = z, rx = rx, rz = rz, height = height }
end
local function plateau(x: number, z: number, rx: number, rz: number, edge: number, top: number): Kit.Shape
	return { kind = "plateau", x = x, z = z, rx = rx, rz = rz, edge = edge, top = top }
end
local function ramp(x1: number, z1: number, x2: number, z2: number, width: number, y1: number, y2: number): Kit.Shape
	return { kind = "ramp", x1 = x1, z1 = z1, x2 = x2, z2 = z2, width = width, y1 = y1, y2 = y2 }
end

-- In this order, later shapes win.
Plan.SHAPES = {
	mound(16, -66, 40, 40, 7), -- the hill of the great tree
	mound(-62, -46, 34, 34, 5), -- Puff Nook
	mound(-72, 14, 26, 26, 3),
	plateau(62, -22, 13, 13, 6, -2), -- Bubble Pond
	plateau(-50, 22, 15, 15, 6, 0), -- landing pad
	-- The main path climbs the tree hill in one even slope, so that its flat plates fit.
	ramp(13.3, -24, 14.7, -46, 12, 0, 3.7),
	mound(-78, 74, 28, 22, 8), -- soft rim of the village
	mound(-46, 116, 34, 18, 7),
	mound(52, 118, 32, 18, 7),
	mound(-84, -86, 26, 24, 8),
	mound(84, -88, 30, 22, 8),
	plateau(-200, -20, 84, 82, 12, 10), -- Mushroom Hill in three steps
	plateau(-200, -20, 64, 54, 10, 22),
	plateau(-200, -20, 36, 34, 8, 34),
	ramp(-92, 10, -134, 10, 14, 0, 10),
	ramp(-160, 50, -223, 18, 12, 10, 22),
	ramp(-246, -50, -222, -10, 8, 22, 34),
	plateau(-95, -215, 115, 62, 16, 10), -- Pompom Forest
	plateau(-20, -238, 76, 42, 12, 20),
	ramp(-100, -190, -52, -222, 14, 10, 20),
	plateau(205, -238, 85, 62, 8, 36), -- cliff of the falls
	ramp(30, -238, 130, -246, 14, 20, 36),
	ramp(30, -214, 84, -162, 14, 20, 0),
	ramp(-196, -178, -238, -160, 12, 10, 0),
	ramp(-118, -128, -104, -180, 14, 0, 10),
	ramp(12, -132, -10, -212, 14, 0, 20),
	plateau(225, -20, 95, 115, 14, -7.6), -- Sugar Lake
	plateau(205, -160, 24, 14, 5, -7.6),
	plateau(222, -25, 28, 24, 12, 3), -- island
	plateau(178, 38, 10, 7, 4, -5.2), -- sandbanks
	plateau(262, 52, 12, 8, 4, -5.2),
	plateau(190, -98, 9, 7, 4, -5.2),
	mound(-215, 215, 70, 60, 12), -- Pinwheel Fields
	plateau(-120, 215, 24, 24, 24, 6),
	mound(25, 235, 60, 45, 9),
	mound(215, 215, 70, 55, 14),
	plateau(110, 205, 30, 30, 18, -3),
	mound(-20, 178, 30, 20, 4),
	mound(110, 265, 40, 25, 7),
} :: { Kit.Shape }

Plan.CAVES = {
	{ kind = "dome", x = 205, z = -212, floor = -2, rx = 26, ry = 24, rz = 26 },
	{ kind = "tunnel", points = { v3(205, -7.6, -158), v3(205, -7.6, -172), v3(205, -2, -190), v3(205, -2, -200) }, width = 16, height = 14 },
	{ kind = "tunnel", points = { v3(186, -2, -214), v3(146, -1, -222), v3(100, 0, -211) }, width = 13, height = 11 },
	{ kind = "shaft", x = 222, z = -224, radius = 6, from = 2, to = 44 },
} :: { Kit.Cave }

local C = Plan.COLORS
Plan.TERRAIN = {
	base = 0,
	discY = Plan.DISC_Y,
	seed = 11,
	half = 360,
	top = 96,
	steep = 1.25,
	shapes = Plan.SHAPES,
	border = Plan.BORDER,
	caves = Plan.CAVES,
	slots = {
		ground = { slot = 23, material = Enum.Material.Grass, variant = "SP_MeadowLawn", studsPerTile = 14, color = C.grass },
		path = { slot = 24, material = Enum.Material.Sand, variant = "SP_MeadowPath", studsPerTile = 20, color = C.sand },
		slope = { slot = 25, material = Enum.Material.Limestone, variant = "SP_MeadowCliff", studsPerTile = 34, color = C.stone },
		forest = { slot = 35, material = Enum.Material.Grass, variant = "SP_MeadowLawn", studsPerTile = 14, color = C.forest },
		field = { slot = 36, material = Enum.Material.Grass, variant = "SP_MeadowLawn", studsPerTile = 14, color = C.field },
		lakebed = { slot = 37, material = Enum.Material.Sand, variant = "SP_MeadowPath", studsPerTile = 20, color = C.lakebed },
		cave = { slot = 38, material = Enum.Material.Limestone, variant = "SP_MeadowCliff", studsPerTile = 34, color = C.grotto },
	},
	-- Later zones win. `edge` in studs, the line between two tones is broken up by noise.
	zones = {
		{ slot = "forest", x = -95, z = -215, rx = 200, rz = 88, edge = 8 },
		{ slot = "field", x = 0, z = 230, rx = 330, rz = 95, edge = 8 },
		{ slot = "lakebed", below = -3.4 },
	},
} :: Kit.TerrainSpec

Plan.PATHS = {
	-- the village
	{ name = "Main", width = 10, points = { v2(0, 78), v2(4, 54), v2(10, 30), v2(12, 0), v2(13.4, -24), v2(15, -49) } },
	{ name = "KioskArm", width = 8, points = { v2(5, 52), v2(28, 52) } },
	{ name = "PadArm", width = 8, points = { v2(0, 72), v2(-24, 62), v2(-42, 37) } },
	{ name = "PondArm", width = 8, points = { v2(12, 4), v2(27, -9), v2(41, -16) } },
	{ name = "BookArm", width = 6, stones = true, points = { v2(24, 59), v2(36, 63), v2(54, 52) } },
	{ name = "NookArm", width = 6, stones = true, points = { v2(12, -4), v2(-20, -22), v2(-57, -42) } },
	-- the round and its gates
	{
		name = "CandyLoop",
		width = 10,
		points = {
			v2(0, 150), v2(-55, 150), v2(-95, 165), v2(-128, 140), v2(-125, 95), v2(-108, 55), v2(-92, 10), v2(-99, -10),
			v2(-102, -45), v2(-112, -95), v2(-118, -128), v2(-104, -180), v2(-100, -190), v2(-52, -222), v2(-10, -222),
			v2(30, -214), v2(84, -162), v2(104, -118), v2(108, -60), v2(104, 0), v2(106, 55), v2(108, 100), v2(80, 140),
			v2(40, 152), v2(0, 150),
		},
	},
	{ name = "SouthGate", width = 10, points = { v2(0, 78), v2(3, 112), v2(0, 150) } },
	{ name = "WestGate", width = 8, points = { v2(-48, 37), v2(-66, 44), v2(-92, 10) } },
	{ name = "TreeRound", width = 8, points = { v2(15, -49), v2(44, -62), v2(46, -92), v2(12, -132), v2(-10, -212) } },
	{ name = "EastGate", width = 8, points = { v2(12, 4), v2(44, 8), v2(72, 4), v2(104, 0) } },
	{ name = "KioskGate", width = 8, points = { v2(48, 62), v2(80, 82), v2(108, 100) } },
	{
		name = "MushroomClimb",
		width = 8,
		points = {
			v2(-92, 10), v2(-134, 10), v2(-150, 30), v2(-160, 50), v2(-223, 18), v2(-258, -4), v2(-258, -34), v2(-246, -50),
			v2(-222, -10), v2(-204, -8),
		},
	},
	{ name = "FallsClimb", width = 8, points = { v2(-10, -222), v2(30, -238), v2(130, -246), v2(170, -232), v2(196, -192) } },
	{ name = "BeachPath", width = 6, points = { v2(104, -118), v2(130, -150), v2(172, -160) } },
	{ name = "PinwheelArm", width = 8, points = { v2(-95, 165), v2(-106, 196) } },
	{
		name = "FieldLane",
		width = 8,
		points = { v2(0, 150), v2(20, 190), v2(70, 170), v2(150, 165), v2(215, 160), v2(255, 120), v2(150, 112), v2(108, 100) },
	},
	{
		name = "SouthLane",
		width = 6,
		points = { v2(-106, 196), v2(-90, 216), v2(-92, 244), v2(-60, 262), v2(25, 240), v2(62, 215), v2(70, 170) },
	},
	{
		name = "ForestLane",
		width = 6,
		points = { v2(-104, -180), v2(-190, -180), v2(-195, -232), v2(-130, -248), v2(-100, -190) },
	},
	{ name = "WestTrail", width = 6, stones = true, points = { v2(-128, 140), v2(-200, 125), v2(-262, 100), v2(-272, 62) } },
	{ name = "NorthWestTrail", width = 6, stones = true, points = { v2(-190, -180), v2(-238, -160), v2(-262, -150), v2(-268, -95) } },
	{ name = "FallsRim", width = 6, stones = true, points = { v2(170, -232), v2(262, -236), v2(282, -222) } },
} :: { Kit.Path }

-- New catch spots; the two old ones stay in pompom_meadow.
Plan.SPOTS = {
	{
		id = "meadow_pinwheel", name = "Pinwheel Field", x = -120, y = 6, z = 215, radius = 16,
		anchorY = 6.4, anchorYaw = -36, sign = { x = -117, y = 6, z = 196, yaw = -90 }, accent = C.lilac,
	},
	{
		id = "meadow_mushroom", name = "Mushroom Ring", x = -190, y = 34, z = -10, radius = 14,
		anchorY = 34.4, anchorYaw = 100, sign = { x = -207, y = 34, z = 2, yaw = 32 }, accent = C.raspberry,
	},
	{
		id = "meadow_crown", name = "Crown Nest", x = 16, y = 72, z = -66, radius = 12, hidden = true,
		anchorY = 72.4, anchorYaw = 18, sign = { x = 7, y = 72, z = -77, yaw = 9 }, accent = C.pink,
	},
	{
		id = "meadow_grotto", name = "Bubble Grotto", x = 205, y = -2, z = -212, radius = 14, hidden = true,
		anchorY = -1.6, anchorYaw = 180, sign = { x = 215, y = -2, z = -197, yaw = 138 }, accent = C.violet,
	},
} :: { Kit.SpotSpec }

export type Place = { id: string, x: number, y: number, z: number, yaw: number }
local function place(id: string, x: number, y: number, z: number, yaw: number?): Place
	return { id = id, x = x, y = y, z = z, yaw = yaw or 0 }
end

Plan.BOTS = {
	place("PipBot_Bloom", -88, 2.5, 196, 50),
	place("PipBot_Spore", -214, 34, 6, -36),
	place("PipBot_Splash", 160, 0, -146, -18),
}

-- yaw 0 = to be decided when they are built
Plan.RESIDENTS = {
	place("dot", -34, 0, 58, -170),
	place("fluff", -78, 0, 176, -150),
	place("puddle", 204, 3, -10, 60),
	place("knit", -36, 20, -234, -140),
	place("blink", -212, 54, -50, 30),
	place("echo", 184, -2, -204, -120),
}

-- Mushrooms and flowers that throw the player to `to`. `size` = diameter of the cap.
export type Launch = { id: string, from: Vector3, to: Vector3, arc: number, size: number }
Plan.LAUNCHES = {
	{ id = "BM-01", from = v3(-110, 0, -24), to = v3(-128, 10, -52), arc = 9, size = 8 },
	{ id = "BM-02", from = v3(-172, 22, -66), to = v3(-186, 34, -42), arc = 9, size = 7 },
	{ id = "BM-03", from = v3(-178, 34, -34), to = v3(-196, 54, -40), arc = 9, size = 7 },
	{ id = "BM-04", from = v3(-36, 20, -205), to = v3(-34, 34, -182), arc = 9, size = 7 },
	{ id = "BM-05", from = v3(-10, 42, -148), to = v3(2, 62, -116), arc = 9, size = 5 },
	{ id = "BM-06", from = v3(-70, 10, -180), to = v3(-50, 20, -218), arc = 10, size = 7 },
	{ id = "BM-07", from = v3(250, 0, 150), to = v3(222, 9.5, 195), arc = 12, size = 8 },
	{ id = "BM-08", from = v3(76, -2, 192), to = v3(88, -3, 203), arc = 12, size = 7 },
	{ id = "PC-01", from = v3(122, 0, 132), to = v3(222, 3, -8), arc = 40, size = 7 },
	{ id = "LP-01", from = v3(126, -6, -48), to = v3(146, -6, -56), arc = 5, size = 7 },
	{ id = "LP-02", from = v3(146, -6, -56), to = v3(166, -6, -54), arc = 5, size = 7 },
	{ id = "LP-03", from = v3(166, -6, -54), to = v3(184, -6, -44), arc = 5, size = 7 },
	{ id = "LP-04", from = v3(184, -6, -44), to = v3(200, 3, -32), arc = 6, size = 7 },
} :: { Launch }

-- Bubble lifts: from the ground at `from` up to `height`, there a deck leads on to `to`.
export type Lift = { id: string, from: Vector3, to: Vector3, deck: boolean }
Plan.LIFTS = {
	{ id = "BL-01", from = v3(252, 0, -172), to = v3(252, 36, -192), deck = true },
	{ id = "BL-02", from = v3(222, -2, -224), to = v3(232, 36, -220), deck = false },
	{ id = "BL-03", from = v3(34, 0.8, -92), to = v3(24, 72, -78), deck = true },
	{ id = "BL-04", from = v3(-118, 0, -78), to = v3(-150, 22, -48), deck = true },
	{ id = "BL-05", from = v3(222, 3, -25), to = v3(222, 29, -34), deck = false },
} :: { Lift }

export type Slide = { id: string, points: { Vector3 }, width: number, lanes: number, color: Color3 }
Plan.SLIDES = {
	{
		id = "SL-01", width = 6, lanes = 2, color = C.pink,
		points = { v3(-187, 54, -46), v3(-162, 43, -53), v3(-140, 31, -56), v3(-106, 15, -64), v3(-76, 1.5, -68) },
	},
	{
		id = "SL-02", width = 7, lanes = 1, color = C.water,
		points = { v3(136, 41, -212), v3(125, 36, -194), v3(116, 28, -174), v3(112, 14, -148), v3(114, 1, -122) },
	},
	{
		id = "SL-03", width = 6, lanes = 1, color = C.lilac,
		points = { v3(206, 22, 214), v3(188, 15, 213), v3(168, 9, 212), v3(150, 4, 210), v3(130, -2, 206) },
	},
} :: { Slide }

Plan.ZIP = { v3(31, 78, -60), v3(75, 60, -55), v3(120, 46, -49), v3(165, 28, -43), v3(208, 9, -36) }

Plan.DECKS = { -- platforms of the walk in the crowns: centre, top, diameter
	{ at = v3(-34, 34, -182), diameter = 14 },
	{ at = v3(-14, 42, -152), diameter = 14 },
	{ at = v3(2, 62, -116), diameter = 16 },
}
Plan.NEST = { at = v3(16, 72, -66), diameter = 30 }

-- Things that answer (blueprint 5.7) and the other small goals: id, place, rough size of the placeholder.
export type Small = { id: string, x: number, z: number, size: Vector3, color: Color3 }
local function small(id: string, x: number, z: number, sx: number, sy: number, color: Color3): Small
	return { id = id, x = x, z = z, size = v3(sx, sy, sx), color = color }
end
Plan.SMALL = {
	small("TickleFlowers", 136, 184, 8, 12, C.pink),
	small("BellFlowers", -70, 132, 7, 8, C.lilac),
	small("DrumCaps", -140, 34, 9, 4, C.raspberry),
	small("PondPads", 74, -12, 4, 1, C.water),
	small("BigPinwheels", 50, 262, 5, 16, C.white),
	small("RainbowTree", 46, -184, 9, 16, C.pink),
	small("BubbleBath", -252, 122, 11, 5, C.pearl),
	small("EchoShell", 270, 110, 7, 8, C.cream),
	small("FluffTrees", -160, -222, 9, 18, C.berry),
	small("GiggleBushes", 74, -124, 7, 5, C.forest),
	small("WindHarp", -262, 262, 6, 13, C.lilac),
	small("HumLog", 62, -276, 10, 6, C.bark),
	small("MossBeds", -258, -258, 10, 3, C.forest),
	small("KitePole", 132, 282, 2, 20, C.cream),
	small("PetalGate", -190, 284, 10, 14, C.pink),
	small("SnailRace", -165, 118, 8, 4, C.lilac),
	small("ReedMaze", 180, 90, 14, 7, C.forest),
	small("RaftDuck", 160, 70, 4, 4, C.cream),
	small("SwingTwo", -150, -262, 8, 20, C.bark),
	small("BenchClouds", -60, 286, 6, 3, C.cream),
	small("BenchHill", 284, 206, 6, 3, C.cream),
	small("Hammock", -250, -136, 7, 4, C.pink),
	small("TelescopeWest", -282, -40, 3, 6, C.violet),
	small("TelescopeNorth", 282, -222, 3, 6, C.violet),
	small("Picnic", 34, 262, 10, 1.5, C.pink),
} :: { Small }

Plan.MAZE = { x = 110, z = 205, height = 7, thickness = 2.4, gap = 26, rings = {
	{ radius = 10, openings = { 180 } },
	{ radius = 18, openings = { 270 } },
	{ radius = 26, openings = { 0 } },
} } -- openings as compass degrees: 0 north, 90 east

-- No trees higher than 8 studs within 8 studs of these lines: from there the great tree has to be seen.
Plan.SIGHT = {
	target = v2(16, -66),
	reach = 140,
	halfWidth = 8,
	from = { v2(-45, -215), v2(-190, -200), v2(-120, 240), v2(215, 235) },
}

-- Everything the edges need to look far away.
Plan.FAR_HILLS = {
	{ x = -640, y = -110, z = -640, diameter = 500 },
	{ x = -180, y = -100, z = -830, diameter = 480 },
	{ x = -830, y = -105, z = 80, diameter = 500 },
	{ x = -520, y = -100, z = 640, diameter = 460 },
	{ x = 300, y = -100, z = 720, diameter = 460 },
} :: { Kit.Silhouette }
Plan.FAR_SEA = { x1 = 300, x2 = 760, z1 = -420, z2 = 420, top = -6.2 }
Plan.FAR_COAST = { -- at the far side of the sea, two on each end hide where it stops
	{ x = 790, y = -70, z = -250, diameter = 260 },
	{ x = 830, y = -80, z = -60, diameter = 300 },
	{ x = 800, y = -75, z = 130, diameter = 250 },
	{ x = 820, y = -80, z = 300, diameter = 280 },
	{ x = 560, y = -130, z = -500, diameter = 380 },
	{ x = 760, y = -110, z = -440, diameter = 340 },
	{ x = 560, y = -130, z = 510, diameter = 380 },
	{ x = 760, y = -110, z = 450, diameter = 340 },
} :: { Kit.Silhouette }
Plan.CLOUDS = {
	{ x = 380, y = -24, z = -330 }, { x = 470, y = -24, z = -270 }, { x = 210, y = -30, z = -400 }, { x = 60, y = -24, z = -470 },
	{ x = -300, y = -24, z = -440 }, { x = -430, y = -24, z = -260 }, { x = -390, y = -30, z = -80 }, { x = -400, y = -26, z = 30 },
	{ x = -460, y = -24, z = 210 }, { x = -330, y = -24, z = 420 }, { x = -110, y = -30, z = 400 }, { x = -20, y = -26, z = 450 },
	{ x = 130, y = -24, z = 460 }, { x = 420, y = -24, z = 370 },
} :: { Kit.Cloud }

return table.freeze(Plan)
