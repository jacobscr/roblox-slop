--!strict
-- Named 2D sound cues: AudioController.play("catch.success"). Uses AudioPlayer -> Wire -> AudioFader -> Wire
-- -> AudioDeviceOutput; the Roblox docs discourage Sound and SoundGroup in favour of these objects.
-- A cue without an asset id is silent and costs nothing. Also owns the few vibration effects.
-- Long sounds (engines, places, music) are in Config/Sounds and played with Util/SoundLoop into a bus() of their own.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")

local Shared = ReplicatedStorage.StarPals.Shared
local Rarities = require(Shared.Config.Rarities)
local Sounds = require(Shared.Config.Sounds)

-- id = "" means "not chosen yet". volume 0..3 (quiet recordings need more than 1), vary = random pitch spread (0.08 = +-8 %).
type Cue = { id: string, volume: number, vary: number, voices: number }
export type PlayOptions = { volume: number?, speed: number? }
export type HapticId = "tick" | "warning" | "success"

local function cue(volume: number, vary: number, voices: number?): Cue
	return { id = "", volume = volume, vary = vary, voices = voices or 1 }
end

local CUES: { [string]: Cue } = {
	["ui.click"] = cue(0.4, 0.06, 2),
	["ui.open"] = cue(0.5, 0.04),
	["ui.close"] = cue(0.9, 0.04),
	["ui.toast"] = cue(0.7, 0.04, 2),
	["ui.error"] = cue(0.45, 0.02),
	["ui.buy"] = cue(0.35, 0.03),
	["ui.coins"] = cue(0.6, 0.08, 2),

	["catch.throw"] = cue(0.5, 0.08), -- soft whoosh
	["catch.land"] = cue(0.9, 0.1), -- small plop
	["catch.rustle"] = cue(1, 0.15, 2),
	["catch.notice"] = cue(0.45, 0.04), -- "!" just before the alien appears
	["catch.pop"] = cue(0.7, 0.08), -- pop-out
	["catch.beam"] = cue(0.5, 0), -- loop, pitch follows the trust ring
	["catch.beamOn"] = cue(0.35, 0.06),
	["catch.beamOff"] = cue(0.5, 0.06),
	["catch.warning"] = cue(0.7, 0.02), -- must be clearly different from every other cue
	["catch.shy"] = cue(0.25, 0.06),
	["catch.curious"] = cue(1.2, 0.08),
	["catch.success"] = cue(0.6, 0.03),
	["catch.quick"] = cue(0.9, 0.08, 2),
	["catch.capsule"] = cue(0.5, 0.06), -- alien slips into the capsule
	["catch.backpack"] = cue(0.6, 0.08, 2), -- capsule arrives
	["catch.flee"] = cue(0.6, 0.06),
	["catch.new"] = cue(2.5, 0),

	-- One reveal sound per tier; "rarity.common" and "rarity.uncommon" may stay empty.
	["rarity.common"] = cue(1.2, 0.05),
	["rarity.uncommon"] = cue(1.2, 0.05),
	["rarity.rare"] = cue(0.8, 0.02),
	["rarity.epic"] = cue(0.7, 0),
	["rarity.legendary"] = cue(0.9, 0),
	["rarity.mythic"] = cue(0.45, 0),

	["travel.launch"] = cue(0.5, 0),
	["travel.land"] = cue(0.6, 0),
	["flight.boost"] = cue(0.5, 0.05),
	["flight.boostOff"] = cue(1.5, 0.08),
	["flight.puff"] = cue(3, 0.12, 3), -- steering jets, a very quiet recording
	["flight.creak"] = cue(4, 0.15, 2), -- the hull under load, a very quiet recording
	["flight.bump"] = cue(0.9, 0.1),
	["flight.touch"] = cue(0.3, 0.05),
	["flight.vent"] = cue(0.6, 0.05),
	["guide.step"] = cue(1.2, 0.03),
	["guide.done"] = cue(0.9, 0),

	["world.shard"] = cue(0.4, 0.02, 4), -- pitch rises along a trail
	["world.capsule"] = cue(0.8, 0),
	["world.bounce"] = cue(0.6, 0.05, 2),
	["world.lift"] = cue(0.5, 0.04),
	["world.pop"] = cue(0.7, 0.1, 2),
	["world.launch"] = cue(0.6, 0.04),
	["world.slide"] = cue(0.5, 0.04),
	["world.speed"] = cue(0.35, 0.06),
	["world.bell"] = cue(0.5, 0, 4), -- no random pitch, bells have notes
	["world.splash"] = cue(0.6, 0.12, 2),
	["world.rustle"] = cue(0.5, 0.15, 2),
	["world.lantern"] = cue(0.3, 0.1, 2),
	["world.hello"] = cue(0.7, 0.1, 2), -- a wild alien notices the player
	["world.hop"] = cue(0.6, 0.12, 2),
	["world.talk"] = cue(0.5, 0.06, 2),
	["world.quest"] = cue(0.8, 0.02),
	["world.questDone"] = cue(0.8, 0),
	["world.item"] = cue(0.6, 0.04),
	["hazard.horn"] = cue(3, 0.01), -- somebody in the settlement blows it
	["hazard.beat"] = cue(2.5, 0.03, 2),
	["hazard.bubbles"] = cue(0.45, 0.2, 2),
	["hazard.creak"] = cue(1.4, 0.2, 3),
}

