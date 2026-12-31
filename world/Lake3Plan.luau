--!strict
-- Frost Lake, version 3: the numbers of docs/welt/glimmer_lake_fassung3.md. Data only, nothing here builds anything.
-- Local studs, north = -Z, site origin (3000, 0, 3000). Yaw in degrees, front is -Z. The top of the lake ice is y 0.
-- Checked by tools/lake3_check.py, which parses THIS file. Keep every table a plain literal (numbers, strings, v2, v3, C.name).
-- `d` = district: harbor, fjord, owl, crown, ridge, slopes.

local rgb = Color3.fromRGB
local v2, v3 = Vector2.new, Vector3.new

local Plan = {}

Plan.BASE = 5
Plan.DISC_Y = -40
Plan.ICE_TOP = 0
Plan.ICE_THICK = 2
Plan.LAKEBED = -24
Plan.WALK_SPEED = 16
Plan.SKATE_SPEED = 28
Plan.TERRAIN_BOX = { half = 360, bottom = -48, top = 184 }

Plan.COLORS = {
	snow = rgb(234, 243, 252),
	snowShade = rgb(184, 204, 236),
	path = rgb(196, 216, 236),
	ice = rgb(126, 220, 192), -- the lake, jade
	iceDeep = rgb(60, 84, 140), -- holes, windows, lakebed
	glacier = rgb(142, 210, 208),
	glacierDeep = rgb(92, 168, 204), -- the old blue ice in caves and crevasses
	berg = rgb(206, 240, 246),
	aurora = rgb(176, 140, 255),
	mint = rgb(176, 255, 226),
	copper = rgb(226, 140, 104), -- the Tall Kettle
	lantern = rgb(255, 176, 200), -- warm rose, every path light
	window = rgb(255, 206, 150), -- warm windows
	wood = rgb(150, 112, 120),
	scarf = rgb(255, 122, 122), -- the accent of the slopes
	plum = rgb(110, 92, 170), -- the accent of the owl
	spring = rgb(120, 214, 226), -- hot water
	cream = rgb(255, 240, 222),
	gold = rgb(255, 214, 90), -- only on things the player can use
}
local C = Plan.COLORS

Plan.DISTRICTS = {
	{ id = "harbor", name = "Cocoa Harbor", x = -70, z = 150, accent = C.copper },
	{ id = "fjord", name = "Comet Fjord", x = 60, z = -95, accent = C.mint },
	{ id = "owl", name = "Hush Mountain", x = -200, z = -30, accent = C.plum },
	{ id = "crown", name = "Glacier Crown", x = -20, z = -230, accent = C.glacierDeep },
	{ id = "ridge", name = "Aurora Ridge", x = 180, z = 0, accent = C.aurora },
	{ id = "slopes", name = "Snowglobe Slopes", x = 175, z = 200, accent = C.scarf },
}

-- Every side runs from its point to the next one. `top` is added outside the line, as in Kit.heightAt.
--   GlacierWall  the ice goes on, higher than here          FrozenSea  flat pack ice up to the horizon
--   IceDrop      broken edge above the sea of clouds         SnowPines  a slope with two rows of snow pines
Plan.BORDER = {
	{ x = -285, z = -280, kind = "GlacierWall", top = 30 },
	{ x = -160, z = -302, kind = "GlacierWall", top = 26 },
	{ x = 0, z = -304, kind = "GlacierWall", top = 26 },
	{ x = 140, z = -300, kind = "IceDrop", top = -60 },
	{ x = 180, z = -294, kind = "FrozenSea", top = 0 },
	{ x = 262, z = -286, kind = "FrozenSea", top = 0 },
	{ x = 300, z = -225, kind = "FrozenSea", top = 0 },
	{ x = 304, z = -110, kind = "IceDrop", top = -60 },
	{ x = 302, z = 10, kind = "IceDrop", top = -60 },
	{ x = 300, z = 120, kind = "SnowPines", top = 16 },
	{ x = 292, z = 240, kind = "SnowPines", top = 18 },
	{ x = 240, z = 294, kind = "SnowPines", top = 16 },
	{ x = 100, z = 302, kind = "IceDrop", top = -50 },
	{ x = -20, z = 298, kind = "SnowPines", top = 18 },
	{ x = -200, z = 300, kind = "SnowPines", top = 16 },
	{ x = -286, z = 256, kind = "SnowPines", top = 16 },
	{ x = -304, z = 110, kind = "IceDrop", top = -60 },
	{ x = -304, z = -60, kind = "SnowPines", top = 18 },
	{ x = -298, z = -190, kind = "GlacierWall", top = 24 },
}

-- TERRAIN --------------------------------------------------------------------------------------------------------
-- height(x, z): start with h = BASE, apply SHAPES in order, then every PATHS entry without `on` as a "trail",
-- then SHAPES_LATE. Outside BORDER continue as Kit.heightAt does.
-- ss(a, b, v) = smoothstep. ell = (sqrt(((x-X)/rx)^2 + ((z-Z)/rz)^2) - 1) * min(rx, rz) = studs outside an ellipse.
-- line = distance to a polyline, Y = height of the polyline at the nearest point.
--   mound   { x, z, rx, rz, height }              h += height * (1 - ss(0, 1, d)), d = ellipse radius        (as in Kit)
--   plateau { x, z, rx, rz, edge, top }           w = 1 - ss(0, edge, ell);  h += (top - h) * w               (as in Kit)
--   ramp    { x1, z1, x2, z2, width, y1, y2 }     as in Kit, side slope 4 studs
--   swell   { x, z, rx, rz, edge, amp, wave }     k = 2 pi / wave;  h += w * amp * sin(k x + 1.7 sin(0.41 k z)) * cos(0.77 k z + 1.3 sin(0.37 k x))
--   terrace { x, z, rx, rz, edge, step, soft }    n = floor(h / step), f = h / step - n;  t = step * (n + ss(1 - soft, 1, f));  h += (t - h) * w
--   cliff   { points (polygon), grow, edge, top } d = studs outside the polygon - grow;  w = 1 - ss(0, edge, d);  h = max(h, h + (top - h) * w)
--   ridge   { points v3, width, edge }            w = 1 - ss(width / 2, width / 2 + edge, line);  h = max(h, h + (Y - h) * w)
--   canyon  { points v3, width, edge }            the same with min, it only cuts
--   basin   { x, z, rx, rz, edge, floor }         w as plateau;  h = min(h, h + (floor - h) * w), it only cuts
--   spire   { x, z, r, power, from, top }         w = max(0, 1 - dist / r) ^ power;  h = max(h, from + (top - from) * w)
--   trail   { points v3, width, edge }            as ridge, but raises and cuts: h += (Y - h) * w   (edge default 6)
export type Shape =
	{ kind: "mound", x: number, z: number, rx: number, rz: number, height: number }
	| { kind: "plateau", x: number, z: number, rx: number, rz: number, edge: number, top: number }
	| { kind: "ramp", x1: number, z1: number, x2: number, z2: number, width: number, y1: number, y2: number }
	| { kind: "swell", x: number, z: number, rx: number, rz: number, edge: number, amp: number, wave: number }
	| { kind: "terrace", x: number, z: number, rx: number, rz: number, edge: number, step: number, soft: number }
	| { kind: "cliff", points: { Vector2 }, grow: number, edge: number, top: number }
	| { kind: "ridge", points: { Vector3 }, width: number, edge: number }
	| { kind: "canyon", points: { Vector3 }, width: number, edge: number }
	| { kind: "basin", x: number, z: number, rx: number, rz: number, edge: number, floor: number }
	| { kind: "spire", x: number, z: number, r: number, power: number, from: number, top: number }

Plan.SHAPES = {
	{ kind = "swell", x = 0, z = 0, rx = 420, rz = 420, edge = 10, amp = 3.4, wave = 66 },
	-- South: snow hills between the harbour and the slopes
	{ kind = "mound", x = 20, z = 205, rx = 85, rz = 60, height = 20 },
	{ kind = "mound", x = 92, z = 262, rx = 62, rz = 46, height = 26 },
	{ kind = "mound", x = -40, z = 268, rx = 70, rz = 44, height = 22 },
	-- Steam Terraces
	{ kind = "mound", x = -205, z = 232, rx = 170, rz = 135, height = 66 },
	{ kind = "terrace", x = -198, z = 215, rx = 98, rz = 84, edge = 14, step = 11, soft = 0.35 },
	{ kind = "plateau", x = -206, z = 228, rx = 25, rz = 24, edge = 10, top = 58 },
	{ kind = "plateau", x = -258, z = 170, rx = 20, rz = 22, edge = 14, top = 34 },
	-- Hush Mountain, the owl. It looks east over the lake.
	{ kind = "mound", x = -205, z = -20, rx = 112, rz = 118, height = 34 },
	{ kind = "plateau", x = -204, z = -20, rx = 60, rz = 56, edge = 24, top = 92 },
	{ kind = "plateau", x = -202, z = -20, rx = 36, rz = 36, edge = 14, top = 122 },
	{ kind = "swell", x = -204, z = -20, rx = 60, rz = 56, edge = 10, amp = 3, wave = 38 },
	{ kind = "spire", x = -212, z = -46, r = 20, power = 0.9, from = 112, top = 152 },
	{ kind = "spire", x = -212, z = 6, r = 20, power = 0.9, from = 112, top = 152 },
	{ kind = "plateau", x = -200, z = 52, rx = 28, rz = 13, edge = 6, top = 62 }, -- south wing
	{ kind = "plateau", x = -200, z = -92, rx = 26, rz = 12, edge = 6, top = 62 }, -- north wing
	-- The icefall between owl and glacier
	{ kind = "cliff", points = { v2(-150, -190), v2(-150, -310), v2(-310, -310), v2(-310, -190), v2(-230, -170) }, grow = 0, edge = 40, top = 44 },
	{ kind = "cliff", points = { v2(-150, -225), v2(-150, -310), v2(-262, -310), v2(-240, -250) }, grow = 0, edge = 24, top = 86 },
	{ kind = "terrace", x = -220, z = -230, rx = 80, rz = 70, edge = 14, step = 14, soft = 0.3 },
	{ kind = "swell", x = -232, z = -236, rx = 76, rz = 66, edge = 10, amp = 4, wave = 40 },
	-- Glacier Crown: three steps down to the ice
	{ kind = "cliff", points = { v2(-165, -218), v2(-120, -200), v2(-70, -212), v2(-30, -202), v2(-4, -212), v2(44, -212), v2(62, -200), v2(100, -208), v2(128, -232), v2(136, -310), v2(-165, -310) }, grow = 34, edge = 6, top = 34 },
	{ kind = "cliff", points = { v2(-165, -218), v2(-120, -200), v2(-70, -212), v2(-30, -202), v2(-4, -212), v2(44, -212), v2(62, -200), v2(100, -208), v2(128, -232), v2(136, -310), v2(-165, -310) }, grow = 17, edge = 5, top = 68 },
	{ kind = "cliff", points = { v2(-165, -218), v2(-120, -200), v2(-70, -212), v2(-30, -202), v2(-4, -212), v2(44, -212), v2(62, -200), v2(100, -208), v2(128, -232), v2(136, -310), v2(-165, -310) }, grow = 0, edge = 5, top = 104 },
	{ kind = "swell", x = -15, z = -262, rx = 150, rz = 44, edge = 8, amp = 5, wave = 48 },
	{ kind = "canyon", points = { v3(-98, 66, -226), v3(-88, 66, -258), v3(-94, 66, -290) }, width = 9, edge = 3 },
	{ kind = "canyon", points = { v3(60, 70, -226), v3(54, 70, -262), v3(60, 70, -290) }, width = 8, edge = 3 },
	{ kind = "spire", x = -40, z = -280, r = 25, power = 0.8, from = 100, top = 172 },
	{ kind = "spire", x = -66, z = -284, r = 17, power = 0.8, from = 100, top = 146 },
	{ kind = "spire", x = -14, z = -286, r = 18, power = 0.8, from = 100, top = 152 },
	{ kind = "spire", x = 8, z = -290, r = 13, power = 0.8, from = 100, top = 132 },
	-- Aurora Ridge in three steps. The first one is the ridge of the small draft.
	{ kind = "ridge", points = { v3(212, 78, -52), v3(268, 84, -66), v3(286, 58, 0), v3(284, 36, 66) }, width = 18, edge = 26 },
	{ kind = "plateau", x = 142, z = -34, rx = 24, rz = 24, edge = 12, top = 44 },
	{ kind = "plateau", x = 214, z = -52, rx = 34, rz = 26, edge = 14, top = 76 },
	{ kind = "plateau", x = 76, z = -34, rx = 22, rz = 24, edge = 8, top = 18 },
	{ kind = "ramp", x1 = 74, z1 = 44, x2 = 74, z2 = -12, width = 16, y1 = 2, y2 = 18 },
	-- The Chime Forest
	{ kind = "plateau", x = 208, z = 74, rx = 56, rz = 34, edge = 22, top = 27 },
	{ kind = "swell", x = 208, z = 74, rx = 70, rz = 42, edge = 14, amp = 4, wave = 44 },
	{ kind = "mound", x = 250, z = 62, rx = 26, rz = 26, height = 16 },
	-- Snowglobe Slopes
	{ kind = "mound", x = 198, z = 208, rx = 135, rz = 115, height = 52 },
	{ kind = "plateau", x = 200, z = 212, rx = 33, rz = 33, edge = 18, top = 66 },
	{ kind = "mound", x = 256, z = 262, rx = 40, rz = 34, height = 14 },
	{ kind = "mound", x = 118, z = 74, rx = 42, rz = 36, height = 26 }, -- Whaleback, the hill inside the loop
	{ kind = "mound", x = -84, z = 6, rx = 26, rz = 30, height = 8 },
	-- The lake: old bay, fjord, link, north-east bay
	{ kind = "basin", x = -14, z = -14, rx = 62, rz = 62, edge = 8, floor = -24 },
	{ kind = "basin", x = -5, z = -112, rx = 122, rz = 64, edge = 10, floor = -24 },
	{ kind = "basin", x = 130, z = -128, rx = 48, rz = 38, edge = 10, floor = -24 },
	{ kind = "basin", x = 218, z = -186, rx = 80, rz = 92, edge = 10, floor = -24 },
	{ kind = "basin", x = -88, z = -84, rx = 18, rz = 22, edge = 9, floor = -24 },
	{ kind = "basin", x = 32, z = 20, rx = 26, rz = 18, edge = 8, floor = -24 },
	-- The main plaza
	{ kind = "plateau", x = 8, z = 77, rx = 70, rz = 25, edge = 12, top = 2 },
	{ kind = "ramp", x1 = 4, z1 = 62, x2 = -4, z2 = 42, width = 14, y1 = 2, y2 = 0 },
} :: { Shape }

