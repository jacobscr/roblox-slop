--!strict
-- Shows the lamp (beamer) of every player in the right hand, only on this client. The server writes BeamerLevel.
-- The models come from StarPals.Assets.Held (tools/held.py), grips and poses from Config/Held. A level without its own model
-- shows the best one below it. The arm is bent after the animations of the avatar, so walking still swings the rest of the body.
-- The attachment BeamerTip at the lens is where AlienPresenter starts the light of a catch.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local StarPals = ReplicatedStorage.StarPals
local Held = require(StarPals.Shared.Config.Held)

local Motion = require(script.Parent.Parent.Util.Motion)
local State = require(script.Parent.Parent.State)
local CatchController = require(script.Parent.CatchController)

type Bend = { joint: any, rest: CFrame, work: CFrame }
type Carrier = {
	player: Player,
	connections: { RBXScriptConnection },
	dirty: boolean,
	character: Model?,
	model: Model?,
	id: string?,
	bones: { { bone: Bone, rest: CFrame, open: CFrame } },
	bends: { Bend },
	open: number, -- 0 carried, 1 working
	light: SpotLight?,
}

local TOP_LEVEL = 5
local VIEW_DISTANCE = 140
local OPEN_SPEED = 7
local REBUILD_EVERY = 0.5
-- Upper arm and forearm, added to the animation. Carried: elbow bent, the lamp stands upright beside the hip. Working: arm stretched forward.
local SHOULDER = { rest = CFrame.Angles(math.rad(-8), 0, math.rad(6)), work = CFrame.Angles(math.rad(48), 0, 0) }
local ELBOW = { rest = CFrame.Angles(math.rad(92), 0, 0), work = CFrame.Angles(math.rad(36), 0, 0) }

local HeldGearController = {}

local started = false
local carriers: { [Player]: Carrier } = {}
local localPlayer = Players.LocalPlayer :: Player
local sinceCheck = 0

local function clear(carrier: Carrier)
	if carrier.model then
		carrier.model:Destroy()
	end
	carrier.model, carrier.id, carrier.character, carrier.light = nil, nil, nil, nil
	table.clear(carrier.bones)
	table.clear(carrier.bends)
end

local function templateFor(level: number): Model?
	local assets = StarPals:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("Held")
	if folder == nil then
		return nil
	end
	for tier = math.clamp(level, 0, TOP_LEVEL), 0, -1 do
		local found = folder:FindFirstChild(`beamer_{tier}`)
		if found and found:IsA("Model") then
			return found
		end
	end
	return nil
end

-- R15 avatars have AnimationConstraints today and Motor6Ds in old rigs; both have Transform.
local function jointOf(character: Model, part: string, name: string): any
	local limb = character:FindFirstChild(part)
	local joint = limb and limb:FindFirstChild(name)
	if joint and (joint:IsA("AnimationConstraint") or joint:IsA("Motor6D")) then
		return joint
	end
	return nil
end

-- Blended as turns, not as degrees: half open the blades would tilt in their hinges.
local function turned(degrees: Vector3): CFrame
	return CFrame.Angles(math.rad(degrees.X), math.rad(degrees.Y), math.rad(degrees.Z))
end