-- >>> FILL IN LATER: listen in the Creator Store first, then write cue = "rbxassetid://<number>". <<<
-- Sources and measurements: docs/assets.md
local ASSET_IDS: { [string]: string } = {
	["ui.click"] = "rbxassetid://15675059323",
	["ui.open"] = "rbxassetid://15675037413",
	["ui.close"] = "rbxassetid://15675032796",
	["ui.toast"] = "rbxassetid://17208204604",
	["ui.error"] = "rbxassetid://17208372272",
	["ui.buy"] = "rbxassetid://9113728042",
	["ui.coins"] = "rbxassetid://9113728049",
	["catch.throw"] = "rbxassetid://15675028888",
	["catch.land"] = "rbxassetid://9114176192",
	["catch.rustle"] = "rbxassetid://9114518077",
	["catch.notice"] = "rbxassetid://15675062723",
	["catch.pop"] = "rbxassetid://15675055424",
	["catch.beam"] = "rbxassetid://15675021174",
	["catch.beamOn"] = "rbxassetid://15675012262",
	["catch.beamOff"] = "rbxassetid://12222200",
	["catch.warning"] = "rbxassetid://15675085146",
	["catch.shy"] = "rbxassetid://9125994570",
	["catch.curious"] = "rbxassetid://9116394876",
	["catch.success"] = "rbxassetid://17208361335",
	["catch.quick"] = "rbxassetid://9114176192",
	["catch.capsule"] = "rbxassetid://15675024286",
	["catch.backpack"] = "rbxassetid://9112752910",
	["catch.flee"] = "rbxassetid://15675081158",
	["catch.new"] = "rbxassetid://9116395089",
	["rarity.common"] = "rbxassetid://9126073001",
	["rarity.uncommon"] = "rbxassetid://9126073318",
	["rarity.rare"] = "rbxassetid://9114369623",
	["rarity.epic"] = "rbxassetid://15675043410",
	["rarity.legendary"] = "rbxassetid://15675016548",
	["rarity.mythic"] = "rbxassetid://12222065",
	["travel.launch"] = "rbxassetid://12222095",
	["travel.land"] = "rbxassetid://15674975792",
	["flight.boost"] = "rbxassetid://9126009951",
	["flight.boostOff"] = "rbxassetid://9113059284",
	["flight.puff"] = "rbxassetid://9113059926",
	["flight.creak"] = "rbxassetid://9119387133",
	["flight.bump"] = "rbxassetid://9125663538",
	["flight.touch"] = "rbxassetid://9116887564",
	["flight.vent"] = "rbxassetid://9116495722",
	["guide.step"] = "rbxassetid://9116394876",
	["guide.done"] = "rbxassetid://15675016548",
	["world.shard"] = "rbxassetid://15675062723",
	["world.capsule"] = "rbxassetid://15675016548",
	["world.bounce"] = "rbxassetid://15675055424",
	["world.lift"] = "rbxassetid://15675012262",
	["world.pop"] = "rbxassetid://9114176192",
	["world.launch"] = "rbxassetid://15675028888",
	["world.slide"] = "rbxassetid://15675028888",
	["world.speed"] = "rbxassetid://15675012262",
	["world.bell"] = "rbxassetid://17208204604",
	["world.splash"] = "rbxassetid://9114176192",
	["world.rustle"] = "rbxassetid://9114518077",
	["world.lantern"] = "rbxassetid://15675059323",
	["world.hello"] = "rbxassetid://9116394876",
	["world.hop"] = "rbxassetid://15675055424",
	["world.talk"] = "rbxassetid://9116394876",
	["world.quest"] = "rbxassetid://15675037413",
	["world.questDone"] = "rbxassetid://15675043410",
	["world.item"] = "rbxassetid://9112752910",
	["hazard.horn"] = "rbxassetid://9120287709",
	["hazard.beat"] = "rbxassetid://9113042060",
	["hazard.bubbles"] = "rbxassetid://9113603642",
	["hazard.creak"] = "rbxassetid://9116877916",
}

for name, id in ASSET_IDS do
	if CUES[name] then
		CUES[name].id = id
	else
		warn(`[StarPals] unknown sound cue in ASSET_IDS: {name}`)
	end
end

type Voices = { players: { AudioPlayer }, next: number }

local AudioController = {}

local random = Random.new()
local music: AudioFader? = nil
local isMusicOn = true
local folder: Folder? = nil
local fader: AudioFader? = nil
local voices: { [string]: Voices } = {}
local unknownWarned: { [string]: boolean } = {}
local haptics: { [string]: HapticEffect } = {}

local function wire(source: Instance, target: Instance, parent: Instance)
	local connection = Instance.new("Wire")
	connection.SourceInstance = source
	connection.TargetInstance = target
	connection.Parent = parent
