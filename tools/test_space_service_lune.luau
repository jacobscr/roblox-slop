-- Flies through the Starsea with the real SpaceService in Lune, without Roblox Studio:
--   lune run tools/test_space_service_lune.luau
-- Real: SpaceService, all configs and rules. Stand-ins: the other services, network, profiles, clock.
-- It proves the rules of the server (what is paid, what is refused), not that the game runs in Studio.

local process = require("@lune/process")
local roblox = require("@lune/roblox") :: any

local modules = require("./lune_modules")
local V = roblox.Vector3.new
local CFrame = roblox.CFrame

local passed, failed = 0, 0
local function ok(condition, message)
	if condition then
		passed += 1
	else
		failed += 1
		print("    FAIL " .. message)
	end
end
local function eq(a, b, message)
	ok(a == b, `{message}: got {a}, expected {b}`)
end

-- Clock and loops -------------------------------------------------------------------------
local clock, serverTime = 1000, 1798700400
local sleepers = {}
modules.globals.os = setmetatable({
	clock = function() return clock end,
	time = function() return math.floor(serverTime) end,
}, { __index = os })
modules.globals.task = {
	spawn = function(callback, ...)
		local thread = coroutine.create(callback)
		assert(coroutine.resume(thread, ...))
	end,
	wait = function(seconds)
		table.insert(sleepers, { at = clock + (seconds or 0), since = clock, thread = coroutine.running() })
		return coroutine.yield()
	end,
	delay = function(seconds, callback, ...)
		local values = { ... }
		table.insert(sleepers, { at = clock + seconds, since = clock, thread = coroutine.create(function() callback(unpack(values)) end) })
	end,
	defer = function(callback) callback() end,
}
modules.globals.warn = function(...)
	failed += 1
	print("    WARN", ...)
end
local function pass(seconds)
	local target = clock + seconds
	while clock < target - 1e-6 do
		clock += 0.1
		serverTime += 0.1
		local due = {}
		for index = #sleepers, 1, -1 do
			if sleepers[index].at <= clock + 1e-6 then
				table.insert(due, table.remove(sleepers, index))
			end
		end
		for _, item in due do
			assert(coroutine.resume(item.thread, clock - item.since))
		end
	end
end

-- Stand-ins ---------------------------------------------------------------------------------
local function event()
	local list = {}
	return {
		Connect = function(_, callback) table.insert(list, callback) end,
		Fire = function(_, ...)
			for _, callback in list do
				callback(...)
			end
		end,
	}
end
local root = "src/server/"
modules.scan("src/server", modules.node("Server", modules.starPals, nil))
local server = modules.starPals.Children.Server

local player = { Name = "Tester", RequestStreamAroundAsync = function() end }
local players = { player }
modules.services.Players = { GetPlayers = function() return players end, PlayerRemoving = event() }
modules.services.CollectionService = { GetTagged = function() return {} end, AddTag = function(_, model, tag) model:AddTag(tag) end }
modules.services.RunService = { IsStudio = function() return false end, IsServer = function() return true end, IsClient = function() return false end }
local world = roblox.Instance.new("Folder")
modules.services.Workspace = {
	GetServerTimeNow = function() return serverTime end,
	FindFirstChild = function(_, name) return if name == "World" then world else nil end,
	GetAttribute = function() return nil end,
}
local position: any = nil
local sent, handlers, rules, changed = {}, {}, {}, {}
local busy, reach, syncs, found = false, nil, 0, {}
local place = "pompom_meadow"
local begun, caught, releasing, discovered = event(), event(), event(), event()
local counted
local warped
local profile = {
	stardust = 0, site = "pompom_meadow", stamps = {}, treats = {}, activeTreat = nil,
	space = { photos = {}, holes = {}, races = {} },
	gear = { beamer = 0, scanner = 0, pack = 0, rocket = 0 },
}
local stubs = modules.stubs
stubs[root .. "Ports/NetPort.luau"] = {
	fire = function(_, name, info) table.insert(sent, { name = name, info = info }) end,
	on = function(name, callback) handlers[name] = callback end,
}
stubs[root .. "Services/CatchService.luau"] = {
	addRule = function(rule) table.insert(rules, rule) end,
	isBusy = function() return busy end,
	begun = begun, caught = caught,
}
stubs[root .. "Services/FlightService.luau"] = {
	getPosition = function() return position end,
	warp = function(_, target)
		warped = target
		position = target.Position
		return true
	end,
}
stubs[root .. "Services/HiddenSpotService.luau"] = { discovered = discovered, countFound = function() return 0 end }
stubs[root .. "Services/ProfileOps.luau"] = {
	get = function() return profile end,
	addStardust = function(_, target, amount) target.stardust += amount end,
	changed = function(_, key) changed[key] = (changed[key] or 0) + 1 end,
	releasing = releasing,
}
stubs[root .. "Services/ResidentService.luau"] = { setDiscoveredCount = function(callback) counted = callback end }
stubs[root .. "Services/ShardService.luau"] = {
	setReachCheck = function(check) reach = check end,
	sync = function() syncs += 1 end,
}
local arrived = event()
stubs[root .. "Services/TravelService.luau"] = { arrived = arrived }
stubs[root .. "Services/WorldMap.luau"] = { placeOf = function() return place end, root = function() return {} end }
discovered:Connect(function(_, spot) table.insert(found, spot) end)

