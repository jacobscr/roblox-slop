--!strict
-- Star shards and golden capsules: numbers, how a group of shards is laid out, and today's capsules.
-- A shard belongs to nobody: every player collects each one for themselves.

local Freeze = require(script.Parent.Parent.Freeze)

export type KindDef = { id: string, value: number, count: number, maxCount: number, spacing: number, scale: number }
export type CapsuleReward = { treat: string, count: number, stardust: number }

local kindList: { KindDef } = {
	{ id = "single", value = 2, count = 1, maxCount = 1, spacing = 0, scale = 1.15 },
	{ id = "trail", value = 1, count = 5, maxCount = 12, spacing = 4, scale = 1 }, -- a line along the front (-Z) of the part
	{ id = "cluster", value = 1, count = 6, maxCount = 12, spacing = 3, scale = 1 }, -- a ring, spacing = radius
	{ id = "meteor", value = 4, count = 8, maxCount = 24, spacing = 2.2, scale = 1.4 }, -- a sunflower, only for spawnCluster
}
local kindById: { [string]: KindDef } = {}
for _, def in kindList do
	kindById[def.id] = def
end

-- One entry per capsule found today: the 1st, the 2nd, ... Stardust is multiplied by rocketMult.
local capsuleRewards: { CapsuleReward } = {
	{ treat = "speedy_snack", count = 1, stardust = 10 },
	{ treat = "star_candy", count = 1, stardust = 10 },
	{ treat = "speedy_snack", count = 2, stardust = 15 },
	{ treat = "star_candy", count = 2, stardust = 15 },
	{ treat = "moon_cake", count = 1, stardust = 50 },
}

local data = {
	tag = "ShardPoint",
	capsuleTag = "CapsulePoint",
	kinds = { list = kindList, byId = kindById },
	respawn = 480, -- seconds until a shard is back for the player who took it
	hover = 2.2, -- studs above the ground
	reach = 22, -- studs the server accepts; the client asks at `pickup`, the rest is lag and speed
	pickup = 5.5,
	capsuleReach = 18,
	capsulePickup = 5,
	maxBatch = 12, -- shards per request
	bucket = { burst = 30, perSecond = 5 }, -- shards per player; a runner collects about 3 per second
	dynamicLife = 90, -- seconds a spawned cluster stays
	maxDynamic = 120, -- spawned shards per site
	capsulesPerDay = 5,
	capsuleRewards = capsuleRewards,
}

local numbers = Freeze.deep(data)

-- Offsets of the shards of one group, in the space of its point (front = -Z).
local function layout(kind: string, count: number?, spacing: number?): { Vector3 }
	local def = numbers.kinds.byId[kind] or numbers.kinds.byId.single
	local total = math.clamp(math.floor(count or def.count), 1, def.maxCount)
	local gap = spacing or def.spacing
	local offsets: { Vector3 } = {}
	for index = 1, total do
		if def.id == "trail" then
			table.insert(offsets, Vector3.new(0, 0, -(index - 1) * gap))
		elseif def.id == "cluster" then
			local angle = (index - 1) / total * 2 * math.pi
			table.insert(offsets, Vector3.new(math.cos(angle) * gap, 0, math.sin(angle) * gap))
		elseif def.id == "meteor" then
			local radius, angle = gap * math.sqrt(index - 0.5), index * 2.39996 -- golden angle
			table.insert(offsets, Vector3.new(math.cos(angle) * radius, 0, math.sin(angle) * radius))
		else
			table.insert(offsets, Vector3.zero)
		end
	end
	return offsets
end

-- Same number on every server for one site and UTC day.
local function daySeed(siteId: string, day: number): number
	local hash = 7
	for index = 1, #siteId do
		hash = (hash * 31 + string.byte(siteId, index)) % 1000003
	end
	return hash * 1000 + day % 1000
end

-- Chooses `count` of the points, from different districts as long as there are any. Returns indices.
local function pickCapsules(districts: { string }, seed: number, count: number): { number }
	local rng = Random.new(seed)
	local order: { number } = {}
	for index = 1, #districts do
		table.insert(order, index)
	end
	for index = #order, 2, -1 do
		local other = rng:NextInteger(1, index)
		order[index], order[other] = order[other], order[index]
	end
	local picked: { number } = {}
	local used: { [string]: boolean } = {}
	for _, index in order do
		if #picked < count and not used[districts[index]] then
			used[districts[index]] = true
			table.insert(picked, index)
		end
	end
	for _, index in order do
		if #picked < count and table.find(picked, index) == nil then
			table.insert(picked, index)
		end
	end
	return picked
end

-- Found capsules are stored as bits: slot 1 = 1, slot 2 = 2, slot 3 = 4, ...
local function hasSlot(mask: number, slot: number): boolean
	return bit32.band(mask, bit32.lshift(1, slot - 1)) ~= 0
end

local function addSlot(mask: number, slot: number): number
	return bit32.bor(mask, bit32.lshift(1, slot - 1))
end

local function countSlots(mask: number): number
	local count = 0
	for slot = 1, 31 do
		if hasSlot(mask, slot) then
			count += 1
		end
	end
	return count
end

return table.freeze({
	numbers = numbers,
	layout = layout,
	daySeed = daySeed,
	pickCapsules = pickCapsules,
	hasSlot = hasSlot,
	addSlot = addSlot,
	countSlots = countSlots,
})
