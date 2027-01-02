--!strict
-- Shows where something rummages in the cover: the plants shake and bits of them fly up, rings run over the water, dust rises
-- between stones. Never an animal (docs/KONZEPT.md, section 14), no light, no sign and no marker: one finds a trace by looking.
-- GroundController knows the traces.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Grounds = require(Shared.Config.Grounds)
local PaintIds = require(Shared.Config.PaintIds)
local Types = require(Shared.Types)

local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local GroundController = require(script.Parent.GroundController)
local GroundCoverController = require(script.Parent.GroundCoverController)

local VIEW = 140 -- studs; farther away nothing is drawn
local STEP = 0.25
local REST_MIN, REST_MAX = 0.7, 1.6 -- between two bursts: something rummages, then listens
local RUSTLE_RADIUS, RUSTLE_SECONDS = 4.5, 0.8
local SECOND = 0.22 -- the burst comes in two thrusts
local WANDER = 2.5 -- the burst moves around inside the cover

-- One look per kind of cover: blades and seeds, leaves, drops on the water, dust between stones, spores.
type Bits = { image: string?, size: number, lifetime: number, speed: number, gravity: number, fade: number, glow: number, burst: number, rate: number?, ring: boolean?, color: Color3? }
local LOOKS: { [string]: { Bits } } = {
	grass = { { image = "SP_Scrap", size = 0.42, lifetime = 1.3, speed = 9, gravity = 9, fade = 0, glow = 0, burst = 8, rate = 2 } },
	leaves = { { image = "SP_Scrap", size = 0.8, lifetime = 1.6, speed = 11, gravity = 10, fade = 0, glow = 0, burst = 10, rate = 2.5, color = Color3.fromRGB(140, 82, 44) } },
	water = {
		{ image = "SP_Ripple", size = 7, lifetime = 1.9, speed = 0.05, gravity = 0, fade = 0.25, glow = 0, burst = 1, rate = 0.7, ring = true, color = Color3.fromRGB(226, 240, 240) },
		{ size = 0.35, lifetime = 0.8, speed = 9, gravity = 20, fade = 0.2, glow = 0.1, burst = 6, color = Color3.fromRGB(214, 236, 240) },
	},
	stone = {
		{ image = "SP_Dust", size = 3.4, lifetime = 1.8, speed = 2.5, gravity = -0.6, fade = 0.35, glow = 0, burst = 3, rate = 1.6, color = Color3.fromRGB(190, 178, 160) },
		{ image = "SP_Scrap", size = 0.45, lifetime = 1, speed = 12, gravity = 26, fade = 0, glow = 0, burst = 5, color = Color3.fromRGB(96, 92, 92) },
	},
	sand = {
		{ image = "SP_Dust", size = 4.2, lifetime = 1.7, speed = 2.2, gravity = -0.4, fade = 0.3, glow = 0, burst = 4, rate = 2, color = Color3.fromRGB(214, 164, 128) },
		{ size = 0.28, lifetime = 0.9, speed = 11, gravity = 24, fade = 0, glow = 0, burst = 16, rate = 3, color = Color3.fromRGB(226, 176, 138) },
	},
	spores = { { size = 0.55, lifetime = 2.4, speed = 5, gravity = -1.5, fade = 0.1, glow = 0.7, burst = 12, rate = 6 } },
}

type Emitter = { emitter: ParticleEmitter, burst: number }
type Shown = { part: BasePart, emitters: { Emitter }, center: Vector3, nextAt: number }

local TraceController = {}

local started = false
local running = false
local shown: { [string]: Shown } = {}
local rng = Random.new()

local function build(trace: Types.Trace): Shown?
	local habitat = Grounds.habitats.byId[trace.habitat]
	if habitat == nil then
		return nil
	end
	local part = Fx.carrier("Trace")
	part.CFrame = CFrame.new(trace.position + Vector3.new(0, if habitat.cover == "water" then 0.15 else 0.8, 0))
	local emitters: { Emitter } = {}
	for index, bits in LOOKS[habitat.cover] do
		local emitter = Fx.emitter("Stir" .. index, part, {
			texture = if bits.image then PaintIds.textures[bits.image] else nil,
			size = bits.size, lifetime = bits.lifetime, speed = bits.speed, gravity = bits.gravity, glow = bits.glow, fade = bits.fade,
		})
		local color = bits.color or habitat.color
		emitter.Color = ColorSequence.new(color:Lerp(Color3.new(1, 1, 1), 0.2), color)
		emitter.Rate = bits.rate or 0 -- a little goes on between the bursts
		emitter.EmissionDirection = Enum.NormalId.Top
		emitter.SpreadAngle = if bits.ring then Vector2.zero else Vector2.new(50, 50)
		emitter.LightInfluence = if bits.glow > 0.5 then 0 else 1 -- dust and leaves are as dark as the night around them
		if bits.ring then
			emitter.Orientation = Enum.ParticleOrientation.VelocityPerpendicular -- lies on the water
			emitter.Drag = 0
			emitter.Size = NumberSequence.new(0.6, bits.size)
		elseif bits.image == "SP_Dust" then
			emitter.Size = NumberSequence.new(bits.size * 0.4, bits.size)
		elseif bits.image then
			emitter.RotSpeed = NumberRange.new(-260, 260)
			emitter.Size = NumberSequence.new(bits.size)
			emitter.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.8, 0), NumberSequenceKeypoint.new(1, 1) })
		end
		table.insert(emitters, { emitter = emitter, burst = bits.burst })
	end
	return { part = part, emitters = emitters, center = part.Position, nextAt = 0 }
end

-- Two short thrusts, a little apart.
local function stir(item: Shown, calm: boolean)
	item.part.Position = item.center + Vector3.new(rng:NextNumber(-WANDER, WANDER), 0, rng:NextNumber(-WANDER, WANDER))
	GroundCoverController.rustle(item.part.Position, RUSTLE_RADIUS, RUSTLE_SECONDS)
	local function thrust()
		for _, one in item.emitters do
			one.emitter:Emit(if calm then math.ceil(one.burst / 2) else one.burst)
		end
	end
	thrust()
	if not calm then
		task.delay(SECOND, thrust)
	end
end

local function hide(id: string)
	local item = shown[id]
	if item then
		shown[id] = nil
		item.part:Destroy()
	end
end

-- Answers false when there is nothing to follow any more.
local function step(): boolean
	local camera = Workspace.CurrentCamera
	local list = GroundController.getTraces()
	local wanted: { [string]: boolean } = {}
	local now = os.clock()
	local calm = Motion.isReduced()
	for _, trace in list do
		if camera == nil or (trace.position - camera.CFrame.Position).Magnitude > VIEW then
			continue
		end
		wanted[trace.id] = true
		local item = shown[trace.id] or build(trace)
		if item == nil then
			continue
		end
		shown[trace.id] = item
		if now >= item.nextAt then
			item.nextAt = now + rng:NextNumber(REST_MIN, REST_MAX)
			stir(item, calm)
		end
	end
	for id in table.clone(shown) do
		if not wanted[id] then
			hide(id)
		end
	end
	return #list > 0
end

-- A slow loop, only while something moves on this site.
local function run()
	if running then
		return
	end
	running = true
	task.spawn(function()
		while true do
			local good, more = pcall(step)
			if not good then
				warn("[StarPals] TraceController step failed: " .. tostring(more))
				break
			elseif not more then
				break
			end
			task.wait(STEP)
		end
		running = false
	end)
end

function TraceController.start()
	if started then
		return
	end
	started = true
	GroundController.tracesChanged:Connect(run)
	run()
end

return TraceController
