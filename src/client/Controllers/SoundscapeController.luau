--!strict
-- Plays the place you are in: wind, animals, water, caves, space. Config/Soundscape says what belongs where,
-- Logic/Soundscape how loud it is here and now. Beds come from everywhere, points and calls have a place in the world and
-- echo in caves. Only what is audible exists as an instance. Other controllers only need setMotion().

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Grounds = require(Shared.Config.Grounds)
local Scapes = require(Shared.Config.Soundscape)
local Sounds = require(Shared.Config.Sounds)
local Soundscape = require(Shared.Logic.Soundscape)

local State = require(script.Parent.Parent.State)
local AudioController = require(script.Parent.AudioController)
local CatchController = require(script.Parent.CatchController)
local FlightController = require(script.Parent.FlightController)
local GroundController = require(script.Parent.GroundController)
local SoundLoop = require(script.Parent.Parent.Util.SoundLoop)

local LOOK_EVERY = 0.2 -- seconds between two questions "where am I"
local RISE, FALL = 2.5, 2.5
local FORGET = 15 -- seconds of silence after which a loop is removed
local GROUP = "StarPalsPlace" -- our own ears; nothing else in the game is heard twice
local WALKING = 16 -- studs per second: full volume of a motion
local HEARD = 0.15 -- below this weight a zone does not call
local DRY, WET = -80, -7 -- decibels of the echo outside and deep in a cave

type Voice = { loop: SoundLoop.SoundLoop, place: Attachment?, goal: Vector3?, silent: number }
type Caller = { player: AudioPlayer, place: Attachment, gain: number }

local SoundscapeController = {}

local started = false
local output: AudioFader? = nil
local ears: AudioReverb? = nil
local voices: { [string]: Voice } = {} -- "bed/<sound>", "point/<id>", "motion/<sound>"
local callers: { [number]: Caller } = {} -- by asset id
local waiting: { [Scapes.Call]: number } = {} -- seconds until the next one
local motions: { [string]: number } = {}
local steps: { [string]: boolean } = {} -- motions that belong to walking, by the cover they go through
local cover: string? = nil -- of the catch ground entered last
local mix: Soundscape.Mix? = nil
local sceneId: string? = nil
local sinceLook = math.huge
local level = 1
local hush = 1
local random = Random.new()

-- Instances ------------------------------------------------------------------

-- A place in the world that only our own listener hears. Logic/Soundscape does the distance, the engine only the direction.
local function createPlace(name: string): (Attachment, AudioEmitter)
	local place = Instance.new("Attachment")
	place.Name = `Sound_{name}`
	local emitter = Instance.new("AudioEmitter")
	emitter.AudioInteractionGroup = GROUP
	emitter:SetDistanceAttenuation({ [0] = 1, [1000] = 1 })
	emitter.Parent = place
	place.Parent = Workspace.Terrain
	return place, emitter
end

local function build(): boolean
	local bus = AudioController.bus("Soundscape")
	if output or bus == nil then
		return output ~= nil
	end
	local echo = Instance.new("AudioReverb")
	echo.DecayTime = 2.6
	echo.DecayRatio = 0.45
	echo.HighCutFrequency = 5200
	echo.DryLevel = 0
	echo.WetLevel = DRY
	echo.Bypass = true
	echo.Parent = bus
	local listener = Instance.new("AudioListener")
	listener.AudioInteractionGroup = GROUP
	listener.Parent = Workspace.CurrentCamera
	Workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(function()
		listener.Parent = Workspace.CurrentCamera
	end)
	AudioController.wire(listener, echo)
	AudioController.wire(echo, bus)
	output, ears = bus, echo
	return true
end

local function voiceOf(key: string, sound: string, at: Vector3?): Voice
	local known = voices[key]
	if known then
		return known
	end
	local target: Instance, place: Attachment? = output :: AudioFader, nil
	if at then
		local created, emitter = createPlace(key)
		created.WorldPosition = at
		target, place = emitter, created
	end
	local voice: Voice = { loop = SoundLoop.new(sound, output :: AudioFader, target, RISE, FALL), place = place, goal = at, silent = 0 }
	voices[key] = voice
	return voice
end

local function callerOf(call: Sounds.Call): Caller
	local known = callers[call.id]
	if known then
		return known
	end
	local place, emitter = createPlace(`call_{call.id}`)
	local player = Instance.new("AudioPlayer")
	player.Asset = `rbxassetid://{call.id}`
	player.Parent = place
	AudioController.wire(player, emitter)
	local caller = { player = player, place = place, gain = math.min(Sounds.MAX_GAIN, 10 ^ ((Sounds.REFERENCE - call.lufs) / 20)) }
	callers[call.id] = caller
	return caller
end

-- What plays -------------------------------------------------------------------

local function ownSpeed(): number
	local character = (Players.LocalPlayer :: Player).Character
	local root = character and character.PrimaryPart
	return if root then (root.AssemblyLinearVelocity * Vector3.new(1, 0, 1)).Magnitude else 0
end

local function enterScene(id: string?)
	sceneId = id
	table.clear(waiting)
	for _, caller in callers do
		caller.place:Destroy()
	end
	table.clear(callers)
end

