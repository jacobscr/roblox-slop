--!strict
-- Shows the lamp (beamer) of every player in the right hand, only on this client. The server writes BeamerLevel.
-- The models come from StarPals.Assets.Held (tools/held.py), grips and poses from Config/Held. A level without its own model
-- shows the best one below it.
-- The arm that carries has its own calm pose: the walk of the avatar only comes through a little (ANIMATION_SHARE), the swing with the
-- steps is made here, and the wrist stays straight. Adding the pose on top of the walk instead looks broken (Jacob, 01.01.2027).
-- The attachment BeamerTip at the lens is where AlienPresenter starts the light of a catch.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local StarPals = ReplicatedStorage.StarPals
local Held = require(StarPals.Shared.Config.Held)

local Motion = require(script.Parent.Parent.Util.Motion)
local State = require(script.Parent.Parent.State)
local CatchController = require(script.Parent.CatchController)

type Bend = {
	joint: any,
	rest: CFrame,
	work: CFrame,
	sway: CFrame, -- at the far end of a step
	animated: CFrame, -- what the animation last wanted
	written: CFrame?, -- what this module wrote: the Animator skips frames of players far away, the pose must not pile up then
}
-- R6 has no elbow: the whole arm is raised and the lamp turned back upright in the hand.
type Upright = { welds: { Weld }, tip: Attachment?, grip: CFrame }
type Carrier = {
	player: Player,
	connections: { RBXScriptConnection },
	dirty: boolean,
	character: Model?,
	model: Model?,
	id: string?,
	bones: { { bone: Bone, rest: CFrame, open: CFrame } },
	bends: { Bend },
	trunk: { any }, -- joints from the root to the chest: their lean and twist must not shake the lamp
	lean: CFrame, -- of the chest, smoothed
	open: number, -- 0 carried, 1 working
	hold: number, -- 0 the arm of the animation, 1 the pose of this module
	steps: number, -- radians, grows with the way walked
	pace: number, -- 0 standing, 1 running
	bob: number, -- degrees the arm is lifted by a jump, a spring
	bobSpeed: number,
	fall: number, -- studs per second downwards in the last step in the air
	swam: number, -- os.clock() of the last moment in the water
	upright: Upright?,
	light: SpotLight?,
}

local TOP_LEVEL = 5
local VIEW_DISTANCE = 140
local OPEN_SPEED = 7
local REBUILD_EVERY = 0.5
local ANIMATION_SHARE = 0.06 -- of the animated arm that still shows, so that it does not look frozen
local HOLD_SPEED = 6
local LEAN_SPEED = 2.5
local STEADY = 0.85 -- of the shaking of the chest that the arm takes back
local PACE_SPEED = 8
local RUN_SPEED = 16
local DRY_AFTER = 0.8 -- seconds out of the water until the lamp is taken out again
-- A jump: the arm trails a little behind the body, floats while falling and gives way on landing.
local BOB = { stiffness = 190, damping = 15, rising = -4, falling = 5, landing = 4.5, hardest = 50 }
local STEP_LENGTH = 5.5 -- studs per left and right step together
local function pitch(degrees: number, outward: number?): CFrame
	return CFrame.Angles(math.rad(degrees), 0, math.rad(outward or 0))
end
-- Carried low beside the hip, leaning forward a little: the lens stays at shoulder height and never covers the face or the view. Working: the arm is stretched towards the animal.
local SHOULDER = { rest = pitch(-12, 6), work = pitch(30), sway = pitch(5) }
local ELBOW = { rest = pitch(46), work = pitch(48), sway = pitch(-2.5) }
local WRIST = { rest = pitch(22), work = pitch(8), sway = pitch(-1.5) } -- works against the swing, the lamp stays upright
local R6_ARM = { rest = 46, work = 80, sway = 4, lean = 24 } -- degrees the whole arm is raised, and how far the carried lamp leans forward
local PHASE_OPEN: { [string]: number } = { Luring = 0.45, Greeting = 1, Beaming = 1 }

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
	table.clear(carrier.trunk)
	carrier.lean = CFrame.identity
	carrier.upright, carrier.hold = nil, 0
	carrier.bob, carrier.bobSpeed, carrier.fall = 0, 0, 0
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

