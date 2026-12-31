--!strict
-- Shared modelling helpers of the Pip Village set. Thin layer over world/Kit.luau; nothing here knows about places.
--
-- Conventions of every builder in this folder:
--   build(parent, at, opts?) -> Model. `at` = ground point at the base centre, front is -Z. The model pivot is `at`.
--   `turn` (degrees) goes around a middle: 0 = front (-Z), 90 = right (+X), 180 = back, 270 = left.
--   Kit.part sizes are "as seen": Upright = (diameter, height, diameter), Front = (diameter, diameter, depth).
--   Parts are decor (no collision, no raycast, no touch) unless their look says `collide = true`.
--
-- Motion: Shape.move writes Spin / Sway / Bob for the gallery and the same thing in the words of
-- Logic/Scenic (Motion, Axis, Speed, Amount, Seconds, Range). It sets NO tag, because an SP_Move tag makes the client
-- move it at once and SP_Moving counts for the measuring tool. Shape.activate(root) adds SP_Move to everything prepared.

local CollectionService = game:GetService("CollectionService")
local GeometryService = game:GetService("GeometryService")

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Plan = require(World.MeadowPlan)

export type Look = Kit.Look
export type ShapeName = Kit.ShapeName
export type Options = {
	seed: number?, -- same seed, same model
	variant: number?, -- picks the form; without it the seed does
	color: Color3?, -- main colour of small props
	accent: Color3?,
}
export type Move = {
	spin: number?, -- degrees per second
	sway: number?, -- degrees to either side
	bob: number?, -- studs up and down
	axis: string?, -- "X" | "Y" | "Z" of the pivot, for spin and sway
	seconds: number?, -- one period of sway and bob
	flag: boolean?, -- flutter around the pivot like cloth instead of a stiff swing
	range: number?,
}

local rgb = Color3.fromRGB
local v3 = Vector3.new

local Shape = {}

-- Colours: Plan.COLORS and exactly four accents (WOOD, LAMP, BUBBLE, INK).
Shape.C = Plan.COLORS
Shape.WOOD = rgb(224, 178, 150)
Shape.LAMP = rgb(255, 226, 156)
Shape.BUBBLE = rgb(206, 240, 255)
Shape.INK = Kit.INK
Shape.LAMP_NIGHT = rgb(255, 196, 110) -- LAMP as Neon

local SOLID: Look = { collide = true }
local GHOST: Look = { collide = true, transparency = 1 }
local GLASS: Look = { material = Enum.Material.Glass, transparency = 0.5 }
Shape.SOLID, Shape.GHOST, Shape.GLASS = SOLID, GHOST, GLASS

-- Places -----------------------------------------------------------------------

-- Example: polar(90, 10, 2) = (10, 2, 0), the right side. polar(0, 10, 2) = (0, 2, -10), the front.
function Shape.polar(turn: number, radius: number, y: number): Vector3
	local angle = math.rad(turn)
	return v3(math.sin(angle) * radius, y, -math.cos(angle) * radius)
end

-- The same place, front (-Z) looking away from the middle.
function Shape.around(turn: number, radius: number, y: number): CFrame
	return CFrame.new(Shape.polar(turn, radius, y)) * CFrame.Angles(0, -math.rad(turn), 0)
end

-- Frame in the middle between two points, front (-Z) towards `b`. Safe for upright lines.
function Shape.along(a: Vector3, b: Vector3): CFrame
	local way = (b - a).Unit
	local up = if math.abs(way.Y) > 0.98 then Vector3.zAxis else Vector3.yAxis
	local right = way:Cross(up).Unit
	return CFrame.fromMatrix((a + b) / 2, right, right:Cross(way))
end

-- Point on the front of an ellipsoid at (x, y) next to its centre; front (-Z) looks out of the surface.
function Shape.onFront(center: Vector3, radii: Vector3, x: number, y: number): CFrame
	local rest = math.max(1 - (x / radii.X) ^ 2 - (y / radii.Y) ^ 2, 0.01)
	local offset = v3(x, y, -radii.Z * math.sqrt(rest))
	local normal = (offset / (radii * radii)).Unit
	local point = center + offset
	return CFrame.lookAt(point, point + normal)
end

-- Colours ----------------------------------------------------------------------

function Shape.light(color: Color3, amount: number): Color3
	return Kit.mix(color, Kit.WHITE, amount)
end
function Shape.dark(color: Color3, amount: number): Color3
	return Kit.mix(color, Kit.INK, amount)
end
function Shape.mix(from: Color3, to: Color3, amount: number): Color3
	return Kit.mix(from, to, amount)
