--!strict
-- Which sign stones a player can read, and whom a stone calls. Profile.stones: 1 = read, 2 = its call was answered.

local Types = require(script.Parent.Parent.Types)
local LightSigns = require(script.Parent.Parent.Config.LightSigns)

local Signs = {}

type IndexMap = { [string]: Types.IndexEntry }
type StoneMap = { [string]: number }

function Signs.canRead(index: IndexMap, stoneId: string): boolean
	local stone = LightSigns.stones.byId[stoneId]
	if stone == nil then
		return false
	end
	for _, alienId in stone.signs do
		if index[alienId] == nil then
			return false
		end
	end
	return true
end

-- True once: when the stone becomes read.
function Signs.read(index: IndexMap, stones: StoneMap, stoneId: string): boolean
	if stones[stoneId] ~= nil or not Signs.canRead(index, stoneId) then
		return false
	end
	stones[stoneId] = 1
	return true
end

-- The species that comes for certain at this place, or nil.
function Signs.calledAt(stones: StoneMap, spotId: string): string?
	for _, stone in LightSigns.stones.list do
		if stone.call and stone.call.at == spotId and stones[stone.id] == 1 then
			return stone.call.alien
		end
	end
	return nil
end

-- Ends the calls for this species. Returns true if there was one.
function Signs.answer(stones: StoneMap, alienId: string): boolean
	local changed = false
	for _, stone in LightSigns.stones.list do
		if stone.call and stone.call.alien == alienId and stones[stone.id] == 1 then
			stones[stone.id] = 2
			changed = true
		end
	end
	return changed
end

-- Has a stone told this player about the hidden place?
function Signs.isTold(stones: StoneMap, spotId: string): boolean
	for _, stone in LightSigns.stones.list do
		if stone.spot == spotId and stones[stone.id] ~= nil then
			return true
		end
	end
	return false
end

return table.freeze(Signs)
