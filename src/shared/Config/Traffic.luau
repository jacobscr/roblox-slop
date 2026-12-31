--!strict
-- Everything that travels along fixed ways: the bubble tram, visitor rockets with their guests, the delivery bot,
-- balloons, boats and lantern carts. All of it runs on the server clock, so every client sees the same.
-- Points are local to the site with y = ground (or water). Texts of this system are here as well.

local Freeze = require(script.Parent.Parent.Freeze)
local Route = require(script.Parent.Parent.Logic.Route)

export type TramStop = { name: string, district: string, at: Vector3 }
export type Tram = {
	points: { Vector3 }, stops: { TramStop }, trams: number,
	speed: number, ramp: number, wait: number,
	lane: number, -- studs to the right of the middle of the way
	hover: number, gap: number, -- between two cars
	prompt: string, leave: string,
}
export type Rockets = {
	plan: Route.FlightPlan,
	berth: Vector3, -- where the visitor rocket stands, y = top of the pad
	yaw: number, -- the door looks to -Z
	height: number, -- where it comes from
	way: { Vector3 }, -- closed walk of the guests, starts at the berth
	stops: { number }, -- which points of `way` they stop at
	speed: number,
	out: number, -- seconds between touchdown and the first hop
	groups: { { string } }, -- species of a crew
}
export type Look = "bot" | "balloon" | "boat" | "cart"
export type Mover = {
	id: string, look: Look, district: string,
	points: { Vector3 }, stops: { number }, -- indices of points
	speed: number, wait: number,
	hover: number, -- above the ground
	fixed: boolean, -- true = heights are exact (air, water)
	rider: string?, -- species
	extra: boolean, -- left out on weak devices and with reduced motion
	color: Color3,
}
export type Site = { tram: Tram?, rockets: Rockets?, movers: { Mover } }

local v3 = Vector3.new
local rgb = Color3.fromRGB
local WATER = -6

local tram: Tram = {
	-- CandyLoop of the blueprint, section 3.5
	points = {
		v3(0, 0, 150), v3(-55, 0, 150), v3(-95, 0, 165), v3(-128, 0, 140), v3(-125, 0, 95), v3(-108, 0, 55), v3(-92, 0, 10),
		v3(-99, 0, -10), v3(-102, 0, -45), v3(-112, 0, -95), v3(-118, 0, -128), v3(-104, 10, -180), v3(-100, 10, -190),
		v3(-52, 20, -222), v3(-10, 20, -222), v3(30, 20, -214), v3(84, 0, -162), v3(104, 0, -118), v3(106, 1, -89),
		v3(108, 0, -60), v3(104, 0, 0), v3(106, 0, 55), v3(108, 0, 100), v3(80, 0, 140), v3(40, 0, 152),
	},
	stops = {
		{ name = "Pinwheel Stop", district = "fields", at = v3(-28, 0, 150) },
		{ name = "Village Stop", district = "village", at = v3(-95.5, 0, 0) },
		{ name = "Mushroom Stop", district = "hill", at = v3(-109, 0, -80) },
		{ name = "Forest Stop", district = "forest", at = v3(-31, 20, -222) },
		{ name = "Falls Stop", district = "falls", at = v3(95, 0, -138) },
		{ name = "Lake Stop", district = "lake", at = v3(104.7, 0, -11) },
	},
	trams = 2, -- evenly spread over the round
	speed = 18,
	ramp = 2,
	wait = 6,
	lane = 2.4,
	hover = 0.9,
	gap = 6.4,
	prompt = "Hop on",
	leave = "Hop off",
}

