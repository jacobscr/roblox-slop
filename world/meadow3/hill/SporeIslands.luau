--!strict
-- Mushroom Hill, set piece "Floating Spore Islands".
--
--   size   top d   grass thick   rock depth   things on top                                   parts
--   S      16      2             13           2 mushrooms                                     50
--   M      26      2.4           20           umbrella-like classic, table, cluster           68
--   L      40      3             29           house-sized bell, 4 mushrooms, pond, crystals    104
-- The rock is a turnip: four lumps that shrink and wander to one side, so that the tip does not hang under the middle.
-- Light grass, a fringe of drops over the edge, roots and crystals below: most people see an island from underneath.
--
-- Pivot: middle of the top, y = the walking surface. Example M: grass edge at r 13.6, tip of the rock at y -23.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Shapes = require(script.Parent.Shapes)
local Mushrooms = require(script.Parent.Mushrooms)

local v3 = Vector3.new
local mix = Kit.mix
local P = Shapes.PALETTE

export type IslandSize = "S" | "M" | "L"
export type Options = {
	size: IslandSize?,
	seed: (number | Random)?,
	tone: string?, -- colour of the leading mushroom
	mooring: number?, -- degrees of the mooring ring, default 0 (front)
	bob: number?, -- studs, default S 0.5, M 0.35, L 0.2
}
type Row = { d: number, grass: number, depth: number, fringe: number, roots: number, crystals: number, lumps: number, bob: number }

local SporeIslands = {}

local ROWS: { [string]: Row } = {
	S = { d = 16, grass = 2, depth = 13, fringe = 9, roots = 3, crystals = 2, lumps = 2, bob = 0.5 },
	M = { d = 26, grass = 2.4, depth = 20, fringe = 13, roots = 4, crystals = 3, lumps = 4, bob = 0.35 },
	L = { d = 40, grass = 3, depth = 29, fringe = 18, roots = 6, crystals = 5, lumps = 6, bob = 0.2 },
}

type Growth = { species: string, degrees: number, reach: number, height: number, tone: string }
local GROWTH: { [string]: { Growth } } = {
	S = {
		{ species = "classic", degrees = 150, reach = 0.42, height = 9, tone = "coral" },
		{ species = "cluster", degrees = 250, reach = 0.55, height = 3, tone = "lilac" },
	},
	M = {
		{ species = "classic", degrees = 170, reach = 0.42, height = 15, tone = "lilac" },
		{ species = "table", degrees = 290, reach = 0.5, height = 3, tone = "coral" },
		{ species = "cluster", degrees = 60, reach = 0.68, height = 4, tone = "pink" },
	},
	L = {
		{ species = "bell", degrees = 185, reach = 0.36, height = 21, tone = "raspberry" },
		{ species = "classic", degrees = 128, reach = 0.6, height = 11, tone = "lilac" },
		{ species = "veil", degrees = 238, reach = 0.62, height = 9, tone = "coral" },
		{ species = "table", degrees = 318, reach = 0.5, height = 3, tone = "teal" },
		{ species = "cluster", degrees = 40, reach = 0.74, height = 4.5, tone = "pink" },
	},
}

