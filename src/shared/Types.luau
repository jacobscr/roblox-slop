--!strict
-- All exported types. The first block is the binding contract from docs/TECHNIK.md section 4.

-- Contract types -----------------------------------------------------------

export type RarityId = "common" | "uncommon" | "rare" | "epic" | "legendary" | "mythic"
export type SizeId = "tiny" | "normal" | "big" | "giant"

export type BodyId = "blob" | "bean" | "drop" | "puff" | "star" | "jelly" | "shell" | "worm" | "shard"
export type EyeStyle = "round" | "sleepy" | "sparkle" | "narrow"
export type MotionId = "bounce" | "float" | "wobble" | "waddle" | "hover"

export type Look = {
	body: BodyId, -- "shard" is reserved for the two hard mythics
	primary: Color3,
	secondary: Color3,
	accent: Color3,
	eyes: { count: number, size: number, style: EyeStyle }, -- size = eye diameter / body height
	extras: { string }, -- see Economy.lookExtras for the allowed words
	scale: number, -- body height in studs (1.5 to 4)
	motion: MotionId,
	cute: boolean,
	beast: string?, -- an animal with bones (Config/Beasts) instead of the shapes above
}

export type AlienDef = {
	id: string,
	name: string,
	rarity: RarityId,
	site: string,
	spots: { string },
	habitats: { [string]: number }?, -- habitat id -> share of its tier there: 1 = at home, less = a neighbour that visits
	onlyAt: "trace"?, -- in a habitat only where the cover moves (Services/GroundService); the special places do not care
	valueFactor: number,
	night: boolean?,
	weatherOnly: boolean?,
	golden: boolean?, -- only in the low sun before the night (Conditions.goldSeconds)
	blurb: string,
	look: Look,
}

export type SpotDef = {
	id: string,
	site: string,
	name: string,
	pool: { string },
	hidden: boolean?, -- secret until the player has been there
	weights: { [string]: number }?, -- alien id -> share of its rarity's base weight; nil = the tier is split evenly
	kind: "ground"?, -- a habitat: many areas of the site share this one entry (Config/Grounds); nil = a single place
}

-- One kind of cover that hides aliens, all over a site. Its areas stand in the world, tagged CatchGround.
export type HabitatDef = {
	id: string, -- also the id of its SpotDef, so it is the only one in the game
	key: string, -- HabitatId in the world; short, unique on its site
	site: string,
	name: string,
	cover: "grass" | "leaves" | "water" | "stone" | "spores" | "sand", -- what moves there: looks of the traces and of the throw
	color: Color3,
}

-- A part of the world where one can lure: a simple polygon, either direction, and the heights its cover lies between.
-- Heights matter: a cave can lie under another ground.
export type Ground = {
	id: string,
	habitat: string,
	title: string, -- its own name, for the player
	outline: { Vector2 }, -- x and z in the world
	minY: number,
	maxY: number,
	low: Vector2, -- box around the outline, to find it quickly
	high: Vector2,
	area: number,
	priority: number, -- grounds may lie inside each other, a bay in the lake: the higher one counts, then the smaller one
}
-- Where a treat thrown in some direction lands.
export type GroundAim = { ground: Ground, point: Vector3, inside: boolean, trace: string? }

-- What the server found out about a lure in a ground. Goes to the rules and signals of CatchService.
export type GroundPlace = { ground: Ground, point: Vector3, trace: string? }

-- A place where the cover moves. Same for every player of the site.
export type Trace = { id: string, ground: string, habitat: string, position: Vector3, endsAt: number, left: number }

export type SiteDef = {
	id: string,
	planet: string,
	name: string,
	rocketTier: number,
	ship: { danger: string, part: string }?, -- what waits there and what the ship needs against it, as shown (Logic/ShipFit)
	open: boolean?, -- false = on the star map, but nobody can go there yet (Logic/SiteAccess)
	origin: Vector3,
	lighting: string, -- key into Sites.lighting
	weather: string, -- key into Conditions.weather.byId
	spots: { string }, -- spot ids in the order of the book; the first is the one for newcomers
	habitats: { string }?, -- habitat ids (Config/Grounds); nil = only single spots here
}

