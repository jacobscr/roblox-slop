-- Drowning, lava, storms, climates and shelters with the real HazardService in Lune, without Roblox Studio:
--   lune run tools/test_hazard_service_lune.luau
-- Real: the service, all configs and rules. Stand-ins: terrain made of boxes, upright rays, clock, profiles, other services.
-- It proves who is hurt and when, not how Roblox swims and not that the game runs in Studio.

local process = require("@lune/process")
local roblox = require("@lune/roblox") :: any

local modules = require("./lune_modules")
local V = roblox.Vector3.new
local Instance, CFrame, Enum = roblox.Instance, roblox.CFrame, roblox.Enum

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

-- Clock and loop ---------------------------------------------------------------------
local clock, serverTime = 1000, 1798700400
local sleeper = nil
modules.globals.os = setmetatable({ clock = function() return clock end }, { __index = os })
modules.globals.task = {
	spawn = function(callback, ...)
		assert(coroutine.resume(coroutine.create(callback), ...))
	end,
	wait = function(seconds)
		sleeper = { thread = coroutine.running(), seconds = seconds }
		return coroutine.yield()
	end,
}
modules.globals.warn = function(...)
	failed += 1
	print("    WARN", ...)
end
local function pass(seconds)
	for _ = 1, math.round(seconds / 0.2) do
		clock += 0.2
		serverTime += 0.2
		assert(coroutine.resume(sleeper.thread, 0.2))
	end
end

-- World: boxes of { material, low, high } for upright rays -----------------------------------------
local boxes = {}
local function box(material, low, high)
	table.insert(boxes, { material = material, low = low, high = high })
end
local workspace = Instance.new("DataModel"):GetService("Workspace")
local roof = nil -- a part over the player, from this height
roblox.implementMethod("Workspace", "GetServerTimeNow", function() return serverTime end)
roblox.implementMethod("Workspace", "Raycast", function(_, from, along, params)
	local best = nil
	local function see(y, material)
		local distance = (y - from.Y) * math.sign(along.Y)
		if distance > 0 and distance <= math.abs(along.Y) and (best == nil or distance < best.distance) then
			best = { distance = distance, Position = V(from.X, y, from.Z), Material = material }
		end
	end
	if params.FilterType == Enum.RaycastFilterType.Include then
		for _, item in boxes do
			local over = from.X >= item.low.X and from.X <= item.high.X and from.Z >= item.low.Z and from.Z <= item.high.Z
			local inside = from.Y > item.low.Y and from.Y < item.high.Y
			if over and not inside and not (params.IgnoreWater and item.material == Enum.Material.Water) then
				see(if along.Y > 0 then item.low.Y else item.high.Y, item.material)
			end
		end
	elseif roof then
		see(roof, Enum.Material.Wood)
	end
	return best
end)
roblox.implementMethod("Terrain", "ReadVoxelChannels", function(_, region)
	local middle = region.CFrame.Position
	local share = 0
	for _, item in boxes do
		if item.material == Enum.Material.Water and middle.X >= item.low.X and middle.X <= item.high.X and middle.Z >= item.low.Z and middle.Z <= item.high.Z then
			share = math.max(share, math.clamp(math.min(item.high.Y, middle.Y + 2) - math.max(item.low.Y, middle.Y - 2), 0, 4) / 4)
		end
	end
	return { LiquidOccupancy = { { { share } } } }
end)
modules.globals.RaycastParams = { new = function() return {} end }

local function part(size, at, attributes)
	local made = Instance.new("Part")
	made.Size, made.CFrame, made.Position = size, CFrame.new(at), at -- two separate values in Lune
	for name, value in attributes or {} do
		made:SetAttribute(name, value)
	end
	made.Parent = workspace
	return made
end
local tagged = { HazardLava = {}, HazardClimate = {}, HazardShelter = {} }
modules.services.Workspace = workspace
modules.services.CollectionService = { GetTagged = function(_, tag) return tagged[tag] end }

