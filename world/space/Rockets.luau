--!strict
-- The four rockets the player flies, one per tier of Config/Gear (line "rocket"). Same family as the rocket on the pad
-- (Kit.rocketVisual): cream egg, coloured nose, golden porthole with cheeks, dark nozzles. Here it lies flat, front is -Z.
--
-- NOT ANCHORED. This is the only family with that exception: `Hull` is the physics root and the only solid part, all
-- others are Massless and welded to it. Pass { anchored = true } for a showroom copy.
-- Pivot: bottom centre, on the ground between the feet. So rocket:PivotTo(landing pad) puts it down.
--
-- Hull         invisible box from the soles to the collar of the canopy; stands on the pad without the legs
-- SeatPoint    top of the seat, front -Z; Config/Flight puts the root part of the pal 1.5 higher
-- BeamMount    under the porthole, looks forward and a little down
-- Hull/ThrusterL, Hull/ThrusterR   attachments at the mouths of the main nozzles, +Z is where the flame goes
-- Flames       model; every part has the attribute Thrust (see Forms), Side = "L", "R" or "Extra"
-- Legs         model; hide it in flight
-- Canopy       glass; hide it for the pilot in a close camera

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

type Add = Forms.Add
export type Options = {
	tier: number?, -- 0..3, default 0
	anchored: boolean?, -- showroom copy without physics
	main: Color3?, -- repaint
}

local rgb = Color3.fromRGB
local V = Vector3.new
local WHITE, CREAM, INK, GOLD = Kit.WHITE, Kit.CREAM, Kit.INK, Kit.GOLD
local BLUSH, PORTHOLE = rgb(255, 170, 180), rgb(150, 228, 255)
local CANOPY = rgb(196, 236, 255)
local FLAME, FLAME_CORE = rgb(255, 158, 84), rgb(255, 240, 190)
local AURORA, VIOLET = rgb(150, 255, 225), rgb(186, 140, 255)

-- Dimensions: `body` = width, height, length of the cream egg, `bodyY` its middle above the soles.
type Design = {
	id: string, -- name in Config/Gear without spaces
	main: Color3, -- the colour in Config/Gear, except for tier 0: silver there is the cream body here
	accent: Color3,
	length: number, -- nose to nozzle, without flames
	body: Vector3,
	bodyY: number,
	hull: Vector3,
	canopy: Vector3,
	canopyZ: number,
	nozzleX: number,
	nozzleY: number,
	nozzleZ: number, -- mouth
	nozzleWidth: number,
	flame: number, -- length outside of the nozzle at full thrust
}
local DESIGNS: { Design } = {
	{
		id = "LittleHopper",
		main = rgb(255, 138, 128), -- the coral of the first rocket on the pad
		accent = rgb(230, 234, 242),
		length = 10,
		body = V(7, 6.2, 8.6),
		bodyY = 4.8,
		hull = V(5.4, 7.2, 8),
		canopy = V(5.4, 6.2, 5.4),
		canopyZ = 0.3,
		nozzleX = 1.35,
		nozzleY = 4.4,
		nozzleZ = 5.1,
		nozzleWidth = 1.9,
		flame = 2.6,
	},
	{
		id = "DuneSkipper",
		main = rgb(255, 150, 170),
		accent = rgb(255, 214, 190),
		length = 12.4,
		body = V(6.4, 5.4, 10.6),
		bodyY = 5.2,
		hull = V(11, 7, 10),
		canopy = V(5.2, 6, 5.8),
		canopyZ = -0.4,
		nozzleX = 5.6,
		nozzleY = 2.7,
		nozzleZ = 6.3,
		nozzleWidth = 2,
		flame = 3.6,
	},
	{
		id = "StarJumper",
		main = rgb(170, 130, 255),
		accent = rgb(120, 220, 255),
		length = 14.4,
		body = V(6.2, 6, 13.4),
		bodyY = 5.4,
		hull = V(8, 7.6, 12),
		canopy = V(5.2, 6, 6.2),
		canopyZ = -0.6,
		nozzleX = 6.2,
		nozzleY = 4.4,
		nozzleZ = 5.8,
		nozzleWidth = 2.1,
		flame = 5,
	},
	{
		id = "AuroraExpress",
		main = rgb(110, 240, 200),
		accent = VIOLET,
		length = 16.4,
		body = V(6.8, 6.6, 14.6),
		bodyY = 7.4,
		hull = V(9, 10, 14),
		canopy = V(5.4, 6.2, 5.8),
		canopyZ = -2.2,
		nozzleX = 2.1,
		nozzleY = 6.6,
		nozzleZ = 8.1,
		nozzleWidth = 2.6,
		flame = 6.5,
	},
}

