--!strict
-- The large catch grounds: habitats, chances, geometry, traces, fresh ground and the check of an area plan.
local Shared = script.Parent.Parent
local Types = require(Shared.Types)
local Aliens = require(Shared.Config.Aliens)
local Economy = require(Shared.Config.Economy)
local Grounds = require(Shared.Config.Grounds)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local GroundScan = require(Shared.GroundScan)
local Fresh = require(Shared.Logic.Fresh)
local GroundCheck = require(Shared.Logic.GroundCheck)
local GroundMap = require(Shared.Logic.GroundMap)
local Index = require(Shared.Logic.Index)
local Luck = require(Shared.Logic.Luck)
local Roll = require(Shared.Logic.Roll)
local Traces = require(Shared.Logic.Traces)

local DRAWS = 10000
local MEADOW = "pompom_meadow"

local function tolerance(chance: number): number
	return 5 * math.sqrt(chance * (1 - chance) / DRAWS) + 1e-9
end

local function box(id: string, x: number, z: number, halfX: number, halfZ: number, low: number?, high: number?, priority: number?): Types.Ground
	return GroundMap.ground(id, if low and low < 0 then "meadow_cave" else "meadow_grass", id, {
		Vector2.new(x - halfX, z - halfZ), Vector2.new(x + halfX, z - halfZ), Vector2.new(x + halfX, z + halfZ), Vector2.new(x - halfX, z + halfZ),
	}, low or 0, high or 4, priority)
end

local function trace(id: string, ground: string, x: number, z: number): Types.Trace
	return { id = id, ground = ground, habitat = "meadow_grass", position = Vector3.new(x, 1, z), endsAt = 0, left = 3 }
end

