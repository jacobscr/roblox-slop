--!strict
-- Terrain of the natural highland: layered rock with overhangs, ground that follows slope, water and height, and real
-- water with its own level per reach. One call writes the whole box of a site. Colours: Look.luau.

local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)
local Look = require(script.Parent.Look)

local Highland = {}

local VOXEL, STRIPE, HALF_ROCK = 4, 20, 2 -- the rendered surface lies two studs outside the written one
local LAYER = 13 -- studs per rock layer
local BED = 21 -- the same in the outer wall, which is only seen from afar
local CAVE_SHELL = 9

export type Reach = { from: number, to: number, level: number }
export type River = { points: { Vector3 }, width: number, reaches: { Reach } } -- points = bed, with a sill before every step
export type Water = (x: number, z: number, ground: number) -> number? -- surface over this column, nil = dry
export type Spec = {
	half: number, bottom: number, top: number, seed: number,
	height: (x: number, z: number) -> (number, number, number?, number?), -- ground, studs outside the border, and there: studs to the broken edge, land above it
	water: Water,
	solids: ((x: number, z: number) -> ((y: number) -> (number, string))?)?,
	caves: { Kit.Cave },
	flood: { x: number, z: number, radius: number, level: number }?, -- caves inside stand under water
	woods: (x: number, z: number) -> number, -- 0..1, how much the ground is that of a forest
	trod: (x: number, z: number) -> (number, string?), -- studs to the edge of the nearest way, negative on it
	calm: ((x: number, z: number) -> number)?, -- the same for bridges: below and beside them no rock pushes out
}

local function noise(x: number, y: number, z: number): number
	return math.clamp(math.noise(x, y, z), -1, 1)
end

local function smooth(a: number, b: number, x: number): number
	local t = math.clamp((x - a) / (b - a), 0, 1)
	return t * t * (3 - 2 * t)
end

