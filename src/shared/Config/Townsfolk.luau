--!strict
-- The robots of Bubble Meadow who walk their rounds all day: look, lines, and the timetable maths.
-- They have no quests and nothing they do is worth anything; the residents with quests are in Config/Residents.
-- Where they are is a pure function of the server clock, so everybody sees the same walker at the same place.
--
-- A route is a Folder tagged "TownRoute" with the attributes
--   Walker  id from this list
--   Points  "x,y,z;x,y,z;..." in world studs, a closed loop in walking order
--   Acts    "wave:6;;repair:8;scan:10:-90" by index: activity, seconds, optional yaw (degrees, front is -Z)
-- An empty act is a corner of the path: they walk on. Lines have at most 12 words, and hints must stay true.

local Freeze = require(script.Parent.Parent.Freeze)
local Conditions = require(script.Parent.Conditions)
local Robots = require(script.Parent.Robots)

-- How each of them looks: client/Util/BotModel.pose.
export type Act = "wave" | "look" | "chat" | "scan" | "repair" | "load" | "water" | "charge"
export type WalkerDef = {
	id: string,
	name: string,
	robot: Robots.Look,
	sleeper: boolean, -- spends the night at the first "charge" stop of the route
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
	minNight = 60, -- seconds on the charger, otherwise the walk home starts a loop earlier
	noticeRange = 14,
	leaveRange = 19,
	bubbleSeconds = 5,
	bubblePause = 12,
	sleepPause = 30, -- on standby they only answer now and then
	maxLag = 24, -- seconds behind the timetable; more, and they do not stop for a chat
	showRange = 150,
	hideRange = 175,
}

local ACTS: { [string]: Act } = {
	wave = "wave", look = "look", chat = "chat", scan = "scan", repair = "repair", load = "load", water = "water", charge = "charge",
}

-- Few, so that there are 12 to 16 robots in the whole meadow. Who works where: docs/integration/robots.md.
local list: { WalkerDef } = {
	{
		id = "dash", -- the long round through all quarters, against the direction of the tram
		name = "Dash",
		robot = Robots.look("courier", 2, 0.5),
		sleeper = false,
		start = 0.35,
		lines = {
			"Parcel for the big tree. It has no doorbell.",
			"The tram stops at the lake, the falls and the forest.",
			"One round, all quarters. I stopped counting the rounds.",
			"The bridges carry the tram. They will carry you.",
		},
	},
	{
		id = "taffy", -- freight of the landing field to the market
		name = "Tare",
		robot = Robots.look("carrier", 1, 0.45),
		sleeper = false,
		start = 0.1,
		lines = {
			"Freight for the market. Please keep left.",
			"Every crate is weighed twice. I trust nobody.",
			"Visitors land beside your rocket. They bring more crates.",
			"Empty on the way back. My favorite weight.",
		},
	},
	{
		id = "dusty", -- port workshop, tram stops, wind wheel
		name = "Spanner",
		robot = Robots.look("mechanic", 1, 0.7),
		sleeper = true,
		start = 0,
		lines = {
			"Tram stop checked. It still stops.",
			"The wind wheel squeaks. I am on my way.",
			"Steam launchers are safe. I tested them on myself.",
			"If it moves, I oiled it.",
		},
		sleepLine = "Charging. Back to work at dawn.",
	},
	{
		id = "zephy", -- crest of the terraces and its lookouts
		name = "Datum",
		robot = Robots.look("surveyor", 3, 0.6),
		sleeper = false,
		start = 0.5,
		lines = {
			"The crest is where it was yesterday. Good.",
			"Some paths up here push you along. Measured it.",
			"From the crest you see the whole valley. I checked.",
			"Five golden capsules are hidden here every day.",
		},
	},
	{
		id = "wick", -- landing field
		name = "Beacon",
		robot = Robots.look("marshal", 1, 0.35),
		sleeper = false,
		start = 0.05,
		lines = {
			"Visitors use the far stand. Yours is the near one.",
			"Please do not stand under a landing rocket.",
			"Clear skies. I have a lamp for the other kind.",
			"Some aliens only come out at night. Stay a while.",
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
			if stop.act == "charge" then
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
