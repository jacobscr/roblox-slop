--!strict
-- Ten rock families of the canyon, three variants each, at most 8 parts per piece.
-- Call: Rocks.boulder(parent, at, { variant = 1..3, scale = 1, seed = 1 }). Variant and seed default to 1.
--
-- DIMENSIONS at scale 1 (width x height x depth, parts)
--   boulder         9 x 7 x 8 | 14 x 8 x 9 | 15 x 11 x 12     2 to 5
--   pancakes        8 x 10 | 9 x 16 | leaning 10 x 13          4 to 8
--   spire           9 x 24 | twin 14 x 30 | 11 x 22 with a ball on the tip   5 to 8
--   ledgeSlab       14 | 20 | 26 wide, 9 deep, top level at y 0; the back (+Z) goes into the wall   4 to 6
--   steppingStones  1 | 3 | 5 stones, 5 to 7 wide, gaps under 3.5, tops level at y 0.6     1 to 5
--   pebbleBed       8 | 11 | 14 wide, 1.4 high                 5 to 8
--   rockStairs      6 steps, 1.7 up and 3.2 on (28 degrees), 9 wide: straight | bent | wide with cheeks   6 to 8
--   crystalVein     9 x 8 | 12 x 11 | 14 x 15, soft crystals with one Neon heart    5 to 8
--   mossyCap        8 x 6 | 12 x 7 | 13 x 9                    3 to 6
--   overhang        15 | 20 | 26 wide, sticks out 9 | 11 | 12; `at` lies on the wall, top level at y 0   6 to 8
--
-- WORKED EXAMPLE rockStairs, variant 1, at the origin: step 3 has its top at y = 3 * 1.7 = 5.1 and its middle at
-- z = -2.5 * 3.2 = -8: the stairs climb towards -Z. The step is 4.7 high, so its middle lies at y = 2.75.

local Forms = require(script.Parent.Forms)

local C, ROCK, SOLID = Forms.C, Forms.ROCK, Forms.SOLID
local v3 = Vector3.new

export type RockOptions = { variant: number?, scale: number?, seed: number? }

local Rocks = {}

type Job = { model: Model, at: CFrame, scale: number, variant: number, rng: Random, first: BasePart? }

local function begin(parent: Instance, name: string, at: CFrame, opts: RockOptions?): Job
	local options: RockOptions = opts or {}
	local variant = ((options.variant or 1) - 1) % 3 + 1
	return {
		model = Forms.model(parent, name),
		at = at,
		scale = options.scale or 1,
		variant = variant,
		rng = Forms.rng((options.seed or 1) * 7 + variant),
		first = nil,
	}
end

local function put(job: Job, shape: "loaf" | "cake" | "egg", name: string, size: Vector3, place: CFrame, color: Color3, solid: boolean?): BasePart
	local frame = job.at * (place.Rotation + place.Position * job.scale)
	local make = if shape == "loaf" then Forms.loaf elseif shape == "cake" then Forms.cake else Forms.egg
	local part = make(job.model, name, size * job.scale, frame, Forms.vary(color, job.rng, 0.05), if solid then SOLID else nil) :: BasePart
	job.first = job.first or part
	return part
end

local function finish(job: Job): Model
	return Forms.finish(job.model, job.first :: BasePart, job.at)
end

local function tilt(x: number, y: number, z: number, yaw: number?, roll: number?, pitch: number?): CFrame
	return CFrame.new(x, y, z) * CFrame.Angles(math.rad(pitch or 0), math.rad(yaw or 0), math.rad(roll or 0))
end

