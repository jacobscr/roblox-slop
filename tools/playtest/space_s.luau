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
