--!strict
-- Bubble geysers and pastel sinter pools.
--
-- DIMENSIONS of a geyser (studs)
--   size   foot   height   mouth   bubbles   interval in s   push in studs
--   1        8      3.4     2.6       3           5              18
--   2       13      6.4     4         4           8              30
--   3       19     10.4     5.6       5          12              44
--   4       27     15.5     7.4       6          18              62
-- The cone is a stack of 1, 2, 4 or 5 cakes and a bowl on top. Steps are 1.8 to 2.3 high, the bowl 1.6 to 4.2.
--
-- WORKED EXAMPLE size 2 at the origin: steps = 2, each (6.4 - 2.2) / 2 = 2.1 high. Step 1: diameter 13, y from -0.4 to 2.1.
-- Step 2: 13 - 1/2 * (13 - 6.4) = 9.7, y 2.1 to 4.2. Bowl 7.2 wide from 4.2 to 6.4, water inside at about y 6.1.

local Forms = require(script.Parent.Forms)

local C, ROCK, SOLID, NEON = Forms.C, Forms.ROCK, Forms.SOLID, Forms.NEON
local Kit = Forms.Kit
local v3 = Vector3.new

-- Sinter: warm and pale below, cool on top, so the pools read as steps.
local SINTER = { C.cream, Kit.mix(C.cream, C.pink, 0.42), Kit.mix(C.cream, C.sunny, 0.55), Kit.mix(C.pearl, C.lilac, 0.35) }

-- A cone goes from cream at the foot over pink to lilac at the top. Changing colours would look like a stacking toy.
local function coneTone(share: number): Color3
	if share < 0.5 then
		return Kit.mix(C.cream, Kit.mix(C.cream, C.pink, 0.55), share * 2)
	end
	return Kit.mix(Kit.mix(C.cream, C.pink, 0.55), Kit.mix(C.pearl, C.lilac, 0.4), share * 2 - 1)
end

type Measure = { foot: number, height: number, mouth: number, bubbles: number, interval: number, push: number }
local SIZES: { Measure } = {
	{ foot = 8, height = 3.4, mouth = 2.6, bubbles = 3, interval = 5, push = 18 },
	{ foot = 13, height = 6.4, mouth = 4, bubbles = 4, interval = 8, push = 30 },
	{ foot = 19, height = 10.4, mouth = 5.6, bubbles = 5, interval = 12, push = 44 },
	{ foot = 27, height = 15.5, mouth = 7.4, bubbles = 6, interval = 18, push = 62 },
}

local Geysers = {}

function Geysers.geyser(parent: Instance, at: CFrame, opts: { size: number?, seed: number? }?): Model
	local options = opts or {}
	local kind = math.clamp(options.size or 2, 1, 4)
	local size = SIZES[kind]
	local rng = Forms.rng((options.seed or 1) * 11 + kind)
	local model = Forms.model(parent, "BubbleGeyser")
	local crater = size.mouth * 1.8
	local rim = size.height * 0.22 + 0.8
	local steps = kind + 1 - (if kind <= 2 then 1 else 0)
	local rise = (size.height - rim) / steps
	local first: BasePart? = nil
	for index = 1, steps do
		local wide = size.foot - (index - 1) / steps * (size.foot - crater * 0.9)
		local low = if index == 1 then -0.4 else (index - 1) * rise
		local tall = index * rise - low + 0.5
		local place = at * CFrame.new(rng:NextNumber(-0.06, 0.06) * wide, low + tall / 2 - 0.2, rng:NextNumber(-0.06, 0.06) * wide)
		local turned = place * CFrame.Angles(0, index, 0)
		local step = Forms.cake(model, "GeyserStep", v3(wide, tall, wide), turned, Forms.vary(coneTone(index / steps), rng, 0.04), SOLID)
		first = first or step
	end
	local bowlAt = at * CFrame.new(0, size.height - rim / 2, 0)
	local _, mouth = Forms.basin(model, "GeyserBowl", v3(crater, rim + 0.4, crater), bowlAt, C.pearl, C.glow, NEON)
	mouth.Name = "GeyserMouth"
	mouth:SetAttribute("Geyser", size.interval) -- seconds between two eruptions
	mouth:SetAttribute("Push", size.push) -- height the client may throw a player or a bubble
	Forms.move(mouth, "Pulse", 0.06, 2.2)

	-- Rim stones around the foot, one of them mossy.
	local stones = 3 + kind
	for index = 1, stones do
		local angle = (index + rng:NextNumber(-0.25, 0.25)) / stones * math.pi * 2
		local wide = size.foot * 0.12 + rng:NextNumber(1.4, 2.6)
		local place = at * CFrame.Angles(0, angle, 0) * CFrame.new(0, wide * 0.18, -size.foot * 0.52)
		local tone = Forms.ROCK_LIST[index % 3 + 1]
		Forms.loaf(model, "GeyserStone", v3(wide * 1.2, wide * 0.8, wide), place * CFrame.Angles(0, index, 0), tone, SOLID)
		if index == 1 then
			Forms.egg(model, "GeyserMoss", v3(wide, wide * 0.4, wide * 0.8), place * CFrame.new(0, wide * 0.42, 0), C.moss)
		end
	end

	-- Bubble stream: small at the mouth, larger and wider apart further up.
	local y = size.height + size.mouth * 0.5
	for index = 1, size.bubbles do
		local wide = size.mouth * (0.34 + index * 0.13)
		local sway = size.mouth * 0.32 * index / size.bubbles
		local place = at * CFrame.new(math.sin(index * 2.2) * sway, y + wide / 2, math.cos(index * 2.2) * sway)
		Forms.bubble(model, "GeyserBubble", wide, place.Position, rng, size.mouth * 0.5)
		y += wide * 1.35
	end
	-- Two puffs of steam that hang beside the mouth.
	for index = 1, 2 do
		local wide = size.mouth * (0.95 - index * 0.25)
		local side = if index == 1 then 0.8 else -0.75
		local place = at * CFrame.new(size.mouth * side, size.height + size.mouth * (0.2 + index * 0.22), size.mouth * 0.3)
		local puff = Forms.egg(model, "SteamPuff", v3(wide, wide * 0.66, wide * 0.8), place, C.white, { transparency = 0.3 })
		puff.CastShadow = false
		Forms.move(puff, "Bob", 0.6, 3.4, index * 0.5)
	end
	Forms.emitter(mouth, "Steam", size.mouth * 0.7, 3 + kind, size.push * 0.2, 2.2, C.white)
	Forms.point(model, "LaunchPoint", at * CFrame.new(0, size.height + 1, 0))
	return Forms.finish(model, first :: BasePart, at)
