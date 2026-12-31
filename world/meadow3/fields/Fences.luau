--!strict
-- Fences, gates and garden arches with climbing flowers.
--
-- DIMENSIONS (studs)
--   fence   one bay 8 long, 3.6 high: 1 round pickets, 2 bent rails with balls, 3 woven hoops      5 to 7 parts
--   gate    6 wide between posts, 4 high, open at 60 degrees; leaf is the model "Leaf"             7 parts
--   arch    8 wide inside, 11 high: 1 round, 2 pointed roof, 3 tunnel of two hoops                11 to 13 parts
--   fenceLine sets bays along points on any ground
--
-- WORKED EXAMPLE fence 1: bay from x -4 to 4, pivot in its middle. Pickets at x -2.8, -1.4, 0, 1.4, 2.8 with heights
-- 3.2, 3.5, 3.6, 3.5, 3.2: the tops form a shallow bow. The post stands at x -4 only; the next bay closes it.

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn, nth = S.at, S.turn, S.nth

local Fences = {}

-- Picket with a round head, 1.1 wide, 1 high (stretched), looks to the front.
local PICKETS = S.recipe("FieldsPickets", 60, (function(): { S.Solid }
	local solids: { S.Solid } = {}
	for index = 1, 5 do
		local x = (index - 3) * 1.4
		local high = 3.6 - 0.1 * (index - 3) ^ 2
		table.insert(solids, { shape = "Block", size = v3(1, high - 0.1, 0.4), at = at(x, (high - 1.1) / 2, 0) })
		table.insert(solids, { shape = "Front", size = v3(1, 1, 0.4), at = at(x, high - 0.6, 0) })
	end
	return solids
end)())
-- Three hoops that overlap, 8 long.
local HOOPS = S.recipe("FieldsHoops", 40, (function(): { S.Solid }
	local solids: { S.Solid } = {}
	for hoop = -1, 1 do
		for piece = 1, 6 do
			local a, b = math.rad((piece - 1) * 30), math.rad(piece * 30)
			local z = if hoop == 0 then 0.18 else -0.18
			local from = v3(hoop * 2.4 + math.cos(a) * 1.65, math.sin(a) * 2.9, z)
			local to = v3(hoop * 2.4 + math.cos(b) * 1.65, math.sin(b) * 2.9, z)
			local place, length = S.between(from, to)
			table.insert(solids, { shape = "Front", size = v3(0.42, 0.42, length + 0.2), at = place })
		end
	end
	return solids
end)())

export type FenceOptions = { variant: number?, length: number?, color: number?, close: boolean? }
local CAPS = { C.coral, C.lilac, C.pink, S.SKY }