local Rockets = {}
Rockets.TIERS = #DESIGNS

local function sides(run: (side: number, suffix: string) -> ())
	run(-1, "L") -- a pilot looks to -Z, so left is -X
	run(1, "R")
end

-- What all four share. The face at the front is the porthole with cheeks from the rocket on the pad.
local function base(add: Add, d: Design, main: Color3)
	local y, half = d.bodyY, d.body.Z / 2
	add("Body", "Egg", d.body, CFrame.new(0, y, 0), CREAM)
	-- The nose cap hugs the body: a little wider than the body is at its middle, so the edge is a soft step.
	add("Nose", "Egg", V(d.body.X * 0.9, d.body.Y * 0.9, half * 1.1), CFrame.new(0, y, -half * 0.56), main)
	-- A lens, not a cylinder: Roblox cylinders are always round, the body is not.
	add("Belt", "Egg", V(d.body.X * 0.985, d.body.Y * 0.985, 1.3), CFrame.new(0, y, half * 0.32), main)

	local face = CFrame.new(0, y + 0.1, -half * 1.05) -- where the porthole looks out of the nose
	add("PortholeRim", "Front", V(3, 3, 1.2), face, GOLD)
	add("Porthole", "Front", V(2.2, 2.2, 1.4), face, PORTHOLE)
	add("PortholeGlint", "Egg", V(0.5, 0.8, 0.2), face * CFrame.new(0.5, 0.4, -0.7), WHITE)
	sides(function(side, suffix)
		local cheek = CFrame.new(1.95 * side, y - 0.7, -half * 0.94) * Forms.turn(0, -28 * side, 0)
		add("Cheek" .. suffix, "Egg", V(1.2, 0.8, 0.7), cheek, BLUSH)
	end)

	local canopyY = y + d.body.Y / 2 - 0.3
	local collar = V(d.canopy.X * 1.02, 0.7, d.canopy.X * 1.02)
	add("Collar", "Upright", collar, CFrame.new(0, canopyY - 0.1, d.canopyZ), GOLD)
	add("Canopy", "Egg", d.canopy, CFrame.new(0, canopyY + 0.7, d.canopyZ), CANOPY, Forms.GLASS)
	add("CanopyGlint", "Egg", V(0.7, 1.7, 0.3), CFrame.new(1.5, canopyY + 2.1, d.canopyZ - 1.75) * Forms.turn(30, -38, 0), WHITE, Forms.pale(0.25))
end

-- Nozzle with its flames. The flame is an egg around the mouth: half of it hides in the nozzle.
local function engine(add: Add, flames: Add, d: Design, suffix: string, mouth: Vector3, width: number, length: number, side: string)
	add("Nozzle" .. suffix, "Front", V(width, width, 1.8), CFrame.new(mouth - V(0, 0, 0.9)), INK)
	for index, look in { { name = "Flame", color = FLAME, wide = 0.78, long = 1 }, { name = "FlameCore", color = FLAME_CORE, wide = 0.46, long = 0.62 } } do
		local size = V(width * look.wide, width * look.wide, 2 * length * look.long)
		local part = flames(look.name .. suffix, "Egg", size, CFrame.new(mouth), look.color, Forms.glow(if index == 1 then 0.25 else 0))
		part:SetAttribute("Thrust", 1)
		part:SetAttribute("Side", side)
	end
end