-- Player -------------------------------------------------------------------------------------------
roblox.implementMethod("Humanoid", "TakeDamage", function(self, amount)
	self.Health = math.max(0, self.Health - amount)
end)
local attributes = {}
local player = { GetAttribute = function(_, name) return attributes[name] end, SetAttribute = function(_, name, value) attributes[name] = value end }
local humanoid, root, head
local function respawn(at)
	local character = Instance.new("Model")
	root, head, humanoid = Instance.new("Part"), Instance.new("Part"), Instance.new("Humanoid")
	root.Name, root.Size, root.Parent = "HumanoidRootPart", V(2, 2, 1), character
	head.Name, head.Size, head.Parent = "Head", V(1, 1, 1), character
	humanoid.MaxHealth, humanoid.Health, humanoid.HipHeight, humanoid.Parent = 100, 100, 2, character
	character.Parent = workspace
	player.Character = character
	root.CFrame, root.Position = CFrame.new(at), at
	head.CFrame, head.Position = CFrame.new(at + V(0, 1.5, 0)), at + V(0, 1.5, 0)
end
local removing = { Connect = function() end }
modules.services.Players = { GetPlayers = function() return { player } end, PlayerRemoving = removing }

modules.scan("src/server", modules.node("Server", modules.starPals, nil))
local import, stubs, path = modules.import, modules.stubs, "src/server/Services/"
local profile = { site = "pompom_meadow", gear = { beamer = 0, scanner = 0, pack = 0, rocket = 0 } }
local flying, night = false, false
local spawnParts = {}
stubs[path .. "ProfileOps.luau"] = { get = function() return profile end }
stubs[path .. "TravelService.luau"] = { isFlying = function() return flying end }
stubs[path .. "ConditionService.luau"] = { now = function() return serverTime end, getState = function() return { night = night } end }
stubs[path .. "WorldMap.luau"] = {
	root = function() return if humanoid.Health > 0 then root else nil end,
	placeOf = function() return profile.site end,
	spawnPart = function(siteId) return spawnParts[siteId] end,
}
local service = import(modules.starPals.Children.Server.Children.Services.Children.HazardService)
local Hazards = import(modules.shared.Children.Config.Children.Hazards)
local deaths = {}
service.died:Connect(function(_, cause) table.insert(deaths, cause) end)

local GRACE = Hazards.graceAfterSpawn
local DRY = V(500, 3, 0)
respawn(DRY)
service.start()

