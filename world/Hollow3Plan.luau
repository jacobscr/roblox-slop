--!nonstrict
-- Crystal Hollow, terrain version 3: the numbers of docs/welt/glimmer_hollow_fassung3.md. Data only, nothing here builds.
-- Local studs, north = -Z, y = 0 is the floor of the camp. Yaw in degrees, front is -Z. Site origin: (0, 0, 3000).
-- Checked by tools/hollow3_check.py, which reads THIS file. Keep every table literal (numbers, strings, C.name, v2, v3).
-- Rows of one table differ in their fields, therefore not --!strict; MeadowPlan-style casts can be added with the new Kit types.
-- A missing `y` means: on the ground. `python3 tools/hollow3_check.py --list` prints those heights.
--
-- SHAPES are applied in order. S(t) = t*t*(3-2t) on 0..1, d = elliptic distance from the centre (1 = edge),
-- m = min(rx, rz), h = height so far, p = distance to a polyline, `at` = y interpolated along that polyline.
--   rim      profile = { v2(distance inside the border, y), ... } warp    h += y, linear between the points, distance q bent into bays:
--                                                                         q + warp*S(q/40) * (sin(x/29+1)*cos(z/25) + 0.5*sin(z/13+x/60))
--   waves    x z rx rz amp length                                         a = 2pi/length, h += amp * (1-S((d-0.8)/0.2))
--                                                                              * sin(a*(x+0.6z)) * sin(a*(z-0.5x)/1.3)
--   mound    x z rx rz height            (as in Kit)                      h += height * (1-S(d))
--   plateau  x z rx rz edge top          (as in Kit)                      f = 1-S((d-1)*m/edge),  h += (top-h)*f
--   spire    x z rx rz edge top          raises only                      as plateau, never below h
--   basin    x z rx rz edge top          lowers only                      as plateau, never above h
--   terrace  x z rx rz low high steps riser   raises only, d < 1          u = (1-d)*steps, i = floor(u),
--                                                                         top = low + (high-low)*(i + S((u-i-1+riser)/riser))/steps
--   ridge    points width edge           raises only                      f = 1-S((p-width/2)/edge),  h += (at-h)*f
--   canyon   points width edge           lowers only                      same formula
--   road     points width edge           both ways, the bed of a path     same formula
-- Kit.heightAt knows mound, plateau and ramp; a ramp is a road with two points and edge 4. The others are new.
-- world/Relief3.luau (Bubble Meadow) has kinds with the same names but other fields and formulas (ridge, basin, spire, road).
-- Do not mix them: put the formulas above into their own function and hang it in through TERRAIN.height, as Relief3 describes.

local rgb = Color3.fromRGB
local v2, v3 = Vector2.new, Vector3.new

local Plan = {}

Plan.SITE = "glimmer_hollow"
Plan.DISC_Y = -76 -- the glowing mist the whole geode stands in
Plan.RIVER_TOP = -36

Plan.COLORS = {
	floor = rgb(92, 78, 150), -- night violet, the ground
	shade = rgb(66, 54, 116), -- basalt, cliffs
	path = rgb(150, 134, 212),
	pathGlow = rgb(150, 210, 255),
	crystal = rgb(160, 124, 255),
	lilac = rgb(206, 178, 255),
	rose = rgb(255, 176, 236), -- the Star Heart only
	teal = rgb(96, 240, 226), -- caves
	moss = rgb(70, 150, 158), -- glow moss, cave floors and ledges
	mint = rgb(150, 255, 206), -- Echo Gorge
	sky = rgb(130, 196, 255), -- Prism Ridge
	pearl = rgb(236, 232, 255), -- Mirror Springs
	peach = rgb(255, 188, 160), -- Starfall Terrace, warm windows
	water = rgb(104, 214, 236),
	deep = rgb(62, 128, 206),
	crust = rgb(52, 44, 88), -- outside of the geode
	gold = rgb(255, 214, 90), -- only for things the player can use
}
local C = Plan.COLORS

-- Every side runs from its point to the next one.
local WALL, EDGE, OUTFALL = "CrystalWall", "StarEdge", "RiverGate"
Plan.BORDER = {
	{ x = -286, z = -262, kind = WALL, top = 16 },
	{ x = -252, z = -296, kind = OUTFALL, top = 0 },
	{ x = -204, z = -300, kind = WALL, top = 14 },
	{ x = -90, z = -298, kind = WALL, top = 18 },
	{ x = 20, z = -302, kind = EDGE, top = -10 },
	{ x = 130, z = -296, kind = WALL, top = 14 },
	{ x = 230, z = -286, kind = WALL, top = 20 },
	{ x = 292, z = -230, kind = WALL, top = 16 },
	{ x = 302, z = -110, kind = EDGE, top = -10 },
	{ x = 300, z = 10, kind = EDGE, top = -8 },
	{ x = 298, z = 120, kind = WALL, top = 16 },
	{ x = 290, z = 230, kind = WALL, top = 20 },
	{ x = 240, z = 286, kind = WALL, top = 14 },
	{ x = 130, z = 300, kind = EDGE, top = -10 },
	{ x = 20, z = 296, kind = EDGE, top = -8 },
	{ x = -100, z = 302, kind = WALL, top = 14 },
	{ x = -220, z = 290, kind = WALL, top = 20 },
	{ x = -288, z = 230, kind = EDGE, top = -8 },
	{ x = -302, z = 110, kind = WALL, top = 14 },
	{ x = -298, z = -20, kind = EDGE, top = -10 },
	{ x = -304, z = -140, kind = WALL, top = 18 },
}

