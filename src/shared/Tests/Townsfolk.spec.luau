--!strict
-- The people who walk around Bubble Meadow: their data, and the timetable that puts everybody at the same place.
local Shared = script.Parent.Parent
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Economy = require(Shared.Config.Economy)
local Residents = require(Shared.Config.Residents)
local Townsfolk = require(Shared.Config.Townsfolk)

local SQUARE = "0,0,0;60,0,0;60,0,60;0,0,60"
local DAWN = Conditions.cycleLength * 2000000 -- about the size of the real server clock

local function words(text: string): number
	local count = 0
	for _ in string.gmatch(text, "%S+") do
		count += 1
	end
	return count
end

local function gap(a: Vector3, b: Vector3): number
	return (a - b).Magnitude
end

return function(t: any)
	local n = Townsfolk.numbers

	-- People ------------------------------------------------------------------
	t.ok(table.isfrozen(n) and table.isfrozen(Townsfolk.list[1].lines), "townsfolk are frozen")
	t.eq(#Townsfolk.list, 9, "nine walkers")
	local names: { [string]: boolean } = {}
	for _, alien in Aliens.list do
		names[alien.name] = true
	end
	for _, resident in Residents.list do
		names[resident.name] = true
	end
	local ids: { [string]: boolean } = {}
	local props: { [string]: boolean } = {}
	local robots, sleepers = 0, 0
	for _, def in Townsfolk.list do
		t.ok(not ids[def.id] and Residents.byId[def.id] == nil, def.id .. " unique id")
		t.ok(not names[def.name], def.id .. " unique name")
		t.ok(not props[def.prop], def.id .. " has a prop of their own")
		ids[def.id], names[def.name], props[def.prop] = true, true, true
		t.ok(Townsfolk.byId[def.id] == def, def.id .. " lookup")
		t.ok((def.robot == nil) ~= (def.alien == nil), def.id .. " is either a robot or an alien")
		t.ok(def.start >= 0 and def.start < 1, def.id .. " start is a share of the loop")
		t.ok(#def.lines >= 3 and #def.lines <= 5, def.id .. " has three to five lines")
		for _, line in def.lines do
			t.ok(words(line) <= 12, `short enough: {line}`)
		end
		if def.robot then
			robots += 1
		end
		if def.sleeper then
			sleepers += 1
			t.ok(def.sleepLine ~= nil and words(def.sleepLine) <= 12, def.id .. " mumbles in their sleep")
		end
		local look = def.alien
		if look then
			t.ok(look.cute and look.body ~= "shard", def.id .. " is cute")
			t.ok(look.scale >= 1.5 and look.scale <= 4, def.id .. " height")
			for _, extra in look.extras do
				t.ok(table.find(Economy.lookExtras, extra) ~= nil, `{def.id} extra exists: {extra}`)
			end
			for _, alien in Aliens.list do
				t.ok(alien.look.primary ~= look.primary, `{def.id} does not look like {alien.id}`)
			end
		end
	end
	t.eq(robots, 3, "three robots")
	t.ok(sleepers >= 3 and sleepers <= 6, "about half of them sleep at night")

	-- Reading a route -----------------------------------------------------------
	local stops = Townsfolk.parse("1,2,3; -4.5,0,6 ;7,8,9;", "wave:6;;water:8:-90")
	t.eq(#stops, 3, "a semicolon at the end is no point")
	t.ok(gap(stops[2].position, Vector3.new(-4.5, 0, 6)) < 1e-4, "spaces and signs")
	t.ok(stops[1].act == "wave" and stops[1].seconds == 6 and stops[1].yaw == nil, "act with seconds")
	t.ok(stops[2].act == nil and stops[2].seconds == 0, "an empty act is a corner")
	t.ok(stops[3].act == "water", "act with a direction")
	t.near(stops[3].yaw or 0, -math.pi / 2, 1e-6, "yaw in radians")
	local odd = Townsfolk.parse(SQUARE, "dance;fight:9;nap:9999;look:-3")
	t.eq(odd[1].seconds, n.defaultSeconds, "default seconds")
	t.ok(odd[2].act == nil and odd[2].seconds == 0, "unknown act: they walk on")
	t.eq(odd[3].seconds, n.maxSeconds, "seconds are capped")
	t.eq(odd[4].seconds, 0, "no negative seconds")
	t.eq(#Townsfolk.parse(SQUARE, nil), 4, "works without acts")
	for _, broken in { "", "1,2", "1,2,3;oops;4,5,6", "nan,0,0;1,1,1", "1,2,inf;1,1,1" } do
		t.eq(#Townsfolk.parse(broken, "wave:5"), 0, `broken points give nothing: "{broken}"`)
	end
	t.eq(Townsfolk.plan({}, false, 0), nil, "no points, no route")
	t.eq(Townsfolk.plan(Townsfolk.parse("1,2,3", nil), false, 0), nil, "one point is no route")
	t.eq(Townsfolk.plan(Townsfolk.parse("1,2,3;1,2,3", "wave:5"), false, 0), nil, "no way to walk")

	-- The loop -------------------------------------------------------------------
	local loop = Townsfolk.plan(Townsfolk.parse(SQUARE, ";wave:5;;dance:10:90"), false, 0)
	assert(loop, "the square is a route")
	t.near(loop.duration, 240 / n.speed + 15, 1e-6, "loop = way and pauses")
	local base = loop.duration * 1000000
	local half = Townsfolk.sample(loop, base + 5)
	t.ok(half.moving and half.act == nil, "on the way after 5 s")
	t.near(gap(half.position, Vector3.new(n.speed * 5, 0, 0)), 0, 0.01, "at 6 studs per second")
	t.near(gap(CFrame.Angles(0, half.yaw, 0).LookVector, Vector3.xAxis), 0, 1e-3, "looks ahead")
	local pause = Townsfolk.sample(loop, base + 12)
	t.ok(not pause.moving and pause.act == "wave" and pause.stop == 2, "stops at the second point")
	t.near(pause.actTime, 2, 1e-3, "knows since when")
	t.near(gap(pause.position, Vector3.new(60, 0, 0)), 0, 1e-3, "stands at the point")
	t.ok(Townsfolk.sample(loop, base + 16).moving, "and goes on")
	local dance = Townsfolk.sample(loop, base + 40)
	t.ok(dance.act == "dance" and math.abs(dance.yaw - math.pi / 2) < 1e-6, "a stop can have its own direction")
	t.near(gap(Townsfolk.sample(loop, base + 20 + loop.duration).position, Townsfolk.sample(loop, base + 20).position), 0, 1e-2, "closed loop")
	local shifted = Townsfolk.plan(Townsfolk.parse(SQUARE, ";wave:5;;dance:10:90"), false, 0.5)
	assert(shifted, "the shifted square is a route")
	t.near(gap(Townsfolk.sample(shifted, base).position, Townsfolk.sample(loop, base + loop.duration / 2).position), 0, 1e-2, "start moves them along the loop")
	local twice = Townsfolk.plan(Townsfolk.parse("0,0,0;0,0,0;30,0,0", "wave:2;dance:3"), false, 0)
	assert(twice, "a point may be listed twice")
	for second = 0, 20 do
		local position = Townsfolk.sample(twice, second).position
		t.ok(position == position, "no division by zero")
	end

	-- Day and night ----------------------------------------------------------------
	t.ok(not Townsfolk.isNight(DAWN) and not Townsfolk.isNight(DAWN + Conditions.dayLength - 1), "day")
	t.ok(Townsfolk.isNight(DAWN + Conditions.dayLength) and Townsfolk.isNight(DAWN - 1), "night")
	local sleepy = Townsfolk.plan(Townsfolk.parse(SQUARE, "wave:5;;nap:10"), true, 0.4)
	assert(sleepy, "the sleeper has a route")
	local home = sleepy.laps * sleepy.duration
	t.ok(home >= Conditions.dayLength and home <= Conditions.cycleLength - n.minNight, "home soon after dusk")
	local bed = Vector3.new(60, 0, 60)
	for _, at in { home, Conditions.cycleLength - 1 } do
		local night = Townsfolk.sample(sleepy, DAWN + at)
		t.ok(night.act == "nap" and not night.moving, "in bed")
		t.near(gap(night.position, bed), 0, 1e-3, "at the nap stop")
	end
	t.ok(Townsfolk.sample(sleepy, DAWN + 3).moving, "up at dawn")
	t.ok(Townsfolk.sample(sleepy, DAWN + Conditions.dayLength / 2).act ~= "nap", "busy at noon")
	local awake = Townsfolk.plan(Townsfolk.parse(SQUARE, "wave:5;;nap:10"), false, 0)
	t.ok(awake ~= nil and awake.laps == 0, "the others never go to bed")
	local noBed = Townsfolk.plan(Townsfolk.parse(SQUARE, "wave:5"), true, 0)
	t.ok(noBed ~= nil and noBed.laps == 0, "no bed on the route, no night")
	local long = Townsfolk.plan(Townsfolk.parse("0,0,0;1350,0,0", "nap:10"), true, 0)
	t.ok(long ~= nil and long.laps == 1, "a long loop goes home early")
	local endless = Townsfolk.plan(Townsfolk.parse("0,0,0;3000,0,0", "nap:10"), true, 0)
	t.ok(endless ~= nil and endless.laps == 0, "a loop longer than the day has no bed")

	-- Nobody ever jumps, not even at dusk, at dawn or at the end of a loop.
	for name, route in { loop = loop, sleepy = sleepy } do
		local step = 0.25
		local last = Townsfolk.sample(route, DAWN - 5).position
		local fastest = 0
		for index = 1, (2 * Conditions.cycleLength + 10) / step do
			local position = Townsfolk.sample(route, DAWN - 5 + index * step).position
			fastest = math.max(fastest, gap(position, last) / step)
			last = position
		end
		t.ok(fastest > n.speed * 0.9 and fastest <= n.speed + 0.05, `{name} walks at a steady speed: {fastest}`)
	end

	-- Late after a chat ---------------------------------------------------------------
	local lag = 0
	for _ = 1, 50 do
		lag = Townsfolk.nextLag(lag, 0.1, true)
	end
	t.near(lag, 5, 1e-6, "five seconds of chat are five seconds late")
	t.near(Townsfolk.nextLag(5, 1, false), 5 - (n.catchUp - 1), 1e-6, "catches up at 1.8 times the speed")
	t.eq(Townsfolk.nextLag(0.1, 1, false), 0, "and is never early")
	t.ok(n.hideRange > n.showRange and n.leaveRange > n.noticeRange, "ranges do not flicker")
end
