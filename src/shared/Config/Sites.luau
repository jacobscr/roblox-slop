--!strict
-- Planets, landing sites, catch spots and lighting presets.
-- Spot pools are derived from Aliens.spots, so an alien's location is written down only once.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)
local Aliens = require(script.Parent.Aliens)

local rgb = Color3.fromRGB

local planetList: { Types.PlanetDef } = {
	{
		id = "pompom",
		name = "Pompom",
		blurb = "A soft and sweet candy world.",
		color = rgb(255, 160, 205),
		sites = { "pompom_meadow", "pompom_dunes" },
	},
	{
		id = "glimmer",
		name = "Glimmer",
		blurb = "A crystal world under a starry sky.",
		color = rgb(165, 125, 255),
		sites = { "glimmer_hollow", "glimmer_lake" },
	},
}

local list: { Types.SiteDef } = {
	{
		id = "pompom_meadow",
		planet = "pompom",
		name = "Bubble Meadow",
		rocketTier = 0,
		origin = Vector3.new(0, 0, 0),
		lighting = "pompom_meadow",
		weather = "bubble_rain",
		spots = { "meadow_flowers", "meadow_pond" },
	},
	{
		id = "pompom_dunes",
		planet = "pompom",
		name = "Pink Dunes",
		rocketTier = 1,
		origin = Vector3.new(3000, 0, 0),
		lighting = "pompom_dunes",
		weather = "bubble_rain",
		spots = { "dunes_oasis", "dunes_rocks" },
	},
	{
		id = "glimmer_hollow",
		planet = "glimmer",
		name = "Crystal Hollow",
		rocketTier = 2,
		origin = Vector3.new(0, 0, 3000),
		lighting = "glimmer_hollow",
		weather = "aurora",
		spots = { "hollow_garden", "hollow_cave" },
	},
	{
		id = "glimmer_lake",
		planet = "glimmer",
		name = "Frost Lake",
		rocketTier = 3,
		origin = Vector3.new(3000, 0, 3000),
		lighting = "glimmer_lake",
		weather = "aurora",
		spots = { "lake_holes", "lake_ridge" },
	},
}

local function poolOf(spotId: string): { string }
	local pool: { string } = {}
	for _, alien in Aliens.list do
		if table.find(alien.spots, spotId) then
			table.insert(pool, alien.id)
		end
	end
	return pool
end

local spotList: { Types.SpotDef } = {
	{ id = "meadow_flowers", site = "pompom_meadow", name = "Flower Patch", pool = poolOf("meadow_flowers") },
	{ id = "meadow_pond", site = "pompom_meadow", name = "Bubble Pond", pool = poolOf("meadow_pond") },
	{ id = "dunes_oasis", site = "pompom_dunes", name = "Oasis", pool = poolOf("dunes_oasis") },
	{ id = "dunes_rocks", site = "pompom_dunes", name = "Wind Rocks", pool = poolOf("dunes_rocks") },
	{ id = "hollow_garden", site = "glimmer_hollow", name = "Crystal Garden", pool = poolOf("hollow_garden") },
	{ id = "hollow_cave", site = "glimmer_hollow", name = "Glow Cave", pool = poolOf("hollow_cave") },
	{ id = "lake_holes", site = "glimmer_lake", name = "Ice Holes", pool = poolOf("lake_holes") },
	{ id = "lake_ridge", site = "glimmer_lake", name = "Aurora Ridge", pool = poolOf("lake_ridge") },
}

-- Start values follow the vault recipes quoted in docs/recherche/geraet-inventar.md 4f.
-- Night is shown through colour, not darkness.
local MEADOW_LATITUDE = 40 -- sun over the left shoulder of an arriving player

