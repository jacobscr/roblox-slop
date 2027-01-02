--!strict
-- An endless sound without an audible seam: two AudioPlayers take turns, the end of one melts into the beginning of the other.
-- Volume and pitch glide to what set() asks for. A loop that is silent for a moment stops and costs nothing; one that should
-- play but does not (unloaded, interrupted) starts again by itself, so a long flight can never go quiet.
-- The owner calls step() every frame.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Sounds = require(Shared.Config.Sounds)

local SILENT = 0.002
local MIN_PITCH = 0.05
local PATIENCE = 4 -- seconds to wait for a file that is still loading, then it is tried anyway

local SoundLoop = {}
SoundLoop.__index = SoundLoop

type Data = {
	players: { AudioPlayer },
	lead: number, -- which of the two is ahead
	sound: Sounds.Loop,
	gain: number, -- makes all recordings equally loud
	rise: number,
	fall: number,
	volume: number, -- now
	wanted: number,
	speed: number,
	wantedSpeed: number,
	isOn: boolean,
	waited: number,
}
export type SoundLoop = typeof(setmetatable({} :: Data, SoundLoop))

local random = Random.new()

-- rise, fall: seconds to (nearly) reach a louder or a quieter volume.
function SoundLoop.new(name: string, parent: Instance, output: Instance, rise: number?, fall: number?): SoundLoop
	local sound: Sounds.Loop = (Sounds.loops :: any)[name]
	assert(sound, `no loop named {name}`)
	local players: { AudioPlayer } = {}
	for index = 1, 2 do
		local player = Instance.new("AudioPlayer")
		player.Name = `{name}_{index}`
		player.Asset = `rbxassetid://{sound.id}`
		player.Volume = 0
		player.Parent = parent
		local wire = Instance.new("Wire")
		wire.SourceInstance, wire.TargetInstance = player, output
		wire.Parent = player
		players[index] = player
	end
	local speed = sound.speed or 1
	return setmetatable({
		players = players,
		lead = 1,
		sound = sound,
		gain = math.min(Sounds.MAX_GAIN, 10 ^ ((Sounds.REFERENCE - sound.lufs) / 20)),
		rise = rise or 1,
		fall = fall or rise or 1,
		volume = 0,
		wanted = 0,
		speed = speed,
		wantedSpeed = speed,
		isOn = false,
		waited = 0,
	}, SoundLoop) :: SoundLoop
end

-- volume 1 = the reference loudness, speed is multiplied with the pitch the recording has in Config/Sounds.
function SoundLoop.set(self: SoundLoop, volume: number, speed: number?)
	self.wanted = volume
	self.wantedSpeed = math.max(MIN_PITCH, (speed or 1) * (self.sound.speed or 1))
end

function SoundLoop.isAudible(self: SoundLoop): boolean
	return self.isOn
end

local function startAt(player: AudioPlayer, position: number)
	player.TimePosition = position
	player:Play()
end

local function stop(self: SoundLoop)
	self.isOn = false
	self.volume = 0
	for _, player in self.players do
		player.Volume = 0
		player:Stop()
	end
end

function SoundLoop.step(self: SoundLoop, deltaTime: number)
	if not self.isOn and self.wanted <= SILENT then
		return
	end
	if not self.isOn and not self.players[self.lead].IsReady and self.waited < PATIENCE then
		self.waited += deltaTime
		return
	end
	self.waited = 0
	local slow = if self.wanted > self.volume then self.rise else self.fall
	self.volume += (self.wanted - self.volume) * (1 - math.exp(-3 * deltaTime / math.max(slow, 0.01)))
	self.speed += (self.wantedSpeed - self.speed) * (1 - math.exp(-3 * deltaTime / 0.5))
	if self.wanted <= SILENT and self.volume <= SILENT then
		stop(self)
		return
	end

	local sound = self.sound
	if self.isOn and not self.players[self.lead].IsPlaying and self.players[3 - self.lead].IsPlaying then
		self.lead = 3 - self.lead -- a slow frame slept through the end of the recording
	end
	local lead, other = self.players[self.lead], self.players[3 - self.lead]
	local length = sound.to - sound.from
	if not self.isOn then
		self.isOn = true
		-- Not always the same beginning, and never right before the seam.
		startAt(lead, sound.from + random:NextNumber(0, math.max(0, length - 2 * sound.fade)))
	elseif not lead.IsPlaying then
		startAt(lead, sound.from)
	end
	-- Share of the seam that is behind us: 0 = only `lead` plays, 1 = only `other`.
	local seam = math.clamp((lead.TimePosition - (sound.to - sound.fade)) / sound.fade, 0, 1)
	if seam > 0 and not other.IsPlaying then
		startAt(other, sound.from)
	end
	local loud = self.volume * self.gain
	lead.Volume = math.clamp(loud * math.cos(seam * math.pi / 2), 0, 10) -- equal power: no dip in the middle
	other.Volume = math.clamp(loud * math.sin(seam * math.pi / 2), 0, 10)
	lead.PlaybackSpeed = self.speed
	other.PlaybackSpeed = self.speed
	if seam >= 1 then
		lead:Stop()
		self.lead = 3 - self.lead
	end
end

function SoundLoop.destroy(self: SoundLoop)
	for _, player in self.players do
		player:Destroy()
	end
end

return SoundLoop
