--!strict
-- Rocket Port: three landing pads that look like giant flowers from the air, a sleepy mushroom tower, fuel bubbles.
--
-- Dimensions (studs, local, front -Z)
--   whole port     97 x 61 with flags (x -46 .. 49, z -32 .. 29), 39 high (top of the antenna), centre of the apron at 0, 0
--   pad            PadDisc D 24 flat, foot D 27, petals to radius 17, tops at y 2 / 1.4 / 3
--   pad centres    (-29, 5), (0, -15), (29, 5): 35.2 between neighbours, petals reach 17.2
--   tower          middle (0, 18), stem D 6.5, balcony y 17.5, cabin D 15 around y 23.5, hat D 21 from y 26.5 to 34
--   ramps          8 wide, 18.4 degrees
--
-- Worked example, ramp of pad 3 (top 3, gate at turn 270 = towards the apron): length 3 * 3 = 9, slope atan(1/3) = 18.4.
-- around(270, 13 + 4.5, 1.5) looks outwards with -Z; a wedge is high at +Z, so the high side meets the pad at radius 13.

local Shape = require(script.Parent.Shape)

type Maker = Shape.Maker
type Options = Shape.Options

local C = Shape.C
local v3 = Vector3.new
local at3 = CFrame.new
local light = Shape.light
local around = Shape.around

local NEON = { material = Enum.Material.Neon }

type Pad = { x: number, z: number, top: number, gate: number, petal: Color3, heart: Color3 }
local PADS: { Pad } = {
	{ x = -29, z = 5, top = 2, gate = 90, petal = C.coral, heart = Shape.LAMP },
	{ x = 0, z = -15, top = 1.4, gate = 180, petal = C.lilac, heart = C.pink },
	{ x = 29, z = 5, top = 3, gate = 270, petal = C.deep, heart = C.grass },
}

local RocketPort = {}

local function pad(make: Maker, index: number, spec: Pad)
	local model = Shape.child(make, `Pad_{index}`)
	local middle = at3(spec.x, 0, spec.z)
	local top = spec.top
	model.add("Foot", "Upright", v3(27, top + 1, 27), middle * at3(0, (top - 1) / 2 - 0.3, 0), light(spec.petal, 0.45), Shape.SOLID)
	local disc = model.add("PadDisc", "Upright", v3(24, 1, 24), middle * at3(0, top - 0.5, 0), C.pearl, Shape.SOLID)
	-- Inlay from the outside in: ring, field, heart. 0.05 apart, thicker than they look.
	model.add("InlayRing", "Upright", v3(20.5, 0.4, 20.5), middle * at3(0, top - 0.15, 0), spec.petal)
	model.add("InlayField", "Upright", v3(17.5, 0.4, 17.5), middle * at3(0, top - 0.1, 0), C.pearl)
	model.add("InlayHeart", "Upright", v3(8, 0.4, 8), middle * at3(0, top - 0.05, 0), spec.heart)
	for ray = 1, 4 do -- short rays point at the heart
		local place = middle * around(spec.gate + 45 + ray * 90, 6.4, top - 0.05)
		model.add(`Ray_0{ray}`, "Block", v3(1.4, 0.4, 3.2), place, light(spec.petal, 0.3))
	end
	for petal = 1, 7 do -- the eighth place is the ramp
		local lean = if petal % 2 == 0 then 13 else 9
		local place = middle * around(spec.gate + petal * 45, 14.2, top - 0.6) * CFrame.Angles(math.rad(lean), 0, 0)
		local tone = if petal % 2 == 0 then spec.petal else light(spec.petal, 0.22)
		model.add(`Petal_0{petal}`, "Egg", v3(11.4, 2.2, 7), place, tone)
	end
	for lamp = 1, 4 do
		local place = middle * around(spec.gate + 22.5 + (lamp - 1) * 105, 12.6, top)
		model.add(`LampStem_0{lamp}`, "Upright", v3(0.8, 2.2, 0.8), place * at3(0, 0.6, 0), C.cream)
		local cap = model.add(`PadLamp_0{lamp}`, "Egg", v3(2, 1.4, 2), place * at3(0, 2, 0), Shape.LAMP, NEON)
		Shape.lamp(cap, if lamp == 2 then 26 else nil)
	end
	local long = top * 3
	model.add("PadRamp", "Wedge", v3(8, top, long), middle * around(spec.gate, 13 + long / 2, top / 2), C.cream, Shape.SOLID)
	model.model:SetAttribute("PadId", index)
	Shape.finish(model, disc, middle * at3(0, top, 0))
