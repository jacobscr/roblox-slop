--!strict
-- What the catch means for the player right now, as plain data. CatchHud and CatchButton both draw from it,
-- so the panel and the button can never say different things. No instances in here.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Aliens = require(Shared.Config.Aliens)
local Tempers = require(Shared.Config.Tempers)

local State = require(script.Parent.Parent.State)
local GroundController = require(script.Parent.Parent.Controllers.GroundController)
local GuideController = require(script.Parent.Parent.Controllers.GuideController)
local CatchController = require(script.Parent.Parent.Controllers.CatchController)
local InputController = require(script.Parent.Parent.Controllers.InputController)

-- "seek": nothing to throw at from here, but a large ground is near enough to show the way.
export type Stage = "away" | "seek" | "ready" | "full" | "wait" | "greet" | "beam" | "done"
export type Mood = "curious" | "warning" | "shy" | "peek" -- peek: looks out without meaning it, still shy
-- A short word about what just happened. good = green, otherwise red.
export type Note = { key: string, good: boolean }
export type View = {
	stage: Stage,
	mood: Mood,
	hint: string, -- Strings key of the big word
	act: boolean, -- true = the player should do something now
	rarity: string?, -- for colours only, never as a word
	name: string?, -- who it is, for a species the player has caught before
	seconds: number?, -- length of the stage; set only when it has just begun
	quick: boolean,
	canCancel: boolean,
	seek: GroundController.Seek?, -- only in the stage "seek"
	holding: boolean, -- the beam is on, or the finger already waits for it
	steps: number, -- while waiting: how many steps it still has to come
	near: number, -- while waiting: 0 far away, 1 here
	trait: string?, -- Strings key: how it behaves, or that the lamp is too weak for it
	tough: boolean, -- the lamp is too weak for it
	calmLeft: number, -- scares it still takes
	calmMax: number, -- 0 = any number
	note: Note?,
}

local NOTE_TIME = 0.9
local NOTES: { [string]: Note } = {
	clean = { key = "catch.note.clean", good = true },
	scare = { key = "catch.note.scare", good = false },
	shutter = { key = "catch.note.shutter", good = true },
	hit = { key = "catch.note.hit", good = true },
	miss = { key = "catch.note.miss", good = false },
}

local CatchView = {}

CatchView.changed = Signal.new() :: Signal.Signal<View>

local stage: Stage = "away"
local mood: Mood = "curious"
local info: CatchController.PhaseInfo = CatchController.getInfo()
local auto = false -- the player can take over in the middle of a phase
local frozen = false -- a preview for screenshots is on screen
local frozenHolding = false
local steps, near, open = 0, 0, false
local calmLeft = 0
local shut = false -- the lamp has let go by itself
local note: Note? = nil
local noteToken = 0

local function hintFor(holding: boolean): (string, boolean)
	local toggle = InputController.isTapToggle()
	if stage == "full" then
		return "pack.full", false
	elseif stage == "ready" then
		local drawing, drawn = CatchController.isDrawing()
		if drawn then
			return if toggle then "catch.throw.tap" else "catch.throw", true
		elseif drawing then
			return "catch.aim", true
		end
		local again = CatchController.isHiding()
		if toggle or InputController.kind() == "touch" then
			return if again then "catch.lureAgain" else "catch.lure", true
		end
		return if again then "catch.holdLureAgain" else "catch.holdLure", true
	elseif stage == "seek" then
		return "catch.lure", false
	elseif stage == "wait" then
		if open and not auto then
			return "catch.now", true
		end
		return if info.again then "catch.again" else "catch.waiting", false
	elseif info.quick then
		return "catch.quick", false
	elseif auto and not info.call then
		return "catch.auto", false
	elseif stage == "greet" then
		if holding then
			return "catch.keep", false
		end
		return if toggle then "catch.tap" else "catch.hold", true
	elseif mood == "shy" or mood == "peek" then
		if holding and not shut then
			return if toggle then "catch.tapRelease" else "catch.release", true
		end
		return "catch.wait", false
	elseif holding then
		if mood == "warning" then
			return "catch.ready", false -- a heads-up, nothing to do yet
		end
		return if toggle then "catch.good" else "catch.keep", false
	end
	if mood == "warning" then
		return "catch.wait", false
	end
	return if toggle then "catch.tap" else "catch.hold", true
end

local function isHolding(): boolean
	if frozen then
		return frozenHolding
	elseif stage == "greet" then
		return not InputController.isTapToggle() and InputController.isPrimaryDown()
	end
	return CatchController.isHolding()
end

