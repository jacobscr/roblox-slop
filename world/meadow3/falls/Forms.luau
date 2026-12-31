--!strict
-- Bubble Falls, shared shapes: the only file of this folder that talks to Kit and MeadowPlan. Edit mode only.
--
-- FRAME: every builder gets `at`, a frame on the ground at the base centre. Front is -Z. All sizes are studs.
--
-- THREE CARVED STONES carry the whole district. Each is made once and then cloned with its own size and colour, so
-- hundreds of stones share three meshes. Loaf and cake are convex, so collision Hull is exact.
--   loaf  a cushion: block with all edges and corners round (3 blocks, 12 bars, 8 balls joined). Walls, ledges, arches.
--   cake  a ball cut flat on top and bottom: a pancake with a bulging rim. Pillars, terraces, rims.
--   bowl  a cake with a round hollow in its top, for pools and craters. Its hull closes the hollow: nobody falls in.
-- If CSG fails, a loaf becomes an egg, a cake or bowl a cylinder of the same size (still one part each).
--
-- MOTION HOOKS, attributes the client may animate later (tag SP_Moving, period in `Seconds`, offset in `Phase` 0..1):
--   Spin    degrees per second around the own Y axis      Sway   degrees to each side around the pivot
--   Bob     studs up and down                             Scroll studs per second along the own -Y axis (falling water)
--   Pulse   share of the size, 0.1 = 10 %

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")

local world = script.Parent.Parent.Parent
local Kit = require(world.Kit)
local Plan = require(world.MeadowPlan)

export type Look = Kit.Look
export type Tones = { light: Color3, mid: Color3, dark: Color3 }
export type Seed = number | Random | nil

local P = Plan.COLORS
local v3 = Vector3.new

local Forms = {}

Forms.Kit = Kit

-- Colours of the site first, then exactly four accents of this district.
Forms.C = {
	grass = P.grass,
	forest = P.forest,
	field = P.field,
	stone = P.stone,
	violet = P.violet,
	grotto = P.grotto,
	water = P.water,
	deep = P.deep,
	white = P.white,
	cream = P.cream,
	pearl = P.pearl,
	pink = P.pink,
	coral = P.coral,
	lilac = P.lilac,
	sand = P.sand,
	bark = P.bark,
	-- accents
	glow = Color3.fromRGB(150, 250, 246), -- light in caves and vents, Neon
	sunny = Color3.fromRGB(255, 226, 150), -- lamps, one sinter step
	moss = Color3.fromRGB(150, 228, 150), -- cushions on wet rock
	foam = Color3.fromRGB(232, 250, 255), -- foam in shade; pure white looks grey next to it
}
local C = Forms.C

-- The three tones of all rock in the district.
Forms.ROCK = {
	light = Kit.mix(P.stone, P.pearl, 0.62),
	mid = P.stone,
	dark = Kit.mix(P.stone, P.violet, 0.5),
} :: Tones
Forms.ROCK_LIST = { Forms.ROCK.mid, Forms.ROCK.light, Forms.ROCK.dark }

Forms.SOLID = { collide = true } :: Look
Forms.GLASS = { material = Enum.Material.Glass, transparency = 0.62 } :: Look
Forms.NEON = { material = Enum.Material.Neon } :: Look

-- Random ---------------------------------------------------------------------------

function Forms.rng(seed: Seed): Random
	if typeof(seed) == "Random" then
		return seed :: Random
	end
	return Random.new((seed :: number?) or 1)
end

-- The same colour, a little lighter or darker.
function Forms.vary(color: Color3, rng: Random, amount: number?): Color3
	local reach = amount or 0.12
	local shift = rng:NextNumber(-reach, reach)
	return Kit.mix(color, if shift > 0 then C.white else C.violet, math.abs(shift))
end

-- Carved stones ----------------------------------------------------------------------

local OPTIONS = {
	CollisionFidelity = Enum.CollisionFidelity.Hull,
	RenderFidelity = Enum.RenderFidelity.Automatic,
	SplitApart = false,
}
local masters: { [string]: PartOperation | false } = {}

