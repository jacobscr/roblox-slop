--!strict
-- Small things of Pip Village: 13 families, each with 3 or more forms (opts.variant, or opts.seed picks one).
-- Every builder: (parent, at, opts?) -> Model, pivot on the ground, front -Z. At most 14 parts, most 4 to 9.
-- Bunting, fences, bridges and stepping stones also have a form that runs between two points (`*Between`).
--
-- Sizes (studs): lantern 5 .. 8 high, street lamp 11 .. 13, bench 6 wide with seat at y 1.6, fence 1 field = 7 long and
-- 3.4 high, gate 11 wide (opening 8), signpost 8, tub 3.5 .. 6 wide, crate 3, bridge 16 x 6 and 2.2 high in the middle,
-- mailbox 4.6, well D 7 and 9.5 high, cart 7 x 4.
--
-- Worked example, bridge: five planks on the arc y = 2.2 * sin(pi * t). First plank from (0, 0) to (3.2, 1.29):
-- atan(1.29 / 3.2) = 22 degrees, below the limit of 35.

local Kit = require(script.Parent.Parent.Parent.Kit)
local Shape = require(script.Parent.Shape)

type Maker = Shape.Maker
type Options = Shape.Options

local C = Shape.C
local v3 = Vector3.new
local at3 = CFrame.new
local light = Shape.light
local around, polar = Shape.around, Shape.polar
local rad = math.rad

local NEON = { material = Enum.Material.Neon }
local TONES = { C.coral, C.lilac, C.water, C.pink, C.grass }

local Props = {}

local function tone(opts: Options?, index: number): Color3
	return if opts and opts.color then opts.color else Shape.pick(TONES, index)
end
local function second(opts: Options?, index: number): Color3
	return if opts and opts.accent then opts.accent else Shape.pick(TONES, index + 2)
end

-- The `*Between` forms have their pivot at the first point; the gallery forms get it in the middle.
local function onGround(model: Model, at: CFrame): Model
	Kit.setPivot(model, model.PrimaryPart :: BasePart, at)
	return model
end

-- Lights -----------------------------------------------------------------------