-- `on` = the path does not shape the ground: "ice" (marked by lantern poles), "cave", "deck".
-- `loop` = its place in the main loop, walked in this order.
export type Path = { name: string, width: number, edge: number?, on: string?, loop: number?, points: { Vector3 } }
Plan.PATHS = {
	-- the core of the small draft
	{ name = "Main", width = 10, points = { v3(8, 2, 84), v3(4, 2, 66) } },
	{ name = "RidgeRamp", width = 10, edge = 4, points = { v3(8, 2, 80), v3(44, 2, 54), v3(74, 2, 44), v3(74, 18, -12), v3(76, 18, -24) } },
	{ name = "KioskArm", width = 8, points = { v3(24, 2, 68), v3(33, 2, 65) } },
	{ name = "PadArm", width = 8, points = { v3(6, 2, 80), v3(-21, 2, 80) } },
	-- the climbs
	{ name = "KettleClimb", width = 8, points = { v3(-60, 9, 128), v3(-88, 17, 160), v3(-112, 25, 198), v3(-146, 37, 230), v3(-182, 58, 262), v3(-192, 58, 246) } },
	{ name = "KettlePadArm", width = 7, points = { v3(-112, 25, 198), v3(-84, 30, 226), v3(-80, 30, 236) } },
	{ name = "LanternLane", width = 8, points = { v3(8, 2, 84), v3(0, 8, 122), v3(14, 18, 164), v3(-14, 25, 206), v3(-46, 28, 232), v3(-80, 30, 236) } },
	{ name = "WestClimb", width = 8, points = { v3(14, 18, 164), v3(58, 28, 200), v3(106, 40, 208), v3(148, 54, 204), v3(172, 66, 210) } },
	{ name = "GlobeClimb", width = 8, points = { v3(150, 22, 122), v3(222, 40, 136), v3(262, 54, 178), v3(248, 66, 212), v3(232, 66, 214) } },
	{ name = "SouthLane", width = 6, points = { v3(58, 28, 200), v3(70, 36, 240), v3(110, 38, 266), v3(160, 46, 262), v3(196, 60, 254), v3(200, 66, 240) } },
	{ name = "OwlDoor", width = 8, points = { v3(-121, 13, 0), v3(-124, 16, -20) } },
	{ name = "WestShelf", width = 6, points = { v3(-128, 16, 70), v3(-176, 24, 92), v3(-232, 30, 112), v3(-262, 34, 160), v3(-240, 40, 196), v3(-226, 58, 246), v3(-206, 58, 254) } },
	{ name = "BackOfTheOwl", width = 6, points = { v3(-232, 30, 112), v3(-276, 30, 70), v3(-286, 34, 0), v3(-280, 30, -70), v3(-250, 32, -128), v3(-216, 38, -162) } },
	{ name = "IcefallClimb", width = 8, points = { v3(-150, 15, -135), v3(-216, 38, -162), v3(-262, 62, -208), v3(-226, 84, -264), v3(-160, 104, -264) } },
	{ name = "CrownWest", width = 8, edge = 4, points = { v3(-160, 104, -264), v3(-98, 104, -260) } },
	{ name = "CrownTop", width = 8, edge = 4, points = { v3(-80, 104, -260), v3(-46, 104, -240), v3(6, 104, -250), v3(46, 104, -264) } },
	{ name = "CrownEast", width = 8, edge = 4, points = { v3(66, 104, -264), v3(84, 104, -262) } },
	{ name = "LedgeLow", width = 8, edge = 2, points = { v3(-216, 38, -162), v3(-176, 34, -182), v3(-122, 34, -173), v3(-68, 34, -184), v3(-30, 34, -175), v3(-4, 34, -184), v3(44, 34, -184), v3(66, 34, -173), v3(104, 34, -180) } },
	{ name = "LedgeHighEast", width = 7, edge = 2, points = { v3(104, 68, -194), v3(64, 68, -188), v3(50, 68, -192) } },
	{ name = "LedgeHighWest", width = 7, edge = 2, points = { v3(-10, 68, -192), v3(-32, 68, -190), v3(-70, 68, -200), v3(-118, 68, -188) } },
	{ name = "RidgeStep2", width = 7, edge = 4, points = { v3(128, 32, -34), v3(140, 40, -16), v3(152, 44, -26) } },
	{ name = "RidgeStep3", width = 7, edge = 4, points = { v3(152, 44, -26), v3(172, 52, -14), v3(194, 64, -20), v3(204, 76, -44) } },
	{ name = "ChimeArm", width = 6, points = { v3(190, 26, 70), v3(222, 28, 88), v3(256, 30, 108) } },
	-- the main loop
	{ name = "LoopSouth", width = 10, loop = 1, points = { v3(0, 8, 122), v3(-60, 9, 128), v3(-108, 12, 112), v3(-128, 16, 70), v3(-121, 13, 0), v3(-120, 12, -44), v3(-138, 16, -100), v3(-150, 15, -135), v3(-118, 7, -158), v3(-92, 0, -156) } },
	{ name = "LoopIce", width = 12, on = "ice", loop = 2, points = { v3(-92, 0, -156), v3(-40, 0, -150), v3(20, 0, -152), v3(82, 0, -146), v3(98, 0, -98), v3(104, 0, -86) } },
	{ name = "LoopCrack", width = 10, loop = 3, points = { v3(104, 0, -86), v3(109, 2, -40), v3(116, 4, -4), v3(150, 7, 10), v3(176, 17, 38), v3(190, 26, 70), v3(172, 24, 104), v3(150, 22, 122), v3(108, 14, 140), v3(56, 9, 134), v3(0, 8, 122) } },
} :: { Path }

Plan.SHAPES_LATE = {
	-- the Blue Crack: a crevasse one can walk through, 24 to 60 studs deep
	{ kind = "canyon", points = { v3(262, 12, 14), v3(210, 10, 10), v3(150, 7, 8), v3(116, 4, -4), v3(109, 2, -40), v3(104, 0, -86) }, width = 14, edge = 7 },
	-- steaming pools and shelves for spots and landing pads
	{ kind = "plateau", x = -100, z = 138, rx = 10, rz = 9, edge = 4, top = 11 },
	{ kind = "plateau", x = -132, z = 166, rx = 17, rz = 16, edge = 6, top = 22 },
	{ kind = "plateau", x = -160, z = 192, rx = 12, rz = 11, edge = 5, top = 34 },
	{ kind = "plateau", x = -178, z = 214, rx = 9, rz = 9, edge = 5, top = 46 },
	{ kind = "plateau", x = -76, z = 244, rx = 16, rz = 16, edge = 6, top = 30 },
	{ kind = "plateau", x = 100, z = -262, rx = 17, rz = 17, edge = 5, top = 104 },
	{ kind = "plateau", x = 262, z = 116, rx = 16, rz = 16, edge = 7, top = 30 },
	{ kind = "plateau", x = 222, z = -60, rx = 13, rz = 13, edge = 5, top = 76 },
} :: { Shape }

-- CAVES and TUNNELS, carved after the terrain. The three kinds of Kit.Cave; heights are those of the floor.
Plan.CAVES = {
	{ id = "FallsCave", d = "crown", kind = "dome", x = 20, z = -206, floor = 2, rx = 26, ry = 25, rz = 26 },
	{ id = "FallsMouth", d = "crown", kind = "tunnel", points = { v3(20, 0, -162), v3(20, 0, -172), v3(20, 2, -188) }, width = 14, height = 14 },
	{ id = "WhisperCrack", d = "crown", kind = "tunnel", points = { v3(-2, 2, -208), v3(-50, 3, -200), v3(-86, 1, -178), v3(-88, 0, -162) }, width = 11, height = 12 },
	{ id = "Moulin", d = "crown", kind = "shaft", x = 34, z = -222, radius = 10, from = 4, to = 112 },
	{ id = "OwlDoorway", d = "owl", kind = "tunnel", points = { v3(-122, 16, -20), v3(-150, 20, -20), v3(-184, 20, -20) }, width = 14, height = 14 },
	{ id = "OwlHall", d = "owl", kind = "dome", x = -202, z = -20, floor = 20, rx = 22, ry = 34, rz = 22 },
	{ id = "OwlStair", d = "owl", kind = "tunnel", points = { v3(-218, 20, -22), v3(-236.8, 20, -29.3), v3(-229.3, 24.1, -42.2), v3(-217.4, 28.2, -50.7), v3(-203.5, 32.3, -53.5), v3(-189.9, 36.4, -50.4), v3(-179.2, 40.6, -42.2), v3(-172.9, 44.7, -30.6), v3(-171.9, 48.8, -17.8), v3(-176.2, 52.9, -6.1), v3(-184.7, 57, 2.6), v3(-195.6, 61.1, 6.9), v3(-207, 65.2, 6.4), v3(-216.9, 69.3, 1.3), v3(-223.6, 73.4, -7.1), v3(-226.2, 77.6, -17.2), v3(-224.4, 81.7, -27.1), v3(-218.9, 85.8, -35.1), v3(-210.9, 89.9, -39.9), v3(-202, 94, -41), v3(-200, 94, -20) }, width = 11, height = 12 },
	{ id = "OwlWingDoor", d = "owl", kind = "tunnel", points = { v3(-195.6, 61.1, 6.9), v3(-200, 62, 26), v3(-200, 62, 48) }, width = 11, height = 12 },
	{ id = "OwlLoft", d = "owl", kind = "dome", x = -200, z = -20, floor = 94, rx = 18, ry = 19, rz = 18 },
	{ id = "OwlEyeNorth", d = "owl", kind = "tunnel", points = { v3(-190, 97, -28), v3(-150, 97, -33) }, width = 12, height = 12 },
	{ id = "OwlEyeSouth", d = "owl", kind = "tunnel", points = { v3(-190, 97, -12), v3(-150, 97, -7) }, width = 12, height = 12 },
	{ id = "OwlChimney", d = "owl", kind = "shaft", x = -212, z = -20, radius = 6, from = 94, to = 134 },
	{ id = "EchoGallery", d = "ridge", kind = "tunnel", points = { v3(134, 7, 6), v3(142, 12, -20), v3(144, 12, -44), v3(136, 2, -84), v3(134, 0, -96) }, width = 13, height = 13 },
	{ id = "WarmCellar", d = "harbor", kind = "tunnel", points = { v3(-134, 22, 180), v3(-160, 22, 206), v3(-200, 24, 222), v3(-236, 32, 200), v3(-252, 35, 182) }, width = 13, height = 13 },
	{ id = "GlobeCellar", d = "slopes", kind = "tunnel", points = { v3(196, 34, 140), v3(200, 38, 176), v3(200, 40, 212), v3(202, 44, 244), v3(206, 48, 270) }, width = 13, height = 13 },
	{ id = "PipeTunnel", d = "slopes", kind = "tunnel", points = { v3(86, 26, 224), v3(94, 24, 252), v3(92, 22, 288) }, width = 11, height = 11 },
}

