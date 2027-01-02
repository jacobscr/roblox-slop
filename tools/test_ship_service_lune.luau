-- Ships that are not made for a place, with the real FlightService and TravelService in Lune, without Roblox Studio:
--   lune run tools/test_ship_service_lune.luau
-- Real: both services, all configs and rules. Stand-ins: instances, physics, clock, profiles, remotes.
-- It proves what the server allows and where the player ends up, not how it flies and not that the game runs in Studio.

local process = require("@lune/process")
local roblox = require("@lune/roblox") :: any

local modules = require("./lune_modules")
local V, CF = roblox.Vector3.new, roblox.CFrame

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

-- Clock and threads --------------------------------------------------------------------
local clock = 1000
local sleepers = {}
local function resume(thread, ...)
	local good, problem = coroutine.resume(thread, ...)
	if not good then
		failed += 1
		print("    ERROR " .. tostring(problem) .. "\n" .. debug.traceback(thread))
	end
end
local function start(callback, ...)
	resume(if type(callback) == "thread" then callback else coroutine.create(callback), ...)
end
modules.globals.os = setmetatable({ clock = function() return clock end }, { __index = os })
modules.globals.task = {
	spawn = start,
	defer = start,
	wait = function(seconds)
		table.insert(sleepers, { thread = coroutine.running(), since = clock, at = clock + math.max(seconds or 0, 0.05) })
		return coroutine.yield()
	end,
}
modules.globals.warn = function(...)
	local text = table.concat({ ... }, " ")
	if not string.find(text, "using the grey one") then
		failed += 1
		print("    WARN", text)
	end
end
local each = nil -- called every step, moves the ship like a client
local function pass(seconds)
	for _ = 1, math.round(seconds / 0.05) do
		clock += 0.05
		if each then
			each(0.05)
		end
		local due = {}
		for index = #sleepers, 1, -1 do
			if sleepers[index].at <= clock + 1e-6 then
				table.insert(due, 1, table.remove(sleepers, index))
			end
		end
		for _, sleeper in due do
			resume(sleeper.thread, clock - sleeper.since)
		end
	end
end

-- Instances: one kind of thing that answers what the services ask ---------------------------
local function event()
	local handlers = {}
	return {
		Connect = function(_, handler)
			table.insert(handlers, handler)
			return { Disconnect = function() end }
		end,
		fire = function(...)
			for _, handler in handlers do
				start(handler, ...)
			end
		end,
	}
end
local PARTS = { Part = true, MeshPart = true, SpawnLocation = true }
local Thing = {}
local function thing(class)
	return setmetatable({
		DescendantAdded = event(), ClassName = class, Name = class, kids = {}, tags = {}, CFrame = CF.new(), Size = V(1, 1, 1), AssemblyMass = 10,
		AssemblyLinearVelocity = V(0, 0, 0), AssemblyAngularVelocity = V(0, 0, 0), Anchored = false,
	}, Thing)
end
local methods = {}
function Thing.__index(self, key)
	if key == "Position" then
		return self.CFrame.Position
	elseif key == "Parent" then
		return rawget(self, "parent")
	elseif key == "WorldCFrame" then
		return self.parent.CFrame * self.CFrame
	end
	return methods[key]
end
function Thing.__newindex(self, key, value)
	if key == "Parent" then
		local old = rawget(self, "parent")
		if old then
			table.remove(old.kids, table.find(old.kids, self))
		end
		rawset(self, "parent", value)
		if value then
			table.insert(value.kids, self)
		end
	elseif key == "Position" then
		self.CFrame = CF.new(value)
	else
		rawset(self, key, value)
	end
end
function methods.IsA(self, class)
	return self.ClassName == class or (class == "BasePart" and PARTS[self.ClassName] == true)
