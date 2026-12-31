--!strict
-- The maths behind the decoration that never stops moving (ScenicController): where a wheel, a flag, a cloud,
-- a butterfly or a jumping fish is at a given time. No services, no state, no value.
-- Attributes come from the world builder and are treated as untrusted: wrong ones fall back to a default.

export type MotionKind = "spin" | "swing" | "bob" | "flag" | "orbit"
export type MotionSpec = {
	motion: MotionKind,
	axis: Vector3, -- in the pivot's own space, for spin and swing
	speed: number, -- degrees per second, for spin and orbit
	amount: number, -- degrees, for bob studs
	seconds: number, -- one period
	range: number, -- wakes up this near
	center: Vector3, -- of an orbit
}
export type SwarmKind = "butterfly" | "firefly" | "bubble" | "fish" | "petal" | "bird"
export type ZoneSpec = { kind: SwarmKind, count: number, radius: number }

local TAU = 2 * math.pi

local MOTIONS: { [string]: MotionKind } = { spin = "spin", swing = "swing", bob = "bob", flag = "flag", orbit = "orbit" }
local KINDS: { [string]: SwarmKind } = {
	butterfly = "butterfly", firefly = "firefly", bubble = "bubble", fish = "fish", petal = "petal", bird = "bird",
}
local AXES: { [string]: Vector3 } = { X = Vector3.xAxis, Y = Vector3.yAxis, Z = Vector3.zAxis }

local MAX_RANGE = 3000
local AMOUNTS: { [string]: number } = { swing = 6, bob = 0.5, flag = 14 }
local PERIODS: { [string]: number } = { swing = 4, bob = 4, flag = 2 }
local SPEEDS: { [string]: number } = { spin = 30, orbit = 0.5 }

local CALM_SPIN = 25 -- degrees per second; reduced motion never turns faster
local CALM_PERIOD = 4 -- seconds; reduced motion never swings faster
local CALM_STRENGTH = 0.5

local NEAR, MIDDLE = 80, 160 -- studs from the camera
local BEHIND_EVERY = 8
local BEHIND_CLEAR = 14 -- this near it always counts as visible
local EDGE = 0.35 -- cosine of the angle at the edge of a wide screen, with some reserve

local Scenic = {}

local function number(value: any, default: number, low: number, high: number): number
	if type(value) ~= "number" or value ~= value then
		return default
	end
	return math.clamp(value, low, high)
end

-- Attributes -------------------------------------------------------------------

-- nil = unknown motion, or an orbit without a centre.
function Scenic.readMotion(attributes: { [string]: any }): MotionSpec?
	local name = attributes.Motion
	local motion = if type(name) == "string" then MOTIONS[name] else nil
	if motion == nil then
		return nil
	end
	local center = attributes.Center
	if motion == "orbit" and typeof(center) ~= "Vector3" then
		return nil
	end
	local axis = attributes.Axis
	return {
		motion = motion,
		axis = (if type(axis) == "string" then AXES[axis] else nil) or Vector3.zAxis,
		speed = number(attributes.Speed, SPEEDS[motion] or 0, -720, 720),
		amount = number(attributes.Amount, AMOUNTS[motion] or 0, -180, 180),
		seconds = number(attributes.Seconds, PERIODS[motion] or 4, 0.2, 600),
		range = number(attributes.Range, 200, 10, MAX_RANGE),
		center = if typeof(center) == "Vector3" then center else Vector3.zero,
	}
end

function Scenic.readZone(attributes: { [string]: any }): ZoneSpec?
	local name = attributes.Kind
	local kind = if type(name) == "string" then KINDS[name] else nil
	if kind == nil then
		return nil
	end
	return {
		kind = kind,
		count = math.floor(number(attributes.Count, 5, 0, 12)),
		radius = number(attributes.Radius, 14, 2, 60),
	}
end

-- Movers -----------------------------------------------------------------------

-- 0 .. 2 pi, always the same for the same place and very different one stud further.
function Scenic.phase(position: Vector3): number
	return (position.X * 12.9898 + position.Y * 37.719 + position.Z * 78.233) % TAU
end

-- How fast the own time of a mover runs.
function Scenic.rate(spec: MotionSpec, calm: boolean): number
	if not calm or spec.motion == "orbit" then
		return 1
	elseif spec.motion == "spin" then
		return CALM_SPIN / math.max(math.abs(spec.speed), CALM_SPIN)
	end
	return math.min(1, spec.seconds / CALM_PERIOD)
end

