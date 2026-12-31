--!strict
-- Hum pods, the homes of the Hummbos, and pompom bales that lie in the fields instead of hay.
--
-- DIMENSIONS (studs)
--   pod    1 skep: four rolls, 5.4 high, on a table           8 parts
--          2 hanging pod on a crook, 9 high                    9 parts
--          3 tower of three pods with roofs, 10.5 high        14 parts
--   bale   1 roll Ø 5, 4.5 long                                4 parts
--          2 stack of three rolls                              9 parts
--          3 cube with a sprout, soft edges                    6 parts
--          4 sleeping bale with a face                         8 parts
--
-- WORKED EXAMPLE pod 1: table top at y 1.8. Rolls of 4.6, 4.4, 3.5 and 2.2 across, each 1.15 high and set 0.95
-- apart: middles at y 2.35, 3.3, 4.25, 5.2. The door sits on the second roll at z -2.1.

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn, nth = S.at, S.turn, S.nth

local HumPods = {}

local HONEY = S.mix(S.PEACH, C.cream, 0.3)
local HONEY_DARK = S.mix(S.PEACH, C.coral, 0.3)

-- Round skep: stacked rolls, like dough. `base` = y of its foot. 5 parts.
local function skep(model: Model, frame: CFrame, scale: number, tones: { Color3 }): BasePart
	local first: BasePart? = nil
	for index, wide in { 4.6, 4.4, 3.5, 2.2 } do
		local roll = S.part(model, "Roll", "Egg", v3(wide, 1.6, wide) * scale, frame * at(0, (0.55 + (index - 1) * 0.95) * scale, 0), tones[index % 2 + 1])
		first = first or roll
	end
	S.part(model, "Door", "Front", v3(1.3, 1.3, 0.7) * scale, frame * at(0, 1.4 * scale, -1.95 * scale), S.INK)
	return first :: BasePart
end

export type Options = { variant: number? }