end

local function tower(make: Maker): BasePart
	local base = at3(0, 0, 18)
	local stem = make.add("TowerStem", "Upright", v3(6.5, 20, 6.5), base * at3(0, 9, 0), C.cream, Shape.SOLID)
	make.add("TowerFoot", "Egg", v3(13, 9, 13), base * at3(0, 0.6, 0), light(C.lilac, 0.35))
	make.add("TowerDoor", "Front", v3(4.6, 4.6, 1), base * at3(0, 3.2, -5.9), Shape.INK)
	make.add("TowerDoorRing", "Front", v3(5.8, 5.8, 0.8), base * at3(0, 3.2, -5.75), C.coral)
	for index = 1, 3 do -- striped sock on the stem
		make.add(`TowerBand_0{index}`, "Upright", v3(7.1, 1.1, 7.1), base * at3(0, 6 + index * 2.7, 0), if index == 2 then C.white else C.coral)
	end
	make.add("Balcony", "Upright", v3(18, 1, 18), base * at3(0, 17.5, 0), C.cream, Shape.SOLID)
	Shape.dome(make, "BalconyBelly", v3(8, 4, 8), base * at3(0, 17, 0), light(C.lilac, 0.35), true)
	Shape.limb(make, "BalconyRail", Shape.arc(v3(0, 19.4, 18), 8.6, 0, 360, 10), 0.7, 0.7, C.lilac, nil, false)
	make.add("Cabin", "Egg", v3(15, 13, 15), base * at3(0, 23.2, 0), C.cream)
	make.add("CabinGlass", "Upright", v3(14.9, 3.4, 14.9), base * at3(0, 23.6, 0), light(C.water, 0.2), { reflectance = 0.1 })
	-- Goggles make the cabin a face that watches the sky.
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "L" else "R"
		local eye = base * around(24 * side, 7.35, 23.6)
		make.add("Goggle" .. suffix, "Front", v3(5, 5, 1.2), eye, C.coral)
		local pane = make.add("GoggleGlass" .. suffix, "Front", v3(3.6, 3.6, 1.2), eye * at3(0, 0, -0.15), Shape.LAMP)
		Shape.lamp(pane)
	end
	Shape.dome(make, "Hat", v3(10.5, 7.6, 10.5), base * at3(0, 26.4, 0), C.coral)
	make.add("HatBrim", "Upright", v3(20, 0.9, 20), base * at3(0, 26.3, 0), light(C.coral, 0.5))
	for index, dot in { { 35, 30.6 }, { -20, 31.4 }, { -75, 29.8 }, { 100, 30.6 }, { 180, 30.4 } } do
		local up = (dot[2] - 26.4) / 7.6
		local place = base * around(dot[1], 10.5 * math.sqrt(1 - up * up), dot[2]) * CFrame.Angles(math.rad(48), 0, 0)
		make.add(`HatDot_0{index}`, "Egg", v3(3.4, 3.4, 0.7), place, C.cream)
	end
	make.add("Antenna", "Upright", v3(0.5, 4.4, 0.5), base * at3(0, 35.6, 0), Shape.INK)
	local beacon = make.add("Beacon", "Ball", Vector3.one * 1.8, base * at3(0, 38, 0), Shape.LAMP, NEON)
	Shape.lamp(beacon, 30)
	Shape.point(make, "TowerDoorPoint", base * at3(0, 1, -8.5))
	return stem
end

