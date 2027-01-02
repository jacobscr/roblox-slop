--!strict
-- Wild aliens that roam around as decor: numbers, and which species may show up in a zone.
-- Zones are parts tagged "WildZone" (docs/integration/living-world.md, section 8). They can never be caught.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)
local Aliens = require(script.Parent.Aliens)

-- Speeds in studs/s. `bob` = how lively the walk is, relative to the idle motion.
export type Gait = { walk: number, flee: number, bob: number }

local gaits: { [string]: Gait } = {
	bounce = { walk = 5, flee = 13, bob = 1.8 },
	waddle = { walk = 3.5, flee = 10, bob = 1.5 },
	wobble = { walk = 3, flee = 9, bob = 1.5 },
	float = { walk = 3, flee = 9, bob = 1.2 },
	hover = { walk = 4, flee = 11, bob = 1.2 },
}

local roamers: { [Types.RarityId]: boolean } = { common = true, uncommon = true }

local data = {
	tag = "WildZone",
	maxActive = 28,
	maxActiveWeak = 20, -- lowest graphics level: each costs some thousand triangles
	maxActiveLow = 12, -- weak devices and reduced motion
	defaultCount = 3, -- aliens per zone without the attribute Count
	defaultRadius = 24,
	spawnRange = 95, -- distance to the edge of a zone at which it wakes up
	cullRange = 125, -- farther away an alien goes home
	makeRoom = 68, -- beyond this some go home when a nearer zone is empty
	makeRoomCount = 4, -- at the same time
	nightShare = 0.8, -- at night part of the day species is asleep somewhere
	sizes = { { id = "tiny", chance = 0.2 }, { id = "normal", chance = 0.7 }, { id = "big", chance = 0.1 } },

	notice = 16, -- studs; it looks at you
	shy = 5, -- studs; it hops away
	reactEvery = 9, -- seconds between two reactions of one alien
	-- What an alien does when it notices somebody; sums to 1.
	reactions = { { id = "look", chance = 0.4 }, { id = "wave", chance = 0.3 }, { id = "follow", chance = 0.3 } },
	followSeconds = 7,
	followGap = 6,
	anchorClear = 10, -- studs around an AlienAnchor that stay free for the real catch

	-- What a zone does together (attribute Act). "roam" is every alien for itself.
	herdRadius = 7, -- a herd stays this close together
	herdSeconds = { 8, 14 }, -- between two moves of the herd
	tagSeconds = 16, -- a round of tag, then a short break
	tagBreak = 4,
	tagReach = 2.6,
	swimSpeed = 4,
	floatSpeed = 2.4,
	floatHeight = { 4, 9 }, -- over the ground, in a glass bubble
	pathSpeed = 15, -- down a slide; the attribute Speed wins

	gaits = gaits,
	-- Extra visitors after dark, one at a time, besides common and uncommon species marked `night`.
	nightGuests = { pompom_meadow = "noctulip", pompom_dunes = "duskaboo", glimmer_hollow = "starloom", glimmer_lake = "lunafin" } :: { [string]: string },
}

local Wildlife = Freeze.deep(data)

export type Act = "roam" | "herd" | "tag" | "swim" | "sit" | "float" | "path"
local ACTS: { [string]: boolean } = { roam = true, herd = true, tag = true, swim = true, sit = true, float = true, path = true }

local function act(value: any): Act
	return if type(value) == "string" and ACTS[value] then value :: Act else "roam"
end

export type Way = { points: { Vector3 }, starts: { number }, length: number }

-- "x,y,z;x,y,z" -> the way along these points, or nil with fewer than two of them.
local function way(text: any): Way?
	if type(text) ~= "string" then
		return nil
	end
	local result: Way = { points = {}, starts = {}, length = 0 }
	for x, y, z in string.gmatch(text, "(-?[%d%.]+),(-?[%d%.]+),(-?[%d%.]+)") do
		local point = Vector3.new(tonumber(x) or 0, tonumber(y) or 0, tonumber(z) or 0)
		local last = result.points[#result.points]
		if last then
			result.length += (point - last).Magnitude
		end
		table.insert(result.points, point)
		table.insert(result.starts, result.length)
	end
	return if #result.points >= 2 and result.length > 1 then result else nil
end

-- Place and direction after `distance` studs on a way.
local function along(line: Way, distance: number): (Vector3, Vector3)
	local reach = math.clamp(distance, 0, line.length)
	for index = 2, #line.points do
		if reach <= line.starts[index] or index == #line.points then
			local a, b = line.points[index - 1], line.points[index]
			local span = b - a
			local share = if span.Magnitude > 0 then (reach - line.starts[index - 1]) / span.Magnitude else 0
			return a + span * math.clamp(share, 0, 1), if span.Magnitude > 0 then span.Unit else Vector3.zAxis
		end
	end
	return line.points[1], Vector3.zAxis
end

-- "tuftle, blibbo" -> { "tuftle", "blibbo" }; unknown names are dropped.
local function parse(list: string): { string }
	local ids: { string } = {}
	for id in string.gmatch(list, "[%w_]+") do
		if Aliens.byId[id] and table.find(ids, id) == nil then
			table.insert(ids, id)
		end
	end
	return ids
end

-- Species that may roam in a zone right now. `listed` (attribute Species) wins over `spotId`;
-- with neither, every common and uncommon species of the site.
local function species(siteId: string, spotId: string?, listed: string?, night: boolean): { string }
	local result: { string } = {}
	local wanted = if listed then parse(listed) else nil
	for _, alien in Aliens.list do
		if alien.site ~= siteId or alien.weatherOnly or alien.golden or (alien.night and not night) then
			continue
		end
		if wanted then
			if table.find(wanted, alien.id) then
				table.insert(result, alien.id)
			end
		elseif roamers[alien.rarity] and (spotId == nil or table.find(alien.spots, spotId)) then
			table.insert(result, alien.id)
		end
	end
	return result
end

-- The night visitor of a zone, or nil.
local function guest(siteId: string, spotId: string?, night: boolean): string?
	local id = Wildlife.nightGuests[siteId]
	local alien = if id then Aliens.byId[id] else nil
	if not night or alien == nil then
		return nil
	end
	return if spotId ~= nil and table.find(alien.spots, spotId) then alien.id else nil
end

-- Picks an entry of a { id, chance } list with a number 0..1.
local function pick(list: { { id: string, chance: number } }, roll: number): string
	local left = roll
	for _, entry in list do
		left -= entry.chance
		if left < 0 then
			return entry.id
		end
	end
	return list[#list].id
end

return table.freeze({ numbers = Wildlife, species = species, guest = guest, pick = pick, act = act, way = way, along = along })