-- Where the strength of a mover goes to.
function Scenic.strength(spec: MotionSpec, calm: boolean): number
	return if calm and spec.motion ~= "spin" and spec.motion ~= "orbit" then CALM_STRENGTH else 1
end

-- The moved pivot. Time 0 with strength 0 is exactly the rest pose, so waking up never jumps.
function Scenic.pose(spec: MotionSpec, pivot: CFrame, time: number, phase: number, strength: number): CFrame
	local motion = spec.motion
	if motion == "spin" then
		local angle = (math.rad(spec.speed) * time + (phase - math.pi) * strength) % TAU
		return pivot * CFrame.fromAxisAngle(spec.axis, angle)
	elseif motion == "orbit" then
		local turn = CFrame.Angles(0, (math.rad(spec.speed) * time) % TAU, 0)
		return CFrame.new(spec.center + turn * (pivot.Position - spec.center)) * turn * pivot.Rotation
	end
	local wave = time * TAU / spec.seconds + phase
	if motion == "bob" then
		return pivot + Vector3.new(0, math.sin(wave) * spec.amount * strength, 0)
	end
	local reach = math.rad(spec.amount) * strength
	if motion == "swing" then
		return pivot * CFrame.fromAxisAngle(spec.axis, math.sin(wave) * reach)
	end
	-- flag: three waves that never meet again look like wind
	local flutter = math.sin(wave) * 0.6 + math.sin(wave * 2.3 + phase) * 0.28 + math.sin(wave * 5.1) * 0.12
	return pivot * CFrame.Angles(0, flutter * reach, math.sin(wave * 1.7 + phase) * reach * 0.25)
end

-- Every how many frames something is worth an update. `ahead` = its distance along the view direction,
-- negative behind the camera; `size` = its own radius.
function Scenic.rhythm(distance: number, ahead: number, size: number): number
	if distance > BEHIND_CLEAR + size and ahead < distance * EDGE - size then
		return BEHIND_EVERY
	end
	return if distance <= NEAR then 1 elseif distance <= MIDDLE then 2 else 4
end

-- Swarms -----------------------------------------------------------------------

-- What a zone shows right now; nil = asleep.
function Scenic.kindNow(kind: SwarmKind, night: boolean): SwarmKind?
	if kind == "butterfly" and night then
		return "firefly"
	elseif kind == "firefly" and not night then
		return nil
	end
	return kind
end

function Scenic.crowd(kind: SwarmKind, count: number, less: boolean): number
	local wanted = count
	if count > 0 and kind == "fish" then
		wanted = math.min(count, 2)
	elseif count > 0 and kind == "bird" then
		wanted = math.clamp(count, 3, 6)
	end
	return if less then math.ceil(wanted / 2) else wanted
end

-- A curvy way that stays inside the radius and between low and high. Offset from the middle of the zone.
function Scenic.flutter(time: number, phase: number, radius: number, low: number, high: number): Vector3
	local x = math.sin(time * 0.5 + phase) * 0.6 + math.sin(time * 1.13 + phase * 2.7) * 0.4
	local z = math.cos(time * 0.43 + phase * 1.6) * 0.6 + math.cos(time * 0.97 + phase * 1.9) * 0.4
	local y = 0.5 + math.sin(time * 0.71 + phase * 3.1) * 0.35 + math.sin(time * 2.9 + phase) * 0.15
	return Vector3.new(x * radius * 0.7, low + (high - low) * y, z * radius * 0.7)
end

-- A place on a flying circle and the yaw that looks along it. `turn` is 1 or -1, the direction.
function Scenic.circle(angle: number, radius: number, turn: number): (Vector3, number)
	local sin, cos = math.sin(angle), math.cos(angle)
	return Vector3.new(sin * radius, 0, cos * radius), math.atan2(-turn * cos, turn * sin)
end

-- A jump out of the water, t 0..1: way along the jump (0 = middle), height over the water, pitch of the nose.
function Scenic.leap(t: number, reach: number, lift: number, depth: number): (number, number, number)
	local rise = 4 * (lift + depth)
	return (t - 0.5) * reach, rise * t * (1 - t) - depth, math.atan2(rise * (1 - 2 * t), reach)
end

-- The t at which the fish leaves the water; it is back at 1 - t.
function Scenic.leapSurface(lift: number, depth: number): number
	return (1 - math.sqrt(1 - depth / (lift + depth))) / 2
end

-- 0..1: grows in at the start of a life, fades out at its end.
function Scenic.fade(age: number, life: number, fadeIn: number, fadeOut: number): number
	return math.clamp(math.min(age / fadeIn, (life - age) / fadeOut), 0, 1)
end

return table.freeze(Scenic)
