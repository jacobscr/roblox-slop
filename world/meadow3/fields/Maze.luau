--!strict
-- The Sunken Maze: three rings of round-topped hedge around a fountain garden, with arches over the ways in, peek
-- holes, four hedge aliens and a flat stage in the middle for a catch spot.
--
-- DIMENSIONS (studs)
--   hedge        7 high, 2.4 thick, top is half round, pieces about 11 long with a pillowy crest: 2 parts each
--   rings        radius 15, 23.4 and 31.8, so the lanes are 6 wide between the leaves; Ø 66 in all
--   ways in      inner ring at 180, middle at 64 and 296, outer at 10 (front), 130 and 250 degrees
--   fountain     SpotDisc Ø 14, 0.45 high, inside a ring of water from radius 7.3 to 10; one crossing at 180
--   sculptures   7 to 9 high: Blibbo, Hummbo, Tuftle, Starling; at most 11 parts each
--   depth        the maze sits in a hollow: pass heightAt and every piece finds its own ground, or keep it level
--
-- WORKED EXAMPLE: middle ring, radius 23.4, 14 pieces, step 25.7 degrees. Chord 2 * 23.4 * tan(12.86) = 10.7.
-- The pieces stand at 12.9, 38.6, 64.3 ... degrees. The way in at 64.3 falls on piece 3, which stays out; its two
-- neighbours end 10.7 - 0.4 = 10.3 studs apart, the arch (legs 9 apart) fills that to 6.2 studs of free way.

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn, nth = S.at, S.turn, S.nth

local Maze = {}

local HEDGE = S.mix(C.forest, S.LEAF, 0.35)
local HEDGE_TOP = S.mix(S.LEAF, C.field, 0.35)
local HEDGE_DARK = S.mix(C.forest, S.INK, 0.12)
local HIGH = 7

-- Hedge piece 9 long. Shallow bulges on both faces break up the plate; they belong to the same part.
local BODY = S.recipe("FieldsHedgeBody", 100, {
	{ shape = "Block", size = v3(9, 8, 2.3), at = at(0, 3, 0) },
	{ shape = "Puff", size = v3(4.2, 5.2, 3.2), at = at(-2.3, 2.2, 0) },
	{ shape = "Puff", size = v3(3.8, 4.4, 3.1), at = at(1.2, 4.6, 0) },
	{ shape = "Puff", size = v3(3.2, 3.6, 3.2), at = at(2.9, 1.4, 0) },
}, true)
-- Hedge piece 9 x 7 x 2.4 with a round hole at eye height. The hull keeps it solid: players look, not climb.
local PEEK = S.recipe("FieldsHedgePeek", 30, {
	{ shape = "Block", size = v3(9, 7, 2.4), at = at(0, 3.5, 0) },
	{ shape = "Front", size = v3(2.8, 2.8, 4), at = at(0, 4.3, 0), cut = true },
}, true)

-- Crest 9 long: soft pillows of uneven size, so the hedge ends in a cloud line and not in a tube.
local CREST = S.recipe("FieldsHedgeCrest", 100, {
	{ shape = "Puff", size = v3(3.9, 3.4, 3.4), at = at(-2.9, 0, 0) },
	{ shape = "Puff", size = v3(4.4, 4.2, 3.6), at = at(0.2, 0.05, 0.05) },
	{ shape = "Puff", size = v3(3.8, 3, 3.3), at = at(3.1, -0.05, -0.05) },
	{ shape = "Block", size = v3(9, 1.4, 2.7), at = at(0, -0.4, 0) },
}, true)

export type HedgeOptions = { length: number?, peek: boolean?, seed: number?, bloom: boolean? }

