--!strict
-- The tall cover of the catch grounds: which clump stands where in a cell of GroundCover. Pure functions of the outline, so
-- what one sees and where one may catch come from the same line. GroundCoverController shows the plants.
-- Close by a clump is its real model, farther out a coarse copy of the same place and turn, far away only every second one.

local GroundCover = require(script.Parent.GroundCover)
local GroundMap = require(script.Parent.GroundMap)
local Types = require(script.Parent.Parent.Types)

type Plan = GroundCover.Plan

local Cover = {}

export type Area = { cover: string, ground: Types.Ground } -- in studs from the origin of the site
type Style = {
	near: { any }, -- model, share, model, share ...
	edge: string?, -- its own low model for the border, front outwards
	far: string,
	pitch: number, -- studs between two clumps
	wet: number?, -- also stands in water up to this deep
	loose: boolean?, -- stones: also on rock and slopes, small plants between them
	front: boolean?, -- has a burrow: at the border it opens outwards
	gap: number?, -- own value for GAP
	dry: boolean?, -- desert plants: on sand and rock too
	under: boolean?, -- under a roof: what grows above on the hill does not matter
}

local rad = math.rad

-- sizes: 1 = at the border, 2 = inside, 3 = the far copy when only every second one is left, 4 = in deep water, where only the
-- upper half shows
Cover.KINDS = {
	tall_grass_a = { sizes = { 0.75, 1.05, 1.2 }, lean = 0.6, sway = rad(6) },
	tall_grass_b = { sizes = { 0.75, 1.05, 1.2 }, lean = 0.6, sway = rad(7) },
	tall_grass_c = { sizes = { 0.75, 1.05, 1.2 }, lean = 0.6, sway = rad(4) },
	tall_grass_edge = { sizes = { 0.9, 1.05, 1.2 }, lean = 0.6, sway = rad(5) },
	tall_grass_far = { sizes = { 0.75, 1.1, 1.45 }, lean = 0.6, sway = 0 },
	reed_bed_a = { sizes = { 0.7, 1, 1.15, 1.45 }, lean = 0, sway = rad(4) },
	reed_bed_b = { sizes = { 0.7, 1, 1.15, 1.45 }, lean = 0, sway = rad(5) },
	reed_bed_c = { sizes = { 0.75, 1, 1.15 }, lean = 0, sway = rad(5) },
	reed_bed_far = { sizes = { 0.7, 1.05, 1.35, 1.5 }, lean = 0, sway = 0 },
	fern_thicket_a = { sizes = { 0.65, 1.05, 1.2 }, lean = 0.7, sway = rad(3) },
	fern_thicket_b = { sizes = { 0.65, 1.05, 1.2 }, lean = 0.7, sway = rad(3) },
	fern_thicket_far = { sizes = { 0.65, 1.1, 1.45 }, lean = 0.7, sway = 0 },
	scree_bed_a = { sizes = { 0.6, 0.95, 1.15 }, lean = 1, sway = 0, solid = true },
	scree_bed_b = { sizes = { 0.6, 0.95, 1.15 }, lean = 1, sway = 0, solid = true },
	scree_bed_far = { sizes = { 0.6, 1, 1.35 }, lean = 1, sway = 0 },
	heath_bloom_a = { sizes = { 0.7, 1.1, 1.25 }, lean = 0.6, sway = rad(3) },
	heath_bloom_b = { sizes = { 0.7, 1.1, 1.25 }, lean = 0.6, sway = rad(3) },
	heath_bloom_far = { sizes = { 0.7, 1.15, 1.5 }, lean = 0.6, sway = 0 },
	leaf_drift = { sizes = { 0.7, 1.1, 1.25 }, lean = 1, sway = 0 },
	leaf_drift_b = { sizes = { 0.7, 1.1, 1.25 }, lean = 1, sway = 0 },
	leaf_drift_far = { sizes = { 0.7, 1.15, 1.5 }, lean = 1, sway = 0 },
	cave_sprout_a = { sizes = { 0.7, 1, 1.15 }, lean = 0.4, sway = 0 },
	cave_sprout_b = { sizes = { 0.7, 1, 1.15 }, lean = 0.4, sway = 0 },
	dune_grass_a = { sizes = { 0.75, 1, 1.15 }, lean = 0.6, sway = rad(6) },
	dune_grass_b = { sizes = { 0.75, 1, 1.15 }, lean = 0.6, sway = rad(7) },
	dune_grass_edge = { sizes = { 1, 1.25, 1.4 }, lean = 0.6, sway = rad(5) },
	dune_grass_far = { sizes = { 0.65, 0.85, 1.1 }, lean = 0.6, sway = 0 },
	fog_grass = { sizes = { 0.75, 1, 1.15 }, lean = 0.6, sway = rad(5) },
	fog_disc = { sizes = { 0.55, 0.75, 0.9 }, lean = 0.5, sway = 0 },
	fog_spear = { sizes = { 0.6, 0.8, 1 }, lean = 0.6, sway = rad(4) },
	canyon_fern = { sizes = { 0.7, 1, 1.15 }, lean = 0.7, sway = rad(3) },
	canyon_fern_far = { sizes = { 0.7, 1.05, 1.3 }, lean = 0.7, sway = 0 },
	basalt_bed_a = { sizes = { 0.6, 0.95, 1.15 }, lean = 1, sway = 0, solid = true },
	basalt_bed_b = { sizes = { 0.6, 0.95, 1.15 }, lean = 1, sway = 0, solid = true },
	basalt_bed_far = { sizes = { 0.6, 1, 1.35 }, lean = 1, sway = 0 },
	bed_shard_a = { sizes = { 0.65, 1, 1.15 }, lean = 0.5, sway = 0 },
	bed_shard_b = { sizes = { 0.65, 1, 1.15 }, lean = 0.5, sway = 0 },
	bed_shard_far = { sizes = { 0.75, 1.15, 1.5 }, lean = 0.5, sway = 0 },
	blue_fern_a = { sizes = { 0.75, 1.1, 1.25 }, lean = 0.7, sway = rad(3) },
	blue_fern_b = { sizes = { 0.85, 1.3, 1.5 }, lean = 0.7, sway = rad(3) },
	blue_fern_far = { sizes = { 0.8, 1.15, 1.4 }, lean = 0.7, sway = 0 },
	bed_cap = { sizes = { 0.7, 1, 1.15 }, lean = 0.4, sway = 0 },
	bed_cap_far = { sizes = { 0.7, 1.05, 1.3 }, lean = 0.4, sway = 0 },
	slate_bed_a = { sizes = { 0.6, 0.95, 1.15 }, lean = 1, sway = 0, solid = true },
	slate_bed_b = { sizes = { 0.6, 0.95, 1.15 }, lean = 1, sway = 0, solid = true },
	slate_bed_far = { sizes = { 0.6, 1, 1.35 }, lean = 1, sway = 0 },
	glow_reed = { sizes = { 0.65, 0.9, 1, 1.25 }, lean = 0, sway = rad(4) },
	glow_reed_far = { sizes = { 0.65, 0.95, 1.2, 1.35 }, lean = 0, sway = 0 },
	cave_sprout_far = { sizes = { 0.7, 1, 1.3 }, lean = 0.4, sway = 0 },
} :: { [string]: GroundCover.Kind }

