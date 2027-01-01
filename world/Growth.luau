--!strict
-- Trees, bushes and rocks of a highland site: groups with a reason (wood, bank, foot of a wall, dry crest), large things in the
-- middle and small ones around them, gaps between the groups. Grass and ferns are not here, GroundCoverController shows them
-- around the camera. Colours: Look.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local Look = require(script.Parent.Look)
local Models = require(script.Parent.Models)

local Growth = {}

local v3 = Vector3.new
local CELL = 23
local PIECES = { "", "_wood", "_stalk", "_leaves", "_rock", "_glow", "_far", "_far_wood", "_far_leaves", "_far_rock" } -- _far: coarse copy, DistanceController

export type Site = {
	origin: Vector3, half: number, seed: number,
	height: (number, number) -> (number, number),
	water: (number, number, number) -> number?,
	woods: (number, number) -> number,
	trod: (number, number) -> (number, string?),
	caves: { any }?, -- no rock in front of their mouths
	keep: { { x: number, z: number, radius: number } }, -- nothing grows here
	quiet: { { x: number, z: number, radius: number } }, -- no facing rock here (mouths of caves, falls)
	cliffs: { { any } }?, -- by hand: model, x, y, z, yaw, scale; where the search leaves a wall bare
	zone: (number, number, number) -> string, -- name of the plant list
}
-- name, how many (from, to), scale, distance from the middle of the group, half width, kind: t = tree, b = bush, r = rock
type Kind = { any }
local LISTS: { [string]: { { Kind } } } = {
	forest = {
		{ { "tree_moss", 1, 2, 1.15, 7, 5, "t" }, { "tree_highland", 0, 1, 1.25, 10, 5, "t" }, { "tree_moss_young", 1, 2, 1.1, 11, 2, "t" }, { "bush_broad", 2, 3, 1.1, 11, 2.6, "b" }, { "boulder_small", 0, 2, 1, 9, 2.5, "r" } },
		{ { "tree_moss_olive", 1, 1, 1.3, 4, 5, "t" }, { "tree_moss", 1, 1, 0.9, 10, 4, "t" }, { "log", 0, 1, 1, 9, 5, "b" }, { "bush_cane", 1, 2, 1, 11, 2.6, "b" } },
		{ { "tree_highland", 1, 2, 1.3, 7, 5, "t" }, { "boulder_medium", 1, 1, 1, 6, 5, "r" }, { "boulder_small", 1, 2, 1, 10, 2.5, "r" }, { "bush_broad", 1, 3, 1, 11, 2.6, "b" }, { "tree_highland_young", 0, 2, 1, 11, 2, "t" } },
	},
	meadow = {
		{ { "tree_highland", 1, 1, 1.05, 2, 5, "t" }, { "tree_highland_young", 1, 2, 1, 9, 2, "t" }, { "bush_broad", 1, 3, 1, 9, 2.6, "b" }, { "boulder_small", 0, 2, 1, 7, 2.5, "r" } },
		{ { "tree_highland_olive", 1, 2, 1, 6, 5, "t" }, { "bush_cane", 1, 2, 1, 9, 2.6, "b" } },
		{ { "outcrop_a", 1, 1, 1.1, 2, 6, "r" }, { "boulder_medium", 0, 1, 0.9, 8, 5, "r" }, { "boulder_small", 1, 3, 1, 10, 2.5, "r" }, { "bush_dry", 1, 2, 1, 10, 2.6, "b" } },
		{ { "bush_broad", 2, 4, 1.15, 7, 2.6, "b" }, { "bush_dry", 1, 2, 0.9, 9, 2.6, "b" }, { "boulder_small", 0, 1, 1.2, 4, 2.5, "r" } },
	},
	field = {
		{ { "tree_rust", 1, 2, 1, 5, 4, "t" }, { "tree_rust_young", 1, 2, 1, 9, 2, "t" }, { "bush_dry", 1, 3, 1, 10, 2.6, "b" } },
		{ { "outcrop_b", 1, 2, 1.2, 4, 4, "r" }, { "boulder_small", 1, 3, 1, 10, 2.5, "r" }, { "bush_dry", 1, 2, 1, 9, 2.6, "b" } },
		{ { "bush_dry", 2, 4, 1, 8, 2.6, "b" }, { "bush_cane", 0, 2, 1, 9, 2.6, "b" } },
		{ { "tree_highland_olive", 1, 1, 1, 2, 5, "t" }, { "bush_broad", 1, 2, 1, 8, 2.6, "b" } },
	},
	hill = {
		{ { "tree_rust", 1, 1, 0.95, 3, 4, "t" }, { "bush_cane", 1, 3, 1.1, 8, 2.6, "b" }, { "boulder_small", 1, 2, 1, 9, 2.5, "r" } },
		{ { "giant", 1, 1, 0.75, 2, 7, "t" }, { "bush_cane", 1, 3, 1, 11, 2.6, "b" } },
		{ { "outcrop_a", 1, 1, 1, 2, 6, "r" }, { "bush_broad", 1, 2, 1, 9, 2.6, "b" } },
	},
	crest = {
		{ { "tree_highland_young", 1, 2, 1.2, 6, 2, "t" }, { "bush_dry", 1, 3, 1, 8, 2.6, "b" }, { "boulder_small", 1, 2, 1, 8, 2.5, "r" } },
		{ { "slab_tilted", 1, 1, 1, 2, 6, "r" }, { "boulder_small", 1, 3, 1, 9, 2.5, "r" }, { "bush_dry", 0, 2, 1, 9, 2.6, "b" } },
		{ { "tree_highland", 1, 1, 0.9, 2, 5, "t" }, { "boulder_medium", 1, 1, 0.9, 8, 5, "r" } },
	},
	bank = {
		{ { "reeds", 2, 4, 1, 8, 2, "w" }, { "glow_reed", 1, 3, 1.2, 8, 1, "w" }, { "boulder_small", 1, 2, 0.9, 7, 2.5, "r" }, { "bush_broad", 0, 1, 0.9, 10, 2.6, "b" } },
		{ { "boulder_medium", 1, 1, 0.8, 3, 4.5, "r" }, { "boulder_small", 2, 3, 0.9, 8, 2.5, "r" }, { "reeds", 1, 3, 1, 9, 2, "w" } },
		{ { "glow_reed", 2, 5, 1.2, 7, 1, "w" }, { "rubble_cluster", 1, 1, 0.9, 4, 4, "r" }, { "tree_moss_young", 0, 1, 1, 9, 2, "t" } },
	},
}
local GAPS = { forest = 0.1, meadow = 0.34, field = 0.36, hill = 0.24, crest = 0.3, bank = 0.28 }

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { Workspace.Terrain :: Instance }
params.IgnoreWater = true

