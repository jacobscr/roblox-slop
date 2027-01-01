--!strict
-- The middle of Bubble Meadow is no plate: landing terrace over a wall of rock, a brook valley with steps, the knoll of the
-- elder tree, ribs of rock with sunken ways. Also the ways of the whole site: they bend, follow the ground and keep a grade
-- one can walk. Used by pompom_meadow.

local Plan = require(script.Parent.Meadow3Plan)
local Relief3 = require(script.Parent.Relief3)
local Highland = require(script.Parent.Highland)

local v3 = Vector3.new

local Ground = {}

-- Brook: springs from the rib in the north-east, fills the pond, runs through the village down to the Ribbon River.
Ground.upper = Highland.river({ v3(85, 7, -72), v3(78, 4.5, -58), v3(70, 0, -44), v3(64, -2.4, -33), v3(58, -3.6, -22) }, 6, 2.4, 1.6)
Ground.lower = Highland.river({
	v3(50, -3.4, -12), v3(38, -4.4, 0), v3(24, -5.4, 8), v3(10, -6.4, 8), v3(-10, -7.4, 3), v3(-22, -8.4, 13), v3(-27, -9.4, 34), v3(-33, -10.4, 60),
	v3(-36, -11.8, 88), v3(-41, -13.4, 114), v3(-52, -15, 143),
}, 7, 2.2, 1.7)
Ground.POND = -1.5

local function lifted(points: { Vector3 }, up: number): { Vector3 }
	local all = {}
	for index = 1, #points, 3 do
		table.insert(all, points[index] + v3(0, up, 0))
	end
	return all
end

-- Land of the village, in the order of Relief3: first the shelves, then what stands on them, then the valleys.
Ground.land = {
	{ kind = "plateau", x = -66, z = 22, rx = 31, rz = 47, edge = 7, top = 9 }, -- landing terrace, a wall of rock to the brook
	{ kind = "plateau", x = -46, z = -46, rx = 29, rz = 14, edge = 10, top = 11 }, -- shelf of the signal tower
	{ kind = "plateau", x = 16, z = -66, rx = 42, rz = 42, edge = 15, top = 9 }, -- the elder tree: its roots expect exactly this knoll
	{ kind = "mound", x = 16, z = -66, rx = 42, rz = 42, height = 7 },
	{ kind = "plateau", x = -4, z = 64, rx = 15, rz = 15, edge = 12, top = 4 }, -- spawn
	{ kind = "plateau", x = 44, z = 53, rx = 19, rz = 11, edge = 8, top = 3 }, -- kiosk and index
	{ kind = "plateau", x = 38, z = 96, rx = 27, rz = 22, edge = 8, top = 6 }, -- market
	{ kind = "plateau", x = 90, z = 30, rx = 13, rz = 12, edge = 9, top = 8 }, -- pod house
	{ kind = "plateau", x = 72, z = 104, rx = 13, rz = 12, edge = 9, top = 8 }, -- second pod house
	{ kind = "mound", x = -84, z = -86, rx = 30, rz = 26, height = 13 },
	{ kind = "mound", x = 120, z = -34, rx = 18, rz = 42, height = 10 },
	{ kind = "mound", x = 122, z = 66, rx = 20, rz = 30, height = 13 },
	{ kind = "mound", x = 84, z = -24, rx = 15, rz = 22, height = 9 },
	{ kind = "basin", x = 30, z = -6, rx = 13, rz = 8, floor = -1, wall = 14 },
	{ kind = "ridge", points = { v3(63, 9, 43), v3(69, 14, 24), v3(71, 15, 6), v3(76, 11, -6) }, width = 6, flank = 8 }, -- rib over the east gate
	{ kind = "ridge", points = { v3(-7, 5, -26), v3(0, 9, -16), v3(2, 6, -9) }, width = 4, flank = 6 }, -- small rib beside the main way
	{ kind = "ridge", points = { v3(-30, 7, 104), v3(-14, 14, 112), v3(6, 15, 114), v3(24, 13, 124), v3(44, 9, 126) }, width = 6, flank = 9 }, -- rib behind the spawn, the south gate cuts it
	{ kind = "ridge", points = { v3(74, 12, -96), v3(90, 21, -80), v3(97, 18, -64), v3(112, 12, -54) }, width = 7, flank = 9 }, -- rib of the spring
	{ kind = "river", points = lifted(Ground.lower.points, 3.4), width = 13, wall = 24 }, -- the wide valley of the brook
	{ kind = "plateau", x = -8, z = 31, rx = 9, rz = 8, edge = 7, top = 0 }, -- flower hollow (catch spot)
} :: { Relief3.Shape }

