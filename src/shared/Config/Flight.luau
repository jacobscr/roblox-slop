--!strict
-- All numbers of flying: rockets, bounds, landing, the way through the clouds, camera and what the server tolerates.
-- Design: docs/weltraum/TECHNIK-FLUG.md. Distances studs, speeds studs per second, angles radians, times seconds.
-- Speeds, ranges, centre and planets in space have to match Config/SpaceZones (space design); Flight.spec compares them.

local Freeze = require(script.Parent.Parent.Freeze)

local V = Vector3.new

export type RocketNumbers = {
	tier: number, -- level of Gear.byId.rocket; name, price and colour live there
	cruise: number, -- space
	boost: number, -- space, times cruise
	siteCruise: number, -- above a landing site
	siteBoost: number, -- times siteCruise
	accel: number, -- how fast the speed follows, per second
	brake: number,
	turn: number, -- yaw per second
	pitch: number, -- nose up or down per second
	range: number, -- studs from `space.rangeFrom`
}

local rockets: { RocketNumbers } = {
	{ tier = 0, cruise = 90, boost = 1.5, siteCruise = 55, siteBoost = 1.5, accel = 1.7, brake = 2.6, turn = 1.35, pitch = 1.0, range = 1700 },
	{ tier = 1, cruise = 130, boost = 1.55, siteCruise = 60, siteBoost = 1.55, accel = 1.8, brake = 2.8, turn = 1.5, pitch = 1.1, range = 2300 },
	{ tier = 2, cruise = 180, boost = 1.6, siteCruise = 65, siteBoost = 1.6, accel = 1.9, brake = 3.0, turn = 1.65, pitch = 1.2, range = 6200 },
	{ tier = 3, cruise = 240, boost = 1.7, siteCruise = 70, siteBoost = 1.7, accel = 2.0, brake = 3.2, turn = 1.8, pitch = 1.3, range = 7300 },
}