local function free(list: { { x: number, z: number, radius: number } }, x: number, z: number, more: number): boolean
	for _, circle in list do
		if (circle.x - x) ^ 2 + (circle.z - z) ^ 2 < (circle.radius + more) ^ 2 then
			return false
		end
	end
	return true
end

-- Too small for a shadow worth its price: hundreds of them stand on the map.
local FLAT: { [string]: boolean } = { boulder_small = true, rubble_cluster = true, flower_nod = true, flower_umbel = true, fern = true, glow_reed = true, reeds = true, log = true }

function Growth.put(parent: Instance, name: string, at: CFrame, scale: number | Vector3, solid: boolean?): boolean
	local now, found = Look.now(), false
	for _, piece in PIECES do
		local source = Models.original(name .. piece)
		if not source then
			continue
		end
		found = true
		local far = string.sub(piece, 1, 4) == "_far"
		local rock = piece == "_rock" or piece == "_far_rock" or piece == "_far" or (piece == "" and source.Material == Enum.Material.Rock)
		local part = Models.put(parent, name .. piece, at, scale, {
			solid = solid and rock and not far, material = if rock then now.stone.material else source.Material,
			color = if rock then now.stone.color elseif piece == "_leaves" or piece == "_far_leaves" then now.leaf else nil,
			shadow = piece ~= "_glow" and not far and not FLAT[name] and not (piece == "_wood" and string.sub(name, 1, 5) == "bush_"),
		})
		part.RenderFidelity = Enum.RenderFidelity.Performance -- a tenth fewer triangles, no difference to be seen
		if far then
			part.LocalTransparencyModifier = 1
		end
		if piece == "_leaves" or piece == "_far_leaves" then
			part.DoubleSided = true
		end
	end
	return found
end

-- The trunk one bumps into; the mesh itself does not collide.
local function trunk(parent: Instance, at: CFrame, wide: number, tall: number)
	local part = Instance.new("Part")
	part.Name = "Trunk"
	part.Anchored, part.CanTouch, part.CanQuery, part.CastShadow, part.Transparency = true, false, true, false, 1
	part.Size = v3(wide, tall, wide)
	part.CFrame = at * CFrame.new(0, tall / 2 - 1, 0)
	part.Parent = parent
end

local function bending(group: Model, name: string, at: CFrame): Model
	local model = Instance.new("Model")
	model.Name = name
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model.WorldPivot = at
	model:SetAttribute("Kind", "grass")
	CollectionService:AddTag(model, "React")
	model.Parent = group
	return model
end

local WIDE = { tree_moss = 3.2, tree_moss_olive = 3.2, tree_highland = 2.2, tree_highland_olive = 2.2, tree_rust = 1.8, giant = 4 }

