-- What a picture costs, from the client of a playtest: python tools/server_plan.py perf
-- For Pink Dunes: perf:dunes, for Crystal Hollow: perf:hollow
-- One line per place and direction: triangles, draw calls, frame time. Then instances and memory of the whole place.
local Stats = game:GetService("Stats")
local SPOTS = { spawn = Vector3.new(-4, 12, 70), market = Vector3.new(38, 10, 84), pinwheel = Vector3.new(-112, 36, 222), forest = Vector3.new(-60, 22, -150), lake = Vector3.new(144, -18, 0), summit = Vector3.new(-205, 103, -45), falls = Vector3.new(200, -20, -110), gauge = Vector3.new(218, 103, -250), nest = Vector3.new(16, 118, -66) }
if ROUNDS[1] == "dunes" then
	local o = Vector3.new(3000, 0, 0)
	SPOTS = { landing = o + Vector3.new(-30, 8, 74), oasis = o + Vector3.new(-30, 8, 20), crest = o + Vector3.new(-108, 92, -134), bowl = o + Vector3.new(0, 14, -70), bridge = o + Vector3.new(112, 31, -62), canyon = o + Vector3.new(132, -10, 20), salt = o + Vector3.new(60, -18, 146), grove = o + Vector3.new(-140, 20, 74), falls = o + Vector3.new(118, 6, -136) }
	debug("set", "tutorial", 6) debug("gear", "rocket", 1) debug("gear", "suit", 3) debug("set", "site", "pompom_dunes") task.wait(3)
end
if ROUNDS[1] == "hollow" then
	local o = Vector3.new(0, 0, 3000)
	SPOTS = { landing = o + Vector3.new(-40, 16, 150), camp = o + Vector3.new(0, 14, 92), pool = o + Vector3.new(38, 14, 82), grove = o + Vector3.new(-110, 14, 52), grove_w = o + Vector3.new(-164, 20, 6), climb = o + Vector3.new(-92, 57, -110), rim = o + Vector3.new(96, 126, -182), lip = o + Vector3.new(47, 56, -46), lode = o + Vector3.new(135, 15, 44), cut = o + Vector3.new(133, -24, 60), cave = o + Vector3.new(-126, -8, 12) }
	debug("set", "tutorial", 6) debug("gear", "rocket", 2) debug("gear", "suit", 3) debug("set", "site", "glimmer_hollow") task.wait(3)
end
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
