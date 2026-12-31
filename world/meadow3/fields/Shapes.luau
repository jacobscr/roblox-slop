--!strict
-- Shared modelling helpers of the Pinwheel Fields. Built on world/Kit, adds: palette, fused shapes with a
-- part-only fallback, polylines, ropes, arches, blossoms and the motion hooks.
-- Local axes everywhere: front is -Z, up is +Y, one unit is one stud.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")

local world = script.Parent.Parent.Parent
local Kit = require(world.Kit)
local Plan = require(world.MeadowPlan)

export type Look = Kit.Look
export type ShapeName = Kit.ShapeName
-- Ground callback in WORLD studs: height, and if known the surface normal.
export type HeightAt = (x: number, z: number) -> (number, Vector3?)
-- One solid of a fused shape. "Puff" is a cheap soft body (two crossed cylinders); `cut` removes it.
export type Solid = { shape: string, size: Vector3, at: CFrame, cut: boolean? }

local rgb = Color3.fromRGB
local v3 = Vector3.new

local S = {}

-- Palette: Plan.COLORS plus four accents. Butter only on things a player can climb or use.
S.C = Plan.COLORS
S.BUTTER = rgb(255, 216, 128)
S.PEACH = rgb(255, 190, 150)
S.LEAF = rgb(116, 200, 128)
S.SKY = rgb(160, 210, 255)
S.INK = Kit.INK
S.CREAM = Kit.CREAM
S.LEAF_DARK = Kit.mix(S.LEAF, S.C.forest, 0.55)
S.WOOD = Kit.mix(S.C.bark, S.C.sandEdge, 0.45)
S.GLOW = rgb(255, 232, 170) -- warm window light

S.SOLID = { collide = true } :: Look
S.NEON = { material = Enum.Material.Neon } :: Look
S.GLASS = { material = Enum.Material.Glass, transparency = 0.45 } :: Look
S.WATER = { material = Enum.Material.Glass, transparency = 0.25, reflectance = 0.05 } :: Look
S.HIDDEN = { collide = true, transparency = 1 } :: Look

S.mix = Kit.mix
S.part = Kit.part
S.model = Kit.model
S.pivot = Kit.setPivot

local rad = math.rad

-- Frames ------------------------------------------------------------------------

function S.at(x: number, y: number, z: number): CFrame
	return CFrame.new(x, y, z)
end

-- Turn in degrees.
function S.turn(x: number, y: number, z: number): CFrame
	return CFrame.Angles(rad(x), rad(y), rad(z))
end

-- Frame on a lying circle. 0 degrees = front (-Z), 90 = right (+X). Its -Z points outwards, its X runs along
-- the circle. Example: around(10, 90, 0).Position = (10, 0, 0).
function S.around(radius: number, degrees: number, y: number): CFrame
	return CFrame.new(0, y, 0) * CFrame.Angles(0, -rad(degrees), 0) * CFrame.new(0, 0, -radius)
end

-- Frame in the middle between two points whose -Z looks from a to b, and the distance.
function S.between(a: Vector3, b: Vector3): (CFrame, number)
	local way = b - a
	local up = if math.abs(way.Unit.Y) > 0.98 then Vector3.xAxis else Vector3.yAxis
	return CFrame.lookAt((a + b) / 2, b, up), way.Magnitude
end

-- A bar from a to b. `shape` "Front" is a round rod, "Block" a plank. The points are in the space of `at`.
function S.bar(
	parent: Instance,
	name: string,
	shape: ShapeName,
	at: CFrame,
	a: Vector3,
	b: Vector3,
	thick: number,
	color: Color3,
	look: Look?,
	extra: number?
): Part
	local frame, length = S.between(a, b)
	return Kit.part(parent, name, shape, v3(thick, thick, length + (extra or 0)), at * frame, color, look)
end

function S.nth(name: string, index: number): string
	return string.format("%s_%02d", name, index)
end

-- Fused shapes ------------------------------------------------------------------

type Recipe = { smooth: number, solids: { Solid }, hull: boolean }
local recipes: { [string]: Recipe } = {}
local masters: { [string]: PartOperation } = {}
local refused: { [string]: boolean } = {}

