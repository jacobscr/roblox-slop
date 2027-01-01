--!strict
-- The inhabitants of Bubble Meadow who walk around all day: look, prop, lines, and the timetable maths.
-- They have no quests and nothing they do is worth anything; the residents with quests are in Config/Residents.
-- Where they are is a pure function of the server clock, so everybody sees the same walker at the same place.
--
-- A route is a Folder tagged "TownRoute" with the attributes
--   Walker  id from this list
--   Points  "x,y,z;x,y,z;..." in world studs, a closed loop in walking order
--   Acts    "wave:6;;dance:8;water:10:-90" by index: activity, seconds, optional yaw (degrees, front is -Z)
-- An empty act is a corner of the path: they walk on. Lines have at most 12 words, and hints must stay true.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)
local Conditions = require(script.Parent.Conditions)

export type Act = "wave" | "dance" | "water" | "sweep" | "fish" | "nap" | "look" | "chat" | "play"
export type Prop = "can" | "balloon" | "rod" | "basket" | "drum" | "kite" | "parcel" | "broom" | "lantern"
export type RobotLook = {
	shell: Color3,
	trim: Color3,
	light: Color3, -- face and lamps
	head: "tv" | "dome" | "bucket",
	ears: "antenna" | "bolts" | "bunny",
	height: number, -- studs
}
export type WalkerDef = {
	id: string,
	name: string,
	robot: RobotLook?, -- exactly one of robot and alien
	alien: Types.Look?,
	prop: Prop,
	sleeper: boolean, -- spends the night at the first "nap" stop of the route; the others go on with a lantern
	start: number, -- 0..1, where in the loop somebody who never sleeps is at server time 0
	lines: { string },
	sleepLine: string?,
}

export type Stop = { position: Vector3, act: Act?, seconds: number, yaw: number? } -- yaw in radians, nil = as they came
export type Leg = {
	from: Vector3,
	to: Vector3,
	begins: number, -- seconds after the start of the loop
	travel: number, -- seconds on the way, then `rest` seconds at `to`
	rest: number,
	yaw: number, -- while walking
	restYaw: number,
	act: Act?, -- at `to`
	stop: number, -- index of `to` in the list the route was made from
}
export type Route = {
	legs: { Leg },
	duration: number, -- seconds for one loop
	laps: number, -- loops per day of a sleeper, 0 = never goes to bed
	shift: number, -- seconds
}
export type Pose = {
	position: Vector3,
	yaw: number, -- radians, for CFrame.Angles(0, yaw, 0)
	act: Act?, -- nil while walking
	actTime: number, -- seconds since the activity began
	moving: boolean,
	stop: number, -- the stop they walk to or stand at
}

local rgb = Color3.fromRGB

local numbers = {
	tag = "TownRoute",
	speed = 6, -- studs/s
	catchUp = 1.8, -- times the speed after a chat with a player
	defaultSeconds = 5, -- for an act without a number
	maxSeconds = 120,
	maxStops = 200,
	minNight = 60, -- seconds in bed, otherwise the walk home starts a loop earlier
	noticeRange = 14,
	leaveRange = 19,
	bubbleSeconds = 5,
	bubblePause = 12,
	sleepPause = 30, -- sleepers only mumble now and then
	maxLag = 24, -- seconds behind the timetable; more, and they do not stop for a chat
	showRange = 150,
	hideRange = 175,
}

local ACTS: { [string]: Act } = {
	wave = "wave", dance = "dance", water = "water", sweep = "sweep", fish = "fish",
	nap = "nap", look = "look", chat = "chat", play = "play",
}