Plan.SHAPES = {
	-- the geode: ledges at y 95, 70, 45, 25 and 8 all around, cliffs between them
	{ kind = "rim", profile = { v2(0, 98), v2(16, 95), v2(28, 73), v2(54, 67), v2(66, 48), v2(100, 42), v2(110, 28), v2(150, 23), v2(164, 10), v2(200, 6), v2(230, 0), v2(360, 0) }, warp = 13 },
	{ kind = "waves", x = 0, z = 0, rx = 330, rz = 330, amp = 4, length = 58 },
	-- big landforms
	{ kind = "spire", x = -86, z = -8, rx = 28, rz = 28, edge = 13, top = 36 }, -- Glow Knoll, the roof of the Glow Cave
	{ kind = "spire", x = -205, z = -10, rx = 60, rz = 78, edge = 12, top = 56 }, -- Lantern Mesa
	{ kind = "waves", x = -205, z = -10, rx = 74, rz = 92, amp = 9, length = 64 }, -- its top rolls
	{ kind = "mound", x = -236, z = -34, rx = 34, rz = 34, height = 16 },
	{ kind = "ridge", points = { v3(120, 88, -262), v3(176, 104, -244), v3(230, 116, -206), v3(258, 108, -150), v3(272, 94, -96) }, width = 16, edge = 22 }, -- Prism Ridge
	{ kind = "spire", x = 232, z = -206, rx = 11, rz = 11, edge = 12, top = 126 }, -- the Lookout, highest ground
	{ kind = "plateau", x = 166, z = -182, rx = 46, rz = 27, edge = 9, top = 64 }, -- bench of the Prism Cathedral
	{ kind = "terrace", x = 10, z = 236, rx = 132, rz = 82, low = 34, high = 66, steps = 3, riser = 0.3 }, -- Starfall Terrace
	{ kind = "mound", x = -196, z = 170, rx = 46, rz = 36, height = 16 },
	{ kind = "mound", x = 196, z = 178, rx = 54, rz = 42, height = 20 }, -- Mirror Garden hill
	{ kind = "mound", x = -30, z = -132, rx = 40, rz = 26, height = 15 },
	{ kind = "mound", x = 72, z = -72, rx = 30, rz = 26, height = 14 },
	{ kind = "mound", x = -60, z = 84, rx = 24, rz = 18, height = 10 },
	{ kind = "mound", x = 74, z = 60, rx = 22, rz = 18, height = 11 },
	-- fins between the districts, they hide what comes next
	{ kind = "ridge", points = { v3(286, 84, 148), v3(232, 74, 146), v3(172, 52, 138) }, width = 8, edge = 18 },
	{ kind = "ridge", points = { v3(-288, 84, 132), v3(-232, 70, 124), v3(-184, 50, 132) }, width = 8, edge = 18 },
	{ kind = "ridge", points = { v3(-262, 96, -120), v3(-226, 74, -98) }, width = 8, edge = 14 },
	{ kind = "ridge", points = { v3(40, 88, -284), v3(30, 66, -256) }, width = 8, edge = 16 },
	{ kind = "basin", x = 184, z = -56, rx = 20, rz = 18, edge = 26, top = 8 }, -- Shard Crater
	{ kind = "basin", x = -156, z = 178, rx = 15, rz = 13, edge = 22, top = 22 }, -- Moss Bowl
	{ kind = "basin", x = 70, z = 12, rx = 13, rz = 11, edge = 9, top = -8 }, -- funnel around the Skylight
	-- karst towers of crystal rock, bridges and jumps lead onto some of them
	{ kind = "spire", x = -70, z = -120, rx = 9, rz = 8, edge = 7, top = 50 },
	{ kind = "spire", x = -36, z = -146, rx = 11, rz = 9, edge = 8, top = 66 },
	{ kind = "spire", x = 4, z = -128, rx = 7, rz = 7, edge = 6, top = 42 },
	{ kind = "spire", x = 60, z = -124, rx = 9, rz = 10, edge = 7, top = 60 },
	{ kind = "spire", x = 86, z = -66, rx = 8, rz = 8, edge = 7, top = 46 },
	{ kind = "spire", x = 148, z = -12, rx = 9, rz = 10, edge = 7, top = 58 },
	{ kind = "spire", x = 196, z = -96, rx = 10, rz = 9, edge = 8, top = 78 },
	{ kind = "spire", x = 214, z = 146, rx = 9, rz = 9, edge = 8, top = 84 },
	{ kind = "spire", x = 148, z = 206, rx = 9, rz = 10, edge = 8, top = 76 },
	{ kind = "spire", x = -90, z = 112, rx = 8, rz = 7, edge = 6, top = 44 },
	{ kind = "spire", x = -156, z = 146, rx = 10, rz = 9, edge = 8, top = 72 },
	{ kind = "spire", x = -262, z = 186, rx = 10, rz = 10, edge = 8, top = 104 },
	{ kind = "spire", x = -150, z = -78, rx = 8, rz = 7, edge = 6, top = 64 },
	{ kind = "spire", x = -80, z = -262, rx = 9, rz = 8, edge = 8, top = 92 },
	-- the cenote and the pools above it
	{ kind = "plateau", x = 164, z = 50, rx = 44, rz = 42, edge = 10, top = 18 },
	{ kind = "basin", x = 164, z = 50, rx = 32, rz = 30, edge = 6, top = -38 }, -- Moonwell
	{ kind = "spire", x = 164, z = 50, rx = 10, rz = 10, edge = 5, top = -33 }, -- its island
	{ kind = "plateau", x = 252, z = -32, rx = 21, rz = 18, edge = 7, top = 65 },
	{ kind = "basin", x = 252, z = -32, rx = 14, rz = 12, edge = 6, top = 61.5 },
	{ kind = "plateau", x = 244, z = 8, rx = 21, rz = 18, edge = 7, top = 51 },
	{ kind = "basin", x = 244, z = 8, rx = 14, rz = 12, edge = 6, top = 47.5 },
	{ kind = "plateau", x = 232, z = 48, rx = 19, rz = 18, edge = 6, top = 37 },
	{ kind = "basin", x = 232, z = 48, rx = 13, rz = 12, edge = 6, top = 33.5 },
	{ kind = "plateau", x = 218, z = 86, rx = 22, rz = 18, edge = 6, top = 27 },
	{ kind = "basin", x = 218, z = 86, rx = 16, rz = 12, edge = 6, top = 24 },
	-- Echo Gorge: a wide upper cut with ledges at y 14, a narrow deep one with the river, a side arm with a waterfall
	{ kind = "canyon", points = { v3(-200, 14, -122), v3(-192, 14, -186), v3(-222, 14, -272) }, width = 70, edge = 9 },
	{ kind = "canyon", points = { v3(-200, -38, -118), v3(-192, -38, -186), v3(-229, -38, -312) }, width = 24, edge = 9 },
	{ kind = "canyon", points = { v3(-34, 22, -196), v3(-84, 6, -182), v3(-186, -34, -178) }, width = 16, edge = 11 },
	-- the camp
	{ kind = "plateau", x = -2, z = 22, rx = 32, rz = 22, edge = 10, top = 0 }, -- main plaza
	{ kind = "plateau", x = -27, z = 38, rx = 13, rz = 13, edge = 5, top = 0 }, -- kiosk
	{ kind = "plateau", x = -42, z = 50, rx = 7, rz = 5, edge = 4, top = 0 }, -- alien book
	{ kind = "plateau", x = 36, z = 4, rx = 18, rz = 18, edge = 8, top = 0 }, -- Crystal Garden
	{ kind = "plateau", x = -50, z = 7, rx = 10, rz = 10, edge = 5, top = 0 }, -- in front of the Glow Cave
	{ kind = "plateau", x = -8, z = -64, rx = 23, rz = 23, edge = 8, top = 4 }, -- foot of the Star Heart
	{ kind = "plateau", x = 4, z = 88, rx = 54, rz = 17, edge = 8, top = 12 }, -- the old ledge with spawn and home pad
	-- roads
	{ kind = "road", width = 12, edge = 9, points = { v3(0, 16, 136), v3(-62, 18, 140), v3(-116, 22, 112), v3(-138, 26, 60), v3(-128, 28, 10), v3(-122, 34, -50), v3(-118, 42, -104), v3(-112, 46, -146), v3(-104, 48, -214), v3(-60, 50, -240), v3(10, 52, -232), v3(70, 54, -190), v3(112, 52, -140), v3(128, 40, -84), v3(120, 28, -30), v3(104, 20, 30), v3(100, 16, 84), v3(60, 16, 124), v3(0, 16, 136) } }, -- Glimmer Round
	{ kind = "canyon", points = { v3(-84, 4, -182), v3(-134, -14, -180) }, width = 16, edge = 11 }, -- opens the side arm again under Chime Bridge
	{ kind = "road", width = 14, edge = 5, points = { v3(0, 12, 70), v3(0, 0, 36) } }, -- spawn ramp
	{ kind = "road", width = 10, edge = 8, points = { v3(0, 12, 106), v3(0, 16, 136) } },
	{ kind = "road", width = 10, edge = 7, points = { v3(-46, 0, 24), v3(-66, 6, 44), v3(-100, 16, 62), v3(-138, 26, 60) } },
	{ kind = "road", width = 10, edge = 7, points = { v3(14, 0, 34), v3(42, 2, 32), v3(72, 10, 34), v3(104, 20, 30) } },
	{ kind = "road", width = 10, edge = 8, points = { v3(2, 0, 0), v3(-2, 3, -34), v3(28, 6, -48), v3(40, 14, -92), v3(34, 30, -140), v3(24, 42, -186), v3(10, 52, -232) } },
	{ kind = "road", width = 9, edge = 7, points = { v3(-138, 26, 60), v3(-160, 38, 78), v3(-186, 50, 72), v3(-198, 56, 46) } },
	{ kind = "road", width = 9, edge = 7, points = { v3(-118, 42, -104), v3(-148, 28, -116), v3(-172, 14, -140) } },
	{ kind = "road", width = 9, edge = 8, points = { v3(112, 52, -140), v3(136, 64, -166) } },
	{ kind = "road", width = 9, edge = 9, points = { v3(180, 64, -160), v3(206, 74, -156), v3(232, 88, -138), v3(254, 92, -106) } },
	{ kind = "road", width = 9, edge = 8, points = { v3(262, 92, -72), v3(284, 82, -42), v3(284, 68, -6), v3(274, 52, 32), v3(262, 38, 66), v3(248, 28, 100), v3(200, 22, 114), v3(140, 18, 104), v3(100, 16, 84) } },
	{ kind = "road", width = 9, edge = 8, points = { v3(60, 16, 124), v3(72, 22, 148), v3(102, 36, 170), v3(114, 48, 200), v3(90, 60, 226), v3(64, 66, 234) } },
	{ kind = "road", width = 9, edge = 8, points = { v3(-62, 18, 140), v3(-96, 32, 168), v3(-124, 46, 192), v3(-150, 60, 214) } },
	{ kind = "road", width = 8, edge = 8, points = { v3(-168, 60, 240), v3(-90, 62, 256), v3(-20, 66, 262), v3(30, 66, 252) } },
	{ kind = "road", width = 9, edge = 8, points = { v3(70, 54, -190), v3(98, 66, -214), v3(88, 76, -246), v3(70, 78, -262) } },
	{ kind = "road", width = 9, edge = 8, points = { v3(-198, 56, 46), v3(-172, 52, 14), v3(-152, 56, -18), v3(-154, 56, -52) } },
	{ kind = "plateau", x = 44, z = 240, rx = 21, rz = 21, edge = 7, top = 66 }, -- foot of the Star Organ
	-- landing pads, last so that they are level
	{ kind = "plateau", x = 36, z = 88, rx = 17, rz = 17, edge = 5, top = 12 },
	{ kind = "plateau", x = 54, z = -264, rx = 17, rz = 17, edge = 6, top = 78 },
	{ kind = "plateau", x = -166, z = 226, rx = 17, rz = 17, edge = 7, top = 60 },
	{ kind = "plateau", x = 264, z = -88, rx = 17, rz = 17, edge = 7, top = 92 },
}

-- Hollows, carved out of the terrain after the heights (Kit.carve). Heights are those of the floor. Their roof is the
-- terrain itself. `mouth` = open to the sky on purpose at these points of the tunnel, there no roof is asked for.
-- Hanging crystals, columns and rock rims on roofs are parts.
Plan.CAVES = {
	{ id = "river", kind = "tunnel", points = { v3(134, -38, 46), v3(96, -38, 40), v3(40, -38, -20), v3(-8, -38, -64), v3(-62, -38, -62), v3(-122, -38, -40), v3(-184, -38, -46), v3(-200, -38, -112) }, width = 26, height = 19, mouth = { 1, 8 } },
	{ id = "root_hall", kind = "dome", x = -8, z = -64, floor = -38, rx = 40, ry = 24, rz = 40 },
	{ id = "skylight", kind = "shaft", x = 70, z = 12, radius = 8, from = -26, to = 6 }, -- look down on the gem boats
	{ id = "root_well", kind = "shaft", x = -26, z = -84, radius = 6, from = -24, to = 24 },
	{ id = "glow_cave", kind = "dome", x = -78, z = -8, floor = 0, rx = 23, ry = 20, rz = 23 }, -- old spot, now real rock
	{ id = "glow_mouth", kind = "tunnel", points = { v3(-48, 0, 8), v3(-64, 0, -1) }, width = 18, height = 14, mouth = { 1 } },
	{ id = "lantern_way", kind = "tunnel", points = { v3(-94, 0, -12), v3(-122, -2, -27), v3(-170, -4, -27) }, width = 14, height = 13 },
	{ id = "lantern_hall", kind = "dome", x = -190, z = -25, floor = -4, rx = 28, ry = 34, rz = 28 },
	{ id = "lantern_sinkhole", kind = "shaft", x = -192, z = -20, radius = 13, from = 16, to = 70 }, -- Old Lumen grows out of it
	{ id = "lantern_well", kind = "shaft", x = -174, z = -36, radius = 5, from = 8, to = 70 },
	{ id = "wishing_well", kind = "shaft", x = -190, z = -46, radius = 5, from = -24, to = 2 }, -- hall to river
	{ id = "spore_hall", kind = "dome", x = -222, z = 36, floor = -6, rx = 22, ry = 24, rz = 22 },
	{ id = "spore_way", kind = "tunnel", points = { v3(-200, -4, -8), v3(-216, -6, 22) }, width = 14, height = 13 },
	{ id = "drip_hall", kind = "dome", x = -240, z = -64, floor = -2, rx = 20, ry = 22, rz = 20 },
	{ id = "drip_way", kind = "tunnel", points = { v3(-208, -4, -36), v3(-230, -2, -56) }, width = 14, height = 13 },
	{ id = "drip_out", kind = "tunnel", points = { v3(-240, -2, -76), v3(-240, 5, -92), v3(-226, 14, -108) }, width = 14, height = 13, mouth = { 3 } }, -- to the ledge of the gorge
	{ id = "lantern_out", kind = "tunnel", points = { v3(-222, -6, 52), v3(-202, 6, 92), v3(-172, 17, 118), v3(-146, 22, 122) }, width = 14, height = 13, mouth = { 3, 4 } },
	{ id = "gem_mine", kind = "dome", x = 168, z = -188, floor = 26, rx = 21, ry = 23, rz = 21 },
	{ id = "mine_way", kind = "tunnel", points = { v3(92, 24, -112), v3(122, 25, -146), v3(152, 26, -178) }, width = 14, height = 13, mouth = { 1 } },
	{ id = "mine_well", kind = "shaft", x = 180, z = -176, radius = 5, from = 40, to = 72 },
	{ id = "geode_door", kind = "tunnel", points = { v3(-222, 14, -206), v3(-246, 14, -206) }, width = 12, height = 11, mouth = { 1 } },
	{ id = "geode", kind = "dome", x = -256, z = -206, floor = 14, rx = 17, ry = 18, rz = 17 },
	{ id = "maze_in", kind = "tunnel", points = { v3(-20, 17, 156), v3(-22, 14, 188) }, width = 12, height = 11, mouth = { 1 } },
	{ id = "maze_a", kind = "tunnel", points = { v3(-22, 14, 188), v3(-62, 12, 208), v3(-32, 12, 244), v3(14, 12, 216), v3(-22, 14, 188) }, width = 11, height = 11 },
	{ id = "maze_b", kind = "tunnel", points = { v3(14, 12, 216), v3(56, 14, 198), v3(76, 13, 230), v3(38, 12, 250), v3(14, 12, 216) }, width = 11, height = 11 },
	{ id = "worm_hall", kind = "dome", x = -32, z = 244, floor = 12, rx = 16, ry = 18, rz = 16 },
	{ id = "maze_well", kind = "shaft", x = 56, z = 198, radius = 5, from = 20, to = 72 },
}

