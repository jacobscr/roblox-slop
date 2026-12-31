--!strict
-- Ground cover for the shore, 1 to 3 parts a piece, and the helper that spreads it.
--   Cover.place(parent, at, kind, rng)                          one piece; `at` = ground, Y = surface normal
--   Cover.scatter(parent, area, density, rng, heightAt, mix)    many pieces; returns the folder and the number placed
--
-- `area`: ellipse { center, rx, rz } in world space. `density`: pieces per 20 x 20 studs (rule of the concept: at least 6).
-- `heightAt(x, z)`: returns the height of the ground and, if known, its normal; nil = nothing grows here (path, water, house).
--
-- Worked example: rx 40, rz 25 is 3142 square studs. Density 6 gives 3142 / 400 * 6 = 47 places. They grow in patches of 5,
-- so there are 10 patches (47 / 5 = 9.4, rounded up) whose middle is free and whose pieces lie within 5 studs.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local U = require(script.Parent.Util)

local v3 = Vector3.new
local C = U.C

local Cover = {}

export type Area = { center: Vector3, rx: number, rz: number }
export type HeightAt = (number, number) -> (number?, Vector3?)

local function pastel(rng: Random): Color3
	return ({ C.pink, C.lilac, C.coral, C.pearl })[rng:NextInteger(1, 4)]
end

-- Kit's own carved shapes, with an egg as a stand-in when CSG is not to be had.
local function carved(parent: Instance, name: string, key: string, scale: Vector3, at: CFrame, color: Color3)
	local good = pcall(Kit.carved, parent, name, key, scale, at, color)
	if not good then
		local size = if key == "Tuft" then v3(1.2, 2, 1.2) else v3(2.6, 0.5, 2.6)
		Kit.part(parent, name, "Egg", size * scale, at * CFrame.new(0, if key == "Tuft" then 0.7 else 0, 0), color)
	end
end

type Piece = (Instance, CFrame, Random) -> ()
local PIECES: { [string]: Piece } = {
	Tuft = function(parent: Instance, at: CFrame, rng: Random) -- 1
		local size = rng:NextNumber(0.8, 1.5)
		carved(parent, "ShoreTuft", "Tuft", Vector3.one * size, at, Kit.mix(C.grass, C.forest, rng:NextNumber(0, 0.8)))
	end,
	Blades = function(parent: Instance, at: CFrame, rng: Random) -- 3
		for index = 1, 3 do
			local long = rng:NextNumber(1.4, 2.8)
			local lean = at * CFrame.Angles(0, math.rad(index * 120), 0) * U.tilt(rng:NextNumber(-26, -8), 0, 0)
			Kit.part(parent, "Blade", "Egg", v3(0.5, long, 0.3), lean * CFrame.new(0, long * 0.42, 0), if index == 1 then C.field else C.forest)
		end
	end,
	Pebble = function(parent: Instance, at: CFrame, rng: Random) -- 2
		local wide = rng:NextNumber(0.9, 1.8)
		Kit.part(parent, "Pebble", "Egg", v3(wide, wide * 0.55, wide * 0.8), at * CFrame.new(0, wide * 0.12, 0), Kit.mix(C.stone, C.pearl, rng:NextNumber(0, 0.8)))
		Kit.part(parent, "Pebble", "Egg", v3(wide * 0.55, wide * 0.4, wide * 0.55), at * CFrame.new(wide * 0.7, wide * 0.08, wide * 0.2), C.sandEdge)
	end,
	Starfish = function(parent: Instance, at: CFrame, rng: Random) -- 3 crossed drops: six round arms
		local size = rng:NextNumber(1.7, 2.6)
		local color = if rng:NextNumber() < 0.6 then C.coral else C.lilac
		for index = 1, 3 do
			local tone = if index == 1 then Kit.mix(color, C.white, 0.2) else color
			Kit.part(parent, "Starfish", "Egg", v3(size, 0.5 + index * 0.05, size * 0.3), at * CFrame.new(0, 0.14, 0) * CFrame.Angles(0, math.rad(index * 60), 0), tone)
		end
	end,
	ShellBit = function(parent: Instance, at: CFrame, rng: Random) -- 2
		local color = pastel(rng)
		Kit.part(parent, "ShellBit", "Egg", v3(1.1, 0.6, 0.9), at * CFrame.new(0, 0.2, 0) * U.tilt(rng:NextNumber(-20, 20), 0, 0), color)
		Kit.part(parent, "ShellLip", "Egg", v3(0.6, 0.35, 0.4), at * CFrame.new(0, 0.2, 0.45), C.white)
	end,
	Clover = function(parent: Instance, at: CFrame, rng: Random) -- 3
		local wide = rng:NextNumber(0.8, 1.1)
		for index = 1, 3 do
			Kit.part(parent, "Clover", "Egg", v3(wide, 0.4, wide), U.around(at, index * 120, wide / 2, 0.35), if index == 1 then C.field else C.grass)
		end
	end,
	Flower = function(parent: Instance, at: CFrame, rng: Random) -- 3
		local tall = rng:NextNumber(1, 2)
		Kit.part(parent, "Stem", "Upright", v3(0.25, tall, 0.25), at * CFrame.new(0, tall / 2, 0), C.forest)
		local head = at * CFrame.new(0, tall, 0) * U.tilt(rng:NextNumber(-18, 0), 0, 0)
		carved(parent, "ShoreFlower", "FlowerHead", v3(0.62, 0.8, 0.62), head, pastel(rng))
		Kit.part(parent, "FlowerHeart", "Egg", v3(0.6, 0.45, 0.6), head * CFrame.new(0, 0.15, 0), C.lamp)
	end,
	SandRipple = function(parent: Instance, at: CFrame, rng: Random) -- 2
		for index = 1, 2 do
			Kit.part(parent, "SandRipple", "Egg", v3(rng:NextNumber(3, 4.6), 0.5, 0.9), at * CFrame.new(index * 0.5, 0, index * 1.3), Kit.mix(C.sand, C.white, 0.3))
		end
	end,
	SugarSprout = function(parent: Instance, at: CFrame, rng: Random) -- 2
		local color = pastel(rng)
		Kit.part(parent, "Sprout", "Egg", v3(0.7, 1.9, 0.7), at * U.tilt(0, 0, 10) * CFrame.new(0, 0.7, 0), color)
		Kit.part(parent, "Sprout", "Egg", v3(0.55, 1.2, 0.55), at * U.tilt(0, 0, -30) * CFrame.new(0, 0.45, 0), Kit.mix(color, C.white, 0.45))
	end,
}
Cover.KINDS = { "Tuft", "Blades", "Pebble", "Starfish", "ShellBit", "Clover", "Flower", "SandRipple", "SugarSprout" }

