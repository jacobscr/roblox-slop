--!strict
-- Mushroom Hill, the hero: the King Mushroom on the summit. Bell hat with a brim to walk on, hollow stem with a ramp.
--
-- Measures (y above the pivot, r = distance from the axis):
--   foot flare        r 17 at y 0, runs into the stem at y 13            toes out to r 24
--   stem              r 11 outside, r 9.6 inside, y 0..49
--   front door        0 degrees, 7 wide, 8.6 high, tunnel through the flare
--   ramp              r 4.2..9.8, 2.25 turns, y 0.6..39                  17.1 per turn
--   ruff = balcony    r 10.8..19, floor y 39, frills hang to y 32
--   upper door        165 degrees at y 39
--   edge of the hat   y 50, brim r 33 and 9 high, pillows to r 34.6, bell r 27 and 22 high, top y 72
--   lookout           r 6, y 72.6; seven small mushrooms around it, highest tip about y 81
--   slide deck        `deck` degrees (default 75), r 46, top y 39, on a branch that grows out of the stem
-- 441 parts, 42 of them invisible walls and markers.
-- Silhouette: hat 69 wide on 81 high, stem 22 wide: a third of the hat. The deck breaks the symmetry on one side.
--
-- Slope of the ramp in its middle (r 7): one turn is 44 studs long and 17.1 high = 21 degrees; at the inner edge
-- (r 4.2) 26.4 long = 33 degrees. Head room between two turns: 17.1 - 0.8.
-- Slope of the bell: H/R * x / sqrt(1 - x^2) with x = r/R. At r 14 (where the bounce cap throws you) 0.49 = 26 degrees.
--
-- Example: at = CFrame.new(100, 140, 50). Front door faces -Z, so its sill is at (100, 140, 33). SlideStart with deck 75:
-- direction (-sin 75, -cos 75) = (-0.97, -0.26), r 52.5, so at (49.3, 179, 36.4), its front looks away from the stem.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Shapes = require(script.Parent.Shapes)
local Mushrooms = require(script.Parent.Mushrooms)

local v3 = Vector3.new
local mix = Kit.mix
local P = Shapes.PALETTE
local SOLID = Shapes.SOLID

export type Options = {
	seed: (number | Random)?,
	tone: string?, -- hat, default raspberry
	deck: number?, -- degrees of the slide deck, 0 = above the front door, 90 = to the left of who leaves it
	lights: boolean?, -- default true: three PointLights inside, one at the deck
	bounce: boolean?, -- default true: the cap on the deck is a LaunchFlower that throws onto the hat
}

local King = {}

local FLOOR = 39
local EDGE = 50
local BRIM = v3(33, 9, 33)
local BELL = v3(27, 22, 27)
local UPPER_DOOR = 165
local STEM_TONE = P.cream
local INSIDE = mix(P.cream, P.sand, 0.5)

-- Windows follow the ramp, 3 to 4 studs above it: eye level of a player. The ramp is at y 0.5 + 38.5 * (degrees - 40) / 810
-- (add 360 for every turn), for example at 300 degrees 12.9, so that window sits at 16.
local WINDOWS = {
	{ degrees = 140, y = 9 },
	{ degrees = 250, y = 13.5 },
	{ degrees = 300, y = 16 },
	{ degrees = 20, y = 20.5 },
	{ degrees = 115, y = 24.5 },
	{ degrees = 215, y = 29 },
}

local function heightOnHat(r: number): number
	local bell = if r < BELL.X then BELL.Y * math.sqrt(1 - (r / BELL.X) ^ 2) else 0
	local brim = if r < BRIM.X then BRIM.Y * math.sqrt(1 - (r / BRIM.X) ^ 2) else 0
	return EDGE + math.max(bell, brim)
end

