-- What a picture in space costs: triangles, draw calls and frame time in every zone, four directions, phone level and full level.
-- python -u tools/flight_test.py OUT space_m
local Stats = game:GetService("Stats")
debug("gear", "rocket", 3)
check("M0 space", toSpace())
local rendering = (settings() :: any).Rendering
local camera = workspace.CurrentCamera
local look: CFrame? = nil
-- after the flight camera, or it would take the view back before the picture is drawn
game:GetService("RunService"):BindToRenderStep("SpaceMeasure", Enum.RenderPriority.Last.Value + 5, function()
	if look then camera.CFrame = look end
end)
for _, level in { 3, 21 } do
	rendering.QualityLevel = Enum.QualityLevel[string.format("Level%02d", level)]
	workspace:SetAttribute("TestDetail", if level < 7 then 1 else 3)
	task.wait(2)
	local worst, slowest, where = 0, 0, ""
	for _, zone in Zones.list do
		warp(inside(zone))
		task.wait(1)
		local eye = camera.CFrame.Position
		local row = {}
		for turn = 0, 270, 90 do
			look = CFrame.new(eye) * CFrame.Angles(0, math.rad(turn), 0)
			local began, frames, triangles = os.clock(), 0, 0
			while os.clock() - began < 0.7 do
				task.wait()
				frames += 1
				if os.clock() - began > 0.3 then triangles = math.max(triangles, Stats.SceneTriangleCount) end
			end
			local ms = (os.clock() - began) / frames * 1000
			if triangles > worst then worst, where = triangles, zone.id end
			slowest = math.max(slowest, ms)
			table.insert(row, string.format("%dk/%d/%.1fms", triangles / 1000, Stats.SceneDrawcallCount, ms))
		end
		look = nil
		table.insert(lines, string.format("L%d %-20s %s", level, zone.id, table.concat(row, "  ")))
	end
	check(string.format("M%d triangles and frames", level), worst < (if level == 3 then 600000 else 1500000) and slowest < 22, { worst = worst, where = where, slowest = slowest })
end
game:GetService("RunService"):UnbindFromRenderStep("SpaceMeasure")
rendering.QualityLevel = Enum.QualityLevel.Automatic
workspace:SetAttribute("TestDetail", nil)
return table.concat(lines, "\n")
