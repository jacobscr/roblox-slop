--!strict
-- Pompom Forest kit: every builder in one table. Edit mode only, needs Kit and MeadowPlan two folders up.
-- Pattern: build(parent, at, options) returns an anchored Model with its pivot on the ground in the middle of its foot.
-- Exceptions stand in docs/welt/meadow3/forest.md: bridges and tunnels take points, hanging things pivot at their hook,
-- decks, houses and the nest at their floor.

local Shape = require(script.Shape)
local GiantTree = require(script.GiantTree)
local Canopy = require(script.Canopy)
local RootTunnel = require(script.RootTunnel)
local RavineBridge = require(script.RavineBridge)
local GlowCave = require(script.GlowCave)
local Trees = require(script.Trees)
local Plants = require(script.Plants)
local Props = require(script.Props)
local Floor = require(script.Floor)

local Kit = Shape.Kit
local v3 = Vector3.new

local Forest = {}

-- Hero
Forest.canopyVillage = Canopy.village
Forest.giantTree = GiantTree.build
Forest.trunkAt = GiantTree.trunkAt
Forest.deck = Canopy.deck
Forest.ropeBridge = Canopy.ropeBridge
Forest.spiralStair = Canopy.spiralStair
Forest.treehouse = Canopy.treehouse
Forest.crowsNest = Canopy.crowsNest
Forest.lanternString = Canopy.lanternString
Forest.lift = Canopy.lift
Forest.zipPost = Canopy.zipPost
-- Set pieces
Forest.rootArch = RootTunnel.rootArch
Forest.rootGateway = RootTunnel.rootGateway
Forest.rootTunnel = RootTunnel.rootTunnel
Forest.anchorTower = RavineBridge.anchorTower
Forest.ravineBridge = RavineBridge.ravineBridge
Forest.hollowLog = RavineBridge.hollowLog
Forest.glowCave = GlowCave.glowCave
Forest.glowCluster = GlowCave.glowCluster
Forest.sapCrystals = GlowCave.sapCrystals
Forest.hangingVines = GlowCave.hangingVines
Forest.poolRim = GlowCave.poolRim
Forest.spotDisc = GlowCave.spotDisc
Forest.entranceArch = GlowCave.entranceArch
-- Families
Forest.tree = Trees.build
Forest.sapling = Trees.sapling
Forest.bush = Plants.bush
Forest.fern = Plants.fern
Forest.vine = Plants.vine
Forest.giantLeaf = Plants.giantLeaf
Forest.toadstool = Plants.toadstool
Forest.berryShrub = Plants.berryShrub
Forest.log = Props.log
Forest.stump = Props.stump
Forest.mossStone = Props.mossStone
Forest.palNest = Props.palNest
Forest.swing = Props.swing
Forest.hammock = Props.hammock
-- Ground
Forest.tuft = Floor.tuft
Forest.clover = Floor.clover
Forest.fluff = Floor.fluff
Forest.twig = Floor.twig
Forest.mushroom = Floor.mushroom
Forest.scatter = Floor.scatter
-- Colours and helpers
Forest.palettes = Shape.PALETTES
Forest.countParts = Shape.count

-- Gallery ------------------------------------------------------------------------------

-- Floating name with the number of parts. Only the gallery has text.
local function label(parent: Instance, text: string, at: Vector3)
	local holder = Kit.carrier(parent, "Label", CFrame.new(at))
	local gui = Instance.new("BillboardGui")
	gui.Name = "LabelGui"
	gui.Size = UDim2.new(0, 190, 0, 26)
	gui.AlwaysOnTop = true
	gui.MaxDistance = 700
	local line = Instance.new("TextLabel")
	line.Name = "Line"
	line.Size = UDim2.fromScale(1, 1)
	line.BackgroundTransparency = 1
	line.TextScaled = true
	line.TextColor3 = Kit.INK
	line.TextStrokeColor3 = Kit.WHITE
	line.TextStrokeTransparency = 0.2
	line.Text = text
	line.Parent = gui
	gui.Parent = holder
end

