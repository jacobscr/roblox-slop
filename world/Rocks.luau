--!strict
-- Rocks for all landing sites: single shapes, and the rules that place them in groups. Edit mode only, sizes in studs,
-- front is -Z, the origin of every rock is the middle of its foot. Call Rocks.reset() at the start of a build.
--
-- SWAPPING A SHAPE FOR A MESH: every rock is one function in SHAPES, build(home, at, scale, palette, look) -> parts, and
-- every cap one function `cap`. Put a clone of the mesh there, keep `size` (width, height, depth at scale 1) true, done.

local GeometryService = game:GetService("GeometryService")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context
type Look = Kit.Look
type Palette = Kit.Palette
type Rules = Kit.Rules

local v3 = Vector3.new
local rgb = Color3.fromRGB

local Rocks = {}

Rocks.LILAC = { rock = rgb(204, 176, 220), rock2 = rgb(220, 196, 230), rock3 = rgb(184, 156, 208), moss = rgb(126, 222, 184), crystal = rgb(190, 150, 255) } :: Palette
Rocks.MAUVE = { rock = rgb(214, 180, 212), rock2 = rgb(228, 202, 224), rock3 = rgb(192, 158, 200), moss = rgb(110, 214, 190), crystal = rgb(150, 206, 250) } :: Palette
Rocks.VIOLET = { rock = rgb(172, 146, 206), rock2 = rgb(190, 166, 218), rock3 = rgb(150, 124, 190), moss = rgb(78, 184, 170), crystal = rgb(214, 160, 246) } :: Palette
Rocks.PALETTES = { Rocks.LILAC, Rocks.MAUVE, Rocks.VIOLET } :: { Palette }

-- Carving --------------------------------------------------------------------
-- Same technique as in Kit: one master per shape and build, every copy has its own size and colour.

export type Shape = "Block" | "Upright" | "Side" | "Front" -- the last three are cylinders, `size` as seen (see Kit.part)
type Carving = { smooth: number, build: () -> BasePart }

local carvings: { [string]: Carving } = {}
local masters: { [string]: PartOperation } = {}

local function raw(shape: Shape, size: Vector3, cframe: CFrame): BasePart
	local part = Instance.new("Part")
	part.Anchored = true
	if shape == "Upright" then
		part.Shape = Enum.PartType.Cylinder
		size, cframe = v3(size.Y, size.X, size.Z), cframe * CFrame.Angles(0, 0, math.pi / 2)
	elseif shape == "Front" then
		part.Shape = Enum.PartType.Cylinder
		size, cframe = v3(size.Z, size.Y, size.X), cframe * CFrame.Angles(0, math.pi / 2, 0)
	elseif shape == "Side" then
		part.Shape = Enum.PartType.Cylinder
	end
	part.Size, part.CFrame = size, cframe
	return part
end

-- Uses up `parts`. The first one gives the result its axes: turn it only by right angles if the result gets stretched.
local function combine(operation: "union" | "subtract" | "intersect", parts: { BasePart }): BasePart
	local options = {
		CollisionFidelity = Enum.CollisionFidelity.Hull,
		RenderFidelity = Enum.RenderFidelity.Automatic,
		SplitApart = false,
	}
	-- With the first part at the origin its own space and the world are the same.
	local first = parts[1]
	local home = first.CFrame
	for _, part in parts do
		part.CFrame = home:ToObjectSpace(part.CFrame)
	end
	local others = table.clone(parts)
	table.remove(others, 1)

	local result: BasePart? = nil
	if operation == "union" then
		result = (GeometryService:UnionAsync(first, others, options) :: any)[1]
	elseif operation == "subtract" then
		result = (GeometryService:SubtractAsync(first, others, options) :: any)[1]
	else
		result = first
		for _, other in others do -- one at a time: several would be joined before the cut
			result = (GeometryService:IntersectAsync(result :: BasePart, { other }, options) :: any)[1]
			assert(result, "the cut left nothing over")
		end
	end
	assert(result, `{operation} left nothing over`)
	for _, part in parts do
		part:Destroy()
	end
	result.CFrame = home * result.CFrame
	return result
end

local function define(key: string, smooth: number, build: () -> BasePart): string
	if carvings[key] == nil then
		carvings[key] = { smooth = smooth, build = build }
	end
	return key
end

