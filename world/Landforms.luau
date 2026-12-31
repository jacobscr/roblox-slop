--!strict
-- Landforms that a height map cannot hold: layered cliffs with overhangs, rock arches, stacks and floating islands.
-- They are part of the smooth terrain (walkable, cheap, no parts). Heights and places are local studs, y = the surface
-- the player stands on. Landforms.solids(list, seed) goes into TerrainSpec.solids, see Kit.terrain.

local Landforms = {}

-- Table mountain out of soft layers, like a cake: every layer steps back and bulges a little. `step` 0 = sheer.
export type Mesa = {
	kind: "mesa",
	x: number, z: number, rx: number, rz: number, -- size at the top
	foot: number, top: number,
	layer: number, -- height of one layer, 10 or more, thinner ones blur
	step: number, -- how much wider each lower layer is
	lobes: number?, -- 0..1, how ragged the outline is, default 0.35
	turf: string?, -- slot of everything flat, default "ground"
}
-- Rock arch from ground to ground, thinner in the middle and flat enough on top to walk over.
export type Arch = { kind: "arch", from: Vector3, to: Vector3, rise: number, thick: number, turf: string? }
-- Free standing pillar with a waist and a turf hat.
export type Stack = { kind: "stack", x: number, z: number, foot: number, top: number, radius: number, waist: number?, leanX: number?, leanZ: number?, turf: string? }
-- Floating island: flat top, ragged cone below.
export type Island = { kind: "island", x: number, z: number, top: number, rx: number, rz: number, depth: number, turf: string? }
export type Solid = Mesa | Arch | Stack | Island

-- Distance to the surface at one height, negative inside, and the slot name of the turf.
type Probe = (y: number) -> number
type Top = (y: number) -> number -- studs down from the next flat top
export type Column = (y: number) -> (number, string)

local BULGE = 2.6 -- how far the middle of a layer comes out
-- icing: turf hangs over every edge by about that much. band: studs per colour stripe on bare rock.
export type Style = { icing: number?, band: number? }
local BAND = 9
local TURF_DEPTH = 6
local ICING = 5.5
local TURF_UP = 0.72 -- share of the surface normal that points up; steeper is bare rock

local function noise(x: number, y: number, z: number): number
	return math.clamp(math.noise(x, y, z), -1, 1)
end

-- The larger of two distances without a sharp edge between them.
local function softMax(a: number, b: number, soft: number): number
	local h = math.max(soft - math.abs(a - b), 0) / soft
	return math.max(a, b) + h * h * soft / 4
end

local function mesaProbe(solid: Mesa, x: number, z: number, seed: number): (Probe?, Top?)
	local layers = math.max(math.round((solid.top - solid.foot) / solid.layer), 1)
	local reach = layers * solid.step + 12
	local dx, dz = x - solid.x, z - solid.z
	if math.abs(dx) > solid.rx * 1.5 + reach or math.abs(dz) > solid.rz * 1.5 + reach then
		return nil
	end
	local far = math.sqrt((dx / solid.rx) ^ 2 + (dz / solid.rz) ^ 2)
	local small = math.min(solid.rx, solid.rz)
	local length = math.max(math.sqrt(dx * dx + dz * dz), 0.01)
	local ux, uz = dx / length, dz / length
	local ragged = solid.lobes or 0.35
	local lobe = (noise(ux * 1.6 + solid.x, uz * 1.6, seed) + 0.5 * noise(ux * 4 + solid.z, uz * 4, seed + 7)) * ragged
	local side = (far - 1 - lobe) * small
	local tall = (solid.top - solid.foot) / layers
	return function(y: number): number
		local at = math.clamp((y - solid.foot) / tall, 0, layers - 0.001)
		local index = math.floor(at)
		local within = at - index
		-- Every layer has its own small shift, so that the ledges do not run around like stairs.
		local shift = noise(ux * 2 + index * 5.3, uz * 2, seed + 3) * solid.step * 0.9
		local out = (layers - 1 - index) * solid.step + shift + math.sin(within * math.pi) * BULGE
		local rough = noise(x / 13, y / 11, z / 13 + seed) * 1.6
		return softMax(side - out + rough, y - solid.top, 5)
	end, function(y: number): number
		return tall - (y - solid.foot) % tall
	end
end

local function archProbe(solid: Arch, x: number, z: number, seed: number): (Probe?, Top?)
	local from, to = solid.from, solid.to
	local dx, dz = to.X - from.X, to.Z - from.Z
	local span = math.sqrt(dx * dx + dz * dz)
	local t = ((x - from.X) * dx + (z - from.Z) * dz) / (span * span)
	local across = math.abs((x - from.X) * dz - (z - from.Z) * dx) / span
	if t < -0.35 or t > 1.35 or across > solid.thick * 3 then
		return nil
	end
	-- Nearest of many short pieces of the bow: near the feet it runs almost upright, where a height per column fails.
	local along = t * span
	local steps = 24
	return function(y: number): number
		local best = math.huge
		for index = 0, steps do
			local s = index / steps
			local bow = math.sin(s * math.pi) ^ 0.8
			local high = from.Y + (to.Y - from.Y) * s + solid.rise * bow
			local radius = solid.thick * (1.25 - 0.55 * bow) -- thick feet
			local a, b = along - s * span, y - (high - radius * 0.8)
			best = math.min(best, math.sqrt(a * a + across * across + (b * 1.25) ^ 2) - radius)
		end
		return best + noise(x / 12, y / 12, z / 12 + seed) * 1.8
	end
