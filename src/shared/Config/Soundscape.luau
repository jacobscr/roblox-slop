--!strict
-- What a place sounds like: numbers only. Logic/Soundscape turns them into volumes, SoundscapeController plays them.
-- Positions are studs from the origin of the site, like in world/<Site>Plan. Volume 1 = Sounds.REFERENCE; a quiet bed is
-- 0.1 to 0.3, something you stand next to 0.5 to 1. Sounds follow the map: when a fall, a brook or a cave moves, move it here.

local Freeze = require(script.Parent.Parent.Freeze)
local SpaceZones = require(script.Parent.SpaceZones)

local v3 = Vector3.new

-- All beds, points and calls: `when` = only by "day" or by "night", `weather` = only while it lasts.
-- above, below: only over or under this height, blending over 30 studs.
export type Bed = { sound: string, volume: number, when: string?, weather: string?, above: number?, below: number? }
-- A call comes from a random place around the listener every `every` seconds, `far` studs away and up to `up` higher.
export type Call = { sound: string, volume: number, every: NumberRange, far: NumberRange, up: number, when: string?, weather: string?, speed: NumberRange? }
-- One point = a ball, several = a pipe along them (road, river, tunnel).
export type Spot = { points: { Vector3 }, radius: number }
-- keep = how much of the site remains audible inside, indoor = how much it echoes, feather = studs until nothing is left.
export type Zone = { id: string, spots: { Spot }, feather: number, keep: number, indoor: number, beds: { Bed }, calls: { Call } }
-- Has a place in the world. Several points: the nearest one on the line, so a river runs along with you.
export type Point = { id: string, sound: string, volume: number, near: number, far: number, points: { Vector3 }, speed: number?, when: string?, inside: boolean? }
export type Scene = {
	origin: Vector3,
	reach: number, -- horizontal studs from the origin
	top: number, -- over this height the ground fades away
	isReady: boolean?, -- false: the map is not built as planned yet, only beds and calls of the site are played
	beds: { Bed },
	calls: { Call },
	zones: { Zone },
	points: { Point },
}

local function ball(x: number, y: number, z: number, radius: number): Spot
	return { points = { v3(x, y, z) }, radius = radius }
end

local function pipe(radius: number, ...: Vector3): Spot
	return { points = { ... }, radius = radius }
end

local function every(low: number, high: number): NumberRange
	return NumberRange.new(low, high)
end

-- The same echo for every cave; what it sounds like in there is its own.
local function cave(id: string, spots: { Spot }, beds: { Bed }, calls: { Call }): Zone
	return { id = id, spots = spots, feather = 14, keep = 0.06, indoor = 1, beds = beds, calls = calls }
end

local function drips(low: number, high: number): Call
	return { sound = "call.drip", volume = 0.5, every = every(low, high), far = every(6, 22), up = 6, speed = every(0.75, 1.25) }
end

-- Bubble Meadow ------------------------------------------------------------------
-- Coordinates: world/Meadow3Plan (WATER, CAVES, LANDMARK_SLOTS).

