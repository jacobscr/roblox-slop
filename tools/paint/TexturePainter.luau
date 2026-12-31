--!strict
--!native
--!optimize 2
-- Paints the seamless ground textures of Config/Paints: soft cartoon lawn, path and layered cliff.

local Paints = require(script.Parent.Paints)

local TexturePainter = {}

local function hash(x: number, y: number, seed: number): number
	local h = bit32.bxor(x * 374761393 + y * 668265263 + seed * 144665, 0x5bd1e995) % 4294967296
	h = bit32.bxor(h, bit32.rshift(h, 13))
	h = (h % 65536) * 40503 % 65536
	return h / 65536
end

-- Value noise on a lattice that repeats after `cells`, so the tile has no edge. u, v in 0..1; result 0..1.
local function tiled(u: number, v: number, cells: number, seed: number): number
	local x, y = u * cells, v * cells
	local x0, y0 = math.floor(x), math.floor(y)
	local fx, fy = x - x0, y - y0
	fx = fx * fx * (3 - 2 * fx)
	fy = fy * fy * (3 - 2 * fy)
	local xa, xb = x0 % cells, (x0 + 1) % cells
	local ya, yb = y0 % cells, (y0 + 1) % cells
	local top = hash(xa, ya, seed) * (1 - fx) + hash(xb, ya, seed) * fx
	local bottom = hash(xa, yb, seed) * (1 - fx) + hash(xb, yb, seed) * fx
	return top * (1 - fy) + bottom * fy
end

local function smooth(low: number, high: number, value: number): number
	local t = math.clamp((value - low) / (high - low), 0, 1)
	return t * t * (3 - 2 * t)
end

type Mark = { x: number, y: number, size: number, turn: number, light: boolean }

local function scatter(rng: Random, count: number, small: number, large: number): { Mark }
	local marks: { Mark } = {}
	for _ = 1, count do
		table.insert(marks, {
			x = rng:NextNumber(),
			y = rng:NextNumber(),
			size = rng:NextNumber(small, large),
			turn = rng:NextNumber(-0.35, 0.35),
			light = rng:NextNumber() < 0.5,
		})
	end
	return marks
end