export type CaughtAlien = { u: string, a: string, z: SizeId, sh: boolean?, wv: boolean?, t: number }

export type GearLevels = { beamer: number, scanner: number, pack: number, suit: number?, rocket: number } -- suit came later: nil = 0
export type IndexEntry = { n: number, best: SizeId, sh: boolean?, wv: boolean?, mo: boolean?, pf: boolean? }
-- mo = caught at its favourite moment (Config/LightSigns), pf = caught without a mistake

-- One of today's tasks; goal and reward come from Economy.quests.byId[id].
export type QuestProgress = { id: string, progress: number, claimed: boolean }

export type Settings = {
	tapToggle: boolean,
	autoCatch: boolean,
	leftHanded: boolean,
	music: boolean,
	sounds: boolean,
	calm: boolean, -- less motion, on top of the setting of the platform
}
export type SettingId = "tapToggle" | "autoCatch" | "leftHanded" | "music" | "sounds" | "calm"

-- Quest of one resident; rules in Logic/ResidentQuests. day = UTC day of accepting, later of the claim.
export type ResidentState = { day: number, progress: number, claimed: boolean }

export type Profile = {
	version: number,
	stardust: number,
	gear: GearLevels,
	treats: { [string]: number },
	activeTreat: string?,
	backpack: { CaughtAlien },
	companion: string?,
	index: { [string]: IndexEntry },
	claimed: { [string]: boolean },
	stats: { catches: number, flees: number, playtime: number, sold: number },
	tutorial: number,
	site: string,
	settings: Settings,
	fleeStreak: number, -- aliens that fled in a row
	gift: {
		nextAt: number, -- ready when stats.playtime reaches this (play time in seconds)
		day: number, -- UTC day of the last claim
		count: number, -- gifts claimed so far; picks the next entry of Economy.gift.list
	},
	quests: { day: number, list: { QuestProgress } }, -- day = UTC day number the list belongs to
	stamps: { [string]: boolean }, -- hidden catch spots this player has found, by spot id
	stones: { [string]: number }, -- sign stones: 1 = read, 2 = its call was answered (Logic/Signs)
	residents: { [string]: ResidentState }, -- by resident id; missing = never accepted
	capsules: { day: number, sites: { [string]: number } }, -- golden capsules found on that UTC day, as bits
	landed: { [string]: boolean }, -- sites where the player has landed by rocket or star map
	space: {
		photos: { [string]: boolean }, -- photo spots taken
		holes: { [string]: boolean }, -- wormhole ends touched: "<id>:a" and "<id>:b"
		races: { [string]: { day: number, medal: number, best: number } }, -- medal of that UTC day 0..3, best time ever
	},
}

-- Config types -------------------------------------------------------------

export type CatchNumbers = {
	curiousMin: number, -- seconds
	curiousMax: number,
	shyMin: number,
	shyMax: number,
	warning: number, -- seconds between the first sign of fear and the shy phase, with a lamp that is good enough
	fill: number, -- trust points per second in the beam
	fade: number, -- trust points per second that are lost while it is curious and nobody shines
	scare: number, -- trust points lost when it is startled
	nerves: number, -- it runs off when startled this often; 0 = it never does
	patience: number, -- seconds
	need: number, -- lamp level that suits it; every level below makes it harder (Economy.lampGap)
	steps: number, -- rustles until it comes out of the cover
}

export type RarityDef = {
	id: RarityId,
	order: number, -- 1 = common ... 6 = mythic
	name: string,
	baseWeight: number, -- percent, all six sum to 100
	luckShare: number, -- weight is multiplied by (1 + luck * luckShare)
	baseValue: number,
	color: Color3,
	colorDark: Color3, -- outline / gradient end
	symbol: string,
	catch: CatchNumbers,
}

export type PlanetDef = { id: string, name: string, blurb: string, color: Color3, sites: { string } }