-- Ribs, hollows and sunken places in the other meadows.
Ground.more = {
	{ kind = "ridge", points = { v3(-118, 20, 146), v3(-112, 23, 160), v3(-124, 20, 184) }, width = 6, flank = 9 },
	{ kind = "ridge", points = { v3(26, 17, 158), v3(34, 19, 172), v3(30, 17, 188) }, width = 6, flank = 9 },
	{ kind = "ridge", points = { v3(150, 22, 184), v3(166, 26, 172), v3(186, 24, 166) }, width = 7, flank = 10 },
	{ kind = "ridge", points = { v3(226, 36, 176), v3(236, 42, 196), v3(232, 40, 214) }, width = 7, flank = 10 },
	{ kind = "ridge", points = { v3(-150, 22, -106), v3(-136, 26, -116), v3(-128, 24, -130) }, width = 6, flank = 9 },
	{ kind = "ridge", points = { v3(-182, 48, -214), v3(-168, 51, -226), v3(-172, 46, -240) }, width = 7, flank = 10 },
	{ kind = "ridge", points = { v3(20, 30, -152), v3(34, 33, -164), v3(30, 30, -178) }, width = 6, flank = 9 },
	{ kind = "ridge", points = { v3(132, 24, -78), v3(122, 26, -92), v3(116, 24, -106) }, width = 6, flank = 9 },
	{ kind = "ridge", points = { v3(-262, 40, 178), v3(-246, 44, 190), v3(-250, 42, 208) }, width = 7, flank = 10 },
	{ kind = "mound", x = -66, z = 120, rx = 20, rz = 14, height = 9 },
	{ kind = "mound", x = -20, z = 192, rx = 22, rz = 12, height = 6 },
	{ kind = "mound", x = 196, z = 196, rx = 26, rz = 18, height = 11 },
	{ kind = "mound", x = -192, z = -160, rx = 28, rz = 24, height = 12 },
} :: { Relief3.Shape }

-- Cut after the bumps, so water always finds its bed.
Ground.late = {
	{ kind = "river", points = Ground.upper.points, width = 5, wall = 7 },
	{ kind = "river", points = Ground.lower.points, width = 6, wall = 8 },
	{ kind = "ridge", points = { v3(47, -2, -17), v3(54, -2, -7) }, width = 3, flank = 4 }, -- sill of the pond
} :: { Relief3.Shape }

