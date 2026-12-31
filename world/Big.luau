--!strict
-- Building pieces that only large sites need: water, falls, lifts, slides, bridges, tree decks, far coast, landmarks.
-- Same rules as Kit: Edit mode only, sizes in studs, front is -Z. Tags and attributes of toys: docs/integration/living-world.md.

local CollectionService = game:GetService("CollectionService")

local Kit = require(script.Parent.Kit)

type Context = Kit.Context
type Look = Kit.Look

local rgb = Color3.fromRGB
local WHITE, INK, GOLD = Kit.WHITE, Kit.INK, Kit.GOLD
local GLASS: Look = { material = Enum.Material.Glass, transparency = 0.6 }
local SOLID: Look = { collide = true }
local HIDDEN: Look = { transparency = 1, collide = true }

local Big = {}

-- Lines ------------------------------------------------------------------------

-- Points on a soft curve through `points`, about `step` studs apart.
function Big.curve(points: { Vector3 }, step: number): { Vector3 }
	local result = { points[1] }
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local before, after = points[index - 1] or a - (b - a), points[index + 2] or b + (b - a)
		local count = math.max(math.round((b - a).Magnitude / step), 1)
		for part = 1, count do
			local t = part / count
			local t2, t3 = t * t, t * t * t
			table.insert(
				result,
				((a * 2) + (b - before) * t + (before * 2 - a * 5 + b * 4 - after) * t2 + (a * 3 - before - b * 3 + after) * t3) / 2
			)
		end
	end
	return result
end

-- One flat bar per stretch. `up` lifts it, `side` moves it to the right of the running direction.
function Big.strip(
	parent: Instance,
	name: string,
	points: { Vector3 },
	size: Vector2,
	color: Color3,
	look: Look?,
	side: number?,
	up: number?
): { Part }
	local parts: { Part } = {}
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local frame = CFrame.lookAt((a + b) / 2, b) * CFrame.new(side or 0, up or 0, 0)
		local long = Vector3.new(size.X, size.Y, (b - a).Magnitude + size.Y * 0.4)
		table.insert(parts, Kit.part(parent, string.format("%s_%02d", name, index), "Block", long, frame, color, look))
	end
	return parts
end

local function toWorld(context: Context, points: { Vector3 }): { Vector3 }
	local result = {}
	for _, point in points do
		table.insert(result, context.origin + point)
	end
	return result
end

local function yawTo(from: Vector3, to: Vector3): number
	return math.deg(math.atan2(from.X - to.X, from.Z - to.Z))
end

-- Water ------------------------------------------------------------------------

export type LakeSpec = {
	x1: number, x2: number, z1: number, z2: number, top: number,
	color: Color3, deepColor: Color3,
	deeps: { { x: number, z: number, diameter: number } },
}

-- Tag and attributes for client/Controllers/ScenicController (see also Lively.move).
local function move(instance: Instance, attributes: { [string]: any })
	for name, value in attributes do
		instance:SetAttribute(name, value)
	end
	CollectionService:AddTag(instance, "SP_Move")
end

