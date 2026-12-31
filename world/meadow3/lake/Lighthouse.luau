--!strict
-- Hero landmark of Sugar Lake: the Helter-Skelter Lighthouse on its rock spire.
-- The candy stripe of the tower is the way up: a ramp whose outer rim is the coral stripe. High up the ribbon lets go of
-- the tower, swings out and lands on the gallery from the side.
--
-- `at` = water surface in the middle of the spire. Front (-Z) is the jetty. Heights above the water:
--   spire      0 .. 40   drums 32 wide at the foot, 24.5 at the waist, 31 at the terrace; goes down to -depth (10)
--   stairs     1.6 .. 40 radius 18, 450 degrees, 6 wide, steps of 0.96; ledges at 11.2 and 23.7
--   house rock 0 .. 23.7 radius 29.5, on the right-hand side, house 10 wide
--   tower      40 .. 68  15 wide at the foot, 11.8 at the gallery
--   ribbon     40 .. 68  720 degrees, centre radius 9 then 12.4, 3.8 wide
--   gallery    68        20 wide, rail 3.2
--   lamp room  68 .. 76.5, roof up to 84, star knob 86
--
-- Worked example, step 1 of the stairs: angle 5 degrees, radius 18, top 1.6. around(at, 5, 18, 1.6) = at * (-1.57, 1.6,
-- -17.93): left of the front, 18 from the axis. The step is 3 high, so its middle lies 1.5 lower. Its X axis runs along the
-- circle, so X is the length (3.5) and Z the width (6): it reaches from radius 15 to 21.
-- Worked example, headroom: the ribbon climbs 28 in 720 degrees = 14 per turn. Over the terrace door (150 degrees after the
-- start) hangs the next turn 14 higher, minus skirt 1.6 = 12.4 free. The last 170 degrees are lower than 6.6 below the
-- gallery, that is why they run outside of it: inner edge 12.4 - 1.9 = 10.5, gallery edge 10.

local Kit = require(script.Parent.Parent.Parent.Kit)
local U = require(script.Parent.Util)

local v3 = Vector3.new
local C = U.C
local SOLID, HIDDEN, NEON = U.SOLID, U.HIDDEN, U.NEON

local Lighthouse = {}

local TERRACE, GALLERY = 40, 68
local STEP_RADIUS, STEP_WIDTH = 18, 6
local RIBBON_START, RIBBON_TURN = 150, 720
local GALLERY_RADIUS = 10

-- Rock: top of each drum, its diameter, its colour
local DRUMS = {
	{ top = -1, wide = 32.5, tone = 0.1 },
	{ top = 5, wide = 32, tone = 0.45 },
	{ top = 12, wide = 30.5, tone = 0 },
	{ top = 16, wide = 28.5, tone = 0.7 },
	{ top = 24, wide = 27, tone = 0.2 },
	{ top = 28, wide = 24.5, tone = 0.7 },
	{ top = 34, wide = 26, tone = 0 },
	{ top = 39, wide = 29, tone = 0.35 },
}

local function rockTone(tone: number): Color3
	return Kit.mix(C.stone, C.pearl, tone)
end