local function fuel(make: Maker)
	-- Bubbles in egg cups. The drink inside has the colour of the pad it feeds.
	local tanks = { { x = -13, z = 21, size = 8, pad = 1 }, { x = -20.5, z = 24.5, size = 6, pad = 2 }, { x = 13.5, z = 21, size = 8.6, pad = 3 } }
	for index, tank in tanks do
		local place = at3(tank.x, 0, tank.z)
		local color = PADS[tank.pad].petal
		make.add(`TankCup_0{index}`, "Upright", v3(tank.size * 0.62, 2.6, tank.size * 0.62), place * at3(0, 1, 0), C.cream, Shape.SOLID)
		local y = 1.6 + tank.size / 2
		local glass = make.add(`FuelBubble_0{index}`, "Ball", Vector3.one * tank.size, place * at3(0, y, 0), Shape.BUBBLE, Shape.GLASS)
		glass.CanCollide = true
		local drink = make.add(`Fuel_0{index}`, "Egg", v3(0.8, 0.62, 0.8) * tank.size, place * at3(0, y - tank.size * 0.11, 0), color)
		Shape.move(drink, { bob = 0.35, seconds = 3 + index * 0.4 })
	end
	Shape.limb(make, "HoseA", { v3(-13, 0.3, 17.5), v3(-16, 0.3, 13), v3(-20, 0.3, 11.5) }, 1, 1, C.coral)
	Shape.limb(make, "HoseB", { v3(13.5, 0.3, 17), v3(16.5, 0.3, 13), v3(20, 0.3, 11.5) }, 1, 1, C.deep)
end

function RocketPort.build(parent: Instance, at: CFrame, opts: Options?): Model
	local make = Shape.start(parent, "RocketPort", at)
	make.add("Apron", "Upright", v3(25, 1, 25), at3(0, -0.2, 6), C.sand, Shape.SOLID)
	make.add("ApronRim", "Upright", v3(26.4, 0.8, 26.4), at3(0, -0.25, 6), C.sandEdge, Shape.SOLID)
	for index, spec in PADS do
		pad(make, index, spec)
	end
	local stem = tower(make)
	fuel(make)
	-- Tall flags on both sides, a windsock on the balcony side.
	for index, spot in { { -43.5, 17 }, { 43.5, 17 }, { -13.5, -30 }, { 13.5, -30 } } do
		local high = if index <= 2 then 17 else 12
		local foot = at3(spot[1], 0, spot[2])
		make.add(`FlagPole_0{index}`, "Upright", v3(0.7, high + 1, 0.7), foot * at3(0, high / 2 - 0.5, 0), C.cream, Shape.SOLID)
		make.add(`FlagKnob_0{index}`, "Ball", Vector3.one * 1.4, foot * at3(0, high + 0.4, 0), Shape.LAMP)
		local cloth = make.add(`Flag_0{index}`, "Block", v3(5.4, 3, 0.25), foot * at3(3, high - 2.1, 0), Shape.pick({ C.coral, C.deep, C.lilac }, index))
		cloth.PivotOffset = at3(-2.7, 0, 0)
		cloth.CastShadow = false
		Shape.move(cloth, { sway = 22, flag = true, seconds = 1.6 })
	end
	local sock = Shape.child(make, "Windsock")
	local hook = at3(8.4, 22.6, 18)
	make.add("SockPole", "Upright", v3(0.5, 5.6, 0.5), hook * at3(0, -2.4, 0), C.cream)
	local first = sock.add("Sock_01", "Side", v3(1.8, 2, 2), hook * at3(1.1, 0, 0), C.coral)
	sock.add("Sock_02", "Side", v3(1.8, 1.7, 1.7), hook * at3(2.8, -0.1, 0), C.white)
	sock.add("Sock_03", "Side", v3(1.8, 1.4, 1.4), hook * at3(4.5, -0.2, 0), C.coral)
	Shape.move(sock.model, { sway = 16, axis = "Y", seconds = 2.6 })
	Shape.finish(sock, first, hook)
	make.model:SetAttribute("Seed", if opts then opts.seed else nil)
	Shape.point(make, "CrewPoint", at3(0, 1.3, 6))
	return Shape.finish(make, stem)
end

RocketPort.PADS = PADS

return table.freeze(RocketPort)