local function shell(): BasePart
	local parts = {
		Shapes.raw("Upright", v3(22, 49, 22), CFrame.new(0, 24.5, 0)),
		Shapes.raw("Upright", v3(22, 49, 22), CFrame.new(0, 24.5, 0) * CFrame.Angles(0, math.pi / 24, 0)),
		Shapes.rawEgg(v3(34, 30, 34), CFrame.new(0, 1, 0)),
		Shapes.rawEgg(v3(29, 20, 29), CFrame.new(0, 50, 0)),
	}
	local body = Shapes.combine("union", parts)
	local cuts: { BasePart } = {
		body,
		Shapes.raw("Upright", v3(19.2, 80, 19.2), CFrame.new(0, 30, 0)),
		Shapes.raw("Upright", v3(19.2, 80, 19.2), CFrame.new(0, 30, 0) * CFrame.Angles(0, math.pi / 24, 0)),
		-- front door: box with a round top, and a cut below the ground so that nothing hangs under a slope
		Shapes.raw("Block", v3(7, 5.2, 16), CFrame.new(0, 2.6, -14)),
		Shapes.raw("Front", v3(7, 7, 16), CFrame.new(0, 5.1, -14)),
		Shapes.raw("Block", v3(60, 20, 60), CFrame.new(0, -16, 0)),
		Shapes.raw("Block", v3(60, 20, 60), CFrame.new(0, 59, 0)),
	}
	local upper = Shapes.around(CFrame.identity, UPPER_DOOR, 11, FLOOR)
	table.insert(cuts, Shapes.raw("Block", v3(5.6, 4.6, 8), upper * CFrame.new(0, 2.3, 0)))
	table.insert(cuts, Shapes.raw("Front", v3(5.6, 5.6, 8), upper * CFrame.new(0, 4.5, 0)))
	for _, window in WINDOWS do
		table.insert(cuts, Shapes.raw("Front", v3(4.2, 4.2, 14), Shapes.around(CFrame.identity, window.degrees, 13, window.y)))
	end
	return Shapes.combine("subtract", cuts)
end

local function isNear(a: number, b: number, reach: number): boolean
	local gap = math.abs(a - b) % 360
	return math.min(gap, 360 - gap) < reach
end

-- Visible shell from one carved piece. The collision is made of blocks, so the hollow works whatever the shell's own
-- collision does; if carving fails, the same blocks become the visible wall.
local function buildStem(model: Model, at: CFrame): BasePart
	local carved = Shapes.carved(model, "Stem", "KingStem", 60, shell, Vector3.one, at, STEM_TONE)
	local look: Shapes.Look = if carved then { transparency = 1, collide = true } else SOLID
	for index = 0, 15 do
		local degrees = index * 22.5
		local width = 4.7
		-- Below y 13 the wall is as thick as the flare. The two blocks beside the door keep to the tunnel.
		if index ~= 0 then
			local beside = index == 1 or index == 15
			local depth = if beside then 6 else 5.4
			local frame = if beside
				then at * CFrame.new(if index == 1 then -5 else 5, 4.5, -13.2)
				else Shapes.around(at, degrees, 12.6, 4.5)
			Kit.part(model, string.format("WallLow_%02d", index), "Block", v3(if beside then 3 else width * 1.24, 17, depth), frame, STEM_TONE, look)
		end
		local top = if isNear(degrees, UPPER_DOOR, 16) then FLOOR else EDGE
		local bottom = if index == 0 then 9 else 12
		Kit.part(model, string.format("WallHigh_%02d", index), "Block", v3(width, top - bottom, 1.4), Shapes.around(at, degrees, 10.4, (top + bottom) / 2), STEM_TONE, look)
	end
	return carved or model:FindFirstChild("WallHigh_08") :: BasePart
end

