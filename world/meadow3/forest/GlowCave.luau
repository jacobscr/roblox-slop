--!strict
-- Dressing for the Glow Mushroom Cave under the forest. The cave itself is terrain; these builders fill it.
--
--   piece          size                                  parts
--   glowCluster    11 wide, up to 9 high                 24 (5 mushrooms)
--   sapCrystals    7 wide, 7 high                        8
--   hangingVines   8 wide, hangs down by `length`        16
--   poolRim        ring of stones around a pool          count + 1
--   spotDisc       14 wide, 0.4 high                     3
--   entranceArch   26 wide, 20 high                      50
--   glowCave       all of it in a cave of radius 26      at most 160
--
-- Example, glowCluster: mushroom 1 stands in the middle and is 8.5 high, cap 7 wide. Mushroom 4 (yaw 200, 3.4 out)
-- is 3.6 high; its cap of 3.4 ends 1.1 studs from the middle stem (3.4 - 1.7 - 0.6), so caps never cut stems.

local Shape = require(script.Parent.Shape)
local RootTunnel = require(script.Parent.RootTunnel)
local Kit = Shape.Kit
local C = Shape.C
local SOLID = Shape.SOLID
local v3 = Vector3.new

local GlowCave = {}

export type ClusterOpts = { name: string?, scale: number?, cool: boolean?, count: number?, seed: number?, rng: Random? }

-- One mushroom: soft stem, dome cap, glowing gills below, dots. 4 or 5 parts.
local function mushroom(model: Model, label: string, at: CFrame, height: number, cap: number, color: Color3, glow: Color3, lean: number)
	local stem = cap * 0.17 + 0.25
	local neck = v3(0, height - cap * 0.22, lean)
	Shape.tube(model, `{label}_Stem`, at * v3(0, -0.6, 0), at * neck, stem * 2, C.pearl, SOLID)
	local head = at * CFrame.new(neck) * CFrame.Angles(math.rad(lean * 7), 0, 0)
	Shape.carved(model, `{label}_Cap`, "HalfBall", v3(cap / 2, cap * 0.42, cap / 2), head, color)
	Kit.part(model, `{label}_Gills`, "Upright", v3(cap * 0.86, 0.4, cap * 0.86), head * CFrame.new(0, -0.12, 0), glow, Shape.NEON)
	for index = 1, if cap > 4.5 then 2 else 1 do
		local tilt = CFrame.Angles(0, math.rad(index * 150 - 105), 0) * CFrame.Angles(math.rad(-42), 0, 0)
		local place = Kit.onEgg(head.Position, v3(cap / 2, cap * 0.42, cap / 2), head.Rotation * tilt.UpVector)
		Kit.part(model, `{label}_Dot_{index}`, "Upright", v3(cap * 0.2, 0.4, cap * 0.2), place, Kit.mix(glow, C.white, 0.4), Shape.NEON)
	end
end