local function spire(model: Model, at: CFrame, depth: number, rng: Random): Part
	local from = -depth
	local first: Part? = nil
	for index, drum in DRUMS do
		local height = drum.top - from
		-- The drums do not sit exactly above each other.
		local shift = if index == 1 then CFrame.identity else CFrame.new(rng:NextNumber(-0.6, 0.6), 0, rng:NextNumber(-0.6, 0.6))
		local band = U.band(model, `Rock_0{index}`, drum.wide, height, at * shift * CFrame.new(0, from + height / 2, 0), rockTone(drum.tone), 1.05)
		first = first or band
		-- Cheeks: the band swells here and there, so it reads as grown rock and not as a stack of discs.
		if index > 1 then
			local turn = rng:NextNumber(0, 360)
			for cheek = 1, 3 do
				local wide = rng:NextNumber(9, 14)
				local size = v3(wide, height * rng:NextNumber(1.15, 1.5), 7)
				local spot = U.around(at * shift, turn + cheek * 120 + rng:NextNumber(-25, 25), drum.wide / 2 - 2.6, from + height * rng:NextNumber(0.4, 0.55))
				Kit.part(model, "Cheek", "Egg", size, spot, rockTone(math.clamp(drum.tone + rng:NextNumber(-0.08, 0.08), 0, 1)))
			end
		end
		from = drum.top
	end
	-- Buttresses break the round outline of the foot.
	for index, degrees in { 38, 78, 118, 192, 226, 318 } do
		local size = v3(rng:NextNumber(9, 12), rng:NextNumber(13, 24), rng:NextNumber(8, 10))
		local rock = Kit.part(model, `Buttress_0{index}`, "Egg", size, U.around(at, degrees, 13.4, 0.5), rockTone(rng:NextNumber(0.1, 0.5)))
		if index % 2 == 0 then
			Kit.part(model, "Moss", "Egg", v3(size.X * 0.7, 2.4, size.Z * 0.75), rock.CFrame * CFrame.new(0, size.Y * 0.46, 0), C.forest)
		end
	end
	-- Terrace: lawn with soft drips over the edge. The stairs arrive at 90 degrees, no drip there.
	local lawn = Kit.part(model, "Terrace", "Upright", v3(30.5, 2, 30.5), at * CFrame.new(0, TERRACE - 1, 0), C.grass, SOLID)
	U.ground(lawn)
	for index = 1, 11 do
		local degrees = 112 + index * 28
		local size = v3(rng:NextNumber(7.5, 9.5), rng:NextNumber(3.4, 6.5), 3.6)
		Kit.part(model, `Drip_{index}`, "Egg", size, U.around(at, degrees, 14.2, TERRACE - 1.75), C.grass)
	end
	-- A little garden on the terrace, away from the stairs (90) and the start of the ribbon (150).
	for _, spot in { { 20, 13, 3.4 }, { 36, 12.6, 2.2 }, { 232, 12.8, 3 }, { 250, 13.2, 2 }, { 318, 12.8, 2.8 } } do
		local bush = v3(spot[3], spot[3] * 0.8, spot[3])
		Kit.part(model, "GardenBush", "Egg", bush, U.around(at, spot[1], spot[2], TERRACE + spot[3] * 0.25), if spot[3] > 2.5 then C.field else C.pink)
	end
	return first :: Part
end

-- Height of the walk on the spire: the two ledges are level, the rest climbs evenly.
local LEDGES = { { from = 100, to = 140, y = 11.2 }, { from = 245, to = 290, y = 23.7 } }

local function stairs(model: Model, at: CFrame, rng: Random)
	-- 90 degrees at 1.6 .. 11.2, then 105 at .. 23.7, then 160 at .. 40
	local flights = {
		{ from = 8, to = 100, low = 1.6, high = 11.2, count = 10 },
		{ from = 140, to = 245, low = 11.2, high = 23.7, count = 13 },
		{ from = 290, to = 446, low = 23.7, high = 40, count = 17 },
	}
	local posts: { Vector3 } = {}
	for flightIndex, flight in flights do
		local span = (flight.to - flight.from) / flight.count
		local rise = (flight.high - flight.low) / flight.count
		-- Outer edge radius 21: a step of `span` degrees is 21 * tan(span / 2) * 2 long there, plus overlap.
		local long = 2 * 21 * math.tan(math.rad(span / 2)) + 0.25
		for index = 1, flight.count do
			local degrees = flight.from + (index - 0.5) * span
			local y = flight.low + index * rise
			local top = U.around(at, degrees, STEP_RADIUS, y)
			local tone = if index % 2 == 0 then C.cream else Kit.mix(C.cream, C.sand, 0.7)
			local step = Kit.part(model, `Step_{flightIndex}_{index}`, "Block", v3(long, 3, STEP_WIDTH), top * CFrame.new(0, -1.5, 0), tone, SOLID)
			U.ground(step)
			if index % 3 == 2 then
				local post = U.around(at, degrees, STEP_RADIUS + 2.6, y)
				Kit.part(model, "Post", "Upright", v3(0.8, 3.4, 0.8), post * CFrame.new(0, 1.5, 0), C.coral, SOLID)
				table.insert(posts, (post * CFrame.new(0, 2.9, 0)).Position)
			end
		end
		-- Rope along this flight.
		for index = 1, #posts - 1 do
			U.rod(model, "Rope", posts[index], posts[index + 1], 0.4, C.white)
		end
		table.clear(posts)
	end
	-- Under the stairs grow supports out of the rock, so nothing floats.
	for index = 1, 9 do
		local degrees = 25 + index * 44
		local y = if degrees < 100 then 1.6 + (degrees - 8) / 92 * 9.6
			elseif degrees < 140 then 11.2
			elseif degrees < 245 then 11.2 + (degrees - 140) / 105 * 12.5
			elseif degrees < 290 then 23.7
			else 23.7 + (degrees - 290) / 156 * 16.3
		Kit.part(model, `Bracket_0{index}`, "Egg", v3(5, 5, 9.5), U.around(at, degrees, 15.2, y - 3.4), rockTone(rng:NextNumber(0, 0.4)))
	end
