--!strict
-- Bubble Clock Tower: a fat bottle of cream with a big round clock, four horns that blow bubbles and a snow globe on top.
--
-- Dimensions (studs, local, front -Z)
--   plinth      D 22 (y 0.5) and D 17 (y 1.3), steps of 0.8, both walkable
--   body        egg D 13 around y 9 (y -5 .. 23), column D 7.4 up to y 27, balcony D 13 at y 20.5
--   clock case  D 16, 7 deep, middle y 31, bezel D 17.4, face D 13 on both sides
--   globe       D 9 around y 42.6, top y 47
--   horns       mouths at y 11, 15, 12.5, 17, reach 11 from the middle
--
-- Worked example, minute hand: middle of the face (0, 31, -4.15), length 5.2. The part sits 1.9 along its own Y from
-- the middle, its PivotOffset is (0, -1.9, 0), so the pivot is the middle again and a spin around Z turns it like a hand.
-- Seen from the front +X is on the LEFT, so a positive turn around Z runs clockwise for the viewer, on both faces.

local Shape = require(script.Parent.Shape)

type Maker = Shape.Maker
type Options = Shape.Options

local C = Shape.C
local v3 = Vector3.new
local at3 = CFrame.new
local light = Shape.light
local around, polar = Shape.around, Shape.polar

local HEAD_Y = 31

local ClockTower = {}

local function dial(make: Maker, side: number)
	-- side 1 = front, -1 = back
	local suffix = if side > 0 then "Front" else "Back"
	local face = at3(0, HEAD_Y, 0) * CFrame.Angles(0, if side > 0 then 0 else math.pi, 0) * at3(0, 0, -3.5)
	make.add("Bezel" .. suffix, "Front", v3(17.4, 17.4, 1.4), face * at3(0, 0, 0.3), C.lilac)
	local plate = make.add("Face" .. suffix, "Front", v3(13.6, 13.6, 1), face * at3(0, 0, -0.1), C.cream)
	Shape.lamp(plate)
	for index = 1, 12 do
		local quarter = index % 3 == 0
		local mark = face * CFrame.Angles(0, 0, math.rad(index * 30)) * at3(0, 5.5, -0.65)
		local size = if quarter then v3(1.5, 1.5, 0.6) else v3(0.75, 0.75, 0.5)
		make.add(string.format("Mark%s_%02d", suffix, index), "Egg", size, mark, if quarter then C.coral else Shape.INK)
	end
	-- Ten past ten: the hands smile.
	local hands: { { string | number } } = { { "Hour", 55, 3.6, 1.1 }, { "Minute", -58, 5.2, 0.8 } }
	for index, hand in hands do
		local name, turn, long, wide = hand[1] :: string, hand[2] :: number, hand[3] :: number, hand[4] :: number
		local middle = face * CFrame.Angles(0, 0, math.rad(turn)) * at3(0, 0, -0.75 - index * 0.3)
		local reach = long / 2 - 0.7
		local part = make.add(`Hand{name}{suffix}`, "Block", v3(wide, long, 0.25), middle * at3(0, reach, 0), Shape.INK)
		part.PivotOffset = at3(0, -reach, 0)
		Shape.move(part, { spin = if index == 1 then 1 else 12, axis = "Z" })
	end
	make.add("Hub" .. suffix, "Egg", v3(1.7, 1.7, 1.2), face * at3(0, 0, -1.4), C.coral)
end

local function horns(make: Maker)
	local list: { { number | Color3 } } = { { 58, 11, C.coral }, { 122, 15, C.water }, { 238, 12.5, C.lilac }, { 302, 17, C.pink } }
	for index, horn in list do
		local turn, y, color = horn[1] :: number, horn[2] :: number, horn[3] :: Color3
		local neck, mouth = polar(turn, 9.6, y - 1.6), polar(turn, 10.6, y + 1)
		Shape.limb(make, `Horn{index}`, { polar(turn, 5, 0.6), polar(turn, 8.4, 2.4), polar(turn, 8.8, y - 5), neck, mouth }, 1.7, 1.7, C.cream)
		local bell = Shape.along(neck, mouth) * at3(0, 0, -2)
		make.add(`HornBell_0{index}`, "Front", v3(3, 3, 1.6), bell, color)
		make.add(`HornMouth_0{index}`, "Front", v3(4.2, 4.2, 0.9), bell * at3(0, 0, -1), light(color, 0.35))
		make.add(`HornHole_0{index}`, "Front", v3(2.8, 2.8, 0.4), bell * at3(0, 0, -1.35), Shape.INK)
		local bubble = make.add(`HornBubble_0{index}`, "Ball", Vector3.one * (2 + index % 3 * 0.6), bell * at3(0, 0, -3.4 - index % 2), Shape.BUBBLE, Shape.GLASS)
		Shape.move(bubble, { bob = 0.8, seconds = 2.8 + index * 0.3 })
		Shape.point(make, `HornPoint_{index}`, bell * at3(0, 0, -1.8))
	end
end

