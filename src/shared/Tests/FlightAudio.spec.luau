--!strict
-- The rocket is never silent between getting in and getting out, and more thrust is always louder and brighter.
local Shared = script.Parent.Parent
local FlightAudio = require(Shared.Logic.FlightAudio)
local Sounds = require(Shared.Config.Sounds)

local function moment(state: string, speed: number, inSpace: boolean, boosting: boolean, tier: number): FlightAudio.Moment
	return { state = state, tier = tier, speed = speed, cruise = 60, boosting = boosting, inSpace = inSpace, covered = false, shake = 0 }
end

local function total(mix: FlightAudio.Mix): number
	local sum = 0
	for _, layer in mix.layers do
		sum += layer.volume ^ 2
	end
	return math.sqrt(sum)
end

return function(t: any)
	for name, sound in Sounds.loops do
		t.ok(sound.to - sound.from > 2 * sound.fade, name .. " is longer than its seam")
		if string.match(name, "^flight%.") then -- places need less, their own spec checks each use
			t.ok(10 ^ ((Sounds.REFERENCE - sound.lufs) / 20) <= Sounds.MAX_GAIN, name .. " can reach the reference loudness")
		end
	end
	for tier = 0, 3 do
		for _, state in { "Ascent", "SiteFlight", "EntryToSpace", "SpaceFlight", "Catching", "EntryToSite", "Autopilot", "Descent", "Landing" } do
			for _, inSpace in { false, true } do
				local mix = FlightAudio.mix(moment(state, 0, inSpace, false, tier))
				t.ok(total(mix) > 0.4, `{state} is never silent, tier {tier}`)
				-- Small speakers play nothing below about 200 Hz: the body has to carry the engine.
				t.ok(mix.layers["flight.body"].volume >= 0.25, `{state} can be heard on a phone`)
				for name, layer in mix.layers do
					t.ok(Sounds.loops[name] ~= nil, name .. " exists")
					t.ok(layer.volume >= 0 and layer.volume <= 1.6, `{name} stays in range`)
					t.ok(layer.speed > 0.5 and layer.speed < 1.8, `{name} has a sane pitch`)
				end
			end
		end
		for _, state in { "OnFoot", "Boarding", "Landed" } do
			t.eq(total(FlightAudio.mix(moment(state, 0, false, false, tier))), 0, state .. " spools down")
		end
		for _, inSpace in { false, true } do
			local state = if inSpace then "SpaceFlight" else "SiteFlight"
			local idle = FlightAudio.mix(moment(state, 0, inSpace, false, tier))
			local cruise = FlightAudio.mix(moment(state, 60, inSpace, false, tier))
			local boost = FlightAudio.mix(moment(state, 96, inSpace, true, tier))
			t.ok(total(idle) < total(cruise) and total(cruise) < total(boost), "louder with more thrust")
			t.ok(idle.cutoff < cruise.cutoff and cruise.cutoff < boost.cutoff, "brighter with more thrust")
		end
	end
	t.eq(FlightAudio.mix(moment("SpaceFlight", 60, true, false, 0)).layers["flight.air"].volume, 0, "no wind in space")
end
