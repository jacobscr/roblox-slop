--!strict
-- What can kill a player: water over the head, lava, storms and places with a deadly climate.
-- Storms and climates never touch the start site. Storms follow the global clock (stormAt), so every server and every
-- client sees the same one without a message. How the meters fill is in Logic/HazardRules, who applies it is
-- Services/HazardService. What the world builder has to place: docs/integration/gefahren.md.

local Conditions = require(script.Parent.Conditions)
local Sites = require(script.Parent.Sites)
local Freeze = require(script.Parent.Parent.Freeze)

local rgb = Color3.fromRGB

-- seconds = time in the open until the meter is full, without a suit. lethal = seconds from a full meter to death.
export type Threat = { id: string, name: string, seconds: number, lethal: number, roof: boolean, color: Color3 }
export type StormDef = Threat & {
	site: string,
	offset: number, -- seconds after the start of every weather slot
	duration: number,
	air: { density: number, blend: number, dim: number }, -- how the light changes, see LightingController
	wind: Vector3, -- direction the grains fly, its length is their speed
	grain: { size: number, rate: number, stretch: number },
}
export type Climate = Threat & { dayOnly: boolean }
export type StormState = { def: StormDef, phase: "calm" | "warning" | "active", left: number, nextIn: number }

-- The bubble rain and the aurora take the first weatherDuration seconds of a slot. Storms come later in the slot, so good
-- and bad weather never meet.
local stormList: { StormDef } = {
	{
		id = "sandstorm",
		site = "pompom_dunes",
		name = "Sandstorm",
		seconds = 45,
		lethal = 15,
		roof = true,
		color = rgb(214, 146, 104),
		offset = 300,
		duration = 75,
		air = { density = 0.58, blend = 0.7, dim = 0.7 },
		wind = Vector3.new(70, -4, 8), -- from the west, like everything on Pink Dunes
		grain = { size = 0.35, rate = 260, stretch = 3 },
	},
	{
		id = "static_storm",
		site = "glimmer_hollow",
		name = "Static Storm",
		seconds = 30,
		lethal = 12,
		roof = true,
		color = rgb(176, 138, 255),
		offset = 360,
		duration = 80,
		air = { density = 0.55, blend = 0.55, dim = 0.75 },
		wind = Vector3.new(18, -34, 12),
		grain = { size = 0.3, rate = 160, stretch = 2 },
	},
	{
		id = "blizzard",
		site = "glimmer_lake",
		name = "Blizzard",
		seconds = 22,
		lethal = 10,
		roof = true,
		color = rgb(222, 236, 250),
		offset = 240,
		duration = 90,
		air = { density = 0.66, blend = 0.75, dim = 0.75 },
		wind = Vector3.new(-46, -16, 20),
		grain = { size = 0.45, rate = 300, stretch = 1 },
	},
}

-- For parts with the tag below: always on, so a place behind them needs speed, a shelter on the way, or a suit.
-- At walking speed (16 studs per second) 10 + 4 seconds are 224 studs, see HazardRules.reach. The part may set its own
-- `Seconds`.
local climateList: { Climate } = {
	{ id = "heat", name = "Scorching Heat", seconds = 12, lethal = 4, roof = true, dayOnly = true, color = rgb(255, 150, 92) },
	{ id = "cold", name = "Bitter Cold", seconds = 10, lethal = 4, roof = false, dayOnly = false, color = rgb(160, 214, 255) },
	{ id = "gas", name = "Bad Air", seconds = 6, lethal = 3, roof = false, dayOnly = false, color = rgb(176, 210, 96) },
}

local stormBySite: { [string]: StormDef } = {}
local byId: { [string]: Threat } = {}
for _, def in stormList do
	stormBySite[def.site] = def
	byId[def.id] = def
end
local climateById: { [string]: Climate } = {}
for _, def in climateList do
	climateById[def.id] = def
	byId[def.id] = def
end

local WARN = 30 -- seconds before a storm

-- Weather may only kill on sites that need a better rocket than the first one.
local function isDeadly(siteId: string): boolean
	local site = Sites.byId[siteId]
	return site ~= nil and site.rocketTier > 0
end

-- The storm of a site at a server time; nil where there is none.
local function stormAt(siteId: string, now: number): StormState?
	local def = stormBySite[siteId]
	if def == nil or not isDeadly(siteId) then
		return nil
	end
	local inside = (now - def.offset) % Conditions.weatherInterval -- since the last start
	local nextIn = Conditions.weatherInterval - inside
	if inside < def.duration then
		return { def = def, phase = "active", left = def.duration - inside, nextIn = nextIn }
	end
	return { def = def, phase = if nextIn <= WARN then "warning" else "calm", left = 0, nextIn = nextIn }
end

return Freeze.deep({
	warn = WARN,
	storms = { list = stormList, bySite = stormBySite },
	climates = { list = climateList, byId = climateById },
	byId = byId, -- storms and climates
	isDeadly = isDeadly,
	stormAt = stormAt,

	water = {
		air = 20, -- seconds with the head under water
		lethal = 6,
		recover = 3, -- seconds from empty to full
		depth = 1.2, -- studs of water over the middle of the head; less is swimming at the surface
	},
	lava = { lethal = 1.2, material = Enum.Material.CrackedLava }, -- also as terrain
	recover = 8, -- seconds in a shelter from a full meter to none
	roofHeight = 60, -- studs; a roof higher up keeps nothing away
	spawnSafe = 45, -- studs around the spawn of a site: nobody lands in a storm and dies
	graceAfterSpawn = 8, -- seconds
	tick = 0.2,

	tags = {
		lava = "HazardLava", -- BasePart, its volume burns
		climate = "HazardClimate", -- BasePart, attributes Kind (climate id) and Seconds (optional)
		shelter = "HazardShelter", -- BasePart, nothing but water and lava hurts inside
	},
	-- Player attributes, written by the server only. nil = everything is fine.
	attributes = {
		air = "HazardAir", -- 0..1, what is left
		exposure = "HazardExposure", -- 0..1, 1 = health goes down
		danger = "HazardDanger", -- "water", "lava", the id of a storm or climate, or "shelter" (one rages outside)
		diedOf = "HazardDiedOf", -- cause of the last death, until the respawn
	},
})
