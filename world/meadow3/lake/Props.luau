--!strict
-- Small things for the shore, the jetty and the water: 12 families, 3 or 4 variants each, at most 14 parts.
-- Every function: Props.<family>(parent, at, { variant, seed, scale }). `at` = ground; for boat, buoy, lilyPad and lifeRing 1 it
-- is the water surface. Without `variant` the seed picks one. Sizes in studs at scale 1:
--   boat        1 rowboat 5.4 x 10    2 bubble pedal boat 7 x 9    3 raft 8 x 9, sail 9 high
--   buoy        1 ball 3.4            2 bell tower 7 high          3 flag 9 high
--   shell       1 scallop 3.4         2 snail 3.4   3 cone 4.4     4 clam with pearl 4.6
--   sugarCoral  1 antler 6 high       2 rock candy 5.5 high        3 brain 5 wide      4 fan 6 wide
--   reeds       1 cattails 8 high     2 blades 6 high              3 bent bow 6.5 high
--   lilyPad     1 pad 5   2 pad with flower 7   3 pair with bud 8   4 giant with rim 11 (walkable)
--   cargo       1 crates 4.6 high     2 net full of bubbles 6 high 3 barrel and rope 4 high
--   beach       1 umbrella 8 high     2 towel set 5 x 7            3 deck chair
--   sandcastle  1 three towers        2 cake with moat             3 bucket heap
--   driftwood   1 log bench 8 long    2 crossed branches           3 arch root 5 high
--   pebbles     1 cairn 5 high        2 scatter 5 wide             3 egg nest 4 wide
--   lifeRing    1 floating 5          2 on a post 6.5 high         3 stack 4.5 wide
--
-- Worked example, life ring: eight eggs on a circle of radius 1.9. One egg spans 45 degrees = 1.5 studs and is 2 long, so they
-- overlap by a quarter and the ring looks like a rope of marshmallow. Outside 1.9 + 0.6 = 2.5, so 5 wide.

local Kit = require(script.Parent.Parent.Parent.Kit)
local U = require(script.Parent.Util)

local v3 = Vector3.new
local C = U.C
local SOLID, NEON, BUBBLE = U.SOLID, U.NEON, U.BUBBLE

local Props = {}

export type Builder = (Instance, CFrame, U.Options?) -> Model
type Variant = (Model, CFrame, Random) -> BasePart

