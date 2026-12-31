--!strict
-- Paint recipes of Crystal Hollow, in the format of tools/paint/Paints.luau. Colours only, nothing is uploaded yet.
--
-- TO REGISTER: add to Paints.luau, before `return Paints`
--     local hollow = require(script.Parent.glimmer_hollow)
--     Paints.skies.glimmer_hollow = hollow.skies
--     for name, texture in hollow.textures do Paints.textures[name] = texture end
-- and push this file next to Paints into ServerStorage.PaintRun (push_painters in tools/paint_preview.py).
-- It must not require Paints itself, that would be a circle.
--
-- LIGHTING THAT BELONGS TO THESE SKIES (Config/Sites, table in docs/welt/glimmer_hollow.md, section 3), with two
-- changes learned on the meadow: haze = 0 in all moods, any haze draws a grey bar over a painted sky; and
-- clockTime = 0, paintedClockTime = 15, latitude = 40 in all moods, because Roblox darkens a painted sky at night.
-- The event keeps clockTime 0 like the night, else LightingController does not use it in the deep phase.

local rgb = Color3.fromRGB

type Stop = { up: number, color: Color3 }
type Sky = {
	seed: number,
	stops: { Stop },
	nebula: { normal: Vector3, width: number, strength: number, inner: Color3, outer: Color3 },
	clouds: { count: number, strength: number, sunAzimuth: number, keepClear: { number }, light: Color3, shade: Color3 },
	stars: { count: number, from: number, size: number, sparkles: number, color: Color3 },
}
type Texture = {
	material: Enum.Material,
	studsPerTile: number,
	style: "lawn" | "path" | "cliff",
	light: Color3,
	base: Color3,
	dark: Color3,
	seed: number,
}

-- Rises on the right, behind the planet Lumi. The sky behind the Star Heart stays plain and dark.
local ribbon = Vector3.new(0.6, 0.52, 0.6).Unit
-- No clouds on Glimmer: count 0 turns them off, the other numbers are never read.
local noClouds = { count = 0, strength = 0, sunAzimuth = 252, keepClear = {}, light = rgb(118, 96, 184), shade = rgb(90, 74, 156) }

local skies: { [string]: Sky } = {
	day = { -- the bright phase, still a night sky
		seed = 33,
		stops = {
			{ up = -0.12, color = rgb(122, 98, 188) },
			{ up = 0.03, color = rgb(120, 96, 188) },
			{ up = 0.16, color = rgb(86, 70, 160) },
			{ up = 0.45, color = rgb(58, 46, 126) },
			{ up = 1, color = rgb(40, 30, 96) },
		},
		nebula = { normal = ribbon, width = 0.34, strength = 0.75, inner = rgb(222, 164, 246), outer = rgb(122, 92, 220) },
		clouds = noClouds,
		stars = { count = 1500, from = 0.1, size = 0.22, sparkles = 22, color = rgb(246, 240, 255) },
	},
	night = { -- the deep phase
		seed = 33,
		stops = {
			{ up = -0.12, color = rgb(84, 70, 150) },
			{ up = 0.03, color = rgb(80, 66, 148) },
			{ up = 0.16, color = rgb(54, 44, 120) },
			{ up = 0.45, color = rgb(34, 28, 88) },
			{ up = 1, color = rgb(24, 18, 66) },
		},
		nebula = { normal = ribbon, width = 0.32, strength = 0.7, inner = rgb(150, 124, 240), outer = rgb(84, 62, 176) },
		clouds = noClouds,
		stars = { count = 2500, from = 0.08, size = 0.24, sparkles = 30, color = rgb(240, 244, 255) },
	},
	event = { -- aurora: the ribbon turns mint and wide
		seed = 33,
		stops = {
			{ up = -0.12, color = rgb(92, 140, 180) },
			{ up = 0.03, color = rgb(88, 134, 178) },
			{ up = 0.18, color = rgb(66, 88, 160) },
			{ up = 0.45, color = rgb(50, 54, 130) },
			{ up = 1, color = rgb(38, 32, 98) },
		},
		nebula = { normal = ribbon, width = 0.46, strength = 0.95, inner = rgb(130, 255, 212), outer = rgb(136, 110, 236) },
		clouds = noClouds,
		stars = { count = 1700, from = 0.1, size = 0.22, sparkles = 26, color = rgb(244, 255, 252) },
	},
}

-- Names = MaterialVariant names in world/glimmer_hollow.luau, which also holds the final studsPerTile. Close to white:
-- the terrain slot tints them. The style "lawn" draws blades of grass, so the stone floor uses "path" with less contrast.
local textures: { [string]: Texture } = {
	SP_HollowGround = {
		material = Enum.Material.Slate,
		studsPerTile = 22,
		style = "path",
		light = rgb(255, 252, 255),
		base = rgb(236, 230, 246),
		dark = rgb(214, 206, 234),
		seed = 33,
	},
	SP_HollowPath = {
		material = Enum.Material.Pavement,
		studsPerTile = 20,
		style = "path",
		light = rgb(255, 255, 255),
		base = rgb(236, 230, 246),
		dark = rgb(216, 206, 236),
		seed = 35,
	},
	SP_HollowCliff = {
		material = Enum.Material.Basalt,
		studsPerTile = 34,
		style = "cliff",
		light = rgb(255, 252, 255),
		base = rgb(224, 216, 240),
		dark = rgb(190, 180, 220),
		seed = 39,
	},
}

return { skies = skies, textures = textures }
