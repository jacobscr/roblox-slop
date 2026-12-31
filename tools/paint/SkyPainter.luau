--!strict
--!native
--!optimize 2
-- Paints a sky as six cube faces from a recipe in Paints. Every pixel is computed from the direction it
-- shows, so the faces join without a seam. Runs only in Edit: tools/paint_preview.py shows the result,
-- tools/upload_paints.py makes private images of it (Config/PaintIds).

local AssetService = game:GetService("AssetService")

local Paints = require(script.Parent.Paints)

local SkyPainter = {}

local FACES = { "Front", "Left", "Back", "Right", "Up", "Down" }
SkyPainter.faces = FACES

-- u right, v up in the image, both -1..1. Measured in Studio with marked test images.
local function direction(face: string, u: number, v: number): (number, number, number)
	if face == "Front" then
		return u, v, -1
	elseif face == "Left" then
		return 1, v, u
	elseif face == "Back" then
		return -u, v, 1
	elseif face == "Right" then
		return -1, v, -u
	elseif face == "Up" then
		return v, 1, -u
	end
	return u, -1, -v
end

-- The inverse for stars: where a direction lands on a face, or nil if it is not on it.
local function project(face: string, d: Vector3): (number?, number?)
	local x, y, z = d.X, d.Y, d.Z
	if face == "Front" and z < -0.3 then
		return x / -z, y / -z
	elseif face == "Left" and x > 0.3 then
		return z / x, y / x
	elseif face == "Back" and z > 0.3 then
		return -x / z, y / z
	elseif face == "Right" and x < -0.3 then
		return -z / -x, y / -x
	elseif face == "Up" and y > 0.3 then
		return -z / y, x / y
	end
	return nil, nil
end

local function smooth(low: number, high: number, value: number): number
	local t = math.clamp((value - low) / (high - low), 0, 1)
	return t * t * (3 - 2 * t)
end

local noise = math.noise

type Heap = {
	azimuth: number,
	base: number,
	top: number,
	soft: number, -- how far the lower edge fades
	reach: number,
	biggest: number,
	balls: { { x: number, y: number, radius: number, near: number } },
}

local function turnBetween(a: number, b: number): number
	return math.abs((a - b + 180) % 360 - 180)
end

-- All in degrees. Big heaps low over the horizon, a few small ones higher up, away from the sun and each other.
local function makeClouds(sky: Paints.Sky): { Heap }
	local rng = Random.new(sky.seed + 100)
	local spec = sky.clouds
	local heaps: { Heap } = {}
	local taken: { number } = {}
	for index = 1, spec.count do
		local small = index % 3 == 0
		local half = if small then rng:NextNumber(3.5, 8) else rng:NextNumber(9, 17)
		local tall = half * rng:NextNumber(0.42, 0.56)
		local base = if small then rng:NextNumber(11, 22) else rng:NextNumber(2.5, 8)
		local azimuth = (index + rng:NextNumber(-0.3, 0.3)) / spec.count * 360
		if small then
			for _ = 1, 40 do
				azimuth = rng:NextNumber(0, 360)
				local free = turnBetween(azimuth, spec.sunAzimuth) > 16 + half
				for _, other in taken do
					free = free and turnBetween(azimuth, other) > 35
				end
				if free then
					break
				end
			end
			table.insert(taken, azimuth)
		end
		local heap: Heap = {
			azimuth = azimuth,
			base = base,
			top = base + tall * 1.8,
			soft = tall * 0.3,
			reach = half * 1.35,
			biggest = 0,
			balls = {},
		}
		local count = if small then 6 else 11
		local peak = rng:NextNumber(-0.35, 0.35)
		for step = 0, count - 1 do
			local along = step / (count - 1) * 2 - 1
			local hump = math.max(0, 1 - math.abs(along - peak * (1 - along * along)) ^ 2.2)
			local radius = tall * (0.3 + 0.52 * hump) * rng:NextNumber(0.78, 1.2)
			heap.biggest = math.max(heap.biggest, radius)
			table.insert(heap.balls, {
				x = half * 0.92 * math.sin(along * math.pi / 2),
				y = base + radius * 0.45 + hump * tall * 0.38 * rng:NextNumber(0.5, 1),
				radius = radius,
				near = rng:NextNumber(0, radius * 0.8),
			})
		end
		table.insert(heaps, heap)
	end

	-- The small ones get their own shape: one clear hump instead of a row of equal balls, and a place where
	-- they do not sit on the tree or the ring planet in the first view of the site.
	local own = Random.new(sky.seed + 200)
	table.clear(taken)
	for index = 3, spec.count, 3 do
		local half = own:NextNumber(3.5, 8)
		local tall = half * own:NextNumber(0.42, 0.56) * 1.15
		local base = own:NextNumber(11, 22)
		local azimuth = 0
		for _ = 1, 60 do
			azimuth = own:NextNumber(0, 360)
			local free = turnBetween(azimuth, spec.sunAzimuth) > 16 + half
			for _, blocked in spec.keepClear do
				free = free and turnBetween(azimuth, blocked) > 14 + half
			end
			for _, other in taken do
				free = free and turnBetween(azimuth, other) > 35
			end
			if free then
				break
			end
		end
		table.insert(taken, azimuth)
		local heap: Heap = {
			azimuth = azimuth,
			base = base,
			top = base + tall * 1.8,
			soft = tall * 0.3,
			reach = half * 1.35,
			biggest = 0,
			balls = {},
		}
		local peak = (if own:NextNumber() < 0.5 then -1 else 1) * own:NextNumber(0.15, 0.4)
		for step = 0, 4 do
			local along = step / 2 - 1
			local hump = math.max(0, 1 - math.abs(along - peak * (1 - along * along)) ^ 1.5)
			local radius = tall * (0.26 + 0.62 * hump) * own:NextNumber(0.92, 1.08)
			heap.biggest = math.max(heap.biggest, radius)
			table.insert(heap.balls, {
				x = half * 0.78 * math.sin(along * math.pi / 2),
				y = base + radius * 0.62 + hump * tall * 0.2,
				radius = radius,
				near = own:NextNumber(0, radius * 0.4),
			})
		end
		heaps[index] = heap
	end
	return heaps