local function raw(shape: Enum.PartType, size: Vector3, at: CFrame): Part
	local part = Instance.new("Part")
	part.Shape = shape
	part.Anchored = true
	part.Size = size
	part.CFrame = at
	return part
end

-- All parts of a master; the first one is a block without any turn and gives the result its axes.
local function pieces(key: string): { Part }
	local Block, Ball, Cylinder = Enum.PartType.Block, Enum.PartType.Ball, Enum.PartType.Cylinder
	if key ~= "loaf" then
		return { raw(Block, v3(20, 9, 20), CFrame.identity), raw(Ball, Vector3.one * 20, CFrame.identity) }
	end
	-- Cube of 20 with corners of radius 6: the centres of the corner balls sit 4 from the middle.
	local list = {
		raw(Block, v3(20, 8, 8), CFrame.identity),
		raw(Block, v3(8, 20, 8), CFrame.identity),
		raw(Block, v3(8, 8, 20), CFrame.identity),
	}
	for _, a in { -4, 4 } do
		for _, b in { -4, 4 } do
			table.insert(list, raw(Cylinder, v3(8, 12, 12), CFrame.new(0, a, b)))
			table.insert(list, raw(Cylinder, v3(8, 12, 12), CFrame.new(a, 0, b) * CFrame.Angles(0, 0, math.pi / 2)))
			table.insert(list, raw(Cylinder, v3(8, 12, 12), CFrame.new(a, b, 0) * CFrame.Angles(0, math.pi / 2, 0)))
			for _, c in { -4, 4 } do
				table.insert(list, raw(Ball, Vector3.one * 12, CFrame.new(a, b, c)))
			end
		end
	end
	return list
end

local function carve(key: string): PartOperation | false
	local others = pieces(key)
	local first = table.remove(others, 1) :: Part
	local ok, made = pcall(function(): any
		if key == "loaf" then
			return (GeometryService:UnionAsync(first, others, OPTIONS) :: any)[1]
		end
		local cake = (GeometryService:IntersectAsync(first, others, OPTIONS) :: any)[1]
		if key == "cake" then
			return cake
		end
		-- 2.6 of 9 deep; the cutter reaches out of the top, so no thin skin is left over.
		local hollow = raw(Enum.PartType.Cylinder, v3(5.2, 14.6, 14.6), CFrame.new(0, 4.5, 0) * CFrame.Angles(0, 0, math.pi / 2))
		local bowl = (GeometryService:SubtractAsync(cake, { hollow }, OPTIONS) :: any)[1]
		cake:Destroy()
		hollow:Destroy()
		return bowl
	end)
	first:Destroy()
	for _, other in others do
		other:Destroy()
	end
	if not ok or not made then
		warn(`Bubble Falls: no carved {key}, plain parts instead`)
		return false
	end
	made.UsePartColor = true
	made.SmoothingAngle = 40 -- the rounded sides shade smoothly, the flat cuts keep a soft edge
	made.CFrame = CFrame.identity
	return made
end

local function stone(
	key: string,
	plain: Kit.ShapeName,
	parent: Instance,
	name: string,
	size: Vector3,
	at: CFrame,
	color: Color3,
	look: Look?
): BasePart
	local master = masters[key]
	if master == nil then
		master = carve(key)
		masters[key] = master
	end
	if not master then
		return Kit.part(parent, name, plain, size, at, color, look)
	end
	local style: Look = look or {}
	local part = master:Clone()
	local transparency = style.transparency or 0
	part.Name = name
	part.Size = size
	part.CFrame = at
	part.Color = color
	part.Material = style.material or Enum.Material.SmoothPlastic
	part.Transparency = transparency
	part.Reflectance = style.reflectance or 0
	part.Anchored = true
	part.CanCollide = style.collide == true
	part.CanQuery = style.collide == true
	part.CanTouch = false
	part.CastShadow = math.max(size.X, size.Y, size.Z) >= 3 and transparency < 0.5
	part.Parent = parent
	return part
end

-- Size as seen: width, height, depth.
function Forms.loaf(parent: Instance, name: string, size: Vector3, at: CFrame, color: Color3, look: Look?): BasePart
	return stone("loaf", "Egg", parent, name, size, at, color, look)
