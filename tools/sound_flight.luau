-- A flight as numbers for tools/sound_preview.py: what Logic/FlightAudio asks for, 20 times a second. Prints JSON.
--   lune run tools/sound_flight.luau [tier]
local process = require("@lune/process")
local serde = require("@lune/serde")
local modules = require("./lune_modules")

local shared = modules.shared
local FlightAudio = modules.import(shared.Children.Logic.Children.FlightAudio)
local Sounds = modules.import(shared.Children.Config.Children.Sounds)
local Flight = modules.import(shared.Children.Config.Children.Flight)

local tier = tonumber(process.args[1] or "0")
local rocket = Flight.rockets[tier + 1]
local STEP = 0.05

-- seconds, state, share of the cruise speed, in space, boost, covered, shake
local LEGS = {
	{ 1, "Boarding", 0, false },
	{ 2.5, "Ascent", 0.6, false },
	{ 7, "SiteFlight", 1, false },
	{ 3, "SiteFlight", rocket.siteBoost, false, true },
	{ 5, "SiteFlight", 1, false },
	{ 3, "SiteFlight", 0, false },
	{ 3, "Ascent", 2, false },
	{ 1, "EntryToSpace", 1, false, false, false, 1 },
	{ 1.5, "EntryToSpace", 0.6, true, false, true, 0.6 },
	{ 8, "SpaceFlight", 1, true },
	{ 3, "SpaceFlight", rocket.boost, true, true },
	{ 5, "SpaceFlight", 1, true },
	{ 6, "Catching", 0, true },
	{ 4, "SpaceFlight", 1, true },
	{ 1, "EntryToSite", 1, true, false, false, 1 },
	{ 1.5, "EntryToSite", 0.5, false, false, true, 0.6 },
	{ 4, "Descent", 1, false },
	{ 6, "Landing", 0.5, false },
	{ 3, "Landed", 0, false },
}

local frames, events = {}, {}
local time, share, wasBoosting = 0, 0, false
local function event(cue, volume)
	table.insert(events, { time = time, cue = cue, volume = volume or 1 })
end
for _, leg in LEGS do
	local seconds, state, wanted, inSpace, boosting, covered, shake = table.unpack(leg, 1, 7)
	local cruise = if inSpace then rocket.cruise else rocket.siteCruise
	if state == "Ascent" and wanted < 1 then
		event("travel.launch")
	elseif state == "Landed" then
		event("travel.land")
		event("flight.touch")
		event("flight.vent")
	elseif (state == "EntryToSpace" or state == "EntryToSite") and not covered then
		event("travel.launch", 0.7)
	elseif state == "SiteFlight" or (state == "SpaceFlight" and not boosting) then
		event("flight.puff", if inSpace then 1 else 0.6)
	end
	for _ = 1, math.floor(seconds / STEP + 0.5) do
		share += (wanted - share) * (1 - math.exp(-rocket.accel * STEP))
		local mix = FlightAudio.mix({
			state = state, tier = tier, speed = share * cruise, cruise = cruise, boosting = boosting == true,
			inSpace = inSpace, covered = covered == true, shake = shake or 0,
		})
		if (boosting == true) ~= wasBoosting then
			wasBoosting = boosting == true
			event(if wasBoosting then "flight.boost" else "flight.boostOff")
			if wasBoosting then
				event("flight.creak")
			end
		end
		table.insert(frames, { layers = mix.layers, cutoff = mix.cutoff })
		time += STEP
	end
end
print(serde.encode("json", {
	step = STEP, frames = frames, events = events, loops = Sounds.loops, reference = Sounds.REFERENCE, maxGain = Sounds.MAX_GAIN,
	rise = FlightAudio.RISE, fall = FlightAudio.FALL, filtered = { "flight.core", "flight.body", "flight.burn" },
}))
