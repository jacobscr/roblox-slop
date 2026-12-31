--!strict
-- Everything that lives in the world without any value: bubbles, pollen, fireflies, swaying plants, the
-- breathing landmark, Pip, puffbees, catch spot markers, bubble rain and night lights. Client only.
-- Finds its parts by the tags and names listed at the top of world/Kit.luau. Missing parts are skipped,
-- so an unfinished site is simply quieter. One PreRender connection moves everything.
-- Start it after SpotController and LightingController.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Sites = require(Shared.Config.Sites)

local State = require(script.Parent.Parent.State)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local AudioController = require(script.Parent.AudioController)
local GuideController = require(script.Parent.GuideController)
local LightingController = require(script.Parent.LightingController)
local SpotController = require(script.Parent.SpotController)

local rgb = Color3.fromRGB

-- Numbers --------------------------------------------------------------------

type Air = { color: Color3, size: number, rate: number, lifetime: number, glow: number, rise: number }
type SiteLife = {
	bubbles: number, -- floating at the same time, from parts tagged SP_BubbleVent
	puffbees: number,
	beeSpot: string?, -- catch spot they circle around
	burrowSpot: string?, -- eyes peek out of the ground here
	dayAir: Air,
	nightAir: Air,
}
local LIFE: { [string]: SiteLife } = {
	pompom_meadow = {
		bubbles = 8,
		puffbees = 6,
		beeSpot = "meadow_flowers",
		burrowSpot = "meadow_flowers",
		dayAir = { color = rgb(255, 240, 222), size = 0.2, rate = 8, lifetime = 5, glow = 0.3, rise = 0.4 },
		nightAir = { color = rgb(150, 255, 225), size = 0.25, rate = 8, lifetime = 5, glow = 1, rise = 0.6 },
	},
}

local SCAN_SECONDS = 0.5
local SITE_RADIUS = 260 -- farther from the site origin nothing runs
local LOW_LEVEL = 3 -- graphics levels 1..3 get half of everything
local SLOW_FRAME, FAST_FRAME = 1 / 35, 1 / 45 -- "Automatic" does not tell its level, slow frames do

local PLANTS = 40
local PLANT_RADIUS = 60
local SWAY = math.rad(3)
local PUSH = math.rad(12)
local PUSH_RADIUS = 4
local TURN_RADIUS = 40
local WIGGLE_EVERY, WIGGLE_SECONDS, WIGGLE = 6, 0.8, math.rad(9)

local LANDMARK_RADIUS = 200
local BREATH_STEP = 0.05 -- resizing parts is not free; nobody sees more steps at this distance
local FLUFF_EVERY, FLUFF_SECONDS = 20, 14

local PIP_RADIUS = 120
local PIP_LOOK_RADIUS = 20
local PIP_MAX_TURN = math.rad(75)
local PIP_BOB, PIP_BOB_SECONDS = 0.3, 2.4
local BLINK_SECONDS = 0.14

local BUBBLE = rgb(206, 240, 255)
local BUBBLE_RADIUS = 110 -- how near a vent must be
local BUBBLE_EVERY = 1.1
local BIG_BUBBLE_EVERY = 12
local POP_DISTANCE = 2.2 -- from the middle of the body to the skin of the bubble
local RAIN_BUBBLES, RAIN_EVERY = 16, 0.4
local RAIN_HEIGHT, RAIN_RADIUS, RAIN_REST = 35, 45, 2

-- The large glass bubbles from the world file, always there, only slowly rising.
local DRIFT_RADIUS = 160
local DRIFT_SPEED = 0.7
local DRIFT_FADE = 3 -- studs over which they grow at the bottom and shrink at the top

local BEE_RADIUS = 90
local BEE_SHY = 6

local SYMBOL_HIDE = 25
local MARKER_STEP = 1 / 12
local RING_IDLE = 0.2 -- transparency of the dashes outside the ring
local SYMBOL_SIZE, SYMBOL_SIZE_LOW = 40, 26 -- pixels
local LOW_SCREEN = 500 -- pixels; phones lying on their side

local GIANT_NEAR, GIANT_CLEAR = 9, 0.75 -- the camera is about to dive into a giant flower
local GIANT_STEP = 1 / 10
local GIANT_CHANGE = 0.25 -- of the transparency per step

local EYES_EVERY, EYES_SECONDS = 10, 0.8

local RAINBOW = { rgb(255, 150, 176), rgb(255, 200, 170), rgb(168, 240, 200), rgb(150, 206, 255), rgb(200, 164, 255) }
local RAINBOW_RADIUS, RAINBOW_WIDTH = 160, 7
local RAINBOW_BEHIND, RAINBOW_SINK = 90, 30
local RAINBOW_CLEAR = 0.5

-- State ----------------------------------------------------------------------

type Near = { instance: Instance, distance: number }
type Plant = {
	parts: { BasePart },
	offsets: { CFrame },
	pivot: CFrame,
	floats: boolean,
	turns: boolean,
	phase: number,
	speed: number,
	yaw: number,
	push: number,
	pushAxis: Vector3,
	wiggleFrom: number,
}
type PipRig = {
	model: Model,
	pivot: CFrame,
	parts: { BasePart },
	offsets: { CFrame },
	isHead: { boolean },
	eyes: { { part: BasePart, size: Vector3 } },
	yaw: number,
	blinkAt: number,
	closed: boolean,
}
type Landmark = {
	model: Model,
	pivot: CFrame,
	center: Vector3,
	amount: number,
	seconds: number,
	parts: { { part: BasePart, size: Vector3, frame: CFrame } },
}
type Column = { beam: Beam, look: NumberSequence }
type Marker = {
	id: string,
	carrier: BasePart,
	columns: { Column }, -- nested beams with the look Kit gave them
	symbol: BillboardGui?,
	nameTag: BillboardGui?,
	light: Light?,
	lightBase: number,
	dashes: { BasePart },
	dashColor: Color3,
	dashNight: Color3,
	fade: number, -- 0 = seen from outside, 1 = the player stands in the ring
	lit: boolean, -- dashes differ from their idle look
}
type FloaterKind = "rise" | "big" | "fall" | "fluff"
type Floater = {
	kind: FloaterKind,
	part: Part,
	position: Vector3,
	diameter: number,
	speed: number,
	phase: number,
	age: number,
	life: number,
	floor: number,
	landed: number?, -- age at which it touched the ground
}
type Drifter = { part: BasePart, home: CFrame, size: Vector3, low: number, high: number, phase: number, shown: number }
type Bee = { body: Part, head: Part, phase: number, speed: number, reach: number, height: number, dodge: Vector3 }
type Scene = {
	siteId: string,
	folder: Instance,
	life: SiteLife?,
	vents: { BasePart },
	landmark: Landmark?,
	pip: PipRig?,
	markers: { Marker },
	drifters: { Drifter },
	giants: { Model }, -- flowers so large that the camera can end up inside
}

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()