-- Walkways made of parts. `loop` = the main round uses it.
Plan.BRIDGES = {
	{ id = "chime_bridge", width = 12, loop = true, points = { v3(-111.5, 46, -150), v3(-107.8, 48, -182), v3(-104, 48, -214) } },
	{ id = "heart_bridge", width = 8, points = { v3(-150, 56, -18), v3(-122, 58, -29), v3(-92, 59, -45), v3(-43, 60, -62) } },
	{ id = "halo", width = 9, points = { v3(28, 60, -64), v3(17, 60, -89), v3(-8, 60, -100), v3(-33, 60, -89), v3(-44, 60, -64), v3(-33, 60, -39), v3(-8, 60, -28), v3(17, 60, -39), v3(28, 60, -64) } }, -- ring walk around the Star Heart
	{ id = "prism_bridge", width = 8, points = { v3(28, 60, -66), v3(70, 63, -98), v3(102, 64, -118), v3(134, 64, -162) } },
	{ id = "high_ribbon", width = 8, points = { v3(-138, 62, -226), v3(-154, 69, -227), v3(-168, 66, -228), v3(-206, 50, -231), v3(-248, 65, -238), v3(-262, 72, -240) } },
	{ id = "moon_arch", width = 8, points = { v3(118, 18, 66), v3(160, 23, 69), v3(208, 27, 70) } },
	{ id = "moonstair", width = 7, points = { v3(136, 17, 70), v3(133, 4, 44), v3(147, -9, 23), v3(173, -22, 21), v3(194, -34, 40) } }, -- winds down the wall of the Moonwell
	{ id = "echo_steps", width = 7, points = { v3(-178, 14, -146), v3(-184, -10, -190), v3(-198, -34, -236) } },
	{ id = "vine_walk", width = 7, points = { v3(-154, 57, -52), v3(-154, 70, -76), v3(-168, 72, -120), v3(-196, 74, -146) } }, -- mesa to the arch of the Great Chime
}

-- Open rock arches, parts. Feet on the ground, `top` = highest point of the arch.
Plan.ARCHES = {
	{ id = "great_chime_arch", from = v3(-246, 68, -186), to = v3(-140, 37, -200), top = 128, width = 16 },
	{ id = "moon_gate", from = v3(-24, -1, 60), to = v3(24, 1, 60), top = 26, width = 6 }, -- frame around the first view
	{ id = "prism_gate", from = v3(100, 52, -148), to = v3(124, 42, -130), top = 78, width = 6 },
	{ id = "organ_gate", from = v3(66, 27, 158), to = v3(88, 24, 146), top = 48, width = 6 },
	{ id = "steam_arch", from = v3(270, 67, 74), to = v3(246, 40, 62), top = 62, width = 6 },
	{ id = "lantern_gate", from = v3(-148, 24, 56), to = v3(-134, 25, 76), top = 48, width = 6 },
}

-- Floating pieces, parts, top is walkable. `moves` = drifts a little (never the ones people land on).
Plan.ISLANDS = {
	{ id = "star_perch", at = v3(128, 112, 222), radius = 13 }, -- hidden catch spot
	{ id = "step_1", at = v3(76, 130, 232), radius = 4 },
	{ id = "step_2", at = v3(90, 125, 230), radius = 4 },
	{ id = "step_3", at = v3(103, 119, 227), radius = 4 },
	{ id = "echo_stone_a", at = v3(-206, 84, -232), radius = 9 },
	{ id = "echo_stone_b", at = v3(-240, 100, -214), radius = 7 },
	{ id = "lantern_rock", at = v3(-146, 92, 4), radius = 9 },
	{ id = "prism_shard", at = v3(116, 104, -218), radius = 9 },
	{ id = "nap_rock", at = v3(66, 40, -24), radius = 9 },
	{ id = "bath_rock", at = v3(206, 62, 8), radius = 8 },
	{ id = "gull_rock", at = v3(-48, 96, 226), radius = 9 },
	{ id = "heart_shards", at = v3(-8, 98, -64), radius = 48, moves = true, count = 9 }, -- the ring that circles the Star Heart
}

Plan.WATER = {
	{ id = "moonmelt", kind = "pool", at = v3(252, 64, -32), rx = 16, rz = 14 }, -- source, steams
	{ id = "fall_1", kind = "fall", from = v3(247, 64, -16), to = v3(245, 50, -8), width = 9 },
	{ id = "mirror_1", kind = "pool", at = v3(244, 50, 8), rx = 16, rz = 14 },
	{ id = "fall_2", kind = "fall", from = v3(239, 50, 23), to = v3(236, 36, 32), width = 9 },
	{ id = "mirror_2", kind = "pool", at = v3(232, 36, 48), rx = 15, rz = 14 },
	{ id = "fall_3", kind = "fall", from = v3(227, 36, 64), to = v3(224, 26, 71), width = 10 },
	{ id = "mirror_3", kind = "pool", at = v3(218, 26, 86), rx = 18, rz = 14 },
	{ id = "spill", kind = "stream", points = { v3(204, 26, 79), v3(200, 25.5, 73), v3(195, 18, 67) }, width = 7 },
	{ id = "moonfall", kind = "fall", from = v3(195, 18, 67), to = v3(188, -36, 62), width = 12 }, -- 55 studs into the cenote
	{ id = "moonwell", kind = "pool", at = v3(164, -36, 50), rx = 34, rz = 32 },
	{ id = "under_river", kind = "stream", points = { v3(134, -36, 46), v3(96, -36, 40), v3(40, -36, -20), v3(-8, -36, -64), v3(-62, -36, -62), v3(-122, -36, -40), v3(-184, -36, -46), v3(-200, -36, -112), v3(-192, -36, -186), v3(-229, -36, -304) }, width = 16 },
	{ id = "echo_spring", kind = "fall", from = v3(-28, 46, -200), to = v3(-36, 23, -196), width = 10 },
	{ id = "echo_brook", kind = "stream", points = { v3(-36, 23, -196), v3(-84, 6, -182), v3(-134, -13, -180), v3(-178, -30, -178) }, width = 8 },
	{ id = "geode_gate", kind = "fall", from = v3(-229, -36, -304), to = v3(-233, -76, -318), width = 20 }, -- out of the geode, into the mist
	{ id = "glow_puddle", kind = "pool", at = v3(-78, 0.3, -8), rx = 5, rz = 5 },
	{ id = "drip_lake", kind = "pool", at = v3(-240, -1.4, -64), rx = 11, rz = 9 },
}

-- `v3` points = exact height (decks, caves). v2 points = on the ground. `on` = the bridge that carries this part.
Plan.PATHS = {
	{ name = "GlimmerRound", width = 10, loop = true, points = { v2(0, 136), v2(-62, 140), v2(-116, 112), v2(-138, 60), v2(-128, 10), v2(-122, -50), v2(-118, -104), v2(-111.5, -150), v2(-107.8, -182), v2(-104, -214), v2(-60, -240), v2(10, -232), v2(70, -190), v2(112, -140), v2(128, -84), v2(120, -30), v2(104, 30), v2(100, 84), v2(60, 124), v2(0, 136) } },
	{ name = "SpawnRamp", width = 14, points = { v2(0, 84), v2(0, 70), v2(0, 34), v2(2, 0) } },
	{ name = "SouthGate", width = 8, points = { v2(0, 84), v2(0, 106), v2(0, 136) } },
	{ name = "PadArm", width = 8, points = { v2(2, 84), v2(24, 86) } },
	{ name = "KioskArm", width = 8, points = { v2(-2, 34), v2(-19, 37) } },
	{ name = "GardenArm", width = 8, points = { v2(2, 28), v2(22, 14) } },
	{ name = "CaveArm", width = 8, points = { v2(0, 24), v2(-30, 14), v2(-50, 7) } },
	{ name = "WestGate", width = 8, points = { v2(-30, 14), v2(-46, 24), v2(-66, 44), v2(-100, 62), v2(-138, 60) } },
	{ name = "EastGate", width = 8, points = { v2(0, 34), v2(14, 34), v2(42, 32), v2(72, 34), v2(104, 30) } },
	{ name = "NorthGate", width = 8, points = { v2(2, 0), v2(-2, -34), v2(28, -48), v2(40, -92), v2(34, -140), v2(24, -186), v2(10, -232) } },
	{ name = "LanternClimb", width = 7, points = { v2(-138, 60), v2(-160, 78), v2(-186, 72), v2(-198, 46), v2(-172, 14), v2(-152, -18), v2(-154, -52) } },
	{ name = "GorgeWay", width = 7, points = { v2(-118, -104), v2(-148, -116), v2(-172, -140) } },
	{ name = "CathedralWay", width = 7, points = { v2(112, -140), v2(136, -166), v2(148, -160) } },
	{ name = "RidgeWalk", width = 7, points = { v2(148, -160), v2(180, -160), v2(206, -156), v2(232, -138), v2(254, -106), v2(264, -88) } },
	{ name = "SpringsWay", width = 7, points = { v2(264, -88), v2(262, -72), v2(284, -42), v2(284, -6), v2(274, 32), v2(262, 66), v2(248, 100), v2(200, 114), v2(140, 104), v2(100, 84) } },
	{ name = "StarfallWay", width = 7, points = { v2(60, 124), v2(72, 148), v2(102, 170), v2(114, 200), v2(90, 226), v2(64, 234) } },
	{ name = "MesaWay", width = 7, points = { v2(-62, 140), v2(-96, 168), v2(-124, 192), v2(-150, 214), v2(-166, 226) } },
	{ name = "StarlineWalk", width = 6, stones = true, points = { v2(-166, 226), v2(-168, 240), v2(-90, 256), v2(-20, 262), v2(30, 252) } },
	{ name = "NorthPadWay", width = 7, points = { v2(70, -190), v2(98, -214), v2(88, -246), v2(70, -262), v2(54, -264) } },
	{ name = "RiverWalk", width = 7, cave = true, points = { v3(140, -35, 38), v3(97, -35, 32), v3(46, -35, -25), v3(0, -35, -72), v3(-62, -35, -70), v3(-121, -35, -48), v3(-182, -35, -54), v3(-191, -35, -112) } }, -- quay beside the water
	{ name = "LanternRound", width = 7, cave = true, points = { v3(-94, 0, -12), v3(-122, -2, -27), v3(-170, -4, -27), v3(-200, -4, -8), v3(-216, -6, 22), v3(-222, -6, 52), v3(-202, 6, 92), v3(-172, 17, 118), v3(-146, 22, 122) } },
	{ name = "MazeRound", width = 7, cave = true, points = { v3(-20, 17, 156), v3(-22, 14, 188), v3(-62, 12, 208), v3(-32, 12, 244), v3(14, 12, 216), v3(56, 14, 198) } },
	{ name = "MineWay", width = 7, cave = true, points = { v3(92, 24, -112), v3(122, 25, -146), v3(152, 26, -178), v3(166, 26, -184) } },
}

