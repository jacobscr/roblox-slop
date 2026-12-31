--!strict
-- Mushroom Hill, shared forms: palette, carved shapes, the cap, the stem and the spots that every mushroom here has.
-- All frames are world frames. Edit mode only.
--
-- A cap is not a flattened ball. It has four layers, from top to bottom:
--   Cap    half ball, radius x height, vertical at its edge
--   Lip    flat egg with the same diameter, centre on the edge: rounds the edge off, no crease to be seen
--   Gills  smaller lens in a pale tone that hangs lower than the lip: from below the cap has a coloured border
--   Spots  lenses that lie on the curve (Kit.onEgg), one large one off centre, then a ring, then small ones at the edge

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Plan = require(World.MeadowPlan)

local rgb = Color3.fromRGB
local v3 = Vector3.new

local Shapes = {}

export type Look = Kit.Look
export type Tones = { cap: Color3, lip: Color3, gills: Color3, stem: Color3, spot: Color3 }
export type CapSpec = {
	radius: number,
	height: number,
	tones: Tones,
	spots: number?, -- default 6
	rng: Random?,
	solid: boolean?, -- players walk on it
	gills: boolean?, -- default true
	lip: boolean?, -- default true
	prefix: string?, -- for part names when a model has several caps
}
type Operation = "union" | "subtract" | "intersect"

-- Colours ------------------------------------------------------------------------

local P = Plan.COLORS
Shapes.PALETTE = P
-- The four accents of this district.
Shapes.GLOW = rgb(176, 255, 216) -- spore light, only as Neon or in glass
Shapes.CRYSTAL = rgb(150, 126, 255)
Shapes.WINE = rgb(170, 60, 116) -- the dark side of raspberry, for doors and bands
Shapes.BUTTER = rgb(255, 226, 150) -- warm light behind windows

local mix = Kit.mix
local GILLS = mix(P.cream, P.pink, 0.35)

local function tones(cap: Color3, lip: Color3?, gills: Color3?, stem: Color3?, spot: Color3?): Tones
	return { cap = cap, lip = lip or cap, gills = gills or GILLS, stem = stem or P.cream, spot = spot or P.cream }
end

-- Order matters: neighbours in this list look good next to each other.
Shapes.TONES = {
	raspberry = tones(P.raspberry, mix(P.raspberry, P.berry, 0.6)),
	lilac = tones(P.lilac, mix(P.lilac, P.white, 0.2), mix(P.pearl, P.lilac, 0.25), P.pearl),
	coral = tones(P.coral, mix(P.coral, P.pink, 0.5)),
	pink = tones(P.pink, mix(P.pink, P.white, 0.25), P.cream),
	violet = tones(P.violet, mix(P.violet, P.lilac, 0.5), mix(P.pearl, P.lilac, 0.4), P.pearl, mix(P.lilac, P.white, 0.45)),
	teal = tones(P.forest, mix(P.forest, P.grass, 0.6), mix(P.cream, P.grass, 0.3)),
	sand = tones(P.sand, P.sandEdge, P.cream, P.cream, P.white),
} :: { [string]: Tones }
Shapes.TONE_ORDER = { "raspberry", "lilac", "coral", "pink", "violet", "teal", "sand" }

