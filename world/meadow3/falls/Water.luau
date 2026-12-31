--!strict
-- Falling water that looks like a toy: a closed deep-blue body, soft tongues of lighter water in front, one glass
-- sheet, white streaks that run down, thick foam at the bottom. No textures.
--
-- DIMENSIONS of a fall (w = width, h = drop)
--   body          3 bent plates, 0.9 to 1 w wide, 2.4 thick, OPAQUE: costs no overdraw and hides the rock
--   roll          rounded edge where the water tips over, 3.6 high
--   tongues       w / 3 columns of 2, 3 to 5 wide, opaque, every end is round and shows
--   sheet         2 bent glass plates, about 0.6 w wide, 0.6 thick
--   streaks       white, 0.9 to 1.5 wide, 20 to 42 % of h long, thin at both ends, attribute Scroll
--   side strands  one per side in 2 drops, nearer to the rock
--   foam          one row of eggs 6 to 9 wide on an arc, one row of small ones in front
--   overdraw      one sheet (2 where the plates overlap) plus at most one bubble
--
-- WORKED EXAMPLE: top (0,40,0), bottom (0,0,-6). Drop h = 40, reach = 6, out = (0,0,-1). The curve is that of thrown
-- water: at 25 % of the drop it is sqrt(0.25) = 50 % of the way out, so the point is (0,30,-3). `side` = out x up
-- = (0,0,-1) x (0,1,0) = (1,0,0). Share 0 lies at x = -w/2, share 1 at x = +w/2. A plate from a to b has its Y axis on a - b (upwards)
-- and X on `side`, so its Z axis = X x Y points into the rock, and its front to the viewer.

local Forms = require(script.Parent.Forms)

local C, ROCK, SOLID = Forms.C, Forms.ROCK, Forms.SOLID
local Kit = Forms.Kit
local v3 = Vector3.new

export type FallOptions = {
	name: string?,
	out: Vector3?, -- needed when `bottom` lies straight below `top`
	runup: number?, -- length of level water behind the lip, default 4
	foam: number?, -- share, default 1
	bubbles: number?, -- mist bubbles, default 4
	mist: boolean?, -- particles, default true
	sides: boolean?, -- side strands, default true
	back: boolean?, -- soft strands on the rock side too, for falls people walk behind
	seed: number?,
	at: CFrame?,
}
export type PoolOptions = {
	name: string?,
	level: number?, -- water above the ground, default 1.6
	gaps: { { yaw: number, width: number } }?, -- no rim stones there; degrees, 0 = front (-Z), 90 = -X
	ripples: number?, -- rings, default 2
	rippleAt: Vector3?, -- local place of the rings (under the fall), default middle
	seed: number?,
}

local Water = {}

local TONES = { C.water, Kit.mix(C.water, C.white, 0.42), Kit.mix(C.water, C.deep, 0.75) }
local WET = { transparency = 0.22, reflectance = 0.06 } :: Forms.Look
local SHEET = { material = Enum.Material.Glass, transparency = 0.5 } :: Forms.Look

-- Place on the curve of thrown water. `t` below 0 lies on the level water behind the lip.
local function fallPoint(top: Vector3, out: Vector3, height: number, reach: number, t: number): Vector3
	if t <= 0 then
		return top + out * t
	end
	return top + out * (reach * math.sqrt(t)) - Vector3.yAxis * (height * t)
end

