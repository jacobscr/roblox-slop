--!strict
-- What happens in the Starsea besides flying: luck and odds of shoals, tides and Luma, ring races, comet dust,
-- wormholes, photo spots, the Lost Moon, and the function marks for zones, gates, shards and capsules.
-- The client only ever says what it wants. Where a ship is comes from FlightService, what is where from the clock and
-- Config/SpaceZones. Rules without services are in Shared/Logic/SpaceRules.
-- Shards and capsules are paid by ShardService; this service only tells it how far a fast ship reaches.
-- Needs the snippets of docs/integration/weltraum-reihenfolge.md.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Economy = require(Shared.Config.Economy)
local Flight = require(Shared.Config.Flight)
local Shards = require(Shared.Config.Shards)
local SpaceZones = require(Shared.Config.SpaceZones)
local WorldEvents = require(Shared.Config.WorldEvents)
local Net = require(Shared.Net)
local ResidentQuests = require(Shared.Logic.ResidentQuests)
local Sighting = require(Shared.Logic.Sighting)
local SpaceRules = require(Shared.Logic.SpaceRules)
local Stats = require(Shared.Logic.Stats)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)
local FlightService = require(script.Parent.FlightService)
local HiddenSpotService = require(script.Parent.HiddenSpotService)
local ProfileOps = require(script.Parent.ProfileOps)
local ResidentService = require(script.Parent.ResidentService)
local ShardService = require(script.Parent.ShardService)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

type Session = {
	place: string?, -- where ShardService last sent the shards of
	inSpace: boolean,
	trail: { SpaceRules.Sample },
	run: SpaceRules.Run?,
	closedUntil: { [string]: number }, -- see SpaceRules.raceStep
	dust: SpaceRules.Dust?,
	songs: number, -- catches that still get Luma's luck
	songUntil: number,
	fedAt: number,
	usesSong: boolean, -- the open catch was drawn with Luma's luck
}

local SITE = SpaceZones.siteId
local STATE = "Space.State"
local STEP = 0.1 -- FlightService believes a new position every 0.2 s
local PLACE_STEP = 5 -- every so many steps
local JUMP = 600 -- studs between two looks; the fastest ship makes about 100
local LAG = 0.25
local EXIT_ROOM = 40 -- studs outside of a wormhole where the ship comes out
local MOON = "space_lost_moon"
local FORGET = 60 -- seconds after leaving the game

local SpaceService = {}

local sessions: { [Player]: Session } = {}

local function fail(code: string): any
	return { ok = false, error = code }
end

local function sessionOf(player: Player): Session
	local session = sessions[player]
	if session then
		return session
	end
	local created: Session = {
		place = nil,
		inSpace = false,
		trail = {},
		run = nil,
		closedUntil = {},
		dust = nil,
		songs = 0,
		songUntil = 0,
		fedAt = -math.huge,
		usesSong = false,
	}
	sessions[player] = created
	return created
end

-- The clock of tides, shoals, comet and Luma. The offset is the one of ConditionService, Studio only.
local function now(): number
	local offset = if RunService:IsStudio() then Workspace:GetAttribute("SP_DebugTimeOffset") else nil
	return Workspace:GetServerTimeNow() + (if type(offset) == "number" then offset else 0)
end

local function today(): number
	local offset = if RunService:IsStudio() then Workspace:GetAttribute("SP_DebugDayOffset") else nil
	return ResidentQuests.dayOf(os.time()) + (if type(offset) == "number" then math.floor(offset) else 0)
end

local function rocketOf(profile: Types.Profile): number
	return Stats.of(profile.gear, nil).rocketTier
end

-- Pays base x worldMult and returns the amount.
local function pay(player: Player, profile: Types.Profile, base: number): number
	local amount = math.floor(base * Economy.worldMult[rocketOf(profile) + 1] + 0.5)
	ProfileOps.addStardust(player, profile, amount)
	return amount
end

local function relativeOf(player: Player): Vector3?
	local position = FlightService.getPosition(player)
	return if position then SpaceZones.toRelative(position) else nil
end

-- Luck and odds ------------------------------------------------------------------------

