--!strict
-- The busy world: scenes, critters, tram, rockets and movers. Only pure logic and data; what needs a running client
-- is in docs/integration/scenes-traffic.md, section 9.
local Shared = script.Parent.Parent
local Aliens = require(Shared.Config.Aliens)
local Critters = require(Shared.Config.Critters)
local Robots = require(Shared.Config.Robots)
local Scenes = require(Shared.Config.Scenes)
local Traffic = require(Shared.Config.Traffic)
local Choreo = require(Shared.Logic.Choreo)
local Flutter = require(Shared.Logic.Flutter)
local Route = require(Shared.Logic.Route)

local DISTRICTS = { "village", "fields", "lake", "forest", "hill", "falls" }
-- Same names as in client Util/CastBody; "" = nothing.
local WEARS = { "", "cone", "flower", "helmet", "cap", "drum", "horn", "brush", "ring", "lantern" }
-- Where the spot aliens sit. Nothing of this system may be closer than 10 studs.
local ANCHORS = {
	Vector3.new(-8, 0.4, 31), Vector3.new(56, -1.7, -14), Vector3.new(-120, 24, 212),
	Vector3.new(-174, 53, -76), Vector3.new(16, 113, -66), Vector3.new(205, -24, -204),
}
local CLEAR = 10

local function finite(value: number): boolean
	return value == value and math.abs(value) < 1e5
end

local function clearOf(position: Vector3): number
	local best = math.huge
	for _, anchor in ANCHORS do
		best = math.min(best, (position - anchor).Magnitude)
	end
	return best
end

