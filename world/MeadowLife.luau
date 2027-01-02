--!strict
-- Bubble Meadow, everything that lives: markers for wild aliens (off: Config/Life), residents, shards, capsules, sightings, meteors,
-- fast paths and the marks of hidden spots (docs/integration/meadow3.md, chapter 7).
-- Markers are invisible and never block; the services and controllers read their tags and attributes.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)
local Big = require(script.Parent.Big)
local Place = require(script.Parent.Place)
local Wilds = require(script.Parent.MeadowWilds)
local Toys = require(script.Parent.MeadowToys)
local Plan = require(script.Parent.Meadow3Plan)
local Switches = (require :: any)(ReplicatedStorage.StarPals.Shared.Config.Life:Clone()) -- a clone: fresh in every build

type Context = Kit.Context

local v3 = Vector3.new
local C = Plan.COLORS

local Life = {}

-- What stands by now. Everything with `needs` waits for its landmark or toy and is not built before: add the id here as soon
-- as the thing is there (ids of Plan.LANDMARK_SLOTS and of the toys in Plan).
local BUILT: { [string]: boolean } = { GreatDreamTree = true }
for _, list in { Wilds.BUILT, Toys.BUILT } do
	for _, id in list do
		BUILT[id] = true
	end
end

local function isReady(needs: string?): boolean
	return needs == nil or BUILT[needs] == true
end

