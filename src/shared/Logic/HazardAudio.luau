--!strict
-- What danger sounds like: storms, no air, lava, heat and cold, a hull under strain. Pure; HazardSoundController plays it.
-- Volumes as in Config/Sounds: 1 = reference loudness.

local HazardAudio = {}

HazardAudio.RISE, HazardAudio.FALL = 1.2, 1.5
HazardAudio.OPEN, HazardAudio.SHELTERED = 14000, 420 -- lowpass of a storm: outside, under a roof
HazardAudio.SECOND_HORN = 10 -- seconds before the storm

type Layer = { sound: string, volume: number, speed: number? }
-- Every storm is made of different things: sand, electricity, snow.
HazardAudio.storms = {
	sandstorm = { { sound = "air.strong", volume = 0.55 }, { sound = "sand.slide", volume = 0.3 }, { sound = "air.desert", volume = 0.25 } },
	static_storm = { { sound = "storm.static", volume = 0.45 }, { sound = "air.hollow", volume = 0.35 }, { sound = "air.strong", volume = 0.2, speed = 0.8 } },
	blizzard = { { sound = "air.strong", volume = 0.6, speed = 1.35 }, { sound = "storm.keen", volume = 0.3 } },
} :: { [string]: { Layer } }

export type Moment = {
	danger: string?, -- HazardController.View
	air: number,
	exposure: number,
	strain: number?,
	storm: string?, -- id
	phase: string?, -- "calm", "warning", "active"
	nextIn: number, -- seconds until the storm
	warn: number, -- length of the warning
	flying: boolean,
}
export type Mix = {
	layers: { [string]: { volume: number, speed: number } },
	cutoff: number, -- of the storm layers
	hush: number, -- share of the place that is still heard, 0..1
	beat: number?, -- seconds between two heartbeats
	bubbles: number?, -- seconds between two gushes of bubbles
	creak: number?, -- seconds between two groans of the hull
}

local function mapped(from: number, to: number, share: number): number
	return from + (to - from) * math.clamp(share, 0, 1)
end

function HazardAudio.mix(now: Moment): Mix
	local layers: { [string]: { volume: number, speed: number } } = {}
	local cutoff, hush = HazardAudio.OPEN, 1
	local underwater = now.danger == "water"

	local storm = now.storm and HazardAudio.storms[now.storm]
	local strength = 0
	if storm and now.phase == "active" then
		strength = 1
	elseif storm and now.phase == "warning" then
		strength = mapped(0.05, 0.4, 1 - now.nextIn / math.max(now.warn, 0.1)) -- a wall of noise that comes closer
		cutoff = mapped(300, 1800, 1 - now.nextIn / math.max(now.warn, 0.1))
	end
	if storm and strength > 0 then
		if underwater or now.danger == "shelter" then
			cutoff = math.min(cutoff, HazardAudio.SHELTERED)
		end
		local outside = if underwater then 0.4 elseif now.danger == "shelter" then 0.5 elseif now.flying then 0.6 else 1
		for _, layer in storm do
			layers[layer.sound] = { volume = layer.volume * strength * outside, speed = layer.speed or 1 }
		end
		hush = mapped(1, 0.35, strength)
	end

	local bubbles, beat, creak = nil :: number?, nil :: number?, nil :: number?
	if underwater then
		layers["water.under"] = { volume = 0.4, speed = 1 }
		hush = 0.12
		bubbles = mapped(4, 1.3, 1 - now.air)
	elseif now.danger == "lava" then
		layers["fire.sear"] = { volume = 1, speed = 1 }
	end
	-- From half empty on the heart is heard, faster and faster.
	local need = (math.max(1 - now.air, now.exposure) - 0.5) / 0.5
	if need > 0 then
		beat = mapped(1.1, 0.42, need)
	end
	local strain = now.strain
	if strain and strain > 0.05 then
		layers["hull.stress"] = { volume = mapped(0.15, 0.6, strain), speed = mapped(0.85, 1.15, strain) }
		creak = mapped(3.5, 0.7, strain)
		if strain > 0.35 then
			layers["hull.alarm"] = { volume = mapped(0.2, 0.4, (strain - 0.35) / 0.65), speed = mapped(1, 1.5, (strain - 0.35) / 0.65) }
		end
	end
	return { layers = layers, cutoff = cutoff, hush = hush, beat = beat, bubbles = bubbles, creak = creak }
end

-- Layers that go through the lowpass of the storm.
HazardAudio.filtered = {} :: { [string]: boolean }
for _, storm in HazardAudio.storms do
	for _, layer in storm do
		HazardAudio.filtered[layer.sound] = true
	end
end

return table.freeze(HazardAudio)
