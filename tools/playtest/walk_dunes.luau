-- Playtest, Server. Sends one dummy there and one back along every way of a place: python tools/walk.py dunes | hollow
-- Part 1 starts them, part 2 (the file again) reads the results. The ways come from tools/dunes4/relief.py and tools/hollow4/land.py (WAYS).
local HttpService = game:GetService("HttpService")
local running = _G.StarPalsWalk
if running then
	local open = 0
	for _, item in running do open += if item.done then 0 else 1 end
	return HttpService:JSONEncode({ open = open, results = running })
end
local O = Vector3.new(ORIGIN)
local results = {}
_G.StarPalsWalk = results
local template = game:GetService("Players"):CreateHumanoidModelFromDescriptionAsync(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
local groups = game:GetService("PhysicsService")
pcall(function() groups:RegisterCollisionGroup("Walkers") groups:CollisionGroupSetCollidable("Walkers", "Walkers", false) end)
for _, part in template:GetDescendants() do if part:IsA("BasePart") then part.CollisionGroup = "Walkers" end end

local function walk(name, points)
	local item = { name = name, done = false, stuck = {}, low = {} }
	table.insert(results, item)
	task.spawn(function()
		local dummy = template:Clone()
		dummy.Name = "Walker_" .. name
		dummy:PivotTo(CFrame.new(O + Vector3.new(points[1][1], points[1][3] + 5, points[1][2])))
		dummy.Parent = workspace
		local root, humanoid = dummy.HumanoidRootPart, dummy.Humanoid
		root:SetNetworkOwner(nil)
		humanoid.WalkSpeed = 16
		task.wait(1.5)
		local began, length = os.clock(), 0
		for index = 2, #points do
			local p, q = points[index - 1], points[index]
			local goal = Vector2.new(O.X + q[1], O.Z + q[2])
			local long = math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2)
			length += long
			local since = os.clock()
			while true do
				local ahead = goal - Vector2.new(root.Position.X, root.Position.Z)
				if ahead.Magnitude < 2.5 then break end
				if root.Parent == nil then break end
				humanoid:Move(Vector3.new(ahead.X, 0, ahead.Y).Unit)
				if os.clock() - since > long / 16 + 4 then
					table.insert(item.stuck, string.format("%d,%d,%d", root.Position.X - O.X, root.Position.Y, root.Position.Z - O.Z))
					dummy:PivotTo(CFrame.new(O + Vector3.new(q[1], q[3] + 5, q[2])))
					task.wait(0.5)
					break
				end
				task.wait(0.05)
			end
			local off = root.Position.Y - 3 - q[3]
			if math.abs(off) > 3.5 then table.insert(item.low, string.format("%d,%d off %.1f", q[1], q[2], off)) end
		end
		item.seconds, item.expected = math.round(os.clock() - began), math.round(length / 16)
		item.done = true
		dummy:Destroy()
	end)
end
for name, points in HttpService:JSONDecode([==[ROUTES]==]) do
	local back = {}
	for _, p in points do table.insert(back, 1, p) end
	walk(name, points)
	walk(name .. "_back", back)
end
return "started " .. #results