function SporeIslands.build(parent: Instance, at: CFrame, options: Options?): Model
	local chosen: Options = options or {}
	local size: IslandSize = chosen.size or "M"
	local row = ROWS[size]
	local rng = Shapes.rng(chosen.seed)
	local d, r = row.d, row.d / 2
	local model = Kit.model(parent, "SporeIsland_" .. size)

	-- Top: a flat disc to walk on, a cushion of grass under it that is wider and round at the edge.
	local top = Kit.part(model, "Top", "Upright", v3(d * 0.94, row.grass, d * 0.94), at * CFrame.new(0, -row.grass / 2, 0), P.grass, Shapes.SOLID)
	Shapes.ground(top)
	Kit.part(model, "Turf", "Egg", v3(d * 1.05, row.grass * 2.3, d * 1.05), at * CFrame.new(0, -row.grass * 1.05, 0), P.grass)
	Kit.part(model, "Soil", "Egg", v3(d * 0.98, row.grass * 3.2, d * 0.98), at * CFrame.new(0, -row.grass * 1.7, 0), P.forest)
	for index = 1, row.fringe do
		local long = (if index % 3 == 0 then 1.5 elseif index % 3 == 1 then 0.85 else 1.15) * row.grass * 1.5
		local wide = math.pi * d / row.fringe * 1.12
		local drop = Shapes.around(at, index * 360 / row.fringe, r * 0.95, -row.grass * 0.75 - long * 0.3) * CFrame.Angles(math.rad(10), 0, 0)
		Kit.part(model, string.format("Fringe_%02d", index), "Egg", v3(wide, long, d * 0.09 + 0.6), drop, if index % 2 == 0 then P.grass else mix(P.grass, P.forest, 0.55))
	end

	-- Rock: lumps along a line that bends to the side.
	local drift = Shapes.around(CFrame.identity, rng:NextNumber(0, 360), 1).Position
	-- y and h are shares of the depth. No lump may reach above the grass: y - h / 2 stays above -0.05.
	local layers = { { y = 0.19, w = 0.88, h = 0.44 }, { y = 0.34, w = 0.68, h = 0.66 }, { y = 0.5, w = 0.46, h = 0.74 }, { y = 0.74, w = 0.25, h = 0.62 } }
	for index, layer in layers do
		local bend = drift * d * 0.12 * (index - 1) * (index - 1) / 6
		local tone = if index % 2 == 1 then Shapes.ROCK else mix(Shapes.ROCK, Shapes.ROCK_DARK, 0.5)
		Kit.part(model, `Rock_0{index}`, "Egg", v3(layer.w * d, layer.h * row.depth, layer.w * d * 0.94), at * CFrame.new(bend + v3(0, -row.grass - layer.y * row.depth, 0)), tone)
	end
	for index = 1, row.lumps do
		local level = 0.2 + 0.16 * (index % 3)
		local lump = Shapes.around(at, index * 137.5 + 30, d * (0.4 - level * 0.42), -row.grass - level * row.depth)
		Kit.part(model, `Lump_0{index}`, "Egg", v3(0.3, 0.26, 0.24) * d, lump, if index % 2 == 0 then Shapes.ROCK_LIGHT else Shapes.ROCK_DARK)
	end
	-- Something to land on when you miss the edge from the side would be unfair, so the rock itself is not solid.

	-- Roots: carrots that hang out of the soil, each with a glowing drop. Long and short in turn.
	for index = 1, row.roots do
		local long = row.depth * (if index % 2 == 0 then 0.74 else 0.5) * rng:NextNumber(0.9, 1.1)
		local wide = 0.035 * d + 0.4
		local root = Shapes.around(at, index * 360 / row.roots + 25, d * 0.36, -row.grass - row.depth * 0.12) * CFrame.Angles(math.rad(-7), 0, 0)
		Kit.part(model, `Root_0{index}`, "Egg", v3(wide, long * 1.2, wide), root * CFrame.new(0, -long * 0.45, 0), if index % 2 == 0 then P.bark else mix(P.bark, P.sand, 0.3))
		Kit.part(model, `RootDrop_0{index}`, "Ball", Vector3.one * (0.025 * d + 0.5), root * CFrame.new(0, -long * 1.03, 0), Shapes.GLOW, Shapes.NEON)
	end
	for index = 1, row.crystals do
		local level = 0.42 + 0.1 * (index % 3)
		local frame = Shapes.around(at, index * 360 / row.crystals + 70, d * (0.3 - level * 0.24), -row.grass - level * row.depth) * CFrame.Angles(math.rad(-(180 - 38)), 0, 0)
		local color = if index % 2 == 0 then P.berry else Shapes.CRYSTAL
		if index == 1 then
			Shapes.glowCrystal(model, "Crystal_01", frame, 0.075 * d + 0.4, 0.26 * d + 1, color)
		else
			Shapes.crystal(model, `Crystal_0{index}`, frame, 0.06 * d + 0.3, 0.19 * d + 0.8, color, Shapes.GLASS)
		end
	end

	-- On top: the leading mushroom off centre, the rest lower.
	for index, item in GROWTH[size] do
		local place = Shapes.around(at, item.degrees, item.reach * r)
		Mushrooms.build(model, place, {
			species = item.species,
			height = item.height * rng:NextNumber(0.94, 1.06),
			tone = if index == 1 and chosen.tone then chosen.tone else item.tone,
			seed = rng,
			lean = if item.species == "table" then 0 else 5,
		})
	end
	if size == "L" then
		Kit.part(model, "Pond", "Egg", v3(11, 0.5, 8), Shapes.around(at, 80, 9, 0.05), P.water, { transparency = 0.15, reflectance = 0.08 })
		Kit.part(model, "PondGlow", "Egg", v3(6, 0.4, 4), Shapes.around(at, 80, 9, 0.16), Shapes.GLOW, { material = Enum.Material.Neon, transparency = 0.6 })
	end

	-- Mooring: a tongue of planks over the edge, a gold ring to dock at. A lift or a zip line ends on LiftTop.
	local dock = Shapes.around(at, chosen.mooring or 0, r)
	local lift = Kit.part(model, "LiftTop", "Upright", v3(6.4, 0.8, 6.4), dock * CFrame.new(0, -0.36, -1.6), P.cream, Shapes.SOLID)
	Kit.part(model, "LiftLip", "Egg", v3(7.4, 1.8, 7.4), dock * CFrame.new(0, -0.95, -1.6), Kit.GOLD)
	Kit.part(model, "MooringPost", "Egg", v3(1.5, 7.4, 1.5), dock * CFrame.new(4.2, 1.4, 0.6), P.cream)
	Shapes.hoop(model, "MooringRing", 3.4, 2.1, 0.7, dock * CFrame.new(4.2, 5.4, 0.6) * CFrame.Angles(math.rad(90), 0, 0), Kit.GOLD)

	Shapes.moves(model, "Bob", chosen.bob or row.bob, 5 + rng:NextNumber(0, 2))
	return Shapes.finish(model, top, at)
