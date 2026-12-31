--!strict
-- Mushroom Hill: props that are not mushrooms. Small ones for everywhere, each with one clear idea.
--
--   piece        size (w x h x d)   parts   collides with
--   sporePuff    2.4 x 6 x 2.4      8       nothing (Sway)
--   snailShell   9 x 7 x 5          13      one block inside
--   mossRock     5 x 3.4 x 4        5       one block inside
--   signpost     5 x 7.5 x 2        9       post
--   bridge       6 x 3 x length     14      boards and rails
--   bench        7.5 x 5 x 3        9       seat (a real Seat), post
--   picnic       11 x 3 x 11        14      table and stools
--   All at scale 1; front is -Z, pivot on the ground.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Shapes = require(script.Parent.Shapes)

local v3 = Vector3.new
local mix = Kit.mix
local P = Shapes.PALETTE

export type Options = { scale: number?, color: Color3?, seed: (number | Random)? }

local Props = {}

-- A dandelion made of spores: glowing heart, soft glass ball, six specks on it. Sways around its foot.
function Props.sporePuff(parent: Instance, at: CFrame, options: Options?): Model
	local chosen: Options = options or {}
	local rng = Shapes.rng(chosen.seed)
	local s = chosen.scale or 1
	local color = chosen.color or ({ P.pink, P.lilac, P.sand })[rng:NextInteger(1, 3)]
	local model = Kit.model(parent, "SporePuff")
	local lean = v3(rng:NextNumber(-0.5, 0.5), 0, rng:NextNumber(-0.5, 0.5))
	local top = (v3(0, 4.7, 0) + lean) * s
	local stalk = Shapes.tube(model, "Stalk", { at * v3(0, -0.3, 0), at * top }, 0.32 * s, P.forest)
	Kit.part(model, "Ball", "Ball", Vector3.one * 2.5 * s, at * CFrame.new(top), mix(color, P.white, 0.5), { material = Enum.Material.Glass, transparency = 0.4 })
	Kit.part(model, "Heart", "Ball", Vector3.one * 1 * s, at * CFrame.new(top), Shapes.GLOW, Shapes.NEON)
	for index = 1, 5 do
		local direction = v3(math.sin(index * 2.4), 0.9 - index * 0.36, math.cos(index * 2.4)).Unit
		Kit.part(model, `Speck_0{index}`, "Ball", Vector3.one * 0.55 * s, at * CFrame.new(top + direction * 1.3 * s), color)
	end
	Shapes.moves(model, "Sway", 7, 2.8)
	return Shapes.finish(model, stalk[1], at)
end

-- An empty snail shell as big as a car. The spiral is a string of beads on the front of the shell: bead k sits
-- 52 k degrees around the middle, 2.75 * 0.84^k away from it and gets smaller on the way in.
-- Example bead 0: 2.75 to the lower left, next to the mouth; bead 8: 0.68 from the middle.
function Props.snailShell(parent: Instance, at: CFrame, options: Options?): Model
	local chosen: Options = options or {}
	local s = chosen.scale or 1
	local color = chosen.color or P.sand
	local model = Kit.model(parent, "SnailShell")
	local center = at * CFrame.new(0.4 * s, 3.4 * s, 0) * CFrame.Angles(math.rad(-6), 0, math.rad(6))
	local radii = v3(3.9, 3.7, 2.3) * s
	local body = Kit.part(model, "Shell", "Egg", radii * 2, center, color)
	for index = 0, 8 do
		local angle = math.rad(200 - index * 52)
		local reach = 2.75 * 0.84 ^ index * s
		local x, y = math.cos(angle) * reach, math.sin(angle) * reach
		local z = -radii.Z * math.sqrt(1 - (x / radii.X) ^ 2 - (y / radii.Y) ^ 2)
		local size = (2.3 - index * 0.17) * s
		local tone = mix(color, P.berry, 0.25 + 0.05 * index)
		Kit.part(model, string.format("Whorl_%02d", index + 1), "Egg", v3(size * 1.25, size, 1.3 * s), center * CFrame.new(x, y, z + 0.1 * s) * CFrame.Angles(0, 0, angle + math.pi / 2), tone)
	end
	local mouth = at * CFrame.new(-3.4 * s, 1.5 * s, -0.5 * s) * CFrame.Angles(0, math.rad(-35), math.rad(20))
	Kit.part(model, "Lip", "Egg", v3(2.6, 4, 4.4) * s, mouth, mix(color, P.white, 0.5))
	Kit.part(model, "Mouth", "Egg", v3(1.2, 2.8, 3.1) * s, mouth * CFrame.new(-0.95 * s, 0, 0), Shapes.WINE)
	Shapes.wall(model, "ShellBlock", "Front", v3(6.4, 6.4, 3.6) * s, center)
	return Shapes.finish(model, body, at)
