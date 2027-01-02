-- Walks the real SoundscapeController and MusicController through the world without Studio:
--   lune run tools/test_soundscape_lune.luau
-- Shows: every place is heard, nothing piles up, loops survive being interrupted, caves echo, music comes and goes.
-- Stand-ins: audio objects, camera, the controllers that are asked. Not how it sounds.
local modules = require("./lune_modules")
local Stubs = require("./audio_stubs")
local client = modules.node("Client", nil, nil)
modules.scan("src/client", client)
local Vector3 = modules.globals.Vector3

local failed, passed = 0, 0
local function ok(condition, message)
	if condition then
		passed += 1
	else
		failed += 1
		print("FAIL " .. message)
	end
end

local camera = { CFrame = { Position = Vector3.new(0, 8, 60) }, adopt = function() end }
local function folder()
	return { adopt = function() end }
end
modules.services.Workspace = { CurrentCamera = camera, Terrain = folder(), GetPropertyChangedSignal = function() return Stubs.signal() end }
modules.services.Players = { LocalPlayer = { Character = { PrimaryPart = { AssemblyLinearVelocity = Vector3.new(16, 0, 0) } } } }

local now = { night = false, weather = nil, flying = false, phase = "Idle", inside = false }
local entered = Stubs.signal()
modules.stubs["src/client/State.luau"] = { isNight = function() return now.night end, getWeather = function() return now.weather, 0 end }
modules.stubs["src/client/Controllers/FlightController.luau"] = { isActive = function() return now.flying end }
modules.stubs["src/client/Controllers/CatchController.luau"] = { getPhase = function() return now.phase end }
modules.stubs["src/client/Controllers/GroundController.luau"] = { entered = entered, isInside = function() return now.inside end }

local controllers = client.Children.Controllers.Children
local AudioController = modules.import(controllers.AudioController)
local Scape = modules.import(controllers.SoundscapeController)
local Music = modules.import(controllers.MusicController)
AudioController.start()
Scape.start()

local function loudness()
	local sum = 0
	for _, player in Stubs.players do
		if player.IsPlaying then
			sum += player.Volume ^ 2
		end
	end
	return math.sqrt(sum)
end
local quietest, most = math.huge, 0
local function run(seconds, watch)
	for _ = 1, seconds * 30 do
		Stubs.advance(1 / 30)
		if watch then
			quietest, most = math.min(quietest, loudness()), math.max(most, Stubs.count)
		end
	end
end
local function go(x, y, z)
	camera.CFrame = { Position = Vector3.new(x, y, z) }
end
local function level(key)
	local _, levels = Scape.getLevels()
	return levels[key] or 0
end

local base = Stubs.count
run(8)
ok(level("bed/life.birds") > 0.2, "birds in the village")
run(200, true)
ok(quietest > 0.1, `three minutes in the village, quietest {quietest}`)
for _, player in table.clone(Stubs.players) do
	player.IsPlaying = false
end
run(1)
ok(loudness() > 0.1, "goes on after an interruption")

now.night = true
run(8)
ok(level("bed/life.crickets") > 0.1 and level("bed/life.birds") < 0.02, "night falls")
now.night = false

go(205, -15, -140)
run(8)
ok(level("point/fall_3") > 0.4, "the big fall")
go(16, -20, -66)
run(8)
ok(level("bed/life.birds") < 0.03 and level("bed/cave.deep") > 0.1, "in the root cellar")

go(0, 8, 60)
now.inside = true
entered:Fire({ habitat = "meadow_grass" })
run(4)
ok(level("motion/leaf.walk") > 0.2, "walking through tall grass")
now.inside = false
run(4)
ok(level("motion/leaf.walk") < 0.02, "and out again")
Scape.setMotion("sand", 1)
run(4)
ok(level("motion/sand.hum") > 0.3, "surfing hums")
Scape.setMotion("sand", 0)

-- A long way through everything: silent things disappear again.
quietest = math.huge
for x = -240, 240, 80 do
	for z = -240, 240, 120 do
		go(x, 20, z)
		run(5, true)
	end
end
ok(quietest > 0.05, `never silent on the way, quietest {quietest}`)
ok(most - base < 260, `no pile of instances: {most - base}`)
go(1500, 7000, 1500)
run(40)
local id = Scape.getLevels()
ok(id == "starsea" and level("bed/space.air") > 0.1, "space")
ok(level("bed/life.birds") == 0, "without birds")
go(1500, 0, 1500)
run(40)
ok(Stubs.count - base < 30, `nowhere: everything is gone, {Stubs.count - base} left`)

-- Music, and its switch
ok(AudioController.hasMusic(), "there is music")
Stubs.length = 180
go(0, 8, 60)
Music.start()
local heard, silent = 0, 0
for _ = 1, 1500 do
	run(1)
	if Music.getState() then
		heard += 1
	else
		silent += 1
	end
end
ok(heard > 300 and silent > 200, `{heard} s of music, {silent} s without`)
ok(AudioController.musicBus().Volume == 1, "on")
AudioController.setMusic(false)
ok(AudioController.musicBus().Volume == 0, "off")

print(`{passed} ok, {failed} failed`)
