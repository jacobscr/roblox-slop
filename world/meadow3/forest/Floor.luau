--!strict
-- Forest floor: tufts, clover, fallen pompom fluff, twigs, small mushrooms (1 to 3 parts), and `scatter`, which spreads
-- them over an area on any ground.
--
-- Example, scatter: area 60 x 40, density 6: 60 * 40 / 400 * 6 = 36 wishes. They come from a shaken grid with cells of
-- sqrt(400 / 6) = 8.2 studs, 7 x 4 = 28 cells rounded up to 8 x 5 = 40, so no two land on each other and no hole is left.

local Shape = require(script.Parent.Shape)
local Kit = Shape.Kit
local C = Shape.C
local v3 = Vector3.new

export type Kind = "tuft" | "clover" | "fluff" | "twig" | "mushroom"
export type Area = { x1: number, x2: number, z1: number, z2: number } -- world studs
export type ScatterOpts = {
	mix: { [Kind]: number }?, -- shares; default a bit of everything, mostly tufts
	free: ((x: number, z: number, radius: number) -> boolean)?, -- false = keep clear (paths, spots, houses)
	name: string?,
}
type Builder = (parent: Instance, at: CFrame, rng: Random) -> Instance

local Floor = {}

-- 1 part.
function Floor.tuft(parent: Instance, at: CFrame, rng: Random): Instance
	local size = rng:NextNumber(0.8, 1.5)
	local part = Shape.carved(parent, "Tuft", "Tuft", v3(size, size * rng:NextNumber(0.8, 1.2), size), at, Kit.mix(Shape.LEAF, C.field, rng:NextNumber(0, 0.8)))
	part.CastShadow = false
	part.PivotOffset = part.CFrame:ToObjectSpace(at)
	Shape.sway(part, "plant", 7, 2.2)
	return part
end

-- 2 parts: three or four round leaves in one shape, on a stalk.
function Floor.clover(parent: Instance, at: CFrame, rng: Random): Instance
	local model = Kit.model(parent, "Clover")
	local size, high = rng:NextNumber(0.55, 0.95), rng:NextNumber(0.7, 1.4)
	Shape.tube(model, "Stalk", at * v3(0, -0.2, 0), at * v3(0, high, 0), 0.25, Shape.LEAF_DARK).CastShadow = false
	local tilt = CFrame.Angles(math.rad(rng:NextNumber(-14, 14)), rng:NextNumber(0, 6), math.rad(rng:NextNumber(-14, 14)))
	local leaf = Shape.carved(model, "Leaves", "FlowerHead", v3(size, 0.8, size), at * CFrame.new(0, high, 0) * tilt, if rng:NextNumber() < 0.8 then C.field else C.lilac)
	leaf.CastShadow = false
	return Shape.finish(model, at)
end

-- 2 parts: flakes that fell out of a crown.
function Floor.fluff(parent: Instance, at: CFrame, rng: Random): Instance
	local model = Kit.model(parent, "Fluff")
	local colors = Shape.pickPalette(rng)
	local d = rng:NextNumber(0.9, 1.9)
	local yaw = rng:NextNumber(0, 360)
	Shape.ball(model, "Fluff_1", d, at * v3(0, d * 0.28, 0), colors.crown).CastShadow = false
	Shape.ball(model, "Fluff_2", d * 0.6, at * (Shape.direction(yaw) * (d * 0.75) + v3(0, d * 0.15, 0)), colors.crownLight).CastShadow = false
	return Shape.finish(model, at)
end

-- 2 parts.
function Floor.twig(parent: Instance, at: CFrame, rng: Random): Instance
	local model = Kit.model(parent, "Twig")
	local frame = at * CFrame.Angles(0, rng:NextNumber(0, 6.2), 0)
	local long = rng:NextNumber(1.4, 2.6)
	Shape.tube(model, "Twig_1", frame * v3(-long, 0.15, 0), frame * v3(long, 0.35, 0), 0.4, C.bark).CastShadow = false
	Shape.tube(model, "Twig_2", frame * v3(0, 0.2, 0), frame * v3(long * 0.6, 0.8, -long * 0.5), 0.3, Shape.BARK_LIGHT).CastShadow = false
	return Shape.finish(model, at)
