--!strict
-- Star shards and golden capsules. Every player has their own copy of each shard, so friends never take
-- anything from each other. The server knows all positions and timers; clients ask, it checks and pays.
-- Points are parts or attachments tagged ShardPoint / CapsulePoint inside Workspace.World.<siteId>.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Economy = require(Shared.Config.Economy)
local Shards = require(Shared.Config.Shards)
local Sites = require(Shared.Config.Sites)
local ResidentQuests = require(Shared.Logic.ResidentQuests)
local Stats = require(Shared.Logic.Stats)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local DataService = require(script.Parent.DataService)
local ProfileOps = require(script.Parent.ProfileOps)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

local N = Shards.numbers
local SWEEP_SECONDS = 5
local RESCAN_DELAY = 1
local GONE, LATER = -1, 0 -- `left` of a refused shard: gone for good, or try again
local DEBUG_DAYS = "SP_DebugDayOffset" -- Studio only, Workspace attribute: days added to the calendar

type Shard = {
	id: number,
	site: string,
	kind: string,
	value: number,
	position: Vector3,
	expiresAt: number?, -- os.clock; only spawned shards
}
type Capsule = { slot: number, position: Vector3 }
type Bucket = { left: number, at: number }
-- What a client gets to know about one shard. left = seconds until it is back, life = until it vanishes.
export type ShardInfo = { id: number, position: Vector3, kind: string, left: number?, life: number? }

local ShardService = {}

local collected: Signal.Signal<Player, number, number> = Signal.new() -- shards, Stardust
local capsuleFound: Signal.Signal<Player, string, number> = Signal.new() -- site id, found today on this site
ShardService.collected = collected
ShardService.capsuleFound = capsuleFound

local shards: { [number]: Shard } = {}
local nextId = 1
local pointShards: { [Instance]: { number } } = {}
local dynamicCount: { [string]: number } = {}
local capsules: { [string]: { Capsule } } = {} -- today's, by site
local capsuleDay = 0
local taken: { [Player]: { [number]: number } } = {} -- os.clock until which a shard stays away
local buckets: { [Player]: Bucket } = {}
local rescanning = false

local function today(): number
	local offset = if RunService:IsStudio() then Workspace:GetAttribute(DEBUG_DAYS) else nil
	return ResidentQuests.dayOf(os.time()) + (if type(offset) == "number" then math.floor(offset) else 0)
end

-- World ------------------------------------------------------------------------

local function siteOf(instance: Instance): string?
	local world = Workspace:FindFirstChild("World")
	if world == nil then
		return nil
	end
	for _, site in Sites.bookList do
		local folder = world:FindFirstChild(site.id)
		if folder and instance:IsDescendantOf(folder) then
			return site.id
		end
	end
	return nil
end

local function frameOf(instance: Instance): CFrame?
	if instance:IsA("Attachment") then
		return instance.WorldCFrame
	elseif instance:IsA("PVInstance") then
		return instance:GetPivot()
	end
	return nil
end

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.RespectCanCollide = true

-- Hover height above whatever solid is below; the given height when there is nothing.
local function settle(position: Vector3): Vector3
	local include: { Instance } = { Workspace.Terrain }
	local world = Workspace:FindFirstChild("World")
	if world then
		table.insert(include, world)
	end
	groundParams.FilterDescendantsInstances = include
	local hit = Workspace:Raycast(position + Vector3.new(0, 6, 0), Vector3.new(0, -26, 0), groundParams)
	return if hit then hit.Position + Vector3.new(0, N.hover, 0) else position
end

local function numberOf(instance: Instance, name: string): number?
	local value = instance:GetAttribute(name)
	return if type(value) == "number" then value else nil
end

local function addShard(site: string, kind: string, position: Vector3, expiresAt: number?): number
	local id = nextId
	nextId += 1
	shards[id] = {
		id = id,
		site = site,
		kind = kind,
		value = N.kinds.byId[kind].value,
		position = position,
		expiresAt = expiresAt,
	}
	return id
end

