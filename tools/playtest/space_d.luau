-- The real client catches in space: brakes, lure, card, flies on. Then shoals and tides.
debug("set", "stats", { catches = 5, flees = 0, playtime = 0, sold = 0 })
debug("gear", "rocket", 3)
check("D0 space", toSpace())
debug("offset", tideOffset("solar_wind"))
warp(inside(Zones.byId.space_nebula))
check("D1 tide", space("getTide").active == "solar_wind", { tide = space("getTide").active })
local before = #debug("get").backpack
dev:Invoke("log")
dev:Invoke("pilot", "perfect")
debug("next", "nebbit")
flight("setTouchSteer", Vector2.new(0, 0.02))
task.wait(1.5)
local fast = flight("getSpeed")
flight("setTouchSteer", nil)
flight("press", "catch")
local caught = waitFor(40, function() return #debug("get").backpack > before end)
dev:Invoke("pilot", "off")
local bag = debug("get").backpack
check("D2 catch button while flying", caught and bag[#bag].a == "nebbit", { speed = fast, got = bag[#bag] and bag[#bag].a })
table.insert(lines, dev:Invoke("log"))
task.wait(3)
local from = here()
flight("setTouchSteer", Vector2.new(0, 0.02))
task.wait(2)
check("D3 flies on", (here() - from).Magnitude > 100, { studs = (here() - from).Magnitude })
flight("setTouchSteer", nil)
-- Shoals
local shoal = Zones.shoalsAt(clock())[1]
if shoal then
	local zone = Zones.byId[shoal.zone]
	warp(shoal.position + Vector3.new(0, 20, 0))
	local mine = space("getShoal")
	check("D4 shoal", mine and mine.key == shoal.key, { zone = shoal.zone, alien = shoal.alien })
	local done, start = play(shoal.zone)
	check("D5 catch in the shoal", start.ok and done.ok, { begin = start.error, finish = done.error })
	warp(shoal.position + (shoal.position - zone.center).Unit * 140)
	check("D6 outside of the shoal", space("getShoal") == nil)
else
	check("D4 shoal", false, "none at this time")
end
for _, id in { "nebula_bloom", "comet_pass" } do
	debug("offset", tideOffset(id))
	task.wait(3)
	check("D7 " .. id, space("getTide").active == id, { left = space("getTide").left })
end
-- Comet dust
local comet, way = Zones.cometAt(clock())
local money = debug("get").stardust
warp(comet - way * 60, way)
for _ = 1, 3 do
	comet, way = Zones.cometAt(clock())
	warp(comet - way * 60, way)
	task.wait(1)
end
local dust = space("getDust")
check("D8 dust on the screen", (dust or 0) > 0, { dust = dust })
debug("offset", 0)
task.wait(2)
check("D9 dust is paid", debug("get").stardust > money, { more = debug("get").stardust - money })
return table.concat(lines, '\n')