-- One bay along X. `close` = true adds the post at the far end (+X).
function Fences.fence(parent: Instance, frame: CFrame, options: FenceOptions?): Model
	local wish: FenceOptions = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local long = wish.length or 8
	local cap = CAPS[((wish.color or variant) - 1) % #CAPS + 1]
	local model = S.model(parent, "Fence")
	local first: BasePart? = nil
	for _, side in if wish.close then { -1, 1 } else { -1 } do
		local post = S.part(model, "Post", "Upright", v3(1.1, 5, 1.1), frame * at(side * long / 2, 1.3, 0), C.cream, S.SOLID)
		S.part(model, "PostBall", "Ball", Vector3.one * 1.5, frame * at(side * long / 2, 4.1, 0), cap)
		first = first or post
	end
	if variant == 2 then
		for index, y in { 1.3, 2.7 } do
			local bend = if index == 1 then -0.35 else 0.35
			S.bar(model, nth("RailLeft", index), "Front", frame, v3(-long / 2, y, 0), v3(0, y + bend, 0), 0.75, C.cream, S.SOLID, 0.2)
			S.bar(model, nth("RailRight", index), "Front", frame, v3(0, y + bend, 0), v3(long / 2, y, 0), 0.75, C.cream, S.SOLID, 0.2)
		end
		S.fused(model, "Heart", S.HEART, v3(2, 2, 4.6), frame * at(0, 2, 0), cap)
	elseif variant == 3 then
		S.fused(model, "Hoops", HOOPS, v3(long / 8, 1, 1), frame, C.white, S.SOLID)
		S.part(model, "Rail", "Side", v3(long, 0.5, 0.5), frame * at(0, 1.1, 0), cap)
		S.fused(model, "Creeper", S.BLOOM5, v3(1.6, 1.6, 1.6), frame * at(long * 0.15, 2.6, -0.4) * turn(-80, 0, 0), C.pink)
	else
		S.fused(model, "Pickets", PICKETS, v3(long / 8, 1, 1), frame * at(0, 0, -0.35), C.white, S.SOLID)
		S.part(model, "Rail", "Block", v3(long, 0.6, 0.4), frame * at(0, 1.2, 0.1), cap)
		S.part(model, "Rail_2", "Block", v3(long, 0.6, 0.4), frame * at(0, 2.5, 0.1), cap)
	end
	return S.finish(model, first :: BasePart, frame)
end

-- Bays along world points. `heightAt` puts every post on the ground; the bays follow the slope.
function Fences.fenceLine(parent: Instance, points: { Vector3 }, options: FenceOptions?, heightAt: S.HeightAt?): Model
	local wish: FenceOptions = options or {}
	local model = S.model(parent, "FenceLine")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Default
	local length, along = S.track(S.curve(points, 4))
	local bays = math.max(1, math.round(length / (wish.length or 8)))
	local function post(index: number): Vector3
		local point = along(length * index / bays)
		return if heightAt then v3(point.X, (heightAt(point.X, point.Z)), point.Z) else point
	end
	local first: BasePart? = nil
	for index = 1, bays do
		local a, b = post(index - 1), post(index)
		local flat = v3(b.X - a.X, 0, b.Z - a.Z)
		-- posts stay upright on a slope: only the yaw follows, the height is the mean of both ends
		local yaw = math.atan2(-flat.Z, flat.X)
		local frame = CFrame.new((a + b) / 2) * CFrame.Angles(0, yaw, 0)
		local bay = Fences.fence(model, frame, { variant = wish.variant, color = (wish.color or 0) + index, length = flat.Magnitude, close = index == bays })
		first = first or bay.PrimaryPart
	end
	return S.finish(model, first :: BasePart, CFrame.new(post(0)))
end

function Fences.gate(parent: Instance, frame: CFrame, options: FenceOptions?): Model
	local wish: FenceOptions = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local cap = CAPS[((wish.color or variant) - 1) % #CAPS + 1]
	local model = S.model(parent, "Gate")
	local first: BasePart? = nil
	for _, side in { -1, 1 } do
		local post = S.part(model, "Post", "Upright", v3(1.5, 6.5, 1.5), frame * at(side * 3.6, 2, 0), C.cream, S.SOLID)
		if variant == 2 then
			S.fused(model, "PostHeart", S.HEART, v3(2.2, 2.2, 5), frame * at(side * 3.6, 6, 0), cap)
		elseif variant == 3 then
			S.part(model, "PostPom", "Egg", v3(2.6, 1.8, 2.6), frame * at(side * 3.6, 5.5, 0), cap)
		else
			S.part(model, "PostBall", "Ball", Vector3.one * 2.1, frame * at(side * 3.6, 5.8, 0), cap)
		end
		first = first or post
	end
	local leaf = S.model(model, "Leaf")
	local hinge = frame * at(-2.9, 0, 0) * turn(0, 60, 0)
	local pickets = S.fused(leaf, "Pickets", PICKETS, v3(0.72, 1, 1), hinge * at(2.9, 0.4, 0), C.white)
	S.part(leaf, "Rail", "Block", v3(5.6, 0.6, 0.5), hinge * at(2.9, 1.5, 0.2), cap)
	S.bar(leaf, "Brace", "Front", hinge, v3(0.3, 1.5, 0.3), v3(5.4, 3, 0.3), 0.5, cap)
	S.pivot(leaf, pickets, hinge)
	S.finish(model, first :: BasePart, frame)
	return model
end

-- Bow of six rolls, radius 1, in the XY plane, from +X over the top to -X.
local function bow(thick: number): { S.Solid }
	local solids: { S.Solid } = {}
	for piece = 1, 6 do
		local a, b = math.rad((piece - 1) * 30), math.rad(piece * 30)
		local place, length = S.between(v3(math.cos(a), math.sin(a), 0), v3(math.cos(b), math.sin(b), 0))
		table.insert(solids, { shape = "Front", size = v3(thick, thick, length + thick * 0.4), at = place })
	end
	return solids
end
local BOW = S.recipe("FieldsArchBow", 50, bow(0.24))
local VINE = S.recipe("FieldsArchVine", 50, bow(0.16))

-- Garden arch to walk through along Z.
function Fences.arch(parent: Instance, frame: CFrame, options: FenceOptions?): Model
	local wish: FenceOptions = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local tones = ({ { C.pink, C.white }, { C.lilac, C.white }, { C.coral, C.cream } })[((wish.color or variant) - 1) % 3 + 1]
	local model = S.model(parent, "GardenArch")
	local first: BasePart? = nil
	local rows = if variant == 3 then { -2, 2 } else { 0 }
	for _, z in rows do
		for _, side in { -1, 1 } do
			local post = S.part(model, "Post", "Upright", v3(1.2, 8, 1.2), frame * at(side * 4.6, 2.6, z), C.cream, S.SOLID)
			first = first or post
		end
		if variant == 2 then
			for _, side in { -1, 1 } do
				S.bar(model, "Roof", "Front", frame, v3(side * 5.4, 6, z), v3(0, 10.4, z), 1.2, C.cream, nil, 0.6)
			end
		else
			S.fused(model, "Bow", BOW, v3(4.6, 4.6, 4.6), frame * at(0, 6.4, z), C.cream)
		end
	end
	if variant == 3 then
		S.part(model, "Ridge", "Front", v3(0.9, 0.9, 5.4), frame * at(0, 11.1, 0), tones[1])
		for _, side in { -1, 1 } do
			S.part(model, "RidgeSide", "Front", v3(0.9, 0.9, 5), frame * at(side * 3.4, 9.7, 0), tones[1])
		end
	elseif variant == 2 then
		for _, side in { -1, 1 } do
			S.part(model, "Foliage", "Egg", v3(4.6, 1.8, 2.4), frame * at(side * 3.1, 8.3, 0) * turn(0, 0, side * -39), S.LEAF)
		end
		S.part(model, "Tip", "Ball", Vector3.one * 1.8, frame * at(0, 11, 0), tones[1])
	else
		-- the vine lies a little outside and in front, only on the left half and over the top
		S.fused(model, "Vine", VINE, v3(4.95, 4.95, 6), frame * at(0, 6.5, -0.3) * turn(0, 6, 0), S.LEAF)
		S.part(model, "Foliage", "Egg", v3(2, 5.4, 2), frame * at(-4.7, 3.4, 0), S.LEAF)
	end
	local places = if variant == 2
		then { v3(-4.4, 7.6, -1.3), v3(-1.9, 9.4, -1.3), v3(2.6, 8.9, -1.3) }
		elseif variant == 3 then { v3(-3.4, 9.9, -2.9) }
		else { v3(-4.7, 5, -1), v3(-3.3, 10, -0.9), v3(1.6, 11, -0.9), v3(4.4, 8, -0.8) }
	for index, place in places do
		S.blossom(model, nth("Bloom", index), frame * CFrame.new(place) * turn(-80, 0, 0), 2.2 - 0.2 * (index % 2), tones[index % 2 + 1], C.raspberry)
	end
	return S.finish(model, first :: BasePart, frame)
end

return Fences
