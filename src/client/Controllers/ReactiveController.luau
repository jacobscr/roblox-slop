--!strict
-- Small things that answer to people: parts or models tagged "React" with the attribute Kind.
--   flower  turns its face to the nearest player        bell     rings and swings when touched
--   bubble  pops and grows back                         lily     dips under a player's feet
--   grass   bends away from whoever walks through       lantern  lights up at night, one after another
-- Client only. Only the nearest AWAKE_MAX things within AWAKE_RADIUS cost anything per frame.
-- Do not combine with SP_Sway or SP_Glow, those belong to the AmbientController.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local Cost = require(script.Parent.Parent.Util.Cost)
local Spring = require(script.Parent.Parent.Util.Spring)
local AudioController = require(script.Parent.AudioController)
local LightingController = require(script.Parent.LightingController)

type Kind = "flower" | "bell" | "bubble" | "lily" | "grass" | "lantern"

local TAG = "React"
local KINDS: { [string]: boolean } = { flower = true, bell = true, bubble = true, lily = true, grass = true, lantern = true }

local AWAKE_RADIUS = 55
local AWAKE_MAX = 36
local AWAKE_MAX_LOW = 18 -- reduced motion
local SCAN_SECONDS = 0.3
local PLAYERS_SECONDS = 0.1

local FLOWER_RANGE = 28
local FLOWER_TURN = math.rad(80)
local BELL_SWING = 7 -- start speed of the swing
local BELL_EVERY = 0.5
local BUBBLE_BACK = 6 -- seconds until a popped one grows again
local BUBBLE_GROW = 0.7
local LILY_DIP, LILY_TILT = 0.45, math.rad(5)
local GRASS_BEND = math.rad(34)
local GRASS_RUSTLE = 0.35 -- seconds between two rustles

local LANTERN_WAVE = 3 -- seconds in which all lanterns of a site go on
local LANTERN_LIGHTS = 4 -- real lights, only at the nearest ones
local LANTERN_LIGHT_RADIUS = 60
local LANTERN_COLOR = Color3.fromRGB(255, 226, 170)

type Rig = { parts: { BasePart }, offsets: { CFrame } }
type Thing = {
	kind: Kind,
	instance: PVInstance,
	pivot: CFrame,
	reach: number, -- half of the widest side
	height: number,
	rig: Rig?, -- only while awake
	spring: Spring.Spring,
	axis: Vector3, -- tilt axis of a swing or bend
	inside: boolean,
	quietUntil: number,
	goneSince: number?, -- popped bubble
	sizes: { Vector3 }?, -- bubble parts at full size
	resting: boolean, -- stands exactly where the world builder put it
	distance: number,
	phase: number,
}
type Lantern = {
	instance: Instance,
	parts: { { part: BasePart, material: Enum.Material, color: Color3 } },
	position: Vector3,
	on: boolean,
	switchAt: number,
}

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()

local ReactiveController = {}

local started = false
local clock = 0
local nextScan, nextPlayers, nextRustle = 0, 0, 0
local calm = false
local night = false
local viewer = Vector3.zero
local feet: Vector3? = nil -- of the local player
local things: { [Instance]: Thing } = {}
local awake: { Thing } = {}
local candidates: { Thing } = {}
local lanterns: { [Instance]: Lantern } = {}
local lanternOrder: { Lantern } = {}
local lights: { { carrier: Part, light: PointLight } } = {}
local people: { Vector3 } = {}
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}
local popCarrier: Part? = nil
local popEmitter: ParticleEmitter? = nil

local function wrapAngle(angle: number): number
	return (angle + math.pi) % (2 * math.pi) - math.pi
end

-- Poses all parts of a thing around its pivot.
local function poseAt(thing: Thing, frame: CFrame)
	local rig = thing.rig
	if rig == nil then
		return
	end
	for index, part in rig.parts do
		table.insert(moveParts, part)
		table.insert(moveFrames, frame * rig.offsets[index])
	end
end