-- Local heights. Without `y` the ground is searched from above. `y` only where something is over the point (islands, caves,
-- crowns): then only the terrain from y + 4 down counts, or what is solid there if `on` is "part".
-- `act`: what the group does together, see WildlifeController.
type WildSpot = {
	id: string, x: number, y: number?, z: number, on: string?, needs: string?,
	radius: number, count: number, species: string?, spot: string?, act: string?,
}
local WILD: { WildSpot } = {
	{ id = "VillageLawn", x = -14, z = -66, radius = 14, count = 5, species = "blibbo, blumsy", act = "herd" },
	{ id = "VillageTag", x = 44, z = 28, radius = 13, count = 4, species = "tuftle, blibbo", act = "tag" },
	{ id = "BehindKiosk", x = 72, z = 66, radius = 16, count = 3, species = "blumsy" },
	{ id = "PondShore", x = 41, z = -24, radius = 9, count = 2, species = "wadlo" },
	{ id = "FieldWest", x = -138, z = 262, radius = 18, count = 6, species = "tuftle", act = "herd" },
	{ id = "FieldMiddle", x = 22, z = 198, radius = 14, count = 4, species = "blumsy, tuftle", act = "tag" },
	{ id = "FieldEast", x = 228, z = 150, radius = 22, count = 6, species = "tuftle, blibbo", act = "herd" },
	{ id = "LakeShoreWest", x = 112, z = 40, radius = 12, count = 3, species = "wadlo, lillop" },
	{ id = "LakeIsland", x = 234, z = 8, radius = 11, count = 3, species = "lillop, wadlo" },
	{ id = "RimMeadow", x = 184, z = 126, radius = 14, count = 4, species = "tuftle, blumsy", act = "herd" },
	{ id = "TowerFoot", x = 186, z = 196, radius = 15, count = 4, species = "blumsy, blibbo", act = "tag" },
	{ id = "TowerTop", x = 172, z = 246, radius = 11, count = 3, species = "blibbo" },
	{ id = "GorgeMouth", x = 100, z = 94, radius = 9, count = 4, species = "tuftle, blibbo" },
	{ id = "ShelfNorth", x = 116, z = -126, radius = 12, count = 5, species = "wadlo, blibbo", act = "herd" },
	{ id = "FallsFoot", x = 116, z = -184, radius = 10, count = 3, species = "blibbo, lillop" },
	{ id = "RiverBend", x = 64, z = -250, radius = 10, count = 3, species = "tuftle" },
	{ id = "WestTerrace", x = -128, z = -126, radius = 14, count = 4, species = "tuftle, blumsy", act = "herd" },
	{ id = "SouthGate", x = -8, z = 112, radius = 10, count = 3, species = "blumsy" },
	{ id = "Forest", x = -136, z = -195, radius = 18, count = 5, species = "tuftle, blibbo", act = "herd" },
	{ id = "HillTerrace", x = -142, z = -12, radius = 12, count = 3, spot = "meadow_mushroom" },
	{ id = "Cliff", x = 243, z = -261, radius = 22, count = 3, species = "wadlo, blibbo" },
	{ id = "Beach", x = 144, z = -101, radius = 11, count = 2, species = "lillop, wadlo" },
	{ id = "FlowerSide", x = -4, z = 86, radius = 9, count = 2, spot = "meadow_flowers" },
	{ id = "HillTop", x = -228, z = 6, radius = 12, count = 3, spot = "meadow_mushroom" },
	{ id = "InNest", x = 16, y = 113, z = -66, on = "part", needs = "GreatDreamTree", radius = 10, count = 3, spot = "meadow_crown" },
	{ id = "InGrotto", x = 205, y = -25, z = -204, radius = 14, count = 4, spot = "meadow_grotto" },
	-- on hats, decks and roofs
	{ id = "OnBigCap", x = -172, y = 135, z = -18, on = "part", needs = "KingMushroom", radius = 4, count = 3, species = "blibbo, blumsy", act = "sit" },
	{ id = "OnDeckLow", x = -40, y = 45, z = -168, on = "part", needs = "CanopyVillage", radius = 5, count = 2, species = "tuftle", act = "sit" },
	{ id = "OnDeckMiddle", x = -4, y = 70, z = -120, on = "part", needs = "CanopyVillage", radius = 5, count = 2, species = "blibbo", act = "sit" },
	{ id = "OnDeckHigh", x = -76, y = 95, z = -116, on = "part", needs = "CanopyVillage", radius = 6, count = 2, species = "blumsy", act = "sit" },
	{ id = "OnStump", x = -64, y = 66, z = -264, on = "part", needs = "HollowStump", radius = 8, count = 3, species = "tuftle, blumsy", act = "sit" },
	{ id = "InStump", x = -64, y = 44, z = -264, on = "part", needs = "HollowStump", radius = 6, count = 5, species = "tuftle, blibbo" },
	-- in the lake
	{ id = "SwimWest", x = 158, y = Plan.WATER_TOP, z = -10, radius = 22, count = 5, species = "wadlo, lillop", act = "swim" },
	{ id = "SwimEast", x = 246, y = Plan.WATER_TOP, z = -62, radius = 14, count = 4, species = "wadlo, lillop", act = "swim" },
	{ id = "SwimNorth", x = 200, y = Plan.WATER_TOP, z = -80, radius = 18, count = 4, species = "lillop", act = "swim" },
	{ id = "SwimSouth", x = 184, y = Plan.WATER_TOP, z = 8, radius = 14, count = 4, species = "wadlo", act = "swim" },
	{ id = "SwimBay", x = 238, y = Plan.WATER_TOP, z = 48, radius = 12, count = 4, species = "wadlo, lillop", act = "swim" },
	{ id = "SwimFalls", x = 205, y = Plan.WATER_TOP, z = -133, radius = 14, count = 3, species = "blibbo, lillop", act = "swim" },
	-- in bubbles
	{ id = "BubbleRide_Village", x = -10, z = -30, radius = 18, count = 2, species = "blibbo", act = "float" },
	{ id = "BubbleRide_Falls", x = 185, z = -140, radius = 18, count = 3, species = "lillop, wadlo", act = "float" },
	{ id = "BubbleRide_Fields", x = 60, z = 235, radius = 16, count = 2, species = "blumsy", act = "float" },
	{ id = "BubbleRide_Hill", x = -154, z = 25, radius = 14, count = 2, species = "tuftle, blibbo", act = "float" },
}

