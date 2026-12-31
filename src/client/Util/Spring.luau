--!strict
-- Small damped spring for one number. No allocations after creation.
-- speed = angular frequency (higher = snappier), damping 1 = no overshoot, 0.5 = bouncy.

export type Spring = {
	value: number,
	velocity: number,
	target: number,
	speed: number,
	damping: number,
}

local MAX_STEP = 1 / 60
local MAX_FRAME = 0.1

local Spring = {}

function Spring.new(value: number, speed: number, damping: number): Spring
	return { value = value, velocity = 0, target = value, speed = speed, damping = damping }
end

-- Jumps to a value and stops there.
function Spring.snap(spring: Spring, value: number)
	spring.value = value
	spring.target = value
	spring.velocity = 0
end

-- calm = true removes the overshoot (reduced motion).
function Spring.step(spring: Spring, deltaTime: number, calm: boolean): number
	local left = math.min(deltaTime, MAX_FRAME)
	local damping = if calm then math.max(1, spring.damping) else spring.damping
	while left > 1e-6 do
		local dt = math.min(left, MAX_STEP)
		local pull = (spring.target - spring.value) * spring.speed * spring.speed
		local drag = 2 * damping * spring.speed * spring.velocity
		spring.velocity += (pull - drag) * dt
		spring.value += spring.velocity * dt
		left -= dt
	end
	return spring.value
end

return table.freeze(Spring)
