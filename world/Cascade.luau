--!strict
-- Moving water for all landing sites: waterfalls over several ledges, brooks, pools. Edit mode only, sizes in studs,
-- positions are local to context.origin. Call Rocks.reset() at the start of a build, both modules share their masters.
--
-- All water is opaque or lies on something opaque; only the streak Beams on top are see-through. So never more than two
-- transparent layers are stacked. The client moves the foam (tag SP_Move, see Lively); Beams and particles move alone.

local Big = require(script.Parent.Big)
local Kit = require(script.Parent.Kit)
local Lively = require(script.Parent.Lively)
local Rocks = require(script.Parent.Rocks)

type Context = Kit.Context
type Palette = Kit.Palette
type Rules = Kit.Rules

local v3 = Vector3.new
local rgb = Color3.fromRGB
local carved, combine, define, raw, styled = Rocks.forge.carved, Rocks.forge.combine, Rocks.forge.define, Rocks.forge.raw, Rocks.forge.styled

local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"

-- The axis of an attachment along which a Beam is wide while FaceCamera is off. Not documented; if the streaks stand on
-- edge instead of lying on the water, change this one word.
local BEAM_WIDTH_AXIS: "Y" | "Z" = "Y"

local Cascade = {}

export type WaterLook = { water: Color3, light: Color3, pale: Color3, deep: Color3, foam: Color3, rim: Color3 }
Cascade.WATER = {
	water = rgb(120, 226, 240),
	light = rgb(166, 238, 248),
	pale = rgb(208, 247, 252),
	deep = rgb(78, 198, 226),
	foam = rgb(246, 253, 255),
	rim = rgb(214, 246, 240),
} :: WaterLook

Cascade.reset = Rocks.reset

local function calm(part: BasePart): BasePart
	part.CastShadow = false
	return part
end

-- Shapes -----------------------------------------------------------------------

-- Two crossed cylinders and a third: nearly a ball for a third of its triangles.
local function blob(diameter: number, at: Vector3): BasePart
	local d = diameter
	local round = combine("intersect", {
		raw("Upright", v3(d, d, d), CFrame.identity),
		raw("Front", v3(d, d, d), CFrame.identity),
		raw("Side", v3(d, d, d), CFrame.identity),
	})
	round.CFrame = CFrame.new(at) * round.CFrame
	return round
end

-- 4 wide, 1.7 high, 2.4 deep, middle at the water line.
define("Foam", 75, function(): BasePart
	return combine("union", { blob(2.1, v3(0, 0, 0)), blob(1.7, v3(-1.15, -0.1, 0.15)), blob(1.5, v3(1.25, -0.15, -0.1)) })
end)

-- Pill, 1 wide and 4 long, lies in the XZ plane. Stretched it becomes a streak with pointed ends.
define("Streak", 60, function(): BasePart
	return combine("union", {
		raw("Block", v3(1, 0.3, 3), CFrame.identity),
		raw("Upright", v3(1, 0.3, 1), CFrame.new(0, 0, -1.5)),
		raw("Upright", v3(1, 0.3, 1), CFrame.new(0, 0, 1.5)),
	})
end)

-- Lip of a small step: 1 wide, 1 high, 1 deep, rolls over from the top at z 0 to the front at z -1.
define("Step", 40, function(): BasePart
	return combine("intersect", { raw("Block", v3(1, 1, 1), CFrame.new(0, -0.5, -0.5)), raw("Side", v3(3, 2, 2), CFrame.new(0, -1, 0)) })
end)

-- Flat rings, diameter 2. The wake is open water behind a stone, longer to the front (-Z = downstream).
define("Ripple", 60, function(): BasePart
	return combine("subtract", { raw("Upright", v3(2, 0.12, 2), CFrame.identity), raw("Upright", v3(1.8, 1, 1.8), CFrame.identity) })
end)
define("Wake", 60, function(): BasePart
	local outer = combine("union", {
		raw("Upright", v3(2, 0.16, 2), CFrame.identity),
		raw("Upright", v3(1.3, 0.16, 1.3), CFrame.new(0, 0, -0.9)),
		raw("Upright", v3(0.7, 0.16, 0.7), CFrame.new(0.1, 0, -1.6)),
	})
	return combine("subtract", { outer, raw("Upright", v3(1.55, 1, 1.55), CFrame.new(0, 0, 0.05)) })
end)

define("Lily", 60, function(): BasePart
	local notch = CFrame.new(0, 0, -1) * CFrame.Angles(0, math.rad(45), 0)
	return combine("subtract", { raw("Upright", v3(2, 0.16, 2), CFrame.identity), raw("Block", v3(0.7, 1, 0.7), notch) })
end)

local POOLS = 3
local HALF_SIDE = CFrame.Angles(0, math.pi / 24, 0) -- cylinders have 24 sides

-- Round-ish outlines about 20 wide and 1 high, top at y 0: a disc with six lobes, no two alike.
for variant = 1, POOLS do
	define(`Pool{variant}`, 40, function(): BasePart
		local rng = Random.new(variant * 17)
		local parts: { BasePart } = {
			raw("Upright", v3(16, 1, 16), CFrame.new(0, -0.5, 0)),
			raw("Upright", v3(16, 1, 16), CFrame.new(0, -0.5, 0) * HALF_SIDE),
		}
		for index = 1, 6 do
			local size = rng:NextNumber(7, 10.5)
			local angle = (index + rng:NextNumber(-0.22, 0.22)) / 6 * 2 * math.pi
			local reach = 10 - size / 2 + rng:NextNumber(-0.8, 0.4)
			table.insert(parts, raw("Upright", v3(size, 1, size), CFrame.new(math.sin(angle) * reach, -0.5, math.cos(angle) * reach)))
		end
		return combine("union", parts)
	end)
