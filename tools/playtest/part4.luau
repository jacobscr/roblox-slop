-- 5 travel, 6 sky
fresh("meadow_flowers")
experienced()
local function at()
	return me.Character:GetPivot().Position
end
check("5.1", call("Travel.Go", "pompom_dunes").error == "ship" and at().X < 1000)
debug("gear", "rocket", 1)
local soon = {}
for _, site in require(Shared.Config.Sites).list do
	if site.open == false then
		table.insert(soon, site.id)
	end
end
debug("allSitesOpen", false)
debug("gear", "rocket", 3)
for _, id in soon do
	local answer = call("Travel.Go", id)
	if answer.error == "rate" then -- three questions in two seconds are too many
		task.wait(4)
		answer = call("Travel.Go", id)
	end
	check("5.1b closed " .. id, answer.error == "closed" and at().X < 1000, answer)
end
debug("allSitesOpen", true)
debug("gear", "rocket", 1)
debug("set", "treats", { star_candy = 1 })
call("Treat.Use", "star_candy")
local b = call("Catch.Begin", "meadow_flowers")
task.wait(1)
local t = Net.call("Travel.Go", "pompom_dunes")
task.wait(0.5)
check("5.2", t.ok and at().X > 2900 and debug("get").site == "pompom_dunes" and me.Character:GetPivot().UpVector.Y > 0.9, t)
check("5.6", debug("get").treats.star_candy == 1 and call("Catch.Finish", b.token, {}).error == "expired")
check("5.3", Net.call("Travel.Go", "pompom_meadow").error == "rate")
task.wait(4)
check("5.4", call("Travel.Go", "pompom_dunes").error == "here")
check("5.7a before", at().X > 2900)
debug("kill")
task.wait(8)
check("5.7a", at().X > 2900, { x = at().X })
check("5.9 seated", debug("seat") == true)
local answers = {}
task.spawn(function() answers[1] = Net.call("Travel.Go", "pompom_meadow") end)
task.spawn(function() answers[2] = Net.call("Travel.Go", "pompom_meadow") end)
task.wait(8)
local first, other = answers[1], answers[2]
if first and not first.ok then
	first, other = other, first
end
check("5.5", first and first.ok and other and (other.error == "flying" or other.error == "rate"), { a = first and first.error, b = other and other.error })
check("5.9", at().X < 1000 and me.Character:FindFirstChildOfClass("Humanoid").SeatPart == nil, { x = at().X })

local last
local connection = Net.on("World.Conditions", function(state) last = state end)
for _, case in {
	{ 60, false, "bubble" }, { 660, true, "aurora" }, { 300, false, nil }, { 1850, false, "aurora" },
} do
	last = nil
	debug("sky", case[1])
	task.wait(1.6)
	local names = {}
	if last then
		for planet, w in last.weather do
			if planet == "starsea" then continue end -- the tides have a clock of their own
			table.insert(names, w.id)
		end
	end
	local text = table.concat(names, ",")
	local fits = if case[3] then string.find(text, case[3]) ~= nil else text == ""
	check(`6.1 at {case[1]}`, last ~= nil and last.night == case[2] and fits, `night={last and last.night} weather={text}`)
end
debug("offset", nil)
task.wait(1.5)
connection:Disconnect()
check("6.3", workspace:GetAttribute("SP_DebugTimeOffset") == nil)
