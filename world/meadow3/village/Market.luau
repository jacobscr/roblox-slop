--!strict
-- Market Street: six stalls and houses in a crescent, all looking at a bandstand. Every stall also works alone.
--
-- Dimensions (studs, local, front -Z = the open side of the crescent)
--   plaza       paving D 40, bandstand in the middle at (0, -3), stalls on radius 27 at turn 94 .. 266
--   whole       65 x 56 (x -33 .. 33, z -21 .. 35), highest point 20.3 (Tall House)
--   1 Fruit     mushroom roof D 13, 11 high        4 Tea      teapot house D 11, 15 high
--   2 Sweets    rolled awning 11 wide, 10 high     5 Tall     two storeys D 9.5, 21 high
--   3 Pod       round house D 11, 13 high          6 Balloons cart with 6 balloons, 16 high
--   counters    3.2 high, 2 deep; headroom below every roof at least 7
--
-- Worked example, stall 1 at turn 94: around(94, 27, 0) stands at (26.9, 0, 1.9) and looks outwards, the half turn after
-- it makes it look at the middle, so its counter is on the plaza side at radius 27 - 4.4 = 22.6. The paving ends at 20.

local Shape = require(script.Parent.Shape)

type Maker = Shape.Maker
type Options = Shape.Options

local C = Shape.C
local v3 = Vector3.new
local at3 = CFrame.new
local light = Shape.light
local around = Shape.around
local rad = math.rad

local Market = {}

-- Round board with a small thing on it instead of letters. `at` = centre of the board.
local function sign(make: Maker, at: CFrame, color: Color3, kind: number)
	make.add("SignBoard", "Front", v3(3.6, 3.6, 0.5), at, C.cream)
	make.add("SignRim", "Front", v3(4.2, 4.2, 0.4), at * at3(0, 0, 0.15), color)
	local front = at * at3(0, 0, -0.4)
	if kind == 1 then -- berry
		make.add("SignBerry", "Egg", v3(1.9, 2, 0.8), front * at3(0, -0.2, 0), C.raspberry)
		make.add("SignLeaf", "Egg", v3(1.2, 0.6, 0.5), front * at3(0.3, 0.95, 0), C.forest)
	elseif kind == 2 then -- wrapped sweet
		make.add("SignSweet", "Egg", v3(1.5, 1.5, 0.9), front, C.coral)
		make.add("SignWrap", "Egg", v3(3, 0.8, 0.4), front, C.water)
	elseif kind == 3 then -- cup
		make.add("SignCup", "Upright", v3(1.5, 1.4, 0.9), front, C.deep)
		make.add("SignSteam", "Egg", v3(0.6, 0.9, 0.4), front * at3(0, 1.15, 0), C.lilac)
	else -- balloon
		make.add("SignBalloon", "Egg", v3(1.5, 1.8, 0.7), front * at3(0, 0.2, 0), C.pink)
		make.add("SignKnot", "Ball", Vector3.one * 0.5, front * at3(0, -1, 0), C.raspberry)
	end
end

local stalls: { (make: Maker) -> BasePart } = {}