end

-- Falling water: a level run, a round lip, a straight drop --------------------------

local THICK = 0.7
local RUN = 3
local BELOW = 0.9 -- how far a strand reaches below the basin

type Profile = { radius: number, lean: number, length: number, drop: number } -- lean in degrees, 90 = straight down

-- `reach` = level distance between lip and basin.
local function profileOf(drop: number, reach: number): Profile
	local radius = math.clamp(drop * 0.3, 0.9, 4)
	if reach <= radius then
		radius = math.max(reach, 0.9)
		return { radius = radius, lean = 90, length = math.max(drop - radius, 0.2), drop = drop }
	end
	local low, high = 15, 90
	for _ = 1, 20 do
		local lean = math.rad((low + high) / 2)
		local lands = radius * math.sin(lean) + (drop - radius * (1 - math.cos(lean))) / math.tan(lean)
		if lands > reach then
			low = (low + high) / 2
		else
			high = (low + high) / 2
		end
	end
	local degrees = math.round(high)
	local lean = math.rad(degrees)
	return { radius = radius, lean = degrees, length = math.max((drop - radius * (1 - math.cos(lean))) / math.sin(lean), 0.2), drop = drop }
end

-- End of the lip, the way down and the way out of the sheet; origin = lip, front (-Z) = downstream.
local function slopeOf(profile: Profile): (Vector3, Vector3, Vector3)
	local lean, radius = math.rad(profile.lean), profile.radius
	local start = v3(0, radius * (math.cos(lean) - 1), -radius * math.sin(lean))
	return start, v3(0, -math.sin(lean), -math.cos(lean)), v3(0, math.cos(lean), -math.sin(lean))
end

-- One strand, 2 wide. `side` 1 or -1: which way it narrows, so that neighbours cross each other.
local function strandKey(profile: Profile, side: number): string
	local radius, length = math.round(profile.radius * 10) / 10, math.round(profile.length * 10) / 10
	local key = `Strand {radius} {profile.lean} {length} {side}`
	return define(key, 100, function(): BasePart -- 100: the long edges are shaded round, a flat ribbon looks like a pillow
		local lean = math.rad(profile.lean)
		local exact: Profile = { radius = radius, lean = profile.lean, length = length, drop = profile.drop }
		local start, down, out = slopeOf(exact)
		local reach = radius * 4 + 4
		local center = CFrame.new(0, -radius, 0)
		local lip = combine("subtract", {
			raw("Side", v3(2, radius * 2, radius * 2), center),
			raw("Side", v3(3, (radius - THICK) * 2, (radius - THICK) * 2), center),
			raw("Block", v3(3, reach, reach), center * CFrame.new(0, 0, reach / 2)),
			raw("Block", v3(3, reach, reach), center * CFrame.Angles(math.pi / 2 - lean, 0, 0) * CFrame.new(0, -reach / 2, 0)),
		})
		local long = length + BELOW
		local ribbon = combine("union", {
			raw("Block", v3(2, THICK, RUN), CFrame.new(0, -THICK / 2, RUN / 2 - 0.02)),
			lip,
			raw("Block", v3(2, THICK, long + 0.04), CFrame.new(start + down * (long / 2 - 0.02) - out * (THICK / 2)) * CFrame.Angles(-lean, 0, 0)),
		})
		local tall = profile.drop + BELOW
		local tilt = math.atan(0.44 / tall) * side
		local cutter = raw("Block", v3(2, tall * 2 + 8, 400), CFrame.new(0, -tall / 2, 0) * CFrame.Angles(0, 0, tilt))
		return combine("intersect", { ribbon, cutter })
	end)
end

-- Beams ---------------------------------------------------------------------------

-- `tangent` = the way the water runs, `across` = the direction in which the Beam is wide.
local function anchor(carrier: BasePart, name: string, position: Vector3, tangent: Vector3, across: Vector3): Attachment
	local second = if BEAM_WIDTH_AXIS == "Y" then across else across:Cross(tangent)
	local attachment = Instance.new("Attachment")
	attachment.Name = name
	attachment.CFrame = carrier.CFrame:ToObjectSpace(CFrame.fromMatrix(position, tangent.Unit, second.Unit))
	attachment.Parent = carrier
	return attachment
end

type StreakSpec = { width0: number, width1: number, curve0: number, curve1: number, tile: number, speed: number, segments: number, clear: number }

local function streakBeam(carrier: BasePart, name: string, from: Attachment, to: Attachment, spec: StreakSpec, color: Color3)
	local beam = Instance.new("Beam")
	beam.Name = name
	beam.Attachment0 = from
	beam.Attachment1 = to
	beam.CurveSize0 = spec.curve0
	beam.CurveSize1 = spec.curve1
	beam.Width0 = spec.width0
	beam.Width1 = spec.width1
	beam.FaceCamera = false
	beam.Segments = spec.segments
	beam.Texture = SMOKE
	beam.TextureMode = Enum.TextureMode.Wrap
	beam.TextureLength = spec.tile
	beam.TextureSpeed = spec.speed / spec.tile -- `speed` in studs per second
	beam.LightInfluence = 1
	beam.LightEmission = 0.1
	beam.Color = ColorSequence.new(color)
	beam.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.12, spec.clear),
		NumberSequenceKeypoint.new(0.9, spec.clear),
		NumberSequenceKeypoint.new(1, 1),
	})
	beam.Parent = carrier
end

