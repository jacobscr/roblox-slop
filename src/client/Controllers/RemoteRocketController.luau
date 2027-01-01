--!strict
-- The look of every flying rocket, own and foreign: flames at the thrusters, a trail in space, a puff of cloud where a
-- friend disappears into or comes out of an entry. The movement of foreign ships is the engine's own interpolation of
-- network owned parts; nothing here writes their CFrame.
-- Flames are the model's own parts with the attribute Thrust (world/space/Forms): only their length changes, they are
-- never moved, because half of each egg hides in its nozzle. Nothing here replicates. Only the nearest ships are drawn.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Flight = require(Shared.Config.Flight)
local FlightSim = require(Shared.Logic.FlightSim)

local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)

type Flame = { part: BasePart, size: Vector3, thrust: number, clear: number, isBooster: boolean }
type Turner = { joint: JointInstance, base: CFrame, axis: Vector3, speed: number } -- a habitat wheel, a dish
type Rocket = {
	model: Model,
	hull: BasePart,
	isOwn: boolean,
	flames: { Flame },
	turners: { Turner },
	legs: { BasePart },
	legsUp: number, -- eased: 0 = out, 1 = folded away
	trails: { Trail },
	power: number, -- eased 0 to 1
	last: Vector3,
	isShown: boolean,
}
type Puff = { part: BasePart, age: number, size: number, drift: Vector3 }

local NEAR = 700 -- studs from the camera: flames
local MOST = 8 -- ships with flames at the same time
local JUMP = 400 -- studs in one frame = the server moved it
local LEGS_SPEED = 30 -- faster than this the legs are folded away
local PUFFS = 6
local PUFF_TIME = 0.9
local BOOSTER_FROM, BOOSTER_FULL = 1.02, 1.3 -- power at which the boosters light and burn fully
local TRAIL_SIDE = 0.3 -- share of the width, where the engines sit
local FLAME = Color3.fromRGB(255, 190, 120) -- trail
local CORE = Color3.fromRGB(255, 244, 214)
local CLOUD = Color3.fromRGB(255, 252, 255)

local localPlayer = Players.LocalPlayer :: Player

local RemoteRocketController = {}

local started = false
local rockets: { [Model]: Rocket } = {}
local puffs: { Puff } = {}
local clock = 0
local frame: RBXScriptConnection? = nil

local function puffAt(position: Vector3)
	if Motion.isReduced() then
		return
	end
	local camera = Workspace.CurrentCamera
	if camera and (camera.CFrame.Position - position).Magnitude > NEAR * 2 then
		return
	end
	for index = 1, PUFFS do
		local angle = index / PUFFS * 2 * math.pi
		local direction = Vector3.new(math.cos(angle), math.sin(angle * 2) * 0.5, math.sin(angle))
		local part = Fx.egg("RocketPuff", Vector3.new(8, 6, 8), CLOUD, Enum.Material.SmoothPlastic)
		part.CFrame = CFrame.new(position + direction * 4)
		part.Transparency = 0.15
		part.Parent = Fx.folder()
		table.insert(puffs, { part = part, age = 0, size = 8 + index % 3 * 2, drift = direction * 14 })
	end
end

local function findParts(rocket: Rocket)
	for _, part in rocket.model:GetDescendants() do
		if part:IsA("BasePart") and part:GetAttribute("Thrust") ~= nil then
			local thrust = part:GetAttribute("Thrust")
			table.insert(rocket.flames, {
				part = part,
				size = part.Size,
				thrust = if type(thrust) == "number" then math.clamp(thrust, 0.1, 3) else 1,
				clear = part.Transparency,
				isBooster = part:GetAttribute("Booster") == true,
			})
		end
		if part:IsA("JointInstance") and part:GetAttribute("TurnSpeed") then
			table.insert(rocket.turners, {
				joint = part,
				base = part.C0,
				axis = part:GetAttribute("TurnAxis") :: Vector3? or Vector3.zAxis,
				speed = part:GetAttribute("TurnSpeed") :: number,
			})
		end
	end
	local legs = rocket.model:FindFirstChild("Legs")
	if legs then
		for _, part in legs:GetDescendants() do
			if part:IsA("BasePart") then
				table.insert(rocket.legs, part)
			end
		end
	end
end

-- 0 = off, 1 = the length the flame was built with.
local function setFlames(rocket: Rocket, power: number, flicker: number)
	for _, flame in rocket.flames do
		local own = if flame.isBooster then math.clamp((power - BOOSTER_FROM) / (BOOSTER_FULL - BOOSTER_FROM), 0, 1) else power
		if own < 0.05 then
			flame.part.Transparency = 1
		else
			local length = math.max(0.1, flame.size.Z * own * flame.thrust * flicker)
			flame.part.Transparency = flame.clear
			flame.part.Size = Vector3.new(flame.size.X, flame.size.Y, length)
		end
	end
