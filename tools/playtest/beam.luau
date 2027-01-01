-- Two whole catches with the real client, only to look at the beam (tools/flight_test.py OUT beam).
local ROUNDS = { "rare", "legendary" }
-- One whole catch per rarity through the real client with simulated holding, then one escape. Part D.
local dev = RS:WaitForChild("DevClient", 10)
debug("reset")
debug("set", "stats", { catches = 5, flees = 0, playtime = 0, sold = 0 })
-- the beamer a player has roughly at that point
local BEAMER = { common = 0, uncommon = 0, rare = 1, epic = 2, legendary = 3, mythic = 5, flee = 0 }
debug("standAt", "meadow_flowers")
task.wait(1)
local byRarity = {}
for _, alien in Aliens.list do
	byRarity[alien.rarity] = byRarity[alien.rarity] or alien.id
end
local function round(id, mode)
	dev:Invoke("pilot", mode)
	dev:Invoke("log")
	debug("next", id, "normal")
	local before = debug("get")
	if dev:Invoke("lure") == "Idle" then
		task.wait(0.4) -- the first press only closed the reveal card
		dev:Invoke("lure")
	end
	local t = os.clock()
	repeat
		task.wait(0.2)
	until (dev:Invoke("phase") == "Idle" and os.clock() - t > 2) or os.clock() - t > 40
	local after = debug("get")
	return before, after, dev:Invoke("log")
end
for _, rarity in ROUNDS do
	local flee = rarity == "flee"
	local id = if flee then byRarity.legendary else byRarity[rarity]
	debug("gear", "beamer", BEAMER[rarity])
	local before, after, text = round(id, if flee then "flee" else "perfect")
	local won = #after.backpack == #before.backpack + 1 and after.backpack[#after.backpack].a == id
	check(`catch {rarity}`, if flee then after.stats.flees == before.stats.flees + 1 else won, id)
	table.insert(lines, text)
end
dev:Invoke("pilot", "off")
return table.concat(lines, "\n")
