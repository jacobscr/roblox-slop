--!strict
-- Which places sound like what, and the data of Config/Soundscape and Config/Sounds. No audio is played.

local Shared = script.Parent.Parent
local Scapes = require(Shared.Config.Soundscape)
local Sites = require(Shared.Config.Sites)
local Sounds = require(Shared.Config.Sounds)
local Playlist = require(Shared.Logic.Playlist)
local Soundscape = require(Shared.Logic.Soundscape)

local v3 = Vector3.new

return function(t: any)
	local loops, calls = Sounds.loops :: any, Sounds.calls :: any
	local meadow: Scapes.Scene = Scapes.scenes.pompom_meadow :: any

	local function mix(id: string, x: number, y: number, z: number, night: boolean?, weather: string?): Soundscape.Mix
		local scene: any = table.clone((Scapes.scenes :: any)[id])
		scene.isReady = true -- also test what is not built yet
		return Soundscape.mix(scene, v3(x, y, z), { night = night == true, weather = weather })
	end
	local function total(now: Soundscape.Mix): number
		local sum = 0
		for _, volume in now.beds do
			sum += volume * volume
		end
		for _, source in now.points do
			sum += source.volume * source.volume
		end
		return math.sqrt(sum)
	end
	local function loudest(now: Soundscape.Mix): string
		return if now.points[1] then now.points[1].id else "nothing"
	end

	-- Data
	for name, sound in loops do
		t.ok(sound.to - sound.from > 2 * sound.fade, `{name}: room for its seam`)
		local gain = 10 ^ ((Sounds.REFERENCE - sound.lufs) / 20)
		t.ok(gain <= 20, `{name}: not hopelessly quiet`)
	end
	local function checkBeds(beds: { Scapes.Bed }, where: string)
		for _, bed in beds do
			local sound = loops[bed.sound]
			t.ok(sound ~= nil, `{where}: loop {bed.sound} exists`)
			t.ok(sound ~= nil and bed.volume * 10 ^ ((Sounds.REFERENCE - sound.lufs) / 20) <= Sounds.MAX_GAIN, `{where}: {bed.sound} can get that loud`)
		end
	end
	local function checkCalls(list: { Scapes.Call }, where: string)
		for _, call in list do
			t.ok(calls[call.sound] ~= nil, `{where}: call {call.sound} exists`)
			t.ok(call.every.Min >= 2 and call.far.Min >= 3, `{where}: {call.sound} is no machine gun and not in the ear`)
		end
	end
	for id, scene: Scapes.Scene in Scapes.scenes :: any do
		if id ~= "starsea" then
			t.ok(Sites.byId[id] ~= nil and Sites.byId[id].origin == scene.origin, `{id}: origin as in Sites`)
		end
		checkBeds(scene.beds, id)
		checkCalls(scene.calls, id)
		local seen: { [string]: boolean } = {}
		for _, zone in scene.zones do
			t.ok(not seen[zone.id], `{id}/{zone.id}: only once`)
			seen[zone.id] = true
			checkBeds(zone.beds, `{id}/{zone.id}`)
			checkCalls(zone.calls, `{id}/{zone.id}`)
			for _, spot in zone.spots do
				t.eq(Soundscape.zoneWeight(zone, spot.points[1]), 1, `{id}/{zone.id}: full in its middle`)
			end
		end
		for _, point in scene.points do
			t.ok(loops[point.sound] ~= nil and point.far > point.near, `{id}/{point.id}: sound and range`)
		end
		for _, night in { false, true } do
			t.ok(#Playlist.choices(id, night) > 0, `{id}: has music, night = {night}`)
		end
	end
	for name, beds in Scapes.motions :: any do
		checkBeds(beds, name)
	end

	-- Where am I
	t.eq(Soundscape.sceneAt(v3(20, 10, 20)), "pompom_meadow")
	t.eq(Soundscape.sceneAt(v3(2950, 40, -200)), "pompom_dunes")
	t.eq(Soundscape.sceneAt(v3(-600, 7100, 0)), "starsea")
	t.eq(Soundscape.sceneAt(v3(1500, 0, 1500)), nil)
	t.eq(Soundscape.nearest({ v3(0, 0, 0), v3(10, 0, 0) }, v3(4, 3, 0)), v3(4, 0, 0), "nearest place of a line")
	t.eq(Soundscape.nearest({ v3(0, 0, 0), v3(10, 0, 0) }, v3(40, 3, 0)), v3(10, 0, 0), "its end")

	-- Bubble Meadow: never silent on foot, never painful
	for x = -280, 280, 40 do
		for z = -280, 280, 40 do
			for _, y in { -25, 5, 50, 100 } do
				for _, night in { false, true } do
					local now = mix("pompom_meadow", x, y, z, night)
					local sum = total(now)
					t.ok(sum > 0.09 and sum < 1.3, `meadow {x} {y} {z} night {night}: {sum}`)
					t.ok(#now.points <= Scapes.MAX_POINTS, "not more points than allowed")
				end
			end
		end
	end
	local day, dark = mix("pompom_meadow", 0, 8, 60), mix("pompom_meadow", 0, 8, 60, true)
	t.ok((day.beds["life.birds"] or 0) > 0.1 and day.beds["life.crickets"] == nil, "birds by day")
	t.ok((dark.beds["life.crickets"] or 0) > 0.05 and dark.beds["life.birds"] == nil, "crickets at night")
	t.eq(loudest(mix("pompom_meadow", 205, -15, -140)), "fall_3", "the big fall at its foot")
	t.eq(loudest(mix("pompom_meadow", -105, 0, 60)), "river", "the river at its bank")
	t.ok(mix("pompom_meadow", 0, 8, 60, false, "bubble_rain").beds["water.bubbles"] ~= nil, "bubble rain is heard")
	t.ok((mix("pompom_meadow", -220, 105, -18).beds["air.strong"] or 0) > 0.05, "wind on the summit")
	-- Caves: inside an echo and no birds, on the meadow above none
	local cellar = mix("pompom_meadow", 16, -20, -66)
	t.eq(cellar.indoor, 1, "the root cellar echoes")
	t.ok((cellar.beds["life.birds"] or 0) < 0.03, "no birds below the ground")
	t.ok(mix("pompom_meadow", 16, 12, -66).indoor < 0.1, "no echo on the grass above it")
	t.ok(mix("pompom_meadow", 28, 24, 216).indoor < 0.1, "nor above the resin cellar")
	t.ok(total(mix("pompom_meadow", 0, 600, 0)) < 0.01, "high above it is silent")

	-- Pink Dunes as planned
	t.ok((mix("pompom_dunes", 0, 20, -100).beds["air.desert"] or 0) > 0.2, "wind over the sand")
	t.ok((mix("pompom_dunes", 205, -18, 40).beds["air.desert"] or 0) < 0.1, "but not down in the gorge")
	t.ok(mix("pompom_dunes", 205, -18, 40).indoor > 0.3, "where it echoes a little")
	t.eq(loudest(mix("pompom_dunes", -140, 60, -150)), "dune_organ", "the organ")
	t.ok(total(mix("pompom_dunes", 0, 20, -100, false, "sandstorm")) > 1.5 * total(mix("pompom_dunes", 0, 20, -100)), "a storm is loud")
	t.ok(total(mix("pompom_dunes", 114, -24, 222)) < total(mix("pompom_dunes", 0, 20, -100)), "the salt lake is quieter than the dunes")
	local closed = Soundscape.mix(Scapes.scenes.pompom_dunes :: any, v3(-140, 60, -150), { night = false })
	t.eq(#closed.points, 0, "nothing of the new map before it is built")

	t.ok(total(mix("starsea", 0, 0, 0)) > 0.1, "space is not silent")
	t.eq(meadow.isReady, nil, "the meadow is built")

	-- Music
	local list = Playlist.new(Random.new(7))
	local played, quiet, last = 0, 0, nil :: number?
	local left = 0
	for _ = 1, 20000 do
		local track = Playlist.step(list, 1, "pompom_meadow", false, left > 0)
		left -= 1
		if track then
			t.ok(track.id ~= last, "never twice in a row")
			last, left, played = track.id, 180, played + 1
		elseif left <= 0 then
			quiet += 1
		end
	end
	t.ok(played > 40 and quiet > 6000, `music comes and goes: {played} pieces, {quiet} seconds of silence`)
	list = Playlist.new(Random.new(7))
	while Playlist.step(list, 1, "pompom_meadow", false, false) == nil do
	end
	Playlist.step(list, 1, nil, false, true)
	t.eq(list.leaving, false, "goes on between two places")
	Playlist.step(list, 1, "starsea", false, true)
	t.eq(list.leaving, true, "fades out somewhere else")
end
