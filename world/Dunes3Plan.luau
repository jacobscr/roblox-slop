--!strict
-- Pink Dunes, the big blueprint: the numbers of docs/welt/pompom_dunes_fassung3.md. Data only.
-- Local studs around the site origin (3000, 0, 0), north = -Z, y = 0 is the village plaza. Yaw in degrees, front is -Z.
-- Checked by tools/dunes3_check.py, which reads this file. Never built and never seen in Studio.
--
-- SHAPES: how the height of a point (x, z) comes about. Start with 0, go through the list, each shape changes `h`.
-- Terms: smooth(a, b, v) = t*t*(3-2t) with t = clamp((v-a)/(b-a), 0, 1).
--        out = (sqrt(((x-X)/rx)^2 + ((z-Z)/rz)^2) - 1) * min(rx, rz), roughly the studs outside an ellipse.
--        For lines of points v3(x, y, z): d = distance to the nearest point of the line, line = its height there,
--        run = studs from the start of the line to there.
-- mound, plateau   exactly as in Kit.heightAt.
-- swell            rows of dunes. u = studs along `yaw` (0 = +X, 90 = +Z), v = across it.
--                  phase = fraction of (u + bend * sin(v / (0.9*length))) / length
--                  wave = (1 - cos(pi*phase/skew)) / 2 while phase < skew, then (1 + cos(pi*(phase-skew)/(1-skew))) / 2
--                  h += height * wave * (1 - smooth(0, edge, out)). skew 0.66 = long climb, short drop, like real dunes.
-- ridge            a dune with a sharp crest along `points`. reach = `south` on the right hand side of the line
--                  (direction of the points), `north` on the left. If d < reach and line > h:
--                  h += (line - h) * (1 - d/reach)^bend
-- terrace          a stepped mesa. lobe = 1 + depth * sin(lobes * atan2(z-Z, x-X) + rad(turn)).
--                  For each step: out as above, but with the root divided by lobe; h += (top - h) * (1 - smooth(0, edge, out))
-- canyon           only digs: skipped where line >= h. half = width/2 + wave * sin(run/11), t = clamp((d-half)/wall, 0, 1),
--                  rise = smooth(0, 1, t), or with ledge = smooth(0, 0.35, t)/2 + smooth(0.65, 1, t)/2 (a shelf half way up)
--                  h = line + (h - line) * rise
-- basin            a crater with a raised rim. e = distance to the middle - radius. e < edge: h = floor + (rim-floor) * smooth(0, edge, e)
--                  else h += (rim - h) * (1 - smooth(0, skirt, e - edge))
-- road             a level bed along `points`. h += (line - h) * (1 - smooth(width/2, width/2 + shoulder, d))
-- Kit.heightAt knows only mound, plateau and ramp today, the other six have to be added there.

local rgb = Color3.fromRGB
local v2, v3 = Vector2.new, Vector3.new

export type Shape =
	{ kind: "mound", x: number, z: number, rx: number, rz: number, height: number }
	| { kind: "plateau", x: number, z: number, rx: number, rz: number, edge: number, top: number }
	| { kind: "swell", x: number, z: number, rx: number, rz: number, edge: number, yaw: number, length: number, height: number, skew: number, bend: number }
	| { kind: "ridge", points: { Vector3 }, south: number, north: number, bend: number }
	| { kind: "terrace", x: number, z: number, edge: number, lobes: number, depth: number, turn: number, steps: { { rx: number, rz: number, top: number } } }
	| { kind: "canyon", points: { Vector3 }, width: number, wall: number, wave: number, ledge: boolean }
	| { kind: "basin", x: number, z: number, radius: number, edge: number, skirt: number, floor: number, rim: number }
	| { kind: "road", points: { Vector3 }, width: number, shoulder: number }

local Plan = {}

-- Terrain box: x and z -360..360, y -72..132. The cloud floor lies at DISC_Y.
Plan.DISC_Y = -64
Plan.HALF = 360
Plan.TOP = 132

Plan.COLORS = {
	sand = rgb(247, 178, 198),
	sandShade = rgb(224, 134, 164),
	sandPale = rgb(255, 214, 214), -- crests
	path = rgb(255, 228, 214),
	rockLight = rgb(255, 206, 196),
	rockDark = rgb(206, 112, 142),
	ribbon = rgb(240, 146, 128), -- stripes of the canyon: rockLight, ribbon, cream, rockDark, lilac
	lilac = rgb(190, 150, 255),
	cream = rgb(255, 240, 222),
	peach = rgb(255, 190, 140),
	candy = rgb(236, 120, 190), -- crystals, half transparent
	candyBlue = rgb(140, 206, 255),
	cactus = rgb(92, 206, 160),
	cactusDark = rgb(56, 160, 140),
	blossom = rgb(255, 138, 128),
	oasis = rgb(92, 206, 160),
	water = rgb(96, 214, 224),
	mirror = rgb(214, 226, 246),
	bone = rgb(255, 246, 226),
	porcelain = rgb(250, 244, 255),
	glaze = rgb(120, 150, 230), -- pattern of the teapot
	trunk = rgb(186, 116, 126),
	lamp = rgb(130, 236, 220),
	nightSand = rgb(150, 190, 255), -- glowing ripples after dark
	gold = rgb(255, 214, 90), -- only what can be used
	goldBase = rgb(74, 62, 112),
}
local C = Plan.COLORS

-- The only even place that may be larger than 50 x 50 studs, besides water.
Plan.PLAZA = { x = -46, z = 62, rx = 58, rz = 30, top = 0 }

-- Every side runs from its point to the next one. top = what the ground gains outside, as in Kit.
Plan.BORDER = {
	{ x = -290, z = -270, kind = "DuneCrest", top = 14 },
	{ x = -170, z = -300, kind = "SandFall", top = -30 },
	{ x = -20, z = -302, kind = "SandFall", top = -30 },
	{ x = 90, z = -296, kind = "SandFall", top = -26 },
	{ x = 160, z = -282, kind = "MesaWall", top = 22 },
	{ x = 272, z = -278, kind = "MesaWall", top = 22 },
	{ x = 304, z = -190, kind = "MesaWall", top = 18 },
	{ x = 300, z = -70, kind = "MesaWall", top = 16 },
	{ x = 304, z = 60, kind = "MesaWall", top = 16 },
	{ x = 300, z = 150, kind = "DuneCrest", top = 16 },
	{ x = 290, z = 285, kind = "DuneCrest", top = 16 },
	{ x = 175, z = 302, kind = "CloudSea", top = -28 },
	{ x = 40, z = 304, kind = "CloudSea", top = -28 },
	{ x = -60, z = 300, kind = "DuneCrest", top = 14 },
	{ x = -180, z = 296, kind = "DuneCrest", top = 16 },
	{ x = -290, z = 280, kind = "CactusWall", top = 14 },
	{ x = -304, z = 150, kind = "CactusWall", top = 14 },
	{ x = -300, z = 20, kind = "CloudSea", top = -40 },
	{ x = -304, z = -110, kind = "DuneCrest", top = 14 },
}

