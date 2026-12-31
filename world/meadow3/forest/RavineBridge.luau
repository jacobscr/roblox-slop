--!strict
-- Ways over the ravine: a long rope bridge between two pairs of leaning posts, and a hollow log to walk through.
--
--   piece          size                                     parts
--   anchorTower    12 wide, 17 high, free way 7 x 12        14
--   ravineBridge   70 long between the towers, sag 6        89
--   hollowLog      40 long, 15 thick, room 11.6 wide        17 (carved) or 28 (plain parts)

local Shape = require(script.Parent.Shape)
local Canopy = require(script.Parent.Canopy)
local Kit = Shape.Kit
local C = Shape.C
local SOLID = Shape.SOLID
local v3 = Vector3.new

local RavineBridge = {}

-- Gate at the end of a bridge. `at` on the ground, the bridge leaves to -Z.
function RavineBridge.anchorTower(parent: Instance, at: CFrame, cap: Color3?): Model
	local color = cap or C.berry
	local model = Kit.model(parent, "AnchorTower")
	for _, side in { -1, 1 } do
		local name = if side < 0 then "Right" else "Left"
		-- The posts lean away from the ravine, as if they pulled on the ropes.
		local foot, middle, head = v3(side * 5.2, -4, -0.4), v3(side * 4.7, 7, 1), v3(side * 4.4, 15, 2.6)
		Shape.tube(model, `Post{name}_1`, at * foot, at * middle, 3, C.bark, SOLID)
		Shape.tube(model, `Post{name}_2`, at * (middle - v3(0, 0.5, 0.1)), at * head, 2.4, Shape.BARK_LIGHT, SOLID)
		Kit.part(model, `Foot{name}`, "Egg", v3(5.6, 3.2, 5.2), at * CFrame.new(side * 5.2, 0.4, 0), C.bark)
		Shape.ball(model, `Puff{name}_1`, 5, at * (head + v3(0, 1.4, 0)), color)
		Shape.ball(model, `Puff{name}_2`, 3, at * (head + v3(side * 1.8, 0.4, -1.2)), Kit.mix(color, C.white, 0.35))
	end
	Shape.tube(model, "Beam", at * v3(-5.6, 12.4, 2.1), at * v3(5.6, 12.4, 2.1), 1.7, Shape.WOOD_DARK)
	Shape.tube(model, "LampCord", at * v3(0, 12.4, 2.1), at * v3(0, 10.6, 2.1), 0.4, C.cream)
	Shape.lamp(model, "TowerLamp", 2.2, at * v3(0, 9.8, 2.1))
	Shape.slab(model, "Threshold", v3(8.4, 1, 4.4), at * CFrame.new(0, -0.35, -0.6), Shape.WOOD, SOLID)
	return Shape.finish(model, at)
end

export type BridgeOpts = { name: string?, sag: number?, cap: Color3?, width: number? }

-- `from` and `to` = ground at the two rims, world. Example: 70 long, sag 6: slope at the ends 4 * 6 / 70 = 19 degrees.
function RavineBridge.ravineBridge(parent: Instance, from: Vector3, to: Vector3, options: BridgeOpts?): Model
	local opts: BridgeOpts = options or {}
	local model = Kit.model(parent, opts.name or "RavineBridge")
	local width = opts.width or 7
	local flat = v3(to.X - from.X, 0, to.Z - from.Z).Unit
	local start, goal = CFrame.lookAt(from, from + flat), CFrame.lookAt(to, to - flat)
	RavineBridge.anchorTower(model, start, opts.cap)
	RavineBridge.anchorTower(model, goal, opts.cap)
	local a, b = start * v3(0, 0.1, -2.6), goal * v3(0, 0.1, -2.6)
	local sag = opts.sag or 6
	Canopy.ropeBridge(model, a, b, sag, { name = "Walk", width = width })
	-- Two thick ropes run from the heads of the posts down to the hand ropes.
	for _, side in { -1, 1 } do
		local name = if side < 0 then "Right" else "Left"
		for index, frame in { start, goal } do
			local other = if index == 1 then b else a
			local near = if index == 1 then a else b
			local t = 0.24
			local shift = frame.RightVector * (side * (width / 2 - 0.2))
			local hand = near:Lerp(other, t) + shift + v3(0, 3.7 - 4 * sag * 0.92 * t * (1 - t), 0)
			Shape.tube(model, `Stay{name}_{index}`, frame * v3(side * 4.4, 14.4, 2.4), hand, 0.7, C.cream)
		end
	end
	return Shape.finish(model, start)
end

-- Hollow log --------------------------------------------------------------------

local LOG, OUTER, INNER = 40, 15, 11.6

