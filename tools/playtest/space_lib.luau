-- Shared head of the space tests; comes after lib.luau.
local CollectionService = game:GetService("CollectionService")
local Zones = require(Shared.Config.SpaceZones)
local SpaceRules = require(Shared.Logic.SpaceRules)
local dev = RS:WaitForChild("DevClient", 10)
local function flight(name, ...) return dev:Invoke("call", "Controllers/FlightController", name, ...) end
local function space(name, ...) return dev:Invoke("call", "Controllers/SpaceController", name, ...) end
local function waitFor(seconds, test)
	local limit = os.clock() + seconds
	while os.clock() < limit do
		local value = test()
		if value then return value end
		task.wait(0.1)
	end
	return test()
end
local function waitState(wanted, seconds)
	return waitFor(seconds, function() return flight("getState") == wanted end) == true
end
local function clock() return workspace:GetServerTimeNow() + (workspace:GetAttribute("SP_DebugTimeOffset") or 0) end
local function here() return Zones.toRelative(flight("getHull").Position) end
local function warp(place, look)
	local good = debug("warp", Zones.toWorld(place), look)
	waitFor(4, function() return (here() - place).Magnitude < 12 end)
	task.wait(1.2)
	return good
end
-- A free place in a zone, away from the globe or the station in its middle.
local function inside(zone)
	return zone.center + Vector3.new(0.3, 0.35, 0.89).Unit * (zone.inner + (zone.radius - zone.inner) * 0.5)
end
local function toSpace()
	for _, item in CollectionService:GetTagged("LandingPad") do
		if item:GetAttribute("PadId") == "LandingPad" then
			debug("place", item:GetPivot().Position + Vector3.new(8, 5, 0))
		end
	end
	task.wait(1)
	flight("board", "LandingPad")
	waitState("SiteFlight", 10)
	flight("press", "space")
	local good = waitState("SpaceFlight", 30)
	task.wait(2.5)
	return good
end
local function tideOffset(id)
	for slot = 0, 40 do
		local offset = slot * 60
		local tide = Zones.tideAt(workspace:GetServerTimeNow() + offset)
		if tide.active == id and tide.left > 170 then return offset end
	end
end