-- Straight hedge piece along X. 2 parts, with a peek hole or a blossom 2 more.
function Maze.hedge(parent: Instance, frame: CFrame, options: HedgeOptions?): Model
	local wish: HedgeOptions = options or {}
	local long = wish.length or 9
	local model = S.model(parent, "Hedge")
	local flip = if (wish.seed or 0) % 2 == 0 then 0 else 180
	local body: BasePart
	if wish.peek then
		body = S.fused(model, "Body", PEEK, v3(long / 9, 1, 1), frame, HEDGE, S.SOLID)
		S.blossom(model, "PeekBloom", frame * at(1.5, 5.5, -1.3) * turn(-90, 0, 0), 1.8, C.white, C.pink)
	else
		body = S.fused(model, "Body", BODY, v3(long / 9, 1, 1), frame * turn(0, flip, 0), HEDGE, S.SOLID)
	end
	S.fused(model, "Top", CREST, v3((long + 0.5) / 9, 1, 1), frame * at(0, HIGH, 0) * turn(0, flip, 0), HEDGE_TOP, S.SOLID)
	if wish.bloom then
		-- white blossoms mark the right side: follow them and you reach the middle
		S.blossom(model, "GuideBloom", frame * at(0, 4.6, -1.65) * turn(-90, 0, 0), 2, C.white, C.pink)
	end
	return S.finish(model, body, frame)
end

export type ArchOptions = { width: number?, variant: number? }

-- Half circle of five soft rolls, radius 4.5, lying in the XY plane around the origin.
local function rolls(): { S.Solid }
	local solids: { S.Solid } = {}
	for index = 1, 5 do
		local a, b = math.rad(180 - (index - 1) * 36), math.rad(180 - index * 36)
		local from, to = v3(math.cos(a), math.sin(a), 0) * 4.5, v3(math.cos(b), math.sin(b), 0) * 4.5
		local place, length = S.between(from, to)
		table.insert(solids, { shape = "Front", size = v3(2.8, 2.8, length + 0.9), at = place })
	end
	return solids
end
local BOW = S.recipe("FieldsHedgeBow", 50, rolls())

-- Green gate over a way in, 6.2 wide inside, 11 high. 4 parts.
function Maze.arch(parent: Instance, frame: CFrame, options: ArchOptions?): Model
	local wish: ArchOptions = options or {}
	local half = (wish.width or 6.2) / 2 + 1.4
	local tone = ({ C.coral, C.lilac, C.pink })[((wish.variant or 1) - 1) % 3 + 1]
	local model = S.model(parent, "HedgeArch")
	local first: BasePart? = nil
	for _, side in { -1, 1 } do
		local leg = S.part(model, "Leg", "Upright", v3(3, 9, 3), frame * at(side * half, 3, 0), HEDGE, S.SOLID)
		first = first or leg
	end
	S.fused(model, "Bow", BOW, v3(half / 4.5, half / 4.5, 1.15), frame * at(0, 7, 0), HEDGE_TOP)
	S.fused(model, "Heart", S.HEART, v3(3.2, 3.2, 18), frame * at(0, 7 + half, 0), tone)
	return S.finish(model, first :: BasePart, frame)
end

local POOL_RIM = S.recipe("FieldsPoolRim", 50, S.ringOf(6, 10.6, function(ring): S.Solid
	return { shape = "Side", size = v3(5.6, 1.7, 1.7), at = ring }
end))
local function bow(): { S.Solid }
	local solids: { S.Solid } = {}
	local previous = v3(0, 0, 0)
	for piece = 1, 4 do
		local t = piece / 4
		local point = v3(7.4 * t, 9 * t * (1 - t) - 3.9 * t, 1.6 * t * (1 - t) * 4 * 0.5)
		local place, length = S.between(previous, point)
		table.insert(solids, { shape = "Front", size = v3(0.75 - 0.08 * piece, 0.75 - 0.08 * piece, length + 0.2), at = place })
		previous = point
	end
	return solids
end
local JET = S.recipe("FieldsJet", 50, bow())

