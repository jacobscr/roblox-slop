--!strict
-- Quests of the residents as pure functions. The server applies them, the client only reads.
-- A quest never runs out: accepted today, it can be finished next week. "Daily" only means that
-- it is offered again from the next UTC day on.

local Economy = require(script.Parent.Parent.Config.Economy)
local Residents = require(script.Parent.Parent.Config.Residents)

type Quest = Residents.ResidentQuest

-- Saved in Profile.residents[residentId]; nil = never accepted.
export type ResidentState = {
	day: number, -- UTC day of accepting, after the claim the day of the claim
	progress: number,
	claimed: boolean,
}
export type View = "offer" | "active" | "ready" | "done"

-- What happened in the world. `count` defaults to 1.
export type QuestEvent = {
	kind: "catch" | "shards" | "item" | "discover",
	site: string?, -- "discover"
	alien: string?,
	spot: string?,
	quest: string?, -- "item"
	count: number?,
}

local SECONDS_PER_DAY = 86400

local ResidentQuests = {}

function ResidentQuests.dayOf(seconds: number): number
	return math.floor(seconds / SECONDS_PER_DAY)
end

function ResidentQuests.view(quest: Quest, state: ResidentState?, today: number): View
	if state == nil then
		return "offer"
	elseif state.claimed then
		return if quest.daily and today > state.day then "offer" else "done"
	end
	return if state.progress >= quest.goal then "ready" else "active"
end

-- `head` = progress that already counts, for example a hidden spot found earlier.
function ResidentQuests.accept(quest: Quest, today: number, head: number?): ResidentState
	return { day = today, progress = math.clamp(math.floor(head or 0), 0, quest.goal), claimed = false }
end

-- How far an event moves a quest. 0 = not at all.
function ResidentQuests.gain(def: Residents.ResidentDef, event: QuestEvent): number
	local quest = def.quest
	local count = event.count or 1
	if event.kind == "catch" then
		if quest.kind == "catch" then
			return if event.alien ~= nil and event.alien == quest.species then count else 0
		elseif quest.kind == "spot" then
			return if event.spot ~= nil and event.spot == quest.spot then count else 0
		end
		return 0
	elseif event.kind == "shards" then
		return if quest.kind == "shards" then count else 0
	elseif event.kind == "item" then
		return if quest.kind == "item" and event.quest == quest.id then count else 0
	elseif event.kind == "discover" then
		return if quest.kind == "discover" and event.site == def.site then count else 0
	end
	return 0
end

-- Changes `state` in place. Returns true when something moved.
function ResidentQuests.advance(def: Residents.ResidentDef, state: ResidentState?, event: QuestEvent): boolean
	if state == nil or state.claimed or state.progress >= def.quest.goal then
		return false
	end
	local gain = ResidentQuests.gain(def, event)
	if gain <= 0 then
		return false
	end
	state.progress = math.min(def.quest.goal, state.progress + gain)
	return true
end

-- Stardust for finishing, scaled like gifts and Pip's tasks.
function ResidentQuests.reward(quest: Quest, rocketTier: number): number
	return math.floor(quest.stardust * (Economy.worldMult[rocketTier + 1] or 1) + 0.5)
end

-- Which QuestItem place (attribute Place, 1..places) holds the item for this accepted quest.
function ResidentQuests.placeOf(quest: Quest, state: ResidentState): number
	return state.day % math.max(1, quest.places or 1) + 1
end

return table.freeze(ResidentQuests)
