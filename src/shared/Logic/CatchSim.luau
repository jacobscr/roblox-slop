--!strict
-- The beam minigame as a pure fixed-step simulation.
-- Time 0 is the moment the player presses hold for the first time. The client plays with
-- newState/step and records toggle times; the server runs evaluate on them. Both use the
-- same step function, so the same plan and inputs always give the same result.

local Types = require(script.Parent.Parent.Types)
local Rarities = require(script.Parent.Parent.Config.Rarities)
local Economy = require(script.Parent.Parent.Config.Economy)

local STEPS_PER_SECOND = 60
local DT = 1 / STEPS_PER_SECOND
local EPS = 1e-6

local CatchSim = {}

CatchSim.STEPS_PER_SECOND = STEPS_PER_SECOND
CatchSim.DT = DT

local function toStep(seconds: number): number
	return math.floor(seconds * STEPS_PER_SECOND + 0.5)
end

function CatchSim.plan(seed: number, rarityId: Types.RarityId, stats: Types.GearStats): Types.Plan
	local rarity = Rarities.byId[rarityId]
	assert(rarity ~= nil, "CatchSim.plan: unknown rarity " .. tostring(rarityId))
	local numbers = rarity.catch
	local rng = Random.new(seed)

	local segments: { Types.MoodSegment } = {}
	local time = 0
	local mood: Types.Mood = "curious"
	while time < numbers.patience do
		local duration: number
		if mood == "curious" then
			duration = rng:NextNumber(numbers.curiousMin, numbers.curiousMax)
		else
			duration = rng:NextNumber(numbers.shyMin, numbers.shyMax)
		end
		-- Borders sit exactly on simulation steps.
		local stop = toStep(time + duration) * DT
		table.insert(segments, { mood = mood, start = time, stop = stop })
		time = stop
		mood = if mood == "curious" then "shy" else "curious"
	end

	return {
		seed = seed,
		rarity = rarityId,
		segments = segments,
		fill = numbers.fill * stats.power,
		drain = numbers.drain * stats.drainMult,
		grace = stats.grace,
		patience = numbers.patience,
		startProgress = Economy.catch.startProgress,
		target = Economy.catch.target,
	}
end

function CatchSim.newState(plan: Types.Plan): Types.SimState
	return {
		step = 0,
		time = 0,
		progress = plan.startProgress,
		segment = 1,
		shyHeldSteps = 0,
		shyTotalSteps = 0,
		done = false,
		success = false,
		fled = false,
	}
end

-- Moves state.segment to the segment that contains state.time and returns its mood.
local function enterSegment(plan: Types.Plan, state: Types.SimState): Types.Mood
	while state.segment < #plan.segments and state.time >= plan.segments[state.segment].stop - EPS do
		state.segment += 1
		state.shyHeldSteps = 0
	end
	return plan.segments[state.segment].mood
end

-- Advances the state by one DT. Does nothing once state.done is true.
function CatchSim.step(plan: Types.Plan, state: Types.SimState, holding: boolean)
	if state.done then
		return
	end
	local mood = enterSegment(plan, state)
	if holding then
		if mood == "curious" then
			state.progress += plan.fill * DT
		else
			-- Grace counts held time per shy phase; letting go and pressing again does not refill it.
			state.shyHeldSteps += 1
			state.shyTotalSteps += 1
			if state.shyHeldSteps * DT > plan.grace + EPS then
				state.progress -= plan.drain * DT
			end
		end
	end
	state.step += 1
	state.time = state.step * DT

	if state.progress >= plan.target - EPS then
		state.progress = plan.target
		state.done = true
		state.success = true
	elseif state.progress <= 0 then
		state.progress = 0
		state.done = true
		state.fled = true
	elseif state.time >= plan.patience - EPS then
		state.done = true
		state.fled = true
	end
end

-- For display: the mood at a time, whether the 0.5 s warning before "shy" is on, and the
-- seconds left in the segment. The warning is the last part of the curious phase, holding still fills.
function CatchSim.moodAt(plan: Types.Plan, time: number): (Types.Mood, boolean, number)
	local current = plan.segments[#plan.segments]
	for _, segment in plan.segments do
		if time < segment.stop - EPS then
			current = segment
			break
		end
	end
	local left = math.max(0, current.stop - time)
	local warning = current.mood == "curious" and left <= Economy.catch.warning + EPS
	return current.mood, warning, left
end

local function invalid(plan: Types.Plan): Types.CatchResult
	return {
		valid = false,
		success = false,
		fled = false,
		perfect = false,
		finishTime = 0,
		progress = plan.startProgress,
	}
end

-- inputs = times (seconds since the first hold) at which hold switched on, off, on, ...
-- Times snap to the nearest step, so errors below half a step (8 ms) change nothing.
-- After the last toggle its state stays until the alien trusts you or flees.
function CatchSim.evaluate(plan: Types.Plan, inputs: { number }): Types.CatchResult
	local count = #inputs
	if count > Economy.catch.maxInputs then
		return invalid(plan)
	end
	local toggles = table.create(count) :: { number }
	local previous = 0
	for index = 1, count do
		local value: any = inputs[index]
		-- `value ~= value` catches NaN; the range check catches infinities.
		if type(value) ~= "number" or value ~= value or value < 0 or value > 3600 or value < previous then
			return invalid(plan)
		end
		previous = value
		toggles[index] = toStep(value)
	end

	local state = CatchSim.newState(plan)
	local nextToggle = 1
	local holding = false
	while not state.done do
		while nextToggle <= count and toggles[nextToggle] <= state.step do
			holding = not holding
			nextToggle += 1
		end
		CatchSim.step(plan, state, holding)
	end
	return CatchSim.result(state)
end

-- Turns a finished state into the result that evaluate would return for the same inputs.
function CatchSim.result(state: Types.SimState): Types.CatchResult
	return {
		valid = true,
		success = state.success,
		fled = state.fled,
		perfect = state.success and state.shyTotalSteps * DT <= Economy.catch.perfectTolerance + EPS,
		finishTime = state.time,
		progress = state.progress,
	}
end

-- Fastest possible success: hold in every curious step, never while shy.
-- math.huge when even that runs out of patience (never the case with the shipped numbers).
function CatchSim.minTime(plan: Types.Plan): number
	local state = CatchSim.newState(plan)
	while not state.done do
		local mood = enterSegment(plan, state)
		CatchSim.step(plan, state, mood == "curious")
	end
	return if state.success then state.time else math.huge
end

-- Seconds between throwing the treat and the alien peeking out.
function CatchSim.lureTime(rng: Random, stats: Types.GearStats, isFirstCatch: boolean): number
	local numbers = Economy.catch
	if isFirstCatch then
		return numbers.lureFirst
	end
	local base = rng:NextNumber(numbers.lureMin, numbers.lureMax)
	return math.max(numbers.lureFloor, base * (1 - stats.lureSpeed))
end

return table.freeze(CatchSim)
