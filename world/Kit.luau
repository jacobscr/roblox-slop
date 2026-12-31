--!strict
-- Shared building pieces for all landing sites. Edit mode only: a site module (pompom_meadow, ...) calls
-- these functions with its own numbers. Measurements: docs/welt/README.md.
--
-- WHAT THE CLIENT MOVES (src/client/Controllers/AmbientController.luau). Nothing here is animated by the server.
--   Tag SP_Sway           Model or part of a plant. Attribute Sway = "plant" (swings around its pivot) or "float"
--                         (bobs on water). Attribute Turn = true: the plant turns towards the player.
--   Tag SP_Glow           BasePart that becomes Neon at night and during weather. Attribute NightColor (Color3).
--   Tag SP_LandmarkMove   BasePart of the landmark that breathes. Model attributes on Landmark:
--                         BreathHeight (studs above the pivot), BreathAmount (0.02 = 2 %), BreathSeconds.
--   Tag SP_BubbleVent     BasePart, bubbles rise from its top.
--   Tag SP_Backdrop       Model Backdrop; LightingController hides it while another site is shown.
--   Kiosk/Pip             Model. Parts with the attribute PipHead = true turn to the player together,
--                         EyeLeft and EyeRight blink. The pivot is on the ground, front is -Z.
--   Spots/<id>/Ring       RingDash_01 .. in running order.
--   Spots/<id>/Beacon     Beam "Column", BillboardGui "Symbol" and "NameTag", PointLight "SpotLight".
--   AmbientZones/*        invisible parts with the attributes AmbientId and Radius, for looping sounds.
--   Rocket/Visual         the look of one rocket level (attribute RocketLevel); Hitbox and PromptPart stay.
--   IndexBoard/PageRight/PageGui/Progress and PageLeft/PageGui/Grid   text the UI may fill per player.

local CollectionService = game:GetService("CollectionService")
local MaterialService = game:GetService("MaterialService")
local Workspace = game:GetService("Workspace")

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
	width: number,
	points: { Vector2 },
	lamps: { first: number, every: number, count: number }?,
}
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
	paths: { Path },
	-- slot 23..63 of the terrain, never shared between sites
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

local function styled(part: Part, name: string, size: Vector3, cframe: CFrame, color: Color3, look: Look): Part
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
	local realSize = size
	local realFrame = cframe
	if shape == "Ball" then
		part.Shape = Enum.PartType.Ball
	elseif shape == "Wedge" then
		part.Shape = Enum.PartType.Wedge
	elseif shape == "Upright" then
		part.Shape = Enum.PartType.Cylinder
		realSize = Vector3.new(size.Y, size.X, size.Z)
		realFrame = cframe * UPRIGHT
	elseif shape == "Front" then
		part.Shape = Enum.PartType.Cylinder
		realSize = Vector3.new(size.Z, size.Y, size.X)
		realFrame = cframe * FRONT
	elseif shape == "Side" then
		part.Shape = Enum.PartType.Cylinder
	elseif shape == "Egg" then
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = part
	end
	styled(part, name, realSize, realFrame, color, look or {})
	part.Parent = parent
	return part
end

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

-- Point after `distance` studs along a path, and the direction there.
local function alongPath(path: Path, distance: number): (Vector2?, Vector2?)
	local left = distance
	for index = 1, #path.points - 1 do
		local a, b = path.points[index], path.points[index + 1]
		local length = (b - a).Magnitude
		if left <= length then
			return a:Lerp(b, left / length), (b - a).Unit
		end
		left -= length
	end
	return nil, nil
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
	if math.max(alongX, alongZ) / 2 > 1.35 then
		return spec.slots.slope.slot
	end
	local wobble = math.noise(x / 9, z / 9, spec.seed + 0.5) * 1.5
	for _, path in spec.paths do
		-- Narrow paths keep at least a voxel of width, otherwise they fall apart.
		if pathDistance(path, x, z) < math.max(path.width / 2 + wobble, 2.4) then
			return spec.slots.path.slot
		end
	end
	return spec.slots.ground.slot
end

-- Overwrites the whole terrain box of the site (x, z -160..160), so nothing has to be cleared before.
function Kit.terrain(context: Context, spec: TerrainSpec)
	local terrain = Workspace.Terrain
	terrain.Decoration = false -- grass blades would hide rings, flowers and small aliens
	-- Every site owns its slots, so one site can never recolour another. The variants carry the painted
	-- textures (PaintService fills them at run time); without them the plain material shows in the same tint.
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
export type Cloud = { x: number, y: number, z: number, size: Vector3, color: Color3 }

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

function Kit.groundDisc(context: Context, model: Model, discY: number, color: Color3)
	local center = context.origin + Vector3.new(0, discY - 2, 0)
	local disc = farPart(model, "GroundDisc", "Upright", Vector3.new(1800, 4, 1800), CFrame.new(center), color)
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

function Kit.clouds(context: Context, model: Model, list: { Cloud })
	for index, item in list do
		local position = context.origin + Vector3.new(item.x, item.y, item.z)
		farPart(model, string.format("Cloud_%02d", index), "Egg", item.size, CFrame.new(position), item.color, 0.1)
	end
end

-- "Mama Pompom". `tilt` in degrees around Z; its sign decides whether the ring opens towards the player.
function Kit.ringPlanet(context: Context, model: Model, center: Vector3, diameter: number, tilt: number)
	local frame = CFrame.new(context.origin + center) * CFrame.Angles(0, 0, math.rad(tilt))
	farPart(model, "PlanetBall", "Ball", Vector3.one * diameter, frame, rgb(255, 176, 190))
	local radius = diameter / 2
	for index, height in { 0.26, -0.42 } do
		-- A band is only as wide as the ball is at its height.
		local inner = math.abs(height * radius) - 0.04 * diameter
		local width = 2 * math.sqrt(radius * radius - inner * inner) * 1.004
		local size = Vector3.new(width, 0.08 * diameter, width)
		farPart(model, `PlanetBand_0{index}`, "Upright", size, frame * CFrame.new(0, height * radius, 0), rgb(255, 206, 196))
	end
	local ring = Vector3.new(1.9 * diameter, 2, 1.9 * diameter)
	farPart(model, "PlanetRing", "Upright", ring, frame, rgb(255, 232, 200), 0.35)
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
	add("Nose", "Egg", Vector3.new(4.6, 3.6, 4.6), CFrame.new(0, 11.2, 0), main)
	add("AntennaRod", "Upright", Vector3.new(0.3, 0.8, 0.3), CFrame.new(0, 13.2, 0), INK)
	add("AntennaBall", "Ball", Vector3.one * 0.8, CFrame.new(0, 13.6, 0), tip, { material = if level >= 3 then NEON else SMOOTH })
	add("WindowFrame", "Front", Vector3.new(2.8, 2.8, 0.6), CFrame.new(0, 8, -3), INK)
	add("WindowGlass", "Front", Vector3.new(2.1, 2.1, 0.7), CFrame.new(0, 8, -3.05), rgb(150, 228, 255))
	add("WindowGlint", "Egg", Vector3.new(0.5, 0.8, 0.1), CFrame.new(0.5, 8.4, -3.42), WHITE)
	add("Nozzle", "Upright", Vector3.new(2.8, 1.4, 2.8), CFrame.new(0, 2.1, 0), INK)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		add("Cheek" .. suffix, "Egg", Vector3.new(0.9, 0.6, 0.4), CFrame.new(1.9 * side, 6.7, -2.55), rgb(255, 170, 180))
	end
	for index = 1, 3 do -- the front stays free
		local turn = CFrame.Angles(0, math.rad(index * 90), 0)
		local fin = turn * CFrame.new(0, 3.4, -3.2) * CFrame.Angles(math.rad(18), 0, 0)
		add(`Fin_0{index}`, "Egg", Vector3.new(0.9, 4.4, 2.8), fin, main)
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
	-- Rim and deck reach a stud into the ground, so no gap shows on uneven terrain.
	local rim = Kit.part(model, "Rim", "Upright", Vector3.new(28, 1.6, 28), at * CFrame.new(0, -0.2, 0), INK, solid)
	rim:SetAttribute("LF_Asset", "Materials/scifi_panels/scifi_panels_navy_003")
	local deckLook: Look = { collide = true, material = Enum.Material.Metal }
	local deck = Kit.part(model, "Deck", "Upright", Vector3.new(25, 2, 25), at, rgb(236, 234, 246), deckLook)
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
	Kit.part(model, "Ramp", "Wedge", Vector3.new(8, 1, 5), ramp, rgb(236, 234, 246), solid)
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
	add("Counter", "Block", Vector3.new(9, 3.2, 2), Vector3.new(0, 2.2, -3.2), CREAM, solid)
	add("CounterTop", "Block", Vector3.new(10, 0.5, 2.8), Vector3.new(0, 4.05, -3.2), GOLD)
	add("BackWall", "Block", Vector3.new(9, 7, 1), Vector3.new(0, 4.1, 3.2), rgb(255, 170, 180), solid)
	add("PostLeft", "Upright", Vector3.new(0.8, 8, 0.8), Vector3.new(-4.6, 4.6, -2.4), CREAM)
	add("PostRight", "Upright", Vector3.new(0.8, 8, 0.8), Vector3.new(4.6, 4.6, -2.4), CREAM)

	-- The ceiling hides the lower half of the roof egg, which would hang into the room.
	add("Ceiling", "Upright", Vector3.new(8.2, 1.2, 8.2), Vector3.new(0, 7.8, 0), CREAM)
	add("RoofDisc", "Upright", Vector3.new(12.4, 0.6, 12.4), Vector3.new(0, 8.6, 0), CREAM)
	local roofCenter, roofSize = Vector3.new(0, 9.5, 0), Vector3.new(13, 4.4, 12)
	add("Roof", "Egg", roofSize, roofCenter, rgb(255, 138, 158))
	for index = 1, 5 do
		local angle = math.rad(index * 90 - 45)
		local direction = if index == 5 then Vector3.yAxis else Vector3.new(math.sin(angle) * 3.6, 1.8, math.cos(angle) * 3.6)
		local spot = Kit.onEgg(roofCenter, roofSize / 2, direction)
		Kit.part(model, `RoofDot_0{index}`, "Egg", Vector3.new(2, 0.5, 2), at * spot, rgb(255, 250, 244))
	end
	add("AntennaRod", "Upright", Vector3.new(0.3, 1, 0.3), Vector3.new(0, 12.2, 0), INK)
	add("AntennaBall", "Ball", Vector3.one * 0.8, Vector3.new(0, 12.7, 0), MINT)

	add("Shelf", "Block", Vector3.new(7, 0.3, 1.2), Vector3.new(0, 4.6, 2.2), CREAM)
	local candies = { rgb(255, 138, 176), rgb(122, 226, 196), rgb(190, 150, 255), rgb(120, 190, 255) }
	for index, candy in candies do
		add(`Jar_0{index}`, "Ball", Vector3.one * 1.2, Vector3.new(-4 + index * 1.6, 5.35, 2.2), candy)
	end
	local plate = add("SignPlate", "Block", Vector3.new(6, 1.8, 0.4), Vector3.new(0, 7.4, -4.4), INK)
	Kit.sign(plate, "SignGui", "Title", "SHOP", WHITE)

	-- Two prompts side by side: different keys, so both stay visible and usable.
	local sell = Kit.carrier(model, "SellPrompt", at * CFrame.new(-2, 4, -5))
	Kit.prompt(sell, { name = "Sell", action = "Sell", object = "Pip's Kiosk", distance = 12 })
	local upgrade = Kit.carrier(model, "UpgradePrompt", at * CFrame.new(2, 4, -5))
	Kit.prompt(upgrade, {
		name = "Upgrade",
		action = "Upgrade",
		object = "Pip's Kiosk",
		distance = 12,
		key = Enum.KeyCode.F,
		gamepad = Enum.KeyCode.ButtonY,
	})
	local lamp = Kit.carrier(model, "KioskLight", at * CFrame.new(0, 6.6, -1))
	Kit.light(lamp, "Light", 20, 0.9, rgb(255, 220, 190))
	Kit.pip(model, at * CFrame.new(3.8, 0, -6.4))
	Kit.setPivot(model, floor, at)
	return model
end

-- IndexBoard -----------------------------------------------------------------

function Kit.indexBoard(parent: Instance, at: CFrame): Model
	local model = Kit.model(parent, "IndexBoard")
	local base = Kit.part(model, "Base", "Upright", Vector3.new(6, 1.6, 6), at * CFrame.new(0, -0.2, 0), INK, { collide = true })
	local book = at * CFrame.new(0, 6, 0) * CFrame.Angles(math.rad(12), 0, 0) -- leans back
	Kit.part(model, "Spine", "Upright", Vector3.new(0.9, 6.8, 0.9), book * CFrame.new(0, 0, 0.55), INK)

	-- Seen by a reader in front of the book, right is -X.
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Right" else "Left"
		Kit.part(model, "Post" .. suffix, "Upright", Vector3.new(0.8, 4, 0.8), at * CFrame.new(1.6 * side, 2.6, 0.45), INK)
		local cover = book * CFrame.new(2.8 * side, 0, 0.2) * CFrame.Angles(0, math.rad(10 * side), 0)
		Kit.part(model, "Cover" .. suffix, "Block", Vector3.new(5.8, 6.8, 0.5), cover, rgb(176, 130, 255), { collide = true })
		local page = Kit.part(model, "Page" .. suffix, "Block", Vector3.new(5.2, 6.2, 0.5), cover * CFrame.new(0, 0, -0.35), PAPER)
		for _, corner in { -1, 1 } do
			local offset = CFrame.new(2.6 * side, 3.1 * corner, -0.05)
			local name = "Corner" .. suffix .. (if corner < 0 then "Bottom" else "Top")
			Kit.part(model, name, "Block", Vector3.new(0.9, 0.9, 0.7), cover * offset, PAPER)
		end
		if side > 0 then
			Kit.sign(page, "PageGui", "Grid", "? ? ?\n? ? ?\n? ? ?", Kit.mix(INK, WHITE, 0.35))
		else
			local gui = Kit.sign(page, "PageGui", "Title", "ALIEN BOOK", INK)
			local title = gui:FindFirstChild("Title") :: TextLabel
			title.Position = UDim2.fromScale(0.08, 0.08)
			title.Size = UDim2.fromScale(0.84, 0.28)
			local progress = textLabel("Progress", "10 to find", rgb(176, 130, 255))
			progress.Position = UDim2.fromScale(0.08, 0.46)
			progress.Size = UDim2.fromScale(0.84, 0.3)
			progress.Parent = gui
			Kit.part(model, "Bookmark", "Block", Vector3.new(0.9, 3, 0.2), cover * CFrame.new(-1.6, -2.7, -0.68), GOLD)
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

	local column = Instance.new("Beam")
	column.Name = "Column"
	column.Attachment0 = low
	column.Attachment1 = high
	column.Width0 = 6
	column.Width1 = 6
	column.FaceCamera = true
	column.LightEmission = 1
	column.LightInfluence = 0
	column.Segments = 4
	column.Color = ColorSequence.new(GOLD)
	column.Transparency = NumberSequence.new(0.55, 1)
	column.Parent = carrier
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

	local tag = billboard(carrier, "NameTag", UDim2.fromOffset(150, 28), SYMBOL_HEIGHT - 3.2, 60)
	local label = textLabel("Title", title, WHITE)
	outlined(label, INK, 2)
	label.Parent = tag
end

local function signPost(model: Model, at: CFrame, title: string, accent: Color3)
	local post = Kit.model(model, "SignPost")
	local base = Kit.part(post, "Base", "Upright", Vector3.new(2, 1, 2), at, INK, { collide = true })
	Kit.part(post, "Post", "Upright", Vector3.new(0.8, 5, 0.8), at * CFrame.new(0, 3, 0), INK, { collide = true })
	Kit.part(post, "Frame", "Block", Vector3.new(7.4, 4, 0.4), at * CFrame.new(0, 6, -0.35), INK)
	local panel = Kit.part(post, "Panel", "Block", Vector3.new(6.8, 3.4, 0.5), at * CFrame.new(0, 6, -0.45), PAPER)
	Kit.sign(panel, "SignGui", "Title", title, INK)
	Kit.part(post, "TopBall", "Ball", Vector3.one, at * CFrame.new(0, 8.3, -0.35), accent)
	Kit.part(post, "OddsRing", "Front", Vector3.new(2.6, 2.6, 0.3), at * CFrame.new(0, 2.6, -0.5), INK)
	Kit.part(post, "OddsButton", "Front", Vector3.new(2.2, 2.2, 0.5), at * CFrame.new(0, 2.6, -0.55), GOLD)
	-- The text sits on its own thin block: a SurfaceGui on the end of a cylinder is hard to orient.
	local label = Kit.carrier(post, "OddsPrompt", at * CFrame.new(0, 2.6, -0.82), Vector3.new(1.7, 1.7, 0.05))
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
		local frame = CFrame.new(position + Vector3.new(0, 0.1, 0)) * CFrame.Angles(0, -angle, 0)
		Kit.part(ring, string.format("RingDash_%02d", index), "Block", Vector3.new(2.4, 0.3, 0.7), frame, GOLD, { material = NEON })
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

-- A lying log with two seats and a small lantern. Front (-Z) is the view.
function Kit.hideout(parent: Instance, at: CFrame, log: Color3, lantern: Color3): Model
	local model = Kit.model(parent, "Hideout")
	local trunk = Kit.part(model, "Log", "Side", Vector3.new(9, 2, 2), at * CFrame.new(0, 0.75, 0), log, { collide = true })
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		local seatAt = at * CFrame.new(1.7 * side, 1.7, 0)
		Kit.seat(model, "Seat" .. suffix, Vector3.new(2.6, 0.3, 1.6), seatAt, Kit.mix(log, WHITE, 0.45))
		Kit.part(model, "Cut" .. suffix, "Side", Vector3.new(0.2, 1.7, 1.7), at * CFrame.new(4.5 * side, 0.75, 0), Kit.mix(log, WHITE, 0.6))
	end
	local lampAt = at * CFrame.new(6.4, 0, 0.6)
	Kit.part(model, "LanternPost", "Upright", Vector3.new(0.4, 4, 0.4), lampAt * CFrame.new(0, 1.6, 0), INK)
	local ball = Kit.part(model, "LanternBall", "Ball", Vector3.one * 1.6, lampAt * CFrame.new(0, 4, 0), lantern)
	Kit.glowsAtNight(ball, lantern)
	Kit.light(ball, "Light", 16, 0.6, lantern)
	Kit.setPivot(model, trunk, at)
	return model
end

-- Decor templates ------------------------------------------------------------

type Piece = {
	name: string,
	shape: ShapeName,
	size: Vector3,
	at: CFrame,
	color: string, -- key of the palette
	collide: boolean?,
	night: string?, -- palette key of the colour at night
	minScale: number?, -- left out on smaller copies, where nobody would miss it
}
type Template = {
	pieces: { Piece },
	width: number, -- footprint at scale 1
	align: number, -- 0 stands upright, 1 follows the slope
	foot: number, -- radius of what touches the ground; decides how deep it sinks on slopes
	collideFrom: number?, -- pieces marked `collide` are solid from this scale on
	sway: boolean?,
}

local TEMPLATES: { [string]: Template } = {}

local function piece(name: string, shape: ShapeName, size: Vector3, at: CFrame, color: string): Piece
	return { name = name, shape = shape, size = size, at = at, color = color }
end
local function solidPiece(name: string, shape: ShapeName, size: Vector3, at: CFrame, color: string): Piece
	return { name = name, shape = shape, size = size, at = at, color = color, collide = true }
end
local function ballPiece(name: string, diameter: number, x: number, y: number, z: number, color: string): Piece
	return piece(name, "Ball", Vector3.one * diameter, CFrame.new(x, y, z), color)
end

TEMPLATES.T_PompomTree = {
	pieces = {
		solidPiece("Trunk", "Upright", Vector3.new(1.4, 7, 1.4), CFrame.new(0, 2.5, 0), "trunk"),
		ballPiece("CrownBig", 7, 0, 9, 0, "crown"),
		ballPiece("CrownMedium", 5, 2.6, 7.6, 0.5, "crown2"),
		ballPiece("CrownSmall", 4.4, -2.4, 8, -0.6, "crown3"),
	},
	width = 9,
	align = 0,
	foot = 0.7,
}

-- Bushes are the largest share of the triangles, so small ones make do with two balls.
TEMPLATES.T_PuffBush = {
	pieces = {
		ballPiece("PuffBig", 4, 0, 1.2, 0, "leaf"),
		ballPiece("PuffMedium", 3, 1.9, 0.8, 0.6, "leaf2"),
		ballPiece("PuffSmall", 2.6, -1.6, 0.7, -0.5, "leaf3"),
	},
	width = 6.3,
	align = 0.9,
	foot = 0.5,
}
TEMPLATES.T_PuffBush.pieces[3].minScale = 1.15

do
	-- The head leans 35 degrees to the front: seen from eye height a flat flower would only show its edge.
	local head = CFrame.new(0, 2.6, 0) * CFrame.Angles(math.rad(-35), 0, 0)
	local pieces = {
		piece("Stem", "Upright", Vector3.new(0.3, 3, 0.3), CFrame.new(0, 1.1, 0), "stem"),
	}
	for index = 1, 5 do
		local petal = head * CFrame.Angles(0, math.rad(index * 72), 0) * CFrame.new(0, 0.1, -0.8) * CFrame.Angles(math.rad(12), 0, 0)
		table.insert(pieces, piece(`Petal_0{index}`, "Upright", Vector3.new(1.2, 0.3, 1.2), petal, "petal"))
	end
	local center = piece("Center", "Ball", Vector3.one * 0.9, head * CFrame.new(0, 0.2, 0), "center")
	center.night = "center"
	table.insert(pieces, center)
	TEMPLATES.T_LoopFlower = { pieces = pieces, width = 2.8, align = 0.4, foot = 0.2, sway = true }
end

do
	-- Three blades of different height, leaning outwards, the tallest in front.
	local pieces = {}
	for index, height in { 1.7, 1.35, 1.1 } do
		local turn = CFrame.Angles(0, math.rad((index - 1) * 120), 0)
		local blade = turn * CFrame.new(0, height / 2 - 0.15, -0.32) * CFrame.Angles(math.rad(-12), 0, 0)
		table.insert(pieces, piece(`Blade_0{index}`, "Wedge", Vector3.new(0.35, height, 0.7), blade, "blade"))
	end
	TEMPLATES.T_GrassTuft = { pieces = pieces, width = 1.6, align = 0.8, foot = 0.3, sway = true }
end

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
		piece("Stem", "Upright", Vector3.new(0.3, 5, 0.3), CFrame.new(0, 1.5, 0), "stem"),
		piece("Head", "Egg", Vector3.new(0.6, 1.6, 0.6), CFrame.new(0, 3.8, 0), "head"),
	},
	width = 1.2,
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
	local ball = piece("Lamp", "Ball", Vector3.one * 2, CFrame.new(0, 5.2, 0), "lamp")
	ball.night = "lampNight"
	local post = piece("Post", "Upright", Vector3.new(0.4, 6, 0.4), CFrame.new(0, 2, 0), "post")
	TEMPLATES.T_PathLamp = { pieces = { post, ball }, width = 2, align = 0, foot = 0.2 }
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
	local first: Part? = nil
	local solid = not ghost and scale >= (template.collideFrom or 0)
	for _, item in template.pieces do
		if scale < (item.minScale or 0) then
			continue
		end
		local color = palette[item.color]
		assert(color, `{templateName} needs the colour {item.color}`)
		local part = Kit.part(
			model or parent,
			if single then name else item.name,
			item.shape,
			item.size * scale,
			at * CFrame.new(item.at.Position * scale) * item.at.Rotation,
			color,
			{ collide = solid and item.collide == true }
		)
		if item.night then
			Kit.glowsAtNight(part, palette[item.night])
		end
		first = first or part
	end
	Kit.breathe(context, #template.pieces * 2)
	if model == nil then
		return first :: Part
	end
	Kit.setPivot(model, first :: Part, at)
	if template.sway then
		model:SetAttribute("Sway", "plant")
		CollectionService:AddTag(model, "SP_Sway")
	end
	return model
end

-- Frame for a template at local (x, z): on the ground, sunk on slopes, leaning with them if it may.
function Kit.propFrame(context: Context, templateName: string, x: number, z: number, scale: number, yaw: number, rng: Random): CFrame
	local template = TEMPLATES[templateName]
	local position, normal = Kit.ground(context, x, z)
	local up = Vector3.yAxis:Lerp(normal, template.align)
	local lean = math.sin(math.rad(4)) * (if templateName == "T_PathLamp" then 0 else 1)
	up += Vector3.new(rng:NextNumber(-lean, lean), 0, rng:NextNumber(-lean, lean))
	local steepness = math.sqrt(1 / math.max(normal.Y, 0.3) ^ 2 - 1)
	local sink = 0.05 + math.min(steepness * template.foot * scale * (1 - template.align * 0.5), 1.5)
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
		local footprint = Kit.footprint(group.template, scale)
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
				local frame = Kit.propFrame(context, group.template, x, z, scale, rng:NextNumber(0, 2 * math.pi), rng)
				local palette = Kit.shade(group.palettes[(index - 1) % #group.palettes + 1], rng)
				Kit.prop(context, parent, group.template, string.format("%s_%02d", group.name, index), frame, scale, palette)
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

-- Border decor: clusters of one large, two medium and four small pieces along all sides of one kind.
export type EdgeLayer = {
	template: string,
	perCluster: number,
	scaleMin: number,
	scaleMax: number,
	from: number, -- distance from the border line, negative = inside
	to: number,
	palettes: { Palette },
}

local CLUSTER_SPACING = 14
local CLUSTER_RADIUS = 6

type Side = { from: Vector2, to: Vector2, outward: Vector2, length: number }

local function sidesOf(border: { BorderPoint }, kind: string): ({ Side }, number)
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
			table.insert(sides, { from = from, to = to, outward = outward, length = length })
			total += length
		end
	end
	return sides, total
end

local function pointOnSides(sides: { Side }, distance: number, out: number): Vector2
	local left = distance
	for index, side in sides do
		if left <= side.length or index == #sides then
			return side.from + (side.to - side.from).Unit * left + side.outward * out
		end
		left -= side.length
	end
	error("a border kind without sides")
end

function Kit.edge(context: Context, parent: Instance, border: { BorderPoint }, kind: string, layers: { EdgeLayer }, rules: Rules, rng: Random)
	local sides, total = sidesOf(border, kind)
	local clusters = math.round(total / CLUSTER_SPACING)
	local spacing = total / clusters
	local numbers: { [string]: number } = {}
	local missing = 0
	for cluster = 1, clusters do
		local center = (cluster - 0.5 + rng:NextNumber(-0.28, 0.28)) * spacing
		local family = rng:NextInteger(1, 60)
		for layerIndex, layer in layers do
			for item = 1, layer.perCluster do
				local scale = layer.scaleMin + (layer.scaleMax - layer.scaleMin) * rng:NextNumber() ^ 1.4
				local footprint = Kit.footprint(layer.template, scale)
				local done = false
				for _ = 1, TRIES do
					local spread = if layerIndex == 1 and item == 1 then 1 else CLUSTER_RADIUS
					local along = math.clamp(center + rng:NextNumber(-spread, spread), 0, total)
					local out = rng:NextNumber(layer.from, layer.to)
					local point = pointOnSides(sides, along, out)
					if hasRoom(rules, point.X, point.Y, footprint) and Kit.isFree(rules, point.X, point.Y, math.min(footprint, 2.5)) then
						local number = (numbers[layer.template] or 0) + 1
						numbers[layer.template] = number
						local name = string.format("%s_%s_%02d", kind, string.sub(layer.template, 3), number)
						local frame = Kit.propFrame(context, layer.template, point.X, point.Y, scale, rng:NextNumber(0, 2 * math.pi), rng)
						local palette = Kit.shade(layer.palettes[(family + item) % #layer.palettes + 1], rng)
						Kit.prop(context, parent, layer.template, name, frame, scale, palette, out > 0)
						Kit.occupy(rules, point.X, point.Y, footprint)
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
	if missing > 0 then
		Kit.warn(context, `{kind}: no room for {missing} pieces`)
	end
end

-- Lamps beside the paths, alternating sides; the other side when one is blocked.
function Kit.pathLamps(context: Context, parent: Instance, paths: { Path }, palette: Palette, rules: Rules, rng: Random): number
	local built = 0
	local side = 1
	for _, path in paths do
		local lamps = path.lamps
		for index = 1, if lamps then lamps.count else 0 do
			local spot, direction = alongPath(path, (lamps :: any).first + (index - 1) * (lamps :: any).every)
			if spot == nil or direction == nil then
				Kit.warn(context, `{path.name}: lamp {index} lies behind the end of the path`)
				continue
			end
			local sideways = Vector2.new(direction.Y, -direction.X) * (path.width / 2 + 2.5)
			local placed = false
			for _, sign in { side, -side } do
				local point = spot + sideways * sign
				if Kit.isFree(rules, point.X, point.Y, 0.3) and hasRoom(rules, point.X, point.Y, 1) then
					built += 1
					local frame = Kit.propFrame(context, "T_PathLamp", point.X, point.Y, 1, 0, rng)
					Kit.prop(context, parent, "T_PathLamp", string.format("PathLamp_%02d", built), frame, 1, palette)
					Kit.occupy(rules, point.X, point.Y, 1.5)
					side = -sign
					placed = true
					break
				end
			end
			if not placed then
				Kit.warn(context, `{path.name}: no room for lamp {index}`)
			end
		end
	end
	return built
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
			if instance.Transparency < 1 then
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