local list: { WalkerDef } = {
	{
		id = "mimsy",
		name = "Mimsy",
		alien = {
			beast = "tuftle",
			body = "bean",
			primary = rgb(255, 186, 156),
			secondary = rgb(255, 240, 220),
			accent = rgb(96, 196, 150),
			eyes = { count = 2, size = 0.28, style = "round" },
			extras = { "scarf", "leaf" },
			scale = 3.6,
			motion = "waddle",
			cute = true,
		},
		prop = "can",
		sleeper = true,
		start = 0,
		lines = {
			"One sip for you, one sip for me. Oops!",
			"Brush past the flowers. They always nod back!",
			"Psst! A tunnel runs right through the mushroom mountain.",
			"I water the signposts too. They never grow. Strange!",
		},
		sleepLine = "Zzz... grow, little signpost... zzz...",
	},
	{
		id = "finnegan",
		name = "Finnegan",
		alien = {
			beast = "wadlo",
			body = "drop",
			primary = rgb(64, 160, 168),
			secondary = rgb(232, 246, 226),
			accent = rgb(255, 150, 104),
			eyes = { count = 2, size = 0.27, style = "round" },
			extras = { "scarf", "ears" },
			scale = 3.5,
			motion = "waddle",
			cute = true,
		},
		prop = "rod",
		sleeper = true,
		start = 0,
		lines = {
			"I caught a boot today. It has a lovely smile!",
			"Something hums behind the big waterfall. Go and look!",
			"The lake lies deep in an old crater. Mind the edge!",
			"The secret is patience. And snacks. Mostly snacks.",
		},
		sleepLine = "Zzz... biggest boot ever... zzz...",
	},
	{
		id = "crumbs",
		name = "Crumbs",
		alien = {
			beast = "lillop",
			body = "bean",
			primary = rgb(238, 128, 112),
			secondary = rgb(255, 232, 206),
			accent = rgb(112, 178, 236),
			eyes = { count = 2, size = 0.29, style = "sparkle" },
			extras = { "scarf" }, -- a bean with only a scarf also gets a knitted hat
			scale = 3.4,
			motion = "bounce",
			cute = true,
		},
		prop = "basket",
		sleeper = true,
		start = 0,
		lines = {
			"Fresh berry buns! Well... I ate them. Sorry!",
			"Five golden capsules hide here every single day!",
			"Best picnic spot? The high crest in the south west.",
			"Star shower! Run to the glowing circles, quick!",
		},
		sleepLine = "Zzz... just one more bun... zzz...",
	},
	{
		id = "bongo",
		name = "Bongo",
		alien = {
			beast = "blibbo",
			body = "blob",
			primary = rgb(226, 96, 150),
			secondary = rgb(255, 220, 232),
			accent = rgb(120, 226, 214),
			eyes = { count = 2, size = 0.3, style = "sparkle" },
			extras = { "spots", "ears" },
			scale = 3.3,
			motion = "bounce",
			cute = true,
		},
		prop = "drum",
		sleeper = true,
		start = 0,
		lines = {
			"Boom, boom, tock! The mushrooms love that one.",
			"Drum on anything you like. The mountain drums back!",
			"The path winds all the way up the mushroom mountain!",
			"At night a shy guest visits the Mushroom Ring.",
		},
		sleepLine = "Zzz... boom... zzz... tock...",
	},
	{
		id = "taffy",
		name = "Taffy",
		alien = {
			beast = "pearlo",
			body = "blob",
			primary = rgb(184, 146, 244),
			secondary = rgb(244, 230, 255),
			accent = rgb(255, 140, 176),
			eyes = { count = 2, size = 0.31, style = "round" },
			extras = { "antenna", "tail" },
			scale = 3,
			motion = "bounce",
			cute = true,
		},
		prop = "balloon",
		sleeper = false,
		start = 0.1,
		lines = {
			"My balloon wants to fly. I told it: after lunch!",
			"There is a real nest on top of the big tree!",
			"Steps wind around the big trunk, higher and higher. Wheee!",
			"My balloon saw the whole valley. Now it never stops talking!",
		},
	},
	{
		id = "zephy",
		name = "Zephy",
		alien = {
			beast = "hummbo",
			body = "puff",
			primary = rgb(140, 206, 250),
			secondary = rgb(255, 255, 255),
			accent = rgb(255, 176, 132),
			eyes = { count = 2, size = 0.27, style = "sparkle" },
			extras = { "wings", "scarf" },
			scale = 3.2,
			motion = "float",
			cute = true,
		},
		prop = "kite",
		sleeper = false,
		start = 0.5,
		lines = {
			"The wind says hello. It also says: nice shoes!",
			"Up on the crest the wind never sleeps. Listen!",
			"Run along the crest path. The wind pushes you!",
			"My kite once reached the clouds. It came back damp.",
		},
	},
	{
		id = "dash",
		name = "Dash",
		robot = {
			shell = rgb(255, 138, 112),
			trim = rgb(255, 238, 214),
			light = rgb(150, 240, 226),
			head = "tv",
			ears = "antenna",
			height = 4.6,
		},
		prop = "parcel",
		sleeper = false,
		start = 0.35,
		lines = {
			"Parcel for... the big tree? How do I ring?",
			"Beep! The bubble tram stops at the lake, falls and forest.",
			"I walk the whole round trip. Twice before breakfast!",
			"Do not shake! It giggles when you shake it.",
		},
	},
	{
		id = "dusty",
		name = "Dusty",
		robot = {
			shell = rgb(104, 178, 236),
			trim = rgb(255, 164, 188),
			light = rgb(255, 240, 200),
			head = "bucket",
			ears = "bunny",
			height = 4.2,
		},
		prop = "broom",
		sleeper = false,
		start = 0.7,
		lines = {
			"Sweep, sweep! Who drops all this stardust here?",
			"I found a golden capsule once. Behind a bush!",
			"Puddles are just floors that need a hug.",
			"The big tree snores. I sweep on tiptoe there.",
		},
	},
	{
		id = "wick",
		name = "Wick",
		robot = {
			shell = rgb(158, 122, 226),
			trim = rgb(96, 78, 164),
			light = rgb(255, 206, 170),
			head = "dome",
			ears = "bolts",
			height = 5,
		},
		prop = "lantern",
		sleeper = false,
		start = 0.05,
		lines = {
			"A light for you. The dark is only shy!",
			"Behind the waterfall it glows. I did not put that there.",
			"Some aliens only come out at night. Stay a while!",
			"The climb beside the falls is steep. The view is better!",
		},
	},
}

