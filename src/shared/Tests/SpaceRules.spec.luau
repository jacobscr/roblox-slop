--!strict
-- Rules of the Starsea without services: flown way, ring races, medals and their pay, comet dust, Luma, kiosks, marks.
local Shared = script.Parent.Parent
local Flight = require(Shared.Config.Flight)
local Shards = require(Shared.Config.Shards)
local SpaceZones = require(Shared.Config.SpaceZones)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local WorldEvents = require(Shared.Config.WorldEvents)
local SpaceRules = require(Shared.Logic.SpaceRules)

local V = Vector3.new
local STEP = 0.1
local HIDDEN = WorldEvents.hidden.luck

type Flown = { counts: { [string]: number }, events: { SpaceRules.RaceEvent }, run: SpaceRules.Run?, at: number }

-- Flies straight from point to point like SpaceService sees it and collects what happens.
local function fly(points: { Vector3 }, speed: number, rocket: number, closed: { [string]: number }, start: number): Flown
	local flown: Flown = { counts = {}, events = {}, run = nil, at = start }
	local position = points[1]
	local index = 2
	while points[index] do
		local left = speed * STEP
		local before = position
		while points[index] and left > 0 do
			local way = points[index] - position
			if way.Magnitude <= left then
				left -= way.Magnitude
				position = points[index]
				index += 1
			else
				position += way.Unit * left
				left = 0
			end
		end
		local from = { at = flown.at, position = before }
		flown.at += STEP
		local events
		flown.run, events =
			SpaceRules.raceStep(flown.run, rocket, from, { at = flown.at, position = position }, SpaceRules.ringSlack, closed)
		for _, event in events do
			flown.counts[event.kind] = (flown.counts[event.kind] or 0) + 1
			table.insert(flown.events, event)
		end
	end
	return flown
end

