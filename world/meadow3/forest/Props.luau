--!strict
-- Things among the trees: logs, stumps, moss stones, pal nests, swings, hammocks. Three variants each.
--
--   piece       size                                    parts
--   log         9 to 14 long, 3 to 4 thick              6 to 13
--   stump       5 to 7 wide, 2.8 to 4 high              10 to 14, one can stand on it
--   mossStone   4 to 9 wide                             3 to 5
--   palNest     hangs or stands, house 3.6 wide         7 to 9
--   swing       8 to 10 wide, 11 high, seat at 2        8 to 10
--   hammock     15 long, 7 high                         9 to 11
--
-- Example, swing 1: the beam lies at y 10.6, ropes are 8.2 long, the seat hangs at 2.4 and is a model of its own with the
-- pivot on the beam. SwayAmount 16 degrees moves it 8.2 * sin(16) = 2.3 studs to both sides; the posts stand 4.6 away.

local Shape = require(script.Parent.Shape)
local Kit = Shape.Kit
local C = Shape.C
local SOLID = Shape.SOLID
local v3 = Vector3.new

export type Opts = {
	name: string?,
	variant: number?, -- 1 to 3
	scale: number?,
	color: Color3?,
	face: boolean?, -- logs and stumps: friendly face; default only for variant 1
	seed: number?,
	rng: Random?,
}

local Props = {}

local function start(parent: Instance, name: string, options: Opts?): (Model, Opts, number, number)
	local opts: Opts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local variant = ((opts.variant or rng:NextInteger(1, 3)) - 1) % 3 + 1
	return Kit.model(parent, opts.name or name), opts, variant, (opts.scale or 1) * rng:NextNumber(0.94, 1.06)
end

