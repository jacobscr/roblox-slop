--!strict
-- Undergrowth of the forest: bushes, ferns, vines, giant leaves, toadstools, berry shrubs. Three variants each.
--
--   piece        size                                      parts
--   bush         5 to 8 wide, 3.5 to 5.5 high              4 to 6
--   fern         6 to 8 wide, 3 to 4.5 high                7 to 9
--   vine         hangs from a point, length free           5 to 12
--   giantLeaf    13 to 19 long, surface 2.5 to 9 high      6 to 7, walkable
--   toadstool    2.5 to 9 high                             5 to 10
--   berryShrub   4.5 to 6 wide, 4 to 5 high                8 to 10
--
-- Example, giant leaf 1: discs of 12, 9 and 5.5 studs at z 0, -5.5 and -10: 6 + 10 + 2.75 = 18.75 long. The surface
-- falls from the stem to the tip with 8 degrees, 5 studs above ground, so one can jump up from a leaf at 2.5 (jump 7).

local Shape = require(script.Parent.Shape)
local Kit = Shape.Kit
local C = Shape.C
local SOLID = Shape.SOLID
local v3 = Vector3.new

export type Opts = {
	name: string?,
	variant: number?, -- 1 to 3
	scale: number?,
	color: Color3?, -- main colour of the piece
	seed: number?,
	rng: Random?,
}

local Plants = {}

local function start(parent: Instance, name: string, options: Opts?): (Model, Opts, Random, number, number)
	local opts: Opts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local variant = ((opts.variant or rng:NextInteger(1, 3)) - 1) % 3 + 1
	return Kit.model(parent, opts.name or name), opts, rng, variant, (opts.scale or 1) * rng:NextNumber(0.92, 1.1)
end

