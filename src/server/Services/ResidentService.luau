--!strict
-- Quests of the friendly residents. Progress comes from server events only; accepting, handing in and
-- picking up a quest item need the player to stand there. Rules: Shared/Logic/ResidentQuests.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Residents = require(Shared.Config.Residents)
local ResidentQuests = require(Shared.Logic.ResidentQuests)
local Stats = require(Shared.Logic.Stats)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)
local ProfileOps = require(script.Parent.ProfileOps)
local ShardService = require(script.Parent.ShardService)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

local DEBUG_DAYS = "SP_DebugDayOffset" -- same Studio switch as in ShardService

local ResidentService = {}

local accepted: Signal.Signal<Player, string> = Signal.new() -- resident id
local finished: Signal.Signal<Player, string, number> = Signal.new() -- resident id, Stardust
ResidentService.accepted = accepted
ResidentService.finished = finished

-- How many hidden spots of a site a player already knows. Set by whoever owns the hidden spots.
local discoveredCount: ((Types.Profile, string) -> number)? = nil

local function today(): number
	local offset = if RunService:IsStudio() then Workspace:GetAttribute(DEBUG_DAYS) else nil
	return ResidentQuests.dayOf(os.time()) + (if type(offset) == "number" then math.floor(offset) else 0)
end

-- Is the player within `range` of a tagged part that carries this attribute value?
-- `place` = only parts without a Place attribute or with this one.
local function isNear(player: Player, tag: string, attribute: string, value: string, range: number, place: number?): boolean
	local root = WorldMap.root(player)
	if root == nil then
		return false
	end
	for _, instance in CollectionService:GetTagged(tag) do
		if instance:IsA("PVInstance") and instance:GetAttribute(attribute) == value and instance:IsDescendantOf(Workspace) then
			local where = instance:GetAttribute("Place")
			if place == nil or where == nil or where == place then
				if (instance:GetPivot().Position - root.Position).Magnitude <= range then
					return true
				end
			end
		end
	end
	return false
end

local function accept(player: Player, residentId: unknown): any
	local def = if type(residentId) == "string" then Residents.byId[residentId] else nil
	if def == nil then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if TravelService.isFlying(player) then
		return { ok = false, error = "flying" }
	end
	local day = today()
	local view = ResidentQuests.view(def.quest, profile.residents[def.id], day)
	if view == "done" then
		return { ok = false, error = "claimed" }
	elseif view ~= "offer" then
		return { ok = false, error = "busy" }
	end
	if WorldMap.placeOf(player, profile) ~= def.site or not isNear(player, Residents.tag, "ResidentId", def.id, Residents.talkRange) then
		return { ok = false, error = "far" }
	end
	local head = 0
	if def.quest.kind == "discover" and discoveredCount then
		local good, count = pcall(discoveredCount, profile, def.site)
		if good and type(count) == "number" then
			head = count
		end
	end
	local state = ResidentQuests.accept(def.quest, day, head)
	profile.residents[def.id] = state
	ProfileOps.changed(player, "residents")
	accepted:Fire(player, def.id)
	return { ok = true, id = def.id, progress = state.progress, goal = def.quest.goal }
end

local function claim(player: Player, residentId: unknown): any
	local def = if type(residentId) == "string" then Residents.byId[residentId] else nil
	if def == nil then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if TravelService.isFlying(player) then
		return { ok = false, error = "flying" }
	end
	local quest = def.quest
	local state = profile.residents[def.id]
	if state == nil then
		return { ok = false, error = "none" }
	elseif state.claimed then
		return { ok = false, error = "claimed" }
	elseif state.progress < quest.goal then
		return { ok = false, error = "locked" }
	end
	if WorldMap.placeOf(player, profile) ~= def.site or not isNear(player, Residents.tag, "ResidentId", def.id, Residents.talkRange) then
		return { ok = false, error = "far" }
	end
	state.claimed = true
	state.day = today()
	ProfileOps.changed(player, "residents")
	local amount = ResidentQuests.reward(quest, Stats.of(profile.gear, nil).rocketTier)
	ProfileOps.addStardust(player, profile, amount)
	if quest.treat and quest.treatCount > 0 then
		ProfileOps.addTreat(player, profile, quest.treat, quest.treatCount)
	end
	finished:Fire(player, def.id, amount)
	return {
		ok = true,
		id = def.id,
		amount = amount,
		treat = quest.treat,
		count = quest.treatCount,
		stardust = profile.stardust,
	}
end

-- Moves every accepted quest the event fits to.
local function report(player: Player, event: ResidentQuests.QuestEvent)
	local profile = ProfileOps.get(player)
	if profile == nil then
		return
	end
	local changed = false
	for id, state in profile.residents do
		local def = Residents.byId[id] -- nil for a resident that was removed from the game
		if def and ResidentQuests.advance(def, state, event) then
			changed = true
		end
	end
	if changed then
		ProfileOps.changed(player, "residents")
	end
end

local function pickUp(player: Player, questId: unknown): any
	local def = if type(questId) == "string" then Residents.byQuest[questId] else nil
	if def == nil or def.quest.kind ~= "item" then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if TravelService.isFlying(player) then
		return { ok = false, error = "flying" }
	end
	local state = profile.residents[def.id]
	if state == nil or state.claimed then
		return { ok = false, error = "none" }
	elseif state.progress >= def.quest.goal then
		return { ok = false, error = "claimed" }
	end
	local place = ResidentQuests.placeOf(def.quest, state)
	if WorldMap.placeOf(player, profile) ~= def.site or not isNear(player, Residents.itemTag, "QuestId", def.quest.id, Residents.itemReach, place) then
		return { ok = false, error = "far" }
	end
	report(player, { kind = "item", quest = def.quest.id })
	return { ok = true, id = def.id, progress = state.progress, goal = def.quest.goal }
end

-- Call once when a player finds a hidden catch spot for the first time.
function ResidentService.onSpotDiscovered(player: Player, siteId: string, spotId: string)
	report(player, { kind = "discover", site = siteId, spot = spotId })
end

-- So that a spot found before the quest was accepted counts too.
function ResidentService.setDiscoveredCount(counter: (Types.Profile, string) -> number)
	discoveredCount = counter
end

function ResidentService.init()
	CatchService.caught:Connect(function(player: Player, info: CatchService.CaughtInfo)
		report(player, { kind = "catch", alien = info.caught.a, spot = info.spot })
	end)
	ShardService.collected:Connect(function(player: Player, count: number, _amount: number)
		report(player, { kind = "shards", count = count })
	end)
end

function ResidentService.start()
	NetPort.on("Resident.Accept", accept)
	NetPort.on("Resident.Claim", claim)
	NetPort.on("Resident.PickUp", pickUp)
	-- A missing place would only show up as "too far away", so say it once.
	for _, def in Residents.list do
		local site = WorldMap.siteFolder(def.site)
		if site == nil then
			continue
		end
		local found = false
		for _, instance in CollectionService:GetTagged(Residents.tag) do
			if instance:GetAttribute("ResidentId") == def.id and instance:IsDescendantOf(site) then
				found = true
			end
		end
		if not found then
			warn(`[StarPals] resident '{def.id}' has no place in {def.site}`)
		end
	end
end

return table.freeze(ResidentService)
