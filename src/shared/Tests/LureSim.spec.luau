--!strict
-- The way out of the cover.
local Shared = script.Parent.Parent
local Types = require(Shared.Types)
local Rarities = require(Shared.Config.Rarities)
local Economy = require(Shared.Config.Economy)
local LureSim = require(Shared.Logic.LureSim)
local Stats = require(Shared.Logic.Stats)

local function stats(lamp: number, scanner: number, treat: string?): Types.GearStats
	return Stats.of({ beamer = lamp, scanner = scanner, pack = 0, rocket = 0 }, treat)
end

-- A tap `late` seconds after every rustle.
local function tapAll(plan: Types.LurePlan, late: number): { number }
	local taps: { number } = {}
	for _, beat in plan.beats do
		table.insert(taps, beat + late)
	end
	return taps
end

local function mean(rarityId: Types.RarityId, gear: Types.GearStats, taps: boolean): number
	local rng, sum = Random.new(4), 0
	for _ = 1, 80 do
		local plan = LureSim.plan(rng, rarityId, gear)
		sum += LureSim.evaluate(plan, if taps then tapAll(plan, 0.3) else {}) :: number
	end
	return sum / 80
end

return function(t: any)
	local starter, best = stats(0, 0), stats(5, 5)
	local rng = Random.new(9)

	for _, rarity in Rarities.list do
		local wait, tapped = mean(rarity.id, starter, false), mean(rarity.id, starter, true)
		t.ok(tapped < wait * 0.8, rarity.id .. " taps make it come sooner")
		t.ok(mean(rarity.id, best, false) < wait * 0.6, rarity.id .. " better gear makes it come sooner")
		t.ok(mean(rarity.id, stats(5, 0), false) < wait and mean(rarity.id, stats(0, 5), false) < wait, rarity.id .. " lamp and scanner both help")
		for _ = 1, 40 do
			local plan = LureSim.plan(rng, rarity.id, starter)
			local longest = LureSim.waitTime(plan)
			t.ok(longest < math.huge and longest == plan.beats[plan.steps], rarity.id .. " waiting always works")

			-- Any taps: it comes, at the latest after all rustles, and never before half the way of taps and rustles.
			local taps: { number } = {}
			local time = 0
			for _ = 1, 30 do
				time += rng:NextNumber(0.05, 1)
				table.insert(taps, time)
			end
			local came = LureSim.evaluate(plan, taps)
			t.ok(came ~= nil and came <= plan.beats[#plan.beats], rarity.id .. " comes whatever one taps")
			t.ok((came :: number) >= plan.beats[math.ceil(plan.steps / 2)], rarity.id .. " never faster than two steps a rustle")

			-- Played live with coarse frames, as on the client.
			local state = LureSim.newState()
			local recorded: { number } = {}
			local now, nextTap = 0, rng:NextNumber(0.2, 0.9)
			while not state.done do
				now += rng:NextNumber(0.008, 0.05)
				LureSim.advance(plan, state, now)
				if now >= nextTap and not state.done then
					nextTap = now + rng:NextNumber(0.3, 1.4)
					if LureSim.tap(plan, state, now) then
						table.insert(recorded, now)
					end
				end
			end
			t.eq(LureSim.evaluate(plan, recorded), state.time, rarity.id .. " live equals replay")
		end
	end

	-- One way, tap by tap.
	local plan: Types.LurePlan = { steps = 5, beats = { 1, 2, 3, 4, 5, 6, 7 }, window = 0.6, stride = 1 }
	local state = LureSim.newState()
	t.eq(LureSim.tap(plan, state, 0.1), nil, "too close to the throw")
	t.eq(LureSim.tap(plan, state, 1.3), "hit", "in time")
	t.eq(LureSim.tap(plan, state, 1.4), nil, "one tap per rustle")
	t.eq(LureSim.stepsLeft(plan, state), 3, "a rustle and a tap")
	t.eq(LureSim.tap(plan, state, 1.8), "miss", "too early")
	t.eq(LureSim.tap(plan, state, 1.85), nil, "it listens already")
	LureSim.advance(plan, state, 2)
	t.eq(LureSim.stepsLeft(plan, state), 3, "skips one rustle")
	t.ok(LureSim.isOpen(state, 2.5) and not LureSim.isOpen(state, 2.7), "the moment to tap")
	t.eq(LureSim.evaluate(plan, {}), 5, "without taps")
	t.eq(LureSim.evaluate(plan, { 1.3, 2.3 }), 3, "with two taps")
	t.eq(LureSim.evaluate(plan, { 1.3, 1.8 }), 5, "one good, one bad")

	-- The Heliograph: two steps with every rustle. Snacks and traces halve the way. A weak lamp makes it longer.
	t.eq(LureSim.plan(rng, "mythic", best).stride, 2, "the signal calls them")
	local steps = Rarities.byId.epic.catch.steps
	t.eq(LureSim.plan(rng, "epic", stats(2, 0)).steps, steps, "the lamp that suits it")
	t.eq(LureSim.plan(rng, "epic", stats(0, 0)).steps, steps + 2 * Economy.lampGap.steps, "two levels missing")
	t.eq(LureSim.plan(rng, "epic", stats(2, 0), 0.5).steps, math.ceil(steps / 2), "half the way at a trace")
	t.eq(LureSim.plan(rng, "epic", stats(2, 0, "speedy_snack")).steps, math.ceil(steps / 2), "half the way with a snack")
	t.ok(LureSim.plan(rng, "common", starter, 1, 7).beats[1] > 7, "a delay comes before the first rustle")
	t.eq(LureSim.waitTime(LureSim.firstPlan()), Economy.catch.lureFirst, "the first catch of all")

	-- Nonsense from a client.
	t.eq(LureSim.evaluate(plan, { 2, 1 }), nil, "times must not go back")
	t.eq(LureSim.evaluate(plan, { 0 / 0 }), nil, "no NaN")
	t.eq(LureSim.evaluate(plan, { -1 }), nil, "no negative times")
	t.eq(LureSim.evaluate(plan, table.create(Economy.lure.maxTaps + 1, 1)), nil, "not too many")
end
