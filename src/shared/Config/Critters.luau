--!strict
-- Tiny creatures without a face of their own: butterflies, bubble swarms, fireflies, fish, pollen puffs, ground
-- hoppers and flocks of star sparrows. Client only, no value. Zones are local to the site, y = ground or water.

local Freeze = require(script.Parent.Parent.Freeze)

export type Kind = "butterfly" | "bubbles" | "firefly" | "fish" | "puff" | "hopper" | "dragonfly" | "bat"
export type When = "day" | "night" | "always"
export type KindDef = {
	range: number, -- studs from the edge of a zone at which it wakes up
	parts: number,
	when: When,
	colors: { Color3 },
}
export type Zone = { kind: Kind, site: string, district: string, at: Vector3, radius: number, count: number, colors: { Color3 }? }
-- Flocks fly straight over the site on a timetable: one passage per slot, at the same moment for everybody.
export type Flock = {
	slot: number, seconds: number, speed: number, birds: number, birdsLow: number,
	low: number, high: number, -- height over the site
	aims: { Vector3 }, -- every passage crosses one of these
	seed: number, color: Color3, tip: Color3,
}

local rgb = Color3.fromRGB
local v3 = Vector3.new
local MEADOW = "pompom_meadow"
local WATER = -26

local kinds: { [string]: KindDef } = {
	butterfly = { range = 70, parts = 2, when = "day", colors = { rgb(255, 158, 178), rgb(190, 150, 255), rgb(120, 200, 245), rgb(255, 255, 255) } },
	bubbles = { range = 100, parts = 1, when = "always", colors = { rgb(206, 240, 255) } },
	firefly = { range = 85, parts = 1, when = "night", colors = { rgb(200, 255, 150), rgb(255, 226, 150), rgb(255, 190, 226) } },
	fish = { range = 110, parts = 2, when = "always", colors = { rgb(255, 150, 120), rgb(255, 206, 226), rgb(110, 160, 245) } },
	puff = { range = 60, parts = 1, when = "always", colors = { rgb(255, 240, 246), rgb(255, 214, 230) } },
	hopper = { range = 75, parts = 2, when = "day", colors = { rgb(255, 226, 240), rgb(172, 124, 132), rgb(190, 150, 255) } },
	dragonfly = { range = 65, parts = 2, when = "day", colors = { rgb(52, 138, 140), rgb(196, 96, 52), rgb(74, 92, 150) } },
	bat = { range = 120, parts = 2, when = "night", colors = { rgb(58, 46, 60), rgb(74, 56, 62) } },
}

-- How crowded each district is; multiplies the counts below.
local density: { [string]: number } = { village = 1, fields = 1, lake = 1, forest = 1, hill = 1, falls = 1, dunes = 1 }

local zones: { Zone } = {}
-- The swarms of the world (SwarmZone, ScenicController) already bring these; twice the same would only cost time.
local ELSEWHERE: { [string]: boolean } = { butterfly = true, firefly = true, fish = true }
local function zone(district: string, kind: Kind, x: number, y: number, z: number, radius: number, count: number)
	if ELSEWHERE[kind] then
		return
	end
	table.insert(zones, { kind = kind, site = MEADOW, district = district, at = v3(x, y, z), radius = radius, count = count })
end