local function habitats(t: any)
	t.eq(#Grounds.habitats.list, 22, "eight habitats in the meadow, eight in the dunes, six in the hollow")
	t.eq(#(Sites.byId[MEADOW].habitats :: { string }), 8, "the site knows them")
	t.eq(#(Sites.byId.pompom_dunes.habitats :: { string }), 8, "the dunes know theirs")
	t.eq(#(Sites.byId.glimmer_hollow.habitats :: { string }), 6, "the hollow knows its six")
	local homes: { [string]: number } = {}
	for index, def in Grounds.habitats.list do
		local spot = Sites.spots.byId[def.id]
		t.eq((Sites.byId[def.site].habitats :: { string })[(index - 1) % 8 + 1], def.id, def.id .. " order")
		t.ok(spot ~= nil and spot.kind == "ground" and spot.site == def.site and spot.name == def.name, def.id .. " is a spot with an area")
		t.eq(Sites.habitats.byId[def.id], spot, def.id .. " same entry")
		t.ok(table.find(Sites.byId[MEADOW].spots, def.id) == nil, def.id .. " is no single place")
		t.ok(#spot.pool >= 4 and #spot.pool <= 6, `{def.id} has {#spot.pool} species, wanted 4 to 6`)
		t.ok(Economy.indexRewards.spots[def.id] ~= nil, def.id .. " reward")
		for _, alienId in spot.pool do
			local share = (spot.weights :: { [string]: number })[alienId]
			t.ok(share > 0 and share <= 1, `{def.id} share of {alienId}`)
			if share == 1 then
				homes[alienId] = (homes[alienId] or 0) + 1
			end
		end
	end
	for _, alien in Aliens.list do
		if Sites.byId[alien.site] == nil or Sites.byId[alien.site].habitats == nil then
			t.eq(alien.habitats, nil, alien.id .. " has no habitat yet")
			continue
		end
		if alien.rarity == "mythic" or alien.id == "kaleidoo" then
			t.eq(alien.habitats, nil, alien.id .. ": mythics stay at their own place")
			continue
		end
		local count = 0
		for id in alien.habitats :: { [string]: number } do
			t.ok(Grounds.habitats.byId[id] ~= nil, `{alien.id}: habitat {id}`)
			count += 1
		end
		t.ok((homes[alien.id] or 0) == 1, alien.id .. " has one home")
		if (alien.rarity == "rare" and alien.site == MEADOW) or alien.rarity == "legendary" then
			t.eq(count, 1, alien.id .. " lives in one habitat only")
		end
		if alien.rarity == "legendary" then
			t.ok(alien.onlyAt == "trace" or alien.night or alien.weatherOnly or alien.golden, alien.id .. " needs a condition")
		end
	end
end

local function chances(t: any)
	local weather = Sites.byId[MEADOW].weather
	local rng = Random.new(20270101)
	for _, spot in Sites.habitats.list do
		for index, ctx in {
			{ luck = 0, night = false, weather = nil },
			{ luck = 0, night = true, weather = nil, trace = true },
			{ luck = 0.3, night = true, weather = weather },
			{ luck = 3, night = true, weather = weather, trace = true },
		} :: { Types.CatchContext } do
			local label = `{spot.id} case {index}`
			local odds = Luck.odds(spot.id, ctx)

			-- Sums, and "this tier or better" is never more likely than in the table of the rarities.
			local total, tierWeight = 0, 0
			for _, rarity in Rarities.list do
				tierWeight += Luck.tierWeight(rarity, ctx.luck)
			end
			local have, allowed = 0, 0
			for order = #Rarities.list, 1, -1 do
				local rarity = Rarities.list[order]
				have += odds.tiers[rarity.id]
				allowed += Luck.tierWeight(rarity, ctx.luck) / tierWeight
				t.ok(have <= allowed + 1e-9, `{label} {rarity.id} or better: {have} is more than {allowed}`)
			end
			for _, entry in odds.list do
				total += entry.chance
				t.ok(entry.chance > 0, `{label} lists only what can come`)
			end
			t.near(have, 1, 1e-9, label .. " tiers sum")
			t.near(total, 1, 1e-9, label .. " list sum")

			-- 10,000 rolls.
			local counts: { [string]: number } = {}
			for _ = 1, DRAWS do
				local alienId = Roll.withOdds(rng, odds, ctx)
				counts[alienId] = (counts[alienId] or 0) + 1
			end
			for alienId, chance in odds.aliens do
				t.near((counts[alienId] or 0) / DRAWS, chance, tolerance(chance), `{label} share of {alienId}`)
			end
		end
		for _ = 1, 20 do
			local alienId = Roll.firstCatch(rng, spot.id)
			t.eq(Aliens.byId[alienId].rarity, "common", spot.id .. " first catch")
		end
	end

	local day: Types.CatchContext = { luck = 0, night = false, weather = nil }
	-- Blossom Fields by day: uncommon and rare at home, nobody above, so 4 + 0.9 + 0.1 fall to the rare.
	local fields = Luck.odds("meadow_fields", day)
	t.near(fields.tiers.common, 0.60, 1e-9, "fields common")
	t.near(fields.tiers.uncommon, 0.25, 1e-9, "fields uncommon")
	t.near(fields.tiers.rare, 0.15, 1e-9, "fields rare takes the tiers above")
	-- Lake: no rare. Pearlo only visits (0.4): 2 % stay, the other 3 % and the 10 % fall to the uncommon.
	local lake = Luck.odds("meadow_lake", day)
	t.near(lake.tiers.epic, 0.05 * 0.4, 1e-9, "a neighbour takes only its share")
	t.near(lake.tiers.uncommon, 0.25 + 0.10 + 0.05 * 0.6, 1e-9, "the rest falls one tier")
	t.ok(Luck.odds("meadow_cave", day).aliens.pearlo > lake.aliens.pearlo * 2, "home beats neighbour")
	-- The legendary only where the cover moves.
	t.eq(Luck.odds("meadow_scree", day).aliens.solmellow, 0, "no Solmellow without a trace")
	t.near(Luck.odds("meadow_scree", { luck = 0, night = false, weather = nil, trace = true }).aliens.solmellow, 0.01, 1e-9, "Solmellow at a trace")
	t.ok(Luck.odds("meadow_flowers", day).aliens.solmellow > 0, "the special places do not need a trace")

	-- Luck: both new sources count, the cap stays.
	t.near(Luck.total({ trace = Grounds.trace.luck, fresh = Grounds.fresh.luck }), 0.3, 1e-9, "trace and fresh ground add up")
	t.eq(Luck.total({ scanner = 2.9, trace = 0.2, fresh = 0.1 }), Economy.luck.cap, "cap for everything together")

	-- Book pages.
	local index: { [string]: Types.IndexEntry } = {}
	for _, alienId in Sites.spots.byId.meadow_scree.pool do
		t.ok(not Index.isComplete(index, "spot:meadow_scree"), "page is open")
		index[alienId] = { n = 1, best = "normal" }
	end
	t.ok(Index.isComplete(index, "spot:meadow_scree"), "page is complete")
end

local function geometry(t: any)
	local points = GroundMap.parse("-10,-10;10.5,-10; 10,10 ;-10,10")
	t.ok(points ~= nil and #points == 4 and points[2] == Vector2.new(10.5, -10), "outline is read")
	t.eq(GroundMap.parse("1,2;3,4"), nil, "two points are no area")
	t.eq(GroundMap.parse("1,2;3 4;5,6"), nil, "broken outline")

	local meadow = box("a", 0, 0, 20, 10)
	t.near(meadow.area, 800, 1e-6, "area of a box")
	t.near(GroundMap.depth(meadow, 0, 0), 10, 1e-6, "depth in the middle")
	t.near(GroundMap.depth(meadow, 25, 0), -5, 1e-6, "distance outside")
	-- an L: the corner is not part of it
	local corner = GroundMap.ground("c", "meadow_grass", "Corner", GroundMap.parse("0,0;30,0;30,10;10,10;10,30;0,30") :: { Vector2 }, 0, 4)
	t.ok(GroundMap.depth(corner, 5, 25) > 0 and GroundMap.depth(corner, 25, 25) < 0, "outline with a corner")
	t.near(corner.area, 500, 1e-6, "area of the L")

	local cave = box("e", 0, 0, 8, 8, -40, -30)
	local all = { meadow, box("d", 100, 0, 20, 20), cave }
	t.eq(GroundMap.at(all, Vector3.new(0, 3, 0)), meadow, "above ground")
	t.eq(GroundMap.at(all, Vector3.new(0, -35, 0)), cave, "in the cave under it")
	t.eq(GroundMap.at(all, Vector3.new(0, 60, 0)), nil, "far above")
	t.eq(GroundMap.at(all, Vector3.new(50, 3, 0)), nil, "between two grounds")

	-- One inside the other.
	local lake, bay = box("lake", 0, 0, 60, 60), box("bay", 30, 0, 10, 10)
	t.eq(GroundMap.at({ lake, bay }, Vector3.new(30, 3, 0)), bay, "the smaller one without a priority")
	t.eq(GroundMap.at({ bay, lake }, Vector3.new(0, 3, 0)), lake, "around it the larger one")
	local first = box("first", 0, 0, 60, 60, 0, 4, 1)
	t.eq(GroundMap.at({ bay, first }, Vector3.new(30, 3, 0)), first, "priority beats size")
	t.eq(GroundMap.at({ cave, first }, Vector3.new(0, -35, 0)), cave, "but not another level")
	t.eq((GroundMap.aim({ lake, bay }, Vector3.new(30, 3, 0), Vector3.new(1, 0, 0), 30) :: Types.GroundAim).ground, bay, "a throw uses the same rule")
	local ground, distance, edge = GroundMap.nearest(all, Vector3.new(50, 3, 0))
	t.ok(ground == meadow and edge ~= nil and edge.X == 20, "nearest ground")
	t.near(distance, 30, 1e-6, "distance to it")
	t.eq((GroundMap.nearest({}, Vector3.zero)), nil, "no grounds")

	-- Throwing.
	local reach = Grounds.reach
	local east, west = Vector3.new(1, -0.4, 0), Vector3.new(-1, 0, 0)
	local inside = GroundMap.aim(all, Vector3.new(0, 3, 0), east, reach) :: Types.GroundAim
	t.ok(inside ~= nil and inside.inside and inside.ground == meadow, "thrown from inside")
	t.near(inside.point.X, Grounds.ahead, 1.01, "some studs ahead")
	local rim = GroundMap.aim(all, Vector3.new(19, 3, 0), east, reach) :: Types.GroundAim
	t.ok(rim ~= nil and GroundMap.depth(meadow, rim.point.X, rim.point.Z) >= 0, "never lands outside")
	local outside = GroundMap.aim(all, Vector3.new(40, 3, 0), west, reach) :: Types.GroundAim
	t.ok(outside ~= nil and not outside.inside and GroundMap.depth(meadow, outside.point.X, outside.point.Z) > 3, "thrown in from the way")
	t.ok(GroundMap.aim(all, Vector3.new(40, 3, 0), Vector3.new(0, 0, 1), reach) == nil, "looking along the way")
	t.ok(GroundMap.aim(all, Vector3.new(52, 3, 0), west, reach) == nil, "too far")
	t.ok(GroundMap.aim(all, Vector3.new(40, 3, 0), Vector3.new(-1, 0, 0.3), reach) ~= nil, "nearly looking at it is enough")
	local straightUp = GroundMap.aim(all, Vector3.new(0, 3, 0), Vector3.new(0, 1, 0), reach)
	t.ok(straightUp ~= nil and straightUp.point == straightUp.point, "looking straight up still works inside")

	-- Traces pull the throw.
	local marks = { trace("t1", "a", 16, 4) }
	local snapped = GroundMap.aim(all, Vector3.new(0, 3, 0), east, reach, marks) :: Types.GroundAim
	t.ok(snapped.trace == "t1" and snapped.point == marks[1].position, "goes to the trace")
	t.eq((GroundMap.aim(all, Vector3.new(0, 3, 0), west, reach, marks) :: Types.GroundAim).trace, nil, "not behind the back")
	t.eq((GroundMap.aim(all, Vector3.new(-18, 3, 0), east, reach, marks) :: Types.GroundAim).trace, nil, "not beyond the reach")

	-- A hundred random throws: always inside the ground and within reach.
	local rng = Random.new(5)
	for _ = 1, 400 do
		local from = Vector3.new(rng:NextNumber(-60, 60), 3, rng:NextNumber(-60, 60))
		local aim = GroundMap.aim({ meadow, corner }, from, rng:NextUnitVector(), reach)
		if aim then
			t.ok(GroundMap.depth(aim.ground, aim.point.X, aim.point.Z) >= 0, "lands in its ground")
			t.ok((Vector2.new(aim.point.X, aim.point.Z) - Vector2.new(from.X, from.Z)).Magnitude <= reach + 0.01, "within reach")
		end
	end
end

local function rules(t: any)
	local visits: Fresh.Visits = {}
	for count = 1, Grounds.fresh.catches do
		t.ok(Fresh.isFresh(visits, "a", count * 10), `catch {count} is fresh`)
		Fresh.count(visits, "a", count * 10)
	end
	t.ok(not Fresh.isFresh(visits, "a", 40), "the fourth is not")
	t.ok(Fresh.isFresh(visits, "b", 40), "another ground is")
	Fresh.count(visits, "a", 200)
	t.ok(not Fresh.isFresh(visits, "a", 200 + Grounds.fresh.pause - 1), "the pause counts from the last catch")
	t.ok(Fresh.isFresh(visits, "a", 200 + Grounds.fresh.pause), "fresh again after the pause")
	Fresh.count(visits, "b", 200 + Grounds.fresh.pause)
	t.eq(visits.a, nil, "old visits are forgotten")

	t.ok(Traces.count(20) >= 5 and Traces.count(30) <= 8 and Traces.count(28) > Traces.count(20), "five to eight traces")
	t.eq(Traces.count(3), 3, "never more than grounds")
	local list: { Types.Ground } = {}
	for index = 1, 10 do
		table.insert(list, box("g" .. index, index * 60, 0, 20, 12))
	end
	local rng = Random.new(9)
	local traces: { Types.Trace } = {}
	for index = 1, 8 do
		local ground, point = Traces.pick(rng, list, traces, "g3")
		t.ok(ground ~= nil and point ~= nil, "finds a place")
		if ground and point then
			t.ok(ground.id ~= "g3", "not where the last one went")
			t.ok(GroundMap.depth(ground, point.X, point.Y) > 0, "inside the ground")
			for _, other in traces do
				t.ok(other.ground ~= ground.id, "one per ground")
			end
			table.insert(traces, trace("t" .. index, ground.id, point.X, point.Y))
		end
	end
	local nobody = Traces.pick(rng, { list[1] }, { trace("x", "g1", 0, 0) }, nil)
	t.eq(nobody, nil, "nothing free")
end

local function scan(t: any)
	local function marker(values: { [string]: any }): Folder
		local made = Instance.new("Folder")
		for name, value in { GroundId = "grass", HabitatId = "meadow", Title = "Wet Hollow", Outline = "0,0;30,0;30,20;0,20", MinY = 2, MaxY = 9 } :: { [string]: any } do
			if values[name] ~= false then
				made:SetAttribute(name, if values[name] ~= nil then values[name] else value)
			end
		end
		if values.Priority then
			made:SetAttribute("Priority", values.Priority)
		end
		return made
	end
	local list, problems = GroundScan.read({
		marker({}),
		marker({ GroundId = "bay", HabitatId = "lake", Title = false, Priority = 2 }),
		marker({ GroundId = "odd", HabitatId = "meadow_grass" }),
		marker({ GroundId = false }),
		marker({}), -- the same id again
		marker({ GroundId = "text", Outline = "0,0 30,0 30,20" }),
		marker({ GroundId = "height", MinY = 9, MaxY = 2 }),
		marker({ GroundId = "none", MaxY = false }),
	}, MEADOW)
	t.eq(#list, 2, "two grounds")
	t.eq(#problems, 6, "six mistakes are named")
	t.ok(list[1].id == "bay" and list[2].id == "grass", "ordered by id")
	t.ok(list[2].habitat == "meadow_grass" and list[2].title == "Wet Hollow" and list[2].minY == 2 and list[2].maxY == 9, "attributes")
	t.ok(list[1].habitat == "meadow_lake" and list[1].priority == 2 and list[2].priority == 0, "priority")
	t.eq(list[1].title, Grounds.habitats.byId.meadow_lake.name, "a ground without a title is called like its habitat")
	t.eq(#(GroundScan.read({ marker({}) }, "pompom_dunes")), 0, "habitats belong to their site")
	for _, key in { "meadow", "fields", "forest", "canopy", "lake", "brook", "scree", "cave" } do
		t.eq(#(GroundScan.read({ marker({ HabitatId = key }) }, MEADOW)), 1, "HabitatId " .. key)
	end
end

local function check(t: any)
	local function world(ways: { GroundCheck.Way }, blocked: ((number, number) -> string?)?): GroundCheck.World
		return {
			low = Vector2.new(-100, -100), high = Vector2.new(100, 100), step = 4,
			surface = function(x: number, _z: number): (number?, boolean?)
				return if x > 80 then nil else 0, x > 76
			end,
			ways = ways, blocked = blocked,
		}
	end
	local grounds: { Types.Ground } = {}
	for column = 1, 4 do
		for row = 1, 5 do
			table.insert(grounds, box(`g{column}{row}`, -122 + column * 44, -120 + row * 40, 14, 12))
		end
	end
	local clean = { { name = "Street", half = 4, points = { Vector3.new(-90, 0, -60), Vector3.new(60, 0, -60) } } }
	local good = GroundCheck.run(grounds, world(clean))
	t.eq(good.count, 20, "counts the grounds")
	t.near(good.share, 20 * 28 * 24 / (176 * 200), 0.03, "share of the surface")
	t.eq(#good.problems, 0, "nothing to complain: " .. table.concat(good.problems, "; "))
	t.near(good.sizes.g11.X, 24, 0.5, "narrow side")
	local bad = GroundCheck.run(grounds, world({ { name = "Street", half = 4, points = { Vector3.new(-90, 0, 0), Vector3.new(60, 0, 0) } } }, function(x: number): string?
		return if x < -60 then "Hut" else nil
	end))
	local text = GroundCheck.text(grounds, bad)
	t.ok(string.find(text, "lies on the way Street") ~= nil and string.find(text, "lies on Hut") ~= nil, "finds ways and buildings")
	local few = GroundCheck.run({ grounds[1] }, world(clean))
	t.eq(#few.problems, 3, "too few, too small a share, too far from the way")
end

return function(t: any)
	habitats(t)
	chances(t)
	geometry(t)
	rules(t)
	scan(t)
	check(t)
end
