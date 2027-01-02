--!strict
-- What grows where on the ground around the camera, as pure functions of the cell (GroundCoverController shows it).
-- A cell holds clumps, a clump holds items. Every item has a rank: 1 = seen from afar, 2 = middle, 3 = only close by.
-- A cell in ring r shows its items up to rank r, so nothing changes its place or kind while one walks closer.

local GroundCover = {}

GroundCover.CELL = 14
GroundCover.GENTLE = math.cos(math.rad(28)) -- rock flatter than this may carry a creeper

export type Kind = {
	sizes: { number }, -- three fixed scales; parts are never resized later
	lean: number, -- how far it follows the slope: flat plants all the way, upright ones half way
	sway: number, -- radians in the strongest wind, 0 = stands still
	solid: boolean?, -- one walks over it, not through it
}
-- x and z from the origin of the site; x2, z2 = second try if the first place is a rock, a building or too steep
-- cover = the clump belongs to the tall cover of a catch ground (Logic/Cover); top = look for its ground from this height, in a cave
export type Clump = { x: number, z: number, x2: number, z2: number, taste: number, flower: string?, cover: string?, top: number? }
export type Item = {
	clump: number,
	lead: boolean, -- the middle of the clump; always comes before the others of its clump
	dx: number, -- from the middle of the clump
	dz: number,
	rank: number,
	size: number, -- 1..3
	yaw: number,
	roll: number, -- 0..1, decides the kind
}
export type Plan = { clumps: { Clump }, items: { Item }, counts: { number } } -- counts[r] = items up to rank r
-- meadow and moss carry plants; "bare" = ways, earth, beds
export type Ground = "meadow" | "moss" | "bare" | "rock" | "steep" | "water" | "none"
export type Spot = { x: number, z: number, radius: number }

local rad = math.rad

GroundCover.KINDS = {
	grass_tall = { sizes = { 0.6, 0.75, 0.95 }, lean = 0.5, sway = rad(5) },
	grass_meadow = { sizes = { 0.8, 1, 1.25 }, lean = 0.5, sway = rad(4) },
	grass_sedge = { sizes = { 0.75, 0.95, 1.2 }, lean = 0.5, sway = rad(2.5) },
	grass_tussock = { sizes = { 0.7, 0.9, 1.15 }, lean = 0.5, sway = rad(2.5) },
	flower_umbel = { sizes = { 0.65, 0.8, 1 }, lean = 0.5, sway = rad(3.5) },
	flower_nod = { sizes = { 0.7, 0.85, 1.05 }, lean = 0.5, sway = rad(4) },
	fern = { sizes = { 0.7, 0.95, 1.3 }, lean = 0.5, sway = rad(2.5) },
	ground_spiky = { sizes = { 0.6, 0.75, 0.95 }, lean = 0.5, sway = 0 },
	ground_rosette = { sizes = { 0.6, 0.8, 1.1 }, lean = 1, sway = 0 },
	ground_moss = { sizes = { 0.7, 0.95, 1.3 }, lean = 1, sway = 0 },
	ground_creeper = { sizes = { 0.8, 1, 1.25 }, lean = 1, sway = 0 },
} :: { [string]: Kind }

type Choice = { any } -- name, share, name, share ...; the shares add up to 1
local MIX: { [string]: { Choice } } = { -- by rank
	meadow = {
		{ "grass_tall", 0.52, "grass_meadow", 0.32, "ground_spiky", 0.16 },
		{ "grass_meadow", 0.7, "grass_tall", 0.16, "grass_sedge", 0.14 },
		{ "grass_tussock", 0.46, "grass_meadow", 0.36, "ground_rosette", 0.09, "grass_sedge", 0.09 },
	},
	moss = {
		{ "fern", 1 },
		{ "fern", 0.72, "grass_sedge", 0.2, "ground_rosette", 0.08 },
		{ "ground_moss", 0.42, "ground_creeper", 0.24, "ground_rosette", 0.19, "fern", 0.15 },
	},
}
-- Inside the ring of a catch spot everything stays low.
local LOW: { [string]: Choice } = {
	meadow = { "grass_tussock", 0.7, "ground_rosette", 0.3 },
	moss = { "ground_moss", 0.65, "ground_creeper", 0.35 },
}

local GAP = -0.1 -- below this value of the field nothing grows but a few loners
local TRIES = 3 -- places per cell where a clump may stand
local BIG = 0.5 -- share of the clumps that are seen from afar
local BLOOM = 0.14
local STEEP = math.cos(rad(40))
local RING_CLEAR = 2.3 -- studs on both sides of the ring of a catch spot
local FRINGE = 2.8 -- so far plants creep onto a way
local GOLDEN = 2.39996
local TAU = 2 * math.pi