-- The garden in the middle. The part SpotDisc is the flat stage, Ø 14, its top 0.45 above the pivot.
function Maze.fountain(parent: Instance, frame: CFrame, _options: any?): Model
	local model = S.model(parent, "MazeFountain")
	local floor = S.part(model, "Pool", "Upright", v3(22.6, 1.6, 22.6), frame * at(0, -0.95, 0), C.deep, S.SOLID)
	S.part(model, "PoolWater", "Upright", v3(20.6, 0.5, 20.6), frame * at(0, -0.05, 0), C.water, S.WATER)
	local disc = S.part(model, "SpotDisc", "Upright", v3(14, 1.4, 14), frame * at(0, -0.25, 0), C.cream, S.SOLID)
	S.part(model, "SpotRim", "Upright", v3(14.7, 1.2, 14.7), frame * at(0, -0.3, 0), C.raspberry, S.SOLID)
	for index = 1, 2 do -- rim of the pool in two colours, each a union of six rolls
		S.fused(model, nth("PoolRim", index), POOL_RIM, 1, frame * at(0, 0.3, 0) * turn(0, index * 30 - 15, 0), if index == 1 then C.stone else C.cream, { collide = false })
	end
	S.part(model, "Crossing", "Block", v3(5, 0.7, 5.2), frame * S.around(9.6, 180, 0.87), S.mix(C.sand, C.cream, 0.4), S.SOLID)
	-- four buds in the pool spit water in a bow over to the next one
	for index = 1, 4 do
		local degrees = 45 + (index - 1) * 90
		local bud = frame * S.around(9, degrees, 0)
		S.part(model, nth("Bud", index), "Egg", v3(2.3, 4.2, 2.3), bud * at(0, 1.6, 0), if index % 2 == 0 then C.lilac else C.pink)
		S.part(model, nth("BudTip", index), "Ball", Vector3.one * 1.1, bud * at(0, 3.8, 0), C.cream)
		-- one bow of water, drawn from the bud down to the right
		local flip = if index % 2 == 0 then 180 else 0
		S.fused(model, nth("Jet", index), JET, 1, bud * at(0, 3.9, 0) * turn(0, flip, 0), S.mix(C.water, C.white, 0.4), S.WATER)
	end
	S.part(model, "Bloom", "Upright", v3(5, 0.24, 5), frame * at(0, 0.4, 0), C.pink) -- inlay, level with the disc
	disc:SetAttribute("SpotRadius", 7)
	S.finish(model, floor, frame)
	return model
end

-- Hedge aliens -----------------------------------------------------------------------------

local function plinth(model: Model, frame: CFrame): BasePart
	return S.part(model, "Plinth", "Upright", v3(5.4, 1.8, 5.4), frame * at(0, 0.3, 0), C.cream, S.SOLID)
end

local function face(model: Model, frame: CFrame, gap: number, size: number)
	S.eyes(model, frame, gap, size)
end

local SCULPTURES: { (model: Model, frame: CFrame) -> () } = {
	function(model, frame) -- Blibbo: a blob with two feelers
		S.part(model, "Body", "Egg", v3(6, 5.2, 5.6), frame * at(0, 3.6, 0), HEDGE_TOP, S.SOLID)
		for _, side in { -1, 1 } do
			local tip = v3(side * 1.9, 8, 0)
			S.bar(model, "Feeler", "Front", frame, v3(side * 0.9, 5.6, 0), tip, 0.6, HEDGE_DARK)
			S.part(model, "FeelerBall", "Ball", Vector3.one * 1.4, frame * CFrame.new(tip), C.pink)
		end
		face(model, frame * at(0, 3.5, -2.72), 2.3, 1.2)
	end,
	function(model, frame) -- Hummbo: round, striped, with wings
		S.part(model, "Body", "Ball", Vector3.one * 5.4, frame * at(0, 4, 0), HEDGE_TOP, S.SOLID)
		S.part(model, "Stripe", "Upright", v3(5.3, 1, 5.3), frame * at(0, 5.3, 0) * turn(-14, 0, 0) * at(0, -0.1, 0.2), HEDGE_DARK)
		for _, side in { -1, 1 } do
			S.part(model, "Wing", "Egg", v3(3.6, 5, 0.9), frame * at(side * 3.2, 6.1, 1.4) * turn(0, side * -20, side * -34), C.white)
		end
		S.part(model, "Bow", "Ball", Vector3.one * 1.5, frame * at(0, 6.9, -0.4), C.coral)
		face(model, frame * at(0, 3.7, -2.62), 2.2, 1.2)
	end,
	function(model, frame) -- Tuftle: a bean with a leaf on its head and small feet
		S.part(model, "Body", "Egg", v3(4.6, 6.4, 4.4), frame * at(0, 4, 0), HEDGE_TOP, S.SOLID)
		S.part(model, "Belly", "Egg", v3(3.4, 3.4, 1.6), frame * at(0, 2.8, -1.65), S.mix(HEDGE_TOP, C.cream, 0.5))
		for _, side in { -1, 1 } do
			S.part(model, "Foot", "Egg", v3(1.7, 1.2, 2.2), frame * at(side * 1.2, 1.5, -1.7), HEDGE_DARK)
		end
		S.fused(model, "Leaf", S.LEAF_FLAT, v3(3.25, 3, 3.8), frame * at(0, 7, 0.4) * turn(28, 0, 0), HEDGE_DARK)
		face(model, frame * at(0, 4.7, -2.12), 1.9, 1.15)
	end,
	function(model, frame) -- a star with round points
		S.part(model, "Body", "Ball", Vector3.one * 4.4, frame * at(0, 4.6, 0), HEDGE_TOP, S.SOLID)
		for index = 1, 5 do
			local point = frame * at(0, 4.6, 0) * turn(0, 0, index * 72) * at(0, 2.5, 0.2)
			S.part(model, nth("Point", index), "Egg", v3(2.7, 3.8, 2.4), point, if index == 5 then HEDGE_TOP else HEDGE)
		end
		face(model, frame * at(0, 4.5, -2.12), 1.9, 1.15)
	end,
}

