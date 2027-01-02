--!strict
-- The beam minigame as a pure fixed-step simulation.
--   Curious: shining fills the ring. Nobody shines: it slowly loses interest.
--   Warning: still curious, but about to take fright. Letting go now is "clean": a little trust at once.
--   Shy: shining longer than the lamp's grace startles it. That costs trust, and with too many scares it runs off.
-- Numbers: Config/Rarities (alien), Config/Tempers (species), Config/Gear (lamp). See docs/FANGSYSTEM.md.
-- Time 0 is the moment the player presses hold for the first time. The client plays with
-- newState/step and records toggle times; the server runs evaluate on them. Both use the
-- same step function, so the same plan and inputs always give the same result.

local Types = require(script.Parent.Parent.Types)
local Rarities = require(script.Parent.Parent.Config.Rarities)
local Economy = require(script.Parent.Parent.Config.Economy)
local Tempers = require(script.Parent.Parent.Config.Tempers)
local Stats = require(script.Parent.Stats)

local STEPS_PER_SECOND = 60
local DT = 1 / STEPS_PER_SECOND
local EPS = 1e-6
local MIN_CURIOUS = 0.8 -- seconds; always time to press, see the warning and let go
local WARNING_MIN, WARNING_MAX = 0.65, 1.25
local PEEK_FROM, PEEK_TO = 0.4, 0.72 -- shares of a shy phase

local CatchSim = {}

CatchSim.STEPS_PER_SECOND = STEPS_PER_SECOND
CatchSim.DT = DT

local function toStep(seconds: number): number
	return math.floor(seconds * STEPS_PER_SECOND + 0.5)
end

-- alienId and size only shape the numbers; the plan does not name them.
function CatchSim.plan(seed: number, rarityId: Types.RarityId, stats: Types.GearStats, alienId: string?, size: Types.SizeId?): Types.Plan
	local rarity = Rarities.byId[rarityId]
	assert(rarity ~= nil, "CatchSim.plan: unknown rarity " .. tostring(rarityId))
	local numbers = rarity.catch
	local temper = Tempers.of(alienId)
	local gap = Stats.lampGap(stats.lamp, rarityId)
	local weight = if size then Economy.sizes.byId[size].weight else 1
	local warning = numbers.warning * temper.warning * Economy.lampGap.warning ^ gap
	local rng = Random.new(seed)

	local segments: { Types.MoodSegment } = {}
	local time = 0
	local mood: Types.Mood = "curious"
	local hurry = 1
	while time < numbers.patience do
		local segment: Types.MoodSegment
		if mood == "curious" then
			local duration = rng:NextNumber(numbers.curiousMin, numbers.curiousMax) * temper.curious * hurry
			hurry *= temper.hurry
			segment = { mood = mood, start = time, stop = toStep(time + math.max(duration, MIN_CURIOUS)) * DT }
			-- Some scares come quicker than others, so nobody can let go in a fixed rhythm.
			segment.warning = warning * rng:NextNumber(WARNING_MIN, WARNING_MAX)
		else
			local duration = rng:NextNumber(numbers.shyMin, numbers.shyMax) * temper.shy
			segment = { mood = mood, start = time, stop = toStep(time + duration) * DT }
			if rng:NextNumber() < temper.peek then
				segment.peekFrom = time + duration * PEEK_FROM
				segment.peekTo = time + duration * PEEK_TO
			end
		end
		-- Borders sit exactly on simulation steps.
		table.insert(segments, segment)
		time = segment.stop
		mood = if mood == "curious" then "shy" else "curious"
	end

	return {
		seed = seed,
		rarity = rarityId,
		segments = segments,
		temper = temper.id,
		gap = gap,
		fill = numbers.fill * stats.power * Economy.lampGap.fill ^ gap / weight,
		fade = if stats.perks.halo then 0 else numbers.fade * temper.fade,
		scare = numbers.scare,
		nerves = numbers.nerves,
		clean = Economy.catch.clean,
		grace = stats.grace,
		shutters = if stats.perks.shutter then 1 else 0,
		armBonus = if stats.perks.arms then Economy.catch.armBonus else 0,
		patience = numbers.patience,
		startProgress = Economy.catch.startProgress + (if stats.perks.warm then Economy.catch.warmStart else 0),
		target = Economy.catch.target,
	}
end

function CatchSim.newState(plan: Types.Plan): Types.SimState
	return {
		step = 0,
		time = 0,
		progress = plan.startProgress,
		segment = 1,
		heldSteps = 0,
		idleSteps = 0,
		shyTotalSteps = 0,
		wasHolding = false,
		settled = false,
		scares = 0,
		shutters = plan.shutters,
		arms = 0,
		cleans = 0,
		done = false,
		success = false,
		fled = false,
	}
