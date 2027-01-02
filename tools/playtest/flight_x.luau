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
debug("gear", "rocket", 0)
check("X1 no ship", call("Flight.Land", "LandingPad").error == "invalid")
debug("place", Vector3.new(0, 40, 0)) task.wait(1)
check("X2 board far", call("Flight.Board", "LandingPad").error == "far")
check("X3 bad type", call("Flight.Board", 12).error == "invalid")
check("X4 board", getIn("LandingPad"))
check("X5 enter from a site", call("Flight.Enter", "pompom_meadow").error == "flying")
check("X6 exit too low", call("Flight.Exit").error == "far")
check("X7 locked", call("Flight.Autopilot", "glimmer_lake").error == "locked")
debug("allSitesOpen", false)
local toLake = require(Shared.Config.Sites).byId.glimmer_lake.open
check("X7b not open yet", toLake ~= false or call("Flight.Autopilot", "glimmer_lake").error == "closed")
debug("allSitesOpen", true)
check("X8 catch from the ship", call("Catch.Begin", "meadow_flowers").error == "flying")

-- Teleport: the ship belongs to this client, so it can try.
local before = hull().Position
task.wait(3) -- grace is over
hull().CFrame += Vector3.new(0, 0, 2500)
task.wait(1.5)
check("X9 put back", (hull().Position - before).Magnitude < 200, { away = (hull().Position - before).Magnitude })

flight("press", "space")
check("X10 space", waitState("SpaceFlight", 25))
local ring = nil
for _, item in CollectionService:GetTagged("LandingGate") do
	if item:GetAttribute("SiteId") == "pompom_meadow" then ring = item:GetPivot().Position end
end
flight("setTouchSteer", Vector2.new(0, 0.1)) -- the ship appears looking away from the ring
local away = os.clock() + 12
while (hull().Position - ring).Magnitude < 400 and os.clock() < away do task.wait() end
flight("setTouchSteer", nil)
local answer = call("Flight.Enter", "pompom_meadow")
check("X11 far from the gate", answer.error == "far", { error = answer.error, studs = (hull().Position - ring).Magnitude })
-- Needs a second gate with SiteId glimmer_lake next to the first one:
-- check("X12 wrong tier", call("Flight.Enter", "glimmer_lake").error == "locked")
flight("press", "home")
check("X13 home", waitState("OnFoot", 40))
return table.concat(lines, '\n')
