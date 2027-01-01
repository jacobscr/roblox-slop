-- Playtest, Server. Sends one dummy along every closed path of Bubble Meadow at 16 studs/s and twelve towards the edge.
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
local Plan = require(folder.MeadowPlan)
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
		dummy:PivotTo(CFrame.new(start + Vector3.new(0, 4, 0)))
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
							table.insert(stuck, string.format("%d,%d,%d", root.Position.X, root.Position.Y, root.Position.Z))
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
		item.ends = if root.Parent then string.format("%d,%d,%d", root.Position.X, root.Position.Y, root.Position.Z) else "gone"
		item.done = true
		dummy:Destroy()
	end)
end

for _, path in Plan.PATHS do
	if not path.stones then
		walk(path.name, path.points)
	end
end
walk("BasinStones", { Vector3.new(172, 1, -160), Vector3.new(178, 0, -160.5), Vector3.new(203, 0, -166), Vector3.new(230, 0, -164), Vector3.new(240, 0, -166), Vector3.new(252, 0, -166) })
walk("Grotto", { Vector3.new(205, -4, -160), Vector3.new(205, 0, -190), Vector3.new(205, 0, -205), Vector3.new(186, 0, -214), Vector3.new(146, 0, -222), Vector3.new(104, 1, -212) })
walk("PearlBridge", { Vector3.new(100, 1, 1), Vector3.new(108, 1, -0.5), Vector3.new(200, 4, -21), Vector3.new(208, 4, -25) })
walk("Crowns1", { Vector3.new(-34, 35, -182), Vector3.new(-14, 43, -152) })
walk("Crowns2", { Vector3.new(2, 63, -116), Vector3.new(14, 73, -76) })
-- Routes over several paths, for the time table of the blueprint.
local V = Vector2.new
walk("R_SpawnGrotto", { V(0, 78), V(4, 54), V(10, 30), V(12, 0), V(13.4, -24), V(15, -49), V(44, -62), V(80, -80), V(104, -118), V(130, -150), V(172, -160), V(196, -165), V(205, -185) })
walk("R_SpawnRing", { V(0, 78), V(-24, 62), V(-48, 44), V(-66, 43), V(-74, 30), V(-75, 14), V(-92, 10), V(-134, 10), V(-150, 30), V(-160, 50), V(-223, 18), V(-258, -4), V(-258, -34), V(-246, -50), V(-222, -10), V(-204, -8) })
walk("R_SpawnPinwheel", { V(0, 78), V(3, 112), V(0, 150), V(-55, 150), V(-95, 165), V(-106, 196) })
walk("R_KioskLighthouse", { V(28, 52), V(12, 30), V(12, 4), V(44, 8), V(72, 4), V(104, 0), V(200, -21), V(208, -24) })
walk("R_SouthNorth", { V(0, 285), V(3, 112), V(12, 0), V(15, -49), V(44, -62), V(46, -92), V(12, -132), V(-10, -212), V(-10, -285) })
-- Twelve times against the edge, three heights of ground included.
for index, probe in {
	{ 0, -265, 0, -400 }, { 118, -270, 118, -400 }, { 205, -262, 205, -400 }, { 270, -240, 400, -330 }, { 285, -165, 400, -165 }, { 288, 130, 400, 130 },
	{ 262, 262, 400, 400 }, { 75, 275, 75, 400 }, { -75, 275, -75, 400 }, { -262, 262, -400, 400 }, { -272, 80, -400, 80 }, { -262, -262, -400, -400 },
} do
	walk("Edge" .. index, { V(probe[1], probe[2]), V(probe[3], probe[4]) }, true, 110)
end
template:Destroy()
return "started " .. #results
