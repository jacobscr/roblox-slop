--!strict
-- What drifts through the Starsea: comet, shoal of star motes, wormhole, capsule, star shards, aurora ribbon, solar sail,
-- toy probe, paper lanterns. `scale` makes any of them larger, for example a shoal of the radius in Config. At most 40 parts each. `at` is the middle, front -Z, nothing is solid.

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

export type Options = { seed: number?, color: Color3?, scale: number? }

local rgb = Color3.fromRGB
local V = Vector3.new
local S, ST = Forms.SPACE, Forms.STATION
local WHITE, CREAM, INK, GOLD = Kit.WHITE, Kit.CREAM, Kit.INK, Kit.GOLD
local ICE, FROST, ICE_DARK = rgb(150, 220, 226), rgb(234, 250, 255), rgb(104, 170, 206)

local Drift = {}

local function named(opts: Options?): Options
	return opts or {}
end

local function done(model: Model, opts: Options?): Model
	Forms.rescale(model, named(opts).scale)
	return model
end

-- Comet: the big brother of the Sleepy Comet on Frost Lake. Head 56 wide, tail 230 long, flies to -Z.
-- Three strands of overlapping eggs, each further out is paler; motes run down the tail (Scroll).
function Drift.comet(parent: Instance, at: CFrame, opts: Options?): Model
	local rng = Random.new(named(opts).seed or 4)
	local model = Forms.model(parent, "Comet", true)
	local add = Forms.adder(model, at)
	local head = add("Head", "Ball", Vector3.one * 50, CFrame.identity, ICE, { reflectance = 0.06 })
	add("LumpTop", "Ball", Vector3.one * 26, CFrame.new(9, 14, 6), ICE)
	add("LumpSide", "Ball", Vector3.one * 24, CFrame.new(-15, -7, 8), ICE_DARK)
	add("SnowCap", "Egg", V(42, 16, 40), CFrame.new(-2, 18.5, 1) * Forms.turn(0, 0, 8), FROST)
	add("SnowSide", "Egg", V(20, 12, 24), CFrame.new(15, 19, 4) * Forms.turn(0, 0, -34), WHITE)
	Forms.face(add, CFrame.identity, {
		radii = Vector3.one * 25, size = 6.4, spread = 9, height = 0, ink = S.deep, blush = S.rose, asleep = true,
	})
	add("Coma", "Egg", V(78, 74, 96), CFrame.new(0, 0, 14), Forms.GLIMMER.vein, Forms.glow(0.86))
	for strand = 1, 3 do
		local side = CFrame.Angles(0, 0, math.rad(strand * 120 - 90))
		local color = if strand == 1 then FROST elseif strand == 2 then Forms.GLIMMER.vein else Forms.GLIMMER.crystals[2]
		for index = 1, 5 do
			local long = 74 - index * 3
			local z = 14 + index * 38
			local bend = side * CFrame.new(0, 7 + index * 4.4 + math.sin(index * 1.1 + strand) * 3, z)
			local width = 44 * (1 - index * 0.155)
			add(`Tail_{strand}_{index}`, "Egg", V(width, width * 0.8, long), bend, color, Forms.glow(0.42 + index * 0.1))
		end
	end
	local motes = Forms.model(model, "TailMotes")
	local addMote = Forms.adder(motes, at)
	local first: Part? = nil
	for index = 1, 6 do
		local spot = CFrame.new(rng:NextNumber(-15, 15), rng:NextNumber(-12, 14), 20 + index * 32)
		local part = addMote(`Mote_0{index}`, "Ball", Vector3.one * rng:NextNumber(2.5, 4.5), spot, S.star, Forms.NEON)
		first = first or part
	end
	Kit.setPivot(motes, first :: Part, at)
	Forms.motion(motes, { scroll = 60, scrollLength = 200 })
	Kit.setPivot(model, head, at)
	return done(model, opts)
end

