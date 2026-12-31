--!strict
-- Cliff face kit: soft layered rock along a line, with pillars, ledges, a grass lip and hanging plants.
--
-- Points run LEFT TO RIGHT as seen by somebody in front of the wall, at the foot of the visible face.
--
-- DIMENSIONS (studs)
--   core          dark blocks, front 7.5 behind the line, 9 deep: closes every gap between the stones
--   thick band    7 to 12 high, stones 15 to 27 wide, 13 deep
--   thin band     3.2 to 4.6 high, set back 2: the shadow line that keeps the wall from looking like bricks
--   shelf band    about every third thick band sticks out 3 more and wears cushions
--   pillar        stack of 3 to 6 cakes, diameter 11 to 18, 40 to 100 % of the height, grass cap
--   grass lip     5 high, its top 0.2 above `height`, overhangs 4 to 6, with drips of 4 to 8
--   lean          0.07 per stud of height
--   bay           24 to 40 wide, stands up to 4 further out or in. Layers and columns take turns, a pillar hides most
--                 of the joints. Without bays the wall looks like a row of sofas.
--   column        9 to 14 wide, 36 to 100 % of the height, two stones on top of each other
--
-- WORKED EXAMPLE: points (40,0,0) -> (-40,0,0), seen from -Z. direction = (-1,0,0), outward = direction x up
-- = (-1,0,0) x (0,1,0) = (0,0,-1): towards the viewer. A stone at distance 20 stands at x = 20; its frame looks to -Z,
-- its width lies on X, and `push` = 3 moves it to z = -3.

local Forms = require(script.Parent.Forms)

local C, ROCK, SOLID = Forms.C, Forms.ROCK, Forms.SOLID
local v3 = Vector3.new

export type Range = { from: number, to: number } -- distance along the line
export type CliffOptions = {
	name: string?,
	calm: { Range }?, -- behind falls and doors: no pillars, plants or drips
	clear: { Range }?, -- a wooden walk hangs here: no pillars, shelves or foot stones, all stones stay behind the line + 3
	open: { Range }?, -- no wall at all (cave mouth), up to `openHeight`
	openHeight: number?,
	pillars: number?, -- share of the usual number, default 1
	plants: number?, -- share, default 1
	lip: boolean?, -- grass on top, default true
	foot: boolean?, -- boulders at the foot, default true
	lean: number?,
	at: CFrame?, -- pivot, default: middle of the line
}

local Cliff = {}

local function within(ranges: { Range }?, distance: number, margin: number): boolean
	for _, range in ranges or {} :: { Range } do
		if distance > range.from - margin and distance < range.to + margin then
			return true
		end
	end
	return false
end

-- Hanging plant, 5 to 7 parts: stem, overlapping cushions that get smaller, a blossom bell at the tip.
function Cliff.vine(parent: Instance, from: Vector3, length: number, out: Vector3, rng: Random): Part
	local tip = from - v3(0, length, 0) + out * 0.4
	local seconds, phase = rng:NextNumber(4, 6), rng:NextNumber()
	local stem = Forms.rod(parent, "VineStem", from, tip, 0.6, C.forest)
	Forms.move(stem, "Sway", 3, seconds, phase)
	local count = math.clamp(math.round(length / 4), 3, 4)
	local color = if rng:NextNumber() < 0.5 then C.forest else C.moss
	for index = 1, count do
		local t = (index - 0.7) / count
		local wide = (4.6 - 2.4 * t) * rng:NextNumber(0.9, 1.1)
		local side = v3(-out.Z, 0, out.X) * (if index % 2 == 0 then 0.4 else -0.4)
		local place = Forms.facing(from:Lerp(tip, t) + side, out)
		local leaf = Forms.egg(parent, "VineLeaf", v3(wide, length / count * 1.15, wide * 0.8), place, Forms.vary(color, rng))
		Forms.move(leaf, "Sway", 3, seconds, phase)
	end
	Forms.egg(parent, "VineBell", v3(2, 2.6, 2), CFrame.new(tip), if rng:NextNumber() < 0.5 then C.pink else C.pearl)
	return stem
end

