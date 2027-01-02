-- The dangers of Pink Dunes at their real places: heat, lava, shelters, sandstorm. Run with: python tools/server_plan.py hazard_dunes
-- (the meter, the suit and the storm itself: hazard_b)
local Hazards = require(Shared.Config.Hazards)
local A = Hazards.attributes
local O = Vector3.new(3000, 0, 0)
local function human() return me.Character and me.Character:FindFirstChildOfClass("Humanoid") end
local function alive() local h = human() return h ~= nil and h.Health > 0 end
local function exposure() return me:GetAttribute(A.exposure) or 0 end
local params = RaycastParams.new()
params.RespectCanCollide, params.IgnoreWater = true, true
local function stand(x, z, from)
	me:RequestStreamAroundAsync(O + Vector3.new(x, from - 10, z), 4)
	params.FilterDescendantsInstances = { me.Character }
	local hit = workspace:Raycast(O + Vector3.new(x, from, z), Vector3.new(0, -60, 0), params)
	local at = if hit then hit.Position + Vector3.new(0, 3.4, 0) else O + Vector3.new(x, from, z)
	debug("place", at)
	task.wait(0.8)
	return hit ~= nil
end
local function deathWithin(seconds)
	local cause, t0 = nil, os.clock()
	while os.clock() - t0 < seconds do
		cause = me:GetAttribute(A.diedOf)
		if cause then return cause, os.clock() - t0 end
		task.wait(0.1)
	end
	return nil, seconds
end
local function back()
	local stop = os.clock() + 15
	repeat task.wait(0.2) until (alive() and me:GetAttribute(A.diedOf) == nil) or os.clock() > stop
	task.wait(Hazards.graceAfterSpawn + 1)
end
debug("reset") debug("set", "tutorial", 6) debug("gear", "rocket", 1) debug("set", "site", "pompom_dunes")
debug("place", O + Vector3.new(6, 8, 62))
debug("sky", 120)
task.wait(Hazards.graceAfterSpawn + 2)

-- heat on the salt by day, and the two roofs
stand(70, 143, -10)
task.wait(6)
local hot = exposure()
check("D1 the salt is hot by day", hot > 0.3 and me:GetAttribute(A.danger) == "heat", { exposure = hot, danger = me:GetAttribute(A.danger) })
stand(40, 126, -18)
task.wait(4)
check("D2 the roof of the pier helps", exposure() < hot - 0.2 and alive(), { exposure = exposure(), at = tostring(me.Character:GetPivot().Position - O) })
stand(70, 143, -10)
task.wait(6)
hot = exposure()
stand(140, 160, -14)
task.wait(4)
check("D3 the engine room is cool", exposure() < hot - 0.2 and alive(), { exposure = exposure(), at = tostring(me.Character:GetPivot().Position - O) })
stand(70, 143, -10)
local cause, seconds = deathWithin(30)
check("D4 too long in the heat kills", cause == "heat", { cause = cause, seconds = seconds })
back()
stand(-108, -128, 110)
cause, seconds = deathWithin(25)
check("D5 so does the crest", cause == "heat", { cause = cause, seconds = seconds })
back()

-- lava in the cleft
stand(183, 2, 30)
cause, seconds = deathWithin(8)
check("D6 lava kills", cause == "lava", { cause = cause, seconds = seconds, at = tostring(me.Character:GetPivot().Position - O) })
back()

-- at night the salt is safe
debug("sky", 700)
task.wait(1)
stand(70, 143, -10)
task.wait(8)
check("D7 no heat at night", exposure() < 0.05, { exposure = exposure() })

-- the storm: in the open, in the caves and the houses
debug("sky", 120)
stand(-110, 88, 30) -- more than spawnSafe away from the landing
debug("storm", 1)
task.wait(12)
local open = exposure()
check("D8 the storm reaches the village way", open > 0.15 and me:GetAttribute(A.danger) == "sandstorm", { exposure = open, danger = me:GetAttribute(A.danger) })
for name, at in { hum_hall = { -60, -130, 24 }, geode = { 100, -104, 6 }, engine_room = { 140, 160, -14 }, pier = { 40, 126, -18 } } do
	local was = exposure()
	stand(at[1], at[2], at[3])
	task.wait(3)
	check("D9 shelter in the storm: " .. name, me:GetAttribute(A.danger) == "shelter" and exposure() <= was, { exposure = exposure(), was = was, danger = me:GetAttribute(A.danger), at = tostring(me.Character:GetPivot().Position - O) })
end