-- One landmark per district. `base` = foot, `height` = own height. `deck` = height from which it reaches over its foot (hat, flower, gallery, bell).
Plan.LANDMARK_SLOTS = {
	{ id = "star_heart", district = "camp", name = "The Star Heart", at = v3(-8, 4, -64), height = 158, deck = 60, radius = 24, main = true }, -- top 162, light thread to 230
	{ id = "old_lumen", district = "lantern", name = "Old Lumen", at = v3(-192, -4, -20), height = 116, deck = 94, radius = 11, cap = 46, cave = "lantern_hall" }, -- foot in the hall, hat at y 94 to 112
	{ id = "prism_cathedral", district = "prism", name = "Prism Cathedral", at = v3(172, 64, -184), height = 84, deck = 100, radius = 22 }, -- top 148, spiral walk
	{ id = "everbloom", district = "springs", name = "The Everbloom", at = v3(164, -33, 50), height = 108, deck = 48, radius = 9, cap = 44 }, -- out of the cenote, flower at y 48 to 75
	{ id = "great_chime", district = "gorge", name = "The Great Chime", at = v3(-193, -38, -193), height = 166, deck = 74, radius = 8, cap = 24, arch = "great_chime_arch" }, -- bell hangs at y 74 to 108, arch 84 over its feet
	{ id = "star_organ", district = "starfall", name = "The Star Organ", at = v3(44, 66, 240), height = 80, deck = 132, radius = 17 }, -- top 146, observatory inside
}

-- Three per district.
Plan.SET_PIECES = {
	{ id = "split_geode", district = "camp", x = -2, z = 22, size = v3(70, 16, 48) }, -- the plaza lies in it
	{ id = "camp_tents", district = "camp", x = -60, z = 88, size = v3(34, 12, 24) },
	{ id = "root_hall", district = "camp", x = -8, y = -38, z = -64, size = v3(68, 22, 68) },
	{ id = "mushroom_stairs", district = "lantern", x = -170, z = 30, size = v3(30, 18, 30) },
	{ id = "spore_bath", district = "lantern", x = -222, y = -6, z = 36, size = v3(40, 22, 40) },
	{ id = "lantern_market", district = "lantern", x = -224, z = 8, size = v3(34, 14, 26) },
	{ id = "gem_mine", district = "prism", x = 164, y = 26, z = -186, size = v3(42, 22, 42) },
	{ id = "rainbow_mirrors", district = "prism", x = 212, z = -118, size = v3(34, 20, 24) },
	{ id = "lookout_crown", district = "prism", x = 232, z = -206, size = v3(24, 18, 24) },
	{ id = "chandelier_ring", district = "springs", x = 164, y = 12, z = 50, size = v3(76, 24, 72) },
	{ id = "mirror_garden", district = "springs", x = 206, z = 182, size = v3(50, 14, 40) },
	{ id = "steam_pools", district = "springs", x = 244, z = 8, size = v3(60, 30, 130) },
	{ id = "echo_ledges", district = "gorge", x = -228, z = -166, size = v3(20, 20, 60) },
	{ id = "bell_ropes", district = "gorge", x = -152, z = -236, size = v3(26, 30, 26) },
	{ id = "river_gate", district = "gorge", x = -224, y = -36, z = -286, size = v3(30, 60, 30) },
	{ id = "organ_steps", district = "starfall", x = 2, z = 214, size = v3(46, 24, 34) },
	{ id = "worm_hall", district = "starfall", x = -32, y = 12, z = 244, size = v3(32, 18, 32) },
	{ id = "star_camp", district = "starfall", x = -96, z = 222, size = v3(36, 14, 30) },
}

Plan.CATCH_SPOTS = {
	{ id = "hollow_garden", name = "Crystal Garden", district = "camp", x = 36, y = 0, z = 4, radius = 16, anchorY = 0.4, anchorYaw = 156, sign = { x = 28.8, y = 0, z = 21.6, yaw = 113 }, accent = C.rose },
	{ id = "hollow_cave", name = "Glow Cave", district = "lantern", x = -78, y = 0, z = -8, radius = 14, cave = "glow_cave", anchorY = 0.4, anchorYaw = -140, sign = { x = -46, y = 0, z = 17, yaw = -108 }, accent = C.teal },
	{ id = "hollow_prism", name = "Prism Steps", district = "prism", x = 136, y = 64, z = -178, radius = 12, anchorY = 64.4, anchorYaw = 130, sign = { x = 134, y = 64, z = -164, yaw = 120 }, accent = C.sky },
	{ id = "hollow_springs", name = "Mirror Springs", district = "springs", x = 218, y = 24, z = 86, radius = 15, anchorY = 26.2, anchorYaw = 160, sign = { x = 214, y = 27, z = 104, yaw = 170 }, accent = C.pearl },
	{ id = "hollow_geode", name = "Secret Geode", district = "gorge", x = -256, y = 14, z = -206, radius = 12, cave = "geode", hidden = true, anchorY = 14.4, anchorYaw = -90, sign = { x = -250, y = 14, z = -216, yaw = -60 }, accent = C.mint },
	{ id = "hollow_perch", name = "Star Perch", district = "starfall", x = 128, y = 112, z = 222, radius = 11, island = "star_perch", hidden = true, anchorY = 112.4, anchorYaw = 90, sign = { x = 120, y = 112, z = 230, yaw = 60 }, accent = C.peach },
}

-- Full kiosk in the camp, bots only buy. `routes`: way from each spot to its nearest one; `extra` = seconds of a jump or lift.
Plan.SELL_POINTS = {
	{ id = "Kiosk", x = -27, z = 38, yaw = -114, full = true },
	{ id = "PipBot_Prism", x = 148, z = -158, yaw = -150 },
	{ id = "PipBot_Springs", x = 192, z = 104, yaw = 150 },
	{ id = "PipBot_Echo", x = -226, y = 14, z = -188, yaw = 90 },
	{ id = "PipBot_Star", x = 98, z = 206, yaw = -120 },
}
Plan.SELL_ROUTES = {
	{ spot = "hollow_garden", to = "Kiosk", points = { v3(36, 0, 4), v3(2, 0, 26), v3(-27, 0, 38) }, extra = 0 },
	{ spot = "hollow_cave", to = "Kiosk", points = { v3(-78, 0, -8), v3(-50, 0, 7), v3(-27, 0, 38) }, extra = 0 },
	{ spot = "hollow_prism", to = "PipBot_Prism", points = { v3(136, 64, -178), v3(148, 64, -158) }, extra = 0 },
	{ spot = "hollow_springs", to = "PipBot_Springs", points = { v3(218, 24, 86), v3(192, 33, 104) }, extra = 0 },
	{ spot = "hollow_geode", to = "PipBot_Echo", points = { v3(-256, 14, -206), v3(-228, 14, -206), v3(-226, 14, -188) }, extra = 0 },
	{ spot = "hollow_perch", to = "PipBot_Star", points = { v3(128, 112, 222), v3(114, 112, 216), v3(98, 49, 206) }, extra = 1.5 },
}

Plan.LANDING_PADS = {
	{ id = "PAD-1", name = "Camp Pad", x = 36, y = 12, z = 88, radius = 14, yaw = 68, home = true },
	{ id = "PAD-2", name = "North Rim", x = 54, y = 78, z = -264, radius = 15, yaw = 180 },
	{ id = "PAD-3", name = "Star Mesa", x = -166, y = 60, z = 226, radius = 15, yaw = 40 },
	{ id = "PAD-4", name = "Ridge Pad", x = 264, y = 92, z = -88, radius = 15, yaw = -100 },
}
Plan.SPAWN = { x = 0, y = 12, z = 84, yaw = 3 }

-- Movement toys. Pads throw in a guided arc to `to`, lifts are beams of light, tubes are slides through hollow geodes.
Plan.TOYS = {
	-- crystal pads: chime, each its own note of the scale
	{ id = "CP-01", kind = "pad", from = v3(-36, 2, -38), to = v3(-36, 60, -42), arc = 8, size = 8 },
	{ id = "CP-02", kind = "pad", from = v3(-118, 29, -14), to = v3(-104, 36, -8), arc = 10, size = 7 },
	{ id = "CP-03", kind = "pad", from = v3(-140, 26, 24), to = v3(-168, 52, 22), arc = 10, size = 8 },
	{ id = "CP-04", kind = "pad", from = v3(104, 50, -160), to = v3(134, 64, -172), arc = 10, size = 7 },
	{ id = "CP-05", kind = "pad", from = v3(208, 74, -152), to = v3(228, 126, -200), arc = 9, size = 8 },
	{ id = "CP-06", kind = "pad", from = v3(150, 18, 100), to = v3(200, 40, 160), arc = 14, size = 8 },
	{ id = "CP-07", kind = "pad", from = v3(30, 18, 146), to = v3(24, 36, 176), arc = 12, size = 8 },
	{ id = "CP-08", kind = "pad", from = v3(24, 44, 182), to = v3(18, 70, 226), arc = 12, size = 7 },
	{ id = "CP-09", kind = "pad", from = v3(66, 2, -50), to = v3(66, 40, -24), arc = 8, size = 7 },
	{ id = "CP-10", kind = "pad", from = v3(230, 51, 16), to = v3(206, 62, 8), arc = 10, size = 6 },
	{ id = "CP-11", kind = "pad", from = v3(-60, 66, 254), to = v3(-48, 96, 226), arc = 10, size = 7 },
	-- echo pads in the gorge: every hop in time with the echo goes higher, up to three
	{ id = "EP-01", kind = "echo", from = v3(-170, 14, -138), to = v3(-228, 14, -150), arc = 22, size = 8 },
	{ id = "EP-02", kind = "echo", from = v3(-230, 14, -140), to = v3(-132, 34, -110), arc = 26, size = 8 },
	{ id = "EP-03", kind = "echo", from = v3(-160, 69, -234), to = v3(-206, 84, -232), arc = 16, size = 7 },
	{ id = "EP-04", kind = "echo", from = v3(-206, 84, -236), to = v3(-240, 100, -214), arc = 12, size = 6 },
	-- light lifts
	{ id = "LL-01", kind = "lift", from = v3(18, 5, -86), to = v3(20, 60, -84), seconds = 4 }, -- Star Heart to the Halo
	{ id = "LL-02", kind = "lift", from = v3(-26, -38, -84), to = v3(-26, 8, -92), seconds = 3.5 }, -- Root Well
	{ id = "LL-03", kind = "lift", from = v3(-174, -4, -36), to = v3(-164, 56, -36), seconds = 4 },
	{ id = "LL-04", kind = "lift", from = v3(-190, -36, -46), to = v3(-190, -4, -40), seconds = 3 },
	{ id = "LL-05", kind = "lift", from = v3(-166, 50, -14), to = v3(-172, 108, -16), seconds = 4 }, -- onto Old Lumen's hat
	{ id = "LL-06", kind = "lift", from = v3(180, 26, -178), to = v3(186, 64, -164), seconds = 3 },
	{ id = "LL-07", kind = "lift", from = v3(146, 64, -194), to = v3(154, 128, -192), seconds = 5 }, -- high gallery of the cathedral
	{ id = "LL-08", kind = "lift", from = v3(172, -33, 50), to = v3(204, 18, 40), seconds = 4 },
	{ id = "LL-09", kind = "lift", from = v3(-212, -36, -262), to = v3(-168, 71, -266), seconds = 5 },
	{ id = "LL-10", kind = "lift", from = v3(56, 14, 198), to = v3(64, 46, 198), seconds = 3.5 },
	{ id = "LL-11", kind = "lift", from = v3(24, 66, 256), to = v3(34, 132, 250), seconds = 5 }, -- Star Organ, inside
	{ id = "LL-12", kind = "lift", from = v3(68, -36, 10), to = v3(56, -4, 14), seconds = 3.5 }, -- up through the Skylight
	-- geode tubes
	{ id = "GT-01", kind = "tube", width = 7, lanes = 2, points = { v3(18, 61, -36), v3(44, 50, -26), v3(66, 32, -2), v3(62, 16, 24), v3(40, 7, 44), v3(16, 1.5, 44) } }, -- Halo to the plaza
	{ id = "GT-02", kind = "tube", width = 7, lanes = 2, points = { v3(224, 126, -196), v3(216, 112, -170), v3(196, 90, -134), v3(168, 66, -102), v3(140, 56, -76), v3(112, 38, -56), v3(86, 17, -44) } }, -- Lookout to the heart of the hollow
	{ id = "GT-03", kind = "tube", width = 7, lanes = 1, points = { v3(28, 134, 234), v3(-6, 112, 216), v3(-46, 88, 196), v3(-84, 62, 172), v3(-90, 44, 148), v3(-72, 22, 120) } },
	{ id = "GT-04", kind = "tube", width = 7, lanes = 1, points = { v3(234, 66, -20), v3(218, 55, 8), v3(206, 44, 34), v3(206, 34, 60), v3(214, 27.5, 78) } }, -- water slide down the pools
	{ id = "GT-05", kind = "tube", width = 7, lanes = 1, points = { v3(-172, 56, -234), v3(-183, 38, -243), v3(-194, 17, -251), v3(-203, -6, -256), v3(-215, -34, -258) } },
	-- glide ribbons: hold on to a band of light, 24 studs/s, sinks slowly
	{ id = "GR-01", kind = "glide", from = v3(238, 127, -212), to = v3(60, 78, -250), seconds = 8 },
	{ id = "GR-02", kind = "glide", from = v3(-186, 110, -2), to = v3(-20, 14, 88), seconds = 9 },
	{ id = "GR-03", kind = "glide", from = v3(56, 134, 226), to = v3(36, 14, 100), seconds = 7 },
	-- fast glow moss
	{ id = "SP-A", kind = "speed", points = { v2(-128, 10), v2(-122, -50), v2(-118, -104) } },
	{ id = "SP-B", kind = "speed", points = { v2(128, -84), v2(120, -30), v2(104, 30) } },
	{ id = "SP-C", kind = "speed", points = { v2(-90, 256), v2(-20, 262) } },
	-- playable stones
	{ id = "XY-01", kind = "xylophone", points = { v2(0, 106), v2(0, 136) }, notes = 12 },
	{ id = "XY-02", kind = "xylophone", points = { v2(102, 170), v2(114, 200), v2(90, 226) }, notes = 15 }, -- organ steps, basalt
}

