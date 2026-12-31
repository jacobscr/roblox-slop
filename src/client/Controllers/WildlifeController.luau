--!strict
-- Wild aliens that hop around near their home, only on this client and only as decor: no Humanoid, no
-- collisions, not catchable. Zones are parts tagged "WildZone" in the current site, numbers in Config/Wildlife.
-- At most Wildlife.numbers.maxActive live at once; far ones move less often and lose their small face parts.
-- Start it after SpotController and LightingController.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Sites = require(Shared.Config.Sites)
local Wildlife = require(Shared.Config.Wildlife)

local State = require(script.Parent.Parent.State)
local AlienModels = require(script.Parent.Parent.Util.AlienModels)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local AudioController = require(script.Parent.AudioController)
local SpotController = require(script.Parent.SpotController)

local N = Wildlife.numbers

local SCAN_SECONDS = 0.4
local NEAR, MIDDLE = 35, 80 -- closer than NEAR every frame, then every 2nd, then every 4th
local BEHIND_EVERY = 6 -- frames between two updates behind the camera
local DETAIL_RANGE = 55 -- farther away cheeks, glints and teeth are hidden
local GROUND_EVERY = 0.16
local STEP_UP, STEP_DOWN = 2.6, 4 -- studs; more is a wall or an edge
local FLAT_ENOUGH = 0.6 -- Y of the ground normal
local SPAWN_CLEAR = 26 -- never pops up in plain sight closer than this
local SPARE_PER_SPECIES = 2
local HELLO_EVERY = 1.5 -- seconds between two voices, whoever they belong to
local SLOW_FRAME, FAST_FRAME = 1 / 35, 1 / 45
local TURN_SPEED = 7

local DETAILS: { [string]: boolean } = {
	Cheek = true, Lip = true, Tongue = true, Tooth = true, EyeGlint = true, EyeIris = true, Mouth = true,
	Medal = true, Bud = true, ScarfStripe = true, EarInner = true,
}

type Mood = "idle" | "walk" | "look" | "wave" | "follow" | "flee"
type Piece = { part: BasePart, offset: CFrame, size: Vector3, eye: boolean, arm: boolean, hinge: Vector3 }
type Body = { species: string, model: Model, pieces: { Piece }, parts: { BasePart }, details: { BasePart }, lift: number, height: number, hasArm: boolean }
type Zone = { part: BasePart, center: Vector3, radius: number, count: number, spotId: string?, listed: string?, distance: number, living: number }
type Wild = {
	body: Body,
	motion: string,
	guest: boolean,
	zone: Zone,
	position: Vector3, -- on the ground
	groundY: number,
	groundAt: number,
	yaw: number,
	mood: Mood,
	moodUntil: number,
	goal: Vector3,
	reactAt: number,
	bob: number,
	shown: number, -- 0 = still in the ground, 1 = here
	leaving: boolean,
	skipped: number,
	index: number,
	phase: number,
	blinkAt: number,
	closed: boolean,
	detailed: boolean,
}

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()

local WildlifeController = {}

local started = false
local clock = 0
local frame = 0
local nextScan = 0
local nextHello = 0
local frameTime = 1 / 60
local slow = false
local calm = false
local building = false
local viewer = Vector3.zero
local hasBody = false
local serial = 0
local wilds: { Wild } = {}
local zones: { Zone } = {}
local anchors: { Vector3 } = {}
local spare: { [string]: { Body } } = {}
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.RespectCanCollide = true

local function flatDistance(a: Vector3, b: Vector3): number
	local dx, dz = a.X - b.X, a.Z - b.Z
	return math.sqrt(dx * dx + dz * dz)
end

local function wrapAngle(angle: number): number
	return (angle + math.pi) % (2 * math.pi) - math.pi
end

-- Bodies ------------------------------------------------------------------------------------

