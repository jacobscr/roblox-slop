--!strict
-- Finds places in Workspace.World and measures distances. Conventions: docs/TECHNIK.md section 11.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Economy = require(Shared.Config.Economy)
local Sites = require(Shared.Config.Sites)
local SpaceZones = require(Shared.Config.SpaceZones)
local GroundScan = require(Shared.GroundScan)
local Grounds = require(Shared.Config.Grounds)
local GroundMap = require(Shared.Logic.GroundMap)
local SpaceRules = require(Shared.Logic.SpaceRules)
local Types = require(Shared.Types)

local SPOT_TAG = "CatchSpot"
local KIOSK_TAG = "Kiosk"
local PLACE_SLACK = 400 -- studs around the Starsea that still count as space

local WorldMap = {}

local zones: { [string]: BasePart } = {}

function WorldMap.siteFolder(siteId: string): Instance?
	local world = Workspace:FindFirstChild("World")
	return if world then world:FindFirstChild(siteId) else nil
end

function WorldMap.spawnPart(siteId: string): BasePart?
	local folder = WorldMap.siteFolder(siteId)
	local spawnPart = if folder then folder:FindFirstChild("Spawn") else nil
	if spawnPart and spawnPart:IsA("BasePart") then
		return spawnPart
	end
	return nil
end

local function findZone(spotId: string): BasePart?
	local world = Workspace:FindFirstChild("World")
	if world == nil then
		return nil
	end
	for _, tagged in CollectionService:GetTagged(SPOT_TAG) do
		-- Tagged is either the zone itself or a model that contains it.
		local zone = if tagged:IsA("BasePart") then tagged else tagged:FindFirstChild("Zone")
		if zone and zone:IsA("BasePart") and tagged:IsDescendantOf(world) then
			if (tagged:GetAttribute("SpotId") or zone:GetAttribute("SpotId")) == spotId then
				return zone
			end
		end
	end
	-- Fallback without the tag: World/<site>/Spots/<spotId>/Zone
	local spot = Sites.spots.byId[spotId]
	local site = if spot then world:FindFirstChild(spot.site) else nil
	local spots = if site then site:FindFirstChild("Spots") else nil
	local model = if spots then spots:FindFirstChild(spotId) else nil
	local zone = if model then model:FindFirstChild("Zone") else nil
	if zone and zone:IsA("BasePart") then
		return zone
	end
	return nil
end

function WorldMap.zone(spotId: string): BasePart?
	local cached = zones[spotId]
	if cached and cached:IsDescendantOf(Workspace) then
		return cached
	end
	local found = findZone(spotId)
	if found then
		zones[spotId] = found
	end
	return found
end

local function zoneRadius(zone: BasePart): number
	local radius = zone:GetAttribute("Radius")
	if radius == nil and zone.Parent then
		radius = zone.Parent:GetAttribute("Radius")
	end
	if type(radius) == "number" and radius > 0 then
		return radius
	end
	-- An upright cylinder has its height on X.
	if zone:IsA("Part") and zone.Shape == Enum.PartType.Cylinder then
		return math.max(zone.Size.Y, zone.Size.Z) / 2
	end
	return math.max(zone.Size.X, zone.Size.Z) / 2
end

-- Root part of a living character.
function WorldMap.root(player: Player): BasePart?
	local character = player.Character
	if character == nil or not character:IsDescendantOf(Workspace) then
		return nil
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	if humanoid == nil or humanoid.Health <= 0 or root == nil or not root:IsA("BasePart") then
		return nil
	end
	return root
end

-- Where the player really is: the Starsea has no saved site of its own, a pilot in space keeps the last landing site.
function WorldMap.placeOf(player: Player, profile: Types.Profile): string
	local root = WorldMap.root(player)
	if root and SpaceZones.toRelative(root.Position).Magnitude <= SpaceZones.radius + PLACE_SLACK then
		return SpaceZones.siteId
	end
	return profile.site
end

-- Is the player's living character at this catch spot?
function WorldMap.isAtSpot(player: Player, spotId: string): boolean
	local root = WorldMap.root(player)
	local zone = WorldMap.zone(spotId)
	if root == nil or zone == nil then
		return false
	end
	local offset = root.Position - zone.Position
	local flat = Vector2.new(offset.X, offset.Z).Magnitude
	return flat <= zoneRadius(zone) + Economy.catch.spotSlack and math.abs(offset.Y) <= Economy.catch.spotHeight
end

-- The large catch grounds of a site (tag CatchGround). Read once, and again when a tagged folder comes or goes.
local grounds: { [string]: { Types.Ground } } = {}

function WorldMap.grounds(siteId: string): { Types.Ground }
	local known = grounds[siteId]
	if known then
		return known
	end
	local folder = WorldMap.siteFolder(siteId)
	if folder == nil then
		return {} -- not built yet, so nothing to remember
	end
	local list, problems = GroundScan.site(folder, siteId)
	for _, problem in problems do
		warn("[StarPals] WorldMap: " .. problem)
	end
	grounds[siteId] = list
	return list
end

local function forgetGrounds()
	table.clear(grounds)
end
CollectionService:GetInstanceAddedSignal(Grounds.tag):Connect(forgetGrounds)
CollectionService:GetInstanceRemovedSignal(Grounds.tag):Connect(forgetGrounds)

-- The ground this player's treat lands in when it is thrown towards `look`. The position is the server's own, so it lies a
-- little behind what the player sees; `reachSlack` makes up for it.
function WorldMap.groundAt(player: Player, siteId: string, look: Vector3, traces: { Types.Trace }?): Types.GroundAim?
	local root = WorldMap.root(player)
	if root == nil then
		return nil
	end
	return GroundMap.aim(WorldMap.grounds(siteId), root.Position, look, Grounds.reach + Grounds.reachSlack, traces)
end

-- Is the player's living character in or next to some ground?
function WorldMap.isAtGround(player: Player, siteId: string, distance: number): boolean
	local root = WorldMap.root(player)
	if root == nil then
		return false
	end
	local ground, away = GroundMap.nearest(WorldMap.grounds(siteId), root.Position)
	return ground ~= nil and away <= distance and GroundMap.gap(ground, root.Position.Y) <= Grounds.height
end

-- Is the player's living character next to a kiosk of this site? Small robots (KioskKind = "bot") only buy
-- aliens, so whoever wants to sell something to the player asks with `full`.
function WorldMap.isAtKiosk(player: Player, siteId: string, full: boolean?): boolean
	local root = WorldMap.root(player)
	if root and siteId == SpaceZones.siteId then
		-- Nobody has to leave the ship out there, so the places come from the config and not from a tag.
		local kind = SpaceRules.kioskAt(SpaceZones.toRelative(root.Position))
		return kind == "station" or (kind == "buoy" and not full)
	end
	local folder = WorldMap.siteFolder(siteId)
	if root == nil or folder == nil then
		return false
	end
	for _, kiosk in CollectionService:GetTagged(KIOSK_TAG) do
		if kiosk:IsA("PVInstance") and kiosk:IsDescendantOf(folder) and not (full and kiosk:GetAttribute("KioskKind") == "bot") then
			if (kiosk:GetPivot().Position - root.Position).Magnitude <= Economy.kioskRange then
				return true
			end
		end
	end
	return false
end

return table.freeze(WorldMap)