end

-- Two thin lines of light from the engines, fading along their length. A Trail needs two attachments each; all local.
local function addTrail(rocket: Rocket)
	local hull = rocket.hull
	rocket.trails = {}
	local ends: { Vector3 } = {}
	for _, flame in rocket.flames do
		if flame.part:GetAttribute("Trail") then
			table.insert(ends, hull.CFrame:PointToObjectSpace(flame.part.Position))
		end
	end
	if #ends == 0 then
		for _, side in { -1, 1 } do
			table.insert(ends, Vector3.new(hull.Size.X * TRAIL_SIDE * side, 0, hull.Size.Z / 2))
		end
	end
	for _, at in ends do
		local upper, lower = Instance.new("Attachment"), Instance.new("Attachment")
		upper.Name, lower.Name = "TrailUpper", "TrailLower"
		upper.Position, lower.Position = at + Vector3.new(0, 0.14, 0), at - Vector3.new(0, 0.14, 0)
		upper.Parent, lower.Parent = hull, hull
		local trail = Instance.new("Trail")
		trail.Name = "RocketTrail"
		trail.Attachment0, trail.Attachment1 = upper, lower
		trail.Lifetime = 0.4
		trail.LightEmission = 1
		trail.LightInfluence = 0
		trail.FaceCamera = true
		trail.Color = ColorSequence.new(CORE, FLAME)
		trail.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.5),
			NumberSequenceKeypoint.new(0.3, 0.8),
			NumberSequenceKeypoint.new(1, 1),
		})
		trail.WidthScale = NumberSequence.new(1, 0.15)
		trail.Enabled = false
		trail.Parent = hull
		table.insert(rocket.trails, trail)
	end
end

local function hide(rocket: Rocket)
	if rocket.isShown then
		rocket.isShown = false
		rocket.power = 0
		rocket.legsUp = 0
		for _, part in rocket.legs do
			part.LocalTransparencyModifier = 0
		end
		setFlames(rocket, 0, 1)
		for _, trail in rocket.trails do
			trail.Enabled = false
		end
	end
end

local function remove(model: Model)
	rockets[model] = nil -- flames and trail belong to the model and go with it
end

local function draw(rocket: Rocket, deltaTime: number)
	local hull = rocket.hull
	local speed = hull.AssemblyLinearVelocity.Magnitude
	local tier = rocket.model:GetAttribute("Tier")
	local level: number = if type(tier) == "number" then tier else 0
	local cruise = FlightSim.rocket(level).cruise
	local wanted = if hull.Anchored then 0 else math.clamp(0.18 + speed / cruise * 0.8, 0.18, 1.5)
	rocket.power += (wanted - rocket.power) * FlightSim.blend(6, deltaTime)
	rocket.isShown = true
	local flicker = if Motion.isReduced() then 1 else 1 + math.sin(clock * 38 + hull.Position.X) * 0.08
	setFlames(rocket, rocket.power, flicker)
	local folded = if not hull.Anchored and speed > LEGS_SPEED then 1 else 0
	if folded ~= rocket.legsUp then
		rocket.legsUp += math.clamp(folded - rocket.legsUp, -deltaTime * 4, deltaTime * 4)
		for _, part in rocket.legs do
			part.LocalTransparencyModifier = rocket.legsUp
		end
	end
	if not Motion.isReduced() then
		for _, one in rocket.turners do
			one.joint.C0 = one.base * CFrame.fromAxisAngle(one.axis, math.rad(clock * one.speed))
		end
	end
	for _, trail in rocket.trails do
		trail.Enabled = speed > cruise * 0.7 and not Motion.isReduced()
	end
end

