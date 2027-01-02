-- Lures in the large grounds with the real CatchService, GroundService and WorldMap in Lune, without Roblox Studio:
--   lune run tools/test_ground_service_lune.luau
-- Real: these three services, all configs and rules, tagged folders in a small world. Stand-ins: the other services,
-- network, profiles, clock, rays. It proves what the server answers, not that the game runs in Studio.

local process = require("@lune/process")
local roblox = require("@lune/roblox") :: any

local modules = require("./lune_modules")
local V = roblox.Vector3.new
local Instance, CFrame = roblox.Instance, roblox.CFrame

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
local clock = 1000
local sleepers = {}
modules.globals.os = setmetatable({
	clock = function() return clock end,
	time = function() return 1798700400 end,
}, { __index = os })
modules.globals.task = {
	spawn = function(callback, ...)
		assert(coroutine.resume(coroutine.create(callback), ...))
	end,
	wait = function(seconds)
		table.insert(sleepers, { at = clock + (seconds or 0), since = clock, thread = coroutine.running() })
		return coroutine.yield()
	end,
}
modules.globals.warn = function(...)
	failed += 1
	print("    WARN", ...)
end
local function pass(seconds)
	local target = clock + seconds
	while clock < target - 1e-6 do
		clock += 0.25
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

-- World: six grounds in two rows along x, 60 studs apart, and one in a cave under the first ----------------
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
local workspace = Instance.new("DataModel"):GetService("Workspace")
roblox.implementMethod("Workspace", "GetServerTimeNow", function() return clock end)
roblox.implementMethod("Workspace", "Raycast", function() return nil end)
modules.globals.RaycastParams = { new = function() return {} end }
local world = Instance.new("Folder")
world.Name, world.Parent = "World", workspace
local site = Instance.new("Folder")
site.Name, site.Parent = "pompom_meadow", world
local tagged = {}
local function ground(id, habitat, x, z, minY)
	local marker = Instance.new("Folder")
	marker.Name = id
	marker:SetAttribute("GroundId", id)
	marker:SetAttribute("HabitatId", habitat)
	marker:SetAttribute("Title", id)
	marker:SetAttribute("Outline", `{x - 20},{z - 12};{x + 20},{z - 12};{x + 20},{z + 12};{x - 20},{z + 12}`)
	marker:SetAttribute("MinY", minY or 0)
	marker:SetAttribute("MaxY", (minY or 0) + 6)
	marker.Parent = site
	table.insert(tagged, marker)
end
ground("grass_1", "meadow", 0, 0)
ground("fields_1", "fields", 60, 0)
ground("lake_1", "lake", 120, 0)
ground("scree_1", "scree", 0, 60)
ground("forest_1", "forest", 60, 60)
ground("brook_1", "brook", 120, 60)
ground("cave_1", "cave", 0, 0, -45)
local zone = Instance.new("Part")
zone.Name, zone.Size, zone.CFrame = "Zone", V(30, 12, 30), CFrame.new(V(-80, 6, 0))
zone.Position = V(-80, 6, 0)
zone:SetAttribute("SpotId", "meadow_flowers")
zone:SetAttribute("Radius", 15)
zone.Parent = site

modules.services.Workspace = workspace
modules.services.CollectionService = {
	GetTagged = function(_, tag) return if tag == "CatchGround" then tagged elseif tag == "CatchSpot" then { zone } else {} end,
	GetInstanceAddedSignal = event,
	GetInstanceRemovedSignal = event,
}
modules.services.HttpService = (function()
	local count = 0
	return { GenerateGUID = function()
		count += 1
		return "id" .. count
	end }
end)()
modules.services.RunService = { IsStudio = function() return true end, IsServer = function() return true end, IsClient = function() return false end }