local function rigOf(thing: Thing): Rig
	local rig: Rig = { parts = {}, offsets = {} }
	local function add(part: BasePart)
		table.insert(rig.parts, part)
		table.insert(rig.offsets, thing.pivot:ToObjectSpace(part.CFrame))
	end
	if thing.instance:IsA("BasePart") then
		add(thing.instance)
	end
	for _, part in thing.instance:GetDescendants() do
		if part:IsA("BasePart") then
			add(part)
		end
	end
	return rig
end

-- Horizontal distance from the player's feet, or math.huge when the height does not fit.
local function feetDistance(thing: Thing, below: number, above: number): number
	local position = feet
	if position == nil then
		return math.huge
	end
	local delta = position - thing.pivot.Position
	if delta.Y < -below or delta.Y > above then
		return math.huge
	end
	return math.sqrt(delta.X * delta.X + delta.Z * delta.Z)
end

-- Kinds ------------------------------------------------------------------------------------

local function nearestPerson(position: Vector3, range: number): Vector3?
	local best, bestDistance = nil :: Vector3?, range
	for _, person in people do
		local distance = (person - position).Magnitude
		if distance < bestDistance then
			best, bestDistance = person, distance
		end
	end
	return best
end

-- Returns true while something moves; a resting thing is not posed again.
local updaters: { [string]: (thing: Thing, deltaTime: number) -> boolean } = {}

function updaters.flower(thing: Thing, deltaTime: number): boolean
	local position = thing.pivot.Position
	local person = nearestPerson(position, FLOWER_RANGE)
	local target = 0
	if person then
		local look = thing.pivot.LookVector
		local wanted = math.atan2(position.X - person.X, position.Z - person.Z)
		target = math.clamp(wrapAngle(wanted - math.atan2(-look.X, -look.Z)), -FLOWER_TURN, FLOWER_TURN)
	end
	if math.abs(target - thing.spring.target) > 0.02 or person == nil then
		thing.spring.target = target
	end
	local yaw = Spring.step(thing.spring, deltaTime, calm)
	if math.abs(yaw - thing.spring.target) < 0.002 and math.abs(thing.spring.velocity) < 0.002 then
		if thing.resting then
			return false
		end
		thing.resting = true
	else
		thing.resting = false
	end
	poseAt(thing, CFrame.new(position) * CFrame.Angles(0, yaw, 0) * thing.pivot.Rotation)
	return true
end

-- The pivot of a bell is where it hangs.
function updaters.bell(thing: Thing, deltaTime: number): boolean
	local distance = feetDistance(thing, thing.height + 6, 3)
	local touching = distance < thing.reach + 1.8
	if touching and not thing.inside and clock >= thing.quietUntil then
		thing.quietUntil = clock + BELL_EVERY
		local away = thing.pivot.Position - (feet :: Vector3)
		local flat = Vector3.new(away.X, 0, away.Z)
		thing.axis = Vector3.yAxis:Cross(if flat.Magnitude > 0.05 then flat.Unit else Vector3.xAxis)
		thing.spring.velocity = -BELL_SWING * (if calm then 0.4 else 1) -- hangs, so the lower end swings away
		thing.resting = false
		local note = thing.instance:GetAttribute("Note") -- semitones
		local step = if type(note) == "number" then math.clamp(note, -12, 12) else 0
		AudioController.play("world.bell", { speed = 2 ^ (step / 12) })
	end
	thing.inside = touching
	if thing.resting then
		return false
	end
	local angle = Spring.step(thing.spring, deltaTime, false)
	if math.abs(angle) < 0.004 and math.abs(thing.spring.velocity) < 0.03 then
		thing.resting = true
		angle = 0
	end
	poseAt(thing, CFrame.new(thing.pivot.Position) * CFrame.fromAxisAngle(thing.axis, angle) * thing.pivot.Rotation)
	return true
end

local function setBubbleScale(thing: Thing, scale: number)
	local rig, sizes = thing.rig, thing.sizes
	if rig and sizes then
		for index, part in rig.parts do
			part.Size = sizes[index] * math.max(scale, 0.02)
		end
	end
