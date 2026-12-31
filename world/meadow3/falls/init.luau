--!strict
-- Bubble Falls (northeast of Bubble Meadow): all builders in one table, and a gallery for screenshots.
-- Edit mode only. `at` = ground at the base centre, front is -Z. Description of every piece: docs/welt/meadow3/falls.md.
--
-- WORKED EXAMPLE gallery: the front row (z = 0) starts at x = 0 and runs to -X, that is from left to right for a camera at -Z.
-- A piece of width 20 after one that ended at x = -30 gets its middle at -30 - 6 - 10 = -46.

local Arches = require(script.Arches)
local Cliff = require(script.Cliff)
local Cover = require(script.Cover)
local Forms = require(script.Forms)
local Geysers = require(script.Geysers)
local Islands = require(script.Islands)
local Props = require(script.Props)
local Rocks = require(script.Rocks)
local Room = require(script.Room)
local TripleFalls = require(script.TripleFalls)
local Walks = require(script.Walks)
local Water = require(script.Water)

local v3 = Vector3.new

local Falls = {
	-- hero
	tripleFalls = TripleFalls.tripleFalls,
	cliffWall = Cliff.cliffWall,
	pillar = Cliff.pillar,
	vine = Cliff.vine,
	fall = Water.fall,
	plungePool = Water.plungePool,
	cascadeSteps = Water.cascadeSteps,
	brook = Water.brook,
	-- set pieces
	behindRoom = Room.behindRoom,
	geyser = Geysers.geyser,
	sinterTerrace = Geysers.sinterTerrace,
	geyserField = Geysers.field,
	island = Islands.island,
	arch = Arches.arch,
	archPair = Arches.archPair,
	-- ways
	cliffWalk = Walks.cliffWalk,
	ropeRailing = Walks.ropeRailing,
	lookoutDeck = Walks.lookoutDeck,
	vineBridge = Walks.vineBridge,
	-- families
	boulder = Rocks.boulder,
	pancakes = Rocks.pancakes,
	spire = Rocks.spire,
	ledgeSlab = Rocks.ledgeSlab,
	steppingStones = Rocks.steppingStones,
	pebbleBed = Rocks.pebbleBed,
	rockStairs = Rocks.rockStairs,
	crystalVein = Rocks.crystalVein,
	mossyCap = Rocks.mossyCap,
	overhang = Rocks.overhang,
	bubbleVent = Props.bubbleVent,
	springHead = Props.springHead,
	waterPlants = Props.waterPlants,
	bubbleCluster = Props.bubbleCluster,
	lampBubble = Props.lampBubble,
	rainbow = Props.rainbow,
	-- ground cover
	coverPiece = Cover.piece,
	scatter = Cover.scatter,
	COVER_KINDS = Cover.KINDS,
	COLORS = Forms.C,
	ROCK = Forms.ROCK,
}

-- The label is the name of a folder and an attribute on it. No text is built into the world.
local function shelfOf(root: Instance, name: string): Folder
	local folder = Forms.Kit.folder(root, name)
	folder:SetAttribute("Label", name)
	return folder
end

type Entry = { name: string, wide: number, lift: number?, build: (Instance, CFrame) -> () }

local function row(root: Instance, z: number, entries: { Entry })
	local x = 0
	for _, entry in entries do
		x -= entry.wide / 2
		entry.build(shelfOf(root, entry.name), CFrame.new(x, entry.lift or 0, z))
		x -= entry.wide / 2 + 6
	end
end

