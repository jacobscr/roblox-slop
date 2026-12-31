--!strict
-- Crystal Hollow, the first landing site on Glimmer. All numbers come from docs/welt/glimmer_hollow.md; shared
-- pieces are in Kit, crystals and rocks are carved here.
-- Edit mode only: require(folder.glimmer_hollow).build({ stage = "blockout" }) or { stage = "full" }.
-- Rebuilds Workspace.World.glimmer_hollow and its terrain box (x, z -160..160 around the origin) from scratch.
-- Same seed, same result. Compass angles below: 0 = north (-Z), 90 = east (+X).
--
-- FOR THE CLIENT, beyond the list at the top of Kit:
--   Tag SP_Aurora        Model "Aurora" with ten Beams, built with Enabled = false. Switch them on while the weather
--                        "aurora" runs. The attachments "Low_01" .. may wander 8 studs. Without it only the sky changes.
--   Attribute EventColor Color3 on parts with SP_Glow: their colour during an aurora instead of NightColor.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context
type Palette = Kit.Palette
type Rules = Kit.Rules

export type Options = {
	stage: "blockout" | "full",
	rocketLevel: number?, -- 0..3, default 2: the level that reaches this site
}

local rgb = Color3.fromRGB
local v2 = Vector2.new

local SITE_ID = "glimmer_hollow"
local ORIGIN = Vector3.new(0, 0, 3000)
local SEED = 33
local DISC_Y = -20

local GROUND = rgb(78, 66, 128)
local BASALT = rgb(58, 47, 102)
local PATH = rgb(134, 118, 196)
local PATH_EDGE = rgb(104, 88, 168)
local VIOLET = rgb(160, 124, 255)
local LILAC = rgb(206, 178, 255)
local DEEP_VIOLET = rgb(122, 92, 214)
local TURQUOISE = rgb(96, 240, 226)
local TURQUOISE_GLOW = rgb(52, 176, 170) -- as Neon it looks like TURQUOISE
local PINK = rgb(255, 140, 214) -- only in the Crystal Garden
local HEART = rgb(255, 176, 236)
local HAZE = rgb(118, 96, 184)
local PLANET = rgb(140, 120, 235)
local WHITE = rgb(255, 255, 255)
local CONTACT = rgb(56, 46, 98)
local MINT_EVENT = rgb(90, 220, 180)
local VEIN_NIGHT = rgb(176, 112, 255)

local BORDER: { Kit.BorderPoint } = {
	{ x = -20, z = -108, kind = "LowRidge", top = 7 },
	{ x = 28, z = -106, kind = "CrystalWall", top = 22 },
	{ x = 70, z = -84, kind = "CrystalWall", top = 22 },
	{ x = 98, z = -44, kind = "CrystalWall", top = 22 },
	{ x = 108, z = 6, kind = "CrystalWall", top = 22 },
	{ x = 96, z = 54, kind = "CrystalWall", top = 22 },
	{ x = 66, z = 98, kind = "CrystalWall", top = 22 },
	{ x = 10, z = 110, kind = "CrystalWall", top = 22 },
	{ x = -44, z = 104, kind = "CrystalWall", top = 22 },
	{ x = -84, z = 72, kind = "CrystalWall", top = 22 },
	{ x = -108, z = 30, kind = "CrystalWall", top = 22 },
	{ x = -110, z = -34, kind = "CrystalWall", top = 22 },
	{ x = -86, z = -80, kind = "LowRidge", top = 7 },
}

-- Kit fits plates to the ground, which leaves steps on the crest and at the foot of a slope this steep. The ramp is
-- therefore built by buildRamp from exact planes and only stands in this list to keep decor away.
local RAMP: Kit.Path = { name = "Ramp", width = 14, points = { v2(0, 84), v2(0, 26) } }
local RAMP_CREST = 70
local RAMP_FOOT = 32.5 -- the slab starts 1.5 before the slope: rounded terrain at the foot can never poke through
local PATHS: { Kit.Path } = {
	{ name = "Main", width = 10, points = { v2(0, 27), v2(2, 0), v2(-4, -40) } },
	{ name = "Garden", width = 8, points = { v2(1, 26), v2(22, 14) } },
	{ name = "Cave", width = 8, points = { v2(0, 25), v2(-30, 14), v2(-59, 1.5) } },
	-- Leaves from the cave path, not from the ramp: beside the ramp the ground is not level.
	{ name = "KioskArm", width = 8, points = { v2(-15, 19.5), v2(-19, 39) } },
	{ name = "PadArm", width = 8, points = { v2(0, 83), v2(19.2, 85.2) } },
	{ name = "BookArm", width = 6, stones = true, points = { v2(-15, 41), v2(-18, 52), v2(-27, 55), v2(-35, 50) } },
	{ name = "NookArm", width = 5, stones = true, points = { v2(48, -12), v2(59, -30), v2(57, -43) } },
}
local LAMPS =
	{ v2(-9, 58), v2(9, 40), v2(8.6, 7), v2(-6.8, -10), v2(6, -27), v2(-23.5, 25), v2(-41, 2), v2(15, 26.5) }

local TERRAIN: Kit.TerrainSpec = {
	base = 0,
	discY = DISC_Y,
	seed = SEED,
	shapes = {
		{ kind = "mound", x = -8, z = -64, rx = 34, rz = 34, height = 4 },
		{ kind = "mound", x = 62, z = -46, rx = 30, rz = 24, height = 4 },
		{ kind = "plateau", x = 0, z = 90, rx = 60, rz = 20, top = 12, edge = 8 },
		{ kind = "plateau", x = 36, z = 88, rx = 17, rz = 17, top = 12, edge = 6 }, -- room for the whole landing pad
		{ kind = "ramp", x1 = 0, z1 = 70, y1 = 12, x2 = 0, z2 = 34, y2 = 0, width = 20 },
	},
	border = BORDER,
	-- Slots 23..25 are the meadow. Dunes 26..28, hollow 29..31, lake 32..34.
	slots = {
		ground = { slot = 29, material = Enum.Material.Slate, variant = "SP_HollowGround", studsPerTile = 22, color = GROUND },
		path = { slot = 30, material = Enum.Material.Pavement, variant = "SP_HollowPath", studsPerTile = 20, color = PATH },
		slope = { slot = 31, material = Enum.Material.Basalt, variant = "SP_HollowCliff", studsPerTile = 34, color = BASALT },
	},
}

local GARDEN: Kit.SpotSpec = {
	id = "hollow_garden",
	name = "Crystal Garden",
	x = 36,
	y = 0,
	z = 4,
	radius = 16,
	anchorY = 0.4,
	anchorYaw = 156,
	sign = { x = 28.8, y = 0, z = 21.6, yaw = 113 },
	accent = PINK,
}
local CAVE: Kit.SpotSpec = {
	id = "hollow_cave",
	name = "Glow Cave",
	x = -78,
	y = 0,
	z = -8,
	radius = 14,
	anchorY = 0.4,
	anchorYaw = -118, -- towards the mouth; -140 from the blueprint looks at the wall beside it
	sign = { x = -50, y = 0, z = 18, yaw = -108 },
	accent = TURQUOISE,
}

local SPAWN = { x = 0, y = 12, z = 84, yaw = 3 }
local PAD = { x = 36, y = 12, z = 88, yaw = 0, rampYaw = 80.5, rocketYaw = 68 }
local KIOSK = { x = -27, y = 0, z = 38, yaw = -114 }
local BOOK = { x = -42, y = 0, z = 50, yaw = -74 }
local HEART_AT = { x = -8, y = 4, z = -64, yaw = -177 }
local HIDEOUT = { x = 66, y = 3.8, z = -46, yaw = 105 } -- between the bowl (123) and the heart (76)

local HIGHEST = 33 -- nothing but the landmark rises above this

-- Colours of the crystals. The night colour is only used by the pieces that glow.
type Tint = { color: Color3, night: Color3 }
local VIOLET_TINT: Tint = { color = VIOLET, night = rgb(116, 78, 214) }
local LILAC_TINT: Tint = { color = LILAC, night = rgb(150, 116, 224) }
local DEEP_TINT: Tint = { color = DEEP_VIOLET, night = rgb(92, 62, 188) }
local PINK_TINT: Tint = { color = PINK, night = rgb(214, 92, 168) }
local TURQUOISE_TINT: Tint = { color = rgb(104, 214, 214), night = TURQUOISE_GLOW }
local CRYSTALS = { VIOLET_TINT, LILAC_TINT, VIOLET_TINT, DEEP_TINT }
local WALL_CRYSTALS = { DEEP_TINT, VIOLET_TINT, DEEP_TINT, LILAC_TINT }
local ROCKS: { Tint } = {
	{ color = rgb(88, 74, 142), night = BASALT },
	{ color = rgb(74, 61, 124), night = BASALT },
	{ color = rgb(98, 82, 154), night = BASALT },
}

local MUSHROOM: Palette = { stem = rgb(214, 204, 250), cap = rgb(84, 214, 204), dot = WHITE }
local MUSHROOMS = { MUSHROOM }
local GRASSES: { Palette } = { { blade = rgb(112, 94, 178) }, { blade = rgb(126, 106, 196) } }
local LAMP: Palette = { post = rgb(92, 76, 156), lamp = rgb(92, 150, 196), lampNight = rgb(120, 190, 236) }

local GROUPS: { Kit.Group } = {
	{ name = "MushroomsNorthWest", template = "T_GlowMushroom", x = -46, z = -52, radius = 6, count = 6, scaleMin = 0.7, scaleMax = 2, scales = { 2, 1.4, 1.1, 0.9, 0.8, 0.7 }, palettes = MUSHROOMS, maxDistance = 9 },
	{ name = "MushroomsEast", template = "T_GlowMushroom", x = 78, z = 26, radius = 7, count = 6, scaleMin = 0.7, scaleMax = 1.8, scales = { 1.8, 1.4, 1.1, 0.9, 0.8, 0.7 }, palettes = MUSHROOMS, maxDistance = 9 },
	{ name = "MushroomsSouthWest", template = "T_GlowMushroom", x = -74, z = 40, radius = 7, count = 6, scaleMin = 0.7, scaleMax = 1.8, scales = { 1.8, 1.3, 1.1, 0.9, 0.8, 0.7 }, palettes = MUSHROOMS, maxDistance = 9 },
	{ name = "GrassWest", template = "T_GrassTuft", x = -40, z = -22, radius = 11, count = 6, scaleMin = 1.1, scaleMax = 1.7, palettes = GRASSES, clumps = 2 },
	{ name = "GrassNorth", template = "T_GrassTuft", x = 34, z = -42, radius = 11, count = 7, scaleMin = 1.1, scaleMax = 1.7, palettes = GRASSES, clumps = 2 },
	{ name = "GrassSouthEast", template = "T_GrassTuft", x = 54, z = 40, radius = 12, count = 7, scaleMin = 1.1, scaleMax = 1.7, palettes = GRASSES, clumps = 2 },
	{ name = "GrassSouthWest", template = "T_GrassTuft", x = -56, z = 32, radius = 10, count = 6, scaleMin = 1.1, scaleMax = 1.7, palettes = GRASSES, clumps = 2 },
	{ name = "GrassEast", template = "T_GrassTuft", x = 80, z = 4, radius = 10, count = 6, scaleMin = 1.1, scaleMax = 1.7, palettes = GRASSES, clumps = 2 },
	{ name = "GrassLedge", template = "T_GrassTuft", x = -34, z = 86, radius = 9, count = 5, scaleMin = 1.1, scaleMax = 1.6, palettes = GRASSES, clumps = 2 },
}

