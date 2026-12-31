--!strict
-- Moving decoration: attributes, motions, update rhythm and the paths of the swarms.
local Shared = script.Parent.Parent
local Scenic = require(Shared.Logic.Scenic)

local TAU = 2 * math.pi

local function motion(attributes: { [string]: any }): Scenic.MotionSpec
	local spec = Scenic.readMotion(attributes)
	assert(spec, "motion is valid")
	return spec
end

-- Largest difference of position or direction.
local function gap(a: CFrame, b: CFrame): number
	return math.max(
		(a.Position - b.Position).Magnitude,
		(a.LookVector - b.LookVector).Magnitude,
		(a.UpVector - b.UpVector).Magnitude
	)
end

return function(t: any)
	-- Attributes -------------------------------------------------------------
	t.eq(Scenic.readMotion({}), nil, "no motion")
	t.eq(Scenic.readMotion({ Motion = "explode" }), nil, "unknown motion")
	t.eq(Scenic.readMotion({ Motion = 5 }), nil, "motion of a wrong type")
	t.eq(Scenic.readMotion({ Motion = "orbit" }), nil, "an orbit needs a centre")
	t.ok(Scenic.readMotion({ Motion = "orbit", Center = Vector3.zero }) ~= nil, "orbit with a centre")
	local plain = motion({ Motion = "spin" })
	t.ok(plain.axis == Vector3.zAxis and plain.range == 200, "defaults")
	t.ok(motion({ Motion = "spin", Axis = "Y" }).axis == Vector3.yAxis, "axis")
	t.ok(motion({ Motion = "spin", Axis = "Q" }).axis == Vector3.zAxis, "unknown axis")
	t.eq(motion({ Motion = "bob", Range = 99999 }).range, 3000, "range is capped")
	t.eq(motion({ Motion = "bob", Range = "far" }).range, 200, "range of a wrong type")
	t.ok(motion({ Motion = "swing", Seconds = 0 }).seconds > 0, "a period is never zero")
	t.eq(motion({ Motion = "swing", Amount = 0 / 0 }).amount, 6, "not a number")

	t.eq(Scenic.readZone({ Kind = "shark" }), nil, "unknown swarm")
	local zone = Scenic.readZone({ Kind = "petal" })
	t.ok(zone ~= nil and zone.count == 5 and zone.radius == 14, "zone defaults")
	local crowded = Scenic.readZone({ Kind = "petal", Count = 500, Radius = -3 })
	t.ok(crowded ~= nil and crowded.count == 12 and crowded.radius == 2, "zone limits")

	-- Movers -----------------------------------------------------------------
	local pivot = CFrame.new(120, 14, -80) * CFrame.Angles(0.2, 1.1, -0.3)
	local specs: { Scenic.MotionSpec } = {
		motion({ Motion = "spin", Speed = 40, Axis = "X" }),
		motion({ Motion = "swing", Amount = 10, Seconds = 3 }),
		motion({ Motion = "bob", Amount = 2, Seconds = 5 }),
		motion({ Motion = "flag", Amount = 20, Seconds = 1.5 }),
		motion({ Motion = "orbit", Speed = 2, Center = Vector3.new(10, 0, 10) }),
	}
	for _, spec in specs do
		t.near(gap(Scenic.pose(spec, pivot, 0, 2, 0), pivot), 0, 1e-3, spec.motion .. " starts at rest")
		for step = 0, 40 do
			local pose = Scenic.pose(spec, pivot, step * 0.37, 2, 1)
			if spec.motion == "orbit" then
				t.near(pose.Position.Y, pivot.Position.Y, 1e-3, "an orbit keeps its height")
				local before = (pivot.Position - spec.center) * Vector3.new(1, 0, 1)
				local now = (pose.Position - spec.center) * Vector3.new(1, 0, 1)
				t.near(now.Magnitude, before.Magnitude, 1e-2, "an orbit keeps its radius")
			elseif spec.motion == "bob" then
				local moved = pose.Position - pivot.Position
				t.ok(math.abs(moved.Y) <= 2.001 and math.abs(moved.X) + math.abs(moved.Z) < 1e-3, "bob goes up and down")
			else
				t.near((pose.Position - pivot.Position).Magnitude, 0, 1e-3, spec.motion .. " stays on its hinge")
			end
			if spec.motion == "swing" then
				local _, angle = pivot:ToObjectSpace(pose):ToAxisAngle()
				t.ok(math.abs(angle) <= math.rad(10) + 1e-3, "swing stays in its range")
			elseif spec.motion == "flag" then
				local _, angle = pivot:ToObjectSpace(pose):ToAxisAngle()
				t.ok(math.abs(angle) <= math.rad(20) * 1.25 + 1e-3, "a flag stays in its range")
			end
		end
	end
	local quarter = motion({ Motion = "spin", Speed = 90, Axis = "Y" })
	local turned = Scenic.pose(quarter, CFrame.identity, 1, math.pi, 1)
	t.near(gap(turned, CFrame.Angles(0, math.pi / 2, 0)), 0, 1e-4, "90 degrees per second")

	t.ok(Scenic.phase(Vector3.new(5, 0, 5)) == Scenic.phase(Vector3.new(5, 0, 5)), "same place, same phase")
	t.ok(math.abs(Scenic.phase(Vector3.new(5, 0, 5)) - Scenic.phase(Vector3.new(6, 0, 5))) > 0.1, "neighbours differ")
	local corner = Scenic.phase(Vector3.new(-300, -20, -300))
	t.ok(corner >= 0 and corner < TAU, "phase is never negative")

	local fast = motion({ Motion = "spin", Speed = -200 })
	t.near(math.abs(fast.speed) * Scenic.rate(fast, true), 25, 1e-6, "reduced motion turns slowly")
	t.eq(Scenic.rate(fast, false), 1, "normal motion")
	t.eq(Scenic.rate(motion({ Motion = "spin", Speed = 0 }), true), 1, "a wheel without speed")
	t.near(Scenic.rate(motion({ Motion = "flag", Seconds = 1 }), true), 0.25, 1e-6, "reduced motion waves slowly")
	t.eq(Scenic.strength(motion({ Motion = "swing" }), true), 0.5, "half the swing")
	t.eq(Scenic.strength(fast, true), 1, "a wheel has no half strength")

	-- Rhythm -----------------------------------------------------------------
	t.eq(Scenic.rhythm(50, 50, 1), 1, "near")
	t.eq(Scenic.rhythm(100, 100, 1), 2, "middle")
	t.eq(Scenic.rhythm(400, 400, 1), 4, "far")
	t.eq(Scenic.rhythm(50, -50, 1), 8, "behind the camera")
	t.eq(Scenic.rhythm(5, -5, 1), 1, "right behind the camera")
	t.eq(Scenic.rhythm(50, 0, 40), 1, "a big one still reaches into the picture")

	-- Swarms -----------------------------------------------------------------
	t.eq(Scenic.kindNow("butterfly", false), "butterfly", "butterflies by day")
	t.eq(Scenic.kindNow("butterfly", true), "firefly", "fireflies by night")
	t.eq(Scenic.kindNow("firefly", false), nil, "no fireflies by day")
	t.eq(Scenic.kindNow("fish", true), "fish", "fish at any time")
	t.eq(Scenic.crowd("fish", 9, false), 2, "two fish at most")
	t.eq(Scenic.crowd("fish", 9, true), 1, "one fish on weak devices")
	t.eq(Scenic.crowd("bird", 1, false), 3, "a flock has three birds")
	t.eq(Scenic.crowd("bird", 12, false), 6, "and never more than six")
	t.eq(Scenic.crowd("bird", 0, false), 0, "an empty zone stays empty")
	t.eq(Scenic.crowd("petal", 5, true), 3, "half, rounded up")

	for step = 0, 400 do
		local offset = Scenic.flutter(step * 0.31, step % 7, 14, 2, 7)
		t.ok(offset.Y >= 2 - 1e-3 and offset.Y <= 7 + 1e-3, "flutter height")
		t.ok(math.sqrt(offset.X ^ 2 + offset.Z ^ 2) <= 14, "flutter radius")
	end
	for _, turn in { 1, -1 } do
		for step = 0, 11 do
			local angle = step / 12 * TAU
			local place, yaw = Scenic.circle(angle, 20, turn)
			local ahead = Scenic.circle(angle + turn * 0.01, 20, turn)
			local look = CFrame.Angles(0, yaw, 0).LookVector
			t.near(place.Magnitude, 20, 1e-3, "circle radius")
			t.ok(look:Dot((ahead - place).Unit) > 0.99, "birds look where they fly")
		end
	end

	local surface = Scenic.leapSurface(5, 1)
	local _, atStart = Scenic.leap(0, 8, 5, 1)
	local _, atSurface, noseUp = Scenic.leap(surface, 8, 5, 1)
	local middle, top, level = Scenic.leap(0.5, 8, 5, 1)
	local _, atReturn, noseDown = Scenic.leap(1 - surface, 8, 5, 1)
	t.near(atStart, -1, 1e-6, "a jump starts under water")
	t.near(atSurface, 0, 1e-6, "leaves the water")
	t.near(atReturn, 0, 1e-6, "and falls back in")
	t.ok(middle == 0 and math.abs(top - 5) < 1e-6 and math.abs(level) < 1e-6, "highest in the middle")
	t.ok(noseUp > 0 and noseDown < 0, "nose up, then down")

	t.eq(Scenic.fade(0, 10, 1, 2), 0, "invisible at first")
	t.eq(Scenic.fade(5, 10, 1, 2), 1, "fully there")
	t.eq(Scenic.fade(9, 10, 1, 2), 0.5, "half gone")
	t.eq(Scenic.fade(12, 10, 1, 2), 0, "gone")
end