local lighting: { [string]: Types.SiteLighting } = {
	-- Numbers from docs/welt/pompom_meadow.md, section 3. The horizon colours are painted into the
	-- sky images. haze and glare stay 0, any haze draws a grey bar over them. Low bloom, so gold and petals keep their colour.
	pompom_meadow = {
		day = {
			clockTime = 16.3,
			ambient = rgb(122, 108, 122),
			outdoorAmbient = rgb(168, 150, 160),
			brightness = 2.4,
			exposure = 0,
			atmosphere = { density = 0.3, offset = 0.15, color = rgb(255, 222, 210), decay = rgb(255, 176, 160), glare = 0, haze = 0 },
			bloom = { intensity = 0.35, size = 24, threshold = 1.8 },
			colorCorrection = { brightness = 0.02, contrast = 0.06, saturation = 0.12, tint = rgb(255, 248, 240) },
			stars = 300,
			aurora = 0,
			colorShiftTop = rgb(255, 214, 170),
			colorShiftBottom = rgb(90, 120, 130),
			latitude = MEADOW_LATITUDE,
		},
		night = {
			clockTime = 0,
			ambient = rgb(66, 76, 116),
			outdoorAmbient = rgb(92, 108, 150),
			brightness = 0.8,
			exposure = 0,
			atmosphere = { density = 0.28, offset = 0.1, color = rgb(70, 104, 140), decay = rgb(110, 150, 190), glare = 0, haze = 0 },
			bloom = { intensity = 0.35, size = 18, threshold = 1.7 },
			colorCorrection = { brightness = 0.03, contrast = 0.05, saturation = 0.1, tint = rgb(226, 238, 255) },
			stars = 2500,
			aurora = 0,
			colorShiftTop = rgb(150, 190, 255),
			colorShiftBottom = rgb(40, 50, 90),
			latitude = MEADOW_LATITUDE,
			paintedClockTime = 15,
		},
		event = {
			clockTime = 16.3,
			ambient = rgb(124, 116, 138),
			outdoorAmbient = rgb(164, 158, 184),
			brightness = 2.1,
			exposure = 0,
			atmosphere = { density = 0.32, offset = 0.15, color = rgb(226, 206, 255), decay = rgb(240, 206, 240), glare = 0, haze = 0 },
			bloom = { intensity = 0.4, size = 22, threshold = 1.6 },
			colorCorrection = { brightness = 0.03, contrast = 0.04, saturation = 0.18, tint = rgb(250, 242, 255) },
			stars = 300,
			aurora = 0,
			colorShiftTop = rgb(255, 206, 236),
			colorShiftBottom = rgb(90, 120, 150),
			latitude = MEADOW_LATITUDE,
		},
	},
	-- "Bright cartoon", warm peach
	pompom_dunes = {
		day = {
			clockTime = 15.5,
			ambient = rgb(128, 108, 112),
			outdoorAmbient = rgb(172, 146, 146),
			brightness = 2.6,
			exposure = 0,
			atmosphere = { density = 0.28, offset = 0.15, color = rgb(255, 214, 196), decay = rgb(255, 176, 160), glare = 0.4, haze = 1 },
			bloom = { intensity = 0.5, size = 24, threshold = 1.2 },
			colorCorrection = { brightness = 0.02, contrast = 0.05, saturation = 0.12, tint = rgb(255, 240, 230) },
			stars = 300,
			aurora = 0,
		},
		night = {
			clockTime = 21.5,
			ambient = rgb(78, 68, 112),
			outdoorAmbient = rgb(108, 92, 142),
			brightness = 0.8,
			exposure = 0.15,
			atmosphere = { density = 0.32, offset = 0.1, color = rgb(98, 72, 130), decay = rgb(80, 50, 100), glare = 0, haze = 0.7 },
			bloom = { intensity = 0.8, size = 24, threshold = 0.95 },
			colorCorrection = { brightness = 0.03, contrast = 0.05, saturation = 0.1, tint = rgb(244, 232, 255) },
			stars = 3000,
			aurora = 0,
		},
	},
	-- "Crystal cave"; Glimmer never gets real daylight, its day is only a brighter violet
	glimmer_hollow = {
		day = {
			clockTime = 19.5,
			ambient = rgb(72, 60, 108),
			outdoorAmbient = rgb(88, 76, 128),
			brightness = 0.6,
			exposure = 0.2,
			atmosphere = { density = 0.38, offset = 0.1, color = rgb(112, 90, 166), decay = rgb(78, 56, 130), glare = 0, haze = 1 },
			bloom = { intensity = 0.9, size = 28, threshold = 0.9 },
			colorCorrection = { brightness = 0.03, contrast = 0.08, saturation = 0.15, tint = rgb(244, 238, 255) },
			stars = 3000,
			aurora = 0,
		},
		night = {
			clockTime = 0,
			ambient = rgb(50, 40, 80),
			outdoorAmbient = rgb(60, 50, 90),
			brightness = 0.3,
			exposure = 0.35,
			atmosphere = { density = 0.45, offset = 0.1, color = rgb(90, 70, 140), decay = rgb(60, 44, 110), glare = 0, haze = 1 },
			bloom = { intensity = 1, size = 28, threshold = 0.9 },
			colorCorrection = { brightness = 0.04, contrast = 0.08, saturation = 0.15, tint = rgb(238, 232, 255) },
			stars = 5000,
			aurora = 0.15,
		},
	},
	-- "Frost" at night, with aurora
	glimmer_lake = {
		day = {
			clockTime = 19,
			ambient = rgb(120, 135, 160),
			outdoorAmbient = rgb(160, 175, 200),
			brightness = 2,
			exposure = 0,
			atmosphere = { density = 0.35, offset = 0.1, color = rgb(196, 218, 240), decay = rgb(130, 160, 200), glare = 0.1, haze = 1 },
			bloom = { intensity = 0.5, size = 24, threshold = 1.4 },
			colorCorrection = { brightness = 0, contrast = 0.06, saturation = 0.1, tint = rgb(236, 248, 255) },
			stars = 3000,
			aurora = 0.35,
		},
		night = {
			clockTime = 0,
			ambient = rgb(84, 100, 138),
			outdoorAmbient = rgb(110, 132, 172),
			brightness = 1.2,
			exposure = 0.1,
			atmosphere = { density = 0.35, offset = 0.1, color = rgb(100, 134, 172), decay = rgb(60, 96, 130), glare = 0, haze = 1 },
			bloom = { intensity = 0.7, size = 26, threshold = 1.1 },
			colorCorrection = { brightness = 0.02, contrast = 0.06, saturation = 0.15, tint = rgb(226, 246, 250) },
			stars = 5000,
			aurora = 0.6,
		},
	},
}

local planetById: { [string]: Types.PlanetDef } = {}
for _, def in planetList do
	planetById[def.id] = def
end

local byId: { [string]: Types.SiteDef } = {}
for _, def in list do
	byId[def.id] = def
end

local spotById: { [string]: Types.SpotDef } = {}
for _, def in spotList do
	spotById[def.id] = def
end

return Freeze.deep({
	list = list,
	byId = byId,
	spots = { list = spotList, byId = spotById },
	planets = { list = planetList, byId = planetById },
	lighting = lighting,
	startSite = "pompom_meadow",
	startSpot = "meadow_flowers",
})
