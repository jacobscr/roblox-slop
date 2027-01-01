--!strict
-- Small staged scenes: a few aliens do something together. Only decor on each client, never catchable, no value.
-- Coordinates are local to the site (docs/integration/meadow3.md, chapter 7.1; heights are the measured ground).
-- `later: x, y, z (landmark)` = where the scene belongs once that landmark stands; until then it plays on the ground nearby. What the numbers of
-- `move` mean: Logic/Choreo and docs/integration/scenes-traffic.md, section 6.

local Freeze = require(script.Parent.Parent.Freeze)
local Choreo = require(script.Parent.Parent.Logic.Choreo)

-- One version of a scene. `species` is repeated until `count` aliens are cast; `wear` works the same way.
export type Act = {
	move: Choreo.Setting,
	species: { string },
	count: number,
	wear: { string }?, -- Util/CastBody; "" = nothing
	size: string?,
}
-- What happens when a player comes close: they look and wave, step aside, jump when the player jumps, give a hat.
export type Meet = { wave: boolean, room: boolean, dance: boolean, hat: ("bubble" | "flower" | "foam")? }
export type Scene = {
	id: string,
	site: string,
	district: string,
	section: string, -- of the blueprint docs/welt/pompom_meadow_gross.md
	at: Vector3, -- centre, y = ground
	yaw: number, -- degrees, 0 looks to -Z
	radius: number, -- a player this close belongs to it
	fixed: boolean, -- true = heights are exact (water, slides), false = stands on whatever is below
	day: Act?, -- missing = the scene does not exist then
	night: Act?,
	meet: Meet,
}

local v3 = Vector3.new

local MEADOW = "pompom_meadow"
local WATER = -26 -- top of the lake

local function meet(options: { room: boolean?, dance: boolean?, hat: any }): Meet
	return { wave = true, room = options.room == true, dance = options.dance == true, hat = options.hat }
end
local PARTY = meet({ room = true, dance = true, hat = "flower" })
local FRIENDS = meet({ room = true, dance = true })
local QUIET = meet({ room = true })
local WATCH = meet({})
local FOAM = meet({ dance = true, hat = "foam" })
local BUBBLES = meet({ dance = true, hat = "bubble" })

local function act(move: Choreo.Setting, count: number, species: { string }, wear: { string }?, size: string?): Act
	return { move = move, count = count, species = species, wear = wear, size = size }
end
local function nap(count: number, species: { string }): Act
	return act({ kind = "sleep" }, count, species)
end

-- A round of points on a circle, for ways around something.
local function around(radius: number, count: number, stretch: number?): { Vector3 }
	local points: { Vector3 } = {}
	for index = 1, count do
		local angle = 2 * math.pi * (index - 1) / count
		points[index] = v3(math.sin(angle) * radius, 0, math.cos(angle) * radius * (stretch or 1))
	end
	return points
end

local list: { Scene } = {}

local function add(id: string, district: string, section: string, at: Vector3, yaw: number, radius: number, info: { fixed: boolean?, day: Act?, night: Act?, meet: Meet })
	table.insert(list, {
		id = id,
		site = MEADOW,
		district = district,
		section = section,
		at = at,
		yaw = yaw,
		radius = radius,
		fixed = info.fixed == true,
		day = info.day,
		night = info.night,
		meet = info.meet,
	})
end

-- 1 Pip Village ------------------------------------------------------------------------------

