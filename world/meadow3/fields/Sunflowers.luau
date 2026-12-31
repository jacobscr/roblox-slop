--!strict
-- Giant Sunflower Towers: climb the leaves, walk on the flower head, ride away on the zipline.
--
-- DIMENSIONS (studs)
--   size    height of the deck   deck Ø   with petals Ø   stem Ø        leaf steps   parts
--   1       30                   14       25              4.0 to 3.0    7            90
--   2       45                   17       28              4.8 to 3.4    11           106, with zip 111
--   3       60                   20       31              5.6 to 3.8    14           118
--   leaf step   5.6 wide, 7.6 long, 0.8 thick; at most 4.4 higher than the last one (jump height is 7.2)
--   gap between two leaves   at most 3 studs
--   rim         round roll 1.6 high around the deck, open where the last leaf arrives (behind, +Z side varies)
--
-- WORKED EXAMPLE size 1: first leaf at y 3.2, last at 30 - 1.6 = 28.4. Six rises of 4.2. The first four leaves stand
-- 6.2 from the stem, 68 degrees apart: 2 * 6.2 * sin(34) = 6.9 studs from middle to middle, minus 5.6 = 1.3 gap.
-- The last three swing out to 12.2, because they have to come up beside the deck (radius 7) and not below it.

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn, nth = S.at, S.turn, S.nth

local Sunflowers = {}

local SIZES = {
	{ height = 30, deck = 14, low = 4, high = 3 },
	{ height = 45, deck = 17, low = 4.8, high = 3.4 },
	{ height = 60, deck = 20, low = 5.6, high = 3.8 },
}
local GOLD = require(fields.Parent.Parent.Kit).GOLD -- things a player can use
local SEED_DARK = S.mix(C.bark, C.raspberry, 0.25)
local SEED_LIGHT = S.mix(C.bark, S.PEACH, 0.5)

export type Options = { size: number?, zip: boolean?, turn: number?, seed: number? }

