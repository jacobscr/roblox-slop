--!strict
-- The catch as the client sees it: Idle -> Throwing -> Luring -> Greeting -> Beaming -> Result or Fled -> Idle.
-- Runs the minigame with Logic/CatchSim at fixed 1/60 s steps and records the toggle times
-- (docs/TECHNIK.md, section 9). The way out of the cover runs with Logic/LureSim: a press at a rustle is a tap.
-- The server decides the outcome. No visuals and no sound in here. How it all plays: docs/FANGSYSTEM.md.
--
-- Every running catch is one table (`current`). Anything that yields compares it afterwards, so a cancelled
-- catch can never touch a newer one.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Economy = require(Shared.Config.Economy)
local Grounds = require(Shared.Config.Grounds)
local Aliens = require(Shared.Config.Aliens)
local Rarities = require(Shared.Config.Rarities)
local CatchSim = require(Shared.Logic.CatchSim)
local LureSim = require(Shared.Logic.LureSim)
local Stats = require(Shared.Logic.Stats)
local Value = require(Shared.Logic.Value)

local State = require(script.Parent.Parent.State)
local Request = require(script.Parent.Parent.Util.Request)
local GroundController = require(script.Parent.GroundController)
local InputController = require(script.Parent.InputController)
local SpotController = require(script.Parent.SpotController)
local TravelController = require(script.Parent.TravelController)

export type Phase = "Idle" | "Throwing" | "Luring" | "Greeting" | "Beaming" | "Result" | "Fled"

-- One shape for all phases; fields that do not apply are nil.
export type PhaseInfo = {
	catchId: number, -- counts up, 0 before the first catch
	spotId: string?,
	rarity: Types.RarityId?, -- known from Greeting on
	shape: string?, -- species of the black shape, known from Greeting on
	seconds: number?, -- planned length of this phase, if it has one
	quick: boolean, -- quick catch: no holding needed
	auto: boolean, -- auto catch holds the beam
	call: boolean, -- auto catch wants the player to take over
	again: boolean, -- the alien that ran off here before
	temper: Types.TemperId?, -- known from Greeting on
	gap: number, -- lamp levels missing for this alien, known from Greeting on
	nerves: number, -- scares it takes, 0 = any number
	reason: string?, -- Fled: "fled" | "missed" | "error". Idle: "done" | "cancel" | "far" | "respawn" | "travel" | error code
}

export type CatchInfo = {
	catchId: number,
	spotId: string,
	caught: Types.CaughtAlien,
	value: number,
	isNew: boolean, -- first of its species
	isRecord: boolean, -- biggest of its species so far
	perfect: boolean,
	bonus: number, -- Stardust paid at once for a perfect catch, 0 otherwise
	quick: boolean,
	auto: boolean,
	suspense: number, -- seconds the silhouette still trembles before it shows itself; the card waits as long
}

type Catch = {
	id: number,
	spotId: string, -- in a ground its habitat
	look: { number }?, -- direction of the throw, only in a ground
	startedAt: number,
	auto: boolean,
	quick: boolean,
	call: boolean,
	token: string?,
	rarity: Types.RarityId?,
	shape: string?,
	again: boolean,
	lure: Types.LurePlan?,
	lureState: Types.LureState?,
	lureFrom: number, -- os.clock() of the first moment of the lure
	taps: { number },
	plan: Types.Plan?,
	sim: Types.SimState?,
	inputs: { number },
	holding: boolean,
	phaseEnd: number, -- os.clock() at which Greeting (or a quick beam) ends
	beamFrom: number, -- os.clock() from which an already held button starts the beam
	accumulator: number,
	mood: string,
	settled: boolean, -- the server answered; Result may be skipped
	settledAt: number,
}

