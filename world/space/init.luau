--!strict
-- All models of the Starsea. Edit mode only, like the other world modules: require(folder.space).preview(workspace).
-- Every builder: build(parent, at, options) -> Model. Placement, tags and logic are not in here.
-- Sizes, markers and part counts: docs/weltraum/modelle.md. Motion attributes: Forms.

local Kit = require(script.Parent.Kit)
local Asteroids = require(script.Asteroids)
local Backdrop = require(script.Backdrop)
local Beacons = require(script.Beacons)
local Course = require(script.Course)
local Drift = require(script.Drift)
local Forms = require(script.Forms)
local Globes = require(script.Globes)
local Moons = require(script.Moons)
local Nebula = require(script.Nebula)
local Rockets = require(script.Rockets)
local Signs = require(script.Signs)
local Station = require(script.Station)
local Whale = require(script.Whale)

local V = Vector3.new

local Space = {
	Asteroids = Asteroids,
	Backdrop = Backdrop,
	Beacons = Beacons,
	Course = Course,
	Drift = Drift,
	Forms = Forms,
	Globes = Globes,
	Moons = Moons,
	Nebula = Nebula,
	Rockets = Rockets,
	Signs = Signs,
	Station = Station,
	Whale = Whale,
}

local FONT = Font.new("rbxasset://fonts/families/FredokaOne.json")

-- Only in the gallery: a label that floats over a piece. The models themselves have no text.
local function label(parent: Instance, text: string, position: Vector3, size: number)
	local anchor = Forms.marker(parent, "Label_" .. text, CFrame.new(position))
	local gui = Instance.new("BillboardGui")
	gui.Name = "Label"
	gui.Size = UDim2.fromScale(size * 5, size)
	gui.LightInfluence = 0
	local line = Instance.new("TextLabel")
	line.Name = "Text"
	line.Size = UDim2.fromScale(1, 1)
	line.BackgroundTransparency = 1
	line.FontFace = FONT
	line.TextScaled = true
	line.TextColor3 = Kit.WHITE
	line.Text = text
	line.Parent = gui
	gui.Parent = anchor
end