-- In this order.
Plan.SHAPES = {
	-- 1. The sand sea
	{ kind = "swell", x = -40, z = 20, rx = 300, rz = 330, edge = 60, yaw = 65, length = 62, height = 11, skew = 0.66, bend = 12 },
	{ kind = "swell", x = 60, z = 240, rx = 300, rz = 110, edge = 50, yaw = 20, length = 54, height = 9, skew = 0.66, bend = 9 },
	-- 2. Big Sister, the great crescent dune
	{
		kind = "ridge", south = 150, north = 72, bend = 1.25,
		points = {
			v3(-296, 34, -110), v3(-262, 66, -172), v3(-215, 96, -215), v3(-150, 114, -238), v3(-70, 118, -236),
			v3(0, 88, -262), v3(66, 44, -290),
		},
	},
	-- 3. Rock Candy City, first a shoulder that fills the corner behind it
	{ kind = "mound", x = 300, z = -262, rx = 74, rz = 96, height = 30 },
	{
		kind = "terrace", x = 195, z = -195, edge = 9, lobes = 7, depth = 0.05, turn = 20,
		steps = { { rx = 100, rz = 92, top = 30 }, { rx = 72, rz = 66, top = 56 }, { rx = 36, rz = 32, top = 84 } },
	},
	-- 4. The badlands around Ribbon Canyon
	{
		kind = "terrace", x = 196, z = 30, edge = 14, lobes = 9, depth = 0.05, turn = 0,
		steps = { { rx = 108, rz = 106, top = 18 }, { rx = 88, rz = 84, top = 34 } },
	},
	{ kind = "swell", x = 196, z = 30, rx = 100, rz = 98, edge = 14, yaw = 110, length = 44, height = 9, skew = 0.6, bend = 8 },
	-- 5. Huggy Cactus Woods
	{ kind = "mound", x = -230, z = 45, rx = 78, rz = 84, height = 24 },
	{
		kind = "terrace", x = -240, z = 200, edge = 10, lobes = 5, depth = 0.07, turn = 35,
		steps = { { rx = 54, rz = 60, top = 26 }, { rx = 35, rz = 38, top = 46 }, { rx = 18, rz = 19, top = 64 } },
	},
	-- 6. The south sinks to the Mirror Flats, a heart when seen from the air
	{ kind = "plateau", x = 120, z = 226, rx = 128, rz = 62, edge = 46, top = -16 },
	{ kind = "plateau", x = 82, z = 210, rx = 38, rz = 30, edge = 10, top = -31 },
	{ kind = "plateau", x = 146, z = 210, rx = 38, rz = 30, edge = 10, top = -31 },
	{ kind = "plateau", x = 114, z = 234, rx = 50, rz = 24, edge = 10, top = -31 },
	{ kind = "plateau", x = 114, z = 258, rx = 24, rz = 24, edge = 10, top = -31 },
	{ kind = "mound", x = 246, z = 232, rx = 60, rz = 60, height = 22 },
	-- 7. Ribbon Canyon, Prickle Gulch, the gully of the oasis brook, the way out to the clouds
	{
		kind = "canyon", width = 18, wall = 20, wave = 3, ledge = true,
		points = {
			v3(180, -8, -82), v3(150, -13, -66), v3(170, -18, -25), v3(215, -22, 10), v3(205, -25, 60), v3(160, -28, 95),
			v3(148, -31, 140), v3(146, -31, 190),
		},
	},
	{
		kind = "canyon", width = 14, wall = 16, wave = 2, ledge = false,
		points = { v3(-196, -8, 128), v3(-150, -9, 152), v3(-100, -12, 160), v3(-40, -16, 178), v3(20, -22, 192), v3(50, -31, 205) },
	},
	{ kind = "canyon", width = 8, wall = 14, wave = 1, ledge = false, points = { v3(8, -4, 24), v3(48, -8, 70), v3(64, -14, 110), v3(80, -31, 185) } },
	{ kind = "canyon", width = 14, wall = 18, wave = 1, ledge = false, points = { v3(114, -31, 270), v3(110, -34, 306) } },
	-- 8. The places of the small draft, heights unchanged
	{ kind = "plateau", x = -46, z = 62, rx = 58, rz = 30, edge = 12, top = 0 },
	{ kind = "basin", x = -6, z = 8, radius = 24, edge = 12, skirt = 16, floor = -3, rim = 5 },
	{ kind = "plateau", x = -6, z = 8, rx = 11, rz = 11, edge = 4, top = -5 },
	{ kind = "plateau", x = 76, z = 18, rx = 22, rz = 22, edge = 8, top = 8 },
	{ kind = "plateau", x = 40, z = -66, rx = 26, rz = 26, edge = 26, top = 14 },
	-- 9. Stands for landmarks, spots and a way into the Root Cellar
	{ kind = "plateau", x = -150, z = -158, rx = 18, rz = 12, edge = 8, top = 44 },
	{ kind = "plateau", x = -118, z = -122, rx = 19, rz = 19, edge = 12, top = 22 },
	{ kind = "plateau", x = -192, z = 72, rx = 18, rz = 18, edge = 8, top = 22 },
	{ kind = "plateau", x = -232, z = 52, rx = 16, rz = 16, edge = 10, top = 27 },
	{ kind = "basin", x = -196, z = -30, radius = 12, edge = 10, skirt = 10, floor = 8, rim = 10 },
	{ kind = "plateau", x = 208, z = 140, rx = 14, rz = 12, edge = 8, top = 12 },
	{ kind = "plateau", x = 235, z = 218, rx = 24, rz = 24, edge = 14, top = 2 },
	{ kind = "plateau", x = -86, z = -229, rx = 26, rz = 9, edge = 8, top = 112 },
	-- 10. Roads: the Sugar Loop in three pieces, then the climbs, the southern trails and the village arms
	{
		kind = "road", width = 12, shoulder = 9,
		points = {
			v3(-40, 1, 100), v3(-105, 5, 112), v3(-150, 11, 90), v3(-162, 16, 35), v3(-152, 15, -25), v3(-125, 15, -78),
			v3(-62, 17, -92), v3(0, 17, -114), v3(58, 17, -128), v3(108, 19, -108), v3(122, 28, -62), v3(133, 32, -36),
		},
	},
	{
		kind = "road", width = 12, shoulder = 9,
		points = { v3(187, 32, -60), v3(232, 38, -45), v3(264, 40, 10), v3(262, 34, 70), v3(228, 20, 112), v3(184, 12, 124) },
	},
	{ kind = "road", width = 12, shoulder = 9, points = { v3(126, 12, 111), v3(90, 1, 134), v3(45, -5, 146), v3(5, -3, 128), v3(-40, 1, 100) } },
	{
		kind = "road", width = 8, shoulder = 7,
		points = {
			v3(-125, 15, -78), v3(-190, 30, -82), v3(-242, 50, -118), v3(-226, 74, -172), v3(-196, 94, -214), v3(-150, 111, -234),
			v3(-70, 115, -233), v3(0, 88, -258), v3(48, 62, -226), v3(72, 38, -178), v3(58, 17, -128),
		},
	},
	{
		kind = "road", width = 8, shoulder = 6,
		points = {
			v3(108, 19, -108), v3(110, 28, -150), v3(110, 31, -192), v3(124, 42, -240), v3(160, 55, -262), v3(200, 57, -248),
			v3(240, 58, -232), v3(257, 63, -200), v3(240, 74, -168), v3(212, 84, -180), v3(200, 84, -190),
		},
	},
	{
		kind = "road", width = 8, shoulder = 7,
		points = {
			v3(-162, 16, 35), v3(-192, 22, 50), v3(-225, 27, 84), v3(-262, 27, 124), v3(-280, 28, 170), v3(-276, 30, 222),
			v3(-240, 38, 242), v3(-206, 46, 216), v3(-214, 52, 186), v3(-240, 63, 188),
		},
	},
	{
		kind = "road", width = 8, shoulder = 7,
		points = {
			v3(-206, 46, 216), v3(-172, 26, 226), v3(-120, 6, 210), v3(-70, 0, 218), v3(-14, -6, 226), v3(28, -18, 252), v3(66, -24, 282),
		},
	},
	{
		kind = "road", width = 8, shoulder = 7,
		points = { v3(228, 20, 112), v3(262, 6, 150), v3(276, -6, 200), v3(262, -14, 252), v3(210, -20, 270), v3(158, -25, 282) },
	},
	{ kind = "road", width = 8, shoulder = 6, points = { v3(-24, -3, 24), v3(-44, 0, 48) } },
	{ kind = "road", width = 8, shoulder = 6, points = { v3(-42, 0, 46), v3(-10, 1, 42), v3(30, 4, 25), v3(60, 8, 20), v3(92, 9, 24), v3(122, 14, 30) } },
	{
		kind = "road", width = 8, shoulder = 6,
		points = { v3(16, 0, 20), v3(28, 6, -14), v3(36, 14, -46), v3(40, 14, -66), v3(46, 14, -88), v3(58, 17, -128) },
	},
	{ kind = "road", width = 8, shoulder = 6, points = { v3(-88, 0, 46), v3(-112, 1, 42), v3(-138, 9, 38), v3(-162, 16, 35) } },
	{ kind = "road", width = 10, shoulder = 6, points = { v3(-28, 0, 72), v3(-40, 1, 100) } },
	-- 11. Landing pads
	{ kind = "plateau", x = -88, z = 46, rx = 16, rz = 16, edge = 8, top = 0 },
	{ kind = "plateau", x = 262, z = -84, rx = 16, rz = 16, edge = 10, top = 36 },
	{ kind = "plateau", x = -170, z = -58, rx = 16, rz = 16, edge = 10, top = 24 },
	{ kind = "plateau", x = -30, z = 262, rx = 16, rz = 16, edge = 10, top = -4 },
} :: { Shape }

-- Districts -------------------------------------------------------------------
Plan.DISTRICTS = {
	{ id = "village", name = "Drift Village", x = -30, z = 25, accent = C.cream },
	{ id = "city", name = "Rock Candy City", x = 190, z = -190, accent = C.candy },
	{ id = "hum", name = "Big Sister Dune", x = -90, z = -190, accent = C.peach },
	{ id = "canyon", name = "Ribbon Canyon", x = 190, z = 25, accent = C.ribbon },
	{ id = "cactus", name = "Huggy Cactus Woods", x = -220, z = 95, accent = C.cactus },
	{ id = "flats", name = "Mirror Flats", x = 100, z = 220, accent = C.water },
}

-- `at` = ground in the middle. Height above that point. footprint = radius that touches the ground.
Plan.LANDMARK_SLOTS = {
	{ id = "WindRing", district = "village", main = true, at = v3(40, 14, -66), height = 96, footprint = 22, yaw = 144 },
	{ id = "RockCandyCrown", district = "city", at = v3(182, 84, -198), height = 72, footprint = 13, yaw = 0 },
	{ id = "DuneOrgan", district = "hum", at = v3(-150, 44, -158), height = 74, footprint = 12, yaw = 180 },
	{ id = "GrandpaNoodle", district = "canyon", at = v3(208, 12, 140), height = 80, footprint = 10, yaw = -70 },
	{ id = "BigHugs", district = "cactus", at = v3(-232, 27, 52), height = 88, footprint = 12, yaw = 100 },
	{ id = "TiltedTeapot", district = "flats", at = v3(235, 2, 218), height = 76, footprint = 24, yaw = -100 },
}

-- Three medium places per district, 10 to 35 studs high.
Plan.SET_PIECES = {
	{ id = "KioskBazaar", district = "village", at = v3(-28, 0, 58), height = 16, size = 26 },
	{ id = "LollipopOasis", district = "village", at = v3(-6, -5, 8), height = 30, size = 52 },
	{ id = "KiteWorkshop", district = "village", at = v3(-96, 0, 78), height = 22, size = 16 },
	{ id = "CrystalStairs", district = "city", at = v3(128, 30, -146), height = 28, size = 20 },
	{ id = "SyrupFalls", district = "city", at = v3(180, 30, -116), height = 92, size = 24 },
	{ id = "GumdropTerraces", district = "city", at = v3(268, 30, -236), height = 18, size = 28 },
	{ id = "SurfShack", district = "hum", at = v3(-64, 12, -106), height = 14, size = 16 },
	{ id = "HumStage", district = "hum", at = v3(-90, 35.7, -142), height = 12, size = 22 },
	{ id = "SummitSail", district = "hum", at = v3(-84, 113.3, -226), height = 26, size = 14 },
	{ id = "HoodooSweets", district = "canyon", at = v3(82, 8, 38), height = 30, size = 30 },
	{ id = "CandyStripeNarrows", district = "canyon", at = v3(214, -22.8, 24), height = 46, size = 30 },
	{ id = "DigSite", district = "canyon", at = v3(244, 26.6, 92), height = 14, size = 24 },
	{ id = "CactusLofts", district = "cactus", at = v3(-206, 18.9, 34), height = 34, size = 18 },
	{ id = "PrickleGulch", district = "cactus", at = v3(-150, -9, 152), height = 20, size = 40 },
	{ id = "NopalTerraces", district = "cactus", at = v3(-240, 64, 200), height = 24, size = 40 },
	{ id = "MusicBox", district = "flats", at = v3(60, -16, 262), height = 26, size = 20 },
	{ id = "JellyArches", district = "flats", at = v3(-24, -13.3, 206), height = 32, size = 36 },
	{ id = "SugarPier", district = "flats", at = v3(116, -30.9, 190), height = 12, size = 30 },
}