-- 1 Fruit stand below a mushroom.
stalls[1] = function(make: Maker): BasePart
	local stem = make.add("Stem", "Upright", v3(3, 9, 3), at3(0, 4, 1.6), C.cream, Shape.SOLID)
	make.add("StemFoot", "Egg", v3(5.6, 3, 5.6), at3(0, 0.2, 1.6), C.cream)
	Shape.dome(make, "Cap", v3(6.6, 4.4, 6.6), at3(0, 7.6, 0.4) * CFrame.Angles(rad(-6), 0, 0), C.raspberry)
	make.add("Gills", "Egg", v3(12.4, 2, 12.4), at3(0, 7.6, 0.4) * CFrame.Angles(rad(-6), 0, 0), light(C.pink, 0.5))
	for index, dot in { v3(-2.4, 11, -2.6), v3(2.8, 10.7, -2.4), v3(0.3, 11.95, 0.4) } do
		local out = dot - v3(0, 7.6, 0.4)
		make.add(`Dot_0{index}`, "Egg", v3(2.6, 0.7, 2.6), CFrame.lookAt(dot, dot + out) * CFrame.Angles(rad(-90), 0, 0), C.cream)
	end
	make.add("Counter", "Block", v3(9, 2.6, 2.4), at3(0, 1.3, -3.6), Shape.WOOD, Shape.SOLID)
	make.add("CounterTop", "Block", v3(10, 0.6, 3), at3(0, 2.9, -3.6), C.cream, Shape.SOLID)
	for index, fruit in { C.coral, C.lilac, C.grass } do -- heaps of space fruit
		local x = (index - 2) * 3.1
		make.add(`Bowl_0{index}`, "Upright", v3(2.6, 0.7, 2.6), at3(x, 3.5, -3.6), Shape.WOOD)
		make.add(`Fruit_0{index}`, "Ball", Vector3.one * 1.9, at3(x - 0.2, 4.3, -3.7), fruit)
	end
	sign(make, at3(-3.6, 6, -5.2), C.raspberry, 1)
	return stem
end

-- 2 Sweets under a rolled awning.
stalls[2] = function(make: Maker): BasePart
	local counter = make.add("Counter", "Block", v3(9.6, 2.7, 2.6), at3(0, 1.35, -3), C.pearl, Shape.SOLID)
	make.add("CounterTop", "Block", v3(10.4, 0.6, 3.2), at3(0, 3, -3), C.lilac, Shape.SOLID)
	make.add("BackWall", "Block", v3(9.6, 7.6, 1), at3(0, 3.8, 3), light(C.lilac, 0.45), Shape.SOLID)
	for _, side in { -1, 1 } do
		make.add(if side < 0 then "PostL" else "PostR", "Upright", v3(0.9, 7.8, 0.9), at3(4.5 * side, 3.9, -3.4), C.cream, Shape.SOLID)
	end
	for index = 1, 5 do -- five fat rolls of cloth, each with a round nose in front
		local x = (index - 3) * 2.24
		local color = if index % 2 == 1 then C.coral else C.white
		local roll = at3(x, 8.6, -0.8) * CFrame.Angles(rad(-14), 0, 0)
		make.add(`Awning_0{index}`, "Front", v3(2.3, 2.3, 9.4), roll, color)
		make.add(`AwningNose_0{index}`, "Ball", Vector3.one * 2.3, roll * at3(0, 0, -4.7), color)
	end
	for index, color in { C.coral, C.grass, C.water } do
		make.add(`Jar_0{index}`, "Upright", v3(1.7, 2, 1.7), at3((index - 2) * 2.8, 4.3, -3), color, { material = Enum.Material.Glass, transparency = 0.15 })
	end
	sign(make, at3(0, 11.4, -2.6), C.coral, 2)
	return counter
end

