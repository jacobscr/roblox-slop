--!strict
-- Cheap motion everywhere in the open world, client only and without any value:
--   tag "SP_Move" on a part or model: turns, swings, bobs, flutters or circles for ever (attributes: Logic/Scenic)
--   tag "SwarmZone" on an invisible part: butterflies, fireflies, bubbles, jumping fish, petals or star sparrows
-- Only what is near is awake; one PreRender connection and one BulkMoveTo move everything.
-- Do not nest SP_Move, and do not combine it with SP_Sway, React or anything else that moves the same parts.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Scenic = require(Shared.Logic.Scenic)

local State = require(script.Parent.Parent.State)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local Cost = require(script.Parent.Parent.Util.Cost)

local rgb = Color3.fromRGB

-- Numbers ----------------------------------------------------------------------

local MOVE_TAG, ZONE_TAG = "SP_Move", "SwarmZone"
local COUNT_TAG = "SP_Moving" -- on the main part of every visible individual, for the measuring tool

local SCAN_SECONDS = 0.4
local MAX_MOVED_PARTS = 140
local MAX_SWARM = 90
local WAKES_PER_SCAN, BIRTHS_PER_SCAN = 24, 16 -- spreads the work after an arrival
local KEEP_RANGE = 1.12 -- awake things stay awake a little longer, so nothing flickers at the edge
local ZONE_RANGE = 110
local SETTLE_SECONDS = 3 -- a mover needs this long to reach its full strength

local LOW_LEVEL = 3 -- graphics levels 1..3 get half of everything
local SLOW_FRAME, FAST_FRAME = 1 / 35, 1 / 45

local FADE_STEPS = 5 -- transparency is only written when it reaches the next step
local SHOW_SECONDS = 0.8
-- The ground in a zone is at most this much above or below its middle. Water does not answer rays, so a low
-- floor also keeps butterflies from diving into a lake at the edge of their zone.
local GROUND_UP, GROUND_DOWN = 8, 4
local MAX_SPARE = 40 -- of every kind

local SHY = 6
local SIT_HEIGHT = 0.3
local POP_RANGE = 80
local BUBBLE_TOP, BUBBLE_SMALL, BUBBLE_BIG = 14, 0.5, 1.8
local PETAL_HEIGHT = 16
local FISH_DEPTH = 1.6
local SPLASH_SECONDS, SPLASH_DROPS, MAX_SPLASHES = 0.55, 8, 6

local BUTTERFLY = { rgb(255, 190, 214), rgb(196, 214, 255), rgb(255, 226, 168), rgb(214, 196, 255), rgb(190, 240, 214) }
local FIREFLY = { rgb(255, 240, 160), rgb(200, 255, 190) }
local FISH = { rgb(255, 178, 160), rgb(255, 214, 140), rgb(164, 206, 255), rgb(226, 178, 255) }
local PETAL = { rgb(255, 200, 220), rgb(255, 224, 236), rgb(240, 210, 255) }
local BIRD = { rgb(255, 236, 190), rgb(200, 216, 255), rgb(255, 208, 224) }
local BUBBLE = rgb(206, 240, 255)
local DARK = rgb(74, 62, 112)

-- State ------------------------------------------------------------------------

type Mover = {
	instance: PVInstance,
	spec: Scenic.MotionSpec,
	awake: boolean, -- the lists below are filled and the parts may stand elsewhere than at rest
	running: boolean, -- awake and within the budget; otherwise it waits in its current pose
	pivot: CFrame, -- at rest
	parts: { BasePart },
	offsets: { CFrame },
	rests: { CFrame },
	size: number, -- radius
	phase: number,
	time: number, -- own time, runs slower with reduced motion
	strength: number,
	at: number, -- clock of the last update
	place: Vector3, -- where it is now
	distance: number,
	partCount: number, -- 0 = not known yet
	index: number,
}
type Zone = {
	part: BasePart,
	spec: Scenic.ZoneSpec,
	center: Vector3,
	phase: number,
	turn: number, -- direction of a flock
	awake: boolean,
	kind: Scenic.SwarmKind?, -- right now
	wanted: number,
	living: number,
	distance: number,
}
type Rig = { kind: string, parts: { Part }, bases: { number }, scale: number, level: number }
type Critter = {
	zone: Zone,
	kind: Scenic.SwarmKind,
	rig: Rig?, -- a fish has one only while it jumps
	index: number,
	phase: number,
	at: number, -- clock of the last update
	time: number, -- own time; restarts with every life of a bubble, petal or jump
	life: number,
	shown: number,
	leaving: boolean,
	place: Vector3,
	origin: Vector3,
	speed: number,
	height: number,
	reach: number,
	yaw: number,
	ground: number,
	groundWanted: number,
	groundAt: number,
	dodge: Vector3,
	sitting: boolean,
	sit: number, -- 0 = in the air, 1 = on its seat
	seat: Vector3,
	nextAt: number,
	splashes: number,
}
type Splash = { rig: Rig, place: Vector3, from: number, scale: number }

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()