-- Under the ground ------------------------------------------------------------
-- Same fields as Kit.Cave. Heights are floors. Every cave has two ways out (`exits`, on the ground outside).
Plan.CAVES = {
	{ id = "EchoCave", district = "canyon", kind = "tunnel", width = 14, height = 14, points = { v3(120, 13.7, 30), v3(160, -4, 44), v3(203, -24, 47) }, exits = { v3(120, 13.7, 30), v3(203, -24.3, 47) } },
	{ id = "EchoCave", district = "canyon", kind = "dome", x = 160, z = 44, floor = -4, rx = 19, ry = 14, rz = 17 },
	{ id = "Geode", district = "city", kind = "dome", x = 185, z = -172, floor = 32, rx = 22, ry = 18, rz = 22 },
	{ id = "Geode", district = "city", kind = "tunnel", width = 12, height = 12, points = { v3(184, 30, -122), v3(184, 32, -156) }, exits = { v3(184, 30.4, -122) } },
	{ id = "Geode", district = "city", kind = "tunnel", width = 12, height = 12, points = { v3(170, 32, -180), v3(140, 32, -190), v3(111, 31.1, -190) }, exits = { v3(111, 30.9, -190) } },
	{ id = "Geode", district = "city", kind = "shaft", x = 199, z = -173, radius = 6, from = 32, to = 90 },
	{ id = "HumHall", district = "hum", kind = "tunnel", width = 14, height = 14, points = { v3(-112, 22.8, -142), v3(-112, 29, -200), v3(-112, 32, -285) }, exits = { v3(-112, 22.8, -142), v3(-112, 31.9, -285) } },
	{ id = "HumHall", district = "hum", kind = "dome", x = -112, z = -200, floor = 29, rx = 20, ry = 22, rz = 20 },
	{ id = "RootCellar", district = "cactus", kind = "dome", x = -222, z = 60, floor = 2, rx = 20, ry = 16, rz = 20 },
	{ id = "RootCellar", district = "cactus", kind = "tunnel", width = 12, height = 12, points = { v3(-222, 2, 60), v3(-208, -1, 92), v3(-197, -6.5, 118) }, exits = { v3(-197, -6.7, 118) } },
	{ id = "RootCellar", district = "cactus", kind = "tunnel", width = 12, height = 12, points = { v3(-222, 2, 60), v3(-206, 6, 14), v3(-197, 8, -22) }, exits = { v3(-197, 8, -22) } },
	{ id = "TeaRoom", district = "flats", kind = "dome", x = 235, z = 218, floor = -26, rx = 20, ry = 17, rz = 20 },
	{ id = "TeaRoom", district = "flats", kind = "tunnel", width = 12, height = 12, points = { v3(184, -30, 212), v3(212, -27, 216), v3(235, -26, 218) }, exits = { v3(184, -31, 212) } },
	{ id = "TeaRoom", district = "flats", kind = "shaft", x = 246, z = 224, radius = 6, from = -26, to = 20 },
}

-- Over the ground ---------------------------------------------------------------
-- Stone arches: middle of the opening on the ground, clear width, clear height, thickness. Yaw 0 = the hole looks to -Z.
Plan.ARCHES = {
	{ id = "CaramelGate", district = "village", at = v3(-148, 11.8, 62), yaw = 90, span = 22, height = 20, thick = 8 },
	{ id = "HeartWindow", district = "canyon", at = v3(170, -18.2, -20), yaw = 30, span = 18, height = 34, thick = 9 },
	{ id = "PretzelArch", district = "flats", at = v3(-34, -3.8, 220), yaw = 90, span = 20, height = 26, thick = 8 },
	{ id = "DonutArch", district = "flats", at = v3(8, -12.1, 238), yaw = 60, span = 18, height = 22, thick = 7 },
	{ id = "SugarDoor", district = "city", at = v3(110, 28, -150), yaw = 0, span = 18, height = 18, thick = 8 },
	{ id = "SunsetArch", district = "canyon", at = v3(264, 39, 20), yaw = 0, span = 20, height = 24, thick = 9 },
	{ id = "SummitKeyhole", district = "hum", at = v3(-24, 97.3, -249), yaw = 70, span = 14, height = 16, thick = 6 },
	{ id = "NoodleRibs", district = "canyon", at = v3(155, -29.5, 118), yaw = 0, span = 30, height = 58, thick = 4 },
}

-- Walkable spans. Paths use their height. `sag` = studs the middle hangs lower (negative = arches up).
Plan.BRIDGES = {
	{ id = "CaramelSpan", district = "canyon", look = "stone", from = v3(131, 31.6, -36), to = v3(189, 32.4, -60), width = 14, sag = -3 },
	{ id = "NoodleSpine", district = "canyon", look = "fossil", from = v3(186, 12, 124), to = v3(124, 11.4, 111), width = 14, sag = -4 },
	{ id = "HighLine", district = "canyon", look = "rope", from = v3(179, 34.5, 22), to = v3(248, 39, -1), width = 6, sag = 4 },
	{ id = "GulchHop", district = "cactus", look = "rope", from = v3(-128, 1.6, 134), to = v3(-132, 11.4, 180), width = 6, sag = 2 },
	{ id = "BranchWalkA", district = "cactus", look = "rope", from = v3(-228, 56, 44), to = v3(-206, 50, 34), width = 6, sag = 1 },
	{ id = "BranchWalkB", district = "cactus", look = "rope", from = v3(-206, 50, 34), to = v3(-192, 46, 66), width = 6, sag = 2 },
	{ id = "RibbonWalk", district = "city", look = "crystal", from = v3(160, 84, -178), to = v3(128, 70, -196), width = 6, sag = 1 },
	{ id = "OrganWalk", district = "hum", look = "rope", from = v3(-150, 84, -166), to = v3(-112, 84, -190), width = 6, sag = 2 },
}

-- Platforms that are not ground: centre of the top, diameter.
Plan.DECKS = {
	{ id = "HugShoulder", district = "cactus", at = v3(-232, 58, 46), diameter = 16 },
	{ id = "LoftDeck", district = "cactus", at = v3(-206, 50, 34), diameter = 14 },
	{ id = "RingNestDeck", district = "cactus", at = v3(-192, 46, 66), diameter = 14 },
	{ id = "HugHat", district = "cactus", at = v3(-232, 112, 52), diameter = 14 },
	{ id = "OrganBalcony", district = "hum", at = v3(-150, 84, -166), diameter = 14 },
	{ id = "RibbonDeck", district = "city", at = v3(128, 70, -196), diameter = 14 },
	{ id = "NoodleHead", district = "canyon", at = v3(196, 88, 136), diameter = 14 },
	{ id = "TeapotLid", district = "flats", at = v3(238, 62, 218), diameter = 18 },
	{ id = "SpoutLookout", district = "flats", at = v3(196, 46, 210), diameter = 10 },
	{ id = "PierEnd", district = "flats", at = v3(116, -27, 196), diameter = 16 },
}

-- `at` = middle of the walking surface; `depth` = how far the underside hangs down.
Plan.ISLANDS = {
	{ id = "MirageIsle", district = "flats", at = v3(114, 2, 226), radius = 17, depth = 14, when = "golden" },
	{ id = "KiteIsle", district = "hum", at = v3(-112, 118, -186), radius = 14, depth = 14, when = "always" },
	{ id = "SprinkleIsle", district = "canyon", at = v3(212, 72, 20), radius = 13, depth = 13, when = "always" },
	{ id = "CocoaIsle", district = "cactus", at = v3(-140, 66, 14), radius = 12, depth = 12, when = "always" },
	{ id = "RingletIsle", district = "city", at = v3(92, 74, -112), radius = 12, depth = 12, when = "always" },
}

-- Checked: three walking surfaces over each other, at least 10 studs of air between them.
Plan.STACKS = {
	{ id = "Narrows", at = v3(210, 0, 12), low = "ground", mid = "HighLine", high = "SprinkleIsle" },
	{ id = "Geode", at = v3(140, 0, -189), low = "Geode", mid = "ground", high = "RibbonWalk" },
	{ id = "HumHall", at = v3(-112, 0, -190), low = "HumHall", mid = "ground", high = "KiteIsle" },
	{ id = "BigHugs", at = v3(-229, 0, 48), low = "RootCellar", mid = "ground", high = "HugShoulder" },
	{ id = "Teapot", at = v3(236, 0, 218), low = "TeaRoom", mid = "ground", high = "TeapotLid" },
}

-- Water -------------------------------------------------------------------------
-- One system from the summit to the clouds. `top` = surface.
Plan.WATER = {
	{ id = "SummitSpring", kind = "pool", x = 180, z = -180, radius = 9, top = 84.3 },
	{ id = "SyrupFallsA", kind = "fall", x = 180, z = -160, width = 12, from = 84, to = 56 },
	{ id = "CityBrook", kind = "stream", width = 9, points = { v3(180, 56.2, -151), v3(180, 56.2, -133) } },
	{ id = "SyrupFallsB", kind = "fall", x = 180, z = -130, width = 14, from = 56, to = 30 },
	{ id = "SyrupFallsC", kind = "fall", x = 180, z = -106, width = 18, from = 30, to = -7 },
	{ id = "RibbonPool", kind = "pool", x = 179, z = -84, radius = 11, top = -7 },
	{ id = "RibbonStream", kind = "stream", width = 8, points = { v3(180, -7, -82), v3(150, -12, -66), v3(170, -17, -25), v3(215, -21, 10), v3(205, -24, 60), v3(160, -27, 95), v3(148, -30, 140), v3(146, -30, 182) } },
	{ id = "Oasis", kind = "pool", x = -6, z = 8, radius = 13, top = -3.6 },
	{ id = "OasisBrook", kind = "stream", width = 5, points = { v3(8, -3.6, 24), v3(48, -7.4, 70), v3(64, -13.4, 110), v3(80, -30, 185) } },
	{ id = "GulchTrickle", kind = "stream", width = 5, points = { v3(-196, -7.4, 128), v3(-150, -8.4, 152), v3(-100, -11.4, 160), v3(-40, -15.4, 178), v3(20, -21.4, 192), v3(50, -30, 205) } },
	{ id = "MirrorLake", kind = "lake", x = 114, z = 222, rx = 74, rz = 62, top = -30 },
	{ id = "CloudFalls", kind = "fall", x = 111, z = 300, width = 16, from = -30, to = -64 },
}
-- Where a road crosses a brook: a low bridge or a round pipe under the road.
Plan.FORDS = { v3(20, 3.1, 34), v3(73, -1.3, 140) }

