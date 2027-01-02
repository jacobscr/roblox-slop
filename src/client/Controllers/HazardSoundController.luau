--!strict
-- The sound of danger. What is how loud: Shared/Logic/HazardAudio. Listens to HazardController, never asks the server.
-- Nothing runs while everything is fine.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Hazards = require(Shared.Config.Hazards)
local HazardAudio = require(Shared.Logic.HazardAudio)

local AudioController = require(script.Parent.AudioController)
local FlightController = require(script.Parent.FlightController)
local HazardController = require(script.Parent.HazardController)
local SoundscapeController = require(script.Parent.SoundscapeController)
local SoundLoop = require(script.Parent.Parent.Util.SoundLoop)

local FORGET = 10 -- seconds of silence after which a loop is removed

local HazardSoundController = {}

local started = false
local output: AudioFader? = nil
local filter: AudioFilter? = nil
local loops: { [string]: SoundLoop.SoundLoop } = {}
local silent: { [string]: number } = {}
local mix: HazardAudio.Mix? = nil
local connection: RBXScriptConnection? = nil
local since = { beat = math.huge, bubbles = math.huge, creak = math.huge }
local horns: string? = nil -- "<storm>:<number of horns>" that were blown already
local cutoff = HazardAudio.OPEN

local function build(): boolean
	local bus = AudioController.bus("Hazard")
	if filter or bus == nil then
		return filter ~= nil
	end
	local created = Instance.new("AudioFilter")
	created.Name = "Storm"
	created.FilterType = Enum.AudioFilterType.Lowpass12dB
	created.Q = 0.707
	created.Frequency = cutoff
	created.Parent = bus
	AudioController.wire(created, bus)
	output, filter = bus, created
	return true
end

-- Plays something again every `pause` seconds while there is a pause; at once when it begins.
local function again(name: "beat" | "bubbles" | "creak", pause: number?, deltaTime: number, play: () -> ())
	if pause == nil then
		since[name] = math.huge
		return
	end
	since[name] += deltaTime
	if since[name] >= pause then
		since[name] = 0
		play()
	end
end

local function onStep(deltaTime: number)
	local now = mix
	if now == nil then
		return
	end
	for name, layer in now.layers do
		if loops[name] == nil then
			local target: Instance = if HazardAudio.filtered[name] then filter :: AudioFilter else output :: AudioFader
			loops[name] = SoundLoop.new(name, output :: AudioFader, target, HazardAudio.RISE, HazardAudio.FALL)
		end
		loops[name]:set(layer.volume, layer.speed)
	end
	for name, loop in loops do
		if now.layers[name] == nil then
			loop:set(0)
		end
		loop:step(deltaTime)
		silent[name] = if loop:isAudible() or now.layers[name] then 0 else (silent[name] or 0) + deltaTime
		if silent[name] > FORGET then
			loop:destroy()
			loops[name], silent[name] = nil, nil
		end
	end
	cutoff += (now.cutoff - cutoff) * (1 - math.exp(-5 * deltaTime))
	if filter then
		filter.Frequency = cutoff
	end
	again("beat", now.beat, deltaTime, function()
		AudioController.play("hazard.beat")
		AudioController.haptic("tick") -- small speakers cannot play a heart, a phone can shake
	end)
	again("bubbles", now.bubbles, deltaTime, function()
		AudioController.play("hazard.bubbles")
	end)
	again("creak", now.creak, deltaTime, function()
		AudioController.play("hazard.creak")
	end)
	if next(loops) == nil and next(now.layers) == nil and now.beat == nil and connection then
		connection:Disconnect()
		connection = nil
	end
end

-- One horn when the warning begins, a second one shortly before the storm.
local function blow(storm: Hazards.StormState?)
	if storm == nil or storm.phase ~= "warning" then
		horns = nil
		return
	end
	local count = if storm.nextIn <= HazardAudio.SECOND_HORN then 2 else 1
	local key = `{storm.def.id}:{count}`
	if key ~= horns then
		horns = key
		AudioController.play("hazard.horn")
	end
end

local function onChanged(view: HazardController.View)
	local storm = view.storm
	blow(storm)
	local now = HazardAudio.mix({
		danger = view.danger, air = view.air, exposure = view.exposure, strain = view.strain,
		storm = if storm then storm.def.id else nil,
		phase = if storm then storm.phase else nil,
		nextIn = if storm then storm.nextIn else 0,
		warn = Hazards.warn,
		flying = FlightController.isActive(),
	})
	mix = now
	SoundscapeController.setHush(now.hush)
	if connection == nil and (next(now.layers) ~= nil or now.beat ~= nil) then
		connection = RunService.Heartbeat:Connect(onStep)
	end
end

function HazardSoundController.start()
	if started or not build() then
		return
	end
	started = true
	HazardController.changed:Connect(onChanged)
end

-- For tests: every loop with its volume right now (1 = reference loudness).
function HazardSoundController.getLevels(): { [string]: number }
	local levels: { [string]: number } = {}
	for name, loop in loops do
		levels[name] = loop.volume
	end
	return levels
end

return HazardSoundController