local AmbientController = {}

local started = false
local clock = 0
local frameTime = 1 / 60
local slowMachine = false
local low = false
local calm = false -- reduced motion
local night = false
local weather: string? = nil
local viewer = Vector3.zero -- character, or the camera while there is none
local hasBody = false

local scene: Scene? = nil
local plants: { [Instance]: Plant } = {}
local floaters: { Floater } = {}
local sparePool: { Part } = {}
local bees: { Bee } = {}
local beeHome: Vector3? = nil
local glowing: { [BasePart]: { material: Enum.Material, color: Color3, transparency: number } } = {}

local nextScan, nextBreath, nextMarker, nextRainBubble, nextGiant = 0, 0, 0, 0, 0
local nextBubble, nextBigBubble, nextFluff, nextWiggle, nextEyes = 0, 6, 8, 4, 5

-- One BulkMoveTo per frame for everything.
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}

local function move(part: BasePart, frame: CFrame)
	table.insert(moveParts, part)
	table.insert(moveFrames, frame)
end

local function half(count: number): number
	return if low or calm then math.ceil(count / 2) else count
end

local function flatDistance(a: Vector3, b: Vector3): number
	local dx, dz = a.X - b.X, a.Z - b.Z
	return math.sqrt(dx * dx + dz * dz)
end

-- Share of the remaining way to go this frame.
local function ease(speed: number, deltaTime: number): number
	return 1 - math.exp(-speed * deltaTime)
end

local function wrapAngle(angle: number): number
	return (angle + math.pi) % (2 * math.pi) - math.pi
end

local function yawTowards(from: Vector3, to: Vector3): number
	return math.atan2(from.X - to.X, from.Z - to.Z)
end

-- Night lights ---------------------------------------------------------------

