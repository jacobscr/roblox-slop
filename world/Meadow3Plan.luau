--!strict
-- Bubble Meadow, third relief: a theme-park island instead of a plate. Data only; formulas: Relief3, checks:
-- tools/relief3_check.py (reads this very file, so keep it to plain tables and the calls that are used here).
-- Local studs, north = -Z, yaw in degrees, front is -Z. Same field names as MeadowPlan wherever a builder reads them.
--
-- HEIGHTS TO REMEMBER: village 0, river floor -4 to -19, lake water -26, lake bed -28.5, blue hole -48, cloud sea -76,
-- fields crest 50, forest hills 42, spring plateau 96, mushroom summit 96
-- (with the High Cap on it 177). The builders in world/meadow3 set these numbers: falls 120 over the lake in steps
-- of 40, 84 and 120; The High Cap needs a flat summit of radius 24; lighthouse and sea stacks bring their own rock.

local Kit = require(script.Parent.Kit)
local Old = require(script.Parent.MeadowPlan)
local Relief3 = require(script.Parent.Relief3)

local v2, v3 = Vector2.new, Vector3.new

local Plan = {}

Plan.DISC_Y = -76
Plan.WATER_TOP = -26
Plan.WALLS = { low = -90, high = 210 } -- for Kit.borderWalls
Plan.CEILING = 190 -- for context.ceiling: over the highest ground; Kit.ground looks 260 studs down from there
Plan.COLORS = Old.COLORS

local HILL, CLOUD, ROCKS = "PompomHill", "CloudEdge", "RoundRocks"
Plan.BORDER = {
	{ x = -296, z = -184, kind = HILL, top = 20 },
	{ x = -278, z = -232, kind = HILL, top = 22 },
	{ x = -228, z = -280, kind = HILL, top = 22 },
	{ x = -150, z = -300, kind = HILL, top = 18 },
	{ x = -20, z = -298, kind = HILL, top = 16 },
	{ x = 90, z = -296, kind = ROCKS, top = 14 },
	{ x = 150, z = -298, kind = CLOUD, top = -70 },
	{ x = 250, z = -296, kind = CLOUD, top = -70 },
	{ x = 296, z = -250, kind = CLOUD, top = -70 },
	{ x = 300, z = -172, kind = CLOUD, top = -60 },
	{ x = 304, z = -20, kind = CLOUD, top = -60 },
	{ x = 304, z = 60, kind = ROCKS, top = 12 },
	{ x = 298, z = 170, kind = HILL, top = 14 },
	{ x = 288, z = 204, kind = HILL, top = 16 },
	{ x = 262, z = 250, kind = HILL, top = 18 },
	{ x = 216, z = 282, kind = HILL, top = 18 },
	{ x = 150, z = 300, kind = HILL, top = 12 },
	{ x = 0, z = 296, kind = CLOUD, top = -44 },
	{ x = -150, z = 302, kind = HILL, top = 16 },
	{ x = -214, z = 294, kind = HILL, top = 18 },
	{ x = -264, z = 258, kind = HILL, top = 20 },
	{ x = -290, z = 206, kind = HILL, top = 18 },
	{ x = -300, z = 150, kind = HILL, top = 14 },
	{ x = -298, z = 20, kind = CLOUD, top = -50 },
	{ x = -302, z = -120, kind = HILL, top = 18 },
} :: { Kit.BorderPoint }

-- The ground -------------------------------------------------------------------

-- The only dry place that may be flat: rocket port in the west, lawn in the middle, market in the southeast.
Plan.VILLAGE_SQUARE = { x = -8, z = 42, rx = 86, rz = 68 }

Plan.SPIRAL = {
	kind = "spiral", x = -220, z = -18, r1 = 76, r2 = 30, y1 = 8, y2 = 96, turns = 1.65, start = 0, width = 11, cliff = 17,
} :: Relief3.Spiral

Plan.SHAPES = {
	-- The village of stage 2, as it stands. Numbers 1 to 11 of the old plan without the flat pad ramps.
	{ kind = "mound", x = 16, z = -66, rx = 40, rz = 40, height = 7 },
	{ kind = "mound", x = -62, z = -46, rx = 34, rz = 34, height = 5 },
	{ kind = "plateau", x = 62, z = -22, rx = 13, rz = 13, edge = 6, top = -2 },
	{ kind = "ramp", x1 = 13.3, z1 = -24, y1 = 0, x2 = 14.7, z2 = -46, y2 = 3.7, width = 12 },
	{ kind = "mound", x = -46, z = 112, rx = 34, rz = 18, height = 7 },
	{ kind = "plateau", x = 40, z = 94, rx = 31, rz = 30, edge = 6, top = 0 }, -- Market Street
	{ kind = "mound", x = -84, z = -86, rx = 26, rz = 24, height = 8 },
	{ kind = "mound", x = 80, z = -90, rx = 30, rz = 24, height = 9 },
	{ kind = "mound", x = 86, z = 30, rx = 22, rz = 20, height = 6 }, -- PodHouseE
	-- Rocket port: level ground for the three flower pads (world/meadow3/village/RocketPort, front to the east).
	{ kind = "plateau", x = -65, z = 22, rx = 30, rz = 46, edge = 6, top = 0 },

	-- The Greatwood: a shelf behind the village, two cliffs higher up in the north.
	{ kind = "plateau", x = -60, z = -166, rx = 150, rz = 54, edge = 18, top = 15 },
	{ kind = "mound", x = -60, z = -146, rx = 17, rz = 17, height = 4 },
	{ kind = "mound", x = -20, z = -146, rx = 17, rz = 17, height = 4 },
	{ kind = "mound", x = -112, z = -140, rx = 30, rz = 24, height = 10 },
	{ kind = "mound", x = 52, z = -146, rx = 40, rz = 30, height = 11 },
	{
		kind = "steps", radius = 12, foot = 16, count = 2, tread = 20, cliff = 9, wobble = 4,
		points = { v3(-236, 34, -238), v3(-130, 42, -262), v3(-60, 44, -262), v3(10, 40, -268), v3(56, 38, -270) },
	},
	{ kind = "mound", x = -226, z = -140, rx = 60, rz = 44, height = 16 },

	-- Spore Mountain: the mountain is one path that winds up. Beside it the terrace of the fairy ring.
	{ kind = "plateau", x = -220, z = -18, rx = 84, rz = 84, edge = 24, top = 8 },
	Plan.SPIRAL,
	{ kind = "plateau", x = -220, z = -18, rx = 26, rz = 26, edge = 5, top = 96 }, -- the foot of the giant fungus
	{ kind = "spire", x = -174, z = -76, radius = 17, top = 53, flank = 11 },
	{ kind = "ridge", points = { v3(-290, 30, 118), v3(-250, 26, 112), v3(-206, 20, 116) }, width = 14, flank = 30 },

	-- Windward Terraces: four flower terraces up to a crest over the clouds.
	{
		kind = "steps", radius = 10, foot = 2, count = 4, tread = 19, cliff = 8, wobble = 5,
		points = { v3(-222, 40, 258), v3(-150, 48, 262), v3(-60, 50, 262), v3(20, 40, 266), v3(100, 32, 268), v3(210, 38, 252) },
	},
	{ kind = "plateau", x = -60, z = 256, rx = 23, rz = 20, edge = 8, top = 50 }, -- the windmill and its yard
	{ kind = "plateau", x = -120, z = 212, rx = 17, rz = 16, edge = 8, top = 24 }, -- Windward Field
	{ kind = "mound", x = 222, z = 146, rx = 54, rz = 34, height = 15 },
	{ kind = "mound", x = 150, z = 146, rx = 36, rz = 24, height = 10 },
	{ kind = "plateau", x = 182, z = 226, rx = 13, rz = 13, edge = 7, top = 29 }, -- Sunstalk Towers

	-- Springhead Falls: a high plateau, two walls of rock that run south to the lake, three steps between them.
	{
		kind = "steps", radius = 27, foot = 12, count = 2, tread = 17, cliff = 9, wobble = 3,
		points = { v3(152, 92, -258), v3(205, 97, -266), v3(258, 95, -254) },
	},
	{ kind = "ridge", points = { v3(205, 61, -250), v3(205, 61, -240) }, width = 66, flank = 9 },
	{ kind = "ridge", points = { v3(205, 16, -218), v3(205, 16, -196) }, width = 64, flank = 9 },
	{ kind = "ridge", points = { v3(158, 88, -240), v3(158, 65, -196), v3(150, 40, -152), v3(138, 29, -139) }, width = 18, flank = 14 },
	{ kind = "ridge", points = { v3(254, 90, -240), v3(256, 66, -190), v3(262, 42, -140), v3(272, 26, -108) }, width = 18, flank = 14 },
	{ kind = "river", points = { v3(205, 90, -274), v3(205, 90, -236) }, width = 18, wall = 7 },
	{ kind = "river", points = { v3(213, 56.5, -212), v3(197, 56.5, -212) }, width = 18, wall = 5 },
	{ kind = "river", points = { v3(205, 12.5, -188), v3(205, 12.5, -166) }, width = 28, wall = 7 },
	{ kind = "river", points = { v3(205, -28.5, -150), v3(205, -28.5, -100) }, width = 34, wall = 10 },
	{ kind = "river", points = { v3(198, 90, -262), v3(180, 90, -262), v3(150, 89, -252), v3(128, 88, -246) }, width = 8, wall = 7 }, -- to Little Falls

	-- Crater Lake: a rim with a gap in the east, then the crater cut out of it.
	{ kind = "ridge", points = { v3(272, 26, -108), v3(288, 20, -70), v3(293, 14, -34), v3(293, 4, -6) }, width = 14, flank = 12 },
	{ kind = "ridge", points = { v3(293, 4, 42), v3(286, 20, 68), v3(258, 32, 96), v3(214, 36, 112), v3(170, 24, 112), v3(150, 12, 118) }, width = 18, flank = 16 },
	{ kind = "basin", x = 206, z = -12, rx = 76, rz = 92, floor = -28.5, wall = 11 },
	{ kind = "river", points = { v3(276, -28.5, 18), v3(305, -30, 18), v3(314, -80, 18), v3(350, -84, 18) }, width = 16, wall = 9 }, -- outflow
	{ kind = "basin", x = 214, z = -56, rx = 20, rz = 18, floor = -48, wall = 13 }, -- the blue hole
	{ kind = "road", points = { v3(180, -28.5, -30), v3(196, -37, -42), v3(212, -48, -54) }, width = 9, shoulder = 5 },
	{ kind = "plateau", x = 243, z = -6, rx = 37, rz = 30, edge = 8, top = -25 }, -- beach; the lighthouse brings its own rock
	{ kind = "mound", x = 232, z = -15, rx = 13, rz = 13, height = 3 }, -- below that rock
	{ kind = "mound", x = 257, z = 4, rx = 13, rz = 13, height = 3 },
	{ kind = "plateau", x = 178, z = 42, rx = 11, rz = 8, edge = 6, top = -24.6 },

	-- The Ribbon River: from Little Falls through the forest, around the village and into the lake.
	{
		kind = "river", width = 16, wall = 11,
		points = {
			v3(88, 6, -236), v3(50, 3, -222), v3(0, 0, -206), v3(-50, -2, -198), v3(-98, -4, -180), v3(-122, -6, -142),
			v3(-116, -8, -90), v3(-111, -10, -40), v3(-111, -11, 10), v3(-114, -12, 60), v3(-106, -13, 106), v3(-80, -14, 136),
			v3(-40, -15, 148), v3(20, -16, 150), v3(68, -17, 144), v3(102, -18, 122), v3(126, -18.6, 94), v3(140, -19, 72), v3(146, -19.5, 63),
			v3(150, -28.5, 57),
		},
	},
	{ kind = "basin", x = 110, z = 208, rx = 34, rz = 34, floor = -4, wall = 9 }, -- the hollow of the maze, a soft hump in it
	{ kind = "mound", x = 110, z = 208, rx = 27, rz = 27, height = 3.4 },
} :: { Relief3.Shape }