end

local function stackProbe(solid: Stack, x: number, z: number, seed: number): (Probe?, Top?)
	local reach = solid.radius * 1.8 + math.max(math.abs(solid.leanX or 0), math.abs(solid.leanZ or 0)) + 6
	if math.abs(x - solid.x) > reach or math.abs(z - solid.z) > reach then
		return nil
	end
	local waist = solid.waist or 0.55
	local tall = solid.top - solid.foot
	return function(y: number): number
		local t = math.clamp((y - solid.foot) / tall, 0, 1)
		local dx, dz = x - solid.x - (solid.leanX or 0) * t, z - solid.z - (solid.leanZ or 0) * t
		-- wide foot, narrow at two thirds, wide hat
		local shape = if t < 0.62 then 1.15 + (waist - 1.15) * math.sin(t / 0.62 * math.pi / 2) else waist + (1 - waist) * math.sin((t - 0.62) / 0.38 * math.pi / 2)
		local ring = math.abs(((y + noise(solid.x, solid.z, 1) * 9) / 11) % 1 - 0.5) * 3 -- soft grooves
		local side = math.sqrt(dx * dx + dz * dz) - solid.radius * shape + ring
		return softMax(side + noise(x / 10, y / 9, z / 10 + seed) * 2, y - solid.top, 4)
	end, function(y: number): number
		return solid.top - y
	end
end

local function islandProbe(solid: Island, x: number, z: number, seed: number): (Probe?, Top?)
	local dx, dz = x - solid.x, z - solid.z
	if math.abs(dx) > solid.rx * 1.4 + 6 or math.abs(dz) > solid.rz * 1.4 + 6 then
		return nil
	end
	local length = math.max(math.sqrt(dx * dx + dz * dz), 0.01)
	local lobe = noise(dx / length * 1.5 + solid.x, dz / length * 1.5, seed) * 0.3
	local far = math.sqrt((dx / solid.rx) ^ 2 + (dz / solid.rz) ^ 2) / (1 + lobe)
	local small = math.min(solid.rx, solid.rz)
	-- The underside hangs in several tips of different length.
	local tips = math.max(noise(x / 11 + seed, z / 11, solid.top), -0.2) * solid.depth * 0.55
	local hill = noise(x / 17, z / 17, seed + solid.x) * 2
	local bottom = solid.top - 5 - (solid.depth * math.max(1 - far, 0) ^ 0.75) - tips * math.max(1 - far, 0)
	return function(y: number): number
		return softMax(softMax((far - 1) * small, y - solid.top - hill * math.max(1 - far * 1.3, 0), 5), (bottom - y) * 0.7, 6)
	end, function(y: number): number
		return solid.top - y
	end
end

local function probe(solid: Solid, x: number, z: number, seed: number): (Probe?, Top?)
	if solid.kind == "mesa" then
		return mesaProbe(solid, x, z, seed)
	elseif solid.kind == "arch" then
		return archProbe(solid, x, z, seed)
	elseif solid.kind == "stack" then
		return stackProbe(solid, x, z, seed)
	end
	return islandProbe(solid :: Island, x, z, seed)
end

-- For TerrainSpec.solids: nil where nothing stands, so that empty columns cost nothing.
-- Rock alternates between the slots "slope" and "band" in soft stripes.
function Landforms.solids(list: { Solid }, seed: number, style: Style?): (x: number, z: number) -> Column?
	local hang, stripe = style and style.icing or ICING, style and style.band or BAND
	return function(x: number, z: number): Column?
		local probes: { { at: Probe, turf: string, top: Top? } } = {}
		for index, solid in list do
			local at, top = probe(solid, x, z, seed + index * 1.37)
			if at then
				table.insert(probes, { at = at, turf = solid.turf or "ground", top = top })
			end
		end
		if #probes == 0 then
			return nil
		end
		local wave = noise(x / 40, z / 40, seed) * 5
		local icing = hang + noise(x / 9, z / 9, seed + 20) * hang * 0.7
		return function(y: number): (number, string)
			local nearest, turf, above, below = math.huge, "ground", math.huge, math.huge
			local down = math.huge
			for _, one in probes do
				local distance = one.at(y)
				if distance < nearest then
					nearest, turf = distance, one.turf
					down = if one.top then one.top(y) else math.huge
				end
				above = math.min(above, one.at(y + 3))
				below = math.min(below, one.at(y - 3))
			end
			if nearest > -TURF_DEPTH and down < icing then
				return nearest, turf
			elseif nearest > -TURF_DEPTH and above > -3 and (above - below) / 6 > TURF_UP then
				return nearest, turf
			end
			return nearest, if math.floor((y + wave) / stripe) % 2 == 0 then "slope" else "band"
		end
	end
end

return table.freeze(Landforms)