-- Carved shapes ------------------------------------------------------------------
-- Every crystal and rock is a block with slices cut off, so it is convex and its hull is its exact collision.
-- Made once per build, then cloned. The foot of a crystal reaches below 0, so it also stands on a slope.

type Facet = { turn: number, r1: number, y1: number, r2: number, y2: number } -- plane through two points of a profile
local CUT = 80 -- size of the blocks that cut

local function facet(turn: number, r1: number, y1: number, r2: number, y2: number): Facet
	return { turn = turn, r1 = r1, y1 = y1, r2 = r2, y2 = y2 }
end

local OPTIONS = {
	CollisionFidelity = Enum.CollisionFidelity.Hull,
	RenderFidelity = Enum.RenderFidelity.Automatic,
	SplitApart = false,
}

-- The result keeps the axes of the block; its position says where its middle lies in the drawing.
local function cutBlock(width: number, bottom: number, top: number, facets: { Facet }): PartOperation
	local block = Instance.new("Part")
	block.Anchored = true
	block.Size = Vector3.new(width, top - bottom, width)
	block.CFrame = CFrame.identity
	local middle = (top + bottom) / 2
	local cutters: { BasePart } = {}
	for _, item in facets do
		local angle = math.rad(item.turn)
		local out = Vector3.new(math.sin(angle), 0, -math.cos(angle))
		local rise, run = item.y2 - item.y1, item.r2 - item.r1
		local normal = (out * rise - Vector3.yAxis * run).Unit
		local point = out * item.r1 + Vector3.new(0, item.y1 - middle, 0)
		local center = point + normal * (CUT / 2)
		local cutter = Instance.new("Part")
		cutter.Anchored = true
		cutter.Size = Vector3.one * CUT
		cutter.CFrame = CFrame.lookAt(center, center + normal)
		table.insert(cutters, cutter)
	end
	local result = (GeometryService:SubtractAsync(block, cutters, OPTIONS) :: any)[1] :: PartOperation?
	assert(result, "nothing left of the block")
	block:Destroy()
	for _, cutter in cutters do
		cutter:Destroy()
	end
	result.CFrame += Vector3.new(0, middle, 0)
	return result
end

-- One solid of several copies of `source`: { turn, distance, lean, scale }, leaning away from the middle.
type Branch = { turn: number, distance: number, lean: number, scale: number }
local function bouquet(source: PartOperation, branches: { Branch }): PartOperation
	local parts: { BasePart } = {}
	for _, item in branches do
		local copy = source:Clone()
		copy.Size = source.Size * item.scale
		local foot = CFrame.Angles(0, math.rad(-item.turn), 0) * CFrame.new(0, 0, -item.distance)
		local lean = CFrame.Angles(math.rad(-item.lean), 0, 0)
		copy.CFrame = foot * lean * CFrame.new(source.CFrame.Position * item.scale) * source.CFrame.Rotation
		table.insert(parts, copy)
	end
	-- The first branch stands upright in the middle, but it is not at the origin. Bring it there, so it does not
	-- matter in which space the result comes back (see combine in Kit).
	local home = parts[1].CFrame
	for _, part in parts do
		part.CFrame = home:ToObjectSpace(part.CFrame)
	end
	local others = table.clone(parts)
	table.remove(others, 1)
	local result = (GeometryService:UnionAsync(parts[1], others, OPTIONS) :: any)[1] :: PartOperation?
	assert(result, "nothing left of the bouquet")
	for _, part in parts do
		part:Destroy()
	end
	result.CFrame = home * result.CFrame
	return result
end

-- 12 studs high, 3.9 wide, widest at two thirds: friendly, no needle. The six shoulders differ in height.
local function drawCrystal(): PartOperation
	local shoulders = { 7.9, 8.5, 7.4, 8.1, 7.1, 8.3 }
	local tips = { 0.55, 0.35, 0.5, 0.6, 0.4, 0.5 }
	local facets: { Facet } = {}
	for index = 1, 6 do
		local turn = (index - 1) * 60
		table.insert(facets, facet(turn, 1.45, -2, 1.9, 8))
		table.insert(facets, facet(turn, 1.9, shoulders[index], tips[index], 12))
	end
	return cutBlock(4.4, -2, 12, facets)
end

-- Short and broad, its top is one big slanted face.
local function drawStub(): PartOperation
	local facets: { Facet } = { facet(20, 2.1, 3.6, -1.6, 7) }
	for index = 1, 6 do
		table.insert(facets, facet(index * 60 + 20, 1.7, -2, 2.1, 5))
	end
	for index = 1, 3 do
		table.insert(facets, facet(index * 60 + 80, 1.95, 5.4, 1.2, 7))
	end
	return cutBlock(5, -2, 7, facets)
end

