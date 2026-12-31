-- S4b: natural catches during Bubble Rain until one is a Bubbly variant (chance 1 in 8 per catch).
fresh("meadow_flowers")
experienced()
debug("gear", "pack", 5)
debug("gear", "beamer", 3)
debug("sky", 60)
task.wait(2)
local tries, found, start = 0, nil, os.clock()
while os.clock() - start < 230 and not found do
	debug("sky", 60)
	debug("standAt", "meadow_flowers")
	local f = play("meadow_flowers")
	if f.ok and not f.fled then
		tries += 1
		if f.caught.wv then
			found = f
		end
	end
end
local p = debug("get")
check("S4 natural variant", found ~= nil and p.index[found.caught.a].wv == true, { tries = tries, alien = found and found.caught.a, value = found and found.value })
