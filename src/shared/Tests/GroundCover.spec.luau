--!strict
-- Ground cover: the same cell always holds the same plants, clumps with gaps, patches of one flower, free ways.
local Shared = script.Parent.Parent
local GroundCover = require(Shared.Logic.GroundCover)

local SIDE = 20 -- cells in every direction; enough of them for steady averages

return function(t: any)
	-- Ground -------------------------------------------------------------------
	t.eq(GroundCover.ground("Grass", 1), "meadow", "grass")
	t.eq(GroundCover.ground("LeafyGrass", 0.9), "moss", "moss")
	t.eq(GroundCover.ground("Ground", 1), "bare", "a way")
	t.eq(GroundCover.ground("Mud", 1), "bare", "a bed")
	t.eq(GroundCover.ground("Basalt", 1), "rock", "rock")
	t.eq(GroundCover.ground("Water", 1), "water", "water")
	t.eq(GroundCover.ground("Snow", 1), "none", "a material nobody named")
	t.eq(GroundCover.ground("Grass", math.cos(math.rad(42))), "steep", "too steep")
	t.eq(GroundCover.ground("Grass", math.cos(math.rad(38))), "meadow", "a slope one can walk on")
	t.ok(not GroundCover.carries(nil) and not GroundCover.carries("bare") and GroundCover.carries("moss"), "what carries plants")
	t.ok(GroundCover.blocked("rock") and not GroundCover.blocked("water") and not GroundCover.blocked("bare"), "where a step aside helps")

	-- Plans ----------------------------------------------------------------------
	local sums, empty, full, cells = { 0, 0, 0 }, 0, 0, 0
	local kinds: { [string]: number } = {}
	local cell = GroundCover.CELL
	for x = -SIDE, SIDE do
		for z = -SIDE, SIDE do
			local plan = GroundCover.plan(x, z)
			cells += 1
			local counts = plan.counts
			t.ok(counts[1] <= counts[2] and counts[2] <= counts[3] and counts[3] == #plan.items, "counts grow with the rank")
			for rank = 1, 3 do
				sums[rank] += counts[rank]
			end
			empty += if #plan.items == 0 then 1 else 0
			full += if #plan.items >= 14 then 1 else 0
			local seen: { [number]: boolean } = {}
			local rank = 1
			for index, item in plan.items do
				t.ok(item.rank >= rank and index <= counts[item.rank], "sorted by rank")
				rank = item.rank
				t.ok(item.lead == (seen[item.clump] == nil), "the lead comes before its clump")
				seen[item.clump] = true
				local clump = plan.clumps[item.clump]
				local inside = clump.x >= x * cell and clump.x <= (x + 1) * cell and clump.z >= z * cell and clump.z <= (z + 1) * cell
				t.ok(inside, "the clump stands in its cell")
				t.ok(item.dx * item.dx + item.dz * item.dz < 7 * 7, "clumps stay small")
				for _, ground: GroundCover.Ground in { "meadow", "moss" } :: { any } do
					local kind = GroundCover.kind(clump, item, ground, ground, false) or "nothing"
					t.ok(GroundCover.KINDS[kind] ~= nil, "a known kind")
					kinds[kind] = (kinds[kind] or 0) + 1
					local low = GroundCover.kind(clump, item, ground, ground, true)
					t.ok(low ~= nil and low ~= "grass_tall" and low ~= "flower_umbel" and low ~= "flower_nod" and low ~= "fern", "low plants at a catch spot")
				end
				if item.lead then
					t.eq(GroundCover.kind(clump, item, "bare", "bare", false), nil, "nothing in the middle of a way")
				end
				t.eq(GroundCover.kind(clump, item, "bare", "bare", false), nil, "nothing on a way without a meadow beside it")
				t.eq(GroundCover.kind(clump, item, "water", "meadow", false), nil, "nothing in the water")
				t.eq(GroundCover.kind(clump, item, "steep", "meadow", false), nil, "nothing on a wall")
				local onRock = GroundCover.kind(clump, item, "rock", "rock", false)
				t.ok(onRock == nil or onRock == "ground_creeper", "only creepers on rock")
			end
		end
	end
	for name, kind in GroundCover.KINDS do
		t.ok((kinds[name] or 0) > 20, name .. " is used")
		t.eq(#kind.sizes, 3, name .. " has three sizes")
	end
	local far, middle, near = sums[1] / cells, sums[2] / cells, sums[3] / cells
	t.ok(far > 0.8 and far < 1.6, `far ring: {far} plants per cell`)
	t.ok(middle > 2.8 and middle < 5, `middle ring: {middle} plants per cell`)
	t.ok(near > 8 and near < 14, `near ring: {near} plants per cell`)
	t.ok(empty / cells > 0.06, `gaps: {empty / cells} of the cells are empty`)
	t.ok(full / cells > 0.15, `clumps: {full / cells} of the cells are full`)

	local a, b = GroundCover.plan(5, -9), GroundCover.plan(5, -9)
	t.eq(#a.items, #b.items, "the same cell, the same number")
	for index, item in a.items do
		t.ok(item.dx == b.items[index].dx and item.roll == b.items[index].roll, "the same cell, the same plants")
	end

	-- Flowers: neighbours bloom alike -----------------------------------------------
	local blooming, alike, mixed = 0, 0, 0
	for x = -40, 40 do
		for z = -40, 40 do
			local here = GroundCover.flower(x * 11 + 0.5, z * 11 + 0.5)
			local there = GroundCover.flower(x * 11 + 4.5, z * 11 + 0.5)
			if here then
				blooming += 1
				alike += if here == there then 1 else 0
				mixed += if there and here ~= there then 1 else 0
			end
		end
	end
	t.ok(blooming > 300 and blooming < 3300, `patches: {blooming} of 6561 places bloom`)
	t.ok(alike / blooming > 0.75, "a patch is larger than a few studs")
	t.ok(mixed / blooming < 0.05, "a patch has one kind")

	-- Catch spots ------------------------------------------------------------------------
	local spots = { { x = 100, z = 50, radius = 14 } }
	t.eq(GroundCover.atSpot(spots, 100, 50), "inside", "middle of a spot")
	t.eq(GroundCover.atSpot(spots, 114, 50), "ring", "on the ring")
	t.eq(GroundCover.atSpot(spots, 100, 67), nil, "outside")

	-- Rings --------------------------------------------------------------------------------
	t.eq(GroundCover.ring(10, 50, 110, 190, 0, 9), 3, "near")
	t.eq(GroundCover.ring(80, 50, 110, 190, 0, 9), 2, "middle")
	t.eq(GroundCover.ring(150, 50, 110, 190, 0, 9), 1, "far")
	t.eq(GroundCover.ring(200, 50, 110, 190, 0, 9), 0, "gone")
	t.eq(GroundCover.ring(55, 50, 110, 190, 3, 9), 3, "keeps its ring for a while")
	t.eq(GroundCover.ring(60, 50, 110, 190, 3, 9), 2, "and then leaves it")
	t.eq(GroundCover.ring(300, 50, 110, 190, 3, 9), 0, "a jump")
	t.eq(GroundCover.ring(55, 50, 110, 190, 2, 9), 2, "the margin never lifts a cell")

	local around = GroundCover.around(76)
	t.ok(around[1].X == 0 and around[1].Z == 0, "the own cell first")
	for index = 2, #around do
		t.ok(around[index].Y >= around[index - 1].Y, "nearest first")
	end

	-- Standing and moving --------------------------------------------------------------------
	local place = Vector3.new(12, 40, -7)
	local slope = Vector3.new(math.sin(0.6), math.cos(0.6), 0)
	local flat = GroundCover.stand(place, Vector3.yAxis, 1.2, 0.5)
	t.near((flat.Position - place).Magnitude, 0, 1e-3, "stands on its place")
	t.near(flat.UpVector.Y, 1, 1e-5, "upright on flat ground")
	local half, whole = GroundCover.stand(place, slope, 1.2, 0.5), GroundCover.stand(place, slope, 1.2, 1)
	t.near(math.acos(half.UpVector.Y), 0.3, 0.01, "half way with the slope")
	t.near(math.acos(whole.UpVector.Y), 0.6, 0.01, "flat plants follow the slope")
	t.near(half.RightVector:Dot(half.UpVector), 0, 1e-5, "a proper frame")
	t.near(half.RightVector:Cross(half.UpVector):Dot(half.LookVector), -1, 1e-4, "not mirrored")
	t.eq(GroundCover.depth(0), 1, "starts under the ground")
	t.eq(GroundCover.depth(1), 0, "ends on it")
	for step = 0, 400 do
		t.ok(math.abs(GroundCover.wind(step * 0.37, step * 3.1, -step * 1.7)) <= 1, "the wind stays within its strength")
	end
end
