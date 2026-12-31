--!strict
-- What a small group of aliens does together, as pure functions of time: where member `index` of `count` is and how
-- it holds itself. No services, no state, so every client sees the same show and nothing is sent.
-- Local frame of the scene: studs from its centre, front is -Z, yaw 0 looks to -Z. Used by SceneController.

local Route = require(script.Parent.Route)

export type Kind =
	"circle" | "line" | "race" | "sit" | "jump" | "hide" | "sleep" | "queue" | "splash" | "stage" | "swim" | "ride" | "tag" | "drift"

-- Meaning of the numbers per kind: docs/integration/scenes-traffic.md, section 6. Missing ones have a default.
export type Setting = {
	kind: Kind,
	radius: number?,
	radiusZ: number?,
	tempo: number?, -- studs/s, or seconds per round, depending on the kind
	height: number?, -- of jumps
	gap: number?, -- between two members
	arc: number?, -- degrees of the circle that are used, 360 = all around
	tilt: number?, -- degrees, positive = looks up
	outward: boolean?,
	closed: boolean?,
	points: { Vector3 }?,
}

export type Pose = {
	x: number,
	z: number,
	floor: number, -- height of the ground here compared with the anchor; only ways with points use it
	y: number, -- height above the ground
	yaw: number,
	pitch: number,
	roll: number,
	squash: number, -- 1 = none, less = flatter
	lively: number, -- strength of the idle motion, 0 = holds still
	asleep: boolean,
	bubble: boolean, -- sits in a bubble
	beat: number, -- goes up by one with every landing
}

local TAU = 2 * math.pi
local sin, cos, abs, floor, min, max = math.sin, math.cos, math.abs, math.floor, math.min, math.max

local Choreo = {}

function Choreo.new(): Pose
	return {
		x = 0, z = 0, floor = 0, y = 0, yaw = 0, pitch = 0, roll = 0,
		squash = 1, lively = 0.7, asleep = false, bubble = false, beat = 0,
	}
end

local function reset(pose: Pose)
	pose.x, pose.z, pose.floor, pose.y = 0, 0, 0, 0
	pose.yaw, pose.pitch, pose.roll = 0, 0, 0
	pose.squash, pose.lively, pose.beat = 1, 0.7, 0
	pose.asleep, pose.bubble = false, false
end

local function smooth(t: number): number
	local c = math.clamp(t, 0, 1)
	return c * c * (3 - 2 * c)
end

-- Yaw that looks along (dx, dz).
local function along(dx: number, dz: number): number
	return math.atan2(-dx, -dz)
end

-- A hop: height 0..1 over the first `share` of the round, and the squash right after landing.
local function hop(u: number, share: number): (number, number)
	if u < share then
		local w = u / share
		return 4 * w * (1 - w), 1 + 0.06 * sin(w * math.pi)
	end
	local after = (u - share) / (1 - share)
	return 0, 1 - 0.14 * max(0, 1 - after * 2.5)
end

-- Ways are measured once. The config is frozen, so the table itself is a safe key.
local routes: { [any]: Route.Route } = setmetatable({}, { __mode = "k" }) :: any

local function routeOf(setting: Setting): Route.Route
	local known = routes[setting]
	if known then
		return known
	end
	local points = setting.points
	assert(points, `Choreo: '{setting.kind}' needs points`)
	local route = Route.new(points, setting.closed == true)
	routes[setting] = route
	return route
end

type Dance = (setting: Setting, index: number, count: number, time: number, pose: Pose) -> ()
local dances: { [string]: Dance } = {}