add("village_band", "village", "2.1", v3(22, 1.8, 70), 180, 9, {
	day = act({ kind = "stage", gap = 3.2 }, 4, { "blumsy", "blibbo", "tuftle", "lillop" }, { "horn", "drum", "cap", "horn" }),
	night = act({ kind = "stage", gap = 3.2 }, 4, { "blumsy", "blibbo", "tuftle", "lillop" }, { "lantern", "drum", "lantern", "horn" }),
	meet = PARTY,
})
add("village_juice", "village", "2.1", v3(40, 6, 80), -90, 9, {
	day = act({ kind = "queue" }, 5, { "blibbo", "tuftle", "wadlo", "blumsy", "lillop" }, { "", "cap", "", "flower", "" }),
	night = act({ kind = "sit", radius = 3.4, arc = 200 }, 3, { "blibbo", "blumsy", "wadlo" }, { "lantern", "", "" }),
	meet = meet({ hat = "bubble" }),
})
add("village_picnic", "village", "2.1", v3(66, 7.3, 30), 0, 7, {
	day = act({ kind = "sit", radius = 3.8 }, 4, { "blumsy", "tuftle", "blibbo", "lillop" }, { "flower", "", "cap", "" }),
	night = act({ kind = "sit", radius = 3.8, tilt = 26, outward = true }, 4, { "tuftle", "blibbo", "lillop", "blumsy" }),
	meet = meet({ room = true, dance = true, hat = "flower" }),
})
add("village_clock", "village", "2.1", v3(-17, 9.3, -50), 90, 8, {
	day = act({ kind = "sit", radius = 5, arc = 150 }, 5, { "blibbo", "tuftle", "blumsy" }, { "", "cone", "" }),
	night = nap(5, { "tuftle", "blumsy", "blibbo" }),
	meet = QUIET,
})
add("village_tag", "village", "2.1", v3(42, 11.1, -64), 0, 10, {
	day = act({ kind = "tag", radius = 8, radiusZ = 6, tempo = 6 }, 3, { "blibbo", "blumsy", "blibbo" }),
	night = act({ kind = "circle", radius = 4, tempo = 1.6 }, 4, { "blibbo", "tuftle" }, { "lantern" }),
	meet = FRIENDS,
})

add("village_wreaths", "village", "2.1, am Südtor", v3(12, 6, 96), 0, 8, {
	day = act({ kind = "sit", radius = 4.2 }, 5, { "blumsy", "lillop", "blibbo" }, { "flower" }),
	night = act({ kind = "circle", radius = 4.4, tempo = 1.5 }, 4, { "blumsy", "blibbo" }, { "lantern" }),
	meet = PARTY,
})

-- 2 Windward Terraces --------------------------------------------------------------------------

