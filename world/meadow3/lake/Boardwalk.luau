--!strict
-- Stilt boardwalk: a plank path on legs that follows any line, plus the pieces that hang on it.
--   Boardwalk.path(parent, points, width, rng, opts)   chained segments; `points` are world positions of the deck top
--   Boardwalk.hut / platform / stairs / build          `at` = middle of the deck top; build = everything as one set piece
--
--   planks     2.7 long every 3 studs (gap 0.3), 0.7 thick, a little crooked
--   legs       a pair every 9 studs, 1.4 thick, they lean out by 5 degrees
--   rail       rope posts 3.6 high with coloured knobs, two ropes that sag; every third pair carries a lantern
--   platform   18 wide, round, half open rail, disc of 14
--   hut        12 wide inside, open to the front, roof up to 14
--
-- Worked example: points (0,3,0) and (0,3,-30), width 7. Big.curve gives a point every 3 studs, so 11 points and 10 planks.
-- Plank 1 sits at (0, 2.65, -1.5), its front looks to -Z, X is the width. The first pair of legs stands at x = +-3.1.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Big = require(World.Big)
local U = require(script.Parent.Util)

local v3 = Vector3.new
local C = U.C
local SOLID = U.SOLID

local Boardwalk = {}

export type PathOptions = { depth: number?, rail: string?, lanterns: boolean? } -- rail: "both" (default), "left", "right", "none"

local KNOBS = { C.coral, C.white, C.lilac, C.white }

local function plankTone(rng: Random): Color3
	return Kit.mix(C.peach, C.sand, rng:NextNumber(0, 0.9))
end