end

-- Moves state.segment to the segment that contains state.time and returns it.
local function enterSegment(plan: Types.Plan, state: Types.SimState): Types.MoodSegment
	while state.segment < #plan.segments and state.time >= plan.segments[state.segment].stop - EPS do
		state.segment += 1
		state.heldSteps = 0
		state.idleSteps = 0
		state.settled = false
	end
	return plan.segments[state.segment]
end

-- The end of a curious phase, in which one sees that it is about to take fright.
local function isWarning(segment: Types.MoodSegment, left: number): boolean
	return segment.mood == "curious" and left <= (segment.warning or 0) + EPS
end

local function curiousStep(plan: Types.Plan, state: Types.SimState, holding: boolean, warned: boolean)
	if holding then
		state.heldSteps += 1
		state.idleSteps = 0
		state.progress += plan.fill * (1 + state.arms * plan.armBonus) * DT
		return
	end
	if warned and state.wasHolding and not state.settled and state.heldSteps * DT >= Economy.catch.cleanHeld then
		-- Let go in time: it noticed that, and trusts a little more.
		state.settled = true
		state.cleans += 1
		state.progress += plan.clean
		state.arms = math.min(state.arms + 1, Economy.catch.maxArms)
	end
	if not warned then
		state.idleSteps += 1
		if state.idleSteps * DT > Economy.catch.fadeAfter + EPS then
			state.progress = math.max(state.progress - plan.fade * DT, 0)
		end
	end
end

local function shyStep(plan: Types.Plan, state: Types.SimState)
	-- Grace counts held time per shy phase; letting go and pressing again does not refill it.
	state.heldSteps += 1
	state.shyTotalSteps += 1
	if state.settled or state.heldSteps * DT <= plan.grace + EPS then
		return
	end
	state.settled = true -- once per phase, it sits deep in the cover now
	if state.shutters > 0 then
		state.shutters -= 1
		return
	end
	state.scares += 1
	state.arms = 0
	state.progress = math.max(state.progress - plan.scare, 0)
end

-- Advances the state by one DT. Does nothing once state.done is true.
-- Returns what happened in this step, for sounds and words.
function CatchSim.step(plan: Types.Plan, state: Types.SimState, holding: boolean): ("clean" | "scare" | "shutter")?
	if state.done then
		return nil
	end
	local segment = enterSegment(plan, state)
	local cleans, scares, shutters = state.cleans, state.scares, state.shutters
	if segment.mood == "curious" then
		curiousStep(plan, state, holding, isWarning(segment, segment.stop - state.time))
	elseif holding then
		shyStep(plan, state)
	end
	state.wasHolding = holding
	state.step += 1
	state.time = state.step * DT

	if state.progress >= plan.target - EPS then
		state.progress = plan.target
		state.done = true
		state.success = true
	elseif (plan.nerves > 0 and state.scares >= plan.nerves) or state.time >= plan.patience - EPS then
		state.done = true
		state.fled = true
	end
	return if state.cleans > cleans
		then "clean"
		elseif state.scares > scares then "scare"
		elseif state.shutters < shutters then "shutter"
		else nil
end

-- For display: the mood at a time, whether the warning before "shy" is on, the seconds left in the segment, and whether
-- it looks out without meaning it. The warning is the last part of the curious phase, holding still fills.
function CatchSim.moodAt(plan: Types.Plan, time: number): (Types.Mood, boolean, number, boolean)
	local current = plan.segments[#plan.segments]
	for _, segment in plan.segments do
		if time < segment.stop - EPS then
			current = segment
			break
		end
	end
	local left = math.max(0, current.stop - time)
	local warning = isWarning(current, left)
	local from, to = current.peekFrom, current.peekTo
	return current.mood, warning, left, from ~= nil and to ~= nil and time >= from and time < to
end

local function invalid(plan: Types.Plan): Types.CatchResult
	return {
		valid = false,
		success = false,
		fled = false,
		perfect = false,
		finishTime = 0,
		progress = plan.startProgress,
		scares = 0,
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
		perfect = state.success and state.scares == 0 and state.shyTotalSteps * DT <= Economy.catch.perfectTolerance + EPS,
		finishTime = state.time,
		progress = state.progress,
		scares = state.scares,
	}
end

-- Time of a player who makes no mistake: shines in every curious step but the last of a phase, never while shy.
-- math.huge when even that runs out of patience.
function CatchSim.goodTime(plan: Types.Plan): number
	local state = CatchSim.newState(plan)
	while not state.done do
		local mood, _, left = CatchSim.moodAt(plan, state.time)
		CatchSim.step(plan, state, mood == "curious" and left > DT * 1.5)
	end
	return if state.success then state.time else math.huge
end

return table.freeze(CatchSim)
