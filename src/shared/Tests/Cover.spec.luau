--!strict
-- Tall cover: it stands inside the line of its catch ground, keeps the line and the catch spots free, and looks the same each time.
local Shared = script.Parent.Parent
local Cover = require(Shared.Logic.Cover)
local GroundCover = require(Shared.Logic.GroundCover)
local GroundMap = require(Shared.Logic.GroundMap)

return function(t: any)
	local cell = GroundCover.CELL
	local corners = { Vector2.new(-60, -50), Vector2.new(70, -60), Vector2.new(50, 10), Vector2.new(75, 60), Vector2.new(-40, 55) }
	local ground = GroundMap.ground("test", "meadow", "Test", corners, 0, 5)
	local spots = { { x = -20, z = 0, radius = 12 } }
	for cover, style in Cover.STYLES do
		local areas = { { cover = cover, ground = ground } }
		local number, near, holes = 0, math.huge, 0
		local places: { Vector2 } = {}
		for x = -7, 7 do
			for z = -7, 7 do
				local before = GroundCover.plan(x, z)
				local plan = Cover.extend(before, x, z, areas, spots)
				local again = Cover.extend(GroundCover.plan(x, z), x, z, areas, spots)
				t.eq(#plan.items, #again.items, "the same cell, the same cover")
				t.ok(plan.counts[1] <= plan.counts[2] and plan.counts[2] <= plan.counts[3] and plan.counts[3] == #plan.items, "counts grow with the rank")
				local seen: { [number]: boolean } = {}
				for index, item in plan.items do
					local clump = plan.clumps[item.clump]
					local px, pz = clump.x + item.dx, clump.z + item.dz
					local depth = GroundMap.depth(ground, px, pz)
					t.ok(index <= plan.counts[item.rank], "sorted by rank")
					if clump.cover then
						number += 1
						table.insert(places, Vector2.new(px, pz))
						t.ok(depth > 1, "inside the line")
						t.eq(GroundCover.atSpot(spots, px, pz), nil, "no tall cover on a catch spot")
						for ring = 1, 3 do
							local kind, size = Cover.look(cover, item, ring)
							t.ok(Cover.KINDS[kind] ~= nil and Cover.KINDS[kind].sizes[size] ~= nil, "a known model")
						end
					else
						t.ok(item.lead or seen[item.clump], "no plant without the middle of its clump")
						seen[item.clump] = true
						t.ok(depth <= 0 or item.rank == 3 and style.loose == true or style.under == true or GroundCover.atSpot(spots, px, pz) ~= nil, "small plants stay outside")
					end
				end
			end
		end
		for index, a in places do
			for other = index + 1, #places do
				near = math.min(near, (a - places[other]).Magnitude)
			end
		end
		local each = ground.area / number
		t.ok(each > style.pitch ^ 2 * 0.95 and each < style.pitch ^ 2 * (if style.gap then 3 else 1.7), `{cover}: one clump for {each} square studs`)
		t.ok(near > 0.3, `{cover}: {near} studs between the nearest two`)
	end
	local far = GroundCover.plan(40, 40)
	t.eq(Cover.extend(far, 40, 40, { { cover = "grass", ground = ground } }, {}), far, "a cell without cover stays as it is")
	t.ok(Cover.stands("reed", "water", 1, 2) and not Cover.stands("reed", "water", 1, 6) and not Cover.stands("grass", "water", 1, 0.5), "only reeds in shallow water")
	t.ok(Cover.stands("scree", "rock", 0.8, 0) and not Cover.stands("fern", "rock", 0.8, 0), "stones lie on rock")
	local item = { clump = 1, lead = true, dx = 0, dz = 0, rank = 1, size = 1, yaw = 0, roll = 0.5 }
	for ring = 1, 3 do
		local kind, size = Cover.look("reed", item, ring, 4.5)
		t.ok(size == 4 and Cover.KINDS[kind].sizes[4] * 6 > 4.5 + 2, "in deep water a reed is tall enough to be seen")
	end
end
