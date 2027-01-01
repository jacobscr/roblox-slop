--!strict
-- Reads the grounds of a site from the folders tagged CatchGround (docs/KONZEPT.md, section 14):
--   GroundId, HabitatId and Title (strings), Outline "x,z;x,z;..." in the world, MinY and MaxY (numbers),
--   and maybe Priority (number, 0 without it) for a ground that lies inside another.
-- Folders are not streamed, so a client knows every ground from the start.

local CollectionService = game:GetService("CollectionService")

local Types = require(script.Parent.Types)
local Grounds = require(script.Parent.Config.Grounds)
local GroundMap = require(script.Parent.Logic.GroundMap)

local GroundScan = {}

local function habitatOf(siteId: string, key: any): string?
	for _, def in Grounds.habitats.list do
		if def.site == siteId and def.key == key then
			return def.id
		end
	end
	return nil
end

-- One ground, or a word about what is wrong with it.
local function readOne(marker: Instance, siteId: string): (Types.Ground?, string?)
	local names = Grounds.attributes
	local id, title = marker:GetAttribute(names.ground), marker:GetAttribute(names.title)
	local key, text = marker:GetAttribute(names.habitat), marker:GetAttribute(names.outline)
	local minY, maxY = marker:GetAttribute(names.minY), marker:GetAttribute(names.maxY)
	local priority = marker:GetAttribute(names.priority)
	if type(id) ~= "string" or id == "" then
		return nil, "GroundId is missing"
	end
	local habitat = habitatOf(siteId, key)
	if habitat == nil then
		return nil, `HabitatId {key} is unknown on {siteId}`
	end
	local outline = if type(text) == "string" then GroundMap.parse(text) else nil
	if outline == nil then
		return nil, "Outline is not a list x,z;x,z;x,z"
	end
	if type(minY) ~= "number" or type(maxY) ~= "number" or minY > maxY then
		return nil, "MinY and MaxY are missing or swapped"
	end
	if type(title) ~= "string" or title == "" then
		title = Grounds.habitats.byId[habitat].name
	end
	return GroundMap.ground(id, habitat, title :: string, outline, minY, maxY, if type(priority) == "number" then priority else 0), nil
end

-- All grounds from these markers, ordered by id. Mistakes are left out and named in the second list.
function GroundScan.read(markers: { Instance }, siteId: string): ({ Types.Ground }, { string })
	local list: { Types.Ground } = {}
	local problems: { string } = {}
	local seen: { [string]: boolean } = {}
	for _, marker in markers do
		local ground, problem = readOne(marker, siteId)
		if ground and seen[ground.id] then
			problem = "GroundId is used twice"
		elseif ground then
			seen[ground.id] = true
			table.insert(list, ground)
		end
		if problem then
			table.insert(problems, `{marker:GetFullName()}: {problem}`)
		end
	end
	table.sort(list, function(a: Types.Ground, b: Types.Ground): boolean
		return a.id < b.id
	end)
	return list, problems
end

-- The grounds of one site, from everything tagged below `folder`.
function GroundScan.site(folder: Instance, siteId: string): ({ Types.Ground }, { string })
	local markers: { Instance } = {}
	for _, marker in CollectionService:GetTagged(Grounds.tag) do
		if marker:IsDescendantOf(folder) then
			table.insert(markers, marker)
		end
	end
	return GroundScan.read(markers, siteId)
end

return table.freeze(GroundScan)
