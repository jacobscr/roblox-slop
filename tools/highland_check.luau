-- Measures the built terrain of meadow_highland against the plan. python tools/sync.py --run tools/highland_check.luau
local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local Site, Plan = require(copy.meadow_highland), require(copy.Meadow3Plan)
local origin, out = Site.ORIGIN, {}
local function params(water)
	local p = RaycastParams.new() p.FilterType = Enum.RaycastFilterType.Include p.FilterDescendantsInstances = { workspace.Terrain } p.IgnoreWater = not water
	return p
end
local dry, wet = params(false), params(true)
local function ground(x, z, from, which)
	local hit = workspace:Raycast(origin + Vector3.new(x, from, z), Vector3.new(0, -70, 0), which or dry)
	return if hit then hit.Position.Y - origin.Y else -999, hit
end
local function say(...) table.insert(out, string.format(...)) end
say("PLACES: name, planned height, middle, lowest and highest ground within the radius, water")
for what, list in { slot = Plan.LANDMARK_SLOTS, spot = Plan.SPOTS, pad = Plan.LANDING_PADS, bot = Plan.BOTS } do
	for _, one in list do
		if one.on then say("%s %s on %s, by hand", what, one.id or one.name or "?", tostring(one.on)) continue end
		local plan = one.y or (Site.height(one.x, one.z))
		local middle, low, high, flood = ground(one.x, one.z, plan + 12), 999, -999, 0
		local radius = math.min(one.radius or 5, 24)
		for a = 0, 345, 30 do for _, f in { 0.5, 1 } do
			local x, z = one.x + math.cos(math.rad(a)) * radius * f, one.z + math.sin(math.rad(a)) * radius * f
			local h = ground(x, z, plan + 12) low, high = math.min(low, h), math.max(high, h)
			if ground(x, z, plan + 12, wet) > h + 0.3 then flood += 1 end
		end end
		local bad = math.abs(middle - plan) > 1.2 or high - low > 5
		say("%s %-16s r %2d plan %6.1f is %6.1f  %6.1f..%6.1f wet %2d %s", what, one.id or one.name or "?", radius, plan, middle, low, high, flood, if bad then "<<<" else "")
	end
end
say("WAYS: steepest 3 studs, jumps, water deeper than 2")
for index, way in Site.ways do
	local steep, at, jumps, deep, last, gaps = 0, "", 0, 0, nil, 0
	for n = 1, #way.points - 1 do
		local a, b = way.points[n], way.points[n + 1]
		local flat = ((b - a) * Vector3.new(1, 0, 1)).Magnitude
		local steps = math.max(1, math.ceil(flat / 3))
		for s = 0, steps do
			local p = a:Lerp(b, s / steps)
			local h = ground(p.X, p.Z, Site.height(p.X, p.Z) + 6)
			if h < -900 then gaps += 1 last = nil continue end
			if last and s > 0 then
				local rise = math.abs(h - last) / math.max(flat / steps, 0.5)
				if rise > steep then steep, at = rise, string.format("%.0f,%.0f", p.X, p.Z) end
				if rise > 1.2 then jumps += 1 end
			end
			if ground(p.X, p.Z, Site.height(p.X, p.Z) + 6, wet) > h + 2 then deep += 1 end
			last = h
		end
	end
	say("way %02d w %.0f steepest %.2f at %s, %d over 50 degrees, %d deep, %d gaps %s", index, way.half * 2, steep, at, jumps, deep, gaps, if jumps > 0 or deep > 0 or gaps > 0 then "<<<" else "")
end
copy:Destroy()
return table.concat(out, "\n")
