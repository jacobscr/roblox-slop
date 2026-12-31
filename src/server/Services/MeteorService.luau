--!strict
-- Meteor showers: about every 15 minutes harmless meteors land in one district of a site and leave star shards.
-- The clock is the global server time, so the sites take turns and every server has the same schedule.
-- There is no remote from the client.
--
-- HOOK for ShardService: MeteorService.onImpact:Connect(function(siteId, position, shardCount) ... end)
-- fires once per impact, at the moment it lands; position is the point on the ground. init() connects it to
-- ShardService.spawnCluster(siteId, position, count) by itself. Without such a function, touching the glow
-- of an impact pays a little Stardust instead.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Sites = require(Shared.Config.Sites)
local WorldEvents = require(Shared.Config.WorldEvents)
local Net = require(Shared.Net)
local Sighting = require(Shared.Logic.Sighting)
local Stats = require(Shared.Logic.Stats)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local DataService = require(script.Parent.DataService)
local ProfileOps = require(script.Parent.ProfileOps)
local SightingService = require(script.Parent.SightingService)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

local CONFIG = WorldEvents.meteor
local STATE = "Meteor.State"
local COLLECTED = "Meteor.Collected"
local STEP_SECONDS = 0.25

type Impact = {
	at: number, -- server time
	position: Vector3,
	shards: number,
	landed: boolean,
	taken: { [number]: boolean }, -- by user id, so rejoining does not pay again
}
type Shower = {
	id: number,
	site: string,
	district: string,
	center: Vector3,
	startsAt: number,
	endsAt: number, -- last impact
	glow: number, -- seconds an impact keeps glowing
	impacts: { Impact },
}

local MeteorService = {}

local onImpact: Signal.Signal<string, Vector3, number> = Signal.new() -- siteId, position, shardCount
local warnedSignal: Signal.Signal<string, string> = Signal.new() -- siteId, district; 20 s before the first impact
local endedSignal: Signal.Signal<string> = Signal.new() -- siteId
MeteorService.onImpact = onImpact
MeteorService.warned = warnedSignal
MeteorService.ended = endedSignal

local rng = Random.new()
local showers: { [string]: Shower } = {}
local lastCycle: { [string]: number } = {}
local nextId = 0
local touchPays = true -- until connectShards() finds a ShardService
local warnedOnce: { [string]: boolean } = {}

local function warnOnce(key: string, message: string)
	if not warnedOnce[key] then
		warnedOnce[key] = true
		warn("[StarPals] MeteorService: " .. message)
	end
end

-- Messages -------------------------------------------------------------------

local function send(player: Player, shower: Shower)
	local impacts: { any } = {}
	local taken: { number } = {}
	for index, impact in shower.impacts do
		table.insert(impacts, { at = impact.at, position = impact.position, shards = impact.shards })
		if impact.taken[player.UserId] then
			table.insert(taken, index)
		end
	end
	NetPort.fire(player, STATE, {
		id = shower.id,
		site = shower.site,
		district = shower.district,
		center = shower.center,
		startsAt = shower.startsAt,
		endsAt = shower.endsAt,
		glow = shower.glow,
		touch = touchPays,
		impacts = impacts,
		taken = taken,
	})
end

local function welcome(player: Player, siteId: string)
	local shower = showers[siteId]
	if shower then
		send(player, shower)
	else
		-- The client may still remember a shower that was dropped when the site was empty.
		NetPort.fire(player, STATE, { site = siteId, ended = true })
	end
end

-- Planning -------------------------------------------------------------------

local function pickZone(folder: Instance): BasePart?
	local zones: { BasePart } = {}
	for _, zone in CollectionService:GetTagged(CONFIG.zoneTag) do
		if zone:IsA("BasePart") and zone:IsDescendantOf(folder) then
			table.insert(zones, zone)
		end
	end
	return if #zones > 0 then zones[rng:NextInteger(1, #zones)] else nil
end

local function rayParams(): RaycastParams
	local ignore: { Instance } = {}
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	return params
end

-- A free, fairly flat place on the ground inside the box of the zone.
local function findPlace(zone: BasePart, impacts: { Impact }, params: RaycastParams): Vector3?
	local half = zone.Size / 2
	for _ = 1, CONFIG.tries do
		local top = zone.CFrame * Vector3.new(rng:NextNumber(-half.X, half.X), half.Y, rng:NextNumber(-half.Z, half.Z))
		local hit = Workspace:Raycast(top, Vector3.new(0, -zone.Size.Y, 0), params)
		if hit and hit.Normal.Y >= CONFIG.minNormalY and hit.Material ~= Enum.Material.Water then
			local free = true
			for _, other in impacts do
				if (other.position - hit.Position).Magnitude < CONFIG.minGap then
					free = false
					break
				end
			end
			if free then
				return hit.Position
			end
		end
	end
	return nil
end