local DT = CatchSim.DT
local MAX_CATCH_UP = 0.25 -- seconds simulated per frame at most; a longer hitch pauses the alien
local POP_TIME = 0.35 -- pop-out is shown before a button held since the lure starts the beam
local AUTO_REACTION = 0.2 -- auto catch lets go this late: inside every grace period, but not perfect
local AUTO_GREET = 0.5
local SKIP_AFTER = 0.35 -- the result is visible at least this long before a press skips it
local NEW_SPECIES_TIME = 2.5 -- auto catch leaves time for the reveal card
local SUSPENSE = { 0, 0, 0.3, 0.5, 0.8, 1.1 } -- by rarity order
local MAX_EARLY_RETRIES = 2
local MAX_EARLY_WAIT = 5
local AUTO_REST_MIN = 0.8
local AUTO_REST_MAX = 6

local localPlayer = Players.LocalPlayer :: Player

local CatchController = {}

CatchController.phaseChanged = Signal.new() :: Signal.Signal<Phase, PhaseInfo>
-- progress 0..1, mood "curious"|"shy", warning, seconds left in the mood. Every frame while Beaming.
CatchController.progressChanged = Signal.new() :: Signal.Signal<number, Types.Mood, boolean, number>
-- "curious" | "warning" | "shy" | "peek" (looks out, but is still shy), only when it changes.
CatchController.moodChanged = Signal.new() :: Signal.Signal<string>
-- Beam on or off, fired in the same moment as the input.
CatchController.holdingChanged = Signal.new() :: Signal.Signal<boolean>
-- While Luring. "rustle": a tap counts now. "quiet": not any more. "hit" and "miss": what a tap did. Steps left, all steps.
export type LureEvent = "rustle" | "quiet" | "hit" | "miss"
CatchController.lured = Signal.new() :: Signal.Signal<LureEvent, number, number>
-- While Beaming. "clean": let go in time. "scare": startled. "shutter": the lamp let go by itself. Scares it still takes.
export type BeamEvent = "clean" | "scare" | "shutter"
CatchController.beamed = Signal.new() :: Signal.Signal<BeamEvent, number>
-- Before a throw with mouse or R2. "start": draws back. "ready": letting go throws now. "throw": let go. "drop": nothing
-- thrown. "short": let go too early, which was most likely no throw at all.
export type DrawEvent = "start" | "ready" | "throw" | "drop" | "short"
CatchController.drawn = Signal.new() :: Signal.Signal<DrawEvent>
CatchController.result = Signal.new() :: Signal.Signal<CatchInfo>

local started = false
local phase: Phase = "Idle"
local current: Catch? = nil
local lastInfo: PhaseInfo = { catchId = 0, quick = false, auto = false, call = false, again = false, gap = 0, nerves = 0 }
local hiding: { key: string, tries: number, untilTime: number }? = nil -- what ran off and still sits there
local nextId = 0
local progress = 0
local releasing = 0 -- cancelled catches the server has not closed yet
local suspended = false -- travelling
local frameConnection: RBXScriptConnection? = nil

local autoPaused = false
local autoToken = 0 -- invalidates older scheduled auto throws
local fullToastShown = false

local draw: { from: number, ready: boolean }? = nil -- the arm with the treat is drawn back

local begin: (auto: boolean) -> () -- defined below

-- Phase --------------------------------------------------------------------

local function setPhase(newPhase: Phase, catch: Catch?, seconds: number?, reason: string?)
	phase = newPhase
	local plan = if newPhase == "Throwing" or newPhase == "Luring" or catch == nil then nil else catch.plan
	local info: PhaseInfo = {
		catchId = if catch then catch.id else lastInfo.catchId,
		spotId = if catch then catch.spotId else lastInfo.spotId,
		rarity = if newPhase == "Throwing" or newPhase == "Luring" or catch == nil then nil else catch.rarity,
		shape = if newPhase == "Throwing" or newPhase == "Luring" or catch == nil then nil else catch.shape,
		seconds = seconds,
		quick = catch ~= nil and catch.quick,
		auto = catch ~= nil and catch.auto,
		call = catch ~= nil and catch.call,
		again = catch ~= nil and catch.again,
		temper = if plan then plan.temper else nil,
		gap = if plan then plan.gap else 0,
		nerves = if plan then plan.nerves else 0,
		reason = reason,
	}
	lastInfo = info
	CatchController.phaseChanged:Fire(newPhase, info)
end

