-- Where a bridge or boardwalk meets the ground: the ground must neither lie over the planks nor leave a step or a hole in front of them.
-- python tools/sync.py --run tools/check_bridges.luau
local site = workspace.World.pompom_meadow
local terrain = RaycastParams.new() terrain.FilterType = Enum.RaycastFilterType.Include terrain.FilterDescendantsInstances = { workspace.Terrain } terrain.IgnoreWater = true
local walks: { BasePart } = {}
for _, part in site:GetDescendants() do
	if part:IsA("BasePart") and part.Name == "Walk" and part.Parent and string.find(part.Parent.Name, "bridge") then table.insert(walks, part) end
end
local only = RaycastParams.new() only.FilterType = Enum.RaycastFilterType.Include only.FilterDescendantsInstances = walks
local out, ends, bad = {}, 0, 0
for _, part in walks do
	local long = if part.Size.Z >= part.Size.X then "LookVector" else "RightVector"
	local half, wide = math.max(part.Size.X, part.Size.Z) / 2, math.min(part.Size.X, part.Size.Z) / 2
	for _, sign in { 1, -1 } do
		local along: Vector3 = (part.CFrame :: any)[long] * sign
		local flat = (along * Vector3.new(1, 0, 1)).Unit
		local side = Vector3.new(-flat.Z, 0, flat.X)
		local tip = part.Position + along * half + part.CFrame.UpVector * part.Size.Y / 2
		if workspace:Raycast(tip + flat * 1.5 + Vector3.yAxis * 4, Vector3.yAxis * -8, only) then continue end -- goes on
		ends += 1
		local over, step, hole = -9, 0, 0
		for _, s in { -0.8, -0.4, 0, 0.4, 0.8 } do
			for _, back in { 0.5, 1.5, 2.5, 4 } do -- on the planks
				local at = tip - along * back + side * s * wide
				local hit = workspace:Raycast(at + Vector3.yAxis * 4, Vector3.yAxis * -8, terrain)
				if hit then over = math.max(over, hit.Position.Y - at.Y) end
			end
			local hit = workspace:Raycast(tip + flat * 0.8 + side * s * wide + Vector3.yAxis * 4, Vector3.yAxis * -12, terrain)
			local gap = if hit then tip.Y - hit.Position.Y else 9
			step = if math.abs(gap) > math.abs(step) then gap else step
			local far = workspace:Raycast(tip + flat * 3.5 + side * s * wide + Vector3.yAxis * 5, Vector3.yAxis * -14, terrain)
			hole = math.max(hole, if far then tip.Y - far.Position.Y else 9)
		end
		if over > 0.15 or step > 1 or hole > 3 then
			bad += 1
			table.insert(out, string.format("%-22s %6.1f %5.1f %6.1f  out %4.1f,%4.1f  half %.1f  ground over planks %5.2f  step %5.2f  drop at 3.5 studs %5.2f", part.Parent.Name, tip.X, tip.Y, tip.Z, flat.X, flat.Z, wide, over, step, hole))
		end
	end
end
table.sort(out)
return string.format("%s  %d ends, %d to look at\n", if bad == 0 then "BRIDGES OK" else "BRIDGES", ends, bad) .. table.concat(out, "\n")
