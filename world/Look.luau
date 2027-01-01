--!strict
-- The one place for rock colours, ground tones and light of the highland. Change VERSION (or a value here), run
-- `python tools/highland.py light day`, and terrain, rock models, leaves and water follow. A = amber sandstone, B = dark slate.

local rgb = Color3.fromRGB
local M = Enum.Material

local Look = {}

Look.VERSION = "B"

export type Tone = { material: Enum.Material, color: Color3 }
export type Version = {
	rock: Tone, band: Tone, -- terrain walls and the darker layers in them
	stone: Tone, -- tint of every rock model (their paint is amber)
	leaf: Color3, -- tint of every leaf
	water: Color3,
	saturation: number,
}

local versions: { [string]: Version } = {
	A = {
		rock = { material = M.Sandstone, color = rgb(150, 118, 84) }, band = { material = M.Slate, color = rgb(92, 76, 66) },
		stone = { material = M.Sandstone, color = rgb(226, 204, 176) }, leaf = rgb(255, 232, 186), water = rgb(38, 66, 60), cloudSea = rgb(214, 208, 200), farRock = rgb(214, 196, 178), saturation = 0.02,
	},
	B = {
		rock = { material = M.Basalt, color = rgb(136, 126, 112) }, band = { material = M.Slate, color = rgb(78, 74, 72) },
		stone = { material = M.Slate, color = rgb(146, 165, 198) }, leaf = rgb(255, 238, 200), water = rgb(34, 66, 62), cloudSea = rgb(222, 229, 235), farRock = rgb(225, 232, 240), saturation = 0.15,
	},
}

function Look.now(): Version
	return versions[Look.VERSION]
end

-- Terrain slots 23 to 25, 35 to 38 and 48 to 52 belong to Bubble Meadow.
export type Slot = { slot: number, material: Enum.Material, color: Color3 }
function Look.slots(): { [string]: Slot }
	local now = Look.now()
	return {
		ground = { slot = 23, material = M.Grass, color = rgb(100, 116, 58) },
		path = { slot = 24, material = M.Ground, color = rgb(122, 104, 78) },
		slope = { slot = 25, material = now.rock.material, color = now.rock.color },
		moss = { slot = 35, material = M.Grass, color = rgb(72, 92, 50) },
		dry = { slot = 36, material = M.Grass, color = rgb(122, 116, 62) },
		bed = { slot = 37, material = M.Mud, color = rgb(92, 82, 66) },
		cave = { slot = 38, material = now.band.material, color = rgb(92, 88, 86) },
		band = { slot = 48, material = now.band.material, color = now.band.color },
		earth = { slot = 49, material = M.Ground, color = rgb(108, 90, 68) },
		track = { slot = 51, material = M.Ground, color = rgb(132, 124, 110) }, -- gravel ways
		gravel = { slot = 50, material = M.Ground, color = rgb(118, 112, 102) },
		wet = { slot = 52, material = now.rock.material, color = now.rock.color:Lerp(rgb(18, 30, 34), 0.55) }, -- rock at the waterline
	}
end

-- Light of the day and of dusk, for Edit; the game reads the same numbers from Config (LightingController).
Look.light = {
	day = {
		clock = 15.9, brightness = 2.9, ambient = rgb(84, 86, 90), outdoor = rgb(146, 148, 148), shiftTop = rgb(52, 32, 6),
		density = 0.26, offset = 0.12, air = rgb(190, 204, 208), decay = rgb(140, 156, 168), start = 150, contrast = 0.08, tint = rgb(255, 251, 243),
	},
	dusk = {
		clock = 17.75, brightness = 1.7, ambient = rgb(62, 66, 86), outdoor = rgb(112, 118, 148), shiftTop = rgb(70, 30, 0),
		density = 0.3, offset = 0.15, air = rgb(196, 160, 140), decay = rgb(160, 122, 120), start = 110, contrast = 0.09, tint = rgb(255, 244, 230),
	},
}
function Look.applyLight(name: string)
	local L, one = game:GetService("Lighting") :: any, (Look.light :: any)[name]
	L.ClockTime, L.Brightness, L.Ambient, L.OutdoorAmbient, L.ColorShift_Top = one.clock, one.brightness, one.ambient, one.outdoor, one.shiftTop
	L.EnvironmentDiffuseScale, L.EnvironmentSpecularScale, L.ShadowSoftness = 0.55, 0.35, 0.35
	local air = L:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	air.Density, air.Offset, air.Color, air.Decay, air.Haze, air.Glare = one.density, one.offset, one.air, one.decay, 0, 0
	pcall(function()
		air.StartDistance = one.start
	end)
	air.Parent = L
	local grade = L:FindFirstChildOfClass("ColorCorrectionEffect") or Instance.new("ColorCorrectionEffect")
	grade.Contrast, grade.Saturation, grade.TintColor, grade.Parent = one.contrast, Look.now().saturation * 0.5, one.tint, L
end

function Look.apply()
	local terrain = workspace.Terrain :: any
	for _, one in Look.slots() do
		terrain:SetMaterialSlot(one.slot, one.material, "", one.color)
	end
	local now = Look.now()
	terrain.WaterColor, terrain.WaterReflectance, terrain.WaterTransparency = now.water, 0.12, 0.72
	terrain.WaterWaveSize, terrain.WaterWaveSpeed = 0.08, 11
end

return table.freeze(Look)
