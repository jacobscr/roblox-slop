-- A ship that is not made for a place: the gate lets it in, the hull gives in, the ship stands at home again.
-- Needs Pink Dunes in Workspace.World (the old version will do). Diving down in time has to be flown by hand.
local Flight = require(Shared.Config.Flight)
local STRAIN = Flight.strain.attribute
local DUNES, MEADOW = "pompom_dunes", "pompom_meadow"
local function into(siteId) -- stops just outside the ring and flies in
	local ring = Zones.gates.bySite[siteId]
	local out = (ring.position - Zones.planets.pompom).Unit
	warp(ring.position + out * (ring.radius + 90), -out)
	flight("setTouchSteer", Vector2.zero) -- a thumb on the pad: straight ahead
	waitFor(8, function() return flight("getState") ~= "SpaceFlight" end)
	flight("setTouchSteer", nil)
	return waitState("SiteFlight", 35)
end
local function panel() return me.PlayerGui.StarPals_Top.TopStack.Danger end

debug("allSitesOpen", true)
debug("set", "landed", { pompom_meadow = true })
debug("gear", "rocket", 0)
check("S1 star map says no", call("Travel.Go", DUNES).error == "ship")
check("S2 space", toSpace())
check("S3 nothing at the start", me:GetAttribute(STRAIN) == nil)
check("S4 the gate lets everybody in", into(DUNES), { state = flight("getState") })
check("S5 the panel shows", panel().Visible and me:GetAttribute(STRAIN) ~= nil, { title = panel().Title.Text, hint = panel().Hint.Text })
flight("press", "autoLand")
task.wait(0.5)
check("S6 no Auto-Land", flight("getState") == "SiteFlight", { state = flight("getState") })
local since = os.clock()
waitFor(Flight.strain.hold[1] + 5, function() return flight("getState") ~= "SiteFlight" end)
check("S7 the hull gives in", os.clock() - since < Flight.strain.hold[1] + 2, { seconds = os.clock() - since })
check("S8 back on foot", waitState("OnFoot", 40))
task.wait(1)
local at = me.Character:GetPivot().Position
check("S9 at home, nothing counted", debug("get").site == MEADOW and not debug("get").landed[DUNES] and at.Magnitude < 1000, { at = tostring(at) })
check("S10 light of home", dev:Invoke("call", "State", "getSite") == MEADOW and me:GetAttribute(STRAIN) == nil)

debug("gear", "rocket", 1)
check("S11 space", toSpace())
check("S12 with the heat shield", into(DUNES))
task.wait(3)
check("S13 no strain", me:GetAttribute(STRAIN) == nil)
flight("press", "autoLand")
check("S14 lands", waitState("OnFoot", 45) and debug("get").landed[DUNES] == true and debug("get").site == DUNES)

-- Landed: on the pad, alive, and away again
task.wait(3)
local pad
for _, item in CollectionService:GetTagged("LandingPad") do
	if item:GetAttribute("PadId") == "pad_village" then pad = item:GetPivot().Position end
end
local stood = me.Character:GetPivot().Position
check("S15 stands beside the ship on Pink Dunes", pad ~= nil and (stood - pad).Magnitude < 45 and math.abs(stood.Y - pad.Y) < 12 and me.Character:FindFirstChildOfClass("Humanoid").Health > 0, { at = tostring(stood), pad = tostring(pad) })
if pad then
	debug("place", pad + Vector3.new(8, 5, 0))
	task.wait(1)
	flight("board", "pad_village")
	check("S16 boards on Pink Dunes", waitState("SiteFlight", 10))
	-- On board one is safe: neither the warning nor the storm itself says anything
	local Hazards = require(Shared.Config.Hazards)
	local told, strongest = false, "none"
	check("S18 a storm is called", debug("storm", 6))
	waitFor(14, function()
		for _, label in me.PlayerGui:GetDescendants() do
			if label:IsA("TextLabel") and label.Visible and (label.Text:lower():find("roof") or label.Text:find("storm")) then told = told or label:GetFullName() .. ": " .. label.Text end
		end
		local storm = Hazards.stormAt(DUNES, clock())
		strongest = storm and storm.phase or strongest
		return false
	end)
	check("S19 no storm warning on board", strongest == "active" and not told and not panel().Visible, { told = tostring(told), phase = strongest })
	flight("press", "space")
	check("S17 back in space", waitState("SpaceFlight", 30))
end