end

local function ledges(model: Model, at: CFrame)
	-- First ledge: a shelf with a bench that looks out over the lake.
	local first = LEDGES[1]
	local shelf = U.around(at, 120, 17.5, first.y)
	local floor = Kit.part(model, "LedgeOne", "Upright", v3(14, 3, 14), shelf * CFrame.new(0, -1.45, 0), C.grass, SOLID)
	U.ground(floor)
	Kit.part(model, "LedgeOneRock", "Egg", v3(13.6, 11, 13.6), shelf * CFrame.new(0, -5.8, 0), rockTone(0.3))
	Kit.part(model, "Bench", "Block", v3(5, 0.7, 1.8), shelf * CFrame.new(0, 1.6, -3.4), C.peach, SOLID)
	for _, x in { -1.7, 1.7 } do
		Kit.part(model, "BenchLeg", "Upright", v3(1.1, 1.4, 1.1), shelf * CFrame.new(x, 0.7, -3.4), C.pink)
	end
	U.lantern(model, shelf * CFrame.new(-5, 0, -2.2), 5.5, C.bark, C.raspberry, true)
	U.point(model, "RestLedge1", shelf * CFrame.new(0, 0.5, 0))
end

-- A shoulder of rock beside the spire carries the house of the keeper. Door looks to the stairs.
local function house(model: Model, at: CFrame, depth: number, rng: Random)
	local y = LEDGES[2].y
	local base = U.around(at, 267, 28, 0)
	local from = -depth
	for index, part in { { top = 1, wide = 16, tone = 0 }, { top = 7, wide = 17, tone = 0.4 }, { top = 13, wide = 14.5, tone = 0 }, { top = 17, wide = 13, tone = 0.7 }, { top = y - 1.5, wide = 15.5, tone = 0.2 } } do
		local height = part.top - from
		U.band(model, `Shoulder_0{index}`, part.wide, height, base * CFrame.new(0, from + height / 2, 0), rockTone(part.tone), 1.06)
		from = part.top
	end
	local yard = Kit.part(model, "LedgeTwo", "Upright", v3(18, 1.8, 18), base * CFrame.new(0, y - 0.9, 0), C.grass, SOLID)
	U.ground(yard)
	-- The bridge of lawn between shoulder and stairs.
	local neck = Kit.part(model, "LedgeTwoNeck", "Block", v3(14, 1.7, 8), U.around(at, 267, 18.5, y - 0.91), C.grass, SOLID)
	U.ground(neck)
	Kit.part(model, "NeckRock", "Egg", v3(14, 9, 12), U.around(at, 267, 17, y - 5.4), rockTone(0.2))

	-- Pod house: 10 wide, 9 high. Its front (-Z) looks at the tower, so it is turned round.
	local pod = base * CFrame.new(0, y, -2.6) * CFrame.Angles(0, math.pi, 0)
	Kit.part(model, "PodBody", "Egg", v3(10, 12, 10), pod * CFrame.new(0, 2.6, 0), C.cream)
	Kit.part(model, "PodSolid", "Upright", v3(8.6, 7, 8.6), pod * CFrame.new(0, 3.5, 0), C.cream, HIDDEN)
	U.dome(model, "PodRoof", v3(11.6, 5.4, 11.6), pod * CFrame.new(0, 5, 0), C.raspberry)
	Kit.part(model, "PodRoofRim", "Upright", v3(11.9, 0.9, 11.9), pod * CFrame.new(0, 5, 0), C.pink)
	Kit.part(model, "PodRoofTip", "Ball", Vector3.one * 1.7, pod * CFrame.new(0, 10.6, 0), C.cream)
	Kit.part(model, "PodChimney", "Upright", v3(1.5, 4, 1.5), pod * CFrame.new(3, 9, 1.4) * U.tilt(0, 0, -8), C.lilac)
	Kit.part(model, "PodDoorFrame", "Front", v3(4.6, 4.6, 0.8), pod * CFrame.new(0, 2.5, -4.7), C.pink)
	Kit.part(model, "PodDoor", "Front", v3(3.6, 3.6, 0.9), pod * CFrame.new(0, 2.4, -4.8), C.violet)
	Kit.part(model, "PodStep", "Egg", v3(5, 0.8, 3), pod * CFrame.new(0, 0.1, -6), C.stone)
	for _, side in { -1, 1 } do
		local window = pod * CFrame.Angles(0, math.rad(side * 48), 0) * CFrame.new(0, 3, -4.75)
		Kit.part(model, "PodWindowRim", "Front", v3(2.6, 2.6, 0.7), window, C.pink)
		local glass = Kit.part(model, "PodWindow", "Front", v3(1.9, 1.9, 0.9), window, C.lamp)
		Kit.glowsAtNight(glass, C.lamp)
	end
	for index = 1, 4 do
		local wide = rng:NextNumber(2, 3.4)
		local spot = U.around(base, 60 + index * 55, 7.6, y + 0.5)
		Kit.part(model, "Bush", "Egg", v3(wide, wide * 0.8, wide), spot, if index % 2 == 0 then C.field else C.forest)
	end
	U.lantern(model, U.around(at, 245, 22.5, y), 5.5, C.bark, C.raspberry, true)
	U.point(model, "RestLedge2", U.around(at, 267, 19, y + 0.5))
	U.point(model, "KeeperDoor", pod * CFrame.new(0, 1.5, -7))