-- Shoal: two arms of star motes that swirl around the place where the aliens are. 76 wide, turns around +Y.
-- SpotPoint in the middle: tag SpaceSpot.
function Drift.shoal(parent: Instance, at: CFrame, opts: Options?): Model
	local options = named(opts)
	local rng = Random.new(options.seed or 4)
	local model = Forms.model(parent, "Shoal", true)
	local color = options.color or S.teal
	local swirl = Forms.model(model, "Swirl")
	local add = Forms.adder(swirl, at)
	local first: Part? = nil
	for arm = 0, 1 do
		for index = 1, 15 do
			-- From radius 14 to 38 over 250 degrees; the motes grow to the middle of the arm like a shoal of fish.
			local share = (index - 1) / 14
			local turn = arm * 180 + share * 250
			local size = 2 + 3.6 * math.sin(math.pi * share) + rng:NextNumber(0, 0.8)
			local frame = Forms.around(turn, 14 + 24 * share, math.sin(share * 7 + arm * 2) * 5) * Forms.turn(0, -18, 0)
			local tone = if index % 4 == 0 then S.lamp elseif index % 2 == 0 then Kit.mix(color, WHITE, 0.5) else color
			local part = add(string.format("Mote_%d_%02d", arm + 1, index), "Egg", V(size * 1.9, size * 0.8, size * 0.8), frame, tone, Forms.NEON)
			first = first or part
		end
	end
	Kit.setPivot(swirl, first :: Part, at)
	Forms.motion(swirl, { spin = 26 })
	local halo = Forms.adder(model, at)
	local heart = halo("Heart", "Ball", Vector3.one * 15, CFrame.identity, color, Forms.glow(0.75))
	Forms.motion(heart, { pulse = 0.5, pulseSeconds = 2 })
	halo("Veil", "Egg", V(80, 12, 80), CFrame.identity, color, Forms.glow(0.9))
	Forms.marker(model, "SpotPoint", at, Vector3.one * 4)
	Kit.setPivot(model, heart, at)
	return done(model, opts)
end

-- Wormhole: 130 wide, flown through along Z. Two swirls that turn against each other around a dark eye.
-- WarpVolume: ball marker in the middle, 60 wide.
function Drift.wormhole(parent: Instance, at: CFrame, opts: Options?): Model
	local options = named(opts)
	local model = Forms.model(parent, "Wormhole", true)
	local color = options.color or Forms.GLIMMER.crystals[2]
	local upright = at * Forms.turn(-90, 0, 0) -- +Y of the swirls looks to the front (-Z)
	for layer = 1, 2 do
		local front = layer == 1
		local swirl = Forms.model(model, if front then "SwirlFront" else "SwirlBack")
		local plane = upright * CFrame.new(0, if front then 5 else -7, 0)
		local add = Forms.adder(swirl, plane)
		local first: Part? = nil
		for arm = 0, 2 do
			for index = 1, 6 do
				local share = (index - 1) / 5
				local turn = arm * 120 + share * 130 * (if front then 1 else -1)
				local radius = 27 + 34 * share
				local wide = (if front then 15 else 19) * (1 - 0.62 * share)
				-- The eggs lie along the arm: a quarter turn plus the slope of the spiral.
				local frame = Forms.around(turn, radius, -8 * share) * Forms.turn(0, if front then -20 else 20, 0)
				local tone = Kit.mix(if front then color else S.teal, WHITE, 0.45 * (1 - share))
				local part = add(`Arm_{arm + 1}_{index}`, "Egg", V(29, wide * 0.5, wide), frame, tone, Forms.glow(0.12 + 0.4 * share))
				first = first or part
			end
		end
		Kit.setPivot(swirl, first :: Part, plane)
		Forms.motion(swirl, { spin = if front then 40 else -28 })
	end
	local add = Forms.adder(model, upright)
	local eye = add("Eye", "Egg", V(52, 20, 52), CFrame.identity, S.deep)
	add("EyeGlow", "Egg", V(62, 12, 62), CFrame.identity, WHITE, Forms.glow(0.35))
	Forms.marker(model, "WarpVolume", at, Vector3.one * 60)
	Kit.setPivot(model, eye, at)
	return done(model, opts)
end