local ScenicController = {}

local started = false
local clock = 0
local frame = 0
local serial = 0
local frameTime = 1 / 60
local slow = false
local calm = false -- nothing fast: reduced motion or slow frames
local less = false -- half of everything: calm or low graphics
local pace = 1
local nextMoverScan, nextZoneScan = 0, SCAN_SECONDS / 2

local viewer = Vector3.zero -- character, or the camera while there is none
local hasBody = false
local eye = Vector3.zero
local look = -Vector3.zAxis

local movers: { [Instance]: Mover } = {}
local running: { Mover } = {}
local nearMovers: { Mover } = {}
local zones: { [Instance]: Zone } = {}
local nearZones: { Zone } = {}
local critters: { Critter } = {}
local splashes: { Splash } = {}
local spare: { [string]: { Rig } } = {}

local moveCount = 0
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}

local groundFolder: Instance? = nil
local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.RespectCanCollide = true

local function move(part: BasePart, target: CFrame)
	moveCount += 1
	moveParts[moveCount] = part
	moveFrames[moveCount] = target
end

local function rhythm(place: Vector3, size: number): number
	local offset = place - eye
	return Scenic.rhythm(offset.Magnitude, offset:Dot(look), size)
end

-- Share of the remaining way to go in this time.
local function ease(speed: number, elapsed: number): number
	return 1 - math.exp(-speed * elapsed)
end

local function towards(value: number, target: number, step: number): number
	return if value < target then math.min(target, value + step) else math.max(target, value - step)
end

-- Movers -----------------------------------------------------------------------

-- The part itself if it moves along with the model it is in.
local function movable(item: Instance): BasePart?
	return if item:IsA("BasePart") and item.Anchored and not item:HasTag(MOVE_TAG) then item else nil
end

local function addPart(mover: Mover, part: BasePart)
	local offset = mover.pivot:ToObjectSpace(part.CFrame)
	table.insert(mover.parts, part)
	table.insert(mover.offsets, offset)
	table.insert(mover.rests, part.CFrame)
	mover.size = math.max(mover.size, offset.Position.Magnitude + part.Size.Magnitude / 2)
end

-- Measures the rest pose. Everything has to stand at rest when this is called.
local function measure(mover: Mover)
	local instance = mover.instance
	mover.pivot = instance:GetPivot()
	mover.size = 0
	if instance:IsA("BasePart") then
		if instance.Anchored then
			addPart(mover, instance)
		end
	else
		for _, item in instance:GetDescendants() do
			local part = movable(item)
			if part then
				addPart(mover, part)
			end
		end
	end
	mover.partCount = #mover.parts
	mover.awake = mover.partCount > 0
end

-- Back to where the world builder put it, also for parts that have just streamed out: the same instance
-- may come back later.
local function putBack(mover: Mover)
	for index, part in mover.parts do
		part.CFrame = mover.rests[index]
	end
	table.clear(mover.parts)
	table.clear(mover.offsets)
	table.clear(mover.rests)
end

local function sleep(mover: Mover)
	putBack(mover)
	mover.awake = false
	mover.running = false
end

local function wake(mover: Mover)
	measure(mover)
	mover.phase = Scenic.phase(mover.pivot.Position)
	mover.time = 0
	mover.strength = 0
	mover.at = clock
	mover.place = mover.pivot.Position
	if mover.partCount > MAX_MOVED_PARTS then
		warn(`[StarPals] {mover.instance:GetFullName()} has too many parts to move`)
	end
end

-- A model may arrive before its parts, and parts may leave before their model.
local function isComplete(mover: Mover): boolean
	local instance = mover.instance
	if instance:IsA("BasePart") then
		return true
	end
	local index = 0
	for _, item in instance:GetDescendants() do
		local part = movable(item)
		if part then
			index += 1
			if mover.parts[index] ~= part then
				return false
			end
		end
	end
	return index == #mover.parts
end

local function byMoverDistance(a: Mover, b: Mover): boolean
	return a.distance < b.distance
end

local function scanMovers(folder: Instance?)
	table.clear(nearMovers)
	for _, mover in movers do
		if not mover.awake then
			mover.place = mover.instance:GetPivot().Position
		end
		local distance = (mover.place - viewer).Magnitude
		if mover.awake then -- a cloud may be far from its rest pose
			distance = math.min(distance, (mover.pivot.Position - viewer).Magnitude)
		end
		mover.distance = distance
		local range = mover.spec.range * (if mover.awake then KEEP_RANGE else 1)
		if folder and distance <= range and mover.instance:IsDescendantOf(folder) then
			if mover.awake and not isComplete(mover) then
				putBack(mover)
				measure(mover)
			end
			table.insert(nearMovers, mover)
		elseif mover.awake then
			sleep(mover)
		end
	end
	table.sort(nearMovers, byMoverDistance)

	table.clear(running)
	local left = if less then MAX_MOVED_PARTS // 2 else MAX_MOVED_PARTS
	local wakes = WAKES_PER_SCAN
	for _, mover in nearMovers do
		if not mover.awake and wakes > 0 and left > 0 and mover.partCount <= left then
			wake(mover)
			wakes -= if mover.awake then 1 else 0 -- a model without parts tries again next time
		end
		if mover.awake and mover.partCount <= left then
			left -= mover.partCount
			if not mover.running then
				mover.running = true
				mover.at = clock -- the time it waited does not count
			end
			table.insert(running, mover)
		else
			mover.running = false
		end
	end
