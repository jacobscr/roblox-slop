--!strict
-- Shows the backpack every player has bought on the back, only on this client. The server writes PackLevel.
-- The models come from StarPals.Assets.Held (tools/held.py), seat and swinging parts from Config/Held. A tier without its own model
-- shows the best one below it. It hangs on the chest and follows it; loose parts (rope ends, cup, lamp, pennant) swing with the steps,
-- wheels and fans turn, and the hand of a gauge shows how full the own pack is.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local StarPals = ReplicatedStorage.StarPals
local Held = require(StarPals.Shared.Config.Held)

local State = require(script.Parent.Parent.State)
local Motion = require(script.Parent.Parent.Util.Motion)

type Running = { bone: Bone, rest: Vector3, turn: Held.Turn?, drift: Vector3?, phase: number }
type Gauge = { bone: Bone, axis: Vector3, empty: number, full: number, shown: number }
type Loose = { bone: Bone, rest: Vector3, swing: Vector3, phase: number }
type Wearer = {
	player: Player,
	connections: { RBXScriptConnection },
	dirty: boolean,
	character: Model?,
	model: Model?,
	loose: { Loose },
	running: { Running },
	gauge: Gauge?,
	turn: number, -- degrees of the main wheel
	hidden: { { part: BasePart, was: number } }, -- a backpack of the avatar itself, it would stick through ours
	steps: number,
	pace: number,
}

local TOP_LEVEL = 5
local VIEW_DISTANCE = 140
local CHECK_EVERY = 0.5
local TORSO = Vector3.new(2, 1.6, 1) -- the chest the models were made for
local SCALE = { 0.8, 1.3 }
local STEP_LENGTH = 5.5 -- studs per left and right step together
local RUN_SPEED = 16
local PACE_SPEED = 6
local WIND = 0.22 -- of the swing that is always there
local WIND_SPEED = 1.7
local WHEEL = 14 -- degrees per second of a wheel, and how much faster it gets at a run
local WHEEL_RUN = 20
local OTHERS_FILL = 0.5 -- what the gauge of another player shows
local GAUGE_SPEED = 3

local BackpackController = {}

local started = false
local wearers: { [Player]: Wearer } = {}
local sinceCheck = 0

local function clear(wearer: Wearer)
	if wearer.model then
		wearer.model:Destroy()
	end
	for _, one in wearer.hidden do
		one.part.Transparency = one.was
	end
	table.clear(wearer.hidden)
	table.clear(wearer.loose)
	table.clear(wearer.running)
	wearer.model, wearer.character, wearer.gauge = nil, nil, nil
end

local function templateFor(level: number): Model?
	local assets = StarPals:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("Held")
	if folder == nil then
		return nil
	end
	for tier = math.clamp(level, 0, TOP_LEVEL), 0, -1 do
		local found = folder:FindFirstChild(`pack_{tier}`)
		if found and found:IsA("Model") then
			return found
		end
	end
	return nil
end

local function hideOwnPack(wearer: Wearer, character: Model)
	for _, accessory in character:GetChildren() do
		if accessory:IsA("Accessory") and accessory.AccessoryType == Enum.AccessoryType.Back then
			for _, part in accessory:GetDescendants() do
				if part:IsA("BasePart") and part.Transparency < 1 then
					table.insert(wearer.hidden, { part = part, was = part.Transparency })
					part.Transparency = 1
				end
			end
		end
	end
end