type ShardPoint = {
	x: number, y: number?, z: number, on: string?, needs: string?,
	yaw: number?, kind: string?, count: number?, spacing: number?, exact: boolean?,
}
-- `y`, `on`, `needs` as above.
local SHARDS: { ShardPoint } = {
	-- on the way, in clusters
	{ x = -34, z = -16, kind = "cluster", count = 3, spacing = 2 },
	{ x = 84, z = -60, kind = "cluster", count = 3, spacing = 2 },
	{ x = -86, z = 72, kind = "cluster", count = 3, spacing = 2 },
	{ x = 54, z = 101, kind = "cluster", count = 3, spacing = 2 },
	{ x = -20, z = -100, kind = "cluster", count = 3, spacing = 2 },
	{ x = 24, z = 194, kind = "cluster", count = 3, spacing = 2 },
	{ x = 160, z = 211, kind = "cluster", count = 3, spacing = 2 },
	{ x = 250, z = 160, kind = "cluster", count = 3, spacing = 2 },
	{ x = -53, z = 239, kind = "cluster", count = 3, spacing = 2 },
	{ x = -240, z = 150, kind = "cluster", count = 3, spacing = 2 },
	{ x = -258, z = 256, kind = "cluster", count = 3, spacing = 2 },
	{ x = 112, z = 40, kind = "cluster", count = 3, spacing = 2 },
	{ x = 250, z = 17, kind = "cluster", count = 3, spacing = 2 },
	{ x = -170, z = -160, kind = "cluster", count = 3, spacing = 2 },
	{ x = -142, z = -247, kind = "cluster", count = 3, spacing = 2 },
	{ x = 50, z = -268, kind = "cluster", count = 3, spacing = 2 },
	{ x = -142, z = -16, kind = "cluster", count = 3, spacing = 2 },
	{ x = -262, z = 100, kind = "cluster", count = 3, spacing = 2 },
	-- single ones at places worth a detour
	{ x = 222, z = 250 },
	{ x = -20, z = 270 },
	{ x = 231, z = 19 },
	{ x = 289, z = -43 },
	{ x = -240, z = -210 },
	{ x = 97, z = -250 },
	{ x = -163, z = -86 },
	{ x = 270, z = -262 },
	{ x = -270, z = -90 },
	{ x = 60, z = -125 },
	{ x = -276, z = 200 },
	{ x = -245, z = 0 },
	{ x = 140, y = -11, z = -222 }, -- in the tunnel behind the falls
	{ x = 238, y = 14, z = -14, on = "part", needs = "SpireLighthouse" },
	{ x = -40, y = 45, z = -168, on = "part", needs = "CanopyVillage" },
	{ x = -4, y = 70, z = -120, on = "part", needs = "CanopyVillage" },
	{ x = -76, y = 95, z = -116, on = "part", needs = "CanopyVillage" },
	-- one in every hidden place of Plan.HIDEOUTS, on dry ground
	{ x = -66, z = -42 }, -- PuffNook
	{ x = 16, y = -27, z = -66 }, -- RootCellar
	{ x = 19, y = 113, z = -62, on = "part", needs = "GreatDreamTree" }, -- CrownNest
	{ x = 123, z = 29 }, -- BalconyNook: the overhang, below it is water
	{ x = 28, y = -8, z = 216 }, -- HoneyCellar
	{ x = 86, z = 226, needs = "BM-09" }, -- PetalIsleTop
	{ x = 100, z = 284 }, -- CloudBalcony
	{ x = 244, y = -50, z = -20 }, -- BlueGrotto
	{ x = 176, z = 14, needs = "LP-03" }, -- PearlIsleTop
	{ x = 212, z = 90 }, -- DiversNook: on the lip, below it is water
	{ x = -66, y = 2, z = -244 }, -- GlowCave
	{ x = -98, z = -203 }, -- LipShelter: on the lip, below it is the river
	{ x = -40, y = 95, z = -168, on = "part", needs = "CanopyVillage" }, -- HighDeck
	{ x = -220, y = 15, z = -18 }, -- SporeCave
	{ x = -262, z = -98, needs = "BM-04" }, -- SporeIsleTop
	{ x = -286, z = -70 }, -- CloudShelf
	{ x = 205, y = -25, z = -214 }, -- BubbleGrotto
	{ x = 112, y = -1, z = -230 }, -- BackDoor
	{ x = 205, z = -206, needs = "BL-06" }, -- HighIsle
	-- lines along the paths
	{ x = 0, z = 80, yaw = 150, kind = "trail", count = 6, spacing = 5 },
	{ x = 27, z = 28, yaw = -66, kind = "trail", count = 6, spacing = 5 },
	{ x = -54, z = 40, yaw = 62, kind = "trail", count = 6, spacing = 5 },
	{ x = -141, z = -26, yaw = 0, kind = "trail", count = 6, spacing = 5 },
	{ x = 101, z = -38, yaw = 173, kind = "trail", count = 6, spacing = 5 },
	{ x = 43, z = 176, yaw = 92, kind = "trail", count = 6, spacing = 5 },
}

