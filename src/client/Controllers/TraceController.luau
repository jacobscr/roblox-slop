--!strict
-- Shows where the cover moves: small bursts of what grows or lies there, never an animal (docs/KONZEPT.md, section 14).
-- No light, no sign and no marker: one finds a trace by looking. GroundController knows the traces.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Grounds = require(Shared.Config.Grounds)
local Types = require(Shared.Types)

local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local GroundController = require(script.Parent.GroundController)

local VIEW = 140 -- studs; farther away nothing is drawn
local STEP = 0.25
local REST_MIN, REST_MAX = 0.5, 1.9 -- between two bursts: something rummages, then listens
local WANDER = 2.5 -- the burst moves around inside the cover

-- One look per kind of cover: blades and seeds, leaves, drops on the water, dust between stones, spores.
type Look = { size: number, lifetime: number, speed: number, gravity: number, fade: number, glow: number, burst: number, flat: boolean }
local LOOKS: { [string]: Look } = {
	grass = { size = 0.5, lifetime = 0.9, speed = 7, gravity = 9, fade = 0.1, glow = 0, burst = 9, flat = false },
	leaves = { size = 0.7, lifetime = 1.3, speed = 5, gravity = 5, fade = 0.1, glow = 0, burst = 7, flat = false },
	water = { size = 0.45, lifetime = 0.8, speed = 6, gravity = 14, fade = 0.25, glow = 0.1, burst = 10, flat = true },
	stone = { size = 1.3, lifetime = 1.4, speed = 3, gravity = 1, fade = 0.55, glow = 0, burst = 6, flat = false },
	spores = { size = 0.35, lifetime = 2.2, speed = 2.5, gravity = -1.5, fade = 0.15, glow = 0.7, burst = 7, flat = false },
}

type Shown = { part: BasePart, emitter: ParticleEmitter, center: Vector3, burst: number, nextAt: number }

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
	local look = LOOKS[habitat.cover]
	local part = Fx.carrier("Trace")
	part.CFrame = CFrame.new(trace.position + Vector3.new(0, if look.flat then 0.1 else 1, 0))
	local emitter = Fx.emitter("Stir", part, {
		size = look.size, lifetime = look.lifetime, speed = look.speed, gravity = look.gravity, glow = look.glow, fade = look.fade,
	})
	emitter.Color = ColorSequence.new(habitat.color:Lerp(Color3.new(1, 1, 1), 0.25), habitat.color)
	emitter.EmissionDirection = Enum.NormalId.Top
	emitter.SpreadAngle = Vector2.new(50, 50)
	emitter.LightInfluence = if look.glow > 0.5 then 0 else 1 -- dust and leaves are as dark as the night around them
	return { part = part, emitter = emitter, center = part.Position, burst = look.burst, nextAt = 0 }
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
			item.part.Position = item.center + Vector3.new(rng:NextNumber(-WANDER, WANDER), 0, rng:NextNumber(-WANDER, WANDER))
			item.emitter:Emit(if calm then math.ceil(item.burst / 2) else item.burst)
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
