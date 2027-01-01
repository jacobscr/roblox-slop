--!strict
-- Where a treat, an animal or a trace stands in a catch ground: on the open ground or on the water, never on a roof or a crown,
-- inside a rock or under a low deck. Server and clients ask here, so both find the same place.

local Workspace = game:GetService("Workspace")

local Types = require(script.Parent.Types)
local GroundMap = require(script.Parent.Logic.GroundMap)
local Grounds = require(script.Parent.Config.Grounds)

local LOW = 3.2 -- an animal needs this much air above the ground
local AIR = 12 -- below a deck that is lower nobody sees it
local RINGS = { 2.5, 5, 7.5 } -- studs around the point, nearest first
local TURNS = 8

local Footing = {}

local onTerrain = RaycastParams.new()
onTerrain.FilterType = Enum.RaycastFilterType.Include
onTerrain.FilterDescendantsInstances = { Workspace.Terrain }
onTerrain.IgnoreWater = false

-- The ground at (x, z), and whether it is open there. nil: no ground in the heights of this area.
local function probe(ground: Types.Ground, x: number, z: number, params: RaycastParams): (Vector3?, boolean)
	local low, high = ground.minY, ground.maxY + Grounds.headroom
	local below = Workspace:Raycast(Vector3.new(x, high, z), Vector3.new(0, low - high - 4, 0), onTerrain)
	if below == nil then
		return nil, false
	end
	local foot = below.Position
	local thing = Workspace:Raycast(foot + Vector3.new(0, LOW, 0), Vector3.new(0, 0.3 - LOW, 0), params)
	if thing then
		return thing.Position, false -- a stone or a root
	end
	local above = Workspace:Raycast(foot + Vector3.new(0, 0.3, 0), Vector3.new(0, AIR, 0), params)
	if above then
		return foot, false
	end
	local top = Workspace:Raycast(foot + Vector3.new(0, AIR, 0), Vector3.new(0, 0.3 - AIR, 0), params)
	if top then
		return top.Position, false -- the ray upwards began inside of it: a rock
	end
	return foot, true
end

-- The open place nearest to `point`, else the best that is there. `ignore`: characters. Second: is it open?
function Footing.find(ground: Types.Ground, x: number, z: number, ignore: { Instance }): (Vector3, boolean)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	params.IgnoreWater = true
	local first, open = probe(ground, x, z, params)
	if first and open then
		return first, true
	end
	for _, radius in RINGS do
		for turn = 0, TURNS - 1 do
			local angle = turn / TURNS * 2 * math.pi
			local x2, z2 = x + math.cos(angle) * radius, z + math.sin(angle) * radius
			if GroundMap.depth(ground, x2, z2) > 0.5 then
				local foot, free = probe(ground, x2, z2, params)
				if foot and free then
					return foot, true
				end
			end
		end
	end
	return first or Vector3.new(x, ground.minY, z), false
end

return Footing