local function stopFrames()
	if frameConnection then
		frameConnection:Disconnect()
		frameConnection = nil
	end
	InputController.setHoldPhase(false)
end

-- Auto catch ---------------------------------------------------------------

local function isAlive(): boolean
	local character = localPlayer.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0
end

local function autoWanted(): boolean
	return State.isAutoCatchUnlocked() and State.getSetting("autoCatch") and not autoPaused
end

local scheduleAuto: (delaySeconds: number) -> ()
scheduleAuto = function(delaySeconds: number)
	autoToken += 1
	local token = autoToken
	if not autoWanted() then
		return
	end
	task.delay(delaySeconds, function()
		if token ~= autoToken or phase ~= "Idle" or suspended or not autoWanted() then
			return
		end
		if SpotController.getCurrent() == nil or not isAlive() then
			return
		end
		if InputController.isMenuOpen() then
			scheduleAuto(AUTO_REST_MIN) -- the player is reading; nothing may need an answer now
			return
		end
		if SpotController.isGround(SpotController.getCurrent()) and not GroundController.isResting() then
			scheduleAuto(AUTO_REST_MIN) -- only looking at it or walking through
			return
		end
		if State.isBackpackFull() then
			if not fullToastShown then
				fullToastShown = true
				State.showError("full")
			end
			return -- a smaller backpack schedules again
		end
		begin(true)
	end)
end

-- Ending -------------------------------------------------------------------

local function toIdle(catch: Catch, reason: string)
	stopFrames()
	current = nil
	progress = 0
	GroundController.release()
	InputController.setCatchActive(false)
	setPhase("Idle", catch, nil, reason)
	local rest = AUTO_REST_MIN
	if catch.auto and reason == "done" then
		-- Auto catch runs at a share of the manual pace; the difference is a pause between catches.
		local cycle = os.clock() - catch.startedAt
		rest = math.clamp(cycle * (1 / Economy.autoCatch.speed - 1), AUTO_REST_MIN, AUTO_REST_MAX)
	end
	if phase == "Idle" then -- a listener may already have started the next catch
		scheduleAuto(rest)
	end
end

-- What the server says about the alien that ran off. Every answer to a lost catch replaces what we knew.
local function noteHiding(reply: Request.Reply)
	if not reply.ok or reply.fled ~= true then
		return
	end
	local told = reply.hiding
	hiding = if type(told) == "table" and type(told.key) == "string" and type(told.tries) == "number" and type(told.seconds) == "number"
		then { key = told.key, tries = told.tries, untilTime = os.clock() + told.seconds }
		else nil
end

-- Closes an open catch on the server. Finish without inputs means "it ran off": the treat stays.
local function release(token: string)
	releasing += 1
	task.spawn(function()
		noteHiding(Request.call("Catch.Finish", token, {}))
		releasing -= 1
	end)
end

-- Why it ran off, and what helps: another try while it still hides, or a lamp that suits it.
local function tellFled(catch: Catch)
	local plan = catch.plan
	local rarity = if catch.rarity then Rarities.byId[catch.rarity] else nil
	local tries = if rarity then Economy.secondChance.tries[rarity.id] else nil
	local stays = tries ~= nil and not SpotController.isSighting(catch.spotId)
	if catch.again then
		local known = hiding
		stays = known ~= nil and known.tries > 1 -- this flight has not been counted yet
	end
	local lamp = if plan and rarity and plan.gap > 0 then Stats.tier("beamer", rarity.catch.need) else nil
	if lamp then
		State.showToast("info", if stays then "catch.fled.lampStays" else "catch.fled.lamp", { lamp = lamp.name })
	else
		State.showToast("info", if stays then "catch.fled.stays" else "catch.fled")
	end
end

local function finishFled(catch: Catch, reason: string, serverDone: boolean)
	stopFrames()
	setPhase("Fled", catch, Economy.catch.resultTime, reason)
	if reason == "fled" then
		tellFled(catch)
	elseif reason == "missed" then
		State.showToast("info", "catch.missed")
	end
	if not serverDone and catch.token then
		release(catch.token)
	end
	task.wait(Economy.catch.resultTime)
	if current == catch then
		toIdle(catch, "done")
	end
