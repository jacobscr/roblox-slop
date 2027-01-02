-- Drives the real FlightSoundController, SoundLoop and AudioController through a long flight without Studio:
--   lune run tools/test_flight_sound_lune.luau
-- Real: these three and the mix. Stand-ins: the audio objects (a play head that moves), FlightController, the frame clock.
-- Shows that the seams hold, that a player that died starts again and that nothing runs on foot. Not how it sounds.
local modules = require("./lune_modules")
local client = modules.node("Client", nil, nil)
modules.scan("src/client", client)

local failed, passed = 0, 0
local function ok(condition, message)
	if condition then
		passed += 1
	else
		failed += 1
		print("FAIL " .. message)
	end
end

-- Audio objects: just properties, AudioPlayer has a play head.
local LENGTH = {} -- asset -> seconds of the recording
for _, sound in modules.import(modules.shared.Children.Config.Children.Sounds).loops do
	LENGTH[`rbxassetid://{sound.id}`] = sound.to + 0.3
end
local players = {}
modules.globals.Instance = {
	new = function(class)
		local object = { ClassName = class, Name = class, Volume = 1, PlaybackSpeed = 1, TimePosition = 0, IsPlaying = false, Starts = 0 }
		function object.Play(self)
			self.IsPlaying = true
			self.Starts += 1
		end
		function object.Stop(self)
			self.IsPlaying = false
		end
		if class == "AudioPlayer" then
			table.insert(players, object)
		end
		return object
	end,
}
modules.globals.Enum = setmetatable({}, {
	__index = function(_, group)
		return setmetatable({}, { __index = function(_, item) return `{group}.{item}` end })
	end,
})
modules.globals.workspace = {}

local function signal()
	local list = {}
	return {
		Connect = function(_, callback)
			list[callback] = true
			return { Disconnect = function() list[callback] = nil end }
		end,
		Fire = function(_, ...)
			for callback in table.clone(list) do
				callback(...)
			end
		end,
		Count = function()
			local count = 0
			for _ in list do
				count += 1
			end
			return count
		end,
	}
end
local heartbeat = signal()
modules.services.RunService = { Heartbeat = heartbeat }
modules.services.SoundService = {}

local flight = { state = "OnFoot", speed = 0, boosting = false, site = "pompom_meadow", covered = false, shake = 0 }
local hull = { AssemblyAngularVelocity = { Magnitude = 0 } }
local FlightController = {
	stateChanged = signal(), bumped = signal(),
	getState = function() return flight.state end,
	getSpeed = function() return flight.speed end,
	isBoosting = function() return flight.boosting end,
	isActive = function() return flight.state ~= "OnFoot" end,
	getSite = function() return flight.site end,
	getModel = function() return { GetAttribute = function() return 1 end } end,
	getHull = function() return hull end,
	canSteer = function() return flight.state == "SiteFlight" or flight.state == "SpaceFlight" end,
}
modules.stubs["src/client/Controllers/FlightController.luau"] = FlightController
modules.stubs["src/client/Controllers/EntryFxController.luau"] = {
	isCovered = function() return flight.covered end, getShake = function() return flight.shake end,
}

local controllers = client.Children.Controllers.Children
local AudioController = modules.import(controllers.AudioController)
local FlightSoundController = modules.import(controllers.FlightSoundController)
AudioController.start()
FlightSoundController.start()

local loops = {}
for _, player in players do
	if string.match(player.Name, "^flight%.%a+_%d$") and LENGTH[player.Asset] then
		table.insert(loops, player)
	end
end
ok(#loops == 12, `two players for each of six layers, got {#loops}`)

local now, quietest, body = 0, math.huge, { low = math.huge, high = 0 }
local function run(seconds, step, watch)
	for _ = 1, math.floor(seconds / step) do
		now += step
		for _, player in loops do
			if player.IsPlaying then
				player.TimePosition += step * player.PlaybackSpeed
				if player.TimePosition >= LENGTH[player.Asset] then
					player.IsPlaying = false
				end
			end
		end
		heartbeat:Fire(step)
		local power, core = 0, 0
		for _, player in loops do
			if player.IsPlaying then
				power += player.Volume ^ 2
				if string.match(player.Name, "^flight%.body") then
					core += player.Volume ^ 2
				end
			end
		end
		if watch then
			quietest = math.min(quietest, math.sqrt(power))
			body.low, body.high = math.min(body.low, math.sqrt(core)), math.max(body.high, math.sqrt(core))
		end
	end
end
local function state(new)
	flight.state = new
	FlightController.stateChanged:Fire(new)
end

run(2, 1 / 60)
ok(heartbeat.Count() == 0, "nothing runs on foot")
state("Boarding")
state("Ascent")
run(3, 1 / 60)
state("SiteFlight")
flight.speed = 60
run(4, 1 / 60)
run(600, 1 / 60, true)
ok(quietest > 0.5, `ten minutes at cruise are never silent, quietest {quietest}`)
ok(body.low > body.high * 0.95, `no dip at the seams: {body.low} to {body.high}`)

-- Everything dies at once, as it does when memory runs out or the game slept.
for _, player in loops do
	player.IsPlaying = false
end
run(0.1, 1 / 60)
quietest = math.huge
run(5, 1 / 60, true)
ok(quietest > 0.5, "starts again by itself")

quietest = math.huge
run(300, 1 / 8, true) -- a phone that stutters
ok(quietest > 0.4, `five minutes at 8 frames a second, quietest {quietest}`)

flight.site, flight.speed = nil, 0
state("SpaceFlight")
run(4, 1 / 60)
quietest = math.huge
run(120, 1 / 60, true)
ok(quietest > 0.3, `standing still in space is not silent, quietest {quietest}`)
state("Landed")
state("OnFoot")
run(6, 1 / 60)
local playing = 0
for _, player in loops do
	playing += if player.IsPlaying then 1 else 0
end
ok(playing == 0, "everything stopped on foot")
ok(heartbeat.Count() == 0, "and costs nothing")

print(`{passed} ok, {failed} failed`)
