--!strict
-- Draws the meteor showers of the current site: streaks, a soft puff and a glow at every impact.
-- The server sends the whole plan at the warning, so the flights need no more messages. Harmless and calm:
-- no camera shake, no flash, no streak close to the camera; reduced motion removes the flights.
--
-- For the UI: changed(view?), getView(), getTarget(), attachBanner(). `impact` fires for every landing.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local WorldEvents = require(Shared.Config.WorldEvents)

local Net = require(script.Parent.Parent.Net) :: any
local State = require(script.Parent.Parent.State)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local AudioController = require(script.Parent.AudioController)

export type View = {
	phase: "warning" | "falling",
	secondsLeft: number, -- until the first impact, or until the last one
	district: string,
	position: Vector3, -- middle of the zone
}

type Impact = { at: number, position: Vector3, state: "waiting" | "flying" | "done" }
type Shower = {
	id: number,
	site: string,
	district: string,
	center: Vector3,
	startsAt: number,
	endsAt: number,
	glow: number,
	touch: boolean, -- touching the glow pays; otherwise ShardService puts shards there
	impacts: { Impact },
	taken: { [number]: boolean },
}
type Streak = { part: Part, trail: Trail, from: Vector3, to: Vector3, landsAt: number, active: boolean }
type Glow = { index: number, disc: Part, core: Part?, position: Vector3, endsAt: number, phase: number }

local LOOK = WorldEvents.look
local TUTORIAL_DONE = 6
local STREAK_UP = 130
local STREAK_SIDE = 100
local STREAK_DISTANCE = 700 -- no streaks for a shower far away (after a flight)
local LATE = 0.4 -- an impact this old gets its glow without the show
local GLOW_FADE = 1.2
local DISC_SIZE = Vector3.new(7, 0.2, 7)
local DISC_CLEAR = 0.45
local CORE_HEIGHT = 1.7
local SOUND_RANGE = 160
local COLOR = Color3.fromRGB(255, 226, 140)
local WHITE = Color3.new(1, 1, 1)

local MeteorController = {}

local changed: Signal.Signal<View?> = Signal.new() -- warning, first impact, end (nil)
local impactSignal: Signal.Signal<Vector3> = Signal.new()
local collectedSignal: Signal.Signal<number, Vector3> = Signal.new() -- Stardust, place
MeteorController.changed = changed
MeteorController.impact = impactSignal
MeteorController.collected = collectedSignal

local started = false
local bannerAttached = false
local latest: { [string]: any } = {} -- newest valid message by site; it may arrive before the player does
local shower: Shower? = nil
local lastPhase = "" -- of the view the UI knows
local renderConnection: RBXScriptConnection? = nil
local calm = false
local clock = 0

local streaks: { Streak } = {}
local glows: { Glow } = {}
local spareDiscs: { Part } = {}
local spareCores: { Part } = {}
local puffPart: Part? = nil
local puff: ParticleEmitter? = nil

-- Pools ----------------------------------------------------------------------

local function newStreak(): Streak
	local part = Fx.ball("Meteor", 1.6, COLOR, Enum.Material.Neon)
	local upper, lower = Instance.new("Attachment"), Instance.new("Attachment")
	upper.Position = Vector3.new(0, 0.7, 0)
	lower.Position = Vector3.new(0, -0.7, 0)
	upper.Parent = part
	lower.Parent = part
	local trail = Instance.new("Trail")
	trail.Attachment0 = upper
	trail.Attachment1 = lower
	trail.Lifetime = 0.45
	trail.LightEmission = 1
	trail.LightInfluence = 0
	trail.FaceCamera = true
	trail.Color = ColorSequence.new(WHITE, COLOR)
	trail.Transparency = NumberSequence.new(0.2, 1)
	trail.WidthScale = NumberSequence.new(1, 0)
	trail.Parent = part
	return { part = part, trail = trail, from = Vector3.zero, to = Vector3.zero, landsAt = 0, active = false }
end

-- A free streak; nil when all are in the air. That impact then only shows its glow.
local function takeStreak(): Streak?
	for _, streak in streaks do
		if not streak.active then
			return streak
		end
	end
	if #streaks < LOOK.streaks then
		local created = newStreak()
		table.insert(streaks, created)
		return created
	end
	return nil
end

local function dropStreak(streak: Streak)
	streak.active = false
	streak.part.Parent = nil
end

local function removeGlow(index: number)
	local glow = glows[index]
	glow.disc.Parent = nil
	table.insert(spareDiscs, glow.disc)
	if glow.core then
		glow.core.Parent = nil
		table.insert(spareCores, glow.core)
	end
	table.remove(glows, index)
end