function ClockTower.build(parent: Instance, at: CFrame, opts: Options?): Model
	local make = Shape.start(parent, "BubbleClockTower", at)
	make.model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	make.add("PlinthLow", "Upright", v3(22, 1.5, 22), at3(0, -0.25, 0), C.sand, Shape.SOLID)
	make.add("PlinthTop", "Upright", v3(17, 1.6, 17), at3(0, 0.5, 0), C.cream, Shape.SOLID)
	local column = make.add("Column", "Upright", v3(7.4, 27, 7.4), at3(0, 13.5, 0), C.cream, Shape.SOLID)
	make.add("BodyGhost", "Upright", v3(11, 14, 11), at3(0, 8, 0), C.cream, Shape.GHOST)
	make.add("Body", "Egg", v3(13, 28, 13), at3(0, 9, 0), light(C.pink, 0.35))
	make.add("Belt", "Upright", v3(13.4, 1.4, 13.4), at3(0, 8.2, 0), C.coral)
	-- Door with a cushion ring, porthole, house lamp.
	make.add("DoorRing", "Front", v3(6.4, 6.4, 1.6), at3(0, 4.2, -5.9), C.lilac)
	make.add("Door", "Front", v3(5, 5, 1.6), at3(0, 4.2, -6.15), Shape.WOOD)
	make.add("DoorKnob", "Ball", Vector3.one * 0.7, at3(-1.5, 4.1, -7.1), Shape.LAMP)
	for index, turn in { 90, 270, 0 } do
		local y = if index == 3 then 13.6 else 12.6
		local place = around(turn, 5.9, y)
		make.add(`PortRing_0{index}`, "Front", v3(3.8, 3.8, 1), place, C.cream)
		Shape.lamp(make.add(`Port_0{index}`, "Front", v3(2.7, 2.7, 1), place * at3(0, 0, -0.15), Shape.LAMP))
	end
	-- Balcony below the clock.
	make.add("Balcony", "Upright", v3(13, 1, 13), at3(0, 20.5, 0), C.cream, Shape.SOLID)
	Shape.dome(make, "BalconyBelly", v3(6, 3, 6), at3(0, 20, 0), C.lilac, true)
	Shape.limb(make, "BalconyRail", Shape.arc(v3(0, 22.6, 0), 6.1, 0, 360, 8), 0.7, 0.7, C.coral, nil, false)
	for index = 1, 4 do
		make.add(`BalconyPost_0{index}`, "Upright", v3(0.8, 2.4, 0.8), at3(polar(index * 90 - 45, 5.6, 21.7)), C.cream)
	end
	-- Head.
	make.add("Case", "Front", v3(16, 16, 7), at3(0, HEAD_Y, 0), C.coral)
	for _, side in { -1, 1 } do -- ears: two bells that ring the hour
		local ear = at3(8.4 * side, HEAD_Y + 6.4, 0) * CFrame.Angles(0, 0, math.rad(-40 * side))
		local bell = make.add(if side < 0 then "EarBellL" else "EarBellR", "Egg", v3(5.4, 4.6, 5.4), ear, C.lilac)
		make.add(if side < 0 then "EarRimL" else "EarRimR", "Upright", v3(5.8, 0.9, 5.8), ear * at3(0, -0.6, 0), C.cream)
		bell:SetAttribute("Ring", true)
	end
	dial(make, 1)
	dial(make, -1)
	-- Snow globe.
	make.add("GlobeCup", "Upright", v3(7, 2.4, 7), at3(0, HEAD_Y + 8, 0), C.cream)
	make.add("GlobeRing", "Upright", v3(8, 0.9, 8), at3(0, HEAD_Y + 9, 0), C.lilac)
	local globe = make.add("Globe", "Ball", Vector3.one * 9, at3(0, 42.6, 0), Shape.BUBBLE, { material = Enum.Material.Glass, transparency = 0.62 })
	Shape.lamp(make.add("GlobeMoon", "Ball", Vector3.one * 3.2, at3(0.4, 43.2, 0), Shape.LAMP, { material = Enum.Material.Neon }), 34)
	make.add("GlobeCloudA", "Egg", v3(5.4, 1.8, 4.4), at3(0.4, 40.6, 0), C.white)
	globe.CastShadow = false
	horns(make)
	-- Flower cushions on the plinth, never in front of the door.
	for index, turn in { 32, 90, 150, 180, 210, 270, 328 } do
		local size = 2.6 + index % 3 * 0.5
		make.add(`Cushion_0{index}`, "Egg", v3(size * 1.5, size, size * 1.2), around(turn, 9.4, 1), if index % 2 == 0 then C.grass else C.forest)
		make.add(`CushionBloom_0{index}`, "Egg", v3(1.4, 0.9, 1.4), around(turn + 3, 9.7, 1.2 + size / 2), Shape.pick({ C.coral, C.white, C.pink }, index))
	end
	make.model:SetAttribute("Seed", if opts then opts.seed else nil)
	Shape.point(make, "DoorPoint", at3(0, 2, -9.5))
	Shape.point(make, "BellPoint", at3(0, HEAD_Y + 7, 0))
	return Shape.finish(make, column)
end

return table.freeze(ClockTower)
