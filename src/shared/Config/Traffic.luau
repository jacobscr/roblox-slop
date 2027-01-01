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
local WATER = -26

local tram: Tram = {
	-- The round through all quarters over RavineBridge and CandyBridge: Plan.TRAM of the world, laid on the ground by tools/tram_way.luau.
	points = {
		v3(111, 3.5, 146), v3(104.8, 2.8, 154), v3(98.6, 2.1, 162), v3(90, 1.3, 168), v3(83, 0.5, 170), v3(74.9, 0.5, 170.9),
		v3(66.1, 0.9, 171.3), v3(57, 2, 171.6), v3(48, 2.9, 172), v3(38.8, 3.4, 172.7), v3(29, 3.9, 173.4), v3(19.3, 3.9, 174),
		v3(10.1, 2.9, 174.6), v3(2, 2.3, 175), v3(-8.8, 2.3, 175.4), v3(-17.6, 2.7, 175.5), v3(-26, 3.5, 175.5), v3(-34.4, 3.8, 175.5),
		v3(-42.4, 4.4, 175.4), v3(-50, 5.2, 175.5), v3(-59.8, 6.2, 176.6), v3(-70, 6.2, 177), v3(-78.4, 5.2, 176.7), v3(-87.8, 4, 175.6),
		v3(-98, 3.6, 172), v3(-105.1, 3.9, 168.1), v3(-113.1, 3.9, 163.1), v3(-121.2, 3.5, 157.3), v3(-128.4, 3.2, 150.9), v3(-134, 3.3, 144),
		v3(-137.6, 3.8, 136.5), v3(-139.6, 4.8, 128.3), v3(-140.8, 5.5, 119.6), v3(-141.8, 5.8, 110.8), v3(-143, 6, 102), v3(-144.8, 6.1, 93.4),
		v3(-146.9, 6.1, 84.7), v3(-148.7, 6.2, 76), v3(-149.8, 6.2, 67.1), v3(-150, 6, 58), v3(-148.9, 6, 50.3), v3(-146.9, 6.2, 42.4),
		v3(-144.3, 6.7, 34.4), v3(-141.7, 7.1, 26.3), v3(-139.4, 7.1, 18.2), v3(-138, 7.1, 10), v3(-137.5, 7.1, 1.8), v3(-137.5, 7.3, -6.4),
		v3(-137.9, 7.9, -14.8), v3(-138.6, 8.8, -23.1), v3(-139.3, 9.3, -31.5), v3(-140, 9.5, -40), v3(-140.6, 9.6, -48.6), v3(-141.3, 9.6, -57.3),
		v3(-142.1, 9.8, -66), v3(-142.9, 10.3, -74.7), v3(-143.9, 11.2, -83.4), v3(-145, 12.6, -92), v3(-146.4, 14.5, -100.4), v3(-148.1, 16.6, -108.8),
		v3(-149.9, 16.7, -117.1), v3(-151.7, 16.9, -125.4), v3(-153.1, 17.3, -133.7), v3(-154, 18.1, -142), v3(-154.7, 19, -150.6), v3(-155.3, 20, -159.4),
		v3(-155.6, 21.2, -168.2), v3(-155.3, 22, -176.8), v3(-154.2, 23.1, -184.8), v3(-152, 24.1, -192), v3(-147.9, 25.1, -199.6), v3(-142.4, 26.3, -206.4),
		v3(-135.8, 27.7, -212.4), v3(-128.3, 29.5, -217.6), v3(-120, 31.6, -222), v3(-112.3, 32.2, -224.8), v3(-103.6, 32.2, -226.9), v3(-94.4, 31.6, -228.4),
		v3(-84.8, 31.1, -229.6), v3(-75.3, 31.2, -230.7), v3(-66, 32.2, -232), v3(-56.9, 32.5, -233.5), v3(-47.8, 32.5, -234.9), v3(-38.6, 32.3, -236.2),
		v3(-29.6, 33.4, -237.5), v3(-20.7, 33.4, -238.7), v3(-12, 32.6, -240), v3(-1.4, 31.5, -242), v3(9.5, 30.8, -244.4), v3(19.9, 30.2, -246.5),
		v3(29, 28.1, -247.6), v3(36, 27, -247), v3(41.9, 26.3, -241.3), v3(43.4, 26.1, -232.2), v3(45, 25.6, -223), v3(47.9, 23.8, -214.6),
		v3(51, 21.8, -206.1), v3(55, 19.7, -198), v3(60.6, 18.2, -190.7), v3(67.3, 17.4, -183.8), v3(74, 17.3, -176), v3(79.2, 17.3, -169),
		v3(84.6, 17, -161.4), v3(89.7, 15.1, -153.6), v3(94, 13.1, -146), v3(98.5, 10.1, -135.8), v3(101.8, 7.8, -125.8), v3(103.8, 6.2, -117.8),
		v3(101.9, 4.9, -107.3), v3(96.8, 4.9, -101.8), v3(91.9, 6, -96.3), v3(91.8, 9.8, -85.3), v3(94.2, 12.8, -78.9), v3(97.6, 16.2, -71.4),
		v3(100.4, 16.2, -65.2), v3(103.8, 14.8, -56.5), v3(103.2, 11.8, -49.9), v3(101.8, 8.9, -42.1), v3(99.6, 6.9, -33.1), v3(98.3, 5.6, -23.5),
		v3(100.3, 4.6, -13.5), v3(103.3, 3.4, -3.8), v3(105.9, 2.6, 4.4), v3(108.3, 1.2, 12.2), v3(110.5, 0.8, 20.5), v3(111.8, 1.5, 29),
		v3(110.9, 2.7, 37.8), v3(109.3, 4.3, 45.9), v3(107.3, 4.5, 57.8), v3(103.8, 4.6, 65.8), v3(99.9, 4.5, 73.7), v3(95, 4.2, 84),
		v3(90.4, 3.5, 91.7), v3(88, 3.2, 101), v3(90.6, 3.2, 108.3), v3(95.4, 4.3, 116.2), v3(100, 4.8, 124), v3(103.7, 4.8, 131.4),
		v3(107.4, 4.2, 138.7),
	},
	stops = {
		{ name = "Pinwheel Stop", district = "fields", at = v3(-8.8, 2.3, 175.4) },
		{ name = "West Bank Stop", district = "village", at = v3(-141.7, 7.1, 26.3) },
		{ name = "Mushroom Stop", district = "hill", at = v3(-142.1, 9.8, -66) },
		{ name = "Forest Stop", district = "forest", at = v3(-94.4, 31.6, -228.4) },
		{ name = "Falls Stop", district = "falls", at = v3(84.6, 17, -161.4) },
		{ name = "Lake Stop", district = "lake", at = v3(108.3, 1.2, 12.2) },
		{ name = "Village Stop", district = "village", at = v3(99.9, 4.5, 73.7) },
	},
	trams = 3, -- evenly spread over the round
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
	berth = v3(-72, 9.6, 49), -- Pad_2, beside the pad of the player's rocket
	yaw = -10,
	height = 120,
	-- down to the village over PadBridge, a round past the kiosk, and back
	way = {
		v3(-72, 9.6, 49), v3(-58, 6.1, 46.5), v3(-51, 4, 48.5), v3(-45, 6, 57), v3(-21, 5, 63), v3(-10, 2.7, 66),
		v3(1, 3.9, 74), v3(5, 3.9, 66), v3(11, 3, 55), v3(18, 2.5, 48), v3(10.5, 3.1, 56.5), v3(3, 3.8, 67),
		v3(-4, 3.5, 71.5), v3(-12, 2.7, 67), v3(-21, 5, 63), v3(-45, 6, 57), v3(-52, 4.3, 46), v3(-60, 7, 48),
	},
	stops = { 3, 7, 10, 13 }, -- above the river, market, kiosk, spawn
	speed = 4.6,
	out = 2,
	-- Guests come from the other sites, so they show what else there is to find.
	groups = { { "sandoo", "pebbo", "sandoo" }, { "prizzle", "glintle" }, { "chillop", "mittsy", "flurrbo" }, { "breezlo", "fungloo" } },
}

