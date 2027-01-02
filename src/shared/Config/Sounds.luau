--!strict
-- Every long sound of the game: what it is, how loud the recording is, which part of it loops. One-shots are in
-- AudioController.CUES, except for the calls of a place, which are here. All recordings are licensed (Pro Sound Effects, APM Music; free in the Creator Store, nothing uploaded).
-- Found and measured with tools/sound_find.py, mixed with tools/sound_preview.py; how to: docs/stil/klang.md.

local Freeze = require(script.Parent.Parent.Freeze)

-- lufs = measured loudness. SoundLoop turns every recording up or down to REFERENCE, so a volume of 1 is the same loudness
-- for all of them and a mix can be read without knowing the files.
-- from, to = seconds of the recording that are used; fade = seconds of the seam where the end melts into the beginning.
export type Loop = { id: number, lufs: number, from: number, to: number, fade: number, speed: number? }

export type Call = { id: number, lufs: number }
export type Track = { id: number, lufs: number, name: string, places: { string }, when: string? }

local function loop(id: number, lufs: number, to: number, from: number?, fade: number?, speed: number?): Loop
	return { id = id, lufs = lufs, from = from or 0.5, to = to, fade = fade or 2.5, speed = speed }
end

return Freeze.deep({
	REFERENCE = -20, -- LUFS at volume 1
	MAX_GAIN = 10, -- of an AudioPlayer

	loops = {
		-- The own rocket. Core is deep and only good speakers play it, body carries the engine on phones and laptops.
		["flight.core"] = loop(9125970426, -22.6, 35.5),
		["flight.body"] = loop(9119414082, -20.7, 37),
		["flight.burn"] = loop(9126142726, -13.3, 15, 1, 2), -- boosters
		["flight.air"] = loop(9125742262, -22.6, 32.5), -- wind along the hull, only where there is air
		["flight.cabin"] = loop(9119132053, -35.4, 35.5), -- space: what is left inside when nothing outside makes a noise
		["flight.tone"] = loop(9117729244, -24.6, 40.5), -- a thin electric hum above it

		-- Life and weather of the sites: Config/Soundscape says where and when. Animals are slowed down a little, so that
		-- nobody hears an earthly blackbird.
		["life.birds"] = loop(9116970949, -31.1, 74, 1, 4, 0.8),
		["life.birdsHigh"] = loop(9112832311, -28, 45, 1, 4, 0.72),
		["life.crickets"] = loop(9112764806, -30.4, 50, 0.5, 4, 0.68),
		["life.jungle"] = loop(9117114757, -35.1, 35, 1.5, 3, 0.75),
		["life.frogs"] = loop(9112809252, -39.7, 29, 0.5, 3, 0.8),
		["air.leaves"] = loop(9116258282, -40.4, 87, 3, 5),
		["air.desert"] = loop(9114057128, -45.2, 91, 3, 6),
		["air.strong"] = loop(9125742262, -22.6, 32.5, 0.5, 3, 0.7), -- the one of the hull, lower: on crests, in a storm
		["air.hollow"] = loop(9114228774, -28.8, 35, 0.5, 4, 0.8), -- far away, a little uncanny
		["air.rain"] = loop(9112855667, -29.4, 57, 0.5, 3),
		["water.stream"] = loop(9119646356, -24.4, 41.3),
		["water.brook"] = loop(9119646409, -24.4, 26.6, 0.5, 2.5, 1.2), -- small and bright
		["water.lap"] = loop(9120570701, -34.3, 31.2, 0.5, 3, 0.85),
		["water.wade"] = loop(9120570701, -34.3, 31.2, 0.5, 2, 1.35),
		["water.fall"] = loop(9116496581, -12.4, 105, 0.5, 3),
		["water.roar"] = loop(9120549564, -17.8, 55.5, 0.5, 3, 0.85),
		["water.thin"] = loop(9120552671, -29.5, 37, 0.5, 3),
		["water.drips"] = loop(9120607899, -30.8, 24, 0.5, 2),
		["water.bubbles"] = loop(9112752575, -31.1, 13, 0.5, 1.5, 0.85),
		["cave.air"] = loop(9112775624, -25.6, 73, 0.5, 5),
		["cave.deep"] = loop(9112795583, -25.3, 122, 0.5, 6),
		["cave.tones"] = loop(9113731969, -22.2, 54, 1.5, 6), -- long notes that swell and go
		["crystal.ring"] = loop(9116390863, -28, 26.5, 0.5, 3, 0.8),
		["crystal.tone"] = loop(9119756147, -24.4, 35.5, 0.5, 4, 0.75),
		["crystal.glass"] = loop(9125719257, -20.5, 35.5, 0.5, 4, 0.7),
		["ice.work"] = loop(9112796549, -25.2, 57, 0.5, 3, 0.7),
		["fire.lava"] = loop(9112823563, -15.3, 59, 0.5, 3, 0.85),
		["wood.move"] = loop(9120930641, -30.8, 14, 1, 2, 0.9),
		["tech.hum"] = loop(9112889325, -36.5, 52),
		["sand.hum"] = loop(9119807833, -22, 34, 0.5, 4, 0.7), -- a dune that sings
		["sand.slide"] = loop(9118770941, -26.4, 6.2, 1, 1.5), -- the even part only
		["leaf.walk"] = loop(9114519062, -41.3, 16.5, 1.5, 2),
		["storm.static"] = loop(9125566580, -17, 43, 0.5, 3, 0.9),
		["storm.keen"] = loop(9119807233, -20.7, 48.5, 0.5, 5, 0.6),
		["water.under"] = loop(9112889917, -43.7, 57, 2, 4),
		["fire.sear"] = loop(9114542867, -23.4, 37, 2, 2, 0.8),
		["hull.stress"] = loop(9126281769, -25.1, 17, 1.5, 2.5),
		["hull.alarm"] = loop(9125359781, -28.6, 60, 0.2, 0.3),
		["space.air"] = loop(9119392620, -30.2, 46, 0.5, 5),
		["space.low"] = loop(9125970461, -30.3, 70, 0.5, 5),
		["space.far"] = loop(9113948307, -26.9, 39, 0.5, 5, 0.6),
	} :: { [string]: Loop },

	-- Single sounds of a place, played now and then from somewhere around. Loudness as above.
	calls = {
		["call.owl"] = { { id = 9117182187, lufs = -28.3 }, { id = 9117182167, lufs = -25.7 } },
		["call.bird"] = { { id = 9114893988, lufs = -36.6 }, { id = 9114893991, lufs = -36.6 } },
		["call.deep"] = { { id = 9126210261, lufs = -29.8 }, { id = 9126210253, lufs = -28.5 }, { id = 9126210358, lufs = -28.6 } },
		["call.wings"] = { { id = 9113444620, lufs = -39.8 } },
		["call.drip"] = { { id = 9126179016, lufs = -36 } },
		["call.wood"] = { { id = 9126282061, lufs = -21.1 }, { id = 9126282474, lufs = -21.1 } },
		["call.stones"] = { { id = 9118586709, lufs = -32 }, { id = 9118588970, lufs = -25.4 }, { id = 9118689176, lufs = -30.9 } },
		["call.ice"] = { { id = 9114858761, lufs = -25 }, { id = 9114858775, lufs = -26.6 } },
		["call.glass"] = { { id = 9114618930, lufs = -26.9 }, { id = 9114618924, lufs = -32.5 } },
		["call.metal"] = { { id = 9120329480, lufs = -24.3 }, { id = 9120329825, lufs = -26.6 }, { id = 9119387133, lufs = -41.6 } },
		["call.chimes"] = { { id = 9120750051, lufs = -49 } },
		["call.servo"] = {
			{ id = 9118353795, lufs = -28.2 }, { id = 9118354013, lufs = -27.9 }, { id = 9118365353, lufs = -34.6 }, { id = 9118370609, lufs = -24.4 },
		},
		["call.vent"] = { { id = 9116496074, lufs = -26.6 } },
	} :: { [string]: { Call } },

	-- Music: long and calm, with a lot of silence between two pieces (MusicController).
	music = {
		{ id = 9039600440, lufs = -24, name = "Neutral Flow (c)", places = { "pompom_meadow" }, when = "day" },
		{ id = 1848344298, lufs = -16.4, name = "Quiet Reflections", places = { "pompom_meadow", "pompom_dunes" }, when = "day" },
		{ id = 1846012551, lufs = -17.2, name = "Evening Spaces", places = { "pompom_meadow", "pompom_dunes" }, when = "night" },
		{ id = 9039600445, lufs = -22.7, name = "Neutral Flow (b)", places = { "pompom_meadow", "pompom_dunes" }, when = "night" },
		{ id = 9039650243, lufs = -17.3, name = "Mercury Lake 2", places = { "pompom_dunes", "glimmer_hollow" }, when = "day" },
		{ id = 9039650215, lufs = -17.1, name = "Mercury Lake 1", places = { "glimmer_hollow", "glimmer_lake" } },
		{ id = 9042042586, lufs = -24.3, name = "Eternal Ice (b)", places = { "glimmer_lake" } },
		{ id = 9039672686, lufs = -13.9, name = "Stillness at Dawn", places = { "starsea", "glimmer_hollow" } },
		{ id = 9044720271, lufs = -15.6, name = "Dream State (c)", places = { "starsea" } },
	} :: { Track },

	-- How a rocket sounds, by tier: Hopper, Scout, Ranger, Ring Cruiser. A small one is high and thin, a big one deep.
	rockets = {
		{ pitch = 1.14, core = 0.7, burn = 0.8 },
		{ pitch = 1, core = 1, burn = 1 },
		{ pitch = 0.93, core = 1.1, burn = 1.35 }, -- real boosters
		{ pitch = 0.84, core = 1.3, burn = 1.1 },
	},
})
