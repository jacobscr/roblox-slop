--!strict
-- Water wheels, canal pieces, sluices, spills, basins and a pump: everything that carries water through the fields.
--
-- DIMENSIONS (studs)
--   wheel     Ø 9 (variant 1), Ø 7 with round scoops (2), Ø 13 (3); stands 1.2 above its axle feet     9 parts
--   channel   3 wide inside, walls 1.5 high, any line of points; 2 parts per 6 studs
--   sluice    5 wide, 6 high, three gates: board, round, twin                                            8 to 9 parts
--   spill     width x height free, foot foam and lip                                                     11 parts
--   basin     Ø free, round stones and water                                                             14 parts
--   pump      5 high, looks like a bird that spits water                                                 10 parts
--
-- WORKED EXAMPLE wheel at the origin, variant 1: radius 4.5, axle at y 5.2, so the lowest scoop reaches y 0.7
-- minus 0.3 = just into water whose top lies at y 0.6. The axle runs along X; the wheel is seen round from the side.

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn = S.at, S.turn

local WaterWorks = {}

-- Drawn with the axle on X, diameter 1.
local RIM = S.recipe("FieldsWheelRim", 30, {
	{ shape = "Side", size = v3(0.1, 1, 1), at = CFrame.identity },
	{ shape = "Side", size = v3(0.4, 0.78, 0.78), at = CFrame.identity, cut = true },
})
local SPOKES = S.recipe("FieldsWheelSpokes", 20, {
	{ shape = "Block", size = v3(0.06, 0.9, 0.09), at = CFrame.identity },
	{ shape = "Block", size = v3(0.06, 0.9, 0.09), at = turn(45, 0, 0) },
	{ shape = "Block", size = v3(0.06, 0.9, 0.09), at = turn(90, 0, 0) },
	{ shape = "Block", size = v3(0.06, 0.9, 0.09), at = turn(135, 0, 0) },
})
local function scoops(key: string, round: boolean): string
	local solids: { S.Solid } = {}
	for index = 1, 8 do
		local arm = turn(index * 45, 0, 0)
		if round then
			table.insert(solids, { shape = "Side", size = v3(0.32, 0.26, 0.26), at = arm * at(0, 0.46, 0) })
		else
			table.insert(solids, { shape = "Block", size = v3(0.3, 0.26, 0.05), at = arm * at(0, 0.43, 0) * turn(24, 0, 0) })
			table.insert(solids, { shape = "Block", size = v3(0.3, 0.05, 0.13), at = arm * at(0, 0.34, 0.05) })
		end
	end
	return S.recipe(key, 30, solids)
end
local BOARDS = scoops("FieldsWheelBoards", false)
local CUPS = scoops("FieldsWheelCups", true)

-- Profile of a channel, 1 long on Z, 4.4 wide: bed and two walls with round tops.
local TROUGH = S.recipe("FieldsTrough", 60, {
	{ shape = "Block", size = v3(4.2, 0.7, 1), at = at(0, -0.35, 0) },
	{ shape = "Block", size = v3(0.8, 1.7, 1), at = at(-1.8, 0.15, 0) },
	{ shape = "Block", size = v3(0.8, 1.7, 1), at = at(1.8, 0.15, 0) },
	{ shape = "Front", size = v3(1.1, 1.1, 1), at = at(-1.8, 1, 0) },
	{ shape = "Front", size = v3(1.1, 1.1, 1), at = at(1.8, 1, 0) },
})

export type WheelOptions = { variant: number?, diameter: number?, stand: boolean?, speed: number? }

-- Axle along X, water comes from -Z. The rotor is the model "Rotor" with Spin around X.
function WaterWorks.wheel(parent: Instance, frame: CFrame, options: WheelOptions?): Model
	local wish: WheelOptions = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local size = wish.diameter or ({ 9, 7, 13 })[variant]
	local wood = ({ S.WOOD, C.cream, S.WOOD })[variant]
	local bright = ({ C.lilac, C.pink, C.coral })[variant]
	local model = S.model(parent, "WaterWheel")
	local high = size / 2 + 0.7
	local wide = size * 0.36
	local rotor = S.model(model, "Rotor")
	local hub = frame * at(0, high, 0)
	for _, side in { -1, 1 } do
		S.fused(rotor, "Rim", RIM, size, hub * at(side * wide * 0.42, 0, 0), wood)
	end
	S.fused(rotor, "Spokes", SPOKES, v3(size * 4.6, size, size), hub, S.mix(wood, C.cream, 0.5))
	S.fused(rotor, "Scoops", if variant == 2 then CUPS else BOARDS, v3(size, size, size), hub, bright)
	local axle = S.part(rotor, "Axle", "Side", v3(wide + 2.2, size * 0.16, size * 0.16), hub, bright)
	S.pivot(rotor, axle, hub)
	S.spins(rotor, "X", wish.speed or 26)
	local primary: BasePart = axle
	if wish.stand ~= false then
		for _, side in { -1, 1 } do
			local x = side * (wide / 2 + 0.75)
			for _, lean in { -1, 1 } do
				local leg = S.bar(model, "Leg", "Block", frame, v3(x, -1.5, lean * size * 0.3), v3(x, high, 0), 0.9, wood, S.SOLID)
				primary = leg
			end
		end
	end
	return S.finish(model, primary, frame)
