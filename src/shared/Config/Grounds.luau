--!strict
-- Catching in large areas, like the water in Fisch: habitats, reach, traces and the bonus for a fresh ground.
-- The areas themselves stand in the world (folders with the tag CatchGround, docs/integration/fanggruende.md); which species lives
-- where is written down only in Config/Aliens (`habitats`). Times are seconds, distances studs, luck fractions.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)

local rgb = Color3.fromRGB

-- In the order of the alien book.
local habitats: { Types.HabitatDef } = {
	{ id = "meadow_grass", key = "meadow", site = "pompom_meadow", name = "Tall Grass", cover = "grass", color = rgb(126, 156, 84) },
	{ id = "meadow_fields", key = "fields", site = "pompom_meadow", name = "Blossom Fields", cover = "grass", color = rgb(190, 160, 84) },
	{ id = "meadow_forest", key = "forest", site = "pompom_meadow", name = "Forest Floor", cover = "leaves", color = rgb(74, 116, 82) },
	{ id = "meadow_canopy", key = "canopy", site = "pompom_meadow", name = "Under the Treetops", cover = "leaves", color = rgb(150, 118, 156) },
	{ id = "meadow_lake", key = "lake", site = "pompom_meadow", name = "Lake and Reeds", cover = "water", color = rgb(78, 140, 150) },
	{ id = "meadow_brook", key = "brook", site = "pompom_meadow", name = "Brook and Falls", cover = "water", color = rgb(104, 160, 176) },
	{ id = "meadow_scree", key = "scree", site = "pompom_meadow", name = "High Scree", cover = "stone", color = rgb(150, 140, 126) },
	{ id = "meadow_cave", key = "cave", site = "pompom_meadow", name = "Caves", cover = "spores", color = rgb(84, 176, 166) },
	{ id = "dunes_sand", key = "sand", site = "pompom_dunes", name = "Soft Sand", cover = "sand", color = rgb(196, 138, 104) },
	{ id = "dunes_grass", key = "grass", site = "pompom_dunes", name = "Dry Grass", cover = "grass", color = rgb(196, 172, 104) },
	{ id = "dunes_sentinel", key = "sentinel", site = "pompom_dunes", name = "Sentinel Woods", cover = "leaves", color = rgb(112, 140, 104) },
	{ id = "dunes_scree", key = "scree", site = "pompom_dunes", name = "Hoodoo Scree", cover = "stone", color = rgb(86, 80, 84) },
	{ id = "dunes_canyon", key = "canyon", site = "pompom_dunes", name = "Canyon Floor", cover = "leaves", color = rgb(104, 140, 92) },
	{ id = "dunes_oasis_water", key = "oasis", site = "pompom_dunes", name = "Oasis Water", cover = "water", color = rgb(70, 134, 138) },
	{ id = "dunes_salt", key = "salt", site = "pompom_dunes", name = "Salt Lake", cover = "water", color = rgb(170, 200, 204) },
	{ id = "dunes_cave", key = "cave", site = "pompom_dunes", name = "Caves", cover = "spores", color = rgb(112, 196, 190) },
	{ id = "hollow_shard", key = "shard", site = "glimmer_hollow", name = "Shard Field", cover = "stone", color = rgb(96, 176, 180) },
	{ id = "hollow_fern", key = "fern", site = "glimmer_hollow", name = "Blue Fern", cover = "leaves", color = rgb(78, 146, 150) },
	{ id = "hollow_shade", key = "shade", site = "glimmer_hollow", name = "Mushroom Shade", cover = "spores", color = rgb(132, 214, 190) },
	{ id = "hollow_scree", key = "scree", site = "glimmer_hollow", name = "Slate Scree", cover = "stone", color = rgb(122, 124, 132) },
	{ id = "hollow_pool", key = "pool", site = "glimmer_hollow", name = "Pool Edge", cover = "water", color = rgb(60, 140, 152) },
	{ id = "hollow_grotto", key = "cave", site = "glimmer_hollow", name = "Caves", cover = "spores", color = rgb(112, 196, 190) },
}

local byId: { [string]: Types.HabitatDef } = {}
for _, def in habitats do
	byId[def.id] = def
end

return Freeze.deep({
	habitats = { list = habitats, byId = byId },

	-- Attributes of a tagged part; docs/TECHNIK.md, section 7.
	tag = "CatchGround",
	attributes = { ground = "GroundId", habitat = "HabitatId", title = "Title", outline = "Outline", minY = "MinY", maxY = "MaxY", priority = "Priority" },

	word = "ground", -- sent to Catch.Begin instead of a spot id: "wherever this direction leads"

	reach = 30, -- from the player to where the treat lands
	reachSlack = 4, -- the server sees the player a little later than the player does
	ahead = 14, -- thrown this far when standing inside
	inward = 5, -- thrown this far past the edge when standing outside
	margin = 1.5, -- never lands closer to the edge than this, if the ground is wide enough
	height = 14, -- how far above or below the cover the player may stand
	headroom = 3, -- rays for the surface start this far above MaxY; a cave has to be higher than that
	snap = 7, -- a throw that passes a trace this closely goes to the trace
	holdSlack = 8, -- walking this much further than `reach` ends an open catch

	fresh = {
		pause = 300, -- without a catch there
		catches = 3,
		luck = 0.10,
	},

	trace = {
		min = 5, -- at once on a site, never two in one ground
		max = 8,
		perGrounds = 4, -- one trace for so many grounds, within min and max
		duration = 120,
		catches = 3, -- by all players together
		luck = 0.20,
		lure = 0.5, -- share of the normal waiting time
		margin = 4, -- from the edge of the ground
		clear = 24, -- between two traces
		tries = 12,
	},

	-- What the scanner shows in a ground, by its tier: who lives here is free, who is out right now and the way to a trace are not.
	scanner = { awake = 1, trace = 2 },

	-- What tools/check_grounds.luau and Logic/GroundCheck want to see on a site (docs/KONZEPT.md, section 14).
	plan = {
		countMin = 20,
		countMax = 36, -- Bubble Meadow has 33, Jacob wants really many
		shareMin = 0.35, -- of the ground one can walk on
		shareMax = 0.45,
		wayMax = 60, -- from a point of a way to the nearest ground ...
		wayShare = 0.95, -- ... for so many of them; the rest are roads through rock, where cover would have no reason
		sizeMin = 17, -- the narrow side; the pond and the ledge are no wider
		sizeMax = 120, -- the long side
	},
})
