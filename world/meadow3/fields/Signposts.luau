--!strict
-- Signposts without words: arrows in the shape of thick pointers, each with a small sculpture of the place it means.
--
-- DIMENSIONS (studs)
--   post     0.9 thick, 8 high, leaning 3 degrees
--   arrow    4.4 long, 1.7 high, 0.7 thick; first at y 6.6, then 2.1 lower each time
--   icons    1.4 to 1.8 across, stand out 0.5 from the board
--   parts    3 for the post, 2 to 4 per arrow; at most 14 with three arrows
--
-- WORKED EXAMPLE arrow { icon = "wheel", yaw = 90 }: the frame turns by -90 degrees around the post, the pointer runs
-- along its -Z, so it points to +X. yaw counts like a compass from the front: 0 = -Z, 90 = +X.

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn, nth = S.at, S.turn, S.nth

local Signposts = {}

-- Pointer along -Z, both flat sides look to +X and -X.
local ARROW = S.recipe("FieldsArrow", 30, {
	{ shape = "Block", size = v3(0.7, 1.5, 3.4), at = at(0, 0, -1.7) },
	{ shape = "Block", size = v3(0.7, 1.35, 1.35), at = at(0, 0, -3.4) * turn(45, 0, 0) },
	{ shape = "Side", size = v3(0.7, 1.5, 1.5), at = CFrame.identity },
})
-- Four slanted blades in the YZ plane, 1 across.
local BLADES = S.recipe("FieldsIconWheel", 20, (function(): { S.Solid }
	local solids: { S.Solid } = {}
	for index = 1, 4 do
		table.insert(solids, { shape = "Block", size = v3(0.3, 0.42, 0.24), at = turn(index * 90, 0, 0) * at(0, 0.28, 0.1) })
	end
	return solids
end)())
local SHELL = S.recipe("FieldsIconShell", 40, (function(): { S.Solid }
	local solids: { S.Solid } = {}
	for index = 1, 5 do
		table.insert(solids, { shape = "Side", size = v3(0.3, 0.26, 0.26), at = turn((index - 3) * 32, 0, 0) * at(0, 0.3, 0) })
	end
	table.insert(solids, { shape = "Side", size = v3(0.3, 0.6, 0.6), at = CFrame.identity })
	return solids
end)())

export type Arrow = { icon: string, yaw: number }
export type Options = { variant: number?, arrows: { Arrow }? }

-- Every icon goes through the board, so it can be read from both sides.
local ICONS: { [string]: (model: Model, place: CFrame) -> () } = {
	wheel = function(model, place) -- Pinwheel Fields
		S.fused(model, "IconWheel", BLADES, v3(4, 1.9, 1.9), place, C.white)
	end,
	shell = function(model, place) -- Sugar Lake
		S.fused(model, "IconShell", SHELL, v3(4, 1.6, 1.6), place * at(0, -0.15, 0), C.white)
	end,
	mushroom = function(model, place) -- Mushroom Hill
		S.part(model, "IconStem", "Block", v3(1.1, 0.9, 0.5), place * at(0, -0.3, 0), C.cream)
		S.part(model, "IconCap", "Egg", v3(1.4, 0.9, 1.6), place * at(0, 0.25, 0), C.raspberry)
	end,
	tree = function(model, place) -- the great pompom tree
		S.part(model, "IconTrunk", "Block", v3(1.1, 0.9, 0.35), place * at(0, -0.35, 0), S.WOOD)
		S.part(model, "IconCrown", "Side", v3(1.3, 1.2, 1.2), place * at(0, 0.3, 0), C.pink)
	end,
	heart = function(model, place) -- the village
		S.fused(model, "IconHeart", S.HEART, v3(1.5, 1.5, 6), place * turn(0, 90, 0), C.coral)
	end,
	sunflower = function(model, place) -- Sunflower Towers
		S.fused(model, "IconFlower", S.BLOOM8, v3(1.5, 9, 1.5), place * turn(0, 0, 90), S.BUTTER)
		S.part(model, "IconEye", "Side", v3(1.4, 0.6, 0.6), place, S.WOOD)
	end,
}

local EXAMPLES: { { Arrow } } = {
	{ { icon = "wheel", yaw = 90 }, { icon = "heart", yaw = 200 } },
	{ { icon = "sunflower", yaw = -70 }, { icon = "shell", yaw = 60 }, { icon = "tree", yaw = 170 } },
	{ { icon = "mushroom", yaw = -100 } },
}
local BOARDS = { C.lilac, C.pink, S.SKY }

function Signposts.build(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local arrows = wish.arrows or EXAMPLES[variant]
	local model = S.model(parent, "Signpost")
	local lean = frame * turn(0, 0, 3)
	local high = 3.6 + #arrows * 2.1
	local post = S.part(model, "Post", "Upright", v3(0.9, high + 1.2, 0.9), lean * at(0, high / 2 - 0.4, 0), C.cream, S.SOLID)
	S.part(model, "PostFoot", "Egg", v3(2.6, 1.6, 2.6), frame * at(0, 0.2, 0), C.stone)
	S.part(model, "PostTop", "Ball", Vector3.one * 1.5, lean * at(0, high + 0.4, 0), C.raspberry)
	for index, arrow in arrows do
		local place = lean * at(0, high - 0.9 - (index - 1) * 2.1, 0) * CFrame.Angles(0, -math.rad(arrow.yaw), 0)
		S.fused(model, nth("Arrow", index), ARROW, 1, place * at(0.55, 0, 0.3), BOARDS[(index + variant - 2) % #BOARDS + 1])
		local icon = ICONS[arrow.icon]
		assert(icon, `unknown icon {arrow.icon}`)
		icon(model, place * at(0.55, 0, -1.8))
	end
	return S.finish(model, post, frame)
end

return Signposts