-- Ways -------------------------------------------------------------------------

-- On the ground of the village as it is, no bed.
Plan.VILLAGE_PATHS = {
	{ name = "Main", width = 10, points = { v2(0, 78), v2(4, 54), v2(10, 30), v2(12, 0), v2(13.4, -24), v2(15, -49) } },
	{ name = "KioskArm", width = 8, points = { v2(5, 52), v2(28, 52) } },
	{ name = "PadArm", width = 8, points = { v2(0, 72), v2(-24, 62), v2(-42, 37) } },
	{ name = "PondArm", width = 8, points = { v2(12, 4), v2(27, -9), v2(41, -16) } },
	{ name = "BookArm", width = 6, stones = true, points = { v2(24, 59), v2(36, 63), v2(54, 52) } },
	{ name = "NookArm", width = 6, stones = true, points = { v2(12, -4), v2(-20, -22), v2(-47, -36) } },
	{ name = "SouthGate", width = 10, points = { v2(0, 78), v2(2, 128) } },
	{ name = "EastGate", width = 8, points = { v2(12, 4), v2(44, 8), v2(72, 4), v2(103, 0) } },
	{ name = "KioskGate", width = 8, points = { v2(48, 62), v2(80, 78), v2(98, 80) } },
} :: { Kit.Path }