end

function updaters.bubble(thing: Thing, _deltaTime: number): boolean
	local rig = thing.rig
	if rig == nil then
		return false
	end
	if thing.sizes == nil then
		local sizes: { Vector3 } = {}
		for _, part in rig.parts do
			table.insert(sizes, part.Size)
		end
		thing.sizes = sizes
	end
	local position = thing.pivot.Position
	local since = thing.goneSince
	if since then
		local grown = math.clamp((clock - since - BUBBLE_BACK) / BUBBLE_GROW, 0, 1)
		if grown > 0 then
			setBubbleScale(thing, grown)
		end
		if grown >= 1 then
			thing.goneSince = nil
		end
		return true
	end
	local bodyAt = feet
	if bodyAt and (bodyAt + Vector3.new(0, 2.6, 0) - position).Magnitude < thing.reach + 2.2 then
		thing.goneSince = clock
		setBubbleScale(thing, 0)
		local carrier, emitter = popCarrier, popEmitter
		if carrier and emitter then
			carrier.Position = position
			emitter:Emit(if calm then 4 else 9)
		end
		AudioController.play("world.pop", { speed = math.clamp(1.6 - thing.reach * 0.2, 0.7, 1.5) })
		return true
	end
	if not calm then
		poseAt(thing, thing.pivot + Vector3.new(0, math.sin(clock * 1.5 + thing.phase) * 0.25, 0))
	end
	return true
end

function updaters.lily(thing: Thing, deltaTime: number): boolean
	local distance = feetDistance(thing, 2, 2)
	local on = distance < thing.reach + 0.3
	if on ~= thing.inside then
		thing.inside = on
		thing.resting = false
		thing.spring.target = if on then 1 else 0
		if on then
			thing.spring.velocity += if calm then 0 else 5
			local toward = (feet :: Vector3) - thing.pivot.Position
			local flat = Vector3.new(toward.X, 0, toward.Z)
			thing.axis = Vector3.yAxis:Cross(if flat.Magnitude > 0.05 then flat.Unit else Vector3.xAxis)
			AudioController.play("world.splash")
		end
	end
	if thing.resting then
		return false
	end
	local dip = Spring.step(thing.spring, deltaTime, calm)
	if math.abs(dip - thing.spring.target) < 0.003 and math.abs(thing.spring.velocity) < 0.02 then
		thing.resting = true
	end
	local center = thing.pivot.Position - Vector3.new(0, dip * LILY_DIP, 0)
	poseAt(thing, CFrame.new(center) * CFrame.fromAxisAngle(thing.axis, dip * LILY_TILT) * thing.pivot.Rotation)
	return true
end

function updaters.grass(thing: Thing, deltaTime: number): boolean
	local reach = thing.reach + 1.6
	local distance = feetDistance(thing, 3, 3)
	local touching = distance < reach
	if touching then
		local away = thing.pivot.Position - (feet :: Vector3)
		local flat = Vector3.new(away.X, 0, away.Z)
		if flat.Magnitude > 0.1 then
			thing.axis = Vector3.yAxis:Cross(flat.Unit)
		end
		thing.spring.target = 1 - distance / reach * 0.6
		thing.resting = false
		if not thing.inside and clock >= nextRustle then
			nextRustle = clock + GRASS_RUSTLE
			AudioController.play("world.rustle", { volume = 0.5 })
		end
	else
		thing.spring.target = 0
	end
	thing.inside = touching
	if thing.resting then
		return false
	end
	local bend = Spring.step(thing.spring, deltaTime, calm)
	if not touching and math.abs(bend) < 0.004 and math.abs(thing.spring.velocity) < 0.03 then
		thing.resting = true
		bend = 0
	end
	poseAt(thing, CFrame.new(thing.pivot.Position) * CFrame.fromAxisAngle(thing.axis, bend * GRASS_BEND) * thing.pivot.Rotation)
	return true