local meadow: Scene = {
	origin = v3(0, 0, 0),
	reach = 900,
	top = 240,
	beds = {
		{ sound = "life.birds", volume = 0.36, when = "day", below = 70 },
		{ sound = "air.leaves", volume = 0.3 },
		{ sound = "life.crickets", volume = 0.2, when = "night", below = 70 },
		{ sound = "air.strong", volume = 0.2, above = 62 }, -- summit, crest, plateau
		{ sound = "air.rain", volume = 0.18, weather = "bubble_rain" },
		{ sound = "water.bubbles", volume = 0.3, weather = "bubble_rain" },
	},
	calls = {
		{ sound = "call.bird", volume = 0.16, every = every(25, 70), far = every(50, 110), up = 40, when = "day", speed = every(0.5, 0.7) },
		{ sound = "call.wings", volume = 0.25, every = every(40, 100), far = every(15, 40), up = 15, when = "day", speed = every(0.7, 0.9) },
		{ sound = "call.owl", volume = 0.14, every = every(35, 90), far = every(60, 120), up = 30, when = "night", speed = every(0.55, 0.75) },
	},
	zones = {
		{
			id = "forest", feather = 45, keep = 0.55, indoor = 0,
			spots = { pipe(55, v3(-210, 30, -200), v3(-106, 30, -225), v3(-40, 25, -160), v3(30, 15, -160)) },
			beds = {
				{ sound = "air.leaves", volume = 0.42 },
				{ sound = "life.birdsHigh", volume = 0.22, when = "day" },
				{ sound = "life.jungle", volume = 0.2, when = "night" },
			},
			calls = { { sound = "call.wood", volume = 0.13, every = every(25, 60), far = every(25, 60), up = 30, speed = every(0.8, 1.1) } },
		},
		{
			id = "fungi", feather = 35, keep = 0.5, indoor = 0, -- Spore Mountain: the air is thicker up there
			spots = { ball(-220, 55, -18, 72), ball(-174, 53, -76, 18) },
			beds = {
				{ sound = "air.hollow", volume = 0.18 },
				{ sound = "crystal.ring", volume = 0.07, when = "night" },
			},
			calls = {},
		},
		{
			id = "fields", feather = 40, keep = 0.8, indoor = 0,
			spots = { pipe(36, v3(-215, 38, 240), v3(-60, 48, 250), v3(100, 32, 262), v3(206, 36, 240)) },
			beds = { { sound = "air.desert", volume = 0.3 } }, -- wind over the open crest
			calls = {},
		},
		{
			id = "village", feather = 35, keep = 0.75, indoor = 0,
			spots = { ball(-8, 5, 42, 75) },
			beds = {},
			calls = {
				{ sound = "call.servo", volume = 0.09, every = every(9, 26), far = every(18, 45), up = 2, speed = every(0.75, 1) },
				{ sound = "call.vent", volume = 0.07, every = every(30, 75), far = every(25, 50), up = 3 },
			},
		},
		{
			id = "lake", feather = 30, keep = 0.75, indoor = 0,
			spots = { ball(206, -22, -12, 70) },
			beds = {
				{ sound = "water.lap", volume = 0.26, below = -8 },
				{ sound = "life.frogs", volume = 0.16, when = "night", below = 0 },
			},
			calls = {},
		},
		cave("grotto", {
			ball(205, -14, -204, 22), pipe(8, v3(205, -22, -172), v3(205, -18, -196)),
			pipe(7, v3(190, -19, -208), v3(140, -5, -222), v3(104, 9, -233)),
		}, { { sound = "cave.air", volume = 0.1 }, { sound = "water.drips", volume = 0.14 } }, { drips(4, 11) }),
		cave("root_cellar", {
			ball(16, -18, -66, 20), pipe(7, v3(128, -22, -41), v3(66, -21, -56), v3(30, -21, -64)),
			pipe(7, v3(2, -21, -66), v3(-84, -14, -62), v3(-104, -6, -60)),
		}, { { sound = "cave.deep", volume = 0.24 }, { sound = "wood.move", volume = 0.09 } }, {
			drips(9, 24),
			{ sound = "call.wood", volume = 0.14, every = every(14, 35), far = every(8, 20), up = 8, speed = every(0.6, 0.85) },
		}),
		cave("glow_cave", {
			ball(-66, 13, -248, 22), pipe(7, v3(-59, 4, -206), v3(-65, 8, -232)), pipe(7, v3(-50, 8, -246), v3(-18, 6, -226), v3(-12, 5, -214)),
		}, { { sound = "cave.air", volume = 0.1 }, { sound = "crystal.tone", volume = 0.09 }, { sound = "water.drips", volume = 0.08 } }, { drips(7, 18) }),
		cave("spore_cave", {
			ball(-220, 31, -18, 26), pipe(7, v3(-182, 21, 31), v3(-198, 21, 8)), pipe(7, v3(-240, 22, -9), v3(-252, 27, -3), v3(-270, 34, 8)),
		}, { { sound = "cave.air", volume = 0.08 }, { sound = "crystal.ring", volume = 0.14 }, { sound = "crystal.glass", volume = 0.05 } }, {
			{ sound = "call.glass", volume = 0.1, every = every(6, 20), far = every(8, 20), up = 12, speed = every(0.6, 1.1) },
		}),
		cave("resin_cellar", {
			ball(28, 1, 216, 16), pipe(7, v3(80, 1, 211), v3(56, 0, 218), v3(38, -1, 217)), pipe(7, v3(24, -1, 206), v3(16, -5, 186), v3(16, -9, 162)),
		}, { { sound = "cave.deep", volume = 0.2 }, { sound = "cave.air", volume = 0.09 } }, { drips(14, 30) }),
		cave("blue_grotto", {
			ball(244, -42, -20, 16), pipe(7, v3(222, -43, -47), v3(238, -43, -28)), pipe(6, v3(250, -43, -12), v3(256, -40, 0), v3(264, -27, 32)),
		}, { { sound = "cave.air", volume = 0.1 }, { sound = "water.lap", volume = 0.16 }, { sound = "cave.tones", volume = 0.05 } }, { drips(5, 14) }),
	},
	points = {
		{ id = "fall_1", sound = "water.fall", volume = 0.5, near = 14, far = 120, points = { v3(205, 62, -220) } },
		{ id = "fall_2", sound = "water.fall", volume = 0.6, near = 16, far = 130, points = { v3(205, 18, -202) }, speed = 0.95 },
		{ id = "fall_3", sound = "water.roar", volume = 0.85, near = 18, far = 170, points = { v3(205, -20, -166) }, inside = true },
		{ id = "little_fall", sound = "water.fall", volume = 0.38, near = 10, far = 95, points = { v3(113, 58, -243), v3(96, 10, -238) }, speed = 1.1 },
		{ id = "river_fall", sound = "water.fall", volume = 0.35, near = 9, far = 80, points = { v3(150, -23, 57) }, speed = 1.05 },
		{ id = "outflow", sound = "water.roar", volume = 0.5, near = 14, far = 110, points = { v3(308, -45, 18) } },
		{ id = "spring", sound = "water.bubbles", volume = 0.5, near = 12, far = 55, points = { v3(205, 92, -270) } },
		{ id = "high_stream", sound = "water.brook", volume = 0.28, near = 6, far = 45, points = { v3(198, 91, -262), v3(150, 90, -252), v3(126, 89, -246) } },
		{
			id = "river", sound = "water.stream", volume = 0.42, near = 10, far = 62,
			points = {
				v3(88, 7, -236), v3(50, 4, -222), v3(0, 1, -206), v3(-50, -1, -198), v3(-98, -3, -180), v3(-122, -5, -142), v3(-116, -7, -90),
				v3(-111, -9, -40), v3(-111, -10, 10), v3(-114, -11, 60), v3(-106, -12, 106), v3(-80, -13, 136), v3(-40, -14, 148), v3(20, -15, 150),
				v3(68, -16, 144), v3(102, -17, 122), v3(126, -18, 94), v3(145, -18, 65),
			},
		},
		{ id = "pond_rill", sound = "water.thin", volume = 0.25, near = 6, far = 40, points = { v3(118, -22, -32) } },
		{ id = "windworks", sound = "wood.move", volume = 0.45, near = 16, far = 75, points = { v3(-60, 72, 256) }, speed = 0.9 },
		{ id = "water_wheels", sound = "wood.move", volume = 0.3, near = 9, far = 42, points = { v3(44, -8, 148) }, speed = 1.1 },
		{ id = "rocket_port", sound = "tech.hum", volume = 0.2, near = 14, far = 55, points = { v3(-65, 6, 22) } },
		{ id = "signal_tower", sound = "tech.hum", volume = 0.14, near = 8, far = 32, points = { v3(-30, 8, -48) }, speed = 1.25 },
		{ id = "spore_gate", sound = "crystal.ring", volume = 0.18, near = 7, far = 35, points = { v3(-182, 22, 35) } },
	},
}

