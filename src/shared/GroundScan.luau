--!strict
-- Reads the grounds of a site from the parts tagged CatchGround (docs/TECHNIK.md, section 7).
-- A part without `Outline` counts with its own outline: a box, or an upright cylinder. Several parts with the same GroundId
-- are one ground. `Outline` = "x,z x,z ..." in studs from the middle of the part, turned with it.

local CollectionService = game:GetService("CollectionService")

local Types = require(script.Parent.Types)
local Grounds = require(script.Parent.Config.Grounds)
local GroundMap = require(script.Parent.Logic.GroundMap)

local GroundScan = {}

-- Shape of one part, or a word about what is wrong with it.
function GroundScan.shape(part: BasePart): (Types.GroundShape?, string?)
	local at, size = part.CFrame, part.Size
	local center = Vector2.new(at.X, at.Z)
	local text = part:GetAttribute(Grounds.attributes.outline)
	if part:IsA("Part") and part.Shape == Enum.PartType.Cylinder and text == nil then
		if math.abs(at.RightVector.Y) < 0.99 then
			return nil, "the cylinder does not stand upright"
		end
		return { center = center, radius = math.min(size.Y, size.Z) / 2, low = at.Y - size.X / 2, high = at.Y + size.X / 2 }, nil
	end
	if at.UpVector.Y < 0.99 then
		return nil, "the part is tilted"
	end
	local low, high = at.Y - size.Y / 2, at.Y + size.Y / 2
	local _, yaw = at:ToOrientation()
	if text == nil then
		return { center = center, half = Vector2.new(size.X / 2, size.Z / 2), yaw = yaw, low = low, high = high }, nil
	end
	local points = if type(text) == "string" then GroundMap.parse(text) else nil
	if points == nil then
		return nil, "Outline is not a list of x,z"
	end
	local outline: { Vector2 } = {}
	for _, point in points do
		local world = at:PointToWorldSpace(Vector3.new(point.X, 0, point.Y))
		table.insert(outline, Vector2.new(world.X, world.Z))
	end
	return { outline = outline, center = center, low = low, high = high }, nil
end

-- All grounds from these parts, ordered by id. Parts with mistakes are left out and named in the second list.
function GroundScan.read(parts: { Instance }): ({ Types.Ground }, { string })
	local shapes: { [string]: { Types.GroundShape } } = {}
	local habitats: { [string]: string } = {}
	local problems: { string } = {}
	for _, part in parts do
		local id = part:GetAttribute(Grounds.attributes.ground)
		local habitat = part:GetAttribute(Grounds.attributes.habitat)
		if not part:IsA("BasePart") then
			table.insert(problems, `{part:GetFullName()}: not a part`)
		elseif type(id) ~= "string" or id == "" then
			table.insert(problems, `{part:GetFullName()}: GroundId is missing`)
		elseif type(habitat) ~= "string" or Grounds.habitats.byId[habitat] == nil then
			table.insert(problems, `{part:GetFullName()}: HabitatId {habitat} is unknown`)
		elseif habitats[id] ~= nil and habitats[id] ~= habitat then
			table.insert(problems, `{part:GetFullName()}: {id} already belongs to {habitats[id]}`)
		else
			local shape, problem = GroundScan.shape(part)
			if shape then
				habitats[id] = habitat
				shapes[id] = shapes[id] or {}
				table.insert(shapes[id], shape)
			else
				table.insert(problems, `{part:GetFullName()}: {problem}`)
			end
		end
	end
	local list: { Types.Ground } = {}
	for id, group in shapes do
		table.insert(list, GroundMap.ground(id, habitats[id], group))
	end
	table.sort(list, function(a: Types.Ground, b: Types.Ground): boolean
		return a.id < b.id
	end)
	return list, problems
end

-- The grounds of one site, from everything tagged below `folder`.
function GroundScan.site(folder: Instance): ({ Types.Ground }, { string })
	local parts: { Instance } = {}
	for _, part in CollectionService:GetTagged(Grounds.tag) do
		if part:IsDescendantOf(folder) then
			table.insert(parts, part)
		end
	end
	return GroundScan.read(parts)
end

return table.freeze(GroundScan)
