--!strict
-- Butterflies, fish, fireflies, pollen puffs, ground hoppers, bubble swarms and flocks of star sparrows around the
-- player (Config/Critters, Logic/Flutter). One or two parts each, pooled, nothing collides, nothing has value.
-- With less motion or on a weak device there are half as many. Start it after LightingController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Critters = require(Shared.Config.Critters)
local Sites = require(Shared.Config.Sites)
local Flutter = require(Shared.Logic.Flutter)

local State = require(script.Parent.Parent.State)
local Fx = require(script.Parent.Parent.Util.Fx)
local Cost = require(script.Parent.Parent.Util.Cost)
local Motion = require(script.Parent.Parent.Util.Motion)

local N = Critters.numbers

local SCAN_SECONDS = 0.5
local SPAWNS_PER_SCAN = 14
local NEAR = 45 -- closer than this every frame, else every 2nd
local FAR_FLOCK_EVERY = 2
local HOP_SECONDS = 0.42
local HIDDEN = CFrame.new(0, -300, 0) -- where birds wait that are not needed; above FallenPartsDestroyHeight
local SLOW_FRAME, FAST_FRAME = 1 / 35, 1 / 45
local PLASTIC, NEON = Enum.Material.SmoothPlastic, Enum.Material.Neon

type Critter = {
	kind: Critters.Kind,
	zone: number,
	seed: number,
	parts: { Part },
	home: Vector3, -- on the ground
	flee: Vector3,
	position: Vector3,
	yaw: number,
	from: Vector3, -- hopper: the hop it is in
	to: Vector3,
	hopAt: number,
	nextHop: number,
	jumps: number,
	skipped: number,
}
type Swarm = { zone: number, carrier: Part, emitter: ParticleEmitter }

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()

local CritterController = {}

local started = false
local clock = 0
local frame = 0
local nextScan = 0
local frameTime = 1 / 60
local slow, calm = false, false
local viewer = Vector3.zero
local hasBody = false
local site = ""
local origin = Vector3.zero
local folder: Folder? = nil
local critters: { Critter } = {}
local swarms: { [number]: Swarm } = {}
local spareSwarms: { Swarm } = {}
local spare: { [string]: { { Part } } } = {}
local flockParts: { Part } = {} -- two wings per bird
local flockShown = false
local splashCarrier: Part? = nil
local splash: ParticleEmitter? = nil
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.RespectCanCollide = true

local function critterFolder(): Folder
	local existing = folder
	if existing then
		return existing
	end
	local created = Instance.new("Folder")
	created.Name = "Critters"
	created.Parent = Fx.folder()
	folder = created
	return created
end

local function move(part: BasePart, frameOf: CFrame)
	table.insert(moveParts, part)
	table.insert(moveFrames, frameOf)
end

-- Bodies --------------------------------------------------------------------------------------

local SHAPES: { [string]: { { size: Vector3, neon: boolean? } } } = {
	butterfly = { { size = Vector3.new(0.75, 0.07, 0.95) }, { size = Vector3.new(0.75, 0.07, 0.95) } },
	firefly = { { size = Vector3.one * 0.26, neon = true } },
	fish = { { size = Vector3.new(0.6, 0.8, 1.7) }, { size = Vector3.new(0.16, 0.8, 0.7) } },
	puff = { { size = Vector3.one * 0.7 } },
	dragonfly = { { size = Vector3.new(0.16, 0.16, 1.3) }, { size = Vector3.new(2, 0.05, 0.42) } },
	bat = { { size = Vector3.new(1.3, 0.12, 0.8) }, { size = Vector3.new(1.3, 0.12, 0.8) } },
	hopper = { { size = Vector3.new(0.95, 0.85, 1.2) }, { size = Vector3.new(0.5, 0.85, 0.24) } },
}