-- Paths ---------------------------------------------------------------------------
-- All of them lie on "road" shapes or on BRIDGES.
Plan.PATHS = {
	{
		name = "SugarLoop", width = 10,
		points = {
			v2(-40, 100), v2(-105, 112), v2(-150, 90), v2(-162, 35), v2(-152, -25), v2(-125, -78), v2(-62, -92), v2(0, -114), v2(58, -128),
			v2(108, -108), v2(122, -62), v2(133, -36), v2(187, -60), v2(232, -45), v2(264, 10), v2(262, 70), v2(228, 112), v2(184, 124),
			v2(126, 111), v2(90, 134), v2(45, 146), v2(5, 128), v2(-40, 100),
		},
	},
	{ name = "SouthGate", width = 10, points = { v2(-28, 72), v2(-40, 100) } },
	{ name = "WestGate", width = 8, points = { v2(-88, 46), v2(-122, 40), v2(-162, 35) } },
	{ name = "Main", width = 8, points = { v2(-62, 74), v2(-44, 48), v2(-24, 24) } },
	{ name = "RocksRoad", width = 8, points = { v2(-42, 46), v2(-10, 42), v2(30, 25), v2(60, 20), v2(92, 24), v2(122, 30) } },
	{ name = "RingRoad", width = 8, points = { v2(16, 20), v2(28, -14), v2(36, -46), v2(40, -66), v2(46, -88), v2(58, -128) } },
	{
		name = "CrestWalk", width = 8,
		points = {
			v2(-125, -78), v2(-190, -82), v2(-242, -118), v2(-226, -172), v2(-196, -214), v2(-150, -234), v2(-70, -233), v2(0, -258),
			v2(48, -226), v2(72, -178), v2(58, -128),
		},
	},
	{
		name = "CandyStair", width = 8,
		points = {
			v2(108, -108), v2(110, -150), v2(110, -192), v2(124, -240), v2(160, -262), v2(200, -248), v2(240, -232), v2(257, -200),
			v2(240, -168), v2(212, -176), v2(200, -190),
		},
	},
	{ name = "CactusTrail", width = 8, points = { v2(-162, 35), v2(-192, 50), v2(-225, 84), v2(-262, 124), v2(-280, 170), v2(-276, 222), v2(-240, 242), v2(-206, 216), v2(-214, 186), v2(-240, 188) } },
	{ name = "SouthTrail", width = 8, points = { v2(-206, 216), v2(-172, 226), v2(-120, 210), v2(-70, 218), v2(-14, 226), v2(28, 252), v2(66, 282) } },
	{ name = "TeapotTrail", width = 8, points = { v2(228, 112), v2(262, 150), v2(276, 200), v2(262, 252), v2(210, 270), v2(158, 282) } },
	{ name = "CanyonFloor", width = 7, under = true, points = { v2(168, -76), v2(150, -66), v2(170, -25), v2(215, 10), v2(205, 60), v2(160, 95), v2(148, 140), v2(146, 176) } },
}

-- The Sugar Train drives the SugarLoop, 2.4 studs to the right of its middle.
Plan.TRAIN = {
	path = "SugarLoop", trains = 2, speed = 18, wait = 6,
	stops = {
		{ name = "Drift Village", district = "village", at = v3(-60, 2.2, 104) },
		{ name = "Cactus Woods", district = "cactus", at = v3(-160, 15.8, 20) },
		{ name = "Humming Dunes", district = "hum", at = v3(-100, 15.8, -84) },
		{ name = "Candy City", district = "city", at = v3(96, 18.5, -113) },
		{ name = "Canyon Rim", district = "canyon", at = v3(264, 37.8, 32) },
		{ name = "Mirror Flats", district = "flats", at = v3(100, 4, 128) },
	},
}

-- Arrivals ------------------------------------------------------------------------
-- `approach` = compass degrees from which the rocket comes in (0 = north, 90 = east), 25 degrees glide path.
Plan.LANDING_PADS = {
	{ id = "pad_village", name = "Village Pad", district = "village", at = v3(-88, 0, 46), radius = 15, approach = 160 },
	{ id = "pad_rim", name = "Canyon Rim Pad", district = "canyon", at = v3(262, 36, -84), radius = 15, approach = 90 },
	{ id = "pad_cactus", name = "Cactus Pad", district = "cactus", at = v3(-170, 24, -58), radius = 15, approach = 265 },
	{ id = "pad_flats", name = "Mirror Pad", district = "flats", at = v3(-30, -4, 262), radius = 15, approach = 150 },
}
Plan.CORE = {
	spawn = { x = -62, z = 74, yaw = -36 },
	rocket = { x = -88, z = 46, yaw = -117 },
	kiosk = { x = -28, z = 58, yaw = 106 },
	book = { x = -14, z = 71, yaw = 85 },
}
Plan.BOTS = {
	{ id = "PipBot_Hum", district = "hum", at = v3(-98, 22.1, -112), yaw = 160 },
	{ id = "PipBot_Prickle", district = "cactus", at = v3(-166, 14.3, 52), yaw = 90 },
	{ id = "PipBot_Sugar", district = "city", at = v3(124, 2.4, -118), yaw = -120 },
	{ id = "PipBot_Steep", district = "flats", at = v3(164, -23.5, 170), yaw = 0 },
}

-- Catch spots ----------------------------------------------------------------------
-- `y` = floor of the ring. Hidden ones: `exit` = where the player comes out, `inside` = studs from the ring to there.
Plan.CATCH_SPOTS = {
	{ id = "dunes_oasis", name = "Oasis", district = "village", x = -6, y = -3, z = 8, radius = 24, anchorY = -3.4, anchorYaw = 140, sign = { x = -11.8, z = 34.4, yaw = 128 }, accent = C.oasis },
	{ id = "dunes_rocks", name = "Wind Rocks", district = "canyon", x = 76, y = 8, z = 18, radius = 16, anchorY = 8.4, anchorYaw = 112, sign = { x = 60.8, z = 29.3, yaw = 82 }, accent = C.rockDark, mythic = "razkorn" },
	{ id = "dunes_song", name = "Singing Bowl", district = "hum", x = -118, y = 22, z = -122, radius = 16, anchorY = 22.4, anchorYaw = 180, sign = { x = -103, z = -110, yaw = 150 }, accent = C.peach },
	{ id = "dunes_cactus", name = "Huggy Ring", district = "cactus", x = -192, y = 22, z = 72, radius = 14, anchorY = 22.4, anchorYaw = 60, sign = { x = -180, z = 61, yaw = 40 }, accent = C.cactus },
	{ id = "dunes_geode", name = "Sugar Geode", district = "city", x = 185, y = 32, z = -172, radius = 14, anchorY = 32.4, anchorYaw = 180, sign = { x = 195, z = -159, yaw = 142 }, accent = C.candy, hidden = true, exit = v3(184, 30, -118), inside = 54 },
	{ id = "dunes_teapot", name = "Tea Room", district = "flats", x = 235, y = -26, z = 218, radius = 13, anchorY = -25.6, anchorYaw = -100, sign = { x = 222, z = 226, yaw = -60 }, accent = C.cream, hidden = true, exit = v3(184, -31, 212), inside = 51 },
}

