--!strict
-- Flowers as a system: ten species, ground cover, flower rows along a line and scattering on any ground.
--
-- DIMENSIONS (studs at scale 1; a player is about 5 high, a wild alien 1.7 to 2.2)
--   species   height   head     outline                       near / mid / far parts
--   daisy     2.4      1.7      flat wheel, tipped forward    3 / 2 / shared clump
--   tulip     2.6      1.2      closed cup on a straight stem 2 / 2 / shared clump
--   pom       2.8      1.6      ball                          3 / 2 / shared clump
--   spike     3.4      0.95     tower of four discs           3 / 2 / shared clump
--   bell      2.9      1.8      three hanging cups            3 / 2 / shared clump
--   swirl     2.5      1.8      small pinwheel                3 / 2 / shared clump
--   lolly     3.0      1.6      upright disc with a ring      4 / 2 / shared clump
--   poppy     2.2      1.8      open bowl                     3 / 2 / shared clump
--   cosmos    2.0      1.9      star with six points          3 / 2 / shared clump
--   fluff     2.9      1.7      glass ball with a core        3 / 2 / shared clump
-- A far clump is two parts per four studs of row: one leafy strip, one union of seven heads.
--
-- Colours are lilac, white, pink, coral, sky and violet. Never yellow: gold belongs to things a player can use.
-- Rows and scattering put bare parts into chunk models, not one model per flower.
--
-- WORKED EXAMPLE flowerRow: points (0,0,0) and (100,0,0), width 4, near. Length 100, two lanes 2 studs apart at
-- z -1 and +1, spacing 2.4 gives 41 flowers per lane, 82 flowers x 3 parts = 246, plus 25 leafy strips = 271.
-- Mid: 164 + 25 = 189. Far: 25 x 2 = 50.

local fields = script.Parent
local S = require(fields.Shapes)
local C = S.C

local v3 = Vector3.new
local at, turn = S.at, S.turn

export type Lod = "near" | "mid" | "far"
export type Colors = { petal: Color3, center: Color3 }
type Species = {
	height: number,
	stem: number, -- thickness factor
	head: string?, -- fused head
	size: number,
	lift: number, -- where the head sits above the end of the stem
	tip: number, -- degrees the head leans to the front
	clump: string,
	colors: { Colors },
	detail: (parent: Instance, frame: CFrame, size: number, colors: Colors) -> (),
}

local Flowers = {}

-- Fused shapes --------------------------------------------------------------------