-- Handles of the Bezier curve that keeps `lift` studs above the sheet best. Below it is worse than too high.
local function fitHandles(profile: Profile, lift: number): (Vector3, Vector3, Vector3, number, number)
	local start, down, out = slopeOf(profile)
	local lean, radius = math.rad(profile.lean), profile.radius
	local from = v3(0, lift, 0)
	local to = start + down * profile.length + out * lift
	local best, best0, best1 = math.huge, 0, 0
	local whole = radius + profile.length
	for first = 1, 14 do
		for second = 0, 14 do
			local size0, size1 = first / 14 * whole * 0.9, second / 14 * whole * 0.95
			local p1, p2 = from + v3(0, 0, -size0), to - down * size1
			local worst = 0
			for step = 1, 11 do
				local t = step / 12
				local s = 1 - t
				local point = from * (s * s * s) + p1 * (3 * s * s * t) + p2 * (3 * s * t * t) + to * (t * t * t)
				local angle = math.atan2(-point.Z, point.Y + radius)
				local height = if angle < lean and point.Y > -radius
					then math.sqrt(point.Z * point.Z + (point.Y + radius) ^ 2) - radius
					else (point - start):Dot(out)
				local miss = height - lift
				worst = math.max(worst, if miss < 0 then -miss * 3 else miss)
			end
			if worst < best then
				best, best0, best1 = worst, size0, size1
			end
		end
	end
	return from, to, down, best0, best1
end

-- Particles -------------------------------------------------------------------------

type SpraySpec = {
	texture: string, rate: number, life: number, speed: number, pull: number, spread: number,
	size0: number, size1: number, clear: number, color: Color3,
}

local function spray(parent: Instance, name: string, at: CFrame, area: Vector3, spec: SpraySpec)
	local carrier = Kit.carrier(parent, name, at, area)
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = "Emitter"
	emitter.Texture = spec.texture
	emitter.Color = ColorSequence.new(spec.color)
	emitter.LightInfluence = 1
	emitter.LightEmission = 0.1
	emitter.EmissionDirection = Enum.NormalId.Top
	emitter.SpreadAngle = Vector2.new(spec.spread, spec.spread)
	emitter.Rate = spec.rate
	emitter.Lifetime = NumberRange.new(spec.life * 0.75, spec.life)
	emitter.Speed = NumberRange.new(spec.speed * 0.7, spec.speed)
	emitter.Acceleration = v3(0, spec.pull, 0)
	emitter.Rotation = NumberRange.new(0, 360)
	emitter.RotSpeed = NumberRange.new(-12, 12)
	emitter.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, spec.size0), NumberSequenceKeypoint.new(1, spec.size1) })
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.2, spec.clear),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.Parent = carrier
end

-- Pool -------------------------------------------------------------------------------

export type PoolSpec = {
	at: Vector3, -- middle of the surface
	radiusX: number,
	radiusZ: number?,
	yaw: number?, -- degrees
	variant: number?, -- outline 1..3, default by chance
	rim: number?, -- width of the light edge, default 1.2
	deep: boolean?, -- darker middle, default true
	ripples: number?, -- default 2
	lilies: number?, -- default 0
	stones: number?, -- rocks on the edge, default 0
	palettes: { Palette }?, -- of the rocks
	look: WaterLook?,
	rng: Random,
}

-- Light rim, water, two darker steps to the middle: all opaque, stacked like paper.
local function poolLayers(parent: Instance, at: CFrame, radius: Vector2, variant: number, rim: number, deep: boolean, look: WaterLook): BasePart
	local key = `Pool{variant}`
	local function layer(name: string, x: number, z: number, top: number, height: number, color: Color3, turn: number): BasePart
		-- Turned a little, so the lines inside do not just repeat the outline.
		local frame = at * CFrame.new(0, top, 0) * CFrame.Angles(0, math.rad(turn), 0)
		return calm(carved(parent, name, key, v3(x / 10, height, z / 10), frame, color))
	end
	layer("PoolRim", radius.X + rim, radius.Y + rim, -0.16, 1.6, look.rim, 0)
	local water = layer("PoolWater", radius.X, radius.Y, 0, 0.8, look.light, 0)
	if deep then
		layer("PoolMiddle", radius.X * 0.8, radius.Y * 0.8, 0.12, 0.3, look.water, 9)
		layer("PoolDeep", radius.X * 0.5, radius.Y * 0.5, 0.24, 0.3, look.deep, -14)
	end
	return water
end

