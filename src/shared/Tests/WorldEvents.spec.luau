--!strict
-- Needs the snippets for Sites, Luck, Types and Defaults from docs/integration/world-events.md (last block).
local Shared = script.Parent.Parent
local Types = require(Shared.Types)
local Aliens = require(Shared.Config.Aliens)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local WorldEvents = require(Shared.Config.WorldEvents)
local Defaults = require(Shared.Logic.Defaults)
local Luck = require(Shared.Logic.Luck)
local Roll = require(Shared.Logic.Roll)
local Sighting = require(Shared.Logic.Sighting)

local function contexts(siteId: string): { Types.CatchContext }
	local weather = Sites.byId[siteId].weather
	local list: { Types.CatchContext } = {}
	for _, luck in { 0, 0.35, 3 } do
		table.insert(list, { luck = luck, night = false, weather = nil })
		table.insert(list, { luck = luck, night = true, weather = nil })
		table.insert(list, { luck = luck, night = true, weather = weather })
	end
	return list
end

local function sums(odds: Types.OddsTable): (number, number, number)
	local tiers, aliens, list = 0, 0, 0
	for _, chance in odds.tiers do
		tiers += chance
	end
	for _, chance in odds.aliens do
		aliens += chance
	end
	for _, entry in odds.list do
		list += entry.chance
	end
	return tiers, aliens, list
end