-- Pink Dunes ---------------------------------------------------------------------
-- docs/welt/pompom_dunes_fassung4.md, coordinates from world/Dunes3Plan. The wind comes from the west and is everywhere; quiet is what
-- lies behind rock. isReady = true when the new relief stands (the numbers may still move by some studs).

local stoneOrgan = v3(-150, 80, -158)

local dunes: Scene = {
	origin = v3(3000, 0, 0),
	reach = 900,
	top = 260,
	isReady = false,
	beds = {
		{ sound = "air.desert", volume = 0.42 },
		{ sound = "air.strong", volume = 0.2, above = 70 }, -- on the crest
		{ sound = "air.strong", volume = 0.6, weather = "sandstorm" },
		{ sound = "sand.slide", volume = 0.3, weather = "sandstorm" },
		{ sound = "life.crickets", volume = 0.045, when = "night", below = 50 },
		{ sound = "air.rain", volume = 0.1, weather = "bubble_rain" },
		{ sound = "water.bubbles", volume = 0.16, weather = "bubble_rain" },
	},
	calls = {
		{ sound = "call.bird", volume = 0.1, every = every(50, 120), far = every(90, 160), up = 70, when = "day", speed = every(0.4, 0.5) },
		{ sound = "call.stones", volume = 0.12, every = every(45, 110), far = every(30, 70), up = 15 },
	},
	zones = {
		{
			id = "village", feather = 35, keep = 0.45, indoor = 0, spots = { ball(-46, 4, 62, 50) }, -- in the lee of the basalt
			beds = {},
			calls = {
				{ sound = "call.servo", volume = 0.08, every = every(12, 30), far = every(18, 45), up = 2, speed = every(0.75, 1) },
				{ sound = "call.chimes", volume = 0.1, every = every(30, 80), far = every(15, 35), up = 6 },
			},
		},
		{
			id = "oasis", feather = 26, keep = 0.4, indoor = 0, spots = { ball(-6, -2, 8, 24) },
			beds = {
				{ sound = "life.birds", volume = 0.17, when = "day" },
				{ sound = "life.frogs", volume = 0.2, when = "night" },
				{ sound = "water.lap", volume = 0.18 },
				{ sound = "air.leaves", volume = 0.16 },
			},
			calls = {},
		},
		{
			id = "great_dune", feather = 50, keep = 1, indoor = 0, spots = { ball(-88, 65, -200, 60) },
			beds = { { sound = "sand.hum", volume = 0.07, above = 40 } }, -- barely there; surfing it makes it sing (motions)
			calls = {},
		},
		{
			id = "canyon", feather = 22, keep = 0.2, indoor = 0.35, -- cool and narrow, the heat stays above
			spots = { pipe(20, v3(160, -10, -45), v3(170, -15, -25), v3(215, -18, 10), v3(205, -20, 60), v3(160, -22, 95), v3(148, -24, 140)) },
			beds = { { sound = "cave.air", volume = 0.07 }, { sound = "water.drips", volume = 0.07 } },
			calls = { drips(10, 25), { sound = "call.stones", volume = 0.16, every = every(25, 60), far = every(15, 40), up = 25 } },
		},
		{
			id = "sentinels", feather = 40, keep = 0.35, indoor = 0, spots = { ball(-220, 30, 95, 70), ball(-225, 50, 185, 35) }, -- fog swallows the wind
			beds = {
				{ sound = "air.hollow", volume = 0.14 },
				{ sound = "life.jungle", volume = 0.15, when = "night" },
			},
			calls = { { sound = "call.wood", volume = 0.14, every = every(18, 45), far = every(20, 50), up = 30, speed = every(0.55, 0.8) } },
		},
		{
			id = "salt_lake", feather = 35, keep = 0.3, indoor = 0, spots = { ball(114, -28, 222, 72) }, -- the quietest place of the map
			beds = { { sound = "water.lap", volume = 0.07 }, { sound = "air.hollow", volume = 0.05 }, { sound = "crystal.tone", volume = 0.035 } },
			calls = { { sound = "call.glass", volume = 0.05, every = every(15, 45), far = every(20, 60), up = 1, speed = every(0.5, 0.8) } }, -- salt cracks
		},
		{
			id = "fallen_hull", feather = 24, keep = 0.7, indoor = 0, spots = { ball(235, 20, 218, 30) },
			beds = {},
			calls = { { sound = "call.metal", volume = 0.16, every = every(12, 32), far = every(8, 25), up = 20, speed = every(0.7, 1) } },
		},
		{
			id = "ember_cleft", feather = 20, keep = 0.35, indoor = 0.2, spots = { pipe(16, v3(262, 18, 38), v3(262, 18, 84)) },
			beds = { { sound = "fire.lava", volume = 0.22 } },
			calls = { { sound = "call.stones", volume = 0.2, every = every(9, 24), far = every(8, 20), up = 6, speed = every(0.6, 0.9) } },
		},
		cave("echo_cave", { pipe(8, v3(124, 18, 31), v3(160, 2, 44), v3(198, -17, 47)), ball(160, 3, 44, 18) },
			{ { sound = "cave.air", volume = 0.1 }, { sound = "air.hollow", volume = 0.06 } },
			{ drips(8, 20), { sound = "call.stones", volume = 0.2, every = every(15, 40), far = every(8, 20), up = 8 } }),
		cave("geode", {
			ball(185, 41, -172, 21), pipe(7, v3(184, 36, -126), v3(184, 38, -156)), pipe(7, v3(170, 38, -180), v3(140, 38, -190), v3(115, 37, -190)),
		}, { { sound = "crystal.ring", volume = 0.15 }, { sound = "crystal.glass", volume = 0.05 }, { sound = "cave.air", volume = 0.07 } }, {
			{ sound = "call.glass", volume = 0.1, every = every(5, 16), far = every(6, 18), up = 10, speed = every(0.6, 1.1) },
		}),
		cave("hum_hall", { pipe(8, v3(-112, 29, -146), v3(-112, 35, -200), v3(-112, 38, -280)), ball(-112, 40, -200, 20) },
			{ { sound = "sand.hum", volume = 0.2 }, { sound = "cave.tones", volume = 0.1 }, { sound = "cave.deep", volume = 0.15 } }, {}),
		cave("root_cellar", {
			ball(-222, 10, 60, 19), pipe(7, v3(-222, 7, 60), v3(-208, 4, 92), v3(-198, -1, 114)), pipe(7, v3(-222, 7, 60), v3(-206, 11, 14), v3(-198, 13, -18)),
		}, { { sound = "cave.deep", volume = 0.22 }, { sound = "wood.move", volume = 0.08 } }, { drips(8, 20) }),
		cave("engine_room", { ball(235, -17, 218, 19), pipe(7, v3(188, -25, 212), v3(212, -22, 216), v3(235, -21, 218)) },
			{ { sound = "tech.hum", volume = 0.16 }, { sound = "cave.air", volume = 0.1 } },
			{ { sound = "call.metal", volume = 0.2, every = every(8, 22), far = every(8, 18), up = 10, speed = every(0.6, 0.9) } }),
	},
	points = {
		{ id = "dune_organ", sound = "cave.tones", volume = 0.5, near = 22, far = 190, points = { stoneOrgan }, speed = 0.75 },
		{ id = "dune_organ_low", sound = "sand.hum", volume = 0.35, near = 18, far = 120, points = { stoneOrgan }, speed = 0.75 },
		{ id = "wind_ring", sound = "air.hollow", volume = 0.35, near = 24, far = 110, points = { v3(40, 60, -66) }, speed = 1.3 },
		{ id = "falls_high", sound = "water.fall", volume = 0.45, near = 12, far = 100, points = { v3(180, 58, -158), v3(180, 32, -129) } },
		{ id = "falls_low", sound = "water.roar", volume = 0.6, near = 14, far = 120, points = { v3(180, -4, -104) } },
		{
			id = "ribbon_stream", sound = "water.stream", volume = 0.4, near = 9, far = 55,
			points = { v3(180, -6, -82), v3(150, -11, -66), v3(170, -16, -25), v3(215, -20, 10), v3(205, -23, 60), v3(160, -26, 95), v3(148, -29, 140) },
		},
		{ id = "oasis_brook", sound = "water.brook", volume = 0.26, near = 6, far = 40, points = { v3(8, -3, 24), v3(48, -7, 70), v3(64, -13, 110), v3(80, -29, 185) } },
		{
			id = "gulch_trickle", sound = "water.brook", volume = 0.2, near = 5, far = 34,
			points = { v3(-196, -7, 128), v3(-150, -8, 152), v3(-100, -11, 160), v3(-40, -15, 178), v3(20, -21, 192), v3(50, -29, 205) },
		},
		{ id = "cloud_falls", sound = "water.roar", volume = 0.5, near = 14, far = 110, points = { v3(111, -42, 300) } },
		{ id = "ember", sound = "fire.lava", volume = 0.8, near = 10, far = 75, points = { v3(262, 2, 38), v3(262, 2, 84) } },
	},
}