-- With heights: every road cuts its own bed, so these slopes are the slopes of the game. All end on solid banks;
-- what crosses water or a gorge is in BRIDGES, what runs below ground in UNDER_PATHS.
Plan.ROADS = {
	-- The round, clockwise on the map from the south: LoopWest, RavineBridge, LoopEast, CandyBridge.
	{
		name = "LoopWest", width = 10,
		points = {
			v3(111, 3, 146), v3(90, 3, 168), v3(48, 1, 174), v3(2, 2, 175), v3(-50, 3, 178), v3(-98, 5, 172), v3(-134, 6, 144),
			v3(-143, 9, 102), v3(-150, 9, 58), v3(-146, 7.6, 10), v3(-140, 9, -40), v3(-145, 15, -92), v3(-154, 21, -142),
			v3(-143, 26.5, -188), v3(-120, 32, -222), v3(-66, 32, -233), v3(-42, 32, -242), v3(-12, 31, -242), v3(36, 26, -247),
		},
	},
	{
		name = "LoopEast", width = 10,
		points = {
			v3(55, 20, -198), v3(74, 17, -176), v3(94, 13, -146), v3(103, 7, -112), v3(103, 2, -62), v3(103, 0, 0), v3(103, 0, 50),
			v3(96, 1, 82), v3(88, 2, 101),
		},
	},
	-- Gates
	{ name = "WestGate", width = 8, points = { v3(-46, 0, 42), v3(-66, 0, 35), v3(-78, 0, 11), v3(-90, 1, 12) } },
	{
		name = "NorthGate", width = 8,
		points = { v3(15, 3.8, -49), v3(44, 2, -58), v3(48, 1, -92), v3(20, 10, -130), v3(2, 15, -160), v3(-2, 17, -184) },
	},
	-- Spore Mountain
	{ name = "MushroomSpiral", width = 8, bed = false, points = Relief3.spiralPoints(Plan.SPIRAL, 15) },
	{ name = "MushroomFoot", width = 8, points = { v3(-138, 7, 4), v3(-150, 8, -18) } },
	-- Forest
	{
		name = "ForestLane", width = 6,
		points = { v3(-120, 32, -222), v3(-150, 37, -246), v3(-196, 36, -250), v3(-232, 33, -228), v3(-214, 30, -192), v3(-154, 24, -168) },
	},
	{
		name = "NorthWestTrail", width = 6, stones = true,
		points = { v3(-214, 30, -192), v3(-252, 24, -170), v3(-276, 18, -140), v3(-278, 14, -104) },
	},
	{ name = "StumpWay", width = 6, points = { v3(-66, 32, -232), v3(-82, 40, -252), v3(-60, 44, -262), v3(-20, 42, -266) } },
	{ name = "RavineRamp", width = 7, points = { v3(-2, 17, -178), v3(-32, 12, -181), v3(-62, 2, -186), v3(-82, -3.4, -185) } },
	-- Fields
	{
		name = "TerraceWay", width = 8,
		points = { v3(-30, 2.6, 177.2), v3(-28, 10, 197), v3(2, 20, 206), v3(10, 24.7, 219), v3(14, 25, 226), v3(8, 25.6, 232), v3(-12, 33.5, 240), v3(-46, 48, 250) },
	},
	{
		name = "CrestWest", width = 8,
		points = {
			v3(-60, 50, 256), v3(-120, 48, 256), v3(-184, 45, 254), v3(-216, 38, 238), v3(-228, 27, 206), v3(-206, 18, 176),
			v3(-170, 10, 154), v3(-134, 6, 144),
		},
	},
	{ name = "PinwheelArm", width = 8, points = { v3(-98, 5, 172), v3(-102, 14, 190), v3(-112, 24, 202) } },
	{
		name = "CrestEast", width = 8,
		points = {
			v3(14, 25, 226), v3(34, 36, 256), v3(100, 33, 268), v3(156, 35, 264), v3(206, 38, 250), v3(246, 30, 226),
			v3(254, 20, 190), v3(226, 13, 164), v3(176, 9, 160), v3(134, 5, 158), v3(111, 3, 146),
		},
	},
	{ name = "MazeWay", width = 7, points = { v3(48, 1, 174), v3(70, -1, 186), v3(90, -4, 200) } },
	{ name = "RiverSteps", width = 7, points = { v3(-8, 0, 118), v3(-30, -4, 128), v3(-54, -12, 138), v3(-66, -14.4, 141) } },
	{ name = "WestTrail", width = 6, stones = true, points = { v3(-170, 10, 154), v3(-206, 20, 122), v3(-250, 26, 112), v3(-282, 26, 84) } },
	-- Springhead Falls and the rim of the crater
	{
		name = "FallsClimb", width = 8,
		points = { v3(94, 13, -146), v3(108, 16, -147), v3(128, 26, -139), v3(149, 39, -152), v3(157, 64, -196), v3(158, 88, -241) },
	},
	{ name = "FallsTop", width = 8, points = { v3(168, 92, -268), v3(190, 96, -284) } },
	{ name = "SpringRound", width = 6, points = { v3(190, 96, -284), v3(222, 96, -284), v3(244, 95, -264), v3(254, 89, -240) } },
	{
		name = "RimNorth", width = 6,
		points = { v3(254, 89, -240), v3(256, 66, -190), v3(262, 42, -140), v3(272, 26, -108), v3(287, 20, -70), v3(292, 14, -34), v3(292, 4, -6) },
	},
	{
		name = "RimSouth", width = 6,
		points = { v3(292, 4, 42), v3(286, 20, 70), v3(258, 32, 96), v3(214, 36, 112), v3(170, 24, 112), v3(150, 13, 126), v3(138, 8, 141), v3(121, 3.8, 151) },
	},
	{ name = "BeachPath", width = 7, points = { v3(103, 7, -112), v3(126, -1, -118), v3(146, -11, -124), v3(162, -19, -112), v3(172, -26, -98) } },
} :: { Relief3.Road }

-- Walkable tops. `kind`: rope sags, arch rises, stone is a rock arch from SOLIDS, stilt = boards on posts.
export type Bridge = { name: string, kind: string, width: number, points: { Vector3 }, over: string, to: string? } -- to = "part": ends on a landmark
Plan.BRIDGES = {
	{ name = "RavineBridge", kind = "arch", width = 12, over = "Ribbon River", points = { v3(36, 26, -247), v3(45, 25.8, -223), v3(55, 20, -198) } },
	{ name = "CandyBridge", kind = "arch", width = 12, over = "Ribbon River", points = { v3(88, 2, 101), v3(100, 5, 124), v3(111, 3, 146) } },
	{ name = "SouthBridge", kind = "arch", width = 10, over = "Ribbon River", points = { v3(2, 0.4, 127), v3(2, 4, 150), v3(2, 2, 174) } },
	{ name = "WestBridge", kind = "rope", width = 8, over = "Ribbon River", points = { v3(-90, 8, 12), v3(-112, 5.4, 11), v3(-134, 7, 10) } },
	{ name = "NorthRopeBridge", kind = "rope", width = 7, over = "Ribbon River", points = { v3(-2, 17, -184), v3(-4, 23, -208), v3(-7, 31, -232) } },
	{ name = "PearlBridge", kind = "arch", width = 8, over = "Crater Lake", to = "part", points = { v3(105, 0, -4), v3(150, 9, -5), v3(196, 14, -6), v3(230, 14.4, -6) } },
	{ name = "OutflowBridge", kind = "arch", width = 7, over = "outflow", points = { v3(292, 4, -6), v3(292, 8, 18), v3(292, 4, 42) } },
	{ name = "RainbowArch", kind = "stone", width = 9, over = "middle pool", points = { v3(164, 63.5, -196), v3(207, 71, -194), v3(250, 67, -194) } },
	{ name = "FootFall", kind = "stilt", width = 5, over = "Little Falls stream", points = { v3(158, 88, -241), v3(161, 91.5, -256), v3(168, 92, -268) } },
	{ name = "CanopyCrossing", kind = "rope", width = 6, over = "Ribbon River", points = { v3(-40, 45, -183), v3(-40, 39, -208), v3(-42, 32, -231) } },
	{
		name = "Boardwalk", kind = "stilt", width = 7, over = "Crater Lake",
		points = { v3(172, -24.4, -98), v3(150, -24.4, -72), v3(142, -24.4, -34), v3(144, -24.4, 10), v3(160, -24.4, 36), v3(178, -24.4, 42), v3(206, -24.4, 34), v3(222, -24, 8) },
	},
} :: { Bridge }

-- Tunnels, caves, the river and the lake bed: floors, so that somebody can walk them (test characters, residents).
Plan.UNDER_PATHS = {
	{ name = "BehindTheFalls", points = { v3(205, -28.5, -146), v3(205, -24, -178), v3(205, -24, -206), v3(184, -24, -210), v3(140, -10, -222), v3(100, 5, -234) } },
	{ name = "RootCellar", points = { v3(136, -28.5, -40), v3(112, -26, -44), v3(66, -26, -56), v3(16, -26, -66), v3(-18, -26, -67), v3(-84, -19, -62), v3(-110, -9.2, -60) } },
	{ name = "GlowCave", points = { v3(-58, -2.2, -197), v3(-60, 0, -214), v3(-68, 3, -240), v3(-44, 3, -246), v3(-18, 1, -226), v3(-8, 0, -206) } },
	{ name = "SporeCave", points = { v3(-178, 15.4, 36), v3(-198, 16, 8), v3(-220, 16, -18), v3(-240, 17, -9), v3(-252, 22, -3), v3(-275, 30, 10) } },
	{ name = "MoleRun", points = { v3(84, -4, 210), v3(56, -6, 218), v3(28, -7, 214), v3(16, -11, 186), v3(16, -16, 154) } },
	{ name = "BlueGrotto", points = { v3(206, -48, -54), v3(226, -48, -44), v3(244, -49, -20), v3(256, -46, 0), v3(266, -28.5, 38) } },
	{ name = "RiverWalk", points = {
		v3(-82, -3.4, -185), v3(-98, -4, -180), v3(-122, -6, -142), v3(-116, -8, -90), v3(-111, -10, -40), v3(-111, -11, 10),
		v3(-114, -12, 60), v3(-106, -13, 106), v3(-80, -14, 136), v3(-66, -14.4, 141),
	} },
} :: { { name: string, points: { Vector3 } } }

-- Below the ground ---------------------------------------------------------------

