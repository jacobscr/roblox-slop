--!strict
-- The Starsea on this client: tide, shoals, races, comet, Luma, wormholes and photo spots around the own ship.
-- Almost everything is a pure function of the shared clock (Config/SpaceZones), so nothing has to be sent for it. What
-- has a value is decided by SpaceService: this module sends wishes and shows answers.
--
-- For the UI: getTide, getShoal, getMarks, getAction, act, getRace, getSong, getDust and the signals below.
-- Looks four times per second while the player is in space and once per second otherwise.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Flight = require(Shared.Config.Flight)
local SpaceZones = require(Shared.Config.SpaceZones)
local Treats = require(Shared.Config.Treats)
local WorldEvents = require(Shared.Config.WorldEvents)
local Format = require(Shared.Logic.Format)
local SpaceRules = require(Shared.Logic.SpaceRules)

local Net = require(script.Parent.Parent.Net) :: any
local State = require(script.Parent.Parent.State)
local Request = require(script.Parent.Parent.Util.Request)
local AudioController = require(script.Parent.AudioController)
local FlightController = require(script.Parent.FlightController)

-- kind: "shoal", "station", "whale", "comet", "race", "ring", "photo", "hole", "zone"
export type Mark = {
	kind: string,
	id: string,
	position: Vector3, -- world
	color: Color3,
	rank: number, -- lower = more important
	locked: boolean?,
	alien: string?, -- shoal: its species
	name: string?,
}
export type Action = {
	kind: string, -- "station" and "buoy" open the kiosk, "feed" and "photo" are sent by act()
	id: string,
	name: string?,
}
export type Race = {
	id: string,
	name: string,
	next: number, -- ring to fly through; 1 = back to the first one
	passed: number,
	rings: number,
	startedAt: number, -- os.clock()
	times: { gold: number, silver: number, bronze: number },
}
export type RaceResult = { id: string, name: string, seconds: number, medal: number, best: number, amount: number }

local STEP = 0.25
local IDLE_STEP = 1
local HOLE_TRIES = 3 -- the server allows 3 calls in 3 seconds
local SHOAL_VIEW, SHOAL_VIEW_PER_SCANNER = 1500, 800 -- studs; display only, a shoal always works
local STATION_NEAR = 500 -- from here on FlightHud shows the landing pads
local VIEW = { whale = 1800, race = 900, photo = 500, hole = 700, zone = 2200 }
local GOLD, WARM = Color3.fromRGB(255, 214, 90), Color3.fromRGB(255, 190, 120)
local WHALE, HOLE, PHOTO = Color3.fromRGB(130, 190, 220), Color3.fromRGB(170, 140, 230), Color3.fromRGB(220, 226, 235)

local SpaceController = {}

SpaceController.tideChanged = Signal.new() :: Signal.Signal<string?> -- active tide or nil
SpaceController.shoalChanged = Signal.new() :: Signal.Signal<SpaceZones.Shoal?> -- the one around the ship
SpaceController.actionChanged = Signal.new() :: Signal.Signal<Action?>
SpaceController.marksChanged = Signal.new() :: Signal.Signal<>
SpaceController.raceChanged = Signal.new() :: Signal.Signal<Race?>
SpaceController.raceFinished = Signal.new() :: Signal.Signal<RaceResult>
SpaceController.songChanged = Signal.new() :: Signal.Signal<number> -- catches left with Luma's luck

local started = false
local tide: string? = nil
local shoal: SpaceZones.Shoal? = nil
local marks: { Mark } = {}
local action: Action? = nil
local acting = false
local race: Race? = nil
local dust: SpaceRules.Dust? = nil
local songs, songUntil, hungryAt = 0, 0, 0 -- os.clock() times
local holeArmed: { [string]: boolean } = {} -- false after coming out, until the ship has left the ring
local holeTryAt = 0

-- The clock of the server, with the same Studio switch.
local function now(): number
	local offset = if RunService:IsStudio() then Workspace:GetAttribute("SP_DebugTimeOffset") else nil
	return Workspace:GetServerTimeNow() + (if type(offset) == "number" then offset else 0)
end
SpaceController.now = now

local function shipPosition(): Vector3?
	local hull = if State.isInSpace() then FlightController.getHull() else nil
	return if hull then SpaceZones.toRelative(hull.Position) else nil
end

local function rocketTier(): number
	return State.getStats().rocketTier
end

local function spaceProfile(): { photos: { [string]: boolean }, holes: { [string]: boolean }, races: { [string]: SpaceRules.RaceRecord } }?
	local profile = State.getProfile()
	return if profile then profile.space else nil
end

local function raceDef(id: unknown): SpaceZones.RingRace?
	local course = if type(id) == "string" then SpaceRules.courses.byId[id] else nil
	return if course then course.race else nil
