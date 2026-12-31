--!strict
-- Flower Terraces: a kit of curved walls, stairs and water pieces, and one plan from which the terrain, the walls and
-- the flower rows all take the same numbers.
--
-- DIMENSIONS (studs)
--   wall      arc of any radius and angle; courses 7 long, 2.2 thick, reaches 3 below its foot, cap 0.5 above the
--             terrace, so the edge can be seen but walked over                2 parts per 7 studs + 1 accent
--   stairs    8 wide, one step 1 high and 1.6 deep (32 degrees), side cheeks   steps + 7 parts
--   planter   half-round tub that hides the end of a wall                      9 parts
--   bench     seat for two on a terrace                                        6 parts
--   tier      one terrace: wall, stairs, spill, channel, two planters         at most 160 parts, without flowers
--   hillside  5 tiers by default, 7 studs each = 35 high, fan of 100 degrees
--
-- THE FAN. The pivot is the foot of the hill in the middle. All arcs share one centre far up the slope at
-- (0, 0, reach). The lowest wall has the largest radius, the highest the smallest, so the hill opens to the front.
--
-- WORKED EXAMPLE plan(): tiers 5, rise 7, depth 17, inner 34, degrees 100. Radii 102, 85, 68, 51, 34; reach 102.
-- Wall 1 stands at z 102 - 102 = 0, y 0 to 7. Wall 2 at z 102 - 85 = 17, y 7 to 14. Its arc is
-- 85 * 100 * pi / 180 = 148 long = 21 courses. Terrace 1 lies between radius 102 and 85 at y 7.
-- Its two rows run at radius 98 and 90. The way up: stairs at -28 and +28 degrees in turns, water at 0.

local fields = script.Parent
local S = require(fields.Shapes)
local Flowers = require(fields.Flowers)
local WaterWorks = require(fields.WaterWorks)
local C = S.C

local v3 = Vector3.new
local at, turn, nth = S.at, S.turn, S.nth

local Terraces = {}

local WALL_TONES = { S.mix(C.stone, C.cream, 0.45), S.mix(C.stone, C.cream, 0.7), S.mix(C.stone, C.cream, 0.25) }

export type WallOptions = {
	radius: number?, -- default 40
	degrees: number?, -- default 60
	height: number?, -- default 7
	gaps: { { from: number, to: number } }?, -- degrees from the middle that stay open: stairs, water
	seed: number?,
	pockets: boolean?, -- green that hangs over the cap, with a blossom
}