Plan.CAVES = {
	-- Waterfall Grotto: mouth behind the lowest fall, back door behind Little Falls, bubble shaft up to the ledge.
	{ kind = "dome", x = 205, z = -204, floor = -24, rx = 24, ry = 24, rz = 22 },
	{ kind = "tunnel", points = { v3(205, -28.5, -158), v3(205, -24, -178), v3(205, -24, -196) }, width = 17, height = 14 },
	{ kind = "tunnel", points = { v3(190, -24, -208), v3(184, -24, -210), v3(140, -10, -222), v3(100, 5, -234), v3(91, 6, -236) }, width = 12, height = 11 },
	{ kind = "shaft", x = 223, z = -200, radius = 5, from = -22, to = 70 },
	-- Root Cellar under the great tree: from the lake cliff to the river gorge.
	{ kind = "dome", x = 16, z = -66, floor = -26, rx = 22, ry = 17, rz = 18, grow = 6 },
	{ kind = "tunnel", points = { v3(136, -28, -40), v3(124, -26, -42), v3(112, -26, -44), v3(66, -26, -56), v3(30, -26, -64) }, width = 12, height = 11 },
	{ kind = "tunnel", points = { v3(2, -26, -66), v3(-18, -26, -67), v3(-84, -19, -62), v3(-108, -9.4, -60) }, width = 12, height = 11 },
	-- Glow Mushroom Cave below the forest: two doors in the ravine, a shaft into the Hollow Stump.
	{ kind = "dome", x = -66, z = -248, floor = 3, rx = 25, ry = 21, rz = 20, grow = 6 },
	{ kind = "tunnel", points = { v3(-58, -2, -200), v3(-60, 0, -214), v3(-65, 3, -232) }, width = 12, height = 11 },
	{ kind = "tunnel", points = { v3(-54, 3, -246), v3(-44, 3, -246), v3(-18, 1, -226), v3(-10, 0, -210) }, width = 11, height = 11 },
	{ kind = "shaft", x = -70, z = -256, radius = 5, from = 5, to = 56 },
	-- Spore Crystal Cave in the mushroom mountain: both doors open on the first turn of the path.
	{ kind = "dome", x = -220, z = -18, floor = 16, rx = 28, ry = 34, rz = 27, grow = 6 },
	{ kind = "tunnel", points = { v3(-178, 15.4, 36), v3(-184, 16, 27), v3(-198, 16, 8), v3(-206, 16, -4) }, width = 13, height = 12 },
	{ kind = "tunnel", points = { v3(-240, 17, -9), v3(-252, 22, -3), v3(-275, 30, 10) }, width = 13, height = 12 },
	-- Resin Cellar below the terraces: from the maze to the river.
	{ kind = "dome", x = 28, z = 216, floor = -7, rx = 18, ry = 17, rz = 14, grow = 6 },
	{ kind = "tunnel", points = { v3(86, -4, 210), v3(56, -6, 218), v3(38, -7, 217) }, width = 12, height = 11 },
	{ kind = "tunnel", points = { v3(24, -7, 206), v3(16, -11, 186), v3(16, -16, 157) }, width = 12, height = 11 },
	-- Blue Grotto below the lake, a second tunnel climbs to the south bay.
	{ kind = "dome", x = 244, z = -20, floor = -49, rx = 17, ry = 15, rz = 14, grow = 6 },
	{ kind = "tunnel", points = { v3(218, -48, -50), v3(228, -48, -42), v3(238, -49, -28) }, width = 12, height = 11 },
	{ kind = "tunnel", points = { v3(250, -49, -12), v3(256, -46, 0), v3(266, -28.5, 38) }, width = 11, height = 10 }, -- up to the south bay
} :: { Kit.Cave }

-- Rock in the air ----------------------------------------------------------------

Plan.SOLIDS = {
	{ kind = "arch", id = "RainbowArch", from = v3(164, 63.5, -196), to = v3(250, 67, -194), rise = 6, radius = 6, slot = "slope" },
	{ kind = "arch", id = "CliffArch", from = v3(262, 27, -100), to = v3(236, -20, -92), rise = 22, radius = 5, slot = "slope" },
	-- overhangs: tongues of rock over a cliff, dry places below
	{ kind = "island", id = "DiversLip", x = 212, z = 88, top = 35, rx = 13, rz = 16, depth = 13, dome = 0, slot = "ground" },
	{ kind = "island", id = "VillageBalcony", x = 127, z = 26, top = 0, rx = 13, rz = 12, depth = 12, dome = 0, slot = "ground" },
	{ kind = "island", id = "ForestLip", x = -96, z = -199, top = 16, rx = 13, rz = 11, depth = 12, dome = 0, slot = "forest" },
	{ kind = "island", id = "CloudBalcony", x = 100, z = 284, top = 32, rx = 16, rz = 10, depth = 14, dome = 0, slot = "field" },
	-- floating islands; parts = true: world/meadow3 has a builder for it, stampSolids leaves it out
	{ kind = "island", id = "BubbleIsle_1", parts = true, x = 126, z = -200, top = 84, rx = 15, rz = 13, depth = 16, dome = 2, slot = "ground" },
	{ kind = "island", id = "BubbleIsle_2", parts = true, x = 104, z = -236, top = 104, rx = 13, rz = 12, depth = 15, dome = 2, slot = "ground" },
	{ kind = "island", id = "BubbleIsle_3", parts = true, x = 205, z = -206, top = 118, rx = 17, rz = 15, depth = 20, dome = 3, slot = "ground" },
	{ kind = "island", id = "SporeIsle_1", parts = true, x = -160, z = -112, top = 70, rx = 13, rz = 12, depth = 15, dome = 2, slot = "forest" },
	{ kind = "island", id = "SporeIsle_2", parts = true, x = -210, z = -124, top = 88, rx = 15, rz = 13, depth = 18, dome = 2, slot = "forest" },
	{ kind = "island", id = "SporeIsle_3", parts = true, x = -262, z = -98, top = 104, rx = 14, rz = 13, depth = 17, dome = 2, slot = "forest" },
	{ kind = "island", id = "PetalIsle_1", x = 44, z = 196, top = 56, rx = 14, rz = 12, depth = 15, dome = 2, slot = "field" },
	{ kind = "island", id = "PetalIsle_2", x = 86, z = 226, top = 70, rx = 13, rz = 12, depth = 15, dome = 2, slot = "field" },
	{ kind = "island", id = "PearlIsle", x = 176, z = 14, top = 44, rx = 14, rz = 12, depth = 16, dome = 2, slot = "ground" },
} :: { Relief3.Solid }

-- Water ------------------------------------------------------------------------

export type WaterFall = { id: string, lip: Vector3, foot: Vector3, width: number }
Plan.WATER = {
	spring = { x = 205, y = 91.5, z = -274, diameter = 18 }, -- bubbles up out of the plateau, Spring Geysers around it
	-- Flat water: centre, top, size. Where the ground is higher it hides the edge.
	pools = {
		{ id = "SpringPool", x = 205, y = 91.5, z = -266, sx = 28, sz = 32 },
		{ id = "UpperPool", x = 205, y = 58, z = -217, sx = 46, sz = 9 },
		{ id = "MiddlePool", x = 205, y = 14, z = -189, sx = 40, sz = 26 },
		{ id = "LowerPool", x = 205, y = -26, z = -133, sx = 48, sz = 66 },
	},
	falls = {
		{ id = "Fall_1", lip = v3(205, 91.5, -227), foot = v3(205, 58, -219), width = 14 },
		{ id = "Fall_2", lip = v3(205, 58, -210), foot = v3(205, 14, -201), width = 20 },
		{ id = "Fall_3", lip = v3(205, 14, -176), foot = v3(205, -26, -167), width = 28 }, -- hides the grotto
		{ id = "LittleFall_1", lip = v3(122, 90, -244.8), foot = v3(113, 56, -242.7), width = 8 },
		{ id = "LittleFall_2", lip = v3(105, 54, -240.7), foot = v3(96, 7.5, -238.2), width = 10 },
		{ id = "RiverFall", lip = v3(146, -18, 63), foot = v3(151, -26, 55.5), width = 15 },
		{ id = "Outflow", lip = v3(305, -28.5, 18), foot = v3(316, -74, 18), width = 16 },
	} :: { WaterFall },
	-- Beds; Relief3.streamLine(RELIEF, bed, 1.5, 6) gives the points for Big.stream.
	streams = {
		{ id = "LittleStream", width = 7, bed = { v3(198, 90, -262), v3(180, 90, -262), v3(150, 89, -252), v3(126, 88, -245.5) } },
		{
			id = "RibbonRiver", width = 14,
			bed = {
				v3(88, 6, -236), v3(50, 3, -222), v3(0, 0, -206), v3(-50, -2, -198), v3(-98, -4, -180), v3(-122, -6, -142),
				v3(-116, -8, -90), v3(-111, -10, -40), v3(-111, -11, 10), v3(-114, -12, 60), v3(-106, -13, 106), v3(-80, -14, 136),
				v3(-40, -15, 148), v3(20, -16, 150), v3(68, -17, 144), v3(102, -18, 122), v3(126, -18.6, 94), v3(140, -19, 72), v3(145, -19.4, 64.5),
			},
		},
		{ id = "OutflowStream", width = 15, bed = { v3(274, -28.5, 18), v3(304, -29.9, 18) } },
	},
	lake = {
		x1 = 118, x2 = 296, z1 = -116, z2 = 92, top = -26,
		deeps = { { x = 214, z = -56, diameter = 44 }, { x = 170, z = 0, diameter = 46 }, { x = 238, z = 40, diameter = 40 } },
	},
	-- Pond of stage 2: it drips over the village cliff, a ribbon of 6 studs beside the EastGate.
	pondRill = { v3(76, -1.4, -26), v3(100, -1.4, -30), v3(120, -26, -32) },
}

