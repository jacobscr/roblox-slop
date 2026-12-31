--!strict
-- Hero landmark: the Grand Pinwheel ("Twirly"). A candy-striped tower with a petal collar as balcony, a spiral ramp,
-- a flower bud as roof, a face in the middle of an eight-petal pinwheel, and a mill room behind the open door.
--
-- DIMENSIONS (studs, pivot on the ground in the middle of the tower, front -Z)
--   yard         Ø 50, top at 0.6, reaches 6.4 into the ground, so a hill crest may fall away under it
--   tower        radius 15 at y 0, 13.2 at 14, 11.4 at 28, 8.4 at 57; 16 sides, walls 1.6 thick
--   mill room    Ø 26 inside, ceiling at y 13; door 5.2 wide, 9 high
--   ramp         from 40 to 290 degrees around the tower, y 0.6 to 27, outer radius 20.2, slope 19 degrees
--   balcony      surface y 27, from 290 over the front (360) to 560 degrees, 8 wide, rail 3.2 high
--   roof bud     y 57 to 71, weather vane up to y 82
--   pinwheel     hub at (0, 62, -14.6), petals out to radius 28, so y 34 to 90; lamps on the tips
--   mill pond    middle at radius 34, 110 degrees; needs level ground there, else opts.pond = false
--
-- WORKED EXAMPLE ramp piece 13 of 25: 40 + 12.5 * 10 = 165 degrees (behind, slightly right). Height there
-- 0.6 + 26.4 * 125 / 250 = 13.8. Tower radius at 13.8 is 13.2, so the piece reaches from 12.4 to 20.2.
-- Under the balcony end at 560 = 200 degrees the ramp is at y 17.5 and the deck starts at 25.8: 8.3 studs of air.

local fields = script.Parent
local S = require(fields.Shapes)
local WaterWorks = require(fields.WaterWorks)
local C = S.C

local v3 = Vector3.new
local at, turn, nth = S.at, S.turn, S.nth

local SIDES = 16
local DECK = 27
local YARD = 0.6
local RAMP_FROM, RAMP_TO, RAMP_OUT = 40, 290, 20.2
local HUB = v3(0, 62, -14.6)
local WHEEL = 28

local STRIPE = S.mix(C.pink, C.cream, 0.45)

local COG = S.recipe("FieldsCog", 30, S.ringOf(8, 0.46, function(ring): S.Solid
	return { shape = "Block", size = v3(0.18, 0.16, 0.2), at = ring }
end, { { shape = "Upright", size = v3(0.86, 0.16, 0.86), at = CFrame.identity } }))

local Windmill = {}

local LEVELS = { { 0, 15 }, { 14, 13.2 }, { 28, 11.4 }, { 57, 8.4 } }

