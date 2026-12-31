--!strict
-- Underwater grotto: a dome room with bubble windows, its shell-shaped entrance on the shore, and a glass tunnel kit.
--   Grotto.room(parent, at, opts)              `at` = floor in the middle, door to the front (-Z). 34 wide, 17 high
--   Grotto.entrance(parent, at, opts)          `at` = ground before the shell, one walks in towards +Z and down `height` (12)
--   Grotto.tunnel(parent, points, rng, opts)   `points` = world positions on the floor; a piece every 8 studs
--
--   room       inside 30 wide, 15 high; door 9 wide, 9.5 high; 5 windows of 7; niche at the back 11 wide, opening 6
--   entrance   shell 21 wide, 17 high; steps 9 wide, rise 1, run 1.7 (30 degrees)
--   tunnel     tube 12.2 wide inside, floor 9.6 wide, 10 free above it
--
-- The dome is one carved shell. Its collision is a box and therefore off; 14 hidden walls keep the player inside.
-- Worked example, window at 60 degrees, pitch 18: the frame looks along (-0.82, 0.31, -0.48), 16 studs out it stands at
-- (-13.2, 4.9 + 1.5, -7.6). The hole is a lying cylinder in the same frame, so the glass always fits it.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Big = require(World.Big)
local U = require(script.Parent.Util)

local v3 = Vector3.new
local C = U.C
local SOLID, HIDDEN, NEON, BUBBLE = U.SOLID, U.HIDDEN, U.NEON, U.BUBBLE

local Grotto = {}

local WINDOWS = { 62, 112, 145, 248, 298 }
local WINDOW, LIFT, PITCH = 7, 1.5, 18
local GLASS = { material = Enum.Material.Glass, transparency = 0.65, reflectance = 0.05 }
local ROCK = Kit.mix(C.stone, C.lilac, 0.35)

local function windowFrame(degrees: number, out: number): CFrame
	return CFrame.new(0, LIFT, 0) * CFrame.Angles(0, math.rad(degrees), 0) * CFrame.Angles(math.rad(PITCH), 0, 0) * CFrame.new(0, 0, -out)
end

-- Scallop on a wall or on the ground: front (-Z) is the outside of the shell. 5 ribs and a hinge.
local function scallop(parent: Instance, at: CFrame, size: number, color: Color3, look: Kit.Look?): Part
	local hinge = Kit.part(parent, "ShellHinge", "Egg", v3(0.5, 0.3, 0.3) * size, at * CFrame.new(0, 0.06 * size, 0), color, look)
	for index = -2, 2 do
		local rib = at * U.tilt(0, 0, index * 24) * CFrame.new(0, size * 0.45, 0)
		Kit.part(parent, "ShellRib", "Egg", v3(0.3, 0.9 - math.abs(index) * 0.07, 0.22) * size, rib, if index % 2 == 0 then color else Kit.mix(color, C.white, 0.35), look)
	end
	return hinge
end

local function chest(model: Model, at: CFrame)
	Kit.part(model, "ChestBox", "Block", v3(4, 1.9, 2.6), at * CFrame.new(0, 0.95, 0), C.raspberry, SOLID)
	Kit.part(model, "ChestBand", "Block", v3(4.3, 0.5, 2.9), at * CFrame.new(0, 1.75, 0), C.cream)
	Kit.part(model, "ChestLid", "Side", v3(4, 2.6, 2.6), at * CFrame.new(0, 2.6, 1.5) * U.tilt(-28, 0, 0), C.raspberry)
	Kit.part(model, "ChestLidBand", "Side", v3(0.8, 2.85, 2.85), at * CFrame.new(0, 2.6, 1.5), C.cream)
	local pearl = Kit.part(model, "ChestPearl", "Ball", Vector3.one * 1.6, at * CFrame.new(0, 2.3, -0.1), C.lamp, NEON)
	U.motion(pearl, { Pulse = 2.6 })
	Kit.part(model, "ChestPearlSmall", "Ball", Vector3.one, at * CFrame.new(1.2, 2.15, -0.4), C.pearl)
	Kit.part(model, "ChestPearlSmall", "Ball", Vector3.one * 0.9, at * CFrame.new(-1.2, 2.1, -0.3), C.pink)
end