-- Walls of rock get real cliffs in front of them, as wide and high as the wall.
local FACES = { { "cliff_wide", 30.5, 27.2, 13.7 }, { "cliff_tall", 39.9, 38.8, 17 }, { "cliff_back", 40.5, 35.8, 6.1 }, { "cliff_wide", 30.5, 27.2, 13.7 }, { "cliff_back", 40.5, 35.8, 6.1 } }
-- `again`: a second round at the very end for walls that are still bare. It measures its distances in space and not on the
-- plan, so a wall below a building gets its rock too. It has its own dice, so nothing else on the island moves.
export type Again = { all: Instance, keep: { { x: number, z: number, radius: number } }, busy: { { at: Vector3, radius: number, strict: boolean? } } }
function Growth.faces(site: Site, parent: Instance, again: Again?): number
	local rng = Random.new(site.seed + (if again then 41 else 1))
	local covered = RaycastParams.new()
	covered.FilterType, covered.IgnoreWater, covered.RespectCanCollide = Enum.RaycastFilterType.Include, true, true
	covered.FilterDescendantsInstances = { if again then again.all else parent, Workspace.Terrain :: Instance }
	local function bare(front: Vector3, into: Vector3, foot: number, tall: number): boolean
		local across, open = v3(-into.Z, 0, into.X), 0
		for _, part in { -9, 0, 9 } do
			for _, height in { 0.3, 0.7 } do
				local hit = Workspace:Raycast(site.origin + v3(front.X, foot + tall * height, front.Z) + across * part - into * 9, into * 46, covered)
				if hit and hit.Instance == Workspace.Terrain then
					open += 1
				end
			end
		end
		return open >= 4
	end
	local function inUse(front: Vector3, into: Vector3, foot: number, tall: number, room: number): boolean
		for _, one in (again :: Again).busy do
			local flat = (one.at - front) * v3(1, 0, 1)
			if math.abs(flat:Dot(into) - 4) < one.radius + (if one.strict then 7 else room) and math.abs(flat:Dot(v3(-into.Z, 0, into.X))) < one.radius + 13 and one.at.Y > foot - one.radius and one.at.Y < foot + tall + one.radius * 0.5 then
				return true
			end
		end
		return false
	end
	local count = 0
	local taken: { Vector3 } = {}
	for pass = 1, 2 do -- first the real walls, then bare steep slopes: rock shows through there too
		for x = -site.half, site.half, 11 do
			for z = -site.half, site.half, 11 do
				local px, pz = x + rng:NextNumber(-4, 4), z + rng:NextNumber(-4, 4)
				local h, outside = site.height(px, pz)
				if outside > 0 then
					continue
				end
				local gx, gz = site.height(px + 5, pz) - site.height(px - 5, pz), site.height(px, pz + 5) - site.height(px, pz - 5)
				local slope = math.sqrt(gx * gx + gz * gz) / 10
				if slope < (if pass == 1 then 1.35 else 0.95) then
					continue
				end
				local into = v3(gx, 0, gz).Unit
				local function march(sign: number): (number, number)
					local far, y = 0, h
					while far < 40 do
						local after = site.height(px + into.X * sign * (far + 3), pz + into.Z * sign * (far + 3))
						if (after - y) * sign < 1.8 then
							break
						end
						far, y = far + 3, after
					end
					return far, y
				end
				local down, foot = march(-1)
				local back, top = march(1)
				local tall = top - foot
				if tall < (if pass == 1 then 15 else 20) then
					continue
				end
				local away = into * -(down + 1)
				local front = v3(px, 0, pz) + away
				local thin = false
				if again then
					thin = inUse(front, into, foot, tall, 7) -- something passes close by: a thin face may still fit behind it
					if not free(again.keep, front.X, front.Z, 4) or not bare(front, into, foot, tall) or (thin and inUse(front, into, foot, tall, -1)) then
						continue
					end
				elseif not free(site.keep, front.X, front.Z, 4) or not free(site.quiet, px, pz, 8) or not free(site.quiet, front.X, front.Z, 8) then
					continue
				end
				local face = FACES[if tall < 24 then 1 else rng:NextInteger(2, 5)]
				local side = v3(-into.Z, 0, into.X) * 12
				local space = math.min((site.trod(front.X, front.Z)), (site.trod(front.X + side.X, front.Z + side.Z)), (site.trod(front.X - side.X, front.Z - side.Z)))
				local deep = 1
				if space < (if pass == 1 then -1 else 7) then
					continue
				elseif space < 6 or thin then -- a way runs along the wall: only a thin face
					face, deep = FACES[5], 0.75
				end
				-- and no way may run through the rock: only along its foot or on top of it
				local across = v3(-into.Z, 0, into.X)
				local through = false
				for _, part in { -0.5, -0.25, 0, 0.25, 0.5 } do
					for _, far in { 0, 4, 8 } do
						local at = front + across * (face[2] * part) + into * far
						if (site.trod(at.X, at.Z)) < 0.5 and site.height(at.X, at.Z) < foot + tall - 4 then
							through = true
						end
						for _, cave in site.caves or {} do
							for _, point in cave.points or {} do
								if (point - v3(at.X, point.Y, at.Z)).Magnitude < 7 and point.Y > foot - 6 and point.Y < foot + tall then
									through = true
								end
							end
						end
					end
				end
				if again and not through then -- the second round looks closer: every two studs, also in front of the face
					for along = -face[2] * 0.75, face[2] * 0.75, 2 do
						for far = -6, 10, 2 do
							local at = front + across * along + into * far
							local level = site.height(at.X, at.Z)
							if (site.trod(at.X, at.Z)) < 2 and level > foot - 2 and level < foot + tall + 2 then
								through = true
							end
						end
					end
				end
				if through then
					continue
				end
				local up = math.clamp((tall + 1) / face[3] * rng:NextNumber(0.78, 1.02), 0.45, 1.6)
				local wide = math.clamp(up * rng:NextNumber(1, 1.4), 0.7, 1.6)
				local clear = true
				for _, other in taken do
					if ((other - front) * v3(1, 0, 1)).Magnitude < face[2] * wide * (if pass == 1 then 0.55 else 0.8) and math.abs(other.Y - foot) < 22 then
						clear = false
						break
					end
				end
				if not clear then
					continue
				end
				if again then -- now that its size is known: nothing that flies, rides or lands may meet any part of it
					for _, one in again.busy do
						local flat = (one.at - front) * v3(1, 0, 1)
						if math.abs(flat:Dot(across)) < face[2] * wide / 2 + 3 and math.abs(flat:Dot(into) - 3) < one.radius * 0.5 + 5 and one.at.Y > foot - 2 and one.at.Y < foot + face[3] * up + 3 then
							clear = false
							break
						end
					end
					if not clear then
						continue
					end
				end
				table.insert(taken, v3(front.X, foot, front.Z))
				-- where the wall really is, low and high
				local function wall(part: number): Vector3?
					local from = site.origin + v3(front.X, foot + tall * part, front.Z) - into * 12
					local hit = Workspace:Raycast(from, into * 48, params)
					return hit and hit.Position
				end
				local low, high = wall(0.25), wall(0.75)
				if not low or not high then
					continue
				end
				local lean = math.clamp(math.atan(((high - low) * v3(1, 0, 1)):Dot(into) / (high.Y - low.Y)), -0.1, if pass == 1 then 0.6 else 0.8)
				local turn = CFrame.lookAt(Vector3.zero, -into) * CFrame.Angles(0, rng:NextNumber(-0.14, 0.14), 0) * CFrame.Angles(lean, 0, rng:NextNumber(-0.05, 0.05))
				local base = low - turn.UpVector * (tall * 0.25 / math.cos(lean) + 2)
				if Growth.put(parent, face[1], turn + base + turn.LookVector * (if deep < 1 then -0.6 else face[4] * wide * 0.08), v3(wide, up / math.cos(lean), wide * deep), true) then
					count += 1
				end
			end
		end
	end
	if again then
		return count
	end
	for _, one in site.cliffs or {} do
		local at = CFrame.new(site.origin + v3(one[2], one[3], one[4])) * CFrame.Angles(0, math.rad(one[5]), 0)
		if Growth.put(parent, one[1], at, one[6], true) then
			count += 1
		end
	end
	return count + Growth.ledges(site, parent, taken)