function Cascade.pool(context: Context, parent: Instance, spec: PoolSpec): Model
	local model = Kit.model(parent, "Pool")
	local rng, look = spec.rng, spec.look or Cascade.WATER
	local at = Kit.at(context.origin + spec.at, spec.yaw or rng:NextNumber(0, 360))
	local radius = Vector2.new(spec.radiusX, spec.radiusZ or spec.radiusX)
	local water = poolLayers(model, at, radius, spec.variant or rng:NextInteger(1, POOLS), spec.rim or 1.2, spec.deep ~= false, look)

	local function place(reach: number, angle: number, up: number): CFrame
		return at * CFrame.new(math.sin(angle) * radius.X * reach, up, math.cos(angle) * radius.Y * reach) * CFrame.Angles(0, angle, 0)
	end
	-- They dip under the surface and come back, which looks like rings that run out.
	for index = 1, spec.ripples or 2 do
		local size = math.min(radius.X, radius.Y) * rng:NextNumber(0.12, 0.24)
		local ring = carved(model, `Ripple_0{index}`, "Ripple", v3(size, 1, size), place(rng:NextNumber(0.2, 0.6), index * 2.4, 0.26), look.pale)
		calm(ring)
		Lively.move(ring, { motion = "bob", amount = 0.14, seconds = 2.2 + index * 0.7, range = 110 })
	end
	for index = 1, spec.lilies or 0 do
		local size = rng:NextNumber(0.9, 1.7)
		local frame = place(rng:NextNumber(0.62, 0.84), index * 2.1 + rng:NextNumber(0, 0.7), 0.3)
		local lily = Kit.model(model, `Lily_0{index}`)
		local leaf = carved(lily, "Leaf", "Lily", v3(size, 1.4, size), frame, if index % 2 == 0 then rgb(110, 214, 170) else rgb(140, 226, 180))
		calm(leaf)
		if index % 2 == 1 then
			local bloom = frame * CFrame.new(size * 0.25, 0.3, size * 0.2)
			Kit.carved(lily, "Bloom", "FlowerHead", v3(0.42, 0.9, 0.42), bloom, rgb(255, 190, 210)).CastShadow = false
			Kit.part(lily, "BloomHeart", "Upright", v3(0.4, 0.3, 0.4), bloom * CFrame.new(0, 0.14, 0), Kit.CREAM).CastShadow = false
		end
		Kit.setPivot(lily, leaf, frame)
		Lively.move(lily, { motion = "bob", amount = 0.08, seconds = 3 + index % 3 * 0.6, range = 90 })
	end
	local palettes = spec.palettes or { Rocks.LILAC, Rocks.MAUVE }
	for index = 1, spec.stones or 0 do
		local width = rng:NextNumber(1.6, 4)
		local frame = place(1.04, index / (spec.stones or 1) * 2 * math.pi + rng:NextNumber(-0.3, 0.3), -width * 0.16)
		local kind = if index % 3 == 0 then "Boulder" else "Loaf"
		Rocks.put(model, string.format("Stone_%02d", index), kind, frame, width / Rocks.sizeOf(kind).X, Kit.shade(palettes[index % #palettes + 1], rng), { moss = width > 2.6 })
	end
	Kit.setPivot(model, water, at)
	Kit.breathe(context, 40)
	return model
end

-- Waterfall ----------------------------------------------------------------------------

export type FallSpec = {
	points: { Vector3 }, -- lip, basin, lip, basin ... from the top to the bottom, 1 to 4 pairs; heights of the water
	widths: { number }, -- one per pair, the last one counts for all that follow
	yaw: number?, -- direction of the flow, only needed where a basin lies exactly below its lip
	pool: boolean?, -- pool at the very bottom, default true; false where a lake is
	rocks: boolean?, -- rocks that frame lips and basins, default true
	palettes: { Palette }?,
	look: WaterLook?,
	name: string?,
	rng: Random,
}

-- What one tier may use, by the number of tiers. Keeps every fall below 60 parts and 12 beams.
local BUDGET = {
	{ strands = 9, streaks = 3, foam = 8, beams = 5, moss = true, feet = true },
	{ strands = 9, streaks = 3, foam = 6, beams = 5, moss = true, feet = true },
	{ strands = 6, streaks = 2, foam = 4, beams = 4, moss = false, feet = true },
	{ strands = 5, streaks = 1, foam = 3, beams = 3, moss = false, feet = false }, -- no rocks beside the basins
}
local FORWARD = { 0, 0.36, 0.72 } -- depth of a strand in the sheet; neighbours never share one
local FALL_SPEED = 20 -- studs per second

local function flat(vector: Vector3): Vector3
	return v3(vector.X, 0, vector.Z)
end

local function buildTier(context: Context, model: Model, carrier: BasePart, frame: CFrame, profile: Profile, width: number, tier: number, tiers: number, spec: FallSpec)
	local budget, rng, look = BUDGET[tiers], spec.rng, spec.look or Cascade.WATER
	local start, down, out = slopeOf(profile)
	local lean = math.rad(profile.lean)
	local tones = { look.water, look.light, look.deep, look.pale, look.water, look.light, look.water, look.pale, look.deep }

	-- Strands of different width side by side, each wider than its share, so that they overlap.
	local count = math.clamp(math.round(width / 2.4), 5, budget.strands)
	local shares: { number }, total = {}, 0
	for index = 1, count do
		shares[index] = rng:NextNumber(0.65, 1.45)
		total += shares[index]
	end
	local passed = -width / 2
	local fronts: { { x: number, width: number } } = {}
	local tone = rng:NextInteger(0, #tones - 1)
	for index = 1, count do
		local own = shares[index] / total * width
		local x = passed + own / 2
		passed += own
		local depth = FORWARD[index % 3 + 1]
		-- The front ones also lie a little higher, otherwise the level runs would flicker.
		local at = frame * CFrame.new(x, depth * 0.3, -depth)
		local key = strandKey(profile, if index % 2 == 0 then 1 else -1)
		local color = tones[(index + tone) % #tones + 1]
		calm(carved(model, string.format("Strand_%d_%02d", tier, index), key, v3(own * 1.36 / 2, 1, 1), at, color))
		if index % 3 == 2 then
			table.insert(fronts, { x = x, width = own })
		end
	end

	-- Long white streaks on the strands in front, each at another height.
	for index = 1, math.min(budget.streaks, #fronts) do
		local strand = fronts[index]
		local long = profile.length * rng:NextNumber(0.3, 0.55)
		local middle = start + down * (long * 0.55 + (profile.length - long * 1.1) * rng:NextNumber()) + out * 0.02
		local at = frame * CFrame.new(strand.x + rng:NextNumber(-0.15, 0.15) * strand.width, FORWARD[3] * 0.3, -FORWARD[3]) * CFrame.new(middle) * CFrame.Angles(-lean, 0, 0)
		calm(carved(model, `Streak_{tier}_{index}`, "Streak", v3(math.clamp(strand.width * 0.3, 0.3, 1.2), 0.8, long / 4), at, look.foam))
	end

	-- Moving streaks above everything.
	local lift = FORWARD[3] + 0.25
	local from, to, way, size0, size1 = fitHandles(profile, lift)
	local across = frame.RightVector
	local whole = profile.radius + profile.length
	for index = 1, budget.beams do
		local x = ((index - 0.5) / budget.beams - 0.5) * width
		local shift = CFrame.new(x, index % 2 * 0.12, -(index % 2) * 0.12)
		local first = anchor(carrier, `Lip_{tier}_{index}`, frame * shift * from, frame:VectorToWorldSpace(v3(0, 0, -1)), across)
		local second = anchor(carrier, `Basin_{tier}_{index}`, frame * shift * to, frame:VectorToWorldSpace(way), across)
		local wide = width / budget.beams * rng:NextNumber(1, 1.35)
		streakBeam(carrier, `Flow_{tier}_{index}`, first, second, {
			width0 = wide * 0.85,
			width1 = wide * 1.1,
			curve0 = size0,
			curve1 = size1,
			tile = math.clamp(whole * 0.45, 5, 22) * rng:NextNumber(0.85, 1.2),
			speed = FALL_SPEED * rng:NextNumber(0.8, 1.2),
			segments = 18,
			clear = 0.25,
		}, look.foam)
	end

	-- A thick line of foam where the water lands, bent around the front of the sheet.
	local landing = start + down * profile.length
	for index = 1, budget.foam do
		local share = if budget.foam > 1 then (index - 1) / (budget.foam - 1) * 2 - 1 else 0
		local size = math.clamp(width / budget.foam * 0.46, 0.55, 1.9) * rng:NextNumber(0.9, 1.3) * (1 - math.abs(share) * 0.2)
		local bend = (1 - share * share) * math.min(width * 0.12, 2.4)
		local at = frame * CFrame.new(landing + v3(share * width * 0.54, 0.15, -0.6 - bend)) * CFrame.Angles(0, math.rad(-share * 28 + rng:NextNumber(-12, 12)), 0)
		local foam = carved(model, `Foam_{tier}_{index}`, "Foam", v3(size, size * 0.95, size), at, if index % 3 == 0 then look.pale else look.foam)
		calm(foam)
		Lively.move(foam, { motion = "bob", amount = 0.22 + size * 0.14, seconds = 1.2 + index * 0.37 % 0.9, range = 200 })
	end

	if spec.rocks ~= false then
		local palettes = spec.palettes or { Rocks.LILAC, Rocks.MAUVE }
		local size = math.clamp(width * 0.32, 3, 8)
		for _, side in { -1, 1 } do
			local suffix = if side < 0 then "Left" else "Right"
			local large = size * rng:NextNumber(0.85, 1.25)
			local kind = if (side < 0) == (tier % 2 == 0) then "Tooth" else "Boulder"
			local shape = Rocks.sizeOf(kind)
			local scale = large / shape.X
			local lipAt = frame * CFrame.new(side * (width / 2 + large * 0.34), -shape.Y * scale * 0.55, 0.4) * CFrame.Angles(0, rng:NextNumber(0, 6), 0)
			Rocks.put(model, `LipRock_{tier}_{suffix}`, kind, lipAt, scale, Kit.shade(palettes[tier % #palettes + 1], rng), { moss = budget.moss })
			if not budget.feet then
				continue
			end
			local small = large * 0.8
			local footAt = frame * CFrame.new(landing + v3(side * (width / 2 + small * 0.5), -small * 0.16, 0.6)) * CFrame.Angles(0, rng:NextNumber(0, 6), 0)
			Rocks.put(model, `FootRock_{tier}_{suffix}`, "Loaf", footAt, small / Rocks.sizeOf("Loaf").X, Kit.shade(palettes[(tier + 1) % #palettes + 1], rng))
		end
	end
	Kit.breathe(context, 120)
end

function Cascade.fall(context: Context, parent: Instance, spec: FallSpec): Model
	local tiers = #spec.points // 2
	assert(tiers >= 1 and tiers <= #BUDGET and #spec.points % 2 == 0, "a fall needs 1 to 4 pairs of lip and basin")
	local model = Kit.model(parent, spec.name or "Fall")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent -- a landmark from afar
	local rng, look = spec.rng, spec.look or Cascade.WATER
	local top = CFrame.new(context.origin + spec.points[1])
	local carrier = Kit.carrier(model, "Flow", top)

	local landed: { { at: Vector3, frame: CFrame, width: number, drop: number } } = {}
	for tier = 1, tiers do
		local lip, basin = context.origin + spec.points[tier * 2 - 1], context.origin + spec.points[tier * 2]
		local width = spec.widths[math.min(tier, #spec.widths)]
		local way = flat(basin - lip)
		if way.Magnitude < 0.1 then
			way = if spec.yaw then CFrame.Angles(0, math.rad(spec.yaw), 0).LookVector else flat(spec.points[#spec.points] - spec.points[1])
		end
		way = if way.Magnitude < 0.1 then v3(0, 0, -1) else way.Unit
		local frame = CFrame.lookAt(lip, lip + way)
		local drop = lip.Y - basin.Y
		assert(drop >= 1, `tier {tier} of a fall does not go down`)
		buildTier(context, model, carrier, frame, profileOf(drop, flat(basin - lip).Magnitude), width, tier, tiers, spec)
		table.insert(landed, { at = basin, frame = frame, width = width, drop = drop })

		local after = spec.points[tier * 2 + 1]
		if after then
			-- The basin on the ledge ends right at the next lip, its strands cover the edge.
			local target = context.origin + after
			if math.abs(target.Y - basin.Y) > 0.6 then
				Kit.warn(context, `fall: basin {tier} and the lip after it differ in height`)
			end
			local gap = flat(target - basin)
			local nextWidth = spec.widths[math.min(tier + 1, #spec.widths)]
			local ahead = if gap.Magnitude > 0.5 then gap.Unit else way
			local long = gap.Magnitude + 4
			local middle = v3(target.X, basin.Y - 0.12, target.Z) - ahead * (long / 2 - 0.2)
			local radius = Vector2.new(math.max(width, nextWidth) * 0.62 + 1, long / 2)
			poolLayers(model, CFrame.lookAt(middle, middle + ahead), radius, tier % POOLS + 1, 0.8, false, look)
		end
	end

	local last = landed[tiers]
	if spec.pool ~= false then
		local radius = last.width * 0.8 + 2
		local center = last.at + last.frame.LookVector * radius * 0.45 - v3(0, 0.3, 0) -- the darker middle lies 0.24 higher
		poolLayers(model, CFrame.lookAt(center, center + last.frame.LookVector), Vector2.new(radius, radius * 0.85), 1, 1.4, true, look)
	end

	local wide = last.width
	local strength = math.clamp(wide / 14, 0.6, 1.6)
	local foot = CFrame.new(last.at + last.frame.LookVector * 1.6) * last.frame.Rotation
	spray(model, "Mist", foot * CFrame.new(0, 1, 0), v3(wide * 0.9, 0.5, 2.5), {
		texture = SMOKE, rate = 7 * strength, life = 2.6, speed = 3.4, pull = -0.5, spread = 28,
		size0 = 2.5 * strength, size1 = 7.5 * strength, clear = 0.68, color = look.foam,
	})
	spray(model, "Drops", foot * CFrame.new(0, 0.6, 0), v3(wide * 0.8, 0.4, 1.5), {
		texture = SPARKLE, rate = 9 * strength, life = 0.85, speed = 12, pull = -30, spread = 30,
		size0 = 0.45, size1 = 0.2, clear = 0.15, color = look.foam,
	})
	if tiers > 1 then
		local first = landed[1]
		spray(model, "LedgeMist", first.frame.Rotation + first.at + first.frame.LookVector + v3(0, 0.8, 0), v3(first.width * 0.8, 0.4, 1.5), {
			texture = SMOKE, rate = 4, life = 1.8, speed = 2.6, pull = -0.5, spread = 24,
			size0 = 1.6, size1 = 4.2, clear = 0.72, color = look.foam,
		})
	end
	Kit.setPivot(model, carrier, CFrame.new(last.at) * last.frame.Rotation)
	return model
end

-- Brook ------------------------------------------------------------------------------------

export type BrookOptions = {
	rng: Random,
	name: string?,
	-- "terrain" (default): the water lies on the ground below the line and never runs uphill.
	-- "points": the heights of the points are the water, for a bed that is carved into the terrain.
	-- "none": like "points", and the stones do not look for ground either (contact sheet).
	ground: string?,
	stones: number?, -- rocks per 10 studs of bank, both sides together; default 3
	inWater: number?, -- stones with a foam ring, per 10 studs; default 0.5
	stepping: { number }?, -- 0..1 along the brook: rows of stepping stones across
	beams: number?, -- most moving streaks, default 10
	palettes: { Palette }?,
	look: WaterLook?,
	rules: Rules?, -- keeps rocks off paths and out of catch spots
}

type Sample = { at: Vector3, width: number } -- local, at.Y = water

local FALLS_WITHIN = 0.8 -- a level reach ends when the ground has dropped by this
local EDGE = 0.8 -- light shore on each side

-- One level piece: bars along the line and a disc in every bend, joined, so nothing overlaps and no bend has a gap.
local function reachPart(context: Context, samples: { Sample }, first: number, last: number, top: number, thickness: number, extra: number, ahead: number): BasePart
	local parts: { BasePart } = {}
	local height = context.origin.Y + top - thickness / 2
	local function world(index: number): Vector3
		local at = samples[index].at
		return v3(context.origin.X + at.X, height, context.origin.Z + at.Z)
	end
	for index = first, last - 1 do
		local from, to = world(index), world(index + 1)
		local way = (to - from).Unit
		local tip = if index == last - 1 then ahead else 0
		local width = (samples[index].width + samples[index + 1].width) / 2 + extra
		local size = v3(width, thickness, (to - from).Magnitude + 0.1 + tip)
		table.insert(parts, raw("Block", size, CFrame.lookAt((from + to) / 2 + way * (tip / 2), to + way * 5)))
		local wide = samples[index].width + extra
		table.insert(parts, raw("Upright", v3(wide, thickness, wide), CFrame.new(from)))
	end
	return combine("union", parts)
end

function Cascade.brook(context: Context, parent: Instance, points: { Vector3 }, width: number, options: BrookOptions): ({ Vector3 }, Model)
	local model = Kit.model(parent, options.name or "Brook")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Default -- long, may stream in piece by piece
	local rng, look = options.rng, options.look or Cascade.WATER
	local ground = options.ground or "terrain"
	local palettes = options.palettes or { Rocks.LILAC, Rocks.MAUVE }

	-- The line, its heights and widths.
	local samples: { Sample } = {}
	local level = math.huge
	local wobble = rng:NextNumber(0, 6)
	for index, point in Big.curve(points, math.clamp(width * 0.7, 2.5, 6)) do
		local y = point.Y
		if ground == "terrain" then
			local below: Vector3 = Kit.ground(context, point.X, point.Z)
			y = below.Y - context.origin.Y + 0.25
			if y > level + 1.5 then
				Kit.warn(context, `brook: the ground rises at {math.round(point.X)}, {math.round(point.Z)}`)
			end
		end
		level = math.min(level, y)
		table.insert(samples, { at = v3(point.X, level, point.Z), width = width * (1 + 0.12 * math.sin(index * 0.9 + wobble)) })
	end
	assert(#samples >= 2, "a brook needs at least two points")

	local result: { Vector3 } = {}
	local beamsLeft = options.beams or 10
	local first, number = 1, 0
	local previous: { top: number }? = nil
	local primary: BasePart? = nil
	while first < #samples do
		local start = samples[first].at
		local last = first + 1
		local long = flat(samples[last].at - start).Magnitude
		while last < #samples and (long < width * 0.9 or start.Y - samples[last].at.Y < FALLS_WITHIN) do
			last += 1
			long += flat(samples[last].at - samples[last - 1].at).Magnitude
		end
		number += 1
		local top = start.Y - math.min((start.Y - samples[last].at.Y) * 0.25, 0.25)
		local drop = start.Y - samples[last].at.Y
		local thickness = math.clamp(drop + 0.9, 1.2, 5)

		local edge = reachPart(context, samples, first, last, top - 0.15, thickness, EDGE * 2, 0)
		local water = reachPart(context, samples, first, last, top, thickness, 0, 0.12)
		for _, item in { { part = edge, name = "Edge", color = look.rim }, { part = water, name = "Water", color = look.water } } do
			local part = item.part
			if part:IsA("PartOperation") then
				part.UsePartColor = true
				part.SmoothingAngle = 40
			end
			styled(part, string.format("%s_%02d", item.name, number), part.Size, part.CFrame, item.color, {})
			calm(part).Parent = model
		end
		primary = primary or water

		-- Down from the reach before: three rounded lips of different width and depth, foam below.
		if previous then
			local fall = previous.top - top
			local here = context.origin + v3(start.X, previous.top, start.Z)
			local way = flat(start - samples[first - 1].at).Unit
			local frame = CFrame.lookAt(here, here + way)
			if fall > 0.3 then
				local wide = samples[first].width
				for index, strand in { { x = -0.31, w = 0.42, z = 1 }, { x = 0.02, w = 0.44, z = 1.35 }, { x = 0.32, w = 0.4, z = 0.85 } } do
					local size = v3(strand.w * wide, fall + 0.3, strand.z * math.clamp(fall * 0.6, 0.6, 1.8))
					local at = frame * CFrame.new(strand.x * wide, 0.08 + 0.07 * (index % 2), 0.05)
					calm(carved(model, `Step_{number}_{index}`, "Step", size, at, if index == 2 then look.pale else look.light))
				end
				for index, x in { -0.27, 0.24 } do
					local size = math.clamp(wide * 0.13, 0.4, 1.1) * rng:NextNumber(0.85, 1.2)
					local at = frame * CFrame.new(x * wide, -fall + 0.08, -math.clamp(fall * 0.8, 0.8, 2.6)) * CFrame.Angles(0, rng:NextNumber(-0.4, 0.4), 0)
					local foam = calm(carved(model, `StepFoam_{number}_{index}`, "Foam", v3(size, size * 0.8, size), at, look.foam))
					if fall > 1.2 then
						Lively.move(foam, { motion = "bob", amount = 0.16, seconds = 1.3 + index * 0.3, range = 110 })
					end
				end
			end
		end

		-- Streaks that run with the water, each over a stretch without a sharp bend.
		local from = first
		while from < last and beamsLeft > 0 do
			local to = from + 1
			local begin = flat(samples[from + 1].at - samples[from].at).Unit
			while to < last and to - from < 5 and flat(samples[to + 1].at - samples[to].at).Unit:Dot(begin) > 0.6 do
				to += 1
			end
			local chord = flat(samples[to].at - samples[from].at).Magnitude
			if chord > 5 then
				beamsLeft -= 1
				local finish = flat(samples[to].at - samples[to - 1].at).Unit
				local height = context.origin.Y + top + 0.14
				local a = v3(context.origin.X + samples[from].at.X, height, context.origin.Z + samples[from].at.Z)
				local b = v3(context.origin.X + samples[to].at.X, height, context.origin.Z + samples[to].at.Z)
				local one = anchor(water, `From_{from}`, a, begin, begin:Cross(Vector3.yAxis))
				local two = anchor(water, `To_{from}`, b, finish, finish:Cross(Vector3.yAxis))
				streakBeam(water, `Flow_{from}`, one, two, {
					width0 = width * 0.7, width1 = width * 0.7, curve0 = chord / 3, curve1 = chord / 3,
					tile = 9, speed = 5, segments = 12, clear = 0.45,
				}, look.foam)
			end
			from = to
		end
		for index = first, last - 1 do
			table.insert(result, v3(samples[index].at.X, top, samples[index].at.Z))
		end
		previous = { top = top }
		first = last
		Kit.breathe(context, 150)
	end
	local ending = samples[#samples].at
	table.insert(result, v3(ending.X, (previous :: any).top, ending.Z))

	-- Stones. `result` now holds the true surface at every sample.
	local function stone(name: string, kind: string, x: number, y: number, z: number, size: number, bury: number, moss: number)
		local palette, scale = palettes[rng:NextInteger(1, #palettes)], size / Rocks.sizeOf(kind).X
		if ground == "none" then
			local at = Kit.at(context.origin + v3(x, y - Rocks.sizeOf(kind).Y * scale * bury, z), rng:NextNumber(0, 360))
			Rocks.put(model, name, kind, at, scale, Kit.shade(palette, rng), { moss = rng:NextNumber() < moss })
		else
			Rocks.place(context, model, name, kind, x, z, scale, palette, rng, { bury = bury, moss = moss })
		end
	end
	local rules = options.rules
	local bankLeft, waterLeft, side = 0, 0.5, 1
	local count = 0
	for index = 1, #samples - 1 do
		local here, after = samples[index].at, samples[index + 1].at
		local way = flat(after - here)
		local share = way.Magnitude / 10
		way = way.Unit
		local right = way:Cross(Vector3.yAxis)
		local surface = result[index].Y
		bankLeft += share * (options.stones or 3)
		waterLeft += share * (options.inWater or 0.5)
		while bankLeft >= 1 do
			bankLeft -= 1
			side = if rng:NextNumber() < 0.75 then -side else side -- mostly in turn, sometimes a pair
			local size = 0.8 + 2.6 * rng:NextNumber() ^ 1.8
			local place = here:Lerp(after, rng:NextNumber()) + right * side * (samples[index].width / 2 + EDGE * 0.6 + size * 0.22)
			local kind = if size > 2.2 and rng:NextNumber() < 0.5 then "Boulder" else "Loaf"
			if rules == nil or Kit.isFree(rules, place.X, place.Z, size / 2) then
				count += 1
				stone(string.format("BankStone_%03d", count), kind, place.X, surface, place.Z, size, 0.28, 0.45)
			end
		end
		if waterLeft >= 1 then
			waterLeft -= 1
			local size = width * rng:NextNumber(0.18, 0.28)
			local place = here:Lerp(after, 0.5) + right * width * rng:NextNumber(-0.24, 0.24)
			local at = context.origin + v3(place.X, surface, place.Z)
			local scale = size / Rocks.sizeOf("Loaf").X
			count += 1
			Rocks.put(model, string.format("BrookStone_%03d", count), "Loaf", Kit.at(at - v3(0, size * 0.18, 0), rng:NextNumber(0, 360)), scale, Kit.shade(palettes[1], rng))
			local wake = CFrame.lookAt(at + v3(0, 0.05, 0), at + v3(0, 0.05, 0) + way)
			calm(carved(model, string.format("Wake_%03d", count), "Wake", v3(size * 0.66, 1, size * 0.72), wake, look.foam))
		end
	end
	for row, share in options.stepping or {} do
		local index = math.clamp(math.round(share * (#samples - 1)) + 1, 1, #samples - 1)
		local here = samples[index]
		local right = flat(samples[index + 1].at - here.at).Unit:Cross(Vector3.yAxis)
		local slabs = math.max(math.ceil((here.width + 3) / 3.1), 2)
		for slab = 1, slabs do
			local reach = ((slab - 0.5) / slabs - 0.5) * (here.width + 3)
			local at = context.origin + v3(here.at.X, result[index].Y - 0.45, here.at.Z) + right * reach
			local scale = v3(0.52, 1.1, 0.56) * rng:NextNumber(0.94, 1.1)
			Rocks.put(model, `SteppingStone_{row}_{slab}`, "Slab", Kit.at(at, rng:NextNumber(0, 360)), scale, Kit.shade(palettes[1], rng), { solid = true })
		end
	end
	Kit.setPivot(model, primary :: BasePart, CFrame.new(context.origin + result[1]))
	return result, model
end

-- Contact sheet -------------------------------------------------------------------------------

-- The functions above take points local to the origin; the sheet hands over a world frame.
local function toLocal(context: Context, cframe: CFrame, points: { Vector3 }, scale: number): { Vector3 }
	local list: { Vector3 } = {}
	for _, point in points do
		table.insert(list, cframe * (point * scale) - context.origin)
	end
	return list
end

local function fallItem(name: string, points: { Vector3 }, widths: { number }): Rocks.CatalogItem
	return {
		name = name,
		build = function(context: Context, parent: Instance, cframe: CFrame, scale: number, palette: Palette, rng: Random): Instance
			local wide: { number } = {}
			for _, width in widths do
				table.insert(wide, width * scale)
			end
			return Cascade.fall(context, parent, { points = toLocal(context, cframe, points, scale), widths = wide, palettes = { palette }, rng = rng, name = name })
		end,
	}
end

Cascade.catalog = {
	fallItem("FallSingle", { v3(0, 18, 3), v3(0, 0.6, -2) }, { 12 }),
	fallItem("FallThreeTiers", { v3(0, 40, 14), v3(0, 24, 9), v3(0, 24, 4), v3(0, 12, -1), v3(0, 12, -6), v3(0, 0.6, -11) }, { 8, 12, 17 }),
	{
		name = "Brook",
		build = function(context: Context, parent: Instance, cframe: CFrame, scale: number, palette: Palette, rng: Random): Instance
			local line = { v3(-2, 5, 24), v3(5, 4.4, 14), v3(3, 2.6, 4), v3(-6, 2.2, -4), v3(-3, 0.8, -14), v3(6, 0.6, -24) }
			local _, model = Cascade.brook(context, parent, toLocal(context, cframe, line, scale), 7 * scale, {
				rng = rng, ground = "none", palettes = { palette }, stepping = { 0.7 },
			})
			return model
		end,
	},
	{
		name = "Pool",
		build = function(context: Context, parent: Instance, cframe: CFrame, scale: number, palette: Palette, rng: Random): Instance
			return Cascade.pool(context, parent, {
				at = cframe.Position + v3(0, 0.6, 0) - context.origin, radiusX = 11 * scale, radiusZ = 9 * scale, lilies = 5, stones = 7, palettes = { palette }, rng = rng,
			})
		end,
	},
} :: { Rocks.CatalogItem }

return table.freeze(Cascade)