-- Five of them hold a capsule each day, from different districts.
type Marked = { district: string, x: number, y: number?, z: number }
local CAPSULES: { Marked } = {
	{ district = "Village", x = -74, z = -43 },
	{ district = "Village", x = 70, z = 92 },
	{ district = "Village", x = -14, z = -84 },
	{ district = "Windward Terraces", x = 82, z = 278 },
	{ district = "Windward Terraces", x = -261, z = 266 },
	{ district = "Windward Terraces", x = 262, z = 262 },
	{ district = "Crater Lake", x = 230, z = 12 },
	{ district = "Crater Lake", x = 238, z = -33 }, -- later: 176, 43, 14 (Pearl Isle, needs LP-03)
	{ district = "Crater Lake", x = 244, y = -50, z = -26 }, -- Blue Grotto
	{ district = "The Greatwood", x = -196, z = -262 },
	{ district = "The Greatwood", x = -250, z = -238 },
	{ district = "The Greatwood", x = 66, z = -262 },
	{ district = "Spore Mountain", x = -236, y = 15, z = -22 }, -- Spore Cave
	{ district = "Spore Mountain", x = -262, z = 13 },
	{ district = "Spore Mountain", x = -136, z = -77 },
	{ district = "Springhead Falls", x = 262, z = -262 },
	{ district = "Springhead Falls", x = 112, y = -1, z = -230 }, -- back door of the grotto
	{ district = "Springhead Falls", x = 147, z = -169 },
}

-- Flat: less than 4 studs between the highest and the lowest ground within 9 studs.
local SIGHTINGS: { Marked } = {
	{ district = "Village", x = 18, z = 26 },
	{ district = "Village", x = -44, z = -82 },
	{ district = "Village", x = 78, z = 54 },
	{ district = "Windward Terraces", x = 70, z = 178 },
	{ district = "Windward Terraces", x = 178, z = 254 },
	{ district = "Windward Terraces", x = -202, z = 206 },
	{ district = "Crater Lake", x = 254, z = -24 },
	{ district = "Crater Lake", x = 111, z = 14 },
	{ district = "Crater Lake", x = 246, z = 106 },
	{ district = "The Greatwood", x = -170, z = -194 },
	{ district = "The Greatwood", x = 26, z = -270 },
	{ district = "The Greatwood", x = -46, z = -130 },
	{ district = "Spore Mountain", x = -226, z = -106 },
	{ district = "Spore Mountain", x = -222, z = 82 },
	{ district = "Spore Mountain", x = -181, z = 0 },
	{ district = "Springhead Falls", x = 162, z = -286 },
	{ district = "Springhead Falls", x = 230, z = -274 },
	{ district = "Springhead Falls", x = 92, z = -174 },
}

function Life.sightings(): { Vector3 }
	local list = {}
	for _, place in SIGHTINGS do
		table.insert(list, v3(place.x, 0, place.z))
	end
	return list
end

local METEORS = {
	{ district = "Village", x = 24, z = 70, radius = 28 },
	{ district = "Windward Terraces", x = -90, z = 262, radius = 38 },
	{ district = "Crater Lake", x = 232, z = 4, radius = 24 },
	{ district = "The Greatwood", x = -60, z = -130, radius = 28 },
	{ district = "Spore Mountain", x = -240, z = 90, radius = 34 },
	{ district = "Springhead Falls", x = 240, z = -262, radius = 32 },
}

-- Residents of Config/Residents. The model is built by the client; the front looks where they are busy.
type Home = { id: string, x: number, y: number, z: number, yaw: number, under: boolean? } -- under: something is over them
local RESIDENTS: { Home } = {
	{ id = "dot", x = 47.3, y = 6.1, z = 108, yaw = 0 }, -- keeper of the eastern stall with the wooden counter
	{ id = "sprinkles", x = 28.2, y = 2.7, z = 67.4, yaw = 180 }, -- in front of trial_beds, the spray over the sprouts
	{ id = "captain_gill", x = 227, y = -25, z = 14, yaw = 60 }, -- shore of the lake
	{ id = "snorri", x = -14, y = 42, z = -268, yaw = 180 }, -- level ground beside the open side of the hide, facing whoever comes up from the forest road, where his freight went missing
	{ id = "professor_cap", x = -237, y = 96, z = -23, yaw = 140 }, -- hilltop, beside the spyglass
	{ id = "echo", x = 190, y = -25.2, z = -203, yaw = -120, under = true }, -- catch spot in the grotto
}

local PILLOWS = { { x = -106, z = -249 }, { x = -87, z = -213 }, { x = 53, z = -276 } }

