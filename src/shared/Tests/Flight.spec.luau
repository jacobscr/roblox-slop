--!strict
local Shared = script.Parent.Parent
local Flight = require(Shared.Config.Flight)
local Gear = require(Shared.Config.Gear)
local Sites = require(Shared.Config.Sites)
local FlightSim = require(Shared.Logic.FlightSim)

local DT = 1 / 60
local AHEAD = Vector3.new(0, 0, -1)

local function input(x: number, y: number, go: boolean, boost: boolean?, brake: boolean?): FlightSim.Input
	return { steer = Vector2.new(x, y), go = go, boost = boost == true, brake = brake == true }
end

local function fly(state: FlightSim.State, limits: FlightSim.Limits, what: FlightSim.Input, seconds: number)
	for _ = 1, math.round(seconds / DT) do
		FlightSim.step(state, limits, what, DT)
	end
end

return function(t: any)
	-- Config.
	t.ok(table.isfrozen(Flight) and table.isfrozen(Flight.rockets[1]), "config is frozen")
	t.eq(#Flight.rockets, #Gear.byId.rocket.tiers, "one entry per rocket of Config/Gear")
	for index, rocket in Flight.rockets do
		t.eq(rocket.tier, Gear.byId.rocket.tiers[index].tier, "tier " .. index)
		local before = Flight.rockets[index - 1]
		if before then
			t.ok(rocket.cruise > before.cruise and rocket.range > before.range, "better rocket is faster and flies farther")
			t.ok(rocket.turn > before.turn and rocket.siteCruise > before.siteCruise, "better rocket is more agile")
		end
	end
	t.ok(Flight.site.deck < Flight.site.exit and Flight.site.exit < Flight.site.entry.Y, "deck < exit < entry")
	t.ok(Flight.site.entry.Y < Flight.site.ceiling, "entry below the ceiling of the server")
	t.ok(Flight.entry.moveAfter >= Flight.entry.glow + Flight.entry.cover, "the ship is moved behind closed clouds")
	t.ok(Flight.entry.moveAfter >= Flight.entry.coverCalm, "also with less motion")
	t.ok(Flight.landing.settleSide <= Flight.landing.reach and Flight.landing.offer <= Flight.landing.reach, "offers are granted")
	t.ok(Flight.space.gateRearm < Flight.space.gateExit, "a ship that leaves a gate may use it again at once")
	for _, site in Sites.list do
		t.ok(site.rocketTier <= #Flight.rockets - 1, site.id .. " has a rocket")
	end
	-- Only while the space design is there: both files have to tell the same story.
	local other = Shared.Config:FindFirstChild("SpaceZones")
	if other then
		local zones = (require :: any)(other)
		t.eq(zones.center, Flight.space.center, "same centre as SpaceZones")
		t.eq(zones.radius, Flight.space.radius, "same radius as SpaceZones")
		t.eq(zones.siteId, Flight.space.siteId, "same site id as SpaceZones")
		t.eq(zones.open.id, Flight.space.openZone, "same open zone as SpaceZones")
		t.eq(zones.globeRadius, Flight.space.globeRadius, "same globe as SpaceZones")
		t.near((zones.toWorld(zones.planets.pompom) - Flight.space.rangeFrom).Magnitude, 0, 0.01, "range starts at Pompom")
		for index, rocket in Flight.rockets do
			t.eq(rocket.cruise, zones.rockets[index].cruise, "cruise of rocket " .. index)
			t.eq(rocket.boost, zones.rockets[index].boost, "boost of rocket " .. index)
			t.eq(rocket.range, zones.rockets[index].range, "range of rocket " .. index)
		end
		for _, gate in zones.gates.list do
			local out = (FlightSim.gateExit(zones.toWorld(gate.position), gate.radius))
			t.ok((out - zones.toWorld(gate.position)).Magnitude > gate.radius + Flight.space.gateRearm, gate.siteId .. " exit is outside")
			t.ok((out - Flight.space.rangeFrom).Magnitude < FlightSim.rocket(gate.minRocket).range, gate.siteId .. " exit is in range")
		end
	end

	-- Angles and orientation agree.
	for _, look in { AHEAD, Vector3.new(1, 0, 0), Vector3.new(-1, 0.4, 0.3), Vector3.new(0.2, -0.6, 1) } do
		local state = FlightSim.newState(look)
		t.near((FlightSim.look(state) - look.Unit).Magnitude, 0, 1e-4, "look and back")
		t.near((FlightSim.orientation(state).LookVector - look.Unit).Magnitude, 0, 1e-4, "orientation has the same front")
	end
	t.near(FlightSim.newState(Vector3.zero).yaw, 0, 1e-9, "no direction is harmless")
	t.ok(FlightSim.newState(Vector3.yAxis).pitch <= Flight.handling.maxPitch, "straight up is clamped")

	-- Speed, brake, boost.
	for level = 0, #Flight.rockets - 1 do
		for _, inSpace in { true, false } do
			local limits = FlightSim.limits(level, inSpace)
			local state = FlightSim.newState(AHEAD)
			fly(state, limits, input(0, 0, true), 6)
			t.near(state.velocity.Magnitude, limits.cruise, limits.cruise * 0.02, "reaches cruise speed")
			t.near((state.velocity.Unit - AHEAD).Magnitude, 0, 1e-3, "flies straight")
			fly(state, limits, input(0, 0, true, true), Flight.handling.boostTime * 0.95)
			t.ok(state.velocity.Magnitude > limits.cruise * 1.2, "boost is felt")
			t.ok(state.velocity.Magnitude <= FlightSim.topSpeed(level, inSpace), "never faster than the server believes")
			local before = state.velocity.Magnitude
			fly(state, limits, input(0, 0, false), 1)
			t.ok(state.velocity.Magnitude > before * 0.25, "glides on when nothing is pressed")
			fly(state, limits, input(0, 0, false), 8)
			t.eq(state.velocity, Vector3.zero, "stops without input")
			fly(state, limits, input(0, 0, true), 3)
			fly(state, limits, input(0, 0, false, false, true), 4)
			t.eq(state.velocity, Vector3.zero, "the brake stops it sooner")
		end
	end
	local limits = FlightSim.limits(0, true)
	local state = FlightSim.newState(AHEAD)
	fly(state, limits, input(0, 0, false, true), Flight.handling.boostTime + 0.1)
	t.ok(not state.boosting and state.energy < Flight.handling.boostRestart, "a full boost ends")
	t.ok(state.velocity.Magnitude > limits.cruise * 0.9, "without boost it flies on")
	fly(state, limits, input(0, 0, false), Flight.handling.boostRefill + 0.1)
	t.near(state.energy, 1, 1e-6, "boost refills")
	fly(state, limits, input(0, 0, true, true, true), 1)
	t.eq(state.velocity, Vector3.zero, "brake wins over everything")
	t.near(FlightSim.limits(0, true, 99).cruise, limits.cruise * Flight.handling.speedMultMax, 1e-6, "tide is capped")
	t.eq(FlightSim.limits(0, false, 1.2).cruise, FlightSim.limits(0, false).cruise, "tides stop at the clouds")

	-- Steering and auto-level.
	state = FlightSim.newState(AHEAD)
	fly(state, limits, input(1, 0, true), 0.5)
	t.ok(FlightSim.look(state).X > 0.2, "stick right turns right")
	t.ok(state.roll < 0 and math.abs(state.roll) <= Flight.handling.bank + 1e-6, "banks into the turn")
	fly(state, limits, input(0, 1, true), 5)
	t.near(state.pitch, Flight.handling.maxPitch, 1e-3, "nose up has a limit")
	t.ok(state.velocity.Y > 0, "stick up climbs")
	fly(state, limits, input(0, 0, false), 4)
	t.eq(state.pitch, 0, "nose returns to level")
	t.near(state.roll, 0, 1e-3, "wings return to level")
	fly(state, limits, input(1, 0, true), 60)
	t.ok(state.yaw >= -math.pi and state.yaw <= math.pi, "yaw stays small")
	t.eq(FlightSim.autoLevel(-0.1, 1, 1), 0, "auto-level does not overshoot")
	t.near(FlightSim.autoLevel(-0.5, 0.1, 1), -0.4, 1e-9, "auto-level step")
	t.eq(FlightSim.cleanSteer(Vector2.new(0.05, 0)), Vector2.zero, "dead zone")
	t.near(FlightSim.cleanSteer(Vector2.new(5, 0)).Magnitude, 1, 1e-6, "steer is capped")
	t.eq(FlightSim.cleanSteer(Vector2.new(0 / 0, 0)), Vector2.zero, "broken steer is ignored")

	-- Same way at 30 and 120 frames per second.
	local slow, fast = FlightSim.newState(AHEAD), FlightSim.newState(AHEAD)
	local slowPlace, fastPlace = Vector3.zero, Vector3.zero
	for _ = 1, 90 do
		FlightSim.step(slow, limits, input(0.3, 0.2, true), 1 / 30)
		slowPlace += slow.velocity / 30
	end
	for _ = 1, 360 do
		FlightSim.step(fast, limits, input(0.3, 0.2, true), 1 / 120)
		fastPlace += fast.velocity / 120
	end
	t.ok((slowPlace - fastPlace).Magnitude < 12, "frame rate hardly matters")

	-- Bumps.
	local fastAhead = AHEAD * 90
	local after, bumped = FlightSim.softBounce(fastAhead, fastAhead * 0.97)
	t.ok(not bumped and after == fastAhead, "small losses are no bump")
	after, bumped = FlightSim.softBounce(fastAhead, Vector3.zero)
	t.ok(bumped and after.Z > 0 and after.Magnitude < 90 * 0.5, "a wall sends the ship back softly")
	after, bumped = FlightSim.softBounce(fastAhead, Vector3.new(0 / 0, 0, 0))
	t.ok(not bumped, "broken physics is ignored")

	-- Bounds.
	local soft, strength = FlightSim.softBounds(Vector3.new(50, 0, 0), Vector3.new(100, 0, 0), 200, 300, 40)
	t.ok(soft == Vector3.new(50, 0, 0) and strength == 0, "free inside")
	soft, strength = FlightSim.softBounds(Vector3.new(50, 0, 20), Vector3.new(300, 0, 0), 200, 300, 40)
	t.ok(soft.X <= -39 and strength == 1, "nothing gets past the hard border")
	t.near(soft.Z, 20, 1e-6, "sliding along the border is free")
	soft = (FlightSim.softBounds(Vector3.new(-50, 0, 0), Vector3.new(280, 0, 0), 200, 300, 0))
	t.eq(soft.X, -50, "flying home is never slowed")
	soft = (FlightSim.keepOut(Vector3.new(-50, 0, 0), Vector3.new(100, 0, 0), 100, 50, 10))
	t.ok(soft.X >= 9.9, "ball is closed")
	soft = (FlightSim.keepOut(Vector3.zero, Vector3.zero, 100, 50, 10))
	t.ok(soft.Y > 0, "even its middle has a way out")

	for level = 0, #Flight.rockets - 1 do
		-- Full boost straight away from Pompom for a minute: the reach of the rocket holds.
		local place = Flight.space.rangeFrom + Vector3.new(800, 0, 0)
		local ship = FlightSim.newState(Vector3.new(1, 0, 0.1))
		local own = FlightSim.limits(level, true, 1.2)
		for _ = 1, 60 * 60 do
			ship.energy = 1
			FlightSim.step(ship, own, input(0, 0, true, true), DT)
			ship.velocity = (FlightSim.spaceBounds(ship.velocity, place, level))
			place += ship.velocity * DT
		end
		t.ok((place - Flight.space.rangeFrom).Magnitude <= FlightSim.rocket(level).range + 1, "range of rocket " .. level)
		t.ok((place - Flight.space.center).Magnitude <= Flight.space.radius + 1, "edge of space, rocket " .. level)
	end
	local place = Vector3.new(0, 200, 0)
	local ship = FlightSim.newState(Vector3.new(1, 0, 0))
	for _ = 1, 60 * 30 do
		ship.energy = 1
		FlightSim.step(ship, FlightSim.limits(3, false), input(0, 0, true, true), DT)
		ship.velocity = (FlightSim.siteBounds(ship.velocity, place, nil))
		place += ship.velocity * DT
	end
	t.ok(place.X < Flight.site.hard and FlightSim.insideSite(place, Vector3.zero), "dome holds")
	place = Vector3.new(0, 900, 0)
	for _ = 1, 60 * 20 do
		place += (FlightSim.siteBounds(Vector3.new(0, -Flight.launch.descend, 0), place, 680)) * DT
	end
	t.ok(place.Y >= 679, "a closed deck carries the ship")

	-- Zones.
	local function zone(id: string, x: number, radius: number, minRocket: number, priority: number, inner: number): FlightSim.Zone
		return { id = id, position = Vector3.new(x, 0, 0), radius = radius, inner = inner, minRocket = minRocket, priority = priority }
	end
	local zones = { zone("big", 0, 500, 0, 0, 100), zone("small", 200, 60, 2, 0, 0), zone("shoal", 300, 40, 0, 1, 0) }
	local function pick(x: number, level: number): (string?, boolean, boolean)
		return FlightSim.pickZone(Vector3.new(x, 0, 0), level, zones)
	end
	t.eq((pick(400, 0)), "big", "in a zone")
	t.eq((pick(200, 2)), "small", "the smaller zone wins")
	t.eq(select(2, pick(200, 1)), true, "locked for a small rocket")
	t.eq(select(2, pick(200, 2)), false, "open for the right rocket")
	t.eq((pick(300, 0)), "shoal", "a SpaceSpot wins")
	t.eq((pick(900, 0)), nil, "open space has no zone")
	t.eq((pick(50, 0)), nil, "inside the planet is no zone")
	t.eq(select(3, pick(50, 0)), true, "and it is blocked")

	-- Gates.
	local gate = Flight.space.planets[1] + Vector3.new(580, 0, 0)
	local exit, out = FlightSim.gateExit(gate, 60)
	t.near((out - Vector3.new(1, 0, 0)).Magnitude, 0, 1e-4, "out means away from the planet")
	t.ok((exit - gate).Magnitude > 60 + Flight.space.gateRearm, "outside the ring")
	t.ok(FlightSim.nearGate(gate, gate, 60) and not FlightSim.nearGate(exit + out * 400, gate, 60), "gate distance")

	-- Clouds.
	for _, calm in { true, false } do
		local cover = FlightSim.coverTime(calm)
		t.eq(FlightSim.entryLook(0, nil, calm).cloud, 0, "starts clear")
		t.ok(not FlightSim.entryLook(cover * 0.9, nil, calm).covered, "not covered too early")
		local held = FlightSim.entryLook(60, nil, calm)
		t.ok(held.covered and held.cloud == 1 and not held.finished, "holds as long as nobody opens it")
		local early = FlightSim.entryLook(cover, 0, calm)
		t.eq(early.cloud, 1, "opened too early: it closes first")
		t.ok(FlightSim.entryLook(cover + Flight.entry.open, 0, calm).finished, "then it opens")
		t.eq(FlightSim.entryLook(60, 10, calm).cloud, 0, "clear in the end")
	end
	t.eq(FlightSim.entryLook(0.3, nil, true).shake, 0, "calm never shakes")
	t.ok(FlightSim.coverTime(false) + Flight.entry.open <= 1.6, "about one and a half seconds")

	-- Auto-Land from everywhere.
	local pad = Vector3.new(40, 14, -120)
	for _, from in {
		Vector3.new(0, 900, 0),
		Vector3.new(0, 560, 0),
		Vector3.new(-380, 20, 380),
		Vector3.new(60, 18, -110),
		Vector3.new(48, 30, -118),
		pad + Vector3.new(0, 60, 0),
		pad,
	} do
		local at, ready, seconds = from, false, 0
		while not ready and seconds < Flight.landing.stuckAfter do
			local velocity
			velocity, ready = FlightSim.autoLand(at, pad, 0)
			t.ok(velocity.Magnitude <= FlightSim.topSpeed(0, false), "landing speed is believed")
			at += velocity * DT
			seconds += DT
		end
		t.ok(ready and (at - pad).Magnitude <= Flight.landing.touch * 1.5, `lands from {tostring(from)} in {seconds} s`)
	end
	t.ok(FlightSim.settles(pad + Vector3.new(3, 8, 0), pad, 2), "a slow ship above the pad settles")
	t.ok(not FlightSim.settles(pad + Vector3.new(3, 8, 0), pad, 60), "a fast one does not")
	t.ok(not FlightSim.settles(pad + Vector3.new(40, 8, 0), pad, 2), "nor one beside it")

	-- What the server believes.
	local top = FlightSim.topSpeed(0, true)
	local credit, good = 0, true
	for _ = 1, 100 do
		good, credit = FlightSim.checkMove(credit, top * 0.2, 0.2, top)
		t.ok(good, "top speed is fine")
	end
	good, credit = FlightSim.checkMove(credit, top * 2, 0.2, top)
	t.ok(good, "two seconds of lag arrive at once")
	good = (FlightSim.checkMove(credit, 3000, 0.2, top))
	t.ok(not good, "a jump is refused")
	good = (FlightSim.checkMove(0, 0 / 0, 0.2, top))
	t.ok(not good, "NaN is refused")
	credit = top * Flight.check.burst
	local refused = false
	for _ = 1, 200 do
		good, credit = FlightSim.checkMove(credit, top * 3 * 0.2, 0.2, top)
		refused = refused or not good
	end
	t.ok(refused, "three times the speed is noticed")
	t.ok(not FlightSim.isFinite(Vector3.new(0 / 0, 0, 0)) and not FlightSim.isFinite(Vector3.new(math.huge, 0, 0)), "not finite")
	t.ok(FlightSim.isFinite(Flight.space.center), "finite")
	t.ok(FlightSim.insideSpace(Flight.space.center) and not FlightSim.insideSpace(Vector3.zero), "regions are apart")
	t.ok(FlightSim.insideSite(Flight.site.entry, Vector3.zero), "entry point is inside the site")
	t.ok(FlightSim.nearPad(pad, pad) and not FlightSim.nearPad(pad + Vector3.new(200, 0, 0), pad), "pad distance")
end
