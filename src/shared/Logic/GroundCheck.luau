--!strict
-- Measures the grounds of a site against docs/KONZEPT.md, section 14: number, share of the walkable surface, way to the
-- nearest one, size, and that none lies on a way or under a building. Pure: the caller says what the world looks like.
-- Used by tools/check_grounds.luau (the plan, in Lune) and tools/studio/check_grounds.luau (the real place).

local Types = require(script.Parent.Parent.Types)
local Grounds = require(script.Parent.Parent.Config.Grounds)
local GroundMap = require(script.Parent.GroundMap)

export type Way = { name: string, half: number, points: { Vector3 } }
export type World = {
	low: Vector2,
	high: Vector2,
	step: number, -- studs between two samples
	surface: (x: number, z: number) -> number?, -- height one can stand or swim at; nil = nobody gets there
	ways: { Way },
	blocked: ((x: number, z: number) -> string?)?, -- name of the building, pad or place that stands there
}
export type Report = {
	count: number,
	byHabitat: { [string]: number },
	share: number, -- of the walkable surface
	areas: { [string]: number }, -- ground id -> square studs
	sizes: { [string]: Vector2 }, -- ground id -> narrow and long side
	farthest: number, -- from a way to the nearest ground
	farthestAt: Vector3?,
	problems: { string },
}

local PLAN = Grounds.plan
local LEVEL = 6 -- a ground counts for a surface that lies at most this far from its height range

local GroundCheck = {}

-- Narrow and long side, whatever way the ground is turned.
function GroundCheck.size(ground: Types.Ground): Vector2
	local narrow, long = math.huge, 0
	for degrees = 0, 175, 5 do
		local axis = Vector2.new(math.cos(math.rad(degrees)), math.sin(math.rad(degrees)))
		local low: number, high: number = math.huge, -math.huge
		for _, shape in ground.shapes do
			if shape.radius then
				local middle = shape.center:Dot(axis)
				low = math.min(low, middle - shape.radius)
				high = math.max(high, middle + shape.radius)
			else
				for _, point in shape.outline :: { Vector2 } do
					low = math.min(low, point:Dot(axis))
					high = math.max(high, point:Dot(axis))
				end
			end
		end
		narrow = math.min(narrow, high - low)
		long = math.max(long, high - low)
	end
	return Vector2.new(narrow, long)
end

local function covers(ground: Types.Ground, x: number, y: number, z: number): boolean
	return x >= ground.low.X and x <= ground.high.X and z >= ground.low.Y and z <= ground.high.Y
		and GroundMap.gap(ground, y) <= LEVEL and GroundMap.depth(ground, x, z) > 0
end

-- Points along a way, `step` apart, with the direction to its side.
local function along(way: Way, step: number, visit: (point: Vector3, side: Vector3) -> ())
	for index = 1, #way.points - 1 do
		local a, b = way.points[index], way.points[index + 1]
		local flat = (b - a) * Vector3.new(1, 0, 1)
		if flat.Magnitude < 0.01 then
			continue
		end
		local side = Vector3.new(-flat.Z, 0, flat.X).Unit
		for t = 0, flat.Magnitude, step do
			visit(a:Lerp(b, t / flat.Magnitude), side)
		end
	end
end

