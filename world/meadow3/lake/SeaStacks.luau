--!strict
-- Sea stacks and the rock arch.
--   SeaStacks.stack(parent, at, { size = 20 | 35 | 50, seed })   `at` = water surface, goes down to -depth
--   SeaStacks.arch(parent, at, { seed })                         walk through along Z
--
--   stack 20   13 wide, 4 bands; 4 hop ledges
--   stack 35   17 wide, 6 bands; 6 hop ledges to the top
--   stack 50   22 wide, 8 bands; 9 hop ledges, under the seventh a niche with ShardNook, 23.5 above the water
--   arch       42 wide, 33 high, 17 deep; opening 20 wide, 21 high
--
-- Silhouette of a stack: wide foot, thin waist at 30 percent, wide shoulder at 80 percent, green cap. Like a sweet in paper.
-- Worked example for the bands of size 35: 6 bands, band 3 has t = (3 - 0.5) / 6 = 0.42. profile(0.42) = 0.65, so it is
-- 17 * 0.65 = 11 wide, 5.3 high and reaches from 10.5 to 15.8.

local Kit = require(script.Parent.Parent.Parent.Kit)
local U = require(script.Parent.Util)

local v3 = Vector3.new
local C = U.C
local SOLID = U.SOLID

local SeaStacks = {}

-- Width over the height, 0 at the water, 1 at the cap.
local function profile(t: number): number
	local waist = math.exp(-((t - 0.36) / 0.2) ^ 2) * 0.34
	local shoulder = math.exp(-((t - 0.84) / 0.16) ^ 2) * 0.16
	return 1 - waist + shoulder - 0.1 * t
end

