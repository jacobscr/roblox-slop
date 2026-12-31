--!strict
-- The flight model and every rule of flying that client and server have to agree on. Pure functions, no services.
-- Arcade on purpose: the ship flies where its nose points, stops when nobody steers, and levels itself.
-- Yaw and pitch follow CFrame.fromOrientation(pitch, yaw, roll); front is -Z.

local Flight = require(script.Parent.Parent.Config.Flight)

export type Limits = { -- one rocket in one region
	cruise: number,
	boost: number, -- top speed with boost
	accel: number,
	brake: number,
	turn: number,
	pitch: number,
}
export type Input = {
	steer: Vector2, -- x right, y nose up; length 0 to 1
	go: boolean,
	boost: boolean,
	brake: boolean,
}
export type State = {
	yaw: number,
	pitch: number,
	roll: number,
	steer: Vector2, -- eased
	velocity: Vector3,
	energy: number, -- boost, 0 to 1
	boosting: boolean,
}
export type Zone = { id: string, position: Vector3, radius: number, inner: number, minRocket: number, priority: number }
export type EntryLook = { glow: number, cloud: number, shake: number, covered: boolean, finished: boolean }

local FlightSim = {}

local HANDLING = Flight.handling

-- Helpers --------------------------------------------------------------------

function FlightSim.blend(rate: number, deltaTime: number): number
	return 1 - math.exp(-rate * deltaTime)
end

function FlightSim.isFinite(value: Vector3): boolean
	local sum = value.X + value.Y + value.Z
	return sum == sum and math.abs(value.X) < 1e6 and math.abs(value.Y) < 1e6 and math.abs(value.Z) < 1e6
end

-- 0 below `low`, 1 above `high`, a straight line between.
function FlightSim.ramp(value: number, low: number, high: number): number
	if high <= low then
		return if value >= high then 1 else 0
	end
	return math.clamp((value - low) / (high - low), 0, 1)
end

