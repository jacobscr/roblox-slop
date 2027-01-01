--!strict
-- The friendly inhabitants of each site: look, what they do all day, what they say and their small quest.
-- Data only, a new site is a new block in this list. Their place is a part tagged "Resident" with the
-- attribute ResidentId; the front (-Z) of that part is where they look.
-- Lines are at most 12 words. Hints must stay true: check Aliens and Conditions when those change.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)
local SpaceZones = require(script.Parent.SpaceZones)

export type Activity = "water" | "nap" | "dance" | "fish" | "stargaze" | "hum"
export type Prop = "can" | "rod" | "telescope" | "nightcap" | "maracas" | "none"

export type RobotLook = { shell: Color3, trim: Color3, light: Color3, height: number }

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
	robot: RobotLook?, -- exactly one of robot and alien
	alien: Types.Look?,
	activity: Activity,
	prop: Prop,
	lines: { string }, -- said when somebody comes close
	hint: string,
	quest: ResidentQuest,
}

local rgb = Color3.fromRGB

local list: { ResidentDef } = {
	{
		id = "sprinkles",
		site = "pompom_meadow",
		name = "Sprinkles",
		robot = { shell = rgb(150, 226, 176), trim = rgb(255, 226, 140), light = rgb(90, 200, 180), height = 5.4 },
		activity = "water",
		prop = "can",
		lines = { "Drink up, little flowers!", "Mind the seedlings, please!", "Every flower here has a name." },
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
			ask = "Blumsy tripped over my flowers! Can you catch 3?",
			short = "Catch 3 Blumsy for Sprinkles",
			thanks = "My flowers can stand up again. Thank you!",
		},
	},
	{
		id = "captain_gill",
		site = "pompom_meadow",
		name = "Captain Gill",
		alien = {
			beast = "pearlo",
			body = "shell",
			primary = rgb(92, 150, 214),
			secondary = rgb(255, 226, 196),
			accent = rgb(255, 122, 120),
			eyes = { count = 2, size = 0.27, style = "round" },
			extras = { "scarf", "fin" },
			scale = 3.6,
			motion = "wobble",
			cute = true,
		},
		activity = "fish",
		prop = "rod",
		lines = { "Shh... something is nibbling!", "Best view of the whole lake.", "I only catch old boots. I love it!" },
		hint = "Pearlo is Epic. It loves ponds and dark, wet caves.",
		quest = {
			id = "gill_pond",
			kind = "spot",
			goal = 5,
			spot = "meadow_pond",
			daily = true,
			stardust = 70,
			treat = "speedy_snack",
			treatCount = 2,
			ask = "Show me how it's done! Catch 5 at Bubble Pond.",
			short = "Catch 5 aliens at Bubble Pond",
			thanks = "Five! You are a natural, sailor!",
		},
	},
	{
		id = "snorri",
		site = "pompom_meadow",
		name = "Snorri",
		alien = {
			beast = "tuftle",
			body = "bean",
			primary = rgb(188, 160, 232),
			secondary = rgb(240, 226, 255),
			accent = rgb(255, 176, 196),
			eyes = { count = 2, size = 0.28, style = "sleepy" },
			extras = { "ears", "tail" },
			scale = 3.8,
			motion = "wobble",
			cute = true,
		},
		activity = "nap",
		prop = "nightcap",
		lines = { "Zzz... five more minutes...", "The big tree hums me to sleep.", "Yawn... is it morning yet?" },
		hint = "Solmellow is Legendary. Bring a Moon Cake for luck!",
		quest = {
			id = "snorri_pillow",
			kind = "item",
			goal = 1,
			places = 3,
			daily = true,
			stardust = 60,
			treat = "moon_cake",
			treatCount = 1,
			ask = "My pillow rolled away! It must be in the forest.",
			short = "Find Snorri's pillow in the forest",
			thanks = "So soft! Now I can nap again.",
		},
	},
	{
		id = "dot",
		site = "pompom_meadow",
		name = "Dot",
		alien = {
			beast = "blumsy",
			body = "star",
			primary = rgb(255, 160, 196),
			secondary = rgb(255, 236, 246),
			accent = rgb(130, 224, 236),
			eyes = { count = 2, size = 0.28, style = "sparkle" },
			extras = { "antenna" },
			scale = 3.4,
			motion = "bounce",
			cute = true,
		},
		activity = "dance",
		prop = "maracas",
		lines = { "One, two, hop! Dance with me!", "Bubble Rain is my favorite song!", "Your feet know the beat!" },
		hint = "In Bubble Rain, look out for Bubbly aliens!",
		quest = {
			id = "dot_shards",
			kind = "shards",
			goal = 30,
			daily = true,
			stardust = 60,
			treat = "speedy_snack",
			treatCount = 1,
			ask = "My stage needs sparkle! Collect 30 star shards.",
			short = "Collect 30 star shards for Dot",
			thanks = "Look how it shines! Encore!",
		},
	},
	{
		id = "professor_cap",
		site = "pompom_meadow",
		name = "Professor Cap",
		robot = { shell = rgb(246, 156, 148), trim = rgb(255, 240, 222), light = rgb(150, 190, 255), height = 5.8 },
		activity = "stargaze",
		prop = "telescope",
		lines = { "Fascinating! A star just winked at me.", "Science is just looking twice.", "From up here I see everything. Almost." },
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
			thanks = "Remarkable! I will name it after you.",
		},
	},
	{
		id = "echo",
		site = "pompom_meadow",
		name = "Echo",
		alien = {
			beast = "noctulip",
			body = "jelly",
			primary = rgb(120, 206, 214),
			secondary = rgb(214, 246, 244),
			accent = rgb(196, 160, 255),
			eyes = { count = 2, size = 0.27, style = "sparkle" },
			extras = {},
			scale = 3.4,
			motion = "float",
			cute = true,
		},
		activity = "hum",
		prop = "none",
		lines = { "Hello... hello... hello!", "The cave sings back. Try it!", "Drip, drop. That's my drum." },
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
			ask = "My choir needs voices... voices! Catch 4 Wadlo.",
			short = "Catch 4 Wadlo for Echo",
			thanks = "What a choir... choir... choir!",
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
