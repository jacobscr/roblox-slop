--!strict
-- What the own rocket sounds like at a moment: volumes and pitches of its layers. No instances in here, FlightSoundController
-- plays it, tools/sound_preview.py renders it to a file. Rule: between getting in and getting out it is never silent.

local Sounds = require(script.Parent.Parent.Config.Sounds)

export type Moment = {
	state: string, -- FlightController.FlightState
	tier: number,
	speed: number, -- studs per second
	cruise: number, -- top speed without boost, here
	boosting: boolean,
	inSpace: boolean,
	covered: boolean, -- inside the clouds
	shake: number, -- 0 to 1, from EntryFxController
}
export type Layer = { volume: number, speed: number }
export type Mix = { layers: { [string]: Layer }, cutoff: number } -- cutoff: lowpass of the engine in Hz

local FlightAudio = {}

-- Seconds until a layer has (nearly) followed. Engines rev up faster than they calm down.
FlightAudio.RISE, FlightAudio.FALL = 0.35, 0.9

-- How hard the engine works: 0 = idle, 1 = cruise, up to 1.6 with boost.
function FlightAudio.power(moment: Moment): number
	local share = if moment.cruise > 0 then math.clamp(moment.speed / moment.cruise, 0, 2) else 0
	local state = moment.state
	if state == "Ascent" then
		return math.max(1.05, share)
	elseif state == "Descent" then
		return 0.75
	elseif state == "Landing" then
		return 0.55 + 0.3 * math.min(1, share) -- it brakes with its engine
	elseif state == "EntryToSpace" or state == "EntryToSite" or state == "Autopilot" then
		return 0.9 + 0.5 * moment.shake
	elseif state == "Catching" then
		return 0
	end
	return if moment.boosting then math.max(1.3, share) else math.min(share, 1.15)
end

function FlightAudio.mix(moment: Moment): Mix
	local rocket = Sounds.rockets[math.clamp(moment.tier, 0, #Sounds.rockets - 1) + 1]
	local state = moment.state
	if state == "OnFoot" or state == "Boarding" or state == "Landed" then
		local quiet = { volume = 0, speed = rocket.pitch * 0.7 } -- spools down
		return {
			layers = {
				["flight.core"] = quiet, ["flight.body"] = quiet, ["flight.burn"] = quiet,
				["flight.air"] = quiet, ["flight.cabin"] = quiet, ["flight.tone"] = quiet,
			},
			cutoff = 400,
		}
	end
	local power = FlightAudio.power(moment)
	local work = math.min(power, 1)
	local extra = math.clamp((power - 1) / 0.6, 0, 1)
	local entry = state == "EntryToSpace" or state == "EntryToSite" or state == "Autopilot"
	local hull = if moment.inSpace then 0.72 else 1 -- no air outside: one hears it only through the hull
	local pitch = rocket.pitch * (0.82 + 0.18 * work + 0.16 * extra)
	local share = if moment.cruise > 0 then math.clamp(moment.speed / moment.cruise, 0, 1.7) else 0
	local air = if entry then 0.5 + 0.8 * moment.shake elseif moment.inSpace then 0 else 0.5 * share * share
	local cutoff = 420 + 1500 * work * work + 5200 * extra
	if moment.covered then
		cutoff = math.min(cutoff, 900) -- wrapped in cloud
		air *= 0.6
	elseif moment.inSpace then
		cutoff *= 0.7
	end
	return {
		layers = {
			["flight.core"] = { volume = (0.34 + 0.24 * work + 0.34 * extra) * rocket.core * hull, speed = pitch },
			["flight.body"] = { volume = (0.38 + 0.24 * work + 0.34 * extra) * hull, speed = pitch },
			["flight.burn"] = { volume = (if moment.boosting then 0.55 elseif entry then 0.3 else 0) * rocket.burn * hull, speed = 0.9 * rocket.pitch + 0.1 * power },
			["flight.air"] = { volume = math.min(air, 1.1), speed = 0.85 + 0.25 * math.min(share, 1.6) },
			["flight.cabin"] = { volume = if moment.inSpace then 0.5 else 0.12, speed = rocket.pitch },
			["flight.tone"] = { volume = if moment.inSpace then 0.16 else 0.035, speed = rocket.pitch * (0.9 + 0.1 * work) },
		},
		cutoff = cutoff,
	}
end

return FlightAudio
