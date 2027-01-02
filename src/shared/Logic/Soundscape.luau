--!strict
-- From "where am I, when, in which weather" to "what is how loud". Pure; data: Config/Soundscape, player: SoundscapeController.

local Scapes = require(script.Parent.Parent.Config.Soundscape)

local Soundscape = {}

local BLEND = 30 -- studs of Bed.above and Bed.below
local SKY = 250 -- studs over Scene.top until the ground is silent
local CAVE_FLATNESS = 2 -- heights count double in a cave: the meadow above its roof must not echo
local QUIET = 0.004

export type Moment = { night: boolean, weather: string? }
export type Source = { id: string, sound: string, volume: number, speed: number, position: Vector3 } -- position: local to the site
export type Waiting = { call: Scapes.Call, weight: number }
export type Mix = {
	beds: { [string]: number },
	points: { Source }, -- loudest first, never more than MAX_POINTS
	calls: { Waiting },
	indoor: number, -- 0 under the sky, 1 deep in a cave
}

-- Id of the scene at a place in the world, nil where nothing is.
function Soundscape.sceneAt(position: Vector3): string?
	if position.Y > Scapes.SPACE_HEIGHT then
		return "starsea"
	end
	for id, scene: Scapes.Scene in Scapes.scenes :: any do
		local away = position - scene.origin
		if id ~= "starsea" and math.sqrt(away.X ^ 2 + away.Z ^ 2) < scene.reach then
			return id
		end
	end
	return nil
end

-- The nearest place on a line of points.
function Soundscape.nearest(points: { Vector3 }, position: Vector3): Vector3
	local best, bestDistance = points[1], (points[1] - position).Magnitude
	for index = 2, #points do
		local from, along = points[index - 1], points[index] - points[index - 1]
		local share = math.clamp((position - from):Dot(along) / math.max(along:Dot(along), 0.001), 0, 1)
		local place = from + along * share
		local distance = (place - position).Magnitude
		if distance < bestDistance then
			best, bestDistance = place, distance
		end
	end
	return best
end

-- 1 inside, 0 farther away than the feather.
function Soundscape.zoneWeight(zone: Scapes.Zone, position: Vector3): number
	local weight = 0
	for _, spot in zone.spots do
		local away = position - Soundscape.nearest(spot.points, position)
		if zone.indoor >= 1 then
			away = Vector3.new(away.X, away.Y * CAVE_FLATNESS, away.Z)
		end
		weight = math.max(weight, 1 - math.max(0, away.Magnitude - spot.radius) / zone.feather)
	end
	return weight
end

local function fits(when: string?, weather: string?, moment: Moment): boolean
	return (when == nil or (when == "night") == moment.night) and (weather == nil or weather == moment.weather)
end

local function bedVolume(bed: Scapes.Bed, height: number, moment: Moment): number
	if not fits(bed.when, bed.weather, moment) then
		return 0
	end
	local volume = bed.volume
	if bed.above then
		volume *= math.clamp((height - bed.above) / BLEND + 0.5, 0, 1)
	end
	if bed.below then
		volume *= math.clamp((bed.below - height) / BLEND + 0.5, 0, 1)
	end
	return volume
end

-- position: local to the origin of the site.
function Soundscape.mix(scene: Scapes.Scene, position: Vector3, moment: Moment): Mix
	local height = position.Y
	local open = math.clamp(1 - (height - scene.top) / SKY, 0, 1) -- how much of the ground is heard up here
	local energy: { [string]: number } = {} -- the same sound from two zones adds up like noise does, not like numbers
	local calls: { Waiting } = {}

	local function add(beds: { Scapes.Bed }, own: { Scapes.Call }, weight: number)
		if weight <= 0 then
			return
		end
		for _, bed in beds do
			local volume = bedVolume(bed, height, moment) * weight
			if volume > QUIET then
				energy[bed.sound] = (energy[bed.sound] or 0) + volume * volume
			end
		end
		for _, call in own do
			if fits(call.when, call.weather, moment) then
				table.insert(calls, { call = call, weight = weight })
			end
		end
	end

	local zones = if scene.isReady == false then {} else scene.zones
	local indoor, cave, shelter = 0, 0, 1
	local weights: { number } = {}
	for index, zone in zones do
		local weight = Soundscape.zoneWeight(zone, position)
		weights[index] = weight
		indoor = math.max(indoor, weight * zone.indoor)
		shelter *= 1 - weight * (1 - zone.keep)
		if zone.indoor >= 1 then
			cave = math.max(cave, weight)
		end
	end
	add(scene.beds, scene.calls, open * shelter)
	for index, zone in zones do
		-- What stands on the roof of a cave is not heard inside.
		add(zone.beds, zone.calls, open * weights[index] * (if zone.indoor >= 1 then 1 else 1 - cave * (1 - Scapes.INDOOR_LEAK)))
	end

	local points: { Source } = {}
	for _, point in if scene.isReady == false then {} else scene.points do
		if fits(point.when, nil, moment) then
			local place = Soundscape.nearest(point.points, position)
			local share = math.clamp(1 - ((place - position).Magnitude - point.near) / (point.far - point.near), 0, 1)
			local volume = point.volume * share * share * (if point.inside then 1 else 1 - cave * (1 - Scapes.INDOOR_LEAK))
			if volume > QUIET then
				table.insert(points, { id = point.id, sound = point.sound, volume = volume, speed = point.speed or 1, position = place })
			end
		end
	end
	table.sort(points, function(a: Source, b: Source)
		return a.volume > b.volume
	end)
	for index = #points, Scapes.MAX_POINTS + 1, -1 do
		points[index] = nil
	end

	local beds: { [string]: number } = {}
	for sound, sum in energy do
		beds[sound] = math.sqrt(sum)
	end
	return { beds = beds, points = points, calls = calls, indoor = indoor }
end

return Soundscape