add("fields_maze", "fields", "2.2, 8.1", v3(110, -0.8, 208), 0, 12, {
	day = act({ kind = "hide", radius = 6 }, 5, { "tuftle", "blibbo", "blumsy" }),
	night = act({ kind = "circle", radius = 5, tempo = 1.6 }, 5, { "blibbo", "blumsy", "tuftle" }, { "lantern" }),
	meet = PARTY,
})
add("fields_maze_parade", "fields", "2.2, 8.1", v3(112, -0.9, 208), 0, 16, {
	day = act({ kind = "line", closed = true, points = around(14, 14), tempo = 4.5, gap = 3.4 }, 4, { "blumsy", "tuftle", "blibbo" }, { "flower", "horn", "" }),
	meet = FRIENDS,
})
add("fields_painters", "fields", "2.2", v3(192, 38.1, 244), 0, 8, { -- later: 182, 29, 226 (SunflowerTowers)
	day = act({ kind = "sit", radius = 5, arc = 140 }, 4, { "blumsy", "blibbo", "tuftle" }, { "brush" }),
	night = act({ kind = "sit", radius = 4, arc = 220, tilt = 30 }, 3, { "blumsy", "blibbo", "tuftle" }),
	meet = QUIET,
})
add("fields_picnic", "fields", "5.7 Picnic", v3(60, 35.8, 256), 0, 9, {
	day = act({ kind = "sit", radius = 6.4 }, 5, { "tuftle", "blumsy", "blibbo", "tuftle", "lillop" }, { "cone", "", "flower", "", "cone" }),
	night = nap(5, { "tuftle", "blibbo", "blumsy" }),
	meet = PARTY,
})
add("fields_snails", "fields", "5.7 SnailRace", v3(-188, 11.8, 56), 0, 9, {
	day = act({ kind = "sit", radius = 6.8 }, 5, { "blibbo", "tuftle", "blumsy" }, { "cap", "", "horn" }),
	night = nap(4, { "tuftle", "blibbo" }),
	meet = FRIENDS,
})
add("fields_kite_run", "fields", "2.2, Feldhügel West", v3(-230, 41.6, 262), 0, 14, {
	day = act({ kind = "tag", radius = 13, radiusZ = 11, tempo = 7 }, 4, { "tuftle", "blibbo", "blumsy", "blibbo" }),
	night = act({ kind = "sit", radius = 4.5, tilt = 34, outward = true }, 5, { "tuftle", "blumsy", "blibbo" }),
	meet = FRIENDS,
})
add("fields_harp", "fields", "5.7 WindHarp", v3(-204, 41.1, 268), 0, 9, {
	day = act({ kind = "circle", radius = 6.5 }, 5, { "blibbo", "blumsy", "tuftle" }, { "flower", "" }),
	night = act({ kind = "circle", radius = 6.5, tempo = 1.4 }, 4, { "blumsy", "blibbo" }, { "lantern" }),
	meet = PARTY,
})
add("fields_drumhop", "fields", "2.2, zwischen den Ostbahnen", v3(198, 7.8, 144), 0, 8, {
	day = act({ kind = "jump", radius = 4.5, height = 5 }, 4, { "blibbo", "lillop", "blumsy", "blibbo" }),
	night = act({ kind = "jump", radius = 4.5, height = 3, tempo = 2 }, 3, { "blibbo", "lillop" }, { "lantern" }),
	meet = FRIENDS,
})
add("fields_tulip_slide", "fields", "5.6 SL-03", v3(28, 23.1, 226), 0, 12, { -- later: 178, 41, 218 (slide SL-03)
	day = act({
		kind = "ride", tempo = 17,
		points = { v3(0, 0, 0), v3(-4.6, -1.1, -6.6), v3(-9.2, -1.7, -13.1), v3(-13.8, -6, -19.7), v3(-18.4, -7.1, -26.2), v3(-22.9, -9.5, -32.8) },
	}, 4, { "blibbo", "tuftle", "blumsy" }, { "", "cone", "" }),
	night = act({ kind = "drift", radius = 7, height = 7 }, 3, { "blibbo", "blumsy" }, { "lantern" }),
	meet = FRIENDS,
})
add("fields_kites", "fields", "5.7 KitePole", v3(136, 35.2, 278), 0, 9, {
	day = act({ kind = "jump", radius = 5, height = 3.4, tempo = 1.8 }, 5, { "blumsy", "tuftle", "blibbo" }),
	night = act({ kind = "sit", radius = 4.6, tilt = 30 }, 5, { "blumsy", "tuftle", "blibbo" }),
	meet = FRIENDS,
})
add("fields_southwest", "fields", "5.7 PetalGate", v3(-174, 44.5, 272), 180, 8, {
	day = act({ kind = "line", points = { v3(-14, 0, 3), v3(-5, 0, 5), v3(4, 0, 0), v3(13, 0, 1) }, tempo = 4, gap = 3 }, 5, { "blumsy", "blibbo", "tuftle" }, { "flower" }),
	night = act({ kind = "sit", radius = 3.6 }, 5, { "tuftle", "blumsy" }, { "lantern", "" }),
	meet = PARTY,
})

