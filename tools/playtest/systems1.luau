-- S1 to S5: rocket at the kiosk, flight through the real client, light, Bubble Rain, nocturnal species.
local Lighting = game:GetService("Lighting")
local dev = RS:WaitForChild("DevClient", 10)
local function client(path, name, ...)
	return dev:Invoke("call", path, name, ...)
end
local function where()
	return me.Character:GetPivot().Position
end
fresh("meadow_flowers")
debug("offset", nil)
debug("sky", 300)
debug("set", "tutorial", 6)

-- S1 the rocket: too little Stardust, bought at the kiosk, the map opens the site
debug("set", "stardust", 700)
debug("kiosk")
task.wait(0.7)
local poor = call("Gear.Buy", "rocket")
debug("set", "stardust", 800)
local bought = call("Gear.Buy", "rocket")
task.wait(0.4)
check("S1 rocket", not poor.ok and bought.ok and debug("get").gear.rocket == 1 and debug("get").stardust == 50 and client("State", "getStats").rocketTier == 1, { poor = poor.error, left = debug("get").stardust })

-- S2 there and back through the client, with the curtain
local gui = me.PlayerGui:WaitForChild("StarPals_Travel", 5)
local function fly(site, minX, maxX)
	local started, closed, opened = os.clock(), nil, nil
	local watch = game:GetService("RunService").Heartbeat:Connect(function()
		if gui.Enabled and not closed and gui.Curtain.BackgroundTransparency < 0.05 then
			closed = os.clock() - started
		elseif closed and not gui.Enabled and not opened then
			opened = os.clock() - started
		end
	end)
	local ok, code = client("Controllers/TravelController", "go", site)
	task.wait(0.3)
	watch:Disconnect()
	local x = where().X
	local ground = workspace:Raycast(where(), Vector3.new(0, -20, 0))
	check(`S2 flight {site}`, ok and closed ~= nil and opened ~= nil and x > minX and x < maxX and client("State", "getSite") == site and debug("get").site == site and ground ~= nil, {
		code = code, closed = closed and string.format("%.1f", closed), opened = opened and string.format("%.1f", opened), x = math.floor(x),
	})
end
task.wait(1)
fly("pompom_dunes", 2700, 3300)
task.wait(4)
fly("pompom_meadow", -300, 300)
task.wait(1)

-- S3 light changes between day and night, S5 nocturnal species only have a chance at night
local function light()
	local sky = Lighting:FindFirstChildOfClass("Sky")
	return { clock = Lighting.ClockTime, brightness = Lighting.Brightness, ambient = Lighting.OutdoorAmbient, sky = sky and sky.SkyboxFt }
end
debug("standAt", "meadow_flowers")
debug("sky", 300)
task.wait(9)
local day, dayOdds, dayLuck = light(), client("State", "getOdds", "meadow_flowers"), client("State", "getLuck")
debug("sky", 1500)
task.wait(9)
local night, nightOdds = light(), client("State", "getOdds", "meadow_flowers")
check("S3 light", day.sky ~= night.sky and day.ambient ~= night.ambient and client("State", "isNight"), { day = string.format("%.1f %s", day.clock, tostring(day.ambient)), night = string.format("%.1f %s", night.clock, tostring(night.ambient)) })
check("S5 nocturnal", (dayOdds.aliens.noctulip or 0) == 0 and (nightOdds.aliens.noctulip or 0) > 0, { day = dayOdds.aliens.noctulip or 0, night = nightOdds.aliens.noctulip })

-- S4 Bubble Rain: more luck, the same number the server reports, and a natural variant
debug("sky", 60)
task.wait(9)
local id, left = client("State", "getWeather")
local rainOdds, rainLuck = client("State", "getOdds", "meadow_flowers"), client("State", "getLuck")
local function better(odds)
	return (odds.aliens.noctulip or 0) + (odds.aliens.mirajoo or 0) + (odds.aliens.hummbo or 0)
end
check("S4 rain luck", id == "bubble_rain" and rainLuck > dayLuck and better(rainOdds) > better(dayOdds), { luck = `{dayLuck} -> {rainLuck}`, chance = string.format("%.4f -> %.4f", better(dayOdds), better(rainOdds)), left = math.floor(left) })