function Grotto.room(parent: Instance, at: CFrame, opts: U.Options?): Model
	local rng = U.random(opts)
	local model = Kit.model(parent, "GrottoRoom")
	local floor = Kit.part(model, "Floor", "Upright", v3(31, 2, 31), at * CFrame.new(0, -1, 0), C.sand, SOLID)
	U.ground(floor)
	U.ground(Kit.part(model, "DoorSill", "Block", v3(9.4, 1.9, 7), at * CFrame.new(0, -0.97, -17.4), C.sandEdge, SOLID))
	Kit.part(model, "Foot", "Upright", v3(35.4, 1.6, 35.4), at * CFrame.new(0, -1.25, 0), Kit.mix(ROCK, C.violet, 0.3))

	local holes: { U.Raw } = {
		{ shape = "Ball", size = Vector3.one * 30, at = CFrame.identity },
		{ shape = "Ball", size = Vector3.one * 11, at = CFrame.new(0, 0, 18) },
		{ shape = "Block", size = v3(60, 30, 60), at = CFrame.new(0, -15.5, 0) },
		{ shape = "Front", size = v3(9, 9, 10), at = CFrame.new(0, 5, -15) },
		{ shape = "Block", size = v3(9, 5, 10), at = CFrame.new(0, 2.5, -15) },
		{ shape = "Front", size = v3(6, 6, 8), at = CFrame.new(0, 3.4, 13.4) },
		{ shape = "Block", size = v3(6, 3.4, 8), at = CFrame.new(0, 1.7, 13.4) },
	}
	for _, degrees in WINDOWS do
		table.insert(holes, { shape = "Front", size = v3(WINDOW, WINDOW, 9), at = windowFrame(degrees, 15) })
	end
	local shell = U.carved(model, "Dome", "GrottoDome", {
		{ shape = "Ball", size = Vector3.one * 34, at = CFrame.identity },
		{ shape = "Ball", size = Vector3.one * 14, at = CFrame.new(0, 0, 18) },
	}, holes, Vector3.one, at, ROCK)
	-- Hidden walls, visible when there is no dome. 16 sides, the door (0) and the niche (180) stay open.
	for index = 1, 15 do
		if index ~= 8 then
			local wall = v3(6.3, 9, 1.4)
			Kit.part(model, "Wall", "Block", wall, U.around(at, index * 22.5, 15.4, 4.5), ROCK, if shell then HIDDEN else SOLID)
		end
	end
	if shell == nil then
		Kit.part(model, "DomeGlass", "Egg", v3(33, 26, 33), at * CFrame.new(0, 4, 0), C.water, GLASS)
	end
	for _, spot in { { -5.6, 18, 0 }, { 5.6, 18, 0 }, { 0, 23.4, 90 } } do
		Kit.part(model, "NicheWall", "Block", v3(1, 7, 10), at * CFrame.new(spot[1], 3.5, spot[2]) * U.tilt(0, spot[3], 0), ROCK, HIDDEN)
	end
	local nicheFloor = Kit.part(model, "NicheFloor", "Upright", v3(13, 1.9, 13), at * CFrame.new(0, -1, 18), C.sandEdge, SOLID)
	U.ground(nicheFloor)

	-- Windows: a bulging pane in a thick soft ring.
	for index, degrees in WINDOWS do
		local frame = at * windowFrame(degrees, 16.4)
		local pane = Kit.part(model, `Window_0{index}`, "Egg", v3(WINDOW + 0.4, WINDOW + 0.4, 3), frame, C.water, GLASS)
		U.motion(pane, { Pulse = 4 + index * 0.3 })
		U.hoop(model, `WindowRing_0{index}`, WINDOW + 2.6, 1.6, 1.8, frame * U.tilt(90, 0, 0), if index % 2 == 0 then C.pink else C.cream)
	end

	-- Door: ring, and the bubble one steps through
	local door = at * CFrame.new(0, 5, -16.2)
	U.hoop(model, "DoorRing", 12.4, 1.9, 2.4, door * U.tilt(90, 0, 0), C.pink)
	local bubble = Kit.part(model, "AirDoor", "Egg", v3(10, 10, 4.6), door, C.glow, BUBBLE)
	U.motion(bubble, { Pulse = 3 })
	for _, side in { -1, 1 } do
		Kit.part(model, "DoorPearl", "Ball", Vector3.one * 2, at * CFrame.new(side * 6.4, 1, -16.8), C.pearl)
	end

	-- Inside: shell lamps between the windows, crystals at the wall, a round light on the floor
	for index, degrees in { 35, 87, 272, 325 } do
		local spot = U.around(at, degrees, 13.9, 5.4) * CFrame.Angles(math.rad(14), math.pi, 0)
		local hinge = scallop(model, spot, 3.2, if index % 2 == 0 then C.glow else C.lamp, NEON)
		if index % 2 == 0 then
			Kit.light(hinge, "Glow", 22, 0.8, C.glow)
		end
	end
	for index, degrees in { 48, 130, 215, 312 } do
		local spot = U.around(at, degrees, 12.4, 0)
		local tone = if index % 2 == 0 then C.lilac else C.pink
		Kit.part(model, "Crystal", "Egg", v3(1.8, 5.4, 1.8), spot * U.tilt(-8, 0, 10) * CFrame.new(0, 2, 0), tone)
		Kit.part(model, "Crystal", "Egg", v3(1.4, 3.6, 1.4), spot * U.tilt(0, 0, -24) * CFrame.new(0, 1.4, 0), Kit.mix(tone, C.white, 0.4))
	end
	for index = 1, 5 do -- drops of sugar on the ceiling: inner ball radius 15, so at 6 from the axis it is 13.7 high
		local out = if index == 1 then 0 else 7
		local long = rng:NextNumber(3, 5.4)
		local ceiling = math.sqrt(15 * 15 - out * out)
		Kit.part(model, "Drop", "Egg", v3(1.9, long, 1.9), U.around(at, index * 90, out, ceiling - long * 0.3), Kit.mix(ROCK, C.white, 0.45))
	end
	local pool = Kit.part(model, "LightPool", "Upright", v3(9, 0.3, 9), at * CFrame.new(0, 0.06, 0), Kit.mix(C.glow, C.white, 0.35), { material = Enum.Material.Neon, transparency = 0.35 })
	U.motion(pool, { Pulse = 5 })
	U.hoop(model, "PoolRing", 11, 1, 0.5, at * CFrame.new(0, 0.16, 0), C.cream)
	chest(model, at * CFrame.new(0, 0, 19.6))

	-- Outside: swollen rock and weed, so it does not look like a ball
	for index, degrees in { 28, 88, 128, 156, 204, 228, 273, 332 } do
		local low = v3(rng:NextNumber(7, 11), rng:NextNumber(7, 15), 7)
		Kit.part(model, "Cheek", "Egg", low, U.around(at, degrees, 19.2, 0.6), Kit.mix(ROCK, C.pearl, (index % 3) * 0.2))
	end
	for index = 1, 4 do
		local wide = rng:NextNumber(7, 11)
		Kit.part(model, "TopRock", "Egg", v3(wide, 4.4, wide * 0.8), U.around(at, index * 90 + 20, 6.4, 16.2), Kit.mix(ROCK, C.pearl, 0.15 * index))
	end
	for index = 1, 6 do
		local spot = U.around(at, index * 60 + 12, 23, -0.6)
		local weed = Kit.part(model, "Weed", "Egg", v3(1.5, rng:NextNumber(6, 11), 0.8), spot * U.tilt(rng:NextNumber(-9, 9), 0, 0) * CFrame.new(0, 3, 0), if index % 2 == 0 then C.forest else C.field)
		weed.PivotOffset = CFrame.new(0, -3, 0)
		U.motion(weed, { Sway = 9 })
	end
	U.point(model, "DoorOutside", at * CFrame.new(0, 1, -21))
	U.point(model, "TreasureNook", at * CFrame.new(0, 1, 16.4))
	U.point(model, "RoomCenter", at * CFrame.new(0, 1, 0))
	return U.finish(model, floor, at)