-- Floor, ramp, glowing core, landing.
local function buildInside(model: Model, at: CFrame, lights: boolean)
	local floor = Kit.part(model, "Floor", "Upright", v3(21, 2, 21), at * CFrame.new(0, -0.6, 0), INSIDE, SOLID)
	Shapes.ground(floor)
	Kit.part(model, "Doormat", "Block", v3(7, 1.6, 10), at * CFrame.new(0, -0.35, -14.5), INSIDE, SOLID)

	-- 40 pieces of 20 degrees plus one flat start. Turning goes on with growing degrees.
	local from, turns = 40, 2.25
	local pieces = 41
	local rise = (FLOOR - 0.5) / pieces
	local step = 360 * turns / pieces
	local long = 2 * 9.8 * math.tan(math.rad(step / 2)) + 0.5
	local pitch = math.atan(rise / (2 * 7 * math.tan(math.rad(step / 2))))
	for index = 1, pieces do
		local frame = Shapes.around(at, from + (index - 0.5) * step, 7, 0.5 + (index - 0.5) * rise - 0.4)
		-- Growing degrees run towards the frame's own -X, so that side has to be the higher one: roll of -pitch about Z.
		local tone = if index % 6 == 0 then P.pink else mix(P.cream, P.pink, 0.45)
		Kit.part(model, string.format("Ramp_%02d", index), "Block", v3(long, 0.8, 5.6), frame * CFrame.Angles(0, 0, -pitch), tone, SOLID)
	end
	-- The ramp ends at 40 + 810 = 130 degrees (mod 360), the landing goes on to the upper door at 165.
	for index = 0, 2 do
		Kit.part(model, `Landing_0{index + 1}`, "Block", v3(4.6, 0.8, 5.8), Shapes.around(at, 138 + index * 18, 7, FLOOR - 0.4), P.pink, SOLID)
	end
	-- A lip in front of the edge where the landing stops.
	Kit.part(model, "LandingEnd", "Side", v3(5.6, 1, 1), Shapes.around(at, 185, 7, FLOOR + 1) * CFrame.Angles(0, math.rad(90), 0), P.raspberry, SOLID)

	-- The heart of the mushroom: light rises through a glass vein.
	Kit.part(model, "Vein", "Upright", v3(8, 50, 8), at * CFrame.new(0, 24.6, 0), mix(Shapes.GLOW, P.white, 0.3), { material = Enum.Material.Glass, transparency = 0.45, collide = true })
	Kit.part(model, "VeinCore", "Upright", v3(1.8, 50, 1.8), at * CFrame.new(0, 24.6, 0), Shapes.GLOW, Shapes.NEON)
	Kit.part(model, "VeinFoot", "Egg", v3(10.5, 4, 10.5), at * CFrame.new(0, 0.6, 0), P.lilac)
	for index = 1, 6 do
		local spore = Kit.part(model, `VeinSpore_0{index}`, "Ball", Vector3.one * (1.3 + index % 3 * 0.4), Shapes.around(at, index * 140, 2.3, index * 7.2 - 1), mix(Shapes.GLOW, P.white, 0.5), Shapes.NEON)
		Shapes.moves(spore, "Bob", 2.4, 3 + index % 3)
	end
	for index, y in { 9, 24, 39 } do
		local carrier = Shapes.marker(model, `InsideLight_0{index}`, at * CFrame.new(0, y, -5))
		if lights then
			Kit.light(carrier, "Light", 24, 0.7, mix(Shapes.GLOW, P.cream, 0.5))
		end
	end
end

