--!strict
-- The way out of the cover as a pure simulation: with every rustle the alien comes a step closer, and a tap at that
-- moment brings it one step more. A tap at the wrong moment makes it skip a rustle. Waiting always works, it only takes
-- longer. How many steps and how fast depends on the alien, the lamp and the scanner.
-- The client plays with newState/advance/tap and records its taps; the server repeats them with evaluate.

local Types = require(script.Parent.Parent.Types)
local Rarities = require(script.Parent.Parent.Config.Rarities)
local Economy = require(script.Parent.Parent.Config.Economy)
local Stats = require(script.Parent.Stats)

local NUMBERS = Economy.lure

local LureSim = {}

-- mult: traces and the like shorten the way. delay: seconds before the first rustle counts (against rerolls).
function LureSim.plan(rng: Random, rarityId: Types.RarityId, stats: Types.GearStats, mult: number?, delay: number?): Types.LurePlan
	local rarity = Rarities.byId[rarityId]
	assert(rarity ~= nil, "LureSim.plan: unknown rarity " .. tostring(rarityId))
	local wanted = rarity.catch.steps + Stats.lampGap(stats.lamp, rarityId) * Economy.lampGap.steps
	local steps = math.max(1, math.ceil(wanted * (mult or 1) * stats.lureSteps - 1e-6))
	local beat = math.max(stats.beat, NUMBERS.minBeat)
	local beats: { number } = {}
	local time = delay or 0
	for index = 1, steps + NUMBERS.spareBeats do
		time += beat * (1 + rng:NextNumber(-NUMBERS.jitter, NUMBERS.jitter))
		beats[index] = time
	end
	return {
		steps = steps,
		beats = beats,
		window = math.min(NUMBERS.window, beat * NUMBERS.windowShare),
		stride = if stats.perks.signal then 2 else 1,
	}
end

-- The very first catch of a player: one rustle, and there it is.
function LureSim.firstPlan(delay: number?): Types.LurePlan
	return { steps = 1, beats = { Economy.catch.lureFirst + (delay or 0) }, window = NUMBERS.window, stride = 1 }
end

function LureSim.newState(): Types.LureState
	return { nextBeat = 1, position = 0, openUntil = -1, hushed = false, done = false, time = 0 }
end

local function arrive(state: Types.LureState, time: number)
	state.done = true
	state.time = time
end

-- Plays all rustles up to `time`. Returns how many there were. However finely time is cut, the result is the same.
function LureSim.advance(plan: Types.LurePlan, state: Types.LureState, time: number): number
	local heard = 0
	while not state.done and state.nextBeat <= #plan.beats and plan.beats[state.nextBeat] <= time do
		local at = plan.beats[state.nextBeat]
		state.nextBeat += 1
		heard += 1
		state.openUntil = at + plan.window
		if state.hushed then
			state.hushed = false
		else
			state.position += plan.stride
		end
		if state.position >= plan.steps or state.nextBeat > #plan.beats then
			arrive(state, at)
		end
	end
	return heard
end

-- "hit": one step closer. "miss": it listens and skips the next rustle. nil: means nothing.
function LureSim.tap(plan: Types.LurePlan, state: Types.LureState, time: number): ("hit" | "miss")?
	LureSim.advance(plan, state, time)
	if state.done or time < NUMBERS.deaf then
		return nil
	end
	if time <= state.openUntil then
		state.openUntil = -1 -- one tap per rustle
		state.position += 1
		if state.position >= plan.steps then
			arrive(state, time)
		end
		return "hit"
	end
	local last = plan.beats[state.nextBeat - 1]
	if last and time <= last + plan.window then
		return nil -- a second tap at the same rustle
	end
	if state.hushed then
		return nil
	end
	state.hushed = true
	return "miss"
end

-- Would a tap count right now?
function LureSim.isOpen(state: Types.LureState, time: number): boolean
	return not state.done and time <= state.openUntil
end

function LureSim.stepsLeft(plan: Types.LurePlan, state: Types.LureState): number
	return math.max(0, plan.steps - state.position)
end

-- Seconds until it peeks out, for these taps, or nil when the list makes no sense.
function LureSim.evaluate(plan: Types.LurePlan, taps: { number }): number?
	if #taps > NUMBERS.maxTaps then
		return nil
	end
	local state = LureSim.newState()
	local previous = 0
	for index = 1, #taps do
		local value: any = taps[index]
		if type(value) ~= "number" or value ~= value or value < previous or value > 3600 then
			return nil
		end
		previous = value
		LureSim.tap(plan, state, value)
	end
	LureSim.advance(plan, state, math.huge)
	return state.time
end

-- Seconds without a single tap.
function LureSim.waitTime(plan: Types.LurePlan): number
	return LureSim.evaluate(plan, {}) :: number
end

return table.freeze(LureSim)
