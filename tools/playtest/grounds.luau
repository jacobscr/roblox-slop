-- The large catch grounds, docs/integration/fanggruende.md, section 4. Every round needs its own playtest (290 s each):
--   python tools/server_plan.py grounds:begin1 grounds:begin2 grounds:begin3 grounds:catch1 grounds:catch2 grounds:catch3 grounds:catch4 grounds:rules grounds:traces grounds:fresh grounds:client
-- begin1..3 = a throw into every ground from the middle and from the edge; catch1..4 = a whole catch in every ground, a quarter each.
local Grounds = require(Shared.Config.Grounds)
local GroundMap = require(Shared.Logic.GroundMap)
local GroundScan = require(Shared.GroundScan)
local Sites = require(Shared.Config.Sites)
-- Pink Dunes: the same rounds with "dunes_" in front, as in grounds:dunes_begin1
local SITE = "pompom_meadow"
for index, name in ROUNDS do
	if string.sub(name, 1, 6) == "dunes_" then SITE, ROUNDS[index] = "pompom_dunes", string.sub(name, 7) end
end
local DUNES = SITE == "pompom_dunes"
local OX = if DUNES then 3000 else 0
local dev = RS:WaitForChild("DevClient", 10)
local function client(path, name, ...) return dev:Invoke("call", path, name, ...) end
local list, mistakes = GroundScan.site(workspace.World[SITE], SITE)
local third = { begin1 = 1, begin2 = 2, begin3 = 3 }
local part = { catch1 = 1, catch2 = 2, catch3 = 3, catch4 = 4 }

-- The ground or the water below a point, or nil. Only terrain, so that no roof or tree counts.
local terrain = RaycastParams.new()
terrain.FilterType = Enum.RaycastFilterType.Include
terrain.FilterDescendantsInstances = { workspace.Terrain }
terrain.IgnoreWater = false
local function floor(x, z, low, high)
	local hit = workspace:Raycast(Vector3.new(x, high, z), Vector3.new(0, low - high, 0), terrain)
	return hit and hit.Position
end
local function stand(at)
	me:RequestStreamAroundAsync(at, 3)
	debug("place", at + Vector3.new(0, 3.5, 0))
	task.wait(0.5)
end
-- The point of a ground that is farthest from its edge and belongs to no ground inside it (a bay in the lake).
local function middle(ground)
	local best, depth = nil, 0
	local y = (ground.minY + ground.maxY) / 2
	for x = ground.low.X, ground.high.X, 3 do
		for z = ground.low.Y, ground.high.Y, 3 do
			local d = GroundMap.depth(ground, x, z)
			if d > depth and GroundMap.at(list, Vector3.new(x, y, z)) == ground then best, depth = Vector2.new(x, z), d end
		end
	end
	return best, depth
end
local function inGround(ground)
	local at = middle(ground)
	me:RequestStreamAroundAsync(Vector3.new(at.X, ground.maxY, at.Y), 5)
	local y = floor(at.X, at.Y, ground.minY - 6, ground.maxY + Grounds.headroom)
	stand(y or Vector3.new(at.X, ground.minY, at.Y))
	return at, y ~= nil
end
local function throw(look)
	return call("Catch.Begin", Grounds.word, look or { 1, 0 })
end
local function stop(open)
	if open.token then
		call("Catch.Finish", open.token, {})
	end
end
local function whole(look)
	local open = throw(look)
	if not open.ok then
		return open, open
	end
	if open.quick then
		return finish(open, nil, "Catch.Quick"), open
	end
	return finish(open, perfectInputs(open.plan)), open
end
-- A place on dry land, at least `away` studs from every ground and from every single spot.
local function bare(away)
	local zones = debug("tagged", "CatchSpot")
	for radius = 0, 300, 20 do
		for degrees = 0, 330, 30 do
			local x, z = math.cos(math.rad(degrees)) * radius, math.sin(math.rad(degrees)) * radius
			local at = floor(x + OX, z, -60, 150)
			if at then
				local _, distance = GroundMap.nearest(list, at)
				local free = distance > away
				for _, zone in zones do
					free = free and (zone.position - at).Magnitude > 45
				end
				if free then return at end
			end
		end
	end
	return nil
end

debug("reset")
debug("set", "tutorial", 6)
experienced()
debug("gear", "pack", 5)
if DUNES then
	debug("gear", "rocket", 1)
	debug("set", "site", SITE)
	debug("place", Vector3.new(3006, 8, 62))
	task.wait(4)