-- Arch of soft beads, an open door leaf with a round window, a small hat as a roof, a step.
local function buildDoor(model: Model, at: CFrame)
	local wall = at * CFrame.new(0, 0, -16.6)
	for _, side in { -1, 1 } do
		Kit.part(model, if side < 0 then "JambLeft" else "JambRight", "Upright", v3(1.7, 6, 1.7), wall * CFrame.new(side * 4.1, 2.6, 0.3), P.raspberry)
	end
	for index = 0, 6 do
		local bead = wall * CFrame.new(0, 5.1, 0.4 + 0.12 * math.sin(math.rad(index * 30)) * 6) * CFrame.Angles(0, 0, math.rad(index * 30)) * CFrame.new(4.1, 0, 0)
		Kit.part(model, `Arch_0{index}`, "Egg", v3(1.9, 2.8, 2), bead, if index % 2 == 0 then P.raspberry else P.pink)
	end
	-- Opened outwards, hinge on the right jamb.
	local hinge = wall * CFrame.new(3.6, 0, -0.6) * CFrame.Angles(0, math.rad(-112), 0)
	Kit.part(model, "DoorLeaf", "Block", v3(6.6, 5.2, 0.7), hinge * CFrame.new(-3.3, 2.8, 0), Shapes.WINE)
	Kit.part(model, "DoorTop", "Front", v3(6.6, 6.6, 0.68), hinge * CFrame.new(-3.3, 5.35, 0), Shapes.WINE)
	for _, side in { -1, 1 } do
		Kit.part(model, if side < 0 then "DoorBandLow" else "DoorBandHigh", "Block", v3(6.4, 0.6, 0.95), hinge * CFrame.new(-3.3, 3.2 + side * 1.6, 0), P.sand)
	end
	Kit.part(model, "DoorGlass", "Front", v3(2, 2, 0.9), hinge * CFrame.new(-3.3, 6.5, 0), Shapes.BUTTER, Shapes.NEON)
	Kit.part(model, "DoorKnob", "Ball", Vector3.one * 0.9, hinge * CFrame.new(-6, 3.4, -0.5), Kit.GOLD)
	local step = Kit.part(model, "DoorStep", "Upright", v3(13, 1.2, 13), at * CFrame.new(0, -0.35, -19), Shapes.ROCK_LIGHT, SOLID)
	Shapes.ground(step)
	-- The porch hat sits high enough for tall avatars: edge at y 10.6.
	Shapes.cap(model, at * CFrame.new(0, 10.8, -17.8) * CFrame.Angles(math.rad(-10), 0, 0), {
		radius = 7.4, height = 4.2, tones = Shapes.tones("lilac"), spots = 5, prefix = "Porch",
	})
	Shapes.marker(model, "DoorSpot", at * CFrame.new(0, 0.3, -21))
end

local function buildWindows(model: Model, at: CFrame)
	for index, window in WINDOWS do
		-- Low windows sit in the flare, which is thicker there: egg 34 wide, 30 high, centre y 1.
		local flare = 17 * math.sqrt(math.max(1 - ((window.y - 1) / 15) ^ 2, 0))
		local wall = Shapes.around(at, window.degrees, math.max(11, flare), window.y)
		local glass = Kit.part(model, `WindowGlass_0{index}`, "Front", v3(4.2, 4.2, 0.3), wall * CFrame.new(0, 0, 0.7), Shapes.BUTTER, { material = Enum.Material.Glass, transparency = 0.25 })
		Kit.glowsAtNight(glass, Shapes.BUTTER)
		Shapes.hoop(model, `WindowRing_0{index}`, 6, 4.2, 1.2, wall * CFrame.Angles(math.rad(90), 0, 0), P.lilac)
		Kit.part(model, `WindowSill_0{index}`, "Egg", v3(5.4, 1.1, 2.2), wall * CFrame.new(0, -2.8, -0.7), P.raspberry)
	end
end

