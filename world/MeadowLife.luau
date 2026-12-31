--!strict
-- Bubble Meadow, everything that lives: markers for wild aliens, residents, shards, capsules, sightings, meteors,
-- fast paths and the marks of hidden spots (docs/welt/pompom_meadow_gross.md, chapter 5).
-- Markers are invisible and never block; the services and controllers read their tags and attributes.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)
local Big = require(script.Parent.Big)
local Plan = require(script.Parent.MeadowPlan)

type Context = Kit.Context

local v3 = Vector3.new
local C = Plan.COLORS

local Life = {}

-- Local heights are the blueprint's; everything that stands on open ground is put on the real ground.
-- `act`: what the group does together, see WildlifeController. Without `y` the ground is searched from above.
type WildSpot = { id: string, x: number, y: number?, z: number, radius: number, count: number, species: string?, spot: string?, act: string? }
local WILD: { WildSpot } = {
	{ id = "VillageLawn", x = -30, z = 10, radius = 22, count = 5, species = "blibbo, blumsy", act = "herd" },
	{ id = "VillageTag", x = 44, z = 28, radius = 15, count = 4, species = "tuftle, blibbo", act = "tag" },
	{ id = "BehindKiosk", x = 72, z = 70, radius = 18, count = 3, species = "blumsy" },
	{ id = "PondShore", x = 66, z = -48, radius = 14, count = 2, species = "wadlo" },
	{ id = "FieldWest", x = -180, z = 200, radius = 26, count = 6, species = "tuftle", act = "herd" },
	{ id = "FieldMiddle", x = 30, z = 175, radius = 16, count = 4, species = "blumsy, tuftle", act = "tag" },
	{ id = "FieldEast", x = 210, z = 185, radius = 26, count = 6, species = "tuftle, blibbo", act = "herd" },
	{ id = "LakeShoreWest", x = 118, z = 40, radius = 14, count = 3, species = "wadlo, lillop" },
	{ id = "LakeIsland", x = 226, z = -14, radius = 16, count = 3, species = "lillop, wadlo" },
	{ id = "Forest", x = -130, z = -215, radius = 26, count = 5, species = "tuftle, blibbo", act = "herd" },
	{ id = "HillTerrace", x = -150, z = -50, radius = 20, count = 3, spot = "meadow_mushroom" },
	{ id = "Cliff", x = 240, z = -255, radius = 26, count = 3, species = "wadlo, blibbo" },
	{ id = "Beach", x = 150, z = -140, radius = 16, count = 2, species = "lillop, wadlo" },
	{ id = "FlowerSide", x = -44, z = 78, radius = 18, count = 2, spot = "meadow_flowers" },
	{ id = "HillTop", x = -206, z = -26, y = 34, radius = 16, count = 3, spot = "meadow_mushroom" },
	-- on hats, decks and roofs
	{ id = "OnBigCap", x = -204, y = 54, z = -36, radius = 10, count = 3, species = "blibbo, blumsy", act = "sit" },
	{ id = "OnDeckLow", x = -34, y = 34, z = -182, radius = 5, count = 2, species = "tuftle", act = "sit" },
	{ id = "OnDeckMiddle", x = -14, y = 42, z = -152, radius = 5, count = 2, species = "blibbo", act = "sit" },
	{ id = "OnDeckHigh", x = 2, y = 62, z = -116, radius = 6, count = 2, species = "blumsy", act = "sit" },
	{ id = "OnStump", x = -62, y = 41, z = -240, radius = 10, count = 3, species = "tuftle, blumsy", act = "sit" },
	{ id = "InNest", x = 16, y = 72, z = -66, radius = 11, count = 3, spot = "meadow_crown" },
	{ id = "InGrotto", x = 205, y = -2, z = -212, radius = 18, count = 4, spot = "meadow_grotto" },
	{ id = "InStump", x = -62, y = 20, z = -240, radius = 8, count = 5, species = "tuftle, blibbo" },
	-- in the lake
	{ id = "SwimWest", x = 158, y = Plan.WATER_TOP, z = -10, radius = 26, count = 5, species = "wadlo, lillop", act = "swim" },
	{ id = "SwimEast", x = 268, y = Plan.WATER_TOP, z = -64, radius = 26, count = 4, species = "wadlo, lillop", act = "swim" },
	{ id = "SwimNorth", x = 200, y = Plan.WATER_TOP, z = -84, radius = 24, count = 4, species = "lillop", act = "swim" },
	{ id = "SwimSouth", x = 186, y = Plan.WATER_TOP, z = 70, radius = 20, count = 4, species = "wadlo", act = "swim" },
	{ id = "SwimBay", x = 236, y = Plan.WATER_TOP, z = 52, radius = 22, count = 4, species = "wadlo, lillop", act = "swim" },
	{ id = "SwimFalls", x = 205, y = Plan.WATER_TOP, z = -157, radius = 14, count = 3, species = "blibbo, lillop", act = "swim" },
	-- in bubbles
	{ id = "BubbleRide_Village", x = -10, z = -30, radius = 20, count = 2, species = "blibbo", act = "float" },
	{ id = "BubbleRide_Falls", x = 185, z = -140, radius = 20, count = 3, species = "lillop, wadlo", act = "float" },
	{ id = "BubbleRide_Fields", x = 60, z = 235, radius = 24, count = 2, species = "blumsy", act = "float" },
	{ id = "BubbleRide_Hill", x = -160, z = 20, radius = 20, count = 2, species = "tuftle, blibbo", act = "float" },
}