end

-- Handles the reply of Finish and Quick. Runs in its own thread, may yield.
local function settle(catch: Catch, reply: Request.Reply, perfect: boolean)
	if current ~= catch then
		return
	end
	local caught = reply.caught
	if not reply.ok or type(caught) ~= "table" then
		if not reply.ok then
			State.showError(reply.error)
		end
		-- After a lost reply the server may still hold the catch open, so close it once more.
		finishFled(catch, if reply.ok and reply.fled then "fled" else "error", reply.timedOut ~= true)
		return
	end

	if type(reply.perfect) == "boolean" then
		perfect = reply.perfect
	end
	local alien = Aliens.byId[caught.a]
	local rarity = alien and Rarities.byId[alien.rarity]
	local suspense = if catch.quick or rarity == nil then 0 else SUSPENSE[rarity.order] or 0
	if catch.look then
		GroundController.countCatch()
	end
	if catch.again then
		hiding = nil
	end
	catch.settled = true
	catch.settledAt = os.clock() + suspense -- a press cannot skip the surprise itself
	CatchController.result:Fire({
		catchId = catch.id,
		spotId = catch.spotId,
		caught = caught,
		value = if type(reply.value) == "number" then reply.value else Value.of(caught),
		isNew = reply.isNew == true,
		isRecord = reply.isRecord == true,
		perfect = perfect,
		bonus = if type(reply.bonus) == "number"
			then reply.bonus
			else (if perfect then Value.perfectBonus(caught) else 0),
		quick = catch.quick,
		auto = catch.auto,
		suspense = suspense,
	})

	local wait = if catch.quick then Economy.quickCatch.resultTime else Economy.catch.resultTime
	if catch.auto and reply.isNew == true then
		wait = NEW_SPECIES_TIME
	end
	task.wait(wait + suspense * 2) -- rarer aliens also stay a little longer
	if current == catch then
		toIdle(catch, "done")
	end
end

-- Sends the end of a catch. "early" means the server clock runs a little behind: wait and repeat.
local function sendEnd(name: string, ...: any): Request.Reply
	local reply = Request.call(name, ...)
	for _ = 1, MAX_EARLY_RETRIES do
		if reply.ok or reply.error ~= "early" or type(reply.wait) ~= "number" then
			break
		end
		task.wait(math.min(reply.wait, MAX_EARLY_WAIT) + 0.05)
		reply = Request.call(name, ...)
	end
	return reply
end

-- Beam ---------------------------------------------------------------------

local function setHolding(catch: Catch, holding: boolean)
	local sim = catch.sim
	if sim == nil or sim.done or catch.holding == holding then
		return
	end
	local inputs = catch.inputs
	local count = #inputs
	if count > 0 and inputs[count] == sim.time then
		inputs[count] = nil -- on and off within one step cancel out
	elseif count >= Economy.catch.maxInputs then
		return -- the server refuses longer lists, so the beam stays as it is
	else
		inputs[count + 1] = sim.time
	end
	catch.holding = holding
	CatchController.holdingChanged:Fire(holding)
end

local function finishBeam(catch: Catch)
	local sim = catch.sim :: Types.SimState
	local token = catch.token :: string
	local result = CatchSim.result(sim)
	if catch.holding then
		catch.holding = false -- display only, the recorded inputs stay as they are
		CatchController.holdingChanged:Fire(false)
	end
	if not result.success then
		-- The server replays the inputs and comes to the same end; nobody has to wait for it.
		releasing += 1
		task.spawn(function()
			noteHiding(Request.call("Catch.Finish", token, catch.inputs, catch.taps))
			releasing -= 1
		end)
		task.spawn(finishFled, catch, "fled", true)
		return
	end
	stopFrames()
	setPhase("Result", catch, Economy.catch.resultTime, nil)
	task.spawn(function()
		settle(catch, sendEnd("Catch.Finish", token, catch.inputs, catch.taps), result.perfect)
	end)
end