-- The ruff of the stem is the balcony.
local function buildBalcony(model: Model, at: CFrame, deck: number)
	for index = 0, 15 do
		local floor = Kit.part(model, string.format("Balcony_%02d", index), "Block", v3(7.7, 1.2, 8.4), Shapes.around(at, index * 22.5, 14.9, FLOOR - 0.6), mix(P.cream, P.white, 0.4), SOLID)
		floor.CastShadow = false
		Shapes.ground(floor)
	end
	Shapes.carved(model, "RuffCup", "KingRuff", 60, function(): BasePart
		local cup = Shapes.combine("subtract", {
			Shapes.rawEgg(v3(38, 15, 38), CFrame.identity),
			Shapes.raw("Block", v3(60, 20, 60), CFrame.new(0, 10, 0)),
			Shapes.raw("Upright", v3(20.6, 40, 20.6), CFrame.identity),
		})
		return cup
	end, Vector3.one, at * CFrame.new(0, FLOOR - 1.1, 0), P.pearl)
	for index = 1, 18 do
		local low = index % 2 == 0
		local frill = Shapes.around(at, index * 20, 18.3, FLOOR - (if low then 3.2 else 2.6)) * CFrame.Angles(math.rad(-14), 0, 0)
		Kit.part(model, string.format("Frill_%02d", index), "Egg", v3(7.6, if low then 8 else 6.4, 3.6), frill, if low then P.pink else mix(P.cream, P.white, 0.4))
	end
	for index = 0, 15 do
		local degrees = index * 22.5
		if not isNear(degrees, deck, 12) then
			Kit.part(model, string.format("Rail_%02d", index), "Side", v3(7.6, 0.8, 0.8), Shapes.around(at, degrees, 18.4, FLOOR + 3), P.raspberry, SOLID)
		end
		if not isNear(degrees + 11.25, deck, 4) then
			local post = Shapes.around(at, degrees + 11.25, 18.6, FLOOR)
			Kit.part(model, string.format("RailPost_%02d", index), "Egg", v3(1.5, 5, 1.5), post * CFrame.new(0, 1.6, 0), P.cream)
		end
	end
	local door = Shapes.around(at, UPPER_DOOR, 11.2, FLOOR)
	for index = 0, 4 do
		local bead = door * CFrame.new(0, 4.5, -0.2) * CFrame.Angles(0, 0, math.rad(index * 45)) * CFrame.new(3.3, 0, 0)
		Kit.part(model, `UpperArch_0{index}`, "Egg", v3(1.5, 3, 1.6), bead, if index % 2 == 0 then P.lilac else P.pearl)
	end
	Shapes.marker(model, "BalconySpot", Shapes.around(at, deck + 180, 15, FLOOR))
end