end

function Props.mossRock(parent: Instance, at: CFrame, options: Options?): Model
	local chosen: Options = options or {}
	local rng = Shapes.rng(chosen.seed)
	local s = chosen.scale or 1
	local color = chosen.color or Shapes.ROCK
	local model = Kit.model(parent, "MossRock")
	local turn = at * CFrame.Angles(0, rng:NextNumber(0, 6), 0)
	local tilt = CFrame.Angles(0, 0, math.rad(rng:NextNumber(6, 14)))
	local body = Kit.part(model, "Rock", "Egg", v3(5, 4.4, 4) * s, turn * CFrame.new(0, 1.1 * s, 0) * tilt, color)
	Kit.part(model, "RockLow", "Egg", v3(3.4, 2.4, 3.2) * s, turn * CFrame.new(2.2 * s, 0.5 * s, -0.6 * s), mix(color, Shapes.ROCK_DARK, 0.6))
	-- The moss is a second, wider shell pushed up a little: it covers the top only and ends in a soft line.
	Kit.part(model, "Moss", "Egg", v3(4.5, 2.6, 3.7) * s, turn * CFrame.new(-0.1 * s, 2.25 * s, 0) * tilt, Shapes.MOSS)
	Kit.part(model, "MossDrop", "Egg", v3(1.5, 2.2, 0.9) * s, turn * CFrame.new(-0.9 * s, 1.75 * s, -1.6 * s) * CFrame.Angles(math.rad(24), 0, 0), Shapes.MOSS)
	Shapes.wall(model, "RockBlock", "Upright", v3(3.6, 2.8, 3.6) * s, turn * CFrame.new(0, 1.4 * s, 0))
	return Shapes.finish(model, body, at)
end

