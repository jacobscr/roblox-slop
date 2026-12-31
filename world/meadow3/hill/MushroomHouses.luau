--!strict
-- Mushroom Hill: three houses. Closed (nobody goes in), but every one has a face: door = mouth, windows = eyes.
--
--   design   wide x high   wall (width, height)   hat (radius, height, edge at)     character (parts)
--   button   20 x 17       13.5, 10               10, 8.5, 7.6                      round, plump, spotted (40)
--   nightcap 15 x 30       10.5, 14               7.8, 14, 10.6                      tall, bent tip, attic (37)
--   twins    27 x 19       11 and 8.6             8.8/6.6, 7.6/6                    two sisters, arm in arm (50)
-- Front is -Z, pivot in the middle on the ground.
--
-- Example button: at y 3 the wall egg (centre y 1.8, half height 9) is 6.75 * sqrt(1 - (1.2/9)^2) = 6.69 deep, so the
-- door frame sits at z -6.69 and stands 0.4 out of the wall.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Shapes = require(script.Parent.Shapes)
local Mushrooms = require(script.Parent.Mushrooms)

local v3 = Vector3.new
local mix = Kit.mix
local P = Shapes.PALETTE

export type Options = { design: ("button" | "nightcap" | "twins")?, tone: string?, seed: (number | Random)?, light: boolean? }

local MushroomHouses = {}
MushroomHouses.DESIGNS = { "button", "nightcap", "twins" }

-- Distance of the wall from the axis at height y, for a stem made by Shapes.stem.
local function wallAt(width: number, height: number, y: number): number
	local up = (y - height * 0.18) / (height * 0.9)
	return width / 2 * math.sqrt(math.max(1 - up * up, 0.02))
end

-- Round-topped door, 3.6 wide and 5.9 high, with step and lamp. `at` = on the ground, on the wall. 9 parts.
local function door(model: Model, at: CFrame, color: Color3, frame: Color3, light: boolean)
	Kit.part(model, "DoorFrame", "Block", v3(5, 4, 1.4), at * CFrame.new(0, 2, 0.1), frame)
	Kit.part(model, "DoorFrameTop", "Front", v3(5, 5, 1.38), at * CFrame.new(0, 4, 0.1), frame)
	Kit.part(model, "Door", "Block", v3(3.6, 3.9, 1.4), at * CFrame.new(0, 2, -0.2), color)
	Kit.part(model, "DoorTop", "Front", v3(3.6, 3.6, 1.38), at * CFrame.new(0, 4, -0.2), color)
	local pane = Kit.part(model, "DoorPane", "Front", v3(1.5, 1.5, 0.3), at * CFrame.new(0, 4.2, -0.85), Shapes.BUTTER)
	Kit.glowsAtNight(pane, Shapes.BUTTER)
	Kit.part(model, "DoorKnob", "Ball", Vector3.one * 0.6, at * CFrame.new(-1.2, 2.3, -1), P.sand)
	Kit.part(model, "DoorStep", "Egg", v3(6.6, 1.1, 5), at * CFrame.new(0, 0, -1.8), Shapes.ROCK_LIGHT)
	Kit.part(model, "LampArm", "Front", v3(0.35, 0.35, 1.8), at * CFrame.new(3.3, 5.6, -0.6), P.bark)
	local lamp = Kit.part(model, "Lamp", "Egg", v3(1.2, 1.5, 1.2), at * CFrame.new(3.3, 4.9, -1.4), Shapes.BUTTER, Shapes.NEON)
	if light then
		Kit.light(lamp, "Light", 14, 0.7, Shapes.BUTTER)
	end
end

