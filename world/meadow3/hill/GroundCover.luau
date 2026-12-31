--!strict
-- Mushroom Hill: what grows between everything else. One to three parts each, nothing collides, nothing casts a shadow.
--
--   kind       family   parts   size            reads as
--   tuft       grass    3       1.6 x 2.4       three fat blades
--   clover     grass    3       2.2 x 0.7       three leaves flat on the ground
--   moss       grass    1       4 x 0.5         cushion
--   curl       grass    2       1 x 2.6         young fern
--   sprouts    shroom   3       1.6 x 1.5       big hat, small hat, one stem
--   buttons    shroom   3       2.4 x 0.8       three hats without stems
--   pebbles    stone    2       2 x 0.9         two round stones
--   glowdrop   light    2       0.7 x 1.7       a drop of light on a stalk (rare)
-- Density rule of the concept: 6 things from 3 families in every 20 x 20 field.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Shapes = require(script.Parent.Shapes)

local v3 = Vector3.new
local mix = Kit.mix
local P = Shapes.PALETTE

export type Area = {
	center: Vector3, -- world; only X and Z count
	size: Vector2, -- width along X, depth along Z
	round: boolean?, -- ellipse instead of rectangle
}
-- Height of the ground at a world position, and its normal if known. nil = leave this place empty (path, water, house).
export type HeightAt = (x: number, z: number) -> (number?, Vector3?)
export type ScatterOptions = { kinds: { string }?, scaleMin: number?, scaleMax: number?, chunk: number? }

local GroundCover = {}
GroundCover.KINDS = { "tuft", "clover", "moss", "curl", "sprouts", "buttons", "pebbles", "glowdrop" }

local GRASS = { P.grass, P.forest, P.field, mix(P.grass, P.sand, 0.35) }
local HATS = { P.raspberry, P.coral, P.lilac, P.pink, P.sand }

local function piece(model: Model, name: string, shape: Kit.ShapeName, size: Vector3, at: CFrame, color: Color3, look: Shapes.Look?): Part
	local part = Kit.part(model, name, shape, size, at, color, look)
	part.CastShadow = false
	return part
end

local draw: { [string]: (Model, CFrame, number, Random) -> BasePart } = {}