-- "water" and "lily" have no entry: there the water itself is the cover.
Cover.STYLES = {
	grass = { near = { "tall_grass_a", 0.46, "tall_grass_b", 0.4, "tall_grass_c", 0.14 }, edge = "tall_grass_edge", far = "tall_grass_far", pitch = 4.3 },
	reed = { near = { "reed_bed_a", 0.55, "reed_bed_b", 0.45 }, edge = "reed_bed_c", far = "reed_bed_far", pitch = 4, wet = 5.4, gap = 0.3 },
	fern = { near = { "fern_thicket_a", 0.55, "fern_thicket_b", 0.45 }, far = "fern_thicket_far", pitch = 4.4 },
	scree = { near = { "scree_bed_a", 0.5, "scree_bed_b", 0.5 }, far = "scree_bed_far", pitch = 5.6, loose = true, front = true },
	heath = { near = { "heath_bloom_a", 0.5, "heath_bloom_b", 0.5 }, far = "heath_bloom_far", pitch = 4.1 },
	leaf = { near = { "leaf_drift", 0.86, "leaf_drift_b", 0.14 }, far = "leaf_drift_far", pitch = 4.8, front = true },
	fungus = { near = { "cave_sprout_b", 0.75, "cave_sprout_a", 0.25 }, far = "cave_sprout_far", pitch = 5.4, loose = true, gap = 0.2, under = true },
	-- Pink Dunes; soft sand has no entry either, the sand itself hides them
	dune_grass = { near = { "dune_grass_a", 0.45, "dune_grass_b", 0.55 }, edge = "dune_grass_edge", far = "dune_grass_far", pitch = 4.3, dry = true },
	fog_wood = { near = { "fog_grass", 0.55, "fog_spear", 0.33, "fog_disc", 0.12 }, far = "fog_spear", pitch = 4.8, dry = true },
	canyon = { near = { "canyon_fern", 0.5, "canyon_fern", 0.5 }, far = "canyon_fern_far", pitch = 4.6, dry = true, gap = 0.3 },
	basalt = { near = { "basalt_bed_a", 0.5, "basalt_bed_b", 0.5 }, far = "basalt_bed_far", pitch = 5.8, loose = true, dry = true, front = true },
	-- Crystal Hollow
	shard = { near = { "bed_shard_a", 0.5, "bed_shard_b", 0.5 }, far = "bed_shard_far", pitch = 4.5, loose = true, dry = true, gap = 0.3 },
	blue_fern = { near = { "blue_fern_a", 0.5, "blue_fern_b", 0.5 }, far = "blue_fern_far", pitch = 4.5, loose = true, dry = true },
	cap_shade = { near = { "bed_cap", 0.5, "bed_cap", 0.5 }, far = "bed_cap_far", pitch = 5, loose = true, dry = true, gap = 0.3 },
	slate = { near = { "slate_bed_a", 0.5, "slate_bed_b", 0.5 }, far = "slate_bed_far", pitch = 5.8, loose = true, dry = true, front = true },
	glow_reed = { near = { "glow_reed", 0.5, "glow_reed", 0.5 }, far = "glow_reed_far", pitch = 4.4, wet = 5.4, dry = true, gap = 0.3 },
} :: { [string]: Style }