-- Brim, bell, pillows, under side, ribs, spots, steps, crown, lookout.
local function buildHat(model: Model, at: CFrame, look: Shapes.Tones, rng: Random)
	local edge = at * CFrame.new(0, EDGE, 0)
	Shapes.dome(model, "Brim", BRIM, edge, mix(look.cap, P.pink, 0.4), SOLID)
	Shapes.dome(model, "Bell", BELL, edge, look.cap, SOLID)
	-- The edge is a roll of 18 plump pillows, like the crimp of a pie. A flat edge looked like a flying saucer.
	for index = 1, 18 do
		local pillow = Shapes.around(edge, index * 20, BRIM.X - 2.6, 0.4 - index % 2 * 0.5)
		local color = if index % 2 == 0 then mix(look.cap, P.pink, 0.62) else mix(look.cap, P.pink, 0.4)
		Kit.part(model, string.format("Pillow_%02d", index), "Egg", v3(13.4, 7.4, 8.4), pillow, color)
	end
	local under = Kit.part(model, "GillPlate", "Upright", v3(61, 0.8, 61), edge * CFrame.new(0, -1.9, 0), look.gills)
	Kit.glowsAtNight(under, mix(P.lilac, P.pink, 0.4))
	for index = 1, 20 do
		-- 19 long, from r 11 (3.4 deep) to r 30 (nothing). Lowest point y 44.3, 5.3 above the balcony.
		local high = if index % 2 == 0 then 3.4 else 2.2
		local rib = Shapes.around(edge, index * 18, 20.5, -2.3 - high / 2)
		local color = if index % 2 == 0 then mix(look.gills, look.cap, 0.28) else mix(look.gills, look.cap, 0.12)
		Kit.part(model, string.format("Gill_%02d", index), "Wedge", v3(0.8, high, 19), rib * CFrame.Angles(0, 0, math.pi), color).CastShadow = false
	end
	-- Composed, not scattered: one huge spot towards the front, four large ones, then small ones low on the bell.
	local spots = {
		{ 15, 0.60, 11 }, { 100, 0.66, 8 }, { 172, 0.58, 9.5 }, { 238, 0.70, 7 }, { 305, 0.62, 9 },
		{ 55, 0.86, 4.6 }, { 135, 0.88, 5.4 }, { 205, 0.87, 4.2 }, { 272, 0.88, 5.2 }, { 340, 0.88, 4.4 },
	}
	for index, spot in spots do
		Shapes.spot(model, string.format("Spot_%02d", index), edge, BELL, spot[1], spot[2], spot[3], look.spot)
	end
	for index = 1, 7 do
		Shapes.spot(model, `BrimSpot_0{index}`, edge, BRIM, index * 51 + 20, 0.86, 3.6 + index % 3 * 0.7, look.spot)
	end
	local walk = Shapes.marker(model, "BrimSpot", Shapes.around(at, 0, 28.6, heightOnHat(28.6)))
	walk:SetAttribute("Radius", 28.6)

	-- Four steps from the brim up the bell, at the back so that they do not disturb the front view.
	for index, r in { 24.6, 22.6, 20, 17 } do
		local top = heightOnHat(26) + index * 2.6
		local step = Shapes.around(at, 150 + index * 11, r, top)
		local disc = Kit.part(model, `HatStep_0{index}`, "Upright", v3(5.6, 1, 5.6), step * CFrame.new(0, -0.5, 0), P.cream, SOLID)
		Kit.part(model, `HatStepLip_0{index}`, "Egg", v3(6.2, 2.2, 6.2), step * CFrame.new(0, -1.1, 0), P.lilac)
		Shapes.ground(disc)
	end

	-- The crown: seven small mushrooms around the lookout, tall and low in turn, leaning outwards.
	local tones = { "lilac", "pink", "coral" }
	for index = 1, 7 do
		local degrees = index * 360 / 7 + 12
		local foot = Shapes.around(at, degrees, 10.2, heightOnHat(10.2) - 0.5) * CFrame.Angles(math.rad(-13), 0, 0)
		local high = if index % 2 == 0 then 6.4 else 9.2
		Mushrooms.build(model, foot, { species = if index % 2 == 0 then "classic" else "bell", height = high, tone = tones[index % 3 + 1], seed = rng, solid = false, lean = 0 }).Name = `Crown_0{index}`
	end
	local lookout = Kit.part(model, "Lookout", "Upright", v3(12, 1.4, 12), at * CFrame.new(0, 71.9, 0), P.cream, SOLID)
	Kit.part(model, "LookoutLip", "Egg", v3(13.4, 2.4, 13.4), at * CFrame.new(0, 71.4, 0), P.lilac)
	Shapes.ground(lookout)
end

-- Telescope with a tripod, looks away from the hill over the front.
local function buildTelescope(model: Model, at: CFrame)
	local scope = Kit.model(model, "Telescope")
	local foot = at * CFrame.new(0, 72.6, -2.6)
	for index = 1, 3 do
		local leg = Shapes.around(foot, index * 120, 0.8, 1.6) * CFrame.Angles(math.rad(22), 0, 0)
		Kit.part(scope, `Leg_0{index}`, "Upright", v3(0.45, 3.8, 0.45), leg, P.bark)
	end
	local axis = foot * CFrame.new(0, 3.9, 0) * CFrame.Angles(math.rad(-10), 0, 0)
	local tube = Kit.part(scope, "Tube", "Front", v3(1.5, 1.5, 3.6), axis, P.lilac, SOLID)
	Kit.part(scope, "Front", "Front", v3(2, 2, 1.6), axis * CFrame.new(0, 0, -2.3), P.violet)
	Kit.part(scope, "Lens", "Front", v3(1.6, 1.6, 0.3), axis * CFrame.new(0, 0, -3.05), P.water, Shapes.NEON)
	Kit.part(scope, "Eyepiece", "Front", v3(1, 1, 1.4), axis * CFrame.new(0, 0, 2.3), P.violet)
	Kit.part(scope, "Joint", "Ball", Vector3.one * 1.3, axis * CFrame.new(0, -0.9, 0), Kit.GOLD)
	Shapes.finish(scope, tube, foot)
	Shapes.marker(model, "TelescopeSpot", at * CFrame.new(0, 72.7, 1.4))