add("fields_bells", "fields", "5.7 BellFlowers", v3(-140, 24.9, 212), 0, 9, {
	day = act({ kind = "circle", radius = 6.4, tempo = 1.8 }, 5, { "blibbo", "blumsy", "tuftle" }, { "", "horn" }),
	night = act({ kind = "sit", radius = 6 }, 4, { "blibbo", "tuftle" }, { "lantern", "" }),
	meet = PARTY,
})
add("fields_cloud_bench", "fields", "5.7 Bank am Wolkenrand", v3(-22, 42.6, 280), 180, 8, {
	day = act({ kind = "sit", radius = 4.6, arc = 130, tilt = 6 }, 5, { "tuftle", "blumsy", "blibbo" }, { "", "cap", "" }),
	night = act({ kind = "sit", radius = 4.6, arc = 130, tilt = 34 }, 5, { "tuftle", "blumsy", "blibbo" }),
	meet = QUIET,
})
add("fields_hopscotch", "fields", "2.2, zwischen Rundweg und FieldLane", v3(-62, 25.6, 200), 0, 7, {
	day = act({ kind = "jump", radius = 3.6, height = 2.4, tempo = 1.2 }, 4, { "blibbo", "tuftle", "blumsy" }),
	night = nap(4, { "tuftle", "blibbo" }),
	meet = FRIENDS,
})
add("fields_east_games", "fields", "2.2, Ostrand", v3(272, 4.1, 170), 0, 10, {
	day = act({ kind = "tag", radius = 7, radiusZ = 9, tempo = 6 }, 4, { "blibbo", "tuftle", "blumsy" }),
	night = act({ kind = "sit", radius = 4 }, 4, { "blumsy", "tuftle" }, { "lantern", "" }),
	meet = FRIENDS,
})
add("fields_southeast_parade", "fields", "2.2, Südostecke", v3(210, 37.9, 260), 0, 12, {
	day = act({ kind = "line", closed = true, points = around(9, 12), tempo = 4, gap = 3.2 }, 6, { "blumsy", "blibbo", "tuftle" }, { "horn", "drum", "flower" }),
	night = act({ kind = "sit", radius = 5, tilt = 34, outward = true }, 5, { "tuftle", "blumsy", "blibbo" }),
	meet = PARTY,
})
add("fields_foam_bath", "fields", "5.7 BubbleBath", v3(-206, 7.9, 74), 0, 11, {
	day = act({ kind = "sit", radius = 7.8 }, 5, { "blibbo", "wadlo", "blumsy" }, { "ring", "", "flower" }),
	night = act({ kind = "drift", radius = 6, height = 6 }, 5, { "blibbo", "wadlo" }, { "lantern" }),
	meet = FOAM,
})

add("fields_pinwheel_shop", "fields", "2.2, an der SouthLane", v3(-106, 50.8, 272), 0, 8, {
	day = act({ kind = "queue", gap = 2.4, radius = 3 }, 5, { "tuftle", "blumsy", "blibbo" }, { "", "flower", "cap" }),
	night = nap(4, { "tuftle", "blumsy" }),
	meet = meet({ room = true, hat = "flower" }),
})

-- 3 Crater Lake -------------------------------------------------------------------------------