-- Never yields. Returns false when the site has no usable zone.
local function begin(siteId: string, startsAt: number): boolean
	local folder = WorldMap.siteFolder(siteId)
	if folder == nil then
		warnOnce("site " .. siteId, siteId .. " is not built, no meteors there")
		return false
	end
	local zone = pickZone(folder)
	if zone == nil then
		warnOnce("zone " .. siteId, siteId .. " has no part tagged " .. CONFIG.zoneTag .. ", no meteors there")
		return false
	end
	local params = rayParams()
	local impacts: { Impact } = {}
	local endsAt = startsAt
	for _, drop in Sighting.meteorDrops(rng) do
		local place = findPlace(zone, impacts, params)
		if place then
			endsAt = startsAt + drop.delay
			table.insert(impacts, { at = endsAt, position = place, shards = drop.shards, landed = false, taken = {} })
		end
	end
	if #impacts == 0 then
		warnOnce("ground " .. zone:GetFullName(), zone:GetFullName() .. " has no flat ground inside its box")
		return false
	end
	nextId += 1
	local district = zone:GetAttribute("District")
	local shower: Shower = {
		id = nextId,
		site = siteId,
		district = if type(district) == "string" then district else "",
		center = Vector3.new(zone.Position.X, impacts[1].position.Y, zone.Position.Z),
		startsAt = startsAt,
		endsAt = endsAt,
		glow = if touchPays then CONFIG.glowTime else CONFIG.decorGlowTime,
		impacts = impacts,
	}
	showers[siteId] = shower
	for _, player in SightingService.playersAt(siteId) do
		send(player, shower)
	end
	warnedSignal:Fire(siteId, shower.district)
	return true
end

-- Reward without shards ----------------------------------------------------------

local function collect(player: Player, shower: Shower, now: number)
	local root = WorldMap.root(player)
	local profile = ProfileOps.get(player)
	if root == nil or profile == nil then
		return
	end
	for index, impact in shower.impacts do
		if not impact.landed or impact.taken[player.UserId] or now > impact.at + shower.glow then
			continue
		end
		local offset = root.Position - impact.position
		local flat = Vector2.new(offset.X, offset.Z).Magnitude
		if flat <= CONFIG.touchRange and math.abs(offset.Y) <= CONFIG.touchHeight then
			impact.taken[player.UserId] = true
			local amount = Sighting.meteorDust(impact.shards, Stats.of(profile.gear, nil).rocketTier)
			ProfileOps.addStardust(player, profile, amount)
			NetPort.fire(player, COLLECTED, { id = shower.id, index = index, amount = amount })
		end
	end
end

-- Clock ----------------------------------------------------------------------

local function run(shower: Shower, now: number)
	local present = SightingService.playersAt(shower.site)
	if #present == 0 or now > shower.endsAt + shower.glow then
		showers[shower.site] = nil
		endedSignal:Fire(shower.site)
		return
	end
	for _, impact in shower.impacts do
		if not impact.landed and now >= impact.at then
			impact.landed = true
			onImpact:Fire(shower.site, impact.position, impact.shards)
		end
	end
	if touchPays then
		for _, player in present do
			collect(player, shower, now)
		end
	end
end

local function step(siteId: string, siteIndex: number)
	local now = Workspace:GetServerTimeNow()
	local shower = showers[siteId]
	if shower then
		run(shower, now)
		return
	end
	local clock = Sighting.meteorClock(now, siteIndex)
	if clock.phase == "warning" and lastCycle[siteId] ~= clock.cycle and SightingService.isOccupied(siteId) then
		lastCycle[siteId] = clock.cycle -- first, so a site without zones is not asked four times a second
		begin(siteId, clock.startsAt)
	end
end

-- Studio tests only: a shower with the normal warning, starting now.
function MeteorService.force(siteId: string): boolean
	assert(RunService:IsStudio(), "MeteorService.force: Studio only")
	if Sites.byId[siteId] == nil then
		return false
	end
	showers[siteId] = nil
	return begin(siteId, Workspace:GetServerTimeNow() + CONFIG.warning)
end

-- ShardService is optional: this module must not fail together with it.
local function connectShards()
	local module = script.Parent:FindFirstChild("ShardService")
	if module == nil or not module:IsA("ModuleScript") then
		return
	end
	local good, service = pcall(function(): any
		return (require :: any)(module)
	end)
	if not good or type(service) ~= "table" or type(service.spawnCluster) ~= "function" then
		warnOnce("shards", "ShardService.spawnCluster is not available, touching an impact pays instead")
		return
	end
	touchPays = false
	onImpact:Connect(function(siteId: string, position: Vector3, shardCount: number)
		service.spawnCluster(siteId, position, shardCount)
	end)
end

function MeteorService.init()
	connectShards()
	TravelService.arrived:Connect(welcome)
	DataService.requested:Connect(function(player: Player)
		local profile = ProfileOps.get(player)
		if profile then
			welcome(player, profile.site)
		end
	end)
end

function MeteorService.start()
	assert(Net.byName[STATE] and Net.byName[COLLECTED], "Shared/Net does not know the meteor remotes")
	task.spawn(function()
		while true do
			task.wait(STEP_SECONDS)
			for index, site in Sites.list do
				local good, problem = pcall(step, site.id, index)
				if not good then
					warn("[StarPals] MeteorService step failed: " .. tostring(problem))
				end
			end
		end
	end)
end

return table.freeze(MeteorService)