-- Gem pods on rails: a train of three, one round in about 100 s, hop on anywhere it is slow. Top of the rail.
Plan.GEM_RAIL = {
	speed = 14, trains = 2, wait = 6,
	points = {
		v3(-21, 19, 120), v3(-37, 24, 120), v3(-53, 29, 119), v3(-68, 33, 114), v3(-82, 38, 106), v3(-94, 33, 95),
		v3(-104, 29, 83), v3(-111, 25, 68), v3(-114, 27, 52), v3(-114, 32, 36), v3(-111, 37, 21), v3(-109, 42, 5),
		v3(-107, 42, -11), v3(-106, 42, -27), v3(-105, 37, -44), v3(-103, 32, -60), v3(-102, 27, -76), v3(-100, 22, -92),
		v3(-98, 23, -108), v3(-96, 28, -124), v3(-93, 32, -139), v3(-91, 33, -155), v3(-88, 36, -171), v3(-84, 41, -187),
		v3(-76, 46, -201), v3(-64, 50, -211), v3(-49, 50, -217), v3(-33, 54, -219), v3(-17, 54, -217), v3(-2, 50, -213),
		v3(13, 53, -206), v3(26, 51, -197), v3(38, 46, -187), v3(50, 42, -176), v3(62, 37, -165), v3(73, 32, -153),
		v3(83, 30, -141), v3(92, 25, -127), v3(99, 20, -113), v3(104, 15, -98), v3(107, 12, -82), v3(108, 13, -66),
		v3(106, 11, -50), v3(103, 13, -34), v3(99, 13, -18), v3(95, 11, -3), v3(91, 16, 13), v3(88, 21, 29),
		v3(86, 20, 45), v3(83, 16, 61), v3(78, 13, 76), v3(68, 16, 89), v3(56, 17, 99), v3(42, 17, 107),
		v3(27, 14, 112), v3(11, 19, 115), v3(-5, 20, 118),
		v3(-21, 19, 120),
	},
	stops = { -- a small platform with a light lift where the rail is high
		{ name = "Camp Halt", district = "camp", at = v3(-5, 20, 118) },
		{ name = "Lantern Halt", district = "lantern", at = v3(-111, 25, 68) },
		{ name = "Echo Halt", district = "gorge", at = v3(-98, 23, -108) },
		{ name = "Prism Halt", district = "prism", at = v3(83, 30, -141) },
		{ name = "Springs Halt", district = "springs", at = v3(95, 11, -3) },
		{ name = "Starfall Halt", district = "starfall", at = v3(42, 17, 107) },
	},
}

Plan.TRAFFIC = {
	{ id = "gem_boats", kind = "boat", speed = 7, count = 3, points = { v3(150, -36, 34), v3(96, -36, 42), v3(40, -36, -18), v3(-8, -36, -62), v3(-62, -36, -60), v3(-122, -36, -38), v3(-184, -36, -44), v3(-200, -36, -112), v3(-192, -36, -186), v3(-214, -36, -254) } }, -- ride along, turns around at both ends
	{ id = "jelly_camp", kind = "jelly", speed = 3, count = 6, points = { v3(-60, 30, 60), v3(20, 34, 40), v3(70, 38, -10), v3(20, 40, -110), v3(-70, 52, -60) } },
	{ id = "jelly_west", kind = "jelly", speed = 3, count = 5, points = { v3(-240, 84, 60), v3(-180, 80, 90), v3(-130, 60, 20), v3(-170, 86, -80), v3(-250, 96, -40) } },
	{ id = "jelly_east", kind = "jelly", speed = 3, count = 5, points = { v3(260, 92, 0), v3(200, 62, 60), v3(130, 48, 90), v3(120, 60, -20), v3(210, 90, -60) } },
	{ id = "jelly_north", kind = "jelly", speed = 3, count = 5, points = { v3(-150, 90, -250), v3(-60, 78, -210), v3(40, 82, -230), v3(110, 90, -190), v3(20, 76, -160) } },
	{ id = "motes", kind = "motes", speed = 9, count = 60, points = { v3(252, 68, -32), v3(232, 42, 48), v3(196, 24, 68), v3(164, -30, 50), v3(96, -30, 40), v3(-8, -30, -64), v3(-122, -30, -40), v3(-200, -30, -112), v3(-192, -30, -186), v3(-229, -30, -300) } }, -- night: they follow the water
	{ id = "visitors", kind = "rocket", pads = { "PAD-2", "PAD-3", "PAD-4" }, every = 105 },
}

-- Three or more per district. `gift`: shards, capsule, spot or view.
Plan.HIDEOUTS = {
	{ id = "listening_stones", district = "camp", x = 62, z = -54, gift = "shards" }, -- the old one, heart beat is loud here
	{ id = "under_the_ledge", district = "camp", x = -46, z = 66, gift = "capsule" },
	{ id = "root_nook", district = "camp", x = 16, y = -38, z = -84, gift = "shards" },
	{ id = "nap_rock_top", district = "camp", x = 66, y = 40, z = -24, gift = "view" },
	{ id = "behind_the_drips", district = "lantern", x = -254, y = -2, z = -70, gift = "capsule" },
	{ id = "hat_attic", district = "lantern", x = -200, y = 94, z = -20, gift = "shards" }, -- inside Old Lumen's hat
	{ id = "lantern_rock_top", district = "lantern", x = -146, y = 92, z = 4, gift = "view" },
	{ id = "spore_shelf", district = "lantern", x = -238, y = -6, z = 44, gift = "shards" },
	{ id = "rose_window", district = "prism", x = 170, y = 112, z = -198, gift = "capsule" },
	{ id = "mine_pocket", district = "prism", x = 180, y = 26, z = -192, gift = "shards" },
	{ id = "prism_shard_top", district = "prism", x = 116, y = 104, z = -218, gift = "view" },
	{ id = "behind_moonfall", district = "springs", x = 192, y = -34, z = 58, gift = "capsule" },
	{ id = "petal_bed", district = "springs", x = 164, y = 70, z = 50, gift = "shards" },
	{ id = "mirror_middle", district = "springs", x = 212, z = 186, gift = "shards" },
	{ id = "bath_rock_top", district = "springs", x = 206, y = 62, z = 8, gift = "view" },
	{ id = "secret_geode", district = "gorge", x = -256, y = 14, z = -206, gift = "spot" },
	{ id = "bell_mouth", district = "gorge", x = -193, y = 76, z = -193, gift = "capsule" },
	{ id = "brook_cave", district = "gorge", x = -48, z = -190, gift = "shards" },
	{ id = "gate_ledge", district = "gorge", x = -252, z = -268, gift = "view" },
	{ id = "observatory", district = "starfall", x = 44, y = 132, z = 240, gift = "view" }, -- door hidden between the pipes
	{ id = "star_perch", district = "starfall", x = 128, y = 112, z = 222, gift = "spot" },
	{ id = "worm_library", district = "starfall", x = -44, y = 12, z = 250, gift = "capsule" },
	{ id = "last_bench", district = "starfall", x = 110, z = 278, gift = "view" },
}