-- Pivot on the ground in the middle of the stem. `zip` adds a gallows with the part "ZipAnchor" at the front (-Z).
function Sunflowers.build(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local spec = SIZES[((wish.size or 1) - 1) % #SIZES + 1]
	local rng = Random.new(wish.seed or 1)
	local high, deck = spec.height, spec.deck
	local model = S.model(parent, "SunflowerTower")

	-- The stem swings out a little and comes back, so it does not look like a pole.
	local function axis(y: number): Vector3
		return v3(math.sin(y / high * math.pi) * high * 0.035, y, math.sin(y / high * 2 * math.pi) * high * 0.018)
	end
	local pieces = math.round(high / 7.5)
	local primary: BasePart? = nil
	for index = 1, pieces do
		local a = if index == 1 then v3(0, -3, 0) else axis((index - 1) * high / pieces)
		local b = if index == pieces then axis(high - 1.5) else axis(index * high / pieces)
		local thick = spec.low + (spec.high - spec.low) * (index - 0.5) / pieces
		local tone = S.mix(S.LEAF, S.LEAF_DARK, index % 2 * 0.35)
		local stem = S.bar(model, nth("Stem", index), "Front", frame, a, b, thick, tone, S.SOLID, 0.5)
		primary = primary or stem
		if index < pieces then
			S.part(model, nth("Knot", index), "Egg", v3(thick * 1.25, thick * 0.7, thick * 1.25), frame * CFrame.new(b), S.LEAF_DARK)
		end
	end
	for index = 1, 5 do -- roots
		local root = frame * S.around(spec.low * 0.62, index * 72 + 20, 0.1) * turn(-16, 0, 0)
		S.part(model, nth("Root", index), "Egg", v3(spec.low * 0.55, 1.8, spec.low * 1.3), root, S.LEAF_DARK)
	end

	-- Leaf steps ------------------------------------------------------------------------
	local first, last = 3.2, high - 1.6
	local steps = math.ceil((last - first) / 4.4) + 1
	local outer = deck / 2 + 5.2
	local degrees = wish.turn or 30
	local arrival = 0
	for index = 1, steps do
		local y = first + (last - first) * (index - 1) / (steps - 1)
		local left = steps - index
		local radius = ({ outer, outer - 0.2, (outer + 6.2) / 2 + 1.6, (outer + 6.2) / 2 - 1.4 })[left + 1] or 6.2
		if index > 1 then
			degrees += math.deg(7.4 / math.max(radius, 6.2))
		end
		arrival = degrees
		local middle = axis(y)
		local center = frame * at(middle.X, 0, middle.Z)
		local leaf = center * S.around(radius - 3.6, degrees, y - 0.4)
		local tone = if index % 2 == 0 then S.LEAF else S.mix(S.LEAF, C.field, 0.4)
		S.fused(model, nth("LeafStep", index), S.LEAF_FLAT, v3(7, 0.8 / 0.12, 7.6), leaf, tone, S.SOLID)
		S.part(model, nth("LeafRib", index), "Block", v3(0.5, 0.5, 6), leaf * at(0, 0.24, -3.4), S.LEAF_DARK)
		local from = v3(0, y - 3.4, 0)
		local to = S.around(radius - 1.6, degrees, y - 0.9).Position
		S.bar(model, nth("LeafStalk", index), "Front", center, from, to, 1.1, S.LEAF_DARK)
	end

	-- Head --------------------------------------------------------------------------------
	local crown = frame * at(0, high, 0)
	S.part(model, "Cup", "Egg", v3(deck * 0.8, 7, deck * 0.8), crown * at(0, -3.9, 0), S.LEAF_DARK)
	local floor = S.part(model, "Deck", "Upright", v3(deck, 2, deck), crown * at(0, -1, 0), SEED_DARK, S.SOLID)
	S.part(model, "DeckRing", "Upright", v3(deck * 0.74, 0.3, deck * 0.74), crown * at(0, 0, 0), SEED_LIGHT)
	S.part(model, "DeckHeart", "Upright", v3(deck * 0.4, 0.3, deck * 0.4), crown * at(0, 0.1, 0), SEED_DARK)
	floor:SetAttribute("DeckDiameter", deck)
	for index = 1, 9 do -- fat seeds in a golden-angle spiral
		local reach = deck * 0.42 * math.sqrt((index + 1) / 10)
		S.part(model, nth("Seed", index), "Egg", v3(1.2, 0.8, 1.7), crown * S.around(reach, index * 137.5, 0.1), if index % 2 == 0 then C.cream else S.PEACH)
	end
	local function clear(angle: number, margin: number): boolean
		return math.abs((angle - arrival + 180) % 360 - 180) > margin
	end
	local count = 14
	for index = 1, count do
		local angle = index * 360 / count
		if clear(angle, 17) then
			local rim = crown * S.around(deck / 2 - 0.3, angle, 0.5)
			local long = math.pi * deck / count + 0.6
			S.part(model, nth("Rim", index), "Side", v3(long, 1.7, 1.7), rim, S.PEACH, S.SOLID)
			local lift = 40 + rng:NextNumber(-6, 6)
			S.fused(model, nth("Petal", index), S.PETAL, v3(4.4, 5, 6.8), crown * S.around(deck / 2 - 0.6, angle, 0) * turn(lift, 0, 0), S.BUTTER)
		end
		local between = angle + 180 / count
		if clear(between, 21) then
			local droop = rng:NextNumber(4, 16)
			S.fused(model, nth("PetalLow", index), S.PETAL, v3(4.6, 5, 6.6), crown * S.around(deck / 2 - 0.8, between, -0.8) * turn(droop, 0, 0), S.mix(S.BUTTER, S.PEACH, 0.75))
		end
	end
	for index = 1, 6 do
		S.fused(model, nth("Sepal", index), S.LEAF_FLAT, v3(4.25, 5, 5.2), crown * S.around(deck * 0.26, index * 60 + 10, -2.7) * turn(8, 0, 0), S.LEAF)
	end

	if wish.zip then
		-- a bent stalk with a golden ring, opposite to where the leaves arrive
		local gallows = crown * CFrame.Angles(0, math.rad(-(arrival + 180)), 0)
		local r = deck / 2 - 1.8
		S.bar(model, "ZipPost", "Front", gallows, v3(-2.4, 0, -r), v3(-2.4, 8, -r), 1, C.cream, S.SOLID)
		S.bar(model, "ZipPost_2", "Front", gallows, v3(2.4, 0, -r), v3(2.4, 8, -r), 1, C.cream, S.SOLID)
		S.bar(model, "ZipBeam", "Front", gallows, v3(-3.4, 8, -r), v3(3.4, 8, -r), 1.2, C.coral, S.SOLID)
		local anchor = S.part(model, "ZipAnchor", "Ball", Vector3.one * 1.6, gallows * at(0, 7.2, -r), GOLD)
		anchor:SetAttribute("Use", "rope start: hang the first rope point here")
		S.part(model, "ZipMat", "Upright", v3(4, 0.3, 4), gallows * at(0, 0.2, -r + 0.2), GOLD)
	end
	model:SetAttribute("DeckHeight", high)
	model:SetAttribute("ArrivalDegrees", arrival % 360)
	return S.finish(model, primary :: BasePart, frame)
end

return Sunflowers
