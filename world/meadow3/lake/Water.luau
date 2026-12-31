--!strict
-- Water that looks like water: falls made of round ropes and thin veils, foam rolls, rings, surface, outflow, stones.
--   Water.waterfall(parent, at, { height, width, seed })   `at` = pool surface under the lip, front -Z, cliff at +Z
--   Water.outflow(parent, at, { height, width, seed })     `at` = lake surface at the lip, water runs over towards -Z
--   Water.surface(parent, at, size, opts)                  one lake or pond, the ground covers its edge
--   Water.shoreFoam(parent, points, rng)                   foam along a shore line at water level
--   Water.ripple / Water.foamRing                          rings
--   Water.steppingStones(parent, points, rng)              round stones, gaps checked
--
-- HOW THE FALL IS MADE (30 high, 20 wide). A flat plate never looks like water, so every strand is a rope: a lying roll over
-- the lip, a round elbow, a long round drop, and a foam ball where it hits. Ropes have different widths, tones and depths.
-- In front hang two thin veils (SmoothPlastic, not Glass: Glass hides see-through things behind it). White drops slide down
-- the ropes (Scroll). Particles and Beams carry no texture: ParticleEmitter keeps the default sparkle picture of Roblox,
-- the Beams have an empty Texture and are plain soft gradients.
--
-- Worked example, rope 3 of 7 at width 20, height 30: x = (3 - 4) * 20 / 7 = -2.9, front = -0.7 (3 % 3 = 0), thick about 3.7.
-- Lip at 30 - 1.3 - 0.9 = 27.8. It breaks at 0.4 * 30 = 12, so the first drop is 15.8 high with its middle at 19.9. The skirt
-- hangs at z = -2.2, its middle at 0.32 * 12 = 3.8 and it is 18.8 high: from 13.2 down to 5.6 below the pool, where foam hides it. The cliff face lies at z 1.7, the curtain in front of it at 0.6.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local U = require(script.Parent.Util)

local v3 = Vector3.new
local C = U.C
local SOLID = U.SOLID
local WHITE = Color3.new(1, 1, 1)

local Water = {}

local function fade(points: { { number } }): NumberSequence
	local keys = {}
	for _, point in points do
		table.insert(keys, NumberSequenceKeypoint.new(point[1], point[2]))
	end
	return NumberSequence.new(keys)
end

-- Soft streak from `from` to `to` that bends forward, no texture.
local function streak(host: BasePart, name: string, from: CFrame, to: CFrame, width: number, color: Color3, bend: number)
	local a, b = Instance.new("Attachment"), Instance.new("Attachment")
	a.Name, b.Name = name .. "Top", name .. "Foot"
	-- Curves of a Beam follow the X axis of its attachments: forward at the top, straight down at the foot.
	a.CFrame = host.CFrame:ToObjectSpace(from * CFrame.Angles(0, math.rad(90), 0))
	b.CFrame = host.CFrame:ToObjectSpace(to * CFrame.Angles(0, 0, math.rad(-90)))
	a.Parent, b.Parent = host, host
	local beam = Instance.new("Beam")
	beam.Name = name
	beam.Attachment0, beam.Attachment1 = a, b
	beam.CurveSize0, beam.CurveSize1 = bend, bend
	beam.Width0, beam.Width1 = width * 0.7, width
	beam.Segments = 12
	beam.FaceCamera = true
	beam.Color = ColorSequence.new(color)
	beam.LightInfluence = 0.6
	beam.Transparency = fade({ { 0, 0.9 }, { 0.12, 0.45 }, { 0.8, 0.55 }, { 1, 1 } })
	beam.Parent = host
end

type Spray = { speed: number, life: number, rate: number, size: number, spread: number, gravity: number, face: Enum.NormalId }
local function mist(host: BasePart, name: string, spray: Spray)
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = name
	emitter.Color = ColorSequence.new(C.foam)
	emitter.LightInfluence = 0.5
	emitter.EmissionDirection = spray.face
	emitter.Speed = NumberRange.new(spray.speed * 0.7, spray.speed * 1.2)
	emitter.Lifetime = NumberRange.new(spray.life * 0.7, spray.life)
	emitter.Acceleration = v3(0, spray.gravity, 0)
	emitter.Rate = spray.rate
	emitter.SpreadAngle = Vector2.new(spray.spread, spray.spread)
	emitter.Size = NumberSequence.new(spray.size)
	emitter.Transparency = fade({ { 0, 1 }, { 0.2, 0.5 }, { 1, 1 } })
	emitter.Parent = host