end

-- A way that climbs round a mountain: the wall on its inner side gets a thin face of rock, the way stays as wide as it is.
function Growth.winding(site: Site, parent: Instance, points: { Vector3 }, middle: Vector3, mouths: { { x: number, z: number, radius: number } }): number
	local rng = Random.new(site.seed + 17)
	local count = 0
	local last: Vector3? = nil
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		for step = 0, 1, 0.25 do
			local at = a:Lerp(b, step)
			local into = ((middle - at) * v3(1, 0, 1)).Unit
			if last and ((at - last) * v3(1, 0, 1)).Magnitude < 15 then
				continue
			end
			for storey = 0, 2 do -- between two turns the wall is up to fifty studs high
				local lift = storey * 17
				local function wall(height: number): RaycastResult?
					return Workspace:Raycast(site.origin + at + v3(0, lift + height, 0), into * 30, params)
				end
				local low, high = wall(4), wall(11)
				if not low or not high or low.Distance < 5 or not free(mouths, low.Position.X - site.origin.X, low.Position.Z - site.origin.Z, 6) then
					break
				end
				local top = Workspace:Raycast(high.Position + into * 5 + v3(0, 16, 0), v3(0, -24, 0), params)
				local tall = math.clamp((if top then top.Position.Y else high.Position.Y + 9) - site.origin.Y - at.Y - lift + 1.5, 10, 24)
				-- cliff_narrow has loose blocks at its foot: above the ground floor they would hang in the air
				local name = if rng:NextNumber() < 0.45 or storey > 0 then "cliff_back" else "cliff_narrow"
				local up = tall / (if name == "cliff_back" then 35.8 else 42.8)
				local lean = math.clamp(math.atan((high.Distance - low.Distance) / 7), -0.1, 0.6)
				local turn = CFrame.lookAt(Vector3.zero, -into) * CFrame.Angles(0, rng:NextNumber(-0.15, 0.15), 0) * CFrame.Angles(lean, 0, rng:NextNumber(-0.06, 0.06))
				local base = low.Position - turn.UpVector * (4.5 / math.cos(lean))
				local wide = if name == "cliff_back" then rng:NextNumber(0.5, 0.68) else rng:NextNumber(0.75, 1)
				-- where the mountain turns away, the edge of a flat face would hang in the air
				local across = v3(-into.Z, 0, into.X) * ((if name == "cliff_back" then 40.5 else 17) * wide * 0.5)
				for _, sign in { -1, 1 } do
					local edge = Workspace:Raycast(site.origin + at + across * sign + v3(0, lift + 7, 0), into * 40, params)
					if not edge or edge.Distance > low.Distance + 7 then
						wide *= 0.62
					end
				end
				if Growth.put(parent, name, turn + base + turn.LookVector * (if storey > 0 then -1.2 elseif low.Distance > 7 then 0 else -0.8), v3(wide, up / math.cos(lean), if storey == 0 then 0.5 else 0.75), true) then
					count += 1
					last = at
				end
			end
		end
	end
	for _, part in parent:GetChildren() do -- this side of the mountain lies in the shade, bare stone would look black beside the ground
		if part:IsA("BasePart") then
			local is = part.Color
			part.Color = Color3.new(math.min(is.R * 1.28, 1), math.min(is.G * 1.28, 1), math.min(is.B * 1.28, 1))
		end
	end
	return count