local byId: { [string]: WalkerDef } = {}
for _, def in list do
	byId[def.id] = def
end

-- Reading a route ----------------------------------------------------------------------------

local function finite(value: number?): number?
	return if value ~= nil and value == value and math.abs(value) < 1e6 then value else nil
end

-- "wave:6:-90" -> act, seconds, yaw in radians. Unknown or empty = walk on.
local function parseAct(text: string?): (Act?, number, number?)
	if text == nil then
		return nil, 0, nil
	end
	local parts = string.split(text, ":")
	local act = ACTS[(string.gsub(parts[1], "%s", ""))]
	if act == nil then
		return nil, 0, nil
	end
	local seconds = finite(tonumber(parts[2] or "")) or numbers.defaultSeconds
	local yaw = finite(tonumber(parts[3] or ""))
	return act, math.clamp(seconds, 0, numbers.maxSeconds), if yaw then math.rad(yaw) else nil
end

-- The two attributes of a route folder. Any broken point makes the whole list empty: a gap would shift the acts.
local function parse(points: string, acts: string?): { Stop }
	local stops: { Stop } = {}
	local actList = string.split(acts or "", ";")
	for index, entry in string.split(points, ";") do
		if string.match(entry, "^%s*$") then
			continue -- a semicolon at the end
		end
		local axes = string.split(entry, ",")
		local x = finite(tonumber(axes[1] or ""))
		local y = finite(tonumber(axes[2] or ""))
		local z = finite(tonumber(axes[3] or ""))
		if x == nil or y == nil or z == nil or #stops >= numbers.maxStops then
			return {}
		end
		local act, seconds, yaw = parseAct(actList[index])
		table.insert(stops, { position = Vector3.new(x, y, z), act = act, seconds = seconds, yaw = yaw })
	end
	return stops
