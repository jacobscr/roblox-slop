--!strict
-- Paint recipes for Pink Dunes, same format as tools/paint/Paints.luau. Colours only, nothing here has been painted yet.
--
-- To register (three small steps):
--   1. tools/paint_preview.py, push_painters: also push this file, path { "ServerStorage", "PaintRun", "sites", "pompom_dunes" }.
--   2. Paints.luau, just before `return Paints`:
--        local dunes = require(script.Parent.sites.pompom_dunes)
--        Paints.skies.pompom_dunes = dunes.skies
--        for name, texture in dunes.textures do Paints.textures[name] = texture :: any end
--      This file must not require Paints itself, that would be a circle.
--   3. Lighting in src/shared/Config/Sites.luau, see the end of this file: under a painted sky haze and glare are 0.

local rgb = Color3.fromRGB

local Dunes = {}

-- Golden hour. The hole of the Wind Ring shows the sky at azimuth 36, height 0..9 degrees (up 0..0.16): pure peach
-- there, so that the lilac planet and the rose stone both stand out. The ribbon runs high above it.
local ribbon = Vector3.new(-0.5, 0.62, 0.6).Unit
local AWAY_FROM_RING = { 36, 62 } -- the hole of the ring, and the Wind Rocks as seen from the spawn

Dunes.skies = {
	day = {
		seed = 22,
		stops = {
			{ up = -0.12, color = rgb(255, 206, 190) },
			{ up = 0.03, color = rgb(255, 204, 180) },
			{ up = 0.12, color = rgb(255, 226, 202) },
			{ up = 0.24, color = rgb(255, 190, 190) },
			{ up = 0.42, color = rgb(222, 160, 212) },
			{ up = 0.68, color = rgb(154, 122, 212) },
			{ up = 1, color = rgb(108, 92, 186) },
		},
		nebula = { normal = ribbon, width = 0.3, strength = 0.7, inner = rgb(255, 226, 206), outer = rgb(240, 150, 200) },
		clouds = { count = 13, sunAzimuth = 236, keepClear = AWAY_FROM_RING, strength = 0.9, light = rgb(255, 246, 236), shade = rgb(246, 190, 200) },
		stars = { count = 420, from = 0.36, size = 0.2, sparkles = 12, color = rgb(255, 250, 238) },
	},
	night = {
		seed = 22,
		stops = {
			{ up = -0.12, color = rgb(150, 104, 166) },
			{ up = 0.03, color = rgb(144, 98, 168) },
			{ up = 0.18, color = rgb(100, 74, 156) },
			{ up = 0.5, color = rgb(60, 50, 122) },
			{ up = 1, color = rgb(42, 34, 96) },
		},
		nebula = { normal = ribbon, width = 0.34, strength = 0.8, inner = rgb(255, 170, 214), outer = rgb(130, 96, 220) },
		clouds = { count = 13, sunAzimuth = 236, keepClear = AWAY_FROM_RING, strength = 0.9, light = rgb(162, 122, 190), shade = rgb(112, 82, 158) },
		stars = { count = 1700, from = 0.1, size = 0.22, sparkles = 24, color = rgb(250, 242, 255) },
	},
	event = {
		seed = 22,
		stops = {
			{ up = -0.12, color = rgb(250, 208, 232) },
			{ up = 0.03, color = rgb(250, 204, 230) },
			{ up = 0.16, color = rgb(232, 206, 246) },
			{ up = 0.4, color = rgb(164, 194, 242) },
			{ up = 1, color = rgb(118, 104, 208) },
		},
		nebula = { normal = ribbon, width = 0.34, strength = 0.85, inner = rgb(186, 252, 240), outer = rgb(246, 166, 222) },
		clouds = { count = 13, sunAzimuth = 236, keepClear = AWAY_FROM_RING, strength = 0.9, light = rgb(255, 242, 252), shade = rgb(230, 184, 230) },
		stars = { count = 480, from = 0.24, size = 0.21, sparkles = 24, color = rgb(255, 255, 255) },
	},
}

-- Names are the MaterialVariant names from world/pompom_dunes.luau. Close to white: the terrain slot tints them.
-- The sand uses the wavy layers of "cliff" with little contrast and small tiles: wind ripples, one every 6 studs.
Dunes.textures = {
	SP_DunesSand = {
		material = Enum.Material.Sand,
		studsPerTile = 18,
		style = "cliff",
		light = rgb(255, 254, 252),
		base = rgb(244, 238, 240),
		dark = rgb(230, 218, 226),
		seed = 22,
	},
	SP_DunesPath = {
		material = Enum.Material.Salt,
		studsPerTile = 20,
		style = "path",
		light = rgb(255, 255, 255),
		base = rgb(242, 234, 230),
		dark = rgb(226, 212, 208),
		seed = 23,
	},
	SP_DunesCliff = {
		material = Enum.Material.Sandstone,
		studsPerTile = 34,
		style = "cliff",
		light = rgb(255, 250, 250),
		base = rgb(232, 218, 226),
		dark = rgb(200, 180, 198),
		seed = 24,
	},
}

-- Lighting for Config/Sites: the table of docs/welt/pompom_dunes.md, section 3, with these changes:
--   haze = 0 and glare = 0 in all three moods (they paint a grey bar over an own sky),
--   latitude = 40 as on the meadow (then compare: light should come over the left shoulder of an arriving player),
--   paintedClockTime = 15 at night, bloom threshold 1.7 or higher so that gold and cream keep their colour,
--   an entry `event`, which is still missing there.

return Dunes