-- variant 1 to 4. At most 11 parts. Pivot under the plinth, front -Z.
function Maze.sculpture(parent: Instance, frame: CFrame, options: { variant: number? }?): Model
	local wish: { variant: number? } = options or {}
	local variant = ((wish.variant or 1) - 1) % #SCULPTURES + 1
	local model = S.model(parent, "HedgeAlien")
	local base = plinth(model, frame)
	SCULPTURES[variant](model, frame)
	return S.finish(model, base, frame)
end

-- The whole maze ------------------------------------------------------------------------------

local RINGS = {
	{ radius = 15, pieces = 9, ways = { 180 } },
	{ radius = 23.4, pieces = 14, ways = { 64.3, 295.7 } },
	{ radius = 31.8, pieces = 18, ways = { 10, 130, 250 } },
}

export type Options = { heightAt: S.HeightAt?, sculptures: boolean? }

-- Pivot = middle of the maze on its floor. 159 parts.
function Maze.build(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local model = S.model(parent, "SunkenMaze")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Default
	local function grounded(place: CFrame): CFrame
		local world = frame * place
		if wish.heightAt then
			local y = wish.heightAt(world.X, world.Z)
			return world + v3(0, y - world.Y, 0)
		end
		return world
	end
	local garden = Maze.fountain(model, frame)
	for number, ring in RINGS do
		local step = 360 / ring.pieces
		local chord = 2 * ring.radius * math.tan(math.rad(step / 2))
		for index = 1, ring.pieces do
			local degrees = (index - 0.5) * step
			local open = false
			for _, way in ring.ways do
				local away = math.abs((degrees - way + 180) % 360 - 180)
				open = open or math.rad(away) * ring.radius < 4.5
			end
			if not open then
				local peek = number > 1 and index % 9 == 2
				Maze.hedge(model, grounded(S.around(ring.radius, degrees, 0)), { length = chord + 0.4, peek = peek, seed = index, bloom = number == 3 and index % 16 == 1 })
			end
		end
	end
	-- dead ends between the rings: whoever turns the wrong way has to go back
	for index, stop in { { 19.2, 20 }, { 27.6, 345 }, { 27.6, 95 } } do
		local wall = grounded(S.around(stop[1], stop[2], 0) * turn(0, 90, 0))
		Maze.hedge(model, wall, { length = 6.4 }).Name = nth("DeadEnd", index)
	end
	for index, degrees in { 10, 130, 250 } do
		Maze.arch(model, grounded(S.around(31.8, degrees, 0)), { variant = index })
	end
	if wish.sculptures ~= false then
		for index = 1, 4 do -- they look into the lanes from outside the ring
			local degrees = ({ 34, 104, 178, 300 })[index]
			Maze.sculpture(model, grounded(S.around(37.5, degrees, 0)), { variant = index })
		end
	end
	return S.finish(model, garden.PrimaryPart :: BasePart, frame)
end

return Maze