local function styled(part: BasePart, name: string, size: Vector3, cframe: CFrame, color: Color3, look: Look)
	local solid = look.collide == true
	local transparency = look.transparency or 0
	part.Name = name
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = look.material or Enum.Material.SmoothPlastic
	part.Transparency = transparency
	part.Reflectance = look.reflectance or 0
	part.Anchored = true
	part.CanCollide = solid
	part.CanQuery = solid
	part.CanTouch = false
	part.CastShadow = transparency < 0.5 and math.max(size.X, size.Y, size.Z) >= 3 and math.min(size.X, size.Y, size.Z) >= 0.8
end

local function carved(parent: Instance, name: string, key: string, scale: Vector3, at: CFrame, color: Color3, look: Look?): PartOperation
	local original = masters[key]
	if original == nil then
		local carving = carvings[key]
		assert(carving, `unknown carved shape {key}`)
		original = carving.build() :: PartOperation
		original.UsePartColor = true
		original.SmoothingAngle = carving.smooth
		masters[key] = original
	end
	local part = original:Clone()
	local turned = original.CFrame.Rotation
	local size = original.Size * turned:VectorToObjectSpace(scale):Abs()
	styled(part, name, size, at * CFrame.new(original.CFrame.Position * scale) * turned, color, look or {})
	part.Parent = parent
	return part
end

-- Also used by Cascade.
Rocks.forge = table.freeze({ raw = raw, combine = combine, define = define, carved = carved, styled = styled })

function Rocks.reset()
	for _, old in masters do
		old:Destroy()
	end
	table.clear(masters)
end

-- Shapes -----------------------------------------------------------------------

type Cut = { shape: Shape, size: Vector3, turn: Vector3?, at: Vector3? } -- turn in degrees
type Build = (home: Instance, at: CFrame, scale: Vector3, palette: Palette, look: Look) -> { BasePart }
type ShapeInfo = {
	size: Vector3,
	build: Build,
	cap: Build?, -- moss or turf, the second part
}

local function cut(shape: Shape, size: Vector3, turn: Vector3?, at: Vector3?): Cut
	return { shape = shape, size = size, turn = turn, at = at }
end

-- What all cuts have in common: a convex block with a few large planes. `lift` = height of the middle.
local function convex(cuts: { Cut }, lift: number, grow: number): BasePart
	local parts: { BasePart } = {}
	for _, item in cuts do
		local turn = item.turn or Vector3.zero
		local at = CFrame.new(v3(0, lift, 0) + (item.at or Vector3.zero) * grow)
			* CFrame.Angles(math.rad(turn.X), math.rad(turn.Y), math.rad(turn.Z))
		table.insert(parts, raw(item.shape, item.size * grow, at))
	end
	return combine("intersect", parts)
end

local function defineRock(key: string, cuts: { Cut }, height: number)
	define(key, 35, function(): BasePart
		return convex(cuts, height / 2, 1)
	end)
	-- The same rock a little fatter, only its upper part, cut at an angle so that the edge is no belt.
	define(key .. "Cap", 70, function(): BasePart
		local reach = height * 0.62
		local cutter = raw("Block", v3(40, reach * 2, 40), CFrame.new(0, height + reach * 0.42, 0) * CFrame.Angles(math.rad(8), 0, math.rad(-7)))
		return combine("intersect", { convex(cuts, height / 2 + 0.1, 1.05), cutter })
	end)
end

defineRock("Boulder", {
	cut("Block", v3(6, 4.6, 5.4)),
	cut("Block", v3(6.6, 5.2, 6), v3(0, 32, 8)),
	cut("Block", v3(6.2, 5, 6.2), v3(16, -24, 0)),
	cut("Upright", v3(7.1, 7, 7.1)),
	cut("Front", v3(6.9, 6.9, 9)),
}, 4.6)
defineRock("Loaf", {
	cut("Block", v3(7, 3.2, 4.8)),
	cut("Block", v3(7.2, 3.5, 5.4), v3(0, 20, 6)),
	cut("Block", v3(8, 3.6, 5), v3(14, -14, 0)),
	cut("Upright", v3(7.6, 5, 7.6)),
	cut("Side", v3(9, 5.2, 5.2)),
}, 3.2)
defineRock("Tooth", {
	cut("Block", v3(4.4, 6.6, 4)),
	cut("Block", v3(4.8, 7.2, 4.4), v3(0, 35, 9)),
	cut("Block", v3(5, 6.8, 4.4), v3(-12, -20, 0)),
	cut("Upright", v3(5.2, 9, 5.2)),
}, 6.6)
defineRock("Standing", {
	cut("Block", v3(3.2, 11, 2.6)),
	cut("Block", v3(3.4, 16, 3), v3(0, 0, 4), v3(0, -2, 0)),
	cut("Block", v3(3.4, 16, 3), v3(3, 0, -3), v3(0, -2, 0)),
	cut("Block", v3(14, 12, 8), v3(0, 0, 24), v3(2.44, -0.48, 0)), -- the slanted top
	cut("Block", v3(3.6, 16, 3.6), v3(0, 45, 0)),
}, 11)