local function rawSolid(solid: Solid): BasePart
	if solid.shape == "Puff" then
		local a = rawSolid({ shape = "Front", size = v3(1, 1, 1.4), at = CFrame.identity })
		local b = rawSolid({ shape = "Side", size = v3(1.4, 1, 1), at = CFrame.identity })
		-- The first solid lies on its side; bring both into its space, as Kit does.
		local home = a.CFrame
		b.CFrame = home:ToObjectSpace(b.CFrame)
		a.CFrame = CFrame.identity
		local options = { CollisionFidelity = Enum.CollisionFidelity.Box, SplitApart = false }
		local puff = (GeometryService:IntersectAsync(a, { b }, options) :: any)[1] :: PartOperation
		assert(puff, "puff left nothing over")
		a:Destroy()
		b:Destroy()
		puff.CFrame = home * puff.CFrame
		local turned = puff.CFrame.Rotation
		puff.Size = puff.Size * turned:VectorToObjectSpace(solid.size):Abs()
		puff.CFrame = solid.at * turned
		return puff
	end
	local part = Instance.new("Part")
	part.Anchored = true
	local size, at = solid.size, solid.at
	if solid.shape == "Ball" then
		part.Shape = Enum.PartType.Ball
	elseif solid.shape == "Wedge" then
		part.Shape = Enum.PartType.Wedge
	elseif solid.shape == "Upright" then
		part.Shape = Enum.PartType.Cylinder
		size, at = v3(size.Y, size.X, size.Z), at * CFrame.Angles(0, 0, rad(90))
	elseif solid.shape == "Front" then
		part.Shape = Enum.PartType.Cylinder
		size, at = v3(size.Z, size.Y, size.X), at * CFrame.Angles(0, rad(90), 0)
	elseif solid.shape == "Side" then
		part.Shape = Enum.PartType.Cylinder
	end
	part.Size, part.CFrame = size, at
	return part
end

local function fuse(recipe: Recipe): PartOperation
	local options = {
		CollisionFidelity = if recipe.hull then Enum.CollisionFidelity.Hull else Enum.CollisionFidelity.Box,
		RenderFidelity = Enum.RenderFidelity.Automatic,
		SplitApart = false,
	}
	local keep: { BasePart }, cut: { BasePart } = {}, {}
	-- The first part gives the result its axes. A tiny straight block inside the first solid does that job, so the
	-- solids themselves may be turned any way they like and the copies can be stretched along x, y and z.
	local seed: Solid = { shape = "Block", size = Vector3.one * 0.1, at = CFrame.new(recipe.solids[1].at.Position) }
	table.insert(keep, rawSolid(seed))
	for _, solid in recipe.solids do
		table.insert(if solid.cut then cut else keep, rawSolid(solid))
	end
	local home = keep[1].CFrame
	for _, list in { keep, cut } do
		for _, part in list do
			part.CFrame = home:ToObjectSpace(part.CFrame)
		end
	end
	local others = table.clone(keep)
	table.remove(others, 1)
	local result: BasePart = (GeometryService:UnionAsync(keep[1], others, options) :: any)[1]
	assert(result, "union left nothing over")
	if #cut > 0 then
		result = (GeometryService:SubtractAsync(result, cut, options) :: any)[1]
		assert(result, "subtract left nothing over")
	end
	for _, list in { keep, cut } do
		for _, part in list do
			part:Destroy()
		end
	end
	result.CFrame = home * result.CFrame
	local operation = result :: PartOperation
	operation.UsePartColor = true
	operation.SmoothingAngle = recipe.smooth
	return operation
end

-- Declares a shape that is fused once and then cloned. `smooth` = edges flatter than this look round.
function S.recipe(key: string, smooth: number, solids: { Solid }, hull: boolean?): string
	recipes[key] = { smooth = smooth, solids = solids, hull = hull == true }
	return key
end

local THIN = Vector3.one * 0.2 -- no part gets thinner

