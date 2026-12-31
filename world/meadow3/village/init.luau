--!strict
-- Pip Village, all builders in one table. Edit mode only, nothing here places itself.
--   local Village = require(World.meadow3.village)
--   Village.dreamTree(parent, CFrame.new(16, 7, -66) * CFrame.Angles(0, math.rad(174), 0), { seed = 3 })
-- Every builder: (parent, at, opts?) -> Model, `at` on the ground at the base centre, front -Z.
-- After building, Village.activate(root) hands all prepared motion to the client (tag SP_Move).

local DreamTree = require(script.DreamTree)
local RocketPort = require(script.RocketPort)
local Market = require(script.Market)
local ClockTower = require(script.ClockTower)
local Props = require(script.Props)
local Cover = require(script.Cover)
local Shape = require(script.Shape)

local Village = {}

-- Landmark and set pieces
Village.dreamTree = DreamTree.build
Village.rocketPort = RocketPort.build
Village.marketStreet = Market.build
Village.bandstand = Market.bandstand
Village.stall = Market.stall
Village.clockTower = ClockTower.build

-- Props
Village.lantern = Props.lantern
Village.streetLamp = Props.streetLamp
Village.bench = Props.bench
Village.fence = Props.fence
Village.fenceBetween = Props.fenceBetween
Village.gate = Props.gate
Village.signpost = Props.signpost
Village.mailbox = Props.mailbox
Village.flowerTub = Props.flowerTub
Village.crates = Props.crates
Village.cart = Props.cart
Village.well = Props.well
Village.bridge = Props.bridge
Village.bridgeBetween = Props.bridgeBetween
Village.stones = Props.stones
Village.stonesBetween = Props.stonesBetween
Village.bunting = Props.bunting
Village.buntingBetween = Props.buntingBetween

-- Ground cover
Village.tuft = Cover.tuft
Village.flowers = Cover.flowers
Village.pebbles = Cover.pebbles
Village.mushrooms = Cover.mushrooms
Village.bush = Cover.bush
Village.scatter = Cover.scatter

Village.activate = Shape.activate

-- Gallery ----------------------------------------------------------------------

local LANDMARKS = {
	{ name = "Great Dream Tree", build = DreamTree.build, x = -128, high = 142 },
	{ name = "Bubble Clock Tower", build = ClockTower.build, x = -66, high = 54 },
	{ name = "Market Street", build = Market.build, x = -8, high = 30 },
	{ name = "Rocket Port", build = RocketPort.build, x = 82, high = 46 },
}

-- Labels belong to the gallery, never to the models.
local function label(parent: Instance, at: CFrame, text: string, size: number)
	local anchor = Instance.new("Part")
	anchor.Name = "Label"
	anchor.Size = Vector3.one
	anchor.CFrame = at
	anchor.Anchored = true
	anchor.CanCollide, anchor.CanQuery, anchor.CanTouch = false, false, false
	anchor.Transparency = 1
	local gui = Instance.new("BillboardGui")
	gui.Name = "LabelGui"
	gui.Size = UDim2.fromScale(size * 4, size)
	gui.LightInfluence = 0
	local line = Instance.new("TextLabel")
	line.Name = "Text"
	line.Size = UDim2.fromScale(1, 1)
	line.BackgroundTransparency = 1
	line.TextScaled = true
	line.TextColor3 = Shape.INK
	line.Text = text
	line.Parent = gui
	gui.Parent = anchor
	anchor.Parent = parent
end

-- Everything side by side around `at` (default: world origin), to be photographed from -Z.
-- Landmarks at z 60, props with their variants at z -21 .. -73, ground cover at z -86, a scattered patch beside it.
function Village.preview(parent: Instance, at: CFrame?): Folder
	local home = at or CFrame.identity
	local folder = Instance.new("Folder")
	folder.Name = "VillageGallery"
	folder.Parent = parent
	for _, item in LANDMARKS do
		item.build(folder, home * CFrame.new(item.x, 0, 60), { seed = 1 })
		label(folder, home * CFrame.new(item.x, item.high, 60), item.name, 6)
		task.wait()
	end
	for index, family in Props.FAMILIES do
		local x = (index - (#Props.FAMILIES + 1) / 2) * 19
		for variant = 1, family.variants do
			family.build(folder, home * CFrame.new(x, 0, -8 - variant * 13), { seed = variant, variant = variant })
		end
		label(folder, home * CFrame.new(x, 14, -8), family.name, 2.4)
	end
	for index, family in Cover.FAMILIES do
		for variant = 1, family.variants do
			family.build(folder, home * CFrame.new(-100 + index * 18 + variant * 5, 0, -86), { seed = variant, variant = variant })
		end
		label(folder, home * CFrame.new(-90 + index * 18, 6, -86), family.name, 2)
	end
	-- 40 x 40 patch. scatter works in world space, so the area is taken around the moved centre (turns are ignored).
	local middle = (home * CFrame.new(70, 0, -96)).Position
	local area = { x1 = middle.X - 20, x2 = middle.X + 20, z1 = middle.Z - 20, z2 = middle.Z + 20 }
	Cover.scatter(folder, area, 12, Random.new(7), function(_x: number, _z: number): (number?, Vector3?)
		return middle.Y, nil
	end)
	label(folder, home * CFrame.new(70, 8, -96), "scatter, density 12", 2)
	return folder
end

return table.freeze(Village)
