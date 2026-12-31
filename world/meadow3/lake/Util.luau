--!strict
-- Shared helpers of the Sugar Lake builders: palette, placing on circles, carved shapes with a fallback, motion hooks.
-- Edit mode only. All builders are placement-agnostic: `at` is the frame of the base centre, front is -Z.
--
-- Motion hooks are attributes only, nothing here moves. Units:
--   Spin    degrees per second around the local Y axis of the pivot
--   Sway    degrees of a slow swing around the pivot
--   Bob     studs up and down
--   Scroll  studs per second along local -Y; the part starts again after ScrollSpan studs (attribute next to it)
--   Pulse   seconds of one slow grow-and-fade
-- The tag SP_Moving is what the measuring tool counts, so the controller for these attributes must exist first.
-- Until then `Util.countMotion = false` keeps the tag off.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Plan = require(World.MeadowPlan)

local rgb = Color3.fromRGB
local v3 = Vector3.new

local Util = {}

export type Look = Kit.Look
export type Options = {
	seed: number?,
	rng: Random?,
	variant: number?,
	scale: number?,
	size: number?,
	depth: number?, -- how far stilts and rocks go on below the pivot
	width: number?,
	height: number?,
}

Util.countMotion = true

-- Colours --------------------------------------------------------------------

local P = Plan.COLORS
Util.C = {
	grass = P.grass, forest = P.forest, field = P.field, sand = P.sand, sandEdge = P.sandEdge, stone = P.stone,
	water = P.water, deep = P.deep, cream = P.cream, coral = P.coral, lilac = P.lilac, white = P.white, pink = P.pink,
	raspberry = P.raspberry, berry = P.berry, bark = P.bark, pearl = P.pearl, violet = P.violet, lakebed = P.lakebed,
	-- the four accents of this district
	lamp = rgb(255, 232, 150), -- warm light, only Neon and window glass
	peach = rgb(255, 200, 158), -- planks in the sun
	foam = rgb(244, 253, 255), -- foam and spray
	glow = rgb(124, 255, 226), -- light under water
}

Util.SOLID = { collide = true } :: Look
Util.HIDDEN = { collide = true, transparency = 1 } :: Look
Util.NEON = { material = Enum.Material.Neon } :: Look
Util.BUBBLE = { material = Enum.Material.Glass, transparency = 0.6, reflectance = 0.08 } :: Look
-- Water is SmoothPlastic on purpose: Glass hides every other transparent thing behind it, so layers would vanish.
Util.VEIL = { transparency = 0.5 } :: Look

-- Placing --------------------------------------------------------------------

-- A point on a circle around `at`, front looking outwards. 0 degrees is the front (-Z), 90 is the left side (-X).
-- Example: at = identity, degrees 90, radius 5, y 2 gives (-5, 2, 0).
function Util.around(at: CFrame, degrees: number, radius: number, y: number): CFrame
	return at * CFrame.Angles(0, math.rad(degrees), 0) * CFrame.new(0, y, -radius)
end

function Util.tilt(x: number, y: number, z: number): CFrame
	return CFrame.Angles(math.rad(x), math.rad(y), math.rad(z))
end

function Util.random(opts: Options?): Random
	local given = opts and opts.rng
	return given or Random.new(opts and opts.seed or 1)
end

function Util.pick(opts: Options?, count: number, rng: Random): number
	local variant = opts and opts.variant
	return if variant then (variant - 1) % count + 1 else rng:NextInteger(1, count)
end

-- Round bar from `a` to `b`.
function Util.rod(parent: Instance, name: string, a: Vector3, b: Vector3, thick: number, color: Color3, look: Look?): Part
	local long = math.max((b - a).Magnitude, 0.05)
	local up = if math.abs((b - a).Unit.Y) > 0.99 then Vector3.xAxis else Vector3.yAxis
	return Kit.part(parent, name, "Front", v3(thick, thick, long), CFrame.lookAt((a + b) / 2, b, up), color, look)
end

-- Rope that hangs through: two bars.
function Util.rope(parent: Instance, name: string, a: Vector3, b: Vector3, sag: number, color: Color3)
	local middle = (a + b) / 2 - Vector3.yAxis * sag
	Util.rod(parent, name .. "A", a, middle, 0.35, color)
	Util.rod(parent, name .. "B", middle, b, 0.35, color)
end

-- Named invisible part for other systems to attach to.
function Util.point(model: Model, name: string, at: CFrame): Part
	return Kit.carrier(model, name, at)
end

function Util.ground(part: BasePart)
	CollectionService:AddTag(part, "SP_Ground")
end

-- Motion ---------------------------------------------------------------------

export type Hooks = { Spin: number?, Sway: number?, Bob: number?, Scroll: number?, ScrollSpan: number?, Pulse: number? }
function Util.motion(instance: Instance, hooks: Hooks)
	for name, value in hooks :: any do
		instance:SetAttribute(name, value)
	end
	if Util.countMotion then
		CollectionService:AddTag(instance, "SP_Moving")
	end
end