end

-- The alpha byte holds how much of the open sky is left for stars; drawStars resets it.
local function paintFace(sky: Paints.Sky, face: string, size: number, heaps: { Heap }): buffer
	local pixels = buffer.create(size * size * 4)
	local seed = sky.seed
	local stops = sky.stops
	local nebula, clouds = sky.nebula, sky.clouds
	local nx, ny, nz = nebula.normal.X, nebula.normal.Y, nebula.normal.Z
	local inner, outer = nebula.inner, nebula.outer
	local light, shade = clouds.light, clouds.shade
	local highest = 0
	for _, heap in heaps do
		highest = math.max(highest, heap.top)
	end
	local cloudTop = math.sin(math.rad(highest))
	local rng = Random.new(#face + seed) -- dither against colour steps

	for row = 0, size - 1 do
		local v = 1 - (row + 0.5) / size * 2
		for column = 0, size - 1 do
			local x, y, z = direction(face, (column + 0.5) / size * 2 - 1, v)
			local length = math.sqrt(x * x + y * y + z * z)
			x /= length
			y /= length
			z /= length

			local open = 1

			-- base gradient
			local r, g, b
			local last = stops[#stops]
			if y <= stops[1].up then
				local color = stops[1].color
				r, g, b = color.R, color.G, color.B
			elseif y >= last.up then
				r, g, b = last.color.R, last.color.G, last.color.B
			else
				for index = 2, #stops do
					local above = stops[index]
					if y < above.up then
						local below = stops[index - 1]
						local t = smooth(below.up, above.up, y)
						local from, to = below.color, above.color
						r = from.R + (to.R - from.R) * t
						g = from.G + (to.G - from.G) * t
						b = from.B + (to.B - from.B) * t
						break
					end
				end
			end

			if y > -0.05 then
				-- nebula: a warped ribbon, soft and painterly
				local warp = noise(x * 1.7 + seed, y * 1.7, z * 1.7)
				local across = x * nx + y * ny + z * nz + warp * 0.34
				local ribbon = math.exp(-(across * across) / (nebula.width * nebula.width))
				if ribbon > 0.02 then
					local second = noise(x * 2.3, y * 2.3 + seed, z * 2.3 + 5.2)
					local qx, qy, qz = x + warp * 0.18, y + second * 0.18, z + (warp - second) * 0.12
					local puff = 0.55
						+ noise(qx * 2.6, qy * 2.6 + seed, qz * 2.6) * 0.5
						+ noise(qx * 6, qy * 6, qz * 6 + seed) * 0.26
						+ noise(qx * 13 + seed, qy * 13, qz * 13) * 0.13
					local ridge = (1 - math.min(1, math.abs(noise(qx * 3.4 + 3.7, qy * 3.4, qz * 3.4 + seed)) * 3.2)) ^ 2
					local a = math.min(1, ribbon * (smooth(0.18, 0.85, puff) + ridge * 0.12) * nebula.strength) * smooth(0.12, 0.42, y)
					local t = smooth(0.3, 0.85, ribbon * (puff + ridge * 0.2))
					r += (outer.R + (inner.R - outer.R) * t - r) * a
					g += (outer.G + (inner.G - outer.G) * t - g) * a
					b += (outer.B + (inner.B - outer.B) * t - b) * a
				end

				-- clouds: heaps of balls, each lit from above, like everything else in this world
				if y < cloudTop then
					local elevation = math.deg(math.asin(y))
					local azimuth = math.deg(math.atan2(x, -z))
					local flat = math.cos(math.rad(elevation))
					for _, cloud in heaps do
						local far = (azimuth - cloud.azimuth + 180) % 360 - 180
						if math.abs(far) * flat < cloud.reach and elevation > cloud.base - 1 and elevation < cloud.top then
							local cover, sumWeight, sumGlow = 0, 0, 0
							for _, ball in cloud.balls do
								local dx, dy = (far * flat - ball.x) / ball.radius, (elevation - ball.y) / ball.radius
								local d = dx * dx + dy * dy
								if d < 1.1025 then
									local a = 1 - smooth(0.93, 1.05, math.sqrt(d))
									cover = math.max(cover, a)
									-- nearer balls count more, but there is no hard line between two of them
									local depth = math.sqrt(math.max(0, 1 - d)) * ball.radius + ball.near
									local weight = a * math.exp(depth * 6 / cloud.biggest)
									sumWeight += weight
									sumGlow += weight * smooth(-0.75, 0.75, dy * 0.85 - dx * 0.35)
								end
							end
							if cover > 0 and sumWeight > 0 then
								local rise = (elevation - cloud.base) / (cloud.top - cloud.base)
								local a = cover
									* smooth(cloud.base - 0.3, cloud.base + cloud.soft, elevation)
									* clouds.strength
									* (0.75 + 0.25 * smooth(0, 0.4, rise))
								local tone = sumGlow / sumWeight * smooth(0, 0.45, rise) * 0.65 + smooth(0, 0.8, rise) * 0.35
								r += (shade.R + (light.R - shade.R) * tone - r) * a
								g += (shade.G + (light.G - shade.G) * tone - g) * a
								b += (shade.B + (light.B - shade.B) * tone - b) * a
								open *= math.max(0, 1 - a * 1.3)
							end
						end
					end
				end
			end

			local at = (row * size + column) * 4
			buffer.writeu8(pixels, at, math.clamp(r * 255 + rng:NextNumber(), 0, 255))
			buffer.writeu8(pixels, at + 1, math.clamp(g * 255 + rng:NextNumber(), 0, 255))
			buffer.writeu8(pixels, at + 2, math.clamp(b * 255 + rng:NextNumber(), 0, 255))
			buffer.writeu8(pixels, at + 3, open * 255)
		end
		if row % 32 == 31 then
			task.wait()
		end
	end
	return pixels
end

type Star = { at: Vector3, radius: number, bright: number, sparkle: boolean, color: Color3 }

local TINTS = { Color3.fromRGB(255, 214, 236), Color3.fromRGB(200, 255, 246), Color3.fromRGB(255, 240, 190) }

local function makeStars(sky: Paints.Sky): { Star }
	local rng = Random.new(sky.seed)
	local list: { Star } = {}
	local spec = sky.stars
	while #list < spec.count do
		local at = rng:NextUnitVector()
		-- fewer towards the horizon, more along the nebula
		local along = at:Dot(sky.nebula.normal)
		if at.Y > spec.from and rng:NextNumber() < 0.25 + 0.55 * at.Y + 0.45 * math.exp(-along * along / 0.09) then
			local sparkle = #list < spec.sparkles
			local big = rng:NextNumber() ^ 6 -- many tiny ones, few big ones
			table.insert(list, {
				at = at,
				radius = spec.size * (if sparkle then 1.4 else 0.32 + big),
				bright = if sparkle then 1 else math.min(1, 0.35 + 0.35 * rng:NextNumber() + 0.6 * big),
				sparkle = sparkle,
				color = if rng:NextNumber() < 0.3 then TINTS[rng:NextInteger(1, #TINTS)] else spec.color,
			})
		end
	end
	return list
end

-- Measured as angles, not pixels: a star on the edge of two faces fits together and stays round.
local function drawStars(face: string, size: number, pixels: buffer, stars: { Star })
	for _, star in stars do
		local u, v = project(face, star.at)
		if u and v and math.abs(u) < 1.1 and math.abs(v) < 1.1 then
			local px, py = (u + 1) / 2 * size, (1 - v) / 2 * size
			local core = math.max(math.rad(star.radius), 1.2 / size)
			local reach = math.ceil(core * (if star.sparkle then 6 else 2.4) * size / 2 * (1 + u * u + v * v)) + 2
			local right = star.at:Cross(Vector3.yAxis).Unit
			local up = right:Cross(star.at)
			local color = star.color
			for y = math.max(0, math.floor(py - reach)), math.min(size - 1, math.floor(py + reach)) do
				for x = math.max(0, math.floor(px - reach)), math.min(size - 1, math.floor(px + reach)) do
					local away = Vector3.new(direction(face, (x + 0.5) / size * 2 - 1, 1 - (y + 0.5) / size * 2)).Unit - star.at
					local dx, dy = math.abs(away:Dot(right)), math.abs(away:Dot(up))
					local a = 1 - smooth(core * 0.5, core * 1.5, math.sqrt(dx * dx + dy * dy))
					if star.sparkle then
						-- four soft points
						local long = core * 5
						local ray = math.max(0, 1 - (dx + dy) / long) * math.max(0, 1 - math.min(dx, dy) / (core * 0.55))
						a = math.max(a, ray * ray)
					end
					local at = (y * size + x) * 4
					a *= star.bright * buffer.readu8(pixels, at + 3) / 255 -- hidden behind clouds
					if a > 0.01 then
						local r, g, b = buffer.readu8(pixels, at), buffer.readu8(pixels, at + 1), buffer.readu8(pixels, at + 2)
						buffer.writeu8(pixels, at, r + (color.R * 255 - r) * a)
						buffer.writeu8(pixels, at + 1, g + (color.G * 255 - g) * a)
						buffer.writeu8(pixels, at + 2, b + (color.B * 255 - b) * a)
					end
				end
			end
		end
	end
	for at = 3, size * size * 4 - 1, 4 do
		buffer.writeu8(pixels, at, 255)
	end
end

-- Turns pixels into content that replicates and needs no editable memory on phones. Yields; nil if refused.
function SkyPainter.toContent(pixels: buffer, size: number): Content?
	local extent = Vector2.new(size, size)
	local image = AssetService:CreateEditableImage({ Size = extent })
	if image == nil then
		return nil
	end
	image:WritePixelsBuffer(Vector2.zero, extent, pixels)
	local result, content = AssetService:CreateDataModelContentAsync(Content.fromObject(image))
	image:Destroy()
	return if result == Enum.CreateContentResult.Success then content else nil
end

-- Pixels of one finished face and their edge length.
function SkyPainter.paintOne(recipe: Paints.Sky, face: string, size: number): (buffer, number)
	-- Nobody looks straight down past the ground disc: one small flat colour is enough.
	local faceSize = if face == "Down" then 8 else size
	local pixels = paintFace(recipe, face, faceSize, makeClouds(recipe))
	drawStars(face, faceSize, pixels, makeStars(recipe))
	return pixels, faceSize
end

-- Returns a Sky with all six faces, or nil if an image was refused. Yields for a few seconds.
function SkyPainter.paint(recipe: Paints.Sky, size: number): Sky?
	local sky = Instance.new("Sky")
	for _, face in FACES do
		local pixels, faceSize = SkyPainter.paintOne(recipe, face, size)
		local content = SkyPainter.toContent(pixels, faceSize)
		if content == nil then
			sky:Destroy()
			return nil
		end
		(sky :: any)[`Skybox{face}Content`] = content
	end
	return sky
end

return SkyPainter
