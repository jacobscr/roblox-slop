-- What the triangles of the three heaviest views belong to: hides one group after the other. python tools/server_plan.py perf_parts
local Stats = game:GetService("Stats")
local VIEWS = { pinwheel = { Vector3.new(-112, 36, 222), 0 }, summit = { Vector3.new(-205, 103, -45), 270 }, spawn = { Vector3.new(-4, 12, 70), 0 } }
local camera = workspace.CurrentCamera
local rendering = (settings() :: any).Rendering
rendering.QualityLevel = Enum.QualityLevel.Level03
workspace:SetAttribute("TestDetail", 1)
task.wait(2)
for name, view in VIEWS do
	debug("place", view[1])
	task.wait(4)
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = CFrame.new(view[1]) * CFrame.Angles(0, math.rad(view[2]), 0) * CFrame.Angles(math.rad(-6), 0, 0)
	task.wait(1)
	local all = Stats.SceneTriangleCount
	table.insert(lines, string.format("%s all %dk", name, all / 1000))
	local groups = {}
	for _, child in workspace:GetChildren() do
		if child.Name ~= "World" and child.Name ~= "StarPalsClientFx" and child ~= workspace.Terrain and child ~= camera then table.insert(groups, child) end
	end
	local site = workspace.World.pompom_meadow
	for _, child in site:GetChildren() do
		if child.Name == "Quarters" then
			for _, quarter in child:GetChildren() do
				if quarter.Name == "Wilds" then for _, one in quarter:GetChildren() do table.insert(groups, one) end else table.insert(groups, quarter) end
			end
		else
			table.insert(groups, child)
		end
	end
	for _, one in workspace.StarPalsClientFx:GetChildren() do table.insert(groups, one) end
	local together = {} -- things of the same name count as one
	for _, group in groups do
		local key = string.gsub(group.Name, "[%d_]+$", "")
		together[key] = together[key] or {}
		table.insert(together[key], group)
	end
	local rows = {}
	for key, list in together do
		local hidden = {}
		for _, group in list do for _, part in group:GetDescendants() do
			if part:IsA("BasePart") and part.Transparency < 1 then
				table.insert(hidden, { part, part.Transparency })
				part.Transparency = 1
			end
		end end
		if #hidden > 0 then
			task.wait(0.15)
			local less = all - Stats.SceneTriangleCount
			if less > 4000 then table.insert(rows, { less, key, #hidden }) end
			for _, item in hidden do item[1].Transparency = item[2] end
			task.wait(0.05)
		end
	end
	table.sort(rows, function(a, b) return a[1] > b[1] end)
	for index = 1, math.min(#rows, 24) do table.insert(lines, string.format("   %4dk %s (%d)", rows[index][1] / 1000, rows[index][2], rows[index][3])) end
	camera.CameraType = Enum.CameraType.Custom
end
rendering.QualityLevel = Enum.QualityLevel.Automatic
workspace:SetAttribute("TestDetail", nil)
