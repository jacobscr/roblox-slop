--!strict
-- Plays the scenes of Config/Scenes around the player: small groups of aliens that dance, bathe, queue or sleep.
-- Only decor on this client: no Humanoid, no collisions, not catchable, nothing of value. Where everybody is comes from
-- Logic/Choreo and the server clock, so all players see the same show without a single remote.
-- Only near scenes are live (Scenes.numbers.maxCast aliens at most). Start it after LightingController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Life = require(Shared.Config.Life)
local Scenes = require(Shared.Config.Scenes)
local Sites = require(Shared.Config.Sites)
local Choreo = require(Shared.Logic.Choreo)

local State = require(script.Parent.Parent.State)
local CastBody = require(script.Parent.Parent.Util.CastBody)
local Fx = require(script.Parent.Parent.Util.Fx)
local Cost = require(script.Parent.Parent.Util.Cost)
local Motion = require(script.Parent.Parent.Util.Motion)
local AudioController = require(script.Parent.AudioController)

local N = Scenes.numbers

local SCAN_SECONDS = 0.5
local NEAR, MIDDLE = 40, 85 -- every frame, every 2nd frame, farther away every 4th
local BEHIND_EVERY = 6
local DETAIL_RANGE = 50
local BEAT_RANGE = 55 -- splashes and dust farther away are not worth it
local CELL = 1.5 -- studs; the ground is measured once per cell while a scene is live
local RAYS_PER_FRAME = 10
local RAY_UP, RAY_DOWN = 5, 14
local GREET_HEIGHT = 12
local JUMP_SPEED = 22 -- upward speed of the player that counts as a jump
local JUMP_SHARE = 0.55 -- seconds of the answering hop
local SOUND_EVERY = 1.2
local SLOW_FRAME, FAST_FRAME = 1 / 35, 1 / 45
local TURN_SPEED = 12
local BUBBLE = Color3.fromRGB(206, 240, 255)

-- They keep their eyes on the way, so they do not turn around to wave.
local BUSY: { [string]: boolean } = { line = true, race = true, tag = true, ride = true, swim = true }

export type HatKind = "bubble" | "flower" | "foam"

type Member = {
	index: number,
	body: CastBody.Body,
	position: Vector3,
	yaw: number,
	floorY: number,
	push: Vector3, -- steps aside for the player
	shown: number, -- 0 = still in the ground, 1 = here
	leaving: boolean,
	waveFrom: number,
	waveUntil: number,
	hopAt: number,
	beat: number,
	blinkAt: number,
	bubble: Part?,
	skipped: number,
	placed: boolean,
}
type Live = {
	scene: Scenes.Scene,
	act: Scenes.Act,
	frame: CFrame,
	turn: number, -- yaw of the scene in radians
	members: { Member },
	wanted: number,
	leaving: boolean,
	distance: number, -- from the player to the nearest edge
	ground: { [number]: number },
	inside: boolean,
}
type Hat = { parts: { BasePart }, offsets: { CFrame } }

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()

local SceneController = {}

local started = false
local clock = 0
local frame = 0
local nextScan = 0
local nextSound = 0
local frameTime = 1 / 60
local slow, calm = false, false
local building = false
local viewer = Vector3.zero
local viewerSpeedY = 0
local hasBody = false
local jumping = false
local raysLeft = 0
local folder: Folder? = nil
local lives: { Live } = {}
local bubbles: { Part } = {} -- free ones
local hatReady: { [string]: number } = {}
local hats: { [string]: Hat } = {}
local hatOn: Hat? = nil
local hatUntil = 0
local pose = Choreo.new()
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}

type Puffer = { carrier: Part, splash: ParticleEmitter, dust: ParticleEmitter }
local puffers: { Puffer } = {} -- several, because an emitter only knows its last place in a frame
local nextPuffer = 1

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.RespectCanCollide = true

local function wrapAngle(angle: number): number
	return (angle + math.pi) % (2 * math.pi) - math.pi
end

local function sceneFolder(): Folder
	local existing = folder
	if existing then
		return existing
	end
	local created = Instance.new("Folder")
	created.Name = "Scenes"
	created.Parent = Fx.folder()
	folder = created
	return created
end