end
function Shape.pick(list: { Color3 }, index: number): Color3
	return list[(index - 1) % #list + 1]
end

-- The variant asked for, or one that belongs to the seed.
function Shape.variant(opts: Options?, count: number): number
	local wanted = if opts then opts.variant or opts.seed else nil
	return ((wanted or 1) - 1) % count + 1
end
function Shape.random(opts: Options?): Random
	return Random.new(if opts and opts.seed then opts.seed else 1)
end

-- Building ---------------------------------------------------------------------

export type Maker = {
	model: Model,
	at: CFrame,
	-- `offset` is local to `at`
	add: (name: string, shape: ShapeName, size: Vector3, offset: CFrame, color: Color3, look: Look?) -> Part,
}

function Shape.start(parent: Instance, name: string, at: CFrame): Maker
	local model = Kit.model(parent, name)
	return {
		model = model,
		at = at,
		add = function(partName: string, shape: ShapeName, size: Vector3, offset: CFrame, color: Color3, look: Look?): Part
			return Kit.part(model, partName, shape, size, at * offset, color, look)
		end,
	}
end

-- A second maker for a nested model (own pivot), with the same local space.
function Shape.child(make: Maker, name: string): Maker
	return Shape.start(make.model, name, make.at)
end

function Shape.finish(make: Maker, primary: BasePart, pivot: CFrame?): Model
	Kit.setPivot(make.model, primary, make.at * (pivot or CFrame.identity))
	return make.model
end

-- Round bar through `points`, thickness from `thick` to `thin`, with a ball in every bend (unless `joints` is false).
function Shape.limb(make: Maker, name: string, points: { Vector3 }, thick: number, thin: number, color: Color3, look: Look?, joints: boolean?)
	local count = #points - 1
	for index = 1, count do
		local a, b = points[index], points[index + 1]
		local width = thick + (thin - thick) * (index - 1) / math.max(count - 1, 1)
		local size = v3(width, width, (b - a).Magnitude)
		make.add(string.format("%s_%02d", name, index), "Front", size, Shape.along(a, b), color, look)
		if index < count and joints ~= false then
			make.add(string.format("%sBend_%02d", name, index), "Ball", Vector3.one * width, CFrame.new(b), color)
		end
	end
end

-- Points on an arc around the Y axis, for rails and rings.
function Shape.arc(middle: Vector3, radius: number, from: number, to: number, pieces: number, rise: number?): { Vector3 }
	local points = {}
	for index = 0, pieces do
		local t = index / pieces
		table.insert(points, middle + Shape.polar(from + (to - from) * t, radius, (rise or 0) * t))
	end
	return points
end

-- Rail with round posts along `points` (= where the feet of the posts stand).
function Shape.rail(make: Maker, name: string, points: { Vector3 }, height: number, bar: Color3, post: Color3, postEvery: number?)
	local up = v3(0, height, 0)
	for index = 1, #points do
		if (index - 1) % (postEvery or 1) == 0 or index == #points then
			local foot = CFrame.new(points[index] + v3(0, height / 2, 0))
			make.add(string.format("%sPost_%02d", name, index), "Upright", v3(0.8, height + 0.5, 0.8), foot, post, SOLID)
		end
		if index < #points then
			local a, b = points[index] + up, points[index + 1] + up
			local size = v3(0.6, 0.6, (b - a).Magnitude + 0.3)
			make.add(string.format("%sBar_%02d", name, index), "Front", size, Shape.along(a, b), bar, SOLID)
		end
	end
end

-- Invisible named point for the integrator (prompts, spawns, scenes, effects).
function Shape.point(make: Maker, name: string, offset: CFrame): Part
	return Kit.carrier(make.model, name, make.at * offset)
end

-- Soft light that a lamp part throws. Kit sets the night colour through SP_Glow.
function Shape.lamp(part: BasePart, range: number?)
	Kit.glowsAtNight(part, Shape.LAMP_NIGHT)
	if range then
		Kit.light(part, "Light", range, 0.7, Shape.LAMP)
	end
end

-- Motion hooks -----------------------------------------------------------------

function Shape.move(instance: Instance, spec: Move)
	local kind = if spec.flag then "flag" elseif spec.spin then "spin" elseif spec.sway then "swing" else "bob"
	instance:SetAttribute("Spin", spec.spin)
	instance:SetAttribute("Sway", spec.sway)
	instance:SetAttribute("Bob", spec.bob)
	instance:SetAttribute("Motion", kind)
	instance:SetAttribute("Axis", spec.axis or "Z")
	instance:SetAttribute("Speed", spec.spin)
	instance:SetAttribute("Amount", spec.sway or spec.bob)
	instance:SetAttribute("Seconds", spec.seconds)
	instance:SetAttribute("Range", spec.range or 180)
end

-- Hands everything prepared with Shape.move to client/Controllers/ScenicController. Returns how many.
function Shape.activate(root: Instance): number
	local count = 0
	for _, item in root:GetDescendants() do
		if item:IsA("PVInstance") and item:GetAttribute("Motion") ~= nil then
			CollectionService:AddTag(item, "SP_Move")
			count += 1
		end
	end
	return count
end

-- Carving ----------------------------------------------------------------------
-- Every form is cut once and then cloned. If the cut fails, `fallback` builds the form from plain parts.

type Operation = "union" | "subtract"
local masters: { [string]: PartOperation } = {}
local failed: { [string]: boolean } = {}

-- Uncoloured part for a cut. Eggs are not possible, their SpecialMesh is ignored by CSG.
function Shape.raw(shape: "Block" | "Ball" | "Upright" | "Front" | "Side", size: Vector3, frame: CFrame): Part
	local part = Instance.new("Part")
	part.Anchored = true
	local turned = frame
	if shape == "Ball" then
		part.Shape = Enum.PartType.Ball
	elseif shape ~= "Block" then
		part.Shape = Enum.PartType.Cylinder
		if shape == "Upright" then
			size, turned = v3(size.Y, size.X, size.Z), frame * CFrame.Angles(0, 0, math.rad(90))
		elseif shape == "Front" then
			size, turned = v3(size.Z, size.Y, size.X), frame * CFrame.Angles(0, math.rad(90), 0)
		end
	end
	part.Size = size
	part.CFrame = turned
	return part
end

-- Uses up `parts`; the first one is the body. The first part goes to the origin, so it does not matter whether the
-- result comes back in world space or in the space of that part (same trick as in Kit).
function Shape.combine(operation: Operation, parts: { BasePart }): BasePart
	local options = {
		CollisionFidelity = Enum.CollisionFidelity.Box,
		RenderFidelity = Enum.RenderFidelity.Automatic,
		SplitApart = false,
	}
	local first = parts[1]
	local home = first.CFrame
	for _, part in parts do
		part.CFrame = home:ToObjectSpace(part.CFrame)
	end
	local others: { BasePart } = {}
	for index = 2, #parts do
		table.insert(others, parts[index])
	end
	local made: any
	if operation == "union" then
		made = GeometryService:UnionAsync(first, others, options)
	else
		made = GeometryService:SubtractAsync(first, others, options)
	end
	local result: BasePart? = made[1]
	assert(result, `{operation} left nothing over`)
	for _, part in parts do
		part:Destroy()
	end
	result.CFrame = home * result.CFrame
	return result
end

-- `cut` draws the form around the origin; it lands at `offset`. Never solid: walls and floors are separate parts.
function Shape.carved(
	make: Maker,
	name: string,
	key: string,
	offset: CFrame,
	color: Color3,
	cut: () -> BasePart,
	fallback: (() -> ())?
): PartOperation?
	local master = masters[key]
	if master == nil and not failed[key] then
		local ok, made = pcall(cut)
		if ok then
			master = made :: any
			master.UsePartColor = true
			master.SmoothingAngle = 50
			masters[key] = master
		else
			failed[key] = true
			warn(`Village: {key} could not be carved, plain parts instead: {tostring(made)}`)
		end
	end
	if master == nil then
		if fallback then
			fallback()
		end
		return nil
	end
	local part = master:Clone()
	part.Name = name
	part.CFrame = make.at * offset * master.CFrame
	part.Color = color
	part.Material = Enum.Material.SmoothPlastic
	part.Anchored = true
	part.CanCollide, part.CanQuery, part.CanTouch = false, false, false
	part.Parent = make.model
	return part
end

-- Dome from Kit's carved half ball (flat side down, or up with `flip`), with an egg as fallback.
function Shape.dome(make: Maker, name: string, radii: Vector3, offset: CFrame, color: Color3, flip: boolean?): BasePart
	local frame = if flip then offset * CFrame.Angles(math.pi, 0, 0) else offset
	local ok, made = pcall(function(): BasePart
		return Kit.carved(make.model, name, "HalfBall", radii, make.at * frame, color)
	end)
	if ok then
		return made
	end
	-- Half as high and moved out, so that nothing bulges through the flat side.
	return make.add(name, "Egg", radii * v3(2, 1, 2), frame * CFrame.new(0, radii.Y / 2, 0), color)
end

return table.freeze(Shape)