-- Glimmer ------------------------------------------------------------------------
-- Only the air of both sites. Zones and points follow with their new relief.

local hollow: Scene = {
	origin = v3(0, 0, 3000), reach = 900, top = 260, isReady = false,
	beds = {
		{ sound = "air.hollow", volume = 0.14 },
		{ sound = "crystal.tone", volume = 0.08 },
		{ sound = "life.jungle", volume = 0.07, when = "night" },
		{ sound = "cave.tones", volume = 0.1, weather = "aurora" },
	},
	calls = {
		{ sound = "call.glass", volume = 0.1, every = every(12, 35), far = every(25, 70), up = 20, speed = every(0.5, 0.9) },
		{ sound = "call.stones", volume = 0.1, every = every(50, 120), far = every(30, 70), up = 15 },
	},
	zones = {}, points = {},
}

local lake: Scene = {
	origin = v3(3000, 0, 3000), reach = 900, top = 260, isReady = false,
	beds = {
		{ sound = "air.strong", volume = 0.1 },
		{ sound = "air.hollow", volume = 0.1 },
		{ sound = "ice.work", volume = 0.035 },
		{ sound = "cave.tones", volume = 0.1, weather = "aurora" },
	},
	calls = {
		{ sound = "call.ice", volume = 0.14, every = every(18, 50), far = every(40, 110), up = 2, speed = every(0.45, 0.7) },
		{ sound = "call.deep", volume = 0.07, every = every(70, 160), far = every(90, 150), up = -20, speed = every(0.45, 0.6) }, -- below the ice
	},
	zones = {}, points = {},
}