local function build(carrier: Carrier, character: Model)
	local template = templateFor(carrier.player:GetAttribute("BeamerLevel") :: number? or 0)
	local hand = character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm")
	local grip = hand and hand:FindFirstChild("RightGripAttachment")
	if template == nil or hand == nil or not hand:IsA("BasePart") or grip == nil or not grip:IsA("Attachment") then
		return
	end
	local held = Held[template.Name]
	local model = template:Clone()
	model.Name = "HeldLamp"
	for _, part in model:GetChildren() do
		if part:IsA("BasePart") then
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1 = hand, part
			weld.C0, weld.C1 = grip.CFrame, part.CFrame:Inverse() -- the template stands with its grip at the origin
			weld.Parent = part
			part.Massless, part.Anchored = true, false
			part.CanCollide, part.CanTouch, part.CanQuery = false, false, false
		end
	end
	if held then
		local tip = Instance.new("Attachment")
		tip.Name = "BeamerTip"
		tip.CFrame = grip.CFrame * CFrame.new(held.tip)
		tip.Parent = hand
		model.Destroying:Once(function()
			tip:Destroy()
		end)
		if carrier.player == localPlayer then
			local light = Instance.new("SpotLight")
			light.Face, light.Angle, light.Range, light.Brightness = Enum.NormalId.Front, 70, 26, 0
			light.Color = Color3.fromRGB(255, 214, 150)
			light.Parent = tip
			carrier.light = light
		end
		for _, bone in model:GetDescendants() do
			if bone:IsA("Bone") and (held.rest[bone.Name] or held.open[bone.Name]) then
				table.insert(carrier.bones, { bone = bone, rest = turned(held.rest[bone.Name] or Vector3.zero), open = turned(held.open[bone.Name] or Vector3.zero) })
			end
		end
	end
	local shoulder = jointOf(character, "RightUpperArm", "RightShoulder")
	local elbow = jointOf(character, "RightLowerArm", "RightElbow")
	if shoulder and elbow then
		table.insert(carrier.bends, { joint = shoulder, rest = SHOULDER.rest, work = SHOULDER.work })
		table.insert(carrier.bends, { joint = elbow, rest = ELBOW.rest, work = ELBOW.work })
	end
	model.Parent = character
	carrier.model, carrier.id, carrier.character = model, template.Name, character
end

-- Both hands belong to the ship or the seat then.
local function mayHold(player: Player, character: Model): boolean
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	return player:GetAttribute("FlightMode") == nil and humanoid ~= nil and humanoid.Health > 0 and humanoid.SeatPart == nil
end

local function check(carrier: Carrier, eye: Vector3)
	local character = carrier.player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local near = root ~= nil and root:IsA("BasePart") and (root.Position - eye).Magnitude < VIEW_DISTANCE
	local wanted = character ~= nil and near and mayHold(carrier.player, character)
	if carrier.model and (not wanted or carrier.dirty or carrier.character ~= character or carrier.model.Parent == nil) then
		clear(carrier)
	end
	if wanted and carrier.model == nil and character then
		carrier.dirty = false
		build(carrier, character)
	end
end

local function isWorking(player: Player): boolean
	if player == localPlayer then
		local phase = CatchController.getPhase()
		return phase == "Greeting" or phase == "Beaming"
	end
	return player:GetAttribute("CatchBeam") == true
end

-- PreSimulation: after the Animator wrote its pose, so the bend adds to it.
local function onStep(deltaTime: number)
	local camera = workspace.CurrentCamera
	if camera == nil then
		return
	end
	sinceCheck += deltaTime
	local due = sinceCheck > REBUILD_EVERY
	if due then
		sinceCheck = 0
	end
	for player, carrier in carriers do
		if due or carrier.dirty then
			check(carrier, camera.CFrame.Position)
		end
		if carrier.model == nil then
			continue
		end
		local target = if isWorking(player) then 1 else 0
		carrier.open = if Motion.isReduced() then target else carrier.open + (target - carrier.open) * (1 - math.exp(-OPEN_SPEED * deltaTime))
		for _, bend in carrier.bends do
			bend.joint.Transform = bend.rest:Lerp(bend.work, carrier.open) * bend.joint.Transform
		end
		for _, one in carrier.bones do -- every frame: the Animator of the character puts all bones back
			one.bone.Transform = one.rest:Lerp(one.open, carrier.open)
		end
		if carrier.light and due then
			carrier.light.Brightness = if State.isNight() then 1.6 else 0
		end
	end
end

local function add(player: Player)
	if carriers[player] then
		return
	end
	local carrier: Carrier = { player = player, connections = {}, dirty = true, bones = {}, bends = {}, open = 0 }
	carriers[player] = carrier
	for _, name in { "BeamerLevel", "FlightMode" } do
		table.insert(carrier.connections, player:GetAttributeChangedSignal(name):Connect(function()
			carrier.dirty = true
		end))
	end
end

local function remove(player: Player)
	local carrier = carriers[player]
	if carrier then
		carriers[player] = nil
		for _, connection in carrier.connections do
			connection:Disconnect()
		end
		clear(carrier)
	end
end

function HeldGearController.start()
	if started then
		return
	end
	started = true
	for _, player in Players:GetPlayers() do
		add(player)
	end
	Players.PlayerAdded:Connect(add)
	Players.PlayerRemoving:Connect(remove)
	RunService.PreSimulation:Connect(onStep)
end

return HeldGearController