function GlowCave.glowCluster(parent: Instance, at: CFrame, options: ClusterOpts?): Model
	local opts: ClusterOpts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local s = opts.scale or 1
	local model = Kit.model(parent, opts.name or "GlowCluster")
	local glow = if opts.cool then Shape.GLOW_MINT else Shape.GLOW_ROSE
	local caps = if opts.cool then { C.violet, C.lilac } else { C.raspberry, C.berry }
	local set = {
		{ yaw = 0, out = 0, height = 8.5, cap = 7 },
		{ yaw = 60, out = 4.4, height = 5.6, cap = 5 },
		{ yaw = 310, out = 4.2, height = 4.2, cap = 4.2 },
		{ yaw = 200, out = 3.4, height = 3.6, cap = 3.4 },
		{ yaw = 130, out = 4.6, height = 2.4, cap = 2.6 },
	}
	for index, item in set do
		if index > (opts.count or #set) then
			break
		end
		local out = Shape.direction(item.yaw + rng:NextNumber(-14, 14)) * (item.out * s)
		local frame = at * CFrame.new(out) * CFrame.Angles(0, math.rad(item.yaw), 0) -- leans away from the middle
		mushroom(model, `Shroom{index}`, frame, item.height * s * rng:NextNumber(0.94, 1.08), item.cap * s, caps[index % 2 + 1], glow, if index == 1 then 0.4 * s else -0.7 * s)
	end
	Kit.part(model, "Mound", "Egg", v3(11, 2.2, 10) * s, at, Shape.LEAF_DARK)
	return Shape.finish(model, at)
end

-- Drops of hardened sap: long rounded crystals in a fan, translucent, with a glowing heart.
function GlowCave.sapCrystals(parent: Instance, at: CFrame, options: ClusterOpts?): Model
	local opts: ClusterOpts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local s = opts.scale or 1
	local model = Kit.model(parent, opts.name or "SapCrystals")
	local tint = if opts.cool then C.water else C.coral
	Kit.part(model, "Base", "Egg", v3(7, 2.4, 6) * s, at * CFrame.new(0, 0.1, 0), Shape.DEEP_BARK)
	for index = 1, 5 do
		local long = ({ 7.6, 5.6, 4.8, 4, 3.2 })[index] * s * rng:NextNumber(0.92, 1.08)
		local lean = ({ 4, 24, 28, 34, 42 })[index]
		local frame = at * CFrame.Angles(0, math.rad(index * 137 + rng:NextNumber(-12, 12)), 0) * CFrame.Angles(math.rad(-lean), 0, 0)
		local thick = long * 0.27 + 0.4
		Kit.part(model, `Crystal_{index}`, "Egg", v3(thick, long, thick), frame * CFrame.new(0, long * 0.44, 0), Kit.mix(tint, C.white, index % 2 * 0.25), { material = Enum.Material.Glass, transparency = 0.25 })
		if index <= 2 then
			Kit.part(model, `Heart_{index}`, "Egg", v3(thick * 0.45, long * 0.6, thick * 0.45), frame * CFrame.new(0, long * 0.4, 0), if opts.cool then Shape.GLOW_MINT else Shape.GLOW_ROSE, Shape.NEON)
		end
	end
	return Shape.finish(model, at)
end

-- Curtain of vines. `at` = point on the ceiling, the pivot stays there. Three strands with leaves and glowing tips.
function GlowCave.hangingVines(parent: Instance, at: CFrame, length: number, options: ClusterOpts?): Model
	local opts: ClusterOpts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local model = Kit.model(parent, opts.name or "HangingVines")
	local glow = if opts.cool then Shape.GLOW_MINT else Shape.GLOW_ROSE
	Kit.part(model, "Holder", "Egg", v3(8, 2, 4), at, Shape.LEAF_DARK)
	for strand = 1, 3 do
		local long = length * ({ 0.75, 1, 0.55 })[strand]
		local top = v3((strand - 2) * 2.7, 0, rng:NextNumber(-0.8, 0.8))
		local bend = top + v3(rng:NextNumber(-0.7, 0.7), -long * 0.5, 0)
		local tip = top - v3(0, long, 0)
		Shape.tube(model, `Vine{strand}_1`, at * top, at * bend, 0.55, Shape.LEAF_DARK)
		Shape.tube(model, `Vine{strand}_2`, at * bend, at * tip, 0.45, Shape.LEAF)
		for leaf = 1, 2 do
			local side = if leaf == 1 then -1 else 1
			local place = top:Lerp(tip, leaf * 0.33) + v3(side * 0.8, 0, 0)
			Kit.part(model, `Leaf{strand}_{leaf}`, "Egg", v3(2, 0.5, 1.2), at * CFrame.new(place) * CFrame.Angles(0, 0, math.rad(side * -32)), Shape.LEAF)
		end
		Shape.bud(model, `Tip{strand}`, v3(1.1, 1.5, 1.1), at * CFrame.new(tip - v3(0, 0.5, 0)), glow)
	end
	Shape.finish(model, at)
	Shape.sway(model, "hang", 5, 3.4)
	return model
end

-- Round stones around a pool, water inside. `gap` = yaw where the shore stays open for a player.
function GlowCave.poolRim(parent: Instance, at: CFrame, radius: number, gap: number?, seed: number?): Model
	local rng = Random.new(seed or 1)
	local model = Kit.model(parent, "PoolRim")
	Kit.part(model, "Water", "Upright", v3(radius * 2, 0.5, radius * 2), at * CFrame.new(0, 0.05, 0), Shape.GLOW_MINT, { material = Enum.Material.Glass, transparency = 0.35 })
	local count = math.max(math.round(2 * math.pi * radius / 4.6), 6)
	for index = 1, count do
		local yaw = index / count * 360
		if gap and math.abs((yaw - gap + 180) % 360 - 180) < math.deg(4.5 / radius) then
			continue
		end
		local size = rng:NextNumber(4, 6)
		local frame = at * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.new(0, 0.2, -radius - 0.4) * CFrame.Angles(0, rng:NextNumber(-0.4, 0.4), 0)
		local color = if index % 3 == 0 then Shape.MOSS elseif index % 3 == 1 then C.stone else Kit.mix(C.stone, C.grotto, 0.5)
		Kit.part(model, string.format("Stone_%02d", index), "Egg", v3(size, size * rng:NextNumber(0.45, 0.65), 3.4), frame, color, SOLID)
	end
	return Shape.finish(model, at)
end

-- Flat floor for a catch spot: disc of 14 studs, named SpotDisc. The catch spot itself is placed by the site.
function GlowCave.spotDisc(parent: Instance, at: CFrame): Model
	local model = Kit.model(parent, "SpotDiscSet")
	Kit.part(model, "SpotRim", "Upright", v3(16, 0.5, 16), at * CFrame.new(0, -0.05, 0), C.violet, SOLID)
	Kit.part(model, "SpotDisc", "Upright", v3(14, 0.6, 14), at * CFrame.new(0, 0, 0), C.pearl, SOLID)
	Kit.part(model, "SpotHeart", "Upright", v3(5, 0.7, 5), at * CFrame.new(0, 0.02, 0), Kit.mix(C.pearl, C.lilac, 0.45), SOLID)
	return Shape.finish(model, at)
end

-- Mouth of the cave: a root gateway with mushrooms on both sides.
function GlowCave.entranceArch(parent: Instance, at: CFrame, seed: number?): Model
	local model = Kit.model(parent, "CaveEntrance")
	RootTunnel.rootGateway(model, at, { span = 19, height = 16, seed = seed })
	for _, side in { -1, 1 } do
		local label = if side < 0 then "Right" else "Left"
		mushroom(model, `Guard{label}`, at * CFrame.new(side * 13.6, 0, -3), 6 + side, 5.4, if side < 0 then C.raspberry else C.violet, if side < 0 then Shape.GLOW_ROSE else Shape.GLOW_MINT, -0.4)
	end
	return Shape.finish(model, at)
end

export type CaveOpts = { radius: number?, ceiling: number?, seed: number?, entrance: boolean? }

-- A good default filling. `at` = middle of the cave floor, the entrance lies at -Z.
-- Radius 26: pool behind the middle, the spot in front of it, clusters along the wall, a free way of 14 in from -Z.
function GlowCave.glowCave(parent: Instance, at: CFrame, options: CaveOpts?): Model
	local opts: CaveOpts = options or {}
	local radius, ceiling, seed = opts.radius or 26, opts.ceiling or 22, opts.seed or 3
	local model = Kit.model(parent, "GlowMushroomCave")
	GlowCave.spotDisc(model, at * CFrame.new(0, 0.25, -2))
	GlowCave.poolRim(model, at * CFrame.new(3, 0, radius * 0.52), 7, 20, seed)
	for index, item in { { yaw = 62, cool = true, s = 1.15, count = 5 }, { yaw = 292, cool = false, s = 1.3, count = 5 }, { yaw = 140, cool = false, s = 0.9, count = 3 } } do
		local frame = at * CFrame.new(Shape.direction(item.yaw) * (radius * 0.76)) * CFrame.Angles(0, math.rad(item.yaw + 180), 0)
		GlowCave.glowCluster(model, frame, { name = `GlowCluster_{index}`, cool = item.cool, scale = item.s, count = item.count, seed = seed + index })
	end
	for index, yaw in { 92, 250 } do
		local frame = at * CFrame.new(Shape.direction(yaw) * (radius * 0.82)) * CFrame.Angles(0, math.rad(yaw + 180), 0)
		GlowCave.sapCrystals(model, frame, { name = `SapCrystals_{index}`, cool = index == 2, seed = seed + 10 + index })
	end
	GlowCave.hangingVines(model, at * CFrame.new(-9, ceiling - 1, 9), ceiling * 0.42, { cool = true, seed = seed + 20 })
	if opts.entrance ~= false then
		GlowCave.entranceArch(model, at * CFrame.new(0, 0, -radius), seed + 30)
	end
	return Shape.finish(model, at)
end

return table.freeze(GlowCave)