local function onBeamFrame(catch: Catch, deltaTime: number)
	local plan = catch.plan :: Types.Plan
	local sim = catch.sim :: Types.SimState
	catch.accumulator = math.min(catch.accumulator + deltaTime, MAX_CATCH_UP)
	while catch.accumulator >= DT and not sim.done do
		catch.accumulator -= DT
		if catch.auto then
			local mood, _, left = CatchSim.moodAt(plan, sim.time)
			if mood == "curious" then
				setHolding(catch, true)
			else
				local segment = plan.segments[sim.segment]
				local length = segment.stop - segment.start
				if segment.mood == "shy" and length - left >= AUTO_REACTION then
					setHolding(catch, false)
				end
			end
		end
		local event = CatchSim.step(plan, sim, catch.holding)
		if event then
			CatchController.beamed:Fire(event, math.max(0, plan.nerves - sim.scares))
		end
	end

	progress = math.clamp(sim.progress / plan.target, 0, 1)
	local mood, warning, left, peek = CatchSim.moodAt(plan, sim.time)
	local moodName = if peek then "peek" elseif warning then "warning" else mood
	if moodName ~= catch.mood then
		catch.mood = moodName
		CatchController.moodChanged:Fire(moodName)
	end
	CatchController.progressChanged:Fire(progress, mood, warning, left)
	-- A listener may have cancelled the catch.
	if sim.done and current == catch and phase == "Beaming" then
		finishBeam(catch)
	end
end

-- The first press. Time 0 of the plan is now.
local function startBeam(catch: Catch)
	local plan = catch.plan :: Types.Plan
	catch.sim = CatchSim.newState(plan)
	catch.accumulator = 0
	catch.mood = ""
	progress = plan.startProgress / plan.target
	setPhase("Beaming", catch, plan.patience, nil)
	if current == catch and phase == "Beaming" then
		setHolding(catch, true)
	end
end

local function finishQuick(catch: Catch)
	stopFrames()
	CatchController.holdingChanged:Fire(false)
	setPhase("Result", catch, Economy.quickCatch.resultTime, nil)
	task.spawn(function()
		settle(catch, sendEnd("Catch.Quick", catch.token :: string, catch.taps), false)
	end)
end

local function onFrame(deltaTime: number)
	local catch = current
	if catch == nil then
		stopFrames()
		return
	end
	local now = os.clock()
	if phase == "Greeting" then
		if catch.auto and not catch.call then
			if now >= catch.beamFrom then
				startBeam(catch)
			end
		elseif InputController.isPrimaryDown() and now >= catch.beamFrom then
			catch.auto = false
			startBeam(catch)
		elseif now >= catch.phaseEnd then
			task.spawn(finishFled, catch, "missed", false)
		end
	elseif phase == "Beaming" then
		if catch.quick then
			local time = Economy.quickCatch.time
			local start = Economy.catch.startProgress / Economy.catch.target
			local done = math.clamp(1 - (catch.phaseEnd - now) / time, 0, 1)
			progress = start + (1 - start) * done
			CatchController.progressChanged:Fire(progress, "curious", false, math.max(0, catch.phaseEnd - now))
			if done >= 1 and current == catch then
				finishQuick(catch)
			end
		else
			onBeamFrame(catch, deltaTime)
		end
	end
end

local function startFrames()
	if frameConnection == nil then
		frameConnection = RunService.PreRender:Connect(onFrame)
	end
end

-- Beginning ----------------------------------------------------------------

local function needsPlayer(catch: Catch, reply: Request.Reply): boolean
	local rarity = catch.rarity :: Types.RarityId
	if table.find(Economy.autoCatch.rarities, rarity) == nil then
		return true
	end
	if type(reply.isNew) == "boolean" then
		return reply.isNew
	end
	-- The server does not say whether the species is new, so call whenever it could be.
	return State.mayBeNew(catch.spotId, rarity)
end