-- May yield on the very first call, see AlienModels.build.
local function makeBody(species: string): Body?
	local pool = spare[species]
	local ready = if pool then table.remove(pool) else nil
	if ready then
		return ready
	end
	local def = Aliens.byId[species]
	if def == nil then
		return nil
	end
	local built = AlienModels.build(def.look, { size = Wildlife.pick(N.sizes, random:NextNumber()) })
	built.model.Name = "Wild"
	local body: Body = {
		species = species,
		model = built.model,
		pieces = {},
		parts = {},
		details = {},
		lift = built.lift,
		height = built.size.Y,
		hasArm = false,
	}
	local pivot = built.model:GetPivot()
	for _, item in built.model:GetDescendants() do
		if item:IsA("Light") or item:IsA("ParticleEmitter") then
			item:Destroy() -- a dozen of them would eat the light budget of the site
		elseif item:IsA("BasePart") then
			item.CastShadow = item.Name == "Body"
			local offset = pivot:ToObjectSpace(item.CFrame)
			local hinge = item:GetAttribute("Hinge")
			local at = if typeof(hinge) == "Vector3" then hinge else offset.Position
			local isArm = item.Name == "Arm" and at.X > 0
			body.hasArm = body.hasArm or isArm
			table.insert(body.pieces, {
				part = item,
				offset = offset,
				size = item.Size,
				eye = item:GetAttribute("Role") == "eye",
				arm = isArm,
				hinge = at,
			})
			table.insert(body.parts, item)
			if DETAILS[item.Name] then
				table.insert(body.details, item)
			end
		end
	end
	return body
end

local function setDetails(wild: Wild, shown: boolean)
	if wild.detailed == shown then
		return
	end
	wild.detailed = shown
	for _, part in wild.body.details do
		part.LocalTransparencyModifier = if shown then 0 else 1
	end
end

local function setBlink(wild: Wild, closed: boolean)
	wild.closed = closed
	for _, piece in wild.body.pieces do
		if piece.eye then
			piece.part.Size = if closed then piece.size * Vector3.new(1, 0.12, 1) else piece.size
		end
	end
end