end

export type ChannelOptions = { width: number?, color: Color3?, step: number?, dry: boolean? }

-- Canal along world points; the points lie on the water. Bends of up to 40 degrees per point stay closed.
function WaterWorks.channel(parent: Instance, points: { Vector3 }, options: ChannelOptions?): Model
	local wish: ChannelOptions = options or {}
	local model = S.model(parent, "Channel")
	local line = S.curve(points, wish.step or 6)
	local wide = (wish.width or 3) / 3
	local first: BasePart? = nil
	for index = 1, #line - 1 do
		local frame, length = S.between(line[index], line[index + 1])
		local trough = S.fused(model, S.nth("Trough", index), TROUGH, v3(wide, 1, length + 0.9), frame * at(0, -0.75, 0), wish.color or C.stone, S.SOLID)
		trough.CastShadow = false
		if not wish.dry then
			local water = S.part(model, S.nth("Water", index), "Block", v3(3 * wide, 0.6, length + 0.3), frame * at(0, -0.3 - 0.01 * (index % 2), 0), C.water, S.WATER)
			water.CastShadow = false
		end
		first = first or trough
	end
	return S.finish(model, first :: BasePart, CFrame.new(line[1]))
end

export type SluiceOptions = { variant: number?, width: number? }

-- Gate across a channel; water runs along Z. The moving board is the model "Gate" with Bob.
function WaterWorks.sluice(parent: Instance, frame: CFrame, options: SluiceOptions?): Model
	local wish: SluiceOptions = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local wide = wish.width or 4.6
	local model = S.model(parent, "Sluice")
	local first: BasePart? = nil
	for _, side in { -1, 1 } do
		local post = S.part(model, "Post", "Upright", v3(1.1, 7, 1.1), frame * at(side * (wide / 2 + 0.3), 2, 0), S.WOOD, S.SOLID)
		S.part(model, "Knob", "Ball", Vector3.one * 1.5, frame * at(side * (wide / 2 + 0.3), 5.8, 0), C.coral)
		first = first or post
	end
	S.part(model, "Beam", "Side", v3(wide + 1.4, 0.9, 0.9), frame * at(0, 4.7, 0), C.cream)
	local gate = S.model(model, "Gate")
	local board: BasePart
	if variant == 2 then
		board = S.part(gate, "Board", "Front", v3(wide * 0.9, wide * 0.9, 0.6), frame * at(0, 1.6, 0), C.pink)
		S.fused(gate, "Heart", S.HEART, v3(1.8, 1.8, 1.4), frame * at(0, 1.6, -0.3), C.cream)
	elseif variant == 3 then
		board = S.part(gate, "Board", "Block", v3(wide * 0.46, 3, 0.5), frame * at(-wide * 0.24, 1.2, 0), C.lilac)
		S.part(gate, "Board_2", "Block", v3(wide * 0.46, 3, 0.5), frame * at(wide * 0.24, 2, 0), C.lilac)
		S.part(gate, "Rod_2", "Upright", v3(0.4, 2.4, 0.4), frame * at(wide * 0.24, 4.4, 0), C.cream)
	else
		board = S.part(gate, "Board", "Block", v3(wide * 0.92, 3, 0.5), frame * at(0, 1.3, 0), C.lilac)
		S.part(gate, "Stripe", "Block", v3(wide * 0.94, 0.7, 0.7), frame * at(0, 1.6, 0), C.cream)
	end
	S.part(gate, "Rod", "Upright", v3(0.4, 3.2, 0.4), frame * at(if variant == 3 then -wide * 0.24 else 0, 4, 0), C.cream)
	S.pivot(gate, board, frame)
	S.bobs(gate, 0.4)
	return S.finish(model, first :: BasePart, frame)