end

-- Size as seen: diameter, height, diameter. The flat top is 89 % as wide as the rim.
function Forms.cake(parent: Instance, name: string, size: Vector3, at: CFrame, color: Color3, look: Look?): BasePart
	return stone("cake", "Upright", parent, name, size, at, color, look)
end

-- Bowl with water in it: 2 parts. Size as seen; the water lies 12 % of the height below the rim.
function Forms.basin(parent: Instance, name: string, size: Vector3, at: CFrame, color: Color3, water: Color3, look: Look?): (BasePart, BasePart)
	local bowl = stone("bowl", "Upright", parent, name, size, at, color, { collide = true })
	local top = if masters.bowl then size.Y * 0.38 else size.Y * 0.5 + 0.1 -- without a hollow it lies on top
	local disc = v3(size.X * 0.75, size.Y * 0.1 + 0.2, size.Z * 0.75)
	local place = at * CFrame.new(0, top - disc.Y / 2, 0)
	local filled = stone("cake", "Upright", parent, name .. "Water", disc, place, water, look or { transparency = 0.12, reflectance = 0.06 })
	filled.CastShadow = false
	return bowl, filled
end

-- For the few other cuts (cave shell). Returns nil when CSG fails; the caller builds with parts then.
function Forms.cut(main: Part, others: { Part }, fidelity: Enum.CollisionFidelity): PartOperation?
	local options = { CollisionFidelity = fidelity, RenderFidelity = Enum.RenderFidelity.Automatic, SplitApart = false }
	local ok, made = pcall(function(): any
		return (GeometryService:SubtractAsync(main, others, options) :: any)[1]
	end)
	main:Destroy()
	for _, other in others do
		other:Destroy()
	end
	return if ok then made else nil
end

-- Simple pieces ----------------------------------------------------------------------

function Forms.egg(parent: Instance, name: string, size: Vector3, at: CFrame, color: Color3, look: Look?): Part
	return Kit.part(parent, name, "Egg", size, at, color, look)
end

function Forms.ball(parent: Instance, name: string, diameter: number, at: Vector3, color: Color3, look: Look?): Part
	return Kit.part(parent, name, "Ball", Vector3.one * diameter, CFrame.new(at), color, look)
end

-- Frame in the middle between two points, Y axis from `a` to `b`.
function Forms.between(a: Vector3, b: Vector3): CFrame
	local up = (b - a).Unit
	local side = up:Cross(Vector3.zAxis)
	side = if side.Magnitude < 0.05 then up:Cross(Vector3.yAxis).Unit else side.Unit -- bars along Z
	return CFrame.fromMatrix((a + b) / 2, side, up)
end

-- Round bar from `a` to `b`.
function Forms.rod(parent: Instance, name: string, a: Vector3, b: Vector3, thick: number, color: Color3, look: Look?): Part
	return Kit.part(parent, name, "Upright", v3(thick, (b - a).Magnitude, thick), Forms.between(a, b), color, look)
end

-- Kit counts anything "Neon" or thin as shadowless already; this switches it off for the rest.
function Forms.shadeless<T>(part: T): T
	(part :: any).CastShadow = false
	return part
end

-- Invisible named part for scripts and other builders.
function Forms.point(parent: Instance, name: string, at: CFrame, size: Vector3?): Part
	return Kit.carrier(parent, name, at, size)
end

function Forms.move(part: Instance, kind: "Spin" | "Sway" | "Bob" | "Scroll" | "Pulse", amount: number, seconds: number, phase: number?)
	part:SetAttribute(kind, amount)
	part:SetAttribute("Seconds", seconds)
	part:SetAttribute("Phase", phase or 0)
	CollectionService:AddTag(part, "SP_Moving")
end

