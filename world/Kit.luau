--!strict
-- Shared building pieces for all landing sites. Edit mode only: a site module (pompom_meadow, ...) calls
-- these functions with its own numbers. Measurements: docs/welt/README.md.
--
-- WHAT THE CLIENT MOVES (src/client/Controllers/AmbientController.luau). Nothing here is animated by the server.
--   Tag SP_Sway           Model or part, also a union. Attribute Sway = "plant" (swings around its pivot) or "float"
--                         (bobs on water). Attribute Turn = true: the plant turns towards the player.
--   Tag SP_Glow           BasePart that becomes Neon at night and during weather. Attribute NightColor (Color3).
--   Tag SP_LandmarkMove   BasePart of the landmark that breathes. Model attributes on Landmark:
--                         BreathHeight (studs above the pivot), BreathAmount (0.02 = 2 %), BreathSeconds.
--   Tag SP_BubbleVent     BasePart, bubbles rise from its top.
--   Tag SP_DriftBubble    Large glass bubble that rises slowly from DriftLow to DriftHigh (attributes, world height)
--                         and starts again at the bottom.
--   Tag SP_Backdrop       Model Backdrop; LightingController hides it while another site is shown.
--   Kiosk/Pip             Model. Parts with the attribute PipHead = true turn to the player together,
--                         EyeLeft and EyeRight blink. The pivot is on the ground, front is -Z.
--   Spots/<id>/Ring       RingDash_01 .. in running order.
--   Spots/<id>/Beacon     Beams "Column_01" .. "Column_03", nested; BillboardGui "Symbol" and "NameTag" (hidden while
--                         the player stands in the ring); PointLight "SpotLight".
--   AmbientZones/*        invisible parts with the attributes AmbientId and Radius, for looping sounds.
--   Rocket/Visual         the look of one rocket level (attribute RocketLevel); Hitbox and PromptPart stay.
--   IndexBoard/PageRight/PageGui/Progress and PageLeft/PageGui/Grid   text the UI may fill per player.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")
local MaterialService = game:GetService("MaterialService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local PaintIds = require(ReplicatedStorage.StarPals.Shared.Config.PaintIds)

local rgb = Color3.fromRGB

export type ShapeName = "Block" | "Ball" | "Wedge" | "Egg" | "Upright" | "Front" | "Side"
export type Look = {
	material: Enum.Material?,
	transparency: number?,
	reflectance: number?,
	collide: boolean?, -- also answers raycasts; decor does neither
}
export type Palette = { [string]: Color3 }
export type BorderPoint = { x: number, z: number, kind: string, top: number } -- the side runs to the next point
export type Path = { name: string, width: number, points: { Vector2 } }
export type Shape =
	{ kind: "mound", x: number, z: number, rx: number, rz: number, height: number }
	| { kind: "plateau", x: number, z: number, rx: number, rz: number, top: number, edge: number }
	| { kind: "ramp", x1: number, z1: number, y1: number, x2: number, z2: number, y2: number, width: number }
export type TerrainLook = { slot: number, material: Enum.Material, variant: string, studsPerTile: number, color: Color3 }
export type TerrainSpec = {
	base: number,
	discY: number,
	seed: number,
	shapes: { Shape },
	border: { BorderPoint },
	-- slot 23..63 of the terrain, never shared between sites. The path look is for Kit.paths, see there.
	slots: { ground: TerrainLook, path: TerrainLook, slope: TerrainLook },
}
export type Context = {
	origin: Vector3,
	container: Folder,
	warnings: { string },
	rayParams: RaycastParams,
	pending: number, -- instances created since the last task.wait()
}
export type SpotSpec = {
	id: string,
	name: string,
	x: number,
	y: number, -- expected ground height
	z: number,
	radius: number,
	anchorY: number,
	anchorYaw: number,
	sign: { x: number, y: number, z: number, yaw: number },
	accent: Color3,
}
export type Circle = { x: number, z: number, radius: number }
export type Rules = {
	border: { BorderPoint },
	paths: { Path },
	circles: { Circle }, -- pad, kiosk, book, signs: already with their margin
	spots: { SpotSpec },
	placed: { Circle }, -- grows while decorating
}
export type Group = {
	name: string,
	template: string,
	alternate: string?, -- template of every third piece, starting with the second
	x: number,
	z: number,
	radius: number,
	count: number,
	scaleMin: number,
	scaleMax: number,
	scales: { number }?, -- exact sizes, largest first, instead of the range
	palettes: { Palette }, -- one is picked per piece, in turn
	clumps: number?, -- default 1: one group with the largest piece in the middle
	spotId: string?, -- belongs to this catch spot and may stand inside its ring
	keepOpen: { from: number, to: number }?, -- compass degrees around the centre that stay empty
	maxDistance: number?, -- from the centre, default = radius
}
export type Stats = {
	instances: number,
	parts: number,
	meshes: number,
	lights: number,
	effects: number,
	unions: number,
	unionTriangles: number, -- measured, the other shapes are estimates
	triangles: number,
	trianglesByShape: { [string]: number },
	warnings: { string },
}

local Kit = {}

Kit.GOLD = rgb(255, 214, 90) -- only for things the player can use
Kit.INK = rgb(74, 62, 112)
Kit.CREAM = rgb(255, 246, 232)
Kit.PAPER = rgb(255, 250, 240)
Kit.WHITE = rgb(255, 255, 255)
Kit.MINT = rgb(122, 226, 196)

local GOLD, INK, CREAM, PAPER, WHITE, MINT = Kit.GOLD, Kit.INK, Kit.CREAM, Kit.PAPER, Kit.WHITE, Kit.MINT

local FONT = Font.new("rbxasset://fonts/families/FredokaOne.json")
local PIXELS_PER_STUD = 40
local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- a Roblox cylinder lies on X
local FRONT = CFrame.Angles(0, math.rad(90), 0)
local SMOOTH = Enum.Material.SmoothPlastic
local NEON = Enum.Material.Neon
local INSTANCES_PER_STEP = 600

-- Small helpers --------------------------------------------------------------

local function smoothstep(a: number, b: number, x: number): number
	local t = math.clamp((x - a) / (b - a), 0, 1)
	return t * t * (3 - 2 * t)
end

function Kit.mix(from: Color3, to: Color3, amount: number): Color3
	return from:Lerp(to, amount)
end

-- Position in local studs plus a yaw in degrees; front is -Z.
function Kit.at(position: Vector3, yaw: number?): CFrame
	return CFrame.new(position) * CFrame.Angles(0, math.rad(yaw or 0), 0)
end

-- A frame whose Y axis is `up`.
function Kit.alignUp(position: Vector3, up: Vector3, yawRadians: number): CFrame
	local look = CFrame.Angles(0, yawRadians, 0).LookVector
	return CFrame.fromMatrix(position, look:Cross(up).Unit, up.Unit)
end

-- Point on an ellipsoid in the given direction, Y axis pointing out of the surface.
function Kit.onEgg(center: Vector3, radii: Vector3, direction: Vector3): CFrame
	local scaled = direction / radii
	local offset = direction / scaled.Magnitude
	return Kit.alignUp(center + offset, offset / (radii * radii), 0)
end

function Kit.folder(parent: Instance, name: string): Folder
	local folder = Instance.new("Folder")
	folder.Name = name
	folder.Parent = parent
	return folder
end

function Kit.model(parent: Instance, name: string): Model
	local model = Instance.new("Model")
	model.Name = name
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model.Parent = parent
	return model
end

-- Gives the model a pivot that is independent of where its primary part sits.
function Kit.setPivot(model: Model, primary: BasePart, pivot: CFrame)
	primary.PivotOffset = primary.CFrame:ToObjectSpace(pivot)
	model.PrimaryPart = primary
end

local function styled(part: BasePart, name: string, size: Vector3, cframe: CFrame, color: Color3, look: Look): Part
	local solid = look.collide == true
	local material = look.material or SMOOTH
	local transparency = look.transparency or 0
	local longest = math.max(size.X, size.Y, size.Z)
	local thinnest = math.min(size.X, size.Y, size.Z)
	part.Name = name
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = material
	part.Transparency = transparency
	part.Reflectance = look.reflectance or 0
	part.Anchored = true
	part.CanCollide = solid
	part.CanQuery = solid
	part.CanTouch = false
	part.CastShadow = longest >= 3 and thinnest >= 0.8 and transparency < 0.5 and material ~= NEON
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	return part
end

-- Turns `part` into the shape and returns the size and frame Roblox needs for it.
local function form(part: Part, shape: ShapeName, size: Vector3, cframe: CFrame): (Vector3, CFrame)
	if shape == "Ball" then
		part.Shape = Enum.PartType.Ball
	elseif shape == "Wedge" then
		part.Shape = Enum.PartType.Wedge
	elseif shape == "Upright" then
		part.Shape = Enum.PartType.Cylinder
		return Vector3.new(size.Y, size.X, size.Z), cframe * UPRIGHT
	elseif shape == "Front" then
		part.Shape = Enum.PartType.Cylinder
		return Vector3.new(size.Z, size.Y, size.X), cframe * FRONT
	elseif shape == "Side" then
		part.Shape = Enum.PartType.Cylinder
	elseif shape == "Egg" then
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = part
	end
	return size, cframe
end

-- `size` is always given as seen: Upright = (diameter, height, diameter), Front = (diameter, diameter, depth),
-- Side = (length, diameter, diameter).
function Kit.part(
	parent: Instance,
	name: string,
	shape: ShapeName,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	look: Look?
): Part
	local part = Instance.new("Part")
	local realSize, realFrame = form(part, shape, size, cframe)
	styled(part, name, realSize, realFrame, color, look or {})
	part.Parent = parent
	return part
end

-- Carved shapes ----------------------------------------------------------------
-- One union replaces several parts. Every shape is made once per build and then cloned with its own size and
-- colour, so all copies share one mesh. Eggs cannot be carved, their SpecialMesh is ignored.

type Operation = "union" | "subtract" | "intersect"
type Carving = {
	smooth: number, -- edges flatter than this many degrees are shaded round
	build: () -> BasePart,
}

local CARVINGS: { [string]: Carving } = {}
local masters: { [string]: PartOperation } = {}

local function raw(shape: ShapeName, size: Vector3, cframe: CFrame): Part
	local part = Instance.new("Part")
	part.Anchored = true
	part.Size, part.CFrame = form(part, shape, size, cframe)
	return part
end

local function rawBall(diameter: number, x: number, y: number, z: number): Part
	return raw("Ball", Vector3.one * diameter, CFrame.new(x, y, z))
end

-- Uses up `parts`. The first one gives the result its axes, so it must not be turned by anything but right angles.
-- `precise` keeps all triangles at any distance.
local function combine(operation: Operation, parts: { BasePart }, precise: boolean?): BasePart
	local options = {
		CollisionFidelity = Enum.CollisionFidelity.Box,
		RenderFidelity = if precise then Enum.RenderFidelity.Precise else Enum.RenderFidelity.Automatic,
		SplitApart = false,
	}
	-- With the first part at the origin, world space and the space of that part are the same. So it does not
	-- matter which of the two the result comes back in.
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
	if CARVINGS[key] == nil then
		CARVINGS[key] = { smooth = smooth, build = build }
	end
	return key
end

local function master(key: string): PartOperation
	local known = masters[key]
	if known then
		return known
	end
	local carving = CARVINGS[key]
	assert(carving, `unknown carved shape {key}`)
	local made = carving.build() :: PartOperation
	made.UsePartColor = true
	made.SmoothingAngle = carving.smooth
	masters[key] = made
	return made
end

-- Copy of a carved shape. `scale` stretches it along the axes it was drawn in; 1, 1, 1 is the original.
function Kit.carved(
	parent: Instance,
	name: string,
	key: string,
	scale: Vector3,
	at: CFrame,
	color: Color3,
	look: Look?
): PartOperation
	local original = master(key)
	local part = original:Clone()
	local turned = original.CFrame.Rotation
	-- The first part may lie on its side (cylinders do), then the axes of the size are swapped too.
	local size = original.Size * turned:VectorToObjectSpace(scale):Abs()
	styled(part, name, size, at * CFrame.new(original.CFrame.Position * scale) * turned, color, look or {})
	part.Parent = parent
	return part
end

-- Board with rounded corners, front is -Z.
function Kit.board(width: number, height: number, depth: number, radius: number): string
	return define(`Board {width} {height} {depth} {radius}`, 60, function(): BasePart
		local parts: { BasePart } = {
			raw("Block", Vector3.new(width - 2 * radius, height, depth), CFrame.identity),
			raw("Block", Vector3.new(width, height - 2 * radius, depth), CFrame.identity),
		}
		for _, x in { -1, 1 } do
			for _, y in { -1, 1 } do
				local corner = CFrame.new(x * (width / 2 - radius), y * (height / 2 - radius), 0)
				table.insert(parts, raw("Front", Vector3.new(2 * radius, 2 * radius, depth), corner))
			end
		end
		return combine("union", parts)
	end)
end

-- Lying ring. With `from` or `to` only the piece between these two z values stays.
function Kit.ring(outer: number, inner: number, height: number, from: number?, to: number?, precise: boolean?): string
	local key = `Ring {outer} {inner} {height} {from or "-"} {to or "-"}`
	return define(key, 60, function(): BasePart
		local parts: { BasePart } = {
			raw("Upright", Vector3.new(outer, height, outer), CFrame.identity),
			raw("Upright", Vector3.new(inner, height * 2, inner), CFrame.identity),
		}
		local half = Vector3.new(outer * 2, height * 2, outer)
		if from then
			table.insert(parts, raw("Block", half, CFrame.new(0, 0, from - outer / 2)))
		end
		if to then
			table.insert(parts, raw("Block", half, CFrame.new(0, 0, to + outer / 2)))
		end
		return combine("subtract", parts, precise)
	end)
end

local LEAF_HEIGHT = 1.88

-- Pointed leaf, 0.8 wide, centre in its middle.
local function rawLeaf(at: CFrame): BasePart
	local disc = Vector3.new(2.6, 2.6, 0.4)
	local leaf = combine("intersect", { raw("Front", disc, CFrame.new(-0.9, 0, 0)), raw("Front", disc, CFrame.new(0.9, 0, 0)) })
	leaf.CFrame = at * leaf.CFrame
	return leaf
end

define("Leaf", 60, function(): BasePart
	return rawLeaf(CFrame.identity)
end)

local function onCircle(radius: number, degrees: number): CFrame
	local angle = math.rad(degrees)
	return CFrame.new(-radius * math.sin(angle), 0, -radius * math.cos(angle))
end

-- One upright leaf and two that lean out, a third of them below the ground.
define("Tuft", 60, function(): BasePart
	local parts = { rawLeaf(CFrame.new(0, LEAF_HEIGHT / 6, 0)) }
	for _, side in { -1, 1 } do
		local lean = CFrame.Angles(0, math.rad(50 * side), 0) * CFrame.Angles(0, 0, math.rad(-32 * side))
		table.insert(parts, rawLeaf(CFrame.new(0, -LEAF_HEIGHT / 3, 0) * lean * CFrame.new(0, LEAF_HEIGHT / 2, 0)))
	end
	return combine("union", parts)
end)

-- Flower heads lie flat, looking up. Balls look best but cost ten times as much, so only giant flowers have them.
define("FlowerHead", 80, function(): BasePart
	local parts: { BasePart } = {}
	for index = 1, 5 do
		table.insert(parts, raw("Upright", Vector3.new(1.25, 0.35, 1.25), onCircle(0.82, index * 72)))
	end
	return combine("union", parts)
end)
define("GiantFlowerHead", 40, function(): BasePart
	local parts: { BasePart } = {}
	for index = 1, 5 do
		table.insert(parts, raw("Ball", Vector3.one * 1.5, onCircle(0.85, index * 72)))
	end
	return combine("union", parts)
end)

define("BushBody", 40, function(): BasePart
	return combine("union", { rawBall(4, 0, 0.9, 0), rawBall(3, 1.9, 0.5, 0.6), rawBall(2.6, -1.6, 0.45, -0.5) })
end)
define("TreeTrunk", 60, function(): BasePart
	return combine("union", { rawBall(2.8, 0, 0.2, 0), raw("Upright", Vector3.new(2, 7, 2), CFrame.new(0, 2.5, 0)) })
end)
define("TreeSkirt", 40, function(): BasePart
	return combine("union", { rawBall(5, 2.6, 7.6, 0.5), rawBall(4.4, -2.4, 8, -0.6) })
end)

define("Capsule", 40, function(): BasePart -- 1.7 long
	local middle = raw("Side", Vector3.new(0.9, 0.8, 0.8), CFrame.identity)
	return combine("union", { middle, rawBall(0.8, -0.45, 0, 0), rawBall(0.8, 0.45, 0, 0) })
end)

-- Radius 1, flat side down at y 0. Stretch it into any dome.
define("HalfBall", 40, function(): BasePart
	return combine("subtract", { rawBall(2, 0, 0, 0), raw("Block", Vector3.new(3, 2, 3), CFrame.new(0, -1, 0)) })
end)

-- Twelve round flaps in a circle, the edge of a round roof 14 wide.
define("Scallops", 60, function(): BasePart
	local parts: { BasePart } = {}
	for index = 1, 12 do
		table.insert(parts, raw("Upright", Vector3.new(3.4, 1, 3.4), onCircle(5.2, index * 30)))
	end
	return combine("union", parts)
end)

-- Invisible carrier for prompts, lights, attachments and zones.
function Kit.carrier(parent: Instance, name: string, cframe: CFrame, size: Vector3?): Part
	return Kit.part(parent, name, "Block", size or Vector3.one, cframe, WHITE, { transparency = 1 })
end

function Kit.light(parent: Instance, name: string, range: number, brightness: number, color: Color3): PointLight
	local light = Instance.new("PointLight")
	light.Name = name
	light.Range = range
	light.Brightness = brightness
	light.Color = color
	light.Shadows = false
	light.Parent = parent
	return light
end

function Kit.glowsAtNight(part: BasePart, color: Color3)
	part:SetAttribute("NightColor", color)
	CollectionService:AddTag(part, "SP_Glow")
end

type PromptSpec = {
	name: string,
	action: string,
	object: string,
	distance: number,
	key: Enum.KeyCode?,
	gamepad: Enum.KeyCode?,
}

function Kit.prompt(parent: Instance, spec: PromptSpec): ProximityPrompt
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = spec.name
	prompt.ActionText = spec.action
	prompt.ObjectText = spec.object
	prompt.MaxActivationDistance = spec.distance
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = 0
	prompt.KeyboardKeyCode = spec.key or Enum.KeyCode.E
	prompt.GamepadKeyCode = spec.gamepad or Enum.KeyCode.ButtonX
	prompt.Parent = parent
	return prompt
end

local function textLabel(name: string, text: string, color: Color3): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.FontFace = FONT
	label.TextScaled = true -- world-space text; the rule against it is about ScreenGuis
	label.TextColor3 = color
	label.Text = text
	return label
end

-- Text on the front (-Z) of a block. Returns the gui so that callers can add more labels.
function Kit.sign(part: BasePart, guiName: string, labelName: string, text: string, color: Color3): SurfaceGui
	local gui = Instance.new("SurfaceGui")
	gui.Name = guiName
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = PIXELS_PER_STUD
	gui.LightInfluence = 0.4
	gui.MaxDistance = 200
	local label = textLabel(labelName, text, color)
	label.Position = UDim2.fromScale(0.06, 0.1)
	label.Size = UDim2.fromScale(0.88, 0.8)
	label.Parent = gui
	gui.Parent = part
	return gui
end

-- Same, but on its own invisible block just in front of a carved board.
local function textBlock(parent: Instance, name: string, width: number, height: number, cframe: CFrame): Part
	return Kit.carrier(parent, name, cframe, Vector3.new(width, height, 0.05))
end

-- Context --------------------------------------------------------------------

-- Creates Workspace.World.<siteId> from scratch. Only the previous build of the same site goes away.
function Kit.begin(siteId: string, origin: Vector3): Context
	local world = Workspace:FindFirstChild("World")
	if world == nil then
		world = Kit.folder(Workspace, "World")
	end
	local previous = (world :: Instance):FindFirstChild(siteId)
	if previous then
		previous:Destroy()
	end
	local container = Kit.folder(world :: Instance, siteId)
	container:SetAttribute("SiteId", siteId)
	for _, old in masters do
		old:Destroy()
	end
	table.clear(masters)

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.IgnoreWater = true
	params.FilterDescendantsInstances = { Workspace.Terrain }
	return { origin = origin, container = container, warnings = {}, rayParams = params, pending = 0 }
end

function Kit.warn(context: Context, message: string)
	table.insert(context.warnings, message)
end

-- Call after creating `count` instances; gives Studio a frame now and then.
function Kit.breathe(context: Context, count: number)
	context.pending += count
	if context.pending >= INSTANCES_PER_STEP then
		context.pending = 0
		task.wait()
	end
end

-- From now on props may stand on this part.
function Kit.markGround(context: Context, part: BasePart)
	CollectionService:AddTag(part, "SP_Ground")
	context.rayParams:AddToFilter(part)
end

-- Ground below local (x, z): world position and surface normal.
function Kit.ground(context: Context, x: number, z: number): (Vector3, Vector3)
	local from = context.origin + Vector3.new(x, 120, z)
	local hit = Workspace:Raycast(from, Vector3.new(0, -260, 0), context.rayParams)
	if hit == nil then
		Kit.warn(context, `no ground at {math.round(x)}, {math.round(z)}`)
		return context.origin + Vector3.new(x, 0, z), Vector3.yAxis
	end
	return hit.Position, hit.Normal
end

-- Pivot frame on the ground for a thing from a blueprint table; compares with the height written there.
function Kit.stand(context: Context, label: string, x: number, expectedY: number, z: number, yaw: number): CFrame
	local position = Kit.ground(context, x, z)
	local height = position.Y - context.origin.Y
	if math.abs(height - expectedY) > 1 then
		Kit.warn(context, string.format("%s: ground is %.1f, the blueprint says %.1f", label, height, expectedY))
	end
	return Kit.at(position, yaw)
end

-- Plane geometry -------------------------------------------------------------

local function segmentDistance(x: number, z: number, x1: number, z1: number, x2: number, z2: number): (number, number)
	local dx, dz = x2 - x1, z2 - z1
	local t = math.clamp(((x - x1) * dx + (z - z1) * dz) / (dx * dx + dz * dz), 0, 1)
	local ex, ez = x - (x1 + dx * t), z - (z1 + dz * t)
	return math.sqrt(ex * ex + ez * ez), t
end

local function insideBorder(border: { BorderPoint }, x: number, z: number): boolean
	local inside = false
	local previous = border[#border]
	for _, point in border do
		if (point.z > z) ~= (previous.z > z) then
			if x < (previous.x - point.x) * (z - point.z) / (previous.z - point.z) + point.x then
				inside = not inside
			end
		end
		previous = point
	end
	return inside
end

-- Distance to the border line, negative inside.
function Kit.borderDistance(border: { BorderPoint }, x: number, z: number): number
	local nearest = math.huge
	for index, point in border do
		local after = border[index % #border + 1]
		nearest = math.min(nearest, (segmentDistance(x, z, point.x, point.z, after.x, after.z)))
	end
	return if insideBorder(border, x, z) then -nearest else nearest
end

local function pathDistance(path: Path, x: number, z: number): number
	local nearest = math.huge
	for index = 1, #path.points - 1 do
		local a, b = path.points[index], path.points[index + 1]
		nearest = math.min(nearest, (segmentDistance(x, z, a.X, a.Y, b.X, b.Y)))
	end
	return nearest
end

-- Terrain --------------------------------------------------------------------

local VOXEL = 4
local HALF_WIDTH = 160
local TOP = 48
local STRIPE = 8 -- voxels
local SURFACE_OFFSET = 2 -- studs the rendered surface lies above the written occupancy; measured in Studio, same for every height

-- Height of the blueprint and distance outside the border (0 inside).
function Kit.heightAt(spec: TerrainSpec, x: number, z: number): (number, number)
	local height = spec.base
	for _, shape in spec.shapes do
		if shape.kind == "mound" then
			local d = math.sqrt(((x - shape.x) / shape.rx) ^ 2 + ((z - shape.z) / shape.rz) ^ 2)
			height += shape.height * (1 - smoothstep(0, 1, d))
		elseif shape.kind == "plateau" then
			local d = math.sqrt(((x - shape.x) / shape.rx) ^ 2 + ((z - shape.z) / shape.rz) ^ 2)
			local inside = 1 - smoothstep(0, shape.edge, (d - 1) * math.min(shape.rx, shape.rz))
			height += (shape.top - height) * inside
		else
			local side, t = segmentDistance(x, z, shape.x1, shape.z1, shape.x2, shape.z2)
			local target = shape.y1 + (shape.y2 - shape.y1) * t
			height += (target - height) * (1 - smoothstep(shape.width / 2, shape.width / 2 + 4, side))
		end
	end
	if insideBorder(spec.border, x, z) then
		return height, 0
	end
	local outside = math.huge
	local sum, weights = 0, 0
	for index, point in spec.border do
		local after = spec.border[index % #spec.border + 1]
		local distance = segmentDistance(x, z, point.x, point.z, after.x, after.z)
		local weight = 1 / (distance + 2) ^ 4
		sum += point.top * weight
		weights += weight
		outside = math.min(outside, distance)
	end
	height += sum / weights * smoothstep(0, 20, outside)
	height += math.noise(x / 22, z / 22, spec.seed) * 4 * smoothstep(6, 16, outside)
	height += (spec.discY - 4 - height) * smoothstep(26, 46, outside)
	return height, outside
end

type VoxelGrid = { { { any } } }

local function newGrid(sizeX: number, sizeY: number): VoxelGrid
	local grid: VoxelGrid = table.create(sizeX)
	for i = 1, sizeX do
		grid[i] = table.create(sizeY)
		for j = 1, sizeY do
			grid[i][j] = {}
		end
	end
	return grid
end

local function surfaceMaterial(spec: TerrainSpec, x: number, z: number, height: number): number
	local alongX = math.abs((Kit.heightAt(spec, x + 2, z)) - height)
	local alongZ = math.abs((Kit.heightAt(spec, x, z + 2)) - height)
	if math.max(alongX, alongZ) / 2 > 1.7 then -- hills reach about 1.2 plus noise, the cloud edge 2.5
		return spec.slots.slope.slot
	end
	return spec.slots.ground.slot
end

-- Overwrites the whole terrain box of the site (x, z -160..160), so nothing has to be cleared before.
function Kit.terrain(context: Context, spec: TerrainSpec)
	local terrain = Workspace.Terrain
	terrain.Decoration = false -- grass blades would hide rings, flowers and small aliens
	-- Every site owns its slots, so one site can never recolour another. The variants carry the painted
	-- textures (Config/PaintIds, private images); without them the plain material shows in the same tint.
	for _, look in spec.slots do
		local variant = MaterialService:FindFirstChild(look.variant)
		if variant == nil then
			local new = Instance.new("MaterialVariant")
			new.Name = look.variant
			new.Parent = MaterialService
			variant = new
		end
		(variant :: MaterialVariant).BaseMaterial = look.material;
		(variant :: MaterialVariant).StudsPerTile = look.studsPerTile
		local image = PaintIds.textures[look.variant];
		(variant :: any).ColorMapContent = if image then Content.fromUri(image) else Content.none
		terrain:SetMaterialSlot(look.slot, look.material, look.variant, look.color)
	end
	local bottom = math.floor((spec.discY - 8) / VOXEL) * VOXEL
	local sizeX, sizeY = HALF_WIDTH * 2 // VOXEL, (TOP - bottom) // VOXEL

	for stripe = 0, HALF_WIDTH * 2 // (VOXEL * STRIPE) - 1 do
		local fromZ = -HALF_WIDTH + stripe * STRIPE * VOXEL
		local materials, occupancy = newGrid(sizeX, sizeY), newGrid(sizeX, sizeY)
		for i = 1, sizeX do
			local x = -HALF_WIDTH + (i - 0.5) * VOXEL
			for k = 1, STRIPE do
				local z = fromZ + (k - 0.5) * VOXEL
				local height = Kit.heightAt(spec, x, z)
				local surface = surfaceMaterial(spec, x, z, height)
				local raw = height - SURFACE_OFFSET
				for j = 1, sizeY do
					local low = bottom + (j - 1) * VOXEL
					local fill = math.clamp((raw - low) / VOXEL, 0, 1)
					occupancy[i][j][k] = fill
					materials[i][j][k] = if fill <= 0
						then 0
						elseif low + VOXEL < raw - 6 then spec.slots.slope.slot
						else surface
				end
			end
		end
		local corner = context.origin + Vector3.new(-HALF_WIDTH, bottom, fromZ)
		local region = Region3.new(corner, corner + Vector3.new(sizeX, sizeY, STRIPE) * VOXEL)
		terrain:WriteVoxelChannels(region, VOXEL, { SolidMaterialIndex = materials, SolidOccupancy = occupancy })
		task.wait()
	end
end

-- Paths ------------------------------------------------------------------------

local PATH_STEP = 0.53 -- distance between two plates as a share of the path width; the rest is overlap
local PATH_RIM = 0.5
local PATH_LIFT = 0.12
local PATH_LAYERS = 7

-- How far the ground around the plate rises above its plane.
local function bulge(context: Context, frame: CFrame, radius: number): number
	local highest = 0
	for index = 1, 8 do
		local angle = index / 8 * 2 * math.pi
		local edge = frame * Vector3.new(math.sin(angle) * radius, 0, math.cos(angle) * radius)
		local position = Kit.ground(context, edge.X - context.origin.X, edge.Z - context.origin.Z)
		highest = math.max(highest, position.Y - edge.Y)
	end
	return highest
end

-- Overlapping round plates with a darker rim. Terrain can only change its material every 4 studs, which leaves a
-- zigzag along every path; the plates have the same soft scalloped edge at every graphics quality.
function Kit.paths(context: Context, parent: Instance, paths: { Path }, look: TerrainLook, rimColor: Color3, rng: Random)
	local number = 0
	local function plate(name: string, diameter: number, frame: CFrame, top: number, color: Color3): Part
		local size = Vector3.new(diameter, 1.2, diameter)
		local part = Kit.part(parent, name, "Upright", size, frame * CFrame.new(0, top - 0.6, 0), color)
		part.CastShadow = false
		return part
	end
	for _, path in paths do
		for index = 1, #path.points - 1 do
			local from, to = path.points[index], path.points[index + 1]
			local steps = math.max(math.round((to - from).Magnitude / (path.width * PATH_STEP)), 1)
			-- The next stretch begins with this end point, so only the last one adds it.
			for step = 0, if index == #path.points - 1 then steps else steps - 1 do
				number += 1
				local place = from:Lerp(to, step / steps)
				local position, normal = Kit.ground(context, place.X, place.Y)
				local frame = Kit.alignUp(position, normal, 0)
				local diameter = path.width * rng:NextNumber(0.98, 1.1)
				local lift = PATH_LIFT + math.min(bulge(context, frame, diameter / 2) * 0.8, 0.4)
				-- Neighbours lie at slightly different heights, otherwise their tops would flicker.
				local layer = number % PATH_LAYERS
				plate(string.format("PathRim_%02d", number), diameter + 2 * PATH_RIM, frame, lift - 0.08 + layer * 0.004, rimColor)
				local top = plate(string.format("PathPlate_%02d", number), diameter, frame, lift + layer * 0.012, look.color)
				top.Material = look.material
				top.MaterialVariant = look.variant
			end
		end
	end
	Kit.breathe(context, number * 2)
end

-- Border and backdrop --------------------------------------------------------

local WALL_HEIGHT = 90
local WALL_CENTER = 25

function Kit.borderWalls(context: Context, parent: Instance, border: { BorderPoint })
	for index, point in border do
		local after = border[index % #border + 1]
		local from = context.origin + Vector3.new(point.x, WALL_CENTER, point.z)
		local to = context.origin + Vector3.new(after.x, WALL_CENTER, after.z)
		local size = Vector3.new(2, WALL_HEIGHT, (to - from).Magnitude + 2)
		local frame = CFrame.lookAt((from + to) / 2, to)
		local wall = Kit.carrier(parent, string.format("BorderWall_%02d", index), frame, size)
		wall.CanCollide = true
	end
end

export type Silhouette = { x: number, y: number, z: number, diameter: number }
export type Cloud = { x: number, y: number, z: number } -- centre of a cluster

function Kit.backdropModel(context: Context): Model
	local model = Kit.model(context.container, "Backdrop")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	CollectionService:AddTag(model, "SP_Backdrop")
	return model
end

local function farPart(
	model: Model,
	name: string,
	shape: ShapeName,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	transparency: number?
): Part
	local part = Kit.part(model, name, shape, size, cframe, color, { transparency = transparency })
	part.CastShadow = false
	return part
end

local DISC_RADIUS = 900

-- Round clouds on the edge of the ground disc. The edge lies 3 degrees below the horizon; without them a strip of
-- bare sky shows there. Tops reach 1.3 to 1.7 degrees above the horizon, the gaps between them stay above it too.
function Kit.rimClouds(context: Context, model: Model, discY: number, colors: { Color3 })
	local count = 56
	for index = 1, count do
		local angle = index / count * 2 * math.pi
		local offset = Vector3.new(math.sin(angle), 0, math.cos(angle)) * (DISC_RADIUS - 20)
		local diameter = if index % 2 == 0 then 144 else 132
		local position = context.origin + offset + Vector3.new(0, discY, 0)
		local color = colors[index % #colors + 1]
		farPart(model, string.format("RimCloud_%02d", index), "Ball", Vector3.one * diameter, CFrame.new(position), color)
	end
end

function Kit.groundDisc(context: Context, model: Model, discY: number, color: Color3)
	local center = context.origin + Vector3.new(0, discY - 2, 0)
	local disc = farPart(model, "GroundDisc", "Upright", Vector3.new(2 * DISC_RADIUS, 4, 2 * DISC_RADIUS), CFrame.new(center), color)
	Kit.setPivot(model, disc, CFrame.new(context.origin))
end

-- Balls in the haze: the farther away, the closer to the colour of the air.
function Kit.silhouettes(context: Context, model: Model, list: { Silhouette }, color: Color3, haze: Color3)
	for index, item in list do
		local distance = math.sqrt(item.x * item.x + item.z * item.z)
		local amount = math.clamp(0.3 + (distance - 300) / 300 * 0.35, 0.3, 0.65)
		local position = context.origin + Vector3.new(item.x, item.y, item.z)
		local size = Vector3.one * item.diameter
		local name = string.format("Silhouette_%02d", index)
		farPart(model, name, "Ball", size, CFrame.new(position), Kit.mix(color, haze, amount))
	end
end

-- Three balls side by side, as seen from the middle of the site.
local CLOUD_PUFFS = {
	{ diameter = 70, along = 0, back = 0 },
	{ diameter = 50, along = 44, back = -6 },
	{ diameter = 40, along = -42, back = 4 },
}

function Kit.clouds(context: Context, model: Model, list: { Cloud }, colors: { Color3 })
	for index, item in list do
		local outward = Vector3.new(item.x, 0, item.z).Unit
		local along = outward:Cross(Vector3.yAxis) * (if index % 2 == 0 then -1 else 1)
		local center = context.origin + Vector3.new(item.x, item.y, item.z)
		for puffIndex, puff in CLOUD_PUFFS do
			local name = string.format("Cloud_%02d_%d", index, puffIndex)
			local position = center + along * puff.along + outward * puff.back
			local color = colors[(index + puffIndex) % #colors + 1]
			farPart(model, name, "Ball", Vector3.one * puff.diameter, CFrame.new(position), color)
		end
	end
end

export type PlanetLook = { ball: Color3, band: Color3, ring: Color3 }

-- `tilt` in degrees around Z; its sign decides whether the ring opens towards the player.
function Kit.ringPlanet(context: Context, model: Model, center: Vector3, diameter: number, tilt: number, look: PlanetLook)
	local frame = CFrame.new(context.origin + center) * CFrame.Angles(0, 0, math.rad(tilt))
	farPart(model, "PlanetBall", "Ball", Vector3.one * diameter, frame, look.ball)
	local radius = diameter / 2
	for index, height in { 0.26, -0.42 } do
		-- A band is only as wide as the ball is at its height.
		local inner = math.abs(height * radius) - 0.04 * diameter
		local width = 2 * math.sqrt(radius * radius - inner * inner) * 1.004
		local size = Vector3.new(width, 0.08 * diameter, width)
		farPart(model, `PlanetBand_0{index}`, "Upright", size, frame * CFrame.new(0, height * radius, 0), look.band)
	end
	local key = Kit.ring(1.95 * diameter, 1.4 * diameter, 3, nil, nil, true)
	Kit.carved(model, "PlanetRing", key, Vector3.one, frame, look.ring).CastShadow = false
end

-- Rocket ---------------------------------------------------------------------

local ROCKETS: { { main: Color3 } } = {
	{ main = rgb(255, 138, 128) }, -- 0 Pebble
	{ main = rgb(122, 226, 196) }, -- 1 Bubble
	{ main = rgb(120, 176, 255) }, -- 2 Comet
	{ main = rgb(176, 130, 255) }, -- 3 Aurora
}
local AURORA_GLOW = rgb(150, 255, 225)

-- Only the look of one level (0..3), pivot at the bottom centre. Also useful for a client that shows
-- every player their own rocket.
function Kit.rocketVisual(parent: Instance, at: CFrame, level: number): Model
	local design = ROCKETS[level + 1]
	assert(design, `unknown rocket level {level}`)
	local model = Kit.model(parent, "Visual")
	model:SetAttribute("RocketLevel", level)
	local main = design.main
	local tip = if level >= 3 then AURORA_GLOW else Kit.mix(main, WHITE, 0.4)
	local function add(name: string, shape: ShapeName, size: Vector3, offset: CFrame, color: Color3, look: Look?): Part
		return Kit.part(model, name, shape, size, at * offset, color, look)
	end

	local body = add("Body", "Egg", Vector3.new(6.4, 9.6, 6.4), CFrame.new(0, 7.4, 0), CREAM)
	add("Belt", "Upright", Vector3.new(6.3, 0.6, 6.3), CFrame.new(0, 6, 0), main)
	-- Hugs the body, so that its edge is a soft step and no overhang.
	add("Nose", "Egg", Vector3.new(5.1, 4.6, 5.1), CFrame.new(0, 10.55, 0), main)
	add("AntennaRod", "Upright", Vector3.new(0.3, 0.8, 0.3), CFrame.new(0, 13.2, 0), INK)
	add("AntennaBall", "Ball", Vector3.one * 0.8, CFrame.new(0, 13.6, 0), tip, { material = if level >= 3 then NEON else SMOOTH })
	add("WindowFrame", "Front", Vector3.new(2.8, 2.8, 0.6), CFrame.new(0, 8, -3), INK)
	add("WindowGlass", "Front", Vector3.new(2.1, 2.1, 0.7), CFrame.new(0, 8, -3.05), rgb(150, 228, 255))
	add("WindowGlint", "Egg", Vector3.new(0.5, 0.8, 0.1), CFrame.new(0.5, 8.4, -3.42), WHITE)
	add("Nozzle", "Upright", Vector3.new(2.8, 1.4, 2.8), CFrame.new(0, 2.1, 0), INK)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		add("Cheek" .. suffix, "Egg", Vector3.new(1.3, 0.85, 0.5), CFrame.new(1.95 * side, 6.8, -2.5), rgb(255, 170, 180))
	end
	for index = 1, 3 do -- the front stays free
		local turn = CFrame.Angles(0, math.rad(index * 90), 0)
		local fin = turn * CFrame.new(0, 3.4, -3.2) * CFrame.Angles(math.rad(18), 0, 0)
		add(`Fin_0{index}`, "Egg", Vector3.new(1.5, 4.4, 2.8), fin, main)
		add(`Foot_0{index}`, "Ball", Vector3.one * 1.4, turn * CFrame.new(0, 0.7, -4.1), CREAM)
	end
	if level >= 1 then
		for _, side in { -1, 1 } do -- between the fins, so that both keep their outline
			local suffix = if side < 0 then "Left" else "Right"
			add("Capsule" .. suffix, "Egg", Vector3.new(1.8, 4, 1.8), CFrame.new(3.1 * side, 5.4, 1.7), Kit.mix(main, WHITE, 0.25))
		end
	end
	if level >= 2 then
		add("Collar", "Upright", Vector3.new(5.7, 0.6, 5.7), CFrame.new(0, 9.8, 0), WHITE)
		add("SecondNozzle", "Upright", Vector3.new(1.6, 1, 1.6), CFrame.new(0, 1.2, 1.4), INK)
	end
	if level >= 3 then
		for index = 1, 6 do
			local around = CFrame.Angles(0, math.rad(index * 60), 0) * CFrame.new(0, 1.5, -1.7)
			add(`TailGlow_0{index}`, "Ball", Vector3.one * 0.9, around, AURORA_GLOW, { material = NEON })
		end
	end
	Kit.setPivot(model, body, at)
	return model
end

function Kit.rocket(parent: Instance, at: CFrame, level: number): Model
	local model = Kit.model(parent, "Rocket")
	local hitbox = Kit.carrier(model, "Hitbox", at * CFrame.new(0, 6, 0), Vector3.new(6, 12, 6))
	hitbox.CanCollide = true
	local promptPart = Kit.carrier(model, "PromptPart", at * CFrame.new(0, 4, -5))
	Kit.prompt(promptPart, { name = "StarMap", action = "Star Map", object = "Rocket", distance = 12 })
	Kit.rocketVisual(model, at, level)
	Kit.setPivot(model, hitbox, at)
	return model
end

-- LandingPad -----------------------------------------------------------------

Kit.PAD_TOP = 1

-- `rampYaw`: world yaw of the ramp's outward direction (-Z of that yaw), towards the path.
function Kit.landingPad(context: Context, parent: Instance, at: CFrame, rampYaw: number, planet: Color3): Model
	local model = Kit.model(parent, "LandingPad")
	local solid: Look = { collide = true }
	-- All steps reach about a stud into the ground, so no gap shows on uneven terrain.
	local step = Kit.part(model, "Step", "Upright", Vector3.new(30.4, 1.1, 30.4), at * CFrame.new(0, -0.25, 0), INK, solid)
	Kit.markGround(context, step)
	local rimColor, deckColor = rgb(96, 78, 150), rgb(206, 200, 226)
	local rim = Kit.part(model, "Rim", "Upright", Vector3.new(28, 1.6, 28), at * CFrame.new(0, -0.2, 0), rimColor, solid)
	rim:SetAttribute("LF_Asset", "Materials/scifi_panels/scifi_panels_navy_003")
	local deckLook: Look = { collide = true, material = Enum.Material.Metal }
	local deck = Kit.part(model, "Deck", "Upright", Vector3.new(25, 2, 25), at, deckColor, deckLook)
	deck:SetAttribute("LF_Asset", "Materials/scifi_panels/scifi_panels_white_000")
	Kit.markGround(context, rim)
	Kit.markGround(context, deck)

	Kit.part(model, "InnerDisc", "Upright", Vector3.new(11, 0.1, 11), at * CFrame.new(0, 0.99, 0), planet)
	for index = 1, 2 do
		local bar = at * CFrame.new(0, 1.04 + index * 0.01, 0) * CFrame.Angles(0, math.rad(45 + index * 90), 0)
		Kit.part(model, `StarBar_0{index}`, "Block", Vector3.new(7, 0.1, 1.4), bar, WHITE)
	end
	for index = 1, 8 do
		local mark = at * CFrame.Angles(0, math.rad(index * 45), 0) * CFrame.new(0, 1, -10.8)
		Kit.part(model, `Mark_0{index}`, "Block", Vector3.new(2.6, 0.1, 0.9), mark, WHITE)
	end
	local bright = Kit.mix(planet, WHITE, 0.35)
	for index = 1, 4 do
		local corner = at * CFrame.Angles(0, math.rad(index * 90 - 45), 0) * CFrame.new(0, 0, -13)
		Kit.part(model, `Bollard_0{index}`, "Upright", Vector3.new(0.9, 2.2, 0.9), corner * CFrame.new(0, 1.7, 0), INK)
		Kit.part(model, `BollardLamp_0{index}`, "Ball", Vector3.one * 1.3, corner * CFrame.new(0, 3.1, 0), bright, { material = NEON })
	end
	-- A wedge is high at its back (+Z), so its front points away from the pad.
	local ramp = Kit.at(at.Position, rampYaw) * CFrame.new(0, 0.5, -14.7)
	Kit.part(model, "Ramp", "Wedge", Vector3.new(8, 1, 5), ramp, deckColor, solid)
	local lamp = Kit.carrier(model, "PadLight", at * CFrame.new(0, 5, 0))
	Kit.light(lamp, "Light", 24, 0.8, bright)
	Kit.setPivot(model, deck, at)
	return model
end

-- Kiosk and Pip --------------------------------------------------------------

function Kit.pip(parent: Instance, at: CFrame): Model
	local model = Kit.model(parent, "Pip")
	local fur, glow = rgb(255, 250, 244), rgb(150, 255, 235)
	local neon: Look = { material = NEON }
	local function add(name: string, shape: ShapeName, size: Vector3, offset: CFrame, color: Color3, look: Look?): Part
		return Kit.part(model, name, shape, size, at * offset, color, look)
	end
	local function addHead(name: string, shape: ShapeName, size: Vector3, offset: Vector3, color: Color3, look: Look?)
		add(name, shape, size, CFrame.new(offset), color, look):SetAttribute("PipHead", true)
	end

	local body = add("Body", "Egg", Vector3.new(2.6, 2.4, 2.2), CFrame.new(0, 2.6, 0), fur)
	add("BellyLight", "Egg", Vector3.new(0.7, 0.7, 0.2), CFrame.new(0, 2.7, -1.08), MINT)
	add("HoverRing", "Upright", Vector3.new(1.8, 0.2, 1.8), CFrame.new(0, 1.1, 0), MINT, { material = NEON, transparency = 0.4 })
	addHead("Head", "Egg", Vector3.new(3.4, 2.8, 2.8), Vector3.new(0, 4.9, 0), fur)
	addHead("Screen", "Egg", Vector3.new(2.6, 1.8, 0.6), Vector3.new(0, 4.9, -1.2), rgb(46, 38, 84))
	addHead("Smile", "Block", Vector3.new(0.5, 0.12, 0.1), Vector3.new(0, 4.45, -1.48), glow, neon)
	addHead("AntennaRod", "Upright", Vector3.new(0.3, 1, 0.3), Vector3.new(0, 6.7, 0), INK)
	addHead("AntennaBall", "Ball", Vector3.one * 0.6, Vector3.new(0, 7.3, 0), GOLD, neon)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		addHead("Eye" .. suffix, "Egg", Vector3.new(0.45, 0.7, 0.2), Vector3.new(0.6 * side, 5, -1.5), glow, neon)
		addHead("Cheek" .. suffix, "Egg", Vector3.new(0.4, 0.25, 0.1), Vector3.new(0.95 * side, 4.6, -1.4), rgb(255, 150, 170))
		addHead("Ear" .. suffix, "Side", Vector3.new(0.5, 1, 1), Vector3.new(1.75 * side, 4.9, 0), GOLD)
		local arm = CFrame.new(1.45 * side, 2.7, -0.2) * CFrame.Angles(0, 0, math.rad(20 * side))
		add("Arm" .. suffix, "Egg", Vector3.new(0.6, 1.4, 0.6), arm, rgb(214, 208, 240))
	end
	Kit.setPivot(model, body, at)
	return model
end

function Kit.kiosk(context: Context, parent: Instance, at: CFrame): Model
	local model = Kit.model(parent, "Kiosk")
	CollectionService:AddTag(model, "Kiosk")
	local solid: Look = { collide = true }
	local function add(name: string, shape: ShapeName, size: Vector3, offset: Vector3, color: Color3, look: Look?): Part
		return Kit.part(model, name, shape, size, at * CFrame.new(offset), color, look)
	end

	local floor = add("Floor", "Upright", Vector3.new(14, 1.6, 14), Vector3.new(0, -0.2, 0), INK, solid)
	Kit.markGround(context, floor)
	-- Counter and wall are arcs. What stops the player are simple blocks along them.
	local shopColor = rgb(244, 222, 204)
	Kit.carved(model, "Counter", Kit.ring(12.4, 8.8, 3.2, nil, -1.2), Vector3.one, at * CFrame.new(0, 2.2, 0), shopColor)
	Kit.carved(model, "CounterTop", Kit.ring(13.2, 8, 0.6, nil, -1), Vector3.one, at * CFrame.new(0, 4.1, 0), GOLD)
	Kit.carved(model, "BackWall", Kit.ring(11, 9.4, 7, 1.5), Vector3.one, at * CFrame.new(0, 4.1, 0), rgb(255, 150, 170))
	for index = 1, 3 do
		local turn = math.rad((index - 2) * 50)
		local front = at * CFrame.Angles(0, turn, 0) * CFrame.new(0, 2.2, -5.3)
		Kit.part(model, `CounterSolid_0{index}`, "Block", Vector3.new(5, 3.8, 1.8), front, WHITE, { transparency = 1, collide = true })
		local back = at * CFrame.Angles(0, math.pi + turn, 0) * CFrame.new(0, 4.1, -5.1)
		Kit.part(model, `WallSolid_0{index}`, "Block", Vector3.new(4.7, 7, 0.8), back, WHITE, { transparency = 1, collide = true })
	end
	add("PostLeft", "Upright", Vector3.new(0.9, 8.6, 0.9), Vector3.new(-4.6, 4.9, -2.4), shopColor)
	add("PostRight", "Upright", Vector3.new(0.9, 8.6, 0.9), Vector3.new(4.6, 4.9, -2.4), shopColor)

	local roofBase, roofRadii = Vector3.new(0, 8.9, 0), Vector3.new(7, 4.8, 7)
	Kit.carved(model, "Roof", "HalfBall", roofRadii, at * CFrame.new(roofBase), rgb(255, 138, 158))
	Kit.carved(model, "RoofEdge", "Scallops", Vector3.one, at * CFrame.new(0, 8.6, 0), CREAM)
	for index = 1, 5 do
		local angle = math.rad(index * 90 - 45)
		local direction = if index == 5 then Vector3.yAxis else Vector3.new(math.sin(angle) * 4.4, 2.9, math.cos(angle) * 4.4)
		local spot = Kit.onEgg(roofBase, roofRadii, direction)
		Kit.part(model, `RoofDot_0{index}`, "Egg", Vector3.new(2.4, 0.5, 2.4), at * spot, rgb(255, 250, 244))
	end
	add("AntennaRod", "Upright", Vector3.new(0.4, 1.2, 0.4), Vector3.new(0, 14.2, 0), INK)
	add("AntennaBall", "Ball", Vector3.one, Vector3.new(0, 15, 0), MINT)

	Kit.carved(model, "Shelf", Kit.ring(9.6, 6.6, 0.3, 2.2), Vector3.one, at * CFrame.new(0, 4.6, 0), CREAM)
	local candies = { rgb(255, 138, 176), rgb(122, 226, 196), rgb(190, 150, 255), rgb(120, 190, 255) }
	for index, candy in candies do
		local jar = CFrame.Angles(0, math.rad((index - 2.5) * 26), 0) * CFrame.new(0, 5.35, 4)
		Kit.part(model, `Jar_0{index}`, "Ball", Vector3.one * 1.2, at * jar, candy)
	end
	local plate = at * CFrame.new(0, 9.8, -7.15) * CFrame.Angles(math.rad(10), 0, 0)
	Kit.carved(model, "SignBoard", Kit.board(7, 2.4, 0.6, 0.6), Vector3.one, plate, INK)
	Kit.sign(textBlock(model, "SignPlate", 7, 2.4, plate * CFrame.new(0, 0, -0.33)), "SignGui", "Title", "SHOP", WHITE)

	-- Two prompts side by side: different keys, so both stay visible and usable.
	local sell = Kit.carrier(model, "SellPrompt", at * CFrame.new(-2, 4, -6.8))
	Kit.prompt(sell, { name = "Sell", action = "Sell", object = "Pip's Kiosk", distance = 12 })
	local upgrade = Kit.carrier(model, "UpgradePrompt", at * CFrame.new(2, 4, -6.8))
	Kit.prompt(upgrade, {
		name = "Upgrade",
		action = "Upgrade",
		object = "Pip's Kiosk",
		distance = 12,
		key = Enum.KeyCode.F,
		gamepad = Enum.KeyCode.ButtonY,
	})
	local lamp = Kit.carrier(model, "KioskLight", at * CFrame.new(0, 6.6, -1))
	Kit.light(lamp, "Light", 20, 0.4, rgb(255, 220, 190))
	Kit.pip(model, at * CFrame.new(4.6, 0, -7.4))
	Kit.setPivot(model, floor, at)
	return model
end

-- IndexBoard -----------------------------------------------------------------

function Kit.indexBoard(parent: Instance, at: CFrame): Model
	local model = Kit.model(parent, "IndexBoard")
	local base = Kit.part(model, "Base", "Upright", Vector3.new(6, 1.6, 6), at * CFrame.new(0, -0.2, 0), INK, { collide = true })
	local book = at * CFrame.new(0, 6.4, 0) * CFrame.Angles(math.rad(12), 0, 0) -- leans back
	Kit.part(model, "Spine", "Upright", Vector3.new(1.4, 7.2, 1.4), book * CFrame.new(0, 0, 0.8), INK)

	-- Seen by a reader in front of the book, right is -X.
	local coverKey, paperKey = Kit.board(6.4, 7.6, 0.8, 0.8), Kit.board(5.4, 6.6, 0.9, 0.5)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Right" else "Left"
		Kit.part(model, "Post" .. suffix, "Upright", Vector3.new(1.2, 4.2, 1.2), at * CFrame.new(1.6 * side, 2.5, 0.5), INK)
		local cover = book * CFrame.new(3.3 * side, 0, 0.2) * CFrame.Angles(0, math.rad(10 * side), 0)
		Kit.carved(model, "Cover" .. suffix, coverKey, Vector3.one, cover, rgb(128, 92, 214), { collide = true })
		Kit.carved(model, "Paper" .. suffix, paperKey, Vector3.one, cover * CFrame.new(0, 0, -0.35), rgb(240, 228, 214))
		local page = textBlock(model, "Page" .. suffix, 5.4, 6.6, cover * CFrame.new(0, 0, -0.83))
		if side > 0 then
			Kit.sign(page, "PageGui", "Grid", "? ? ?\n? ? ?\n? ? ?", INK)
		else
			local gui = Kit.sign(page, "PageGui", "Title", "ALIEN BOOK", INK)
			local title = gui:FindFirstChild("Title") :: TextLabel
			title.Position = UDim2.fromScale(0.08, 0.08)
			title.Size = UDim2.fromScale(0.84, 0.28)
			local progress = textLabel("Progress", "10 to find", INK)
			progress.Position = UDim2.fromScale(0.08, 0.44)
			progress.Size = UDim2.fromScale(0.84, 0.28)
			progress.Parent = gui
			Kit.part(model, "Bookmark", "Block", Vector3.new(0.9, 2.6, 0.3), cover * CFrame.new(-1.7, -3, -0.84), GOLD)
		end
	end
	local promptPart = Kit.carrier(model, "PromptPart", at * CFrame.new(0, 3, -3))
	Kit.prompt(promptPart, { name = "AlienBook", action = "Alien Book", object = "Collection", distance = 10 })
	Kit.setPivot(model, base, at)
	return model
end

-- Catch spot -----------------------------------------------------------------

local ZONE_HEIGHT = 16
local COLUMN_HEIGHT = 24
local SYMBOL_HEIGHT = 13
local LIGHT_HEIGHT = 4
local COLUMN_WIDTHS = { 2, 4.5, 7 }
local COLUMN_FADE = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 1),
	NumberSequenceKeypoint.new(0.1, 0.75),
	NumberSequenceKeypoint.new(0.4, 0.8),
	NumberSequenceKeypoint.new(1, 1),
})
local DASH = rgb(214, 178, 74) -- Neon makes it as bright as our gold

local function billboard(parent: Part, name: string, size: UDim2, height: number, maxDistance: number): BillboardGui
	local gui = Instance.new("BillboardGui")
	gui.Name = name
	gui.Size = size
	gui.StudsOffsetWorldSpace = Vector3.new(0, height - LIGHT_HEIGHT, 0)
	gui.LightInfluence = 0
	gui.MaxDistance = maxDistance
	gui.Parent = parent
	return gui
end

local function outlined(label: TextLabel, color: Color3, thickness: number)
	local stroke = Instance.new("UIStroke")
	stroke.Color = color
	stroke.Thickness = thickness
	stroke.Parent = label
end

local function beacon(model: Model, ground: CFrame, title: string)
	local carrier = Kit.carrier(model, "Beacon", ground * CFrame.new(0, LIGHT_HEIGHT, 0))
	local low, high = Instance.new("Attachment"), Instance.new("Attachment")
	low.Name = "ColumnLow"
	low.Position = Vector3.new(0, -LIGHT_HEIGHT, 0)
	low.Parent = carrier
	high.Name = "ColumnHigh"
	high.Position = Vector3.new(0, COLUMN_HEIGHT - LIGHT_HEIGHT, 0)
	high.Parent = carrier

	-- Three nested beams: together they are brightest in the middle and have no hard edge.
	for index, width in COLUMN_WIDTHS do
		local column = Instance.new("Beam")
		column.Name = `Column_0{index}`
		column.Attachment0 = low
		column.Attachment1 = high
		column.Width0 = width
		column.Width1 = width
		column.FaceCamera = true
		column.LightEmission = 1
		column.LightInfluence = 0
		column.Segments = 10 -- the transparency is only sampled at the segments
		column.Color = ColorSequence.new(GOLD)
		column.Transparency = COLUMN_FADE
		column.Parent = carrier
	end
	Kit.light(carrier, "SpotLight", 18, 1, GOLD)

	local symbol = billboard(carrier, "Symbol", UDim2.fromOffset(40, 40), SYMBOL_HEIGHT, 170)
	local star = textLabel("Star", "★", WHITE)
	star.BackgroundTransparency = 0
	star.BackgroundColor3 = GOLD
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = star
	outlined(star, INK, 1.5)
	star.Parent = symbol

	local tag = billboard(carrier, "NameTag", UDim2.fromOffset(150, 28), SYMBOL_HEIGHT - 3.2, 45)
	local label = textLabel("Title", title, WHITE)
	outlined(label, INK, 2)
	label.Parent = tag
end

local function signPost(model: Model, at: CFrame, title: string, accent: Color3)
	local post = Kit.model(model, "SignPost")
	local base = Kit.part(post, "Base", "Egg", Vector3.new(2.6, 1.2, 2.6), at * CFrame.new(0, 0.2, 0), INK)
	Kit.part(post, "Post", "Upright", Vector3.new(1.1, 6, 1.1), at * CFrame.new(0, 2.6, 0), INK, { collide = true })
	local board = at * CFrame.new(0, 5.4, -0.45)
	Kit.carved(post, "Frame", Kit.board(6.4, 3.4, 0.6, 0.8), Vector3.one, board, INK)
	Kit.carved(post, "Panel", Kit.board(5.8, 2.8, 0.6, 0.6), Vector3.one, board * CFrame.new(0, 0, -0.12), PAPER)
	Kit.sign(textBlock(post, "PanelText", 5.8, 2.8, board * CFrame.new(0, 0, -0.45)), "SignGui", "Title", title, INK)
	Kit.part(post, "TopBall", "Ball", Vector3.one * 1.2, at * CFrame.new(0, 7.4, -0.45), accent)
	Kit.part(post, "OddsRing", "Front", Vector3.new(2.6, 2.6, 0.3), at * CFrame.new(0, 2.3, -0.62), INK)
	Kit.part(post, "OddsButton", "Front", Vector3.new(2.2, 2.2, 0.5), at * CFrame.new(0, 2.3, -0.67), GOLD)
	-- The text sits on its own thin block: a SurfaceGui on the end of a cylinder is hard to orient.
	local label = Kit.carrier(post, "OddsPrompt", at * CFrame.new(0, 2.3, -0.95), Vector3.new(1.7, 1.7, 0.05))
	Kit.sign(label, "OddsGui", "Symbol", "%", INK)
	Kit.prompt(label, { name = "Odds", action = "Odds", object = title, distance = 8 })
	Kit.setPivot(post, base, at)
end

-- Zone, anchor, ring, beacon and sign. Returns the model with an empty folder "Habitat" for the site's own decor.
function Kit.spot(context: Context, parent: Instance, spec: SpotSpec): (Model, Folder)
	local ground = Kit.stand(context, spec.id, spec.x, spec.y, spec.z, 0)
	local model = Kit.model(parent, spec.id)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Default -- the habitat may stream in piece by piece

	local zoneSize = Vector3.new(spec.radius * 2, ZONE_HEIGHT, spec.radius * 2)
	local zone = Kit.part(model, "Zone", "Upright", zoneSize, ground * CFrame.new(0, 6, 0), GOLD, { transparency = 1 })
	zone:SetAttribute("SpotId", spec.id)
	zone:SetAttribute("Radius", spec.radius)
	CollectionService:AddTag(zone, "CatchSpot")
	Kit.setPivot(model, zone, ground)

	local anchorAt = context.origin + Vector3.new(spec.x, spec.anchorY, spec.z)
	Kit.carrier(model, "AlienAnchor", Kit.at(anchorAt, spec.anchorYaw))

	local ring = Kit.folder(model, "Ring")
	local count = math.round(2 * math.pi * spec.radius / 4)
	for index = 1, count do
		local angle = (index - 1) / count * 2 * math.pi
		local x, z = spec.x + math.sin(angle) * spec.radius, spec.z - math.cos(angle) * spec.radius
		local position = Kit.ground(context, x, z)
		local frame = CFrame.new(position) * CFrame.Angles(0, -angle, 0) -- half in the ground
		Kit.carved(ring, string.format("RingDash_%02d", index), "Capsule", Vector3.one, frame, DASH, { material = NEON })
	end
	beacon(model, ground, spec.name)
	local sign = Kit.stand(context, spec.id .. " sign", spec.sign.x, spec.sign.y, spec.sign.z, spec.sign.yaw)
	signPost(model, sign, spec.name, spec.accent)
	return model, Kit.folder(model, "Habitat")
end

-- Hideout --------------------------------------------------------------------

function Kit.seat(parent: Instance, name: string, size: Vector3, cframe: CFrame, color: Color3): Seat
	local seat = Instance.new("Seat")
	styled(seat, name, size, cframe, color, { collide = true })
	seat.CanTouch = true
	seat.Parent = parent
	return seat
end

export type HideoutLook = { log: Color3, lantern: Color3, cushions: { Color3 }, petals: Color3, stem: Color3 }

-- A lying log with two cushions, a giant flower as parasol and a small lantern. Front (-Z) is the view.
function Kit.hideout(parent: Instance, at: CFrame, look: HideoutLook): Model
	local model = Kit.model(parent, "Hideout")
	local trunk = Kit.part(model, "Log", "Side", Vector3.new(9, 2, 2), at * CFrame.new(0, 0.75, 0), look.log, { collide = true })
	for index, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		local place = at * CFrame.new(1.7 * side, 0, 0)
		Kit.part(model, "Cushion" .. suffix, "Egg", Vector3.new(3, 1.2, 2.6), place * CFrame.new(0, 1.75, 0), look.cushions[index])
		local seat = Kit.seat(model, "Seat" .. suffix, Vector3.new(2.6, 0.5, 1.6), place * CFrame.new(0, 1.95, 0), look.cushions[index])
		seat.Transparency = 1
		seat.CastShadow = false
		local cut = at * CFrame.new(4.5 * side, 0.75, 0)
		Kit.part(model, "Cut" .. suffix, "Side", Vector3.new(0.2, 1.7, 1.7), cut, Kit.mix(look.log, WHITE, 0.6))
	end

	-- Raised a little at the front, so it never cuts into the view.
	Kit.part(model, "ParasolStem", "Upright", Vector3.new(1, 9.5, 1), at * CFrame.new(0, 4, 2.1), look.stem)
	local head = at * CFrame.new(0, 8.6, 2.1) * CFrame.Angles(math.rad(12), 0, 0) * CFrame.new(0, 0, -1)
	Kit.carved(model, "ParasolPetals", "GiantFlowerHead", Vector3.new(3, 1.2, 3), head, look.petals)
	Kit.part(model, "ParasolCenter", "Ball", Vector3.one * 3, head * CFrame.new(0, 0.5, 0), rgb(255, 188, 150))

	local lampAt = at * CFrame.new(6.4, 0, 0.6)
	Kit.part(model, "LanternPost", "Upright", Vector3.new(0.7, 4, 0.7), lampAt * CFrame.new(0, 1.6, 0), INK)
	local ball = Kit.part(model, "LanternBall", "Ball", Vector3.one * 1.8, lampAt * CFrame.new(0, 4, 0), look.lantern)
	Kit.glowsAtNight(ball, look.lantern)
	Kit.light(ball, "Light", 16, 0.6, look.lantern)
	Kit.setPivot(model, trunk, at)
	return model
end

-- Water ------------------------------------------------------------------------

export type PondSpec = {
	x: number,
	z: number,
	top: number, -- height of the surface
	diameter: number, -- of the water; wider than the pond, its edge ends inside the shore
	foamOuter: number, -- the foam lies on the line where terrain and water meet and hides its steps
	foamInner: number,
	deep: number,
	color: Color3,
	deepColor: Color3,
	foamColor: Color3,
}

function Kit.pond(context: Context, parent: Instance, spec: PondSpec)
	local folder = Kit.folder(parent, "Water")
	local surface = CFrame.new(context.origin + Vector3.new(spec.x, spec.top, spec.z))
	local glass = { material = Enum.Material.Glass, transparency = 0.35 }
	local size = Vector3.new(spec.diameter, 0.3, spec.diameter)
	local water = Kit.part(folder, "PondWater", "Upright", size, surface * CFrame.new(0, -0.15, 0), spec.color, glass)
	water:SetAttribute("LF_Asset", "Materials/water_caustics/water_caustics_cyan_000")
	local deepSize = Vector3.new(spec.deep, 0.1, spec.deep)
	local deep = Kit.part(folder, "PondDeep", "Upright", deepSize, surface * CFrame.new(0, -0.9, 0), spec.deepColor)
	local foamKey = Kit.ring(spec.foamOuter, spec.foamInner, 0.6)
	local foam = Kit.carved(folder, "PondFoam", foamKey, Vector3.one, surface * CFrame.new(0, 0.18, 0), spec.foamColor)
	for _, part in { water, deep, foam } :: { BasePart } do
		part.CastShadow = false
	end
end

export type Bubble = { x: number, y: number, z: number, diameter: number }

-- Large glass bubbles that hang over a place at any time. The client lets them drift between `low` and `high`.
function Kit.bubbles(context: Context, parent: Instance, list: { Bubble }, low: number, high: number, color: Color3)
	local folder = Kit.folder(parent, "Bubbles")
	for index, item in list do
		local position = context.origin + Vector3.new(item.x, item.y, item.z)
		local look = { material = Enum.Material.Glass, transparency = 0.45 }
		local part = Kit.part(folder, `Bubble_0{index}`, "Ball", Vector3.one * item.diameter, CFrame.new(position), color, look)
		part.CastShadow = false
		part:SetAttribute("DriftLow", context.origin.Y + low)
		part:SetAttribute("DriftHigh", context.origin.Y + high)
		CollectionService:AddTag(part, "SP_DriftBubble")
	end
end

-- Decor templates ------------------------------------------------------------

type Piece = {
	name: string,
	shape: string, -- ShapeName or the key of a carved shape
	size: Vector3, -- for a carved shape how much it is stretched
	at: CFrame,
	color: string, -- key of the palette
	collide: boolean?,
	night: string?, -- palette key of the colour at night
}
type Template = {
	pieces: { Piece },
	width: number, -- footprint at scale 1
	align: number, -- 0 stands upright, 1 follows the slope
	foot: number, -- radius of what touches the ground; decides how deep it sinks on slopes
	collideFrom: number?, -- pieces marked `collide` are solid from this scale on
	sway: boolean?,
	lean: number?, -- random tilt in degrees, default 4
}

local TEMPLATES: { [string]: Template } = {}

local function piece(name: string, shape: string, size: Vector3, at: CFrame, color: string): Piece
	return { name = name, shape = shape, size = size, at = at, color = color }
end
local function solidPiece(name: string, shape: string, size: Vector3, at: CFrame, color: string): Piece
	return { name = name, shape = shape, size = size, at = at, color = color, collide = true }
end
local function ballPiece(name: string, diameter: number, x: number, y: number, z: number, color: string): Piece
	return piece(name, "Ball", Vector3.one * diameter, CFrame.new(x, y, z), color)
end

local HERE = CFrame.identity

-- Two kinds of tree with the same trunk: broad, and tall with two balls on top of each other.
TEMPLATES.T_PompomTree = {
	pieces = {
		solidPiece("Trunk", "TreeTrunk", Vector3.one, HERE, "trunk"),
		piece("CrownLow", "TreeSkirt", Vector3.one, HERE, "crownDark"),
		ballPiece("CrownBig", 7, 0, 9, 0, "crown"),
	},
	width = 9,
	align = 0,
	foot = 1.4,
	lean = 3,
}
TEMPLATES.T_PompomTreeTall = {
	pieces = {
		solidPiece("Trunk", "TreeTrunk", Vector3.one, HERE, "trunk"),
		ballPiece("CrownLow", 6.4, 0, 7.5, 0, "crownDark"),
		ballPiece("CrownTop", 4.4, 0, 11.4, 0, "crown"),
	},
	width = 6.8,
	align = 0,
	foot = 1.4,
	lean = 3,
}

TEMPLATES.T_PuffBush = {
	pieces = {
		piece("Body", "BushBody", Vector3.one, HERE, "leaf"),
		ballPiece("Tip", 2.2, 0.5, 2.5, -0.3, "tip"),
	},
	width = 6.3,
	align = 0.9,
	foot = 1.6,
}

-- The head leans 35 degrees to the front: seen from eye height a flat flower would only show its edge.
local function flower(head: string, stretch: Vector3, width: number): Template
	local at = CFrame.new(0, 2.6, 0) * CFrame.Angles(math.rad(-35), 0, 0)
	local center = piece("Center", "Ball", Vector3.one * 1.1, at * CFrame.new(0, 0.25, 0), "center")
	center.night = "center"
	local pieces = {
		piece("Stem", "Upright", Vector3.new(0.5, 3, 0.5), CFrame.new(0, 1.1, 0), "stem"),
		piece("Head", head, stretch, at, "petal"),
		center,
	}
	return { pieces = pieces, width = width, align = 0.4, foot = 0.2, sway = true }
end
TEMPLATES.T_LoopFlower = flower("FlowerHead", Vector3.one, 2.9)
TEMPLATES.T_GiantFlower = flower("GiantFlowerHead", Vector3.new(1, 0.45, 1), 3.2)

TEMPLATES.T_GrassTuft = {
	pieces = { piece("Tuft", "Tuft", Vector3.one, HERE, "blade") },
	width = 2,
	align = 0.8,
	foot = 0.3,
	sway = true,
}

TEMPLATES.T_RoundRock = {
	pieces = { solidPiece("Rock", "Ball", Vector3.one * 5, CFrame.new(0, 0.6, 0), "rock") },
	width = 5,
	align = 0,
	foot = 0.8,
	collideFrom = 0.5, -- smaller ones would only trip people
}

TEMPLATES.T_GlowMushroom = {
	pieces = {
		solidPiece("Stem", "Upright", Vector3.new(0.8, 3, 0.8), CFrame.new(0, 1.1, 0), "stem"),
		piece("Cap", "Egg", Vector3.new(3.4, 1.8, 3.4), CFrame.new(0, 2.9, 0), "cap"),
		ballPiece("Dot_01", 0.5, 0.7, 3.65, -0.4, "dot"),
		ballPiece("Dot_02", 0.5, -0.8, 3.6, -0.3, "dot"),
		ballPiece("Dot_03", 0.5, 0.1, 3.65, 0.8, "dot"),
	},
	width = 3.4,
	align = 0.3,
	foot = 0.4,
	collideFrom = 1.5,
}

TEMPLATES.T_PancakeRock = {
	pieces = {
		solidPiece("Layer_01", "Upright", Vector3.new(10, 3.6, 10), CFrame.new(0, 1.2, 0), "rock"),
		solidPiece("Layer_02", "Upright", Vector3.new(8.4, 2.4, 8.4), CFrame.new(0.5, 4.2, -0.3), "rock2"),
		solidPiece("Layer_03", "Upright", Vector3.new(9, 2.6, 9), CFrame.new(-0.3, 6.7, 0.5), "rock"),
		solidPiece("Layer_04", "Upright", Vector3.new(6.6, 2.2, 6.6), CFrame.new(0.4, 9.1, 0.2), "rock2"),
	},
	width = 10,
	align = 0,
	foot = 3,
}

do
	local pieces = {}
	local frame = CFrame.new(0, -0.3, 0)
	for index, diameter in { 1.4, 1.2, 1 } do
		frame *= CFrame.Angles(0, 0, math.rad(-6))
		local size = Vector3.new(diameter, 3.8, diameter)
		table.insert(pieces, solidPiece(`Trunk_0{index}`, "Upright", size, frame * CFrame.new(0, 1.9, 0), "trunk"))
		frame *= CFrame.new(0, 3.6, 0)
	end
	table.insert(pieces, piece("Crown", "Ball", Vector3.one * 3, frame * CFrame.new(0, 0.6, 0), "crown"))
	for index = 1, 6 do
		local leaf = CFrame.new(frame.Position + Vector3.new(0, 0.6, 0))
			* CFrame.Angles(0, math.rad(index * 60), 0)
			* CFrame.Angles(math.rad(-25), 0, 0)
			* CFrame.new(0, 0, -3.2)
		table.insert(pieces, piece(`Leaf_0{index}`, "Egg", Vector3.new(1.4, 0.8, 6), leaf, "leaf"))
	end
	TEMPLATES.T_PalmPuff = { pieces = pieces, width = 9, align = 0, foot = 0.7 }
end

TEMPLATES.T_PuffCactus = {
	pieces = {
		piece("Body", "Egg", Vector3.new(3, 5, 3), CFrame.new(0, 2.1, 0), "body"),
		ballPiece("ArmLeft", 1.6, -1.8, 2.8, 0, "body"),
		ballPiece("ArmRight", 1.6, 1.8, 2.8, 0, "body"),
		ballPiece("Bloom", 1, 0, 4.7, 0, "bloom"),
	},
	width = 4.6,
	align = 0,
	foot = 0.6,
}

TEMPLATES.T_Reed = {
	pieces = {
		piece("Stem", "Upright", Vector3.new(0.5, 5, 0.5), CFrame.new(0, 1.5, 0), "stem"),
		piece("Head", "Egg", Vector3.new(1, 2.2, 1), CFrame.new(0, 4.2, 0), "head"),
		piece("Leaf", "Leaf", Vector3.new(1, 2, 1), CFrame.new(0.55, 1.2, 0) * CFrame.Angles(0, 0, math.rad(-16)), "stem"),
	},
	width = 1.6,
	align = 0,
	foot = 0.2,
	sway = true,
}

TEMPLATES.T_SnowPine = {
	pieces = {
		solidPiece("Trunk", "Upright", Vector3.new(1.4, 3, 1.4), CFrame.new(0, 0.5, 0), "trunk"),
		piece("Tier_01", "Egg", Vector3.new(8, 4.4, 8), CFrame.new(0, 3.2, 0), "leaf"),
		piece("Tier_02", "Egg", Vector3.new(6, 4, 6), CFrame.new(0, 5.9, 0), "leaf2"),
		piece("Tier_03", "Egg", Vector3.new(3.8, 3.6, 3.8), CFrame.new(0, 8.3, 0), "leaf"),
	},
	width = 8,
	align = 0,
	foot = 0.7,
}

TEMPLATES.T_SnowPile = {
	pieces = { piece("Pile", "Egg", Vector3.new(8, 4, 6), CFrame.identity, "snow") },
	width = 7,
	align = 0.8,
	foot = 0.5,
}

do
	local cap = piece("Lamp", "Egg", Vector3.new(2.6, 2, 2.6), CFrame.new(0, 2.9, 0), "lamp")
	cap.night = "lampNight"
	local post = piece("Post", "Upright", Vector3.new(1, 3.4, 1), CFrame.new(0, 1.1, 0), "post")
	TEMPLATES.T_PathLamp = { pieces = { post, cap }, width = 2.6, align = 0, foot = 0.5, lean = 0 }
end

-- One piece of decor with its pivot at `at`. A template with a single piece becomes a bare part.
-- `ghost` = never solid, for everything behind the border wall.
function Kit.prop(
	context: Context,
	parent: Instance,
	templateName: string,
	name: string,
	at: CFrame,
	scale: number,
	palette: Palette,
	ghost: boolean?
): Instance
	local template = TEMPLATES[templateName]
	assert(template, `unknown template {templateName}`)
	local single = #template.pieces == 1
	local model = if single then nil else Kit.model(parent, name)
	local first: BasePart? = nil
	local solid = not ghost and scale >= (template.collideFrom or 0)
	for _, item in template.pieces do
		local color = palette[item.color]
		assert(color, `{templateName} needs the colour {item.color}`)
		local home = model or parent
		local pieceName = if single then name else item.name
		local size = item.size * scale
		local frame = at * CFrame.new(item.at.Position * scale) * item.at.Rotation
		local look: Look = { collide = solid and item.collide == true }
		local part: BasePart = if CARVINGS[item.shape]
			then Kit.carved(home, pieceName, item.shape, size, frame, color, look)
			else Kit.part(home, pieceName, item.shape :: ShapeName, size, frame, color, look)
		if item.night then
			Kit.glowsAtNight(part, palette[item.night])
		end
		first = first or part
	end
	Kit.breathe(context, #template.pieces * 2)
	local primary = first :: BasePart
	if model then
		Kit.setPivot(model, primary, at)
	else
		primary.PivotOffset = primary.CFrame:ToObjectSpace(at)
	end
	local whole: Instance = model or primary
	if template.sway then
		whole:SetAttribute("Sway", "plant")
		CollectionService:AddTag(whole, "SP_Sway")
	end
	return whole
end

-- Frame for a template at local (x, z): on the ground, sunk on slopes, leaning with them if it may.
function Kit.propFrame(context: Context, templateName: string, x: number, z: number, scale: number, yaw: number, rng: Random): CFrame
	local template = TEMPLATES[templateName]
	local position, normal = Kit.ground(context, x, z)
	local up = Vector3.yAxis:Lerp(normal, template.align)
	local lean = math.sin(math.rad(template.lean or 4)) / math.sqrt(2) -- both axes together reach the angle
	up += Vector3.new(rng:NextNumber(-lean, lean), 0, rng:NextNumber(-lean, lean))
	local steepness = math.sqrt(1 / math.max(normal.Y, 0.3) ^ 2 - 1)
	local sink = 0.05 + math.min(steepness * template.foot * scale * (1 - template.align * 0.5), 2.2)
	return Kit.alignUp(position - Vector3.new(0, sink, 0), up, yaw)
end

-- Slightly different shades of a palette, the same shift for all its colours, so a group stays one family.
function Kit.shade(palette: Palette, rng: Random): Palette
	local hue, value = rng:NextNumber(-0.012, 0.012), rng:NextNumber(-0.05, 0.03)
	local result: Palette = {}
	for key, color in palette do
		local h, s, v = color:ToHSV()
		result[key] = Color3.fromHSV((h + hue) % 1, s, math.clamp(v + value, 0, 1))
	end
	return result
end

-- Scatter rule ---------------------------------------------------------------

local RING_MARGIN = 2
local ANCHOR_MARGIN = 6
local PATH_MARGIN = 1
local TRIES = 60

-- May something with this footprint radius stand here? `spotId` = catch spot it belongs to.
function Kit.isFree(rules: Rules, x: number, z: number, footprint: number, spotId: string?): boolean
	for _, spot in rules.spots do
		local distance = math.sqrt((x - spot.x) ^ 2 + (z - spot.z) ^ 2)
		if spot.id ~= spotId then
			if distance < spot.radius + RING_MARGIN + footprint then
				return false
			end
		elseif distance < ANCHOR_MARGIN + footprint or math.abs(distance - spot.radius) < 0.8 + footprint * 0.5 then
			return false
		end
	end
	for _, circle in rules.circles do
		if math.sqrt((x - circle.x) ^ 2 + (z - circle.z) ^ 2) < circle.radius + footprint then
			return false
		end
	end
	for _, path in rules.paths do
		if pathDistance(path, x, z) < path.width / 2 + PATH_MARGIN + footprint then
			return false
		end
	end
	return true
end

-- Neighbours may touch, but not stand inside each other.
local function hasRoom(rules: Rules, x: number, z: number, footprint: number): boolean
	for _, other in rules.placed do
		if math.sqrt((x - other.x) ^ 2 + (z - other.z) ^ 2) < 0.6 * (footprint + other.radius) then
			return false
		end
	end
	return true
end

function Kit.footprint(templateName: string, scale: number): number
	return TEMPLATES[templateName].width * scale / 2
end

function Kit.occupy(rules: Rules, x: number, z: number, radius: number)
	table.insert(rules.placed, { x = x, z = z, radius = radius })
end

-- A few large, some medium, many small ones; largest first.
local function sizes(rng: Random, count: number, low: number, high: number): { number }
	local list = { high }
	for _ = 2, count do
		table.insert(list, low + (high - low) * rng:NextNumber() ^ 1.7)
	end
	table.sort(list, function(a: number, b: number): boolean
		return a > b
	end)
	return list
end

local function inOpenSector(group: Group, x: number, z: number): boolean
	local sector = group.keepOpen
	if sector == nil then
		return false
	end
	local compass = math.deg(math.atan2(x - group.x, -(z - group.z))) % 360
	return compass >= sector.from and compass <= sector.to
end

function Kit.scatter(context: Context, parent: Instance, group: Group, rules: Rules, rng: Random)
	local clumps = group.clumps or 1
	local reach = group.maxDistance or group.radius
	-- Clump centres go around the group in even steps with some jitter; one clump sits in the middle.
	local centers: { Vector2 } = {}
	local start = rng:NextNumber(0, 2 * math.pi)
	for index = 1, clumps do
		local angle = start + (index + rng:NextNumber(-0.25, 0.25)) / clumps * 2 * math.pi
		local distance = if clumps == 1 then 0 else group.radius * rng:NextNumber(0.55, 0.85)
		table.insert(centers, Vector2.new(group.x + math.sin(angle) * distance, group.z - math.cos(angle) * distance))
	end
	local clumpRadius = if clumps == 1 then group.radius else group.radius / math.sqrt(clumps)

	local missing = 0
	for index, scale in group.scales or sizes(rng, group.count, group.scaleMin, group.scaleMax) do
		local template = if group.alternate and index % 3 == 2 then group.alternate else group.template
		local footprint = Kit.footprint(template, scale)
		local home = centers[(index - 1) % clumps + 1]
		local done = false
		for try = 1, TRIES do
			-- The first of a clump near its centre, the others around it; later tries reach farther.
			local share = if index <= clumps then 0.25 else 1
			local distance = clumpRadius * share * math.sqrt(rng:NextNumber()) * (0.8 + try / TRIES)
			local angle = rng:NextNumber(0, 2 * math.pi)
			local x, z = home.X + math.sin(angle) * distance, home.Y + math.cos(angle) * distance
			local fromCenter = math.sqrt((x - group.x) ^ 2 + (z - group.z) ^ 2)
			if
				fromCenter <= reach
				and not inOpenSector(group, x, z)
				and Kit.borderDistance(rules.border, x, z) < 1
				and hasRoom(rules, x, z, footprint)
				and Kit.isFree(rules, x, z, math.min(footprint, 2.5), group.spotId)
			then
				local frame = Kit.propFrame(context, template, x, z, scale, rng:NextNumber(0, 2 * math.pi), rng)
				local palette = Kit.shade(group.palettes[(index - 1) % #group.palettes + 1], rng)
				Kit.prop(context, parent, template, string.format("%s_%02d", group.name, index), frame, scale, palette)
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
		Kit.warn(context, `{group.name}: no room for {missing} of {group.count}`)
	end
end

-- Border decor along all sides of one kind: small clusters in even steps, and a few groups of large pieces.
export type EdgeLayer = {
	template: string,
	perCluster: number,
	scaleMin: number,
	scaleMax: number,
	from: number, -- distance from the border line, negative = inside
	to: number,
	palettes: { Palette },
}

export type EdgeGroups = {
	template: string,
	alternate: string, -- the second piece of every group
	count: number, -- groups
	lowTop: number, -- sides with a border hill up to this height get the sizes `low`, higher ones `high`
	low: { number },
	high: { number },
	from: number,
	to: number,
	palettes: { Palette },
}

local CLUSTER_RADIUS = 6
local GROUP_RADIUS = 9

type Side = { from: Vector2, to: Vector2, outward: Vector2, length: number, top: number }
type Edge = { kind: string, sides: { Side }, total: number, numbers: { [string]: number } }

local function edgeOf(border: { BorderPoint }, kind: string): Edge
	local sides: { Side } = {}
	local total = 0
	for index, point in border do
		if point.kind == kind then
			local after = border[index % #border + 1]
			local from, to = Vector2.new(point.x, point.z), Vector2.new(after.x, after.z)
			local along = (to - from).Unit
			local outward = Vector2.new(along.Y, -along.X)
			local middle = (from + to) / 2 + outward
			if insideBorder(border, middle.X, middle.Y) then
				outward = -outward
			end
			local length = (to - from).Magnitude
			table.insert(sides, { from = from, to = to, outward = outward, length = length, top = point.top })
			total += length
		end
	end
	return { kind = kind, sides = sides, total = total, numbers = {} }
end

-- The side at this distance along the edge, and how far along the side it is.
local function sideAt(edge: Edge, distance: number): (Side, number)
	local left = distance
	for index, side in edge.sides do
		if left <= side.length or index == #edge.sides then
			return side, left
		end
		left -= side.length
	end
	error("a border kind without sides")
end

type EdgePiece = {
	template: string,
	scale: number,
	center: number, -- distance along the edge
	spread: number,
	from: number,
	to: number,
	palettes: { Palette },
	palette: number?, -- default: in turn
}

local function placeOnEdge(context: Context, parent: Instance, edge: Edge, item: EdgePiece, rules: Rules, rng: Random): boolean
	local footprint = Kit.footprint(item.template, item.scale)
	for _ = 1, TRIES do
		local along = math.clamp(item.center + rng:NextNumber(-item.spread, item.spread), 0, edge.total)
		local out = rng:NextNumber(item.from, item.to)
		local side, distance = sideAt(edge, along)
		local point = side.from + (side.to - side.from).Unit * distance + side.outward * out
		if hasRoom(rules, point.X, point.Y, footprint) and Kit.isFree(rules, point.X, point.Y, math.min(footprint, 2.5)) then
			local number = (edge.numbers[item.template] or 0) + 1
			edge.numbers[item.template] = number
			local name = string.format("%s_%s_%02d", edge.kind, string.sub(item.template, 3), number)
			local yaw = rng:NextNumber(0, 2 * math.pi)
			local frame = Kit.propFrame(context, item.template, point.X, point.Y, item.scale, yaw, rng)
			local palette = item.palettes[((item.palette or number) - 1) % #item.palettes + 1]
			Kit.prop(context, parent, item.template, name, frame, item.scale, Kit.shade(palette, rng), out > 0)
			Kit.occupy(rules, point.X, point.Y, footprint)
			return true
		end
	end
	return false
end

function Kit.edge(
	context: Context,
	parent: Instance,
	border: { BorderPoint },
	kind: string,
	clusterSpacing: number,
	layers: { EdgeLayer },
	rules: Rules,
	rng: Random
)
	local edge = edgeOf(border, kind)
	local clusters = math.round(edge.total / clusterSpacing)
	local spacing = edge.total / clusters
	local missing = 0
	for cluster = 1, clusters do
		local center = (cluster - 0.5 + rng:NextNumber(-0.28, 0.28)) * spacing
		for layerIndex, layer in layers do
			for index = 1, layer.perCluster do
				local item: EdgePiece = {
					template = layer.template,
					scale = layer.scaleMin + (layer.scaleMax - layer.scaleMin) * rng:NextNumber() ^ 1.4,
					center = center,
					spread = if layerIndex == 1 and index == 1 then 1 else CLUSTER_RADIUS,
					from = layer.from,
					to = layer.to,
					palettes = layer.palettes,
				}
				if not placeOnEdge(context, parent, edge, item, rules, rng) then
					missing += 1
				end
			end
		end
	end
	if missing > 0 then
		Kit.warn(context, `{kind}: no room for {missing} pieces`)
	end
end

-- Groups of large, medium and small pieces with wide gaps between them. Call it before Kit.edge.
function Kit.edgeGroups(
	context: Context,
	parent: Instance,
	border: { BorderPoint },
	kind: string,
	spec: EdgeGroups,
	rules: Rules,
	rng: Random
)
	local edge = edgeOf(border, kind)
	local spacing = edge.total / spec.count
	for group = 1, spec.count do
		local center = (group - 0.5 + rng:NextNumber(-0.08, 0.08)) * spacing
		local side = sideAt(edge, center)
		for index, scale in if side.top <= spec.lowTop then spec.low else spec.high do
			local item: EdgePiece = {
				template = if index == 2 then spec.alternate else spec.template,
				scale = scale,
				center = center,
				spread = if index == 1 then 1 else GROUP_RADIUS,
				from = spec.from,
				to = spec.to,
				palettes = spec.palettes,
				palette = group + (if index == 3 then 1 else 0), -- two of one colour, the smallest in the next
			}
			if not placeOnEdge(context, parent, edge, item, rules, rng) then
				Kit.warn(context, `{kind}: no room for piece {index} of group {group}`)
			end
		end
	end
end

-- Lamps at fixed places beside the paths. Call it before scattering.
function Kit.pathLamps(context: Context, parent: Instance, places: { Vector2 }, palette: Palette, rules: Rules, rng: Random)
	for index, place in places do
		if not Kit.isFree(rules, place.X, place.Y, 0.5) then
			Kit.warn(context, `path lamp {index} stands in the way`)
		end
		local frame = Kit.propFrame(context, "T_PathLamp", place.X, place.Y, 1, 0, rng)
		Kit.prop(context, parent, "T_PathLamp", string.format("PathLamp_%02d", index), frame, 1, palette)
		Kit.occupy(rules, place.X, place.Y, 1.5)
	end
end

-- Ambient zones and stats ----------------------------------------------------

export type AmbientZone = { id: string, x: number, y: number, z: number, radius: number }

function Kit.ambientZones(context: Context, list: { AmbientZone })
	local folder = Kit.folder(context.container, "AmbientZones")
	for index, zone in list do
		local position = context.origin + Vector3.new(zone.x, zone.y, zone.z)
		local part = Kit.carrier(folder, string.format("AmbientZone_%02d", index), CFrame.new(position))
		part:SetAttribute("AmbientId", zone.id)
		part:SetAttribute("Radius", zone.radius)
	end
end

-- Estimates from docs/welt/README.md, section 10. Measure one of each in Studio before trusting the sum.
local TRIANGLES = { Block = 12, Wedge = 8, Cylinder = 120, Ball = 500, Egg = 500 }

function Kit.stats(context: Context): Stats
	local stats: Stats = {
		instances = 1,
		parts = 0,
		meshes = 0,
		lights = 0,
		effects = 0,
		unions = 0,
		unionTriangles = 0,
		triangles = 0,
		trianglesByShape = {},
		warnings = context.warnings,
	}
	for _, instance in context.container:GetDescendants() do
		stats.instances += 1
		if instance:IsA("Light") then
			stats.lights += 1
		elseif instance:IsA("Beam") or instance:IsA("ParticleEmitter") then
			stats.effects += 1
		elseif instance:IsA("SpecialMesh") then
			stats.meshes += 1
		elseif instance:IsA("BasePart") then
			stats.parts += 1
			if not instance.Anchored then
				Kit.warn(context, `{instance:GetFullName()} is not anchored`)
			end
			if instance:IsA("PartOperation") then
				stats.unions += 1
				stats.unionTriangles += instance.TriangleCount
				stats.triangles += instance.TriangleCount
			elseif instance.Transparency < 1 then
				local shape = "Block"
				if instance:FindFirstChildOfClass("SpecialMesh") then
					shape = "Egg"
				elseif instance:IsA("Part") then
					shape = instance.Shape.Name
				end
				local triangles = TRIANGLES[shape] or TRIANGLES.Block
				stats.triangles += triangles
				stats.trianglesByShape[shape] = (stats.trianglesByShape[shape] or 0) + triangles
			end
		end
	end
	return stats
end

return table.freeze(Kit)