end

-- Fan of round pools that step down towards the front. 24 x 26 studs at scale 1, 8 high.
-- Highest pool behind, 3.4 up per level; a player can walk all of them.
function Geysers.sinterTerrace(parent: Instance, at: CFrame, opts: { scale: number?, seed: number? }?): Model
	local options = opts or {}
	local scale = options.scale or 1
	local rng = Forms.rng(options.seed or 17)
	local model = Forms.model(parent, "SinterTerrace")
	-- x, z, diameter, height of the rim, colour
	local pools = {
		{ 0, 8, 14, 8, 4 },
		{ -7.5, 1.5, 11, 5.6, 2 },
		{ 6.5, 0.5, 12.5, 5, 2 },
		{ -1, -4.5, 11, 3.3, 3 },
		{ -10.5, -7, 8.6, 2.2, 1 },
		{ 8, -8.5, 10, 2.4, 1 },
		{ -1.5, -12, 8.4, 1.3, 1 },
	}
	local first: BasePart? = nil
	for index, pool in pools do
		local wide, high = pool[3] * scale, pool[4] * scale
		local tall = high + 1
		-- The bowl is only the upper part, a cake below carries the high ones.
		local bowlTall = math.min(tall, 4.4 * scale)
		local place = at * CFrame.new(pool[1] * scale, high - bowlTall / 2, pool[2] * scale) * CFrame.Angles(0, index, 0)
		local water = Kit.mix(C.water, if index % 2 == 0 then C.white else C.glow, 0.3)
		local bowl = Forms.basin(model, "SinterPool", v3(wide, bowlTall, wide), place, SINTER[pool[5]], water)
		first = first or bowl
		if tall > bowlTall then
			local under = tall - bowlTall + 1
			local size = v3(wide * 1.06, under, wide * 1.06)
			local low = at * CFrame.new(pool[1] * scale, under / 2 - 1, pool[2] * scale)
			Forms.cake(model, "SinterFoot", size, low, SINTER[pool[5] % 4 + 1], SOLID)
		end
		-- Thick drips under the front rim, like icing.
		for drip = 1, if high > 2 then 2 else 0 do
			local angle = rng:NextNumber(-0.3, 0.3) + (drip - 1.5) * 1.1
			local long = math.min(high * 0.62, 3.6 * scale)
			local edge = at
				* CFrame.new(pool[1] * scale, high - bowlTall * 0.45 - long * 0.36, pool[2] * scale)
				* CFrame.Angles(0, angle, 0)
				* CFrame.new(0, 0, -wide * 0.475)
			Forms.egg(model, "SinterDrip", v3(2.8 * scale, long, 1.8 * scale), edge, SINTER[pool[5]])
		end
	end
	return Forms.finish(model, first :: BasePart, at)
end

-- The whole field, about 74 wide and 60 deep: four geysers, the terrace, vents of bubbles and stones between them.
function Geysers.field(parent: Instance, at: CFrame, opts: { seed: number? }?): Model
	local seed = (opts and opts.seed) or 1
	local rng = Forms.rng(seed * 23)
	local model = Forms.model(parent, "GeyserField")
	local list = {
		{ size = 4, x = 14, z = 14 },
		{ size = 3, x = -26, z = 12 },
		{ size = 2, x = 26, z = -13 },
		{ size = 1, x = -26, z = -12 },
		{ size = 1, x = 10, z = -21 },
	}
	local first: BasePart? = nil
	for index, item in list do
		local geyser = Geysers.geyser(model, at * CFrame.new(item.x, 0, item.z), { size = item.size, seed = seed + index })
		first = first or geyser.PrimaryPart
	end
	Geysers.sinterTerrace(model, at * CFrame.new(-5, 0, -4), { seed = seed })
	for index = 1, 8 do -- pale crusts on the ground tie the pieces together
		local angle = index * 2.4
		local away = 12 + index * 2.6
		local wide = rng:NextNumber(7, 13)
		local place = at * CFrame.new(math.cos(angle) * away, 0.05 + index * 0.03, math.sin(angle) * away * 0.75)
		Forms.cake(model, "SinterCrust", v3(wide, 0.7, wide * 0.8), place * CFrame.Angles(0, index, 0), SINTER[index % 4 + 1]).CastShadow = false
	end
	for index = 1, 5 do
		local angle = index * 1.3 + 0.4
		local wide = rng:NextNumber(3, 5)
		local place = at * CFrame.new(math.cos(angle) * 34, wide * 0.2, math.sin(angle) * 26)
		Forms.loaf(model, "FieldStone", v3(wide * 1.3, wide * 0.8, wide), place * CFrame.Angles(0, index * 2, 0), ROCK.mid, SOLID)
	end
	return Forms.finish(model, first :: BasePart, at)
end

return Geysers
