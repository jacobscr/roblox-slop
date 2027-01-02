-- Plays whole catches with the real CatchController, CatchView and rules in Lune, without Roblox Studio:
--   lune run tools/test_catch_client_lune.luau
-- Real: the throw (hold, then let go), the lure with its taps, the beam, and what the panel and the button say about it.
-- Stand-ins: keys and mouse, the place of the player, the server, the clock. It proves the logic, not the look.

local process = require("@lune/process")
local modules = require("./lune_modules")
local import, stubs = modules.import, modules.stubs

local passed, failed = 0, 0
local function ok(condition, message)
	if condition then
		passed += 1
	else
		failed += 1
		print("    FAIL " .. message)
	end
end
local function eq(a, b, message)
	ok(a == b, `{message}: got {a}, expected {b}`)
end

-- Clock: one step is one frame ------------------------------------------------------------------
local FRAME = 1 / 60
local clock = 100
local sleepers, frames, waitingFrames = {}, {}, {}
local function resume(thread, ...)
	local good, message = coroutine.resume(thread, ...)
	if not good then
		failed += 1
		print("    ERROR " .. tostring(message) .. "\n" .. debug.traceback(thread))
	end
end
modules.globals.os = setmetatable({ clock = function() return clock end }, { __index = os })
modules.globals.task = {
	spawn = function(what, ...)
		resume(if type(what) == "thread" then what else coroutine.create(what), ...)
	end,
	delay = function(seconds, callback, ...)
		table.insert(sleepers, { at = clock + seconds, thread = coroutine.create(callback), args = { ... } })
	end,
	wait = function(seconds)
		table.insert(sleepers, { at = clock + (seconds or 0), thread = coroutine.running(), args = {} })
		return coroutine.yield()
	end,
}
modules.globals.warn = function(...)
	failed += 1
	print("    WARN", ...)
end
local function pass(seconds)
	local target = clock + seconds
	while clock < target - 1e-6 do
		clock += FRAME
		local due = {}
		for index = #sleepers, 1, -1 do
			if sleepers[index].at <= clock + 1e-6 then
				table.insert(due, 1, table.remove(sleepers, index))
			end
		end
		for _, item in due do
			resume(item.thread, table.unpack(item.args))
		end
		local threads = waitingFrames
		waitingFrames = {}
		for _, thread in threads do
			resume(thread, FRAME)
		end
		for callback in table.clone(frames) do
			callback(FRAME)
		end
	end
end
modules.services.RunService = {
	IsClient = function() return true end,
	IsServer = function() return false end,
	PreRender = {
		Connect = function(_, callback)
			frames[callback] = true
			return { Disconnect = function() frames[callback] = nil end }
		end,
		Wait = function()
			table.insert(waitingFrames, coroutine.running())
			return coroutine.yield()
		end,
	},
}
local humanoid = { Health = 100 }
modules.services.Players = { LocalPlayer = {
	Character = { FindFirstChildOfClass = function() return humanoid end, FindFirstChildWhichIsA = function() return humanoid end },
	CharacterRemoving = { Connect = function() end },
} }

-- Stand-ins -----------------------------------------------------------------------------------------
modules.scan("src/client", modules.node("Client", modules.starPals, nil))
local client = modules.starPals.Children.Client.Children
local shared = modules.shared.Children
local Signal = import(shared.Signal)
local CatchSim = import(shared.Logic.Children.CatchSim)
local LureSim = import(shared.Logic.Children.LureSim)
local Stats = import(shared.Logic.Children.Stats)
local Economy = import(shared.Config.Children.Economy)
local root = "src/client/"

local toasts = {}
local known = {}
local full = false
stubs[root .. "State.luau"] = {
	changed = Signal.new(),
	isReady = function() return true end,
	isBackpackFull = function() return full end,
	getSetting = function() return false end,
	getProfile = function() return { stats = { catches = 3 }, backpack = {}, index = {} } end,
	getSpot = function() return "meadow_grass" end,
	isKnown = function(id) return known[id] == true end,
	isAutoCatchUnlocked = function() return false end,
	mayBeNew = function() return false end,
	getStats = function() return Stats.of({ beamer = 0, scanner = 0, pack = 0, rocket = 0 }, nil) end,
	showToast = function(_, key, values) table.insert(toasts, { key = key, values = values }) end,
	showError = function(code) table.insert(toasts, { key = "error." .. tostring(code) }) end,
}
local way, toggle, down, kind = "draw", false, false, "keyboard"
local Input = {
	primaryDown = Signal.new(), primaryUp = Signal.new(), cancel = Signal.new(), dropped = Signal.new(), kindChanged = Signal.new(),
	throwWay = function() return way end,
	isTapToggle = function() return toggle end,
	isPrimaryDown = function() return down end,
	kind = function() return kind end,
	setArmed = function() end, setCatchActive = function() end, setHoldPhase = function() end, setTapToggle = function() end,
}
stubs[root .. "Controllers/InputController.luau"] = Input
local function press()
	down = true
	Input.primaryDown:Fire()