-- What stands where -----------------------------------------------------------------

export type Slot = { id: string, name: string, district: string, hero: boolean, x: number, y: number, z: number, radius: number, yaw: number, height: number, on: string? }
-- y = ground, radius = room on the ground, yaw = front, height = how tall it may get (or has to).
Plan.LANDMARK_SLOTS = {
	{ id = "GreatDreamTree", name = "The Elder Tree", district = "village", hero = true, x = 16, y = 7, z = -66, radius = 38, yaw = 174, height = 110 },
	{ id = "RocketPort", name = "Rocket Port", district = "village", hero = false, x = -65, y = 0, z = 22, radius = 46, yaw = -90, height = 38 },
	{ id = "MarketStreet", name = "Market Street", district = "village", hero = false, x = 34, y = 0, z = 94, radius = 32, yaw = 90, height = 21 },
	{ id = "BubbleClockTower", name = "Signal Tower", district = "village", hero = false, x = -30, y = 0, z = -48, radius = 11, yaw = -166, height = 47 },

	{ id = "GrandPinwheel", name = "The Windworks", district = "fields", hero = true, x = -60, y = 50, z = 256, radius = 21, yaw = -10, height = 90 },
	{ id = "TulipMaze", name = "The Reed Maze", district = "fields", hero = false, x = 110, y = -0.6, z = 208, radius = 33, yaw = 90, height = 8 },
	{ id = "SunflowerTowers", name = "Sunstalk Towers", district = "fields", hero = false, x = 182, y = 29, z = 226, radius = 13, yaw = 20, height = 46 },
	{ id = "WaterWheels", name = "Canal Water Wheels", district = "fields", hero = false, x = 44, y = -16.5, z = 148, radius = 7, yaw = 0, height = 24 },

	{ id = "SpireLighthouse", name = "Spire Lighthouse", district = "lake", hero = true, x = 245, y = -25, z = -6, radius = 30, yaw = 90, height = 86 },
	{ id = "LakeArch", name = "The Sunken Arch", district = "lake", hero = false, x = 215, y = -28.5, z = 58, radius = 21, yaw = 0, height = 36 },
	{ id = "StiltVillage", name = "Stilt Boardwalk", district = "lake", hero = false, x = 144, y = -28.5, z = -12, radius = 10, yaw = -90, height = 16 },
	{ id = "BlueWell", name = "Blue Well", district = "lake", hero = false, x = 216, y = -48, z = -57, radius = 17, yaw = 60, height = 17 },

	{ id = "PompomTitan", name = "The Titan Tree", district = "forest", hero = false, x = -106, y = 42.7, z = -262, radius = 13, yaw = 160, height = 104 },
	{ id = "CanopyVillage", name = "Canopy Village", district = "forest", hero = true, x = -40, y = 15, z = -142, radius = 60, yaw = 180, height = 120 },
	{ id = "HollowStump", name = "Hollow Stump", district = "forest", hero = false, x = -64, y = 44, z = -264, radius = 12, yaw = 180, height = 22 },
	{ id = "RopeCrossing", name = "Rope Bridge Crossing", district = "forest", hero = false, x = -4, y = 0, z = -207, radius = 8, yaw = 0, height = 42 },

	{ id = "KingMushroom", name = "The High Cap", district = "hill", hero = true, x = -220, y = 96, z = -18, radius = 24, yaw = 36, height = 81 },
	{ id = "FairyRing", name = "The Spore Ring", district = "hill", hero = false, x = -174, y = 53, z = -76, radius = 16, yaw = 135, height = 12 },
	{ id = "CrystalGate", name = "Spore Crystal Gate", district = "hill", hero = false, x = -182, y = 15.5, z = 35, radius = 6, yaw = 145, height = 18 },
	{ id = "SporeIsles", name = "Spore Isles", district = "hill", hero = false, x = -210, y = 90, z = -124, radius = 13, yaw = 0, height = 20, on = "solid" },

	{ id = "ThreeStepFalls", name = "Three-Step Falls", district = "falls", hero = true, x = 205, y = 12.5, z = -186, radius = 60, yaw = 180, height = 120 },
	{ id = "SpringGeysers", name = "Spring Geysers", district = "falls", hero = false, x = 232, y = 95.6, z = -266, radius = 11, yaw = 180, height = 30 },
	{ id = "RainbowArch", name = "Mist Arch", district = "falls", hero = false, x = 205, y = 12.5, z = -194, radius = 10, yaw = 180, height = 46 },
	{ id = "LittleFalls", name = "Little Falls", district = "falls", hero = false, x = 86, y = 6, z = -236, radius = 8, yaw = -90, height = 84 },
} :: { Slot }

export type Pad = { id: string, x: number, y: number, z: number, radius: number, yaw: number, use: string }
Plan.LANDING_PADS = { -- one field per quarter that needs one; the village field has two stands
	{ id = "LandingPad", x = -52, y = 9, z = 10, radius = 26, yaw = 0, use = "village: own rocket and the visitors" },
	{ id = "Pad_Falls", x = 263, y = 92.4, z = -262, radius = 17, yaw = 180, use = "gauge station above the falls" },
	{ id = "Pad_Lake", x = 178.5, y = -22.8, z = 62, radius = 13, yaw = 0, use = "platform beside the boardwalk" },
} :: { Pad }

Plan.SPOTS = {
	{
		id = "meadow_pinwheel", name = "Windward Field", x = -120, y = 24, z = 212, radius = 15,
		anchorY = 24.4, anchorYaw = -36, sign = { x = -107, y = 24, z = 208, yaw = -90 }, accent = Plan.COLORS.lilac,
	},
	{
		id = "meadow_mushroom", name = "Mushroom Ring", x = -174, y = 53, z = -76, radius = 13,
		anchorY = 53.4, anchorYaw = 100, sign = { x = -187, y = 53, z = -68, yaw = 32 }, accent = Plan.COLORS.raspberry,
	},
	{
		id = "meadow_crown", name = "Crown Nest", x = 16, y = 104, z = -66, radius = 12, hidden = true,
		anchorY = 104.4, anchorYaw = 18, sign = { x = 9, y = 104, z = -75, yaw = 9 }, accent = Plan.COLORS.pink,
	},
	{
		id = "meadow_grotto", name = "Waterfall Grotto", x = 205, y = -24, z = -204, radius = 14, hidden = true,
		anchorY = -23.6, anchorYaw = 180, sign = { x = 216, y = -24, z = -190, yaw = 138 }, accent = Plan.COLORS.violet,
	},
} :: { Kit.SpotSpec }

