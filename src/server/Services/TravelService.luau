--!strict
-- Flights between sites and spawning at the saved site. Only this module moves characters.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Economy = require(Shared.Config.Economy)
local Sites = require(Shared.Config.Sites)
local SpaceZones = require(Shared.Config.SpaceZones)
local ShipFit = require(Shared.Logic.ShipFit)
local SiteAccess = require(Shared.Logic.SiteAccess)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local ProfileOps = require(script.Parent.ProfileOps)
local WorldMap = require(script.Parent.WorldMap)

local ON_SITE_RANGE = 600 -- farther than this from the spawn means "not at this site"
local SPAWN_JITTER = 3 -- studs, so friends do not land inside each other
local ROOT_HEIGHT = 3.5 -- root part above the top of the spawn

local TravelService = {}

local departing: Signal.Signal<Player, string> = Signal.new() -- destination site id
local arrived: Signal.Signal<Player, string> = Signal.new()
TravelService.departing = departing
TravelService.arrived = arrived

local flights: { [Player]: { site: string } } = {} -- the busy flag
local landedAt: { [Player]: number } = {}
local rng = Random.new()

local rocketMode: ((player: Player) -> string?)? = nil

-- FlightService tells in which mode a rocket is; nil = on foot.
function TravelService.setRocketCheck(check: (player: Player) -> string?)
	rocketMode = check
end

-- Busy for everything on the ground. In space the player may catch and collect.
function TravelService.isFlying(player: Player): boolean
	local mode = if rocketMode then rocketMode(player) else nil
	return flights[player] ~= nil or (mode ~= nil and mode ~= "space")
end

-- May the star map or the autopilot bring this player there? By hand everybody may try, see FlightService.
function TravelService.isShipReady(profile: Types.Profile, siteId: string): boolean
	return SiteAccess.isOpen(siteId) and ShipFit.check(profile.gear, siteId).mayFly
end

local function streamAround(player: Player, position: Vector3)
	local good, problem = pcall(function()
		player:RequestStreamAroundAsync(position, Economy.travel.streamTimeout)
	end)
	if not good then
		warn("[StarPals] Pre-streaming failed: " .. tostring(problem))
	end
end

-- Puts a character on the spawn, facing the way the spawn faces (-Z).
local function place(character: Model, spawnPart: BasePart)
	local root = character:FindFirstChild("HumanoidRootPart")
	if root == nil or not root:IsA("BasePart") then
		return
	end
	local offset = Vector3.new(
		rng:NextNumber(-SPAWN_JITTER, SPAWN_JITTER),
		spawnPart.Size.Y / 2 + ROOT_HEIGHT,
		rng:NextNumber(-SPAWN_JITTER, SPAWN_JITTER)
	)
	character:PivotTo(spawnPart.CFrame * CFrame.new(offset))
	root.AssemblyLinearVelocity = Vector3.zero
	root.AssemblyAngularVelocity = Vector3.zero
end

-- Stands a seated character up, otherwise the seat weld holds it back. May yield.
local function leaveSeat(player: Player)
	local character = player.Character
	local humanoid = if character then character:FindFirstChildOfClass("Humanoid") else nil
	if humanoid and humanoid.SeatPart then
		humanoid.Sit = false
		task.wait(0.15)
	end
end

local function savedSpawn(player: Player): BasePart?
	local profile = ProfileOps.get(player)
	return if profile then WorldMap.spawnPart(profile.site) else nil
end

-- After a (re)spawn: Roblox moves the character to a SpawnLocation a moment after CharacterAdded,
-- so check for a short while and correct it. Yields.
local function settle(player: Player, character: Model)
	local deadline = os.clock() + 10
	while not character:IsDescendantOf(Workspace) do
		if os.clock() > deadline or player.Character ~= character then
			return
		end
		task.wait()
	end
	local streaming = false
	for _ = 1, 10 do
		if player.Parent ~= Players or player.Character ~= character or flights[player] then
			return
		end
		local spawnPart = savedSpawn(player)
		local root = character:FindFirstChild("HumanoidRootPart")
		if spawnPart == nil then
			return -- profile not loaded yet (the ready signal calls again) or site not built
		end
		if root and root:IsA("BasePart") and (root.Position - spawnPart.Position).Magnitude > ON_SITE_RANGE then
			if not streaming then
				streaming = true
				task.spawn(streamAround, player, spawnPart.Position)
			end
			place(character, spawnPart)
		end
		task.wait(0.1)
	end
end

local function go(player: Player, siteId: unknown): any
	if type(siteId) ~= "string" then
		return { ok = false, error = "invalid" }
	end
	local site = Sites.byId[siteId]
	if site == nil or siteId == SpaceZones.siteId then -- only rockets go to space
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if flights[player] or (rocketMode and rocketMode(player)) then
		return { ok = false, error = "flying" }
	end
	if not SiteAccess.isOpen(siteId) then
		return { ok = false, error = "closed" }
	elseif not TravelService.isShipReady(profile, siteId) then
		return { ok = false, error = "ship" }
	end
	-- From the station the star map leads home, also to the site that is still saved.
	if profile.site == siteId and WorldMap.placeOf(player, profile) == siteId then
		return { ok = false, error = "here" }
	end
	if os.clock() - (landedAt[player] or -math.huge) < Economy.travel.cooldown then
		return { ok = false, error = "rate" }
	end
	local spawnPart = WorldMap.spawnPart(siteId)
	if spawnPart == nil then
		return { ok = false, error = "closed" }
	end

	local flight = { site = siteId }
	flights[player] = flight
	departing:Fire(player, siteId)

	streamAround(player, spawnPart.Position)
	leaveSeat(player)

	-- Everything may have changed while waiting.
	if flights[player] ~= flight then
		return { ok = false, error = "invalid" }
	end
	flights[player] = nil
	if player.Parent ~= Players or ProfileOps.get(player) ~= profile or not spawnPart:IsDescendantOf(Workspace) then
		return { ok = false, error = "invalid" }
	end
	landedAt[player] = os.clock()
	profile.site = siteId
	ProfileOps.changed(player, "site")
	-- Without a living character the respawn lands at the new site anyway.
	local character = player.Character
	if character and WorldMap.root(player) then
		place(character, spawnPart)
		-- In case this character had only just spawned and Roblox moves it once more.
		task.spawn(settle, player, character)
	end
	arrived:Fire(player, siteId)
	return { ok = true, site = siteId }
end

-- Yields. On foot at the spawn of the saved site; the last way out of a flight.
function TravelService.placeAtSpawn(player: Player)
	local character = player.Character
	local spawnPart = savedSpawn(player)
	if character == nil or spawnPart == nil then
		return
	end
	streamAround(player, spawnPart.Position)
	if player.Character == character and spawnPart:IsDescendantOf(Workspace) then
		place(character, spawnPart)
		task.spawn(settle, player, character)
	end
end

function TravelService.init()
	ProfileOps.ready:Connect(function(player: Player, profile: Types.Profile)
		-- Whoever has landed somewhere may wake up there, also with a ship that is not made for the place.
		local landed = profile.landed and profile.landed[profile.site]
		if not (TravelService.isShipReady(profile, profile.site) or (landed and SiteAccess.isOpen(profile.site))) then
			profile.site = Sites.startSite
			ProfileOps.changed(player, "site")
		end
		if player.Character then
			settle(player, player.Character)
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		flights[player] = nil
		landedAt[player] = nil
	end)
end

function TravelService.start()
	NetPort.on("Travel.Go", go)
	local function watch(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			settle(player, character)
		end)
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
end

return table.freeze(TravelService)
