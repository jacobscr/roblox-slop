--!strict
-- Tiny creatures without a face of their own: butterflies, bubble swarms, fireflies, fish, pollen puffs, ground
-- hoppers and flocks of star sparrows. Client only, no value. Zones are local to the site, y = ground or water.

local Freeze = require(script.Parent.Parent.Freeze)

export type Kind = "butterfly" | "bubbles" | "firefly" | "fish" | "puff" | "hopper"
export type When = "day" | "night" | "always"
export type KindDef = {
	range: number, -- studs from the edge of a zone at which it wakes up
	parts: number,
	when: When,
	colors: { Color3 },
}
export type Zone = { kind: Kind, site: string, district: string, at: Vector3, radius: number, count: number }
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
local WATER = -6

local kinds: { [string]: KindDef } = {
	butterfly = { range = 70, parts = 2, when = "day", colors = { rgb(255, 158, 178), rgb(190, 150, 255), rgb(120, 200, 245), rgb(255, 255, 255) } },
	bubbles = { range = 100, parts = 1, when = "always", colors = { rgb(206, 240, 255) } },
	firefly = { range = 85, parts = 1, when = "night", colors = { rgb(200, 255, 150), rgb(255, 226, 150), rgb(255, 190, 226) } },
	fish = { range = 110, parts = 2, when = "always", colors = { rgb(255, 150, 120), rgb(255, 206, 226), rgb(110, 160, 245) } },
	puff = { range = 60, parts = 1, when = "always", colors = { rgb(255, 240, 246), rgb(255, 214, 230) } },
	hopper = { range = 75, parts = 2, when = "day", colors = { rgb(255, 226, 240), rgb(172, 124, 132), rgb(190, 150, 255) } },
}

