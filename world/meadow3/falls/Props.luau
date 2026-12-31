--!strict
-- Small and middle props of the falls. Call: Props.bubbleVent(parent, at, { variant = 1..3, scale = 1, seed = 1 }).
--
-- DIMENSIONS at scale 1 (parts)
--   bubbleVent     5 | 7 | 9 wide, 2 high, glowing mouth, 2 to 4 bubbles above it            6 to 13
--   springHead     20 wide, 15 high: three basins on a stone stem, water runs over the rims   14 to 15
--   waterPlants    reeds 5 high | lily pads 8 wide | bubble bulbs 7 high                      6 to 8
--   bubbleCluster  5 | 7 | 9 wide, back (+Z) sits on the rock                                 5 to 10
--   lampBubble     5 | 8 | hanging 6: Neon core in a glass bubble                             4 to 5
--   rainbow        any span, 5 bands of 4.5 % of the radius, transparency 0.6                 5
--
-- WORKED EXAMPLE rainbow, span 60 at the origin: band 1 has the outer diameter 60, its ring key is 20 wide and 1 high, so
-- it is scaled by (3, 1, 3). After the turn around X its top lies at y = 30 and its feet at x = -30 and +30.

local Forms = require(script.Parent.Forms)

local C, ROCK, SOLID, NEON = Forms.C, Forms.ROCK, Forms.SOLID, Forms.NEON
local Kit = Forms.Kit
local v3 = Vector3.new

export type PropOptions = { variant: number?, scale: number?, seed: number? }

local Props = {}

local function read(opts: PropOptions?): (number, number, Random)
	local options: PropOptions = opts or {}
	local variant = ((options.variant or 1) - 1) % 3 + 1
	return variant, options.scale or 1, Forms.rng((options.seed or 1) * 5 + variant)
end

function Props.bubbleVent(parent: Instance, at: CFrame, opts: PropOptions?): Model
	local variant, scale, rng = read(opts)
	local model = Forms.model(parent, "BubbleVent")
	local wide = (3 + variant * 2) * scale
	local tall = (1.6 + variant * 0.4) * scale
	local bowl, mouth = Forms.basin(model, "VentStone", v3(wide, tall * 1.5, wide), at * CFrame.new(0, tall * 0.35, 0), ROCK.mid, C.glow, NEON)
	mouth.Name = "VentMouth"
	mouth:SetAttribute("Geyser", 6)
	Forms.move(mouth, "Pulse", 0.08, 2.6)
	for index = 1, 1 + variant do
		local angle = index * 2.3
		local size = rng:NextNumber(1.6, 2.6) * scale
		local place = at * CFrame.new(math.cos(angle) * wide * 0.52, size * 0.25, math.sin(angle) * wide * 0.52)
		Forms.egg(model, "VentPebble", v3(size, size * 0.8, size), place, if index % 2 == 0 then C.moss else ROCK.light)
	end
	local y = tall + 1.6 * scale
	for index = 1, 1 + variant do
		local size = (0.9 + index * 0.45) * scale
		local place = at * CFrame.new(rng:NextNumber(-0.8, 0.8) * scale, y, rng:NextNumber(-0.8, 0.8) * scale)
		Forms.bubble(model, "VentBubble", size, place.Position, rng, 1.4)
		y += size * 1.5
	end
	return Forms.finish(model, bowl, at)
end

