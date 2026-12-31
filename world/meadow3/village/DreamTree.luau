--!strict
-- The Great Dream Tree: hero landmark of Pip Village. A fat sleepy tree that dreams in bubbles.
--
-- Dimensions (studs, local, front -Z)
--   total                    y 0 .. 110 (tip of the sprout), dream bubbles up to 134, crown 78 wide
--   bulb (foot of trunk)     ball D 34 around y 8, room inside D 19, floor y 0.6, ceiling y 14.5, door 8 x 9.5
--   trunk                    egg r 12.5 around y 29 (carries the face), egg r 9.5 around y 48, up to y 74
--   ramp 1                   turn 50 -> 288, radius 19.5, y 0 -> 26, slope 17.8 degrees, 7 wide
--   deck 1                   D 20, y 26, turn 302, radius 26
--   ramp 2                   turn 286 -> 152, radius 30, y 26 -> 46, slope 15.9 degrees
--   deck 2                   D 19, y 46, turn 138, radius 28
--   ramp 3                   turn 122 -> 44, radius 27, y 46 -> 64, slope 26.1 degrees
--   deck 3                   D 18, y 64, turn 26, radius 25
--   lift                     turn 26, radius 18.5, y 64 -> 97, then 8 studs inwards
--   nest                     floor D 26, y 97, SpotDisc D 14 in the middle
--
-- Worked example, slope of ramp 1: arc = 238 / 360 * 2 * pi * 19.5 = 81.0, rise 26, atan(26 / 81.0) = 17.8 degrees.
-- Worked example, ramp 1 under the arch root at turn 78: ramp y = 26 * (78 - 50) / 238 = 3.1. The root is at y 16.5
-- there with a half thickness of 2.4, so 11 studs stay free for a 5 stud tall player.

local Shape = require(script.Parent.Shape)

type Maker = Shape.Maker
type Options = Shape.Options

local C = Shape.C
local v3 = Vector3.new
local at3 = CFrame.new
local light, dark = Shape.light, Shape.dark
local polar, around = Shape.polar, Shape.around

local BARK = light(Shape.mix(C.bark, C.coral, 0.3), 0.26)
local BARK_DARK = Shape.mix(C.bark, C.raspberry, 0.15)
local BARK_LIGHT = light(C.bark, 0.42)

local BULB_Y, BULB_R = 8, 17
local ROOM_R, ROOM_TOP = 9.5, 14.5
local FACE_CENTER, FACE_RADII = v3(0, 29, 0), v3(12.5, 14.5, 12.5)
local NEST_Y = 97

type Deck = { turn: number, radius: number, y: number, size: number, gaps: { { number } }, color: Color3 }
-- `gaps`: from, to in degrees around the deck's own middle, where a ramp or the lift arrives.
local DECKS: { Deck } = {
	{ turn = 302, radius = 26, y = 26, size = 20, gaps = { { 75, 239 } }, color = C.coral },
	{ turn = 138, radius = 28, y = 46, size = 19, gaps = { { 150, 262 }, { 10, 100 } }, color = C.lilac },
	{ turn = 26, radius = 25, y = 64, size = 18, gaps = { { 95, 175 }, { 175, 240 } }, color = C.pink },
}

type Ramp = { from: number, to: number, radius: number, y1: number, y2: number, pieces: number, inner: boolean }
local RAMPS: { Ramp } = {
	{ from = 50, to = 288, radius = 19.5, y1 = -0.3, y2 = 26, pieces = 14, inner = false },
	{ from = 286, to = 152, radius = 30, y1 = 26, y2 = 46, pieces = 11, inner = true },
	{ from = 122, to = 44, radius = 27, y1 = 46, y2 = 64, pieces = 9, inner = true },
}

local DreamTree = {}