local GROUNDS: { [string]: Ground } = {
	Grass = "meadow", LeafyGrass = "moss", Ground = "bare", Mud = "bare", Water = "water",
	Rock = "rock", Slate = "rock", Basalt = "rock", Sandstone = "rock", Limestone = "rock", Granite = "rock",
}

-- Terrain material by name and how upright the ground is. Materials nobody named carry nothing.
function GroundCover.ground(material: string, normalY: number): Ground
	local ground = GROUNDS[material] or "none"
	if ground == "water" or ground == "none" then
		return ground
	end
	return if normalY < STEEP then "steep" else ground
end

function GroundCover.carries(ground: Ground?): boolean
	return ground == "meadow" or ground == "moss"
end

-- Is it worth trying a step aside? At the foot of rocks and walls this makes the growth denser.
function GroundCover.blocked(ground: Ground): boolean
	return ground == "rock" or ground == "steep" or ground == "none"
end

-- How lush the place is, about -0.7 .. 0.7. Large patches with a ragged edge.
function GroundCover.lush(x: number, z: number): number
	return math.noise(x / 47 + 3.7, z / 47 - 8.1, 0.5) + 0.35 * math.noise(x / 13 - 5.3, z / 13 + 1.9, 7.5)
end

-- The flower of the patch this place lies in, if any. A patch has only one kind.
function GroundCover.flower(x: number, z: number): string?
	if math.noise(x / 39 - 21.3, z / 39 + 14.6, 2.5) < BLOOM then
		return nil
	end
	return if math.noise(x / 170 + 6.2, z / 170 + 9.4, 4.5) < 0 then "flower_umbel" else "flower_nod"
end