define("Slab", 35, function(): BasePart
	return convex({
		cut("Block", v3(5, 0.9, 4.4)),
		cut("Block", v3(5.2, 3, 4.6), v3(0, 38, 0)),
		cut("Block", v3(5.4, 3, 5), v3(0, -27, 0)),
		cut("Front", v3(14, 14, 9), nil, v3(0, -6.55, 0)), -- a very flat dome
	}, 0.45, 1)
end)

-- One layer of a cliff, 2.2 high, all long edges broken.
define("Layer", 35, function(): BasePart
	return convex({
		cut("Block", v3(14, 2.2, 8)),
		cut("Block", v3(15, 6, 8.4), v3(0, 5, 0)),
		cut("Block", v3(20, 6.65, 6.65), v3(45, 0, 0)),
		cut("Block", v3(10.9, 10.9, 12), v3(0, 0, 45)),
		cut("Block", v3(13.86, 6, 13.86), v3(0, 45, 0)),
	}, 0, 1)
end)

-- Flat on top, the underside rises to the front lip. The back half belongs into the cliff.
define("Overhang", 35, function(): BasePart
	return convex({
		cut("Block", v3(14, 4.5, 10)),
		cut("Block", v3(40, 20, 40), v3(27.7, 0, 0), v3(0, 6.6, 5.65)),
		cut("Block", v3(20, 9.55, 9.55), v3(45, 0, 0)),
		cut("Block", v3(14.14, 8, 14.14), v3(0, 45, 0)),
	}, 2.25, 1)
end)

-- Six sides, four-sided tip.
define("Crystal", 10, function(): BasePart
	return convex({
		cut("Block", v3(1.8, 8, 4)),
		cut("Block", v3(1.8, 10, 4), v3(0, 60, 0)),
		cut("Block", v3(1.8, 10, 4), v3(0, 120, 0)),
		cut("Block", v3(8, 6, 6), v3(45, 0, 0), v3(0, -0.1, 0)),
		cut("Block", v3(6, 6, 8), v3(0, 0, 45), v3(0, -0.1, 0)),
	}, 3, 1)
end)

local function single(key: string): Build
	return function(home, at, scale, palette, look)
		return { carved(home, key, key, scale, at, palette.rock, look) }
	end
end
local function cap(key: string): Build
	return function(home, at, scale, palette, _look)
		return { carved(home, "Moss", key .. "Cap", scale, at, palette.moss) }
	end
end

local function cairn(home: Instance, at: CFrame, scale: Vector3, palette: Palette, look: Look): { BasePart }
	local parts: { BasePart } = {}
	local tones = { palette.rock3, palette.rock, palette.rock2, palette.rock, palette.rock2 }
	local height = 0
	for index, width in { 4.2, 3.4, 2.7, 1.9, 1.2 } do
		local grow = width / 7
		local tall = v3(grow, grow * 1.15, grow * 1.3)
		local side = v3(math.sin(index * 2.1) * 0.22, height, math.cos(index * 2.1) * 0.2)
		local frame = at * CFrame.new(side * scale) * CFrame.Angles(0, index * 1.3, math.rad(if index % 2 == 0 then 4 else -3))
		table.insert(parts, carved(home, `Stone_0{index}`, "Loaf", tall * scale, frame, tones[index], look))
		height += 3.2 * tall.Y * 0.88
	end
	return parts
end