local function trunk(make: Maker)
	-- Bulb with a room, a round door and two round windows.
	Shape.carved(make, "Bulb", "DreamTreeBulb", at3(0, BULB_Y, 0), BARK, function(): BasePart
		return Shape.combine("subtract", {
			Shape.raw("Ball", Vector3.one * BULB_R * 2, CFrame.identity),
			Shape.raw("Upright", v3(ROOM_R * 2, 14.1, ROOM_R * 2), at3(0, 7.45 - BULB_Y, 0)),
			Shape.raw("Block", v3(8, 6, 14), at3(0, 2.5 - BULB_Y, -14)),
			Shape.raw("Front", v3(8, 8, 14), at3(0, 5.5 - BULB_Y, -14)),
			Shape.raw("Side", v3(40, 4.4, 4.4), at3(0, 9 - BULB_Y, 0)),
		})
	end, function()
		-- Without CSG: upright staves around the room, the door stays open.
		for index = 0, 15 do
			local turn = 11.25 + index * 22.5
			if math.abs(turn - 180) < 140 then
				local stave = around(turn, 12.4, 7.2) * CFrame.Angles(math.rad(6), 0, 0)
				make.add(string.format("Stave_%02d", index), "Upright", v3(6.4, 17, 6.4), stave, BARK)
			end
		end
		make.add("BulbTop", "Egg", v3(32, 12, 32), at3(0, 17, 0), BARK)
	end)

	local core = make.add("Core", "Upright", v3(19, 48, 19), at3(0, 39, 0), BARK, Shape.GHOST)
	make.add("TrunkFace", "Egg", FACE_RADII * 2, at3(FACE_CENTER), BARK)
	make.add("TrunkTop", "Egg", v3(19, 52, 19), at3(0, 48, 0), BARK)
	-- Soft muscles that hide the waist and run from the roots into the branches.
	for index, turn in { 48, 92, 138, 180, 224, 268, 312 } do
		local a, b = polar(turn, 12, 14), polar(turn + 14, 7.2, 54)
		local tone = if index % 2 == 0 then BARK else Shape.mix(BARK, C.bark, 0.25)
		local frame = Shape.along(a, b)
		make.add(`Muscle_0{index}`, "Egg", v3(8, 6, (b - a).Magnitude + 6), frame, tone)
	end

	-- Solid ring behind the soft skin. The door side is made of two cheeks and a lintel.
	for index = 0, 15 do
		local turn = 11.25 + index * 22.5
		if turn > 40 and turn < 320 then
			make.add(string.format("WallGhost_%02d", index), "Block", v3(6.3, 14, 6), around(turn, 12.7, 7.3), BARK, Shape.GHOST)
		end
	end
	for _, side in { -1, 1 } do
		make.add(if side < 0 then "CheekGhostL" else "CheekGhostR", "Block", v3(6.6, 14, 7), at3(7.35 * side, 7.3, -12), BARK, Shape.GHOST)
	end
	make.add("LintelGhost", "Block", v3(8.2, 5, 7), at3(0, 12, -12), BARK, Shape.GHOST)
	return core
end

local function door(make: Maker)
	-- A chunky ring around the round door, two posts below it.
	local color = C.cream
	Shape.limb(make, "DoorArch", {
		v3(-4.9, 0, -16.6), v3(-4.9, 5.5, -16.5), v3(-3.5, 9, -16.2), v3(0, 10.5, -15.9), v3(3.5, 9, -16.2), v3(4.9, 5.5, -16.5), v3(4.9, 0, -16.6),
	}, 1.7, 1.7, color)
	make.add("DoorStep", "Upright", v3(11, 0.8, 11), at3(0, 0.05, -17.5), C.sand, Shape.SOLID)
	local lamp = make.add("DoorLamp", "Ball", Vector3.one * 2, at3(0, 11.9, -16.4), Shape.LAMP)
	Shape.lamp(lamp, 18)
	for _, side in { -1, 1 } do -- windows
		local suffix = if side < 0 then "L" else "R"
		local pane = make.add("Window" .. suffix, "Side", v3(0.5, 4.6, 4.6), at3(15.6 * side, 9, 0), Shape.LAMP, { transparency = 0.25 })
		Shape.lamp(pane)
		make.add("Sill" .. suffix, "Side", v3(1.2, 1, 6), at3(16.4 * side, 6.4, 0), color)
	end
