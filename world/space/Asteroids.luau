--!strict
-- Soft potato rocks for the asteroid garden and everywhere else, and the glowing gardens that grow on them.
-- Eight shapes drawn about 10 wide, carved once (balls joined, craters taken out) and stamped in every size and colour.
-- `at` is the middle, +Y the side where something grows. Nothing is solid. At most 8 parts (11 if CSG fails), garden pieces at most 40.
--
--   shapes  Potato, Bean, Peanut, Donut, Pear, Boomerang, Cheese, Clover
--   sizes   small 14, medium 42, large 110 studs
--   dress   plain (dark crater floors, pebbles), crystal, candy, garden

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

type Add = Forms.Add
export type Options = {
	shape: string?,
	size: ("small" | "medium" | "large")?,
	dress: ("plain" | "crystal" | "candy" | "garden")?,
	seed: number?,
}
export type GardenOptions = { kind: ("island" | "mushrooms" | "bells" | "lanternTree")?, scale: number?, seed: number? }

type Blob = { x: number, y: number, z: number, d: number }
type Rock = { balls: { Blob }, craters: { Blob } } -- the first ball lies in the middle, except for the donut

local V = Vector3.new
local S = Forms.SPACE
local WHITE, CREAM = Kit.WHITE, Kit.CREAM

local Asteroids = {}
Asteroids.SHAPES = { "Potato", "Bean", "Peanut", "Donut", "Pear", "Boomerang", "Cheese", "Clover" }
Asteroids.SIZES = { small = 14, medium = 42, large = 110 } :: { [string]: number }

local function b(x: number, y: number, z: number, d: number): Blob
	return { x = x, y = y, z = z, d = d }
end

local ROCKS: { [string]: Rock } = {
	Potato = {
		balls = { b(0, 0, 0, 7.6), b(2, 0.6, 0.4, 6), b(-2.2, -0.5, -0.3, 5.8) },
		craters = { b(-1.6, 1.2, -4.4, 3), b(3.2, 1, -3.6, 2), b(1.2, -1.4, 4.6, 3.2) },
	},
	Bean = {
		balls = { b(0, 0.6, 0, 7), b(2.3, -0.4, 0, 6.2), b(-2.3, -0.4, 0, 6.2) },
		craters = { b(-1.4, 1, -3.9, 2.6), b(3.2, -0.6, -3, 1.9), b(3, -1, 3.2, 2.2) },
	},
	Peanut = {
		balls = { b(0, 0, 0, 5.6), b(2.5, 0.3, 0, 6.4), b(-2.5, -0.2, 0, 5.8) },
		craters = { b(3.4, 0.6, -3.6, 2.6), b(-3, 0.4, -3, 1.9), b(-2.4, -1, 3.1, 2.2) },
	},
	Donut = { -- eight balls around a hole that is 27 studs wide at size large
		balls = {
			b(0, 3.7, 0, 4.7), b(2.6, 2.6, 0, 4.5), b(3.7, 0, 0, 4.8), b(2.6, -2.6, 0, 4.6),
			b(0, -3.7, 0, 4.9), b(-2.6, -2.6, 0, 4.6), b(-3.7, 0, 0, 4.7), b(-2.6, 2.6, 0, 4.5),
		},
		craters = { b(3.7, 0, -2.9, 2.2), b(-2.6, -2.6, -2.8, 2), b(-2.7, 2.5, 2.8, 2) },
	},
	Pear = {
		balls = { b(0, -1, 0, 7.6), b(0.3, 1.5, 0, 6), b(0.7, 3.2, 0.1, 4.2) },
		craters = { b(-1.4, -1, -4.2, 3), b(1.8, 1.6, -3, 1.9), b(0, -1.6, 4.2, 2.8) },
	},
	Boomerang = {
		balls = { b(0, 1.1, 0, 5.8), b(1.9, 0.5, 0, 5.4), b(3.5, -0.9, 0, 4.7), b(-1.9, 0.5, 0, 5.3), b(-3.4, -1.1, 0, 4.4) },
		craters = { b(0.4, 1.6, -3.4, 2.4), b(-3, 0.2, -2.8, 1.7), b(2.8, 0, 2.9, 2) },
	},
	Cheese = {
		balls = { b(0, 0, 0, 8.8) },
		craters = { b(-2, 2, -4.4, 3.2), b(2.4, -0.4, -4.6, 2.6), b(-1.6, -2.6, -3.9, 2.2), b(4.6, 1.8, 0, 2.8), b(-4.6, -0.6, 1.4, 3), b(1, 0.8, 5, 3.4) },
	},
	Clover = {
		balls = { b(0, 0, 0, 7), b(0, 1.8, 0.2, 5.6), b(1.9, -1.1, 0, 5.8), b(-1.9, -1.1, -0.1, 5.6) },
		craters = { b(0, 2.8, -2.9, 2), b(2.8, -1.4, -3, 2.2), b(-2.6, -1.6, 2.9, 2.2) },
	},
}

