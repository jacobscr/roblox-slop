--!strict
-- Every long sound of the game: what it is, how loud the recording is, which part of it loops. One-shots are in
-- AudioController.CUES. All recordings are licensed (Pro Sound Effects, APM Music; free in the Creator Store, nothing uploaded).
-- Found and measured with tools/sound_find.py, mixed with tools/sound_preview.py; how to: docs/stil/klang.md.

local Freeze = require(script.Parent.Parent.Freeze)

-- lufs = measured loudness. SoundLoop turns every recording up or down to REFERENCE, so a volume of 1 is the same loudness
-- for all of them and a mix can be read without knowing the files.
-- from, to = seconds of the recording that are used; fade = seconds of the seam where the end melts into the beginning.
export type Loop = { id: number, lufs: number, from: number, to: number, fade: number, speed: number? }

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
	} :: { [string]: Loop },

	-- How a rocket sounds, by tier: Hopper, Scout, Ranger, Ring Cruiser. A small one is high and thin, a big one deep.
	rockets = {
		{ pitch = 1.14, core = 0.7, burn = 0.8 },
		{ pitch = 1, core = 1, burn = 1 },
		{ pitch = 0.93, core = 1.1, burn = 1.35 }, -- real boosters
		{ pitch = 0.84, core = 1.3, burn = 1.1 },
	},
})