-- Three layers in three tones. The edge of a layer never lies above the edge of the one below.
local LAYERS = {
	{ y = 1.1, scale = v3(1, 1, 1), x = 0, z = 0, turn = 0, tone = "rock3" },
	{ y = 3.2, scale = v3(0.92, 1, 0.92), x = 0.5, z = 0.35, turn = 180, tone = "rock" },
	{ y = 5.3, scale = v3(0.97, 1, 0.95), x = -0.4, z = 0.1, turn = 0, tone = "rock2" },
}
local function ledge(home: Instance, at: CFrame, scale: Vector3, palette: Palette, look: Look): { BasePart }
	local parts: { BasePart } = {}
	for index, layer in LAYERS do
		local frame = at * CFrame.new(v3(layer.x, layer.y, layer.z) * scale) * CFrame.Angles(0, math.rad(layer.turn), 0)
		table.insert(parts, carved(home, `Layer_0{index}`, "Layer", layer.scale * scale, frame, palette[layer.tone], look))
	end
	return parts
end
-- Turf that players can stand on, thick at the front edge.
local function turf(top: number, size: Vector3): Build
	return function(home, at, scale, palette, look)
		local thick = 0.9 -- the same on small and large ledges
		local frame = at * CFrame.new(v3(-0.3, top, -0.25) * scale) * CFrame.new(0, thick * 0.12, 0)
		local stretch = v3(size.X / 14 * scale.X, thick / 2.2, size.Z / 8 * scale.Z)
		return { carved(home, "Turf", "Layer", stretch, frame, palette.moss, look) }
	end
end

local CRYSTALS = {
	{ x = 0, z = 0, yaw = 10, lean = 4, thick = 1.25, tall = 1.05 },
	{ x = 1.5, z = 0.5, yaw = -70, lean = 24, thick = 0.95, tall = 0.72 },
	{ x = -1.4, z = 0.6, yaw = 95, lean = 28, thick = 0.85, tall = 0.6 },
	{ x = 0.4, z = -1.4, yaw = 190, lean = 32, thick = 0.75, tall = 0.46 },
	{ x = -0.9, z = -1.1, yaw = 140, lean = 20, thick = 0.55, tall = 0.34 },
}
local function crystals(home: Instance, at: CFrame, scale: Vector3, palette: Palette, look: Look): { BasePart }
	local parts: { BasePart } = {}
	for index, item in CRYSTALS do
		-- Leans away from the middle.
		local outward = math.atan2(item.x, item.z)
		local frame = at
			* CFrame.new(v3(item.x, 0, item.z) * scale)
			* CFrame.Angles(0, outward, 0)
			* CFrame.Angles(math.rad(item.lean), math.rad(item.yaw), 0)
		local color = palette.crystal:Lerp(Kit.WHITE, 0.08 * (index % 3))
		local part = carved(home, `Crystal_0{index}`, "Crystal", v3(item.thick, item.tall, item.thick) * scale, frame, color, look)
		Kit.glowsAtNight(part, palette.crystal)
		table.insert(parts, part)
	end
	return parts
end

local SHAPES: { [string]: ShapeInfo } = {
	Boulder = { size = v3(6, 4.6, 5.4), build = single("Boulder"), cap = cap("Boulder") },
	Loaf = { size = v3(7, 3.2, 4.8), build = single("Loaf"), cap = cap("Loaf") },
	Tooth = { size = v3(4.4, 6.6, 4), build = single("Tooth"), cap = cap("Tooth") },
	Standing = { size = v3(3.2, 11, 2.6), build = single("Standing"), cap = cap("Standing") },
	Slab = { size = v3(5, 0.9, 4.4), build = single("Slab") },
	Cairn = { size = v3(4.2, 5.4, 4), build = cairn },
	Ledge = { size = v3(14, 6.4, 8), build = ledge, cap = turf(6.4, v3(13.4, 0.9, 7.6)) },
	Overhang = { size = v3(14, 4.5, 10), build = single("Overhang"), cap = turf(4.5, v3(13.6, 0.9, 9.8)) },
	Crystals = { size = v3(6, 7.3, 5), build = crystals },
}

function Rocks.sizeOf(kind: string): Vector3
	local shape = SHAPES[kind]
	assert(shape, `unknown rock {kind}`)
	return shape.size
end

-- One rock ---------------------------------------------------------------------

local SOLID_FROM = 1.4 -- studs; smaller ones would only trip people

export type PutOptions = { moss: boolean?, solid: boolean? }