local function readReply(catch: Catch, reply: Request.Reply): (boolean, string?)
	if not reply.ok then
		return false, reply.error
	end
	local plan, lure = reply.plan, reply.lure
	if type(reply.token) ~= "string" then
		return false, "invalid"
	end
	catch.token = reply.token
	if type(plan) ~= "table" or type(plan.segments) ~= "table" or #plan.segments == 0 then
		return false, "invalid"
	end
	if type(lure) ~= "table" or type(lure.beats) ~= "table" or #lure.beats == 0 or Rarities.byId[reply.rarity] == nil then
		return false, "invalid"
	end
	catch.plan = plan
	catch.lure = lure
	catch.again = reply.again == true
	catch.rarity = reply.rarity
	catch.shape = if type(reply.shape) == "string" then reply.shape else nil
	catch.quick = reply.quick == true
	if catch.look and type(reply.spot) == "string" and type(reply.ground) == "string" and typeof(reply.point) == "Vector3" then
		catch.spotId = reply.spot -- the server has the last word about the ground as well
		GroundController.correct(reply.ground, reply.point, if type(reply.trace) == "string" then reply.trace else nil)
	end
	return true, nil
end

-- Plays the rustles until the alien is there. Answers false when the catch ended meanwhile.
local function playLure(catch: Catch): boolean
	local lure = catch.lure :: Types.LurePlan
	local state = LureSim.newState()
	catch.lureState = state
	catch.lureFrom = os.clock()
	local wasOpen = false
	while true do
		local now = os.clock() - catch.lureFrom
		if LureSim.advance(lure, state, now) > 0 and not state.done then
			wasOpen = true
			CatchController.lured:Fire("rustle", LureSim.stepsLeft(lure, state), lure.steps)
		elseif wasOpen and not LureSim.isOpen(state, now) then
			wasOpen = false
			CatchController.lured:Fire("quiet", LureSim.stepsLeft(lure, state), lure.steps)
		end
		if current ~= catch then
			return false
		elseif state.done then
			return true
		end
		RunService.PreRender:Wait()
	end
end

-- A press while it is still in the cover.
local function tapLure(catch: Catch)
	local lure, state = catch.lure, catch.lureState
	if lure == nil or state == nil or #catch.taps >= Economy.lure.maxTaps then
		return
	end
	local now = os.clock() - catch.lureFrom
	local result = LureSim.tap(lure, state, now)
	if result then
		table.insert(catch.taps, now)
		CatchController.lured:Fire(result, LureSim.stepsLeft(lure, state), lure.steps)
	end
end

local function run(catch: Catch)
	while releasing > 0 do
		task.wait() -- the server still holds the cancelled catch; the throw is already visible
	end
	if current ~= catch then
		return
	end
	local target = if catch.look then Grounds.word else catch.spotId
	local reply = Request.call("Catch.Begin", target, catch.look)
	if reply.error == "busy" and type(reply.token) == "string" then
		-- The server still holds a catch we lost track of. Close it and ask again.
		Request.call("Catch.Finish", reply.token, {})
		reply = Request.call("Catch.Begin", target, catch.look)
	end
	if current ~= catch then
		if reply.ok and type(reply.token) == "string" then
			release(reply.token)
		end
		return
	end
	local good, code = readReply(catch, reply)
	if not good then
		State.showError(code)
		if code ~= "rate" and code ~= "busy" then
			autoPaused = true
		end
		if catch.token then
			release(catch.token)
		end
		toIdle(catch, code or "invalid")
		return
	end

	local throwLeft = catch.startedAt + Economy.catch.throwTime - os.clock()
	if throwLeft > 0 then
		task.wait(throwLeft)
		if current ~= catch then
			return
		end
	end
	setPhase("Luring", catch, nil, nil)
	if current ~= catch or not playLure(catch) then
		return
	end

	local now = os.clock()
	if catch.quick then
		-- Greeting is skipped by the rules but still announced, so that the alien pops out.
		catch.phaseEnd = now + Economy.quickCatch.time
		setPhase("Greeting", catch, 0, nil)
		if current ~= catch then
			return
		end
		setPhase("Beaming", catch, Economy.quickCatch.time, nil)
		CatchController.holdingChanged:Fire(true)
		startFrames()
		return
	end

	catch.call = catch.auto and needsPlayer(catch, reply)
	local greetTime = if catch.call then Economy.autoCatch.callWait else Economy.catch.greetTime
	catch.phaseEnd = now + greetTime
	catch.beamFrom = now + (if catch.auto and not catch.call then AUTO_GREET else POP_TIME)
	InputController.setHoldPhase(true)
	setPhase("Greeting", catch, greetTime, nil)
	if current ~= catch then
		return
	end
	if catch.call then
		State.showToast("info", "catch.auto.call")
	end
	startFrames()
