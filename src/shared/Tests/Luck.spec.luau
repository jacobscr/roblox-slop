--!strict
local Shared = script.Parent.Parent
local Types = require(Shared.Types)
local Aliens = require(Shared.Config.Aliens)
local Sites = require(Shared.Config.Sites)
local Rarities = require(Shared.Config.Rarities)
local Economy = require(Shared.Config.Economy)
local Conditions = require(Shared.Config.Conditions)
local Luck = require(Shared.Logic.Luck)
local Stats = require(Shared.Logic.Stats)

local function contexts(siteId: string, luck: number): { Types.CatchContext }
	local weather = Sites.byId[siteId].weather
	return {
		{ luck = luck, night = false, weather = nil },
		{ luck = luck, night = true, weather = nil },
		{ luck = luck, night = false, weather = weather },
		{ luck = luck, night = true, weather = weather },
		{ luck = luck, night = false, golden = true, weather = nil },
	}
end

return function(t: any)
	-- Chances sum to 1 at every spot, in every condition, at any luck.
	for _, spot in Sites.spots.list do
		for _, luck in { 0, 0.35, 1.5, 3, 99 } do
			for index, ctx in contexts(spot.site, luck) do
				local label = spot.id .. " ctx " .. index .. " luck " .. luck
				local odds = Luck.odds(spot.id, ctx)
				local tierSum, alienSum, listSum = 0, 0, 0
				for _, chance in odds.tiers do
					tierSum += chance
				end
				for _, chance in odds.aliens do
					alienSum += chance
				end
				for _, entry in odds.list do
					listSum += entry.chance
					t.ok(entry.chance > 0, label .. " lists only available aliens")
				end
				t.near(tierSum, 1, 1e-9, label .. " tiers sum")
				t.near(alienSum, 1, 1e-9, label .. " aliens sum")
				t.near(listSum, 1, 1e-9, label .. " list sum")
			end
		end
	end

	-- Exact shift of the tiers: weather gives the mythic at the ridge.
	local day: Types.CatchContext = { luck = 0, night = false, weather = "aurora" }
	local base = Luck.odds("lake_ridge", day)
	for _, rarity in Rarities.list do
		t.near(base.tiers[rarity.id], rarity.baseWeight / 100, 1e-9, "base chance " .. rarity.id)
	end
	local lucky = Luck.odds("lake_ridge", { luck = 1, night = false, weather = "aurora" })
	-- weights: 60, 37.5, 20, 8, 1.8, 0.2 = 127.5
	t.near(lucky.tiers.common, 60 / 127.5, 1e-9, "luck 1 common")
	t.near(lucky.tiers.uncommon, 37.5 / 127.5, 1e-9, "luck 1 uncommon")
	t.near(lucky.tiers.rare, 20 / 127.5, 1e-9, "luck 1 rare")
	t.near(lucky.tiers.mythic, 0.2 / 127.5, 1e-9, "luck 1 mythic")

	-- Cap.
	t.eq(Luck.total({ scanner = 5, treat = 1 }), Economy.luck.cap, "total is capped")
	t.eq(Luck.total({}), 0, "no sources, no luck")
	t.near(Luck.total({ scanner = 0.35, treat = 0.2, buddy = 0.1 }), 0.65, 1e-9, "sources add up")
	local atCap = Luck.odds("lake_ridge", { luck = 3, night = false, weather = "aurora" })
	local overCap = Luck.odds("lake_ridge", { luck = 50, night = false, weather = "aurora" })
	t.eq(atCap.tiers.mythic, overCap.tiers.mythic, "odds clamp luck to the cap")

	-- Sources from game state.
	local stats = Stats.of({ beamer = 0, scanner = 5, pack = 0, rocket = 0 }, "moon_cake")
	local sources = Luck.sources(stats, "aurora", true, 4)
	t.near(Luck.total(sources), 1.5 + 0.5 + 0.35 + 0.1 + 0.2, 1e-9, "all sources together")
	t.eq(Luck.total(Luck.sources(Stats.of({ beamer = 0, scanner = 0, pack = 0, rocket = 0 }, nil), nil, false, 0)), 0, "starter luck")

	-- A missing tier hands its share to the others in proportion.
	local noMythic = Luck.odds("lake_ridge", { luck = 0, night = false, weather = nil })
	t.eq(noMythic.tiers.mythic, 0, "no mythic without aurora")
	t.near(noMythic.tiers.common, 60 / 99.9, 1e-9, "mythic share redistributed")
	t.eq(noMythic.aliens.glaskrag, 0, "unavailable alien is listed with 0")
	t.eq(Luck.odds("lake_ridge", { luck = 0, night = true, weather = "bubble_rain" }).tiers.mythic, 0, "wrong weather does not count")
	t.ok(Luck.odds("dunes_ember", { luck = 0, night = true, weather = nil }).tiers.mythic > 0, "dunes mythic at night")
	t.eq(Luck.odds("dunes_ember", { luck = 0, night = false, weather = "bubble_rain" }).tiers.mythic, 0, "no dunes mythic by day")

	-- Every alien can be caught at each of its spots, and nowhere else.
	for _, alien in Aliens.list do
		for _, spot in Sites.spots.list do
			local reachable = false
			for _, ctx in contexts(spot.site, 0) do
				if (Luck.odds(spot.id, ctx).aliens[alien.id] or 0) > 0 then
					reachable = true
				end
			end
			local expected = table.find(alien.spots, spot.id) ~= nil
			t.eq(reachable, expected, alien.id .. " at " .. spot.id)
		end
	end
	t.eq(#Conditions.weather.list, 2, "two weather events")
end
