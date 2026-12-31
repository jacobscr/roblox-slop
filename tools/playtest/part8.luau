-- 8.7 announcement of a legendary catch, 6.2b a weather variant reaches profile, value and announcement
fresh("meadow_flowers")
experienced()
debug("gear", "beamer", 5)
local heard = {}
Net.on("Announce.Catch", function(info)
	info.at = os.clock()
	table.insert(heard, info)
end)
local legendary, common
for _, alien in Aliens.list do
	if alien.rarity == "legendary" then
		legendary = legendary or alien.id
	elseif alien.rarity == "common" then
		common = common or alien.id
	end
end
debug("next", common, "normal")
local plain = play("meadow_flowers")
debug("next", common, "normal", false, true)
local variant = play("meadow_flowers")
check("6.2b", plain.ok and variant.ok and variant.caught.wv == true and plain.caught.wv == nil and math.abs(variant.value - 2 * plain.value) <= 1, { plain = plain.value, variant = variant.value })
check("8.7 quiet for common", #heard == 0)
debug("next", legendary, "normal")
local result = play("meadow_flowers")
local at = os.clock()
task.wait(2.5)
local info = heard[1]
check("8.7", result.ok and #heard == 1 and info.alien == legendary and info.userId == me.UserId and math.abs(info.at - at - 1.2) < 0.5, info and { alien = info.alien, after = info.at - at })