end
check("G0 grounds read", #list >= 20 and #mistakes == 0, { count = #list, mistakes = table.concat(mistakes, "; ") })
check("G0 server knows the same", #debug("grounds") == #list, { server = #debug("grounds"), client = #list })

for _, group in ROUNDS do
	if third[group] then
		for index, ground in list do
			if index % 3 + 1 ~= third[group] then continue end
			local _, found = inGround(ground)
			local open = throw()
			-- a trace nearby draws the treat to itself, maybe into the next ground
			check(`G1 middle {ground.id}`, found and open.ok and (open.trace ~= nil or open.ground == ground.id and open.spot == ground.habitat), { ground = open.ground, habitat = open.spot, error = open.error, floor = found })
			if open.ok then
				check(`G1 treat lands {ground.id}`, open.trace ~= nil or floor(open.point.X, open.point.Z, ground.minY - 4, ground.maxY + Grounds.headroom) ~= nil)
			end
			stop(open)
			-- from outside, ten studs before the edge, where there is something to stand on
			local center = middle(ground)
			local tried = false
			for degrees = 0, 330, 30 do
				local way = Vector2.new(math.cos(math.rad(degrees)), math.sin(math.rad(degrees)))
				for t = 0, 200, 2 do
					local at = center + way * t
					if GroundMap.depth(ground, at.X, at.Y) < -10 then
						local y = floor(at.X, at.Y, ground.minY - 6, ground.maxY + 12)
						local aim = y and GroundMap.aim(list, y + Vector3.new(0, 3, 0), Vector3.new(-way.X, 0, -way.Y), Grounds.reach)
						if y and aim and aim.ground.id == ground.id and not aim.inside then
							tried = true
							stand(y)
							local far = throw({ -way.X, -way.Y })
							check(`G2 from the edge {ground.id}`, far.ok and (far.trace ~= nil or far.ground == ground.id), { ground = far.ground, error = far.error })
							stop(far)
						end
						break
					end
				end
				if tried then break end
			end
			if not tried then
				table.insert(lines, `SKIP G2 {ground.id}: no free place to stand in front of it, look by hand`)
			end
		end
	elseif part[group] then
		for index, ground in list do
			if index % 4 + 1 ~= part[group] then continue end
			inGround(ground)
			local result, open = whole()
			local caught = result.caught and result.caught.a
			local lives = false
			for _, id in Sites.spots.byId[open.spot or ground.habitat].pool do
				lives = lives or id == caught
			end
			check(`G3 catch {ground.id}`, result.ok and lives and (open.trace ~= nil or open.ground == ground.id), { alien = caught, error = result.error, fled = result.fled })
		end
	elseif group == "rules" then
		inGround(list[1])
		check("G4 habitat by name", call("Catch.Begin", list[1].habitat).error == "invalid")
		check("G4 no direction", call("Catch.Begin", Grounds.word).error == "invalid")
		check("G4 bad direction", throw({ "a", 1 }).error == "invalid" and throw({ 0 / 0, 1 }).error == "invalid")
		local at = bare(Grounds.reach + 6)
		check("G4 found bare land", at ~= nil)
		if at then
			stand(at)
			check("G4 nothing on bare land", throw().error == "noGround" and throw({ 0, 1 }).error == "noGround")
			check("G4 button shows the way", client("Controllers/GroundController", "getSeek") ~= nil and client("Controllers/SpotController", "getCurrent") == nil)
			check("G4 button does nothing", dev:Invoke("lure") == "Idle")
		end
		for _, spot in if DUNES then Sites.byId[SITE].spots else { "meadow_flowers" } do
			fresh(spot)
			experienced()
			local zone
			for _, one in debug("tagged", "CatchSpot", "SpotId") do if one.value == spot then zone = one end end
			if DUNES then debug("set", "site", SITE) me:RequestStreamAroundAsync(zone.position, 5) debug("place", zone.position + Vector3.new(0, 4, 0)) task.wait(0.8) end
			local result = play(spot)
			check(`G4 old spots stay {spot}`, result.ok, { error = result.error, alien = result.caught and result.caught.a })
		end
	elseif group == "traces" then
		local traces = client("Controllers/GroundController", "getTraces")
		check("G5 number", #traces >= Grounds.trace.min and #traces <= Grounds.trace.max, { count = #traces })
		for _, trace in traces do
			me:RequestStreamAroundAsync(trace.position, 3)
			local y = floor(trace.position.X, trace.position.Z, trace.position.Y - 8, trace.position.Y + 2)
			check(`G5 on the surface {trace.ground}`, y ~= nil and math.abs(y.Y - trace.position.Y) < 2, { off = y and y.Y - trace.position.Y })
		end
		inGround(list[1])
		local id = debug("trace")
		task.wait(0.8)
		local target
		for _, trace in client("Controllers/GroundController", "getTraces") do
			if trace.id == id then target = trace end
		end
		check("G6 appears", target ~= nil)
		if target then
			stand(target.position + Vector3.new(5, 0, 0))
			for turn = 1, Grounds.trace.catches do
				local result, open = whole({ -1, 0 })
				check(`G6 catch {turn} at the trace`, result.ok and open.trace == id, { trace = open.trace, error = result.error, wait = open.lureTime })
			end
			local after = throw({ -1, 0 })
			check("G6 used up", after.trace ~= id, { trace = after.trace })
			stop(after)
		end
	elseif group == "fresh" then
		inGround(list[1])
		for turn = 1, Grounds.fresh.catches + 1 do
			local result, open = whole()
			check(`G7 catch {turn}`, result.ok and open.fresh == (turn <= Grounds.fresh.catches), { fresh = open.fresh, error = result.error })
		end
	elseif group == "client" then
		inGround(list[1])
		task.wait(0.6)
		check("G8 habitat under the feet", client("Controllers/SpotController", "getCurrent") == list[1].habitat, { current = client("Controllers/SpotController", "getCurrent") })
		local odds = client("State", "getOdds", list[1].habitat)
		local sum = 0
		for _, chance in odds.aliens do sum += chance end
		check("G8 odds", math.abs(sum - 1) < 1e-6, { sum = sum })
		dev:Invoke("pilot", "perfect")
		dev:Invoke("log")
		local before = #debug("get").backpack
		dev:Invoke("lure")
		local t = os.clock()
		repeat task.wait(0.2) until (dev:Invoke("phase") == "Idle" and os.clock() - t > 2) or os.clock() - t > 40
		check("G8 whole catch with the real client", #debug("get").backpack == before + 1)
		table.insert(lines, dev:Invoke("log"))
		dev:Invoke("pilot", "off")
	end
end
