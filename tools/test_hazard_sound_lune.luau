-- The real HazardSoundController with stand-in audio objects:  lune run tools/test_hazard_sound_lune.luau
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

local Hazards = modules.import(modules.shared.Children.Config.Children.Hazards)
local changed, hush, flying = Stubs.signal(), 1, false
modules.globals.workspace = { adopt = function() end }
modules.stubs["src/client/Controllers/HazardController.luau"] = { changed = changed }
modules.stubs["src/client/Controllers/FlightController.luau"] = { isActive = function() return flying end }
modules.stubs["src/client/Controllers/SoundscapeController.luau"] = { setHush = function(share) hush = share end }
local controllers = client.Children.Controllers.Children
local AudioController = modules.import(controllers.AudioController)
local Sound = modules.import(controllers.HazardSoundController)
AudioController.start()
local played = {}
local play = AudioController.play
AudioController.play = function(cue, options)
	played[cue] = (played[cue] or 0) + 1
	play(cue, options)
end
Sound.start()
local base = Stubs.count

local function run(seconds, view)
	for tick = 1, seconds * 5 do
		if view then
			local now = view(tick / (seconds * 5))
			now.air, now.exposure, now.health = now.air or 1, now.exposure or 0, 1
			changed:Fire(now)
		end
		for _ = 1, 6 do
			Stubs.advance(1 / 30)
		end
	end
end
local function level(name)
	return Sound.getLevels()[name] or 0
end

ok(Stubs.heartbeat:Count() == 0, "nothing runs in peace")
local sand = Hazards.storms.bySite.pompom_dunes
run(30, function(share) return { storm = { def = sand, phase = "warning", left = 0, nextIn = 30 * (1 - share) } } end)
ok(played["hazard.horn"] == 2, `two horns, got {played["hazard.horn"]}`)
ok(level("air.strong") > 0.1, "the storm is near")
run(75, function() return { danger = "sandstorm", storm = { def = sand, phase = "active", left = 9, nextIn = 99 } } end)
ok(level("air.strong") > 0.5 and hush < 0.5, "the storm is here, over its whole length")
run(0.2, function() return { storm = { def = sand, phase = "calm", left = 0, nextIn = 400 } } end)
ok(hush == 1, "the place comes back")
run(30)
ok(Stubs.heartbeat:Count() == 0 and Stubs.count == base, "and everything is gone")

run(20, function(share) return { danger = "water", air = 1 - share } end)
ok(level("water.under") > 0.3 and played["hazard.beat"] > 8 and played["hazard.bubbles"] > 4, "no air")
run(0.2, function() return {} end)
run(30)
flying = true
run(20, function(share) return { strain = share } end)
ok(level("hull.alarm") > 0.3 and played["hazard.creak"] > 8, "the hull gives in")
run(0.2, function() return {} end)
run(30)
ok(Stubs.heartbeat:Count() == 0, "peace again")
print(`{passed} ok, {failed} failed`)
