--!strict
-- Ways along and out of the cliff: wooden walk on brackets, rope railing, lookout deck with telescope, vine bridge.
--
-- DIMENSIONS
--   cliffWalk     closed ramp 0.8 thick (this is what players walk on), planks 4 deep every 4.8 studs on top,
--                 posts every 11 studs, 4.8 high, 2 ropes in one: hand rope 0.5 thick at 3.4; brackets every 16 studs
--   lookoutDeck   round deck 13 wide, sticks out 11 from the wall, 14 parts; `at` = walking level on the wall
--   vineBridge    planks 3 deep every 3.6 studs (gaps 0.6), 6 wide, sags 7 % of the span
--
-- WORKED EXAMPLE cliffWalk: points (0,0,0) -> (-24,12,0), wall behind (+Z). direction = (-0.89,0.45,0): 26.6 degrees.
-- out = direction x up = (0,0,-1), so the open side with the rope is z = -width/2 and the brackets reach to z = +width/2.
-- Like in Cliff, points run left to right as seen from the front.

local Forms = require(script.Parent.Forms)

local C, SOLID = Forms.C, Forms.SOLID
local Kit = Forms.Kit
local v3 = Vector3.new

local WOOD = Kit.mix(C.bark, C.cream, 0.42)
local WOOD_LIGHT = Kit.mix(C.bark, C.cream, 0.66)
local ROPE = C.cream

local Walks = {}

-- Posts with a sagging hand rope along floor points. 5 parts per 11 studs. An invisible wall keeps players on the path.
function Walks.ropeRailing(parent: Instance, points: { Vector3 }, opts: { name: string?, spacing: number?, height: number?, wall: boolean?, ends: boolean? }?): Model
	local options = opts or {}
	local model = Forms.model(parent, options.name or "RopeRailing")
	local line = Forms.line(points)
	local high = options.height or 3.4
	local count = math.max(1, math.round(line.total / (options.spacing or 11)))
	local first: BasePart? = nil
	local last: Vector3? = nil
	for index = 0, count do
		local foot = Forms.along(line, math.min(index / count, 0.9999) * line.total)
		local post = Kit.part(model, "RailPost", "Upright", v3(1, high + 1.4, 1), CFrame.new(foot + v3(0, high / 2, 0)), WOOD)
		first = first or post
		Forms.ball(model, "RailKnob", 1.5, foot + v3(0, high + 0.9, 0), C.pearl)
		local hand = foot + v3(0, high, 0)
		if last then
			local middle = (last + hand) / 2 - v3(0, 0.7, 0)
			Forms.rod(model, "RailRope", last, middle, 0.5, ROPE)
			Forms.rod(model, "RailRope", middle, hand, 0.5, ROPE)
			if options.wall ~= false then
				local length = (hand - last).Magnitude
				local frame = CFrame.lookAt((last + hand) / 2, hand) * CFrame.new(0, 0.4, 0)
				Kit.part(model, "RailGuard", "Block", v3(0.4, high + 2.4, length), frame, C.white, { transparency = 1, collide = true })
			end
		end
		last = hand
	end
	return Forms.finish(model, first :: BasePart, CFrame.new(points[1]))
end