-- Round window with a thick frame, a cross and a flower box. 5 parts, 2 without the box.
local function window(model: Model, name: string, at: CFrame, size: number, frame: Color3, box: boolean)
	Kit.part(model, name .. "Frame", "Front", v3(size * 1.45, size * 1.45, 1.1), at * CFrame.new(0, 0, 0.1), frame)
	local glass = Kit.part(model, name .. "Glass", "Front", v3(size, size, 0.4), at * CFrame.new(0, 0, -0.45), Shapes.BUTTER)
	Kit.glowsAtNight(glass, Shapes.BUTTER)
	Kit.part(model, name .. "Bar", "Block", v3(0.28, size, 0.3), at * CFrame.new(0, 0, -0.65), frame)
	if box then
		Kit.part(model, name .. "Box", "Egg", v3(size * 1.7, 0.9, 1.7), at * CFrame.new(0, -size * 0.85, -0.6), P.bark)
		Kit.part(model, name .. "Flowers", "Egg", v3(size * 1.4, 1, 1.2), at * CFrame.new(0, -size * 0.85 + 0.55, -0.7), P.pink)
	end
end

-- Crooked chimney with its own small hat; `SmokePoint` is where puffs may rise. 4 parts.
local function chimney(model: Model, at: CFrame, height: number)
	Kit.part(model, "Chimney", "Upright", v3(2, height, 2), at * CFrame.new(0, height / 2, 0), Shapes.ROCK_LIGHT)
	Kit.part(model, "ChimneyBand", "Upright", v3(2.6, 0.7, 2.6), at * CFrame.new(0, height * 0.86, 0), Shapes.ROCK_DARK)
	Shapes.dome(model, "ChimneyHat", v3(1.9, 1.3, 1.9), at * CFrame.new(0, height + 0.5, 0), P.violet)
	Shapes.marker(model, "SmokePoint", at * CFrame.new(0, height + 1.4, 0), Vector3.one * 0.5)
end

local draw: { [string]: (Model, CFrame, Shapes.Tones, Random, boolean) -> BasePart } = {}

function draw.button(model: Model, at: CFrame, look: Shapes.Tones, rng: Random, light: boolean): BasePart
	local wide, high = 13.5, 10
	local wall = Shapes.stem(model, at, high, wide, look.stem, true, "Wall")
	Shapes.cap(model, at * CFrame.new(0, 7.8, 0) * CFrame.Angles(0, 0, math.rad(3)), { radius = 10, height = 8.5, tones = look, spots = 8, rng = rng })
	door(model, at * CFrame.new(0, 0, -wallAt(wide, high, 3)), Shapes.WINE, P.sand, light)
	for _, side in { -1, 1 } do
		local degrees = side * 50
		window(model, if side < 0 then "WindowA" else "WindowB", Shapes.around(at, degrees, wallAt(wide, high, 4.4), 4.4), 2.2, P.lilac, true)
	end
	chimney(model, at * CFrame.new(5, 12.2, 3) * CFrame.Angles(0, 0, math.rad(-7)), 4.4)
	Mushrooms.build(model, at * CFrame.new(8.4, 0, -4.4), { species = "classic", height = 3.4, tone = "pink", seed = rng, far = true })
	return wall
end

function draw.nightcap(model: Model, at: CFrame, look: Shapes.Tones, rng: Random, light: boolean): BasePart
	local wide, high = 10.5, 14
	local wall = Shapes.stem(model, at, high, wide, look.stem, true, "Wall")
	local edge = at * CFrame.new(0, 10.6, 0) * CFrame.Angles(math.rad(2), 0, math.rad(-3))
	local radii = v3(7.8, 14, 7.8)
	Shapes.cap(model, edge, { radius = radii.X, height = radii.Y, tones = look, spots = 0 })
	-- The end of the cap bends over in two pieces and carries a bobble.
	local bend = edge * CFrame.new(0.4, 13.2, 0)
	Kit.part(model, "TipLow", "Egg", v3(4.2, 6, 4.2), bend * CFrame.new(0.5, 0.6, 0) * CFrame.Angles(0, 0, math.rad(-32)), look.cap)
	Kit.part(model, "TipHigh", "Egg", v3(2.6, 5, 2.6), bend * CFrame.new(2.9, 2.2, 0) * CFrame.Angles(0, 0, math.rad(-78)), look.cap)
	Kit.part(model, "Bobble", "Ball", Vector3.one * 2.6, bend * CFrame.new(5.4, 1.6, 0), look.spot)
	Kit.part(model, "Band", "Egg", v3(16.4, 2.6, 16.4), edge * CFrame.new(0, 0.5, 0), look.spot)
	for index = 1, 5 do
		Shapes.spot(model, `Spot_0{index}`, edge, radii, index * 72 + 36, 0.72 + index % 2 * 0.1, 2.4 + index % 2, look.spot)
	end
	-- Attic window: a small bay with its own roof, half way up the hat.
	local bay = edge * CFrame.new(0, 6.6, -5.9)
	Kit.part(model, "Bay", "Front", v3(4, 4, 4), bay * CFrame.new(0, 0, 1), look.stem)
	Shapes.dome(model, "BayRoof", v3(2.9, 1.7, 3.2), bay * CFrame.new(0, 1.2, 0.6), look.lip)
	window(model, "Attic", bay * CFrame.new(0, -0.1, -0.9), 2, P.sand, false)
	door(model, at * CFrame.new(0, 0, -wallAt(wide, high, 3)), P.violet, P.sand, light)
	window(model, "WindowA", Shapes.around(at, -58, wallAt(wide, high, 5), 5), 2, P.raspberry, true)
	window(model, "WindowB", Shapes.around(at, 62, wallAt(wide, high, 7), 7), 1.7, P.raspberry, false)
	return wall
