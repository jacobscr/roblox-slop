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
	local flat = Vector3.new(at.X, y, at.Z)
	table.insert(out, string.format("v3(%.1f, %.1f, %.1f)", flat.X, flat.Y, flat.Z))
	local ahead = (line[index + 1] - at) * Vector3.new(1, 0, 1)
	local list, seen = {}, {}
	for _, part in workspace:GetPartBoundsInBox(CFrame.lookAt(flat + Vector3.new(0, 4.5, 0), flat + Vector3.new(0, 4.5, 0) + ahead), Vector3.new(5, 6, 9), near) do
		local name = (if part.Parent then part.Parent.Name else "") .. "/" .. part.Name
		if part.Transparency < 1 and not seen[name] then
			seen[name] = true
			table.insert(list, name)
		end
	end
	local floor = if hit then (if hit.Instance == workspace.Terrain then "" else hit.Instance.Parent.Name) else "NO GROUND"
	local out2 = (line[index + 1] - at).Magnitude
	table.insert(bad, string.format("%d (%.0f, %.1f, %.0f) plan %.1f %s %s", index, flat.X, y, flat.Z, at.Y, floor, table.concat(list, " ")))
end
copy:Destroy()
return table.concat(out, ", ") .. "\n" .. table.concat(bad, "\n")
