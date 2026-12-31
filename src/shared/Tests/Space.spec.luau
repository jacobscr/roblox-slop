--!strict
-- Starsea: species, zones, reach, tides, shoals, races, comet and whale. The last block checks that the snippets from
-- docs/integration/space-data.md are built in; it stays red until then.
local Shared = script.Parent.Parent
local Types = require(Shared.Types)
local AlienBuilder = require(Shared.AlienBuilder)
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Economy = require(Shared.Config.Economy)
local Gear = require(Shared.Config.Gear)
local Rarities = require(Shared.Config.Rarities)
local Residents = require(Shared.Config.Residents)
local Shards = require(Shared.Config.Shards)
local Sites = require(Shared.Config.Sites)
local SpaceAliens = require(Shared.Config.SpaceAliens)
local SpaceZones = require(Shared.Config.SpaceZones)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local WorldEvents = require(Shared.Config.WorldEvents)
local Index = require(Shared.Logic.Index)
local Luck = require(Shared.Logic.Luck)

local MAX_PARTS = 28
local NOW = 1798700400 -- a whole slot of 600 s, so tide tests can count from it

-- What Luck.odds returns for a zone without luck; independent of Sites, so it works before the integration.
local function plainOdds(spotId: string, withMythic: boolean): Types.OddsTable
	local shares = SpaceZones.weights[spotId]
	local tiers: { [string]: number } = {}
	local aliens: { [string]: number } = {}
	local list: { Types.OddsEntry } = {}
	local total = 0
	for _, rarity in Rarities.list do
		tiers[rarity.id] = 0
	end
	for alienId in shares do
		local rarity = SpaceAliens.byId[alienId].rarity
		if rarity ~= "mythic" or withMythic then
			tiers[rarity] = Rarities.byId[rarity].baseWeight
		end
	end
	for _, weight in tiers do
		total += weight
	end
	for tier, weight in tiers do
		tiers[tier] = weight / total
	end
	for _, alien in SpaceAliens.list do
		local share = shares[alien.id]
		if share then
			local chance = tiers[alien.rarity] * share
			aliens[alien.id] = chance
			if chance > 0 then
				table.insert(list, { alien = alien.id, rarity = alien.rarity, chance = chance })
			end
		end
	end
	return { spot = spotId, luck = 0, tiers = tiers, aliens = aliens, list = list }
end

local function sumOf(map: { [string]: number }): number
	local sum = 0
	for _, value in map do
		sum += value
	end
	return sum
end

local function wordCount(text: string): number
	local count = 0
	for _ in string.gmatch(text, "%S+") do
		count += 1
	end
	return count
end