function SpaceService.getTide(): SpaceZones.TideState
	return SpaceZones.tideAt(now())
end

-- The shoal around this player's ship, if any.
function SpaceService.getShoal(player: Player): SpaceZones.Shoal?
	local position = relativeOf(player)
	local profile = ProfileOps.get(player)
	if position == nil or profile == nil then
		return nil
	end
	return SpaceZones.shoalNear(position, now(), rocketOf(profile))
end

local function hasSong(player: Player): boolean
	local session = sessions[player]
	return session ~= nil and session.songs > 0 and os.clock() < session.songUntil
end

local function tellSong(player: Player, session: Session)
	NetPort.fire(player, STATE, {
		kind = "whale",
		catches = if hasSong(player) then session.songs else 0,
		left = math.max(0, session.songUntil - os.clock()),
		again = math.max(0, session.fedAt + SpaceZones.whale.feedCooldown - os.clock()),
	})
end

local function addRules()
	CatchService.addRule({
		luck = function(player: Player, spotId: string): number
			if SpaceZones.byId[spotId] == nil then
				return 0
			end
			return SpaceRules.extraLuck(spotId, SpaceService.getShoal(player) ~= nil, hasSong(player), WorldEvents.hidden.luck)
		end,
		odds = function(player: Player, spotId: string, base: Types.OddsTable): Types.OddsTable?
			if SpaceZones.byId[spotId] == nil then
				return nil
			end
			local odds = SpaceZones.withTide(base, SpaceService.getTide().active)
			local shoal = SpaceService.getShoal(player)
			return if shoal and shoal.zone == spotId then SpaceZones.withShoal(odds, shoal.alien) else odds
		end,
	})
	-- Luma's song is only used up where it was the best bonus.
	CatchService.begun:Connect(function(player: Player, spotId: string)
		local zone = SpaceZones.byId[spotId]
		sessionOf(player).usesSong = zone ~= nil and not zone.hidden and hasSong(player) and SpaceService.getShoal(player) == nil
	end)
	CatchService.caught:Connect(function(player: Player)
		local session = sessionOf(player)
		if session.usesSong then
			session.usesSong = false
			session.songs = math.max(0, session.songs - 1)
			tellSong(player, session)
		end
	end)
end

-- Every step of a ship -------------------------------------------------------------------

local function payDust(player: Player, profile: Types.Profile, session: Session)
	local dust = session.dust
	local owed = if dust then SpaceRules.dustOwed(dust) else 0
	if dust and owed > 0 then
		dust.paid += owed
		NetPort.fire(player, STATE, { kind = "dust", amount = pay(player, profile, owed) })
	end
end

local function stepDust(player: Player, profile: Types.Profile, session: Session, position: Vector3, deltaTime: number)
	local time = now()
	local pass = SpaceRules.cometPass(time)
	local dust = session.dust
	if dust and dust.pass ~= pass then
		payDust(player, profile, session)
		session.dust, dust = nil, nil
	end
	if pass and SpaceRules.inTail(position, time) then
		local current = dust or SpaceRules.newDust(pass)
		current.seconds += deltaTime
		session.dust = current
	end
end

local function finishRace(player: Player, profile: Types.Profile, event: SpaceRules.RaceEvent)
	local seconds, medal = event.seconds or 0, event.medal or 0
	local record, base = SpaceRules.raceReward(profile.space.races[event.race], today(), medal, seconds)
	profile.space.races[event.race] = record
	ProfileOps.changed(player, "space")
	local amount = if base > 0 then pay(player, profile, base) else 0
	NetPort.fire(player, STATE, {
		kind = "race",
		event = "finish",
		race = event.race,
		seconds = seconds,
		medal = medal,
		best = record.best,
		amount = amount,
	})
end

local function stepRace(player: Player, profile: Types.Profile, session: Session, from: SpaceRules.Sample, to: SpaceRules.Sample)
	local rocket = rocketOf(profile)
	local run, events = SpaceRules.raceStep(session.run, rocket, from, to, SpaceRules.ringSlack, session.closedUntil)
	session.run = run
	for _, event in events do
		if event.kind == "finish" then
			finishRace(player, profile, event)
		else
			-- `ago`: the client starts its clock at the moment the server measured, not when the message arrives.
			NetPort.fire(player, STATE, {
				kind = "race",
				event = event.kind,
				race = event.race,
				ring = event.ring,
				rocket = if run then run.rocket else nil,
				ago = to.at - event.at,
			})
		end
	end
