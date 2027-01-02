-- The special places of Pink Dunes, each: where the figure stands, what the server says, a whole catch. python tools/server_plan.py spots_dunes
local Sites = require(Shared.Config.Sites)
-- A teleport is faster than the streaming: hold the figure until the floor is there.
local function hold(at)
	local character = me.Character or me.CharacterAdded:Wait()
	local root = character:WaitForChild("HumanoidRootPart", 10)
	if not root then return table.insert(lines, "no root " .. table.concat((function() local n = {} for _, c in character:GetChildren() do table.insert(n, c.Name) end return n end)(), ",") .. tostring(character.Parent)) end
	root.Anchored = true
	debug("place", at)
	task.wait(3.5)
	root.Anchored = false
end
debug("reset") debug("set", "tutorial", 6) experienced() debug("gear", "pack", 5) debug("gear", "rocket", 1)
debug("set", "site", "pompom_dunes") task.wait(1) hold(Vector3.new(3006, 8, 62))
for _, spot in Sites.byId.pompom_dunes.spots do
	local zone
	for _, one in debug("tagged", "CatchSpot", "SpotId") do if one.value == spot then zone = one end end
	hold(zone.position + Vector3.new(0, 4, 0)) -- the pivot of a zone lies on the ground, not in its middle
	task.wait(1.2)
	local off = me.Character:GetPivot().Position - zone.position
	local result = play(spot)
	check(spot, result.ok, { off = tostring(off), error = result.error, alien = result.caught and result.caught.a, fled = result.fled })
	task.wait(0.5)
end