end

-- The last look at walls that people see from afar: where nothing but ground still shows, a block of rock sits in it
-- with something growing above, or brackets of fungus. Has its own dice and runs at the end, so nothing else moves.
function Growth.patch(site: Site, parent: Instance, all: Instance, busy: { { at: Vector3, radius: number, strict: boolean? } }, areas: { { x: number, z: number, radius: number, fungus: boolean? } }): number
	local rng = Random.new(site.seed + 29)
	local count = 0
	local rocks = RaycastParams.new()
	rocks.FilterType, rocks.IgnoreWater, rocks.RespectCanCollide = Enum.RaycastFilterType.Include, true, true
	rocks.FilterDescendantsInstances = { all, Workspace.Terrain :: Instance }
	local function bare(at: Vector3, normal: Vector3): boolean -- what one sees when looking straight at the wall
		local side = normal:Cross(Vector3.yAxis).Unit * 2.4
		for _, off in { Vector3.zero, side, -side } do
			local seen = Workspace:Raycast(at + off + normal * 9, normal * -13, rocks)
			if seen and seen.Instance ~= Workspace.Terrain then
				return false
			end
		end
		return true
	end
	local why = { kept = 0, flat = 0, covered = 0, way = 0 }
	for _, area in areas do
		for x = -area.radius, area.radius, 6 do
			for z = -area.radius, area.radius, 6 do
				local px, pz = area.x + x + rng:NextNumber(-2, 2), area.z + z + rng:NextNumber(-2, 2)
				local kind, turned, size = rng:NextNumber(), rng:NextNumber(-0.25, 0.25), rng:NextNumber(0.85, 1.15)
				if x * x + z * z > area.radius ^ 2 then
					continue
				end
				local h = site.height(px, pz)
				local hit = Workspace:Raycast(site.origin + v3(px, h + 9, pz), v3(0, -20, 0), params)
				if not hit or hit.Normal.Y > 0.8 or hit.Normal.Y < 0.05 then
					why.flat += 1
					continue
				elseif not bare(hit.Position, hit.Normal) then
					why.covered += 1
					continue
				end
				local near = hit.Position - site.origin
				local taken = false
				for _, one in busy do -- in space and not on the plan: a wall below a tree on the summit is free
					if (one.at - near).Magnitude < one.radius + 4 then
						taken = true
						break
					end
				end
				if taken then
					why.kept += 1
					continue
				end
				local space = site.trod(px, pz)
				if space < 3 then
					why.way += 1
					continue
				end
				local out = (hit.Normal * v3(1, 0, 1)).Unit
				local lean = math.acos(math.clamp(hit.Normal:Dot(out), -1, 1)) -- how far the wall leans back
				local flat = CFrame.lookAt(Vector3.zero, out)
				if area.fungus and kind < 0.3 and Models.has("mycel_wall_cap") then
					local at = flat * CFrame.Angles(lean * 0.6, turned, 0) + hit.Position - out * 0.6
					for _, piece in { "_cap", "_glow" } do
						local part = Models.put(parent, "mycel_wall" .. piece, at, size, { solid = false })
						part.RenderFidelity = Enum.RenderFidelity.Performance
					end
				else
					-- a block that sits in the slope, two thirds of it in the ground, often with a smaller one and something green
					local name = if kind < 0.55 then "outcrop_a" elseif kind < 0.78 then "boulder_medium" else "slab_tilted"
					local scale = (if space < 6 then 0.55 else 0.85) * size
					local turn = flat * CFrame.Angles(turned, turned * 4, turned)
					Growth.put(parent, name, turn + hit.Position - v3(0, 2.6 * scale, 0) - out * 1.6 * scale, scale, true)
					local side = v3(-out.Z, 0, out.X) * (if turned > 0 then 4.5 else -4.5) * scale
					local foot = Workspace:Raycast(hit.Position + side + out * 1.5 + v3(0, 10, 0), v3(0, -22, 0), params)
					if foot and space > 6 then
						Growth.put(parent, "boulder_small", CFrame.new(foot.Position - v3(0, 1.5, 0) - out * 0.8) * CFrame.Angles(turned, kind * 30, turned), size * 1.5, true)
					end
					local ground = Workspace:Raycast(hit.Position - out * 2.5 * scale + v3(0, 12, 0), v3(0, -20, 0), params)
					if ground then
						Growth.put(parent, if kind < 0.6 then "bush_cane" else "bush_dry", CFrame.new(ground.Position - v3(0, 0.7, 0)) * CFrame.Angles(0, kind * 40, 0), size * 0.9, false)
					end
				end
				count += 1
			end
		end
	end
	print("patch", count, why.kept, why.flat, why.covered, why.way)
	return count
