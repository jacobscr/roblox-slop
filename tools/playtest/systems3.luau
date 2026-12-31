-- S11 quick catch from the fifth of a species on, S12 Auto Catch from 25 catches on, calling the player for an Epic.
local dev = RS:WaitForChild("DevClient", 10)
local function client(path, name, ...)
	return dev:Invoke("call", path, name, ...)
end
fresh("meadow_flowers")
experienced()
debug("sky", 300)
debug("set", "tutorial", 6)
debug("gear", "beamer", 2)
local function lure()
	dev:Invoke("log")
	if dev:Invoke("lure") == "Idle" then
		task.wait(0.4)
		dev:Invoke("lure")
	end
	-- the wait for an alien is random, so the time counts from its greeting to the result
	local t = os.clock()
	local seen, done
	repeat
		task.wait(0.05)
		local phase = dev:Invoke("phase")
		if phase == "Greeting" or phase == "Beaming" then
			seen = seen or os.clock()
		elseif phase == "Result" then
			done = done or os.clock()
		end
	until (dev:Invoke("phase") == "Idle" and os.clock() - t > 1.5) or os.clock() - t > 40
	return dev:Invoke("log"), (done or os.clock()) - (seen or t)
end
dev:Invoke("pilot", "perfect")
debug("set", "index", { tuftle = { n = 4, best = "normal" }, hummbo = { n = 9, best = "normal" } })
debug("next", "tuftle", "normal")
local slow, slowTime = lure()
debug("next", "tuftle", "normal")
local quick, quickTime = lure()
debug("next", "hummbo", "normal")
local rare = lure()
check("S11 quick", not string.find(slow, "quick=true") and string.find(quick, "quick=true") ~= nil and not string.find(rare, "quick=true") and debug("get").index.tuftle.n == 6, { fifth = string.format("%.1f s", slowTime), sixth = string.format("%.1f s", quickTime), tuftle = debug("get").index.tuftle.n })
dev:Invoke("pilot", "off")

-- before 25 catches the server refuses the setting
debug("set", "stats", { catches = 24, flees = 0, playtime = 0, sold = 0 })
fire("Settings.Set", "autoCatch", true)
local refused = debug("get").settings.autoCatch
debug("set", "stats", { catches = 25, flees = 0, playtime = 0, sold = 0 })
local index = {}
for _, alien in Aliens.list do
	index[alien.id] = { n = 1, best = "normal" }
end
debug("set", "index", index)
debug("gear", "pack", 4)
dev:Invoke("log")
client("State", "setSetting", "autoCatch", true)
local t = os.clock()
task.wait(35)
local caught = debug("get").stats.catches - 25
check("S12 auto", not refused and caught >= 2, { refusedAt24 = not refused, catches = caught, seconds = 35 })
-- next one an Epic: nobody touches anything, so Pip calls and waits, then it leaves
debug("next", "noctulip", "normal")
dev:Invoke("log")
t = os.clock()
local text = ""
repeat
	task.wait(1)
	text ..= dev:Invoke("log") .. "\n"
until string.find(text, "catch.auto.call") or os.clock() - t > 45
local called = string.find(text, "catch.auto.call") ~= nil
task.wait(2)
local waits = dev:Invoke("phase")
-- the player steps in and holds
dev:Invoke("pilot", "perfect")
client("Controllers/InputController", "pressPrimary", true)
repeat
	task.wait(0.5)
	text ..= dev:Invoke("log") .. "\n"
until string.find(text, "result noctulip") or string.find(text, "Fled") or os.clock() - t > 90
client("State", "setSetting", "autoCatch", false)
dev:Invoke("pilot", "off")
check("S12 epic call", called and waits == "Greeting" and string.find(text, "result noctulip") ~= nil, { called = called, waits = waits })
table.insert(lines, text)