end

-- A branch grows out of the stem and carries a flat hat: start of the slide and the bounce cap to the top.
local function buildDeck(model: Model, at: CFrame, deck: number, bounce: boolean, lights: boolean)
	local out = at * CFrame.Angles(0, math.rad(deck), 0)
	-- Five pieces that get thinner, a ball in every joint: the outline stays closed and bends like a neck.
	local bend = { v3(0, 14, -10.1), v3(0, 15.5, -19), v3(0, 19, -28), v3(0, 25, -36), v3(0, 31.5, -42), v3(0, 37.5, -45.5) }
	for index = 1, 5 do
		local a, b = bend[index], bend[index + 1]
		local thick = 8.6 - index * 0.8
		Kit.part(model, `Branch_0{index}`, "Front", v3(thick, thick, (b - a).Magnitude), out * CFrame.lookAt((a + b) / 2, b), STEM_TONE)
		if index < 5 then
			Kit.part(model, `BranchJoint_0{index}`, "Ball", Vector3.one * (thick - 0.1), out * CFrame.new(b), STEM_TONE)
		end
	end
	local hat = out * CFrame.new(0, FLOOR, -46)
	local top = Kit.part(model, "Deck", "Upright", v3(16, 1.4, 16), hat * CFrame.new(0, -0.7, 0), P.cream, SOLID)
	Shapes.ground(top)
	Kit.part(model, "DeckLip", "Egg", v3(18.4, 4, 18.4), hat * CFrame.new(0, -1.9, 0), P.lilac)
	Kit.part(model, "DeckGills", "Egg", v3(14, 5, 14), hat * CFrame.new(0, -2.6, 0), P.pearl)

	-- Bridge from the balcony (r 19) to the deck (r 38.6): four boards with rounded edges and two rails.
	for index = 1, 4 do
		local board = Kit.part(model, `Bridge_0{index}`, "Block", v3(6.4, 0.9, 5.3), out * CFrame.new(0, FLOOR - 0.5, -16.2 - index * 5), if index % 2 == 0 then P.sand else mix(P.sand, P.white, 0.4), SOLID)
		Shapes.ground(board)
	end
	for _, side in { -1, 1 } do
		local x = side * 3.2
		local line = { out * v3(x, FLOOR + 3, -18.4), out * v3(x, FLOOR + 2.5, -28.4), out * v3(x, FLOOR + 3, -38.6) }
		Shapes.tube(model, if side < 0 then "BridgeRailA" else "BridgeRailB", line, 0.8, P.raspberry, SOLID)
		Kit.part(model, if side < 0 then "BridgePostA" else "BridgePostB", "Egg", v3(1.4, 4.6, 1.4), out * CFrame.new(x, FLOOR + 1.2, -28.4), P.cream)
		Kit.part(model, if side < 0 then "GatePostA" else "GatePostB", "Egg", v3(1.9, 9, 1.9), hat * CFrame.new(side * 4.6, 2, -6), P.cream)
		local ball = Kit.part(model, if side < 0 then "GateLampA" else "GateLampB", "Ball", Vector3.one * 2.4, hat * CFrame.new(side * 4.6, 6.8, -6), Shapes.BUTTER, Shapes.NEON)
		if lights and side == 1 then
			Kit.light(ball, "Light", 18, 0.7, Shapes.BUTTER)
		end
	end
	-- Gold = the player can use it. A slide piece starts at SlideStart: its front looks where the slide goes.
	Kit.part(model, "SlideStart", "Block", v3(7, 0.6, 3), hat * CFrame.new(0, -0.2, -8), Kit.GOLD, SOLID)

	if bounce then
		-- Next to the way, clear of the brim (r 34.6): throws 30 up over the brim onto the bell at r 14.
		local spot = hat * CFrame.new(4.6, 0, 1.6)
		local toy = Kit.model(model, "HatBounce")
		Kit.part(toy, "Stem", "Egg", v3(3, 2.4, 3), spot, P.cream)
		Kit.part(toy, "Rim", "Upright", v3(5.6, 0.5, 5.6), spot * CFrame.new(0, 0.95, 0), Kit.GOLD, SOLID)
		local cap = Kit.part(toy, "Cap", "Upright", v3(4.8, 0.6, 4.8), spot * CFrame.new(0, 1.2, 0), P.raspberry, SOLID)
		Kit.part(toy, "Dot", "Upright", v3(2, 0.2, 2), spot * CFrame.new(0.4, 1.47, 0), P.cream)
		local target = Instance.new("Attachment")
		target.Name = "LaunchTarget"
		target.Parent = cap
		target.WorldPosition = Shapes.around(at, deck, 14, heightOnHat(14) + 0.5).Position
		toy:SetAttribute("Arc", 12)
		toy:SetAttribute("Bounce", true)
		Shapes.tag(toy, "LaunchFlower")
		Shapes.finish(toy, cap, spot)
	end
