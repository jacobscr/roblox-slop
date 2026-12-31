--!strict
-- Mushroom Hill (west): all builders of the district and a gallery. Documentation: docs/welt/meadow3/hill.md.
--
--   local Hill = require(world.meadow3.hill)
--   Hill.builders.king(parent, CFrame.new(x, y, z), { seed = 1 })
-- Everything takes world frames (parent, at, options) and returns an anchored Model whose pivot is on the ground.
-- Exceptions work between two points: shelfStair, sporeChain, bridge, fence. Slide pieces also return their lower end.

local World = script.Parent.Parent
local Kit = require(World.Kit)

local Shapes = require(script.Shapes)
local KingMushroom = require(script.KingMushroom)
local ShelfStair = require(script.ShelfStair)
local SporeCave = require(script.SporeCave)
local SporeIslands = require(script.SporeIslands)
local Mushrooms = require(script.Mushrooms)
local MushroomHouses = require(script.MushroomHouses)
local Props = require(script.Props)
local SlidePieces = require(script.SlidePieces)
local GroundCover = require(script.GroundCover)

local v3 = Vector3.new

local Hill = {}

Hill.builders = {
	-- hero
	king = KingMushroom.build,
	-- set pieces
	shelfStair = ShelfStair.build, -- (parent, from, to, seed, options)
	shelf = ShelfStair.shelf,
	cave = SporeCave.build,
	crystals = SporeCave.cluster,
	sporeLamp = SporeCave.sporeLamp,
	crystalArch = SporeCave.arch,
	stalagmites = SporeCave.stalagmites, -- hanging = true: stalactites
	poolRim = SporeCave.poolRim,
	spotDisc = SporeCave.spotDisc,
	throneNook = SporeCave.throneNook,
	island = SporeIslands.build,
	spore = SporeIslands.spore,
	sporeChain = SporeIslands.chain, -- (parent, from, to, seed)
	-- families
	mushroom = Mushrooms.build, -- options.species, see Mushrooms.SPECIES
	fence = Mushrooms.fence, -- (parent, points, options)
	house = MushroomHouses.build,
	-- props
	sporePuff = Props.sporePuff,
	snailShell = Props.snailShell,
	mossRock = Props.mossRock,
	signpost = Props.signpost,
	bridge = Props.bridge, -- (parent, from, to, options)
	bench = Props.bench,
	picnic = Props.picnic,
	slideStraight = SlidePieces.straight,
	slideBank = SlidePieces.bank,
	slideTunnel = SlidePieces.tunnel,
	slidePool = SlidePieces.pool,
	slideRun = SlidePieces.run, -- (parent, at, pieces)
	-- ground
	cover = GroundCover.build,
	scatter = GroundCover.scatter, -- (parent, area, density, seed, heightAt, options)
}
Hill.SPECIES = Mushrooms.SPECIES
Hill.HOUSES = MushroomHouses.DESIGNS
Hill.COVER = GroundCover.KINDS
Hill.TONES = Shapes.TONE_ORDER

-- Gallery ------------------------------------------------------------------------

-- The only text in this folder: a label above each piece, for screenshots only. Never call this for the real place.
local function label(parent: Instance, text: string, position: Vector3)
	local carrier = Kit.carrier(parent, "Label", CFrame.new(position))
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(170, 34)
	gui.AlwaysOnTop = true
	gui.MaxDistance = 700
	local line = Instance.new("TextLabel")
	line.Size = UDim2.fromScale(1, 1)
	line.BackgroundTransparency = 1
	line.TextScaled = true
	line.TextColor3 = Kit.INK
	line.Text = text
	line.Parent = gui
	gui.Parent = carrier
end

export type PreviewStats = { [string]: number }