-- Glass-like tubes on the lakebed. Built from parts, not carved, except where they cross solid ground.
-- Their roof stays at least 1 stud below the ice. Outside there is no water, only dark blue ground, fish and light.
Plan.UNDER_ICE = {
	{ id = "BlueDoor", points = { v3(-108, 6, 58), v3(-86, -6, 45), v3(-64, -17, 28), v3(-36, -20, 6), v3(-22, -20, -34), v3(-16, -20, -62) }, width = 13, height = 13 },
	{ id = "FishStreet", points = { v3(-16, -20, -62), v3(6, -20, -104), v3(58, -20, -116), v3(120, -20, -128) }, width = 13, height = 13 },
	{ id = "ShipStreet", points = { v3(120, -20, -128), v3(166, -20, -160), v3(204, -20, -138) }, width = 13, height = 13 },
	{ id = "FallsStreet", points = { v3(6, -20, -104), v3(20, -20, -136), v3(14, -18, -156), v3(4, -15, -178), v3(0, 2, -206) }, width = 11, height = 13 },
	{ id = "BergStreet", points = { v3(166, -20, -160), v3(206, -20, -206), v3(246, -20, -196) }, width = 13, height = 13 },
}
Plan.UNDER_ICE_ROOMS = {
	{ id = "CometBelly", x = -16, z = -62, floor = -20, radius = 17, height = 14 }, -- the warm belly of the comet glows in the roof
	{ id = "LanternWell", x = 120, z = -128, floor = -20, radius = 12, height = 14 }, -- the lift into the lighthouse
	{ id = "ShipHold", x = 204, z = -138, floor = -20, radius = 11, height = 14 },
	{ id = "Aquarium", x = 246, z = -196, floor = -20, radius = 16, height = 15 }, -- the big round window with the lake whale
}

-- ICE and WATER ---------------------------------------------------------------------------------------------------
-- The ice lies inside these ellipses wherever the ground is below y 0. It is opaque except for the windows.
Plan.ICE_FIELDS = {
	{ x = -14, z = -14, rx = 70, rz = 70 },
	{ x = -5, z = -112, rx = 134, rz = 76 },
	{ x = 32, z = 20, rx = 34, rz = 26 },
	{ x = 130, z = -128, rx = 58, rz = 48 },
	{ x = 218, z = -186, rx = 92, rz = 104 },
}
-- Clear panes, Transparency 0.35, one layer, each above a tube or room.
Plan.ICE_WINDOWS = {
	{ id = "W1", x = -30, z = -14, radius = 9 },
	{ id = "W2", x = -4, z = -84, radius = 9 },
	{ id = "W3", x = 34, z = -111, radius = 10 },
	{ id = "W4", x = 90, z = -122, radius = 8 },
	{ id = "W5", x = 146, z = -146, radius = 8 },
	{ id = "W6", x = 188, z = -186, radius = 9 },
	{ id = "W7", x = 246, z = -196, radius = 14 },
	{ id = "W8", x = 15, z = -124, radius = 8 },
}
-- Pressure ridges: broken plates 3 to 9 studs high, gaps of 12 every 30 studs so that skaters get through.
Plan.PRESSURE_RIDGES = {
	{ id = "PR1", height = 7, points = { v2(-112, -110), v2(-82, -92), v2(-58, -84) } },
	{ id = "PR2", height = 9, points = { v2(22, -74), v2(50, -82), v2(74, -78) } },
	{ id = "PR3", height = 6, points = { v2(-70, -140), v2(-42, -132), v2(-20, -136) } },
	{ id = "PR4", height = 8, points = { v2(158, -210), v2(176, -232), v2(204, -240) } },
	{ id = "PR5", height = 5, points = { v2(16, -30), v2(34, -16), v2(38, 4) } },
	{ id = "PR6", height = 8, points = { v2(236, -112), v2(262, -128), v2(280, -152) } },
	{ id = "PR7", height = 4, points = { v2(-62, -34), v2(-50, -22), v2(-54, -4) } },
}
Plan.ICE_HOLES = {
	{ id = "H1", x = -22, z = 8, radius = 4, spot = "lake_holes" },
	{ id = "H2", x = -30, z = 2, radius = 2 },
	{ id = "H3", x = -15, z = 0, radius = 2 },
	{ id = "H4", x = 58, z = -142, radius = 5 },
	{ id = "H5", x = -96, z = -128, radius = 4 },
	{ id = "H6", x = 226, z = -252, radius = 6 },
	{ id = "H7", x = 178, z = -118, radius = 4 },
	{ id = "SteamPond", x = -52, z = 30, radius = 9 }, -- the warm brook keeps it open
}
Plan.STREAMS = {
	{ id = "MeltRun", y = 0.3, width = 7, points = { v2(-74, -290), v2(-62, -262), v2(-28, -230), v2(10, -228), v2(26, -224) } }, -- glacier top, falls into the Moulin
	{ id = "CaveRun", y = 0.3, width = 5, points = { v2(32, -216), v2(22, -196), v2(20, -170) } }, -- out of the cave, under the ice
	{ id = "WarmBrook", y = 0.3, width = 5, points = { v2(-184, 218), v2(-178, 214), v2(-160, 192), v2(-132, 166), v2(-100, 138), v2(-84, 104), v2(-74, 66), v2(-52, 36) } },
	{ id = "CrackBrook", y = 0.3, width = 4, points = { v2(262, 14), v2(210, 6), v2(150, 3), v2(112, -8), v2(105, -40), v2(100, -86) } },
}
Plan.FALLS = {
	{ id = "FrozenFalls", d = "crown", x = 20, z = -178, top = 104, bottom = 0, width = 38, steps = { 104, 68, 34, 0 }, frozen = true, gap = 6 },
	{ id = "KettlePour", d = "harbor", x = -182, z = 217, top = 104, bottom = 46, width = 5, frozen = false },
	{ id = "PoolSteps", d = "harbor", x = -146, z = 179, top = 34, bottom = 22, width = 8, frozen = false },
	{ id = "CrackFall", d = "ridge", x = 270, z = 14, top = 52, bottom = 12, width = 12, frozen = true, gap = 5 },
	{ id = "SeaFall", d = "fjord", x = 300, z = -170, top = 0, bottom = -40, width = 46, frozen = true },
}

-- Solid icebergs, frozen into the lake. `top` = the flat walkable top, `radius` at the waterline, `way` = how one gets up.
Plan.ICEBERGS = {
	{ id = "LanternBerg", x = 120, z = -128, radius = 25, top = 20, way = "steps on the west side, lift from below" },
	{ id = "SeahorseBerg", x = 60, z = -112, radius = 13, top = 26, way = "bridge" },
	{ id = "MittenBerg", x = 170, z = -170, radius = 15, top = 30, way = "bridge" },
	{ id = "CakeBerg", x = 208, z = -214, radius = 17, top = 34, way = "bridge, geyser" },
	{ id = "SnailBerg", x = 258, z = -174, radius = 13, top = 22, way = "bridge" },
	{ id = "ButtonBerg", x = -64, z = -112, radius = 11, top = 14, way = "steps" },
	{ id = "PillowBerg", x = 6, z = -128, radius = 7, top = 9, way = "steps" },
	{ id = "FarBerg", x = 254, z = -242, radius = 12, top = 28, way = "snow cannon" },
}
-- Floating ice islands, underside pointed.
Plan.ISLANDS = {
	{ id = "Tailend", d = "fjord", x = -70, z = -90, radius = 11, top = 74 }, -- in the tail of the comet
	{ id = "Mooncrumb", d = "ridge", x = 170, z = 44, radius = 10, top = 58 }, -- above the mouth of the Blue Crack
	{ id = "Featherfloe", d = "owl", x = -120, z = -72, radius = 10, top = 78 },
}

-- ARCHES: everything one walks on that is not ground. First and last point lie on ground, a berg or another deck;
-- free = the last point is an open end from which one jumps down.
Plan.ARCHES = {
	{ id = "SwallowBridge", d = "crown", kind = "bridge", width = 9, points = { v3(50, 68, -190), v3(20, 69, -187), v3(-10, 68, -190) } },
	{ id = "CreakBridge", d = "crown", kind = "bridge", width = 7, points = { v3(-102, 104, -260), v3(-90, 105, -260), v3(-78, 104, -260) } },
	{ id = "SnapBridge", d = "crown", kind = "bridge", width = 7, points = { v3(44, 104, -264), v3(56, 105, -264), v3(68, 104, -264) } },
	{ id = "QueensBalcony", d = "crown", kind = "deck", width = 12, points = { v3(-54, 142, -262), v3(-40, 142, -258), v3(-26, 142, -262) } },
	{ id = "HarpBridge", d = "ridge", kind = "bridge", width = 8, points = { v3(92, 18, -34), v3(110, 27, -35), v3(128, 32, -34) } },
	{ id = "RainbowArch", d = "ridge", kind = "arch", width = 9, points = { v3(196, 76, -56), v3(170, 74, -48), v3(144, 66, -38), v3(126, 60, -40) }, free = true },
	{ id = "HaloArch", d = "ridge", kind = "arch", width = 8, points = { v3(246, 30, 40), v3(256, 44, 16), v3(278, 58, -4) } },
	{ id = "BergBridgeA", d = "fjord", kind = "bridge", width = 8, points = { v3(66, 26, -114), v3(84, 26, -120), v3(102, 20, -126) } },
	{ id = "BergBridgeB", d = "fjord", kind = "bridge", width = 8, points = { v3(136, 20, -138), v3(149, 28, -148), v3(162, 30, -162) } },
	{ id = "BergBridgeC", d = "fjord", kind = "bridge", width = 8, points = { v3(178, 30, -178), v3(188, 35, -190), v3(198, 34, -204) } },
	{ id = "BergBridgeD", d = "fjord", kind = "bridge", width = 8, points = { v3(218, 34, -204), v3(236, 31, -190), v3(250, 22, -180) } },
	{ id = "SpoutWalk", d = "harbor", kind = "deck", width = 7, points = { v3(-190, 78, 226), v3(-180, 80, 214), v3(-196, 82, 204) } },
	{ id = "GlobeRing", d = "slopes", kind = "deck", width = 7, points = { v3(200, 84, 190), v3(222, 84, 212), v3(200, 84, 234), v3(178, 84, 212), v3(200, 84, 190) } },
	{ id = "BobDeck", d = "slopes", kind = "deck", width = 10, points = { v3(228, 88, 226), v3(236, 88, 226) } },
	{ id = "TrestleBridge", d = "slopes", kind = "bridge", width = 8, points = { v3(66, 35, 232), v3(92, 50, 256), v3(120, 40, 264) } },
	{ id = "FeatherWalk", d = "owl", kind = "bridge", width = 7, points = { v3(-176, 62, -90), v3(-150, 70, -82), v3(-126, 78, -74) } },
}
-- Three levels exactly above each other. The check looks the levels up itself, `levels` is what it has to find.
Plan.STACKS = {
	{ id = "S1 behind the falls", x = 20, z = -187, levels = { 2, 34, 69 } },
	{ id = "S2 berg bridge A", x = 84, z = -121, levels = { -20, 0, 26 } },
	{ id = "S3 berg bridge B", x = 149, z = -148, levels = { -20, 0, 28 } },
	{ id = "S4 berg bridge C", x = 189, z = -188, levels = { -20, 0, 34 } },
	{ id = "S5 berg bridge D", x = 230, z = -198, levels = { -20, 0, 32 } },
	{ id = "S6 inside the owl", x = -202, z = -20, levels = { 20, 94, 122 } },
	{ id = "S7 rainbow arch", x = 143, z = -36, levels = { 12, 44, 66 } },
	{ id = "S8 under the kettle", x = -186, z = 218.5, levels = { 23, 48, 79 } },
	{ id = "S9 snow globe", x = 200, z = 191, levels = { 39, 66, 84 } },
	{ id = "S10 trestle", x = 93, z = 256, levels = { 24, 37, 50 } },
}