-- Toys -------------------------------------------------------------------------------
Plan.TOYS = {
	surf = { -- a board lies ready at the first point; the way hugs the sand
		{ id = "SU-01", name = "Big Sister Run", points = { v3(-66, 112.3, -222), v3(-62, 86.8, -201), v3(-58, 69, -180), v3(-55, 48.5, -160), v3(-52, 37.8, -140), v3(-51, 29.8, -124), v3(-50, 14.1, -108) } },
		{ id = "SU-02", name = "Organ Swoop", points = { v3(-196, 92, -206), v3(-194, 73.5, -188), v3(-192, 57.8, -170), v3(-188, 47.2, -150), v3(-184, 29.4, -130), v3(-180, 23.8, -115), v3(-176, 19.1, -100) } },
		{ id = "SU-03", name = "Morning Side", points = { v3(4, 80.8, -246), v3(7, 67.8, -226), v3(10, 52.5, -206), v3(14, 40.9, -186), v3(18, 34.1, -166), v3(22, 23.4, -150), v3(26, 9.7, -134) } },
		{ id = "SU-04", name = "Cactus Tumble", points = { v3(-226, 63.3, 196), v3(-211, 51.1, 193), v3(-196, 26.6, 190), v3(-186, 21.1, 185), v3(-176, 15.6, 180), v3(-168, 14.8, 171), v3(-160, 3.4, 162) } },
	},
	slides = {
		{ id = "SL-01", name = "Syrup Chute", width = 7, points = { v3(212, 85, -166), v3(222, 72, -140), v3(228, 56, -116), v3(236, 45, -98), v3(246, 37.5, -88) } },
		{ id = "SL-02", name = "Spout Slide", width = 6, points = { v3(192, 45, 206), v3(172, 24, 200), v3(158, 2, 200), v3(148, -16, 204), v3(140, -28, 208) } },
	},
	bounce = { -- soft cacti: from, to, height of the arc
		{ id = "BC-01", from = v3(-150, 15, 6), to = v3(-140, 66, 14), arc = 14, size = 8 },
		{ id = "BC-02", from = v3(-206, 16.2, 26), to = v3(-206, 50, 34), arc = 9, size = 8 },
		{ id = "BC-03", from = v3(-232, 58, 40), to = v3(-232, 112, 46), arc = 12, size = 6 },
		{ id = "BC-04", from = v3(-262, 26.4, 148), to = v3(-254, 60.7, 182), arc = 12, size = 8 },
		{ id = "BC-05", from = v3(-50, 0, 34), to = v3(-24, -2.1, 32), arc = 10, size = 6 },
		{ id = "BC-06", from = v3(104, 38, 52), to = v3(140, 38, 62), arc = 14, size = 8 },
		{ id = "BC-07", from = v3(130, 30, -262), to = v3(156, 56, -238), arc = 12, size = 7 },
		{ id = "BC-08", from = v3(20, -16, 220), to = v3(-8, -15.1, 250), arc = 16, size = 8 },
		{ id = "BC-09", from = v3(-140, 20, -106), to = v3(-150, 44, -152), arc = 14, size = 8 },
	},
	lifts = { -- wind columns with paper pinwheels at the bottom
		{ id = "WL-01", from = v3(168, -9.6, -82), to = v3(172, 30, -118) },
		{ id = "WL-02", from = v3(199, 32, -173), to = v3(208, 84, -178) },
		{ id = "WL-03", from = v3(-126, 70.9, -186), to = v3(-112, 118, -186) },
		{ id = "WL-04", from = v3(196, -20.4, -2), to = v3(212, 72, 20) },
		{ id = "WL-05", from = v3(246, -26, 224), to = v3(240, 62, 220) },
		{ id = "WL-06", from = v3(-150, 44, -168), to = v3(-150, 84, -166) },
		{ id = "WL-07", from = v3(76, 17.8, -118), to = v3(92, 74, -112) },
		{ id = "WL-08", from = v3(212, 12, 146), to = v3(196, 88, 136) },
	},
	zips = {
		{ id = "ZL-01", name = "Kite Line", points = { v3(-112, 124, -174), v3(-60, 90, -90), v3(-20, 52, -10), v3(-14, 9, 48) } },
		{ id = "ZL-02", name = "Candy Line", points = { v3(212, 90, -164), v3(209, 84, -70), v3(212, 78, 12) } },
		{ id = "ZL-03", name = "Tea Line", points = { v3(214, 78, 30), v3(222, 72, 130), v3(236, 66, 208) } },
		{ id = "ZL-04", name = "Hat Line", points = { v3(-226, 116, 54), v3(-170, 84, 56), v3(-122, 40, 58), v3(-102, 8, 60) } },
	},
	whirls = { -- a friendly sand whirl, wanders on a small round, carries up and lets go gently
		{ id = "SW-01", at = v3(-30, 38.2, -150), wander = 18, up = 46 },
		{ id = "SW-02", at = v3(-70, 9.2, 190), wander = 14, up = 40 },
	},
	puffs = { -- tumble puffs: balls to run in or ride on, they roll along these ways
		{ id = "TP-01", points = { v3(-62, 15.5, -84), v3(0, 16, -106), v3(52, 16.3, -120) } },
		{ id = "TP-02", points = { v3(-172, 26, 226), v3(-120, 6, 210), v3(-70, 0, 218), v3(-14, -6, 226) } },
		{ id = "TP-03", points = { v3(262, 6, 150), v3(276, -6, 200), v3(262, -14, 252) } },
	},
	sails = { -- sail carts on the mirror, free to steer inside this ellipse
		{ id = "SC-01", at = v3(84, -30, 206), rx = 30, rz = 22 },
		{ id = "SC-02", at = v3(142, -30, 214), rx = 30, rz = 22 },
	},
}

-- Hideouts ------------------------------------------------------------------------------
-- reward: "capsule", "shards", "spot", "view"
Plan.HIDEOUTS = {
	{ id = "ShadeSail", district = "village", at = v3(-64, 0.7, -30), reward = "view" },
	{ id = "UnderTheKiosk", district = "village", at = v3(-14, 1.3, 92), reward = "shards" },
	{ id = "RingToe", district = "village", at = v3(66, 12.4, -84), reward = "capsule" },
	{ id = "BehindSyrup", district = "city", at = v3(196, 30, -122), reward = "shards" },
	{ id = "SugarGeode", district = "city", at = v3(185, 32, -172), reward = "spot" },
	{ id = "GumdropAttic", district = "city", at = v3(270, 30, -262), reward = "capsule" },
	{ id = "RibbonDeckNest", district = "city", at = v3(128, 70, -196), reward = "view" },
	{ id = "HumHallNiche", district = "hum", at = v3(-126, 29, -206), reward = "capsule" },
	{ id = "NorthWindow", district = "hum", at = v3(-112, 31.9, -285), reward = "view" },
	{ id = "SandCastleRoom", district = "hum", at = v3(16, 64.2, -278), reward = "shards" },
	{ id = "EchoPocket", district = "canyon", at = v3(160, -4, 56), reward = "shards" },
	{ id = "NoodleBelly", district = "canyon", at = v3(178, -19.7, 98), reward = "view" },
	{ id = "RimBurrow", district = "canyon", at = v3(286, 42.8, 48), reward = "capsule" },
	{ id = "RootCellar", district = "cactus", at = v3(-222, 2, 60), reward = "shards" },
	{ id = "HugHat", district = "cactus", at = v3(-232, 112, 52), reward = "view" },
	{ id = "GulchHammock", district = "cactus", at = v3(-172, -8.5, 140), reward = "shards" },
	{ id = "TeaRoom", district = "flats", at = v3(235, -26, 218), reward = "spot" },
	{ id = "MirageIsle", district = "flats", at = v3(114, 2, 226), reward = "capsule" },
	{ id = "MusicDrawer", district = "flats", at = v3(60, -21.5, 270), reward = "shards" },
}

-- Residents -------------------------------------------------------------------------------
-- stops: where, what they do there, when. They walk between them along the paths.
Plan.RESIDENT_ROUTES = {
	{ id = "mira_mint", name = "Mira Mint", district = "village", stops = { { at = v3(-44, 0, 66), act = "pour", when = "day" }, { at = v3(-24, -2.1, 32), act = "water", when = "day" }, { at = v3(-52, 0, 82), act = "nap", when = "night" } } },
	{ id = "wick", name = "Wick", district = "village", stops = { { at = v3(-72, 0, 58), act = "sweep", when = "day" }, { at = v3(-40, 1, 100), act = "light", when = "night" }, { at = v3(-105, 5, 112), act = "light", when = "night" } } },
	{ id = "kiki_kite", name = "Kiki Kite", district = "village", stops = { { at = v3(-90, 0, 80), act = "build", when = "day" }, { at = v3(-112, 6.5, 96), act = "fly", when = "day" }, { at = v3(-90, 0, 80), act = "nap", when = "night" } } },
	{ id = "bonbon", name = "Bonbon", district = "city", stops = { { at = v3(132, 30, -150), act = "polish", when = "day" }, { at = v3(110, 30, -178), act = "polish", when = "day" }, { at = v3(200, 84, -190), act = "stargaze", when = "night" } } },
	{ id = "captain_choo", name = "Captain Choo", district = "city", stops = { { at = v3(88, 18.1, -122), act = "wave", when = "day" }, { at = v3(102, 20, -116), act = "nap", when = "night" } } },
	{ id = "hum", name = "Hum", district = "hum", stops = { { at = v3(-104, 22, -134), act = "conduct", when = "day" }, { at = v3(-140, 44, -148), act = "hum", when = "night" } } },
	{ id = "shelly_shred", name = "Shelly Shred", district = "hum", stops = { { at = v3(-62, 12.1, -104), act = "wax", when = "day" }, { at = v3(-72, 114.3, -227), act = "surf", when = "day" }, { at = v3(-70, 10.9, -104), act = "nap", when = "night" } } },
	{ id = "old_pancake", name = "Old Pancake", district = "canyon", stops = { { at = v3(104, 34.3, 40), act = "stack", when = "day" }, { at = v3(98, 9.7, 20), act = "nap", when = "night" } } },
	{ id = "ribbon", name = "Ribbon", district = "canyon", stops = { { at = v3(206, -24.5, 52), act = "paint", when = "day" }, { at = v3(170, -18.1, -22), act = "paint", when = "day" }, { at = v3(232, 38.2, -38), act = "stargaze", when = "night" } } },
	{ id = "professor_dusty", name = "Professor Dusty", district = "canyon", stops = { { at = v3(236, 24.5, 96), act = "dig", when = "day" }, { at = v3(212, 17, 124), act = "measure", when = "day" }, { at = v3(240, 26.4, 90), act = "nap", when = "night" } } },
	{ id = "grandma_prickle", name = "Grandma Prickle", district = "cactus", stops = { { at = v3(-214, 25.1, 70), act = "knit", when = "day" }, { at = v3(-178, 22, 82), act = "water", when = "day" }, { at = v3(-222, 2, 60), act = "nap", when = "night" } } },
	{ id = "curly", name = "Curly", district = "cactus", stops = { { at = v3(-250, 35.7, 236), act = "try_house", when = "day" }, { at = v3(-190, 36.7, 220), act = "try_house", when = "day" }, { at = v3(-240, 63.6, 196), act = "stargaze", when = "night" } } },
	{ id = "lady_steep", name = "Lady Steep", district = "flats", stops = { { at = v3(164, -30.6, 182), act = "pour", when = "day" }, { at = v3(212, -11.1, 256), act = "dance", when = "day" }, { at = v3(232, -26, 212), act = "hum", when = "night" } } },
	{ id = "coco", name = "Coco", district = "flats", stops = { { at = v3(116, -27, 194), act = "nap", when = "day" }, { at = v3(52, -16.2, 258), act = "dance", when = "night" } } },
}