local function build(seconds: number?, holding: boolean): View
	local hint, act = hintFor(holding)
	local alien = if info.shape then Aliens.byId[info.shape] else nil
	local temper = if info.temper then Tempers.byId[info.temper] else nil
	return {
		stage = stage,
		mood = mood,
		hint = hint,
		act = act,
		rarity = info.rarity,
		name = if alien and State.isKnown(alien.id) then alien.name else nil,
		seconds = seconds,
		quick = info.quick,
		canCancel = CatchView.isCatching(stage),
		seek = if stage == "seek" then GroundController.getSeek() else nil,
		holding = holding,
		steps = steps,
		near = near,
		trait = if info.gap > 0 then "catch.tough" elseif temper then temper.nameKey else nil,
		tough = info.gap > 0,
		calmLeft = calmLeft,
		calmMax = info.nerves,
		note = note,
	}
end

local function fire(seconds: number?)
	if not frozen then
		CatchView.changed:Fire(build(seconds, isHolding()))
	end
end

local function say(event: string)
	note = NOTES[event]
	noteToken += 1
	local token = noteToken
	task.delay(NOTE_TIME, function()
		if token == noteToken and note then
			note = nil
			fire(nil)
		end
	end)
end

local function refreshIdle()
	if State.getSpot() == nil then
		-- One thing at a time: Pip or a full bag show their own way.
		local mayLook = GroundController.getSeek() ~= nil and not GuideController.isRunning() and not State.isBackpackFull()
		stage = if mayLook then "seek" else "away"
	elseif State.isBackpackFull() then
		stage = "full"
	else
		stage = "ready"
	end
	mood = "curious"
	fire(nil)
end

local function onPhase(phase: CatchController.Phase, new: CatchController.PhaseInfo)
	info = new
	auto = new.auto
	if phase == "Idle" then
		refreshIdle()
		return
	elseif phase == "Throwing" or phase == "Luring" then
		stage = "wait"
	elseif phase == "Greeting" then
		stage = "greet"
	elseif phase == "Beaming" then
		stage = "beam"
	else
		stage = "done"
	end
	mood = "curious"
	note = nil
	shut = false
	calmLeft = new.nerves
	if phase == "Throwing" then
		steps, near, open = 0, 0, false
	end
	fire(new.seconds)
end

-- From the throw until the alien is caught or gone.
function CatchView.isCatching(value: Stage): boolean
	return value == "wait" or value == "greet" or value == "beam"
end

function CatchView.get(): View
	return build(nil, isHolding())
end

-- Studio screenshots only: shows a made-up moment until endPreview.
function CatchView.preview(previewStage: Stage, previewMood: Mood, holding: boolean)
	frozen = true
	frozenHolding = holding
	stage = previewStage
	mood = previewMood
	info = { catchId = 0, rarity = "epic", quick = false, auto = false, call = false, again = false, temper = "jumpy", gap = 0, nerves = 2 }
	steps, near, open = 3, 0.55, holding
	calmLeft = 1
	auto = false
	CatchView.changed:Fire(build(if previewStage == "beam" then 24 else nil, holding))
end

function CatchView.endPreview()
	frozen = false
	refreshIdle()
end

function CatchView.start()
	CatchController.phaseChanged:Connect(onPhase)
	CatchController.moodChanged:Connect(function(name: string)
		if name == "curious" or name == "warning" or name == "shy" or name == "peek" then
			if name == "curious" then
				shut = false
			end
			mood = name :: Mood
			fire(nil)
		end
	end)
	CatchController.lured:Connect(function(event: CatchController.LureEvent, left: number, total: number)
		steps = left
		near = 1 - left / math.max(1, total)
		open = event == "rustle"
		if event == "hit" or event == "miss" then
			say(event)
		end
		fire(nil)
	end)
	CatchController.drawn:Connect(function()
		if stage == "ready" then
			fire(nil)
		end
	end)
	CatchController.beamed:Connect(function(event: CatchController.BeamEvent, left: number)
		calmLeft = left
		shut = shut or event == "shutter"
		say(event)
		fire(nil)
	end)
	CatchController.holdingChanged:Connect(function()
		if stage == "beam" then
			fire(nil)
		end
	end)
	InputController.primaryDown:Connect(function()
		if stage == "beam" and auto then
			auto = false
			fire(nil)
		elseif stage == "greet" then
			fire(nil)
		end
	end)
	InputController.primaryUp:Connect(function()
		if stage == "greet" then
			fire(nil)
		end
	end)
	local function refreshIfIdle()
		if CatchController.getPhase() == "Idle" then
			refreshIdle()
		end
	end
	GroundController.seekChanged:Connect(refreshIfIdle)
	GuideController.targetChanged:Connect(refreshIfIdle)
	State.changed:Connect(function(key: string)
		if (key == "spot" or key == "backpack" or key == "stats" or key == "profile") and CatchController.getPhase() == "Idle" then
			refreshIdle()
		elseif key == "settings" then
			fire(nil)
		end
	end)
	refreshIdle()
end

return CatchView