-- One stud high, stretched to any height. Two soft leaves at the foot belong to it.
local STEM = S.recipe("FieldsStem", 100, {
	{ shape = "Upright", size = v3(0.24, 1.1, 0.24), at = at(0, 0.45, 0) },
	{ shape = "Puff", size = v3(0.42, 0.42, 0.24), at = at(0.3, 0.2, 0) * turn(0, 0, -38) },
	{ shape = "Puff", size = v3(0.42, 0.36, 0.24), at = at(-0.28, 0.24, 0.05) * turn(0, 0, 40) },
})
local BARE_STEM = S.recipe("FieldsBareStem", 100, {
	{ shape = "Upright", size = v3(0.24, 1.1, 0.24), at = at(0, 0.45, 0) },
	{ shape = "Upright", size = v3(0.4, 0.12, 0.4), at = at(0, 0.02, 0) },
})
local TULIP = S.recipe("FieldsTulip", 100, S.ringOf(3, 0.2, function(ring): S.Solid
	return { shape = "Puff", size = v3(0.72, 1.3, 0.56), at = ring * at(0, 0.5, 0) * turn(-9, 0, 0) }
end))
local SPIKE = S.recipe("FieldsSpike", 60, {
	{ shape = "Upright", size = v3(1, 0.4, 1), at = at(0, 0.1, 0) },
	{ shape = "Upright", size = v3(0.86, 0.36, 0.86), at = at(0.03, 0.56, 0) },
	{ shape = "Upright", size = v3(0.66, 0.34, 0.66), at = at(-0.03, 0.99, 0.02) },
	{ shape = "Upright", size = v3(0.42, 0.34, 0.42), at = at(0.02, 1.39, 0) },
	{ shape = "Upright", size = v3(0.24, 1.5, 0.24), at = at(0, 0.8, 0) },
})
local BELLS = S.recipe("FieldsBells", 60, S.ringOf(3, 0.52, function(ring): S.Solid
	return { shape = "Upright", size = v3(0.66, 0.26, 0.66), at = ring * at(0, -0.62, 0) * turn(-10, 0, 0) }
end, {
	{ shape = "Upright", size = v3(0.44, 0.6, 0.44), at = S.around(0.48, 0, -0.34) * turn(-10, 0, 0) },
	{ shape = "Upright", size = v3(0.44, 0.6, 0.44), at = S.around(0.48, 120, -0.34) * turn(-10, 0, 0) },
	{ shape = "Upright", size = v3(0.44, 0.6, 0.44), at = S.around(0.48, 240, -0.34) * turn(-10, 0, 0) },
	{ shape = "Upright", size = v3(1.1, 0.22, 1.1), at = at(0, 0.02, 0) },
}))
local SWIRL = S.recipe("FieldsSwirl", 20, S.ringOf(5, 0.52, function(ring): S.Solid
	return { shape = "Block", size = v3(0.6, 0.24, 0.86), at = ring * turn(0, 24, 30) }
end))
local POPPY = S.recipe("FieldsPoppy", 60, S.ringOf(5, 0.46, function(ring): S.Solid
	return { shape = "Upright", size = v3(0.84, 0.16, 0.84), at = ring * at(0, 0.2, 0) * turn(32, 0, 0) }
end, { { shape = "Upright", size = v3(0.8, 0.2, 0.8), at = at(0, 0.02, 0) } }))
local COSMOS = S.recipe("FieldsCosmos", 60, S.ringOf(6, 0.66, function(ring): S.Solid
	return { shape = "Block", size = v3(0.44, 0.26, 0.44), at = ring * turn(0, 45, 0) }
end, S.ringOf(6, 0.4, function(ring): S.Solid
	return { shape = "Upright", size = v3(0.44, 0.26, 0.44), at = ring }
end)))
local LOLLY = S.recipe("FieldsLolly", 60, {
	{ shape = "Front", size = v3(1, 1, 0.26), at = CFrame.identity },
	{ shape = "Front", size = v3(0.2, 0.2, 0.3), at = at(0, 0.52, 0) },
})

-- Seven heads at uneven heights over 4 x 3 studs, for rows that are seen from afar.
local function clump(key: string, make: (place: CFrame, size: number) -> S.Solid): string
	local solids: { S.Solid } = {}
	for index = 1, 7 do
		local x = (index - 4) * 0.56
		local z = if index % 2 == 0 then 0.75 else -0.7
		local y = 1.75 + 0.5 * ((index * 0.62) % 1)
		table.insert(solids, make(at(x, y, z) * turn(-14, index * 50, 0), 0.9 + 0.35 * ((index * 0.38) % 1)))
	end
	return S.recipe(key, 60, solids)
end
local CLUMP_ROUND = clump("FieldsClumpRound", function(place, size): S.Solid
	return { shape = "Upright", size = v3(size * 1.15, 0.3, size * 1.15), at = place }
end)
local CLUMP_TALL = clump("FieldsClumpTall", function(place, size): S.Solid
	return { shape = "Puff", size = v3(size * 0.8, size * 1.7, size * 0.8), at = place }
end)
-- Leafy strip under a row, 4 long (x), about 2.6 wide, 1.3 high.
local FOLIAGE = S.recipe("FieldsFoliage", 100, {
	{ shape = "Puff", size = v3(2.1, 1.2, 1.7), at = at(-1, 0.25, 0.3) },
	{ shape = "Puff", size = v3(2, 1.5, 1.6), at = at(0.9, 0.25, -0.35) },
	{ shape = "Puff", size = v3(0.6, 1.8, 0.4), at = at(-0.3, 0.75, -0.7) * turn(-16, 0, 14) },
	{ shape = "Puff", size = v3(0.6, 1.7, 0.4), at = at(1.4, 0.75, 0.6) * turn(18, 0, -16) },
	{ shape = "Puff", size = v3(0.6, 1.6, 0.4), at = at(-1.6, 0.7, -0.2) * turn(-6, 0, 22) },
})

