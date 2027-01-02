--!strict
-- Lets water, lava, storms and deadly climates hurt players. Measures the world around every living character a few times
-- per second; the numbers are in Config/Hazards, the maths in Logic/HazardRules. Tells the client through player attributes.
-- Dying costs nothing but the way: the character comes back at the spawn of the site, aliens and Stardust stay.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Hazards = require(Shared.Config.Hazards)
local SpaceZones = require(Shared.Config.SpaceZones)
local HazardRules = require(Shared.Logic.HazardRules)
local Stats = require(Shared.Logic.Stats)
local ConditionService = require(script.Parent.ConditionService)
local ProfileOps = require(script.Parent.ProfileOps)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

local ATTRIBUTES = Hazards.attributes
local STEPS = 20 -- the meters are sent in twentieths, so attributes change seldom
local MAX_STEP = 0.5 -- seconds; a hiccup of the server must not kill anybody
local CEILING = 64 -- studs over the head in which the surface of the water is looked for
local FOOT_SLACK = 0.5
local VOXEL = 4
local ROOF_GAP = 2 -- studs below a rock: its own voxel holds no water

type Life = { character: Model, since: number, meters: HazardRules.Meters }
type Areas = { lava: { BasePart }, climate: { BasePart }, shelter: { BasePart } }

local HazardService = {}

local died: Signal.Signal<Player, string> = Signal.new() -- cause
HazardService.died = died

local lives: { [Player]: Life } = {}

local onTerrain = RaycastParams.new()
onTerrain.FilterType = Enum.RaycastFilterType.Include
onTerrain.FilterDescendantsInstances = { Workspace.Terrain }
onTerrain.IgnoreWater = false
local onRock = RaycastParams.new()
onRock.FilterType = Enum.RaycastFilterType.Include
onRock.FilterDescendantsInstances = { Workspace.Terrain }
onRock.IgnoreWater = true

-- Measuring --------------------------------------------------------------------

local function isWaterAt(point: Vector3): boolean
	local low = Vector3.new(math.floor(point.X / VOXEL), math.floor(point.Y / VOXEL), math.floor(point.Z / VOXEL)) * VOXEL
	local region = Region3.new(low, low + Vector3.one * VOXEL)
	local channels = Workspace.Terrain:ReadVoxelChannels(region, VOXEL, { "LiquidOccupancy" }) :: any
	return channels.LiquidOccupancy[1][1][1] > 0.5
end

-- Is there more than `depth` of water over this point? A ray sees water only from outside, so it comes from above,
-- starting below the next rock. In a flooded cave it starts inside the water and sees nothing; then the voxel there tells.
-- Right under a rock there is no telling water from air, so nobody drowns there.
local function isUnderWater(head: Vector3): boolean
	local roof = Workspace:Raycast(head, Vector3.new(0, CEILING, 0), onRock)
	local level = head.Y + Hazards.water.depth
	local top = if roof then roof.Position.Y - 0.1 else head.Y + CEILING
	if top <= level then
		return false
	end
	local hit = Workspace:Raycast(Vector3.new(head.X, top, head.Z), Vector3.new(0, level - top, 0), onTerrain)
	if hit then
		return hit.Material == Enum.Material.Water
	end
	return roof ~= nil and isWaterAt(Vector3.new(head.X, math.max(level, top - ROOF_GAP), head.Z))
end

local function isInside(part: BasePart, point: Vector3, slack: number): boolean
	local at, half = part.CFrame:PointToObjectSpace(point), part.Size / 2
	return math.abs(at.X) <= half.X and math.abs(at.Y) <= half.Y + slack and math.abs(at.Z) <= half.Z
end

local function isInAny(parts: { BasePart }, point: Vector3): boolean
	for _, part in parts do
		if isInside(part, point, 0) then
			return true
		end
	end
	return false
end

local function isInLava(root: BasePart, humanoid: Humanoid, lava: { BasePart }): boolean
	local foot = root.Position - Vector3.new(0, root.Size.Y / 2 + humanoid.HipHeight, 0)
	for _, part in lava do
		if isInside(part, foot, FOOT_SLACK) or isInside(part, root.Position, 0) then
			return true
		end
	end
	local below = Workspace:Raycast(root.Position, foot - root.Position - Vector3.new(0, FOOT_SLACK, 0), onRock)
	return below ~= nil and below.Material == Hazards.lava.material
end

local function hasRoof(character: Model, head: Vector3): boolean
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { character }
	params.RespectCanCollide = true -- no leaves, no effects
	params.IgnoreWater = true
	return Workspace:Raycast(head, Vector3.new(0, Hazards.roofHeight, 0), params) ~= nil
end

local function threatsAt(siteId: string, point: Vector3, areas: Areas): { Hazards.Threat }
	local threats: { Hazards.Threat } = {}
	if not Hazards.isDeadly(siteId) then
		return threats -- whatever somebody placed there
	end
	local storm = Hazards.stormAt(siteId, ConditionService.now())
	if storm and storm.phase == "active" then
		table.insert(threats, storm.def)
	end
	for _, part in areas.climate do
		if isInside(part, point, 0) then
			local def = Hazards.climates.byId[part:GetAttribute("Kind") :: any]
			if def and not (def.dayOnly and ConditionService.getState().night) then
				table.insert(threats, HazardRules.withSeconds(def, part:GetAttribute("Seconds")))
			end
		end
	end
	return threats