-- Starsea ------------------------------------------------------------------------
-- Nothing outside carries sound; this is what the hull and the radio make of it. The engine is louder (Logic/FlightAudio).

local SPACE: { [string]: { keep: number, beds: { Bed }, calls: { Call } } } = {
	space_harbour = {
		keep = 0.7,
		beds = { { sound = "tech.hum", volume = 0.13 } },
		calls = { { sound = "call.metal", volume = 0.1, every = every(15, 40), far = every(30, 80), up = 20 } },
	},
	space_nebula = { keep = 0.5, beds = { { sound = "air.hollow", volume = 0.15 }, { sound = "air.desert", volume = 0.12 } }, calls = {} },
	space_asteroids = {
		keep = 0.8,
		beds = { { sound = "cave.deep", volume = 0.18 } },
		calls = { { sound = "call.stones", volume = 0.14, every = every(8, 24), far = every(30, 90), up = 30, speed = every(0.4, 0.6) } },
	},
	space_comet = { keep = 0.6, beds = { { sound = "crystal.ring", volume = 0.12 }, { sound = "air.strong", volume = 0.08 } }, calls = {} },
	space_orbit_glimmer = { keep = 0.6, beds = { { sound = "crystal.tone", volume = 0.14 }, { sound = "crystal.glass", volume = 0.04 } }, calls = {} },
	space_lost_moon = { keep = 0.4, beds = { { sound = "cave.tones", volume = 0.13 } }, calls = {} },
	space_aurora = { keep = 0.4, beds = { { sound = "space.far", volume = 0.14 }, { sound = "crystal.ring", volume = 0.05 } }, calls = {} },
	space_deep = {
		keep = 0.5,
		beds = { { sound = "space.low", volume = 0.35 } },
		calls = { { sound = "call.deep", volume = 0.16, every = every(25, 70), far = every(100, 200), up = 40, speed = every(0.4, 0.55) } },
	},
}