-- Straight legs with round feet. `place.Y` is how far the strut reaches up into the body.
local function legsOf(legs: Add, d: Design, places: { Vector3 }, foot: Vector3, color: Color3)
	for index, place in places do
		legs(`Strut_0{index}`, "Upright", V(0.7, place.Y, 0.7), CFrame.new(place.X, place.Y / 2 + 0.3, place.Z), INK)
		legs(`Foot_0{index}`, "Egg", foot, CFrame.new(place.X, foot.Y / 2, place.Z), color)
	end
end

local DETAILS: { (add: Add, flames: Add, legs: Add, d: Design, main: Color3) -> () } = {
	-- 0 Little Hopper: a round bean with two rabbit ears, a cotton tail and big hopping feet.
	function(add, flames, legs, d, main)
		sides(function(side, suffix)
			local ear = CFrame.new(1.9 * side, 8.1, 3.1) * Forms.turn(24, 0, -14 * side)
			add("Ear" .. suffix, "Egg", V(1.9, 6, 1.2), ear * CFrame.new(0, 1.3, 0), main)
			add("EarInner" .. suffix, "Egg", V(1.1, 4.2, 0.5), ear * CFrame.new(0, 1.4, -0.45), d.accent)
			legs("Spring" .. suffix, "Upright", V(1.5, 1.6, 1.5), CFrame.new(2.2 * side, 1.7, 0.2), INK)
			legs("SpringRing" .. suffix, "Upright", V(2.1, 0.5, 2.1), CFrame.new(2.2 * side, 1.7, 0.2), WHITE)
			legs("Foot" .. suffix, "Egg", V(2.4, 1.4, 5), CFrame.new(2.3 * side, 0.7, -0.5), main)
			engine(add, flames, d, suffix, V(d.nozzleX * side, d.nozzleY, d.nozzleZ), d.nozzleWidth, d.flame, suffix)
		end)
		add("CottonTail", "Ball", Vector3.one * 2, CFrame.new(0, 6.3, 4.1), WHITE)
	end,

	-- 1 Dune Skipper: a catamaran on two fat skids, with a sun sail that is stacked like the pancake rocks of the dunes.
	function(add, flames, legs, d, main)
		add("Wing", "Egg", V(13, 1.3, 4.6), CFrame.new(0, 4, 0.8), main)
		sides(function(side, suffix)
			local x = d.nozzleX * side
			add("Skid" .. suffix, "Egg", V(3, 2.9, 11), CFrame.new(x, d.nozzleY, 0), CREAM)
			add("SkidNose" .. suffix, "Egg", V(2.75, 2.65, 5), CFrame.new(x, d.nozzleY, -3.1), main)
			add("Lamp" .. suffix, "Ball", Vector3.one * 1.1, CFrame.new(x, d.nozzleY + 0.2, -5.35), Forms.SPACE.lamp, Forms.NEON)
			add("Guard" .. suffix, "Egg", V(0.9, 3.2, 3.4), CFrame.new(x, 4.6, 3.4) * Forms.turn(-22, 0, -8 * side), main)
			engine(add, flames, d, suffix, V(x, d.nozzleY, d.nozzleZ), d.nozzleWidth, d.flame, suffix)
			for index, z in { -2.8, 2.8 } do
				legs(`Foot{suffix}_0{index}`, "Egg", V(2, 1.8, 2.4), CFrame.new(x, 0.9, z), INK)
			end
		end)
		for index, sail in { { y = 7.7, long = 6.4, high = 3.4 }, { y = 9.4, long = 5, high = 3 }, { y = 10.9, long = 3.4, high = 2.6 } } do
			local frame = CFrame.new(0, sail.y, 3.4 + index * 0.75)
			add(`Sail_0{index}`, "Egg", V(1.3, sail.high, sail.long), frame, if index % 2 == 1 then main else d.accent)
		end
		add("Stern", "Ball", Vector3.one * 2.2, CFrame.new(0, 5.2, 5), INK)
	end,

	-- 2 Star Jumper: the classic. Long nose with a star on its tip, wings swept back, a rocket on each wing tip.
	function(add, flames, legs, d, main)
		sides(function(side, suffix)
			local wing = CFrame.new(5 * side, 4.7, 2.4) * Forms.turn(0, -32 * side, 5 * side)
			add("Wing" .. suffix, "Egg", V(12.4, 1, 5), wing, main)
			add("WingEdge" .. suffix, "Egg", V(9.6, 0.6, 1), wing * CFrame.new(0.4 * side, 0, -2.05), d.accent, Forms.NEON)
			local x = d.nozzleX * side
			add("Booster" .. suffix, "Egg", V(2.8, 2.8, 9), CFrame.new(x, d.nozzleY, 1), CREAM)
			add("BoosterNose" .. suffix, "Egg", V(2.55, 2.55, 4.4), CFrame.new(x, d.nozzleY, -1.7), main)
			add("BoosterBelt" .. suffix, "Front", V(2.85, 2.85, 0.5), CFrame.new(x, d.nozzleY, 1.6), d.accent, Forms.NEON)
			engine(add, flames, d, suffix, V(x, d.nozzleY, d.nozzleZ), d.nozzleWidth, d.flame, suffix)
			local tail = CFrame.new(1.8 * side, 8, 4.6) * Forms.turn(-32, 0, -26 * side)
			add("Tail" .. suffix, "Egg", V(0.9, 6, 2.8), tail * CFrame.new(0, 1, 0), main)
			add("TailTip" .. suffix, "Ball", Vector3.one * 1.1, tail * CFrame.new(0, 3.8, 0), d.accent, Forms.NEON)
		end)
		engine(add, flames, d, "Middle", V(0, d.bodyY, 7), 2.6, 4, "Extra")
		-- The star: two crossed bars and a ball, so it reads from every side.
		for index = 1, 3 do
			local bar = CFrame.new(0, d.bodyY + 3.6, -5.2) * Forms.turn(0, 0, index * 60)
			add(`Star_0{index}`, "Egg", V(0.6, 2.4, 0.6), bar, Forms.SPACE.star, Forms.NEON)
		end
		add("StarRod", "Upright", V(0.35, 2.4, 0.35), CFrame.new(0, d.bodyY + 2.4, -5.2), INK)
		legsOf(legs, d, { V(-2, 3, -2.8), V(2, 3, -2.8), V(0, 3, 3.6) }, V(1.9, 1.2, 1.9), main)
	end,

	-- 3 Aurora Express: a little train of two bubbles that flies through its own halo and pulls an aurora behind it.
	function(add, flames, legs, d, main)
		local y = d.bodyY
		local halo = CFrame.new(0, y, 4.4) * Forms.turn(90, 0, 0)
		Forms.ring(add, "Halo", halo, { radius = 6.4, tube = 1.3, segments = 14, colors = { main, main, d.accent }, look = nil })
		for index = 1, 4 do -- fins from the body to the halo
			local spoke = CFrame.new(0, y, 4.2) * Forms.turn(0, 0, index * 90 - 45) * CFrame.new(0, 4.6, 0)
			add(`Fin_0{index}`, "Egg", V(1, 4.4, 3.4), spoke, d.accent)
		end
		-- The second bubble, for the companion.
		add("CompanionCollar", "Upright", V(3.9, 0.7, 3.9), CFrame.new(0, y + 2.75, 2.6), GOLD)
		add("CompanionCanopy", "Ball", Vector3.one * 4, CFrame.new(0, y + 3.7, 2.6), CANOPY, Forms.GLASS)
		sides(function(side, suffix)
			engine(add, flames, d, suffix, V(d.nozzleX * side, d.nozzleY, d.nozzleZ), d.nozzleWidth, d.flame, suffix)
			-- Two ribbons of light that fan out from the halo, brighter near it.
			for index, glow in { 0.25, 0.5, 0.72 } do
				local frame = CFrame.new((5.2 + index * 0.8) * side, y + 2 + index * 0.55, 4 + index * 3) * Forms.turn(10, 15 * side, 30 * side)
				local color = Kit.mix(AURORA, VIOLET, (index - 1) / 2)
				local ribbon = add(`Ribbon{suffix}_0{index}`, "Egg", V(0.4, 3.2 - index * 0.5, 6.6), frame, color, Forms.glow(glow))
				ribbon:SetAttribute("Pulse", 0.5)
				ribbon:SetAttribute("PulseSeconds", 2.4)
			end
			add("Lamp" .. suffix, "Ball", Vector3.one * 1, CFrame.new(2.5 * side, y + 1.7, -5.1), AURORA, Forms.NEON)
		end)
		for index, crest in { { x = 0, high = 3.4 }, { x = -1.3, high = 2.4 }, { x = 1.3, high = 2.4 } } do
			local frame = CFrame.new(crest.x, y + 2.3, -5.4) * Forms.turn(16, 0, -14 * crest.x)
			add(`Crest_0{index}`, "Egg", V(1, crest.high, 1.2), frame * CFrame.new(0, 0.9, 0), d.accent)
		end
		legsOf(legs, d, { V(-2.2, 4.8, -3.6), V(2.2, 4.8, -3.6), V(-2.2, 4.8, 3), V(2.2, 4.8, 3) }, V(2.2, 1.4, 2.2), main)
	end,
}

