--!strict
-- The Starsea: open space between Pompom and Glimmer, played like the sea in Fisch. Zones, tides, shoals, landing gates,
-- station and everything else to do out there. Design: docs/weltraum/KONZEPT-WELTRAUM.md.
-- Every position is relative to `center`; toWorld() converts. Distances studs, times seconds, chances fractions.
-- Clocks (tides, shoals, comet, whale) are pure functions of Workspace:GetServerTimeNow(): nothing has to be sent.
-- This module must not require Sites, because Sites requires it (docs/integration/space-data.md).

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)
local SpaceAliens = require(script.Parent.SpaceAliens)

local rgb = Color3.fromRGB
local V = Vector3.new

export type SpaceZone = {
	id: string, -- also the spot id
	name: string,
	center: Vector3,
	radius: number,
	inner: number, -- nothing happens closer to the middle: planet globe or station
	minRocket: number,
	hidden: boolean?,
	color: Color3,
	greeting: string, -- second line of the zone banner
}
export type Rocket = { cruise: number, boost: number, range: number }
export type Tide = {
	id: string,
	name: string,
	luck: number,
	speedMult: number, -- cruise speed of every rocket
	shoalRadiusMult: number,
	color: Color3,
	blurb: string,
}
export type TideState = {
	active: string?,
	left: number, -- seconds; 0 when nothing is active
	next: string,
	nextIn: number,
}
export type Shoal = {
	key: string, -- stable for the life of a shoal
	lane: number,
	zone: string,
	position: Vector3,
	radius: number,
	alien: string, -- the species it is made of
	left: number,
}
export type LandingGate = { siteId: string, planet: string, position: Vector3, radius: number, minRocket: number }
export type RingRace = {
	id: string,
	name: string,
	zone: string,
	minRocket: number,
	rings: number,
	ringRadius: number,
	center: Vector3,
	size: number, -- radius of the loop
	waves: number, -- ups and downs per round
	lift: number, -- height of them, share of the radius
}
export type Wormhole = { id: string, a: Vector3, b: Vector3, minRocket: number, radius: number }

local SITE = "starsea"
local CENTER = V(1500, 7000, 1500)
local RADIUS = 4500
local GLOBE = 420 -- radius of both planet globes

local POMPOM = V(-2200, 0, -1600)
local GLIMMER = V(2100, 200, 1500)
local HARBOUR = V(-1100, 150, -1040)

-- Index = rocket level + 1. `range` is measured from the middle of Pompom. Behind it the ship turns gently
-- around and Pip says why. Boost is for fun and races: it lasts boostTime and refills by itself.
local rockets: { Rocket } = {
	{ cruise = 90, boost = 1.5, range = 1700 },
	{ cruise = 130, boost = 1.55, range = 2300 },
	{ cruise = 180, boost = 1.6, range = 6200 },
	{ cruise = 240, boost = 1.7, range = 7300 },
}

-- The order is the order of the alien book: near to far.
local zoneList: { SpaceZone } = {
	{
		id = "space_orbit_pompom",
		name = "Pompom Orbit",
		center = POMPOM,
		radius = 800,
		inner = 480,
		minRocket = 0,
		color = rgb(111, 168, 140),
		greeting = "Home is right below you.",
	},
	{
		id = "space_harbour",
		name = "Lantern Harbour",
		center = HARBOUR,
		radius = 380,
		inner = 130,
		minRocket = 0,
		color = rgb(255, 184, 102),
		greeting = "Everybody stops here for cocoa.",
	},
	{
		id = "space_nebula",
		name = "Rust Nebula",
		center = V(-900, 300, -2600),
		radius = 480,
		inner = 0,
		minRocket = 1,
		color = rgb(181, 88, 63),
		greeting = "Soft clouds. Fly right through!",
	},
	{
		id = "space_asteroids",
		name = "Boulder Drift",
		center = V(-2300, -200, 50),
		radius = 450,
		inner = 0,
		minRocket = 1,
		color = rgb(165, 138, 102),
		greeting = "The rocks are bouncy. Go on, bump one!",
	},
	{
		id = "space_comet",
		name = "Comet Trail",
		center = V(300, 400, -700),
		radius = 480,
		inner = 0,
		minRocket = 2,
		color = rgb(191, 228, 242),
		greeting = "Warm sparks from a thousand comets.",
	},
	{
		id = "space_orbit_glimmer",
		name = "Glimmer Orbit",
		center = GLIMMER,
		radius = 800,
		inner = 480,
		minRocket = 2,
		color = rgb(122, 107, 214),
		greeting = "Hear the crystals ring?",
	},
	{
		id = "space_lost_moon",
		name = "Lost Moon",
		center = V(100, -1100, 1100),
		radius = 240,
		inner = 70,
		minRocket = 2,
		hidden = true,
		color = rgb(201, 198, 180),
		greeting = "Shh. It thinks nobody can see it.",
	},
	{
		id = "space_aurora",
		name = "Aurora Veil",
		center = V(2500, 600, -1700),
		radius = 550,
		inner = 0,
		minRocket = 3,
		color = rgb(79, 211, 154),
		greeting = "Curtains of light, as tall as worlds.",
	},
	{
		id = "space_deep",
		name = "The Quiet Deep",
		center = V(300, -500, 3300),
		radius = 650,
		inner = 0,
		minRocket = 3,
		color = rgb(51, 64, 122),
		greeting = "So quiet. Something old lives here.",
	},
}