end

local function endDraw(event: DrawEvent)
	if draw then
		draw = nil
		CatchController.drawn:Fire(event)
	end
end

begin = function(auto: boolean)
	endDraw("throw")
	if phase ~= "Idle" or suspended or not State.isReady() then
		return
	end
	local spotId = SpotController.getCurrent()
	if spotId == nil then
		State.showError(if GroundController.getSeek() then "noGround" else "far")
		return
	end
	if State.isBackpackFull() then
		State.showError("full")
		return
	end
	local look: { number }? = nil
	if SpotController.isGround(spotId) then
		-- Asked again at this very moment: the last look is up to 0.15 s old, and the camera may have turned.
		local habitat, way = GroundController.take()
		if habitat == nil then
			State.showError("noGround")
			return
		end
		spotId, look = habitat, way
	end
	if not auto then
		autoPaused = false
	end
	autoToken += 1
	nextId += 1
	local now = os.clock()
	local catch: Catch = {
		id = nextId,
		spotId = spotId,
		look = look,
		startedAt = now,
		auto = auto or autoWanted(),
		quick = false,
		call = false,
		token = nil,
		rarity = nil,
		shape = nil,
		again = false,
		lure = nil,
		lureState = nil,
		lureFrom = 0,
		taps = {},
		plan = nil,
		sim = nil,
		inputs = {},
		holding = false,
		phaseEnd = 0,
		beamFrom = 0,
		accumulator = 0,
		mood = "",
		settled = false,
		settledAt = 0,
	}
	current = catch
	InputController.setCatchActive(true)
	setPhase("Throwing", catch, Economy.catch.throwTime, nil)
	task.spawn(run, catch)
end

-- Input --------------------------------------------------------------------

-- Hold, then let go: a single click anywhere in the world throws nothing. With "tap instead of hold" the first press
-- draws back and the second one throws.
local function startDraw()
	if draw or suspended or not State.isReady() or SpotController.getCurrent() == nil or State.isBackpackFull() then
		return
	end
	local mine = { from = os.clock(), ready = false }
	draw = mine
	CatchController.drawn:Fire("start")
	task.delay(Economy.catch.drawTime, function()
		if draw == mine then
			mine.ready = true
			CatchController.drawn:Fire("ready")
		end
	end)
	task.delay(Economy.catch.drawMax, function()
		if draw == mine then
			endDraw("drop")
		end
	end)
end

-- A press while nothing runs.
local function pressIdle()
	local way = InputController.throwWay()
	if way == "now" then
		begin(false)
	elseif way == "draw" then
		local now = draw
		if now and now.ready then
			begin(false) -- the second press of "tap instead of hold"
		else
			startDraw()
		end
	end
end

local function onPrimaryDown()
	local catch = current
	if phase == "Idle" then
		pressIdle()
	elseif catch == nil then
		return
	elseif phase == "Luring" then
		tapLure(catch)
	elseif phase == "Greeting" and not catch.quick then
		catch.auto = false -- also answers the call of auto catch
		startBeam(catch)
	elseif phase == "Beaming" and not catch.quick then
		catch.auto = false
		setHolding(catch, true)
	elseif phase == "Result" and catch.settled and os.clock() - catch.settledAt >= SKIP_AFTER then
		toIdle(catch, "done") -- the press closes the card; only a longer one goes on with the next throw
		if phase == "Idle" then
			pressIdle()
		end
	end
end

