--!strict
-- The ring race: gate ring, start arch, finish arch. All are flown through along -Z. `at` is the middle of the opening.
-- Nothing is solid, a pilot who misses only misses. Marker in each: RingVolume (56 x 56 x 14).

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

type Add = Forms.Add
export type Options = { kind: ("ring" | "start" | "finish" | "photo")?, color: Color3?, order: number? }

local V = Vector3.new
local S = Forms.SPACE
local WHITE, INK, GOLD = Kit.WHITE, Kit.INK, Kit.GOLD
local UPRIGHT_RING = Forms.turn(90, 0, 0) -- degree 0 of the ring is at the top

local Course = {}

-- Opening 56. Gold tube, ten lamps, two arrows at the sides that show where the next ring lies.
local function ring(add: Add, color: Color3): Part
	local tubes = Forms.ring(add, "Ring", UPRIGHT_RING, { radius = 31, tube = 6, segments = 20, colors = { GOLD, GOLD, Kit.CREAM, Kit.CREAM } })
	for index = 1, 10 do
		local lamp = UPRIGHT_RING * Forms.around(index * 36, 34.4)
		add(string.format("Lamp_%02d", index), "Ball", Vector3.one * 4.4, lamp, color, Forms.NEON):SetAttribute("Order", index)
	end
	for _, side in { -1, 1 } do
		local wing = CFrame.new(39 * side, 0, 0)
		for index, tilt in { 32, -32 } do -- "<" lying on its side: both bars meet at the front
			local bar = wing * CFrame.new(0, if index == 1 then 2.2 else -2.2, 0) * Forms.turn(-tilt, 0, 0)
			add(`Arrow{if side < 0 then "Left" else "Right"}_0{index}`, "Egg", V(2.4, 2.4, 10), bar, color, Forms.NEON)
		end
	end
	return tubes[1]
end

local function pylon(add: Add, side: number, color: Color3)
	local suffix = if side < 0 then "Left" else "Right"
	local x = 33 * side
	add("Pylon" .. suffix, "Egg", V(12, 52, 12), CFrame.new(x, -14, 0), Kit.CREAM)
	add("PylonBelt" .. suffix, "Egg", V(12.4, 7, 12.4), CFrame.new(x, -14, 0), color)
	add("PylonFoot" .. suffix, "Ball", Vector3.one * 8, CFrame.new(x, -41, 0), color, Forms.NEON)
end

-- Two pylons, a rainbow of three lamps in the middle that count down: LightA, LightB, LightC.
local function start(add: Add, color: Color3): Part
	pylon(add, -1, color)
	pylon(add, 1, color)
	local arch = Forms.ring(add, "Arch", UPRIGHT_RING, { radius = 33, tube = 9, segments = 12, colors = { color, WHITE }, from = -90, to = 90 })
	add("Board", "Egg", V(34, 13, 9), CFrame.new(0, 40, 0), INK)
	for index, name in { "LightC", "LightB", "LightA" } do
		for _, face in { -1, 1 } do
			local tone = if name == "LightA" then S.teal else S.lamp
			local lamp = add(name .. (if face < 0 then "Front" else "Back"), "Ball", Vector3.one * 7, CFrame.new((index - 2) * 9.4 * -face, 40, 3 * face), tone, Forms.NEON)
			lamp:SetAttribute("Countdown", index)
		end
	end
	return arch[1]
end

-- A checkered rainbow, dark against light, and a star on top.
local function finish(add: Add, color: Color3): Part
	pylon(add, -1, color)
	pylon(add, 1, color)
	local first: Part? = nil
	for row = 1, 2 do
		local arch = Forms.ring(add, `Checker{row}`, UPRIGHT_RING, {
			radius = 25.5 + row * 6, tube = 6, flat = 7, segments = 14, from = -90, to = 90,
			colors = if row == 1 then { INK, WHITE } else { WHITE, INK },
		})
		first = first or arch[1]
	end
	for index = 1, 3 do
		add(`Star_0{index}`, "Egg", V(4.4, 21, 4.4), CFrame.new(0, 51, 0) * Forms.turn(0, 0, index * 60), GOLD)
	end
	return first :: Part
end

-- A picture frame in open space: four golden bars with round corners, a little camera sits on top. Opening 56 x 40.
local function photo(add: Add, color: Color3): Part
	local top = add("BarTop", "Side", V(60, 5, 5), CFrame.new(0, 22, 0), GOLD)
	add("BarBottom", "Side", V(60, 5, 5), CFrame.new(0, -22, 0), GOLD)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		add("Bar" .. suffix, "Upright", V(5, 44, 5), CFrame.new(30 * side, 0, 0), GOLD)
		add("CornerTop" .. suffix, "Ball", Vector3.one * 8, CFrame.new(30 * side, 22, 0), Kit.CREAM)
		add("CornerBottom" .. suffix, "Ball", Vector3.one * 8, CFrame.new(30 * side, -22, 0), Kit.CREAM)
	end
	add("Camera", "Block", V(15, 10, 8), CFrame.new(0, 30, 0), Kit.CREAM)
	add("CameraBelt", "Block", V(15.4, 3, 8.4), CFrame.new(0, 29, 0), color)
	add("LensRim", "Front", V(8, 8, 3), CFrame.new(0, 30, -4.6), INK)
	add("Lens", "Front", V(5.6, 5.6, 3.4), CFrame.new(0, 30, -4.7), Forms.POMPOM.lake)
	add("Flash", "Ball", Vector3.one * 3.4, CFrame.new(5, 36, 0), S.lamp, Forms.NEON)
	return top
end

-- Example: lamp 5 of a ring: 180 degrees on radius 34.4 -> (0, 0, 34.4) lying, turned upright -> (0, -34.4, 0): the lowest one.
function Course.build(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local kind: string = options.kind or "ring"
	local model = Forms.model(parent, "Race_" .. kind)
	model:SetAttribute("Order", options.order)
	local add = Forms.adder(model, at)
	local color = options.color or S.teal
	local root = if kind == "start" then start(add, color) elseif kind == "finish" then finish(add, color) elseif kind == "photo" then photo(add, color) else ring(add, color)
	Forms.marker(model, "RingVolume", at, V(56, 56, 14))
	Kit.setPivot(model, root, at)
	return model
end

return Course
