--!strict
-- Hero landmark of the forest: the Canopy Village. Kit of parts (deck, ropeBridge, spiralStair, treehouse, crowsNest,
-- lanternString, lift, zipPost) and `village`, which puts a good default together.
--
-- DIMENSIONS (local studs, front -Z looks to the village path, pivot on the ground in the middle of the three trunks)
--   tree   x, z        height  trunk   decks (surface height: radius)     way up from it
--   A      0, 26       120     17      30: 16   55: 14.5   80: 14         stair 0 to 30, stair 55 to 80
--   B      36, -26     116     16.5    30: 15   80: 14                    lift 0 to 80, bough walk 80 to 90 (nest)
--   C      -36, -22    100     15.5    30: 15   55: 14.5                  stair 30 to 55
--   bridges: A30-B30, B30-C30, A55-C55, A80-B80, B80-nest
--   Loop: ground, stair A, deck A30, bridge, C30 (or over B30), stair C, C55, bridge, A55, stair A, A80, bridge, B80, nest.
--   Stairs climb 31 degrees, bridges at most 27, the walk to the nest 22. A player is 5 studs tall, decks are 25 apart.
--
-- YAW: 0 looks to -Z, 90 to -X (Kit.at). Example: A (0, 26) to B (36, -26): atan2(0 - 36, 26 + 26) = -34.7 = 325 degrees,
-- and direction(325) = (-sin 325, -cos 325) = (0.57, -0.82), which is indeed (36, -52) / 63.2.

local Shape = require(script.Parent.Shape)
local GiantTree = require(script.Parent.GiantTree)
local Kit = Shape.Kit
local C = Shape.C
local SOLID, HIDDEN = Shape.SOLID, Shape.HIDDEN
local v3 = Vector3.new

local Canopy = {}

-- Decks -------------------------------------------------------------------------

export type Gap = { yaw: number, width: number } -- opening in the railing, width in studs
export type DeckOpts = {
	name: string?,
	radius: number?, -- 15
	trunk: number?, -- radius of the trunk that goes through it; 0 = closed floor
	below: number?, -- the struts start this far below on the trunk; 0 = no struts
	gaps: { Gap }?,
	hatch: { from: number, to: number }?, -- no floor between these yaws (from < to), for a stair that comes up
	lamps: boolean?, -- lamps on the gate posts, default true
}

local SECTORS = 12
local RAIL = 3.3

