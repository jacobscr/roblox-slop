--!nonstrict
-- Server side of the two player test (tools/two_players.py). Runs only in a multiplayer test and ends it with the results.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RS = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Tests = game:GetService("StudioTestService")
assert(game:GetService("RunService"):IsStudio(), "test helper outside Studio")
local MODE = Tests:GetTestArgs()
if MODE ~= "two" and MODE ~= "tram" then return end
local run = Instance.new("RemoteFunction") run.Name = "TwoRun" run.Parent = RS
local hello = Instance.new("RemoteEvent") hello.Name = "TwoHello" hello.Parent = RS
local ready, lines = {}, {}
hello.OnServerEvent:Connect(function(player) ready[player] = true end)
local function show(detail)
	if type(detail) ~= "table" then return tostring(detail) end
	local parts = {}
	for key, value in detail do table.insert(parts, key .. "=" .. tostring(value)) end
	table.sort(parts)
	return "{" .. table.concat(parts, " ") .. "}"
end
local function check(id, good, detail) table.insert(lines, (if good then "PASS " else "FAIL ") .. id .. " " .. (if detail == nil then "" else show(detail))) end
local function waitFor(seconds, test)
	local limit = os.clock() + seconds
	repeat local value = test() if value then return value end task.wait(0.1) until os.clock() > limit
	return nil
end
local function ask(player, ...) return run:InvokeClient(player, ...) end
local function both(a, b, one, two) -- at the same time; gives both answers
	local first, second, open = nil, nil, 2
	task.spawn(function() first = one(a) open -= 1 end)
	task.spawn(function() second = two(b) open -= 1 end)
	waitFor(90, function() return open == 0 end)
	return first, second
end
local traceback = debug.traceback
local function debug(player, action, ...) return ServerStorage:WaitForChild("StarPalsDebug", 20):Invoke(action, player, ...) end
local function put(player, at) player.Character:PivotTo(CFrame.new(at)) end
local function root(player) return player.Character and player.Character:FindFirstChild("HumanoidRootPart") end
local function spot(id) for _, zone in CollectionService:GetTagged("CatchSpot") do if zone:GetAttribute("SpotId") == id then return zone.Position end end end
local function near(a, b, studs) return a and b and (a - b).Magnitude <= studs end

