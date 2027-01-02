-- Drives the real FlightSoundController, SoundLoop and AudioController through a long flight without Studio:
--   lune run tools/test_flight_sound_lune.luau
-- Real: these three and the mix. Stand-ins: the audio objects (a play head that moves), FlightController, the frame clock.
-- Shows that the seams hold, that a player that died starts again and that nothing runs on foot. Not how it sounds.
local modules = require("./lune_modules")
local Stubs = require("./audio_stubs")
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

local heartbeat, signal, players = Stubs.heartbeat, Stubs.signal, Stubs.players
modules.globals.workspace = {}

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

local known = modules.import(modules.shared.Children.Config.Children.Sounds).loops
local loops = {}
for _, player in players do
	if known[string.match(player.Name, "^(flight%.%a+)_%d$") or ""] then
		table.insert(loops, player)
	end
end
ok(#loops == 12, `two players for each of six layers, got {#loops}`)

local quietest, body = math.huge, { low = math.huge, high = 0 }
local function run(seconds, step, watch)
	for _ = 1, math.floor(seconds / step) do
		Stubs.advance(step)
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