-- PLACES ----------------------------------------------------------------------------------------------------------
Plan.PLAZA = { x = 8, z = 77, rx = 84, rz = 38 } -- the only place that may be flat, besides the ice
Plan.SPAWN = { x = 8, y = 2, z = 84, yaw = 9 }

-- `y` = ground at the slot, `foot` = radius of the base, `height` = over `y`. natural: the terrain itself is the landmark.
Plan.LANDMARK_SLOTS = {
	{ id = "SleepyComet", d = "fjord", x = -16, y = 0, z = -62, foot = 12, height = 118, main = true, sight = v3(-88, 108, -104) },
	{ id = "AuroraLighthouse", d = "fjord", x = 120, y = 20, z = -128, foot = 9, height = 72 },
	{ id = "TallKettle", d = "harbor", x = -206, y = 58, z = 228, foot = 19, height = 74 },
	{ id = "HushMountain", d = "owl", x = -202, y = 16, z = -20, foot = 84, height = 136, natural = true },
	{ id = "BlueCrown", d = "crown", x = -40, y = 0, z = -280, foot = 60, height = 172, natural = true },
	{ id = "GreatHorn", d = "ridge", x = 224, y = 76, z = -60, foot = 10, height = 84 },
	{ id = "SnowGlobe", d = "slopes", x = 200, y = 66, z = 212, foot = 30, height = 74 },
}
Plan.VIEW_POINTS = {
	{ id = "spawn", x = 8, y = 2, z = 84 },
	{ id = "Kettle Pad", x = -76, y = 30, z = 244 },
	{ id = "Tall Kettle", x = -186, y = 58, z = 244 },
	{ id = "Slope Pad", x = 262, y = 30, z = 116 },
	{ id = "Snow Globe", x = 176, y = 66, z = 200 },
	{ id = "Great Horn", x = 204, y = 76, z = -44 },
	{ id = "Glacier Pad", x = 100, y = 104, z = -262 },
	{ id = "lighthouse steps", x = 100, y = 6, z = -128 },
	{ id = "owl south wing", x = -190, y = 62, z = 56, blocked = true },
	{ id = "loop west", x = -121, y = 13, z = 0 },
	{ id = "back of the owl", x = -286, y = 34, z = 0, blocked = true },
}

-- Two spots of the small draft keep id, place and radius. `hidden` = +25 percent luck, stamp on first visit.
Plan.CATCH_SPOTS = {
	{ id = "lake_holes", d = "fjord", name = "Ice Holes", x = -22, y = 0, z = 8, radius = 16, anchorY = -0.2, anchorYaw = -158, hidden = false, home = { "plungo", "lunafin" } },
	{ id = "lake_ridge", d = "ridge", name = "Aurora Ridge", x = 76, y = 18, z = -34, radius = 14, anchorY = 18.4, anchorYaw = 150, hidden = false, home = { "auroo", "glaskrag" } },
	{ id = "lake_springs", d = "harbor", name = "Steam Springs", x = -132, y = 22, z = 166, radius = 14, anchorY = 22.4, anchorYaw = -40, hidden = false, home = { "chillop", "sealumi" } },
	{ id = "lake_globe", d = "slopes", name = "Snow Globe", x = 200, y = 66, z = 212, radius = 14, anchorY = 66.4, anchorYaw = 45, hidden = false, home = { "flurrbo", "glissy" } },
	{ id = "lake_owl", d = "owl", name = "Owl Loft", x = -200, y = 94, z = -20, radius = 12, anchorY = 94.4, anchorYaw = 90, hidden = true, home = { "mittsy", "hushoo" } },
	{ id = "lake_falls", d = "crown", name = "Hush Falls", x = 20, y = 2, z = -208, radius = 14, anchorY = 2.4, anchorYaw = 180, hidden = true, home = { "polaroo" } },
}
-- Weights as in the meadow: home 1 to 1.5, guest 0.5 to 1, 0 = not here. Every spot has a common, an uncommon and a rare one.
Plan.SPOT_WEIGHTS = {
	{ species = "chillop", lake_holes = 0.75, lake_ridge = 0, lake_springs = 1, lake_globe = 0, lake_owl = 0, lake_falls = 0.75 },
	{ species = "flurrbo", lake_holes = 0.5, lake_ridge = 0.5, lake_springs = 0, lake_globe = 1, lake_owl = 0.5, lake_falls = 0.5 },
	{ species = "mittsy", lake_holes = 0, lake_ridge = 0.75, lake_springs = 0.5, lake_globe = 0.5, lake_owl = 1, lake_falls = 0 },
	{ species = "plungo", lake_holes = 1, lake_ridge = 0, lake_springs = 0.75, lake_globe = 0, lake_owl = 0, lake_falls = 0.75 },
	{ species = "glissy", lake_holes = 0, lake_ridge = 0.75, lake_springs = 0, lake_globe = 1, lake_owl = 0.75, lake_falls = 0 },
	{ species = "sealumi", lake_holes = 0.75, lake_ridge = 0, lake_springs = 1.25, lake_globe = 0, lake_owl = 0, lake_falls = 0.75 },
	{ species = "hushoo", lake_holes = 0, lake_ridge = 0.75, lake_springs = 0, lake_globe = 0.75, lake_owl = 1.25, lake_falls = 0 },
	{ species = "lunafin", lake_holes = 1.25, lake_ridge = 0, lake_springs = 0.5, lake_globe = 0, lake_owl = 0, lake_falls = 0.75 },
	{ species = "auroo", lake_holes = 0, lake_ridge = 1.25, lake_springs = 0, lake_globe = 0.5, lake_owl = 0.75, lake_falls = 0 },
	{ species = "polaroo", lake_holes = 1, lake_ridge = 1, lake_springs = 1, lake_globe = 1, lake_owl = 1, lake_falls = 1.5 },
	{ species = "glaskrag", lake_holes = 0, lake_ridge = 1, lake_springs = 0, lake_globe = 0, lake_owl = 0, lake_falls = 0 }, -- only while the aurora burns
}
Plan.SELL_POINTS = {
	{ id = "Kiosk", d = "harbor", x = 40, y = 2, z = 64, yaw = 113 },
	{ id = "PipBot_Steam", d = "harbor", x = -108, y = 20.3, z = 180, yaw = -60 },
	{ id = "PipBot_Hoot", d = "owl", x = -206, y = 62, z = 50, yaw = 20 },
	{ id = "PipBot_Drip", d = "crown", x = 50, y = 0, z = -158, yaw = 180 },
	{ id = "PipBot_Scarf", d = "slopes", x = 174, y = 66, z = 194, yaw = 60 },
}
Plan.SELL_ROUTES = {
	{ spot = "lake_holes", to = "Kiosk", points = { v3(-22, 0, 8), v3(-4, 0, 42), v3(4, 2, 62), v3(34, 2, 66) } },
	{ spot = "lake_ridge", to = "Kiosk", points = { v3(76, 18, -34), v3(74, 18, -12), v3(74, 2, 44), v3(46, 2, 62) } },
	{ spot = "lake_springs", to = "PipBot_Steam", points = { v3(-132, 22, 166), v3(-112, 20.9, 178) } },
	{ spot = "lake_globe", to = "PipBot_Scarf", points = { v3(200, 66, 212), v3(180, 66, 198) } },
	{ spot = "lake_owl", to = "PipBot_Hoot", points = { v3(-200, 94, -20), v3(-202, 94, -41), v3(-210.9, 89.9, -39.9), v3(-218.9, 85.8, -35.1), v3(-224.4, 81.7, -27.1), v3(-226.2, 77.6, -17.2), v3(-223.6, 73.4, -7.1), v3(-216.9, 69.3, 1.3), v3(-207, 65.2, 6.4), v3(-195.6, 61.1, 6.9), v3(-200, 62, 26), v3(-206, 62, 46) } },
	{ spot = "lake_falls", to = "PipBot_Drip", points = { v3(20, 2, -208), v3(20, 2, -188), v3(20, 0, -172), v3(30, 0, -162), v3(46, 0, -158) } },
}
Plan.LANDING_PADS = {
	{ id = "HarborPad", d = "harbor", x = -34, y = 2, z = 80, radius = 15, approach = "from the south over the terraces, main pad" },
	{ id = "GlacierPad", d = "crown", x = 100, y = 104, z = -262, radius = 15, approach = "from the north-east over the frozen sea" },
	{ id = "SlopePad", d = "slopes", x = 262, y = 30, z = 116, radius = 15, approach = "from the east, below the Great Horn" },
	{ id = "KettlePad", d = "harbor", x = -76, y = 30, z = 244, radius = 15, approach = "from the south-west, past the steam of the kettle" },
}