local rockets: Rockets = {
	-- 60 to 150 s between two landings: slot - jitter to slot + jitter.
	plan = { slot = 105, jitter = 45, landing = 7, parked = 26, leaving = 7, seed = 23 },
	berth = v3(-55, 1, 12.6), -- on the pad behind the player's rocket, away from the ramp
	yaw = -10,
	height = 120,
	way = {
		v3(-55, 1, 12.6), v3(-44, 0, 2), v3(-30, 0, -16), v3(-29, 0, -34), v3(-14, 0, -24), v3(3, 0, -8), v3(6, 0, 14),
		v3(4, 0, 38), v3(9, 0, 57), v3(20, 0, 60), v3(6, 0, 66), v3(-14, 0, 64), v3(-29, 0, 66), v3(-42, 0, 64),
		v3(-44, 0, 48), v3(-61, 0.5, 36),
		v3(-66, 0.5, 20),
	},
	stops = { 4, 6, 10, 12 }, -- Bubble Clock, bandstand, kiosk, spawn
	speed = 4.6,
	out = 2,
	-- Guests come from the other sites, so they show what else there is to find.
	groups = { { "sandoo", "pebbo", "sandoo" }, { "prizzle", "glintle" }, { "chillop", "mittsy", "flurrbo" }, { "breezlo", "fungloo" } },
}