-- One flat surface. Where the ground is higher it covers the water, so the shore needs no outline.
function Big.lake(context: Context, parent: Instance, spec: LakeSpec)
	local folder = Kit.folder(parent, "Lake")
	local middleX, middleZ = (spec.x1 + spec.x2) / 2, (spec.z1 + spec.z2) / 2
	local size = Vector3.new((spec.x2 - spec.x1) / 2, 0.4, (spec.z2 - spec.z1) / 2)
	for index = 0, 3 do
		local x = middleX + (index % 2 - 0.5) * size.X
		local z = middleZ + (index // 2 - 0.5) * size.Z
		local frame = CFrame.new(context.origin + Vector3.new(x, spec.top - 0.2, z))
		local look: Look = { transparency = 0.25, reflectance = 0.05 }
		Kit.part(folder, `LakeWater_0{index + 1}`, "Block", size, frame, spec.color, look).CastShadow = false
	end
	for index, deep in spec.deeps do
		local frame = CFrame.new(context.origin + Vector3.new(deep.x, spec.top - 0.75, deep.z))
		local disc = Vector3.new(deep.diameter, 0.1, deep.diameter)
		Kit.part(folder, `LakeDeep_0{index}`, "Upright", disc, frame, spec.deepColor, { transparency = 0.35 }).CastShadow = false
	end
end

function Big.stream(context: Context, parent: Instance, points: { Vector3 }, width: number, color: Color3)
	local folder = Kit.folder(parent, "Stream")
	local bed = Big.curve(toWorld(context, points), 7)
	for _, part in Big.strip(folder, "Stream", bed, Vector2.new(width, 0.5), color, { transparency = 0.2 }) do
		part.CastShadow = false
	end
end

-- Three bands of falling water that lean over the lip, foam at the bottom.
function Big.waterfall(context: Context, parent: Instance, at: Vector3, top: number, width: number, color: Color3): Model
	local model = Kit.model(parent, "BubbleFalls")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	local height = top - at.Y
	local center = context.origin + Vector3.new(at.X, (top + at.Y) / 2, at.Z)
	local first: Part? = nil
	for index, band in { { x = -0.34, w = 0.3, z = 0 }, { x = 0, w = 0.42, z = 0.8 }, { x = 0.35, w = 0.28, z = 0.2 } } do
		local size = Vector3.new(band.w * width, height, 1.2)
		local frame = CFrame.new(center + Vector3.new(band.x * width, 0, band.z))
		local tone = if index == 2 then Kit.mix(color, WHITE, 0.75) else Kit.mix(color, WHITE, 0.5)
		local part = Kit.part(model, `Band_0{index}`, "Block", size, frame, tone, { transparency = 0.15 })
		first = first or part
		CollectionService:AddTag(part, "SP_Waterfall")
	end
	for index = 1, 7 do
		local x = (index - 4) / 7 * width * 1.15
		local size = Vector3.new(5.5, 4, 5) * (1 - math.abs(index - 4) * 0.08)
		local frame = CFrame.new(context.origin + Vector3.new(at.X + x, at.Y + 1, at.Z + 1.5))
		local foam = Kit.part(model, `Foam_0{index}`, "Egg", size, frame, WHITE)
		move(foam, { Motion = "bob", Amount = 0.8, Seconds = 1.1 + index % 3 * 0.25, Range = 220 })
	end
	for index, spray in { { y = top - 1, speed = 26, size = 2.6, life = height / 30, rate = 26 }, { y = at.Y + 2, speed = 5, size = 7, life = 2.2, rate = 14 } } do
		local carrier = Kit.carrier(model, `Spray_0{index}`, CFrame.new(context.origin + Vector3.new(at.X, spray.y, at.Z + 1.4)), Vector3.new(width * 0.9, 0.4, 1))
		local emitter = Instance.new("ParticleEmitter")
		emitter.Texture = "rbxasset://textures/particles/smoke_main.dds"
		emitter.Color = ColorSequence.new(WHITE)
		emitter.LightInfluence = 0.4
		emitter.EmissionDirection = if index == 1 then Enum.NormalId.Bottom else Enum.NormalId.Top
		emitter.Speed = NumberRange.new(spray.speed * 0.8, spray.speed * 1.2)
		emitter.Acceleration = Vector3.new(0, if index == 1 then -12 else -1, 0)
		emitter.Lifetime = NumberRange.new(spray.life * 0.8, spray.life)
		emitter.Rate = spray.rate
		emitter.Size = NumberSequence.new(spray.size)
		emitter.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.2, 0.45), NumberSequenceKeypoint.new(1, 1),
		})
		emitter.SpreadAngle = Vector2.new(if index == 1 then 4 else 35, 10)
		emitter.Parent = carrier
	end
	Kit.setPivot(model, first :: Part, CFrame.new(context.origin + at))
	return model
end

-- The lake seems to go on: a far sheet of water, and hills behind it. All part of the backdrop.
export type SeaSpec = { x1: number, x2: number, z1: number, z2: number, top: number }
function Big.farSea(context: Context, model: Model, sea: SeaSpec, color: Color3, coast: { Kit.Silhouette }, coastColor: Color3)
	local size = Vector3.new(sea.x2 - sea.x1, 1, sea.z2 - sea.z1)
	local middle = Vector3.new((sea.x1 + sea.x2) / 2, sea.top - 0.5, (sea.z1 + sea.z2) / 2)
	Kit.part(model, "FarSea", "Block", size, CFrame.new(context.origin + middle), color, { reflectance = 0.05 }).CastShadow = false
	for index, hill in coast do
		local frame = CFrame.new(context.origin + Vector3.new(hill.x, hill.y, hill.z))
		local part = Kit.part(model, `FarCoast_0{index}`, "Ball", Vector3.one * hill.diameter, frame, coastColor)
		part.CastShadow = false
	end
end

-- Toys -------------------------------------------------------------------------

local function target(part: BasePart, at: Vector3)
	local attachment = Instance.new("Attachment")
	attachment.Name = "LaunchTarget"
	attachment.Parent = part
	attachment.WorldPosition = at
end

-- A big hat with a golden rim that throws the player to `to`.
function Big.bounceMushroom(context: Context, parent: Instance, id: string, from: Vector3, to: Vector3, arc: number, size: number, color: Color3): Model
	local model = Kit.model(parent, id)
	local at = Kit.at(context.origin + from, yawTo(from, to))
	Kit.part(model, "Stem", "Upright", Vector3.new(size * 0.4, 3, size * 0.4), at * CFrame.new(0, 0.6, 0), Kit.CREAM)
	Kit.part(model, "Rim", "Upright", Vector3.new(size, 0.7, size), at * CFrame.new(0, 1.7, 0), GOLD, SOLID)
	local cap = Kit.part(model, "Cap", "Upright", Vector3.new(size * 0.9, 0.9, size * 0.9), at * CFrame.new(0, 2, 0), color, SOLID)
	for index = 1, 4 do
		local dot = at * CFrame.Angles(0, math.rad(index * 90 + 30), 0) * CFrame.new(0, 2.42, -size * 0.28)
		Kit.part(model, `Dot_0{index}`, "Upright", Vector3.new(size * 0.16, 0.12, size * 0.16), dot, Kit.CREAM)
	end
	target(cap, context.origin + to)
	model:SetAttribute("Arc", arc)
	CollectionService:AddTag(model, "LaunchFlower")
	Kit.setPivot(model, cap, at)
	return model