export type Place = { id: string, x: number, y: number, z: number, yaw: number }
-- All six in one list for checks and maps; the first two are built by pompom_meadow.
Plan.CATCH_SPOTS = {
	{ id = "meadow_flowers", x = -13, y = 0, z = 36, hidden = false, on = "ground" },
	{ id = "meadow_pond", x = 62, y = -2, z = -22, hidden = false, on = "ground" },
	{ id = "meadow_pinwheel", x = -120, y = 24, z = 212, hidden = false, on = "ground" },
	{ id = "meadow_mushroom", x = -174, y = 53, z = -76, hidden = false, on = "ground" },
	{ id = "meadow_crown", x = 16, y = 104, z = -66, hidden = true, on = "tree" },
	{ id = "meadow_grotto", x = 205, y = -24, z = -204, hidden = true, on = "cave" },
}

Plan.BOTS = { -- beside the way, looking at it
	{ id = "PipBot_Bloom", x = -84, y = 6.5, z = 189.5, yaw = 0 },
	{ id = "PipBot_Spore", x = -153, y = 9.2, z = -44, yaw = -90 },
	{ id = "PipBot_Splash", x = 109, y = 14.5, z = -156, yaw = 180 },
	{ id = "PipBot_Spring", x = 226, y = 96, z = -274, yaw = 0 },
} :: { Place }
Plan.SELL_POINTS = { v3(36, 0, 50), v3(-84, 6.5, 189.5), v3(-150, 9.2, -44), v3(109, 14.5, -156.8), v3(226, 96, -274) } -- kiosk first

-- Toys: the types of MeadowPlan plus `on`, what start and end stand on (default ground).
export type On = { from: string?, to: string? }
export type Launch = { id: string, from: Vector3, to: Vector3, arc: number, size: number, on: On? }
Plan.LAUNCHES = {
	{ id = "BM-01", from = v3(-153.5, 9, -57), to = v3(-168, 53, -70), arc = 14, size = 8 },
	{ id = "BM-02", from = v3(-168, 53, -88), to = v3(-161, 72, -108), arc = 9, size = 7, on = { to = "solid" } },
	{ id = "BM-03", from = v3(-164, 71.3, -116), to = v3(-202, 90, -122), arc = 10, size = 6, on = { from = "solid", to = "solid" } },
	{ id = "BM-04", from = v3(-214, 89, -121), to = v3(-256, 106, -100), arc = 10, size = 6, on = { from = "solid", to = "solid" } },
	{ id = "BM-05", from = v3(-20, 18.3, -152), to = v3(-34, 45, -160), arc = 9, size = 7, on = { to = "deck" } },
	{ id = "BM-06", from = v3(146.5, 78, -221), to = v3(133, 86, -204), arc = 9, size = 7, on = { to = "solid" } },
	{ id = "BM-07", from = v3(120, 86, -206), to = v3(107, 106, -228), arc = 9, size = 6, on = { from = "solid", to = "solid" } },
	{ id = "BM-08", from = v3(86, 0.2, 182.5), to = v3(50, 57, 194), arc = 12, size = 8, on = { to = "solid" } },
	{ id = "BM-09", from = v3(38, 57, 200), to = v3(80, 71, 224), arc = 10, size = 6, on = { from = "solid", to = "solid" } },
	{ id = "BM-10", from = v3(186, 15, -180), to = v3(177, 67, -195), arc = 10, size = 7, on = { to = "solid" } },
	{ id = "PC-01", from = v3(96, 0, 56), to = v3(233, 15, -4), arc = 40, size = 7, on = { to = "part" } },
	{ id = "LP-01", from = v3(150, -26, -60), to = v3(157, -26, -70), arc = 5, size = 7, on = { from = "water", to = "water" } },
	{ id = "LP-02", from = v3(157, -26, -70), to = v3(168, -6, -62), arc = 8, size = 7, on = { from = "water", to = "part" } },
	{ id = "LP-03", from = v3(202, -26, 19), to = v3(176, 46, 14), arc = 30, size = 7, on = { from = "water", to = "solid" } },
} :: { Launch }

export type Lift = { id: string, from: Vector3, to: Vector3, deck: boolean, secret: string?, on: On? }
Plan.LIFTS = {
	{ id = "BL-01", from = v3(190, -28.5, -150), to = v3(186, 13.1, -168), deck = true },
	{ id = "BL-02", from = v3(223, -24, -200), to = v3(231, 16, -200), deck = false, on = { from = "cave" } },
	{ id = "BL-03", from = v3(34, 0.8, -92), to = v3(20, 104, -76), deck = true, secret = "meadow_crown", on = { to = "tree" } },
	{ id = "BL-04", from = v3(-70, 3, -256), to = v3(-64, 44, -262), deck = false, on = { from = "cave" } },
	{ id = "BL-06", from = v3(224, 96, -244), to = v3(208, 121, -211), deck = false, on = { to = "solid" } },
} :: { Lift }

export type Slide = { id: string, points: { Vector3 }, width: number, lanes: number, color: Color3 }
Plan.SLIDES = {
	{ -- Summit Slide: from the slide deck of the High Cap (deck to the east, 39 over the summit) over loop and river into the soft rim of the village
		id = "SL-01", width = 6, lanes = 2, color = Plan.COLORS.pink,
		points = { v3(-168, 135, -18), v3(-140, 116, -20), v3(-116, 98, -36), v3(-112, 80, -62), v3(-128, 62, -84), v3(-118, 44, -106), v3(-94, 28, -104), v3(-76, 11, -88) },
	},
	{ -- Wet Slide: down the inner wall of the canyon beside the falls
		id = "SL-02", width = 7, lanes = 1, color = Plan.COLORS.water,
		points = { v3(168, 63.5, -186), v3(170, 43, -169), v3(180, 22, -152), v3(186, 6, -136), v3(190, -10, -120), v3(192, -24, -104) },
	},
	{ -- Tulip Slide: from the towers into the maze
		id = "SL-03", width = 6, lanes = 1, color = Plan.COLORS.lilac,
		points = { v3(178, 41, 218), v3(164, 33, 213), v3(149, 23, 210), v3(136, 9, 208), v3(126, -2, 208) },
	},
	{ -- Terrace Slide: from the windmill down to the south bridge
		id = "SL-04", width = 6, lanes = 2, color = Plan.COLORS.white,
		points = { v3(-74, 54, 238), v3(-79, 46, 224), v3(-72, 37, 210), v3(-71, 20, 192), v3(-62, 12.8, 190), v3(-44, 7, 189.5) },
	},
} :: { Slide }

export type ZipLine = { id: string, start: Vector3, points: { Vector3 }, on: string }
Plan.ZIPS = {
	{ id = "ZB-01", start = v3(26, 104, -62), on = "tree", points = { v3(28, 112, -61), v3(90, 84, -48), v3(160, 52, -30), v3(230, 26, -10) } },
	{ id = "ZB-02", start = v3(-222, 96, -42), on = "ground", points = { v3(-220, 104, -46), v3(-184, 88, -102), v3(-170, 64, -160), v3(-152, 39, -196) } },
	{ id = "ZB-03", start = v3(182, 94, -270), on = "ground", points = { v3(178, 103, -267), v3(118, 100, -266), v3(74, 74, -266), v3(30, 49, -266) } },
} :: { ZipLine }
Plan.ZIP_START, Plan.ZIP = Plan.ZIPS[1].start, Plan.ZIPS[1].points -- the names MeadowOutskirts uses

Plan.DECKS = { -- of Canopy Village (forest/Canopy, yaw 180), y = its slot + 30, 55, 80: trees A, B and C
	{ at = v3(-40, 45, -168), diameter = 32 }, { at = v3(-40, 70, -168), diameter = 29 }, { at = v3(-40, 95, -168), diameter = 28 },
	{ at = v3(-76, 45, -116), diameter = 30 }, { at = v3(-76, 95, -116), diameter = 28 },
	{ at = v3(-4, 45, -120), diameter = 30 }, { at = v3(-4, 70, -120), diameter = 29 },
}
-- Rocks of lake/SeaStacks; y of the builder = the water.
Plan.SEA_STACKS = {
	{ x = 168, z = -62, size = 20 }, { x = 188, z = -84, size = 35 }, { x = 154, z = -40, size = 20 }, { x = 256, z = 56, size = 50 },
}
Plan.NEST = { at = v3(16, 104, -66), diameter = 26 }