function Shapes.tones(name: string?, index: number?): Tones
	if name and Shapes.TONES[name] then
		return Shapes.TONES[name]
	end
	return Shapes.TONES[Shapes.TONE_ORDER[((index or 1) - 1) % #Shapes.TONE_ORDER + 1]]
end

Shapes.ROCK = mix(P.stone, P.violet, 0.12)
Shapes.ROCK_LIGHT = mix(P.stone, P.pearl, 0.4)
Shapes.ROCK_DARK = mix(P.stone, P.violet, 0.45)
Shapes.MOSS = P.grass
Shapes.MOSS_DARK = P.forest

-- Small helpers ------------------------------------------------------------------

function Shapes.rng(seed: (number | Random)?): Random
	if typeof(seed) == "Random" then
		return seed :: Random
	end
	return Random.new((seed :: number?) or 1)
end

-- Frame on a circle around `at`, front pointing outwards. 0 degrees = front (-Z), 90 = left of somebody who looks out
-- of the front door (-X). Example: at = identity, 90, radius 10, y 2 gives position (-10, 2, 0).
function Shapes.around(at: CFrame, degrees: number, radius: number, y: number?): CFrame
	return at * CFrame.Angles(0, math.rad(degrees), 0) * CFrame.new(0, y or 0, -radius)
end

-- Leaves only the position and the heading of a frame, so that things stand upright.
function Shapes.upright(at: CFrame): CFrame
	local look = at.LookVector
	local flat = v3(look.X, 0, look.Z)
	if flat.Magnitude < 0.01 then
		return CFrame.new(at.Position)
	end
	return CFrame.lookAt(at.Position, at.Position + flat)
end

-- Hooks for a client controller. Spin = degrees per second around the pivot's Y axis, Sway = degrees, Bob = studs.
function Shapes.moves(instance: Instance, kind: "Spin" | "Sway" | "Bob", amount: number, seconds: number?)
	instance:SetAttribute(kind, amount)
	if seconds then
		instance:SetAttribute(kind .. "Seconds", seconds)
	end
	CollectionService:AddTag(instance, "SP_Moving")
end

function Shapes.tag(instance: Instance, name: string)
	CollectionService:AddTag(instance, name)
end

-- Walkable: props may be scattered on it (see Kit.markGround; the caller adds it to the ray filter of its context).
function Shapes.ground(part: BasePart)
	CollectionService:AddTag(part, "SP_Ground")
end

function Shapes.marker(parent: Instance, name: string, at: CFrame, size: Vector3?): Part
	return Kit.carrier(parent, name, at, size)
end

-- Invisible and solid.
function Shapes.wall(parent: Instance, name: string, shape: Kit.ShapeName, size: Vector3, at: CFrame): Part
	return Kit.part(parent, name, shape, size, at, P.white, { transparency = 1, collide = true })
end

-- Carving ------------------------------------------------------------------------
-- Like Kit.carved, but a failed operation is not fatal: `Shapes.carved` returns nil and the caller builds the plain version.

function Shapes.raw(shape: Kit.ShapeName, size: Vector3, at: CFrame): BasePart
	local part = Kit.part(nil :: any, "Raw", shape, size, at, P.white)
	return part
end

-- The first part gives the axes of the result, so it may only be turned by right angles.
function Shapes.combine(operation: Operation, parts: { BasePart }, hull: boolean?): BasePart
	local options = {
		CollisionFidelity = if hull then Enum.CollisionFidelity.Hull else Enum.CollisionFidelity.Box,
		RenderFidelity = Enum.RenderFidelity.Automatic,
		SplitApart = false,
	}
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
		for _, other in others do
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

-- A ball stretched to `size`, usable in further operations (a SpecialMesh is not).
function Shapes.rawEgg(size: Vector3, at: CFrame): BasePart
	local egg = Shapes.combine("intersect", {
		Shapes.raw("Ball", Vector3.one * 4, CFrame.identity),
		Shapes.raw("Block", Vector3.one * 5, CFrame.identity),
	})
	egg.Size = size
	egg.CFrame = at
	return egg
end

local masters: { [string]: PartOperation | false } = {}

-- `scale` stretches along the axes the shape was drawn in. nil when carving is not possible here.
function Shapes.carved(
	parent: Instance,
	name: string,
	key: string,
	smooth: number, -- edges flatter than this are shaded round; 0 keeps facets
	draw: () -> BasePart,
	scale: Vector3,
	at: CFrame,
	color: Color3,
	look: Look?
): BasePart?
	local original = masters[key]
	if original == nil then
		local good, made = pcall(draw)
		if good then
			local shape = made :: PartOperation
			shape.UsePartColor = true
			shape.SmoothingAngle = smooth
			original = shape
		else
			warn(`[MushroomHill] {key} could not be carved, plain parts instead: {made}`)
			original = false
		end
		masters[key] = original :: any
	end
	if not original then
		return nil
	end
	local shape = original :: PartOperation
	local turned = shape.CFrame.Rotation
	local size = shape.Size * turned:VectorToObjectSpace(scale):Abs()
	local chosen: Look = look or {}
	local solid = chosen.collide == true
	local material = chosen.material or Enum.Material.SmoothPlastic
	local transparency = chosen.transparency or 0
	local part = shape:Clone()
	part.Name = name
	part.Size = size
	part.CFrame = at * CFrame.new(shape.CFrame.Position * scale) * turned
	part.Color = color
	part.Material = material
	part.Transparency = transparency
	part.Reflectance = chosen.reflectance or 0
	part.Anchored = true
	part.CanCollide = solid
	part.CanQuery = solid
	part.CanTouch = false
	part.CastShadow = math.max(size.X, size.Y, size.Z) >= 3 and transparency < 0.5 and material ~= Enum.Material.Neon
	part.Parent = parent
	return part
end

-- Half ball standing on `at`, radii = (x, height, z). Solid ones carry players (convex hull).
function Shapes.dome(parent: Instance, name: string, radii: Vector3, at: CFrame, color: Color3, look: Look?): BasePart
	local solid = look ~= nil and look.collide == true
	local good, part = pcall(function()
		return Kit.carved(parent, name, if solid then "SolidDome" else "HalfBall", radii, at, color, look)
	end)
	if good then
		return part
	end
	-- Plain version: an egg that reaches a little below the edge. Eggs collide as boxes, so solid ones get a hidden disc.
	if solid then
		Shapes.wall(parent, name .. "Floor", "Upright", v3(radii.X * 1.5, radii.Y * 0.7, radii.Z * 1.5), at * CFrame.new(0, radii.Y * 0.35, 0))
	end
	local size = v3(radii.X * 2, radii.Y * 1.24, radii.Z * 2)
	return Kit.part(parent, name, "Egg", size, at * CFrame.new(0, radii.Y * 0.38, 0), color, {
		material = if look then look.material else nil,
		transparency = if look then look.transparency else nil,
	})
end

-- Lying ring; without carving a circle of eggs.
function Shapes.hoop(parent: Instance, name: string, outer: number, inner: number, height: number, at: CFrame, color: Color3, look: Look?)
	local good = pcall(function()
		return Kit.carved(parent, name, Kit.ring(outer, inner, height), Vector3.one, at, color, look)
	end)
	if good then
		return
	end
	local thick = (outer - inner) / 2
	local middle = (outer + inner) / 4
	for index = 1, 12 do
		local size = v3(middle * 0.62, height, thick)
		Kit.part(parent, string.format("%s_%02d", name, index), "Egg", size, Shapes.around(at, index * 30, middle), color, {
			material = if look then look.material else nil,
		})
	end
end

-- Mushroom parts ------------------------------------------------------------------

-- Lens on a dome. `reach` 0 = top, 1 = edge. Towards the edge the dome curves more, so the lens gets thicker.
-- Example: dome 10 wide (radius 5) and 3 high, reach 0: direction (0, 3, 0), the lens lies flat at y 3.
function Shapes.spot(parent: Instance, name: string, at: CFrame, radii: Vector3, degrees: number, reach: number, size: number, color: Color3, look: Look?): Part
	local angle = math.rad(degrees)
	local direction = v3(-math.sin(angle) * reach, math.sqrt(math.max(1 - reach * reach, 0.0001)), -math.cos(angle) * reach) * radii
	local frame = Kit.onEgg(Vector3.zero, radii, direction)
	local thick = math.max(size * (0.17 + 0.2 * reach * reach), 0.2)
	local part = Kit.part(parent, name, "Egg", v3(size, thick, size), at * frame, color, look)
	part.CastShadow = false
	return part
end

-- `at` = middle of the cap's edge, Y points out of the top. Returns the dome.
function Shapes.cap(parent: Instance, at: CFrame, spec: CapSpec): BasePart
	local prefix = spec.prefix or ""
	local radius, height, look = spec.radius, spec.height, spec.tones
	local radii = v3(radius, height, radius)
	local dome = Shapes.dome(parent, prefix .. "Cap", radii, at, look.cap, { collide = spec.solid == true })
	-- A lip that is as high as the dome turns a flat cap into a bun, so it follows the smaller of the two measures.
	local lip = math.min(height * 0.5, radius * 0.34)
	if spec.lip ~= false then
		Kit.part(parent, prefix .. "Lip", "Egg", v3(radius * 2, lip, radius * 2), at, look.lip)
	end
	if spec.gills ~= false then
		local size = v3(radius * 1.7, lip * 1.3, radius * 1.7)
		local gills = Kit.part(parent, prefix .. "Gills", "Egg", size, at * CFrame.new(0, -lip * 0.14, 0), look.gills)
		if radius >= 2.5 then
			Kit.glowsAtNight(gills, mix(P.lilac, P.pink, 0.4))
		end
	end
	local count = spec.spots or 6
	local turn = if spec.rng then spec.rng:NextNumber(0, 360) else 20
	local ring = math.max(math.min(count - 1, 5), 1)
	for index = 1, count do
		local name = string.format("%sSpot_%02d", prefix, index)
		if index == 1 then
			Shapes.spot(parent, name, at, radii, turn, 0.2, radius * 0.62, look.spot)
		elseif index <= 6 then
			local share = if index % 2 == 0 then 0.46 else 0.32
			Shapes.spot(parent, name, at, radii, turn + 150 + (index - 2) * 360 / ring, if index % 2 == 0 then 0.68 else 0.74, radius * share, look.spot)
		else
			Shapes.spot(parent, name, at, radii, turn + 186 + (index - 7) * 72, 0.92, radius * 0.2, look.spot)
		end
	end
	return dome
end

-- A pear: wide at the ground, narrow neck. One egg, no steps. `at` on the ground, `width` = widest place.
-- The egg reaches from -0.72 to 1.08 heights, so at the neck (1.0) it is still 0.41 times as wide.
-- Players run into the hidden post, eggs themselves never collide.
function Shapes.stem(parent: Instance, at: CFrame, height: number, width: number, color: Color3, solid: boolean?, name: string?): BasePart
	local label = name or "Stem"
	local egg = Kit.part(parent, label, "Egg", v3(width, height * 1.8, width), at * CFrame.new(0, height * 0.18, 0), color)
	if solid then
		Shapes.wall(parent, label .. "Post", "Upright", v3(width * 0.74, height, width * 0.74), at * CFrame.new(0, height / 2, 0))
	end
	return egg
end

-- Rounded rail or root along `points`: one cylinder per stretch, long enough to close the bends.
function Shapes.tube(parent: Instance, name: string, points: { Vector3 }, thickness: number, color: Color3, look: Look?): { Part }
	local parts: { Part } = {}
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local long = (b - a).Magnitude
		-- lookAt has no heading for a line that runs straight up, so give it another up axis there.
		local steep = math.abs((b - a).Unit.Y) > 0.98
		local frame = CFrame.lookAt((a + b) / 2, b, if steep then Vector3.xAxis else Vector3.yAxis)
		local size = v3(thickness, thickness, long + thickness * 0.35)
		table.insert(parts, Kit.part(parent, string.format("%s_%02d", name, index), "Front", size, frame, color, look))
	end
	return parts
end

-- One crystal: six sides, a blunt point. Size as seen: (thickness, length, thickness), standing on `at`.
-- Drawn with thickness 1 (between two flat sides) and length 3, then stretched.
function Shapes.crystal(parent: Instance, name: string, at: CFrame, thickness: number, length: number, color: Color3, look: Look?): BasePart
	local part = Shapes.carved(parent, name, "Crystal", 0, function(): BasePart
		local side = 1 / math.sqrt(3)
		local pieces = { Shapes.raw("Block", v3(1, 3, side * 2), CFrame.new(0, 1.5, 0)) }
		for index = 1, 2 do
			table.insert(pieces, Shapes.raw("Block", v3(1, 3.2, side * 2), CFrame.new(0, 1.5, 0) * CFrame.Angles(0, math.rad(60 * index), 0)))
		end
		local prism = Shapes.combine("intersect", pieces)
		local cuts = { prism }
		for index = 1, 6 do
			-- A block that sits on the plane through the tip, tilted 38 degrees off the axis of the crystal.
			local plane = CFrame.new(0, 3.06, 0) * CFrame.Angles(0, math.rad(60 * index), 0) * CFrame.Angles(0, 0, math.rad(-52))
			table.insert(cuts, Shapes.raw("Block", v3(4, 2, 4), plane * CFrame.new(0, 1, 0)))
		end
		return Shapes.combine("subtract", cuts)
	end, v3(thickness, length / 3, thickness), at, color, look)
	if part then
		return part
	end
	return Kit.part(parent, name, "Block", v3(thickness * 0.8, length, thickness * 0.8), at * CFrame.new(0, length / 2, 0) * CFrame.Angles(0, math.rad(45), 0), color, look)
end

Shapes.GLASS = { material = Enum.Material.Glass, transparency = 0.22, reflectance = 0.05 } :: Look
Shapes.NEON = { material = Enum.Material.Neon } :: Look
Shapes.SOLID = { collide = true } :: Look

-- Glass crystal with a neon core that is two thirds as long. Two parts.
function Shapes.glowCrystal(parent: Instance, name: string, at: CFrame, thickness: number, length: number, color: Color3)
	Shapes.crystal(parent, name, at, thickness, length, color, Shapes.GLASS)
	Shapes.crystal(parent, name .. "Core", at * CFrame.new(0, length * 0.05, 0), thickness * 0.42, length * 0.72, mix(color, P.white, 0.45), Shapes.NEON)
end

-- Every builder ends with this: pivot on the ground at the base centre.
function Shapes.finish(model: Model, primary: BasePart, at: CFrame): Model
	Kit.setPivot(model, primary, at)
	return model
end

function Shapes.count(model: Instance): number
	local parts = 0
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			parts += 1
		end
	end
	return parts
end

return table.freeze(Shapes)