local function logPieces(): { Part }
	return {
		Shape.raw("Front", v3(OUTER, OUTER, LOG), CFrame.identity),
		Shape.raw("Front", v3(INNER, INNER, LOG + 4), CFrame.identity),
		-- Windows: two round holes to the side, one to the sky.
		Shape.raw("Side", v3(10, 4.6, 4.6), CFrame.new(7, 1.6, -8)),
		Shape.raw("Side", v3(10, 5.4, 5.4), CFrame.new(-7, 1.4, 6)),
		Shape.raw("Upright", v3(6, 10, 6), CFrame.new(0, 7, 11)),
		-- Both ends are broken off at an angle.
		Shape.raw("Block", v3(24, 24, 10), CFrame.new(0, 0, -LOG / 2 - 5.6) * CFrame.Angles(math.rad(-13), 0, math.rad(8))),
		Shape.raw("Block", v3(24, 24, 10), CFrame.new(0, 0, LOG / 2 + 5.6) * CFrame.Angles(math.rad(12), 0, math.rad(-6))),
	}
end

export type LogOpts = { name: string?, scale: number?, bark: Color3?, seed: number? }

-- Lies along Z. `at` = middle of the walking floor inside, so put it level with both rims. The log reaches 5 studs below
-- and 10 above. The carved shell is the only piece with PreciseConvexDecomposition, because players walk inside and on top.
-- Example: inner radius 5.8, floor 4 below the axis: half width sqrt(5.8 ^ 2 - 4 ^ 2) = 4.2, so 8.4 studs to walk on and
-- 9.8 studs of air above it. The axis lies at y = 4.
function RavineBridge.hollowLog(parent: Instance, at: CFrame, options: LogOpts?): Model
	local opts: LogOpts = options or {}
	local scale, bark = opts.scale or 1, opts.bark or C.bark
	local model = Kit.model(parent, opts.name or "HollowLog")
	local axis = at * CFrame.new(0, 4 * scale, 0)
	Kit.part(model, "Floor", "Block", v3(8.2, 1.2, LOG - 1.5) * scale, at * CFrame.new(0, -0.6 * scale, 0), Shape.WOOD, SOLID)
	local shell = Shape.carve(model, "Shell", "ForestHollowLog", "subtract", logPieces, axis, scale, bark, true, true)
	if not shell then
		-- Barrel of twelve staves, two of them shorter for the windows.
		for index = 1, 12 do
			local frame = axis * CFrame.Angles(0, 0, math.rad(index * 30)) * CFrame.new(0, (OUTER + INNER) / 4 * scale, 0)
			local short = index == 4 or index == 9
			local long = if short then LOG * 0.6 else LOG - index % 3 * 1.2
			local color = if index % 2 == 0 then bark else Kit.mix(bark, Shape.BARK_LIGHT, 0.4)
			Kit.part(model, string.format("Stave_%02d", index), "Block", v3(4.1, 1.8, long) * scale, frame * CFrame.new(0, 0, if short then LOG * 0.18 * scale else 0), color, SOLID)
		end
	end
	-- Pale cut rings inside the mouths, set back a little.
	for index, z in { -LOG / 2 + 2.4, LOG / 2 - 2.4 } do
		Shape.carved(model, `CutRing_{index}`, Kit.ring(12.4, 11, 1.4), Vector3.one * scale, axis * CFrame.new(0, 0, z * scale) * CFrame.Angles(math.pi / 2, 0, 0), Shape.WOOD)
	end
	-- Broken branch stubs, moss, mushrooms and a pompom sprout on the back.
	Shape.tube(model, "Stub_1", axis * (v3(5, 3, 3) * scale), axis * (v3(11, 7.5, 1.5) * scale), 3 * scale, bark, SOLID)
	Shape.ball(model, "StubPuff", 6 * scale, axis * (v3(12, 9, 1.3) * scale), C.pink)
	Shape.ball(model, "StubPuffSmall", 3.8 * scale, axis * (v3(14, 7.4, 0) * scale), C.berry)
	Shape.tube(model, "Stub_2", axis * (v3(-5, 2, -13) * scale), axis * (v3(-10, 4.5, -14.5) * scale), 2.6 * scale, bark, SOLID)
	for index, place in { v3(2, 7.1, -11), v3(-2.6, 7, -1), v3(3, 6.9, 3.5) } do
		local tilt = CFrame.Angles(0, index * 0.7, math.rad(-place.X * 7))
		Kit.part(model, `Moss_{index}`, "Egg", v3(7.5, 2, 9.5) * scale, axis * CFrame.new(place * scale) * tilt, if index == 2 then Shape.LEAF else Shape.MOSS)
	end
	for index, yaw in { 62, 118, 200, 300 } do -- folds in the bark
		local fold = axis * CFrame.Angles(0, 0, math.rad(yaw)) * CFrame.new(0, 6.9 * scale, (index - 2.5) * 4 * scale)
		Kit.part(model, `Fold_{index}`, "Egg", v3(3, 2, 19) * scale, fold, Kit.mix(bark, if index % 2 == 0 then Shape.DEEP_BARK else Shape.BARK_LIGHT, 0.5))
	end
	for index, place in { v3(-4.4, 0.6, -13), v3(4.5, 0.8, 14) } do
		Shape.bud(model, `Glow_{index}`, v3(1.8, 1.4, 1.8) * scale, at * CFrame.new(place * scale), if index == 1 then Shape.GLOW_MINT else Shape.GLOW_ROSE)
	end
	return Shape.finish(model, at)
end

return table.freeze(RavineBridge)
