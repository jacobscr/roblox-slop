--!strict
-- The camera while the player sits in a rocket: chase view, a look from above for landing, a calm view from the side
-- for catching. It only reads FlightController and never touches the ship. On foot nothing runs here.
-- With less motion (settings.calm): stiffer, no wider view on boost, no shake.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Flight = require(Shared.Config.Flight)
local FlightSim = require(Shared.Logic.FlightSim)

local EntryFxController = require(script.Parent.EntryFxController)
local FlightController = require(script.Parent.FlightController)
local Motion = require(script.Parent.Parent.Util.Motion)

local STEP = "StarPalsFlightCamera"
local JUMP = 500 -- studs between two frames: the server moved the ship, the camera goes along at once
local SHAKE = 0.35 -- studs
local WALK_BACK, WALK_UP = 12, 5 -- behind the pal after getting out

local localPlayer = Players.LocalPlayer :: Player

local FlightCameraController = {}

local started = false
local bound = false
local turn = CFrame.new() -- smoothed direction
local offset = Vector3.zero -- smoothed camera place relative to the ship
local lastPosition = Vector3.zero
local lead = Vector3.zero
local fov = Flight.camera.fov
local fresh = true -- the first frame does not ease
local clock = 0
local side = 1 -- catching: which side the camera stands on

-- Keeps the camera out of hills. The ship, pals and effects do not count.
local function clearDistance(from: Vector3, to: Vector3): Vector3
	local way = to - from
	if way.Magnitude < 0.1 then
		return to
	end
	local params = RaycastParams.new()
	local ignored: { Instance } = {}
	local folder = Workspace:FindFirstChild(Flight.folder)
	if folder then
		table.insert(ignored, folder)
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignored, player.Character)
		end
	end
	params.FilterDescendantsInstances = ignored
	params.RespectCanCollide = true
	params.IgnoreWater = true
	local hit = Workspace:Raycast(from, way, params)
	if hit == nil then
		return to
	end
	return from + way.Unit * math.max(2, hit.Distance - Flight.camera.margin)
end

local function flatTurn(look: CFrame): CFrame
	local _, yaw = look:ToOrientation()
	return CFrame.fromOrientation(0, yaw, 0)
end

local function onStep(deltaTime: number)
	local camera = Workspace.CurrentCamera
	local hull = FlightController.getHull()
	local aim = FlightController.getAim()
	if camera == nil or hull == nil or aim == nil or not hull:IsDescendantOf(Workspace) then
		return
	end
	clock += deltaTime
	local numbers = Flight.camera
	local calm = Motion.isReduced()
	local state = FlightController.getState()
	local position = hull.Position
	if (position - lastPosition).Magnitude > JUMP then
		fresh = true
	end
	lastPosition = position

	-- Where the camera wants to be, relative to the ship, and what it looks at.
	local wantedTurn = aim
	local place: Vector3
	local look: Vector3
	if state == "Landing" or state == "Landed" then
		wantedTurn = flatTurn(aim)
		place = Vector3.new(0, numbers.landUp, numbers.landBack)
		look = Vector3.zero
	elseif state == "Catching" then
		wantedTurn = flatTurn(aim)
		place = Vector3.new(numbers.catchSide * side, 6, numbers.catchBack)
		look = Vector3.new(0, 0, -(hull.Size.Z / 2 + Flight.catching.ahead) * 0.8)
	else
		local back = if FlightController.getSite() then numbers.siteBack else numbers.back
		local ship = hull.Parent
		local tier = ship and ship:GetAttribute("Tier")
		local tall = if type(tier) == "number" then numbers.tall[tier] else nil
		place = Vector3.new(0, numbers.up + (if tall then tall.up else 0), back + (if tall then tall.back else 0))
		look = Vector3.new(0, if tall then tall.look else 0, -numbers.ahead)
	end

	local turnRate = if calm then numbers.calmTurn else numbers.followTurn
	if fresh then
		turn = wantedTurn.Rotation
		offset = place
		lead = Vector3.zero
	else
		turn = turn:Lerp(wantedTurn.Rotation, FlightSim.blend(turnRate, deltaTime))
		offset = offset:Lerp(place, FlightSim.blend(numbers.followMove * 0.25, deltaTime))
	end
	local ahead = if calm then Vector3.zero else hull.AssemblyLinearVelocity * numbers.lead
	if ahead.Magnitude > numbers.leadMax then
		ahead = ahead.Unit * numbers.leadMax
	end
	lead = lead:Lerp(ahead, FlightSim.blend(3, deltaTime))

	local from = clearDistance(position, position + turn * offset)
	local target = position + turn * look + lead
	local shake = Vector3.zero
	if not calm then
		local strength = EntryFxController.getShake() * SHAKE
		if strength > 0 then
			-- Slow noise instead of random jumps: a rumble, not a flicker.
			shake = Vector3.new(math.noise(clock * 9, 0.3), math.noise(clock * 9, 7.7), 0) * strength
		end
	end
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = CFrame.lookAt(from, target) * CFrame.new(shake)
	camera.Focus = CFrame.new(position) -- detail and sound follow the ship

	local wantedFov = if state == "Catching" then numbers.catchFov elseif FlightController.isBoosting() and not calm then numbers.fovBoost else numbers.fov
	fov = if fresh then numbers.fov else fov + (wantedFov - fov) * FlightSim.blend(numbers.fovEase, deltaTime)
	camera.FieldOfView = fov
	fresh = false
	EntryFxController.wrap(hull.CFrame)
end

local function begin()
	if bound then
		return
	end
	bound = true
	fresh = true
	RunService:BindToRenderStep(STEP, Enum.RenderPriority.Camera.Value + 1, onStep)
end

-- Back to the normal camera, behind the pal and looking the same way.
local function finish()
	if not bound then
		return
	end
	bound = false
	RunService:UnbindFromRenderStep(STEP)
	local camera = Workspace.CurrentCamera
	if camera == nil then
		return
	end
	camera.FieldOfView = Flight.camera.fov
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		camera.CameraSubject = humanoid
	end
	camera.CameraType = Enum.CameraType.Custom
	if root and root:IsA("BasePart") then
		local head = root.Position + Vector3.new(0, 1.5, 0)
		local look = flatTurn(camera.CFrame)
		camera.CFrame = CFrame.lookAt(head + look * Vector3.new(0, WALK_UP, WALK_BACK), head)
		camera.Focus = CFrame.new(head)
	end
end

function FlightCameraController.start()
	if started then
		return
	end
	started = true
	FlightController.stateChanged:Connect(function(state: FlightController.FlightState)
		if state == "OnFoot" then
			finish()
		elseif FlightController.isActive() then
			if state == "Catching" then
				side = if math.random() < 0.5 then -1 else 1
			end
			begin()
		end
	end)
end

return FlightCameraController