local spaceZones: { Zone } = {}
for _, zone in SpaceZones.list do
	local sound = SPACE[zone.id]
	if sound then
		table.insert(spaceZones, {
			id = zone.id, spots = { { points = { zone.center }, radius = zone.radius * 0.7 } }, feather = zone.radius * 0.5,
			keep = sound.keep, indoor = 0, beds = sound.beds, calls = sound.calls,
		})
	end
end

local starsea: Scene = {
	origin = SpaceZones.center,
	reach = 9000,
	top = math.huge,
	beds = {
		{ sound = "space.air", volume = 0.2 },
		{ sound = "space.low", volume = 0.14 },
		{ sound = "air.desert", volume = 0.14, weather = "solar_wind" },
		{ sound = "air.hollow", volume = 0.12, weather = "nebula_bloom" },
		{ sound = "crystal.ring", volume = 0.1, weather = "comet_pass" },
	},
	calls = {},
	zones = spaceZones,
	points = {},
}

return Freeze.deep({
	SPACE_HEIGHT = 3500, -- above it only the Starsea counts
	MAX_POINTS = 5, -- with a place in the world at the same time; the loudest win
	INDOOR_LEAK = 0.15, -- what a cave lets through of a point outside (Point.inside = not weakened)
	FLYING = 0.45, -- of everything around while the own engine runs
	CATCHING = 0.55, -- while an alien is being caught

	-- Sounds of the own movement. The first ones carry the names of Grounds.cover and run by themselves while somebody walks
	-- through a catch ground; the others are switched by SoundscapeController.setMotion(name, 0..1).
	motions = {
		grass = { { sound = "leaf.walk", volume = 0.3 } },
		leaves = { { sound = "leaf.walk", volume = 0.35 } },
		spores = { { sound = "leaf.walk", volume = 0.14 } },
		water = { { sound = "water.wade", volume = 0.35 } },
		sand = { { sound = "sand.slide", volume = 0.5 }, { sound = "sand.hum", volume = 0.45 } }, -- surfing: the dune starts to sing
	} :: { [string]: { Bed } },

	scenes = {
		pompom_meadow = meadow,
		pompom_dunes = dunes,
		glimmer_hollow = hollow,
		glimmer_lake = lake,
		starsea = starsea,
	} :: { [string]: Scene },
})
