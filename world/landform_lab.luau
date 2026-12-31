--!strict
-- Test stage for landforms and models, far away from every site. Never saved: tools/lab.py clears it afterwards.

local Kit = require(script.Parent.Kit)
local Landforms = require(script.Parent.Landforms)
local Rocks = require(script.Parent.Rocks)
local Cascade = require(script.Parent.Cascade)
local Flora = require(script.Parent.Flora)
local Models = require(script.Parent.Models)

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
	Rocks.reset()
	Lab.shelf(context, "Water", Cascade.catalog, 0, 44)
	Lab.shelf(context, "Rocks", Rocks.catalog, 90, 18)
	Flora.reset()
	local good, triangles = xpcall(Flora.prepare, debug.traceback)
	if good then
		for shape, count in triangles do if count > 700 then Kit.warn(context, "flora " .. shape .. " " .. count) end end
		Lab.shelf(context, "Flora", Flora.catalog, 200, 26, function(item: any, folder: Instance, at: CFrame, index: number)
			item.build(folder, at, 1, Flora.palettes[({ "mint", "pink", "lilac", "lagoon", "coral" })[index % 5 + 1]], Random.new(index))
		end)
	else
		Kit.warn(context, "flora: " .. tostring(triangles))
	end
	Lab.water(context)
	Lab.models(context)
	if good then
		context.ceiling = 180
		local clock = os.clock()
		local report = Flora.carpet(context, context.container.Landscape, { x1 = -120, x2 = 140, z1 = -60, z2 = 150 }, { minHeight = -30 }, {
			border = { { x = -FAR, z = -FAR, kind = "None", top = 0 }, { x = FAR, z = -FAR, kind = "None", top = 0 }, { x = FAR, z = FAR, kind = "None", top = 0 }, { x = -FAR, z = FAR, kind = "None", top = 0 } },
			paths = {}, circles = {}, spots = {}, placed = {},
		} :: any, Random.new(9))
		Kit.warn(context, string.format("carpet %d pieces %d parts %d triangles %d cells %d short %.1f s", report.pieces, report.parts, report.triangles, report.openCells, #report.shortCells, os.clock() - clock))
	end
	return Kit.stats(context)
end

-- Finds the ledges of a mesa from its middle outwards: { lip, basin, lip, basin, ... }
function Lab.ledges(context: any, from: Vector2, way: Vector2, reach: number): { Vector3 }
	local points: { Vector3 } = {}
	local last = Kit.ground(context, from.X, from.Y) - context.origin
	local falling = false
	for distance = 1, reach do
		local flat = from + way * distance
		local here = Kit.ground(context, flat.X, flat.Y) - context.origin
		local drop = last.Y - here.Y
		if not falling and drop > 1.6 then
			falling = true
			table.insert(points, last + v3(0, 0.4, 0))
		elseif falling and drop < 1.2 then
			falling = false
			table.insert(points, here + v3(0, 0.4, 0))
		end
		last = here
	end
	return points
end

-- Blender models, as far as they are in stock.
function Lab.models(context: any)
	local folder = context.container.Landscape
	context.ceiling = 180
	for _, item in {
		{ "cloud_tree", -80, 96, 1, 20 }, { "cloud_tree_lilac", -104, 84, 1, 140 }, { "cloud_tree", -52, 128, 0.8, 250 }, { "cloud_tree_lilac", 54, 96, 1.1, 70 },
		{ "cloud_tree", 4, -20, 0.9, 30 }, { "cloud_tree_lilac", 46, 44, 0.7, 10 }, { "cloud_tree", 100, -66, 1, 300 }, { "cloud_tree_lilac", 62, 22, 0.8, 120 },
		{ "cloud_tree", 152, 62, 1, 40 }, { "cloud_tree_lilac", 66, 148, 0.9, 200 },
		-- a village around the hill top; yaw = where the door looks
		{ "town_clock", 104, 106, 1, 0 }, { "teapot_house", 132, 84, 1, 235 }, { "mushroom_house", 78, 82, 1, 130 }, { "pod_house", 78, 128, 1, 45 },
		{ "kiosk", 134, 124, 1, 300 }, { "windmill", 106, 62, 1, 180 }, { "lighthouse", 146, 150, 1, 320 }, { "well", 106, 134, 1, 0 },
		{ "market_stall", 116, 80, 1, 200 }, { "bench", 94, 96, 1, 130 }, { "bench", 114, 118, 1, 320 }, { "street_lamp", 92, 114, 1, 30 }, { "street_lamp", 118, 94, 1, 210 },
		{ "signpost", 98, 86, 1, 160 }, { "barrel", 122, 116, 1, 0 }, { "crate", 126, 112, 1, 20 }, { "flower_tub", 108, 92, 1, 0 }, { "flower_tub", 90, 104, 1, 0 },
		{ "mailbox", 90, 92, 1, 130 }, { "pennant_pole", 120, 104, 1, 0 }, { "fence", 88, 142, 1, 180 }, { "fence", 96, 144, 1, 190 },
	} do
		local name, x, z, scale, yaw = table.unpack(item :: any)
		if Models.has(name) then
			Models.put(folder, name, Kit.at(Kit.ground(context, x, z), yaw), scale)
		end
	end
end

function Lab.water(context: any)
	local folder = Kit.folder(context.container, "Landscape")
	context.ceiling = 74
	local ledges = Lab.ledges(context, Vector2.new(84, -66), Vector2.new(-1, 0.12).Unit, 80)
	local text = {}
	for _, p in ledges do table.insert(text, string.format("%.0f/%.0f/%.0f", p.X, p.Y, p.Z)) end
	Kit.warn(context, "ledges " .. table.concat(text, " "))
	local count = math.min(#ledges - #ledges % 2, 8)
	if count < 2 then return end
	local points = table.move(ledges, 1, count, 1, {})
	local widths = {}
	for index = 1, count / 2 do widths[index] = 7 + index * 3 end
	Cascade.fall(context, folder, { points = points, widths = widths, rng = Random.new(4) })
end

-- Every catalog item on a flat board high above the landscape.
function Lab.shelf(context: any, name: string, catalog: { any }, z: number, spacing: number, build: any?)
	local folder = Kit.folder(context.container, name)
	local board = Instance.new("Part")
	board.Name, board.Anchored, board.Color, board.Material = "Board", true, rgb(110, 214, 190), Enum.Material.SmoothPlastic
	board.Size = v3(#catalog * spacing + 20, 1, 80)
	board.CFrame = CFrame.new(context.origin + v3(0, 299.5, z))
	board.Parent = folder
	for index, item in catalog do
		local at = CFrame.new(context.origin + v3((index - (#catalog + 1) / 2) * spacing, 300, z))
		local good, problem = xpcall(function()
			if build then build(item, folder, at, index) return end
			item.build(context, folder, at, 1, Rocks.PALETTES[1], Random.new(index))
		end, debug.traceback)
		if not good then Kit.warn(context, name .. " " .. item.name .. ": " .. tostring(problem)) end
		task.wait()
	end
end

return Lab
