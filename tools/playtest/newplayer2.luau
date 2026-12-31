-- After joining again: everything from newplayer1 is still there.
local final = debug("get")
local index = 0
for _ in final.index do
	index += 1
end
check("tutorial stays finished", final.tutorial == 6)
check("beamer kept", final.gear.beamer == 1, final.gear)
check("book kept", index >= 1, { species = index })
check("catches kept", final.stats.catches >= 1, final.stats)
check("stardust kept", final.stardust > 0 or final.stats.sold > 0, { dust = final.stardust })
local dev = RS:WaitForChild("DevClient", 10)
check("Pip is quiet", not dev:Invoke("call", "Controllers/GuideController", "isRunning"))
