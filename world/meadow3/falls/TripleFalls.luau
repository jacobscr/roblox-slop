--!strict
-- Hero landmark: a canyon wall of 120 studs with three drops, two shelves with plunge pools, a ledge path behind the
-- middle drop and two wooden walks. Front is -Z.
--
-- PLAN (local studs, x to the right as seen from behind; somebody in front sees +X on the left)
--   level     y      ground from z    wall face at z   half width   water
--   plateau   120    39 to 74         36 (tier C)      58 / 36      brook from the spring at z 60 to the lip at z 33
--   shelf 1    84    23 to 58         20 (tier B)      72           pool 34 x 18 at (12, 21); the shelf sticks out 15 over tier B
--   shelf 2    40   -11 to 44        -14 (tier A)      84           pool 40 x 19 at (-6, -4)
--   ground      0   front of -14                       84           basin 56 x 34 at (4, -36)
--
--   drop 1    y 121 -> 85.6, x  14, 14 wide          drop 2    y 85 -> 41.6, x -8, 20 wide, lands 24 in front of tier B
--   drop 3    y 41.4 -> 1.8, x   4, 28 wide
--   horn      tower at (-62, 30), 25 thick, from shelf 2 up to y 114
--   Every drop is wider than the one above and stands on the other side: the eye runs down in a zigzag.
--
-- WAY UP    right-hand walk  (-86, 0.4, -12) -> (-54, 21, -24) -> (-24, 40.4, -25): at most 32.9 degrees
--           ledge path       behind drop 2, y 41.1, z 9 to 18: 9 wide, 13 studs of air in front, shelf 1 is the roof
--           left-hand walk   (76, 40.8, 22) -> (47, 62.7, 8) -> (15.5, 84.2, 6): 34.2 degrees. It ends where the lip of shelf 1
--                            sticks out (x 14), and stays in front of the grass edge all the way.
--
-- WORKED EXAMPLE drop 2: lip (-8, 85, 3), foot (-8, 41.6, -4): the water flies 7 forward and lands in the middle of pool 2,
-- which reaches from z -13.4 to 5.4. The back of the water body lies at about z 4 at the lip, the path at z 9 to 18.

local Forms = require(script.Parent.Forms)
local Cliff = require(script.Parent.Cliff)
local Water = require(script.Parent.Water)
local Walks = require(script.Parent.Walks)
local Props = require(script.Parent.Props)
local Rocks = require(script.Parent.Rocks)

local C, ROCK, SOLID = Forms.C, Forms.ROCK, Forms.SOLID
local Kit = Forms.Kit
local v3 = Vector3.new

export type TripleOptions = {
	seed: number?,
	walks: boolean?, -- wooden walks, default true
	basin: boolean?, -- lowest pool, default true; false when the lake is right below
	spring: boolean?, -- spring head and brook on the plateau, default true
	rainbow: boolean?, -- default true
}

local TripleFalls = {}

type Edge = { { x: number, z: number } }

