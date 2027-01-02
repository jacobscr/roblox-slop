--!strict
-- Shared building pieces for all landing sites. Edit mode only: a site module (pompom_meadow, ...) calls
-- these functions with its own numbers. Measurements: docs/welt/README.md.
--
-- WHAT THE CLIENT MOVES (src/client/Controllers/AmbientController.luau). Nothing here is animated by the server.
--   Tag SP_Sway           Model or part, also a union. Attribute Sway = "plant" (swings around its pivot) or "float"
--                         (bobs on water). Attribute Turn = true: the plant turns towards the player.
--                         Models with Turn (giant flowers) turn glassy while the camera is inside them.
--   Tag SP_Glow           BasePart that becomes Neon at night and during weather. Attribute NightColor (Color3).
--   Tag SP_LandmarkMove   BasePart of the landmark that breathes. Model attributes on Landmark:
--                         BreathHeight (studs above the pivot), BreathAmount (0.02 = 2 %), BreathSeconds.
--   Tag SP_BubbleVent     BasePart, bubbles rise from its top.
--   Tag SP_DriftBubble    Large glass bubble that rises slowly from DriftLow to DriftHigh (attributes, world height)
--                         and starts again at the bottom.
--   Tag SP_Backdrop       Model Backdrop; LightingController hides it while another site is shown.
--   Kiosk/Pip             Model. Parts with the attribute PipHead = true turn to the player together,
--                         EyeLeft and EyeRight blink. The pivot is on the ground, front is -Z.
--   Spots/<id>/Ring       RingDash_01 .. in running order, always Neon. Attribute NightColor.
--   Spots/<id>/Beacon     Beams "Column_01" .. "Column_16", nested; BillboardGui "Symbol" (smaller on low screens) and
--                         "NameTag" (both hidden while the player stands in the ring); PointLight "SpotLight".
--   AmbientZones/*        invisible parts with the attributes AmbientId and Radius, for looping sounds.
--   Rocket/Visual         the look of one rocket level (attribute RocketLevel); Hitbox and PromptPart stay.
--   IndexBoard/PageRight/PageGui/Progress and PageLeft/PageGui/Grid   text the UI may fill per player.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")
local MaterialService = game:GetService("MaterialService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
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
export type Path = {
	name: string,
	width: number, -- for stepping stones the room they need
	points: { Vector2 },
	stones: boolean?, -- single stepping stones instead of a closed path
}
export type Shape =
	{ kind: "mound", x: number, z: number, rx: number, rz: number, height: number }
	| { kind: "plateau", x: number, z: number, rx: number, rz: number, top: number, edge: number }
	| { kind: "ramp", x1: number, z1: number, y1: number, x2: number, z2: number, y2: number, width: number }
	-- Mountain range along a line; y of the points = height of the crest. `slope` studs down per stud, `rough` in studs.
	| { kind: "ridge", points: { Vector3 }, slope: number, rough: number?, sharp: boolean? } -- sharp: gullies and edges instead of humps
	-- Gorge along a line; y of the points = its floor. `edge`: width of the walls, small = steep.
	| { kind: "canyon", points: { Vector3 }, width: number, edge: number }
export type TerrainLook = { slot: number, material: Enum.Material, variant: string, studsPerTile: number, color: Color3 }
export type TerrainSpec = {
	base: number,
	discY: number,
	seed: number,
	shapes: { Shape },
	border: { BorderPoint },
	-- slot 23..63 of the terrain, never shared between sites. The path look is for Kit.paths, see there.
	-- cave: the walls of `caves`. Other names are for `zones`.
	slots: { [string]: TerrainLook },
	-- Only for large sites:
	half: number?, -- half width of the terrain box, default 160
	top: number?, -- highest voxel, default 48
	steep: number?, -- slopes from here on look like cliffs at any height; default: only far down at the cloud edge
	zones: { TerrainZone }?, -- other ground tones, later ones win
	caves: { Cave }?,
	strata: number?, -- studs per rock layer: cliffs change between the slots "slope" and "band"
	plain: boolean?, -- the slots use the built-in material itself, without a painted variant
	solids: ((x: number, z: number) -> ((y: number) -> (number, string))?)?, -- cliffs, arches, islands: Landforms.solids
}
-- An ellipse with a frayed edge, or everything lower than `below`.
export type TerrainZone =
	{ slot: string, x: number, z: number, rx: number, rz: number, edge: number }
	| { slot: string, below: number }
-- Hollows in the ground. Heights are those of the floor.
export type Cave =
	{ kind: "dome", x: number, z: number, floor: number, rx: number, ry: number, rz: number, grow: number? }
	| { kind: "tunnel", points: { Vector3 }, width: number, height: number }
	| { kind: "shaft", x: number, z: number, radius: number, from: number, to: number }
export type Context = {
	origin: Vector3,
	container: Folder,
	warnings: { string },
	rayParams: RaycastParams,
	contacts: Folder, -- see Kit.contact
	pending: number, -- instances created since the last task.wait()
	ceiling: number, -- local height from which Kit.ground looks down; lower it to build inside a cave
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
	hidden: boolean?, -- no light column; players have to find it
}
export type Circle = { x: number, z: number, radius: number }
export type Rules = {
	border: { BorderPoint },
	paths: { Path },
	circles: { Circle }, -- pad, kiosk, book, signs: already with their margin
	spots: { SpotSpec },
	placed: { Circle }, -- grows while decorating
	view: View?,
}
-- Trees behind `target`, seen from `eye`, get these colours, so that the outline of the target stays readable.
export type View = { eye: Vector2, target: Vector2, degrees: number, palettes: { Palette } }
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
	facing: { yaw: number, spread: number }?, -- degrees; default: any direction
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
Kit.GOLD_NIGHT = rgb(170, 120, 45) -- the same gold as Neon
Kit.INK = rgb(74, 62, 112)
Kit.CREAM = rgb(255, 246, 232)
Kit.PAPER = rgb(255, 250, 240)
Kit.WHITE = rgb(255, 255, 255)
Kit.MINT = rgb(122, 226, 196)

local GOLD, GOLD_NIGHT = Kit.GOLD, Kit.GOLD_NIGHT
local INK, CREAM, PAPER, WHITE, MINT = Kit.INK, Kit.CREAM, Kit.PAPER, Kit.WHITE, Kit.MINT

local FONT = Font.new("rbxasset://fonts/families/JosefinSans.json", Enum.FontWeight.SemiBold) -- the one of the interface, "Klare Sicht"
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

local function styled(part: BasePart, name: string, size: Vector3, cframe: CFrame, color: Color3, look: Look)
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
local function combine(operation: Operation, parts: { BasePart }, precise: boolean?, hull: boolean?): BasePart
	local options = {
		CollisionFidelity = if hull then Enum.CollisionFidelity.Hull else Enum.CollisionFidelity.Box,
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

local HALF_SIDE = CFrame.Angles(0, math.pi / 24, 0) -- cylinders have 24 sides

-- Lying ring. With `from` or `to` only the piece between these two z values stays.
function Kit.ring(outer: number, inner: number, height: number, from: number?, to: number?, precise: boolean?): string
	local key = `Ring {outer} {inner} {height} {from or "-"} {to or "-"}`
	return define(key, 60, function(): BasePart
		local parts: { BasePart } = {
			raw("Upright", Vector3.new(outer, height, outer), CFrame.identity),
			raw("Upright", Vector3.new(inner, height * 2, inner), CFrame.identity),
			raw("Upright", Vector3.new(inner, height * 2, inner), HALF_SIDE),
		}
		-- Two cylinders, one turned by half a side: twice as many corners, so large rings look round.
		local turned = raw("Upright", Vector3.new(outer, height, outer), HALF_SIDE)
		parts[1] = combine("union", { parts[1], turned }, precise) :: any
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

-- An egg for a fraction of the triangles: crossed cylinders, their creases are shaded away. From above it is a square
-- with soft corners, which nobody sees on a blade.
local function rawPuff(size: Vector3, at: CFrame): BasePart
	local parts: { BasePart } = {
		raw("Front", Vector3.new(1, 1, 1.4), CFrame.identity),
		raw("Side", Vector3.new(1.4, 1, 1), CFrame.identity),
	}
	local puff = combine("intersect", parts)
	puff.Size *= puff.CFrame:VectorToObjectSpace(size):Abs()
	puff.CFrame = at * puff.CFrame.Rotation
	return puff
end

define("Puff", 100, function(): BasePart
	return rawPuff(Vector3.one, CFrame.identity)
end)

local function onCircle(radius: number, degrees: number): CFrame
	local angle = math.rad(degrees)
	return CFrame.new(-radius * math.sin(angle), 0, -radius * math.cos(angle))
end

-- Three soft blades of different height: one upright, two that lean out.
local TUFT = {
	{ size = Vector3.new(0.55, 2.2, 0.55), yaw = 0, lean = 0 },
	{ size = Vector3.new(0.5, 1.7, 0.5), yaw = 75, lean = 18 },
	{ size = Vector3.new(0.45, 1.3, 0.45), yaw = -115, lean = 25 },
}
define("Tuft", 100, function(): BasePart
	local parts: { BasePart } = {}
	for _, blade in TUFT do
		local side = if blade.lean == 0 then 0 else 0.3
		local foot = CFrame.Angles(0, math.rad(blade.yaw), 0) * CFrame.new(side, -0.3, 0)
		local at = foot * CFrame.Angles(0, 0, math.rad(-blade.lean)) * CFrame.new(0, blade.size.Y / 2, 0)
		table.insert(parts, rawPuff(blade.size, at))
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
	return combine("union", { rawBall(4, 0, 0.9, 0), rawBall(3.2, 2, 0.5, 0.5) })
end)
define("TreeSkirt", 40, function(): BasePart
	return combine("union", { rawBall(5, 2.6, 7.6, 0.5), rawBall(4.4, -2.4, 8, -0.6) })
end)

-- Flat pill, 1.7 long. It only ever glows, so nobody sees that its edge is not round.
define("Dash", 60, function(): BasePart
	local round = Vector3.new(0.8, 0.5, 0.8)
	return combine("union", {
		raw("Block", Vector3.new(0.9, 0.5, 0.8), CFrame.identity),
		raw("Upright", round, CFrame.new(-0.45, 0, 0)),
		raw("Upright", round, CFrame.new(0.45, 0, 0)),
	})
end)

-- Radius 1, flat side down at y 0. Stretch it into any dome.
define("HalfBall", 40, function(): BasePart
	return combine("subtract", { rawBall(2, 0, 0, 0), raw("Block", Vector3.new(3, 2, 3), CFrame.new(0, -1, 0)) })
end)

define("SolidDome", 40, function(): BasePart -- the same, but players can walk on it
	return combine("subtract", { rawBall(2, 0, 0, 0), raw("Block", Vector3.new(3, 2, 3), CFrame.new(0, -1, 0)) }, false, true)
end)

-- Hollow at the top. Radius 1, the rim of the hole at 0.89.
define("Vent", 40, function(): BasePart
	return combine("subtract", { rawBall(2, 0, 0, 0), raw("Upright", Vector3.new(0.9, 1, 0.9), CFrame.new(0, 0.8, 0)) })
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

local function rounded(gui: GuiObject, radius: UDim)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = radius
	corner.Parent = gui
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

-- The one way to write on a sign (rules: docs/STIL.md, Schilder). Writing on the front (-Z) of a thin block and nowhere else,
-- picture and text as one group in the middle of the free face, the same margin left and right, never cut off.
-- The light of the place falls on it: at night it is as dark as the board. Returns the gui so that callers can add more.
export type Writing = {
	icon: string?, -- name of a line icon left of the text (Shared/Config/LineIcons), in the colour of the writing
	size: number?, -- height of the line in studs; smaller if the text would not fit
	room: number?, -- share of the face that may be written on, 0.88
}

local lineIcons: any, lineSheet: string? = nil, nil
-- Puts a line icon of the interface into an image. Before the picture is uploaded it stays empty.
function Kit.lineIcon(image: ImageLabel, name: string, color: Color3): boolean
	if lineIcons == nil then -- copies: in Edit `require` keeps the first version of a module for good
		local config = game:GetService("ReplicatedStorage").StarPals.Shared.Config
		lineSheet, lineIcons = (require :: any)(config.PaintIds:Clone()).lines.ui, (require :: any)(config.LineIcons:Clone())
	end
	local sheet, icons = lineSheet, lineIcons
	local index = icons.index[name]
	if sheet == nil or index == nil then
		return false
	end
	image.Image = string.match(sheet, "^rbxassetid://%d+") or ""
	image.ImageRectOffset = Vector2.new(index % icons.columns, math.floor(index / icons.columns)) * icons.cell
	image.ImageRectSize = Vector2.one * icons.cell
	image.ImageColor3 = color
	return true
end

function Kit.sign(part: BasePart, guiName: string, labelName: string, text: string, color: Color3, writing: Writing?): SurfaceGui
	local how: Writing = writing or {}
	local gui = Instance.new("SurfaceGui")
	gui.Name = guiName
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = PIXELS_PER_STUD
	gui.LightInfluence, gui.Brightness = 1, 1
	gui.AlwaysOnTop = false
	gui.MaxDistance = 200

	local room = how.room or 0.88
	local wide, high = part.Size.X * room * PIXELS_PER_STUD, part.Size.Y * room * PIXELS_PER_STUD
	local lines = #string.split(text, "\n")
	local height = math.min((how.size or 99) * PIXELS_PER_STUD, high / lines, 100) -- 100 is the largest letter Roblox draws
	local gap, picture = 0.16, if how.icon then 1.05 else 0 -- in lines
	local params = Instance.new("GetTextBoundsParams")
	params.Text, params.Font, params.Size, params.Width = text, FONT, 100, 1e4
	local done, bounds = pcall(TextService.GetTextBoundsAsync, TextService, params)
	local long = if done then bounds.X / 100 else 0.6 * #text -- in lines
	height = math.floor(math.min(height, wide / (long + (if how.icon then picture + gap else 0))))

	local group = Instance.new("Frame")
	group.Name = "Group"
	group.BackgroundTransparency = 1
	group.Size = UDim2.fromScale(1, 1)
	local list = Instance.new("UIListLayout")
	list.FillDirection, list.SortOrder = Enum.FillDirection.Horizontal, Enum.SortOrder.LayoutOrder
	list.HorizontalAlignment, list.VerticalAlignment = Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Center
	list.Padding = UDim.new(0, math.floor(height * gap))
	list.Parent = group
	if how.icon then
		local image = Instance.new("ImageLabel")
		image.Name = "Picture"
		image.BackgroundTransparency, image.LayoutOrder = 1, 1
		image.Size = UDim2.fromOffset(height * picture, height * picture)
		Kit.lineIcon(image, how.icon :: string, color)
		image.Parent = group
	end
	local label = textLabel(labelName, text, color)
	label.TextScaled, label.TextWrapped, label.TextSize, label.LayoutOrder = false, false, height, 2
	label.Size = UDim2.fromOffset(math.ceil(long * height) + 2, math.ceil(height * lines))
	label.Parent = group
	group.Parent = gui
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
	params.FilterDescendantsInstances = { Workspace.Terrain :: Instance }
	local contacts = Kit.folder(container, "Contacts")
	return { origin = origin, container = container, warnings = {}, rayParams = params, contacts = contacts, pending = 0, ceiling = 120 }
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
	local from = context.origin + Vector3.new(x, context.ceiling, z)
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
		elseif shape.kind == "ridge" then
			local crest = -math.huge
			for index = 1, #shape.points - 1 do
				local a, b = shape.points[index], shape.points[index + 1]
				local side, t = segmentDistance(x, z, a.X, a.Z, b.X, b.Z)
				-- round at the top, then even, then running out softly
				crest = math.max(crest, a.Y + (b.Y - a.Y) * t - shape.slope * (math.sqrt(side * side + 36) - 6))
			end
			local rough = shape.rough or 0
			if shape.sharp then
				local big, small = math.abs(math.noise(x / 58, z / 58, spec.seed + 2)), math.abs(math.noise(x / 24, z / 24, spec.seed + 4))
				crest += (0.35 - 1.5 * big - 0.6 * small) * rough
			else
				crest += (math.noise(x / 31, z / 31, spec.seed + 2) + 0.5 * math.noise(x / 13, z / 13, spec.seed + 4)) * rough
			end
			local over = crest - height
			height += if over > 8 then over else math.max(over + 8, 0) ^ 2 / 32
		elseif shape.kind == "canyon" then
			local nearest, floor = math.huge, 0
			for index = 1, #shape.points - 1 do
				local a, b = shape.points[index], shape.points[index + 1]
				local side, t = segmentDistance(x, z, a.X, a.Z, b.X, b.Z)
				if side < nearest then
					nearest, floor = side, a.Y + (b.Y - a.Y) * t
				end
			end
			nearest += math.noise(x / 15, z / 15, spec.seed + 6) * 5
			height += (math.min(floor, height) - height) * (1 - smoothstep(shape.width / 2, shape.width / 2 + shape.edge, nearest))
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

local SLOPE_BELOW = -2 -- the cliff look belongs to the cloud edge; on hills it leaves blurred spots

local SLOPE_FAR = 1.7 -- hills reach about 1.2 plus noise, the cloud edge 2.5
local CAVE_SHELL = 6 -- studs of rock around a cave
local CAVE_GROW = 1.5 -- the rendered walls come out that much closer than the written ones

-- Distance to the wall of the nearest cave, negative inside.
local function caveDistance(caves: { Cave }, x: number, y: number, z: number): number
	local nearest = math.huge
	for _, cave in caves do
		local distance = math.huge
		if cave.kind == "dome" then
			local grow = cave.grow or 0 -- room behind a lining
			local rx, ry, rz = cave.rx + grow, cave.ry + math.min(grow, 1), cave.rz + grow
			local dx, dy, dz = (x - cave.x) / rx, (y - cave.floor) / ry, (z - cave.z) / rz
			local wall = (math.sqrt(dx * dx + dy * dy + dz * dz) - 1) * math.min(rx, ry, rz)
			distance = math.max(wall, cave.floor - y)
		elseif cave.kind == "shaft" then
			local wall = math.sqrt((x - cave.x) ^ 2 + (z - cave.z) ^ 2) - cave.radius
			distance = math.max(wall, cave.from - y, y - cave.to)
		else
			for index = 1, #cave.points - 1 do
				local a, b = cave.points[index], cave.points[index + 1]
				local side, t = segmentDistance(x, z, a.X, a.Z, b.X, b.Z)
				local floor = a.Y + (b.Y - a.Y) * t
				local radius = cave.width / 2
				local over = math.max(y - floor - (cave.height - radius), 0) -- above this height the walls bend to an arch
				local wall = math.sqrt(side * side + over * over) - radius
				distance = math.min(distance, math.max(wall, floor - y))
			end
		end
		nearest = math.min(nearest, distance)
	end
	return nearest
end

Kit.caveDistance = caveDistance

local function groundSlot(spec: TerrainSpec, x: number, z: number, height: number): number
	local slot = spec.slots.ground.slot
	for _, zone in spec.zones or {} do
		if zone.below then
			if height < zone.below then
				slot = spec.slots[zone.slot].slot
			end
		else
			local d = math.sqrt(((x - zone.x) / zone.rx) ^ 2 + ((z - zone.z) / zone.rz) ^ 2)
			local outside = (d - 1) * math.min(zone.rx, zone.rz)
			if outside < math.noise(x / 9, z / 9, spec.seed + 0.5) * zone.edge then
				slot = spec.slots[zone.slot].slot
			end
		end
	end
	return slot
end

local function surfaceMaterial(spec: TerrainSpec, x: number, z: number, height: number): number
	if height >= SLOPE_BELOW and spec.steep == nil then
		return groundSlot(spec, x, z, height)
	end
	local alongX = math.abs((Kit.heightAt(spec, x + 2, z)) - height)
	local alongZ = math.abs((Kit.heightAt(spec, x, z + 2)) - height)
	if math.max(alongX, alongZ) / 2 > (spec.steep or SLOPE_FAR) then
		return spec.slots.slope.slot
	end
	return groundSlot(spec, x, z, height)
end

-- Overwrites the whole terrain box of the site, so nothing has to be cleared before.
function Kit.terrain(context: Context, spec: TerrainSpec)
	local terrain = Workspace.Terrain :: Terrain
	terrain.Decoration = false -- grass blades would hide rings, flowers and small aliens
	-- Every site owns its slots, so one site can never recolour another. The variants carry the painted
	-- textures (Config/PaintIds, private images); without them the plain material shows in the same tint.
	for _, look in spec.slots do
		if spec.plain then
			terrain:SetMaterialSlot(look.slot, look.material, "", look.color)
			continue
		end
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
	local halfWidth, caves = spec.half or HALF_WIDTH, spec.caves
	local rockBelow = if spec.steep then math.huge else SLOPE_BELOW
	local bottom = math.floor((spec.discY - 8) / VOXEL) * VOXEL
	local sizeX, sizeY = halfWidth * 2 // VOXEL, ((spec.top or TOP) - bottom) // VOXEL

	for stripe = 0, halfWidth * 2 // (VOXEL * STRIPE) - 1 do
		local fromZ = -halfWidth + stripe * STRIPE * VOXEL
		local materials, occupancy = newGrid(sizeX, sizeY), newGrid(sizeX, sizeY)
		for i = 1, sizeX do
			local x = -halfWidth + (i - 0.5) * VOXEL
			for k = 1, STRIPE do
				local z = fromZ + (k - 0.5) * VOXEL
				local height = Kit.heightAt(spec, x, z)
				local surface = surfaceMaterial(spec, x, z, height)
				local raw = height - SURFACE_OFFSET
				local solid = spec.solids and spec.solids(x, z)
				for j = 1, sizeY do
					local low = bottom + (j - 1) * VOXEL
					local fill = math.clamp((raw - low) / VOXEL, 0, 1)
					local material = if fill <= 0
						then 0
						elseif low + VOXEL < math.min(raw - 6, rockBelow) then spec.slots.slope.slot
						else surface
					if spec.strata and material == spec.slots.slope.slot then
						local tilt = x * 0.09 + z * 0.04 + math.noise(x / 46, z / 46, spec.seed) * 14 + math.noise(x / 14, low / 20, z / 14) * 4
						if math.noise((low + tilt) / spec.strata, spec.seed, 0.5) > 0.16 then
							material = spec.slots.band.slot
						end
					end
					if solid then
						local distance, name = solid(low + VOXEL / 2 + SURFACE_OFFSET)
						local more = math.clamp(0.5 - distance / VOXEL, 0, 1)
						if more > fill then
							fill, material = more, (spec.slots[name] or spec.slots.slope).slot
						end
					end
					if caves and fill > 0 then
						local wall = caveDistance(caves, x, low + VOXEL / 2, z) - CAVE_GROW
						if wall < CAVE_SHELL then
							fill = math.min(fill, math.clamp(wall / VOXEL + 0.5, 0, 1))
							material = if fill <= 0 then 0 elseif height > 4 then spec.slots.cave.slot else material
						end
					end
					occupancy[i][j][k] = fill
					materials[i][j][k] = material
				end
			end
		end
		local corner = context.origin + Vector3.new(-halfWidth, bottom, fromZ)
		local region = Region3.new(corner, corner + Vector3.new(sizeX, sizeY, STRIPE) * VOXEL)
		terrain:WriteVoxelChannels(region, VOXEL, { SolidMaterialIndex = materials, SolidOccupancy = occupancy })
		task.wait()
	end
end

-- Paths ------------------------------------------------------------------------

local PATH_SPACING = 0.35 -- distance between two plates as a share of the path width
local PATH_GROUP = 24 -- plates in one union
local PATH_BEND = 0.9 -- how far before and after a corner the bend begins, as a share of the path width
local PATH_BEND_STEPS = 6
local PATH_FLAT = 0.2 -- a union is one plane; it ends where the ground leaves that plane by more than this
local PATH_RIM = 0.5
local PATH_RIM_DROP = 0.08
local PATH_LIFT = 0.12
local PATH_LIFT_FLAT = 0.02 -- on level ground: above the highest bump, small bumps need no higher plate
local STONE_MIN, STONE_MAX = 4.5, 5.5
local STONE_GAP_MIN, STONE_GAP_MAX = 1.5, 2
local STONE_WOBBLE = 0.4
local CONTACT_HEIGHT = 0.06
local CONTACT_FLAT = 0.94
local CONTACT_COLOR = rgb(74, 176, 158)

type Plane = { x: number, y: number, z: number, slopeX: number, slopeZ: number, high: number, low: number }
type Plate = {
	x: number,
	z: number,
	diameter: number,
	bend: boolean, -- the path turns or ends here, so it needs a round plate
	joint: number?, -- the next union begins here; the way it goes on, as a yaw
	tip: boolean?, -- first or last plate of the path, always round
}

-- How far the ground around the plate rises above its plane.
local function bulge(context: Context, frame: CFrame, radius: number): number
	local highest = 0
	for index = 1, 24 do -- fewer would miss a bump between two points
		local angle = index / 24 * 2 * math.pi
		local edge = frame * Vector3.new(math.sin(angle) * radius, 0, math.cos(angle) * radius)
		local position = Kit.ground(context, edge.X - context.origin.X, edge.Z - context.origin.Z)
		highest = math.max(highest, position.Y - edge.Y)
	end
	return highest
end

-- The plane that fits the ground under these plates best. `high` and `low`: how far the ground leaves it.
local function fitPlane(context: Context, plates: { Plate }): Plane
	local points: { Vector3 } = {}
	local sum = Vector3.zero
	for _, plate in plates do
		for index = 0, 8 do -- the middle and eight points on the edge
			local reach = if index == 0 then 0 else plate.diameter / 2
			local angle = index / 8 * 2 * math.pi
			local point = Kit.ground(context, plate.x + math.sin(angle) * reach, plate.z + math.cos(angle) * reach)
			table.insert(points, point)
			sum += point
		end
	end
	local middle = sum / #points
	local xx, xz, zz, xy, zy = 0, 0, 0, 0, 0
	for _, point in points do
		local offset = point - middle
		xx += offset.X * offset.X
		xz += offset.X * offset.Z
		zz += offset.Z * offset.Z
		xy += offset.X * offset.Y
		zy += offset.Z * offset.Y
	end
	local scale = xx * zz - xz * xz
	local slopeX, slopeZ = (xy * zz - zy * xz) / scale, (zy * xx - xy * xz) / scale
	local high, low = 0, 0
	for _, point in points do
		local offset = point - middle
		local rest = offset.Y - slopeX * offset.X - slopeZ * offset.Z
		high, low = math.max(high, rest), math.min(low, rest)
	end
	return { x = middle.X, y = middle.Y, z = middle.Z, slopeX = slopeX, slopeZ = slopeZ, high = high, low = low }
end

local function roundPlate(parent: Instance, name: string, diameter: number, frame: CFrame, top: number, color: Color3): Part
	local part = Kit.part(parent, name, "Upright", Vector3.new(diameter, 1.2, diameter), frame * CFrame.new(0, top - 0.6, 0), color)
	part.CastShadow = false
	return part
end

local function yawBetween(a: Plate, b: Plate): number
	return math.atan2(a.x - b.x, a.z - b.z)
end

-- The path with round corners.
local function bentPoints(path: Path): { { place: Vector2, bend: boolean } }
	local points = path.points
	local result = { { place = points[1], bend = true } }
	for index = 2, #points - 1 do
		local corner = points[index]
		local before, after = points[index - 1] - corner, points[index + 1] - corner
		local reach = math.min(path.width * PATH_BEND, before.Magnitude * 0.45, after.Magnitude * 0.45)
		local from, to = corner + before.Unit * reach, corner + after.Unit * reach
		for step = 0, PATH_BEND_STEPS do
			local along = step / PATH_BEND_STEPS
			table.insert(result, { place = from:Lerp(corner, along):Lerp(corner:Lerp(to, along), along), bend = true })
		end
	end
	table.insert(result, { place = points[#points], bend = true })
	return result
end

-- All plates in one plane and joined to one part, so there is no seam between them. A joint is only a short bar across
-- the path: on a hill the two planes drift apart quickly, a full plate would end in a step on the neighbour.
local function joinedPlates(context: Context, plates: { Plate }, plane: Plane, top: number, extra: number): BasePart
	local up = Vector3.new(-plane.slopeX, 1, -plane.slopeZ)
	local parts: { BasePart } = {}
	local function onPlane(x: number, z: number, yaw: number): CFrame
		local worldX, worldZ = context.origin.X + x, context.origin.Z + z
		local y = plane.y + plane.slopeX * (worldX - plane.x) + plane.slopeZ * (worldZ - plane.z)
		return Kit.alignUp(Vector3.new(worldX, y, worldZ), up, yaw) * CFrame.new(0, top - 0.6, 0)
	end
	for index, plate in plates do
		local width = plate.diameter + extra
		if plate.joint then
			local bar = Vector3.new(width, 1.2, plate.diameter / 2)
			table.insert(parts, raw("Block", bar, onPlane(plate.x, plate.z, plate.joint)))
		end
		if plate.bend and (plate.tip or not plate.joint) then
			table.insert(parts, raw("Upright", Vector3.new(width, 1.2, width), onPlane(plate.x, plate.z, 0)))
		end
		-- A straight bar to the next plate, so the edge is one line.
		local after = plates[index + 1]
		if after then
			local length = Vector2.new(plate.x - after.x, plate.z - after.z).Magnitude + 0.1
			local frame = onPlane((plate.x + after.x) / 2, (plate.z + after.z) / 2, yawBetween(plate, after))
			table.insert(parts, raw("Block", Vector3.new(width, 1.2, length), frame))
		end
	end
	local joined = if #parts > 1 then combine("union", parts) else parts[1]
	if joined:IsA("PartOperation") then
		joined.UsePartColor = true
		joined.SmoothingAngle = 60
	end
	return joined
end

-- `number` counts the unions of all paths together; returns the new count.
local function closedPath(
	context: Context,
	parent: Instance,
	path: Path,
	look: TerrainLook,
	rimColor: Color3,
	number: number
): number
	local plates: { Plate } = {}
	local bent = bentPoints(path)
	for index = 1, #bent - 1 do
		local from, to = bent[index], bent[index + 1]
		local steps = math.max(math.round((to.place - from.place).Magnitude / (path.width * PATH_SPACING)), 1)
		-- The next stretch begins with this end point, so only the last one adds it.
		for step = 0, if index == #bent - 1 then steps else steps - 1 do
			local place = from.place:Lerp(to.place, step / steps)
			table.insert(plates, { x = place.X, z = place.Y, diameter = path.width, bend = step == 0 or step == steps })
		end
	end

	plates[1].tip, plates[#plates].tip = true, true

	local first = 1
	while first <= #plates do
		local group = { plates[first] }
		local plane = fitPlane(context, group)
		for index = first + 1, math.min(first + PATH_GROUP - 1, #plates) do
			local longer = table.clone(group)
			table.insert(longer, plates[index])
			local wider = fitPlane(context, longer)
			if wider.high - wider.low > PATH_FLAT and #group > 1 then
				break
			end
			group, plane = longer, wider
		end
		local last = first + #group - 1
		if last == #plates - 1 then -- a single plate left over would lie there like a loose board
			table.insert(group, plates[#plates])
			last = #plates
		elseif last < #plates then
			while #group > 2 and plates[last].bend do -- a straight joint would stick out of a bend
				table.remove(group)
				last -= 1
			end
		end
		plane = fitPlane(context, group)
		if last < #plates then
			local here, after = plates[last], plates[last + 1]
			local yaw = yawBetween(here, after)
			here.joint, after.joint = yaw, yaw
		end
		first = last + 1
		number += 1
		-- Overlapping tops lie at the same height: they look the same, so nothing flickers. A step would show as a line.
		local flat = math.abs(plane.slopeX) + math.abs(plane.slopeZ) < 0.02
		local top = if flat then math.max(plane.high + PATH_LIFT_FLAT, PATH_LIFT) else plane.high + PATH_LIFT
		local rim = joinedPlates(context, group, plane, top - PATH_RIM_DROP, 2 * PATH_RIM)
		styled(rim, string.format("PathRim_%02d", number), rim.Size, rim.CFrame, rimColor, {})
		rim.CastShadow = false
		rim.Parent = parent
		local plate = joinedPlates(context, group, plane, top, 0)
		styled(plate, string.format("PathPlate_%02d", number), plate.Size, plate.CFrame, look.color, { material = look.material })
		plate.MaterialVariant = look.variant
		plate.CastShadow = false
		plate.Parent = parent
		Kit.breathe(context, 100) -- joining takes far longer than creating parts
	end
	return number
end

local function pointOnPath(path: Path, distance: number): (Vector2?, Vector2)
	local left = distance
	for index = 1, #path.points - 1 do
		local from, to = path.points[index], path.points[index + 1]
		local length = (to - from).Magnitude
		if left <= length then
			return from + (to - from) * (left / length), (to - from) / length
		end
		left -= length
	end
	return nil, Vector2.zero
end

-- Single stones, each lies on the ground by itself. The first one keeps its distance to the closed paths.
local function steppingStones(
	context: Context,
	parent: Instance,
	path: Path,
	closed: { Path },
	look: TerrainLook,
	rimColor: Color3,
	number: number,
	rng: Random
): number
	local distance = 0
	local diameter = rng:NextNumber(STONE_MIN, STONE_MAX)
	while true do
		local place, along = pointOnPath(path, distance)
		if place == nil then
			return number
		end
		local free = true
		for _, other in closed do
			free = free and pathDistance(other, place.X, place.Y) > (other.width + diameter) / 2 + PATH_RIM + STONE_GAP_MIN / 2
		end
		if not free then
			distance += 0.5
			continue
		end
		number += 1
		local spot = place + Vector2.new(-along.Y, along.X) * rng:NextNumber(-STONE_WOBBLE, STONE_WOBBLE)
		local position, normal = Kit.ground(context, spot.X, spot.Y)
		local frame = Kit.alignUp(position, normal, 0)
		local top = PATH_LIFT + math.min(bulge(context, frame, diameter / 2 + PATH_RIM * 0.7), 0.6)
		roundPlate(parent, string.format("StoneRim_%02d", number), diameter + 2 * PATH_RIM * 0.7, frame, top - PATH_RIM_DROP, rimColor)
		local stone = roundPlate(parent, string.format("PathStone_%02d", number), diameter, frame, top, look.color)
		stone.Material = look.material
		stone.MaterialVariant = look.variant
		local after = rng:NextNumber(STONE_MIN, STONE_MAX)
		distance += (diameter + after) / 2 + rng:NextNumber(STONE_GAP_MIN, STONE_GAP_MAX)
		diameter = after
	end
end

-- Round plates with a darker rim. Terrain can only change its material every 4 studs, which leaves a zigzag along
-- every path; the plates have the same soft edge at every graphics quality.
function Kit.paths(context: Context, parent: Instance, paths: { Path }, look: TerrainLook, rimColor: Color3, rng: Random)
	local closed: { Path } = {}
	for _, path in paths do
		if not path.stones then
			table.insert(closed, path)
		end
	end
	local unions, stones = 0, 0
	for _, path in paths do
		if path.stones then
			stones = steppingStones(context, parent, path, closed, look, rimColor, stones, rng)
		else
			unions = closedPath(context, parent, path, look, rimColor, unions)
		end
	end
	Kit.breathe(context, stones * 2)
end

-- A flat darker disc under something that stands on the ground. It ties the thing to the lawn like a soft shadow.
function Kit.contact(context: Context, x: number, z: number, diameter: number)
	local position, normal = Kit.ground(context, x, z)
	if normal.Y < CONTACT_FLAT then
		return -- on a hillside it looks like a hole
	end
	local frame = Kit.alignUp(position, normal, 0)
	local top = CONTACT_HEIGHT + math.min(bulge(context, frame, diameter / 2), 0.12)
	local name = string.format("Contact_%02d", #context.contacts:GetChildren() + 1)
	roundPlate(context.contacts, name, diameter, frame, top, CONTACT_COLOR)
end

-- Border and backdrop --------------------------------------------------------

function Kit.borderWalls(context: Context, parent: Instance, border: { BorderPoint }, low: number?, high: number?)
	local bottom, top = low or -20, high or 70
	for index, point in border do
		local after = border[index % #border + 1]
		local from = context.origin + Vector3.new(point.x, (bottom + top) / 2, point.z)
		local to = context.origin + Vector3.new(after.x, (bottom + top) / 2, after.z)
		local size = Vector3.new(2, top - bottom, (to - from).Magnitude + 2)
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

-- Flat clouds of three sizes on the edge of the ground disc. The edge lies 3 degrees below the horizon; without them
-- a strip of bare sky shows there. Together they are 1.24 times as wide as the edge is long, so no gap is left.
local RIM_CLOUDS = { -- one of four equal quarters
	Vector2.new(240, 112),
	Vector2.new(325, 146),
	Vector2.new(170, 92),
	Vector2.new(240, 108),
	Vector2.new(170, 96),
	Vector2.new(325, 138),
	Vector2.new(240, 116),
}
local RIM_CLOUD_LIFT = 30 -- height of their middle above the disc

function Kit.rimClouds(context: Context, model: Model, discY: number, colors: { Color3 }, discRadius: number?)
	local radius = discRadius or DISC_RADIUS
	local grow = radius / DISC_RADIUS
	local total = 0
	for _, size in RIM_CLOUDS do
		total += size.X
	end
	local passed, number = 0, 0
	for _ = 1, 4 do
		for _, size in RIM_CLOUDS do
			number += 1
			local angle = (passed + size.X / 2) / total * math.pi / 2
			passed += size.X
			local frame = CFrame.new(context.origin + Vector3.new(0, discY + RIM_CLOUD_LIFT, 0))
				* CFrame.Angles(0, angle, 0)
				* CFrame.new(0, 0, -(radius - 20))
			local color = colors[number % #colors + 1]
			local name = string.format("RimCloud_%02d", number)
			farPart(model, name, "Egg", Vector3.new(size.X, size.Y, size.X * 0.6) * grow, frame, color)
		end
	end
end

function Kit.groundDisc(context: Context, model: Model, discY: number, color: Color3, discRadius: number?)
	local center = context.origin + Vector3.new(0, discY - 2, 0)
	local disc = farPart(model, "GroundDisc", "Upright", Vector3.new(2 * DISC_RADIUS, 4, 2 * DISC_RADIUS), CFrame.new(center), color)
	if discRadius and discRadius > DISC_RADIUS then
		-- Parts end at 2048 studs, a mesh on top of one does not.
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Cylinder
		mesh.Scale = Vector3.new(1, discRadius / DISC_RADIUS, discRadius / DISC_RADIUS)
		mesh.Parent = disc
	end
	Kit.setPivot(model, disc, CFrame.new(context.origin))
end

-- Far hills. `color` is what the eye gets, haze included.
function Kit.silhouettes(context: Context, model: Model, list: { Silhouette }, color: Color3)
	for index, item in list do
		local position = context.origin + Vector3.new(item.x, item.y, item.z)
		farPart(model, string.format("Silhouette_%02d", index), "Ball", Vector3.one * item.diameter, CFrame.new(position), color)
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
	local frame = add("WindowFrame", "Front", Vector3.new(3, 3, 0.6), CFrame.new(0, 8, -3), GOLD) -- the rocket can be used
	Kit.glowsAtNight(frame, GOLD_NIGHT)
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
		local ball = Kit.part(model, `BollardLamp_0{index}`, "Ball", Vector3.one * 1.3, corner * CFrame.new(0, 3.1, 0), bright)
		Kit.glowsAtNight(ball, bright)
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
	local fur, glow = rgb(255, 250, 244), rgb(90, 200, 180)
	local neon: Look = { material = NEON }
	local function add(name: string, shape: ShapeName, size: Vector3, offset: CFrame, color: Color3, look: Look?): Part
		return Kit.part(model, name, shape, size, at * offset, color, look)
	end
	local function addHead(name: string, shape: ShapeName, size: Vector3, offset: Vector3, color: Color3, look: Look?, roll: number?)
		local frame = CFrame.new(offset) * CFrame.Angles(0, 0, math.rad(roll or 0))
		add(name, shape, size, frame, color, look):SetAttribute("PipHead", true)
	end

	local body = add("Body", "Egg", Vector3.new(2.6, 2.4, 2.2), CFrame.new(0, 2.6, 0), fur)
	add("BellyLight", "Egg", Vector3.new(0.7, 0.7, 0.2), CFrame.new(0, 2.7, -1.08), MINT)
	add("HoverRing", "Upright", Vector3.new(1.8, 0.2, 1.8), CFrame.new(0, 1.1, 0), MINT, { material = NEON, transparency = 0.4 })
	addHead("Head", "Egg", Vector3.new(3.4, 2.8, 2.8), Vector3.new(0, 4.9, 0), fur)
	addHead("Screen", "Egg", Vector3.new(2.6, 1.8, 0.6), Vector3.new(0, 4.9, -1.2), rgb(46, 38, 84))
	addHead("Smile", "Egg", Vector3.new(0.46, 0.15, 0.12), Vector3.new(0, 4.42, -1.45), glow, neon)
	addHead("AntennaRod", "Upright", Vector3.new(0.3, 1, 0.3), Vector3.new(0, 6.7, 0), INK)
	addHead("AntennaBall", "Ball", Vector3.one * 0.6, Vector3.new(0, 7.3, 0), GOLD, neon)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		addHead("Eye" .. suffix, "Egg", Vector3.new(0.45, 0.7, 0.2), Vector3.new(0.6 * side, 5, -1.5), glow, neon)
		-- Together with the middle one a small "U", like the closed eyes of the big tree.
		addHead("Smile" .. suffix, "Egg", Vector3.new(0.32, 0.14, 0.12), Vector3.new(0.27 * side, 4.49, -1.45), glow, neon, 35 * side)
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
	Kit.carved(model, "Counter", Kit.ring(12.4, 8.8, 2.3, nil, -1.2), Vector3.one, at * CFrame.new(0, 1.75, 0), shopColor)
	local top = Kit.carved(model, "CounterTop", Kit.ring(13.2, 8, 0.6, nil, -1), Vector3.one, at * CFrame.new(0, 3.2, 0), GOLD)
	Kit.glowsAtNight(top, GOLD_NIGHT)
	-- Reaches into the roof, so nothing shows through between them.
	Kit.carved(model, "BackWall", Kit.ring(11, 9.4, 8.6, 1.5), Vector3.one, at * CFrame.new(0, 4.9, 0), rgb(255, 150, 170))
	for index = 1, 3 do
		local turn = math.rad((index - 2) * 50)
		local front = at * CFrame.Angles(0, turn, 0) * CFrame.new(0, 1.75, -5.3)
		Kit.part(model, `CounterSolid_0{index}`, "Block", Vector3.new(5, 2.9, 1.8), front, WHITE, { transparency = 1, collide = true })
		local back = at * CFrame.Angles(0, math.pi + turn, 0) * CFrame.new(0, 4.9, -5.1)
		Kit.part(model, `WallSolid_0{index}`, "Block", Vector3.new(4.7, 8.6, 0.8), back, WHITE, { transparency = 1, collide = true })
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
		local ball = Kit.part(model, `Jar_0{index}`, "Ball", Vector3.one * 1.2, at * jar, candy)
		Kit.glowsAtNight(ball, Kit.mix(candy, INK, 0.25)) -- at night the shop is the brightest place on the meadow
	end
	local plate = at * CFrame.new(0, 9.8, -7.3) * CFrame.Angles(math.rad(-8), 0, 0) -- looks down, away from the sky
	Kit.carved(model, "SignBoard", Kit.board(7, 2.4, 0.6, 0.6), Vector3.one, plate, INK)
	local gui = Kit.sign(textBlock(model, "SignPlate", 7, 2.4, plate * CFrame.new(0, 0, -0.33)), "SignGui", "Title", "SHOP", WHITE)
	-- Its own ink ground: the board behind it pales in the light of the sky, the text would lose its contrast.
	local ground = Instance.new("Frame")
	ground.Name = "Ground"
	ground.Size = UDim2.fromScale(1, 1)
	ground.BackgroundColor3 = INK
	ground.BorderSizePixel = 0
	ground.ZIndex = 0
	rounded(ground, UDim.new(0, 0.6 * PIXELS_PER_STUD))
	ground.Parent = gui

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
	Kit.pip(model, at * CFrame.new(6.2, 0, -8.2)) -- far enough to the side to show the whole counter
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
			Kit.sign(page, "PageGui", "Title", "ALIEN\nBOOK", INK)
			local mark = Kit.part(model, "Bookmark", "Block", Vector3.new(0.9, 2.6, 0.3), cover * CFrame.new(-1.7, -3, -0.84), GOLD)
			Kit.glowsAtNight(mark, GOLD_NIGHT)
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
local COLUMN_BEAMS, COLUMN_WIDTH = 16, 11
-- Every beam peaks a little higher than the one before: the same curve ten times would add up to horizontal bands.
local function columnFade(index: number): NumberSequence
	local shift = index * 0.0075
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.125, 1), -- the lowest 3 studs stay clear, no hard line on the ground
		NumberSequenceKeypoint.new(0.25 + shift, 0.95),
		NumberSequenceKeypoint.new(0.45 + shift, 0.963),
		NumberSequenceKeypoint.new(1, 1),
	})
end
local DASH, DASH_NIGHT = rgb(200, 148, 74), rgb(170, 120, 45) -- Neon makes them as bright as our gold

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

local WRITING, SHADE = Color3.fromRGB(246, 244, 236), Color3.fromRGB(9, 20, 26) -- light type of the interface

-- The two marks over a spot. Takes old ones away, so they can be made again alone.
function Kit.marks(carrier: Part, title: string)
	for _, name in { "Symbol", "NameTag" } do
		local old = carrier:FindFirstChild(name)
		if old then
			old:Destroy()
		end
	end
	-- A light point in a soft ring, and the name below it without a plate: as quiet as the interface.
	local symbol = billboard(carrier, "Symbol", UDim2.fromOffset(30, 30), SYMBOL_HEIGHT, 130)
	local star = Instance.new("Frame")
	star.Name = "Star"
	star.AnchorPoint, star.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5)
	star.Size = UDim2.fromOffset(12, 12)
	star.BorderSizePixel = 0
	star.BackgroundColor3 = WRITING
	rounded(star, UDim.new(0.5, 0))
	local ring = Instance.new("UIStroke")
	ring.Color, ring.Thickness, ring.Transparency = WRITING, 5, 0.65
	ring.Parent = star
	star.Parent = symbol

	local tag = billboard(carrier, "NameTag", UDim2.fromOffset(240, 30), SYMBOL_HEIGHT - 6.2, 45)
	local pill = textLabel("Title", title, WRITING)
	pill.TextScaled = false
	pill.TextWrapped = false -- TextScaled had turned it on, it cut off the second word
	pill.TextSize = 24
	local shade = Instance.new("UIStroke")
	shade.Color, shade.Thickness, shade.Transparency = SHADE, 1.5, 0.45
	shade.Parent = pill
	pill.Parent = tag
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

	-- Nested beams: together they are brightest in the middle and have no hard edge.
	for index = 1, COLUMN_BEAMS do
		local width = COLUMN_WIDTH * (1 - math.cos(index / COLUMN_BEAMS * math.pi / 2)) -- few wide ones: the edge fades out
		local column = Instance.new("Beam")
		column.Name = string.format("Column_%02d", index)
		column.Attachment0 = low
		column.Attachment1 = high
		column.Width0 = width
		column.Width1 = width
		column.FaceCamera = true
		column.LightEmission = 0.5 -- pure light would vanish in front of the pale sky
		column.LightInfluence = 0
		column.Segments = 20 -- the transparency is only sampled at the segments
		column.Color = ColorSequence.new(GOLD)
		column.Transparency = columnFade(index)
		column.Parent = carrier
	end
	Kit.light(carrier, "SpotLight", 18, 1, GOLD)

	Kit.marks(carrier, title)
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
	local button = Kit.part(post, "OddsButton", "Front", Vector3.new(2.2, 2.2, 0.5), at * CFrame.new(0, 2.3, -0.67), GOLD)
	Kit.glowsAtNight(button, GOLD_NIGHT)
	-- The text sits on its own thin block: a SurfaceGui on the end of a cylinder is hard to orient.
	local label = Kit.carrier(post, "OddsPrompt", at * CFrame.new(0, 2.3, -0.95), Vector3.new(1.7, 1.7, 0.05))
	Kit.sign(label, "OddsGui", "Symbol", "%", INK)
	Kit.prompt(label, { name = "Odds", action = "Odds", object = title, distance = 8 })
	Kit.setPivot(post, base, at)
end

-- Everything in the model stays invisible for a player until they have found the hidden spot.
function Kit.hiddenMark(model: Instance, spotId: string)
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") or item:IsA("Decal") or item:IsA("LayerCollector") or item:IsA("Light") or item:IsA("ProximityPrompt") then
			item:SetAttribute("SpotId", spotId)
			CollectionService:AddTag(item, "HiddenMark")
			if item:IsA("BasePart") and item.CanCollide then
				item:SetAttribute("MarkSolid", true)
			end
		end
	end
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
		local position, normal = Kit.ground(context, x, z)
		local frame = Kit.alignUp(position, normal, -angle) -- half in the ground
		local dash = Kit.carved(ring, string.format("RingDash_%02d", index), "Dash", Vector3.one, frame, DASH, { material = NEON })
		dash:SetAttribute("NightColor", DASH_NIGHT)
	end
	if spec.hidden then
		zone:SetAttribute("Hidden", true)
	else
		beacon(model, ground, spec.name)
	end
	local sign = Kit.stand(context, spec.id .. " sign", spec.sign.x, spec.sign.y, spec.sign.z, spec.sign.yaw)
	signPost(model, sign, spec.name, spec.accent)
	if spec.hidden then
		Kit.hiddenMark(model:FindFirstChild("SignPost") :: Instance, spec.id)
	end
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

export type HideoutLook = {
	log: Color3,
	lantern: Color3,
	lanternNight: Color3,
	cushions: { Color3 },
	petals: Color3,
	center: Color3,
	stem: Color3,
}

-- A lying log with two cushions, a giant flower as parasol and a small lantern. Front (-Z) is the view.
function Kit.hideout(parent: Instance, at: CFrame, look: HideoutLook): Model
	local model = Kit.model(parent, "Hideout")
	local trunk = Kit.part(model, "Log", "Side", Vector3.new(9, 2, 2), at * CFrame.new(0, 0.35, 0), look.log, { collide = true })
	for index, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		local place = at * CFrame.new(1.7 * side, 0, 0)
		Kit.part(model, "Cushion" .. suffix, "Egg", Vector3.new(3, 1.2, 2.6), place * CFrame.new(0, 1.35, 0), look.cushions[index])
		local seat = Kit.seat(model, "Seat" .. suffix, Vector3.new(2.6, 0.5, 1.6), place * CFrame.new(0, 1.55, 0), look.cushions[index])
		seat.Transparency = 1
		seat.CastShadow = false
		local cut = at * CFrame.new(4.5 * side, 0.35, 0)
		Kit.part(model, "Cut" .. suffix, "Side", Vector3.new(0.2, 1.7, 1.7), cut, Kit.mix(look.log, WHITE, 0.6))
	end

	-- Raised a little at the front, so it never cuts into the view.
	Kit.part(model, "ParasolStem", "Upright", Vector3.new(1, 9.5, 1), at * CFrame.new(0, 4, 2.1), look.stem)
	local head = at * CFrame.new(0, 8.6, 2.1) * CFrame.Angles(math.rad(12), 0, 0) * CFrame.new(0, 0, -1)
	Kit.carved(model, "ParasolPetals", "GiantFlowerHead", Vector3.new(3, 1.2, 3), head, look.petals)
	Kit.part(model, "ParasolCenter", "Ball", Vector3.one * 3, head * CFrame.new(0, 0.5, 0), look.center)

	local lampAt = at * CFrame.new(6.4, 0, 0.6)
	Kit.part(model, "LanternPost", "Upright", Vector3.new(0.7, 5.4, 0.7), lampAt * CFrame.new(0, 0.9, 0), INK)
	local ball = Kit.part(model, "LanternBall", "Ball", Vector3.one * 1.8, lampAt * CFrame.new(0, 4, 0), look.lantern)
	Kit.glowsAtNight(ball, look.lanternNight)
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
	local clear: Look = { transparency = 0.25, reflectance = 0.05 } -- glass turns grey from afar
	local size = Vector3.new(spec.diameter, 0.3, spec.diameter)
	local water = Kit.part(folder, "PondWater", "Upright", size, surface * CFrame.new(0, -0.15, 0), spec.color, clear)
	water:SetAttribute("LF_Asset", "Materials/water_caustics/water_caustics_cyan_000")
	local deepSize = Vector3.new(spec.deep, 0.1, spec.deep)
	local deep = Kit.part(folder, "PondDeep", "Upright", deepSize, surface * CFrame.new(0, -0.55, 0), spec.deepColor)
	local foamKey = Kit.ring(spec.foamOuter, spec.foamInner, 0.6, nil, nil, true)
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
		local look: Look = { material = Enum.Material.Glass, transparency = 0.45 }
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
	contact: number?, -- diameter of the disc from Kit.contact at scale 1
	hillSink: number?, -- studs it goes deeper on a hillside, at scale 1
	facesIn: boolean?, -- near the border its front turns to the middle of the site, 40 degrees to either side
	edgeSink: boolean?, -- wide and low: sinks until no edge hangs over falling ground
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
		solidPiece("Trunk", "Upright", Vector3.new(2.3, 8.5, 2.3), CFrame.new(0, 1.75, 0), "trunk"),
		piece("Foot", "Egg", Vector3.new(4.2, 2.4, 4.2), HERE, "trunk"), -- holds it to a hillside
		piece("CrownLow", "TreeSkirt", Vector3.one, HERE, "crownDark"),
		ballPiece("CrownBig", 7, 0, 9, 0, "crown"),
	},
	width = 9,
	align = 0,
	foot = 1.15,
	contact = 4,
	hillSink = 0.3,
	lean = 3,
}
TEMPLATES.T_PompomTreeTall = {
	pieces = {
		solidPiece("Trunk", "Upright", Vector3.new(2.3, 8.5, 2.3), CFrame.new(0, 1.75, 0), "trunk"),
		piece("Foot", "Egg", Vector3.new(4.2, 2.4, 4.2), HERE, "trunk"), -- holds it to a hillside
		ballPiece("CrownLow", 6.4, 0, 7.5, 0, "crownDark"),
		ballPiece("CrownTop", 4.4, 0, 11.4, 0, "crown"),
	},
	width = 6.8,
	align = 0,
	foot = 1.15,
	contact = 4,
	hillSink = 0.3,
	lean = 3,
}

TEMPLATES.T_PompomGiant = { -- the tall trees of the forest and of the rim
	pieces = {
		solidPiece("Trunk", "Upright", Vector3.new(3.4, 26, 3.4), CFrame.new(0, 10, 0), "trunk"),
		ballPiece("CrownBig", 15, 0, 25, 0, "crown"),
		ballPiece("CrownLow", 9.5, 5, 19.5, 1.5, "crownDark"),
	},
	width = 15,
	align = 0,
	foot = 1.7,
	contact = 6,
	hillSink = 0.6,
	lean = 3,
}
TEMPLATES.T_PompomGiantPlain = { -- one ball less, for the second row
	pieces = {
		solidPiece("Trunk", "Upright", Vector3.new(3.4, 26, 3.4), CFrame.new(0, 10, 0), "trunk"),
		ballPiece("CrownBig", 16, 0, 24, 0, "crown"),
	},
	width = 14,
	align = 0,
	foot = 1.7,
	hillSink = 0.6,
	lean = 3,
}

TEMPLATES.T_PuffBush = {
	pieces = {
		piece("Body", "BushBody", Vector3.one, HERE, "leaf"),
		ballPiece("Tip", 2.6, -1, 1.7, -0.7, "tip"),
	},
	width = 5.8,
	align = 0.9,
	foot = 1.6,
}
TEMPLATES.T_PuffBushPlain = { -- the quiet neighbour
	pieces = { piece("Body", "BushBody", Vector3.one, HERE, "leaf") },
	width = 5.6,
	align = 0.9,
	foot = 1.6,
}

-- The head leans 35 degrees to the front: seen from eye height a flat flower would only show its edge.
local HEAD = CFrame.new(0, 2.6, 0) * CFrame.Angles(math.rad(-35), 0, 0)
local FLOWER_STEM = piece("Stem", "Upright", Vector3.new(0.5, 3, 0.5), CFrame.new(0, 1.1, 0), "stem")
local giantCenter = ballPiece("Center", 1.1, 0, 0, 0, "center")
giantCenter.at = HEAD * CFrame.new(0, 0.25, 0)
giantCenter.night = "centerNight"
TEMPLATES.T_LoopFlower = {
	pieces = {
		FLOWER_STEM,
		piece("Head", "FlowerHead", Vector3.one, HEAD, "petal"),
		piece("Center", "Upright", Vector3.new(1.15, 0.4, 1.15), HEAD * CFrame.new(0, 0.15, 0), "center"),
	},
	width = 2.9,
	align = 0.4,
	facesIn = true,
	foot = 0.2,
	sway = true,
}
TEMPLATES.T_GiantFlower = {
	pieces = { FLOWER_STEM, piece("Head", "GiantFlowerHead", Vector3.new(1, 0.45, 1), HEAD, "petal"), giantCenter },
	width = 3.2,
	align = 0.4,
	foot = 0.2,
	contact = 1.5,
	sway = true,
}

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
	edgeSink = true,
	contact = 5.6,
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
		piece("Leaf", "Puff", Vector3.new(0.45, 3.4, 0.45), CFrame.new(0.55, 1.2, 0) * CFrame.Angles(0, 0, math.rad(-16)), "stem"),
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

local FACES_IN_FROM = 55 -- studs from the middle; closer in, players come from every side

-- Frame for a template at local (x, z): on the ground, sunk on slopes, leaning with them if it may.
function Kit.propFrame(context: Context, templateName: string, x: number, z: number, scale: number, yaw: number, rng: Random): CFrame
	local template = TEMPLATES[templateName]
	local position, normal = Kit.ground(context, x, z)
	if template.facesIn and math.sqrt(x * x + z * z) > FACES_IN_FROM then
		local spread = (yaw / (2 * math.pi)) % 1 - 0.5
		yaw = math.atan2(x, z) + spread * math.rad(80)
	end
	local up = Vector3.yAxis:Lerp(normal, template.align)
	local lean = math.sin(math.rad(template.lean or 4)) / math.sqrt(2) -- both axes together reach the angle
	up += Vector3.new(rng:NextNumber(-lean, lean), 0, rng:NextNumber(-lean, lean))
	local steepness = math.sqrt(1 / math.max(normal.Y, 0.3) ^ 2 - 1)
	local sink = 0.05 + math.min(steepness * template.foot * scale * (1 - template.align * 0.5), 2.2)
	sink += (template.hillSink or 0) * scale * math.clamp(steepness / 0.3, 0, 1)
	if template.align > 0.5 or template.edgeSink then
		-- It lies on the slope: where the ground curves away under its edge, it goes down with it.
		local flat = Kit.alignUp(position, up, yaw)
		local radius = template.width / 2 * scale * 0.8
		local gap = 0
		for index = 1, 8 do
			local angle = index / 8 * 2 * math.pi
			local edge = flat * Vector3.new(math.sin(angle) * radius, 0, math.cos(angle) * radius)
			local below = Kit.ground(context, edge.X - context.origin.X, edge.Z - context.origin.Z)
			gap = math.max(gap, edge.Y - below.Y)
		end
		sink += math.min(gap, 1.5)
	end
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

-- The colours a piece may have at this place.
local function palettesAt(rules: Rules, palettes: { Palette }, x: number, z: number): { Palette }
	local view = rules.view
	if view == nil or palettes[1].crown == nil then
		return palettes
	end
	local place, target = Vector2.new(x, z) - view.eye, view.target - view.eye
	local angle = math.deg(math.acos(math.clamp(place.Unit:Dot(target.Unit), -1, 1)))
	return if angle < view.degrees and place.Magnitude > target.Magnitude then view.palettes else palettes
end

-- Disc under a piece of decor whose template asks for one.
function Kit.propContact(context: Context, templateName: string, x: number, z: number, scale: number)
	local diameter = TEMPLATES[templateName].contact
	if diameter then
		Kit.contact(context, x, z, diameter * scale)
	end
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
				local yaw = rng:NextNumber(0, 2 * math.pi)
				if group.facing then
					yaw = math.rad(group.facing.yaw + (yaw / math.pi - 1) * group.facing.spread)
				end
				local frame = Kit.propFrame(context, template, x, z, scale, yaw, rng)
				local palettes = palettesAt(rules, group.palettes, x, z)
				local palette = Kit.shade(palettes[(index - 1) % #palettes + 1], rng)
				Kit.propContact(context, template, x, z, scale)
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
	contact: boolean?,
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
			local palettes = palettesAt(rules, item.palettes, point.X, point.Y)
			local palette = palettes[((item.palette or number) - 1) % #palettes + 1]
			if item.contact then
				Kit.propContact(context, item.template, point.X, point.Y, item.scale)
			end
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
				contact = index == 1,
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
local TRIANGLES: { [string]: number } = { Block = 12, Wedge = 8, Cylinder = 120, Ball = 500, Egg = 500 }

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
