--!strict
-- Calm music, now and then: a piece that fits the place, then a long silence. Pieces: Config/Sounds.music.
-- The switch in the settings is AudioController.setMusic.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Sounds = require(Shared.Config.Sounds)
local Playlist = require(Shared.Logic.Playlist)
local Soundscape = require(Shared.Logic.Soundscape)

local State = require(script.Parent.Parent.State)
local AudioController = require(script.Parent.AudioController)

local VOLUME = 0.2 -- 1 = Sounds.REFERENCE: behind the engine, a little above the wind
local LOOK_EVERY = 1
local FADE = 5 -- seconds
local PATIENCE = 20 -- seconds a piece may take to load

local MusicController = {}

local started = false
local player: AudioPlayer? = nil
local playlist = Playlist.new(Random.new())
local gain = 0
local sinceLook = 0
local loading = 0 -- seconds left for the piece to arrive, 0 = it is there

local function onStep(deltaTime: number)
	local current = player
	if current == nil then
		return
	end
	sinceLook += deltaTime
	if sinceLook >= LOOK_EVERY then
		local camera = Workspace.CurrentCamera
		local place = camera and Soundscape.sceneAt(camera.CFrame.Position)
		if loading > 0 then
			loading = math.max(0, loading - sinceLook)
			if current.IsReady then
				loading = 0
				current.TimePosition = 0
				current:Play()
			end
		end
		local track = Playlist.step(playlist, sinceLook, place, State.isNight(), loading > 0 or current.IsPlaying)
		sinceLook = 0
		if track then
			current:Stop()
			current.Asset = `rbxassetid://{track.id}`
			current.Volume = 0
			gain = VOLUME * 10 ^ ((Sounds.REFERENCE - track.lufs) / 20)
			loading = PATIENCE
		elseif playlist.leaving and current.Volume < 0.002 then
			loading = 0
			current:Stop()
		end
	end
	local wanted = if playlist.leaving then 0 else gain
	local step = gain * deltaTime / FADE
	current.Volume += math.clamp(wanted - current.Volume, -step, step)
end

function MusicController.start()
	local bus = AudioController.musicBus()
	if started or bus == nil or not AudioController.hasMusic() then
		return
	end
	started = true
	local created = Instance.new("AudioPlayer")
	created.Name = "MusicPlayer"
	created.Volume = 0
	created.Parent = bus
	AudioController.wire(created, bus)
	player = created
	RunService.Heartbeat:Connect(onStep)
end

-- For tests: name of the piece and its volume, or seconds of silence left.
function MusicController.getState(): (string?, number)
	local track = playlist.track
	return track and track.name, if track and player then player.Volume else playlist.silence
end

return MusicController