-- Lays everything out in rows along X, the fronts look to -Z. Returns the folder; stands at `origin`.
-- Row 1 (z 0): props and plants, row 2 (z 45): trees near and far, row 3 (z 105): set pieces, row 4 (z 220): the village.
function Forest.preview(parent: Instance, origin: Vector3?): Folder
	local folder = Kit.folder(parent, "ForestPreview")
	local base = CFrame.new(origin or Vector3.zero)

	local function show(name: string, x: number, z: number, high: number, build: (at: CFrame) -> Instance)
		local made = build(base * CFrame.new(x, 0, z))
		label(folder, `{name} ({Shape.count(made)})`, base * v3(x, high, z))
	end

	type Small = { name: string, make: (parent: Instance, at: CFrame, options: any) -> Model, step: number, lift: number? }
	local smalls: { Small } = {
		{ name = "Sapling", make = Trees.sapling, step = 8 },
		{ name = "Bush", make = Plants.bush, step = 11 },
		{ name = "Fern", make = Plants.fern, step = 11 },
		{ name = "BerryShrub", make = Plants.berryShrub, step = 9 },
		{ name = "Toadstool", make = Plants.toadstool, step = 12 },
		{ name = "GiantLeaf", make = Plants.giantLeaf, step = 17 },
		{ name = "Log", make = Props.log, step = 18 },
		{ name = "Stump", make = Props.stump, step = 13 },
		{ name = "MossStone", make = Props.mossStone, step = 14 },
		{ name = "PalNest", make = Props.palNest, step = 9, lift = 9 },
		{ name = "Swing", make = Props.swing, step = 17 },
		{ name = "Hammock", make = Props.hammock, step = 21 },
	}
	local x = 0
	for _, item in smalls do
		for variant = 1, 3 do
			x += item.step / 2
			local hangs = item.name == "PalNest" and variant == 2
			show(`{item.name} {variant}`, x, 0, 14, function(at: CFrame): Instance
				return item.make(folder, if hangs then at * CFrame.new(0, item.lift or 0, 0) else at, { variant = variant, seed = variant })
			end)
			x += item.step / 2
		end
	end
	for variant = 1, 3 do
		x += 9
		show(`Vine {variant}`, x, 0, 14, function(at: CFrame): Instance
			return Plants.vine(folder, at * CFrame.new(0, 11, 0), 10, { variant = variant, seed = variant })
		end)
	end
	local width = x

	x = 0
	for index, kind in Trees.KINDS do
		local colors = Shape.PALETTES[({ "pink", "lilac", "berry", "blush" })[index]]
		for variant = 1, 3 do
			x += 24
			show(`{kind} {variant}`, x, 45, 34, function(at: CFrame): Instance
				return Trees.build(folder, at, { kind = kind, variant = variant, palette = colors, seed = variant })
			end)
		end
		x += 24
		show(`{kind} far`, x, 45, 34, function(at: CFrame): Instance
			return Trees.build(folder, at, { kind = kind, variant = 1, palette = colors, far = true, seed = 1 })
		end)
	end
	Floor.scatter(folder, { x1 = base.X + 12, x2 = base.X + width, z1 = base.Z + 18, z2 = base.Z + 30 }, 24, Random.new(4), function(): number?
		return base.Y
	end)

	show("RootArch", 20, 105, 22, function(at: CFrame): Instance
		return RootTunnel.rootArch(folder, at)
	end)
	show("RootGateway", 56, 105, 28, function(at: CFrame): Instance
		return RootTunnel.rootGateway(folder, at)
	end)
	show("RootTunnel", 94, 105, 24, function(at: CFrame): Instance
		return RootTunnel.rootTunnel(folder, { at.Position, at * v3(9, 0, 18), at * v3(5, 0, 38) })
	end)
	show("HollowLog", 130, 125, 24, function(at: CFrame): Instance
		return RavineBridge.hollowLog(folder, at * CFrame.new(0, 5, 0))
	end)
	show("RavineBridge", 200, 125, 28, function(at: CFrame): Instance
		return RavineBridge.ravineBridge(folder, at * v3(-35, 7, 0), at * v3(35, 7, 0))
	end)
	show("GlowMushroomCave", 280, 125, 30, function(at: CFrame): Instance
		return GlowCave.glowCave(folder, at)
	end)
	show("GiantTree", 350, 125, 122, function(at: CFrame): Instance
		return GiantTree.build(folder, at)
	end)
	show("GiantTree far", 420, 125, 122, function(at: CFrame): Instance
		return GiantTree.build(folder, at, { far = true })
	end)
	show("CanopyVillage", 220, 235, 130, function(at: CFrame): Instance
		return Canopy.village(folder, at)
	end)
	return folder
end

return table.freeze(Forest)