local function onFrame(deltaTime: number)
	clock += deltaTime
	local camera = Workspace.CurrentCamera
	if camera == nil then
		return
	end
	local eye = camera.CFrame.Position
	local near: { Rocket } = {}
	for _, rocket in rockets do
		local position = rocket.hull.Position
		if (position - rocket.last).Magnitude > JUMP then
			for _, trail in rocket.trails do
				trail:Clear() -- otherwise a ribbon through half the galaxy
			end
			if not rocket.isOwn then
				puffAt(rocket.last)
				puffAt(position)
			end
		end
		rocket.last = position
		if rocket.model:GetAttribute("Parked") or (position - eye).Magnitude > NEAR then
			hide(rocket)
		else
			table.insert(near, rocket)
		end
	end
	if #near > MOST then
		table.sort(near, function(a: Rocket, b: Rocket): boolean
			return (a.last - eye).Magnitude < (b.last - eye).Magnitude
		end)
	end
	for index, rocket in near do
		if index <= MOST then
			draw(rocket, deltaTime)
		else
			hide(rocket)
		end
	end
	for index = #puffs, 1, -1 do
		local puff = puffs[index]
		puff.age += deltaTime
		local share = puff.age / PUFF_TIME
		if share >= 1 then
			puff.part:Destroy()
			table.remove(puffs, index)
		else
			local size = puff.size * (1 + share * 1.5)
			puff.part.Size = Vector3.new(size, size * 0.75, size)
			puff.part.Transparency = 0.15 + share * 0.85
			puff.part.Position += puff.drift * deltaTime * (1 - share)
		end
	end
	if next(rockets) == nil and #puffs == 0 and frame then
		frame:Disconnect()
		frame = nil
	end
end

-- Every site has a rocket standing on its first pad: the player's own, as long as it is not out. While it flies or is
-- parked, and while somebody else stands there, the standing one is gone on this client; otherwise a ship would come to
-- rest on its invisible box, twenty studs over the pad.
local STAND_EVERY, STAND_CLEAR = 0.5, 16
local gone: { [Instance]: boolean } = {}
local shownShips: { [Instance]: { level: number, model: Model } } = {}

-- The ship in the stand is a clone of StarPals.Assets.Ships (tools/rocket_stock.py) of the player's own rocket level.
local function dress(stand: Instance, box: BasePart)
	local level = localPlayer:GetAttribute("RocketLevel")
	local now = shownShips[stand]
	if type(level) ~= "number" or now and now.level == level and now.model.Parent == stand then
		return
	end
	local assets = ReplicatedStorage.StarPals:FindFirstChild("Assets")
	local ships = assets and assets:FindFirstChild("Ships")
	local design = ships and ships:FindFirstChild("Ship_" .. level)
	if not design or not design:IsA("Model") then
		return
	end
	if now then
		now.model:Destroy()
	end
	local model = design:Clone()
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery = true, false, false, false
			part.LocalTransparencyModifier = if gone[stand] then 1 else 0
		end
	end
	model:PivotTo(box.CFrame)
	model.Name = "Visual"
	model.Parent = stand
	shownShips[stand] = { level = level, model = model }
end

local function lookAtStands()
	local world = Workspace:FindFirstChild("World")
	for _, site in if world then world:GetChildren() else {} do
		local stand = site:FindFirstChild("Rocket")
		local box = stand and stand:FindFirstChild("Hitbox")
		if not stand or not box or not box:IsA("BasePart") then
			continue
		end
		dress(stand, box)
		local away = false
		for _, rocket in rockets do
			if rocket.isOwn or ((rocket.hull.Position - box.Position) * Vector3.new(1, 0, 1)).Magnitude < STAND_CLEAR then
				away = true
				break
			end
		end
		if away ~= (gone[stand] == true) or away and box.CanCollide then
			gone[stand] = away or nil
			box.CanCollide = not away
			for _, part in stand:GetDescendants() do
				if part:IsA("BasePart") then
					part.LocalTransparencyModifier = if away then 1 else 0
				end
			end
		end
	end
end

local function add(model: Instance)
	if not model:IsA("Model") or rockets[model] then
		return
	end
	-- The model is atomic: with the hull everything is there.
	local hull = model:WaitForChild("Hull", 10)
	if hull == nil or not hull:IsA("BasePart") or not model:IsDescendantOf(Workspace) or rockets[model] then
		return
	end
	local rocket: Rocket = {
		model = model,
		hull = hull,
		isOwn = model:GetAttribute("OwnerId") == localPlayer.UserId,
		flames = {},
		turners = {},
		legs = {},
		legsUp = 0,
		trails = {},
		power = 0,
		last = hull.Position,
		isShown = true, -- so that a far or empty ship switches its flames off
	}
	findParts(rocket)
	addTrail(rocket)
	rockets[model] = rocket
	if frame == nil then
		frame = RunService.PreRender:Connect(onFrame)
	end
end

function RemoteRocketController.start()
	if started then
		return
	end
	started = true
	task.spawn(function()
		while true do
			lookAtStands()
			task.wait(STAND_EVERY)
		end
	end)
	task.spawn(function()
		local folder = Workspace:WaitForChild(Flight.folder)
		folder.ChildAdded:Connect(add)
		folder.ChildRemoved:Connect(function(child: Instance)
			if child:IsA("Model") then
				remove(child)
			end
		end)
		for _, child in folder:GetChildren() do
			task.spawn(add, child)
		end
	end)
end

return RemoteRocketController
