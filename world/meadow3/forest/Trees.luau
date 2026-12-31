--!strict
-- Medium pompom trees in four silhouettes, and saplings. Every kind has three drawn variants plus size and colour noise.
--
--   kind      height   crown wide   trunk   parts near   parts far
--   round     17-21    14-17        2.8     10-11        3
--   tall      25-31    10-12        2.6     9-10         4
--   twin      20-24    19-22        3.2     10           5
--   weeping   18-22    17-20        3       14           4
--   sapling   4-7      3-4          0.7     3-4          2
--
-- Example, round variant 1 at scale 1: the trunk ends at (0.6, 9.5, 0), the big ball (d 11) sits at y 12.6, so it
-- starts at 7.1 and swallows the end of the trunk by 2.4 studs. The top puff (d 6.4, y 17.4) makes a height of 20.6.

local Shape = require(script.Parent.Shape)
local Kit = Shape.Kit
local SOLID = Shape.SOLID
local v3 = Vector3.new

type Puff = Shape.Puff
type Design = {
	trunk: { Vector3 }, -- bends of the trunk, from the ground up
	thick: number,
	arms: { { from: Vector3, to: Vector3, d: number } }?,
	puffs: { Puff }, -- the first `far` of them carry the silhouette from afar
	far: number,
	strands: { radius: number, y: number, long: number, count: number }?,
}
export type Kind = "round" | "tall" | "twin" | "weeping"
export type Opts = {
	name: string?,
	kind: Kind?,
	variant: number?, -- 1 to 3
	scale: number?,
	palette: Shape.TreePalette?,
	far: boolean?, -- few parts, for trees more than about 120 studs away
	seed: number?,
	rng: Random?,
}

local function p(d: number, x: number, y: number, z: number, tone: Shape.Tone): Puff
	return { d = d, x = x, y = y, z = z, tone = tone }
end