end

local function updateMovers()
	for _, mover in running do
		if not mover.running or (frame + mover.index) % rhythm(mover.place, mover.size) ~= 0 then
			continue
		end
		local spec = mover.spec
		local elapsed = clock - mover.at
		mover.at = clock
		mover.time += elapsed * Scenic.rate(spec, calm)
		mover.strength = towards(mover.strength, Scenic.strength(spec, calm), elapsed / SETTLE_SECONDS)
		local pose = Scenic.pose(spec, mover.pivot, mover.time, mover.phase, mover.strength)
		mover.place = pose.Position
		local offsets = mover.offsets
		for index, part in mover.parts do
			move(part, pose * offsets[index])
		end
	end
end

local function addMover(instance: Instance)
	if movers[instance] or not instance:IsA("PVInstance") then
		return
	end
	local spec = Scenic.readMotion(instance:GetAttributes())
	if spec == nil then
		warn(`[StarPals] {instance:GetFullName()} has no valid Motion`)
		return
	end
	serial += 1
	movers[instance] = {
		instance = instance,
		spec = spec,
		awake = false,
		running = false,
		pivot = CFrame.identity,
		parts = {},
		offsets = {},
		rests = {},
		size = 0,
		phase = 0,
		time = 0,
		strength = 0,
		at = 0,
		place = Vector3.zero,
		distance = 0,
		partCount = 0,
		index = serial,
	}
end

local function removeMover(instance: Instance)
	local mover = movers[instance]
	if mover then
		sleep(mover)
		movers[instance] = nil
	end
end

-- Rigs: the pooled parts of one individual ----------------------------------------

local SMOOTH, NEON = Enum.Material.SmoothPlastic, Enum.Material.Neon