local function addBend(carrier: Carrier, joint: any, pose: { rest: CFrame, work: CFrame, sway: CFrame })
	if joint then
		table.insert(carrier.bends, { joint = joint, rest = pose.rest, work = pose.work, sway = pose.sway, animated = joint.Transform, written = nil })
	end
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
	local upright: Upright = { welds = {}, tip = nil, grip = grip.CFrame }
	local model = template:Clone()
	model.Name = "HeldLamp"
	for _, part in model:GetChildren() do
		if part:IsA("BasePart") then
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1 = hand, part
			weld.C0, weld.C1 = grip.CFrame, part.CFrame:Inverse() -- the template stands with its grip at the origin
			weld.Parent = part
			table.insert(upright.welds, weld)
			part.Massless, part.Anchored = true, false
			part.CanCollide, part.CanTouch, part.CanQuery = false, false, false
		end
	end
	if held then
		local tip = Instance.new("Attachment")
		tip.Name = "BeamerTip"
		tip.CFrame = grip.CFrame * CFrame.new(held.tip)
		tip.Parent = hand
		upright.tip = tip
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
	if shoulder then
		for _, joint in { jointOf(character, "LowerTorso", "Root"), jointOf(character, "UpperTorso", "Waist") } do
			table.insert(carrier.trunk, joint)
		end
		addBend(carrier, shoulder, SHOULDER)
		addBend(carrier, jointOf(character, "RightLowerArm", "RightElbow"), ELBOW)
		addBend(carrier, jointOf(character, "RightHand", "RightWrist"), WRIST)
	else
		local arm = jointOf(character, "Torso", "Right Shoulder")
		if arm then
			-- this joint is turned by 90 degrees, its Z lies across the body
			addBend(carrier, arm, {
				rest = CFrame.Angles(0, 0, math.rad(R6_ARM.rest)),
				work = CFrame.Angles(0, 0, math.rad(R6_ARM.work)),
				sway = CFrame.Angles(0, 0, math.rad(R6_ARM.sway)),
			})
			carrier.upright = upright
		end
	end
	model.Parent = character
	carrier.model, carrier.id, carrier.character = model, template.Name, character
end

-- Both hands belong to the ship, the seat or the water then. A catch that runs while swimming keeps the lamp out.
local function mayHold(carrier: Carrier, character: Model): boolean
	local player = carrier.player
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid == nil or humanoid.Health <= 0 or humanoid.SeatPart ~= nil or player:GetAttribute("FlightMode") ~= nil then
		return false
	end
	if humanoid:GetState() == Enum.HumanoidStateType.Swimming then
		carrier.swam = os.clock()
	end
	local busy = if player == localPlayer then CatchController.getPhase() ~= "Idle" else player:GetAttribute("CatchBeam") == true
	return busy or os.clock() - carrier.swam > DRY_AFTER
end

local function check(carrier: Carrier, eye: Vector3)
	local character = carrier.player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local near = root ~= nil and root:IsA("BasePart") and (root.Position - eye).Magnitude < VIEW_DISTANCE
	local wanted = character ~= nil and near and mayHold(carrier, character)
	if carrier.model and (not wanted or carrier.dirty or carrier.character ~= character or carrier.model.Parent == nil) then
		clear(carrier)
	end
	if wanted and carrier.model == nil and character then
		carrier.dirty = false
		build(carrier, character)
	end
end

local function wantedOpen(player: Player): number
	if player == localPlayer then
		return PHASE_OPEN[CatchController.getPhase()] or 0
	end
	return if player:GetAttribute("CatchBeam") == true then 1 else 0
end

-- How far into a step the walk is, from the way the body really moves.
local function updateSteps(carrier: Carrier, character: Model, deltaTime: number)
	local root = character:FindFirstChild("HumanoidRootPart")
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local speed = if root and root:IsA("BasePart") then (root.AssemblyLinearVelocity * Vector3.new(1, 0, 1)).Magnitude else 0
	if humanoid == nil or humanoid.FloorMaterial == Enum.Material.Air or Motion.isReduced() then
		speed = 0 -- in the air the arm stays calm
	end
	carrier.steps = (carrier.steps + speed * deltaTime / STEP_LENGTH * math.pi * 2) % (math.pi * 2)
	carrier.pace += (math.min(speed / RUN_SPEED, 1.25) - carrier.pace) * (1 - math.exp(-PACE_SPEED * deltaTime))