-- Ground cover, all of them one part.
local TUFT = S.recipe("FieldsTuft", 100, {
	{ shape = "Puff", size = v3(0.5, 2.1, 0.36), at = at(0, 0.8, 0) },
	{ shape = "Puff", size = v3(0.46, 1.7, 0.34), at = at(0.45, 0.6, 0.1) * turn(0, 0, -24) },
	{ shape = "Puff", size = v3(0.46, 1.5, 0.34), at = at(-0.42, 0.5, 0.05) * turn(0, 0, 28) },
	{ shape = "Puff", size = v3(0.34, 1.4, 0.46), at = at(0.05, 0.45, -0.42) * turn(-28, 0, 0) },
})
local TALL = S.recipe("FieldsTallGrass", 100, {
	{ shape = "Puff", size = v3(0.42, 3.8, 0.3), at = at(0, 1.6, 0) },
	{ shape = "Puff", size = v3(0.4, 3.3, 0.3), at = at(0.62, 1.35, 0.1) * turn(0, 0, -17) },
	{ shape = "Puff", size = v3(0.4, 3, 0.3), at = at(-0.6, 1.2, -0.1) * turn(0, 0, 20) },
	{ shape = "Puff", size = v3(0.3, 2.6, 0.4), at = at(0.1, 1, 0.62) * turn(24, 0, 0) },
	{ shape = "Puff", size = v3(0.3, 2.4, 0.4), at = at(-0.1, 0.9, -0.6) * turn(-26, 0, 0) },
})
local CLOVER = S.recipe("FieldsClover", 60, {
	{ shape = "Upright", size = v3(0.7, 0.2, 0.7), at = S.around(0.36, 0, 0.7) * turn(12, 0, 0) },
	{ shape = "Upright", size = v3(0.7, 0.2, 0.7), at = S.around(0.36, 120, 0.7) * turn(12, 0, 0) },
	{ shape = "Upright", size = v3(0.7, 0.2, 0.7), at = S.around(0.36, 240, 0.7) * turn(12, 0, 0) },
	{ shape = "Upright", size = v3(0.2, 0.9, 0.2), at = at(0, 0.3, 0) },
	{ shape = "Upright", size = v3(0.5, 0.2, 0.5), at = at(0.75, 0.36, 0.35) },
	{ shape = "Upright", size = v3(0.5, 0.2, 0.5), at = at(-0.6, 0.3, 0.5) },
})
local SPROUT = S.recipe("FieldsSprout", 100, {
	{ shape = "Upright", size = v3(0.24, 1.2, 0.24), at = at(0, 0.45, 0) },
	{ shape = "Puff", size = v3(1, 0.24, 0.62), at = at(0.5, 1.12, 0) * turn(0, 0, 24) },
	{ shape = "Puff", size = v3(0.9, 0.24, 0.58), at = at(-0.45, 1.08, 0) * turn(0, 0, -20) },
})

-- Species ---------------------------------------------------------------------------

local function colors(petal: Color3, center: Color3): Colors
	return { petal = petal, center = center }
end
local PALE_LILAC = S.mix(C.lilac, C.white, 0.45)
local PALE_PINK = S.mix(C.pink, C.white, 0.45)

local function eye(width: number, height: number, lift: number)
	return function(parent: Instance, frame: CFrame, size: number, look: Colors)
		S.part(parent, "Center", "Upright", v3(width * size, height * size, width * size), frame * at(0, lift * size, 0), look.center)
	end
end