end

local function room(make: Maker)
	local floor = make.add("RoomFloor", "Upright", v3(20, 1, 20), at3(0, 0.1, 0), Shape.WOOD, Shape.SOLID)
	make.add("Threshold", "Block", v3(8.4, 0.9, 9), at3(0, 0.1, -13), Shape.WOOD, Shape.SOLID)
	make.add("RoomCeiling", "Upright", v3(20, 1, 20), at3(0, ROOM_TOP, 0), BARK_LIGHT)
	make.add("Rug", "Upright", v3(11, 0.25, 11), at3(0, 0.7, -0.5), C.berry)
	make.add("RugInner", "Upright", v3(7.5, 0.25, 7.5), at3(0, 0.8, -0.5), C.cream)
	-- A round bed at the back, as if the tree sleeps in itself.
	local bed = around(180, 6, 0) -- its front looks to the back wall
	make.add("BedBase", "Upright", v3(7, 1.6, 7), bed * at3(0, 1.2, 0), Shape.WOOD, Shape.SOLID)
	make.add("BedSoft", "Egg", v3(6.4, 2, 6.4), bed * at3(0, 2.1, 0), C.pearl)
	make.add("BedCover", "Egg", v3(6.8, 2, 4.4), bed * at3(0, 2.4, 1.3), C.lilac)
	make.add("Pillow", "Egg", v3(3.6, 1.4, 2), bed * at3(0, 3.1, -1.9), C.white)
	-- Table with two stools, shelf mushrooms as steps for the eye.
	make.add("Table", "Upright", v3(4, 0.7, 4), at3(5.4, 2.9, 1.2), C.cream, Shape.SOLID)
	make.add("TableLeg", "Upright", v3(1.2, 2.4, 1.2), at3(5.4, 1.6, 1.2), BARK_DARK)
	make.add("Cup", "Upright", v3(0.8, 0.9, 0.8), at3(5, 3.7, 0.8), C.coral)
	make.add("StoolA", "Upright", v3(1.9, 1.5, 1.9), at3(5.2, 1.3, -2.4), C.coral, Shape.SOLID)
	make.add("StoolB", "Upright", v3(1.9, 1.5, 1.9), at3(4.4, 1.3, 4.8), C.water, Shape.SOLID)
	for index = 1, 3 do
		local shelf = around(248 + index * 16, 8.9, 3 + index * 2.4)
		make.add(`Shelf_0{index}`, "Egg", v3(3.4, 0.9, 3.4), shelf, Shape.pick({ C.coral, C.lilac, C.pink }, index))
	end
	make.add("RoomString", "Upright", v3(0.25, 3, 0.25), at3(0, 12.6, 0), Shape.INK)
	local lamp = make.add("RoomLamp", "Ball", Vector3.one * 2.6, at3(0, 10.6, 0), Shape.LAMP, { material = Enum.Material.Neon })
	Shape.lamp(lamp, 20)
	Shape.point(make, "RoomCentre", at3(0, 1, 0))
	Shape.point(make, "DoorPoint", at3(0, 1, -20))
	return floor
end

-- A line on the skin of the face; `points` are (x, y) next to the centre of the face.
local function drawn(make: Maker, name: string, points: { Vector2 }, thick: number, color: Color3)
	local line = {}
	for _, point in points do
		table.insert(line, (Shape.onFront(FACE_CENTER, FACE_RADII, point.X, point.Y) * at3(0, 0, -0.1)).Position)
	end
	Shape.limb(make, name, line, thick, thick, color)
end

