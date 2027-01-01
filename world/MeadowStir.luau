--!strict
-- Bubble Meadow: something is going on everywhere (docs/KONZEPT.md, "Lebendigkeits-Regel").
-- Swarms with a fixed place, then the gaps: wherever a player can stand, small swarms and things that answer are added
-- until the rule holds, and wild aliens if Config/Life lets them in. tools/liveliness.py measures the result in a playtest. What answers is mostly the growth
-- itself (bushes and reeds of Growth bend), here come only flowers where nothing else is near.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)
local Lively = require(script.Parent.Lively)
local Models = require(script.Parent.Models)
local Plan = require(script.Parent.Meadow3Plan)
local Switches = (require :: any)(ReplicatedStorage.StarPals.Shared.Config.Life:Clone()) -- a clone: fresh in every build

type Context = Kit.Context

local v3 = Vector3.new

local Stir = {}

export type Land = { height: (number, number) -> (number, number), trod: (number, number) -> (number, string?) }

local GRID = 60 -- the same raster as the measurement
local REACT_STEP, REACT_NEAR = 30, 24
local MIN_WILD, WILD_NEAR = 8, 46 -- aliens that belong within this distance of every grid point
local MORE = 5 -- among trees and hills, where half of them stand behind something

local FISH = {
	{ 158, -10 }, { 246, -62 }, { 240, 46 }, { 196, -74 }, { 180, 42 }, { 212, 46 }, { 264, -10 }, { 205, -133 }, { 158, -66 }, { 222, -104 }, { 200, 10 },
}
local BIRDS = { { 40, 60 }, { -200, 200 }, { 180, 190 }, { -120, -200 }, { 200, -40 }, { -210, -20 }, { 210, -240 }, { 20, -240 }, { 0, 230 } }

-- Hollows and ledges the search leaves thin, because rocks and trees hide what lives behind them (measured).
local HAND = { { 120, -180 }, { 120, -120 },  { -120, -120 }, { 60, -180 }, { 60, -240 }, { 120, 120 }, { 180, 180 }, { 180, 120 }, { 240, -120 }, { 240, 120 } }

local FIELD = { "tuftle, blumsy", "blibbo, tuftle", "blumsy, blibbo" }
local FOREST = { "tuftle, blibbo", "blibbo, blumsy", "tuftle, blumsy" }
local SHORE = { "wadlo, lillop", "wadlo, blibbo" }
local GAMES = { "herd", "tag", "herd", "float", "herd", "tag", "roam" }

local function flat(a: Vector3, x: number, z: number): number
	return math.sqrt((a.X - x) ^ 2 + (a.Z - z) ^ 2)
end

-- Ground on which a player can walk, not the lake bed and not a cliff.
local function walkable(context: Context, x: number, z: number): Vector3?
	if Kit.borderDistance(Plan.BORDER, x, z) > -9 then
		return nil
	end
	local ground, normal = Kit.ground(context, x, z)
	if normal.Y < 0.82 or ground.Y - context.origin.Y < Plan.WATER_TOP + 0.4 then
		return nil
	end
	local look = RaycastParams.new()
	look.FilterType, look.FilterDescendantsInstances, look.IgnoreWater = Enum.RaycastFilterType.Include, { Workspace.Terrain :: Instance }, false
	local top = Workspace:Raycast(ground + v3(0, 12, 0), v3(0, -12.5, 0), look)
	if top and top.Material == Enum.Material.Water then -- a brook runs there
		return nil
	end
	return ground
end

local function placeNear(context: Context, rng: Random, x: number, z: number, reach: number): Vector3?
	for try = 0, 24 do
		local angle, distance = rng:NextNumber(0, 2 * math.pi), reach * math.sqrt(try / 24)
		local ground = walkable(context, x + math.sin(angle) * distance, z + math.cos(angle) * distance)
		if ground then
			return ground
		end
	end
	return nil
end

local function grid(context: Context, step: number, shift: number): { Vector3 }
	local list: { Vector3 } = {}
	for x = -300 + shift, 300, step do
		for z = -300 + shift, 300, step do
			local ground = walkable(context, x, z)
			if ground then
				table.insert(list, ground)
			end
		end
	end
	return list
end

-- A place 6 to 17 studs away that one sees from here.
local function inSight(context: Context, rng: Random, x: number, z: number): Vector3?
	local eye = walkable(context, x, z) or (Kit.ground(context, x, z))
	eye += v3(0, 5, 0)
	for try = 1, 40 do
		local angle, distance = rng:NextNumber(0, 2 * math.pi), rng:NextNumber(6, 17)
		local ground = walkable(context, x + math.sin(angle) * distance, z + math.cos(angle) * distance)
		if ground then
			local way = ground + v3(0, 2.5, 0) - eye
			if workspace:Raycast(eye, way) == nil then
				return ground
			end
		end
	end
	return placeNear(context, rng, x, z, 12)
end