add("lake_race", "lake", "2.3, Sandbank S", v3(222, WATER, 50), 0, 20, {
	fixed = true,
	day = act({ kind = "race", radius = 17, radiusZ = 13, tempo = 9 }, 4, { "wadlo", "lillop", "wadlo", "blibbo" }, { "ring", "", "cap", "ring" }),
	night = act({ kind = "swim", radius = 15, height = 0.6, tempo = 9 }, 4, { "lillop", "wadlo" }, { "lantern" }),
	meet = WATCH,
})
add("lake_ballet", "lake", "2.3, Seemitte", v3(224, WATER, -50), 0, 12, {
	fixed = true,
	day = act({ kind = "swim", radius = 8 }, 6, { "wadlo", "lillop" }, { "flower" }),
	night = act({ kind = "swim", radius = 8, tempo = 8 }, 5, { "wadlo", "lillop" }, { "lantern" }),
	meet = BUBBLES,
})
add("lake_tea", "lake", "2.3, neben der Pearl Bridge", v3(158, WATER + 0.3, -8), 0, 8, {
	fixed = true,
	day = act({ kind = "sit", radius = 4.2, height = 0.4 }, 4, { "lillop", "wadlo", "lillop", "blibbo" }, { "flower", "", "", "ring" }),
	night = act({ kind = "sit", radius = 4.2, height = 0.2, tilt = 28, outward = true }, 4, { "lillop", "wadlo" }),
	meet = WATCH,
})
add("lake_sandcastle", "lake", "2.3, Seeufer West", v3(256, -25, -26), 0, 8, {
	day = act({ kind = "sit", radius = 4.4 }, 4, { "wadlo", "blibbo", "lillop", "wadlo" }, { "cap", "", "flower", "" }),
	night = nap(4, { "wadlo", "lillop", "blibbo" }),
	meet = FRIENDS,
})
add("lake_beach_dance", "lake", "2.3, Westufer Nord", v3(114, 7.8, -26), 0, 8, {
	day = act({ kind = "circle", radius = 4.6 }, 5, { "wadlo", "lillop", "blibbo" }, { "ring", "", "flower" }),
	night = act({ kind = "circle", radius = 4.6, tempo = 1.5 }, 4, { "wadlo", "lillop" }, { "lantern" }),
	meet = PARTY,
})
add("lake_lighthouse", "lake", "2.3 Shell Lighthouse", v3(256, -23.3, -4), 0, 14, { -- later: 245, 14, -6 (SpireLighthouse, terrace, fixed)
	day = act({ kind = "line", closed = true, points = around(12, 14), tempo = 4.5, gap = 3.2 }, 5, { "wadlo", "lillop", "blibbo" }, { "cap" }),
	night = act({ kind = "sit", radius = 11, tilt = 20, outward = true }, 5, { "wadlo", "lillop", "blibbo" }),
	meet = FRIENDS,
})
add("lake_divers", "lake", "2.3, Südufer", v3(202, WATER, 28), 0, 12, {
	fixed = true,
	day = act({ kind = "splash", radius = 6, height = 4.5 }, 5, { "wadlo", "blibbo", "wadlo", "lillop" }),
	night = act({ kind = "drift", radius = 7, height = 5 }, 3, { "lillop", "wadlo" }, { "lantern" }),
	meet = FOAM,
})

add("lake_sandbank", "lake", "2.3, Sandbank SO", v3(246, -25, 14), 0, 9, {
	day = act({ kind = "circle", radius = 4.4 }, 5, { "wadlo", "lillop", "blibbo" }, { "ring", "" }),
	night = nap(5, { "wadlo", "lillop" }),
	meet = FRIENDS,
})
add("lake_reed_band", "lake", "2.3, Südufer am Schilf", v3(158, 5.7, 138), 30, 8, {
	day = act({ kind = "stage", gap = 2.8 }, 3, { "wadlo", "lillop", "blibbo" }, { "horn", "drum", "" }),
	night = act({ kind = "sit", radius = 4 }, 4, { "wadlo", "lillop" }, { "lantern", "" }),
	meet = PARTY,
})

-- 4 The Greatwood ----------------------------------------------------------------------------

