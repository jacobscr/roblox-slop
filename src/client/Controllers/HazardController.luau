--!strict
-- What threatens the player right now, as plain data for UI/DangerHud, and how a storm looks: grains in the wind around
-- the camera and, through LightingController, thick air. The server decides who is hurt (Services/HazardService) and
-- writes player attributes; the time of a storm comes from the shared clock (Config/Hazards.stormAt).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Flight = require(Shared.Config.Flight)
local Hazards = require(Shared.Config.Hazards)

local State = require(script.Parent.Parent.State)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local LightingController = require(script.Parent.LightingController)

export type View = {
	danger: string?, -- "water", "lava", "shelter", the id of a storm or climate
	air: number, -- 1 = full
	exposure: number, -- 0 = none
	health: number, -- 0..1
	strain: number?, -- of the ship, 0 = fine, 1 = gives in; nil = it is made for this place, or nobody flies
	storm: Hazards.StormState?, -- of this site, also when it is calm
	aboard: boolean, -- in the own ship no storm hurts, so nobody is warned of one
}

local ATTRIBUTES = Hazards.attributes
local DEBUG_OFFSET = "SP_DebugTimeOffset" -- Studio only, see ConditionService
local TICK = 0.2
local UPWIND = 26 -- studs from the camera to the plane the grains start from
local BOX = Vector3.new(70, 44, 4)

local localPlayer = Players.LocalPlayer :: Player

local HazardController = {}

HazardController.changed = Signal.new() :: Signal.Signal<View> -- a few times per second while anything is going on

local started = false
local lastPhase = ""
local wasBusy = false
local grains: { part: Part, emitter: ParticleEmitter, id: string }? = nil
local follow: RBXScriptConnection? = nil

local function serverNow(): number
	local offset = Workspace:GetAttribute(DEBUG_OFFSET)
	return Workspace:GetServerTimeNow() + (if type(offset) == "number" then offset else 0)
end

local function number(name: string, default: number): number
	local value = localPlayer:GetAttribute(name)
	return if type(value) == "number" then value else default
end

function HazardController.getView(): View
	local character = localPlayer.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local danger = localPlayer:GetAttribute(ATTRIBUTES.danger)
	local strain = localPlayer:GetAttribute(Flight.strain.attribute)
	return {
		danger = if type(danger) == "string" then danger else nil,
		air = number(ATTRIBUTES.air, 1),
		exposure = number(ATTRIBUTES.exposure, 0),
		health = if humanoid and humanoid.MaxHealth > 0 then math.clamp(humanoid.Health / humanoid.MaxHealth, 0, 1) else 1,
		strain = if type(strain) == "number" then strain else nil,
		storm = if State.isReady() and not State.isInSpace() then Hazards.stormAt(State.getSite(), serverNow()) else nil,
		aboard = localPlayer:GetAttribute("FlightMode") ~= nil,
	}
end

-- Grains in the wind -----------------------------------------------------------------

local function stopGrains()
	if follow then
		follow:Disconnect()
		follow = nil
	end
	local old = grains
	grains = nil
	if old then
		old.emitter.Enabled = false
		task.delay(2, function()
			old.part:Destroy()
		end)
	end
end

local function startGrains(def: Hazards.StormDef)
	stopGrains()
	local part = Fx.carrier("Storm")
	part.Size = BOX
	local speed = def.wind.Magnitude
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = "Grains"
	emitter.Shape = Enum.ParticleEmitterShape.Box
	emitter.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	emitter.EmissionDirection = Enum.NormalId.Front
	emitter.Speed = NumberRange.new(speed * 0.75, speed * 1.25)
	emitter.SpreadAngle = Vector2.new(6, 6)
	emitter.Lifetime = NumberRange.new(2 * UPWIND / speed, 3 * UPWIND / speed)
	emitter.Orientation = Enum.ParticleOrientation.VelocityParallel
	emitter.Size = NumberSequence.new(def.grain.size)
	emitter.Squash = NumberSequence.new(def.grain.stretch - 1)
	emitter.Color = ColorSequence.new(def.color)
	emitter.LightInfluence = 0.6
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.15, 0.35),
		NumberSequenceKeypoint.new(0.8, 0.45),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.Rate = 0
	emitter.Parent = part
	grains = { part = part, emitter = emitter, id = def.id }
	local direction = def.wind.Unit
	follow = RunService.PreRender:Connect(function()
		local camera = Workspace.CurrentCamera
		if camera then
			local from = camera.CFrame.Position - direction * UPWIND
			part.CFrame = CFrame.lookAlong(from, direction)
		end
	end)
end

local function drawStorm(view: View)
	local storm = view.storm
	local def = if storm and storm.phase == "active" then storm.def else nil
	LightingController.setStorm(def)
	if def == nil then
		stopGrains()
		return
	end
	if grains == nil or grains.id ~= def.id then
		startGrains(def)
	end
	if grains then
		-- Nothing blows through a cave.
		local share = if view.danger == "shelter" then 0 elseif Motion.isReduced() then 0.3 else 1
		grains.emitter.Rate = def.grain.rate * share
	end
end

-- Loop -------------------------------------------------------------------------------

local function announce(view: View)
	if view.aboard then
		lastPhase = "" -- who steps out while it is coming is told then
		return
	end
	local storm = view.storm
	local phase = if storm then `{storm.def.id}:{storm.phase}` else ""
	if phase == lastPhase then
		return
	end
	local before = lastPhase
	lastPhase = phase
	if storm == nil then
		return
	elseif storm.phase == "warning" then
		State.showToast("error", "hazard.warning.toast", { name = storm.def.name })
	elseif storm.phase == "calm" and before == `{storm.def.id}:active` then
		State.showToast("success", "hazard.over", { name = storm.def.name })
	end
end

local function step()
	local view = HazardController.getView()
	announce(view)
	drawStorm(view)
	local busy = view.danger ~= nil
		or view.air < 1
		or view.exposure > 0
		or view.health < 1
		or view.strain ~= nil
		or (view.storm ~= nil and view.storm.phase ~= "calm")
	if busy or wasBusy then -- once more at the end, so that the display goes away
		HazardController.changed:Fire(view)
	end
	wasBusy = busy
end

local function tellDeath()
	local cause = localPlayer:GetAttribute(ATTRIBUTES.diedOf)
	if type(cause) ~= "string" then
		return
	end
	local def = Hazards.byId[cause]
	if def then
		State.showToast("error", "hazard.died.weather", { name = def.name })
	else
		State.showToast("error", "hazard.died." .. cause)
	end
end

function HazardController.start()
	if started then
		return
	end
	started = true
	localPlayer:GetAttributeChangedSignal(ATTRIBUTES.diedOf):Connect(tellDeath)
	task.spawn(function()
		while true do
			step()
			task.wait(TICK)
		end
	end)
end

return HazardController
