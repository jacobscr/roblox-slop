--!strict
-- Plants of the meadow: small clumps that cover the ground by the thousand, and giants to walk under or stand on.
-- Edit mode only.
--   Flora.reset()     before a build, right after Kit.begin
--   Flora.prepare()   optional: carves every shape now, so that a broken one shows up at once
--   Flora.replace()   puts a mesh in the place of a carved plant, for the catalog and the carpet alike
--   Flora.carpet()    last of all, when everything large stands
-- Front is -Z, pivots are on the ground. All palettes have the same keys, so any palette fits any plant. Never gold.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context
type Rules = Kit.Rules
export type Palette = Kit.Palette
export type Build = (parent: Instance, at: CFrame, scale: number, palette: Palette, rng: Random) -> Model | BasePart

local rgb = Color3.fromRGB
local v3 = Vector3.new
local ONE = Vector3.one
local HERE = CFrame.identity
local WHITE = Kit.WHITE

local Flora = {}

-- Limits per piece at scale 1. Flora.carpet warns about a family that breaks them.
Flora.BUDGET = { clumpParts = 3, clumpTriangles = 250, giantParts = 40, giantTriangles = 6000 }

-- Palettes -------------------------------------------------------------------

-- leaf, leafLight, leafDark, stem: greens. bloom, bloomLight: petals and caps. center: heart of a flower, also its
-- colour at night. bark, crown, crownDark: trees. stone, moss: pebbles.
local function palette(leaf: Color3, bloom: Color3, center: Color3, bark: Color3, crown: Color3): Palette
	return {
		leaf = leaf,
		leafLight = Kit.mix(leaf, WHITE, 0.32),
		leafDark = Kit.mix(leaf, rgb(44, 120, 140), 0.32),
		stem = Kit.mix(leaf, rgb(60, 150, 140), 0.35),
		bloom = bloom,
		bloomLight = Kit.mix(bloom, WHITE, 0.5),
		center = center,
		bark = bark,
		crown = crown,
		crownDark = Kit.mix(crown, rgb(120, 70, 160), 0.24),
		stone = rgb(204, 176, 220),
		moss = Kit.mix(leaf, WHITE, 0.12),
	}
end

local CREAM, PINK, BARK = rgb(255, 240, 222), rgb(255, 158, 178), rgb(172, 124, 132)

Flora.palettes = {
	mint = palette(rgb(86, 200, 168), PINK, CREAM, BARK, rgb(122, 222, 192)),
	lagoon = palette(rgb(64, 182, 184), rgb(190, 150, 255), CREAM, rgb(150, 120, 160), rgb(104, 208, 212)),
	pink = palette(rgb(96, 204, 180), rgb(255, 146, 182), rgb(255, 226, 232), BARK, rgb(255, 172, 192)),
	lilac = palette(rgb(80, 190, 178), rgb(182, 144, 250), PINK, rgb(150, 116, 150), rgb(202, 172, 255)),
	cream = palette(rgb(112, 212, 176), CREAM, rgb(255, 138, 128), rgb(188, 142, 142), rgb(255, 226, 214)),
	coral = palette(rgb(92, 204, 172), rgb(255, 138, 128), CREAM, rgb(164, 112, 128), rgb(255, 164, 152)),
	berry = palette(rgb(72, 186, 166), rgb(214, 84, 130), PINK, rgb(140, 100, 130), rgb(232, 124, 164)),
} :: { [string]: Palette }

-- In a fixed order, so that a seed always gives the same meadow.
local PALETTE_ORDER = { "mint", "pink", "lilac", "cream", "lagoon", "coral", "berry" }

-- Carving --------------------------------------------------------------------
-- Same way as in Kit: the first piece gives a union its axes, so it must only be turned by right angles.

type Shape = {
	smooth: number, -- edges flatter than this many degrees are shaded round
	build: () -> BasePart,
}

-- Shapes are carved this much larger than they are used: thin tips stay well above the limits of the solver.
local GROW = 4

local shapes: { [string]: Shape } = {}
local masters: { [string]: PartOperation } = {}

local UPRIGHT = CFrame.Angles(0, 0, math.rad(90))
local FRONT = CFrame.Angles(0, math.rad(90), 0)
local BOX, HULL, WALK = Enum.CollisionFidelity.Box, Enum.CollisionFidelity.Hull, Enum.CollisionFidelity.PreciseConvexDecomposition

local function turn(x: number, y: number, z: number): CFrame
	return CFrame.Angles(math.rad(x), math.rad(y), math.rad(z))
end

local function yaw(degrees: number): CFrame
	return CFrame.Angles(0, math.rad(degrees), 0)
end

local function grown(at: CFrame): CFrame
	return CFrame.new(at.Position * GROW) * at.Rotation
end

-- Sizes as seen, like in Kit.part: Upright = (diameter, height, diameter), Front = (diameter, diameter, depth).
local function raw(shape: "Block" | "Upright" | "Front" | "Side", size: Vector3, at: CFrame): BasePart
	local part = Instance.new("Part")
	part.Anchored = true
	local real, turned = size, at
	if shape ~= "Block" then
		part.Shape = Enum.PartType.Cylinder
		if shape == "Upright" then
			real, turned = v3(size.Y, size.X, size.Z), at * UPRIGHT
		elseif shape == "Front" then
			real, turned = v3(size.Z, size.Y, size.X), at * FRONT
		end
	end
	part.Size = real * GROW
	part.CFrame = grown(turned)
	return part
end

local function isSquare(frame: CFrame): boolean
	for _, axis in { frame.XVector, frame.YVector, frame.ZVector } do
		if math.max(math.abs(axis.X), math.abs(axis.Y), math.abs(axis.Z)) < 0.9999 then
			return false
		end
	end
	return true
end