-- Sets the pivot and writes down how many parts were used.
function Util.finish(model: Model, primary: BasePart, at: CFrame): Model
	Kit.setPivot(model, primary, at)
	local count = 0
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			count += 1
		end
	end
	model:SetAttribute("PartCount", count)
	return model
end

-- Carved shapes --------------------------------------------------------------

export type Raw = { shape: Kit.ShapeName, size: Vector3, at: CFrame }
type Fidelity = Enum.CollisionFidelity

local masters: { [string]: BasePart | false } = {}

local function raw(piece: Raw): Part
	local part = Instance.new("Part")
	local size, at = piece.size, piece.at
	if piece.shape == "Ball" then
		part.Shape = Enum.PartType.Ball
	elseif piece.shape == "Wedge" then
		part.Shape = Enum.PartType.Wedge
	elseif piece.shape == "Upright" then
		part.Shape = Enum.PartType.Cylinder
		size, at = v3(size.Y, size.X, size.Z), at * CFrame.Angles(0, 0, math.rad(90))
	elseif piece.shape == "Front" then
		part.Shape = Enum.PartType.Cylinder
		size, at = v3(size.Z, size.Y, size.X), at * CFrame.Angles(0, math.rad(90), 0)
	elseif piece.shape == "Side" then
		part.Shape = Enum.PartType.Cylinder
	end
	part.Anchored = true
	part.Size = size
	part.CFrame = at
	return part
end

