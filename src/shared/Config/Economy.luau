--!strict
-- Everything with a number that is not a species, a place, gear or a treat.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)

local sizeList: { Types.SizeDef } = {
	{ id = "tiny", order = 1, name = "Tiny", chance = 0.10, valueMult = 0.6, scale = 0.7, weight = 0.9 },
	{ id = "normal", order = 2, name = "Normal", chance = 0.70, valueMult = 1, scale = 1, weight = 1 },
	{ id = "big", order = 3, name = "Big", chance = 0.16, valueMult = 1.6, scale = 1.35, weight = 1.1 },
	{ id = "giant", order = 4, name = "Giant", chance = 0.04, valueMult = 3, scale = 1.8, weight = 1.25 },
}

local sizeById: { [string]: Types.SizeDef } = {}
for _, def in sizeList do
	sizeById[def.id] = def
end

-- kind: "catch" any alien, "rare" rare or better, "big" big or giant, "night" at night,
-- "sell" aliens sold, "perfect" perfect catches. minRocket hides quests that are too early.
local questList: { Types.QuestDef } = {
	{ id = "catch_20", kind = "catch", goal = 20, reward = 150, minRocket = 0, textKey = "quest.catch" },
	{ id = "rare_3", kind = "rare", goal = 3, reward = 200, minRocket = 0, textKey = "quest.rare" },
	{ id = "big_4", kind = "big", goal = 4, reward = 150, minRocket = 0, textKey = "quest.big" },
	{ id = "sell_20", kind = "sell", goal = 20, reward = 120, minRocket = 0, textKey = "quest.sell" },
	{ id = "perfect_8", kind = "perfect", goal = 8, reward = 180, minRocket = 0, textKey = "quest.perfect" },
	{ id = "night_8", kind = "night", goal = 8, reward = 180, minRocket = 1, textKey = "quest.night" },
}

local questById: { [string]: Types.QuestDef } = {}
for _, def in questList do
	questById[def.id] = def
end

local gifts: { Types.GiftDef } = {
	{ stardust = 50, treat = "speedy_snack", count = 3 },
	{ stardust = 100, treat = nil, count = 0 },
	{ stardust = 50, treat = "star_candy", count = 3 },
	{ stardust = 150, treat = nil, count = 0 },
	{ stardust = 100, treat = "moon_cake", count = 1 },
}

local spotRewards: { [string]: number } = {
	meadow_flowers = 300,
	meadow_pond = 300,
	meadow_pinwheel = 150,
	meadow_mushroom = 150,
	meadow_crown = 200,
	meadow_grotto = 200,
	-- One page per habitat of the large grounds. Small: the same species also fill the pages above.
	meadow_grass = 50,
	meadow_fields = 50,
	meadow_forest = 50,
	meadow_canopy = 50,
	meadow_lake = 50,
	meadow_brook = 50,
	meadow_scree = 100, -- its legendary only comes at a trace
	meadow_cave = 50,
	dunes_oasis = 200,
	dunes_bowl = 200,
	dunes_thorn = 200,
	dunes_geode = 300,
	dunes_engine = 300,
	dunes_ember = 300,
	dunes_sand = 100,
	dunes_grass = 100,
	dunes_sentinel = 100,
	dunes_scree = 100,
	dunes_canyon = 100,
	dunes_oasis_water = 100,
	dunes_salt = 200, -- its legendary only comes in golden light
	dunes_cave = 100,
	hollow_garden = 300,
	hollow_cave = 300,
	hollow_rim = 300,
	hollow_echo = 400,
	hollow_pale = 600, -- behind bad air
	hollow_shard = 200,
	hollow_fern = 200,
	hollow_shade = 200,
	hollow_scree = 200,
	hollow_pool = 200,
	hollow_grotto = 200,
	lake_holes = 4000,
	lake_ridge = 4000,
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
}

local siteRewards: { [string]: number } = {
	pompom_meadow = 1000,
	pompom_dunes = 2500,
	glimmer_hollow = 6000,
	glimmer_lake = 12000,
	starsea = 8000,
}