local function newPlayer(userId)
	local character = Instance.new("Model")
	local root = Instance.new("Part")
	root.Name, root.Parent = "HumanoidRootPart", character
	local humanoid = Instance.new("Humanoid")
	humanoid.Health, humanoid.Parent = 100, character
	character.Parent = workspace
	local player = { UserId = userId, Character = character, CharacterRemoving = event() }
	return player, function(at)
		root.CFrame, root.Position = CFrame.new(at), at -- two separate values in Lune
	end
end
local player, stand = newPlayer(1)
stand(V(0, 5, 0))
local players = { player }
local removing = event()
modules.services.Players = { GetPlayers = function() return players end, PlayerAdded = event(), PlayerRemoving = removing }

-- Stand-ins for services ----------------------------------------------------------------------
modules.scan("src/server", modules.node("Server", modules.starPals, nil))
local server = modules.starPals.Children.Server
local import, stubs, root = modules.import, modules.stubs, "src/server/"
local handlers, sent = {}, {}
local profiles = {}
local flying = {}
stubs[root .. "Ports/NetPort.luau"] = {
	fire = function(_, name, info) table.insert(sent, { name = name, info = info }) end,
	on = function(name, callback) handlers[name] = callback end,
}
stubs[root .. "Services/ProfileOps.luau"] = {
	get = function(who) return profiles[who] end,
	changed = function() end,
	addStardust = function(_, profile, amount) profile.stardust += amount end,
	addTreat = function(_, profile, id, count) profile.treats[id] = (profile.treats[id] or 0) + count end,
	releasing = event(), ready = event(),
}
stubs[root .. "Services/ConditionService.luau"] = { getContext = function() return { night = false, weather = nil } end }
stubs[root .. "Services/InventoryService.luau"] = {
	isFull = function() return false end,
	add = function(_, profile, caught) table.insert(profile.backpack, caught) end,
}
stubs[root .. "Services/TravelService.luau"] = { isFlying = function(who) return flying[who] == true end, departing = event(), arrived = event() }
stubs[root .. "Services/DataService.luau"] = { requested = event() }

-- No rays here: every place is open and as high as the lower edge of its ground.
stubs["src/shared/Footing.luau"] = { find = function(area, x, z) return V(x, area.minY, z), true end }

local Defaults = import(modules.shared.Children.Logic.Children.Defaults)
local Grounds = import(modules.shared.Children.Config.Children.Grounds)
profiles[player] = Defaults.profile()
profiles[player].stats.catches = 10 -- not the plain first catch
profiles[player].index.tuftle = { n = 9, best = "normal" } -- well known, so it is a quick catch

local WorldMap = import(server.Children.Services.Children.WorldMap)
local CatchService = import(server.Children.Services.Children.CatchService)
local GroundService = import(server.Children.Services.Children.GroundService)
CatchService.init()
GroundService.init()
CatchService.start()
GroundService.start()
local lastPlace, lastInfo
CatchService.begun:Connect(function(_, _, place) lastPlace = place end)
CatchService.caught:Connect(function(_, info) lastInfo = info end)

local function begin(...)
	return handlers["Catch.Begin"](player, ...)
end
local function stop(reply)
	handlers["Catch.Finish"](player, reply.token, {})
	pass(30) -- past the stretch against rerolls
end
-- Catches with the quick beam, whatever it is.
local function catch(reply)
	pass(reply.lureTime + 2)
	return handlers["Catch.Quick"](player, reply.token)
end