local function dress(part: BasePart, name: string, color: Color3, look: Look)
	local solid = look.collide == true
	part.Name = name
	part.Color = color
	part.Material = look.material or Enum.Material.SmoothPlastic
	part.Transparency = look.transparency or 0
	part.Reflectance = look.reflectance or 0
	part.Anchored = true
	part.CanCollide = solid
	part.CanQuery = solid
	part.CanTouch = false
	local size = part.Size
	part.CastShadow = math.max(size.X, size.Y, size.Z) >= 3 and math.min(size.X, size.Y, size.Z) >= 0.8
end

-- How much a turned solid grows along its own axes when the space around it is stretched. Exact for right angles;
-- at 45 degrees between two scales it takes their mean, which is close enough for the fallback.
local function along(rotation: CFrame, stretch: Vector3): Vector3
	return v3(
		(rotation.RightVector * stretch).Magnitude,
		(rotation.UpVector * stretch).Magnitude,
		(rotation.LookVector * stretch).Magnitude
	)
end

-- One copy of a declared shape, stretched by `scale` (number or Vector3) along the axes it was drawn in.
-- If Studio refuses the CSG, the solids are placed as single parts instead: same outline, more parts.
function S.fused(parent: Instance, name: string, key: string, scale: any, at: CFrame, color: Color3, look: Look?): BasePart
	local recipe = recipes[key]
	assert(recipe, `unknown fused shape {key}`)
	local stretch: Vector3 = if type(scale) == "number" then Vector3.one * scale else scale
	if masters[key] == nil and not refused[key] then
		local ok, made = pcall(fuse, recipe)
		if ok then
			masters[key] = made :: PartOperation
		else
			refused[key] = true
			warn(`fields: fused shape {key} falls back to parts: {made}`)
		end
	end
	local master = masters[key]
	if master then
		local part = master:Clone()
		local turned = master.CFrame.Rotation
		part.Size = master.Size * along(turned, stretch)
		part.CFrame = at * CFrame.new(master.CFrame.Position * stretch) * turned
		dress(part, name, color, look or {})
		part.Parent = parent
		return part
	end
	local first: BasePart? = nil
	for index, solid in recipe.solids do
		if not solid.cut then
			local shape = if solid.shape == "Puff" then "Egg" else solid.shape
			local frame = at * CFrame.new(solid.at.Position * stretch) * solid.at.Rotation
			local label = if first == nil then name else `{name}_{index}`
			local part = Kit.part(parent, label, shape :: ShapeName, (solid.size * along(solid.at.Rotation, stretch)):Max(THIN), frame, color, look)
			first = first or part
		end
	end
	return first :: BasePart
end

-- Common fused shapes -------------------------------------------------------------

local function ringOf(count: number, radius: number, make: (at: CFrame) -> Solid, extra: { Solid }?): { Solid }
	local solids: { Solid } = {}
	for index = 1, count do
		table.insert(solids, make(S.around(radius, index * 360 / count, 0)))
	end
	for _, solid in extra or {} do
		table.insert(solids, solid)
	end
	return solids
end
S.ringOf = ringOf