end

export type SpillOptions = { height: number?, width: number? }

-- Water that drops from a terrace. Pivot at the foot, the water comes from behind (+Z) at `height`.
function WaterWorks.spill(parent: Instance, frame: CFrame, options: SpillOptions?): Model
	local wish: SpillOptions = options or {}
	local high, wide = wish.height or 5, wish.width or 3
	local model = S.model(parent, "Spill")
	local lip = S.part(model, "Lip", "Block", v3(wide + 1.6, 0.9, 2.4), frame * at(0, high - 1.05, 0.9), C.stone, S.SOLID)
	S.part(model, "Crest", "Side", v3(wide, 1.2, 1.2), frame * at(0, high - 0.5, 0), C.water, S.WATER)
	-- five round strands of uneven width and depth instead of one flat plate; two of them are white water
	local strands = { { -0.4, 0.3, 0 }, { -0.17, 0.24, -0.45 }, { 0.04, 0.34, -0.1 }, { 0.26, 0.2, -0.5 }, { 0.42, 0.26, 0 } }
	for index, strand in strands do
		local thick = strand[2] * wide
		local tone = if index % 2 == 0 then S.mix(C.water, C.white, 0.75) else S.mix(C.water, C.white, 0.15 * (index % 3))
		local short = if index % 2 == 0 then 0.5 else 0
		S.part(model, S.nth("Fall", index), "Upright", v3(thick, high - short, thick), frame * at(strand[1] * wide, high / 2 - 0.3 - short / 2, strand[3] - 0.25), tone, S.WATER)
	end
	for index = 1, 4 do
		local x = (index - 2.5) * wide * 0.36
		local size = 1.1 + 0.5 * (index % 2)
		S.part(model, S.nth("Foam", index), "Ball", Vector3.one * size, frame * at(x, 0.15, -0.9 - 0.4 * (index % 2)), C.white)
	end
	return S.finish(model, lip, frame)
end

function WaterWorks.basin(parent: Instance, frame: CFrame, options: { diameter: number?, seed: number? }?): Model
	local wish: { diameter: number?, seed: number? } = options or {}
	local size = wish.diameter or 12
	local rng = Random.new(wish.seed or 1)
	local model = S.model(parent, "Basin")
	S.part(model, "Bed", "Upright", v3(size, 1.4, size), frame * at(0, -0.6, 0), C.deep, S.SOLID)
	local water = S.part(model, "Water", "Upright", v3(size - 0.2, 0.4, size - 0.2), frame * at(0, 0.4, 0), C.water, S.WATER)
	local count = 12
	for index = 1, count do
		local wide = math.pi * size / count
		local high = rng:NextNumber(1.6, 2.4)
		local color = if index % 3 == 0 then C.cream else C.stone
		S.part(model, S.nth("Stone", index), "Egg", v3(wide * 1.12, high, 2.2), frame * S.around(size / 2, index * 360 / count, 0.3), color)
	end
	return S.finish(model, water, frame)
end

-- A hand pump like a small bird: the wing is the lever, water runs out of the beak.
function WaterWorks.pump(parent: Instance, frame: CFrame, options: { variant: number? }?): Model
	local wish: { variant: number? } = options or {}
	local color = ({ C.coral, S.SKY, C.lilac })[((wish.variant or 1) - 1) % 3 + 1]
	local model = S.model(parent, "Pump")
	S.part(model, "Foot", "Upright", v3(3.4, 1.2, 3.4), frame * at(0, 0.2, 0), C.stone, S.SOLID)
	local body = S.part(model, "Body", "Upright", v3(1.9, 3.6, 1.9), frame * at(0, 2.4, 0), color, S.SOLID)
	S.part(model, "Head", "Ball", Vector3.one * 2.5, frame * at(0, 4.6, 0), color)
	S.bar(model, "Beak", "Front", frame, v3(0, 4.4, -0.9), v3(0, 3.7, -2.6), 0.9, C.cream)
	S.part(model, "Drop", "Ball", Vector3.one * 0.7, frame * at(0, 2.9, -2.8), C.water, S.WATER)
	S.eyes(model, frame * at(0, 4.9, -1.02), 1.15, 0.62)
	S.bar(model, "Lever", "Front", frame, v3(0, 4.6, 1), v3(0, 6, 3.4), 0.6, C.cream)
	return S.finish(model, body, frame)
end

return WaterWorks