type ShardPoint = { x: number, y: number?, z: number, yaw: number?, kind: string?, count: number?, spacing: number?, exact: boolean? }
-- `y` only where something is above the point (roofs, caves, crowns): there the ground is searched from y + 4.
local SHARDS: { ShardPoint } = {
	-- on the way, in clusters
	{ x = -40, z = -14, kind = "cluster", count = 3, spacing = 2 },
	{ x = 84, z = -60, kind = "cluster", count = 3, spacing = 2 },
	{ x = -86, z = 72, kind = "cluster", count = 3, spacing = 2 },
	{ x = 52, z = 100, kind = "cluster", count = 3, spacing = 2 },
	{ x = -20, z = -100, kind = "cluster", count = 3, spacing = 2 },
	{ x = 36, z = 196, kind = "cluster", count = 3, spacing = 2 },
	{ x = 160, z = 215, kind = "cluster", count = 3, spacing = 2 },
	{ x = 250, z = 160, kind = "cluster", count = 3, spacing = 2 },
	{ x = -52, z = 236, kind = "cluster", count = 3, spacing = 2 },
	{ x = -240, z = 150, kind = "cluster", count = 3, spacing = 2 },
	{ x = -250, z = 250, kind = "cluster", count = 3, spacing = 2 },
	{ x = 140, z = -30, kind = "cluster", count = 3, spacing = 2 },
	{ x = 262, z = 40, kind = "cluster", count = 3, spacing = 2 },
	{ x = -170, z = -160, kind = "cluster", count = 3, spacing = 2 },
	{ x = -110, z = -255, kind = "cluster", count = 3, spacing = 2 },
	{ x = 50, z = -268, kind = "cluster", count = 3, spacing = 2 },
	{ x = -120, z = -60, kind = "cluster", count = 3, spacing = 2 },
	{ x = -262, z = 100, kind = "cluster", count = 3, spacing = 2 },
	-- single ones at places worth a detour
	{ x = 222, z = 250 },
	{ x = -20, z = 270 },
	{ x = 178, z = 38 },
	{ x = 282, z = -40 },
	{ x = -240, z = -210 },
	{ x = 100, z = -250 },
	{ x = -160, z = -88 },
	{ x = 270, z = -262 },
	{ x = -270, z = -90 },
	{ x = 120, y = 0, z = -190 },
	{ x = 222, y = 29, z = -36 },
	{ x = 60, z = -128 },
	{ x = 198, y = -2, z = -228 },
	{ x = -276, z = 200 },
	{ x = -206, y = 54, z = -34 },
	{ x = -34, y = 34, z = -182 },
	{ x = -14, y = 42, z = -152 },
	{ x = 2, y = 62, z = -116 },
	-- lines along the paths
	{ x = 1, z = 92, yaw = 180, kind = "trail", count = 6, spacing = 5 },
	{ x = 44, z = 8, yaw = -90, kind = "trail", count = 6, spacing = 5 },
	{ x = -60, z = 42, yaw = 80, kind = "trail", count = 6, spacing = 5 },
	{ x = -104, z = -60, yaw = 12, kind = "trail", count = 6, spacing = 5 },
	{ x = 104, z = -40, yaw = 0, kind = "trail", count = 6, spacing = 5 },
	{ x = 90, z = 168, yaw = -90, kind = "trail", count = 6, spacing = 5 },
}