local shared = modules.shared.Children
local SpaceZones = modules.import(shared.Config.Children.SpaceZones)
local SpaceRules = modules.import(shared.Logic.Children.SpaceRules)
local Economy = modules.import(shared.Config.Children.Economy)
local SpaceService = modules.import(server.Children.Services.Children.SpaceService)
SpaceService.init()
SpaceService.start()

local function count(kind, name)
	local sum = 0
	for _, message in sent do
		if message.info.kind == kind and (name == nil or message.info.event == name) then
			sum += 1
		end
	end
	return sum
end
local function last(kind)
	for index = #sent, 1, -1 do
		if sent[index].info.kind == kind then
			return sent[index].info
		end
	end
	return nil
end
local function put(at) position = SpaceZones.toWorld(at) end
-- The ship reports every 0.2 s, the service looks every 0.1 s.
local function flyTo(points, speed)
	local at = SpaceZones.toRelative(position)
	for _, target in points do
		while (target - at).Magnitude > 0.01 do
			local way = target - at
			at = if way.Magnitude <= speed * 0.2 then target else at + way.Unit * (speed * 0.2)
			put(at)
			pass(0.2)
		end
	end
end
local function mult() return Economy.worldMult[profile.gear.rocket + 1] end

-- World marks --------------------------------------------------------------------------------
local marks = world.starsea.Marks:GetChildren()
eq(#marks, #SpaceRules.worldMarks(), "every mark is built")
local persistent = 0
for _, model in marks do
	persistent += if model.ModelStreamingMode == roblox.Enum.ModelStreamingMode.Persistent then 1 else 0
end
eq(persistent, #SpaceZones.list + #SpaceZones.gates.list, "zones and gates never stream out")

-- On foot nothing works -------------------------------------------------------------------------
pass(1)
eq(syncs, 0, "no new shards at the start")
eq(handlers["Space.FeedWhale"](player).error, "far", "no feeding on foot")
eq(handlers["Space.Photo"](player, "photo_home").error, "far", "no photo on foot")
eq(handlers["Space.Photo"](player, {}).error, "invalid", "nonsense is refused")
eq(handlers["Space.Wormhole"](player, nil).error, "invalid", "nil is refused")
eq(reach(player, V(0, 0, 0)), nil, "on foot the normal reach counts")

-- Photo ----------------------------------------------------------------------------------------------
place = SpaceZones.siteId
local photo = SpaceZones.photos.list[1]
put(photo.position + V(SpaceZones.photos.range + 200, 0, 0))
pass(1)
eq(syncs, 1, "new shards after taking off")
eq(handlers["Space.Photo"](player, photo.id).error, "far", "photo from too far away")
put(photo.position)
pass(2)
local before = profile.stardust
local reply = handlers["Space.Photo"](player, photo.id)
ok(reply.ok, "photo is taken")
eq(profile.stardust - before, math.floor(SpaceZones.photos.reward * mult() + 0.5), "photo is paid")
eq(handlers["Space.Photo"](player, photo.id).error, "claimed", "photo is paid once")
eq(handlers["Space.Photo"](player, "photo_veil").error, "locked", "photo needs its rocket")

-- Race ---------------------------------------------------------------------------------------------------
local course = SpaceRules.courses.list[1]
local round = table.clone(course.rings)
table.insert(round, course.rings[1])
local cruise = SpaceZones.rockets[1].cruise
put(course.rings[1] - (course.rings[2] - course.rings[1]).Unit * 200)
pass(2)
before = profile.stardust
flyTo(round, cruise)
eq(count("race", "start"), 1, "race starts by itself")
eq(count("race", "ring"), course.race.rings - 1, "every ring is told")
eq(count("race", "finish"), 1, "race ends")
local finish = last("race")
eq(finish.medal, 3, "gold at cruise speed")
eq(profile.stardust - before, math.floor(SpaceZones.races.rules.reward.gold * mult() + 0.5), "gold is paid")
before = profile.stardust
pass(5)
put(course.rings[1] - (course.rings[2] - course.rings[1]).Unit * 200)
pass(2)
flyTo(round, cruise)
eq(count("race", "finish"), 2, "second round ends")
eq(profile.stardust - before, 0, "the same medal is paid once a day")
serverTime += 86400
pass(5)
put(course.rings[1] - (course.rings[2] - course.rings[1]).Unit * 200)
pass(2)
flyTo(round, cruise)
ok(profile.stardust > before, "a new day pays again")
-- Leaving space ends a race.
pass(5)
put(course.rings[1])
pass(0.4)
put(course.rings[1] + V(1, 0, 0))
pass(0.4)
eq(last("race").event, "start", "race runs")
position = nil
pass(0.4)
eq(last("race").event, "lost", "landing ends the race")

position = SpaceZones.toWorld(course.rings[1])
pass(0.4)
put(course.rings[1] + V(1, 0, 0))
pass(5)
put(course.rings[1])
pass(0.4)
eq(last("race").event, "start", "race runs again")
flyTo({ SpaceZones.station.position }, cruise)
eq(last("race").event, "lost", "flying to the station ends the race")
local syncsBefore = syncs
arrived:Fire(player, "pompom_dunes")
place = "pompom_dunes"
pass(1)
eq(syncs, syncsBefore, "a journey with the star map sends no second list")
place = SpaceZones.siteId
pass(1)
eq(syncs, syncsBefore + 1, "but the way up does")

-- Luma ------------------------------------------------------------------------------------------------------
local rule = rules[1]
put((SpaceZones.whaleAt(serverTime)))
pass(0.2)
eq(handlers["Space.FeedWhale"](player).error, "noTreat", "nothing to give")
eq(rule.luck(player, "space_open"), 0, "no luck yet")
profile.treats = { star_candy = 1 }
profile.activeTreat = "star_candy"
ok(handlers["Space.FeedWhale"](player).ok, "Luma eats")
eq(profile.treats.star_candy, 0, "the treat is gone")
eq(profile.activeTreat, nil, "an empty treat is put away")
eq(handlers["Space.FeedWhale"](player).error, "whaleFull", "Luma is full")
position = SpaceZones.toWorld(V(0, 1500, 0))
pass(0.4)
eq(rule.luck(player, "space_open"), SpaceZones.whale.luck, "Luma brings luck")
eq(rule.luck(player, "meadow_pond"), 0, "but only in space")
for index = 1, SpaceZones.whale.catches do
	begun:Fire(player, "space_open")
	caught:Fire(player)
	eq(last("whale").catches, SpaceZones.whale.catches - index, "one catch less")
end
eq(rule.luck(player, "space_open"), 0, "the luck is used up")

-- Shoal --------------------------------------------------------------------------------------------------------
local shoal
while shoal == nil do
	pass(1)
	shoal = SpaceZones.shoalOf(1, serverTime)
end
put(shoal.position)
eq(rule.luck(player, shoal.zone), SpaceZones.shoals.luck, "a shoal brings luck")
local base = { spot = shoal.zone, luck = 0, tiers = { a = 1 }, aliens = {}, list = {} }
for _, id in SpaceZones.spots.byId[shoal.zone].pool do
	base.aliens[id] = 1 / #SpaceZones.spots.byId[shoal.zone].pool
	table.insert(base.list, { alien = id, rarity = "a", chance = base.aliens[id] })
end
local odds = rule.odds(player, shoal.zone, base)
ok(odds.aliens[shoal.alien] > base.aliens[shoal.alien] * 1.2, "its species is more likely")
eq(rule.odds(player, "meadow_pond", base), nil, "odds of the planets stay")

-- Comet ----------------------------------------------------------------------------------------------------------
while SpaceRules.cometPass(serverTime) == nil do
	pass(1)
end
before = profile.stardust
for _ = 1, 100 do
	local comet, ahead = SpaceZones.cometAt(serverTime)
	put(comet - ahead * 100)
	pass(0.2)
end
eq(profile.stardust, before, "dust is not paid drop by drop")
position = nil
pass(0.4)
local base20 = 20 * SpaceZones.comet.dustPerSecond
ok(math.abs(profile.stardust - before - base20 * mult()) <= 1.5 * mult(), `dust of 20 seconds is paid (got {profile.stardust - before})`)
before = profile.stardust
pass(3)
eq(profile.stardust, before, "and paid once")

-- Wormhole ---------------------------------------------------------------------------------------------------------
local hole = SpaceZones.wormholes[1]
put(hole.a)
pass(1)
eq(handlers["Space.Wormhole"](player, hole.id).error, "locked", "wormhole needs its rocket")
eq(next(profile.space.holes), nil, "a small rocket charts nothing")
profile.gear.rocket = hole.minRocket
put(hole.a + V(1, 0, 0))
pass(0.4)
ok(profile.space.holes[hole.id .. ":a"], "first end is known")
eq(handlers["Space.Wormhole"](player, hole.id).error, "locked", "one end is not enough")
put(hole.b)
pass(2)
eq(last("hole").open, true, "wormhole is open")
eq(handlers["Space.Wormhole"](player, "worm_velvet").error, "locked", "not the other one")
busy = true
eq(handlers["Space.Wormhole"](player, hole.id).error, "busy", "not during a catch")
busy = false
ok(handlers["Space.Wormhole"](player, hole.id).ok, "jump")
ok((SpaceZones.toRelative(warped.Position) - hole.a).Magnitude > hole.radius, "comes out next to the other end")
ok((SpaceZones.toRelative(warped.Position) - hole.a).Magnitude < hole.radius * 3, "close to it")
eq(reach(player, SpaceZones.toWorld(hole.b)), false, "the jump is no flown way")

-- Shards along the flown way ----------------------------------------------------------------------------------------
put(V(0, 0, 0))
pass(2)
put(V(10, 0, 0))
pass(0.1)
put(V(300, 0, 0))
pass(0.1)
eq(reach(player, SpaceZones.toWorld(V(150, 20, 0))), true, "a shard on the way counts")
eq(reach(player, SpaceZones.toWorld(V(150, 200, 0))), false, "beside the way it does not")

put(V(3000, 0, 0))
pass(0.1)
eq(reach(player, SpaceZones.toWorld(V(1500, 0, 0))), false, "a jump of the server is no flown way")

-- Lost Moon -----------------------------------------------------------------------------------------------------------
eq(counted(profile, SpaceZones.siteId), 0, "not found yet")
before = profile.stardust
put(SpaceZones.byId.space_lost_moon.center + V(100, 0, 0))
pass(1)
eq(#found, 1, "the Lost Moon is found")
eq(counted(profile, SpaceZones.siteId), 1, "and counted")
ok(profile.stardust > before, "and paid")
put(SpaceZones.byId.space_lost_moon.center + V(110, 0, 0))
pass(1)
eq(#found, 1, "once")
eq(rule.luck(player, "space_lost_moon"), 0, "hidden luck is added by the other service")

-- Leaving the game in the tail --------------------------------------------------------------------------------------------
while SpaceRules.cometPass(serverTime) == nil do
	pass(1)
end
for _ = 1, 50 do
	local comet, ahead = SpaceZones.cometAt(serverTime)
	put(comet - ahead * 100)
	pass(0.2)
end
before = profile.stardust
players = {}
modules.services.Players.PlayerRemoving:Fire(player)
pass(2)
releasing:Fire(player, profile)
ok(profile.stardust > before, "dust is paid before the profile is saved")
before = profile.stardust
releasing:Fire(player, profile)
eq(profile.stardust, before, "only once")

print(`{if failed == 0 then "PASS" else "FAIL"} SpaceService: {passed} ok, {failed} failed`)
process.exit(if failed == 0 then 0 else 1)