-- Stretches of a path that make you faster, as corner points of the path.
local SPEED = {
	{ id = "SP-A", points = { { -75, 253 }, { -105, 257 }, { -135, 255 }, { -167, 257 } } }, -- CrestWest
	{ id = "SP-B", points = { { 191, 159 }, { 207, 159 }, { 222, 162 }, { 235, 170 }, { 246, 179 } } }, -- CrestEast
	{ id = "SP-C", points = { { -144, -246 }, { -159, -249 }, { -191, -252 }, { -208, -249 } } }, -- ForestLane
}

-- Keeps the ground of sightings and capsules free of trees and mushrooms.
function Life.reserve(rules: Kit.Rules)
	for _, place in SIGHTINGS do
		table.insert(rules.circles, { x = place.x, z = place.z, radius = 15 })
	end
	for _, place in CAPSULES do
		table.insert(rules.circles, { x = place.x, z = place.z, radius = 4 })
	end
	for _, place in PILLOWS do
		table.insert(rules.circles, { x = place.x, z = place.z, radius = 4 })
	end
	for _, place in RESIDENTS do
		table.insert(rules.circles, { x = place.x, z = place.z, radius = 6 })
	end
end

-- With a height only the terrain from just above it counts, never a crown, a roof or the island over the point. In the nest and
-- on decks whatever is solid counts.
local function groundAt(context: Context, x: number, z: number, y: number?, on: string?): Vector3
	if y then
		local params = RaycastParams.new()
		params.IgnoreWater = true
		if on == "part" then
			params.RespectCanCollide = true
		else
			params.FilterType = Enum.RaycastFilterType.Include
			params.FilterDescendantsInstances = { Workspace.Terrain }
		end
		local hit = Workspace:Raycast(context.origin + v3(x, y + 4, z), v3(0, -12, 0), params)
		if hit then
			return hit.Position
		end
		Kit.warn(context, `nothing to stand on at {x}, {y}, {z}`)
		return context.origin + v3(x, y, z)
	end
	local position: Vector3 = Kit.ground(context, x, z)
	return position
end

local function marker(parent: Instance, tag: string, name: string, at: CFrame, size: Vector3?): Part
	local part = Kit.carrier(parent, name, at, size)
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	CollectionService:AddTag(part, tag)
	return part
end

-- Same look at the ground as the SightingService: from the top of the zone, only what is solid counts.
local function checkSighting(context: Context, name: string, center: Vector3)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = {}
	params.RespectCanCollide = true
	for index = 0, 8 do
		local angle = index * math.pi / 4
		local offset = if index == 0 then Vector3.zero else v3(math.sin(angle) * 9, 0, math.cos(angle) * 9)
		local hit = Workspace:Raycast(center + offset + v3(0, 14, 0), v3(0, -40, 0), params)
		if hit == nil or math.abs(hit.Position.Y - center.Y) > 5 then
			Kit.warn(context, `{name}: ground is uneven or blocked by {hit and hit.Instance.Name or "nothing"}`)
			return
		end
	end
end

local function buildSpeed(context: Context, parent: Folder)
	for _, lane in SPEED do
		local points: { Vector3 } = {}
		for index = 1, #lane.points - 1 do
			local a, b = lane.points[index], lane.points[index + 1]
			local length = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			local steps = math.ceil(length / 8)
			for step = if index == 1 then 0 else 1, steps do
				local t = step / steps
				table.insert(points, groundAt(context, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t))
			end
		end
		for _, part in Big.strip(parent, lane.id, points, Vector2.new(6, 0.6), C.white, { transparency = 1 }) do
			part.CanQuery = false
			part.CastShadow = false
			part:SetAttribute("Boost", 1.75)
			CollectionService:AddTag(part, "SpeedPath")
		end
	end
end

local function buildPillows(context: Context, parent: Folder)
	for index, place in PILLOWS do
		local at = Place.stand(context, "crate_case", place.x, place.z, index * 109)
		local model = Place.model(context, parent, "crate_case", at, { solid = false }).model -- what Pallet lost on the way
		model.Name = "Pillow_0" .. index
		model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
		model:SetAttribute("QuestId", "snorri_pillow")
		model:SetAttribute("Place", index)
		CollectionService:AddTag(model, "QuestItem")
	end
end