-- Around the middle, hopping in turns; every fourth bar everybody spins once.
function dances.circle(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local radius = setting.radius or 5
	local angle = TAU * (index - 1) / count + time * (setting.tempo or 2) / radius
	pose.x, pose.z = sin(angle) * radius, cos(angle) * radius
	local round = time / 0.6 + (index % 2) * 0.5
	local lift, squash = hop(round % 1, 0.7)
	pose.y, pose.squash = lift * (setting.height or 0.8), squash
	pose.beat = floor(round + 0.3)
	local bar = time / 2.4
	local spin = if floor(bar) % 4 == 3 then smooth(bar % 1) * TAU else 0
	pose.yaw = angle + spin
	pose.lively = 0
end

-- One behind the other along a way. Open ways are walked there and back, everybody keeps to the right.
function dances.line(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local route = routeOf(setting)
	local speed = setting.tempo or 4
	local way = time * speed - (setting.gap or 3) * (index - 1)
	local distance, forward, lane = way, true, 1.2
	if not route.closed then
		local fold = way % (2 * route.length)
		forward = fold <= route.length
		distance = if forward then fold else 2 * route.length - fold
		lane *= smooth(min(distance, route.length - distance) / 4) -- changes sides at the ends
	end
	local position, direction = Route.at(route, distance, 2)
	if not forward then
		direction = -direction
	end
	pose.x = position.X - direction.Z * lane
	pose.z = position.Z + direction.X * lane
	pose.floor = position.Y
	pose.yaw = along(direction.X, direction.Z)
	-- Conga: three steps, then a kick to the side.
	local step = time / 0.45
	local kick = if floor(step) % 4 == 3 then sin((step % 1) * math.pi) else 0
	pose.roll = kick * (if floor(step / 4) % 2 == 0 then 0.3 else -0.3)
	pose.y = kick * (setting.height or 0.5)
	pose.lively = 1.3
end

-- Laps on an oval. Everybody has a lane and good and bad moments, so the leader changes.
function dances.race(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local innerX = setting.radius or 12
	local innerZ = setting.radiusZ or innerX
	local rx, rz = innerX + (index - 1) * 1.7, innerZ + (index - 1) * 1.7
	local angle = time * 2 * (setting.tempo or 8) / (innerX + innerZ) - (index - 1) * 0.16 + 0.3 * sin(time * 0.31 + index * 2.1)
	pose.x, pose.z = sin(angle) * rx, cos(angle) * rz
	pose.yaw = along(cos(angle) * rx, -sin(angle) * rz)
	pose.roll = -0.1
	pose.lively = 1.8
end

-- Sits around something. With an arc below 360 the group sits at the back and looks to the front.
function dances.sit(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local radius = setting.radius or 4
	local arc = math.rad(setting.arc or 360)
	local angle = if arc >= TAU - 0.01
		then TAU * (index - 1) / count
		else arc * (if count > 1 then (index - 1) / (count - 1) - 0.5 else 0)
	pose.x, pose.z = sin(angle) * radius, cos(angle) * radius
	pose.yaw = if setting.outward then angle + math.pi else angle
	pose.pitch = math.rad(setting.tilt or 0) + 0.03 * sin(time * 1.1 + index * 1.7)
	-- Now and then one of them jumps for joy.
	local round = time / 3.1 + index * 0.37
	if Route.chance(floor(round), index * 17) < 0.3 then
		local u = round % 1
		if u < 0.2 then
			pose.y = hop(u / 0.2, 1) * (setting.height or 0.7)
		end
	end
	pose.beat = floor(round + 0.8)
	pose.lively = 0.5
end

-- Trampoline: one after the other, every second jump with a turn.
function dances.jump(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local points = setting.points
	local spot = if points then points[(index - 1) % #points + 1] else nil
	if spot then
		pose.x, pose.z, pose.floor = spot.X, spot.Z, spot.Y
	else
		local angle = TAU * (index - 1) / count
		local radius = setting.radius or 4
		pose.x, pose.z = sin(angle) * radius, cos(angle) * radius
	end
	local round = time / (setting.tempo or 1.5) + (index - 1) / count
	local u = round % 1
	local lift, squash = hop(u, 0.75)
	pose.y, pose.squash = lift * (setting.height or 5), squash
	pose.beat = floor(round + 0.25)
	pose.yaw = math.atan2(pose.x, pose.z)
	if floor(round) % 2 == 1 then
		pose.yaw += smooth(u / 0.75) * TAU
	end
	pose.lively = 0
end

-- Hide-and-seek: number 1 looks for the others, they peek out while nobody looks.
function dances.hide(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local points = setting.points
	local radius = setting.radius or 9
	local round = time / (setting.tempo or 7)
	local others = max(count - 1, 1)
	local wanted = floor(round) % others + 1
	local u = round % 1
	local function placeOf(who: number): (number, number)
		local spot = if points then points[(who - 1) % #points + 1] else nil
		if spot then
			return spot.X, spot.Z
		end
		local angle = TAU * (who - 1) / others
		return sin(angle) * radius, cos(angle) * radius
	end
	-- Walks to the hiding place in the middle of the round and back again.
	local visit = smooth(min((u - 0.2) / 0.3, (1 - u) / 0.3))
	if index == 1 then
		local x, z = placeOf(wanted)
		pose.x, pose.z = x * 0.7 * visit, z * 0.7 * visit
		local home = u < 0.2 or u > 0.98
		pose.yaw = if home then along(x, z) + sin(u / 0.2 * math.pi) * 2 elseif u < 0.6 then along(x, z) else along(-x, -z)
		pose.lively = if home then 0.6 else 1.4
		return
	end
	local x, z = placeOf(index - 1)
	local reach = max(math.sqrt(x * x + z * z), 0.1)
	local found = wanted == index - 1
	local peek = if found then visit else 0.5 + 0.5 * sin(time * 0.9 + index * 2.3)
	pose.x, pose.z = x + z / reach * 1.7 * peek, z - x / reach * 1.7 * peek
	pose.yaw = along(-x, -z)
	pose.squash = if found then 1 else 0.86 + 0.14 * peek
	if found and u > 0.5 and u < 0.7 then
		pose.y = hop((u - 0.5) / 0.2, 1) * (setting.height or 1.4) -- "You found me!"
	end
	pose.lively = 0.4
end

-- A warm pile. The last one of five or more lies on top.
function dances.sleep(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local radius = setting.radius or 1.9
	local top = count >= 5 and index == count
	if not top then
		local ring = if count >= 5 then count - 1 else count
		local angle = TAU * (index - 1) / ring
		pose.x, pose.z = sin(angle) * radius, cos(angle) * radius
		pose.roll = 0.12 * sin(index * 2.1)
	else
		pose.y = 1.3
	end
	pose.yaw = index * 2.4
	pose.squash = 0.93 + 0.045 * sin(time * 1.3 + index * 0.6)
	pose.pitch = -0.08
	pose.lively = 0
	pose.asleep = true
end

-- Waits in line. Every `tempo` seconds the first one is served and walks around to the end. The counter is at the front.
function dances.queue(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local gap, side = setting.gap or 2.6, setting.radius or 3.4
	local round = time / (setting.tempo or 6)
	local moved = floor(round) + smooth((round % 1) / 0.5)
	local slot = (index - 1 - moved) % count
	if count - slot < 0.001 then
		slot = 0 -- rounding, not the walk back
	end
	local moving = round % 1 < 0.5
	if slot <= count - 0.999 then
		pose.z = slot * gap
		pose.lively = if moving then 1.3 else 0.6
		if slot < 0.05 and not moving then
			pose.y = hop(((round % 1) - 0.5) / 0.5 * 3 % 1, 0.8) * (setting.height or 0.5) -- so happy
		end
		return
	end
	-- From the counter around the others to the end.
	local back = (count - 1) * gap
	local way = (count - slot) * (2 * side + back)
	if way < side then
		pose.x, pose.yaw = way, along(1, 0)
	elseif way < side + back then
		pose.x, pose.z, pose.yaw = side, way - side, along(0, 1)
	else
		pose.x, pose.z, pose.yaw = 2 * side + back - way, back, along(-1, 0)
	end
	pose.lively = 1.5
end

-- Bathing: pops out of the water, dives, floats. `height` 0 = the surface is the anchor.
function dances.splash(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local radius = setting.radius or 5
	local angle = TAU * (index - 1) / count + 0.25 * sin(time * 0.4 + index)
	local reach = radius * (0.8 + 0.2 * sin(time * 0.33 + index * 1.9))
	pose.x, pose.z = sin(angle) * reach, cos(angle) * reach
	pose.yaw = angle
	local round = time / (setting.tempo or 3.6) + (index - 1) / count
	local u = round % 1
	if u < 0.3 then
		local lift = hop(u / 0.3, 1)
		pose.y = lift * (setting.height or 3.5) - 0.5
		pose.pitch = 0.5 - u / 0.3
	elseif u < 0.55 then
		pose.y = -0.5 - 1.1 * sin((u - 0.3) / 0.25 * math.pi)
	else
		pose.y = -0.5 + 0.12 * sin((u - 0.55) / 0.45 * TAU)
	end
	pose.beat = floor(round + 0.7)
	pose.lively = 0
end

-- A band in a row, front to the audience. They sway together; every eighth beat a solo with a spin.
function dances.stage(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local gap = setting.gap or 3
	pose.x = (index - 1 - (count - 1) / 2) * gap
	pose.z = abs(pose.x) * -0.15 -- a slight bow
	local beat = time / 0.6
	local lift, squash = hop((beat + index * 0.5) % 1, 0.6)
	pose.y, pose.squash = lift * 0.35, squash
	pose.roll = 0.13 * sin(beat / 2 * TAU / 2)
	pose.beat = floor(beat + 0.4 + index * 0.5)
	local solo = beat / 8
	if floor(solo) % count == index - 1 then
		pose.yaw = smooth(solo % 1 * 2) * TAU
		pose.y = lift * (setting.height or 1.2)
	end
	pose.lively = 0
end

-- Synchronized swimming: the flower opens and closes while it turns, and all pop up at once.
function dances.swim(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local radius = (setting.radius or 7) * (0.7 + 0.3 * sin(time * 0.8))
	local angle = TAU * (index - 1) / count + time * 0.25
	pose.x, pose.z = sin(angle) * radius, cos(angle) * radius
	local round = time / (setting.tempo or 6)
	local u = round % 1
	pose.yaw = angle + smooth((u - 0.45) / 0.25) * TAU
	pose.y = -0.5
	if u > 0.8 then
		pose.y += hop((u - 0.8) / 0.2, 1) * (setting.height or 2.6)
	end
	pose.beat = floor(round)
	pose.lively = 0
end

-- Down a slide, and back to the top in a bubble. The points run downhill and are relative to the anchor.
function dances.ride(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local route = routeOf(setting)
	local points = route.points
	local speed = setting.tempo or 20
	local down, up = route.length / speed, max(4, route.length / 11)
	local period = down + up + 1.2
	local round = time / period + (index - 1) / count
	local clock = (round % 1) * period
	local start, goal = points[1], points[#points]
	pose.beat = floor(round) * 2
	if clock < 0.6 then
		local _, direction = Route.at(route, 0)
		pose.x, pose.z, pose.floor = start.X, start.Z, start.Y
		pose.yaw = along(direction.X, direction.Z)
		pose.y = hop(clock / 0.6, 1) * 0.8
	elseif clock < 0.6 + down then
		local distance = (clock - 0.6) * speed
		local position, direction = Route.at(route, distance)
		pose.x, pose.z, pose.floor = position.X, position.Z, position.Y
		pose.yaw = along(direction.X, direction.Z)
		pose.pitch = 0.25 -- leans back, feet first
		pose.lively = 0
	else
		-- At the bottom for a moment, then up in a high arc beside the slide.
		pose.beat += 1
		local w = smooth((clock - 1.2 - down) / up)
		local way = goal:Lerp(start, w)
		local dx, dz = start.X - goal.X, start.Z - goal.Z
		local flat = max(math.sqrt(dx * dx + dz * dz), 0.1)
		local side = sin(w * math.pi) * 7
		pose.x, pose.z = way.X - dz / flat * side, way.Z + dx / flat * side
		pose.floor = way.Y
		pose.y = sin(w * math.pi) * 5
		pose.yaw = along(dx, dz)
		pose.bubble = w > 0.001 and w < 0.999
		pose.lively = if pose.bubble then 0.2 else 1.2
	end
end

local function tagPlace(setting: Setting, t: number): (number, number)
	local rx = setting.radius or 9
	local rz = setting.radiusZ or rx
	return sin(t * 0.83) * rx, sin(t * 1.27 + 1) * rz
end

-- Tag: the first one runs, the others are always a moment behind.
function dances.tag(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local radius = max(setting.radius or 9, setting.radiusZ or 0)
	local clock = time * (setting.tempo or 6) / radius - (index - 1) * (setting.gap or 3) / radius
	clock += 0.12 * sin(time * 0.7 + index * 1.3)
	local x, z = tagPlace(setting, clock)
	local nextX, nextZ = tagPlace(setting, clock + 0.02)
	pose.x, pose.z = x, z
	pose.yaw = along(nextX - x, nextZ - z)
	pose.lively = 1.7
end

-- Each in its own bubble, slowly up and down.
function dances.drift(setting: Setting, index: number, count: number, time: number, pose: Pose)
	local radius = setting.radius or 6
	local angle = TAU * (index - 1) / count + time * 0.07
	local reach = radius * (0.75 + 0.25 * sin(time * 0.21 + index * 2.4))
	pose.x, pose.z = sin(angle) * reach, cos(angle) * reach
	pose.y = 2 + (setting.height or 6) * (0.5 + 0.5 * sin(time * 0.35 + index * 1.7))
	pose.yaw = angle + 0.6 * sin(time * 0.3 + index)
	pose.roll = 0.12 * sin(time * 0.9 + index)
	pose.bubble = true
	pose.lively = 0.2
end

Choreo.kinds = {
	"circle", "line", "race", "sit", "jump", "hide", "sleep", "queue", "splash", "stage", "swim", "ride", "tag", "drift",
} :: { Kind }
table.freeze(Choreo.kinds)

-- Writes the pose of one member into `pose`. Unknown kinds stand in the middle.
function Choreo.pose(setting: Setting, index: number, count: number, time: number, pose: Pose)
	reset(pose)
	local dance = dances[setting.kind]
	if dance then
		dance(setting, index, count, time, pose)
	end
	-- Server time is a huge number: as an angle it would lose its precision inside a CFrame.
	pose.yaw = (pose.yaw + math.pi) % TAU - math.pi
end

-- How far from its centre a scene reaches, measured over a few minutes. For the spec and for checks of the map.
function Choreo.reach(setting: Setting, count: number): number
	local pose = Choreo.new()
	local reach = 0
	for step = 0, 400 do
		for index = 1, count do
			Choreo.pose(setting, index, count, step * 0.37, pose)
			reach = max(reach, math.sqrt(pose.x * pose.x + pose.z * pose.z))
		end
	end
	return reach
end

return table.freeze(Choreo)
