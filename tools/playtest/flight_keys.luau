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


-- Logs a flight with real keys (tools/flight_keys.py presses them): time, speed, height, heading, nose, camera against the ship.
local RunService = game:GetService("RunService")
check("K1 board", getIn(if pad("grey_1") then "grey_1" else "LandingPad"))
RS:SetAttribute("FlightKeysReady", true)
local cam, last, worst, frame, gaps = workspace.CurrentCamera, nil, 0, 0, {}
local began, nextLog, where = os.clock(), 0, hull().Position
local link = RunService.RenderStepped:Connect(function(dt)
	table.insert(gaps, dt)
	local ok, h = pcall(hull)
	if not ok then return end
	local offset = h.CFrame:PointToObjectSpace(cam.CFrame.Position)
	if last then worst = math.max(worst, (offset - last).Magnitude) end
	last = offset
	local t = os.clock() - began
	if t >= nextLog then
		nextLog += 0.25
		local x, y, z = h.CFrame:ToOrientation()
		table.insert(lines, string.format("%5.2f v%4.0f real%4.0f y%5.0f yaw%5.0f nose%4.0f bank%4.0f cam%5.1f jump%.2f", t, flight("getSpeed"), h.AssemblyLinearVelocity.Magnitude, h.Position.Y, math.deg(y), math.deg(x), math.deg(z), offset.Magnitude, worst))
		worst = 0
	end
end)
task.wait(27) link:Disconnect()
table.sort(gaps)
table.insert(lines, string.format("frames %d, middle %.1f ms, slowest 1 percent %.1f ms", #gaps, gaps[#gaps // 2] * 1000, gaps[math.floor(#gaps * 0.99)] * 1000))
flight("press", "autoLand")
check("K2 landed", waitState("OnFoot", 40))
return table.concat(lines, '\n')