function Boardwalk.path(parent: Instance, points: { Vector3 }, width: number, rng: Random, opts: PathOptions?): Model
	local depth = opts and opts.depth or 9
	local rail = opts and opts.rail or "both"
	local lanterns = not (opts and opts.lanterns == false)
	local model = Kit.model(parent, "Boardwalk")
	local line = Big.curve(points, 3)
	local first: Part? = nil
	for index = 1, #line - 1 do
		local a, b = line[index], line[index + 1]
		local slope = math.deg(math.atan2(math.abs(b.Y - a.Y), v3(b.X - a.X, 0, b.Z - a.Z).Magnitude))
		if slope > 35 then
			warn(`Boardwalk: {math.round(slope)} degrees at piece {index}, use stairs there`)
		end
		local frame = CFrame.lookAt((a + b) / 2, b)
		local long = math.max((b - a).Magnitude - 0.3, 0.8)
		local size = v3(width + rng:NextNumber(-0.3, 0.5), 0.7, long)
		local plank = Kit.part(model, string.format("Plank_%02d", index), "Block", size, frame * CFrame.new(rng:NextNumber(-0.15, 0.15), -0.35, 0) * U.tilt(0, rng:NextNumber(-2.5, 2.5), 0), plankTone(rng), SOLID)
		U.ground(plank)
		first = first or plank
	end

	-- Two beams under the planks, one piece per three planks.
	for index = 1, #line - 1, 3 do
		local last = math.min(index + 3, #line)
		for _, side in { -1, 1 } do
			local function under(place: number): Vector3
				local ahead = line[math.min(place + 1, #line)]
				local behind = line[math.max(place - 1, 1)]
				return (CFrame.lookAt(line[place], line[place] + (ahead - behind)) * CFrame.new(side * width * 0.32, -1.1, 0)).Position
			end
			U.rod(model, "Beam", under(index), under(last), 0.9, C.bark)
		end
	end

	-- Legs, posts and ropes
	local count = math.max(math.round((#line - 1) / 3), 1)
	local before: { [number]: Vector3 } = {}
	for pair = 0, count do
		local place = 1 + math.round(pair * (#line - 1) / count)
		local ahead = line[math.min(place + 1, #line)]
		local behind = line[math.max(place - 1, 1)]
		local forward = v3(ahead.X - behind.X, 0, ahead.Z - behind.Z)
		local frame = CFrame.lookAt(line[place], line[place] + forward)
		for _, side in { -1, 1 } do
			local edge = frame * CFrame.new(side * (width / 2 - 0.4), 0, 0)
			local leg = edge * U.tilt(0, 0, side * 5) * CFrame.new(0, -0.8 - depth / 2, 0)
			Kit.part(model, "Leg", "Upright", v3(1.4, depth, 1.4), leg, C.bark, SOLID)
			local name = if side < 0 then "left" else "right"
			if rail == "both" or rail == name then
				local post = edge * CFrame.new(0, 1.5, 0)
				Kit.part(model, "Post", "Upright", v3(0.9, 3.9, 0.9), post, C.cream, SOLID)
				Kit.part(model, "Knob", "Ball", Vector3.one * 1.35, edge * CFrame.new(0, 3.6, 0), KNOBS[pair % #KNOBS + 1])
				local top = (edge * CFrame.new(0, 2.9, 0)).Position
				local known = before[side]
				if known then
					U.rope(model, "Rope", known, top, 0.8, C.white)
				end
				before[side] = top
				if lanterns and pair % 3 == 1 and (side == 1) == (pair % 2 == 0) then
					-- The arm of the lantern (+X) hangs over the water, not in the way.
					local turn = if side > 0 then CFrame.identity else CFrame.Angles(0, math.pi, 0)
					U.lantern(model, edge * CFrame.new(side * 0.3, 0, 0) * turn, 7, C.bark, C.raspberry, false)
				end
			end
		end
	end
	U.point(model, "PathStart", CFrame.lookAt(line[1], line[2]))
	U.point(model, "PathEnd", CFrame.lookAt(line[#line], line[#line] * 2 - line[#line - 1]))
	return U.finish(model, first :: Part, CFrame.lookAt(line[1], v3(line[2].X, line[1].Y, line[2].Z)))
end

-- Round platform for catching. The way in is at the back (+Z). 38 parts with 9 posts.
function Boardwalk.platform(parent: Instance, at: CFrame, opts: U.Options?): Model
	local rng = U.random(opts)
	local depth = opts and opts.depth or 9
	local model = Kit.model(parent, "FishingPlatform")
	local deck = Kit.part(model, "Deck", "Upright", v3(19, 1.2, 19), at * CFrame.new(0, -0.66, 0), Kit.mix(C.peach, C.sand, 0.4), SOLID)
	U.ground(deck)
	Kit.part(model, "DeckRim", "Upright", v3(20, 0.8, 20), at * CFrame.new(0, -0.95, 0), C.bark)
	U.ground(Kit.part(model, "SpotDisc", "Upright", v3(14, 0.4, 14), at * CFrame.new(0, 0.05, 0), C.cream, SOLID))
	local before: Vector3? = nil
	for index = 0, 6 do -- 135 to the left over the front to 135 on the right, so the back stays open
		local degrees = -132 + index * 44
		local post = U.around(at, degrees, 8.9, 0)
		Kit.part(model, "Post", "Upright", v3(1.2, depth + 3.6, 1.2), post * CFrame.new(0, 1.8 - depth / 2, 0), C.cream, SOLID)
		Kit.part(model, "Knob", "Ball", Vector3.one * 1.7, post * CFrame.new(0, 3.8, 0), KNOBS[index % #KNOBS + 1])
		local top = (post * CFrame.new(0, 2.8, 0)).Position
		-- The front stays free for throwing: no rope between the two middle posts.
		if before and index ~= 3 and index ~= 4 then
			U.rope(model, "Rope", before :: Vector3, top, 0.7, C.white)
		end
		before = top
	end
	-- A barrel with a bubble in it and a stool.
	local barrel = U.around(at, 100, 6.9, 0)
	Kit.part(model, "Barrel", "Upright", v3(2.6, 3, 2.6), barrel * CFrame.new(0, 1.5, 0), C.coral, SOLID)
	Kit.part(model, "BarrelBelly", "Egg", v3(3.1, 3.4, 3.1), barrel * CFrame.new(0, 1.5, 0), C.coral)
	local bubble = Kit.part(model, "BarrelBubble", "Ball", Vector3.one * 2.2, barrel * CFrame.new(0, 3.6, 0), C.water, U.BUBBLE)
	U.motion(bubble, { Bob = 0.35 })
	U.lantern(model, U.around(at, 146, 8.6, 0), 6.5, C.bark, C.raspberry, true)
	local wide = rng:NextNumber(2.2, 2.6)
	Kit.part(model, "Stool", "Upright", v3(wide, 1.3, wide), U.around(at, 240, 6.8, 0.65), C.lilac, SOLID)
	U.point(model, "CastPoint", at * CFrame.new(0, 0.5, -7))
	return U.finish(model, deck, at)
end

-- Round hut on legs, 14 wide, open to the front. Striped awning, dome roof.
function Boardwalk.hut(parent: Instance, at: CFrame, opts: U.Options?): Model
	local depth = opts and opts.depth or 9
	local model = Kit.model(parent, "BoardwalkHut")
	local deck = Kit.part(model, "Deck", "Upright", v3(17, 1.2, 17), at * CFrame.new(0, -0.66, 0), Kit.mix(C.peach, C.sand, 0.5), SOLID)
	U.ground(deck)
	for index = 1, 6 do
		Kit.part(model, "Leg", "Upright", v3(1.6, depth, 1.6), U.around(at, index * 60, 7, -1 - depth / 2) * U.tilt(-4, 0, 0), C.bark, SOLID)
	end
	-- Wall: 10 staves from 55 to 305 degrees, radius 6.6
	for index = 0, 9 do
		local degrees = 60 + index * 240 / 9
		local tone = if index % 2 == 0 then C.cream else Kit.mix(C.cream, C.pink, 0.55)
		Kit.part(model, "Wall", "Block", v3(3.3, 7, 1), U.around(at, degrees, 6.6, 3.5), tone, SOLID)
	end
	for _, degrees in { 40, -40 } do
		Kit.part(model, "DoorPost", "Upright", v3(1.3, 7.4, 1.3), U.around(at, degrees, 6.7, 3.7), C.coral, SOLID)
	end
	Kit.part(model, "Counter", "Block", v3(6.4, 2.6, 1.8), at * CFrame.new(0, 1.3, 2.6), C.lilac, SOLID)
	Kit.part(model, "CounterTop", "Block", v3(7.2, 0.5, 2.6), at * CFrame.new(0, 2.8, 2.6), C.cream, SOLID)
	for index, tone in { C.coral, C.lamp, C.glow } do
		Kit.part(model, "Jar", "Ball", Vector3.one * 1.4, at * CFrame.new(-3.6 + index * 1.8, 3.7, 2.6), tone, U.BUBBLE)
	end
	-- Roof: rim, dome, wreath of round flaps in two colours
	Kit.part(model, "RoofRim", "Upright", v3(16.4, 0.9, 16.4), at * CFrame.new(0, 7.4, 0), C.cream)
	U.dome(model, "Roof", v3(16, 5.6, 16), at * CFrame.new(0, 7.7, 0), C.coral)
	for index = 1, 14 do
		Kit.part(model, "Flap", "Egg", v3(3.7, 2.6, 1.3), U.around(at, index * 360 / 14, 8, 7), if index % 2 == 0 then C.coral else C.white)
	end
	Kit.part(model, "RoofBall", "Ball", Vector3.one * 2, at * CFrame.new(0, 13.7, 0), C.lamp)
	local lamp = Kit.part(model, "Lamp", "Ball", Vector3.one * 1.7, at * CFrame.new(0, 6.2, -1), C.lamp, U.NEON)
	Kit.light(lamp, "Glow", 18, 0.8, C.lamp)
	U.motion(lamp, { Sway = 6 })
	U.point(model, "Keeper", at * CFrame.new(0, 0, 4.6))
	return U.finish(model, deck, at)
end

-- Steps down into the water. `at` = edge of the deck, front (-Z) looks down the steps. drop = height, default 4.
function Boardwalk.stairs(parent: Instance, at: CFrame, opts: U.Options?): Model
	local drop = opts and opts.height or 4
	local width = opts and opts.width or 7
	local model = Kit.model(parent, "WaterSteps")
	local count = math.max(math.ceil(drop / 0.9), 2)
	local rise = drop / count
	local first: Part? = nil
	for index = 1, count do -- run 1.9: 25 degrees
		local step = Kit.part(model, `Step_0{index}`, "Block", v3(width, 0.7, 2.2), at * CFrame.new(0, -index * rise - 0.35, 0.95 - index * 1.9), if index % 2 == 0 then C.peach else C.sand, SOLID)
		U.ground(step)
		first = first or step
	end
	local foot = at * CFrame.new(0, -drop, -count * 1.9)
	for _, side in { -1, 1 } do
		local x = side * (width / 2 + 0.2)
		U.rod(model, "Cheek", (at * CFrame.new(x, -0.9, 0.4)).Position, (foot * CFrame.new(x, -0.9, 0)).Position, 0.9, C.bark)
		local high, low = at * CFrame.new(x, 3, -0.4), foot * CFrame.new(x, 2.6, 0.4)
		U.rod(model, "Handrail", high.Position, low.Position, 0.6, C.white)
		Kit.part(model, "PostHigh", "Upright", v3(0.9, 4, 0.9), high * CFrame.new(0, -1.7, 0), C.cream, SOLID)
		Kit.part(model, "PostLow", "Upright", v3(0.9, 6, 0.9), low * CFrame.new(0, -2.7, 0), C.cream, SOLID)
		Kit.part(model, "Knob", "Ball", Vector3.one * 1.4, high * CFrame.new(0, 0.5, 0), C.coral)
		Kit.part(model, "Knob", "Ball", Vector3.one * 1.4, low * CFrame.new(0, 0.5, 0), C.coral)
	end
	return U.finish(model, first :: Part, at)
end

-- The whole set: 38 studs of curved path with hut, platform and steps. `at` = start of the path on the deck top, it runs to
-- -Z. Four models in one; the largest one alone stays below the budget.
function Boardwalk.build(parent: Instance, at: CFrame, opts: U.Options?): Model
	local rng = U.random(opts)
	local set = Kit.model(parent, "BoardwalkSet")
	local points = {}
	for _, spot in { v3(0, 0, 0), v3(3, 0, -12), v3(-1, 1, -24), v3(-9, 1, -35) } do
		table.insert(points, (at * CFrame.new(spot)).Position)
	end
	local path = Boardwalk.path(set, points, 7, rng, { depth = opts and opts.depth })
	-- The path ends heading to the front left (about 37 degrees); the platform joins with its open back.
	local last = points[4]
	local yaw = CFrame.Angles(0, math.rad(37), 0)
	local platformAt = at.Rotation * yaw + last
	Boardwalk.platform(set, platformAt * CFrame.new(0, 0, -9), { rng = rng, depth = opts and opts.depth })
	Boardwalk.hut(set, at * CFrame.new(0, 0, 8), { rng = rng, depth = opts and opts.depth })
	return U.finish(set, path.PrimaryPart :: BasePart, at)
end

return Boardwalk
