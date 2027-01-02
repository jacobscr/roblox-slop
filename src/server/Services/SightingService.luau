--!strict
-- Sightings: every few minutes a rare or better alien shows up somewhere on a site. For 90 seconds there is
-- a temporary catch spot with strongly boosted odds for exactly this alien (rule: Logic/Sighting.boost).
-- There is no remote from the client. Everything starts here, by timer or by events of CatchService.
--
-- Fair for everyone: each player has one boosted alien per sighting. It is drawn at the first lure and stays
-- the same after an escape or "Back", so giving up never rerolls it. After the first successful catch the
-- spot goes on with its plain odds for this player. All of this is stored per user id, so rejoining does
-- not reset it.
--
-- Needs CatchService.addRule and Sites.spots.byId["<siteId>_sighting"] (docs/integration/world-events.md).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Aliens = require(Shared.Config.Aliens)
local Sites = require(Shared.Config.Sites)
local WorldEvents = require(Shared.Config.WorldEvents)
local Net = require(Shared.Net)
local Sighting = require(Shared.Logic.Sighting)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)
local ConditionService = require(script.Parent.ConditionService)
local DataService = require(script.Parent.DataService)
local ProfileOps = require(script.Parent.ProfileOps)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

local CONFIG = WorldEvents.sighting
local REMOTE = "Sighting.State"
local SPOT_TAG = "CatchSpot"
local TUTORIAL_DONE = 6
local STEP_SECONDS = 1
local GROUND_DEPTH = 40 -- how far below the zone the ground may be

type Draw = { alien: string, size: Types.SizeId, shiny: boolean, variant: boolean }
type Active = {
	site: string,
	spot: string,
	district: string,
	alien: Types.AlienDef,
	position: Vector3, -- on the ground
	model: Model,
	endsAt: number, -- Workspace:GetServerTimeNow()
	ended: boolean, -- time is up, only open catches may still finish
	revealed: boolean, -- somebody caught the alien, so everyone may see what it is
	draws: { [number]: Draw }, -- by user id
	used: { [number]: boolean }, -- by user id: has had the boosted catch
	fishing: { [Player]: boolean }, -- has an open catch here
}
export type SightingInfo = {
	site: string,
	district: string,
	alien: string,
	rarity: Types.RarityId,
	position: Vector3,
	endsAt: number,
}

local SightingService = {}

local startedSignal: Signal.Signal<SightingInfo> = Signal.new()
local endedSignal: Signal.Signal<string> = Signal.new() -- site id
SightingService.started = startedSignal
SightingService.ended = endedSignal

local rng = Random.new()
local actives: { [string]: Active } = {}
local timeLeft: { [string]: number } = {} -- until the next sighting of a site
local lastZone: { [string]: BasePart } = {}
local warned: { [string]: boolean } = {}

local function warnOnce(key: string, message: string)
	if not warned[key] then
		warned[key] = true
		warn("[StarPals] SightingService: " .. message)
	end
end

-- Players --------------------------------------------------------------------

-- Everybody whose profile is on this site and who is not flying right now. MeteorService uses it as well.
function SightingService.playersAt(siteId: string): { Player }
	local list: { Player } = {}
	for _, player in Players:GetPlayers() do
		local profile = ProfileOps.get(player)
		if profile and WorldMap.placeOf(player, profile) == siteId and not TravelService.isFlying(player) then
			table.insert(list, player)
		end
	end
	return list
end

-- Events only run for players who finished the tutorial; the first minutes belong to Pip.
function SightingService.isOccupied(siteId: string): boolean
	for _, player in SightingService.playersAt(siteId) do
		local profile = ProfileOps.get(player)
		if profile and profile.tutorial >= TUTORIAL_DONE then
			return true
		end
	end
	return false
end

-- Messages -------------------------------------------------------------------

-- fresh = it has just started; only then the client makes noise.
local function send(player: Player, active: Active, fresh: boolean)
	NetPort.fire(player, REMOTE, {
		site = active.site,
		spot = active.spot,
		district = active.district,
		alien = active.alien.id,
		rarity = active.alien.rarity,
		position = active.position,
		radius = CONFIG.radius,
		endsAt = active.endsAt,
		revealed = active.revealed,
		used = active.used[player.UserId] == true,
		fresh = fresh,
		ended = false,
	})
end

local function sendEnded(player: Player, siteId: string)
	NetPort.fire(player, REMOTE, { site = siteId, ended = true })
end

local function broadcast(active: Active, fresh: boolean)
	for _, player in SightingService.playersAt(active.site) do
		send(player, active, fresh)
	end
end

-- For a player who has just arrived or joined.
local function welcome(player: Player, siteId: string)
	local active = actives[siteId]
	if active and not active.ended then
		send(player, active, false)
	else
		sendEnded(player, siteId)
	end
end

-- The spot in the world --------------------------------------------------------