-- Stack of soft pancakes. Returns the lowest one. `lean` pushes the upper ones towards `away`.
function Cliff.pillar(parent: Instance, foot: Vector3, diameter: number, height: number, away: Vector3, rng: Random, capped: boolean?): BasePart
	local first: BasePart? = nil
	local y = -1.5
	local index = 0
	while y < height - 0.5 do
		index += 1
		local rest = height - y
		local thick = diameter * rng:NextNumber(0.34, 0.76)
		if rest < thick * 1.45 then
			thick = rest
		end
		local share = y / height
		local wide = diameter * (1 - 0.3 * share) * rng:NextNumber(0.9, 1.1)
		if index % 3 == 0 then
			wide *= 0.86 -- a waist now and then
		end
		local shift = away * (y * 0.07) + v3(rng:NextNumber(-0.6, 0.6), 0, rng:NextNumber(-0.6, 0.6))
		local place = CFrame.new(foot + shift + v3(0, y + thick / 2, 0)) * CFrame.Angles(0, rng:NextNumber(0, 6), 0)
		local tone = Forms.ROCK_LIST[(index + rng:NextInteger(0, 1)) % 3 + 1]
		-- 0.5 taller than the step, so that the stones sink into each other
		local cake = Forms.cake(parent, "PillarStone", v3(wide, thick + 0.5, wide), place, Forms.vary(tone, rng, 0.06), SOLID)
		first = first or cake
		y += thick
	end
	if capped ~= false then
		local top = foot + away * (height * 0.07) + v3(0, height, 0)
		local wide = diameter * 0.78
		Forms.cake(parent, "PillarGrass", v3(wide, 2.6, wide), CFrame.new(top + v3(0, 0.4, 0)), Forms.vary(C.grass, rng, 0.08), SOLID)
		Forms.egg(parent, "PillarTuft", v3(wide * 0.5, 3.4, wide * 0.46), CFrame.new(top + v3(wide * 0.12, 2, 0)), C.forest)
	end
	return first :: BasePart
end

type Band = { y: number, height: number, thin: boolean, shelf: boolean }

local function bandsOf(height: number, rng: Random): { Band }
	local bands: { Band } = {}
	local y = -2.0
	local thick = 0
	while y < height do
		local thin = #bands % 2 == 1
		local tall = if thin then rng:NextNumber(3.2, 4.6) else rng:NextNumber(7, 12)
		if height - y - tall < 5 then
			tall = height - y
		end
		if not thin then
			thick += 1
		end
		table.insert(bands, { y = y, height = tall, thin = thin, shelf = not thin and thick % 3 == 2 and height - y > 14 })
		y += tall
	end
	return bands
end

type Bay = { from: number, wide: number, push: number }

-- Long soft stones on top of each other.
local function layerBay(model: Model, line: Forms.Line, bay: Bay, height: number, lean: number, options: CliffOptions, rng: Random)
	local openTop = options.openHeight or 16
	for bandIndex, band in bandsOf(height, rng) do
		local tone = if band.thin then ROCK.dark elseif bandIndex % 4 == 1 then ROCK.mid else ROCK.light
		local parts = if band.thin or bay.wide < 22 then 1 else 2
		local split = rng:NextNumber(0.34, 0.66)
		for partIndex = 1, parts do
			local startShare = if partIndex == 1 then 0 else split
			local endShare = if parts == 1 or partIndex == 2 then 1 else split
			local middle = bay.from + bay.wide * (startShare + endShare) / 2
			local wide = bay.wide * (endShare - startShare)
			if band.y < openTop - 3 and within(options.open, middle, wide * 0.4) then
				continue
			end
			local from = Forms.along(line, middle - wide / 2)
			local to = Forms.along(line, middle + wide / 2)
			local out = Forms.outward(to - from)
			local calm = within(options.calm, middle, 2) or within(options.clear, middle, 2)
			local push = bay.push - 5 - (band.y + band.height / 2) * lean
			if band.thin then
				push -= 1.6
			elseif not calm then
				push += rng:NextNumber(-0.6, 2) + (if band.shelf then 3 else 0)
			end
			local deep = if band.shelf then 17 else 13
			local size = v3((to - from).Magnitude + 4, band.height + (if band.thin then 3 else 1.6), deep)
			-- The top layer ends 1.8 below the walking level, or it would show through the grass.
			local y = math.min(band.y + band.height / 2, height - 1.8 - size.Y / 2)
			local center = (from + to) / 2 + out * push + v3(0, y, 0)
			local turn = CFrame.Angles(0, math.rad(rng:NextNumber(-4, 4)), math.rad(rng:NextNumber(-2.4, 2.4)))
			Forms.loaf(model, "CliffStone", size, Forms.facing(center, out) * turn, Forms.vary(tone, rng, 0.05), SOLID)
			if band.shelf and not calm then -- cushions on the shelf
				local top = center + v3(0, size.Y / 2, 0) + out * 5
				local place = Forms.facing(top, out) * CFrame.new(rng:NextNumber(-3, 3), -0.4, 0)
				Forms.egg(model, "CliffMoss", v3(size.X * 0.5, 2.8, 7), place, Forms.vary(C.grass, rng, 0.08))
				Forms.egg(model, "CliffMoss", v3(3.8, 3.4, 3.6), place * CFrame.new(size.X * 0.24, 0.3, 0.4), C.moss)
			end
		end
	end