-- The source of all water in the district.
function Props.springHead(parent: Instance, at: CFrame, opts: PropOptions?): Model
	local _, scale, rng = read(opts)
	local model = Forms.model(parent, "SpringHead")
	local function put(x: number, y: number, z: number): CFrame
		return at * CFrame.new(x * scale, y * scale, z * scale)
	end
	local wet = Kit.mix(C.water, C.white, 0.3)
	local base = Forms.basin(model, "SpringBowl", v3(20, 4.6, 20) * scale, put(0, 1.4, 0), ROCK.mid, C.water)
	Forms.loaf(model, "SpringStem", v3(6.4, 6.4, 6.4) * scale, put(0, 4.4, 0), ROCK.dark, SOLID)
	Forms.basin(model, "SpringBowl", v3(12.4, 3.6, 12.4) * scale, put(0, 8, 0), ROCK.light, wet)
	Forms.loaf(model, "SpringStem", v3(3.8, 4, 3.8) * scale, put(0, 10.4, 0), ROCK.mid)
	Forms.basin(model, "SpringBowl", v3(6.8, 2.6, 6.8) * scale, put(0, 12.6, 0), ROCK.light, C.glow, NEON)
	for index = 1, 3 do -- tongues of water over the rims
		local angle = index * 2.1
		local out = v3(math.cos(angle), 0, math.sin(angle))
		local upper = index == 1
		local place = put(out.X * (if upper then 3.6 else 6.3), if upper then 10.8 else 5.6, out.Z * (if upper then 3.6 else 6.3))
		local tongue = Forms.loaf(
			model,
			"SpringTongue",
			v3(2.4, if upper then 4 else 5.8, 1.6) * scale,
			place * CFrame.Angles(0, -angle + math.pi / 2, 0),
			wet
		)
		tongue.CastShadow = false
		Forms.move(tongue, "Scroll", 8, 1.4, index / 3)
	end
	Forms.bubble(model, "SpringBubble", 4.4 * scale, put(0, 16.4, 0).Position, rng, 1.2)
	local source = Forms.point(model, "SpringSource", put(0, 14, 0))
	Forms.emitter(source, "SpringMist", 1.6 * scale, 6, 5, 1.6, C.white)
	return Forms.finish(model, base, at)
end

function Props.waterPlants(parent: Instance, at: CFrame, opts: PropOptions?): Model
	local variant, scale, rng = read(opts)
	local model = Forms.model(parent, "WaterPlants")
	local first: BasePart? = nil
	if variant == 1 then -- reeds with soft heads
		for index = 1, 4 do
			local angle = index * 1.7
			local foot = at * CFrame.new(math.cos(angle) * 1.3 * scale, -0.4, math.sin(angle) * 1.1 * scale)
			local tall = (3.4 + index * 0.7) * scale
			local top = foot * CFrame.Angles(math.sin(angle) * 0.16, 0, -math.cos(angle) * 0.16) * CFrame.new(0, tall, 0)
			local stem = Forms.rod(model, "ReedStem", foot.Position, top.Position, 0.5 * scale, C.forest)
			first = first or stem
			local head = Forms.egg(model, "ReedHead", v3(1.3, 2.4, 1.3) * scale, top, if index % 2 == 0 then C.pink else C.lilac)
			Forms.move(head, "Sway", 5, 3.2, index / 4)
		end
	elseif variant == 2 then -- pads and one blossom, `at` = water line
		for index = 1, 4 do
			local wide = (4.8 - index * 0.7) * scale
			local angle = index * 2
			local away = if index == 1 then 0 else 3.4 * scale
			local place = at * CFrame.new(math.cos(angle) * away, 0.12 + index * 0.02, math.sin(angle) * away)
			local pad = Forms.cake(model, "LilyPad", v3(wide, 0.5, wide), place, if index % 2 == 0 then C.moss else C.grass)
			pad.CastShadow = false
			first = first or pad
			Forms.move(pad, "Bob", 0.15, 3, index / 4)
		end
		Forms.egg(model, "LilyBlossom", v3(2.4, 1.3, 2.4) * scale, at * CFrame.new(0, 0.8 * scale, 0), C.pink)
		Forms.ball(model, "LilyHeart", 1.1 * scale, (at * CFrame.new(0, 1.4 * scale, 0)).Position, C.sunny)
	else -- bulbs with a bubble on top
		for index = 1, 2 do
			local x = (index - 1.5) * 2.8 * scale
			local tall = (3 + index * 1.4) * scale
			local foot = at * CFrame.new(x, 0, (index - 1.5) * scale)
			local stem = Forms.loaf(model, "BulbStem", v3(1.5 * scale, tall, 1.5 * scale), foot * CFrame.new(0, tall / 2 - 0.4, 0), C.forest)
			first = first or stem
			Forms.egg(model, "BulbLeaf", v3(3.6, 1.1, 2.6) * scale, foot * CFrame.new(0, 0.9 * scale, 0), C.moss)
			Forms.bubble(model, "BulbBubble", (1.5 + index * 0.45) * scale, (foot * CFrame.new(0, tall + 0.6 * scale, 0)).Position, rng, 0.2)
		end
	end
	return Forms.finish(model, first :: BasePart, at)
