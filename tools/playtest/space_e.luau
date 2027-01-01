-- Station, buoys, photos, Luma, wormholes, Lost Moon.
debug("set", "stats", { catches = 5, flees = 0, playtime = 0, sold = 0 })
debug("gear", "rocket", 3)
check("E0 space", toSpace())
local station = Zones.station
warp(station.position + Vector3.new(0, 30, station.radius + 30))
local action = space("getAction")
check("E1 station offers its window", action and action.kind == "station", { kind = action and action.kind })
debug("fill", 3, "twinkip")
local money = debug("get").stardust
local sold = call("Inv.SellAll")
check("E2 sell at the station", sold.ok and debug("get").stardust > money, { error = sold.error, more = debug("get").stardust - money })
debug("set", "stardust", 100000)
local bought = call("Gear.Buy", "scanner")
check("E3 buy at the station", bought.ok, { error = bought.error })
local buoy = SpaceRules.buoys[2]
warp(buoy.position + Vector3.new(0, 30, 20))
action = space("getAction")
debug("fill", 2, "twinkip")
sold = call("Inv.SellAll")
bought = call("Gear.Buy", "scanner")
check("E4 buoy buys aliens", action and action.kind == "buoy" and sold.ok, { kind = action and action.kind, error = sold.error, zone = buoy.zone })
check("E5 buoy sells no gear", bought.ok == false, { error = bought.error })
-- Photos
for index, photo in Zones.photos.list do
	warp(photo.position + Vector3.new(0, 0, 20))
	action = space("getAction")
	money = debug("get").stardust
	space("act")
	local mine = debug("get")
	check(`E6 {photo.id}`, action and action.id == photo.id and mine.space.photos[photo.id] and mine.stardust > money, { action = action and action.id, more = mine.stardust - money })
	if index == 1 then
		check("E7 only once", call("Space.Photo", photo.id).error == "claimed")
		check("E8 photo from afar", call("Space.Photo", "photo_veil").error == "far")
	end
end
-- Luma
local whale = Zones.whaleAt(clock())
warp(whale + Vector3.new(0, 110, 0))
debug("set", "treats", {})
check("E9 no treat", call("Space.FeedWhale").error == "noTreat", { error = call("Space.FeedWhale").error })
debug("set", "treats", { star_candy = 2 })
whale = Zones.whaleAt(clock())
warp(whale + Vector3.new(0, 110, 0))
action = space("getAction")
check("E10 feeding is offered", action and action.kind == "feed", { kind = action and action.kind })
local fed = call("Space.FeedWhale")
local atOnce = space("getSong")
waitFor(3, function() return space("getSong") > 0 end)
local songs = space("getSong")
check("E11 song", fed.ok and songs == Zones.whale.catches and debug("get").treats.star_candy == 1, { error = fed.error, songs = songs, atOnce = atOnce, treats = debug("get").treats.star_candy })
check("E12 whale is full", call("Space.FeedWhale").error == "whaleFull")
-- Wormholes
for _, hole in Zones.wormholes do
	local side = Vector3.new(0, 0, 1)
	warp(hole.a) warp(hole.a + side * 160)
	local one = debug("get").space.holes[hole.id .. ":a"]
	warp(hole.b) warp(hole.b + side * 160)
	local two = debug("get").space.holes[hole.id .. ":b"]
	check(`E13 {hole.id} both ends`, one and two)
	warp(hole.a + side * 150, -side)
	flight("setTouchSteer", Vector2.new(0, 0.001))
	local through = waitFor(6, function() return (here() - hole.b).Magnitude < 260 end)
	flight("setTouchSteer", nil)
	check(`E14 {hole.id} takes the ship along`, through, { studs = (here() - hole.b).Magnitude })
	task.wait(2.5)
	check(`E15 {hole.id} does not throw back`, (here() - hole.b).Magnitude < 900, { studs = (here() - hole.b).Magnitude })
end
-- Lost Moon
local moon = Zones.byId.space_lost_moon
warp(moon.center + Vector3.new(0, 0, 150))
check("E16 Lost Moon is found", waitFor(3, function() return debug("get").stamps.space_lost_moon end))
return table.concat(lines, '\n')