function GroundCheck.run(grounds: { Types.Ground }, world: World): Report
	local problems: { string } = {}
	local function problem(text: string)
		table.insert(problems, text)
	end

	local byHabitat: { [string]: number } = {}
	local sizes: { [string]: Vector2 } = {}
	local areas: { [string]: number } = {}
	for _, ground in grounds do
		byHabitat[ground.habitat] = (byHabitat[ground.habitat] or 0) + 1
		areas[ground.id] = 0
		local size = GroundCheck.size(ground)
		sizes[ground.id] = size
		if size.X < PLAN.sizeMin then
			problem(string.format("%s is only %.0f studs wide, needs %d", ground.id, size.X, PLAN.sizeMin))
		end
		if size.Y > PLAN.sizeMax then
			problem(string.format("%s is %.0f studs long, at most %d", ground.id, size.Y, PLAN.sizeMax))
		end
	end
	if #grounds < PLAN.countMin or #grounds > PLAN.countMax then
		problem(`{#grounds} grounds, wanted {PLAN.countMin} to {PLAN.countMax}`)
	end

	-- Share of the surface.
	local cell = world.step * world.step
	local walkable, covered = 0, 0
	local onBuilding: { [string]: { [string]: number } } = {}
	for x = world.low.X + world.step / 2, world.high.X, world.step do
		for z = world.low.Y + world.step / 2, world.high.Y, world.step do
			local y = world.surface(x, z)
			if y == nil then
				continue
			end
			walkable += 1
			local hit = false
			for _, ground in grounds do
				if covers(ground, x, y, z) then
					hit = true
					areas[ground.id] += cell
					local name = if world.blocked then world.blocked(x, z) else nil
					if name then
						onBuilding[ground.id] = onBuilding[ground.id] or {}
						onBuilding[ground.id][name] = (onBuilding[ground.id][name] or 0) + cell
					end
				end
			end
			covered += if hit then 1 else 0
		end
	end
	for id, names in onBuilding do
		for name, area in names do
			problem(string.format("%s lies on %s (%.0f square studs)", id, name, area))
		end
	end
	local share = if walkable > 0 then covered / walkable else 0
	if share < PLAN.shareMin or share > PLAN.shareMax then
		problem(string.format("%.1f %% of the walkable surface, wanted %.0f to %.0f %%", share * 100, PLAN.shareMin * 100, PLAN.shareMax * 100))
	end

	-- Ways: free of cover, and never far from a ground.
	local farthest, farthestAt = 0, nil :: Vector3?
	local onWay: { [string]: { [string]: Vector3 } } = {}
	for _, way in world.ways do
		along(way, 4, function(point: Vector3, side: Vector3)
			local _, distance = GroundMap.nearest(grounds, point)
			if distance > farthest then
				farthest, farthestAt = distance, point
			end
			for _, across in { -1, -0.5, 0, 0.5, 1 } do
				local at = point + side * (way.half * across)
				for _, ground in grounds do
					if covers(ground, at.X, at.Y, at.Z) then
						onWay[ground.id] = onWay[ground.id] or {}
						onWay[ground.id][way.name] = onWay[ground.id][way.name] or at
					end
				end
			end
		end)
	end
	for id, names in onWay do
		for name, at in names do
			problem(string.format("%s lies on the way %s near %.0f, %.0f", id, name, at.X, at.Z))
		end
	end
	if farthestAt and farthest > PLAN.wayMax then
		problem(string.format("%.0f studs from the way at %.0f, %.0f to the nearest ground, at most %d", farthest, farthestAt.X, farthestAt.Z, PLAN.wayMax))
	end

	table.sort(problems)
	return {
		count = #grounds, byHabitat = byHabitat, share = share, areas = areas, sizes = sizes,
		farthest = farthest, farthestAt = farthestAt, problems = problems,
	}
end

-- The report as lines of text, same in Lune and in Studio.
function GroundCheck.text(grounds: { Types.Ground }, report: Report): string
	local lines: { string } = {}
	for _, habitat in Grounds.habitats.list do
		if report.byHabitat[habitat.id] then
			table.insert(lines, `{habitat.name}: {report.byHabitat[habitat.id]}`)
		end
	end
	for _, ground in grounds do
		local size = report.sizes[ground.id]
		table.insert(lines, string.format("  %-16s %-14s %4.0f x %4.0f studs, %6.0f square studs on the surface", ground.id, ground.habitat, size.X, size.Y, report.areas[ground.id]))
	end
	table.insert(lines, string.format("%d grounds, %.1f %% of the walkable surface, at most %.0f studs from a way", report.count, report.share * 100, report.farthest))
	for _, text in report.problems do
		table.insert(lines, "PROBLEM " .. text)
	end
	table.insert(lines, if #report.problems == 0 then "GROUNDS OK" else `GROUNDS NOT OK: {#report.problems} problems`)
	return table.concat(lines, "\n")
end

return table.freeze(GroundCheck)
