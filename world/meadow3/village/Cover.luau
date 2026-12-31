--!strict
-- Ground cover of Pip Village: five families, 1 to 3 parts each, and `scatter`, which places them in soft drifts.
-- Decor only: no collision, no raycast, no shadows. Pivot on the ground, 0.2 .. 0.4 studs of every piece are below it.
--
-- Sizes at scale 1 (studs): tuft 1.6 wide 2 high, flowers 2.4 wide 2.2 high, pebbles 2.6 wide 0.9 high,
-- mushrooms 2 wide 1.8 high, bush 5 wide 3 high.
--
-- Worked example, scatter: area 40 x 40 = 1600 square studs, density 8 (things per 20 x 20) -> 1600 / 400 * 8 = 32
-- places in drifts of 4, so 8 drift centres. KONZEPT section 12 asks for at least 6 things from 3 families per 20 x 20:
-- ask for density 12, chance leaves some fields with half of the average.

local Kit = require(script.Parent.Parent.Parent.Kit)
local Shape = require(script.Parent.Shape)

type Maker = Shape.Maker
export type Options = {
	seed: number?,
	variant: number?,
	color: Color3?,
	scale: number?,
}
export type Area = { x1: number, x2: number, z1: number, z2: number } -- in the space heightAt uses (world)
-- Height of the ground, and its normal if known. nil = nothing grows here (paths, water, houses).
export type HeightAt = (x: number, z: number) -> (number?, Vector3?)

local C = Shape.C
local v3 = Vector3.new
local at3 = CFrame.new
local light = Shape.light

local GREENS = { C.forest, C.grass, C.field }
local BLOOMS = { C.coral, C.white, C.pink, C.lilac, C.raspberry }
local STONES = { C.stone, C.pearl, C.grotto }

local Cover = {}

local function pick(list: { Color3 }, opts: Options?): Color3
	if opts and opts.color then
		return opts.color
	end
	return Shape.pick(list, if opts and opts.seed then opts.seed else 1)
end
local function variantOf(opts: Options?, count: number): number
	local wanted = if opts then opts.variant or opts.seed else nil
	return ((wanted or 1) - 1) % count + 1
end
local function begin(parent: Instance, name: string, at: CFrame, opts: Options?): (Maker, number)
	return Shape.start(parent, name, at), (if opts and opts.scale then opts.scale else 1)
end
local function done(make: Maker, primary: BasePart): Model
	for _, item in make.model:GetChildren() do
		if item:IsA("BasePart") then
			item.CastShadow = false
		end
	end
	return Shape.finish(make, primary)
end

-- One of Kit's carved forms; an egg of about the same size if carving fails.
local function carved(make: Maker, name: string, key: string, scale: Vector3, size: Vector3, offset: CFrame, color: Color3): BasePart
	local ok, made = pcall(function(): BasePart
		return Kit.carved(make.model, name, key, scale, make.at * offset, color)
	end)
	return if ok then made else make.add(name, "Egg", size, offset, color)
end

-- Kit's crossed cylinders: an egg for a fraction of the triangles. For everything small that nobody looks at from above.
local function puff(make: Maker, name: string, size: Vector3, offset: CFrame, color: Color3): BasePart
	return carved(make, name, "Puff", size, size, offset, color)
end

-- 1 soft tuft, 2 low wide tuft, 3 tuft with a bud.
function Cover.tuft(parent: Instance, at: CFrame, opts: Options?): Model
	local make, s = begin(parent, "Tuft", at, opts)
	local variant = variantOf(opts, 3)
	local color = pick(GREENS, opts)
	local form = if variant == 2 then v3(1.5, 0.7, 1.5) else v3(1.15, 1, 1.15)
	local blades = carved(make, "Blades", "Tuft", form * s, v3(1.4, 2.2, 1.4) * form * s, CFrame.identity, color)
	if variant == 3 then
		make.add("Bud", "Ball", Vector3.one * 0.6 * s, at3(0.1 * s, 1.95 * s, 0), pick(BLOOMS, { seed = if opts then opts.seed else 1 }))
	end
	local model = done(make, blades)
	Shape.move(model, { sway = 5, axis = "Z", seconds = 3 })
	return model
end