local function onPrimaryUp()
	local catch = current
	local now = draw
	if now and not InputController.isTapToggle() then
		if now.ready then
			begin(false)
		else
			endDraw("short")
		end
		return
	end
	if catch and phase == "Beaming" and not catch.quick and not catch.auto then
		setHolding(catch, false)
	end
end

-- Stops the running catch. Does nothing in Idle, and nothing once the alien is won or gone.
-- reason: "cancel" | "far" | "respawn" | "travel"
function CatchController.cancel(reason: string?)
	autoToken += 1
	endDraw("drop")
	local catch = current
	local why = reason or "cancel"
	if why == "cancel" then
		autoPaused = true
	end
	if catch == nil or phase == "Result" or phase == "Fled" then
		return
	end
	if catch.token then
		release(catch.token)
	end -- without a token `run` closes the catch as soon as the reply arrives
	if catch.holding or (catch.quick and phase == "Beaming") then
		catch.holding = false
		CatchController.holdingChanged:Fire(false)
	end
	toIdle(catch, why)
end

-- Does the alien that ran off still sit where the next throw goes?
function CatchController.isHiding(): boolean
	local known = hiding
	local spotId = SpotController.getCurrent()
	if known == nil or spotId == nil then
		return false
	elseif os.clock() >= known.untilTime then
		hiding = nil
		return false
	end
	return known.key == (if SpotController.isGround(spotId) then GroundController.getAimId() else spotId)
end

-- The same as pressing the lure button; for UI that wants its own button.
function CatchController.lure()
	begin(false)
end

function CatchController.isDrawing(): (boolean, boolean)
	local now = draw
	return now ~= nil, now ~= nil and now.ready
end

function CatchController.getPhase(): Phase
	return phase
end

function CatchController.getInfo(): PhaseInfo
	return lastInfo
end

function CatchController.getProgress(): number
	return progress
end

function CatchController.isHolding(): boolean
	local catch = current
	return catch ~= nil and catch.holding
end

-- Auto catch is unlocked, switched on and not paused by the player.
function CatchController.isAutoRunning(): boolean
	return autoWanted()
end

function CatchController.start()
	if started then
		return
	end
	started = true

	InputController.primaryDown:Connect(onPrimaryDown)
	InputController.primaryUp:Connect(onPrimaryUp)
	InputController.dropped:Connect(function()
		endDraw("drop")
	end)
	InputController.cancel:Connect(function()
		CatchController.cancel("cancel")
	end)

	SpotController.spotEntered:Connect(function(spotId: string)
		autoPaused = false
		InputController.setArmed(true)
		if phase == "Idle" then
			scheduleAuto(AUTO_REST_MIN)
		end
	end)
	SpotController.spotLeft:Connect(function(spotId: string)
		local here = SpotController.getCurrent()
		if here == nil then
			endDraw("drop")
		end
		InputController.setArmed(here ~= nil)
		local catch = current
		if catch and catch.spotId == spotId and phase ~= "Result" and phase ~= "Fled" and not suspended then
			if localPlayer.Character and isAlive() then
				State.showError("far")
			end
			CatchController.cancel("far")
		end
	end)

	TravelController.travelStarted:Connect(function()
		suspended = true
		CatchController.cancel("travel")
	end)
	TravelController.travelEnded:Connect(function()
		suspended = false
	end)
	localPlayer.CharacterRemoving:Connect(function()
		CatchController.cancel("respawn")
	end)

	local autoBefore = State.getSetting("autoCatch")
	State.changed:Connect(function(key: string)
		if key == "settings" or key == "profile" then
			InputController.setTapToggle(State.getSetting("tapToggle"))
		end
		if key == "backpack" and not State.isBackpackFull() then
			fullToastShown = false
		end
		-- Only the switch itself starts a stopped Auto Catch again, not any other setting.
		local autoOn = State.getSetting("autoCatch")
		local switched = autoOn ~= autoBefore
		autoBefore = autoOn
		if switched then
			autoPaused = false
		end
		if phase == "Idle" and (switched or key == "profile" or key == "backpack") then
			scheduleAuto(AUTO_REST_MIN)
		end
	end)
	InputController.setTapToggle(State.getSetting("tapToggle"))
end

return CatchController