return Freeze.deep({
	currencyName = "Stardust",
	startStardust = 0,
	kioskRange = 25, -- studs; selling and buying work only this close to a kiosk

	sizes = { list = sizeList, byId = sizeById },
	shiny = { chance = 1 / 40, valueMult = 3 },
	weatherVariant = { chance = 1 / 8, valueMult = 2 },

	luck = {
		cap = 3, -- +300 %
		buddy = 0.10,
		buddyRange = 40, -- studs
		perCompletedSite = 0.05,
	},

	catch = {
		startProgress = 25,
		target = 100,
		drawTime = 0.3, -- mouse and R2: hold this long before letting go throws, so that a stray click does nothing
		drawMax = 8, -- after this the arm goes down again
		throwTime = 0.6,
		lureFirst = 1, -- seconds; the first catch of all needs one rustle only
		greetTime = 5, -- time to press hold before the alien leaves (treat comes back)
		resultTime = 1.2,
		perfectTolerance = 0.1, -- held seconds while shy that still count as perfect
		perfectBonus = 0.25, -- paid instantly in Stardust
		maxInputs = 200,
		timeTolerance = 0.25, -- how much earlier than expected a finish may reach the server
		fadeAfter = 0.5, -- seconds without beam before a curious alien loses interest
		clean = 3, -- trust points for letting go during the warning
		cleanHeld = 0.25, -- seconds the beam must have been on before, so that tapping does not count
		warmStart = 8, -- perk "warm": trust points on top of startProgress
		armBonus = 0.1, -- perk "arms": faster per lit arm
		maxArms = 3,
		fleeStreakForHelp = 2,
		fleeStreakGrace = 0.08,
		spotSlack = 6, -- studs outside the ring that still count as "at the spot"
		spotHeight = 20, -- allowed height difference to the middle of the zone
		expireMargin = 15, -- extra seconds before the server drops a catch nobody finished
	},

	-- Coming out of the cover: one step with every rustle, one more for a tap at that moment.
	lure = {
		jitter = 0.2, -- a beat is up to this share shorter or longer
		window = 0.7, -- seconds to tap after a rustle
		windowShare = 0.75, -- ... but never longer than this share of the beat
		minBeat = 0.7, -- seconds
		deaf = 0.25, -- seconds at the start in which a tap means nothing: it still belongs to the throw
		spareBeats = 6, -- rustles that wrong taps may waste; after that it comes anyway
		maxTaps = 60,
	},

	-- For every lamp level below Rarities.catch.need.
	lampGap = { fill = 0.88, warning = 0.9, steps = 1 },

	-- An alien from this rarity on that ran off hides in the same ground, and the next throw there brings it again.
	secondChance = {
		fromOrder = 3, -- rare
		seconds = 600,
		tries = { rare = 1, epic = 1, legendary = 2, mythic = 2 },
	},

	quickCatch = {
		speciesCatches = 5,
		rarities = { "common", "uncommon" },
		time = 0.8,
		resultTime = 0.6,
	},

	autoCatch = {
		totalCatches = 25,
		rarities = { "common", "uncommon", "rare" },
		speed = 0.85, -- share of the manual pace; it never taps while luring, which costs time as well
		callWait = 15, -- seconds to wait for the player on epic+ or a new species
	},

	travel = {
		streamTimeout = 6, -- longest wait for the destination to load
		cooldown = 3, -- seconds after a landing
	},

	announceRarities = { "legendary", "mythic" },

	-- Index.Claim keys are "spot:<spotId>" and "site:<siteId>".
	indexRewards = { spots = spotRewards, sites = siteRewards },

	-- Playtime gift every `interval` seconds, cycling through `list`.
	-- Gift and quest Stardust is multiplied by rocketMult[rocket + 1] when claimed.
	gift = { interval = 600, list = gifts },
	quests = { perDay = 3, list = questList, byId = questById },
	rocketMult = { 1, 2, 4, 6 },
	-- The open world (shards, star showers, capsules, residents) grows more slowly, so that catching stays the main
	-- income: at most about a quarter on top, also for players who collect everything (tools/pacing_sim.py).
	worldMult = { 1, 1.5, 2, 3 },

	-- Words that AlienBuilder must understand in Look.extras.
	lookExtras = {
		"antenna",
		"ears",
		"tail",
		"wings",
		"spots",
		"glow",
		"crown",
		"horns",
		"spikes",
		"fin",
		"leaf",
		"scarf",
	},

	-- Targets for tools/pacing_sim.py (seconds of play time).
	pacing = {
		firstCatch = 60,
		firstUpgrade = 300,
		dunes = 900,
		hollowMin = 2700,
		hollowMax = 3600,
		lake = 7200,
		maxGearMin = 36000,
		maxGearMax = 54000,
	},
})
