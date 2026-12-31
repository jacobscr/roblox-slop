--!strict
-- Test stage for landforms and models, far away from every site. Never saved: tools/lab.py clears it afterwards.

local Kit = require(script.Parent.Kit)
local Landforms = require(script.Parent.Landforms)

local v3 = Vector3.new
local rgb = Color3.fromRGB

local Lab = {}

local FAR = 1e4
local GRASS, CLIFF = Enum.Material.Grass, Enum.Material.Limestone

function Lab.build(_options: any): any
	local context = Kit.begin("landform_lab", v3(-3000, 0, -3000))
	Kit.terrain(context, {
		base = 0,
		discY = -38,
		seed = 11,
		half = 160,
		top = 184,
		steep = 1.05,
		border = { { x = -FAR, z = -FAR, kind = "None", top = 0 }, { x = FAR, z = -FAR, kind = "None", top = 0 }, { x = FAR, z = FAR, kind = "None", top = 0 }, { x = -FAR, z = FAR, kind = "None", top = 0 } },
		shapes = {
			{ kind = "mound", x = -90, z = 80, rx = 80, rz = 70, height = 16 },
			{ kind = "mound", x = 100, z = 110, rx = 70, rz = 60, height = 12 },
			{ kind = "ridge", points = { v3(-170, 70, -120), v3(-90, 128, -110), v3(-30, 92, -140), v3(40, 60, -170) }, slope = 1.25, rough = 16 },
			{ kind = "canyon", points = { v3(20, 6, -90), v3(10, -14, -40), v3(30, -16, 10), v3(0, -18, 60), v3(20, -18, 170) }, width = 26, edge = 9 },
		},
		slots = {
			ground = { slot = 23, material = GRASS, variant = "SP_MeadowLawn", studsPerTile = 14, color = rgb(110, 214, 190) },
			slope = { slot = 25, material = CLIFF, variant = "SP_MeadowCliff", studsPerTile = 34, color = rgb(204, 176, 220) },
			band = { slot = 38, material = CLIFF, variant = "SP_MeadowCliff", studsPerTile = 34, color = rgb(150, 132, 200) },
		},
		solids = Landforms.solids({
			{ kind = "mesa", x = 96, z = -70, rx = 44, rz = 40, foot = -4, top = 66, layer = 17, step = 9 },
			{ kind = "mesa", x = 62, z = 20, rx = 22, rz = 26, foot = -4, top = 26, layer = 15, step = 7 },
			{ kind = "arch", from = v3(-24, 0, 14), to = v3(58, 18, 6), rise = 34, thick = 9 },
			{ kind = "stack", x = -40, z = 60, foot = 0, top = 44, radius = 13, leanX = 5 },
			{ kind = "stack", x = -62, z = 34, foot = 0, top = 28, radius = 10, leanZ = -4 },
			{ kind = "island", x = 4, z = -20, top = 104, rx = 30, rz = 24, depth = 34 },
			{ kind = "island", x = 46, z = 44, top = 78, rx = 18, rz = 15, depth = 22 },
			{ kind = "island", x = -48, z = 6, top = 86, rx = 15, rz = 17, depth = 20 },
		}, 11),
	})
	return Kit.stats(context)
end

return Lab