-- `day` and `night` are Logic/Choreo kinds. `prop` = one new model for the scene.
Plan.SCENE_ANCHORS = {
	{ id = "camp_choir", district = "camp", x = -6, z = 14, radius = 14, day = "stage", night = "circle", count = 5, species = { "chimbo", "glintle" }, prop = "crystal_bells" },
	{ id = "camp_soup", district = "camp", x = -60, z = 88, radius = 12, day = "queue", night = "sit", count = 5, species = { "prizzle" }, prop = "soup_pot" },
	{ id = "camp_xylo", district = "camp", x = 12, z = 114, radius = 12, day = "jump", night = "jump", count = 4, species = { "chimbo", "prizzle" }, prop = "none" },
	{ id = "camp_heart_hug", district = "camp", x = 18, z = -36, radius = 12, day = "sit", night = "sleep", count = 6, species = { "glintle", "prizzle" }, prop = "none" },
	{ id = "camp_boat_race", district = "camp", x = -8, y = -36, z = -62, radius = 16, day = "race", night = "swim", count = 4, species = { "glintle" }, prop = "nutshell_boats" },
	{ id = "lantern_trampoline", district = "lantern", x = -170, z = 30, radius = 12, day = "jump", night = "jump", count = 5, species = { "fungloo" }, prop = "none" },
	{ id = "lantern_stall", district = "lantern", x = -224, z = 8, radius = 12, day = "queue", night = "circle", count = 5, species = { "fungloo", "flapsi" }, prop = "market_stall" },
	{ id = "lantern_bath", district = "lantern", x = -222, y = -6, z = 36, radius = 14, day = "splash", night = "drift", count = 5, species = { "fungloo", "glintle" }, prop = "none" },
	{ id = "lantern_dizzy", district = "lantern", x = -186, z = 132, radius = 12, day = "tag", night = "tag", count = 4, species = { "flapsi" }, prop = "none" },
	{ id = "lantern_nap", district = "lantern", x = -240, y = -2, z = -52, radius = 10, day = "sleep", night = "sit", count = 5, species = { "fungloo" }, prop = "moss_pillows" },
	{ id = "prism_painters", district = "prism", x = 212, z = -118, radius = 12, day = "sit", night = "sit", count = 4, species = { "prizzle" }, prop = "easels" },
	{ id = "prism_miners", district = "prism", x = 160, y = 26, z = -186, radius = 12, day = "line", night = "sleep", count = 5, species = { "glintle", "chimbo" }, prop = "gem_cart" },
	{ id = "prism_slide_crew", district = "prism", x = 92, z = -44, radius = 12, day = "ride", night = "sit", count = 4, species = { "prizzle", "chimbo" }, prop = "none" },
	{ id = "prism_conga", district = "prism", x = 74, z = -226, radius = 12, day = "line", night = "circle", count = 6, species = { "chimbo", "glintle" }, prop = "none" },
	{ id = "springs_spa", district = "springs", x = 244, y = 50, z = 8, radius = 13, day = "sit", night = "drift", count = 5, species = { "chimbo", "glintle" }, prop = "towel_rack" },
	{ id = "springs_divers", district = "springs", x = 172, y = -36, z = 66, radius = 14, day = "splash", night = "swim", count = 5, species = { "glintle" }, prop = "none" },
	{ id = "springs_mirrors", district = "springs", x = 206, z = 182, radius = 12, day = "hide", night = "circle", count = 5, species = { "prizzle", "glintle" }, prop = "none" },
	{ id = "springs_ballet", district = "springs", x = 232, y = 36, z = 48, radius = 12, day = "swim", night = "swim", count = 5, species = { "chimbo" }, prop = "none" },
	{ id = "gorge_echo_class", district = "gorge", x = -168, z = -152, radius = 12, day = "stage", night = "stage", count = 4, species = { "chimbo", "flapsi" }, prop = "none" },
	{ id = "gorge_bellringers", district = "gorge", x = -152, z = -236, radius = 12, day = "jump", night = "sleep", count = 5, species = { "chimbo" }, prop = "bell_ropes" },
	{ id = "gorge_kites", district = "gorge", x = -244, z = -258, radius = 12, day = "tag", night = "sit", count = 4, species = { "flapsi", "glintle" }, prop = "none" },
	{ id = "gorge_raft", district = "gorge", x = -212, y = -36, z = -248, radius = 14, day = "race", night = "swim", count = 4, species = { "glintle", "fungloo" }, prop = "nutshell_boats" },
	{ id = "star_organists", district = "starfall", x = 2, z = 214, radius = 13, day = "jump", night = "stage", count = 5, species = { "chimbo", "prizzle" }, prop = "none" },
	{ id = "star_wishers", district = "starfall", x = -96, z = 222, radius = 13, day = "circle", night = "sit", count = 6, species = { "glintle" }, prop = "star_fire" },
	{ id = "star_readers", district = "starfall", x = -32, y = 12, z = 244, radius = 11, day = "sit", night = "sit", count = 4, species = { "flapsi", "fungloo" }, prop = "book_pile" },
	{ id = "star_parade", district = "starfall", x = 16, z = 254, radius = 13, day = "line", night = "drift", count = 6, species = { "prizzle", "chimbo" }, prop = "none" },
}

-- A day has five stops, the walk between them follows PATHS (and lifts). v2 = on the ground, v3 = this floor. First stop = work, last = home for the night.
Plan.RESIDENT_ROUTES = {
	{ id = "tink", name = "Tink", district = "camp", job = "tunes the crystals", stops = { v2(20, 24), v2(-16, -40), v2(0, 114), v2(150, -176), v2(-56, 86) } },
	{ id = "cobble", name = "Cobble", district = "camp", job = "cooks gem soup", stops = { v2(-58, 78), v2(-22, 28), v2(36, 24), v2(-22, 28), v2(-64, 86) } },
	{ id = "tock", name = "Tock", district = "camp", job = "runs the gem pods", stops = { v2(-10, 114), v2(0, 30), v2(98, 80), v2(0, 128), v2(-10, 114) } },
	{ id = "morel", name = "Morel", district = "lantern", job = "waters the mushrooms", stops = { v2(-164, 30), v2(-196, 40), v2(-224, 4), v2(-160, -30), v2(-164, 30) } },
	{ id = "glimm", name = "Glimm", district = "lantern", job = "lights the lanterns", stops = { v2(-134, 40), v2(-124, -40), v2(-118, -100), v2(-116, 108), v2(-222, -10) } },
	{ id = "prism", name = "Prism", district = "prism", job = "turns the mirrors", stops = { v2(204, -156), v2(180, -172), v2(150, -172), v2(232, -136), v2(204, -156) } },
	{ id = "pocket", name = "Pocket", district = "prism", job = "digs for buttons, finds gems", stops = { v3(158, 26, -190), v3(122, 25, -146), v3(94, 24, -114), v3(122, 25, -146), v3(158, 26, -190) } },
	{ id = "misty", name = "Misty", district = "springs", job = "bathes all day", stops = { v2(262, -34), v2(258, 10), v2(246, 50), v2(232, 92), v2(262, -34) } },
	{ id = "old_oar", name = "Old Oar", district = "springs", job = "steers the gem boats", stops = { v3(140, -35, 38), v3(0, -36, -72), v3(-121, -35, -48), v3(0, -36, -72), v3(140, -35, 38) } },
	{ id = "ding_dong", name = "Ding-Dong", district = "gorge", job = "rings the Great Chime", stops = { v2(-138, -224), v2(-172, -140), v2(-148, -116), v2(-104, -214), v2(-138, -224) } },
	{ id = "yodel", name = "Yodel", district = "gorge", job = "collects echoes in jars", stops = { v3(-222, 14, -160), v3(-226, 14, -196), v3(-224, 14, -146), v3(-222, 14, -160), v3(-226, 14, -196) } },
	{ id = "astra", name = "Astra", district = "starfall", job = "counts the stars", stops = { v2(64, 232), v2(90, 226), v2(30, 252), v2(-20, 262), v3(44, 132, 240) } },
	{ id = "hush", name = "Hush", district = "starfall", job = "glowworm librarian", stops = { v3(-26, 12, 240), v3(-62, 12, 208), v3(-22, 14, 188), v3(14, 12, 216), v3(-26, 12, 240) } },
}

-- Same fields as WILD in world/MeadowLife.luau.
Plan.WILD_ZONES = {
	{ id = "PlazaLawn", x = 10, z = 58, radius = 16, count = 4, species = "prizzle, chimbo", act = "herd" },
	{ id = "GardenSide", x = 62, z = -24, radius = 16, count = 3, spot = "hollow_garden" },
	{ id = "HeartFoot", x = -36, z = -44, radius = 14, count = 4, species = "glintle, prizzle", act = "tag" },
	{ id = "OnHalo", x = -8, y = 60, z = -100, radius = 6, count = 3, species = "prizzle", act = "sit" },
	{ id = "NorthGate", x = 60, z = -98, radius = 18, count = 4, species = "chimbo, glintle", act = "herd" },
	{ id = "BehindHeart", x = -46, z = -108, radius = 18, count = 4, species = "glintle", act = "herd" },
	{ id = "RootHall", x = -8, y = -36, z = -64, radius = 20, count = 4, species = "glintle", act = "swim" },
	{ id = "SouthRound", x = -36, z = 120, radius = 14, count = 3, species = "prizzle, chimbo" },
	{ id = "InGlowCave", x = -78, y = 0, z = -8, radius = 16, count = 4, spot = "hollow_cave" },
	{ id = "OnKnoll", x = -88, y = 36, z = -6, radius = 14, count = 3, species = "flapsi", act = "float" },
	{ id = "WestSlope", x = -92, z = 90, radius = 18, count = 4, species = "fungloo, glintle", act = "herd" },
	{ id = "InLanternHall", x = -186, y = -4, z = -30, radius = 18, count = 5, species = "fungloo, flapsi" },
	{ id = "MesaTop", x = -230, z = 24, radius = 20, count = 5, species = "fungloo", act = "herd" },
	{ id = "MesaTag", x = -166, z = -64, radius = 12, count = 3, species = "fungloo, flapsi", act = "tag" },
	{ id = "OnLumen", x = -192, y = 110, z = -20, radius = 14, count = 3, species = "flapsi, fungloo", act = "sit" },
	{ id = "WestRim", x = -254, z = 108, radius = 20, count = 4, species = "flapsi", act = "float" },
	{ id = "CathedralBench", x = 168, z = -164, radius = 14, count = 3, spot = "hollow_prism" },
	{ id = "RidgeHerd", x = 212, z = -126, radius = 14, count = 4, species = "prizzle, chimbo", act = "herd" },
	{ id = "NorthRim", x = 116, z = -261, radius = 18, count = 4, species = "glintle, chimbo", act = "tag" },
	{ id = "MineWalkers", x = 122, y = 25, z = -146, radius = 6, count = 3, species = "glintle" },
	{ id = "LookoutSit", x = 232, y = 126, z = -206, radius = 8, count = 3, species = "prizzle", act = "sit" },
	{ id = "PadSide", x = 250, z = -54, radius = 14, count = 3, species = "chimbo, prizzle" },
	{ id = "BathersTop", x = 252, y = 64, z = -32, radius = 11, count = 3, species = "chimbo", act = "swim" },
	{ id = "BathersLow", x = 218, y = 26, z = 86, radius = 14, count = 3, spot = "hollow_springs", act = "swim" },
	{ id = "Moonwell", x = 164, y = -36, z = 50, radius = 26, count = 5, species = "glintle, chimbo", act = "swim" },
	{ id = "MirrorHerd", x = 220, z = 190, radius = 20, count = 4, species = "prizzle, glintle", act = "herd" },
	{ id = "EastWoods", x = 148, z = 130, radius = 18, count = 4, species = "glintle, prizzle", act = "tag" },
	{ id = "GorgeFloat", x = -196, y = 30, z = -196, radius = 24, count = 4, species = "flapsi, glintle", act = "float" },
	{ id = "GorgeSwim", x = -204, y = -36, z = -226, radius = 14, count = 3, species = "glintle", act = "swim" },
	{ id = "GorgePlateau", x = -140, z = -268, radius = 18, count = 4, species = "chimbo, glintle", act = "herd" },
	{ id = "BrookSide", x = -76, z = -212, radius = 14, count = 3, species = "fungloo, chimbo" },
	{ id = "SecretGeode", x = -256, y = 14, z = -206, radius = 10, count = 3, spot = "hollow_geode" },
	{ id = "TerraceLow", x = -56, z = 180, radius = 16, count = 4, species = "prizzle, glintle", act = "herd" },
	{ id = "TerraceTop", x = -10, z = 246, radius = 16, count = 4, species = "glintle, chimbo", act = "tag" },
	{ id = "MazeWalkers", x = 40, y = 12, z = 248, radius = 6, count = 3, species = "flapsi, fungloo" },
	{ id = "StarMesa", x = -200, z = 196, radius = 18, count = 4, species = "prizzle, flapsi", act = "herd" },
	{ id = "SouthEast", x = 158, z = 254, radius = 20, count = 4, species = "chimbo", act = "herd" },
	{ id = "OnPerch", x = 128, y = 112, z = 222, radius = 9, count = 3, spot = "hollow_perch", act = "sit" },
}