-- Lies along X. 1 with a sleepy face on its round end (-X side turned to the front), 2 mossy, 3 broken in two.
function Props.log(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, variant, s = start(parent, "Log", options)
	local bark = opts.color or C.bark
	local d = ({ 4, 3.4, 3.6 })[variant] * s
	local half = ({ 4.6, 6.6, 5.6 })[variant] * s
	local y = d * 0.4
	if variant == 3 then
		Shape.tube(model, "Trunk_1", at * v3(-half, y, 0), at * v3(0.3 * s, y, 0), d, bark, SOLID)
		Shape.tube(model, "Trunk_2", at * v3(1.4 * s, y * 0.8, 0.5 * s), at * v3(half + 1 * s, y * 0.8, 2.2 * s), d * 0.92, Kit.mix(bark, Shape.BARK_LIGHT, 0.4), SOLID)
	else
		Shape.tube(model, "Trunk_1", at * v3(-half, y, 0), at * v3(half, y, 0), d, bark, SOLID)
	end
	for index, x in { -half, if variant == 3 then 0.3 * s else half } do
		local side = if index == 1 then -1 else 1
		Kit.part(model, `Cut_{index}`, "Side", v3(0.4, d * 0.78, d * 0.78), at * CFrame.new(x + side * 0.12, y, 0), Shape.WOOD)
	end
	if opts.face == true or (opts.face == nil and variant == 1) then
		local front = at * CFrame.new(-half - 0.34, y + d * 0.05, 0) * CFrame.Angles(0, math.rad(90), 0) -- looks to -X
		Shape.face(model, front, d * 0.34, true)
	else
		Kit.part(model, "Ring", "Side", v3(0.4, d * 0.4, d * 0.4), at * CFrame.new(-half - 0.18, y, 0), Shape.WOOD_DARK)
	end
	Kit.part(model, "Moss_1", "Egg", v3(half * 0.8, d * 0.4, d * 0.9), at * CFrame.new(half * 0.35, y + d * 0.44, 0.1), Shape.MOSS)
	if variant >= 2 then
		Kit.part(model, "Moss_2", "Egg", v3(half * 0.45, d * 0.34, d * 0.7), at * CFrame.new(-half * 0.5, y + d * 0.44, -0.3), Shape.LEAF)
		Shape.ball(model, "Sprout", 1.5 * s, at * v3(half * 0.32, y + d * 0.44 + 1.1 * s, 0), C.pink)
	end
	Shape.tube(model, "Stub", at * v3(-half * 0.2, y, -d * 0.2), at * v3(-half * 0.35, y + d * 0.5, -d * 0.95), d * 0.32, bark)
	return Shape.finish(model, at)
end

-- 1 awake with a face, 2 with a mushroom, 3 double step to hop on.
function Props.stump(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, variant, s = start(parent, "Stump", options)
	local bark = opts.color or C.bark
	local d, high = ({ 5, 5.6, 6 })[variant] * s, ({ 3.6, 2.8, 4 })[variant] * s
	Shape.tube(model, "Body", at * v3(0, -0.8, 0), at * v3(0, high, 0), d, bark, SOLID)
	Kit.part(model, "Rim", "Upright", v3(d * 1.06, 0.6, d * 1.06), at * CFrame.new(0, high - 0.24, 0), Kit.mix(bark, Shape.BARK_LIGHT, 0.6), SOLID)
	Kit.part(model, "Top", "Upright", v3(d * 0.84, 0.6, d * 0.84), at * CFrame.new(0, high - 0.14, 0), Shape.WOOD, SOLID)
	if variant ~= 1 then
		Kit.part(model, "Heartwood", "Upright", v3(d * 0.4, 0.6, d * 0.4), at * CFrame.new(0.2 * s, high - 0.08, 0), Shape.WOOD_DARK, SOLID)
	end
	for index = 1, 4 do -- none in front, there is the face
		local frame = at * CFrame.Angles(0, math.rad(index * 72), 0) * CFrame.new(0, 0.3 * s, -d * 0.58) * CFrame.Angles(math.rad(-24), 0, 0)
		Kit.part(model, `Root_{index}`, "Egg", v3(d * 0.34, d * 0.3, d * 0.66), frame, bark)
	end
	if opts.face == true or (opts.face == nil and variant == 1) then
		Shape.face(model, at * CFrame.new(0, high * 0.52, -d * 0.48), d * 0.33)
	end
	if variant == 2 then
		Shape.tube(model, "ShroomStem", at * v3(1.2 * s, high - 0.2, 0.8 * s), at * v3(1.3 * s, high + 1.2 * s, 0.8 * s), 0.7 * s, C.cream)
		Shape.carved(model, "ShroomCap", "HalfBall", v3(1.2, 1, 1.2) * s, at * CFrame.new(1.3 * s, high + 1 * s, 0.8 * s), C.raspberry)
	elseif variant == 3 then
		Shape.tube(model, "Step", at * v3(d * 0.72, -0.8, 0.4), at * v3(d * 0.72, high * 0.5, 0.4), d * 0.62, bark, SOLID)
		Kit.part(model, "StepTop", "Upright", v3(d * 0.5, 0.6, d * 0.5), at * CFrame.new(d * 0.72, high * 0.5 - 0.2, 0.4), Shape.WOOD, SOLID)
	end
	return Shape.finish(model, at)
end

-- 1 single, 2 group of three, 3 tall one that leans.
function Props.mossStone(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, variant, s = start(parent, "MossStone", options)
	local stone = opts.color or C.stone
	local dark = Kit.mix(stone, C.grotto, 0.5)
	if variant == 3 then
		local frame = at * CFrame.new(0, 2.2 * s, 0) * CFrame.Angles(math.rad(6), 0.4, math.rad(12))
		Kit.part(model, "Stone_1", "Egg", v3(5, 8.4, 4.2) * s, frame, stone, SOLID)
		Kit.part(model, "Stone_2", "Egg", v3(4.4, 2.8, 4) * s, at * CFrame.new(2.4 * s, 0.4 * s, -1 * s), dark, SOLID)
		Kit.part(model, "Moss_1", "Egg", v3(4, 2, 3.8) * s, frame * CFrame.new(-0.3 * s, 3.4 * s, 0), Shape.MOSS)
	else
		Kit.part(model, "Stone_1", "Egg", v3(6, 4.2, 5) * s, at * CFrame.new(0, 0.7 * s, 0), stone, SOLID)
		Kit.part(model, "Moss_1", "Egg", v3(4.8, 1.8, 4) * s, at * CFrame.new(-0.3 * s, 2.15 * s, 0.2 * s) * CFrame.Angles(0, 0, math.rad(6)), Shape.MOSS)
		Kit.part(model, "Stone_2", "Egg", v3(2.8, 2, 2.4) * s, at * CFrame.new(3.3 * s, 0.2 * s, -0.9 * s), dark)
		if variant == 2 then
			Kit.part(model, "Stone_3", "Egg", v3(3.8, 3, 3.4) * s, at * CFrame.new(-3.4 * s, 0.4 * s, 1 * s), dark, SOLID)
			Kit.part(model, "Moss_2", "Egg", v3(2.8, 1.2, 2.6) * s, at * CFrame.new(-3.5 * s, 1.5 * s, 1 * s), Shape.LEAF)
		end
	end
	return Shape.finish(model, at)
end

-- Round nest box for small pals, door to -Z. 1 on a pole, 2 hangs from `at` (then `at` is the hook), 3 pole with two boxes.
function Props.palNest(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, variant, s = start(parent, "PalNest", options)
	local roof = opts.color or ({ C.berry, C.violet, C.coral })[variant]
	local function box(label: string, center: CFrame, size: number, top: Color3)
		Kit.part(model, `{label}Body`, "Egg", v3(3.6, 3.9, 3.6) * size, center, C.cream)
		Shape.carved(model, `{label}Roof`, "HalfBall", v3(2.3, 2, 2.3) * size, center * CFrame.new(0, 0.6 * size, 0), top)
		Kit.part(model, `{label}Hole`, "Front", v3(1.4, 1.4, 0.6) * size, center * CFrame.new(0, -0.15 * size, -1.53 * size), Shape.DEEP_BARK)
		Shape.tube(model, `{label}Perch`, center * (v3(0, -1.1, -1.2) * size), center * (v3(0, -1.1, -2.6) * size), 0.35 * size, C.bark)
	end
	if variant == 2 then
		Shape.tube(model, "Cord", at.Position, at * v3(0, -3, 0), 0.35, C.cream)
		box("House", at * CFrame.new(0, -5.2 * s, 0), s, roof)
		Shape.ball(model, "Tassel", 1 * s, at * v3(0, -7.6 * s, 0), Kit.mix(roof, C.white, 0.4))
		Shape.ball(model, "Knob", 0.9 * s, at * v3(0, -2.6 * s, 0), C.cream)
		Shape.finish(model, at)
		Shape.sway(model, "hang", 7, 2.8)
		return model
	end
	local high = (if variant == 1 then 6.5 else 8) * s
	Shape.tube(model, "Pole", at * v3(0, -1, 0), at * v3(0.3 * s, high, 0), 1 * s, C.bark, SOLID)
	Kit.part(model, "PoleFoot", "Egg", v3(2.4, 1.4, 2.4) * s, at, Shape.MOSS)
	box("House", at * CFrame.new(0.3 * s, high + 1.2 * s, 0), s, roof)
	if variant == 1 then
		Shape.ball(model, "Knob", 0.9 * s, at * (v3(0.3, 0, 0) * s + v3(0, high + 4.1 * s, 0)), Kit.mix(roof, C.white, 0.5))
	else
		box("Small", at * CFrame.new(1.9 * s, high * 0.52, -0.2 * s), 0.72 * s, C.lilac)
	end
	return Shape.finish(model, at)
end

-- Swing between two leaning posts. 1 board, 2 wide bench, 3 half moon seat of pompom fluff.
function Props.swing(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, variant, s = start(parent, "Swing", options)
	local wide = ({ 4.6, 5.4, 4.8 })[variant] * s
	local beam = 10.6 * s
	for _, side in { -1, 1 } do
		local name = if side < 0 then "Right" else "Left"
		Shape.tube(model, `Post{name}`, at * v3(side * (wide + 0.9 * s), -1, 0), at * v3(side * wide * 0.86, beam + 0.9 * s, 0), 1.5 * s, C.bark, SOLID)
		Shape.ball(model, `Puff{name}`, 2.8 * s, at * v3(side * wide * 0.86, beam + 1.6 * s, 0), if side < 0 then C.pink else C.berry)
	end
	Shape.tube(model, "Beam", at * v3(-wide, beam, 0), at * v3(wide, beam, 0), 1.2 * s, Shape.BARK_LIGHT)
	local seat = Kit.model(model, "Seat")
	local half = ({ 1.7, 2.9, 2 })[variant] * s
	local low = 2.4 * s
	local color = opts.color or ({ C.coral, C.lilac, C.pink })[variant]
	if variant == 3 then
		Shape.carved(seat, "Board", "HalfBall", v3(half + 0.5, 1.6 * s, half * 0.8), at * CFrame.new(0, low, 0) * CFrame.Angles(math.pi, 0, 0), color, SOLID)
		Kit.part(seat, "Cushion", "Egg", v3(half * 2, 1, half * 1.4), at * CFrame.new(0, low, 0), C.cream)
	else
		Shape.slab(seat, "Board", v3(half * 2 + 1, 0.6, 2.2 * s), at * CFrame.new(0, low, 0), color, SOLID)
	end
	for _, side in { -1, 1 } do
		Shape.tube(seat, if side < 0 then "RopeRight" else "RopeLeft", at * v3(side * half, low, 0), at * v3(side * half * 0.92, beam, 0), 0.4, C.cream)
	end
	if variant == 2 then
		Shape.slab(seat, "Back", v3(half * 2 + 1, 0.5, 1.8 * s), at * CFrame.new(0, low + 1.7 * s, 1.1 * s) * CFrame.Angles(math.rad(80), 0, 0), Kit.mix(color, C.white, 0.35))
	end
	Shape.finish(seat, at * CFrame.new(0, beam, 0))
	Shape.sway(seat, "hang", 16, 2.6)
	return Shape.finish(model, at)
end

-- Cloth between two posts, along X. 1 plain, 2 with pillow and sleeping lamp, 3 between pompom saplings.
function Props.hammock(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, variant, s = start(parent, "Hammock", options)
	local color = opts.color or ({ C.coral, C.lilac, C.pink })[variant]
	local reach, top = 6.6 * s, 5.6 * s
	for _, side in { -1, 1 } do
		local name = if side < 0 then "Right" else "Left"
		Shape.tube(model, `Post{name}`, at * v3(side * reach, -1, 0), at * v3(side * (reach + 0.9 * s), 7 * s, 0), 1.3 * s, C.bark, SOLID)
		if variant == 3 then
			Shape.ball(model, `Crown{name}`, 4.4 * s, at * v3(side * (reach + 1 * s), 8.4 * s, 0), if side < 0 then C.berry else C.pink)
		end
	end
	local cloth = Kit.model(model, "Cloth")
	-- Five strips along a curve: 1.9 studs deep, wide in the middle, narrow at the ropes.
	local line = Shape.sagging(at * v3(-reach * 0.72, top - 0.9 * s, 0), at * v3(reach * 0.72, top - 0.9 * s, 0), 1.9 * s, 5)
	for index = 1, 5 do
		local a, b = line[index], line[index + 1]
		local wide = ({ 2.6, 3.8, 4.2, 3.8, 2.6 })[index] * s
		local frame = CFrame.lookAt(a:Lerp(b, 0.5), b) * CFrame.new(0, -index % 2 * 0.05, 0)
		Shape.slab(cloth, `Strip_{index}`, v3(wide, 0.5, (b - a).Magnitude + 0.5), frame, if index % 2 == 0 then C.cream else color, SOLID)
	end
	Shape.tube(cloth, "RopeRight", line[1], at * v3(-(reach + 0.7 * s), top, 0), 0.4, C.cream)
	Shape.tube(cloth, "RopeLeft", line[6], at * v3(reach + 0.7 * s, top, 0), 0.4, C.cream)
	if variant == 2 then
		Kit.part(cloth, "Pillow", "Egg", v3(1.8, 1, 2.8) * s, CFrame.lookAt(line[2], line[1]) * CFrame.new(0, 0.6 * s, 0) * CFrame.Angles(0, math.rad(90), 0), C.white)
		Shape.lamp(model, "Lamp", 1.3 * s, at * v3(reach + 0.9 * s, 7.6 * s, 0))
	end
	Shape.finish(cloth, at * CFrame.new(0, top, 0))
	Shape.sway(cloth, "hang", 5, 3.4)
	return Shape.finish(model, at)
end

return table.freeze(Props)
