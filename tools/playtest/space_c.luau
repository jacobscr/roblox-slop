-- Catching in space: every zone, the locks, moving, shoals, tides, and one whole catch with the real client.
debug("set", "stats", { catches = 5, flees = 0, playtime = 0, sold = 0 })
debug("gear", "rocket", 0)
check("C0 space", toSpace())

-- The start rocket: open space and the harbour are free, farther zones are not.
local byId = Zones.byId
warp(inside(byId.space_orbit_pompom))
debug("next", "twinkip")
local f, b = play("space_orbit_pompom")
check("C1 orbit, start rocket", b.ok and f.ok and f.success ~= false, { begin = b.error, finish = f.error, bag = #debug("get").backpack })
check("C2 wrong zone", call("Catch.Begin", "space_harbour").error == "far")
warp(inside(byId.space_nebula))
local answer = call("Catch.Begin", "space_nebula")
check("C3 nebula locked", answer.ok == false and (answer.error == "far" or answer.error == "locked"), { error = answer.error })

debug("gear", "rocket", 3)
debug("gear", "backpack", 3)
task.wait(1)
for _, zone in Zones.list do
	warp(inside(zone))
	local spot = dev:Invoke("call", "State", "getSpot")
	local alien = nil
	for id, share in Zones.spots.byId[zone.id].weights do
		if alien == nil or share > Zones.spots.byId[zone.id].weights[alien] then alien = id end
	end
	debug("next", alien)
	local before = #debug("get").backpack
	local done, start = play(zone.id)
	local bag = debug("get").backpack
	check(`C4 {zone.id}`, start.ok and done.ok and #bag == before + 1 and bag[#bag].a == alien and spot == zone.id, { begin = start.error, finish = done.error, spot = spot, got = bag[#bag] and bag[#bag].a, want = alien })
end

-- Too fast, and flying away while a catch is open.
warp(Vector3.new(-300, 900, 600))
flight("setTouchSteer", Vector2.new(0, 0.02))
task.wait(2)
answer = call("Catch.Begin", "space_open")
check("C5 moving", answer.error == "far", { error = answer.error, speed = flight("getSpeed") })
flight("setTouchSteer", nil)
task.wait(3)
answer = call("Catch.Begin", "space_open")
check("C6 open space", answer.ok == true, { error = answer.error, speed = flight("getSpeed") })
flight("setTouchSteer", Vector2.new(0, 0.02))
task.wait(2)
flight("setTouchSteer", nil)
local after = call("Catch.Finish", answer.token, {})
check("C7 leash", after.error == "expired", { error = after.error })
return table.concat(lines, '\n')