-- One bubble: glass ball and, from 2.5 studs on, a white glint that makes it read as a bubble and not as a hole.
function Forms.bubble(parent: Instance, name: string, diameter: number, at: Vector3, rng: Random, bob: number?): Part
	local tint = Kit.mix(C.water, if rng:NextNumber() < 0.35 then C.lilac else C.white, 0.4)
	local ball = Forms.ball(parent, name, diameter, at, tint, { material = Enum.Material.Glass, transparency = 0.55, reflectance = 0.1 })
	ball.CastShadow = false
	local phase = rng:NextNumber()
	local seconds = rng:NextNumber(3, 5)
	Forms.move(ball, "Bob", bob or diameter * 0.25, seconds, phase)
	if diameter >= 2.5 then
		local frame = CFrame.new(at) * CFrame.Angles(math.rad(-38), math.rad(28), 0) * CFrame.new(0, 0, -diameter * 0.45)
		local size = v3(diameter * 0.24, diameter * 0.14, 0.24)
		local glint = Forms.egg(parent, name .. "Glint", size, frame, C.white, { transparency = 0.1 })
		Forms.move(glint, "Bob", bob or diameter * 0.25, seconds, phase)
	end
	return ball
end

-- Particles without any texture: the default sparkle of Roblox stays. Set `Texture` in Studio if puffs are wanted.
function Forms.emitter(parent: BasePart, name: string, size: number, rate: number, speed: number, life: number, color: Color3): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = name
	emitter.Color = ColorSequence.new(color)
	emitter.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, size * 0.35),
		NumberSequenceKeypoint.new(0.4, size),
		NumberSequenceKeypoint.new(1, size * 1.3),
	})
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.5),
		NumberSequenceKeypoint.new(0.5, 0.65),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.LightInfluence = 0.5
	emitter.EmissionDirection = Enum.NormalId.Top
	emitter.Speed = NumberRange.new(speed * 0.6, speed)
	emitter.Lifetime = NumberRange.new(life * 0.7, life)
	emitter.Rate = rate
	emitter.SpreadAngle = Vector2.new(22, 22)
	emitter.Parent = parent
	return emitter
end

-- Lines ------------------------------------------------------------------------------

export type Line = { points: { Vector3 }, starts: { number }, total: number }

function Forms.line(points: { Vector3 }): Line
	assert(#points >= 2, "a line needs two points")
	local starts: { number } = {}
	local total = 0
	for index = 1, #points - 1 do
		starts[index] = total
		total += (points[index + 1] - points[index]).Magnitude
	end
	return { points = points, starts = starts, total = total }
end

-- Point at a distance along the line and the running direction there. Runs straight on beyond both ends.
function Forms.along(line: Line, distance: number): (Vector3, Vector3)
	local index = 1
	while index < #line.starts and distance >= line.starts[index + 1] do
		index += 1
	end
	local a, b = line.points[index], line.points[index + 1]
	local direction = (b - a).Unit
	return a + direction * (distance - line.starts[index]), direction
end

-- Level normal on the right of the running direction. A line that runs left to right, seen by somebody in front
-- of the wall, therefore has its open side towards that person.
function Forms.outward(direction: Vector3): Vector3
	return v3(direction.X, 0, direction.Z).Unit:Cross(Vector3.yAxis)
end

-- Upright frame at `position` whose front (-Z) looks along `out`.
function Forms.facing(position: Vector3, out: Vector3): CFrame
	return CFrame.lookAt(position, position + v3(out.X, 0, out.Z))
end

-- Half ring standing upright, open side down, centre at `at`, seen from -Z. Diameters in studs. nil without CSG.
function Forms.bow(parent: Instance, name: string, outer: number, deep: number, at: CFrame, color: Color3, look: Look?): BasePart?
	local ok, made = pcall(function(): BasePart
		local key = Kit.ring(20, 19, 1, 0) -- the half with z > 0
		-- Turned by -90 degrees around X the ring's +Z points up and its height runs along Z.
		return Kit.carved(parent, name, key, v3(outer / 20, deep, outer / 20), at * CFrame.Angles(math.rad(-90), 0, 0), color, look)
	end)
	return if ok then made else nil
end

function Forms.model(parent: Instance, name: string): Model
	return Kit.model(parent, name)
end

-- Pivot on the ground at the base centre, whatever the primary part is.
function Forms.finish(model: Model, primary: BasePart, at: CFrame): Model
	Kit.setPivot(model, primary, at)
	return model
end

return Forms
