--!strict
local Shared = script.Parent.Parent
local Types = require(Shared.Types)
local Aliens = require(Shared.Config.Aliens)
local Sites = require(Shared.Config.Sites)
local Luck = require(Shared.Logic.Luck)
local Roll = require(Shared.Logic.Roll)

local DRAWS = 200000

-- Five standard deviations of a binomial share.
local function tolerance(chance: number): number
	return 5 * math.sqrt(chance * (1 - chance) / DRAWS) + 1e-9
end

return function(t: any)
	local ctx: Types.CatchContext = { luck = 1, night = false, weather = "aurora" }
	local odds = Luck.odds("lake_ridge", ctx)
	local rng = Random.new(20261231)
	local aliens: { [string]: number } = {}
	local sizes: { [string]: number } = { tiny = 0, normal = 0, big = 0, giant = 0 }
	local shinies, variants = 0, 0
	for _ = 1, DRAWS do
		local alienId, size, shiny, variant = Roll.withOdds(rng, odds, ctx)
		aliens[alienId] = (aliens[alienId] or 0) + 1
		sizes[size] += 1
		if shiny then
			shinies += 1
		end
		if variant then
			variants += 1
		end
	end
	for alienId, chance in odds.aliens do
		t.near((aliens[alienId] or 0) / DRAWS, chance, tolerance(chance), "share of " .. alienId)
	end
	t.near(sizes.tiny / DRAWS, 0.10, tolerance(0.10), "tiny")
	t.near(sizes.normal / DRAWS, 0.70, tolerance(0.70), "normal")
	t.near(sizes.big / DRAWS, 0.16, tolerance(0.16), "big")
	t.near(sizes.giant / DRAWS, 0.04, tolerance(0.04), "giant")
	t.near(shinies / DRAWS, 1 / 40, tolerance(1 / 40), "shiny")
	t.near(variants / DRAWS, 1 / 8, tolerance(1 / 8), "weather variant")

	-- Roll.catch obeys the conditions and is repeatable.
	local first = Random.new(7)
	local second = Random.new(7)
	local calm: Types.CatchContext = { luck = 0, night = false, weather = nil }
	for _ = 1, 500 do
		local a1, z1, s1, w1 = Roll.catch(first, "meadow_flowers", calm)
		local a2, z2, s2, w2 = Roll.catch(second, "meadow_flowers", calm)
		t.ok(a1 == a2 and z1 == z2 and s1 == s2 and w1 == w2, "same seed, same catch")
		t.ok(not w1, "no weather variant without weather")
		t.ok(not Aliens.byId[a1].night, "no night alien by day")
	end

	for _, spot in Sites.spots.list do
		for _ = 1, 20 do
			local alienId, size, shiny, variant = Roll.firstCatch(rng, spot.id)
			t.eq(Aliens.byId[alienId].rarity, if spot.id == "hollow_pale" then "uncommon" else "common", "first catch is common")
			t.ok(size == "normal" and not shiny and not variant, "first catch is plain")
		end
	end
end