local DESIGNS: { [Kind]: { Design } } = {
	round = {
		{
			trunk = { v3(0, -1.5, 0), v3(-0.5, 4.5, 0.2), v3(0.6, 9.5, 0) },
			thick = 2.8,
			puffs = {
				p(11, 0.5, 12.6, 0, "crown"), p(8, -4.4, 11, 1.2, "crownDark"), p(7.4, 4.8, 11, -1.6, "crownDark"), p(7, 0.6, 10.4, 4.6, "crownDark"),
				p(6.6, -1.2, 11.6, -4.6, "crown"), p(6.4, 1.6, 17.4, 0.4, "crownLight"), p(4.6, -3.2, 16, -1.8, "crownLight"),
			},
			far = 2,
		},
		{
			trunk = { v3(0, -1.5, 0), v3(0.8, 4, 0), v3(-0.4, 8, 0.4) },
			thick = 3,
			arms = { { from = v3(0.6, 5, 0), to = v3(5, 8.4, 1.4), d = 1.5 } },
			puffs = {
				p(10.6, -1.6, 11, 0, "crown"), p(7, 5.8, 10, 1.6, "crownDark"), p(7.6, -5, 9.6, -1.4, "crownDark"), p(6.6, -0.8, 9.6, 4.6, "crownDark"),
				p(6, 2.4, 13.6, -2.4, "crown"), p(5.6, -2.8, 15, 0.6, "crownLight"), p(3.6, 6.4, 13, 0.8, "crownLight"),
			},
			far = 2,
		},
		{
			trunk = { v3(0, -1.5, 0), v3(-0.3, 5, -0.5), v3(0, 10, 0) },
			thick = 2.6,
			puffs = {
				p(12, 0, 13.4, 0, "crown"), p(6.4, 4.6, 9.8, 2.2, "crownDark"), p(6.6, -4.2, 10, 2.6, "crownDark"), p(6.2, 0.4, 9.6, -4.4, "crownDark"),
				p(5.4, -4.4, 16.6, -1.8, "crownLight"), p(6, 2.6, 18, 0.8, "crownLight"), p(4, 5.8, 14.8, -2.6, "crown"),
			},
			far = 2,
		},
	},
	tall = { -- stacked pompoms, each a little beside the one below
		{
			trunk = { v3(0, -1.5, 0), v3(0.6, 8, 0), v3(-0.4, 20, 0) },
			thick = 2.6,
			puffs = {
				p(10.4, 0.4, 11.6, 0, "crownDark"), p(8.4, -0.8, 18.2, 0.3, "crown"), p(6.2, 0.6, 23.8, -0.2, "crownLight"),
				p(5, 4.4, 9.6, 1.6, "crownDark"), p(4.6, -4.2, 10.4, -1.6, "crown"), p(4, 3, 16.4, -2, "crown"), p(3.2, 0.2, 27.4, 0, "crownLight"),
			},
			far = 3,
		},
		{
			trunk = { v3(0, -1.5, 0), v3(-0.8, 9, 0.3), v3(0.6, 22, 0) },
			thick = 2.5,
			arms = { { from = v3(-0.7, 7.4, 0.2), to = v3(-4.8, 10.2, 0.8), d = 1.3 } },
			puffs = {
				p(9.4, 0.8, 14.8, 0, "crown"), p(7.6, 0.2, 21.2, 0.6, "crown"), p(5.8, 1.2, 26.4, 0, "crownLight"),
				p(5.4, -5.6, 11.6, 1, "crownDark"), p(5, 4, 12.6, -2, "crownDark"), p(3.6, -3, 19.4, -1.4, "crownLight"),
			},
			far = 3,
		},
		{
			trunk = { v3(0, -1.5, 0), v3(0.4, 6, -0.4), v3(0, 17, 0) },
			thick = 2.8,
			puffs = {
				p(11, 0, 10.4, 0, "crownDark"), p(8, 1.2, 17, 0, "crown"), p(5.4, 0, 22, 0.4, "crownLight"),
				p(5.6, -4, 8.6, 2.4, "crown"), p(5, 3.8, 8.8, -2.8, "crownDark"), p(4, -2.8, 15.4, 1.4, "crownLight"),
			},
			far = 3,
		},
	},
	twin = { -- a fork with a large and a small crown
		{
			trunk = { v3(0, -1.5, 0), v3(0, 6.5, 0) },
			thick = 3.4,
			arms = { { from = v3(0, 5.4, 0), to = v3(-4.8, 12.4, 0.6), d = 2.3 }, { from = v3(0, 5.4, 0), to = v3(4.6, 9.6, -0.8), d = 2 } },
			puffs = {
				p(10.4, -5.2, 15, 0.6, "crown"), p(8, 5.8, 11.4, -0.8, "crownDark"),
				p(6.4, -8.4, 12.6, 1.8, "crownDark"), p(6, -2.8, 12.2, -1.6, "crownDark"), p(5.6, -4.2, 19.4, -0.4, "crownLight"), p(4.6, 7.4, 14.6, -0.4, "crown"),
			},
			far = 2,
		},
		{
			trunk = { v3(0, -1.5, 0), v3(0.3, 5, 0) },
			thick = 3.2,
			arms = { { from = v3(0.2, 4, 0), to = v3(-4.2, 10, -1), d = 2 }, { from = v3(0.2, 4, 0), to = v3(4.2, 13, 1), d = 2.2 } },
			puffs = {
				p(9.8, 4.8, 15.8, 1.2, "crown"), p(8.6, -5, 11.6, -1.2, "crown"),
				p(5.8, 7.6, 12.6, 2.4, "crownDark"), p(5.4, -8, 9.6, -0.4, "crownDark"), p(5.4, 3.6, 20, 0.6, "crownLight"), p(4.4, -4.4, 15.6, -1, "crownLight"),
			},
			far = 2,
		},
		{
			trunk = { v3(0, -1.5, 0), v3(-0.4, 8, 0) },
			thick = 3,
			arms = { { from = v3(-0.4, 6.6, 0), to = v3(-4.4, 11.4, 1.6), d = 1.9 }, { from = v3(-0.4, 6.6, 0), to = v3(4.4, 13, -1), d = 2.1 } },
			puffs = {
				p(9, -5, 13.4, 1.8, "crownDark"), p(10, 5, 15.6, -1.2, "crown"),
				p(5.2, -7.6, 15.6, 1, "crown"), p(6, 8.2, 13, -0.2, "crownDark"), p(5.8, 4.2, 20.2, -0.8, "crownLight"), p(3.8, -4, 17.6, 1.6, "crownLight"),
			},
			far = 2,
		},
	},
	weeping = { -- flat umbrella with long soft tassels
		{
			trunk = { v3(0, -1.5, 0), v3(1, 6, 0), v3(-0.6, 14, 0) },
			thick = 3,
			puffs = { p(11.4, -0.4, 15, 0, "crown"), p(8, 4.8, 14.4, 1.6, "crown"), p(8, -5, 14.2, -1.4, "crownDark"), p(6, 0.8, 19, 0, "crownLight") },
			far = 3,
			strands = { radius = 7.4, y = 13.6, long = 8.4, count = 7 },
		},
		{
			trunk = { v3(0, -1.5, 0), v3(-1.2, 5.5, 0.4), v3(0.4, 12.4, 0) },
			thick = 3.2,
			puffs = { p(10.4, 0.6, 13.6, 0, "crown"), p(7.6, -4.6, 13, 1.8, "crownDark"), p(8.2, 4.6, 13, -2, "crown"), p(5.6, -1, 17.4, -0.6, "crownLight") },
			far = 3,
			strands = { radius = 7, y = 12, long = 7.2, count = 7 },
		},
		{
			trunk = { v3(0, -1.5, 0), v3(0.6, 7, -0.8), v3(0, 15.6, 0.4) },
			thick = 2.8,
			puffs = { p(10, 0, 16.4, 0, "crown"), p(8.4, 3.8, 15.4, -3.4, "crownDark"), p(8, -4, 15.6, 2.8, "crown"), p(6.4, -0.6, 20, 0.6, "crownLight") },
			far = 3,
			strands = { radius = 7.2, y = 14.6, long = 9.6, count = 7 },
		},
	},
}