Plan.SET_PIECES = {
	{ id = "CocoaMarket", d = "harbor", x = 30, y = 2, z = 96, size = v3(34, 14, 20), what = "nine stalls round a cocoa kettle, lantern strings" },
	{ id = "BathHouse", d = "harbor", x = -152, y = 22, z = 160, size = v3(22, 18, 16), what = "steam house with round windows and a towel line" },
	{ id = "SledStation", d = "harbor", x = -30, y = 2.5, z = 136, size = v3(26, 13, 12), what = "platform and arched roof of the sled train" },
	{ id = "ShipSnuggle", d = "fjord", x = 204, y = 0, z = -138, size = v3(60, 48, 20), what = "wooden toy ship, tilted 12 degrees, frozen in, the hull is a playground" },
	{ id = "SkateRink", d = "fjord", x = 26, y = 0, z = -50, size = v3(44, 6, 30), what = "swept rink with lantern poles and a snow pal band" },
	{ id = "WhaleWindow", d = "fjord", x = 246, y = -20, z = -196, size = v3(32, 15, 32), what = "round room under the ice, the lake whale swims past every 40 s" },
	{ id = "FeatherRibs", d = "owl", x = -150, y = 11.1, z = 44, size = v3(30, 26, 12), what = "five feather-shaped ice arches over the west path" },
	{ id = "OwlHall", d = "owl", x = -202, y = 20, z = -20, size = v3(40, 34, 40), what = "hall with a snow owl clock, carpets and a hanging nest lamp" },
	{ id = "PineTown", d = "owl", x = -250, y = 30, z = 96, size = v3(40, 24, 30), what = "four huts in giant snow pines" },
	{ id = "FrozenFalls", d = "crown", x = 20, y = 0, z = -174, size = v3(38, 104, 12), what = "frozen fall in three curtains, one can walk behind it" },
	{ id = "SeracStreet", d = "crown", x = -240, y = 74.3, z = -238, size = v3(50, 26, 40), what = "leaning ice towers along the icefall climb" },
	{ id = "IceOrgan", d = "crown", x = 20, y = 2, z = -228, size = v3(18, 20, 6), what = "wall of icicle pipes in the falls cave" },
	{ id = "ChimeForest", d = "ridge", x = 214, y = 24.4, z = 72, size = v3(100, 34, 60), what = "forty trees of crystal ice, each with a note" },
	{ id = "IceHarp", d = "ridge", x = 110, y = 27, z = -35, size = v3(30, 26, 6), what = "strings of ice above the Harp Bridge" },
	{ id = "BlueCrack", d = "ridge", x = 150, y = 6.9, z = 8, size = v3(160, 50, 28), what = "blue crevasse with a brook, warm lamps in the walls" },
	{ id = "BobTower", d = "slopes", x = 232, y = 65.3, z = 226, size = v3(14, 24, 14), what = "start tower of the bobsled tube" },
	{ id = "SnowPalParade", d = "slopes", x = 110, y = 24.8, z = 230, size = v3(50, 12, 30), what = "twenty snow pals in a row, each with another hat" },
	{ id = "IglooRow", d = "slopes", x = 160, y = 24.4, z = 152, size = v3(40, 10, 16), what = "five igloos with doors one can use" },
}
Plan.HIDEOUTS = {
	{ id = "CocoaBench", d = "harbor", x = -88, y = 9.2, z = 16, find = "the bench of the small draft" },
	{ id = "WarmCellar", d = "harbor", x = -200, y = 24, z = 222, find = "tunnel behind the pool of the Steam Springs, under the kettle" },
	{ id = "SpoutNest", d = "harbor", x = -196, y = 82, z = 204, find = "end of the Spout Walk, look down the pour" },
	{ id = "TowelLoft", d = "harbor", x = -262, y = 34.6, z = 172, find = "shelf at the back door of the Warm Cellar" },
	{ id = "CometBelly", d = "fjord", x = -16, y = -20, z = -62, find = "under the comet, its belly is warm" },
	{ id = "CaptainsCabin", d = "fjord", x = 204, y = -20, z = -138, find = "hatch in the hull, lift down" },
	{ id = "Tailend", d = "fjord", x = -70, y = 74, z = -90, find = "island in the tail, only by snow cannon" },
	{ id = "FarBerg", d = "fjord", x = 254, y = 28, z = -242, find = "the last berg, only by snow cannon" },
	{ id = "OwlNest", d = "owl", x = -204, y = 135.5, z = 2, find = "between the ears, through the chimney in the loft" },
	{ id = "Featherfloe", d = "owl", x = -120, y = 78, z = -72, find = "over the Feather Walk" },
	{ id = "SnoreHollow", d = "owl", x = -286, y = 32.9, z = -20, find = "behind the owl, one hears it snore" },
	{ id = "NorthWing", d = "owl", x = -206, y = 62, z = -92, find = "shelf under the wing, by puff from the back path" },
	{ id = "Moulin", d = "crown", x = 34, y = 4, z = -222, find = "blue shaft with a spiral slide, from the top of the glacier" },
	{ id = "WhisperCrack", d = "crown", x = -60, y = 2, z = -194, find = "narrow tunnel out of the cave" },
	{ id = "CreakBottom", d = "crown", x = -88, y = 66, z = -246, find = "floor of the west crevasse, a geyser brings one back" },
	{ id = "QueensBalcony", d = "crown", x = -40, y = 142, z = -258, find = "the highest place of the game" },
	{ id = "EchoGallery", d = "ridge", x = 144, y = 12, z = -40, find = "tunnel from the crack to the lake" },
	{ id = "Mooncrumb", d = "ridge", x = 170, y = 58, z = 44, find = "floating island over the crack" },
	{ id = "CrackCellar", d = "ridge", x = 256, y = 10.4, z = 12, find = "behind the frozen fall at the end of the crack" },
	{ id = "HaloSeat", d = "ridge", x = 256, y = 44, z = 16, find = "top of the Halo Arch" },
	{ id = "GlobeCellar", d = "slopes", x = 200, y = 40, z = 212, find = "tunnel under the globe, one sees the gears that make it snow" },
	{ id = "GlobeRing", d = "slopes", x = 200, y = 84, z = 234, find = "balcony round the globe" },
	{ id = "TrestleCamp", d = "slopes", x = 94, y = 24, z = 252, find = "sled tunnel below the trestle bridge" },
	{ id = "LastIgloo", d = "slopes", x = 176, y = 31.8, z = 156, find = "the igloo with a second room" },
}

-- Scenes: `count` aliens do something together. Acts use the names of docs/welt/pompom_meadow_leben.md.
Plan.SCENE_ANCHORS = {
	{ id = "harbor_kettle_band", d = "harbor", x = 20, y = 2.2, z = 104, count = 4, day = "band", night = "band", prop = "stage of three mugs" },
	{ id = "harbor_cocoa_queue", d = "harbor", x = 46, y = 2, z = 88, count = 5, day = "queue", night = "sit", prop = "cocoa cart" },
	{ id = "harbor_big_bath", d = "harbor", x = -100, y = 11, z = 138, count = 5, day = "splash", night = "splash", prop = "towels, rubber duck" },
	{ id = "harbor_lantern_party", d = "harbor", x = -52, y = 4.6, z = 104, count = 5, day = "wreath", night = "circle_dance", prop = "lanterns to hang" },
	{ id = "harbor_nap_pile", d = "harbor", x = -178, y = 46, z = 214, count = 4, day = "sit", night = "nap", prop = "warm stones" },
	{ id = "harbor_snowball_targets", d = "harbor", x = 0, y = 21.6, z = 186, count = 4, day = "throw", night = "stargaze", prop = "three wobbling targets" },
	{ id = "fjord_skate_circle", d = "fjord", x = 26, y = 0, z = -50, count = 6, day = "skate_circle", night = "skate_circle", prop = "swept rink" },
	{ id = "fjord_bubble_fishing", d = "fjord", x = 58, y = 0, z = -134, count = 4, day = "bubble_fishing", night = "bubble_fishing", prop = "stools, rods with bubble rings" },
	{ id = "fjord_pal_race", d = "fjord", x = -50, y = 0, z = -156, count = 5, day = "belly_race", night = "parade", prop = "flags" },
	{ id = "fjord_ship_crew", d = "fjord", x = 198, y = 0, z = -120, count = 5, day = "climb_and_wave", night = "circle_dance", prop = "ropes, bell" },
	{ id = "fjord_comet_lullaby", d = "fjord", x = -2, y = 0, z = -44, count = 5, day = "sit", night = "nap", prop = "blankets" },
	{ id = "fjord_bay_hockey", d = "fjord", x = 246, y = 0, z = -122, count = 6, day = "tag", night = "tag", prop = "two goals, a soft puck" },
	{ id = "fjord_berg_divers", d = "fjord", x = 226, y = 0, z = -246, count = 4, day = "jump_in_turn", night = "sit", prop = "ice hole H6" },
	{ id = "owl_scarf_knit", d = "owl", x = -190, y = 20, z = -8, count = 4, day = "sit", night = "nap", prop = "one very long scarf" },
	{ id = "owl_feather_tag", d = "owl", x = -142, y = 6.6, z = 62, count = 4, day = "tag", night = "circle_dance", prop = "FeatherRibs" },
	{ id = "owl_wing_watch", d = "owl", x = -188, y = 62, z = 52, count = 4, day = "sit", night = "stargaze", prop = "bench, telescope" },
	{ id = "owl_pine_lamps", d = "owl", x = -238, y = 30, z = 104, count = 4, day = "wreath", night = "parade", prop = "lamp ladder" },
	{ id = "owl_hide_seek", d = "owl", x = -270, y = 25.3, z = -100, count = 5, day = "hide_seek", night = "nap", prop = "seven snow lumps" },
	{ id = "crown_icicle_choir", d = "crown", x = 8, y = 2, z = -218, count = 4, day = "band", night = "band", prop = "IceOrgan" },
	{ id = "crown_pal_builders", d = "crown", x = -6, y = 100.1, z = -240, count = 5, day = "build_snow_pal", night = "sit", prop = "snow pal that grows, 9 high when done" },
	{ id = "crown_ledge_slide", d = "crown", x = -68, y = 34, z = -184, count = 4, day = "belly_race", night = "parade", prop = "none" },
	{ id = "crown_serac_picnic", d = "crown", x = -240, y = 73.7, z = -236, count = 4, day = "picnic", night = "stargaze", prop = "blanket, thermos" },
	{ id = "crown_aurora_camp", d = "crown", x = 78, y = 104.4, z = -244, count = 5, day = "sit", night = "stargaze", prop = "tents in warm colours" },
	{ id = "ridge_harp_players", d = "ridge", x = 90, y = 18, z = -28, count = 3, day = "band", night = "band", prop = "IceHarp" },
	{ id = "ridge_chime_dance", d = "ridge", x = 216, y = 27.4, z = 80, count = 5, day = "circle_dance", night = "circle_dance", prop = "ring of ten trees" },
	{ id = "ridge_crack_boats", d = "ridge", x = 176, y = 2.3, z = 10, count = 4, day = "float_boats", night = "float_boats", prop = "paper boats, lights at night" },
	{ id = "ridge_aurora_watch", d = "ridge", x = 206, y = 76, z = -58, count = 5, day = "sit", night = "stargaze", prop = "cushions, always looks north" },
	{ id = "slopes_sled_race", d = "slopes", x = 232, y = 65.8, z = 200, count = 5, day = "sled_race", night = "sled_race", prop = "start gate" },
	{ id = "slopes_pal_contest", d = "slopes", x = 110, y = 24.8, z = 230, count = 5, day = "build_snow_pal", night = "circle_dance", prop = "ribbons" },
	{ id = "slopes_puff_party", d = "slopes", x = 172, y = 33.3, z = 160, count = 5, day = "jump_in_turn", night = "jump_in_turn", prop = "four snow puffs" },
	{ id = "slopes_globe_visitors", d = "slopes", x = 206, y = 66, z = 200, count = 4, day = "sit", night = "nap", prop = "tiny Bubble Meadow" },
	{ id = "slopes_cocoa_stop", d = "slopes", x = 152, y = 21.8, z = 128, count = 4, day = "queue", night = "sit", prop = "second cocoa cart" },
}