local function puff(position: Vector3, water: boolean, count: number)
	local puffer = puffers[nextPuffer]
	if puffer == nil then
		return
	end
	nextPuffer = nextPuffer % #puffers + 1
	puffer.carrier.Position = position
	local emitter = if water then puffer.splash else puffer.dust
	emitter:Emit(if calm then math.ceil(count / 2) else count)
end

local function say(cue: string, volume: number, speed: number)
	if clock >= nextSound then
		nextSound = clock + SOUND_EVERY
		AudioController.play(cue, { volume = volume, speed = speed })
	end
end

-- A hat for the player: only on this screen, only for fun. ------------------------------------

local function buildHat(kind: string): Hat
	local hat: Hat = { parts = {}, offsets = {} }
	local function add(size: Vector3, color: Color3, at: CFrame, clear: number?)
		local part = Fx.egg("Hat", size, color, Enum.Material.SmoothPlastic)
		part.Transparency = clear or 0
		part:SetAttribute("Clear", clear or 0)
		table.insert(hat.parts, part)
		table.insert(hat.offsets, at)
	end
	if kind == "bubble" then
		add(Vector3.one * 3.4, BUBBLE, CFrame.new(0, 0.1, 0), 0.75)
		add(Vector3.new(0.7, 0.45, 0.3), Color3.new(1, 1, 1), CFrame.new(0.8, 1.05, -1), 0.3)
	elseif kind == "foam" then
		for index = 1, 5 do
			local angle = index * 2.4
			local size = 1.1 - index * 0.1
			add(Vector3.one * size, Color3.new(1, 1, 1), CFrame.new(math.sin(angle) * 0.5, 0.65 + index * 0.13, math.cos(angle) * 0.45))
		end
	else
		local colors = { Color3.fromRGB(255, 158, 178), Color3.fromRGB(255, 240, 222), Color3.fromRGB(190, 150, 255) }
		for index = 1, 7 do
			local angle = 2 * math.pi * index / 7
			local at = CFrame.new(math.sin(angle) * 0.72, 0.55, math.cos(angle) * 0.72)
			add(Vector3.new(0.52, 0.42, 0.52), colors[index % #colors + 1], at)
		end
	end
	return hat
end

local function takeHatOff()
	local hat = hatOn
	hatOn = nil
	if hat then
		for _, part in hat.parts do
			part.Parent = nil
		end
	end
end

-- Cosmetic hat on the local player's head for some seconds. Replaces the one before.
function SceneController.wearHat(kind: HatKind, seconds: number?)
	local hat = hats[kind]
	if hat == nil then
		hat = buildHat(kind)
		hats[kind] = hat
	end
	takeHatOff()
	for _, part in hat.parts do
		part.Parent = sceneFolder()
	end
	hatOn = hat
	hatUntil = clock + (seconds or N.hatSeconds)
end

local function updateHat()
	local hat = hatOn
	if hat == nil then
		return
	end
	local character = localPlayer.Character
	local head = character and character:FindFirstChild("Head")
	if head == nil or not head:IsA("BasePart") or clock >= hatUntil then
		if head and head:IsA("BasePart") then
			puff(head.Position, false, 8)
			AudioController.play("world.pop", { volume = 0.5 })
		end
		takeHatOff()
		return
	end
	for index, part in hat.parts do
		local clear = part:GetAttribute("Clear")
		part.LocalTransparencyModifier = head.LocalTransparencyModifier -- first person
		if type(clear) == "number" and hatUntil - clock < 1 then
			part.Transparency = 1 - (1 - clear) * (hatUntil - clock)
		elseif type(clear) == "number" then
			part.Transparency = clear
		end
		table.insert(moveParts, part)
		table.insert(moveFrames, head.CFrame * hat.offsets[index])
	end
end

-- Cast --------------------------------------------------------------------------------------

local function dropBubble(member: Member)
	local shell = member.bubble
	member.bubble = nil
	if shell then
		shell.Parent = nil
		table.insert(bubbles, shell)
	end
end

local function removeMember(live: Live, index: number)
	local member = live.members[index]
	table.remove(live.members, index)
	dropBubble(member)
	CastBody.give(member.body)
end

local function cast(live: Live)
	building = true
	local taken: { [number]: boolean } = {}
	for _, member in live.members do
		taken[member.index] = true
	end
	local index = 1
	while taken[index] do
		index += 1
	end
	local act = live.act
	local body = CastBody.take(act.species[(index - 1) % #act.species + 1], act.size)
	building = false
	if body == nil then
		live.wanted = 0 -- unknown species, the spec reports it
		return
	end
	if live.leaving or index > live.wanted then
		CastBody.give(body)
		return
	end
	local wear = act.wear
	local item = if wear then wear[(index - 1) % #wear + 1] else ""
	CastBody.dress(body, if item ~= "" then item else nil)
	body.model.Name = `Scene_{live.scene.id}_{index}`
	if index == 1 then
		body.model:AddTag("SP_Reacts") -- one per scene, counted by tools/liveliness.py
	else
		body.model:RemoveTag("SP_Reacts")
	end
	table.insert(live.members, {
		index = index,
		body = body,
		position = live.frame.Position,
		yaw = 0,
		floorY = live.frame.Position.Y,
		push = Vector3.zero,
		shown = 0,
		leaving = false,
		waveFrom = 0,
		waveUntil = 0,
		hopAt = -10,
		beat = -1,
		blinkAt = clock + random:NextNumber(1, 4),
		bubble = nil,
		skipped = 0,
		placed = false,
	})
end

-- Height of the ground under a point of the scene. Every cell is measured once; until then the plan counts.
local function groundOf(live: Live, x: number, z: number, planned: number): number?
	local cellX, cellZ = math.floor(x / CELL + 0.5), math.floor(z / CELL + 0.5)
	-- Ways cross themselves on two levels nowhere, so one height per cell is enough.
	local key = cellX * 65536 + cellZ
	local known = live.ground[key]
	if known then
		return known
	end
	if raysLeft <= 0 then
		return nil
	end
	raysLeft -= 1
	local from = Vector3.new(cellX * CELL, planned + RAY_UP, cellZ * CELL)
	local hit = Workspace:Raycast(from, Vector3.new(0, -(RAY_UP + RAY_DOWN), 0), groundParams)
	local height = if hit then hit.Position.Y else planned
	live.ground[key] = height
	return height
end

-- Player ------------------------------------------------------------------------------------

local function distanceTo(live: Live): number
	local offset = viewer - live.frame.Position
	return math.sqrt(offset.X * offset.X + offset.Z * offset.Z) - live.scene.radius
end

local function greet(live: Live)
	local meet = live.scene.meet
	if meet.wave then
		for _, member in live.members do
			member.waveFrom = clock + member.index * 0.18
			member.waveUntil = member.waveFrom + 2.4
		end
		if not live.members[1] or live.members[1].body.closed then
			return -- asleep, nobody shouts
		end
		nextSound = clock + SOUND_EVERY -- a greeting goes before splashes and bounces
		AudioController.play("world.hello", { volume = 0.6, speed = 1.1 })
	end
end

local function meetPlayer(live: Live)
	local close = hasBody and math.abs(viewer.Y - live.frame.Position.Y) < GREET_HEIGHT
	local distance = distanceTo(live)
	local inside = close and distance < N.greetRange
	if inside and not live.inside and #live.members > 0 then
		greet(live)
	end
	live.inside = inside
	local hat = live.scene.meet.hat
	if hat and inside and distance < 0 and clock >= (hatReady[live.scene.id] or 0) and hatOn == nil then
		local first = live.members[1]
		if first and first.shown >= 1 and not first.body.closed then
			hatReady[live.scene.id] = clock + N.hatEvery
			SceneController.wearHat(hat)
			puff(viewer + Vector3.new(0, 2, 0), false, 8)
			AudioController.play("world.item", { volume = 0.7 })
		end
	end
	if inside and jumping and live.scene.meet.dance then
		for _, member in live.members do
			if clock - member.hopAt > JUMP_SHARE then
				member.hopAt = clock + member.index * 0.07 -- they answer one after the other
			end
		end
		say("world.hop", 0.5, 1.2)
	end
end

-- Drawing -----------------------------------------------------------------------------------

local function drawBubble(member: Member, wanted: boolean, center: Vector3)
	if not wanted then
		if member.bubble then
			dropBubble(member)
			if (center - viewer).Magnitude < BEAT_RANGE then
				puff(center, false, 5)
			end
		end
		return
	end
	local shell = member.bubble
	if shell == nil then
		shell = table.remove(bubbles) or Fx.ball("SceneBubble", 1, BUBBLE, Enum.Material.SmoothPlastic)
		local new = shell :: Part
		new.Transparency = 0.74
		new.Reflectance = 0.12
		new.Size = Vector3.one * math.max(member.body.height, member.body.width) * 1.35
		new.Parent = member.body.model
		member.bubble = new
	end
	table.insert(moveParts, shell :: Part)
	table.insert(moveFrames, CFrame.new(center))
end

local function updateMember(live: Live, member: Member, now: number, distance: number, step: number): boolean
	local target = if member.leaving then 0 else 1
	if member.shown ~= target then
		local change = step / (if calm then 0.2 else 0.5)
		member.shown = if target == 1 then math.min(1, member.shown + change) else math.max(0, member.shown - change)
		if member.leaving and member.shown <= 0 then
			return false
		end
	end
	local body = member.body
	Choreo.pose(live.act.move, member.index, live.act.count, now, pose)

	-- From the frame of the scene into the world.
	local place = live.frame * Vector3.new(pose.x, 0, pose.z)
	local planned = live.frame.Position.Y + pose.floor
	if live.scene.meet.room then
		local away = Vector3.new(place.X - viewer.X, 0, place.Z - viewer.Z)
		local gap = away.Magnitude
		local wish = Vector3.zero
		if hasBody and gap < N.roomRange and gap > 0.05 and math.abs(viewer.Y - planned) < 8 then
			wish = away.Unit * (N.roomRange - gap)
		end
		member.push += (wish - member.push) * (1 - math.exp(-8 * step))
		place += member.push
	end
	local floorY = planned
	if not live.scene.fixed then
		floorY = groundOf(live, place.X, place.Z, planned) or member.floorY
	end
	if member.placed and not live.scene.fixed then
		member.floorY += (floorY - member.floorY) * (1 - math.exp(-14 * step))
	else
		member.floorY = floorY
	end

	-- Waving, and the hop that answers the player's jump.
	local wave = 0
	if clock >= member.waveFrom and clock < member.waveUntil and not pose.asleep then
		wave = math.min(1, (clock - member.waveFrom) * 5, (member.waveUntil - clock) * 5)
	end
	local yaw = live.turn + pose.yaw
	if wave > 0 and not BUSY[live.act.move.kind] then
		yaw = math.atan2(place.X - viewer.X, place.Z - viewer.Z)
	end
	if member.placed then
		member.yaw = wrapAngle(member.yaw + wrapAngle(yaw - member.yaw) * (1 - math.exp(-TURN_SPEED * step)))
	else
		member.yaw = yaw
	end
	member.placed = true
	local lift, roll, squash = pose.y, pose.roll, pose.squash
	local hop = (clock - member.hopAt) / JUMP_SHARE
	if hop > 0 and hop < 1 then
		lift += 4 * hop * (1 - hop) * 1.8
	end
	if wave > 0 and not body.hasArm then
		roll += math.sin(clock * 9) * 0.16 * wave
	end
	if calm then
		lift = if live.scene.fixed or pose.bubble then lift else lift * 0.35
		roll, squash = 0, 1
	end

	local feet = Vector3.new(place.X, member.floorY + lift, place.Z)
	member.position = feet
	local root = CFrame.new(feet - Vector3.new(0, (1 - member.shown) * body.height * 1.3, 0))
		* CFrame.Angles(0, member.yaw, 0)
		* CFrame.Angles(pose.pitch, 0, roll)
	if not calm and pose.lively > 0 then
		root *= Motion.offset(body.motion, clock + member.index * 1.7, pose.lively)
	end

	CastBody.setDetails(body, distance < DETAIL_RANGE)
	if pose.asleep then
		CastBody.setClosed(body, true)
	elseif clock >= member.blinkAt then
		CastBody.setClosed(body, not body.closed and distance < DETAIL_RANGE)
		member.blinkAt = clock + (if body.closed then 0.13 else random:NextNumber(2, 5))
	end
	CastBody.draw(body, root, squash, wave, if calm then 0 else clock, moveParts, moveFrames)
	drawBubble(member, pose.bubble and member.shown >= 1, feet + Vector3.new(0, body.height * 0.5, 0))

	if member.beat ~= pose.beat then
		if member.beat >= 0 and member.shown >= 1 and distance < BEAT_RANGE then
			local kind = live.act.move.kind
			if kind == "splash" or kind == "swim" then
				puff(Vector3.new(place.X, planned, place.Z), true, 6)
				say("world.splash", 0.35 * (1 - distance / BEAT_RANGE), 1.3)
			elseif kind == "jump" then
				puff(Vector3.new(place.X, member.floorY + 0.2, place.Z), false, 3)
				say("world.bounce", 0.3 * (1 - distance / BEAT_RANGE), 1.3)
			end
		end
		member.beat = pose.beat
	end
	return true
end

-- Which scenes are live -----------------------------------------------------------------------

local function clearAll()
	for index = #lives, 1, -1 do
		local live = lives[index]
		for number = #live.members, 1, -1 do
			removeMember(live, number)
		end
		lives[index] = nil
	end
end

-- Ways are long, so the player may be close to the far end.
local function edgeDistance(scene: Scenes.Scene, act: Scenes.Act, at: CFrame): number
	local best = (at.Position - viewer).Magnitude
	local points = act.move.points
	if points and not act.move.closed then
		for _, point in points do
			best = math.min(best, (at * point - viewer).Magnitude)
		end
	end
	return best - scene.radius
end

type Candidate = { scene: Scenes.Scene, act: Scenes.Act, frame: CFrame, distance: number, live: Live? }

local function scan()
	slow = if slow then frameTime > FAST_FRAME else frameTime > SLOW_FRAME
	calm = Motion.isReduced()
	local siteId = State.getSite()
	local site = Sites.byId[siteId]
	local world = Workspace:FindFirstChild("World")
	local here = world and world:FindFirstChild(siteId)
	if site == nil or here == nil then
		clearAll()
		return
	end
	groundParams.FilterDescendantsInstances = { Workspace.Terrain :: Instance, here }
	local night = State.isNight()

	local running: { [string]: Live } = {}
	for _, live in lives do
		if not live.leaving then
			running[live.scene.id] = live
		end
	end
	local candidates: { Candidate } = {}
	for _, scene in Scenes.bySite[siteId] or {} do
		local act = if night then scene.night else scene.day
		if act == nil then
			continue
		end
		local at = CFrame.new(site.origin + scene.at) * CFrame.Angles(0, math.rad(scene.yaw), 0)
		local live: Live? = running[scene.id]
		if live and live.act ~= act then
			live = nil -- day and night change the cast
		end
		local distance = edgeDistance(scene, act, at)
		if distance < (if live then N.sleepRange else N.wakeRange) then
			table.insert(candidates, { scene = scene, act = act, frame = at, distance = distance, live = live })
		end
	end
	-- Nearest first; what already plays gets a small lead, so nothing flickers at the limit.
	table.sort(candidates, function(a: Candidate, b: Candidate): boolean
		return a.distance - (if a.live then 15 else 0) < b.distance - (if b.live then 15 else 0)
	end)
	local limit = if slow or calm then N.maxCastLow else N.maxCast
	local used = 0
	local keep: { [Live]: boolean } = {}
	for _, candidate in candidates do
		if used + candidate.act.count > limit then
			continue
		end
		used += candidate.act.count
		local live = candidate.live
		if live == nil then
			live = {
				scene = candidate.scene,
				act = candidate.act,
				frame = candidate.frame,
				turn = math.rad(candidate.scene.yaw),
				members = {},
				wanted = candidate.act.count,
				leaving = false,
				distance = candidate.distance,
				ground = {},
				inside = false,
			}
			table.insert(lives, live :: Live)
		end
		local kept = live :: Live
		kept.distance = candidate.distance
		keep[kept] = true
	end
	local count, castCount = 0, 0
	for index = #lives, 1, -1 do
		local live = lives[index]
		if not keep[live] then
			live.leaving = true
			for _, member in live.members do
				member.leaving = true
			end
			if #live.members == 0 then
				table.remove(lives, index)
			end
		else
			count += 1
		end
		castCount += #live.members
	end
	local holder = sceneFolder()
	holder:SetAttribute("LiveScenes", count) -- for tests, see docs/integration/scenes-traffic.md
	holder:SetAttribute("LiveCast", castCount)
end

-- One new alien every second frame at most, the nearest scene first.
local function fill()
	if building or frame % 2 == 0 then
		return
	end
	local total = 0
	local best: Live? = nil
	for _, live in lives do
		total += #live.members
		if not live.leaving and #live.members < live.wanted and (best == nil or live.distance < best.distance) then
			best = live
		end
	end
	if best and total < N.maxCast then
		task.spawn(cast, best)
	end
end

-- Every frame -----------------------------------------------------------------------------------

local function rhythm(position: Vector3, distance: number): number
	local camera = Workspace.CurrentCamera
	if camera and distance > 16 then
		local offset = position - camera.CFrame.Position
		if offset.Magnitude > 0.1 and offset.Unit:Dot(camera.CFrame.LookVector) < 0.35 then
			return BEHIND_EVERY
		end
	end
	return if distance < NEAR then 1 elseif distance < MIDDLE then 2 else 4
end

local function readViewer()
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	hasBody = false
	jumping = false
	if root and root:IsA("BasePart") then
		viewer = root.Position
		hasBody = true
		local speed = root.AssemblyLinearVelocity.Y
		jumping = speed > JUMP_SPEED and viewerSpeedY <= JUMP_SPEED
		viewerSpeedY = speed
		return
	end
	local camera = Workspace.CurrentCamera
	if camera then
		viewer = camera.CFrame.Position
	end
end

local function onFrame(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	frame += 1
	frameTime += (step - frameTime) * 0.02
	raysLeft = RAYS_PER_FRAME
	readViewer()
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan()
	end
	fill()
	local now = Workspace:GetServerTimeNow()
	for _, live in lives do
		if not live.leaving then
			meetPlayer(live)
		end
		for index = #live.members, 1, -1 do
			local member = live.members[index]
			member.skipped += step
			local distance = (member.position - viewer).Magnitude
			if not member.placed or (frame + index) % rhythm(member.position, distance) == 0 then
				local elapsed = math.min(member.skipped, 0.25)
				member.skipped = 0
				local isNew = not member.placed
				if not updateMember(live, member, now, distance, elapsed) then
					removeMember(live, index)
				elseif isNew then
					member.body.model.Parent = sceneFolder()
				end
			end
		end
	end
	updateHat()
	if #moveParts > 0 then
		Workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveFrames)
	end
end

-- Public -----------------------------------------------------------------------------------------

-- Live scenes and the aliens in them.
function SceneController.getCounts(): (number, number)
	local scenes, members = 0, 0
	for _, live in lives do
		scenes += if live.leaving then 0 else 1
		members += #live.members
	end
	return scenes, members
end

-- Is the local player at a live scene right now? Its id, or nil. For music and hints.
function SceneController.getCurrent(): string?
	for _, live in lives do
		if live.inside and not live.leaving then
			return live.scene.id
		end
	end
	return nil
end

function SceneController.start()
	if started or not Life.alienScenes then
		return -- every scene has aliens in it
	end
	started = true
	for index = 1, 4 do
		local carrier = Fx.carrier(`ScenePuff_{index}`)
		local splash = Fx.emitter("Splash", carrier, { texture = nil, size = 0.55, lifetime = 0.6, speed = 9, gravity = 26, glow = 0.3, fade = 0.1 })
		splash.Color = ColorSequence.new(BUBBLE)
		local dust = Fx.emitter("Dust", carrier, { texture = nil, size = 0.5, lifetime = 0.5, speed = 5, gravity = 2, glow = 0.2, fade = 0.3 })
		dust.Color = ColorSequence.new(Color3.fromRGB(255, 240, 222))
		table.insert(puffers, { carrier = carrier, splash = splash, dust = dust })
	end
	localPlayer.CharacterRemoving:Connect(takeHatOff)
	RunService.PreRender:Connect(Cost.wrap("Scene", onFrame))
end

return SceneController
