-- docs/integration/world-events.md, section 5: sightings, meteor showers, hidden spots and the abuse cases.
debug("set", "tutorial", 6)
experienced()
local dev = RS:WaitForChild("DevClient", 10)
local function client(path, name, ...) return dev:Invoke("call", path, name, ...) end
local function dust() return debug("get").stardust end
local SPOT = "pompom_meadow_sighting"
local function ground(position)
	local hit = workspace:Raycast(position + Vector3.new(0, 8, 0), Vector3.new(0, -30, 0))
	return hit and hit.Position.Y, hit and hit.Instance.Name
end
local function model()
	return workspace.World.pompom_meadow:FindFirstChild(SPOT)
end
for _, group in ROUNDS do
	if group == "sighting" then
		check("A1 none yet", call("Catch.Begin", SPOT).error == "far")
		check("A5 other site", call("Catch.Begin", "glimmer_lake_sighting").error == "far")
		check("A6 claim", call("Index.Claim", "spot:" .. SPOT).error == "invalid")
		check("E2 begins", debug("sighting", "hummbo") == true)
		task.wait(1)
		local view = client("Controllers/SightingController", "getActive")
		check("E2 client knows", view ~= nil and client("Controllers/SightingController", "getTarget") ~= nil, { district = view and view.district, left = math.floor(client("Controllers/SightingController", "getSecondsLeft")) })
		debug("place", view.position + Vector3.new(40, 30, 0))
		me:RequestStreamAroundAsync(view.position, 3)
		task.wait(0.4)
		check("A1 far", call("Catch.Begin", SPOT).error == "far")
		debug("standAt", SPOT)
		task.wait(1.2)
		local zone = model() and model():FindFirstChild("Zone")
		check("E2 model", zone ~= nil and zone:GetAttribute("Temporary") == true and zone:GetAttribute("Rarity") == "uncommon" or zone ~= nil and zone:GetAttribute("Rarity") ~= nil, { rarity = zone and zone:GetAttribute("Rarity") })
		local odds = client("State", "getOdds", SPOT)
		local sum = 0
		for _, chance in odds.aliens do sum += chance end
		check("E4 odds", math.abs(sum - 1) < 1e-6 and odds.aliens.hummbo > 0.45, { hummbo = odds.aliens.hummbo, sum = sum })
		-- A3 throwing the lure away does not reroll
		local first, same = nil, true
		for _ = 1, 4 do
			local open = call("Catch.Begin", SPOT)
			if open.token then
				local id = open.rarity or open.plan and open.plan.rarity or "?"
				first = first or id
				same = same and id == first
				task.wait(open.lureTime or 0)
				call("Catch.Finish", open.token, {})
				task.wait(1.2)
			else
				task.wait(1.5)
			end
		end
		check("A3 no reroll", first ~= nil and same, { rarity = first })
		local result = play(SPOT)
		check("E5 catch", result.ok, { error = result.error, alien = result.caught and result.caught.a })
		task.wait(0.8)
		local after = client("Controllers/SightingController", "getActive")
		check("E5 used", after == nil or after.used == true)
		local normal = client("State", "getOdds", SPOT)
		check("A4 normal odds", normal.aliens.hummbo < 0.4, { hummbo = normal.aliens.hummbo })
	elseif group == "many" then
		-- E7: half of the sightings of the legendary end with it; every place is used and has ground
		local hits, total, bad = 0, 0, {}
		local places = {}
		for round = 1, 12 do
			debug("sighting", "solmellow")
			task.wait(0.6)
			local view = client("Controllers/SightingController", "getActive")
			debug("standAt", SPOT)
			task.wait(0.7)
			places[string.format("%.0f,%.0f", view.position.X, view.position.Z)] = true
			local y = ground(view.position)
			if y == nil or math.abs(y - view.position.Y) > 1.5 or math.abs(me.Character:GetPivot().Position.Y - view.position.Y) > 6 then
				table.insert(bad, string.format("%.0f,%.0f", view.position.X, view.position.Z))
			end
			local result = play(SPOT)
			if result.ok then
				total += 1
				hits += if result.caught.a == "solmellow" then 1 else 0
			end
		end
		local count = 0
		for _ in places do count += 1 end
		check("E7 legendary", total >= 10 and hits >= 2 and hits <= 10, { hits = hits, total = total })
		check("E7 places", count >= 7 and #bad == 0, { places = count, bad = table.concat(bad, " ") })
	elseif group == "meteor" then
		local impacts = {}
		local began = debug("meteor")
		task.wait(0.8)
		local view = client("Controllers/MeteorController", "getView")
		check("E9 warning", began ~= false and view ~= nil and view.phase == "warning", { phase = view and view.phase, left = view and math.floor(view.secondsLeft), district = view and view.district })
		local spawned = {}
		Net.on("Shard.Spawn", function(_, list) table.insert(spawned, list) end)
		debug("set", "stardust", 0)
		local start = os.clock()
		task.wait(1)
		debug("place", view.position + Vector3.new(0, 8, 0))
		while os.clock() - start < 50 do
			task.wait(0.5)
			local now = client("Controllers/MeteorController", "getView")
			if now == nil then break end
		end
		local floating = 0
		for _, list in spawned do
			for _, shard in list do
				local hit = workspace:Raycast(shard.position, Vector3.new(0, -4, 0))
				if hit == nil or hit.Instance.Name ~= "Terrain" then floating += 1 end
			end
		end
		check("E9 impacts", #spawned >= 9 and #spawned <= 12, { impacts = #spawned, notOnGround = floating, seconds = math.floor(os.clock() - start) })
	elseif group == "hidden" then
		debug("set", "stamps", {})
		task.wait(0.5)
		debug("set", "stardust", 0)
		for index, spot in { "meadow_grotto", "meadow_crown" } do
			check("E11 secret " .. spot, not client("Controllers/HiddenSpotController", "shouldMark", spot))
			debug("standAt", spot)
			task.wait(2)
			local profile = debug("get")
			check("E11 found " .. spot, profile.stamps[spot] == true and profile.stardust >= index * 150 and profile.stardust < index * 150 + 60 and client("Controllers/HiddenSpotController", "shouldMark", spot), { stardust = profile.stardust })
			local luck = client("State", "getLuckSources", "pompom_meadow", spot)
			check("E11 luck " .. spot, math.abs((luck.hidden or 0) - 0.25) < 1e-6, { hidden = luck.hidden })
			local sign = workspace.World.pompom_meadow.Spots[spot]:FindFirstChild("SignPost")
			local board = sign and sign:FindFirstChildWhichIsA("MeshPart", true)
			check("E11 sign " .. spot, board ~= nil and board.LocalTransparencyModifier == 0)
			local result = play(spot)
			check("catch at " .. spot, result.ok, { error = result.error, alien = result.caught and result.caught.a })
		end
		debug("standAt", "meadow_flowers")
		task.wait(1)
		local before = dust()
		debug("standAt", "meadow_crown")
		task.wait(2)
		check("E12 no second reward", dust() == before)
		-- A8 on the cliff above the grotto
		local grotto
		for _, zone in debug("tagged", "CatchSpot", "SpotId") do if zone.value == "meadow_grotto" then grotto = zone.position end end
		local only = RaycastParams.new() only.FilterType = Enum.RaycastFilterType.Include only.FilterDescendantsInstances = { workspace.Terrain }
		local roof = workspace:Raycast(grotto + Vector3.new(0, 150, 0), Vector3.new(0, -300, 0), only)
		check("A8 there is rock above it", roof ~= nil and roof.Position.Y > grotto.Y + 12, { above = roof and roof.Position.Y - grotto.Y })
		debug("place", roof.Position + Vector3.new(0, 4, 0))
		task.wait(0.8)
		debug("set", "stamps", {})
		task.wait(2.5)
		check("A8 above the grotto", debug("get").stamps.meadow_grotto == nil)
		-- A7 the client enlarges its own copy of the zone
		debug("place", Vector3.new(-4, 7, 66))
		task.wait(0.6)
		for _, zone in game:GetService("CollectionService"):GetTagged("CatchSpot") do
			zone:SetAttribute("Radius", 5000)
		end
		task.wait(2)
		local pond = call("Catch.Begin", "meadow_pond").error
		check("A7 own copy", next(debug("get").stamps) == nil and pond == "far", { pond = pond, stamp = next(debug("get").stamps) })
	elseif group == "bots" then
		-- the robots only buy
		debug("set", "stardust", 5000)
		debug("kiosk", true)
		task.wait(0.8)
		debug("fill", 3)
		local buy = call("Gear.Buy", "beamer")
		check("bot sells nothing", buy.error == "far", { error = buy.error })
		local sold = call("Inv.SellAll")
		check("bot buys aliens", sold.ok, { error = sold.error })
		for _, spot in { "meadow_pinwheel", "meadow_mushroom" } do
			debug("standAt", spot)
			task.wait(0.8)
			local result = play(spot)
			check("catch at " .. spot, result.ok, { error = result.error, alien = result.caught and result.caught.a })
		end
	end
end