-- Distance to a line, how far along it, and whether the place lies beyond one of its ends.
function Highland.along(points: { Vector3 }, x: number, z: number): (number, number, boolean)
	local nearest, where, beyond, gone = math.huge, 0, false, 0
	for index = 1, #points - 1 do
		local a, b = points[index], points[index + 1]
		local dx, dz = b.X - a.X, b.Z - a.Z
		local length = math.sqrt(dx * dx + dz * dz)
		local t = ((x - a.X) * dx + (z - a.Z) * dz) / math.max(length * length, 1e-6)
		local s = math.clamp(t, 0, 1)
		local ex, ez = x - (a.X + dx * s), z - (a.Z + dz * s)
		local far = math.sqrt(ex * ex + ez * ez)
		if far < nearest then
			nearest, where = far, gone + length * s
			beyond = (index == 1 and t < 0) or (index == #points - 1 and t > 1)
		end
		gone += length
	end
	return nearest, where, beyond
end

-- Turns a bed that falls evenly into calm reaches with low steps between them: every reach is level, at its end a sill
-- of rock holds the water back.
function Highland.river(bed: { Vector3 }, width: number, step: number, depth: number): River
	local line: { { at: Vector3, s: number } } = {}
	local gone = 0
	for index = 1, #bed - 1 do
		local a, b = bed[index], bed[index + 1]
		local length = Vector3.new(b.X - a.X, 0, b.Z - a.Z).Magnitude
		local count = math.max(math.round(length / 3), 1)
		for part = if index == 1 then 0 else 1, count do
			table.insert(line, { at = a:Lerp(b, part / count), s = gone + length * part / count })
		end
		gone += length
	end
	local high, low = line[1].at.Y, line[#line].at.Y
	local count = math.max(math.round((high - low) / step), 1)
	local fall = (high - low) / count
	local reaches: { Reach } = {}
	local from = 0
	for index = 1, count do
		local to = gone
		for _, one in line do
			if one.at.Y <= high - fall * index then
				to = one.s
				break
			end
		end
		table.insert(reaches, { from = from, to = if index == count then gone else to, level = high - fall * (index - 0.5) + 1.7 })
		from = to
	end
	local points: { Vector3 } = {}
	for _, one in line do
		for index, reach in reaches do
			if one.s <= reach.to or index == #reaches then
				local left = reach.to - one.s
				local floor = reach.level - depth
				if index < #reaches then
					floor += (depth - 0.7) * smooth(9, 3, left)
				end
				table.insert(points, Vector3.new(one.at.X, floor, one.at.Z))
				break
			end
		end
	end
	return { points = points, width = width, reaches = reaches }
end

function Highland.levelOf(river: River, s: number): number
	for _, reach in river.reaches do
		if s <= reach.to then
			return reach.level
		end
	end
	return river.reaches[#river.reaches].level
end

local function newGrid(x: number, y: number): { { { number } } }
	local grid = table.create(x)
	for i = 1, x do
		grid[i] = table.create(y)
		for j = 1, y do
			grid[i][j] = table.create(STRIPE, 0)
		end
	end
	return grid
end

function Highland.build(origin: Vector3, spec: Spec): { [string]: number }
	local terrain = Workspace.Terrain :: any
	terrain.Decoration = false
	Look.apply()
	local slots: { [string]: number } = {}
	for name, one in Look.slots() do
		slots[name] = one.slot
	end
	local seed, half = spec.seed, spec.half
	local bottom = spec.bottom // VOXEL * VOXEL
	local sizeX, sizeY = half * 2 // VOXEL, (spec.top - bottom) // VOXEL
	local count = { wet = 0, rock = 0, columns = 0 }

	-- Heights of all columns first (one row more on every side for the slope).
	local heights: { { number } } = table.create(sizeX + 2)
	local rims: { { number } } = table.create(sizeX + 2) -- studs to the broken edge of the land
	local dug: { { number } } = table.create(sizeX + 2) -- a bed right below the surface shows through the water like grey marble
	for i = 0, sizeX + 1 do
		local row, rim, deeper = table.create(sizeX + 2, 0), table.create(sizeX + 2, -99), table.create(sizeX + 2, 0)
		for k = 0, sizeX + 1 do
			local h, _, edge, top = spec.height(-half + (i - 0.5) * VOXEL, -half + (k - 0.5) * VOXEL)
			h = if top then top else h
			local wx, wz = -half + (i - 0.5) * VOXEL, -half + (k - 0.5) * VOXEL
			local surface = spec.water(wx, wz, h)
			if surface and surface > h and spec.trod(wx, wz) > 1 then
				deeper[k + 1] = math.min((surface - h) * 2, math.max(0, 3.4 - (surface - h)))
			end
			row[k + 1] = h - deeper[k + 1]
			rim[k + 1] = edge or -99
		end
		heights[i + 1], rims[i + 1], dug[i + 1] = row, rim, deeper
		if i % 12 == 0 then
			task.wait()
		end
	end

	for stripe = 0, sizeX // STRIPE - 1 do
		local materials, solid, liquid = newGrid(sizeX, sizeY), newGrid(sizeX, sizeY), newGrid(sizeX, sizeY)
		for i = 1, sizeX do
			local x = -half + (i - 0.5) * VOXEL
			for k = 1, STRIPE do
				local row = stripe * STRIPE + k
				local z = -half + (row - 0.5) * VOXEL
				local h, rim = heights[i + 1][row + 1], rims[i + 1][row + 1]
				local gx = (heights[i + 2][row + 1] - heights[i][row + 1]) / (2 * VOXEL)
				local gz = (heights[i + 1][row + 2] - heights[i + 1][row]) / (2 * VOXEL)
				local slope = math.sqrt(gx * gx + gz * gz)
				local level = spec.water(x, z, h + dug[i + 1][row + 1])
				local trod, tread = spec.trod(x, z)
				local wild = noise(x / 23, z / 23, seed + 0.7) + 0.5 * noise(x / 8, z / 8, seed + 1.7)
				local flood = spec.flood
				local flooded = if flood and (x - flood.x) ^ 2 + (z - flood.z) ^ 2 < flood.radius ^ 2 then flood.level else nil
				count.columns += 1
				if level and level > h then
					count.wet += 1
				end

				-- What covers this column where it is flat enough.
				local edge = slope + wild * 0.14
				local cover = "ground"
				local over = if level then h - level else 99
				if level and over < -0.4 then
					cover = if wild > 0.25 then "gravel" else "bed"
				elseif trod < 0.1 + wild * 0.9 then -- the worn way is painted into the ground, out to its rim
					cover = if tread == "gravel" then "track" else "path"
				elseif edge > 1.08 then
					cover = "slope"
				elseif edge > 0.8 then
					cover = if wild < -0.35 then "gravel" elseif wild < 0.05 then "earth" else "dry"
				elseif level and over < 1.6 then
					cover = if wild > 0.1 then "gravel" else "earth"
				elseif trod < 0.8 and wild > 0.1 then
					cover = "earth"
				elseif level and over < 7 then
					cover = "moss"
				else
					local damp = spec.woods(x, z) + wild * 0.55 - math.max(h - 40, 0) / 90
					if damp > 0.45 then
						cover = "moss"
					elseif wild + math.max(h - 24, 0) / 85 + slope * 0.35 > 0.42 then
						cover = "dry"
					end
				end
				if cover == "slope" then
					count.rock += 1
				end

				-- Rock layers push out and pull back by height; on a slope that is the same as a higher or lower ground.
				local cliff = smooth(0.85, 1.7, slope) * smooth(-1.5, 2.5, if spec.calm then math.min(trod, spec.calm(x, z)) else trod)
				local tilt = x * 0.07 + z * 0.045 + noise(x / 52, z / 52, seed + 3) * 12
				local norm = math.sqrt(1 + slope * slope)
				local column = spec.solids and spec.solids(x, z)
				local high = h + cliff * 14 + 8
				local crest, crack = h, 0
				if cliff > 0 then
					crack = math.max(0, 1 - math.abs(noise(x / 13, z / 13, seed + 5)) * 6) * 6 -- gullies that run down the wall
					for di = -2, 2 do
						for dk = -2, 2 do
							crest = math.max(crest, (heights[i + 1 + di] or heights[i + 1])[row + 1 + dk] or h)
						end
					end
				end
				for j = 1, sizeY do
					local low = bottom + (j - 1) * VOXEL
					local y = low + VOXEL / 2
					local fill, name = 0, cover
					if y < high then
						local ground, shelf = h, false
						if cliff > 0 then
							local part = (y + tilt) / LAYER % 1
							local ledge = if part < 0.72 then part / 0.72 else (1 - part) / 0.28 -- grows outwards, then breaks off
							local out = (ledge - 0.5) * 6.5 + noise(x / 12, y / 8, z / 12 + seed) * 3.4
							ground = math.min(h + (out - crack) * math.min(slope, 3.5) * cliff, crest)
							shelf = part > 0.7 and wild > -0.25 and y > ground - 6 and crack < 2
						end
						fill = math.clamp(0.5 - ((y - ground) / norm + HALF_ROCK) / VOXEL, 0, 1)
						if y < h - (if slope < 0.9 then 9 else 4) or cover == "slope" then
							local stripes = noise((y + tilt) / 6.5, seed, x / 160)
							name = if shelf then (if wild > 0.35 then "dry" else "moss") elseif stripes > 0.12 or crack > 3 then "band" else "slope"
						end
					end
					if fill > 0 and rim > -30 then -- the outer wall: thick beds that stand out, soft ones that fall back, deep clefts
						local down = h - y
						local part = (y + tilt * 1.6) / BED % 1
						local bed = (if part < 0.6 then 7 elseif part < 0.7 then 7 - (part - 0.6) * 170 else -10 + (part - 0.7) * 57) + noise(0.5, math.floor((y + tilt * 1.6) / BED) * 0.37, seed + 9) * 9
						local cleft = math.max(0, 1 - math.abs(noise(x / 30, z / 30, seed + 7)) * 7) * 13
						local wall = rim - bed * smooth(0, 9, down) + cleft * smooth(4, 20, down) + math.clamp(down * 0.1, 0, 14) + noise(x / 11, y / 9, z / 11 + seed) * 4
						fill = math.min(fill, math.clamp(0.5 - wall / VOXEL, 0, 1))
						if down > (if slope < 0.9 then 7 else 3) and wall > -12 then -- a deep enough cover of earth, or the rock shows through
							name = if part > 0.5 and part < 0.66 and down < 70 and wild > -0.1 then "moss" elseif part > 0.64 or cleft > 6 then "band" else "slope"
						end
					end
					if column then
						local distance, what = column(y + HALF_ROCK)
						local more = math.clamp(0.5 - distance / VOXEL, 0, 1)
						if more > fill then
							fill = more
							name = if what == "ground" then (if wild > 0.2 then "dry" else "ground") elseif slots[what] then what else "slope"
						end
					end
					local hollow = false
					if fill > 0 and y < h + 6 then
						local wall = Kit.caveDistance(spec.caves, x, y, z)
						if wall < CAVE_SHELL then
							wall += noise(x / 9, y / 9, z / 9 + seed) * 1.6 - HALF_ROCK
							hollow = wall < 0
							fill = math.min(fill, math.clamp(wall / VOXEL + 0.5, 0, 1))
							if y < h - 3 or slope > 0.9 then
								name = "cave"
							end
						end
					end
					if fill > 0 then
						solid[i][j][k], materials[i][j][k] = fill, slots[name]
					end
					if level and low < level and y > h - 5 and not (hollow and y < h - 1) then
						liquid[i][j][k] = math.clamp((level - low) / VOXEL, 0, 1)
					elseif dug and flooded and y < flooded then
						liquid[i][j][k] = 1
					end
				end
			end
		end
		-- Single voxels that stick out of a crest look like torn cardboard: what has air above and fewer than two neighbours goes.
		for _ = 1, 2 do
			for i = 2, sizeX - 1 do
				local here, left, right = solid[i], solid[i - 1], solid[i + 1]
				for j = sizeY - 1, 2, -1 do
					local line, over = here[j], here[j + 1]
					for k = 1, STRIPE do
						if line[k] > 0 and over[k] < 0.05 then
							local beside = (if left[j][k] > 0.1 then 1 else 0) + (if right[j][k] > 0.1 then 1 else 0)
								+ (if k == 1 or line[k - 1] > 0.1 then 1 else 0) + (if k == STRIPE or line[k + 1] > 0.1 then 1 else 0)
							if beside < 2 then
								line[k] = 0
								count.fins = (count.fins or 0) + 1
							end
						end
					end
				end
			end
		end
		local corner = origin + Vector3.new(-half, bottom, -half + stripe * STRIPE * VOXEL)
		terrain:WriteVoxelChannels(
			Region3.new(corner, corner + Vector3.new(sizeX, sizeY, STRIPE) * VOXEL),
			VOXEL,
			{ SolidMaterialIndex = materials, SolidOccupancy = solid, LiquidOccupancy = liquid }
		)
		task.wait()
	end
	return count
end

-- Ground that touches the top of any water becomes wet: dark rock on walls, mud on flat banks. Without it the water ends in a
-- clean cut. Works on the finished terrain, so it also finds basins and channels that were dug later; running it twice is fine.
function Highland.shores(origin: Vector3, half: number, bottom: number, top: number): number
	local terrain = workspace.Terrain :: any
	Look.apply()
	local slots = Look.slots()
	local rock = { [slots.slope.slot] = true, [slots.band.slot] = true, [slots.cave.slot] = true }
	local changed = 0
	bottom = bottom // VOXEL * VOXEL
	local sizeX, sizeY = half * 2 // VOXEL, (top - bottom) // VOXEL
	for stripe = 0, sizeX // STRIPE - 1 do
		-- One voxel more on both sides, only the middle is written back.
		local corner = origin + Vector3.new(-half, bottom, -half + (stripe * STRIPE - 1) * VOXEL)
		local region = Region3.new(corner, corner + Vector3.new(sizeX, sizeY, STRIPE + 2) * VOXEL)
		local got = terrain:ReadVoxelChannels(region, VOXEL, { "SolidMaterialIndex", "SolidOccupancy", "LiquidOccupancy" })
		local materials, solid, liquid = got.SolidMaterialIndex, got.SolidOccupancy, got.LiquidOccupancy
		local touched = false
		for i = 2, sizeX - 1 do
			for j = 2, sizeY - 1 do
				for k = 1, STRIPE + 2 do
					-- The top of a water: water here and none above.
					if liquid[i][j][k] <= 0.02 or liquid[i][j + 1][k] > 0.02 or solid[i][j + 1][k] > 0.9 then
						continue
					end
					for di = -1, 1 do
						for dk = -1, 1 do
							for dj = -1, 1 do
								local a, b, c = i + di, j + dj, k + dk
								if c > 1 and c < STRIPE + 2 and solid[a][b][c] > (if dj < 1 then 0 else 0.3) then
									local now = materials[a][b][c]
									local wet = if rock[now] then slots.wet.slot elseif dj < 1 and now ~= slots.wet.slot and now ~= slots.path.slot and now ~= slots.track.slot then slots.bed.slot else now
									if wet ~= now then
										materials[a][b][c] = wet
										changed += 1
										touched = true
									end
								end
							end
						end
					end
				end
			end
		end
		if touched then
			terrain:WriteVoxelChannels(region, VOXEL, { SolidMaterialIndex = materials, SolidOccupancy = solid, LiquidOccupancy = liquid })
		end
		if stripe % 4 == 0 then
			task.wait()
		end
	end
	return changed
end

return table.freeze(Highland)