local TONES = { 0.1, 0.6, 0, 0.35, 0.8, 0.15, 0.5, 0 }
local function tone(index: number): Color3
	return Kit.mix(C.stone, C.pearl, TONES[(index - 1) % #TONES + 1])
end

local LAYOUT = {
	[20] = { wide = 13, bands = 4, hops = 4, turn = 55, cheeks = 2 },
	[35] = { wide = 17, bands = 6, hops = 6, turn = 50, cheeks = 2 },
	[50] = { wide = 22, bands = 8, hops = 9, turn = 42, cheeks = 3 },
}

local function hopLedge(model: Model, at: CFrame, wide: number, index: number): Part
	local part = Kit.part(model, `Ledge_0{index}`, "Upright", v3(wide, 1.6, wide), at * CFrame.new(0, -0.8, 0), C.grass, SOLID)
	U.ground(part)
	Kit.part(model, "LedgeRock", "Egg", v3(wide * 0.98, 5, wide * 0.98), at * CFrame.new(0, -2.75, 0), Kit.mix(C.stone, C.pearl, 0.3))
	return part
end

function SeaStacks.stack(parent: Instance, at: CFrame, opts: U.Options?): Model
	local rng = U.random(opts)
	local wanted = opts and opts.size or 35
	local size = if wanted <= 27 then 20 elseif wanted <= 42 then 35 else 50
	local plan = LAYOUT[size]
	local depth = opts and opts.depth or 10
	local model = Kit.model(parent, `SeaStack{size}`)
	local lean = v3(rng:NextNumber(-0.08, 0.08), 0, rng:NextNumber(-0.08, 0.08)) -- the axis wanders, studs per stud

	local foot = Kit.part(model, "Foot", "Upright", v3(plan.wide * 0.98, depth, plan.wide * 0.98), at * CFrame.new(0, -depth / 2, 0), tone(8), SOLID)
	local capY = size - 3.5
	local high = capY / plan.bands
	for index = 1, plan.bands do
		local t = (index - 0.5) / plan.bands
		local y = (index - 0.5) * high
		local wide = plan.wide * profile(t)
		local spot = at * CFrame.new(lean * y) * CFrame.new(rng:NextNumber(-0.4, 0.4), y, rng:NextNumber(-0.4, 0.4))
		U.band(model, `Band_0{index}`, wide, high, spot, tone(index), 1.08)
		local turn = rng:NextNumber(0, 360)
		for cheek = 1, plan.cheeks do
			local across = wide * rng:NextNumber(0.45, 0.62)
			local degrees = turn + cheek * 360 / plan.cheeks + rng:NextNumber(-30, 30)
			Kit.part(model, "Cheek", "Egg", v3(across, high * rng:NextNumber(1.2, 1.6), wide * 0.36), U.around(spot, degrees, wide * 0.4, 0), tone(index))
		end
	end

	-- Cap: a lawn one can stand on, drips over the edge, a small dome.
	local top = at * CFrame.new(lean * capY) * CFrame.new(0, capY, 0)
	local capWide = plan.wide * profile(1) + 1.2
	local cap = Kit.part(model, "Cap", "Upright", v3(capWide, 2.4, capWide), top * CFrame.new(0, 1, 0), C.grass, SOLID)
	U.ground(cap)
	local drips = if size == 20 then 5 elseif size == 35 then 6 else 8
	for index = 1, drips do
		local wide = 2 * math.pi * capWide / 2 / drips
		local drip = v3(wide * rng:NextNumber(0.95, 1.2), rng:NextNumber(3, 6), 2.8)
		Kit.part(model, "Drip", "Egg", drip, U.around(top, index * 360 / drips, capWide / 2 - 0.7, 0.35), C.grass)
	end
	-- A tuft tree of three balls makes each cap a different outline.
	local tree = U.around(top, rng:NextNumber(0, 360), capWide * 0.2, 2.2)
	if size == 20 then
		Kit.part(model, "Bush", "Egg", v3(4.4, 3.6, 4.4), tree * CFrame.new(0, 1, 0), C.forest)
		Kit.part(model, "Bush", "Egg", v3(3, 2.6, 3), tree * CFrame.new(2.2, 0.6, 0.6), C.field)
	else
		local tall = if size == 35 then 6 else 8
		U.rod(model, "Trunk", (tree * CFrame.new(0, -0.5, 0)).Position, (tree * CFrame.new(1.2, tall, 0)).Position, 1.3, C.bark)
		Kit.part(model, "Crown", "Egg", v3(tall, tall * 0.72, tall), tree * CFrame.new(1.2, tall + 0.6, 0), C.pink)
		Kit.part(model, "Crown", "Egg", v3(tall * 0.62, tall * 0.5, tall * 0.62), tree * CFrame.new(3.8, tall - 0.6, 0.8), C.berry)
		Kit.part(model, "Crown", "Egg", v3(tall * 0.6, tall * 0.46, tall * 0.6), tree * CFrame.new(-1.6, tall - 0.9, -0.6), Kit.mix(C.pink, C.white, 0.35))
	end

	-- Hop ledges wind up, 42 to 55 degrees on each time. All rises are equal, the last one ends on the cap (its top is capY + 2.2).
	-- Size 35: (31.5 + 2.2 - 1.6) / 6 = 5.35 per hop; a default jump reaches 7.2. Centres lie about 9 studs apart, ledges are
	-- 6.4 wide, so the gap is about 3 studs (at 5.3 up a default jump carries 6.5 studs forward). A ledge stands outside of everything that is less than 7 studs above it.
	local startAt = rng:NextNumber(0, 360)
	local rise = (capY + 2.2 - 1.6) / plan.hops
	local function reachAt(y: number): number
		local widest = if y + 7 > capY then capWide else 0
		for index = 1, plan.bands do
			if index * high > y - 1 and (index - 1) * high < y + 7 then
				widest = math.max(widest, plan.wide * profile((index - 0.5) / plan.bands))
			end
		end
		return widest / 2 + 2
	end
	for index = 1, plan.hops do
		local y = 1.6 + (index - 1) * rise
		hopLedge(model, U.around(at * CFrame.new(lean * y), startAt + index * plan.turn, reachAt(y), y), 6.4, index)
	end

	if size == 50 then
		-- Niche under ledge 7, whose rock is its roof: invisible from above. From ledge 6 one drops 4.3 studs onto its floor.
		local nookY = 1.6 + 6 * rise - 9.5
		local nookAt = U.around(at * CFrame.new(lean * nookY), startAt + 7 * plan.turn, plan.wide * 0.36 + 4.2, nookY)
		Kit.part(model, "NookFloor", "Upright", v3(11, 1.8, 11), nookAt * CFrame.new(0, -0.95, 0), C.grass, SOLID)
		Kit.part(model, "NookFloorRock", "Egg", v3(11, 8, 11), nookAt * CFrame.new(0, -4.9, 0), tone(1))
		for _, side in { -1, 1 } do
			Kit.part(model, "NookSide", "Egg", v3(4.4, 12, 7), nookAt * CFrame.new(side * 4.8, 3.2, 0.6), tone(4))
		end
		Kit.part(model, "NookLintel", "Egg", v3(13, 5, 9), nookAt * CFrame.new(0, 8.4, 0.2), tone(2))
		local glow = Kit.part(model, "NookCrystal", "Egg", v3(1.3, 3, 1.3), nookAt * CFrame.new(2, 1.2, 2.4) * U.tilt(8, 0, -14), C.glow, U.NEON)
		U.motion(glow, { Pulse = 2.8 })
		U.point(model, "ShardNook", nookAt * CFrame.new(-0.4, 1, 0.8))
	end
	U.point(model, "TopView", top * CFrame.new(0, 2.7, 0))
	U.foamWreath(model, "Foam", at, plan.wide * 0.53, if size == 50 then 11 else 8, rng)
	return U.finish(model, foot, at)
end

-- Arch: rock strata that all share one hole. Each layer is a round slab, cut by the opening and pressed oval.
-- Hole: a lying cylinder 20 wide with its middle at y 11, plus a block below it.
-- Worked example, layer 3 (y 9.5 .. 14): drawn as a drum 39 wide centred on 0, the cylinder lies at 11 - 11.75 = -0.75. After
-- the cut the depth is pressed with 17 / 39; the hole runs along Z and does not change by that.
local STRATA = {
	{ from = -8, to = 4.6, wide = 42, tone = 0.1 },
	{ from = 4.6, to = 9.5, wide = 39, tone = 0.65 },
	{ from = 9.5, to = 14, wide = 36.5, tone = 0 },
	{ from = 14, to = 18, wide = 38, tone = 0.4 },
	{ from = 18, to = 23, wide = 35, tone = 0.05 },
	{ from = 23, to = 27, wide = 36.5, tone = 0.75 },
	{ from = 27, to = 31.4, wide = 33, tone = 0.2 },
}
local HOLE, HOLE_Y, ARCH_DEPTH = 20, 11, 17

function SeaStacks.arch(parent: Instance, at: CFrame, opts: U.Options?): Model
	local rng = U.random(opts)
	local model = Kit.model(parent, "RockArch")
	local first: BasePart? = nil
	for index, layer in STRATA do
		local high, middle = layer.to - layer.from, (layer.to + layer.from) / 2
		local color = Kit.mix(C.stone, C.pearl, layer.tone)
		local spot = at * CFrame.new(rng:NextNumber(-0.4, 0.4), middle, 0)
		local cutHere = middle - high / 2 < HOLE_Y + HOLE / 2
		local made: BasePart? = nil
		if cutHere then
			-- The only shape of this district with exact collision: one walks through it.
			made = U.carved(model, `Stratum_0{index}`, `Arch {index}`, { { shape = "Upright", size = v3(layer.wide, high, layer.wide), at = CFrame.identity } }, {
				{ shape = "Front", size = v3(HOLE, HOLE, 60), at = CFrame.new(0, HOLE_Y - middle, 0) },
				{ shape = "Block", size = v3(HOLE, 40, 60), at = CFrame.new(0, HOLE_Y - middle - 20, 0) },
			}, v3(1, 1, ARCH_DEPTH / layer.wide), spot, color, SOLID, Enum.CollisionFidelity.PreciseConvexDecomposition)
		else
			made = U.carved(model, `Stratum_0{index}`, `Arch {index}`, {
				-- Two drums, one turned by half a side: joined they are a shape that may be pressed oval, a cylinder may not.
				{ shape = "Upright", size = v3(layer.wide, high, layer.wide), at = CFrame.identity },
				{ shape = "Upright", size = v3(layer.wide, high, layer.wide), at = CFrame.Angles(0, math.pi / 24, 0) },
			}, {}, v3(1, 1, ARCH_DEPTH / layer.wide), spot, color, SOLID, Enum.CollisionFidelity.Hull)
		end
		if made == nil then
			-- Plain: two blocks beside the hole (its half width at this height), or one across.
			local dy = math.max(middle - HOLE_Y, 0)
			local free = if dy < HOLE / 2 then math.sqrt((HOLE / 2) ^ 2 - dy * dy) else 0
			local wide = (layer.wide - 2 * free) / 2
			for _, side in { -1, 1 } do
				made = Kit.part(model, `Stratum_0{index}`, "Block", v3(wide, high, ARCH_DEPTH * 0.8), spot * CFrame.new(side * (free + wide / 2), 0, 0), color, SOLID)
			end
		end
		first = first or made
		-- Pillows on both ends make the edges soft. They fill the leg from just outside the hole to 1 stud beyond the slab.
		-- Layer 2: hole edge 10 at y 7.05 (below the middle), slab edge 19.5: 9.9 wide, middle at 15.55.
		local above = math.max(middle - HOLE_Y, 0)
		local edge = if above < HOLE / 2 then math.sqrt((HOLE / 2) ^ 2 - above * above) else 4
		local wide = layer.wide / 2 - edge + 0.4
		for _, side in { -1, 1 } do
			local tall = if index == 1 then 10 else high * rng:NextNumber(1.55, 1.9)
			local pillow = v3(wide, tall, ARCH_DEPTH * rng:NextNumber(0.98, 1.16))
			Kit.part(model, "Pillow", "Egg", pillow, spot * CFrame.new(side * (edge + 0.6 + wide / 2), if index == 1 then 3.4 else 0, 0), color)
		end
		if index >= 5 then -- the bridge part gets long pillows through the whole depth, only as deep as the hole allows
			for part = 1, 3 do
				local x = (part - 2) * 8.6 + (index % 2) * 3 - 1.5
				local size = v3(rng:NextNumber(9, 12), high * 1.05, ARCH_DEPTH * rng:NextNumber(1.02, 1.12))
				Kit.part(model, "Pillow", "Egg", size, spot * CFrame.new(x, if index == 5 then 1 else 0, 0), Kit.mix(color, C.pearl, 0.1))
			end
		end
	end
	-- Lawn on top with drips, more of them on the front than one would plan.
	for _, spot in { { x = -9, wide = 17 }, { x = 0, wide = 19 }, { x = 9, wide = 17 } } do
		local lawn = Kit.part(model, "Lawn", "Upright", v3(spot.wide, 2 + spot.wide * 0.01, spot.wide), at * CFrame.new(spot.x, 31.8, 0), C.grass, SOLID)
		U.ground(lawn)
	end
	for index = 1, 12 do
		local x = -14.5 + ((index - 1) % 6) * 5.8
		local side = if index <= 6 then -1 else 1
		local z = side * (8.9 - math.max(math.abs(x) - 9, 0) * 0.5)
		Kit.part(model, "Drip", "Egg", v3(rng:NextNumber(5.6, 7.4), rng:NextNumber(3.6, 8), 3), at * CFrame.new(x, 31, z), C.grass)
	end
	for _, side in { -1, 1 } do
		Kit.part(model, "DripEnd", "Egg", v3(4, 6, 10), at * CFrame.new(side * 17, 30.8, 0), C.grass)
	end
	-- Hanging blossoms in the opening move a little.
	for index = 1, 5 do
		local x = -7 + index * 2.4
		local ceiling = HOLE_Y + math.sqrt((HOLE / 2) ^ 2 - x * x)
		local long = rng:NextNumber(2, 4.4)
		local vine = Kit.model(model, `Vine_0{index}`)
		local spot = at * CFrame.new(x, ceiling, -5 + (index % 3) * 3)
		local stem = Kit.part(vine, "Stem", "Upright", v3(0.4, long, 0.4), spot * CFrame.new(0, -long / 2, 0), C.forest)
		Kit.part(vine, "Blossom", "Egg", v3(1.7, 1.4, 1.7), spot * CFrame.new(0, -long, 0), if index % 2 == 0 then C.pink else C.white)
		Kit.setPivot(vine, stem, spot)
		U.motion(vine, { Sway = 7 })
	end
	-- Boulders at the feet
	for index, x in { -23, -19.5, 22.5, 19 } do
		local wide = rng:NextNumber(6, 9)
		Kit.part(model, "Boulder", "Egg", v3(wide, wide * 0.8, wide), at * CFrame.new(x, 0.4, if index % 2 == 0 then -6 else 5), Kit.mix(C.stone, C.pearl, 0.3 + index * 0.1), SOLID)
	end
	U.point(model, "ArchTop", at * CFrame.new(0, 33.4, 0))
	U.point(model, "ArchPass", at * CFrame.new(0, 1, 0))
	for _, side in { -1, 1 } do
		U.foamWreath(model, "Foam", at * CFrame.new(side * 15.8, 0, 0), 8.6, 7, rng)
	end
	return U.finish(model, first :: BasePart, at)
end

SeaStacks.build = SeaStacks.stack

return SeaStacks