local movers: { Mover } = {
	{
		id = "delivery_bot", look = "bot", district = "village",
		points = {
			v3(24, 0, 59), v3(6, 0, 52), v3(10, 0, 30), v3(12, 0, 4), v3(44, 0, 8), v3(72, 0, 4), v3(79, 0, 16), v3(74, 0, 36),
			v3(75, 0, 56), v3(60, 0, 62), v3(36, 0, 63),
		},
		stops = { 1, 4, 7, 10 }, speed = 7, wait = 4, hover = 0.2, fixed = false, rider = nil, extra = false, color = rgb(120, 226, 240),
	},
	{
		id = "village_balloon", look = "balloon", district = "village",
		points = { v3(-60, 26, 60), v3(20, 30, 92), v3(84, 27, 40), v3(70, 24, -20), v3(-6, 28, -14), v3(-78, 25, -4) },
		stops = {}, speed = 4, wait = 0, hover = 0, fixed = true, rider = "blibbo", extra = false, color = rgb(255, 138, 128),
	},
	{
		id = "fields_cart", look = "cart", district = "fields", -- FieldLane
		points = {
			v3(8, 0, 160), v3(20, 0, 188), v3(70, 0, 170), v3(150, 0, 165), v3(215, 0, 160), v3(252, 0, 122), v3(150, 0, 112),
			v3(110, 0, 104), v3(82, 0, 141), v3(40, 0, 153),
		},
		stops = { 2, 5, 7 }, speed = 6, wait = 5, hover = 0, fixed = false, rider = "tuftle", extra = false, color = rgb(190, 150, 255),
	},
	{
		id = "fields_balloon", look = "balloon", district = "fields",
		points = { v3(-40, 24, 200), v3(-150, 30, 190), v3(-225, 34, 240), v3(-130, 32, 275), v3(-20, 26, 262) },
		stops = {}, speed = 4.5, wait = 0, hover = 0, fixed = true, rider = "blumsy", extra = true, color = rgb(255, 158, 178),
	},
	{
		id = "fields_mail", look = "cart", district = "fields", -- SouthLane
		points = {
			v3(-106, 6, 196), v3(-90, 3, 216), v3(-92, 1, 244), v3(-60, 0, 262), v3(25, 8, 240), v3(62, 3, 215), v3(70, 0, 170),
			v3(20, 0, 188), v3(0, 0, 152), v3(-55, 0, 151), v3(-95, 0, 165),
		},
		stops = { 3, 5, 9 }, speed = 6, wait = 5, hover = 0, fixed = false, rider = "blumsy", extra = false, color = rgb(255, 158, 178),
	},
	{
		id = "west_cart", look = "cart", district = "fields", -- WestTrail
		points = { v3(-134, 0, 138), v3(-200, 0, 125), v3(-262, 0, 100), v3(-272, 0, 66), v3(-266, 0, 98), v3(-202, 0, 129) },
		stops = { 1, 4 }, speed = 5, wait = 5, hover = 0, fixed = false, rider = "blibbo", extra = false, color = rgb(255, 138, 128),
	},
	{
		id = "lake_boat", look = "boat", district = "lake",
		points = {
			v3(180, WATER, -2), v3(190, WATER, 16), v3(224, WATER, 24), v3(258, WATER, 8), v3(272, WATER, -26), v3(256, WATER, -62),
			v3(214, WATER, -66), v3(214, WATER, -112), v3(190, WATER, -116), v3(166, WATER, -100), v3(152, WATER, -72), v3(132, WATER, -36), v3(150, WATER, 14),
		},
		stops = { 4, 8 }, speed = 5, wait = 6, hover = 0, fixed = true, rider = "wadlo", extra = false, color = rgb(255, 138, 128),
	},
	{
		id = "forest_cart", look = "cart", district = "forest", -- ForestLane
		points = { v3(-104, 10, -182), v3(-190, 10, -180), v3(-195, 10, -232), v3(-130, 10, -248), v3(-100, 10, -192) },
		stops = { 2, 4 }, speed = 5.5, wait = 5, hover = 0, fixed = false, rider = "tuftle", extra = false, color = rgb(226, 104, 150),
	},
	{
		id = "tree_porter", look = "bot", district = "forest", -- TreeRound
		points = { v3(-8, 18, -204), v3(12, 0, -132), v3(46, 0, -92), v3(44, 0, -62), v3(47, 0, -92), v3(14, 0, -133) },
		stops = { 1, 4 }, speed = 7, wait = 5, hover = 0.2, fixed = false, rider = nil, extra = true, color = rgb(120, 208, 150),
	},
	{
		id = "hill_balloon", look = "balloon", district = "hill", -- around Big Cap, seen from everywhere
		points = { v3(-206, 72, -92), v3(-160, 66, -60), v3(-150, 62, -6), v3(-196, 66, 34), v3(-250, 70, 8), v3(-256, 74, -56) },
		stops = {}, speed = 4.5, wait = 0, hover = 0, fixed = true, rider = "blibbo", extra = false, color = rgb(214, 84, 130),
	},
	{
		id = "hill_porter", look = "bot", district = "hill", -- MushroomClimb, up to the second step and back
		points = {
			v3(-96, 0, 10), v3(-134, 10, 10), v3(-150, 10, 30), v3(-160, 10, 50), v3(-223, 22, 18), v3(-258, 22, -4), v3(-257, 22, -30),
			v3(-261, 22, -4), v3(-225, 22, 21), v3(-162, 10, 53), v3(-153, 10, 30), v3(-134, 10, 13),
		},
		stops = { 1, 4, 7 }, speed = 7, wait = 5, hover = 0.2, fixed = false, rider = nil, extra = false, color = rgb(255, 138, 128),
	},
	{
		id = "falls_balloon", look = "balloon", district = "falls",
		points = { v3(110, 56, -216), v3(180, 60, -204), v3(256, 58, -196), v3(252, 62, -262), v3(170, 64, -276) },
		stops = {}, speed = 4.5, wait = 0, hover = 0, fixed = true, rider = "lillop", extra = true, color = rgb(120, 226, 240),
	},
	{
		id = "falls_porter", look = "bot", district = "falls", -- FallsClimb
		points = { v3(0, 20, -224), v3(30, 20, -238), v3(130, 36, -246), v3(170, 36, -232), v3(130, 36, -249), v3(30, 20, -241) },
		stops = { 1, 4 }, speed = 7, wait = 5, hover = 0.2, fixed = false, rider = nil, extra = false, color = rgb(190, 150, 255),
	},
}

return Freeze.deep({
	numbers = {
		tramRange = 220, -- farther away a tram is not drawn
		moverRange = 170,
		balloonRange = 300,
		rocketRange = 320,
		guestRange = 150,
		boardRange = 13,
		bellRange = 60,
		seats = 4, -- places for players per tram
		tutorialDone = 6, -- no "Hop on" before Pip is finished, 6 = Guide step "done"
	},
	sites = { pompom_meadow = { tram = tram, rockets = rockets, movers = movers } } :: { [string]: Site },
})