local Trees = {}

Trees.KINDS = { "round", "tall", "twin", "weeping" } :: { Kind }

function Trees.build(parent: Instance, at: CFrame, options: Opts?): Model
	local opts: Opts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local kind: Kind = opts.kind or "round"
	local design = DESIGNS[kind][((opts.variant or rng:NextInteger(1, 3)) - 1) % 3 + 1]
	local s = (opts.scale or 1) * rng:NextNumber(0.94, 1.08)
	local colors = opts.palette or Shape.pickPalette(rng)
	local model = Kit.model(parent, opts.name or `Pompom_{kind}`)
	local trunk, thick = design.trunk, design.thick * s

	if opts.far then
		Shape.tube(model, "Trunk", at * (trunk[1] * s), at * (trunk[#trunk] * s), thick, colors.trunk)
		if kind == "twin" then -- without the fork the crowns would float
			for index, arm in design.arms or {} do
				Shape.tube(model, `Arm_0{index}`, at * (arm.from * s), at * (arm.to * s), arm.d * s, colors.trunk)
			end
		end
		local list: { Puff } = {}
		for index = 1, design.far do
			local puff = design.puffs[index]
			table.insert(list, p(puff.d * 1.16, puff.x, puff.y, puff.z, puff.tone))
		end
		Shape.puffs(model, "Crown", at, s, list, colors)
		return Shape.finish(model, at)
	end

	for index = 1, #trunk - 1 do
		local d = thick * (1 - (index - 1) * 0.14)
		local color = if index == 1 then colors.trunk else Kit.mix(colors.trunk, colors.trunkLight, 0.5)
		local along = (trunk[index + 1] - trunk[index]).Unit * 0.35 -- a little overlap closes the bend
		Shape.tube(model, `Trunk_0{index}`, at * ((trunk[index] - along) * s), at * ((trunk[index + 1] + along) * s), d, color, SOLID)
	end
	Kit.part(model, "Foot", "Egg", v3(thick * 2.1, thick * 1.5, thick * 1.9), at * CFrame.Angles(0, rng:NextNumber(0, 6), 0), colors.trunk)
	for index, arm in design.arms or {} do
		Shape.tube(model, `Arm_0{index}`, at * (arm.from * s), at * (arm.to * s), arm.d * s, Kit.mix(colors.trunk, colors.trunkLight, 0.4))
	end
	Shape.puffs(model, "Crown", at, s, design.puffs, colors)
	local strands = design.strands
	if strands then
		local turn = rng:NextNumber(0, 50)
		for index = 1, strands.count do
			local out = Shape.direction(turn + index / strands.count * 360) * (strands.radius * rng:NextNumber(0.9, 1.05))
			local long = strands.long * rng:NextNumber(0.75, 1.1)
			local top = out + v3(0, strands.y, 0)
			local color = if index % 2 == 0 then colors.crownLight else colors.crown
			local hook = at * CFrame.new(top * s) * CFrame.Angles(math.rad(out.Z * 0.9), 0, math.rad(-out.X * 0.9))
			-- Kit's carved puff looks like an egg from the side and has a fraction of its triangles.
			local strand = Shape.carved(model, `Strand_0{index}`, "Puff", v3(2.5, long, 2.5) * s, hook * CFrame.new(0, -long * 0.42 * s, 0), color)
			strand.PivotOffset = strand.CFrame:ToObjectSpace(hook)
			Shape.sway(strand, "hang", 5, 2.8 + index % 3 * 0.4)
		end
	end
	return Shape.finish(model, at)
end

export type SaplingOpts = { name: string?, variant: number?, scale: number?, palette: Shape.TreePalette?, far: boolean?, seed: number?, rng: Random? }

-- 1 one ball on a bent stalk, 2 two balls, 3 a sprout with two big leaves.
function Trees.sapling(parent: Instance, at: CFrame, options: SaplingOpts?): Model
	local opts: SaplingOpts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local variant = ((opts.variant or rng:NextInteger(1, 3)) - 1) % 3 + 1
	local s = (opts.scale or 1) * rng:NextNumber(0.9, 1.12)
	local colors = opts.palette or Shape.pickPalette(rng)
	local model = Kit.model(parent, opts.name or "Sapling")
	local tip = ({ v3(0.7, 3.6, 0), v3(-0.4, 4.4, 0.2), v3(0.2, 3, 0) })[variant]
	Shape.tube(model, "Stalk", at * v3(0, -0.4, 0), at * (tip * s), 0.7 * s, colors.trunk)
	Shape.ball(model, "Puff_1", ({ 3.4, 2.8, 1.8 })[variant] * s, at * ((tip + v3(0, 1, 0)) * s), colors.crown)
	if not opts.far then
		if variant == 1 then
			Shape.ball(model, "Puff_2", 1.8 * s, at * ((tip + v3(-1.3, 0.3, -0.6)) * s), colors.crownDark)
		elseif variant == 2 then
			Shape.ball(model, "Puff_2", 2 * s, at * ((tip + v3(0.3, 2.9, 0)) * s), colors.crownLight)
			Shape.ball(model, "Puff_3", 1.6 * s, at * ((tip + v3(1.4, -0.6, 0.4)) * s), colors.crownDark)
		else
			for _, side in { -1, 1 } do
				local frame = at * CFrame.new((tip - v3(-side * 1.5, 0.5, 0)) * s) * CFrame.Angles(0, 0, math.rad(side * 24))
				Kit.part(model, if side < 0 then "LeafRight" else "LeafLeft", "Egg", v3(3.2, 0.5, 1.7) * s, frame, Shape.LEAF)
			end
		end
	end
	Shape.finish(model, at)
	Shape.sway(model, "plant", 4, 2.6)
	return model
end

return table.freeze(Trees)
