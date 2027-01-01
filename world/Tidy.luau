--!strict
-- The last hand over everything that grows or lies around (Growth), when the buildings stand already: looks at the ground
-- under the whole foot and not only under the middle. Trees sit on their lowest root, stones on their lowest side, nothing
-- hangs, drowns, stands on a way or sticks in a rock or a house. What cannot stand well moves a few studs or goes.
-- Measured by tools/placement.py; reach of every foot: Feet.

local Workspace = game:GetService("Workspace")

local Feet = require(script.Parent.Feet) :: { [string]: { foot: number, low: number, body: number } }
local Models = require(script.Parent.Models)

local v3 = Vector3.new

local Tidy = {}

export type Way = { points: { Vector3 }, half: number, x1: number, x2: number, z1: number, z2: number }
export type Circle = { x: number, z: number, radius: number }
type Thing = {
	name: string, what: string, parts: { BasePart }, mover: Model?, trunk: BasePart?,
	at: Vector3, scale: number, rank: number, foot: number, body: number,
}

local ENDINGS = { "_far_wood", "_far_leaves", "_far_rock", "_far", "_wood", "_stalk", "_leaves", "_rock", "_glow" }
local function baseOf(name: string): string
	for _, ending in ENDINGS do
		if string.sub(name, -#ending) == ending then
			return string.sub(name, 1, -#ending - 1)
		end
	end
	return name
end

local function kindOf(name: string): string?
	if string.find(name, "^tree_") or name == "giant" then
		return "tree"
	elseif string.find(name, "^bush_") then
		return "bush"
	elseif name == "reeds" or name == "glow_reed" then
		return "reed"
	elseif name == "log" then
		return "log"
	elseif string.find(name, "^cliff_") and not string.find(name, "far") then
		return "cliff"
	elseif string.find(name, "^boulder") or string.find(name, "^outcrop") or string.find(name, "^slab") or string.find(name, "^rubble") then
		return "rock"
	end
	return nil
end
local RANK = { cliff = 0, rock = 1, tree = 2, log = 3, bush = 4, reed = 5 }

-- `clear`: circles that stay empty; a thing that moves may not move into one.
function Tidy.run(origin: Vector3, growths: { Instance }, solids: { Instance }, ways: { Way }, clear: { Circle }): { [string]: number }
	local land = RaycastParams.new()
	land.FilterType, land.FilterDescendantsInstances, land.IgnoreWater = Enum.RaycastFilterType.Include, { Workspace.Terrain :: Instance }, true
	local wet = RaycastParams.new()
	wet.FilterType, wet.FilterDescendantsInstances, wet.IgnoreWater = Enum.RaycastFilterType.Include, { Workspace.Terrain :: Instance }, false
	local hard = OverlapParams.new()
	hard.FilterType, hard.RespectCanCollide, hard.MaxParts = Enum.RaycastFilterType.Include, true, 6
	local inside = table.clone(solids)
	table.move(growths, 1, #growths, #inside + 1, inside)
	hard.FilterDescendantsInstances = inside
	local probe = Instance.new("Part")
	probe.Shape, probe.Anchored, probe.CanCollide = Enum.PartType.Ball, true, false

	local counts = { things = 0, moved = 0, lowered = 0, slope = 0, way = 0, water = 0, rock = 0, near = 0, hidden = 0 }

	local function ground(x: number, z: number, from: number): number?
		local hit = Workspace:Raycast(v3(x, from + 9, z), v3(0, -34, 0), land)
		return hit and hit.Position.Y
	end
	local function water(x: number, z: number, from: number): number?
		local hit = Workspace:Raycast(v3(x, from + 14, z), v3(0, -40, 0), wet)
		return if hit and hit.Material == Enum.Material.Water then hit.Position.Y else nil
	end
	-- studs to the edge of the nearest way at about this height
	local function trod(x: number, y: number, z: number): number
		local best = 99
		x, y, z = x - origin.X, y - origin.Y, z - origin.Z
		for _, way in ways do
			if x < way.x1 or x > way.x2 or z < way.z1 or z > way.z2 then
				continue
			end
			for index = 1, #way.points - 1 do
				local a, b = way.points[index], way.points[index + 1]
				local dx, dz = b.X - a.X, b.Z - a.Z
				local t = math.clamp(((x - a.X) * dx + (z - a.Z) * dz) / math.max(dx * dx + dz * dz, 1e-6), 0, 1)
				if math.abs(a.Y + (b.Y - a.Y) * t - y) < 9 then
					best = math.min(best, math.sqrt((a.X + dx * t - x) ^ 2 + (a.Z + dz * t - z) ^ 2) - way.half)
				end
			end
		end
		return best
	end

	-- what belongs together has the same pivot
	local things: { Thing } = {}
	local byPlace: { [string]: Thing } = {}
	local trunks: { BasePart } = {}
	local all: { Instance } = {}
	for _, growth in growths do
		local list = growth:GetDescendants()
		table.move(list, 1, #list, #all + 1, all)
	end
	for _, part in all do
		if not part:IsA("BasePart") or (part.Parent and part.Parent.Name == "Steps") then
			continue
		elseif part.Name == "Trunk" then
			table.insert(trunks, part)
			continue
		end
		local name = baseOf(part.Name)
		local what, feet = kindOf(name), Feet[name]
		if not what or (not feet and what ~= "cliff") then
			continue
		end
		local at = part:GetPivot().Position
		local key = string.format("%s %.1f %.1f %.1f", name, at.X, at.Y, at.Z)
		local thing = byPlace[key]
		if thing == nil then
			local source = Models.original(part.Name)
			local scale = if source then part.Size.Y / math.max(source.Size.Y, 0.01) else 1
			local parent = part.Parent
			thing = {
				name = name, what = what, parts = {}, at = at, scale = scale, rank = RANK[what], foot = if feet then feet.foot * scale else 8, body = if feet then feet.body * scale else 8, trunk = nil,
				mover = if parent and parent:IsA("Model") and parent:HasTag("React") then parent else nil,
			} :: Thing
			byPlace[key] = thing
			table.insert(things, thing)
		end
		table.insert(thing.parts, part)
	end
	local trees: { [string]: BasePart } = {}
	for _, trunk in trunks do
		local foot = (trunk.CFrame * CFrame.new(0, 1 - trunk.Size.Y / 2, 0)).Position
		trees[string.format("%.0f %.0f", foot.X * 2, foot.Z * 2)] = trunk
	end
	for _, thing in things do
		if thing.what == "tree" then
			thing.trunk = trees[string.format("%.0f %.0f", thing.at.X * 2, thing.at.Z * 2)]
		end
	end
	table.sort(things, function(a, b)
		if a.rank ~= b.rank then
			return a.rank < b.rank
		elseif a.body ~= b.body then
			return a.body > b.body
		end
		return a.at.X < b.at.X
	end)
	counts.things = #things

	local stands: { [Vector3]: { { x: number, z: number, y: number, reach: number, plant: boolean } } } = {}
	local function crowded(x: number, y: number, z: number, reach: number, plant: boolean): boolean
		for dx = -1, 1 do
			for dz = -1, 1 do
				for _, other in stands[v3(x // 16 + dx, 0, z // 16 + dz)] or {} do
					local room = if plant and other.plant then 0.75 else 0.9
					if math.abs(other.y - y) < 8 and (other.x - x) ^ 2 + (other.z - z) ^ 2 < ((other.reach + reach) * room) ^ 2 then
						return true
					end
				end
			end
		end
		return false
	end

	-- height of the pivot at (x, z), or what is wrong there
	local function seat(thing: Thing, x: number, z: number): (number?, string?)
		local what, scale = thing.what, thing.scale
		if what == "cliff" then -- only keeps off the ways
			local part = thing.parts[1]
			local half, by = part.Size / 2, v3(x, 0, z) - v3(thing.at.X, 0, thing.at.Z)
			for a = -0.84, 0.85, 0.42 do
				for b = -0.84, 0.85, 0.42 do
					for _, up in { 3 - half.Y, 0, half.Y } do -- its head as well: a wall from below can come up through a bridge
						local spot = part.CFrame * v3(a * half.X, up, b * half.Z) + by
						if trod(spot.X, spot.Y, spot.Z) < 1 then
							return nil, "way"
						end
					end
				end
			end
			return thing.at.Y, nil
		end
		local middle = ground(x, z, thing.at.Y)
		if middle == nil then
			return nil, "slope"
		elseif what ~= "rock" and what ~= "log" then -- in the rock or under an overhang nothing grows
			local sky = Workspace:Raycast(v3(x, thing.at.Y + 70, z), v3(0, -110, 0), land)
			if sky and sky.Position.Y > middle + 2 then
				return nil, "slope"
			end
		end
		local ring = if what == "bush" then thing.body * 0.5 elseif what == "rock" then thing.foot * 0.6 else thing.foot * 0.8
		local heights = { middle }
		for turn = 0, 7 do
			local y = ground(x + math.cos(turn * math.pi / 4) * ring, z + math.sin(turn * math.pi / 4) * ring, thing.at.Y)
			table.insert(heights, y or middle - 20)
			if what == "tree" then
				y = ground(x + math.cos(turn * math.pi / 4 + 0.4) * ring * 1.25, z + math.sin(turn * math.pi / 4 + 0.4) * ring * 1.25, thing.at.Y)
				table.insert(heights, y or middle - 20)
			end
		end
		table.sort(heights)
		local low, spread = heights[1], heights[#heights] - heights[1]
		local y: number
		if what == "rock" then
			y = math.min(thing.at.Y, heights[2] + 0.5 * scale)
			local top = -math.huge
			for _, part in thing.parts do
				top = math.max(top, part.Position.Y + part.Size.Y * 0.36)
			end
			if top + y - thing.at.Y < heights[6] then -- nobody sees it
				return nil, "hidden"
			end
			if trod(x, middle, z) < thing.body + 1 then
				return nil, "way"
			end
			return y, nil
		elseif what == "tree" then
			if spread > 2.6 * scale + 0.6 then
				return nil, "slope"
			end
			y = low - 0.3 * scale
		elseif what == "log" then
			if spread > 2 then
				return nil, "slope"
			end
			y = heights[3]
		elseif what == "bush" then
			if spread > 1.5 * scale + 0.4 then
				return nil, "slope"
			end
			y = math.min(middle, heights[2]) - 0.15
		else
			if spread > 3 then
				return nil, "slope"
			end
			y = math.min(middle, heights[4])
		end
		if trod(x, middle, z) < (if what == "tree" then math.max(thing.foot * 1.4, thing.body * 0.6) else thing.body) + 1 then
			return nil, "way"
		end
		local level = water(x, z, middle)
		if what == "reed" then
			if level == nil then
				for turn = 0, 7 do
					level = level or water(x + math.cos(turn * math.pi / 4) * 4, z + math.sin(turn * math.pi / 4) * 4, middle)
				end
			end
			if level == nil or level - middle > 1.6 or level - middle < -2 then
				return nil, "water"
			end
		elseif level and level > middle + 0.2 then
			return nil, "water"
		end
		-- a ball where its wood is: touches it a stone, a house, a trunk?
		local size = if what == "tree" then math.max(thing.foot * 0.9, 2.4) elseif what == "log" then thing.foot * 0.8 else thing.body * 0.9
		probe.Size = Vector3.one * size
		for _, up in if what == "tree" then { 0.5, 1.3 } else { 0.5 } do
			probe.CFrame = CFrame.new(x, y + size * up, z)
			for _, touched in Workspace:GetPartsInPart(probe, hard) do
				if touched ~= thing.trunk and not table.find(thing.parts, touched) then
					return nil, "rock"
				end
			end
		end
		if crowded(x, y, z, if what == "tree" then thing.foot * 0.9 else thing.body * 0.5, true) then
			return nil, "near"
		end
		return y, nil
	end

	local clock = os.clock()
	for _, thing in things do
		local x, z = thing.at.X, thing.at.Z
		local y, why = seat(thing, x, z)
		if y == nil and why ~= "hidden" then
			for step = 1, 24 do
				local angle, far = step * 2.4, 2 + step * 0.28
				local tx, tz = thing.at.X + math.cos(angle) * far, thing.at.Z + math.sin(angle) * far
				local open = true
				for _, circle in clear do
					if (circle.x + origin.X - tx) ^ 2 + (circle.z + origin.Z - tz) ^ 2 < (circle.radius + thing.foot * 0.6) ^ 2 then
						open = false
						break
					end
				end
				if open then
					y = seat(thing, tx, tz)
					if y then
						x, z = tx, tz
						counts.moved += 1
						break
					end
				end
			end
		end
		if y == nil then
			counts[why or "slope"] += 1
			if thing.mover then
				thing.mover:Destroy()
			else
				for _, part in thing.parts do
					part:Destroy()
				end
			end
			if thing.trunk then
				thing.trunk:Destroy()
			end
		else
			local by = v3(x, y, z) - thing.at
			if by.Magnitude > 0.02 then
				counts.lowered += 1
				if thing.mover then
					thing.mover:PivotTo(thing.mover:GetPivot() + by)
				else
					for _, part in thing.parts do
						part.CFrame += by
					end
				end
				if thing.trunk then
					thing.trunk.CFrame += by
				end
			end
			if thing.what ~= "rock" and thing.what ~= "cliff" then
				local box = v3(x // 16, 0, z // 16)
				stands[box] = stands[box] or {}
				table.insert(stands[box], { x = x, z = z, y = y, reach = if thing.what == "tree" then thing.foot * 0.9 else thing.body * 0.5, plant = true })
			end
		end
		if os.clock() - clock > 0.3 then
			task.wait()
			clock = os.clock()
		end
	end
	for _, growth in growths do
		for _, group in growth:GetChildren() do -- groups that lost everything
			if group:IsA("Model") and #group:GetChildren() == 0 then
				group:Destroy()
			end
		end
	end
	probe:Destroy()
	return counts
end

return table.freeze(Tidy)