local function face(make: Maker)
	local v2 = Vector2.new
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "L" else "R"
		-- Closed eye: a bowl, open to the top, with a long lash outside.
		drawn(make, "Eye" .. suffix, {
			v2(8.1 * side, 2.6), v2(7.1 * side, 0.9), v2(5.3 * side, 0.2), v2(3.5 * side, 0.9), v2(2.6 * side, 2.4),
		}, 1, Shape.INK)
		drawn(make, "Lash" .. suffix, { v2(7.2 * side, 1), v2(8.6 * side, 0.1) }, 0.7, Shape.INK)
		drawn(make, "Brow" .. suffix, { v2(3.6 * side, 6.1), v2(6.8 * side, 5.7) }, 1.1, BARK_DARK)
		local cheek = Shape.onFront(FACE_CENTER, FACE_RADII, 7.6 * side, -2.9)
		make.add("Cheek" .. suffix, "Egg", v3(3.8, 2.6, 0.9), cheek, C.pink)
	end
	local nose = Shape.onFront(FACE_CENTER, FACE_RADII, 0, -0.6)
	make.add("Nose", "Egg", v3(3.4, 2.6, 3), nose, light(BARK, 0.3))
	drawn(make, "Mouth", { v2(-2, -3.6), v2(-0.9, -4.5), v2(0.9, -4.5), v2(2, -3.6) }, 0.8, Shape.INK)
	local snore = Shape.onFront(FACE_CENTER, FACE_RADII, 4.2, -4.6) * at3(0, -0.4, -1.8)
	local bubble = make.add("SnoreBubble", "Ball", Vector3.one * 3.8, snore, Shape.BUBBLE, Shape.GLASS)
	Shape.move(bubble, { bob = 0.6, seconds = 3.6 })
	Shape.point(make, "Face", at3(0, 29, -15))
end

local function roots(make: Maker)
	-- Arches to walk under. `reach` stretches them, `lift` raises the knee.
	local arches = {
		{ turn = 24, lift = 1, reach = 1 },
		{ turn = 78, lift = 1.5, reach = 1.1 },
		{ turn = 244, lift = -2.4, reach = 1.12 },
		{ turn = 286, lift = 0.6, reach = 1 },
	}
	for index, root in arches do
		local function knee(radius: number, y: number, bend: number): Vector3
			return polar(root.turn + bend, 10 + (radius - 10) * root.reach, y)
		end
		Shape.limb(make, `RootArch{index}`, {
			knee(9, 15.5 + root.lift * 0.6, 0), knee(16, 16.4 + root.lift, 1), knee(21.5, 14.4 + root.lift, 3), knee(26, 10, 5), knee(29, 4.4, 7), knee(30.5, -1.5, 8),
		}, 6.4, 5, BARK, Shape.SOLID)
		make.add(`RootFoot{index}`, "Egg", v3(9.5, 5, 9.5), at3(knee(30, 0, 8)), BARK)
	end
	for index, turn in { 124, 162, 204, 326 } do -- low ones, three of them below the ramp
		Shape.limb(make, `RootLow{index}`, { polar(turn, 13, 3.6), polar(turn + 3, 24, 2.4), polar(turn + 9, 33, -1.6) }, 6, 5, BARK, Shape.SOLID)
	end
end