end

local function hasSong(): boolean
	return songs > 0 and os.clock() < songUntil
end

-- Luck and odds: the same rules as in SpaceService, so the numbers on the screen are those of the draw.
local function addRules()
	State.addRule({
		luck = function(spotId: string): number
			local isHere = spotId == State.getSpot()
			return SpaceRules.extraLuck(spotId, isHere and shoal ~= nil, hasSong(), WorldEvents.hidden.luck)
		end,
		odds = function(spotId: string, base: Types.OddsTable): Types.OddsTable?
			if SpaceZones.byId[spotId] == nil then
				return nil
			end
			local odds = SpaceZones.withTide(base, SpaceZones.tideAt(now()).active)
			local here = shoal
			return if here and here.zone == spotId and spotId == State.getSpot() then SpaceZones.withShoal(odds, here.alien) else odds
		end,
	})
end

-- Looking around ----------------------------------------------------------------------------

local function collectMarks(position: Vector3, time: number): { Mark }
	local list: { Mark } = {}
	local tier = rocketTier()
	local function add(mark: Mark)
		table.insert(list, mark)
	end
	local function within(place: Vector3, reach: number): boolean
		return (place - position).Magnitude <= reach
	end

	local running = race
	local course = if running then SpaceRules.courses.byId[running.id] else nil
	if running and course then
		add({
			kind = "ring",
			id = running.id,
			position = SpaceZones.toWorld(course.rings[running.next]),
			color = GOLD,
			rank = 0,
		})
		return list -- nothing else counts now
	end
	local view = math.max(SHOAL_VIEW, SHOAL_VIEW_PER_SCANNER * State.getGear().scanner)
	for _, item in SpaceZones.shoalsAt(time) do
		if item.lane <= tier + 1 and within(item.position, view) then
			add({
				kind = "shoal",
				id = item.key,
				position = SpaceZones.toWorld(item.position),
				color = SpaceZones.byId[item.zone].color,
				rank = 1,
				alien = item.alien,
			})
		end
	end
	local comet = SpaceZones.cometAt(time)
	if comet then
		add({ kind = "comet", id = "comet", position = SpaceZones.toWorld(comet), color = WARM, rank = 2 })
	end
	local station = SpaceZones.station
	if not within(station.position, STATION_NEAR) then
		-- A full bag makes the way to a buyer the most useful sign of all.
		add({
			kind = "station",
			id = "station",
			position = SpaceZones.toWorld(station.position),
			color = SpaceZones.byId[station.zone].color,
			rank = if State.isBackpackFull() then 0 else 3,
			name = station.name,
		})
	end
	if State.isBackpackFull() then
		local profile = State.getProfile()
		for _, buoy in SpaceRules.buoys do
			local zone = SpaceZones.byId[buoy.zone]
			local isSecret = zone.hidden and not (profile and profile.stamps[zone.id])
			if not isSecret and zone.minRocket <= tier and within(buoy.position, VIEW.zone) then
				add({ kind = "buoy", id = buoy.zone, position = SpaceZones.toWorld(buoy.position), color = WARM, rank = 0 })
			end
		end
	end
	local whale = SpaceZones.whaleAt(time)
	if within(whale, VIEW.whale) then
		add({ kind = "whale", id = "whale", position = SpaceZones.toWorld(whale), color = WHALE, rank = 4, name = SpaceZones.whale.name })
	end
	local mine = spaceProfile()
	for _, item in SpaceRules.courses.list do
		if item.race.minRocket <= tier and within(item.rings[1], VIEW.race) then
			add({
				kind = "race",
				id = item.race.id,
				position = SpaceZones.toWorld(item.rings[1]),
				color = GOLD,
				rank = 5,
				name = item.race.name,
			})
		end
	end
	for _, photo in SpaceZones.photos.list do
		if mine and not mine.photos[photo.id] and photo.minRocket <= tier and within(photo.position, VIEW.photo) then
			add({ kind = "photo", id = photo.id, position = SpaceZones.toWorld(photo.position), color = PHOTO, rank = 5 })
		end
	end
	for _, hole in SpaceZones.wormholes do
		for side, place in { a = hole.a, b = hole.b } :: { [string]: Vector3 } do
			if hole.minRocket <= tier and within(place, VIEW.hole) then
				add({ kind = "hole", id = `{hole.id}:{side}`, position = SpaceZones.toWorld(place), color = HOLE, rank = 5 })
			end
		end
	end
	-- What a better rocket opens. Hidden places stay hidden.
	for _, zone in SpaceZones.list do
		if zone.minRocket == tier + 1 and not zone.hidden and within(zone.center, VIEW.zone) then
			add({
				kind = "zone",
				id = zone.id,
				position = SpaceZones.toWorld(zone.center),
				color = zone.color,
				rank = 6,
				locked = true,
				name = zone.name,
			})
		end
	end
	return list