return function(t: any)
	-- Config.
	t.ok(table.isfrozen(WorldEvents) and table.isfrozen(WorldEvents.sighting.tierWeights), "config is frozen")
	for tier, weight in WorldEvents.sighting.tierWeights do
		t.ok(weight > 0 and Rarities.byId[tier].order >= Rarities.byId.rare.order, "tier is rare or better: " .. tier)
		local chance = WorldEvents.sighting.featuredChance[tier]
		t.ok(chance ~= nil and chance > 0 and chance <= 1, "featured chance of " .. tier)
	end
	t.eq(WorldEvents.sighting.tierWeights.mythic, nil, "mythics never show up as a sighting")
	t.ok(
		WorldEvents.meteor.period / #Sites.list > WorldEvents.meteor.warning + WorldEvents.meteor.duration,
		"showers of two sites never overlap"
	)
	for _, site in Sites.list do
		t.ok(Sighting.discoveryReward(site.id) > 0, site.id .. " discovery reward")
		t.eq(Sighting.siteOf(Sighting.spotId(site.id)), site.id, site.id .. " spot id and back")
	end
	for _, spot in Sites.spots.list do
		t.eq(Sighting.siteOf(spot.id), nil, spot.id .. " is no sighting spot")
	end

	-- Boosted odds, checked on every normal spot with every alien of its pool.
	for _, spot in Sites.spots.list do
		for index, ctx in contexts(spot.site) do
			local base = Luck.odds(spot.id, ctx)
			for _, alienId in spot.pool do
				local alien = Aliens.byId[alienId]
				local wanted = WorldEvents.sighting.featuredChance[alien.rarity]
				local label = spot.id .. " ctx " .. index .. " " .. alienId
				local odds = Sighting.boost(base, alienId)
				if wanted == nil then
					t.eq(odds, base, label .. " tier without boost keeps the table")
					continue
				end
				local tiers, aliens, list = sums(odds)
				t.near(tiers, 1, 1e-9, label .. " tiers sum")
				t.near(aliens, 1, 1e-9, label .. " aliens sum")
				t.near(list, 1, 1e-9, label .. " list sum")
				t.near(odds.aliens[alienId], math.max(wanted, base.aliens[alienId]), 1e-9, label .. " featured chance")
				local order, seen = 0, 0
				for _, entry in odds.list do
					t.ok(Rarities.byId[entry.rarity].order >= order, label .. " list is sorted")
					order = Rarities.byId[entry.rarity].order
					t.near(entry.chance, odds.aliens[entry.alien], 1e-12, label .. " list and map agree")
					if entry.alien == alienId then
						seen += 1
					else
						t.ok(base.aliens[entry.alien] > 0, label .. " others are available")
					end
				end
				t.eq(seen, 1, label .. " featured alien is listed once")
			end
		end
	end

	-- The others keep their proportions, and the input stays as it was. Written without species names,
	-- so moving aliens to other spots does not break it.
	local ctx: Types.CatchContext = { luck = 0, night = false, weather = nil }
	local startSpot = Sites.spots.byId[Sites.startSpot]
	local base = Luck.odds(startSpot.id, ctx)
	local before = table.clone(base.aliens)
	for _, entry in base.list do
		if WorldEvents.sighting.featuredChance[entry.rarity] ~= nil then
			local odds = Sighting.boost(base, entry.alien)
			local scale: number? = nil
			for _, other in base.list do
				if other.alien ~= entry.alien then
					local ratio = odds.aliens[other.alien] / other.chance
					t.near(ratio, scale or ratio, 1e-9, "same share for " .. other.alien)
					scale = scale or ratio
				end
			end
		end
	end
	for alienId, chance in before do
		t.eq(base.aliens[alienId], chance, "input table is not changed: " .. alienId)
	end
	t.eq(Sighting.boost(base, "nobody"), base, "unknown alien changes nothing")

	-- Day broke while a night alien still stands there.
	for _, alien in Aliens.list do
		local chance = WorldEvents.sighting.featuredChance[alien.rarity]
		if alien.night and chance ~= nil then
			local byDay = Luck.odds(alien.spots[1], ctx)
			t.eq(byDay.aliens[alien.id], 0, alien.id .. " sleeps by day")
			t.near(Sighting.boost(byDay, alien.id).aliens[alien.id], chance, 1e-9, alien.id .. " stays catchable")
		end
	end

	-- Only available species of the site are chosen, tiers follow their weights.
	local rng = Random.new(20261231)
	for _, site in Sites.list do
		for _, siteCtx in contexts(site.id) do
			for _ = 1, 200 do
				local alien = Sighting.pick(rng, site.id, siteCtx)
				t.ok(
					alien ~= nil
						and alien.site == site.id
						and Luck.isAvailable(alien, siteCtx)
						and (WorldEvents.sighting.tierWeights[alien.rarity] or 0) > 0,
					site.id .. " picks an available species"
				)
			end
		end
	end
	t.eq(Sighting.pick(rng, "nowhere", ctx), nil, "unknown site picks nothing")
	local draws, counts = 40000, {} :: { [string]: number }
	for _ = 1, draws do
		local alien = Sighting.pick(rng, "pompom_meadow", ctx) :: Types.AlienDef
		counts[alien.rarity] = (counts[alien.rarity] or 0) + 1
	end
	local total = 0
	for _, weight in WorldEvents.sighting.tierWeights do
		total += weight
	end
	for tier, weight in WorldEvents.sighting.tierWeights do
		t.near((counts[tier] or 0) / draws, weight / total, 0.015, "share of tier " .. tier)
	end

	-- Timers.
	for _ = 1, 200 do
		local first, later = Sighting.nextDelay(rng, true), Sighting.nextDelay(rng, false)
		t.ok(first >= WorldEvents.sighting.firstMin and first <= WorldEvents.sighting.firstMax, "first delay in range")
		t.ok(later >= WorldEvents.sighting.intervalMin and later <= WorldEvents.sighting.intervalMax, "delay in range")
	end
	t.eq(Sighting.countdown(10, 1, true), 9, "time passes with players")
	t.eq(Sighting.countdown(10, 1, false), 10, "time stands still without players")
	t.eq(Sighting.countdown(0.5, 1, true), 0, "never below 0")
	t.eq(Sighting.timeLeft(100, 90), 10, "time left")
	t.eq(Sighting.timeLeft(100, 110), 0, "time is over")

	-- Meteor clock: one shower per period and site, warning first.
	local meteor = WorldEvents.meteor
	local gap = meteor.period / #Sites.list
	for index = 1, #Sites.list do
		local start = 1000 * meteor.period + (index - 1) * gap
		local warning = Sighting.meteorClock(start + 1, index)
		t.eq(warning.phase, "warning", "warning of site " .. index)
		t.near(warning.startsAt, start + meteor.warning, 1e-6, "first impact of site " .. index)
		local falling = Sighting.meteorClock(start + meteor.warning + 1, index)
		t.eq(falling.phase, "falling", "falling at site " .. index)
		t.eq(falling.cycle, warning.cycle, "same shower at site " .. index)
		local over = Sighting.meteorClock(start + meteor.warning + meteor.duration + 1, index)
		t.eq(over.phase, "idle", "over at site " .. index)
		local again = Sighting.meteorClock(start + meteor.period + 1, index)
		t.eq(again.cycle, warning.cycle + 1, "next shower of site " .. index)
		t.eq(Sighting.meteorClock(start + 1, index % #Sites.list + 1).phase, "idle", "other site is quiet " .. index)
	end
	for _ = 1, 50 do
		local drops = Sighting.meteorDrops(rng)
		t.eq(#drops, meteor.impacts, "number of impacts")
		local last = 0
		for _, drop in drops do
			t.ok(drop.delay >= last and drop.delay <= meteor.duration, "impacts in rising order")
			t.ok(drop.shards >= meteor.shardsMin and drop.shards <= meteor.shardsMax, "shards per impact")
			last = drop.delay
		end
	end
	t.eq(Sighting.meteorDust(4, 0), 4 * meteor.dustPerShard, "dust of one impact")

	-- Discovery pays once.
	local stamps: { [string]: boolean } = {}
	t.eq(Sighting.discover(stamps, "a"), true, "first visit")
	t.eq(Sighting.discover(stamps, "a"), false, "second visit")
	t.eq(Sighting.discover(stamps, "b"), true, "another spot")
	t.ok(stamps.a and stamps.b, "stamps are set")

	-- Snippets for existing files (docs/integration/world-events.md). Red until they are applied.
	for _, site in Sites.list do
		local spotId = Sighting.spotId(site.id)
		local spot = Sites.spots.byId[spotId]
		t.ok(spot ~= nil and spot.site == site.id, "Sites snippet: " .. spotId)
		if spot ~= nil then
			for _, alienId in spot.pool do
				t.ok(Aliens.byId[alienId].rarity ~= "mythic", spotId .. " has no mythic")
			end
			local day: Types.CatchContext = { luck = 0, night = false, weather = nil }
			local featured = Sighting.pick(rng, site.id, day) :: Types.AlienDef
			local boosted = Sighting.boost(Luck.odds(spotId, day), featured.id)
			local hits = 0
			for _ = 1, 5000 do
				if Roll.withOdds(rng, boosted, day) == featured.id then
					hits += 1
				end
			end
			t.near(hits / 5000, boosted.aliens[featured.id], 0.05, spotId .. " draws follow the boosted table")
		end
	end
	t.near(Luck.total({ hidden = WorldEvents.hidden.luck } :: any), WorldEvents.hidden.luck, 1e-9, "Luck snippet: hidden source")
	t.eq(type((Defaults.profile() :: any).stamps), "table", "Defaults snippet: stamps")
end
