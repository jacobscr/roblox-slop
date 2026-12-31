--!strict
--!native
--!optimize 2
-- Paints a sky as six cube faces from a recipe in Config/Paints. Every pixel is computed from the direction it
-- shows, so the faces join without a seam. Nothing is uploaded: the images live only while the game runs.

local AssetService = game:GetService("AssetService")

local Paints = require(script.Parent.Config.Paints)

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

local function paintFace(sky: Paints.Sky, face: string, size: number): buffer
	local pixels = buffer.create(size * size * 4)
	local seed = sky.seed
	local stops = sky.stops
	local nebula, clouds = sky.nebula, sky.clouds
	local nx, ny, nz = nebula.normal.X, nebula.normal.Y, nebula.normal.Z
	local inner, outer = nebula.inner, nebula.outer
	local light, shade = clouds.light, clouds.shade

	for row = 0, size - 1 do
		local v = 1 - (row + 0.5) / size * 2
		for column = 0, size - 1 do
			local x, y, z = direction(face, (column + 0.5) / size * 2 - 1, v)
			local length = math.sqrt(x * x + y * y + z * z)
			x /= length
			y /= length
			z /= length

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
					local puff = 0.5
						+ noise(x * 2.6 + warp, y * 2.6 + seed, z * 2.6) * 0.6
						+ noise(x * 6, y * 6, z * 6 + seed) * 0.28
						+ noise(x * 13 + seed, y * 13, z * 13) * 0.12
					local a = ribbon * smooth(0.28, 0.95, puff) * nebula.strength * smooth(0.06, 0.34, y)
					local t = smooth(0.35, 0.9, ribbon * puff * 1.3)
					r += (outer.R + (inner.R - outer.R) * t - r) * a
					g += (outer.G + (inner.G - outer.G) * t - g) * a
					b += (outer.B + (inner.B - outer.B) * t - b) * a
				end

				-- cloud banks: round puffs with one soft shade underneath
				if clouds.strength > 0 and y < clouds.high + 0.05 then
					local cx, cy, cz = x * 3.1, y * 8, z * 3.1
					local puff = noise(cx + seed, cy, cz) + noise(cx * 2.3, cy * 2.1 + seed, cz * 2.3) * 0.45 + noise(cx * 5, cy * 4.4, cz * 5 + seed) * 0.2
					local bank = smooth(clouds.low - 0.04, clouds.low + 0.05, y) * (1 - smooth(clouds.high * 0.45, clouds.high, y))
					local a = smooth(0.2, 0.36, puff + bank * 0.16 - 0.08) * bank * clouds.strength
					if a > 0 then
						local above = noise(cx + seed, cy + 0.42, cz) + noise(cx * 2.3, cy * 2.1 + 0.9 + seed, cz * 2.3) * 0.45
						local t = smooth(-0.1, 0.5, puff - above + 0.22)
						r += (shade.R + (light.R - shade.R) * t - r) * a
						g += (shade.G + (light.G - shade.G) * t - g) * a
						b += (shade.B + (light.B - shade.B) * t - b) * a
					end
				end
			end

			local at = (row * size + column) * 4
			buffer.writeu8(pixels, at, math.clamp(r * 255 + 0.5, 0, 255))
			buffer.writeu8(pixels, at + 1, math.clamp(g * 255 + 0.5, 0, 255))
			buffer.writeu8(pixels, at + 2, math.clamp(b * 255 + 0.5, 0, 255))
			buffer.writeu8(pixels, at + 3, 255)
		end
		if row % 32 == 31 then
			task.wait()
		end
	end
	return pixels
end

type Star = { at: Vector3, radius: number, bright: number, sparkle: boolean }

local function makeStars(sky: Paints.Sky): { Star }
	local rng = Random.new(sky.seed)
	local list: { Star } = {}
	local spec = sky.stars
	while #list < spec.count do
		local at = rng:NextUnitVector()
		-- fewer stars towards the horizon, none in front of the clouds
		if at.Y > spec.from and rng:NextNumber() < 0.35 + at.Y then
			local sparkle = #list < spec.sparkles
			local big = rng:NextNumber() ^ 3
			table.insert(list, {
				at = at,
				radius = spec.size * (if sparkle then 1.5 else 0.55 + big),
				bright = if sparkle then 1 else 0.35 + rng:NextNumber() * 0.6,
				sparkle = sparkle,
			})
		end
	end
	return list
end

local function drawStars(sky: Paints.Sky, face: string, size: number, pixels: buffer, stars: { Star })
	local color = sky.stars.color
	local perDegree = size / 2 * math.rad(1)
	for _, star in stars do
		local u, v = project(face, star.at)
		if u and v and math.abs(u) < 1.1 and math.abs(v) < 1.1 then
			local px, py = (u + 1) / 2 * size, (1 - v) / 2 * size
			-- a flat face shows its corners larger
			local core = math.max(star.radius * perDegree * (1 + u * u + v * v), 0.6)
			local reach = math.ceil(core * (if star.sparkle then 6 else 2.4)) + 1
			for y = math.max(0, math.floor(py - reach)), math.min(size - 1, math.floor(py + reach)) do
				for x = math.max(0, math.floor(px - reach)), math.min(size - 1, math.floor(px + reach)) do
					local dx, dy = math.abs(x + 0.5 - px), math.abs(y + 0.5 - py)
					local distance = math.sqrt(dx * dx + dy * dy)
					local a = 1 - smooth(core * 0.5, core * 1.5, distance)
					if star.sparkle then
						-- four soft points
						local long = core * 5
						local ray = math.max(0, 1 - (dx + dy) / long) * math.max(0, 1 - math.min(dx, dy) / (core * 0.55))
						a = math.max(a, ray * ray)
					end
					a *= star.bright
					if a > 0.01 then
						local at = (y * size + x) * 4
						local r, g, b = buffer.readu8(pixels, at), buffer.readu8(pixels, at + 1), buffer.readu8(pixels, at + 2)
						buffer.writeu8(pixels, at, r + (color.R * 255 - r) * a)
						buffer.writeu8(pixels, at + 1, g + (color.G * 255 - g) * a)
						buffer.writeu8(pixels, at + 2, b + (color.B * 255 - b) * a)
					end
				end
			end
		end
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

-- Returns a Sky with all six faces, or nil if an image was refused. Yields for a few seconds.
function SkyPainter.paint(recipe: Paints.Sky, size: number): Sky?
	local sky = Instance.new("Sky")
	local stars = makeStars(recipe)
	for _, face in FACES do
		-- Nobody looks straight down past the ground disc: one small flat colour is enough.
		local faceSize = if face == "Down" then 8 else size
		local pixels = paintFace(recipe, face, faceSize)
		if face ~= "Down" then
			drawStars(recipe, face, faceSize, pixels, stars)
		end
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