-- Hidden places: something waits there (shards, a capsule, a hidden catch spot). `on` as above, y = floor.
export type Hideout = { id: string, district: string, x: number, y: number, z: number, on: string, reach: string }
Plan.HIDEOUTS = {
	{ id = "PuffNook", district = "village", x = -64, y = 4.9, z = -44, on = "ground", reach = "stage 2" },
	{ id = "RootCellar", district = "village", x = 16, y = -26, z = -66, on = "cave", reach = "tunnels from the lake cliff and the river gorge" },
	{ id = "CrownNest", district = "village", x = 16, y = 104, z = -66, on = "tree", reach = "branches of the tree, later BL-03" },
	{ id = "BalconyNook", district = "village", x = 136, y = -28, z = 26, on = "ground", reach = "below the overhang, from the lake" },
	{ id = "HoneyCellar", district = "fields", x = 28, y = -7, z = 216, on = "cave", reach = "from the maze or the river" },
	{ id = "PetalIsleTop", district = "fields", x = 86, y = 72, z = 226, on = "solid", reach = "BM-08, BM-09" },
	{ id = "CloudBalcony", district = "fields", x = 100, y = 32, z = 284, on = "solid", reach = "behind the east crest" },
	{ id = "BlueGrotto", district = "lake", x = 244, y = -49, z = -20, on = "cave", reach = "through the Blue Well or from the south bay" },
	{ id = "PearlIsleTop", district = "lake", x = 176, y = 46, z = 14, on = "solid", reach = "LP-03" },
	{ id = "DiversNook", district = "lake", x = 212, y = -28.5, z = 74, on = "ground", reach = "at the foot of the overhang in the south cliff" },
	{ id = "GlowCave", district = "forest", x = -66, y = 3, z = -244, on = "cave", reach = "two doors in the ravine, BL-04 from the stump" },
	{ id = "LipShelter", district = "forest", x = -96, y = -4, z = -181, on = "ground", reach = "in the ravine below the overhang" },
	{ id = "HighDeck", district = "forest", x = -40, y = 95, z = -168, on = "deck", reach = "canopy way" },
	{ id = "SporeCave", district = "hill", x = -220, y = 16, z = -18, on = "cave", reach = "two doors on the first turn" },
	{ id = "SporeIsleTop", district = "hill", x = -262, y = 106, z = -98, on = "solid", reach = "BM-02, BM-03, BM-04" },
	{ id = "CloudShelf", district = "hill", x = -286, y = 8, z = -70, on = "ground", reach = "behind the mountain, over the cloud edge" },
	{ id = "BubbleGrotto", district = "falls", x = 205, y = -24, z = -204, on = "cave", reach = "behind Fall_3" },
	{ id = "BackDoor", district = "falls", x = 112, y = 0.5, z = -230, on = "cave", reach = "behind Little Falls" },
	{ id = "HighIsle", district = "falls", x = 205, y = 121, z = -206, on = "solid", reach = "BL-06" },
} :: { Hideout }

export type Viewpoint = { id: string, x: number, y: number, z: number, yaw: number, sees: { string }, on: string? }
Plan.VIEWPOINTS = {
	{ id = "Spawn", x = 0, y = 0, z = 78, yaw = -6, sees = { "GreatDreamTree", "KingMushroom" } },
	{ id = "VillageRim", x = 103, y = 0, z = 0, yaw = -90, sees = { "SpireLighthouse", "GreatDreamTree", "ThreeStepFalls" } },
	{ id = "Summit", x = -198, y = 96, z = -18, yaw = -90, sees = { "GreatDreamTree", "GrandPinwheel", "PompomTitan", "SpireLighthouse" } },
	{ id = "Windmill", x = -46, y = 48, z = 252, yaw = 0, sees = { "GreatDreamTree", "KingMushroom", "SpireLighthouse" } },
	{ id = "Spring", x = 254, y = 89, z = -240, yaw = 180, sees = { "SpireLighthouse" } },
	{ id = "FallsWest", x = 158, y = 88, z = -241, yaw = 60, sees = { "GreatDreamTree", "KingMushroom", "CanopyVillage" } },
	{ id = "RainbowArchTop", x = 207, y = 71, z = -194, yaw = 180, sees = { "SpireLighthouse" }, on = "solid" },
	{ id = "DiversLip", x = 212, y = 35, z = 92, yaw = 0, sees = { "SpireLighthouse", "ThreeStepFalls", "GreatDreamTree" }, on = "solid" },
	{ id = "RimEast", x = 287, y = 20, z = -70, yaw = 90, sees = { "SpireLighthouse", "GreatDreamTree", "KingMushroom" } },
	{ id = "ForestHigh", x = -20, y = 42, z = -266, yaw = 180, sees = { "GreatDreamTree", "KingMushroom", "PompomTitan" } },
	{ id = "LoopSouth", x = 2, y = 2, z = 175, yaw = 0, sees = { "GreatDreamTree", "GrandPinwheel", "KingMushroom" } },
} :: { Viewpoint }

-- Three levels on top of each other, heights of the three floors at (x, z).
export type Stack = { id: string, x: number, z: number, low: number, middle: number, high: number, what: string }
Plan.STACKS = {
	{ id = "Falls", x = 205, z = -194, low = -24, middle = 12.5, high = 71, what = "Waterfall Grotto, middle pool, Mist Arch" },
	{ id = "Tree", x = 16, z = -66, low = -26, middle = 7, high = 104, what = "Root Cellar, village, Crown Nest" },
	{ id = "Mountain", x = -220, z = -18, low = 16, middle = 96, high = 146, what = "Spore Crystal Cave, summit, brim of the High Cap" },
	{ id = "Stump", x = -66, z = -250, low = 3, middle = 41, high = 64, what = "Glow Cave, forest hill, roof of the Hollow Stump" },
	{ id = "Lighthouse", x = 243, z = -18, low = -49, middle = -25, high = 14, what = "Blue Grotto, beach, terrace of the lighthouse rock" },
	{ id = "Ravine", x = -22, z = -203, low = -1, middle = 23, high = 40, what = "river, rope bridge, canopy walkway" },
	{ id = "Terraces", x = 38, z = 206, low = -7, middle = 20, high = 56, what = "Resin Cellar, flower terrace, Petal Isle" },
	{ id = "Lake", x = 176, z = 14, low = -28.5, middle = 12, high = 46, what = "lake bed, Pearl Bridge beside it, Pearl Isle" },
} :: { Stack }

-- The bubble tram drives the round: LoopWest, RavineBridge, LoopEast, CandyBridge. Copy into Config/Traffic.
Plan.TRAM = {
	order = { "LoopWest", "RavineBridge", "LoopEast", "CandyBridge" },
	points = {
		v3(111.5, 3, 147), v3(114, 3, 157), v3(106, 2, 167), v3(88, 1, 171), v3(48, 3, 175), v3(2, 2, 179.5), v3(-26, 3, 178), v3(-50, 4, 176.5), v3(-70, 4, 177), v3(-98, 5, 172), v3(-134, 6, 144),
		v3(-143, 9, 102), v3(-150, 9, 58), v3(-147, 7.6, 24), v3(-146, 7.6, 10), v3(-145.5, 8, -4), v3(-141, 9, -40), v3(-145, 15, -92), v3(-154, 21, -142), v3(-143, 26.5, -188),
		v3(-120, 32, -222), v3(-66, 32, -233), v3(-42, 32, -242), v3(-12, 31, -243), v3(12, 30, -252), v3(27, 28, -257), v3(34.5, 27, -251), v3(38.5, 26, -240), v3(43, 25.5, -229), v3(47.5, 24, -217), v3(52, 21.5, -204), v3(58, 19, -194), v3(74, 17, -176),
		v3(94, 13, -146), v3(103.8, 6, -117.8), v3(101.9, 5, -107.3),
		v3(91.9, 5, -96.3), v3(91.8, 10, -85.3), v3(100.4, 18, -65.2), v3(103.8, 14, -56.5), v3(101.8, 9, -42.1), v3(98.3, 6, -23.5),
		v3(103.3, 3, -3.8), v3(108.3, 0, 12.2), v3(111.8, 1, 29), v3(109.3, 4, 45.9), v3(107.3, 4.5, 57.8), v3(99.9, 4.5, 73.7), v3(95, 4, 84), v3(88, 2, 101),
		v3(100, 5, 124),
	},
	stops = {
		{ name = "Terrace Stop", district = "fields", at = v3(-24, 2.5, 176.5) },
		{ name = "Village Stop", district = "village", at = v3(-138.7, 7.2, 20) },
		{ name = "Mushroom Stop", district = "hill", at = v3(-142.3, 11.8, -64) },
		{ name = "Forest Stop", district = "forest", at = v3(-93, 32, -227) },
		{ name = "Falls Stop", district = "falls", at = v3(84, 15, -161) },
		{ name = "Lake Stop", district = "lake", at = v3(103, 0, 20) },
	},
}