-- 1 Pip Village
zone("village", "butterfly", -8, 0, 34, 13, 5)
zone("village", "butterfly", 60, 6.1, 30, 14, 4)
zone("village", "firefly", 22, -0.6, 20, 34, 9)
zone("village", "firefly", -50, 9, -10, 28, 7)
zone("village", "puff", -4, 9.5, -40, 26, 5)
zone("village", "hopper", 26, 6, 104, 18, 5)
zone("village", "hopper", 46, 9.5, -58, 16, 4)
zone("village", "bubbles", -30, 9.8, -50, 7, 5)
zone("village", "fish", 58, -1.5, -16, 9, 2)
-- 2 Windward Terraces
zone("fields", "butterfly", -76, 1.9, 170, 24, 6)
zone("fields", "butterfly", 34, 15, 190, 26, 6)
zone("fields", "butterfly", 174, 18.4, 172, 26, 6)
zone("fields", "butterfly", -80, 48.7, 244, 24, 6)
zone("fields", "butterfly", -213, 20, 127, 26, 5)
zone("fields", "butterfly", 254, 15.9, 184, 24, 5)
zone("fields", "hopper", 108, 2.9, 156, 20, 6)
zone("fields", "hopper", -36, 43.6, 248, 22, 6)
zone("fields", "hopper", 232, 15.9, 140, 20, 5)
zone("fields", "hopper", -145, -3.3, 165, 18, 5)
zone("fields", "hopper", 190, 37.6, 262, 22, 5)
zone("fields", "firefly", 28, 15.3, 190, 50, 14)
zone("fields", "firefly", 190, 11.1, 160, 50, 12)
zone("fields", "firefly", -90, 36.4, 225, 50, 14)
zone("fields", "firefly", -225, 2.3, 150, 40, 10)
zone("fields", "firefly", 70, 0.7, 176, 12, 5)
zone("fields", "bubbles", 110, -0.8, 208, 24, 6)
zone("fields", "puff", 62, 34, 246, 22, 5)
zone("fields", "puff", -2, 29.5, 240, 16, 4)
zone("fields", "puff", 128, -4, 188, 14, 4)
zone("fields", "puff", 198, 32.1, 116, 12, 4)
-- 3 Crater Lake
zone("lake", "fish", 142, WATER, -10, 14, 4)
zone("lake", "fish", 176, WATER, -72, 18, 4)
zone("lake", "fish", 212, WATER, 46, 18, 4)
zone("lake", "fish", 238, WATER, 46, 18, 3)
zone("lake", "bubbles", 196, WATER, 14, 26, 8)
zone("lake", "bubbles", 240, WATER, -64, 24, 6)
zone("lake", "butterfly", 112, 1.5, 34, 14, 5)
zone("lake", "butterfly", 213, 35.5, 110, 26, 6)
zone("lake", "hopper", 108, 6, -26, 14, 4)
zone("lake", "firefly", 100, 4, 14, 40, 12)
zone("lake", "firefly", 215, 35.7, 110, 36, 9)
zone("lake", "firefly", 246, -24.8, -14, 20, 7)
-- 4 The Greatwood
zone("forest", "puff", -62, 29.5, -226, 16, 6)
zone("forest", "puff", 22, 28.6, -240, 16, 6)
zone("forest", "puff", -146, 25.3, -204, 24, 6)
zone("forest", "puff", 0, 16.7, -160, 22, 5)
zone("forest", "hopper", -124, 18.3, -192, 20, 6)
zone("forest", "hopper", -204, 26.4, -208, 18, 5)
zone("forest", "hopper", 26, 8.6, -116, 18, 5)
zone("forest", "butterfly", -212, 24.3, -162, 22, 5)
zone("forest", "butterfly", -76, 15, -142, 22, 5)
zone("forest", "firefly", -132, 28.4, -214, 55, 16)
zone("forest", "firefly", -10, 31.5, -235, 45, 14)
zone("forest", "firefly", -234, 18.4, -160, 36, 9)
zone("forest", "puff", -150, 22.5, -180, 12, 4)
zone("forest", "puff", -114, 31.7, -222, 16, 4)
-- 5 Spore Mountain
zone("hill", "puff", -150, 7.6, 36, 20, 5)
zone("hill", "puff", -198, 68.4, 4, 20, 6)
zone("hill", "puff", -236, 91.9, -20, 14, 5)
zone("hill", "puff", -142, 9.6, -52, 18, 5)
zone("hill", "butterfly", -158, 4.1, 82, 18, 5)
zone("hill", "butterfly", -190, 13.1, 50, 24, 5)
zone("hill", "hopper", -142, 8.7, -22, 14, 4)
zone("hill", "hopper", -246, 81.7, 0, 14, 4)
zone("hill", "hopper", -266, 4.8, 72, 16, 4)
zone("hill", "bubbles", -142, 9.7, -58, 14, 5)
zone("hill", "firefly", -198, 66.6, -2, 50, 15)
zone("hill", "firefly", -156, 7.8, 42, 40, 11)
zone("hill", "firefly", -269, 6.5, -84, 34, 8)
zone("hill", "butterfly", -268, 4.7, -90, 20, 5)
zone("hill", "puff", -148, 5.9, 52, 10, 4)
zone("hill", "puff", -206, 69.1, 20, 12, 4)
zone("hill", "bubbles", -150, 6.1, 98, 12, 4)
-- 6 Springhead Falls
zone("falls", "bubbles", 205, WATER, -133, 20, 10)
zone("falls", "bubbles", 205, -25, -212, 14, 5)
zone("falls", "fish", 206, WATER, -108, 14, 4)
zone("falls", "fish", 200, WATER, -126, 18, 4)
zone("falls", "butterfly", 96, 4.2, -248, 26, 6)
zone("falls", "butterfly", 192, 92.8, -234, 28, 6)
zone("falls", "butterfly", 120, 9.3, -166, 16, 5)
zone("falls", "puff", 54, 36.3, -254, 12, 4)
zone("falls", "puff", 96, 4.2, -248, 10, 4)
zone("falls", "hopper", 54, 37.1, -258, 16, 5)
zone("falls", "hopper", 246, 91.8, -248, 20, 5)
zone("falls", "firefly", 108, 14.8, -172, 34, 10)
zone("falls", "firefly", 192, 91.7, -244, 50, 14)
zone("falls", "firefly", 205, -25, -212, 14, 7)