-- Right where one stands, so nothing is between it and the player.
local function byHand(context: Context, parent: Instance, swarmFolder: Instance, rng: Random, known: { BasePart })
	for index, place in HAND do
		for half = 1, if Switches.wildAliens then 2 else 0 do
			local at = inSight(context, rng, place[1], place[2])
			if at then
				local part = Lively.marker(parent, "WildZone", string.format("Near_%02d_%d", index, half), at)
				part:SetAttribute("Act", if half == 1 then "herd" else "roam")
				part:SetAttribute("Count", 4)
				part:SetAttribute("Radius", 8)
				part:SetAttribute("Species", FIELD[(index + half) % #FIELD + 1])
				table.insert(known, part)
			end
		end
		local middle = placeNear(context, rng, place[1], place[2], 8)
		if middle then
			Lively.swarm(swarmFolder, string.format("Near_%02d", index), middle, "butterfly", 5, 14)
		end
	end
end

-- Groups of wild aliens until every grid point has its share.
local function fillWild(context: Context, parent: Instance, rng: Random, known: { BasePart })
	local number = 0
	for _, point in grid(context, GRID, 0) do
		local x, z = point.X - context.origin.X, point.Z - context.origin.Z
		local rough = z < -105 or x < -130
		for _ = 1, 4 do
			local around = 0
			for _, zone in known do
				if flat(zone.Position, point.X, point.Z) < WILD_NEAR and math.abs(zone.Position.Y - point.Y) < 16 then
					around += (zone:GetAttribute("Count") or 0) :: number
				end
			end
			if around >= MIN_WILD + (if rough then MORE else 0) then
				break
			end
			number += 1
			local part = Lively.marker(parent, "WildZone", string.format("Group_%02d", number), placeNear(context, rng, x, z, 26) or point)
			local act = GAMES[number % #GAMES + 1]
			local list = if x > 96 and z > -180 and z < 124 then SHORE elseif z < -120 then FOREST else FIELD
			part:SetAttribute("Act", act)
			part:SetAttribute("Count", if act == "float" then 2 elseif act == "tag" then 4 else 5)
			part:SetAttribute("Radius", if act == "tag" then 15 elseif act == "float" then 14 else 20)
			part:SetAttribute("Species", list[number % #list + 1])
			table.insert(known, part)
		end
	end
end

local function swarms(context: Context, parent: Instance)
	local folder = Kit.folder(parent, "Swarms")
	for index, place in FISH do
		Lively.swarm(folder, string.format("Fish_%02d", index), context.origin + v3(place[1], Plan.WATER_TOP, place[2]), "fish", 2, 16)
	end
	for index, place in BIRDS do
		Lively.swarm(folder, string.format("Birds_%02d", index), (Kit.ground(context, place[1], place[2])), "bird", 5, 26)
	end
	Lively.swarm(folder, "FallsBubbles_01", context.origin + v3(192, Plan.WATER_TOP, -126), "bubble", 7, 12)
	Lively.swarm(folder, "FallsBubbles_02", context.origin + v3(218, Plan.WATER_TOP, -126), "bubble", 7, 12)
	Lively.swarm(folder, "PondBubbles", context.origin + v3(56, -1.4, -14), "bubble", 6, 10)
	local kinds = { "butterfly", "petal", "butterfly", "bubble" }
	for index, point in grid(context, GRID, 30) do
		local kind = kinds[index % #kinds + 1]
		Lively.swarm(folder, string.format("Swarm_%03d", index), point, kind, if kind == "petal" then 6 else 5, 18)
	end
end

local function answers(context: Context, parent: Instance, rng: Random, land: Land)
	local known: { Vector3 } = {}
	for _, tag in { "React", "BouncePad", "BubbleLift", "Slide", "LaunchFlower", "ZipLine", "Glider", "Resident", "CatchSpot", "Kiosk" } do
		for _, instance in CollectionService:GetTagged(tag) do
			if instance:IsDescendantOf(context.container) and instance:IsA("PVInstance") then
				table.insert(known, instance:GetPivot().Position)
			end
		end
	end
	local folder = Kit.folder(parent, "Answers")
	local points: { Vector3 } = {}
	for _, place in HAND do
		local near = placeNear(context, rng, place[1], place[2], 14)
		if near then
			table.insert(points, near)
		end
	end
	table.move(grid(context, REACT_STEP, 11), 1, 1000, #points + 1, points)
	for index, point in points do
		local covered = false
		for _, other in known do
			covered = covered or (flat(other, point.X, point.Z) < (if index <= #HAND then 12 else REACT_NEAR) and math.abs(other.Y - point.Y) < 12)
		end
		if covered or not Models.has("flower_nod_leaves") then
			continue
		end
		for number = 1, 5 do
			local angle, far = number * 1.26 + index, 1.4 + number * 0.5
			local x, z = point.X - context.origin.X + math.cos(angle) * far, point.Z - context.origin.Z + math.sin(angle) * far
			local ground = walkable(context, x, z)
			if ground and land.trod(x, z) > 1.6 then
				local model = Kit.model(folder, string.format("Flower_%03d_%d", index, number))
				model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
				local at = CFrame.new(ground - v3(0, 0.35, 0)) * CFrame.Angles(0, rng:NextNumber(0, 6.28), 0)
				local part = Models.put(model, "flower_nod_leaves", at, rng:NextNumber(0.9, 1.5), { shadow = false })
				part.DoubleSided = true
				Kit.setPivot(model, part, at)
				model:SetAttribute("Kind", "flower")
				CollectionService:AddTag(model, "React")
				if number == 1 then
					table.insert(known, ground)
				end
			end
		end
	end
end

-- After everything else: `wild` is the folder with the zones that have a fixed place.
function Stir.build(context: Context, parent: Instance, land: Land, wild: Instance, rng: Random)
	local folder = Kit.folder(parent, "Stir")
	swarms(context, folder)
	task.wait()
	local known: { BasePart } = {}
	for _, zone in wild:GetChildren() do
		if zone:IsA("BasePart") then
			table.insert(known, zone)
		end
	end
	byHand(context, wild, folder, rng, known)
	if Switches.wildAliens then
		fillWild(context, wild, rng, known)
	end
	answers(context, folder, rng, land)
end

return table.freeze(Stir)