-- Scenes ---------------------------------------------------------------------------------------
-- day/night: kind of Logic/Choreo, number of aliens, species. Heights like in Config/Scenes.
Plan.SCENE_ANCHORS = {
	{ id = "village_teatime", district = "village", at = v3(-48, 0, 72), day = "queue 5 sandoo,palmoo", night = "sit 4 pebbo,fennip", prop = "tea cart 5x6x3" },
	{ id = "village_oasis_bath", district = "village", at = v3(2, -5, 0), day = "splash 5 palmoo,sandoo", night = "swim 4 melodune,pebbo", prop = "none, water 1.4 deep" },
	{ id = "village_kite_lesson", district = "village", at = v3(-110, 10.4, 88), day = "jump 5 breezlo,kitelo", night = "sit 4 breezlo,pebbo", prop = "kite rack" },
	{ id = "village_ring_waltz", district = "village", at = v3(18, 14, -72), day = "circle 6 breezlo,sandoo", night = "circle 5 pebbo,duskaboo", prop = "shell chime" },
	{ id = "village_sandcastle", district = "village", at = v3(22, 0, 58), day = "sit 5 sandoo,pebbo", night = "sit 5 sandoo,boldozy", prop = "sand castle 8 wide, 5 high" },
	{ id = "village_palm_nap", district = "village", at = v3(-52, 9.4, 0), day = "tag 4 fennip,sandoo", night = "sleep 5 palmoo,sandoo", prop = "hammock" },
	{ id = "city_crystal_choir", district = "city", at = v3(116, 29, -160), day = "stage 4 melodune,pebbo", night = "stage 5 melodune,breezlo", prop = "five ringing crystals" },
	{ id = "city_syrup_slide", district = "city", at = v3(196, 56, -142), day = "ride 5 sandoo,fennip", night = "sit 5 pebbo,palmoo", prop = "small slide" },
	{ id = "city_gumdrop_hop", district = "city", at = v3(264, 30, -244), day = "jump 5 pebbo,boldozy", night = "circle 5 pebbo,sandoo", prop = "five gumdrops" },
	{ id = "city_summit_wish", district = "city", at = v3(204, 84, -204), day = "circle 5 breezlo,kitelo", night = "sit 5 duskaboo,pebbo", prop = "wishing bowl" },
	{ id = "city_miners", district = "city", at = v3(142, 56, -222), day = "line 5 pebbo,boldozy", night = "sit 4 boldozy,pebbo", prop = "toy lorry" },
	{ id = "city_gate_guard", district = "city", at = v3(268, 30, -158), day = "hide 5 fennip,sandoo", night = "drift 4 breezlo,pebbo", prop = "four rocks" },
	{ id = "city_station_band", district = "city", at = v3(78, 0.1, -100), day = "stage 4 melodune,palmoo", night = "stage 4 melodune,pebbo", prop = "luggage of sugar cubes" },
	{ id = "hum_orchestra", district = "hum", at = v3(-88, 33.2, -136), day = "stage 5 melodune,sandoo", night = "stage 4 melodune,pebbo", prop = "shell stage" },
	{ id = "hum_board_school", district = "hum", at = v3(-52, 13.2, -108), day = "ride 5 sandoo,pebbo", night = "sit 4 sandoo,breezlo", prop = "board rack" },
	{ id = "hum_summit_flags", district = "hum", at = v3(-99, 113.4, -228), day = "circle 5 breezlo,kitelo", night = "sit 5 breezlo,duskaboo", prop = "flag pole" },
	{ id = "hum_sand_angels", district = "hum", at = v3(-8, 41.5, -174), day = "jump 5 pebbo,sandoo", night = "sleep 5 pebbo,sandoo", prop = "none" },
	{ id = "hum_west_race", district = "hum", at = v3(-208, 25.1, -120), day = "tag 5 breezlo,fennip", night = "sit 5 pebbo,breezlo", prop = "finish line" },
	{ id = "hum_ridge_picnic", district = "hum", at = v3(24, 43.9, -202), day = "sit 5 palmoo,sandoo", night = "drift 4 breezlo,pebbo", prop = "blanket" },
	{ id = "hum_pad_welcome", district = "hum", at = v3(-146, 15, -46), day = "line 5 sandoo,breezlo", night = "sit 5 pebbo,sandoo", prop = "welcome banner" },
	{ id = "canyon_paddle", district = "canyon", at = v3(178, -8, -90), day = "splash 5 palmoo,sandoo", night = "splash 4 pebbo,sandoo", prop = "none" },
	{ id = "canyon_echo_choir", district = "canyon", at = v3(160, -4, 40), day = "stage 4 melodune,breezlo", night = "stage 5 melodune,pebbo", prop = "sitting stones" },
	{ id = "canyon_boat_race", district = "canyon", at = v3(208, -23.8, 40), day = "race 4 sandoo,pebbo", night = "swim 4 sandoo,melodune", prop = "leaf boats" },
	{ id = "canyon_stackers", district = "canyon", at = v3(94, 8, 10), day = "sit 5 boldozy,pebbo", night = "sleep 5 boldozy,pebbo", prop = "stone tower" },
	{ id = "canyon_diggers", district = "canyon", at = v3(246, 28.6, 84), day = "line 5 boldozy,sandoo", night = "sit 5 boldozy,pebbo", prop = "wheelbarrow" },
	{ id = "canyon_rim_gazers", district = "canyon", at = v3(286, 18.4, -26), day = "sit 5 breezlo,kitelo", night = "sit 5 breezlo,duskaboo", prop = "bench" },
	{ id = "canyon_spine_parade", district = "canyon", at = v3(218, 34.4, 96), day = "line 6 sandoo,pebbo", night = "line 5 pebbo,breezlo", prop = "none" },
	{ id = "cactus_hug_circle", district = "cactus", at = v3(-216, 26.2, 42), day = "circle 6 palmoo,fennip", night = "sleep 5 palmoo,sandoo", prop = "none" },
	{ id = "cactus_juice_bar", district = "cactus", at = v3(-138, 1.5, 64), day = "queue 5 palmoo,sandoo", night = "sit 4 palmoo,pebbo", prop = "juice barrel" },
	{ id = "cactus_hide", district = "cactus", at = v3(-256, 14.6, 96), day = "hide 5 fennip,pebbo", night = "drift 5 breezlo,pebbo", prop = "four round cacti" },
	{ id = "cactus_trampoline", district = "cactus", at = v3(-284, 28.4, 196), day = "jump 5 sandoo,pebbo", night = "sit 5 sandoo,pebbo", prop = "four cushion cacti" },
	{ id = "cactus_gulch_rafts", district = "cactus", at = v3(-140, -9.6, 154), day = "race 4 pebbo,sandoo", night = "splash 4 pebbo,palmoo", prop = "petal rafts" },
	{ id = "cactus_blossom_party", district = "cactus", at = v3(-196, 9.7, 14), day = "circle 5 sandoo,palmoo", night = "circle 6 duskaboo,pebbo", prop = "flower lamp" },
	{ id = "cactus_gulch_lookout", district = "cactus", at = v3(-186, 2.8, 162), day = "sit 5 fennip,palmoo", night = "drift 5 breezlo,pebbo", prop = "ring of cushions" },
	{ id = "cactus_sunset_bench", district = "cactus", at = v3(-270, 26, 244), day = "sit 5 palmoo,sandoo", night = "sleep 5 palmoo,sandoo", prop = "long bench" },
	{ id = "flats_skaters", district = "flats", at = v3(100, -30, 232), day = "race 5 sandoo,breezlo", night = "swim 5 melodune,pebbo", prop = "six buoys" },
	{ id = "flats_music_box", district = "flats", at = v3(48, -16, 250), day = "circle 6 melodune,sandoo", night = "circle 5 melodune,pebbo", prop = "none" },
	{ id = "flats_tea_party", district = "flats", at = v3(220, 1.5, 240), day = "sit 6 palmoo,sandoo", night = "sit 5 pebbo,palmoo", prop = "giant cup and saucer" },
	{ id = "flats_arch_tag", district = "flats", at = v3(-42, -9.9, 208), day = "tag 5 fennip,breezlo", night = "hide 5 pebbo,sandoo", prop = "none" },
	{ id = "flats_salt_painters", district = "flats", at = v3(8, -0.3, 160), day = "sit 5 pebbo,palmoo", night = "sit 5 pebbo,breezlo", prop = "four easels" },
	{ id = "flats_sail_dock", district = "flats", at = v3(100, -16, 164), day = "queue 5 sandoo,breezlo", night = "sit 5 sandoo,pebbo", prop = "sail cart" },
	{ id = "flats_south_parade", district = "flats", at = v3(-110, 5.6, 246), day = "line 6 palmoo,boldozy", night = "sleep 5 boldozy,palmoo", prop = "drum" },
}

