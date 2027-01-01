--!strict
-- What the catch means for the player right now, as plain data. CatchHud and CatchButton both draw from it,
-- so the panel and the button can never say different things. No instances in here.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)

local State = require(script.Parent.Parent.State)
local GroundController = require(script.Parent.Parent.Controllers.GroundController)
local GuideController = require(script.Parent.Parent.Controllers.GuideController)
local CatchController = require(script.Parent.Parent.Controllers.CatchController)
local InputController = require(script.Parent.Parent.Controllers.InputController)

-- "seek": nothing to throw at from here, but a large ground is near enough to show the way.
export type Stage = "away" | "seek" | "ready" | "full" | "wait" | "greet" | "beam" | "done"
export type Mood = "curious" | "warning" | "shy"
export type View = {
	stage: Stage,
	mood: Mood,
	hint: string, -- Strings key of the big word
	act: boolean, -- true = the player should do something now
	rarity: string?,
	seconds: number?, -- length of the stage; set only when it has just begun
	quick: boolean,
	canCancel: boolean,
	seek: GroundController.Seek?, -- only in the stage "seek"
	holding: boolean, -- the beam is on, or the finger already waits for it
}

local CatchView = {}

CatchView.changed = Signal.new() :: Signal.Signal<View>

local stage: Stage = "away"
local mood: Mood = "curious"
local info: CatchController.PhaseInfo = CatchController.getInfo()
local auto = false -- the player can take over in the middle of a phase
local frozen = false -- a preview for screenshots is on screen
local frozenHolding = false

local function hintFor(holding: boolean): (string, boolean)
	local toggle = InputController.isTapToggle()
	if stage == "full" then
		return "pack.full", false
	elseif stage == "ready" then
		return "catch.lure", true
	elseif stage == "seek" then
		return "catch.lure", false
	elseif stage == "wait" then
		return "catch.waiting", false
	elseif info.quick then
		return "catch.quick", false
	elseif auto and not info.call then
		return "catch.auto", false
	elseif stage == "greet" then
		if holding then
			return "catch.keep", false
		end
		return if toggle then "catch.tap" else "catch.hold", true
	elseif mood == "shy" then
		if holding then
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
	return {
		stage = stage,
		mood = mood,
		hint = hint,
		act = act,
		rarity = info.rarity,
		seconds = seconds,
		quick = info.quick,
		canCancel = CatchView.isCatching(stage),
		seek = if stage == "seek" then GroundController.getSeek() else nil,
		holding = holding,
	}
end

local function fire(seconds: number?)
	if not frozen then
		CatchView.changed:Fire(build(seconds, isHolding()))
	end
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
	info = { catchId = 0, rarity = "epic", quick = false, auto = false, call = false }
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
		if name == "curious" or name == "warning" or name == "shy" then
			mood = name :: Mood
			fire(nil)
		end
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
