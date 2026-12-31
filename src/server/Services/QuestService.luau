--!strict
-- Three small tasks per UTC day. Progress comes from server events only.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Economy = require(Shared.Config.Economy)
local Rarities = require(Shared.Config.Rarities)
local Stats = require(Shared.Logic.Stats)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)
local InventoryService = require(script.Parent.InventoryService)
local ProfileOps = require(script.Parent.ProfileOps)

local SECONDS_PER_DAY = 86400
local DAY_CHECK = 15

local QuestService = {}

local rng = Random.new()

local function today(): number
	return math.floor(os.time() / SECONDS_PER_DAY)
end

local function pickQuests(rocket: number): { Types.QuestProgress }
	local choices: { Types.QuestDef } = {}
	for _, def in Economy.quests.list do
		if rocket >= def.minRocket then
			table.insert(choices, def)
		end
	end
	local picked: { Types.QuestProgress } = {}
	while #picked < Economy.quests.perDay and #choices > 0 do
		local index = rng:NextInteger(1, #choices)
		table.insert(picked, { id = choices[index].id, progress = 0, claimed = false })
		table.remove(choices, index)
	end
	return picked
end

-- Deals new quests when the day changed or a saved quest no longer exists.
local function refresh(player: Player, profile: Types.Profile)
	local valid = profile.quests.day == today() and #profile.quests.list > 0
	for _, quest in profile.quests.list do
		if Economy.quests.byId[quest.id] == nil then
			valid = false
		end
	end
	if not valid then
		profile.quests = { day = today(), list = pickQuests(profile.gear.rocket) }
		ProfileOps.changed(player, "quests")
	end
end

-- counts[kind] = how much each kind of quest moves.
local function progress(player: Player, counts: { [string]: number })
	local profile = ProfileOps.get(player)
	if profile == nil then
		return
	end
	refresh(player, profile)
	local changed = false
	for _, quest in profile.quests.list do
		local def = Economy.quests.byId[quest.id]
		local amount = counts[def.kind] or 0
		if amount > 0 and quest.progress < def.goal then
			quest.progress = math.min(def.goal, quest.progress + amount)
			changed = true
		end
	end
	if changed then
		ProfileOps.changed(player, "quests")
	end
end

local function claim(player: Player, questId: unknown): any
	if type(questId) ~= "string" then
		return { ok = false, error = "invalid" }
	end
	local def = Economy.quests.byId[questId]
	if def == nil then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	refresh(player, profile)
	for _, quest in profile.quests.list do
		if quest.id == questId then
			if quest.claimed then
				return { ok = false, error = "claimed" }
			elseif quest.progress < def.goal then
				return { ok = false, error = "locked" }
			end
			quest.claimed = true
			ProfileOps.changed(player, "quests")
			local amount = def.reward * Economy.rocketMult[Stats.of(profile.gear, nil).rocketTier + 1]
			ProfileOps.addStardust(player, profile, amount)
			return { ok = true, id = questId, amount = amount, stardust = profile.stardust }
		end
	end
	return { ok = false, error = "none" }
end

function QuestService.init()
	ProfileOps.ready:Connect(refresh)
	CatchService.caught:Connect(function(player: Player, info: CatchService.CaughtInfo)
		progress(player, {
			catch = 1,
			rare = if Rarities.byId[info.rarity].order >= Rarities.byId.rare.order then 1 else 0,
			big = if Economy.sizes.byId[info.caught.z].order >= Economy.sizes.byId.big.order then 1 else 0,
			night = if info.night then 1 else 0,
			perfect = if info.perfect then 1 else 0,
		})
	end)
	InventoryService.sold:Connect(function(player: Player, count: number, _amount: number)
		progress(player, { sell = count })
	end)
end

function QuestService.start()
	NetPort.on("Quest.Claim", claim)
	task.spawn(function()
		while true do
			task.wait(DAY_CHECK)
			for _, player in Players:GetPlayers() do
				local profile = ProfileOps.get(player)
				if profile then
					refresh(player, profile)
				end
			end
		end
	end)
end

return table.freeze(QuestService)