-- 1 bell flower on a bent stalk, 2 paper ball in a frame, 3 three glowing mushrooms.
function Props.lantern(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local color = tone(opts, variant)
	local make = Shape.start(parent, "Lantern", at)
	local primary: BasePart
	if variant == 1 then
		primary = make.add("Foot", "Egg", v3(2.2, 1.2, 2.2), at3(0, 0.1, 0), C.forest)
		Shape.limb(make, "Stalk", { v3(0, 0, 0), v3(0, 5.4, 0), v3(0, 6.7, -0.8), v3(0, 6.6, -2.1) }, 0.6, 0.6, C.forest)
		make.add("Bell", "Egg", v3(2.6, 2.6, 2.6), at3(0, 5.5, -2.1), color)
		make.add("BellRim", "Upright", v3(2.9, 0.5, 2.9), at3(0, 4.9, -2.1), light(color, 0.45))
		Shape.lamp(make.add("Lamp", "Ball", Vector3.one * 1.4, at3(0, 4.4, -2.1), Shape.LAMP, NEON), 14)
	elseif variant == 2 then
		primary = make.add("Foot", "Upright", v3(2.6, 0.9, 2.6), at3(0, 0.3, 0), color, Shape.SOLID)
		make.add("Post", "Upright", v3(0.8, 3, 0.8), at3(0, 2, 0), C.cream)
		make.add("Dish", "Upright", v3(2.4, 0.5, 2.4), at3(0, 3.4, 0), color)
		Shape.lamp(make.add("Lamp", "Ball", Vector3.one * 2.6, at3(0, 4.7, 0), Shape.LAMP, NEON), 16)
		make.add("Hat", "Egg", v3(3.2, 1.5, 3.2), at3(0, 6, 0), color)
		make.add("Knob", "Ball", Vector3.one * 0.7, at3(0, 6.9, 0), C.cream)
	else
		primary = make.add("StemA", "Upright", v3(1, 4.4, 1), at3(0, 2, 0), C.cream)
		Shape.lamp(make.add("CapA", "Egg", v3(3.6, 2.2, 3.6), at3(0, 4.4, 0), light(color, 0.2), NEON), 14)
		make.add("StemB", "Upright", v3(0.8, 2.6, 0.8), at3(1.6, 1.1, -0.6), C.cream)
		Shape.lamp(make.add("CapB", "Egg", v3(2.6, 1.6, 2.6), at3(1.6, 2.6, -0.6), Shape.LAMP, NEON))
		make.add("StemC", "Upright", v3(0.7, 1.8, 0.7), at3(-1.3, 0.7, -0.9), C.cream)
		make.add("CapC", "Egg", v3(2.1, 1.3, 2.1), at3(-1.3, 1.8, -0.9), light(color, 0.35))
	end
	return Shape.finish(make, primary)
end

-- A bubble with a light inside. 1 straight, 2 shepherd's crook, 3 twins.
function Props.streetLamp(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local color = tone(opts, variant + 1)
	local make = Shape.start(parent, "BubbleLamp", at)
	make.add("Foot", "Egg", v3(3, 1.8, 3), at3(0, 0.2, 0), color)
	local high = if variant == 2 then 9.5 else 8.6
	local post = make.add("Post", "Upright", v3(0.9, high, 0.9), at3(0, high / 2, 0), C.cream, Shape.SOLID)
	make.add("Ring", "Upright", v3(1.5, 0.6, 1.5), at3(0, 3, 0), color)
	local function bubble(suffix: string, place: CFrame, size: number)
		local shell = make.add("Bubble" .. suffix, "Ball", Vector3.one * size, place, Shape.BUBBLE, Shape.GLASS)
		Shape.lamp(make.add("Light" .. suffix, "Ball", Vector3.one * size * 0.5, place, Shape.LAMP, NEON), if suffix == "B" then nil else 24)
		shell.CastShadow = false
	end
	if variant == 1 then
		make.add("Cup", "Egg", v3(2.6, 1.4, 2.6), at3(0, 8.8, 0), color)
		bubble("A", at3(0, 10.8, 0), 3.8)
	elseif variant == 2 then
		Shape.limb(make, "Crook", { v3(0, 9.4, 0), v3(0, 11.4, -1), v3(0, 11.7, -2.8) }, 0.8, 0.8, C.cream)
		make.add("Cap", "Egg", v3(2.6, 1.2, 2.6), at3(0, 11, -3.2), color)
		bubble("A", at3(0, 9.2, -3.2), 3.4)
	else
		make.add("Yoke", "Side", v3(4.6, 0.8, 0.8), at3(0, 8.4, 0), C.cream)
		bubble("A", at3(-2.4, 10, 0), 3)
		bubble("B", at3(2.4, 10, 0), 3)
		make.add("Tip", "Ball", Vector3.one * 1.4, at3(0, 9.2, 0), color)
	end
	return Shape.finish(make, post)
end

-- Sitting ----------------------------------------------------------------------

-- 1 log with cushions, 2 rounded sofa bench, 3 toadstool table with three stools.
function Props.bench(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local color = tone(opts, variant)
	local make = Shape.start(parent, "Bench", at)
	local function seat(name: string, x: number, y: number, z: number, yaw: number)
		local part = Kit.seat(make.model, name, v3(2.2, 0.4, 1.8), at * at3(x, y, z) * CFrame.Angles(0, rad(yaw), 0), color)
		part.Transparency = 1
		part.CastShadow = false
	end
	local primary: BasePart
	if variant == 1 then
		primary = make.add("Log", "Side", v3(7, 2, 2), at3(0, 0.6, 0), C.bark, Shape.SOLID)
		for _, side in { -1, 1 } do
			local suffix = if side < 0 then "L" else "R"
			make.add("Cut" .. suffix, "Side", v3(0.3, 1.6, 1.6), at3(3.45 * side, 0.6, 0), light(C.bark, 0.6))
			make.add("Cushion" .. suffix, "Egg", v3(2.8, 0.9, 2.2), at3(1.6 * side, 1.7, 0), if side < 0 then color else second(opts, variant))
			seat("Seat" .. suffix, 1.6 * side, 1.75, 0, 0)
		end
		make.add("Sprig", "Egg", v3(1.2, 1, 1.6), at3(3, 1.6, 0.6), C.grass)
	elseif variant == 2 then
		primary = make.add("Base", "Block", v3(6.6, 0.7, 2.4), at3(0, 1.3, 0), Shape.WOOD, Shape.SOLID)
		make.add("Back", "Side", v3(6.8, 1.5, 1.5), at3(0, 2.9, 1.1), color, Shape.SOLID)
		make.add("Soft", "Egg", v3(6.6, 0.9, 2.6), at3(0, 1.7, -0.1), light(color, 0.45))
		for _, side in { -1, 1 } do
			local suffix = if side < 0 then "L" else "R"
			make.add("Leg" .. suffix, "Upright", v3(1, 1.4, 1), at3(2.6 * side, 0.5, 0), C.cream)
			make.add("Arm" .. suffix, "Front", v3(1.5, 1.5, 3), at3(3.6 * side, 1.9, 0), color, Shape.SOLID)
			seat("Seat" .. suffix, 1.5 * side, 1.8, -0.2, 0)
		end
	else
		primary = make.add("TableLeg", "Upright", v3(1.4, 2.8, 1.4), at3(0, 1.2, 0), C.cream, Shape.SOLID)
		make.add("TableTop", "Upright", v3(5, 0.6, 5), at3(0, 2.8, 0), light(color, 0.5), Shape.SOLID)
		make.add("TableRim", "Upright", v3(5.4, 0.4, 5.4), at3(0, 2.65, 0), color)
		for index = 1, 3 do
			local place = polar(index * 120, 4, 0)
			make.add(`Stool_0{index}`, "Upright", v3(1, 1.4, 1), at3(place + v3(0, 0.5, 0)), C.cream, Shape.SOLID)
			make.add(`StoolCap_0{index}`, "Egg", v3(2.4, 1.1, 2.4), at3(place + v3(0, 1.4, 0)), second(opts, index))
			seat(`Seat_{index}`, place.X, 1.7, place.Z, 180 - index * 120)
		end
	end
	return Shape.finish(make, primary)
end

-- Edges ------------------------------------------------------------------------

-- One field of fence between two ground points. 1 round pickets, 2 two soft rails, 3 rope between mushrooms.
local function field(make: Maker, a: Vector3, b: Vector3, variant: number, color: Color3, index: number, last: boolean)
	local long = (b - a).Magnitude
	local frame = Shape.along(a, b) * CFrame.Angles(0, rad(90), 0) -- X runs along the fence, `a` at +X
	local function post(x: number, suffix: string)
		if variant == 3 then
			make.add("Stem" .. suffix, "Upright", v3(1, 3, 1), frame * at3(x, 1.1, 0), C.cream, Shape.SOLID)
			make.add("Cap" .. suffix, "Egg", v3(2.4, 1.5, 2.4), frame * at3(x, 2.8, 0), color)
		else
			make.add("Post" .. suffix, "Upright", v3(1.1, 3.8, 1.1), frame * at3(x, 1.5, 0), C.cream, Shape.SOLID)
			make.add("Knob" .. suffix, "Ball", Vector3.one * 1.4, frame * at3(x, 3.6, 0), color)
		end
	end
	post(long / 2, `_{index}`)
	if last then
		post(-long / 2, `_{index + 1}`)
	end
	if variant == 1 then
		make.add(`Rail_{index}`, "Block", v3(long, 0.7, 0.5), frame * at3(0, 1.4, 0.35), light(color, 0.5), Shape.SOLID)
		for picket = 1, 3 do
			local high = if picket == 2 then 3 else 2.5
			make.add(`Picket_{index}_{picket}`, "Egg", v3(1.4, high * 1.25, 0.8), frame * at3((picket - 2) * long / 4, high / 2 - 0.1, 0), C.white)
		end
	elseif variant == 2 then
		make.add(`RailLow_{index}`, "Side", v3(long, 0.8, 0.8), frame * at3(0, 1.1, 0), light(color, 0.45), Shape.SOLID)
		make.add(`RailHigh_{index}`, "Side", v3(long, 0.8, 0.8), frame * at3(0, 2.5, 0), light(color, 0.45), Shape.SOLID)
	else
		local dip = frame * at3(0, 1.3, 0)
		local from, to = frame * at3(long / 2, 2.1, 0), frame * at3(-long / 2, 2.1, 0)
		Shape.limb(make, `Rope_{index}`, { from.Position, dip.Position, to.Position }, 0.4, 0.4, Shape.WOOD)
	end
end

-- `points` are ground points in world space (put your own ground height in). Model pivot = first point.
function Props.fenceBetween(parent: Instance, points: { Vector3 }, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local make = Shape.start(parent, "Fence", at3(points[1]))
	for index = 1, #points - 1 do
		field(make, points[index] - points[1], points[index + 1] - points[1], variant, tone(opts, variant), index, index == #points - 1)
	end
	return Shape.finish(make, make.model:FindFirstChildWhichIsA("BasePart") :: BasePart)
end

-- One field, 7 long, middle at the pivot.
function Props.fence(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local make = Shape.start(parent, "Fence", at)
	field(make, v3(3.5, 0, 0), v3(-3.5, 0, 0), variant, tone(opts, variant), 1, true)
	return Shape.finish(make, make.model:FindFirstChildWhichIsA("BasePart") :: BasePart)
end

-- Way through a fence, opening 8 wide and at least 8 high. 1 flower arch, 2 moon gate, 3 two giant sweets.
function Props.gate(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local color = tone(opts, variant)
	local make = Shape.start(parent, "Gate", at)
	local primary: BasePart? = nil
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "L" else "R"
		local thick = if variant == 3 then 0.9 else 1.5
		local post = make.add("Post" .. suffix, "Upright", v3(thick, 8.6, thick), at3(4.8 * side, 4, 0), C.cream, Shape.SOLID)
		primary = primary or post
		make.add("Bush" .. suffix, "Egg", v3(3.2, 2.2, 2.8), at3(5 * side, 0.4, 0), C.grass)
		if variant == 3 then
			make.add("Sweet" .. suffix, "Front", v3(4.4, 4.4, 1.4), at3(4.8 * side, 9, 0), color)
			make.add("SweetCore" .. suffix, "Front", v3(2.6, 2.6, 1.7), at3(4.8 * side, 9, 0), C.white)
		end
	end
	if variant == 1 then
		local points = { v3(-4.8, 8.2, 0), v3(-2.8, 10.2, 0), v3(2.8, 10.2, 0), v3(4.8, 8.2, 0) }
		Shape.limb(make, "Arch", points, 1.5, 1.5, C.forest)
		for index = 1, 5 do
			local x = (index - 3) * 2.1
			local y = 10.5 - math.abs(index - 3) ^ 2 * 0.45
			make.add(`Bloom_0{index}`, "Egg", v3(2.2, 2.2, 2), at3(x, y, -0.6), Shape.pick({ color, C.white, C.pink }, index))
		end
	elseif variant == 2 then
		make.add("Beam", "Side", v3(12.4, 1.4, 1.4), at3(0, 8.8, 0), color)
		make.add("Moon", "Front", v3(4, 4, 1.2), at3(0, 11.2, 0), Shape.LAMP)
		make.add("Cloud", "Egg", v3(6, 2, 2.2), at3(0, 9.8, -0.2), C.white)
	else
		make.add("Ribbon", "Side", v3(9, 0.8, 0.8), at3(0, 9, 0), light(color, 0.5))
	end
	return Shape.finish(make, primary :: BasePart)
end

-- Way finding ------------------------------------------------------------------

-- Arrows without letters; every arm carries a coloured drop, so a district can have its colour.
-- 1 two arms, 2 three arms in a twisted trunk, 3 one big pointing hand made of a leaf.
function Props.signpost(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local make = Shape.start(parent, "Signpost", at)
	local post = make.add("Post", "Upright", v3(1, 8, 1), at3(0, 3.6, 0), Shape.WOOD, Shape.SOLID)
	make.add("PostTip", "Ball", Vector3.one * 1.5, at3(0, 7.8, 0), tone(opts, variant))
	local arms = if variant == 1 then { 20, 200 } elseif variant == 2 then { 60, 180, 310 } else { 90 }
	for index, turn in arms do
		local size = if variant == 3 then 1.5 else 1
		local arm = at3(0, 6.6 - (index - 1) * 1.7, 0) * CFrame.Angles(0, rad(-turn), 0) * at3(0, 0, -2.6 * size)
		local color = tone(opts, index + variant)
		make.add(`Arm_{index}`, "Block", v3(0.6, 1.4 * size, 4 * size), arm, light(color, 0.45))
		-- Nose: a turned block, half of it hides in the board.
		make.add(`ArmNose_{index}`, "Block", v3(0.55, size, size), arm * at3(0, 0, -2 * size) * CFrame.Angles(rad(45), 0, 0), light(color, 0.45))
		make.add(`ArmDrop_{index}`, "Egg", v3(0.9, 0.9 * size, 0.9 * size), arm * at3(0, 0, 0.4), color)
	end
	make.add("Tuft", "Egg", v3(2.6, 1.3, 2.2), at3(0.4, 0.2, -0.3), C.grass)
	return Shape.finish(make, post)
end

-- 1 round alien with a mouth slot, 2 tiny house, 3 snail shell.
function Props.mailbox(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local color = tone(opts, variant)
	local make = Shape.start(parent, "Mailbox", at)
	local post = make.add("Post", "Upright", v3(0.9, 2.8, 0.9), at3(0, 1.2, 0), C.cream, Shape.SOLID)
	if variant == 1 then
		make.add("Head", "Egg", v3(3.2, 2.9, 2.8), at3(0, 3.6, 0), color)
		make.add("Slot", "Egg", v3(1.7, 0.5, 0.5), at3(0, 3.2, -1.3), Shape.INK)
		make.add("EyeL", "Egg", v3(0.4, 0.55, 0.3), at3(-0.7, 4, -1.2), Shape.INK)
		make.add("EyeR", "Egg", v3(0.4, 0.55, 0.3), at3(0.7, 4, -1.2), Shape.INK)
		make.add("Feeler", "Upright", v3(0.3, 1.2, 0.3), at3(0, 5.3, 0), color)
		make.add("FeelerBall", "Ball", Vector3.one * 0.8, at3(0, 6, 0), Shape.LAMP)
	elseif variant == 2 then
		make.add("House", "Front", v3(2.8, 2.8, 3), at3(0, 3.8, 0), C.cream)
		make.add("HouseFloor", "Block", v3(2.8, 1.4, 3), at3(0, 3.1, 0), C.cream)
		make.add("Roof", "Egg", v3(3.8, 1.8, 3.8), at3(0, 5, 0), color)
		make.add("Slot", "Block", v3(1.7, 0.4, 0.4), at3(0, 3.9, -1.45), Shape.INK)
		make.add("Letter", "Block", v3(1.4, 1, 0.2), at3(0.1, 4.2, -1.6) * CFrame.Angles(0, 0, rad(12)), C.white)
	else
		make.add("Shell", "Side", v3(2, 3.6, 3.6), at3(0, 4, 0), color)
		make.add("ShellInner", "Side", v3(2.3, 2.4, 2.4), at3(0, 4, 0.2), light(color, 0.45))
		make.add("ShellCore", "Side", v3(2.6, 1.1, 1.1), at3(0, 4, 0.3), color)
		make.add("Mouth", "Egg", v3(1.9, 1.5, 1.8), at3(0, 3, -1.6), C.cream)
		make.add("Slot", "Egg", v3(1.3, 0.4, 0.5), at3(0, 3, -2.4), Shape.INK)
	end
	local flag = make.add("Flag", "Block", v3(0.3, 1.5, 0.7), at3(1.8, 4.6, 0.3), C.raspberry)
	flag.PivotOffset = at3(0, -0.75, 0)
	return Shape.finish(make, post)
end

-- Goods ------------------------------------------------------------------------

-- 1 round tub, 2 long trough, 3 teacup, 4 rocket nose cone. Blooms are soft balls on a green cushion.
function Props.flowerTub(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 4)
	local color = tone(opts, variant)
	local rng = Shape.random(opts)
	local make = Shape.start(parent, "FlowerTub", at)
	local primary: BasePart
	local wide, deep, high = 3.4, 3.4, 2
	if variant == 2 then
		wide, deep, high = 6, 2.2, 1.7
		primary = make.add("Trough", "Side", v3(6.4, 2.4, 2.4), at3(0, 0.8, 0), color, Shape.SOLID)
		make.add("TroughRim", "Block", v3(6.8, 0.5, 2.8), at3(0, 1.6, 0), C.cream)
	elseif variant == 3 then
		primary = make.add("Cup", "Upright", v3(3.6, 2, 3.6), at3(0, 1.1, 0), color, Shape.SOLID)
		make.add("Saucer", "Upright", v3(5, 0.5, 5), at3(0, 0.1, 0), C.cream)
		Shape.limb(make, "Handle", { v3(1.6, 1.8, 0), v3(2.8, 1.4, 0), v3(1.6, 0.6, 0) }, 0.6, 0.6, color)
	elseif variant == 4 then
		primary = make.add("Cone", "Egg", v3(4, 4.4, 4), at3(0, 0.4, 0), color)
		make.add("ConeRing", "Upright", v3(4.1, 0.7, 4.1), at3(0, 1.3, 0), C.white)
		high = 2.2
	else
		primary = make.add("Tub", "Upright", v3(3.8, 2.2, 3.8), at3(0, 0.8, 0), Shape.WOOD, Shape.SOLID)
		make.add("TubBand", "Upright", v3(4, 0.6, 4), at3(0, 1.2, 0), color)
	end
	make.add("Green", "Egg", v3(wide * 1.15, 1.9, deep * 1.15), at3(0, high + 0.1, 0), if variant % 2 == 0 then C.grass else C.forest)
	for index = 1, 5 do
		local angle = index * 72 + rng:NextNumber(-14, 14)
		local spot = polar(angle, 1, 0) * v3(wide * 0.36, 1, deep * 0.36)
		local size = rng:NextNumber(1, 1.5)
		local up = high + 1 + rng:NextNumber(0, 0.5)
		make.add(`Bloom_0{index}`, "Ball", Vector3.one * size, at3(spot + v3(0, up, 0)), Shape.pick({ C.white, C.pink, second(opts, variant) }, index))
	end
	return Shape.finish(make, primary)
end

-- 1 one crate, 2 stack of three, 3 barrel, 4 barrel and crate with fruit, 5 round parcels.
function Props.crates(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 5)
	local color = tone(opts, variant)
	local make = Shape.start(parent, "Crates", at)
	local primary: BasePart? = nil
	local count = 0
	local function crate(place: CFrame, size: number, paint: Color3)
		count += 1
		local box = make.add(`Crate_{count}`, "Block", v3(size, size * 0.9, size), place * at3(0, size * 0.45, 0), paint, Shape.SOLID)
		-- One wide band around the middle and a soft lid: reads as a toy box, not as planks.
		make.add(`Band_{count}`, "Block", v3(size + 0.24, size * 0.2, size + 0.24), place * at3(0, size * 0.42, 0), C.cream)
		make.add(`Lid_{count}`, "Block", v3(size + 0.4, size * 0.16, size + 0.4), place * at3(0, size * 0.88, 0), light(paint, 0.4))
		primary = primary or box
	end
	local function barrel(place: CFrame, paint: Color3)
		count += 1
		local body = make.add(`Barrel_{count}`, "Upright", v3(2.7, 3.4, 2.7), place * at3(0, 1.7, 0), paint, Shape.SOLID)
		make.add(`Belly_{count}`, "Upright", v3(3.1, 1.6, 3.1), place * at3(0, 1.7, 0), light(paint, 0.2))
		make.add(`Hoop_{count}`, "Upright", v3(3.25, 0.4, 3.25), place * at3(0, 1.7, 0), C.cream)
		primary = primary or body
	end
	if variant == 1 then
		crate(at3(0, 0, 0), 3, color)
	elseif variant == 2 then
		crate(at3(-1.6, 0, 0.2) * CFrame.Angles(0, rad(8), 0), 3, color)
		crate(at3(1.6, 0, -0.2) * CFrame.Angles(0, rad(-14), 0), 2.7, Shape.WOOD)
		crate(at3(-0.6, 3, 0) * CFrame.Angles(0, rad(24), 0), 2.3, second(opts, variant))
	elseif variant == 3 then
		barrel(at3(0, 0, 0), Shape.WOOD)
	elseif variant == 4 then
		barrel(at3(-1.7, 0, 0.4), color)
		crate(at3(1.5, 0, 0) * CFrame.Angles(0, rad(12), 0), 2.6, Shape.WOOD)
		for index = 1, 3 do
			make.add(`Fruit_0{index}`, "Ball", Vector3.one * 1.2, at3(1.5 + (index - 2) * 0.8, 2.8, index % 2 * 0.7 - 0.4), Shape.pick({ C.coral, C.lilac, C.grass }, index))
		end
	else
		primary = make.add("ParcelA", "Upright", v3(3.4, 1.8, 3.4), at3(0, 0.9, 0), color, Shape.SOLID)
		make.add("RibbonA", "Block", v3(3.5, 1.9, 0.6), at3(0, 0.95, 0), C.white)
		make.add("ParcelB", "Upright", v3(2.4, 1.4, 2.4), at3(0.3, 2.5, 0.1), second(opts, variant))
		make.add("BowL", "Egg", v3(1.4, 0.8, 0.7), at3(-0.3, 3.5, 0.1) * CFrame.Angles(0, 0, rad(-20)), C.white)
		make.add("BowR", "Egg", v3(1.4, 0.8, 0.7), at3(0.9, 3.5, 0.1) * CFrame.Angles(0, 0, rad(20)), C.white)
	end
	return Shape.finish(make, primary :: BasePart)
end

-- 1 hay cart with flowers, 2 bubble tank, 3 parcel sledge with a parasol. Front = where it is pulled to.
function Props.cart(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local color = tone(opts, variant)
	local make = Shape.start(parent, "Cart", at)
	local tray = make.add("Tray", "Block", v3(3.8, 1.4, 6), at3(0, 2.4, 0), color, Shape.SOLID)
	make.add("TrayRim", "Block", v3(4.4, 0.5, 6.6), at3(0, 3.1, 0), C.cream, Shape.SOLID)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "L" else "R"
		make.add("Wheel" .. suffix, "Side", v3(0.7, 3.4, 3.4), at3(2.4 * side, 1.7, 0.8), Shape.WOOD)
		make.add("Hub" .. suffix, "Side", v3(1, 1.2, 1.2), at3(2.4 * side, 1.7, 0.8), C.cream)
	end
	make.add("Shaft", "Front", v3(0.6, 0.6, 4), at3(0, 1.9, -4.6) * CFrame.Angles(rad(-14), 0, 0), Shape.WOOD)
	make.add("Grip", "Side", v3(2.4, 0.7, 0.7), at3(0, 1.45, -6.4), C.cream)
	if variant == 1 then
		make.add("Load", "Egg", v3(4, 3, 6), at3(0, 3.5, 0), C.grass)
		for index = 1, 4 do
			make.add(`Bloom_0{index}`, "Ball", Vector3.one * 1.4, at3((index % 2 - 0.5) * 2, 4.8, (index - 2.5) * 1.2), Shape.pick({ C.coral, C.white, C.pink }, index))
		end
	elseif variant == 2 then
		make.add("Tank", "Ball", Vector3.one * 4.6, at3(0, 5.1, 0.2), Shape.BUBBLE, Shape.GLASS)
		make.add("Drink", "Egg", v3(3.6, 2.6, 3.6), at3(0, 4.6, 0.2), second(opts, 2))
		make.add("Tap", "Upright", v3(1.4, 1, 1.4), at3(0, 7.6, 0.2), C.cream)
	else
		make.add("ParcelA", "Block", v3(2.6, 2.2, 2.6), at3(-0.3, 4.4, 1.3), C.lilac)
		make.add("ParcelB", "Upright", v3(2.4, 1.5, 2.4), at3(0.4, 4, -1.5), C.water)
		make.add("Pole", "Upright", v3(0.4, 5, 0.4), at3(0, 5.6, 0), C.cream)
		make.add("Parasol", "Egg", v3(6.4, 1.8, 6.4), at3(0, 8, 0), light(color, 0.3))
	end
	return Shape.finish(make, tray)
end

-- Water and ways ---------------------------------------------------------------

-- 1 mushroom roof, 2 open wishing well with a moon bow, 3 bubble well. WellPoint = above the water.
function Props.well(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local color = tone(opts, variant)
	local make = Shape.start(parent, "Well", at)
	local ring = make.add("Wall", "Upright", v3(6.4, 2.8, 6.4), at3(0, 1.2, 0), C.stone, Shape.SOLID)
	make.add("WallRim", "Upright", v3(7.2, 0.8, 7.2), at3(0, 2.7, 0), C.cream, Shape.SOLID)
	make.add("Water", "Upright", v3(5.2, 0.4, 5.2), at3(0, 2.95, 0), C.water, { reflectance = 0.1 })
	if variant == 1 then
		for _, side in { -1, 1 } do
			make.add(if side < 0 then "PostL" else "PostR", "Upright", v3(0.9, 5.6, 0.9), at3(2.9 * side, 5.3, 0), C.cream)
		end
		Shape.dome(make, "Roof", v3(4.6, 3, 4.6), at3(0, 7.7, 0), color)
		make.add("RoofRim", "Upright", v3(9.4, 0.6, 9.4), at3(0, 7.7, 0), light(color, 0.5))
		make.add("Axle", "Side", v3(6, 0.6, 0.6), at3(0, 6.4, 0), Shape.WOOD)
		make.add("Rope", "Upright", v3(0.25, 1.4, 0.25), at3(0, 5.6, 0), C.cream)
		make.add("Bucket", "Upright", v3(1.5, 1.4, 1.5), at3(0, 4.4, 0), Shape.WOOD)
	elseif variant == 2 then
		Shape.limb(make, "Bow", { v3(-3.2, 2.8, 0), v3(-3.4, 6, 0), v3(0, 8.6, 0), v3(3.4, 6, 0), v3(3.2, 2.8, 0) }, 0.9, 0.9, color)
		make.add("Star", "Ball", Vector3.one * 1.8, at3(0, 6.9, 0), Shape.LAMP, NEON)
		make.add("StarRope", "Upright", v3(0.25, 1.2, 0.25), at3(0, 8, 0), C.cream)
	else
		for index, spot in { v3(0.6, 4.6, -0.4), v3(-0.9, 6.4, 0.5), v3(0.4, 8.3, 0.2) } do
			local bubble = make.add(`Bubble_0{index}`, "Ball", Vector3.one * (3.2 - index * 0.6), at3(spot), Shape.BUBBLE, Shape.GLASS)
			Shape.move(bubble, { bob = 0.5, seconds = 2.4 + index * 0.4 })
		end
		for index = 1, 4 do
			make.add(`Moss_0{index}`, "Egg", v3(2.6, 1.6, 1.4), around(index * 90 + 40, 3.3, 0.6), if index % 2 == 0 then C.grass else C.forest)
		end
	end
	Shape.point(make, "WellPoint", at3(0, 4, 0))
	return Shape.finish(make, ring)
end

-- Small bridge between two ground points, 6 wide. 1 planks with balls, 2 leaf, 3 biscuit with low cream kerbs.
local function bridge(make: Maker, a: Vector3, b: Vector3, variant: number, color: Color3): BasePart
	local rise = (b - a).Magnitude * 0.1375
	local points = {}
	for index = 0, 5 do
		local t = index / 5
		table.insert(points, a:Lerp(b, t) + v3(0, math.sin(t * math.pi) * rise, 0))
	end
	local primary: BasePart? = nil
	local wood = if variant == 1 then Shape.WOOD elseif variant == 2 then C.grass else C.sandEdge
	for index = 1, 5 do
		local from, to = points[index], points[index + 1]
		local size = v3(if variant == 2 then 6.6 - math.abs(index - 3) * 0.5 else 6, 0.9, (to - from).Magnitude + 0.35)
		local paint = if index % 2 == 0 then light(wood, 0.2) else wood
		local plank = make.add(`Plank_0{index}`, "Block", size, Shape.along(from, to) * at3(0, -0.45, 0), paint, Shape.SOLID)
		primary = primary or plank
	end
	local flat = Shape.along(v3(a.X, 0, a.Z), v3(b.X, 0, b.Z)).Rotation
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "L" else "R"
		local shift = flat * v3(2.9 * side, 0, 0)
		if variant == 2 then -- a leaf has a rib and two curled edges
			make.add("Curl" .. suffix, "Front", v3(0.9, 0.9, (b - a).Magnitude * 0.62), at3((a + b) / 2 + shift + v3(0, rise + 0.1, 0)) * flat, C.forest, Shape.SOLID)
		else
			local ends = { points[2] + shift + v3(0, 2, 0), (points[3] + points[4]) / 2 + shift + v3(0, 2.2, 0), points[5] + shift + v3(0, 2, 0) }
			Shape.limb(make, "Rail" .. suffix, ends, 0.7, 0.7, if variant == 1 then color else C.cream, Shape.SOLID, false)
			for post, foot in { ends[1], ends[3] } do
				make.add(`Post{suffix}_{post}`, "Upright", v3(0.9, 2.8, 0.9), at3(foot - v3(0, 1, 0)), C.cream, Shape.SOLID)
			end
		end
	end
	return primary :: BasePart
end

function Props.bridgeBetween(parent: Instance, from: Vector3, to: Vector3, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local make = Shape.start(parent, "Bridge", at3((from + to) / 2))
	local middle = (from + to) / 2
	return Shape.finish(make, bridge(make, from - middle, to - middle, variant, tone(opts, variant)))
end
function Props.bridge(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local make = Shape.start(parent, "Bridge", at)
	return Shape.finish(make, bridge(make, v3(0, 0, 8), v3(0, 0, -8), variant, tone(opts, variant)))
end

-- Stones along a line, at most 5.5 from middle to middle. 1 pebble discs, 2 mushroom caps, 3 biscuits.
-- `heightAt` gives the ground (or water) height in world space; without it the line itself does.
function Props.stonesBetween(parent: Instance, from: Vector3, to: Vector3, opts: Options?, heightAt: ((x: number, z: number) -> number?)?): Model
	local variant = Shape.variant(opts, 3)
	local rng = Shape.random(opts)
	local make = Shape.start(parent, "SteppingStones", at3(from))
	local side = (to - from).Unit:Cross(Vector3.yAxis)
	local count = math.max(math.ceil((to - from).Magnitude / 5.5), 1)
	local primary: BasePart? = nil
	for index = 0, count do
		local wobble = if index == 0 or index == count then 0 else rng:NextNumber(-0.8, 0.8)
		local spot = from:Lerp(to, index / count) + side * wobble
		local y = if heightAt then heightAt(spot.X, spot.Z) or spot.Y else spot.Y
		local place = at3(spot.X - from.X, y - from.Y, spot.Z - from.Z)
		local size = rng:NextNumber(3.6, 4.6)
		local paint = if variant == 1 then C.stone elseif variant == 2 then tone(opts, index + 1) else C.sandEdge
		local stone = make.add(string.format("Stone_%02d", index + 1), "Upright", v3(size, 1.2, size), place * at3(0, 0, 0), paint, Shape.SOLID)
		if variant ~= 1 then
			make.add(string.format("Top_%02d", index + 1), "Upright", v3(size * 0.72, 0.4, size * 0.72), place * at3(0, 0.45, 0), light(paint, 0.4))
		end
		primary = primary or stone
	end
	return Shape.finish(make, primary :: BasePart)
end
function Props.stones(parent: Instance, at: CFrame, opts: Options?): Model
	return onGround(Props.stonesBetween(parent, (at * at3(0, 0, 8)).Position, (at * at3(0, 0, -8)).Position, opts), at)
end

-- Bunting ----------------------------------------------------------------------

-- A sagging line with small things on it. 1 pennants, 2 lamps, 3 paper balls. At most 14 parts at any length.
function Props.buntingBetween(parent: Instance, from: Vector3, to: Vector3, opts: Options?): Model
	local variant = Shape.variant(opts, 3)
	local make = Shape.start(parent, "Bunting", at3(from))
	local span = to - from
	local sag = math.clamp(span.Magnitude * 0.12, 0.8, 5)
	local function on(t: number): Vector3
		return span * t - v3(0, math.sin(t * math.pi) * sag, 0)
	end
	local line = { v3(), on(0.17), on(0.39), on(0.61), on(0.83), span }
	Shape.limb(make, "Line", line, 0.25, 0.25, C.cream, nil, false)
	local yaw = Shape.along(Vector3.zero, v3(span.X, 0, span.Z)).Rotation * CFrame.Angles(0, rad(90), 0)
	local count = math.clamp(math.floor(span.Magnitude / 3), 3, 8)
	for index = 1, count do
		local color = Shape.pick(TONES, index + (if opts and opts.seed then opts.seed else 0))
		local hang = at3(on((index - 0.5) / count)) * yaw
		if variant == 1 then
			-- A square on its corner; the upper half hides behind the line, so it reads as a pennant.
			local cloth = make.add(`Flag_0{index}`, "Block", v3(1.5, 1.5, 0.25), hang * at3(0, -0.75, 0) * CFrame.Angles(0, 0, rad(45)), color)
			cloth.CastShadow = false
		elseif variant == 2 then
			Shape.lamp(make.add(`Lamp_0{index}`, "Ball", Vector3.one * 1.1, hang * at3(0, -0.6, 0), Shape.LAMP, NEON))
		else
			make.add(`Paper_0{index}`, "Egg", v3(2, 1.7, 2), hang * at3(0, -0.9, 0), color)
		end
	end
	return Shape.finish(make, make.model:FindFirstChild("Line_01") :: BasePart)
end
function Props.bunting(parent: Instance, at: CFrame, opts: Options?): Model
	return onGround(Props.buntingBetween(parent, (at * at3(8, 8, 0)).Position, (at * at3(-8, 8, 0)).Position, opts), at)
end

export type Family = { name: string, build: (parent: Instance, at: CFrame, opts: Options?) -> Model, variants: number }
Props.FAMILIES = {
	{ name = "lantern", build = Props.lantern, variants = 3 },
	{ name = "streetLamp", build = Props.streetLamp, variants = 3 },
	{ name = "bench", build = Props.bench, variants = 3 },
	{ name = "fence", build = Props.fence, variants = 3 },
	{ name = "gate", build = Props.gate, variants = 3 },
	{ name = "signpost", build = Props.signpost, variants = 3 },
	{ name = "mailbox", build = Props.mailbox, variants = 3 },
	{ name = "flowerTub", build = Props.flowerTub, variants = 4 },
	{ name = "crates", build = Props.crates, variants = 5 },
	{ name = "cart", build = Props.cart, variants = 3 },
	{ name = "well", build = Props.well, variants = 3 },
	{ name = "bridge", build = Props.bridge, variants = 3 },
	{ name = "stones", build = Props.stones, variants = 3 },
	{ name = "bunting", build = Props.bunting, variants = 3 },
} :: { Family }

return table.freeze(Props)
