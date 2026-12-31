-- 9 many catches in a row, compared with our own bookkeeping
fresh("meadow_flowers")
local caught, bonus, value, fled, errors = 0, 0, 0, 0, 0
local stop = os.clock() + 50
while os.clock() < stop do
	debug("standAt", "meadow_flowers")
	local f = play("meadow_flowers")
	if f.ok and not f.fled then
		caught += 1
		bonus += f.bonus
		value += f.value
	elseif f.ok then
		fled += 1
	else
		errors += 1
	end
end
local p = debug("get")
check("9.2", errors == 0 and p.stats.catches == caught and #p.backpack == caught and p.stardust == bonus and Value.total(p.backpack) == value and p.stats.flees == fled, { caught = caught, fled = fled, errors = errors, stardust = p.stardust, value = value })