return function(t: any)
	-- Way
	local distance, share = SpaceRules.segment(V(0, 0, 0), V(10, 0, 0), V(4, 3, 0))
	t.near(distance, 3, 1e-4, "distance to a way")
	t.near(share, 0.4, 1e-4, "share of a way")
	distance, share = SpaceRules.segment(V(1, 1, 1), V(1, 1, 1), V(1, 1, 4))
	t.near(distance, 3, 1e-4, "a way without length is a point")
	t.eq(share, 1, "share of a point")
	t.near((SpaceRules.segment(V(0, 0, 0), V(10, 0, 0), V(14, 3, 0))), 5, 1e-4, "behind the end of a way")

	local trail: { SpaceRules.Sample } = {}
	t.eq(SpaceRules.trailDistance(trail, V(0, 0, 0)), math.huge, "no way, no distance")
	for index = 0, 60 do
		SpaceRules.addSample(trail, index * STEP, V(index * 40, 0, 0))
	end
	t.near(SpaceRules.trailDistance(trail, V(2380, 5, 0)), 5, 1e-3, "between two samples counts")
	t.ok(SpaceRules.trailDistance(trail, V(0, 0, 0)) > 1500, "the old way is forgotten")
	t.ok(#trail <= SpaceRules.trailTime / STEP + 3, "the way stays short")

	-- Races
	for _, course in SpaceRules.courses.list do
		local race, rings = course.race, course.rings
		local id = race.id
		t.eq(#rings, race.rings, id .. " rings")
		local round = table.clone(rings)
		table.insert(round, rings[1])
		for rocket = race.minRocket, #SpaceZones.rockets - 1 do
			local speed = SpaceZones.rockets[rocket + 1].cruise
			local closed: { [string]: number } = {}
			local flown = fly(round, speed, rocket, closed, 100)
			t.eq(flown.counts.start, 1, `{id}/{rocket} starts once`)
			t.eq(flown.counts.ring, race.rings - 1, `{id}/{rocket} counts every ring`)
			t.eq(flown.counts.finish, 1, `{id}/{rocket} finishes`)
			local last = flown.events[#flown.events]
			t.eq(last.medal, 3, `{id}/{rocket} is gold at cruise speed`)
			local times = SpaceZones.raceTimes(race, rocket)
			t.ok((last.seconds or 0) > times.gold / 1.15 * 0.8, `{id}/{rocket} time is not too short`)
			t.ok((closed[id] or 0) > flown.at, `{id}/{rocket} sleeps after the finish`)

			local slow = fly(round, speed / 1.8, rocket, {}, 100)
			t.eq(slow.events[#slow.events].medal, 1, `{id}/{rocket} is bronze when slow`)
		end

		-- Leaving out a ring never finishes.
		local short = table.clone(round)
		table.remove(short, 3)
		local speed = SpaceZones.rockets[race.minRocket + 1].cruise
		local missed = fly(short, speed, race.minRocket, {}, 100)
		t.eq(missed.counts.finish, nil, id .. " needs every ring")
		t.eq(missed.counts.start, 2, id .. " starts again at the first ring")

		-- A rocket that is too small sees no race.
		if race.minRocket > 0 then
			t.eq(#fly(round, speed, race.minRocket - 1, {}, 100).events, 0, id .. " needs its rocket")
		end

		-- Giving up.
		local run: SpaceRules.Run? = nil
		local events
		local here = { at = 100, position = rings[1] }
		run, events = SpaceRules.raceStep(nil, race.minRocket, here, { at = 100.1, position = rings[1] }, 0, {})
		t.eq(events[1] and events[1].kind, "start", id .. " start")
		local far = V(0, 4000, 0)
		run, events = SpaceRules.raceStep(run, race.minRocket, { at = 9000, position = far }, { at = 9000.1, position = far }, 0, {})
		t.eq(events[1] and events[1].kind, "lost", id .. " ends by itself")
		t.eq(run, nil, id .. " is over")
	end

	-- Pay
	local reward = SpaceZones.races.rules.reward
	local record, base = SpaceRules.raceReward(nil, 10, 1, 90)
	t.eq(base, reward.bronze, "bronze is paid")
	record, base = SpaceRules.raceReward(record, 10, 3, 60)
	t.eq(base, reward.gold - reward.bronze, "a better medal pays the difference")
	record, base = SpaceRules.raceReward(record, 10, 3, 55)
	t.eq(base, 0, "a medal is paid once a day")
	record, base = SpaceRules.raceReward(record, 10, 0, 200)
	t.eq(base, 0, "no medal, no pay")
	t.eq(record.best, 55, "the best time stays")
	t.eq(record.medal, 3, "the medal stays")
	record, base = SpaceRules.raceReward(record, 11, 2, 70)
	t.eq(base, reward.silver, "a new day pays again")
	t.eq(record.best, 55, "the best time stays over days")
	t.eq(SpaceRules.medalName(3), "gold", "name of a medal")
	t.eq(SpaceRules.medalName(0), nil, "no medal has no name")
	t.eq(SpaceRules.clock(64.26), "1:04.3", "time of a race")
	t.eq(SpaceRules.clock(59.97), "1:00.0", "time is rounded before it is split")

	-- Comet
	local times = SpaceZones.tides.times
	local passes = 0
	for slot = 0, #SpaceZones.tides.list - 1 do
		local now = (3000000 + slot) * times.interval + times.offset + 30
		local pass = SpaceRules.cometPass(now)
		local comet, ahead = SpaceZones.cometAt(now)
		t.eq(pass ~= nil, comet ~= nil, "a pass has a comet")
		if pass and comet and ahead then
			passes += 1
			t.eq(SpaceRules.cometPass(now + 100), pass, "one pass, one number")
			t.ok(SpaceRules.inTail(comet - ahead * 100, now), "behind the comet is the tail")
			t.ok(not SpaceRules.inTail(comet + ahead * 100, now), "in front of it is none")
			t.ok(not SpaceRules.inTail(comet - ahead * 400, now), "the tail ends")
		end
	end
	t.eq(passes, 1, "one comet per round of tides")
	local dust = SpaceRules.newDust(1)
	dust.seconds = 10
	t.eq(SpaceRules.dustOwed(dust), math.floor(10 * SpaceZones.comet.dustPerSecond), "dust per second")
	dust.paid += SpaceRules.dustOwed(dust)
	t.eq(SpaceRules.dustOwed(dust), 0, "dust is paid once")
	dust.seconds = 9999
	t.eq(SpaceRules.dustOwed(dust) + dust.paid, SpaceZones.comet.dustMax, "dust has a limit")

	-- Luma
	local first, second = Treats.list[1], Treats.list[2]
	t.eq(SpaceRules.treatToFeed({}, nil), nil, "nothing to give")
	t.eq(SpaceRules.treatToFeed({ [first.id] = 0 }, first.id), nil, "an empty bag gives nothing")
	t.eq(SpaceRules.treatToFeed({ [first.id] = 1, [second.id] = 1 }, second.id), second.id, "the treat in use goes first")
	local cheap = if first.price <= second.price then first else second
	t.eq(SpaceRules.treatToFeed({ [first.id] = 1, [second.id] = 1 }, nil), cheap.id, "otherwise the cheapest")

	-- Luck: the hidden spots already add their part for the Lost Moon.
	for _, zone in SpaceZones.spots.list do
		for _, inShoal in { true, false } do
			for _, friend in { true, false } do
				local sum = SpaceRules.extraLuck(zone.id, inShoal, friend, HIDDEN) + (if zone.hidden then HIDDEN else 0)
				t.near(sum, SpaceZones.spotLuck(zone.id, inShoal, friend, HIDDEN), 1e-9, zone.id .. " luck does not stack")
				t.ok(sum <= math.max(HIDDEN, SpaceZones.shoals.luck, SpaceZones.whale.luck) + 1e-9, zone.id .. " luck limit")
			end
		end
	end
	t.eq(SpaceRules.extraLuck("meadow_pond", true, true, HIDDEN), 0, "no luck outside of the Starsea")

	-- Kiosks
	local station = SpaceZones.station
	t.eq((SpaceRules.kioskAt(station.position + V(0, 0, station.radius + station.dockRange - 1))), "station", "docking")
	t.eq((SpaceRules.kioskAt(station.position + V(0, 0, station.radius + station.dockRange + 1))), nil, "too far to dock")
	for _, buoy in SpaceRules.buoys do
		t.eq((SpaceRules.kioskAt(buoy.position + V(0, station.buoyRange - 1, 0))), "buoy", buoy.zone .. " buoy")
	end

	-- Marks
	local seen: { [string]: number } = {}
	for _, mark in SpaceRules.worldMarks() do
		seen[mark.tag] = (seen[mark.tag] or 0) + 1
		local at = SpaceZones.toRelative(mark.frame.Position)
		t.ok(at.Magnitude < SpaceZones.radius, mark.name .. " is inside of the Starsea")
		if mark.tag == Shards.numbers.tag or mark.tag == Shards.numbers.capsuleTag then
			for id, center in SpaceZones.planets :: any do
				t.ok((at - center).Magnitude > SpaceZones.globeRadius + 10, `{mark.name} is outside of {id}`)
			end
		end
	end
	t.eq(seen[Flight.tags.zone], #SpaceZones.list, "every zone has a mark")
	t.eq(seen[Flight.tags.gate], #SpaceZones.gates.list, "every gate has a mark")
	t.eq(seen[Shards.numbers.capsuleTag], #SpaceZones.capsulePoints, "every capsule has a mark")

	-- Texts of the UI
	for _, key in
		{
			"space.zone.found", "space.zone.locked", "space.tide.next", "space.tide.left", "space.tide.soon",
			"space.action.station", "space.action.buoy", "space.action.feed", "space.action.photo", "space.medal.gold",
			"space.medal.silver", "space.medal.bronze", "space.mark.shoal", "error.whaleFull", "error.noTreat",
		}
	do
		t.ok(Strings.texts[key] ~= nil, "text " .. key)
	end
end
