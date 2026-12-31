--!strict
-- The room behind the falls: a round cave with a curtain of water as a door. Stands alone or sits in a cliff.
--
-- DIMENSIONS
--   inside        ball of 32, centre 2 above the floor: floor 31.7 wide, ceiling 18
--   shell         ball of 40, cut flat 1.5 below the floor
--   main door     front (-Z), 11 wide, 11.6 high (round top), curtain of 5 soft strands with gaps to look through
--   second exit   yaw 118 (left behind, +Z and -X side), 9 wide, 9.6 high; opts.exit = false closes it
--   SpotDisc      flat, 14 wide, 0.4 high, centre (0, 0, 4), free height 15
--   nook          right behind, 2 stones and a shelf 2.4 high
--
-- WORKED EXAMPLE: the ceiling over the disc. At z = 4 the inner ball reaches up to 2 + sqrt(16^2 - 4^2) = 17.5. Disc rim at z = 11:
-- 2 + sqrt(256 - 121) = 13.6, still twice a player.
--
-- COLLISION: the shell needs PreciseConvexDecomposition, people walk inside it. Without CSG 12 wall stones and
-- 7 roof stones build the same room.

local Forms = require(script.Parent.Forms)
local Cliff = require(script.Parent.Cliff)
local Props = require(script.Parent.Props)

local C, ROCK, SOLID, NEON = Forms.C, Forms.ROCK, Forms.SOLID, Forms.NEON
local Kit = Forms.Kit
local v3 = Vector3.new

local EXIT_YAW = 118
local WALL = Kit.mix(C.grotto, C.violet, 0.35)

export type RoomOptions = { exit: boolean?, outside: boolean?, seed: number? }

local Room = {}

local function cutter(shape: Enum.PartType, size: Vector3, at: CFrame): Part
	local part = Instance.new("Part")
	part.Shape = shape
	part.Anchored = true
	part.Size = size
	part.CFrame = at
	return part
end

-- Round-topped doorway as cutters, `wide` across, running outwards from the middle of the room.
local function doorCutters(frame: CFrame, wide: number, straight: number): { Part }
	local lying = CFrame.Angles(0, math.pi / 2, 0)
	return {
		cutter(Enum.PartType.Block, v3(wide, straight + 0.4, 24), frame * CFrame.new(0, straight / 2, -14)),
		cutter(Enum.PartType.Cylinder, v3(24, wide, wide), frame * CFrame.new(0, straight + 0.2, -14) * lying),
	}
end

local function shell(model: Model, at: CFrame, exit: boolean): BasePart
	-- Cut in local space around the middle of the ball, then moved: the first part keeps its axes.
	local floor = CFrame.new(0, -2, 0)
	local main = cutter(Enum.PartType.Ball, Vector3.one * 40, CFrame.identity)
	local others = {
		cutter(Enum.PartType.Ball, Vector3.one * 32, CFrame.identity),
		cutter(Enum.PartType.Block, v3(44, 24, 44), CFrame.new(0, -3.5 - 12, 0)),
	}
	for _, part in doorCutters(floor, 11, 6.1) do
		table.insert(others, part)
	end
	if exit then
		for _, part in doorCutters(floor * CFrame.Angles(0, math.rad(EXIT_YAW), 0), 9, 5.1) do
			table.insert(others, part)
		end
	end
	local made = Forms.cut(main, others, Enum.CollisionFidelity.PreciseConvexDecomposition)
	if made then
		made.Name = "RoomShell"
		made.UsePartColor = true
		made.SmoothingAngle = 40
		made.Color = WALL
		made.Material = Enum.Material.SmoothPlastic
		made.Anchored = true
		made.CanCollide = true
		made.CanQuery = true
		made.CanTouch = false
		made.CastShadow = true
		-- The result keeps its own middle as origin; its place is relative to the middle of the ball.
		made.CFrame = at * CFrame.new(0, 2, 0) * made.CFrame
		made.Parent = model
		return made
	end
	-- Parts only: a ring of stones with two gaps and a flat dome of cakes.
	local first: BasePart? = nil
	for index = 1, 12 do
		local yaw = index * 30
		if yaw % 360 ~= 0 and not (exit and math.abs(yaw - EXIT_YAW) < 14) then
			local place = at * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.new(0, 6, -17.6)
			local wall = Forms.loaf(model, "RoomWall", v3(12, 15, 6), place, Kit.mix(WALL, ROCK.dark, index % 3 * 0.2), SOLID)
			first = first or wall
		end
	end
	for index = 1, 6 do
		local place = at * CFrame.Angles(0, math.rad(index * 60), 0) * CFrame.new(0, 15.6, -10)
		Forms.loaf(model, "RoomRoof", v3(18, 5, 17), place * CFrame.Angles(math.rad(-24), 0, 0), WALL, SOLID)
	end
	Forms.cake(model, "RoomRoof", v3(20, 5, 20), at * CFrame.new(0, 20, 0), WALL, SOLID)
	return first :: BasePart