add("forest_canopy_conga", "forest", "5.6 Kronenweg", v3(-32, 18, -148), 90, 9, { -- later: -40, 45, -168 (CanopyVillage, lowest deck, fixed)
	day = act({ kind = "line", points = { v3(-9, 0, -5), v3(-4, 0, 1), v3(2, 0, 2), v3(8, 0, -1), v3(12, 0, 4) }, tempo = 3.6, gap = 2.6 }, 5, { "tuftle", "blibbo", "blumsy" }, { "flower", "drum", "" }),
	night = act({ kind = "line", points = { v3(-9, 0, -5), v3(-4, 0, 1), v3(2, 0, 2), v3(8, 0, -1), v3(12, 0, 4) }, tempo = 2.4, gap = 3 }, 4, { "tuftle", "blumsy" }, { "lantern" }),
	meet = PARTY,
})
add("forest_campfire", "forest", "2.4, Lichtung am Stumpf", v3(-42, 43.6, -270), 0, 9, {
	day = act({ kind = "circle", radius = 5 }, 5, { "tuftle", "blibbo", "blumsy" }),
	night = act({ kind = "sit", radius = 5 }, 6, { "tuftle", "blibbo", "blumsy" }, { "", "cone", "" }),
	meet = FRIENDS,
})
add("forest_hide", "forest", "2.4, Schleife im Westwald", v3(-76, 13.6, -150), 0, 12, {
	day = act({ kind = "hide", radius = 9 }, 5, { "blibbo", "tuftle", "tuftle", "blibbo" }),
	night = act({ kind = "sit", radius = 4 }, 4, { "tuftle", "blibbo" }, { "lantern", "" }),
	meet = FRIENDS,
})
add("forest_moss_nap", "forest", "5.7 MossBeds", v3(-254, 20.9, -258), 0, 8, {
	day = nap(5, { "tuftle", "blumsy" }),
	night = act({ kind = "sit", radius = 4, tilt = 36, outward = true }, 5, { "tuftle", "blumsy", "blibbo" }),
	meet = QUIET,
})
add("forest_rainbow", "forest", "5.7, neben dem RainbowTree", v3(12, 15.7, -176), 0, 10, {
	day = act({ kind = "circle", radius = 6.6, tempo = 2.4 }, 6, { "blumsy", "blibbo", "tuftle" }, { "flower", "", "cone" }),
	night = act({ kind = "circle", radius = 6.6, tempo = 1.5 }, 4, { "blumsy", "tuftle" }, { "lantern" }),
	meet = PARTY,
})
add("forest_log", "forest", "5.7 HumLog", v3(52, 40, -272), 90, 9, {
	day = act({ kind = "line", points = { v3(6, 0, -13), v3(0, 0, -9), v3(0, 0, 9), v3(6, 0, 13) }, tempo = 3.4, gap = 3 }, 4, { "blibbo", "tuftle" }),
	night = nap(3, { "tuftle", "blibbo" }),
	meet = FRIENDS,
})
add("forest_yarn", "forest", "2.4, unter Baumhaus 3", v3(14, 16.5, -160), 0, 8, {
	day = act({ kind = "sit", radius = 4 }, 4, { "blumsy", "tuftle", "blibbo" }, { "", "cap" }),
	night = nap(5, { "blumsy", "tuftle", "blibbo" }),
	meet = QUIET,
})
add("forest_hammock", "forest", "5.7 Hammock", v3(-232, 15.2, -128), 0, 8, {
	day = act({ kind = "tag", radius = 8, radiusZ = 5, tempo = 5 }, 5, { "blibbo", "tuftle", "blibbo" }),
	night = act({ kind = "sit", radius = 3.8, tilt = 32 }, 5, { "tuftle", "blibbo" }),
	meet = FRIENDS,
})

add("forest_gate_hide", "forest", "2.4, Westrand des Dorfs", v3(-26, 12.6, -116), 0, 11, {
	day = act({ kind = "hide", radius = 8 }, 5, { "tuftle", "blibbo", "blumsy" }),
	night = act({ kind = "sit", radius = 4.2 }, 5, { "tuftle", "blibbo", "blumsy" }, { "lantern", "", "" }),
	meet = FRIENDS,
})

add("forest_swing", "forest", "5.7 SwingTwo", v3(-166, 40.7, -266), 0, 8, {
	day = act({ kind = "tag", radius = 6, tempo = 5 }, 4, { "tuftle", "blibbo", "blumsy" }),
	night = act({ kind = "sit", radius = 4 }, 5, { "tuftle", "blibbo", "blumsy" }, { "lantern", "", "" }),
	meet = FRIENDS,
})

-- 5 Spore Mountain ----------------------------------------------------------------------------