end

-- Upright stones side by side. Short ones wear grass and have a second, full one behind them.
local function columnBay(model: Model, line: Forms.Line, bay: Bay, height: number, lean: number, rng: Random)
	local count = math.max(2, math.round(bay.wide / 12.5))
	local wide = bay.wide / count
	local tallest = rng:NextInteger(1, count)
	for index = 1, count do
		local position, direction = Forms.along(line, bay.from + (index - 0.5) * wide)
		local out = Forms.outward(direction)
		local limit = height - 1.8 -- see layerBay
		local tall = if index == tallest then limit else height * rng:NextNumber(0.36, 0.86)
		local tone = Forms.ROCK_LIST[(index + tallest) % 3 + 1]
		local push = bay.push - 4 + rng:NextNumber(-0.5, 2.5)
		local cut = tall * rng:NextNumber(0.42, 0.6)
		local lower = position + out * push + v3(0, cut / 2 - 1.5, 0)
		local upper = position + out * (push - 0.8 - tall * lean * 0.5) + v3(0, (cut + tall) / 2 - 1, 0)
		local turn = CFrame.Angles(0, math.rad(rng:NextNumber(-10, 10)), 0)
		Forms.loaf(model, "CliffStone", v3(wide + 3.4, cut + 3, 13), Forms.facing(lower, out) * turn, Forms.vary(tone, rng, 0.05), SOLID)
		local size = v3(wide + 2.2, tall - cut + 2, 12)
		Forms.loaf(model, "CliffStone", size, Forms.facing(upper, out) * turn, Forms.vary(tone, rng, 0.07), SOLID)
		if tall < limit then
			local top = upper + v3(0, (tall - cut) / 2 + 0.7, 0)
			local cap = Forms.facing(top, out) * turn
			Forms.loaf(model, "ColumnGrass", v3(wide + 3, 3, 12.8), cap, Forms.vary(C.grass, rng, 0.07), SOLID)
			local behind = position + out * (push - 6 - height * lean * 0.5) + v3(0, (tall + limit) / 2 - 2, 0)
			local rest = v3(wide + 2.4, limit - tall + 4, 12)
			local other = Forms.ROCK_LIST[(index + tallest + 1) % 3 + 1]
			Forms.loaf(model, "CliffStone", rest, Forms.facing(behind, out), Forms.vary(other, rng, 0.05), SOLID)
		end
	end
end