local movers: { Mover } = {
	{
		id = "delivery_bot", look = "bot", district = "village", -- East Gate, LoopEast, back past the kiosk
		points = {
			v3(10, 1.1, 33.5), v3(15.5, 0.6, 33), v3(33.5, -2.6, 22.5), v3(51, -2.3, 18.5), v3(70.5, 6.3, 16), v3(90, 3.6, 6),
			v3(99, 3, 2), v3(98.5, 5.8, 18), v3(100.5, 6.6, 32), v3(106.5, 4.3, 47), v3(107, 4.7, 64), v3(96.5, 4.2, 77.5),
			v3(79.5, 2.9, 76.5), v3(65, 1.8, 61), v3(57, 2.6, 61), v3(50, 2.7, 67.5), v3(40, 3.3, 67.5), v3(31, 2.6, 65),
			v3(24, 2.7, 55), v3(18, 2.5, 48), v3(12, 2.6, 48.5), v3(9, 2, 42),
		},
		stops = { 1, 7, 12, 15, 20 }, speed = 7, wait = 4, hover = 0.2, fixed = false, rider = nil, extra = false, color = rgb(120, 226, 240),
	},
	{
		id = "village_balloon", look = "balloon", district = "village",
		points = { v3(-34, 38, 72), v3(20, 42, 96), v3(84, 40, 40), v3(70, 38, -14), v3(-6, 40, -10), v3(-30, 38, 8) },
		stops = {}, speed = 4, wait = 0, hover = 0, fixed = true, rider = "blibbo", extra = false, color = rgb(255, 138, 128),
	},
	{
		id = "fields_cart", look = "cart", district = "fields", -- CrestEast, there and back
		points = {
			v3(22.5, 29.2, 239), v3(31, 36.6, 255), v3(45, 37.4, 264), v3(61.5, 35.1, 265), v3(79, 32.7, 267), v3(100, 33, 268.5),
			v3(121.5, 35.6, 268.5), v3(141.5, 35.1, 266.5), v3(161, 35.6, 260.5), v3(181.5, 37, 256.5), v3(201, 37.6, 250.5), v3(221.5, 35.6, 243.5),
			v3(241, 29, 234), v3(248.5, 26.8, 228), v3(253, 22.6, 210.5), v3(255.5, 17.2, 189.5), v3(242.5, 13.2, 176.5), v3(226, 10.4, 164),
			v3(207.5, 8.9, 158.5), v3(186, 11.5, 160), v3(164.5, 8.8, 164), v3(148, 7.5, 160), v3(128.5, 6, 155), v3(115.5, 3.8, 148.5),
			v3(128.5, 6, 155), v3(148, 7.5, 160), v3(164.5, 8.8, 164), v3(186, 11.5, 160), v3(207.5, 8.9, 158.5), v3(226, 10.4, 164),
			v3(242.5, 13.2, 176.5), v3(255.5, 17.2, 189.5), v3(253, 22.6, 210.5), v3(248.5, 26.8, 228), v3(241, 29, 234), v3(221.5, 35.6, 243.5),
			v3(201, 37.6, 250.5), v3(181.5, 37, 256.5), v3(161, 35.6, 260.5), v3(141.5, 35.1, 266.5), v3(121.5, 35.6, 268.5), v3(100, 33, 268.5),
			v3(79, 32.7, 267), v3(61.5, 35.1, 265), v3(45, 37.4, 264), v3(31, 36.6, 255),
		},
		stops = { 1, 8, 15, 24, 29 }, speed = 6, wait = 5, hover = 0, fixed = false, rider = "tuftle", extra = false, color = rgb(190, 150, 255),
	},
	{
		id = "fields_balloon", look = "balloon", district = "fields",
		points = { v3(-40, 95, 200), v3(-150, 100, 190), v3(-225, 104, 240), v3(-130, 102, 275), v3(-20, 97, 262) },
		stops = {}, speed = 4.5, wait = 0, hover = 0, fixed = true, rider = "blumsy", extra = true, color = rgb(255, 158, 178),
	},
	{
		id = "fields_mail", look = "cart", district = "fields", -- CrestWest, there and back
		points = {
			v3(-80, 49.4, 253), v3(-99.5, 49.5, 256.5), v3(-120, 50.7, 255), v3(-140.5, 49.3, 255.5), v3(-161.5, 46, 257.5), v3(-180, 44.1, 254),
			v3(-200.5, 41.5, 247.5), v3(-217, 36.9, 239), v3(-226, 30.9, 226), v3(-225, 24.3, 206.5), v3(-217.5, 19.1, 189), v3(-200.5, 13.8, 174.5),
			v3(-184, 9.9, 161.5), v3(-165, 6.5, 152.5), v3(-146, 3.2, 147.5), v3(-136.5, 3, 145), v3(-146, 3.2, 147.5), v3(-165, 6.5, 152.5),
			v3(-184, 9.9, 161.5), v3(-200.5, 13.8, 174.5), v3(-217.5, 19.1, 189), v3(-225, 24.3, 206.5), v3(-226, 30.9, 226), v3(-217, 36.9, 239),
			v3(-200.5, 41.5, 247.5), v3(-180, 44.1, 254), v3(-161.5, 46, 257.5), v3(-140.5, 49.3, 255.5), v3(-120, 50.7, 255), v3(-99.5, 49.5, 256.5),
		},
		stops = { 1, 6, 16, 21 }, speed = 6, wait = 5, hover = 0, fixed = false, rider = "blumsy", extra = false, color = rgb(255, 158, 178),
	},
	{
		id = "west_cart", look = "cart", district = "fields", -- WestTrail, there and back
		points = {
			v3(-169.5, 7.2, 155), v3(-185.5, 9.4, 142.5), v3(-197.5, 18, 126), v3(-210, 22.3, 117.5), v3(-231, 25.5, 115.5), v3(-251, 26, 114.5),
			v3(-263, 25.5, 105.5), v3(-274.5, 23.8, 90), v3(-278, 24.1, 87), v3(-274.5, 23.8, 90), v3(-263, 25.5, 105.5), v3(-251, 26, 114.5),
			v3(-231, 25.5, 115.5), v3(-210, 22.3, 117.5), v3(-197.5, 18, 126), v3(-185.5, 9.4, 142.5),
		},
		stops = { 1, 9 }, speed = 5, wait = 5, hover = 0, fixed = false, rider = "blibbo", extra = false, color = rgb(255, 138, 128),
	},
	{
		id = "lake_boat", look = "boat", district = "lake", -- the middle of the crater lake
		points = {
			v3(170, WATER, -22), v3(168, WATER, -2), v3(176, WATER, 8), v3(190, WATER, 8), v3(200, WATER, -8), v3(202, WATER, -28),
			v3(207, WATER, -52), v3(212, WATER, -74), v3(219, WATER, -94), v3(215, WATER, -104), v3(210, WATER, -100), v3(208, WATER, -84),
			v3(204, WATER, -66), v3(190, WATER, -54), v3(182, WATER, -38),
		},
		stops = { 3, 10 }, speed = 5, wait = 6, hover = 0, fixed = true, rider = "wadlo", extra = false, color = rgb(255, 138, 128),
	},
	{
		id = "forest_cart", look = "cart", district = "forest", -- ForestLane, there and back
		points = {
			v3(-124.5, 33, -228), v3(-138, 37.8, -244.5), v3(-159, 38.7, -249), v3(-181, 38.1, -252.5), v3(-202, 37.7, -250.5), v3(-219, 37.2, -243),
			v3(-232, 35.6, -232.5), v3(-233.5, 33.7, -224), v3(-223.5, 28.7, -207), v3(-209.5, 26.2, -191.5), v3(-193, 23, -181), v3(-176.5, 21.1, -178),
			v3(-161.5, 20.8, -171.5), v3(-176.5, 21.1, -178), v3(-193, 23, -181), v3(-209.5, 26.2, -191.5), v3(-223.5, 28.7, -207), v3(-233.5, 33.7, -224),
			v3(-232, 35.6, -232.5), v3(-219, 37.2, -243), v3(-202, 37.7, -250.5), v3(-181, 38.1, -252.5), v3(-159, 38.7, -249), v3(-138, 37.8, -244.5),
		},
		stops = { 1, 7, 13 }, speed = 5.5, wait = 5, hover = 0, fixed = false, rider = "tuftle", extra = false, color = rgb(226, 104, 150),
	},
	{
		id = "tree_porter", look = "bot", district = "forest", -- NorthGate, there and back
		points = {
			v3(15, 11.3, -41), v3(29, 9, -32), v3(37.5, 8.1, -32.5), v3(50, 9.1, -50), v3(55.5, 8.8, -66.5), v3(59.5, 4.5, -87),
			v3(50.5, 1.7, -102), v3(34, 5.3, -114), v3(16.5, 12.3, -127), v3(10.5, 14.9, -143), v3(3.5, 16.7, -160.5), v3(-0.5, 17, -179.5),
			v3(3.5, 16.7, -160.5), v3(10.5, 14.9, -143), v3(16.5, 12.3, -127), v3(34, 5.3, -114), v3(50.5, 1.7, -102), v3(59.5, 4.5, -87),
			v3(55.5, 8.8, -66.5), v3(50, 9.1, -50), v3(37.5, 8.1, -32.5), v3(29, 9, -32),
		},
		stops = { 1, 12 }, speed = 7, wait = 5, hover = 0.2, fixed = false, rider = nil, extra = true, color = rgb(120, 208, 150),
	},
	{
		id = "hill_balloon", look = "balloon", district = "hill", -- around the mushroom mountain, seen from everywhere
		points = {
			v3(-220, 120, 77), v3(-153, 124, 49), v3(-125, 130, -18), v3(-153, 126, -85), v3(-220, 122, -113), v3(-287, 120, -85),
			v3(-315, 125, -18), v3(-287, 128, 49),
		},
		stops = {}, speed = 4.5, wait = 0, hover = 0, fixed = true, rider = "blibbo", extra = false, color = rgb(214, 84, 130),
	},
	{
		id = "hill_porter", look = "bot", district = "hill", -- MushroomFoot and the first turn of MushroomSpiral, there and back
		points = {
			v3(-140.5, 7.2, -0.5), v3(-147.5, 7.8, -13.5), v3(-147.5, 8.6, 1), v3(-156, 13.9, 18.5), v3(-168.5, 13.3, 33), v3(-183.5, 15.1, 43.5),
			v3(-201, 13.8, 49.5), v3(-219, 17.5, 51), v3(-236.5, 22.3, 48), v3(-252, 24.6, 40.5), v3(-261, 27.1, 33), v3(-252, 24.6, 40.5),
			v3(-236.5, 22.3, 48), v3(-219, 17.5, 51), v3(-201, 13.8, 49.5), v3(-183.5, 15.1, 43.5), v3(-168.5, 13.3, 33), v3(-156, 13.9, 18.5),
			v3(-147.5, 8.6, 1), v3(-145, 7.7, -13),
		},
		stops = { 1, 5, 11 }, speed = 7, wait = 5, hover = 0.2, fixed = false, rider = nil, extra = false, color = rgb(255, 138, 128),
	},
	{
		id = "falls_balloon", look = "balloon", district = "falls",
		points = { v3(110, 135, -216), v3(180, 139, -204), v3(256, 137, -196), v3(252, 141, -262), v3(170, 143, -276) },
		stops = {}, speed = 4.5, wait = 0, hover = 0, fixed = true, rider = "lillop", extra = true, color = rgb(120, 226, 240),
	},
	{
		id = "falls_porter", look = "bot", district = "falls", -- FallsClimb, there and back
		points = {
			v3(94, 13.1, -146), v3(108, 15.9, -147), v3(128, 25.4, -139), v3(145, 36.5, -149.5), v3(149, 38.8, -152), v3(152, 48.1, -168.5),
			v3(155, 57.5, -185), v3(157, 66.7, -201.5), v3(157.5, 75.5, -218.5), v3(158, 81.7, -229.5), v3(157.5, 75.5, -218.5), v3(157, 66.7, -201.5),
			v3(155, 57.5, -185), v3(152, 48.1, -168.5), v3(149, 38.8, -152), v3(145, 36.5, -149.5), v3(128, 25.4, -139), v3(108, 15.9, -147),
		},
		stops = { 1, 5, 10 }, speed = 7, wait = 5, hover = 0.2, fixed = false, rider = nil, extra = false, color = rgb(190, 150, 255),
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
