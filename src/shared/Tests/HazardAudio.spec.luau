--!strict
-- The sound of danger: every storm has one, a roof muffles it, less air sounds like more hurry. No audio is played.

local Shared = script.Parent.Parent
local Hazards = require(Shared.Config.Hazards)
local Sounds = require(Shared.Config.Sounds)
local HazardAudio = require(Shared.Logic.HazardAudio)

return function(t: any)
	local function mix(changes: { [string]: any }): HazardAudio.Mix
		local moment: any = { air = 1, exposure = 0, nextIn = 0, warn = Hazards.warn, flying = false }
		for key, value in changes do
			moment[key] = value
		end
		local result = HazardAudio.mix(moment)
		for name, layer in result.layers do
			local sound = (Sounds.loops :: any)[name]
			t.ok(sound ~= nil, `loop {name} exists`)
			t.ok(layer.volume >= 0 and layer.volume * 10 ^ ((Sounds.REFERENCE - sound.lufs) / 20) <= Sounds.MAX_GAIN, `{name} can get that loud`)
		end
		return result
	end
	local function loud(now: HazardAudio.Mix): number
		local sum = 0
		for _, layer in now.layers do
			sum += layer.volume ^ 2
		end
		return math.sqrt(sum)
	end

	local calm = mix({})
	t.ok(next(calm.layers) == nil and calm.hush == 1 and calm.beat == nil and calm.bubbles == nil and calm.creak == nil, "peace is silent")

	for _, def in Hazards.storms.list do
		t.ok(HazardAudio.storms[def.id] ~= nil, `{def.id} has a sound`)
		local function at(phase: string, nextIn: number, danger: string?): HazardAudio.Mix
			return mix({ storm = def.id, phase = phase, nextIn = nextIn, danger = danger })
		end
		t.eq(loud(at("calm", 200)), 0, "nothing long before")
		local far, near, here, roof = at("warning", 30), at("warning", 2), at("active", 500, def.id), at("active", 500, "shelter")
		t.ok(loud(far) > 0 and loud(far) < loud(near) and loud(near) < loud(here), `{def.id} comes closer`)
		t.ok(loud(here) > 0.5 and loud(here) < 1, `{def.id} is loud, but not painful`)
		t.ok(loud(roof) < 0.7 * loud(here) and roof.cutoff < 600 and here.cutoff > 5000, `{def.id} is dull under a roof`)
		t.ok(here.hush < 0.5, "the birds are gone")
	end

	t.eq(mix({ danger = "water", air = 0.9 }).beat, nil, "a short dive is no drama")
	local last = math.huge
	for air = 0.45, 0, -0.05 do
		local now = mix({ danger = "water", air = air })
		t.ok(now.beat ~= nil and now.beat < last, "the heart beats faster with less air")
		last = now.beat or 0
	end
	t.ok((mix({ danger = "water", air = 0.1 }).bubbles :: number) < (mix({ danger = "water", air = 1 }).bubbles :: number), "more bubbles")
	t.ok(mix({ danger = "heat", exposure = 0.9 }).beat ~= nil, "heat too")
	t.ok(mix({ danger = "lava" }).layers["fire.sear"] ~= nil, "lava sears")
	t.eq(mix({ strain = 0 }).creak, nil, "a ship that fits is quiet")
	t.ok(mix({ strain = 0.2 }).layers["hull.alarm"] == nil and mix({ strain = 0.5 }).layers["hull.alarm"] ~= nil, "first it groans, then the alarm")
	t.ok((mix({ strain = 1 }).creak :: number) < (mix({ strain = 0.2 }).creak :: number), "groans more often")
end