end

-- Flying through one end of a wormhole is enough to know it.
local function stepHoles(player: Player, profile: Types.Profile, session: Session)
	local holes = profile.space.holes
	for _, hole in SpaceZones.wormholes do
		if rocketOf(profile) < hole.minRocket then
			continue
		end
		for side, position in { a = hole.a, b = hole.b } :: { [string]: Vector3 } do
			local key = `{hole.id}:{side}`
			if not holes[key] and SpaceRules.trailDistance(session.trail, position) <= hole.radius then
				holes[key] = true
				ProfileOps.changed(player, "space")
				local isOpen = holes[hole.id .. ":a"] == true and holes[hole.id .. ":b"] == true
				NetPort.fire(player, STATE, { kind = "hole", id = hole.id, side = side, open = isOpen })
			end
		end
	end
end

local function stepMoon(player: Player, profile: Types.Profile, session: Session)
	local moon = SpaceZones.byId[MOON]
	if profile.stamps[MOON] or rocketOf(profile) < moon.minRocket then
		return
	end
	if SpaceRules.trailDistance(session.trail, moon.center) <= moon.radius and Sighting.discover(profile.stamps, MOON) then
		ProfileOps.changed(player, "stamps")
		local amount = Sighting.discoveryReward(SITE)
		ProfileOps.addStardust(player, profile, amount)
		NetPort.fire(player, "Hidden.Found", { spot = MOON, amount = amount, found = 1, total = 1 })
		HiddenSpotService.discovered:Fire(player, MOON) -- residents and everybody else who listens
	end
end

local function leaveSpace(player: Player, profile: Types.Profile?, session: Session)
	session.inSpace = false
	table.clear(session.trail)
	if session.run then
		NetPort.fire(player, STATE, { kind = "race", event = "lost", race = session.run.race })
		session.run = nil
	end
	if profile then
		payDust(player, profile, session)
	end
end