-- 6 wide, 4.5 high. `turns` = directions of the sides.
local function drawRock(turns: { number }, shoulders: { number }, tops: { number }): PartOperation
	local facets: { Facet } = {}
	for index, turn in turns do
		local after = turns[index % #turns + 1]
		local gap = (after - turn) % 360
		table.insert(facets, facet(turn, 2.75, -1.5, 2.95, shoulders[index]))
		table.insert(facets, facet(turn + gap / 2, 3, shoulders[index] + 0.3, tops[index], 4.5))
	end
	return cutBlock(6.6, -1.5, 4.5, facets)
end

-- 10 x 10 x 10 around the middle, steep, with a broad top: neighbours of the cave wall close up to the ceiling.
local function drawWallRock(offset: number): PartOperation
	local facets: { Facet } = {}
	for index = 1, 8 do
		local turn = index * 45 + offset
		local bulge = if index % 2 == 0 then 0.2 else 0
		table.insert(facets, facet(turn, 4.5 + bulge, -5, 4.8 + bulge * 0.5, 1.5))
		table.insert(facets, facet(turn + 22.5, 5, 2.4, 3.7 - bulge, 5))
	end
	return cutBlock(10, -5, 5, facets)
end

-- The roof of the cave, 10 wide, 10 high, flat side down.
local function drawCap(): PartOperation
	local facets: { Facet } = {}
	for index = 1, 9 do
		local turn = index * 40
		local bulge = (index * 4 % 9) / 9 -- 0..1, jumps from side to side
		table.insert(facets, facet(turn, 4.6, 0, 4.85, 2 + bulge))
		table.insert(facets, facet(turn + 14, 4.9, 2.6 + bulge, 3.7 - bulge * 0.4, 7))
		table.insert(facets, facet(turn + 27, 3.9, 6.6, 1.4 + bulge * 0.6, 10))
	end
	return cutBlock(10, 0, 10, facets)
end

-- Two points, for the pieces that float.
local function drawShard(): PartOperation
	local facets: { Facet } = {}
	for index = 1, 6 do
		table.insert(facets, facet(index * 60, 0.15, 0, 0.6, 1.3))
		table.insert(facets, facet(index * 60, 0.6, 2, 0.12, 3.6))
	end
	return cutBlock(1.6, 0, 3.6, facets)
end

type Shape = "Crystal" | "Stub" | "Cluster" | "Sprouts" | "RockA" | "RockB" | "RockC" | "WallA" | "WallB" | "Cap" | "Shard"
-- Width and height of the drawing above the ground; `foot` = radius on the ground, decides how deep it sinks on slopes.
local SHAPES: { [string]: { width: number, height: number, foot: number, align: number, lean: number } } = {
	Crystal = { width = 3.9, height = 12, foot = 1, align = 0.3, lean = 7 },
	Stub = { width = 4.2, height = 6.6, foot = 1.3, align = 0.4, lean = 6 },
	Cluster = { width = 8, height = 12, foot = 1.8, align = 0.3, lean = 5 },
	Sprouts = { width = 7, height = 6, foot = 1.6, align = 0.5, lean = 5 },
	RockA = { width = 6, height = 4.5, foot = 1.2, align = 0.5, lean = 8 },
	RockB = { width = 6, height = 4.5, foot = 1.2, align = 0.5, lean = 8 },
	RockC = { width = 6, height = 4.5, foot = 1.2, align = 0.5, lean = 8 },
}

local masters: { [string]: PartOperation } = {}

local function drawShapes()
	table.clear(masters)
	local crystal, stub = drawCrystal(), drawStub()
	masters.Crystal, masters.Stub = crystal, stub
	masters.Cluster = bouquet(crystal, {
		{ turn = 0, distance = 0, lean = 0, scale = 1 },
		{ turn = 65, distance = 1.6, lean = 20, scale = 0.64 },
		{ turn = 200, distance = 1.5, lean = 26, scale = 0.5 },
		{ turn = 305, distance = 1.5, lean = 31, scale = 0.36 },
	})
	masters.Sprouts = bouquet(crystal, {
		{ turn = 0, distance = 0, lean = 0, scale = 0.5 },
		{ turn = 40, distance = 1.1, lean = 24, scale = 0.38 },
		{ turn = 150, distance = 1.1, lean = 32, scale = 0.3 },
		{ turn = 265, distance = 1.1, lean = 28, scale = 0.42 },
	})
	masters.RockA = drawRock({ 0, 62, 118, 176, 240, 300 }, { 1.7, 2.4, 1.4, 2.1, 2.6, 1.8 }, { 1.3, 1.7, 1.1, 1.5, 1.2, 1.7 })
	masters.RockB = drawRock({ 15, 88, 150, 216, 286 }, { 2.5, 1.5, 2, 2.8, 1.6 }, { 1.7, 1, 1.6, 1.2, 1.5 })
	masters.RockC = drawRock({ 30, 80, 145, 190, 255, 325 }, { 1.2, 2, 2.7, 1.6, 2.2, 1.5 }, { 0.9, 1.4, 1.8, 1.1, 1.6, 1.2 })
	masters.WallA, masters.WallB = drawWallRock(0), drawWallRock(9)
	masters.Cap, masters.Shard = drawCap(), drawShard()
	for _, master in masters do
		master.UsePartColor = true
		master.SmoothingAngle = 0 -- crystals keep their edges
	end
end

type Look = {
	material: Enum.Material?,
	transparency: number?,
	reflectance: number?,
	collide: boolean?,
}

-- Copy of a drawn shape, `scale` along the axes of the drawing. `at` = the origin of the drawing.
local function carve(
	parent: Instance,
	name: string,
	shape: Shape,
	scale: Vector3,
	at: CFrame,
	color: Color3,
	look: Look?
): PartOperation
	local master = masters[shape]
	assert(master, `unknown shape {shape}`)
	local wish: Look = look or {}
	local turned = master.CFrame.Rotation
	local part = master:Clone()
	part.Name = name
	part.Anchored = true
	part.Size = master.Size * turned:VectorToObjectSpace(scale):Abs()
	part.CFrame = at * CFrame.new(master.CFrame.Position * scale) * turned
	part.Color = color
	part.Material = wish.material or Enum.Material.SmoothPlastic
	part.Transparency = wish.transparency or 0
	part.Reflectance = wish.reflectance or 0
	part.CanCollide = wish.collide == true
	part.CanQuery = wish.collide == true
	part.CanTouch = false
	part.CastShadow = math.min(part.Size.X, part.Size.Y, part.Size.Z) >= 2 and wish.material ~= Enum.Material.Neon
	part.PivotOffset = part.CFrame:ToObjectSpace(at)
	part.Parent = parent
	return part
end

local CRYSTAL_LOOK: Look = { reflectance = 0.06 }
local SOLID_CRYSTAL: Look = { reflectance = 0.06, collide = true }
local SOLID: Look = { collide = true }
local NEON: Look = { material = Enum.Material.Neon }

-- A crystal of the given width and height.
local function crystalScale(width: number, height: number): Vector3
	return Vector3.new(width / 3.9, height / 12, width / 3.9)
end

local function tinted(color: Color3, rng: Random): Color3
	return Kit.shade({ color = color }, rng).color
end

local function glow(part: BasePart, night: Color3)
	Kit.glowsAtNight(part, night)
	part:SetAttribute("EventColor", MINT_EVENT)
end

local function isRock(shape: Shape): boolean
	return shape == "RockA" or shape == "RockB" or shape == "RockC"
end
local ROCK_SHAPES: { Shape } = { "RockA", "RockB", "RockC" }

-- Decor on the ground --------------------------------------------------------------

-- Frame for a shape at local (x, z). `away` = direction it leans to, as part of the upright.
local function standFrame(context: Context, shape: Shape, x: number, z: number, scale: number, rng: Random, away: Vector3?): CFrame
	local info = SHAPES[shape]
	local position, normal = Kit.ground(context, x, z)
	local lean = math.sin(math.rad(info.lean)) / math.sqrt(2)
	local up = Vector3.yAxis:Lerp(normal, info.align) + Vector3.new(rng:NextNumber(-lean, lean), 0, rng:NextNumber(-lean, lean))
	if away then
		up += away
	end
	local yaw = rng:NextNumber(0, 2 * math.pi)
	local flat = Kit.alignUp(position, up, yaw)
	-- Down until the lowest ground under its foot is covered.
	local radius = info.foot * scale
	if isRock(shape) then
		radius = info.width * scale * 0.42
	end
	local gap = 0
	for index = 1, 8 do
		local angle = index / 8 * 2 * math.pi
		local edge = flat * Vector3.new(math.sin(angle) * radius, 0, math.cos(angle) * radius)
		local below: Vector3 = Kit.ground(context, edge.X - ORIGIN.X, edge.Z - ORIGIN.Z)
		gap = math.max(gap, edge.Y - below.Y)
	end
	-- The shapes reach 2 (rocks 1.5) studs below their origin at scale 1.
	local spare = (if isRock(shape) then 1.2 else 1.7) * scale
	local sink = 0.05 + math.clamp(gap - spare, 0, info.height * scale * 0.4)
	return flat - Vector3.new(0, sink, 0)
end

-- `ghost` = never solid, for everything behind the border wall. `lit` = glows at night.
local function decor(
	context: Context,
	parent: Instance,
	name: string,
	shape: Shape,
	at: CFrame,
	scale: number,
	tint: Tint,
	rng: Random,
	ghost: boolean?,
	lit: boolean?
): PartOperation
	local rock = isRock(shape)
	local solid = not ghost and scale >= (if rock then 0.5 else 0.6)
	local look: Look = { reflectance = if rock then 0 else 0.06, collide = solid }
	local part = carve(parent, name, shape, Vector3.one * scale, at, tinted(tint.color, rng), look)
	if lit then
		glow(part, tint.night)
	end
	Kit.breathe(context, 2)
	return part
end

local function hasRoom(rules: Rules, x: number, z: number, footprint: number): boolean
	for _, other in rules.placed do
		if math.sqrt((x - other.x) ^ 2 + (z - other.z) ^ 2) < 0.6 * (footprint + other.radius) then
			return false
		end
	end
	return true
end

local function footprintOf(shape: Shape, scale: number): number
	return SHAPES[shape].width * scale / 2
end

-- One tight group: the largest piece in the middle, the others around it and leaning away from it.
type Piece = { shape: Shape, scale: number, tint: Tint }
type Heap = { name: string, x: number, z: number, radius: number, pieces: { Piece } }

local function piece(shape: Shape, scale: number, tint: Tint): Piece
	return { shape = shape, scale = scale, tint = tint }
end

local function buildHeap(context: Context, parent: Instance, heap: Heap, rules: Rules, rng: Random)
	local missing = 0
	for index, item in heap.pieces do
		local footprint = footprintOf(item.shape, item.scale)
		local done = false
		for try = 1, 80 do
			local reach = if index == 1 then heap.radius * 0.15 else heap.radius * (0.45 + 0.55 * try / 80)
			local distance = reach * math.sqrt(rng:NextNumber(if index == 1 then 0 else 0.3, 1))
			local angle = rng:NextNumber(0, 2 * math.pi)
			local offset = Vector3.new(math.sin(angle) * distance, 0, math.cos(angle) * distance)
			local x, z = heap.x + offset.X, heap.z + offset.Z
			if
				Kit.borderDistance(rules.border, x, z) < 1
				and hasRoom(rules, x, z, footprint)
				and Kit.isFree(rules, x, z, math.min(footprint, 2.5))
			then
				local away = if index > 1 and not isRock(item.shape) then offset.Unit * 0.14 else nil
				local frame = standFrame(context, item.shape, x, z, item.scale, rng, away)
				local lit = item.shape == "Sprouts"
				decor(context, parent, string.format("%s_%02d", heap.name, index), item.shape, frame, item.scale, item.tint, rng, false, lit)
				Kit.occupy(rules, x, z, footprint)
				done = true
				break
			end
		end
		if not done then
			missing += 1
		end
	end
	if missing > 0 then
		Kit.warn(context, `{heap.name}: no room for {missing} of {#heap.pieces}`)
	end
end

-- The groups of the blueprint, and small islands where the bowl would be bare.
local HEAPS: { Heap } = {
	{
		name = "CrystalsNorthWest",
		x = -62,
		z = -66,
		radius = 9,
		pieces = {
			piece("Cluster", 1.15, VIOLET_TINT),
			piece("Crystal", 0.8, LILAC_TINT),
			piece("RockA", 0.9, ROCKS[1]),
			piece("Stub", 0.7, DEEP_TINT),
			piece("Sprouts", 0.7, LILAC_TINT),
			piece("Sprouts", 0.5, VIOLET_TINT),
		},
	},
	{
		name = "CrystalsEast",
		x = 88,
		z = -14,
		radius = 8,
		pieces = {
			piece("Cluster", 1.1, LILAC_TINT),
			piece("Crystal", 0.8, VIOLET_TINT),
			piece("Stub", 0.8, DEEP_TINT),
			piece("RockB", 0.8, ROCKS[2]),
			piece("Sprouts", 0.6, VIOLET_TINT),
			piece("Sprouts", 0.45, LILAC_TINT),
		},
	},
	{
		name = "CrystalsNorth",
		x = 32,
		z = -84,
		radius = 8,
		pieces = {
			piece("Cluster", 1, VIOLET_TINT),
			piece("Crystal", 0.7, DEEP_TINT),
			piece("RockC", 0.9, ROCKS[3]),
			piece("Stub", 0.7, LILAC_TINT),
			piece("Sprouts", 0.6, LILAC_TINT),
			piece("Sprouts", 0.45, VIOLET_TINT),
		},
	},
	{
		name = "RocksRampFoot",
		x = 28,
		z = 54,
		radius = 7,
		pieces = {
			piece("RockA", 1.3, ROCKS[1]),
			piece("RockB", 0.9, ROCKS[3]),
			piece("RockC", 0.6, ROCKS[2]),
			piece("Sprouts", 0.5, VIOLET_TINT),
		},
	},
	{
		name = "CrystalsRampFoot",
		x = 52,
		z = 52,
		radius = 6,
		pieces = {
			piece("Cluster", 0.75, LILAC_TINT),
			piece("Stub", 0.6, VIOLET_TINT),
			piece("Crystal", 0.45, DEEP_TINT),
			piece("Sprouts", 0.5, VIOLET_TINT),
			piece("Sprouts", 0.35, LILAC_TINT),
		},
	},
	{
		name = "IslandNorth",
		x = 32,
		z = -50,
		radius = 6,
		pieces = {
			piece("RockB", 1.2, ROCKS[1]),
			piece("Crystal", 0.6, LILAC_TINT),
			piece("Stub", 0.55, VIOLET_TINT),
			piece("Sprouts", 0.5, VIOLET_TINT),
		},
	},
	{
		name = "IslandWest",
		x = -43,
		z = -31,
		radius = 6,
		pieces = {
			piece("Cluster", 0.7, DEEP_TINT),
			piece("RockC", 0.9, ROCKS[3]),
			piece("Stub", 0.5, LILAC_TINT),
			piece("Sprouts", 0.45, LILAC_TINT),
		},
	},
	{
		name = "IslandEast",
		x = 72,
		z = 46,
		radius = 6,
		pieces = {
			piece("RockA", 1.2, ROCKS[2]),
			piece("Crystal", 0.75, VIOLET_TINT),
			piece("Stub", 0.6, LILAC_TINT),
			piece("Sprouts", 0.5, LILAC_TINT),
		},
	},
	{
		name = "IslandSouthWest",
		x = -64,
		z = 62,
		radius = 7,
		pieces = {
			piece("Cluster", 0.9, VIOLET_TINT),
			piece("RockB", 1, ROCKS[1]),
			piece("Stub", 0.7, DEEP_TINT),
			piece("Sprouts", 0.55, LILAC_TINT),
			piece("Sprouts", 0.4, VIOLET_TINT),
		},
	},
	{
		name = "IslandNorthEast",
		x = 70,
		z = -72,
		radius = 6,
		pieces = {
			piece("Cluster", 0.8, LILAC_TINT),
			piece("RockC", 1, ROCKS[2]),
			piece("Sprouts", 0.6, VIOLET_TINT),
		},
	},
	{
		name = "LedgeWest",
		x = -36,
		z = 88,
		radius = 7,
		pieces = {
			piece("Cluster", 0.7, VIOLET_TINT),
			piece("RockA", 0.9, ROCKS[3]),
			piece("Stub", 0.6, LILAC_TINT),
			piece("Sprouts", 0.5, LILAC_TINT),
			piece("Sprouts", 0.35, VIOLET_TINT),
		},
	},
}

-- Border ---------------------------------------------------------------------------

type EdgeLayer = {
	shapes: { Shape },
	perCluster: number,
	scaleMin: number,
	scaleMax: number,
	from: number, -- distance from the border line, negative = inside
	to: number,
	tints: { Tint },
	lit: boolean?,
}
type EdgeDecor = { kind: string, spacing: number, layers: { EdgeLayer } }

local EDGES: { EdgeDecor } = {
	{
		kind = "CrystalWall",
		spacing = 15,
		layers = {
			{ shapes = { "Cluster", "Crystal", "Cluster" }, perCluster = 1, scaleMin = 0.95, scaleMax = 1.5, from = 3, to = 11, tints = WALL_CRYSTALS },
			{ shapes = ROCK_SHAPES, perCluster = 2, scaleMin = 1.3, scaleMax = 2.3, from = 1, to = 8, tints = ROCKS },
			{ shapes = { "Stub", "Crystal" }, perCluster = 1, scaleMin = 0.55, scaleMax = 0.9, from = -1, to = 4, tints = CRYSTALS },
			{ shapes = { "Sprouts" }, perCluster = 1, scaleMin = 0.45, scaleMax = 0.8, from = -5, to = 1, tints = CRYSTALS, lit = true },
		},
	},
	{
		kind = "LowRidge", -- low, the view behind the heart stays free
		spacing = 14,
		layers = {
			{ shapes = ROCK_SHAPES, perCluster = 2, scaleMin = 0.7, scaleMax = 1.2, from = 0, to = 6, tints = ROCKS },
			{ shapes = { "Crystal", "Stub" }, perCluster = 1, scaleMin = 0.5, scaleMax = 0.75, from = 1, to = 8, tints = CRYSTALS },
			{ shapes = { "Sprouts" }, perCluster = 1, scaleMin = 0.4, scaleMax = 0.6, from = -4, to = 1, tints = CRYSTALS, lit = true },
		},
	},
}

local CLUSTER_RADIUS = 7

local function buildEdge(context: Context, parent: Instance, edge: EdgeDecor, rules: Rules, rng: Random)
	local missing, number = 0, 0
	local counts: { [EdgeLayer]: number } = {}
	for index, point in BORDER do
		if point.kind ~= edge.kind then
			continue
		end
		local after = BORDER[index % #BORDER + 1]
		local from, to = v2(point.x, point.z), v2(after.x, after.z)
		local length = (to - from).Magnitude
		local along = (to - from) / length
		local outward = v2(along.Y, -along.X)
		local test = (from + to) / 2 + outward
		if Kit.borderDistance(BORDER, test.X, test.Y) < 0 then
			outward = -outward
		end
		local clusters = math.max(math.round(length / edge.spacing), 1)
		for cluster = 1, clusters do
			local center = (cluster - 0.5 + rng:NextNumber(-0.22, 0.22)) * length / clusters
			for layerIndex, layer in edge.layers do
				for _ = 1, layer.perCluster do
					local count = (counts[layer] or 0) + 1
					counts[layer] = count
					local shape = layer.shapes[(count - 1) % #layer.shapes + 1]
					local tint = layer.tints[(count - 1) % #layer.tints + 1]
					local scale = layer.scaleMin + (layer.scaleMax - layer.scaleMin) * rng:NextNumber() ^ 1.4
					local done = false
					for _ = 1, 60 do
						local spread = if layerIndex == 1 then 1.5 else CLUSTER_RADIUS
						local distance = math.clamp(center + rng:NextNumber(-spread, spread), 0, length)
						local out = rng:NextNumber(layer.from, layer.to)
						local place = from + along * distance + outward * out
						local ground: Vector3 = Kit.ground(context, place.X, place.Y)
						-- The hill is high in the south: there the crystals are shorter.
						local size = math.min(scale, (HIGHEST - ground.Y) / SHAPES[shape].height)
						local footprint = footprintOf(shape, size)
						if
							size > 0.3
							and hasRoom(rules, place.X, place.Y, footprint)
							and Kit.isFree(rules, place.X, place.Y, math.min(footprint, 2.5))
						then
							number += 1
							local inside = Vector3.new(-outward.X, 0, -outward.Y)
							local frame = standFrame(context, shape, place.X, place.Y, size, rng, inside * 0.08)
							decor(context, parent, string.format("%s_%03d", edge.kind, number), shape, frame, size, tint, rng, out > 0, layer.lit)
							Kit.occupy(rules, place.X, place.Y, footprint)
							done = true
							break
						end
					end
					if not done then
						missing += 1
					end
				end
			end
		end
	end
	if missing > 0 then
		Kit.warn(context, `{edge.kind}: no room for {missing} pieces`)
	end
end

local function newRules(): Rules
	return {
		border = BORDER,
		paths = { RAMP, table.unpack(PATHS) },
		spots = { GARDEN, CAVE },
		circles = {
			{ x = SPAWN.x, z = SPAWN.z, radius = 8 },
			{ x = 0, z = 100, radius = 9 }, -- the camera behind a player who has just landed
			{ x = PAD.x, z = PAD.z, radius = 18 }, -- with the ramp
			{ x = KIOSK.x, z = KIOSK.z, radius = 10 },
			{ x = -22, z = 47, radius = 4 }, -- Pip
			{ x = BOOK.x, z = BOOK.z, radius = 9 },
			{ x = GARDEN.sign.x, z = GARDEN.sign.z, radius = 5 },
			{ x = CAVE.sign.x, z = CAVE.sign.z, radius = 5 },
			{ x = HEART_AT.x, z = HEART_AT.z, radius = 24 },
			{ x = HIDEOUT.x, z = HIDEOUT.z, radius = 9 },
			{ x = CAVE.x, z = CAVE.z, radius = 36 },
			{ x = -46, z = 9, radius = 8 }, -- in front of the mouth
		},
		placed = {},
		view = nil,
	}
end

-- Fixed places -----------------------------------------------------------------------

local function buildSpawn(context: Context, floors: Folder)
	local at: CFrame = Kit.stand(context, "Spawn", SPAWN.x, SPAWN.y, SPAWN.z, SPAWN.yaw)
	-- A plain part: only the start site has a SpawnLocation. The round plate below is what players see.
	local solid: Kit.Look = { transparency = 1, collide = true }
	Kit.part(context.container, "Spawn", "Block", Vector3.new(8, 1, 8), at * CFrame.new(0, -0.15, 0), WHITE, solid)
	Kit.part(floors, "SpawnRim", "Upright", Vector3.new(11.5, 1.1, 11.5), at * CFrame.new(0, -0.3, 0), VIOLET)
	Kit.part(floors, "SpawnPlate", "Upright", Vector3.new(10, 1.2, 10), at * CFrame.new(0, -0.25, 0), rgb(222, 206, 255))
end

-- Two level landings and one slope between them. Their top faces meet in exact lines, nothing overlaps on the way.
local function buildRamp(context: Context, parent: Folder)
	local look = TERRAIN.slots.path
	local high: Vector3 = Kit.ground(context, 0, SPAWN.z - 6)
	local low: Vector3 = Kit.ground(context, 0, 27)
	local lift = 0.12 -- like the flat plates of Kit
	local function layer(name: string, width: number, drop: number, color: Color3, path: boolean)
		local solid: Kit.Look = { collide = true }
		local parts: { Part } = {}
		local function add(suffix: string, shape: Kit.ShapeName, size: Vector3, frame: CFrame)
			table.insert(parts, Kit.part(parent, name .. suffix, shape, size, frame * CFrame.new(0, -0.6 - drop, 0), color, solid))
		end
		local top, bottom = high.Y + lift, low.Y + lift
		local z = ORIGIN.Z
		add("TopEnd", "Upright", Vector3.new(width, 1.2, width), CFrame.new(ORIGIN.X, top, z + SPAWN.z))
		local upper = SPAWN.z - RAMP_CREST
		add("Top", "Block", Vector3.new(width, 1.2, upper), CFrame.new(ORIGIN.X, top, z + RAMP_CREST + upper / 2))
		local crest = Vector3.new(ORIGIN.X, top, z + RAMP_CREST)
		local foot = Vector3.new(ORIGIN.X, bottom, z + RAMP_FOOT)
		add("Slope", "Block", Vector3.new(width, 1.2, (crest - foot).Magnitude), CFrame.lookAt((crest + foot) / 2, foot))
		local lower = RAMP_FOOT - 26
		add("Foot", "Block", Vector3.new(width, 1.2, lower), CFrame.new(ORIGIN.X, bottom, z + 26 + lower / 2))
		add("FootEnd", "Upright", Vector3.new(width, 1.2, width), CFrame.new(ORIGIN.X, bottom, z + 26))
		for _, part in parts do
			part.CastShadow = false
			if path then
				part.Material = look.material
				part.MaterialVariant = look.variant
			end
		end
	end
	layer("RampRim", 15, 0.08, PATH_EDGE, false)
	layer("RampPlate", 14, 0, look.color, true)
end

local function buildPadAndRocket(context: Context, rocketLevel: number)
	local at: CFrame = Kit.stand(context, "LandingPad", PAD.x, PAD.y, PAD.z, PAD.yaw)
	Kit.landingPad(context, context.container, at, PAD.rampYaw, PLANET)
	local rocketAt = Kit.at(at.Position + Vector3.new(0, Kit.PAD_TOP + 0.1, 0), PAD.rocketYaw)
	Kit.rocket(context.container, rocketAt, rocketLevel)
end

-- Landmark: the Star Heart -------------------------------------------------------------
-- Local numbers: y above the pivot on the hill, `turn` counted from the front, clockwise from above.

-- The low ones stand in front, so that the heart is seen above them.
local PETALS = {
	{ turn = 30, height = 25, width = 7.5, lean = 21, tint = LILAC },
	{ turn = 90, height = 31, width = 8.5, lean = 17, tint = VIOLET },
	{ turn = 150, height = 34, width = 9, lean = 15, tint = LILAC },
	{ turn = 210, height = 28, width = 8, lean = 18, tint = VIOLET },
	{ turn = 270, height = 33, width = 8.5, lean = 17, tint = LILAC },
	{ turn = 330, height = 23, width = 7.5, lean = 22, tint = VIOLET },
}
local THORNS = {
	{ turn = 48, radius = 15.5, height = 10, width = 4, lean = 32 },
	{ turn = 72, radius = 17.5, height = 13, width = 4.5, lean = 34 },
	{ turn = 104, radius = 16, height = 9, width = 3.6, lean = 36 },
	{ turn = 131, radius = 17, height = 14, width = 4.5, lean = 31 },
	{ turn = 163, radius = 16.5, height = 10, width = 3.8, lean = 36 },
	{ turn = 196, radius = 17, height = 13, width = 4.4, lean = 32 },
	{ turn = 228, radius = 16, height = 9, width = 3.6, lean = 37 },
	{ turn = 256, radius = 17.5, height = 14, width = 4.5, lean = 33 },
	{ turn = 285, radius = 16, height = 10, width = 3.8, lean = 35 },
	{ turn = 312, radius = 16, height = 12, width = 4.2, lean = 31 },
}
local VEINS = {
	{ turn = 25, length = 14 },
	{ turn = 88, length = 16 },
	{ turn = 147, length = 13 },
	{ turn = 212, length = 15 },
	{ turn = 270, length = 17 },
	{ turn = 334, length = 15 },
}
local VEIN_START = 11.5
local SHARDS = {
	{ turn = 20, height = 41, scale = 1 },
	{ turn = 62, height = 37, scale = 1.35 },
	{ turn = 112, height = 42, scale = 1.1 },
	{ turn = 158, height = 38, scale = 1.4 },
	{ turn = 201, height = 41, scale = 1 },
	{ turn = 249, height = 36.5, scale = 1.3 },
	{ turn = 296, height = 42, scale = 1.15 },
	{ turn = 338, height = 38, scale = 1.35 },
}
local EMBLEM_HEIGHT = 33

local function turned(degrees: number): CFrame
	return CFrame.Angles(0, math.rad(-degrees), 0)
end

-- A plump heart from two discs and a square, lying in the plane of the front.
local function buildEmblem(model: Model, at: CFrame)
	local function add(name: string, shape: Kit.ShapeName, size: Vector3, offset: CFrame, color: Color3): Part
		local part = Kit.part(model, name, shape, size, at * offset, color, { material = Enum.Material.Neon })
		part:SetAttribute("NightColor", rgb(255, 150, 226))
		part:SetAttribute("EventColor", MINT_EVENT)
		CollectionService:AddTag(part, "SP_Glow")
		CollectionService:AddTag(part, "SP_LandmarkMove")
		return part
	end
	local color = rgb(244, 130, 208)
	local side = 6
	local half = side / 2 / math.sqrt(2) -- middle of the upper edges of the square
	add("HeartSquare", "Block", Vector3.new(side, side, 2.4), CFrame.Angles(0, 0, math.rad(45)), color)
	add("HeartLobeLeft", "Front", Vector3.new(side, side, 2.4), CFrame.new(-half, half, 0), color)
	add("HeartLobeRight", "Front", Vector3.new(side, side, 2.4), CFrame.new(half, half, 0), color)
end

local function buildVeins(context: Context, model: Model, at: CFrame)
	for index, vein in VEINS do
		local widths = { 1.5, 1.1, 0.7 }
		local step = vein.length / 3
		for number, width in widths do
			local function onGround(distance: number): Vector3
				local place = at * turned(vein.turn) * Vector3.new(0, 0, -distance)
				local ground: Vector3 = Kit.ground(context, place.X - ORIGIN.X, place.Z - ORIGIN.Z)
				return ground
			end
			local from = onGround(VEIN_START + (number - 1) * step)
			local to = onGround(VEIN_START + number * step)
			local frame = CFrame.lookAt((from + to) / 2, to)
			local size = Vector3.new(width, 0.5, (to - from).Magnitude + 0.3)
			local part = Kit.part(model, `Vein_0{index}_{number}`, "Block", size, frame, rgb(150, 92, 226), { material = Enum.Material.Neon })
			glow(part, VEIN_NIGHT)
		end
	end
end

local function buildHeart(context: Context)
	local at: CFrame = Kit.stand(context, "Landmark", HEART_AT.x, HEART_AT.y, HEART_AT.z, HEART_AT.yaw)
	local model: Model = Kit.model(context.container, "Landmark")
	-- 40 beats a minute, like the music. Only small parts move: the core, the heart and the shards.
	model:SetAttribute("BreathHeight", EMBLEM_HEIGHT)
	model:SetAttribute("BreathAmount", 0.06)
	model:SetAttribute("BreathSeconds", 1.5)

	local crystalLook: Look = { transparency = 0.32, reflectance = 0.06, collide = true }
	local crystal = carve(model, "HeartCrystal", "Crystal", crystalScale(15, 52), at, rgb(178, 146, 255), crystalLook)
	local core = carve(model, "HeartCore", "Crystal", crystalScale(7, 44), at * CFrame.new(0, 3, 0), HEART, NEON)
	glow(core, rgb(255, 160, 232))
	CollectionService:AddTag(core, "SP_LandmarkMove")
	buildEmblem(model, at * CFrame.new(0, EMBLEM_HEIGHT, -6.8))

	for index, petal in PETALS do
		-- The middle of the petal is 8.5 away from the axis, its foot closer.
		local foot = 8.5 - petal.height / 2 * math.sin(math.rad(petal.lean))
		local frame = at * turned(petal.turn) * CFrame.new(0, -1.5, -foot) * CFrame.Angles(math.rad(-petal.lean), 0, 0)
		carve(model, `Petal_0{index}`, "Crystal", crystalScale(petal.width, petal.height), frame, petal.tint, SOLID_CRYSTAL)
	end
	for index, thorn in THORNS do
		local place = at * turned(thorn.turn) * Vector3.new(0, 0, -(thorn.radius - 3))
		local ground: Vector3 = Kit.ground(context, place.X - ORIGIN.X, place.Z - ORIGIN.Z)
		local frame = CFrame.new(ground - Vector3.new(0, 0.6, 0))
			* at.Rotation
			* turned(thorn.turn)
			* CFrame.Angles(math.rad(-thorn.lean), 0, 0)
		carve(model, string.format("Thorn_%02d", index), "Crystal", crystalScale(thorn.width, thorn.height), frame, DEEP_VIOLET, CRYSTAL_LOOK)
	end
	buildVeins(context, model, at)
	for index, shard in SHARDS do
		local frame = at * turned(shard.turn) * CFrame.new(0, shard.height, -13)
		local part = carve(model, `Shard_0{index}`, "Shard", Vector3.one * shard.scale, frame, rgb(232, 190, 240), NEON)
		glow(part, rgb(255, 214, 250))
		CollectionService:AddTag(part, "SP_LandmarkMove")
	end

	local lamp = Kit.carrier(model, "HeartLight", at * CFrame.new(0, 14, -12))
	Kit.light(lamp, "Light", 44, 1.2, rgb(240, 160, 255))
	Kit.setPivot(model, crystal, at)
end

-- Mushrooms --------------------------------------------------------------------------

-- Kit builds them matt. Large caps glow, small ones sway instead: all glowing would be too bright.
local function lightMushrooms(root: Instance)
	for _, model in root:GetChildren() do
		local cap = model:FindFirstChild("Cap")
		if not model:IsA("Model") or cap == nil or not cap:IsA("BasePart") then
			continue
		end
		if cap.Size.X >= 3.4 * 1.4 - 0.01 then
			cap.Material = Enum.Material.Neon
			cap.Color = TURQUOISE_GLOW
			cap.CastShadow = false
			glow(cap, rgb(70, 214, 204))
		else
			model:SetAttribute("Sway", "plant")
			CollectionService:AddTag(model, "SP_Sway")
		end
	end
end

local function mushroom(context: Context, parent: Instance, name: string, x: number, z: number, scale: number, rng: Random)
	local frame = Kit.propFrame(context, "T_GlowMushroom", x, z, scale, rng:NextNumber(0, 6), rng)
	Kit.prop(context, parent, "T_GlowMushroom", name, frame, scale, Kit.shade(MUSHROOM, rng))
end

local function groupLight(context: Context, parent: Instance, name: string, x: number, z: number)
	local ground: Vector3 = Kit.ground(context, x, z)
	local lamp = Kit.carrier(parent, name, CFrame.new(ground + Vector3.new(0, 5, 0)))
	Kit.light(lamp, "Light", 22, 0.9, TURQUOISE)
end

-- Crystal Garden -----------------------------------------------------------------------

-- Three half rings of soil, open towards the player's arrival from the south-west.
local BED_CENTER = 32 -- compass
local BEDS = {
	{ radius = 7.6, count = 6 },
	{ radius = 10.6, count = 9 },
	{ radius = 13.4, count = 11 },
}
local BED_WIDTH = 1.9
local BED_RHYTHM = { 0.3, 0.17, 0.23, 0.14, 0.27, 0.19 } -- tall and low in turn
local GARDEN_MUSHROOMS = {
	{ compass = 296, distance = 11.4, scale = 0.9 },
	{ compass = 287, distance = 13.3, scale = 0.55 },
	{ compass = 132, distance = 11.6, scale = 0.85 },
	{ compass = 140, distance = 13.4, scale = 0.6 },
	{ compass = 143, distance = 11, scale = 0.45 },
}
local KEEPERS: { { compass: number, distance: number, scale: number, shape: Shape, tint: Tint } } = {
	{ compass = 318, distance = 20, scale = 0.62, shape = "Crystal", tint = LILAC_TINT },
	{ compass = 340, distance = 21, scale = 0.85, shape = "Cluster", tint = VIOLET_TINT },
	{ compass = 8, distance = 20.5, scale = 0.6, shape = "Stub", tint = DEEP_TINT },
	{ compass = 66, distance = 20.5, scale = 0.7, shape = "Crystal", tint = LILAC_TINT },
	{ compass = 88, distance = 21.5, scale = 0.9, shape = "Cluster", tint = VIOLET_TINT },
	{ compass = 114, distance = 20.5, scale = 0.6, shape = "Stub", tint = DEEP_TINT },
}

local function atCompass(spot: Kit.SpotSpec, compass: number, distance: number): (number, number)
	local angle = math.rad(compass)
	return spot.x + math.sin(angle) * distance, spot.z - math.cos(angle) * distance
end

local function decorateGarden(context: Context, habitat: Folder, rules: Rules, rng: Random)
	local ground: Vector3 = Kit.ground(context, GARDEN.x, GARDEN.z)
	local beds = CFrame.new(ground) * CFrame.Angles(0, math.rad(-BED_CENTER), 0)
	local number = 0
	for row, bed in BEDS do
		local outer, inner = 2 * bed.radius + BED_WIDTH, 2 * bed.radius - BED_WIDTH
		local key = Kit.ring(outer, inner, 1, nil, 0)
		Kit.carved(habitat, `Bed_0{row}`, key, Vector3.one, beds * CFrame.new(0, -0.1, 0), rgb(66, 53, 114)).CastShadow = false
		for index = 1, bed.count do
			number += 1
			local compass = BED_CENTER - 90 + (index - 0.5) / bed.count * 180 + rng:NextNumber(-2, 2)
			local x, z = atCompass(GARDEN, compass, bed.radius + rng:NextNumber(-0.25, 0.25))
			local scale = BED_RHYTHM[(index + row * 2) % #BED_RHYTHM + 1] * (0.85 + row * 0.1)
			local tint = if number % 3 == 0 then PINK_TINT elseif number % 3 == 1 then LILAC_TINT else VIOLET_TINT
			-- One in the front row is nibbled at, its crumbs lie beside it.
			local shape: Shape = if number == 2 then "Stub" elseif index % 2 == 0 then "Cluster" else "Crystal"
			local size = if number == 2 then 0.34 else scale
			local position: Vector3 = Kit.ground(context, x, z)
			local lean = math.rad(rng:NextNumber(4, 12))
			local frame = Kit.at(position + Vector3.new(0, 0.25, 0), -compass) * CFrame.Angles(-lean, 0, 0)
			local part = decor(context, habitat, string.format("BedCrystal_%02d", number), shape, frame, size, tint, rng, true, number % 2 == 0)
			part:SetAttribute("Row", row) -- for the five tones of the chimes
			if number == 2 then
				for crumb = 1, 3 do
					local cx, cz = atCompass(GARDEN, compass + crumb * 5 - 14, 6.3 - crumb % 2 * 0.5)
					local below: Vector3 = Kit.ground(context, cx, cz)
					local at = Kit.at(below + Vector3.new(0, 0.05, 0), crumb * 70) * CFrame.Angles(math.rad(70), 0, 0)
					carve(habitat, `Crumb_0{crumb}`, "Shard", Vector3.one * 0.32, at, tint.color, CRYSTAL_LOOK)
				end
			end
		end
	end
	for index, item in GARDEN_MUSHROOMS do
		local x, z = atCompass(GARDEN, item.compass, item.distance)
		mushroom(context, habitat, `GardenMushroom_0{index}`, x, z, item.scale, rng)
	end
	for index, item in KEEPERS do
		local x, z = atCompass(GARDEN, item.compass, item.distance)
		local frame = standFrame(context, item.shape, x, z, item.scale, rng)
		decor(context, habitat, `Keeper_0{index}`, item.shape, frame, item.scale, item.tint, rng)
		Kit.occupy(rules, x, z, footprintOf(item.shape, item.scale))
	end
end

-- Glow Cave ------------------------------------------------------------------------------
-- Angles as in the blueprint: from +X towards +Z. The mouth looks to 28 degrees, the foot of the ramp.
-- The ring of the wall is 3 studs wider than in the blueprint, so the camera has room behind the player.

local MOUTH = 28
local WALL_RADIUS = 29
local CEILING = 16 -- lower side
local CAP = Vector3.new(68, 8.5, 68)
local WALL_ROCK = Vector3.new(18, 20, 12) -- along the wall, up, into the cave
local BEACON_DISTANCE = 36 -- in front of the mouth; over the alien it would stick in the roof

local CAVE_MUSHROOMS = { -- large, medium, small together
	{ angle = 82, radius = 18.5, scale = 1.9 },
	{ angle = 96, radius = 19.5, scale = 1.2 },
	{ angle = 88, radius = 15.6, scale = 0.6 },
	{ angle = 134, radius = 19, scale = 1.4 },
	{ angle = 146, radius = 20, scale = 0.9 },
	{ angle = 139, radius = 16.4, scale = 0.6 },
	{ angle = 172, radius = 18.6, scale = 2.2 },
	{ angle = 159, radius = 18.6, scale = 0.8 },
	{ angle = 242, radius = 18.8, scale = 1.8 },
	{ angle = 255, radius = 19.6, scale = 1.1 },
	{ angle = 249, radius = 15.8, scale = 0.55 },
	{ angle = 296, radius = 19, scale = 1.5 },
	{ angle = 308, radius = 19.6, scale = 0.9 },
	{ angle = 333, radius = 18.6, scale = 1.2 },
}
local CAVE_CRYSTALS: { { angle: number, radius: number, scale: number, shape: Shape, tint: Tint } } = {
	{ angle = 68, radius = 20, scale = 0.4, shape = "Cluster", tint = VIOLET_TINT },
	{ angle = 109, radius = 20.5, scale = 0.42, shape = "Cluster", tint = LILAC_TINT },
	{ angle = 118, radius = 18.4, scale = 0.3, shape = "Sprouts", tint = TURQUOISE_TINT },
	{ angle = 153, radius = 17, scale = 0.22, shape = "Sprouts", tint = TURQUOISE_TINT },
	{ angle = 184, radius = 19.6, scale = 0.35, shape = "Sprouts", tint = VIOLET_TINT },
	{ angle = 232, radius = 20, scale = 0.42, shape = "Cluster", tint = VIOLET_TINT },
	{ angle = 268, radius = 19.6, scale = 0.45, shape = "Cluster", tint = LILAC_TINT },
	{ angle = 281, radius = 18.6, scale = 0.35, shape = "Sprouts", tint = TURQUOISE_TINT },
	{ angle = 320, radius = 20.4, scale = 0.4, shape = "Cluster", tint = VIOLET_TINT },
	{ angle = 346, radius = 20, scale = 0.35, shape = "Sprouts", tint = LILAC_TINT },
}
local CEILING_CRYSTALS = { -- none within 7 studs of the alien
	{ angle = 40, radius = 19, scale = 0.28 },
	{ angle = 55, radius = 15, scale = 0.4 },
	{ angle = 72, radius = 20, scale = 0.32 },
	{ angle = 104, radius = 13, scale = 0.24 },
	{ angle = 118, radius = 18, scale = 0.45 },
	{ angle = 128, radius = 15, scale = 0.28 },
	{ angle = 170, radius = 13.5, scale = 0.35 },
	{ angle = 194, radius = 18, scale = 0.42 },
	{ angle = 205, radius = 14.5, scale = 0.24 },
	{ angle = 243, radius = 14, scale = 0.4 },
	{ angle = 258, radius = 18, scale = 0.3 },
	{ angle = 296, radius = 13, scale = 0.26 },
	{ angle = 311, radius = 17, scale = 0.45 },
	{ angle = 352, radius = 18, scale = 0.32 },
}
local CEILING_ROCKS = {
	{ angle = 118, radius = 16.5, size = Vector3.new(17, 5, 13) },
	{ angle = 200, radius = 17, size = Vector3.new(18, 6, 12) },
	{ angle = 262, radius = 16, size = Vector3.new(15, 5, 13) },
	{ angle = 318, radius = 18, size = Vector3.new(16, 6, 12) },
	{ angle = 50, radius = 19, size = Vector3.new(14, 4, 11) },
}
-- They break the straight rim of the roof and pile up to a hill. y = middle, lean = outwards.
local RIM_ROCKS = {
	{ angle = 355, radius = 30, y = 18.5, lean = 8, size = Vector3.new(19, 9, 12) },
	{ angle = 31, radius = 30, y = 20, lean = 6, size = Vector3.new(24, 6.5, 11) }, -- the lintel
	{ angle = 66, radius = 30.5, y = 18, lean = 10, size = Vector3.new(18, 10, 12) },
	{ angle = 98, radius = 30, y = 19, lean = 7, size = Vector3.new(20, 8, 13) },
	{ angle = 136, radius = 30, y = 18, lean = 9, size = Vector3.new(19, 9, 12) },
	{ angle = 278, radius = 30, y = 18.5, lean = 8, size = Vector3.new(19, 9, 12) },
	{ angle = 318, radius = 30.5, y = 19, lean = 9, size = Vector3.new(21, 9, 13) },
	{ angle = 60, radius = 13, y = 22.4, lean = 4, size = Vector3.new(24, 9, 20) },
	{ angle = 340, radius = 14, y = 22, lean = 5, size = Vector3.new(21, 9, 18) },
}
-- On the roof and around the foot, so nobody sees a round tin. Clockwise from the visible side.
local CAVE_OUTSIDE: { { angle: number, radius: number, scale: number, shape: Shape, tint: Tint } } = {
	{ angle = 66, radius = 38, scale = 0.85, shape = "Cluster", tint = VIOLET_TINT },
	{ angle = 78, radius = 38, scale = 1.2, shape = "RockB", tint = ROCKS[1] },
	{ angle = 71, radius = 42, scale = 0.5, shape = "Sprouts", tint = LILAC_TINT },
	{ angle = 104, radius = 38, scale = 1.5, shape = "RockA", tint = ROCKS[3] },
	{ angle = 119, radius = 38, scale = 0.7, shape = "Stub", tint = DEEP_TINT },
	{ angle = 350, radius = 37.5, scale = 1.3, shape = "RockC", tint = ROCKS[1] },
	{ angle = 338, radius = 38.5, scale = 0.75, shape = "Cluster", tint = LILAC_TINT },
	{ angle = 344, radius = 42, scale = 0.45, shape = "Sprouts", tint = VIOLET_TINT },
	{ angle = 310, radius = 38, scale = 1.5, shape = "RockB", tint = ROCKS[2] },
	{ angle = 292, radius = 38, scale = 0.7, shape = "Stub", tint = VIOLET_TINT },
}
local CAVE_ROOF: { { angle: number, radius: number, scale: number, shape: Shape, tint: Tint } } = {
	{ angle = 12, radius = 25, scale = 0.5, shape = "Cluster", tint = VIOLET_TINT },
	{ angle = 52, radius = 27, scale = 0.42, shape = "Stub", tint = LILAC_TINT },
	{ angle = 86, radius = 24, scale = 0.45, shape = "Cluster", tint = DEEP_TINT },
	{ angle = 330, radius = 24, scale = 0.55, shape = "Stub", tint = DEEP_TINT },
	{ angle = 135, radius = 22, scale = 0.45, shape = "Cluster", tint = LILAC_TINT },
	{ angle = 30, radius = 20, scale = 0.9, shape = "RockA", tint = ROCKS[3] },
	{ angle = 70, radius = 12, scale = 1.1, shape = "RockC", tint = ROCKS[1] },
	{ angle = 350, radius = 15, scale = 0.9, shape = "RockB", tint = ROCKS[2] },
}
local HOLES = { { angle = 115, radius = 22.4 }, { angle = 262, radius = 22.4 }, { angle = 285, radius = 22.4 } }

-- Local (x, z) in the cave.
local function inCave(angle: number, radius: number): (number, number)
	local rad = math.rad(angle)
	return CAVE.x + math.cos(rad) * radius, CAVE.z + math.sin(rad) * radius
end

-- World frame at this height, front (-Z) towards the middle of the cave.
local function facingIn(floor: Vector3, angle: number, radius: number, height: number): CFrame
	local x, z = inCave(angle, radius)
	local place = Vector3.new(ORIGIN.X + x, floor.Y + height, ORIGIN.Z + z)
	return CFrame.lookAt(place, Vector3.new(floor.X, place.Y, floor.Z))
end

-- Height of the roof above its lower side, `radius` in studs; follows the profile in drawCap.
local function capHeight(radius: number): number
	local r = radius / CAP.X * 10
	local share = if r < 1.7 then 1 elseif r < 3.6 then 1 - (r - 1.7) / 1.9 * 0.33 else 0.67 - (r - 3.6) / 1.3 * 0.4
	return share * CAP.Y
end

local function buildCaveShell(cave: Model, floor: Vector3)
	for index = 1, 12 do
		local angle = MOUTH + 40 + (index - 1) * 280 / 11
		local color = if index % 2 == 0 then rgb(72, 59, 122) else rgb(84, 70, 138)
		local shape: Shape = if index % 3 == 0 then "WallB" else "WallA"
		local frame = facingIn(floor, angle, WALL_RADIUS, WALL_ROCK.Y / 2 - 2 + index % 2 * 0.6)
		carve(cave, string.format("Wall_%02d", index), shape, WALL_ROCK / 10, frame, color, SOLID)
	end
	-- The ceiling stops the camera, the cap is only what is seen from outside.
	local ceiling = CFrame.new(floor + Vector3.new(0, CEILING + 0.8, 0))
	Kit.part(cave, "Ceiling", "Upright", Vector3.new(61, 1.6, 61), ceiling, rgb(66, 54, 114), { collide = true })
	local cap = CFrame.new(floor + Vector3.new(0, CEILING + 0.3, 0)) * CFrame.Angles(0, math.rad(20), 0)
	carve(cave, "Cap", "Cap", CAP / 10, cap, rgb(80, 66, 134))
	for index, rock in RIM_ROCKS do
		local frame = facingIn(floor, rock.angle, rock.radius, rock.y) * CFrame.Angles(math.rad(rock.lean), 0, 0)
		carve(cave, string.format("RoofRock_%02d", index), if index % 2 == 0 then "WallA" else "WallB", rock.size / 10, frame, if index % 3 == 0 then rgb(92, 77, 148) else rgb(76, 62, 128))
	end
	for index, rock in CEILING_ROCKS do
		local frame = facingIn(floor, rock.angle, rock.radius, CEILING)
		carve(cave, `CeilingRock_0{index}`, "WallB", rock.size / 10, frame, rgb(76, 62, 128))
	end

	-- Two crystals lean together over the mouth.
	for index, side in { -1, 1 } do
		local x, z = inCave(MOUTH + 24 * side, WALL_RADIUS + 1.5)
		local ox, oz = inCave(MOUTH - 24 * side, WALL_RADIUS + 1.5)
		local toOther = Vector3.new(ox - x, 0, oz - z).Unit
		local up = Vector3.yAxis + toOther * 0.16
		local frame = Kit.alignUp(Vector3.new(ORIGIN.X + x, floor.Y - 0.6, ORIGIN.Z + z), up, 0)
		carve(cave, `MouthCrystal_0{index}`, "Crystal", crystalScale(5.6, 19), frame, LILAC, SOLID_CRYSTAL)
		-- The turquoise rim: a low glowing bunch at each foot.
		local rx, rz = inCave(MOUTH + 27 * side, WALL_RADIUS + 5)
		local foot = Kit.at(Vector3.new(ORIGIN.X + rx, floor.Y, ORIGIN.Z + rz), index * 100)
		local rim = carve(cave, `MouthRim_0{index}`, "Sprouts", Vector3.one * 0.85, foot, TURQUOISE_GLOW, NEON)
		glow(rim, rgb(70, 214, 204))
	end
	-- One more on the lintel: seen from the ledge above the roof of the kiosk.
	local lintel = facingIn(floor, MOUTH + 3, WALL_RADIUS + 2, 22.4) * CFrame.Angles(math.rad(12), 0, 0)
	glow(carve(cave, "MouthRim_03", "Sprouts", Vector3.one * 0.7, lintel, TURQUOISE_GLOW, NEON), rgb(70, 214, 204))
end

-- Round aliens hand in hand, drawn on the back wall with glowing strokes.
local function buildDrawing(cave: Model, floor: Vector3)
	local wall = facingIn(floor, MOUTH + 180, 23.4, 4.2)
	Kit.carved(cave, "DrawingWall", Kit.board(14, 11, 4, 1.8), Vector3.one, wall, rgb(92, 78, 150), { collide = true })
	local face = wall * CFrame.new(0, 1.4, -2.05)
	local ringKey = Kit.ring(3.2, 2.5, 0.3)
	local colors = { rgb(70, 190, 182), rgb(168, 126, 226), rgb(70, 190, 182) }
	for index, color in colors do
		local x = (index - 2) * 4.2
		local y = if index == 2 then 0.4 else 0
		local place = face * CFrame.new(x, y, 0)
		local neon: Kit.Look = { material = Enum.Material.Neon }
		Kit.carved(cave, `DrawingBody_0{index}`, ringKey, Vector3.one, place * CFrame.Angles(math.rad(90), 0, 0), color, neon)
		for _, side in { -1, 1 } do
			local suffix = if side < 0 then "A" else "B"
			Kit.part(cave, `DrawingEye_0{index}{suffix}`, "Front", Vector3.new(0.4, 0.4, 0.3), place * CFrame.new(0.55 * side, 0.2, 0), color, neon)
			local leg = CFrame.new(0.6 * side, -2.2, 0)
			Kit.part(cave, `DrawingLeg_0{index}{suffix}`, "Block", Vector3.new(0.35, 1.3, 0.3), place * leg, color, neon)
		end
		if index < 3 then
			local arm = face * CFrame.new(x + 2.1, 0, 0) * CFrame.Angles(0, 0, math.rad(if index == 1 then 14 else -14))
			Kit.part(cave, `DrawingArm_0{index}`, "Block", Vector3.new(1.5, 0.35, 0.3), arm, color, neon)
		end
	end
end

local function decorateCave(context: Context, habitat: Folder, floor: Vector3, rng: Random)
	-- A shallow glowing pool under the alien.
	local pool = CFrame.new(floor)
	local water = Kit.part(habitat, "GlowPool", "Upright", Vector3.new(10.4, 0.5, 10.4), pool, TURQUOISE_GLOW, { material = Enum.Material.Neon, transparency = 0.25 })
	water.CastShadow = false
	Kit.carved(habitat, "PoolRim", Kit.ring(12, 10, 0.8, nil, nil, true), Vector3.one, pool, rgb(112, 94, 178)).CastShadow = false

	for index, item in CAVE_MUSHROOMS do
		local x, z = inCave(item.angle, item.radius)
		mushroom(context, habitat, string.format("CaveMushroom_%02d", index), x, z, item.scale, rng)
	end
	for index, item in CAVE_CRYSTALS do
		local x, z = inCave(item.angle, item.radius)
		local frame = standFrame(context, item.shape, x, z, item.scale, rng)
		decor(context, habitat, string.format("CaveCrystal_%02d", index), item.shape, frame, item.scale, item.tint, rng, true, item.shape == "Sprouts")
	end
	for index, item in CEILING_CRYSTALS do
		local frame = facingIn(floor, item.angle, item.radius, CEILING)
			* CFrame.Angles(math.rad(180 + rng:NextNumber(-8, 8)), rng:NextNumber(0, 6), 0)
		local tint = if index % 4 == 0 then TURQUOISE_TINT elseif index % 2 == 0 then LILAC_TINT else VIOLET_TINT
		local shape: Shape = if index % 3 == 0 then "Cluster" else "Crystal"
		decor(context, habitat, string.format("CeilingCrystal_%02d", index), shape, frame, item.scale, tint, rng, true)
	end
	-- Somebody lives here: pairs of eyes in dark holes between the mushrooms.
	for index, hole in HOLES do
		local frame = facingIn(floor, hole.angle, hole.radius, 1.6)
		Kit.part(habitat, `Hole_0{index}`, "Egg", Vector3.new(3.4, 3.6, 1.8), frame, rgb(34, 26, 62))
		for _, side in { -1, 1 } do
			local suffix = if side < 0 then "Left" else "Right"
			local eye = frame * CFrame.new(0.5 * side, 0.4, -0.84)
			Kit.part(habitat, `HoleEye{suffix}_0{index}`, "Egg", Vector3.new(0.5, 0.75, 0.25), eye, rgb(110, 214, 196), { material = Enum.Material.Neon })
		end
	end
	local lamp = Kit.carrier(habitat, "CaveLight", CFrame.new(floor + Vector3.new(0, 9, 0)))
	Kit.light(lamp, "Light", 32, 1.3, TURQUOISE)
	local mx, mz = inCave(MOUTH, WALL_RADIUS - 1)
	local mouth = Kit.carrier(habitat, "MouthLight", CFrame.new(ORIGIN.X + mx, floor.Y + 6, ORIGIN.Z + mz))
	Kit.light(mouth, "Light", 24, 0.7, TURQUOISE)
end

local function decorateCaveOutside(context: Context, parent: Folder, floor: Vector3, rules: Rules, rng: Random)
	for index, item in CAVE_OUTSIDE do
		local x, z = inCave(item.angle, item.radius)
		local frame = standFrame(context, item.shape, x, z, item.scale, rng)
		decor(context, parent, string.format("CaveFoot_%02d", index), item.shape, frame, item.scale, item.tint, rng, false, item.shape == "Sprouts")
		Kit.occupy(rules, x, z, footprintOf(item.shape, item.scale))
	end
	for index, item in CAVE_ROOF do
		local x, z = inCave(item.angle, item.radius)
		local height = floor.Y + CEILING + 0.3 + capHeight(item.radius) - 0.5
		local outward = Vector3.new(x - CAVE.x, 0, z - CAVE.z).Unit
		local frame = Kit.alignUp(Vector3.new(ORIGIN.X + x, height, ORIGIN.Z + z), Vector3.yAxis + outward * 0.25, rng:NextNumber(0, 6))
		decor(context, parent, `CaveRoof_0{index}`, item.shape, frame, item.scale, item.tint, rng, true)
	end
end

-- The rock face under the ledge, crystals along the ramp ------------------------------

-- z of the point where the ground under the ledge is this high.
local function cliffAt(x: number, height: number): number?
	for z = 80, 50, -0.5 do
		local ground = Kit.heightAt(TERRAIN, x, z)
		if ground <= height then
			return z
		end
	end
	return nil
end

local function buildCliff(context: Context, parent: Folder, rules: Rules, rng: Random)
	local number = 0
	for _, side in { -1, 1 } do
		local x = 18.5
		while x < 60 do
			local scale = rng:NextNumber(1.35, 1.95)
			local z = cliffAt(x * side, 5)
			if z and Kit.isFree(rules, x * side, z, 1.5) then
				number += 1
				local shape = ROCK_SHAPES[number % 3 + 1]
				local ground: Vector3 = Kit.ground(context, x * side, z)
				-- Half in the slope, its top stays below the edge.
				local frame = Kit.at(ground - Vector3.new(0, 2.2 * scale, 0), rng:NextNumber(0, 360))
				local tall = Vector3.new(scale, scale * 1.35, scale)
				carve(parent, string.format("Cliff_%02d", number), shape, tall, frame, tinted(ROCKS[number % 3 + 1].color, rng), SOLID)
				if number % 2 == 0 then
					local foot = z - 3 * scale - 1.5
					local small = rng:NextNumber(0.4, 0.65)
					if Kit.isFree(rules, x * side + 1.5, foot, 1.5) then
						local stand = standFrame(context, "Sprouts", x * side + 1.5, foot, small, rng, Vector3.new(0, 0, -0.1))
						decor(context, parent, string.format("CliffSprouts_%02d", number), "Sprouts", stand, small, CRYSTALS[number % 4 + 1], rng, false, true)
						Kit.occupy(rules, x * side + 1.5, foot, 3.5 * small)
					end
				end
				Kit.occupy(rules, x * side, z, 2.5 * scale)
			end
			x += 5.4 * scale
		end
	end
end

-- Where players could step off the side of the ramp: groups of three with gaps.
local RAMP_GROUPS = { { side = -1, z = 47 }, { side = 1, z = 49 }, { side = -1, z = 66.5 }, { side = 1, z = 62.5 } }
local function buildRampCrystals(context: Context, parent: Folder, rules: Rules, rng: Random)
	for index, group in RAMP_GROUPS do
		for number, offset in { 0, 2.6, -2.2 } do
			local x = group.side * (10.4 + number % 2 * 0.9)
			local z = group.z + offset
			local scale = ({ 0.36, 0.24, 0.17 })[number]
			local tint = CRYSTALS[(index + number) % #CRYSTALS + 1]
			local shape: Shape = if number == 1 then "Cluster" else "Crystal"
			local frame = standFrame(context, shape, x, z, scale, rng, Vector3.new(group.side * 0.12, 0, 0))
			decor(context, parent, `RampCrystal_0{index}_{number}`, shape, frame, scale, tint, rng, true, number == 2)
			Kit.occupy(rules, x, z, footprintOf(shape, scale))
		end
	end
end

-- Hideout: the Listening Stones -----------------------------------------------------------

local function buildHideout(context: Context, geometry: Folder, rng: Random)
	local at: CFrame = Kit.stand(context, "Hideout", HIDEOUT.x, HIDEOUT.y, HIDEOUT.z, HIDEOUT.yaw)
	local model: Model = Kit.model(geometry, "Hideout")
	local primary: BasePart? = nil
	for index, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		local place = at * Vector3.new(2.4 * side, 0, 0)
		local ground: Vector3 = Kit.ground(context, place.X - ORIGIN.X, place.Z - ORIGIN.Z)
		local frame = CFrame.new(ground) * at.Rotation
		-- A flat rock with a cushion, 1.8 high.
		local shape: Shape = if index == 1 then "RockA" else "RockB"
		local stone = carve(model, "Stone" .. suffix, shape, Vector3.new(0.72, 0.36, 0.66), frame, rgb(124, 104, 190), SOLID)
		primary = primary or stone
		Kit.part(model, "Cushion" .. suffix, "Egg", Vector3.new(2.9, 0.9, 2.6), frame * CFrame.new(0, 1.65, 0), if index == 1 then VIOLET else LILAC)
		local seat = Kit.seat(model, "Seat" .. suffix, Vector3.new(2.4, 0.5, 1.8), frame * CFrame.new(0, 1.8, 0), VIOLET)
		seat.Transparency = 1
		seat.CastShadow = false
	end
	local crystals = {
		{ turn = 108, scale = 0.35, tint = VIOLET_TINT },
		{ turn = 143, scale = 0.52, tint = LILAC_TINT },
		{ turn = 180, scale = 0.64, tint = VIOLET_TINT },
		{ turn = 216, scale = 0.46, tint = DEEP_TINT },
		{ turn = 250, scale = 0.32, tint = LILAC_TINT },
	}
	for index, item in crystals do
		local place = at * turned(item.turn) * Vector3.new(0, 0, -6)
		local away = at:VectorToWorldSpace(turned(item.turn).LookVector) * 0.12
		local frame = standFrame(context, "Cluster", place.X - ORIGIN.X, place.Z - ORIGIN.Z, item.scale, rng, away)
		decor(context, model, `Listener_0{index}`, "Cluster", frame, item.scale, item.tint, rng, false, index % 2 == 0)
	end
	Kit.setPivot(model, primary :: BasePart, at)
end

-- Backdrop, aurora, spores ---------------------------------------------------------------

local SPIRES = { -- local place of the foot, size, tilt in degrees around X and Z
	{ x = -150, y = -22, z = -330, width = 46, height = 86, tilt = v2(4, 7), far = 0.6 },
	{ x = -95, y = -22, z = -380, width = 60, height = 100, tilt = v2(-3, -5), far = 0.68 },
	{ x = 60, y = -22, z = -400, width = 70, height = 92, tilt = v2(3, -8), far = 0.7 },
	{ x = 130, y = -22, z = -350, width = 44, height = 74, tilt = v2(-2, -11), far = 0.65 },
	{ x = -250, y = -22, z = -280, width = 50, height = 70, tilt = v2(5, 10), far = 0.6 },
}
local RIDGES: { Kit.Silhouette } = {
	{ x = -40, y = -150, z = -520, diameter = 340 },
	{ x = 260, y = -150, z = -460, diameter = 350 },
	{ x = -380, y = -150, z = -380, diameter = 350 },
}
local LUMI = Vector3.new(292, 210, -681)
local LUMI_DIAMETER = 190
local CRATERS = { -- right and up as seen from the site, width
	{ x = -0.42, y = 0.3, size = 44 },
	{ x = 0.3, y = 0.46, size = 26 },
	{ x = 0.2, y = -0.12, size = 34 },
	{ x = -0.3, y = -0.42, size = 30 },
	{ x = 0.58, y = -0.36, size = 22 },
}

local function buildLumi(context: Context, model: Model)
	local center = context.origin + LUMI
	local ball = Kit.part(model, "Lumi", "Ball", Vector3.one * LUMI_DIAMETER, CFrame.new(center), rgb(126, 112, 214))
	ball.CastShadow = false
	local view = CFrame.lookAt(Vector3.zero, LUMI) -- -Z looks from the site to Lumi
	for index, crater in CRATERS do
		local depth = math.sqrt(1 - crater.x ^ 2 - crater.y ^ 2)
		local direction = view:VectorToWorldSpace(Vector3.new(crater.x, crater.y, depth))
		local spot: CFrame = Kit.onEgg(center, Vector3.one * LUMI_DIAMETER / 2, direction)
		local size = Vector3.new(crater.size, 5, crater.size)
		local part = Kit.part(model, `LumiCrater_0{index}`, "Egg", size, spot, rgb(104, 90, 190))
		part.CastShadow = false
	end
end

local function buildBackdrop(context: Context, full: boolean)
	local model: Model = Kit.backdropModel(context)
	Kit.groundDisc(context, model, DISC_Y, rgb(70, 58, 118))
	if not full then
		return
	end
	for index, spire in SPIRES do
		local foot = CFrame.new(context.origin + Vector3.new(spire.x, spire.y, spire.z))
			* CFrame.Angles(math.rad(spire.tilt.X), 0, math.rad(spire.tilt.Y))
		local color = Kit.mix(VIOLET, HAZE, spire.far)
		carve(model, `Spire_0{index}`, "Crystal", crystalScale(spire.width, spire.height), foot, color).CastShadow = false
		-- A smaller one leans against it, a single crystal looks like a tower.
		local lean = CFrame.new(spire.width * 0.42, 0, 4) * CFrame.Angles(0, 0, math.rad(-16))
		local small = crystalScale(spire.width * 0.6, spire.height * 0.55)
		carve(model, `SpireSide_0{index}`, "Crystal", small, foot * lean, Kit.mix(DEEP_VIOLET, HAZE, spire.far)).CastShadow = false
	end
	Kit.silhouettes(context, model, RIDGES, Kit.mix(GROUND, HAZE, 0.5))
	-- Banks of violet mist where the ground disc ends.
	Kit.rimClouds(context, model, DISC_Y, { Kit.mix(GROUND, HAZE, 0.72), Kit.mix(GROUND, HAZE, 0.88) })
	buildLumi(context, model)
end

local AURORA_BEAMS = 10

-- Ten standing curtains in an S. They stay outside of Backdrop: LightingController switches all beams there on.
local function buildAurora(context: Context)
	local model: Model = Kit.model(context.container, "Aurora")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	CollectionService:AddTag(model, "SP_Aurora")
	local carrier = Kit.carrier(model, "Carrier", CFrame.new(context.origin))
	Kit.setPivot(model, carrier, CFrame.new(context.origin))
	for index = 1, AURORA_BEAMS do
		local share = (index - 1) / (AURORA_BEAMS - 1)
		local x = -150 + 300 * share
		local z = -260 - 40 * share + 26 * math.sin(share * 2 * math.pi)
		local low, high = Instance.new("Attachment"), Instance.new("Attachment")
		low.Name = string.format("Low_%02d", index)
		low.Position = Vector3.new(x, 70, z)
		low.Parent = carrier
		high.Name = string.format("High_%02d", index)
		high.Position = Vector3.new(x + 8 * math.sin(index * 1.3), 200, z)
		high.Parent = carrier
		local beam = Instance.new("Beam")
		beam.Name = string.format("Curtain_%02d", index)
		beam.Attachment0 = low
		beam.Attachment1 = high
		beam.Width0 = 36 -- a little wider than their distance, no gaps
		beam.Width1 = 36
		beam.FaceCamera = true
		beam.LightEmission = 1
		beam.LightInfluence = 0
		beam.Segments = 16
		beam.Color = ColorSequence.new(rgb(110, 255, 200):Lerp(rgb(190, 130, 255), share))
		beam.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.3, 0.55),
			NumberSequenceKeypoint.new(1, 1),
		})
		beam.Enabled = false
		beam.Parent = carrier
	end
end

-- Kit's drifting bubbles as glowing spores: they rise slowly without any new client code.
local function spores(context: Context, parent: Instance, list: { Kit.Bubble }, low: number, high: number, color: Color3)
	Kit.bubbles(context, parent, list, low, high, color)
	local folder = parent:FindFirstChild("Bubbles")
	assert(folder, "Kit.bubbles made no folder")
	folder.Name = "Spores"
	for _, part in folder:GetChildren() do
		if part:IsA("BasePart") then
			part.Material = Enum.Material.Neon
			part.Transparency = 0.2
		end
	end
end

local CAVE_SPORES: { Kit.Bubble } = {
	{ x = -90, y = 3, z = 4, diameter = 0.7 },
	{ x = -94, y = 9, z = -12, diameter = 0.5 },
	{ x = -84, y = 6, z = -24, diameter = 0.8 },
	{ x = -70, y = 11, z = -21, diameter = 0.5 },
	{ x = -66, y = 5, z = 3, diameter = 0.6 },
	{ x = -89, y = 12, z = -3, diameter = 0.45 },
	{ x = -76, y = 8, z = 9, diameter = 0.7 },
}
local HEART_SPORES: { Kit.Bubble } = {
	{ x = -26, y = 8, z = -50, diameter = 0.8 },
	{ x = 10, y = 16, z = -48, diameter = 0.6 },
	{ x = -14, y = 24, z = -42, diameter = 0.7 },
	{ x = 4, y = 30, z = -44, diameter = 0.5 },
	{ x = -34, y = 20, z = -62, diameter = 0.6 },
	{ x = 18, y = 11, z = -62, diameter = 0.8 },
	{ x = -5, y = 12, z = -40, diameter = 0.5 },
}

local AMBIENT_ZONES: { Kit.AmbientZone } = {
	{ id = "hollow_air", x = 0, y = 10, z = 0, radius = 160 },
	{ id = "heart_beat", x = -8, y = 20, z = -64, radius = 70 },
	{ id = "garden_chimes", x = 36, y = 2, z = 4, radius = 20 },
	{ id = "cave_drops", x = -78, y = 5, z = -8, radius = 35 },
	{ id = "wall_tinkle", x = 92, y = 8, z = 0, radius = 30 },
	{ id = "wall_tinkle", x = -84, y = 8, z = 62, radius = 30 },
}

-- Discs under the fixed things. Kit paints all of them in the green of the meadow.
local function groundContacts(context: Context)
	for _, item in { { KIOSK.x, KIOSK.z, 16.1 }, { BOOK.x, BOOK.z, 6.9 } } do
		Kit.contact(context, item[1], item[2], item[3])
	end
	for _, spot in { GARDEN, CAVE } do
		Kit.contact(context, spot.sign.x, spot.sign.z, 3.4)
	end
	for _, disc in context.contacts:GetChildren() do
		if disc:IsA("BasePart") then
			disc.Color = CONTACT
		end
	end
end

-- On Glimmer it is always night, so the lamps are always on; the deep phase only makes them brighter.
local function lightLamps(folder: Folder)
	for _, lamp in folder:GetDescendants() do
		if lamp:IsA("BasePart") and lamp.Name == "Lamp" then
			lamp.Material = Enum.Material.Neon
			lamp.CastShadow = false
		end
	end
end

local function report(stats: Kit.Stats)
	print(
		string.format(
			"[%s] instances %d, parts %d (unions %d), lights %d, beams %d, triangles about %d, warnings %d",
			SITE_ID,
			stats.instances,
			stats.parts,
			stats.unions,
			stats.lights,
			stats.effects,
			math.round(stats.triangles),
			#stats.warnings
		)
	)
end

local Site = {}

function Site.build(options: Options): Kit.Stats
	local full = options.stage == "full"
	local context: Context = Kit.begin(SITE_ID, ORIGIN)
	local rules = newRules()
	-- Every step has its own random numbers, so that a change in one never moves the pieces of another.
	local function random(step: number): Random
		return Random.new(SEED * 100 + step)
	end

	drawShapes()
	Kit.terrain(context, TERRAIN)
	buildBackdrop(context, full)

	local geometry: Folder = Kit.folder(context.container, "Geometry")
	local border: Folder = Kit.folder(geometry, "Border")
	Kit.borderWalls(context, border, BORDER)
	buildSpawn(context, Kit.folder(geometry, "Floors"))
	local pathFolder: Folder = Kit.folder(geometry, "Paths")
	buildRamp(context, pathFolder)
	Kit.paths(context, pathFolder, PATHS, TERRAIN.slots.path, PATH_EDGE, random(0))
	buildPadAndRocket(context, options.rocketLevel or 2)
	Kit.kiosk(context, context.container, Kit.stand(context, "Kiosk", KIOSK.x, KIOSK.y, KIOSK.z, KIOSK.yaw))
	Kit.indexBoard(context.container, Kit.stand(context, "IndexBoard", BOOK.x, BOOK.y, BOOK.z, BOOK.yaw))
	task.wait()
	buildHeart(context)

	local spots: Folder = Kit.folder(context.container, "Spots")
	local _, gardenHabitat = Kit.spot(context, spots, GARDEN)
	local caveSpot, caveHabitat = Kit.spot(context, spots, CAVE)
	local beacon = caveSpot:FindFirstChild("Beacon")
	assert(beacon and beacon:IsA("BasePart"), "Kit.spot made no beacon")
	local bx, bz = inCave(MOUTH, BEACON_DISTANCE)
	local beaconGround: Vector3 = Kit.ground(context, bx, bz)
	beacon.CFrame = CFrame.new(beaconGround + Vector3.new(0, 4, 0)) -- 4 = LIGHT_HEIGHT in Kit

	local floor: Vector3 = Kit.ground(context, CAVE.x, CAVE.z)
	local cave: Model = Kit.model(geometry, "Cave")
	buildCaveShell(cave, floor)
	Kit.ambientZones(context, AMBIENT_ZONES)
	task.wait()

	if full then
		groundContacts(context)
		buildDrawing(cave, floor)
		decorateGarden(context, gardenHabitat, rules, random(1))
		lightMushrooms(gardenHabitat)
		decorateCave(context, caveHabitat, floor, random(2))
		lightMushrooms(caveHabitat)
		buildHideout(context, geometry, random(3))
		Kit.pathLamps(context, pathFolder, LAMPS, LAMP, rules, random(4))
		table.insert(rules.circles, { x = 0, z = 0, radius = 30 }) -- the open middle; only the lamps stand there
		lightLamps(pathFolder)

		local props: Folder = Kit.folder(geometry, "Props")
		decorateCaveOutside(context, props, floor, rules, random(5))
		buildCliff(context, props, rules, random(6))
		buildRampCrystals(context, props, rules, random(7))
		for index, heap in HEAPS do
			buildHeap(context, props, heap, rules, random(20 + index))
		end
		for index, group in GROUPS do
			Kit.scatter(context, props, group, rules, random(40 + index))
		end
		lightMushrooms(props)
		groupLight(context, props, "MushroomLightNorthWest", -46, -52)
		groupLight(context, props, "MushroomLightEast", 78, 26)
		for index, edge in EDGES do
			buildEdge(context, border, edge, rules, random(60 + index))
		end
		spores(context, caveHabitat, CAVE_SPORES, 1, 14, TURQUOISE_GLOW)
		spores(context, props, HEART_SPORES, 5, 34, rgb(176, 140, 236))
		buildAurora(context)
	end
	for _, master in masters do
		master:Destroy()
	end
	table.clear(masters)
	local stats: Kit.Stats = Kit.stats(context)
	report(stats)
	return stats
end

return Site