-- The open-ocean pool: everywhere between the zones.
local OPEN: SpaceZone = {
	id = "space_open",
	name = "Open Space",
	center = Vector3.zero,
	radius = RADIUS,
	inner = 0,
	minRocket = 0,
	color = rgb(135, 147, 184),
	greeting = "Stars in every direction.",
}

-- Zone -> species -> share of the base weight of its tier (SpotDef.weights). The shares of a tier always sum to 1,
-- so every zone keeps the global odds 60 / 25 / 10 / 4 / 0.9 / 0.1.
local weights: { [string]: { [string]: number } } = {
	space_orbit_pompom = {
		twinkip = 0.6, moofin = 0.4,
		floofel = 0.6, orbitoo = 0.4,
		nebbit = 0.5, shelluna = 0.5,
		mooncalf = 0.75, saturnip = 0.25,
		novabun = 1,
	},
	space_harbour = {
		twinkip = 0.4, moofin = 0.6,
		floofel = 0.4, orbitoo = 0.6,
		nebbit = 0.4, shelluna = 0.6,
		mooncalf = 0.5, saturnip = 0.5,
		novabun = 1,
	},
	space_nebula = {
		moofin = 0.6, crumbit = 0.4,
		floofel = 0.5, cometot = 0.5,
		nebbit = 0.7, flarepup = 0.3,
		mooncalf = 0.6, saturnip = 0.4,
		novabun = 1,
	},
	space_asteroids = {
		moofin = 0.2, crumbit = 0.8,
		orbitoo = 0.7, cometot = 0.3,
		nebbit = 0.2, flarepup = 0.2, shelluna = 0.6,
		mooncalf = 0.3, saturnip = 0.7,
		novabun = 0.7, eclipsoo = 0.3,
	},
	space_comet = {
		zippet = 0.75, snoozle = 0.25,
		orbitoo = 0.25, cometot = 0.75,
		flarepup = 1,
		mooncalf = 0.4, saturnip = 0.6,
		novabun = 0.6, eclipsoo = 0.4,
	},
	space_orbit_glimmer = {
		zippet = 0.5, glimsy = 0.5,
		cometot = 0.6, noodlune = 0.4,
		flarepup = 0.6, wispern = 0.4,
		mooncalf = 0.4, saturnip = 0.6,
		novabun = 0.5, eclipsoo = 0.5,
	},
	space_lost_moon = {
		crumbit = 0.5, snoozle = 0.5,
		orbitoo = 0.4, noodlune = 0.6,
		shelluna = 0.5, wispern = 0.5,
		mooncalf = 0.6, saturnip = 0.4,
		novabun = 0.5, eclipsoo = 0.5,
	},
	space_aurora = {
		glimsy = 0.6, snoozle = 0.4,
		noodlune = 1,
		wispern = 1,
		saturnip = 0.25, veiloo = 0.75,
		eclipsoo = 1,
	},
	space_deep = {
		glimsy = 0.4, snoozle = 0.6,
		noodlune = 1,
		wispern = 1,
		saturnip = 0.4, veiloo = 0.6,
		eclipsoo = 1,
		vastara = 1,
	},
	space_open = {
		twinkip = 0.35, moofin = 0.35, crumbit = 0.2, zippet = 0.1,
		floofel = 0.5, orbitoo = 0.5,
		nebbit = 0.5, shelluna = 0.5,
		mooncalf = 0.6, saturnip = 0.4,
		novabun = 1,
	},
}

local zoneById: { [string]: SpaceZone } = {}
local spotList: { Types.SpotDef } = {}
local spotById: { [string]: Types.SpotDef } = {}
local spotIds: { string } = {}

local function addSpot(zone: SpaceZone)
	local pool: { string } = {}
	for _, alien in SpaceAliens.list do
		if table.find(alien.spots, zone.id) then
			table.insert(pool, alien.id)
		end
	end
	local spot: Types.SpotDef = {
		id = zone.id,
		site = SITE,
		name = zone.name,
		pool = pool,
		hidden = zone.hidden,
		weights = weights[zone.id],
	}
	zoneById[zone.id] = zone
	spotById[zone.id] = spot
	table.insert(spotList, spot)
	table.insert(spotIds, zone.id)
end
addSpot(OPEN)
for _, zone in zoneList do
	addSpot(zone)
end

-- Joins Sites.byId (not Sites.list) as the site "starsea". Its weather is the comet pass: only then come the variant
-- "Stardusted" and the mythic.
local site: Types.SiteDef = {
	id = SITE,
	planet = SITE,
	name = "Starsea",
	rocketTier = 0,
	origin = CENTER,
	lighting = SITE,
	weather = "comet_pass",
	spots = spotIds,
}
local planet: Types.PlanetDef = {
	id = SITE,
	name = "Starsea",
	blurb = "The sea between the worlds.",
	color = rgb(120, 104, 190),
	sites = { SITE },
}