-- `top` is the water surface at the middle of the lip, `bottom` the place where the middle of the fall lands.
function Water.fall(parent: Instance, top: Vector3, bottom: Vector3, width: number, opts: FallOptions?): Model
	local options: FallOptions = opts or {}
	local rng = Forms.rng(options.seed or 3)
	local model = Forms.model(parent, options.name or "Fall")
	local flat = v3(bottom.X - top.X, 0, bottom.Z - top.Z)
	local out = (options.out or (if flat.Magnitude > 0.5 then flat else -Vector3.zAxis)).Unit
	local reach = math.max(flat.Magnitude, 1.5)
	local height = math.max(top.Y - bottom.Y, 2)
	local side = out:Cross(Vector3.yAxis)
	local runup = options.runup or 4
	local first: BasePart? = nil

	-- Body of the water: three closed plates in the deepest blue, bent like the curve.
	local base = top - v3(0, 1.2, 0)
	local plates = { 0.012, 0.1, 0.36, 1 }
	for index = 1, 3 do
		local a = fallPoint(base, out, height, reach, plates[index])
		local b = fallPoint(base, out, height, reach, plates[index + 1])
		local frame = CFrame.fromMatrix((a + b) / 2, side, (a - b).Unit)
		local size = v3(width * (0.9 + index * 0.03), (a - b).Magnitude + 1.6, 2.4)
		local plate = Forms.loaf(model, "WaterBody", size, frame, Kit.mix(TONES[3], C.white, index * 0.08))
		plate.CastShadow = false
		first = first or plate
	end
	-- Level water behind the lip and the round roll where it tips over.
	local run = Forms.facing(top - out * (runup / 2 - 0.6) - v3(0, 0.9, 0), out)
	Forms.loaf(model, "WaterRun", v3(width, 1.8, runup + 3.4), run, TONES[1]).CastShadow = false
	local roll = Forms.facing(top + out * (reach * 0.14) - v3(0, 1.7, 0), out)
	Forms.loaf(model, "WaterRoll", v3(width * 1.02, 3.6, 4.6), roll, TONES[2]).CastShadow = false

	-- Tongues: long soft strands of different width and length, in turn at the lip and further down.
	-- The middle ones bulge forward, neighbours never share a tone.
	local count = math.max(3, math.round(width / 3))
	local spacing = width / count
	local light = { TONES[2], TONES[1], Kit.mix(C.water, C.white, 0.68) }
	for index = 1, count do
		local share = (index - 0.5) / count
		local bulge = (1 - (2 * share - 1) ^ 2) * math.min(width * 0.09, 3)
		local shift = side * ((share - 0.5) * width * 0.96) + out * (bulge + 0.8 + (index % 2) * 0.7)
		local wide = spacing * (if index % 2 == 0 then rng:NextNumber(1.3, 1.6) else rng:NextNumber(0.85, 1.1))
		local cut = rng:NextNumber(0.34, 0.6)
		-- upper tongue, lower tongue: they overlap by an eighth, so the end of the upper one shows as a round tip
		for part, range in { { 0.02, cut }, { cut - 0.12, if index % 2 == 0 then 1 else rng:NextNumber(0.86, 1) } } do
			local a = fallPoint(base, out, height, reach, range[1]) + shift
			local b = fallPoint(base, out, height, reach, range[2]) + shift
			if part == 2 then
				a, b = a - out * 0.7, b - out * 0.7
			end
			local frame = CFrame.fromMatrix((a + b) / 2, side, (a - b).Unit)
			local size = v3(wide * (if part == 1 then 1 else 1.16), (a - b).Magnitude + 1, 2.6)
			Forms.loaf(model, "WaterTongue", size, frame, light[(index + part) % 3 + 1]).CastShadow = false
		end
	end

	-- One soft glass sheet over the middle, bent once.
	local skin = 2.9 + math.min(width * 0.09, 3)
	for index, range in { { 0.04, 0.34 }, { 0.3, 0.97 } } do
		local a = fallPoint(base, out, height, reach, range[1]) + out * skin
		local b = fallPoint(base, out, height, reach, range[2]) + out * skin
		local frame = CFrame.fromMatrix((a + b) / 2, side, (a - b).Unit)
		local size = v3(width * (0.5 + index * 0.08), (a - b).Magnitude, 0.6)
		local sheet = Forms.loaf(model, "WaterSheet", size, frame, Kit.mix(C.water, C.white, 0.7), SHEET)
		sheet.CastShadow = false
		Forms.move(sheet, "Scroll", 14, 2, index / 2)
	end

	-- White streaks run down in front, thin at both ends.
	local streaks = math.clamp(math.round(width / 3), 3, 8)
	for index = 1, streaks do
		local share = (index - 0.5) / streaks + rng:NextNumber(-0.04, 0.04)
		local long = rng:NextNumber(0.2, 0.42)
		local from = (index * 0.37) % 1 * (0.94 - long) + 0.03
		local bulge = (1 - (2 * share - 1) ^ 2) * math.min(width * 0.09, 3)
		local shift = side * ((share - 0.5) * width) + out * (bulge + 2.7)
		local a = fallPoint(base, out, height, reach, from) + shift
		local b = fallPoint(base, out, height, reach, from + long) + shift
		local frame = CFrame.fromMatrix((a + b) / 2, side, (a - b).Unit)
		local size = v3(rng:NextNumber(0.9, 1.5), (a - b).Magnitude, 0.9)
		local streak = Forms.egg(model, "WaterStreak", size, frame, C.white)
		streak.CastShadow = false
		Forms.move(streak, "Scroll", 26, height / 26, rng:NextNumber())
	end

	-- A thinner strand on each side in two drops, nearer to the rock.
	if options.sides ~= false then
		for _, left in { -1, 1 } do
			local place = side * (left * (width / 2 + spacing * rng:NextNumber(0.35, 0.7))) - out * 0.8
			local cut = rng:NextNumber(0.4, 0.6)
			for part, range in { { 0.03, cut }, { cut - 0.08, 1 } } do
				local a = fallPoint(base, out, height, reach * 0.7, range[1]) + place * (if part == 1 then 1 else 1.06)
				local b = fallPoint(base, out, height, reach * 0.7, range[2]) + place * (if part == 1 then 1 else 1.06)
				local frame = CFrame.fromMatrix((a + b) / 2, side, (a - b).Unit)
				local size = v3(spacing * (if part == 1 then 0.8 else 0.62), (a - b).Magnitude + 1, 1.8)
				Forms.loaf(model, "WaterSide", size, frame, if part == 1 then TONES[1] else TONES[2]).CastShadow = false
			end
		end
	end

	if options.back then
		for index = 1, 5 do
			local share = (index - 0.5) / 5 - 0.5
			local from = 0.12 + (index * 0.41) % 1 * 0.2
			local shift = side * (share * width * 0.9) - out * (1 + index % 2 * 0.3)
			local a = fallPoint(base, out, height, reach, from) + shift
			local b = fallPoint(base, out, height, reach, 1) + shift
			local frame = CFrame.fromMatrix((a + b) / 2, side, (a - b).Unit)
			local size = v3(width * (0.13 + index % 2 * 0.05), (a - b).Magnitude, 1.6)
			local strand = Forms.loaf(model, "WaterBack", size, frame, light[index % 3 + 1])
			strand.CastShadow = false
			Forms.move(strand, "Scroll", 14, 2, index / 5)
		end
	end

	-- Foam: big cushions on an arc, small ones in front. All of them bob.
	local foam = options.foam or 1
	local big = math.max(4, math.round(width / 3.6 * foam))
	for index = 1, big do
		local share = (index - 0.5) / big * 2 - 1
		local size = (if index % 2 == 0 then 1 else 0.76) * (9 - math.abs(share) * 2.4) * rng:NextNumber(0.9, 1.1) * math.clamp(width / 18, 0.62, 1.2)
		local place = bottom + side * (share * width * 0.6) + out * (2.8 - math.abs(share) * 2.6)
		local color = if index % 2 == 0 then C.white else C.foam
		local puff = Forms.egg(model, "Foam", v3(size, size * 0.74, size * 0.9), CFrame.new(place + v3(0, size * 0.14, 0)), color)
		Forms.move(puff, "Bob", 0.5, rng:NextNumber(1.1, 1.8), rng:NextNumber())
	end
	for index = 1, big - 1 do
		local share = index / big * 2 - 1
		local size = rng:NextNumber(2.2, 4.4)
		local place = bottom + side * (share * width * 0.62) + out * (rng:NextNumber(6, 8.4) - math.abs(share) * 3.4)
		local puff = Forms.egg(model, "FoamSmall", v3(size, size * 0.6, size), CFrame.new(place), C.white)
		Forms.move(puff, "Bob", 0.3, rng:NextNumber(1, 1.6), rng:NextNumber())
	end

	-- Mist bubbles rise beside the foot, never in the middle: there they would hide the water.
	for index = 1, options.bubbles or 4 do
		local left = if index % 2 == 0 then 1 else -1
		local place = bottom
			+ side * (left * width * rng:NextNumber(0.42, 0.74))
			+ out * rng:NextNumber(4, 8)
			+ v3(0, rng:NextNumber(4, math.max(5, height * 0.4)), 0)
		Forms.bubble(model, "MistBubble", rng:NextNumber(1.6, 4), place, rng, 2.5)
	end

	local foot = Forms.point(model, "FallFoot", Forms.facing(bottom, out), v3(width * 0.9, 0.4, 3))
	local lip = Forms.point(model, "FallLip", Forms.facing(top, out), v3(width * 0.9, 0.4, 1))
	if options.mist ~= false then
		Forms.emitter(foot, "Mist", 5, 9, 5, 2.4, C.white)
		for index = 1, 2 do -- two soft ribbons of light, drawn by beams without a texture
			local a, b = Instance.new("Attachment"), Instance.new("Attachment")
			local x = (index - 1.5) * width * 0.46
			a.Name, b.Name = `RibbonTop{index}`, `RibbonLow{index}`
			a.Parent, b.Parent = lip, foot
			local forward = -(skin + 0.7)
			a.Position = v3(x, -2, forward - reach * 0.3)
			b.Position = v3(x, 2, forward)
			local ribbon = Instance.new("Beam")
			ribbon.Name = `Ribbon{index}`
			ribbon.Attachment0, ribbon.Attachment1 = a, b
			ribbon.Width0, ribbon.Width1 = width * 0.12, width * 0.2
			ribbon.Segments = 8
			ribbon.Color = ColorSequence.new(C.white)
			ribbon.LightInfluence = 0.6
			ribbon.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1),
				NumberSequenceKeypoint.new(0.3, 0.62),
				NumberSequenceKeypoint.new(1, 0.72),
			})
			ribbon.FaceCamera = true
			ribbon.Parent = lip
		end
	end
	return Forms.finish(model, first :: BasePart, options.at or Forms.facing(bottom, out))
