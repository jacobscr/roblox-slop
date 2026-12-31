--!strict
-- Ground cover of the canyon, 1 to 3 parts per piece, and a scatterer that asks for the ground.
--
-- DIMENSIONS at scale 1
--   mossCushion  3.4 wide, 1.4 high, 2      grassTuft   2.4 high, 3      pebbles     2.6 wide, 3
--   fern         3.6 wide, 1.9 high, 3      bubbleBud   2.2 high, 2      bellFlower  2.8 high, 3
--   shell        1.8 wide, 2                sinterDrop  2 wide, 1
--
-- WORKED EXAMPLE scatter: an area of 40 x 30 (radiusX 20, radiusZ 15) has pi * 20 * 15 = 942 square studs. Density 4 per 100
-- square studs gives 38 pieces, about 80 parts. With the default mix every 20 x 20 field holds 16 pieces of 4 or more kinds.

local Forms = require(script.Parent.Forms)

local C, ROCK = Forms.C, Forms.ROCK
local v3 = Vector3.new

export type Area = { center: Vector3, radiusX: number, radiusZ: number, yaw: number? }
-- World x and z in, world height out; nil where nothing may stand (path, water, wall). The second value is the ground normal.
export type HeightAt = (number, number) -> (number?, Vector3?)

local Cover = {}

type Maker = (parent: Instance, at: CFrame, scale: number, rng: Random) -> ()

local function egg(parent: Instance, name: string, x: number, y: number, z: number, at: CFrame, scale: number, place: CFrame, color: Color3): Part
	local part = Forms.egg(parent, name, v3(x, y, z) * scale, at * (place.Rotation + place.Position * scale), color)
	part.CastShadow = false
	return part
end

local function tilted(x: number, y: number, z: number, pitch: number, yaw: number): CFrame
	return CFrame.new(x, y, z) * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.Angles(math.rad(pitch), 0, 0)
end

local MAKERS: { [string]: Maker } = {
	mossCushion = function(parent, at, scale, rng)
		egg(parent, "CoverMoss", 3.4, 1.8, 3, at, scale, CFrame.new(0, 0.4, 0), Forms.vary(C.moss, rng))
		egg(parent, "CoverMoss", 2, 1.3, 1.8, at, scale, CFrame.new(1.6, 0.25, 0.5), Forms.vary(C.grass, rng))
	end,
	grassTuft = function(parent, at, scale, rng)
		for index = 1, 3 do
			local place = CFrame.Angles(0, index * 2.1, 0) * CFrame.Angles(math.rad(-20), 0, 0) * CFrame.new(0, 1 + index * 0.12, 0)
			local blade = egg(parent, "CoverGrass", 0.9, 2.6, 0.6, at, scale, place, Forms.vary(C.forest, rng))
			Forms.move(blade, "Sway", 5, 3, rng:NextNumber())
		end
	end,
	pebbles = function(parent, at, scale, rng)
		for index = 1, 3 do
			local wide = 1.9 - index * 0.35
			local place = CFrame.Angles(0, index * 2.2 + 0.4, 0) * CFrame.new(0, wide * 0.14, -0.8)
			egg(parent, "CoverPebble", wide, wide * 0.6, wide * 0.85, at, scale, place, Forms.ROCK_LIST[rng:NextInteger(1, 3)])
		end
	end,
	fern = function(parent, at, scale, rng)
		for index = 1, 3 do
			local place = CFrame.Angles(0, index * 2.1, 0) * CFrame.new(0, 0.9, -1) * CFrame.Angles(math.rad(28), 0, 0)
			local leaf = egg(parent, "CoverFern", 1.3, 0.4, 2.8, at, scale, place, Forms.vary(C.field, rng))
			Forms.move(leaf, "Sway", 3, 4, index / 3)
		end
	end,
	bubbleBud = function(parent, at, scale, rng)
		egg(parent, "CoverStem", 0.7, 1.9, 0.7, at, scale, CFrame.new(0, 0.7, 0), C.forest)
		local top = (at * CFrame.new(0, 2 * scale, 0)).Position
		Forms.bubble(parent, "CoverBubble", 1.4 * scale, top, rng, 0.15)
	end,
	bellFlower = function(parent, at, scale, rng)
		egg(parent, "CoverStem", 0.45, 2.4, 0.45, at, scale, tilted(0, 1, 0, 6, 0), C.forest)
		local bell = egg(parent, "CoverBell", 1.5, 1.3, 1.5, at, scale, CFrame.new(0, 2.3, 0.1), if rng:NextNumber() < 0.5 then C.pink else C.lilac)
		Forms.move(bell, "Sway", 6, 2.8, rng:NextNumber())
		egg(parent, "CoverHeart", 0.7, 0.6, 0.7, at, scale, CFrame.new(0, 2.9, 0.1), C.sunny)
	end,
	shell = function(parent, at, scale, rng)
		egg(parent, "CoverShell", 1.8, 0.7, 1.5, at, scale, CFrame.new(0, 0.2, 0), if rng:NextNumber() < 0.5 then C.pink else C.cream)
		egg(parent, "CoverPearl", 0.6, 0.6, 0.6, at, scale, CFrame.new(0, 0.5, -0.5), C.pearl)
	end,
	sinterDrop = function(parent, at, scale, rng)
		egg(parent, "CoverSinter", 2, 0.7, 1.7, at, scale, CFrame.new(0, 0.1, 0), Forms.vary(Forms.Kit.mix(C.cream, ROCK.light, 0.3), rng))
	end,
}