local function test()
	check("M0 two players", waitFor(60, function() return #Players:GetPlayers() == 2 and ready[Players:GetPlayers()[1]] and ready[Players:GetPlayers()[2]] end) ~= nil, { players = #Players:GetPlayers() })
	local list = Players:GetPlayers()
	table.sort(list, function(x, y) return x.Name < y.Name end)
	local a, b = list[1], list[2]
	for _, player in list do
		waitFor(30, function() return root(player) and debug(player, "get") end)
		debug(player, "reset") debug(player, "set", "tutorial", 6) debug(player, "set", "stats", { catches = 5, flees = 0, playtime = 0, sold = 0 }) debug(player, "gear", "rocket", 3)
		ask(player, "call", "Controllers/GuideController", "skip")
	end
	if MODE == "tram" then -- only getting on, many times
		local stop = require(RS.StarPals.Shared.Config.Traffic).sites.pompom_meadow.tram.stops[1].at
		local function hop(player) return ask(player, "hop", 75) end
		local function trace(player) return ask(player, "trace", 14) end
		for round = 1, 2 do
			put(a, stop + Vector3.new(3, 5, 4)) put(b, stop + Vector3.new(4.5, 5, 2))
			task.wait(1)
			local on, too = both(a, b, hop, hop)
			local wayA, wayB = both(a, b, trace, trace)
			local gap = (root(a).Position - root(b).Position).Magnitude
			check("T" .. round, gap < 30 and on.on and too.on, { a = show(on) .. " " .. wayA, b = show(too) .. " " .. wayB, gap = gap })
			ask(a, "call", "Controllers/TrafficController", "leave") ask(b, "call", "Controllers/TrafficController", "leave")
			task.wait(2)
		end
		return
	end
	-- Companions (test plan 8.6)
	debug(a, "fill", 1, "blibbo")
	local pet = debug(a, "get").backpack[1]
	ask(a, "fire", "Companion.Set", pet.u)
	task.wait(3)
	local seen = ask(b, "attributes", a.Name)
	check("M1 b reads the companion of a", seen.CompanionAlien == "blibbo" and seen.CompanionId == pet.u and seen.CompanionSize ~= nil and seen.CompanionShiny ~= nil and seen.CompanionVariant ~= nil, { alien = seen.CompanionAlien, size = seen.CompanionSize, shiny = seen.CompanionShiny, variant = seen.CompanionVariant })
	local flowers = spot("meadow_flowers")
	put(a, flowers + Vector3.new(0, 3, 6)) put(b, flowers + Vector3.new(0, 3, -6))
	task.wait(3)
	local pets = ask(b, "pets", a.Name)
	check("M2 b sees it walk beside a", pets.count == 1 and pets.nearest < 12, pets)
	-- Luck beside a friend (8.8)
	local luck = ask(a, "call", "State", "getLuckSources", "pompom_meadow", "meadow_flowers")
	put(b, flowers + Vector3.new(70, 30, 0)) task.wait(2.5)
	local alone = ask(a, "call", "State", "getLuckSources", "pompom_meadow", "meadow_flowers")
	check("M3 luck beside a friend", (luck.buddy or 0) > 0 and (alone.buddy or 0) == 0, { beside = luck.buddy, far = alone.buddy })
	-- Both catch at the same place at the same time
	put(b, flowers + Vector3.new(0, 3, -6)) task.wait(1)
	local function catch(player)
		local began = ask(player, "net", "Catch.Begin", "meadow_flowers")
		if not began.ok then return began end
		local inputs = {}
		for _, s in began.plan and began.plan.segments or {} do if s.mood == "curious" then table.insert(inputs, s.start) table.insert(inputs, s.stop) end end
		task.wait(began.lureTime)
		for _ = 1, 30 do
			local done = if began.quick then ask(player, "net", "Catch.Quick", began.token) else ask(player, "net", "Catch.Finish", began.token, inputs)
			if done.error ~= "early" and done.error ~= "rate" then return done end
			task.wait(math.max(0.6, done.wait or 0))
		end
		return { ok = false, error = "gave up" }
	end
	local one, two = both(a, b, catch, catch)
	check("M4 both catch at the same place", one and one.ok and two and two.ok, { a = one and (one.error or one.caught.a), b = two and (two.error or two.caught.a) })
	check("M5 each has only its own", #debug(a, "get").backpack == 2 and #debug(b, "get").backpack == 1, { a = #debug(a, "get").backpack, b = #debug(b, "get").backpack })
	-- Tram together
	local stop = require(RS.StarPals.Shared.Config.Traffic).sites.pompom_meadow.tram.stops[1].at
	put(a, stop + Vector3.new(3, 5, 4)) put(b, stop + Vector3.new(4.5, 5, 2))
	task.wait(1)
	local function hop(player) return ask(player, "hop", 75) end
	local on, too = both(a, b, hop, hop)
	check("M6 both get on the tram", on and on.on and too and too.on, { a = show(on), b = show(too) })
	if on and on.on and too and too.on then
		local wayA, wayB = both(a, b, function(p) return ask(p, "trace", 10) end, function(p) return ask(p, "trace", 10) end)
		local gap = (root(a).Position - root(b).Position).Magnitude
		check("M7 on different seats of the same ride", gap > 1.5 and gap < 30, { studs = gap, a = gap >= 30 and wayA or nil, b = gap >= 30 and wayB or nil })
		local worst = 0
		for _ = 1, 20 do
			task.wait(0.25)
			local mine, other = both(a, b, function(p) return ask(p, "where", a.Name) end, function(p) return ask(p, "where", a.Name) end)
			worst = math.max(worst, (mine - other).Magnitude)
		end
		-- The two answers are up to half a second apart and the tram runs 19 studs/s.
		check("M8 b sees a in the tram", worst < 12, { behind = worst })
	end
	ask(a, "call", "Controllers/TrafficController", "leave") ask(b, "call", "Controllers/TrafficController", "leave")
	task.wait(2)
	-- Rockets from the same pad
	local pad
	for _, item in CollectionService:GetTagged("LandingPad") do if item:GetAttribute("PadId") == "LandingPad" then pad = item:GetPivot().Position end end
	put(a, pad + Vector3.new(8, 5, 0)) put(b, pad + Vector3.new(-8, 5, 0))
	task.wait(1.5)
	local function board(player)
		ask(player, "call", "Controllers/FlightController", "board", "LandingPad")
		return waitFor(12, function() return ask(player, "call", "Controllers/FlightController", "getState") == "SiteFlight" end)
	end
	local flyA = board(a) ask(a, "steer", 0.2, 0.1) task.wait(3) ask(a, "steer")
	local flyB = board(b)
	check("M9 both start from the same pad", flyA and flyB, { a = ask(a, "call", "Controllers/FlightController", "getState"), b = ask(b, "call", "Controllers/FlightController", "getState") })
	task.wait(1.5)
	check("M10 each sees the other rocket", near(ask(b, "ship", a.Name), ask(a, "ship", a.Name), 12) and near(ask(a, "ship", b.Name), ask(b, "ship", b.Name), 12))
	-- The meadow has one field. Both want down at the same time: no rocket inside another, nobody in a rocket, and the field is free again later.
	local worst, seen = math.huge, 0
	local watching = true
	task.spawn(function()
		while watching do
			local hulls = {}
			for _, item in workspace.StarPalsFlights:GetChildren() do
				local hull = item:FindFirstChild("Hull")
				if hull and near(hull.Position, pad, 40) then table.insert(hulls, hull) end
			end
			seen = math.max(seen, #hulls)
			for i, one in hulls do for j = i + 1, #hulls do if one.Anchored and hulls[j].Anchored then worst = math.min(worst, (one.Position - hulls[j].Position).Magnitude) end end end
			task.wait(0.05)
		end
	end)
	local function down(player)
		ask(player, "call", "Controllers/FlightController", "press", "autoLand")
		return waitFor(40, function() return ask(player, "call", "Controllers/FlightController", "getState") == "OnFoot" end)
	end
	local landA, landB = both(a, b, down, down)
	watching = false
	check("M10a both land on the one field", landA and landB, { a = ask(a, "call", "Controllers/FlightController", "getState"), b = ask(b, "call", "Controllers/FlightController", "getState") })
	check("M10b no standing rocket inside another", worst > 12, { apart = worst, atOnce = seen })
	local function byPad(player) -- studs to the nearest landing field; the second one flies to the next free field
		local best = math.huge
		for _, item in CollectionService:GetTagged("LandingPad") do best = math.min(best, (item:GetPivot().Position - root(player).Position).Magnitude) end
		return best
	end
	check("M10c both stand beside a field", byPad(a) < 24 and byPad(b) < 24, { a = byPad(a), b = byPad(b), apart = (root(a).Position - root(b).Position).Magnitude })
	task.wait(22)
	local left = 0
	for _, item in workspace.StarPalsFlights:GetChildren() do if near(item:GetPivot().Position, pad, 40) then left += 1 end end
	check("M10d the field is free again", left == 0, { left = left })
	put(a, pad + Vector3.new(8, 5, 0)) put(b, pad + Vector3.new(-8, 5, 0))
	task.wait(1.5)
	board(a) ask(a, "steer", 0.2, 0.1) task.wait(3) ask(a, "steer")
	board(b) task.wait(1.5)
	local function up(player)
		ask(player, "call", "Controllers/FlightController", "press", "space")
		return waitFor(35, function() return ask(player, "call", "Controllers/FlightController", "getState") == "SpaceFlight" end)
	end
	local upA, upB = both(a, b, up, up)
	check("M11 both in space", upA and upB)
	-- The same shoal for both
	local Zones = require(RS.StarPals.Shared.Config.SpaceZones)
	local shoal = Zones.shoalsAt(workspace:GetServerTimeNow())[1]
	if shoal then
		local flight = require(game:GetService("ServerScriptService").StarPals.Services.FlightService)
		flight.warp(a, CFrame.new(Zones.toWorld(shoal.position + Vector3.new(0, 20, 0)))) flight.warp(b, CFrame.new(Zones.toWorld(shoal.position + Vector3.new(25, 20, 0))))
		task.wait(4)
		local mine, other = ask(a, "call", "Controllers/SpaceController", "getShoal"), ask(b, "call", "Controllers/SpaceController", "getShoal")
		check("M12 the same shoal for both", mine and other and mine.key == other.key and mine.alien == other.alien, { a = mine and mine.alien, b = other and other.alien })
		local far = ask(a, "ship", b.Name)
		check("M13 they see each other out there", near(far, ask(b, "ship", b.Name), 15))
	else
		check("M12 the same shoal for both", false, "no shoal at this time")
	end
	-- One leaves in the middle of a flight
	local name = "Rocket_" .. a.UserId
	ask(a, "quit")
	waitFor(20, function() return #Players:GetPlayers() == 1 end)
	task.wait(3)
	check("M14 the rocket of a leaver goes too", #Players:GetPlayers() == 1 and workspace.StarPalsFlights:FindFirstChild(name) == nil, { players = #Players:GetPlayers() })
	check("M15 the other one flies on", ask(b, "call", "Controllers/FlightController", "getState") == "SpaceFlight")
end
task.spawn(function()
	local done = false
	task.delay(400, function() if not done then table.insert(lines, "FAIL test took too long") Tests:EndTest(table.concat(lines, "\n")) end end)
	local good, problem = xpcall(test, function(text) return text .. "\n" .. traceback() end)
	if not good then table.insert(lines, "FAIL broke: " .. tostring(problem)) end
	done = true
	Tests:EndTest(table.concat(lines, "\n"))
end)