return Freeze.deep({
	rockets = rockets, -- rockets[level + 1]

	tags = { zone = "SpaceZone", gate = "LandingGate", pad = "LandingPad", spot = "SpaceSpot" },
	templates = "StarPalsRockets", -- folder in ServerStorage; models with the attribute Tier (0 to 3)
	folder = "StarPalsFlights", -- folder in Workspace with the flying rockets, named "Rocket_<userId>"
	collisionGroup = "SP_Rocket", -- rockets do not touch each other
	pilotGroup = "SP_Pal", -- characters; rockets do not push them
	prompt = "FlightBoard", -- name of the prompt that the server puts on every pad

	handling = {
		steerEase = 9, -- how fast the stick is followed, per second
		maxPitch = math.rad(62),
		levelRate = 0.55, -- the nose comes back to level by itself, per second
		bank = math.rad(24), -- only for the look
		bankEase = 5,
		deadZone = 0.12,
		coast = 1.1, -- nothing pressed: the ship glides out this fast, per second; `brake` of the rocket counts only while braking
		cursorReach = 0.75, -- mouse this far from the middle (share of half the screen height) = full turn
		boostTime = 3, -- a full boost
		boostRefill = 6, -- from empty to full
		boostRestart = 0.25, -- an empty boost needs this much before it starts again
		bounceDrop = 0.45, -- lost more than this share of the speed in one frame = bumped into something
		bounceMin = 14, -- slower bumps are ignored
		bounceKeep = 0.35, -- speed that comes back
		align = 28, -- Responsiveness of the AlignOrientation
		force = 3000, -- strongest acceleration of the drive; a weak drive would lag and look like a bump
		speedMultMax = 1.2, -- tides may make every rocket this much faster
	},

	space = {
		siteId = "starsea", -- SiteId of the pads of the station
		center = V(1500, 7000, 1500),
		radius = 4500,
		edge = 350, -- the soft band before the edge
		push = 90,
		planets = { V(-700, 7000, -100), V(3600, 7200, 3000) }, -- Pompom, Glimmer (world positions)
		globeRadius = 420,
		globeMargin = 60, -- the ship slides around a planet at this height
		rangeFrom = V(-700, 7000, -100), -- middle of Pompom
		rangeBand = 200,
		openZone = "space_open", -- spot id where no zone and no SpaceSpot is
		gateRadius = 60, -- unless the gate says otherwise (attribute Radius)
		gateExit = 200, -- a ship appears this far in front of the gate ring
		gateRearm = 60, -- and has to be this far outside the ring before the gate works again
		preloadIn = 1300, -- the site starts to load for a ship this close to its gate ...
		preloadOut = 1700, -- ... and is forgotten again behind this
	},

	-- Heights are above the origin of the site, radii around it.
	site = {
		entry = V(0, 900, 0),
		deck = 620, -- cloud deck
		deckClear = 60, -- the ship waits this far above a closed deck; below it by as much the descent ends
		exit = 820, -- higher than this = off to space
		ceiling = 1100, -- server: nobody is higher than this at a site
		floor = -60, -- server: nobody is lower
		soft = 400, -- the dome starts to push back
		hard = 520,
		push = 70,
		focus = V(0, 60, 0), -- streaming is centred here while the ship is above the site
	},

	launch = {
		lift = 42, -- height above the pad where the player takes over
		speed = 34,
		climb = 130, -- "Space" button
		descend = 85, -- from the clouds to the site
	},

	landing = {
		cruiseHeight = 300, -- above the origin: above every landmark
		hover = 34, -- above the pad, then straight down
		sideSpeed = 85,
		downSpeed = 26,
		slowDown = 1.6, -- speed = distance times this, so every way ends softly
		touch = 5, -- so close the server may set the ship down
		reach = 70, -- server: so far sideways a landing is granted
		reachUp = 110,
		offer = 60, -- the Land button shows this far from a pad
		settleSide = 13, -- a slow ship this close above a pad lands by itself
		settleUp = 20,
		settleSpeed = 9,
		stuckAfter = 28, -- then the ship is brought home
		padRadius = 12, -- a pad is taken while somebody sits in a rocket this close to it
		getOutAfter = 0.9,
		boardReach = 24, -- server: distance from the pad for getting in
		sideStep = 9, -- the pal stands this far beside the rocket
		parkTime = 20, -- an empty rocket stays on its pad this long, then it is stored and the pad is free
	},

	-- The way through the clouds. Client: glow, cover, hold until the other side is there, open.
	entry = {
		glow = 0.45, -- the glow grows
		cover = 0.3, -- then the clouds close
		coverCalm = 0.5, -- both together with less motion
		open = 0.55,
		moveAfter = 0.95, -- server: moves the ship so long after the call, behind closed clouds
		streamWait = 3, -- server: waits this long for the site before it moves the ship
		holdMax = 5, -- client: opens the upper clouds after this, the deck below stays closed
		giveUp = 20, -- client: goes home when the site is still missing
		requestTimeout = 14,
		arriveTimeout = 8,
		cooldown = 1.5, -- server: between two transitions
		retry = 4, -- client: a gate that said no asks again after this
	},

	-- A ship without the part a place asks for (Logic/ShipFit). Counts below the cloud deck only.
	strain = {
		hold = { 20, 6 }, -- seconds until the hull gives in: one part short, two or more short
		recover = 6, -- seconds above the clouds from nearly broken to fine
		backstop = 4, -- server: the client has this long to bring the ship home behind its clouds
		attribute = "ShipStrain", -- of the player; there only while the ship is somewhere it is not made for
	},

	catching = {
		maxSpeed = 14, -- slower than this the ship counts as holding still
		maxSpeedServer = 40, -- the server sees the speed late
		ahead = 16, -- the alien appears this far in front of the nose
		below = 1.5,
		grow = 1.7, -- next to a ship an alien of normal size looks lost
		leash = 60, -- more movement during a catch ends it
		brakeWait = 4, -- the Catch button gives up after this
	},

	camera = {
		back = 27,
		up = 8.5,
		tall = { [3] = { up = 4.5, back = 5, look = 1.5 } }, -- ships with something high behind the seat: seen from farther above
		siteBack = 24,
		landBack = 20,
		landUp = 30,
		ahead = 18, -- the camera looks at a point this far in front of the nose
		lead = 0.1, -- seconds of movement that the view runs ahead
		leadMax = 12,
		followTurn = 5.5, -- per second
		followMove = 14,
		calmTurn = 9, -- stiffer: the picture swims less
		fov = 70,
		fovBoost = 80,
		fovEase = 3.5,
		catchBack = 7, -- beside the ship and past its nose: from behind, the hull hides the alien
		catchSide = 17,
		catchFov = 52,
		margin = 1.2, -- distance kept from walls
	},

	-- What the server believes. Flying is worth nothing, so mistakes only put the ship back.
	check = {
		step = 0.2,
		tolerance = 1.35, -- times the top speed
		burst = 3, -- seconds of top speed that may arrive at once after a lag
		slack = 30, -- studs, always allowed
		grace = 2.5, -- after the server moved a ship
		outside = 160, -- studs behind a hard border
		strikes = 4, -- so many corrections within `strikeTime` and the ship is brought home
		strikeTime = 30,
		boardCooldown = 1,
		stationReach = 260, -- on foot at the station; farther means falling
	},

	seatOffset = 1.5, -- root part of the pal above SeatPoint
})