local function step(player: Player, session: Session, clock: number, deltaTime: number)
	local profile = ProfileOps.get(player)
	local position = relativeOf(player)
	if position == nil or profile == nil then
		if session.inSpace then
			leaveSpace(player, profile, session)
		end
		return
	end
	session.inSpace = true
	stepDust(player, profile, session, position, deltaTime)
	local trail = session.trail
	local last = trail[#trail]
	if last and last.position == position then
		return -- standing still, or no newer report yet
	elseif last and (last.position - position).Magnitude > JUMP then
		table.clear(trail) -- moved by the server, not flown
		last = nil
	end
	SpaceRules.addSample(trail, clock, position)
	if last then
		stepRace(player, profile, session, last, trail[#trail])
	end
	stepHoles(player, profile, session)
	stepMoon(player, profile, session)
end

-- The shards of a place are sent again whenever the player is really somewhere else: gates, station, rescue, home.
local function stepPlace(player: Player, session: Session)
	local profile = ProfileOps.get(player)
	if profile == nil or WorldMap.root(player) == nil then
		return
	end
	local place = (WorldMap :: any).placeOf(player, profile)
	if session.place ~= place then
		if session.place ~= nil then
			ShardService.sync(player)
		end
		session.place = place
	end
end

-- Requests --------------------------------------------------------------------------------

-- Is the ship, or the way it flew in the last moment, within reach of this place? FlightService knows a ship up to 0.2
-- seconds late, so a fast one gets the way of that time on top.
local function isNear(player: Player, place: Vector3, reach: number): boolean
	local session = sessions[player]
	local position = relativeOf(player)
	local profile = ProfileOps.get(player)
	if session == nil or position == nil or profile == nil then
		return false
	end
	local rocket = SpaceZones.rockets[rocketOf(profile) + 1]
	local distance = math.min((position - place).Magnitude, SpaceRules.trailDistance(session.trail, place))
	return distance <= reach + rocket.cruise * rocket.boost * LAG
end

local function feedWhale(player: Player): any
	local profile = ProfileOps.get(player)
	if profile == nil then
		return fail("loading")
	end
	local whale = SpaceZones.whale
	if not isNear(player, (SpaceZones.whaleAt(now())), whale.feedRange) then
		return fail("far")
	end
	local session = sessionOf(player)
	local again = session.fedAt + whale.feedCooldown - os.clock()
	if again > 0 then
		return { ok = false, error = "whaleFull", again = again }
	end
	local treat = SpaceRules.treatToFeed(profile.treats, profile.activeTreat)
	if treat == nil then
		return fail("noTreat")
	end
	profile.treats[treat] -= 1
	ProfileOps.changed(player, "treats")
	-- An open catch still holds its own treat, so an empty bag may only be the end of this one.
	if profile.activeTreat == treat and profile.treats[treat] < 1 and not CatchService.isBusy(player) then
		profile.activeTreat = nil
		ProfileOps.changed(player, "activeTreat")
	end
	session.fedAt = os.clock()
	session.songs = whale.catches
	session.songUntil = os.clock() + whale.expires
	tellSong(player, session)
	return { ok = true, treat = treat, catches = whale.catches }
end

local function takePhoto(player: Player, id: unknown): any
	local profile = ProfileOps.get(player)
	if profile == nil then
		return fail("loading")
	end
	for _, photo in SpaceZones.photos.list do
		if photo.id ~= id then
			continue
		elseif profile.space.photos[photo.id] then
			return fail("claimed")
		elseif rocketOf(profile) < photo.minRocket then
			return fail("locked")
		elseif not isNear(player, photo.position, SpaceZones.photos.range) then
			return fail("far")
		end
		profile.space.photos[photo.id] = true
		ProfileOps.changed(player, "space")
		return { ok = true, amount = pay(player, profile, SpaceZones.photos.reward) }
	end
	return fail("invalid")
end

local function useWormhole(player: Player, id: unknown): any
	local profile = ProfileOps.get(player)
	if profile == nil then
		return fail("loading")
	end
	for _, hole in SpaceZones.wormholes do
		if hole.id ~= id then
			continue
		end
		local holes = profile.space.holes
		if rocketOf(profile) < hole.minRocket or not (holes[hole.id .. ":a"] and holes[hole.id .. ":b"]) then
			return fail("locked")
		elseif CatchService.isBusy(player) then
			return fail("busy")
		end
		local nearA = isNear(player, hole.a, hole.radius)
		if not nearA and not isNear(player, hole.b, hole.radius) then
			return fail("far")
		end
		local exit = if nearA then hole.b else hole.a
		-- Out on the far side in the direction of flight, so the way back does not start at once.
		local session = sessionOf(player)
		local trail = session.trail
		local way = if #trail >= 2 then trail[#trail].position - trail[#trail - 1].position else Vector3.zero
		local look = if way.Magnitude > 0.5 then way.Unit else (hole.b - hole.a).Unit
		local target = SpaceZones.toWorld(exit + look * (hole.radius + EXIT_ROOM))
		if not FlightService.warp(player, CFrame.lookAlong(target, look)) then
			return fail("invalid")
		end
		-- The jump is no flown way: no ring, no shard and no hole lies on it.
		table.clear(trail)
		if session.run then
			NetPort.fire(player, STATE, { kind = "race", event = "lost", race = session.run.race })
			session.run = nil
		end
		task.spawn(function()
			pcall(function()
				player:RequestStreamAroundAsync(target, 3)
			end)
		end)
		return { ok = true }
	end
	return fail("invalid")
end

-- For ShardService.setReachCheck: nil = not in a ship, the normal rule counts. position = world.
local function reaches(player: Player, position: Vector3): boolean?
	if relativeOf(player) == nil then
		return nil
	end
	return isNear(player, SpaceZones.toRelative(position), SpaceZones.shards.reach)
end

-- World marks ------------------------------------------------------------------------------

-- Attribute that tells marks of one kind apart. Kinds without one are built all or not at all.
local MARK_IDS: { [string]: string } = {
	[Flight.tags.zone] = "ZoneId",
	[Flight.tags.gate] = "SiteId",
}

-- Zones, gates, shards and capsules work without a builder. What already stands in World.starsea is left alone.
local function buildMarks()
	local world = Workspace:FindFirstChild("World")
	if world == nil then
		warn("[StarPals] SpaceService: Workspace.World is missing, the Starsea has no marks")
		return
	end
	local home = world:FindFirstChild(SITE)
	if home == nil then
		local folder = Instance.new("Folder")
		folder.Name = SITE
		folder.Parent = world
		home = folder
	end
	local present: { [string]: boolean } = {}
	for _, tag in { Flight.tags.zone, Flight.tags.gate, Shards.numbers.tag, Shards.numbers.capsuleTag } do
		for _, instance in CollectionService:GetTagged(tag) do
			local key = MARK_IDS[tag]
			-- A gate may stand anywhere (the grey test), everything else belongs into the folder.
			if instance:IsDescendantOf(home :: Instance) or (key and instance:IsDescendantOf(Workspace)) then
				present[if key then `{tag}:{instance:GetAttribute(key)}` else tag] = true
			end
		end
	end
	local folder = Instance.new("Folder")
	folder.Name = "Marks"
	for _, mark in SpaceRules.worldMarks() do
		local key = MARK_IDS[mark.tag]
		if present[if key then `{mark.tag}:{mark.attributes[key]}` else mark.tag] then
			continue
		end
		local part = Instance.new("Part")
		part.Name = "Point"
		part.Size = Vector3.one * 2
		part.CFrame = mark.frame
		part.Transparency = 1
		part.Anchored = true
		part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = false, false, false, false
		-- Clients aim at far gates and zones, so those must never stream out; only a model can say so.
		local model = Instance.new("Model")
		model.Name = mark.name
		part.Parent = model
		model.PrimaryPart = part
		if key then
			model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		end
		for name, value in mark.attributes do
			model:SetAttribute(name, value)
		end
		CollectionService:AddTag(model, mark.tag)
		model.Parent = folder
	end
	folder.Parent = home
end

-- Start --------------------------------------------------------------------------------------

function SpaceService.init()
	assert(
		type((WorldMap :: any).placeOf) == "function"
			and type((ShardService :: any).setReachCheck) == "function"
			and Net.byName[STATE] ~= nil,
		"WorldMap, ShardService or Net is not prepared, see docs/integration/weltraum-reihenfolge.md"
	)
	addRules();
	(ShardService :: any).setReachCheck(reaches)
	-- HiddenSpotService counts over Sites.spots.list, and the Starsea is not in the lists.
	ResidentService.setDiscoveredCount(function(profile: Types.Profile, siteId: string): number
		if siteId == SITE then
			return if profile.stamps[MOON] then 1 else 0
		end
		return HiddenSpotService.countFound(profile, siteId)
	end)
	-- ShardService sends the shards of a journey with the star map by itself.
	TravelService.arrived:Connect(function(player: Player, siteId: string)
		sessionOf(player).place = siteId
	end)
	-- The profile is saved right after this signal.
	ProfileOps.releasing:Connect(function(player: Player, profile: Types.Profile)
		local session = sessions[player]
		if session and session.dust then
			payDust(player, profile, session)
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		-- The profile may be released a little later and still pays the dust of this session.
		task.delay(FORGET, function()
			sessions[player] = nil
		end)
	end)
	buildMarks()
end

function SpaceService.start()
	NetPort.on("Space.FeedWhale", feedWhale)
	NetPort.on("Space.Photo", takePhoto)
	NetPort.on("Space.Wormhole", useWormhole)

	task.spawn(function()
		local count = 0
		while true do
			local deltaTime = task.wait(STEP)
			count += 1
			for _, player in Players:GetPlayers() do
				local good, problem = pcall(function()
					local session = sessionOf(player)
					step(player, session, os.clock(), deltaTime)
					if count % PLACE_STEP == 0 then
						stepPlace(player, session)
					end
				end)
				if not good then
					warn("[StarPals] SpaceService step failed: " .. tostring(problem))
				end
			end
		end
	end)
end

return table.freeze(SpaceService)
