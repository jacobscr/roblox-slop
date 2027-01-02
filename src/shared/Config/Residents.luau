--!strict
-- The robots who stay at their place of work: build and paint, what they do all day, what they say and their small
-- quest. Data only, a new site is a new block in this list. Their place is a part tagged "Resident" with the
-- attribute ResidentId; the front (-Z) of that part is where they look.
-- Lines are at most 12 words. Hints must stay true: check Aliens and Conditions when those change.
-- The ids are in the saves of the players and never change, even if the name does.

local Freeze = require(script.Parent.Parent.Freeze)
local Robots = require(script.Parent.Robots)
local SpaceZones = require(script.Parent.SpaceZones)

-- How each of them looks: client/Util/BotModel.pose.
export type Activity = "water" | "scan" | "look" | "repair"

-- kind: "catch" N of `species`, "spot" N aliens at `spot`, "item" find the QuestItem with this quest's id,
-- "shards" collect N star shards, "discover" find N hidden catch spots of the site.
export type QuestKind = "catch" | "spot" | "item" | "shards" | "discover"
export type ResidentQuest = {
	id: string,
	kind: QuestKind,
	goal: number,
	species: string?,
	spot: string?,
	places: number?, -- "item": number of QuestItem places, one is used per day
	daily: boolean, -- can be done again on the next UTC day
	stardust: number, -- multiplied by Economy.worldMult
	treat: string?,
	treatCount: number,
	ask: string, -- when offered
	short: string, -- for the quest tracker
	thanks: string, -- when done
}

export type ResidentDef = {
	id: string,
	site: string,
	name: string,
	robot: Robots.Look,
	activity: Activity,
	lines: { string }, -- said when somebody comes close
	hint: string,
	quest: ResidentQuest,
}

local list: { ResidentDef } = {
	{
		id = "sprinkles",
		site = "pompom_meadow",
		name = "Trellis",
		robot = Robots.look("gardener", 1, 0.5),
		activity = "water",
		lines = { "These beds were bare rock once.", "Mind the seedlings. They grow slowly.", "Every plant here has a number. And a name." },
		hint = "Noctulip opens at night, up at the Mushroom Ring.",
		quest = {
			id = "sprinkles_blumsy",
			kind = "catch",
			goal = 3,
			species = "blumsy",
			daily = true,
			stardust = 80,
			treat = "star_candy",
			treatCount = 1,
			ask = "Blumsy carry the best pollen. Can you catch 3?",
			short = "Catch 3 Blumsy for Trellis",
			thanks = "Good pollen. The next bed will bloom. Thank you.",
		},
	},
	{
		id = "captain_gill",
		site = "pompom_meadow",
		name = "Sluice",
		robot = Robots.look("warden", 2, 0.65),
		activity = "look",
		lines = { "Water level is normal. I checked twice.", "Best view of the whole lake.", "Rust is the only thing I fear." },
		hint = "Pearlo is hard to find. It loves ponds and dark, wet caves.",
		quest = {
			id = "gill_pond",
			kind = "spot",
			goal = 5,
			spot = "meadow_pond",
			daily = true,
			stardust = 70,
			treat = "speedy_snack",
			treatCount = 2,
			ask = "I count what lives here. Catch 5 at Still Pond.",
			short = "Catch 5 aliens at Still Pond",
			thanks = "Five. The pond is healthy. Good work.",
		},
	},
	{
		id = "snorri",
		site = "pompom_meadow",
		name = "Pallet",
		robot = Robots.look("carrier", 3, 0.75),
		activity = "look",
		lines = { "My freight list says three. I count two.", "I cannot leave. The list is not complete.", "The big tree hums. Or is that me?" },
		hint = "Solmellow is very shy. Bring a Moon Cake for luck!",
		quest = {
			id = "snorri_pillow",
			kind = "item",
			goal = 1,
			places = 3,
			daily = true,
			stardust = 60,
			treat = "moon_cake",
			treatCount = 1,
			ask = "I lost a crate! It must be in the forest.",
			short = "Find Pallet's crate in the forest",
			thanks = "List complete. What a beautiful word.",
		},
	},
	{
		id = "dot",
		site = "pompom_meadow",
		name = "Tally",
		robot = Robots.look("trader", 2, 0.4),
		activity = "look",
		lines = { "Everything has a price. Advice is free.", "Fair scales. I calibrate them every morning.", "Bubble Rain is good for business." },
		hint = "In Bubble Rain, look out for Bubbly aliens!",
		quest = {
			id = "dot_shards",
			kind = "shards",
			goal = 30,
			daily = true,
			stardust = 60,
			treat = "speedy_snack",
			treatCount = 1,
			ask = "I want to see real work. Collect 30 star shards.",
			short = "Collect 30 star shards for Tally",
			thanks = "Thirty. Counted, weighed, paid.",
		},
	},
	{
		id = "professor_cap",
		site = "pompom_meadow",
		name = "Vernier",
		robot = Robots.look("surveyor", 1, 0.35),
		activity = "scan",
		lines = { "Measure twice. Then measure again.", "Yesterday this hill was two millimeters lower.", "From up here I see everything. Almost." },
		hint = "Something dark visits the Pink Dunes at night...",
		quest = {
			id = "cap_hidden",
			kind = "discover",
			goal = 1,
			daily = false,
			stardust = 150,
			treat = "moon_cake",
			treatCount = 2,
			ask = "My map has a blank spot. Find a hidden catch spot!",
			short = "Discover a hidden catch spot",
			thanks = "Remarkable. My map is a little less empty.",
		},
	},
	{
		id = "echo",
		site = "pompom_meadow",
		name = "Sonar",
		robot = Robots.look("warden", 3, 0.55),
		activity = "look",
		lines = { "One ping, four echoes. All is well.", "The cave answers. Always my own words.", "Drip. Drop. I log every drop." },
		hint = "Cast your bubble right here. This grotto is a catch spot!",
		quest = {
			id = "echo_wadlo",
			kind = "catch",
			goal = 4,
			species = "wadlo",
			daily = true,
			stardust = 60,
			treat = "star_candy",
			treatCount = 1,
			ask = "I study how Wadlo sound in caves. Catch 4.",
			short = "Catch 4 Wadlo for Sonar",
			thanks = "Four voices on record. Thank you... thank you.",
		},
	},
}

for _, def in SpaceZones.residents do
	table.insert(list, def :: ResidentDef)
end

local byId: { [string]: ResidentDef } = {}
local byQuest: { [string]: ResidentDef } = {}
for _, def in list do
	byId[def.id] = def
	byQuest[def.quest.id] = def
end

return Freeze.deep({
	tag = "Resident",
	itemTag = "QuestItem",
	list = list,
	byId = byId,
	byQuest = byQuest,
	talkRange = 20, -- studs the server accepts for accepting and handing in
	promptRange = 9,
	itemReach = 16, -- studs the server accepts for picking up a quest item
	itemPickup = 4.5,
})