end

-- What the cliffs leave bare: a ledge of rock in the slope with something growing on it, in loose rows, small beside a way.
local LEDGES = { { "slab_tilted", 0.95 }, { "boulder_medium", 1.15 }, { "outcrop_a", 0.9 }, { "boulder_medium", 0.9 } }
local ON_LEDGE = { "bush_dry", "bush_cane", "tree_highland_young", "bush_dry", "bush_broad" }
function Growth.ledges(site: Site, parent: Instance, taken: { Vector3 }): number
	local rng = Random.new(site.seed + 13)
	local count = 0
	local stands: { Vector3 } = {}
	for x = -site.half, site.half, 7 do
		for z = -site.half, site.half, 7 do
			local px, pz = x + rng:NextNumber(-3, 3), z + rng:NextNumber(-3, 3)
			local h, outside = site.height(px, pz)
			local gx, gz = site.height(px + 3, pz) - site.height(px - 3, pz), site.height(px, pz + 3) - site.height(px, pz - 3)
			local slope = math.sqrt(gx * gx + gz * gz) / 6
			if outside > 0 or slope < 0.8 or slope > 3 or site.water(px, pz, h) or (site.trod(px, pz)) < 3.4 or not free(site.keep, px, pz, 2) or not free(site.quiet, px, pz, 6) then
				continue
			end
			local at = v3(px, h, pz)
			local narrow = (site.trod(px, pz)) < 7.5
			local clear = true
			for _, other in taken do
				if ((other - at) * v3(1, 0, 1)).Magnitude < 15 and math.abs(other.Y + 14 - h) < 24 then
					clear = false
					break
				end
			end
			for _, other in stands do
				if (other - at).Magnitude < (if narrow then 7.5 else 11) then
					clear = false
					break
				end
			end
			local hit = clear and Workspace:Raycast(site.origin + at + v3(0, 12, 0), v3(0, -24, 0), params)
			if not hit or hit.Normal.Y > 0.86 then
				continue
			end
			table.insert(stands, at)
			local out = ((hit.Normal * v3(1, 0, 1)) :: Vector3).Unit
			local turn = CFrame.lookAt(Vector3.zero, out) * CFrame.Angles(rng:NextNumber(-0.15, 0.15), rng:NextNumber(-0.7, 0.7), rng:NextNumber(-0.12, 0.12))
			local ledge = if narrow then { "boulder_small", 1.25 } else LEDGES[rng:NextInteger(1, #LEDGES)]
			local size = ledge[2] * rng:NextNumber(0.8, 1.25)
			if Growth.put(parent, ledge[1], turn + hit.Position - v3(0, 2.2 * size, 0) - out * 0.8, size, true) then
				count += 1
			end
			for index = 1, rng:NextInteger(1, 2) do -- above it, where earth gathers
				local side = v3(-out.Z, 0, out.X) * rng:NextNumber(-4, 4) - out * rng:NextNumber(1.5, 4) * (if narrow then 0.5 else 1)
				local ground = Workspace:Raycast(hit.Position + side + v3(0, 14, 0), v3(0, -24, 0), params)
				if ground then
					local name = ON_LEDGE[if narrow then rng:NextInteger(1, 2) else rng:NextInteger(1, #ON_LEDGE)]
					Growth.put(parent, name, CFrame.new(ground.Position - v3(0, 0.7, 0)) * CFrame.Angles(0, rng:NextNumber(0, 6.28), 0), rng:NextNumber(0.7, 1.05), false)
				end
			end
		end
	end
	return count
end

-- Stones across every low step of a stream: the water breaks between them instead of ending like a sheet of glass.
function Growth.steps(site: Site, parent: Instance, steps: { { lip: Vector3, dir: Vector3, width: number, foot: number } }): number
	local rng = Random.new(site.seed + 5)
	local folder = Instance.new("Folder")
	folder.Name = "Steps"
	local count = 0
	for _, step in steps do
		local side = v3(-step.dir.Z, 0, step.dir.X)
		local half, drop = step.width * 0.62, step.lip.Y - step.foot
		local function stone(name: string, across: number, out: number, height: number, scale: number)
			local at = site.origin + v3(step.lip.X, step.foot + height, step.lip.Z) + side * across + step.dir * out
			local turn = CFrame.Angles(rng:NextNumber(-0.25, 0.25), rng:NextNumber(0, 6.28), rng:NextNumber(-0.25, 0.25))
			if Growth.put(folder, name, CFrame.new(at) * turn, scale, true) then
				count += 1
			end
		end
		local u = -half
		while u < half do
			local scale = rng:NextNumber(0.42, 0.85) * math.clamp(step.width / 9, 0.75, 1.2)
			stone("boulder_small", u, rng:NextNumber(-0.6, 1.4), rng:NextNumber(-1.6, -0.5) + drop * 0.35 * rng:NextNumber(), scale)
			u += 4.6 * scale * rng:NextNumber(0.75, 1.35)
		end
		stone("rubble_cluster", rng:NextNumber(-half, half) * 0.5, 3.2, -1.1, 0.8)
		stone("boulder_medium", half * (if rng:NextNumber() < 0.5 then 1.15 else -1.15), 0, -1.2, 0.55 * math.clamp(step.width / 9, 0.8, 1.2))
	end
	folder.Parent = parent
	return count
end

-- The seam of every water: half sunk stones, tufts of reed, here and there a bare stretch. Nothing large, it only breaks the line.
function Growth.shore(site: Site, parent: Instance): number
	local STEP = 3
	local rng = Random.new(site.seed + 9)
	local folder = Instance.new("Folder")
	folder.Name = "Shore"
	local count = 0
	for cx = -site.half, site.half, STEP do
		for cz = -site.half, site.half, STEP do
			local x, z = cx + rng:NextNumber(-1.4, 1.4), cz + rng:NextNumber(-1.4, 1.4)
			local ground = site.height(x, z)
			local level = site.water(x, z, ground)
			if level == nil or math.abs(ground - level + 0.1) > 0.75 or site.trod(x, z) < 1.5 or not free(site.keep, x, z, 1) then
				continue
			end
			if math.noise(x / 17, z / 17, site.seed) > 0.28 or rng:NextNumber() > 0.42 then
				continue
			end
			local roll = rng:NextNumber()
			local name = if roll < 0.62 then "boulder_small" elseif roll < 0.72 then "rubble_cluster" elseif roll < 0.92 then "reeds" else "glow_reed"
			local stone = roll < 0.72
			local scale = if name == "boulder_small" then rng:NextNumber(0.2, 0.55) elseif stone then 0.4 else rng:NextNumber(0.55, 0.95)
			local at = CFrame.new(site.origin + v3(x, ground - (if stone then scale * 0.9 else 0.2), z)) * CFrame.Angles(0, rng:NextNumber(0, 6.28), 0)
			if Growth.put(if stone then folder else bending(folder, name, at), name, at, scale, stone) then
				count += 1
			end
		end
	end
	folder.Parent = parent
	return count
end

function Growth.plant(site: Site, parent: Instance): { [string]: number }
	local rng = Random.new(site.seed)
	local counts: { [string]: number } = { groups = 0, things = 0 }
	local taken: { [Vector3]: { Vector3 } } = {} -- by 16-stud box: x, half width, z
	local function crowded(x: number, z: number, own: number): boolean
		for dx = -1, 1 do
			for dz = -1, 1 do
				for _, other in taken[v3(x // 16 + dx, 0, z // 16 + dz)] or {} do
					if (other.X - x) ^ 2 + (other.Z - z) ^ 2 < ((own + other.Y) * 0.85) ^ 2 then
						return true
					end
				end
			end
		end
		return false
	end
	for cx = -site.half, site.half, CELL do
		for cz = -site.half, site.half, CELL do
			local x0, z0 = cx + rng:NextNumber(-8, 8), cz + rng:NextNumber(-8, 8)
			local h, outside = site.height(x0, z0)
			if outside > 0 or h < -60 then
				continue
			end
			local zone = site.zone(x0, z0, h)
			for angle = 0, 5 do -- water close by?
				local wx, wz = x0 + math.cos(angle * 1.05) * 11, z0 + math.sin(angle * 1.05) * 11
				local ground = site.height(wx, wz)
				local level = site.water(wx, wz, ground)
				if level and level > ground and h - level < 6 then
					zone = "bank"
				end
			end
			if rng:NextNumber() < (GAPS :: any)[zone] then
				continue
			end
			local lists = LISTS[zone]
			local group = Instance.new("Model")
			group.Name = zone
			local grow = rng:NextNumber(0.82, 1.18) -- of the whole group: old and young places
			for _, kind in lists[rng:NextInteger(1, #lists)] do
				local name, what = kind[1], kind[7]
				for number = 1, rng:NextInteger(kind[2], kind[3]) do
					for _ = 1, 7 do
						local angle, far = rng:NextNumber(0, math.pi * 2), kind[5] * rng:NextNumber(0.3, 1.25)
						local x, z = x0 + math.cos(angle) * far, z0 + math.sin(angle) * far
						local scale = kind[4] * grow * (if number == 1 then rng:NextNumber(0.95, 1.3) else rng:NextNumber(0.62, 1))
						local own = kind[6] * scale * (if what == "t" then 0.8 else 1)
						local ground = site.height(x, z)
						local level = site.water(x, z, ground)
						local over = if level then ground - level else 99
						if (what == "w") ~= (over < 1.6 and over > -1.6) and what ~= "r" then
							continue
						end
						if over < -3 or not free(site.keep, x, z, own * 0.6) or site.trod(x, z) < (if what == "t" then 2.5 else own * 0.55) or crowded(x, z, own) then
							continue
						end
						local hit = Workspace:Raycast(site.origin + v3(x, ground + 6, z), v3(0, -16, 0), params)
						if not hit or hit.Normal.Y < (if what == "t" then 0.76 elseif what == "b" then 0.66 else 0.55) then
							continue
						end
						-- the whole foot has to stand on something: sink to the lowest side, not over an edge
						local low, edge = 0, false
						if what ~= "w" then
							local wide = if what == "t" then 2.2 * scale else own * 0.45
							for side = 0, 3 do
								local probe = hit.Position + v3(math.cos(side * math.pi / 2) * wide, 3, math.sin(side * math.pi / 2) * wide)
								local below = Workspace:Raycast(probe, v3(0, -9, 0), params)
								edge = edge or below == nil
								low = math.max(low, if below then hit.Position.Y - below.Position.Y else 0)
							end
						end
						if edge or low > 3.5 then
							continue
						end
						local lean = if what == "r" then 0.8 elseif what == "t" then 0.12 else 0.5
						local up = Vector3.yAxis:Lerp(hit.Normal, lean).Unit
						local look = CFrame.Angles(0, rng:NextNumber(0, math.pi * 2), 0).LookVector
						local at = CFrame.fromMatrix(hit.Position - v3(0, low * (if what == "t" then 0.8 elseif what == "r" then 0.2 else 0.5), 0) - up * (if what == "r" then own * 0.22 elseif what == "t" then 0.5 + (1 - hit.Normal.Y) * 4 else 0.25), look:Cross(up).Unit, up)
						local into: Instance = group
						if what == "w" or string.sub(name, 1, 5) == "bush_" then -- it rustles and bends when somebody walks through
							into = bending(group, name, at)
						end
						if Growth.put(into, name, at, scale, what == "r") then
							if WIDE[name] then
								trunk(group, at, WIDE[name] * scale, 14)
							end
							counts.things += 1
							counts[name] = (counts[name] or 0) + 1
							local box = v3(x // 16, 0, z // 16)
							taken[box] = taken[box] or {}
							table.insert(taken[box], v3(x, own, z))
						end
						break
					end
				end
			end
			if #group:GetChildren() > 0 then
				counts.groups += 1
				group.Parent = parent
			end
		end
		task.wait()
	end
	return counts
end

return table.freeze(Growth)