local SPECIES: { [string]: Species } = {
	daisy = {
		height = 2.2, stem = 1, head = S.BLOOM8, size = 1.75, lift = 0, tip = 34, clump = CLUMP_ROUND,
		colors = { colors(C.white, C.coral), colors(C.pink, C.cream), colors(PALE_LILAC, C.raspberry) },
		detail = eye(0.42, 0.24, 0.1),
	},
	tulip = {
		height = 2, stem = 1.15, head = TULIP, size = 1.05, lift = -0.05, tip = 0, clump = CLUMP_TALL,
		colors = { colors(C.pink, C.cream), colors(C.lilac, C.cream), colors(C.coral, C.cream), colors(C.cream, C.pink) },
		detail = function() end,
	},
	pom = {
		height = 2.3, stem = 1, size = 1.6, lift = 0.5, tip = 0, clump = CLUMP_ROUND,
		colors = { colors(C.lilac, PALE_LILAC), colors(C.raspberry, C.pink), colors(C.white, C.lilac) },
		detail = function(parent, frame, size, look)
			S.part(parent, "Collar", "Upright", v3(size * 0.62, 0.24, size * 0.62), frame * at(0, -size * 0.44, 0), look.center)
		end,
	},
	spike = {
		height = 1.9, stem = 1.1, head = SPIKE, size = 1, lift = 0, tip = 0, clump = CLUMP_TALL,
		colors = { colors(C.lilac, C.white), colors(S.SKY, C.white), colors(C.berry, PALE_PINK) },
		detail = function(parent, frame, size, look)
			S.part(parent, "Tip", "Ball", v3(0.4, 0.4, 0.4) * size, frame * at(0.02, 1.68 * size, 0), look.center)
		end,
	},
	bell = {
		height = 2.7, stem = 1, head = BELLS, size = 1.15, lift = 0, tip = 0, clump = CLUMP_ROUND,
		colors = { colors(S.SKY, C.white), colors(C.lilac, C.cream), colors(C.white, C.pink) },
		detail = function(parent, frame, size, look)
			S.part(parent, "Cap", "Egg", v3(0.8, 0.5, 0.8) * size, frame * at(0, 0.14 * size, 0), look.center)
		end,
	},
	swirl = {
		height = 2.3, stem = 1, head = SWIRL, size = 1.1, lift = 0, tip = 48, clump = CLUMP_ROUND,
		colors = { colors(C.coral, C.white), colors(C.lilac, C.white), colors(C.white, C.berry) },
		detail = eye(0.4, 0.4, 0.08),
	},
	lolly = {
		height = 2.5, stem = 1, head = LOLLY, size = 1.6, lift = 0.6, tip = 0, clump = CLUMP_ROUND,
		colors = { colors(C.raspberry, C.white), colors(C.violet, PALE_LILAC), colors(S.SKY, C.white) },
		detail = function(parent, frame, size, look)
			S.part(parent, "Ring", "Front", v3(size * 0.68, size * 0.68, 0.55), frame, look.center)
			S.part(parent, "Dot", "Front", v3(size * 0.36, size * 0.36, 0.66), frame, look.petal)
		end,
	},
	poppy = {
		height = 1.8, stem = 1, head = POPPY, size = 1.4, lift = 0, tip = 24, clump = CLUMP_ROUND,
		colors = { colors(C.coral, C.violet), colors(C.pink, C.raspberry), colors(C.white, C.violet) },
		detail = eye(0.44, 0.34, 0.2),
	},
	cosmos = {
		height = 1.8, stem = 0.9, head = COSMOS, size = 1.1, lift = 0, tip = 38, clump = CLUMP_ROUND,
		colors = { colors(C.white, C.berry), colors(C.lilac, C.white), colors(C.pink, C.white) },
		detail = eye(0.42, 0.28, 0.1),
	},
	fluff = {
		height = 2.4, stem = 0.9, size = 1.7, lift = 0.55, tip = 0, clump = CLUMP_ROUND,
		colors = { colors(C.white, C.pink), colors(C.pearl, C.lilac) },
		detail = function(parent, frame, size, look)
			S.part(parent, "Core", "Ball", Vector3.one * size * 0.42, frame, look.center)
		end,
	},
}
Flowers.KINDS = { "daisy", "tulip", "pom", "spike", "bell", "swirl", "lolly", "poppy", "cosmos", "fluff" }
Flowers.COVERS = { "tuft", "tall", "clover", "sprout", "pebble" }