local SHIFT = 0.36 -- how far a clump stands off its grid point, in pitches
local RIM = 1.1 -- studs to the line that stay free
local BORDER = 3.4 -- so close to the line stands the low border
local GAP = 0.4 -- above this value of the noise the cover has a hole one can look into
local STRIP = 1.2 -- small plants keep this far away from the cover
local DEEP = 3 -- studs of water from which a reed needs its tallest size
local TAU = 2 * math.pi

local function touches(area: Area, x1: number, z1: number, x2: number, z2: number): boolean
	local ground = area.ground
	return ground.low.X < x2 and ground.high.X > x1 and ground.low.Y < z2 and ground.high.Y > z1
end

-- Direction from the inside to the nearest point of the line.
local function outwards(ground: Types.Ground, x: number, z: number): number
	local here = GroundMap.depth(ground, x, z)
	local dx = here - GroundMap.depth(ground, x + 0.5, z)
	local dz = here - GroundMap.depth(ground, x, z + 0.5)
	return if dx == 0 and dz == 0 then 0 else math.atan2(-dx, -dz) -- yaw: front = (-sin, -cos)
end

local function inSpot(spots: { GroundCover.Spot }, x: number, z: number): boolean
	return GroundCover.atSpot(spots, x, z) ~= nil
end