end

-- One stepping spore: a fluffy ball with a flat hat. Surface at the pivot, 5 across. 4 parts.
function SporeIslands.spore(parent: Instance, at: CFrame, options: { diameter: number?, color: Color3?, seed: (number | Random)? }?): Model
	local chosen: { diameter: number?, color: Color3?, seed: (number | Random)? } = options or {}
	local d = chosen.diameter or 5
	local color = chosen.color or P.pink
	local model = Kit.model(parent, "SteppingSpore")
	local top = Kit.part(model, "Top", "Upright", v3(d * 0.9, 0.6, d * 0.9), at * CFrame.new(0, -0.3, 0), mix(color, P.white, 0.55), Shapes.SOLID)
	Kit.part(model, "Puff", "Egg", v3(d * 1.12, d * 0.62, d * 1.12), at * CFrame.new(0, -d * 0.24, 0), color)
	Kit.part(model, "Heart", "Ball", Vector3.one * d * 0.36, at * CFrame.new(0, -d * 0.55, 0), Shapes.GLOW, Shapes.NEON)
	Shapes.tube(model, "Tail", { at * v3(0, -d * 0.6, 0), at * v3(d * 0.12, -d * 1.2, 0) }, 0.3, mix(color, P.white, 0.4))
	return Shapes.finish(model, top, at)
end

-- Stepping spores between two edges. Both ends are the last points one can stand on; gaps are at most 4 studs wide and
-- 2.6 high. Not bobbing by default: players do not ride along with parts that a client moves.
function SporeIslands.chain(parent: Instance, from: Vector3, to: Vector3, seed: (number | Random)?): Model
	local rng = Shapes.rng(seed)
	local model = Kit.model(parent, "SporeChain")
	local flat = v3(to.X - from.X, 0, to.Z - from.Z)
	local side = if flat.Magnitude > 0.1 then flat.Unit:Cross(Vector3.yAxis) else Vector3.xAxis
	local count = math.max(math.ceil(flat.Magnitude / 8.4) - 1, math.ceil(math.abs(to.Y - from.Y) / 2.6) - 1, 1)
	assert(flat.Magnitude / (count + 1) > 3.5, "a spore chain this steep needs a lift")
	local colors = { P.pink, P.lilac, P.sand, P.coral }
	local first: BasePart? = nil
	for index = 1, count do
		local swing = side * math.sin(index * 1.9) * math.min(1.6, flat.Magnitude / (count + 1) * 0.2)
		local place = from:Lerp(to, index / (count + 1)) + swing
		local spore = SporeIslands.spore(model, CFrame.new(place) * CFrame.Angles(0, rng:NextNumber(0, 6), 0), { diameter = 5 + index % 2 * 0.8, color = colors[index % #colors + 1], seed = rng })
		spore.Name = string.format("Spore_%02d", index)
		first = first or spore.PrimaryPart
	end
	return Shapes.finish(model, first :: BasePart, CFrame.new(from))
end

return table.freeze(SporeIslands)