-- Stands at a place for some seconds after the grace time. Answers how many seconds the player lived, or nil.
local function stay(siteId, at, seconds)
	profile.site = siteId
	respawn(at)
	pass(GRACE + 0.2)
	local since = clock
	while clock - since < seconds do
		pass(0.2)
		if humanoid.Health <= 0 then
			return clock - since, deaths[#deaths]
		end
	end
	return nil
end
local function toStorm(siteId) -- the storm begins right after the grace time
	serverTime += Hazards.stormAt(siteId, serverTime).nextIn - GRACE
end

-- Water on Bubble Meadow: surface at 0, bed at -20 ------------------------------------------------
box(Enum.Material.Ground, V(-50, -60, -50), V(50, -20, 50))
box(Enum.Material.Water, V(-50, -20, -50), V(50, 0, 50))
for _, height in { 1, 0.2, -0.5, -1, -2, -2.6 } do -- of the root; the head is 1.5 higher
	eq(stay("pompom_meadow", V(0, height, 0), 40), nil, `swimming at the surface, root at {height}`)
end
eq(attributes.HazardAir, nil, "air is full at the surface")
local time, cause = stay("pompom_meadow", V(0, -8, 0), 60)
ok(time ~= nil and math.abs(time - 26) < 1 and cause == "water", `drowns after about 26 s: {time} {cause}`)
eq(attributes.HazardDiedOf, "water", "the client learns why")
respawn(DRY)
pass(0.4)
ok(attributes.HazardDiedOf == nil and attributes.HazardDanger == nil and humanoid.Health == 100, "a new life starts clean")
respawn(V(0, -8, 0))
pass(GRACE + 10)
ok(attributes.HazardDanger == "water" and attributes.HazardAir < 0.6, "the air goes down")
root.Position, head.Position = V(0, -1, 0), V(0, 0.5, 0)
pass(4)
ok(attributes.HazardAir == nil and attributes.HazardDanger == nil, "one breath fills it")
-- A flooded cave, and one with air under the roof
box(Enum.Material.Rock, V(100, 10, -50), V(200, 40, 50))
box(Enum.Material.Water, V(100, -20, -50), V(200, 10, 50))
time, cause = stay("pompom_meadow", V(150, -8, 0), 60)
eq(cause, "water", "no air in a flooded cave")
box(Enum.Material.Rock, V(300, 14, -50), V(400, 40, 50))
box(Enum.Material.Water, V(300, -20, -50), V(400, 3, 50))
for _, height in { 2.5, 1.5, 1, 0.4 } do
	eq(stay("pompom_meadow", V(350, height, 0), 40), nil, `air under the roof of a cave, root at {height}`)
end
eq(select(2, stay("pompom_meadow", V(350, -8, 0), 60)), "water", "but not at its bottom")

-- Lava: as a part and as terrain -------------------------------------------------------------------
tagged.HazardLava = { part(V(40, 6, 40), V(600, 0, 0)) }
time, cause = stay("pompom_meadow", V(600, 6, 0), 5)
ok(time ~= nil and time < 2 and cause == "lava", `lava kills everywhere: {time} {cause}`)
eq(stay("pompom_meadow", V(600, 12, 0), 5), nil, "a jump over it is fine")
eq(stay("pompom_meadow", V(625, 6, 0), 5), nil, "so is the shore")
box(Enum.Material.CrackedLava, V(700, -10, -50), V(800, 0, 50))
eq(select(2, stay("pompom_dunes", V(750, 3, 0), 5)), "lava", "terrain of lava")

-- Storms ------------------------------------------------------------------------------------------------
eq(stay("pompom_meadow", DRY, 700), nil, "no weather kills on Bubble Meadow")
for _, def in Hazards.storms.list do
	profile.gear.suit = nil
	toStorm(def.site)
	time, cause = stay(def.site, DRY, def.duration)
	ok(time ~= nil and math.abs(time - def.seconds - def.lethal) < 1.5 and cause == def.id, `{def.id} kills in the open: {time} {cause}`)
	roof = 20
	toStorm(def.site)
	eq(stay(def.site, DRY, def.duration), nil, def.id .. " stays outside")
	eq(attributes.HazardExposure, nil, "nothing adds up under a roof")
	roof = 90
	toStorm(def.site)
	ok(stay(def.site, DRY, def.duration) ~= nil, "an island high above is no roof")
	roof = nil
	profile.gear.suit = modules.import(modules.shared.Children.Config.Children.Sites).byId[def.site].rocketTier
	toStorm(def.site)
	eq(stay(def.site, DRY, def.duration), nil, def.id .. " and the right suit")
	ok(attributes.HazardExposure ~= nil, "which was close")
	profile.gear.suit = nil
	tagged.HazardShelter = { part(V(30, 10, 30), DRY) }
	toStorm(def.site)
	eq(stay(def.site, DRY, def.duration), nil, "a marked shelter")
	tagged.HazardShelter = {}
	spawnParts[def.site] = part(V(8, 1, 8), DRY + V(20, -3, 0))
	toStorm(def.site)
	eq(stay(def.site, DRY, def.duration), nil, "nobody dies at the landing place")
	spawnParts[def.site] = nil
	flying = true
	toStorm(def.site)
	eq(stay(def.site, DRY, def.duration), nil, "nor on board")
	flying = false
end

-- Climates ------------------------------------------------------------------------------------------------
serverTime = 1798700400 + 20 -- no storm on the lake for more than three minutes
tagged.HazardClimate = { part(V(60, 40, 60), DRY, { Kind = "cold" }) }
time, cause = stay("glimmer_lake", DRY, 60)
ok(cause == "cold" and math.abs(time - 14) < 1, `bitter cold: {time} {cause}`)
eq(stay("pompom_meadow", DRY, 60), nil, "never on the start site, even if somebody puts it there")
serverTime = 1798700400 + 20
roof = 10
ok(stay("glimmer_lake", DRY, 60) ~= nil, "a roof does not help against the cold")
roof = nil
serverTime = 1798700400 + 20
tagged.HazardClimate[1]:SetAttribute("Seconds", 40)
time = stay("glimmer_lake", DRY, 60)
ok(time ~= nil and math.abs(time - 44) < 1, `its own time: {time}`)
tagged.HazardClimate = { part(V(60, 40, 60), DRY, { Kind = "heat" }) }
serverTime = 1798700400 + 20
ok(stay("pompom_dunes", DRY, 60) ~= nil, "heat by day")
night = true
serverTime = 1798700400 + 20
eq(stay("pompom_dunes", DRY, 60), nil, "but not at night")
night = false
tagged.HazardClimate = { part(V(60, 40, 60), DRY, { Kind = "soup" }) }
serverTime = 1798700400 + 20
eq(stay("pompom_dunes", DRY, 60), nil, "an unknown kind does nothing")

print(`{passed} ok, {failed} failed`)
process.exit(if failed > 0 then 1 else 0)