local function build(wearer: Wearer, character: Model)
	local template = templateFor(wearer.player:GetAttribute("PackLevel") :: number? or 0)
	local chest = character:FindFirstChild("UpperTorso") or character:FindFirstChild("Torso")
	if template == nil or chest == nil or not chest:IsA("BasePart") then
		return
	end
	local scale = math.clamp(math.max(chest.Size.X / TORSO.X, chest.Size.Z / TORSO.Z), SCALE[1], SCALE[2])
	local model = template:Clone()
	model.Name = "WornPack"
	model:ScaleTo(template:GetScale() * scale)
	-- the back of the chest, level with the shoulders
	local seat = CFrame.new(0, (chest.Size.Y - TORSO.Y * scale) / 2, chest.Size.Z / 2)
	for _, part in model:GetChildren() do
		if part:IsA("BasePart") then
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1 = chest, part
			weld.C0, weld.C1 = seat, part.CFrame:Inverse() -- the template stands with its seat at the origin
			weld.Parent = part
			part.Massless, part.Anchored = true, false
			part.CanCollide, part.CanTouch, part.CanQuery = false, false, false
		end
	end
	local held = Held[template.Name]
	if held then
		for _, bone in model:GetDescendants() do
			if not bone:IsA("Bone") then
				continue
			end
			local rest = held.rest[bone.Name] or Vector3.zero
			local swing, turn, drift = held.swing[bone.Name], held.turns[bone.Name], held.drift and held.drift[bone.Name]
			if swing then
				table.insert(wearer.loose, { bone = bone, rest = rest, swing = swing, phase = #wearer.loose * 1.3 })
			elseif turn or drift then
				table.insert(wearer.running, { bone = bone, rest = rest, turn = turn, drift = drift, phase = #wearer.running * 1.7 })
			elseif held.gauge and held.gauge.bone == bone.Name then
				wearer.gauge = { bone = bone, axis = held.gauge.axis, empty = held.gauge.empty, full = held.gauge.full, shown = 0 }
			end
		end
	end
	hideOwnPack(wearer, character)
	model.Parent = character
	wearer.model, wearer.character = model, character
end

-- In a ship or on a seat the back is against the backrest.
local function mayWear(player: Player, character: Model): boolean
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0 and humanoid.SeatPart == nil and player:GetAttribute("FlightMode") == nil
end

local function check(wearer: Wearer, eye: Vector3)
	local character = wearer.player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local near = root ~= nil and root:IsA("BasePart") and (root.Position - eye).Magnitude < VIEW_DISTANCE
	local wanted = character ~= nil and near and mayWear(wearer.player, character)
	if wearer.model and (not wanted or wearer.dirty or wearer.character ~= character or wearer.model.Parent == nil) then
		clear(wearer)
	end
	wearer.dirty = false
	if wanted and wearer.model == nil and character then
		build(wearer, character)
	end
end

local function swing(wearer: Wearer, character: Model, deltaTime: number)
	local root = character:FindFirstChild("HumanoidRootPart")
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local speed = if root and root:IsA("BasePart") then (root.AssemblyLinearVelocity * Vector3.new(1, 0, 1)).Magnitude else 0
	if humanoid == nil or humanoid.FloorMaterial == Enum.Material.Air then
		speed = 0
	end
	wearer.steps = (wearer.steps + speed * deltaTime / STEP_LENGTH * math.pi * 2) % (math.pi * 2)
	wearer.pace += (math.min(speed / RUN_SPEED, 1.25) - wearer.pace) * (1 - math.exp(-PACE_SPEED * deltaTime))
	local still = Motion.isReduced()
	for _, one in wearer.loose do
		local amount = if still
			then 0
			else WIND * math.sin(os.clock() * WIND_SPEED + one.phase) + (1 - WIND) * wearer.pace * math.sin(wearer.steps + one.phase)
		local turn = one.rest + one.swing * amount
		one.bone.Transform = CFrame.Angles(math.rad(turn.X), math.rad(turn.Y), math.rad(turn.Z))
	end
end

-- Everything that goes by itself: wheels with their cabins and gears, plants that sway, seeds that float, the gauge.
local function run(wearer: Wearer, deltaTime: number)
	if not Motion.isReduced() then
		wearer.turn += (WHEEL + WHEEL_RUN * wearer.pace) * deltaTime
	end
	for _, one in wearer.running do
		local pose = CFrame.Angles(math.rad(one.rest.X), math.rad(one.rest.Y), math.rad(one.rest.Z))
		local turn = one.turn
		if turn then
			local degrees = if turn.limit >= 180 then wearer.turn * turn.ratio else turn.limit * math.sin(math.rad(wearer.turn * 3) + one.phase)
			pose *= CFrame.fromAxisAngle(turn.axis, math.rad(degrees))
		end
		if one.drift then
			pose += one.drift * math.sin(math.rad(wearer.turn * 4) + one.phase)
		end
		one.bone.Transform = pose
	end
	local gauge = wearer.gauge
	if gauge then
		local fill = if wearer.player == Players.LocalPlayer then math.clamp(State.getBackpackCount() / math.max(State.getBackpackCapacity(), 1), 0, 1) else OTHERS_FILL
		gauge.shown += (fill - gauge.shown) * (1 - math.exp(-GAUGE_SPEED * deltaTime))
		gauge.bone.Transform = CFrame.fromAxisAngle(gauge.axis, math.rad(gauge.empty + (gauge.full - gauge.empty) * gauge.shown))
	end
end

-- PreSimulation: after the Animator of the character put all bones back.
local function onStep(deltaTime: number)
	local camera = workspace.CurrentCamera
	if camera == nil then
		return
	end
	sinceCheck += deltaTime
	local due = sinceCheck > CHECK_EVERY
	if due then
		sinceCheck = 0
	end
	for _, wearer in wearers do
		if due or wearer.dirty then
			check(wearer, camera.CFrame.Position)
		end
		if wearer.character then
			swing(wearer, wearer.character, deltaTime)
			run(wearer, deltaTime)
		end
	end
end

local function add(player: Player)
	if wearers[player] then
		return
	end
	local wearer: Wearer = { player = player, connections = {}, dirty = true, character = nil, model = nil, loose = {}, running = {}, gauge = nil, turn = 0, hidden = {}, steps = 0, pace = 0 }
	wearers[player] = wearer
	for _, name in { "PackLevel", "FlightMode" } do
		table.insert(wearer.connections, player:GetAttributeChangedSignal(name):Connect(function()
			wearer.dirty = true
		end))
	end
end

local function remove(player: Player)
	local wearer = wearers[player]
	if wearer then
		wearers[player] = nil
		for _, connection in wearer.connections do
			connection:Disconnect()
		end
		clear(wearer)
	end
end

function BackpackController.start()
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

return BackpackController