local CANDY = { C.coral, C.pink, C.lilac, C.raspberry }
local function candy(rng: Random): Color3
	return CANDY[rng:NextInteger(1, #CANDY)]
end

local function family(name: string, variants: { Variant }): Builder
	return function(parent: Instance, at: CFrame, opts: U.Options?): Model
		local rng = U.random(opts)
		local pick = U.pick(opts, #variants, rng)
		local model = Kit.model(parent, `{name}_{pick}`)
		local primary = variants[pick](model, at, rng)
		U.finish(model, primary, at)
		local scale = opts and opts.scale
		if scale then
			model:ScaleTo(scale)
		end
		return model
	end
end

-- Boats ----------------------------------------------------------------------

local function rowboat(model: Model, at: CFrame, rng: Random): BasePart
	local paint = candy(rng)
	local hull = U.bowl(model, "Hull", v3(5.4, 2.9, 10), at * CFrame.new(0, 1.5, 0), paint, SOLID)
	Kit.part(model, "Floor", "Egg", v3(4.1, 0.6, 8), at * CFrame.new(0, 0.1, 0), C.peach)
	for _, z in { -1.6, 1.9 } do
		Kit.part(model, "Bench", "Block", v3(4.5, 0.4, 1.2), at * CFrame.new(0, 0.95, z), C.cream)
	end
	Kit.part(model, "BowKnob", "Ball", Vector3.one * 1.3, at * CFrame.new(0, 1.8, -4.7), C.cream)
	Kit.part(model, "SternKnob", "Ball", Vector3.one, at * CFrame.new(0, 1.7, 4.7), C.cream)
	for _, side in { -1, 1 } do
		local a, b = at * CFrame.new(side * 0.9, 1.9, 1), at * CFrame.new(side * 5, 0.3, -1.4)
		U.rod(model, "Oar", a.Position, b.Position, 0.4, C.bark)
		Kit.part(model, "OarBlade", "Egg", v3(1.1, 0.4, 2.2), b * CFrame.Angles(0, math.rad(side * -58), 0), C.cream)
	end
	local lamp = Kit.part(model, "BowLamp", "Ball", Vector3.one * 0.9, at * CFrame.new(0, 2.8, -4.7), C.lamp, NEON)
	U.motion(lamp, { Pulse = 3 })
	return hull
end

local function pedalBoat(model: Model, at: CFrame, rng: Random): BasePart
	local paint = candy(rng)
	local first: Part? = nil
	for _, side in { -1, 1 } do
		local float = Kit.part(model, "Float", "Egg", v3(2.6, 2.2, 9), at * CFrame.new(side * 2.3, 0.4, 0), paint, SOLID)
		first = first or float
		Kit.part(model, "Seat", "Egg", v3(1.9, 1, 1.9), at * CFrame.new(side * 1.2, 1.9, 0.6), C.cream)
		Kit.part(model, "SeatBack", "Egg", v3(1.9, 2.2, 0.8), at * CFrame.new(side * 1.2, 2.7, 1.5), C.cream)
	end
	Kit.part(model, "Deck", "Block", v3(5, 0.6, 5.4), at * CFrame.new(0, 1.2, 0.2), C.peach, SOLID)
	Kit.part(model, "Wheel", "Side", v3(3, 2.8, 2.8), at * CFrame.new(0, 0.7, 4), C.lilac)
	Kit.part(model, "SteeringPole", "Upright", v3(0.4, 1.8, 0.4), at * CFrame.new(0, 2.2, -1.3) * U.tilt(20, 0, 0), C.bark)
	Kit.part(model, "SteeringKnob", "Ball", Vector3.one * 0.9, at * CFrame.new(0, 3.1, -1), C.raspberry)
	local dome = Kit.part(model, "Bubble", "Ball", Vector3.one * 6.4, at * CFrame.new(0, 3.5, 0.3), C.water, BUBBLE)
	U.motion(dome, { Pulse = 4 })
	return first :: Part
end

local function raft(model: Model, at: CFrame, rng: Random): BasePart
	local first: Part? = nil
	for index = 1, 5 do
		local long = 9 + rng:NextNumber(-0.7, 0.7)
		local log = Kit.part(model, "Log", "Front", v3(1.7, 1.7, long), at * CFrame.new((index - 3) * 1.6, 0.4, 0), Kit.mix(C.bark, C.peach, if index % 2 == 0 then 0.45 else 0.25), SOLID)
		first = first or log
	end
	for _, z in { -3, 3 } do
		U.rod(model, "Lashing", (at * CFrame.new(-4, 1.25, z)).Position, (at * CFrame.new(4, 1.25, z)).Position, 0.6, C.cream)
	end
	Kit.part(model, "Mast", "Upright", v3(0.6, 8.6, 0.6), at * CFrame.new(0, 5, 0.6), C.bark)
	local sail = Kit.part(model, "Sail", "Egg", v3(5.6, 5, 1.5), at * CFrame.new(0, 5.9, 0), candy(rng))
	Kit.part(model, "SailBand", "Egg", v3(5.7, 1.5, 1.7), at * CFrame.new(0, 5.9, 0), C.white)
	U.motion(sail, { Sway = 4 })
	Kit.part(model, "MastBall", "Ball", Vector3.one * 1.1, at * CFrame.new(0, 9.4, 0.6), C.coral)
	return first :: Part
end

Props.boat = family("Boat", { rowboat, pedalBoat, raft })

-- Buoys ----------------------------------------------------------------------

Props.buoy = family("Buoy", {
	function(model: Model, at: CFrame, rng: Random): BasePart
		local ball = Kit.part(model, "Ball", "Ball", Vector3.one * 3.4, at * CFrame.new(0, 0.7, 0), candy(rng))
		Kit.part(model, "Band", "Upright", v3(3.55, 0.8, 3.55), at * CFrame.new(0, 0.9, 0), C.white)
		Kit.part(model, "Neck", "Upright", v3(0.9, 1, 0.9), at * CFrame.new(0, 2.6, 0), C.white)
		U.motion(model, { Bob = 0.4, Sway = 6 })
		return ball
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart
		local base = Kit.part(model, "Base", "Upright", v3(4.4, 1.4, 4.4), at * CFrame.new(0, 0.5, 0), candy(rng), SOLID)
		Kit.part(model, "BasePillow", "Egg", v3(5, 2, 5), at * CFrame.new(0, 0.4, 0), base.Color)
		for index = 1, 3 do
			local foot, top = U.around(at, index * 120, 1.6, 1.1).Position, U.around(at, index * 120, 0.5, 5.4).Position
			U.rod(model, "Strut", foot, top, 0.5, C.white)
		end
		Kit.part(model, "Bell", "Egg", v3(1.7, 2, 1.7), at * CFrame.new(0, 3.6, 0), C.peach)
		Kit.part(model, "Hat", "Egg", v3(2.6, 1.3, 2.6), at * CFrame.new(0, 5.6, 0), C.raspberry)
		local lamp = Kit.part(model, "Lamp", "Ball", Vector3.one * 1.3, at * CFrame.new(0, 6.6, 0), C.lamp, NEON)
		lamp:SetAttribute("Blink", 2)
		U.motion(model, { Bob = 0.5, Sway = 5 })
		return base
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart
		local float = Kit.part(model, "Float", "Egg", v3(3, 2.2, 3), at * CFrame.new(0, 0.3, 0), C.white)
		Kit.part(model, "FloatBand", "Upright", v3(3.05, 0.6, 3.05), at * CFrame.new(0, 0.4, 0), candy(rng))
		Kit.part(model, "Pole", "Upright", v3(0.45, 8, 0.45), at * CFrame.new(0, 4.8, 0), C.cream)
		Kit.part(model, "Flag", "Egg", v3(3, 1.9, 0.4), at * CFrame.new(1.5, 7.6, 0), candy(rng))
		Kit.part(model, "Tip", "Ball", Vector3.one * 0.9, at * CFrame.new(0, 9, 0), C.coral)
		U.motion(model, { Bob = 0.4, Sway = 8 })
		return float
	end,
})

-- Shells ---------------------------------------------------------------------

Props.shell = family("Shell", {
	function(model: Model, at: CFrame, rng: Random): BasePart -- scallop, leans back in the sand
		local color = candy(rng)
		local root = at * CFrame.new(0, 0, 0.5) * U.tilt(28, 0, 0)
		local hinge = Kit.part(model, "Hinge", "Egg", v3(1.7, 0.9, 0.9), root * CFrame.new(0, 0.2, 0), color)
		for index = -2, 2 do
			local long = 3.1 - math.abs(index) * 0.25
			Kit.part(model, "Rib", "Egg", v3(1.1, long, 0.8), root * U.tilt(0, 0, index * 24) * CFrame.new(0, long / 2, 0), if index % 2 == 0 then color else Kit.mix(color, C.white, 0.45))
		end
		return hinge
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- snail: balls that shrink along a spiral
		local color = candy(rng)
		local first: Part? = nil
		at *= CFrame.Angles(0, math.rad(-90), 0) -- drawn in the YZ plane; turned so that the coil looks to the front
		for index = 0, 6 do
			local wide = 2.4 * 0.8 ^ index
			local angle = math.rad(-40 + index * 62)
			local out = 1.25 * 0.78 ^ index
			local ball = Kit.part(model, "Coil", "Egg", v3(1.7 * 0.93 ^ index, wide, wide), at * CFrame.new(index * 0.13, 1.6 - math.sin(angle) * out, math.cos(angle) * out), if index % 2 == 0 then color else Kit.mix(color, C.cream, 0.55))
			first = first or ball
		end
		Kit.part(model, "Mouth", "Egg", v3(1.9, 1.5, 0.9), at * CFrame.new(0, 0.8, -1.2) * U.tilt(-35, 0, 0), C.cream)
		return first :: Part
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- cone lying on its side
		local color = candy(rng)
		local first: Part? = nil
		for index = 0, 5 do
			local wide = 2.2 - index * 0.33
			local z = -1.5 + index * 0.72
			local ring = Kit.part(model, "Turn", "Egg", v3(wide, wide, 1.3), at * CFrame.new(0, wide * 0.42, z) * U.tilt(0, 14, 0), if index % 2 == 0 then color else C.cream)
			first = first or ring
		end
		return first :: Part
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- open clam
		local color = candy(rng)
		local low = U.bowl(model, "Lower", v3(4.6, 1.5, 4), at * CFrame.new(0, 1.3, 0), color)
		Kit.part(model, "Cushion", "Egg", v3(3.7, 0.9, 3.1), at * CFrame.new(0, 1, 0), C.cream)
		local hinge = at * CFrame.new(0, 1.3, 1.9) * U.tilt(58, 0, 0)
		U.dome(model, "Upper", v3(4.6, 1.5, 4), hinge * CFrame.new(0, 0, -2), Kit.mix(color, C.white, 0.2))
		for index = -1, 1 do
			Kit.part(model, "Rib", "Egg", v3(0.7, 0.7, 3.8), hinge * CFrame.new(0, 1.15 - math.abs(index) * 0.22, -2) * CFrame.new(index * 1.2, 0, 0), color)
		end
		local pearl = Kit.part(model, "Pearl", "Ball", Vector3.one * 1.5, at * CFrame.new(0, 1.8, -0.2), C.pearl)
		Kit.glowsAtNight(pearl, C.glow)
		return low
	end,
})

-- Sugar coral ----------------------------------------------------------------

Props.sugarCoral = family("SugarCoral", {
	function(model: Model, at: CFrame, rng: Random): BasePart -- antler with ball tips
		local color = candy(rng)
		local trunk = U.rod(model, "Trunk", (at * CFrame.new(0, -0.5, 0)).Position, (at * CFrame.new(0.3, 3.4, 0)).Position, 1.5, color)
		for _, arm in { { v3(0.1, 1.6, 0), v3(-2, 4, 0.5), 1.1 }, { v3(0.2, 2.2, 0), v3(2.2, 4.6, -0.6), 1.1 }, { v3(0.3, 3, 0), v3(0.2, 5.6, 0.9), 1.2 }, { v3(-1, 2.8, 0.2), v3(-2.8, 3, -1.2), 0.8 } } do
			local a, b = (at * CFrame.new(arm[1] :: Vector3)).Position, (at * CFrame.new(arm[2] :: Vector3)).Position
			U.rod(model, "Branch", a, b, arm[3] :: number, color)
			Kit.part(model, "Tip", "Ball", Vector3.one * (arm[3] :: number) * 1.35, CFrame.new(b), Kit.mix(color, C.white, 0.55))
		end
		return trunk
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- rock candy: square sticks with a wedge top
		local color = candy(rng)
		local first: Part? = nil
		for _, stick in { { 0, 0, 5.4, 1.7, 0 }, { 1.5, 0.4, 3.6, 1.4, -18 }, { -1.4, 0.6, 4, 1.4, 16 }, { 0.2, -1.4, 2.8, 1.3, 0 } } do
			local wide, tall = stick[4], stick[3]
			local frame = at * CFrame.new(stick[1], 0, stick[2]) * U.tilt(stick[2] * -9, 35, stick[5])
			local tone = Kit.mix(color, C.white, rng:NextNumber(0.1, 0.5))
			local body = Kit.part(model, "Stick", "Block", v3(wide, tall, wide), frame * CFrame.new(0, tall / 2 - 0.4, 0), tone)
			Kit.part(model, "Point", "Wedge", v3(wide, wide * 0.8, wide), frame * CFrame.new(0, tall - 0.4 + wide * 0.4, 0), Kit.mix(tone, C.white, 0.35))
			first = first or body
		end
		Kit.part(model, "Bed", "Egg", v3(5, 1.6, 4.4), at * CFrame.new(0, 0.1, 0), C.lakebed)
		return first :: Part
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- brain: dome with fat worms
		local color = candy(rng)
		local body = U.dome(model, "Body", v3(4.8, 3, 4.8), at, color)
		for index = 1, 6 do
			local turn = CFrame.Angles(0, math.rad(index * 60), 0) * CFrame.new(0, 0, -1.35)
			Kit.part(model, "Fold", "Egg", v3(1.1, 0.9, 2.5), at * turn * CFrame.new(0, 2.15, 0) * U.tilt(-38, 0, 0), Kit.mix(color, C.white, 0.35))
		end
		Kit.part(model, "Top", "Egg", v3(1.5, 0.9, 1.5), at * CFrame.new(0, 2.95, 0), Kit.mix(color, C.white, 0.35))
		return body
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- fan of long drops, sways
		local color = candy(rng)
		local first: Part? = nil
		for index = -3, 3 do
			local long = 5.6 - math.abs(index) * 0.55
			local leaf = Kit.part(model, "Finger", "Egg", v3(1, long, 0.7), at * U.tilt(0, 0, index * 17) * CFrame.new(0, long / 2 - 0.3, index % 2 * 0.25), Kit.mix(color, C.white, math.abs(index) * 0.14))
			if index == 0 then
				first = leaf
			end
		end
		U.motion(model, { Sway = 5 })
		return first :: Part
	end,
})

-- Reeds ----------------------------------------------------------------------

local function blade(model: Model, foot: CFrame, long: number, lean: number, color: Color3): Part
	return Kit.part(model, "Blade", "Egg", v3(0.75, long, 0.4), foot * U.tilt(0, 0, lean) * CFrame.new(0, long / 2 - 0.4, 0), color)
end

Props.reeds = family("Reeds", {
	function(model: Model, at: CFrame, rng: Random): BasePart -- cattails
		local first: Part? = nil
		for index = 1, 3 do
			local tall = ({ 8, 6.4, 5.2 })[index]
			local foot = U.around(at, index * 120 + rng:NextNumber(-20, 20), if index == 1 then 0.2 else 1.1, 0) * U.tilt(rng:NextNumber(-7, 7), 0, rng:NextNumber(-7, 7))
			local stem = Kit.part(model, "Stem", "Upright", v3(0.4, tall, 0.4), foot * CFrame.new(0, tall / 2 - 0.5, 0), C.forest)
			Kit.part(model, "Cattail", "Egg", v3(1.15, 2.6, 1.15), foot * CFrame.new(0, tall - 1.4, 0), C.bark)
			first = first or stem
		end
		for index = 1, 4 do
			blade(model, U.around(at, index * 90 + 30, 0.9, 0), rng:NextNumber(4, 5.6), rng:NextNumber(-16, 16), if index % 2 == 0 then C.forest else C.field)
		end
		U.motion(model, { Sway = 5 })
		return first :: Part
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- only blades
		local first: Part? = nil
		for index = 1, 7 do
			local part = blade(model, U.around(at, index * 51, rng:NextNumber(0.3, 1.4), 0), rng:NextNumber(3.6, 6.4), rng:NextNumber(-20, 20), Kit.mix(C.forest, C.field, (index % 3) / 2))
			first = first or part
		end
		U.motion(model, { Sway = 7 })
		return first :: Part
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- three long stems that bow, a bud at the end
		local first: Part? = nil
		for index = 1, 3 do
			local frame = at * CFrame.Angles(0, math.rad(index * 120 + rng:NextNumber(-25, 25)), 0)
			local knee, tip = frame * CFrame.new(0, 4.6, -1), frame * CFrame.new(0, 6, -3)
			local stem = U.rod(model, "Stem", (frame * CFrame.new(0, -0.4, -0.3)).Position, knee.Position, 0.45, C.forest)
			U.rod(model, "Bow", knee.Position, tip.Position, 0.4, C.forest)
			local bud = Kit.part(model, "Bud", "Egg", v3(1.1, 1.6, 1.1), tip * CFrame.new(0, -0.7, 0), if index == 1 then C.pink else C.lilac)
			Kit.glowsAtNight(bud, C.glow)
			first = first or stem
		end
		U.motion(model, { Sway = 6 })
		return first :: Part
	end,
})

-- Lily pads -------------------------------------------------------------------

local function pad(model: Model, at: CFrame, wide: number, color: Color3, walk: boolean?): BasePart
	local look: U.Look = { collide = walk }
	local made = U.carved(model, "Pad", "LilyPad", { { shape = "Upright", size = v3(10, 1, 10), at = CFrame.identity } }, {
		{ shape = "Block", size = v3(8, 3, 8), at = CFrame.new(0, 0, -7.4) * CFrame.Angles(0, math.rad(45), 0) }, -- its corner reaches to z -1.7
	}, v3(wide / 10, 0.35, wide / 10), at * CFrame.new(0, 0.2, 0), color, look, Enum.CollisionFidelity.Hull)
	return made or Kit.part(model, "Pad", "Upright", v3(wide, 0.35, wide), at * CFrame.new(0, 0.2, 0), color, look)
end

local function lotus(model: Model, at: CFrame, size: number, color: Color3)
	for index = 1, 6 do
		local petal = at * CFrame.Angles(0, math.rad(index * 60), 0) * U.tilt(-42, 0, 0) * CFrame.new(0, size * 0.42, 0)
		Kit.part(model, "Petal", "Egg", v3(0.5, 0.95, 0.26) * size, petal, if index % 2 == 0 then color else Kit.mix(color, C.white, 0.4))
	end
	local heart = Kit.part(model, "Heart", "Egg", v3(0.55, 0.5, 0.55) * size, at * CFrame.new(0, size * 0.25, 0), C.lamp)
	Kit.glowsAtNight(heart, C.lamp)
end

Props.lilyPad = family("LilyPad", {
	function(model: Model, at: CFrame, rng: Random): BasePart
		local leaf = pad(model, at, 5, C.forest)
		pad(model, at * CFrame.new(3.4, -0.06, 1.6) * U.tilt(0, rng:NextNumber(90, 220), 0), 3, C.field)
		U.motion(model, { Bob = 0.15 })
		return leaf
	end,
	function(model: Model, at: CFrame, _rng: Random): BasePart
		local leaf = pad(model, at, 7, C.forest)
		lotus(model, at * CFrame.new(0.4, 0.3, 1), 2.4, C.pink)
		U.motion(model, { Bob = 0.15 })
		return leaf
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart
		local leaf = pad(model, at * U.tilt(0, rng:NextNumber(-60, 60), 0), 5.6, C.field)
		pad(model, at * CFrame.new(-4, -0.06, 2) * U.tilt(0, 160, 0), 4, C.forest)
		U.rod(model, "BudStem", (at * CFrame.new(2.6, -0.5, 1.8)).Position, (at * CFrame.new(3.2, 2.4, 1.8)).Position, 0.4, C.forest)
		local bud = Kit.part(model, "Bud", "Egg", v3(1.6, 2.4, 1.6), at * CFrame.new(3.3, 3.2, 1.8) * U.tilt(0, 0, -12), C.raspberry)
		Kit.part(model, "BudTip", "Egg", v3(0.9, 1.4, 0.9), bud.CFrame * CFrame.new(0, 1, 0), C.pink)
		U.motion(model, { Bob = 0.15 })
		return leaf
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- giant with a turned-up rim: one may stand on it
		local leaf = Kit.part(model, "Pad", "Upright", v3(10.4, 0.9, 10.4), at * CFrame.new(0, 0.2, 0), C.field, SOLID)
		U.ground(leaf)
		U.hoop(model, "Rim", 11.4, 0.8, 1.3, at * CFrame.new(0, 0.6, 0), C.forest)
		for index = 1, 4 do
			Kit.part(model, "Vein", "Egg", v3(0.6, 0.3, 4.6), at * CFrame.Angles(0, math.rad(index * 90 + 20), 0) * CFrame.new(0, 0.64, -2.5), C.grass)
		end
		lotus(model, U.around(at, rng:NextNumber(0, 360), 4.2, 0.8), 1.9, C.lilac)
		U.motion(model, { Bob = 0.12 })
		return leaf
	end,
})

-- Cargo ----------------------------------------------------------------------

local function crate(model: Model, at: CFrame, wide: number, color: Color3): Part
	local box = Kit.part(model, "Crate", "Block", v3(wide, wide, wide), at * CFrame.new(0, wide / 2, 0), color, SOLID)
	for _, y in { 0.16, 0.84 } do
		Kit.part(model, "Slat", "Block", v3(wide + 0.4, wide * 0.2, wide + 0.4), at * CFrame.new(0, wide * y, 0), Kit.mix(color, C.bark, 0.4))
	end
	return box
end

Props.cargo = family("Cargo", {
	function(model: Model, at: CFrame, rng: Random): BasePart
		local low = crate(model, at * CFrame.new(-0.6, 0, 0) * U.tilt(0, rng:NextNumber(-12, 12), 0), 2.8, C.peach)
		crate(model, at * CFrame.new(2.2, 0, 1) * U.tilt(0, rng:NextNumber(15, 40), 0), 2, C.sandEdge)
		crate(model, at * CFrame.new(-0.4, 2.8, 0.1) * U.tilt(0, rng:NextNumber(20, 50), 0), 1.8, C.pink)
		return low
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- hand net with caught bubbles, leans on its pole
		local lean = at * U.tilt(0, 0, -16)
		local pole = Kit.part(model, "Pole", "Upright", v3(0.55, 6, 0.55), lean * CFrame.new(0, 2.7, 0), C.bark)
		local mouth = lean * CFrame.new(0, 6.6, 0)
		U.hoop(model, "Hoop", 4, 0.55, 0.55, mouth * U.tilt(74, 0, 0), C.coral)
		Kit.part(model, "Bag", "Egg", v3(3.5, 3.5, 4.4), mouth * CFrame.new(0, -0.6, 1.3), C.cream, { transparency = 0.55 })
		for _ = 1, 4 do
			local wide = rng:NextNumber(0.9, 1.7)
			local spot = mouth * CFrame.new(rng:NextNumber(-0.8, 0.8), rng:NextNumber(-1.2, 0.6), rng:NextNumber(0.4, 2.2))
			Kit.part(model, "Bubble", "Ball", Vector3.one * wide, spot, C.water, BUBBLE)
		end
		return pole
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart
		local barrel = Kit.part(model, "Barrel", "Upright", v3(2.6, 3.6, 2.6), at * CFrame.new(0, 1.8, 0), C.lilac, SOLID)
		Kit.part(model, "Belly", "Egg", v3(3.2, 4.2, 3.2), at * CFrame.new(0, 1.8, 0), C.lilac)
		for _, y in { 0.9, 2.7 } do
			Kit.part(model, "Band", "Upright", v3(3.15, 0.4, 3.15), at * CFrame.new(0, y, 0), C.cream)
		end
		for index = 1, 3 do -- a coil of rope beside it
			U.hoop(model, "Coil", 2.9 - index * 0.25, 0.6, 0.45, at * CFrame.new(3 + rng:NextNumber(-0.1, 0.1), index * 0.4 - 0.15, 0.6), if index == 2 then C.white else C.sandEdge)
		end
		return barrel
	end,
})

-- Beach ----------------------------------------------------------------------

Props.beach = family("Beach", {
	function(model: Model, at: CFrame, rng: Random): BasePart -- umbrella
		local color = candy(rng)
		local lean = at * U.tilt(0, 0, -9)
		local pole = Kit.part(model, "Pole", "Upright", v3(0.55, 7.8, 0.55), lean * CFrame.new(0, 3.6, 0), C.cream)
		U.dome(model, "Canopy", v3(9, 2.6, 9), lean * CFrame.new(0, 6.4, 0), color)
		for index = 1, 10 do
			Kit.part(model, "Flap", "Egg", v3(3, 1.4, 1.2), U.around(lean, index * 36, 4.25, 6.3), if index % 2 == 0 then color else C.white)
		end
		Kit.part(model, "Tip", "Ball", Vector3.one * 1.1, lean * CFrame.new(0, 9.2, 0), C.white)
		return pole
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- towel, pillow, ball
		local color = candy(rng)
		local towel = Kit.part(model, "Towel", "Block", v3(4, 0.25, 7), at * CFrame.new(0, 0.14, 0), C.white)
		for index = -1, 1 do
			Kit.part(model, "Stripe", "Block", v3(4.1, 0.25, 1.1), at * CFrame.new(0, 0.2, index * 2.2), color)
		end
		Kit.part(model, "Pillow", "Egg", v3(3, 1, 1.6), at * CFrame.new(0, 0.6, 2.7), Kit.mix(color, C.white, 0.5))
		Kit.part(model, "BeachBall", "Ball", Vector3.one * 2.2, at * CFrame.new(3.6, 1.1, -1.6), C.white)
		Kit.part(model, "BallBand", "Upright", v3(2.26, 0.7, 2.26), at * CFrame.new(3.6, 1.1, -1.6) * U.tilt(20, 0, 28), C.coral)
		return towel
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- deck chair, fat like a toy
		local color = candy(rng)
		local seat = Kit.part(model, "Seat", "Block", v3(3.4, 0.6, 3.6), at * CFrame.new(0, 1.5, -0.6) * U.tilt(8, 0, 0), color, SOLID)
		Kit.part(model, "Back", "Block", v3(3.4, 0.6, 4.4), at * CFrame.new(0, 2.9, 2.6) * U.tilt(-52, 0, 0), color)
		Kit.part(model, "BackStripe", "Block", v3(1.1, 0.7, 4.45), at * CFrame.new(0, 2.9, 2.6) * U.tilt(-52, 0, 0), C.white)
		Kit.part(model, "SeatStripe", "Block", v3(1.1, 0.7, 3.65), at * CFrame.new(0, 1.5, -0.6) * U.tilt(8, 0, 0), C.white)
		Kit.part(model, "Pillow", "Side", v3(3, 1.1, 1.1), at * CFrame.new(0, 4.7, 3.3), C.cream)
		for _, side in { -1, 1 } do
			U.rod(model, "LegFront", (at * CFrame.new(side * 1.8, 0, -2.2)).Position, (at * CFrame.new(side * 1.8, 3.1, 2.6)).Position, 0.55, C.bark)
			U.rod(model, "LegBack", (at * CFrame.new(side * 1.8, 0, 2.8)).Position, (at * CFrame.new(side * 1.8, 2.4, -1.2)).Position, 0.55, C.bark)
		end
		return seat
	end,
})

-- Sandcastles ----------------------------------------------------------------

local function sandTower(model: Model, at: CFrame, wide: number, tall: number, cone: Color3?): Part
	local tower = Kit.part(model, "Tower", "Upright", v3(wide, tall, wide), at * CFrame.new(0, tall / 2, 0), C.sand)
	Kit.part(model, "Crown", "Upright", v3(wide * 1.25, tall * 0.2, wide * 1.25), at * CFrame.new(0, tall, 0), C.sandEdge)
	Kit.part(model, "Cone", "Egg", v3(wide * 1.05, wide * 1.7, wide * 1.05), at * CFrame.new(0, tall * 1.08, 0), cone or C.sand)
	return tower
end

Props.sandcastle = family("Sandcastle", {
	function(model: Model, at: CFrame, rng: Random): BasePart
		local main = sandTower(model, at * CFrame.new(0, 0, 0.6), 2.2, 3.6, C.pink)
		sandTower(model, at * CFrame.new(-2, 0, -0.4), 1.6, 2.2, nil)
		sandTower(model, at * CFrame.new(2, 0, -0.2), 1.6, 2.7, nil)
		Kit.part(model, "Wall", "Block", v3(4, 1.3, 0.9), at * CFrame.new(0, 0.6, -0.5), C.sand)
		Kit.part(model, "Gate", "Front", v3(1.1, 1.1, 1.1), at * CFrame.new(0, 0.5, -0.55), C.bark)
		Kit.part(model, "Heap", "Egg", v3(7.4, 1.1, 4.8), at, C.sandEdge)
		Kit.part(model, "Pennant", "Egg", v3(1.3, 0.8, 0.3), at * CFrame.new(0.7, 6.2 + rng:NextNumber(-0.1, 0.1), 0.6), C.coral)
		Kit.part(model, "PennantPole", "Upright", v3(0.25, 1.6, 0.25), at * CFrame.new(0, 6, 0.6), C.cream)
		return main
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- cake: three rounds, shells on it, a moat
		local first = Kit.part(model, "LayerLow", "Upright", v3(5, 1.5, 5), at * CFrame.new(0, 0.75, 0), C.sand)
		Kit.part(model, "LayerMiddle", "Upright", v3(3.5, 1.4, 3.5), at * CFrame.new(0, 2.1, 0), C.sandEdge)
		Kit.part(model, "LayerTop", "Upright", v3(2, 1.2, 2), at * CFrame.new(0, 3.3, 0), C.sand)
		Kit.part(model, "Cherry", "Ball", Vector3.one * 1.2, at * CFrame.new(0, 4.3, 0), C.raspberry)
		for index = 1, 5 do
			Kit.part(model, "Pearl", "Ball", Vector3.one * 0.7, U.around(at, index * 72 + rng:NextNumber(0, 20), 2.1, 1.65), if index % 2 == 0 then C.pink else C.pearl)
		end
		U.hoop(model, "Moat", 7.6, 0.9, 0.24, at * CFrame.new(0, 0.12, 0), C.water)
		return first
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart -- bucket and what fell out of it
		local color = candy(rng)
		local heap = Kit.part(model, "Heap", "Egg", v3(4.4, 3, 4), at * CFrame.new(-0.8, 0.2, 0), C.sand)
		local bucket = at * CFrame.new(1.8, 1, -0.6) * U.tilt(0, 24, -72)
		Kit.part(model, "Bucket", "Upright", v3(2, 2, 2), bucket, color)
		Kit.part(model, "BucketRim", "Upright", v3(2.4, 0.4, 2.4), bucket * CFrame.new(0, 1, 0), C.white)
		U.rod(model, "Shovel", (at * CFrame.new(-1.6, 1, 0)).Position, (at * CFrame.new(-2.7, 3.4, 0.6)).Position, 0.35, C.lilac)
		Kit.part(model, "ShovelGrip", "Side", v3(1.2, 0.5, 0.5), at * CFrame.new(-2.7, 3.4, 0.6), C.lilac)
		return heap
	end,
})

-- Driftwood ------------------------------------------------------------------

Props.driftwood = family("Driftwood", {
	function(model: Model, at: CFrame, rng: Random): BasePart
		local pale = Kit.mix(C.bark, C.cream, 0.5)
		local log = Kit.part(model, "Log", "Side", v3(7.6, 1.8, 1.8), at * CFrame.new(0, 0.9, 0) * U.tilt(0, 0, rng:NextNumber(-3, 3)), pale, SOLID)
		for _, side in { -1, 1 } do
			Kit.part(model, "End", "Egg", v3(1, 1.9, 1.9), log.CFrame * CFrame.new(side * 3.8, 0, 0), C.peach)
		end
		U.rod(model, "Stub", (at * CFrame.new(1.6, 1.2, 0)).Position, (at * CFrame.new(2.6, 3, 0.5)).Position, 0.8, pale)
		Kit.part(model, "StubLeaf", "Egg", v3(1.4, 0.8, 1.1), at * CFrame.new(2.8, 3.2, 0.5), C.field)
		return log
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart
		local pale = Kit.mix(C.bark, C.pearl, 0.55)
		local turn = at * U.tilt(0, rng:NextNumber(0, 60), 0)
		local a = U.rod(model, "Branch", (turn * CFrame.new(-3, 0.3, 0)).Position, (turn * CFrame.new(3, 1.6, 0.4)).Position, 1, pale)
		U.rod(model, "Branch", (turn * CFrame.new(-0.6, 0.3, -2.6)).Position, (turn * CFrame.new(1, 1.9, 2.4)).Position, 0.8, Kit.mix(pale, C.bark, 0.25))
		U.rod(model, "Twig", (turn * CFrame.new(1.2, 1.2, 0.2)).Position, (turn * CFrame.new(2.4, 3.2, -0.8)).Position, 0.55, pale)
		return a
	end,
	function(model: Model, at: CFrame, _rng: Random): BasePart -- root like a bow
		local pale = Kit.mix(C.bark, C.cream, 0.4)
		local spots = { v3(-3.4, -0.4, 0), v3(-2.8, 2.4, 0.3), v3(-0.8, 4.4, 0.2), v3(1.6, 4, -0.2), v3(3, 2, -0.3), v3(3.4, -0.4, 0) }
		local first: Part? = nil
		for index = 1, #spots - 1 do
			local thick = 1.7 - index * 0.16
			local a, b = (at * CFrame.new(spots[index])).Position, (at * CFrame.new(spots[index + 1])).Position
			local part = U.rod(model, "Root", a, b, thick, pale)
			first = first or part
			if index > 1 then
				Kit.part(model, "Knee", "Ball", Vector3.one * thick * 1.08, CFrame.new(a), pale)
			end
		end
		return first :: Part
	end,
})

-- Pebbles --------------------------------------------------------------------

local STONES = { C.stone, C.pearl, C.lilac, C.sandEdge }
Props.pebbles = family("Pebbles", {
	function(model: Model, at: CFrame, rng: Random): BasePart -- cairn
		local first: Part? = nil
		local y = 0
		for index = 1, 5 do
			local wide = 3.2 - index * 0.45
			local tall = 1.5 - index * 0.12
			local part = Kit.part(model, "Pebble", "Egg", v3(wide, tall, wide * 0.88), at * CFrame.new(rng:NextNumber(-0.2, 0.2), y + tall * 0.42, rng:NextNumber(-0.2, 0.2)), STONES[(index - 1) % #STONES + 1])
			y += tall * 0.8
			first = first or part
		end
		return first :: Part
	end,
	function(model: Model, at: CFrame, rng: Random): BasePart
		local first: Part? = nil
		for index = 1, 6 do
			local wide = rng:NextNumber(0.8, 2)
			local part = Kit.part(model, "Pebble", "Egg", v3(wide, wide * 0.6, wide * 0.85), U.around(at, index * 60, rng:NextNumber(0.6, 2.2), wide * 0.18), STONES[index % #STONES + 1])
			first = first or part
		end
		return first :: Part
	end,
	function(model: Model, at: CFrame, _rng: Random): BasePart -- ring of stones around three round ones
		local first: Part? = nil
		for index = 1, 8 do
			local part = Kit.part(model, "Pebble", "Egg", v3(1.5, 1, 1.1), U.around(at, index * 45, 1.6, 0.25), STONES[index % 2 + 1])
			first = first or part
		end
		for index = 1, 3 do
			local egg = Kit.part(model, "RoundStone", "Egg", v3(0.95, 1.2, 0.95), U.around(at, index * 120, 0.55, 0.6), C.pink)
			Kit.glowsAtNight(egg, C.pink)
		end
		return first :: Part
	end,
})

-- Life rings -----------------------------------------------------------------

-- `at` is the middle of the lying ring. 8 parts.
local function marshmallowRing(model: Model, at: CFrame, wide: number, color: Color3): Part
	local thick = wide * 0.24
	local radius = (wide - thick) / 2
	local first: Part? = nil
	for index = 1, 8 do
		local size = v3(2 * math.pi * radius / 8 * 1.34, thick, thick)
		local part = Kit.part(model, "Ring", "Egg", size, U.around(at, index * 45, radius, 0), if index % 2 == 0 then color else C.white)
		first = first or part
	end
	return first :: Part
end

Props.lifeRing = family("LifeRing", {
	function(model: Model, at: CFrame, rng: Random): BasePart
		local ring = marshmallowRing(model, at * CFrame.new(0, 0.25, 0), 5, candy(rng))
		U.motion(model, { Bob = 0.25 })
		return ring
	end,
	function(model: Model, at: CFrame, _rng: Random): BasePart
		local post = Kit.part(model, "Post", "Upright", v3(0.9, 6.4, 0.9), at * CFrame.new(0, 3, 0), C.cream, SOLID)
		Kit.part(model, "Knob", "Ball", Vector3.one * 1.5, at * CFrame.new(0, 6.4, 0), C.coral)
		Kit.part(model, "Hook", "Front", v3(0.6, 0.6, 1.8), at * CFrame.new(0, 5.2, -0.8), C.bark)
		marshmallowRing(model, at * CFrame.new(0, 3.9, -0.95) * U.tilt(90, 0, 0), 3.4, C.coral)
		return post
	end,
	function(model: Model, at: CFrame, _rng: Random): BasePart -- plain fat rings, one part each, plus one on top
		local first: BasePart? = nil
		for index = 1, 3 do
			local ring = U.hoop(model, "FlatRing", 4.4 - index * 0.1, 1.2, 0.9, at * CFrame.new((index % 2) * 0.3, index * 0.86 - 0.4, 0), ({ C.lilac, C.white, C.coral })[index])
			first = first or ring
		end
		marshmallowRing(model, at * CFrame.new(0.2, 3, 0.1) * U.tilt(7, 20, 0), 4, C.pink)
		return first :: BasePart
	end,
})

-- Name -> builder and number of variants, for the gallery and for choosing at random.
Props.FAMILIES = {
	{ name = "boat", variants = 3 }, { name = "buoy", variants = 3 }, { name = "shell", variants = 4 },
	{ name = "sugarCoral", variants = 4 }, { name = "reeds", variants = 3 }, { name = "lilyPad", variants = 4 },
	{ name = "cargo", variants = 3 }, { name = "beach", variants = 3 }, { name = "sandcastle", variants = 3 },
	{ name = "driftwood", variants = 3 }, { name = "pebbles", variants = 3 }, { name = "lifeRing", variants = 3 },
}

return Props
