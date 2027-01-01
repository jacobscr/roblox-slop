-- What a picture costs, from the client of a playtest: python tools/server_plan.py perf
-- One line per place and direction: triangles, draw calls, frame time. Then instances and memory of the whole place.
local Stats = game:GetService("Stats")
local SPOTS = { spawn = Vector3.new(-4, 8, 70), pond = Vector3.new(44, 6, -4), market = Vector3.new(38, 9, 84), pad = Vector3.new(-40, 14, 40), pinwheel = Vector3.new(-112, 32, 222), forest = Vector3.new(-60, 14, -150), lake = Vector3.new(150, -18, 0), mushroom = Vector3.new(-174, 60, -60) }
local LEVELS = { 3, 21 } -- of the graphics slider: phone, middle, everything
local camera = workspace.CurrentCamera
for _, level in LEVELS do
local worst = 0
local rendering = (settings() :: any).Rendering
rendering.QualityLevel = Enum.QualityLevel[string.format("Level%02d", level)]
workspace:SetAttribute("TestDetail", if level < 7 then 1 elseif level < 15 then 2 else 3) -- what the game itself goes by
task.wait(2)
for name, eye in SPOTS do
	debug("place", eye)
	task.wait(2)
	camera.CameraType = Enum.CameraType.Scriptable
	local row = {}
	for turn = 0, 270, 90 do
		camera.CFrame = CFrame.new(eye) * CFrame.Angles(0, math.rad(turn), 0) * CFrame.Angles(math.rad(-6), 0, 0)
		task.wait(0.5)
		local began, frames = os.clock(), 0
		while os.clock() - began < 0.4 do
			task.wait()
			frames += 1
		end
		worst = math.max(worst, Stats.SceneTriangleCount)
		table.insert(row, string.format("%dk/%d/%.1fms", Stats.SceneTriangleCount / 1000, Stats.SceneDrawcallCount, (os.clock() - began) / frames * 1000))
	end
	camera.CameraType = Enum.CameraType.Custom
	table.insert(lines, string.format("%-9s %s", name, table.concat(row, "  ")))
end
table.insert(lines, string.format("LEVEL %d: worst %dk triangles; instances %d, parts %d, memory %d MB", level, worst / 1000, Stats.InstanceCount, Stats.PrimitivesCount, Stats:GetTotalMemoryUsageMb()))
rendering.QualityLevel = Enum.QualityLevel.Automatic
workspace:SetAttribute("TestDetail", nil)
end