function GroundCover.plan(cellX: number, cellZ: number): Plan
	local cell = GroundCover.CELL
	local rng = Random.new((cellX * 92837111 + cellZ * 689287499 + 77) % 2147483647)
	local clumps: { Clump } = {}
	local ranks: { { Item } } = { {}, {}, {} }

	local function add(rank: number, far: number, turn: number, lead: boolean)
		local size = if rank == 1 then rng:NextInteger(2, 3) else rng:NextInteger(1, 3)
		table.insert(ranks[rank], {
			clump = #clumps,
			lead = lead,
			dx = math.cos(turn) * far,
			dz = math.sin(turn) * far,
			rank = rank,
			size = size,
			yaw = rng:NextNumber(0, TAU),
			roll = rng:NextNumber(0, 1),
		})
	end

	for _ = 1, TRIES do
		local x, z = (cellX + rng:NextNumber(0, 1)) * cell, (cellZ + rng:NextNumber(0, 1)) * cell
		local aside, far = rng:NextNumber(0, TAU), rng:NextNumber(4, 6.5)
		local value = GroundCover.lush(x, z) + rng:NextNumber(-0.06, 0.06)
		local chance, big = rng:NextNumber(0, 1), rng:NextNumber(0, 1) < BIG
		local taste, turn = rng:NextNumber(0, 1), rng:NextNumber(0, TAU)
		local loner = value < GAP
		if loner and chance > 0.14 then
			continue
		end
		table.insert(clumps, {
			x = x, z = z, x2 = x + math.cos(aside) * far, z2 = z + math.sin(aside) * far,
			taste = taste, flower = GroundCover.flower(x, z),
		})
		if loner then
			add(3, 0, 0, true)
			if chance < 0.06 then
				add(3, rng:NextNumber(1.5, 2.4), turn, false)
			end
			continue
		end
		-- Large ones in the middle, small ones around them, further out where it is lush.
		local wide = 1 + math.clamp(value, 0, 0.5) * 0.8
		local first = if big then 1 else 2
		add(first, 0, 0, true)
		if big and value > 0.12 then
			add(1, rng:NextNumber(1.2, 2.2) * wide, turn, false)
		end
		for number = 1, rng:NextInteger(1, if value > 0.1 then 2 else 1) do
			add(2, rng:NextNumber(1.4, 3) * wide, turn + (number + 1) * GOLDEN, false)
		end
		for number = 1, rng:NextInteger(2, if value > 0.05 then 5 else 3) do
			add(3, rng:NextNumber(2.2, 4.6) * wide, turn + (number + 4) * GOLDEN, false)
		end
	end

	local items: { Item } = {}
	local counts: { number } = {}
	for rank, list in ipairs(ranks) do
		table.move(list, 1, #list, #items + 1, items)
		counts[rank] = #items
	end
	return { clumps = clumps, items = items, counts = counts }
end

-- A cell without small plants, for places where only the tall cover grows.
function GroundCover.bare(): Plan
	return { clumps = {}, items = {}, counts = { 0, 0, 0 } }
end

local function choose(list: Choice, roll: number): string
	local left = roll
	for index = 1, #list - 2, 2 do
		left -= list[index + 1]
		if left < 0 then
			return list[index]
		end
	end
	return list[#list - 1]
end

-- What grows at the place of an item, or nil. `ground` = at the item, `home` = at the middle of its clump.
function GroundCover.kind(clump: Clump, item: Item, ground: Ground, home: Ground, low: boolean): string?
	if ground == "rock" then
		-- a creeper now and then, alone
		return if item.lead and item.roll < 0.15 then "ground_creeper" else nil
	elseif ground == "bare" then
		-- Ways and earth look the same from above, so only the edge of a clump creeps onto them.
		local near = item.dx * item.dx + item.dz * item.dz < FRINGE * FRINGE
		local tuft = not item.lead and near and item.roll < 0.3 and GroundCover.carries(home)
		return if tuft then "grass_tussock" else nil
	elseif not GroundCover.carries(ground) then
		return nil
	end
	local roll = if item.roll < 0.65 then clump.taste else (item.roll - 0.65) / 0.35 -- most of a clump is of one kind
	if low then
		return choose(LOW[ground], roll)
	end
	local flower = clump.flower
	if flower and item.rank <= 2 then
		local share = if ground == "moss" then 0.3 elseif item.rank == 1 then 0.6 else 0.75
		if (item.roll * 7.3) % 1 < share then
			return flower
		end
	end
	return choose(MIX[ground][item.rank], roll)
end

-- "ring" = nothing may hide the ring of the catch spot, "inside" = only low plants.
function GroundCover.atSpot(spots: { Spot }, x: number, z: number): string?
	for _, spot in spots do
		local dx, dz = x - spot.x, z - spot.z
		local reach = spot.radius + RING_CLEAR
		local square = dx * dx + dz * dz
		if square < reach * reach then
			local inner = math.max(spot.radius - RING_CLEAR, 0)
			return if square > inner * inner then "ring" else "inside"
		end
	end
	return nil
end

-- Ring of a cell: 3 = near, 2 = middle, 1 = far, 0 = nothing. It keeps its ring for `margin` studs on the way out.
function GroundCover.ring(distance: number, near: number, middle: number, far: number, now: number, margin: number): number
	local ring = if distance < near then 3 elseif distance < middle then 2 elseif distance < far then 1 else 0
	if ring < now then
		local back = distance - margin
		return math.min(now, if back < near then 3 elseif back < middle then 2 elseif back < far then 1 else 0)
	end
	return ring
end

-- Cells around the middle one, nearest first. X and Z = the cell, Y = its squared distance, in cells.
function GroundCover.around(radius: number): { Vector3 }
	local reach = math.ceil(radius / GroundCover.CELL) + 1
	local list: { Vector3 } = {}
	for x = -reach, reach do
		for z = -reach, reach do
			if x * x + z * z <= reach * reach then
				table.insert(list, Vector3.new(x, x * x + z * z, z))
			end
		end
	end
	table.sort(list, function(a: Vector3, b: Vector3): boolean
		if a.Y ~= b.Y then
			return a.Y < b.Y
		end
		return if a.X ~= b.X then a.X < b.X else a.Z < b.Z
	end)
	return list
end

-- Standing frame of a plant: its own up vector goes `lean` of the way from upright to the slope.
function GroundCover.stand(position: Vector3, normal: Vector3, yaw: number, lean: number): CFrame
	local up = Vector3.yAxis:Lerp(normal, lean).Unit
	local look = Vector3.new(-math.sin(yaw), 0, -math.cos(yaw))
	return CFrame.fromMatrix(position, look:Cross(up).Unit, up)
end

-- How deep a growing plant still is, 1 = all of it under the ground, 0 = there. Fast at first, then slow.
function GroundCover.depth(lift: number): number
	local rest = 1 - math.clamp(lift, 0, 1)
	return rest * rest
end

-- The wind as a wave that runs over the land, -1 .. 1.
function GroundCover.wind(clock: number, x: number, z: number): number
	local along = x * 0.8 + z * 0.6
	local gust = 0.5 + 0.5 * math.sin(clock * 0.45 - along * 0.035)
	return 0.25 * gust + (0.25 + 0.5 * gust) * math.sin(clock * 1.9 - along * 0.16 + math.sin(x * 1.7 + z * 2.3) * 0.7)
end

return table.freeze(GroundCover)