end

function Big.lilyPad(context: Context, parent: Instance, id: string, from: Vector3, to: Vector3, arc: number, size: number): Model
	local model = Kit.model(parent, id)
	local at = Kit.at(context.origin + from, yawTo(from, to))
	Kit.part(model, "Rim", "Upright", Vector3.new(size, 0.4, size), at * CFrame.new(0, 0.1, 0), GOLD, SOLID)
	local pad = Kit.part(model, "Pad", "Upright", Vector3.new(size * 0.9, 0.5, size * 0.9), at * CFrame.new(0, 0.2, 0), rgb(120, 220, 160), SOLID)
	target(pad, context.origin + to)
	model:SetAttribute("Arc", arc)
	CollectionService:AddTag(model, "LaunchFlower")
	Kit.setPivot(model, pad, at)
	return model
end

function Big.puffCannon(context: Context, parent: Instance, id: string, from: Vector3, to: Vector3, arc: number, size: number, color: Color3): Model
	local model = Kit.model(parent, id)
	local at = Kit.at(context.origin + from, yawTo(from, to))
	local pad = Kit.part(model, "Pad", "Upright", Vector3.new(size, 1, size), at * CFrame.new(0, 0.3, 0), GOLD, SOLID)
	local tube = at * CFrame.new(0, 3.4, 5.4) * CFrame.Angles(math.rad(35), 0, 0)
	Kit.part(model, "Tube", "Front", Vector3.new(6, 6, 8), tube, color)
	Kit.part(model, "Mouth", "Front", Vector3.new(7, 7, 1.4), tube * CFrame.new(0, 0, -4), WHITE)
	Kit.part(model, "Hole", "Front", Vector3.new(4.6, 4.6, 0.3), tube * CFrame.new(0, 0, -4.7), INK)
	target(pad, context.origin + to)
	model:SetAttribute("Arc", arc)
	CollectionService:AddTag(model, "LaunchFlower")
	Kit.setPivot(model, pad, at)
	return model
end

-- Ring on the ground, a rising bubble, and at the top a plank to where the way goes on.
function Big.bubbleLift(context: Context, parent: Instance, id: string, from: Vector3, to: Vector3, deck: boolean, secret: string?): Model
	local model = Kit.model(parent, id)
	local at = Kit.at(context.origin + from, yawTo(from, to))
	local height = to.Y - from.Y
	Kit.part(model, "Rim", "Upright", Vector3.new(8, 0.8, 8), at * CFrame.new(0, 0.1, 0), GOLD)
	local base = Kit.part(model, "Base", "Upright", Vector3.new(7, 0.9, 7), at * CFrame.new(0, 0.15, 0), rgb(150, 220, 250), SOLID)
	Kit.part(model, "Column", "Upright", Vector3.new(6.4, height, 6.4), at * CFrame.new(0, height / 2, 0), rgb(190, 240, 255), {
		material = Enum.Material.Glass,
		transparency = 0.86,
	})
	Kit.part(model, "Bubble", "Ball", Vector3.one * 6, at * CFrame.new(0, math.min(height * 0.55, 20), 0), rgb(206, 240, 255), GLASS)
	if deck then
		local length = Vector2.new(to.X - from.X, to.Z - from.Z).Magnitude - 3.6
		local plank = at * CFrame.new(0, height - 0.5, -3.6 - length / 2)
		local floor = Kit.part(model, "Deck", "Block", Vector3.new(6, 1, length), plank, Kit.CREAM, SOLID)
		floor.CastShadow = false
	end
	model:SetAttribute("Height", height)
	model:SetAttribute("Speed", math.clamp(height / 3, 10, 20))
	-- Next to a deck a few steps are enough, out of a shaft it has to be the ground beside it.
	local exit = Instance.new("Attachment")
	exit.Name = "LiftExit"
	exit.Parent = base
	exit.WorldPosition = if deck then (at * CFrame.new(0, height, -8)).Position else context.origin + to
	if secret then
		model:SetAttribute("SpotId", secret)
		Kit.hiddenMark(model, secret)
	end
	CollectionService:AddTag(model, "BubbleLift")
	Kit.setPivot(model, base, at)
	return model
end

-- A trough of straight pieces along a soft curve. With two lanes a low ridge runs down the middle.
function Big.slide(context: Context, parent: Instance, id: string, points: { Vector3 }, width: number, lanes: number, color: Color3): Model
	local model = Kit.model(parent, id)
	local track = Big.curve(toWorld(context, points), 7)
	local total = width * lanes
	local floors = Big.strip(model, "Floor", track, Vector2.new(total, 1), color, SOLID)
	local rim = Kit.mix(color, WHITE, 0.55)
	Big.strip(model, "RimLeft", track, Vector2.new(1, 2.6), rim, SOLID, -(total / 2 + 0.3), 0.8)
	Big.strip(model, "RimRight", track, Vector2.new(1, 2.6), rim, SOLID, total / 2 + 0.3, 0.8)
	if lanes == 2 then
		Big.strip(model, "Ridge", track, Vector2.new(0.8, 1.6), rim, SOLID, 0, 0.4)
	end
	model:SetAttribute("MaxSpeed", 42)
	CollectionService:AddTag(model, "Slide")
	Kit.setPivot(model, floors[1], floors[1].CFrame)
	return model