-- 3 Pod house with a bubble chimney.
stalls[3] = function(make: Maker): BasePart
	local core = make.add("Core", "Upright", v3(9.6, 7, 9.6), at3(0, 3.5, 0.6), C.cream, Shape.GHOST)
	make.add("Body", "Egg", v3(11, 13, 11), at3(0, 2.6, 0.6), C.cream)
	Shape.dome(make, "Roof", v3(6.6, 5.6, 6.6), at3(0, 6, 0.6), Shape.mix(C.deep, C.water, 0.4))
	make.add("RoofRim", "Upright", v3(13.6, 0.9, 13.6), at3(0, 6, 0.6), light(C.water, 0.55))
	make.add("DoorRing", "Front", v3(5.4, 5.4, 1.4), at3(0, 2.9, -4.7), C.lilac)
	make.add("Door", "Front", v3(4.2, 4.2, 1.4), at3(0, 2.9, -4.95), Shape.WOOD)
	make.add("Knob", "Ball", Vector3.one * 0.6, at3(-1.2, 2.9, -5.75), Shape.LAMP)
	for _, side in { -1, 1 } do
		local place = at3(0, 0, 0.6) * around(52 * side, 5.35, 4)
		make.add(if side < 0 then "FrameL" else "FrameR", "Front", v3(3.2, 3.2, 0.9), place, C.coral)
		Shape.lamp(make.add(if side < 0 then "WindowL" else "WindowR", "Front", v3(2.3, 2.3, 0.9), place * at3(0, 0, -0.15), Shape.LAMP))
	end
	Shape.limb(make, "Chimney", { v3(2.8, 9, 2.2), v3(2.8, 12, 2.2), v3(4.4, 13.2, 2.2) }, 1.5, 1.5, C.cream)
	local bubble = make.add("ChimneyBubble", "Ball", Vector3.one * 2.4, at3(5.8, 14.2, 2.2), Shape.BUBBLE, Shape.GLASS)
	Shape.move(bubble, { bob = 0.6, seconds = 3.2 })
	return core
end

-- 4 Tea house: a teapot with a lid for a roof.
stalls[4] = function(make: Maker): BasePart
	local core = make.add("Core", "Upright", v3(9.4, 8, 9.4), at3(0, 4, 0.8), C.pink, Shape.GHOST)
	make.add("Pot", "Egg", v3(11.4, 11.6, 11.4), at3(0, 4.4, 0.8), C.pink)
	make.add("PotBand", "Upright", v3(11.5, 1.2, 11.5), at3(0, 4.9, 0.8), C.white)
	make.add("PotFoot", "Upright", v3(8.4, 1.2, 8.4), at3(0, 0.2, 0.8), C.cream)
	Shape.dome(make, "Lid", v3(4.6, 2.6, 4.6), at3(0, 9.2, 0.8), light(C.pink, 0.5))
	make.add("LidRim", "Upright", v3(9.8, 0.8, 9.8), at3(0, 9.1, 0.8), C.raspberry)
	make.add("LidKnob", "Ball", Vector3.one * 2.4, at3(0, 12.6, 0.8), C.raspberry)
	Shape.limb(make, "Spout", { v3(4.8, 3.6, 0.8), v3(7.4, 5, 0.8), v3(8.6, 8, 0.8) }, 2.3, 1.8, C.pink)
	Shape.limb(make, "Handle", { v3(-4.6, 7.6, 0.8), v3(-7.8, 7.4, 0.8), v3(-8, 3.6, 0.8), v3(-5, 2.4, 0.8) }, 1.2, 1.2, C.raspberry)
	local steam = make.add("Steam", "Egg", v3(2.2, 3, 2.2), at3(9, 10.8, 0.8), C.white, { transparency = 0.3 })
	Shape.move(steam, { bob = 0.7, seconds = 3 })
	make.add("Hatch", "Front", v3(5, 5, 1.4), at3(0, 4.7, -4.7), Shape.INK)
	make.add("HatchShelf", "Upright", v3(7, 0.7, 7), at3(0, 2.8, -3.4), C.cream, Shape.SOLID)
	make.add("CupA", "Upright", v3(1.3, 1.1, 1.3), at3(-1.6, 3.6, -5.6), C.water)
	return core
end