end

local function isAtSpawn(siteId: string, point: Vector3): boolean
	local spawnPart = WorldMap.spawnPart(siteId)
	return spawnPart ~= nil and (spawnPart.Position - point).Magnitude <= Hazards.spawnSafe
end

-- Telling ------------------------------------------------------------------------

local function tell(player: Player, name: string, value: any)
	if player:GetAttribute(name) ~= value then
		player:SetAttribute(name, value)
	end
end

local function inSteps(value: number): number
	return math.round(value * STEPS) / STEPS
end

local function showMeters(player: Player, meters: HazardRules.Meters, danger: string?)
	local air, exposure = inSteps(meters.air), inSteps(meters.exposure)
	tell(player, ATTRIBUTES.air, if air < 1 then air else nil)
	tell(player, ATTRIBUTES.exposure, if exposure > 0 then exposure else nil)
	tell(player, ATTRIBUTES.danger, danger)
end

-- One player, one step -------------------------------------------------------------

local function lifeOf(player: Player, character: Model): Life
	local life = lives[player]
	if life == nil or life.character ~= character then
		life = { character = character, since = os.clock(), meters = HazardRules.fresh() }
		lives[player] = life
		tell(player, ATTRIBUTES.diedOf, nil)
		showMeters(player, life.meters, nil)
	end
	return life
end

local function check(player: Player, seconds: number, areas: Areas)
	local profile = ProfileOps.get(player)
	local root = WorldMap.root(player)
	local character = player.Character
	local humanoid = if character then character:FindFirstChildOfClass("Humanoid") else nil
	if profile == nil or root == nil or character == nil or humanoid == nil then
		return
	end
	local life = lifeOf(player, character)
	local siteId = WorldMap.placeOf(player, profile)
	local headPart = character:FindFirstChild("Head")
	local head = if headPart and headPart:IsA("BasePart") then headPart.Position else root.Position + Vector3.new(0, 1.5, 0)

	-- On board, on the way and right after the spawn nothing can happen.
	if
		siteId == SpaceZones.siteId
		or TravelService.isFlying(player)
		or player:GetAttribute("FlightMode") ~= nil
		or os.clock() - life.since < Hazards.graceAfterSpawn
	then
		life.meters = HazardRules.fresh()
		showMeters(player, life.meters, nil)
		return
	end

	local threats = threatsAt(siteId, root.Position, areas)
	local threat: Hazards.Threat?, sheltered = nil, false
	if #threats > 0 then
		threat, sheltered = HazardRules.worst(threats, hasRoof(character, head))
		sheltered = sheltered or isInAny(areas.shelter, root.Position) or isAtSpawn(siteId, root.Position)
	end
	local underWater = isUnderWater(head)
	local inLava = isInLava(root, humanoid, areas.lava)
	local hit = HazardRules.step(life.meters, {
		underWater = underWater,
		inLava = inLava,
		threat = threat,
		sheltered = sheltered,
		shield = Stats.of(profile.gear, nil).shield,
	}, seconds)

	local danger: string? = nil
	if inLava then
		danger = "lava"
	elseif underWater then
		danger = "water"
	elseif threat then
		danger = if sheltered then "shelter" else threat.id
	end
	showMeters(player, life.meters, danger)

	if hit.cause and hit.damage > 0 then
		local before = humanoid.Health
		humanoid:TakeDamage(humanoid.MaxHealth * hit.damage) -- respects a ForceField
		if before > 0 and humanoid.Health <= 0 then
			player:SetAttribute(ATTRIBUTES.diedOf, hit.cause)
			showMeters(player, HazardRules.fresh(), nil)
			died:Fire(player, hit.cause)
		end
	end
end

local function tagged(tag: string): { BasePart }
	local parts: { BasePart } = {}
	for _, instance in CollectionService:GetTagged(tag) do
		if instance:IsA("BasePart") and instance:IsDescendantOf(Workspace) then
			table.insert(parts, instance)
		end
	end
	return parts
end

-- For tests: a copy of the meters, nil before the first step.
function HazardService.getMeters(player: Player): HazardRules.Meters?
	local life = lives[player]
	return if life then table.clone(life.meters) else nil
end

function HazardService.start()
	Players.PlayerRemoving:Connect(function(player: Player)
		lives[player] = nil
	end)
	task.spawn(function()
		while true do
			local seconds = math.min(task.wait(Hazards.tick), MAX_STEP)
			local areas: Areas = {
				lava = tagged(Hazards.tags.lava),
				climate = tagged(Hazards.tags.climate),
				shelter = tagged(Hazards.tags.shelter),
			}
			for _, player in Players:GetPlayers() do
				local good, problem = pcall(check, player, seconds, areas)
				if not good then
					warn("[StarPals] HazardService step failed: " .. tostring(problem))
				end
			end
		end
	end)
end

return table.freeze(HazardService)