return function(t: any)
	-- Route ---------------------------------------------------------------------------
	local square = Route.new({ Vector3.zero, Vector3.new(10, 0, 0), Vector3.new(10, 0, 10), Vector3.new(0, 0, 10) }, true)
	t.near(square.length, 40, 1e-6, "closed length")
	local place, direction = Route.at(square, 5, 1)
	t.near(place.X, 5, 1e-6, "halfway along the first side")
	t.near(direction.X, 1, 1e-6, "looks along the side")
	t.near((Route.at(square, 45, 1)).X, 5, 1e-6, "goes around")
	t.near(Route.nearest(square, Vector3.new(12, 3, 4)), 14, 1e-6, "nearest point")
	local straight = Route.new({ Vector3.zero, Vector3.new(0, 0, 8) }, false)
	t.near((Route.at(straight, 99)).Z, 8, 1e-6, "open ways end")
	for number = 1, 300 do
		local chance = Route.chance(number * 37 + 16800000, 23)
		t.ok(chance >= 0 and chance < 1, "chance 0..1")
	end

	-- Choreographies ---------------------------------------------------------------------
	local checked: { [string]: boolean } = {}
	local pose, after = Choreo.new(), Choreo.new()
	for _, scene in Scenes.list do
		for _, act in { scene.day or false, scene.night or false } :: { any } do
			if not act then
				continue
			end
			checked[act.move.kind] = true
			local fastest = 0
			local isFinite, isClear, bodiesFit = true, true, true
			local frame = CFrame.new(scene.at) * CFrame.Angles(0, math.rad(scene.yaw), 0)
			for step = 0, 240 do
				local time = 1800000000 + step * 0.41
				for index = 1, act.count do
					Choreo.pose(act.move, index, act.count, time, pose)
					Choreo.pose(act.move, index, act.count, time + 0.02, after)
					local far = math.sqrt((after.x - pose.x) ^ 2 + (after.z - pose.z) ^ 2 + (after.y - pose.y) ^ 2 + (after.floor - pose.floor) ^ 2)
					fastest = math.max(fastest, far / 0.02)
					isFinite = isFinite and finite(pose.x) and finite(pose.z) and finite(pose.y) and math.abs(pose.yaw) < 3.2 and finite(pose.pitch) and finite(pose.roll)
					bodiesFit = bodiesFit and pose.squash > 0.7 and pose.squash < 1.3
					local at = frame * Vector3.new(pose.x, pose.floor + pose.y, pose.z)
					isClear = isClear and clearOf(at) >= CLEAR
				end
			end
			t.ok(isFinite, `{scene.id}: numbers are finite`)
			t.ok(bodiesFit, `{scene.id}: squash stays gentle`)
			t.ok(isClear, `{scene.id}: keeps {CLEAR} studs from catch spots`)
			t.ok(fastest < 40, `{scene.id}: nobody jumps through space ({math.floor(fastest)} studs/s)`)
		end
	end
	for _, kind in Choreo.kinds do
		t.ok(checked[kind], `choreography {kind} is used`)
	end

	-- Scenes --------------------------------------------------------------------------------
	local perDistrict: { [string]: number } = {}
	local ids: { [string]: boolean } = {}
	for _, scene in Scenes.list do
		t.ok(not ids[scene.id], `{scene.id}: id is unique`)
		ids[scene.id] = true
		perDistrict[scene.district] = (perDistrict[scene.district] or 0) + 1
		t.ok(scene.day ~= nil or scene.night ~= nil, `{scene.id}: exists by day or night`)
		for _, act in { scene.day or false, scene.night or false } :: { any } do
			if not act then
				continue
			end
			t.ok(act.count >= 3 and act.count <= 7, `{scene.id}: 3 to 7 aliens`)
			for _, species in act.species do
				local def = Aliens.byId[species]
				t.ok(def ~= nil, `{scene.id}: {species} exists`)
				if def then
					t.eq(def.site, scene.site, `{scene.id}: {species} lives here`)
					t.ok(def.rarity == "common" or def.rarity == "uncommon", `{scene.id}: {species} is common or uncommon`)
				end
			end
			for _, wear in act.wear or {} do
				t.ok(table.find(WEARS, wear) ~= nil, `{scene.id}: wear {wear} exists`)
			end
		end
	end
	for _, district in DISTRICTS do
		t.ok((perDistrict[district] or 0) >= 4, `{district}: at least 4 scenes`)
	end
	t.ok(Scenes.numbers.maxCast <= 60, "never more than 60 scene aliens")

	-- Critters --------------------------------------------------------------------------------
	for index, zone in Critters.zones do
		t.ok(Critters.kinds[zone.kind] ~= nil, `critter zone {index}: known kind`)
		t.ok(Critters.density[zone.district] ~= nil, `critter zone {index}: known district`)
		t.ok(zone.count > 0 and zone.radius > 0, `critter zone {index}: not empty`)
	end
	for index = 1, 12 do
		t.ok(Flutter.home(7, index, 20).Magnitude <= 20.001, "creatures live inside their zone")
		local last = (Flutter.fish(100, index))
		for step = 1, 400 do
			local now = (Flutter.fish(100 + step / 60, index))
			t.ok((now - last).Magnitude < 1, "fish do not teleport")
			last = now
		end
	end

	-- Traffic ------------------------------------------------------------------------------------
	for siteId, site in Traffic.sites do
		local tram = site.tram
		if tram then
			local route = Route.new(tram.points, true)
			local stops: { number } = {}
			local served: { [string]: boolean } = {}
			for index, stop in tram.stops do
				stops[index] = Route.nearest(route, stop.at)
				served[stop.district] = true
				t.ok(((Route.at(route, stops[index])) - stop.at).Magnitude < 4, `{siteId}: {stop.name} lies on the loop`)
				t.ok(index == 1 or stops[index] > stops[index - 1], `{siteId}: stops ascend`)
			end
			for _, district in { "village", "lake", "falls", "forest" } do -- all DISTRICTS once the bridges of the loop stand
				t.ok(served[district], `{siteId}: tram stops in {district}`)
			end
			local plan = Route.timetable(route.length, stops, tram.speed, tram.ramp, tram.wait)
			local before, highest = (Route.ride(plan, 0)), 0
			for step = 1, math.floor(plan.period * 20) - 1 do
				local distance, speed = Route.ride(plan, step / 20)
				local moved = distance - before
				t.ok(moved >= -1e-6 and moved <= tram.speed / 20 + 1e-3, `{siteId}: tram moves smoothly`)
				highest = math.max(highest, speed)
				before = distance
			end
			t.near(before, stops[1] + route.length, 1, `{siteId}: one period is one round`)
			t.ok(highest <= tram.speed + 1e-6, `{siteId}: tram keeps its speed`)
		end
		local rockets = site.rockets
		if rockets then
			local plan = rockets.plan
			local walk = Route.new(rockets.way, true)
			for index = 17000000, 17000400 do
				local pause = Route.flightStart(plan, index + 1) - Route.flightStart(plan, index)
				t.ok(pause >= 60 and pause <= 150, `{siteId}: landings are 60 to 150 s apart ({pause})`)
				t.ok(
					Route.flightStart(plan, index) + plan.landing + plan.parked + plan.leaving <= (index + 1) * plan.slot,
					`{siteId}: a flight fits into its slot`
				)
				local begins, duration = Route.visit(plan, index, rockets.out)
				t.eq(Route.flight(plan, begins).phase, "parked", `{siteId}: guests get off at the ground`)
				t.eq(Route.flight(plan, begins + duration).phase, "parked", `{siteId}: guests get on at the ground`)
				t.ok(walk.length / (duration * 0.85) < 8, `{siteId}: guests never run`)
			end
			for _, crew in rockets.groups do
				t.ok(#crew >= 1, `{siteId}: nobody flies an empty rocket`)
				for _, look in crew do
					t.ok(Robots.kinds[look.kind] ~= nil, `{siteId}: the crew is robots`)
				end
			end
			for step = 0, 200 do
				t.ok(clearOf((Route.at(walk, walk.length * step / 200))) >= CLEAR, "guests keep away from catch spots")
			end
		end
		for _, mover in site.movers do
			t.eq((mover :: any).rider, nil, `{mover.id}: no alien on board`)
			local route = Route.new(mover.points, true)
			for index, point in mover.stops do
				t.ok(mover.points[point] ~= nil, `{mover.id}: stop {point} exists`)
				t.ok(index == 1 or point > mover.stops[index - 1], `{mover.id}: stops ascend`)
			end
			for step = 0, 200 do
				t.ok(clearOf((Route.at(route, route.length * step / 200))) >= CLEAR, `{mover.id}: keeps away from catch spots`)
			end
		end
	end
end
