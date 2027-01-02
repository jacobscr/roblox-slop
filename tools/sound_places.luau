-- A walk through a place as numbers for tools/sound_preview.py: what Logic/Soundscape asks for, 20 times a second. Prints JSON.
--   lune run tools/sound_places.luau meadow|dunes|glimmer|space
-- Add `list` to see which sounds play at every stop instead.
local process = require("@lune/process")
local serde = require("@lune/serde")
local modules = require("./lune_modules")

local config = modules.shared.Children.Config.Children
local Soundscape = modules.import(modules.shared.Children.Logic.Children.Soundscape)
local Scapes, Sounds = modules.import(config.Soundscape), modules.import(config.Sounds)

local STEP = 0.05
local Vector3, Random = modules.globals.Vector3, modules.globals.Random
local v3 = Vector3.new

-- name, seconds, scene, from, to, night, weather, motion
local WALKS = {
	meadow = {
		{ "village", 9, "pompom_meadow", v3(-10, 6, 70), v3(-40, 6, 60) },
		{ "river", 9, "pompom_meadow", v3(-80, 2, 60), v3(-106, -4, 60) },
		{ "tall grass", 5, "pompom_meadow", v3(60, 6, 100), v3(80, 6, 90), false, nil, "grass" },
		{ "forest", 9, "pompom_meadow", v3(-60, 30, -170), v3(-130, 36, -215) },
		{ "falls", 9, "pompom_meadow", v3(170, -18, -110), v3(200, -18, -140) },
		{ "spore cave", 10, "pompom_meadow", v3(-186, 21, 24), v3(-220, 22, -18) },
		{ "summit", 7, "pompom_meadow", v3(-214, 104, -18), v3(-226, 104, -18) },
		{ "lake at night", 9, "pompom_meadow", v3(150, -18, -20), v3(160, -18, 20), true },
		{ "bubble rain", 7, "pompom_meadow", v3(0, 6, 60), v3(10, 6, 40), false, "bubble_rain" },
	},
	dunes = {
		{ "open dunes", 9, "pompom_dunes", v3(-40, 20, -110), v3(-60, 24, -120) },
		{ "surfing", 7, "pompom_dunes", v3(-80, 90, -200), v3(-64, 20, -110), false, nil, "sand" },
		{ "dune organ", 10, "pompom_dunes", v3(-110, 50, -140), v3(-145, 50, -150) },
		{ "oasis", 8, "pompom_dunes", v3(20, 4, 10), v3(0, 0, 10) },
		{ "gorge", 9, "pompom_dunes", v3(165, -10, -30), v3(208, -15, 30) },
		{ "echo cave", 8, "pompom_dunes", v3(130, 18, 32), v3(160, 2, 44) },
		{ "salt lake", 8, "pompom_dunes", v3(90, -24, 200), v3(114, -24, 222) },
		{ "ember cleft", 8, "pompom_dunes", v3(240, 30, 60), v3(256, 24, 60) },
		{ "sandstorm", 9, "pompom_dunes", v3(-40, 20, -110), v3(-60, 24, -120), false, "sandstorm" },
	},
	glimmer = {
		{ "crystal hollow", 12, "glimmer_hollow", v3(0, 10, 0), v3(20, 10, 0) },
		{ "frost lake", 14, "glimmer_lake", v3(0, 10, 0), v3(20, 10, 0) },
		{ "aurora", 10, "glimmer_lake", v3(0, 10, 0), v3(20, 10, 0), true, "aurora" },
	},
	space = {
		{ "open space", 9, "starsea", v3(0, 0, 0), v3(100, 0, 0) },
		{ "nebula", 9, "starsea", v3(-900, 300, -2600), v3(-800, 300, -2600) },
		{ "comet trail", 9, "starsea", v3(300, 400, -700), v3(400, 400, -700) },
		{ "quiet deep", 12, "starsea", v3(300, -500, 3300), v3(400, -500, 3300) },
	},
}

local random = Random.new(5)
local frames, events, loops, time = {}, {}, {}, 0
local waiting = {}
for _, stop in assert(WALKS[process.args[1]], "which walk?") do
	local name, seconds, id, from, to, night, weather, motion = table.unpack(stop, 1, 8)
	local scene = table.clone(Scapes.scenes[id])
	scene.isReady = true
	local count = math.floor(seconds / STEP + 0.5)
	for index = 1, count do
		local mix = Soundscape.mix(scene, from + (to - from) * (index / count), { night = night == true, weather = weather })
		local layers = {}
		for sound, volume in mix.beds do
			layers[`bed/{sound}`] = { volume = volume, speed = 1 }
			loops[`bed/{sound}`] = Sounds.loops[sound]
		end
		for _, source in mix.points do
			layers[`point/{source.id}`] = { volume = source.volume, speed = source.speed }
			loops[`point/{source.id}`] = Sounds.loops[source.sound]
		end
		for _, bed in if motion then Scapes.motions[motion] else {} do
			layers[`motion/{bed.sound}`] = { volume = bed.volume, speed = 1.1 }
			loops[`motion/{bed.sound}`] = Sounds.loops[bed.sound]
		end
		if index == math.floor(count / 2) and process.args[2] == "list" then
			local parts = {}
			for layer, now in layers do
				table.insert(parts, string.format("%s %.2f", layer, now.volume))
			end
			table.sort(parts)
			print(`{name}: {table.concat(parts, ", ")} | echo {string.format("%.1f", mix.indoor)}`)
		end
		for _, entry in mix.calls do
			local call = entry.call
			waiting[call] = (waiting[call] or random:NextNumber(0.1, 0.5) * call.every.Max) - STEP * (if entry.weight > 0.15 then 1 else 0)
			if waiting[call] <= 0 then
				waiting[call] = random:NextNumber(call.every.Min, call.every.Max)
				local choices = Sounds.calls[call.sound]
				local sound = choices[random:NextInteger(1, #choices)]
				table.insert(events, {
					time = time, id = sound.id, speed = if call.speed then random:NextNumber(call.speed.Min, call.speed.Max) else 1,
					volume = call.volume * entry.weight * math.min(Sounds.MAX_GAIN, 10 ^ ((Sounds.REFERENCE - sound.lufs) / 20)),
				})
			end
		end
		table.insert(frames, { layers = layers })
		time += STEP
	end
end
if process.args[2] ~= "list" then
	print(serde.encode("json", {
		step = STEP, frames = frames, events = events, loops = loops, reference = Sounds.REFERENCE, maxGain = Sounds.MAX_GAIN, rise = 2, fall = 2,
	}))
end