-- Both are one round disc; stretched along z it becomes a clean ellipse, which a plain cylinder cannot do.
-- Leaf lying flat, 0.8 wide, 1 long, 0.12 thick, from the stalk at z 0 to the tip at z -1.
S.LEAF_FLAT = S.recipe("FieldsLeaf", 30, {
	{ shape = "Upright", size = v3(0.8, 0.12, 0.8), at = S.at(0, 0, -0.4) },
	{ shape = "Block", size = v3(0.5, 0.12, 0.5), at = S.at(0, 0, -0.64) * S.turn(0, 45, 0) },
}, true)
-- Round petal lying flat, 1 wide, 1 long, 0.16 thick, from the foot at z 0 to z -1.
S.PETAL = S.recipe("FieldsPetal", 40, { { shape = "Upright", size = v3(1, 0.16, 1), at = S.at(0, 0, -0.5) } })
-- Flat blossoms looking up, about 1 across.
S.BLOOM5 = S.recipe("FieldsBloom5", 60, ringOf(5, 0.29, function(at): Solid
	return { shape = "Upright", size = v3(0.42, 0.2, 0.42), at = at }
end))
S.BLOOM8 = S.recipe("FieldsBloom8", 60, ringOf(8, 0.36, function(at): Solid
	return { shape = "Upright", size = v3(0.29, 0.2, 0.29), at = at }
end, { { shape = "Upright", size = v3(0.76, 0.18, 0.76), at = CFrame.identity } }))
-- Flag for bunting: hangs down from y 0, 1 wide, 1.3 long, round at the bottom.
S.PENNANT = S.recipe("FieldsPennant", 60, {
	{ shape = "Block", size = v3(1, 0.8, 0.24), at = S.at(0, -0.4, 0) },
	{ shape = "Front", size = v3(1, 1, 0.24), at = S.at(0, -0.8, 0) },
})
-- Ivy that hangs over an edge: 3.4 wide, from y 0.7 down to y -2.4, front -Z.
S.IVY = S.recipe("FieldsIvy", 60, {
	{ shape = "Front", size = v3(1.7, 1.7, 0.9), at = S.at(-0.95, 0, 0) },
	{ shape = "Front", size = v3(1.8, 1.8, 1.15), at = S.at(0, 0.1, 0) },
	{ shape = "Front", size = v3(1.6, 1.6, 0.8), at = S.at(0.95, -0.1, 0) },
	{ shape = "Front", size = v3(1.3, 1.3, 1), at = S.at(-0.55, -1, 0) },
	{ shape = "Front", size = v3(1.1, 1.1, 0.75), at = S.at(0.6, -1.05, 0) },
	{ shape = "Front", size = v3(0.9, 0.9, 0.85), at = S.at(-0.25, -1.95, 0) },
})
-- Heart looking to the front, 1 wide.
S.HEART = S.recipe("FieldsHeart", 60, {
	{ shape = "Block", size = v3(0.56, 0.56, 0.2), at = S.turn(0, 0, 45) },
	{ shape = "Front", size = v3(0.56, 0.56, 0.2), at = S.at(-0.2, 0.2, 0) },
	{ shape = "Front", size = v3(0.56, 0.56, 0.2), at = S.at(0.2, 0.2, 0) },
})

-- A blossom with its middle: two parts. `at` = base, +Y looks out of the flower.
function S.blossom(parent: Instance, name: string, at: CFrame, size: number, petal: Color3, center: Color3)
	S.fused(parent, name, S.BLOOM5, size, at, petal)
	Kit.part(parent, name .. "_Eye", "Upright", v3(size * 0.34, size * 0.2, size * 0.34), at * S.at(0, size * 0.09, 0), center)
end

-- Two big low eyes like those of the aliens. `at` = the middle of the face, -Z looks out. Four parts.
function S.eyes(parent: Instance, at: CFrame, gap: number, size: number)
	for _, side in { -1, 1 } do
		local eye = at * S.at(side * gap / 2, 0, 0)
		local label = if side < 0 then "EyeRight" else "EyeLeft"
		Kit.part(parent, label, "Egg", v3(size * 0.86, size, math.max(size * 0.4, 0.2)), eye, S.INK)
		Kit.part(parent, label .. "_Shine", "Ball", Vector3.one * math.max(size * 0.32, 0.2), eye * S.at(-size * 0.15, size * 0.2, -size * 0.14), S.CREAM)
	end
end

-- Motion hooks --------------------------------------------------------------------

-- The client animates these later. Plain numbers, so that any controller can read them:
--   Spin  degrees per second around the axis SpinAxis ("X", "Y", "Z") of the pivot
--   Sway  degrees to either side around the pivot
--   Bob   studs up and down
-- ScenicController of today listens to the tag SP_Move and other attribute names. With LIVE = true the same calls
-- write those instead, then everything turns without new code. Mind its budget of 140 moved parts.
S.LIVE = false

local function hook(thing: Instance, motion: { [string]: any })
	for name, value in motion do
		thing:SetAttribute(name, value)
	end
	CollectionService:AddTag(thing, if S.LIVE then "SP_Move" else "SP_Moving")
end

