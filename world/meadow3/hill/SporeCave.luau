--!strict
-- Mushroom Hill, set piece "Spore Crystal Cave": everything that stands and hangs in the cave. The cave itself is terrain.
--
--   piece          size (w x h x d)      parts
--   cluster 1..5   scale 1 = 8 high      8 to 11      Spire, Fan, Crown, Twins, Geode
--   sporeLamp      3 x 7                 6
--   arch           22 x 20 x 9           38           opening 13 wide, 13.5 high
--   stalagmites    r 5, up to 9 high     2 per tooth + glow
--   poolRim        any ellipse           22
--   spotDisc       14 (rim 16.4)         10
--   throneNook     15 x 14 x 11          31
--   dressing       r 26                  152          all of it, composed
-- Crystals are six-sided, blunt and stand in families with one clear leader: lengths 1, 0.7, 0.5, 0.35, never equal.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Shapes = require(script.Parent.Shapes)
local ShelfStair = require(script.Parent.ShelfStair)

local v3 = Vector3.new
local mix = Kit.mix
local P = Shapes.PALETTE

local SporeCave = {}

local COLORS = { Shapes.CRYSTAL, P.lilac, P.pink, P.water }
SporeCave.CLUSTERS = { "Spire", "Fan", "Crown", "Twins", "Geode" }

-- yaw = where it leans to, lean = degrees, off = distance of the foot from the middle, t = thickness, l = length.
type Shard = { yaw: number, lean: number, off: number, t: number, l: number, glow: boolean?, second: boolean? }
local FORMS: { { Shard } } = {
	{ -- Spire: one tower, three children on one side, one stub on the other
		{ yaw = 0, lean = 3, off = 0, t = 2.6, l = 8.4, glow = true },
		{ yaw = 40, lean = 20, off = 1.5, t = 1.7, l = 5.6 },
		{ yaw = -35, lean = 26, off = 1.6, t = 1.4, l = 3.8, second = true },
		{ yaw = 185, lean = 30, off = 1.3, t = 1.3, l = 2.6 },
	},
	{ -- Fan: an open hand
		{ yaw = 90, lean = 58, off = 1.7, t = 1.3, l = 4.2 },
		{ yaw = 90, lean = 30, off = 1.0, t = 1.7, l = 6 },
		{ yaw = 0, lean = 2, off = 0, t = 2, l = 7.2, glow = true },
		{ yaw = -90, lean = 28, off = 1.0, t = 1.6, l = 5.2, second = true },
		{ yaw = -90, lean = 56, off = 1.7, t = 1.2, l = 3.4 },
	},
	{ -- Crown: a ring that opens like a flower, glowing middle
		{ yaw = 0, lean = 34, off = 1.4, t = 1.6, l = 4.4 },
		{ yaw = 62, lean = 38, off = 1.5, t = 1.4, l = 3.4, second = true },
		{ yaw = 121, lean = 34, off = 1.4, t = 1.6, l = 4.2 },
		{ yaw = 183, lean = 38, off = 1.5, t = 1.4, l = 3.2, second = true },
		{ yaw = 240, lean = 34, off = 1.4, t = 1.6, l = 4.6 },
		{ yaw = 302, lean = 38, off = 1.5, t = 1.4, l = 3, second = true },
		{ yaw = 0, lean = 0, off = 0, t = 1.5, l = 3.6, glow = true },
	},
	{ -- Twins: two giants that cross
		{ yaw = 90, lean = 24, off = -1.5, t = 2.4, l = 8.8, glow = true },
		{ yaw = -90, lean = 28, off = -1.3, t = 2, l = 7.2, glow = true },
		{ yaw = 10, lean = 42, off = 1.2, t = 1.2, l = 3, second = true },
	},
	{ -- Geode: see below, shards sit in a bowl of rock
		{ yaw = 0, lean = 6, off = 0, t = 1.5, l = 4.2, glow = true },
		{ yaw = 70, lean = 30, off = 1.2, t = 1.2, l = 3.4 },
		{ yaw = 150, lean = 26, off = 1.1, t = 1.3, l = 3.8, second = true },
		{ yaw = 230, lean = 32, off = 1.3, t = 1.1, l = 2.8 },
		{ yaw = 310, lean = 28, off = 1.2, t = 1.2, l = 3.2, second = true },
	},
}

