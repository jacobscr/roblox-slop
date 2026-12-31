--!strict
local Shared = script.Parent.Parent
local Types = require(Shared.Types)
local Rarities = require(Shared.Config.Rarities)
local Economy = require(Shared.Config.Economy)
local CatchSim = require(Shared.Logic.CatchSim)
local Stats = require(Shared.Logic.Stats)

local PLANS = 60

-- Toggle times of a player who follows the mood with a fixed delay. Because of the 0.5 s
-- warning, letting go happens `reaction` seconds after the warning starts.
local function followMood(plan: Types.Plan, reaction: number): { number }
	local inputs: { number } = {}
	for index, segment in plan.segments do
		if segment.mood == "curious" then
			table.insert(inputs, if index == 1 then 0 else segment.start + reaction)
			local release = segment.stop
			if reaction > 0 then
				release = segment.stop - Economy.catch.warning + reaction
			end
			table.insert(inputs, release)
		end
	end
	return inputs
end

local function randomInputs(rng: Random): { number }
	local inputs: { number } = {}
	local time = rng:NextNumber(0, 0.5)
	while time < 30 do
		table.insert(inputs, time)
		time += rng:NextNumber(0.1, 2)
	end
	return inputs
end

return function(t: any)
	local starter = Stats.of({ beamer = 0, scanner = 0, pack = 0, rocket = 0 }, nil)
	local best = Stats.of({ beamer = 5, scanner = 5, pack = 5, rocket = 3 }, nil)

	for _, rarity in Rarities.list do
		for seed = 1, PLANS do
			local label = rarity.id .. " seed " .. seed
			local plan = CatchSim.plan(seed, rarity.id, starter)

			-- Plan shape: starts curious, alternates, has no gaps, outlasts the patience.
			local expected: Types.Mood = "curious"
			local time = 0
			local shapeOk = true
			for _, segment in plan.segments do
				if segment.mood ~= expected or segment.start ~= time or segment.stop <= segment.start then
					shapeOk = false
				end
				time = segment.stop
				expected = if expected == "curious" then "shy" else "curious"
			end
			t.ok(shapeOk and time >= plan.patience, label .. " plan shape")

			-- Holding exactly while curious always works, is perfect and hits minTime.
			local minTime = CatchSim.minTime(plan)
			local perfect = CatchSim.evaluate(plan, followMood(plan, 0))
			t.ok(perfect.valid and perfect.success and perfect.perfect, label .. " perfect player")
			t.near(perfect.finishTime, minTime, 1e-9, label .. " perfect equals minTime")

			-- Fast (0.35 s) and slow (0.8 s) players.
			local fast = CatchSim.evaluate(plan, followMood(plan, 0.35))
			t.ok(fast.success and fast.perfect, label .. " fast player")
			t.ok(fast.finishTime >= minTime - 1e-9, label .. " fast is not below minTime")
			local slow = CatchSim.evaluate(plan, followMood(plan, 0.8))
			if rarity.order < 6 then
				t.ok(slow.success, label .. " slow player")
			end

			-- Never letting go.
			local held = CatchSim.evaluate(plan, { 0 })
			if rarity.order <= 3 then
				t.ok(held.success, label .. " never releasing works through rare")
				t.ok(held.finishTime >= minTime - 1e-9, label .. " held is not below minTime")
			elseif rarity.order >= 5 then
				t.ok(held.fled and not held.success, label .. " never releasing fails from legendary")
			end
			-- Max gear forgives everything through legendary (mythic is about 99.97 %, so not asserted).
			if rarity.order <= 5 then
				t.ok(CatchSim.evaluate(CatchSim.plan(seed, rarity.id, best), { 0 }).success, label .. " best gear forgives")
			end

			-- Any input: deterministic, never faster than minTime, ends within the patience.
			local rng = Random.new(seed * 31 + rarity.order)
			local inputs = randomInputs(rng)
			local one = CatchSim.evaluate(plan, inputs)
			local two = CatchSim.evaluate(CatchSim.plan(seed, rarity.id, starter), inputs)
			t.ok(
				one.success == two.success
					and one.fled == two.fled
					and one.perfect == two.perfect
					and one.finishTime == two.finishTime
					and one.progress == two.progress,
				label .. " evaluate is deterministic"
			)
			t.ok(one.success ~= one.fled, label .. " ends in exactly one way")
			t.ok(one.finishTime <= plan.patience + 1e-6, label .. " ends in time")
			if one.success then
				t.ok(one.finishTime >= minTime - 1e-9, label .. " random is not below minTime")
			end

			-- Errors below half a step do not change the result.
			local shifted: { number } = {}
			for index, value in followMood(plan, 0) do
				shifted[index] = value + 0.004
			end
			t.eq(CatchSim.evaluate(plan, shifted).finishTime, perfect.finishTime, label .. " tiny timing error")

			-- Live stepping as on the client gives the same result as evaluate.
			local state = CatchSim.newState(plan)
			local recorded: { number } = {}
			local holding = false
			while not state.done do
				local mood = CatchSim.moodAt(plan, state.time)
				local want = mood == "curious"
				if want ~= holding then
					holding = want
					table.insert(recorded, state.time)
				end
				CatchSim.step(plan, state, holding)
			end
			local live = CatchSim.result(state)
			local replay = CatchSim.evaluate(plan, recorded)
			t.ok(live.success == replay.success and live.finishTime == replay.finishTime, label .. " live equals replay")
		end
	end

	-- Doing nothing: the alien loses patience.
	local plan = CatchSim.plan(5, "common", starter)
	local idle = CatchSim.evaluate(plan, {})
	t.ok(idle.valid and idle.fled and not idle.success, "idle player")
	t.near(idle.finishTime, 20, 1e-6, "idle ends at the patience limit")

	-- Bad input lists.
	t.ok(not CatchSim.evaluate(plan, { 1, 0.5 }).valid, "times must not go back")
	t.ok(not CatchSim.evaluate(plan, { -1 }).valid, "no negative times")
	t.ok(not CatchSim.evaluate(plan, { 0 / 0 }).valid, "no NaN")
	t.ok(not CatchSim.evaluate(plan, { math.huge }).valid, "no infinity")
	t.ok(not CatchSim.evaluate(plan, table.create(Economy.catch.maxInputs + 1, 1)).valid, "not too many toggles")

	-- Warning: on in the last 0.5 s of a curious phase only.
	local firstStop = plan.segments[1].stop
	local mood, warning = CatchSim.moodAt(plan, firstStop - 0.3)
	t.ok(mood == "curious" and warning, "warning before shy")
	mood, warning = CatchSim.moodAt(plan, firstStop - 0.8)
	t.ok(mood == "curious" and not warning, "no early warning")
	mood, warning = CatchSim.moodAt(plan, firstStop + 0.1)
	t.ok(mood == "shy" and not warning, "shy after the warning")

	-- Lure time.
	local rng = Random.new(3)
	t.eq(CatchSim.lureTime(rng, starter, true), 1, "first catch lures in 1 s")
	local snack = Stats.of({ beamer = 0, scanner = 0, pack = 0, rocket = 0 }, "speedy_snack")
	for _ = 1, 200 do
		local normal = CatchSim.lureTime(rng, starter, false)
		t.ok(normal >= 2 and normal <= 6, "starter lure range")
		local quick = CatchSim.lureTime(rng, best, false)
		t.ok(quick >= 1 and quick <= 2.4 + 1e-9, "best lure range")
		local snacked = CatchSim.lureTime(rng, snack, false)
		t.ok(snacked >= 1 and snacked <= 3, "snack halves the lure")
	end

	-- Help after two flees in a row.
	t.eq(Stats.withFleeStreak(starter, 1).grace, starter.grace, "no help after one flee")
	t.near(Stats.withFleeStreak(starter, 2).grace, starter.grace + 0.2, 1e-9, "help after two flees")
end