end
local function release()
	down = false
	Input.primaryUp:Fire()
end
local Spot = {
	spotEntered = Signal.new(), spotLeft = Signal.new(),
	getCurrent = function() return "meadow_grass" end,
	isGround = function() return true end,
	isSighting = function() return false end,
}
stubs[root .. "Controllers/SpotController.luau"] = Spot
stubs[root .. "Controllers/GroundController.luau"] = {
	seekChanged = Signal.new(),
	take = function() return "meadow_grass", { 1, 0 } end,
	correct = function() end, release = function() end, countCatch = function() end,
	getSeek = function() return nil end, getAimId = function() return "grass_1" end, isResting = function() return true end,
}
stubs[root .. "Controllers/TravelController.luau"] = { travelStarted = Signal.new(), travelEnded = Signal.new() }
stubs[root .. "Controllers/GuideController.luau"] = { targetChanged = Signal.new(), isRunning = function() return false end }

-- The server: real rules, one alien after the other as the test wants it.
local calls = {}
local nextAlien = { id = "tuftle", rarity = "common", lamp = 0, quick = false }
local openCatch
local seed = 1
stubs[root .. "Util/Request.luau"] = { call = function(name, token, inputs, taps)
	table.insert(calls, name)
	if name == "Catch.Begin" then
		seed += 1
		local gear = Stats.of({ beamer = nextAlien.lamp, scanner = 0, pack = 0, rocket = 0 }, nil)
		local lure = LureSim.plan(modules.globals.Random.new(seed), nextAlien.rarity, gear)
		openCatch = {
			lure = lure, plan = CatchSim.plan(seed, nextAlien.rarity, gear, nextAlien.id), at = clock, alien = nextAlien,
		}
		return {
			ok = true, token = "t", lure = lure, lureTime = LureSim.waitTime(lure), plan = openCatch.plan, rarity = nextAlien.rarity,
			shape = nextAlien.id, quick = nextAlien.quick, isNew = false, again = nextAlien.again, spot = "meadow_grass", ground = "grass_1",
			point = modules.globals.Vector3.new(0, 0, 0),
		}
	end
	local tapList = if name == "Catch.Quick" then inputs else taps
	local lureTime = LureSim.evaluate(openCatch.lure, tapList or {})
	ok(lureTime ~= nil, "the server understands the taps")
	openCatch.lureTime = lureTime
	local result = if name == "Catch.Quick" then { success = true, perfect = false, finishTime = Economy.quickCatch.time } else CatchSim.evaluate(openCatch.plan, inputs)
	openCatch.result = result
	if not result.success then
		return { ok = true, fled = true, hiding = if openCatch.alien.rarity == "epic" then { key = "grass_1", tries = 1, seconds = 600 } else nil }
	end
	ok(clock + Economy.catch.timeTolerance >= openCatch.at + lureTime + result.finishTime, "not earlier than the server allows")
	return { ok = true, caught = { u = "u", a = openCatch.alien.id, z = "normal", t = 0 }, value = 5, isNew = false, isRecord = false, perfect = result.perfect, bonus = 0 }
end }

local Catch = import(client.Controllers.Children.CatchController)
local View = import(client.UI.Children.CatchView)
Catch.start()
View.start()
local drawn, beamed, lured = {}, {}, {}
Catch.drawn:Connect(function(event) table.insert(drawn, event) end)
Catch.beamed:Connect(function(event) table.insert(beamed, event) end)
Catch.lured:Connect(function(event) table.insert(lured, event) end)
local function count(list, what)
	local sum = 0
	for _, item in list do
		sum += if item == what then 1 else 0
	end
	return sum
end

-- The throw: a stray click does nothing ----------------------------------------------------------------
eq(View.get().hint, "catch.holdLure", "the pill says hold")
for _ = 1, 5 do
	press()
	pass(0.1)
	release()
	pass(0.2)
