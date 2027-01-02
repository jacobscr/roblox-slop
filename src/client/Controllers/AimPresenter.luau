--!strict
-- While the player draws back a treat: the arc of the throw and a circle on the ground where it will land. The circle
-- closes while the arm goes back and turns gold when letting go throws. Only listens, never decides.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Economy = require(ReplicatedStorage.StarPals.Shared.Config.Economy)

local Kit = require(script.Parent.Parent.UI.Kit)
local Fx = require(script.Parent.Parent.Util.Fx)
local AudioController = require(script.Parent.AudioController)
local CatchController = require(script.Parent.CatchController)
local SpotController = require(script.Parent.SpotController)

local BEADS = 14
local WIDE, CLOSE = 2.6, 1.5 -- radius of the circle in studs
local LIFT = 7 -- how high the arc rises
local ASK_EVERY = 0.1 -- seconds; finding the open place costs raycasts
local FOLLOW = 14
local PALE = Kit.Color.textHi
local READY = Kit.Color.gold

local AimPresenter = {}

local started = false
local beads: { Part } = {}
local arc: Beam? = nil
local handPoint: Attachment? = nil
local landPoint: Attachment? = nil
local connection: RBXScriptConnection? = nil
local goal: Vector3? = nil
local place = Vector3.zero
local askedAt = 0
local time = 0

local function build()
	for index = 1, BEADS do
		beads[index] = Fx.ball("AimBead", 0.2, PALE, Enum.Material.Neon)
	end
	local from, fromPoint = Fx.carrier("AimHand")
	local _, toPoint = Fx.carrier("AimLand")
	local beam = Fx.beam(fromPoint, toPoint)
	beam.Width0, beam.Width1 = 0.08, 0.16
	beam.Segments = 16
	beam.Transparency = NumberSequence.new(0.35)
	beam.Parent = from
	arc, handPoint, landPoint = beam, fromPoint, toPoint
end

local function handPosition(): Vector3?
	local character = (Players.LocalPlayer :: Player).Character
	local part = character and (character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm") or character:FindFirstChild("HumanoidRootPart"))
	return if part and part:IsA("BasePart") then part.Position else nil
end

local function ask()
	local spotId = SpotController.getCurrent()
	local anchor = if spotId then SpotController.getAnchor(spotId) else nil
	goal = if anchor then anchor.Position else nil
end

local function show(on: boolean)
	for _, bead in beads do
		bead.Parent = if on then Fx.folder() else nil
	end
	if arc then
		arc.Enabled = on
	end
end

local function draw()
	local from = handPosition()
	if goal == nil or from == nil or handPoint == nil or landPoint == nil or arc == nil then
		show(false)
		return
	end
	local _, ready = CatchController.isDrawing()
	local color = if ready then READY else PALE
	local share = math.clamp(time / Economy.catch.drawTime, 0, 1)
	local radius = WIDE + (CLOSE - WIDE) * share
	for index, bead in beads do
		local angle = index / BEADS * math.pi * 2 + time * 0.8
		bead.Color = color
		bead.Position = place + Vector3.new(math.cos(angle) * radius, 0.25, math.sin(angle) * radius)
	end
	-- A beam bends along the X axes of its two ends: up and away from the hand, down and on at the landing place.
	local way = (place - from) * Vector3.new(1, 0, 1)
	local ahead = if way.Magnitude > 0.1 then way.Unit else Vector3.zAxis
	local rise = ahead * way.Magnitude / 3 + Vector3.new(0, LIFT, 0)
	local fall = ahead * way.Magnitude / 3 - Vector3.new(0, LIFT, 0)
	local side = ahead:Cross(Vector3.yAxis)
	handPoint.WorldCFrame = CFrame.fromMatrix(from, rise.Unit, side)
	landPoint.WorldCFrame = CFrame.fromMatrix(place, fall.Unit, side)
	arc.CurveSize0, arc.CurveSize1 = rise.Magnitude, fall.Magnitude
	arc.Color = ColorSequence.new(color)
	show(true)
end

local function stop()
	if connection then
		connection:Disconnect()
		connection = nil
	end
	show(false)
end

local function start()
	stop()
	time, askedAt = 0, 0
	ask()
	if goal then
		place = goal
	end
	connection = RunService.PreRender:Connect(function(deltaTime: number)
		time += deltaTime
		if time - askedAt >= ASK_EVERY then
			askedAt = time
			ask()
		end
		if goal then
			place = place:Lerp(goal, 1 - math.exp(-FOLLOW * deltaTime))
		end
		draw()
	end)
	draw()
end

function AimPresenter.start()
	if started then
		return
	end
	started = true
	build()
	CatchController.drawn:Connect(function(event: CatchController.DrawEvent)
		if event == "start" then
			start()
		elseif event == "ready" then
			AudioController.haptic("tick")
		else
			stop()
		end
	end)
end

return AimPresenter
