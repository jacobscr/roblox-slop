--!strict
-- Mushroom Hill: slide pieces that fit together. Same idea as Big.slide (tag Slide, attribute MaxSpeed, solid floor that
-- falls at least 0.12 per stud), but round rails, a pale stripe down the middle, tunnel rings and a pool at the end.
--
-- Frames: `at` = middle of the sliding surface at the upper end, front (-Z) looks where the ride goes, level.
-- Every piece returns the model and the frame of its lower end, which is the `at` of the next one.
--   piece      length            drop (default)   parts
--   straight   24                8                7
--   bank       radius 22, 90 deg 10               33 (6 stretches)
--   tunnel     18                6                16
--   pool       disc 24           0                35
-- Width 7 between the rails.
--
-- Example straight at identity: end frame (0, -8, -24). Fall 0.33 per stud = 18 degrees.
-- Example bank +90, radius 22: turns to the left (-X), end (-22, -10, -22) looking to -X, fall 10 / 34.6 = 16 degrees.
-- The floor of a bend leans only 6 degrees: the controller rides along the steepest line, a real bank would steer players
-- into the inner rail. The bend looks banked because the outer rail is doubled.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Shapes = require(script.Parent.Shapes)

local v3 = Vector3.new
local mix = Kit.mix
local P = Shapes.PALETTE
local SOLID = Shapes.SOLID

export type Options = {
	color: Color3?,
	width: number?,
	length: number?,
	drop: number?,
	radius: number?,
	degrees: number?, -- bank: positive turns left, negative right
	speed: number?, -- MaxSpeed, 20..60, default 42
	seed: (number | Random)?,
}

local SlidePieces = {}

local function start(parent: Instance, name: string, options: Options): (Model, number, Color3)
	local model = Kit.model(parent, name)
	model:SetAttribute("MaxSpeed", options.speed or 42)
	Shapes.tag(model, "Slide")
	return model, options.width or 7, options.color or P.pink
end

-- Floor, stripe and rails for one stretch of the track.
local function stretch(model: Model, index: number, a: Vector3, b: Vector3, width: number, color: Color3, roll: number, outer: number)
	local name = string.format("%02d", index)
	local frame = CFrame.lookAt((a + b) / 2, b) * CFrame.Angles(0, 0, math.rad(roll))
	local long = (b - a).Magnitude + 0.9
	Kit.part(model, "Floor_" .. name, "Block", v3(width, 1, long), frame * CFrame.new(0, -0.5, 0), color, SOLID)
	Kit.part(model, "Stripe_" .. name, "Block", v3(width * 0.34, 0.5, long - 0.1), frame * CFrame.new(0, -0.2, 0), mix(color, P.white, 0.6))
	for _, side in { -1, 1 } do
		local rail = frame * CFrame.new(side * (width / 2 + 0.7), 0.5, 0)
		Kit.part(model, (if side < 0 then "RailLeft_" else "RailRight_") .. name, "Front", v3(2.6, 2.6, long + 0.5), rail, mix(color, P.raspberry, 0.55), SOLID)
		if side == outer then
			Kit.part(model, "RailHigh_" .. name, "Front", v3(2.2, 2.2, long + 0.6), rail * CFrame.new(side * 0.7, 1.9, 0), mix(color, P.white, 0.45), SOLID)
		end
	end
end

local function ends(model: Model, at: CFrame, out: CFrame): (Model, CFrame)
	local first = model:FindFirstChild("Floor_01") :: BasePart
	Shapes.marker(model, "SlideIn", at)
	Shapes.marker(model, "SlideOut", out)
	return Shapes.finish(model, first, at), out
end

function SlidePieces.straight(parent: Instance, at: CFrame, options: Options?): (Model, CFrame)
	local chosen: Options = options or {}
	local model, width, color = start(parent, "SlideStraight", chosen)
	local out = at * CFrame.new(0, -(chosen.drop or 8), -(chosen.length or 24))
	stretch(model, 1, at.Position, out.Position, width, color, 0, 0)
	-- A soft band where two pieces meet.
	Kit.part(model, "Band", "Side", v3(width + 5, 1.7, 1.7), at * CFrame.new(0, -0.95, 0), P.cream)
	return ends(model, at, out)
end

function SlidePieces.bank(parent: Instance, at: CFrame, options: Options?): (Model, CFrame)
	local chosen: Options = options or {}
	local model, width, color = start(parent, "SlideBank", chosen)
	local radius, degrees, drop = chosen.radius or 22, chosen.degrees or 90, chosen.drop or 10
	local sign = if degrees > 0 then 1 else -1
	local center = at * CFrame.new(-sign * radius, 0, 0) -- positive = left = -X
	local count = math.max(math.round(math.abs(degrees) / 15), 2)
	local function frameAt(t: number): CFrame
		return center * CFrame.new(0, -drop * t, 0) * CFrame.Angles(0, math.rad(degrees) * t, 0) * CFrame.new(sign * radius, 0, 0)
	end
	for index = 1, count do
		-- Turning left the outer side is the right one; a positive roll lifts +X.
		stretch(model, index, frameAt((index - 1) / count).Position, frameAt(index / count).Position, width, color, 6 * sign, sign)
	end
	Kit.part(model, "Band", "Side", v3(width + 5, 1.7, 1.7), at * CFrame.new(0, -0.95, 0), P.cream)
	return ends(model, at, frameAt(1))
end