end

local function findAction(position: Vector3, time: number): Action?
	if not FlightController.canSteer() or race then
		return nil
	end
	local mine = spaceProfile()
	for _, photo in SpaceZones.photos.list do
		if mine and not mine.photos[photo.id] and photo.minRocket <= rocketTier() then
			if (photo.position - position).Magnitude <= SpaceZones.photos.range then
				return { kind = "photo", id = photo.id, name = photo.name }
			end
		end
	end
	if os.clock() >= hungryAt and (SpaceZones.whaleAt(time) - position).Magnitude <= SpaceZones.whale.feedRange then
		return { kind = "feed", id = "whale", name = SpaceZones.whale.name }
	end
	-- The window stops the ship; only offer it where the ship also comes to rest in reach.
	local hull = FlightController.getHull()
	local rest = if hull then hull.AssemblyLinearVelocity / Flight.rockets[rocketTier() + 1].brake else Vector3.zero
	local kiosk = SpaceRules.kioskAt(position + rest)
	if kiosk ~= SpaceRules.kioskAt(position) then
		return nil
	end
	return if kiosk then { kind = kiosk, id = kiosk } else nil
end

local function setAction(new: Action?)
	local old = action
	if (old and old.kind .. old.id) == (new and new.kind .. new.id) then
		return
	end
	action = new
	SpaceController.actionChanged:Fire(new)
end

-- A known wormhole takes the ship along as soon as it flies in.
local function stepHoles(position: Vector3)
	local mine = spaceProfile()
	for _, hole in SpaceZones.wormholes do
		local near = math.min((hole.a - position).Magnitude, (hole.b - position).Magnitude)
		if near > hole.radius * 1.5 then
			holeArmed[hole.id] = true
		elseif
			near <= hole.radius
			and holeArmed[hole.id] ~= false
			and mine
			and mine.holes[hole.id .. ":a"]
			and mine.holes[hole.id .. ":b"]
			and hole.minRocket <= rocketTier()
			and FlightController.getState() == "SpaceFlight"
			and os.clock() >= holeTryAt
		then
			holeArmed[hole.id] = false
			holeTryAt = os.clock() + 2
			task.spawn(function()
				-- The server may still have an older position of the ship; a moment later it has seen the way through.
				for _ = 1, HOLE_TRIES do
					local reply = Request.call("Space.Wormhole", hole.id)
					if reply.ok then
						AudioController.play("world.launch")
					end
					if reply.ok or reply.error ~= "far" then
						return
					end
					task.wait(STEP)
				end
			end)
		end
	end
end

local function stepDust(position: Vector3, time: number, deltaTime: number)
	local pass = SpaceRules.cometPass(time)
	if dust and dust.pass ~= pass then
		dust = nil
	end
	if pass and SpaceRules.inTail(position, time) then
		local current = dust or SpaceRules.newDust(pass)
		current.seconds += deltaTime
		dust = current
	end
end

local function endRace()
	if race then
		race = nil
		SpaceController.raceChanged:Fire(nil)
	end
end

local function step(deltaTime: number)
	local time = now()
	local active = SpaceZones.tideAt(time).active
	local isNewTide = active ~= tide
	tide = active
	local def = if active then SpaceZones.tides.byId[active] else nil
	FlightController.setSpeedMult(if def then def.speedMult else 1)

	local position = shipPosition()
	local before = shoal
	shoal = if position then SpaceZones.shoalNear(position, time, rocketTier()) else nil
	local isNewShoal = (before and before.key) ~= (shoal and shoal.key)
	if isNewTide or isNewShoal then
		State.refreshOdds()
	end
	if isNewTide then
		SpaceController.tideChanged:Fire(active)
	end
	if isNewShoal then
		SpaceController.shoalChanged:Fire(shoal)
	end
	if songs > 0 and not hasSong() then
		songs = 0
		State.refreshOdds()
		SpaceController.songChanged:Fire(0)
	end

	if position then
		stepDust(position, time, deltaTime)
		stepHoles(position)
		marks = collectMarks(position, time)
		setAction(findAction(position, time))
		SpaceController.marksChanged:Fire()
	elseif #marks > 0 or action or race then
		marks = {}
		setAction(nil)
		endRace()
		SpaceController.marksChanged:Fire()
	end
end

-- Messages of the server ------------------------------------------------------------------------

