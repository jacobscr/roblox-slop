--!strict
-- Ways through the world as pure functions of time: polylines, timetables with stops, strolls, and the flights
-- of the visitor rockets. Same server time, same answer on every client, so nothing has to be sent.

export type Route = {
	points: { Vector3 },
	starts: { number }, -- way from the first point to each point
	length: number,
	closed: boolean,
}
-- One leg: wait at `from`, then drive `length` studs.
export type Leg = { from: number, length: number, begins: number, travel: number }
export type Timetable = { legs: { Leg }, period: number, wait: number, speed: number, ramp: number }
export type Flight = {
	index: number,
	phase: "away" | "landing" | "parked" | "leaving",
	progress: number, -- 0..1 within the phase
	elapsed: number, -- seconds since the landing began, negative before
}
export type FlightPlan = { slot: number, jitter: number, landing: number, parked: number, leaving: number, seed: number }

local Route = {}

function Route.new(points: { Vector3 }, closed: boolean): Route
	assert(#points >= 2, "Route.new needs two points")
	local starts: { number } = { 0 }
	for index = 2, #points do
		starts[index] = starts[index - 1] + (points[index] - points[index - 1]).Magnitude
	end
	local length = starts[#starts]
	if closed then
		length += (points[1] - points[#points]).Magnitude
	end
	return { points = points, starts = starts, length = length, closed = closed }
end

local function pointAt(route: Route, distance: number): Vector3
	local along = if route.closed then distance % route.length else math.clamp(distance, 0, route.length)
	-- Binary search for the last point that is not behind `along`.
	local low, high = 1, #route.starts
	while low < high do
		local middle = math.ceil((low + high) / 2)
		if route.starts[middle] <= along then
			low = middle
		else
			high = middle - 1
		end
	end
	local from = route.points[low]
	local to = route.points[low + 1]
	if to == nil then
		if not route.closed then
			return from
		end
		to = route.points[1]
	end
	local span = (to - from).Magnitude
	return if span > 0 then from:Lerp(to, (along - route.starts[low]) / span) else from
end

-- Position and flat direction (unit) at a distance along the way. Corners are cut within `round` studs.
function Route.at(route: Route, distance: number, round: number?): (Vector3, Vector3)
	local reach = math.max(round or 2, 0.05)
	local behind, ahead = pointAt(route, distance - reach), pointAt(route, distance + reach)
	local position = (behind + ahead) / 2
	if not route.closed and (distance < reach or distance > route.length - reach) then
		position = pointAt(route, distance) -- the ends are exact
	end
	local flat = Vector3.new(ahead.X - behind.X, 0, ahead.Z - behind.Z)
	return position, if flat.Magnitude > 0.001 then flat.Unit else Vector3.new(0, 0, -1)
end

-- Distance along the way of the point closest to `position`, measured flat. For players who ride along.
function Route.nearest(route: Route, position: Vector3): number
	local best, found = math.huge, 0
	local count = #route.points
	for index = 1, if route.closed then count else count - 1 do
		local from = route.points[index]
		local to = route.points[index % count + 1]
		local dx, dz = to.X - from.X, to.Z - from.Z
		local square = dx * dx + dz * dz
		local share = if square > 0
			then math.clamp(((position.X - from.X) * dx + (position.Z - from.Z) * dz) / square, 0, 1)
			else 0
		local x, z = from.X + dx * share - position.X, from.Z + dz * share - position.Z
		local distance = x * x + z * z
		if distance < best then
			best = distance
			found = route.starts[index] + (to - from).Magnitude * share
		end
	end
	return found
end

-- Timetables ----------------------------------------------------------------

-- `stops` are distances along a closed way, ascending. `ramp` = seconds from standing to full speed.
function Route.timetable(length: number, stops: { number }, speed: number, ramp: number, wait: number): Timetable
	local legs: { Leg } = {}
	local begins = 0
	for index, from in stops do
		local after = stops[index + 1] or (stops[1] + length)
		local way = after - from
		assert(way > 0, "Route.timetable: stops must ascend")
		local travel = if way >= speed * ramp then way / speed + ramp else 2 * math.sqrt(way * ramp / speed)
		table.insert(legs, { from = from, length = way, begins = begins, travel = travel })
		begins += wait + travel
	end
	return { legs = legs, period = begins, wait = wait, speed = speed, ramp = ramp }
end

-- Where a vehicle is: distance along the way (may exceed the length), speed, the stop it stands at or nil,
-- the stop it drives to or stands at, and seconds until it moves or arrives.
function Route.ride(plan: Timetable, time: number): (number, number, number?, number, number)
	local now = time % plan.period
	local index = #plan.legs
	while index > 1 and plan.legs[index].begins > now do
		index -= 1
	end
	local leg = plan.legs[index]
	local since = now - leg.begins
	if since < plan.wait then
		return leg.from, 0, index, index, plan.wait - since
	end
	local t = math.min(since - plan.wait, leg.travel)
	local accel = plan.speed / plan.ramp
	local left = leg.travel - t
	local ramp = math.min(plan.ramp, leg.travel / 2)
	local distance, speed
	if t < ramp then
		distance, speed = accel * t * t / 2, accel * t
	elseif left < ramp then
		distance, speed = leg.length - accel * left * left / 2, accel * left
	else
		distance, speed = accel * ramp * ramp / 2 + plan.speed * (t - ramp), plan.speed
	end
	return leg.from + distance, speed, nil, index % #plan.legs + 1, left
end

-- A walk along the whole way that takes exactly `duration`: the time left over is spent at the stops.
-- Returns the distance and the stop it stands at, or nil while walking.
function Route.stroll(length: number, stops: { number }, speed: number, duration: number, elapsed: number): (number, number?)
	if elapsed <= 0 then
		return 0, nil
	elseif elapsed >= duration then
		return length, nil
	end
	local walking = math.min(length / speed, duration * 0.85) -- hurries when there is little time
	local pace = length / walking
	local pause = if #stops > 0 then (duration - walking) / #stops else 0
	local clock = elapsed
	local done = 0
	for index, stop in stops do
		local needed = (stop - done) / pace
		if clock < needed then
			return done + clock * pace, nil
		end
		clock -= needed
		if clock < pause then
			return stop, index
		end
		clock -= pause
		done = stop
	end
	return math.min(length, done + clock * pace), nil
end

-- Chance and flights ----------------------------------------------------------

local PRIME = 65521

-- 0..1, always the same for the same two whole numbers.
function Route.chance(number: number, seed: number): number
	local n = number % PRIME
	local s = seed % 997 + 1
	return ((n * n % PRIME) * 31 + n * 7919 + s * 10007 + (n * s % 251) * 613) % PRIME / PRIME
end

-- When the flight in slot `index` begins to land. Two flights are slot - jitter to slot + jitter seconds apart.
function Route.flightStart(plan: FlightPlan, index: number): number
	return index * plan.slot + Route.chance(index, plan.seed) * plan.jitter
end

-- Each flight lies completely inside its own slot, see the spec.
function Route.flight(plan: FlightPlan, time: number): Flight
	local index = math.floor(time / plan.slot)
	local elapsed = time - Route.flightStart(plan, index)
	local function state(phase: any, progress: number): Flight
		return { index = index, phase = phase, progress = progress, elapsed = elapsed }
	end
	if elapsed < 0 then
		return state("away", 0)
	elseif elapsed < plan.landing then
		return state("landing", elapsed / plan.landing)
	end
	local parked = elapsed - plan.landing
	if parked < plan.parked then
		return state("parked", parked / plan.parked)
	end
	local leaving = parked - plan.parked
	if leaving < plan.leaving then
		return state("leaving", leaving / plan.leaving)
	end
	return state("away", 1)
end

-- Guests of flight `index`: they get off `out` seconds after touchdown and are back `out` seconds before the NEXT
-- rocket leaves. Returns when their walk begins and how long it takes.
function Route.visit(plan: FlightPlan, index: number, out: number): (number, number)
	local begins = Route.flightStart(plan, index) + plan.landing + out
	local ends = Route.flightStart(plan, index + 1) + plan.landing + plan.parked - out
	return begins, ends - begins
end

return table.freeze(Route)