-- Curved retaining wall. Pivot: middle of its foot, on the lower ground; it bulges to the front (-Z), the higher
-- ground lies behind it. The centre of the arc is at (0, 0, radius).
function Terraces.wall(parent: Instance, frame: CFrame, options: WallOptions?): Model
	local wish: WallOptions = options or {}
	local radius, spread, high = wish.radius or 40, wish.degrees or 60, wish.height or 7
	local rng = Random.new(wish.seed or 1)
	local model = S.model(parent, "TerraceWall")
	local center = frame * at(0, 0, radius)
	local count = math.max(1, math.round(math.rad(spread) * radius / 7))
	local step = spread / count
	local long = 2 * radius * math.tan(math.rad(step / 2)) + 0.25
	local first: BasePart? = nil
	for index = 1, count do
		local degrees = -spread / 2 + (index - 0.5) * step
		local open = false
		for _, gap in wish.gaps or {} do
			open = open or (degrees > gap.from and degrees < gap.to)
		end
		if not open then
			-- every second course stands a little back: soft shadows instead of a smooth plate
			local back = if index % 2 == 0 then 0.28 else 0
			local course = center * S.around(radius - 1.1 - back, degrees, 0)
			local tone = WALL_TONES[rng:NextInteger(1, #WALL_TONES)]
			local block = S.part(model, nth("Course", index), "Block", v3(long, high + 3, 2.2), course * at(0, (high - 3) / 2, 0), tone, S.SOLID)
			local lift = rng:NextNumber(-0.45, -0.15)
			S.part(model, nth("Cap", index), "Side", v3(long + 0.3, 2.1, 2.1), course * at(0, high + lift, 0.1), C.cream, S.SOLID)
			first = first or block
			local aside = rng:NextNumber(-1.4, 1.4)
			if index % 3 == 1 then
				-- boulders lean against the foot, so the wall grows out of the ground
				local size = rng:NextNumber(3, 4.6)
				local boulder = course * at(aside, size * 0.16, -1.5) * turn(0, rng:NextNumber(-30, 30), 0)
				S.part(model, nth("Boulder", index), "Egg", v3(size * 1.35, size, size), boulder, S.mix(C.stone, C.cream, 0.15 * (index % 4)))
			elseif index % 3 == 2 and wish.pockets ~= false then
				local tones = { C.pink, C.white, C.coral }
				local drop = high * rng:NextNumber(0.13, 0.2) -- 0.4 to 0.6 of the wall is hidden
				local ivy = course * at(aside, high - drop * 0.6, -1.05)
				S.fused(model, nth("Ivy", index), S.IVY, v3(rng:NextNumber(1.2, 1.7), drop, 1.6), ivy, if index % 2 == 0 then S.LEAF else S.LEAF_DARK)
				S.blossom(model, nth("IvyBloom", index), ivy * at(0.7, -drop * 0.3, -0.85) * turn(-82, 0, 0), 2, tones[index % 3 + 1], C.cream)
			end
		end
	end
	assert(first, "the gaps swallowed the whole wall")
	return S.finish(model, first, frame)
end

export type StairOptions = { height: number?, width: number?, seed: number? }

-- Stairs up a terrace. Pivot at the foot of the lowest step; they climb towards +Z and end at `height`.
-- An invisible ramp lies over the steps, so that nobody stumbles. Slope 32 degrees.
function Terraces.stairs(parent: Instance, frame: CFrame, options: StairOptions?): Model
	local wish: StairOptions = options or {}
	local high, wide = wish.height or 7, wish.width or 8
	local steps = math.max(1, math.round(high))
	local rise, run = high / steps, 1.6 * high / steps
	local model = S.model(parent, "Stairs")
	local first: BasePart? = nil
	for index = 1, steps do
		local tone = if index % 2 == 0 then C.sand else C.cream
		local step = S.part(model, nth("Step", index), "Block", v3(wide, rise + 1.4, run + 0.5), frame * at(0, index * rise - (rise + 1.4) / 2, (index - 0.5) * run + 0.25), tone)
		first = first or step
	end
	local length = steps * run
	local slope = math.atan(high / length)
	local way = math.sqrt(high * high + length * length)
	local ramp = frame * at(0, high / 2, length / 2) * CFrame.Angles(-slope, 0, 0)
	S.part(model, "Walk", "Block", v3(wide, 0.6, way + 0.4), ramp * at(0, -0.25, 0), S.CREAM, S.HIDDEN)
	for _, side in { -1, 1 } do
		local cheek = ramp * at(side * (wide / 2 + 0.55), 0.1, 0)
		S.part(model, "Cheek", "Block", v3(1.3, 2.6, way + 0.6), cheek * at(0, -0.6, 0), C.stone, S.SOLID)
		S.part(model, "CheekTop", "Front", v3(1.6, 1.6, way + 0.8), cheek * at(0, 0.8, 0), C.lilac, S.SOLID)
		S.part(model, "Ball", "Ball", Vector3.one * 2.6, frame * at(side * (wide / 2 + 0.55), 1.3, -0.3), C.coral)
	end
	return S.finish(model, first :: BasePart, frame)
end

-- Tub with flowers for the end of a wall or a landing.
function Terraces.planter(parent: Instance, frame: CFrame, options: { size: number?, seed: number? }?): Model
	local wish: { size: number?, seed: number? } = options or {}
	local size = wish.size or 5
	local rng = Random.new(wish.seed or 1)
	local model = S.model(parent, "Planter")
	local tub = S.part(model, "Tub", "Upright", v3(size, 3.4, size), frame * at(0, 0.7, 0), C.stone, S.SOLID)
	S.part(model, "TubRim", "Upright", v3(size + 0.8, 0.9, size + 0.8), frame * at(0, 2.3, 0), C.cream, S.SOLID)
	S.part(model, "Bush", "Egg", v3(size * 0.95, 2.6, size * 0.95), frame * at(0, 2.9, 0), S.LEAF_DARK)
	local tones = { C.pink, C.white, C.lilac }
	local turnBy = rng:NextNumber(0, 120)
	for index = 1, 3 do
		local place = frame * S.around(size * 0.24, turnBy + index * 120, 4) * turn(-24, 0, 0)
		S.blossom(model, nth("Bloom", index), place, size * 0.42, tones[index], C.coral)
	end
	return S.finish(model, tub, frame)
end

function Terraces.bench(parent: Instance, frame: CFrame, options: { variant: number? }?): Model
	local wish: { variant: number? } = options or {}
	local color = ({ C.coral, C.lilac, S.SKY })[((wish.variant or 1) - 1) % 3 + 1]
	local model = S.model(parent, "Bench")
	local seat = S.part(model, "Plank", "Block", v3(6, 0.7, 2.2), frame * at(0, 1.6, 0), C.cream, S.SOLID)
	S.part(model, "Back", "Side", v3(6, 1.5, 1.5), frame * at(0, 3.4, 1.2), color, S.SOLID)
	for _, side in { -1, 1 } do
		S.part(model, "Leg", "Front", v3(2.4, 2.4, 1.6), frame * at(side * 2.2, 0.6, 0), color)
		S.part(model, "Arm", "Ball", Vector3.one * 1.7, frame * at(side * 3, 2.6, 0.6), C.cream)
	end
	return S.finish(model, seat, frame)
end

-- The plan ------------------------------------------------------------------------------

export type PlanOptions = { tiers: number?, rise: number?, depth: number?, inner: number?, degrees: number? }
export type Tier = {
	index: number,
	foot: number, -- height of the ground in front of the wall
	top: number, -- height of the terrace behind it
	radius: number, -- of the wall
	inner: number, -- of the wall behind the terrace
	stairs: number, -- degrees
	rows: { { radius: number, kind: string, variant: number, points: { Vector3 } } }, -- in the space of the pivot
}
export type HillPlan = { reach: number, degrees: number, tiers: { Tier } }

-- From the foot to the crest: every row another outline and another colour, light next to strong.
local ROWS: { { any } } = {
	{ "tulip", 1 }, { "daisy", 1 }, { "spike", 1 }, { "swirl", 1 }, { "pom", 3 },
	{ "cosmos", 2 }, { "tulip", 4 }, { "bell", 1 }, { "lolly", 1 }, { "poppy", 3 },
}

function Terraces.plan(options: PlanOptions?): HillPlan
	local wish: PlanOptions = options or {}
	local count, rise, depth = wish.tiers or 5, wish.rise or 7, wish.depth or 17
	local inner, spread = wish.inner or 34, wish.degrees or 100
	local reach = inner + depth * (count - 1)
	local tiers: { Tier } = {}
	for index = 1, count do
		local radius = reach - depth * (index - 1)
		local rows = {}
		for line = 1, 2 do
			local along = radius - depth * (if line == 1 then 0.3 else 0.7)
			local points: { Vector3 } = {}
			for piece = 0, 12 do
				local degrees = (-0.5 + piece / 12) * (spread - 8)
				table.insert(points, v3(0, index * rise, reach) + S.around(along, degrees, 0).Position)
			end
			local choice = ROWS[(index * 2 + line - 3) % #ROWS + 1]
			table.insert(rows, { radius = along, kind = choice[1] :: string, variant = choice[2] :: number, points = points })
		end
		tiers[index] = {
			index = index,
			foot = (index - 1) * rise,
			top = index * rise,
			radius = radius,
			inner = radius - depth,
			stairs = (if index % 2 == 0 then -1 else 1) * spread * 0.28,
			rows = rows,
		}
	end
	return { reach = reach, degrees = spread, tiers = tiers }
end

-- Height of the finished hill in the space of the pivot: for the terrain, for props and for scattering.
-- Outside the fan it returns nil.
function Terraces.heightAt(plan: HillPlan, x: number, z: number): number?
	local dx, dz = x, z - plan.reach
	local distance = math.sqrt(dx * dx + dz * dz)
	local degrees = math.deg(math.atan2(dx, -dz))
	if math.abs(degrees) > plan.degrees / 2 or distance > plan.tiers[1].radius then
		return nil
	end
	local height = 0
	for _, tier in plan.tiers do
		if distance <= tier.radius then
			height = tier.top
		end
	end
	return height
end

export type HillOptions = PlanOptions & {
	seed: number?,
	fill: boolean?, -- true: plain slabs instead of terrain, for the gallery only
	flowers: Flowers.Lod?, -- nil = no flowers, only walls and water
	spin: boolean?, -- mill wheel at the lowest basin
}

-- One terrace of a plan. At most 160 parts without flowers.
function Terraces.tier(parent: Instance, frame: CFrame, plan: HillPlan, index: number, options: HillOptions?): Model
	local wish: HillOptions = options or {}
	local tier = plan.tiers[index]
	local rise = tier.top - tier.foot
	local seed = (wish.seed or 1) * 100 + index
	local model = S.model(parent, nth("Tier", index))
	model.ModelStreamingMode = Enum.ModelStreamingMode.Default
	local center = frame * at(0, 0, plan.reach)
	local foot = frame * at(0, tier.foot, 0)
	-- degrees that a width of so many studs takes on this arc
	local function wide(studs: number): number
		return math.deg(studs / tier.radius)
	end
	local gaps = {
		{ from = tier.stairs - wide(5.8), to = tier.stairs + wide(5.8) },
		{ from = -wide(2.5), to = wide(2.5) },
	}
	local wallAt = foot * at(0, 0, plan.reach - tier.radius)
	local wall = Terraces.wall(model, wallAt, { radius = tier.radius, degrees = plan.degrees, height = rise, gaps = gaps, seed = seed })
	local primary = wall.PrimaryPart :: BasePart

	-- Stairs: their upper end lies at the wall line, so they stand in front of it on the lower ground.
	local run = 1.6 * rise
	local stairsAt = center * S.around(tier.radius + run - 1.6, tier.stairs, tier.foot)
	Terraces.stairs(model, stairsAt, { height = rise })
	for _, side in { -1, 1 } do
		Terraces.planter(model, center * S.around(tier.radius - 1.4, tier.stairs + side * wide(8), tier.top - 1.2), { size = 4.4, seed = seed + side })
	end
	-- Water: canal over the terrace, then a fall into a small basin on the ground below.
	local reachIn = if index == #plan.tiers then tier.radius * 0.55 else tier.inner + 2.5
	local a = (center * S.around(reachIn, 0, tier.top + 0.5)).Position
	local b = (center * S.around(tier.radius - 0.6, 0, tier.top + 0.5)).Position
	WaterWorks.channel(model, { a, b })
	WaterWorks.spill(model, center * S.around(tier.radius + 0.6, 0, tier.foot + 0.3), { height = rise + 0.4, width = 3 })
	for _, side in { -1, 1 } do
		local plug = center * S.around(tier.radius - 1.1, side * wide(3.1), tier.foot + rise / 2 - 1.2)
		S.part(model, "Jamb", "Block", v3(2.4, rise + 3.4, 2.6), plug, C.cream, S.SOLID)
	end
	Terraces.bench(model, center * S.around(tier.radius - 5, -tier.stairs * 0.5, tier.top), { variant = index })
	if index == 1 then
		local pool = center * S.around(tier.radius + 5.5, 0, 0)
		WaterWorks.basin(model, pool, { diameter = 11, seed = seed })
		if wish.spin ~= false then
			WaterWorks.wheel(model, pool * at(0, 0.2, 0.5), { variant = 2, diameter = 6 })
		end
	end
	if wish.fill then
		for piece = 1, 14 do
			local degrees = (-0.5 + (piece - 0.5) / 14) * plan.degrees
			local deep = tier.radius - 1.4
			local width = 2 * deep * math.tan(math.rad(plan.degrees / 28)) + 0.2
			local size = if index == #plan.tiers then deep else tier.radius - tier.inner + 3
			S.part(model, nth("Fill", piece), "Block", v3(width, rise, size), center * S.around(deep - size / 2, degrees, tier.top - rise / 2 - 0.02 * (piece % 2)), C.field, S.SOLID)
		end
	end
	if wish.flowers then
		local rng = Random.new(seed)
		for _, row in tier.rows do
			local points: { Vector3 } = {}
			for _, point in row.points do
				table.insert(points, (frame * CFrame.new(point)).Position)
			end
			-- open where the canal runs, where the stairs come out, where the next stairs begin and at the bench
			local length = math.rad(plan.degrees - 8) * row.radius
			local function open(degrees: number, studs: number): { from: number, to: number }
				local middle = length / 2 + math.rad(degrees) * row.radius
				return { from = middle - studs, to = middle + studs }
			end
			local rowGaps = { open(0, 4.5), open(tier.stairs, 6) }
			if index < #plan.tiers then
				table.insert(rowGaps, open(plan.tiers[index + 1].stairs, 7))
			end
			if row == tier.rows[1] then
				table.insert(rowGaps, open(-tier.stairs * 0.5, 5))
			end
			Flowers.flowerRow(model, points, row.kind, rng, nil, { lod = wish.flowers, width = 3.6, variant = row.variant, gaps = rowGaps })
		end
	end
	return S.finish(model, primary, center * S.around(tier.radius, 0, tier.foot))
end

-- The whole hillside. The terrain below it must follow Terraces.heightAt of the same plan.
function Terraces.build(parent: Instance, frame: CFrame, options: HillOptions?): Model
	local wish: HillOptions = options or {}
	local plan = Terraces.plan(wish)
	local model = S.model(parent, "FlowerTerraces")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Default
	local primary: BasePart? = nil
	for index = 1, #plan.tiers do
		local tier = Terraces.tier(model, frame, plan, index, wish)
		primary = primary or tier.PrimaryPart
	end
	return S.finish(model, primary :: BasePart, frame)
end

return Terraces