function S.spins(thing: Instance, axis: string, speed: number)
	thing:SetAttribute("Spin", speed)
	thing:SetAttribute("SpinAxis", axis)
	hook(thing, if S.LIVE then { Motion = "spin", Axis = axis, Speed = speed } else {})
end

function S.sways(thing: Instance, degrees: number)
	thing:SetAttribute("Sway", degrees)
	hook(thing, if S.LIVE then { Motion = "swing", Axis = "Z", Amount = degrees } else {})
end

function S.bobs(thing: Instance, studs: number)
	thing:SetAttribute("Bob", studs)
	hook(thing, if S.LIVE then { Motion = "bob", Amount = studs } else {})
end

-- Lines -------------------------------------------------------------------------

-- Points on a soft curve through `points`, about `step` studs apart (Catmull-Rom).
function S.curve(points: { Vector3 }, step: number): { Vector3 }
	local result = { points[1] }
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local before, after = points[index - 1] or (a * 2 - b), points[index + 2] or (b * 2 - a)
		local count = math.max(1, math.round((b - a).Magnitude / step))
		for piece = 1, count do
			local t = piece / count
			local t2, t3 = t * t, t * t * t
			table.insert(result, (a * 2 + (b - before) * t + (before * 2 - a * 5 + b * 4 - after) * t2 + (a * 3 - before - b * 3 + after) * t3) / 2)
		end
	end
	return result
end

-- Walks along a line. Returns the length and a function distance -> (point, flat direction).
function S.track(points: { Vector3 }): (number, (distance: number) -> (Vector3, Vector3))
	assert(#points >= 2, "a line needs two points")
	local starts = { 0 }
	for index = 2, #points do
		starts[index] = starts[index - 1] + (points[index] - points[index - 1]).Magnitude
	end
	local total = starts[#points]
	return total, function(distance: number): (Vector3, Vector3)
		local index = 1
		while index < #points - 1 and starts[index + 1] < distance do
			index += 1
		end
		local a, b = points[index], points[index + 1]
		local length = math.max(starts[index + 1] - starts[index], 0.001)
		local t = math.clamp((distance - starts[index]) / length, 0, 1)
		local flat = v3(b.X - a.X, 0, b.Z - a.Z)
		return a:Lerp(b, t), if flat.Magnitude > 0.001 then flat.Unit else v3(0, 0, -1)
	end
end

-- Hanging rope with flags between two points in the space of `at`. 2 parts per flag plus one rope piece.
function S.bunting(parent: Instance, name: string, at: CFrame, a: Vector3, b: Vector3, sag: number, flags: number, size: number, colors: { Color3 })
	local string = Kit.model(parent, name)
	local function point(t: number): Vector3
		return a:Lerp(b, t) - v3(0, sag * 4 * t * (1 - t), 0)
	end
	local first: BasePart? = nil
	for index = 0, flags do
		local from, to = point(index / (flags + 1)), point((index + 1) / (flags + 1))
		local rope = S.bar(string, S.nth("Rope", index + 1), "Front", at, from, to, 0.25, S.CREAM, nil, 0.1)
		first = first or rope
		if index > 0 then
			local flat = v3(b.X - a.X, 0, b.Z - a.Z)
			local yaw = math.atan2(-flat.Z, flat.X)
			local frame = at * CFrame.new(from) * CFrame.Angles(0, yaw, 0)
			S.fused(string, S.nth("Flag", index), S.PENNANT, v3(size, size, 1), frame, colors[(index - 1) % #colors + 1])
		end
	end
	Kit.setPivot(string, first :: BasePart, at * CFrame.new(a))
	S.sways(string, 5)
end

-- Bookkeeping ---------------------------------------------------------------------

function S.count(root: Instance): number
	local parts = 0
	for _, item in root:GetDescendants() do
		if item:IsA("BasePart") then
			parts += 1
		end
	end
	return parts
end

-- Finishes a builder: pivot on the ground, part count as attribute for the reviewer.
function S.finish(model: Model, primary: BasePart, at: CFrame): Model
	Kit.setPivot(model, primary, at)
	model:SetAttribute("Parts", S.count(model))
	return model
end

return S