function FlightSim.rocket(level: number): Flight.RocketNumbers
	return Flight.rockets[math.clamp(math.floor(level), 0, #Flight.rockets - 1) + 1]
end

-- speedMult: tides in space make every rocket faster.
function FlightSim.limits(level: number, inSpace: boolean, speedMult: number?): Limits
	local rocket = FlightSim.rocket(level)
	local cruise = if inSpace then rocket.cruise else rocket.siteCruise
	local boost = cruise * (if inSpace then rocket.boost else rocket.siteBoost)
	local mult = if inSpace then math.clamp(speedMult or 1, 1, HANDLING.speedMultMax) else 1
	return {
		cruise = cruise * mult,
		boost = boost * mult,
		accel = rocket.accel,
		brake = rocket.brake,
		turn = rocket.turn,
		pitch = rocket.pitch,
	}
end

-- Flight ------------------------------------------------------------------------

function FlightSim.angles(look: Vector3): (number, number)
	if look.Magnitude < 1e-4 then
		return 0, 0
	end
	local unit = look.Unit
	return math.atan2(-unit.X, -unit.Z), math.asin(math.clamp(unit.Y, -1, 1))
end

function FlightSim.newState(look: Vector3): State
	local yaw, pitch = FlightSim.angles(look)
	return {
		yaw = yaw,
		pitch = math.clamp(pitch, -HANDLING.maxPitch, HANDLING.maxPitch),
		roll = 0,
		steer = Vector2.zero,
		velocity = Vector3.zero,
		energy = 1,
		boosting = false,
	}
end

function FlightSim.look(state: State): Vector3
	local flat = math.cos(state.pitch)
	return Vector3.new(-math.sin(state.yaw) * flat, math.sin(state.pitch), -math.cos(state.yaw) * flat)
end

function FlightSim.orientation(state: State): CFrame
	return CFrame.fromOrientation(state.pitch, state.yaw, state.roll)
end

-- Moves an angle towards 0 by at most rate * deltaTime.
function FlightSim.autoLevel(angle: number, rate: number, deltaTime: number): number
	local most = rate * deltaTime
	if math.abs(angle) <= most then
		return 0
	end
	return angle - math.sign(angle) * most
end

-- Cuts out the dead zone and keeps the length at 1 or less.
function FlightSim.cleanSteer(steer: Vector2): Vector2
	local size = steer.Magnitude
	if size ~= size or size <= HANDLING.deadZone then
		return Vector2.zero
	end
	return steer / size * math.min(1, (size - HANDLING.deadZone) / (1 - HANDLING.deadZone))
end

-- Turns the ship. Without any vertical steering the nose comes back to level.
function FlightSim.turn(state: State, limits: Limits, steer: Vector2, deltaTime: number)
	state.steer = state.steer:Lerp(steer, FlightSim.blend(HANDLING.steerEase, deltaTime))
	state.yaw = (state.yaw - state.steer.X * limits.turn * deltaTime + math.pi) % (2 * math.pi) - math.pi
	if math.abs(steer.Y) > 0.01 then
		state.pitch =
			math.clamp(state.pitch + state.steer.Y * limits.pitch * deltaTime, -HANDLING.maxPitch, HANDLING.maxPitch)
	else
		state.pitch = FlightSim.autoLevel(state.pitch, HANDLING.levelRate, deltaTime)
	end
	local bank = -state.steer.X * HANDLING.bank
	state.roll += (bank - state.roll) * FlightSim.blend(HANDLING.bankEase, deltaTime)
end

-- One frame of free flight. Changes `state`; state.velocity is what the ship should do now.
function FlightSim.step(state: State, limits: Limits, input: Input, deltaTime: number)
	FlightSim.turn(state, limits, FlightSim.cleanSteer(input.steer), deltaTime)

	local wants = input.boost and not input.brake
	state.boosting = wants and (state.energy >= HANDLING.boostRestart or (state.boosting and state.energy > 0))
	if state.boosting then
		state.energy = math.max(0, state.energy - deltaTime / HANDLING.boostTime)
	else
		state.energy = math.min(1, state.energy + deltaTime / HANDLING.boostRefill)
	end

	local speed = 0
	if state.boosting then
		speed = limits.boost
	elseif (input.go or input.boost) and not input.brake then
		speed = limits.cruise
	end
	local rate = if speed > 0 then limits.accel elseif input.brake then limits.brake else HANDLING.coast
	state.velocity = state.velocity:Lerp(FlightSim.look(state) * speed, FlightSim.blend(rate, deltaTime))
	if speed == 0 and state.velocity.Magnitude < 0.2 then
		state.velocity = Vector3.zero
	end
end

-- commanded = what we asked for last frame, actual = what the physics made of it. A sudden loss means a bump:
-- the ship drifts back softly. Returns the new velocity and whether it bumped.
function FlightSim.softBounce(commanded: Vector3, actual: Vector3): (Vector3, boolean)
	local speed = commanded.Magnitude
	if speed < HANDLING.bounceMin or not FlightSim.isFinite(actual) then
		return commanded, false
	end
	local lost = commanded - actual
	if lost:Dot(commanded.Unit) < speed * HANDLING.bounceDrop then
		return commanded, false
	end
	-- `lost` points into the obstacle, so the way back is against it.
	return actual * 0.5 - lost.Unit * speed * HANDLING.bounceKeep, true
end

-- Bounds ------------------------------------------------------------------------

-- A soft border around the middle of `offset`: from `soft` on, movement outwards fades and a push inwards grows; at
-- `hard` nothing goes out any more. Returns the velocity and the strength 0 to 1.
function FlightSim.softBounds(velocity: Vector3, offset: Vector3, soft: number, hard: number, push: number): (Vector3, number)
	local distance = offset.Magnitude
	local strength = FlightSim.ramp(distance, soft, hard)
	if strength <= 0 or distance < 1e-3 then
		return velocity, 0
	end
	local out = offset / distance
	local outward = math.max(0, velocity:Dot(out))
	return velocity - out * (outward * strength + push * strength * strength), strength
end

-- The opposite: keeps the ship out of a ball (planets, zones that need a better rocket).
function FlightSim.keepOut(velocity: Vector3, offset: Vector3, radius: number, band: number, push: number): (Vector3, number)
	local distance = offset.Magnitude
	if distance >= radius + band then
		return velocity, 0
	end
	local strength = 1 - FlightSim.ramp(distance, radius, radius + band)
	local out = if distance > 1e-3 then offset / distance else Vector3.yAxis
	local inward = math.max(0, -velocity:Dot(out))
	return velocity + out * (inward * strength + push * strength * strength), strength
end

-- Above a site only the sideways distance counts. floor = lowest allowed height, for a closed cloud deck.
function FlightSim.siteBounds(velocity: Vector3, offset: Vector3, floor: number?): (Vector3, number)
	local site = Flight.site
	local flat = Vector3.new(offset.X, 0, offset.Z)
	local result, strength = FlightSim.softBounds(velocity, flat, site.soft, site.hard, site.push)
	if floor then
		local height = offset.Y - floor
		if height < 40 then
			-- Reaches exactly 0 at the floor and lifts below it.
			result = Vector3.new(result.X, math.max(result.Y, -height), result.Z)
		end
	end
	return result, strength
end

-- Space: outer edge, reach of the rocket, planets. Returns velocity, edge strength, range strength.
function FlightSim.spaceBounds(velocity: Vector3, position: Vector3, level: number): (Vector3, number, number)
	local space = Flight.space
	local range = FlightSim.rocket(level).range
	local result, edge =
		FlightSim.softBounds(velocity, position - space.center, space.radius - space.edge, space.radius, space.push)
	local reached
	result, reached =
		FlightSim.softBounds(result, position - space.rangeFrom, range - space.rangeBand, range, space.push)
	for _, planet in space.planets do
		result = (FlightSim.keepOut(result, position - planet, space.globeRadius, space.globeMargin, space.push))
	end
	return result, edge, reached
end

-- Zones and gates ---------------------------------------------------------------

-- The place a ship is in. Higher priority wins (SpaceSpot over SpaceZone), then the smaller ball.
-- Returns the id or nil, locked (it needs a better rocket), blocked (inside a planet or the station: no catching).
-- nil without blocked means open space.
function FlightSim.pickZone(position: Vector3, level: number, zones: { Zone }): (string?, boolean, boolean)
	local best: Zone? = nil
	local blocked = false
	for _, zone in zones do
		local distance = (position - zone.position).Magnitude
		if distance < zone.inner then
			blocked = true -- inside a planet or the station
		elseif distance <= zone.radius then
			if
				best == nil
				or zone.priority > best.priority
				or (zone.priority == best.priority and zone.radius < best.radius)
			then
				best = zone
			end
		end
	end
	if best == nil then
		return nil, false, blocked
	end
	return best.id, level < best.minRocket, blocked
end

-- Away from the nearest planet: that is where a ship leaves a gate.
function FlightSim.gateOutward(gate: Vector3): Vector3
	local best, bestDistance = Vector3.new(0, 0, -1), math.huge
	for _, planet in Flight.space.planets do
		local offset = gate - planet
		if offset.Magnitude < bestDistance and offset.Magnitude > 1 then
			best, bestDistance = offset.Unit, offset.Magnitude
		end
	end
	return best
end

function FlightSim.gateExit(gate: Vector3, radius: number): (Vector3, Vector3)
	local out = FlightSim.gateOutward(gate)
	return gate + out * (radius + Flight.space.gateExit), out
end

-- Clouds ------------------------------------------------------------------------

function FlightSim.coverTime(calm: boolean): number
	return if calm then Flight.entry.coverCalm else Flight.entry.glow + Flight.entry.cover
end

-- elapsed = seconds since the start; openedAt = when the clouds were told to open (same clock), nil = not yet.
-- The clouds never open before they were closed.
function FlightSim.entryLook(elapsed: number, openedAt: number?, calm: boolean): EntryLook
	local entry = Flight.entry
	local cover = FlightSim.coverTime(calm)
	local closed = if calm then FlightSim.ramp(elapsed, 0, cover) else FlightSim.ramp(elapsed, entry.glow, cover)
	local openFrom = if openedAt then math.max(openedAt, cover) else math.huge
	local gone = FlightSim.ramp(elapsed, openFrom, openFrom + entry.open)
	local cloud = closed * (1 - gone)
	local glow = if calm then 0 else FlightSim.ramp(elapsed, 0, entry.glow) * (1 - gone)
	return {
		glow = glow,
		cloud = cloud,
		shake = glow * (1 - cloud * 0.6),
		covered = elapsed >= cover and gone <= 0,
		finished = gone >= 1,
	}
end

-- Landing -----------------------------------------------------------------------

local function towards(offset: Vector3, top: number): Vector3
	local distance = offset.Magnitude
	if distance < 1e-3 then
		return Vector3.zero
	end
	return offset / distance * math.min(top, distance * Flight.landing.slowDown + 1)
end

-- Autopilot over a site: up (or down) to a safe height, across, above the pad straight down.
-- pad = where the ship rests on the pad (middle of the hull), ground = height of the site origin.
-- Returns the velocity and "ready to set down".
function FlightSim.autoLand(position: Vector3, pad: Vector3, ground: number): (Vector3, boolean)
	local landing = Flight.landing
	local offset = pad - position
	local flat = Vector3.new(offset.X, 0, offset.Z)
	local side = flat.Magnitude
	local above = -offset.Y
	if side <= landing.touch and above <= landing.touch then
		return Vector3.zero, true
	elseif side <= landing.touch * 0.6 or (above < landing.hover and side <= landing.settleSide) then
		local down = math.min(landing.sideSpeed, math.max(landing.downSpeed, (above - landing.hover) * landing.slowDown))
		local soft = math.min(down, math.max(4, above * landing.slowDown))
		return Vector3.new(flat.X * 2, -soft, flat.Z * 2), false
	end
	local safe = math.max(ground + landing.cruiseHeight, pad.Y + landing.hover)
	-- Close to the pad there is nothing tall in the way (pads are free above), so a short hop stays low.
	if side <= landing.offer then
		safe = pad.Y + landing.hover
	end
	local lift = safe - position.Y
	if lift > 6 then
		return Vector3.new(0, math.min(landing.sideSpeed, lift * landing.slowDown + 1), 0), false
	end
	local across = towards(flat, landing.sideSpeed)
	local sink = if lift < -6 then math.max(-landing.sideSpeed, lift * 0.8) else lift
	return Vector3.new(across.X, sink, across.Z), false
end

-- Is the ship slow and right above the pad? Then it lands without a button.
function FlightSim.settles(position: Vector3, pad: Vector3, speed: number): boolean
	local landing = Flight.landing
	local offset = position - pad
	return speed <= landing.settleSpeed
		and Vector2.new(offset.X, offset.Z).Magnitude <= landing.settleSide
		and offset.Y >= -2
		and offset.Y <= landing.settleUp
end

-- Server ------------------------------------------------------------------------

function FlightSim.topSpeed(level: number, inSpace: boolean): number
	local top = FlightSim.limits(level, inSpace, HANDLING.speedMultMax).boost
	return if inSpace then top else math.max(top, Flight.launch.climb, Flight.landing.sideSpeed * 1.42)
end

-- Leaky bucket: `credit` studs fill up with time and empty with movement. Returns ok and the new credit.
-- One late packet with a big step passes, a steady cheat or a jump does not.
function FlightSim.checkMove(credit: number, moved: number, deltaTime: number, topSpeed: number): (boolean, number)
	local check = Flight.check
	local speed = topSpeed * check.tolerance
	local full = math.min(credit + speed * deltaTime, speed * check.burst)
	if moved ~= moved or moved > full + check.slack then
		return false, full
	end
	return true, math.max(0, full - moved)
end

function FlightSim.insideSpace(position: Vector3): boolean
	return (position - Flight.space.center).Magnitude <= Flight.space.radius + Flight.check.outside
end

function FlightSim.insideSite(position: Vector3, origin: Vector3): boolean
	local offset = position - origin
	return Vector2.new(offset.X, offset.Z).Magnitude <= Flight.site.hard + Flight.check.outside
		and offset.Y >= Flight.site.floor
		and offset.Y <= Flight.site.ceiling
end

function FlightSim.nearGate(position: Vector3, gate: Vector3, radius: number): boolean
	return (position - gate).Magnitude <= radius + Flight.check.outside
end

function FlightSim.nearPad(position: Vector3, pad: Vector3): boolean
	local offset = position - pad
	return Vector2.new(offset.X, offset.Z).Magnitude <= Flight.landing.reach
		and offset.Y >= -20
		and offset.Y <= Flight.landing.reachUp
end

return table.freeze(FlightSim)
