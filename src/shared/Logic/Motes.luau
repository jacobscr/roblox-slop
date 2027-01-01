--!strict
-- Where the seeds rise that mark a catch ground from far away: a loose grid of places inside its line, and which of them
-- are worth a particle emitter for this camera. Pure functions; Controllers/MoteController shows them.

local GroundMap = require(script.Parent.GroundMap)
local Types = require(script.Parent.Parent.Types)

local Motes = {}

export type Place = { ground: number, x: number, z: number } -- index in the list of grounds

Motes.PITCH = 17 -- studs between two places
Motes.RIM = 4 -- studs to the line that stay free: a seed never rises over a way

local PLACE = 0.3 -- how far a place stands off its grid point, in pitches

-- All places of these grounds. Every ground has at least one, its deepest point.
function Motes.places(grounds: { Types.Ground }): { Place }
	local list: { Place } = {}
	local pitch = Motes.PITCH
	for index, ground in grounds do
		local before = #list
		for i = math.floor(ground.low.X / pitch), math.floor(ground.high.X / pitch) do
			for k = math.floor(ground.low.Y / pitch), math.floor(ground.high.Y / pitch) do
				local rng = Random.new((i * 73856093 + k * 19349663 + 29) % 2147483647)
				local x = (i + 0.5 + rng:NextNumber(-PLACE, PLACE)) * pitch
				local z = (k + 0.5 + rng:NextNumber(-PLACE, PLACE)) * pitch
				if GroundMap.depth(ground, x, z) > Motes.RIM then
					table.insert(list, { ground = index, x = x, z = z })
				end
			end
		end
		if #list == before then
			local best, deep = Vector2.zero, -math.huge
			for x = ground.low.X, ground.high.X, 3 do
				for z = ground.low.Y, ground.high.Y, 3 do
					local depth = GroundMap.depth(ground, x, z)
					if depth > deep then
						best, deep = Vector2.new(x, z), depth
					end
				end
			end
			table.insert(list, { ground = index, x = best.X, z = best.Y })
		end
	end
	return list
end

-- The places to show, as indices: first the nearest one of every ground in view, then whatever is close, `limit` at most.
function Motes.choose(places: { Place }, x: number, z: number, view: number, limit: number): { number }
	local near: { { index: number, distance: number, first: boolean } } = {}
	local first: { [number]: { index: number, distance: number, first: boolean } } = {}
	for index, place in places do
		local dx, dz = place.x - x, place.z - z
		local distance = math.sqrt(dx * dx + dz * dz)
		if distance <= view then
			local one = { index = index, distance = distance, first = false }
			table.insert(near, one)
			local other = first[place.ground]
			if other == nil or distance < other.distance then
				first[place.ground] = one
			end
		end
	end
	for _, one in first do
		one.first = true
	end
	table.sort(near, function(a, b): boolean
		if a.first ~= b.first then
			return a.first
		end
		return a.distance < b.distance
	end)
	local list: { number } = {}
	for index = 1, math.min(limit, #near) do
		list[index] = near[index].index
	end
	return list
end

return table.freeze(Motes)
