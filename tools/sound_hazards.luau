-- Dangers as numbers for tools/sound_preview.py: what Logic/HazardAudio asks for. Prints JSON.
--   lune run tools/sound_hazards.luau sandstorm|static_storm|blizzard|water|hull
-- A storm: warning (shortened to 10 s), in the open, under a roof. The place around it is missing.
local process = require("@lune/process")
local serde = require("@lune/serde")
local modules = require("./lune_modules")
local HazardAudio = modules.import(modules.shared.Children.Logic.Children.HazardAudio)
local Sounds = modules.import(modules.shared.Children.Config.Children.Sounds)

local STEP = 0.05
local what = process.args[1]
local frames, events, time = {}, {}, 0
local since = {}
local CUES = { beat = "hazard.beat", bubbles = "hazard.bubbles", creak = "hazard.creak" }

local function play(seconds, at)
	for index = 1, math.floor(seconds / STEP) do
		local moment = at(index * STEP / seconds)
		moment.air, moment.exposure, moment.nextIn, moment.warn = moment.air or 1, 0, moment.nextIn or 0, 10
		moment.flying = false
		local mix = HazardAudio.mix(moment)
		for name, cue in CUES do
			since[name] = if mix[name] then (since[name] or math.huge) + STEP else nil
			if mix[name] and since[name] >= mix[name] then
				since[name] = 0
				table.insert(events, { time = time, cue = cue })
			end
		end
		table.insert(frames, { layers = mix.layers, cutoff = mix.cutoff })
		time += STEP
	end
end

if what == "water" then
	play(20, function(share) return { danger = "water", air = 1 - share } end)
elseif what == "hull" then
	play(20, function(share) return { strain = share } end)
else
	table.insert(events, { time = 0, cue = "hazard.horn" })
	play(10, function(share) return { storm = what, phase = "warning", nextIn = 10 * (1 - share) } end)
	play(9, function() return { storm = what, phase = "active", danger = what } end)
	play(6, function() return { storm = what, phase = "active", danger = "shelter" } end)
end
local filtered = {}
for name in HazardAudio.filtered do
	table.insert(filtered, name)
end
print(serde.encode("json", {
	step = STEP, frames = frames, events = events, loops = Sounds.loops, reference = Sounds.REFERENCE, maxGain = Sounds.MAX_GAIN,
	rise = HazardAudio.RISE, fall = HazardAudio.FALL, filtered = filtered,
}))