function Windmill.radiusAt(y: number): number
	for index = 1, #LEVELS - 1 do
		local low, high = LEVELS[index], LEVELS[index + 1]
		if y <= high[1] then
			local t = math.clamp((y - low[1]) / (high[1] - low[1]), 0, 1)
			return low[2] + (high[2] - low[2]) * t
		end
	end
	return LEVELS[#LEVELS][2]
end

-- Leaning wall panels in a circle. Even panels keep one width and stand proud, odd ones are wide and sit 0.55
-- deeper: so the tower tapers in clean stripes, and no two neighbours share a plane. `skip` = the panel of the door.
local function storey(model: Model, frame: CFrame, name: string, y0: number, y1: number, colors: { Color3 }, skip: boolean)
	local r0, r1 = Windmill.radiusAt(y0), Windmill.radiusAt(y1)
	local lean = math.atan((r0 - r1) / (y1 - y0))
	local length = math.sqrt((r0 - r1) ^ 2 + (y1 - y0) ^ 2)
	local wide, narrow = 2 * r0 * math.tan(math.pi / SIDES), 2 * r1 * math.tan(math.pi / SIDES)
	for index = 0, SIDES - 1 do
		if not (skip and index == 0) then
			local deep = index % 2 == 1
			local width = if deep then wide * 2 - narrow + 0.3 else narrow + 0.1
			local panel = frame
				* S.around((r0 + r1) / 2, index * 360 / SIDES, (y0 + y1) / 2)
				* CFrame.Angles(lean, 0, 0)
				* at(0, 0, if deep then 1.35 else 0.8)
			S.part(model, nth(name, index), "Block", v3(width, length + 0.3, 1.6), panel, colors[index % #colors + 1], S.SOLID)
		end
	end
end

local function yard(model: Model, frame: CFrame): BasePart
	local base = S.part(model, "Yard", "Upright", v3(50, 7, 50), frame * at(0, YARD - 3.5, 0), C.sand, S.SOLID)
	for index = 1, 18 do
		local degrees = 20 + index * 360 / 20
		local size = 3.6 + (index % 3) * 0.7
		S.part(model, nth("YardStone", index), "Egg", v3(size * 1.3, size * 0.8, size), frame * S.around(24.6, degrees, 0.5), if index % 2 == 0 then C.stone else C.cream)
	end
	return base
end

local function door(model: Model, frame: CFrame)
	local front = frame * at(0, YARD, -14.9)
	for _, side in { -1, 1 } do
		S.part(model, "DoorPost", "Block", v3(1.3, 6.6, 2.4), front * at(side * 3.2, 3.2, 0), C.raspberry, S.SOLID)
		-- open leaves, hinged at the posts
		local leaf = front * at(side * 3.7, 3.3, -1) * turn(0, side * 118, 0) * at(-side * 1.35, 0, 0)
		S.part(model, "DoorLeaf", "Block", v3(2.7, 6.4, 0.5), leaf, C.lilac, S.SOLID)
		S.fused(model, "DoorHeart", S.HEART, v3(1.5, 1.5, 3.6), leaf * at(0, 1, 0), C.cream)
	end
	for index = 0, 6 do
		local angle = -90 + index * 30
		local stone = front * at(0, 6.4, 0) * turn(0, 0, -angle) * at(0, 3.3, 0)
		S.part(model, nth("DoorArch", index + 1), "Block", v3(1.95, 1.5, 2.4 + 0.2 * (index % 2)), stone, if index % 2 == 0 then C.raspberry else C.cream, S.SOLID)
	end
	-- wall above the arch, leaning like the panels next to it
	S.part(model, "DoorLintel", "Block", v3(6.1, 4.6, 1.6), frame * at(0, 12, -13.55) * turn(7.3, 0, 0) * at(0, 0, 0.8), C.cream, S.SOLID)
end

local function millRoom(model: Model, frame: CFrame)
	local room = S.model(model, "MillRoom")
	local floor = S.part(room, "Floor", "Upright", v3(27, 0.4, 27), frame * at(0, YARD + 0.15, 0), S.mix(C.cream, S.WOOD, 0.25), S.SOLID)
	S.part(room, "Rug", "Upright", v3(13, 0.3, 13), frame * at(0, YARD + 0.35, -4), C.pink)
	S.part(room, "RugRing", "Upright", v3(10, 0.34, 10), frame * at(0, YARD + 0.4, -4), C.cream)
	S.part(room, "StoneLow", "Upright", v3(9, 2, 9), frame * at(0, 1.9, 5), C.stone, S.SOLID)
	local works = S.model(room, "Works")
	local axis = frame * at(0, 0, 5)
	local shaft = S.part(works, "Shaft", "Upright", v3(1.4, 10.5, 1.4), axis * at(0, 8, 0), S.WOOD, S.SOLID)
	S.part(works, "StoneHigh", "Upright", v3(7.6, 1.6, 7.6), axis * at(0, 3.7, 0), C.cream)
	S.fused(works, "Cog", COG, v3(8, 8, 8), axis * at(0, 10.6, 0), C.coral)
	S.pivot(works, shaft, axis)
	S.spins(works, "Y", 20)
	for index = 1, 4 do
		local place = frame * S.around(10.2, 95 + index * 24, YARD + 1.4)
		S.part(room, nth("Sack", index), "Egg", v3(3.2, 3.4 + 0.5 * (index % 2), 2.8), place, S.mix(C.sand, C.cream, 0.3 * (index % 3)))
	end
	S.part(room, "LampCord", "Upright", v3(0.25, 3, 0.25), frame * at(0, 12, -5), S.INK)
	local lamp = S.part(room, "Lamp", "Ball", Vector3.one * 1.8, frame * at(0, 10, -5), S.GLOW, S.NEON)
	local light = Instance.new("PointLight")
	light.Name = "RoomLight"
	light.Range = 22
	light.Brightness = 0.8
	light.Color = S.GLOW
	light.Shadows = false
	light.Parent = lamp
	S.pivot(room, floor, frame)
end

local function ramp(model: Model, frame: CFrame)
	local pieces = 25
	local step = (RAMP_TO - RAMP_FROM) / pieces
	local tilt = math.atan((DECK - YARD) / (math.rad(RAMP_TO - RAMP_FROM) * 16.6))
	local function height(degrees: number): number
		return YARD + (DECK - YARD) * (degrees - RAMP_FROM) / (RAMP_TO - RAMP_FROM)
	end
	local previous: Vector3? = nil
	for index = 1, pieces do
		local degrees = RAMP_FROM + (index - 0.5) * step
		local y = height(degrees)
		local inner = Windmill.radiusAt(y) - 0.8
		local middle = (inner + RAMP_OUT) / 2
		local board = frame * S.around(middle, degrees, y) * CFrame.Angles(0, 0, tilt) * at(0, -0.6, 0)
		S.part(model, nth("Ramp", index), "Block", v3(3.75, 1.2, RAMP_OUT - inner), board, if index % 2 == 0 then C.cream else C.sand, S.SOLID)
	end
	for index = 0, pieces do
		local degrees = RAMP_FROM + index * step
		local top = S.around(RAMP_OUT - 0.4, degrees, height(degrees) + 3.2).Position
		if previous then
			S.bar(model, nth("RampRail", index), "Front", frame, previous, top, 0.8, C.raspberry, S.SOLID, 0.3)
		end
		previous = top
		if index % 2 == 0 then
			S.part(model, nth("RampPost", index), "Upright", v3(0.7, 3.4, 0.7), frame * S.around(RAMP_OUT - 0.4, degrees, height(degrees) + 1.5), C.cream, S.SOLID)
		end
	end
	for index = 1, 5 do
		local degrees = 95 + index * 36
		local top = height(degrees) - 1
		local pillar = frame * S.around(18, degrees, (top - 5) / 2)
		S.part(model, nth("Pillar", index), "Upright", v3(2, top + 5, 2), pillar, S.mix(C.lilac, C.white, 0.4), S.SOLID)
		S.part(model, nth("PillarHead", index), "Egg", v3(4, 2.4, 4), frame * S.around(18, degrees, top - 0.6), C.cream)
	end
end

local function balcony(model: Model, frame: CFrame)
	local pieces = 18
	local previous: Vector3? = nil
	for index = 1, pieces do
		local degrees = RAMP_TO + (index - 0.5) * 15
		local tone = if index % 2 == 0 then C.pink else C.cream
		S.part(model, nth("Deck", index), "Block", v3(5.35, 1.2, 9.6), frame * S.around(15.4, degrees, DECK - 0.6), C.cream, S.SOLID)
		-- petals around the edge make a flower collar out of it
		S.part(model, nth("Collar", index), "Upright", v3(5.7, 1.5, 5.7), frame * S.around(19.2, degrees, DECK - 0.95), tone, S.SOLID)
	end
	for index = 0, pieces do
		local degrees = RAMP_TO + index * 15
		local top = S.around(20.6, degrees, DECK + 3.2).Position
		if previous then
			S.bar(model, nth("Rail", index), "Front", frame, previous, top, 0.8, C.raspberry, S.SOLID, 0.3)
		end
		previous = top
		if index % 2 == 0 and index > 0 then
			S.part(model, nth("RailPost", index), "Upright", v3(0.8, 3.4, 0.8), frame * S.around(20.6, degrees, DECK + 1.5), C.cream, S.SOLID)
		end
	end
	-- the open end above the ramp
	S.bar(model, "RailEnd", "Front", frame, S.around(20.6, 200, DECK + 3.2).Position, S.around(11.4, 200, DECK + 3.2).Position, 0.8, C.raspberry, S.SOLID)
	for index = 0, 8 do -- leaf-green struts under the collar
		local degrees = 300 + index * 31
		local low, high = S.around(12, degrees, DECK - 9).Position, S.around(18, degrees, DECK - 1.6).Position
		S.bar(model, nth("Strut", index + 1), "Front", frame, low, high, 1.5, S.LEAF, nil, 0.6)
	end
	local gate = frame * at(0, DECK, -11.7)
	S.part(model, "DeckDoorFrame", "Block", v3(5.6, 5.6, 1), gate * at(0, 2.8, 0.2), C.raspberry)
	S.part(model, "DeckDoorArch", "Front", v3(5.6, 5.6, 1), gate * at(0, 5.6, 0.25), C.raspberry)
	S.part(model, "DeckDoor", "Block", v3(4, 5.4, 1.2), gate * at(0, 2.7, 0.1), C.lilac)
	S.part(model, "DeckDoorTop", "Front", v3(4, 4, 1.2), gate * at(0, 5.4, 0.12), C.lilac)
end

local function window(model: Model, frame: CFrame, degrees: number, y: number, size: number, box: boolean)
	local wall = frame * S.around(Windmill.radiusAt(y) - 0.2, degrees, y)
	S.part(model, "WindowFrame", "Front", v3(size, size, 1.2), wall * at(0, 0, 0), C.raspberry)
	local pane = S.part(model, "WindowPane", "Front", v3(size * 0.74, size * 0.74, 1.5), wall * at(0, 0, 0), S.GLOW)
	pane:SetAttribute("NightColor", S.GLOW)
	pane:AddTag("SP_Glow")
	S.part(model, "WindowBar", "Block", v3(0.5, size * 0.8, 1.7), wall, C.cream)
	S.part(model, "WindowBar_2", "Block", v3(size * 0.8, 0.5, 1.8), wall, C.cream)
	if box then
		S.part(model, "FlowerBox", "Block", v3(size * 1.1, 1.4, 1.8), wall * at(0, -size * 0.62, -1), C.lilac)
		for index = 1, 3 do
			local place = wall * at((index - 2) * size * 0.34, -size * 0.62 + 1, -1.3) * turn(-30, 0, 0)
			S.blossom(model, nth("BoxBloom", index), place, 1.9, if index == 2 then C.white else C.coral, C.cream)
		end
	end
end

-- A garland climbs one and a half times around the upper tower.
local function garland(model: Model, frame: CFrame)
	local previous: Vector3? = nil
	local tones = { C.white, C.coral, C.lilac }
	for index = 0, 13 do
		local y = 30.5 + index * 1.95
		local degrees = 70 + index * 40
		local radius = Windmill.radiusAt(y) + 0.35
		local spot = S.around(radius, degrees, y)
		if previous then
			S.bar(model, nth("Vine", index), "Front", frame, previous, spot.Position, 0.9, S.LEAF, nil, 0.4)
		end
		previous = spot.Position
		if index > 0 and index < 13 then
			S.blossom(model, nth("VineBloom", index), frame * spot * turn(-90, 0, 0) * at(0, 0.45, 0), 2.7, tones[index % 3 + 1], C.cream)
		end
	end
end

local function roof(model: Model, frame: CFrame)
	S.part(model, "RoofRim", "Upright", v3(20.5, 1.6, 20.5), frame * at(0, 57.2, 0), C.raspberry)
	S.part(model, "Bud", "Egg", v3(16.5, 27, 16.5), frame * at(0, 57.8, 0), C.pink)
	for index = 1, 8 do
		local petal = frame * S.around(6.9, index * 45 + 22.5, 62) * turn(24, 0, 0)
		S.part(model, nth("BudPetal", index), "Egg", v3(7.4, 13.5, 3), petal, if index % 2 == 0 then C.lilac else S.mix(C.lilac, C.white, 0.35))
	end
	-- vane: a star sparrow above two crossed rods. It swings to both sides around the pole.
	S.part(model, "VanePole", "Upright", v3(0.8, 9, 0.8), frame * at(0, 75, 0), C.cream)
	S.part(model, "VaneBall", "Ball", Vector3.one * 2, frame * at(0, 71.5, 0), C.coral)
	S.part(model, "VaneCross", "Side", v3(5.4, 0.5, 0.5), frame * at(0, 74.8, 0), C.cream)
	S.part(model, "VaneCross_2", "Front", v3(0.5, 0.5, 5.4), frame * at(0, 74.8, 0), C.cream)
	local vane = S.model(model, "WeatherVane")
	local perch = frame * at(0, 80, 0)
	local body = S.part(vane, "Body", "Egg", v3(3.4, 3.9, 6), perch, S.SKY)
	S.part(vane, "Head", "Ball", Vector3.one * 3.3, perch * at(0, 1.6, -2.6), S.SKY)
	S.part(vane, "Beak", "Egg", v3(1, 0.8, 1.8), perch * at(0, 1.4, -4.5), C.coral)
	S.part(vane, "Wings", "Egg", v3(9.5, 0.8, 2.9), perch * at(0, 1, 0.3), C.white)
	S.part(vane, "Tail", "Egg", v3(2.4, 0.8, 4.4), perch * at(0, 1.3, 3.8) * turn(24, 0, 0), C.white)
	S.pivot(vane, body, perch)
	vane:SetAttribute("SwayAxis", "Y")
	S.sways(vane, 35)
end

-- The pinwheel. Spins around Z of the pivot; the face in front of it stands still.
local function pinwheel(model: Model, frame: CFrame, face: boolean)
	local hub = frame * CFrame.new(HUB)
	S.part(model, "Axle", "Front", v3(4, 4, 9), hub * at(0, 0, 6), S.WOOD)
	local rotor = S.model(model, "Rotor")
	local tones = { C.pink, C.white, C.lilac, C.white }
	local folds = { S.mix(C.pink, C.raspberry, 0.55), S.mix(C.white, C.pink, 0.4), C.violet, S.mix(C.white, C.lilac, 0.45) }
	for index = 1, 8 do
		-- every petal is a sheet with one half folded over, like a paper pinwheel
		local arm = hub * CFrame.Angles(0, 0, math.rad(index * 45))
		local sheet = arm * at(0, 16.2, 0) * turn(0, 20, 0)
		S.part(rotor, nth("Petal", index), "Egg", v3(13.2, 23.6, 2.3), sheet, tones[(index - 1) % 4 + 1])
		S.part(rotor, nth("Fold", index), "Egg", v3(6.4, 19, 2.2), sheet * at(-2.5, -1.2, -0.75) * turn(0, 14, 5), folds[(index - 1) % 4 + 1])
		S.bar(rotor, nth("Spar", index), "Front", arm, v3(0, 2, 1.3), v3(0, WHEEL - 1.4, 1.3), 1, S.WOOD)
		local lamp = S.part(rotor, nth("TipLamp", index), "Ball", Vector3.one * 2, arm * at(0, WHEEL - 1, 0.6), S.GLOW)
		lamp:SetAttribute("NightColor", S.GLOW)
		lamp:AddTag("SP_Glow")
	end
	local ring = S.part(rotor, "HubRing", "Front", v3(11, 11, 3), hub * at(0, 0, -0.6), C.raspberry)
	S.pivot(rotor, ring, hub)
	S.spins(rotor, "Z", 24)
	local nose = hub * at(0, 0, -2)
	S.part(model, "HubFace", "Egg", v3(9, 9, 5), nose, C.cream)
	if face then
		S.eyes(model, nose * at(0, -0.4, -2.3), 3.6, 1.9)
		S.part(model, "Mouth", "Egg", v3(1.5, 0.9, 0.5), nose * at(0, -1.5, -2.33), C.raspberry)
		for _, side in { -1, 1 } do
			S.part(model, "Blush", "Egg", v3(1.3, 0.8, 0.4), nose * at(side * 2.7, -1.6, -1.82) * turn(0, -side * 24, 0), C.pink)
		end
	end
end

local function flags(model: Model, frame: CFrame)
	local tones = { C.coral, C.white, C.lilac, C.pink }
	for _, side in { -1, 1 } do
		local foot = S.around(23, side * 24, 0).Position
		S.part(model, "FlagPole", "Upright", v3(0.9, 17, 0.9), frame * CFrame.new(foot + v3(0, 7, 0)), C.cream, S.SOLID)
		S.part(model, "FlagPoleBall", "Ball", Vector3.one * 1.8, frame * CFrame.new(foot + v3(0, 15.8, 0)), C.coral)
		local start = S.around(20.8, side * 75, DECK + 3).Position
		S.bunting(model, if side < 0 then "BuntingLeft" else "BuntingRight", frame, start, foot + v3(0, 15.4, 0), 3, 7, 1.7, tones)
	end
end

local function pond(model: Model, frame: CFrame)
	local middle = frame * S.around(34, 110, 0)
	local mill = S.model(model, "MillPond")
	local basin = WaterWorks.basin(mill, middle, { diameter = 15, seed = 4 })
	WaterWorks.wheel(mill, middle * at(0, 0.1, 0) * turn(0, 70, 0), { variant = 3, diameter = 11 })
	S.pivot(mill, (basin :: any).PrimaryPart, middle)
end

export type Options = { pond: boolean?, face: boolean?, bunting: boolean? }

-- 437 parts. Pivot on the ground in the middle of the tower.
function Windmill.build(parent: Instance, frame: CFrame, options: Options?): Model
	local wish: Options = options or {}
	local model = S.model(parent, "GrandPinwheel")
	local base = yard(model, frame)
	storey(model, frame, "WallLow", 0, 14, { C.cream }, true)
	storey(model, frame, "WallMid", 14, 28, { C.cream, S.mix(STRIPE, C.cream, 0.4) }, false)
	storey(model, frame, "WallHigh", 28, 57, { C.cream, STRIPE }, false)
	S.part(model, "Belt", "Upright", v3(28, 1.5, 28), frame * at(0, 14, 0), C.raspberry, S.SOLID)
	door(model, frame)
	millRoom(model, frame)
	ramp(model, frame)
	balcony(model, frame)
	window(model, frame, 90, 42, 5, true)
	window(model, frame, 270, 46, 5, true)
	window(model, frame, 180, 44, 5, false)
	window(model, frame, 67.5, 20, 4, false)
	window(model, frame, -67.5, 8, 4, false)
	garland(model, frame)
	roof(model, frame)
	pinwheel(model, frame, wish.face ~= false)
	if wish.bunting ~= false then
		flags(model, frame)
	end
	if wish.pond ~= false then
		pond(model, frame)
	end
	-- attach points: invisible, for the PC agent
	local places: { [string]: CFrame } = {
		DoorPoint = at(0, YARD, -20),
		RampStart = S.around(17.6, RAMP_FROM - 8, YARD),
		BalconyView = S.around(16, 360, DECK),
		RoomSecret = S.around(9, 200, YARD + 0.4),
	}
	for name, place in places do
		S.part(model, name, "Block", Vector3.one, frame * place, S.CREAM, { transparency = 1 })
	end
	return S.finish(model, base, frame)
end

return Windmill