-- Uses up `parts`.
local function combine(operation: "union" | "subtract" | "intersect", parts: { BasePart }, collision: Enum.CollisionFidelity?): BasePart
	local options = {
		CollisionFidelity = collision or BOX,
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
			assert(result, "intersect left nothing over")
		end
	end
	assert(result, `{operation} left nothing over`)
	for _, part in parts do
		part:Destroy()
	end
	result.CFrame = home * result.CFrame
	return result
end

local function join(parts: { BasePart }, collision: Enum.CollisionFidelity?): BasePart
	assert(isSquare(parts[1].CFrame), "the first piece of a union must not be turned")
	return combine("union", parts, collision)
end

local function define(key: string, smooth: number, build: () -> BasePart)
	assert(shapes[key] == nil, key)
	shapes[key] = { smooth = smooth, build = build }
end

local function master(key: string): PartOperation
	local known = masters[key]
	if known then
		return known
	end
	local shape = shapes[key]
	assert(shape, `Flora has no shape {key}`)
	local good, made = pcall(shape.build)
	if not good then
		error(`Flora shape {key}: {made}`, 0)
	end
	local operation = (made :: any) :: PartOperation
	operation.UsePartColor = true
	operation.SmoothingAngle = shape.smooth
	masters[key] = operation
	return operation
end

-- Size and frame of a shape stretched along the axes it was drawn in, in carving size.
local function stretched(original: PartOperation, stretch: Vector3): (Vector3, CFrame)
	local turned = original.CFrame.Rotation
	return original.Size * turned:VectorToObjectSpace(stretch):Abs(), CFrame.new(original.CFrame.Position * stretch) * turned
end

-- A copy to carve with.
local function copyOf(key: string, at: CFrame, stretch: Vector3?): BasePart
	local original = master(key)
	local part = original:Clone()
	local size, frame = stretched(original, stretch or ONE)
	part.Size = size
	part.CFrame = grown(at) * frame
	return part
end

function Flora.reset()
	for _, old in masters do
		old:Destroy()
	end
	table.clear(masters)
end

-- Triangles per shape.
function Flora.prepare(): { [string]: number }
	local triangles: { [string]: number } = {}
	for key in shapes do
		triangles[key] = master(key).TriangleCount
	end
	return triangles
end

-- Building blocks ------------------------------------------------------------

-- A block whose inner face runs through (y1, z1) and (y2, z2) of `frame`, y2 > y1; it cuts away everything towards +Z.
local function trim(frame: CFrame, y1: number, z1: number, y2: number, z2: number, wide: number, deep: number): BasePart
	local along = v3(0, y2 - y1, z2 - z1)
	local up = along.Unit
	local out = Vector3.xAxis:Cross(up)
	local middle = v3(0, (y1 + y2) / 2, (z1 + z2) / 2) + out * (deep / 2)
	return raw("Block", v3(wide, along.Magnitude + deep * 4, deep), frame * CFrame.fromMatrix(middle, Vector3.xAxis, up, out))
end

type Blade = {
	radius: number, -- of the arc it bends along
	angle: number, -- how far it follows that arc; 90 = the tip lies flat, more = it hangs
	width: number,
	thick: number, -- at the root, the tip runs out to nothing
	cut: "spike" | "kite" | "lens",
	root: number, -- how deep it goes into the ground
}

-- Leaf that grows up from the origin and bends over to +X. Two shifted circles leave a sickle, then the outline is cut.
local function blade(spec: Blade): BasePart
	local r, w, root = spec.radius, spec.width, spec.root
	local a = math.rad(spec.angle)
	local tip = v3(r - r * math.cos(a), r * math.sin(a), 0)
	local long, up = tip.Magnitude, tip.Unit
	local chord = CFrame.fromMatrix(Vector3.zero, up:Cross(Vector3.zAxis), up, Vector3.zAxis)
	local parts: { BasePart } = {
		raw("Front", v3(2 * r, 2 * r, w), CFrame.new(r, 0, 0)),
		raw("Front", v3(2 * r, 2 * r, w * 2), CFrame.new(r + spec.thick, spec.thick / math.tan(a), 0)),
		raw("Block", v3(5 * r, 2 * r, w * 2), CFrame.new(r, -root - r, 0)),
	}
	if spec.cut ~= "lens" then
		for _, side in { chord, chord * yaw(180) } do
			if spec.cut == "spike" then
				table.insert(parts, trim(side, -root, w * 0.5, long, w * 0.05, 3 * r, w))
			else
				table.insert(parts, trim(side, 0, w * 0.2, long * 0.42, w * 0.49, 3 * r, w))
				table.insert(parts, trim(side, long * 0.42, w * 0.49, long, w * 0.03, 3 * r, w))
			end
		end
		return combine("subtract", parts)
	end
	local half, middle = long * 0.56, long * 0.45
	local arc = (half * half + w * w / 4) / w
	local round = v3(3 * r, 2 * arc, 2 * arc)
	return combine("intersect", {
		combine("subtract", parts),
		raw("Side", round, chord * CFrame.new(0, middle, arc - w / 2)),
		raw("Side", round, chord * CFrame.new(0, middle, w / 2 - arc)),
	})
end

-- Truncated cones, 1 wide at the foot and 1 high. Chains of them make trunks and stalks.
local TAPER: { [string]: number } = {}
local function defineLimb(sides: number, taper: number): string
	local key = `Limb {sides} {taper}`
	TAPER[key] = taper
	define(key, 60, function(): BasePart
		local parts: { BasePart } = { raw("Block", v3(1.3, 1, 1.3), CFrame.new(0, 0.5, 0)) }
		for index = 1, sides do
			table.insert(parts, trim(yaw(index * 360 / sides), 0, 0.5, 1, 0.5 * taper, 2, 0.8))
		end
		return combine("subtract", parts)
	end)
	return key
end
local TRUNK = defineLimb(8, 0.88)
local STALK = defineLimb(6, 0.9)
local CURL = defineLimb(6, 0.87)
local ROOT = defineLimb(6, 0.5)
local THIN = defineLimb(4, 0.7)

type Step = { number } -- length, degrees it leans further to +X
type Ring = { at: CFrame, length: number, diameter: number }

-- Frames along a chain of limbs; the last one is the open end.
local function trace(key: string, start: CFrame, diameter: number, steps: { Step }): { Ring }
	local rings: { Ring } = {}
	local at, d = start, diameter
	for _, step in steps do
		at *= turn(0, 0, -step[2])
		table.insert(rings, { at = at, length = step[1], diameter = d })
		at *= CFrame.new(0, step[1] - 0.12 * d, 0)
		d *= TAPER[key]
	end
	table.insert(rings, { at = at, length = 0, diameter = d })
	return rings
end

local function addChain(parts: { BasePart }, key: string, start: CFrame, diameter: number, steps: { Step })
	local rings = trace(key, start, diameter, steps)
	for index = 1, #rings - 1 do
		local ring = rings[index]
		table.insert(parts, copyOf(key, ring.at, v3(ring.diameter, ring.length, ring.diameter)))
	end
end

-- Roots that leave the trunk steeply and run out flat.
local function addRoots(parts: { BasePart }, count: number, radius: number, height: number, thick: number, length: number)
	for index = 1, count do
		local wobble = math.sin(index * 2.4)
		local out = yaw(15 + index * 360 / count + wobble * 10) * CFrame.new(radius, height * (1 + wobble * 0.15), 0)
		addChain(parts, ROOT, out, thick * (1 + wobble * 0.15), { { length * 0.55, 142 }, { length * (0.75 + wobble * 0.12), -36 } })
	end
end

-- Crossed cylinders: a soft body for a fraction of what a ball costs. Radius 1.
local function puff(crossings: number): BasePart
	local parts: { BasePart } = {}
	for index = 0, crossings - 1 do
		table.insert(parts, raw("Front", v3(2, 2, 3), yaw(index * 180 / crossings)))
	end
	return combine("intersect", parts)
end
define("Puff8", 80, function(): BasePart
	return puff(4)
end)
-- Upper half. The cut lies a little below the middle, so that it does not run through corners of the cylinders.
local function dome(crossings: number): BasePart
	return combine("subtract", { puff(crossings), raw("Block", v3(4, 2, 4), CFrame.new(0, -1.09, 0)) })
end
define("Dome6", 60, function(): BasePart
	return dome(3)
end)
define("Dome8", 50, function(): BasePart
	return dome(4)
end)
-- Lying plates, 1 wide and 1 high: eight corners, and one that is pointed at both ends of X.
define("Oct", 50, function(): BasePart
	return combine("intersect", { raw("Block", ONE, HERE), raw("Block", v3(1, 2, 1), yaw(45)) })
end)
define("Hex", 50, function(): BasePart
	local parts: { BasePart } = { raw("Block", ONE, HERE) }
	for _, x in { -1, 1 } do
		for _, z in { -1, 1 } do
			local along, across = v3(x, 0, 0), v3(0, 0, z)
			local frame = CFrame.fromMatrix(Vector3.zero, along:Cross(across), along, across)
			table.insert(parts, trim(frame, 0.18, 0.5, 0.5, 0.2, 3, 0.6))
		end
	end
	return combine("subtract", parts)
end)
-- A small bud, radius about 0.5.
define("Bead", 100, function(): BasePart
	return combine("intersect", { copyOf("Oct", turn(90, 0, 0), v3(1, 1.4, 1)), copyOf("Oct", turn(0, 0, 90), v3(1, 1.4, 1)) })
end)

-- Shapes of the small clumps --------------------------------------------------

define("BladeTall", 45, function(): BasePart
	return blade({ radius = 4.4, angle = 46, width = 0.62, thick = 0.24, cut = "spike", root = 0.3 })
end)
define("BladeBent", 45, function(): BasePart
	return blade({ radius = 1.7, angle = 82, width = 0.6, thick = 0.22, cut = "spike", root = 0.3 })
end)
define("LeafSmall", 45, function(): BasePart
	return blade({ radius = 1.9, angle = 84, width = 1.15, thick = 0.2, cut = "kite", root = 0.3 })
end)
define("LeafBroad", 45, function(): BasePart
	return blade({ radius = 2.5, angle = 86, width = 1.8, thick = 0.26, cut = "kite", root = 0.3 })
end)

type Growth = { string | number } -- shape, yaw, degrees it leans outwards, size, distance from the middle
local function clump(list: { Growth }): { BasePart }
	local parts: { BasePart } = {}
	for _, item in list do
		local key, facing, lean, size, out = item[1] :: string, item[2] :: number, item[3] :: number, item[4] :: number, item[5] :: number
		table.insert(parts, copyOf(key, yaw(facing) * CFrame.new(out, 0, 0) * turn(0, 0, -lean), ONE * size))
	end
	return parts
end

type Spot = { number } -- x, height, z, size, yaw, tilt to the front
local function headOf(spot: Spot): CFrame
	return CFrame.new(spot[1], spot[2], spot[3]) * yaw(spot[5]) * turn(-spot[6], 0, 0)
end
-- Straight stalk from the ground to a head.
local function stalkTo(spot: Spot, thick: number): BasePart
	local foot = v3(spot[1] * 0.45, -0.3, spot[3] * 0.45)
	local along = headOf(spot).Position - foot
	local side = along.Unit:Cross(Vector3.zAxis).Unit
	return copyOf(THIN, CFrame.fromMatrix(foot, side, along.Unit), v3(thick, along.Magnitude, thick))
end

define("Grass", 45, function(): BasePart
	return join(clump({
		{ "BladeTall", 0, 0, 0.98, 0.05 }, { "BladeTall", 140, 4, 0.78, 0.15 }, { "BladeTall", 235, 9, 0.6, 0.3 },
		{ "BladeBent", 70, 4, 1, 0.25 }, { "BladeBent", 190, 2, 0.85, 0.3 }, { "BladeBent", 305, 6, 0.75, 0.3 },
	}))
end)
define("GrassLow", 45, function(): BasePart
	return join(clump({
		{ "BladeBent", 0, 0, 0.95, 0.3 }, { "BladeBent", 66, 12, 0.7, 0.5 }, { "BladeBent", 128, 0, 0.85, 0.35 },
		{ "BladeBent", 200, 14, 0.65, 0.55 }, { "BladeBent", 262, 4, 0.8, 0.35 },
	}))
end)

local CLOVER: { Spot } = { { 0, 0.95, 0, 1.15, 0, 0 }, { 1.15, 0.62, 0.45, 1, 50, 12 }, { -0.85, 0.72, 0.95, 0.95, 170, 12 } }
define("Clover", 50, function(): BasePart
	local parts: { BasePart } = {}
	for index, spot in CLOVER do
		for leaf = 0, 2 do
			local tilt = if index == 1 and leaf == 0 then HERE else turn(0, 0, 13)
			local at = headOf(spot) * yaw(leaf * 120) * CFrame.new(0.5 * spot[4], 0, 0) * tilt
			table.insert(parts, copyOf("Hex", at, v3(0.98, 0.15, 0.92) * spot[4]))
		end
		table.insert(parts, stalkTo(spot, 0.16))
	end
	return join(parts)
end)
define("CloverBloom", 100, function(): BasePart
	return join({
		copyOf("Bead", CFrame.new(0.55, 1.25, -0.5), v3(0.62, 0.74, 0.62)),
		copyOf("Bead", CFrame.new(-0.85, 1, -0.3), v3(0.48, 0.58, 0.48)),
	})
end)

local DAISIES: { Spot } = { { 0.1, 1.85, 0, 1.5, 0, 24 }, { 1.05, 1.2, 0.5, 1.25, 25, 30 }, { -0.95, 1.4, 0.55, 1.1, -30, 28 } }
define("DaisyHeads", 50, function(): BasePart
	local parts: { BasePart } = { copyOf("Oct", CFrame.new(0.1, 1.7, 0.04), v3(0.24, 0.2, 0.24)) }
	for _, spot in DAISIES do
		for index = 0, 2 do
			table.insert(parts, copyOf("Hex", headOf(spot) * yaw(index * 60), v3(1, 0.13, 0.34) * spot[4]))
		end
	end
	return join(parts)
end)
define("DaisyHearts", 60, function(): BasePart
	local parts: { BasePart } = { copyOf("Oct", CFrame.new(0.1, 1.8, 0.02), v3(0.2, 0.2, 0.2)) }
	for _, spot in DAISIES do
		table.insert(parts, copyOf("Oct", headOf(spot) * CFrame.new(0, 0.07, 0), v3(0.34, 0.2, 0.34) * spot[4]))
	end
	return join(parts)
end)
define("DaisyStems", 45, function(): BasePart
	local parts = clump({ { "LeafSmall", 90, 0, 0.5, 0.2 }, { "LeafSmall", 215, 6, 0.42, 0.25 }, { "LeafSmall", 330, 6, 0.46, 0.25 } })
	for _, spot in DAISIES do
		table.insert(parts, stalkTo(spot, 0.2))
	end
	return join(parts)
end)

define("BellSmall", 70, function(): BasePart -- hangs down from the origin, 1 high
	return combine("subtract", {
		copyOf("Dome6", CFrame.new(0, -1, 0), v3(0.42, 1, 0.42)),
		raw("Upright", v3(0.62, 0.5, 0.62), CFrame.new(0, -1.05, 0)),
	})
end)
local BELLS: { { number } } = { { 0, 1 }, { 125, 0.8 }, { 245, 0.68 } } -- yaw, size
local function bellStalk(bell: { number }): (CFrame, number, { Step })
	local s = bell[2]
	return yaw(bell[1]) * CFrame.new(0.12, -0.3, 0), 0.26 * s, { { 1.1 * s, 0 }, { 0.95 * s, 24 }, { 0.6 * s, 46 }, { 0.42 * s, 50 } }
end
define("BellStems", 60, function(): BasePart
	local parts: { BasePart } = {}
	for _, bell in BELLS do
		local start, thick, steps = bellStalk(bell)
		addChain(parts, THIN, start, thick, steps)
	end
	table.insert(parts, copyOf("BladeBent", yaw(60), ONE * 0.72))
	table.insert(parts, copyOf("BladeBent", yaw(185), ONE * 0.6))
	return join(parts)
end)
define("BellCups", 70, function(): BasePart
	local parts: { BasePart } = {}
	for _, bell in BELLS do
		local start, thick, steps = bellStalk(bell)
		local rings = trace(THIN, start, thick, steps)
		table.insert(parts, copyOf("BellSmall", CFrame.new(rings[#rings].at.Position + v3(0, 0.08, 0)), ONE * bell[2]))
	end
	return join(parts)
end)

-- One arching frond: a spine with pairs of leaflets that get shorter towards the tip.
define("Frond", 50, function(): BasePart
	local parts: { BasePart } = { blade({ radius = 2.5, angle = 88, width = 0.34, thick = 0.2, cut = "spike", root = 0.3 }) }
	for index = 1, 5 do
		local angle = math.rad(10 + index * 13)
		local along = v3(math.sin(angle), math.cos(angle), 0)
		local out = v3(-math.cos(angle), math.sin(angle), 0)
		local position = v3(2.5, 0, 0) + out * 2.44
		local frame = CFrame.fromMatrix(position, along, out, along:Cross(out))
		local long = 1.9 * math.sin(math.rad(38 + index * 22)) + 0.12
		table.insert(parts, copyOf("Hex", frame * yaw(90), v3(long, 0.1, 0.38)))
	end
	return join(parts)
end)
define("Fern", 50, function(): BasePart
	return join(clump({ { "Frond", 0, 0, 1, 0.15 }, { "Frond", 92, 6, 0.85, 0.15 }, { "Frond", 178, -4, 0.95, 0.15 }, { "Frond", 268, 4, 0.8, 0.15 } }))
end)

local MUSHROOMS: { Spot } = { { 0, 1.9, 0, 1.15, 0, 0 }, { 1.15, 1.15, 0.35, 0.8, 100, 12 }, { -0.75, 0.85, 0.85, 0.62, 220, 14 } }
define("ShroomCaps", 60, function(): BasePart
	local parts: { BasePart } = {}
	for _, spot in MUSHROOMS do
		table.insert(parts, copyOf("Dome6", headOf(spot), v3(1, 0.92, 1) * spot[4]))
	end
	return join(parts)
end)
define("ShroomStems", 60, function(): BasePart -- with the pale underside of the caps
	local parts: { BasePart } = {}
	for _, spot in MUSHROOMS do
		table.insert(parts, copyOf("Oct", headOf(spot) * CFrame.new(0, -0.12 * spot[4], 0), v3(1.55, 0.16, 1.55) * spot[4]))
		table.insert(parts, stalkTo(spot, 0.62 * spot[4]))
	end
	return join(parts)
end)

-- Three blocks turned against each other: a stone with worn edges.
define("Stone", 62, function(): BasePart
	return combine("intersect", {
		raw("Block", v3(2, 1.5, 1.7), HERE),
		raw("Block", v3(1.9, 1.7, 1.9), turn(38, 42, 10)),
		raw("Block", v3(2.1, 1.7, 1.8), turn(-34, 14, 40)),
	})
end)
local PEBBLES: { Spot } = { { 0, 0.35, 0, 1, 0, 0 }, { 1.35, 0.2, 0.5, 0.62, 65, 14 }, { -1.1, 0.14, 0.75, 0.5, 140, 10 }, { 0.45, 0.12, -1.15, 0.42, 200, 12 } }
define("Pebbles", 62, function(): BasePart
	local parts: { BasePart } = {}
	for _, spot in PEBBLES do
		table.insert(parts, copyOf("Stone", headOf(spot), v3(1, 0.9, 1) * spot[4]))
	end
	return join(parts)
end)
define("PebbleMoss", 62, function(): BasePart -- a slightly larger copy of the big stone, only its top
	return combine("subtract", {
		copyOf("Stone", CFrame.new(0, 0.35, 0), v3(1.07, 0.97, 1.07)),
		raw("Block", v3(6, 2, 6), CFrame.new(-0.2, -0.4, 0) * turn(6, 0, 16)),
	})
end)

define("Curl", 70, function(): BasePart -- a young fern, still rolled up
	local parts: { BasePart } = {}
	addChain(parts, CURL, CFrame.new(0, -0.3, 0), 0.44, {
		{ 1.1, 0 }, { 0.95, -9 }, { 0.75, 14 }, { 0.6, 34 }, { 0.5, 42 }, { 0.42, 46 }, { 0.36, 50 }, { 0.3, 54 },
	})
	return join(parts)
end)
define("Sprouts", 70, function(): BasePart
	return join(clump({ { "Curl", 0, 0, 1, 0 }, { "Curl", 130, 10, 0.72, 0.25 }, { "Curl", 245, 12, 0.52, 0.35 } }))
end)

define("Reeds", 45, function(): BasePart
	local parts = clump({ { "BladeTall", 0, 0, 1.25, 0.1 }, { "BladeTall", 95, 3, 1.05, 0.25 }, { "BladeTall", 200, 5, 0.85, 0.3 }, { "BladeTall", 290, 2, 1.12, 0.2 } })
	table.insert(parts, stalkTo({ 0.35, 4.6, -0.3, 1, 0, 0 }, 0.3))
	table.insert(parts, stalkTo({ -0.7, 3.8, 0.35, 1, 0, 0 }, 0.3))
	return join(parts)
end)
define("ReedHeads", 100, function(): BasePart
	return join({
		copyOf("Bead", CFrame.new(0.34, 4.4, -0.29), v3(0.6, 1.5, 0.6)),
		copyOf("Bead", CFrame.new(-0.67, 3.6, 0.33), v3(0.52, 1.25, 0.52)),
	})
end)

define("HostaOuter", 45, function(): BasePart
	return join(clump({ { "LeafBroad", 0, 0, 1, 0.15 }, { "LeafBroad", 70, 6, 0.92, 0.15 }, { "LeafBroad", 144, 2, 1.05, 0.15 }, { "LeafBroad", 216, 8, 0.9, 0.15 }, { "LeafBroad", 290, 3, 0.98, 0.15 } }))
end)
define("HostaInner", 45, function(): BasePart
	return join({
		copyOf("Oct", HERE, v3(0.6, 0.6, 0.6)),
		table.unpack(clump({ { "LeafBroad", 35, -26, 0.95, 0.15 }, { "LeafBroad", 150, -20, 0.85, 0.15 }, { "LeafBroad", 275, -23, 0.78, 0.15 } })),
	})
end)

-- Shapes of the giants --------------------------------------------------------

-- Two cylinders, one turned by half a side: twice as many corners on a large arc.
local function bigArc(radius: number, depth: number, center: Vector3): BasePart
	local at = CFrame.new(center)
	return combine("intersect", { raw("Front", v3(2 * radius, 2 * radius, depth), at), raw("Front", v3(2 * radius, 2 * radius, depth + 1), at * turn(0, 0, 7.5)) })
end

-- Leaf that starts at the origin as a slope of 44 degrees and ends level, along +X.
local RAMP_RADIUS, RAMP_FROM, RAMP_HALF = 38, 44, 5.6
local RAMP_CENTER = v3(RAMP_RADIUS * math.sin(math.rad(RAMP_FROM)), -RAMP_RADIUS * math.cos(math.rad(RAMP_FROM)), 0)
local function rampPoint(angle: number, lift: number): Vector3
	local a = math.rad(angle)
	return RAMP_CENTER + v3(-math.sin(a), math.cos(a), 0) * (RAMP_RADIUS + lift)
end
local RAMP_LONG = rampPoint(-9, 0).X
local function rampLayer(lift: number, thick: number, depth: number): BasePart
	local radius = RAMP_RADIUS + lift
	return combine("subtract", { bigArc(radius, depth, RAMP_CENTER), bigArc(radius - thick, depth + 4, RAMP_CENTER) })
end
define("RampBlade", 40, function(): BasePart
	-- Seen from above a lens. Each half is tilted up a little, so there is a valley to walk in.
	local half = (RAMP_LONG + 7) / 2
	local arc = (half * half + RAMP_HALF * RAMP_HALF) / (2 * RAMP_HALF)
	local size, middle = v3(2 * arc, 90, 2 * arc), half - 7
	local right = combine("intersect", {
		rampLayer(0, 1.1, 2 * RAMP_HALF + 2),
		raw("Upright", size, CFrame.new(middle, 0, arc - RAMP_HALF)),
		raw("Upright", size, CFrame.new(middle, 0, RAMP_HALF - arc)),
	})
	local left = right:Clone()
	right = combine("subtract", { right, raw("Block", v3(200, 200, 40), CFrame.new(0, 0, -20)) })
	left = combine("subtract", { left, raw("Block", v3(200, 200, 40), CFrame.new(0, 0, 20)) })
	right.CFrame = turn(-9, 0, 0) * right.CFrame
	left.CFrame = turn(9, 0, 0) * left.CFrame
	return join({ raw("Block", v3(1, 0.4, 1), CFrame.new(rampPoint(20, -0.5))), right, left }, WALK)
end)
define("RampRibs", 50, function(): BasePart
	local rail = combine("intersect", { rampLayer(0.5, 1.2, 1.1), raw("Block", v3(RAMP_LONG, 60, 6), CFrame.new(RAMP_LONG / 2 - 3, 0, 0)) })
	local parts: { BasePart } = { rail }
	for index = 1, 5 do
		local angle = 33 - index * 7
		local reach = 4.4 * math.sin(math.rad(50 + index * 17))
		for _, side in { -1, 1 } do
			local frame = CFrame.new(rampPoint(angle, 0.28)) * turn(0, 0, angle) * turn(-9 * side, -34 * side, 0)
			table.insert(parts, raw("Block", v3(0.45, 0.4, reach), frame * CFrame.new(0, 0, side * reach / 2)))
		end
	end
	return join(parts)
end)

-- The rolled frond: a stalk that bends into a spiral and thins by the same share with every step.
local FROND_STEPS: { Step } = { { 4, 0 }, { 3.7, -7 }, { 3.4, -6 }, { 3.1, 8 }, { 2.9, 16 }, { 2.6, 24 } }
for index = 1, 13 do
	table.insert(FROND_STEPS, { 2.3 * 0.89 ^ index, 27 + index * 0.9 })
end
local FROND_START, FROND_THICK = CFrame.new(0, -1.2, 0), 2.5
define("FrondStalk", 70, function(): BasePart
	local parts: { BasePart } = {}
	addChain(parts, STALK, FROND_START, FROND_THICK, FROND_STEPS)
	return join(parts)
end)
define("FrondLeaflets", 45, function(): BasePart
	local parts: { BasePart } = { copyOf("Oct", CFrame.new(0, 0.8, 0), v3(1.6, 1, 1.6)) }
	for index, ring in trace(STALK, FROND_START, FROND_THICK, FROND_STEPS) do
		if index >= 3 and index <= 15 then
			local size = 1.5 * 0.93 ^ (index - 3) * math.min(1, 0.55 + (index - 3) * 0.15)
			for _, side in { -1, 1 } do
				local at = ring.at * CFrame.new(-ring.diameter * 0.3, ring.length * 0.5, side * ring.diameter * 0.3)
				table.insert(parts, copyOf("LeafSmall", at * yaw(180 + side * 38), ONE * size))
			end
		end
	end
	return join(parts)
end)

-- Hanging bell with a flared, scalloped rim, 4 high. The origin is where it hangs.
define("BellSolid", 70, function(): BasePart
	local sides: { BasePart } = {}
	for index = 0, 3 do
		local side = combine("subtract", {
			raw("Block", v3(4, 4, 6), CFrame.new(0, -2, 0)),
			raw("Front", v3(5, 5, 8), CFrame.new(3.85, -2.3, 0)),
			raw("Front", v3(5, 5, 8), CFrame.new(-3.85, -2.3, 0)),
			raw("Block", v3(3, 3, 8), CFrame.new(2.35, 0.1, 0) * turn(0, 0, 38)),
			raw("Block", v3(3, 3, 8), CFrame.new(-2.35, 0.1, 0) * turn(0, 0, -38)),
		})
		side.CFrame = yaw(index * 45) * side.CFrame
		table.insert(sides, side)
	end
	return combine("intersect", sides)
end)
define("BellGiant", 60, function(): BasePart
	local parts: { BasePart } = { copyOf("BellSolid", HERE), copyOf("BellSolid", CFrame.new(0, -0.55, 0), v3(0.84, 0.95, 0.84)) }
	for index = 0, 3 do
		table.insert(parts, raw("Front", v3(1.15, 1.15, 8), CFrame.new(0, -4.15, 0) * yaw(index * 45 + 22.5)))
	end
	return combine("subtract", parts)
end)

type Fork = { start: CFrame, thick: number, steps: { Step }, size: number }
type Branch = { step: number, yaw: number, thick: number, size: number, steps: { Step } }
-- Branches that leave a chain in its step `step`; `size` is for what hangs or lies at their end.
local function forksOf(rings: { Ring }, branches: { Branch }): { Fork }
	local list: { Fork } = {}
	for _, branch in branches do
		local ring = rings[branch.step]
		local start = CFrame.new((ring.at * CFrame.new(0, ring.length * 0.4, 0)).Position) * yaw(branch.yaw)
		table.insert(list, { start = start, thick = ring.diameter * branch.thick, steps = branch.steps, size = branch.size })
	end
	return list
end
local function endOf(fork: Fork): Vector3
	local rings = trace(STALK, fork.start, fork.thick, fork.steps)
	return rings[#rings].at.Position
end
local FOOT = CFrame.new(0, -1.5, 0)

type Stem = { limb: string, thick: number, steps: { Step }, branches: { Branch }, roots: { number } }
local function ringsOf(stem: Stem): { Ring }
	return trace(stem.limb, FOOT, stem.thick, stem.steps)
end
local function addStem(parts: { BasePart }, stem: Stem)
	addChain(parts, stem.limb, FOOT, stem.thick, stem.steps)
	for _, fork in forksOf(ringsOf(stem), stem.branches) do
		addChain(parts, STALK, fork.start, fork.thick, fork.steps)
	end
	addRoots(parts, stem.roots[1], stem.roots[2], stem.roots[3], stem.roots[4], stem.roots[5])
end

local BELL: Stem = {
	limb = STALK,
	thick = 1.9,
	steps = { { 4.4, 0 }, { 4.2, 6 }, { 4, 5 }, { 3.8, -6 }, { 3.4, -12 }, { 3, -22 }, { 2.6, -26 }, { 2.2, -30 }, { 1.8, -28 } },
	branches = {
		{ step = 3, yaw = 25, thick = 0.62, size = 1.05, steps = { { 2, 42 }, { 1.9, 22 }, { 1.7, 26 }, { 1.4, 34 } } },
		{ step = 5, yaw = 140, thick = 0.62, size = 0.86, steps = { { 1.7, 46 }, { 1.6, 24 }, { 1.4, 28 }, { 1.2, 34 } } },
		{ step = 6, yaw = 265, thick = 0.62, size = 0.76, steps = { { 1.5, 52 }, { 1.4, 26 }, { 1.2, 30 }, { 1, 34 } } },
	},
	roots = { 4, 0.4, 1.3, 1.2, 3 },
}
-- The trunk swings to and fro and has a branch for every plate of leaves.
local UMBRELLA: Stem = {
	limb = TRUNK,
	thick = 4.2,
	steps = { { 5, 0 }, { 4.8, 10 }, { 4.6, 9 }, { 4.4, -9 }, { 4.4, -15 }, { 4.2, -9 }, { 4, 10 } },
	branches = {
		{ step = 3, yaw = 5, thick = 0.6, size = 8, steps = { { 3.6, 52 }, { 3.4, 14 }, { 3, -24 } } },
		{ step = 4, yaw = 165, thick = 0.62, size = 7.4, steps = { { 3.8, 54 }, { 3.6, 12 }, { 3.2, -26 } } },
		{ step = 5, yaw = 275, thick = 0.56, size = 6.2, steps = { { 3, 50 }, { 2.8, 8 }, { 2.4, -28 } } },
	},
	roots = { 5, 0.9, 2.8, 2.4, 6.2 },
}
local WILLOW: Stem = {
	limb = TRUNK,
	thick = 4.6,
	steps = { { 5.2, 0 }, { 4.8, -9 }, { 4.4, -9 }, { 4.2, 10 } },
	branches = {
		{ step = 4, yaw = 20, thick = 0.72, size = 5.6, steps = { { 3.8, 36 }, { 3.6, 6 }, { 3.4, -10 } } },
		{ step = 4, yaw = 150, thick = 0.7, size = 5.2, steps = { { 3.8, 40 }, { 3.6, 4 }, { 3.2, -12 } } },
		{ step = 4, yaw = 265, thick = 0.66, size = 4.8, steps = { { 3.6, 42 }, { 3.4, 4 }, { 3, -12 } } },
	},
	roots = { 5, 1, 3, 2.6, 6.4 },
}
local BAOBAB: Stem = {
	limb = TRUNK,
	thick = 9.6,
	steps = { { 5, 0 }, { 5, 4 }, { 4.6, -5 }, { 4, 2 } },
	branches = {
		{ step = 4, yaw = 10, thick = 0.42, size = 5.4, steps = { { 4, 48 }, { 3.6, -4 }, { 3.2, -22 } } },
		{ step = 4, yaw = 88, thick = 0.38, size = 4.6, steps = { { 3.6, 56 }, { 3.4, -8 }, { 3, -24 } } },
		{ step = 4, yaw = 158, thick = 0.42, size = 5, steps = { { 4.4, 40 }, { 4, -6 }, { 3.4, -18 } } },
		{ step = 4, yaw = 232, thick = 0.36, size = 4.4, steps = { { 3.4, 58 }, { 3.2, -6 }, { 3, -26 } } },
		{ step = 4, yaw = 300, thick = 0.4, size = 4.8, steps = { { 4.6, 26 }, { 4.2, -6 }, { 3.6, -8 } } },
	},
	roots = { 6, 3, 3, 3.6, 7 },
}

define("BellStalk", 60, function(): BasePart
	local parts: { BasePart } = {}
	addStem(parts, BELL)
	return join(parts)
end)
define("UmbrellaTrunk", 55, function(): BasePart
	local parts: { BasePart } = {}
	addStem(parts, UMBRELLA)
	return join(parts, WALK)
end)
define("WillowTrunk", 55, function(): BasePart
	local parts: { BasePart } = {}
	addStem(parts, WILLOW)
	return join(parts, WALK)
end)
define("BaobabTrunk", 55, function(): BasePart
	local parts: { BasePart } = {}
	addStem(parts, BAOBAB)
	table.insert(parts, copyOf("Puff8", CFrame.new(0, 6.5, 0), v3(5, 8, 5))) -- the belly
	return join(parts, WALK)
end)

define("LeafGiant", 40, function(): BasePart
	return blade({ radius = 7.5, angle = 84, width = 4.2, thick = 0.6, cut = "lens", root = 1 })
end)

-- x, z, y, radius, height of the domes in a cloud of leaves; the whole has a radius of about 1.
local PLATE = { { 0, 0, 0.05, 0.62, 0.42 }, { 0.5, 0.12, 0, 0.5, 0.3 }, { -0.42, 0.36, 0, 0.52, 0.28 }, { -0.36, -0.42, 0.01, 0.5, 0.33 }, { 0.3, -0.5, -0.01, 0.44, 0.24 } }
local TUFT = { { 0.12, 0, 0.04, 0.72, 0.52 }, { -0.42, 0.3, 0, 0.56, 0.36 }, { -0.2, -0.46, 0, 0.5, 0.3 } }
local function cloud(lobes: { { number } }, wide: number, tall: number, below: boolean): BasePart
	local parts: { BasePart } = {}
	for index, lobe in lobes do
		local at = CFrame.new(lobe[1], (if below then -lobe[3] else lobe[3]) * tall, lobe[2]) * turn(if below then 180 else 0, 0, 0)
		if index > 1 then
			at *= yaw(index * 19)
		end
		table.insert(parts, copyOf("Dome8", at, v3(lobe[4] * wide, lobe[5] * tall, lobe[4] * wide)))
	end
	return join(parts, if below then BOX else HULL)
end
define("CrownPlate", 50, function(): BasePart
	return cloud(PLATE, 1, 1, false)
end)
define("CrownPlateUnder", 50, function(): BasePart
	return cloud(PLATE, 0.95, 0.42, true)
end)
define("CrownTuft", 50, function(): BasePart
	return cloud(TUFT, 1, 1, false)
end)
define("CrownTuftUnder", 50, function(): BasePart
	return cloud(TUFT, 0.94, 0.5, true)
end)
-- Four strands side by side that swing out to +X and hang down about 9.
define("Curtain", 70, function(): BasePart
	local parts: { BasePart } = { copyOf("Oct", CFrame.new(0, 0.2, 0), v3(0.8, 0.5, 0.8)) }
	for index, long in { 0.8, 1.1, 0.95, 0.7 } do
		local start = CFrame.new(-0.5, 0, index * 1.7 - 4.25)
		addChain(parts, CURL, start, 0.95, { { 1.4, 62 }, { 1.7, 42 }, { 3.6 * long, 48 }, { 3.8 * long, 18 } })
	end
	return join(parts)
end)

-- Plants ---------------------------------------------------------------------
-- One function per plant; each can be exchanged with Flora.replace.

type Bit = {
	name: string,
	key: string,
	paint: string, -- key of the palette
	at: CFrame?, -- at scale 1
	stretch: Vector3?,
	solid: boolean?,
	night: boolean?, -- glows at night in the colour `center`
}

local function assemble(parent: Instance, name: string, at: CFrame, scale: number, colors: Palette, shadow: boolean, bits: { Bit }): Model | BasePart
	local model = if #bits > 1 then Kit.model(parent, name) else nil
	local first: BasePart? = nil
	for _, bit in bits do
		local color = colors[bit.paint]
		assert(color, `{name} needs the colour {bit.paint}`)
		local original = master(bit.key)
		local part = original:Clone()
		local size, frame = stretched(original, bit.stretch or ONE)
		local home = bit.at or HERE
		local shrink = scale / GROW
		part.Name = if model then bit.name else name
		part.Size = size * shrink
		part.CFrame = at * CFrame.new(home.Position * scale) * home.Rotation * CFrame.new(frame.Position * shrink) * frame.Rotation
		part.Color = color
		part.Material = Enum.Material.SmoothPlastic
		part.Anchored = true
		part.CanCollide = bit.solid == true
		part.CanQuery = bit.solid == true
		part.CanTouch = false
		part.CastShadow = shadow
		if bit.night then
			Kit.glowsAtNight(part, colors.center)
		end
		part.Parent = model or parent
		first = first or part
	end
	local primary = first :: BasePart
	if model then
		Kit.setPivot(model, primary, at)
		return model
	end
	primary.PivotOffset = primary.CFrame:ToObjectSpace(at)
	return primary
end

local builders: { [string]: Build } = {}

local function small(name: string, bits: { Bit })
	builders[name] = function(parent, at, scale, colors)
		return assemble(parent, name, at, scale, colors, false, bits)
	end
end

small("Grass", { { name = "Blades", key = "Grass", paint = "leafLight" } })
small("GrassLow", { { name = "Blades", key = "GrassLow", paint = "leaf" } })
small("Clover", { { name = "Leaves", key = "Clover", paint = "leafDark" }, { name = "Blooms", key = "CloverBloom", paint = "bloomLight" } })
small("Daisies", {
	{ name = "Stems", key = "DaisyStems", paint = "stem" },
	{ name = "Petals", key = "DaisyHeads", paint = "bloomLight" },
	{ name = "Hearts", key = "DaisyHearts", paint = "bloom" },
})
small("Bells", { { name = "Stems", key = "BellStems", paint = "stem" }, { name = "Cups", key = "BellCups", paint = "bloom" } })
small("Fern", { { name = "Fronds", key = "Fern", paint = "leafDark" } })
small("Mushrooms", { { name = "Stems", key = "ShroomStems", paint = "bloomLight" }, { name = "Caps", key = "ShroomCaps", paint = "bloom" } })
small("Pebbles", { { name = "Stones", key = "Pebbles", paint = "stone" }, { name = "Moss", key = "PebbleMoss", paint = "moss" } })
small("Sprouts", { { name = "Curls", key = "Sprouts", paint = "leafLight" } })
small("Reeds", { { name = "Blades", key = "Reeds", paint = "stem" }, { name = "Heads", key = "ReedHeads", paint = "bloom" } })
small("Hosta", { { name = "Outer", key = "HostaOuter", paint = "leafDark" }, { name = "Inner", key = "HostaInner", paint = "leafLight" } })

-- The shape runs along +X; turned so that one walks up from the front.
builders.LeafRamp = function(parent, at, scale, colors)
	local back = yaw(-90)
	return assemble(parent, "LeafRamp", at, scale, colors, true, {
		{ name = "Leaf", key = "RampBlade", paint = "leaf", at = back, solid = true },
		{ name = "Ribs", key = "RampRibs", paint = "leafLight", at = back },
		{ name = "SideLeaf_01", key = "LeafGiant", paint = "leafDark", at = CFrame.new(3.4, 0, 1.5) * yaw(-20) },
		{ name = "SideLeaf_02", key = "LeafGiant", paint = "leafDark", at = CFrame.new(-3.6, 0, 2.5) * yaw(215), stretch = ONE * 0.8 },
	})
end

builders.CurledFern = function(parent, at, scale, colors, rng)
	local bits: { Bit } = {}
	for index, item in { { 0, 0, 1 }, { 2.4, 1.4, 0.62 }, { -1.8, 2, 0.44 } } do
		local facing = 90 + (index - 1) * 115 + rng:NextNumber(-20, 20)
		local frame = CFrame.new(item[1], 0, item[2]) * yaw(facing)
		table.insert(bits, { name = `Stalk_0{index}`, key = "FrondStalk", paint = "stem", at = frame, stretch = ONE * item[3] })
		table.insert(bits, { name = `Leaflets_0{index}`, key = "FrondLeaflets", paint = "leafLight", at = frame, stretch = ONE * item[3] })
	end
	return assemble(parent, "CurledFern", at, scale, colors, true, bits)
end

builders.BellFlower = function(parent, at, scale, colors, rng)
	local bits: { Bit } = { { name = "Stalk", key = "BellStalk", paint = "stem" } }
	local rings = ringsOf(BELL)
	local hooks = { { at = rings[#rings].at.Position, size = 1.2 } }
	for _, fork in forksOf(rings, BELL.branches) do
		table.insert(hooks, { at = endOf(fork), size = fork.size })
	end
	for index, hook in hooks do
		local frame = CFrame.new(hook.at + v3(0, 0.3, 0)) * yaw(rng:NextNumber(0, 45))
		local paint = if index % 2 == 1 then "bloom" else "bloomLight"
		table.insert(bits, { name = `Bell_0{index}`, key = "BellGiant", paint = paint, at = frame, stretch = ONE * hook.size })
		table.insert(bits, {
			name = `Clapper_0{index}`,
			key = "Bead",
			paint = "center",
			at = frame * CFrame.new(0, -3.9 * hook.size, 0),
			stretch = v3(1, 1.7, 1) * hook.size,
			night = true,
		})
	end
	for index, size in { 1, 0.85, 0.7 } do
		local frame = yaw(60 + index * 120 + rng:NextNumber(-15, 15)) * CFrame.new(0.6, 0, 0)
		table.insert(bits, { name = `Leaf_0{index}`, key = "LeafGiant", paint = "leaf", at = frame, stretch = ONE * size })
	end
	return assemble(parent, "BellFlower", at, scale, colors, true, bits)
end

-- Upper and lower half of a cloud of leaves. One can stand on it.
local function addCrown(bits: { Bit }, kind: string, position: Vector3, radius: number, tall: number, facing: number, paint: string)
	local index = #bits
	local frame = CFrame.new(position) * yaw(facing) * turn(math.sin(facing) * 4, 0, math.cos(facing) * 4)
	local stretch = v3(radius, radius * tall, radius)
	table.insert(bits, { name = `Crown_{index}`, key = kind, paint = paint, at = frame, stretch = stretch, solid = true })
	table.insert(bits, { name = `Crown_{index}_Under`, key = kind .. "Under", paint = "crownDark", at = frame, stretch = stretch })
end

builders.UmbrellaTree = function(parent, at, scale, colors, rng)
	local bits: { Bit } = { { name = "Trunk", key = "UmbrellaTrunk", paint = "bark", solid = true } }
	local rings = ringsOf(UMBRELLA)
	addCrown(bits, "CrownPlate", rings[#rings].at.Position, 7, 1, rng:NextNumber(0, 360), "crown")
	for _, fork in forksOf(rings, UMBRELLA.branches) do
		addCrown(bits, "CrownPlate", endOf(fork), fork.size, 0.85, rng:NextNumber(0, 360), "crown")
	end
	return assemble(parent, "UmbrellaTree", at, scale, colors, true, bits)
end

builders.WillowTree = function(parent, at, scale, colors, rng)
	local bits: { Bit } = { { name = "Trunk", key = "WillowTrunk", paint = "bark", solid = true } }
	local rings = ringsOf(WILLOW)
	local top = rings[#rings].at.Position + v3(0, 3.4, 0)
	addCrown(bits, "CrownPlate", top, 9.4, 1.15, rng:NextNumber(0, 360), "crown")
	for _, fork in forksOf(rings, WILLOW.branches) do
		addCrown(bits, "CrownTuft", endOf(fork), fork.size, 1, rng:NextNumber(0, 360), "crown")
	end
	for index = 1, 8 do
		local frame = CFrame.new(top) * yaw(index * 45 + rng:NextNumber(-8, 8)) * CFrame.new(if index % 2 == 0 then 7.6 else 6.2, -0.2, 0)
		local stretch = v3(1, rng:NextNumber(0.95, 1.45), 1)
		table.insert(bits, { name = `Strands_0{index}`, key = "Curtain", paint = if index % 2 == 0 then "crown" else "crownDark", at = frame, stretch = stretch })
	end
	return assemble(parent, "WillowTree", at, scale, colors, true, bits)
end

builders.BaobabTree = function(parent, at, scale, colors, rng)
	local bits: { Bit } = { { name = "Trunk", key = "BaobabTrunk", paint = "bark", solid = true } }
	for _, fork in forksOf(ringsOf(BAOBAB), BAOBAB.branches) do
		addCrown(bits, "CrownTuft", endOf(fork), fork.size, 0.9, rng:NextNumber(0, 360), "crown")
	end
	return assemble(parent, "BaobabTree", at, scale, colors, true, bits)
end

-- From now on `build` makes this plant. It has to keep size, pivot (on the ground) and front (-Z), set collision and
-- shadow itself, and return the Model or part. For the carpet: no collision, no queries, no shadow.
function Flora.replace(name: string, build: Build)
	assert(builders[name], `Flora has no plant {name}`)
	builders[name] = build
end

function Flora.build(name: string, parent: Instance, at: CFrame, scale: number, colors: Palette, rng: Random): Model | BasePart
	local build = builders[name]
	assert(build, `Flora has no plant {name}`)
	return build(parent, at, scale, colors, rng)
end

-- Catalog --------------------------------------------------------------------

export type Entry = {
	name: string,
	group: "ground" | "giant",
	size: Vector3, -- roughly, at scale 1: what a mesh in its place should measure
	radius: number, -- footprint at scale 1, for Kit.isFree and Kit.occupy
	build: Build,
}

Flora.catalog = {} :: { Entry }

local function list(name: string, group: "ground" | "giant", size: Vector3, radius: number)
	table.insert(Flora.catalog, {
		name = name,
		group = group,
		size = size,
		radius = radius,
		build = function(parent, at, scale, colors, rng)
			return Flora.build(name, parent, at, scale, colors, rng)
		end,
	})
end

list("Grass", "ground", v3(3, 3.1, 3), 1.3)
list("GrassLow", "ground", v3(3.6, 1.7, 3.6), 1.5)
list("Clover", "ground", v3(3.8, 1.5, 3.4), 1.6)
list("Daisies", "ground", v3(3.4, 2.2, 2.6), 1.4)
list("Bells", "ground", v3(3.2, 2.4, 3.2), 1.3)
list("Fern", "ground", v3(5, 2.6, 5), 2)
list("Mushrooms", "ground", v3(3.6, 3, 2.8), 1.4)
list("Pebbles", "ground", v3(3.8, 1.2, 3.4), 1.6)
list("Sprouts", "ground", v3(2.2, 3.2, 2.2), 1)
list("Reeds", "ground", v3(3.2, 5.2, 3.2), 1.3)
list("Hosta", "ground", v3(5.2, 3, 5.2), 2.2)
list("LeafRamp", "giant", v3(11, 12, 33), 6)
list("CurledFern", "giant", v3(12, 18, 10), 4)
list("BellFlower", "giant", v3(16, 22, 14), 4)
list("UmbrellaTree", "giant", v3(28, 30, 28), 6)
list("WillowTree", "giant", v3(25, 23, 25), 6)
list("BaobabTree", "giant", v3(24, 26, 24), 9)

-- Parts and triangles of a finished plant. Triangles can only be read from unions; `unread` counts the other parts.
export type Cost = { instances: number, parts: number, triangles: number, unread: number }
function Flora.measure(plant: Instance): Cost
	local cost: Cost = { instances = 1, parts = 0, triangles = 0, unread = 0 }
	local everything = plant:GetDescendants()
	cost.instances += #everything
	table.insert(everything, plant)
	for _, instance in everything do
		if instance:IsA("PartOperation") then
			cost.parts += 1
			cost.triangles += instance.TriangleCount
		elseif instance:IsA("BasePart") then
			cost.parts += 1
			cost.unread += 1
		end
	end
	return cost
end

-- Carpet ---------------------------------------------------------------------

export type Area = { x1: number, x2: number, z1: number, z2: number } -- local studs
export type CarpetOptions = {
	perCell: number?, -- clumps every 20 x 20 cell holds at least, default 6
	kinds: number?, -- families every cell holds at least, default 3
	families: { string }?, -- default: all; Reeds only grow close above minHeight
	weights: { [string]: number }?, -- instead of the usual share of a family; 0 = none
	palettes: { Palette }?, -- they change from drift to drift
	minHeight: number?, -- local height; below is water
	wetBand: number?, -- studs above minHeight where reeds grow, default 3
	scale: number?, -- makes all clumps larger or smaller
	sway: number?, -- share of the grasses and flowers that sway, default 0.12; every one costs the client a lookup
	maxParts: number?, -- stops there and warns
	onParts: boolean?, -- also on parts that are marked as ground (bridges, decks)
}
export type CarpetReport = {
	pieces: number,
	parts: number,
	triangles: number,
	unread: number, -- parts whose triangles are unknown (meshes)
	raycasts: number,
	cells: number,
	openCells: number, -- cells where plants could stand at all
	shortCells: { string }, -- "x, z" of the middle of open cells that miss the rule, mostly where a path takes the room
	families: { [string]: number },
}

type Family = { name: string, weight: number, big: number, small: number, sway: boolean?, wet: boolean? }
-- `big` is the size in the middle of a cluster, `small` at its rim.
local FAMILIES: { Family } = {
	{ name = "Grass", weight = 3, big = 1.35, small = 0.8, sway = true },
	{ name = "GrassLow", weight = 2.6, big = 1.3, small = 0.85 },
	{ name = "Clover", weight = 1.7, big = 1.25, small = 0.8 },
	{ name = "Daisies", weight = 1.5, big = 1.3, small = 0.8, sway = true },
	{ name = "Bells", weight = 1.2, big = 1.4, small = 0.85, sway = true },
	{ name = "Fern", weight = 1.3, big = 1.3, small = 0.65 },
	{ name = "Mushrooms", weight = 0.8, big = 1.3, small = 0.6 },
	{ name = "Pebbles", weight = 1, big = 1.4, small = 0.6 },
	{ name = "Sprouts", weight = 0.8, big = 1.5, small = 0.8 },
	{ name = "Hosta", weight = 1.2, big = 1.35, small = 0.6 },
	{ name = "Reeds", weight = 2.4, big = 1.2, small = 0.75, sway = true, wet = true },
}

local CELL = 20
local BIN = 8
local MARGIN = 3 -- larger than any clump that asks a bin
local STEEP = 0.75 -- least Y of the normal
local DRIFT = 46 -- studs over which the mixture changes
local REACH = 7.5 -- radius of a cluster
local FILL_TRIES = 40
local BAD_GROUND = 6 -- raycasts on steep or wet ground after which a cell counts as closed

type Circle = { x: number, z: number, radius: number, own: boolean }
type Cell = { x1: number, x2: number, z1: number, z2: number, need: number, count: number, kinds: number, has: { [string]: boolean }, bad: number }

function Flora.carpet(context: Context, parent: Instance, area: Area, options: CarpetOptions?, rules: Rules, rng: Random): CarpetReport
	local asked: CarpetOptions = options or {}
	local perCell, kinds = asked.perCell or 6, asked.kinds or 3
	local minHeight, wetBand = asked.minHeight or -math.huge, asked.wetBand or 3
	local grow, sway = asked.scale or 1, asked.sway or 0.12
	local folder = Kit.folder(parent, "Carpet")
	local report: CarpetReport = {
		pieces = 0, parts = 0, triangles = 0, unread = 0, raycasts = 0, cells = 0, openCells = 0, shortCells = {}, families = {},
	}

	local palettes = asked.palettes
	if palettes == nil then
		local usual: { Palette } = {}
		for _, name in PALETTE_ORDER do
			table.insert(usual, Flora.palettes[name])
		end
		palettes = usual
	end
	local colors = palettes :: { Palette }

	local radii: { [string]: number } = {}
	for _, entry in Flora.catalog do
		radii[entry.name] = entry.radius
	end
	local families: { Family } = {}
	local shares: { [string]: number } = {}
	for _, family in FAMILIES do
		local share = (asked.weights and asked.weights[family.name]) or family.weight
		local wanted = asked.families == nil or table.find(asked.families, family.name) ~= nil
		if wanted and share > 0 then
			table.insert(families, family)
			shares[family.name] = share
			report.families[family.name] = 0
		end
	end
	assert(#families > 0, "the carpet needs at least one family")
	local dry = 0
	for _, family in families do
		dry += if family.wet then 0 else 1
	end
	kinds = math.min(kinds, math.max(dry, 1))

	-- Everything that stands already, by place, so that thousands of questions stay cheap.
	local bins: { [string]: { Circle } } = {}
	local function remember(circle: Circle)
		local reach = circle.radius + MARGIN
		for x = (circle.x - reach) // BIN, (circle.x + reach) // BIN do
			for z = (circle.z - reach) // BIN, (circle.z + reach) // BIN do
				local key = `{x} {z}`
				local bin = bins[key]
				if bin == nil then
					bin = {}
					bins[key] = bin
				end
				table.insert(bin, circle)
			end
		end
	end
	for _, circle in rules.placed do
		remember({ x = circle.x, z = circle.z, radius = circle.radius, own = false })
	end
	-- Clumps may overlap by half. Under a crown they may stand close to the trunk.
	local function hasRoom(x: number, z: number, radius: number): boolean
		local bin = bins[`{x // BIN} {z // BIN}`]
		if bin then
			for _, other in bin do
				local least = if other.own then 0.5 * (radius + other.radius) else 0.75 * other.radius + 0.4 * radius
				if (x - other.x) ^ 2 + (z - other.z) ^ 2 < least * least then
					return false
				end
			end
		end
		return true
	end

	local cells: { Cell } = {}
	local columns = math.ceil((area.x2 - area.x1) / CELL)
	local rows = math.ceil((area.z2 - area.z1) / CELL)
	for row = 0, rows - 1 do
		for column = 0, columns - 1 do
			local x1, z1 = area.x1 + column * CELL, area.z1 + row * CELL
			local x2, z2 = math.min(x1 + CELL, area.x2), math.min(z1 + CELL, area.z2)
			local need = math.ceil(perCell * (x2 - x1) * (z2 - z1) / (CELL * CELL))
			table.insert(cells, { x1 = x1, x2 = x2, z1 = z1, z2 = z2, need = need, count = 0, kinds = 0, has = {}, bad = 0 })
		end
	end
	report.cells = #cells
	local function cellAt(x: number, z: number): Cell?
		if x < area.x1 or x >= area.x2 or z < area.z1 or z >= area.z2 then
			return nil
		end
		return cells[(z - area.z1) // CELL * columns + (x - area.x1) // CELL + 1]
	end

	-- Every family has its own slow waves, so neighbours in the meadow share a mixture and it changes on the way.
	local seed = rng:NextNumber(0, 900)
	local function pick(x: number, z: number, taken: { [string]: boolean }): Family
		local total = 0
		local chances: { number } = {}
		for index, family in families do
			local wave = math.clamp(math.noise(x / DRIFT, z / DRIFT, seed + index * 7.37) + 0.5, 0, 1)
			local chance = if taken[family.name] or family.wet then 0 else shares[family.name] * (0.12 + wave * wave * 2)
			chances[index] = chance
			total += chance
		end
		local dice = rng:NextNumber() * total
		local last = families[1]
		for index, family in families do
			if chances[index] > 0 then
				last = family
				dice -= chances[index]
				if dice <= 0 then
					break
				end
			end
		end
		return last
	end
	local function paletteAt(x: number, z: number): Palette
		local wave = math.noise(x / DRIFT + 31.7, z / DRIFT, seed + 400) + 0.5 + rng:NextNumber(-0.14, 0.14)
		return colors[math.clamp(math.floor(wave * #colors) + 1, 1, #colors)]
	end

	local reeds: Family? = nil
	for _, family in families do
		if family.wet then
			reeds = family
		end
	end

	local full, warned = false, {} :: { [string]: boolean }
	-- One clump at one place, or nothing. Asks for the ground only when everything else fits.
	local function try(family: Family, x: number, z: number, scale: number): boolean
		local cell = cellAt(x, z)
		local radius = radii[family.name] * scale
		if full or cell == nil or cell.bad >= BAD_GROUND or not hasRoom(x, z, radius) then
			return false
		end
		if Kit.borderDistance(rules.border, x, z) > 0 or not Kit.isFree(rules, x, z, radius * 0.6) then
			return false
		end
		report.raycasts += 1
		local hit = Workspace:Raycast(context.origin + v3(x, context.ceiling, z), v3(0, -300, 0), context.rayParams)
		local height = if hit then hit.Position.Y - context.origin.Y else -math.huge
		if hit == nil or hit.Normal.Y < STEEP or height < minHeight or not (asked.onParts or hit.Instance:IsA("Terrain")) then
			cell.bad += 1
			return false
		end
		if reeds and height < minHeight + wetBand and rng:NextNumber() < 0.6 then
			family = reeds
			radius = radii[family.name] * scale
		end

		local normal = hit.Normal
		local up = Vector3.yAxis:Lerp(normal, 0.75)
		local slope = math.sqrt(1 / normal.Y ^ 2 - 1)
		local foot = hit.Position - v3(0, 0.04 + slope * radius * 0.25, 0)
		local at = Kit.alignUp(foot, up, rng:NextNumber(0, 2 * math.pi))
		local plant = Flora.build(family.name, folder, at, scale, Kit.shade(paletteAt(x, z), rng), rng)
		report.pieces += 1
		report.families[family.name] += 1
		plant.Name = string.format("%s_%04d", family.name, report.pieces)
		if family.sway and rng:NextNumber() < sway then
			plant:SetAttribute("Sway", "plant")
			CollectionService:AddTag(plant, "SP_Sway")
		end

		local cost = Flora.measure(plant)
		report.parts += cost.parts
		report.triangles += cost.triangles
		report.unread += cost.unread
		if not warned[family.name] and (cost.parts > Flora.BUDGET.clumpParts or cost.triangles > Flora.BUDGET.clumpTriangles) then
			warned[family.name] = true
			Kit.warn(context, `carpet: {family.name} has {cost.parts} parts and {cost.triangles} triangles`)
		end
		if asked.maxParts and report.parts >= asked.maxParts then
			full = true
			Kit.warn(context, `carpet: stopped at {report.parts} parts`)
		end
		remember({ x = x, z = z, radius = radius, own = true })
		cell.count += 1
		if not cell.has[family.name] then
			cell.has[family.name] = true
			cell.kinds += 1
		end
		Kit.breathe(context, cost.instances)
		return true
	end

	-- First pass: one cluster per cell. It may spill over into the neighbours, so the grid does not show.
	for _, cell in cells do
		local cx, cz = rng:NextNumber(cell.x1, cell.x2), rng:NextNumber(cell.z1, cell.z2)
		local taken: { [string]: boolean } = {}
		local trio: { Family } = {}
		for _ = 1, math.min(3, math.max(dry, 1)) do
			local family = pick(cx, cz, taken)
			taken[family.name] = true
			table.insert(trio, family)
		end
		local count = perCell + rng:NextInteger(-1, 1)
		for index = 1, count do
			local share = if count > 1 then (index - 1) / (count - 1) else 0
			-- Mostly the first family, the third only here and there.
			local family = trio[math.min(if index % 4 == 0 then 3 elseif index % 2 == 0 then 2 else 1, #trio)]
			local scale = (family.big + (family.small - family.big) * share) * rng:NextNumber(0.88, 1.12) * grow
			for _ = 1, 4 do
				local distance = REACH * math.sqrt(share) * rng:NextNumber(0.65, 1.15)
				local angle = rng:NextNumber(0, 2 * math.pi)
				if try(family, cx + math.sin(angle) * distance, cz + math.cos(angle) * distance, scale) then
					break
				end
			end
		end
	end

	-- Second pass: whatever a cell still misses, small and with the missing families first.
	for _, cell in cells do
		local kindsHere = math.min(kinds, cell.need)
		for _ = 1, FILL_TRIES do
			if full or cell.bad >= BAD_GROUND or (cell.count >= cell.need and cell.kinds >= kindsHere) then
				break
			end
			local x, z = rng:NextNumber(cell.x1, cell.x2), rng:NextNumber(cell.z1, cell.z2)
			local family = pick(x, z, if cell.kinds < kindsHere then cell.has else {})
			try(family, x, z, (family.small + (family.big - family.small) * rng:NextNumber(0, 0.45)) * grow)
		end
		if cell.count > 0 or cell.bad < BAD_GROUND then
			report.openCells += 1
			if cell.count < cell.need or cell.kinds < kindsHere then
				table.insert(report.shortCells, `{math.round((cell.x1 + cell.x2) / 2)}, {math.round((cell.z1 + cell.z2) / 2)}`)
			end
		end
	end
	if #report.shortCells > 0 then
		Kit.warn(context, `carpet: {#report.shortCells} of {report.openCells} open cells miss the density rule`)
	end
	return report
end

return table.freeze(Flora)