end

function Props.bubbleCluster(parent: Instance, at: CFrame, opts: PropOptions?): Model
	local variant, scale, rng = read(opts)
	local model = Forms.model(parent, "BubbleCluster")
	local first: BasePart? = nil
	for index = 1, 2 + variant do
		local size = (4.4 - index * 0.5 + variant * 0.4) * scale
		local angle = index * 2.4
		local away = if index == 1 then 0 else (1.4 + index * 0.45) * scale
		local place = at * CFrame.new(math.cos(angle) * away, math.sin(angle) * away, -size * 0.38)
		local ball = Forms.bubble(model, "RockBubble", size, place.Position, rng, 0.12)
		first = first or ball
	end
	Forms.egg(model, "ClusterMoss", v3(4.4 + variant * 0.7, 3.6 + variant * 0.7, 1.6) * scale, at * CFrame.new(0.6 * scale, -0.8 * scale, 0), C.moss)
	return Forms.finish(model, first :: BasePart, at)
end

-- Variant 1 stands low, 2 stands high, 3 hangs from `at` (ceiling point).
function Props.lampBubble(parent: Instance, at: CFrame, opts: PropOptions?): Model
	local variant, scale, _ = read(opts)
	local model = Forms.model(parent, "LampBubble")
	local hanging = variant == 3
	local long = (if variant == 2 then 5.4 else 2.6) * scale
	local center = at * CFrame.new(0, if hanging then -long - 1.6 * scale else long + 1.4 * scale, 0)
	local stemEnd = at * CFrame.new(0, if hanging then -long else long, 0)
	local first: BasePart
	if hanging then
		first = Forms.rod(model, "LampVine", stemEnd.Position, at.Position, 0.5 * scale, C.forest)
	else
		first = Forms.loaf(model, "LampStem", v3(1.3 * scale, long + 1, 1.3 * scale), at * CFrame.new(0, long / 2 - 0.3, 0), ROCK.light)
		Forms.egg(model, "LampFoot", v3(3.4, 1.6, 3.4) * scale, at * CFrame.new(0, 0.3 * scale, 0), C.moss)
	end
	local core = Forms.ball(model, "LampCore", 1.9 * scale, center.Position, C.sunny, NEON)
	Forms.move(core, "Pulse", 0.08, 3)
	Kit.glowsAtNight(core, C.sunny)
	local shell = Forms.ball(model, "LampGlass", 3.7 * scale, center.Position, Kit.mix(C.water, C.white, 0.5), Forms.GLASS)
	shell.CastShadow = false
	return Forms.finish(model, first, at)
end

-- Upright arc over `at`, seen from the front. Place it behind the mist, feet hidden in foam or bushes.
function Props.rainbow(parent: Instance, at: CFrame, span: number, opts: { transparency: number? }?): Model
	local model = Forms.model(parent, "Rainbow")
	local look = { transparency = (opts and opts.transparency) or 0.6 }
	local first: BasePart? = nil
	for index, color in { C.coral, C.sunny, C.moss, C.water, C.lilac } do
		-- Each band is 5 % of the radius thick; steps of 4.6 % overlap a little, depths differ so faces never fight.
		local band = Forms.bow(model, "RainbowBand", span * (1 - (index - 1) * 0.046), 1.2 - index * 0.12, at, color, look)
		if band then
			band.CastShadow = false
			first = first or band
		end
	end
	local feet = Forms.point(model, "RainbowFeet", at, v3(span, 1, 1))
	return Forms.finish(model, first or feet, at)
end

Props.FAMILIES = { "bubbleVent", "springHead", "waterPlants", "bubbleCluster", "lampBubble" }

return Props