-- Arrows without text. `arrows` = up to three headings in degrees relative to the front, each with its own colour.
-- An icon can be put on the blank discs `Plate_01`.. later.
function Props.signpost(parent: Instance, at: CFrame, options: { arrows: { number }?, colors: { Color3 }?, seed: (number | Random)? }?): Model
	local chosen: { arrows: { number }?, colors: { Color3 }?, seed: (number | Random)? } = options or {}
	local arrows = chosen.arrows or { 70, -100 }
	local colors = chosen.colors or { P.raspberry, P.lilac, P.coral }
	local model = Kit.model(parent, "Signpost")
	local post = Kit.part(model, "Post", "Upright", v3(0.8, 7, 0.8), at * CFrame.new(0, 3, 0), P.bark, Shapes.SOLID)
	Kit.part(model, "Foot", "Egg", v3(2.4, 1.4, 2.4), at, Shapes.MOSS)
	Shapes.dome(model, "Hat", v3(1.7, 1.3, 1.7), at * CFrame.new(0, 6.4, 0), P.raspberry)
	for index = 1, math.min(#arrows, 3) do
		local color = colors[(index - 1) % #colors + 1]
		-- The board runs along the frame's -Z, seen from the side: long, 1.2 high, with a point made of a turned square.
		local board = at * CFrame.new(0, 6.9 - index * 1.55, 0) * CFrame.Angles(0, math.rad(arrows[index]), 0)
		Kit.part(model, `Arrow_0{index}`, "Block", v3(0.5, 1.2, 3.4), board * CFrame.new(-0.5, 0, -1.1), color)
		Kit.part(model, `ArrowTip_0{index}`, "Block", v3(0.52, 1.28, 1.28), board * CFrame.new(-0.5, 0, -2.8) * CFrame.Angles(math.rad(45), 0, 0), color)
		Kit.part(model, `Plate_0{index}`, "Side", v3(0.62, 0.9, 0.9), board * CFrame.new(-0.5, 0, -0.7), P.cream)
	end
	return Shapes.finish(model, post, at)
end

-- Low hump bridge over a brook. from/to = where the feet are, up to 24 studs apart. Rails are round and thick.
-- Example 16 long: the joints lie at t = 0, 0.25, .. and rise by sin(pi t) * 1.44, so the first board climbs 1.02 on 4
-- studs = 14 degrees.
function Props.bridge(parent: Instance, from: Vector3, to: Vector3, options: { width: number?, color: Color3? }?): Model
	local chosen: { width: number?, color: Color3? } = options or {}
	local width = chosen.width or 6
	local color = chosen.color or P.sand
	local model = Kit.model(parent, "MossBridge")
	local long = (to - from).Magnitude
	local function point(t: number): Vector3
		return from:Lerp(to, t) + Vector3.yAxis * math.sin(math.pi * t) * long * 0.09
	end
	local first: BasePart? = nil
	for index = 1, 4 do
		local a, b = point((index - 1) / 4), point(index / 4)
		local frame = CFrame.lookAt((a + b) / 2, b)
		local tone = if index % 2 == 0 then color else mix(color, P.white, 0.35)
		local board = Kit.part(model, `Board_0{index}`, "Block", v3(width, 0.8, (b - a).Magnitude + 0.35), frame * CFrame.new(0, -0.4, 0), tone, Shapes.SOLID)
		Shapes.ground(board)
		first = first or board
	end
	local right = CFrame.lookAt(from, v3(to.X, from.Y, to.Z)).RightVector
	for _, side in { -1, 1 } do
		local shift = right * side * (width / 2 - 0.3)
		local rail = { point(0.06) + shift + Vector3.yAxis * 2.3, point(0.34) + shift + Vector3.yAxis * 2.8, point(0.66) + shift + Vector3.yAxis * 2.8, point(0.94) + shift + Vector3.yAxis * 2.3 }
		Shapes.tube(model, if side < 0 then "RailA" else "RailB", rail, 0.7, P.raspberry, Shapes.SOLID)
		for index, t in { 0.06, 0.94 } do
			Kit.part(model, `Post{if side < 0 then "A" else "B"}_0{index}`, "Egg", v3(1.5, 5, 1.5), CFrame.new(point(t) + shift + Vector3.yAxis * 1.1), P.cream)
		end
	end
	return Shapes.finish(model, first :: BasePart, CFrame.lookAt(from, v3(to.X, from.Y, to.Z)))
end

-- Lookout bench: two people under one hat. Sit facing -Z.
function Props.bench(parent: Instance, at: CFrame, options: Options?): Model
	local chosen: Options = options or {}
	local color = chosen.color or P.coral
	local model = Kit.model(parent, "LookoutBench")
	for _, side in { -1, 1 } do
		Kit.part(model, if side < 0 then "LegA" else "LegB", "Egg", v3(1.8, 3.4, 2), at * CFrame.new(side * 2.4, 0.6, 0), P.cream)
	end
	local board = Kit.part(model, "Board", "Side", v3(7, 0.9, 2.8), at * CFrame.new(0, 1.6, 0), P.sand)
	board.Shape = Enum.PartType.Block
	for _, side in { -1, 1 } do
		Kit.part(model, if side < 0 then "EndA" else "EndB", "Upright", v3(2.8, 0.88, 2.8), at * CFrame.new(side * 3.5, 1.6, 0), P.sand)
		Kit.seat(model, if side < 0 then "SeatA" else "SeatB", v3(2.6, 0.3, 2.2), at * CFrame.new(side * 1.7, 2.1, 0), color)
	end
	-- Back rest: half a hat that stands upright behind the seats.
	Shapes.dome(model, "Back", v3(3.9, 1.1, 2.4), at * CFrame.new(0, 3.5, 1.5) * CFrame.Angles(math.rad(-80), 0, 0), color)
	Kit.part(model, "BackLip", "Egg", v3(8, 4.9, 0.9), at * CFrame.new(0, 3.5, 1.6) * CFrame.Angles(math.rad(10), 0, 0), P.cream)
	return Shapes.finish(model, board, at)
end

-- A flat hat as a table, three stools, a jug of nectar.
function Props.picnic(parent: Instance, at: CFrame, options: Options?): Model
	local chosen: Options = options or {}
	local color = chosen.color or P.lilac
	local model = Kit.model(parent, "SporePicnic")
	local top = Kit.part(model, "Table", "Upright", v3(5.6, 0.7, 5.6), at * CFrame.new(0, 2.65, 0), mix(color, P.white, 0.4), Shapes.SOLID)
	Kit.part(model, "TableLip", "Egg", v3(6.8, 1.7, 6.8), at * CFrame.new(0, 2.2, 0), color)
	Kit.part(model, "TableStem", "Egg", v3(3, 5, 3), at * CFrame.new(0, 0.4, 0), P.cream)
	for index = 1, 3 do
		local stool = Shapes.around(at, index * 120, 5)
		Kit.part(model, `StoolLip_0{index}`, "Egg", v3(3.2, 1.3, 3.2), stool * CFrame.new(0, 1.2, 0), P.coral)
		Kit.part(model, `Stool_0{index}`, "Upright", v3(2.5, 0.5, 2.5), stool * CFrame.new(0, 1.65, 0), P.pink, Shapes.SOLID)
		Kit.part(model, `StoolStem_0{index}`, "Egg", v3(1.6, 2.4, 1.6), stool * CFrame.new(0, 0.3, 0), P.cream)
	end
	Kit.part(model, "Jug", "Egg", v3(1.3, 1.7, 1.3), at * CFrame.new(0.8, 3.7, 0.4), P.water, Shapes.GLASS)
	Kit.part(model, "Cup", "Upright", v3(0.8, 0.8, 0.8), at * CFrame.new(-0.9, 3.4, -0.7), P.sand)
	return Shapes.finish(model, top, at)
end

return table.freeze(Props)