-- 5 Tall house: two pods on top of each other, a little askew.
stalls[5] = function(make: Maker): BasePart
	local core = make.add("Core", "Upright", v3(8.4, 14, 8.4), at3(0, 7, 0.8), C.pearl, Shape.GHOST)
	make.add("Lower", "Egg", v3(10.4, 13, 10.4), at3(0, 3, 0.8), light(C.grass, 0.45))
	make.add("Waist", "Upright", v3(9.8, 1, 9.8), at3(0, 7.7, 0.8), C.cream)
	make.add("Upper", "Egg", v3(9, 10, 9), at3(0.5, 11.4, 0.8), C.pearl)
	Shape.dome(make, "Roof", v3(5.4, 5, 5.4), at3(0.5, 14, 0.8) * CFrame.Angles(0, 0, rad(-7)), C.lilac)
	make.add("RoofRim", "Upright", v3(11.2, 0.9, 11.2), at3(0.5, 14, 0.8) * CFrame.Angles(0, 0, rad(-7)), light(C.lilac, 0.55))
	local tip = make.add("RoofTip", "Ball", Vector3.one * 1.8, at3(1.2, 19.4, 0.8), Shape.LAMP)
	Shape.lamp(tip, 16)
	make.add("DoorRing", "Front", v3(5, 5, 1.4), at3(0, 2.7, -4.3), C.coral)
	make.add("Door", "Front", v3(3.9, 3.9, 1.4), at3(0, 2.7, -4.55), Shape.WOOD)
	make.add("UpperRing", "Front", v3(3.8, 3.8, 1), at3(0.5, 11.6, -3.4), C.coral)
	Shape.lamp(make.add("UpperWindow", "Front", v3(2.8, 2.8, 1), at3(0.5, 11.6, -3.55), Shape.LAMP))
	make.add("FlowerBox", "Egg", v3(4.6, 1.5, 1.8), at3(0.5, 9.3, -3.9), C.forest)
	for index = 1, 3 do
		make.add(`BoxBloom_0{index}`, "Ball", Vector3.one, at3(0.5 + (index - 2) * 1.4, 10, -4.2), Shape.pick({ C.coral, C.white, C.pink }, index))
	end
	return core
end

-- 6 Balloon cart.
stalls[6] = function(make: Maker): BasePart
	local tray = make.add("Tray", "Block", v3(7, 2.4, 4), at3(0, 2.8, 0), C.water, Shape.SOLID)
	make.add("TrayRim", "Block", v3(7.8, 0.7, 4.8), at3(0, 4.1, 0), C.cream, Shape.SOLID)
	for _, side in { -1, 1 } do
		make.add(if side < 0 then "WheelL" else "WheelR", "Front", v3(3.4, 3.4, 0.7), at3(1.6 * side, 1.7, -2.35), C.coral)
		make.add(if side < 0 then "HubL" else "HubR", "Front", v3(1.2, 1.2, 0.5), at3(1.6 * side, 1.7, -2.65), C.cream)
	end
	make.add("Mast", "Upright", v3(0.8, 9, 0.8), at3(0, 8, 0), C.cream)
	local bunch = Shape.child(make, "Balloons")
	local first: BasePart? = nil
	for index, spot in { v3(0, 14, 0), v3(-2.8, 12.4, 0.6), v3(2.9, 12.7, -0.4), v3(-1.2, 11.6, -2.2), v3(1.4, 11.2, 2.2), v3(1.3, 14.6, 2.4) } do
		local color = Shape.pick({ C.pink, C.lilac, C.coral, C.water, C.grass, Shape.LAMP }, index)
		local balloon = bunch.add(`Balloon_0{index}`, "Egg", v3(3, 3.6, 3), at3(spot), color, { reflectance = 0.06 })
		first = first or balloon
	end
	Shape.move(bunch.model, { sway = 5, axis = "Z", seconds = 4.2 })
	Shape.finish(bunch, first :: BasePart, at3(0, 10, 0))
	sign(make, at3(0, 7.2, -0.7), C.pink, 4)
	return tray
end

local NAMES = { "FruitStall", "SweetStall", "PodHouse", "TeaHouse", "TallHouse", "BalloonCart" }

