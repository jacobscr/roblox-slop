-- Flies the First Loop ring by ring with the steering of a player.
debug("gear", "rocket", 1)
check("R0 space", toSpace())
local course = SpaceRules.courses.byId.race_first_loop
local rings = course.rings
warp(rings[1] + (rings[1] - rings[2]).Unit * 120, (rings[2] - rings[1]).Unit)
local began = os.clock()
local function flyTo(goal, reach, seconds)
	local limit = os.clock() + seconds
	local best = math.huge
	while os.clock() < limit do
		local at = here()
		local distance = (at - goal).Magnitude
		best = math.min(best, distance)
		if distance < reach then flight("setTouchSteer", Vector2.new(0, 0.001)) return true, best end
		local aim = flight("getAim")
		local way = aim:VectorToObjectSpace((goal - at).Unit)
		local yaw, pitch = math.atan2(way.X, -way.Z), math.asin(math.clamp(way.Y, -1, 1))
		local steer = Vector2.new(math.clamp(yaw * 2.5, -1, 1), math.clamp(pitch * 2.5, -1, 1))
		flight("setTouchSteer", if steer.Magnitude > 1 then steer.Unit else if steer.Magnitude < 0.001 then Vector2.new(0, 0.001) else steer)
		task.wait()
	end
	return false, best
end
local missed = 0
for index = 1, #rings + 1 do
	local good, best = flyTo(rings[(index - 1) % #rings + 1], 18, 14)
	if not good then missed += 1 table.insert(lines, `ring {index} missed by {math.round(best)}`) end
	if index == 2 then
		local race = space("getRace")
		check("R1 race runs", race and race.id == "race_first_loop", { passed = race and race.passed })
	end
	if index == 1 then began = os.clock() end
end
local seconds = os.clock() - began
flight("setTouchSteer", nil)
task.wait(2)
local record = debug("get").space.races.race_first_loop
check("R2 all rings", missed == 0, { missed = missed })
check("R3 finished with a medal", record ~= nil and (record.medal or 0) > 0, record or "no record")
check("R4 the clocks agree", record ~= nil and math.abs(record.best - seconds) < 1.5, { mine = seconds, server = record and record.best })
check("R5 race is over", space("getRace") == nil)
return table.concat(lines, '\n')