function Walks.cliffWalk(parent: Instance, points: { Vector3 }, width: number, opts: { name: string?, seed: number?, rail: boolean? }?): Model
	local options = opts or {}
	local rng = Forms.rng(options.seed or 11)
	local model = Forms.model(parent, options.name or "CliffWalk")
	local wide = math.max(width, 6)
	local first: BasePart? = nil
	local edge: { Vector3 } = {}
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local length = (b - a).Magnitude
		local direction = (b - a).Unit
		local out = Forms.outward(direction)
		-- Frame of the ramp: X to the open side, Y out of the boards, -Z along the walk.
		local frame = CFrame.lookAt((a + b) / 2, b)
		local ramp = Kit.part(model, "WalkRamp", "Block", v3(wide - 0.8, 0.8, length + 1), frame * CFrame.new(0, -0.62, 0), WOOD, SOLID)
		first = first or ramp
		local planks = math.max(1, math.round(length / 4.8))
		for plank = 1, planks do
			local along = ((plank - 0.5) / planks - 0.5) * length
			local turn = CFrame.Angles(0, math.rad(rng:NextNumber(-3, 3)), 0)
			local color = if plank % 3 == 0 then WOOD else WOOD_LIGHT
			local size = v3(wide + rng:NextNumber(0, 1), 0.9, length / planks - 0.5)
			local place = frame * CFrame.new(0, -0.45, -along) * turn
			Forms.loaf(model, "WalkPlank", size, place, Forms.vary(color, rng, 0.05), SOLID)
		end
		local brackets = math.max(1, math.round(length / 16))
		for bracket = 1, brackets do
			local place = a:Lerp(b, (bracket - 0.5) / brackets)
			local tip = place + out * (wide / 2 - 0.8) - v3(0, 1.2, 0)
			local root = place - out * (wide / 2 + 1.5) - v3(0, wide * 0.95, 0)
			Forms.rod(model, "WalkBracket", root, tip, 1.3, WOOD)
			Forms.rod(model, "WalkBeam", place - out * (wide / 2 + 2) - v3(0, 1.4, 0), tip + out * 0.8, 1.1, WOOD)
		end
		if index == 1 then
			table.insert(edge, a + out * (wide / 2 - 0.2))
		end
		table.insert(edge, b + out * (wide / 2 - 0.2))
	end
	if options.rail ~= false then
		Walks.ropeRailing(model, edge, { name = "WalkRail" })
	end
	Forms.point(model, "WalkStart", CFrame.new(points[1]))
	Forms.point(model, "WalkEnd", CFrame.new(points[#points]))
	return Forms.finish(model, first :: BasePart, CFrame.new(points[1]))
end

-- `at`: middle of the walking level where the deck leaves the wall, front away from the wall.
function Walks.lookoutDeck(parent: Instance, at: CFrame, opts: { name: string? }?): Model
	local options = opts or {}
	local model = Forms.model(parent, options.name or "LookoutDeck")
	local middle = at * CFrame.new(0, 0, -5.5)
	local deck = Forms.cake(model, "DeckTop", v3(14.6, 1.8, 14.6), middle * CFrame.new(0, -0.9, 0), WOOD_LIGHT, SOLID)
	Forms.cake(model, "DeckRim", v3(12, 2.2, 12), middle * CFrame.new(0, -2.5, 0), WOOD, SOLID)
	Forms.rod(model, "DeckBrace", (at * CFrame.new(0, -11, 1.5)).Position, (middle * CFrame.new(0, -3, -2)).Position, 2, WOOD)
	-- One closed round rail of 5 posts and 4 bars, open at the back.
	local last: Vector3? = nil
	for index = 1, 5 do
		local angle = math.rad((index - 3) * 52)
		local place = (middle * CFrame.new(-math.sin(angle) * 6.2, 0, -math.cos(angle) * 6.2)).Position
		if index % 2 == 1 then
			Kit.part(model, "DeckPost", "Upright", v3(1.1, 4.4, 1.1), CFrame.new(place + v3(0, 1.8, 0)), WOOD, SOLID)
		end
		local hand = place + v3(0, 3.6, 0)
		if last then
			Forms.rod(model, "DeckRail", last, hand, 0.8, C.cream, SOLID)
		end
		last = hand
	end
	-- Telescope: foot, tube, wide end, eye ring.
	local eye = middle * CFrame.new(0, 4.6, -2.6) * CFrame.Angles(math.rad(12), 0, 0)
	Kit.part(model, "ScopeFoot", "Upright", v3(1.2, 4.4, 1.2), middle * CFrame.new(0, 2, -2.6), C.violet, SOLID)
	Kit.part(model, "ScopeTube", "Front", v3(1.9, 1.9, 5), eye, C.pink)
	Kit.part(model, "ScopeEnd", "Front", v3(2.8, 2.8, 1.8), eye * CFrame.new(0, 0, -2.6), Kit.GOLD)
	Forms.point(model, "TelescopePoint", middle * CFrame.new(0, 3, 0.6))
	return Forms.finish(model, deck, at)
end

-- Hanging bridge between two floor points, 45 parts for a span of 40: planks, vine ropes, posts, invisible guards.
function Walks.vineBridge(parent: Instance, a: Vector3, b: Vector3, width: number?, opts: { name: string?, seed: number? }?): Model
	local options = opts or {}
	local rng = Forms.rng(options.seed or 13)
	local model = Forms.model(parent, options.name or "VineBridge")
	local wide = width or 6
	local span = (b - a).Magnitude
	local sag = span * 0.07
	local function at(t: number): Vector3
		return a:Lerp(b, t) - v3(0, sag * 4 * t * (1 - t), 0)
	end
	local count = math.max(4, math.round(span / 3.6))
	local first: BasePart? = nil
	for index = 1, count do
		local from, to = at((index - 1) / count), at(index / count)
		local frame = CFrame.lookAt((from + to) / 2, to) * CFrame.new(0, -0.5, 0)
		local size = v3(wide + rng:NextNumber(-0.4, 0.6), 1, span / count - 0.6)
		local color = if index % 3 == 0 then WOOD else WOOD_LIGHT
		local plank = Forms.loaf(model, "BridgePlank", size, frame, Forms.vary(color, rng, 0.05), SOLID)
		first = first or plank
		Forms.move(plank, "Sway", 1.2, 5, index / count)
	end
	local side = (v3(b.X - a.X, 0, b.Z - a.Z).Unit):Cross(Vector3.yAxis)
	local ropes = math.max(4, math.round(span / 9))
	for _, left in { -1, 1 } do
		local shift = side * (left * (wide / 2 + 0.2))
		for index = 1, ropes do
			local t0, t1 = (index - 1) / ropes, index / ropes
			local from = at(t0) + shift + v3(0, 3.4 + math.abs(t0 - 0.5) * 1.6, 0)
			local to = at(t1) + shift + v3(0, 3.4 + math.abs(t1 - 0.5) * 1.6, 0)
			Forms.rod(model, "BridgeVine", from, to, 0.8, C.forest)
			if index > 1 then
				Forms.rod(model, "BridgeHanger", at(t0) + shift, from, 0.4, C.moss)
				if index % 2 == 0 then
					local color = if left > 0 then C.pink else C.pearl
					Forms.egg(model, "BridgeBlossom", v3(1.9, 1.5, 1.9), CFrame.new(from), color)
				end
			end
			local guard = CFrame.lookAt((from + to) / 2, to) * CFrame.new(0, -1, 0)
			local size = v3(0.4, 5.4, (to - from).Magnitude)
			Kit.part(model, "BridgeGuard", "Block", size, guard, C.white, { transparency = 1, collide = true })
		end
		for _, foot in { a, b } do
			local post = CFrame.new(foot + shift + v3(0, 2.2, 0))
			Kit.part(model, "BridgePost", "Upright", v3(1.5, 5.6, 1.5), post, WOOD, SOLID)
			Forms.ball(model, "BridgeKnob", 2.2, foot + shift + v3(0, 5.2, 0), C.pearl)
		end
	end
	return Forms.finish(model, first :: BasePart, CFrame.new(a))
end

return Walks