-- One stall alone: opts.variant 1 .. 6.
function Market.stall(parent: Instance, at: CFrame, opts: Options?): Model
	local variant = Shape.variant(opts, #stalls)
	local make = Shape.start(parent, NAMES[variant], at)
	local primary = stalls[variant](make)
	Shape.point(make, "CounterPoint", at3(0, 1, -7))
	return Shape.finish(make, primary)
end

-- Round stage D 16, y 1.6, open on all sides, for five aliens.
function Market.bandstand(parent: Instance, at: CFrame, _opts: Options?): Model
	local make = Shape.start(parent, "Bandstand", at)
	make.add("StageStep", "Upright", v3(19, 1.2, 19), at3(0, 0.2, 0), C.sand, Shape.SOLID)
	local stage = make.add("Stage", "Upright", v3(16, 2, 16), at3(0, 0.6, 0), C.cream, Shape.SOLID)
	make.add("StageBand", "Upright", v3(16.4, 0.6, 16.4), at3(0, 1.1, 0), C.coral)
	for index = 1, 6 do
		local post = around(index * 60 - 30, 6.9, 5.6)
		make.add(`Post_0{index}`, "Upright", v3(0.9, 8.4, 0.9), post, C.cream, Shape.SOLID)
	end
	-- Roof like a sea urchin of cloth: dome, round flaps, ball on top.
	Shape.dome(make, "Roof", v3(8, 5, 8), at3(0, 9.8, 0), C.lilac)
	for index = 1, 12 do
		local flap = around(index * 30, 7.4, 9.7) * CFrame.Angles(rad(10), 0, 0)
		make.add(string.format("Flap_%02d", index), "Egg", v3(4, 2.8, 1.5), flap, if index % 2 == 0 then C.lilac else C.white)
	end
	Shape.lamp(make.add("RoofBall", "Ball", Vector3.one * 2.2, at3(0, 15.2, 0), Shape.LAMP), 24)
	-- A drum at the back; the players of the band bring the rest.
	make.add("Drum", "Upright", v3(3.4, 2.4, 3.4), at3(0, 2.8, 3.4), C.coral)
	make.add("DrumSkin", "Upright", v3(3.6, 0.4, 3.6), at3(0, 4.05, 3.4), C.white)
	Shape.point(make, "StagePoint", at3(0, 2.6, 0))
	return Shape.finish(make, stage)
end

function Market.build(parent: Instance, at: CFrame, opts: Options?): Model
	local make = Shape.start(parent, "MarketStreet", at)
	local paving = make.add("Paving", "Upright", v3(40, 1, 40), at3(0, -0.3, 0), C.sand, Shape.SOLID)
	make.add("PavingRing", "Upright", v3(41.4, 0.8, 41.4), at3(0, -0.35, 0), C.sandEdge, Shape.SOLID)
	Market.bandstand(make.model, at * at3(0, 0, -3), opts)
	local shift = if opts and opts.seed then opts.seed - 1 else 0
	for index = 1, 6 do
		local turn = 94 + (index - 1) * 34.4
		local variant = (index - 1 + shift) % 6 + 1
		local place = around(turn, 27, 0) * CFrame.Angles(0, math.pi, 0)
		Market.stall(make.model, at * place, { variant = variant })
		Shape.point(make, `StallPoint_{index}`, place * at3(0, 1, -8.5))
	end
	-- Two lamp poles at the open ends, for bunting to the bandstand (see Props.bunting).
	for _, side in { -1, 1 } do
		local foot = at3(16 * side, 0, -13)
		make.add(if side < 0 then "GatePoleL" else "GatePoleR", "Upright", v3(1, 12, 1), foot * at3(0, 5.7, 0), C.cream, Shape.SOLID)
		Shape.lamp(make.add(if side < 0 then "GateLampL" else "GateLampR", "Ball", Vector3.one * 2.4, foot * at3(0, 12.6, 0), Shape.LAMP), 20)
	end
	local top = v3(0, 11.2, -10)
	for _, side in { -1, 1 } do
		local from = v3(16 * side, 11, -13)
		local middle = (from + top) / 2 - v3(0, 1.4, 0)
		Shape.limb(make, if side < 0 then "GateLineL" else "GateLineR", { from, middle, top }, 0.25, 0.25, C.cream, nil, false)
	end
	return Shape.finish(make, paving)
end

Market.STALLS = NAMES

return table.freeze(Market)