export type ClusterOptions = { shape: number?, scale: number?, color: Color3?, seed: (number | Random)?, solid: boolean?, light: boolean? }

-- Example shape 1, scale 1, identity: the leader stands on (0, -0.4, 0), 8.4 long and 2.6 thick; the tip is near y 8.
function SporeCave.cluster(parent: Instance, at: CFrame, options: ClusterOptions?): Model
	local chosen: ClusterOptions = options or {}
	local rng = Shapes.rng(chosen.seed)
	local shape = ((chosen.shape or rng:NextInteger(1, #FORMS)) - 1) % #FORMS + 1
	local s = chosen.scale or 1
	local color = chosen.color or COLORS[rng:NextInteger(1, #COLORS)]
	local other = mix(color, P.pink, 0.5)
	local model = Kit.model(parent, "Crystals_" .. SporeCave.CLUSTERS[shape])
	local foot: BasePart
	local base = at
	if shape == 5 then
		-- A bowl of rock, open to the front and the top.
		foot = Kit.part(model, "Bowl", "Egg", v3(6.6, 4.4, 6) * s, at * CFrame.new(0, 0.5 * s, 0), Shapes.ROCK)
		Kit.part(model, "BowlBack", "Egg", v3(6, 6.4, 3) * s, at * CFrame.new(0, 1.6 * s, 1.9 * s), Shapes.ROCK_LIGHT)
		Kit.part(model, "BowlSide", "Egg", v3(2.6, 4.4, 4.6) * s, at * CFrame.new(-2.5 * s, 1.2 * s, 0.4 * s), Shapes.ROCK_DARK)
		Kit.part(model, "Bed", "Egg", v3(5, 1.4, 4.6) * s, at * CFrame.new(0.2 * s, 2.4 * s, -0.5 * s), mix(color, P.white, 0.6))
		base = at * CFrame.new(0.2 * s, 2.5 * s, -0.4 * s) * CFrame.Angles(math.rad(-10), 0, 0)
	else
		foot = Kit.part(model, "Rock", "Egg", v3(5.6, 1.9, 4.8) * s, at * CFrame.new(0, 0.1 * s, 0), Shapes.ROCK)
		Kit.part(model, "RockSmall", "Egg", v3(2.8, 1.8, 2.6) * s, at * CFrame.new(2.4 * s, 0.1 * s, -1.2 * s), Shapes.ROCK_DARK)
	end
	for index, shard in FORMS[shape] do
		local stretch = rng:NextNumber(0.92, 1.1)
		-- A negative turn about X tips the top towards -Z, the front of the frame.
		local frame = base * CFrame.Angles(0, math.rad(shard.yaw + rng:NextNumber(-6, 6)), 0) * CFrame.new(0, -0.4 * s, -shard.off * s) * CFrame.Angles(math.rad(-shard.lean), 0, 0)
		local tone = if shard.second then other else color
		local name = string.format("Shard_%02d", index)
		if shard.glow then
			Shapes.glowCrystal(model, name, frame, shard.t * s, shard.l * s * stretch, tone)
		else
			Shapes.crystal(model, name, frame, shard.t * s, shard.l * s * stretch, tone, Shapes.GLASS)
		end
	end
	if chosen.solid ~= false and s >= 0.7 then
		Shapes.wall(model, "Bump", "Upright", v3(3.6, 5, 3.6) * s, at * CFrame.new(0, 2.5 * s, 0))
	end
	if chosen.light then
		Kit.light(foot, "Light", 16 * s, 0.8, mix(color, P.white, 0.4))
	end
	return Shapes.finish(model, foot, at)
end

-- Two shoots from one root, each with a glowing drop. The cave's own street lamp.
function SporeCave.sporeLamp(parent: Instance, at: CFrame, options: { height: number?, light: boolean?, seed: (number | Random)? }?): Model
	local chosen: { height: number?, light: boolean?, seed: (number | Random)? } = options or {}
	local h = chosen.height or 7
	local model = Kit.model(parent, "SporeLamp")
	local root = Kit.part(model, "Root", "Egg", v3(0.34, 0.22, 0.34) * h, at, Shapes.ROCK_DARK)
	for index, item in { { x = 0.1, y = 0.86, d = 0.27 }, { x = -0.2, y = 0.5, d = 0.19 } } do
		local tip = v3(item.x, item.y, 0) * h
		Shapes.tube(model, `Shoot_0{index}`, { at * (v3(item.x * 0.2, 0, 0) * h), at * tip }, 0.05 * h, P.forest)
		local drop = Kit.part(model, `Glow_0{index}`, "Ball", Vector3.one * item.d * h, at * CFrame.new(tip), Shapes.GLOW, Shapes.NEON)
		if chosen.light and index == 1 then
			Kit.light(drop, "Light", 18, 0.9, Shapes.GLOW)
		end
	end
	Shapes.dome(model, "Hat", v3(0.17, 0.12, 0.17) * h, at * CFrame.new(0.1 * h, 0.9 * h, 0), P.violet)
	Shapes.moves(model, "Sway", 2, 4)
	return Shapes.finish(model, root, at)
end

-- Rounded teeth: a wide foot and a slim finger with a soft end. hanging = from the ceiling, then `at` is on the ceiling.
export type ToothOptions = { count: number?, radius: number?, height: number?, hanging: boolean?, seed: (number | Random)? }
function SporeCave.stalagmites(parent: Instance, at: CFrame, options: ToothOptions?): Model
	local chosen: ToothOptions = options or {}
	local rng = Shapes.rng(chosen.seed)
	local count, radius, height = chosen.count or 5, chosen.radius or 5, chosen.height or 9
	local hanging = chosen.hanging == true
	local model = Kit.model(parent, if hanging then "Stalactites" else "Stalagmites")
	local base = if hanging then at * CFrame.Angles(math.pi, 0, 0) else at
	local first: BasePart? = nil
	for index = 1, count do
		-- The tallest in the middle, the others get lower towards the edge of the group.
		local reach = if index == 1 then 0 else radius * (0.45 + 0.5 * rng:NextNumber())
		local h = height * (if index == 1 then 1 else 0.75 - 0.45 * reach / radius + rng:NextNumber(-0.08, 0.08))
		local spot = Shapes.around(base, index * 137.5, reach)
		local wide = h * (if hanging then 0.2 else 0.27) + 0.6
		local tone = if index % 3 == 0 then Shapes.ROCK_DARK elseif index % 3 == 1 then Shapes.ROCK else Shapes.ROCK_LIGHT
		local body = Kit.part(model, `Tooth_0{index}`, "Egg", v3(wide, h * 1.3, wide), spot * CFrame.new(0, h * 0.35, 0), tone)
		Kit.part(model, `ToothFoot_0{index}`, "Egg", v3(wide * 1.7, h * 0.5, wide * 1.7), spot * CFrame.new(0, h * 0.05, 0), tone)
		if index % 2 == 1 then
			Kit.part(model, `Drop_0{index}`, "Ball", Vector3.one * wide * 0.42, spot * CFrame.new(0, h, 0), Shapes.GLOW, Shapes.NEON)
		end
		if not hanging and h > 4 then
			Shapes.wall(model, `ToothPost_0{index}`, "Upright", v3(wide, h * 0.9, wide), spot * CFrame.new(0, h * 0.45, 0))
		end
		first = first or body
	end
	return Shapes.finish(model, first :: BasePart, at)
end

-- Gate of the cave: a horseshoe of boulders, crystals break out of its back like a mane. Front = outside (-Z).
function SporeCave.arch(parent: Instance, at: CFrame, options: { scale: number?, light: boolean?, seed: (number | Random)? }?): Model
	local chosen: { scale: number?, light: boolean?, seed: (number | Random)? } = options or {}
	local s = chosen.scale or 1
	local rng = Shapes.rng(chosen.seed)
	local model = Kit.model(parent, "CrystalArch")
	-- Nine boulders on a horseshoe: legs at x -8.6 / 8.6, top at y 15.6. Opening 13 wide, 13 high.
	local first: BasePart? = nil
	for index = 0, 8 do
		local degrees = -18 + index * 27 -- 0 = right side, 90 = top
		local angle = math.rad(degrees)
		local position = v3(math.cos(angle) * 8.8, 6.6 + math.sin(angle) * 9.4, 0) * s
		local big = if index == 0 or index == 8 then 1.45 else 1.12 - 0.12 * (index % 2)
		local tone = if index % 3 == 0 then Shapes.ROCK_LIGHT elseif index % 3 == 1 then Shapes.ROCK else Shapes.ROCK_DARK
		local frame = at * CFrame.new(position) * CFrame.Angles(0, 0, angle)
		local stone = Kit.part(model, `Boulder_0{index + 1}`, "Egg", v3(4.4, 6.2, 6.6 + index % 2) * big * s, frame, tone)
		first = first or stone
	end
	-- Mane: long in the middle, short at the sides, tilted to the front.
	for index = 1, 9 do
		local angle = math.rad(18 + (index - 1) * 18)
		local length = (3.4 + 3.6 * math.sin(angle) ^ 3 + (index % 2) * 1.2) * s
		local foot = at * CFrame.new(v3(math.cos(angle) * 9.6, 6.6 + math.sin(angle) * 10.2, 0.6) * s)
		local frame = foot * CFrame.Angles(0, 0, angle - math.pi / 2) * CFrame.Angles(math.rad(-14), 0, 0)
		local color = COLORS[index % 3 + 1]
		if index % 4 == 1 then
			Shapes.glowCrystal(model, `Mane_0{index}`, frame, 1.9 * s, length, color)
		else
			Shapes.crystal(model, `Mane_0{index}`, frame, 1.7 * s, length, color, Shapes.GLASS)
		end
	end
	for _, side in { -1, 1 } do
		local leg = at * CFrame.new(side * 9.4 * s, 0, 0)
		Shapes.wall(model, if side < 0 then "LegPostA" else "LegPostB", "Upright", v3(6, 13, 6) * s, leg * CFrame.new(0, 6.5 * s, 0))
		Kit.part(model, if side < 0 then "MossA" else "MossB", "Egg", v3(8, 2, 8) * s, leg * CFrame.new(side * 0.6 * s, 0.2, -0.6 * s), Shapes.MOSS)
	end
	SporeCave.sporeLamp(model, at * CFrame.new(-7.6 * s, 0, -5.4 * s), { height = 7 * s, light = chosen.light ~= false, seed = rng })
	ShelfStair.shelf(model, at * CFrame.new(9.6 * s, 8.6 * s, -2.4 * s), { size = "S", tone = "pink", seed = rng })
	Shapes.marker(model, "CaveDoor", at * CFrame.new(0, 0.2, 0), v3(12 * s, 0.4, 1))
	return Shapes.finish(model, first :: BasePart, at)
end

-- Rim of soft stones around a glowing pool. Lies on a flat floor: the water stands 0.5 above `at`,
-- lower than the stones, and dives under them at the edge.
function SporeCave.poolRim(parent: Instance, at: CFrame, options: { rx: number?, rz: number?, seed: (number | Random)? }?): Model
	local chosen: { rx: number?, rz: number?, seed: (number | Random)? } = options or {}
	local rx, rz = chosen.rx or 11, chosen.rz or 8
	local rng = Shapes.rng(chosen.seed)
	local model = Kit.model(parent, "SporePool")
	local water = Kit.part(model, "Water", "Egg", v3(rx * 2, 0.8, rz * 2), at * CFrame.new(0, 0.1, 0), P.water, { transparency = 0.3, reflectance = 0.08 })
	Kit.part(model, "Glow", "Egg", v3(rx * 1.3, 0.5, rz * 1.2), at * CFrame.new(rx * 0.12, 0.33, 0), Shapes.GLOW, { material = Enum.Material.Neon, transparency = 0.55 })
	local round = math.pi * (3 * (rx + rz) - math.sqrt((3 * rx + rz) * (rx + 3 * rz)))
	local count = math.clamp(math.round(round / 3.6), 10, 18)
	for index = 1, count do
		local angle = index / count * 2 * math.pi
		local wide = round / count * (if index % 3 == 0 then 1.45 else 1.2)
		local place = at * CFrame.new(math.cos(angle) * (rx + 0.6), 0, math.sin(angle) * (rz + 0.6)) * CFrame.Angles(0, -angle + rng:NextNumber(-0.2, 0.2), 0)
		local tone = if index % 4 == 0 then Shapes.ROCK_DARK elseif index % 2 == 0 then Shapes.ROCK else Shapes.ROCK_LIGHT
		Kit.part(model, string.format("Stone_%02d", index), "Egg", v3(2.4 + index % 3 * 0.5, 1.7 + index % 3 * 0.5, wide), place, tone)
	end
	for index = 1, 3 do
		local pad = Shapes.around(at, index * 110, math.min(rx, rz) * 0.55, 0.6)
		local leaf = Kit.part(model, `Lily_0{index}`, "Upright", v3(2.6 + index * 0.5, 0.25, 2.6 + index * 0.5), pad, Shapes.MOSS)
		Shapes.moves(leaf, "Bob", 0.15, 3 + index * 0.4)
	end
	return Shapes.finish(model, water, at)
end

-- Flat, even place for a catch spot. Kit.spot puts its own ring, sign and beacon on it. Surface 0.4 above the ground.
function SporeCave.spotDisc(parent: Instance, at: CFrame): Model
	local model = Kit.model(parent, "SporeSpot")
	local disc = Kit.part(model, "SpotDisc", "Upright", v3(14, 0.8, 14), at, mix(P.pearl, P.lilac, 0.25), Shapes.SOLID)
	Shapes.ground(disc)
	Kit.part(model, "SpotEdge", "Egg", v3(17, 1.3, 17), at * CFrame.new(0, -0.3, 0), Shapes.ROCK_DARK)
	for index = 1, 8 do
		-- Two gaps of 90 degrees in front and behind stay open to walk in.
		local degrees = (if index <= 4 then 90 else 270) + ((index - 1) % 4 - 1.5) * 26
		local size = if index % 2 == 0 then 1.5 else 1.1
		Kit.part(model, `SpotGlow_0{index}`, "Egg", v3(size, size * 0.8, size), Shapes.around(at, degrees, 8, 0.35), Shapes.GLOW, Shapes.NEON)
	end
	return Shapes.finish(model, disc, at)
end

-- A small throne in a rock shell. The hidden capsule stands on `CapsuleSpot`. Front = open side.
function SporeCave.throneNook(parent: Instance, at: CFrame, options: { seed: (number | Random)?, light: boolean? }?): Model
	local chosen: { seed: (number | Random)?, light: boolean? } = options or {}
	local model = Kit.model(parent, "CrystalThrone")
	-- Shell: five boulders in a half circle behind the seat, tallest in the middle.
	for index = 1, 5 do
		local degrees = 180 + (index - 3) * 40
		local high = 13 - math.abs(index - 3) * 3.6
		Kit.part(model, `Shell_0{index}`, "Egg", v3(6.4, high * 1.25, 4.6), Shapes.around(at, degrees, 5.6, high * 0.36), if index % 2 == 0 then Shapes.ROCK_DARK else Shapes.ROCK)
	end
	local step = Kit.part(model, "Step", "Upright", v3(8.6, 0.9, 8.6), at * CFrame.new(0, 0.2, -0.6), Shapes.ROCK_LIGHT, Shapes.SOLID)
	Kit.part(model, "Seat", "Upright", v3(4.6, 2.4, 4.6), at * CFrame.new(0, 1.7, 0.6), P.violet, Shapes.SOLID)
	Kit.part(model, "Cushion", "Egg", v3(5, 1.3, 5), at * CFrame.new(0, 2.95, 0.6), P.berry)
	for _, side in { -1, 1 } do
		Kit.part(model, if side < 0 then "ArmA" else "ArmB", "Egg", v3(1.6, 2.6, 4), at * CFrame.new(side * 2.5, 3, 0.5), P.lilac)
	end
	-- The back: a fan of seven, the longest in the middle, like a peacock.
	for index = 1, 7 do
		local turn = (index - 4) * 19
		local length = 8.6 - math.abs(index - 4) * 1.35
		local frame = at * CFrame.new(0, 2.2, 2.2) * CFrame.Angles(math.rad(8), 0, 0) * CFrame.Angles(0, 0, math.rad(turn)) * CFrame.new(0, 0.8, 0)
		if index == 4 then
			Shapes.glowCrystal(model, "Back_04", frame, 2, length, Shapes.CRYSTAL)
		else
			Shapes.crystal(model, `Back_0{index}`, frame, 1.6, length, if index % 2 == 0 then P.lilac else P.berry, Shapes.GLASS)
		end
	end
	for _, side in { -1, 1 } do
		SporeCave.sporeLamp(model, at * CFrame.new(side * 4.9, 0, -3.2), { height = 4.4, light = side == 1 and chosen.light ~= false })
	end
	Shapes.marker(model, "CapsuleSpot", at * CFrame.new(0, 4.6, 0.4))
	return Shapes.finish(model, step, at)
end

-- The whole cave floor, composed for a round hall of `radius` 26. Entrance at the front (-Z).
-- Way in the middle stays 10 wide. Left the pool, in the middle the catch disc, right at the back the throne, half hidden.
export type DressingOptions = { radius: number?, ceiling: number?, seed: (number | Random)?, lights: boolean?, arch: boolean? }
function SporeCave.build(parent: Instance, at: CFrame, options: DressingOptions?): Model
	local chosen: DressingOptions = options or {}
	local rng = Shapes.rng(chosen.seed)
	local radius, ceiling = chosen.radius or 26, chosen.ceiling or 24
	local lights = chosen.lights ~= false
	local model = Kit.model(parent, "SporeCrystalCave")
	local k = radius / 26
	if chosen.arch ~= false then
		SporeCave.arch(model, at * CFrame.new(0, 0, -radius - 3), { seed = rng, light = lights })
	end
	local spot = SporeCave.spotDisc(model, at * CFrame.new(2 * k, 0, 2 * k))
	SporeCave.poolRim(model, at * CFrame.new(-14 * k, 0, 6 * k) * CFrame.Angles(0, math.rad(70), 0), { rx = 8 * k, rz = 5.5 * k, seed = rng })
	SporeCave.throneNook(model, Shapes.around(at, 218, 20 * k) * CFrame.Angles(0, math.pi, 0), { light = false })
	-- One giant at the back is the first thing you see from the gate; the others step down from it.
	SporeCave.cluster(model, Shapes.around(at, 176, 22 * k) * CFrame.Angles(0, math.pi, 0), { shape = 1, scale = 1.9, color = Shapes.CRYSTAL, seed = rng, light = lights })
	SporeCave.cluster(model, Shapes.around(at, 52, 21 * k) * CFrame.Angles(0, math.pi, 0), { shape = 5, scale = 1.1, color = P.berry, seed = rng })
	SporeCave.cluster(model, Shapes.around(at, 283, 20 * k) * CFrame.Angles(0, math.pi, 0), { shape = 2, scale = 1, color = P.lilac, seed = rng })
	SporeCave.stalagmites(model, Shapes.around(at, 318, 20 * k), { count = 3, radius = 4, height = 7, seed = rng })
	SporeCave.stalagmites(model, at * CFrame.new(-8 * k, ceiling, 10 * k), { count = 4, radius = 6, height = 9, hanging = true, seed = rng })
	SporeCave.stalagmites(model, at * CFrame.new(9 * k, ceiling, -6 * k), { count = 3, radius = 5, height = 7, hanging = true, seed = rng })
	return Shapes.finish(model, spot:FindFirstChild("SpotDisc") :: BasePart, at)
end

return table.freeze(SporeCave)
