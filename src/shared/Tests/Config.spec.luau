--!strict
local Shared = script.Parent.Parent
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Economy = require(Shared.Config.Economy)
local Gear = require(Shared.Config.Gear)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local Net = require(Shared.Net)
local Stats = require(Shared.Logic.Stats)

local ERROR_CODES = {
	"full",
	"far",
	"noGround",
	"busy",
	"locked",
	"ship",
	"poor",
	"maxed",
	"none",
	"invalid",
	"rate",
	"loading",
	"early",
	"expired",
	"here",
	"flying",
	"closed",
	"claimed",
}
local PROFILE_REMOTES = { "Data.Request", "Guide.Reached", "Guide.Skip", "Gift.Claim", "Quest.Claim" }

local function contains(list: any, value: any): boolean
	return table.find(list, value) ~= nil
end

return function(t: any)
	-- list and byId agree, ids are unique, tables are frozen.
	local groups: { { name: string, config: any } } = {
		{ name = "Rarities", config = Rarities },
		{ name = "Aliens", config = Aliens },
		{ name = "Sites", config = Sites },
		{ name = "Spots", config = Sites.spots },
		{ name = "Planets", config = Sites.planets },
		{ name = "Gear", config = Gear },
		{ name = "Treats", config = Treats },
		{ name = "Weather", config = Conditions.weather },
		{ name = "Sizes", config = Economy.sizes },
		{ name = "Quests", config = Economy.quests },
	}
	for _, group in groups do
		local seen: { [string]: boolean } = {}
		t.ok(table.isfrozen(group.config) and table.isfrozen(group.config.list), group.name .. " is frozen")
		for _, def in group.config.list do
			t.ok(not seen[def.id], group.name .. " unique id " .. def.id)
			seen[def.id] = true
			t.eq(group.config.byId[def.id], def, group.name .. " byId " .. def.id)
			t.ok(table.isfrozen(def), group.name .. " entry frozen " .. def.id)
		end
	end

	-- Rarities.
	local weight = 0
	for index, rarity in Rarities.list do
		weight += rarity.baseWeight
		t.eq(rarity.order, index, "rarity order " .. rarity.id)
	end
	t.near(weight, 100, 1e-9, "base weights sum to 100")

	-- Aliens.
	t.eq(#Aliens.list, 62, "62 aliens")
	local names: { [string]: boolean } = {}
	local looks: { [string]: boolean } = {}
	local hardCount = 0
	for _, alien in Aliens.list do
		t.ok(not names[alien.name], "unique name " .. alien.name)
		names[alien.name] = true
		t.ok(Rarities.byId[alien.rarity] ~= nil, alien.id .. " rarity")
		t.ok(Sites.byId[alien.site] ~= nil, alien.id .. " site")
		t.ok(alien.valueFactor >= 0.8 and alien.valueFactor <= 1.4, alien.id .. " value factor")
		t.ok(#alien.blurb > 0, alien.id .. " blurb")
		for _, spotId in alien.spots do
			local spot = Sites.spots.byId[spotId]
			t.ok(spot ~= nil and spot.site == alien.site, alien.id .. " spot " .. spotId)
		end
		local look = alien.look
		t.ok(look.scale >= 1.5 and look.scale <= 4, alien.id .. " scale")
		for _, extra in look.extras do
			t.ok(contains(Economy.lookExtras, extra), alien.id .. " extra " .. extra)
		end
		local signature = look.body .. ":" .. table.concat(look.extras, ",")
		t.ok(not looks[signature], alien.id .. " looks different from all others")
		looks[signature] = true
		local hard = look.body == "shard" or look.eyes.style == "narrow" or contains(look.extras, "horns") or contains(look.extras, "spikes")
		t.eq(hard, not look.cute, alien.id .. " cute rule")
		t.eq(not look.cute, alien.rarity == "mythic", alien.id .. " only mythics are hard")
		if hard then
			hardCount += 1
		end
	end
	t.eq(hardCount, 3, "three hard aliens")

	-- Bubble Meadow has weighted pools: the weights name exactly the pool, and everyone has a home.
	local meadow = Sites.byId.pompom_meadow
	for _, spotId in meadow.spots do
		local spot = Sites.spots.byId[spotId]
		local count, commons = 0, 0
		for alienId, share in spot.weights :: { [string]: number } do
			count += 1
			t.ok(share > 0 and contains(spot.pool, alienId), spotId .. " weight of " .. alienId)
			commons += if Aliens.byId[alienId].rarity == "common" then share else 0
		end
		t.eq(count, #spot.pool, spotId .. " every species has a weight")
		t.near(commons, 1, 0.5, spotId .. " has commons")
		t.ok(contains(spot.pool, "solmellow"), spotId .. " legendary")
	end
	t.eq(#meadow.spots, 6, "six spots")
	for _, spotId in { "meadow_crown", "meadow_grotto" } do
		t.eq(Sites.spots.byId[spotId].hidden, true, spotId .. " is hidden")
	end

	-- Pool rule elsewhere: 2 common, then one each; legendary at both spots of a site.
	local mythicSpots = { dunes_ember = "razkorn", lake_ridge = "glaskrag" } :: { [string]: string }
	for _, spot in Sites.spots.list do
		if spot.weights then
			continue
		end
		local counts: { [string]: number } = { common = 0, uncommon = 0, rare = 0, epic = 0, legendary = 0, mythic = 0 }
		for _, alienId in spot.pool do
			counts[Aliens.byId[alienId].rarity] += 1
		end
		t.eq(counts.common, 2, spot.id .. " commons")
		t.eq(counts.uncommon, 1, spot.id .. " uncommon")
		t.eq(counts.rare, 1, spot.id .. " rare")
		t.eq(counts.epic, 1, spot.id .. " epic")
		t.eq(counts.legendary, 1, spot.id .. " legendary")
		t.eq(counts.mythic, if mythicSpots[spot.id] then 1 else 0, spot.id .. " mythic")
	end
	t.eq(Aliens.byId.razkorn.night, true, "razkorn only at night")
	t.ok(#Aliens.byId.razkorn.spots == 1 and Aliens.byId.razkorn.habitats == nil, "razkorn only in the cleft")
	t.eq(Aliens.byId.mirajoo.golden, true, "mirajoo only in golden light")
	t.ok(Aliens.byId.kaleidoo.spots[1] == "hollow_pale" and Aliens.byId.kaleidoo.habitats == nil, "kaleidoo only behind the bad air")
	t.eq(Aliens.byId.glaskrag.weatherOnly, true, "glaskrag only during aurora")

	-- Sites.
	for index, site in Sites.list do
		t.eq(site.rocketTier, index - 1, site.id .. " rocket tier")
		t.ok(Sites.lighting[site.lighting] ~= nil, site.id .. " lighting")
		t.ok(Conditions.weather.byId[site.weather] ~= nil, site.id .. " weather")
		t.eq(Conditions.weather.byId[site.weather].planet, site.planet, site.id .. " weather planet")
		t.ok(contains(Sites.planets.byId[site.planet].sites, site.id), site.id .. " is on its planet")
		t.ok(Economy.indexRewards.sites[site.id] ~= nil, site.id .. " reward")
		t.eq(#site.spots, if site.id == "glimmer_hollow" then 5 elseif site.habitats then 6 else 2, site.id .. " spots")
		local species, legendaries, nightEpics = 0, 0, 0
		for _, alien in Aliens.list do
			if alien.site == site.id and alien.rarity ~= "mythic" then
				species += 1
				if alien.rarity == "legendary" then
					legendaries += 1
					t.eq(#alien.spots, if alien.id == "mirajoo" then 5 elseif alien.id == "kaleidoo" then 1 else #site.spots, alien.id .. " lives at all spots") -- not in the cleft
				elseif alien.rarity == "epic" and alien.night then
					nightEpics += 1
				end
			end
		end
		t.ok(species == 10 and legendaries == 1 and nightEpics == 1, site.id .. " species mix")
		local rocket = Stats.tier("rocket", site.rocketTier)
		t.ok(rocket ~= nil and rocket.site == site.id, site.id .. " is unlocked by its rocket")
		for _, spotId in site.spots do
			t.eq(Sites.spots.byId[spotId].site, site.id, spotId .. " site")
			t.ok(Economy.indexRewards.spots[spotId] ~= nil, spotId .. " reward")
		end
	end
	t.ok(Sites.byId[Sites.startSite].open ~= false, "the start place is open")
	t.ok(Sites.byId[Sites.startSite] ~= nil and Sites.spots.byId[Sites.startSpot] ~= nil, "start place exists")

	-- Gear: prices rise, stats improve, table index = tier + 1.
	for _, line in Gear.list do
		t.eq(#line.tiers, line.maxTier + 1, line.id .. " tier count")
		t.eq(line.tiers[1].price, 0, line.id .. " starter is free")
		for index, tier in line.tiers do
			t.eq(tier.tier, index - 1, line.id .. " tier number")
			if index > 1 then
				t.ok(tier.price > line.tiers[index - 1].price, line.id .. " price rises at " .. tier.name)
			end
		end
	end
	local previous = Stats.of({ beamer = 0, scanner = 0, pack = 0, rocket = 0 }, nil)
	t.ok(previous.capacity == 15 and previous.power == 1 and previous.luck == 0, "starter stats")
	for level = 1, 5 do
		local stats = Stats.of({ beamer = level, scanner = level, pack = level, rocket = math.min(level, 3) }, nil)
		t.ok(stats.power > previous.power and stats.grace > previous.grace, "beamer " .. level)
		t.ok(stats.lamp == level and stats.beat < previous.beat, "aliens come sooner " .. level)
		local perk = (Stats.tier("beamer", level) :: any).perk
		t.ok(perk ~= nil and stats.perks[perk] and not previous.perks[perk], "every lamp can do something new " .. level)
		t.ok(Strings.get("perk." .. perk) ~= "perk." .. perk, "and the kiosk says what " .. level)
		t.ok(stats.luck > previous.luck, "scanner " .. level)
		t.ok(stats.capacity > previous.capacity, "pack " .. level)
		previous = stats
	end
	t.ok(Stats.nextTier({ beamer = 5, scanner = 0, pack = 0, rocket = 0 }, "beamer") == nil, "no tier after max")

	-- Economy.
	local sizeSum = 0
	for _, size in Economy.sizes.list do
		sizeSum += size.chance
	end
	t.near(sizeSum, 1, 1e-9, "size chances sum to 1")
	t.eq(#Economy.rocketMult, Gear.byId.rocket.maxTier + 1, "rocketMult covers every rocket")
	t.eq(#Economy.worldMult, Gear.byId.rocket.maxTier + 1, "worldMult covers every rocket")
	for _, gift in Economy.gift.list do
		t.ok(gift.treat == nil or Treats.byId[gift.treat] ~= nil, "gift treat exists")
	end

	-- Every text key used by data exists.
	local keys: { string } = {}
	for _, weather in Conditions.weather.list do
		table.insert(keys, weather.startKey)
		table.insert(keys, weather.endKey)
	end
	for _, quest in Economy.quests.list do
		table.insert(keys, quest.textKey)
	end
	for _, code in ERROR_CODES do
		table.insert(keys, "error." .. code)
	end
	for _, rarityId in Economy.announceRarities do
		table.insert(keys, "announce." .. rarityId)
	end
	for _, source in { "scanner", "treat", "weather", "buddy", "index", "hidden", "trace", "fresh" } do
		table.insert(keys, "luck." .. source)
	end
	for _, setting in { "tapToggle", "autoCatch", "leftHanded" } do
		table.insert(keys, "settings." .. setting)
	end
	for step = 1, 6 do
		table.insert(keys, "guide." .. step)
	end
	for _, key in keys do
		t.ok(Strings.texts[key] ~= nil, "text exists: " .. key)
	end
	for key, text in Strings.texts do
		if string.sub(key, 1, 6) == "guide." then
			local words = 0
			for _ in string.gmatch(text, "%S+") do
				words += 1
			end
			t.ok(words <= 8, "at most 8 words: " .. key)
		end
	end

	-- Remotes.
	local remoteNames: { [string]: boolean } = {}
	for _, remote in Net.list do
		t.ok(not remoteNames[remote.name], "unique remote " .. remote.name)
		remoteNames[remote.name] = true
		t.eq(remote.rate ~= nil, remote.direction == "C2S", remote.name .. " rate limit only for client calls")
		if remote.kind == "function" then
			t.eq(remote.direction, "C2S", remote.name .. " functions go to the server")
		end
	end
	for _, name in PROFILE_REMOTES do
		t.ok(Net.byName[name] ~= nil and Net.byName[name].direction == "C2S", "remote exists: " .. name)
	end
	t.eq(Net.byName["Catch.Quick"].args[1].name, "token", "quick catch finishes an open catch")
	t.ok(#Economy.quests.list >= Economy.quests.perDay, "enough quests for one day")
	t.eq(Net.byName["Catch.Finish"].args[2].maxLength, Economy.catch.maxInputs, "input limit matches")
	t.eq(Net.byName["Inv.Sell"].args[1].maxLength, Stats.of({ beamer = 0, scanner = 0, pack = 5, rocket = 0 }, nil).capacity, "sell limit matches")
end