end

local function updateBob(carrier: Carrier, character: Model, deltaTime: number)
	local root = character:FindFirstChild("HumanoidRootPart")
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid == nil or root == nil or not root:IsA("BasePart") or Motion.isReduced() then
		carrier.bob, carrier.bobSpeed, carrier.fall = 0, 0, 0
		return
	end
	local target = 0
	if humanoid.FloorMaterial == Enum.Material.Air then
		local up = root.AssemblyLinearVelocity.Y
		target = if up > 0 then BOB.rising * math.min(up / BOB.hardest, 1) else BOB.falling * math.min(-up / BOB.hardest, 1)
		carrier.fall = math.max(-up, 0)
	elseif carrier.fall > 0 then
		carrier.bobSpeed -= math.min(carrier.fall, BOB.hardest) * BOB.landing
		carrier.fall = 0
	end
	local step = math.min(deltaTime, 1 / 30) -- a long frame must not make the spring jump
	carrier.bobSpeed += ((target - carrier.bob) * BOB.stiffness - carrier.bobSpeed * BOB.damping) * step
	carrier.bob = math.clamp(carrier.bob + carrier.bobSpeed * step, -14, 10)
end

local function bendArm(carrier: Carrier, deltaTime: number)
	local swing = math.sin(carrier.steps) * math.min(carrier.pace * 2, 1) * (1 - carrier.open)
	local chest = CFrame.identity
	for _, joint in carrier.trunk do
		chest *= joint.Transform.Rotation
	end
	carrier.lean = carrier.lean:Lerp(chest, 1 - math.exp(-LEAN_SPEED * deltaTime))
	-- The slow part of the lean stays (a runner leans forward), the quick shaking of every step is taken out of the shoulder.
	local calm = CFrame.identity:Lerp(chest:Inverse() * carrier.lean, STEADY * carrier.hold)
	for index, bend in carrier.bends do
		local now: CFrame = bend.joint.Transform
		if bend.written == nil or now ~= bend.written then
			bend.animated = now
		end
		local pose = bend.rest:Lerp(bend.work, carrier.open)
			* (if swing < 0 then CFrame.identity:Lerp(bend.sway:Inverse(), -swing) else CFrame.identity:Lerp(bend.sway, swing))
			* CFrame.identity:Lerp(bend.animated, ANIMATION_SHARE)
		if index == 1 then
			pose = calm * pitch(carrier.bob * (1 - carrier.open)) * pose
		end
		bend.joint.Transform = bend.animated:Lerp(pose, carrier.hold)
		bend.written = bend.joint.Transform
	end
	local upright = carrier.upright
	if upright then
		local raised = (R6_ARM.rest + (R6_ARM.work - R6_ARM.rest) * carrier.open + carrier.bob * (1 - carrier.open)) * carrier.hold
		local grip = CFrame.new(upright.grip.Position) * pitch(-raised - R6_ARM.lean * (1 - carrier.open)) -- only the place: this grip is not turned like the one of R15
		for _, weld in upright.welds do
			weld.C0 = grip
		end
		local held = if carrier.id then Held[carrier.id] else nil
		if upright.tip and held then
			upright.tip.CFrame = grip * CFrame.new(held.tip)
		end
	end
end

-- PreSimulation: after the Animator wrote its pose, before the body moves.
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
		local target = wantedOpen(player)
		local calm = Motion.isReduced()
		carrier.open = if calm then target else carrier.open + (target - carrier.open) * (1 - math.exp(-OPEN_SPEED * deltaTime))
		carrier.hold = if calm then 1 else carrier.hold + (1 - carrier.hold) * (1 - math.exp(-HOLD_SPEED * deltaTime))
		if carrier.character then
			updateSteps(carrier, carrier.character, deltaTime)
			updateBob(carrier, carrier.character, deltaTime)
		end
		bendArm(carrier, deltaTime)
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
	local carrier: Carrier = { player = player, connections = {}, dirty = true, bones = {}, bends = {}, trunk = {}, lean = CFrame.identity, open = 0, hold = 0, steps = 0, pace = 0, bob = 0, bobSpeed = 0, fall = 0, swam = -math.huge }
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