local function onRace(info: any)
	local def = raceDef(info.race)
	if def == nil then
		return
	elseif info.event == "start" then
		local rocket = if type(info.rocket) == "number" then info.rocket else rocketTier()
		race = {
			id = def.id,
			name = def.name,
			next = 2,
			passed = 1,
			rings = def.rings,
			startedAt = os.clock() - (if type(info.ago) == "number" then info.ago else 0),
			times = SpaceZones.raceTimes(def, rocket),
		}
		AudioController.play("world.launch")
		SpaceController.raceChanged:Fire(race)
	elseif info.event == "ring" then
		local current = race
		if current and current.id == def.id and type(info.ring) == "number" then
			current.passed = info.ring
			current.next = if info.ring >= def.rings then 1 else info.ring + 1
			AudioController.play("world.bell", { speed = 1 + 0.04 * info.ring })
			AudioController.haptic("tick")
			SpaceController.raceChanged:Fire(current)
		end
	elseif info.event == "finish" then
		endRace()
		local medal = if type(info.medal) == "number" then info.medal else 0
		AudioController.play(if medal > 0 then "world.questDone" else "world.quest")
		SpaceController.raceFinished:Fire({
			id = def.id,
			name = def.name,
			seconds = info.seconds or 0,
			medal = medal,
			best = info.best or 0,
			amount = info.amount or 0,
		})
	else
		endRace()
	end
end

local function onState(info: any)
	if type(info) ~= "table" then
		return
	elseif info.kind == "race" then
		onRace(info)
	elseif info.kind == "dust" then
		State.showToast("success", "space.comet.dust", { amount = info.amount })
	elseif info.kind == "hole" then
		if type(info.id) == "string" then
			holeArmed[info.id] = false -- the ship is inside right now; the first jump starts with a new approach
		end
		State.showToast("success", if info.open then "space.hole.open" else "space.hole.first")
	elseif info.kind == "whale" then
		songs = if type(info.catches) == "number" then info.catches else 0
		songUntil = os.clock() + (info.left or 0)
		hungryAt = os.clock() + (info.again or 0)
		State.refreshOdds()
		SpaceController.songChanged:Fire(songs)
	end
end

-- For the UI ---------------------------------------------------------------------------------------

function SpaceController.getTide(): SpaceZones.TideState
	return SpaceZones.tideAt(now())
end

-- The shoal around the ship.
function SpaceController.getShoal(): SpaceZones.Shoal?
	return shoal
end

-- Everything worth a sign right now, not sorted. New about four times per second.
function SpaceController.getMarks(): { Mark }
	return marks
end

function SpaceController.getAction(): Action?
	return action
end

function SpaceController.getRace(): Race?
	return race
end

-- Catches left with Luma's luck, and seconds until it ends.
function SpaceController.getSong(): (number, number)
	return if hasSong() then songs else 0, math.max(0, songUntil - os.clock())
end

-- Dust gathered in the running comet pass and its limit, with worldMult not included. nil outside of a pass.
function SpaceController.getDust(): (number?, number)
	local comet = SpaceZones.comet
	return if dust then math.floor(math.min(comet.dustMax, dust.seconds * comet.dustPerSecond)) else nil, comet.dustMax
end

-- The offered action, for everything but kiosks (the UI opens their window). Yields.
function SpaceController.act()
	local current = action
	if current == nil or acting then
		return
	end
	acting = true
	if current.kind == "photo" then
		local reply = Request.call("Space.Photo", current.id)
		if reply.ok then
			AudioController.play("world.item")
			State.showToast("success", "space.photo.done", { name = current.name or "", amount = reply.amount or 0 })
		else
			State.showError(reply.error)
		end
	elseif current.kind == "feed" then
		local reply = Request.call("Space.FeedWhale")
		if reply.ok then
			AudioController.play("world.talk", { speed = 0.6 })
			local treat = Treats.byId[reply.treat]
			State.showToast("success", "space.whale.thanks", {
				treat = if treat then treat.name else "",
				luck = Format.luck(SpaceZones.whale.luck),
				count = reply.catches or 0,
			})
		else
			if type(reply.again) == "number" then
				hungryAt = os.clock() + reply.again
			end
			State.showError(reply.error)
		end
	end
	acting = false
end

function SpaceController.start()
	if started then
		return
	end
	started = true
	assert(Flight.space.siteId == SpaceZones.siteId, "Flight and SpaceZones name different places")
	addRules()
	Net.on("Space.State", onState)
	task.spawn(function()
		local last = os.clock()
		while true do
			local clock = os.clock()
			local good, problem = pcall(step, clock - last)
			last = clock
			if not good then
				warn("[StarPals] SpaceController step failed: " .. tostring(problem))
			end
			task.wait(if State.isInSpace() then STEP else IDLE_STEP)
		end
	end)
end

return SpaceController