function Rocks.boulder(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "Boulder", at, opts)
	if job.variant == 1 then
		put(job, "loaf", "Rock", v3(9, 7, 8), tilt(0, 2.7, 0, 14, 5), ROCK.mid, true)
		put(job, "egg", "Moss", v3(6, 1.8, 5), tilt(0.4, 6.1, 0.3, 0, 5), C.moss)
	elseif job.variant == 2 then
		put(job, "loaf", "Rock", v3(9.5, 8, 8.5), tilt(-2, 3.1, 0.6, -12, -4), ROCK.light, true)
		put(job, "loaf", "Rock", v3(6, 5, 6), tilt(4.4, 1.9, -1.2, 30, 7), ROCK.dark, true)
		put(job, "egg", "Moss", v3(5.6, 2, 5), tilt(-2.4, 7, 0.8), C.grass)
	else
		put(job, "loaf", "Rock", v3(10, 9, 9), tilt(-2, 3.4, 1.5, 8, 6), ROCK.mid, true)
		put(job, "loaf", "Rock", v3(7.5, 6.5, 7), tilt(5, 2.4, 0, -20, -6), ROCK.light, true)
		put(job, "loaf", "Rock", v3(5.4, 4.4, 5), tilt(-1, 9.6, 1.8, 40, 8), ROCK.dark, true)
		put(job, "loaf", "Rock", v3(4, 3.2, 4), tilt(1.4, 1, -4.6, 20), ROCK.dark, true)
		put(job, "egg", "Moss", v3(4.4, 1.6, 4), tilt(5, 5.5, 0, 0, -6), C.moss)
	end
	return finish(job)
end