-- Blue black, one hard star from the side (painted into the sky), and enough cool light to read every ship.
local lighting: Types.LightingPreset = {
	clockTime = 0,
	ambient = rgb(84, 90, 112),
	outdoorAmbient = rgb(112, 120, 146),
	brightness = 3.2,
	exposure = 0.3,
	atmosphere = { density = 0, offset = 0, color = rgb(40, 52, 88), decay = rgb(30, 38, 70), glare = 0, haze = 0 },
	bloom = { intensity = 0.3, size = 18, threshold = 1.7 },
	colorCorrection = { brightness = 0.01, contrast = 0.06, saturation = 0.04, tint = rgb(250, 250, 255) },
	stars = 5000,
	aurora = 0,
	colorShiftTop = rgb(36, 28, 14),
	latitude = 40,
	paintedClockTime = 15,
}

-- Tides --------------------------------------------------------------------------
-- One every ten minutes, always in this order. They start when the weather of the planets has been over for two
-- minutes (Conditions.weatherInterval has the same length), so there is always something to look forward to.

local tideTimes = { interval = 600, offset = 300, duration = 240, favourite = 3 }
local tideList: { Tide } = {
	{
		id = "solar_wind",
		name = "Solar Wind",
		luck = 0.15,
		speedMult = 1.2,
		shoalRadiusMult = 1,
		color = rgb(255, 214, 110),
		blurb = "All rockets fly faster.",
	},
	{
		id = "nebula_bloom",
		name = "Nebula Bloom",
		luck = 0.15,
		speedMult = 1,
		shoalRadiusMult = 1.5,
		color = rgb(236, 132, 112),
		blurb = "Shoals grow bigger.",
	},
	{
		id = "comet_pass",
		name = "Comet Pass",
		luck = 0.35,
		speedMult = 1,
		shoalRadiusMult = 1,
		color = rgb(255, 160, 90),
		blurb = "Follow the big comet!",
	},
}
local tideById: { [string]: Tide } = {}
for _, tide in tideList do
	tideById[tide.id] = tide
end

-- For Conditions.weather.byId (not .list): lets Luck.sources, the odds window and the variant names work unchanged.
local weather: { Types.WeatherDef } = {}
for _, tide in tideList do
	table.insert(weather, {
		id = tide.id,
		planet = SITE,
		name = tide.name,
		variantName = "Stardusted",
		luck = tide.luck,
		startKey = `tide.{tide.id}.start`,
		endKey = `tide.{tide.id}.end`,
		color = tide.color,
	})
end