-- One rock with its foot at `at`. One part stays a bare part, more become a model.
function Rocks.put(parent: Instance, name: string, kind: string, at: CFrame, scale: number | Vector3, palette: Palette, options: PutOptions?): Instance
	local shape = SHAPES[kind]
	assert(shape, `unknown rock {kind}`)
	local wanted: PutOptions = options or {}
	local stretch = if typeof(scale) == "number" then Vector3.one * scale else scale :: Vector3
	local solid = wanted.solid
	if solid == nil then
		solid = math.min(shape.size.X * stretch.X, shape.size.Z * stretch.Z) >= SOLID_FROM
	end
	local look: Look = { collide = solid }
	local model = Kit.model(parent, name)
	local parts = shape.build(model, at, stretch, palette, look)
	if wanted.moss and shape.cap then
		shape.cap(model, at, stretch, palette, look)
	elseif #parts == 1 then
		local only = parts[1]
		only.Name = name
		only.PivotOffset = only.CFrame:ToObjectSpace(at)
		only.Parent = parent
		model:Destroy()
		return only
	end
	Kit.setPivot(model, parts[1], at)
	return model
end

export type PlaceOptions = {
	moss: number?, -- chance 0..1, default 0.5; steep or small places never get any
	bury: number?, -- share of the height, default 0.15 to 0.3
	align: number?, -- 0 upright, 1 follows the slope; default 0.6
	yaw: number?, -- degrees
	solid: boolean?,
}

local MOSS_WIDTH, MOSS_FLAT = 2.5, 0.72

-- One rock on the ground at local (x, z), sunk in and leaning with the slope.
function Rocks.place(context: Context, parent: Instance, name: string, kind: string, x: number, z: number, scale: number, palette: Palette, rng: Random, options: PlaceOptions?): Instance
	local wanted: PlaceOptions = options or {}
	local size = Rocks.sizeOf(kind)
	-- Always the same number of draws, so one changed option does not reshuffle everything after it.
	local turn, share, chance = rng:NextNumber(0, 360), rng:NextNumber(0.15, 0.3), rng:NextNumber()
	local stretch = v3(rng:NextNumber(0.88, 1.14), rng:NextNumber(0.88, 1.12), rng:NextNumber(0.88, 1.14)) * scale
	local position, normal = Kit.ground(context, x, z)
	local up = Vector3.yAxis:Lerp(normal, wanted.align or 0.6).Unit
	local steepness = math.sqrt(1 / math.max(normal.Y, 0.35) ^ 2 - 1)
	local hanging = steepness * math.max(size.X, size.Z) * scale * 0.5 * (1 - (wanted.align or 0.6))
	local sink = size.Y * stretch.Y * (wanted.bury or share) + math.min(hanging, size.Y * stretch.Y * 0.35)
	local at = Kit.alignUp(position, up, math.rad(wanted.yaw or turn)) * CFrame.new(0, -sink, 0)
	local moss = chance < (wanted.moss or 0.5) and normal.Y > MOSS_FLAT and size.X * scale >= MOSS_WIDTH
	Kit.breathe(context, 4)
	return Rocks.put(parent, name, kind, at, stretch, Kit.shade(palette, rng), { moss = moss, solid = wanted.solid })
end

-- Groups -------------------------------------------------------------------------

export type GroupOptions = {
	name: string?,
	size: number?, -- width of the largest rock in studs
	palettes: { Palette }?,
	kinds: { string }?, -- for the large and medium ones
	moss: number?, -- see PlaceOptions
	spotId: string?, -- see Kit.isFree
	solid: boolean?,
}

local KINDS = { "Boulder", "Loaf", "Tooth" }
local TRIES = 10

local function isFree(rules: Rules?, x: number, z: number, radius: number, spotId: string?): boolean
	return rules == nil or Kit.isFree(rules, x, z, radius, spotId)
end