-- 1 round cushion, 2 low and wide, 3 with blossoms.
function Plants.bush(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, _, variant, s = start(parent, "Bush", options)
	local base = opts.color or Shape.LEAF
	local dark, light = Kit.mix(base, C.violet, 0.25), Kit.mix(base, C.white, 0.28)
	local balls = ({
		{ { 4.6, 0, 1.2, 0, 1 }, { 3.6, 2.2, 0.8, 0.6, 0 }, { 3, -2, 0.7, -0.6, 0 }, { 2.4, -0.6, 3.2, 0.4, 2 } },
		{ { 3.8, 0, 0.8, 0, 1 }, { 3.4, 2.7, 0.5, 0.2, 0 }, { 3.4, -2.6, 0.6, 0.6, 0 }, { 2.6, 1, 2, -0.8, 2 }, { 2.2, -3.8, 1.2, -0.6, 1 } },
		{ { 4.4, 0, 1.1, 0, 0 }, { 3.2, 1.8, 1.7, -0.6, 1 }, { 2.8, -1.8, 1.2, 0.8, 1 } },
	})[variant]
	for index, item in balls do
		local color = if item[5] == 0 then dark elseif item[5] == 1 then base else light
		Shape.ball(model, `Puff_{index}`, item[1] * s, at * (v3(item[2], item[3], item[4]) * s), color)
	end
	if variant == 3 then
		for index, place in { v3(-0.6, 3.1, -1), v3(1.9, 3.2, -1.1), v3(-2.6, 2.2, -0.2) } do
			Shape.ball(model, `Bloom_{index}`, 1.1 * s, at * (place * s), if index == 2 then C.white else C.pink)
		end
	end
	return Shape.finish(model, at)
end

-- Fronds that lean out of one heart: 1 six wide ones, 2 eight, upright, 3 five with curled tips.
function Plants.fern(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, rng, variant, s = start(parent, "Fern", options)
	local base = opts.color or C.field
	local count, long, lean = ({ 6, 8, 5 })[variant], ({ 4.6, 4.8, 4 })[variant], ({ 58, 34, 46 })[variant]
	for index = 1, count do
		local pitch = lean + rng:NextNumber(-7, 7) + (if variant == 2 then index % 2 * 18 else 0)
		local frame = at * CFrame.Angles(0, math.rad(index / count * 360 + rng:NextNumber(-8, 8)), 0) * CFrame.Angles(math.rad(-pitch), 0, 0)
		local color = if index % 2 == 0 then base else Kit.mix(base, C.forest, 0.7)
		Shape.carved(model, `Frond_{index}`, "Puff", v3(1.5, long, 0.6) * s, frame * CFrame.new(0, long * 0.42 * s, 0), color)
		if variant == 3 and index <= 3 then
			Shape.ball(model, `Curl_{index}`, 1.2 * s, (frame * CFrame.new(0, long * 0.88 * s, 0.35 * s)).Position, Kit.mix(base, C.white, 0.3))
		end
	end
	Kit.part(model, "Heart", "Egg", v3(1.8, 1.4, 1.8) * s, at * CFrame.new(0, 0.3 * s, 0), Shape.LEAF_DARK)
	Shape.finish(model, at)
	Shape.sway(model, "plant", 4, 2.4)
	return model
end

-- Vine that hangs from `at` (a point on a bough or deck); the pivot stays up there.
-- 1 leaves on both sides, 2 pompom flowers, 3 short and thick with a glowing bud.
function Plants.vine(parent: Instance, at: CFrame, length: number, options: Opts?): Model
	local model, opts, rng, variant, s = start(parent, "Vine", options)
	local base = opts.color or Shape.LEAF
	local thick = (if variant == 3 then 0.8 else 0.5) * s
	local a = Vector3.zero
	local b = v3(rng:NextNumber(-0.8, 0.8), -length * 0.45, rng:NextNumber(-0.6, 0.6))
	local c = v3(rng:NextNumber(-0.4, 0.4), -length, 0)
	Shape.tube(model, "Vine_1", at * a, at * b, thick, Shape.LEAF_DARK)
	Shape.tube(model, "Vine_2", at * b, at * c, thick * 0.85, base)
	local count = if variant == 3 then 2 else math.clamp(math.round(length / 2), 2, 9)
	for index = 1, count do
		local t = (index - 0.3) / count
		local spot = if t < 0.45 then a:Lerp(b, t / 0.45) else b:Lerp(c, (t - 0.45) / 0.55)
		local side = if index % 2 == 0 then 1 else -1
		if variant == 2 and index % 2 == 0 then
			Shape.ball(model, `Bloom_{index}`, 1.3 * s, at * (spot + v3(side * 0.4, 0, 0) * s), C.pink)
		else
			local frame = at * CFrame.new(spot + v3(side * 0.95, -0.1, 0) * s) * CFrame.Angles(0, index * 0.8, math.rad(side * -30))
			Kit.part(model, `Leaf_{index}`, "Egg", v3(2.1, 0.45, 1.3) * s, frame, base)
		end
	end
	if variant == 3 then
		Shape.bud(model, "Bud", v3(1.4, 2, 1.4) * s, at * CFrame.new(c - v3(0, 0.6, 0)), Shape.GLOW_ROSE)
	elseif variant == 2 then
		Shape.ball(model, "Tip", 1.7 * s, at * c, C.berry)
	end
	Shape.finish(model, at)
	Shape.sway(model, "hang", 6, 3)
	return model
end

-- Leaf to stand on, points to -Z. Drawn from round discs, which are true walkable cylinders.
-- 1 pointed, 2 heart shaped, 3 round like a lily pad. `height` = surface above the ground.
function Plants.giantLeaf(parent: Instance, at: CFrame, options: Opts?, height: number?): Model
	local model, opts, _, variant, s = start(parent, "GiantLeaf", options)
	local base = opts.color or C.field
	local top = height or ({ 5, 7, 2.5 })[variant]
	local blade = at * CFrame.new(0, top, 0) * CFrame.Angles(math.rad(-8), 0, 0)
	local discs = ({
		{ { 12, 0, 0 }, { 9, 0, -5.5 }, { 5.5, 0, -10 } },
		{ { 9.4, -3.4, 1 }, { 9.4, 3.4, 1 }, { 9.6, 0, -4 }, { 5.6, 0, -8.6 } },
		{ { 13, 0, 0 }, { 8, 2.6, -4 } },
	})[variant]
	for index, disc in discs do
		-- Each disc lies 0.06 deeper than the one before: no flicker, no edge to trip over.
		local frame = blade * CFrame.new(disc[2] * s, -0.4 - index * 0.06, disc[3] * s)
		Kit.part(model, `Blade_{index}`, "Upright", v3(disc[1] * s, 0.8, disc[1] * s), frame, if index % 2 == 0 then Kit.mix(base, C.white, 0.08) else base, SOLID)
	end
	local reach = ({ 11, 9.6, 5.6 })[variant] * s
	Shape.tube(model, "Rib", blade * v3(0, -0.1, 4 * s), blade * v3(0, -0.2, -reach), 0.8, Kit.mix(base, C.white, 0.45))
	for _, side in { -1, 1 } do
		Shape.tube(model, if side < 0 then "VeinRight" else "VeinLeft", blade * v3(0, -0.12, 1 * s), blade * v3(side * 3.8 * s, -0.16, -2.8 * s), 0.6, Kit.mix(base, C.white, 0.45))
	end
	Shape.tube(model, "Stem", at * v3(0, -1, 4.6 * s), blade * v3(0, -0.9, 2 * s), 1.6 * s, Shape.LEAF_DARK, SOLID)
	model:SetAttribute("Surface", top)
	return Shape.finish(model, at)
end

local function capOn(model: Model, label: string, at: CFrame, foot: Vector3, height: number, cap: number, color: Color3)
	Shape.tube(model, `{label}Stem`, at * (foot - v3(0, 0.5, 0)), at * (foot + v3(0, height - cap * 0.3, 0)), cap * 0.3 + 0.2, C.cream, SOLID)
	local head = at * CFrame.new(foot + v3(0, height - cap * 0.42, 0))
	Shape.carved(model, `{label}Cap`, "HalfBall", v3(cap / 2, cap * 0.42, cap / 2), head, color)
	Kit.part(model, `{label}Gills`, "Upright", v3(cap * 0.84, 0.4, cap * 0.84), head * CFrame.new(0, -0.1, 0), Kit.mix(color, C.white, 0.7))
end

-- 1 a single one with dots, 2 mother and child, 3 giant with a flat hat (9 high).
function Plants.toadstool(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, _, variant, s = start(parent, "Toadstool", options)
	local color = opts.color or ({ C.raspberry, C.coral, C.violet })[variant]
	local height, cap = ({ 4.2, 4.6, 9 })[variant] * s, ({ 4.4, 4, 10 })[variant] * s
	capOn(model, "Big", at, Vector3.zero, height, cap, color)
	local head = at * v3(0, height - cap * 0.42, 0)
	for index = 1, if variant == 2 then 2 else 3 do
		local up = (CFrame.Angles(0, math.rad(index * 120 - 80), 0) * CFrame.Angles(math.rad(-40), 0, 0)).UpVector
		local place = Kit.onEgg(head, v3(cap / 2, cap * 0.42, cap / 2), at.Rotation * up)
		Kit.part(model, `Dot_{index}`, "Upright", v3(cap * 0.2, 0.4, cap * 0.2), place, C.cream)
	end
	if variant == 2 then
		capOn(model, "Small", at, v3(2.6, 0, -1.4) * s, 2.4 * s, 2.4 * s, Kit.mix(color, C.white, 0.2))
	end
	return Shape.finish(model, at)
end

-- Leafy shrub with thick berries: 1 upright, 2 leaning, 3 with pale blossoms between the berries.
function Plants.berryShrub(parent: Instance, at: CFrame, options: Opts?): Model
	local model, opts, rng, variant, s = start(parent, "BerryShrub", options)
	local berry = opts.color or ({ C.raspberry, C.violet, C.coral })[variant]
	local lean = ({ 0, 1.1, -0.5 })[variant]
	Shape.tube(model, "Stem", at * v3(0, -0.4, 0), at * (v3(lean * 0.6, 2.4, 0) * s), 0.8 * s, C.bark)
	local body = v3(lean, 2.9, 0)
	Shape.ball(model, "Leaves_1", 4 * s, at * (body * s), Shape.LEAF)
	Shape.ball(model, "Leaves_2", 2.8 * s, at * ((body + v3(1.7, -0.7, 0.5)) * s), Shape.LEAF_DARK)
	Shape.ball(model, "Leaves_3", 2.6 * s, at * ((body + v3(-1.6, -0.5, -0.5)) * s), Shape.LEAF_DARK)
	for index = 1, 4 + variant % 3 do
		local yaw = index * 137 + rng:NextNumber(-15, 15)
		local out = (Shape.direction(yaw) + v3(0, 0.75 - index % 3 * 0.5, 0)).Unit * 2
		local bloom = variant == 3 and index % 3 == 0
		Shape.ball(model, `Berry_{index}`, (if bloom then 1 else 1.25) * s, at * ((body + out) * s), if bloom then C.white else berry)
	end
	return Shape.finish(model, at)
end

return table.freeze(Plants)