-- Level ground for everything people have built: nobody puts a house on a slope without cutting the slope first. Comes after
-- the bumps, so it is really level. Size = footprint plus two or three studs. x, z, rx, rz, edge, top
Ground.level = {
	{ -46, -46, 14, 13, 6, 11 }, -- signal tower
	{ -65, -51, 9, 7, 6, 11 }, -- its power house
	{ 79, 31, 16, 16, 4, 7.8 }, { 68.5, 105, 16.5, 15, 3, 8 }, -- pod houses
	{ 38, 97, 19.5, 15.5, 4, 6.1 }, -- market street
	{ 38, 113.2, 7, 5, 4, 6 }, -- stock of the market
	{ 48.5, 117, 8, 4, 4, 6.7 }, -- washing line of the second house
	{ 62, 84.5, 12, 10, 3, 5.6 }, -- cooking place between market and houses
	{ 57, 54, 9, 10, 3, 3 }, -- index board
	{ -62.5, 57, 6.5, 4.5, 3, 7.6 }, -- board for the arrivals
	{ 24, 73.5, 9, 5.5, 2.5, 3.7 }, -- trial beds
	{ -10.5, 56.5, 7.5, 4.5, 4, 3 }, -- bench over the brook and its lamp
	{ 23, 41, 7, 6.5, 4, 1.8 }, -- village pump
	{ 42.5, -18.5, 8, 5, 3.5, 0.2 }, -- field laboratory at the pond
	{ 3, -35.5, 5, 4.5, 4, 9.4 }, -- signpost of the north crossing
	{ -69, -244.5, 8, 6, 5, 39.5 }, -- below the big root of the hollow stump, it ended in the air
	{ -42.5, 24, 5.5, 15, 3, 4.7 }, -- step in the slope for the legs of the landing field
	{ 263, -262, 19, 18, 7, 92.4 }, -- landing field of the gauge station
	{ 270, -237, 17, 6, 4, 92.4 }, -- its shelter and mast
	{ -84, 190, 5.5, 5, 5, 6.5 }, { -153, -44, 5.5, 5.5, 4, 9.2 }, { 109, -156, 5.5, 4.5, 4, 14.5 }, { 226, -274.5, 5, 4, 4, 96 }, -- the four PipBots
	{ -154, -57, 9.5, 8, 4, 9 }, { 96, 56, 6.5, 6.5, 4, 2.3 }, { -20, -152, 6, 6, 4, 18.3 }, { 148, -222, 8, 8, 4, 77.8 }, { 186, -181, 6.5, 6, 3, 15 }, { 86, 182.5, 8, 8, 4, 0.2 }, { -168, -88, 7, 7, 4, 52.7 }, -- steam launchers on the ground
	{ 186, -170, 5, 5.5, 3.5, 14 }, -- lift at the falls
	{ -225, -57.5, 10, 9, 4, 47 }, -- hill hut
	{ -24, -262, 7, 6, 4, 42.6 }, -- hide of the observers
	{ -45, 189.5, 11, 5.5, 3, 6.8 }, { -62, 190.5, 7, 4.5, 3, 10.3 }, -- where the long slide comes out
	{ -75, 240, 6, 6, 4, 49.8 }, { 182, -270, 4.5, 4.5, 3, 92.3 }, -- start of the long slide, mast of the falls zip line
	{ -116, 215, 6, 6, 4, 24 }, { 182, 226.5, 6, 5, 4, 29 }, { 131, -235, 5, 5, 4, 89.3 }, { 236, -245, 8.5, 8.5, 4, 94.6 }, { -187, 58.5, 5, 4, 3, 11.5 }, { 13, -178, 6, 7, 4, 16 }, -- weather kite, core drill, painter, kit at the cave, rope workshop
} :: { { number } }

-- Ways --------------------------------------------------------------------------

export type Kind = "earth" | "gravel" | "slabs"
-- Points without a height (y = NaN) lie on the ground. `hold` = heights and line stay as drawn.
export type Way = { name: string, width: number, points: { Vector3 }, kind: Kind, hold: boolean?, bed: boolean? }
local free = 0 / 0
local function on(x: number, z: number): Vector3
	return v3(x, free, z)
end

-- Jacob, 01.01.2027: wider, so that nothing ever stands in the way. Main ways 12 to 13 studs, side ways 8 to 9, paths 6 to 7.
-- On both sides a strip of 1 stud stays empty up to 8 studs above the way (tools/placement.py measures it).
local WIDTH: { [string]: number } = {
	LoopWest = 12, LoopEast = 12, MainSouth = 12, MainNorth = 12, MarketArm = 11, SouthGate = 10, KioskArm = 10,
	PadArmEast = 9, PadArmWest = 9, WestGate = 8, NorthGate = 8, EastGate = 9, KioskGate = 8, NookArm = 8, HouseArm = 7, BookArm = 8, PondArm = 7, PodArm = 6,
	MushroomSpiral = 8, MushroomFoot = 9, CrestWest = 9, CrestEast = 9, TerraceWay = 9, PinwheelArm = 8, FallsClimb = 8, FallsTop = 8, MazeWay = 8, RiverSteps = 7, BeachPath = 7,
	ForestLane = 7, NorthWestTrail = 7, StumpWay = 7, WestTrail = 7, SpringRound = 6, RimNorth = 6, RimSouth = 6,
}