-- Wild aliens: attributes as in Config/Wildlife (Act, Count, Species).
Plan.WILD_ZONES = {
	{ district = "village", at = v3(-70, 2.8, 20), radius = 22, count = 4, act = "roam", species = "sandoo,palmoo" },
	{ district = "village", at = v3(-6, -5, 8), radius = 14, count = 3, act = "swim", species = "sandoo,palmoo" },
	{ district = "village", at = v3(-20, 1.1, -40), radius = 24, count = 4, act = "tag", species = "breezlo,pebbo" },
	{ district = "village", at = v3(40, 2.1, 86), radius = 20, count = 4, act = "herd", species = "sandoo" },
	{ district = "village", at = v3(-70, 12.6, 124), radius = 18, count = 4, act = "herd", species = "palmoo" },
	{ district = "city", at = v3(118, 35.3, -210), radius = 16, count = 4, act = "roam", species = "pebbo,boldozy" },
	{ district = "city", at = v3(222, 56, -250), radius = 20, count = 4, act = "sit", species = "pebbo" },
	{ district = "city", at = v3(230, 41.8, -128), radius = 16, count = 4, act = "tag", species = "sandoo,pebbo" },
	{ district = "city", at = v3(280, 30, -220), radius = 14, count = 4, act = "herd", species = "boldozy" },
	{ district = "city", at = v3(84, 27.3, -236), radius = 18, count = 4, act = "roam", species = "breezlo,pebbo" },
	{ district = "hum", at = v3(-160, 20.4, -110), radius = 22, count = 4, act = "roam", species = "breezlo,sandoo" },
	{ district = "hum", at = v3(-34, 37.7, -146), radius = 26, count = 4, act = "roam", species = "pebbo,breezlo" },
	{ district = "hum", at = v3(-180, 100.7, -226), radius = 16, count = 4, act = "float", species = "breezlo" },
	{ district = "hum", at = v3(-262, 23.4, -90), radius = 18, count = 4, act = "herd", species = "pebbo" },
	{ district = "hum", at = v3(-256, 63.9, -190), radius = 18, count = 4, act = "float", species = "breezlo" },
	{ district = "hum", at = v3(-20, 75.8, -268), radius = 14, count = 4, act = "sit", species = "sandoo,pebbo" },
	{ district = "hum", at = v3(-244, 32.5, -246), radius = 16, count = 5, act = "float", species = "breezlo" },
	{ district = "hum", at = v3(-222, 28.3, -266), radius = 14, count = 4, act = "roam", species = "pebbo,sandoo" },
	{ district = "hum", at = v3(-56, 70.5, -266), radius = 14, count = 4, act = "tag", species = "breezlo,pebbo" },
	{ district = "canyon", at = v3(150, -13.6, -60), radius = 10, count = 4, act = "sit", species = "boldozy,pebbo" },
	{ district = "canyon", at = v3(186, -26.5, 82), radius = 12, count = 4, act = "swim", species = "sandoo" },
	{ district = "canyon", at = v3(230, 29.8, 60), radius = 14, count = 4, act = "roam", species = "breezlo,boldozy" },
	{ district = "canyon", at = v3(140, 34.1, 0), radius = 18, count = 4, act = "roam", species = "breezlo,pebbo" },
	{ district = "canyon", at = v3(276, 20.8, 100), radius = 16, count = 4, act = "herd", species = "boldozy" },
	{ district = "canyon", at = v3(120, 30.2, 78), radius = 16, count = 4, act = "tag", species = "pebbo,breezlo" },
	{ district = "cactus", at = v3(-270, 22.1, 40), radius = 20, count = 4, act = "sit", species = "palmoo,pebbo" },
	{ district = "cactus", at = v3(-262, 13, -20), radius = 22, count = 4, act = "roam", species = "sandoo,palmoo" },
	{ district = "cactus", at = v3(-120, 8.8, 180), radius = 20, count = 4, act = "roam", species = "sandoo,pebbo" },
	{ district = "cactus", at = v3(-226, 26, 262), radius = 20, count = 4, act = "herd", species = "palmoo" },
	{ district = "cactus", at = v3(-100, 8.3, 0), radius = 22, count = 4, act = "tag", species = "sandoo,breezlo" },
	{ district = "cactus", at = v3(-222, 26, 146), radius = 14, count = 4, act = "sit", species = "pebbo,palmoo" },
	{ district = "flats", at = v3(60, -31, 210), radius = 16, count = 4, act = "swim", species = "sandoo,palmoo" },
	{ district = "flats", at = v3(150, -31, 236), radius = 16, count = 4, act = "swim", species = "sandoo" },
	{ district = "flats", at = v3(270, -0.3, 176), radius = 16, count = 4, act = "roam", species = "pebbo,sandoo" },
	{ district = "flats", at = v3(10, -14.9, 268), radius = 20, count = 4, act = "roam", species = "breezlo,sandoo" },
	{ district = "flats", at = v3(-70, 8.3, 266), radius = 18, count = 4, act = "tag", species = "sandoo,pebbo" },
	{ district = "flats", at = v3(196, -14.6, 284), radius = 12, count = 4, act = "herd", species = "pebbo" },
	{ district = "flats", at = v3(270, -0.4, 272), radius = 14, count = 4, act = "roam", species = "palmoo,pebbo" },
}

-- Small things that answer -------------------------------------------------------------------------
Plan.REACTIVES = {
	{ id = "ShellChimes", district = "village", at = v3(4, 3.6, 44) },
	{ id = "SqueakyBalloons", district = "village", at = v3(-10, 0, 80) },
	{ id = "FanCactus", district = "village", at = v3(-104, 9.9, 20) },
	{ id = "SandDrum", district = "village", at = v3(-34, 3.1, -8) },
	{ id = "FootprintStage", district = "village", at = v3(-12, 10.8, -76) },
	{ id = "RingEcho", district = "village", at = v3(56, 14, -52) },
	{ id = "PopRocks", district = "city", at = v3(100, 29, -214) },
	{ id = "SodaGeyser", district = "city", at = v3(244, 30, -272) },
	{ id = "CrystalXylophone", district = "city", at = v3(150, 50.1, -250) },
	{ id = "PrismTurntable", district = "city", at = v3(284, 30, -186) },
	{ id = "SugarLantern", district = "city", at = v3(214, 30, -112) },
	{ id = "GumDrops", district = "city", at = v3(290, 0, -130) },
	{ id = "WindSocks", district = "hum", at = v3(-160, 85.4, -250) },
	{ id = "GiggleSand", district = "hum", at = v3(-86, 60.5, -170) },
	{ id = "SandZither", district = "hum", at = v3(-238, 61.9, -146) },
	{ id = "HourGlass", district = "hum", at = v3(-210, 38.1, -98) },
	{ id = "PuffPillows", district = "hum", at = v3(56, 47.6, -258) },
	{ id = "FlagRow", district = "hum", at = v3(-270, 15.9, -240) },
	{ id = "EchoHorn", district = "canyon", at = v3(228, 18, -10) },
	{ id = "RollingStone", district = "canyon", at = v3(248, 42.8, 40) },
	{ id = "PaintSplash", district = "canyon", at = v3(214, -21.3, 0) },
	{ id = "NoodleTickle", district = "canyon", at = v3(214, 7.7, 154) },
	{ id = "StoneFlute", district = "canyon", at = v3(120, 42.4, -20) },
	{ id = "PebbleSkip", district = "canyon", at = v3(156, -30.1, 128) },
	{ id = "HugCactus", district = "cactus", at = v3(-244, 28.7, 20) },
	{ id = "BlossomPop", district = "cactus", at = v3(-280, 3.8, 88) },
	{ id = "DrumBarrels", district = "cactus", at = v3(-188, 15.1, 178) },
	{ id = "BeadCurtain", district = "cactus", at = v3(-240, 14.8, -40) },
	{ id = "MarimbaRibs", district = "cactus", at = v3(-124, 4.3, 66) },
	{ id = "PearLanterns", district = "cactus", at = v3(-290, 6.4, 250) },
	{ id = "BubbleTea", district = "flats", at = v3(246, -4.6, 170) },
	{ id = "SpoonSeesaw", district = "flats", at = v3(186, -16, 252) },
	{ id = "SugarCubes", district = "flats", at = v3(236, -8.1, 284) },
	{ id = "SaltHopscotch", district = "flats", at = v3(40, -16, 176) },
	{ id = "PretzelSwing", district = "flats", at = v3(-64, -3.7, 238) },
	{ id = "LanternString", district = "village", at = v3(-8, -2, 124) },
	{ id = "BouncyTent", district = "village", at = v3(28, 8.5, 92) },
	{ id = "WhistleRocks", district = "canyon", at = v3(92, 10.1, 92) },
	{ id = "PrismPebbles", district = "village", at = v3(84, 1.2, -34) },
	{ id = "TumbleNest", district = "hum", at = v3(-272, 20.7, -62) },
	{ id = "SandHarp", district = "hum", at = v3(-216, 37.1, -258) },
	{ id = "CrestSwing", district = "hum", at = v3(-36, 84.8, -260) },
	{ id = "GulchBells", district = "cactus", at = v3(-206, 23.2, 146) },
	{ id = "SkipStones", district = "cactus", at = v3(-92, 16.4, 142) },
	{ id = "KiteStrings", district = "village", at = v3(-84, 2.3, 98) },
	{ id = "BottleWhistle", district = "cactus", at = v3(-120, 3.7, 116) },
	{ id = "WindGong", district = "canyon", at = v3(132, 29.9, -52) },
	{ id = "BridgeBells", district = "canyon", at = v3(196, 35.1, -48) },
	{ id = "FrogStones", district = "flats", at = v3(62, -6.1, 132) },
	{ id = "CloudBellows", district = "hum", at = v3(-172, 98.6, -216) },
	{ id = "SandOwls", district = "hum", at = v3(58, 52.8, -208) },
	{ id = "SandFlute", district = "flats", at = v3(-96, 9.7, 222) },
	{ id = "KeyWinder", district = "flats", at = v3(84, -17.1, 270) },
}