-- Five of them hold a capsule each day, from different districts.
local CAPSULES = {
	{ district = "Village", x = -74, z = -36 },
	{ district = "Village", x = 70, z = 92 },
	{ district = "Village", x = -14, z = -84 },
	{ district = "Pinwheel Fields", x = 110, z = 205 },
	{ district = "Pinwheel Fields", x = -262, z = 270 },
	{ district = "Pinwheel Fields", x = 262, z = 262 },
	{ district = "Sugar Lake", x = 282, z = -104 },
	{ district = "Sugar Lake", x = 262, z = 54 },
	{ district = "Sugar Lake", x = 236, z = -34 },
	{ district = "Pompom Forest", x = -196, z = -262 },
	{ district = "Pompom Forest", x = -255, z = -240 },
	{ district = "Pompom Forest", x = 66, z = -262 },
	{ district = "Mushroom Hill", x = -204, y = 34, z = -54 },
	{ district = "Mushroom Hill", x = -262, z = 16 },
	{ district = "Mushroom Hill", x = -136, z = -76 },
	{ district = "Bubble Falls", x = 284, z = -240 },
	{ district = "Bubble Falls", x = 146, y = -1, z = -222 },
	{ district = "Bubble Falls", x = 146, z = -164 },
}

local SIGHTINGS = {
	{ district = "Village", x = 34, z = 16 },
	{ district = "Village", x = -44, z = -70 },
	{ district = "Village", x = 84, z = 44 },
	{ district = "Pinwheel Fields", x = -30, z = 205 },
	{ district = "Pinwheel Fields", x = 185, z = 235 },
	{ district = "Pinwheel Fields", x = -225, z = 225 },
	{ district = "Sugar Lake", x = 150, z = -60 },
	{ district = "Sugar Lake", x = 250, z = -70 },
	{ district = "Sugar Lake", x = 240, z = 80 },
	{ district = "Pompom Forest", x = -160, z = -210 },
	{ district = "Pompom Forest", x = 20, z = -262 },
	{ district = "Pompom Forest", x = -60, z = -165 },
	{ district = "Mushroom Hill", x = -122, z = -103 },
	{ district = "Mushroom Hill", x = -272, z = 72 },
	{ district = "Mushroom Hill", x = -196, z = -90 },
	{ district = "Bubble Falls", x = 165, z = -262 },
	{ district = "Bubble Falls", x = 262, z = -232 },
	{ district = "Bubble Falls", x = 140, z = -140 },
}

local METEORS = {
	{ district = "Village", x = 34, z = 8, radius = 34 },
	{ district = "Pinwheel Fields", x = 70, z = 228, radius = 45 },
	{ district = "Sugar Lake", x = 160, z = 30, radius = 38 },
	{ district = "Pompom Forest", x = -140, z = -200, radius = 42 },
	{ district = "Mushroom Hill", x = -150, z = 50, radius = 36 },
	{ district = "Bubble Falls", x = 150, z = -255, radius = 34 },
}