local function addPoint(point: Instance)
	if pointShards[point] then
		return
	end
	local site = siteOf(point)
	local frame = frameOf(point)
	if site == nil or frame == nil then
		return
	end
	local kind = point:GetAttribute("Kind")
	if type(kind) ~= "string" or N.kinds.byId[kind] == nil then
		if kind ~= nil then
			warn(`[StarPals] {point:GetFullName()} has an unknown shard Kind: {tostring(kind)}`)
		end
		kind = "single"
	end
	local ids: { number } = {}
	-- Exact = true keeps the height, for shards in the air above a bounce pad.
	local exact = point:GetAttribute("Exact") == true
	for _, offset in Shards.layout(kind :: string, numberOf(point, "Count"), numberOf(point, "Spacing")) do
		local position = frame * offset
		table.insert(ids, addShard(site, kind :: string, if exact then position else settle(position)))
	end
	pointShards[point] = ids
end

local function removePoint(point: Instance)
	local ids = pointShards[point]
	if ids == nil then
		return
	end
	pointShards[point] = nil
	for _, id in ids do
		shards[id] = nil
		for _, list in taken do
			list[id] = nil
		end
	end
end

local function dealCapsules()
	capsuleDay = today()
	local bySite: { [string]: { { position: Vector3, district: string, order: number } } } = {}
	for _, point in CollectionService:GetTagged(N.capsuleTag) do
		local site = siteOf(point)
		local frame = frameOf(point)
		if site and frame then
			local district = point:GetAttribute("District")
			local list = bySite[site] or {}
			bySite[site] = list
			table.insert(list, {
				position = frame.Position,
				district = if type(district) == "string" then district else "",
				order = numberOf(point, "CapsuleId") or math.huge,
			})
		end
	end
	capsules = {}
	for site, list in bySite do
		-- The same order on every server, so that everybody searches for the same five.
		table.sort(list, function(a, b): boolean
			if a.order ~= b.order then
				return a.order < b.order
			elseif a.position.X ~= b.position.X then
				return a.position.X < b.position.X
			end
			return a.position.Z < b.position.Z
		end)
		local districts: { string } = {}
		for _, point in list do
			table.insert(districts, point.district)
		end
		local chosen: { Capsule } = {}
		for slot, index in Shards.pickCapsules(districts, Shards.daySeed(site, capsuleDay), N.capsulesPerDay) do
			table.insert(chosen, { slot = slot, position = list[index].position })
		end
		capsules[site] = chosen
	end
end

-- Clients ------------------------------------------------------------------------

-- Bits of the capsules this player already has today. Starts a new day when needed.
local function capsuleMask(player: Player, profile: Types.Profile, site: string): number
	if profile.capsules.day ~= capsuleDay then
		profile.capsules = { day = capsuleDay, sites = {} }
		ProfileOps.changed(player, "capsules")
	end
	return profile.capsules.sites[site] or 0
end

local function infoOf(shard: Shard, now: number, back: number?): ShardInfo
	return {
		id = shard.id,
		position = shard.position,
		kind = shard.kind,
		left = if back and back > now then back - now else nil,
		life = if shard.expiresAt then shard.expiresAt - now else nil,
	}
end

-- Everything on the player's site: sent at the start, after a flight and when the calendar turns.
local function sync(player: Player)
	local profile = ProfileOps.get(player)
	if profile == nil then
		return
	end
	local now = os.clock()
	local site = WorldMap.placeOf(player, profile)
	local mine = taken[player] or {}
	local list: { ShardInfo } = {}
	for id, shard in shards do
		local back = mine[id]
		if shard.site ~= site or (shard.expiresAt and (shard.expiresAt <= now or back)) then
			continue
		end
		table.insert(list, infoOf(shard, now, back))
	end
	local mask = capsuleMask(player, profile, site)
	local open: { Capsule } = {}
	for _, capsule in capsules[site] or {} do
		if not Shards.hasSlot(mask, capsule.slot) then
			table.insert(open, capsule)
		end
	end
	NetPort.fire(player, "Shard.Sync", site, list, open)
end

local function syncAll()
	for _, player in Players:GetPlayers() do
		sync(player)
	end
end