local function look()
	for _, voice in voices do
		voice.loop:set(0)
	end
	local camera = Workspace.CurrentCamera
	local here = if camera then camera.CFrame.Position else Vector3.zero
	local id = Soundscape.sceneAt(here)
	if id ~= sceneId then
		enterScene(id)
	end
	local scene: Scapes.Scene? = if id then (Scapes.scenes :: any)[id] else nil
	if scene == nil then
		mix = nil
	else
		local now = Soundscape.mix(scene, here - scene.origin, { night = State.isNight(), weather = (State.getWeather(id)) })
		mix = now
		for sound, volume in now.beds do
			voiceOf(`bed/{sound}`, sound).loop:set(volume)
		end
		for _, source in now.points do
			local place = scene.origin + source.position
			local voice = voiceOf(`point/{source.id}`, source.sound, place)
			voice.goal = place
			voice.loop:set(source.volume, source.speed)
		end
	end
	local isWalking = GroundController.isInside() and not FlightController.isActive()
	for name in steps do
		motions[name] = if isWalking and name == cover then math.clamp(ownSpeed() / WALKING, 0, 1) else 0
	end
	local wanted: { [string]: number } = {} -- several motions share a sound
	for name, strength in motions do
		for _, bed in (Scapes.motions :: any)[name] :: { Scapes.Bed } do
			wanted[bed.sound] = math.max(wanted[bed.sound] or 0, bed.volume * strength)
		end
	end
	for sound, volume in wanted do
		if volume > 0 then
			voiceOf(`motion/{sound}`, sound).loop:set(volume)
		end
	end
end

local function call(entry: Soundscape.Waiting, here: Vector3)
	local definition = entry.call
	local choices: { Sounds.Call } = (Sounds.calls :: any)[definition.sound]
	local caller = callerOf(choices[random:NextInteger(1, #choices)])
	local player = caller.player
	if not player.IsReady then
		waiting[definition] = 1 -- just created, still loading
		return
	elseif player.IsPlaying then
		return
	end
	local speed, far = definition.speed, definition.far
	local angle, distance = random:NextNumber(0, 2 * math.pi), random:NextNumber(far.Min, far.Max)
	caller.place.WorldPosition = here + Vector3.new(math.cos(angle) * distance, random:NextNumber(0, 1) * definition.up, math.sin(angle) * distance)
	player.PlaybackSpeed = if speed then random:NextNumber(speed.Min, speed.Max) else 1
	player.Volume = math.clamp(definition.volume * entry.weight * caller.gain * random:NextNumber(0.6, 1), 0, 10)
	player.TimePosition = 0
	player:Play()
end

local function callAll(now: Soundscape.Mix, deltaTime: number)
	local camera = Workspace.CurrentCamera
	if camera == nil then
		return
	end
	for _, entry in now.calls do
		if entry.weight > HEARD then
			local every = entry.call.every
			local left = (waiting[entry.call] or random:NextNumber(0.3, 1) * every.Max) - deltaTime
			waiting[entry.call] = left
			if left <= 0 then
				waiting[entry.call] = random:NextNumber(every.Min, every.Max)
				call(entry, camera.CFrame.Position)
			end
		end
	end
end

local function onStep(deltaTime: number)
	sinceLook += deltaTime
	if sinceLook >= LOOK_EVERY then
		sinceLook = 0
		look()
	end
	local now = mix
	if now then
		callAll(now, deltaTime)
	end
	local glide = 1 - math.exp(-3 * deltaTime)
	for key, voice in voices do
		voice.loop:step(deltaTime)
		local place, goal = voice.place, voice.goal
		if place and goal then
			place.WorldPosition = place.WorldPosition:Lerp(goal, glide) -- the river runs along, it does not jump
		end
		voice.silent = if voice.loop:isAudible() then 0 else voice.silent + deltaTime
		if voice.silent > FORGET then
			voice.loop:destroy()
			if place then
				place:Destroy()
			end
			voices[key] = nil
		end
	end
	local wanted = if FlightController.isActive() then Scapes.FLYING elseif CatchController.getPhase() ~= "Idle" then Scapes.CATCHING else 1
	level += (wanted * hush - level) * glide
	if output then
		output.Volume = level
	end
	if ears then
		local indoor = if now then now.indoor else 0
		ears.Bypass = indoor < 0.02
		ears.WetLevel += ((DRY + (WET - DRY) * math.sqrt(indoor)) - ears.WetLevel) * glide
	end
end

-- Public -----------------------------------------------------------------------

-- Sound of the own movement: a name from Soundscape.motions and how strong, 0..1. Call it again when it changes, 0 ends it.
function SoundscapeController.setMotion(name: string, strength: number)
	if (Scapes.motions :: any)[name] then
		motions[name] = math.clamp(strength, 0, 1)
	end
end

-- How much of the place is heard while something else matters more, 0..1 (HazardSoundController: storm, under water).
function SoundscapeController.setHush(share: number)
	hush = math.clamp(share, 0, 1)
end

-- For tests: the scene, and every loop with its volume right now (1 = reference loudness).
function SoundscapeController.getLevels(): (string?, { [string]: number })
	local levels: { [string]: number } = {}
	for key, voice in voices do
		levels[key] = voice.loop.volume
	end
	return sceneId, levels
end

function SoundscapeController.start()
	if started or not build() then
		return
	end
	started = true
	for _, habitat in Grounds.habitats.list do
		if (Scapes.motions :: any)[habitat.cover] then
			steps[habitat.cover] = true
		end
	end
	GroundController.entered:Connect(function(ground)
		local habitat = Grounds.habitats.byId[ground.habitat]
		cover = habitat and habitat.cover
	end)
	RunService.Heartbeat:Connect(onStep)
end

return SoundscapeController