-- Lays everything out in rows along +X, the front of all pieces looks to -Z. `at` = left front corner of the gallery.
-- Returns the folder and the measured part count of every piece.
--   row z 0    ground cover, props          row z 40   mushrooms S, M, L, far
--   row z 90   houses, umbrella, slides     row z 170  cave pieces, stairs on a dummy cliff
--   row z 290  cave dressing, islands, King Mushroom
function Hill.preview(parent: Instance, at: CFrame?): (Folder, PreviewStats)
	local origin = at or CFrame.identity
	local folder = Kit.folder(parent, "HillGallery")
	local stats: PreviewStats = {}
	local function put(name: string, x: number, z: number, high: number, build: (CFrame) -> Instance)
		local made = build(origin * CFrame.new(x, 0, z))
		stats[name] = Shapes.count(made)
		label(folder, `{name} ({stats[name]})`, (origin * CFrame.new(x, high, z)).Position)
	end
	local b = Hill.builders

	-- Row 1
	for index, kind in GroundCover.KINDS do
		put(kind, index * 6, 0, 5, function(frame: CFrame): Instance
			return b.cover(folder, frame, { kind = kind, scale = 1.3, seed = index })
		end)
	end
	local small: { { name: string, build: (CFrame) -> Instance } } = {
		{ name = "sporePuff", build = function(f: CFrame): Instance return b.sporePuff(folder, f, { seed = 2 }) end },
		{ name = "snailShell", build = function(f: CFrame): Instance return b.snailShell(folder, f) end },
		{ name = "mossRock", build = function(f: CFrame): Instance return b.mossRock(folder, f, { seed = 3 }) end },
		{ name = "signpost", build = function(f: CFrame): Instance return b.signpost(folder, f) end },
		{ name = "bench", build = function(f: CFrame): Instance return b.bench(folder, f) end },
		{ name = "picnic", build = function(f: CFrame): Instance return b.picnic(folder, f) end },
		{ name = "bridge", build = function(f: CFrame): Instance
			return b.bridge(folder, (f * CFrame.new(-7, 0.8, 0)).Position, (f * CFrame.new(7, 0.8, 0)).Position)
		end },
	}
	for index, item in small do
		put(item.name, 50 + index * 13, 0, 10, item.build)
	end

	-- Row 2: small, medium, large behind each other, the far version last
	for index, species in Mushrooms.SPECIES do
		if species ~= "umbrella" then
			local x = index * 14
			for step, size in { "S", "M", "L" } do
				local name = if size == "M" then species else `{species} {size}`
				put(name, x, 30 + step * 11, 20, function(frame: CFrame): Instance
					return b.mushroom(folder, frame, { species = species, size = size :: any, variant = step, seed = index * 10 + step })
				end)
			end
			put(species .. " far", x, 76, 12, function(frame: CFrame): Instance
				return b.mushroom(folder, frame, { species = species, far = true, variant = 2, seed = index })
			end)
		end
	end

	-- Row 3
	for index, design in MushroomHouses.DESIGNS do
		put(design, index * 32 - 12, 110, 34, function(frame: CFrame): Instance
			return b.house(folder, frame, { design = design :: any, seed = index })
		end)
	end
	put("umbrella", 122, 112, 38, function(frame: CFrame): Instance
		return b.mushroom(folder, frame, { species = "umbrella", variant = 1, seed = 5 })
	end)
	put("slide run", 200, 130, 36, function(frame: CFrame): Instance
		local run = b.slideRun(folder, frame * CFrame.new(0, 25.5, 0), {
			{ kind = "straight" }, { kind = "bank" }, { kind = "tunnel" }, { kind = "pool" },
		})
		return run
	end)

	-- Row 4
	for index = 1, #SporeCave.CLUSTERS do
		put("crystals " .. SporeCave.CLUSTERS[index], index * 14, 180, 14, function(frame: CFrame): Instance
			return b.crystals(folder, frame, { shape = index, seed = index })
		end)
	end
	put("spore lamp", 84, 180, 11, function(frame: CFrame): Instance
		return b.sporeLamp(folder, frame)
	end)
	put("crystal arch", 106, 180, 27, function(frame: CFrame): Instance
		return b.crystalArch(folder, frame, { seed = 1 })
	end)
	put("throne nook", 134, 180, 18, function(frame: CFrame): Instance
		return b.throneNook(folder, frame)
	end)
	put("pool rim", 162, 180, 6, function(frame: CFrame): Instance
		return b.poolRim(folder, frame)
	end)
	put("spot disc", 190, 180, 6, function(frame: CFrame): Instance
		return b.spotDisc(folder, frame)
	end)
	put("stalagmites", 212, 180, 13, function(frame: CFrame): Instance
		return b.stalagmites(folder, frame, { seed = 4 })
	end)
	-- A plain cliff behind the stairs shows how the shelves sit in the rock.
	local cliff = Kit.part(folder, "DummyCliff", "Block", v3(120, 50, 4), origin * CFrame.new(290, 25, 182), Shapes.ROCK, Shapes.SOLID)
	cliff.CanQuery = false
	put("cap stair steep", 260, 180, 56, function(frame: CFrame): Instance
		return b.shelfStair(folder, frame.Position, (frame * CFrame.new(0, 45, 0)).Position, 3, { wall = -frame.LookVector })
	end)
	put("cap stair gentle", 290, 180, 34, function(frame: CFrame): Instance
		return b.shelfStair(folder, frame.Position, (frame * CFrame.new(52, 20, 0)).Position, 3, { wall = -frame.LookVector })
	end)

	-- Row 5
	put("cave dressing", 34, 300, 34, function(frame: CFrame): Instance
		return b.cave(folder, frame, { seed = 4 })
	end)
	for index, size in { "S", "M", "L" } do
		local x = ({ 88, 124, 172 })[index]
		put("island " .. size, x, 300, 72, function(frame: CFrame): Instance
			return b.island(folder, frame * CFrame.new(0, 40, 0), { size = size :: any, seed = index })
		end)
	end
	put("spore chain", 105, 300, 48, function(frame: CFrame): Instance
		return b.sporeChain(folder, (frame * CFrame.new(-8, 40, 0)).Position, (frame * CFrame.new(5, 41, 0)).Position, 2)
	end)
	put("King Mushroom", 262, 300, 92, function(frame: CFrame): Instance
		return b.king(folder, frame, { seed = 3 })
	end)
	return folder, stats
end

return table.freeze(Hill)