local function pickZone(siteId: string, folder: Instance): BasePart?
	local zones: { BasePart } = {}
	for _, zone in CollectionService:GetTagged(CONFIG.zoneTag) do
		if zone:IsA("BasePart") and zone:IsDescendantOf(folder) then
			table.insert(zones, zone)
		end
	end
	-- Not twice in a row at the same place, if there is a choice.
	local last = lastZone[siteId]
	local index = if last then table.find(zones, last) else nil
	if index and #zones > 1 then
		table.remove(zones, index)
	end
	if #zones == 0 then
		return nil
	end
	return zones[rng:NextInteger(1, #zones)]
end

-- The ground below the middle of the zone. Characters and parts without collision do not count.
local function groundBelow(zone: BasePart): Vector3
	local ignore: { Instance } = { zone }
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	local top = zone.Position + Vector3.new(0, zone.Size.Y / 2, 0)
	local hit = Workspace:Raycast(top, Vector3.new(0, -(zone.Size.Y + GROUND_DEPTH), 0), params)
	return if hit then hit.Position else zone.Position - Vector3.new(0, zone.Size.Y / 2, 0)
end

local function hiddenPart(name: string, size: Vector3, position: Vector3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.Position = position
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	return part
end

-- Same shape as a built spot: a model with "Zone" (tagged CatchSpot) and "AlienAnchor".
local function buildSpot(spotId: string, alien: Types.AlienDef, ground: Vector3, endsAt: number, folder: Instance): Model
	local model = Instance.new("Model")
	model.Name = spotId
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	local anchor = hiddenPart("AlienAnchor", Vector3.one, ground)
	anchor.Parent = model
	local zone = hiddenPart(
		"Zone",
		Vector3.new(CONFIG.radius * 2, CONFIG.zoneHeight, CONFIG.radius * 2),
		ground + Vector3.new(0, CONFIG.centerHeight, 0)
	)
	zone:SetAttribute("SpotId", spotId)
	zone:SetAttribute("Radius", CONFIG.radius)
	zone:SetAttribute("Temporary", true)
	zone:SetAttribute("Rarity", alien.rarity)
	zone:SetAttribute("ExpiresAt", endsAt) -- compare with Workspace:GetServerTimeNow()
	zone:AddTag(SPOT_TAG)
	zone.Parent = model
	model.PrimaryPart = zone
	model.Parent = folder
	return model
end

-- Start and end ----------------------------------------------------------------

local function infoOf(active: Active): SightingInfo
	return {
		site = active.site,
		district = active.district,
		alien = active.alien.id,
		rarity = active.alien.rarity,
		position = active.position,
		endsAt = active.endsAt,
	}
end

-- Never yields. Returns false when the site is not ready for a sighting.
local function begin(siteId: string, wanted: Types.AlienDef?): boolean
	local spotId = Sighting.spotId(siteId)
	if Sites.spots.byId[spotId] == nil then
		warnOnce("spot", "Config/Sites does not know " .. spotId .. ", see docs/integration/world-events.md")
		return false
	end
	local folder = WorldMap.siteFolder(siteId)
	if folder == nil then
		warnOnce("site " .. siteId, siteId .. " is not built, no sightings there")
		return false
	end
	local zone = pickZone(siteId, folder)
	if zone == nil then
		warnOnce("zone " .. siteId, siteId .. " has no part tagged " .. CONFIG.zoneTag .. ", no sightings there")
		return false
	end
	local conditions = ConditionService.getContext(siteId)
	local alien = wanted
		or Sighting.pick(rng, siteId, { luck = 0, night = conditions.night, golden = conditions.golden, weather = conditions.weather })
	if alien == nil then
		warnOnce("alien " .. siteId, siteId .. " has no alien for a sighting right now")
		return false
	end

	lastZone[siteId] = zone
	local position = groundBelow(zone)
	local endsAt = Workspace:GetServerTimeNow() + CONFIG.duration
	local district = zone:GetAttribute("District")
	local active: Active = {
		site = siteId,
		spot = spotId,
		district = if type(district) == "string" then district else "",
		alien = alien,
		position = position,
		model = buildSpot(spotId, alien, position, endsAt, folder),
		endsAt = endsAt,
		ended = false,
		revealed = false,
		draws = {},
		used = {},
		fishing = {},
	}
	actives[siteId] = active
	broadcast(active, true)
	startedSignal:Fire(infoOf(active))
	return true
end

-- Time is up: nobody may begin any more, and the alien leaves.
local function expire(active: Active)
	if active.ended then
		return
	end
	active.ended = true
	for _, player in SightingService.playersAt(active.site) do
		sendEnded(player, active.site)
	end
	endedSignal:Fire(active.site)
end

local function remove(active: Active)
	expire(active)
	if actives[active.site] == active then
		actives[active.site] = nil
	end
	active.model:Destroy()
	timeLeft[active.site] = Sighting.nextDelay(rng, false)
end

local function step(siteId: string, deltaTime: number)
	local active = actives[siteId]
	if active then
		local now = Workspace:GetServerTimeNow()
		if #SightingService.playersAt(siteId) == 0 then
			remove(active)
			return
		end
		if now >= active.endsAt then
			expire(active)
			-- The zone stays while somebody still holds the beam. The client would cancel without it.
			if next(active.fishing) == nil or now >= active.endsAt + CONFIG.closeGrace then
				remove(active)
			end
		end
		return
	end
	local left = Sighting.countdown(timeLeft[siteId], deltaTime, SightingService.isOccupied(siteId))
	timeLeft[siteId] = left
	if left <= 0 and not begin(siteId, nil) then
		timeLeft[siteId] = Sighting.nextDelay(rng, false)
	end
end

-- Rules for CatchService ---------------------------------------------------------

local function activeAt(spotId: string): Active?
	local siteId = Sighting.siteOf(spotId)
	return if siteId then actives[siteId] else nil
end

-- An error code refuses the lure.
local function allow(_player: Player, spotId: string): string?
	if Sighting.siteOf(spotId) == nil then
		return nil
	end
	local active = activeAt(spotId)
	if active == nil or active.ended or Workspace:GetServerTimeNow() >= active.endsAt then
		return "expired"
	end
	return nil
end

local function boosted(player: Player, spotId: string): Active?
	local active = activeAt(spotId)
	if active == nil or active.used[player.UserId] then
		return nil
	end
	return active
end

local function odds(player: Player, spotId: string, base: Types.OddsTable): Types.OddsTable?
	local active = boosted(player, spotId)
	return if active then Sighting.boost(base, active.alien.id) else nil
end

-- The first roll of a player stays for the whole sighting, until it is caught.
local function settle(
	player: Player,
	spotId: string,
	alienId: string,
	size: Types.SizeId,
	shiny: boolean,
	variant: boolean
): (string, Types.SizeId, boolean, boolean)
	local active = boosted(player, spotId)
	if active == nil then
		return alienId, size, shiny, variant
	end
	local draw = active.draws[player.UserId]
	if draw == nil then
		draw = { alien = alienId, size = size, shiny = shiny, variant = variant }
		active.draws[player.UserId] = draw
	end
	return draw.alien, draw.size, draw.shiny, draw.variant
end

local function onBegun(player: Player, spotId: string)
	local active = activeAt(spotId)
	if active then
		active.fishing[player] = true
	end
end

local function stopFishing(player: Player)
	for _, active in actives do
		active.fishing[player] = nil
	end
end

local function onCaught(player: Player, info: CatchService.CaughtInfo)
	stopFishing(player)
	local active = activeAt(info.spot)
	-- Without a draw it was the very first catch of a new player, which is always a plain common one.
	if active == nil or active.draws[player.UserId] == nil or active.used[player.UserId] then
		return
	end
	active.used[player.UserId] = true
	if active.ended then
		return
	end
	if info.caught.a == active.alien.id and not active.revealed then
		active.revealed = true
		broadcast(active, false)
	else
		send(player, active, false)
	end
end

-- Public -----------------------------------------------------------------------

-- What is going on at a site, for example for a hint by a resident. nil = nothing.
function SightingService.getActive(siteId: string): SightingInfo?
	local active = actives[siteId]
	if active == nil or active.ended then
		return nil
	end
	return infoOf(active)
end

-- Studio tests only: starts a sighting now. alienId may be any species of the site with a boosted tier.
function SightingService.force(siteId: string, alienId: string?): boolean
	assert(RunService:IsStudio(), "SightingService.force: Studio only")
	if Sites.byId[siteId] == nil then
		return false
	end
	local alien = if alienId then Aliens.byId[alienId] else nil
	if alienId and (alien == nil or alien.site ~= siteId or CONFIG.featuredChance[alien.rarity] == nil) then
		return false
	end
	local active = actives[siteId]
	if active then
		remove(active)
	end
	return begin(siteId, alien)
end

function SightingService.init()
	for _, site in Sites.list do
		timeLeft[site.id] = Sighting.nextDelay(rng, true)
	end
	local addRule = (CatchService :: any).addRule
	assert(type(addRule) == "function", "CatchService.addRule is missing, see docs/integration/world-events.md")
	addRule({ allow = allow, odds = odds, settle = settle })

	CatchService.begun:Connect(onBegun)
	CatchService.caught:Connect(onCaught)
	CatchService.lost:Connect(function(player: Player, _reason: string)
		stopFishing(player)
	end)
	TravelService.arrived:Connect(welcome)
	DataService.requested:Connect(function(player: Player)
		local profile = ProfileOps.get(player)
		if profile then
			welcome(player, profile.site)
		end
	end)
	Players.PlayerRemoving:Connect(stopFishing)
end

function SightingService.start()
	assert(Net.byName[REMOTE], "Shared/Net does not know " .. REMOTE)
	task.spawn(function()
		local before = os.clock()
		while true do
			task.wait(STEP_SECONDS)
			local now = os.clock()
			local deltaTime = now - before
			before = now
			for _, site in Sites.list do
				local good, problem = pcall(step, site.id, deltaTime)
				if not good then
					warn("[StarPals] SightingService step failed: " .. tostring(problem))
				end
			end
		end
	end)
end

return table.freeze(SightingService)