local function pick(colors: { Color3 }): Color3
	return colors[random:NextInteger(1, #colors)]
end

-- The first part is the main one, it carries the tag.
local function buildParts(kind: string, scale: number): { Part }
	if kind == "butterfly" then
		local color = pick(BUTTERFLY)
		return {
			Fx.egg("Butterfly", Vector3.new(0.16, 0.16, 0.7) * scale, DARK, SMOOTH),
			Fx.egg("Wing", Vector3.new(0.85, 0.06, 0.95) * scale, color, SMOOTH),
			Fx.egg("Wing", Vector3.new(0.85, 0.06, 0.95) * scale, color, SMOOTH),
		}
	elseif kind == "firefly" then
		return { Fx.ball("Firefly", 0.28 * scale, pick(FIREFLY), NEON) }
	elseif kind == "bubble" then
		local ball = Fx.ball("ScenicBubble", 1, BUBBLE, SMOOTH)
		ball.Reflectance = 0.1
		ball.Transparency = 0.55
		return { ball }
	elseif kind == "fish" then
		local color = pick(FISH)
		local fin = color:Lerp(Color3.new(1, 1, 1), 0.4)
		return {
			Fx.egg("JumpingFish", Vector3.new(0.55, 0.6, 0.75) * scale, color, SMOOTH),
			Fx.egg("Tail", Vector3.new(0.08, 0.44, 0.32) * scale, fin, SMOOTH),
			Fx.egg("Fin", Vector3.new(0.07, 0.26, 0.36) * scale, fin, SMOOTH),
			Fx.ball("Eye", 0.13 * scale, DARK, SMOOTH),
			Fx.ball("Eye", 0.13 * scale, DARK, SMOOTH),
		}
	elseif kind == "petal" then
		return { Fx.egg("Petal", Vector3.new(0.5, 0.06, 0.75) * scale, pick(PETAL), SMOOTH) }
	elseif kind == "bird" then
		local color = pick(BIRD)
		local wing = color:Lerp(Color3.new(1, 1, 1), 0.35)
		return {
			Fx.egg("StarSparrow", Vector3.new(0.9, 0.85, 1.3) * scale, color, SMOOTH),
			Fx.egg("Wing", Vector3.new(1.4, 0.1, 0.8) * scale, wing, SMOOTH),
			Fx.egg("Wing", Vector3.new(1.4, 0.1, 0.8) * scale, wing, SMOOTH),
			Fx.egg("Beak", Vector3.new(0.22, 0.2, 0.36) * scale, rgb(255, 196, 120), SMOOTH),
		}
	end
	local drops: { Part } = {}
	for index = 1, SPLASH_DROPS do
		drops[index] = Fx.ball("Drop", if index % 2 == 0 then 0.4 else 0.28, rgb(226, 246, 255), SMOOTH)
	end
	return drops
end

local SCALES: { [string]: NumberRange } = {
	butterfly = NumberRange.new(0.9, 1.4),
	firefly = NumberRange.new(0.8, 1.3),
	fish = NumberRange.new(1.5, 3), -- the length in studs
	petal = NumberRange.new(0.8, 1.3),
	bird = NumberRange.new(0.8, 1.1),
}

-- `level` 0 = invisible, 1 = as built.
local function setShown(rig: Rig, shown: number)
	local level = math.round(math.clamp(shown, 0, 1) * FADE_STEPS)
	if level == rig.level then
		return
	end
	rig.level = level
	for index, part in rig.parts do
		part.Transparency = 1 - (1 - rig.bases[index]) * level / FADE_STEPS
	end
end

local function takeRig(kind: string, shown: number): Rig
	local pool = spare[kind]
	local rig: Rig? = if pool then table.remove(pool) else nil
	if rig == nil then
		local range = SCALES[kind]
		local scale = if range then random:NextNumber(range.Min, range.Max) else 1
		local parts = buildParts(kind, scale)
		local bases: { number } = {}
		for index, part in parts do
			bases[index] = part.Transparency
		end
		rig = { kind = kind, parts = parts, bases = bases, scale = scale, level = -1 }
	end
	local ready = rig :: Rig
	setShown(ready, shown)
	local folder = Fx.folder()
	for _, part in ready.parts do
		part.Parent = folder
	end
	if kind ~= "splash" then
		ready.parts[1]:AddTag(COUNT_TAG)
		ready.parts[1]:SetAttribute("Counts", if kind == "bubble" or kind == "petal" then "nature" else "fauna")
	end
	return ready
end

local function giveRig(rig: Rig)
	rig.parts[1]:RemoveTag(COUNT_TAG)
	local pool = spare[rig.kind]
	if pool == nil then
		pool = {}
		spare[rig.kind] = pool
	end
	local full = #pool >= MAX_SPARE
	for _, part in rig.parts do
		if full then
			part:Destroy()
		else
			part.Parent = nil
		end
	end
	if not full then
		table.insert(pool, rig)
	end
end

-- Splashes and pops ----------------------------------------------------------------

local function splash(place: Vector3, scale: number)
	if #splashes < (if less then MAX_SPLASHES // 2 else MAX_SPLASHES) then
		table.insert(splashes, { rig = takeRig("splash", 1), place = place, from = clock, scale = scale })
	end
end

local function updateSplashes()
	for index = #splashes, 1, -1 do
		local item = splashes[index]
		local t = (clock - item.from) / SPLASH_SECONDS
		if t >= 1 then
			giveRig(item.rig)
			splashes[index] = splashes[#splashes]
			splashes[#splashes] = nil
			continue
		end
		local reach, height = (0.3 + 0.8 * t) * item.scale, 2.4 * t * (1 - t) * item.scale
		for drop, part in item.rig.parts do
			local angle = drop / SPLASH_DROPS * 2 * math.pi
			move(part, CFrame.new(item.place + Vector3.new(math.sin(angle) * reach, height, math.cos(angle) * reach)))
		end
	end
end

local popCarrier: Part? = nil
local popEmitter: ParticleEmitter? = nil

local function pop(place: Vector3)
	if (place - eye).Magnitude > POP_RANGE then
		return
	end
	local carrier, emitter = popCarrier, popEmitter
	if carrier == nil or emitter == nil then
		local created = Fx.carrier("ScenicPop")
		local drops = Fx.emitter("Drops", created, {
			texture = nil,
			size = 0.25,
			lifetime = 0.45,
			speed = 5,
			gravity = 10,
			glow = 0.5,
			fade = 0.1,
		})
		drops.Color = ColorSequence.new(BUBBLE)
		carrier, emitter = created, drops
		popCarrier, popEmitter = created, drops
	end
	(carrier :: Part).Position = place;
	(emitter :: ParticleEmitter):Emit(if less then 3 else 5)
end

-- One individual ---------------------------------------------------------------------

-- Height of the ground, and false when it lies deeper than the zone may reach (then it is the lowest height).
local function groundBelow(zone: Zone, x: number, from: number, z: number): (number, boolean)
	local low, high = zone.center.Y - GROUND_DOWN, zone.center.Y + GROUND_UP
	local start = math.max(from, low + 1)
	local hit = workspace:Raycast(Vector3.new(x, start, z), Vector3.new(0, low - start, 0), groundParams)
	if hit then
		return math.min(hit.Position.Y, high), true
	end
	return low, false
end

local function randomIn(zone: Zone): (number, number)
	local angle, reach = random:NextNumber(0, 2 * math.pi), zone.spec.radius * math.sqrt(random:NextNumber())
	return zone.center.X + math.sin(angle) * reach, zone.center.Z + math.cos(angle) * reach
end

-- Follows the ground under something that flies low; one short ray now and then is enough.
local function followGround(critter: Critter, x: number, y: number, z: number, elapsed: number)
	if clock >= critter.groundAt then
		critter.groundAt = clock + random:NextNumber(1, 1.6)
		critter.groundWanted = groundBelow(critter.zone, x, y + 4, z)
	end
	critter.ground += (critter.groundWanted - critter.ground) * ease(2, elapsed)
end

-- A new life at a new place, for bubbles and petals.
local function restart(critter: Critter, rig: Rig?)
	local zone = critter.zone
	local x, z = randomIn(zone)
	local ground = groundBelow(zone, x, zone.center.Y + GROUND_UP, z)
	critter.time = 0
	critter.phase = random:NextNumber(0, 2 * math.pi)
	if critter.kind == "bubble" then
		local diameter = random:NextNumber(BUBBLE_SMALL, BUBBLE_BIG)
		critter.reach = diameter
		critter.speed = random:NextNumber(1.3, 2.4)
		critter.life = BUBBLE_TOP * random:NextNumber(0.75, 1) / critter.speed
		critter.origin = Vector3.new(x, ground - diameter / 2, z)
		if rig then
			rig.parts[1].Size = Vector3.one * diameter
		end
	else
		local height = PETAL_HEIGHT * random:NextNumber(0.85, 1.1)
		critter.speed = random:NextNumber(1.5, 2.4)
		critter.life = height / critter.speed
		critter.origin = Vector3.new(x, ground + height + 0.1, z)
	end
	critter.place = critter.origin
end

local function spawnCritter(zone: Zone, kind: Scenic.SwarmKind)
	serial += 1
	local critter: Critter = {
		zone = zone,
		kind = kind,
		rig = nil,
		index = serial,
		phase = random:NextNumber(0, 2 * math.pi),
		at = clock,
		time = random:NextNumber(0, 60),
		life = 1,
		shown = 0,
		leaving = false,
		place = zone.center,
		origin = zone.center,
		speed = random:NextNumber(7, 10) / math.max(zone.spec.radius, 6),
		height = 0,
		reach = 0,
		yaw = 0,
		ground = zone.center.Y,
		groundWanted = zone.center.Y,
		groundAt = 0,
		dodge = Vector3.zero,
		sitting = false,
		sit = 0,
		seat = zone.center,
		nextAt = clock + random:NextNumber(3, 12),
		splashes = 0,
	}
	if kind == "fish" then
		critter.nextAt = clock + random:NextNumber(0.5, 4)
	else
		local rig = takeRig(kind, 0)
		critter.rig = rig
		if kind == "bird" then
			-- One flock: the same circle and speed, everyone a little behind the other.
			critter.reach = math.max(zone.spec.radius, 10) * random:NextNumber(0.85, 1.15)
			critter.height = 21 + zone.phase + random:NextNumber(-1.5, 1.5) -- 19.5 to 29
			critter.phase = zone.phase + zone.living * 0.35
		elseif kind == "bubble" or kind == "petal" then
			restart(critter, rig)
			critter.time = random:NextNumber(0, critter.life * 0.8) -- the air is full from the start
		end
	end
	table.insert(critters, critter)
end

local function removeCritter(index: number)
	local rig = critters[index].rig
	if rig then
		giveRig(rig)
	end
	critters[index] = critters[#critters]
	critters[#critters] = nil
end

-- Swarm motions. Each one sets `place` and moves the parts of the rig. ----------------------

-- Both wings hang on the body and rise by the same angle.
local function flap(body: CFrame, rig: Rig, angle: number, hinge: number, reach: number)
	move(rig.parts[2], body * CFrame.new(hinge, 0, 0) * CFrame.Angles(0, 0, angle) * CFrame.new(reach, 0, 0))
	move(rig.parts[3], body * CFrame.new(-hinge, 0, 0) * CFrame.Angles(0, 0, -angle) * CFrame.new(-reach, 0, 0))
end

local function stepButterfly(critter: Critter, rig: Rig, elapsed: number)
	local zone = critter.zone
	critter.time += elapsed * critter.speed * pace * (1 - critter.sit)
	local offset = Scenic.flutter(critter.time, critter.phase, zone.spec.radius, 2, 7)
	local x, z = zone.center.X + offset.X, zone.center.Z + offset.Z
	followGround(critter, x, critter.ground + offset.Y, z, elapsed)
	local air = Vector3.new(x, critter.ground + offset.Y, z)
	local sit = critter.sit * critter.sit * (3 - 2 * critter.sit)
	local place = air:Lerp(critter.seat, sit)

	-- Measured without the dodge: it stays up there as long as somebody stands below.
	local gap = place - viewer
	local scared = hasBody and gap.Magnitude < SHY
	if critter.sitting and (scared or clock >= critter.nextAt) then
		critter.sitting = false
		critter.nextAt = clock + random:NextNumber(6, 16)
	elseif not critter.sitting and not scared and clock >= critter.nextAt then
		local seat, firm = groundBelow(zone, x, air.Y + 1, z)
		critter.sitting = firm
		critter.nextAt = clock + random:NextNumber(4, 7)
		if firm then
			critter.seat = Vector3.new(x, seat + SIT_HEIGHT, z)
		end
	end
	critter.sit = towards(critter.sit, if critter.sitting then 1 else 0, elapsed / (if scared and not calm then 0.35 else 1.4))
	local wanted = Vector3.zero
	if scared then
		local away = Vector3.new(gap.X, 0, gap.Z)
		wanted = (if away.Magnitude > 0.1 then away.Unit * 2.5 else Vector3.zero) + Vector3.new(0, 6, 0)
	end
	critter.dodge = critter.dodge:Lerp(wanted, ease(if scared and not calm then 4 else 1, elapsed))
	critter.place = place + critter.dodge

	local ahead = Scenic.flutter(critter.time + 0.05, critter.phase, zone.spec.radius, 2, 7) - offset
	if ahead.X * ahead.X + ahead.Z * ahead.Z > 1e-6 then
		critter.yaw = math.atan2(-ahead.X, -ahead.Z)
	end
	local flying = 0.35 + math.sin(clock * (if calm then 8 else 21) + critter.phase) * 0.85
	local resting = 0.85 + math.sin(clock * 1.8 + critter.phase) * 0.45
	local body = CFrame.new(critter.place) * CFrame.Angles(0, critter.yaw, 0)
	move(rig.parts[1], body)
	flap(body, rig, flying + (resting - flying) * sit, 0.05 * rig.scale, 0.4 * rig.scale)
	setShown(rig, critter.shown)
end

local function stepFirefly(critter: Critter, rig: Rig, elapsed: number)
	local zone = critter.zone
	critter.time += elapsed * critter.speed * 0.45 * pace
	local offset = Scenic.flutter(critter.time, critter.phase, zone.spec.radius, 1, 5)
	local x, z = zone.center.X + offset.X, zone.center.Z + offset.Z
	followGround(critter, x, critter.ground + offset.Y, z, elapsed)
	critter.place = Vector3.new(x, critter.ground + offset.Y, z)
	move(rig.parts[1], CFrame.new(critter.place))
	setShown(rig, critter.shown * (0.6 + math.sin(clock * 1.7 + critter.phase) * 0.4))
end

local function stepBubble(critter: Critter, rig: Rig, elapsed: number)
	critter.time += elapsed * pace
	if critter.time >= critter.life then
		pop(critter.place)
		if critter.leaving then
			critter.shown = 0 -- popped is gone
			setShown(rig, 0)
			return
		end
		restart(critter, rig)
	end
	local time = critter.time
	local wobble = math.min(time, 1) * 0.6
	critter.place = critter.origin
		+ Vector3.new(
			math.sin(time * 1.3 + critter.phase) * wobble,
			time * critter.speed,
			math.cos(time * 0.9 + critter.phase) * wobble
		)
	move(rig.parts[1], CFrame.new(critter.place))
	setShown(rig, critter.shown * math.min(time / 0.5, 1))
end

local function stepPetal(critter: Critter, rig: Rig, elapsed: number)
	critter.time += elapsed * pace
	if critter.time >= critter.life then
		restart(critter, rig)
	end
	local time, phase = critter.time, critter.phase
	-- All petals drift the same way, as if there were wind.
	critter.place = critter.origin
		+ Vector3.new(math.sin(time * 1.1 + phase) * 1.4 + time * 0.5, -time * critter.speed, math.cos(time * 0.8 + phase) * 1.4)
	local tumble = CFrame.Angles(math.sin(time * 1.7 + phase) * 0.7, phase + time * 0.8, math.cos(time * 1.3 + phase) * 0.6)
	move(rig.parts[1], CFrame.new(critter.place) * tumble)
	setShown(rig, critter.shown * Scenic.fade(time, critter.life, 0.8, 1.4))
end

local function stepBird(critter: Critter, rig: Rig, elapsed: number)
	local zone = critter.zone
	critter.time += elapsed * pace
	local time, phase = critter.time, critter.phase
	local angle = zone.turn * (clock * 9 / math.max(zone.spec.radius, 10) + phase)
	local offset, yaw = Scenic.circle(angle, critter.reach, zone.turn)
	critter.place = zone.center + offset + Vector3.new(0, critter.height + math.sin(time * 0.6 + phase * 3) * 1.2, 0)
	local body = CFrame.new(critter.place) * CFrame.Angles(0, yaw, 0) * CFrame.Angles(0, 0, 0.28 * zone.turn)
	-- Some strokes, then a while of gliding.
	local effort = math.clamp(0.5 + math.sin(time * 0.9 + phase * 5) * 1.5, 0, 1)
	local stroke = 0.12 + math.sin(clock * (if calm then 5 else 13) + critter.index) * (0.08 + 0.7 * effort)
	move(rig.parts[1], body)
	flap(body, rig, stroke, 0.3 * rig.scale, 0.65 * rig.scale)
	move(rig.parts[4], body * CFrame.new(0, 0, -0.75 * rig.scale))
	setShown(rig, critter.shown)
end

local function startJump(critter: Critter): Rig
	local zone = critter.zone
	local rig = takeRig("fish", 1)
	critter.rig = rig
	critter.time = 0
	critter.splashes = 0
	critter.reach = math.min(random:NextNumber(5, 9), zone.spec.radius)
	critter.height = random:NextNumber(3.5, 6) * (if calm then 0.6 else 1)
	critter.life = random:NextNumber(1.1, 1.4) / pace
	critter.yaw = random:NextNumber(-math.pi, math.pi)
	local angle = random:NextNumber(0, 2 * math.pi)
	local free = math.max(0, zone.spec.radius - critter.reach / 2) * math.sqrt(random:NextNumber())
	critter.origin = zone.center + Vector3.new(math.sin(angle) * free, 0, math.cos(angle) * free)
	return rig
end

local function stepFish(critter: Critter, elapsed: number)
	local waiting = critter.rig
	if waiting == nil and (critter.leaving or clock < critter.nextAt) then
		return
	end
	local rig = waiting or startJump(critter)
	critter.time += (if waiting then elapsed else 0) / critter.life
	local t = math.min(critter.time, 1)
	local along, height, pitch = Scenic.leap(t, critter.reach, critter.height, FISH_DEPTH)
	local heading = Vector3.new(-math.sin(critter.yaw), 0, -math.cos(critter.yaw))
	critter.place = critter.origin + heading * along + Vector3.new(0, height, 0)

	local surface = Scenic.leapSurface(critter.height, FISH_DEPTH)
	if critter.splashes < (if t >= 1 - surface then 2 elseif t >= surface then 1 else 0) then
		critter.splashes += 1
		splash(Vector3.new(critter.place.X, critter.origin.Y + 0.1, critter.place.Z), rig.scale)
	end
	if t >= 1 then
		giveRig(rig)
		critter.rig = nil
		-- Two fish share the rhythm of their zone.
		critter.nextAt = clock + random:NextNumber(2, 5) * math.max(critter.zone.wanted, 1) / pace
		critter.place = critter.zone.center
		return
	end

	local size = rig.scale
	local body = CFrame.new(critter.place) * CFrame.Angles(0, critter.yaw, 0) * CFrame.Angles(pitch, 0, 0)
	local wag = math.sin(clock * (if calm then 8 else 20) + critter.phase) * 0.5
	move(rig.parts[1], body)
	move(rig.parts[2], body * CFrame.new(0, 0, 0.32 * size) * CFrame.Angles(0, wag, 0) * CFrame.new(0, 0, 0.14 * size))
	move(rig.parts[3], body * CFrame.new(0, 0.3 * size, 0.06 * size))
	move(rig.parts[4], body * CFrame.new(0.21 * size, 0.08 * size, -0.2 * size))
	move(rig.parts[5], body * CFrame.new(-0.21 * size, 0.08 * size, -0.2 * size))
end

local STEPS: { [string]: (critter: Critter, rig: Rig, elapsed: number) -> () } = {
	butterfly = stepButterfly,
	firefly = stepFirefly,
	bubble = stepBubble,
	petal = stepPetal,
	bird = stepBird,
}

local function updateCritters()
	for index = #critters, 1, -1 do
		local critter = critters[index]
		if (frame + critter.index) % rhythm(critter.place, 1) ~= 0 then
			continue
		end
		local elapsed = math.min(clock - critter.at, 0.25)
		critter.at = clock
		if critter.kind == "fish" then
			stepFish(critter, elapsed)
			if critter.leaving and critter.rig == nil then
				removeCritter(index)
			end
			continue
		end
		critter.shown = towards(critter.shown, if critter.leaving then 0 else 1, elapsed / SHOW_SECONDS)
		local rig = critter.rig
		if rig then
			STEPS[critter.kind](critter, rig, elapsed)
		end
		if critter.leaving and critter.shown <= 0 then
			removeCritter(index)
		end
	end
end

-- Zones --------------------------------------------------------------------------------

local function byZoneDistance(a: Zone, b: Zone): boolean
	return a.distance < b.distance
end

local function scanZones(folder: Instance?)
	local night = State.isNight()
	table.clear(nearZones)
	for _, zone in zones do
		zone.kind = nil
		zone.wanted = 0
		zone.living = 0
		zone.distance = (zone.center - viewer).Magnitude
		local range = ZONE_RANGE * (if zone.awake then KEEP_RANGE else 1)
		zone.awake = folder ~= nil and zone.distance <= range and zone.part:IsDescendantOf(folder)
		if zone.awake then
			table.insert(nearZones, zone)
		end
	end
	table.sort(nearZones, byZoneDistance)

	local limit = if less then MAX_SWARM // 2 else MAX_SWARM
	local left = limit
	for _, zone in nearZones do
		local kind = Scenic.kindNow(zone.spec.kind, night)
		if kind then
			zone.kind = kind
			zone.wanted = math.min(Scenic.crowd(kind, zone.spec.count, less), left)
			left -= zone.wanted
		end
	end

	for index = #critters, 1, -1 do
		local critter = critters[index]
		local zone = critter.zone
		if not zone.awake then
			removeCritter(index) -- far away, streamed out or on another site: nobody sees it
		elseif not critter.leaving then
			if critter.kind == zone.kind and zone.living < zone.wanted then
				zone.living += 1
			else
				critter.leaving = true
			end
		end
	end

	local births = math.min(BIRTHS_PER_SCAN, limit - #critters)
	for _, zone in nearZones do
		local kind = zone.kind
		while kind and births > 0 and zone.living < zone.wanted do
			spawnCritter(zone, kind)
			zone.living += 1
			births -= 1
		end
	end
end

local function addZone(instance: Instance)
	if zones[instance] or not instance:IsA("BasePart") then
		return
	end
	local spec = Scenic.readZone(instance:GetAttributes())
	if spec == nil then
		warn(`[StarPals] {instance:GetFullName()} has no valid Kind`)
		return
	end
	local phase = Scenic.phase(instance.Position)
	zones[instance] = {
		part = instance,
		spec = spec,
		center = instance.Position,
		phase = phase,
		turn = if phase > math.pi then 1 else -1,
		awake = false,
		kind = nil,
		wanted = 0,
		living = 0,
		distance = 0,
	}
end

local function removeZone(instance: Instance)
	local zone = zones[instance]
	if zone then
		zone.awake = false -- its swarm goes with the next scan
		zones[instance] = nil
	end
end

-- Every frame ---------------------------------------------------------------------------

local function updateViewer()
	local camera = workspace.CurrentCamera
	if camera then
		eye = camera.CFrame.Position
		look = camera.CFrame.LookVector
	end
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		viewer = root.Position
		hasBody = true
	else
		viewer = eye
		hasBody = false
	end
end

local function readQuality()
	slow = if slow then frameTime > FAST_FRAME else frameTime > SLOW_FRAME
	calm = slow or Motion.isReduced()
	pace = if calm then 0.6 else 1
	local good, level = pcall(function(): number
		return UserSettings():GetService("UserGameSettings").SavedQualityLevel.Value
	end)
	less = calm or (good and level >= 1 and level <= LOW_LEVEL)
end

local function findFolder(): Instance?
	local world = workspace:FindFirstChild("World")
	local folder = if world then world:FindFirstChild(State.getSite()) else nil
	if folder and folder ~= groundFolder then
		groundFolder = folder
		groundParams.FilterDescendantsInstances = { workspace.Terrain :: Instance, folder }
	end
	return folder
end

local function onFrame(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	frame += 1
	frameTime += (step - frameTime) * 0.02
	updateViewer()
	-- The two scans take turns, so they never fall into the same frame.
	if clock >= nextMoverScan then
		nextMoverScan = clock + SCAN_SECONDS
		readQuality()
		scanMovers(findFolder())
	elseif clock >= nextZoneScan then
		nextZoneScan = clock + SCAN_SECONDS
		scanZones(findFolder())
	end
	updateMovers()
	updateCritters()
	updateSplashes()
	if moveCount > 0 then
		workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveFrames)
		moveCount = 0
	end
end

-- Things that move right now: `movers` = objects with SP_Move, `swarm` = visible individuals.
function ScenicController.getStats(): { movers: number, swarm: number }
	local moving, visible = 0, 0
	for _, mover in running do
		if mover.running then
			moving += 1
		end
	end
	for _, critter in critters do
		if critter.rig then
			visible += 1
		end
	end
	return { movers = moving, swarm = visible }
end

function ScenicController.start()
	if started then
		return
	end
	started = true
	CollectionService:GetInstanceAddedSignal(MOVE_TAG):Connect(addMover)
	CollectionService:GetInstanceRemovedSignal(MOVE_TAG):Connect(removeMover)
	CollectionService:GetInstanceAddedSignal(ZONE_TAG):Connect(addZone)
	CollectionService:GetInstanceRemovedSignal(ZONE_TAG):Connect(removeZone)
	for _, instance in CollectionService:GetTagged(MOVE_TAG) do
		addMover(instance)
	end
	for _, instance in CollectionService:GetTagged(ZONE_TAG) do
		addZone(instance)
	end
	RunService.PreRender:Connect(Cost.wrap("Scenic", onFrame))
end

return ScenicController
