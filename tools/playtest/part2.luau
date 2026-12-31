-- 2.13, 2.14 quick catch, 1.3 auto catch unlock, 3 treats
fresh("meadow_flowers")
experienced()
debug("set", "stats", { catches = 25, flees = 0, playtime = 0, sold = 0 })
fire("Settings.Set", "autoCatch", true)
check("1.3b", debug("get").settings.autoCatch == true)
fire("Settings.Set", "autoCatch", false)
task.wait(1)
closeOpen()

local index = {}
for id in Aliens.byId do
	index[id] = { n = 5, best = "normal" }
end
debug("set", "index", index)
local wrong, quick, seen = 0, nil, ""
for _ = 1, 8 do
	debug("standAt", "meadow_flowers")
	local b = call("Catch.Begin", "meadow_flowers")
	local plain = b.rarity == "common" or b.rarity == "uncommon"
	seen ..= `{b.rarity or b.error}:{b.quick} `
	if not b.ok or b.quick ~= plain then
		wrong += 1
	end
	if b.quick then
		quick = b
		break
	end
	call("Catch.Finish", b.token, {})
end
check("2.13", wrong == 0 and quick ~= nil, seen)
if quick then
	local early = Net.call("Catch.Quick", quick.token)
	local done = finish(quick, nil, "Catch.Quick")
	check("2.14", early.error == "early" and done.ok and done.bonus == 0, done)
end

fresh("meadow_flowers")
experienced()
check("3.1", call("Treat.Use", "star_candy").error == "none")
debug("kiosk")
debug("set", "stardust", 100)
local buy = call("Treat.Buy", "star_candy", 2)
check("3.2", buy.ok and buy.count == 2 and buy.stardust == 80, buy)
local bad = true
for _, n in { 0, 1.5, -5, 1000 } do
	bad = bad and call("Treat.Buy", "star_candy", n).error == "invalid"
end
check("3.3", bad and debug("get").stardust == 80)
debug("standAt", "meadow_flowers")
call("Treat.Use", "star_candy")
local b = call("Catch.Begin", "meadow_flowers")
check("3.4", b.treat == "star_candy" and debug("get").treats.star_candy == 1, b)
local f = call("Catch.Finish", b.token, {})
check("3.5", f.treatBack == "star_candy" and debug("get").treats.star_candy == 2, f)
local one, two = play("meadow_flowers"), nil
two = play("meadow_flowers")
local p = debug("get")
check("3.6", one.ok and two.ok and (p.treats.star_candy or 0) == 0 and p.activeTreat == nil, { one = one.ok, two = two.ok, left = p.treats.star_candy })
debug("set", "treats", { star_candy = 2 })
call("Treat.Use", "star_candy")
b = call("Catch.Begin", "meadow_flowers")
debug("kill")
task.wait(8)
check("3.8", debug("get").treats.star_candy == 2 and call("Catch.Finish", b.token, {}).error == "expired")