end

-- Frame on the floor of the ribbon, `turned` degrees after its start.
local function ribbonPoint(at: CFrame, turned: number): Vector3
	local swing = math.clamp((turned - 440) / 110, 0, 1)
	swing = swing * swing * (3 - 2 * swing)
	local radius = 9.1 + 3.3 * swing
	local y = TERRACE + (GALLERY - TERRACE) * math.clamp(turned / RIBBON_TURN, 0, 1)
	return U.around(at, RIBBON_START + turned, radius, y).Position
end

local function tower(model: Model, at: CFrame)
	-- A tall egg, cut off below and above, gives a perfectly smooth taper in one part.
	-- Half width at height h over the terrace: 7.5 * sqrt(1 - (h / 45)^2), at the gallery (28) = 5.9.
	-- Drawn as a ball of radius 1: 28 / 45 = 0.622 is where the lid is cut.
	local shell = U.carved(model, "TowerShell", "LighthouseTower", { { shape = "Ball", size = Vector3.one * 2, at = CFrame.identity } }, {
		{ shape = "Block", size = v3(3, 2, 3), at = CFrame.new(0, -1, 0) },
		{ shape = "Block", size = v3(3, 2, 3), at = CFrame.new(0, 1.622, 0) },
	}, v3(7.5, 45, 7.5), at * CFrame.new(0, TERRACE, 0), C.cream, SOLID, Enum.CollisionFidelity.Hull)
	if shell == nil then
		for index, wide in { 14.9, 14.3, 13.4, 12.2 } do
			Kit.part(model, `TowerShell_0{index}`, "Upright", v3(wide, 7.05, wide), at * CFrame.new(0, TERRACE + index * 7 - 3.5, 0), C.cream, SOLID)
		end
	end
	-- Sugar ring at the foot, coral ring under the gallery.
	Kit.part(model, "TowerFoot", "Upright", v3(16.2, 1.6, 16.2), at * CFrame.new(0, TERRACE + 0.6, 0), C.pink)

	local pieces = 48
	for index = 1, pieces do
		local a = ribbonPoint(at, (index - 1) / pieces * RIBBON_TURN)
		local b = ribbonPoint(at, index / pieces * RIBBON_TURN)
		local frame = CFrame.lookAt((a + b) / 2, b)
		local long = (b - a).Magnitude * 1.23 -- the outer edge is longer than the middle: (9.1 + 1.9) / 9.1 = 1.21
		local floor = Kit.part(model, string.format("Ribbon_%02d", index), "Block", v3(3.9, 1, long), frame * CFrame.new(0, -0.5, 0), Kit.mix(C.cream, C.pink, 0.45), SOLID)
		U.ground(floor)
		-- Going up means turning left, so the outside is on the right (+X of the frame).
		local rim = frame * CFrame.new(1.9, 0.2, 0)
		Kit.part(model, string.format("Stripe_%02d", index), "Block", v3(0.8, 3.6, long), rim, C.coral, SOLID)
	end
	-- Where the ribbon has left the tower it needs a low rim on the inside too.
	for index = 31, pieces - 2 do -- the last two stay open, there the gallery begins
		local a = ribbonPoint(at, (index - 1) / pieces * RIBBON_TURN)
		local b = ribbonPoint(at, index / pieces * RIBBON_TURN)
		local rim = CFrame.lookAt((a + b) / 2, b) * CFrame.new(-1.8, 0.5, 0)
		Kit.part(model, "InnerRim", "Block", v3(0.5, 2.2, (b - a).Magnitude + 0.1), rim, C.pink, SOLID)
	end
	-- Curled arms hold the part that swings free.
	for index = 1, 5 do
		local turned = 520 + (index - 1) * 45
		local out = ribbonPoint(at, turned) - Vector3.yAxis * 1.1
		local wall = U.around(at, RIBBON_START + turned, 5, 0).Position
		local foot = v3(wall.X, out.Y - 4.5, wall.Z)
		U.rod(model, `Arm_0{index}`, foot, out, 1.2, C.raspberry)
		Kit.part(model, "ArmKnob", "Ball", Vector3.one * 2, CFrame.new(out), C.pink)
	end

	-- Door and windows. The door stands where the ribbon starts, under 12 studs of air.
	local door = U.around(at, 100, 7.3, TERRACE)
	Kit.part(model, "DoorFrame", "Front", v3(5.6, 5.6, 1), door * CFrame.new(0, 3, 0), C.raspberry)
	Kit.part(model, "DoorFrameLow", "Block", v3(5.6, 3, 1), door * CFrame.new(0, 1.5, 0), C.raspberry)
	Kit.part(model, "Door", "Front", v3(4.4, 4.4, 1.2), door * CFrame.new(0, 3, -0.05), C.violet)
	Kit.part(model, "DoorLow", "Block", v3(4.4, 2.9, 1.2), door * CFrame.new(0, 1.45, -0.05), C.violet)
	Kit.part(model, "DoorKnob", "Ball", Vector3.one * 0.7, door * CFrame.new(1.3, 2.7, -0.75), C.lamp)
	for index, spot in { { 0, 10 }, { 180, 8 }, { 60, 20 }, { 300, 17 }, { 215, 21 } } do
		local degrees, h = spot[1], spot[2]
		local radius = 7.5 * math.sqrt(1 - (h / 45) ^ 2)
		local frame = U.around(at, degrees, radius - 0.1, TERRACE + h)
		Kit.part(model, `WindowRim_0{index}`, "Front", v3(3.6, 3.6, 0.7), frame, C.pink)
		local glass = Kit.part(model, `Window_0{index}`, "Front", v3(2.6, 2.6, 1), frame, C.lamp)
		Kit.glowsAtNight(glass, C.lamp)
	end