-- Small things that answer when touched. `note` = step of the pentatonic scale, so any order sounds good.
Plan.REACTIVE = {
	{ district = "camp", x = 16, z = -136, what = "touch_crystal", note = 1 },
	{ district = "camp", x = -72, z = -72, what = "chime_flower", note = 2 },
	{ district = "camp", x = -24, z = -72, what = "hum_stone", note = 3 },
	{ district = "camp", x = -48, z = -40, what = "glow_beetles", note = 4 },
	{ district = "camp", x = 99, z = 10, what = "touch_crystal", note = 5 },
	{ district = "camp", x = -88, z = 16, what = "chime_flower", note = 1 },
	{ district = "camp", x = -56, z = 24, what = "hum_stone", note = 2 },
	{ district = "camp", x = 56, z = 88, what = "glow_beetles", note = 3 },
	{ district = "camp", x = 67, z = 103, what = "touch_crystal", note = 4 },
	{ district = "camp", x = -64, z = 112, what = "chime_flower", note = 5 },
	{ district = "gorge", x = -120, z = -264, what = "echo_shell", note = 1 },
	{ district = "gorge", x = -80, z = -264, what = "wind_bell", note = 2 },
	{ district = "gorge", x = 16, z = -264, what = "touch_crystal", note = 3 },
	{ district = "gorge", x = -57, z = -250, what = "moss_cushion", note = 4 },
	{ district = "gorge", x = -240, z = -248, what = "echo_shell", note = 5 },
	{ district = "gorge", x = -80, z = -240, what = "wind_bell", note = 1 },
	{ district = "gorge", x = -23, z = -226, what = "touch_crystal", note = 2 },
	{ district = "gorge", x = -85, z = -214, what = "moss_cushion", note = 3 },
	{ district = "gorge", x = -280, z = -200, what = "echo_shell", note = 4 },
	{ district = "gorge", x = -200, z = -200, what = "wind_bell", note = 5 },
	{ district = "gorge", x = -32, z = -200, what = "touch_crystal", note = 1 },
	{ district = "gorge", x = 0, z = -200, what = "moss_cushion", note = 2 },
	{ district = "gorge", x = -116, z = -195, what = "echo_shell", note = 3 },
	{ district = "gorge", x = -136, z = -184, what = "wind_bell", note = 4 },
	{ district = "gorge", x = -80, z = -184, what = "touch_crystal", note = 5 },
	{ district = "gorge", x = -264, z = -160, what = "moss_cushion", note = 1 },
	{ district = "gorge", x = -101, z = -157, what = "echo_shell", note = 2 },
	{ district = "gorge", x = -128, z = -152, what = "wind_bell", note = 3 },
	{ district = "gorge", x = -40, z = -144, what = "touch_crystal", note = 4 },
	{ district = "gorge", x = -125, z = -123, what = "moss_cushion", note = 5 },
	{ district = "gorge", x = -200, z = -120, what = "echo_shell", note = 1 },
	{ district = "lantern", x = -184, z = -96, what = "puff_mushroom", note = 1 },
	{ district = "lantern", x = -272, z = -64, what = "lantern_bulb", note = 2 },
	{ district = "lantern", x = -216, z = -64, what = "drip_cup", note = 3 },
	{ district = "lantern", x = -96, z = -64, what = "touch_crystal", note = 4 },
	{ district = "lantern", x = -112, z = -49, what = "puff_mushroom", note = 5 },
	{ district = "lantern", x = -264, z = -24, what = "lantern_bulb", note = 1 },
	{ district = "lantern", x = -136, z = -15, what = "drip_cup", note = 2 },
	{ district = "lantern", x = -208, z = 0, what = "touch_crystal", note = 3 },
	{ district = "lantern", x = -121, z = 24, what = "puff_mushroom", note = 4 },
	{ district = "lantern", x = -264, z = 40, what = "lantern_bulb", note = 5 },
	{ district = "lantern", x = -147, z = 56, what = "drip_cup", note = 1 },
	{ district = "lantern", x = -160, z = 64, what = "touch_crystal", note = 2 },
	{ district = "lantern", x = -240, z = 80, what = "puff_mushroom", note = 3 },
	{ district = "lantern", x = -200, z = 80, what = "lantern_bulb", note = 4 },
	{ district = "lantern", x = -115, z = 88, what = "drip_cup", note = 5 },
	{ district = "lantern", x = -216, z = 96, what = "touch_crystal", note = 1 },
	{ district = "lantern", x = -264, z = 104, what = "puff_mushroom", note = 2 },
	{ district = "lantern", x = -288, z = 120, what = "lantern_bulb", note = 3 },
	{ district = "lantern", x = -136, z = 120, what = "drip_cup", note = 4 },
	{ district = "lantern", x = -184, z = 176, what = "touch_crystal", note = 5 },
	{ district = "lantern", x = -264, z = 184, what = "puff_mushroom", note = 1 },
	{ district = "lantern", x = -240, z = 200, what = "lantern_bulb", note = 2 },
	{ district = "lantern", x = -248, z = 216, what = "drip_cup", note = 3 },
	{ district = "prism", x = 80, z = -288, what = "prism_spinner", note = 1 },
	{ district = "prism", x = 168, z = -280, what = "touch_crystal", note = 2 },
	{ district = "prism", x = 88, z = -264, what = "rainbow_shard", note = 3 },
	{ district = "prism", x = 136, z = -256, what = "gem_popper", note = 4 },
	{ district = "prism", x = 232, z = -240, what = "prism_spinner", note = 5 },
	{ district = "prism", x = 19, z = -238, what = "touch_crystal", note = 1 },
	{ district = "prism", x = 56, z = -232, what = "rainbow_shard", note = 2 },
	{ district = "prism", x = 184, z = -208, what = "gem_popper", note = 3 },
	{ district = "prism", x = 38, z = -200, what = "prism_spinner", note = 4 },
	{ district = "prism", x = 104, z = -200, what = "touch_crystal", note = 5 },
	{ district = "prism", x = 80, z = -193, what = "rainbow_shard", note = 1 },
	{ district = "prism", x = 280, z = -192, what = "gem_popper", note = 2 },
	{ district = "prism", x = 40, z = -184, what = "prism_spinner", note = 3 },
	{ district = "prism", x = 264, z = -144, what = "touch_crystal", note = 4 },
	{ district = "prism", x = 106, z = -126, what = "rainbow_shard", note = 5 },
	{ district = "prism", x = 96, z = -112, what = "gem_popper", note = 1 },
	{ district = "prism", x = 72, z = -104, what = "prism_spinner", note = 2 },
	{ district = "prism", x = 135, z = -96, what = "touch_crystal", note = 3 },
	{ district = "prism", x = 192, z = -96, what = "rainbow_shard", note = 4 },
	{ district = "prism", x = 240, z = -80, what = "gem_popper", note = 5 },
	{ district = "prism", x = 288, z = -80, what = "prism_spinner", note = 1 },
	{ district = "prism", x = 184, z = -64, what = "touch_crystal", note = 2 },
	{ district = "prism", x = 114, z = -59, what = "rainbow_shard", note = 3 },
	{ district = "springs", x = 128, z = -20, what = "bubble_vent", note = 1 },
	{ district = "springs", x = 144, z = -16, what = "mirror_petal", note = 2 },
	{ district = "springs", x = 184, z = 0, what = "touch_crystal", note = 3 },
	{ district = "springs", x = 288, z = 40, what = "steam_whistle", note = 4 },
	{ district = "springs", x = 120, z = 56, what = "bubble_vent", note = 5 },
	{ district = "springs", x = 272, z = 80, what = "mirror_petal", note = 1 },
	{ district = "springs", x = 110, z = 85, what = "touch_crystal", note = 2 },
	{ district = "springs", x = 104, z = 120, what = "steam_whistle", note = 3 },
	{ district = "springs", x = 144, z = 144, what = "bubble_vent", note = 4 },
	{ district = "springs", x = 232, z = 144, what = "mirror_petal", note = 5 },
	{ district = "springs", x = 256, z = 184, what = "touch_crystal", note = 1 },
	{ district = "springs", x = 256, z = 208, what = "steam_whistle", note = 2 },
	{ district = "springs", x = 200, z = 216, what = "bubble_vent", note = 3 },
	{ district = "springs", x = 216, z = 264, what = "mirror_petal", note = 4 },
	{ district = "starfall", x = -66, z = 126, what = "basalt_key", note = 1 },
	{ district = "starfall", x = -108, z = 127, what = "star_bulb", note = 2 },
	{ district = "starfall", x = 46, z = 137, what = "touch_crystal", note = 3 },
	{ district = "starfall", x = -35, z = 148, what = "wish_dandelion", note = 4 },
	{ district = "starfall", x = -120, z = 160, what = "basalt_key", note = 5 },
	{ district = "starfall", x = 72, z = 160, what = "star_bulb", note = 1 },
	{ district = "starfall", x = -40, z = 168, what = "touch_crystal", note = 2 },
	{ district = "starfall", x = -56, z = 176, what = "wish_dandelion", note = 3 },
	{ district = "starfall", x = -96, z = 192, what = "basalt_key", note = 4 },
	{ district = "starfall", x = -160, z = 200, what = "star_bulb", note = 5 },
	{ district = "starfall", x = -48, z = 200, what = "touch_crystal", note = 1 },
	{ district = "starfall", x = -216, z = 240, what = "wish_dandelion", note = 2 },
	{ district = "starfall", x = 112, z = 240, what = "basalt_key", note = 3 },
	{ district = "starfall", x = 160, z = 240, what = "star_bulb", note = 4 },
	{ district = "starfall", x = -176, z = 264, what = "touch_crystal", note = 5 },
	{ district = "starfall", x = 168, z = 280, what = "wish_dandelion", note = 1 },
	{ district = "starfall", x = -128, z = 288, what = "basalt_key", note = 2 },
	{ district = "starfall", x = 80, z = 288, what = "star_bulb", note = 3 },
}