end

local function ropeTone(index: number, rng: Random): Color3
	local tones = { 0.45, 0.2, 0.62, 0.3, 0.1, 0.52, 0.25 }
	return Kit.mix(Kit.mix(C.water, C.deep, 0.25), C.foam, math.clamp(tones[index % #tones + 1] + rng:NextNumber(-0.06, 0.06), 0, 1))
end

local function soft(part: BasePart)
	part.CastShadow = false
end

local function foamBall(parent: Instance, size: Vector3, at: CFrame, rng: Random): Part
	local ball = Kit.part(parent, "Foam", "Egg", size, at, Kit.mix(C.foam, C.water, rng:NextNumber(0, 0.22)))
	soft(ball)
	return ball
end

-- One flat ring on the water. `from` 0..1 shifts the start so that several rings do not breathe together.
function Water.ripple(parent: Instance, at: CFrame, diameter: number, delay: number?): BasePart
	local ring = U.hoop(parent, "Ripple", diameter, math.max(diameter * 0.045, 0.35), 0.2, at * CFrame.new(0, 0.06, 0), C.foam, { transparency = 0.35 })
	soft(ring)
	ring:SetAttribute("Delay", delay or 0)
	U.motion(ring, { Pulse = 3.2 })
	return ring
end

function Water.foamRing(parent: Instance, at: CFrame, radius: number, rng: Random): Model
	return U.foamWreath(parent, "FoamRing", at, radius, math.clamp(math.round(radius * 0.9), 6, 18), rng)
end

function Water.waterfall(parent: Instance, at: CFrame, opts: U.Options?): Model
	local rng = U.random(opts)
	local height = opts and opts.height or 30
	local width = opts and opts.width or 20
	local model = Kit.model(parent, "SugarFalls")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent

	-- Rock behind and beside the water, so that the piece also stands on its own.
	local back = Kit.part(model, "CliffBack", "Block", v3(width + 3, height - 1.5, 5), at * CFrame.new(0, (height - 1.5) / 2, 4.2), Kit.mix(C.violet, C.stone, 0.45), SOLID)
	for _, side in { -1, 1 } do
		local y = 0
		for index = 1, 4 do
			local tall = height * ({ 0.34, 0.26, 0.26, 0.2 })[index]
			local wide = rng:NextNumber(6, 9) + (4 - index) * 1.3
			local rock = Kit.part(model, "Shoulder", "Egg", v3(wide, tall * 1.5, 10), at * CFrame.new(side * (width / 2 + wide * 0.36), y + tall * 0.5, 2.6 + index * 0.4), Kit.mix(C.stone, C.pearl, (index % 3) * 0.25))
			if index == 4 then
				Kit.part(model, "Moss", "Egg", v3(wide * 0.95, 3.2, 8), rock.CFrame * CFrame.new(0, tall * 0.62, 0), C.grass)
			end
			y += tall
		end
	end

	-- Behind the ropes the wall of water is dark, so the light ropes stand out.
	Kit.part(model, "Curtain", "Block", v3(width - 1, height - 2.5, 1), at * CFrame.new(0, (height - 2.5) / 2, 1.1), Kit.mix(C.deep, C.violet, 0.2)).CastShadow = false

	-- Every rope breaks once on a hidden step at its own height, throws up foam and goes on thicker and further out. That is
	-- what makes it read as a cascade; ropes that run through from top to bottom look like crayons.
	local count = math.clamp(math.round(width / 2.8), 5, 12)
	local spacing = width / count
	-- Three steps, shared by neighbours: so their foam runs together into one long cushion instead of single hats.
	local function stepAt(place: number): number
		return if place < 0.4 then 0.4 elseif place < 0.7 then 0.64 else 0.5
	end
	for index = 1, count do
		local x = (index - (count + 1) / 2) * spacing + rng:NextNumber(-0.25, 0.25)
		local thick = spacing * rng:NextNumber(1.2, 1.65)
		local front = -0.7 - (index % 3) * 0.7 -- three depths
		local tone = ropeTone(index, rng)
		local lipY = height - thick * 0.35 - (index % 2) * 0.9
		local breakY = height * (stepAt((index - 0.5) / count) + rng:NextNumber(-0.025, 0.025))
		-- Lying roll, elbow, first drop
		Kit.part(model, "Roll", "Front", v3(thick, thick, 7), at * CFrame.new(x, lipY, front + 3.5), tone).CastShadow = false
		Kit.part(model, "Elbow", "Ball", Vector3.one * thick, at * CFrame.new(x, lipY, front), tone).CastShadow = false
		Kit.part(model, "Rope", "Upright", v3(thick, lipY - breakY, thick), at * CFrame.new(x, (lipY + breakY) / 2, front), tone).CastShadow = false
		-- Collar of foam, then the second drop: an egg on top hides the step
		local lower, further = thick * rng:NextNumber(1.12, 1.35), front - 1.5
		foamBall(model, v3(spacing * rng:NextNumber(1.55, 2), rng:NextNumber(2.4, 3.6), 4.6), at * CFrame.new(x + rng:NextNumber(-0.4, 0.4), breakY - 0.2, further + 0.4), rng)
		local tone2 = Kit.mix(tone, C.foam, 0.22)
		-- An egg with its middle on the pool: it gets wider all the way down like a skirt. Its lower half would hang 1:1 under
		-- the water, so the middle lies at 0.32 of the height and the foam covers the turn.
		local middle = breakY * 0.32
		local skirt = v3(lower * 1.45, (breakY + 1.2 - middle) * 2, lower * 1.25)
		Kit.part(model, "Skirt", "Egg", skirt, at * CFrame.new(x, middle, further), tone2).CastShadow = false
		-- Foam where the rope lands
		local splash = foamBall(model, v3(lower * 1.6, rng:NextNumber(3, 5.4), lower * 1.6), at * CFrame.new(x + rng:NextNumber(-0.4, 0.4), 0.6, further - 0.6), rng)
		U.motion(splash, { Bob = rng:NextNumber(0.4, 0.9) })
		-- Bright lines that slide down in front of the rope: one on the upper drop, one on the lower. Top and foot of the way are
		-- given by ScrollSpan, counted from ScrollTop (height over the pivot of the model).
		for part = 1, 2 do
			local high = if part == 1 then lipY else breakY - 1.4
			local low = if part == 1 then breakY + 1 else 2
			local long = math.min(rng:NextNumber(4, 7), (high - low) * 0.7)
			local wide = if part == 1 then thick else lower * 1.2
			local z = (if part == 1 then front else further) - wide * 0.47
			local drop = Kit.part(model, "Drop", "Egg", v3(math.max(wide * 0.17, 0.35), long, 0.5), at * CFrame.new(x + rng:NextNumber(-0.18, 0.18) * wide, rng:NextNumber(low + long / 2, high - long / 2), z), C.foam)
			soft(drop)
			drop:SetAttribute("ScrollTop", high)
			U.motion(drop, { Scroll = rng:NextNumber(11, 17), ScrollSpan = high - low })
		end
	end

	-- Two thin veils in front, wider at the foot
	for index = 1, 2 do
		local x = (if index == 1 then -0.24 else 0.12) * width
		local tall = height * (if index == 1 then 0.86 else 0.6)
		local veil = Kit.part(model, `Veil_0{index}`, "Egg", v3(width * 0.36, tall * 1.25, 1.3), at * CFrame.new(x, tall * 0.5, -3.5 - index * 0.5), C.foam, U.VEIL)
		soft(veil)
		U.motion(veil, { Sway = 1.5 })
	end

	-- Foam roll on the lip and at the foot
	for index = 1, 5 do
		local x = (index - 3) * width / 5
		foamBall(model, v3(width / 4, 1.5, 2.6), at * CFrame.new(x, height + 0.25, 3.2 + (index % 2) * 0.8), rng)
	end
	local floaters = math.clamp(math.round(width / 2), 8, 14)
	for index = 1, floaters do -- half circle in front of the fall: angle -90 .. 90 seen from the front
		local degrees = -90 + (index - 0.5) * 180 / floaters
		local out = width * 0.34 + (index % 2) * 1.6
		local spot = at * CFrame.new(math.sin(math.rad(degrees)) * width * 0.56, 0.1, -2.6 - math.cos(math.rad(degrees)) * out * 0.8)
		foamBall(model, v3(rng:NextNumber(3, 5), rng:NextNumber(0.9, 1.8), rng:NextNumber(2.4, 3.6)), spot, rng)
	end
	for index = 1, 3 do
		Water.ripple(model, at * CFrame.new(0, index * 0.02, -5), width * (0.75 + index * 0.28), index * 1.05)
	end
	-- Mist bubbles that hang over the pool
	for index = 1, 6 do
		local wide = rng:NextNumber(1, 2.6)
		local bubble = Kit.part(model, "MistBubble", "Ball", Vector3.one * wide, at * CFrame.new(rng:NextNumber(-0.5, 0.5) * width, rng:NextNumber(3, 9), rng:NextNumber(-10, -6)), C.foam, U.BUBBLE)
		soft(bubble)
		U.motion(bubble, { Bob = 1 + index * 0.2 })
	end

	local carrier = U.point(model, "SprayFoot", at * CFrame.new(0, 1, -3))
	carrier.Size = v3(width * 0.9, 0.5, 3)
	mist(carrier, "Mist", { speed = 6, life = 1.8, rate = 16, size = 0.9, spread = 40, gravity = -5, face = Enum.NormalId.Top })
	local lip = U.point(model, "SprayLip", at * CFrame.new(0, height, -1.5))
	lip.Size = v3(width * 0.9, 0.5, 1)
	mist(lip, "Fall", { speed = 8, life = height / 26, rate = 14, size = 0.5, spread = 6, gravity = -26, face = Enum.NormalId.Bottom })
	for index = 1, 4 do
		local x = (index - 2.5) * width / 4
		streak(lip, `Streak_0{index}`, at * CFrame.new(x, height, -1), at * CFrame.new(x * 1.08, 0.5, -4.4), width / 7, WHITE, 3)
	end
	U.point(model, "BehindTheFall", at * CFrame.new(0, 1, 1))
	return U.finish(model, back, at)
end

-- Where the lake leaves the island. The ropes are cut in three lengths, each paler and thinner than the one above, and end in
-- cloud. `height` = how deep they fall, default 44.
function Water.outflow(parent: Instance, at: CFrame, opts: U.Options?): Model
	local rng = U.random(opts)
	local height = opts and opts.height or 44
	local width = opts and opts.width or 24
	local model = Kit.model(parent, "CloudSpill")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	local lip = Kit.part(model, "LipRock", "Block", v3(width + 6, 6, 8), at * CFrame.new(0, -4.1, 3.4), Kit.mix(C.stone, C.violet, 0.25), SOLID)
	Kit.part(model, "LipRound", "Side", v3(width + 6, 6, 6), at * CFrame.new(0, -4.1, -0.6), Kit.mix(C.stone, C.violet, 0.25), SOLID)
	for _, side in { -1, 1 } do
		local corner = at * CFrame.new(side * (width / 2 + 3), -0.5, 1.5)
		Kit.part(model, "CornerRock", "Egg", v3(8, 9, 11), corner, Kit.mix(C.stone, C.pearl, 0.3), SOLID)
		Kit.part(model, "CornerMoss", "Egg", v3(7, 3, 9), corner * CFrame.new(0, 3.6, 0.4), C.grass)
		Kit.part(model, "CornerRock", "Egg", v3(6, 12, 8), corner * CFrame.new(side * 1.5, -6.5, -0.8), Kit.mix(C.stone, C.pearl, 0.05))
	end
	local count = math.clamp(math.round(width / 3), 5, 10)
	local spacing = width / count
	for index = 1, count do
		local x = (index - (count + 1) / 2) * spacing
		local thick = spacing * rng:NextNumber(1.1, 1.4)
		local front = -4 - (index % 3) * 0.6
		local tone = ropeTone(index + 2, rng)
		local y = -thick * 0.35
		Kit.part(model, "Roll", "Front", v3(thick, thick, 9), at * CFrame.new(x, y, front + 4.5), tone).CastShadow = false
		Kit.part(model, "Elbow", "Ball", Vector3.one * thick, at * CFrame.new(x, y, front), tone).CastShadow = false
		local reach = height * rng:NextNumber(0.82, 1)
		local lengths = { 0.42, 0.33, 0.25 }
		for stage, share in lengths do
			local long = reach * share
			local wide = thick * (1.08 - stage * 0.09)
			local look: U.Look = { transparency = ({ 0, 0.35, 0.7 })[stage] }
			local rope = Kit.part(model, `Rope_{stage}`, "Upright", v3(wide, long, wide), at * CFrame.new(x, y - long / 2, front), Kit.mix(tone, C.foam, stage * 0.22), look)
			soft(rope)
			y -= long
		end
		local drop = Kit.part(model, "Drop", "Egg", v3(thick * 0.18, 7, 0.5), at * CFrame.new(x, -rng:NextNumber(5, reach * 0.4), front - thick * 0.48), C.foam)
		soft(drop)
		drop:SetAttribute("ScrollTop", -2)
		U.motion(drop, { Scroll = rng:NextNumber(14, 20), ScrollSpan = reach * 0.7 })
	end
	for index = 1, 6 do
		local spot = at * CFrame.new((index - 3.5) * width / 6, 0.15, 0.5 + (index % 2) * 1.4)
		foamBall(model, v3(width / 5, 1, 2.6), spot, rng)
	end
	for index = 1, 7 do -- cloud puffs swallow the ends
		local wide = rng:NextNumber(10, 17)
		local puff = Kit.part(model, "CloudPuff", "Egg", v3(wide, wide * 0.55, wide * 0.8), at * CFrame.new((index - 4) * width / 5.5, -height + rng:NextNumber(-2, 3), rng:NextNumber(-9, -1)), Kit.mix(C.white, C.pearl, rng:NextNumber(0, 0.7)))
		soft(puff)
		U.motion(puff, { Bob = rng:NextNumber(0.6, 1.4) })
	end
	local carrier = U.point(model, "SprayLip", at * CFrame.new(0, -0.5, -5))
	carrier.Size = v3(width * 0.9, 0.5, 1)
	mist(carrier, "Fall", { speed = 9, life = 2.2, rate = 16, size = 0.6, spread = 7, gravity = -14, face = Enum.NormalId.Bottom })
	for index = 1, 3 do
		local x = (index - 2) * width / 3
		streak(carrier, `Streak_0{index}`, at * CFrame.new(x, 0, -4), at * CFrame.new(x, -height, -6), width / 6, WHITE, 4)
	end
	U.point(model, "SpillView", at * CFrame.new(width / 2 + 3, 4.5, 1.5))
	return U.finish(model, lip, at)
end

-- A sheet of water with a second darker one below it. `size` = X and Z in studs, at most 2048. The shore is made by the
-- ground: it has to rise above the water before the sheet ends.
function Water.surface(parent: Instance, at: CFrame, size: Vector2, opts: U.Options?): Model
	local rng = U.random(opts)
	local model = Kit.model(parent, "LakeSurface")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	local top = Kit.part(model, "Water", "Block", v3(size.X, 0.4, size.Y), at * CFrame.new(0, -0.2, 0), C.water, { transparency = 0.3, reflectance = 0.06 })
	soft(top)
	local deep = Kit.part(model, "WaterDeep", "Block", v3(size.X * 0.98, 0.4, size.Y * 0.98), at * CFrame.new(0, -1.9, 0), C.deep, { transparency = 0.55 })
	soft(deep)
	-- Long flat lights lie on the water in loose rows, like brush strokes.
	local small = math.min(size.X, size.Y)
	local glints = math.clamp(math.round(size.X * size.Y / 900), 6, 60)
	for _ = 1, glints do
		local long = rng:NextNumber(5, math.clamp(small * 0.1, 6, 12))
		local x, z = rng:NextNumber(-0.42, 0.42) * size.X, rng:NextNumber(-0.42, 0.42) * size.Y
		local glint = Kit.part(model, "Glint", "Egg", v3(long, 0.24, rng:NextNumber(0.7, 1.2)), at * CFrame.new(x, 0.02, z), C.foam, { transparency = 0.35 })
		soft(glint)
		glint:SetAttribute("Delay", rng:NextNumber(0, 4))
		U.motion(glint, { Pulse = rng:NextNumber(3, 5) })
	end
	for index = 1, math.clamp(math.round(glints / 6), 2, 8) do
		local spot = at * CFrame.new(rng:NextNumber(-0.36, 0.36) * size.X, 0, rng:NextNumber(-0.36, 0.36) * size.Y)
		Water.ripple(model, spot, rng:NextNumber(4, 7), index * 0.8)
	end
	return U.finish(model, top, at)
end

-- Two rows of foam: thick lobes at the line, a thin lace 2.6 further out. `points` run along the shore with the water on the
-- right-hand side. A lobe every 4 studs.
-- Example: points (0,0,0) and (0,0,-40): running direction -Z, right-hand side +X, so the lace lies at x = 2.6.
function Water.shoreFoam(parent: Instance, points: { Vector3 }, rng: Random): Model
	local model = Kit.model(parent, "ShoreFoam")
	local first: Part? = nil
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local long = (b - a).Magnitude
		local count = math.max(math.round(long / 4), 1)
		for part = 1, count do
			local frame = CFrame.lookAt(a, b) * CFrame.new(0, 0, -(part - 0.5) * long / count)
			local lobe = Kit.part(model, "Foam", "Egg", v3(rng:NextNumber(1.8, 3), 0.6, 4 * rng:NextNumber(1, 1.35)), frame * CFrame.new(rng:NextNumber(-0.4, 0.4), 0.1, 0), C.foam)
			soft(lobe)
			first = first or lobe
			if part % 2 == 1 then
				local lace = Kit.part(model, "Lace", "Egg", v3(0.8, 0.3, rng:NextNumber(4.5, 7)), frame * CFrame.new(2.6 + rng:NextNumber(-0.4, 0.4), 0.06, 0), C.foam, { transparency = 0.4 })
				soft(lace)
			end
		end
	end
	U.motion(model, { Pulse = 4 })
	return U.finish(model, first :: Part, CFrame.new(points[1]))
end

-- Round stones from point to point; `points` lie on the water. Tops 0.9 above it. The free gap is at most 5 studs.
-- Example: 24 studs, stone 5.4 wide, step 8.4: round up to 3 steps of 8, gap 8 - 5.4 = 2.6 (with jitter up to 3.8).
function Water.steppingStones(parent: Instance, points: { Vector3 }, rng: Random): Model
	local model = Kit.model(parent, "SteppingStones")
	local first: Part? = nil
	local number = 0
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local steps = math.max(math.ceil((b - a).Magnitude / 8.4), 1)
		for step = if index == 1 then 0 else 1, steps do
			number += 1
			local wide = rng:NextNumber(4.8, 6)
			local place = CFrame.new(a:Lerp(b, step / steps) + v3(rng:NextNumber(-0.6, 0.6), 0, rng:NextNumber(-0.6, 0.6)))
			local color = Kit.mix(C.stone, C.pearl, rng:NextNumber(0, 0.7))
			local stone = Kit.part(model, string.format("Stone_%02d", number), "Upright", v3(wide, 3, wide), place * CFrame.new(0, -0.6, 0), color, SOLID)
			U.ground(stone)
			Kit.part(model, "StoneBelly", "Egg", v3(wide * 1.22, 2.9, wide * 1.22), place * CFrame.new(0, -0.65, 0), color)
			if number % 3 == 0 then
				Kit.part(model, "StoneMoss", "Egg", v3(wide * 0.6, 0.9, wide * 0.5), place * CFrame.new(wide * 0.2, 0.75, wide * 0.18), C.forest)
			end
			if number % 2 == 0 then
				Water.ripple(model, place, wide * 1.75, number * 0.5)
			end
			first = first or stone
		end
	end
	return U.finish(model, first :: Part, CFrame.new(points[1]))
end

Water.build = Water.waterfall

return Water
