--!strict
-- Shared shapes, colours and small helpers of the Pompom Forest kit. The only file that knows where Kit and
-- MeadowPlan live. Sizes in studs, yaw in degrees, front is -Z, yaw 0 looks to -Z and 90 to -X (as Kit.at).
--
-- MOTION. Nothing here is animated. Things that should move carry attributes:
--   Sway = "plant" (swings around a pivot at its foot) or "hang" (pivot at the top), SwayAmount degrees, SwaySeconds
--   Bob = studs up and down, BobSeconds          Spin = degrees per second around the pivot's Y axis
--   MoveTag = "SP_Moving": the suggested tag. It is NOT added here, because tools/playtest/liveliness.luau counts
--   that tag as "really moves". The controller that moves the thing adds it.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")

local world = script.Parent.Parent.Parent
local Kit = require(world.Kit)
local Plan = require(world.MeadowPlan)

local rgb = Color3.fromRGB
local v3 = Vector3.new
local C = Plan.COLORS

export type Look = Kit.Look
export type TreePalette = { trunk: Color3, trunkLight: Color3, crown: Color3, crownDark: Color3, crownLight: Color3 }
export type Tone = "crown" | "crownDark" | "crownLight"
export type HeightAt = (x: number, z: number) -> number? -- world x, z to world height; nil = nothing may stand there

local Shape = {}

Shape.Kit = Kit
Shape.C = C

-- The four accents of the quarter. Everything else comes from Plan.COLORS. Gold stays with things the player can use.
Shape.GLOW_ROSE = rgb(255, 128, 196) -- Neon
Shape.GLOW_MINT = rgb(120, 255, 220) -- Neon
Shape.LANTERN = rgb(255, 206, 170) -- warm windows and lamps, turn Neon at night
Shape.DEEP_BARK = rgb(126, 86, 112) -- hollows, undersides, old roots

Shape.LANTERN_NIGHT = rgb(255, 160, 110)
Shape.BARK_LIGHT = Kit.mix(C.bark, C.cream, 0.32)
Shape.WOOD = Kit.mix(C.sand, C.bark, 0.1) -- planks
Shape.WOOD_DARK = Kit.mix(C.sand, C.bark, 0.32)
Shape.LEAF = Kit.mix(C.forest, C.field, 0.45)
Shape.LEAF_DARK = Kit.mix(C.forest, C.violet, 0.22)
Shape.MOSS = C.field

local function palette(crown: Color3, dark: Color3, light: Color3): TreePalette
	return { trunk = C.bark, trunkLight = Shape.BARK_LIGHT, crown = crown, crownDark = dark, crownLight = light }
end
Shape.PALETTES = {
	pink = palette(C.pink, Kit.mix(C.berry, C.pink, 0.3), Kit.mix(C.pink, C.white, 0.42)),
	lilac = palette(Kit.mix(C.lilac, C.white, 0.12), Kit.mix(C.lilac, C.violet, 0.38), Kit.mix(C.lilac, C.white, 0.5)),
	blush = palette(Kit.mix(C.pink, C.white, 0.42), Kit.mix(C.pink, C.white, 0.05), Kit.mix(C.pink, C.white, 0.7)),
	berry = palette(C.berry, C.raspberry, Kit.mix(C.pink, C.berry, 0.25)),
} :: { [string]: TreePalette }
Shape.PALETTE_ORDER = { "pink", "blush", "lilac", "pink", "berry" } -- share of each kind in a mixed grove

Shape.SOLID = { collide = true } :: Look
Shape.NEON = { material = Enum.Material.Neon } :: Look
Shape.HIDDEN = { transparency = 1, collide = true } :: Look

function Shape.rng(seed: number?, rng: Random?): Random
	return rng or Random.new(seed or 1)
end