-- Same fields as SHARDS in world/MeadowLife.luau.
Plan.SHARDS = {
	{ x = -14, z = 58, kind = "cluster", count = 3, spacing = 2 },
	{ x = 52, z = -18, kind = "cluster", count = 3, spacing = 2 },
	{ x = -34, z = -112, kind = "cluster", count = 3, spacing = 2 },
	{ x = 74, z = 86, kind = "cluster", count = 3, spacing = 2 },
	{ x = -84, z = 118, kind = "cluster", count = 3, spacing = 2 },
	{ x = -156, z = 104, kind = "cluster", count = 3, spacing = 2 },
	{ x = -238, z = 150, kind = "cluster", count = 3, spacing = 2 },
	{ x = -208, z = 26, kind = "cluster", count = 3, spacing = 2 },
	{ x = -262, z = -100, kind = "cluster", count = 3, spacing = 2 },
	{ x = -140, z = -84, kind = "cluster", count = 3, spacing = 2 },
	{ x = -84, z = -150, kind = "cluster", count = 3, spacing = 2 },
	{ x = -30, z = -266, kind = "cluster", count = 3, spacing = 2 },
	{ x = 84, z = -160, kind = "cluster", count = 3, spacing = 2 },
	{ x = 152, z = -120, kind = "cluster", count = 3, spacing = 2 },
	{ x = 190, z = -250, kind = "cluster", count = 3, spacing = 2 },
	{ x = 170, z = -30, kind = "cluster", count = 3, spacing = 2 },
	{ x = 276, z = 132, kind = "cluster", count = 3, spacing = 2 },
	{ x = 236, z = 226, kind = "cluster", count = 3, spacing = 2 },
	{ x = 140, z = 180, kind = "cluster", count = 3, spacing = 2 },
	{ x = -120, z = 246, kind = "cluster", count = 3, spacing = 2 },
	{ x = 232, y = 126, z = -200 },
	{ x = -192, y = 112, z = -20 },
	{ x = 44, y = 146, z = 240 },
	{ x = -8, y = 60, z = -28 },
	{ x = -240, y = 100, z = -214 },
	{ x = 116, y = 104, z = -218 },
	{ x = 206, y = 62, z = 8 },
	{ x = -146, y = 92, z = 4 },
	{ x = -48, y = 96, z = 226 },
	{ x = 16, y = -38, z = -84 },
	{ x = 180, y = 26, z = -192 },
	{ x = 164, y = -33, z = 42 },
	{ x = -252, z = -268 },
	{ x = 110, z = 278 },
	{ x = 40, y = -35, z = -26, yaw = 45, kind = "trail", count = 6, spacing = 5 },
	{ x = -90, y = -35, z = -60, yaw = 70, kind = "trail", count = 6, spacing = 5 },
	{ x = -122, y = -2, z = -27, yaw = 80, kind = "trail", count = 6, spacing = 5 },
	{ x = -62, y = 12, z = 208, yaw = 60, kind = "trail", count = 6, spacing = 5 },
	{ x = -108, y = 47, z = -182, yaw = 0, kind = "trail", count = 6, spacing = 5 },
	{ x = 86, y = 63, z = -108, yaw = 140, kind = "trail", count = 6, spacing = 5 },
	{ x = 284, z = -20, yaw = 0, kind = "trail", count = 6, spacing = 5 },
	{ x = 0, z = 118, yaw = 0, kind = "trail", count = 6, spacing = 5 },
}

-- Five of them hold a capsule each day, from different districts.
Plan.CAPSULES = {
	{ district = "camp", x = -46, z = 66 },
	{ district = "camp", x = 16, y = -38, z = -84 },
	{ district = "camp", x = 68, y = 40, z = -28 },
	{ district = "lantern", x = -254, y = -2, z = -70 },
	{ district = "lantern", x = -200, y = 94, z = -20 },
	{ district = "lantern", x = -238, y = -6, z = 44 },
	{ district = "prism", x = 170, y = 112, z = -198 },
	{ district = "prism", x = 180, y = 26, z = -192 },
	{ district = "prism", x = 240, z = -240 },
	{ district = "springs", x = 192, y = -34, z = 58 },
	{ district = "springs", x = 212, z = 186 },
	{ district = "springs", x = 280, z = 60 },
	{ district = "gorge", x = -193, y = 76, z = -193 },
	{ district = "gorge", x = -48, z = -190 },
	{ district = "gorge", x = -262, z = -276 },
	{ district = "starfall", x = -44, y = 12, z = 250 },
	{ district = "starfall", x = 110, z = 278 },
	{ district = "starfall", x = -240, z = 236 },
}

-- Ground may differ by 5 studs within 9 studs around the centre, else the service refuses them.
Plan.SIGHTINGS = {
	{ district = "camp", x = 0, z = 20 },
	{ district = "camp", x = -20, z = 92 },
	{ district = "camp", x = 36, z = 86 },
	{ district = "lantern", x = -240, z = 78 },
	{ district = "lantern", x = -192, z = 36 },
	{ district = "lantern", x = -216, z = -66 },
	{ district = "prism", x = 162, z = -114 },
	{ district = "prism", x = 252, z = -162 },
	{ district = "prism", x = 186, z = -234 },
	{ district = "springs", x = 218, z = 86 },
	{ district = "springs", x = 244, z = 8 },
	{ district = "springs", x = 252, z = -32 },
	{ district = "gorge", x = -156, z = -264 },
	{ district = "gorge", x = -96, z = -222 },
	{ district = "gorge", x = -120, z = -264 },
	{ district = "starfall", x = 18, z = 192 },
	{ district = "starfall", x = -90, z = 198 },
	{ district = "starfall", x = 36, z = 232 },
}

Plan.METEORS = {
	{ district = "camp", x = 20, z = 40, radius = 36 },
	{ district = "lantern", x = -204, z = 10, radius = 40 },
	{ district = "prism", x = 176, z = -150, radius = 34 },
	{ district = "springs", x = 196, z = 150, radius = 40 },
	{ district = "gorge", x = -110, z = -240, radius = 34 },
	{ district = "starfall", x = -40, z = 226, radius = 42 },
}

-- Real lights only. Everything else glows by Neon and colour. `shadow` never.
Plan.LIGHTS = {
	{ id = "heart", at = v3(-8, 40, -52), range = 60, brightness = 1.4, color = C.rose },
	{ id = "plaza", at = v3(-2, 14, 22), range = 44, brightness = 1, color = C.lilac },
	{ id = "kiosk", at = v3(-27, 12, 38), range = 24, brightness = 1, color = C.peach },
	{ id = "glow_cave", at = v3(-78, 9, -8), range = 34, brightness = 1.3, color = C.teal },
	{ id = "root_hall", at = v3(-8, -24, -64), range = 50, brightness = 1.3, color = C.rose },
	{ id = "lumen", at = v3(-192, 82, -20), range = 60, brightness = 1.3, color = C.peach },
	{ id = "lantern_hall", at = v3(-190, 14, -25), range = 44, brightness = 1.3, color = C.teal },
	{ id = "spore_hall", at = v3(-222, 8, 36), range = 34, brightness = 1.2, color = C.teal },
	{ id = "drip_hall", at = v3(-240, 10, -64), range = 32, brightness = 1.2, color = C.moss },
	{ id = "cathedral", at = v3(172, 90, -184), range = 56, brightness = 1.4, color = C.sky },
	{ id = "gem_mine", at = v3(164, 40, -186), range = 36, brightness = 1.2, color = C.lilac },
	{ id = "everbloom", at = v3(164, 56, 50), range = 60, brightness = 1.3, color = C.pearl },
	{ id = "moonwell", at = v3(164, -22, 50), range = 48, brightness = 1.3, color = C.water },
	{ id = "chime", at = v3(-193, 70, -193), range = 60, brightness = 1.3, color = C.mint },
	{ id = "gorge_river", at = v3(-198, -20, -210), range = 48, brightness = 1.1, color = C.water },
	{ id = "geode", at = v3(-256, 24, -206), range = 28, brightness = 1.3, color = C.mint },
	{ id = "organ", at = v3(44, 100, 226), range = 60, brightness = 1.3, color = C.peach },
	{ id = "worm_hall", at = v3(-32, 24, 244), range = 32, brightness = 1.2, color = C.teal },
	{ id = "perch", at = v3(128, 120, 222), range = 26, brightness = 1, color = C.peach },
	{ id = "ridge_pad", at = v3(264, 100, -88), range = 26, brightness = 1, color = C.sky },
}

-- Where three levels lie above each other. Kinds: cave (id), ground, bridge (id), island (id), landmark (id), arch (id).
Plan.STACKS = {
	{ id = "heart", x = 23, z = -77, low = "cave:root_hall", middle = "ground", high = "bridge:halo" },
	{ id = "west_round", x = -122, z = -29, low = "cave:lantern_way", middle = "ground", high = "bridge:heart_bridge" },
	{ id = "river_west", x = -92, z = -46, low = "cave:river", middle = "ground", high = "bridge:heart_bridge" },
	{ id = "lantern", x = -204, z = -30, low = "cave:lantern_hall", middle = "ground", high = "landmark:old_lumen" },
	{ id = "gorge", x = -206, z = -231, low = "ground", middle = "bridge:high_ribbon", high = "island:echo_stone_a" },
	{ id = "chime", x = -183, z = -194, low = "ground", middle = "bridge:echo_steps", high = "arch:great_chime_arch" },
	{ id = "prism_round", x = 112, z = -134, low = "cave:mine_way", middle = "ground", high = "bridge:prism_bridge" },
	{ id = "cathedral", x = 170, z = -190, low = "cave:gem_mine", middle = "ground", high = "landmark:prism_cathedral" },
	{ id = "moonwell", x = 162, z = 68, low = "ground", middle = "bridge:moon_arch", high = "landmark:everbloom" },
	{ id = "organ", x = 40, z = 250, low = "cave:maze_b", middle = "ground", high = "landmark:star_organ" },
	{ id = "gull", x = -48, z = 225, low = "cave:maze_a", middle = "ground", high = "island:gull_rock" },
}

Plan.TERRAIN = {
	base = 0,
	discY = Plan.DISC_Y,
	seed = 29,
	half = 360,
	top = 144,
	steep = 1.15,
	-- slots 29 to 31 belong to this site, 39 to 41 are a proposal (check that nobody took them)
	slots = {
		ground = { slot = 29, material = "Slate", variant = "SP_HollowGround", studsPerTile = 22, color = C.floor },
		path = { slot = 30, material = "Pavement", variant = "SP_HollowPath", studsPerTile = 20, color = C.path },
		slope = { slot = 31, material = "Basalt", variant = "SP_HollowCliff", studsPerTile = 34, color = C.shade },
		moss = { slot = 39, material = "LeafyGrass", variant = "SP_HollowMoss", studsPerTile = 16, color = C.moss },
		frost = { slot = 40, material = "Glacier", variant = "SP_HollowFrost", studsPerTile = 26, color = C.lilac },
		cave = { slot = 41, material = "Limestone", variant = "SP_HollowCave", studsPerTile = 28, color = C.crystal },
	},
	zones = {
		{ slot = "moss", x = -200, z = 10, rx = 90, rz = 120, edge = 10 },
		{ slot = "moss", x = -60, z = 90, rx = 34, rz = 26, edge = 8 },
		{ slot = "frost", x = 200, z = -190, rx = 110, rz = 100, edge = 10 },
		{ slot = "frost", x = 240, z = 30, rx = 50, rz = 90, edge = 8 },
		{ slot = "moss", below = -20 },
	},
}

return table.freeze(Plan)