-- Capsule: gold, because it can be opened. Under a small umbrella of light with a blinking lamp. 9 tall.
function Drift.capsule(parent: Instance, at: CFrame, opts: Options?): Model
	local model = Forms.model(parent, "SpaceCapsule")
	local add = Forms.adder(model, at)
	local body = add("Body", "Egg", V(5.4, 6.4, 5.4), CFrame.identity, GOLD)
	add("Belt", "Egg", V(5.8, 1.2, 5.8), CFrame.identity, CREAM)
	add("Window", "Egg", V(2.6, 2.6, 0.8), CFrame.new(0, 0.3, -2.6), Forms.POMPOM.lake)
	add("Glint", "Egg", V(0.5, 0.9, 0.3), CFrame.new(0.6, 0.8, -3), WHITE)
	add("Rod", "Upright", V(0.5, 1.8, 0.5), CFrame.new(0, 3.8, 0), INK)
	local lamp = add("Lamp", "Ball", Vector3.one * 1.5, CFrame.new(0, 5.2, 0), S.rose, Forms.NEON)
	Forms.motion(lamp, { pulse = 0.8, pulseSeconds = 1.2 })
	for index = 1, 3 do
		local foot = Forms.around(index * 120 + 60, 2.3, -2.9)
		add(`Foot_0{index}`, "Ball", Vector3.one * 1.3, foot, CREAM)
	end
	add("Bubble", "Ball", Vector3.one * 13, CFrame.new(0, 0.6, 0), Forms.POMPOM.bubble, { material = Enum.Material.Glass, transparency = 0.72 })
	Kit.setPivot(model, body, at)
	Forms.motion(model, { sway = 14, swayAxis = "Z", swaySeconds = 6, bob = 1.5, bobSeconds = 5 })
	return done(model, opts)
end

-- Star shards: five double pointed crystals in a loose ring, each with its own marker, to fly through and collect.
function Drift.shards(parent: Instance, at: CFrame, opts: Options?): Model
	local options = named(opts)
	local rng = Random.new(options.seed or 4)
	local model = Forms.model(parent, "StarShards")
	local tones = { S.star, S.lamp, S.teal }
	for index = 1, 5 do
		local shard = Forms.model(model, `Shard_0{index}`)
		local spot = at * Forms.around(index * 72, 12 + rng:NextNumber(-2, 2), rng:NextNumber(-4, 4)) * Forms.turn(0, 0, rng:NextNumber(-18, 18))
		local color = tones[index % 3 + 1]
		local add = Forms.adder(shard, spot)
		-- Two eggs crossed: a four pointed star, readable from any side, also as the smallest dot.
		local core = add("Star", "Egg", V(1.5, 6.4, 1.5), CFrame.identity, color, Forms.NEON)
		add("StarWide", "Egg", V(4.4, 1.5, 1.5), CFrame.identity, color, Forms.NEON)
		add("StarDeep", "Egg", V(1.5, 1.5, 4.4), CFrame.identity, color, Forms.NEON)
		add("Halo", "Ball", Vector3.one * 5.4, CFrame.identity, color, Forms.glow(0.82))
		Forms.marker(shard, "ShardPoint", spot)
		Kit.setPivot(shard, core, spot)
		Forms.motion(shard, { spin = 60, bob = 0.8, bobSeconds = 2 + index * 0.3 })
	end
	Kit.setPivot(model, Forms.marker(model, "Middle", at), at)
	return done(model, opts)
end