local village: { Way } = {
	{ name = "MainSouth", width = 9, kind = "slabs", points = { on(0, 78), on(3, 58), on(10, 38), v3(11, 1.5, 20) } },
	{ name = "MainNorth", width = 9, kind = "slabs", points = { v3(13, 1.5, -4), on(12, -22), on(15, -41) } },
	{ name = "PadArmEast", width = 7, kind = "gravel", points = { on(0, 74), on(-10, 66), v3(-21, 5, 63) } },
	{ name = "PadArmWest", width = 7, kind = "gravel", points = { v3(-45, 6, 57), on(-55, 50), on(-66, 43) } },
	{ name = "KioskArm", width = 8, kind = "slabs", points = { on(4, 52), on(18, 48), on(26, 50.5) } },
	{ name = "BookArm", width = 6, kind = "earth", points = { on(26, 50), on(35, 64.5), on(47, 65) } },
	{ name = "MarketArm", width = 8, kind = "slabs", points = { on(0, 78), on(8, 87), on(13, 94) } },
	{ name = "HouseArm", width = 6, kind = "earth", points = { on(13, 94), on(21, 98), on(30, 97.3), on(46, 97), on(49.5, 97.3) } },
	{ name = "PodArm", width = 5, kind = "earth", points = { on(70, 14), on(80, 14.2), on(84, 15.2) } },
	{ name = "PondArm", width = 6, kind = "earth", points = { on(13, -12), on(26, -19), on(34, -18.5) } },
	{ name = "NookArm", width = 6, kind = "earth", points = { on(13, -16), on(-8, -31), on(-28, -33), on(-45, -32) } },
	{ name = "SouthGate", width = 8, kind = "gravel", points = { on(0, 78), on(-5, 94), on(3, 110), v3(2, 0.4, 128) } },
	{ name = "EastGate", width = 7, kind = "gravel", points = { on(10, 34), on(30, 27), on(52, 21), on(70, 14), on(86, 8), on(103, 0) } },
	{ name = "KioskGate", width = 7, kind = "earth", points = { on(46, 65), on(58, 69), on(68, 70), on(80, 76), on(96, 82) } },
}
local instead: { [string]: { Vector3 } } = {
	LoopEast = {
		v3(55, 20, -198), v3(74, 17, -176), v3(94, 13, -146), v3(101, 8, -114), on(92, -96), on(104, -66), on(97, -34), v3(103, 1, -4), on(99, 18), on(105, 52),
		v3(95, 1, 82), v3(88, 2, 101),
	},
	LoopWest = {
		v3(111, 3, 146), v3(90, 3, 168), v3(48, 1, 174), v3(2, 2, 175), v3(-50, 3, 173), v3(-98, 5, 170), v3(-134, 6, 144),
		v3(-143, 9, 102), v3(-150, 9, 58), v3(-146, 7.6, 10), v3(-139, 9, -40), v3(-144.5, 15, -92), v3(-154, 21, -142),
		v3(-143, 26.5, -188), v3(-120, 32, -222), v3(-66, 32, -233), v3(-42, 32, -242), v3(-12, 31, -242), v3(36, 26, -247),
	},
	RavineRamp = { v3(-2, 17, -178), v3(-16, 14, -183), v3(-27, 11.3, -186), v3(-38, 9, -190.5), v3(-48, 6, -190.5), v3(-62, 2, -187), v3(-82, -3.4, -185) },
	FallsTop = { v3(168, 92, -268), v3(177, 93.8, -280), v3(190, 96, -284) },
	SpringRound = { v3(190, 96, -284), v3(222, 96, -286), v3(246, 94, -264), v3(246.8, 92.4, -252), v3(253, 89, -240) },
	NorthWestTrail = { v3(-214, 30, -192), v3(-229, 23, -196), v3(-246, 23.5, -189), v3(-258, 22, -168), v3(-276, 18, -140), v3(-278, 14, -104) },
	CrestWest = {
		v3(-60, 50, 257), v3(-76, 49.5, 259), v3(-120, 48, 257), v3(-184, 45, 254), v3(-216, 38, 238), v3(-228, 27, 206), v3(-206, 18, 176),
		v3(-170, 10, 154), v3(-134, 6, 144),
	},
	WestGate = { on(-66, 43), on(-75, 30), on(-76.5, 14), v3(-91, 8, 11) },
	NorthGate = { on(15, -41), on(38, -30.8), on(57, -48), on(60.5, -76), on(51, -102), v3(26, 10, -131), v3(2, 15, -160), v3(-2, 17, -184) },
	-- around the shaft of the Hollow Stump, not through it
	StumpWay = { v3(-66, 32, -232), v3(-50, 38, -243), v3(-44, 42.5, -256), v3(-35, 42.3, -260) },
}
local kinds: { [string]: Kind } = {
	LoopWest = "gravel", LoopEast = "gravel", WestGate = "gravel", NorthGate = "gravel", MushroomSpiral = "gravel", CrestEast = "gravel", CrestWest = "gravel",
	FallsClimb = "slabs", FallsTop = "slabs", TerraceWay = "slabs", RavineRamp = "slabs",
}
local exact = { MushroomSpiral = true, MushroomFoot = true, FallsClimb = true, FallsTop = true, RavineRamp = true, RiverSteps = true, BeachPath = true, RimNorth = true, RimSouth = true, StumpWay = true }