local function rawBalls(list: { Blob }): { BasePart }
	local parts: { BasePart } = {}
	for _, blob in list do
		table.insert(parts, Forms.rawBall(blob.d, blob.x, blob.y, blob.z))
	end
	return parts
end

-- Highest point of the drawing above (x, z), nil beside it.
local function topAt(rock: Rock, x: number, z: number): number?
	local best: number? = nil
	for _, blob in rock.balls do
		local left = (blob.d / 2) ^ 2 - (x - blob.x) ^ 2 - (z - blob.z) ^ 2
		if left > 0 then
			local top = blob.y + math.sqrt(left)
			if best == nil or top > best then
				best = top
			end
		end
	end
	return best
end

-- Upright frame on the rock at the drawing's (x, z), leaning a little outwards.
local function onTop(rock: Rock, scale: number, x: number, z: number, sink: number): CFrame
	local y = topAt(rock, x, z) or 0
	return CFrame.new(x * scale, (y - sink) * scale, z * scale) * CFrame.Angles(z * 0.16, 0, -x * 0.16)
end

-- Example: a large Potato: scale 110 / 10 = 11. Above (0, 0) the middle ball reaches y 3.8 -> a tree stands 41.8 over the middle.
function Asteroids.build(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local rng = Random.new(options.seed or 1)
	local shape = options.shape or Asteroids.SHAPES[rng:NextInteger(1, #Asteroids.SHAPES)]
	local rock = ROCKS[shape]
	assert(rock, `unknown asteroid shape {shape}`)
	local sizeName: string = options.size or "medium"
	local dress: string = options.dress or "plain"
	local scale = Asteroids.SIZES[sizeName] / 10
	local model = Forms.model(parent, `Asteroid_{shape}_{sizeName}`)
	local add = Forms.adder(model, at)
	local tone = if dress == "candy" then S.rockWarm elseif dress == "crystal" then S.rockDark else S.rock
	tone = Kit.mix(tone, S.dusk, rng:NextNumber(0, 0.25))

	local body: BasePart
	local carved = Forms.carving("Rock" .. shape, {
		smooth = 50,
		adds = function(): { BasePart }
			return rawBalls(rock.balls)
		end,
		cuts = function(): { BasePart }
			return rawBalls(rock.craters)
		end,
	})
	if carved then
		body = Forms.stamp(model, "Body", carved, Vector3.one * scale, at, tone)
	else
		local first: BasePart? = nil
		for index = 1, math.min(#rock.balls, 3) do -- the donut becomes half a ring, still a nice rock
			local blob = rock.balls[index]
			local part = add(`Body_0{index}`, "Ball", Vector3.one * blob.d * scale, CFrame.new(V(blob.x, blob.y, blob.z) * scale), tone)
			first = first or part
		end
		body = first :: BasePart
	end

	if dress == "crystal" then
		for index, item in { V(0, 4.6, 0), V(1.3, 3, 0.5), V(-1.2, 2.6, -0.6), V(0.5, 1.9, -1.2) } do
			local color = Forms.GLIMMER.crystals[(index + rng:NextInteger(0, 2)) % 3 + 1]
			local look: Forms.Look = if index == 2 then Forms.NEON else { reflectance = 0.08 }
			local foot = at * onTop(rock, scale, item.X, item.Z, 0.7) * CFrame.Angles(item.Z * 0.22, 0, -item.X * 0.22)
			Forms.crystal(model, `Crystal_0{index}`, foot, item.Y * 0.36 * scale, item.Y * scale, color, look)
		end
	elseif dress == "candy" then
		-- A swirl of cream with a cherry, and two sugar pearls.
		for index, share in { 1, 0.7, 0.4 } do
			local size = V(4.4 * share, 1.9, 4.4 * share) * scale
			local color = if index == 2 then Forms.POMPOM.dune else CREAM
			add(`Swirl_0{index}`, "Egg", size, onTop(rock, scale, 0, 0, 0.3 - (index - 1) * 1.05), color)
		end
		add("Cherry", "Ball", Vector3.one * 1.1 * scale, onTop(rock, scale, 0, 0, -2.9), S.rose, { reflectance = 0.1 })
		for index, x in { 2.1, -2.1 } do
			local color = Forms.POMPOM.puffs[rng:NextInteger(3, 4)]
			add(`Pearl_0{index}`, "Ball", Vector3.one * 1.3 * scale, onTop(rock, scale, x, -0.6, 0), color)
		end
	elseif dress == "garden" then
		add("Lawn", "Egg", V(5.8, 1.8, 4.8) * scale, onTop(rock, scale, 0, 0, 0.45), Forms.STATION.leaf)
		local tree = onTop(rock, scale, 0.4, 0.3, 0)
		add("Trunk", "Upright", V(0.6, 2.6, 0.6) * scale, tree * CFrame.new(0, 1.2 * scale, 0), CREAM)
		local crown = Forms.POMPOM.puffs[rng:NextInteger(1, 4)]
		add("Crown", "Ball", Vector3.one * 2.8 * scale, tree * CFrame.new(0, 3.1 * scale, 0), crown)
		add("CrownSide", "Ball", Vector3.one * 1.8 * scale, tree * CFrame.new(1.1 * scale, 2.3 * scale, 0.3 * scale), Kit.mix(crown, S.dusk, 0.2))
		add("Bush", "Ball", Vector3.one * 1.5 * scale, onTop(rock, scale, -1.5, -0.6, -0.1), Forms.POMPOM.meadowDark)
		add("Glow_01", "Ball", Vector3.one * 0.6 * scale, onTop(rock, scale, -0.7, -1.4, -0.5), S.lamp, Forms.NEON)
		add("Glow_02", "Ball", Vector3.one * 0.45 * scale, onTop(rock, scale, 1.4, -1.1, -0.5), S.teal, Forms.NEON)
	else
		if carved then
			for index = 1, 2 do
				local crater = rock.craters[index]
				-- On the bottom of the hole, seen from the middle of the ball that was cut.
				local hole = V(crater.x, crater.y, crater.z)
				local home = rock.balls[1]
				local inward = (V(home.x, home.y, home.z) - hole).Unit
				if shape == "Donut" or shape == "Peanut" then
					inward = V(0, 0, -math.sign(crater.z)) -- their middle is not behind the crater
				end
				local floor = Forms.outward((hole + inward * crater.d * 0.46) * scale, -inward)
				add(`CraterFloor_0{index}`, "Egg", V(crater.d * 0.72, 0.4, crater.d * 0.72) * scale, floor, S.rockDark)
			end
		end
		for index = 1, 2 do
			local out = Forms.direction(rng:NextNumber(-20, 40), rng:NextNumber(0, 360)) * 6.6 * scale
			add(`Pebble_0{index}`, "Ball", Vector3.one * rng:NextNumber(0.6, 1.1) * scale, CFrame.new(out), tone)
		end
	end

	Kit.setPivot(model, body, at)
	if dress == "garden" then
		Forms.motion(model, { bob = scale * 0.4, bobSeconds = rng:NextNumber(7, 11) })
	else
		Forms.motion(model, { spin = rng:NextNumber(1.5, 5) * (if rng:NextNumber() < 0.5 then -1 else 1) * (if sizeName == "large" then 0.4 else 1) })
	end
	return model
end

-- Gardens ------------------------------------------------------------------------------------
-- `at` is the ground, +Y up. Sizes at scale 1: island 60 wide, the others about 20.

local function mushroom(add: Add, name: string, foot: CFrame, size: number, cap: Color3)
	add(name .. "Stem", "Upright", V(size * 0.24, size, size * 0.24), foot * CFrame.new(0, size * 0.45, 0), CREAM)
	add(name .. "Glow", "Egg", V(size * 0.72, size * 0.2, size * 0.72), foot * CFrame.new(0, size * 0.86, 0), S.lamp, Forms.NEON)
	add(name .. "Cap", "Egg", V(size, size * 0.56, size), foot * CFrame.new(0, size, 0), cap)
	add(name .. "Dot", "Egg", V(size * 0.26, size * 0.12, size * 0.26), foot * CFrame.new(size * 0.12, size * 1.25, -size * 0.12), WHITE)
end

-- A stalk of four eggs that bends over, with a glowing bell at its end.
local function bell(add: Add, name: string, foot: CFrame, size: number, color: Color3)
	local frame = foot
	for index = 1, 4 do
		local long = size * 0.32
		add(`{name}Stalk_{index}`, "Egg", V(size * 0.09, long * 1.25, size * 0.09), frame * CFrame.new(0, long / 2, 0), Forms.STATION.leaf)
		frame *= CFrame.new(0, long, 0) * Forms.turn(-34, 0, 0)
	end
	local hang = CFrame.new(frame.Position)
	add(name .. "Bell", "Egg", V(size * 0.42, size * 0.46, size * 0.42), hang * CFrame.new(0, -size * 0.16, 0), color)
	add(name .. "Light", "Ball", Vector3.one * size * 0.24, hang * CFrame.new(0, -size * 0.36, 0), S.lamp, Forms.NEON)
end

local function lanternTree(add: Add, foot: CFrame, size: number, rng: Random)
	local top = foot
	for index = 1, 4 do
		local long = size * 0.2
		add(`Trunk_0{index}`, "Egg", V(size * 0.17 / index ^ 0.4, long * 1.5, size * 0.17 / index ^ 0.4), top * CFrame.new(0, long * 0.5, 0), S.haze)
		top *= CFrame.new(0, long, 0) * Forms.turn(0, 0, if index % 2 == 0 then 12 else -9)
	end
	for index, puff in { V(0, 0.1, 0.5), V(0.27, -0.02, 0.36), V(-0.27, 0, 0.38), V(0.02, -0.03, 0.34) } do
		local z = if index == 4 then -0.26 else 0
		local color = if index == 1 then Forms.GLIMMER.crystals[2] else S.dusk
		add(`Crown_0{index}`, "Ball", Vector3.one * puff.Z * size, top * CFrame.new(V(puff.X, puff.Y, z) * size), color)
	end
	for index = 1, 7 do -- lanterns under the crown
		local spot = CFrame.new(top.Position) * Forms.around(index * 51 + rng:NextNumber(-9, 9), size * rng:NextNumber(0.26, 0.4), -size * rng:NextNumber(0.2, 0.3))
		add(`Lantern_0{index}`, "Egg", V(size * 0.07, size * 0.1, size * 0.07), spot, if index % 2 == 0 then S.teal else S.lamp, Forms.NEON)
	end
end

function Asteroids.garden(parent: Instance, at: CFrame, opts: GardenOptions?): Model
	local options: GardenOptions = opts or {}
	local rng = Random.new(options.seed or 5)
	local kind: string = options.kind or "island"
	local scale = options.scale or 1
	local model = Forms.model(parent, "Garden_" .. kind)
	-- Everything below is written at scale 1.
	local add: Add = function(name, shape, size, offset, color, look)
		local frame = at * CFrame.new(offset.Position * scale) * offset.Rotation
		local part = Kit.part(model, name, shape, size * scale, frame, color, look)
		part.CastShadow = false
		return part
	end
	local root: Part
	if kind == "mushrooms" then
		root = add("Soil", "Egg", V(20, 5, 18), CFrame.identity, Forms.STATION.leaf)
		mushroom(add, "Big", CFrame.new(0, 1.6, 0) * Forms.turn(0, 0, 4), 14, S.rose)
		mushroom(add, "Middle", CFrame.new(-6.4, 1, -2) * Forms.turn(4, 0, 12), 8.4, Forms.GLIMMER.crystals[1])
		mushroom(add, "Small", CFrame.new(5.6, 1, -4.6) * Forms.turn(-6, 0, -10), 5.4, S.teal)
	elseif kind == "bells" then
		root = add("Soil", "Egg", V(18, 5, 18), CFrame.identity, Forms.STATION.leaf)
		bell(add, "A", CFrame.new(0, 1.6, 2), 15, S.teal)
		bell(add, "B", CFrame.new(-4, 1.2, 0) * Forms.turn(0, 55, 0), 11, Forms.GLIMMER.crystals[2])
		bell(add, "C", CFrame.new(4, 1.2, 0) * Forms.turn(0, -60, 0), 9, S.rose)
	elseif kind == "lanternTree" then
		root = add("Soil", "Egg", V(20, 5, 18), CFrame.identity, Forms.STATION.leaf)
		lanternTree(add, CFrame.new(0, 1.4, 0), 26, rng)
	else
		root = add("Lawn", "Egg", V(60, 12, 52), CFrame.new(0, -2, 0), Forms.STATION.leaf)
		add("Rock_01", "Egg", V(56, 30, 48), CFrame.new(0, -11, 0), S.rock)
		add("Rock_02", "Egg", V(34, 34, 30), CFrame.new(3, -19, 1), S.rockDark)
		add("Rock_03", "Egg", V(15, 22, 14), CFrame.new(-1, -36, 0), S.rock)
		add("Pond", "Egg", V(20, 3, 16), CFrame.new(-13, 2.6, -8), Forms.POMPOM.lake, { reflectance = 0.2 })
		lanternTree(add, CFrame.new(10, 2.6, 6), 34, rng)
		mushroom(add, "Mush", CFrame.new(-17, 1.6, 9) * Forms.turn(0, 0, 8), 11, S.rose)
		bell(add, "Bell", CFrame.new(1, 3, -12) * Forms.turn(0, 150, 0), 11, S.teal)
		for index = 1, 6 do -- water drops that fall off the edge of the pond and never arrive
			local drop = CFrame.new(-22 - index * 0.6, 1 - index * 5, -14)
			add(`Drop_0{index}`, "Egg", V(2.6, 4.4, 2.6) * (1 - index * 0.11), drop, Forms.POMPOM.lake, Forms.pale(index * 0.12))
		end
	end
	Kit.setPivot(model, root, at)
	Forms.motion(model, { sway = 1.5, swayAxis = "Z", swaySeconds = 9, swayPhase = rng:NextNumber() })
	return model
end

return Asteroids