local function railing(model: Model, at: CFrame, radius: number, gaps: { Gap }, lamps: boolean)
	local edge = radius - 0.7
	local spans: { { from: number, to: number } } = {}
	local sorted = table.clone(gaps)
	table.sort(sorted, function(a: Gap, b: Gap): boolean
		return a.yaw % 360 < b.yaw % 360
	end)
	for index, gap in sorted do
		local after = sorted[index % #sorted + 1]
		local from = gap.yaw % 360 + math.deg(math.asin(gap.width / 2 / edge))
		local to = after.yaw % 360 - math.deg(math.asin(after.width / 2 / edge))
		if index == #sorted then
			to += 360
		end
		table.insert(spans, { from = from, to = to })
	end
	if #spans == 0 then
		table.insert(spans, { from = 0, to = 360 })
	end
	local serial = 0
	for _, span in spans do
		local arc = span.to - span.from
		if arc <= 2 then
			continue
		end
		local steps = math.max(math.round(math.rad(arc) * edge / 8.8), 1)
		local before: Vector3? = nil
		for step = 0, steps do
			serial += 1
			local foot = Shape.direction(span.from + arc * step / steps) * edge
			local gate = #gaps > 0 and (step == 0 or step == steps)
			local top = if gate then 4.8 else RAIL + 0.5
			if #gaps > 0 or step < steps then -- a closed circle would put the last post into the first
				Shape.tube(model, string.format("Post_%02d", serial), at * (foot - v3(0, 1, 0)), at * (foot + v3(0, top, 0)), if gate then 1.5 else 1.1, C.bark, SOLID)
			end
			if gate and lamps then
				Shape.lamp(model, string.format("GateLamp_%02d", serial), 2, at * (foot + v3(0, top + 0.6, 0)))
			end
			local hand = foot + v3(0, RAIL, 0)
			if before then
				Shape.tube(model, string.format("Rail_%02d", serial), at * before, at * hand, 0.9, Shape.WOOD, SOLID)
			end
			before = hand
		end
	end
end

-- Round platform of wedge-like boards around a trunk. `at` = middle of its surface.
function Canopy.deck(parent: Instance, at: CFrame, options: DeckOpts?): Model
	local opts: DeckOpts = options or {}
	local radius, trunk = opts.radius or 15, opts.trunk or 7
	local model = Kit.model(parent, opts.name or "Deck")
	local board = 2 * radius * math.tan(math.pi / SECTORS)
	local hatch = opts.hatch
	for index = 0, SECTORS - 1 do
		-- With a hatch the boards are counted from its end, so that its edges are straight cuts between two boards.
		local yaw = (if hatch then hatch.to else 0) + (index + 0.5) * 360 / SECTORS
		if hatch and (index + 1) * 360 / SECTORS > 360 - (hatch.to - hatch.from) + 0.5 then
			continue
		end
		-- Every second board lies 0.06 lower: the pattern of rays, and no flicker where they overlap near the trunk.
		local inner = math.max(trunk - 1.2, 0)
		local frame = at * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.new(0, -0.6 - index % 2 * 0.06, -(radius + inner) / 2)
		local color = if index % 2 == 0 then Shape.WOOD else Kit.mix(Shape.WOOD, C.cream, 0.45)
		Kit.part(model, string.format("Floor_%02d", index + 1), "Block", v3(board, 1.2, radius - inner), frame, color, SOLID)
	end
	if trunk > 0 then
		Kit.part(model, "Collar", "Upright", v3(trunk * 2 + 2.2, 1.6, trunk * 2 + 2.2), at * CFrame.new(0, -0.1, 0), Shape.MOSS, SOLID)
	end
	local below = opts.below or 9
	if below > 0 then
		for index = 1, 4 do
			local out = Shape.direction((if hatch then hatch.to else 0) + index * 90 - 55)
			local from, to = out * math.max(trunk - 0.6, 0) - v3(0, below, 0), out * (radius * 0.8) - v3(0, 1.3, 0)
			Shape.tube(model, `Strut_0{index}`, at * from, at * to, 2, C.bark)
		end
	end
	local gaps = opts.gaps or {}
	railing(model, at, radius, gaps, opts.lamps ~= false)
	return Shape.finish(model, at)
end

-- Bridges and stairs --------------------------------------------------------------

export type BridgeOpts = { name: string?, width: number?, lamps: boolean? }

-- Hanging bridge. `from` and `to` lie on the walking surface of both ends. The sag is limited so that no end is
-- steeper than 35 degrees on level bridges: slope at the end = 4 * sag / length, so sag <= 0.17 * length.
-- Example: length 33, sag 3: slope 4 * 3 / 33 = 0.36 = 20 degrees, 13 planks of 2.54 studs with gaps of 0.35.
function Canopy.ropeBridge(parent: Instance, from: Vector3, to: Vector3, sag: number, options: BridgeOpts?): Model
	local opts: BridgeOpts = options or {}
	local model = Kit.model(parent, opts.name or "RopeBridge")
	local length = (to - from).Magnitude
	local width = opts.width or 6.5
	local depth = math.min(sag, length * 0.17)
	local count = math.max(math.round(length / 2.55), 3)
	local right = (to - from).Unit:Cross(Vector3.yAxis).Unit
	local line = Shape.sagging(from, to, depth, count)
	for index = 1, count do
		local a, b = line[index], line[index + 1]
		local frame = CFrame.lookAt(a:Lerp(b, 0.5), b) * CFrame.new(0, -0.45, 0)
		local color = if index % 3 == 0 then Shape.WOOD_DARK elseif index % 3 == 1 then Shape.WOOD else Kit.mix(Shape.WOOD, C.cream, 0.45)
		Shape.slab(model, string.format("Plank_%02d", index), v3(width + index % 2 * 0.5, 0.9, (b - a).Magnitude - 0.3), frame, color, SOLID)
	end
	-- Hand ropes rest on hangers at every third plank.
	local bays = math.max(math.round(count / 3), 2)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		local shift = right * (side * (width / 2 - 0.2))
		local hand = Shape.sagging(from + shift + v3(0, RAIL + 0.4, 0), to + shift + v3(0, RAIL + 0.4, 0), depth * 0.92, bays)
		Shape.tubes(model, "Rope" .. suffix, hand, 0.7, C.cream, SOLID)
		for index = 2, bays do
			local t = (index - 1) / bays
			local foot = from:Lerp(to, t) + shift - v3(0, 4 * depth * t * (1 - t) + 0.4, 0)
			Shape.tube(model, string.format("Hanger%s_%02d", suffix, index), foot, hand[index], 0.45, C.cream)
		end
	end
	if opts.lamps ~= false then
		for index, t in { 0.28, 0.72 } do
			local place = from:Lerp(to, t) + right * (if index == 1 then width / 2 else -width / 2) - v3(0, 4 * depth * t * (1 - t) + 1.7, 0)
			Shape.lamp(model, `BridgeLamp_{index}`, 1.8, place)
		end
	end
	return Shape.finish(model, CFrame.lookAt(from, v3(to.X, from.Y, to.Z)))
end

export type StairOpts = {
	name: string?,
	rise: number?, -- 30
	radius: number?, -- of the middle line, 11
	width: number?, -- 7
	start: number?, -- yaw of the first step
}
local STEP, RUN = 1.5, 2.5

-- Yaw at which a stair of this rise ends.
function Canopy.stairEnd(rise: number, radius: number, start: number): number
	return start + math.round(rise / STEP) * math.deg(RUN / radius)
end

-- Spiral of round boards around a trunk, climbing with growing yaw. `at` = foot, in the middle of the trunk.
-- Example: rise 30, radius 11: 20 steps, 13.0 degrees each, 260 degrees in all; one full turn would rise 41 studs,
-- so there is always more than enough room above the head. Step i lies at i * 1.5; the last one is level with the deck.
function Canopy.spiralStair(parent: Instance, at: CFrame, options: StairOpts?): Model
	local opts: StairOpts = options or {}
	local rise, radius, width, start = opts.rise or 30, opts.radius or 11, opts.width or 7, opts.start or 0
	local model = Kit.model(parent, opts.name or "SpiralStair")
	local count = math.round(rise / STEP)
	local turn = math.deg(RUN / radius)
	local before: Vector3? = nil
	for index = 1, count do
		local yaw = start + (index - 0.5) * turn
		local y = rise * index / count
		local frame = at * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.new(0, y - 0.65, -radius)
		local color = if index % 2 == 0 then Shape.WOOD else Shape.WOOD_DARK
		Shape.slab(model, string.format("Step_%02d", index), v3(3.9, 1.3, width), frame, color, SOLID)
		if index % 3 == 1 or index == count then
			local foot = Shape.direction(yaw) * (radius + width / 2 - 0.6) + v3(0, y, 0)
			local hand = foot + v3(0, RAIL, 0)
			local first = index == 1
			Shape.tube(model, string.format("Post_%02d", index), at * (foot - v3(0, 1.8, 0)), at * (foot + v3(0, if first then 4.8 else RAIL + 0.4, 0)), if first then 1.5 else 1, C.bark, SOLID)
			if first then
				Shape.lamp(model, "StairLamp", 2, at * (foot + v3(0, 5.4, 0)))
			end
			if before then
				Shape.tube(model, string.format("Rail_%02d", index), at * before, at * hand, 0.8, C.cream, SOLID)
			end
			before = hand
		end
	end
	return Shape.finish(model, at)
end

-- Houses --------------------------------------------------------------------------

export type HouseOpts = {
	name: string?,
	open: boolean?, -- hollow, with a doorway and a small room; otherwise a closed pod with a door
	roof: Color3?,
	wall: Color3?,
	scale: number?, -- of the closed pod
}

local function shellPieces(): { Part }
	-- Ball of 17 with a room of 15.4 in it, cut flat at the floor, open where the roof sits, doorway 6 wide to -Z.
	return {
		Shape.raw("Ball", Vector3.one * 17, CFrame.identity),
		Shape.raw("Ball", Vector3.one * 15.4, CFrame.identity),
		Shape.raw("Block", v3(20, 6, 20), CFrame.new(0, -8.2, 0)),
		Shape.raw("Front", v3(6, 6, 8), CFrame.new(0, -1.9, -7)),
		Shape.raw("Block", v3(4.4, 5, 8), CFrame.new(0, -3.7, -7)),
		Shape.raw("Side", v3(20, 3.6, 3.6), CFrame.new(0, 0.6, 0)), -- a round window on both sides
	}
end

local function roofOn(model: Model, at: CFrame, y: number, width: number, height: number, roof: Color3)
	Shape.carved(model, "Roof", "HalfBall", v3(width / 2, height, width / 2), at * CFrame.new(0, y, 0), roof)
	-- Twelve round flaps around the edge, drawn 13.8 wide.
	local flaps = width / 13.2
	Shape.carved(model, "RoofEdge", "Scallops", v3(flaps, 1.5, flaps), at * CFrame.new(0, y - 0.1, 0), Kit.mix(roof, C.white, 0.35))
	Shape.ball(model, "RoofPuff", width * 0.24, at * v3(0, y + height + width * 0.05, 0), Kit.mix(roof, C.white, 0.6))
	for index, spot in { { -30, 0.55 }, { 45, 0.8 }, { 165, 0.6 } } do
		local tilt = CFrame.Angles(0, math.rad(spot[1]), 0) * CFrame.Angles(math.rad(-90 * spot[2] * 0.72), 0, 0)
		local up = tilt.UpVector
		local place = Kit.onEgg((at * CFrame.new(0, y, 0)).Position, v3(width / 2, height, width / 2), at.Rotation * up)
		Kit.part(model, `RoofDot_{index}`, "Upright", v3(width * 0.17, 0.5, width * 0.17), place, C.cream)
	end
end

-- Pod house. `at` = middle of its floor, door to -Z. Closed: 11 wide, 14 high. Open: 17 wide, 18 high, walk in.
function Canopy.treehouse(parent: Instance, at: CFrame, options: HouseOpts?): Model
	local opts: HouseOpts = options or {}
	local wall, roof = opts.wall or C.cream, opts.roof or C.raspberry
	local model = Kit.model(parent, opts.name or "Treehouse")
	if not opts.open then
		local s = opts.scale or 1
		Kit.part(model, "Base", "Upright", v3(10, 1.4, 10) * s, at * CFrame.new(0, -0.7 * s, 0), C.bark, SOLID)
		Kit.part(model, "Body", "Egg", v3(11.4, 13, 11.4) * s, at * CFrame.new(0, 4.6 * s, 0), wall)
		Kit.part(model, "Solid", "Upright", v3(9.6, 10, 9.6) * s, at * CFrame.new(0, 5 * s, 0), wall, HIDDEN)
		roofOn(model, at, 6.4 * s, 13 * s, 5.6 * s, roof)
		Kit.part(model, "DoorRim", "Front", v3(5.6, 5.6, 1.6) * s, at * CFrame.new(0, 3, -5.3 * s), C.bark)
		Kit.part(model, "Door", "Front", v3(4.6, 4.6, 1.8) * s, at * CFrame.new(0, 3, -5.3 * s), Kit.mix(roof, Kit.INK, 0.25))
		Shape.ball(model, "Knob", 0.7 * s, at * (v3(1.3, 3, -6.3) * s), C.cream)
		for _, side in { -1, 1 } do
			local frame = at * CFrame.Angles(0, math.rad(68 * side), 0) * CFrame.new(0, 4.3 * s, -5.5 * s)
			local window = Kit.part(model, if side < 0 then "WindowRight" else "WindowLeft", "Front", v3(2.6, 2.6, 0.9) * s, frame, Shape.LANTERN)
			Kit.glowsAtNight(window, Shape.LANTERN_NIGHT)
		end
		return Shape.finish(model, at)
	end

	-- Floor of the room 5.2 below the middle of the ball: half width there sqrt(7.7 ^ 2 - 5.2 ^ 2) = 5.7, at eye height 7.7.
	Kit.part(model, "Floor", "Upright", v3(15, 1.4, 15), at * CFrame.new(0, -0.7, 0), Shape.WOOD, SOLID)
	local middle = at * CFrame.new(0, 5.2, 0)
	local shell = Shape.carve(model, "Shell", "ForestPodShell", "subtract", shellPieces, middle, 1, wall, false)
	-- The walls players bump into are seven plain blocks; without carving they are also what one sees.
	for index = 1, 7 do
		local frame = at * CFrame.Angles(0, math.rad(index * 45), 0) * CFrame.new(0, 4.5, -7.6)
		Kit.part(model, `Wall_0{index}`, "Block", v3(6.6, 9, 1), frame, wall, if shell then HIDDEN else SOLID)
	end
	if not shell then
		Kit.part(model, "Lintel", "Block", v3(6.6, 2.4, 1), at * CFrame.new(0, 7.8, -7.55), wall)
	end
	roofOn(model, at, 9.4, 18.6, 7, roof)
	-- Round door frame: ring of 7.4 around the doorway of 6, its lowest piece lies under the edge of the floor.
	Shape.carved(model, "DoorRing", Kit.ring(7.4, 5.8, 1.4), Vector3.one, at * CFrame.new(0, 3.3, -7.7) * CFrame.Angles(math.pi / 2, 0, 0), C.bark)
	Kit.part(model, "Rug", "Upright", v3(7, 0.3, 7), at * CFrame.new(0, 0.1, 0.6), C.pink)
	Kit.part(model, "Bed", "Egg", v3(6, 2.6, 4), at * CFrame.new(0, 0.5, 4.2), C.lilac)
	Shape.lamp(model, "RoomLamp", 1.8, at * v3(0, 8, 0))
	return Shape.finish(model, at)
end

-- Nest, lift, lanterns, zipline -------------------------------------------------------

-- Lookout basket. `at` = middle of the floor; the opening (6.5 wide) looks to -Z. Pivot is the floor, not the ground.
function Canopy.crowsNest(parent: Instance, at: CFrame, colors: Shape.TreePalette?): Model
	local tones: Shape.TreePalette = colors or Shape.PALETTES.pink
	local model = Kit.model(parent, "CrowsNest")
	Kit.part(model, "Floor", "Upright", v3(15, 1.4, 15), at * CFrame.new(0, -0.7, 0), Shape.WOOD, SOLID)
	Shape.carved(model, "Bowl", "HalfBall", v3(8.4, 6, 8.4), at * CFrame.new(0, -0.5, 0) * CFrame.Angles(math.pi, 0, 0), C.bark)
	railing(model, at, 7.8, { { yaw = 0, width = 6.5 } }, true)
	for index = 1, 9 do -- fluff around the rim, so from below it is one more puff of the tree
		local yaw = 34 + (index - 1) * 36.5
		local d = 4.6 + index * 2 % 3 * 0.8
		local tone = if index % 3 == 0 then tones.crownLight elseif index % 3 == 1 then tones.crown else tones.crownDark
		Shape.ball(model, `Fluff_0{index}`, d, at * (Shape.direction(yaw) * 8.2 + v3(0, 0.2, 0)), tone)
	end
	Shape.tube(model, "Mast", at * v3(4.6, -0.5, 4.6), at * v3(4.6, 15, 4.6), 0.9, C.cream, SOLID)
	Shape.ball(model, "MastPuff", 2.6, at * v3(4.6, 15.8, 4.6), tones.crownLight)
	local flag = Kit.part(model, "Flag", "Wedge", v3(0.4, 5.5, 3.4), at * CFrame.new(4.6 - 3.1, 12.6, 4.6) * CFrame.Angles(0, math.rad(90), 0) * CFrame.Angles(math.rad(90), 0, 0), C.coral)
	flag.CastShadow = false
	Shape.sway(flag, "plant", 14, 1.6)
	-- Telescope on a stub.
	Shape.tube(model, "ScopeFoot", at * v3(-4, 0, 3.4), at * v3(-4, 3, 3.4), 1, C.bark, SOLID)
	Shape.tube(model, "Scope", at * v3(-3.2, 2.7, 2.7), at * v3(-6, 4.2, 5.2), 1.3, C.lilac)
	Shape.tube(model, "ScopeEnd", at * v3(-5.8, 4.1, 5.02), at * v3(-6.6, 4.53, 5.73), 1.8, C.cream)
	return Shape.finish(model, at)
end

-- Rope with lamps from `from` to `to`.
function Canopy.lanternString(parent: Instance, from: Vector3, to: Vector3, sag: number, lamps: number): Model
	local model = Kit.model(parent, "LanternString")
	local line = Shape.sagging(from, to, sag, lamps + 1)
	Shape.tubes(model, "Cord", line, 0.35, C.cream)
	for index = 1, lamps do
		Shape.lamp(model, `Lamp_0{index}`, 1.7 + index % 2 * 0.5, line[index + 1] - v3(0, 1.1, 0))
	end
	Shape.finish(model, CFrame.new(from))
	Shape.sway(model, "hang", 4, 3.2)
	return model
end

-- Marks both ends of a bubble lift. Big.bubbleLift (or its successor) can take LiftBase.Position and LiftTop.Position.
function Canopy.lift(parent: Instance, base: Vector3, top: Vector3): Model
	local model = Kit.model(parent, "Lift")
	Kit.part(model, "LiftBase", "Upright", v3(9, 0.8, 9), CFrame.new(base + v3(0, 0.1, 0)), Kit.GOLD, SOLID)
	Kit.part(model, "LiftWater", "Upright", v3(7.4, 0.9, 7.4), CFrame.new(base + v3(0, 0.15, 0)), C.water)
	for index = 1, 6 do
		local out = Shape.direction(index * 60) * 4.6
		Shape.ball(model, `LiftPuff_0{index}`, 1.6 + index % 2 * 0.6, base + out + v3(0, 0.3, 0), C.pearl)
	end
	local ring = Shape.carved(model, "LiftTop", Kit.ring(10, 8, 1), Vector3.one, CFrame.new(top), Kit.GOLD)
	Shape.bob(ring, 0.4, 3)
	return Shape.finish(model, CFrame.new(base))
end

-- Post for the start of a zipline. The rope leaves from the part ZipAnchor towards -Z.
function Canopy.zipPost(parent: Instance, at: CFrame): Model
	local model = Kit.model(parent, "ZipPost")
	Shape.tube(model, "Mast", at * v3(0, -1, 1.4), at * v3(0, 10, 0.6), 1.8, C.bark, SOLID)
	Shape.tube(model, "Arm", at * v3(0, 9.6, 0.8), at * v3(0, 10.4, -3), 1.3, C.bark)
	Kit.part(model, "Cap", "Egg", v3(3.6, 2.4, 3.6), at * CFrame.new(0, 10.6, 0.6), C.raspberry)
	Kit.part(model, "ZipAnchor", "Side", v3(1.4, 2.6, 2.6), at * CFrame.new(0, 9.6, -3), Kit.GOLD)
	return Shape.finish(model, at)
end

-- The village -----------------------------------------------------------------------

export type VillageOpts = {
	heightAt: Shape.HeightAt?, -- ground under the feet of trees, stair and lift; default = level with the pivot
	seed: number?,
	palettes: { Shape.TreePalette }?, -- for A, B, C
	far: boolean?, -- silhouette only, 29 parts: trees, decks, bridges as bars, pods. For views across the site
}

type Tree = { key: string, place: Vector3, opts: GiantTree.Opts }

function Canopy.village(parent: Instance, at: CFrame, options: VillageOpts?): Model
	local opts: VillageOpts = options or {}
	local seed = opts.seed or 7
	local heightAt = opts.heightAt
	local colors = opts.palettes or { Shape.PALETTES.pink, Shape.PALETTES.lilac, Shape.PALETTES.blush }
	local model = Kit.model(parent, "CanopyVillage")

	-- Height of the ground at a local place, relative to the pivot.
	local function ground(place: Vector3): number
		local spot = at * place
		local height = if heightAt then heightAt(spot.X, spot.Z) else nil
		return if height then height - at.Position.Y else 0
	end

	local trees: { [string]: Tree } = {
		A = { key = "A", place = v3(0, 0, 26), opts = {
			name = "TreeA", height = 120, trunk = 17, bend = 2, bendYaw = 60, palette = colors[1], seed = seed, knotYaw = 320, clear = { from = -45, to = 88 },
			boughs = {
				{ yaw = 190, y = 39, reach = 26, size = 23 },
				{ yaw = 245, y = 63, reach = 25, size = 20 },
				{ yaw = 110, y = 64, reach = 24, size = 19 },
			},
		} },
		B = { key = "B", place = v3(36, 0, -26), opts = {
			name = "TreeB", height = 116, trunk = 16.5, bend = 2, bendYaw = 200, palette = colors[2], seed = seed + 1, knotYaw = 20,
			boughs = {
				{ yaw = 345, y = 40, reach = 25, size = 21 },
				{ yaw = 60, y = 52, reach = 23, size = 18 },
				{ yaw = 225, y = 58, reach = 26, size = 22 },
			},
		} },
		C = { key = "C", place = v3(-36, 0, -22), opts = {
			name = "TreeC", height = 100, trunk = 15.5, bend = 1.6, bendYaw = 300, palette = colors[3], seed = seed + 2, knotYaw = 340,
			boughs = {
				{ yaw = 100, y = 36, reach = 25, size = 21 },
				{ yaw = 20, y = 41, reach = 22, size = 17 },
			},
		} },
	}
	for _, key in { "A", "B", "C" } do
		local tree = trees[key]
		local low = ground(tree.place)
		tree.opts.sink = math.max(5 - low, 5)
		tree.opts.far = opts.far
		GiantTree.build(model, at * CFrame.new(tree.place), tree.opts)
	end

	-- Middle of the trunk of a tree at a height, local.
	local function core(key: string, y: number): (Vector3, number)
		local tree = trees[key]
		local middle, radius = GiantTree.trunkAt(tree.opts, y)
		return tree.place + middle, radius
	end
	if opts.far then
		for _, item in { { "A", 30, 16 }, { "B", 30, 15 }, { "C", 30, 15 }, { "C", 55, 14.5 }, { "A", 55, 14.5 }, { "A", 80, 14 }, { "B", 80, 14 } } do
			local middle = core(item[1] :: string, item[2] :: number)
			local wide = (item[3] :: number) * 2
			Kit.part(model, `Deck{item[1]}{item[2]}`, "Upright", v3(wide, 1.4, wide), at * CFrame.new(middle - v3(0, 0.7, 0)), Shape.WOOD)
		end
		for _, item in { { "A", "B", 29 }, { "B", "C", 28 }, { "A", "C", 54 }, { "A", "B", 79 } } do
			local y = item[3] :: number
			Shape.tube(model, `Bridge{item[1]}{item[2]}{y}`, at * core(item[1] :: string, y), at * core(item[2] :: string, y), 2, Shape.WOOD)
		end
		local nest = core("B", 88) + Shape.direction(12) * 45
		Shape.tube(model, "NestBough", at * core("B", 66), at * nest, 4.5, colors[2].trunk)
		Shape.ball(model, "Nest", 15, at * nest, colors[2].crownDark)
		Shape.ball(model, "Pod", 16, at * (core("A", 36) + Shape.direction(104) * 22.6), C.raspberry)
		return Shape.finish(model, at)
	end
	local function yawBetween(a: string, b: string, y: number): number
		local from, to = core(a, y), core(b, y)
		return Shape.yawTo(from, to)
	end

	local STAIR = 11
	local STARTS = { A = 0, C = 318, A2 = 70 }
	local function deck(key: string, y: number, radius: number, gaps: { Gap }, hatch: { from: number, to: number }?)
		local middle, trunk = core(key, y)
		return Canopy.deck(model, at * CFrame.new(middle), { name = `Deck{key}{y}`, radius = radius, trunk = trunk, gaps = gaps, hatch = hatch })
	end
	-- Three boards are left out above the last 90 degrees of a stair; it arrives at the edge of the next board.
	local function hatchFor(rise: number, start: number): { from: number, to: number }
		local last = Canopy.stairEnd(rise, STAIR, start)
		return { from = last - 90, to = last }
	end
	local function rim(key: string, y: number, radius: number, yaw: number): Vector3
		local middle = core(key, y)
		return middle + Shape.direction(yaw) * (radius - 0.4)
	end
	local function bridge(a: string, ra: number, b: string, rb: number, y: number, sag: number)
		local from, to = rim(a, y, ra, yawBetween(a, b, y)), rim(b, y, rb, yawBetween(b, a, y))
		Canopy.ropeBridge(model, at * from, at * to, sag, { name = `Bridge{a}{b}{y}` })
	end

	local LIFT, NEST = 292, 12 -- directions from tree B
	local DOOR = 7.5
	local function gap(a: string, b: string, y: number): Gap
		return { yaw = yawBetween(a, b, y), width = DOOR }
	end
	deck("A", 30, 16, { gap("A", "B", 30), { yaw = 104, width = DOOR } }, hatchFor(30, STARTS.A))
	deck("B", 30, 15, { gap("B", "A", 30), gap("B", "C", 30), { yaw = 214, width = DOOR } })
	deck("C", 30, 15, { gap("C", "B", 30) })
	deck("C", 55, 14.5, { gap("C", "A", 55), { yaw = 62, width = DOOR } }, hatchFor(25, STARTS.C))
	deck("A", 55, 14.5, { gap("A", "C", 55) })
	deck("A", 80, 14, { gap("A", "B", 80) }, hatchFor(25, STARTS.A2))
	deck("B", 80, 14, { gap("B", "A", 80), { yaw = LIFT, width = DOOR }, { yaw = NEST, width = DOOR } })

	bridge("A", 16, "B", 15, 30, 3)
	bridge("B", 15, "C", 15, 30, 4.5)
	bridge("A", 14.5, "C", 14.5, 55, 3)
	bridge("A", 14, "B", 14, 80, 3)

	local function stair(key: string, y: number, rise: number, start: number, extra: number)
		local middle = core(key, y + rise / 2)
		Canopy.spiralStair(model, at * CFrame.new(middle.X, y - extra, middle.Z), { name = `Stair{key}{y}`, rise = rise + extra, radius = STAIR, start = start })
	end
	-- On sloping ground the first stair gets more or fewer steps, always ending at the same yaw.
	local footYaw = Shape.direction(STARTS.A) * STAIR
	local drop = math.clamp(math.round(-ground(trees.A.place + footYaw) / STEP) * STEP, -9, 9)
	stair("A", 0, 30, STARTS.A - drop / STEP * math.deg(RUN / STAIR), drop)
	stair("C", 30, 25, STARTS.C, 0)
	stair("A", 55, 25, STARTS.A2, 0)

	-- Houses hang on brackets outside the railing, the door looks to the trunk.
	local function house(key: string, y: number, radius: number, yaw: number, reach: number, spec: HouseOpts)
		local middle = core(key, y)
		local out = Shape.direction(yaw)
		local place = middle + out * (radius + reach)
		Canopy.treehouse(model, at * CFrame.new(place) * CFrame.Angles(0, math.rad(yaw + 180), 0), spec)
		Shape.tube(model, `Bracket{key}{y}`, at * (middle + out * 5 - v3(0, 15, 0)), at * (place - v3(0, 1, 0)), 3, C.bark)
	end
	house("A", 30, 16, 104, 6.6, { name = "OpenHouse", open = true, roof = C.raspberry })
	house("B", 30, 15, 214, 5, { name = "PodB", roof = C.violet, wall = C.pearl })
	house("C", 55, 14.5, 62, 5, { name = "PodC", roof = C.coral, scale = 0.92 })

	-- Lift: the ring hangs beside deck B80, a short balcony leads to it.
	local shaft = Shape.direction(LIFT)
	local mid80 = core("B", 80)
	local top = mid80 + shaft * 23.5
	local base = v3(top.X, ground(v3(top.X, 0, top.Z)), top.Z)
	Canopy.lift(model, at * base, at * (top - v3(0, 0.5, 0)))
	local balcony = CFrame.lookAt(mid80 + shaft * 16 - v3(0, 0.72, 0), mid80 + shaft * 30 - v3(0, 0.72, 0))
	Shape.slab(model, "LiftBalcony", v3(7, 1.2, 6.6), at * balcony, Shape.WOOD, SOLID)

	-- Nest: a big bough grows out of tree B, a walk of planks lies above it.
	local out = Shape.direction(NEST)
	local nest = mid80 + out * 45 + v3(0, 10, 0)
	Shape.tube(model, "NestBough_1", at * (core("B", 66) + out * 3), at * (mid80 + out * 26 - v3(0, 1, 0)), 5, colors[2].trunk)
	Shape.ball(model, "NestBoughKnee", 5.2, at * (mid80 + out * 26 - v3(0, 1, 0)), colors[2].trunk)
	Shape.tube(model, "NestBough_2", at * (mid80 + out * 26 - v3(0, 1, 0)), at * (nest - v3(0, 5.5, 0)), 4, colors[2].trunk)
	Canopy.ropeBridge(model, at * (mid80 + out * 13.6), at * (nest - out * 7.2), 0.8, { name = "NestWalk", lamps = false })
	Canopy.crowsNest(model, at * CFrame.new(nest) * CFrame.Angles(0, math.rad(NEST + 180), 0), colors[2])
	Canopy.zipPost(model, at * CFrame.new(nest + out * 5.6 + Shape.direction(NEST + 90) * 2) * CFrame.Angles(0, math.rad(NEST), 0))

	-- Lamps between the trees, over the way in.
	Canopy.lanternString(model, at * v3(28, 24, -26), at * v3(-28.5, 24, -22), 7, 5)
	Canopy.lanternString(model, at * v3(-7, 50, 20), at * v3(-31, 50, -15), 6, 3)
	Canopy.lanternString(model, at * v3(31, 73, -19), at * v3(5, 74, 19), 7, 4)
	return Shape.finish(model, at)
end

Canopy.TREES = table.freeze({ A = v3(0, 0, 26), B = v3(36, 0, -26), C = v3(-36, 0, -22) })

return table.freeze(Canopy)