end

-- 2 or 3 parts; one in six glows.
function Floor.mushroom(parent: Instance, at: CFrame, rng: Random): Instance
	local model = Kit.model(parent, "SmallMushroom")
	local high, cap = rng:NextNumber(0.9, 1.9), rng:NextNumber(1.1, 1.9)
	local glow = rng:NextNumber() < 1 / 6
	Shape.tube(model, "Stem", at * v3(0, -0.2, 0), at * v3(0, high, 0), 0.45, C.cream).CastShadow = false
	local color = if glow then C.lilac elseif rng:NextNumber() < 0.5 then C.raspberry else C.coral
	Shape.carved(model, "Cap", "HalfBall", v3(cap / 2, cap * 0.45, cap / 2), at * CFrame.new(0, high - 0.1, 0), color).CastShadow = false
	if glow then
		Kit.part(model, "Gills", "Upright", v3(cap * 0.85, 0.25, cap * 0.85), at * CFrame.new(0, high - 0.16, 0), Shape.GLOW_MINT, Shape.NEON)
	end
	return Shape.finish(model, at)
end

local BUILDERS: { [Kind]: Builder } = {
	tuft = Floor.tuft,
	clover = Floor.clover,
	fluff = Floor.fluff,
	twig = Floor.twig,
	mushroom = Floor.mushroom,
}
local ORDER: { Kind } = { "tuft", "clover", "fluff", "twig", "mushroom" }
local MIX: { [Kind]: number } = { tuft = 0.46, clover = 0.2, fluff = 0.14, twig = 0.07, mushroom = 0.13 }
local PROBE = 0.8

-- Spreads cover over `area`. `density` = pieces per 20 x 20 studs. `heightAt(x, z)` gives the ground in world studs or nil.
-- Pieces follow the slope; where it is steeper than 50 degrees nothing stands. Returns the folder and the number of pieces.
function Floor.scatter(parent: Instance, area: Area, density: number, rng: Random, heightAt: Shape.HeightAt, options: ScatterOpts?): (Folder, number)
	local opts: ScatterOpts = options or {}
	local folder = Kit.folder(parent, opts.name or "ForestFloor")
	local mix = opts.mix or MIX
	local total = 0
	for _, kind in ORDER do
		total += mix[kind] or 0
	end
	if density <= 0 or total <= 0 then
		return folder, 0
	end
	local cell = math.sqrt(400 / density)
	local columns = math.max(math.ceil((area.x2 - area.x1) / cell), 1)
	local rows = math.max(math.ceil((area.z2 - area.z1) / cell), 1)
	local wide, deep = (area.x2 - area.x1) / columns, (area.z2 - area.z1) / rows
	local count = 0
	for row = 0, rows - 1 do
		for column = 0, columns - 1 do
			-- Every draw happens for every cell, so clearing one place does not change all the others.
			local x = area.x1 + (column + rng:NextNumber(0.1, 0.9)) * wide
			local z = area.z1 + (row + rng:NextNumber(0.1, 0.9)) * deep
			local pick, yaw = rng:NextNumber(0, total), rng:NextNumber(0, 2 * math.pi)
			local own = Random.new(rng:NextInteger(1, 1000000))
			if opts.free and not opts.free(x, z, 1.5) then
				continue
			end
			local y = heightAt(x, z)
			local east, south = heightAt(x + PROBE, z), heightAt(x, z + PROBE)
			if y == nil or east == nil or south == nil then
				continue
			end
			local up = v3(y - east, PROBE, y - south).Unit
			if up.Y < 0.64 then
				continue
			end
			local kind: Kind = "tuft"
			for _, candidate in ORDER do
				pick -= mix[candidate] or 0
				if pick <= 0 then
					kind = candidate
					break
				end
			end
			BUILDERS[kind](folder, Kit.alignUp(v3(x, y - 0.05, z), Vector3.yAxis:Lerp(up, 0.8), yaw), own)
			count += 1
			if count % 250 == 0 then
				task.wait()
			end
		end
	end
	return folder, count
end

return table.freeze(Floor)