local function edgeZ(edge: Edge, x: number): number
	for index = 1, #edge - 1 do
		local a, b = edge[index], edge[index + 1]
		if x <= a.x and x >= b.x then
			return a.z + (b.z - a.z) * (a.x - x) / (a.x - b.x)
		end
	end
	return if x > edge[1].x then edge[1].z else edge[#edge].z
end

-- Level grass floor behind a wall: flat slabs that start 3 behind its front line, so no corner looks out at the ends.
local function shelf(model: Model, at: CFrame, name: string, edge: Edge, zBack: number, top: number, rng: Random): BasePart
	local first: BasePart? = nil
	local x1, x2 = edge[#edge].x + 3, edge[1].x - 3
	local count = math.max(1, math.round((x2 - x1) / 20))
	local wide = (x2 - x1) / count
	for index = 1, count do
		local x = x1 + (index - 0.5) * wide
		local zFront = math.max(edgeZ(edge, x - wide / 2), edgeZ(edge, x), edgeZ(edge, x + wide / 2)) + 3
		-- Neighbours differ by 0.08 in height, so their overlapping tops never fight.
		local size = v3(wide + 0.4, 3, zBack - zFront)
		local place = at * CFrame.new(x, top - 1.5 - (index % 2) * 0.08, (zFront + zBack) / 2)
		local slab = Kit.part(model, name, "Block", size, place, Forms.vary(C.grass, rng, 0.05), SOLID)
		first = first or slab
	end
	return first :: BasePart
end

-- Front lines of the three walls, from +X to -X: left to right for somebody in front.
local TIER_A: Edge = { { x = 84, z = 8 }, { x = 58, z = -10 }, { x = 20, z = -14 }, { x = -28, z = -14 }, { x = -60, z = -8 }, { x = -84, z = 10 } }
local TIER_B: Edge = { { x = 72, z = 34 }, { x = 48, z = 22 }, { x = 12, z = 20 }, { x = -28, z = 20 }, { x = -54, z = 26 }, { x = -72, z = 38 } }
local TIER_C: Edge = { { x = 58, z = 50 }, { x = 38, z = 37 }, { x = 4, z = 36 }, { x = -18, z = 40 }, { x = -36, z = 52 } }

function TripleFalls.tripleFalls(parent: Instance, at: CFrame, opts: TripleOptions?): Model
	local options: TripleOptions = opts or {}
	local seed = options.seed or 1
	local rng = Forms.rng(seed * 37)
	local model = Forms.model(parent, "TripleFalls")
	local function place(x: number, y: number, z: number): CFrame
		return at * CFrame.new(x, y, z)
	end
	local function spot(x: number, y: number, z: number): Vector3
		return place(x, y, z).Position
	end

	local function line(edge: Edge, y: number): { Vector3 }
		local points = {}
		for _, point in edge do
			table.insert(points, spot(point.x, y, point.z))
		end
		return points
	end

	-- Walls. `calm` keeps the rock behind water plain.
	-- Distances along the line are given from the +X end.
	Cliff.cliffWall(model, line(TIER_A, 0), 40, rng, {
		name = "TierA",
		calm = { { from = 68, to = 104 } }, -- drop 3, x 21 to -14
		clear = { { from = 114, to = 182 } }, -- WalkLow
		pillars = 0.8,
		plants = 0.6,
	})
	Cliff.cliffWall(model, line(TIER_B, 40), 44, rng, {
		name = "TierB",
		calm = { { from = 64, to = 106 } }, -- drop 2 and the ledge path, x 11 to -31
		clear = { { from = 0, to = 62 }, { from = 106, to = 114 } }, -- WalkHigh, end of the ledge path
		plants = 0.7,
		foot = false,
		lean = 0.05,
	})
	Cliff.cliffWall(model, line(TIER_C, 84), 36, rng, {
		name = "TierC",
		calm = { { from = 36, to = 60 } }, -- drop 1, x 26 to 2
		pillars = 0.8,
		plants = 0.6,
		foot = false,
	})

	-- Floors behind the lips.
	local ground = shelf(model, at, "Shelf2", TIER_A, 44, 40, rng)
	shelf(model, at, "Shelf1", TIER_B, 58, 84, rng)
	shelf(model, at, "Plateau", TIER_C, 74, 120, rng)
	-- The lip of shelf 1 reaches 15 further out than the wall and roofs the path behind drop 2.
	for index = 1, 3 do
		local x = 4 - (index - 1) * 13
		local grass = place(x, 81.9 + (index % 2) * 0.1, 13) * CFrame.Angles(0, rng:NextNumber(-0.05, 0.05), 0)
		Forms.loaf(model, "OverhangGrass", v3(20, 4.4, 21), grass, Forms.vary(C.grass, rng, 0.06), SOLID)
		Forms.loaf(model, "OverhangStone", v3(19, 7, 17), place(x, 77.4, 14.6), Forms.vary(ROCK.light, rng, 0.05), SOLID)
	end
	for index = 1, 2 do
		Forms.loaf(model, "OverhangStone", v3(26, 7, 13), place(1 - (index - 1) * 21, 71.6, 17), Forms.vary(ROCK.mid, rng, 0.05), SOLID)
	end
	for _, x in { 10, -24, -29 } do -- drips only beside the water
		Forms.egg(model, "GrassDrip", v3(4.6, rng:NextNumber(5, 9), 2.8), place(x, 79.6, 3.4), Forms.vary(C.grass, rng))
	end

	-- Ledge path behind drop 2: flat stones, a low rim of pebbles towards the water.
	for index = 1, 5 do
		local x = 18 - (index - 1) * 13
		local stone = place(x, 39.6 + (index % 2) * 0.1, 13.5) * CFrame.Angles(0, rng:NextNumber(-0.06, 0.06), 0)
		Forms.loaf(model, "BehindPath", v3(15, 3, 9.6), stone, Forms.vary(ROCK.light, rng, 0.04), SOLID)
		if index % 2 == 0 then
			Forms.egg(model, "PathRim", v3(4.6, 2, 2.4), place(x, 41.3, 9.4), C.moss)
		end
	end
	for index, x in { 13, -28 } do
		Props.lampBubble(model, place(x, 41, 16.5), { variant = 1, seed = index })
	end

	-- Water from the top to the bottom.
	if options.spring ~= false then
		Props.springHead(model, place(12, 120, 60), { scale = 0.9 })
		Water.brook(model, { spot(13, 121, 52), spot(16, 121, 44), spot(14, 121, 38) }, 12, { seed = seed })
	end
	Water.fall(model, spot(14, 121, 32), spot(14, 85.6, 26), 14, { name = "Drop1", seed = seed, runup = 5, bubbles = 1 })
	Water.plungePool(model, place(12, 84, 21), 17, 9, {
		name = "Pool1",
		seed = seed + 1,
		ripples = 1,
		rippleAt = v3(2, 0, 3),
		gaps = { { yaw = 62, width = 74 }, { yaw = 180, width = 60 } },
	})
	Water.brook(model, { spot(4, 85.6, 16), spot(-4, 85.4, 13), spot(-8, 85.2, 7) }, 15, { name = "Brook1", seed = seed + 2, banks = false })
	Water.fall(model, spot(-8, 85, 3), spot(-8, 41.6, -4), 20, { name = "Drop2", seed = seed + 3, bubbles = 4, back = true })
	Water.plungePool(model, place(-6, 40, -4), 20, 9.4, {
		name = "Pool2",
		seed = seed + 4,
		ripples = 1,
		rippleAt = v3(-2, 0, -1),
		gaps = { { yaw = 0, width = 120 }, { yaw = 180, width = 110 } },
	})
	Water.fall(model, spot(4, 41.4, -19), spot(4, 1.8, -26), 28, { name = "Drop3", seed = seed + 5, runup = 9, bubbles = 4 })
	if options.basin ~= false then
		Water.plungePool(model, place(4, 0, -36), 28, 17, {
			name = "Basin",
			seed = seed + 6,
			ripples = 2,
			rippleAt = v3(0, 0, 8),
			gaps = { { yaw = 0, width = 50 }, { yaw = 180, width = 100 } },
		})
		Props.waterPlants(model, place(-16, 1.7, -42), { variant = 2, seed = seed, scale = 1.5 })
	end

	-- Walks.
	if options.walks ~= false then
		Walks.cliffWalk(model, { spot(-24, 40.4, -25), spot(-54, 21, -24), spot(-86, 0.4, -12) }, 7, { name = "WalkLow", seed = seed })
		Rocks.ledgeSlab(model, place(-18, 40.5, -17), { variant = 1, seed = seed })
		Walks.cliffWalk(model, { spot(76, 40.8, 22), spot(47, 62.7, 8), spot(15.5, 84.2, 6) }, 7, { name = "WalkHigh", seed = seed + 1 })
	end

	-- Accents: two spires, bubbles on the rock, a rainbow from the basin to the big spire, beside the water.
	Rocks.spire(model, place(62, 0, -26), { variant = 2, scale = 1.5, seed = seed })

	Rocks.spire(model, place(-24, 120, 52), { variant = 1, scale = 0.9, seed = seed + 2 })
	-- The horn: one fat tower breaks through shelf 1 on the -X side and keeps the outline from looking like a cake.
	Cliff.pillar(model, spot(-62, 40, 30), 25, 74, (at * CFrame.Angles(0, math.rad(20), 0)).LookVector * -1, rng)
	Props.bubbleCluster(model, place(-18, 22, -20), { variant = 2, seed = seed })
	if options.rainbow ~= false then
		Props.rainbow(model, place(40, -5, -31), 60, { transparency = 0.72 })
	end

	Forms.point(model, "PlateauPoint", place(-12, 121, 52))
	Forms.point(model, "Shelf1Point", place(-26, 85, 26))
	Forms.point(model, "Shelf2Point", place(40, 41, 2))
	Forms.point(model, "BehindMiddleDrop", place(-8, 42, 13))
	Forms.point(model, "BasinFront", place(6, 1, -58))
	return Forms.finish(model, ground, at)
end

return TripleFalls