end

-- `start` = where the player steps on, on the ground.
function Big.zip(context: Context, parent: Instance, id: string, start: Vector3, points: { Vector3 }): Model
	local model = Kit.model(parent, id)
	local rope = Big.curve(toWorld(context, points), 16)
	local parts = Big.strip(model, "Rope", rope, Vector2.new(0.5, 0.5), Kit.CREAM)
	-- The pad lies on the ground below the start; the bubble hangs from the rope.
	local pad = Kit.part(model, "Pad", "Upright", Vector3.new(6, 0.5, 6), CFrame.new(context.origin + start), GOLD, SOLID)
	Kit.part(model, "Bubble", "Ball", Vector3.one * 6, CFrame.new(rope[1] - Vector3.new(0, 4, 0)), rgb(206, 240, 255), GLASS)
	for index, point in rope do
		if index > 1 then
			local stop = Instance.new("Attachment")
			stop.Name = string.format("Stop_%02d", index - 1)
			stop.Parent = pad
			stop.WorldPosition = point - Vector3.new(0, 4, 0)
		end
	end
	parts[1].Name = "Rope_01"
	model:SetAttribute("MaxSpeed", 34)
	CollectionService:AddTag(model, "ZipLine")
	Kit.setPivot(model, pad, pad.CFrame)
	return model
end

function Big.gliderFlower(context: Context, parent: Instance, id: string, at: Vector3): Model
	local model = Kit.model(parent, id)
	local frame = CFrame.new(context.origin + at)
	local pad = Kit.part(model, "Pad", "Upright", Vector3.new(5, 0.6, 5), frame * CFrame.new(0, 0.1, 0), GOLD, SOLID)
	Kit.part(model, "Stem", "Upright", Vector3.new(0.6, 9, 0.6), frame * CFrame.new(0, 4.5, 0), rgb(78, 184, 170))
	Kit.part(model, "Fluff", "Ball", Vector3.one * 5.5, frame * CFrame.new(0, 9.5, 0), WHITE, { transparency = 0.15 })
	model:SetAttribute("Seconds", 10)
	CollectionService:AddTag(model, "Glider")
	Kit.setPivot(model, pad, frame)
	return model
end

-- Bridges and decks ------------------------------------------------------------

-- Walkable band along `points` (heights of the surface) with a rail on both sides.
function Big.bridge(context: Context, parent: Instance, name: string, points: { Vector3 }, width: number, color: Color3, rail: Color3): Model
	local model = Kit.model(parent, name)
	local line = toWorld(context, points)
	local floors = Big.strip(model, "Plank", line, Vector2.new(width, 1), color, SOLID, 0, -0.5)
	for _, floor in floors do
		Kit.markGround(context, floor)
	end
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		Big.strip(model, "Rail" .. suffix, line, Vector2.new(0.6, 0.6), rail, SOLID, side * (width / 2 - 0.3), 2.6)
		for index = 1, #line, 2 do
			local ahead = line[index + 1] or line[index] * 2 - line[index - 1]
			local flat = Vector3.new(ahead.X, line[index].Y, ahead.Z)
			local post = CFrame.lookAt(line[index], flat) * CFrame.new(side * (width / 2 - 0.3), 1.2, 0)
			Kit.part(model, string.format("Post%s_%02d", suffix, index), "Upright", Vector3.new(0.7, 3.4, 0.7), post, rail)
		end
	end
	Kit.setPivot(model, floors[1], CFrame.new(line[1]))
	return model
end

-- Points of an arch between two places, `rise` studs higher in the middle than the straight line (negative = it sags).
function Big.arch(from: Vector3, to: Vector3, rise: number, pieces: number): { Vector3 }
	local points = {}
	for index = 0, pieces do
		local t = index / pieces
		table.insert(points, from:Lerp(to, t) + Vector3.new(0, math.sin(t * math.pi) * rise, 0))
	end
	return points
end

-- Round platform on a trunk that reaches the ground, `top` = height of the surface.
function Big.treeDeck(context: Context, parent: Instance, name: string, at: Vector3, diameter: number, palette: Kit.Palette): Model
	local model = Kit.model(parent, name)
	local ground: Vector3 = Kit.ground(context, at.X, at.Z)
	local surface = CFrame.new(context.origin + at)
	local height = surface.Position.Y - ground.Y
	local floor = Kit.part(model, "Floor", "Upright", Vector3.new(diameter, 1.4, diameter), surface * CFrame.new(0, -0.7, 0), Kit.CREAM, SOLID)
	Kit.part(model, "Collar", "Upright", Vector3.new(diameter * 0.55, 3, diameter * 0.55), surface * CFrame.new(0, -2.6, 0), palette.trunk)
	Kit.part(model, "Trunk", "Upright", Vector3.new(4.4, height + 2, 4.4), surface * CFrame.new(0, -height / 2 - 1, 0), palette.trunk, SOLID)
	-- Two crowns below the edge: from the ground it is a tree with a hat, not a table.
	for index, side in { -1, 1 } do
		local ball = surface * CFrame.new(side * diameter * 0.42, -5.5 - index, diameter * 0.2 * side)
		Kit.part(model, `Crown_0{index}`, "Ball", Vector3.one * diameter * 0.72, ball, if index == 1 then palette.crown else palette.crownDark)
	end
	Kit.markGround(context, floor)
	Kit.setPivot(model, floor, surface)
	return model