-- Residents: 13. `stops` = day, evening, night. Quests give 60 to 80 stardust and use Economy.worldMult.
Plan.RESIDENTS = {
	{ id = "cocoa_joe", d = "harbor", name = "Cocoa Joe", x = 34, y = 2, z = 92, does = "stirs the kettle", quest = "Find 5 marshmallows", stardust = 60 },
	{ id = "mimi_steam", d = "harbor", name = "Mimi Steam", x = -120, y = 19.8, z = 152, does = "hands out towels", quest = "Catch 3 Chillop", stardust = 70 },
	{ id = "conductor_toot", d = "harbor", name = "Conductor Toot", x = -34, y = 8.6, z = 128, does = "rides on the sled train", quest = "Ride a whole round", stardust = 60 },
	{ id = "skipper_slide", d = "fjord", name = "Skipper Slide", x = 6, y = 0, z = -26, does = "skates in eights", quest = "Skate through 10 gates", stardust = 60 },
	{ id = "keeper_glow", d = "fjord", name = "Keeper Glow", x = 130, y = 20, z = -120, does = "polishes the lamp of the lighthouse", quest = "Watch one sighting", stardust = 80 },
	{ id = "captain_snuggle", d = "fjord", name = "Captain Snuggle", x = 214, y = 0, z = -122, does = "waits for the thaw, is in no hurry", quest = "Catch 3 Plungo", stardust = 70 },
	{ id = "bluebelle", d = "fjord", name = "Bluebelle", x = 238, y = -20, z = -192, does = "sings with the lake whale", quest = "Repeat her melody", stardust = 80 },
	{ id = "pinny", d = "owl", name = "Pinny", x = -196, y = 20, z = -30, does = "winds up the owl clock", quest = "Repair 5 lamps", stardust = 70 },
	{ id = "shard", d = "crown", name = "Shard", x = -52, y = 102.2, z = -236, does = "measures the glacier with a ruler", quest = "Collect 15 shards", stardust = 60 },
	{ id = "doctor_drip", d = "crown", name = "Doctor Drip", x = 36, y = 0, z = -162, does = "counts icicles, starts again", quest = "Find 2 hidden spots", stardust = 80 },
	{ id = "harpa", d = "ridge", name = "Harpa", x = 188, y = 23.9, z = 62, does = "tunes the chime trees", quest = "Play 5 trees in order", stardust = 70 },
	{ id = "frosty_fred", d = "slopes", name = "Frosty Fred", x = 118, y = 24.6, z = 216, does = "snow pal, looks for a nose", quest = "Find his nose", stardust = 70 },
	{ id = "baker_bun", d = "slopes", name = "Baker Bun", x = 158, y = 23.8, z = 128, does = "sells star waffles", quest = "Catch 3 Flurrbo", stardust = 70 },
}
Plan.RESIDENT_ROUTES = {
	{ id = "cocoa_joe", points = { v3(34, 2, 92), v3(8, 2, 84), v3(0, 8, 122), v3(-30, 8.5, 130) } },
	{ id = "mimi_steam", points = { v3(-120, 19.8, 152), v3(-88, 17, 160), v3(-60, 9, 128), v3(-88, 17, 160) } },
	{ id = "conductor_toot", points = { v3(-34, 8.6, 128), v3(0, 8, 122), v3(56, 9, 134), v3(150, 22, 122) } },
	{ id = "skipper_slide", points = { v3(6, 0, -26), v3(26, 0, -56), v3(-46, 0, -100), v3(-40, 0, -40) } },
	{ id = "keeper_glow", points = { v3(130, 20, -120), v3(96, 0, -130), v3(82, 0, -146), v3(96, 0, -130) } },
	{ id = "captain_snuggle", points = { v3(214, 0, -122), v3(232, 0, -140), v3(222, 0, -160), v3(186, 0, -142) } },
	{ id = "bluebelle", points = { v3(238, -20, -192), v3(206, -20, -206), v3(166, -20, -160), v3(204, -20, -138) } },
	{ id = "pinny", points = { v3(-196, 20, -30), v3(-150, 20, -20), v3(-121, 13, 0), v3(-128, 16, 70) } },
	{ id = "shard", points = { v3(-52, 102.2, -236), v3(6, 104, -250), v3(46, 104, -264), v3(84, 104, -262) } },
	{ id = "doctor_drip", points = { v3(36, 0, -162), v3(20, 0, -172), v3(20, 2, -196), v3(-40, 0, -150) } },
	{ id = "harpa", points = { v3(188, 23.9, 62), v3(222, 28, 88), v3(256, 30, 108), v3(176, 17, 38) } },
	{ id = "frosty_fred", points = { v3(118, 24.6, 216), v3(148, 54, 204), v3(172, 66, 210), v3(106, 40, 208) } },
	{ id = "baker_bun", points = { v3(158, 23.8, 128), v3(222, 40, 136), v3(150, 22, 122), v3(108, 14, 140) } },
}

-- Toys. kind: slide, lift, launch, lane, boat, spin, zip. Slides and launches are guided on the client.
Plan.TOYS = {
	{ id = "SL-01 Moulin Slide", d = "crown", kind = "slide", tube = true, width = 5, seconds = 6, points = { v3(34, 104, -232), v3(43, 93, -222), v3(34, 82, -213), v3(25, 71, -222), v3(34, 60, -231), v3(43, 49, -222), v3(34, 38, -213), v3(25, 27, -222), v3(34, 16, -231), v3(42, 6, -222), v3(34, 2, -214) } },
	{ id = "SL-02 Feather Slide", d = "owl", kind = "slide", width = 6, seconds = 5, points = { v3(-184, 62, 62), v3(-168, 54, 76), v3(-150, 42, 84), v3(-132, 28, 88), v3(-114, 14, 92), v3(-96, 6, 96) } },
	{ id = "SL-03 Pool Hop", d = "harbor", kind = "slide", width = 6, seconds = 4, points = { v3(-176, 56, 200), v3(-160, 45, 186), v3(-148, 36, 176), v3(-134, 23, 172) } },
	{ id = "SL-04 Bobsled Tube", d = "slopes", kind = "slide", tube = true, width = 7, seconds = 9, points = { v3(232, 88, 226), v3(262, 76, 226), v3(276, 68, 200), v3(262, 60, 172), v3(230, 52, 160), v3(196, 44, 166), v3(160, 34, 152), v3(124, 24, 132), v3(92, 14, 112), v3(66, 4.1, 100) } },
	{ id = "SL-05 Horn Run", d = "ridge", kind = "slide", tube = true, width = 7, seconds = 6, points = { v3(200, 76, -72), v3(180, 62, -84), v3(156, 46, -88), v3(130, 28, -82), v3(112, 12, -92), v3(92, 0, -104) } },
	{ id = "SL-06 Falls Chute", d = "crown", kind = "slide", tube = true, width = 6, seconds = 6, points = { v3(84, 104, -226), v3(92, 88, -204), v3(80, 70, -186), v3(64, 50, -172), v3(76, 30, -158), v3(100, 14, -154), v3(122, 1, -160) } },
	{ id = "SD-01 Globe Sled Run", d = "slopes", kind = "lane", width = 14, seconds = 8, points = { v3(178, 66, 196), v3(150, 35.9, 176), v3(118, 16, 162), v3(84, 7.1, 146) } },
	{ id = "SD-02 South Sled Run", d = "slopes", kind = "lane", width = 14, seconds = 6, points = { v3(174, 66, 228), v3(146, 30.8, 238), v3(122, 30, 248) } },
	{ id = "SK-01 Big Eight", d = "fjord", kind = "lane", width = 14, seconds = 18, points = { v3(-4, 0, -30), v3(48, 0, -56), v3(82, 0, -100), v3(46, 0, -144), v3(-20, 0, -118), v3(-50, 0, -60), v3(-4, 0, -30) } },
	{ id = "SK-02 Bay Sweep", d = "fjord", kind = "lane", width = 14, seconds = 10, points = { v3(156, 0, -120), v3(180, 0, -108), v3(236, 0, -106), v3(272, 0, -150), v3(280, 0, -200) } },
	{ id = "GL-01 Geyser", d = "crown", kind = "lift", seconds = 3, points = { v3(104, 34, -180), v3(104, 68, -194) } },
	{ id = "GL-02 Geyser", d = "crown", kind = "lift", seconds = 3, points = { v3(-118, 68, -188), v3(-118, 104, -208) } },
	{ id = "GL-03 Crown Breath", d = "crown", kind = "lift", seconds = 4, points = { v3(-32, 104, -246), v3(-34, 142, -259) } },
	{ id = "GL-04 Creak Geyser", d = "crown", kind = "lift", seconds = 3, points = { v3(-88, 66, -250), v3(-76, 107.5, -248) } },
	{ id = "GL-05 Owl Chimney", d = "owl", kind = "lift", seconds = 3, points = { v3(-212, 94, -20), v3(-204, 121.3, -16) } },
	{ id = "GL-06 Lighthouse Lift", d = "fjord", kind = "lift", seconds = 4, points = { v3(120, -20, -128), v3(120, 20, -118) } },
	{ id = "GL-07 Ship Hatch", d = "fjord", kind = "lift", seconds = 3, points = { v3(204, -20, -138), v3(204, 0, -138) } },
	{ id = "GL-08 Crack Geyser", d = "ridge", kind = "lift", seconds = 3, points = { v3(150, 7, 10), v3(150, 44, -12) } },
	{ id = "GL-09 Tea Steam", d = "harbor", kind = "lift", seconds = 4, points = { v3(-160, 34, 192), v3(-186, 80, 220) } },
	{ id = "GL-10 Cake Geyser", d = "fjord", kind = "lift", seconds = 3, points = { v3(208, 0, -234), v3(208, 34, -222) } },
	{ id = "GL-11 Echo Lift", d = "ridge", kind = "lift", seconds = 3, points = { v3(144, 12, -40), v3(152, 44, -26) } },
	{ id = "GL-12 Bob Tower Lift", d = "slopes", kind = "lift", seconds = 3, points = { v3(232, 66, 216), v3(232, 88, 222) } },
	{ id = "PF-01 Snow Puff", d = "owl", kind = "launch", arc = 12, seconds = 1.2, points = { v3(-236, 7.7, -124), v3(-212, 62, -92) } },
	{ id = "PF-02 Snow Puff", d = "ridge", kind = "launch", arc = 14, seconds = 1.3, points = { v3(186, 20.9, 50), v3(174, 58, 44) } },
	{ id = "PF-03 Snow Puff", d = "slopes", kind = "launch", arc = 12, seconds = 1.2, points = { v3(208, 66, 224), v3(200, 84, 234) } },
	{ id = "PF-04 Snow Puff", d = "harbor", kind = "launch", arc = 10, seconds = 1, points = { v3(-88, 17, 160), v3(-112, 24, 190) } },
	{ id = "PF-05 Snow Puff", d = "fjord", kind = "launch", arc = 9, seconds = 1, points = { v3(-46, 0, -106), v3(-64, 14, -112) } },
	{ id = "SC-01 Snow Cannon", d = "fjord", kind = "launch", arc = 34, seconds = 2.4, points = { v3(-20, 0, -96), v3(-70, 74, -90) } },
	{ id = "SC-02 Snow Cannon", d = "fjord", kind = "launch", arc = 30, seconds = 2, points = { v3(206, 34, -220), v3(254, 28, -242) } },
	{ id = "SC-03 Harbor Cannon", d = "harbor", kind = "launch", arc = 50, seconds = 3, points = { v3(62, 2, 92), v3(150, 37.2, 180) } },
	{ id = "ZP-01 Lantern Line", d = "ridge", kind = "zip", seconds = 8, points = { v3(200, 76, -40), v3(140, 48, 8), v3(80, 22, 60), v3(52, 2, 84) } },
	{ id = "ZP-02 Balcony Zip", d = "crown", kind = "zip", seconds = 9, points = { v3(-26, 142, -262), v3(30, 100, -210), v3(80, 56, -160), v3(112, 20, -134) } },
	{ id = "BT-01 Ice Sail Boat", d = "fjord", kind = "boat", seconds = 0, points = { v3(-60, 0, 22), v3(-40, 0, 34) } },
	{ id = "BT-02 Ice Sail Boat", d = "fjord", kind = "boat", seconds = 0, points = { v3(150, 0, -122), v3(164, 0, -112) } },
	{ id = "SP-01 Spinning Mug", d = "harbor", kind = "spin", seconds = 0, points = { v3(66, 2, 82), v3(66, 2, 82) } },
	{ id = "SP-02 Spinning Floe", d = "fjord", kind = "spin", seconds = 0, points = { v3(-34, 0, -118), v3(-34, 0, -118) } },
}