-- Small goals of blueprint 5.7 at their new places: id, place, rough size of the placeholder.
export type Small = { id: string, x: number, z: number, size: Vector3, color: Color3 }
Plan.SMALL = {
	{ id = "TickleFlowers", x = 150, z = 170, size = v3(8, 12, 8), color = Plan.COLORS.pink },
	{ id = "BellFlowers", x = -74, z = 188, size = v3(7, 8, 7), color = Plan.COLORS.lilac },
	{ id = "DrumCaps", x = -152, z = 40, size = v3(9, 4, 9), color = Plan.COLORS.raspberry },
	{ id = "PondPads", x = 74, z = -12, size = v3(4, 1, 4), color = Plan.COLORS.water },
	{ id = "BigPinwheels", x = 64, z = 250, size = v3(5, 16, 5), color = Plan.COLORS.white },
	{ id = "RainbowTree", x = 40, z = -170, size = v3(9, 16, 9), color = Plan.COLORS.pink },
	{ id = "BubbleBath", x = -240, z = 124, size = v3(11, 5, 11), color = Plan.COLORS.pearl },
	{ id = "EchoShell", x = 244, z = 128, size = v3(7, 8, 7), color = Plan.COLORS.cream },
	{ id = "FluffTrees", x = -176, z = -232, size = v3(9, 18, 9), color = Plan.COLORS.berry },
	{ id = "GiggleBushes", x = 78, z = -130, size = v3(7, 5, 7), color = Plan.COLORS.forest },
	{ id = "WindHarp", x = -240, z = 262, size = v3(6, 13, 6), color = Plan.COLORS.lilac },
	{ id = "HumLog", x = 60, z = -278, size = v3(10, 6, 10), color = Plan.COLORS.bark },
	{ id = "MossBeds", x = -254, z = -246, size = v3(10, 3, 10), color = Plan.COLORS.forest },
	{ id = "KitePole", x = 134, z = 274, size = v3(2, 20, 2), color = Plan.COLORS.cream },
	{ id = "PetalGate", x = -152, z = 256, size = v3(10, 14, 10), color = Plan.COLORS.pink },
	{ id = "SnailRace", x = -178, z = 132, size = v3(8, 4, 8), color = Plan.COLORS.lilac },
	{ id = "ReedMaze", x = 176, z = 62, size = v3(14, 7, 14), color = Plan.COLORS.forest },
	{ id = "RaftDuck", x = 160, z = 20, size = v3(4, 4, 4), color = Plan.COLORS.cream },
	{ id = "SwingTwo", x = -160, z = -262, size = v3(8, 20, 8), color = Plan.COLORS.bark },
	{ id = "BenchClouds", x = -20, z = 276, size = v3(6, 3, 6), color = Plan.COLORS.cream },
	{ id = "BenchHill", x = 244, z = 241, size = v3(6, 3, 6), color = Plan.COLORS.cream },
	{ id = "Hammock", x = -244, z = -152, size = v3(7, 4, 7), color = Plan.COLORS.pink },
	{ id = "TelescopeWest", x = -284, z = -92, size = v3(3, 6, 3), color = Plan.COLORS.violet },
	{ id = "TelescopeNorth", x = 266, z = -256, size = v3(3, 6, 3), color = Plan.COLORS.violet },
	{ id = "Picnic", x = 60, z = 270, size = v3(10, 1.5, 10), color = Plan.COLORS.pink },
} :: { Small }

Plan.MAZE = { x = 110, z = 208, height = 7, thickness = 2.4, gap = 26, rings = { -- the clay model; fields/Maze is larger (rings 15, 23, 32) and fits the hollow
	{ radius = 10, openings = { 180 } },
	{ radius = 18, openings = { 270 } },
	{ radius = 26, openings = { 90, 270, 315 } }, -- Tulip Slide from the east, Mole Run in the west, MazeWay from the northwest
} }

-- No trees higher than 8 studs along these lines.
Plan.SIGHT = {
	target = v2(16, -66),
	reach = 140,
	halfWidth = 8,
	from = { v2(-20, -266), v2(-190, -200), v2(-60, 244), v2(206, 250) },
}

-- Far away. The lake ends at its own rim now, so there is no far sea and no far coast any more.
Plan.FAR_HILLS = {
	{ x = -640, y = -150, z = -640, diameter = 500 },
	{ x = -180, y = -140, z = -830, diameter = 480 },
	{ x = -830, y = -145, z = 80, diameter = 500 },
	{ x = -520, y = -140, z = 640, diameter = 460 },
	{ x = 300, y = -140, z = 720, diameter = 460 },
	{ x = 800, y = -150, z = -120, diameter = 460 },
	{ x = 780, y = -160, z = 360, diameter = 420 },
} :: { Kit.Silhouette }
Plan.CLOUDS = {
	{ x = 380, y = -62, z = -330 }, { x = 470, y = -62, z = -270 }, { x = 210, y = -68, z = -400 }, { x = 60, y = -62, z = -470 },
	{ x = -300, y = -62, z = -440 }, { x = -430, y = -62, z = -260 }, { x = -390, y = -68, z = -80 }, { x = -400, y = -64, z = 30 },
	{ x = -460, y = -62, z = 210 }, { x = -330, y = -62, z = 420 }, { x = -110, y = -68, z = 400 }, { x = -20, y = -64, z = 450 },
	{ x = 130, y = -62, z = 460 }, { x = 420, y = -62, z = 370 }, { x = 390, y = -66, z = 20 }, { x = 440, y = -62, z = 120 },
} :: { Kit.Cloud }

-- Put together -------------------------------------------------------------------------

Plan.PATHS = Relief3.paths(Plan.VILLAGE_PATHS, Plan.ROADS) :: { Kit.Path }

Plan.RELIEF = {
	base = 0,
	discY = Plan.DISC_Y,
	seed = 11,
	shapes = Relief3.withRoads(Plan.SHAPES, Plan.ROADS, 5),
	border = Plan.BORDER,
} :: Relief3.Spec

-- For Kit.terrain, see the top of Relief3. `height` is the new optional field of Kit.TerrainSpec.
Plan.TERRAIN = {
	base = 0,
	discY = Plan.DISC_Y,
	seed = 11,
	half = 360,
	top = 108,
	steep = 1.1,
	shapes = {},
	border = Plan.BORDER,
	caves = Plan.CAVES,
	slots = Old.TERRAIN.slots,
	zones = {
		{ slot = "forest", x = -60, z = -215, rx = 240, rz = 84, edge = 8 },
		{ slot = "forest", x = -220, z = -18, rx = 88, rz = 88, edge = 8 },
		{ slot = "field", x = 0, z = 232, rx = 330, rz = 80, edge = 8 },
		{ slot = "lakebed", below = -21 },
	},
	height = function(x: number, z: number): (number, number)
		return Relief3.heightAt(Plan.RELIEF, x, z)
	end,
}

return table.freeze(Plan)