-- Aurora ribbon: a curtain 520 long and 90 high on a waving line along X. Bright hem, pale top.
function Drift.aurora(parent: Instance, at: CFrame, opts: Options?): Model
	local options = named(opts)
	local model = Forms.model(parent, "AuroraRibbon", true)
	local add = Forms.adder(model, at)
	local phase = (options.seed or 0) * 1.3
	local count = 18
	local function line(index: number): Vector3
		local x = (index / count - 0.5) * 520
		return V(x, math.sin(index * 0.5 + phase) * 9, math.sin(index * 0.62 + phase) * 46)
	end
	local first: Part? = nil
	for index = 1, count do
		local from, to = line(index - 1), line(index)
		local along = V(to.X - from.X, 0, to.Z - from.Z)
		local middle = (from + to) / 2
		local ends = math.min(index, count + 1 - index) / 5
		local tall = math.clamp(ends, 0.3, 1)
		local frame = CFrame.fromMatrix(middle, along.Unit, Vector3.yAxis)
		for row, item in { { high = 34, alpha = 0.3, color = Forms.GLIMMER.aurora[1] }, { high = 56, alpha = 0.7, color = Forms.GLIMMER.aurora[3] } } do
			local y = if row == 1 then 17 * tall else (34 + 28) * tall
			local size = V(along.Magnitude * 1.02, item.high * tall, 3)
			local look = Forms.glow(math.min(item.alpha + (1 - tall) * 0.35, 0.93))
			local part = add(string.format("Curtain_%d_%02d", row, index), "Block", size, frame * CFrame.new(0, y, 0), item.color, look)
			part:SetAttribute("PulsePhase", index / count)
			first = first or part
		end
	end
	Kit.setPivot(model, first :: Part, at)
	Forms.motion(model, { bob = 8, bobSeconds = 12, pulse = 0.35, pulseSeconds = 7 })
	return done(model, opts)
end

-- Solar sail: a paper flower that sails by itself. Four petals, a small pod with one round eye that looks where it flies.
function Drift.solarSail(parent: Instance, at: CFrame, opts: Options?): Model
	local options = named(opts)
	local color = options.color or Forms.POMPOM.puffs[2]
	local model = Forms.model(parent, "SolarSail")
	local add = Forms.adder(model, at)
	local pod = add("Pod", "Egg", V(7, 7, 11), CFrame.identity, CREAM)
	add("PodBelt", "Egg", V(7.3, 7.3, 2.2), CFrame.new(0, 0, 1.6), S.rose)
	add("EyeRim", "Egg", V(4.6, 4.6, 2), CFrame.new(0, 0.4, -4.6), INK)
	add("Eye", "Egg", V(3.4, 3.4, 1.6), CFrame.new(0, 0.4, -5.1), Forms.GLIMMER.vein, Forms.NEON)
	add("Glint", "Egg", V(0.9, 1.1, 0.6), CFrame.new(0.7, 1.2, -5.7), WHITE)
	add("Mast", "Front", V(1, 1, 14), CFrame.new(0, 0, 10), INK)
	for index = 1, 4 do
		local petal = CFrame.new(0, 0, 14) * Forms.turn(0, 0, index * 90 + 45) * Forms.turn(-16, 0, 0)
		add(`Sail_0{index}`, "Egg", V(17, 25, 1), petal * CFrame.new(0, 14.5, 0), if index % 2 == 0 then color else CREAM, { reflectance = 0.12 })
		add(`SailRib_0{index}`, "Egg", V(0.9, 25, 1.7), petal * CFrame.new(0, 14, 0), S.lamp)
		add(`SailTip_0{index}`, "Ball", Vector3.one * 2, petal * CFrame.new(0, 27, 0), S.lamp, Forms.NEON)
	end
	add("Hub", "Ball", Vector3.one * 4, CFrame.new(0, 0, 14), S.rose)
	Kit.setPivot(model, pod, at)
	Forms.motion(model, { sway = 10, swayAxis = "Z", swaySeconds = 8, bob = 3, bobSeconds = 7 })
	return done(model, opts)
end