-- Grounds ------------------------------------------------------------------------------------------
eq(#WorldMap.grounds("pompom_meadow"), 7, "all tagged folders are read")
stand(V(0, 5, 0))
pass(1.5)
local traces = GroundService.getTraces("pompom_meadow")
eq(#traces, 5, "five traces on a small site")
local seen = {}
for _, trace in traces do
	ok(not seen[trace.ground], "one trace per ground")
	seen[trace.ground] = true
end
ok(#sent > 0 and sent[#sent].name == "Trace.State" and #sent[#sent].info.list == 5, "the client is told")

-- No traces from here on, until they are wanted.
CatchService.setTraces(function() return {} end)
local reply = begin("ground", { 1, 0 })
ok(reply.ok, "lure in the grass")
eq(reply.spot, "meadow_grass", "the server names the habitat")
eq(reply.ground, "grass_1", "and the ground")
ok(reply.point.X > 5 and reply.point.X < 20, "the point lies ahead")
ok(reply.fresh and reply.trace == nil, "first visit is fresh")
ok(lastPlace ~= nil and lastPlace.ground.id == "grass_1", "begun carries the place")
eq(begin("ground", { 1, 0 }).error, "busy", "one catch at a time")
stop(reply)

reply = begin("ground", { 0, -1 })
ok(reply.ok and reply.point.Z >= -12 and reply.point.Z < 0, "never past the edge")
stop(reply)
stand(V(0, -37, 0))
reply = begin("ground", { 1, 0 })
eq(reply.ground, "cave_1", "the cave under the grass")
stop(reply)

stand(V(30, 5, 0)) -- on the way between two grounds
reply = begin("ground", { -1, 0 })
eq(reply.ground, "grass_1", "looking at the grass")
stop(reply)
reply = begin("ground", { 1, 0 })
eq(reply.ground, "fields_1", "looking at the fields")
stop(reply)

-- Refusals.
eq(begin("ground", { 0, -1 }).error, "noGround", "nothing in that direction")
eq(begin("ground").error, "invalid", "no direction")
eq(begin("ground", { 0, 0 }).error, "invalid", "no length")
eq(begin("ground", { 0 / 0, 1 }).error, "invalid", "not a number")
eq(begin("ground", { "1", 2 } :: any).error, "invalid", "text")
eq(begin("meadow_grass").error, "invalid", "a habitat can not be asked for by name")
eq(begin("meadow_grass", { 1, 0 }).error, "invalid", "not with a direction either")
eq(begin("nowhere").error, "invalid", "unknown spot")
stand(V(400, 5, 400))
eq(begin("ground", { 1, 0 }).error, "noGround", "far from everything")
stand(V(0, 80, 0))
eq(begin("ground", { 1, 0 }).error, "noGround", "high above")
stand(V(0, 5, 0))
flying[player] = true
eq(begin("ground", { 1, 0 }).error, "flying", "while travelling")
flying[player] = nil
CatchService.setPlaceCheck(function() return false end)
eq(begin("ground", { 1, 0 }).error, "noGround", "out of a ship")
CatchService.setPlaceCheck(function() return nil end)
profiles[player].site = "pompom_dunes"
eq(begin("ground", { 1, 0 }).error, "noGround", "another site")
profiles[player].site = "pompom_meadow"

-- Single places still work as before.
stand(V(-80, 5, 0))
reply = begin("meadow_flowers")
ok(reply.ok and reply.spot == "meadow_flowers" and reply.ground == nil and not reply.fresh, "a single place")
stop(reply)
stand(V(0, 5, 0))
eq(begin("meadow_flowers").error, "far", "too far from it")

-- Fresh ground: three catches, then not, then again after the pause.
for count = 1, 4 do
	CatchService.forceNext(player, "tuftle")
	reply = begin("ground", { 1, 0 })
	eq(reply.fresh, count <= Grounds.fresh.catches, `catch {count} in a row`)
	ok(catch(reply).ok, "caught")
	eq(lastInfo.place.ground.id, "grass_1", "caught carries the place")
end
pass(Grounds.fresh.pause)
reply = begin("ground", { 1, 0 })
ok(reply.fresh, "fresh again after the pause")
stop(reply)

-- Traces: half the waiting time, gone after three catches, back in another ground.
CatchService.setTraces(GroundService.getTraces)
local function atTrace()
	for _, trace in GroundService.getTraces("pompom_meadow") do
		if trace.ground == "grass_1" then
			return trace
		end
	end
	return nil
end
local id = GroundService.force(player, "pompom_meadow")
ok(id ~= nil and atTrace() ~= nil, "forced trace in the nearest ground")
local function throwAt(trace)
	stand(trace.position + V(-10, 3, 0))
	return begin("ground", { 1, 0 })
end
local sum, count = 0, 0
for _ = 1, 40 do
	GroundService.force(player, "pompom_meadow")
	reply = throwAt(atTrace())
	ok(reply.ok and reply.trace ~= nil, "the throw goes to the trace")
	sum += reply.lureTime
	count += 1
	stop(reply)
	stand(V(0, 5, 0))
end
ok(sum / count < 6, `mean waiting time at a trace is {sum / count}`)
GroundService.force(player, "pompom_meadow")
local first = (atTrace() :: any).id
for _ = 1, Grounds.trace.catches do
	CatchService.forceNext(player, "tuftle")
	reply = throwAt(atTrace())
	eq(reply.trace, first, "same trace")
	ok(catch(reply).ok, "caught at the trace")
end
ok(atTrace() == nil, "gone after three catches, and not back in the same ground")
eq(#GroundService.getTraces("pompom_meadow"), 5, "back elsewhere")
local before = {}
for _, trace in GroundService.getTraces("pompom_meadow") do
	before[trace.id] = true
end
pass(Grounds.trace.duration + 2)
for _, trace in GroundService.getTraces("pompom_meadow") do
	ok(not before[trace.id], "none lives longer than two minutes")
end

-- Coming out of the cover, and the second chance -----------------------------------------------------
CatchService.setTraces(function() return {} end)
local LureSim = import(modules.shared.Children.Logic.Children.LureSim)
local CatchSim = import(modules.shared.Children.Logic.Children.CatchSim)
local Economy = import(modules.shared.Children.Config.Children.Economy)
local Aliens = import(modules.shared.Children.Config.Children.Aliens)
local function speciesOf(rarity)
	for _, alien in Aliens.list do
		if alien.rarity == rarity then
			return alien.id
		end
	end
	error("no alien is " .. rarity)
end
local function finish(reply, inputs, taps)
	return handlers["Catch.Finish"](player, reply.token, inputs, taps)
end
-- Shines on and never lets go; startles everything above uncommon.
local function scareOff(reply)
	local result = CatchSim.evaluate(reply.plan, { 0 })
	ok(result.fled, "holding on startles it")
	pass(reply.lureTime + result.finishTime + 0.5)
	return finish(reply, { 0 })
end

stand(V(0, 5, 0))
pass(60)
CatchService.forceNext(player, "tuftle")
reply = begin("ground", { 1, 0 })
local taps = {}
for _, beat in reply.lure.beats do
	table.insert(taps, beat + 0.2)
end
local sooner = LureSim.evaluate(reply.lure, taps)
ok(sooner < reply.lureTime, "taps bring it sooner")
pass(sooner + Economy.quickCatch.time + 0.25)
ok(handlers["Catch.Quick"](player, reply.token, taps).ok, "the server plays the taps again")
CatchService.forceNext(player, "tuftle")
reply = begin("ground", { 1, 0 })
pass(0.5)
ok(not handlers["Catch.Quick"](player, reply.token, { 0.1, 0.2, 0.3 }).ok, "taps that mean nothing save no time")
stop(reply)

local epic = speciesOf("epic")
profiles[player].gear.beamer = 0
pass(60)
CatchService.forceNext(player, epic, "big")
reply = begin("ground", { 1, 0 })
ok(reply.ok and not reply.again, "met for the first time")
eq(reply.plan.gap, 2, "the lamp is two levels too small")
local lostReply = scareOff(reply)
ok(lostReply.fled and lostReply.hiding ~= nil, "it hides")
eq(lostReply.hiding.key, "grass_1", "in the same ground")
eq(lostReply.hiding.tries, 1, "for one more try")
stand(V(60, 5, 0))
reply = begin("ground", { 1, 0 })
ok(reply.ground == "fields_1" and not reply.again, "not in another ground")
stop(reply)
stand(V(0, 5, 0))
if reply.rarity ~= "rare" and reply.rarity ~= "epic" and reply.rarity ~= "legendary" and reply.rarity ~= "mythic" then
	profiles[player].gear.beamer = 2 -- went and bought a better lamp
	reply = begin("ground", { 1, 0 })
	ok(reply.again == true and reply.shape == epic, "the next throw there brings it again")
	eq(reply.plan.gap, 0, "and now the lamp suits it")
	stop(reply) -- nobody shone: costs no try
	reply = begin("ground", { 1, 0 })
	ok(reply.again == true, "still there after going away")
	local good = CatchSim.evaluate(reply.plan, {})
	ok(good.fled, "doing nothing loses it")
	local inputs = {}
	for _, segment in reply.plan.segments do
		if segment.mood == "curious" then
			table.insert(inputs, segment.start)
			table.insert(inputs, segment.stop - 0.1)
		end
	end
	local result = CatchSim.evaluate(reply.plan, inputs)
	ok(result.success, "won with good timing")
	pass(reply.lureTime + result.finishTime + 0.5)
	local won = finish(reply, inputs)
	ok(won.ok and won.caught.a == epic and won.caught.z == "big", "the very same one")
	reply = begin("ground", { 1, 0 })
	ok(not reply.again, "and then it is gone")
	stop(reply)
end
CatchService.forceNext(player, epic)
profiles[player].gear.beamer = 0
reply = begin("ground", { 1, 0 })
scareOff(reply)
pass(Economy.secondChance.seconds + 1)
reply = begin("ground", { 1, 0 })
ok(not reply.again, "after ten minutes it has left")
stop(reply)
CatchService.forceNext(player, epic)
scareOff(begin("ground", { 1, 0 }))
pass(30)
lostReply = scareOff(begin("ground", { 1, 0 }))
ok(lostReply.hiding == nil, "a second flight is the last one")

players = {}
pass(2)
eq(#GroundService.getTraces("pompom_meadow"), 0, "nothing moves on an empty site")

-- Sign stones: read on the spot by who knows the species, then the called one comes until it is caught.
local stone = Instance.new("Part")
stone.Name, stone.Position = "Stone", V(0, 5, 90)
stone:SetAttribute("StoneId", "meadow_3")
stone.Parent = site
local plainTagged = modules.services.CollectionService.GetTagged
modules.services.CollectionService.GetTagged = function(self, tag)
	return if tag == "SignStone" then { stone } else plainTagged(self, tag)
end
players = { player }
local SignStoneService = import(server.Children.Services.Children.SignStoneService)
SignStoneService.init()
SignStoneService.start()
CatchService.setTraces(function() return {} end)
local profile = profiles[player]
profile.index.glubbin, profile.index.noctulip, profile.index.pearlo = nil, nil, nil
stand(V(0, 5, 80))
pass(1)
eq(profile.stones.meadow_3, nil, "nobody reads signs they do not know")
for _, alienId in { "glubbin", "noctulip", "pearlo" } do
	profile.index[alienId] = { n = 1, best = "normal" }
end
stand(V(0, 5, 0))
pass(1)
eq(profile.stones.meadow_3, nil, "not from afar")
stand(V(0, 5, 80))
pass(1)
eq(profile.stones.meadow_3, 1, "read")
local told = false
for _, item in sent do
	told = told or item.name == "Stone.Read"
end
ok(told, "the client is told")
stand(V(0, 5, 60))
for _ = 1, 2 do
	reply = begin("ground", { 1, 0 })
	eq(reply.spot, "meadow_scree", "in the scree")
	eq(reply.shape, "solmellow", "the called one comes, also after it was lost")
	stop(reply)
end
CatchService.caught:Fire(player, { caught = { a = "solmellow" } })
eq(profile.stones.meadow_3, 2, "the call is answered")

print(`SUMMARY {passed} ok, {failed} failed`)
print(if failed == 0 then "PASS" else "FAIL")
process.exit(if failed == 0 then 0 else 1)
