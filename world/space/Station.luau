--!strict
-- Pip Station, the harbour of the Starsea: a round plaza under glass, six piers like the rays of a star, a turning
-- ring below them and Pip's head on top as the landmark. `at` is the middle of the plaza floor (y 0), entrance side -Z.
--
--   part         radius       y                notes
--   deck         0..42        0                walkable, flat
--   dome         48           -8..40           glass, never solid
--   parapet      42           0..3.4           solid, invisible wall up to 16 over it; six doors, 13 wide, 11 high
--   piers        40..92       0                12 wide, invisible walls 12 high at both sides
--   pads         97           0                28 wide; ships land from above. DockPoint in the middle of each
--   ring         76           -26              tube 15, turns (Spin 3); clear of the pads and 18 under the piers
--   bowl         0..45        -46..0           the belly, lamp at the bottom
--   Pip's head   -            50..88           looks to -Z
--
-- Solid: deck, piers, pads, parapet, furniture. Furniture stands close to the parapet, so there is no pocket behind it.
-- Markers: DockPoint_1..6 (middle of a pad, front -Z looks outwards), PlazaSpawn, KioskSpot, BoardSpot, HarbourVolume (cube, 420 wide),
-- RescueVolume (disc under everything: whoever falls into it goes back to PlazaSpawn).

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

type Add = Forms.Add
export type Options = { seed: number? }

local V = Vector3.new
local S = Forms.STATION
local WHITE, CREAM, INK, GOLD = Kit.WHITE, Kit.CREAM, Kit.INK, Kit.GOLD
local SOLID: Forms.Look = { collide = true }
local HIDDEN: Forms.Look = { transparency = 1, collide = true }
local PIERS = 6
local DECK, PAD_AT, PAD = 42, 97, 28
local PIER_COLORS = { S.trim, S.coral, Forms.GLIMMER.crystals[2] }

local Station = {}

-- Deck, parapet and dome ----------------------------------------------------------------

