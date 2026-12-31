--!strict
-- Things that somebody has just put down: watering cans, wheelbarrows, seed sacks.
--
-- DIMENSIONS (studs)
--   can      variant 1 classic 3.4 high, 2 snail 3.2, 3 giant 11 high with a flower inside      7 / 9 / 9 parts
--   barrow   7 long, 3.6 wide; load: 1 flowers, 2 pompoms, 3 empty and tipped over               9 to 13 parts
--   sacks    1 one open sack, 2 a pile of three, 3 a leaning pair with a scoop                    4 to 6 parts
--   Toy scale: about 1.4 times as big as the real thing beside a player of 5 studs.
--
-- WORKED EXAMPLE can 1 at scale 1: body y 0 to 2.6, Ø 2.8. Spout from (0, 0.9, -1.2) to (0, 3, -3.4): it leaves the
-- body near its foot and ends above the rim, so that no water would run out.

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn = S.at, S.turn

local GardenTools = {}

-- Handle: half ring standing in the YZ plane, radius 1, made of five rods.
local function halfRing(): { S.Solid }
	local solids: { S.Solid } = {}
	for index = 1, 5 do
		local a, b = math.rad(-100 + index * 40 - 40), math.rad(-100 + index * 40)
		local place, length = S.between(v3(0, math.sin(a), math.cos(a)), v3(0, math.sin(b), math.cos(b)))
		table.insert(solids, { shape = "Front", size = v3(0.3, 0.3, length + 0.12), at = place })
	end
	return solids
end
local HANDLE = S.recipe("FieldsHandle", 50, halfRing())

export type Options = { variant: number?, color: number? }
local TONES = { C.coral, C.lilac, S.SKY, C.pink }

