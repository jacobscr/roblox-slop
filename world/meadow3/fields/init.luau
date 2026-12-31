--!strict
-- Pinwheel Fields, the southern district. Every builder: build(parent, at: CFrame, options) -> anchored Model whose
-- pivot sits on the ground at the middle of its foot, front -Z. Text on sizes and use: docs/welt/meadow3/fields.md.

local S = require(script.Shapes)
local Windmill = require(script.Windmill)
local Terraces = require(script.Terraces)
local Maze = require(script.Maze)
local Sunflowers = require(script.Sunflowers)
local Flowers = require(script.Flowers)
local Pinwheels = require(script.Pinwheels)
local Scarecrows = require(script.Scarecrows)
local WaterWorks = require(script.WaterWorks)
local GardenTools = require(script.GardenTools)
local HumPods = require(script.HumPods)
local Fences = require(script.Fences)
local Signposts = require(script.Signposts)

type Builder = (parent: Instance, at: CFrame, options: any?) -> Model

local Fields = {}

Fields.Shapes = S
Fields.Terraces = Terraces -- plan, heightAt, tier, wall, stairs, planter, bench
Fields.Flowers = Flowers -- flowerRow, scatter, cover, KINDS
Fields.fenceLine = Fences.fenceLine
Fields.channel = WaterWorks.channel
Fields.flowerRow = Flowers.flowerRow
Fields.scatter = Flowers.scatter

Fields.builders = {
	windmill = Windmill.build,
	flowerTerraces = Terraces.build,
	terraceWall = Terraces.wall,
	terraceStairs = Terraces.stairs,
	planter = Terraces.planter,
	bench = Terraces.bench,
	sunkenMaze = Maze.build,
	hedge = Maze.hedge,
	hedgeArch = Maze.arch,
	hedgeAlien = Maze.sculpture,
	mazeFountain = Maze.fountain,
	sunflowerTower = Sunflowers.build,
	pinwheel = Pinwheels.pinwheel,
	windsock = Pinwheels.windsock,
	kite = Pinwheels.kite,
	scarecrow = Scarecrows.build,
	waterWheel = WaterWorks.wheel,
	sluice = WaterWorks.sluice,
	spill = WaterWorks.spill,
	basin = WaterWorks.basin,
	pump = WaterWorks.pump,
	wateringCan = GardenTools.wateringCan,
	wheelbarrow = GardenTools.wheelbarrow,
	seedSacks = GardenTools.seedSacks,
	humPod = HumPods.pod,
	pomBale = HumPods.bale,
	fence = Fences.fence,
	gate = Fences.gate,
	gardenArch = Fences.arch,
	signpost = Signposts.build,
	flower = Flowers.build,
} :: { [string]: Builder }

-- Gallery ---------------------------------------------------------------------------------

-- What the gallery shows, from left to right: name, how many variants, room for one piece.
local LARGE: { { any } } = {
	{ "windmill", 1, 96 },
	{ "sunkenMaze", 1, 88 },
	{ "sunflowerTower", 3, 40 },
}
local SMALL: { { any } } = {
	{ "pinwheel", 5, 10 }, { "windsock", 1, 14 }, { "kite", 3, 11 }, { "scarecrow", 3, 11 }, { "waterWheel", 3, 15 },
	{ "sluice", 3, 10 }, { "spill", 1, 9 }, { "basin", 1, 16 }, { "pump", 3, 8 },
	{ "wateringCan", 3, 12 }, { "wheelbarrow", 3, 9 }, { "seedSacks", 3, 9 }, { "humPod", 3, 9 }, { "pomBale", 4, 9 },
	{ "fence", 3, 11 }, { "gate", 3, 12 }, { "gardenArch", 3, 14 }, { "signpost", 3, 10 }, { "hedgeAlien", 4, 10 },
	{ "bench", 3, 10 }, { "planter", 2, 9 }, { "flower", 10, 5 },
}

-- A name plate for the reviewer only; the pieces themselves carry no text.
local function label(parent: Instance, frame: CFrame, text: string)
	local plate = S.part(parent, "Label", "Block", Vector3.new(1, 1, 1), frame, S.CREAM, { transparency = 1 })
	local gui = Instance.new("BillboardGui")
	gui.Name = "LabelGui"
	gui.Size = UDim2.fromScale(12, 2)
	gui.MaxDistance = 260
	gui.LightInfluence = 0
	local words = Instance.new("TextLabel")
	words.Name = "LabelText"
	words.Size = UDim2.fromScale(1, 1)
	words.BackgroundTransparency = 1
	words.TextScaled = true
	words.TextColor3 = S.INK
	words.Text = text
	words.Parent = gui
	gui.Parent = plate
end

-- Lays everything out for screenshots: landmarks in the back row, props in front, two rows of flowers and a patch of
-- scattered meadow at the very front. Everything looks to -Z. `at` = left front corner, default the world origin.
function Fields.preview(parent: Instance, at: CFrame?): Folder
	local origin = at or CFrame.identity
	local folder = Instance.new("Folder")
	folder.Name = "FieldsPreview"
	folder.Parent = parent
	local function row(list: { { any } }, z: number, wrap: number)
		local x, depth = 0, z
		for _, entry in list do
			local name, variants, room = entry[1] :: string, entry[2] :: number, entry[3] :: number
			for variant = 1, variants do
				if x + room > wrap then
					x, depth = 0, depth + 24
				end
				local options: { [string]: any } = { variant = variant, seed = variant }
				if name == "sunflowerTower" then
					options.size, options.zip = variant, variant == 2
				elseif name == "flower" then
					options.kind = Flowers.KINDS[variant]
				end
				local place = origin * CFrame.new(-(x + room / 2), 0, depth)
				local model = Fields.builders[name](folder, place, options)
				label(folder, place * CFrame.new(0, 1, -room * 0.55 - 1), `{name} {variant}  ({model:GetAttribute("Parts")})`)
				x += room
			end
			task.wait() -- gives Studio a frame between two families
		end
	end
	row(SMALL, 40, 300)
	row(LARGE, 190, 1000)
	Terraces.build(folder, origin * CFrame.new(-430, 0, 160), { fill = true, flowers = "near" })
	label(folder, origin * CFrame.new(-430, 1, 140), "flowerTerraces")
	local rng = Random.new(7)
	for index, lod in { "near", "mid", "far" } do
		local points = { (origin * CFrame.new(-10, 0, index * 7 - 8)).Position, (origin * CFrame.new(-60, 0, index * 7 - 4)).Position, (origin * CFrame.new(-110, 0, index * 7 - 8)).Position }
		Flowers.flowerRow(folder, points, Flowers.KINDS[index], rng, nil, { lod = lod :: Flowers.Lod })
	end
	Flowers.scatter(folder, { center = (origin * CFrame.new(-150, 0, 4)).Position, size = Vector2.new(50, 36) }, 4, rng, nil)
	return folder
end

return Fields
