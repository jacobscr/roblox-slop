-- Where animals and traces would stand in the catch grounds that are in the place: every 3 studs one throw. In Edit, changes nothing:
--   python tools/sync.py --run tools/check_feet.luau
-- "open" = right at the point, "aside" = the next open place up to 7.5 studs away, "none" = nothing open (the animal stands on what is there).
-- Last line: FEET OK, if in every ground at most one throw of fifty finds no open place.
local folder = workspace.World.pompom_meadow
local shared = game:GetService("ReplicatedStorage").StarPals.Shared:Clone()
local Footing, GroundMap, GroundScan = require(shared.Footing), require(shared.Logic.GroundMap), require(shared.GroundScan)
local Grounds = require(shared.Config.Grounds)
local lines, good = {}, true
for _, ground in GroundScan.site(folder, "pompom_meadow") do
	local open, aside, none, where = 0, 0, 0, {}
	for x = ground.low.X, ground.high.X, 3 do
		for z = ground.low.Y, ground.high.Y, 3 do
			if GroundMap.depth(ground, x, z) > Grounds.margin then
				local foot, free = Footing.find(ground, x, z, {})
				if not free then
					none += 1
					table.insert(where, string.format("%d,%d,%d", foot.X, foot.Y, foot.Z))
				elseif (foot - Vector3.new(x, foot.Y, z)).Magnitude > 0.1 then
					aside += 1
				else
					open += 1
				end
			end
		end
		task.wait()
	end
	local bad = none / math.max(open + aside + none, 1) > 0.02
	good = good and not bad
	table.insert(lines, string.format("%s %-18s open %4d  aside %4d  none %3d  %s", if bad then "PROBLEM" else "ok     ", ground.id, open, aside, none, table.concat(where, " ", 1, math.min(#where, 4))))
end
table.insert(lines, if good then "FEET OK" else "FEET NOT OK")
return table.concat(lines, "\n")