add("hill_trampolines", "hill", "2.5, zweite Stufe", v3(-154, 5.2, 48), 0, 9, {
	day = act({ kind = "jump", radius = 4.6, height = 7, tempo = 1.7 }, 5, { "blibbo", "blumsy", "lillop", "blibbo" }),
	night = act({ kind = "jump", radius = 4.6, height = 4, tempo = 2.2 }, 4, { "blibbo", "blumsy" }, { "lantern" }),
	meet = FRIENDS,
})
add("hill_drums", "hill", "5.7 DrumCaps", v3(-168, -1.7, 74), -120, 8, {
	day = act({ kind = "circle", radius = 5.6, tempo = 1.2 }, 5, { "blibbo", "tuftle", "blumsy" }, { "drum" }),
	night = act({ kind = "sit", radius = 6 }, 4, { "blibbo", "blumsy" }, { "drum", "lantern" }),
	meet = PARTY,
})
add("hill_cap_slide", "hill", "5.6 SL-01", v3(-180, 65, -4), 0, 10, { -- later: -168, 135, -18 (KingMushroom, slide SL-01)
	day = act({
		kind = "ride", tempo = 21,
		points = { v3(0, 0, 0), v3(-4, -1, -6.9), v3(-8, -2.3, -13.9), v3(-12, -4.6, -20.8), v3(-16, -7.9, -27.7), v3(-20, -11.4, -34.6), v3(-24, -14.7, -41.6) },
	}, 5, { "blibbo", "tuftle", "blumsy" }, { "", "cap", "cone" }),
	night = act({
		kind = "ride", tempo = 16,
		points = { v3(0, 0, 0), v3(-4, -1, -6.9), v3(-8, -2.3, -13.9), v3(-12, -4.6, -20.8), v3(-16, -7.9, -27.7), v3(-20, -11.4, -34.6), v3(-24, -14.7, -41.6) },
	}, 3, { "blibbo", "tuftle" }, { "lantern" }),
	meet = FRIENDS,
})
add("hill_top", "hill", "2.5 Big Cap", v3(-194, 65.7, -2), 0, 14, { -- later: -236, 92, -26 (KingMushroom, summit beside the stem)
	day = act({ kind = "circle", radius = 7.5, tempo = 2.2 }, 5, { "blumsy", "blibbo", "tuftle" }, { "flower", "", "horn" }),
	night = act({ kind = "sit", radius = 6.5, tilt = 30, outward = true }, 5, { "tuftle", "blumsy", "blibbo" }),
	meet = PARTY,
})
add("hill_mushroom_hide", "hill", "2.5, Nordkante", v3(-196, 3.6, -112), 0, 10, {
	day = act({ kind = "hide", radius = 7.5 }, 4, { "tuftle", "blibbo", "blumsy" }),
	night = nap(4, { "tuftle", "blibbo" }),
	meet = FRIENDS,
})
add("hill_bubble_blowers", "hill", "2.5, Westterrasse", v3(-210, 87, -124), 0, 10, {
	day = act({ kind = "drift", radius = 7, height = 8 }, 5, { "blibbo", "blumsy" }),
	night = act({ kind = "drift", radius = 7, height = 6 }, 5, { "blibbo", "tuftle" }, { "lantern" }),
	meet = BUBBLES,
})

add("hill_west_step", "hill", "2.5, zweite Stufe West", v3(-206, 49.1, -58), 0, 8, {
	day = act({ kind = "jump", radius = 3.8, height = 4, tempo = 1.6 }, 4, { "blibbo", "blumsy" }),
	night = act({ kind = "sit", radius = 4, tilt = 32, outward = true }, 4, { "blumsy", "tuftle" }),
	meet = FRIENDS,
})
add("hill_cloud_watch", "hill", "5.7 Fernrohr West", v3(-278, 6.7, -80), 90, 9, {
	day = act({ kind = "sit", radius = 4.4, arc = 140, tilt = 8 }, 5, { "tuftle", "blibbo", "blumsy" }, { "", "cap", "" }),
	night = act({ kind = "sit", radius = 4.4, arc = 140, tilt = 34 }, 5, { "tuftle", "blibbo", "blumsy" }),
	meet = QUIET,
})

-- 6 Springhead Falls -----------------------------------------------------------------------------