end
eq(Catch.getPhase(), "Idle", "five quick clicks throw nothing")
eq(count(drawn, "short"), 5, "but they are noticed")
eq(#calls, 0, "and the server hears nothing")
press()
pass(0.1)
eq(View.get().hint, "catch.aim", "drawing back")
pass(0.3)
eq(View.get().hint, "catch.throw", "ready")
Input.cancel:Fire()
release()
eq(Catch.getPhase(), "Idle", "Q puts the arm down")
press()
pass(0.5)
Input.dropped:Fire()
release()
eq(Catch.getPhase(), "Idle", "another window in front throws nothing")
way = "never"
press()
pass(1)
release()
eq(Catch.getPhase(), "Idle", "Space jumps")
way = "draw"
full = true
press()
pass(1)
release()
eq(Catch.getPhase(), "Idle", "no throw with a full bag")
full = false
toggle = true
press()
release()
pass(0.5)
eq(View.get().hint, "catch.throw.tap", "tap instead of hold: aiming")
press()
release()
eq(Catch.getPhase(), "Throwing", "and the second press throws")
Input.cancel:Fire()
toggle = false
pass(1)
way, kind = "now", "touch"
eq(View.get().hint, "catch.lure", "the button on the screen says lure")
press()
release()
eq(Catch.getPhase(), "Throwing", "and throws at once")
Input.cancel:Fire()
way, kind = "draw", "keyboard"
pass(1)

-- A whole catch. tapping: answers every rustle. follow: lets go in the warning. ---------------------------
local seenTrait, seenName = nil, nil
local function play(tapping, follow)
	table.clear(lured)
	table.clear(beamed)
	table.clear(toasts)
	seenTrait, seenName = nil, nil
	press()
	pass(0.4)
	release()
	eq(Catch.getPhase(), "Throwing", "thrown")
	local tapAt = nil
	local from = clock
	while Catch.getPhase() ~= "Result" and Catch.getPhase() ~= "Fled" and clock < from + 120 do
		pass(FRAME)
		local phase, view = Catch.getPhase(), View.get()
		if phase == "Luring" and tapping then
			if view.act and tapAt == nil then
				tapAt = clock + 0.25
			elseif tapAt and clock >= tapAt then
				press()
				release()
				tapAt = nil
			end
		elseif phase == "Greeting" then
			seenTrait, seenName = view.trait, view.name
			if not down then
				press()
			end
		elseif phase == "Beaming" and follow then
			local want = view.mood == "curious"
			if want and not down then
				press()
			elseif not want and down then
				release()
			end
		end
	end
	local phase = Catch.getPhase()
	if down then
		release()
	end
	pass(6)
	eq(Catch.getPhase(), "Idle", "back to idle")
	return phase
end

nextAlien = { id = "tuftle", rarity = "common", lamp = 0, quick = false }
eq(play(false, true), "Result", "a common one, without a single tap")
ok(count(lured, "rustle") >= 2 and count(lured, "hit") == 0, "it rustled its way")
eq(seenTrait, "temper.calm", "says how it is")
eq(seenName, nil, "no name for an unknown one")
known.tuftle = true
eq(play(true, true), "Result", "a common one, with taps")
ok(count(lured, "hit") >= 1, "taps count")
eq(seenName, "Tuftle", "a known one has its name")
ok(openCatch.lureTime < LureSim.waitTime(openCatch.lure), "and it came sooner")
nextAlien = { id = "tuftle", rarity = "common", lamp = 0, quick = true }
eq(play(true, true), "Result", "quick catch")
eq(calls[#calls], "Catch.Quick", "ends with the quick call")

nextAlien = { id = "noctulip", rarity = "epic", lamp = 0, quick = false }
eq(play(false, false), "Fled", "an epic one runs off when nobody lets go")
ok(count(beamed, "scare") == 2, "after two scares")
eq(seenTrait, "catch.tough", "says that the lamp is too weak")
eq(toasts[1] and toasts[1].key, "catch.fled.lampStays", "names the better lamp")
eq(toasts[1] and toasts[1].values.lamp, "Shutter Lamp", "the right one")
ok(Catch.isHiding(), "it hides here")
eq(View.get().hint, "catch.holdLureAgain", "and the pill says so")
nextAlien = { id = "noctulip", rarity = "epic", lamp = 2, quick = false, again = true }
eq(play(true, true), "Result", "caught with the better lamp")
ok(count(beamed, "clean") >= 1 and count(beamed, "scare") == 0, "by letting go in time")
ok(not Catch.isHiding(), "nothing hides any more")
pass(601)
nextAlien = { id = "noctulip", rarity = "epic", lamp = 2, quick = false }
play(false, false)
ok(count(beamed, "shutter") == 1, "the shutter helps once")

print(`SUMMARY {passed} ok, {failed} failed`)
print(if failed == 0 then "PASS" else "FAIL")
process.exit(if failed == 0 then 0 else 1)