end

-- A giant scallop stands on the shore like a stage shell; under it the steps go down.
function Grotto.entrance(parent: Instance, at: CFrame, opts: U.Options?): Model
	local drop = opts and opts.height or 12
	local model = Kit.model(parent, "GrottoEntrance")
	local count = math.ceil(drop)
	local rise, run = drop / count, 1.7
	local long = count * run

	local sill = Kit.part(model, "Sill", "Upright", v3(17, 1.2, 17), at * CFrame.new(0, -0.55, -5.5), C.sand, SOLID)
	U.ground(sill)
	for index = 1, count do
		local step = Kit.part(model, string.format("Step_%02d", index), "Block", v3(9, 1.6, run + 0.3), at * CFrame.new(0, -index * rise - 0.8, 2 + (index - 0.5) * run), if index % 2 == 0 then C.cream else C.sand, SOLID)
		U.ground(step)
	end
	for _, side in { -1, 1 } do
		-- Walls of the stairwell, open to the top; the shell covers its first half.
		Kit.part(model, "Well", "Block", v3(2, drop + 3.4, long + 1), at * CFrame.new(side * 5.5, -drop / 2 + 0.7, 2.5 + long / 2), ROCK, SOLID)
		U.rod(model, "WellEdge", (at * CFrame.new(side * 5.5, 2.4, 2)).Position, (at * CFrame.new(side * 5.5, 2.4, 3 + long)).Position, 2.6, Kit.mix(ROCK, C.pearl, 0.4))
		for index = 1, 3 do
			local lamp = Kit.part(model, "StepLamp", "Ball", Vector3.one, at * CFrame.new(side * 4.4, -index * drop / 4 + 2.6, 2 + index * long / 4), C.glow, NEON)
			U.motion(lamp, { Pulse = 2.4 + index * 0.4 })
		end
		Kit.part(model, "Pearl", "Ball", Vector3.one * 3.4, at * CFrame.new(side * 7, 1.2, -1.2), C.pearl, SOLID)
	end
	-- Shell: nine ribs fan out from a point behind the stairs and lean forward over them.
	local root = at * CFrame.new(0, 0.5, 9.5) * U.tilt(-24, 0, 0)
	for index = -4, 4 do
		local rib = root * U.tilt(0, 0, index * 20) * CFrame.new(0, 9, 0)
		local size = v3(5.4, 17.5 - math.abs(index) * 0.8, 3.2)
		Kit.part(model, "Rib", "Egg", size, rib, if index % 2 == 0 then C.pink else C.cream)
	end
	for _, side in { -1, 1 } do
		Kit.part(model, "ShellEar", "Egg", v3(7, 5, 4), root * CFrame.new(side * 6.4, 1, 0.4), C.raspberry)
	end
	U.point(model, "EntranceTop", at * CFrame.new(0, 1, -5))
	U.point(model, "EntranceFoot", at * CFrame.new(0, -drop, 2 + long) * CFrame.Angles(0, math.pi, 0)) -- looks further down the way
	return U.finish(model, sill, at)