-- Toy probe: somebody's old satellite. One wing is bent, a plaster holds the belly together, a flower grows out of the dish.
function Drift.probe(parent: Instance, at: CFrame, opts: Options?): Model
	local model = Forms.model(parent, "ToyProbe")
	local add = Forms.adder(model, at)
	local body = add("Body", "Upright", V(11, 10, 11), CFrame.identity, CREAM)
	add("Top", "Egg", V(11, 5, 11), CFrame.new(0, 5, 0), ST.coral)
	add("Bottom", "Egg", V(11, 5, 11), CFrame.new(0, -5, 0), ST.coral)
	add("Face", "Egg", V(8.4, 6, 3), CFrame.new(0, 0.4, -4.8), INK)
	for _, side in { -1, 1 } do -- half asleep
		add(if side < 0 then "EyeLeft" else "EyeRight", "Egg", V(1.6, 0.8, 0.7), CFrame.new(1.9 * side, 0.9, -6.2), Forms.GLIMMER.vein, Forms.NEON)
	end
	add("Mouth", "Egg", V(1.2, 0.5, 0.6), CFrame.new(0, -0.8, -6.3), Forms.GLIMMER.vein, Forms.NEON)
	-- Left wing straight, right wing bent in the middle.
	local wings = {
		{ at = CFrame.new(-11, 0, 0), broken = false },
		{ at = CFrame.new(-20.4, 0, 0), broken = false },
		{ at = CFrame.new(11, 0, 0), broken = false },
		{ at = CFrame.new(15.6, 0, 0) * Forms.turn(0, 0, -48) * CFrame.new(4.8, 0, 0), broken = true },
	}
	for index, wing in wings do
		add(`Panel_0{index}`, "Block", V(8.6, 0.9, 9), wing.at, Forms.GLIMMER.crystals[1], { reflectance = 0.12 })
		add(`PanelBar_0{index}`, "Side", V(9.4, 1.4, 1.4), wing.at, CREAM)
	end
	local patch = CFrame.new(4.1, -2.4, -3.9) * Forms.turn(0, -46, 0)
	for index, tilt in { 40, -40 } do
		add(`Plaster_0{index}`, "Egg", V(4.6, 1.5, 0.8), patch * Forms.turn(0, 0, tilt), S.lamp)
	end
	local neck = CFrame.new(1, 7, 0) * Forms.turn(0, 0, -14)
	add("Neck", "Upright", V(1.2, 5, 1.2), neck * CFrame.new(0, 1.4, 0), INK)
	add("Dish", "Egg", V(11, 3.6, 11), neck * CFrame.new(0, 4.6, 0), ST.shade)
	add("Soil", "Egg", V(9, 2.6, 9), neck * CFrame.new(0, 5.4, 0), ST.leaf)
	add("Stem", "Upright", V(0.7, 5, 0.7), neck * CFrame.new(0, 8.4, 0), Forms.POMPOM.meadowDark)
	for index = 1, 5 do
		local petal = neck * CFrame.new(0, 11.4, 0) * Forms.turn(-70, 0, 0) * Forms.turn(0, index * 72, 0) * CFrame.new(0, 0, -1.7)
		add(`Petal_0{index}`, "Egg", V(2.4, 0.9, 3), petal, S.rose)
	end
	add("Blossom", "Ball", Vector3.one * 2, neck * CFrame.new(0, 11.5, 0), S.lamp)
	Kit.setPivot(model, body, at)
	Forms.motion(model, { sway = 20, swayAxis = "X", swaySeconds = 16, bob = 2, bobSeconds = 9 })
	return done(model, opts)
end

-- Paper lanterns for the harbour: nine on an invisible line along X, 90 long, they sag in the middle and swing.
function Drift.lanterns(parent: Instance, at: CFrame, opts: Options?): Model
	local model = Forms.model(parent, "PaperLanterns")
	local add = Forms.adder(model, at)
	local colors = { S.lamp, Forms.POMPOM.dune, ST.window, S.rose }
	local first: Part? = nil
	for index = 1, 9 do
		local share = (index - 5) / 4
		local size = if index % 2 == 1 then 6.4 else 4.8
		local spot = CFrame.new(share * 42, share * share * 13, math.sin(index * 1.4) * 4)
		local part = add(`Lantern_0{index}`, "Egg", V(size, size * 0.86, size), spot, colors[index % #colors + 1], Forms.glow(0.12))
		add(`Cap_0{index}`, "Egg", V(size * 0.5, size * 0.2, size * 0.5), spot * CFrame.new(0, size * 0.42, 0), INK)
		add(`Tassel_0{index}`, "Egg", V(size * 0.14, size * 0.6, size * 0.14), spot * CFrame.new(0, -size * 0.66, 0), CREAM)
		first = first or part
	end
	Kit.setPivot(model, first :: Part, at)
	Forms.motion(model, { sway = 3, swayAxis = "X", swaySeconds = 5, bob = 1, bobSeconds = 6 })
	return done(model, opts)
end

return Drift