end
function methods.GetAttribute(self, name) return self.tags[name] end
function methods.SetAttribute(self, name, value) self.tags[name] = value end
function methods.GetChildren(self) return table.clone(self.kids) end
function methods.GetDescendants(self)
	local list = {}
	for _, kid in self.kids do
		table.insert(list, kid)
		table.move(kid:GetDescendants(), 1, #kid:GetDescendants(), #list + 1, list)
	end
	return list
end
function methods.FindFirstChild(self, name, deep)
	for _, kid in if deep then self:GetDescendants() else self.kids do
		if kid.Name == name then
			return kid
		end
	end
	return nil
end
function methods.FindFirstChildOfClass(self, class)
	for _, kid in self.kids do
		if kid.ClassName == class then
			return kid
		end
	end
	return nil
end
methods.WaitForChild = methods.FindFirstChild
function methods.IsDescendantOf(self, other)
	local node = self.Parent
	while node do
		if node == other then
			return true
		end
		node = node.Parent
	end
	return false
end
function methods.Destroy(self) self.Parent = nil end
function methods.GetPivot(self) return self.PrimaryPart.CFrame end
function methods.PivotTo(self, target)
	local from = self:GetPivot()
	for _, item in self:GetDescendants() do
		if item:IsA("BasePart") then
			item.CFrame = target * from:ToObjectSpace(item.CFrame)
		end
	end
end
function methods.GetConnectedParts(self) return {} end
function methods.CanSetNetworkOwnership() return true end
function methods.SetNetworkOwner() end
modules.globals.Instance = { new = thing }
modules.globals.RaycastParams = { new = function() return {} end }

local workspace = thing("Workspace")
workspace.Gravity = 196
workspace.Raycast = function() return nil end
workspace:SetAttribute("SP_AllSitesOpen", true)
local tagged = { LandingGate = {}, LandingPad = {}, SpaceZone = {}, SpaceSpot = {} }
modules.services.Workspace = workspace
modules.services.ServerStorage = thing("ServerStorage")
modules.services.RunService = { IsStudio = function() return true end, IsServer = function() return true end, IsClient = function() return false end }
modules.services.CollectionService = {
	GetTagged = function(_, tag) return tagged[tag] or {} end,
	GetInstanceAddedSignal = event,
	GetInstanceRemovedSignal = event,
}
modules.services.PhysicsService = {
	IsCollisionGroupRegistered = function() return true end,
	CollisionGroupSetCollidable = function() end,
}

-- World --------------------------------------------------------------------------------------
modules.scan("src/server", modules.node("Server", modules.starPals, nil))
local import, stubs, path = modules.import, modules.stubs, "src/server/Services/"
local function config(name) return import(modules.shared.Children.Config.Children[name]) end
local Flight, Sites = config("Flight"), config("Sites")
local sites = {}
local function put(tag, name, attributes, at)
	local made = thing("Part")
	made.Name, made.CFrame = name, CF.new(at)
	for key, value in attributes do
		made:SetAttribute(key, value)
	end
	made.Parent = workspace
	if tag then
		table.insert(tagged[tag], made)
	end
	return made
end
local number = 0
for _, site in Sites.list do
	if site.id == Flight.space.siteId then
		continue
	end
	number += 1
	put("LandingGate", "Gate", { SiteId = site.id, Radius = 60, MinRocket = site.rocketTier }, Flight.space.center + V(number * 800 - 2000, 0, 0))
	put("LandingPad", "Pad", { SiteId = site.id, PadId = "pad_1" }, site.origin + V(80, 10, 0))
	sites[site.id] = put(nil, "Spawn", {}, site.origin + V(0, 10, 0))
end
put("LandingPad", "Pad", { SiteId = Flight.space.siteId, PadId = "station_1" }, Flight.space.center)

-- Player ---------------------------------------------------------------------------------------
local player = thing("Player")
player.UserId, player.Name = 7, "Tester"
player.CharacterAdded, player.CharacterRemoving = event(), event()
player.AddReplicationFocus, player.RemoveReplicationFocus = function() end, function() end
player.RequestStreamAroundAsync = function() end
local function newCharacter()
	local character, root, humanoid = thing("Model"), thing("Part"), thing("Humanoid")
	root.Name, humanoid.Died = "HumanoidRootPart", event()
	root.Parent, humanoid.Parent, character.Parent = character, character, workspace
	character.PrimaryPart = root
	player.Character = character
	return root
end
local root = newCharacter()
local players = thing("Players")
player.Parent = players
players.GetPlayers = function() return { player } end
players.PlayerAdded, players.PlayerRemoving = event(), event()
modules.services.Players = players

local Signal = import(modules.shared.Children.Signal)
local profile = { site = "pompom_meadow", landed = { pompom_meadow = true }, gear = { beamer = 0, scanner = 0, pack = 0, rocket = 0 } }
local remotes, sent = {}, {}
local ready, releasing = Signal.new(), Signal.new()
stubs["src/server/Ports/NetPort.luau"] = {
	on = function(name, handler) remotes[name] = handler end,
	fire = function(_, name, data) table.insert(sent, { name = name, data = data }) end,
}
stubs[path .. "CatchService.luau"] = { isBusy = function() return false end, setPlaceCheck = function() end }
stubs[path .. "GearService.luau"] = { bought = Signal.new() }
stubs[path .. "ProfileOps.luau"] = { get = function() return profile end, changed = function() end, ready = ready, releasing = releasing }
stubs[path .. "WorldMap.luau"] = {
	root = function() return player.Character and player.Character.PrimaryPart end,
	siteFolder = function(id) return sites[id] end,
	spawnPart = function(id) return sites[id] end,
	placeOf = function() return profile.site end,
}
local services = modules.starPals.Children.Server.Children.Services.Children
local travel, flight = import(services.TravelService), import(services.FlightService)
travel.init()
flight.init()
travel.start()
flight.start()
local arrivals = {}
travel.arrived:Connect(function(_, siteId) table.insert(arrivals, siteId) end)

local function call(name, ...)
	local answer = nil
	local arguments = table.pack(...)
	start(function()
		answer = remotes[name](player, table.unpack(arguments, 1, arguments.n))
	end)
	for _ = 1, 400 do
		if answer then
			break
		end
		pass(0.05)
	end
	return answer or { ok = false, error = "no answer" }
end
local function ship()
	local folder = workspace:FindFirstChild(Flight.folder)
	return folder:FindFirstChild("Rocket_7") and folder:FindFirstChild("Rocket_7").PrimaryPart
end
local function flyTo(target, speed) -- straight, like a client that steers
	each = function(seconds)
		local hull = ship()
		if hull == nil then
			each = nil
			return
		end
		local way = target - hull.Position
		local step = speed * seconds
		if way.Magnitude <= step then
			hull.CFrame = CF.new(target)
			each = nil
		else
			hull.CFrame = CF.new(hull.Position + way.Unit * step)
		end
	end
	local since = clock
	while each and clock - since < 120 do
		pass(0.05)
	end
	pass(0.3)
end
local function strain() return player:GetAttribute(Flight.strain.attribute) end
local function origin(siteId) return Sites.byId[siteId].origin end
local function lastReason()
	return if #sent > 0 then sent[#sent].data.reason else nil
end
local function gateOf(siteId)
	for _, gate in tagged.LandingGate do
		if gate:GetAttribute("SiteId") == siteId then
			return gate.Position
		end
	end
	return nil
end
local function takeOff(siteId) -- from the pad of a site up into space
	player.Character.PrimaryPart.CFrame = CF.new(origin(siteId) + V(80, 13, 0))
	pass(Flight.check.boardCooldown + 0.1)
	local answer = call("Flight.Board", "pad_1")
	ok(answer.ok, `boards at {siteId}: {answer.error}`)
	flyTo(origin(siteId) + V(80, 830, 0), 75)
	answer = call("Flight.Exit")
	ok(answer.ok, `leaves {siteId}: {answer.error}`)
	pass(Flight.entry.cooldown + 0.1)
end
local function enter(siteId)
	ship().CFrame = CF.new(gateOf(siteId)) -- the way there is not the point here
	flight.warp(player, CF.new(gateOf(siteId)))
	return call("Flight.Enter", siteId)
end
local DUNES, MEADOW = "pompom_dunes", "pompom_meadow"

-- The star map never leads into trouble, and never names a price.
eq(call("Travel.Go", DUNES).error, "ship", "star map with the first ship")
profile.gear.rocket = 1
ok(call("Travel.Go", DUNES).ok and profile.site == DUNES, "star map with the heat shield")
pass(5)
ok(call("Travel.Go", MEADOW).ok, "and back")
profile.gear.rocket = 0
pass(5)

-- Straight down: lands, one part short.
takeOff(MEADOW)
eq(strain(), nil, "no strain at home")
ok(enter(DUNES).ok, "the gate lets everybody in")
pass(0.5)
eq(strain(), 0, "above the clouds nothing happens, but the player is told")
eq(profile.site, DUNES, "light and weather are those of the dunes")
flyTo(origin(DUNES) + V(80, 20, 0), 55)
ok(strain() > 0.3 and strain() < 1, `a straight dive strains the hull but holds: {strain()}`)
local landed = call("Flight.Land", "pad_1")
ok(landed.ok and landed.first, `lands on the dunes: {landed.error}`)
eq(strain(), nil, "mended on the ground")
ok(profile.site == DUNES and profile.landed[DUNES], "it counts")
ok(call("Flight.Leave").ok, "gets out")
pass(0.5)

-- Coming back later: whoever landed may stay. Whoever did not starts at home.
ready:Fire(player, profile)
pass(1.5)
eq(profile.site, DUNES, "wakes up where the ship stands")
profile.landed[DUNES] = nil
ready:Fire(player, profile)
pass(1.5)
eq(profile.site, MEADOW, "never landed there: wakes up at home")

-- From the dunes back to space with the small ship: possible. Autopilot back in: no.
profile.site, profile.landed[DUNES] = DUNES, true
takeOff(DUNES)
eq(strain(), nil, "no strain in space")
eq(call("Flight.Autopilot", DUNES).error, "ship", "no autopilot without the part")
ok(call("Flight.Autopilot", MEADOW).ok, "autopilot home")
ok(call("Flight.Home").landed and profile.site == MEADOW, "home")
call("Flight.Leave")

-- Too slow: the hull gives in, the client brings the ship home.
takeOff(MEADOW)
enter(DUNES)
flyTo(origin(DUNES) + V(80, 400, 0), 55)
sent = {}
pass(Flight.strain.hold[1])
eq(lastReason(), "strained", "the client is told")
eq(call("Flight.Land", "pad_1").ok, false, "a broken ship does not land")
local home = call("Flight.Home")
ok(home.ok and home.landed and home.site == MEADOW and profile.site == MEADOW, `brought back to where it came from: {home.site}`)
eq(strain(), nil, "mended at home")
eq(arrivals[#arrivals], MEADOW, "the other services know")
call("Flight.Leave")

-- The home button is no way around the dive.
profile.landed[DUNES] = nil
takeOff(MEADOW)
enter(DUNES)
pass(1)
eq(call("Flight.Home").site, MEADOW, "home means home")
eq(profile.landed[DUNES], nil, "not landed")
call("Flight.Leave")

-- A client that never answers is put on foot at home.
takeOff(MEADOW)
enter(DUNES)
flyTo(origin(DUNES) + V(80, 400, 0), 55)
pass(Flight.strain.hold[1] + Flight.strain.backstop + 2)
eq(flight.getMode(player), nil, "flight over")
eq(profile.site, MEADOW, "saved at home")
ok((player.Character.PrimaryPart.Position - sites[MEADOW].Position).Magnitude < 20, "stands at home")
eq(arrivals[#arrivals], MEADOW, "arrived at home")

-- Above the clouds the hull recovers, and back in space the ship belongs home.
takeOff(MEADOW)
enter(DUNES)
flyTo(origin(DUNES) + V(80, 450, 0), 55)
local before = strain()
flyTo(origin(DUNES) + V(80, 840, 0), 75)
pass(1)
ok(before > 0.1 and strain() < before, `recovers: {before} {strain()}`)
pass(1)
ok(call("Flight.Exit").ok and profile.site == MEADOW, "turned back: saved at home")

-- Two parts short: nobody gets down. Leaving the game on the way saves home.
pass(2)
ok(enter("glimmer_hollow").ok, "crystal hollow with the first ship")
flyTo(origin("glimmer_hollow") + V(80, 20, 0), 55)
ok(strain() == nil or strain() >= 1, "gives in long before the ground")
pass(8)
eq(profile.site, MEADOW, "home again")
takeOff(MEADOW)
enter(DUNES)
releasing:Fire(player, profile)
eq(profile.site, MEADOW, "what gets saved is home")
eq(flight.getMode(player), nil, "flight over when leaving")

-- The right ship: nothing of all this.
profile.gear.rocket = 1
takeOff(MEADOW)
ok(enter(DUNES).ok, "with the heat shield")
flyTo(origin(DUNES) + V(80, 300, 0), 60)
pass(30)
eq(strain(), nil, "holds forever")
eq(call("Flight.Home").site, DUNES, "belongs here from the first moment")

-- "Opens soon" stays closed for every ship.
workspace:SetAttribute("SP_AllSitesOpen", nil)
call("Flight.Leave")
profile.site = MEADOW
takeOff(MEADOW)
if Sites.byId[DUNES].open == false then
	eq(enter(DUNES).error, "closed", "not built yet")
	eq(call("Flight.Autopilot", DUNES).error, "closed", "not built yet, autopilot")
end

print(`SUMMARY ship service: {passed} ok, {failed} failed`)
process.exit(if failed > 0 then 1 else 0)