function GardenTools.wateringCan(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local tone = TONES[((wish.color or variant) - 1) % #TONES + 1]
	local k = if variant == 3 then 3.2 else 1
	local look: S.Look = { collide = variant == 3 }
	local model = S.model(parent, "WateringCan")
	local body: BasePart
	if variant == 2 then
		-- a snail: the can is its shell, the spout its neck
		body = S.part(model, "Shell", "Side", v3(2, 3, 3), frame * at(0, 1.6, 0.3), tone, look)
		S.part(model, "Swirl", "Side", v3(2.3, 1.7, 1.7), frame * at(0, 1.6, 0.3), C.cream)
		S.part(model, "Foot", "Egg", v3(1.8, 1, 5), frame * at(0, 0.3, -0.4), C.cream)
		S.bar(model, "Neck", "Front", frame, v3(0, 0.6, -2), v3(0, 2.7, -2.9), 0.9, C.cream)
		S.part(model, "Head", "Ball", Vector3.one * 1.5, frame * at(0, 3, -3), C.cream)
		S.eyes(model, frame * at(0, 3, -3.68), 0.7, 0.45)
	else
		body = S.part(model, "Body", "Upright", v3(2.8, 2.6, 2.8) * k, frame * at(0, 1.3 * k, 0), tone, look)
		S.part(model, "Belly", "Upright", v3(3.05, 0.7, 3.05) * k, frame * at(0, 0.7 * k, 0), C.cream)
		S.part(model, "Rim", "Upright", v3(3, 0.35, 3) * k, frame * at(0, 2.6 * k, 0), C.cream)
		S.bar(model, "Spout", "Front", frame, v3(0, 0.9, -1.2) * k, v3(0, 3, -3.4) * k, 0.6 * k, tone, look)
		S.part(model, "Rose", "Front", v3(1.5, 1.5, 0.5) * k, frame * at(0, 3.1 * k, -3.5 * k) * turn(43, 0, 0), C.cream)
		S.fused(model, "Grip", HANDLE, v3(1.3, 1.2, 1.2) * k, frame * at(0, 1.6 * k, 1.3 * k), C.cream)
		if variant == 3 then
			S.part(model, "Bush", "Egg", v3(2.5, 1.4, 2.5) * k, frame * at(0, 2.8 * k, 0), S.LEAF)
			S.blossom(model, "Bloom", frame * at(0, 3.5 * k, -0.4 * k) * turn(-28, 0, 0), 6, C.white, C.pink)
		else
			S.part(model, "Inside", "Upright", v3(2.4, 0.3, 2.4), frame * at(0, 2.7, 0), C.water, S.WATER)
		end
	end
	return S.finish(model, body, frame)
end

function GardenTools.wheelbarrow(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local tone = TONES[((wish.color or variant + 1) - 1) % #TONES + 1]
	local model = S.model(parent, "Wheelbarrow")
	-- the third one lies tipped forward on its nose
	local base = if variant == 3 then frame * at(0, 0.5, -1) * turn(-24, 0, 0) else frame
	local tray = S.part(model, "Tray", "Block", v3(3.4, 1.4, 4), base * at(0, 2.1, 0.2), tone, S.SOLID)
	S.part(model, "Nose", "Side", v3(3.4, 1.9, 1.9), base * at(0, 2.2, -1.9), tone, S.SOLID)
	S.part(model, "Lip", "Block", v3(3.8, 0.4, 5.2), base * at(0, 2.85, -0.2), C.cream)
	S.part(model, "Wheel", "Side", v3(0.9, 2.2, 2.2), base * at(0, 1.1, -2.9), C.raspberry)
	S.part(model, "Hub", "Side", v3(1.2, 0.9, 0.9), base * at(0, 1.1, -2.9), C.cream)
	for _, side in { -1, 1 } do
		S.bar(model, "Shaft", "Front", base, v3(side * 1.2, 1.3, 0.6), v3(side * 1.6, 2.7, 4.6), 0.5, S.WOOD)
		S.bar(model, "Leg", "Front", base, v3(side * 1.3, 1.6, 1.5), v3(side * 1.3, -0.1, 1.7), 0.5, S.WOOD)
	end
	if variant == 1 then
		S.part(model, "Leaves", "Egg", v3(3.3, 2, 4.4), base * at(0, 3, -0.2), S.LEAF)
		S.blossom(model, "Bloom", base * at(-0.7, 3.8, -1) * turn(-34, 0, 0), 1.9, C.white, C.coral)
		S.part(model, "Pom", "Ball", Vector3.one * 1.5, base * at(0.8, 4.1, 0.5), C.pink)
	elseif variant == 2 then
		S.part(model, "Pom", "Ball", Vector3.one * 2.4, base * at(-0.5, 3.6, -1), C.pink)
		S.part(model, "Pom_2", "Ball", Vector3.one * 2, base * at(0.6, 3.5, 0.9), C.white)
		S.part(model, "Pom_3", "Ball", Vector3.one * 1.7, base * at(0.7, 4.5, -0.3), C.lilac)
	end
	return S.finish(model, tray, frame)
end

function GardenTools.seedSacks(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local tone = TONES[((wish.color or variant) - 1) % #TONES + 1]
	local cloth = S.mix(C.sand, C.cream, 0.4)
	local model = S.model(parent, "SeedSacks")
	local first: BasePart
	if variant == 1 then
		first = S.part(model, "Sack", "Egg", v3(3, 3.4, 2.8), frame * at(0, 1.2, 0), cloth, S.SOLID)
		S.part(model, "Mouth", "Upright", v3(2.5, 0.9, 2.5), frame * at(0, 2.6, 0), S.mix(cloth, C.white, 0.4))
		S.part(model, "Seeds", "Egg", v3(2.1, 0.9, 2.1), frame * at(0, 3.05, 0), tone)
		S.fused(model, "Badge", S.HEART, v3(1.2, 1.2, 1.6), frame * at(0, 1.5, -1.35), tone)
	elseif variant == 2 then
		first = S.part(model, "Sack", "Egg", v3(3.6, 1.9, 2.6), frame * at(-1.4, 0.7, 0) * turn(0, 14, 0), cloth, S.SOLID)
		S.part(model, "Sack_2", "Egg", v3(3.6, 1.9, 2.6), frame * at(1.6, 0.7, 0.2) * turn(0, -20, 0), S.mix(cloth, tone, 0.3), S.SOLID)
		S.part(model, "Sack_3", "Egg", v3(3.5, 1.8, 2.5), frame * at(0.1, 2.1, 0.1) * turn(0, 65, 0), cloth, S.SOLID)
		S.part(model, "Band", "Side", v3(0.5, 1.95, 1.95), frame * at(0.1, 2.1, 0.1) * turn(0, 65, 0), tone)
	else
		for _, side in { -1, 1 } do
			local place = frame * at(side * 1.15, 1.5, 0) * turn(0, 0, side * 12)
			S.part(model, "Sack", "Egg", v3(2.6, 3.8, 2.4), place, if side < 0 then cloth else S.mix(cloth, tone, 0.35), S.SOLID)
			S.part(model, "Tie", "Upright", v3(1.3, 0.5, 1.3), place * at(0, 1.7, 0), tone)
			S.part(model, "Ear", "Egg", v3(1.7, 1, 1), place * at(0, 2.2, 0), cloth)
		end
		first = model:FindFirstChild("Sack") :: BasePart
	end
	return S.finish(model, first, frame)
end

return GardenTools