-- Lays everything out around the origin of `parent`: small pieces in front, set pieces behind, the hero at the back.
-- About 380 wide and 330 deep. Use an empty place, about 2,000 parts. Lifted pieces need no ground below them.
function Falls.preview(parent: Instance): Folder
	local root = Forms.Kit.folder(parent, "FallsPreview")

	local front: { Entry } = {}
	for _, family in Props.FAMILIES do
		table.insert(front, {
			name = family,
			wide = if family == "springHead" then 24 else 36,
			lift = if family == "bubbleCluster" then 4 else 0,
			build = function(folder, at)
				local make = (Props :: any)[family]
				for variant = 1, if family == "springHead" then 1 else 3 do
					local lift = if family == "lampBubble" and variant == 3 then 10 else 0
					local x = if family == "springHead" then 0 else (2 - variant) * 12
					make(folder, at * CFrame.new(x, lift, 0), { variant = variant, seed = variant })
				end
			end,
		})
	end
	table.insert(front, {
		name = "cover",
		wide = 60,
		build = function(folder, at)
			for index, kind in Cover.KINDS do
				Cover.piece(folder, kind, at * CFrame.new(27 - index * 6, 0, -8), 1.4, Random.new(index))
			end
			Cover.scatter(folder, { center = (at * CFrame.new(0, 0, 8)).Position, radiusX = 26, radiusZ = 9 }, 5, Random.new(4))
		end,
	})
	table.insert(front, {
		name = "lookoutDeck",
		wide = 18,
		lift = 12,
		build = function(folder, at)
			Walks.lookoutDeck(folder, at)
		end,
	})
	row(root, 0, front)

	local rocks: { Entry } = {}
	for index, family in Rocks.FAMILIES do
		local lifted = family == "ledgeSlab" or family == "overhang"
		table.insert(rocks, {
			name = family,
			wide = if lifted then 84 else 56,
			lift = if lifted then 12 else 0,
			build = function(folder, at)
				local make = (Rocks :: any)[family]
				local turn = if family == "rockStairs" then math.pi else 0 -- they climb away from the viewer
				for variant = 1, 3 do
					local step = if lifted then 27 else 18
					make(folder, at * CFrame.new((2 - variant) * step, 0, 0) * CFrame.Angles(0, turn, 0), { variant = variant, seed = index })
				end
			end,
		})
	end
	local half = table.move(rocks, 6, 10, 1, {} :: { Entry })
	row(root, 46, table.move(rocks, 1, 5, 1, {} :: { Entry }))
	row(root, 86, half)

	row(root, 150, {
		{
			name = "geysers",
			wide = 92,
			build = function(folder, at)
				for size = 1, 4 do
					Geysers.geyser(folder, at * CFrame.new(54 - size * 23, 0, 0), { size = size, seed = size })
				end
			end,
		},
		{
			name = "geyserField",
			wide = 82,
			build = function(folder, at)
				Geysers.field(folder, at)
			end,
		},
		{
			name = "behindRoom",
			wide = 48,
			build = function(folder, at)
				Room.behindRoom(folder, at)
			end,
		},
		{
			name = "islands",
			wide = 124,
			lift = 8,
			build = function(folder, at)
				for size = 1, 3 do
					Islands.island(folder, at * CFrame.new(({ 50, 20, -24 })[size], 0, 0), { size = size, seed = size })
				end
			end,
		},
	})

	row(root, 230, {
		{
			name = "cliffAndCascade",
			wide = 132,
			build = function(folder, at)
				local function spot(x: number, y: number, z: number): Vector3
					return (at * CFrame.new(x, y, z)).Position
				end
				Cliff.cliffWall(folder, { spot(64, 0, 6), spot(30, 0, 0), spot(-20, 0, 0), spot(-54, 0, 8) }, 42, Random.new(5), {
					calm = { { from = 40, to = 70 } },
				})
				Water.fall(folder, spot(10, 42.6, -3), spot(10, 1.6, -11), 18)
				Water.plungePool(folder, at * CFrame.new(10, 0, -20), 22, 14, {
					gaps = { { yaw = 0, width = 44 }, { yaw = 180, width = 100 } },
					rippleAt = v3(0, 0, 7),
				})
				Water.cascadeSteps(folder, spot(-60, 15, 4), spot(-60, 0.6, -20), 11)
			end,
		},
		{
			name = "archPair",
			wide = 156,
			build = function(folder, at)
				Arches.archPair(folder, at)
			end,
		},
		{
			name = "arch60",
			wide = 96,
			build = function(folder, at)
				Arches.arch(folder, at, { span = 60 })
			end,
		},
	})

	TripleFalls.tripleFalls(shelfOf(root, "tripleFalls"), CFrame.new(-190, 0, 330))
	return root
end

return Falls