-- Small things that answer. Together with toys, scenes and shards at most 30 studs apart everywhere.
Plan.REACTIVES = {
	{ id = "FogHorn", d = "harbor", x = 58, y = 2, z = 72, does = "toots, steam ring" },
	{ id = "LanternPost", d = "harbor", x = -14, y = 2.8, z = 106, does = "hang up a lantern, it glows until dawn" },
	{ id = "MarshmallowPit", d = "harbor", x = 62, y = 7.7, z = 120, does = "soft jump" },
	{ id = "SnowPalKit", d = "harbor", x = -62, y = 2, z = 74, does = "build a snow pal with others" },
	{ id = "SteamVents", d = "harbor", x = -134, y = 32.9, z = 206, does = "puff rings when stepped on" },
	{ id = "DuckPool", d = "harbor", x = -160, y = 34, z = 192, does = "ducks race down the brook" },
	{ id = "PineShake", d = "harbor", x = -32, y = 5.7, z = 182, does = "pine drops its snow" },
	{ id = "HotStones", d = "harbor", x = -118, y = 33, z = 246, does = "sit, get steaming hair" },
	{ id = "KettleWhistle", d = "harbor", x = -236, y = 59.2, z = 236, does = "the Tall Kettle whistles a tune" },
	{ id = "ScarfPines", d = "harbor", x = -180, y = 44, z = 284, does = "pines swap scarves" },
	{ id = "SouthDrums", d = "harbor", x = 0, y = 12.6, z = 240, does = "ice barrels, four notes" },
	{ id = "SnowSwing", d = "harbor", x = -14, y = 18.5, z = 276, does = "swing for two" },
	{ id = "TreatBell", d = "harbor", x = 2, y = 1.2, z = 54, does = "ring it, the nearest pal comes running" },
	{ id = "ChimePlates", d = "fjord", x = 70, y = 0, z = -62, does = "seven ice plates, seven notes" },
	{ id = "PenguinBowling", d = "fjord", x = -76, y = 0, z = -136, does = "snow pins stand up again and bow" },
	{ id = "BubbleHole", d = "fjord", x = 178, y = 0, z = -118, does = "bubble rises and freezes" },
	{ id = "FrostFlowers", d = "fjord", x = 6, y = 0, z = -108, does = "ice flowers open round the skates" },
	{ id = "CrackMelody", d = "fjord", x = -52, y = 0, z = -66, does = "the ice sings and a light runs through a crack" },
	{ id = "ShoreIcicles", d = "ridge", x = 58, y = 0.6, z = 4, does = "icicle fence, breaks softly and grows back" },
	{ id = "SnowOwlets", d = "owl", x = -150, y = 33.5, z = -72, does = "three stone owlets turn their heads" },
	{ id = "PineLamps", d = "owl", x = -270, y = 9.9, z = 124, does = "lamps go on one after another" },
	{ id = "FluffDrift", d = "owl", x = -176, y = 5.5, z = 104, does = "deep powder, leaves a figure" },
	{ id = "HootStone", d = "owl", x = -262, y = 7.4, z = 44, does = "answers every emote with a hoot" },
	{ id = "IcicleComb", d = "owl", x = -190, y = 3.5, z = -128, does = "icicles sing when one runs along" },
	{ id = "OwlDoorMat", d = "owl", x = -124, y = 13.2, z = 4, does = "wipe your feet, the door hoots" },
	{ id = "SnowGeyser", d = "owl", x = -246, y = 87.4, z = -66, does = "small puff that lifts a hat of snow" },
	{ id = "SeracBells", d = "crown", x = -206, y = 40.6, z = -204, does = "leaning tower rings" },
	{ id = "WindFlags", d = "crown", x = -124, y = 99.2, z = -284, does = "flags snap towards the player" },
	{ id = "MeltLadle", d = "crown", x = -62, y = 109.7, z = -270, does = "drink, breath glitters for 20 s" },
	{ id = "CrownMirror", d = "crown", x = 8, y = 104.6, z = -278, does = "shows the player as a snow pal" },
	{ id = "LedgeChimes", d = "crown", x = -4, y = 34, z = -184, does = "icicle curtain" },
	{ id = "SeracMaze", d = "crown", x = -186, y = 83.7, z = -232, does = "ice towers light up in the order one walks" },
	{ id = "RulerPole", d = "crown", x = -250, y = 68, z = -222, does = "measures the player" },
	{ id = "FrostDoor", d = "crown", x = -178, y = 35.5, z = -186, does = "breath draws a flower on the ice" },
	{ id = "PadFlags", d = "crown", x = 116, y = 106.1, z = -236, does = "waves when a rocket lands" },
	{ id = "WarmLamp", d = "ridge", x = 110, y = 1.3, z = -56, does = "lamp in the crack wall brightens" },
	{ id = "EchoWall", d = "ridge", x = 220, y = 4.5, z = 12, does = "repeats the last emote" },
	{ id = "HornVent", d = "ridge", x = 240, y = 76, z = -44, does = "stand in the wind of the horn" },
	{ id = "ChimeRing", d = "ridge", x = 238, y = 37.5, z = 56, does = "ten trees play a chord" },
	{ id = "RimBench", d = "ridge", x = 286, y = 36.2, z = 60, does = "sit, clouds below" },
	{ id = "WhalebackSwing", d = "ridge", x = 118, y = 32.2, z = 74, does = "swing on the hill" },
	{ id = "FlowerCrystals", d = "ridge", x = 126, y = 6, z = 14, does = "crystals turn towards the player" },
	{ id = "SledDogs", d = "slopes", x = 124, y = 15.7, z = 126, does = "snow lumps that turn out to be sleeping pals" },
	{ id = "GateBell", d = "slopes", x = 250, y = 18.7, z = 150, does = "starts a sled race" },
	{ id = "PuffField", d = "slopes", x = 214, y = 38, z = 158, does = "twelve bouncy snow puffs" },
	{ id = "SnowRoller", d = "slopes", x = 140, y = 13.6, z = 276, does = "push a ball, it grows" },
	{ id = "HatStand", d = "slopes", x = 96, y = 37.5, z = 206, does = "wear a hat for 20 s" },
	{ id = "EmberBowl", d = "owl", x = -240, y = 38.1, z = -172, does = "warm bowl, snowflakes turn to sparks" },
	{ id = "FeatherCurl", d = "owl", x = -240, y = 106, z = 0, does = "ice feather bends and flicks one gently on" },
	{ id = "PadLanterns", d = "harbor", x = -58, y = 24.7, z = 250, does = "lanterns rise when a rocket leaves" },
	{ id = "MittenSqueeze", d = "fjord", x = 182, y = 0, z = -184, does = "mitten-shaped berg handle, squeeze it and it snows" },
	{ id = "PineBand", d = "slopes", x = 242, y = 18.2, z = 118, does = "three pines clap with their branches" },
	{ id = "ShelfLedge", d = "owl", x = -210, y = 25, z = 150, does = "icicle xylophone under the ledge" },
	{ id = "FoamCorner", d = "fjord", x = 170, y = 6.5, z = -270, does = "frozen foam that squeaks" },
	{ id = "ShoreOwlet", d = "owl", x = -90, y = 3.8, z = -30, does = "tiny stone owl, waddles after the player for 6 s" },
	{ id = "IceTelescope", d = "fjord", x = 280, y = 0, z = -150, does = "shows the last announced place" },
	{ id = "TobogganPile", d = "slopes", x = 40, y = 23.4, z = 210, does = "free toboggan, comes back by itself" },
	{ id = "RimWindow", d = "fjord", x = 290, y = 7, z = -90, does = "look through a slab of clear ice" },
	{ id = "SnowDoorway", d = "owl", x = -140, y = 12.8, z = -140, does = "snow curtain, one leaves a hole in the own shape" },
	{ id = "StarSled", d = "slopes", x = 220, y = 18.6, z = 280, does = "sled swing for three" },
	{ id = "GiggleDrift", d = "harbor", x = -110, y = 21.4, z = 280, does = "drift that giggles and sinks in" },
	{ id = "WestTelescope", d = "owl", x = -290, y = 1.8, z = 70, does = "looks over the clouds" },
	{ id = "IcicleOrgan", d = "crown", x = -280, y = 42.1, z = -200, does = "icicles play a scale" },
	{ id = "BeakKnocker", d = "owl", x = -140, y = 18.5, z = -20, does = "door knocker, the owl blinks" },
	{ id = "EdgeBench", d = "slopes", x = 272, y = 24.8, z = 256, does = "sit, telescope" },
}

-- 3 small ones (pebble), one big (star), only at night (twinkle), five in the air (trail). Worth as in the meadow.
Plan.SHARDS = {
	{ id = "01", d = "harbor", kind = "pebble", x = -46, y = 3.4, z = 54 },
	{ id = "02", d = "harbor", kind = "pebble", x = 74, y = 5.7, z = 104 },
	{ id = "03", d = "harbor", kind = "pebble", x = -140, y = 9.6, z = 130 },
	{ id = "04", d = "harbor", kind = "pebble", x = -66, y = 10.5, z = 184 },
	{ id = "05", d = "harbor", kind = "pebble", x = 30, y = 8.6, z = 156 },
	{ id = "06", d = "harbor", kind = "star", x = -284, y = 33, z = 206 },
	{ id = "07", d = "harbor", kind = "star", x = 30, y = 1.9, z = 284 },
	{ id = "08", d = "harbor", kind = "twinkle", x = -148, y = 44, z = 250 },
	{ id = "09", d = "fjord", kind = "pebble", x = 40, y = 0, z = -104 },
	{ id = "10", d = "fjord", kind = "pebble", x = -100, y = 0, z = -100 },
	{ id = "11", d = "fjord", kind = "pebble", x = 20, y = 0, z = -4 },
	{ id = "12", d = "fjord", kind = "pebble", x = 214, y = 0, z = -172 },
	{ id = "13", d = "fjord", kind = "star", x = 284, y = 0, z = -240 },
	{ id = "14", d = "fjord", kind = "star", x = 150, y = 0, z = -190 },
	{ id = "15", d = "fjord", kind = "star", x = -64, y = 14, z = -112 },
	{ id = "16", d = "fjord", kind = "trail", x = -34, y = 0, z = -78 },
	{ id = "17", d = "fjord", kind = "trail", x = 240, y = 0, z = -190 },
	{ id = "18", d = "owl", kind = "pebble", x = -160, y = 5.7, z = -100 },
	{ id = "19", d = "owl", kind = "pebble", x = -250, y = 6.3, z = 64 },
	{ id = "20", d = "owl", kind = "pebble", x = -152, y = 5.4, z = 90 },
	{ id = "21", d = "owl", kind = "star", x = -290, y = 8.2, z = -140 },
	{ id = "22", d = "owl", kind = "star", x = -204, y = 62, z = -92 },
	{ id = "23", d = "owl", kind = "twinkle", x = -200, y = 129.2, z = -44 },
	{ id = "24", d = "crown", kind = "pebble", x = -122, y = 34, z = -173 },
	{ id = "25", d = "crown", kind = "pebble", x = 62, y = 34, z = -174 },
	{ id = "26", d = "crown", kind = "pebble", x = -190, y = 84.5, z = -280 },
	{ id = "27", d = "crown", kind = "pebble", x = 30, y = 104.1, z = -284 },
	{ id = "28", d = "crown", kind = "star", x = -276, y = 43.7, z = -254 },
	{ id = "29", d = "crown", kind = "star", x = 120, y = 104, z = -290 },
	{ id = "30", d = "crown", kind = "star", x = -20, y = 68, z = -200 },
	{ id = "31", d = "crown", kind = "twinkle", x = -110, y = 107.9, z = -226 },
	{ id = "32", d = "ridge", kind = "pebble", x = 92, y = 4.6, z = 20 },
	{ id = "33", d = "ridge", kind = "pebble", x = 262, y = 25.1, z = 40 },
	{ id = "34", d = "ridge", kind = "pebble", x = 150, y = 27, z = 86 },
	{ id = "35", d = "ridge", kind = "star", x = 288, y = 65.1, z = -20 },
	{ id = "36", d = "ridge", kind = "star", x = 254, y = 81.1, z = -70 },
	{ id = "37", d = "ridge", kind = "trail", x = 170, y = 39.5, z = -50 },
	{ id = "38", d = "ridge", kind = "twinkle", x = 286, y = 12.2, z = 96 },
	{ id = "39", d = "slopes", kind = "pebble", x = 60, y = 8.2, z = 170 },
	{ id = "40", d = "slopes", kind = "pebble", x = 180, y = 20.2, z = 280 },
	{ id = "41", d = "slopes", kind = "pebble", x = 120, y = 25.6, z = 196 },
	{ id = "42", d = "slopes", kind = "star", x = 282, y = 21.7, z = 214 },
	{ id = "43", d = "slopes", kind = "star", x = 60, y = 17.7, z = 268 },
	{ id = "44", d = "slopes", kind = "trail", x = 140, y = 25.8, z = 166 },
}
Plan.CAPSULES = {
	{ id = "G1", d = "harbor", x = -200, y = 24, z = 222, hint = "Under the tea it is warm." },
	{ id = "G2", d = "fjord", x = 246, y = -20, z = -204, hint = "The whale looks right at it." },
	{ id = "G3", d = "owl", x = -204, y = 135.5, z = 2, hint = "Between two ears nobody hears you." },
	{ id = "G4", d = "crown", x = -88, y = 66, z = -246, hint = "Fall into the creak." },
	{ id = "G5", d = "slopes", x = 200, y = 40, z = 204, hint = "Someone has to make the snow." },
}