-- Three hoops and a glass skin between them. Inside 9.4 high, a rider sits, so nobody bumps anything.
function SlidePieces.tunnel(parent: Instance, at: CFrame, options: Options?): (Model, CFrame)
	local chosen: Options = options or {}
	local model, width, color = start(parent, "SlideTunnel", chosen)
	local length, drop = chosen.length or 18, chosen.drop or 6
	local out = at * CFrame.new(0, -drop, -length)
	stretch(model, 1, at.Position, out.Position, width, color, 0, 0)
	local line = CFrame.lookAt(at.Position, out.Position)
	local long = (out.Position - at.Position).Magnitude
	local colors = { P.lilac, P.cream, P.coral }
	for index = 1, 3 do
		local hoop = line * CFrame.new(0, 3.2, -long * (index - 0.5) / 3)
		Shapes.hoop(model, `Hoop_0{index}`, width + 8, width + 4.4, 2, hoop * CFrame.Angles(math.rad(90), 0, 0), colors[index])
	end
	local skin = Kit.part(model, "Skin", "Front", v3(width + 5.4, width + 5.4, long * 0.7), line * CFrame.new(0, 3.2, -long / 2), mix(Shapes.GLOW, P.white, 0.5), { material = Enum.Material.Glass, transparency = 0.75 })
	skin.CastShadow = false
	-- Small hats on the hoops: from outside it is a caterpillar.
	for index = 1, 3 do
		local top = line * CFrame.new(0, 3.2 + width / 2 + 3.6, -long * (index - 0.5) / 3)
		Shapes.dome(model, `HoopHat_0{index}`, v3(2.4, 1.8, 2.4), top, P.raspberry)
		Kit.part(model, `HoopDot_0{index}`, "Egg", v3(1.4, 0.5, 1.4), top * CFrame.new(0, 1.7, 0), P.cream)
	end
	return ends(model, at, out)
end

-- Landing pool. `at` = where the last slide ends, 1.5 above the ground. The floor is a flat run-out, the water is ankle deep.
-- Not tagged as a slide: here the ride ends (flat ground for 0.25 seconds lets go of the rider).
function SlidePieces.pool(parent: Instance, at: CFrame, options: Options?): Model
	local chosen: Options = options or {}
	local model = Kit.model(parent, "SlidePool")
	local center = at * CFrame.new(0, -1.5, -12.5)
	local floor = Kit.part(model, "PoolFloor", "Upright", v3(24, 1, 24), center * CFrame.new(0, -0.4, 0), mix(P.water, P.white, 0.5), SOLID)
	Shapes.ground(floor)
	Kit.part(model, "Water", "Upright", v3(23.4, 0.5, 23.4), center * CFrame.new(0, 0.55, 0), P.water, { transparency = 0.35, reflectance = 0.08 }).CastShadow = false
	for index = 0, 17 do
		-- 0 = front. The place under the slide (180) and the exit in front (0) stay open.
		local degrees = index * 20
		if index ~= 9 and index ~= 0 then
			local color = if index % 3 == 0 then P.cream elseif index % 3 == 1 then P.pink else P.coral
			Kit.part(model, string.format("Pillow_%02d", index), "Egg", v3(5.4, 3, 4), Shapes.around(center, degrees, 12.4, 0.5), color)
		end
	end
	for index = 1, 12 do
		-- Foam: small, only near the slide, where people splash.
		local foam = Shapes.around(center, 180 + (index % 5 - 2) * 17, 4 + index % 4 * 1.7, 0.75)
		local puff = Kit.part(model, string.format("Foam_%02d", index), "Egg", v3(1.8 + index % 3 * 0.6, 0.9, 1.8 + index % 3 * 0.6), foam, P.white)
		Shapes.moves(puff, "Bob", 0.25, 1.6 + index % 4 * 0.3)
	end
	for _, side in { -1, 1 } do
		-- Two spitting snouts beside the slide.
		Kit.part(model, if side < 0 then "SnoutA" else "SnoutB", "Egg", v3(3.4, 4.6, 3.4), center * CFrame.new(side * 7, 1.6, 10.6), P.lilac)
		Kit.part(model, if side < 0 then "SnoutHoleA" else "SnoutHoleB", "Egg", v3(1.4, 1.4, 1), center * CFrame.new(side * 6.6, 2.6, 9.1), Shapes.WINE)
	end
	Shapes.marker(model, "PoolExit", center * CFrame.new(0, 0.3, -14))
	return Shapes.finish(model, floor, center * CFrame.new(0, 0, 0))
end

export type Piece = { kind: "straight" | "bank" | "tunnel" | "pool", options: Options? }

-- Builds a list of pieces one after the other. Returns the folder and the last frame.
-- Example: straight, bank +90, tunnel, pool from (0, 40, 0): ends (0, 32, -24), (-22, 22, -46), (-40, 16, -46).
function SlidePieces.run(parent: Instance, at: CFrame, pieces: { Piece }): (Folder, CFrame)
	local folder = Kit.folder(parent, "SlideRun")
	local frame = at
	for _, piece in pieces do
		if piece.kind == "straight" then
			local _, after = SlidePieces.straight(folder, frame, piece.options)
			frame = after
		elseif piece.kind == "bank" then
			local _, after = SlidePieces.bank(folder, frame, piece.options)
			frame = after
		elseif piece.kind == "tunnel" then
			local _, after = SlidePieces.tunnel(folder, frame, piece.options)
			frame = after
		else
			SlidePieces.pool(folder, frame, piece.options)
		end
	end
	return folder, frame
end

return table.freeze(SlidePieces)
