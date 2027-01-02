--!strict
-- The beam. How hard it is for made-up players stands in tools/catch_balance.luau; here are the rules and the goals
-- that must hold whatever the numbers are (docs/FANGSYSTEM.md).
local Shared = script.Parent.Parent
local Types = require(Shared.Types)
local Aliens = require(Shared.Config.Aliens)
local Rarities = require(Shared.Config.Rarities)
local Economy = require(Shared.Config.Economy)
local Strings = require(Shared.Config.Strings)
local Tempers = require(Shared.Config.Tempers)
local CatchSim = require(Shared.Logic.CatchSim)
local Stats = require(Shared.Logic.Stats)

local PLANS = 40
local DT = CatchSim.DT

local function lamp(level: number): Types.GearStats
	return Stats.of({ beamer = level, scanner = 0, pack = 0, rocket = 0 }, nil)
end

-- Toggle times of a player who answers every sign after `reaction` seconds and never falls for a false look.
local function follow(plan: Types.Plan, reaction: number): { number }
	local inputs: { number } = {}
	for index, segment in plan.segments do
		if segment.mood == "curious" then
			table.insert(inputs, if index == 1 then 0 else segment.start + reaction)
			table.insert(inputs, math.max(inputs[#inputs], segment.stop - (segment.warning :: number) + reaction))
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

-- Share of plans that a player wins.
local function wins(rarity: Types.RarityDef, level: number, reaction: number?): number
	local won, samples = 0, 120
	for seed = 1, samples do
		local plan = CatchSim.plan(seed + 1000, rarity.id, lamp(level))
		if CatchSim.evaluate(plan, if reaction then follow(plan, reaction) else { 0 }).success then
			won += 1
		end
	end
	return won / samples
end

return function(t: any)
	local starter, best = lamp(0), lamp(5)
	local species: { [string]: string } = {}
	for _, alien in Aliens.list do
		species[alien.rarity] = alien.id
	end

	for _, rarity in Rarities.list do
		local numbers = rarity.catch
		for seed = 1, PLANS do
			local label = rarity.id .. " seed " .. seed
			local plan = CatchSim.plan(seed, rarity.id, starter, species[rarity.id], if seed % 9 == 0 then "giant" else nil)

			-- Plan shape: starts curious, alternates, has no gaps, outlasts the patience, every scare is announced.
			local expected: Types.Mood = "curious"
			local time = 0
			local shapeOk, warned, peeksInside = true, true, true
			for _, segment in plan.segments do
				if segment.mood ~= expected or segment.start ~= time or segment.stop <= segment.start then
					shapeOk = false
				end
				if segment.mood == "curious" then
					local warning = segment.warning or 0
					warned = warned and warning > 0.1 and warning < segment.stop - segment.start
				elseif segment.peekFrom then
					peeksInside = peeksInside and segment.peekFrom > segment.start and (segment.peekTo :: number) < segment.stop
				end
				time = segment.stop
				expected = if expected == "curious" then "shy" else "curious"
			end
			t.ok(shapeOk and time >= plan.patience, label .. " plan shape")
			t.ok(warned, label .. " every scare is announced")
			t.ok(peeksInside, label .. " a false look lies inside of a shy phase")

			-- No mistake at all: never a scare. Always enough with a lamp that suits it.
			local suited = CatchSim.plan(seed, rarity.id, lamp(numbers.need))
			local good = CatchSim.goodTime(suited)
			t.ok(good < math.huge, label .. " can be won with the lamp it needs")
			t.eq(CatchSim.evaluate(suited, follow(suited, 0)).scares, 0, label .. " letting go at the sign never startles")

			-- Any input: deterministic, ends within the patience, in exactly one way.
			local rng = Random.new(seed * 31 + rarity.order)
			local inputs = randomInputs(rng)
			local one = CatchSim.evaluate(plan, inputs)
			local two = CatchSim.evaluate(CatchSim.plan(seed, rarity.id, starter, species[rarity.id], if seed % 9 == 0 then "giant" else nil), inputs)
			t.ok(
				one.success == two.success and one.perfect == two.perfect and one.finishTime == two.finishTime and one.progress == two.progress,
				label .. " evaluate is deterministic"
			)
			t.ok(one.success ~= one.fled, label .. " ends in exactly one way")
			t.ok(one.finishTime <= plan.patience + 1e-6, label .. " ends in time")
			t.ok(numbers.nerves > 0 or one.scares == 0 or one.finishTime > 0, label .. " scares count")
			if numbers.nerves > 0 then
				t.ok(one.scares <= numbers.nerves, label .. " not more scares than it takes")
			end

			-- Errors below half a step do not change the result.
			local exact, shifted = follow(suited, 0.25), {} :: { number }
			for index, value in exact do
				exact[index] = math.floor(value * 60 + 0.5) / 60
				shifted[index] = exact[index] + 0.004
			end
			t.eq(CatchSim.evaluate(suited, shifted).finishTime, CatchSim.evaluate(suited, exact).finishTime, label .. " tiny timing error")

			-- Live stepping as on the client gives the same result as evaluate.
			local state = CatchSim.newState(plan)
			local recorded: { number } = {}
			local holding = false
			while not state.done do
				local mood, warning = CatchSim.moodAt(plan, state.time)
				local want = mood == "curious" and not (warning and seed % 2 == 0)
				if want ~= holding then
					holding = want
					table.insert(recorded, state.time)
				end
				CatchSim.step(plan, state, holding)
			end
			local live, replay = CatchSim.result(state), CatchSim.evaluate(plan, recorded)
			t.ok(
				live.success == replay.success and live.finishTime == replay.finishTime and live.scares == replay.scares and live.perfect == replay.perfect,
				label .. " live equals replay"
			)
		end
		task.wait()
	end

	-- The goals. Easy ones stay easy, hard ones are hard, and a better lamp is what one wants.
	for _, rarity in Rarities.list do
		local need = rarity.catch.need
		if rarity.order <= 2 then
			t.eq(wins(rarity, 0, 0.45), 1, rarity.id .. " always works with the first lamp")
			t.eq(wins(rarity, 0), 1, rarity.id .. " even works without letting go")
		end
		t.ok(wins(rarity, need, 0.3) >= 0.9, rarity.id .. " works with the lamp made for it")
		if rarity.order >= 4 then
			t.ok(wins(rarity, need - 2, 0.36) <= 0.1, rarity.id .. " needs more than a lamp two levels too small")
			t.ok(wins(rarity, need) <= 0.1, rarity.id .. " can not be won by only holding on")
		end
		local before = 0
		for level = 0, 5 do
			local now = wins(rarity, level, 0.36)
			t.ok(now >= before - 0.05, `{rarity.id}: lamp {level} is not worse than the one before`)
			before = now
		end
		task.wait()
	end

	-- One plan with its own numbers, step by step.
	local function plain(level: number, rarityId: Types.RarityId): (Types.Plan, Types.SimState)
		local plan = CatchSim.plan(11, rarityId, lamp(level))
		return plan, CatchSim.newState(plan)
	end
	local function play(plan: Types.Plan, state: Types.SimState, untilTime: number, holding: boolean): { string }
		local events: { string } = {}
		while not state.done and state.time < untilTime - DT / 2 do
			local event = CatchSim.step(plan, state, holding)
			if event then
				table.insert(events, event)
			end
		end
		return events
	end
	local plan, state = plain(0, "epic")
	local first = plan.segments[1]
	play(plan, state, first.stop - (first.warning :: number) + 0.05, true)
	local before = state.progress
	local events = play(plan, state, first.stop, false)
	t.ok(#events == 1 and events[1] == "clean", "letting go in the warning is clean")
	t.near(state.progress, before + plan.clean, 1e-9, "and pays once")
	local second = plan.segments[2]
	before = state.progress
	events = play(plan, state, second.stop, true)
	t.ok(#events == 1 and events[1] == "scare" and state.scares == 1, "shining on while shy startles once per phase")
	t.near(state.progress, math.max(0, before - plan.scare), 1e-9, "and costs trust")
	play(plan, state, plan.segments[4].stop, true)
	t.ok(state.fled and state.scares == 2, "two scares are too many for an epic one")

	plan, state = plain(2, "epic")
	play(plan, state, plan.segments[1].stop, true)
	events = play(plan, state, plan.segments[2].stop, true)
	t.ok(#events == 1 and events[1] == "shutter" and state.scares == 0, "the shutter saves the first time")
	play(plan, state, plan.segments[3].stop, true)
	t.ok(table.find(play(plan, state, plan.segments[4].stop, true), "scare") ~= nil or state.done, "but only once")

	plan, state = plain(0, "rare")
	t.ok(#play(plan, state, math.min(1.5, plan.segments[1].stop), false) == 0 and state.progress < plan.startProgress, "nobody shines: trust fades")
	plan, state = plain(3, "rare")
	play(plan, state, math.min(1.5, plan.segments[1].stop), false)
	t.eq(state.progress, plan.startProgress, "not with the Ring Lamp")
	t.ok(CatchSim.plan(1, "rare", lamp(1)).startProgress > CatchSim.plan(1, "rare", lamp(0)).startProgress, "the Hand Lamp is trusted from the start")
	t.ok(CatchSim.plan(1, "rare", best, nil, "giant").fill < CatchSim.plan(1, "rare", best).fill, "a giant takes longer")

	-- Doing nothing: the alien loses patience.
	plan = CatchSim.plan(5, "common", starter)
	local idle = CatchSim.evaluate(plan, {})
	t.ok(idle.valid and idle.fled and not idle.success, "idle player")
	t.near(idle.finishTime, plan.patience, 1e-6, "idle ends at the patience limit")

	-- Bad input lists.
	t.ok(not CatchSim.evaluate(plan, { 1, 0.5 }).valid, "times must not go back")
	t.ok(not CatchSim.evaluate(plan, { -1 }).valid, "no negative times")
	t.ok(not CatchSim.evaluate(plan, { 0 / 0 }).valid, "no NaN")
	t.ok(not CatchSim.evaluate(plan, { math.huge }).valid, "no infinity")
	t.ok(not CatchSim.evaluate(plan, table.create(Economy.catch.maxInputs + 1, 1)).valid, "not too many toggles")

	-- Moods as shown.
	local stop, warning = plan.segments[1].stop, plan.segments[1].warning :: number
	local mood, warns = CatchSim.moodAt(plan, stop - warning * 0.5)
	t.ok(mood == "curious" and warns, "warning before shy")
	mood, warns = CatchSim.moodAt(plan, stop - warning - 0.1)
	t.ok(mood == "curious" and not warns, "no early warning")
	mood, warns = CatchSim.moodAt(plan, stop + 0.1)
	t.ok(mood == "shy" and not warns, "shy after the warning")

	-- Tempers.
	for id, temper in Tempers.bySpecies do
		t.ok(Aliens.byId[id] ~= nil, id .. " is an alien")
		t.ok(Tempers.byId[temper] ~= nil, id .. " has a known temper")
	end
	for _, temper in Tempers.list do
		t.ok(Strings.get(temper.nameKey) ~= temper.nameKey and Strings.get(temper.hintKey) ~= temper.hintKey, temper.id .. " has its words")
	end
	t.eq(Tempers.of(nil).id, "calm", "calm without a name")

	-- Help after two flees in a row.
	t.eq(Stats.withFleeStreak(starter, 1).grace, starter.grace, "no help after one flee")
	t.near(Stats.withFleeStreak(starter, 2).grace, starter.grace + Economy.catch.fleeStreakGrace, 1e-9, "help after two flees")
end