end

-- Lanterns ----------------------------------------------------------------------------------

local function lightUp(lantern: Lantern, on: boolean)
	lantern.on = on
	local given = lantern.instance:GetAttribute("Glow")
	local color = if typeof(given) == "Color3" then given else LANTERN_COLOR
	for _, item in lantern.parts do
		item.part.Material = if on then Enum.Material.Neon else item.material
		item.part.Color = if on then color else item.color
	end
end

-- A wave from the player outwards looks like somebody walks around with a match.
local function planLanterns()
	for _, lantern in lanternOrder do
		if lantern.on ~= night then
			local distance = (lantern.position - viewer).Magnitude
			lantern.switchAt = clock + math.min(distance / 120, 1) * LANTERN_WAVE + random:NextNumber(0, 0.4)
		end
	end
end

local function updateLanterns()
	table.sort(lanternOrder, function(a: Lantern, b: Lantern): boolean
		return (a.position - viewer).Magnitude < (b.position - viewer).Magnitude
	end)
	local used = 0
	for _, lantern in lanternOrder do
		if lantern.on ~= night and clock >= lantern.switchAt then
			lightUp(lantern, night)
			if (lantern.position - viewer).Magnitude < 40 then
				AudioController.play("world.lantern", { volume = 0.5 })
			end
		end
		if lantern.on and used < LANTERN_LIGHTS and (lantern.position - viewer).Magnitude < LANTERN_LIGHT_RADIUS then
			used += 1
			local slot = lights[used]
			if slot == nil then
				local carrier = Fx.carrier("LanternLight")
				local light = Instance.new("PointLight")
				light.Range = 16
				light.Brightness = 0.9
				light.Shadows = false
				light.Parent = carrier
				slot = { carrier = carrier, light = light }
				lights[used] = slot
			end
			local color = lantern.instance:GetAttribute("Glow")
			slot.carrier.Position = lantern.position
			slot.light.Color = if typeof(color) == "Color3" then color else LANTERN_COLOR
			slot.light.Enabled = true
		end
	end
	for index = used + 1, #lights do
		lights[index].light.Enabled = false
	end
end

-- Finding things ----------------------------------------------------------------------------

local function boundsOf(instance: PVInstance): (CFrame, Vector3)
	if instance:IsA("Model") then
		return instance:GetBoundingBox()
	end
	local part = instance :: BasePart
	return part.CFrame, part.Size
end

local function registerLantern(instance: Instance)
	local lantern: Lantern = { instance = instance, parts = {}, position = Vector3.zero, on = false, switchAt = 0 }
	local function add(part: Instance)
		-- In a model only the parts called "Glow..." shine, the post stays as it is.
		if part:IsA("BasePart") and (part == instance or string.sub(part.Name, 1, 4) == "Glow") then
			table.insert(lantern.parts, { part = part, material = part.Material, color = part.Color })
			lantern.position = part.Position
		end
	end
	add(instance)
	for _, part in instance:GetDescendants() do
		add(part)
	end
	if #lantern.parts == 0 then
		warn(`[StarPals] lantern {instance:GetFullName()} has no part called "Glow"`)
		return
	end
	lanterns[instance] = lantern
	table.insert(lanternOrder, lantern)
end

local function register(instance: Instance)
	if things[instance] or lanterns[instance] or not instance:IsDescendantOf(workspace) or not instance:IsA("PVInstance") then
		return
	end
	local kind = instance:GetAttribute("Kind")
	if type(kind) ~= "string" or not KINDS[kind] then
		warn(`[StarPals] {instance:GetFullName()} has an unknown React Kind: {tostring(kind)}`)
		return
	end
	if kind == "lantern" then
		registerLantern(instance)
		return
	end
	local _, size = boundsOf(instance)
	local pivot = instance:GetPivot()
	local spring = Spring.new(0, 9, 0.35)
	if kind == "flower" then
		spring = Spring.new(0, 4, 0.7)
	elseif kind == "bell" then
		spring = Spring.new(0, 8, 0.09)
	elseif kind == "lily" then
		spring = Spring.new(0, 7, 0.3)
	end
	things[instance] = {
		kind = kind :: Kind,
		instance = instance,
		pivot = pivot,
		reach = math.max(size.X, size.Z) / 2,
		height = size.Y,
		rig = nil,
		spring = spring,
		axis = Vector3.xAxis,
		inside = false,
		quietUntil = 0,
		goneSince = nil,
		sizes = nil,
		resting = true,
		distance = math.huge,
		phase = (pivot.Position.X + pivot.Position.Z) % (2 * math.pi),
	}
