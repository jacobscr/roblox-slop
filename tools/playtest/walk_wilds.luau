-- Playtest, Server. Sends one dummy along every stair, deck and bridge of the quarters outside the village, there and back.
-- python tools/walk.py wilds      (tools/walk.py puts the routes in: name, points)
-- Returns seconds, the time the length promises, and where somebody got stuck or fell.
-- Part 1 starts them (attribute SP_Walk on ServerStorage), part 2 (run the file again) reads the results.
local ServerStorage = game:GetService("ServerStorage")
local HttpService = game:GetService("HttpService")

local running = _G.StarPalsWalk
if running then
	local open = 0
	for _, item in running do
		open += if item.done then 0 else 1
	end
	return HttpService:JSONEncode({ open = open, results = running })
end

local folder = ServerStorage.StarPalsWorld:Clone()
folder.Name = "StarPalsWorldWalk"
folder.Parent = ServerStorage
local Plan, Site = require(folder.Meadow3Plan), require(folder.pompom_meadow)
local O = Site.ORIGIN
local results = {}
_G.StarPalsWalk = results

local function ground(x, z, from)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace.Terrain, workspace.World }
	params.RespectCanCollide = true
	local hit = workspace:Raycast(Vector3.new(x, from or 60, z), Vector3.new(0, -200, 0), params)
	return hit and hit.Position or Vector3.new(x, 0, z)
end

local template = game:GetService("Players"):CreateHumanoidModelFromDescriptionAsync(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
local PhysicsService = game:GetService("PhysicsService")
pcall(function()
	PhysicsService:RegisterCollisionGroup("Walkers")
	PhysicsService:CollisionGroupSetCollidable("Walkers", "Walkers", false)
end)
for _, part in template:GetDescendants() do
	if part:IsA("BasePart") then
		part.CollisionGroup = "Walkers"
	end
end

local function walk(name, points, edge, high)
	local item = { name = name, done = false }
	table.insert(results, item)
	task.spawn(function()
		local dummy = template:Clone()
		dummy.Name = "Walker_" .. name
		local start = if typeof(points[1]) == "Vector3" then points[1] else ground(points[1].X, points[1].Y, high)
		dummy:PivotTo(CFrame.new(start + Vector3.new(0, 3.4, 0)))
		dummy.Parent = workspace
		local root, humanoid = dummy.HumanoidRootPart, dummy.Humanoid
		root:SetNetworkOwner(nil)
		humanoid.WalkSpeed = 16
		task.wait(1)
		local began, length, stuck, jumps = os.clock(), 0, {}, 0
		for index = 2, #points do
			local a, b = points[index - 1], points[index]
			if typeof(a) == "Vector3" then
				a, b = Vector2.new(a.X, a.Z), Vector2.new(b.X, b.Z)
			end
			length += (b - a).Magnitude
			local since, last, jumped = os.clock(), root.Position, 0
			while true do
				local here = Vector2.new(root.Position.X, root.Position.Z)
				if (here - b).Magnitude < 2.5 then
					break
				end
				local ahead = b - here
				humanoid:Move(Vector3.new(ahead.X, 0, ahead.Y).Unit)
				task.wait(0.1)
				if os.clock() - since > 1.5 then
					if (root.Position - last).Magnitude < 4 then
						jumped += 1
						if edge or jumped > 3 then
							table.insert(stuck, string.format("%d,%d,%d", root.Position.X - O.X, root.Position.Y, root.Position.Z - O.Z))
							break
						end
						jumps += 1
						-- where, and what is in the way (shins and chest)
						local rays = RaycastParams.new()
						rays.FilterDescendantsInstances = { dummy }
						local way = Vector3.new(ahead.X, 0, ahead.Y).Unit * 4
						local low = workspace:Raycast(root.Position - Vector3.new(0, 2, 0), way, rays)
						local high = workspace:Raycast(root.Position + Vector3.new(0, 0.8, 0), way, rays)
						item.hops = item.hops or {}
						table.insert(item.hops, string.format("%d,%d,%d low %s high %s", root.Position.X - O.X, root.Position.Y, root.Position.Z - O.Z, if low then low.Instance.Parent.Name .. "." .. low.Instance.Name else "-", if high then high.Instance.Parent.Name .. "." .. high.Instance.Name else "-"))
						humanoid.Jump = true
					end
					since, last = os.clock(), root.Position
				end
				if root.Parent == nil or humanoid.Health <= 0 then
					table.insert(stuck, "gone")
					break
				end
			end
			if #stuck > 0 and (edge or #stuck > 4) then
				break
			end
		end
		item.seconds = math.round((os.clock() - began) * 10) / 10
		item.expected = math.round(length / 16 * 10) / 10
		item.stuck, item.jumps = stuck, jumps
		item.off = if root.Parent then math.round(root.Position.Y - 3 - (points[#points].Y)) else 999 -- height at the end, 0 is right
		item.ends = if root.Parent then string.format("%d,%d,%d", root.Position.X - O.X, root.Position.Y, root.Position.Z - O.Z) else "gone"
		item.done = true
		dummy:Destroy()
	end)
end

local routes = HttpService:JSONDecode([==[ROUTES]==])
for _, route in routes do
	local there, back = {}, {}
	for _, p in route.points do
		table.insert(there, O + Vector3.new(p[1], p[2], p[3]))
		table.insert(back, 1, O + Vector3.new(p[1], p[2], p[3]))
	end
	walk(route.name, there)
	walk(route.name .. "_back", back)
end
template:Destroy()
return "started " .. #results