end

-- Open shell to sit in: a round cushion and a fan of five ribs. 6 parts.
local function shellSeat(model: Model, at: CFrame, color: Color3, index: number)
	Forms.cake(model, "SeatCushion", v3(5, 1.8, 4.6), at * CFrame.new(0, 0.7, 0), C.cream, SOLID)
	for rib = 1, 5 do
		local lean = math.rad((rib - 3) * 24)
		local tall = 5.4 - math.abs(rib - 3) * 0.7
		local place = at * CFrame.new(0, 0.9, 1.5) * CFrame.Angles(math.rad(-14), 0, 0) * CFrame.Angles(0, 0, lean) * CFrame.new(0, tall * 0.44, 0)
		Forms.egg(model, "SeatShell", v3(2.1, tall, 1.3), place, if rib % 2 == 0 then Kit.mix(color, C.white, 0.4) else color)
	end
	Forms.point(model, string.format("SeatPoint_%02d", index), at * CFrame.new(0, 1.8, -0.2))
end

function Room.behindRoom(parent: Instance, at: CFrame, opts: RoomOptions?): Model
	local options: RoomOptions = opts or {}
	local rng = Forms.rng((options.seed or 1) * 31)
	local model = Forms.model(parent, "BehindTheFalls")
	local exit = options.exit ~= false
	local body = shell(model, at, exit)
	local function around(yaw: number, away: number, y: number): CFrame
		return at * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.new(0, y, -away)
	end

	Forms.cake(model, "RoomFloor", v3(35, 2.4, 35), at * CFrame.new(0, -1.05, 0), Kit.mix(C.grotto, C.pearl, 0.45), SOLID)
	local disc = Kit.part(model, "SpotDisc", "Upright", v3(14, 0.4, 14), at * CFrame.new(0, 0.2, 4), C.pearl, SOLID)
	disc.CastShadow = false
	Kit.part(model, "SpotGlow", "Upright", v3(15.2, 0.24, 15.2), at * CFrame.new(0, 0.17, 4), C.glow, NEON)

	-- Doorway: a rounded frame of stones outside, water in front of it.
	for index = 1, 7 do
		local angle = math.rad((index - 1) * 30)
		local x, y = -math.cos(angle) * 7.6, 5.4 + math.sin(angle) * 8
		local size = v3(5.4, 5.6, 5.6)
		local place = at * CFrame.new(x, y, -18.4) * CFrame.Angles(0, 0, angle * -1)
		Forms.loaf(model, "DoorStone", size, place, Forms.vary(Forms.ROCK_LIST[index % 3 + 1], rng, 0.05), SOLID)
	end
	for _, left in { -1, 1 } do
		Forms.loaf(model, "DoorStone", v3(5.4, 6.4, 6), at * CFrame.new(left * 8, 1.6, -18.6), ROCK.mid, SOLID)
	end
	for index = 1, 5 do
		local x = (index - 3) * 2.3
		local long = 11.8 - math.abs(index - 3) * 0.7 - (index % 2) * 0.8
		local look: Forms.Look = { transparency = if index % 2 == 0 then 0.25 else 0.4 }
		local color = if index % 2 == 0 then Kit.mix(C.water, C.white, 0.5) else C.water
		local place = at * CFrame.new(x, 12.4 - math.abs(index - 3) * 0.6 - long / 2, -20.2 - (index % 2) * 0.5)
		local strand = Forms.loaf(model, "CurtainStrand", v3(2.1, long, 0.9), place, color, look)
		strand.CastShadow = false
		Forms.move(strand, "Scroll", 12, 1.2, index / 5)
	end

	-- Ring of soft boulders where wall and floor meet; free at both doors.
	for index = 1, 11 do
		local yaw = index * 30 + rng:NextNumber(-5, 5)
		if not (exit and math.abs(yaw - EXIT_YAW) < 24) then
			local wide = rng:NextNumber(5, 8)
			local place = around(yaw, 15.2, wide * 0.18) * CFrame.Angles(0, rng:NextNumber(-0.3, 0.3), 0)
			local tone = if index % 2 == 0 then ROCK.dark else WALL
			Forms.loaf(model, "RoomStone", v3(wide, wide * 0.7, 4.6), place, Forms.vary(tone, rng, 0.05), SOLID)
		end
	end
	-- Soft stalactites, the long ones near the wall.
	for index = 1, 8 do
		local yaw = index * 45 + 20
		local away = if index % 2 == 0 then 10.5 else 6.5
		local ceiling = 2 + math.sqrt(256 - away * away)
		local long = if index % 2 == 0 then rng:NextNumber(5, 7) else rng:NextNumber(3, 4.4)
		local place = around(yaw, away, ceiling - long * 0.14)
		Forms.egg(model, "Stalactite", v3(3.6, long, 3.6), place, Forms.vary(if index % 3 == 0 then C.lilac else WALL, rng))
	end
	-- Three shell seats look at the disc.
	for index, yaw in { 62, 236, 300 } do
		local color = ({ C.pink, C.lilac, C.coral })[index]
		shellSeat(model, around(yaw, 11.6, 0) * CFrame.Angles(0, math.pi, 0), color, index)
	end
	-- Lamps: three stand, two hang.
	for index, yaw in { 36, 206, 326 } do
		Props.lampBubble(model, around(yaw, 13, 0), { variant = index % 2 + 1, seed = index })
	end
	for index, yaw in { 90, 270 } do
		Props.lampBubble(model, around(yaw, 7, 2 + math.sqrt(256 - 49) - 0.4), { variant = 3, scale = 1.2, seed = index })
	end
	-- Capsule nook, right behind: two stones, a shelf, a light seam.
	local nook = around(180, 14, 0)
	Forms.loaf(model, "NookStone", v3(4, 9, 4.6), nook * CFrame.new(-4.6, 3.4, 0), ROCK.mid, SOLID)
	Forms.loaf(model, "NookStone", v3(3.6, 7.4, 4.4), nook * CFrame.new(4.4, 2.8, 0.2), ROCK.light, SOLID)
	Forms.loaf(model, "NookStone", v3(10.4, 3.4, 4.8), nook * CFrame.new(-0.2, 8, -0.3), ROCK.dark, SOLID)
	Forms.loaf(model, "NookShelf", v3(6.4, 2.6, 4), nook * CFrame.new(0, 1.1, 0), C.pearl, SOLID)
	Forms.egg(model, "NookGlow", v3(5.4, 4.4, 0.6), nook * CFrame.new(0, 4.6, -1.6), C.glow, NEON)
	Forms.point(model, "CapsuleNook", nook * CFrame.new(0, 3.6, 0.4))
	-- Two pools of light.
	for index, yaw in { 60, 250 } do
		local carrier = Forms.point(model, `RoomLight{index}`, around(yaw, 7, 9))
		Kit.light(carrier, "Light", 26, 0.9, if index == 1 then C.glow else C.sunny)
	end

	if options.outside ~= false then -- standing alone the shell needs a rock coat
		for index = 1, 13 do
			local yaw = index * 26 + 6
			local free = yaw > 28 and yaw < 332 and not (exit and math.abs(yaw - EXIT_YAW) < 22)
			if free then
				local tall = rng:NextNumber(12, 18)
				local place = around(yaw, 19.4, tall * 0.4) * CFrame.Angles(math.rad(8), rng:NextNumber(-0.2, 0.2), 0)
				Forms.loaf(model, "RoomRock", v3(11.4, tall, 7), place, Forms.vary(Forms.ROCK_LIST[index % 3 + 1], rng, 0.05), SOLID)
			end
		end
		for index = 1, 5 do
			local place = around(index * 72, 9, 20.8) * CFrame.Angles(math.rad(-20), 0, 0)
			Forms.loaf(model, "RoomRock", v3(16, 6, 14), place, Forms.vary(ROCK.light, rng, 0.05), SOLID)
		end
		Forms.cake(model, "RoomGrass", v3(25, 5, 25), at * CFrame.new(0, 23.6, 0), C.grass, SOLID)
		for index = 1, 4 do
			local from = around(index * 90 + 40, 17.5, 22.4)
			Cliff.vine(model, from.Position, 9, from.LookVector, rng)
		end
	end
	Forms.point(model, "MainDoor", at * CFrame.new(0, 1, -22))
	if exit then
		Forms.point(model, "SecondExit", around(EXIT_YAW, 21, 1))
	end
	return Forms.finish(model, body, at)
end

return Room
