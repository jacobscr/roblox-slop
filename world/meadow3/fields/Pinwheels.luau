--!strict
-- Small pinwheels, windsocks and kites: everything in the fields that catches the wind.
--
-- DIMENSIONS (studs)
--   pinwheel variant   wheel Ø   height of the hub   outline                                parts
--   1 folded paper     4.4       6                   four vanes with a fold                 7
--   2 blossom          4         5                   six round petals, two leaves           10
--   3 twins            3 and 3   7 and 5             two wheels on a forked stick           13
--   4 tall double      7         13                  big wheel with a small one in front    14
--   5 star             5         8                   five points with lamps on the tips     12
--   windsock           7 long    9                   striped sock that hangs in the wind    6
--   kite               5 x 6     16 to 22            diamond, fish or butterfly             9 to 14
--
-- WORKED EXAMPLE variant 1: stick from y -1 to 6, hub at (0, 6, -0.6). Vane 1 points up, its middle is at y 7.1,
-- its tip at 8.2. Lowest tip at 6 - 2.2 = 3.8: a player of 5 bumps into nothing solid, only the stick collides.

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn, nth = S.at, S.turn, S.nth

local Pinwheels = {}

-- A right-angled triangle in the XY plane made of a wedge. It is `long` high from y = `foot`, and `wide` across at the
-- top (grow = true) or at the foot. `side` 1 = to +X, -1 = to -X.
local function triangle(foot: number, long: number, wide: number, thick: number, side: number, grow: boolean, z: number): S.Solid
	-- wedge axes: its height becomes the width of the triangle, its thick end (+Z) points up or down
	local across = v3(side, 0, 0)
	local along = v3(0, if grow then 1 else -1, 0)
	local place = CFrame.fromMatrix(v3(side * wide / 2, foot + long / 2, z), across:Cross(along), across, along)
	return { shape = "Wedge", size = v3(thick, wide, long), at = place }
end
-- One paper vane pointing up from the hub, 1 high: narrow at the hub, wide at the end, one corner folded in front.
local TWIST = turn(0, 20, 0)
local function twisted(solid: S.Solid): S.Solid
	return { shape = solid.shape, size = solid.size, at = TWIST * solid.at }
end
local VANE = S.recipe("FieldsVane", 20, {
	twisted(triangle(0, 1, 0.72, 0.1, 1, true, 0)),
	twisted(triangle(0.06, 0.6, 0.42, 0.22, 1, false, -0.03)),
})
local STAR_POINT = S.recipe("FieldsStarPoint", 20, {
	triangle(0.28, 0.7, 0.36, 0.16, 1, false, 0),
	triangle(0.28, 0.7, 0.36, 0.16, -1, false, 0),
	{ shape = "Block", size = v3(0.5, 0.36, 0.16), at = at(0, 0.18, 0) },
})
-- petals drawn flat, so they are stood up for a wheel that looks to the front
local STAND = turn(90, 0, 0)

local PAIRS = {
	{ C.pink, C.white },
	{ C.lilac, C.cream },
	{ C.coral, C.white },
	{ S.SKY, C.pink },
}

export type WheelOptions = { variant: number?, color: number?, speed: number?, scale: number? }

local function rotor(model: Model, name: string, hub: CFrame, size: number, vanes: number, kind: string, pair: { Color3 }, speed: number): Model
	local wheel = S.model(model, name)
	for index = 1, vanes do
		local arm = hub * turn(0, 0, index * 360 / vanes)
		local tone = pair[index % 2 + 1]
		if kind == "vane" then
			S.fused(wheel, nth("Vane", index), VANE, v3(size / 2, size / 2, size / 2), arm, tone)
		elseif kind == "star" then
			S.fused(wheel, nth("Point", index), STAR_POINT, v3(size / 2, size / 2, size / 2), arm, pair[1])
			local lamp = S.part(wheel, nth("Lamp", index), "Ball", Vector3.one * size * 0.12, arm * at(0, size / 2, 0), S.GLOW)
			lamp:SetAttribute("NightColor", S.GLOW)
			lamp:AddTag("SP_Glow")
		else
			S.fused(wheel, nth("Petal", index), S.PETAL, v3(size * 0.32, math.max(size * 0.5, 1.6), size * 0.5), arm * turn(0, 20, 0) * STAND, tone)
		end
	end
	local button = S.part(wheel, "Hub", "Front", v3(size * 0.24, size * 0.24, size * 0.2), hub * at(0, 0, -size * 0.09), if kind == "star" then pair[2] else C.raspberry)
	S.pivot(wheel, button, hub)
	S.spins(wheel, "Z", speed)
	return wheel