local function takeFromBucket(player: Player, now: number): boolean
	local bucket = buckets[player]
	if bucket == nil then
		bucket = { left = N.bucket.burst, at = now }
		buckets[player] = bucket
	end
	bucket.left = math.min(N.bucket.burst, bucket.left + (now - bucket.at) * N.bucket.perSecond)
	bucket.at = now
	if bucket.left < 1 then
		return false
	end
	bucket.left -= 1
	return true
end

local reachCheck: ((player: Player, position: Vector3) -> boolean?)? = nil

-- Ships are fast and far-reaching. true or false decides, nil = the normal rule.
function ShardService.setReachCheck(check: (player: Player, position: Vector3) -> boolean?)
	reachCheck = check
end

local function canReach(player: Player, root: BasePart, position: Vector3, reach: number): boolean
	local decided = if reachCheck then reachCheck(player, position) else nil
	return if decided ~= nil then decided else (position - root.Position).Magnitude <= reach
end

-- Answers `got` and `missed` as lists of { id, left }; left is the time until the shard is back,
-- GONE when it never returns and LATER when nothing was wrong but distance or speed.
local function collect(player: Player, ids: unknown): any
	if type(ids) ~= "table" then
		return { ok = false, error = "invalid" }
	end
	local wanted = (ids :: any) :: { unknown }
	if #wanted == 0 or #wanted > N.maxBatch then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if TravelService.isFlying(player) then
		return { ok = false, error = "flying" }
	end
	local root = WorldMap.root(player)
	if root == nil then
		return { ok = false, error = "far" }
	end
	local now = os.clock()
	local site = WorldMap.placeOf(player, profile)
	local mine = taken[player]
	if mine == nil then
		mine = {}
		taken[player] = mine
	end

	local got: { { id: number, left: number } } = {}
	local missed: { { id: number, left: number } } = {}
	local base, problem = 0, "none"
	for index = 1, #wanted do
		local id = wanted[index]
		if type(id) ~= "number" then
			return { ok = false, error = "invalid" }
		end
		local shard = shards[id]
		local back = mine[id]
		if shard == nil or shard.site ~= site or (shard.expiresAt and shard.expiresAt <= now) then
			table.insert(missed, { id = id, left = GONE })
		elseif back and back > now then
			-- Also the second mention of an id inside one request.
			table.insert(missed, { id = id, left = if shard.expiresAt then GONE else back - now })
		elseif not canReach(player, root, shard.position, N.reach) then
			problem = "far"
			table.insert(missed, { id = id, left = LATER })
		elseif not takeFromBucket(player, now) then
			problem = "rate"
			table.insert(missed, { id = id, left = LATER })
		else
			mine[id] = if shard.expiresAt then math.huge else now + N.respawn
			base += shard.value
			table.insert(got, { id = id, left = if shard.expiresAt then GONE else N.respawn })
		end
	end
	if #got == 0 then
		return { ok = false, error = problem, got = got, missed = missed }
	end
	local amount = math.floor(base * Economy.worldMult[Stats.of(profile.gear, nil).rocketTier + 1] + 0.5)
	ProfileOps.addStardust(player, profile, amount)
	collected:Fire(player, #got, amount)
	return { ok = true, got = got, missed = missed, amount = amount, stardust = profile.stardust }
end

local function collectCapsule(player: Player, slot: unknown): any
	if type(slot) ~= "number" then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if TravelService.isFlying(player) then
		return { ok = false, error = "flying" }
	end
	local site = WorldMap.placeOf(player, profile)
	local capsule: Capsule? = nil
	for _, entry in capsules[site] or {} do
		if entry.slot == slot then
			capsule = entry
		end
	end
	if capsule == nil then
		return { ok = false, error = "none" }
	end
	local mask = capsuleMask(player, profile, site)
	if Shards.hasSlot(mask, capsule.slot) then
		return { ok = false, error = "claimed" }
	end
	local root = WorldMap.root(player)
	if root == nil or not canReach(player, root, capsule.position, N.capsuleReach) then
		return { ok = false, error = "far" }
	end

	mask = Shards.addSlot(mask, capsule.slot)
	profile.capsules.sites[site] = mask
	ProfileOps.changed(player, "capsules")
	local found = Shards.countSlots(mask)
	local reward = N.capsuleRewards[math.min(found, #N.capsuleRewards)]
	local amount = math.floor(reward.stardust * Economy.worldMult[Stats.of(profile.gear, nil).rocketTier + 1] + 0.5)
	ProfileOps.addStardust(player, profile, amount)
	ProfileOps.addTreat(player, profile, reward.treat, reward.count)
	capsuleFound:Fire(player, site, found)
	return {
		ok = true,
		treat = reward.treat,
		count = reward.count,
		amount = amount,
		found = found,
		total = #capsules[site],
		stardust = profile.stardust,
	}
end

-- Drops a group of shards for everybody on the site, for example where a meteor landed. Each player can
-- take each of them once. kind = "meteor" unless given, life = seconds. Returns how many were placed.
function ShardService.spawnCluster(siteId: string, position: Vector3, count: number, kind: string?, life: number?): number
	assert(Sites.byId[siteId], `ShardService.spawnCluster: unknown site '{siteId}'`)
	local id = kind or "meteor"
	assert(N.kinds.byId[id], `ShardService.spawnCluster: unknown kind '{id}'`)
	local now = os.clock()
	local seconds = life or N.dynamicLife
	local infos: { ShardInfo } = {}
	for _, offset in Shards.layout(id, count) do
		if (dynamicCount[siteId] or 0) >= N.maxDynamic then
			break
		end
		dynamicCount[siteId] = (dynamicCount[siteId] or 0) + 1
		local shardId = addShard(siteId, id, settle(position + offset), now + seconds)
		table.insert(infos, infoOf(shards[shardId], now, nil))
	end
	if #infos > 0 then
		for _, player in Players:GetPlayers() do
			local profile = ProfileOps.get(player)
			if profile and WorldMap.placeOf(player, profile) == siteId then
				NetPort.fire(player, "Shard.Spawn", siteId, infos)
			end
		end
	end
	return #infos
end

-- Upkeep ------------------------------------------------------------------------

local function sweep()
	local now = os.clock()
	for id, shard in shards do
		if shard.expiresAt and shard.expiresAt <= now then
			shards[id] = nil
			dynamicCount[shard.site] = math.max(0, (dynamicCount[shard.site] or 0) - 1)
			for _, list in taken do
				list[id] = nil
			end
		end
	end
	if today() ~= capsuleDay then
		dealCapsules()
		syncAll()
	end
end

-- The world changed (only in tests and when a site is loaded later): deal again, once per burst.
local function rescanSoon()
	if rescanning then
		return
	end
	rescanning = true
	task.delay(RESCAN_DELAY, function()
		rescanning = false
		dealCapsules()
		syncAll()
	end)
end

ShardService.sync = sync

function ShardService.init()
	DataService.requested:Connect(sync)
	TravelService.arrived:Connect(function(player: Player, _siteId: string)
		sync(player)
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		taken[player] = nil
		buckets[player] = nil
	end)
end

function ShardService.start()
	for _, point in CollectionService:GetTagged(N.tag) do
		addPoint(point)
	end
	dealCapsules()
	CollectionService:GetInstanceAddedSignal(N.tag):Connect(function(point: Instance)
		addPoint(point)
		rescanSoon()
	end)
	CollectionService:GetInstanceRemovedSignal(N.tag):Connect(function(point: Instance)
		removePoint(point)
		rescanSoon()
	end)
	CollectionService:GetInstanceAddedSignal(N.capsuleTag):Connect(rescanSoon)
	CollectionService:GetInstanceRemovedSignal(N.capsuleTag):Connect(rescanSoon)

	NetPort.on("Shard.Collect", collect)
	NetPort.on("Capsule.Collect", collectCapsule)

	task.spawn(function()
		while true do
			task.wait(SWEEP_SECONDS)
			local good, problem = pcall(sweep)
			if not good then
				warn("[StarPals] ShardService sweep failed: " .. tostring(problem))
			end
		end
	end)
end

return table.freeze(ShardService)