end

-- Raised pool: stones stand on the ground, the water lies `level` above it. Radii in studs.
function Water.plungePool(parent: Instance, at: CFrame, radiusX: number, radiusZ: number, opts: PoolOptions?): Model
	local options: PoolOptions = opts or {}
	local rng = Forms.rng(options.seed or 5)
	local model = Forms.model(parent, options.name or "PlungePool")
	local level = options.level or 1.6
	-- The cake is widest in the middle, so its middle lies on the water line minus half its height.
	local size = v3(radiusX * 2.16, 1.6, radiusZ * 2.16)
	local surface = Forms.cake(model, "PoolWater", size, at * CFrame.new(0, level - 0.8, 0), C.water, WET)
	surface.CastShadow = false
	local deepSize = v3(radiusX * 1.5, 0.5, radiusZ * 1.5)
	Forms.cake(model, "PoolDeep", deepSize, at * CFrame.new(0, 0.3, 0), C.deep).CastShadow = false

	local around = math.pi * (radiusX + radiusZ)
	local count = math.max(7, math.round(around / 7.5))
	for index = 1, count do
		local angle = (index + rng:NextNumber(-0.2, 0.2)) / count * math.pi * 2
		local open = false
		for _, gap in options.gaps or {} :: { { yaw: number, width: number } } do
			local away = (math.deg(angle) - gap.yaw + 180) % 360 - 180
			if math.abs(away) < gap.width / 2 then
				open = true
			end
		end
		if not open then
			local wide = around / count * rng:NextNumber(1.02, 1.3)
			local tall = level + rng:NextNumber(1.4, 3.2)
			local spot = at * CFrame.new(-math.sin(angle) * radiusX, tall / 2 - 0.8, -math.cos(angle) * radiusZ)
			local place = spot * CFrame.Angles(0, angle + rng:NextNumber(-0.2, 0.2), 0)
			local tone = Forms.ROCK_LIST[index % 3 + 1]
			Forms.loaf(model, "PoolRim", v3(wide, tall, rng:NextNumber(4.4, 6)), place, Forms.vary(tone, rng, 0.06), SOLID)
			if index % 3 == 0 then
				local cushion = place * CFrame.new(rng:NextNumber(-1, 1), tall / 2, 0)
				Forms.egg(model, "RimMoss", v3(wide * 0.6, 1.5, 3.6), cushion, Forms.vary(C.moss, rng))
			end
		end
	end
	local middle = options.rippleAt or Vector3.zero
	for index = 1, options.ripples or 2 do
		local wide = 9 + index * 7
		local ok, ring = pcall(function(): PartOperation
			local key = Kit.ring(20, 18.2, 0.4)
			local place = at * CFrame.new(middle.X, level + 0.06 - index * 0.03, middle.Z)
			return Kit.carved(model, "Ripple", key, v3(wide / 20, 1, wide / 20), place, C.white, { transparency = 0.35 })
		end)
		if ok then
			ring.CastShadow = false
			Forms.move(ring, "Pulse", 0.25, 2.4, index * 0.5)
		end
	end
	return Forms.finish(model, surface, at)