-- Pink Dunes: quiet by day, more at dusk. Beetles hop on the sand at the foot of the dunes, dragonflies stand over the water of
-- the oasis and the falls, bats leave the caves at night. Heights: the ground is looked up, dragonflies and bats need it too.
local BEETLES = { rgb(88, 52, 44), rgb(150, 82, 46), rgb(54, 50, 66) }
local function dune(kind: Kind, x: number, y: number, z: number, radius: number, count: number, colors: { Color3 }?)
	table.insert(zones, { kind = kind, site = "pompom_dunes", district = "dunes", at = v3(x, y, z), radius = radius, count = count, colors = colors })
end
dune("hopper", -56, 8, -18, 14, 5, BEETLES) -- where the long run ends
dune("hopper", -6, 9, -78, 14, 5, BEETLES)
dune("hopper", -96, 7, 86, 12, 4, BEETLES)
dune("hopper", 40, -25, 148, 12, 4, BEETLES)
dune("hopper", -104, 26, -36, 12, 4, BEETLES)
dune("dragonfly", 4, -1, 14, 14, 5)
dune("dragonfly", 22, -1, 30, 10, 3)
dune("dragonfly", 117, 1, -152, 7, 3)
dune("firefly", 2, 0, 18, 26, 8)
dune("firefly", -150, 14, 90, 30, 8)
dune("bat", -40, 20, -122, 8, 5)
dune("bat", 128, 0, -101, 6, 4)
dune("bat", 150, -12, 40, 8, 4)

local duneFlock: Flock = {
	slot = 55, seconds = 34, speed = 20, birds = 7, birdsLow = 4,
	low = 128, high = 146, -- over the crest and its kites
	aims = { v3(0, 0, 40), v3(100, 0, -60), v3(-60, 0, 80), v3(90, 0, 130), v3(-140, 0, 60) },
	seed = 23,
	color = rgb(226, 190, 160),
	tip = rgb(92, 60, 64),
}

local flock: Flock = {
	slot = 40, seconds = 34, speed = 22, birds = 9, birdsLow = 5,
	low = 138, high = 150, -- above the great tree (its crown ends near 130)
	aims = { v3(-60, 0, 60), v3(60, 0, 190), v3(200, 0, 20), v3(-120, 0, -200), v3(-200, 0, 90), v3(200, 0, -190) },
	seed = 71,
	color = rgb(255, 240, 222),
	tip = rgb(190, 150, 255),
}

return Freeze.deep({
	numbers = {
		maxActive = 90, -- creatures at the same time, all kinds together; sparrows are extra
		maxActiveLow = 40, -- weak devices and reduced motion; zones then have half as many as well
		sleepMargin = 25, -- studs farther than `range` before a zone goes back to sleep
		shy = 9, -- studs; hoppers, butterflies and puffs get out of the way
		flockRange = 420,
	},
	kinds = kinds,
	density = density,
	zones = zones,
	flocks = { pompom_meadow = flock, pompom_dunes = duneFlock } :: { [string]: Flock },
})