function Shape.pickPalette(rng: Random): TreePalette
	return Shape.PALETTES[Shape.PALETTE_ORDER[rng:NextInteger(1, #Shape.PALETTE_ORDER)]]
end

-- Direction of a yaw: 0 = (0, 0, -1), 90 = (-1, 0, 0).
function Shape.direction(yaw: number): Vector3
	local angle = math.rad(yaw)
	return v3(-math.sin(angle), 0, -math.cos(angle))
end

function Shape.yawTo(from: Vector3, to: Vector3): number
	return math.deg(math.atan2(from.X - to.X, from.Z - to.Z)) % 360
end

-- Models -----------------------------------------------------------------------

-- Pivot at `at`, primary part = the first part that is a direct child. A part of an inner model is never taken: it
-- carries the pivot of that model.
function Shape.finish(model: Model, at: CFrame): Model
	local primary = model:FindFirstChildWhichIsA("BasePart")
	if primary then
		Kit.setPivot(model, primary, at)
	else
		model.WorldPivot = at
	end
	return model
end

function Shape.count(instance: Instance): number
	local count = if instance:IsA("BasePart") then 1 else 0
	for _, descendant in instance:GetDescendants() do
		if descendant:IsA("BasePart") then
			count += 1
		end
	end
	return count
end

function Shape.sway(instance: Instance, how: "plant" | "hang", amount: number, seconds: number)
	instance:SetAttribute("Sway", how)
	instance:SetAttribute("SwayAmount", amount)
	instance:SetAttribute("SwaySeconds", seconds)
	instance:SetAttribute("MoveTag", "SP_Moving")
end

function Shape.bob(instance: Instance, studs: number, seconds: number)
	instance:SetAttribute("Bob", studs)
	instance:SetAttribute("BobSeconds", seconds)
	instance:SetAttribute("MoveTag", "SP_Moving")
end

function Shape.spin(instance: Instance, degreesPerSecond: number)
	instance:SetAttribute("Spin", degreesPerSecond)
	instance:SetAttribute("MoveTag", "SP_Moving")
end

-- Single shapes ------------------------------------------------------------------

function Shape.ball(parent: Instance, name: string, diameter: number, position: Vector3, color: Color3, look: Look?): Part
	return Kit.part(parent, name, "Ball", Vector3.one * diameter, CFrame.new(position), color, look)
end

-- Round bar between two points.
function Shape.tube(parent: Instance, name: string, from: Vector3, to: Vector3, diameter: number, color: Color3, look: Look?): Part
	local along = to - from
	local up = if math.abs(along.Unit.Y) > 0.99 then Vector3.xAxis else Vector3.yAxis
	local size = v3(diameter, diameter, along.Magnitude)
	return Kit.part(parent, name, "Front", size, CFrame.lookAt(from:Lerp(to, 0.5), to, up), color, look)
end

-- Points of a hanging line, `sag` studs lower in the middle than the straight one.
function Shape.sagging(from: Vector3, to: Vector3, sag: number, pieces: number): { Vector3 }
	local points = {}
	for index = 0, pieces do
		local t = index / pieces
		table.insert(points, from:Lerp(to, t) - v3(0, 4 * sag * t * (1 - t), 0))
	end
	return points
end

function Shape.tubes(parent: Instance, name: string, points: { Vector3 }, diameter: number, color: Color3, look: Look?)
	for index = 1, #points - 1 do
		Shape.tube(parent, string.format("%s_%02d", name, index), points[index], points[index + 1], diameter, color, look)
	end
end

-- Size and middle of Kit's carved shapes at scale 1, for the stand-ins.
local NATURAL: { [string]: { size: Vector3, middle: number } } = {
	HalfBall = { size = v3(2, 2, 2), middle = 0 }, -- the lower half of the egg hides in what is below it
	Scallops = { size = v3(13.8, 1, 13.8), middle = 0 },
	FlowerHead = { size = v3(2.9, 0.35, 2.9), middle = 0 },
	Tuft = { size = v3(1.4, 2.2, 1.4), middle = 0.8 },
	Puff = { size = Vector3.one, middle = 0 },
}
local missing: { [string]: boolean } = {}

-- One of Kit's carved shapes. If carving fails, an egg of the same size stands in; a ring simply stays invisible.
function Shape.carved(parent: Instance, name: string, key: string, scale: Vector3, at: CFrame, color: Color3, look: Look?): BasePart
	if not missing[key] then
		local good, result = pcall(Kit.carved, parent, name, key, scale, at, color, look)
		if good then
			return result
		end
		missing[key] = true
		warn(`forest: {key} could not be carved, using an egg`)
	end
	local natural = NATURAL[key]
	if natural == nil then
		return Kit.carrier(parent, name, at)
	end
	return Kit.part(parent, name, "Egg", natural.size * scale, at * CFrame.new(0, natural.middle * scale.Y, 0), color, look)
end

-- Lying board with round corners, `size` = (width X, thickness Y, depth Z). All sizes share one mesh.
function Shape.slab(parent: Instance, name: string, size: Vector3, at: CFrame, color: Color3, look: Look?): BasePart
	local flat = at * CFrame.Angles(math.pi / 2, 0, 0) -- the board is drawn upright: its Y now runs along Z
	local scale = v3(size.X / 6, size.Z / 3, size.Y)
	local good, result = pcall(function(): BasePart
		return Kit.carved(parent, name, Kit.board(6, 3, 1, 0.9), scale, flat, color, look)
	end)
	return if good then result else Kit.part(parent, name, "Block", size, at, color, look)
end

-- Own carving --------------------------------------------------------------------

type Cut = { part: PartOperation, offset: CFrame }
local cuts: { [string]: Cut } = {}
local failed: { [string]: boolean } = {}

-- Uncoloured piece for a carving; sizes as in Kit.part (Upright, Front, Ball, Block).
function Shape.raw(shape: Kit.ShapeName, size: Vector3, at: CFrame): Part
	local part = Kit.part(workspace, "Raw", shape, size, at, C.white)
	part.Parent = nil
	return part
end

-- Copy of `body` minus `holes` (or plus, for "union"), made once per key. Returns nil if the engine cannot carve it,
-- then the caller builds its version from plain parts. The body stands at the origin of `build`.
function Shape.carve(
	parent: Instance,
	name: string,
	key: string,
	operation: "union" | "subtract",
	build: () -> { Part },
	at: CFrame,
	scale: number,
	color: Color3,
	collide: boolean,
	precise: boolean? -- collision follows the hollow; only for things players walk through
): PartOperation?
	if failed[key] then
		return nil
	end
	local cut = cuts[key]
	if cut == nil then
		local pieces = build()
		local first = pieces[1]
		local home = first.CFrame
		-- The body goes to the origin, so world space and the space of the main part are the same (see Kit, combine).
		for _, piece in pieces do
			piece.CFrame = home:ToObjectSpace(piece.CFrame)
		end
		local others = table.clone(pieces)
		table.remove(others, 1)
		local options = {
			CollisionFidelity = if precise then Enum.CollisionFidelity.PreciseConvexDecomposition else Enum.CollisionFidelity.Hull,
			RenderFidelity = Enum.RenderFidelity.Automatic,
			SplitApart = false,
		}
		local good, result = pcall(function(): PartOperation
			local list = if operation == "union"
				then GeometryService:UnionAsync(first, others, options)
				else GeometryService:SubtractAsync(first, others, options)
			return (list :: any)[1]
		end)
		for _, piece in pieces do
			piece:Destroy()
		end
		if not good or result == nil then
			failed[key] = true
			warn(`forest: {key} could not be carved, using plain parts`)
			return nil
		end
		result.UsePartColor = true
		result.SmoothingAngle = 55
		cut = { part = result, offset = home * result.CFrame }
		cuts[key] = cut
	end
	local part = cut.part:Clone()
	part.Name = name
	part.Size = cut.part.Size * scale
	part.CFrame = at * CFrame.new(cut.offset.Position * scale) * cut.offset.Rotation
	part.Color = color
	part.Material = Enum.Material.SmoothPlastic
	part.Anchored = true
	part.CanCollide = collide
	part.CanQuery = collide
	part.CanTouch = false
	part.Parent = parent
	return part
end

-- Things every family uses ---------------------------------------------------------

-- Lamp ball that glows at night.
function Shape.lamp(parent: Instance, name: string, diameter: number, position: Vector3): Part
	local lamp = Shape.ball(parent, name, diameter, position, Shape.LANTERN)
	lamp.CastShadow = false
	Kit.glowsAtNight(lamp, Shape.LANTERN_NIGHT)
	return lamp
end

-- Always glowing bud.
function Shape.bud(parent: Instance, name: string, size: Vector3, at: CFrame, color: Color3): Part
	return Kit.part(parent, name, "Egg", size, at, color, Shape.NEON)
end

-- Friendly face like the aliens have: big dark eyes with a light, rosy cheeks, tiny mouth. 7 parts.
-- `at` = middle of the face on the surface, looking to -Z. `size` = distance between the eyes.
function Shape.face(parent: Instance, at: CFrame, size: number, asleep: boolean?)
	local ink = Kit.INK
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Right" else "Left"
		local eye = at * CFrame.new(side * size * 0.5, 0, 0)
		if asleep then
			Kit.part(parent, "Eye" .. suffix, "Egg", v3(0.42 * size, math.max(0.13 * size, 0.2), 0.2 * size), eye * CFrame.Angles(0, 0, math.rad(side * -12)), ink)
		else
			Kit.part(parent, "Eye" .. suffix, "Egg", v3(0.36, 0.46, 0.24) * size, eye, ink)
			Shape.ball(parent, "Shine" .. suffix, math.max(0.13 * size, 0.2), (eye * CFrame.new(v3(-0.07, 0.11, -0.09) * size)).Position, C.white)
		end
		Kit.part(parent, "Cheek" .. suffix, "Egg", v3(0.34, 0.2, 0.2) * size, at * CFrame.new(side * size * 0.86, -size * 0.27, size * 0.04), C.coral)
	end
	Kit.part(parent, "Mouth", "Egg", v3(0.24, 0.16, 0.2) * size, at * CFrame.new(0, -size * 0.22, 0), C.raspberry)
end

export type Puff = { d: number, x: number, y: number, z: number, tone: Tone }

-- Pompom crown out of many balls. Tones are painted light: dark below, light on top.
function Shape.puffs(parent: Instance, name: string, at: CFrame, scale: number, list: { Puff }, colors: TreePalette)
	for index, puff in list do
		local color = if puff.tone == "crownDark" then colors.crownDark elseif puff.tone == "crownLight" then colors.crownLight else colors.crown
		Shape.ball(parent, string.format("%s_%02d", name, index), puff.d * scale, at * (v3(puff.x, puff.y, puff.z) * scale), color)
	end
end

function Shape.tag(instance: Instance, tag: string)
	CollectionService:AddTag(instance, tag)
end

return table.freeze(Shape)
