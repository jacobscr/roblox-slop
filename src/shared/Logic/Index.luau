--!strict
-- Alien book progress. Mythics never block a reward: they are extra entries for collectors.

local Types = require(script.Parent.Parent.Types)
local Aliens = require(script.Parent.Parent.Config.Aliens)
local Economy = require(script.Parent.Parent.Config.Economy)
local Sites = require(script.Parent.Parent.Config.Sites)

local Index = {}

type IndexMap = { [string]: Types.IndexEntry }

local function countPool(index: IndexMap, pool: { string }, seen: { [string]: boolean }): (number, number)
	local found = 0
	local total = 0
	for _, alienId in pool do
		local alien = Aliens.byId[alienId]
		if alien and alien.rarity ~= "mythic" and not seen[alienId] then
			seen[alienId] = true
			total += 1
			if index[alienId] ~= nil then
				found += 1
			end
		end
	end
	return found, total
end

-- Returns found, total (without mythics).
function Index.spotProgress(index: IndexMap, spotId: string): (number, number)
	local spot = Sites.spots.byId[spotId]
	if spot == nil then
		return 0, 0
	end
	return countPool(index, spot.pool, {})
end

-- Returns found, total (without mythics, shared species counted once).
function Index.siteProgress(index: IndexMap, siteId: string): (number, number)
	local site = Sites.byId[siteId]
	if site == nil then
		return 0, 0
	end
	local found = 0
	local total = 0
	local seen: { [string]: boolean } = {}
	for _, spotId in site.spots do
		local spotFound, spotTotal = countPool(index, Sites.spots.byId[spotId].pool, seen)
		found += spotFound
		total += spotTotal
	end
	return found, total
end

-- key = "spot:<spotId>" or "site:<siteId>". True when the entry is complete (claimed or not).
function Index.isComplete(index: IndexMap, key: string): boolean
	local kind = string.sub(key, 1, 5)
	local id = string.sub(key, 6)
	local found, total = 0, 0
	if kind == "spot:" then
		found, total = Index.spotProgress(index, id)
	elseif kind == "site:" then
		found, total = Index.siteProgress(index, id)
	end
	return total > 0 and found >= total
end

-- Stars of a species, 0 to 3: found, found Big or Giant, found Shiny or as weather variant.
function Index.stars(entry: Types.IndexEntry?): (boolean, boolean, boolean)
	if entry == nil then
		return false, false, false
	end
	local size = Economy.sizes.byId[entry.best]
	local big = size ~= nil and size.order >= Economy.sizes.byId.big.order
	return true, big, entry.sh == true or entry.wv == true
end

-- Number of claimed site rewards; each one gives permanent luck.
function Index.completedSites(claimed: { [string]: boolean }): number
	local count = 0
	for _, site in Sites.bookList do
		if claimed["site:" .. site.id] then
			count += 1
		end
	end
	return count
end

return table.freeze(Index)