return function(t: any)
	local rocketMax = Gear.byId.rocket.maxTier

	-- Species ------------------------------------------------------------------
	local names: { [string]: boolean } = {}
	local looks: { [string]: boolean } = {}
	for _, alien in Aliens.list do
		if alien.site ~= "starsea" then -- they are in this list after the integration
			names[alien.name] = true
			looks[alien.look.body .. ":" .. table.concat(alien.look.extras, ",")] = true
		end
	end
	local perRarity: { [string]: number } = {}
	for _, alien in SpaceAliens.list do
		local look = alien.look
		t.eq(alien.site, "starsea", alien.id .. " site")
		t.ok(not names[alien.name], alien.id .. " unique name")
		names[alien.name] = true
		local signature = look.body .. ":" .. table.concat(look.extras, ",")
		t.ok(not looks[signature], alien.id .. " looks different from all others")
		looks[signature] = true
		perRarity[alien.rarity] = (perRarity[alien.rarity] or 0) + 1
		t.ok(alien.valueFactor >= 0.8 and alien.valueFactor <= 1.4, alien.id .. " value factor")
		t.ok(#alien.blurb > 0 and #alien.blurb <= 50, alien.id .. " blurb")
		t.ok(look.scale >= 1.5 and look.scale <= 4, alien.id .. " scale")
		t.ok(look.motion == "float" or look.motion == "hover", alien.id .. " does not walk in space")
		t.eq(look.cute, alien.rarity ~= "mythic", alien.id .. " is cute unless mythic")
		t.eq(look.body == "shard" or look.eyes.style == "narrow", not look.cute, alien.id .. " only the mythic is hard")
		t.ok(table.find(look.extras, "horns") == nil and table.find(look.extras, "spikes") == nil, alien.id .. " is not scary")
		for _, extra in look.extras do
			t.ok(table.find(Economy.lookExtras, extra) ~= nil, alien.id .. " extra " .. extra)
		end
		local tide = SpaceAliens.tides[alien.id]
		t.eq(tide ~= nil, alien.rarity ~= "mythic", alien.id .. " has a favourite tide")
		t.ok(tide == nil or SpaceZones.tides.byId[tide] ~= nil, alien.id .. " tide exists")
		for _, spotId in alien.spots do
			t.ok(SpaceZones.byId[spotId] ~= nil, alien.id .. " zone " .. spotId)
		end

		local model = AlienBuilder.build(look, {})
		local parts = 0
		for _, item in model:GetDescendants() do
			parts += if item:IsA("BasePart") then 1 else 0
		end
		t.ok(parts <= MAX_PARTS, `{alien.id} has {parts} parts`)
		model:Destroy()
	end
	t.eq(#SpaceAliens.list, 20, "20 space species")
	local wanted = { common = 6, uncommon = 4, rare = 4, epic = 3, legendary = 2, mythic = 1 } :: { [string]: number }
	for tier, count in wanted do
		t.eq(perRarity[tier], count, "number of " .. tier)
	end
	for _, tide in SpaceZones.tides.list do
		local friends = 0
		for _, id in SpaceAliens.tides do
			friends += if id == tide.id then 1 else 0
		end
		t.ok(friends >= 4, tide.id .. " has friends")
	end

	-- Pools and weights ----------------------------------------------------------
	t.eq(#SpaceZones.list, 9, "nine named zones")
	t.eq(#SpaceZones.spots.list, 10, "ten pools")
	for _, spot in SpaceZones.spots.list do
		local shares = spot.weights :: { [string]: number }
		local perTier: { [string]: number } = {}
		local count = 0
		for alienId, share in shares do
			count += 1
			t.ok(share > 0 and table.find(spot.pool, alienId) ~= nil, spot.id .. " weight of " .. alienId)
			local rarity = SpaceAliens.byId[alienId].rarity
			perTier[rarity] = (perTier[rarity] or 0) + share
		end
		t.eq(count, #spot.pool, spot.id .. " every species has a weight")
		for _, rarity in Rarities.list do
			local expected = if rarity.id == "mythic" and spot.id ~= "space_deep" then 0 else 1
			t.near(perTier[rarity.id] or 0, expected, 1e-9, `{spot.id} shares of {rarity.id}`)
		end
		-- With the mythic awake the global odds come out exactly.
		local odds = plainOdds(spot.id, true)
		t.near(sumOf(odds.aliens), 1, 1e-9, spot.id .. " sums to 1")
		if spot.id == "space_deep" then
			for _, rarity in Rarities.list do
				t.near(odds.tiers[rarity.id], rarity.baseWeight / 100, 1e-9, "global odds of " .. rarity.id)
			end
		else
			t.near(odds.tiers.common, 60 / 99.9, 1e-9, spot.id .. " mythic share handed on")
		end
	end

	-- Tide: shifts only inside a tier. Shoal: doubles its species.
	for _, spot in SpaceZones.spots.list do
		local base = plainOdds(spot.id, spot.id == "space_deep")
		for _, tide in SpaceZones.tides.list do
			local odds = SpaceZones.withTide(base, tide.id)
			t.near(sumOf(odds.aliens), 1, 1e-9, spot.id .. " sums to 1 in " .. tide.id)
			local tiers: { [string]: number } = {}
			for _, entry in odds.list do
				tiers[entry.rarity] = (tiers[entry.rarity] or 0) + entry.chance
			end
			for tier, chance in tiers do
				t.near(chance, base.tiers[tier], 1e-9, `{spot.id} {tier} unchanged in {tide.id}`)
			end
		end
		t.eq(SpaceZones.withTide(base, nil), base, spot.id .. " without tide")
		for _, entry in base.list do
			local odds = SpaceZones.withShoal(base, entry.alien)
			t.near(sumOf(odds.aliens), 1, 1e-9, `{spot.id} sums to 1 in a shoal of {entry.alien}`)
			t.near(sumOf(odds.tiers), 1, 1e-9, `{spot.id} tiers sum to 1 in a shoal of {entry.alien}`)
			t.near(odds.aliens[entry.alien], math.max(entry.chance, math.min(0.8, entry.chance * 2)), 1e-9, entry.alien .. " is featured")
		end
		t.eq(SpaceZones.withShoal(base, "nobody"), base, "unknown species changes nothing")
	end
	local breeze = SpaceZones.withTide(plainOdds("space_orbit_pompom", false), "solar_wind")
	-- twinkip 0.6 x 3 against moofin 0.4
	t.near(breeze.aliens.twinkip / breeze.aliens.moofin, 4.5, 1e-9, "a favourite counts three times")

	-- Zones and reach ---------------------------------------------------------------
	t.eq(#SpaceZones.rockets, rocketMax + 1, "flight numbers for every rocket")
	for index = 2, #SpaceZones.rockets do
		local before, after = SpaceZones.rockets[index - 1], SpaceZones.rockets[index]
		t.ok(after.cruise > before.cruise and after.boost > before.boost and after.range > before.range, "rocket " .. index - 1 .. " is better")
	end
	local pompom = SpaceZones.planets.pompom
	local reachable: { [number]: number } = {}
	for index, zone in SpaceZones.list do
		t.ok(zone.center.Magnitude + zone.radius <= SpaceZones.radius, zone.id .. " is inside the Starsea")
		t.ok(zone.minRocket >= 0 and zone.minRocket <= rocketMax, zone.id .. " rocket exists")
		t.ok(zone.inner < zone.radius / 1.5, zone.id .. " has room to fly")
		t.ok((zone.center - pompom).Magnitude + zone.radius <= SpaceZones.rockets[zone.minRocket + 1].range, zone.id .. " is fully in range")
		t.ok(index == 1 or zone.minRocket >= SpaceZones.list[index - 1].minRocket, zone.id .. " gates rise in the order of the book")
		reachable[zone.minRocket] = (reachable[zone.minRocket] or 0) + 1
		for other = index + 1, #SpaceZones.list do
			local neighbour = SpaceZones.list[other]
			local gap = (zone.center - neighbour.center).Magnitude - zone.radius - neighbour.radius
			t.ok(gap >= 0, `{zone.id} does not touch {neighbour.id} ({gap})`)
		end
		local place = zone.center + Vector3.new(0, 0, (zone.inner + zone.radius) / 2)
		t.eq(SpaceZones.zoneAt(place), zone, zone.id .. " is found")
		t.eq(SpaceZones.rocketFor(place), zone.minRocket, zone.id .. " needs its rocket")
		t.eq(SpaceZones.catchZone(place, zone.minRocket), zone, zone.id .. " can be fished with it")
		if zone.minRocket > 0 then
			local found, problem = SpaceZones.catchZone(place, zone.minRocket - 1)
			t.ok(found == nil and problem == "locked", zone.id .. " is locked before")
		end
	end
	for level = 0, rocketMax do
		t.ok((reachable[level] or 0) >= 2, "two new zones with rocket " .. level)
	end
	t.eq(SpaceZones.zoneAt(pompom), nil, "nobody flies inside a planet")
	t.eq(SpaceZones.zoneAt(Vector3.new(0, SpaceZones.radius + 1, 0)), nil, "outside the Starsea")
	t.eq(SpaceZones.zoneAt(Vector3.new(-900, 0, 1200)), SpaceZones.open, "open space between the zones")
	local far = Vector3.new(120, -340, 77)
	t.ok((SpaceZones.toRelative(SpaceZones.toWorld(far)) - far).Magnitude < 1e-3, "world and back")

	-- Landing gates: same rocket as the site, outside the globe, reachable.
	t.eq(#SpaceZones.gates.list, 4, "four gates")
	for _, gate in SpaceZones.gates.list do
		local land = Sites.byId[gate.siteId]
		t.ok(land ~= nil and land.rocketTier == gate.minRocket and land.planet == gate.planet, gate.siteId .. " gate fits its site")
		local middle = (SpaceZones.planets :: { [string]: Vector3 })[gate.planet]
		t.ok((gate.position - middle).Magnitude > SpaceZones.globeRadius + gate.radius, gate.siteId .. " gate floats free")
		t.ok(SpaceZones.inRange(gate.position, gate.minRocket), gate.siteId .. " gate is in range")
		local around = SpaceZones.zoneAt(gate.position)
		t.ok(around ~= nil and around.minRocket <= gate.minRocket, gate.siteId .. " gate is not behind a locked zone")
	end
	-- Nobody flies longer than a minute from one gate to the next zone of the own rocket.
	local start = SpaceZones.gates.bySite.pompom_meadow.position
	for _, zone in SpaceZones.list do
		local seconds = SpaceZones.flightTime(start, zone.center, zone.minRocket)
		t.ok(seconds <= 60, `{zone.id} is {seconds} s away`)
	end
	for _, zone in SpaceZones.list do
		local buoy = SpaceZones.buoyPosition(zone.id)
		if zone.id == SpaceZones.station.zone then
			t.eq(buoy, nil, "the station needs no buoy")
		else
			t.ok(buoy ~= nil and SpaceZones.zoneAt(buoy) == zone, zone.id .. " has its buoy inside")
		end
	end

	-- Tides ------------------------------------------------------------------------------
	local times = SpaceZones.tides.times
	t.eq(times.interval, Conditions.weatherInterval, "tides follow the beat of the weather")
	t.ok(times.offset >= Conditions.weatherDuration, "never at the same time as weather on a planet")
	t.ok(times.offset + times.duration <= times.interval, "a tide fits into its slot")
	local seen: { [string]: number } = {}
	for second = 0, times.interval * #SpaceZones.tides.list - 1 do
		local state = SpaceZones.tideAt(NOW + second)
		local again = SpaceZones.tideAt(NOW + second)
		if state.active ~= again.active or state.left ~= again.left or state.next ~= again.next or state.nextIn ~= again.nextIn then
			t.ok(false, "tideAt always answers the same")
		end
		if state.active then
			seen[state.active] = (seen[state.active] or 0) + 1
		end
		if second % 60 == 7 then
			local later = SpaceZones.tideAt(NOW + second + state.nextIn + 0.01)
			t.eq(later.active, state.next, "the announced tide comes at " .. second)
			if state.active then
				t.eq(SpaceZones.tideAt(NOW + second + state.left + 0.01).active, nil, "the tide ends as shown at " .. second)
			end
		end
	end
	for _, tide in SpaceZones.tides.list do
		t.eq(seen[tide.id], times.duration, tide.id .. " runs once per round")
	end

	-- Shoals -----------------------------------------------------------------------------------
	local rules = SpaceZones.shoals
	t.eq(#rules.lanes, rocketMax + 1, "one lane per rocket")
	for lane, zones in rules.lanes do
		for _, zoneId in zones do
			t.eq(SpaceZones.byId[zoneId].minRocket, lane - 1, zoneId .. " is in the lane of its rocket")
		end
	end
	local missing = 0
	for step = 0, 400 do
		local now = NOW + step * 37
		local shoals = SpaceZones.shoalsAt(now)
		if SpaceZones.shoalOf(1, now) == nil then
			missing += 1
		end
		for index, shoal in shoals do
			local zone = SpaceZones.byId[shoal.zone]
			local again = SpaceZones.shoalsAt(now)[index]
			local distance = (shoal.position - zone.center).Magnitude
			local label = `shoal {shoal.key}`
			t.ok(again.key == shoal.key and again.position == shoal.position and again.alien == shoal.alien, label .. " is the same on every server")
			t.ok(distance >= zone.inner and distance <= zone.radius, label .. " stays in its zone")
			t.ok(shoal.left > 0 and shoal.left <= rules.life, label .. " time left")
			t.ok(SpaceZones.weights[shoal.zone][shoal.alien] ~= nil, label .. " species lives there")
			local near = SpaceZones.shoalNear(shoal.position, now, zone.minRocket)
			t.ok(near ~= nil and near.key == shoal.key, label .. " is found from inside")
			if shoal.left > 2 then
				local moved = SpaceZones.shoalOf(shoal.lane, now + 1)
				t.ok(moved ~= nil and (moved.position - shoal.position).Magnitude < 3, label .. " drifts slowly")
			end
		end
	end
	t.near(missing / 401, 1 - rules.life / rules.period, 0.06, "a starter shoal is there most of the time")

	-- Luck sources of a zone never stack, and everything together stays below the cap.
	local hiddenLuck = WorldEvents.hidden.luck
	t.eq(SpaceZones.spotLuck("space_open", false, false, hiddenLuck), 0, "plain space")
	t.eq(SpaceZones.spotLuck("space_lost_moon", true, true, hiddenLuck), 0.25, "bonuses do not add up")
	local bestTreat, bestTide = 0, 0
	for _, treat in Treats.list do
		bestTreat = math.max(bestTreat, treat.luck)
	end
	for _, tide in SpaceZones.tides.list do
		bestTide = math.max(bestTide, tide.luck)
	end
	local scanner = Gear.byId.scanner.tiers[Gear.byId.scanner.maxTier + 1].luck or 0
	local sum = scanner + bestTreat + bestTide + Economy.luck.buddy + 5 * Economy.luck.perCompletedSite + 0.25
	t.ok(sum <= Economy.luck.cap, "all luck together: " .. sum)

	-- Races, comet, whale -----------------------------------------------------------------------
	for _, race in SpaceZones.races.list do
		local zone = SpaceZones.byId[race.zone]
		t.eq(race.minRocket, zone.minRocket, race.id .. " rocket")
		local rings = SpaceZones.raceRings(race)
		t.eq(#rings, race.rings, race.id .. " rings")
		for index, ring in rings do
			t.eq(SpaceZones.zoneAt(ring), zone, `{race.id} ring {index} is in its zone`)
			t.ok(index == 1 or (ring - rings[index - 1]).Magnitude > race.ringRadius * 2, `{race.id} ring {index} stands free`)
		end
		for level = race.minRocket, rocketMax do
			local limits = SpaceZones.raceTimes(race, level)
			t.ok(limits.gold < limits.silver and limits.silver < limits.bronze, race.id .. " medals")
			t.ok(limits.gold >= 5 and limits.gold <= 75, `{race.id} gold {limits.gold} s with rocket {level}`)
		end
	end

	local cometSlot = 0
	while SpaceZones.tideAt(NOW + cometSlot * times.interval + times.offset).active ~= "comet_pass" do
		cometSlot += 1
	end
	local passStart = NOW + cometSlot * times.interval + times.offset
	t.eq(SpaceZones.cometAt(passStart - 1), nil, "no comet before the pass")
	local forStarters = 0
	for second = 0, times.duration - 2 do
		local position = SpaceZones.cometAt(passStart + second)
		local nextPosition = SpaceZones.cometAt(passStart + second + 1)
		if position == nil or nextPosition == nil then
			t.ok(false, "comet missing at " .. second)
			break
		end
		t.ok((nextPosition - position).Magnitude < SpaceZones.rockets[1].cruise * 0.6, "every rocket can follow at " .. second)
		t.ok(SpaceZones.zoneAt(position) ~= nil, "the comet flies through free space at " .. second)
		forStarters += if SpaceZones.rocketFor(position) == 0 then 1 else 0
	end
	t.ok(forStarters >= 45, `starters can follow for {forStarters} s`)

	local whaleForStarters = 0
	local period = SpaceZones.whale.period
	for step = 0, period - 1, 5 do
		local position = SpaceZones.whaleAt(NOW + step)
		t.ok(SpaceZones.zoneAt(position) ~= nil, "Luma swims through free space at " .. step)
		t.ok((SpaceZones.whaleAt(NOW + step + 1) - position).Magnitude < 20, "Luma is slow at " .. step)
		whaleForStarters += if SpaceZones.rocketFor(position) == 0 then 5 else 0
	end
	t.ok(whaleForStarters >= 240, `starters meet Luma for {whaleForStarters} s per round`)

	-- Shards, capsules, photos, wormholes ---------------------------------------------------------
	for zoneId in SpaceZones.shards.fields do
		for index, item in SpaceZones.shardFrames(zoneId) do
			t.ok(Shards.numbers.kinds.byId[item.kind] ~= nil, zoneId .. " shard kind")
			local zone = SpaceZones.zoneAt(item.frame.Position)
			t.ok(zone ~= nil and zone.id == zoneId, `{zoneId} shard point {index} is inside`)
		end
	end
	local districts: { string } = {}
	local open: { [string]: boolean } = {}
	for _, point in SpaceZones.capsulePoints do
		table.insert(districts, point.district)
		t.ok(SpaceZones.zoneAt(point.position) ~= nil, "capsule place is free")
		if point.district == "pompom" or point.district == "harbour" then
			t.eq(SpaceZones.rocketFor(point.position), 0, point.district .. " capsule for starters")
		end
	end
	for _, index in Shards.pickCapsules(districts, Shards.daySeed("starsea", 20818), Shards.numbers.capsulesPerDay) do
		open[districts[index]] = true
	end
	t.ok(open.pompom and open.harbour and open.near and open.middle and open.far, "one capsule per district")
	for _, photo in SpaceZones.photos.list do
		t.eq(SpaceZones.rocketFor(photo.position), photo.minRocket, photo.id .. " rocket")
	end
	for _, worm in SpaceZones.wormholes do
		t.ok(SpaceZones.zoneAt(worm.a) ~= nil and SpaceZones.zoneAt(worm.b) ~= nil, worm.id .. " ends are free")
		t.ok(SpaceZones.rocketFor(worm.a) <= worm.minRocket and SpaceZones.rocketFor(worm.b) <= worm.minRocket, worm.id .. " can be reached")
		t.ok(SpaceZones.flightTime(worm.a, worm.b, worm.minRocket) >= 8, worm.id .. " is worth it")
	end

	-- Residents: format rules of LivingWorld.spec.
	for _, def in SpaceZones.residents do
		t.ok((def.robot == nil) ~= (def.alien == nil), def.id .. " is either a robot or an alien")
		local texts = table.clone(def.lines)
		table.insert(texts, def.hint)
		table.insert(texts, def.quest.ask)
		table.insert(texts, def.quest.thanks)
		for _, text in texts do
			t.ok(wordCount(text) <= 12, "short enough: " .. text)
		end
		t.ok(not def.quest.daily or (def.quest.stardust >= 60 and def.quest.stardust <= 80), def.id .. " reward")
		t.ok(def.quest.species == nil or SpaceAliens.byId[def.quest.species] ~= nil, def.id .. " species")
		t.ok(def.quest.spot == nil or SpaceZones.byId[def.quest.spot] ~= nil, def.id .. " zone")
	end
	for _, spot in SpaceZones.spots.list do
		t.ok(SpaceZones.rewards.spots[spot.id] ~= nil, spot.id .. " book reward")
	end

	-- After the integration ---------------------------------------------------------------------------
	local ready = Sites.byId.starsea ~= nil and Aliens.byId.twinkip ~= nil
	t.ok(ready, "Starsea is part of Sites and Aliens (docs/integration/space-data.md)")
	if not ready then
		return
	end
	t.eq(#Aliens.list, 62, "62 aliens")
	t.eq(table.find(Sites.list, Sites.byId.starsea), nil, "the Starsea is not a landing site")
	t.ok(Sites.lighting.starsea ~= nil, "Starsea lighting")
	for _, spot in SpaceZones.spots.list do
		t.ok(Sites.spots.byId[spot.id] ~= nil, spot.id .. " is known to Sites")
		t.eq(Economy.indexRewards.spots[spot.id], SpaceZones.rewards.spots[spot.id], spot.id .. " reward in Economy")
		for _, luck in { 0, 0.6, 3 } do
			for _, tideId in { "none", "solar_wind", "nebula_bloom", "comet_pass" } do
				local weather = if tideId == "none" then nil else tideId
				local odds = Luck.odds(spot.id, { luck = luck, night = false, weather = weather })
				t.near(sumOf(SpaceZones.withTide(odds, weather).aliens), 1, 1e-9, `{spot.id} {tideId} luck {luck}`)
				t.eq(odds.tiers.mythic > 0, spot.id == "space_deep" and tideId == "comet_pass", `{spot.id} {tideId} mythic`)
			end
		end
	end
	t.eq(Economy.indexRewards.sites.starsea, SpaceZones.rewards.site, "site reward in Economy")
	for _, def in SpaceZones.weather do
		t.eq(Conditions.weather.byId[def.id], def, def.id .. " is a weather by id")
		t.eq(table.find(Conditions.weather.list, def), nil, def.id .. " is not in the weather rota")
		t.ok(Strings.texts[def.startKey] ~= nil and Strings.texts[def.endKey] ~= nil, def.id .. " texts")
	end
	t.eq(Index.completedSites({ ["site:starsea"] = true }), 1, "a full Starsea book gives luck")
	for _, def in SpaceZones.residents do
		t.eq(Residents.byId[def.id], def, def.id .. " is a resident")
	end
end