end

local function unregister(instance: Instance)
	things[instance] = nil
	local lantern = lanterns[instance]
	if lantern then
		lanterns[instance] = nil
		local index = table.find(lanternOrder, lantern)
		if index then
			table.remove(lanternOrder, index)
		end
	end
	nextScan = 0
end

-- Back to how the world builder left it.
local function putToSleep(thing: Thing)
	poseAt(thing, thing.pivot)
	setBubbleScale(thing, 1)
	Spring.snap(thing.spring, 0)
	thing.goneSince = nil
	thing.sizes = nil
	thing.inside = false
	thing.resting = true
	thing.rig = nil
end

local function byDistance(a: Thing, b: Thing): boolean
	return a.distance < b.distance
end

local function scan()
	calm = Motion.isReduced()
	table.clear(candidates)
	for _, thing in things do
		thing.distance = (thing.pivot.Position - viewer).Magnitude
		if thing.distance < AWAKE_RADIUS + thing.reach then
			table.insert(candidates, thing)
		elseif thing.rig then
			putToSleep(thing)
		end
	end
	table.sort(candidates, byDistance)
	table.clear(awake)
	local limit = if calm then AWAKE_MAX_LOW else AWAKE_MAX
	for index, thing in candidates do
		if index <= limit then
			if thing.rig == nil then
				local rig = rigOf(thing)
				if #rig.parts > 0 then -- its parts may still be streaming in
					thing.rig = rig
				end
			end
			if thing.rig then
				table.insert(awake, thing)
			end
		elseif thing.rig then
			putToSleep(thing)
		end
	end
	updateLanterns()
end

local function updatePeople()
	table.clear(people)
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			table.insert(people, root.Position)
		end
	end
end

local function updateViewer()
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	feet = nil
	if root and root:IsA("BasePart") then
		viewer = root.Position
		feet = viewer - Vector3.new(0, 3, 0)
	else
		local camera = workspace.CurrentCamera
		if camera then
			viewer = camera.CFrame.Position
		end
	end
end

local function onFrame(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	updateViewer()
	if clock >= nextPlayers then
		nextPlayers = clock + PLAYERS_SECONDS
		updatePeople()
	end
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan()
	end
	for _, thing in awake do
		updaters[thing.kind](thing, step)
	end
	if #moveParts > 0 then
		workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveFrames)
	end
end

local function onMood(mood: LightingController.Mood)
	if mood.night ~= night then
		night = mood.night
		planLanterns()
	end
end

function ReactiveController.start()
	if started then
		return
	end
	started = true
	local carrier = Fx.carrier("ReactPop")
	local emitter = Fx.emitter("Drops", carrier, {
		texture = nil,
		size = 0.35,
		lifetime = 0.5,
		speed = 7,
		gravity = 10,
		glow = 0.5,
		fade = 0.1,
	})
	emitter.Color = ColorSequence.new(Color3.fromRGB(206, 240, 255))
	popCarrier, popEmitter = carrier, emitter
	CollectionService:GetInstanceAddedSignal(TAG):Connect(register)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(unregister)
	for _, instance in CollectionService:GetTagged(TAG) do
		register(instance)
	end
	LightingController.moodChanged:Connect(onMood)
	onMood(LightingController.getMood())
	RunService.PreRender:Connect(Cost.wrap("Reactive", onFrame))
end

return ReactiveController