local function addGlow(current: Shower, index: number)
	if current.taken[index] then
		return
	end
	local impact = current.impacts[index]
	local disc = table.remove(spareDiscs) or Fx.egg("MeteorGlow", DISC_SIZE, COLOR, Enum.Material.Neon)
	disc.Transparency = DISC_CLEAR
	disc.Position = impact.position + Vector3.new(0, 0.1, 0)
	disc.Parent = Fx.folder()
	local core: Part? = nil
	if current.touch then -- something to pick up
		local ball = table.remove(spareCores) or Fx.ball("MeteorCore", 1.1, WHITE, Enum.Material.Neon)
		ball.Transparency = 0
		ball.Position = impact.position + Vector3.new(0, CORE_HEIGHT, 0)
		ball.Parent = Fx.folder()
		core = ball
	end
	table.insert(glows, {
		index = index,
		disc = disc,
		core = core,
		position = impact.position,
		endsAt = impact.at + current.glow,
		phase = index * 1.3,
	})
end

local function sparkle(position: Vector3, count: number)
	local part, emitter = puffPart, puff
	if part == nil or emitter == nil then
		local created = Fx.carrier("MeteorPuff")
		local made = Fx.emitter("Puff", created, {
			texture = nil,
			size = 0.9,
			lifetime = 0.9,
			speed = 13,
			gravity = 14,
			glow = 1,
			fade = 0,
		})
		made.Color = ColorSequence.new(COLOR, WHITE)
		puffPart, puff = created, made
		part, emitter = created, made
	end
	(part :: Part).Position = position + Vector3.new(0, 0.6, 0);
	(emitter :: ParticleEmitter):Emit(if calm then math.ceil(count / 2) else count)
end

local function clear()
	for _, streak in streaks do
		dropStreak(streak)
	end
	for index = #glows, 1, -1 do
		removeGlow(index)
	end
end

-- Flight -----------------------------------------------------------------------

local function eyePosition(): Vector3
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame.Position else Vector3.zero
end

-- Shortest distance from a point to the line between a and b.
local function gapTo(point: Vector3, a: Vector3, b: Vector3): number
	local along = b - a
	local share = math.clamp((point - a):Dot(along) / math.max(along:Dot(along), 1e-6), 0, 1)
	return (a + along * share - point).Magnitude
end

-- All streaks of a shower come from the same side of the sky. nil when even the other side would pass
-- right in front of the camera.
local function startPoint(current: Shower, target: Vector3, eye: Vector3): Vector3?
	local angle = current.id * 2.4
	local side = Vector3.new(math.cos(angle), 0, math.sin(angle)) * STREAK_SIDE
	for _, offset in { side, -side } do
		local from = target + offset + Vector3.new(0, STREAK_UP, 0)
		if gapTo(eye, from, target) >= LOOK.cameraGap then
			return from
		end
	end
	return nil
end

local function land(current: Shower, index: number, quiet: boolean)
	local impact = current.impacts[index]
	impact.state = "done"
	addGlow(current, index)
	if quiet then
		return
	end
	local distance = (impact.position - eyePosition()).Magnitude
	if distance < LOOK.impactDistance then
		sparkle(impact.position, LOOK.impactParticles)
	end
	if distance < SOUND_RANGE then
		AudioController.play("catch.land", { volume = 0.8 * (1 - distance / SOUND_RANGE), speed = 0.7 })
	end
	impactSignal:Fire(impact.position)
end

local function launch(current: Shower, index: number)
	local impact = current.impacts[index]
	impact.state = "flying"
	local eye = eyePosition()
	if calm or (impact.position - eye).Magnitude > STREAK_DISTANCE then
		return
	end
	local from = startPoint(current, impact.position, eye)
	local streak = if from then takeStreak() else nil
	if from == nil or streak == nil then
		return
	end
	streak.active = true
	streak.from = from
	streak.to = impact.position
	streak.landsAt = impact.at
	streak.part.Position = from
	streak.part.Parent = Fx.folder()
	streak.trail:Clear() -- otherwise a line leads here from the last impact
end

local function updateImpacts(current: Shower, now: number)
	for index, impact in current.impacts do
		if impact.state ~= "done" and now >= impact.at then
			land(current, index, now > impact.at + LATE)
		elseif impact.state == "waiting" and now >= impact.at - LOOK.streakTime then
			launch(current, index)
		end
	end
end

local function updateStreaks(now: number)
	for _, streak in streaks do
		if streak.active then
			local share = 1 - (streak.landsAt - now) / LOOK.streakTime
			if share >= 1 then
				dropStreak(streak)
			else
				streak.part.Position = streak.from:Lerp(streak.to, math.clamp(share, 0, 1))
			end
		end
	end
end

local function updateGlows(now: number)
	for index = #glows, 1, -1 do
		local glow = glows[index]
		local left = glow.endsAt - now
		if left <= 0 then
			removeGlow(index)
			continue
		end
		local strength = math.min(1, left / GLOW_FADE)
		local wave = if calm then 0 else math.sin(clock * 2 + glow.phase) * 0.1
		glow.disc.Transparency = 1 - (1 - DISC_CLEAR + wave) * strength
		local core = glow.core
		if core then
			core.Transparency = 1 - strength
			core.Position = glow.position + Vector3.new(0, CORE_HEIGHT + wave * 3, 0)
		end
	end
end

-- View for the UI --------------------------------------------------------------