local function plaza(model: Model, at: CFrame): Part
	local add = Forms.adder(model, at, true)
	-- Cylinders have 24 sides; the darker plate below is wider and hides that.
	add("DeckRim", "Upright", V(92, 2.4, 92), CFrame.new(0, -1.7, 0), S.trim, SOLID)
	local deck = add("Deck", "Upright", V(87, 2, 87), CFrame.new(0, -1, 0), S.deck, SOLID)
	add("DeckRing", "Upright", V(62, 0.3, 62), CFrame.new(0, 0, 0), S.deckLight)
	add("DeckMiddle", "Upright", V(36, 0.3, 36), CFrame.new(0, 0.08, 0), S.deck)
	for index = 1, PIERS do -- a painted ray to every door
		local color = PIER_COLORS[(index - 1) % #PIER_COLORS + 1]
		local frame = Forms.around(index * 60 - 60, 30, 0.05)
		add(`Ray_0{index}`, "Block", V(5, 0.3, 24), frame, Kit.mix(color, WHITE, 0.35))
	end

	for index = 1, PIERS do
		-- Four stretches of parapet between two doors: 60 degrees minus 18 for the door.
		for part = 1, 4 do
			local degrees = (index - 1) * 60 + 9 + (part - 0.5) * 10.5
			local wall = Forms.around(degrees, DECK, 1.7)
			add(`Parapet_{index}_{part}`, "Block", V(8.2, 3.4, 1.6), wall, S.hull, SOLID)
			add(`Rail_{index}_{part}`, "Side", V(8.4, 1.5, 1.5), Forms.around(degrees, DECK, 3.6), S.trim)
			add(`Guard_{index}_{part}`, "Block", V(8.4, 16, 1.6), Forms.around(degrees, DECK, 10), WHITE, HIDDEN)
		end
	end
	return deck
end

local function dome(model: Model, at: CFrame)
	local add = Forms.adder(model, at)
	Forms.dome(model, "DomeGlass", at * CFrame.new(0, 0.2, 0), 94, 39.8, S.glass, { material = Enum.Material.Glass, transparency = 0.8 })
	-- Ribs from the doors' posts to the crown. The ball is centred on y -8, so a rib starts at 14 degrees.
	for index = 1, PIERS do
		local plane = CFrame.new(0, -8, 0) * Forms.turn(0, index * 60 - 30, 0)
		for part = 1, 7 do
			local from, to = 10 + (part - 1) * 10.6, 10 + part * 10.6
			local a, b = plane * (Forms.direction(from, 0) * 48.4), plane * (Forms.direction(to, 0) * 48.4)
			local frame, long = Forms.between(a, b)
			add(`Rib_{index}_{part}`, "Front", V(1.9, 1.9, long + 0.5), frame, S.hull)
		end
	end
	Forms.ring(add, "DomeBelt", CFrame.new(0, 20, 0), { radius = 39, tube = 1.5, segments = 24, colors = { S.hull } })
	Forms.ring(add, "CrownRing", CFrame.new(0, 38.6, 0), { radius = 11.5, tube = 3, segments = 14, colors = { S.trim } })
end

-- The belly: a stack of eggs with portholes, so it is a friendly pot and no half ball.
local function belly(model: Model, at: CFrame)
	local add = Forms.adder(model, at)
	Forms.bowl(model, "BowlUpper", at * CFrame.new(0, -2.9, 0), 90, 36, S.hull)
	add("BowlBelt", "Egg", V(86, 9, 86), CFrame.new(0, -17, 0), S.coral)
	add("BowlLower", "Egg", V(56, 40, 56), CFrame.new(0, -30, 0), S.shade)
	add("BowlTip", "Egg", V(27, 22, 27), CFrame.new(0, -45, 0), S.trim)
	local lamp = add("BowlLamp", "Ball", Vector3.one * 11, CFrame.new(0, -56, 0), S.window, Forms.NEON)
	Forms.motion(lamp, { pulse = 0.4, pulseSeconds = 3 })
	for index = 1, 18 do
		-- 8 under the rim the bowl is 45 * sqrt(1 - (8 / 36)^2) = 43.9 wide.
		local out = Forms.direction(-14, index * 20 + 10)
		local porthole = Forms.outward(Forms.direction(0, index * 20 + 10) * 43.7 - V(0, 10.9, 0), out)
		add(string.format("BowlWindow_%02d", index), "Egg", V(4.6, 1.4, 4.6), porthole, S.window, Forms.NEON)
	end
end

-- Piers and pads -------------------------------------------------------------------------

local function pier(model: Model, at: CFrame, index: number)
	local color = PIER_COLORS[(index - 1) % #PIER_COLORS + 1]
	local pale = Kit.mix(color, WHITE, 0.45)
	local arm = Forms.model(model, `Pier_{index}`)
	local home = at * Forms.turn(0, index * 60 - 60, 0) -- -Z of this frame runs along the pier
	local add = Forms.adder(arm, home, true)

	add("Beam", "Egg", V(10, 7, 62), CFrame.new(0, -5.2, -62), S.shade)
	local floor = add("Floor", "Block", V(12, 1.6, 46), CFrame.new(0, -0.85, -64), S.deckLight, SOLID)
	add("Carpet", "Block", V(5, 0.3, 42), CFrame.new(0, -0.02, -62), pale)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		add("Curb" .. suffix, "Front", V(1.8, 1.8, 42), CFrame.new(6 * side, 0.2, -63), color)
		add("Guard" .. suffix, "Block", V(1.6, 12, 43), CFrame.new(6.4 * side, 5.5, -63), WHITE, HIDDEN)
		for lamp = 1, 4 do
			local name = `Runway{suffix}_0{lamp}`
			add(name, "Egg", V(1.7, 1.3, 1.7), CFrame.new(6 * side, 1.3, -38 - lamp * 10), S.window, Forms.NEON):SetAttribute("Order", lamp)
		end
	end

	-- Door: two fat posts and a round arch with a lamp. Opening 13 wide, 11 high in the middle.
	local door = CFrame.new(0, 0, -DECK - 0.6)
	for _, side in { -1, 1 } do
		add(if side < 0 then "PostLeft" else "PostRight", "Upright", V(3.2, 6, 3.2), door * CFrame.new(8.2 * side, 3, 0), color, SOLID)
	end
	Forms.ring(add, "Arch", door * CFrame.new(0, 5.4, 0) * Forms.turn(90, 0, 0), {
		radius = 8.2, tube = 3.2, segments = 8, colors = { color, pale }, from = -90, to = 90,
	})
	add("ArchLamp", "Ball", Vector3.one * 3, door * CFrame.new(0, 14.2, -1.4), S.window, Forms.NEON)

	-- Pad: the same round plate with a star as on the planets, only larger.
	local pad = CFrame.new(0, 0, -PAD_AT)
	Forms.bowl(arm, "PadBelly", home * pad * CFrame.new(0, -1.9, 0), 27, 10, S.shade)
	add("PadRim", "Upright", V(PAD + 2.4, 1.7, PAD + 2.4), pad * CFrame.new(0, -1.05, 0), INK, SOLID)
	add("PadPlate", "Upright", V(PAD, 2, PAD), pad * CFrame.new(0, -0.98, 0), S.deck, SOLID)
	add("PadColor", "Upright", V(18, 0.3, 18), pad * CFrame.new(0, 0, 0), color)
	for bar = 1, 3 do
		add(`PadStar_0{bar}`, "Block", V(11, 0.3, 1.8), pad * CFrame.new(0, 0.08 + bar * 0.02, 0) * Forms.turn(0, bar * 60, 0), WHITE)
	end
	for lamp = 1, 8 do
		local spot = pad * Forms.around(lamp * 45 + 22.5, PAD / 2 + 0.4, 0.3)
		add(`PadLamp_0{lamp}`, "Egg", V(1.9, 1.5, 1.9), spot, Kit.mix(color, WHITE, 0.25), Forms.NEON):SetAttribute("Order", lamp)
	end
	local dock = Forms.marker(model, `DockPoint_{index}`, home * pad)
	dock:SetAttribute("PadId", `station_{index}`)
	Kit.setPivot(arm, floor, home)
end

-- Turning ring ------------------------------------------------------------------------

local function wheel(model: Model, at: CFrame, rng: Random)
	local ring = Forms.model(model, "Wheel")
	local center = at * CFrame.new(0, -26, 0)
	local add = Forms.adder(ring, center)
	local radius, tube = 76, 15
	local pieces = Forms.ring(add, "Tube", CFrame.identity, {
		radius = radius, tube = tube, segments = 36, colors = { S.hull, S.hull, S.hull, S.hull, S.hull, S.shade },
	})
	Forms.ring(add, "Stripe", CFrame.new(0, 0, 0), { radius = radius + 6.6, tube = 2.2, segments = 36, colors = { S.coral } })
	for index = 1, 60 do -- windows under and over the stripe
		local row = if index % 2 == 0 then 1 else -1
		local spot = Forms.around(index * 6, radius, 0) * Forms.turn(24 * row, 0, 0) * CFrame.new(0, 0, -tube / 2)
		local lit = index % 7 ~= 0
		add(string.format("Window_%02d", index), "Egg", V(3.2, 2.6, 1), spot, if lit then S.window else INK, if lit then Forms.NEON else nil)
	end
	for index = 1, 6 do
		local turn = Forms.turn(0, index * 60, 0)
		add(`Spoke_0{index}`, "Front", V(5, 5, 44), turn * CFrame.new(0, 0, -49), S.shade)
		add(`SpokeCuff_0{index}`, "Front", V(7.4, 7.4, 4), turn * CFrame.new(0, 0, -67), S.trim)
		-- Small gardens under glass on top of the ring.
		local garden = turn * Forms.turn(0, 30, 0) * CFrame.new(0, tube / 2 - 1, -radius)
		add(`GardenRim_0{index}`, "Upright", V(13, 2.4, 13), garden * CFrame.new(0, 0.6, 0), S.trim)
		add(`GardenLawn_0{index}`, "Egg", V(11.6, 4, 11.6), garden * CFrame.new(0, 1.6, 0), S.leaf)
		add(`GardenGlass_0{index}`, "Ball", Vector3.one * 12.4, garden * CFrame.new(0, 3, 0), S.glass, { material = Enum.Material.Glass, transparency = 0.7 })
		local crown = Forms.POMPOM.puffs[index % 4 + 1]
		add(`GardenTree_0{index}`, "Ball", Vector3.one * rng:NextNumber(4, 5.2), garden * CFrame.new(1.4, 5.6, 0.6), crown)
		add(`GardenBush_0{index}`, "Ball", Vector3.one * 3.2, garden * CFrame.new(-2.4, 4, -1), Kit.mix(crown, WHITE, 0.4))
	end
	Kit.setPivot(ring, pieces[1], center)
	Forms.motion(ring, { spin = 3 })
end

-- Pip's head -------------------------------------------------------------------------------
-- The same robot as at every kiosk (Kit.pip), only the head, about nine times as large.

local function pipHead(model: Model, at: CFrame)
	local head = Forms.model(model, "PipHead")
	local center = at * CFrame.new(0, 62, 0)
	local add = Forms.adder(head, center)
	local face = Forms.GLIMMER.vein
	add("Neck", "Upright", V(9, 12, 9), CFrame.new(0, -17, 0), INK)
	add("NeckCuff", "Upright", V(17, 4, 17), CFrame.new(0, -21, 0), S.trim)
	local skull = add("Skull", "Egg", V(34, 28, 28), CFrame.identity, CREAM)
	add("Screen", "Egg", V(26, 18, 6), CFrame.new(0, 0, -12), Kit.mix(INK, Forms.SPACE.deep, 0.6))
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		add("Eye" .. suffix, "Egg", V(4.6, 7, 2), CFrame.new(6 * side, 1.2, -14.4), face, Forms.NEON)
		add("Smile" .. suffix, "Egg", V(3.4, 1.4, 1.2), CFrame.new(2.6 * side, -4.2, -14.5) * Forms.turn(0, 0, 32 * side), face, Forms.NEON)
		add("Cheek" .. suffix, "Egg", V(4, 2.4, 1), CFrame.new(9.2 * side, -3.6, -13.4) * Forms.turn(0, -14 * side, 0), S.coral)
		add("Ear" .. suffix, "Side", V(5, 11, 11), CFrame.new(17.4 * side, 0, 0), S.trim)
		add("EarLamp" .. suffix, "Side", V(1.6, 6, 6), CFrame.new(20.3 * side, 0, 0), S.window, Forms.NEON)
	end
	add("Smile", "Egg", V(4, 1.4, 1.2), CFrame.new(0, -5, -14.7), face, Forms.NEON)
	add("Rod", "Upright", V(2, 9, 2), CFrame.new(0, 17.6, 0), INK)
	local lamp = add("RodLamp", "Ball", Vector3.one * 6, CFrame.new(0, 23.5, 0), S.window, Forms.NEON)
	Forms.motion(lamp, { pulse = 0.5, pulseSeconds = 2 })
	Kit.setPivot(head, skull, center * CFrame.new(0, -14, 0))
	Forms.motion(head, { sway = 5, swayAxis = "Y", swaySeconds = 9 })

	-- Two dishes on the crown, they look for shooting stars.
	for index, side in { -1, 1 } do
		local dish = Forms.model(model, `Dish_0{index}`)
		local foot = at * CFrame.new(24 * side, 32, 14)
		local addDish = Forms.adder(dish, foot)
		local mast = addDish("Mast", "Upright", V(1.6, 9, 1.6), CFrame.new(0, 3, 0), INK)
		local bowl = CFrame.new(0, 9, 0) * Forms.turn(38, -40 * side, 0)
		addDish("Bowl", "Egg", V(13, 13, 4), bowl, S.hull)
		addDish("BowlInner", "Egg", V(10.6, 10.6, 3), bowl * CFrame.new(0, 0, -1), S.coral)
		addDish("Horn", "Front", V(0.9, 0.9, 5), bowl * CFrame.new(0, 0, -4), INK)
		addDish("HornLamp", "Ball", Vector3.one * 1.8, bowl * CFrame.new(0, 0, -6.6), S.window, Forms.NEON)
		Kit.setPivot(dish, mast, foot)
		Forms.motion(dish, { spin = 12 * side })
	end
end

-- Furniture of the plaza ----------------------------------------------------------------------

local function bench(model: Model, at: CFrame, index: number, color: Color3)
	local seat = Kit.model(model, `Bench_0{index}`)
	local add = Forms.adder(seat, at, true)
	local plank = add("Seat", "Block", V(8, 0.8, 2.8), CFrame.new(0, 1.4, 0), color, SOLID) -- top at 1.8, like all seats
	add("SeatFront", "Side", V(8, 0.8, 0.8), CFrame.new(0, 1.4, -1.4), color)
	add("Back", "Side", V(8, 2, 2), CFrame.new(0, 3, 1.5), Kit.mix(color, WHITE, 0.35))
	for foot, side in { -1, 1 } do
		add(`Foot_0{foot}`, "Upright", V(1.6, 1.2, 1.6), CFrame.new(2.8 * side, 0.6, 0), INK)
	end
	Kit.setPivot(seat, plank, at)
end

local function planter(model: Model, at: CFrame, index: number, rng: Random)
	local pot = Kit.model(model, `Planter_0{index}`)
	local add = Forms.adder(pot, at, true)
	local body = add("Pot", "Upright", V(6.4, 2.6, 6.4), CFrame.new(0, 1.3, 0), S.hull, SOLID)
	add("PotRim", "Upright", V(7, 0.8, 7), CFrame.new(0, 2.5, 0), PIER_COLORS[index % 3 + 1])
	add("Soil", "Egg", V(6, 2, 6), CFrame.new(0, 2.7, 0), S.leaf)
	local crown = Forms.POMPOM.puffs[index % 4 + 1]
	add("Trunk", "Upright", V(1.2, 6, 1.2), CFrame.new(0, 5, 0), CREAM)
	add("Crown", "Ball", Vector3.one * rng:NextNumber(5.4, 6.6), CFrame.new(0, 9, 0), crown)
	add("CrownSide", "Ball", Vector3.one * 3.8, CFrame.new(2, 7.6, 0.8), Kit.mix(crown, Forms.SPACE.dusk, 0.18))
	for flower = 1, 3 do
		local spot = Forms.around(flower * 120 + index * 30, 2.3, 3.8)
		add(`Flower_0{flower}`, "Ball", Vector3.one * 1, spot, Kit.mix(crown, WHITE, 0.5))
	end
	Kit.setPivot(pot, body, at)
end

local function questBoard(model: Model, at: CFrame)
	local board = Kit.model(model, "QuestBoard")
	local add = Forms.adder(board, at, true)
	for index, side in { -1, 1 } do
		add(`Post_0{index}`, "Upright", V(1.2, 9, 1.2), CFrame.new(5.6 * side, 4.5, 0), INK, SOLID)
		add(`Knob_0{index}`, "Ball", Vector3.one * 2, CFrame.new(5.6 * side, 9.3, 0), GOLD)
	end
	local plate = add("Plate", "Block", V(11, 6, 0.8), CFrame.new(0, 5.4, 0), S.trim, SOLID)
	add("Paper", "Block", V(10, 5, 0.3), CFrame.new(0, 5.4, -0.45), Kit.PAPER)
	-- Three notes with a picture: a star, a heart, a planet. No text.
	local colors = { Forms.SPACE.lamp, Forms.SPACE.rose, Forms.GLIMMER.crystals[2] }
	for index, x in { 3.1, 0, -3.1 } do
		local note = CFrame.new(x, 5.4, -0.68) * Forms.turn(0, 0, (index - 2) * 5)
		add(`Note_0{index}`, "Block", V(2.7, 3.4, 0.2), note, colors[index])
		add(`Pin_0{index}`, "Ball", Vector3.one * 0.6, note * CFrame.new(0, 1.4, -0.15), S.coral)
		local icon = note * CFrame.new(0, -0.2, -0.16)
		if index == 1 then
			for bar = 1, 3 do
				add(`Star_0{bar}`, "Egg", V(0.5, 1.8, 0.2), icon * Forms.turn(0, 0, bar * 60), WHITE)
			end
		elseif index == 2 then
			for half, side in { -1, 1 } do
				add(`Heart_0{half}`, "Egg", V(0.9, 1.6, 0.2), icon * CFrame.new(0.32 * side, 0, 0) * Forms.turn(0, 0, -36 * side), WHITE)
			end
		else
			add("Planet", "Egg", V(1.3, 1.3, 0.2), icon, WHITE)
			add("PlanetRing", "Egg", V(2.2, 0.4, 0.26), icon * Forms.turn(0, 0, 18), S.trim)
		end
	end
	Kit.setPivot(board, plate, at)
end

-- In the middle: a small star map, both planets turn around a warm sun.
local function starTable(model: Model, at: CFrame)
	local sculpture = Kit.model(model, "StarTable")
	local add = Forms.adder(sculpture, at, true)
	local base = add("Base", "Upright", V(13, 1.6, 13), CFrame.new(0, 0.8, 0), S.trim, SOLID)
	add("Basin", "Upright", V(11, 0.4, 11), CFrame.new(0, 1.6, 0), INK)
	add("Column", "Upright", V(2.4, 6, 2.4), CFrame.new(0, 4, 0), S.hull)
	local orrery = Forms.model(sculpture, "Orrery")
	local center = at * CFrame.new(0, 10, 0)
	local addOrbit = Forms.adder(orrery, center)
	local sun = addOrbit("Sun", "Ball", Vector3.one * 4.4, CFrame.identity, S.window, Forms.NEON)
	Forms.ring(addOrbit, "Orbit", CFrame.identity, { radius = 7.4, tube = 0.45, segments = 20, colors = { GOLD } })
	addOrbit("Pompom", "Ball", Vector3.one * 3, CFrame.new(7.4, 0, 0), Forms.POMPOM.base)
	addOrbit("PompomBand", "Egg", V(4.4, 0.4, 4.4), CFrame.new(7.4, 0, 0) * Forms.turn(0, 0, 18), Forms.POMPOM.bubble)
	addOrbit("Glimmer", "Ball", Vector3.one * 3.4, CFrame.new(-7.4, 0, 0), Forms.GLIMMER.land)
	addOrbit("GlimmerCap", "Egg", V(2.4, 1, 2.4), CFrame.new(-7.4, 1.4, 0), Forms.GLIMMER.ice)
	Kit.setPivot(orrery, sun, center)
	Forms.motion(orrery, { spin = 14 })
	local lamp = Forms.marker(sculpture, "PlazaLight", at * CFrame.new(0, 14, 0))
	Kit.light(lamp, "Light", 60, 0.6, Forms.SPACE.lamp)
	Kit.setPivot(sculpture, base, at)
end

local function furnish(model: Model, at: CFrame, rng: Random)
	starTable(model, at)
	-- Doors are at 0, 60, 120 ... degrees; everything stands between them, against the parapet.
	for index = 1, 6 do
		local middle = index * 60 - 30
		if index <= 4 then
			local color = PIER_COLORS[index % 3 + 1]
			bench(model, at * Forms.around(middle, 38.6) * Forms.turn(0, 180, 0), index, color) -- looks to the middle
			planter(model, at * Forms.around(middle - 11.6, 37.6), index * 2 - 1, rng)
			planter(model, at * Forms.around(middle + 11.6, 37.6), index * 2, rng)
		elseif index == 5 then
			questBoard(model, at * Forms.around(middle, 39) * Forms.turn(0, 180, 0))
			Forms.marker(model, "BoardSpot", at * Forms.around(middle, 29) * Forms.turn(0, 180, 0))
		else
			local spot = at * Forms.around(middle, 30) * Forms.turn(0, 180, 0)
			local add = Forms.adder(model, spot)
			add("KioskCarpet", "Upright", V(15, 0.3, 15), CFrame.new(0, 0.12, 0), S.coral)
			Forms.marker(model, "KioskSpot", spot)
		end
	end
	-- Festoon lights from rib to rib make the dome feel lived in.
	local add = Forms.adder(model, at)
	for index = 1, 30 do
		local sag = math.abs(index % 5 - 2.5) * 0.8
		local color = if index % 2 == 0 then S.window else PIER_COLORS[index % 3 + 1]
		add(string.format("Festoon_%02d", index), "Ball", Vector3.one * 1.3, Forms.around(index * 12, 37, 17 + sag), color, Forms.NEON)
	end
end

-- Example: DockPoint_2 is Angles(0, 60 deg, 0) * (0, 0, -97) = (-84.0, 0, -48.5); its front (-Z) keeps looking outwards.
function Station.build(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local rng = Random.new(options.seed or 3)
	local model = Forms.model(parent, "PipStation", true)
	local deck = plaza(model, at)
	dome(model, at)
	belly(model, at)
	for index = 1, PIERS do
		pier(model, at, index)
	end
	wheel(model, at, rng)
	pipHead(model, at)
	furnish(model, at, rng)

	Forms.marker(model, "PlazaSpawn", at * CFrame.new(0, 3, -20) * Forms.turn(0, 180, 0))
	Forms.marker(model, "HarbourVolume", at, Vector3.one * 420)
	Forms.marker(model, "RescueVolume", at * CFrame.new(0, -110, 0), V(420, 40, 420))
	Kit.setPivot(model, deck, at)
	return model
end

return Station