end

-- The timetable --------------------------------------------------------------------------------

-- nil when there is nothing to walk. The loop starts when they leave the bed (or the first stop).
local function plan(stops: { Stop }, sleeper: boolean, start: number): Route?
	local count = #stops
	if count < 2 then
		return nil
	end
	local first = 1
	local hasBed = false
	if sleeper then
		for index, stop in stops do
			if stop.act == "nap" then
				first, hasBed = index, true
				break
			end
		end
	end

	local legs: { Leg } = {}
	local clock, walked = 0, 0
	for step = 1, count do
		local fromIndex = (first + step - 2) % count + 1
		local toIndex = fromIndex % count + 1
		local from, to = stops[fromIndex], stops[toIndex]
		local delta = to.position - from.position
		local travel = delta.Magnitude / numbers.speed
		local last = legs[#legs]
		local flat = delta.X * delta.X + delta.Z * delta.Z
		local yaw = if flat > 1e-6 then math.atan2(-delta.X, -delta.Z) elseif last then last.restYaw else 0
		table.insert(legs, {
			from = from.position,
			to = to.position,
			begins = clock,
			travel = travel,
			rest = to.seconds,
			yaw = yaw,
			restYaw = to.yaw or yaw,
			act = to.act,
			stop = toIndex,
		})
		clock += travel + to.seconds
		walked += travel
	end
	if walked < 1 then
		return nil -- all points at one place
	end

	-- Whole loops only, so that the day ends at the bed: the first arrival after dusk, or the last one that
	-- still leaves some sleep. A loop longer than that means no bed at all.
	local laps = 0
	if hasBed then
		laps = math.ceil(Conditions.dayLength / clock)
		if laps * clock > Conditions.cycleLength - numbers.minNight then
			laps = math.floor((Conditions.cycleLength - numbers.minNight) / clock)
		end
	end
	return { legs = legs, duration = clock, laps = laps, shift = start * clock }
end

local function isNight(now: number): boolean
	return now % Conditions.cycleLength >= Conditions.dayLength
end

-- Where the walker of a route is at a server time. No state, no randomness.
local function sample(route: Route, now: number): Pose
	local legs = route.legs
	local phase: number
	if route.laps > 0 then
		local sinceDawn = now % Conditions.cycleLength
		local home = route.laps * route.duration
		if sinceDawn >= home then
			local bed = legs[#legs]
			return {
				position = bed.to,
				yaw = bed.restYaw,
				act = bed.act,
				actTime = sinceDawn - home + bed.rest,
				moving = false,
				stop = bed.stop,
			}
		end
		phase = sinceDawn % route.duration
	else
		phase = (now + route.shift) % route.duration
	end

	-- Last leg that has begun.
	local low, high = 1, #legs
	while low < high do
		local middle = (low + high + 1) // 2
		if legs[middle].begins <= phase then
			low = middle
		else
			high = middle - 1
		end
	end
	local leg = legs[low]
	local into = phase - leg.begins
	if into < leg.travel then
		return {
			position = leg.from:Lerp(leg.to, into / leg.travel),
			yaw = leg.yaw,
			act = nil,
			actTime = 0,
			moving = true,
			stop = leg.stop,
		}
	end
	return {
		position = leg.to,
		yaw = leg.restYaw,
		act = leg.act,
		actTime = into - leg.travel,
		moving = false,
		stop = leg.stop,
	}
end

-- How many seconds a walker is behind after `deltaTime`: more while held up, less while catching up.
local function nextLag(lag: number, deltaTime: number, held: boolean): number
	if held then
		return lag + deltaTime
	end
	return math.max(0, lag - deltaTime * (numbers.catchUp - 1))
end

Freeze.deep(numbers)
Freeze.deep(list)
Freeze.deep(byId)

return table.freeze({
	numbers = numbers,
	list = list,
	byId = byId,
	parse = parse,
	plan = plan,
	sample = sample,
	isNight = isNight,
	nextLag = nextLag,
})