end

function draw.twins(model: Model, at: CFrame, look: Shapes.Tones, rng: Random, light: boolean): BasePart
	local other = Shapes.tones(if look == Shapes.TONES.lilac then "coral" else "lilac")
	local big, small = at * CFrame.new(5.4, 0, 1), at * CFrame.new(-7.4, 0, -0.6)
	local wall = Shapes.stem(model, big, 13, 11, look.stem, true, "WallBig")
	Shapes.cap(model, big * CFrame.new(0, 10.6, 0) * CFrame.Angles(0, 0, math.rad(-4)), { radius = 8.8, height = 7.6, tones = look, spots = 6, rng = rng, prefix = "Big" })
	Shapes.stem(model, small, 8.6, 8.6, other.stem, true, "WallSmall")
	Shapes.cap(model, small * CFrame.new(0, 6.6, 0) * CFrame.Angles(0, 0, math.rad(6)), { radius = 6.6, height = 6, tones = other, spots = 5, rng = rng, prefix = "Small" })
	-- The arm between them is a covered passage.
	Kit.part(model, "Passage", "Side", v3(9, 5, 5), at * CFrame.new(-1.6, 2.6, 0.4), look.stem, Shapes.SOLID)
	Kit.part(model, "PassageRoof", "Egg", v3(9.6, 3, 7), at * CFrame.new(-1.6, 5.2, 0.4), look.lip)
	window(model, "PassageWindow", at * CFrame.new(-1.8, 3, -2.1), 1.6, P.lilac, true)
	door(model, big * CFrame.new(0, 0, -wallAt(11, 13, 3)), Shapes.WINE, P.sand, light)
	window(model, "WindowBig", big * CFrame.new(-0.2, 8.2, -wallAt(11, 13, 8.2)), 1.8, P.lilac, false)
	window(model, "WindowSmall", Shapes.around(small, 6, wallAt(8.6, 8.6, 3.8), 3.8), 2.4, P.raspberry, true)
	chimney(model, small * CFrame.new(-2.6, 10.4, 2) * CFrame.Angles(0, 0, math.rad(8)), 3.6)
	return wall
end

function MushroomHouses.build(parent: Instance, at: CFrame, options: Options?): Model
	local chosen: Options = options or {}
	local rng = Shapes.rng(chosen.seed)
	local design = chosen.design or MushroomHouses.DESIGNS[rng:NextInteger(1, 3)]
	assert(draw[design], `unknown house design {design}`)
	local usual = { button = "raspberry", nightcap = "teal", twins = "coral" }
	local model = Kit.model(parent, "MushroomHouse_" .. design)
	local wall = draw[design](model, at, Shapes.tones(chosen.tone or usual[design]), rng, chosen.light == true)
	Shapes.marker(model, "DoorSpot", at * CFrame.new(if design == "twins" then 5.4 else 0, 0.2, -10.5))
	return Shapes.finish(model, wall, at)
end

return table.freeze(MushroomHouses)