local function remove(index: number)
	local wild = wilds[index]
	wilds[index] = wilds[#wilds]
	wilds[#wilds] = nil
	setBlink(wild, false)
	setDetails(wild, true)
	wild.body.model.Parent = nil
	local pool = spare[wild.body.species]
	if pool == nil then
		pool = {}
		spare[wild.body.species] = pool
	end
	if #pool < SPARE_PER_SPECIES then
		table.insert(pool, wild.body)
	else
		wild.body.model:Destroy()
	end
end

-- Places ------------------------------------------------------------------------------------

-- Ground below a point: height, or nil where nobody can stand.
local function groundAt(x: number, y: number, z: number, up: number, down: number): number?
	local hit = workspace:Raycast(Vector3.new(x, y + up, z), Vector3.new(0, -(up + down), 0), groundParams)
	if hit == nil or hit.Normal.Y < FLAT_ENOUGH then
		return nil
	end
	return hit.Position.Y
end

local function isFree(x: number, z: number, who: Wild?): boolean
	local point = Vector3.new(x, 0, z)
	for _, anchor in anchors do
		if flatDistance(anchor, point) < N.anchorClear then
			return false -- the real catch happens there
		end
	end
	for _, other in wilds do
		if other ~= who and flatDistance(other.position, point) < 4 then
			return false
		end
	end
	return true
end

local function randomIn(zone: Zone): (number, number)
	local angle, reach = random:NextNumber(0, 2 * math.pi), zone.radius * math.sqrt(random:NextNumber())
	return zone.center.X + math.sin(angle) * reach, zone.center.Z + math.cos(angle) * reach
end

local function isWatched(position: Vector3): boolean
	local camera = workspace.CurrentCamera
	if camera == nil then
		return false
	end
	local offset = position - camera.CFrame.Position
	return offset.Magnitude > 0.1 and offset.Unit:Dot(camera.CFrame.LookVector) > 0.4
end

-- A place in the zone to appear at, or nil if none was found this time.
local function birthplace(zone: Zone): Vector3?
	for _ = 1, 6 do
		local x, z = randomIn(zone)
		local y = groundAt(x, zone.center.Y, z, 14, 26)
		if y and isFree(x, z, nil) then
			local position = Vector3.new(x, y, z)
			local distance = (position - viewer).Magnitude
			if distance > SPAWN_CLEAR and (distance > MIDDLE or not isWatched(position)) then
				return position
			end
		end
	end
	return nil
end

-- A straight way that does not run into a tree, or nil.
local function wayTo(wild: Wild, x: number, z: number): Vector3?
	local from = wild.position + Vector3.new(0, 1.4, 0)
	local delta = Vector3.new(x - from.X, 0, z - from.Z)
	if delta.Magnitude < 1 then
		return nil
	end
	local hit = workspace:Raycast(from, delta, groundParams)
	if hit and hit.Normal.Y < FLAT_ENOUGH then -- a gentle slope is no obstacle
		local free = hit.Distance - 2.5
		if free < 3 then
			return nil
		end
		delta = delta.Unit * free
	end
	return wild.position + delta
end

-- Behaviour ---------------------------------------------------------------------------------

local function setMood(wild: Wild, mood: Mood, seconds: number)
	wild.mood = mood
	wild.moodUntil = clock + seconds
end

local function rest(wild: Wild)
	setMood(wild, "idle", random:NextNumber(1.4, 5))
end

local function wander(wild: Wild)
	for _ = 1, 3 do
		local x, z = randomIn(wild.zone)
		if isFree(x, z, wild) then
			local goal = wayTo(wild, x, z)
			if goal then
				wild.goal = goal
				setMood(wild, "walk", 12)
				return
			end
		end
	end
	rest(wild)
end

local function say(wild: Wild, cue: string, volume: number)
	if clock >= nextHello then
		nextHello = clock + HELLO_EVERY
		-- Small ones have high voices.
		AudioController.play(cue, { volume = volume, speed = math.clamp(2.2 / wild.body.height, 0.75, 1.5) })
	end
end

local function flee(wild: Wild, player: Vector3)
	local away = Vector3.new(wild.position.X - player.X, 0, wild.position.Z - player.Z)
	away = if away.Magnitude > 0.1 then away.Unit else Vector3.xAxis
	-- Not straight back, and rather towards home when it is already at the edge.
	local home = Vector3.new(wild.zone.center.X - wild.position.X, 0, wild.zone.center.Z - wild.position.Z)
	if home.Magnitude > wild.zone.radius then
		away += home.Unit * 0.8
	end
	local turn = CFrame.Angles(0, random:NextNumber(-0.6, 0.6), 0)
	local target = wild.position + turn * (away.Unit * 11)
	local goal = wayTo(wild, target.X, target.Z)
	if goal == nil then
		local side = turn * Vector3.new(-away.Z, 0, away.X).Unit * 9
		goal = wayTo(wild, wild.position.X + side.X, wild.position.Z + side.Z)
	end
	wild.goal = goal or wild.position
	wild.reactAt = clock + 4
	setMood(wild, "flee", 1.7)
	say(wild, "world.hop", 0.6)
end

-- Looks after the player: who is close is noticed, who is too close is left alone.
local function notice(wild: Wild)
	if not hasBody or math.abs(viewer.Y - wild.position.Y) > 12 then
		return
	end
	local distance = flatDistance(wild.position, viewer)
	if distance < N.shy and wild.mood ~= "flee" then
		flee(wild, viewer)
	elseif distance < N.notice and clock >= wild.reactAt and (wild.mood == "idle" or wild.mood == "walk") then
		wild.reactAt = clock + N.reactEvery * random:NextNumber(0.8, 1.5)
		local reaction = Wildlife.pick(N.reactions, random:NextNumber())
		if reaction == "follow" then
			setMood(wild, "follow", N.followSeconds)
		elseif reaction == "wave" then
			setMood(wild, "wave", 2.2)
		else
			setMood(wild, "look", 3)
		end
		say(wild, "world.hello", 0.7)
	end
end

local function faceTo(wild: Wild, target: Vector3, deltaTime: number)
	local dx, dz = wild.position.X - target.X, wild.position.Z - target.Z
	if dx * dx + dz * dz < 0.01 then
		return
	end
	local difference = wrapAngle(math.atan2(dx, dz) - wild.yaw)
	wild.yaw = wrapAngle(wild.yaw + difference * (1 - math.exp(-TURN_SPEED * deltaTime)))
end

-- Moves towards a point. Returns false when it arrived or cannot go on.
local function goTo(wild: Wild, target: Vector3, speed: number, deltaTime: number): boolean
	local delta = Vector3.new(target.X - wild.position.X, 0, target.Z - wild.position.Z)
	local left = delta.Magnitude
	if left < 0.4 then
		return false
	end
	faceTo(wild, target, deltaTime)
	if wild.motion == "bounce" and not calm then
		-- Same rhythm as Motion.offset: forward in the air, nearly still on the ground.
		speed *= 0.35 + 1.05 * math.abs(math.sin((clock + wild.phase) * 4))
	end
	local step = delta.Unit * math.min(left, speed * deltaTime)
	local x, z = wild.position.X + step.X, wild.position.Z + step.Z
	if clock >= wild.groundAt then
		wild.groundAt = clock + GROUND_EVERY
		local ahead = delta.Unit * math.min(left, 0.8)
		local y = groundAt(x + ahead.X, wild.groundY, z + ahead.Z, STEP_UP, STEP_DOWN)
		if y == nil then
			return false
		end
		wild.groundY = y
	end
	local y = wild.position.Y + (wild.groundY - wild.position.Y) * (1 - math.exp(-10 * deltaTime))
	wild.position = Vector3.new(x, y, z)
	return true
end

-- One step of the state machine. Returns how lively it moves right now.
local function behave(wild: Wild, deltaTime: number): number
	local gait = N.gaits[wild.motion] or N.gaits.wobble
	if not wild.leaving then
		notice(wild)
	end
	local over = clock >= wild.moodUntil
	local mood = wild.mood
	if mood == "walk" then
		if over or not goTo(wild, wild.goal, gait.walk, deltaTime) then
			rest(wild)
			return 0.7
		end
		return gait.bob
	elseif mood == "flee" then
		if over or not goTo(wild, wild.goal, gait.flee, deltaTime) then
			setMood(wild, "look", 1.6) -- a curious look back
			return 1
		end
		return gait.bob * 1.4
	elseif mood == "follow" then
		local tooFar = flatDistance(wild.position, wild.zone.center) > wild.zone.radius * 1.5
		if over or tooFar or not hasBody then
			setMood(wild, "wave", 2)
			return 1
		end
		if flatDistance(wild.position, viewer) > N.followGap and goTo(wild, viewer, gait.walk * 1.7, deltaTime) then
			return gait.bob * 1.1
		end
		faceTo(wild, viewer, deltaTime)
		return 0.8
	elseif mood == "look" or mood == "wave" then
		if over then
			rest(wild)
		elseif hasBody then
			faceTo(wild, viewer, deltaTime)
		end
		return if mood == "wave" then 1.1 else 0.7
	end
	if over then
		wander(wild)
	end
	return 0.7
end

-- Drawing -----------------------------------------------------------------------------------

local function draw(wild: Wild)
	local body = wild.body
	local time = clock + wild.phase
	local root = CFrame.new(wild.position - Vector3.new(0, (1 - wild.shown) * body.height * 1.2, 0)) * CFrame.Angles(0, wild.yaw, 0)
	local squash = 1
	local waving = wild.mood == "wave"
	if not calm then
		root *= Motion.offset(wild.motion, time, wild.bob)
		if wild.motion == "bounce" then
			local ground = 1 - math.abs(math.sin(time * 4))
			squash = 1 - 0.09 * wild.bob * ground * ground * ground
		end
		if waving and not body.hasArm then
			root *= CFrame.Angles(0, 0, math.sin(time * 9) * 0.16)
		end
	elseif waving then
		root *= CFrame.Angles(0, 0, 0.12) -- a still, friendly tilt
	end
	root *= CFrame.new(0, body.lift, 0)
	local stretch = Vector3.new(2 - squash, squash, 2 - squash)
	for _, piece in body.pieces do
		local offset = piece.offset
		if piece.eye and wild.closed then
			offset = offset.Rotation + Vector3.new(offset.X, piece.hinge.Y + (offset.Y - piece.hinge.Y) * 0.12, offset.Z)
		elseif piece.arm and waving then
			local lift = 1.9 + (if calm then 0 else math.sin(time * 13) * 0.45)
			offset = CFrame.new(piece.hinge) * CFrame.Angles(0, 0, lift) * CFrame.new(-piece.hinge) * offset
		end
		table.insert(moveParts, piece.part)
		table.insert(moveFrames, root * (offset.Rotation + offset.Position * stretch))
	end
end

-- Population --------------------------------------------------------------------------------

local function readZones()
	table.clear(zones)
	table.clear(anchors)
	local siteId = State.getSite()
	local site = Sites.byId[siteId]
	local world = workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild(siteId)
	if site == nil or world == nil or folder == nil then
		return
	end
	groundParams.FilterDescendantsInstances = { workspace.Terrain :: Instance, folder }
	for _, part in CollectionService:GetTagged(N.tag) do
		if not part:IsA("BasePart") or not part:IsDescendantOf(folder) then
			continue
		end
		local radius = part:GetAttribute("Radius")
		local count = part:GetAttribute("Count")
		local spotId, listed = part:GetAttribute("SpotId"), part:GetAttribute("Species")
		local reach = if type(radius) == "number" then math.clamp(radius, 6, 80) else N.defaultRadius
		table.insert(zones, {
			part = part,
			center = part.Position,
			radius = reach,
			count = if type(count) == "number" then math.clamp(math.floor(count), 0, 6) else N.defaultCount,
			spotId = if type(spotId) == "string" then spotId else nil,
			listed = if type(listed) == "string" and listed ~= "" then listed else nil,
			distance = math.max(0, flatDistance(part.Position, viewer) - reach),
			living = 0,
		})
	end
	table.sort(zones, function(a: Zone, b: Zone): boolean
		return a.distance < b.distance
	end)
	for _, spotId in site.spots do
		local anchor = SpotController.getAnchor(spotId)
		if anchor then
			table.insert(anchors, anchor.Position)
		end
	end
end

local function spawnWild(zone: Zone, species: string, isGuest: boolean)
	building = true
	local position = birthplace(zone)
	local body = if position then makeBody(species) else nil
	building = false
	if position == nil or body == nil then
		return
	end
	serial += 1
	local wild: Wild = {
		body = body,
		motion = Aliens.byId[species].look.motion,
		guest = isGuest,
		zone = zone,
		position = position,
		groundY = position.Y,
		groundAt = 0,
		yaw = random:NextNumber(-math.pi, math.pi),
		mood = "idle",
		moodUntil = clock + random:NextNumber(0.5, 3),
		goal = position,
		reactAt = clock + 2,
		bob = 0.7,
		shown = 0,
		leaving = false,
		skipped = 0,
		index = serial,
		phase = random:NextNumber(0, 10),
		blinkAt = clock + random:NextNumber(1, 4),
		closed = false,
		detailed = true,
	}
	table.insert(wilds, wild)
	draw(wild)
	body.model.Parent = Fx.folder()
end

local function readSpeed()
	slow = if slow then frameTime > FAST_FRAME else frameTime > SLOW_FRAME
	calm = Motion.isReduced()
end

local function scan()
	readSpeed()
	readZones()
	local night = State.isNight()
	local siteId = State.getSite()
	local limit = if slow or calm then N.maxActiveLow else N.maxActive

	local living, guests = 0, 0
	for _, wild in wilds do
		-- The list of zones is new on every scan; the part tells which one it is.
		local zone: Zone? = nil
		for _, candidate in zones do
			if candidate.part == wild.zone.part then
				zone = candidate
			end
		end
		if zone == nil or (wild.position - viewer).Magnitude > N.cullRange then
			wild.leaving = true
			continue
		end
		wild.zone = zone
		local welcome = if wild.guest
			then Wildlife.guest(siteId, zone.spotId, night) == wild.body.species
			else table.find(Wildlife.species(siteId, zone.spotId, zone.listed, night), wild.body.species) ~= nil
		if not welcome or living >= limit then
			wild.leaving = true
		end
		if not wild.leaving then
			living += 1
			if wild.guest then
				guests += 1
			else
				zone.living += 1
			end
		end
	end

	-- One new alien per scan at most, for the nearest zone that lacks one.
	if building or #wilds >= limit then
		return
	end
	for _, zone in zones do
		if zone.distance > N.spawnRange then
			break
		end
		local visitor = if guests == 0 then Wildlife.guest(siteId, zone.spotId, night) else nil
		if visitor then
			task.spawn(spawnWild, zone, visitor, true)
			return
		end
		local wanted = if night then math.ceil(zone.count * N.nightShare) else zone.count
		if zone.living < wanted then
			local list = Wildlife.species(siteId, zone.spotId, zone.listed, night)
			if #list > 0 then
				task.spawn(spawnWild, zone, list[random:NextInteger(1, #list)], false)
				return
			end
		end
	end
end

-- Every frame -------------------------------------------------------------------------------

-- Every how many frames this alien is worth an update.
local function rhythm(wild: Wild, distance: number): number
	if distance > 14 and not isWatched(wild.position) then
		return BEHIND_EVERY
	end
	return if distance < NEAR then 1 elseif distance < MIDDLE then 2 else 4
end

local function updateWild(wild: Wild, distance: number, deltaTime: number): boolean
	local target = if wild.leaving then 0 else 1
	if wild.shown ~= target then
		local step = deltaTime / (if calm then 0.2 else 0.45)
		wild.shown = if target == 1 then math.min(1, wild.shown + step) else math.max(0, wild.shown - step)
		if wild.leaving and wild.shown <= 0 then
			return false
		end
	end
	local bob = behave(wild, deltaTime)
	wild.bob += (bob - wild.bob) * (1 - math.exp(-6 * deltaTime))
	setDetails(wild, distance < DETAIL_RANGE)
	if clock >= wild.blinkAt then
		setBlink(wild, not wild.closed and distance < DETAIL_RANGE)
		wild.blinkAt = clock + (if wild.closed then 0.13 else random:NextNumber(2, 5))
	end
	draw(wild)
	return true
end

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
		local camera = workspace.CurrentCamera
		if camera then
			viewer = camera.CFrame.Position
		end
	end
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan()
	end
	for index = #wilds, 1, -1 do
		local wild = wilds[index]
		wild.skipped += step
		local distance = (wild.position - viewer).Magnitude
		if (frame + wild.index) % rhythm(wild, distance) == 0 then
			local elapsed = math.min(wild.skipped, 0.25)
			wild.skipped = 0
			if not updateWild(wild, distance, elapsed) then
				remove(index)
			end
		end
	end
	if #moveParts > 0 then
		workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveFrames)
	end
end

function WildlifeController.getCount(): number
	return #wilds
end

function WildlifeController.start()
	if started then
		return
	end
	started = true
	RunService.PreRender:Connect(onFrame)
end

return WildlifeController