-- 1 open flower that looks at you, 2 cushion with two blooms, 3 drop on a stalk.
function Cover.flowers(parent: Instance, at: CFrame, opts: Options?): Model
	local make, s = begin(parent, "Flowers", at, opts)
	local variant = variantOf(opts, 3)
	local color = pick(BLOOMS, opts)
	local primary: BasePart
	if variant == 1 then
		primary = make.add("Stem", "Upright", v3(0.4, 2.2, 0.4) * s, at3(0, 0.8 * s, 0), C.forest)
		local head = at3(0, 1.95 * s, 0) * CFrame.Angles(math.rad(-38), 0, 0)
		carved(make, "Head", "FlowerHead", v3(0.8, 0.9, 0.8) * s, v3(2.2, 0.5, 2.2) * s, head, color)
		make.add("Heart", "Ball", Vector3.one * 0.9 * s, head * at3(0, 0.12 * s, 0), Shape.LAMP)
	elseif variant == 2 then
		primary = make.add("Cushion", "Egg", v3(2.6, 1.5, 2.2) * s, at3(0, 0.3 * s, 0), C.forest)
		puff(make, "BloomA", v3(1.4, 0.9, 1.4) * s, at3(-0.5 * s, 1.05 * s, -0.3 * s), color)
		puff(make, "BloomB", v3(1.1, 0.8, 1.1) * s, at3(0.75 * s, 0.9 * s, 0.1 * s), light(color, 0.35))
	else
		primary = make.add("Stem", "Upright", v3(0.4, 2.4, 0.4) * s, at3(0, 0.9 * s, 0), C.forest)
		make.add("Drop", "Egg", v3(1.3, 1.6, 1.3) * s, at3(0, 2.4 * s, 0), color)
		puff(make, "Leaf", v3(1.8, 0.5, 0.9) * s, at3(0.6 * s, 0.6 * s, 0) * CFrame.Angles(0, 0, math.rad(24)), C.grass)
	end
	local model = done(make, primary)
	Shape.move(model, { sway = 6, axis = "Z", seconds = 3.4 })
	return model
end

-- 1 single stone, 2 pair, 3 family.
function Cover.pebbles(parent: Instance, at: CFrame, opts: Options?): Model
	local make, s = begin(parent, "Pebbles", at, opts)
	local variant = variantOf(opts, 3)
	local color = pick(STONES, opts)
	local primary = make.add("Stone_01", "Egg", v3(2.4, 1.6, 2) * s, at3(0, 0.25 * s, 0), color)
	if variant >= 2 then
		puff(make, "Stone_02", v3(1.5, 1.1, 1.4) * s, at3(1.5 * s, 0.15 * s, -0.5 * s), light(color, 0.3))
	end
	if variant == 3 then
		puff(make, "Stone_03", v3(1, 0.8, 1) * s, at3(0.5 * s, 0.1 * s, -1.4 * s), light(color, 0.12))
	end
	return done(make, primary)
end

-- 1 round hat with a dot, 2 tall bell, 3 flat plate.
function Cover.mushrooms(parent: Instance, at: CFrame, opts: Options?): Model
	local make, s = begin(parent, "Mushroom", at, opts)
	local variant = variantOf(opts, 3)
	local color = pick(BLOOMS, opts)
	local high = if variant == 2 then 1.9 else 1.4
	local primary = make.add("Stem", "Upright", v3(0.6, high + 0.3, 0.6) * s, at3(0, (high - 0.3) / 2 * s, 0), C.cream)
	local cap = if variant == 1 then v3(2, 1.4, 2) elseif variant == 2 then v3(1.3, 1.9, 1.3) else v3(2.6, 0.7, 2.6)
	make.add("Cap", "Egg", cap * s, at3(0, high * s, 0), if color == C.white then C.coral else color)
	if variant ~= 2 then
		make.add("Dot", "Upright", v3(0.7, 0.3, 0.7) * s, at3(0.2 * s, (high + cap.Y / 2 - 0.08) * s, -0.2 * s), C.cream)
	end
	return done(make, primary)
end

-- 1 two soft lobes with a light tip, 2 plain, 3 with berries.
function Cover.bush(parent: Instance, at: CFrame, opts: Options?): Model
	local make, s = begin(parent, "Bush", at, opts)
	local variant = variantOf(opts, 3)
	local color = pick(GREENS, opts)
	local size = v3(0.9, 0.95, 0.9) * s
	local body = carved(make, "Body", "BushBody", size, v3(5, 4, 4) * s, CFrame.identity, color)
	if variant == 1 then
		make.add("Tip", "Ball", Vector3.one * 2.2 * s, at3(-0.8 * s, 1.8 * s, -0.7 * s), light(color, 0.3))
	elseif variant == 3 then
		make.add("BerryA", "Ball", Vector3.one * 0.8 * s, at3(-0.6 * s, 2 * s, -1.2 * s), C.coral)
		make.add("BerryB", "Ball", Vector3.one * 0.8 * s, at3(2 * s, 1.3 * s, -0.9 * s), C.raspberry)
	end
	return done(make, body)