local STEP, GRADE, SWAY = 5, 0.42, 4

local function curve(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, t: number): Vector3
	return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)
end

-- Turns the drawn corners into the line somebody would walk. `ground` = height without any way.
function Ground.ways(ground: (x: number, z: number) -> number): { Way }
	local drawn: { Way } = {}
	for _, road in Plan.ROADS do
		table.insert(drawn, {
			name = road.name, width = road.width, points = instead[road.name] or road.points, kind = kinds[road.name] or "earth" :: Kind,
			hold = exact[road.name], bed = road.bed,
		})
	end
	-- the two loops and the main way come first, the others join them
	for index, one in village do
		table.insert(drawn, 2 + index, one)
	end

	for _, one in drawn do
		one.width = WIDTH[one.name] or one.width
	end

	local done: { Way } = {}
	local function join(at: Vector3): Vector3?
		local best, nearest = nil, 9
		for _, other in done do
			for index = 1, #other.points - 1 do
				local a, b = other.points[index], other.points[index + 1]
				local flat = (b - a) * v3(1, 0, 1)
				local t = math.clamp(((at - a) * v3(1, 0, 1)):Dot(flat) / math.max(flat:Dot(flat), 1e-6), 0, 1)
				local near = a:Lerp(b, t)
				local far = ((near - at) * v3(1, 0, 1)).Magnitude
				if far < nearest then
					best, nearest = near, far
				end
			end
		end
		return best
	end

	for number, one in drawn do
		local raw = table.clone(one.points)
		if one.hold then
			table.insert(done, one)
			continue
		end
		for index, point in raw do
			if point.Y ~= point.Y then
				raw[index] = v3(point.X, 1e4, point.Z)
			end
		end
		local first, last = join(raw[1]), join(raw[#raw])
		raw[1], raw[#raw] = first or raw[1], last or raw[#raw]
		-- line
		local line: { Vector3 } = {}
		for index = 1, #raw - 1 do
			local a, b = raw[index], raw[index + 1]
			local count = math.max(math.round(((b - a) * v3(1, 0, 1)).Magnitude / STEP), 1)
			for part = if index == 1 then 0 else 1, count do
				local flat = curve(raw[index - 1] or a * 2 - b, a, b, raw[index + 2] or b * 2 - a, part / count)
				local planned = if part == 0 then a.Y elseif part == count then b.Y elseif a.Y > 5e3 or b.Y > 5e3 then 1e4 else a.Y + (b.Y - a.Y) * part / count
				table.insert(line, v3(flat.X, planned, flat.Z))
			end
		end
		local count = #line
		if count > 8 then
			local bent = table.clone(line)
			for index = 2, count - 1 do
				local ahead = ((line[index + 1] - line[index - 1]) * v3(1, 0, 1)).Unit
				local calm = math.min(1, math.min(index - 1, count - index) / 5)
				bent[index] += v3(-ahead.Z, 0, ahead.X) * math.noise(index / 7, number * 3.7) * 2 * SWAY * calm
			end
			line = bent
		end
		-- height: on the ground, or near what the plan says
		local y = table.create(count, 0)
		for index, point in line do
			local below = ground(point.X, point.Z)
			y[index] = if point.Y > 5e3 then below else point.Y + math.clamp(below - point.Y, -4, 4) * 0.7
		end
		local function pin()
			for _, index in { 1, count } do
				local at = line[index]
				local other = if index == 1 then first else last
				if other then
					y[index] = other.Y
				elseif at.Y < 5e3 then
					y[index] = at.Y
				end
			end
		end
		for _ = 1, 5 do
			pin()
			local calm = table.clone(y)
			for index = 2, count - 1 do
				calm[index] = (y[index - 1] + 2 * y[index] + y[index + 1]) / 4
			end
			y = calm
		end
		local function gap(index: number): number
			return ((line[index + 1] - line[index]) * v3(1, 0, 1)).Magnitude
		end
		local long = 0
		for index = 1, count - 1 do
			long += gap(index)
		end
		local grade = math.max(GRADE, math.abs(y[count] - y[1]) / long * 1.05)
		for index = 2, count do
			y[index] = math.clamp(y[index], y[index - 1] - grade * gap(index - 1), y[index - 1] + grade * gap(index - 1))
		end
		pin()
		for index = count - 1, 2, -1 do
			y[index] = math.clamp(y[index], y[index + 1] - grade * gap(index), y[index + 1] + grade * gap(index))
		end
		for index, point in line do
			line[index] = v3(point.X, y[index], point.Z)
		end
		table.insert(done, { name = one.name, width = one.width, points = line, kind = one.kind, bed = one.bed })
	end
	return done
end

-- Small bridges over the brook; the big ones stay in Plan.BRIDGES. WestBridge starts on the landing terrace now.
Ground.bridges = {
	{ name = "BrookBridge", from = v3(11, 1.5, 20), to = v3(13, 1.5, -4), width = 11 },
	{ name = "PadBridge", from = v3(-21, 5, 63), to = v3(-45, 6, 57), width = 9 },
}

-- Where bridges meet the land: end of the planks, a point further out on the bridge, half width. The bank is level across the whole
-- width, and below the first studs of the planks the ground falls away, so that it never comes up through them.
Ground.ends = {
	{ v3(36, 26, -247), v3(45, 25.8, -223), 7 }, { v3(55, 20, -198), v3(45, 25.8, -223), 7 }, -- RavineBridge
	{ v3(88, 2, 101), v3(100, 5, 124), 7 }, { v3(111, 3, 146), v3(100, 5, 124), 7 }, -- CandyBridge
	{ v3(2, 0.4, 127), v3(2, 4, 150), 6.5 }, { v3(2, 2, 174), v3(2, 4, 150), 6.5 }, -- SouthBridge
	{ v3(-90, 8, 12), v3(-112, 5.4, 11), 5 }, { v3(-134, 7, 10), v3(-112, 5.4, 11), 5 }, -- WestBridge
	{ v3(-2, 17, -184), v3(-4, 23, -208), 4.5 }, { v3(-7, 30.5, -232), v3(-4, 23, -208), 4.5 }, -- NorthRopeBridge
	{ v3(-42, 31.9, -231), v3(-40, 39, -208), 4 }, -- CanopyCrossing
	{ v3(292, 3.5, -6), v3(292, 7, 18), 5 }, -- OutflowBridge
	{ v3(11, 1.5, 20), v3(13, 1.5, -4), 6.5 }, { v3(13, 1.5, -4), v3(11, 1.5, 20), 6.5 }, -- BrookBridge
	{ v3(-19.5, 5.1, 63.4), v3(-45, 6, 57), 5.5 }, { v3(-46.4, 6.2, 56.6), v3(-21, 5, 63), 5.5 }, -- PadBridge
} :: { { any } }
function Ground.banks(): { Relief3.Shape }
	local all: { Relief3.Shape } = {}
	for _, one in Ground.ends do
		local at: Vector3, on: Vector3, half: number = one[1], one[2], one[3]
		local flat = (at - on) * v3(1, 0, 1)
		local fall = math.max(0, (at.Y - on.Y) / flat.Magnitude) * 1.6 -- a hanging bridge drops fastest at its ends
		table.insert(all, { kind = "bank", at = at, out = flat.Unit, half = half, reach = half * 0.8, fall = fall })
	end
	return all
end

return Ground