Cover.KINDS = { "mossCushion", "grassTuft", "pebbles", "fern", "bubbleBud", "bellFlower", "shell", "sinterDrop" }

-- One piece, for a hand-placed spot. `at` lies on the ground.
function Cover.piece(parent: Instance, kind: string, at: CFrame, scale: number?, rng: Random?)
	local maker = MAKERS[kind]
	assert(maker, `unknown ground cover {kind}`)
	maker(parent, at, scale or 1, rng or Random.new(1))
end

-- Clumps instead of an even carpet: four pieces around each clump centre, biggest in the middle. `density` = pieces per 100
-- square studs, 3 to 6 looks dense. Returns the folder and the number of pieces that found ground.
function Cover.scatter(parent: Instance, area: Area, density: number, rng: Random, heightAt: HeightAt?, kinds: { string }?): (Folder, number)
	local folder = Forms.Kit.folder(parent, "FallsCover")
	local list = kinds or { "mossCushion", "grassTuft", "pebbles", "fern", "grassTuft", "bellFlower", "bubbleBud", "mossCushion" }
	local wanted = math.round(math.pi * area.radiusX * area.radiusZ / 100 * density)
	local frame = CFrame.new(area.center) * CFrame.Angles(0, math.rad(area.yaw or 0), 0)
	local placed = 0
	local clump = Vector3.zero
	local lead = 1
	for index = 1, wanted do
		local member = (index - 1) % 4
		if member == 0 then
			-- The root spreads the clumps evenly over the ellipse.
			local away, angle = math.sqrt(rng:NextNumber()), rng:NextNumber(0, math.pi * 2)
			clump = v3(math.cos(angle) * away * area.radiusX, 0, math.sin(angle) * away * area.radiusZ)
			lead = rng:NextInteger(1, #list)
		end
		local angle = member * 2.1 + rng:NextNumber(-0.4, 0.4)
		local away = if member == 0 then 0 else rng:NextNumber(2, 4.2)
		local spot = frame * (clump + v3(math.cos(angle) * away, 0, math.sin(angle) * away))
		local height: number?, normal: Vector3? = area.center.Y, nil
		if heightAt then
			height, normal = heightAt(spot.X, spot.Z)
		end
		if height and (not normal or normal.Y > 0.7) then
			local kind = list[(lead + (if member >= 2 then member - 1 else 0) - 1) % #list + 1]
			local at = Forms.Kit.alignUp(v3(spot.X, height, spot.Z), normal or Vector3.yAxis, rng:NextNumber(0, math.pi * 2))
			Cover.piece(folder, kind, at, if member == 0 then rng:NextNumber(1.15, 1.5) else rng:NextNumber(0.7, 1.05), rng)
			placed += 1
		end
	end
	return folder, placed
end

return Cover