local function ramps(make: Maker)
	for number, ramp in RAMPS do
		local line = Shape.arc(v3(0, ramp.y1, 0), ramp.radius, ramp.from, ramp.to, ramp.pieces, ramp.y2 - ramp.y1)
		local step = math.rad(math.abs(ramp.to - ramp.from)) / ramp.pieces
		for index = 1, ramp.pieces do
			local a, b = line[index], line[index + 1]
			-- Long enough to close the outer edge of the bend.
			local long = (b - a).Magnitude + 3.6 * step + 0.3
			local plank = Shape.along(a, b) * at3(0, -0.5, 0)
			local tone = if index % 2 == 0 then Shape.WOOD else light(Shape.WOOD, 0.22)
			make.add(string.format("Ramp%d_%02d", number, index), "Block", v3(7, 1, long), plank, tone, Shape.SOLID)
		end
		-- Rail on the open side; ramp 2 and 3 are open on both, their inner side gets a kerb of moss balls instead.
		local edge = Shape.arc(v3(0, ramp.y1, 0), ramp.radius + 3.2, ramp.from, ramp.to, ramp.pieces // 2, ramp.y2 - ramp.y1)
		Shape.rail(make, `Ramp{number}Rail`, edge, 3, C.cream, BARK_DARK)
		if ramp.inner then
			local kerb = Shape.arc(v3(0, ramp.y1, 0), ramp.radius - 3.2, ramp.from, ramp.to, ramp.pieces // 2, ramp.y2 - ramp.y1)
			Shape.rail(make, `Ramp{number}Inner`, kerb, 3, C.cream, BARK_DARK, 2)
		end
	end
	-- Shelf mushrooms carry the first ramp.
	for index, turn in { 100, 142, 184, 222, 264 } do
		local y = (turn - 50) / 238 * 26 - 1.2
		local cap = at3(polar(turn, 18, y))
		local color = Shape.pick({ C.coral, C.lilac, C.pink }, index)
		Shape.dome(make, `ShelfCap_0{index}`, v3(6.4, 3.4, 6.4), cap, color, true)
	end
end

local function decks(make: Maker): { Part }
	local floors: { Part } = {}
	for number, deck in DECKS do
		local middle = at3(polar(deck.turn, deck.radius, deck.y))
		local floor = make.add(`Deck_{number}`, "Upright", v3(deck.size, 1.2, deck.size), middle * at3(0, -0.6, 0), C.cream, Shape.SOLID)
		table.insert(floors, floor)
		make.add(`DeckRim_{number}`, "Upright", v3(deck.size + 1.4, 1.6, deck.size + 1.4), middle * at3(0, -1.05, 0), deck.color, Shape.SOLID)
		Shape.dome(make, `DeckBelly_{number}`, v3(deck.size * 0.46, 5.5, deck.size * 0.46), middle * at3(0, -1.7, 0), light(deck.color, 0.35), true)
		-- Arm from the trunk to below the deck.
		local arm = { polar(deck.turn, 6, deck.y - 15), polar(deck.turn, deck.radius * 0.62, deck.y - 9), polar(deck.turn, deck.radius, deck.y - 4) }
		Shape.limb(make, `DeckArm{number}`, arm, 6, 4.4, BARK)
		-- Rail in 30 degree pieces, open where somebody arrives. Neighbours are joined, so they share a post.
		local run: { Vector3 } = {}
		local runs = 0
		for index = 0, 12 do
			local from = index * 30
			local open = index == 12
			for _, gap in deck.gaps do
				open = open or (from + 30 > gap[1] and from < gap[2])
			end
			if not open then
				if #run == 0 then
					table.insert(run, polar(from, deck.size / 2 - 0.4, 0) + middle.Position)
				end
				table.insert(run, polar(from + 30, deck.size / 2 - 0.4, 0) + middle.Position)
			elseif #run > 0 then
				runs += 1
				Shape.rail(make, `Deck{number}Rail{runs}`, run, 3, deck.color, C.cream)
				run = {}
			end
		end
	end
	return floors
end

local function crown(make: Maker)
	local low, mid, top = Shape.mix(C.raspberry, C.pink, 0.62), C.pink, light(C.pink, 0.34)
	make.add("CrownCore", "Ball", Vector3.one * 40, at3(0, 75.5, 0), low)
	local puffs: { { number | Color3 } } = {
		-- turn, radius, y, size, tone. Free: turn 0 .. 52 below y 78 (deck 3).
		{ 74, 22, 72, 25, low }, { 112, 21, 69, 25, low }, { 156, 21, 70, 26, low }, { 200, 22, 69, 26, low }, { 244, 22, 70, 25, low },
		{ 286, 23, 69, 25, low }, { 328, 21, 70, 23, low },
		{ 6, 21, 86, 23, mid }, { 48, 24, 84, 24, mid }, { 88, 26, 82, 28, mid }, { 132, 25, 83, 27, mid }, { 176, 26, 81, 29, mid },
		{ 222, 25, 83, 27, mid }, { 264, 27, 81, 28, mid }, { 306, 25, 82, 27, mid }, { 342, 24, 80, 23, mid },
		{ 60, 22, 94, 18, top }, { 100, 22, 94, 19, top }, { 142, 22.5, 95, 20, top }, { 186, 22, 95, 20, top }, { 230, 22.5, 95, 19, top },
		{ 272, 22, 94, 19, top }, { 312, 22, 94, 19, top }, { 350, 21.5, 93, 17, top },
	}
	for index, puff in puffs do
		local place = at3(polar(puff[1] :: number, puff[2] :: number, puff[3] :: number))
		local part = make.add(string.format("Crown_%02d", index), "Ball", Vector3.one * (puff[4] :: number), place, puff[5] :: Color3)
		part.CastShadow = index <= 16
	end
	-- Small puffs in the seams make it a cloud and not a bunch of grapes; cream blossoms catch the light.
	for index, puff in {
		{ 28, 33, 88, 11 }, { 70, 35, 88, 12 }, { 112, 35, 74, 13 }, { 155, 36, 88, 11 }, { 200, 35.5, 72, 13 }, { 245, 36, 90, 11 },
		{ 286, 37, 74, 13 }, { 325, 34, 88, 12 }, { 353, 31, 72, 11 },
	} do
		local tone = if puff[3] < 80 then low else mid
		make.add(`CrownPuff_0{index}`, "Ball", Vector3.one * puff[4], at3(polar(puff[1], puff[2] - 1.5, puff[3])), tone).CastShadow = false
	end
	for index, spot in { { 350, 32, 88 }, { 8, 30.5, 94 }, { 312, 37, 88 }, { 55, 35, 90 }, { 90, 39, 86 }, { 270, 39.5, 87 }, { 180, 39.5, 87 }, { 335, 33.5, 80 } } do
		make.add(`Blossom_0{index}`, "Egg", v3(4.2, 4.2, 1.4), around(spot[1], spot[2], spot[3]), C.cream)
	end
	-- Branches that show below the crown.
	for index, turn in { 62, 170, 236, 336 } do
		Shape.limb(make, `Branch{index}`, { polar(turn, 4, 50), polar(turn + 6, 13, 59), polar(turn + 8, 21, 70) }, 6, 4, BARK)
	end
end

local function nest(make: Maker): Part
	local floor = make.add("NestFloor", "Upright", v3(26, 1.4, 26), at3(0, NEST_Y - 0.7, 0), light(C.pink, 0.55), Shape.SOLID)
	local spot = make.add("SpotDisc", "Upright", v3(14, 0.4, 14), at3(0, NEST_Y + 0.05, 0), C.pearl, Shape.SOLID)
	-- Woven ring, open towards the lift.
	for ring = 1, 2 do
		local points = Shape.arc(v3(0, NEST_Y + ring * 1.3 - 0.6, 0), 13.3 + ring * 0.4, 48 - ring * 5, 364 + ring * 5, 11)
		Shape.limb(make, `NestRing{ring}`, points, 2.2, 2.2, if ring == 1 then Shape.WOOD else light(Shape.WOOD, 0.25), Shape.SOLID, false)
	end
	for index, turn in { 110, 200, 300 } do
		local cushion = polar(turn, 10, NEST_Y + 0.6)
		make.add(`NestCushion_0{index}`, "Egg", v3(4.6, 1.8, 4.6), at3(cushion), Shape.pick({ C.lilac, C.water, C.coral }, index))
	end
	-- The sprout: one cheeky curl of hair with a dream star hanging from it.
	Shape.limb(make, "Sprout", {
		polar(180, 15, NEST_Y), polar(180, 15.5, NEST_Y + 6), polar(180, 12.5, NEST_Y + 10.6), polar(180, 7, NEST_Y + 12.2), polar(180, 2.6, NEST_Y + 10.4),
	}, 2.2, 1.1, C.forest)
	for index, side in { -1, 1 } do
		local leaf = at3(1.9 * side, NEST_Y + 12, 11) * CFrame.Angles(0, math.rad(-35 * side), math.rad(24 * side)) * at3(3 * side, 0, 0)
		make.add(`SproutLeaf_0{index}`, "Egg", v3(7.4, 1.3, 4), leaf, if index == 1 then C.grass else C.field)
	end
	local lamp = make.add("DreamStar", "Ball", Vector3.one * 2.8, at3(0, NEST_Y + 8.2, 2.6), Shape.LAMP, { material = Enum.Material.Neon })
	Shape.lamp(lamp, 26)
	Shape.move(lamp, { bob = 0.5, seconds = 4 })
	return spot
end

local function lift(make: Maker)
	-- Same contract as Big.bubbleLift (front to the platform, LiftExit 8 studs ahead), so the integrator only adds the tag.
	local up = DECKS[3].y
	local foot = at3(polar(26, 18.5, up)) * CFrame.Angles(0, math.rad(180 - 26), 0)
	local model = Shape.child(make, "NestLift")
	model.add("Rim", "Upright", v3(6.4, 0.5, 6.4), foot * at3(0, 0.1, 0), Shape.LAMP, Shape.SOLID)
	local base = model.add("LiftBase", "Upright", v3(5.4, 0.6, 5.4), foot * at3(0, 0.15, 0), Shape.BUBBLE, Shape.SOLID)
	model.add("Column", "Upright", v3(5, NEST_Y - up, 5), foot * at3(0, (NEST_Y - up) / 2, 0), Shape.BUBBLE, { material = Enum.Material.Glass, transparency = 0.86 })
	model.add("Bubble", "Ball", Vector3.one * 4.8, foot * at3(0, 5, 0), Shape.BUBBLE, Shape.GLASS)
	local exit = Instance.new("Attachment")
	exit.Name = "LiftExit"
	exit.Parent = base
	exit.WorldPosition = (make.at * foot * at3(0, NEST_Y - up, -8)).Position
	model.model:SetAttribute("Height", NEST_Y - up)
	model.model:SetAttribute("Speed", 14)
	Shape.finish(model, base, foot)
	Shape.point(make, "LiftTop", foot * at3(0, NEST_Y - up, 0))
end

local function lanterns(make: Maker, rng: Random)
	local places = {
		{ 40, 21, 57 }, { 70, 26, 62 }, { 105, 16, 60 }, { 232, 24, 60 }, { 262, 27, 60 }, { 300, 24, 60 }, { 330, 19, 62 }, { 352, 15, 61 },
	}
	for index, place in places do
		local long = rng:NextNumber(3, 7)
		local hang = at3(polar(place[1], place[2], place[3]))
		local lantern = Shape.child(make, `Lantern_0{index}`)
		lantern.add("String", "Upright", v3(0.25, long + 3, 0.25), hang * at3(0, -long / 2 + 1.5, 0), Shape.INK)
		local lamp = lantern.add("Lamp", "Ball", Vector3.one * 2.4, hang * at3(0, -long - 1.2, 0), Shape.LAMP, { material = Enum.Material.Neon })
		lantern.add("Cap", "Upright", v3(1.8, 0.7, 1.8), hang * at3(0, -long, 0), Shape.pick({ C.coral, C.lilac, C.deep }, index))
		Shape.lamp(lamp, if index % 3 == 0 then 22 else nil)
		Shape.move(lantern.model, { sway = 7, axis = "Z", seconds = 3.4 + index * 0.2 })
		Shape.finish(lantern, lamp, hang)
	end
end

local function dreams(make: Maker)
	-- Dream bubbles with a small dream inside: a star, a heart-coloured drop, a moon-coloured ball.
	local list: { { Vector3 | number } } = {
		{ v3(3, 114, 2), 5.5 }, { v3(-6, 121, 6), 8 }, { v3(5, 130, 9), 11 }, { v3(-26, 104, -8), 4.4 }, { v3(29, 100, 4), 4 },
	}
	for index, item in list do
		local center, size = item[1] :: Vector3, item[2] :: number
		local dream = Shape.child(make, `Dream_0{index}`)
		local shell = dream.add("DreamBubble", "Ball", Vector3.one * size, at3(center), Shape.BUBBLE, Shape.GLASS)
		dream.add("Dream", "Egg", v3(0.5, 0.42, 0.42) * size, at3(center), Shape.pick({ Shape.LAMP, C.pink, C.lilac }, index))
		Shape.move(dream.model, { bob = 0.6 + size * 0.12, seconds = 4 + index * 0.6, range = 500 })
		Shape.finish(dream, shell, at3(center))
	end
end

local function swing(make: Maker)
	-- Hangs from the arm of deck 1 and swings towards the front.
	local hook = at3(polar(302, 26, 21)) * CFrame.Angles(0, math.rad(-30), 0)
	local model = Shape.child(make, "Swing")
	for _, side in { -1, 1 } do
		model.add(if side < 0 then "RopeL" else "RopeR", "Upright", v3(0.3, 18, 0.3), hook * at3(2.2 * side, -9, 0), C.cream)
	end
	local seat = model.add("SwingSeat", "Block", v3(5.4, 0.7, 2), hook * at3(0, -18.2, 0), C.coral, Shape.SOLID)
	Shape.move(model.model, { sway = 9, axis = "X", seconds = 3.6 })
	Shape.finish(model, seat, hook)
end

local function dressing(make: Maker, rng: Random)
	-- Leaf cushions where the parts meet, small mushrooms on the roots.
	for index, spot in {
		{ 30, 12.5, 41 }, { 332, 12, 42 }, { 64, 13.5, 38 }, { 200, 13, 40 }, { 296, 17, 24 }, { 150, 19, 43 },
	} do
		local size = rng:NextNumber(4.4, 6)
		local color = if index % 2 == 0 then C.grass else C.forest
		make.add(`Leaf_0{index}`, "Egg", v3(size * 1.3, size * 0.7, size), around(spot[1], spot[2], spot[3]), color)
	end
	for index = 1, 7 do -- a scarf of leaves hides the neck
		local leaf = around(-54 + index * 13.5, 11.6, 20.2 - math.abs(index - 4) * -0.35)
		make.add(`Scarf_0{index}`, "Egg", v3(5.6, 4, 3.6), leaf, if index % 2 == 0 then C.grass else C.forest)
	end
	for index, spot in { { 14, 15.6, 14 }, { 340, 15.4, 15 }, { 345, 16.6, 5.5 }, { 20, 16.8, 3.5 } } do
		local size = rng:NextNumber(2.4, 3.4)
		local cap = around(spot[1], spot[2], spot[3])
		make.add(`TrunkCap_0{index}`, "Egg", v3(size, size * 0.4, size), cap, if index % 2 == 0 then C.coral else C.lilac)
	end
end

function DreamTree.build(parent: Instance, at: CFrame, opts: Options?): Model
	local rng = Shape.random(opts)
	local make = Shape.start(parent, "GreatDreamTree", at)
	make.model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent -- seen from everywhere
	local core = trunk(make)
	door(make)
	room(make)
	face(make)
	roots(make)
	ramps(make)
	decks(make)
	crown(make)
	nest(make)
	lift(make)
	lanterns(make, rng)
	dreams(make)
	swing(make)
	dressing(make, rng)
	return Shape.finish(make, core)
end

return table.freeze(DreamTree)