function Rocks.pancakes(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "Pancakes", at, opts)
	-- widths from below; the lean moves every stone a little further
	local widths = ({ { 8, 6.4, 4.8 }, { 9, 7, 8, 5.6, 4 }, { 8.6, 8, 6.6, 5 } })[job.variant]
	local lean = if job.variant == 3 then 1.1 else 0
	local y = -0.6
	for index, wide in widths do
		local tall = wide * (0.36 + (index % 2) * 0.06)
		local x = lean * (index - 1) + job.rng:NextNumber(-0.4, 0.4)
		local tone = Forms.ROCK_LIST[(index + job.variant) % 3 + 1]
		put(job, "cake", "Pancake", v3(wide, tall + 0.4, wide * 0.94), tilt(x, y + tall / 2, 0, index * 50, -lean * 2), tone, true)
		y += tall
	end
	local x = lean * (#widths - 1)
	put(job, "egg", "TopPebble", v3(2.4, 2, 2.2), tilt(x, y + 0.7, 0), C.pearl)
	if job.variant == 2 then
		put(job, "egg", "Moss", v3(4.6, 1.4, 3), tilt(1.6, 7.6, -1.4), C.moss)
	end
	return finish(job)
end

function Rocks.spire(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "Spire", at, opts)
	local function needle(x: number, z: number, height: number, wide: number, yaw: number)
		put(job, "loaf", "SpireStone", v3(wide, height * 0.5, wide * 0.92), tilt(x, height * 0.2, z, yaw), ROCK.dark, true)
		put(job, "loaf", "SpireStone", v3(wide * 0.8, height * 0.46, wide * 0.74), tilt(x + 0.3, height * 0.56, z, yaw + 25, 2), ROCK.mid, true)
		put(job, "loaf", "SpireStone", v3(wide * 0.56, height * 0.3, wide * 0.52), tilt(x + 0.1, height * 0.86, z, yaw + 50, -2), ROCK.light, true)
	end
	if job.variant == 1 then
		needle(0, 0, 24, 9, 10)
		put(job, "cake", "SpireGrass", v3(5.4, 2.2, 5.4), tilt(0.1, 24.2, 0), C.grass)
		put(job, "egg", "Moss", v3(4.6, 1.8, 3.4), tilt(2.4, 12.4, -2), C.moss)
	elseif job.variant == 2 then
		needle(-2, 0.5, 30, 9.5, -8)
		needle(4.6, -1, 17, 6.8, 30)
		put(job, "cake", "SpireGrass", v3(5.6, 2.2, 5.6), tilt(-1.9, 30.2, 0.5), C.grass)
		put(job, "cake", "SpireGrass", v3(4.2, 1.8, 4.2), tilt(4.7, 17.1, -1), C.moss)
	else
		needle(0, 0, 18, 10, 0)
		put(job, "loaf", "BalancedStone", v3(7.4, 5, 6.8), tilt(0.4, 20, 0, 20, 7), ROCK.dark, true)
		put(job, "egg", "SpireGrass", v3(5, 1.8, 4.6), tilt(0.2, 22.4, 0, 0, 7), C.grass)
	end
	return finish(job)
end

function Rocks.ledgeSlab(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "LedgeSlab", at, opts)
	local wide = ({ 14, 20, 26 })[job.variant]
	-- `at` lies on the wall in the middle of the walking level; the slab reaches 9 out to -Z and 4 into the rock.
	put(job, "loaf", "LedgeGrass", v3(wide, 2.6, 13), tilt(0, -1.3, -2.5), C.grass, true)
	put(job, "loaf", "LedgeStone", v3(wide * 0.92, 4.6, 11), tilt(0.3, -3.9, -1.6, 2), ROCK.light, true)
	put(job, "loaf", "LedgeFoot", v3(wide * 0.5, 5.4, 7.4), tilt(-wide * 0.1, -7.2, -0.2, -4), ROCK.dark, true)
	for index = 1, job.variant do
		local x = (index - (job.variant + 1) / 2) * wide * 0.32 + 1.4
		put(job, "egg", "GrassDrip", v3(4.6, 4 + index % 2 * 1.6, 2.6), tilt(x, -2.9, -8.1), C.grass)
	end
	return finish(job)
end

function Rocks.steppingStones(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "SteppingStones", at, opts)
	local count = job.variant * 2 - 1
	for index = 1, count do
		local wide = job.rng:NextNumber(5.4, 7)
		local z = (index - (count + 1) / 2) * -8.2 -- 8.2 apart, stones 5.4 and wider: at most 2.8 to jump
		local tone = if index % 2 == 0 then ROCK.light else ROCK.mid
		put(job, "cake", "SteppingStone", v3(wide, 3.4, wide * 0.9), tilt((index % 2 - 0.5) * 2.4, -1.1, z, index * 40), tone, true)
	end
	return finish(job)
end

function Rocks.pebbleBed(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "PebbleBed", at, opts)
	local count = 4 + job.variant
	local reach = 2.4 + job.variant
	local tones = { C.pearl, ROCK.light, ROCK.mid, C.cream }
	for index = 1, count do
		local angle = index / count * math.pi * 2 + job.rng:NextNumber(-0.3, 0.3)
		local away = if index == 1 then 0 else reach * job.rng:NextNumber(0.6, 1)
		local wide = if index == 1 then 3.8 else job.rng:NextNumber(1.8, 3.2)
		local place = tilt(math.cos(angle) * away, 0.22, math.sin(angle) * away, math.deg(angle))
		put(job, "egg", "Pebble", v3(wide, wide * 0.42, wide * 0.8), place, tones[index % 4 + 1])
	end
	return finish(job)
end

function Rocks.rockStairs(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "RockStairs", at, opts)
	local wide = if job.variant == 3 then 12 else 9
	local frame = CFrame.identity
	for index = 1, 6 do
		if job.variant == 2 and index > 1 then
			frame *= CFrame.Angles(0, math.rad(9), 0) -- bends to the left
		end
		local top = index * 1.7
		-- 3 longer than the step, so the next one stands on it
		local place = frame * CFrame.new(job.rng:NextNumber(-0.3, 0.3), top - 2.35, -1.6)
		put(job, "loaf", "StairStone", v3(wide, 4.7, 6.4), place, if index % 2 == 0 then ROCK.light else ROCK.mid, true)
		frame *= CFrame.new(0, 0, -3.2)
	end
	if job.variant == 3 then
		put(job, "loaf", "StairCheek", v3(4, 7, 9), tilt(-7.4, 2.6, -6, 4), ROCK.dark, true)
		put(job, "loaf", "StairCheek", v3(4.4, 10, 9), tilt(7.4, 4, -13, -5), ROCK.dark, true)
	end
	job.model:SetAttribute("Rise", 10.2 * job.scale)
	return finish(job)
end

function Rocks.crystalVein(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "CrystalVein", at, opts)
	local size = ({ 1, 1.28, 1.6 })[job.variant]
	put(job, "loaf", "Rock", v3(9, 4.4, 7) * size, tilt(0, 1.2 * size, 0.6, 10), ROCK.dark, true)
	-- x, lean, height, thickness
	local list = { { 0, -4, 8, 2.6 }, { -2.4, 20, 6, 2.1 }, { 2.5, -24, 5.4, 2 }, { 1, -12, 3.8, 1.6 }, { -1.2, 34, 3.6, 1.5 }, { 3.6, -44, 3.4, 1.4 } }
	for index = 1, 3 + job.variant do
		local item = list[index]
		local place = tilt(item[1] * size, 2 * size, -0.4 * index) * CFrame.Angles(math.rad(-8), 0, math.rad(item[2]))
		local color = if index % 2 == 0 then C.lilac else Forms.Kit.mix(C.lilac, C.pearl, 0.55)
		local crystal = put(job, "loaf", "Crystal", v3(item[4], item[3], item[4]) * size, place * CFrame.new(0, item[3] * size * 0.42, 0), color)
		crystal.Reflectance = 0.08
	end
	local heart = put(job, "egg", "CrystalHeart", v3(2.8, 1.8, 2.4) * size, tilt(0, 3 * size, -2.6 * size), C.glow)
	heart.Material = Enum.Material.Neon
	heart.CastShadow = false
	Forms.move(heart, "Pulse", 0.12, 3.4, job.rng:NextNumber())
	return finish(job)
end

function Rocks.mossyCap(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "MossyCap", at, opts)
	put(job, "loaf", "Rock", v3(7.6, 5.6, 7), tilt(0, 2, 0, 20, 3), ROCK.mid, true)
	put(job, "egg", "MossCap", v3(8.2, 3.8, 7.6), tilt(0.2, 4.5, 0, 0, 3), C.moss)
	put(job, "egg", "MossDrip", v3(3, 3.8, 2.4), tilt(-1.6, 3.6, -3), C.moss)
	if job.variant >= 2 then
		put(job, "loaf", "Rock", v3(5.4, 4, 5), tilt(5.6, 1.2, -0.8, -14, -4), ROCK.light, true)
		put(job, "egg", "MossCap", v3(5.4, 2.4, 5), tilt(5.6, 3, -0.8), C.grass)
	end
	if job.variant == 3 then
		put(job, "loaf", "Rock", v3(5, 9, 5), tilt(-4.2, 3.6, 2.4, 8, 5), ROCK.dark, true)
	end
	return finish(job)
end

function Rocks.overhang(parent: Instance, at: CFrame, opts: RockOptions?): Model
	local job = begin(parent, "Overhang", at, opts)
	local wide = ({ 15, 20, 26 })[job.variant]
	local reach = ({ 9, 11, 12 })[job.variant]
	put(job, "loaf", "OverhangGrass", v3(wide, 3, reach + 5), tilt(0, -1.5, 2.5 - reach / 2), C.grass, true)
	put(job, "loaf", "OverhangStone", v3(wide * 0.94, 5, reach + 3), tilt(0, -4.4, 3 - reach / 2), ROCK.light, true)
	put(job, "loaf", "OverhangStone", v3(wide * 0.76, 5, reach * 0.8), tilt(wide * 0.05, -8, 2.4 - reach * 0.22), ROCK.mid, true)
	for index = 1, 2 + job.variant do
		local x = (index - (3 + job.variant) / 2) * wide * 0.23
		local long = 4.4 + (index * 5 % 3) * 1.5
		put(job, "egg", "GrassDrip", v3(3.6, long, 2.8), tilt(x, -2.4 - long * 0.18, 0.4 - reach), C.grass)
	end
	return finish(job)
end

Rocks.FAMILIES = {
	"boulder",
	"pancakes",
	"spire",
	"ledgeSlab",
	"steppingStones",
	"pebbleBed",
	"rockStairs",
	"crystalVein",
	"mossyCap",
	"overhang",
}

return Rocks