export type LightingPreset = {
	clockTime: number,
	ambient: Color3,
	outdoorAmbient: Color3,
	brightness: number,
	exposure: number,
	atmosphere: { density: number, offset: number, color: Color3, decay: Color3, glare: number, haze: number },
	bloom: { intensity: number, size: number, threshold: number },
	colorCorrection: { brightness: number, contrast: number, saturation: number, tint: Color3 },
	stars: number, -- StarCount of the Sky object
	aurora: number, -- 0 to 1, strength of the aurora backdrop
	colorShiftTop: Color3?,
	colorShiftBottom: Color3?,
	latitude: number?, -- turns the sun around the site
	paintedClockTime: number?, -- replaces clockTime under a painted sky; Roblox darkens the skybox at night
	startDistance: number?, -- studs from which the atmosphere begins
	sun: number?, moon: number?, -- angular sizes
	sky: string?, -- painted sky of another place (PaintIds.skies), for places on the same planet
	water: WaterLook?, -- without it the water of the place as saved
}
export type WaterLook = { color: Color3, reflectance: number, transparency: number, waveSize: number, waveSpeed: number }
-- gold: the last Conditions.goldSeconds of the day
export type SiteLighting = { day: LightingPreset, night: LightingPreset, event: LightingPreset?, gold: LightingPreset? }

export type GearLineId = "beamer" | "scanner" | "pack" | "suit" | "rocket"

export type GearTier = {
	tier: number, -- 0-based; stored at array index tier + 1
	name: string,
	price: number,
	color: Color3,
	power: number?,
	grace: number?,
	beat: number?, -- beamer: seconds between two rustles while an alien comes closer
	perk: PerkId?, -- beamer: what it can do; every better one keeps what the smaller ones can
	luck: number?,
	lureSpeed: number?,
	capacity: number?,
	shield: number?, -- suit only: 2 = twice the time in storms, heat and cold
	site: string?, -- rocket only: the site this tier unlocks
}
export type GearLine = { id: GearLineId, name: string, blurb: string, maxTier: number, tiers: { GearTier } }

export type TreatDef = {
	id: string,
	name: string,
	blurb: string,
	price: number,
	luck: number, -- added to luck
	lureMult: number, -- lure time is multiplied by this
	color: Color3,
}

export type WeatherDef = {
	id: string,
	planet: string,
	name: string,
	variantName: string, -- prefix of the weather variant
	luck: number,
	startKey: string, -- Strings key
	endKey: string, -- Strings key
	color: Color3,
}

export type SizeDef = {
	id: SizeId,
	order: number,
	name: string,
	chance: number,
	valueMult: number,
	scale: number,
	weight: number, -- the ring fills this many times slower
}

export type PerkId = "warm" | "shutter" | "halo" | "arms" | "signal"

-- How a species behaves in the beam (Config/Tempers). All numbers multiply those of its rarity.
export type TemperId = "calm" | "jumpy" | "dreamy" | "stubborn" | "playful"
export type TemperDef = {
	id: TemperId,
	nameKey: string,
	hintKey: string,
	curious: number,
	shy: number,
	warning: number,
	fade: number,
	hurry: number, -- every curious phase is this much shorter than the one before; 1 = no change
	peek: number, -- chance that it looks out in the middle of a shy phase without meaning it
}

export type QuestDef = { id: string, kind: string, goal: number, reward: number, minRocket: number, textKey: string }
export type GiftDef = { stardust: number, treat: string?, count: number }

-- Logic types --------------------------------------------------------------

-- What the world looks like for ONE player at ONE planet when a catch starts.
export type CatchContext = {
	luck: number, -- final luck from Luck.total (weather bonus already inside)
	night: boolean,
	golden: boolean?, -- low sun, the last minutes of the day
	weather: string?, -- id of the weather active on this planet, or nil
	trace: boolean?, -- the lure lands where the cover moves
}

export type LuckSources = {
	scanner: number?,
	treat: number?,
	weather: number?,
	buddy: number?,
	index: number?,
	hidden: number?, -- hidden catch spot
	trace: number?, -- thrown where the cover moves
	fresh: number?, -- first catches in a ground one has not used for a while
}