function draw.tuft(model: Model, at: CFrame, s: number, rng: Random): BasePart
	local color = GRASS[rng:NextInteger(1, #GRASS)]
	local first = piece(model, "Blade_01", "Egg", v3(0.6, 3, 0.45) * s, at * CFrame.new(0, 0.9 * s, 0), color)
	for _, side in { -1, 1 } do
		local blade = at * CFrame.Angles(0, 0.5 * side, math.rad(-26 * side)) * CFrame.new(0.15 * side * s, 0.6 * s, 0)
		piece(model, if side < 0 then "Blade_02" else "Blade_03", "Egg", v3(0.55, 2.2, 0.42) * s, blade, mix(color, P.white, 0.12))
	end
	return first
end

function draw.clover(model: Model, at: CFrame, s: number, rng: Random): BasePart
	local color = GRASS[rng:NextInteger(1, 2)]
	local first: BasePart? = nil
	for index = 1, 3 do
		local leaf = Shapes.around(at, index * 120, 0.62 * s, 0.35 * s) * CFrame.Angles(math.rad(14), 0, 0)
		local part = piece(model, `Leaf_0{index}`, "Egg", v3(1.15, 0.3, 1.2) * s, leaf, if index == 2 then mix(color, P.white, 0.2) else color)
		first = first or part
	end
	return first :: BasePart
end

function draw.moss(model: Model, at: CFrame, s: number, rng: Random): BasePart
	return piece(model, "Moss", "Egg", v3(rng:NextNumber(3, 5), 1.1, rng:NextNumber(2.4, 4)) * s, at, if rng:NextInteger(1, 2) == 1 then P.forest else mix(P.grass, P.white, 0.15))
end

function draw.curl(model: Model, at: CFrame, s: number, _rng: Random): BasePart
	local stalk = piece(model, "Stalk", "Egg", v3(0.36, 3.2, 0.36) * s, at * CFrame.Angles(math.rad(-8), 0, 0) * CFrame.new(0, 0.9 * s, 0), P.forest)
	piece(model, "Curl", "Egg", v3(1.15, 1.15, 0.45) * s, at * CFrame.new(-0.45 * s, 2.3 * s, -0.3 * s), P.field)
	return stalk
end

function draw.sprouts(model: Model, at: CFrame, s: number, rng: Random): BasePart
	local color = HATS[rng:NextInteger(1, #HATS)]
	local stem = piece(model, "Stem", "Egg", v3(0.5, 1.9, 0.5) * s, at * CFrame.new(0, 0.4 * s, 0), P.cream)
	piece(model, "HatBig", "Egg", v3(1.7, 1.05, 1.7) * s, at * CFrame.new(0, 1.25 * s, 0), color)
	piece(model, "HatSmall", "Egg", v3(0.95, 0.9, 0.95) * s, at * CFrame.new(0.85 * s, 0.35 * s, -0.3 * s), mix(color, P.white, 0.3))
	return stem
end

function draw.buttons(model: Model, at: CFrame, s: number, rng: Random): BasePart
	local color = HATS[rng:NextInteger(1, #HATS)]
	local big = piece(model, "Button_01", "Egg", v3(1.6, 1.5, 1.6) * s, at * CFrame.new(0, 0.12 * s, 0), color)
	piece(model, "Button_02", "Egg", v3(1.1, 1, 1.1) * s, at * CFrame.new(-1.1 * s, 0.1 * s, 0.35 * s), color)
	piece(model, "Button_03", "Egg", v3(0.8, 0.8, 0.8) * s, at * CFrame.new(0.35 * s, 0.08 * s, -1.1 * s), mix(color, P.white, 0.35))
	return big
end

function draw.pebbles(model: Model, at: CFrame, s: number, rng: Random): BasePart
	local first = piece(model, "Pebble_01", "Egg", v3(1.7, 1.2, 1.3) * s, at * CFrame.new(0, 0.2 * s, 0), if rng:NextInteger(1, 2) == 1 then Shapes.ROCK else Shapes.ROCK_LIGHT)
	piece(model, "Pebble_02", "Egg", v3(0.95, 0.8, 0.9) * s, at * CFrame.new(1.05 * s, 0.1 * s, -0.4 * s), Shapes.ROCK_DARK)
	return first
end

function draw.glowdrop(model: Model, at: CFrame, s: number, _rng: Random): BasePart
	local stalk = piece(model, "Stalk", "Egg", v3(0.26, 2.4, 0.26) * s, at * CFrame.new(0, 0.5 * s, 0), P.forest)
	piece(model, "Drop", "Ball", Vector3.one * 0.6 * s, at * CFrame.new(0, 1.75 * s, 0), Shapes.GLOW, Shapes.NEON)
	return stalk
end

function GroundCover.build(parent: Instance, at: CFrame, options: { kind: string?, scale: number?, seed: (number | Random)? }?): Model
	local chosen: { kind: string?, scale: number?, seed: (number | Random)? } = options or {}
	local rng = Shapes.rng(chosen.seed)
	local kind = chosen.kind or GroundCover.KINDS[rng:NextInteger(1, #GroundCover.KINDS)]
	assert(draw[kind], `unknown ground cover {kind}`)
	local model = Kit.model(parent, "Cover_" .. kind)
	return Shapes.finish(model, draw[kind](model, at, chosen.scale or 1, rng), at)
end

-- In this order the families alternate, so 6 things in a field always come from at least 3 families.
local ORDER = { "tuft", "sprouts", "pebbles", "clover", "buttons", "tuft", "curl", "moss", "sprouts", "pebbles", "tuft", "glowdrop" }
local FIELD = 20

-- Fills an area. `density` = things per 20 x 20 field (6 = rule of the concept, 10 = lush, 3 = beside a path).
-- Things stand in little groups: two centres per field, larger in the middle, smaller outside. That looks grown, an even
-- spread looks printed. Everything lands in folders of `chunk` x `chunk` studs, so that far ones can be left out at once.
-- Returns the folder and the number of things.
-- Example: size 60 x 40, density 6: 3 x 2 fields, 36 things, about 85 parts.
function GroundCover.scatter(parent: Instance, area: Area, density: number, seed: (number | Random)?, heightAt: HeightAt, options: ScatterOptions?): (Folder, number)
	local chosen: ScatterOptions = options or {}
	local rng = Shapes.rng(seed)
	local kinds = chosen.kinds or ORDER
	local low, high = chosen.scaleMin or 0.8, chosen.scaleMax or 1.5
	local chunk = chosen.chunk or 40
	local folder = Kit.folder(parent, "GroundCover")
	local chunks: { [string]: Folder } = {}
	local wide, deep = area.size.X, area.size.Y
	local columns, rows = math.max(math.ceil(wide / FIELD), 1), math.max(math.ceil(deep / FIELD), 1)
	local each = v3(wide / columns, 0, deep / rows)
	local perField = math.max(math.round(density * each.X * each.Z / (FIELD * FIELD)), 1)
	local placed, turn = 0, rng:NextInteger(0, #kinds - 1)
	for column = 1, columns do
		for row = 1, rows do
			local corner = area.center + v3(-wide / 2 + (column - 1) * each.X, 0, -deep / 2 + (row - 1) * each.Z)
			local centers = {}
			for index = 1, 2 do
				centers[index] = corner + v3(rng:NextNumber(0.15, 0.85) * each.X, 0, rng:NextNumber(0.15, 0.85) * each.Z)
			end
			for _ = 1, perField do
				turn += 1
				local kind = kinds[turn % #kinds + 1]
				-- Up to six tries: the callback may refuse places on paths or in water.
				for try = 1, 6 do
					local reach = rng:NextNumber() ^ 0.6 * (7 + try)
					local angle = rng:NextNumber(0, 2 * math.pi)
					local spot = centers[turn % 2 + 1] + v3(math.cos(angle) * reach, 0, math.sin(angle) * reach)
					local dx, dz = (spot.X - area.center.X) / (wide / 2), (spot.Z - area.center.Z) / (deep / 2)
					local inside = if area.round then dx * dx + dz * dz <= 1 else math.max(math.abs(dx), math.abs(dz)) <= 1
					local y: number?, normal: Vector3? = nil, nil
					if inside then
						y, normal = heightAt(spot.X, spot.Z)
					end
					if y then
						local key = `{math.floor(spot.X / chunk)}_{math.floor(spot.Z / chunk)}`
						local home = chunks[key]
						if home == nil then
							home = Kit.folder(folder, "Chunk_" .. key)
							chunks[key] = home
						end
						local scale = high - (high - low) * math.min(reach / 10, 1) * rng:NextNumber(0.6, 1)
						-- Flat things follow the slope, upright ones only half of it.
						local up = normal or Vector3.yAxis
						if kind ~= "moss" and kind ~= "clover" and kind ~= "pebbles" then
							up = (up + Vector3.yAxis).Unit
						end
						GroundCover.build(home, Kit.alignUp(v3(spot.X, y, spot.Z), up, rng:NextNumber(0, 2 * math.pi)), { kind = kind, scale = scale, seed = rng })
						placed += 1
						break
					end
				end
			end
		end
	end
	return folder, placed
end

return table.freeze(GroundCover)
