--!strict
-- When a catch starts, the camera swings gently around the player until the animal stands beside them and not behind
-- their back. Roblox's own camera keeps running: it goes on from wherever the camera looks, so a small turn on top of
-- it is enough and the player can look around the whole time.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local VRService = game:GetService("VRService")

local STEP = "StarPalsCatchCamera"
local BESIDE = math.rad(38) -- wanted angle between the way the camera looks and the way to the animal
local TIME = 0.8
local FIRST_PERSON = 2 -- studs from the head; closer than this nothing hides the animal

local CatchCamera = {}

local function flat(vector: Vector3): Vector3
	return Vector3.new(vector.X, 0, vector.Z)
end

function CatchCamera.stop()
	pcall(RunService.UnbindFromRenderStep, RunService, STEP)
end

function CatchCamera.turnTo(target: Vector3)
	CatchCamera.stop()
	local camera = workspace.CurrentCamera
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if camera == nil or root == nil or not root:IsA("BasePart") or VRService.VREnabled then
		return
	elseif camera.CameraType ~= Enum.CameraType.Custom or (camera.CFrame.Position - camera.Focus.Position).Magnitude < FIRST_PERSON then
		return
	end
	local look, way = flat(camera.CFrame.LookVector), flat(target - root.Position)
	if look.Magnitude < 0.05 or way.Magnitude < 1 then
		return
	end
	local angle = look:Angle(way, Vector3.yAxis) -- positive: the animal is to the left
	if math.abs(angle) >= BESIDE and math.abs(angle) < math.rad(110) then
		return -- it is already in plain view
	end
	local side = if angle < 0 then -1 else 1
	local left = angle - side * BESIDE
	local clock, done = 0, 0
	RunService:BindToRenderStep(STEP, Enum.RenderPriority.Camera.Value + 1, function(deltaTime: number)
		clock += deltaTime
		local part = math.min(1, clock / TIME)
		local now = part * part * (3 - 2 * part)
		-- A player who turns the camera on purpose knows better.
		if camera.CameraType ~= Enum.CameraType.Custom or UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton2) then
			CatchCamera.stop()
			return
		end
		local focus = camera.Focus.Position
		camera.CFrame = CFrame.new(focus) * CFrame.Angles(0, left * (now - done), 0) * CFrame.new(-focus) * camera.CFrame
		done = now
		if part >= 1 then
			CatchCamera.stop()
		end
	end)
end

return CatchCamera