function MeteorController.getView(): View?
	local current = shower
	if current == nil then
		return nil
	end
	local now = Workspace:GetServerTimeNow()
	if now < current.startsAt then
		return {
			phase = "warning",
			secondsLeft = current.startsAt - now,
			district = current.district,
			position = current.center,
		}
	elseif now < current.endsAt then
		return {
			phase = "falling",
			secondsLeft = current.endsAt - now,
			district = current.district,
			position = current.center,
		}
	end
	return nil
end

local function announceView()
	local current = shower
	local phase = ""
	if current then
		local now = Workspace:GetServerTimeNow()
		phase = if now < current.startsAt then "warning" elseif now < current.endsAt then "falling" else ""
	end
	if phase ~= lastPhase then
		lastPhase = phase
		changed:Fire(MeteorController.getView())
	end
end

local function finish()
	shower = nil
	clear()
	if renderConnection then
		renderConnection:Disconnect()
		renderConnection = nil
	end
	announceView()
end

local function onRender(deltaTime: number)
	clock += deltaTime
	local current = shower
	if current == nil then
		finish()
		return
	end
	local now = Workspace:GetServerTimeNow()
	updateImpacts(current, now)
	updateStreaks(now)
	updateGlows(now)
	announceView()
	if now > current.endsAt + current.glow + 1 then
		finish()
	end
end

-- Where a compass arrow should point during warning and shower.
function MeteorController.getTarget(): { kind: string, position: Vector3, color: Color3 }?
	local view = MeteorController.getView()
	return if view then { kind = "meteor", position = view.position, color = COLOR } else nil
end

-- The UI layer calls this once when it shows its own warning; then the plain toast stays away.
function MeteorController.attachBanner()
	bannerAttached = true
end

-- Messages ---------------------------------------------------------------------

local function readImpacts(raw: any): { Impact }
	local impacts: { Impact } = {}
	for _, entry in raw do
		if type(entry) == "table" and type(entry.at) == "number" and typeof(entry.position) == "Vector3" then
			table.insert(impacts, { at = entry.at, position = entry.position, state = "waiting" })
		end
	end
	return impacts
end

-- Starts what the newest message for the current site describes, unless it runs already or is over.
local function adopt()
	local message = latest[State.getSite()]
	if message == nil then
		return
	end
	if Workspace:GetServerTimeNow() > message.endsAt + message.glow then
		latest[message.site] = nil
		return
	end
	local known = shower
	if known and known.id == message.id then
		return
	end
	clear()
	local taken: { [number]: boolean } = {}
	for _, index in message.taken do
		taken[index] = true
	end
	calm = Motion.isReduced()
	shower = {
		id = message.id,
		site = message.site,
		district = if type(message.district) == "string" then message.district else "",
		center = message.center,
		startsAt = message.startsAt,
		endsAt = message.endsAt,
		glow = message.glow,
		touch = message.touch == true,
		impacts = readImpacts(message.impacts),
		taken = taken,
	}
	lastPhase = "" -- a second shower in a row is news again
	if renderConnection == nil then
		renderConnection = RunService.PreRender:Connect(onRender)
	end
	announceView()
	-- Not during the tutorial: the first minutes belong to Pip.
	if lastPhase == "warning" and State.getTutorialStep() >= TUTORIAL_DONE then
		AudioController.play("catch.notice")
		if not bannerAttached then
			State.showToast("info", "meteor.soon")
		end
	end
end

local function onState(message: any)
	if type(message) ~= "table" or type(message.site) ~= "string" then
		return
	end
	if message.ended then
		latest[message.site] = nil
		if shower and shower.site == message.site then
			finish()
		end
		return
	end
	if
		type(message.id) ~= "number"
		or type(message.impacts) ~= "table"
		or type(message.taken) ~= "table"
		or typeof(message.center) ~= "Vector3"
		or type(message.startsAt) ~= "number"
		or type(message.endsAt) ~= "number"
		or type(message.glow) ~= "number"
	then
		return
	end
	latest[message.site] = message
	adopt()
end

local function onCollected(message: any)
	local current = shower
	if type(message) ~= "table" or current == nil or message.id ~= current.id then
		return
	end
	local index: number = message.index
	local impact = current.impacts[index]
	if impact == nil or current.taken[index] then
		return
	end
	current.taken[index] = true
	local source = latest[current.site]
	if source and source.id == current.id then
		table.insert(source.taken, index) -- for the way back after a flight
	end
	for place = #glows, 1, -1 do
		if glows[place].index == index then
			removeGlow(place)
		end
	end
	sparkle(impact.position + Vector3.new(0, 1, 0), LOOK.impactParticles)
	AudioController.play("ui.coins")
	collectedSignal:Fire(if type(message.amount) == "number" then message.amount else 0, impact.position)
end

function MeteorController.start()
	if started then
		return
	end
	started = true
	Net.on("Meteor.State", onState)
	Net.on("Meteor.Collected", onCollected)
	State.changed:Connect(function(key: string)
		if key ~= "site" and key ~= "profile" then
			return
		end
		if shower and shower.site ~= State.getSite() then
			finish()
		end
		adopt()
	end)
end

return MeteorController