function Cliff.cliffWall(parent: Instance, points: { Vector3 }, height: number, rng: Random, opts: CliffOptions?): Model
	local options: CliffOptions = opts or {}
	local model = Forms.model(parent, options.name or "CliffWall")
	local line = Forms.line(points)
	local lean = options.lean or 0.07
	local core: BasePart? = nil

	-- Core, one block per 24 studs; above an opening it starts higher.
	local pieces = math.max(1, math.ceil(line.total / 24))
	for index = 1, pieces do
		local step = line.total / pieces
		local middle = (index - 0.5) * step
		local from = Forms.along(line, middle - step / 2)
		local to = Forms.along(line, middle + step / 2)
		local out = Forms.outward(to - from)
		local low = if within(options.open, middle, step * 0.3) then options.openHeight or 16 else -2
		if low < height - 2 then
			local tall = height - 2 - low
			local size = v3((to - from).Magnitude, tall, 9)
			local place = Forms.facing((from + to) / 2 - out * (12 + height * lean * 0.5) + v3(0, low + tall / 2, 0), out)
			local part = Forms.Kit.part(model, "CliffCore", "Block", size, place, ROCK.dark, SOLID)
			core = core or part
		end
	end

	-- Bays: layers of long stones, or a group of columns.
	local bays: { Bay } = {}
	local bayStart = 0
	while bayStart < line.total - 1 do
		local wide = rng:NextNumber(24, 40)
		if line.total - bayStart - wide < 20 then
			wide = line.total - bayStart
		end
		local push = if #bays % 2 == 1 then rng:NextNumber(1, 4) else rng:NextNumber(-3, -0.5)
		if within(options.clear, bayStart + wide / 2, wide / 2) then
			push = math.min(push, -2)
		end
		table.insert(bays, { from = bayStart, wide = wide, push = push })
		bayStart += wide
	end
	local columnFirst = rng:NextInteger(0, 1)
	for index, bay in bays do
		local middle = bay.from + bay.wide / 2
		local blocked = within(options.open, middle, bay.wide / 2) or within(options.calm, middle, bay.wide * 0.3)
		if (index + columnFirst) % 2 == 0 and not blocked and height >= 16 then
			columnBay(model, line, bay, height, lean, rng)
		else
			layerBay(model, line, bay, height, lean, options, rng)
		end
	end

	-- Pillars of different height in front of the bands.
	local pillarShare = options.pillars or 1
	if pillarShare > 0 then
		local index = rng:NextInteger(0, 2)
		local places: { number } = {}
		for bayNumber, bay in bays do
			if bayNumber > 1 and rng:NextNumber() < 0.8 * pillarShare then
				table.insert(places, bay.from + rng:NextNumber(-3, 3))
			end
		end
		for _, distance in places do
			local free = not within(options.calm, distance, 8) and not within(options.clear, distance, 8)
			if free and not within(options.open, distance, 9) then
				local position, direction = Forms.along(line, distance)
				local out = Forms.outward(direction)
				local tall = height * (({ 0.88, 0.4, 0.66 })[index % 3 + 1] + rng:NextNumber(-0.06, 0.06))
				local wide = math.clamp(tall * 0.34, 9, 17) * rng:NextNumber(0.9, 1.15)
				Cliff.pillar(model, position + out * rng:NextNumber(1, 3), wide, tall, -out, rng)
				index += 1
			end
		end
	end

	-- Grass lip with drips. It follows the bays in and out.
	if options.lip ~= false then
		for _, bay in bays do
			local count = math.max(1, math.round(bay.wide / 17))
			local wide = bay.wide / count
			for index = 1, count do
				local distance = bay.from + (index - 0.5) * wide
				local position, direction = Forms.along(line, distance)
				local out = Forms.outward(direction)
				local center = position + v3(0, height - 2.3 + (index % 2) * 0.12, 0) + out * (bay.push * 0.6 - height * lean - 2.6)
				local turn = CFrame.Angles(0, math.rad(rng:NextNumber(-5, 5)), 0)
				local size = v3(wide + 6, 5, 18 + rng:NextNumber(0, 2))
				Forms.loaf(model, "CliffGrass", size, Forms.facing(center, out) * turn, Forms.vary(C.grass, rng, 0.07), SOLID)
				if not within(options.calm, distance, wide / 2) and not within(options.clear, distance, wide / 2) then
					for _, side in { -0.27, 0.22 } do
						local long = rng:NextNumber(4, 8.5)
						local place = Forms.facing(center + out * 8 - v3(0, long * 0.26, 0), out) * CFrame.new(side * wide, 0, 0)
						Forms.egg(model, "GrassDrip", v3(rng:NextNumber(4, 6), long, 3), place, Forms.vary(C.grass, rng, 0.07))
					end
				end
			end
		end
	end

	-- Hanging plants.
	local plants = math.round(line.total / 26 * (options.plants or 1))
	for index = 1, plants do
		local distance = (index - 0.5 + rng:NextNumber(-0.3, 0.3)) * line.total / plants
		if not within(options.calm, distance, 3) and not within(options.clear, distance, 3) then
			local position, direction = Forms.along(line, distance)
			local out = Forms.outward(direction)
			local push = 0
			for _, bay in bays do
				if distance >= bay.from and distance < bay.from + bay.wide then
					push = bay.push
				end
			end
			-- right at the front edge of the lip, see above
			local from = position + v3(0, height - 2.6, 0) + out * (push * 0.6 + 6 - height * lean)
			Cliff.vine(model, from, math.min(height * 0.5, rng:NextNumber(8, 17)), out, rng)
		end
	end

	-- Boulders at the foot tie the wall to the ground.
	if options.foot ~= false then
		local distance = rng:NextNumber(2, 8)
		while distance < line.total do
			local free = not within(options.calm, distance, 2) and not within(options.clear, distance, 2)
			if free and not within(options.open, distance, 3) then
				local position, direction = Forms.along(line, distance)
				local out = Forms.outward(direction)
				local wide = rng:NextNumber(5, 10)
				local place = Forms.facing(position + out * rng:NextNumber(1, 4) + v3(0, wide * 0.2, 0), out)
				local tone = Forms.ROCK_LIST[rng:NextInteger(1, 3)]
				local turned = place * CFrame.Angles(0, rng:NextNumber(-1, 1), math.rad(rng:NextNumber(-8, 8)))
				Forms.loaf(model, "FootStone", v3(wide, wide * 0.72, wide * 0.85), turned, Forms.vary(tone, rng, 0.06), SOLID)
			end
			distance += rng:NextNumber(9, 19)
		end
	end

	local middle, direction = Forms.along(line, line.total / 2)
	return Forms.finish(model, core :: BasePart, options.at or Forms.facing(middle, Forms.outward(direction)))
end

return Cliff
