--!strict
-- Everything with a number for the open-world events: sightings, meteor showers and hidden spots.
-- Times are seconds, distances studs, chances fractions. Pure looks (colours, widths) stay in the controllers.

local Freeze = require(script.Parent.Parent.Freeze)

-- Relative weight of each tier when a sighting starts. A tier that is not listed never shows up: mythics
-- stay at their own spot and condition (docs/KONZEPT.md, sections 4 and 12).
local tierWeights: { [string]: number } = {
	rare = 65,
	epic = 27,
	legendary = 8,
}

-- Chance that the alien you see is the alien you get, by its tier. Logic/Sighting.boost has the rule.
local featuredChance: { [string]: number } = {
	rare = 0.9,
	epic = 0.7,
	legendary = 0.5,
}

-- Stardust for finding a hidden spot, once per player and spot: half of the book reward of a normal spot.
local discoveryRewards: { [string]: number } = {
	pompom_meadow = 150,
	pompom_dunes = 400,
	glimmer_hollow = 1000,
	glimmer_lake = 2000,
	starsea = 1000, -- the Lost Moon
}

return Freeze.deep({
	sighting = {
		zoneTag = "SightingZone",
		spotSuffix = "_sighting", -- reserved spot id: <siteId>_sighting
		firstMin = 60, -- until the first one on a site, only while somebody is there
		firstMax = 120,
		intervalMin = 150, -- from the end of one to the start of the next: a new one every 4 to 5.5 minutes
		intervalMax = 240,
		duration = 90,
		closeGrace = 60, -- a catch that is still open at the end may be finished within this time
		radius = 14,
		centerHeight = 6, -- of the zone part above the ground, like every catch spot (docs/welt/README.md, 6.5)
		zoneHeight = 16,
		tierWeights = tierWeights,
		featuredChance = featuredChance,
	},

	meteor = {
		zoneTag = "MeteorZone",
		period = 900, -- per site; the sites are spread evenly over the period
		warning = 20, -- announced this long before the first one lands
		duration = 25, -- first to last impact
		impacts = 12,
		shardsMin = 3, -- per impact
		shardsMax = 5,
		minGap = 9, -- between two impacts
		tries = 10, -- places tried per impact before it is left out
		minNormalY = 0.75, -- flatter ground only

		-- Without a ShardService the impact itself is the reward: touch the glow.
		glowTime = 40,
		touchRange = 7,
		touchHeight = 8,
		dustPerShard = 2, -- times Economy.worldMult
		-- With a ShardService the glow is only decoration.
		decorGlowTime = 8,
	},

	hidden = {
		attribute = "Hidden",
		markTag = "HiddenMark",
		luck = 0.25,
		rewards = discoveryRewards,
		pollEvery = 1,
		height = 10, -- allowed height difference; smaller than for catching, so nobody finds a cave from its roof
	},

	-- Budgets of the client visuals. Reduced motion halves the particles and removes the flights.
	look = {
		nearDistance = 200, -- alien and ring of a sighting are built within this distance of the camera
		streaks = 4, -- meteors in the air at the same time
		streakTime = 1.1,
		impactParticles = 10,
		impactDistance = 220, -- farther away an impact shows its glow only
		cameraGap = 14, -- a streak never passes the camera closer than this
	},
})