end

local function crown(model: Model, at: CFrame)
	Kit.part(model, "GalleryPillow", "Egg", v3(18.6, 6, 18.6), at * CFrame.new(0, GALLERY - 3.1, 0), C.pink)
	local deck = Kit.part(model, "Gallery", "Upright", v3(GALLERY_RADIUS * 2, 1.4, GALLERY_RADIUS * 2), at * CFrame.new(0, GALLERY - 0.7, 0), C.cream, SOLID)
	U.ground(deck)
	-- The ribbon arrives at 150 + 720 = 870 = 150 degrees. A small landing joins it, the rail stays open there.
	local arrival = U.around(at, RIBBON_START + 3, 11.6, GALLERY - 0.72)
	local landing = Kit.part(model, "Landing", "Block", v3(5, 1.4, 5.6), arrival, C.cream, SOLID)
	U.ground(landing)
	Kit.part(model, "LandingRail", "Block", v3(5, 3, 0.8), arrival * CFrame.new(0, 2, -2.6), C.coral, SOLID)
	Kit.part(model, "LandingRailEnd", "Block", v3(0.8, 3, 4.4), arrival * CFrame.new(-2.5, 2, -0.7), C.coral, SOLID)
	for index = 1, 14 do -- posts every 24 degrees; the gap of 24 degrees around 150 is the way in
		local degrees = RIBBON_START + 12 + (index - 1) * 336 / 13
		local post = U.around(at, degrees, 9.3, GALLERY)
		Kit.part(model, "RailPost", "Upright", v3(0.9, 3.2, 0.9), post * CFrame.new(0, 1.6, 0), C.white)
		if index < 14 then
			local after = U.around(at, degrees + 336 / 13, 9.3, GALLERY)
			local a, b = (post * CFrame.new(0, 3.2, 0)).Position, (after * CFrame.new(0, 3.2, 0)).Position
			U.rod(model, "Rail", a, b, 0.8, C.coral)
			local guard = CFrame.lookAt((a + b) / 2, b) * CFrame.new(0, -1.5, 0)
			Kit.part(model, "RailGuard", "Block", v3(0.4, 3.4, (b - a).Magnitude + 0.3), guard, C.white, HIDDEN)
		end
	end

	-- Lamp room: 7.6 wide
	Kit.part(model, "LampFoot", "Upright", v3(8.6, 1.4, 8.6), at * CFrame.new(0, GALLERY + 0.7, 0), C.raspberry, SOLID)
	for index = 1, 6 do
		local pillar = U.around(at, index * 60, 3.7, GALLERY + 4.6)
		Kit.part(model, "LampPillar", "Upright", v3(0.8, 7, 0.8), pillar, C.white, SOLID)
	end
	local lampAt = at * CFrame.new(0, GALLERY + 4.7, 0)
	local lens = Kit.part(model, "Lens", "Egg", v3(4.4, 5.4, 4.4), lampAt, C.lamp, NEON)
	Kit.light(lens, "LampGlow", 40, 1.4, C.lamp)
	Kit.part(model, "LampGlass", "Upright", v3(7, 6.6, 7), lampAt, C.pearl, { material = Enum.Material.Glass, transparency = 0.72 })
	-- Two beams on one turning model. Everything in it turns around the lamp.
	local rotor = Kit.model(model, "BeamRotor")
	local hub: Part? = nil
	for _, side in { -1, 1 } do
		local name = if side < 0 then "BeamA" else "BeamB"
		local beam = Kit.part(rotor, name, "Egg", v3(7, 5, 60), lampAt * CFrame.new(0, 0, side * 31), C.lamp, { material = Enum.Material.Neon, transparency = 0.86 })
		hub = hub or beam
	end
	Kit.setPivot(rotor, hub :: Part, lampAt)
	U.motion(rotor, { Spin = 24 })

	-- Roof like a whipped sweet: three pillows, the tip leans a little.
	Kit.part(model, "RoofRim", "Upright", v3(11, 1.2, 11), at * CFrame.new(0, GALLERY + 8.6, 0), C.pink, SOLID)
	U.dome(model, "RoofLow", v3(10.6, 4.4, 10.6), at * CFrame.new(0, GALLERY + 9.1, 0), C.coral)
	Kit.part(model, "RoofMiddle", "Egg", v3(7, 4.4, 7), at * CFrame.new(0.2, GALLERY + 13, 0), C.coral)
	Kit.part(model, "RoofTop", "Egg", v3(4, 3.8, 4), at * CFrame.new(0.5, GALLERY + 15.3, 0) * U.tilt(0, 0, -14), C.coral)
	local tip = Kit.part(model, "RoofTip", "Ball", Vector3.one * 2, at * CFrame.new(0.9, GALLERY + 17.4, 0), C.lamp)
	Kit.glowsAtNight(tip, C.lamp)
	U.point(model, "GalleryView", U.around(at, 0, 7, GALLERY + 0.5))
	U.point(model, "LampCenter", lampAt)
