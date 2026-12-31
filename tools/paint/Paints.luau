--!strict
-- Recipes for everything SkyPainter and TexturePainter paint in Edit: one sky per site and mood,
-- and the ground textures. Colours only; how they are drawn lives in the painters.

local rgb = Color3.fromRGB

-- up: height of the direction, -1 straight down, 0 horizon, 1 straight up.
export type Stop = { up: number, color: Color3 }
export type Sky = {
	seed: number,
	stops: { Stop },
	-- A ribbon of nebula across the sky, around the plane with this normal.
	nebula: { normal: Vector3, width: number, strength: number, inner: Color3, outer: Color3 },
	-- Heaps of balls low over the horizon; count 0 turns them off.
	clouds: { count: number, strength: number, sunAzimuth: number, keepClear: { number }, light: Color3, shade: Color3 },
	stars: { count: number, from: number, size: number, sparkles: number, color: Color3 },
}
export type Texture = {
	material: Enum.Material,
	studsPerTile: number,
	style: "lawn" | "path" | "cliff",
	light: Color3,
	base: Color3,
	dark: Color3,
	seed: number,
}

local Paints = {}

Paints.skySize = 1024
Paints.textureSize = 1024

-- [lighting key of the site][day | night | event]
Paints.skies = {} :: { [string]: { [string]: Sky } }

-- Bubble Meadow. The big tree and the ring planet are pink, so the band behind them stays aqua.
local meadowRibbon = Vector3.new(0.52, 0.62, 0.58).Unit
local meadow: { [string]: Sky } = {
	day = {
		seed = 11,
		stops = {
			{ up = -0.12, color = rgb(255, 210, 200) },
			{ up = 0.03, color = rgb(255, 208, 196) },
			{ up = 0.09, color = rgb(255, 236, 216) }, -- cream between peach and aqua, or the mix turns grey
			{ up = 0.17, color = rgb(196, 238, 232) },
			{ up = 0.34, color = rgb(116, 204, 230) },
			{ up = 0.6, color = rgb(104, 146, 222) },
			{ up = 1, color = rgb(98, 92, 190) },
		},
		nebula = { normal = meadowRibbon, width = 0.32, strength = 0.8, inner = rgb(255, 200, 238), outer = rgb(176, 140, 250) },
		clouds = { count = 13, sunAzimuth = 252, keepClear = { 6, 32 }, strength = 0.95, light = rgb(248, 252, 255), shade = rgb(208, 204, 240) },
		stars = { count = 520, from = 0.3, size = 0.2, sparkles = 14, color = rgb(255, 252, 240) },
	},
	night = {
		seed = 11,
		stops = {
			{ up = -0.12, color = rgb(92, 150, 176) },
			{ up = 0.03, color = rgb(88, 148, 178) },
			{ up = 0.2, color = rgb(56, 94, 156) },
			{ up = 0.55, color = rgb(44, 54, 124) },
			{ up = 1, color = rgb(42, 34, 98) },
		},
		nebula = { normal = meadowRibbon, width = 0.36, strength = 0.8, inner = rgb(120, 226, 222), outer = rgb(124, 92, 214) },
		clouds = { count = 13, sunAzimuth = 252, keepClear = { 6, 32 }, strength = 0.92, light = rgb(104, 134, 196), shade = rgb(68, 92, 158) },
		stars = { count = 1500, from = 0.12, size = 0.22, sparkles = 20, color = rgb(240, 246, 255) },
	},
	event = {
		seed = 11,
		stops = {
			{ up = -0.12, color = rgb(248, 214, 240) },
			{ up = 0.03, color = rgb(246, 208, 240) },
			{ up = 0.16, color = rgb(196, 212, 248) },
			{ up = 0.4, color = rgb(136, 178, 240) },
			{ up = 1, color = rgb(112, 96, 206) },
		},
		nebula = { normal = meadowRibbon, width = 0.36, strength = 0.9, inner = rgb(190, 255, 240), outer = rgb(226, 160, 250) },
		clouds = { count = 13, sunAzimuth = 252, keepClear = { 6, 32 }, strength = 0.92, light = rgb(255, 240, 255), shade = rgb(204, 180, 240) },
		stars = { count = 520, from = 0.22, size = 0.21, sparkles = 24, color = rgb(255, 255, 255) },
	},
}
Paints.skies.pompom_meadow = meadow

-- Names are the MaterialVariant names in MaterialService. Painted close to white: the terrain slot tints them.
Paints.textures = {
	SP_MeadowLawn = {
		material = Enum.Material.Grass,
		studsPerTile = 26,
		style = "lawn",
		light = rgb(255, 255, 250),
		base = rgb(226, 236, 230),
		dark = rgb(196, 218, 212),
		seed = 3,
	},
	SP_MeadowPath = {
		material = Enum.Material.Sand,
		studsPerTile = 20,
		style = "path",
		light = rgb(255, 255, 255),
		base = rgb(238, 230, 224),
		dark = rgb(220, 206, 200),
		seed = 5,
	},
	SP_MeadowCliff = {
		material = Enum.Material.Limestone,
		studsPerTile = 34,
		style = "cliff",
		light = rgb(255, 252, 255),
		base = rgb(226, 220, 236),
		dark = rgb(196, 186, 216),
		seed = 9,
	},
} :: { [string]: Texture }

return Paints