-- LIFE ------------------------------------------------------------------------------------------------------------
-- act: roam, herd, tag, swim (under the clear ice), slide, float. The client shows at most 28 at a time.
Plan.WILD_ZONES = {
	{ id = "Plaza", d = "harbor", x = -8, y = 2, z = 96, radius = 24, count = 4, act = "herd", species = { "mittsy", "flurrbo" } },
	{ id = "Pools", d = "harbor", x = -120, y = 22, z = 160, radius = 30, count = 5, act = "roam", species = { "chillop" } },
	{ id = "TerraceTop", d = "harbor", x = -226, y = 56.4, z = 206, radius = 28, count = 4, act = "roam", species = { "chillop", "mittsy" } },
	{ id = "SouthHills", d = "harbor", x = -30, y = 13.6, z = 240, radius = 38, count = 5, act = "tag", species = { "flurrbo", "mittsy" } },
	{ id = "OldBay", d = "fjord", x = 10, y = 0, z = -20, radius = 28, count = 5, act = "slide", species = { "glissy", "chillop" } },
	{ id = "MidIce", d = "fjord", x = -40, y = 0, z = -110, radius = 32, count = 5, act = "slide", species = { "glissy", "plungo" } },
	{ id = "BergGarden", d = "fjord", x = 176, y = 0, z = -190, radius = 34, count = 5, act = "slide", species = { "glissy" } },
	{ id = "FarBay", d = "fjord", x = 262, y = 0, z = -206, radius = 28, count = 4, act = "herd", species = { "plungo" } },
	{ id = "FishStreet", d = "fjord", x = 58, y = -20, z = -116, radius = 26, count = 5, act = "swim", species = { "plungo" } },
	{ id = "OwlFeet", d = "owl", x = -136, y = 39.8, z = -52, radius = 24, count = 5, act = "herd", species = { "mittsy" } },
	{ id = "PineTown", d = "owl", x = -244, y = 30, z = 104, radius = 32, count = 5, act = "roam", species = { "mittsy", "flurrbo" } },
	{ id = "OwlBack", d = "owl", x = -276, y = 39.2, z = -40, radius = 26, count = 5, act = "tag", species = { "mittsy", "flurrbo" } },
	{ id = "OwlTop", d = "owl", x = -190, y = 121.8, z = -20, radius = 14, count = 3, act = "roam", species = { "mittsy" } },
	{ id = "Icefall", d = "crown", x = -230, y = 45.5, z = -200, radius = 34, count = 5, act = "tag", species = { "flurrbo" } },
	{ id = "GlacierWest", d = "crown", x = -130, y = 103.4, z = -270, radius = 28, count = 5, act = "herd", species = { "chillop", "flurrbo" } },
	{ id = "GlacierEast", d = "crown", x = 20, y = 106.8, z = -268, radius = 30, count = 5, act = "slide", species = { "glissy", "flurrbo" } },
	{ id = "Crack", d = "ridge", x = 146, y = 6.6, z = 8, radius = 26, count = 4, act = "roam", species = { "mittsy", "glissy" } },
	{ id = "Whaleback", d = "ridge", x = 112, y = 30.6, z = 72, radius = 30, count = 5, act = "slide", species = { "flurrbo", "glissy" } },
	{ id = "Chimes", d = "ridge", x = 226, y = 25.5, z = 72, radius = 34, count = 5, act = "roam", species = { "glissy", "mittsy" } },
	{ id = "HornStep", d = "ridge", x = 214, y = 76, z = -40, radius = 22, count = 4, act = "herd", species = { "mittsy" } },
	{ id = "RimWall", d = "ridge", x = 280, y = 58.6, z = 0, radius = 24, count = 3, act = "roam", species = { "glissy" } },
	{ id = "SledField", d = "slopes", x = 130, y = 28.6, z = 180, radius = 32, count = 5, act = "slide", species = { "flurrbo", "glissy" } },
	{ id = "GlobeHill", d = "slopes", x = 244, y = 35.9, z = 236, radius = 28, count = 5, act = "tag", species = { "flurrbo" } },
	{ id = "SouthTrestle", d = "slopes", x = 110, y = 37.8, z = 262, radius = 28, count = 4, act = "roam", species = { "mittsy", "flurrbo" } },
	{ id = "PadHill", d = "slopes", x = 268, y = 14.8, z = 150, radius = 24, count = 4, act = "roam", species = { "flurrbo", "mittsy" } },
}
Plan.SIGHTINGS = {
	{ id = "harbor_1", d = "harbor", x = 52, y = 5.1, z = 106 },
	{ id = "harbor_2", d = "harbor", x = -56, y = 7.1, z = 214 },
	{ id = "harbor_3", d = "harbor", x = -236, y = 55, z = 254 },
	{ id = "fjord_1", d = "fjord", x = 44, y = 0, z = -30 },
	{ id = "fjord_2", d = "fjord", x = -66, y = 0, z = -148 },
	{ id = "fjord_3", d = "fjord", x = 264, y = 0, z = -212 },
	{ id = "owl_1", d = "owl", x = -150, y = 6.2, z = -104 },
	{ id = "owl_2", d = "owl", x = -256, y = 6.9, z = 116 },
	{ id = "owl_3", d = "owl", x = -194, y = 62, z = 56 },
	{ id = "crown_1", d = "crown", x = -24, y = 104, z = -244 },
	{ id = "crown_2", d = "crown", x = -130, y = 107.5, z = -246 },
	{ id = "crown_3", d = "crown", x = 104, y = 106.4, z = -240 },
	{ id = "ridge_1", d = "ridge", x = 142, y = 44, z = -34 },
	{ id = "ridge_2", d = "ridge", x = 232, y = 28.5, z = 90 },
	{ id = "ridge_3", d = "ridge", x = 132, y = 23.7, z = 62 },
	{ id = "slopes_1", d = "slopes", x = 140, y = 51.4, z = 204 },
	{ id = "slopes_2", d = "slopes", x = 230, y = 39.4, z = 252 },
	{ id = "slopes_3", d = "slopes", x = 236, y = 43.1, z = 144 },
}
Plan.SHOWERS = {
	{ id = "harbor", x = -30, z = 160, radius = 40 },
	{ id = "fjord", x = 40, z = -90, radius = 45 },
	{ id = "owl", x = -240, z = 90, radius = 36 },
	{ id = "crown", x = -20, z = -250, radius = 34 },
	{ id = "ridge", x = 210, z = 80, radius = 38 },
	{ id = "slopes", x = 140, z = 220, radius = 44 },
}
-- on: "ice" keeps to the lake, "ground" follows the terrain, "air" flies at `y`. Closed routes.
Plan.TRAFFIC = {
	{ id = "SailBoatA", on = "ice", speed = 22, points = { v2(-40, 24), v2(10, 0), v2(20, -40), v2(26, -90), v2(-30, -96), v2(-46, -30), v2(-40, 24) } },
	{ id = "SailBoatB", on = "ice", speed = 24, points = { v2(156, -114), v2(230, -108), v2(280, -160), v2(284, -206), v2(272, -262), v2(230, -262), v2(170, -240), v2(166, -206), v2(189, -192), v2(222, -168), v2(238, -140), v2(210, -112), v2(156, -114) } },
	{ id = "SailBoatC", on = "ice", speed = 20, points = { v2(-84, -140), v2(-20, -148), v2(70, -146), v2(80, -92), v2(30, -96), v2(-34, -98), v2(-40, -128), v2(-84, -140) } },
	{ id = "SledTrain", on = "ground", speed = 14, stops = 5, points = { v2(0, 122), v2(-60, 128), v2(-108, 112), v2(-128, 70), v2(-121, 0), v2(-120, -44), v2(-138, -100), v2(-150, -135), v2(-118, -158), v2(-92, -156), v2(-40, -150), v2(20, -152), v2(82, -146), v2(98, -98), v2(104, -86), v2(109, -40), v2(116, -4), v2(150, 10), v2(176, 38), v2(190, 70), v2(172, 104), v2(150, 122), v2(108, 140), v2(56, 134), v2(0, 122) } },
	{ id = "PalParade", on = "ground", speed = 5, points = { v2(8, 84), v2(24, 68), v2(56, 84), v2(40, 104), v2(8, 84) } },
	{ id = "BalloonHarbor", on = "air", y = 62, speed = 4, points = { v2(-60, 160), v2(60, 150), v2(40, 60), v2(-60, 70), v2(-60, 160) } },
	{ id = "BalloonGlacier", on = "air", y = 134, speed = 4, points = { v2(-140, -200), v2(60, -190), v2(100, -240), v2(-120, -250), v2(-140, -200) } },
	{ id = "BalloonSlopes", on = "air", y = 128, speed = 4, points = { v2(110, 180), v2(150, 260), v2(260, 240), v2(230, 130), v2(110, 180) } },
	{ id = "LakeWhale", on = "under", y = -14, speed = 9, points = { v2(246, -168), v2(272, -196), v2(246, -224), v2(222, -196), v2(246, -168) } },
}

-- LIGHT: every dynamic light of the site. Path lamps, windows, runes and the aurora only glow (Neon or Beam).
Plan.LIGHTS = {
	{ id = "Kiosk", x = 40, y = 9, z = 64, range = 30, color = C.lantern },
	{ id = "Market", x = 30, y = 12, z = 96, range = 36, color = C.window },
	{ id = "HarborPad", x = -34, y = 8, z = 80, range = 28, color = C.lantern },
	{ id = "Springs", x = -132, y = 27, z = 166, range = 30, color = C.spring },
	{ id = "KettleFire", x = -196, y = 64, z = 212, range = 44, color = C.copper },
	{ id = "Comet", x = -10, y = 9, z = -46, range = 40, color = C.mint },
	{ id = "CometBelly", x = -16, y = -10, z = -62, range = 30, color = C.lantern },
	{ id = "Lighthouse", x = 120, y = 84, z = -128, range = 60, color = C.window },
	{ id = "ShipCabin", x = 204, y = 8, z = -138, range = 32, color = C.window },
	{ id = "Aquarium", x = 246, y = -10, z = -196, range = 32, color = C.spring },
	{ id = "OwlHall", x = -202, y = 38, z = -20, range = 40, color = C.window },
	{ id = "OwlLoft", x = -196, y = 104, z = -20, range = 34, color = C.gold },
	{ id = "PineTown", x = -250, y = 46, z = 100, range = 36, color = C.window },
	{ id = "FallsCave", x = 20, y = 16, z = -208, range = 40, color = C.mint },
	{ id = "Crown", x = -40, y = 132, z = -254, range = 50, color = C.glacierDeep },
	{ id = "AuroraCamp", x = 80, y = 110, z = -244, range = 28, color = C.window },
	{ id = "Ridge", x = 76, y = 24, z = -34, range = 28, color = C.aurora },
	{ id = "Crack", x = 150, y = 16, z = 8, range = 34, color = C.lantern },
	{ id = "Horn", x = 216, y = 90, z = -54, range = 46, color = C.aurora },
	{ id = "Chimes", x = 216, y = 40, z = 78, range = 40, color = C.mint },
	{ id = "Globe", x = 200, y = 90, z = 212, range = 52, color = C.window },
}
Plan.FAR = { -- scenery outside, never walked on: heads of the fjord, frozen sea, moons
	{ id = "Peak1", x = -520, y = 60, z = -560, size = v3(420, 360, 320) },
	{ id = "Peak2", x = -120, y = 80, z = -720, size = v3(460, 420, 300) },
	{ id = "Peak3", x = -760, y = 40, z = -60, size = v3(380, 320, 380) },
	{ id = "Peak4", x = -620, y = 20, z = 460, size = v3(400, 260, 320) },
	{ id = "SeaIce", x = 690, y = -2, z = -400, size = v3(800, 2, 800) },
	{ id = "Berg1", x = 460, y = 24, z = -420, size = v3(90, 70, 80) },
	{ id = "Berg2", x = 560, y = 30, z = -240, size = v3(120, 86, 90) },
	{ id = "Berg3", x = 380, y = 20, z = -560, size = v3(80, 60, 80) },
	{ id = "Pim", x = -404, y = 324, z = -693, size = v3(90, 90, 90) },
	{ id = "Pam", x = -500, y = 420, z = -600, size = v3(42, 42, 42) },
}

return table.freeze(Plan)