end

-- Jetty: 6 wide, deck at 1.6, from the foot of the stairs to a round head with the catch disc.
local function jetty(model: Model, at: CFrame, depth: number, rng: Random)
	local deck = 1.6
	local quay = Kit.part(model, "Quay", "Upright", v3(13, 3, 13), at * CFrame.new(0, deck - 1.55, -19), C.sand, SOLID)
	U.ground(quay)
	for index = 1, 5 do
		local z = -25.3 - (index - 1) * 2.75
		local width = 6 + rng:NextNumber(-0.4, 0.4)
		local tone = if index % 2 == 0 then C.peach else Kit.mix(C.peach, C.sand, 0.6)
		local plank = Kit.part(model, `Plank_0{index}`, "Block", v3(width, 0.8, 2.5), at * CFrame.new(0, deck - 0.4, z) * U.tilt(0, rng:NextNumber(-2, 2), 0), tone, SOLID)
		U.ground(plank)
	end
	for _, x in { -2.4, 2.4 } do
		U.rod(model, "Stringer", (at * CFrame.new(x, deck - 1.3, -23)).Position, (at * CFrame.new(x, deck - 1.3, -42)).Position, 1, C.bark)
	end
	local head = at * CFrame.new(0, deck, -46)
	local round = Kit.part(model, "JettyHead", "Upright", v3(18, 1.2, 18), head * CFrame.new(0, -0.66, 0), Kit.mix(C.peach, C.sand, 0.4), SOLID)
	U.ground(round)
	local disc = Kit.part(model, "SpotDisc", "Upright", v3(14, 0.4, 14), head * CFrame.new(0, 0.05, 0), C.cream, SOLID)
	U.ground(disc)
	for index = 1, 8 do
		local post = U.around(head, index * 45 - 22.5, 8.6, 0)
		if index ~= 4 and index ~= 5 then -- the two at the back stand on either side of the jetty
			local low = depth + 1
			Kit.part(model, "HeadPost", "Upright", v3(1.5, low + 2.4, 1.5), post * CFrame.new(0, (2.4 - low) / 2, 0), C.bark, SOLID)
			Kit.part(model, "HeadPostCap", "Ball", Vector3.one * 1.9, post * CFrame.new(0, 2.5, 0), if index % 2 == 0 then C.coral else C.white)
		end
	end
	U.lantern(model, U.around(head, 157, 8.2, 0), 6.5, C.bark, C.raspberry, true)
	U.point(model, "BoatMooring", head * CFrame.new(12, -1.6, 0))
end

-- opts: seed, depth (how far the rock goes on below the water, default 10)
function Lighthouse.build(parent: Instance, at: CFrame, opts: U.Options?): Model
	local rng = U.random(opts)
	local depth = opts and opts.depth or 10
	local model = Kit.model(parent, "HelterSkelterLighthouse")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	local foot = spire(model, at, depth, rng)
	stairs(model, at, rng)
	ledges(model, at)
	house(model, at, depth, rng)
	tower(model, at)
	crown(model, at)
	jetty(model, at, depth, rng)
	U.foamWreath(model, "Foam", at, 19, 16, rng)
	U.foamWreath(model, "HouseFoam", U.around(at, 267, 28, 0), 9.6, 9, rng)
	return U.finish(model, foot, at)
end

return Lighthouse
