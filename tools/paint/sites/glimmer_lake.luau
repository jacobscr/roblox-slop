--!strict
-- Sky, ground texture and lighting numbers of Frost Lake, in the format of tools/paint/Paints.luau. Nothing here is
-- painted or uploaded yet.
--
-- To register it:
--   1. Paints.luau, before `return Paints`:
--        local lake = require(script.Parent.sites.glimmer_lake)
--        Paints.skies.glimmer_lake = lake.skies
--        for name, texture in lake.textures do Paints.textures[name] = texture end
--      and add "snow" to the list of styles in the type Texture. TexturePainter needs no change: a style it does not
--      know gets the soft patches and no tufts or pebbles, which is what snow should look like.
--   2. push_painters in tools/paint_preview.py must also push this file (folder PaintRun/sites).
--   3. The names go into TEXTURES and SKIES of tools/upload_paints.py. Uploads need Jacob's own approval.
--   4. `lighting` replaces Sites.lighting.glimmer_lake. It has the numbers of docs/welt/glimmer_lake.md, section 3, but
--      haze stays 0: any haze draws a grey bar over a painted sky. paintedClockTime as on Bubble Meadow.

local rgb = Color3.fromRGB

-- The aurora lies on a bow from west to east, 35 to 40 degrees high in the north, above the tail of the comet.
local bow = Vector3.new(0.16, 0.79, 0.59).Unit
-- No heaps of clouds: they would hide the flat horizon. The other fields are needed by the type.
local noClouds = { count = 0, sunAzimuth = 220, keepClear = { 329, 351 }, strength = 0, light = rgb(230, 244, 255), shade = rgb(170, 200, 232) }

local Lake = {}

-- The lowest colour equals the far end of the frozen sea, so ice and sky meet without a line.
Lake.skies = {
	day = {
		seed = 44,
		stops = {
			{ up = -0.12, color = rgb(158, 206, 218) },
			{ up = 0.02, color = rgb(164, 212, 222) },
			{ up = 0.1, color = rgb(150, 204, 222) },
			{ up = 0.3, color = rgb(98, 156, 208) },
			{ up = 0.6, color = rgb(74, 104, 180) },
			{ up = 1, color = rgb(62, 66, 146) },
		},
		nebula = { normal = bow, width = 0.3, strength = 0.8, inner = rgb(170, 255, 226), outer = rgb(150, 140, 240) },
		clouds = noClouds,
		stars = { count = 900, from = 0.16, size = 0.2, sparkles = 16, color = rgb(246, 252, 255) },
	},
	night = {
		seed = 44,
		stops = {
			{ up = -0.12, color = rgb(74, 116, 158) },
			{ up = 0.02, color = rgb(78, 122, 164) },
			{ up = 0.18, color = rgb(54, 88, 148) },
			{ up = 0.5, color = rgb(42, 54, 122) },
			{ up = 1, color = rgb(36, 34, 92) },
		},
		nebula = { normal = bow, width = 0.32, strength = 0.75, inner = rgb(104, 226, 200), outer = rgb(110, 90, 210) },
		clouds = noClouds,
		stars = { count = 2000, from = 0.08, size = 0.22, sparkles = 26, color = rgb(240, 248, 255) },
	},
	event = { -- the aurora itself: wider and much stronger
		seed = 44,
		stops = {
			{ up = -0.12, color = rgb(100, 162, 178) },
			{ up = 0.02, color = rgb(104, 172, 184) },
			{ up = 0.18, color = rgb(66, 122, 164) },
			{ up = 0.5, color = rgb(48, 66, 138) },
			{ up = 1, color = rgb(46, 38, 108) },
		},
		nebula = { normal = bow, width = 0.52, strength = 1.35, inner = rgb(140, 255, 208), outer = rgb(178, 118, 250) },
		clouds = noClouds,
		stars = { count = 1500, from = 0.1, size = 0.21, sparkles = 30, color = rgb(255, 255, 255) },
	},
}

-- Names are the MaterialVariant names. Close to white, the terrain slot tints them.
-- On the meadow only the ground needed an image; path and cliff look fine without one.
Lake.textures = {
	SP_LakeSnow = {
		material = Enum.Material.Snow,
		studsPerTile = 24,
		style = "snow",
		light = rgb(255, 255, 255),
		base = rgb(242, 247, 253),
		dark = rgb(222, 232, 246),
		seed = 13,
	},
}

local LATITUDE = 40 -- light over the left shoulder of an arriving player

Lake.lighting = {
	day = {
		clockTime = 0,
		ambient = rgb(104, 122, 154),
		outdoorAmbient = rgb(134, 154, 188),
		brightness = 1.7,
		exposure = 0,
		atmosphere = { density = 0.3, offset = 0.05, color = rgb(150, 188, 214), decay = rgb(96, 130, 180), glare = 0, haze = 0 },
		bloom = { intensity = 0.35, size = 24, threshold = 1.7 },
		colorCorrection = { brightness = 0.01, contrast = 0.08, saturation = 0.08, tint = rgb(244, 250, 255) },
		stars = 4000,
		aurora = 0.2,
		colorShiftTop = rgb(204, 228, 255),
		colorShiftBottom = rgb(70, 110, 140),
		latitude = LATITUDE,
		paintedClockTime = 15,
	},
	night = {
		clockTime = 0,
		ambient = rgb(66, 82, 124),
		outdoorAmbient = rgb(88, 108, 156),
		brightness = 0.7,
		exposure = 0,
		atmosphere = { density = 0.28, offset = 0.05, color = rgb(74, 100, 150), decay = rgb(46, 64, 116), glare = 0, haze = 0 },
		bloom = { intensity = 0.35, size = 18, threshold = 1.7 },
		colorCorrection = { brightness = 0.04, contrast = 0.06, saturation = 0.1, tint = rgb(230, 240, 255) },
		stars = 5000,
		aurora = 0.3,
		colorShiftTop = rgb(150, 184, 255),
		colorShiftBottom = rgb(40, 60, 110),
		latitude = LATITUDE,
		paintedClockTime = 15,
	},
	event = {
		clockTime = 0,
		ambient = rgb(84, 122, 140),
		outdoorAmbient = rgb(110, 156, 172),
		brightness = 1.1,
		exposure = 0,
		atmosphere = { density = 0.28, offset = 0.05, color = rgb(96, 160, 172), decay = rgb(70, 100, 160), glare = 0, haze = 0 },
		bloom = { intensity = 0.4, size = 24, threshold = 1.6 },
		colorCorrection = { brightness = 0.03, contrast = 0.08, saturation = 0.2, tint = rgb(236, 255, 248) },
		stars = 4000,
		aurora = 1,
		colorShiftTop = rgb(150, 255, 214),
		colorShiftBottom = rgb(60, 110, 140),
		latitude = LATITUDE,
		paintedClockTime = 15,
	},
}

return Lake