add("falls_bath", "falls", "2.6, Fallbecken", v3(205, WATER, -133), 0, 11, {
	fixed = true,
	day = act({ kind = "splash", radius = 5.5, height = 4 }, 6, { "wadlo", "blibbo", "lillop" }, { "", "ring", "" }),
	night = act({ kind = "splash", radius = 5.5, height = 2.4, tempo = 5 }, 4, { "wadlo", "lillop" }, { "lantern" }),
	meet = FOAM,
})
add("falls_wet_slide", "falls", "5.6 SL-02", v3(191, 95.9, -287), 0, 10, { -- later: 167, 63.5, -188 (slide SL-02)
	day = act({
		kind = "ride", tempo = 20,
		points = { v3(0, 0, 0), v3(-5.2, -0.3, 4.4), v3(-10.4, -1.5, 8.7), v3(-15.6, -2.5, 13.1), v3(-20.8, -3.5, 17.5), v3(-26, -4.2, 21.9) },
	}, 4, { "wadlo", "blibbo", "lillop" }, { "ring", "" }),
	night = act({ kind = "drift", radius = 6, height = 6 }, 3, { "lillop", "wadlo" }, { "lantern" }),
	meet = FRIENDS,
})
add("falls_shells", "falls", "2.6, Strand", v3(124, 9, -166), -90, 8, {
	day = act({ kind = "queue", gap = 2.4, radius = 3 }, 4, { "wadlo", "lillop", "wadlo", "blibbo" }, { "", "", "cap" }),
	night = act({ kind = "sit", radius = 3.8 }, 4, { "wadlo", "lillop" }, { "lantern", "" }),
	meet = QUIET,
})
add("falls_choir", "falls", "2.6, Waterfall Grotto", v3(205, -25.2, -217), 180, 9, {
	day = act({ kind = "stage", gap = 2.8 }, 4, { "wadlo", "lillop", "blibbo" }, { "lantern" }),
	night = act({ kind = "stage", gap = 2.8 }, 5, { "wadlo", "lillop", "blibbo" }, { "lantern" }),
	meet = QUIET,
})
add("falls_cliff_party", "falls", "2.6, Klippe am Bach", v3(222, 95.5, -252), 0, 10, {
	day = act({ kind = "circle", radius = 5.4 }, 6, { "blibbo", "wadlo", "blumsy" }, { "cone", "" }),
	night = act({ kind = "sit", radius = 5, tilt = 36, outward = true }, 5, { "tuftle", "wadlo", "blibbo" }),
	meet = PARTY,
})
add("falls_cliff_bubbles", "falls", "2.6, Oberkante West", v3(150, 94, -272), 0, 10, {
	day = act({ kind = "drift", radius = 8, height = 10 }, 5, { "blibbo", "lillop", "wadlo" }),
	night = act({ kind = "drift", radius = 8, height = 8 }, 4, { "blibbo", "lillop" }, { "lantern" }),
	meet = BUBBLES,
})
add("falls_lookout", "falls", "5.7 Fernrohr Nordost", v3(276, 97.6, -248), -90, 8, {
	day = act({ kind = "sit", radius = 4, arc = 120, tilt = 8 }, 4, { "wadlo", "tuftle", "blibbo" }, { "cap", "" }),
	night = act({ kind = "sit", radius = 4, arc = 120, tilt = 34 }, 4, { "wadlo", "tuftle", "blibbo" }),
	meet = QUIET,
})

-- Lookups --------------------------------------------------------------------------------------

local byId: { [string]: Scene } = {}
local bySite: { [string]: { Scene } } = {}
for _, scene in list do
	byId[scene.id] = scene
	local here = bySite[scene.site]
	if here == nil then
		here = {}
		bySite[scene.site] = here
	end
	table.insert(here, scene)
end

return Freeze.deep({
	numbers = {
		maxCast = 60, -- aliens in scenes at the same time
		maxCastLow = 24, -- weak devices and reduced motion
		wakeRange = 120, -- studs from the edge of a scene
		sleepRange = 150,
		greetRange = 7, -- from the edge
		hatSeconds = 20,
		hatEvery = 90, -- seconds until the same scene gives a hat again
		roomRange = 4.5, -- they step aside when a player is closer than this
	},
	list = list,
	byId = byId,
	bySite = bySite,
})