local function attachment(hull: Part, name: string, at: CFrame)
	local point = Instance.new("Attachment")
	point.Name = name
	point.CFrame = hull.CFrame:ToObjectSpace(at)
	point.Parent = hull
end

-- `at`: the ground under the middle of the rocket, front -Z.
-- Example: tier 0 at (0, 100, 0): Hull is 7.2 high, so its middle is at y 103.6 and its underside exactly at y 100.
function Rockets.build(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local tier = options.tier or 0
	local d = DESIGNS[tier + 1]
	assert(d, `unknown rocket tier {tier}`)
	local main = options.main or d.main

	local model = Forms.model(parent, "Rocket_" .. d.id)
	model:SetAttribute("Tier", tier) -- what the flight code looks for (Config/Flight, templates)
	model:SetAttribute("Length", d.length)
	local hull = Kit.part(model, "Hull", "Block", d.hull, at * CFrame.new(0, d.hull.Y / 2, 0), WHITE, { transparency = 1, collide = true })
	hull.CastShadow = false
	local flameModel, legModel = Forms.model(model, "Flames"), Forms.model(model, "Legs")
	local add, flames, legs = Forms.adder(model, at, true), Forms.adder(flameModel, at), Forms.adder(legModel, at, true)

	base(add, d, main)
	DETAILS[tier + 1](add, flames, legs, d, main)

	local top = d.bodyY + d.body.Y / 2
	Forms.marker(model, "SeatPoint", at * CFrame.new(0, top - 1.4, d.canopyZ + 0.4), V(2, 0.4, 2))
	local nose = V(0, d.bodyY - d.body.Y * 0.3, -d.body.Z * 0.46)
	Forms.marker(model, "BeamMount", at * CFrame.new(nose) * Forms.turn(-12, 0, 0), Vector3.one * 0.6)
	local lamp = Forms.marker(model, "CabinLight", at * CFrame.new(0, top + 2.6, d.canopyZ), Vector3.one * 0.4)
	Kit.light(lamp, "Light", 14, 0.7, Forms.SPACE.lamp)
	sides(function(side, suffix)
		attachment(hull, "Thruster" .. suffix, at * CFrame.new(d.nozzleX * side, d.nozzleY, d.nozzleZ))
	end)
	Kit.setPivot(model, hull, at)

	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") and item ~= hull then
			item.Massless = true
			local weld = Instance.new("WeldConstraint")
			weld.Name = "ToHull"
			weld.Part0 = hull
			weld.Part1 = item
			weld.Parent = item
		end
	end
	if not options.anchored then
		for _, item in model:GetDescendants() do -- only now: before the last weld the parts would fall
			if item:IsA("BasePart") then
				item.Anchored = false
			end
		end
	end
	return model
end

return Rockets