-- Puts the cover of the areas into the plan of a cell and takes the small plants out of its way. `spots` stay as they are.
function Cover.extend(plan: Plan, cellX: number, cellZ: number, areas: { Area }, spots: { GroundCover.Spot }): Plan
	local cell = GroundCover.CELL
	local x1, z1 = cellX * cell, cellZ * cell
	local here: { Area } = {}
	for _, area in areas do
		if Cover.STYLES[area.cover] and touches(area, x1 - 6, z1 - 6, x1 + cell + 6, z1 + cell + 6) then
			table.insert(here, area)
		end
	end
	if #here == 0 then
		return plan
	end

	local clumps = table.clone(plan.clumps)
	local ranks: { { GroundCover.Item } } = { {}, {}, {} }
	local dropped: { [number]: boolean } = {}
	for _, item in plan.items do
		local clump = clumps[item.clump]
		local x, z = clump.x + item.dx, clump.z + item.dz
		local free = true
		if not inSpot(spots, x, z) then
			for _, area in here do
				local style = Cover.STYLES[area.cover]
				local between = style.under or (style.loose and item.rank == 3)
				if not between and GroundMap.depth(area.ground, x, z) > -STRIP then
					free = false
				end
			end
		end
		-- the others of a clump need its middle
		if item.lead and not free then
			dropped[item.clump] = true
		end
		if free and not dropped[item.clump] then
			table.insert(ranks[item.rank], item)
		end
	end

	for _, area in here do
		local style = Cover.STYLES[area.cover]
		local pitch = style.pitch
		for i = math.floor(x1 / pitch), math.floor((x1 + cell) / pitch) do
			for k = math.floor(z1 / pitch), math.floor((z1 + cell) / pitch) do
				local homeX, homeZ = (i + 0.5) * pitch, (k + 0.5) * pitch
				if homeX < x1 or homeX >= x1 + cell or homeZ < z1 or homeZ >= z1 + cell then
					continue -- belongs to the next cell
				end
				local rng = Random.new((i * 73856093 + k * 19349663 + 11) % 2147483647)
				local x = homeX + rng:NextNumber(-SHIFT, SHIFT) * pitch + (if k % 2 == 0 then 0.25 else -0.25) * pitch
				local z = homeZ + rng:NextNumber(-SHIFT, SHIFT) * pitch
				local yaw, roll, turn = rng:NextNumber(0, TAU), rng:NextNumber(), rng:NextNumber(-0.5, 0.5)
				local depth = GroundMap.depth(area.ground, x, z)
				if depth < RIM or math.noise(x / 9 + 3.1, z / 9 - 7.7, 1.5) > (style.gap or GAP) or inSpot(spots, x, z) then
					continue
				end
				local border = depth < BORDER
				if border and (style.edge or style.front) then
					yaw = outwards(area.ground, x, z) + turn
				end
				table.insert(clumps, { x = x, z = z, x2 = x, z2 = z, taste = 0, cover = area.cover, top = if style.under then area.ground.maxY else nil })
				local rank = if (i + k) % 2 == 0 then 1 else 2
				table.insert(ranks[rank], { clump = #clumps, lead = true, dx = 0, dz = 0, rank = rank, size = if border then 1 else 2, yaw = yaw, roll = roll })
			end
		end
	end

	local items: { GroundCover.Item } = {}
	local counts: { number } = {}
	for rank, list in ipairs(ranks) do
		table.move(list, 1, #list, #items + 1, items)
		counts[rank] = #items
	end
	return { clumps = clumps, items = items, counts = counts }
end

-- Model and size of a clump in a ring of the camera (3 = close by, 1 = far). `deep` = water over its ground.
function Cover.look(cover: string, item: GroundCover.Item, ring: number, deep: number?): (string, number)
	local style = Cover.STYLES[cover]
	if deep and deep > DEEP then
		return if ring < 3 then style.far elseif item.roll < style.near[2] then style.near[1] else style.near[3], 4
	end
	if ring < 3 then
		return style.far, if ring == 1 and item.size == 2 then 3 else item.size
	end
	if item.size == 1 and style.edge then
		return style.edge, 2
	end
	local left = item.roll
	for index = 1, #style.near - 2, 2 do
		left -= style.near[index + 1]
		if left < 0 then
			return style.near[index], item.size
		end
	end
	return style.near[#style.near - 1], item.size
end

-- May it stand on this ground? `deep` = water over the bed.
function Cover.stands(cover: string, ground: GroundCover.Ground, normalY: number, deep: number): boolean
	local style = Cover.STYLES[cover]
	if ground == "water" then
		return style.wet ~= nil and deep <= style.wet
	end
	if style.dry then
		return ground ~= "steep" and normalY > 0.64
	end
	if style.loose then
		return ground ~= "none" and normalY > 0.64 -- up to 50 degrees
	end
	return GroundCover.carries(ground) or ground == "bare"
end

return table.freeze(Cover)