-- Returns RGBA pixels, size x size.
function TexturePainter.paint(texture: Paints.Texture, size: number): buffer
	local pixels = buffer.create(size * size * 4)
	local light, base, dark = texture.light, texture.base, texture.dark
	local seed = texture.seed

	local function blend(at: number, color: Color3, a: number)
		local r, g, b = buffer.readu8(pixels, at), buffer.readu8(pixels, at + 1), buffer.readu8(pixels, at + 2)
		buffer.writeu8(pixels, at, r + (color.R * 255 - r) * a)
		buffer.writeu8(pixels, at + 1, g + (color.G * 255 - g) * a)
		buffer.writeu8(pixels, at + 2, b + (color.B * 255 - b) * a)
	end

	-- 1. soft patches
	for row = 0, size - 1 do
		for column = 0, size - 1 do
			local u, v = column / size, row / size
			local value
			if texture.style == "cliff" then
				-- wavy layers, 3 per tile, each with a crisp lower edge
				local wave = (tiled(u, v, 4, seed) - 0.5) * 0.16 + (tiled(u, v, 12, seed + 1) - 0.5) * 0.03
				local layer = ((v + wave) * 3) % 1
				value = 0.5 + (smooth(0, 0.14, layer) - smooth(0.86, 1, layer)) * 0.42 - 0.2
				value += (tiled(u, v, 8, seed + 2) - 0.5) * 0.25
			elseif texture.style == "lawn" then
				-- the patches are bent, so nobody sees the square lattice
				local wu, wv = (tiled(u, v, 6, seed + 4) - 0.5) * 0.1, (tiled(u, v, 6, seed + 5) - 0.5) * 0.1
				value = tiled((u + wu) % 1, (v + wv) % 1, 5, seed) * 0.45
					+ tiled((u + wv) % 1, (v + wu) % 1, 8, seed + 1) * 0.35
					+ tiled(u, v, 24, seed + 2) * 0.2
				value = 0.5 + (smooth(0.42, 0.58, value) - 0.5) * 0.34
			else
				value = tiled(u, v, 4, seed) * 0.62 + tiled(u, v, 9, seed + 1) * 0.28 + tiled(u, v, 24, seed + 2) * 0.1
				value = 0.5 + (smooth(0.38, 0.62, value) - 0.5) * 0.26
			end
			local from, to, t = dark, base, value * 2
			if value > 0.5 then
				from, to, t = base, light, value * 2 - 1
			end
			t = math.clamp(t, 0, 1)
			local at = (row * size + column) * 4
			buffer.writeu8(pixels, at, (from.R + (to.R - from.R) * t) * 255)
			buffer.writeu8(pixels, at + 1, (from.G + (to.G - from.G) * t) * 255)
			buffer.writeu8(pixels, at + 2, (from.B + (to.B - from.B) * t) * 255)
			buffer.writeu8(pixels, at + 3, 255)
		end
		if row % 64 == 63 then
			task.wait()
		end
	end

	-- 2. hand-drawn looking marks, wrapped around the edges
	local rng = Random.new(seed)
	local function deeper(factor: number): Color3
		return Color3.new(dark.R * factor, dark.G * factor, dark.B * factor)
	end
	local function plot(px: number, py: number, dx: number, dy: number, color: Color3, a: number)
		if a > 0.01 then
			local x, y = math.floor(px + dx) % size, math.floor(py + dy) % size
			blend((y * size + x) * 4, color, a)
		end
	end
	if texture.style == "lawn" then
		local tuftDark = deeper(0.94)
		for index, mark in scatter(rng, 130, 0.016, 0.03) do
			local px, py, reach = mark.x * size, mark.y * size, mark.size * size
			local color = if mark.light then light else tuftDark
			local extent = math.ceil(reach) + 1
			for dy = -extent, extent do
				local t = (reach * 0.8 - dy) / (reach * 1.6) -- 0 bottom, 1 tip
				for dx = -extent, extent do
					local a = 0
					for blade = -1, 1 do
						local q = t / (if blade == 0 then 1 else 0.72)
						if q >= 0 and q <= 1 then
							local line = blade * reach * (0.1 + 0.55 * t) + mark.turn * reach * t
							local half = reach * 0.17 * math.sqrt(1 - q) * (0.55 + 0.45 * smooth(0, 0.35, q))
							a = math.max(a, 1 - smooth(half - 0.7, half + 0.7, math.abs(dx - line)))
						end
					end
					plot(px, py, dx, dy, color, a * 0.75 * smooth(0, 0.12, t))
				end
			end
			if index % 40 == 0 then
				task.wait()
			end
		end
	elseif texture.style == "path" then
		-- flat round pebbles: a darker foot, and the same disc moved up a little as its top
		local foot = deeper(0.84)
		for _, mark in scatter(rng, 70, 0, 1) do
			local px, py = mark.x * size, mark.y * size
			local reach = (0.009 + 0.026 * mark.size ^ 2) * size
			local extent = math.ceil(reach) + 1
			local function disc(dx: number, dy: number): number
				local ey = dy * 1.35
				return 1 - smooth(reach * 0.8 - 1, reach * 0.8 + 1, math.sqrt(dx * dx + ey * ey))
			end
			for dy = -extent, extent do
				for dx = -extent, extent do
					local a = disc(dx, dy)
					plot(px, py, dx, dy, foot, a * 0.8)
					plot(px, py, dx, dy, if mark.light then light else base, math.min(a, disc(dx, dy + 0.16 * reach)) * 0.9)
				end
			end
		end
	end
	return pixels
end

return TexturePainter