-- Residents of Config/Residents. The model is built by the client; the front looks where they are busy.
local RESIDENTS = {
	{ id = "dot", x = -34, y = 0, z = 58, yaw = -170 },
	{ id = "sprinkles", x = -78, y = 0, z = 176, yaw = -150 },
	{ id = "captain_gill", x = 204, y = 3, z = -10, yaw = 60 },
	{ id = "snorri", x = -36, y = 20, z = -234, yaw = -140 },
	{ id = "professor_cap", x = -212, y = 54, z = -50, yaw = 30 },
	{ id = "echo", x = 184, y = -2, z = -204, yaw = -120 },
}

local PILLOWS = { { x = -118, z = -236 }, { x = -70, z = -192 }, { x = 30, z = -262 } }

-- Stretches of a path that make you faster, as corner points of the path.
local SPEED = {
	{ id = "SP-A", points = { { -92, 244 }, { -60, 262 }, { 25, 240 } } },
	{ id = "SP-B", points = { { 150, 165 }, { 215, 160 }, { 255, 120 } } },
	{ id = "SP-C", points = { { -190, -180 }, { -195, -232 }, { -130, -248 } } },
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

local function groundAt(context: Context, x: number, z: number, y: number?): Vector3
	if y then
		-- On a hat, a deck or in a cave: whatever is solid there counts, not only the ground.
		local params = RaycastParams.new()
		params.RespectCanCollide = true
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
		local model = Kit.model(parent, "Pillow_0" .. index)
		model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
		local at = CFrame.new(groundAt(context, place.x, place.z)) * CFrame.Angles(0, index * 1.9, math.rad(8))
		local body = Kit.part(model, "Pillow", "Egg", v3(3.6, 1.5, 2.6), at * CFrame.new(0, 0.8, 0), C.cream)
		Kit.part(model, "Band", "Egg", v3(1, 1.6, 2.7), at * CFrame.new(0, 0.8, 0), C.lilac)
		for _, part in model:GetChildren() do
			(part :: BasePart).CastShadow = false;
			(part :: BasePart).CanCollide = false
		end
		Kit.setPivot(model, body, at)
		model:SetAttribute("QuestId", "snorri_pillow")
		model:SetAttribute("Place", index)
		CollectionService:AddTag(model, "QuestItem")
	end
end

function Life.build(context: Context, parent: Instance)
	local folder = Kit.folder(parent, "Life")
	local wild = Kit.folder(folder, "Wild")
	for _, zone in WILD do
		local at = if zone.act == "swim" then context.origin + v3(zone.x, zone.y :: number, zone.z) else groundAt(context, zone.x, zone.z, zone.y)
		local part = marker(wild, "WildZone", zone.id, CFrame.new(at))
		part:SetAttribute("Act", zone.act)
		part:SetAttribute("Radius", zone.radius)
		part:SetAttribute("Count", zone.count)
		part:SetAttribute("Species", zone.species)
		part:SetAttribute("SpotId", zone.spot)
	end
	-- They go down the slides, one after another.
	for index, slide in Plan.SLIDES do
		local way: { string } = {}
		for _, point in Big.curve(slide.points, 5) do
			table.insert(way, string.format("%.1f,%.1f,%.1f", context.origin.X + point.X, context.origin.Y + point.Y + 0.4, context.origin.Z + point.Z))
		end
		local middle = slide.points[3]
		local part = marker(wild, "WildZone", `Sliders_0{index}`, CFrame.new(context.origin + middle))
		part:SetAttribute("Act", "path")
		part:SetAttribute("Path", table.concat(way, ";"))
		part:SetAttribute("Radius", 24)
		part:SetAttribute("Count", 3)
		part:SetAttribute("Speed", 17)
		part:SetAttribute("Species", ({ "blibbo, tuftle", "wadlo, lillop", "blumsy, tuftle" })[index])
	end
	local shards = Kit.folder(folder, "Shards")
	for index, point in SHARDS do
		local at = Kit.at(groundAt(context, point.x, point.z, point.y) + v3(0, 2, 0), point.yaw or 0)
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
		local ground = groundAt(context, resident.x, resident.z, resident.y)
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