-- Ready mixtures: every one has at least three families, as the density rule wants.
Cover.SAND = { "Pebble", "Starfish", "ShellBit", "SandRipple", "SugarSprout" }
Cover.LAWN = { "Tuft", "Clover", "Flower", "Blades", "Pebble" }
Cover.EDGE = { "Blades", "Pebble", "ShellBit", "Tuft", "SugarSprout" }

function Cover.place(parent: Instance, at: CFrame, kind: string, rng: Random)
	local piece = PIECES[kind]
	assert(piece, `unknown ground cover {kind}`)
	piece(parent, at, rng)
end

function Cover.scatter(parent: Instance, area: Area, density: number, rng: Random, heightAt: HeightAt, mix: { string }?): (Folder, number)
	local folder = Kit.folder(parent, "ShoreCover")
	local kinds = mix or Cover.SAND
	local wanted = math.round(math.pi * area.rx * area.rz / 400 * density)
	local patches = math.max(math.ceil(wanted / 5), 1)
	local placed = 0
	for patch = 1, patches do
		-- The golden angle spreads the patches evenly, a little noise hides the pattern.
		local out = math.sqrt((patch - 0.5) / patches)
		local angle = patch * 2.39996 + rng:NextNumber(-0.3, 0.3)
		local px = area.center.X + math.cos(angle) * out * area.rx
		local pz = area.center.Z + math.sin(angle) * out * area.rz
		local main = kinds[rng:NextInteger(1, #kinds)] -- one kind leads a patch, the rest is mixed
		for piece = 1, math.min(5, wanted - (patch - 1) * 5) do
			local far = if piece == 1 then 0 else rng:NextNumber(1.6, 5)
			local turn = rng:NextNumber(0, 2 * math.pi)
			local x, z = px + math.cos(turn) * far, pz + math.sin(turn) * far
			local inside = ((x - area.center.X) / area.rx) ^ 2 + ((z - area.center.Z) / area.rz) ^ 2 <= 1
			local y, normal = heightAt(x, z)
			if inside and y then
				local up = normal or Vector3.yAxis
				if up.Y > 0.6 then -- steeper than 53 degrees stays bare
					local at = Kit.alignUp(v3(x, y, z), up, rng:NextNumber(0, 2 * math.pi))
					Cover.place(folder, at, if piece <= 3 then main else kinds[rng:NextInteger(1, #kinds)], rng)
					placed += 1
				end
			end
		end
	end
	return folder, placed
end

-- One of each kind on a small patch, for the gallery.
function Cover.build(parent: Instance, at: CFrame, opts: U.Options?): Model
	local rng = U.random(opts)
	local model = Kit.model(parent, "ShoreCoverSet")
	local ground = Kit.part(model, "Patch", "Upright", v3(18, 1, 18), at * CFrame.new(0, -0.5, 0), C.sand, U.SOLID)
	for index, kind in Cover.KINDS do
		Cover.place(model, U.around(at, index * 40, if index % 2 == 0 then 3.4 else 6.4, 0), kind, rng)
	end
	return U.finish(model, ground, at)
end

return Cover