export type OddsEntry = { alien: string, rarity: RarityId, chance: number }
export type OddsTable = {
	spot: string,
	luck: number,
	tiers: { [string]: number }, -- rarity id -> chance 0..1; missing tiers are 0
	aliens: { [string]: number }, -- alien id -> chance 0..1; unavailable pool members are 0
	list: { OddsEntry }, -- only available aliens, common first
}

export type GearStats = {
	lamp: number, -- level of the beamer
	power: number,
	grace: number, -- seconds
	beat: number, -- seconds between two rustles, scanner included
	perks: { [string]: boolean }, -- PerkId -> true
	scannerLuck: number,
	treatLuck: number,
	luck: number, -- scannerLuck + treatLuck
	lureSteps: number, -- the treat multiplies the steps of a lure by this
	capacity: number,
	shield: number, -- 1 = no protection
	rocketTier: number,
}

export type Mood = "curious" | "shy"
-- warning: seconds before the end of a curious phase. peekFrom, peekTo: only in some shy phases. It looks out there, but is still shy.
export type MoodSegment = { mood: Mood, start: number, stop: number, warning: number?, peekFrom: number?, peekTo: number? }

export type Plan = {
	seed: number,
	rarity: RarityId,
	segments: { MoodSegment },
	temper: TemperId,
	gap: number, -- lamp levels missing for this alien; 0 = the lamp suits it
	fill: number, -- per second: lamp, gap and size included
	fade: number, -- per second
	scare: number, -- trust points
	nerves: number, -- startled this often = gone; 0 = never
	clean: number, -- trust points for letting go during the warning
	grace: number, -- seconds of holding on that a shy alien forgives
	shutters: number, -- times the lamp lets go by itself
	armBonus: number, -- share of `fill` per lit arm; 0 = this lamp has none
	patience: number,
	startProgress: number,
	target: number,
}

export type SimState = {
	step: number,
	time: number, -- seconds since the first hold
	progress: number,
	segment: number,
	heldSteps: number, -- held steps in the current segment
	idleSteps: number, -- steps without beam in the current curious segment
	shyTotalSteps: number,
	wasHolding: boolean,
	settled: boolean, -- curious: let go in time already; shy: startled or shut already
	scares: number,
	shutters: number, -- left
	arms: number, -- lit, 0 to 3
	cleans: number,
	done: boolean,
	success: boolean,
	fled: boolean,
}

export type CatchResult = {
	valid: boolean, -- false when the input list is malformed
	success: boolean,
	fled: boolean,
	perfect: boolean,
	finishTime: number,
	progress: number,
	scares: number,
}

-- The way out of the cover (Logic/LureSim). Time 0 is when the treat lies there.
export type LurePlan = {
	steps: number, -- until it peeks out
	beats: { number }, -- times of the rustles, rising
	window: number, -- seconds after a rustle in which a tap counts
	stride: number, -- steps it takes by itself with every rustle
}
export type LureState = {
	nextBeat: number, -- index
	position: number, -- steps taken
	openUntil: number, -- a tap counts until then
	hushed: boolean, -- a tap at the wrong moment: it skips the next rustle
	done: boolean,
	time: number, -- of the arrival, once done
}

-- S->C payload of World.Conditions
export type ConditionsState = {
	night: boolean,
	phaseLeft: number, -- seconds until day/night flips
	weather: { [string]: { id: string, left: number } }, -- key = planet id
	nextWeather: { [string]: number }, -- key = planet id; seconds until the next event starts there
}

export type RemoteArg = {
	name: string,
	type: "string" | "number" | "integer" | "boolean" | "table" | "any",
	optional: boolean?,
	min: number?,
	max: number?,
	maxLength: number?, -- characters for strings, items for tables
	items: "string" | "number" | nil, -- item type for array tables
}
export type RemoteDef = {
	name: string,
	kind: "function" | "event",
	direction: "C2S" | "S2C" | "S2All",
	args: { RemoteArg },
	rate: { calls: number, per: number }?, -- only for C2S
}

return {}
