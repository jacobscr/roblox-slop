--!strict
-- Scarecrow friends. They scare nobody: a round body on a stick, big low eyes like the aliens, one arm that waves.
--
-- DIMENSIONS (studs)
--   variant        height   outline                                    parts
--   1 Hatty        8.5      wide straw hat, arms stretched out          12
--   2 Buttons      7.5      two feelers, a scarf, round belly           13
--   3 Petalina     8.5      head inside a wreath of petals              13
--   head Ø 3.2 sits on a body 3.4 x 3.6: baby proportions, the head is almost as big as the body
--
-- WORKED EXAMPLE variant 1: stick y -1 to 3, body middle y 3.4 (1.6 to 5.2), head middle y 6 (4.4 to 7.6),
-- hat brim at y 7.1, crown up to 8.5. Waving arm: shoulder (1.4, 4.4, 0), glove at (3.7, 6.9, -0.2).

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn = S.at, S.turn

local Scarecrows = {}

local STRAW = S.mix(S.PEACH, C.cream, 0.5)

local WREATH = S.recipe("FieldsWreath", 60, S.ringOf(9, 0.46, function(ring): S.Solid
	return { shape = "Upright", size = v3(0.34, 0.12, 0.34), at = ring }
end))

function Scarecrows.build(parent: Instance, frame: CFrame, options: { variant: number? }?): Model
	local wish: { variant: number? } = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local shirt = ({ C.coral, S.SKY, C.lilac })[variant]
	local model = S.model(parent, "ScarecrowFriend")
	local stick = S.part(model, "Stick", "Upright", v3(0.8, 4, 0.8), frame * at(0, 1, 0), S.WOOD, S.SOLID)
	S.part(model, "Body", "Egg", v3(3.6, 3.8, 3.2), frame * at(0, 3.4, 0), shirt)
	S.part(model, "Head", "Ball", Vector3.one * 3.3, frame * at(0, 6, 0), STRAW)
	S.eyes(model, frame * at(0, 5.8, -1.56), 1.35, 0.8)
	S.part(model, "RestArm", "Side", v3(3, 0.9, 0.9), frame * at(-2.5, 4, 0) * turn(0, 0, 14), shirt)
	-- the waving arm turns around the shoulder
	local arm = S.model(model, "WaveArm")
	local shoulder = frame * at(1.3, 4.3, 0)
	local sleeve = S.bar(arm, "Sleeve", "Front", shoulder, v3(0, 0, 0), v3(2.2, 2.2, 0), 0.9, shirt)
	S.part(arm, "Glove", "Ball", Vector3.one * 1.5, shoulder * at(2.5, 2.6, 0), C.cream)
	S.pivot(arm, sleeve, shoulder)
	S.sways(arm, 18)
	if variant == 1 then
		S.part(model, "HatBrim", "Upright", v3(5.2, 0.5, 5.2), frame * at(0, 7.1, 0.2) * turn(-8, 0, 5), S.BUTTER)
		S.part(model, "HatCrown", "Egg", v3(3, 2.6, 3), frame * at(0, 7.5, 0.2) * turn(-8, 0, 5), S.BUTTER)
	elseif variant == 2 then
		S.part(model, "Scarf", "Upright", v3(2.9, 0.8, 2.9), frame * at(0, 4.75, 0), C.raspberry)
		for _, side in { -1, 1 } do
			S.bar(model, "Feeler", "Front", frame, v3(side * 0.6, 7.3, 0), v3(side * 1.4, 8.6, 0), 0.35, S.WOOD)
		end
	else
		S.fused(model, "Wreath", WREATH, v3(5.4, 7, 5.4), frame * at(0, 6, 0.5) * turn(90, 0, 0), C.pink)
		S.part(model, "Skirt", "Upright", v3(4.4, 0.6, 4.4), frame * at(0, 2.2, 0), C.white)
		S.part(model, "Button", "Ball", Vector3.one * 0.6, frame * at(0, 3.9, -1.55), C.cream)
	end
	return S.finish(model, stick, frame)
end

return Scarecrows
