--!strict
-- Wild aliens, star shards, golden capsules and resident quests. The last block checks that the snippets from
-- docs/integration/living-world.md are in place, so it fails until steps 1 to 3 there are done.
local Shared = script.Parent.Parent
local Aliens = require(Shared.Config.Aliens)
local Economy = require(Shared.Config.Economy)
local Residents = require(Shared.Config.Residents)
local Shards = require(Shared.Config.Shards)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local Wildlife = require(Shared.Config.Wildlife)
local Defaults = require(Shared.Logic.Defaults)
local ResidentQuests = require(Shared.Logic.ResidentQuests)
local Net = require(Shared.Net)

local REMOTES = { "Shard.Collect", "Capsule.Collect", "Resident.Accept", "Resident.Claim", "Resident.PickUp" }
local PUSHES = { "Shard.Sync", "Shard.Spawn" }
local TEXTS = {
	"world.capsule", "resident.talk", "resident.ready", "resident.progress", "resident.reward", "resident.found",
}

local function words(text: string): number
	local count = 0
	for _ in string.gmatch(text, "%S+") do
		count += 1
	end
	return count
end

return function(t: any)
	-- Wildlife ---------------------------------------------------------------
	t.ok(table.isfrozen(Wildlife.numbers) and table.isfrozen(Wildlife.numbers.gaits.bounce), "wildlife numbers are frozen")
	for _, alien in Aliens.list do
		t.ok(Wildlife.numbers.gaits[alien.look.motion] ~= nil, alien.id .. " has a gait")
	end
	for _, site in Sites.list do
		local everybody = Wildlife.species(site.id, nil, nil, false)
		t.ok(#everybody >= 5, site.id .. " has wild species")
		for _, id in everybody do
			local alien = Aliens.byId[id]
			t.ok(alien.site == site.id and (alien.rarity == "common" or alien.rarity == "uncommon"), id .. " may roam")
			t.ok(not alien.night, id .. " is not a night alien by day")
		end
		local guest = Wildlife.numbers.nightGuests[site.id]
		local def = if guest then Aliens.byId[guest] else nil
		t.ok(def ~= nil and def.site == site.id and def.night == true, site.id .. " night guest")
		if def then
			t.eq(Wildlife.guest(site.id, def.spots[1], true), def.id, site.id .. " guest at home by night")
			t.eq(Wildlife.guest(site.id, def.spots[1], false), nil, site.id .. " no guest by day")
			t.eq(Wildlife.guest(site.id, nil, true), nil, site.id .. " no guest without a home spot")
		end
	end
	for _, id in Wildlife.species("pompom_meadow", "meadow_pond", nil, false) do
		t.ok(table.find(Aliens.byId[id].spots, "meadow_pond") ~= nil, id .. " lives at the pond")
	end
	local chosen = Wildlife.species("pompom_meadow", "meadow_pond", "tuftle, nobody, blibbo, tuftle", false)
	t.eq(#chosen, 2, "a list wins over the spot, unknown and double names are dropped")
	t.eq(#Wildlife.species("pompom_meadow", nil, "noctulip", false), 0, "night aliens sleep by day, even when listed")
	t.eq(#Wildlife.species("pompom_meadow", nil, "noctulip", true), 1, "and come at night")
	t.eq(#Wildlife.species("nowhere", nil, nil, false), 0, "unknown site")
	local reactions = Wildlife.numbers.reactions
	t.eq(Wildlife.pick(reactions, 0), reactions[1].id, "pick first")
	t.eq(Wildlife.pick(reactions, 0.999999), reactions[#reactions].id, "pick last")
	for _, list in { reactions, Wildlife.numbers.sizes } :: { any } do
		local sum = 0
		for _, entry in list do
			sum += entry.chance
		end
		t.near(sum, 1, 1e-9, "chances sum to 1")
	end
	for _, size in Wildlife.numbers.sizes do
		t.ok(Economy.sizes.byId[size.id] ~= nil, "size exists: " .. size.id)
	end

	-- Shards -----------------------------------------------------------------
	local n = Shards.numbers
	t.ok(table.isfrozen(n) and table.isfrozen(n.kinds.byId.single), "shard numbers are frozen")
	for _, def in n.kinds.list do
		t.ok(def.value >= 1 and def.value % 1 == 0, def.id .. " pays whole Stardust")
		t.eq(#Shards.layout(def.id), def.count, def.id .. " default count")
		t.eq(#Shards.layout(def.id, 1000), def.maxCount, def.id .. " count is capped")
		t.eq(#Shards.layout(def.id, -3), 1, def.id .. " has at least one")
	end
	t.eq(#Shards.layout("nonsense"), 1, "unknown kind is a single shard")
	local trail = Shards.layout("trail", 3, 5)
	t.ok(trail[1] == Vector3.zero and trail[3] == Vector3.new(0, 0, -10), "a trail runs along the front")
	for _, offset in Shards.layout("cluster", 5, 4) do
		t.near(offset.Magnitude, 4, 1e-4, "a cluster is a ring")
	end
	t.ok(n.reach > n.pickup and n.capsuleReach > n.capsulePickup, "the server is more patient than the client")
	t.ok(n.bucket.burst >= n.maxBatch, "one full request always fits")

	local districts = { "a", "a", "a", "a", "b", "c", "d", "e", "e" }
	for day = 1, 30 do
		local seed = Shards.daySeed("pompom_meadow", day)
		local picked = Shards.pickCapsules(districts, seed, 5)
		local again = Shards.pickCapsules(districts, seed, 5)
		local seen: { [string]: boolean } = {}
		local different = 0
		for slot, index in picked do
			t.eq(again[slot], index, "same capsules on every server")
			if not seen[districts[index]] then
				seen[districts[index]] = true
				different += 1
			end
		end
		t.ok(#picked == 5 and different == 5, "five capsules in five districts")
	end
	t.eq(#Shards.pickCapsules({ "", "", "" }, 1, 5), 3, "never more capsules than points")
	t.eq(#Shards.pickCapsules({}, 1, 5), 0, "no points, no capsules")
	t.ok(Shards.daySeed("pompom_meadow", 5) ~= Shards.daySeed("pompom_dunes", 5), "sites differ")
	t.ok(Shards.daySeed("pompom_meadow", 5) ~= Shards.daySeed("pompom_meadow", 6), "days differ")
	local mask = Shards.addSlot(Shards.addSlot(0, 1), 4)
	t.ok(mask == 9 and Shards.countSlots(mask) == 2, "slots are bits")
	t.ok(Shards.hasSlot(mask, 4) and not Shards.hasSlot(mask, 2), "slot lookup")
	t.eq(Shards.addSlot(mask, 4), mask, "adding twice changes nothing")
	t.eq(#n.capsuleRewards, n.capsulesPerDay, "a reward for every capsule")
	for _, reward in n.capsuleRewards do
		t.ok(Treats.byId[reward.treat] ~= nil and reward.count > 0, "capsule treat exists")
	end

	-- Residents --------------------------------------------------------------
	local perSite: { [string]: number } = {}
	local ids: { [string]: boolean } = {}
	for _, def in Residents.list do
		local quest = def.quest
		t.ok(not ids[def.id] and not ids[quest.id], def.id .. " unique ids")
		ids[def.id], ids[quest.id] = true, true
		perSite[def.site] = (perSite[def.site] or 0) + 1
		t.ok(Residents.byId[def.id] == def and Residents.byQuest[quest.id] == def, def.id .. " lookup")
		t.ok(Sites.byId[def.site] ~= nil, def.id .. " site exists")
		t.ok((def.robot == nil) ~= (def.alien == nil), def.id .. " is either a robot or an alien")
		t.ok(#def.lines >= 3, def.id .. " has something to say")
		local texts = table.clone(def.lines)
		table.insert(texts, def.hint)
		table.insert(texts, quest.ask)
		table.insert(texts, quest.thanks)
		for _, text in texts do
			t.ok(words(text) <= 12, `short enough: {text}`)
		end
		t.ok(quest.goal >= 1 and quest.stardust > 0, def.id .. " quest numbers")
		t.ok(quest.treat == nil or Treats.byId[quest.treat] ~= nil, def.id .. " treat exists")
		if quest.kind == "catch" then
			local alien = if quest.species then Aliens.byId[quest.species] else nil
			t.ok(alien ~= nil and alien.site == def.site, def.id .. " species lives here")
		elseif quest.kind == "spot" then
			local spot = if quest.spot then Sites.spots.byId[quest.spot] else nil
			t.ok(spot ~= nil and spot.site == def.site, def.id .. " spot is here")
		elseif quest.kind == "item" then
			t.ok((quest.places or 0) >= 1, def.id .. " item has places")
		end
	end
	t.eq(perSite.pompom_meadow, 6, "six residents on Bubble Meadow")

	-- Quest rules ------------------------------------------------------------
	local gardener = Residents.byId.sprinkles
	local fisher = Residents.byId.captain_gill
	local sleeper = Residents.byId.snorri
	local dancer = Residents.byId.twirly
	local professor = Residents.byId.professor_cap
	t.eq(ResidentQuests.dayOf(86400 * 3 + 5), 3, "day number")
	t.eq(ResidentQuests.view(gardener.quest, nil, 10), "offer", "new quest")
	local state = ResidentQuests.accept(gardener.quest, 10)
	t.eq(ResidentQuests.view(gardener.quest, state, 10), "active", "accepted")
	t.ok(not ResidentQuests.advance(gardener, state, { kind = "catch", alien = "tuftle", spot = "meadow_flowers" }), "wrong species")
	t.ok(not ResidentQuests.advance(gardener, state, { kind = "shards", count = 50 }), "wrong event")
	t.eq(state.progress, 0, "nothing moved")
	for _ = 1, 5 do
		ResidentQuests.advance(gardener, state, { kind = "catch", alien = "blumsy", spot = "meadow_flowers" })
	end
	t.eq(state.progress, 3, "progress stops at the goal")
	t.eq(ResidentQuests.view(gardener.quest, state, 500), "ready", "a finished quest waits forever")
	state.claimed = true
	t.eq(ResidentQuests.view(gardener.quest, state, 10), "done", "done for today")
	t.eq(ResidentQuests.view(gardener.quest, state, 11), "offer", "daily quest is back tomorrow")
	t.ok(not ResidentQuests.advance(gardener, state, { kind = "catch", alien = "blumsy" }), "claimed quests do not move")
	t.ok(not ResidentQuests.advance(gardener, nil, { kind = "catch", alien = "blumsy" }), "not accepted, no progress")

	local fishing = ResidentQuests.accept(fisher.quest, 1)
	t.ok(ResidentQuests.advance(fisher, fishing, { kind = "catch", alien = "wadlo", spot = "meadow_pond" }), "catch at the spot")
	t.ok(not ResidentQuests.advance(fisher, fishing, { kind = "catch", alien = "wadlo", spot = "meadow_flowers" }), "catch elsewhere")
	local stage = ResidentQuests.accept(dancer.quest, 1)
	ResidentQuests.advance(dancer, stage, { kind = "shards", count = 12 })
	t.eq(stage.progress, 12, "shards count one by one")
	ResidentQuests.advance(dancer, stage, { kind = "shards", count = 100 })
	t.eq(stage.progress, dancer.quest.goal, "a big batch is capped")
	local pillow = ResidentQuests.accept(sleeper.quest, 1)
	t.ok(not ResidentQuests.advance(sleeper, pillow, { kind = "item", quest = "somebody_else" }), "other item")
	t.ok(ResidentQuests.advance(sleeper, pillow, { kind = "item", quest = sleeper.quest.id }), "right item")
	for day = 0, 6 do
		local place = ResidentQuests.placeOf(sleeper.quest, ResidentQuests.accept(sleeper.quest, day))
		t.ok(place >= 1 and place <= (sleeper.quest.places or 1), "item place in range")
	end
	local search = ResidentQuests.accept(professor.quest, 1)
	t.ok(not ResidentQuests.advance(professor, search, { kind = "discover", site = "pompom_dunes" }), "hidden spot of another site")
	t.ok(ResidentQuests.advance(professor, search, { kind = "discover", site = professor.site }), "hidden spot here")
	search.claimed = true
	t.eq(ResidentQuests.view(professor.quest, search, 999), "done", "one-time quest stays done")
	t.eq(ResidentQuests.accept(professor.quest, 1, 4).progress, professor.quest.goal, "found before counts, but is capped")
	t.eq(ResidentQuests.reward(gardener.quest, 0), gardener.quest.stardust, "reward at the first rocket")
	t.eq(ResidentQuests.reward(gardener.quest, 3), gardener.quest.stardust * Economy.rocketMult[4], "reward scales with the rocket")

	-- Integration ------------------------------------------------------------
	for _, name in REMOTES do
		local def = Net.byName[name]
		t.ok(def ~= nil and def.direction == "C2S" and def.kind == "function", "remote exists: " .. name)
	end
	for _, name in PUSHES do
		local def = Net.byName[name]
		t.ok(def ~= nil and def.direction == "S2C" and def.kind == "event", "remote exists: " .. name)
	end
	local collect = Net.byName["Shard.Collect"]
	t.ok(collect ~= nil and collect.args[1].maxLength == n.maxBatch, "batch limit matches")
	for _, key in TEXTS do
		t.ok(Strings.texts[key] ~= nil, "text exists: " .. key)
	end
	local fresh: any = Defaults.profile()
	t.ok(type(fresh.residents) == "table" and next(fresh.residents) == nil, "profile has residents")
	t.ok(type(fresh.capsules) == "table" and type(fresh.capsules.sites) == "table", "profile has capsules")
	local old: any = { stardust = 5, residents = { sprinkles = { day = 1, progress = 2, claimed = false } } }
	Defaults.fill(old)
	t.ok(old.residents.sprinkles.progress == 2 and old.capsules ~= nil and old.capsules.day == 0, "old saves are filled")
end