-- Collectables ----------------------------------------------------------------------------------------
-- kinds as in Config/Shards: single, trail, cluster. `night` = only after dark.
Plan.SHARDS = {
	{ kind = "cluster", at = v3(-120, 0.1, -20) }, { kind = "single", at = v3(-84, 10.9, -52) }, { kind = "trail", at = v3(-22, 3.1, -20) },
	{ kind = "cluster", at = v3(72, 1.4, 60) }, { kind = "single", at = v3(100, 10.9, -68) }, { kind = "trail", at = v3(64, 0.1, -14) },
	{ kind = "trail", at = v3(110, 23.3, -128) }, { kind = "cluster", at = v3(168, 56, -238) }, { kind = "single", at = v3(180, 30, -272) },
	{ kind = "cluster", at = v3(232, 83.6, -196) }, { kind = "trail", at = v3(256, 27.6, -118) }, { kind = "single", at = v3(120, 26.8, -284) },
	{ kind = "trail", at = v3(-60, 85.1, -200) }, { kind = "trail", at = v3(12, 42.4, -190) }, { kind = "cluster", at = v3(-34, 76.5, -206) }, { kind = "trail", at = v3(-190, 52.1, -160) },
	{ kind = "cluster", at = v3(-150, 78.8, -200) }, { kind = "single", at = v3(-236, 55.4, -230) }, { kind = "cluster", at = v3(-286, 43.4, -140) },
	{ kind = "cluster", at = v3(172, -18.8, -10) }, { kind = "trail", at = v3(206, -16.1, 70) }, { kind = "single", at = v3(280, 1.2, 132) },
	{ kind = "trail", at = v3(150, -31, 160) }, { kind = "cluster", at = v3(150, 7.2, 78) }, { kind = "single", at = v3(288, 1.4, -52) },
	{ kind = "trail", at = v3(-250, 27, 110) }, { kind = "cluster", at = v3(-288, 9.1, 0) }, { kind = "single", at = v3(-150, 9.8, 116) },
	{ kind = "trail", at = v3(-176, 18.8, 196) }, { kind = "cluster", at = v3(-150, 19.6, 262) }, { kind = "single", at = v3(-280, 5.1, 134) },
	{ kind = "cluster", at = v3(74, -31, 196) }, { kind = "trail", at = v3(140, -31, 226) }, { kind = "single", at = v3(116, -32.1, 284) },
	{ kind = "trail", at = v3(-20, 2.8, 150) }, { kind = "cluster", at = v3(286, -1.7, 226) }, { kind = "single", at = v3(-86, 6.9, 190) },
	{ kind = "trail", at = v3(-212, 11.3, 262) }, { kind = "trail", at = v3(-150, 15.2, -14) }, { kind = "cluster", at = v3(-88, 14.3, 272) },
	{ kind = "cluster", at = v3(-44, 4.9, 282) }, { kind = "single", at = v3(24, 12.5, -36) }, { kind = "cluster", at = v3(92, 30.6, -262) },
	{ kind = "cluster", at = v3(160, -16, 262) }, { kind = "cluster", at = v3(206, 30, -270) }, { kind = "single", at = v3(-250, 11.1, -24) },
	{ kind = "single", at = v3(-218, 10, -36) }, { kind = "cluster", at = v3(236, 38.4, -32) }, { kind = "trail", at = v3(98, 2.1, 138) },
	{ kind = "trail", at = v3(66, 30.3, -160) }, { kind = "single", at = v3(26, -3.3, 146) },
	{ kind = "single", at = v3(212, 72, 14), night = true }, { kind = "single", at = v3(-140, 66, 18), night = true },
	{ kind = "single", at = v3(92, 74, -108), night = true }, { kind = "single", at = v3(238, 62, 214), night = true },
	{ kind = "single", at = v3(-105, 118, -190), night = true }, { kind = "single", at = v3(196, 88, 138), night = true },
}
Plan.CAPSULES = {
	{ id = "PD1", at = v3(66, 12.4, -84), hint = "Between the toes of the ring." },
	{ id = "PD2", at = v3(270, 30, -262), hint = "Under the biggest gumdrop." },
	{ id = "PD3", at = v3(-126, 29, -206), hint = "Where Big Sister hums the loudest." },
	{ id = "PD4", at = v3(286, 42.8, 48), hint = "A burrow with a sunset window." },
	{ id = "PD5", at = v3(114, 2, 226), hint = "Only there when the sky is gold." },
}

-- Events: three places per district, ten studs of free, fairly even ground.
Plan.SIGHTINGS = {
	{ district = "village", at = v3(-60, 0, 54) }, { district = "village", at = v3(40, 14, -46) }, { district = "village", at = v3(-40, 0.9, 98) },
	{ district = "city", at = v3(202, 84, -196) }, { district = "city", at = v3(196, 56.7, -254) }, { district = "city", at = v3(180, 56, -142) },
	{ district = "hum", at = v3(-104, 22, -116) }, { district = "hum", at = v3(-160, 24, -54) }, { district = "hum", at = v3(-150, 44, -160) },
	{ district = "canyon", at = v3(256, 36, -78) }, { district = "canyon", at = v3(88, 8.9, 22) }, { district = "canyon", at = v3(208, 12, 136) },
	{ district = "cactus", at = v3(-198, 23.1, 66) }, { district = "cactus", at = v3(-196, 8, -34) }, { district = "cactus", at = v3(-240, 63.2, 194) },
	{ district = "flats", at = v3(-26, -4, 258) }, { district = "flats", at = v3(84, -31, 214) }, { district = "flats", at = v3(144, -31, 206) },
}
Plan.SHOWERS = {
	{ district = "village", at = v3(-30, 0.4, 40), radius = 36 }, { district = "city", at = v3(120, 54.1, -180), radius = 34 },
	{ district = "hum", at = v3(-100, 22, -120), radius = 40 }, { district = "canyon", at = v3(240, 23.8, 20), radius = 36 },
	{ district = "cactus", at = v3(-200, 23.3, 60), radius = 38 }, { district = "flats", at = v3(114, -31, 220), radius = 44 },
}

-- Moving decor. `count` = things that move at the same time.
Plan.MOVERS = {
	{ look = "flags", at = v3(-46, 0, 62), radius = 34, count = 10 },
	{ look = "palms", at = v3(-6, -5, 8), radius = 26, count = 9 },
	{ look = "ringstones", at = v3(40, 116, -66), radius = 46, count = 9 },
	{ look = "pinwheels", at = v3(-120, 3.5, 40), radius = 30, count = 8 },
	{ look = "sandveils", at = v3(-20, 6.1, -90), radius = 50, count = 8 },
	{ look = "falls", at = v3(180, 56, -130), radius = 34, count = 8 },
	{ look = "sparkles", at = v3(120, 51, -190), radius = 34, count = 8 },
	{ look = "bunting", at = v3(240, 56.8, -240), radius = 44, count = 10 },
	{ look = "balloons", at = v3(262, 30, -140), radius = 34, count = 8 },
	{ look = "kites", at = v3(-110, 120, -200), radius = 60, count = 9 },
	{ look = "flags", at = v3(-200, 88.5, -200), radius = 50, count = 8 },
	{ look = "kites", at = v3(-240, 110, -246), radius = 40, count = 8 },
	{ look = "flags", at = v3(20, 76, -240), radius = 56, count = 8 },
	{ look = "tumblepuffs", at = v3(-230, 20.9, -90), radius = 50, count = 8 },
	{ look = "ribbons", at = v3(170, -17.5, -30), radius = 40, count = 8 },
	{ look = "ribbons", at = v3(210, -24.4, 50), radius = 40, count = 8 },
	{ look = "pinwheels", at = v3(262, 39.8, -10), radius = 36, count = 8 },
	{ look = "bunting", at = v3(250, 28, 90), radius = 36, count = 8 },
	{ look = "bobstones", at = v3(80, 8.6, 24), radius = 30, count = 8 },
	{ look = "ribbons", at = v3(140, -1.1, 110), radius = 30, count = 8 },
	{ look = "blossoms", at = v3(-225, 27, 60), radius = 40, count = 10 },
	{ look = "blossoms", at = v3(-250, 64, 200), radius = 44, count = 10 },
	{ look = "blossoms", at = v3(-250, 13.5, -30), radius = 40, count = 8 },
	{ look = "tumblepuffs", at = v3(-140, 7.9, 190), radius = 44, count = 8 },
	{ look = "tumblepuffs", at = v3(-150, 19.6, 262), radius = 40, count = 8 },
	{ look = "sails", at = v3(114, -31, 220), radius = 60, count = 9 },
	{ look = "steam", at = v3(235, 2, 218), radius = 50, count = 8 },
	{ look = "bunting", at = v3(-30, -4.2, 220), radius = 50, count = 10 },
	{ look = "sandveils", at = v3(20, -3.8, 140), radius = 50, count = 8 },
	{ look = "spinners", at = v3(60, -16, 262), radius = 40, count = 8 },
	{ look = "tumblepuffs", at = v3(250, -4.2, 276), radius = 40, count = 8 },
}

-- Things that travel. Closed ways unless `line`. They follow the ground except with `fixed`.
Plan.TRAFFIC = {
	{ id = "puffhump_caravan", look = "caravan of five Puffhumps with drums and lanterns", speed = 6, points = { v3(-40, 0.8, 92), v3(-105, 5.3, 106), v3(-144, 10.6, 86), v3(-154, 13.5, 40), v3(-122, 4.1, 40), v3(-88, 0, 66) } },
	{ id = "sail_ferry", look = "sail cart with two riders", speed = 9, fixed = true, points = { v3(66, -30, 206), v3(100, -30, 232), v3(150, -30, 214), v3(128, -30, 204) } },
	{ id = "leaf_boats", look = "leaf boats that drift down the stream", speed = 5, line = true, points = { v3(180, -7, -82), v3(150, -12, -66), v3(170, -17, -25), v3(215, -21, 10), v3(205, -24, 60), v3(160, -27, 95), v3(148, -30, 140), v3(146, -30, 182) } },
	{ id = "kite_parade", look = "seven big kites without strings", speed = 10, fixed = true, points = { v3(-200, 150, -150), v3(0, 160, -170), v3(140, 165, -60), v3(120, 120, 120), v3(-60, 110, 120), v3(-190, 140, 0) } },
	{ id = "sugar_porter", look = "delivery bot with sugar cubes", speed = 8, points = { v3(-28, 0, 72), v3(-10, 1, 42), v3(30, 4, 25), v3(60, 8, 20) }, line = true },
	{ id = "tea_balloon", look = "teacup under a balloon", speed = 6, fixed = true, points = { v3(180, 60, 250), v3(60, 48, 180), v3(-60, 52, 230), v3(60, 56, 290) } },
}

-- Clear lines of sight (terrain only): from eye height to the ring of the main landmark.
Plan.SIGHT = {
	{ name = "Spawn", from = v3(-62, 5, 74) }, { name = "Oasis", from = v3(-20, 5.5, 34) }, { name = "Candy City summit", from = v3(200, 89, -190) },
	{ name = "Big Sister crest", from = v3(-70, 120, -233) }, { name = "Canyon rim", from = v3(232, 43, -45) }, { name = "Huggy Ring", from = v3(-186, 27, 62) },
	{ name = "Nopal summit", from = v3(-240, 68, 188) }, { name = "Middle of the Mirror Lake", from = v3(114, -25, 236) }, { name = "Teapot Trail (not expected)", from = v3(262, -9, 252), blocked = true },
	{ name = "Mirror Pad", from = v3(-30, 1, 262) }, { name = "Cactus Pad", from = v3(-170, 29, -58) }, { name = "Canyon floor (not expected)", from = v3(205, -20, 60), blocked = true },
}

return table.freeze(Plan)