local function tideAt(now: number): TideState
	local slot = math.floor(now / tideTimes.interval)
	local inside = now - slot * tideTimes.interval
	local function idOf(index: number): string
		return tideList[index % #tideList + 1].id
	end
	if inside < tideTimes.offset then
		return { active = nil, left = 0, next = idOf(slot), nextIn = tideTimes.offset - inside }
	end
	local nextIn = tideTimes.interval - inside + tideTimes.offset
	if inside < tideTimes.offset + tideTimes.duration then
		local left = tideTimes.offset + tideTimes.duration - inside
		return { active = idOf(slot), left = left, next = idOf(slot + 1), nextIn = nextIn }
	end
	return { active = nil, left = 0, next = idOf(slot + 1), nextIn = nextIn }
end

-- Seconds since the start of the running comet pass, or nil.
local function cometTime(now: number): number?
	local tide = tideAt(now)
	return if tide.active == "comet_pass" then tideTimes.duration - tide.left else nil
end

-- Shoals ---------------------------------------------------------------------------
-- Glowing groups that drift through a zone for a few minutes. Every lane has at most one shoal; the lanes start one
-- after the other. A shoal never runs dry, so nobody can take it away from anybody.

local shoalRules = {
	period = 300, -- per lane, start to start
	life = 240,
	stagger = 75, -- between two lanes
	radius = 90,
	luck = 0.25, -- source "hidden", like a hidden spot
	featuredMult = 2, -- the species of the shoal is this much more likely
	featuredMax = 0.8,
	drift = 0.35, -- radians around the middle of the zone during its life
	-- Lane n needs rocket n - 1, so a starter rocket always has a shoal to go to.
	lanes = {
		{ "space_orbit_pompom", "space_harbour" },
		{ "space_nebula", "space_asteroids" },
		{ "space_comet", "space_orbit_glimmer" },
		{ "space_aurora", "space_deep" },
	},
	tiers = { { id = "uncommon", weight = 50 }, { id = "rare", weight = 38 }, { id = "epic", weight = 12 } },
}

local function shoalOf(lane: number, now: number): Shoal?
	local laneNow = now - (lane - 1) * shoalRules.stagger
	local slot = math.floor(laneNow / shoalRules.period)
	local age = laneNow - slot * shoalRules.period
	if age >= shoalRules.life then
		return nil
	end
	local rng = Random.new(slot * 16 + lane)
	local zones = shoalRules.lanes[lane]
	local zone = zoneById[zones[rng:NextInteger(1, #zones)]]

	local pick = rng:NextNumber() * 100
	local tier = shoalRules.tiers[1].id
	for _, entry in shoalRules.tiers do
		tier = entry.id
		pick -= entry.weight
		if pick < 0 then
			break
		end
	end
	local members: { string } = {}
	for _, alien in SpaceAliens.list do
		if alien.rarity == tier and table.find(alien.spots, zone.id) then
			table.insert(members, alien.id)
		end
	end
	local alien = members[rng:NextInteger(1, #members)]

	-- It drifts on an arc around the middle, so it can neither leave the zone nor touch planet or station.
	local tide = tideAt(now).active
	local mult = if tide then tideById[tide].shoalRadiusMult else 1
	local margin = shoalRules.radius * 1.5
	local reach = rng:NextNumber(math.min(zone.inner + margin, zone.radius - margin), zone.radius - margin)
	local angle = rng:NextNumber(0, 2 * math.pi) + shoalRules.drift * age / shoalRules.life
	local tilt = rng:NextNumber(-0.35, 0.35)
	local offset = V(math.cos(angle) * math.cos(tilt), math.sin(tilt), math.sin(angle) * math.cos(tilt)) * reach
	return {
		key = `{lane}:{slot}`,
		lane = lane,
		zone = zone.id,
		position = zone.center + offset,
		radius = shoalRules.radius * mult,
		alien = alien,
		left = shoalRules.life - age,
	}
end

local function shoalsAt(now: number): { Shoal }
	local shoals: { Shoal } = {}
	for lane = 1, #shoalRules.lanes do
		local shoal = shoalOf(lane, now)
		if shoal then
			table.insert(shoals, shoal)
		end
	end
	return shoals
end

-- The shoal a position is inside of, or nil. Only shoals in reach of the rocket count.
local function shoalNear(position: Vector3, now: number, rocket: number): Shoal?
	for _, shoal in shoalsAt(now) do
		if shoal.lane <= rocket + 1 and (position - shoal.position).Magnitude <= shoal.radius then
			return shoal
		end
	end
	return nil
end

-- Odds -------------------------------------------------------------------------------
-- Both functions turn one table of Luck.odds into another, for CatchService.addRule and State.addRule.

-- The friends of a tide become more common inside their tier. The chances of the tiers do not change.
local function withTide(odds: Types.OddsTable, tideId: string?): Types.OddsTable
	if tideId == nil then
		return odds
	end
	local sums: { [string]: number } = {}
	local function boosted(entry: Types.OddsEntry): number
		return entry.chance * (if SpaceAliens.tides[entry.alien] == tideId then tideTimes.favourite else 1)
	end
	for _, entry in odds.list do
		sums[entry.rarity] = (sums[entry.rarity] or 0) + boosted(entry)
	end
	local aliens = table.clone(odds.aliens)
	local list: { Types.OddsEntry } = {}
	for _, entry in odds.list do
		local chance = odds.tiers[entry.rarity] * boosted(entry) / sums[entry.rarity]
		aliens[entry.alien] = chance
		table.insert(list, { alien = entry.alien, rarity = entry.rarity, chance = chance })
	end
	return { spot = odds.spot, luck = odds.luck, tiers = odds.tiers, aliens = aliens, list = list }
end

-- The species of a shoal is `featuredMult` times as likely; everybody else shares the rest as before.
local function withShoal(odds: Types.OddsTable, alienId: string): Types.OddsTable
	local before = odds.aliens[alienId] or 0
	if before <= 0 or before >= 1 then
		return odds
	end
	local featured = math.max(before, math.min(before * shoalRules.featuredMult, shoalRules.featuredMax))
	local scale = (1 - featured) / (1 - before)
	local tiers: { [string]: number } = {}
	for tier in odds.tiers do
		tiers[tier] = 0
	end
	local aliens = table.clone(odds.aliens)
	local list: { Types.OddsEntry } = {}
	for _, entry in odds.list do
		local chance = if entry.alien == alienId then featured else entry.chance * scale
		aliens[entry.alien] = chance
		tiers[entry.rarity] += chance
		table.insert(list, { alien = entry.alien, rarity = entry.rarity, chance = chance })
	end
	return { spot = odds.spot, luck = odds.luck, tiers = tiers, aliens = aliens, list = list }
end

-- Places -------------------------------------------------------------------------------

local function toWorld(position: Vector3): Vector3
	return CENTER + position
end

local function toRelative(world: Vector3): Vector3
	return world - CENTER
end

-- The zone of a position: a named one, else open space. nil outside the Starsea and inside a planet or the station.
local function zoneAt(position: Vector3): SpaceZone?
	for _, zone in zoneList do
		local distance = (position - zone.center).Magnitude
		if distance < zone.inner then
			return nil
		elseif distance <= zone.radius then
			return zone
		end
	end
	return if position.Magnitude <= RADIUS then OPEN else nil
end

local function rocketOf(level: number): Rocket
	return rockets[math.clamp(math.floor(level), 0, #rockets - 1) + 1]
end

local function inRange(position: Vector3, rocket: number): boolean
	return position.Magnitude <= RADIUS and (position - POMPOM).Magnitude <= rocketOf(rocket).range
end

-- Smallest rocket that may be at this position: range and zone together.
local function rocketFor(position: Vector3): number
	local zone = zoneAt(position)
	local needed = if zone then zone.minRocket else 0
	for level = needed, #rockets - 1 do
		if inRange(position, level) then
			return level
		end
	end
	return #rockets - 1
end

-- The zone a player can catch in, or nil and an error code ("far", "locked").
local function catchZone(position: Vector3, rocket: number): (SpaceZone?, string?)
	local zone = zoneAt(position)
	if zone == nil then
		return nil, "far"
	elseif rocket < zone.minRocket or not inRange(position, rocket) then
		return nil, "locked"
	end
	return zone, nil
end

local function flightTime(from: Vector3, to: Vector3, rocket: number): number
	return (to - from).Magnitude / rocketOf(rocket).cruise
end

-- Landing gates -----------------------------------------------------------------------
-- They float 160 studs above the globe on the side that ships come from.

local gates: { LandingGate } = {
	{ siteId = "pompom_meadow", planet = "pompom", position = POMPOM + V(520, 80, 245), radius = 60, minRocket = 0 },
	{ siteId = "pompom_dunes", planet = "pompom", position = POMPOM + V(60, 80, 571), radius = 60, minRocket = 1 },
	{ siteId = "glimmer_hollow", planet = "glimmer", position = GLIMMER + V(-540, 60, -205), radius = 60, minRocket = 2 },
	{ siteId = "glimmer_lake", planet = "glimmer", position = GLIMMER + V(-60, 60, -574), radius = 60, minRocket = 3 },
}
local gateBySite: { [string]: LandingGate } = {}
for _, gate in gates do
	gateBySite[gate.siteId] = gate
end

-- Station and buoys --------------------------------------------------------------------

local station = {
	name = "Lantern Harbour",
	zone = "space_harbour",
	position = HARBOUR,
	radius = 120, -- of the building with its pads (world/space/Station); the zone starts at 130
	bays = 6, -- LandingPad with SiteId = "starsea", PadId = "station_1" ... "station_6"
	dockRange = 60, -- the kiosk opens for a ship this close to a bay, nobody has to get out
	-- Sales buoys (KioskKind = "bot") in every other named zone, so a full bag is never a long flight.
	buoyRange = 60,
	buoyOffset = V(0, 40, 0), -- from the middle; zones with a globe use the direction of the station instead
}

local function buoyPosition(zoneId: string): Vector3?
	local zone = zoneById[zoneId]
	if zone == nil or zoneId == OPEN.id or zoneId == station.zone then
		return nil
	elseif zone.inner == 0 then
		return zone.center + station.buoyOffset
	end
	return zone.center + (HARBOUR - zone.center).Unit * (zone.inner + 110)
end

-- Curves --------------------------------------------------------------------------------

local function lengthOf(points: { Vector3 }, closed: boolean): number
	local sum = 0
	for index = 2, #points do
		sum += (points[index] - points[index - 1]).Magnitude
	end
	return if closed then sum + (points[1] - points[#points]).Magnitude else sum
end

-- Point and direction after `distance` studs along the points.
local function along(points: { Vector3 }, distance: number, closed: boolean): (Vector3, Vector3)
	local left = if closed then distance % lengthOf(points, true) else math.clamp(distance, 0, lengthOf(points, false))
	local last = if closed then #points else #points - 1
	for index = 1, last do
		local from, to = points[index], points[index % #points + 1]
		local size = (to - from).Magnitude
		if left <= size or index == last then
			return from:Lerp(to, math.clamp(left / size, 0, 1)), (to - from).Unit
		end
		left -= size
	end
	return points[1], V(0, 0, -1)
end

-- Ring races ------------------------------------------------------------------------------
-- Against the clock, never against somebody. Missing a ring only costs time.

local races: { RingRace } = {
	{
		id = "race_first_loop",
		name = "First Loop",
		zone = "space_orbit_pompom",
		minRocket = 0,
		rings = 12,
		ringRadius = 26,
		center = POMPOM,
		size = 660,
		waves = 2,
		lift = 0.1,
	},
	{
		id = "race_pebble_slalom",
		name = "Boulder Slalom",
		zone = "space_asteroids",
		minRocket = 1,
		rings = 10,
		ringRadius = 26,
		center = V(-2300, -200, 50),
		size = 300,
		waves = 5,
		lift = 0.2,
	},
	{
		id = "race_comet_dash",
		name = "Comet Dash",
		zone = "space_comet",
		minRocket = 2,
		rings = 10,
		ringRadius = 26,
		center = V(300, 400, -700),
		size = 360,
		waves = 2,
		lift = 0.25,
	},
	{
		id = "race_veil_waves",
		name = "Veil Waves",
		zone = "space_aurora",
		minRocket = 3,
		rings = 10,
		ringRadius = 28,
		center = V(2500, 600, -1700),
		size = 430,
		waves = 3,
		lift = 0.3,
	},
}
local raceRules = {
	-- Share of the time that the own rocket needs at cruise speed, so every rocket can win every medal.
	gold = 1.15,
	silver = 1.5,
	bronze = 2.5,
	giveUp = 4, -- a race older than this ends silently
	-- Once per race and UTC day for the best medal, times Economy.worldMult. A better medal later pays the difference.
	reward = { bronze = 15, silver = 25, gold = 40 },
	restart = 3, -- seconds
}

-- Middle of every ring in order. Every race is one round and ends at its first ring; a ring faces the next one.
local function raceRings(race: RingRace): { Vector3 }
	local rings: { Vector3 } = {}
	for index = 1, race.rings do
		local angle = (index - 1) / race.rings * 2 * math.pi
		local height = math.sin(angle * race.waves + 0.6) * race.lift
		table.insert(rings, race.center + V(math.cos(angle), height, math.sin(angle)) * race.size)
	end
	return rings
end

-- Time limits of a race for one rocket.
local function raceTimes(race: RingRace, rocket: number): { gold: number, silver: number, bronze: number }
	local par = lengthOf(raceRings(race), true) / rocketOf(rocket).cruise
	return { gold = par * raceRules.gold, silver = par * raceRules.silver, bronze = par * raceRules.bronze }
end

-- Comet and whale ---------------------------------------------------------------------------

-- The big comet of the Comet Pass. Slower than the slowest rocket, and it starts at Pompom for the newcomers.
local comet = {
	path = {
		V(-2850, 250, -1100), V(-2500, 250, -900), V(-1900, 250, -800), V(-1250, 320, -780), V(-600, 380, -760),
		V(300, 400, -700), V(1000, 420, 0), V(1350, 450, 700), V(1700, 700, 300), V(2300, 650, -800), V(2500, 600, -1500),
	},
	tailLength = 220,
	tailRadius = 70, -- inside it you collect sparkle
	dustPerSecond = 0.5, -- times Economy.worldMult, only inside the tail
	dustMax = 30, -- per player and pass, before worldMult
}

-- Position and direction of the comet, or nil when there is none.
local function cometAt(now: number): (Vector3?, Vector3?)
	local seconds = cometTime(now)
	if seconds == nil then
		return nil, nil
	end
	return along(comet.path, lengthOf(comet.path, false) * seconds / tideTimes.duration, false)
end

-- Luma, the Star Whale. She swims the same round forever and never minds company. She is not in the book.
local whale = {
	name = "Luma",
	path = {
		V(-2350, 350, -900), V(-1700, 380, -850), V(-1000, 420, -1300), V(-600, 380, -1700), V(200, 300, -1500),
		V(1100, 250, -900), V(1200, 150, 200), V(900, 50, 1100), V(400, -50, 1900), V(-500, 0, 1700), V(-1500, 100, 700),
		V(-2100, 200, 0), V(-2500, 300, -500),
	},
	period = 1200, -- one round
	size = 190, -- length in studs (world/space/Whale)
	feedRange = 160,
	feedCooldown = 1200, -- per player
	catches = 3, -- so many next catches get the luck
	luck = 0.25, -- source "hidden"; never added to a shoal or a hidden zone
	expires = 900,
}

local function whaleAt(now: number): (Vector3, Vector3)
	return along(whale.path, lengthOf(whale.path, true) * (now % whale.period) / whale.period, true)
end

-- Shoal, hidden zone and whale do not stack: the best one counts. With everything else that stays below the cap.
local function spotLuck(zoneId: string, inShoal: boolean, whaleFriend: boolean, hiddenLuck: number): number
	local zone = zoneById[zoneId]
	return math.max(
		if inShoal then shoalRules.luck else 0,
		if whaleFriend then whale.luck else 0,
		if zone ~= nil and zone.hidden then hiddenLuck else 0
	)
end

-- Shortcuts, shards, capsules, photos -----------------------------------------------------------

-- Open once the player has touched both ends.
local wormholes: { Wormhole } = {
	{ id = "worm_lantern", a = V(-800, 150, -820), b = V(1230, 200, 1050), minRocket = 2, radius = 45 },
	{ id = "worm_velvet", a = V(-480, 330, -2200), b = V(2050, 560, -2150), minRocket = 3, radius = 45 },
}

-- Star shards in long lines to fly through (ShardPoint, Exact = true). Same value per shard as on land.
local shards = {
	pickup = 16, -- a ship is bigger and faster than a pal on foot; land uses Shards.numbers
	reach = 60,
	spacing = 14, -- of a trail
	clusterSpacing = 12,
	perPoint = 6,
	fields = {
		space_orbit_pompom = { trails = 5, clusters = 2 },
		space_harbour = { trails = 2, clusters = 1 },
		space_nebula = { trails = 3, clusters = 2 },
		space_asteroids = { trails = 3, clusters = 4 },
		space_comet = { trails = 4, clusters = 0 },
		space_orbit_glimmer = { trails = 4, clusters = 1 },
		space_aurora = { trails = 4, clusters = 0 },
		space_deep = { trails = 2, clusters = 3 },
	} :: { [string]: { trails: number, clusters: number } },
}

-- Places of the ShardPoints of a zone; a point looks along its front (-Z).
local function shardFrames(zoneId: string): { { kind: string, frame: CFrame } }
	local frames: { { kind: string, frame: CFrame } } = {}
	local field = shards.fields[zoneId]
	local zone = zoneById[zoneId]
	if field == nil or zone == nil then
		return frames
	end
	for index = 1, field.trails + field.clusters do
		local angle = index * 2.39996 -- golden angle
		local share = 0.45 + 0.3 * ((index * 0.618) % 1)
		local reach = zone.inner + (zone.radius - zone.inner) * share
		local height = math.sin(index * 1.7) * 0.2 * (zone.radius - zone.inner)
		local position = zone.center + V(math.cos(angle) * reach, height, math.sin(angle) * reach)
		-- Around the middle, not towards it: the line leads a ship on along the zone.
		local ahead = V(-math.sin(angle), 0, math.cos(angle))
		table.insert(frames, {
			kind = if index <= field.trails then "trail" else "cluster",
			frame = CFrame.lookAt(position, position + ahead),
		})
	end
	return frames
end

-- CapsulePoint places. Five districts and five capsules a day (Shards.pickCapsules), so one comes from each district and
-- a starter rocket always reaches two.
local capsulePoints: { { district: string, position: Vector3 } } = {
	{ district = "pompom", position = V(-2850, 120, -1450) },
	{ district = "pompom", position = V(-2150, -120, -2280) },
	{ district = "pompom", position = V(-2450, 280, -1000) },
	{ district = "harbour", position = V(-930, 60, -1140) },
	{ district = "harbour", position = V(-1180, 300, -900) },
	{ district = "harbour", position = V(-1270, 80, -1180) },
	{ district = "near", position = V(-1150, 180, -2750) },
	{ district = "near", position = V(-620, 420, -2480) },
	{ district = "near", position = V(-2480, -340, 220) },
	{ district = "middle", position = V(480, 560, -900) },
	{ district = "middle", position = V(1500, 380, 1750) },
	{ district = "middle", position = V(2500, 60, 2050) },
	{ district = "far", position = V(2700, 760, -1500) },
	{ district = "far", position = V(200, -700, 3500) },
	{ district = "far", position = V(520, -320, 3050) },
}

-- Fly into the frame and press the camera button. Once per place, times Economy.worldMult.
local photos = {
	reward = 30,
	range = 60,
	list = {
		{ id = "photo_home", name = "Hello, Pompom!", position = V(-1560, 260, -1300), minRocket = 0 },
		{ id = "photo_lanterns", name = "Lantern Night", position = V(-1100, 260, -860), minRocket = 0 },
		{ id = "photo_cotton", name = "Inside the Cloud", position = V(-900, 520, -2600), minRocket = 1 },
		{ id = "photo_pebbles", name = "Among the Boulders", position = V(-2300, 120, 50), minRocket = 1 },
		{ id = "photo_glimmer", name = "Dark Side Morning", position = V(1500, 420, 1200), minRocket = 2 },
		{ id = "photo_veil", name = "Behind the Curtain", position = V(2500, 900, -1700), minRocket = 3 },
	},
}

-- Residents of the station -----------------------------------------------------------------------
-- Exactly the format of Config/Residents (ResidentDef); Residents.luau appends this list.

local residents: { any } = {
	{
		id = "captain_wick",
		site = SITE,
		name = "Captain Wick",
		robot = { shell = rgb(255, 196, 120), trim = rgb(120, 80, 110), light = rgb(255, 236, 170), height = 5.8 },
		activity = "stargaze",
		prop = "telescope",
		lines = { "Welcome aboard, little captain!", "I light every lantern myself.", "Lost? Just follow my light home." },
		hint = "A moon is missing on my map. Look down, far below.",
		quest = {
			id = "wick_moon",
			kind = "discover",
			goal = 1,
			daily = false,
			stardust = 150,
			treat = "moon_cake",
			treatCount = 2,
			ask = "One moon is missing on my map. Can you find it?",
			short = "Find the lost moon",
			thanks = "There it is! I will light a lantern for it.",
		},
	},
	{
		id = "marsha",
		site = SITE,
		name = "Marsha",
		alien = {
			body = "puff",
			primary = rgb(255, 214, 196),
			secondary = rgb(255, 248, 240),
			accent = rgb(176, 112, 90),
			eyes = { count = 2, size = 0.28, style = "round" },
			extras = { "scarf" },
			scale = 3.6,
			motion = "wobble",
			cute = true,
		},
		activity = "hum",
		prop = "none",
		lines = { "Cocoa for everybody!", "Two marshmallows or three?", "Careful, the stars are hot." },
		hint = "Moofin loves the Nebula Bloom. So do I!",
		quest = {
			id = "marsha_moofin",
			kind = "catch",
			goal = 4,
			species = "moofin",
			daily = true,
			stardust = 70,
			treat = "star_candy",
			treatCount = 1,
			ask = "Cocoa needs moo! Can you bring me 4 Moofin?",
			short = "Catch 4 Moofin for Marsha",
			thanks = "The best cocoa in the whole Starsea!",
		},
	},
	{
		id = "bolt",
		site = SITE,
		name = "Bolt",
		robot = { shell = rgb(150, 220, 200), trim = rgb(255, 150, 120), light = rgb(255, 240, 150), height = 4.8 },
		activity = "water",
		prop = "can",
		lines = { "Beep! Your rocket looks great.", "I polish everything. Even you!", "Better rocket, bigger sea. Beep!" },
		hint = "In the Solar Wind every rocket is faster. Whoosh!",
		quest = {
			id = "bolt_shards",
			kind = "shards",
			goal = 30,
			daily = true,
			stardust = 60,
			treat = "speedy_snack",
			treatCount = 2,
			ask = "I need shiny parts! Collect 30 star shards out there.",
			short = "Collect 30 star shards for Bolt",
			thanks = "Shiny! Shiny! Beep! Thank you!",
		},
	},
	{
		id = "nana_nebula",
		site = SITE,
		name = "Nana Nebula",
		alien = {
			body = "jelly",
			primary = rgb(214, 170, 226),
			secondary = rgb(255, 236, 246),
			accent = rgb(255, 196, 120),
			eyes = { count = 2, size = 0.27, style = "sleepy" },
			extras = { "scarf" },
			scale = 3.8,
			motion = "float",
			cute = true,
		},
		activity = "nap",
		prop = "nightcap",
		lines = { "I knew Luma when she was small.", "Sit down, dear. Space can wait.", "Zzz... oh! Hello, dear." },
		hint = "Something old wakes in the Deep when the comet comes.",
		quest = {
			id = "nana_orbit",
			kind = "spot",
			goal = 5,
			spot = "space_orbit_pompom",
			daily = true,
			stardust = 70,
			treat = "star_candy",
			treatCount = 1,
			ask = "Tell me about home, dear. Catch 5 in Pompom Orbit.",
			short = "Catch 5 aliens in Pompom Orbit",
			thanks = "Ah, that smells like home. Thank you, dear.",
		},
	},
}

-- Rewards for the alien book and the first find; pasted into Economy.indexRewards and WorldEvents.hidden.
local rewards = {
	spots = {
		space_open = 150,
		space_orbit_pompom = 150,
		space_harbour = 150,
		space_nebula = 400,
		space_asteroids = 400,
		space_comet = 1000,
		space_orbit_glimmer = 1000,
		space_lost_moon = 500,
		space_aurora = 2000,
		space_deep = 2000,
	} :: { [string]: number },
	site = 8000,
	discovery = 1000,
}

-- Catching from the ship --------------------------------------------------------------------------
-- The minigame itself is the one of Economy.catch.
local catching = {
	brakeTime = 0.6, -- the ship stops by itself when the lure is thrown
	anchorDistance = 16, -- the alien appears this far in front of the nose
	leash = 60, -- the server allows this much movement during a catch
	resumeStick = 0.5, -- after the card: this much stick ...
	resumeTime = 0.25, -- ... for this long flies on
	margin = 20, -- studs behind the edge of a zone that still count as inside for a running catch
}

return Freeze.deep({
	siteId = SITE,
	center = CENTER,
	radius = RADIUS,
	globeRadius = GLOBE,
	planets = { pompom = POMPOM, glimmer = GLIMMER },
	site = site,
	planet = planet,
	lighting = lighting,
	rockets = rockets,
	boostTime = 3,
	boostRefill = 6,
	edgeWarning = 200, -- studs before the end of the range Pip speaks up

	list = zoneList,
	open = OPEN,
	byId = zoneById,
	spots = { list = spotList, byId = spotById },
	weights = weights,

	tides = { list = tideList, byId = tideById, times = tideTimes },
	weather = weather,
	shoals = shoalRules,
	gates = { list = gates, bySite = gateBySite },
	station = station,
	residents = residents,
	races = { list = races, rules = raceRules },
	comet = comet,
	whale = whale,
	wormholes = wormholes,
	shards = shards,
	capsulePoints = capsulePoints,
	photos = photos,
	rewards = rewards,
	catching = catching,

	tideAt = tideAt,
	shoalOf = shoalOf,
	shoalsAt = shoalsAt,
	shoalNear = shoalNear,
	withTide = withTide,
	withShoal = withShoal,
	spotLuck = spotLuck,
	toWorld = toWorld,
	toRelative = toRelative,
	zoneAt = zoneAt,
	inRange = inRange,
	rocketFor = rocketFor,
	catchZone = catchZone,
	flightTime = flightTime,
	buoyPosition = buoyPosition,
	raceRings = raceRings,
	raceTimes = raceTimes,
	cometAt = cometAt,
	whaleAt = whaleAt,
	shardFrames = shardFrames,
	along = along,
	lengthOf = lengthOf,
})