-- How crowded each district is; multiplies the counts below.
local density: { [string]: number } = { village = 1, fields = 1, lake = 1, forest = 1, hill = 1, falls = 1 }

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
zone("village", "butterfly", -14, 0, 34, 13, 5)
zone("village", "butterfly", 60, 0, 30, 14, 4)
zone("village", "firefly", 20, 0, 20, 34, 9)
zone("village", "firefly", -50, 0, -10, 28, 7)
zone("village", "puff", 10, 5, -44, 26, 5)
zone("village", "hopper", -6, 0, 108, 18, 5)
zone("village", "hopper", 46, 0, -52, 16, 4)
zone("village", "bubbles", -32, 2, -46, 7, 5)
zone("village", "fish", 62, -0.9, -22, 9, 2)
-- 2 Pinwheel Fields
zone("fields", "butterfly", -72, 0, 152, 24, 6)
zone("fields", "butterfly", 34, 0, 176, 26, 6)
zone("fields", "butterfly", 172, 0, 166, 26, 6)
zone("fields", "butterfly", -80, 1, 240, 24, 6)
zone("fields", "butterfly", -215, 0, 135, 26, 5)
zone("fields", "butterfly", 250, 2, 190, 24, 5)
zone("fields", "hopper", 100, 0, 146, 20, 6)
zone("fields", "hopper", -28, 0, 246, 22, 6)
zone("fields", "hopper", 232, 0, 132, 20, 5)
zone("fields", "hopper", -145, 0, 165, 18, 5)
zone("fields", "hopper", 190, 3, 262, 22, 5)
zone("fields", "firefly", 20, 0, 180, 50, 14)
zone("fields", "firefly", 190, 0, 160, 50, 12)
zone("fields", "firefly", -90, 2, 225, 50, 14)
zone("fields", "firefly", -225, 0, 150, 40, 10)
zone("fields", "firefly", 66, 0, 150, 12, 5)
zone("fields", "bubbles", 110, 0, 205, 24, 6)
zone("fields", "puff", 70, 1, 228, 22, 5)
zone("fields", "puff", 0, 5, 246, 16, 4)
zone("fields", "puff", 136, 0, 184, 14, 4)
zone("fields", "puff", 198, 1, 116, 12, 4)
-- 3 Sugar Lake
zone("lake", "fish", 142, WATER, -10, 14, 4)
zone("lake", "fish", 175, WATER, -72, 18, 4)
zone("lake", "fish", 178, WATER, 74, 18, 4)
zone("lake", "fish", 262, WATER, 10, 18, 3)
zone("lake", "bubbles", 200, WATER, 14, 26, 8)
zone("lake", "bubbles", 262, WATER, -70, 24, 6)
zone("lake", "butterfly", 112, 0, 34, 14, 5)
zone("lake", "butterfly", 215, 0, 108, 26, 6)
zone("lake", "hopper", 116, 0, -42, 14, 4)
zone("lake", "firefly", 116, 0, 10, 40, 12)
zone("lake", "firefly", 215, 0, 108, 36, 9)
zone("lake", "firefly", 222, 3, -25, 20, 7)
-- 4 Pompom Forest
zone("forest", "puff", -76, 14, -205, 28, 6)
zone("forest", "puff", 20, 14, -222, 28, 6)
zone("forest", "puff", -160, 10, -222, 24, 6)
zone("forest", "puff", 0, 8, -160, 22, 5)
zone("forest", "hopper", -120, 10, -190, 20, 6)
zone("forest", "hopper", -196, 6, -206, 18, 5)
zone("forest", "hopper", 28, 0, -118, 18, 5)
zone("forest", "butterfly", -210, 4, -172, 22, 5)
zone("forest", "butterfly", -96, 0, -140, 22, 5)
zone("forest", "firefly", -130, 10, -210, 55, 16)
zone("forest", "firefly", -10, 16, -215, 45, 14)
zone("forest", "firefly", -240, 0, -160, 36, 9)
zone("forest", "puff", -150, 10, -180, 12, 4)
zone("forest", "puff", -114, 11, -222, 16, 4)
-- 5 Mushroom Hill
zone("hill", "puff", -150, 10, 36, 20, 5)
zone("hill", "puff", -214, 34, -22, 20, 6)
zone("hill", "puff", -254, 22, -24, 14, 5)
zone("hill", "puff", -124, 6, -60, 18, 5)
zone("hill", "butterfly", -112, 0, 78, 18, 5)
zone("hill", "butterfly", -200, 16, 34, 24, 5)
zone("hill", "hopper", -108, 0, -30, 14, 4)
zone("hill", "hopper", -266, 6, 4, 14, 4)
zone("hill", "hopper", -270, 0, 74, 16, 4)
zone("hill", "bubbles", -110, 2, -96, 14, 5)
zone("hill", "firefly", -190, 26, -20, 50, 15)
zone("hill", "firefly", -112, 0, 40, 40, 11)
zone("hill", "firefly", -265, 2, -80, 34, 8)
zone("hill", "butterfly", -268, 0, -90, 20, 5)
zone("hill", "puff", -112, 1, 48, 10, 4)
zone("hill", "puff", -206, 23, 28, 12, 4)
zone("hill", "bubbles", -116, 1, 104, 12, 4)
-- 6 Bubble Falls
zone("falls", "bubbles", 205, WATER, -164, 20, 10)
zone("falls", "bubbles", 205, -2, -212, 18, 5)
zone("falls", "fish", 208, WATER, -140, 14, 4)
zone("falls", "fish", 252, WATER, -122, 18, 4)
zone("falls", "butterfly", 100, 30, -246, 26, 6)
zone("falls", "butterfly", 196, 36, -236, 28, 6)
zone("falls", "butterfly", 126, 0, -140, 16, 5)
zone("falls", "puff", 62, 26, -242, 12, 4)
zone("falls", "puff", 112, 34, -246, 10, 4)
zone("falls", "hopper", 62, 24, -242, 16, 5)
zone("falls", "hopper", 246, 36, -248, 20, 5)
zone("falls", "firefly", 140, 0, -142, 34, 10)
zone("falls", "firefly", 200, 36, -244, 50, 14)
zone("falls", "firefly", 205, -2, -212, 20, 7)

local flock: Flock = {
	slot = 40, seconds = 34, speed = 22, birds = 9, birdsLow = 5,
	low = 82, high = 98, -- above the great tree (76)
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
	flocks = { pompom_meadow = flock } :: { [string]: Flock },
})
