-- needs flight_grey.luau; put lib.luau in front
local CollectionService = game:GetService("CollectionService")
local dev = RS:WaitForChild("DevClient", 10)
local F = "Controllers/FlightController"
local function flight(name, ...) return dev:Invoke("call", F, name, ...) end
local function waitState(wanted, seconds)
	local limit = os.clock() + seconds
	while flight("getState") ~= wanted and os.clock() < limit do task.wait() end
	return flight("getState") == wanted
end
local function pad(id)
	for _, item in CollectionService:GetTagged("LandingPad") do
		if item:GetAttribute("PadId") == id then return item end
	end
end
local function getIn(id)
	debug("place", pad(id):GetPivot().Position + Vector3.new(8, 5, 0))
	task.wait(1)
	flight("board", id)
	return waitState("SiteFlight", 10)
end
local function hull() return workspace.StarPalsFlights["Rocket_" .. me.UserId].Hull end

-- How it feels, in numbers: speeding up, stopping, turning, how the nose and the camera follow, evenness of the frames.
local RunService = game:GetService("RunService")
check("G1 board", getIn("grey_1"))
task.wait(2)
local function sample(seconds, each)
	local began = os.clock()
	while os.clock() - began < seconds do task.wait() each(os.clock() - began) end
end
local top, to90, gaps, frames = 0, nil, {}, 0
flight("setTouchSteer", Vector2.new(0, 0.25))
local speeds = {}
sample(4, function(t) local v = flight("getSpeed") top = math.max(top, v) table.insert(speeds, { t, v }) end)
for _, s in speeds do if s[2] >= top * 0.9 then to90 = s[1] break end end
local yaw = select(2, hull().CFrame:ToOrientation())
local turned = 0
flight("setTouchSteer", Vector2.new(1, 0))
sample(2, function() local now = select(2, hull().CFrame:ToOrientation()) turned += math.abs((now - yaw + math.pi) % (2 * math.pi) - math.pi) yaw = now end)
local cam, last, jerk = workspace.CurrentCamera, nil, 0
flight("setTouchSteer", Vector2.new(-0.5, 0))
local link = RunService.RenderStepped:Connect(function(dt)
	frames += 1 table.insert(gaps, dt)
	local offset = hull().CFrame:PointToObjectSpace(cam.CFrame.Position)
	if last then jerk = math.max(jerk, (offset - last).Magnitude) end
	last = offset
end)
task.wait(3) link:Disconnect()
flight("setTouchSteer", nil)
local began, stop = os.clock(), nil
sample(5, function(t) if not stop and flight("getSpeed") < top * 0.1 then stop = t end end)
table.sort(gaps)
table.insert(lines, string.format("top speed %.0f studs/s, 90 percent after %.2f s, turns %.0f degrees/s, stops in %s s", top, to90 or -1, math.deg(turned) / 2, tostring(stop and math.floor(stop * 100) / 100)))
table.insert(lines, string.format("camera moves at most %.2f studs per frame against the ship, frames %.0f per s, slowest %.0f ms, camera distance %.0f", jerk, frames / 3, gaps[#gaps] * 1000, last.Magnitude))
flight("press", "autoLand")
check("G2 landed", waitState("OnFoot", 40), { seconds = os.clock() - began })
return table.concat(lines, '\n')