end

-- Everything here stays outside r 11, the hollow of the stem must stay empty.
-- Toes, moss and a crowd at the foot.
local function buildFoot(model: Model, at: CFrame, rng: Random)
	for index = 1, 7 do
		local degrees = 38 + (index - 1) * 47.5
		local toe = Shapes.around(at, degrees, 17.6, 0.2) * CFrame.Angles(math.rad(-16), 0, 0)
		Kit.part(model, `Toe_0{index}`, "Egg", v3(7.4 + index % 3, 6.4, 13), toe, mix(STEM_TONE, P.sand, 0.25))
		if index <= 5 then
			Kit.part(model, `Moss_0{index}`, "Egg", v3(9, 1.8, 7), Shapes.around(at, degrees + 22, 20, 0), Shapes.MOSS)
		end
	end
	local crowd = {
		{ -26, 21, "classic", 7.5, "lilac" }, { -42, 24, "classic", 4.5, "coral" }, { 31, 22, "bell", 8.5, "pink" },
		{ 118, 22, "cluster", 5, "coral" }, { 196, 22, "classic", 9, "lilac" }, { 262, 23, "puffball", 4.5, "sand" },
	}
	for index, item in crowd do
		local place = Shapes.around(at, item[1] :: number, item[2] :: number, 0)
		Mushrooms.build(model, place, { species = item[3] :: string, height = item[4] :: number, tone = item[5] :: string, seed = rng }).Name = `Crowd_0{index}`
	end
end

function King.build(parent: Instance, at: CFrame, options: Options?): Model
	local chosen: Options = options or {}
	local rng = Shapes.rng(chosen.seed)
	local deck = chosen.deck or 75
	local lights = chosen.lights ~= false
	local model = Kit.model(parent, "KingMushroom")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent -- the landmark is seen from everywhere
	local stem = buildStem(model, at)
	buildInside(model, at, lights)
	buildDoor(model, at)
	buildWindows(model, at)
	buildBalcony(model, at, deck)
	buildHat(model, at, Shapes.tones(chosen.tone or "raspberry"), rng)
	buildTelescope(model, at)
	buildDeck(model, at, deck, chosen.bounce ~= false, lights)
	buildFoot(model, at, rng)
	return Shapes.finish(model, stem, at)
end

return table.freeze(King)