end

function Pinwheels.pinwheel(parent: Instance, frame: CFrame, options: WheelOptions?): Model
	local wish: WheelOptions = options or {}
	local variant = ((wish.variant or 1) - 1) % 5 + 1
	local pair = PAIRS[((wish.color or variant) - 1) % #PAIRS + 1]
	local speed = wish.speed or 90
	local k = wish.scale or 1
	local model = S.model(parent, "Pinwheel")
	local function stick(a: Vector3, b: Vector3, thick: number, solid: boolean): BasePart
		return S.bar(model, "Stick", "Front", frame, a * k, b * k, thick * k, C.cream, if solid then S.SOLID else nil)
	end
	local first: BasePart
	if variant == 1 then
		first = stick(v3(0, -1, 0), v3(0, 6.2, 0), 0.6, false)
		rotor(model, "Rotor", frame * at(0, 6 * k, -0.7 * k), 4.4 * k, 4, "vane", pair, speed)
		S.part(model, "Knob", "Ball", Vector3.one * 0.9 * k, frame * at(0, 6.3 * k, 0), pair[1])
	elseif variant == 2 then
		first = stick(v3(0, -1, 0), v3(0, 5, 0), 0.6, false)
		S.fused(model, "Leaf", S.LEAF_FLAT, v3(1.38, 3, 2.4) * k, frame * at(0, 1.4 * k, 0) * turn(30, 70, 0), S.LEAF)
		S.fused(model, "Leaf_2", S.LEAF_FLAT, v3(1.38, 3, 2.2) * k, frame * at(0, 2 * k, 0) * turn(30, -100, 0), S.LEAF_DARK)
		rotor(model, "Rotor", frame * at(0, 5 * k, -0.7 * k), 4 * k, 6, "petal", pair, speed)
	elseif variant == 3 then
		first = stick(v3(0, -1, 0), v3(0, 3, 0), 0.7, false)
		stick(v3(0, 2.8, 0), v3(-1.7, 7, 0), 0.55, false)
		stick(v3(0, 2.8, 0), v3(1.7, 5, 0), 0.55, false)
		rotor(model, "Rotor", frame * at(-1.7 * k, 7 * k, -0.65 * k), 3.2 * k, 4, "vane", pair, speed)
		rotor(model, "Rotor_2", frame * at(1.7 * k, 5 * k, -0.65 * k), 3 * k, 4, "vane", { pair[2], pair[1] }, -speed)
	elseif variant == 4 then
		first = stick(v3(0, -1.5, 0), v3(0, 13, 0), 1.1, true)
		S.part(model, "Foot", "Egg", v3(4, 2.4, 4) * k, frame, C.stone)
		rotor(model, "Rotor", frame * at(0, 13 * k, -1.2 * k), 8 * k, 6, "petal", pair, speed * 0.5)
		rotor(model, "Rotor_2", frame * at(0, 13 * k, -2.3 * k), 3.4 * k, 4, "vane", { C.raspberry, C.white }, -speed)
	else
		first = stick(v3(0, -1, 0), v3(0, 8, 0), 0.8, true)
		rotor(model, "Rotor", frame * at(0, 8 * k, -0.9 * k), 5.4 * k, 5, "star", pair, speed * 0.7)
	end
	return S.finish(model, first, frame)
end

-- Striped sock on a pole; it sways around the pole.
function Pinwheels.windsock(parent: Instance, frame: CFrame, options: { color: number? }?): Model
	local wish: { color: number? } = options or {}
	local pair = PAIRS[((wish.color or 3) - 1) % #PAIRS + 1]
	local model = S.model(parent, "Windsock")
	local pole = S.part(model, "Pole", "Upright", v3(0.8, 11, 0.8), frame * at(0, 4, 0), C.cream, S.SOLID)
	S.part(model, "PoleBall", "Ball", Vector3.one * 1.6, frame * at(0, 9.8, 0), C.raspberry)
	local sock = S.model(model, "Sock")
	local place = frame * at(0, 8.6, 0)
	local first: BasePart? = nil
	for index = 1, 4 do -- hangs a little more with every ring
		local size = 2.9 - index * 0.42
		local ring = place * at(0.6 + index * 1.55, -0.12 * index * index, 0) * turn(0, 0, -5 * index)
		local part = S.part(sock, nth("Ring", index), "Side", v3(1.9, size, size), ring, pair[index % 2 + 1])
		first = first or part
	end
	S.pivot(sock, first :: BasePart, place)
	sock:SetAttribute("SwayAxis", "Y")
	S.sways(sock, 16)
	return S.finish(model, pole, frame)
end

export type KiteOptions = { variant: number?, height: number?, color: number? }

-- Kite on a string: 1 diamond, 2 fish, 3 butterfly. The whole kite with its string sways around the peg.
function Pinwheels.kite(parent: Instance, frame: CFrame, options: KiteOptions?): Model
	local wish: KiteOptions = options or {}
	local variant = ((wish.variant or 1) - 1) % 3 + 1
	local high = wish.height or 16 + variant * 2
	local pair = PAIRS[((wish.color or variant) - 1) % #PAIRS + 1]
	local model = S.model(parent, "Kite")
	local peg = S.part(model, "Peg", "Ball", Vector3.one * 1.5, frame * at(0, 0.3, 0), C.raspberry)
	local flying = S.model(model, "Flying")
	-- the string leans back with the wind and sags
	local top = v3(0, high, high * 0.45)
	local middle = v3(0, high * 0.42, high * 0.27)
	local string = S.bar(flying, "String", "Front", frame, v3(0, 0.5, 0), middle, 0.22, C.cream)
	S.bar(flying, "String_2", "Front", frame, middle, top, 0.22, C.cream)
	local sail = frame * CFrame.new(top) * turn(-24, 0, 0) -- seen from below, it shows its belly
	if variant == 2 then
		S.part(flying, "Body", "Egg", v3(3.4, 5.2, 1.4), sail, pair[1])
		S.fused(flying, "Tail", S.HEART, v3(3.2, 3, 2), sail * at(0, -3.5, 0), pair[2])
		for _, side in { -1, 1 } do
			S.part(flying, "Fin", "Egg", v3(2.4, 1.3, 0.5), sail * at(side * 2, 0.2, 0) * turn(0, 0, side * 24), pair[2])
		end
		S.eyes(flying, sail * at(0, 1.2, -0.58), 1.5, 0.8)
	elseif variant == 3 then
		for _, side in { -1, 1 } do
			S.part(flying, "WingHigh", "Egg", v3(3.6, 4.4, 0.5), sail * at(side * 1.9, 1.1, 0) * turn(0, 0, side * -32), pair[1])
			S.part(flying, "WingLow", "Egg", v3(2.5, 3, 0.5), sail * at(side * 1.4, -1.7, 0.06) * turn(0, 0, side * 28), pair[2])
			S.part(flying, "WingDot", "Egg", v3(1.4, 1.7, 0.6), sail * at(side * 2.1, 1.3, -0.04) * turn(0, 0, side * -32), C.white)
		end
		S.part(flying, "Body", "Egg", v3(1, 4.4, 1), sail, C.raspberry)
	else
		local side = 3.9
		S.part(flying, "Sail", "Block", v3(side, side, 0.4), sail * turn(0, 0, 45), pair[1])
		S.part(flying, "Patch", "Block", v3(side * 0.45, side * 0.45, 0.55), sail * turn(0, 0, 45) * at(side / 4, side / 4, 0), pair[2])
		S.part(flying, "Patch_2", "Block", v3(side * 0.45, side * 0.45, 0.55), sail * turn(0, 0, 45) * at(-side / 4, -side / 4, 0), pair[2])
	end
	for index = 1, 3 do -- bows on the tail
		local bow = sail * at(math.sin(index * 2) * 0.7, -3 - index * 1.7, 0.2 * index)
		S.part(flying, nth("Bow", index), "Egg", v3(1.7, 0.8, 0.5), bow * turn(0, 0, index * 40), pair[index % 2 + 1])
	end
	S.pivot(flying, string, frame)
	S.sways(flying, 7)
	return S.finish(model, peg, frame)
end

return Pinwheels