local function takeParts(kind: string, seed: number, own: { Color3 }?): { Part }
	local pool = spare[kind]
	local ready = if pool then table.remove(pool) else nil
	local parts = ready or {}
	if ready == nil then
		for _, shape in SHAPES[kind] do
			local part = Fx.egg(kind, shape.size, Color3.new(1, 1, 1), if shape.neon then NEON else PLASTIC)
			table.insert(parts, part)
		end
		parts[1]:AddTag("SP_Moving") -- counted by tools/liveliness.py
		parts[1]:SetAttribute("Counts", "fauna")
	end
	local colors = own or Critters.kinds[kind].colors
	local color = colors[seed % #colors + 1]
	for index, part in parts do
		part.Color = if index == 2 and kind ~= "butterfly" and kind ~= "bat" then color:Lerp(Color3.new(1, 1, 1), 0.35) else color
		part.Transparency = if kind == "puff" then 0.15 else 0
		part.Parent = critterFolder()
	end
	return parts
end

local function remove(index: number)
	local critter = critters[index]
	critters[index] = critters[#critters]
	critters[#critters] = nil
	for _, part in critter.parts do
		part.Parent = nil
	end
	local pool = spare[critter.kind]
	if pool == nil then
		pool = {}
		spare[critter.kind] = pool
	end
	table.insert(pool, critter.parts)
end

local function groundBelow(position: Vector3): number
	local hit = Workspace:Raycast(position + Vector3.new(0, 7, 0), Vector3.new(0, -24, 0), groundParams)
	return if hit then hit.Position.Y else position.Y
end

local function spawnCritter(zoneIndex: number, number: number)
	local zone = Critters.zones[zoneIndex]
	local seed = zoneIndex * 37 + number
	local home = origin + zone.at + Flutter.home(zoneIndex, number, zone.radius)
	if zone.kind ~= "fish" then
		home = Vector3.new(home.X, groundBelow(home), home.Z)
	end
	table.insert(critters, {
		kind = zone.kind,
		zone = zoneIndex,
		seed = seed,
		parts = takeParts(zone.kind, seed, zone.colors),
		home = home,
		flee = Vector3.zero,
		position = home,
		yaw = seed,
		from = home,
		to = home,
		hopAt = -10,
		nextHop = clock + random:NextNumber(0.5, 4),
		jumps = -1,
		skipped = 0,
	})
end

-- Bubble swarms are one emitter each -------------------------------------------------------------

local function takeSwarm(zoneIndex: number)
	local zone = Critters.zones[zoneIndex]
	local swarm = table.remove(spareSwarms)
	if swarm == nil then
		local carrier = Fx.carrier("BubbleSwarm")
		local emitter = Fx.emitter("Bubbles", carrier, { texture = nil, size = 0.9, lifetime = 7, speed = 1.5, gravity = -0.6, glow = 0.35, fade = 0.35 })
		emitter.Color = ColorSequence.new(Critters.kinds.bubbles.colors[1])
		emitter.Shape = Enum.ParticleEmitterShape.Box
		emitter.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
		emitter.Drag = 0
		swarm = { zone = zoneIndex, carrier = carrier, emitter = emitter }
	end
	local new = swarm :: Swarm
	new.zone = zoneIndex
	new.carrier.Size = Vector3.new(zone.radius * 1.4, 1, zone.radius * 1.4)
	new.carrier.Position = origin + zone.at + Vector3.new(0, 1, 0)
	-- `count` is how many float at the same time.
	new.emitter.Rate = zone.count * Critters.density[zone.district] / 6 * (if slow or calm then 0.5 else 1)
	new.emitter.Enabled = true
	swarms[zoneIndex] = new
end

local function dropSwarm(zoneIndex: number)
	local swarm = swarms[zoneIndex]
	swarms[zoneIndex] = nil
	if swarm then
		swarm.emitter.Enabled = false
		table.insert(spareSwarms, swarm)
	end
end

-- Moving -------------------------------------------------------------------------------------------

local function flee(critter: Critter, strength: number, step: number)
	local wish = Vector3.zero
	if hasBody then
		local away = Vector3.new(critter.position.X - viewer.X, 0, critter.position.Z - viewer.Z)
		local gap = away.Magnitude
		if gap < N.shy and gap > 0.05 and math.abs(viewer.Y - critter.position.Y) < 10 then
			wish = critter.flee + away.Unit * (N.shy - gap) * strength
			if wish.Magnitude > 12 then
				wish = wish.Unit * 12
			end
		end
	end
	critter.flee += (wish - critter.flee) * (1 - math.exp(-(if wish.Magnitude > 0 then 4 else 0.8) * step))
end

local function updateButterfly(critter: Critter, now: number, step: number)
	flee(critter, 1, step)
	local before = critter.position
	local drift = Flutter.wander(if calm then now * 0.5 else now, critter.seed, 5)
	critter.position = critter.home + drift + critter.flee + Vector3.new(0, 3 + critter.flee.Magnitude * 0.25, 0)
	local delta = critter.position - before
	if delta.X * delta.X + delta.Z * delta.Z > 1e-5 then
		critter.yaw = math.atan2(-delta.X, -delta.Z)
	end
	local base = CFrame.new(critter.position) * CFrame.Angles(0, critter.yaw, 0)
	local flap = if calm then 0.5 else 0.35 + 0.75 * math.sin(clock * 13 + critter.seed)
	move(critter.parts[1], base * CFrame.Angles(0, 0, flap) * CFrame.new(0.38, 0, 0))
	move(critter.parts[2], base * CFrame.Angles(0, 0, -flap) * CFrame.new(-0.38, 0, 0))
end

-- Stands in the air over the reeds, darts to the next place, stands again.
local function updateDragonfly(critter: Critter, now: number, step: number)
	flee(critter, 1, step)
	local beat = now / 2.6 + critter.seed * 0.37
	local index, part = math.floor(beat), math.clamp((beat % 1 - 0.72) / 0.28, 0, 1)
	local a, b = Flutter.home(critter.seed + index, 7, 5), Flutter.home(critter.seed + index + 1, 7, 5)
	local before = critter.position
	local height = 2.2 + 0.25 * math.sin(now * 2 + critter.seed)
	critter.position = critter.home + a:Lerp(b, part * part * (3 - 2 * part)) + critter.flee + Vector3.new(0, height, 0)
	local delta = critter.position - before
	if delta.X * delta.X + delta.Z * delta.Z > 1e-3 then
		critter.yaw = math.atan2(-delta.X, -delta.Z)
	end
	local base = CFrame.new(critter.position) * CFrame.Angles(0, critter.yaw, 0)
	move(critter.parts[1], base)
	move(critter.parts[2], base * CFrame.new(0, 0.12, -0.25) * CFrame.Angles(0, 0, if calm then 0 else 0.3 * math.sin(clock * 34 + critter.seed)))
end

-- Quick wide loops in front of the caves at dusk and at night.
local function updateBat(critter: Critter, now: number)
	local before = critter.position
	critter.position = critter.home + Flutter.wander(if calm then now else now * 2.2, critter.seed, 12) + Vector3.new(0, 8, 0)
	local delta = critter.position - before
	if delta.X * delta.X + delta.Z * delta.Z > 1e-5 then
		critter.yaw = math.atan2(-delta.X, -delta.Z)
	end
	local base = CFrame.new(critter.position) * CFrame.Angles(0, critter.yaw, 0)
	local flap = if calm then 0.3 else 0.1 + 0.8 * math.sin(clock * 17 + critter.seed)
	move(critter.parts[1], base * CFrame.Angles(0, 0, flap) * CFrame.new(0.6, 0, 0))
	move(critter.parts[2], base * CFrame.Angles(0, 0, -flap) * CFrame.new(-0.6, 0, 0))
end

local function updateFirefly(critter: Critter, now: number)
	critter.position = critter.home + Flutter.wander(now * 0.6, critter.seed, 4) + Vector3.new(0, 2.6, 0)
	-- Glows and fades slowly, never blinks.
	critter.parts[1].Transparency = if calm then 0.2 else 0.45 - 0.4 * math.sin(now * 1.3 + critter.seed)
	move(critter.parts[1], CFrame.new(critter.position))
end

local function updatePuff(critter: Critter, now: number, step: number)
	flee(critter, 0.8, step)
	critter.position = critter.home + Flutter.wander(now * 0.35, critter.seed, 5) + critter.flee + Vector3.new(0, 2.4 + critter.flee.Magnitude * 0.3, 0)
	move(critter.parts[1], CFrame.new(critter.position))
end

local function updateFish(critter: Critter, now: number, distance: number)
	local offset, yaw, pitch, jumps = Flutter.fish(now, critter.seed)
	critter.position = critter.home + offset
	local base = CFrame.new(critter.position) * CFrame.Angles(0, yaw, 0) * CFrame.Angles(pitch, 0, 0)
	move(critter.parts[1], base)
	move(critter.parts[2], base * CFrame.Angles(0, math.sin(clock * 9 + critter.seed) * 0.5, 0) * CFrame.new(0, 0, 1))
	if critter.jumps ~= jumps then
		if critter.jumps >= 0 and distance < 80 and splash and splashCarrier then
			splashCarrier.Position = Vector3.new(critter.position.X, critter.home.Y + 0.1, critter.position.Z)
			splash:Emit(if calm then 3 else 7)
		end
		critter.jumps = jumps
	end
end

local function planHop(critter: Critter)
	local zone = Critters.zones[critter.zone]
	local away = Vector3.new(critter.position.X - viewer.X, 0, critter.position.Z - viewer.Z)
	local scared = hasBody and away.Magnitude < N.shy and math.abs(viewer.Y - critter.position.Y) < 10
	local center = origin + zone.at
	local home = Vector3.new(center.X - critter.position.X, 0, center.Z - critter.position.Z)
	local way: Vector3
	if scared then
		way = CFrame.Angles(0, random:NextNumber(-0.7, 0.7), 0) * (if away.Magnitude > 0.1 then away.Unit else Vector3.xAxis) * 4
	elseif home.Magnitude > zone.radius then
		way = home.Unit * 2.4
	else
		local angle = random:NextNumber(0, 2 * math.pi)
		way = Vector3.new(math.sin(angle), 0, math.cos(angle)) * random:NextNumber(1, 2.4)
	end
	local goal = critter.position + way
	local height = groundBelow(goal)
	critter.from = critter.position
	critter.hopAt = clock
	-- Never over an edge or up a wall: then it only jumps on the spot.
	critter.to = if math.abs(height - critter.position.Y) < 3 then Vector3.new(goal.X, height, goal.Z) else critter.position
	critter.yaw = math.atan2(-way.X, -way.Z)
	critter.nextHop = clock + HOP_SECONDS + (if scared then 0.05 else random:NextNumber(0.6, 4))
end

local function updateHopper(critter: Critter)
	local near = hasBody and (critter.position - viewer).Magnitude < N.shy
	local flying = clock - critter.hopAt < HOP_SECONDS
	if not flying and (clock >= critter.nextHop or (near and clock - critter.hopAt > HOP_SECONDS + 0.05)) then
		planHop(critter)
		flying = true
	end
	local w = math.clamp((clock - critter.hopAt) / HOP_SECONDS, 0, 1)
	critter.position = critter.from:Lerp(critter.to, w)
	local lift = if calm then 0 else 4 * w * (1 - w) * 1.3
	local base = CFrame.new(critter.position + Vector3.new(0, 0.4 + lift, 0)) * CFrame.Angles(0, critter.yaw, 0)
	move(critter.parts[1], base * CFrame.Angles((0.5 - w) * (if flying then 0.7 else 0), 0, 0))
	move(critter.parts[2], base * CFrame.new(0, 0.55, -0.15) * CFrame.Angles(-0.3 - lift * 0.4, 0, 0))
end

-- Star sparrows ---------------------------------------------------------------------------------------

local function hideFlock()
	if flockShown then
		flockShown = false
		for _, part in flockParts do
			part.Parent = nil
		end
	end
end

local function updateFlock(now: number)
	local plan = Critters.flocks[site]
	if plan == nil or State.isNight() then
		hideFlock()
		return
	end
	local index = math.floor(now / plan.slot)
	local elapsed = now - index * plan.slot
	if elapsed > plan.seconds then
		hideFlock()
		return
	end
	local middle, direction = Flutter.passage(index, plan.seed, plan.aims, plan.low, plan.high)
	local leader = origin + middle + direction * ((elapsed - plan.seconds / 2) * plan.speed)
	if (leader - viewer).Magnitude > N.flockRange then
		hideFlock()
		return
	end
	if not flockShown then
		flockShown = true
		for number = 1, plan.birds * 2 do
			local part = flockParts[number]
			if part == nil then
				part = Fx.egg("StarSparrow", Vector3.new(1.9, 0.16, 0.8), if number % 2 == 0 then plan.tip else plan.color, PLASTIC)
				flockParts[number] = part
				if number % 2 == 1 then
					part:AddTag("SP_Moving")
					part:SetAttribute("Counts", "fauna")
				end
			end
			part.CFrame = HIDDEN
			part.Parent = critterFolder()
		end
	end
	local base = CFrame.lookAt(leader, leader + direction)
	local birds = if slow or calm then plan.birdsLow else plan.birds
	for bird = 1, plan.birds do
		local left, right = flockParts[bird * 2 - 1], flockParts[bird * 2]
		if bird > birds then
			move(left, HIDDEN)
			move(right, HIDDEN)
			continue
		end
		local at = base * CFrame.new(Flutter.arrow(bird, now))
		local flap = if calm then 0.2 else 0.15 + 0.55 * math.sin(now * 8 + bird * 1.3)
		move(left, at * CFrame.Angles(0, 0, flap) * CFrame.new(0.85, 0, 0))
		move(right, at * CFrame.Angles(0, 0, -flap) * CFrame.new(-0.85, 0, 0))
	end
end

-- Population --------------------------------------------------------------------------------------------

local function clearAll()
	for index = #critters, 1, -1 do
		remove(index)
	end
	for zoneIndex in table.clone(swarms) do
		dropSwarm(zoneIndex)
	end
	hideFlock()
end

type Near = { index: number, distance: number }

local function scan()
	slow = if slow then frameTime > FAST_FRAME else frameTime > SLOW_FRAME
	calm = Motion.isReduced()
	local siteId = State.getSite()
	local def = Sites.byId[siteId]
	local world = Workspace:FindFirstChild("World")
	local here = world and world:FindFirstChild(siteId)
	if siteId ~= site or def == nil or here == nil then
		clearAll()
		site = siteId
		if def == nil or here == nil then
			return
		end
		origin = def.origin
	end
	groundParams.FilterDescendantsInstances = { Workspace.Terrain :: Instance, here :: Instance }
	local night = State.isNight()
	local half = slow or calm

	-- How many each zone wants now.
	local wanted: { [number]: number } = {}
	local near: { Near } = {}
	for index, zone in Critters.zones do
		if zone.site ~= siteId then
			continue
		end
		local kind = Critters.kinds[zone.kind]
		if kind.when ~= "always" and (kind.when == "night") ~= night then
			continue
		end
		local distance = (origin + zone.at - viewer).Magnitude - zone.radius
		if distance < kind.range then
			local count = zone.count * Critters.density[zone.district]
			wanted[index] = math.max(1, math.floor(if half then count / 2 else count))
			table.insert(near, { index = index, distance = distance })
		elseif distance < kind.range + N.sleepMargin then
			wanted[index] = -1 -- stays as it is
		end
	end

	local have: { [number]: { [number]: boolean } } = {}
	for index = #critters, 1, -1 do
		local critter = critters[index]
		local want = wanted[critter.zone]
		local number = critter.seed - critter.zone * 37
		if want == nil or (want >= 0 and number > want) then
			remove(index)
		else
			local list = have[critter.zone]
			if list == nil then
				list = {}
				have[critter.zone] = list
			end
			list[number] = true
		end
	end
	for zoneIndex in table.clone(swarms) do
		if wanted[zoneIndex] == nil then
			dropSwarm(zoneIndex)
		end
	end

	table.sort(near, function(a: Near, b: Near): boolean
		return a.distance < b.distance
	end)
	local limit = if half then N.maxActiveLow else N.maxActive
	local spawns = SPAWNS_PER_SCAN
	for _, entry in near do
		if Critters.zones[entry.index].kind == "bubbles" then
			if swarms[entry.index] == nil then
				takeSwarm(entry.index)
			end
			continue
		end
		local list = have[entry.index]
		for number = 1, wanted[entry.index] do
			if #critters >= limit or spawns <= 0 then
				break
			end
			if list == nil or not list[number] then
				spawnCritter(entry.index, number)
				spawns -= 1
			end
		end
	end
	local holder = critterFolder()
	holder:SetAttribute("LiveCritters", #critters)
end

-- Every frame ----------------------------------------------------------------------------------------------

local function onFrame(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	frame += 1
	frameTime += (step - frameTime) * 0.02
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	hasBody = false
	if root and root:IsA("BasePart") then
		viewer = root.Position
		hasBody = true
	else
		local camera = Workspace.CurrentCamera
		if camera then
			viewer = camera.CFrame.Position
		end
	end
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan()
	end
	local now = Workspace:GetServerTimeNow()
	for index, critter in critters do
		critter.skipped += step
		local distance = (critter.position - viewer).Magnitude
		if distance > NEAR and (frame + index) % 2 == 0 then
			continue
		end
		local elapsed = critter.skipped
		critter.skipped = 0
		if critter.kind == "butterfly" then
			updateButterfly(critter, now, elapsed)
		elseif critter.kind == "firefly" then
			updateFirefly(critter, now)
		elseif critter.kind == "puff" then
			updatePuff(critter, now, elapsed)
		elseif critter.kind == "fish" then
			updateFish(critter, now, distance)
		elseif critter.kind == "dragonfly" then
			updateDragonfly(critter, now, elapsed)
		elseif critter.kind == "bat" then
			updateBat(critter, now)
		else
			updateHopper(critter)
		end
	end
	if site ~= "" and frame % FAR_FLOCK_EVERY == 0 then
		updateFlock(now)
	end
	if #moveParts > 0 then
		Workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveFrames)
	end
end

function CritterController.getCount(): number
	return #critters
end

function CritterController.start()
	if started then
		return
	end
	started = true
	local carrier = Fx.carrier("FishSplash")
	local emitter = Fx.emitter("Splash", carrier, { texture = nil, size = 0.5, lifetime = 0.6, speed = 8, gravity = 26, glow = 0.3, fade = 0.1 })
	emitter.Color = ColorSequence.new(Color3.fromRGB(222, 244, 255))
	splashCarrier, splash = carrier, emitter
	RunService.PreRender:Connect(Cost.wrap("Critter", onFrame))
end

return CritterController