end

-- Water stairs from `from` (top water line) to `to` (lowest water line). 5 parts per step. Each step is a flat stone
-- with a puddle, water runs over its front edge. Drop per step at most 3, so a player can hop up.
function Water.cascadeSteps(parent: Instance, from: Vector3, to: Vector3, width: number, opts: { name: string?, seed: number?, at: CFrame? }?): Model
	local options = opts or {}
	local rng = Forms.rng(options.seed or 7)
	local model = Forms.model(parent, options.name or "CascadeSteps")
	local flat = v3(to.X - from.X, 0, to.Z - from.Z)
	local out = flat.Unit
	local count = math.max(2, math.ceil((from.Y - to.Y) / 3))
	local rise, run = (from.Y - to.Y) / count, flat.Magnitude / count
	local side = out:Cross(Vector3.yAxis)
	local first: BasePart? = nil
	for index = 1, count do
		local top = from.Y - (index - 1) * rise
		local wide = width * rng:NextNumber(0.94, 1.1)
		local center = from + out * ((index - 0.5) * run) + side * rng:NextNumber(-0.8, 0.8)
		local place = Forms.facing(v3(center.X, top, center.Z), out)
		local tone = Forms.ROCK_LIST[index % 3 + 1]
		local tall = rise + 3
		local step = Forms.loaf(model, "CascadeStone", v3(wide + 5, tall, run + 5), place * CFrame.new(0, -0.7 - tall / 2, 0), tone, SOLID)
		first = first or step
		Forms.shadeless(Forms.loaf(model, "CascadeWater", v3(wide, 1.1, run + 2.4), place * CFrame.new(0, -0.55, 0), TONES[index % 3 + 1], WET))
		local curtain = place * CFrame.new(0, -rise / 2 - 0.3, -run / 2 - 1.6)
		local fall = Forms.loaf(model, "CascadeCurtain", v3(wide * 0.86, rise + 1.2, 1.6), curtain, TONES[2])
		Forms.move(Forms.shadeless(fall), "Scroll", 8, 1.5, index / count)
		for _, left in { -0.26, 0.24 } do
			local puff = place * CFrame.new(left * wide, -rise + 0.2, -run / 2 - 2.8)
			Forms.move(Forms.egg(model, "Foam", v3(wide * 0.44, 1.5, 2.6), puff, C.white), "Bob", 0.25, 1.3, rng:NextNumber())
		end
	end
	return Forms.finish(model, first :: BasePart, options.at or Forms.facing(to, out))