local function pick<T>(list: { T }, rng: Random): T
	return list[rng:NextInteger(1, #list)]
end

-- One large, two medium, three to five small ones around local (x, z). nil = no room for the large one.
function Rocks.cluster(context: Context, parent: Instance, x: number, z: number, options: GroupOptions, rules: Rules?, rng: Random): Model?
	local size = options.size or 8
	local palette = pick(options.palettes or Rocks.PALETTES, rng)
	local kinds = options.kinds or KINDS
	local centerX, centerZ, found = x, z, false
	for try = 0, TRIES do
		local angle, reach = rng:NextNumber(0, 2 * math.pi), try / TRIES * size
		centerX, centerZ = x + math.sin(angle) * reach, z + math.cos(angle) * reach
		found = isFree(rules, centerX, centerZ, size / 2, options.spotId)
		if found then
			break
		end
	end
	if not found then
		Kit.warn(context, `rocks: no room for a cluster at {math.round(x)}, {math.round(z)}`)
		return nil
	end

	local model = Kit.model(parent, options.name or "RockCluster")
	local number = 0
	local function add(kind: string, width: number, angle: number, distance: number, moss: number?)
		local px, pz = centerX + math.sin(angle) * distance, centerZ + math.cos(angle) * distance
		if distance > 0 and not isFree(rules, px, pz, width / 2, options.spotId) then
			return
		end
		number += 1
		local scale = width / Rocks.sizeOf(kind).X
		Rocks.place(context, model, string.format("Rock_%02d", number), kind, px, pz, scale, palette, rng, { moss = moss, solid = options.solid })
		if rules and width > 1.5 then
			Kit.occupy(rules, px, pz, width / 2)
		end
	end

	add(pick(kinds, rng), size, 0, 0, options.moss or 0.8)
	-- The medium ones lean on one side of it, the small ones in front of the gaps: a group, not a ring.
	local side = rng:NextNumber(0, 2 * math.pi)
	for index = 1, 2 do
		local width = size * rng:NextNumber(0.46, 0.66)
		add(pick(kinds, rng), width, side + (index * 2 - 3) * rng:NextNumber(0.6, 1), (size + width) * 0.4, options.moss)
	end
	for _ = 1, rng:NextInteger(3, 5) do
		local width = size * rng:NextNumber(0.14, 0.28)
		add(if rng:NextNumber() < 0.6 then "Loaf" else "Boulder", width, side + rng:NextNumber(-1.9, 1.9), size * rng:NextNumber(0.7, 1.15), 0)
	end
	model.WorldPivot = CFrame.new((Kit.ground(context, centerX, centerZ)))
	return model
end

export type LineOptions = {
	name: string?,
	size: number?, -- width of the largest rocks; default 9, shelves 14
	spacing: number?, -- between groups or shelves
	out: number?, -- 1: the open side lies to the right of the running direction (default), -1: to the left
	reach: number?, -- cliffFoot: how far the scree spreads. shelves: how far in front of the line the search begins
	palettes: { Palette }?,
	moss: number?,
	heights: { number }?, -- shelves only: local heights of their feet
	chance: number?, -- shelves only: share of places that get one, default 0.75
	walkable: boolean?, -- shelves only: later props may stand on them. Leave it off if cliffFoot still follows
}

type LinePoint = { x: number, z: number, outward: Vector2 }

-- Places every `spacing` studs along the line, shifted by `shift` of one step.
local function along(points: { Vector2 }, spacing: number, side: number, shift: number): { LinePoint }
	local result: { LinePoint } = {}
	local left = spacing * shift
	for index = 1, #points - 1 do
		local from, to = points[index], points[index + 1]
		local length = (to - from).Magnitude
		if length < 0.01 then
			continue
		end
		local direction = (to - from) / length
		local outward = Vector2.new(-direction.Y, direction.X) * side
		while left <= length do
			local place = from + direction * left
			table.insert(result, { x = place.X, z = place.Y, outward = outward })
			left += spacing
		end
		left -= length
	end
	return result
end

-- Boulders and scree at the foot of a cliff: large ones against the wall, small ones further out, now and then a gap.
function Rocks.cliffFoot(context: Context, parent: Instance, points: { Vector2 }, options: LineOptions, rules: Rules?, rng: Random): Folder
	local folder = Kit.folder(parent, options.name or "CliffFoot")
	local size, palettes = options.size or 9, options.palettes or Rocks.PALETTES
	local reach = options.reach or size * 1.5
	local number = 0
	for index, place in along(points, options.spacing or size * 1.5, options.out or 1, 0.4) do
		local running = Vector2.new(place.outward.Y, -place.outward.X)
		local palette = palettes[(index // 3) % #palettes + 1]
		local full = index % 4 ~= 0 -- every fourth group is only scree
		local function add(kind: string, width: number, out: number, aside: number, moss: number?, bury: number?)
			local px = place.x + place.outward.X * out + running.X * aside
			local pz = place.z + place.outward.Y * out + running.Y * aside
			if not isFree(rules, px, pz, width / 2) then
				return
			end
			number += 1
			local scale = width / Rocks.sizeOf(kind).X
			Rocks.place(context, folder, string.format("FootRock_%03d", number), kind, px, pz, scale, palette, rng, { moss = moss, bury = bury, align = 0.35 })
			if rules and width > 1.5 then
				Kit.occupy(rules, px, pz, width / 2)
			end
		end
		if full then
			local large = size * rng:NextNumber(0.75, 1.1)
			add(pick(KINDS, rng), large, large * 0.2, rng:NextNumber(-2, 2), options.moss or 0.7, 0.3)
			local medium = size * rng:NextNumber(0.36, 0.55)
			add(pick(KINDS, rng), medium, reach * rng:NextNumber(0.35, 0.55), rng:NextNumber(-0.6, 0.6) * size, options.moss)
		end
		for _ = 1, rng:NextInteger(3, 4) do
			local width = size * rng:NextNumber(0.1, 0.24)
			add(if rng:NextNumber() < 0.7 then "Loaf" else "Boulder", width, reach * rng:NextNumber(0.3, 1), rng:NextNumber(-0.7, 0.7) * size, 0)
		end
	end
	return folder
end

-- Ledge blocks on a cliff face. For every height a ray from outside looks for the wall above the foot line; the same
-- heights all along the cliff turn the layers into long bands.
function Rocks.shelves(context: Context, parent: Instance, points: { Vector2 }, options: LineOptions, rules: Rules?, rng: Random): Folder
	local folder = Kit.folder(parent, options.name or "Shelves")
	local size, palettes = options.size or 14, options.palettes or Rocks.PALETTES
	local reach = options.reach or 24
	local palette = Kit.shade(palettes[1], rng)
	local steps: { BasePart } = {}
	local number, missed = 0, 0
	for level, height in options.heights or { 8, 20 } do
		for _, place in along(points, options.spacing or size * 1.35, options.out or 1, if level % 2 == 0 then 0.75 else 0.25) do
			local width, chance = size * rng:NextNumber(0.75, 1.2), rng:NextNumber()
			if chance > (options.chance or 0.75) then
				continue
			end
			local outward = v3(place.outward.X, 0, place.outward.Y)
			local from = context.origin + v3(place.x, height + 2, place.z) + outward * reach
			local hit = Workspace:Raycast(from, -outward * reach * 3, context.rayParams)
			if hit == nil then
				missed += 1
				continue
			end
			local facing = v3(hit.Normal.X, 0, hit.Normal.Z)
			facing = if facing.Magnitude > 0.2 then facing.Unit else outward
			local foot = v3(hit.Position.X, context.origin.Y + height, hit.Position.Z)
			if not isFree(rules, foot.X - context.origin.X, foot.Z - context.origin.Z, 2) then
				continue
			end
			local kind = if width > size and rng:NextNumber() < 0.35 then "Overhang" else "Ledge"
			local shape = Rocks.sizeOf(kind)
			local scale = width / shape.X
			-- Front is -Z; a good half of the depth sticks in the wall.
			local at = CFrame.lookAt(foot, foot + facing) * CFrame.new(0, 0, shape.Z * scale * 0.08)
			number += 1
			local name = string.format("Shelf_%03d", number)
			local shelf = Rocks.put(folder, name, kind, at, v3(scale, math.clamp(scale, 0.7, 1.1), scale), palette, { moss = rng:NextNumber() < (options.moss or 0.8), solid = true })
			for _, part in shelf:GetDescendants() do
				if part:IsA("BasePart") then
					table.insert(steps, part)
				end
			end
			Kit.breathe(context, 6)
		end
	end
	if options.walkable then -- only now, otherwise the rays above would find the shelves themselves
		for _, part in steps do
			Kit.markGround(context, part)
		end
	end
	if missed > 0 then
		Kit.warn(context, `shelves: no wall at {missed} places`)
	end
	return folder
end

-- Contact sheet ------------------------------------------------------------------

export type CatalogItem = {
	name: string,
	build: (context: Context, parent: Instance, cframe: CFrame, scale: number, palette: Palette, rng: Random) -> Instance,
}

Rocks.catalog = {} :: { CatalogItem }
for _, kind in { "Boulder", "Loaf", "Tooth", "Slab", "Standing", "Cairn", "Ledge", "Overhang", "Crystals" } do
	table.insert(Rocks.catalog, {
		name = kind,
		build = function(context: Context, parent: Instance, cframe: CFrame, scale: number, palette: Palette, _rng: Random): Instance
			Kit.breathe(context, 6)
			return Rocks.put(parent, kind, kind, cframe, scale, palette, { moss = true })
		end,
	})
end

return table.freeze(Rocks)