local function wildZones(context: Context, parent: Instance)
	for _, zone in WILD do
		if not isReady(zone.needs) then
			continue
		end
		local at = if zone.act == "swim" then context.origin + v3(zone.x, zone.y :: number, zone.z) else groundAt(context, zone.x, zone.z, zone.y, zone.on)
		local part = marker(parent, "WildZone", zone.id, CFrame.new(at))
		part:SetAttribute("Act", zone.act)
		part:SetAttribute("Radius", zone.radius)
		part:SetAttribute("Count", zone.count)
		part:SetAttribute("Species", zone.species)
		part:SetAttribute("SpotId", zone.spot)
	end
	-- They go down the slides, one after another. What stands: MeadowToys.
	for index, slide in Plan.SLIDES do
		if not isReady(slide.id) then
			continue
		end
		local way: { string } = {}
		for _, point in Toys.line(slide.id) do
			table.insert(way, string.format("%.1f,%.1f,%.1f", context.origin.X + point.X, context.origin.Y + point.Y + 0.4, context.origin.Z + point.Z))
		end
		local middle = slide.points[3]
		local part = marker(parent, "WildZone", `Sliders_0{index}`, CFrame.new(context.origin + middle))
		part:SetAttribute("Act", "path")
		part:SetAttribute("Path", table.concat(way, ";"))
		part:SetAttribute("Radius", 24)
		part:SetAttribute("Count", 3)
		part:SetAttribute("Speed", 17)
		part:SetAttribute("Species", ({ "blibbo, tuftle", "wadlo, lillop", "blumsy, tuftle", "tuftle, blumsy" })[index])
	end
end

function Life.build(context: Context, parent: Instance)
	local folder = Kit.folder(parent, "Life")
	local wild = Kit.folder(folder, "Wild")
	if Switches.wildAliens then
		wildZones(context, wild)
	end
	local shards = Kit.folder(folder, "Shards")
	for index, point in SHARDS do
		if not isReady(point.needs) then
			continue
		end
		local at = Kit.at(groundAt(context, point.x, point.z, point.y, point.on) + v3(0, 2, 0), point.yaw or 0)
		local part = marker(shards, "ShardPoint", string.format("Shard_%02d", index), at)
		part:SetAttribute("Kind", point.kind or "single")
		part:SetAttribute("Count", point.count)
		part:SetAttribute("Spacing", point.spacing)
		part:SetAttribute("Exact", point.exact)
	end
	local capsules = Kit.folder(folder, "Capsules")
	for index, place in CAPSULES do
		local at = CFrame.new(groundAt(context, place.x, place.z, place.y) + v3(0, 1.2, 0))
		local part = marker(capsules, "CapsulePoint", string.format("Capsule_%02d", index), at)
		part:SetAttribute("CapsuleId", index)
		part:SetAttribute("District", place.district)
	end
	local events = Kit.folder(folder, "Events")
	for index, place in SIGHTINGS do
		local ground = groundAt(context, place.x, place.z)
		local name = string.format("Sighting_%02d", index)
		local part = marker(events, "SightingZone", name, CFrame.new(ground + v3(0, 7, 0)), v3(20, 14, 20))
		part:SetAttribute("District", place.district)
		checkSighting(context, name, ground)
	end
	for index, place in METEORS do
		-- Low enough to stay below roofs and crowns, deep enough for the lowest ground of the circle.
		local ground = groundAt(context, place.x, place.z)
		local part = marker(events, "MeteorZone", "Meteor_0" .. index, CFrame.new(ground), v3(place.radius * 1.7, 34, place.radius * 1.7))
		part:SetAttribute("District", place.district)
	end
	local residents = Kit.folder(folder, "Residents")
	for _, resident in RESIDENTS do
		local ground = groundAt(context, resident.x, resident.z, if resident.under then resident.y else nil)
		local size = v3(3.6, 5, 3.6)
		local at = Kit.at(ground, resident.yaw) * CFrame.new(0, size.Y / 2, 0)
		marker(residents, "Resident", resident.id, at, size):SetAttribute("ResidentId", resident.id)
		if math.abs(ground.Y - context.origin.Y - resident.y) > 1.5 then
			Kit.warn(context, `{resident.id}: ground is {math.round(ground.Y - context.origin.Y)}, the blueprint says {resident.y}`)
		end
	end
	buildSpeed(context, Kit.folder(folder, "Speed"))
	buildPillows(context, Kit.folder(folder, "QuestItems"))
end

return table.freeze(Life)
