--!strict
-- The sound of the own rocket from getting in to getting out: engine, boosters, wind along the hull, the cabin in space,
-- and the small things: puffs of the steering jets, a creaking hull, hydraulics on landing. What is how loud is decided in
-- Shared/Logic/FlightAudio. Only reads FlightController. Nothing runs on foot.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local FlightAudio = require(Shared.Logic.FlightAudio)
local FlightSim = require(Shared.Logic.FlightSim)

local AudioController = require(script.Parent.AudioController)
local EntryFxController = require(script.Parent.EntryFxController)
local FlightController = require(script.Parent.FlightController)
local SoundLoop = require(script.Parent.Parent.Util.SoundLoop)

local LAYERS = { "flight.core", "flight.body", "flight.burn", "flight.air", "flight.cabin", "flight.tone" }
local ENGINE: { [string]: boolean } = { ["flight.core"] = true, ["flight.body"] = true, ["flight.burn"] = true }

local TURN_ON, TURN_OFF = 0.8, 0.35 -- radians per second: a puff when a turn begins, the next one only after it ended
local PUFF_PAUSE = 0.45
local CREAK_MIN, CREAK_MAX = 5, 13 -- seconds of boost or heavy turning between two creaks

local FlightSoundController = {}

local started = false
local loops: { [string]: SoundLoop.SoundLoop } = {}
local filter: AudioFilter? = nil
local connection: RBXScriptConnection? = nil
local random = Random.new()
local cutoff = 400
local wasBoosting = false
local isTurning = false
local nextPuff = 0
local creakIn = 6
local clock = 0

local function build(): boolean
	if filter then
		return true
	end
	local bus = AudioController.bus("Flight")
	if bus == nil then
		return false
	end
	local engine = Instance.new("AudioFilter")
	engine.Name = "Engine"
	engine.FilterType = Enum.AudioFilterType.Lowpass12dB
	engine.Q = 0.707
	engine.Frequency = cutoff
	engine.Parent = bus
	AudioController.wire(engine, bus)
	for _, name in LAYERS do
		loops[name] = SoundLoop.new(name, bus, if ENGINE[name] then engine else bus, FlightAudio.RISE, FlightAudio.FALL)
	end
	filter = engine
	return true
end

local function moment(): FlightAudio.Moment
	local model = FlightController.getModel()
	local tier = model and model:GetAttribute("Tier")
	local level = if type(tier) == "number" then tier else 0
	local inSpace = FlightController.isActive() and FlightController.getSite() == nil
	return {
		state = FlightController.getState(),
		tier = level,
		speed = FlightController.getSpeed(),
		cruise = FlightSim.limits(level, inSpace).cruise,
		boosting = FlightController.isBoosting(),
		inSpace = inSpace,
		covered = EntryFxController.isCovered(),
		shake = EntryFxController.getShake(),
	}
end

-- Sounds that happen once.
local function details(now: FlightAudio.Moment, deltaTime: number)
	if now.boosting ~= wasBoosting then
		wasBoosting = now.boosting
		if now.boosting then
			AudioController.play("flight.boost")
		elseif FlightController.canSteer() then
			AudioController.play("flight.boostOff")
		end
	end
	local hull = FlightController.getHull()
	local spin = if hull then hull.AssemblyAngularVelocity.Magnitude else 0
	if not FlightController.canSteer() then
		isTurning = false
	elseif spin > TURN_ON and not isTurning then
		isTurning = true
		if clock >= nextPuff then
			nextPuff = clock + PUFF_PAUSE
			AudioController.play("flight.puff", { volume = if now.inSpace then 1 else 0.6 })
		end
	elseif spin < TURN_OFF then
		isTurning = false
	end
	if now.boosting or isTurning or now.shake > 0.3 then
		creakIn -= deltaTime
		if creakIn <= 0 then
			creakIn = random:NextNumber(CREAK_MIN, CREAK_MAX)
			AudioController.play("flight.creak")
		end
	end
end

local function onStep(deltaTime: number)
	clock += deltaTime
	local now = moment()
	local mix = FlightAudio.mix(now)
	local isQuiet = true
	for name, loop in loops do
		local layer = mix.layers[name]
		loop:set(layer.volume, layer.speed)
		loop:step(deltaTime)
		if loop:isAudible() then
			isQuiet = false
		end
	end
	cutoff += (mix.cutoff - cutoff) * (1 - math.exp(-4 * deltaTime))
	if filter then
		filter.Frequency = math.clamp(cutoff, 20, 22000)
	end
	details(now, deltaTime)
	if isQuiet and now.state == "OnFoot" and connection then
		connection:Disconnect()
		connection = nil
	end
end

local function wake()
	if connection == nil and build() then
		connection = RunService.Heartbeat:Connect(onStep)
	end
end

function FlightSoundController.start()
	if started then
		return
	end
	started = true
	build() -- now, so the files are there at the first take-off
	FlightController.stateChanged:Connect(function(state: FlightController.FlightState)
		if state ~= "OnFoot" then
			wake()
		end
		if state == "Landed" then
			AudioController.play("flight.touch")
			AudioController.play("flight.vent")
		end
	end)
	FlightController.bumped:Connect(function()
		AudioController.play("flight.bump")
	end)
end

-- For tests: what plays right now and how loud (1 = reference loudness).
function FlightSoundController.getLevels(): { [string]: number }
	local levels: { [string]: number } = {}
	for name, loop in loops do
		levels[name] = loop.volume
	end
	return levels
end

return FlightSoundController
