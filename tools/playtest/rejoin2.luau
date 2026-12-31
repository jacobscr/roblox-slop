-- second half of rejoin1, in a new playtest with the same profile
local p = debug("get")
check("1.2", p.stardust == 123 and #p.backpack == 1 and p.stats.catches == 1 and next(p.index) ~= nil, { stardust = p.stardust, backpack = #p.backpack })
check("3.7", p.treats.star_candy == 2, p.treats)
check("5.7b", p.site == "pompom_dunes" and me.Character:GetPivot().Position.X > 2900, { x = me.Character:GetPivot().Position.X })
-- 5.8: the server loses the player during the flight; the console must stay clean
task.wait(1)
task.spawn(Net.call, "Travel.Go", "pompom_meadow")
debug("kickSoon")
check("5.8 started", true, "see console")
