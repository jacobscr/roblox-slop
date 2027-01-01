-- needs a gate from flight_grey.luau; put lib.luau in front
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
check("F1 board", getIn("LandingPad"), { state = flight("getState") })
local from = hull().Position
flight("setTouchSteer", Vector2.new(0.3, 0)) task.wait(3)
flight("setTouchSteer", nil) task.wait(4.5) -- it glides out
check("F2 flies", (hull().Position - from).Magnitude > 60, { moved = (hull().Position - from).Magnitude })
check("F3 stops", flight("getSpeed") < 1, { speed = flight("getSpeed") })

flight("press", "space")
check("F4 space", waitState("SpaceFlight", 25), { state = flight("getState"), y = hull().Position.Y })
check("F5 far up", hull().Position.Y > 6000)

-- Entry: straight to the gate; the real controller notices it. Slow steps, so the server believes it.
local gate, nearest = nil, math.huge
for _, item in CollectionService:GetTagged("LandingGate") do
	local where = (if item:IsA("Attachment") then item.WorldPosition else item:GetPivot().Position)
	local away = (where - hull().Position).Magnitude
	table.insert(lines, `gate {item:GetFullName()} {item:GetAttribute("SiteId")} {math.floor(away)} studs`)
	if item:GetAttribute("SiteId") == "pompom_meadow" and away < nearest then gate, nearest = where, away end
end
local limit, started, longest = os.clock() + 25, nil, 0
while flight("getState") == "SpaceFlight" and os.clock() < limit do
	local way = gate - hull().Position
	local side = hull().CFrame:VectorToObjectSpace(way.Unit)
	flight("setTouchSteer", Vector2.new(math.clamp(side.X * 3, -1, 1), math.clamp(side.Y * 3, -1, 1)))
	task.wait()
end
flight("setTouchSteer", nil)
started = os.clock()
check("F6 entry", flight("getState") == "EntryToSite", { state = flight("getState") })
if flight("getState") == "SpaceFlight" then table.insert(lines, `stuck {math.floor((gate - hull().Position).Magnitude)} studs away`) return table.concat(lines, "\n") end
check("F7 descent", waitState("Descent", 12), { seconds = os.clock() - started })
local offset = hull().Position -- the meadow is at 0, 0, 0
check("F8 above the site", offset.Y > 600 and Vector2.new(offset.X, offset.Z).Magnitude < 60, { y = offset.Y })
check("F9 streamed in", workspace:Raycast(Vector3.new(0, 560, 0), Vector3.new(0, -700, 0)) ~= nil and pad("LandingPad") ~= nil)
check("F10 below the clouds", waitState("SiteFlight", 25))

local landing = os.clock()
flight("press", "autoLand")
check("F11 landed", waitState("OnFoot", 45) and os.clock() - landing < 20, { -- after 28 s the ship is only carried home state = flight("getState"), seconds = os.clock() - landing })
check("F12 saved", debug("get").landed.pompom_meadow == true)
check("F13 controls back", game:GetService("GuiService").TouchControlsEnabled and workspace.CurrentCamera.CameraType == Enum.CameraType.Custom)
return table.concat(lines, '\n')