function HumPods.pod(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local model = S.model(parent, "HumPod")
	local first: BasePart
	if variant == 1 then
		first = S.part(model, "Table", "Upright", v3(5.4, 0.7, 5.4), frame * at(0, 1.5, 0), C.lilac, S.SOLID)
		S.part(model, "Foot", "Upright", v3(2.2, 2.4, 2.2), frame * at(0, 0.2, 0), C.cream, S.SOLID)
		skep(model, frame * at(0, 1.8, 0), 1, { HONEY, HONEY_DARK })
		S.part(model, "Perch", "Front", v3(0.35, 0.35, 1.6), frame * at(0, 2.4, -2.6), C.cream)
	elseif variant == 2 then
		first = S.bar(model, "Post", "Front", frame, v3(1.9, -1, 0), v3(1.6, 8, 0), 0.9, S.WOOD, S.SOLID)
		S.bar(model, "Crook", "Front", frame, v3(1.7, 7.7, 0), v3(0, 9, 0), 0.8, S.WOOD)
		S.bar(model, "Hook", "Front", frame, v3(0.2, 9, 0), v3(-1.7, 8.4, 0), 0.8, S.WOOD)
		local hanging = S.model(model, "Hanging")
		local cord = S.bar(hanging, "Cord", "Front", frame, v3(-1.6, 8.4, 0), v3(-1.6, 6.4, 0), 0.25, C.cream)
		skep(hanging, frame * at(-1.6, 3.4, 0), 0.8, { C.pink, C.white })
		S.pivot(hanging, cord, frame * at(-1.6, 8.4, 0))
		S.sways(hanging, 6)
	else
		first = S.part(model, "Mast", "Upright", v3(1.2, 10, 1.2), frame * at(0, 4, 0), S.WOOD, S.SOLID)
		local tones = { C.lilac, C.pink, S.SKY }
		for index = 1, 3 do
			local y, wide = 2 + (index - 1) * 3.1, 4.4 - index * 0.5
			local floor = frame * at(0, y, 0) * turn(0, index * 40 - 80, 0)
			S.part(model, nth("Pod", index), "Egg", v3(wide, 2.9, wide), floor, HONEY)
			S.part(model, nth("Hat", index), "Egg", v3(wide * 1.16, 1.5, wide * 1.16), floor * at(0, 1, 0), tones[index])
			S.part(model, nth("Door", index), "Front", v3(1.1, 1.1, 0.8), floor * at(0, -0.2, -wide / 2 + 0.25), S.INK)
			S.part(model, nth("Perch", index), "Front", v3(0.3, 0.3, 1.3), floor * at(0, -0.95, -wide / 2 - 0.2), C.cream)
		end
		S.part(model, "Tip", "Ball", Vector3.one * 1.2, frame * at(0, 9.9, 0), C.coral)
	end
	return S.finish(model, first, frame)
end

local FLUFF = S.mix(C.pink, C.cream, 0.5)
local FLUFF_CORE = S.mix(C.pink, C.white, 0.75)

-- A roll of combed pompom wool lying on its side, axis X. 4 parts.
local function roll(model: Model, frame: CFrame, size: number, long: number, tone: Color3, band: Color3): BasePart
	local body = S.part(model, "Roll", "Side", v3(long, size, size), frame, tone, S.SOLID)
	S.part(model, "RollCore", "Side", v3(long + 0.5, size * 0.72, size * 0.72), frame, FLUFF_CORE)
	S.part(model, "RollEye", "Side", v3(long + 0.8, size * 0.3, size * 0.3), frame, tone)
	S.part(model, "Band", "Side", v3(0.8, size + 0.25, size + 0.25), frame, band)
	return body
end

function HumPods.bale(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local variant = ((wish.variant or 1) - 1) % 4 + 1
	local model = S.model(parent, "PomBale")
	local first: BasePart
	if variant == 1 then
		first = roll(model, frame * at(0, 2.4, 0), 5, 4.5, FLUFF, C.lilac)
	elseif variant == 2 then
		first = S.part(model, "Roll", "Side", v3(5, 4.4, 4.4), frame * at(0, 2.1, -2.2), FLUFF, S.SOLID)
		S.part(model, "Core", "Side", v3(5.5, 2.8, 2.8), frame * at(0, 2.1, -2.2), FLUFF_CORE)
		S.part(model, "Roll_2", "Side", v3(4.8, 4.2, 4.2), frame * at(0.3, 2, 2.1), S.mix(C.lilac, C.cream, 0.55), S.SOLID)
		S.part(model, "Core_2", "Side", v3(5.3, 2.6, 2.6), frame * at(0.3, 2, 2.1), FLUFF_CORE)
		S.part(model, "Roll_3", "Side", v3(4.6, 4, 4), frame * at(-0.2, 5.6, 0), C.cream, S.SOLID)
		S.part(model, "Core_3", "Side", v3(5.1, 2.5, 2.5), frame * at(-0.2, 5.6, 0), C.pink)
		for index, y in { 2.1, 2, 5.6 } do
			local z = ({ -2.2, 2.1, 0 })[index]
			S.part(model, nth("Band", index), "Side", v3(0.7, 4.6 - index * 0.17, 4.6 - index * 0.17), frame * at(0, y, z), C.coral)
		end
	elseif variant == 3 then
		first = S.part(model, "Cube", "Block", v3(4.6, 3, 3.4), frame * at(0, 1.4, 0), FLUFF, S.SOLID)
		S.part(model, "Pillow", "Egg", v3(5, 1.6, 3.8), frame * at(0, 2.9, 0), FLUFF)
		for _, side in { -1, 1 } do
			S.part(model, "Strap", "Block", v3(0.6, 3.2, 3.6), frame * at(side * 1.2, 1.45, 0), C.lilac)
		end
		S.fused(model, "SproutLeaf", S.LEAF_FLAT, v3(1.38, 3, 2), frame * at(0.2, 3.6, 0) * turn(40, 60, 0), S.LEAF)
		S.fused(model, "SproutLeaf_2", S.LEAF_FLAT, v3(1.25, 3, 1.8), frame * at(0.2, 3.6, 0) * turn(46, -110, 0), S.LEAF_DARK)
	else
		first = roll(model, frame * at(0, 2.2, 0) * turn(0, 90, 0), 4.6, 4, S.mix(S.SKY, C.cream, 0.5), C.coral)
		for _, side in { -1, 1 } do -- eyes shut: two soft dashes on the round end
			S.part(model, "Lid", "Side", v3(0.9, 0.28, 0.28), frame * at(side * 0.85, 2.5, -2.4) * turn(0, 0, side * -14), S.INK)
		end
		S.part(model, "Mouth", "Egg", v3(0.7, 0.5, 0.4), frame * at(0, 1.8, -2.4), C.raspberry)
		S.part(model, "NightCap", "Egg", v3(2.4, 2.2, 2.2), frame * at(0.5, 4.6, -1) * turn(0, 0, -20), C.lilac)
	end
	return S.finish(model, first, frame)
end

return HumPods