local GREENS = { S.LEAF, S.LEAF_DARK, S.mix(C.forest, S.LEAF, 0.3) }

function Flowers.palette(kind: string, variant: number): Colors
	local list = SPECIES[kind].colors
	return list[(variant - 1) % #list + 1]
end

-- Puts one flower as bare parts into `parent`. Returns its lowest part.
local function plant(parent: Instance, kind: string, frame: CFrame, scale: number, look: Colors, green: Color3, detailed: boolean): BasePart
	local species = SPECIES[kind]
	local height = species.height * scale
	local thick = math.max(species.stem * scale, 0.85) -- never thinner than 0.2
	local stem = S.fused(parent, "Stem", if detailed then STEM else BARE_STEM, v3(thick, height, thick), frame, green)
	stem.CastShadow = false
	local head = frame * at(0, height + species.lift * scale, 0) * turn(-species.tip, 0, 0)
	local size = species.size * scale
	if species.head then
		S.fused(parent, "Head", species.head, size, head, look.petal)
	else
		local soft: S.Look? = if kind == "fluff" then S.GLASS else nil
		S.part(parent, "Head", "Ball", Vector3.one * size, head, look.petal, soft)
	end
	if detailed then
		species.detail(parent, head, size, look)
	end
	return stem
end

-- One flower as a model. Pivot on the ground.
export type Options = { kind: string?, variant: number?, scale: number?, lod: Lod?, seed: number? }
function Flowers.build(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local rng = Random.new(wish.seed or 1)
	local kind = wish.kind or Flowers.KINDS[rng:NextInteger(1, #Flowers.KINDS)]
	local model = S.model(parent, "Flower_" .. kind)
	local variant = wish.variant or rng:NextInteger(1, 4)
	local green = GREENS[rng:NextInteger(1, #GREENS)]
	local stem = plant(model, kind, frame, wish.scale or 1, Flowers.palette(kind, variant), green, wish.lod ~= "mid" and wish.lod ~= "far")
	S.finish(model, stem, frame)
	S.sways(model, 6)
	return model
end

-- One piece of ground cover: always a single part.
function Flowers.cover(parent: Instance, frame: CFrame, kind: string, scale: number, rng: Random): BasePart
	local part: BasePart
	local green = GREENS[rng:NextInteger(1, #GREENS)]
	if kind == "tall" then
		part = S.fused(parent, "TallGrass", TALL, scale, frame, S.mix(green, C.field, 0.35))
	elseif kind == "clover" then
		part = S.fused(parent, "Clover", CLOVER, scale * 1.2, frame, C.forest)
	elseif kind == "sprout" then
		part = S.fused(parent, "Sprout", SPROUT, scale, frame, S.LEAF)
	elseif kind == "pebble" then
		local size = scale * rng:NextNumber(0.9, 1.7)
		local color = if rng:NextNumber() < 0.5 then C.stone else C.cream
		part = S.part(parent, "Pebble", "Egg", v3(size * 1.25, size * 0.8, size), frame * at(0, size * 0.18, 0), color)
	else
		part = S.fused(parent, "Tuft", TUFT, scale, frame, green)
	end
	part.CastShadow = false
	return part
end

-- Rows ----------------------------------------------------------------------------------

export type RowOptions = {
	lod: Lod?, -- default near. far for rows more than about 80 studs from any path
	width: number?, -- default 4
	variant: number?, -- colour, one per row; default drawn from rng
	chunk: number?, -- length of one model in studs, default 24
	scale: number?,
	gaps: { { from: number, to: number } }?, -- open stretches, in studs along the row: where players cross
	name: string?,
}

local function groundUnder(point: Vector3, heightAt: S.HeightAt?): Vector3
	if heightAt then
		local y = heightAt(point.X, point.Z)
		return v3(point.X, y, point.Z)
	end
	return point
end

-- A flower row of many small flowers along `points` (world studs). Without heightAt the heights of the points count.
function Flowers.flowerRow(parent: Instance, points: { Vector3 }, kind: string, rng: Random, heightAt: S.HeightAt?, options: RowOptions?): Model
	local wish: RowOptions = options or {}
	local lod: Lod = wish.lod or "near"
	local width = wish.width or 4
	local chunkLength = wish.chunk or 24
	local size = wish.scale or 1
	local species = SPECIES[kind]
	assert(species, `unknown flower {kind}`)
	local look = Flowers.palette(kind, wish.variant or rng:NextInteger(1, 4))
	local pale: Colors = { petal = S.mix(look.petal, C.white, 0.3), center = look.center }
	local line = S.curve(points, 4)
	local length, along = S.track(line)
	local row = S.model(parent, wish.name or ("Row_" .. kind))
	-- A row is long: every chunk streams by itself.
	row.ModelStreamingMode = Enum.ModelStreamingMode.Default

	local chunks: { [number]: Model } = {}
	local firsts: { [number]: BasePart } = {}
	local function chunkAt(distance: number): (Model, number)
		local index = math.floor(distance / chunkLength) + 1
		if chunks[index] == nil then
			chunks[index] = S.model(row, S.nth("Chunk", index))
			chunks[index]:SetAttribute("Along", (index - 0.5) * chunkLength) -- phase of a wave that runs down the row
		end
		return chunks[index], index
	end
	local function open(distance: number): boolean
		for _, gap in wish.gaps or {} do
			if distance > gap.from and distance < gap.to then
				return true
			end
		end
		return false
	end
	local function spot(distance: number, side: number): CFrame
		local point, way = along(distance)
		local across = v3(-way.Z, 0, way.X)
		local ground = groundUnder(point + across * side, heightAt)
		return CFrame.new(ground) * CFrame.Angles(0, math.atan2(-way.Z, way.X), 0)
	end

	-- The leafy strip closes the row; without it stems look like sticks.
	local strips = math.max(1, math.round(length / 4))
	for index = 1, strips do
		local distance = (index - 0.5) * length / strips
		if not open(distance) then
			local chunk, number = chunkAt(distance)
			local frame = spot(distance, 0) * CFrame.Angles(0, if index % 2 == 0 then math.pi else 0, 0)
			local green = GREENS[index % 2 + 1]
			local high = rng:NextNumber(0.85, 1.1) * size
			local strip = S.fused(chunk, "Leaves", FOLIAGE, v3(1.05, high, width / 3), frame * at(0, -0.15, 0), green)
			strip.CastShadow = false
			firsts[number] = firsts[number] or strip
			if lod == "far" then
				local heads = S.fused(chunk, "Heads", species.clump, v3(1.05, high, width / 3), frame, look.petal)
				heads.CastShadow = false
			end
		end
	end
	if lod ~= "far" then
		local lanes = math.max(1, math.round(width / 2))
		local spacing = 2.4
		local count = math.floor(length / spacing)
		for lane = 1, lanes do
			local side = (lane - (lanes + 1) / 2) * width / lanes
			for index = 1, count do
				local distance = math.clamp((index - 0.5 + (lane % 2) * 0.5) * spacing + rng:NextNumber(-0.5, 0.5), 0, length)
				local drift = rng:NextNumber(-0.4, 0.4)
				local scale = size * rng:NextNumber(0.84, 1.18)
				local yaw = rng:NextNumber(-0.7, 0.7)
				local lean = rng:NextNumber(-5, 5)
				if not open(distance) then
					local chunk, number = chunkAt(distance)
					local frame = spot(distance, side + drift) * CFrame.Angles(0, yaw, 0) * turn(lean, 0, lean)
					local chosen = if (index + lane * 3) % 7 == 0 then pale else look
					local stem = plant(chunk, kind, frame * at(0, -0.1, 0), scale, chosen, GREENS[index % 2 + 1], lod == "near")
					firsts[number] = firsts[number] or stem
				end
			end
		end
	end
	for index, chunk in chunks do
		local middle = spot(math.clamp((index - 0.5) * chunkLength, 0, length), 0)
		S.pivot(chunk, firsts[index], middle)
		S.sways(chunk, 3)
	end
	row:SetAttribute("Kind", kind)
	row:SetAttribute("Parts", S.count(row))
	return row
end

-- Scattering ------------------------------------------------------------------------------

export type Area = {
	center: Vector3, -- world studs
	size: Vector2?, -- x and z of a rectangle
	radius: number?, -- or a circle
	keepOut: ((x: number, z: number) -> boolean)?, -- true where nothing may grow: paths, spots, houses
	kinds: { string }?, -- flower species, default all
	flowers: number?, -- share of flower drifts, 0 to 1, default 0.4
	lod: Lod?, -- near or mid
}

-- Fills an area with drifts: small groups of one kind, not single things everywhere.
-- `density` = things per 10 x 10 studs. 1.5 meets the density rule of the concept, 4 is a lush meadow.
-- Returns how many things stand there. WORKED EXAMPLE: 40 x 40 studs, density 4 = 64 things in 20 cells of 9 x 9.
function Flowers.scatter(parent: Instance, area: Area, density: number, rng: Random, heightAt: S.HeightAt?): number
	local radius = area.radius
	local size: Vector2 = area.size or Vector2.one * ((radius or 20) * 2)
	local kinds = area.kinds or Flowers.KINDS
	local share = area.flowers or 0.4
	local columns, rows = math.max(1, math.round(size.X / 9)), math.max(1, math.round(size.Y / 9))
	local cellX, cellZ = size.X / columns, size.Y / rows
	local perCell = density * cellX * cellZ / 100
	local folder = Instance.new("Folder")
	folder.Name = "Scatter"
	folder.Parent = parent
	local placed = 0
	for column = 1, columns do
		for row = 1, rows do
			local middleX = area.center.X - size.X / 2 + (column - 0.5 + rng:NextNumber(-0.25, 0.25)) * cellX
			local middleZ = area.center.Z - size.Y / 2 + (row - 0.5 + rng:NextNumber(-0.25, 0.25)) * cellZ
			local roll = rng:NextNumber()
			local flowers = roll < share
			local kind = kinds[rng:NextInteger(1, #kinds)]
			local look = Flowers.palette(kind, rng:NextInteger(1, 4))
			local cover = Flowers.COVERS[rng:NextInteger(1, #Flowers.COVERS)]
			-- the fraction decides by chance, so that low densities work too
			local count = math.floor(perCell + rng:NextNumber())
			local cell = S.model(folder, `Drift_{column}_{row}`)
			local first: BasePart? = nil
			for index = 1, count do
				-- golden angle: a drift is round and nothing stands inside its neighbour
				local reach = math.sqrt((index - 0.4) / math.max(count, 1)) * math.min(cellX, cellZ) * 0.55
				local angle = index * 2.4 + roll * 6
				local x, z = middleX + math.cos(angle) * reach, middleZ + math.sin(angle) * reach
				local scale = rng:NextNumber(0.75, 1.2)
				local yaw = rng:NextNumber(-math.pi, math.pi)
				local inside = radius == nil or (Vector2.new(x - area.center.X, z - area.center.Z).Magnitude <= radius)
				local keepOut = area.keepOut
				if inside and not (keepOut and keepOut(x, z)) then
					local ground = groundUnder(v3(x, area.center.Y, z), heightAt)
					local frame = CFrame.new(ground - v3(0, 0.1, 0)) * CFrame.Angles(0, yaw, 0)
					local part: BasePart
					if flowers and index % 3 ~= 0 then
						part = plant(cell, kind, frame, scale, look, GREENS[index % 3 + 1], area.lod ~= "mid")
					elseif index % 3 == 0 then
						part = Flowers.cover(cell, frame, "tuft", scale, rng) -- grass ties the groups together
					else
						part = Flowers.cover(cell, frame, cover, scale, rng)
					end
					first = first or part
					placed += 1
				end
			end
			if first then
				S.pivot(cell, first, CFrame.new((first :: BasePart).Position))
				S.sways(cell, 3)
			else
				cell:Destroy()
			end
		end
	end
	return placed
end

return Flowers