end

-- A pink bowl on top of the great crown with a firm floor. From below it is one more puff of the tree.
function Big.crownNest(context: Context, parent: Instance, at: Vector3, diameter: number, crown: Color3, rim: Color3): Model
	local model = Kit.model(parent, "CrownNest")
	local surface = CFrame.new(context.origin + at)
	local floor = Kit.part(model, "Floor", "Upright", Vector3.new(diameter, 1.6, diameter), surface * CFrame.new(0, -0.8, 0), rgb(255, 206, 214), SOLID)
	local bowl = Vector3.new(diameter / 2, 13, diameter / 2)
	Kit.carved(model, "Bowl", "HalfBall", bowl, surface * CFrame.new(0, -0.8, 0) * CFrame.Angles(math.pi, 0, 0), crown)
	-- Fluff around the edge, so that nobody sees a flat floor up there.
	for index = 1, 11 do
		local size = 9 + index * 4 % 5
		local place = CFrame.Angles(0, index / 11 * 2 * math.pi, 0) * CFrame.new(0, 0.6 - size / 2 + index % 3 * 0.5, -diameter / 2 + 0.6)
		local color = if index % 3 == 0 then Kit.mix(crown, WHITE, 0.25) else crown
		Kit.part(model, string.format("Fluff_%02d", index), "Ball", Vector3.one * size, surface * place, color)
	end
	local ring = Kit.ring(diameter - 1, diameter - 4, 1.4, nil, nil, true)
	Kit.carved(model, "Rim", ring, Vector3.one, surface * CFrame.new(0, 0.3, 0), rim)
	Kit.markGround(context, floor)
	Kit.setPivot(model, floor, surface)
	return model
end

function Big.dreamBubbles(context: Context, model: Model, list: { { at: Vector3, diameter: number } }, color: Color3)
	for index, item in list do
		local part = Kit.part(model, `DreamBubble_0{index}`, "Ball", Vector3.one * item.diameter, CFrame.new(context.origin + item.at), color, {
			material = Enum.Material.Glass,
			transparency = 0.35,
		})
		part.CastShadow = false
		CollectionService:AddTag(part, "SP_LandmarkMove")
	end
end

-- Landmarks of the quarters ----------------------------------------------------

export type MushroomSpec = { cap: number, height: number, dome: number, capColor: Color3, stemColor: Color3, dots: number?, solid: boolean?, stem: number? }

-- `height` = top of the hat above the ground, `dome` = how high the hat bulges.
function Big.giantMushroom(parent: Instance, name: string, at: CFrame, spec: MushroomSpec): Model
	local model = Kit.model(parent, name)
	local stem = spec.stem or spec.cap * 0.26
	local base = spec.height - spec.dome
	local trunk = Kit.part(model, "Stem", "Upright", Vector3.new(stem, base + 2, stem), at * CFrame.new(0, base / 2 - 0.8, 0), spec.stemColor, SOLID)
	Kit.part(model, "Foot", "Egg", Vector3.new(stem * 1.7, stem * 0.9, stem * 1.7), at, spec.stemColor)
	local radii = Vector3.new(spec.cap / 2, spec.dome, spec.cap / 2)
	Kit.carved(model, "Cap", "SolidDome", radii, at * CFrame.new(0, base, 0), spec.capColor, { collide = spec.solid == true })
	local gills = Vector3.new(spec.cap * 0.94, spec.dome * 0.5, spec.cap * 0.94)
	Kit.part(model, "Gills", "Egg", gills, at * CFrame.new(0, base, 0), Kit.mix(spec.stemColor, spec.capColor, 0.3))
	for index = 1, spec.dots or 6 do
		local angle = index * 2.4
		local reach = 0.25 + 0.5 * ((index * 0.37) % 1)
		local direction = Vector3.new(math.sin(angle) * reach, math.sqrt(1 - reach * reach), math.cos(angle) * reach) * radii
		local spot = Kit.onEgg(Vector3.new(0, base, 0), radii, direction)
		local size = spec.cap * (0.1 + 0.05 * (index % 3))
		Kit.part(model, `Dot_0{index}`, "Egg", Vector3.new(size, spec.cap * 0.025, size), at * spot, Kit.CREAM)
	end
	Kit.setPivot(model, trunk, at)
	return model
end

