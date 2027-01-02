--!strict
-- Planets, landing sites, catch spots and lighting presets.
-- Spot pools are derived from Aliens.spots and Aliens.habitats, so an alien's location is written down only once.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)
local Aliens = require(script.Parent.Aliens)
local Grounds = require(script.Parent.Grounds)
local SpaceZones = require(script.Parent.SpaceZones)
local WorldEvents = require(script.Parent.WorldEvents)

local rgb = Color3.fromRGB

local planetList: { Types.PlanetDef } = {
	{
		id = "pompom",
		name = "Pompom",
		blurb = "A green highland of cliffs, waterfalls and giant fungi.",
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
		spots = { "meadow_flowers", "meadow_pond", "meadow_pinwheel", "meadow_mushroom", "meadow_crown", "meadow_grotto" },
	},
	{
		id = "pompom_dunes",
		planet = "pompom",
		name = "Pink Dunes",
		rocketTier = 1,
		ship = { danger = "Scorching heat", part = "Heat Shield" },
		origin = Vector3.new(3000, 0, 0),
		lighting = "pompom_dunes",
		weather = "bubble_rain",
		spots = { "dunes_oasis", "dunes_bowl", "dunes_thorn", "dunes_geode", "dunes_engine", "dunes_ember" },
	},
	{
		id = "glimmer_hollow",
		planet = "glimmer",
		name = "Crystal Hollow",
		rocketTier = 2,
		ship = { danger = "Sharp crystal dust", part = "Hull Plating" },
		open = false, -- delete this line as soon as the place is built
		origin = Vector3.new(0, 0, 3000),
		lighting = "glimmer_hollow",
		weather = "aurora",
		spots = { "hollow_garden", "hollow_cave", "hollow_rim", "hollow_echo", "hollow_pale" },
	},
	{
		id = "glimmer_lake",
		planet = "glimmer",
		name = "Frost Lake",
		rocketTier = 3,
		ship = { danger = "Deep frost", part = "Engine Heater" },
		open = false, -- delete this line as soon as the place is built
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

-- Bubble Meadow: every species has a home, there its share of the tier's base weight is highest
-- (docs/welt/pompom_meadow_gross.md, chapter 4). Pink Dunes: docs/welt/pompom_dunes_fassung4.md, section 5. The other sites
-- split each tier evenly.
local SPOT_WEIGHTS: { [string]: { [string]: number } } = {
	meadow_flowers = {
		tuftle = 0.25,
		blibbo = 0.75,
		blumsy = 1,
		hummbo = 0.75,
		noctulip = 0.75,
		solmellow = 1,
	},
	meadow_pond = {
		blibbo = 0.25,
		wadlo = 0.75,
		lillop = 1,
		glubbin = 0.75,
		pearlo = 0.75,
		solmellow = 1,
	},
	meadow_pinwheel = {
		tuftle = 0.75,
		blibbo = 0.25,
		blumsy = 0.75,
		hummbo = 1.25,
		noctulip = 0.75,
		solmellow = 1,
	},
	meadow_mushroom = {
		tuftle = 0.5,
		blibbo = 0.5,
		blumsy = 0.5,
		lillop = 0.5,
		hummbo = 0.5,
		glubbin = 0.5,
		noctulip = 1.25,
		solmellow = 1,
	},
	meadow_crown = {
		tuftle = 0.5,
		blibbo = 0.5,
		blumsy = 0.75,
		hummbo = 0.75,
		noctulip = 0.5,
		pearlo = 0.5,
		solmellow = 1.5,
	},
	meadow_grotto = {
		blibbo = 0.5,
		wadlo = 0.5,
		lillop = 0.75,
		glubbin = 1.25,
		pearlo = 1.25,
		solmellow = 1,
	},
	dunes_oasis = { sandoo = 0.5, breezlo = 0.5, palmoo = 1, fennip = 1, mirajoo = 1 },
	dunes_bowl = { sandoo = 0.75, pebbo = 0.25, palmoo = 0.5, fennip = 0.5, melodune = 1.25, mirajoo = 1 },
	dunes_thorn = { breezlo = 0.5, pebbo = 0.5, palmoo = 0.75, fennip = 0.75, duskaboo = 1.25, mirajoo = 1 },
	dunes_geode = { pebbo = 1, boldozy = 1, melodune = 0.75, duskaboo = 0.5, mirajoo = 1.5 },
	dunes_engine = { breezlo = 1, boldozy = 0.75, kitelo = 1, duskaboo = 1, mirajoo = 1.5 },
	dunes_ember = { pebbo = 1, boldozy = 1, kitelo = 1, razkorn = 1 },
	hollow_garden = { prizzle = 0.5, glintle = 0.5, chimbo = 1, opalou = 0.75, quartzel = 1 },
	hollow_cave = { fungloo = 1, flapsi = 1, lumello = 1.25, starloom = 1 },
	hollow_rim = { prizzle = 1, flapsi = 0.75, chimbo = 0.5, opalou = 0.75, quartzel = 1.25 },
	hollow_echo = { glintle = 0.5, fungloo = 0.5, flapsi = 1, lumello = 1, quartzel = 0.5, starloom = 1.25 },
	hollow_pale = { flapsi = 1, lumello = 1, quartzel = 0.5, starloom = 0.5, kaleidoo = 1.5 }, -- nothing common lives behind the bad air
}

local spotList: { Types.SpotDef } = {
	{ id = "meadow_flowers", site = "pompom_meadow", name = "Flower Patch", pool = poolOf("meadow_flowers") },
	{ id = "meadow_pond", site = "pompom_meadow", name = "Still Pond", pool = poolOf("meadow_pond") },
	{ id = "meadow_pinwheel", site = "pompom_meadow", name = "Windward Field", pool = poolOf("meadow_pinwheel") },
	{ id = "meadow_mushroom", site = "pompom_meadow", name = "Mushroom Ring", pool = poolOf("meadow_mushroom") },
	{ id = "meadow_crown", site = "pompom_meadow", name = "Crown Nest", pool = poolOf("meadow_crown"), hidden = true },
	{ id = "meadow_grotto", site = "pompom_meadow", name = "Waterfall Grotto", pool = poolOf("meadow_grotto"), hidden = true },
	{ id = "dunes_oasis", site = "pompom_dunes", name = "Oasis", pool = poolOf("dunes_oasis") },
	{ id = "dunes_bowl", site = "pompom_dunes", name = "Singing Bowl", pool = poolOf("dunes_bowl") },
	{ id = "dunes_thorn", site = "pompom_dunes", name = "Thorn Ring", pool = poolOf("dunes_thorn") },
	{ id = "dunes_geode", site = "pompom_dunes", name = "Hidden Geode", pool = poolOf("dunes_geode"), hidden = true },
	{ id = "dunes_engine", site = "pompom_dunes", name = "Engine Room", pool = poolOf("dunes_engine"), hidden = true },
	{ id = "dunes_ember", site = "pompom_dunes", name = "Ember Cleft", pool = poolOf("dunes_ember"), hidden = true },
	{ id = "hollow_garden", site = "glimmer_hollow", name = "Crystal Garden", pool = poolOf("hollow_garden") },
	{ id = "hollow_cave", site = "glimmer_hollow", name = "Glow Cave", pool = poolOf("hollow_cave") },
	{ id = "hollow_rim", site = "glimmer_hollow", name = "Rim Perch", pool = poolOf("hollow_rim") },
	{ id = "hollow_echo", site = "glimmer_hollow", name = "Echo Chamber", pool = poolOf("hollow_echo"), hidden = true },
	{ id = "hollow_pale", site = "glimmer_hollow", name = "The Pale Hollow", pool = poolOf("hollow_pale"), hidden = true },
	{ id = "lake_holes", site = "glimmer_lake", name = "Ice Holes", pool = poolOf("lake_holes") },
	{ id = "lake_ridge", site = "glimmer_lake", name = "Aurora Ridge", pool = poolOf("lake_ridge") },
}
for _, def in spotList do
	def.weights = SPOT_WEIGHTS[def.id]
end

-- Start values follow the vault recipes quoted in docs/recherche/geraet-inventar.md 4f.
-- Night is shown through colour, not darkness.
local MEADOW_LATITUDE = 40 -- sun over the left shoulder of an arriving player

local DUNES_WATER: Types.WaterLook = { color = rgb(30, 78, 80), reflectance = 0.55, transparency = 0.6, waveSize = 0.16, waveSpeed = 9 }
local DUNES_WATER_NIGHT: Types.WaterLook = { color = rgb(30, 78, 80), reflectance = 0.35, transparency = 0.25, waveSize = 0.16, waveSpeed = 9 }

-- Clear as glass: the mirror pool shows the copies of the crystals under it.
local HOLLOW_WATER: Types.WaterLook = { color = rgb(10, 50, 62), reflectance = 0.35, transparency = 0.95, waveSize = 0.03, waveSpeed = 5 }

local lighting: { [string]: Types.SiteLighting } = {
	-- Version B of docs/STIL.md; the day is the same light as Look.light.day in world/Look.luau. haze and glare stay 0,
	-- any haze draws a grey bar over the sky images.
	pompom_meadow = {
		day = {
			clockTime = 15.9,
			ambient = rgb(84, 86, 90),
			outdoorAmbient = rgb(146, 148, 148),
			brightness = 2.9,
			exposure = 0,
			atmosphere = { density = 0.26, offset = 0.12, color = rgb(204, 217, 219), decay = rgb(140, 156, 168), glare = 0, haze = 0 },
			bloom = { intensity = 0.25, size = 20, threshold = 2 },
			colorCorrection = { brightness = 0, contrast = 0.08, saturation = 0.075, tint = rgb(255, 251, 243) },
			stars = 300,
			aurora = 0,
			colorShiftTop = rgb(52, 32, 6),
			colorShiftBottom = rgb(0, 0, 0),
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
			clockTime = 15.9,
			ambient = rgb(86, 90, 100),
			outdoorAmbient = rgb(140, 148, 158),
			brightness = 2.1,
			exposure = 0,
			atmosphere = { density = 0.32, offset = 0.14, color = rgb(198, 209, 215), decay = rgb(140, 156, 176), glare = 0, haze = 0 },
			bloom = { intensity = 0.3, size = 20, threshold = 1.8 },
			colorCorrection = { brightness = 0, contrast = 0.06, saturation = 0, tint = rgb(244, 248, 255) },
			stars = 300,
			aurora = 0,
			colorShiftTop = rgb(36, 30, 18),
			colorShiftBottom = rgb(0, 0, 0),
			latitude = MEADOW_LATITUDE,
		},
	},
	-- "Bright cartoon", warm peach
	-- Style sample of 02.01.2027: low sun, haze only in the golden light (it has to colour the sky there).
	pompom_dunes = {
		day = {
			clockTime = 15.1, latitude = 30,
			ambient = rgb(92, 84, 84),
			outdoorAmbient = rgb(150, 140, 138),
			brightness = 3.1,
			exposure = 0,
			atmosphere = { density = 0.27, offset = 0.1, color = rgb(226, 206, 190), decay = rgb(170, 150, 142), glare = 0, haze = 0 },
			startDistance = 170,
			bloom = { intensity = 0.25, size = 18, threshold = 1.8 },
			colorCorrection = { brightness = 0, contrast = 0.08, saturation = 0.06, tint = rgb(255, 250, 244) },
			colorShiftTop = rgb(50, 26, 6),
			stars = 0, aurora = 0, sun = 14, moon = 0,
			water = DUNES_WATER,
		},
		gold = {
			clockTime = 16.9, latitude = 30,
			ambient = rgb(104, 78, 76),
			outdoorAmbient = rgb(158, 120, 116),
			brightness = 3.1,
			exposure = 0,
			atmosphere = { density = 0.36, offset = 0.5, color = rgb(255, 190, 132), decay = rgb(232, 128, 92), glare = 0.3, haze = 1.6 },
			startDistance = 60,
			bloom = { intensity = 0.25, size = 18, threshold = 1.8 },
			colorCorrection = { brightness = 0, contrast = 0.08, saturation = 0.06, tint = rgb(255, 230, 200) },
			colorShiftTop = rgb(110, 44, 0),
			stars = 0, aurora = 0, sun = 14, moon = 0,
			water = DUNES_WATER,
		},
		night = {
			clockTime = 21.7, latitude = 30,
			paintedClockTime = 14.6,
			ambient = rgb(66, 70, 108),
			outdoorAmbient = rgb(94, 102, 148),
			brightness = 0.9,
			exposure = 0,
			atmosphere = { density = 0.3, offset = 0.1, color = rgb(72, 96, 144), decay = rgb(104, 136, 186), glare = 0, haze = 0 },
			startDistance = 120,
			bloom = { intensity = 0.25, size = 18, threshold = 1.8 },
			colorCorrection = { brightness = 0, contrast = 0.14, saturation = 0.06, tint = rgb(226, 234, 255) },
			colorShiftTop = rgb(130, 170, 255),
			stars = 4000, aurora = 0, sun = 14, moon = 9,
			sky = "pompom_meadow_night",
			water = DUNES_WATER_NIGHT,
		},
	},
	-- A geode broken open: its day is a clear blue dusk, at night the crystals carry the light. Style sample of 02.01.2027.
	glimmer_hollow = {
		day = {
			clockTime = 15.6, latitude = 30,
			ambient = rgb(118, 124, 142),
			outdoorAmbient = rgb(166, 174, 194),
			brightness = 2.4,
			exposure = 0.25,
			atmosphere = { density = 0.3, offset = 0.05, color = rgb(104, 136, 182), decay = rgb(80, 104, 160), glare = 0, haze = 0 },
			startDistance = 110,
			bloom = { intensity = 0.3, size = 24, threshold = 1.4 },
			colorCorrection = { brightness = 0, contrast = 0.08, saturation = 0.08, tint = rgb(236, 242, 255) },
			colorShiftTop = rgb(0, 10, 30),
			stars = 0, aurora = 0, sun = 0, moon = 0,
			water = HOLLOW_WATER,
		},
		night = {
			clockTime = 21.7, latitude = 30,
			paintedClockTime = 14.6,
			ambient = rgb(126, 138, 178), -- much, because the dark painted sky takes light away
			outdoorAmbient = rgb(148, 162, 206),
			brightness = 1.1,
			exposure = 0.25,
			atmosphere = { density = 0.3, offset = 0.05, color = rgb(40, 58, 100), decay = rgb(44, 64, 116), glare = 0, haze = 0 },
			startDistance = 90,
			bloom = { intensity = 0.5, size = 24, threshold = 1.15 },
			colorCorrection = { brightness = 0, contrast = 0.1, saturation = 0.08, tint = rgb(224, 234, 255) },
			colorShiftTop = rgb(40, 80, 170),
			stars = 4000, aurora = 0, sun = 0, moon = 0,
			water = HOLLOW_WATER,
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

-- Habitats are spots with an area: the pool belongs to the habitat, and its 20 to 30 grounds on the site share it.
local habitatList: { Types.SpotDef } = {}
local habitatById: { [string]: Types.SpotDef } = {}
for _, def in Grounds.habitats.list do
	local pool: { string } = {}
	local weights: { [string]: number } = {}
	for _, alien in Aliens.list do
		local share = if alien.habitats then alien.habitats[def.id] else nil
		if share then
			table.insert(pool, alien.id)
			weights[alien.id] = share
		end
	end
	local spot: Types.SpotDef = { id = def.id, site = def.site, name = def.name, pool = pool, weights = weights, kind = "ground" }
	table.insert(habitatList, spot)
	habitatById[def.id] = spot
end
for _, site in list do
	local ids: { string } = {}
	for _, def in habitatList do
		if def.site == site.id then
			table.insert(ids, def.id)
		end
	end
	site.habitats = if #ids > 0 then ids else nil
end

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

-- Habitats are only in byId, like everything that is no single place: no ring, no sign, no part in the guide.
for _, def in habitatList do
	spotById[def.id] = def
end

-- One reserved spot per site for sightings (Services/SightingService). Only in byId, never in the lists,
-- so signs, the alien book and the guide do not know it. Mythics stay at their own spot.
for _, site in list do
	local id = site.id .. WorldEvents.sighting.spotSuffix
	local pool: { string } = {}
	for _, alien in Aliens.list do
		if alien.site == site.id and alien.rarity ~= "mythic" then
			table.insert(pool, alien.id)
		end
	end
	spotById[id] = { id = id, site = site.id, name = "Sighting", pool = pool }
end

-- The Starsea is a place, but not a landing site: only in byId, never in the lists.
byId[SpaceZones.siteId] = SpaceZones.site
planetById[SpaceZones.siteId] = SpaceZones.planet
lighting[SpaceZones.siteId] = { day = SpaceZones.lighting, night = SpaceZones.lighting }
for _, def in SpaceZones.spots.list do
	spotById[def.id] = def
end
local bookList: { Types.SiteDef } = table.clone(list)
table.insert(bookList, SpaceZones.site)

-- Pages of the alien book: the habitats, where most of the catching happens, then the special places.
local pages: { [string]: { string } } = {}
for _, site in bookList do
	local ids: { string } = {}
	for _, id in site.habitats or {} do
		table.insert(ids, id)
	end
	for _, id in site.spots do
		table.insert(ids, id)
	end
	pages[site.id] = ids
end

return Freeze.deep({
	pages = pages,
	list = list,
	bookList = bookList, -- list and the Starsea; for the alien book and everything that needs every place
	byId = byId,
	spots = { list = spotList, byId = spotById }, -- byId also knows habitats, sightings and the pools of the Starsea
	habitats = { list = habitatList, byId = habitatById },
	planets = { list = planetList, byId = planetById },
	lighting = lighting,
	startSite = "pompom_meadow",
	startSpot = "meadow_flowers",
})
