-- Lays the round of the tram on what is solid and says what stands in its way: python tools/sync.py --run tools/tram_way.luau
local copy = game.ServerStorage.StarPalsWorld:Clone()
copy.Parent = game.ServerStorage
local Plan, Big = require(copy.Meadow3Plan), require(copy.Big)
local world = workspace.World.pompom_meadow
local down = RaycastParams.new()
down.FilterType, down.IgnoreWater, down.RespectCanCollide = Enum.RaycastFilterType.Include, true, true
down.FilterDescendantsInstances = { workspace.Terrain, world }
local points = table.clone(Plan.TRAM.points)
table.insert(points, points[1])
local line = Big.curve(points, 9)
local out, bad = {}, {}
local near = OverlapParams.new()
near.FilterType = Enum.RaycastFilterType.Include
near.FilterDescendantsInstances = { world }
for index = 1, #line - 1 do
	local at = line[index]
	local hit = workspace:Raycast(at + Vector3.new(0, 7, 0), Vector3.new(0, -30, 0), down)
	local y = if hit then hit.Position.Y else at.Y
	-- The highest ground below the whole width of a car and half way to the next points, or it drives into a slope.
	local way = ((line[index + 1] - at) * Vector3.new(1, 0, 1)).Unit
	local right = Vector3.new(-way.Z, 0, way.X)
	local top = y
	for along = -4, 4, 2 do
		for side = -2, 2, 1 do
			local foot = workspace:Raycast(Vector3.new(at.X, y + 3.4, at.Z) + way * along + right * side, Vector3.new(0, -8, 0), down)
			if foot then top = math.max(top, foot.Position.Y) end
		end
	end
	y = top - 0.3
	local flat = Vector3.new(at.X, y, at.Z)
	table.insert(out, flat)
	local ahead = (line[index + 1] - at) * Vector3.new(1, 0, 1)
	local list, seen = {}, {}
	for _, part in workspace:GetPartBoundsInBox(CFrame.lookAt(flat + Vector3.new(0, 4, 0), flat + Vector3.new(0, 4, 0) + ahead), Vector3.new(4.6, 5, 9), near) do
		local name = (if part.Parent then part.Parent.Name else "") .. "/" .. part.Name
		if (part.Transparency < 1 or part.CanCollide) and not seen[name] then
			seen[name] = true
			table.insert(list, name .. (if part.CanCollide then "!" else ""))
		end
	end
	local floor = if hit then (if hit.Instance == workspace.Terrain then "" else hit.Instance.Parent.Name) else "NO GROUND"
	local out2 = (line[index + 1] - at).Magnitude
	table.insert(bad, string.format("%d (%.0f, %.1f, %.0f) plan %.1f %s %s", index, flat.X, y, flat.Z, at.Y, floor, table.concat(list, " ")))
end
copy:Destroy()
-- No dips and no steps: a ride, not a rodeo.
for _ = 1, 3 do
	for index, at in out do
		local before, after = out[(index - 2) % #out + 1], out[index % #out + 1]
		out[index] = Vector3.new(at.X, math.max(at.Y, (before.Y + after.Y) / 2), at.Z)
	end
end
local rows = {}
for _, at in out do
	table.insert(rows, string.format("v3(%.1f, %.1f, %.1f)", at.X, at.Y, at.Z))
end
return table.concat(rows, ", ") .. "\n" .. table.concat(bad, "\n")