local function applyGlow(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local base = glowing[instance]
	if base == nil then
		base = { material = instance.Material, color = instance.Color, transparency = instance.Transparency }
		glowing[instance] = base
	end
	if night or weather ~= nil then
		local color = instance:GetAttribute("NightColor")
		instance.Material = Enum.Material.Neon
		instance.Color = if typeof(color) == "Color3" then color else base.color
		instance.Transparency = 0
	else
		instance.Material = base.material
		instance.Color = base.color
		instance.Transparency = base.transparency
	end
end

-- Plants ---------------------------------------------------------------------

local function wakePlant(instance: Instance): Plant?
	local parts: { BasePart } = {}
	if instance:IsA("BasePart") then
		table.insert(parts, instance)
	else
		for _, descendant in instance:GetDescendants() do
			if descendant:IsA("BasePart") then
				table.insert(parts, descendant)
			end
		end
	end
	if #parts == 0 or not instance:IsA("PVInstance") then
		return nil
	end
	local pivot = instance:GetPivot() -- on the ground, also for a plant that is a single part
	local offsets: { CFrame } = {}
	for _, part in parts do
		table.insert(offsets, pivot:ToObjectSpace(part.CFrame))
	end
	return {
		parts = parts,
		offsets = offsets,
		pivot = pivot,
		floats = instance:GetAttribute("Sway") == "float",
		turns = instance:GetAttribute("Turn") == true,
		phase = random:NextNumber(0, 2 * math.pi),
		speed = 2 * math.pi / random:NextNumber(2, 3),
		yaw = 0,
		push = 0,
		pushAxis = Vector3.xAxis,
		wiggleFrom = -math.huge,
	}
end

local function posePlant(plant: Plant, frame: CFrame)
	for index, part in plant.parts do
		move(part, frame * plant.offsets[index])
	end
end

local function choosePlants(site: Scene?)
	local near: { Near } = {}
	if site ~= nil and not calm then
		for _, instance in CollectionService:GetTagged("SP_Sway") do
			if instance:IsA("PVInstance") and instance:IsDescendantOf(site.folder) then
				local awake = plants[instance]
				local position = if awake then awake.pivot.Position else instance:GetPivot().Position
				local distance = flatDistance(position, viewer)
				if distance <= PLANT_RADIUS then
					table.insert(near, { instance = instance, distance = distance })
				end
			end
		end
		table.sort(near, function(a: Near, b: Near): boolean
			return a.distance < b.distance
		end)
	end
	local keep: { [Instance]: boolean } = {}
	for index = 1, math.min(#near, half(PLANTS)) do
		keep[near[index].instance] = true
	end
	for instance, plant in plants do
		if not keep[instance] then
			posePlant(plant, plant.pivot) -- back to where the server put it
			plants[instance] = nil
		end
	end
	for instance in keep do
		if plants[instance] == nil then
			plants[instance] = wakePlant(instance)
		end
	end
end

-- As if somebody bumps into a stem from below.
local function wiggleOne()
	local candidates: { Plant } = {}
	for _, plant in plants do
		if plant.turns then
			table.insert(candidates, plant)
		end
	end
	if #candidates > 0 then
		candidates[random:NextInteger(1, #candidates)].wiggleFrom = clock
	end
end

local function updatePlants(deltaTime: number)
	for _, plant in plants do
		local position = plant.pivot.Position
		local wave = clock * plant.speed + plant.phase
		if plant.floats then
			local lift = CFrame.new(position + Vector3.new(0, math.sin(wave * 0.6) * 0.07, 0))
			local tilt = CFrame.Angles(math.sin(wave * 0.7) * 0.03, 0, math.cos(wave * 0.5) * 0.03)
			posePlant(plant, lift * tilt * plant.pivot.Rotation)
			continue
		end
		local distance = flatDistance(position, viewer)
		local close = hasBody and distance < PUSH_RADIUS and distance > 0.05
		if close then
			local away = Vector3.new(position.X - viewer.X, 0, position.Z - viewer.Z).Unit
			plant.pushAxis = Vector3.yAxis:Cross(away)
		end
		plant.push += ((if close then PUSH else 0) - plant.push) * ease(7, deltaTime)
		if plant.turns then
			local wanted = 0
			if distance < TURN_RADIUS and distance > 1 then
				local look = plant.pivot.LookVector
				wanted = wrapAngle(yawTowards(position, viewer) - math.atan2(-look.X, -look.Z))
			end
			plant.yaw = wrapAngle(plant.yaw + wrapAngle(wanted - plant.yaw) * ease(1.5, deltaTime))
		end
		local swing = math.sin(wave) * SWAY
		local since = clock - plant.wiggleFrom
		if since < WIGGLE_SECONDS then
			swing += math.sin(since * 24) * WIGGLE * (1 - since / WIGGLE_SECONDS)
		end
		posePlant(
			plant,
			CFrame.new(position)
				* CFrame.fromAxisAngle(plant.pushAxis, plant.push)
				* CFrame.Angles(math.cos(wave * 0.8) * SWAY * 0.5, plant.yaw, swing)
				* plant.pivot.Rotation
		)
	end
end

-- Landmark -------------------------------------------------------------------

local function findLandmark(folder: Instance, known: Landmark?): Landmark?
	local model = folder:FindFirstChild("Landmark")
	if model == nil or not model:IsA("Model") then
		return nil
	end
	if known and known.model == model and #known.parts > 0 and known.parts[1].part:IsDescendantOf(model) then
		return known
	end
	local height = model:GetAttribute("BreathHeight")
	local amount = model:GetAttribute("BreathAmount")
	local seconds = model:GetAttribute("BreathSeconds")
	local pivot = model:GetPivot()
	local landmark: Landmark = {
		model = model,
		pivot = pivot,
		center = pivot * Vector3.new(0, if type(height) == "number" then height else 0, 0),
		amount = if type(amount) == "number" then amount else 0,
		seconds = if type(seconds) == "number" then seconds else 5,
		parts = {},
	}
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and CollectionService:HasTag(part, "SP_LandmarkMove") then
			table.insert(landmark.parts, { part = part, size = part.Size, frame = part.CFrame })
		end
	end
	return landmark
end

-- Everything grows around one common centre, so patches stay on their leaves.
local function updateLandmark(landmark: Landmark)
	if landmark.amount == 0 or calm or flatDistance(landmark.center, viewer) > LANDMARK_RADIUS then
		return
	end
	if clock < nextBreath then
		return
	end
	nextBreath = clock + (if low then BREATH_STEP * 2 else BREATH_STEP)
	local scale = 1 + landmark.amount * math.sin(clock / landmark.seconds * 2 * math.pi)
	for _, item in landmark.parts do
		item.part.Size = item.size * scale
		local position = landmark.center + (item.frame.Position - landmark.center) * scale
		move(item.part, CFrame.new(position) * item.frame.Rotation)
	end
end

-- Pip ------------------------------------------------------------------------

local function findPip(folder: Instance, known: PipRig?): PipRig?
	local kiosk = folder:FindFirstChild("Kiosk")
	local model = kiosk and kiosk:FindFirstChild("Pip")
	if model == nil or not model:IsA("Model") then
		return nil
	end
	if known and known.model == model and known.parts[1]:IsDescendantOf(model) then
		return known
	end
	local rig: PipRig = {
		model = model,
		pivot = model:GetPivot(),
		parts = {},
		offsets = {},
		isHead = {},
		eyes = {},
		yaw = 0,
		blinkAt = clock + 2,
		closed = false,
	}
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			table.insert(rig.parts, part)
			table.insert(rig.offsets, rig.pivot:ToObjectSpace(part.CFrame))
			table.insert(rig.isHead, part:GetAttribute("PipHead") == true)
			if part.Name == "EyeLeft" or part.Name == "EyeRight" then
				table.insert(rig.eyes, { part = part, size = part.Size })
			end
		end
	end
	return if #rig.parts > 0 then rig else nil
end

local function nearestPlayer(position: Vector3, radius: number): Vector3?
	local nearest: Vector3? = nil
	local best = radius
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			local distance = (root.Position - position).Magnitude
			if distance < best then
				best = distance
				nearest = root.Position
			end
		end
	end
	return nearest
end

local function updatePip(pip: PipRig, deltaTime: number)
	if flatDistance(pip.pivot.Position, viewer) > PIP_RADIUS then
		return
	end
	local friend = nearestPlayer(pip.pivot.Position, PIP_LOOK_RADIUS)
	local wanted = 0
	if friend then
		local look = pip.pivot.LookVector
		local turn = wrapAngle(yawTowards(pip.pivot.Position, friend) - math.atan2(-look.X, -look.Z))
		wanted = math.clamp(turn, -PIP_MAX_TURN, PIP_MAX_TURN)
	end
	pip.yaw += (wanted - pip.yaw) * ease(5, deltaTime)
	local height = if calm then 0 else math.sin(clock / PIP_BOB_SECONDS * 2 * math.pi) * PIP_BOB
	local body = pip.pivot * CFrame.new(0, height, 0)
	local head = body * CFrame.Angles(0, pip.yaw, 0)
	for index, part in pip.parts do
		move(part, (if pip.isHead[index] then head else body) * pip.offsets[index])
	end

	local closed = clock >= pip.blinkAt
	if clock >= pip.blinkAt + BLINK_SECONDS then
		pip.blinkAt = clock + random:NextNumber(3, 5)
		closed = false
	end
	if closed ~= pip.closed then
		pip.closed = closed
		for _, eye in pip.eyes do
			eye.part.Size = if closed then Vector3.new(eye.size.X, eye.size.Y * 0.15, eye.size.Z) else eye.size
		end
	end
end

-- Giant flowers in front of the camera ------------------------------------------

local function findGiants(folder: Instance): { Model }
	local giants: { Model } = {}
	for _, instance in CollectionService:GetTagged("SP_Sway") do
		if instance:IsA("Model") and instance:GetAttribute("Turn") == true and instance:IsDescendantOf(folder) then
			table.insert(giants, instance)
		end
	end
	return giants
end

local function clearGiant(giant: Model, wanted: number, change: number)
	for _, part in giant:GetChildren() do
		if part:IsA("BasePart") and part.LocalTransparencyModifier ~= wanted then
			local now = part.LocalTransparencyModifier
			part.LocalTransparencyModifier = now + math.clamp(wanted - now, -change, change)
		end
	end
end

local function updateGiants(giants: { Model })
	local camera = workspace.CurrentCamera
	if camera == nil or clock < nextGiant then
		return
	end
	nextGiant = clock + GIANT_STEP
	local eye = camera.CFrame.Position
	for _, giant in giants do
		local head = giant:FindFirstChild("Head")
		local near = head ~= nil and head:IsA("BasePart") and (head.Position - eye).Magnitude < GIANT_NEAR
		clearGiant(giant, if near then GIANT_CLEAR else 0, GIANT_CHANGE)
	end
end

-- Bubbles, rain bubbles and fluff ----------------------------------------------

local popCarrier: Part? = nil
local popEmitter: ParticleEmitter? = nil
local shadow: Part? = nil -- somebody small inside the big bubble

local function pop(position: Vector3, count: number)
	local carrier, emitter = popCarrier, popEmitter
	if carrier == nil or emitter == nil then
		local created = Fx.carrier("BubblePop")
		local sparks = Fx.emitter("Drops", created, {
			texture = nil,
			size = 0.35,
			lifetime = 0.5,
			speed = 7,
			gravity = 10,
			glow = 0.5,
			fade = 0.1,
		})
		sparks.Color = ColorSequence.new(BUBBLE)
		carrier, emitter = created, sparks
		popCarrier, popEmitter = created, sparks
	end
	(carrier :: Part).Position = position;
	(emitter :: ParticleEmitter):Emit(half(count))
end

local function countKind(kind: FloaterKind): number
	local count = 0
	for _, floater in floaters do
		if floater.kind == kind then
			count += 1
		end
	end
	return count
end

local LOOKS: { [string]: { color: Color3, transparency: number, reflectance: number } } = {
	rise = { color = BUBBLE, transparency = 0.55, reflectance = 0.1 },
	big = { color = BUBBLE, transparency = 0.6, reflectance = 0.1 },
	fall = { color = rgb(236, 214, 255), transparency = 0.55, reflectance = 0.1 },
	fluff = { color = rgb(255, 196, 204), transparency = 0.1, reflectance = 0 },
}

local function addFloater(kind: FloaterKind, position: Vector3, diameter: number, speed: number, life: number, floor: number)
	local part = table.remove(sparePool) or Fx.ball("Floater", 1, BUBBLE, Enum.Material.SmoothPlastic)
	local look = LOOKS[kind]
	part.Color = look.color
	part.Transparency = look.transparency
	part.Reflectance = look.reflectance
	part.Size = Vector3.one * diameter * 0.2
	part.Position = position
	part.Parent = Fx.folder()
	table.insert(floaters, {
		kind = kind,
		part = part,
		position = position,
		diameter = diameter,
		speed = speed,
		phase = random:NextNumber(0, 2 * math.pi),
		age = 0,
		life = life,
		floor = floor,
		landed = nil,
	})
end

local function removeFloater(index: number)
	local floater = floaters[index]
	local figure = shadow
	if floater.kind == "big" and figure then
		figure.Parent = nil
	end
	floater.part.Parent = nil
	table.insert(sparePool, floater.part)
	floaters[index] = floaters[#floaters]
	floaters[#floaters] = nil
end

local function clearFloaters()
	for index = #floaters, 1, -1 do
		removeFloater(index)
	end
end

-- Moves one floater. Returns true when it is over.
local function stepFloater(floater: Floater, deltaTime: number): boolean
	floater.age += deltaTime
	local drift = if calm then 0 else math.sin(floater.age * 1.3 + floater.phase)
	local sideways = Vector3.new(drift, 0, math.cos(floater.age * 0.9 + floater.phase) * math.abs(drift)) * 0.6 * deltaTime
	if floater.kind == "fall" then
		local rest = floater.floor + floater.diameter / 2
		local landed = floater.landed
		if landed == nil then
			floater.position += sideways * 2 - Vector3.new(0, floater.speed * deltaTime, 0)
			if floater.position.Y <= rest then
				floater.landed = floater.age
			end
		else
			local since = floater.age - landed
			local hop = if calm then 0 else math.abs(math.sin(since * 5)) * 1.6 * math.max(0, 1 - since / RAIN_REST)
			floater.position = Vector3.new(floater.position.X, rest + hop, floater.position.Z)
			if since >= RAIN_REST then
				return true
			end
		end
	else
		floater.position += sideways + Vector3.new(0, floater.speed * deltaTime, 0)
		if floater.position.Y < floater.floor then
			return true
		end
	end
	local grown = math.min(floater.age / 0.6, 1)
	if grown < 1 or floater.part.Size.X < floater.diameter then
		floater.part.Size = Vector3.one * floater.diameter * (0.2 + 0.8 * grown)
	end
	move(floater.part, CFrame.new(floater.position))
	return floater.age >= floater.life
end

local function updateFloaters(deltaTime: number)
	for index = #floaters, 1, -1 do
		local floater = floaters[index]
		local over = stepFloater(floater, deltaTime)
		local touched = hasBody
			and floater.kind ~= "fluff"
			and (floater.position - viewer).Magnitude < floater.diameter / 2 + POP_DISTANCE
		if touched then
			AudioController.play("catch.land", { volume = 0.4, speed = 1.4 })
		end
		if over or touched then
			if floater.kind ~= "fluff" then
				pop(floater.position, if floater.kind == "big" then 16 else 6)
			end
			removeFloater(index)
		elseif floater.kind == "big" and shadow then
			local wobble = CFrame.Angles(0, floater.age, math.sin(floater.age * 3) * 0.2)
			move(shadow :: Part, CFrame.new(floater.position - Vector3.new(0, 0.3, 0)) * wobble)
		end
	end
end

-- Drifting glass bubbles ---------------------------------------------------------

local function findDrifters(folder: Instance, known: { Drifter }): { Drifter }
	local drifters: { Drifter } = {}
	for _, part in CollectionService:GetTagged("SP_DriftBubble") do
		if not part:IsA("BasePart") or not part:IsDescendantOf(folder) then
			continue
		end
		local drifter: Drifter? = nil
		for _, old in known do
			if old.part == part then
				drifter = old
			end
		end
		if drifter == nil then
			local low, high = part:GetAttribute("DriftLow"), part:GetAttribute("DriftHigh")
			if type(low) ~= "number" or type(high) ~= "number" or high <= low then
				continue
			end
			drifter = {
				part = part,
				home = part.CFrame,
				size = part.Size,
				low = low,
				high = high,
				phase = part.Position.X + part.Position.Z, -- any fixed number that differs
				shown = 1,
			}
		end
		table.insert(drifters, drifter :: Drifter)
	end
	return drifters
end

-- The height follows from the clock alone, so every bubble returns to its place after a pause.
local function updateDrifters(drifters: { Drifter })
	for _, drifter in drifters do
		local home = drifter.home.Position
		if flatDistance(home, viewer) > DRIFT_RADIUS then
			continue
		end
		local height, sideways, shown = home.Y, Vector3.zero, 1
		if not calm then
			height = drifter.low + (home.Y - drifter.low + clock * DRIFT_SPEED) % (drifter.high - drifter.low)
			sideways = Vector3.new(math.sin(clock * 0.31 + drifter.phase), 0, math.cos(clock * 0.23 + drifter.phase)) * 0.8
			shown = math.clamp(math.min(height - drifter.low, drifter.high - height) / DRIFT_FADE, 0.05, 1)
		end
		if shown ~= drifter.shown then
			drifter.shown = shown
			drifter.part.Size = drifter.size * shown
		end
		move(drifter.part, CFrame.new(home.X, height, home.Z) + sideways)
	end
end

local function nearVents(vents: { BasePart }): { BasePart }
	local list: { BasePart } = {}
	for _, vent in vents do
		if vent.Parent and flatDistance(vent.Position, viewer) < BUBBLE_RADIUS then
			table.insert(list, vent)
		end
	end
	return list
end

local function spawnFromVents(site: Scene, life: SiteLife)
	if clock < nextBubble and clock < nextBigBubble then
		return
	end
	local vents = nearVents(site.vents)
	if #vents == 0 then
		nextBubble = math.max(nextBubble, clock + 1)
		nextBigBubble = math.max(nextBigBubble, clock + 1)
		return
	end
	local vent = vents[random:NextInteger(1, #vents)]
	local mouth = vent.Position + Vector3.new(0, vent.Size.Y / 2, 0)
	if clock >= nextBubble then
		nextBubble = clock + BUBBLE_EVERY * random:NextNumber(0.6, 1.5)
		if countKind("rise") < half(life.bubbles) then
			addFloater("rise", mouth, random:NextNumber(0.8, 2.4), 1.5, random:NextNumber(7, 11), -math.huge)
		end
	end
	if clock >= nextBigBubble then
		nextBigBubble = clock + BIG_BUBBLE_EVERY
		if countKind("big") == 0 then
			local figure: Part = shadow or Fx.egg("BubbleGuest", Vector3.new(1.5, 1.8, 1.4), rgb(74, 62, 112), Enum.Material.SmoothPlastic)
			figure.Transparency = 0.35
			figure.Parent = Fx.folder()
			shadow = figure
			addFloater("big", mouth, 4.4, 1.7, 5, -math.huge)
		end
	end
end

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.FilterDescendantsInstances = { workspace.Terrain :: Instance }

local function spawnRainBubble()
	if clock < nextRainBubble or countKind("fall") >= half(RAIN_BUBBLES) then
		return
	end
	nextRainBubble = clock + RAIN_EVERY
	local angle, distance = random:NextNumber(0, 2 * math.pi), RAIN_RADIUS * math.sqrt(random:NextNumber(0.02, 1))
	local from = viewer + Vector3.new(math.sin(angle) * distance, RAIN_HEIGHT, math.cos(angle) * distance)
	local hit = workspace:Raycast(from, Vector3.new(0, -100, 0), groundParams)
	if hit then
		addFloater("fall", from, random:NextNumber(2, 4), random:NextNumber(4, 7), 20, hit.Position.Y)
	end
end

local function dropFluff(landmark: Landmark)
	if #landmark.parts == 0 or flatDistance(landmark.center, viewer) > LANDMARK_RADIUS then
		return
	end
	local side = random:NextNumber(-0.7, 0.7)
	local from = landmark.pivot * CFrame.Angles(0, side, 0) * Vector3.new(0, 18, -14)
	addFloater("fluff", from, 1, -1.5, FLUFF_SECONDS, landmark.pivot.Position.Y - 2)
end

-- Air: pollen by day, fireflies by night, bubble rain -------------------------

local air: ParticleEmitter? = nil
local rain: ParticleEmitter? = nil
local AIR_SIZE = Vector3.new(40, 8, 40)
local RAIN_SIZE = Vector3.new(60, 1, 60)

local function boxEmitter(name: string, size: Vector3): ParticleEmitter
	local carrier = Fx.carrier(name)
	carrier.Size = size
	local emitter = Fx.emitter(name, carrier, {
		texture = nil,
		size = 0.25,
		lifetime = 5,
		speed = 0.5,
		gravity = 0,
		glow = 0.5,
		fade = 0,
	})
	emitter.Shape = Enum.ParticleEmitterShape.Box
	emitter.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	emitter.Drag = 0
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.2, 0.15),
		NumberSequenceKeypoint.new(0.8, 0.15),
		NumberSequenceKeypoint.new(1, 1),
	})
	return emitter
end

local function setAir(life: SiteLife?)
	if life == nil then
		if air then
			air.Rate = 0
		end
		return
	end
	local emitter: ParticleEmitter = air or boxEmitter("Air", AIR_SIZE)
	air = emitter
	local look = if night then life.nightAir else life.dayAir
	emitter.Color = ColorSequence.new(look.color)
	emitter.Size = NumberSequence.new(look.size)
	emitter.LightEmission = look.glow
	emitter.LightInfluence = if night then 0 else 0.6
	emitter.Lifetime = NumberRange.new(look.lifetime * 0.8, look.lifetime)
	emitter.Acceleration = Vector3.new(0, look.rise * 0.2, 0)
	emitter.Rate = half(look.rate)
end

local function setRain(on: boolean)
	if not on then
		if rain then
			rain.Rate = 0
		end
		return
	end
	local emitter: ParticleEmitter = rain or boxEmitter("BubbleRain", RAIN_SIZE)
	if rain == nil then
		emitter.EmissionDirection = Enum.NormalId.Bottom
		emitter.SpreadAngle = Vector2.new(12, 12)
		emitter.Speed = NumberRange.new(4, 6)
		emitter.Lifetime = NumberRange.new(7)
		emitter.Color = ColorSequence.new(rgb(226, 214, 255), rgb(190, 236, 255))
		emitter.Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1.1, 0.5),
			NumberSequenceKeypoint.new(1, 1.1, 0.5),
		})
		rain = emitter
	end
	emitter.Rate = half(24)
end

local function followAir()
	if air and air.Rate > 0 then
		move(air.Parent :: BasePart, CFrame.new(viewer + Vector3.new(0, 3, 0)))
	end
	local camera = workspace.CurrentCamera
	if rain and rain.Rate > 0 and camera then
		move(rain.Parent :: BasePart, CFrame.new(camera.CFrame.Position + Vector3.new(0, RAIN_HEIGHT, 0)))
	end
end

-- Rainbow behind the landmark while it rains -----------------------------------

local rainbow: { Beam } = {}
local rainbowCarrier: Part? = nil
local rainbowFade = 0
local rainbowShown = -1

local function buildRainbow()
	local carrier = Fx.carrier("Rainbow")
	rainbowCarrier = carrier
	for index, color in RAINBOW do
		local radius = RAINBOW_RADIUS - (index - 1) * RAINBOW_WIDTH * 0.95
		local left, right = Instance.new("Attachment"), Instance.new("Attachment")
		-- Both ends point straight up; 4/3 of the radius makes the curve a half circle.
		left.CFrame = CFrame.new(-radius, 0, 0) * CFrame.Angles(0, 0, math.rad(90))
		right.CFrame = CFrame.new(radius, 0, 0) * CFrame.Angles(0, 0, math.rad(-90))
		left.Parent = carrier
		right.Parent = carrier
		local beam = Fx.beam(left, right)
		beam.CurveSize0 = radius * 4 / 3
		beam.CurveSize1 = radius * 4 / 3
		beam.Segments = 40
		beam.Width0 = RAINBOW_WIDTH
		beam.Width1 = RAINBOW_WIDTH
		beam.LightEmission = 0.5
		beam.Color = ColorSequence.new(color)
		beam.Parent = carrier
		table.insert(rainbow, beam)
	end
end

local function updateRainbow(site: Scene?, deltaTime: number)
	local landmark = if site then site.landmark else nil
	local wanted = if weather == "bubble_rain" and landmark ~= nil then 1 else 0
	if wanted == 0 and rainbowFade == 0 then
		return
	end
	if site and landmark and rainbowFade == 0 then
		if rainbowCarrier == nil then
			buildRainbow()
		end
		local spawnPart = site.folder:FindFirstChild("Spawn")
		local target = landmark.pivot.Position
		local eye = if spawnPart and spawnPart:IsA("BasePart") then spawnPart.Position else viewer
		local away = Vector3.new(target.X - eye.X, 0, target.Z - eye.Z)
		away = if away.Magnitude > 1 then away.Unit else -Vector3.zAxis
		local center = target + away * RAINBOW_BEHIND - Vector3.new(0, RAINBOW_SINK, 0);
		(rainbowCarrier :: Part).CFrame = CFrame.lookAt(center, center + away)
	end
	rainbowFade = math.clamp(rainbowFade + (if wanted == 1 then deltaTime else -deltaTime) / 4, 0, 1)
	if math.abs(rainbowFade - rainbowShown) > 0.04 or rainbowFade == 0 or rainbowFade == 1 then
		if rainbowFade ~= rainbowShown then
			rainbowShown = rainbowFade
			local clear = 1 - (1 - RAINBOW_CLEAR) * rainbowFade
			for _, beam in rainbow do
				beam.Enabled = rainbowFade > 0
				beam.Transparency = NumberSequence.new(clear)
			end
		end
	end
end

-- Puffbees -------------------------------------------------------------------

local function setBees(count: number)
	while #bees < count do
		local index = #bees + 1
		local color = if index % 2 == 0 then rgb(255, 224, 232) else rgb(214, 190, 255)
		local body = Fx.ball("PuffbeeBody", 0.5, color, Enum.Material.SmoothPlastic)
		local head = Fx.ball("PuffbeeHead", 0.35, rgb(255, 250, 244), Enum.Material.SmoothPlastic)
		body.Parent = Fx.folder()
		head.Parent = Fx.folder()
		table.insert(bees, {
			body = body,
			head = head,
			phase = index * 1.7,
			speed = random:NextNumber(0.5, 0.8),
			reach = random:NextNumber(6, 11),
			height = random:NextNumber(2.5, 6),
			dodge = Vector3.zero,
		})
	end
	while #bees > count do
		local bee = table.remove(bees) :: Bee
		bee.body:Destroy()
		bee.head:Destroy()
	end
end

-- A lying eight, turned a little for every bee.
local function beeOffset(bee: Bee, time: number): Vector3
	local t = time * bee.speed + bee.phase
	local along, across = math.sin(t) * bee.reach, math.sin(2 * t) * bee.reach * 0.45
	local cos, sin = math.cos(bee.phase), math.sin(bee.phase)
	return Vector3.new(along * cos - across * sin, bee.height + math.sin(t * 3) * 0.5, along * sin + across * cos)
end

local function updateBees(center: Vector3, deltaTime: number)
	for _, bee in bees do
		local position = center + beeOffset(bee, clock)
		local wanted = Vector3.zero
		local gap = position - viewer
		if hasBody and gap.Magnitude < BEE_SHY and gap.Magnitude > 0.1 then
			wanted = gap.Unit * (BEE_SHY - gap.Magnitude) + Vector3.yAxis
		end
		bee.dodge = bee.dodge:Lerp(wanted, ease(4, deltaTime))
		position += bee.dodge
		local ahead = center + beeOffset(bee, clock + 0.1) + bee.dodge
		local direction = if (ahead - position).Magnitude > 0.01 then (ahead - position).Unit else Vector3.xAxis
		move(bee.body, CFrame.new(position))
		move(bee.head, CFrame.new(position + direction * 0.34))
	end
end

-- Eyes in the burrow ----------------------------------------------------------

local eyes: { Part } = {}
local eyesFrom = -math.huge

local function updateEyes(spotId: string)
	if clock >= nextEyes then
		nextEyes = clock + EYES_EVERY
		-- Never while the player is in the ring: then the real aliens come out here.
		if SpotController.getCurrent() ~= spotId and SpotController.getAnchor(spotId) then
			eyesFrom = clock
		end
	end
	local since = clock - eyesFrom
	local anchor = if since < EYES_SECONDS then SpotController.getAnchor(spotId) else nil
	if anchor == nil then
		for _, eye in eyes do
			eye.Parent = nil
		end
		return
	end
	if #eyes == 0 then
		for _ = 1, 2 do
			table.insert(eyes, Fx.egg("BurrowEye", Vector3.new(0.45, 0.7, 0.3), rgb(255, 250, 244), Enum.Material.Neon))
		end
	end
	local rise = math.min(math.sin(since / EYES_SECONDS * math.pi) * 1.6, 1)
	for index, eye in eyes do
		eye.Parent = Fx.folder()
		move(eye, anchor * CFrame.new(if index == 1 then -0.45 else 0.45, -0.3 + rise * 0.9, 0))
	end
end

-- Catch spot markers -----------------------------------------------------------

local function childOf(parent: Instance, name: string, className: string): any
	local child = parent:FindFirstChild(name)
	return if child and child:IsA(className) then child else nil
end

local function columnsOf(carrier: Instance): { Column }
	local columns: { Column } = {}
	for _, child in carrier:GetChildren() do
		if child:IsA("Beam") then
			table.insert(columns, { beam = child, look = child.Transparency })
		end
	end
	return columns
end

-- `fade` 0 = as Kit built it, 1 = gone.
local function fadeColumns(marker: Marker, fade: number)
	for _, column in marker.columns do
		local points: { NumberSequenceKeypoint } = {}
		for _, point in column.look.Keypoints do
			table.insert(points, NumberSequenceKeypoint.new(point.Time, point.Value + (1 - point.Value) * fade))
		end
		column.beam.Transparency = NumberSequence.new(points)
		column.beam.Enabled = fade < 1
	end
end

local function findMarkers(siteId: string, known: { Marker }): { Marker }
	local markers: { Marker } = {}
	local site = Sites.byId[siteId]
	for _, spotId in if site then site.spots else {} do
		local spot = SpotController.getSpot(spotId)
		local model = spot and spot.zone.Parent
		local carrier = model and model:FindFirstChild("Beacon")
		if model == nil or carrier == nil or not carrier:IsA("BasePart") then
			continue
		end
		local dashes: { BasePart } = {}
		local ring = model:FindFirstChild("Ring")
		for _, dash in if ring then ring:GetChildren() else {} do
			if dash:IsA("BasePart") then
				table.insert(dashes, dash)
			end
		end
		local marker: Marker? = nil
		for _, old in known do
			if old.carrier == carrier then
				marker = old
			end
		end
		if marker == nil then
			local light = childOf(carrier, "SpotLight", "Light")
			marker = {
				id = spotId,
				carrier = carrier,
				columns = columnsOf(carrier),
				symbol = childOf(carrier, "Symbol", "BillboardGui"),
				nameTag = childOf(carrier, "NameTag", "BillboardGui"),
				light = light,
				lightBase = if light then light.Brightness else 1,
				dashes = {},
				dashColor = Color3.new(1, 1, 1),
				dashNight = Color3.new(1, 1, 1),
				fade = 0,
				lit = true, -- the idle look has to be applied once
			}
		end
		local current = marker :: Marker
		if current.fade == 0 then -- some may stream in after their carrier; now all have the look Kit gave them
			current.columns = columnsOf(carrier)
		end
		if #dashes ~= #current.dashes then -- the ring streams in piece by piece
			table.sort(dashes, function(a: BasePart, b: BasePart): boolean
				return a.Name < b.Name
			end)
			if #current.dashes == 0 then -- nothing is painted yet, so this is the colour Kit gave them
				current.dashColor = dashes[1].Color
				local nightColor = dashes[1]:GetAttribute("NightColor")
				current.dashNight = if typeof(nightColor) == "Color3" then nightColor else current.dashColor
			end
			current.dashes = dashes
			current.lit = true
		end
		table.insert(markers, current)
	end
	return markers
end

local function paintRing(marker: Marker, inside: boolean)
	local dark = night or weather ~= nil
	local base = if dark then marker.dashNight else marker.dashColor
	if not inside then
		if marker.lit then
			marker.lit = false
			for _, dash in marker.dashes do
				dash.Transparency = RING_IDLE
				dash.Color = base
			end
		end
		return
	end
	marker.lit = true
	local white = Color3.new(1, 1, 1)
	for index, dash in marker.dashes do
		local shine = 0.5
		if not calm then
			-- Two bright spots run around; the parts themselves stand still.
			local place = (index / #marker.dashes * 2 - clock * 0.35) % 1
			shine = math.max(0, 1 - math.abs(place - 0.5) * 3)
		end
		dash.Transparency = 0
		dash.Color = base:Lerp(white, (0.15 + shine * 0.45) * (if dark then 0.6 else 1))
	end
end

-- The spot the guide arrow points at right now. The arrow lies on top of the star there.
local function guidedSpot(): string?
	local target = if GuideController.isRunning() then GuideController.getTarget() else nil
	return if target and target.kind == "spot" then target.id else nil
end

local function updateMarkers(markers: { Marker }, deltaTime: number)
	local paint = clock >= nextMarker
	if paint then
		nextMarker = clock + MARKER_STEP
	end
	local guided = guidedSpot()
	local camera = workspace.CurrentCamera
	local pixels = if camera and camera.ViewportSize.Y < LOW_SCREEN then SYMBOL_SIZE_LOW else SYMBOL_SIZE
	for _, marker in markers do
		local inside = SpotController.getCurrent() == marker.id
		local before = marker.fade
		marker.fade = math.clamp(before + (if inside then deltaTime else -deltaTime) / 0.5, 0, 1)
		if marker.fade ~= before then
			fadeColumns(marker, marker.fade)
		end
		for _, column in marker.columns do
			column.beam.Brightness = if weather then 1.3 else 1
		end
		if marker.symbol then
			local far = flatDistance(marker.carrier.Position, viewer) > SYMBOL_HIDE
			marker.symbol.Enabled = far and not inside and marker.id ~= guided
			marker.symbol.Size = UDim2.fromOffset(pixels, pixels)
		end
		if marker.nameTag then
			marker.nameTag.Enabled = not inside -- in the ring it would hang behind the catch buttons
		end
		if marker.light then
			marker.light.Brightness = marker.lightBase * (1 + 0.6 * marker.fade)
		end
		if paint then
			paintRing(marker, inside)
		end
	end
end

-- Back to the look Kit built, for a spot that is no longer watched (flight, streaming).
local function restoreMarker(marker: Marker)
	marker.fade = 0
	marker.lit = true
	paintRing(marker, false)
	fadeColumns(marker, 0)
	if marker.nameTag then
		marker.nameTag.Enabled = true
	end
	if marker.light then
		marker.light.Brightness = marker.lightBase
	end
end

-- Finding things ---------------------------------------------------------------

local function updateViewer()
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	hasBody = false
	if root and root:IsA("BasePart") then
		viewer = root.Position
		hasBody = true
		return
	end
	local camera = workspace.CurrentCamera
	if camera then
		viewer = camera.CFrame.Position
	end
end

local function findScene(): Scene?
	local siteId = State.getSite()
	local site = Sites.byId[siteId]
	local world = workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild(siteId)
	if site == nil or folder == nil or flatDistance(site.origin, viewer) > SITE_RADIUS then
		return nil
	end
	local old = if scene and scene.folder == folder then scene else nil
	local vents: { BasePart } = {}
	for _, vent in CollectionService:GetTagged("SP_BubbleVent") do
		if vent:IsA("BasePart") and vent:IsDescendantOf(folder) then
			table.insert(vents, vent)
		end
	end
	return {
		siteId = siteId,
		folder = folder,
		life = LIFE[siteId],
		vents = vents,
		landmark = findLandmark(folder, if old then old.landmark else nil),
		pip = findPip(folder, if old then old.pip else nil),
		markers = findMarkers(siteId, if old then old.markers else {}),
		drifters = findDrifters(folder, if old then old.drifters else {}),
		giants = findGiants(folder),
	}
end

-- The spot whose surroundings the bees like, while the player is near and it is day.
local function beeCenter(site: Scene?): Vector3?
	local life = if site then site.life else nil
	local spotId = if life then life.beeSpot else nil
	local anchor = if spotId and not night then SpotController.getAnchor(spotId) else nil
	if anchor and flatDistance(anchor.Position, viewer) < BEE_RADIUS then
		return anchor.Position
	end
	return nil
end

local function readQuality()
	slowMachine = if slowMachine then frameTime > FAST_FRAME else frameTime > SLOW_FRAME
	local good, level = pcall(function(): number
		return UserSettings():GetService("UserGameSettings").SavedQualityLevel.Value
	end)
	low = slowMachine or (good and level >= 1 and level <= LOW_LEVEL)
	calm = Motion.isReduced()
end

-- What was measured from the world must find it unchanged when the player comes back.
local function putBack(site: Scene)
	for _, item in if site.landmark then site.landmark.parts else {} do
		item.part.Size = item.size
		move(item.part, item.frame)
	end
	for _, drifter in site.drifters do
		drifter.part.Size = drifter.size
		move(drifter.part, drifter.home)
	end
	for _, giant in site.giants do
		clearGiant(giant, 0, 1)
	end
end

local function scan()
	readQuality()
	local found = findScene()
	if (if scene then scene.folder else nil) ~= (if found then found.folder else nil) then
		clearFloaters() -- nothing travels along to another site
		if scene then
			putBack(scene)
		end
	end
	for _, marker in if scene then scene.markers else {} do
		if found == nil or table.find(found.markers, marker) == nil then
			restoreMarker(marker)
		end
	end
	scene = found
	choosePlants(found)
	local life = if found then found.life else nil
	setAir(life)
	setRain(found ~= nil and weather == "bubble_rain")
	beeHome = beeCenter(found)
	setBees(if life and beeHome then half(life.puffbees) else 0)
end

-- Every frame ------------------------------------------------------------------

local function updateScene(site: Scene, deltaTime: number)
	updateMarkers(site.markers, deltaTime)
	updateDrifters(site.drifters)
	updateGiants(site.giants)
	if site.pip then
		updatePip(site.pip, deltaTime)
	end
	local landmark = site.landmark
	if landmark then
		updateLandmark(landmark)
		if clock >= nextFluff then
			nextFluff = clock + FLUFF_EVERY
			dropFluff(landmark)
		end
	end
	if clock >= nextWiggle then
		nextWiggle = clock + WIGGLE_EVERY
		wiggleOne()
	end
	if weather == "bubble_rain" then
		spawnRainBubble()
	end
	local life = site.life
	if life then
		spawnFromVents(site, life)
		if life.burrowSpot then
			updateEyes(life.burrowSpot)
		end
	end
	if beeHome then
		updateBees(beeHome, deltaTime)
	end
end

local function onFrame(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	frameTime += (step - frameTime) * 0.02
	updateViewer()
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan()
	end
	if scene then
		updateScene(scene, step)
	end
	updatePlants(step)
	updateFloaters(step)
	updateRainbow(scene, step)
	followAir()
	if #moveParts > 0 then
		workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveFrames)
	end
end

local function onMood(mood: LightingController.Mood)
	night = mood.night
	weather = mood.weather
	nextScan = 0 -- air, rain and bees follow in the next frame
	for _, marker in if scene then scene.markers else {} do
		marker.lit = true -- the ring has other colours at night
	end
	for _, part in CollectionService:GetTagged("SP_Glow") do
		applyGlow(part)
	end
end

function AmbientController.start()
	if started then
		return
	end
	started = true
	CollectionService:GetInstanceAddedSignal("SP_Glow"):Connect(applyGlow)
	CollectionService:GetInstanceRemovedSignal("SP_Glow"):Connect(function(part: Instance)
		glowing[part :: BasePart] = nil
	end)
	LightingController.moodChanged:Connect(onMood)
	onMood(LightingController.getMood())
	RunService.PreRender:Connect(onFrame)
end

return AmbientController
