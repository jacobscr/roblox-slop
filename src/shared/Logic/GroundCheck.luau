--!strict
-- Measures the grounds of a site against docs/KONZEPT.md, section 14: number, share of the walkable surface, way to the
-- nearest one, size, and that none lies on a way or under a building. Pure: the caller says what the world looks like.
-- Used by tools/check_grounds.luau in Studio. The plan is made and measured by tools/grounds.py; this looks at what stands there.

local Types = require(script.Parent.Parent.Types)
local Grounds = require(script.Parent.Parent.Config.Grounds)
local GroundMap = require(script.Parent.GroundMap)

export type Way = { name: string, half: number, points: { Vector3 } }
export type World = {
	low: Vector2,
	high: Vector2,
	step: number, -- studs between two samples
	surface: (x: number, z: number) -> (number?, boolean?), -- height one can stand or swim at; nil = nobody gets there. true = water
	ways: { Way },
	blocked: ((x: number, z: number) -> string?)?, -- name of the building, pad or place that stands there
}
export type Report = {
	count: number,
	byHabitat: { [string]: number },
	share: number, -- of the walkable land, without water
	waterShare: number,
	areas: { [string]: number }, -- ground id -> square studs
	sizes: { [string]: Vector2 }, -- ground id -> narrow and long side
	farthest: number, -- from a way to the nearest ground
	farthestAt: Vector3?,
	nearShare: number, -- of the points on ways that have a ground within reach
	problems: { string },
	notes: { string }, -- worth a look, but no mistake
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
		for _, point in ground.outline do
			low = math.min(low, point:Dot(axis))
			high = math.max(high, point:Dot(axis))
		end
		narrow = math.min(narrow, high - low)
		long = math.max(long, high - low)
	end
	return Vector2.new(narrow, long)
end

local function isWater(ground: Types.Ground): boolean
	return Grounds.habitats.byId[ground.habitat].cover == "water"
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
	local notes: { string } = {}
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
		if size.Y > PLAN.sizeMax and not isWater(ground) then
			table.insert(notes, string.format("%s is %.0f studs long, wanted at most %d", ground.id, size.Y, PLAN.sizeMax))
		end
	end
	if #grounds > PLAN.countMax then
		table.insert(notes, `{#grounds} grounds, wanted at most {PLAN.countMax} without the water`)
	elseif #grounds < PLAN.countMin then
		problem(`{#grounds} grounds, wanted {PLAN.countMin} to {PLAN.countMax}`)
	end

	-- Share of the surface.
	local cell = world.step * world.step
	local walkable, covered = 0, 0
	local wetAll, wetCovered = 0, 0
	local onBuilding: { [string]: { [string]: number } } = {}
	for x = world.low.X + world.step / 2, world.high.X, world.step do
		for z = world.low.Y + world.step / 2, world.high.Y, world.step do
			local y, wet = world.surface(x, z)
			if y == nil then
				continue
			end
			local hit = false
			for _, ground in grounds do
				if covers(ground, x, y, z) then
					hit = true
					areas[ground.id] += cell
					local name = if world.blocked and not wet then world.blocked(x, z) else nil
					if name then
						onBuilding[ground.id] = onBuilding[ground.id] or {}
						onBuilding[ground.id][name] = (onBuilding[ground.id][name] or 0) + cell
					end
				end
			end
			if wet then
				wetAll += 1
				wetCovered += if hit then 1 else 0
			else
				walkable += 1
				covered += if hit then 1 else 0
			end
		end
	end
	for id, names in onBuilding do
		for name, area in names do
			problem(string.format("%s lies on %s (%.0f square studs)", id, name, area))
		end
	end
	local share = if walkable > 0 then covered / walkable else 0
	local waterShare = if wetAll > 0 then wetCovered / wetAll else 0
	if share < PLAN.shareMin or share > PLAN.shareMax then
		problem(string.format("%.1f %% of the walkable land, wanted %.0f to %.0f %%", share * 100, PLAN.shareMin * 100, PLAN.shareMax * 100))
	end

	-- Ways: free of cover, and never far from a ground.
	local farthest, farthestAt = 0, nil :: Vector3?
	local points, near = 0, 0
	local onWay: { [string]: { [string]: Vector3 } } = {}
	for _, way in world.ways do
		along(way, 4, function(point: Vector3, side: Vector3)
			local _, distance = GroundMap.nearest(grounds, point)
			points += 1
			if distance <= PLAN.wayMax then
				near += 1
			end
			if distance > farthest then
				farthest, farthestAt = distance, point
			end
			for _, across in { -1, -0.5, 0, 0.5, 1 } do
				local at = point + side * (way.half * across)
				for _, ground in grounds do
					-- bridges and boardwalks may cross the water, that is how one gets to it
					if not isWater(ground) and covers(ground, at.X, at.Y, at.Z) then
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
	local nearShare = if points > 0 then near / points else 1
	if farthestAt and farthest > PLAN.wayMax then
		table.insert(notes, string.format("%.0f studs from the way at %.0f, %.0f to the nearest ground", farthest, farthestAt.X, farthestAt.Z))
	end
	if nearShare < PLAN.wayShare then
		problem(string.format("only %.1f %% of the ways have a ground within %d studs, wanted %.0f %%", nearShare * 100, PLAN.wayMax, PLAN.wayShare * 100))
	end

	table.sort(problems)
	return {
		count = #grounds, byHabitat = byHabitat, share = share, waterShare = waterShare, areas = areas, sizes = sizes,
		farthest = farthest, farthestAt = farthestAt, nearShare = nearShare, problems = problems, notes = notes,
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
	table.insert(lines, string.format("%d grounds, %.1f %% of the walkable land, %.1f %% of the water; %.1f %% of the ways have one within %d studs, the longest way is %.0f", report.count, report.share * 100, report.waterShare * 100, report.nearShare * 100, PLAN.wayMax, report.farthest))
	for _, text in report.notes do
		table.insert(lines, "note " .. text)
	end
	for _, text in report.problems do
		table.insert(lines, "PROBLEM " .. text)
	end
	table.insert(lines, if #report.problems == 0 then "GROUNDS OK" else `GROUNDS NOT OK: {#report.problems} problems`)
	return table.concat(lines, "\n")
end

return table.freeze(GroundCheck)