-- Everything in rows, front to back, seen from -Z. Rows and their distance from `at`:
--   0 rockets, 90 small drift, 260 asteroids, 460 garden pieces and signs, 700 race, 1000 large drift, 1500 whale and station,
--   2100 moons, 2900 nebulae, 4000 backdrop, 6500 both globes with beacons.
-- `only` = names of rows, for a single picture. Returns the folder; destroy it when done.
export type PreviewOptions = { at: Vector3?, only: { string }? }
function Space.preview(parent: Instance, opts: PreviewOptions?): Folder
	local options: PreviewOptions = opts or {}
	local origin = options.at or V(0, 3000, 0)
	local folder = Kit.folder(parent, "SpaceGallery")

	-- Builds the pieces side by side around x 0. `lift` = height of the label over the middle.
	type Piece = { text: string, make: (row: Instance, at: CFrame) -> () }
	local function row(name: string, z: number, step: number, lift: number, textSize: number, pieces: { Piece })
		if options.only and not table.find(options.only :: { string }, name) then
			return
		end
		local home = Kit.folder(folder, name)
		for index, item in pieces do
			local position = origin + V(((#pieces + 1) / 2 - index) * step, 0, z) -- first piece at the viewer's left
			item.make(home, CFrame.new(position))
			label(home, item.text, position + V(0, lift, 0), textSize)
			task.wait()
		end
	end

	local rockets: { Piece } = {}
	for tier, name in { "0 Little Hopper", "1 Dune Skipper", "2 Star Jumper", "3 Aurora Express" } do
		table.insert(rockets, { text = name, make = function(home, at)
			Rockets.build(home, at, { tier = tier - 1, anchored = true })
		end })
	end
	row("Rockets", 0, 30, 19, 2.4, rockets)

	row("Finds", 90, 50, 30, 3, {
		{ text = "Capsule", make = function(home, at) Drift.capsule(home, at) end },
		{ text = "Shards", make = function(home, at) Drift.shards(home, at) end },
		{ text = "Toy Probe", make = function(home, at) Drift.probe(home, at) end },
		{ text = "Solar Sail", make = function(home, at) Drift.solarSail(home, at) end },
		{ text = "Lanterns", make = function(home, at) Drift.lanterns(home, at * CFrame.new(-26, 0, 0)) end },
	})

	local rocks: { Piece } = {}
	for index, shape in Asteroids.SHAPES do
		local dress = ({ "plain", "crystal", "candy", "garden" })[(index - 1) % 4 + 1]
		table.insert(rocks, { text = `{shape}, {dress}`, make = function(home, at)
			Asteroids.build(home, at, { shape = shape, size = "medium", dress = dress :: any, seed = index })
			Asteroids.build(home, at * CFrame.new(18, -36, -10), { shape = shape, size = "small", seed = index + 20 })
		end })
	end
	row("Asteroids", 260, 78, 46, 5, rocks)

	local signs: { Piece } = {}
	for _, kind in { "mushrooms", "bells", "lanternTree", "island" } do
		table.insert(signs, { text = kind, make = function(home, at)
			Asteroids.garden(home, at, { kind = kind :: any })
		end })
	end
	for _, icon in Signs.ICONS do
		table.insert(signs, { text = icon, make = function(home, at)
			Signs.build(home, at, { icon = icon :: any })
		end })
	end
	row("GardensAndSigns", 460, 66, 52, 5, signs)

	local race: { Piece } = {}
	for _, kind in { "start", "ring", "finish", "photo" } do
		table.insert(race, { text = kind, make = function(home, at)
			Course.build(home, at, { kind = kind :: any })
		end })
	end
	row("Race", 700, 130, 76, 8, race)

	row("LargeDrift", 1000, 260, 90, 10, {
		{ text = "Shoal", make = function(home, at) Drift.shoal(home, at) end },
		{ text = "Wormhole", make = function(home, at) Drift.wormhole(home, at) end },
		{ text = "Comet", make = function(home, at) Drift.comet(home, at * Forms.turn(0, -40, 0)) end },
		{ text = "Large Donut", make = function(home, at)
			Asteroids.build(home, at, { shape = "Donut", size = "large", dress = "garden" })
		end },
		{ text = "Aurora", make = function(home, at) Drift.aurora(home, at * CFrame.new(-140, 0, 0)) end },
	})
	row("WhaleAndStation", 1500, 420, 120, 18, {
		{ text = "Star Whale", make = function(home, at) Whale.build(home, at * Forms.turn(0, -35, 0)) end },
		{ text = "Pip Station", make = function(home, at) Station.build(home, at) end },
	})

	local moons: { Piece } = {}
	for _, kind in { "lumi", "pimpam", "crumb", "lost" } do
		table.insert(moons, { text = kind, make = function(home, at)
			Moons.build(home, at, { kind = kind :: any })
		end })
	end
	row("Moons", 2100, 380, 190, 24, moons)

	local clouds: { Piece } = {}
	for _, palette in { "rose", "teal", "violet" } do
		table.insert(clouds, { text = palette, make = function(home, at)
			Nebula.build(home, at, { palette = palette :: any })
		end })
	end
	row("Nebulae", 2900, 760, 190, 34, clouds)

	local far: { Piece } = {}
	for _, kind in Backdrop.KINDS do
		table.insert(far, { text = kind, make = function(home, at)
			Backdrop.build(home, at, { kind = kind :: any })
		end })
	end
	row("Backdrop", 4000, 820, 380, 50, far)

	local globes: { Piece } = {}
	for _, planet in { "pompom", "glimmer" } do
		table.insert(globes, { text = planet, make = function(home, at)
			Globes.build(home, at, { planet = planet })
			local color = if planet == "pompom" then Forms.POMPOM.base else Forms.GLIMMER.crystals[1]
			for siteId in Globes.SITES[planet] do
				local locked = siteId == "glimmer_lake" -- one of them shows the locked look
				Beacons.build(home, Globes.siteFrame(planet, at, siteId), { siteId = siteId, color = color, locked = locked })
			end
		end })
	end
	row("Globes", 6500, 2700, 1150, 120, globes)
	return folder
end

return Space