-- Hub, petals like a flower, slim tower. `height` = centre of the wheel.
function Big.pinwheel(parent: Instance, name: string, at: CFrame, wheel: number, height: number, petals: number, colors: { Color3 }, tower: Color3): Model
	local model = Kit.model(parent, name)
	local thick = wheel * 0.09
	local post = Kit.part(model, "Tower", "Upright", Vector3.new(thick * 1.3, height + 2, thick * 1.3), at * CFrame.new(0, height / 2 - 1, 0), tower, SOLID)
	if wheel > 12 then
		Kit.part(model, "TowerFoot", "Egg", Vector3.new(wheel * 0.36, height * 0.5, wheel * 0.36), at, tower)
	end
	local hub = at * CFrame.new(0, height, -thick * 1.3)
	local rotor = Kit.model(model, "Rotor")
	for index = 1, petals do
		local petal = hub * CFrame.Angles(0, 0, index / petals * 2 * math.pi) * CFrame.new(0, wheel * 0.28, 0) * CFrame.Angles(0, math.rad(24), 0)
		Kit.part(rotor, `Petal_0{index}`, "Egg", Vector3.new(wheel * 0.26, wheel * 0.46, wheel * 0.07), petal, colors[index % #colors + 1])
	end
	local center = Kit.part(rotor, "Hub", "Egg", Vector3.new(wheel * 0.18, wheel * 0.18, wheel * 0.16), hub, Kit.CREAM)
	Kit.setPivot(rotor, center, hub)
	move(rotor, { Motion = "spin", Axis = "Z", Speed = if wheel > 12 then 24 else 70 + wheel * 6, Range = wheel * 20 + 40 })
	Kit.setPivot(model, post, at)
	return model
end

-- Round wall of upright blocks with an open sector in front (-Z), so that players can walk in.
function Big.roundWall(model: Model, at: CFrame, radius: number, thickness: number, height: number, sides: number, door: number, color: Color3)
	local width = 2 * (radius + thickness / 2) * math.tan(math.pi / sides) + 0.1
	for index = 0, sides - 1 do
		local degrees = index / sides * 360
		local fromFront = math.min(degrees, 360 - degrees)
		if fromFront * 2 >= door then
			local frame = at * CFrame.Angles(0, math.rad(degrees), 0) * CFrame.new(0, height / 2, -radius)
			Kit.part(model, string.format("Wall_%02d", index), "Block", Vector3.new(width, height, thickness), frame, color, SOLID)
		end
	end
end

-- Hollow tower. Inside a bubble rises to the balcony at `deck` studs, the shell on top is the roof.
function Big.lighthouse(context: Context, parent: Instance, at: CFrame, deck: number, wall: Color3, roof: Color3): Model
	local model = Kit.model(parent, "ShellLighthouse")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	local foot = Kit.part(model, "Foot", "Upright", Vector3.new(18, 1.4, 18), at * CFrame.new(0, -0.4, 0), Kit.mix(wall, INK, 0.15), SOLID)
	Kit.markGround(context, foot)
	Big.roundWall(model, at, 6.2, 1.6, deck - 1, 12, 61, wall)
	for index = 1, 12 do -- the balcony leaves a hole for the bubble
		local frame = at * CFrame.Angles(0, math.rad(index * 30), 0) * CFrame.new(0, deck - 0.6, -7.6)
		Kit.part(model, string.format("Balcony_%02d", index), "Block", Vector3.new(6, 1.2, 6.4), frame, Kit.CREAM, SOLID)
	end
	for index = 1, 4 do
		local post = at * CFrame.Angles(0, math.rad(index * 90 + 45), 0) * CFrame.new(0, deck + 3.5, -5.6)
		Kit.part(model, `RoofPost_0{index}`, "Upright", Vector3.new(1, 8, 1), post, wall, SOLID)
	end
	Kit.carved(model, "Roof", "HalfBall", Vector3.new(7.6, 7, 7.6), at * CFrame.new(0, deck + 7, 0), roof)
	local lamp = at * CFrame.new(0, deck + 7, 0)
	Kit.part(model, "Lamp", "Ball", Vector3.one * 3.4, lamp, rgb(255, 240, 200))
	-- Two soft beams that sweep over the lake.
	local beams = Kit.model(model, "Beams")
	local first: Part? = nil
	for _, side in { -1, 1 } do
		local beam = Kit.part(beams, if side < 0 then "BeamA" else "BeamB", "Egg", Vector3.new(6, 5, 52), lamp * CFrame.new(0, 0, side * 28), rgb(255, 244, 206), {
			material = Enum.Material.Neon, transparency = 0.84,
		})
		beam.CastShadow = false
		first = first or beam
	end
	Kit.setPivot(beams, first :: Part, lamp)
	move(beams, { Motion = "spin", Axis = "Y", Speed = 26, Range = 420 })
	Kit.setPivot(model, foot, at)
	return model
end

-- A giant tree stump to walk into, green roof.
function Big.stump(context: Context, parent: Instance, at: CFrame, diameter: number, height: number, bark: Color3, roof: Color3): Model
	local model = Kit.model(parent, "HollowStump")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	local floor = Kit.part(model, "Floor", "Upright", Vector3.new(diameter, 1.4, diameter), at * CFrame.new(0, -0.5, 0), Kit.mix(bark, WHITE, 0.4), SOLID)
	Kit.markGround(context, floor)
	Big.roundWall(model, at, diameter / 2 - 1.2, 2.4, height, 14, 60, bark)
	local lid = Kit.part(model, "Lid", "Upright", Vector3.new(diameter + 1.5, 2, diameter + 1.5), at * CFrame.new(0, height, 0), roof, SOLID)
	Kit.markGround(context, lid)
	for index = 1, 6 do
		local turn = CFrame.Angles(0, math.rad(index * 60 + 30), 0) * CFrame.new(0, 0.5, -diameter * 0.56)
		local root = at * turn * CFrame.Angles(math.rad(-22), 0, 0)
		Kit.part(model, `Root_0{index}`, "Egg", Vector3.new(6, 5, 13), root, bark)
	end
	Kit.part(model, "Lintel", "Block", Vector3.new(14, 7, 2.4), at * CFrame.new(0, height - 3.5, -diameter / 2 + 1.4), bark)
	Kit.setPivot(model, floor, at)
	return model
end

function Big.podHouse(parent: Instance, name: string, at: CFrame, diameter: number, height: number, wall: Color3, roof: Color3): Model
	local model = Kit.model(parent, name)
	local body = Kit.part(model, "Body", "Egg", Vector3.new(diameter, height * 1.5, diameter), at * CFrame.new(0, height * 0.18, 0), wall)
	Kit.part(model, "Solid", "Upright", Vector3.new(diameter * 0.86, height * 0.7, diameter * 0.86), at * CFrame.new(0, height * 0.35, 0), wall, HIDDEN)
	Kit.carved(model, "Roof", "HalfBall", Vector3.new(diameter * 0.6, height * 0.5, diameter * 0.6), at * CFrame.new(0, height * 0.55, 0), roof)
	Kit.part(model, "Door", "Front", Vector3.new(4, 5.6, 0.8), at * CFrame.new(0, 2.4, -diameter * 0.49), INK)
	for _, side in { -1, 1 } do
		local window = at * CFrame.Angles(0, math.rad(42 * side), 0) * CFrame.new(0, 4.2, -diameter * 0.485)
		local glass = Kit.part(model, if side < 0 then "WindowRight" else "WindowLeft", "Front", Vector3.new(2.4, 2.4, 0.8), window, rgb(255, 226, 200))
		Kit.glowsAtNight(glass, rgb(255, 170, 120))
	end
	Kit.setPivot(model, body, at)
	return model
end

function Big.bubbleClock(parent: Instance, at: CFrame, height: number, face: number, body: Color3, accent: Color3): Model
	local model = Kit.model(parent, "BubbleClock")
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	local center = at * CFrame.new(0, height - face / 2 - 1, 0)
	local post = Kit.part(model, "Post", "Upright", Vector3.new(3, height - face, 3), at * CFrame.new(0, (height - face) / 2, 0), body, SOLID)
	Kit.part(model, "Foot", "Egg", Vector3.new(7, 4, 7), at, accent)
	Kit.part(model, "Case", "Front", Vector3.new(face, face, 2.6), center, accent)
	Kit.part(model, "Face", "Front", Vector3.new(face * 0.84, face * 0.84, 0.4), center * CFrame.new(0, 0, -1.4), Kit.CREAM)
	for index = 1, 12 do
		local mark = center * CFrame.Angles(0, 0, math.rad(index * 30)) * CFrame.new(0, face * 0.35, -1.65)
		Kit.part(model, string.format("Mark_%02d", index), "Block", Vector3.new(0.4, 0.9, 0.12), mark, INK)
	end
	local hand = Kit.part(model, "Hand", "Block", Vector3.new(0.6, face * 0.32, 0.2), center * CFrame.new(0, face * 0.14, -1.75), Kit.INK)
	hand.PivotOffset = CFrame.new(0, -face * 0.14, 0)
	move(hand, { Motion = "spin", Axis = "Z", Speed = -20 })
	local bubble = Kit.part(model, "TopBubble", "Ball", Vector3.one * 3, at * CFrame.new(0, height + 0.6, 0), rgb(206, 240, 255), GLASS)
	move(bubble, { Motion = "bob", Amount = 0.7, Seconds = 3.2 })
	Kit.setPivot(model, post, at)
	return model
end

-- Little shop that only buys: a robot under a parasol behind a golden scale.
function Big.pipBot(context: Context, parent: Instance, name: string, at: CFrame, accent: Color3): Model
	local model = Kit.model(parent, name)
	model:SetAttribute("KioskKind", "bot")
	local floor = Kit.part(model, "Floor", "Upright", Vector3.new(9, 1, 9), at * CFrame.new(0, -0.1, 0), INK, SOLID)
	Kit.markGround(context, floor)
	Kit.pip(model, at * CFrame.new(0, 0.4, 0.6))
	Kit.part(model, "Pole", "Upright", Vector3.new(0.6, 10, 0.6), at * CFrame.new(0, 5, 2.8), Kit.CREAM)
	Kit.carved(model, "Parasol", "HalfBall", Vector3.new(4.6, 2.6, 4.6), at * CFrame.new(0, 9, 1.2), accent)
	Kit.part(model, "Counter", "Block", Vector3.new(5, 2.4, 1.6), at * CFrame.new(0, 1.4, -2.6), Kit.CREAM, SOLID)
	Kit.part(model, "Scale", "Upright", Vector3.new(2.2, 0.5, 2.2), at * CFrame.new(0, 2.9, -2.6), GOLD)
	Kit.prompt(Kit.carrier(model, "SellPrompt", at * CFrame.new(0, 4, -4)), { name = "Sell", action = "Sell", object = "Pip Bot", distance = 12 })
	CollectionService:AddTag(model, "Kiosk")
	Kit.setPivot(model, floor, at)
	return model
end

-- Rings of hedge around a middle, each with one opening. Compass degrees, 0 = north.
export type MazeSpec = { x: number, z: number, height: number, thickness: number, gap: number, rings: { { radius: number, openings: { number } } } }
function Big.maze(context: Context, parent: Instance, spec: MazeSpec, color: Color3, top: Color3)
	local folder = Kit.folder(parent, "Maze")
	for ringIndex, ring in spec.rings do
		local sides = math.round(2 * math.pi * ring.radius / 5)
		for index = 0, sides - 1 do
			local compass = index / sides * 360
			local open = false
			for _, opening in ring.openings do
				local away = math.abs((compass - opening + 180) % 360 - 180)
				open = open or math.rad(away) * ring.radius < 4.6
			end
			if not open then
				local angle = math.rad(compass)
				local x, z = spec.x + math.sin(angle) * ring.radius, spec.z - math.cos(angle) * ring.radius
				local ground: Vector3 = Kit.ground(context, x, z)
				local frame = CFrame.new(ground) * CFrame.Angles(0, -angle, 0)
				local name = string.format("Hedge_%d_%02d", ringIndex, index)
				local size = Vector3.new(2 * math.pi * ring.radius / sides + 1, spec.height + 1, spec.thickness)
				Kit.part(folder, name, "Block", size, frame * CFrame.new(0, spec.height / 2 - 0.5, 0), color, SOLID)
				Kit.part(folder, name .. "_Top", "Egg", Vector3.new(size.X * 1.1, 2, spec.thickness * 1.3), frame * CFrame.new(0, spec.height, 0), top)
			end
		end
		Kit.breathe(context, sides * 3)
	end
end

-- Trees ------------------------------------------------------------------------

export type Trees = {
	template: string,
	spacing: number,
	scaleMin: number,
	scaleMax: number,
	palettes: { Kit.Palette },
	inside: (x: number, z: number) -> boolean,
}

-- Fills an area with trees on a shaken grid. `rules` keep paths, spots and buildings free.
function Big.grove(context: Context, parent: Instance, name: string, area: { x1: number, x2: number, z1: number, z2: number }, trees: Trees, rules: Kit.Rules, rng: Random): number
	local count = 0
	for row = 0, (area.z2 - area.z1) // trees.spacing do
		for column = 0, (area.x2 - area.x1) // trees.spacing do
			local shift = (row % 2) * 0.5
			local x = area.x1 + (column + shift + rng:NextNumber(-0.3, 0.3)) * trees.spacing
			local z = area.z1 + (row + rng:NextNumber(-0.3, 0.3)) * trees.spacing
			local scale = rng:NextNumber(trees.scaleMin, trees.scaleMax)
			if trees.inside(x, z) and Kit.isFree(rules, x, z, 3) then
				count += 1
				local frame = Kit.propFrame(context, trees.template, x, z, scale, rng:NextNumber(0, 6), rng)
				local palette = Kit.shade(trees.palettes[rng:NextInteger(1, #trees.palettes)], rng)
				Kit.prop(context, parent, trees.template, string.format("%s_%03d", name, count), frame, scale, palette)
				Kit.occupy(rules, x, z, Kit.footprint(trees.template, scale))
			end
		end
	end
	return count
end

-- Trees along all sides of one border kind. `out` = distance from the line, negative = inside.
function Big.rimTrees(context: Context, parent: Instance, border: { Kit.BorderPoint }, kind: string, spacing: number, out: number, trees: Trees, rules: Kit.Rules, rng: Random)
	local count = 0
	for index, point in border do
		if point.kind ~= kind then
			continue
		end
		local after = border[index % #border + 1]
		local from, to = Vector2.new(point.x, point.z), Vector2.new(after.x, after.z)
		local along = (to - from).Unit
		local outward = Vector2.new(along.Y, -along.X)
		local middle = (from + to) / 2 + outward
		if Kit.borderDistance(border, middle.X, middle.Y) < 0 then
			outward = -outward
		end
		local steps = math.max(math.round((to - from).Magnitude / spacing), 1)
		for step = 0, steps - 1 do
			local place = from:Lerp(to, (step + 0.5 + rng:NextNumber(-0.3, 0.3)) / steps) + outward * (out + rng:NextNumber(-4, 4))
			local scale = rng:NextNumber(trees.scaleMin, trees.scaleMax)
			if trees.inside(place.X, place.Y) and Kit.isFree(rules, place.X, place.Y, 3) then
				count += 1
				local frame = Kit.propFrame(context, trees.template, place.X, place.Y, scale, rng:NextNumber(0, 6), rng)
				local palette = Kit.shade(trees.palettes[(index + step) % #trees.palettes + 1], rng)
				Kit.prop(context, parent, trees.template, string.format("Rim_%s_%d_%03d", string.sub(trees.template, 3), math.round(out), count), frame, scale, palette, out > 0)
				Kit.occupy(rules, place.X, place.Y, Kit.footprint(trees.template, scale))
			end
		end
	end
end

Big.yawTo = yawTo

return table.freeze(Big)
