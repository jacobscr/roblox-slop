--!strict
-- Factory for the small reusable effect instances. Everything lives in one local folder in Workspace,
-- never collides, never casts shadows and never answers raycasts.

local PaintIds = require(game:GetService("ReplicatedStorage").StarPals.Shared.Config.PaintIds)

local Fx = {}

local folder: Folder? = nil

function Fx.folder(): Folder
	local existing = folder
	if existing then
		return existing
	end
	local created = Instance.new("Folder")
	created.Name = "StarPalsClientFx"
	created.Parent = workspace
	folder = created
	return created
end

local function basePart(name: string, size: Vector3, color: Color3, material: Enum.Material): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.Color = color
	part.Material = material
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	return part
end

-- Unparented. Egg-shaped: Size may differ on every axis.
function Fx.egg(name: string, size: Vector3, color: Color3, material: Enum.Material): Part
	local part = basePart(name, size, color, material)
	local mesh = Instance.new("SpecialMesh")
	mesh.MeshType = Enum.MeshType.Sphere
	mesh.Parent = part
	return part
end

-- Unparented true sphere.
function Fx.ball(name: string, diameter: number, color: Color3, material: Enum.Material): Part
	local part = basePart(name, Vector3.one * diameter, color, material)
	part.Shape = Enum.PartType.Ball
	return part
end

-- Invisible carrier for attachments and emitters, already in the folder.
function Fx.carrier(name: string): (Part, Attachment)
	local part = basePart(name, Vector3.one * 0.2, Color3.new(1, 1, 1), Enum.Material.SmoothPlastic)
	part.Transparency = 1
	local attachment = Instance.new("Attachment")
	attachment.Parent = part
	part.Parent = Fx.folder()
	return part, attachment
end

export type EmitterLook = {
	texture: string?, -- nil = Roblox default sparkle
	size: number,
	lifetime: number,
	speed: number,
	gravity: number, -- studs/s², positive = down
	glow: number, -- LightEmission
	fade: number, -- start transparency
}

-- An emitter that only fires through :Emit(n) or a Rate set later.
function Fx.emitter(name: string, parent: Instance, look: EmitterLook): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = name
	if look.texture then
		emitter.Texture = look.texture
	end
	emitter.Rate = 0
	emitter.Lifetime = NumberRange.new(look.lifetime * 0.7, look.lifetime)
	emitter.Speed = NumberRange.new(look.speed * 0.6, look.speed)
	emitter.SpreadAngle = Vector2.new(180, 180)
	emitter.Acceleration = Vector3.new(0, -look.gravity, 0)
	emitter.Drag = 2
	emitter.Rotation = NumberRange.new(0, 360)
	emitter.LightEmission = look.glow
	emitter.LightInfluence = 0
	emitter.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, look.size * 0.5),
		NumberSequenceKeypoint.new(0.2, look.size),
		NumberSequenceKeypoint.new(1, 0),
	})
	emitter.Transparency = NumberSequence.new(look.fade, 1)
	emitter.Parent = parent
	return emitter
end

-- A glowing beam between two attachments, unparented and disabled.
function Fx.beam(from: Attachment, to: Attachment): Beam
	local beam = Instance.new("Beam")
	beam.Attachment0 = from
	beam.Attachment1 = to
	beam.FaceCamera = true
	beam.LightEmission = 1
	beam.LightInfluence = 0
	beam.Segments = 4
	beam.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.15),
		NumberSequenceKeypoint.new(0.6, 0.4),
		NumberSequenceKeypoint.new(1, 0.75),
	})
	beam.Enabled = false
	return beam
end

-- A stream of light: a thin bright core, and around it a wide band whose streaks run towards the target.
function Fx.stream(from: Attachment, to: Attachment): (Beam, Beam)
	local core, band = Fx.beam(from, to), Fx.beam(from, to)
	core.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.1),
		NumberSequenceKeypoint.new(0.75, 0.3),
		NumberSequenceKeypoint.new(1, 1), -- ends softly in the animal instead of being cut off
	})
	band.Segments = 10
	band.Texture = PaintIds.textures.SP_WaterStreaks
	band.TextureMode, band.TextureLength, band.TextureSpeed = Enum.TextureMode.Wrap, 7, 2.4
	band.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.7),
		NumberSequenceKeypoint.new(0.2, 0.25),
		NumberSequenceKeypoint.new(0.85, 0.35),
		NumberSequenceKeypoint.new(1, 1),
	})
	band.Parent = core
	return core, band
end

-- Point on a curve from a to b that rises `lift` studs above the straight line. t 0..1.
function Fx.arc(a: Vector3, b: Vector3, lift: number, t: number): Vector3
	return a:Lerp(b, t) + Vector3.new(0, 4 * lift * t * (1 - t), 0)
end

return table.freeze(Fx)