-- Cuts `holes` out of a joined `body`. The result is made once per key and cloned after that. nil when CSG fails;
-- every caller then builds a plain version out of parts. `scale` stretches along X, Y, Z of the drawing.
function Util.carved(
	parent: Instance,
	name: string,
	key: string,
	body: { Raw },
	holes: { Raw },
	scale: Vector3,
	at: CFrame,
	color: Color3,
	look: Look?,
	collision: Fidelity?
): BasePart?
	if masters[key] == nil then
		local good, result = pcall(function(): BasePart
			local options = {
				CollisionFidelity = collision or Enum.CollisionFidelity.Box,
				RenderFidelity = Enum.RenderFidelity.Automatic,
				SplitApart = false,
			}
			-- Everything is moved into the space of the first piece, as Kit does: then world space and part space are
			-- the same and it does not matter in which of the two the result comes back.
			local parts: { BasePart } = {}
			for _, piece in body do
				table.insert(parts, raw(piece))
			end
			local cuts: { BasePart } = {}
			for _, piece in holes do
				table.insert(cuts, raw(piece))
			end
			local home = parts[1].CFrame
			for _, list in { parts, cuts } do
				for _, part in list do
					part.CFrame = home:ToObjectSpace(part.CFrame)
				end
			end
			local current: BasePart = parts[1]
			if #parts > 1 then
				local others = table.move(parts, 2, #parts, 1, {} :: { BasePart })
				current = (GeometryService:UnionAsync(current, others, options) :: any)[1]
			end
			if #cuts > 0 then
				current = (GeometryService:SubtractAsync(current, cuts, options) :: any)[1]
			end
			assert(current, "nothing left")
			current.CFrame = home * current.CFrame
			return current
		end)
		masters[key] = if good then result else false
		if not good then
			warn(`Sugar Lake: {key} could not be carved, plain parts are used. {result}`)
		end
	end
	local original = masters[key]
	if not original then
		return nil
	end
	local part = original:Clone()
	local turned = original.CFrame.Rotation
	local style = look or {} :: Look
	local transparency = style.transparency or 0
	part.Name = name
	part.Size = original.Size * turned:VectorToObjectSpace(scale):Abs()
	part.CFrame = at * CFrame.new(original.CFrame.Position * scale) * turned
	part.Color = color
	part.Material = style.material or Enum.Material.SmoothPlastic
	part.Transparency = transparency
	part.Reflectance = style.reflectance or 0
	part.Anchored = true
	part.CanCollide = style.collide == true
	part.CanQuery = style.collide == true
	part.CanTouch = false
	part.CastShadow = transparency < 0.5 and part.Size.Magnitude > 5
	if part:IsA("PartOperation") then
		part.UsePartColor = true
		part.SmoothingAngle = 50
	end
	part.Parent = parent
	return part
end

-- Frees the carved originals; call it when a build is done.
function Util.forget()
	for _, part in masters do
		if part then
			part:Destroy()
		end
	end
	table.clear(masters)
end

-- Half ball, flat side at `at`. `size` = (width, height, depth) as seen.
function Util.dome(parent: Instance, name: string, size: Vector3, at: CFrame, color: Color3, look: Look?): BasePart
	local scale = v3(size.X / 2, size.Y, size.Z / 2)
	local made = Util.carved(parent, name, "Dome", { { shape = "Ball", size = Vector3.one * 2, at = CFrame.identity } }, {
		{ shape = "Block", size = v3(3, 2, 3), at = CFrame.new(0, -1, 0) },
	}, scale, at, color, look, Enum.CollisionFidelity.Hull)
	return made or Kit.part(parent, name, "Egg", v3(size.X, size.Y * 2, size.Z), at, color, look)
end

-- Open bowl, the rim lies at `at` and the bowl hangs below it. The base of every boat.
function Util.bowl(parent: Instance, name: string, size: Vector3, at: CFrame, color: Color3, look: Look?): BasePart
	local scale = v3(size.X / 2, size.Y, size.Z / 2)
	local made = Util.carved(parent, name, "Bowl", { { shape = "Ball", size = Vector3.one * 2, at = CFrame.identity } }, {
		{ shape = "Block", size = v3(3, 2, 3), at = CFrame.new(0, 1, 0) },
		{ shape = "Ball", size = Vector3.one * 1.64, at = CFrame.identity },
	}, scale, at, color, look, Enum.CollisionFidelity.Hull)
	return made or Util.dome(parent, name, size, at * CFrame.Angles(math.pi, 0, 0), color, look)
end

-- Lying ring in one part, or a wreath of flat bars when carving fails.
function Util.hoop(parent: Instance, name: string, diameter: number, wall: number, height: number, at: CFrame, color: Color3, look: Look?): BasePart
	local thin = math.clamp(wall / diameter * 2, 0.02, 0.8)
	local step = math.round(thin * 50) / 50
	step = math.max(step, 0.02)
	local inner = 10 * (1 - step) -- drawn 10 wide
	local half = CFrame.Angles(0, math.pi / 24, 0)
	local made = Util.carved(parent, name, `Hoop {step}`, {
		{ shape = "Upright", size = v3(10, 1, 10), at = CFrame.identity },
		{ shape = "Upright", size = v3(10, 1, 10), at = half },
	}, {
		{ shape = "Upright", size = v3(inner, 2, inner), at = CFrame.identity },
		{ shape = "Upright", size = v3(inner, 2, inner), at = half },
	}, v3(diameter / 10, height, diameter / 10), at, color, look)
	if made then
		return made
	end
	local first: BasePart? = nil
	for index = 1, 10 do
		local radius = (diameter - wall) / 2
		local size = v3(diameter * math.tan(math.pi / 10), height, wall)
		local bar = Kit.part(parent, name, "Block", size, Util.around(at, index * 36, radius, 0), color, look)
		first = first or bar
	end
	return first :: BasePart
end

-- Round forms shared by several pieces ----------------------------------------

-- One soft band of rock: a solid drum with a pillow around it, so the edge is round and not a tin.
-- The pillow is an egg whose surface meets the drum exactly at its top and bottom edge.
-- Example: diameter 20, height 6, bulge 1.1 gives an egg 22 wide; at y 3 its half width has to be 10, so its half height
-- is 3 / sqrt(1 - (10 / 11)^2) = 7.2. That would stick out at the top, therefore neighbours have to overlap it: `cap`
-- limits the egg to 1.35 times the height of the band.
function Util.band(parent: Instance, name: string, diameter: number, height: number, at: CFrame, color: Color3, bulge: number?): Part
	local swell = bulge or 1.1
	local core = Kit.part(parent, name, "Upright", v3(diameter, height, diameter), at, color, Util.SOLID)
	Kit.part(parent, name .. "Pillow", "Egg", v3(diameter * swell, height * 1.35, diameter * swell), at, color)
	return core
end

-- Wreath of flat foam lobes around something that stands in the water. One model, breathes as a whole.
function Util.foamWreath(parent: Instance, name: string, at: CFrame, radius: number, lobes: number, rng: Random): Model
	local model = Kit.model(parent, name)
	local first: Part? = nil
	for index = 1, lobes do
		local wide = 2 * math.pi * radius / lobes * rng:NextNumber(0.95, 1.3)
		local size = v3(wide, rng:NextNumber(0.5, 0.8), rng:NextNumber(1.8, 3))
		local spot = Util.around(at, index / lobes * 360 + rng:NextNumber(-5, 5), radius, 0.1)
		local lobe = Kit.part(model, "Foam", "Egg", size, spot, Util.C.foam)
		lobe.CastShadow = false
		first = first or lobe
	end
	Kit.setPivot(model, first :: Part, at)
	Util.motion(model, { Pulse = rng:NextNumber(3, 4.5) })
	return model
end

-- Lantern on a pole, warm light. 5 parts.
function Util.lantern(parent: Instance, at: CFrame, height: number, wood: Color3, cap: Color3, light: boolean?): Model
	local C = Util.C
	local model = Kit.model(parent, "Lantern")
	local pole = Kit.part(model, "Pole", "Upright", v3(0.7, height, 0.7), at * CFrame.new(0, height / 2, 0), wood)
	Util.rod(model, "Arm", (at * CFrame.new(0, height - 0.4, 0)).Position, (at * CFrame.new(1.7, height, 0)).Position, 0.45, wood)
	local bulb = Kit.part(model, "Bulb", "Ball", Vector3.one * 1.5, at * CFrame.new(1.8, height - 1.1, 0), C.lamp, Util.NEON)
	Kit.part(model, "Hat", "Egg", v3(2, 1.1, 2), at * CFrame.new(1.8, height - 0.35, 0), cap)
	if light then
		Kit.light(bulb, "Glow", 16, 0.7, C.lamp)
	end
	Kit.setPivot(model, pole, at)
	Util.motion(bulb, { Pulse = 3.5 })
	return model
end

return Util