end

-- Brook along a line of water-surface points, 3 to 4 parts per 9 studs. For the run from the spring to the lip.
function Water.brook(parent: Instance, points: { Vector3 }, width: number, opts: { name: string?, seed: number?, banks: boolean? }?): Model
	local options = opts or {}
	local rng = Forms.rng(options.seed or 9)
	local model = Forms.model(parent, options.name or "Brook")
	local line = Forms.line(points)
	local pieces = math.max(1, math.ceil(line.total / 9))
	local first: BasePart? = nil
	for index = 1, pieces do
		local step = line.total / pieces
		local a = Forms.along(line, (index - 1) * step)
		local b = Forms.along(line, index * step)
		local frame = CFrame.lookAt((a + b) / 2, b)
		-- Every second plate lies 0.06 lower, so that the overlapping tops never fight.
		local place = frame * CFrame.new(0, -0.5 - (index % 2) * 0.06, 0)
		local water = Forms.loaf(model, "BrookWater", v3(width, 1, step + 5), place, TONES[index % 2 + 1])
		water.CastShadow = false
		first = first or water
		if options.banks ~= false then
			for _, left in { -1, 1 } do
				local wide = rng:NextNumber(3, 5)
				local bank = frame * CFrame.new(left * (width / 2 + 0.9), -0.5, rng:NextNumber(-2, 2))
				local tone = if rng:NextNumber() < 0.3 then ROCK.dark else ROCK.light
				Forms.loaf(model, "BrookBank", v3(3.4, 2.4, wide + 2), bank * CFrame.Angles(0, rng:NextNumber(-0.3, 0.3), 0), tone, SOLID)
			end
		end
		local streak = frame * CFrame.new(rng:NextNumber(-0.25, 0.25) * width, 0.04, 0)
		Forms.move(Forms.egg(model, "BrookStreak", v3(0.9, 0.4, step * 0.5), streak, C.white), "Bob", 0.05, 2, rng:NextNumber())
	end
	return Forms.finish(model, first :: BasePart, CFrame.new(line.points[1]))
end

return Water