end

export type Family = { name: string, build: (parent: Instance, at: CFrame, opts: Options?) -> Model, variants: number, share: number, room: number }
-- `share` = how often the family is drawn, `room` = radius it wants for itself at scale 1.
Cover.FAMILIES = {
	{ name = "tuft", build = Cover.tuft, variants = 3, share = 34, room = 0.8 },
	{ name = "flowers", build = Cover.flowers, variants = 3, share = 28, room = 1.1 },
	{ name = "pebbles", build = Cover.pebbles, variants = 3, share = 14, room = 1.3 },
	{ name = "mushrooms", build = Cover.mushrooms, variants = 3, share = 14, room = 1 },
	{ name = "bush", build = Cover.bush, variants = 3, share = 10, room = 2.6 },
} :: { Family }

local DRIFT = 4 -- things per drift
local DRIFT_RADIUS = 6
local TILT = 0.7 -- how far a piece follows the slope, 1 = fully

-- Grows cover in `area`. `density` = things per 20 x 20 studs. Colours repeat inside a drift, so the meadow has patches.
-- Same rng state, same meadow. Returns the folder and the number of things that found a place.
function Cover.scatter(parent: Instance, area: Area, density: number, rng: Random, heightAt: HeightAt): (Folder, number)
	local folder = Kit.folder(parent, "GroundCover")
	local width, depth = area.x2 - area.x1, area.z2 - area.z1
	local wanted = math.round(width * depth / 400 * density)
	local drifts = math.max(math.ceil(wanted / DRIFT), 1)
	-- One drift per cell of a shaken grid: no bald spots, and still no visible rows.
	local columns = math.clamp(math.round(math.sqrt(drifts * width / depth)), 1, drifts)
	local rows = math.ceil(drifts / columns)
	local cellX, cellZ = width / columns, depth / rows
	local perDrift = wanted / (columns * rows)
	local placed: { { x: number, z: number, room: number } } = {}
	local count, owed = 0, 0

	for row = 1, rows do
		for column = 1, columns do
			local x0 = area.x1 + (column - 0.5 + rng:NextNumber(-0.35, 0.35)) * cellX
			local z0 = area.z1 + (row - 0.5 + rng:NextNumber(-0.35, 0.35)) * cellZ
			local tint = rng:NextInteger(1, 60)
			local spread = math.max(DRIFT_RADIUS, math.max(cellX, cellZ) * 0.5)
			owed += perDrift
			while owed >= 1 do
				owed -= 1
				local draw = rng:NextNumber(0, 100)
				local family = Cover.FAMILIES[1]
				for _, item in Cover.FAMILIES do
					family = item
					draw -= item.share
					if draw <= 0 then
						break
					end
				end
				local scale = rng:NextNumber(0.75, 1.3)
				for _ = 1, 6 do -- a few tries, then this one stays away
					local angle, reach = rng:NextNumber(0, 2 * math.pi), spread * math.sqrt(rng:NextNumber())
					local x = math.clamp(x0 + math.cos(angle) * reach, area.x1, area.x2)
					local z = math.clamp(z0 + math.sin(angle) * reach, area.z1, area.z2)
					local room = family.room * scale
					local free = true
					for _, other in placed do
						local gap = room + other.room
						if (other.x - x) ^ 2 + (other.z - z) ^ 2 < gap * gap then
							free = false
							break
						end
					end
					if not free then
						continue
					end
					local y, normal = heightAt(x, z)
					if y == nil then
						continue
					end
					local up = Vector3.yAxis:Lerp(normal or Vector3.yAxis, TILT).Unit
					local frame = Kit.alignUp(v3(x, y, z), up, rng:NextNumber(0, 2 * math.pi))
					local seed = tint + rng:NextInteger(0, 1)
					family.build(folder, frame, { seed = seed, variant = rng:NextInteger(1, family.variants), scale = scale })
					table.insert(placed, { x = x, z = z, room = room })
					count += 1
					break
				end
			end
		end
	end
	return folder, count
end

return table.freeze(Cover)