end

-- A group of its own for sounds that other controllers mix themselves (FlightSoundController). It ends in the effects fader,
-- so the switch in the settings mutes it as well. nil before start().
local buses: { [string]: AudioFader } = {}
function AudioController.bus(name: string): AudioFader?
	local existing, output = buses[name], fader
	if existing or folder == nil or output == nil then
		return existing
	end
	local created = Instance.new("AudioFader")
	created.Name = name
	created.Parent = folder
	wire(created, output, created)
	buses[name] = created
	return created
end

function AudioController.wire(source: Instance, target: Instance)
	wire(source, target, source)
end

local function getVoices(name: string, definition: Cue): Voices?
	local existing = voices[name]
	if existing then
		return existing
	end
	local container = folder
	local output = fader
	if container == nil or output == nil then
		return nil
	end
	local created: Voices = { players = {}, next = 1 }
	for index = 1, definition.voices do
		local player = Instance.new("AudioPlayer")
		player.Name = `{name}_{index}`
		player.Asset = definition.id
		player.Volume = definition.volume
		player.Parent = container
		wire(player, output, player)
		table.insert(created.players, player)
	end
	voices[name] = created
	return created
end

local function find(name: string): Cue?
	local definition = CUES[name]
	if definition == nil then
		if not unknownWarned[name] then
			unknownWarned[name] = true
			warn(`[StarPals] unknown sound cue: {name}`)
		end
		return nil
	end
	return if definition.id ~= "" then definition else nil
end

function AudioController.start()
	if folder then
		return
	end
	local container = Instance.new("Folder")
	container.Name = "StarPalsAudio"
	local output = Instance.new("AudioDeviceOutput")
	output.Parent = container
	local bus = Instance.new("AudioFader")
	bus.Name = "Effects"
	bus.Parent = container
	wire(bus, output, bus)
	container.Parent = SoundService
	folder = container
	fader = bus
	-- Creating the players now loads the files before they are needed.
	for name, definition in CUES do
		if definition.id ~= "" then
			getVoices(name, definition)
		end
	end
end

-- Plays a cue once. Safe with missing ids and before start().
function AudioController.play(name: string, options: PlayOptions?)
	local definition = find(name)
	if definition == nil then
		return
	end
	local set = getVoices(name, definition)
	if set == nil then
		return
	end
	local player = set.players[set.next]
	set.next = set.next % #set.players + 1
	local speed = if options and options.speed then options.speed else 1
	local volume = if options and options.volume then options.volume else 1
	player.Looping = false
	player.PlaybackSpeed = speed * random:NextNumber(1 - definition.vary, 1 + definition.vary)
	player.Volume = definition.volume * volume
	player.TimePosition = 0
	player:Play()
end

-- Looping cues: startLoop, setLoopSpeed while it runs, stopLoop.
function AudioController.startLoop(name: string)
	local definition = find(name)
	local set = definition and getVoices(name, definition)
	if set == nil then
		return
	end
	local player = set.players[1]
	if not player.IsPlaying then
		player.Looping = true
		player.TimePosition = 0
		player:Play()
	end
end

function AudioController.setLoopSpeed(name: string, speed: number)
	local set = voices[name]
	if set then
		set.players[1].PlaybackSpeed = speed
	end
end

function AudioController.stopLoop(name: string)
	local set = voices[name]
	if set then
		set.players[1]:Stop()
	end
end

-- Volume of all effects, 0..1 (for the settings menu).
function AudioController.setVolume(volume: number)
	if fader then
		fader.Volume = math.clamp(volume, 0, 1)
	end
end

function AudioController.hasMusic(): boolean
	return #Sounds.music > 0
end

-- Background music on or off (for the settings menu). What plays when: MusicController.
function AudioController.setMusic(on: boolean)
	isMusicOn = on
	if music then
		music.Volume = if on then 1 else 0
	end
end

-- Where MusicController plays, past the effects fader: both switches in the settings are independent. nil before start().
function AudioController.musicBus(): AudioFader?
	local container = folder
	if music or container == nil then
		return music
	end
	local created = Instance.new("AudioFader")
	created.Name = "Music"
	created.Volume = if isMusicOn then 1 else 0
	created.Parent = container
	wire(created, container:FindFirstChildOfClass("AudioDeviceOutput") :: Instance, created)
	music = created
	return created
end

-- Cue name for the reveal of a rarity.
function AudioController.rarityCue(rarity: string): string
	return if Rarities.byId[rarity] then "rarity." .. rarity else "rarity.common"
end

function AudioController.haptic(id: HapticId)
	local effect = haptics[id]
	if effect == nil then
		effect = Instance.new("HapticEffect")
		effect.Name = `StarPalsHaptic_{id}`
		if id == "warning" then
			effect.Type = Enum.HapticEffectType.UINotification
		elseif id == "success" then
			effect.Type = Enum.HapticEffectType.GameplayCollision
		else
			effect.Type = Enum.HapticEffectType.UIClick
		end
		effect.Parent = workspace
		haptics[id] = effect
	end
	effect:Play()
end

return AudioController