end

-- Glass tube on the bottom of the lake. 7 parts per piece of 8 studs. Turn at most 18 degrees per joint.
function Grotto.tunnel(parent: Instance, points: { Vector3 }, rng: Random, opts: U.Options?): Model
	local model = Kit.model(parent, "BubbleTunnel")
	local line = Big.curve(points, 8)
	local first: Part? = nil
	local tone = { C.pink, C.cream, C.lilac }
	for index = 1, #line do
		local ahead, behind = line[math.min(index + 1, #line)], line[math.max(index - 1, 1)]
		local joint = CFrame.lookAt(line[index], line[index] + (ahead - behind)) * CFrame.new(0, 4, 0)
		U.hoop(model, string.format("Hoop_%02d", index), 14.6, 1.3, 2.2, joint * U.tilt(90, 0, 0), tone[index % #tone + 1])
	end
	for index = 1, #line - 1 do
		local a, b = line[index], line[index + 1]
		local frame, long = CFrame.lookAt((a + b) / 2, b), (b - a).Magnitude
		local floor = Kit.part(model, string.format("Floor_%02d", index), "Block", v3(9.8, 1, long + 1), frame * CFrame.new(0, -0.5, 0), if index % 2 == 0 then C.sand else C.cream, SOLID)
		U.ground(floor)
		first = first or floor
		-- Drawn: tube 13 outside, 12.2 inside, 8 long, everything lower than -3.9 is cut away.
		local tube = U.carved(model, string.format("Tube_%02d", index), "GlassTube", { { shape = "Front", size = v3(13, 13, 8), at = CFrame.identity } }, {
			{ shape = "Front", size = v3(12.2, 12.2, 9), at = CFrame.identity },
			{ shape = "Block", size = v3(20, 6, 9), at = CFrame.new(0, -6.9, 0) },
		}, v3(1, 1, (long + 0.6) / 8), frame * CFrame.new(0, 4, 0), C.water, GLASS)
		if tube == nil then
			for _, degrees in { -72, -36, 0, 36, 72 } do
				Kit.part(model, "Pane", "Block", v3(4, 0.4, long), frame * CFrame.new(0, 4, 0) * U.tilt(0, 0, degrees) * CFrame.new(0, 6.2, 0), C.water, GLASS)
			end
		end
		for _, side in { -1, 1 } do
			Kit.part(model, "TubeWall", "Block", v3(0.8, 9, long + 0.6), frame * CFrame.new(side * 5.5, 4.5, 0), C.water, HIDDEN)
		end
		local lamp = Kit.part(model, "FloorPearl", "Ball", Vector3.one * 1.1, frame * CFrame.new(if index % 2 == 0 then 4.3 else -4.3, 0.3, 0), C.glow, NEON)
		U.motion(lamp, { Pulse = rng:NextNumber(2.4, 3.4) })
	end
	U.point(model, "TunnelStart", CFrame.lookAt(line[1], line[2]))
	U.point(model, "TunnelEnd", CFrame.lookAt(line[#line], line[#line] * 2 - line[#line - 1]))
	return U.finish(model, first :: Part, CFrame.lookAt(line[1], line[2]))
end

Grotto.build = Grotto.room
Grotto.scallop = scallop

return Grotto
