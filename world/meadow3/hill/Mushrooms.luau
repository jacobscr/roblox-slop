--!strict
-- Mushroom Hill: the mushroom families. One table of proportions, one drawing function per species.
--
-- All numbers are shares of the full height h (top of the cap above the ground):
--   species     cap radius  cap height  edge at  stem width   heights S / M / L   reads as
--   classic     0.46        0.40        0.60     0.36         3 / 6 / 11          fly agaric, plump
--   bell        0.27        0.60        0.40     0.20         4 / 8 / 15          nightcap with a bent tip
--   table       0.85        0.30        0.70     0.66         2 / 3 / 4.5         stool, flat top
--   puffball    0.52        (ball)      0        0.40         2 / 4 / 7           ball with a puckered mouth
--   cluster     (five small ones)                              2 / 3.5 / 6         family photo
--   lantern     0.24        0.26        0.70     0.12         4 / 7 / 12          bent stalk, glowing bulb
--   umbrella    0.62        0.27        0.73     0.22         25 / 32 / 40        roof with ribs, walkable
--   stair       (three flat ones, 1/3, 2/3 and 3/3)            6 / 7.5 / 9         three steps
--   inkcap      0.30        0.50        0.42     0.17         4 / 8 / 14          dripping edge
--   trumpet     0.46        0.42        0.58     0.30         3 / 5 / 9           open funnel
--   veil        0.24        0.26        0.74     0.17         5 / 9 / 15          small hat, long glass skirt
--   streetLamp  0.30        0.24        0.74     0.14         8 / 10 / 12         lamp for paths
--   fencePost   0.34        0.34        0.66     0.42         2.4 / 3 / 3.6       post for fences
--
-- Example classic, h 6: edge at 3.6, cap 2.4 high, so the top is at 6.0. The stem is an egg 6 * 0.36 = 2.2 wide that
-- ends inside the cap. Cap radius 2.8: the hat is 5.5 wide on a 6 high mushroom, chunky on purpose.

local World = script.Parent.Parent.Parent
local Kit = require(World.Kit)
local Shapes = require(script.Parent.Shapes)

local v3 = Vector3.new
local mix = Kit.mix
local P = Shapes.PALETTE

type Tones = Shapes.Tones

export type Options = {
	species: string,
	size: ("S" | "M" | "L")?, -- default M
	height: number?, -- instead of size
	tone: string?, -- name in Shapes.TONES
	variant: number?, -- 1..7, instead of tone; default from the seed
	seed: (number | Random)?,
	far: boolean?, -- 2 or 3 parts for the distance
	solid: boolean?, -- default: from 5 studs up; a table, stair or umbrella always is
	light: boolean?, -- PointLight in lamps and lanterns, default false (few lights per place)
	lean: number?, -- degrees, default a little
}
type Row = { cap: number, dome: number, edge: number, stem: number, sizes: { S: number, M: number, L: number }, tones: { string }, solid: boolean? }

local Mushrooms = {}

local ROWS: { [string]: Row } = {
	classic = { cap = 0.46, dome = 0.40, edge = 0.60, stem = 0.36, sizes = { S = 3, M = 6, L = 11 }, tones = { "raspberry", "lilac", "coral", "pink" } },
	bell = { cap = 0.27, dome = 0.60, edge = 0.40, stem = 0.20, sizes = { S = 4, M = 8, L = 15 }, tones = { "lilac", "violet", "pink", "teal" } },
	table = { cap = 0.85, dome = 0.30, edge = 0.70, stem = 0.66, sizes = { S = 2, M = 3, L = 4.5 }, tones = { "coral", "sand", "raspberry", "teal" }, solid = true },
	puffball = { cap = 0.52, dome = 0.50, edge = 0.50, stem = 0.40, sizes = { S = 2, M = 4, L = 7 }, tones = { "sand", "pink", "lilac" } },
	cluster = { cap = 0.30, dome = 0.30, edge = 0.65, stem = 0.17, sizes = { S = 2, M = 3.5, L = 6 }, tones = { "pink", "coral", "lilac", "raspberry", "teal" } },
	lantern = { cap = 0.24, dome = 0.26, edge = 0.70, stem = 0.12, sizes = { S = 4, M = 7, L = 12 }, tones = { "violet", "teal", "raspberry" } },
	umbrella = { cap = 0.62, dome = 0.27, edge = 0.73, stem = 0.22, sizes = { S = 25, M = 32, L = 40 }, tones = { "raspberry", "lilac", "coral", "violet", "pink" }, solid = true },
	stair = { cap = 0.40, dome = 0.10, edge = 0.90, stem = 0.26, sizes = { S = 6, M = 7.5, L = 9 }, tones = { "coral", "pink", "lilac" }, solid = true },
	inkcap = { cap = 0.30, dome = 0.50, edge = 0.42, stem = 0.17, sizes = { S = 4, M = 8, L = 14 }, tones = { "violet", "lilac", "raspberry" } },
	trumpet = { cap = 0.46, dome = 0.42, edge = 0.58, stem = 0.30, sizes = { S = 3, M = 5, L = 9 }, tones = { "sand", "coral", "pink", "teal" } },
	veil = { cap = 0.24, dome = 0.26, edge = 0.74, stem = 0.17, sizes = { S = 5, M = 9, L = 15 }, tones = { "raspberry", "violet", "coral" } },
	streetLamp = { cap = 0.30, dome = 0.24, edge = 0.74, stem = 0.14, sizes = { S = 8, M = 10, L = 12 }, tones = { "raspberry", "lilac", "teal" } },
	fencePost = { cap = 0.34, dome = 0.34, edge = 0.66, stem = 0.42, sizes = { S = 2.4, M = 3, L = 3.6 }, tones = { "raspberry", "pink", "lilac" } },
}
Mushrooms.SPECIES = { "classic", "bell", "table", "puffball", "cluster", "lantern", "umbrella", "stair", "inkcap", "trumpet", "veil", "streetLamp", "fencePost" }

type Draft = { model: Model, at: CFrame, h: number, row: Row, tones: Tones, rng: Random, solid: boolean, light: boolean }
local draw: { [string]: (Draft) -> BasePart } = {}

local function capOf(d: Draft, spots: number, at: CFrame?, solid: boolean?): BasePart
	return Shapes.cap(d.model, (at or d.at) * CFrame.new(0, d.row.edge * d.h, 0), {
		radius = d.row.cap * d.h,
		height = d.row.dome * d.h,
		tones = d.tones,
		spots = spots,
		rng = d.rng,
		solid = solid,
	})
end

local function stemOf(d: Draft, up: number?): BasePart
	return Shapes.stem(d.model, d.at, (up or d.row.edge + 0.06) * d.h, d.row.stem * d.h, d.tones.stem, d.solid)
end

function draw.classic(d: Draft): BasePart -- 8 (9 when solid)
	local stem = stemOf(d)
	capOf(d, 4)
	return stem
end

function draw.bell(d: Draft): BasePart -- 9 (10)
	local stem = stemOf(d)
	capOf(d, 4)
	-- The tip hangs over like the end of a nightcap.
	local tip = d.at * CFrame.Angles(0, d.rng:NextNumber(0, 6), 0) * CFrame.new(0, 0.99 * d.h, 0) * CFrame.Angles(math.rad(52), 0, 0)
	Kit.part(d.model, "Tip", "Egg", v3(0.13, 0.27, 0.13) * d.h, tip * CFrame.new(0, 0.05 * d.h, 0), d.tones.lip)
	return stem
end

function draw.table(d: Draft): BasePart -- 9: a dome this flat is walkable, the seat disc on top is really flat
	local h, radius = d.h, d.row.cap * d.h
	local stem = Shapes.stem(d.model, d.at, 0.8 * h, d.row.stem * h, d.tones.stem)
	Shapes.cap(d.model, d.at * CFrame.new(0, d.row.edge * h, 0), { radius = radius, height = 0.27 * h, tones = d.tones, spots = 0, solid = true })
	Kit.part(d.model, "Seat", "Upright", v3(radius * 1.24, 0.5, radius * 1.24), d.at * CFrame.new(0, h - 0.25, 0), d.tones.spot, Shapes.SOLID)
	for index = 1, 4 do
		local radii = v3(radius, 0.27 * h, radius)
		Shapes.spot(d.model, `Spot_0{index}`, d.at * CFrame.new(0, d.row.edge * h, 0), radii, index * 90 + 25, 0.86, radius * 0.26, d.tones.spot)
	end
	return stem
end

function draw.puffball(d: Draft): BasePart -- 8 (9), plus the marker
	local h = d.h
	local size = v3(1.16, 0.9, 1.16) * h
	local center = d.at * CFrame.new(0, 0.5 * h, 0)
	local body = Kit.part(d.model, "Body", "Egg", size, center, d.tones.cap)
	Kit.part(d.model, "Foot", "Egg", v3(0.6, 0.36, 0.6) * h, d.at * CFrame.new(0, 0.05 * h, 0), d.tones.stem)
	-- The mouth: a soft collar with a dark hole, that is where the spores come out.
	Kit.part(d.model, "Collar", "Egg", v3(0.46, 0.14, 0.46) * h, d.at * CFrame.new(0, 0.92 * h, 0), d.tones.lip)
	Kit.part(d.model, "Mouth", "Egg", v3(0.27 * h, math.max(0.07 * h, 0.2), 0.27 * h), d.at * CFrame.new(0, 0.975 * h, 0), mix(d.tones.cap, Kit.INK, 0.55))
	for index = 1, 4 do
		Shapes.spot(d.model, `Spot_0{index}`, center, size / 2, index * 90 + 10, 0.78 + 0.14 * (index % 2), (0.13 + 0.05 * (index % 3)) * h, d.tones.spot)
	end
	if d.solid then
		Shapes.wall(d.model, "BodyPost", "Upright", v3(0.8, 0.9, 0.8) * h, center)
	end
	Shapes.marker(d.model, "PuffPoint", d.at * CFrame.new(0, 1.1 * h, 0), Vector3.one * 0.5)
	d.model:SetAttribute("Puff", true)
	return body
end

-- Five of a family: the tall one behind, the smallest in front. Lean away from each other.
local FAMILY = {
	{ x = 0.02, z = 0.10, h = 1.0, lean = 3 },
	{ x = -0.34, z = 0.02, h = 0.74, lean = 13 },
	{ x = 0.33, z = -0.04, h = 0.62, lean = -13 },
	{ x = -0.12, z = -0.30, h = 0.44, lean = 7 },
	{ x = 0.20, z = -0.40, h = 0.32, lean = -9 },
}
function draw.cluster(d: Draft): BasePart -- 10
	local first: BasePart? = nil
	for index, item in FAMILY do
		local h = item.h * d.h
		local foot = d.at * CFrame.new(item.x * d.h, 0, item.z * d.h) * CFrame.Angles(0, 0, math.rad(item.lean))
		local stem = Kit.part(d.model, `Stem_0{index}`, "Egg", v3(math.max(0.24 * h, 0.22), h * 1.1, math.max(0.24 * h, 0.22)), foot * CFrame.new(0, 0.3 * h, 0), d.tones.stem)
		local cap = v3(0.32 * h, 0.36 * h, 0.32 * h)
		Shapes.dome(d.model, `Cap_0{index}`, cap, foot * CFrame.new(0, 0.64 * h, 0), if index % 2 == 0 then d.tones.lip else d.tones.cap)
		first = first or stem
	end
	return first :: BasePart
end

-- Bent stalk: three rounded pieces, the bulb hangs in front of the foot.
function draw.lantern(d: Draft): BasePart -- 9
	local h = d.h
	local thick = d.row.stem * h
	local points = { v3(0, -0.04, 0), v3(0, 0.45, 0.07), v3(0, 0.80, 0), v3(0, 0.93, -0.17) }
	local line = {}
	for _, point in points do
		table.insert(line, d.at * (point * h))
	end
	local stalk = Shapes.tube(d.model, "Stalk", line, thick, d.tones.stem)
	Kit.part(d.model, "Foot", "Egg", v3(0.3, 0.16, 0.3) * h, d.at, d.tones.stem)
	local hang = d.at * CFrame.new(0, 0.70 * h, -0.27 * h)
	local radius = d.row.cap * h
	Shapes.dome(d.model, "Cap", v3(radius, 0.26 * h, radius), hang, d.tones.cap)
	Kit.part(d.model, "Lip", "Egg", v3(radius * 2, 0.09 * h, radius * 2), hang, d.tones.lip)
	local bulb = Kit.part(d.model, "Bulb", "Egg", v3(radius * 1.3, 0.26 * h, radius * 1.3), hang * CFrame.new(0, -0.05 * h, 0), Shapes.GLOW, Shapes.NEON)
	Shapes.spot(d.model, "Spot_01", hang, v3(radius, 0.26 * h, radius), 40, 0.5, radius * 0.6, d.tones.spot)
	Shapes.spot(d.model, "Spot_02", hang, v3(radius, 0.26 * h, radius), 200, 0.6, radius * 0.45, d.tones.spot)
	if d.light then
		Kit.light(bulb, "Light", 14, 0.8, Shapes.GLOW)
	end
	Shapes.moves(d.model, "Sway", 3, 3.4)
	return stalk[1]
end

-- 32 high: hat 40 wide, edge at 23. From below you see ribs that run to the stem, a ruff and two rows of colour.
function draw.umbrella(d: Draft): BasePart -- 32
	local h = d.h
	local radius, edge = d.row.cap * h, d.row.edge * h
	local stem = Shapes.stem(d.model, d.at, edge + 0.04 * h, d.row.stem * 1.25 * h, d.tones.stem, true)
	Kit.part(d.model, "Foot", "Egg", v3(0.42, 0.16, 0.42) * h, d.at, mix(d.tones.stem, d.tones.cap, 0.12))
	local rim = d.at * CFrame.new(0, edge, 0)
	Shapes.cap(d.model, rim, { radius = radius, height = d.row.dome * h, tones = d.tones, spots = 11, rng = d.rng, solid = true, gills = false })
	local plate = Kit.part(d.model, "Gills", "Upright", v3(radius * 1.72, 0.4, radius * 1.72), rim * CFrame.new(0, -0.052 * h, 0), d.tones.gills)
	Kit.glowsAtNight(plate, mix(P.lilac, P.pink, 0.4))
	-- Ribs: wedges turned upside down, high at the stem, nothing at the edge.
	for index = 1, 12 do
		local long = radius * 0.72
		local frame = Shapes.around(rim, index * 30, radius * 0.84 - long / 2, -0.052 * h - 0.2 - 0.035 * h)
		local rib = Kit.part(d.model, string.format("Rib_%02d", index), "Wedge", v3(0.018 * h, 0.07 * h, long), frame * CFrame.Angles(0, 0, math.pi), mix(d.tones.gills, d.tones.cap, 0.22))
		rib.CastShadow = false
	end
	-- The ruff hangs from the stem like a collar.
	Shapes.dome(d.model, "Ruff", v3(0.17, 0.09, 0.17) * h, d.at * CFrame.new(0, 0.50 * h, 0), d.tones.gills)
	Kit.part(d.model, "RuffEdge", "Egg", v3(0.345, 0.035, 0.345) * h, d.at * CFrame.new(0, 0.50 * h, 0), d.tones.lip)
	Shapes.marker(d.model, "CapTop", d.at * CFrame.new(0, h, 0))
	return stem
end

-- Three flat hats that climb to the back (+Z). Each step is a third of h, at most 3 studs, so everybody can jump it.
function draw.stair(d: Draft): BasePart -- 9
	local h, radius = d.h, d.row.cap * d.h * 0.82
	local first: BasePart? = nil
	for index = 1, 3 do
		local top = h * index / 3
		local foot = d.at * CFrame.new((index % 2 - 0.5) * radius * 0.5, 0, (index - 2) * radius * 1.35)
		local color = if index == 2 then d.tones.lip else d.tones.cap
		local stem = Shapes.stem(d.model, foot, top - 0.4, radius * 0.95, d.tones.stem, false, `Stem_0{index}`)
		Kit.part(d.model, `Cap_0{index}`, "Upright", v3(radius * 1.84, 0.7, radius * 1.84), foot * CFrame.new(0, top - 0.35, 0), color, Shapes.SOLID)
		Kit.part(d.model, `Lip_0{index}`, "Egg", v3(radius * 2.1, 1.3, radius * 2.1), foot * CFrame.new(0, top - 0.62, 0), mix(color, P.white, 0.3))
		first = first or stem
	end
	return first :: BasePart
end

function draw.inkcap(d: Draft): BasePart -- 9 (10): high thimble whose edge melts
	local h, radius, edge = d.h, d.row.cap * d.h, d.row.edge * d.h
	local stem = stemOf(d)
	Shapes.cap(d.model, d.at * CFrame.new(0, edge, 0), { radius = radius, height = 0.58 * h, tones = d.tones, spots = 0 })
	for index = 1, 4 do
		local long = (0.13 + 0.07 * (index * 2 % 3)) * h
		local drop = Shapes.around(d.at, index * 90 + 15, radius * 0.86, edge - long * 0.28)
		Kit.part(d.model, `Drip_0{index}`, "Egg", v3(0.13 * h, long, 0.13 * h), drop, d.tones.cap)
	end
	Kit.part(d.model, "Crown", "Egg", v3(0.3, 0.2, 0.3) * h, d.at * CFrame.new(0, 0.93 * h, 0), d.tones.spot)
	return stem
end

function draw.trumpet(d: Draft): BasePart -- 8 (9): a funnel, the only one that is open at the top
	local h, radius = d.h, d.row.cap * d.h
	local stem = Shapes.stem(d.model, d.at, 0.68 * h, d.row.stem * h, d.tones.stem, d.solid)
	local top = d.at * CFrame.new(0, 0.92 * h, 0)
	Shapes.dome(d.model, "Funnel", v3(radius * 0.94, 0.5 * h, radius * 0.94), top * CFrame.Angles(math.pi, 0, 0), d.tones.cap)
	Kit.part(d.model, "Rim", "Egg", v3(radius * 2, 0.16 * h, radius * 2), top, d.tones.lip)
	Kit.part(d.model, "Throat", "Egg", v3(radius * 1.5, 0.07 * h, radius * 1.5), top * CFrame.new(0, 0.062 * h, 0), mix(d.tones.cap, Kit.INK, 0.35))
	local pearl = Kit.part(d.model, "Pearl", "Egg", v3(0.26, 0.2, 0.26) * h, top * CFrame.new(0, 0.1 * h, 0), Shapes.GLOW, Shapes.NEON)
	pearl.CastShadow = false
	for index = 1, 3 do
		local curl = Shapes.around(top, index * 120 + 20, radius * 0.88, 0.03 * h) * CFrame.Angles(math.rad(-14), 0, 0)
		Kit.part(d.model, `Curl_0{index}`, "Egg", v3(0.52, 0.17, 0.24) * h, curl, d.tones.lip)
	end
	return stem
end

function draw.veil(d: Draft): BasePart -- 9 (10): a lady with a long glass skirt
	local h, radius = d.h, d.row.cap * d.h
	local stem = stemOf(d)
	Kit.part(d.model, "Heart", "Egg", v3(0.2, 0.24, 0.2) * h, d.at * CFrame.new(0, 0.45 * h, 0), Shapes.GLOW, Shapes.NEON)
	local waist = d.at * CFrame.new(0, 0.2 * h, 0)
	Shapes.dome(d.model, "Veil", v3(0.27, 0.56, 0.27) * h, waist, mix(d.tones.cap, P.white, 0.6), { material = Enum.Material.Glass, transparency = 0.45 })
	Shapes.hoop(d.model, "Hem", 10, 8.6, 1, waist, d.tones.lip)
	for _, part in d.model:GetChildren() do
		-- One ring shape for all sizes: drawn 10 wide, brought to the width of the veil here.
		if part.Name == "Hem" and part:IsA("PartOperation") then
			part.Size *= 0.056 * h
		end
	end
	capOf(d, 2)
	return stem
end

-- The way at your feet stays bright, the hat keeps the light out of your eyes.
function draw.streetLamp(d: Draft): BasePart -- 9 (10)
	local h, radius = d.h, d.row.cap * d.h
	local edge = d.at * CFrame.new(0, d.row.edge * h, 0)
	local post = Kit.part(d.model, "Post", "Upright", v3(0.085, 0.8, 0.085) * h, d.at * CFrame.new(0, 0.38 * h, 0), d.tones.stem, Shapes.SOLID)
	Kit.part(d.model, "Foot", "Egg", v3(0.26, 0.2, 0.26) * h, d.at * CFrame.new(0, 0.02 * h, 0), d.tones.stem)
	Kit.part(d.model, "Collar", "Egg", v3(0.2, 0.07, 0.2) * h, d.at * CFrame.new(0, 0.54 * h, 0), d.tones.lip)
	local bulb = Kit.part(d.model, "Bulb", "Egg", v3(0.27, 0.26, 0.27) * h, edge * CFrame.new(0, -0.06 * h, 0), Shapes.BUTTER, Shapes.NEON)
	Shapes.cap(d.model, edge, { radius = radius, height = d.row.dome * h, tones = d.tones, spots = 3, rng = d.rng, gills = false })
	if d.light then
		Kit.light(bulb, "Light", 18, 0.9, Shapes.BUTTER)
	end
	return post
end

function draw.fencePost(d: Draft): BasePart -- 5
	local h, radius = d.h, d.row.cap * d.h
	local post = Kit.part(d.model, "Post", "Upright", v3(0.3, 0.9, 0.3) * h, d.at * CFrame.new(0, 0.3 * h, 0), d.tones.stem, Shapes.SOLID)
	Shapes.cap(d.model, d.at * CFrame.new(0, d.row.edge * h, 0), { radius = radius, height = d.row.dome * h, tones = d.tones, spots = 2, rng = d.rng, gills = false })
	return post
end

-- For the distance: the silhouette and one spot. Same height and width as the near version.
local function drawFar(d: Draft): BasePart
	local h, row = d.h, d.row
	local top = if row.edge + row.dome > 1.01 then 1 else row.edge + row.dome
	local stem = Kit.part(d.model, "Stem", "Egg", v3(row.stem * h, row.edge * h * 1.8, row.stem * h), d.at * CFrame.new(0, row.edge * h * 0.18, 0), d.tones.stem)
	Shapes.dome(d.model, "Cap", v3(row.cap * h, (top - row.edge) * h, row.cap * h), d.at * CFrame.new(0, row.edge * h, 0), d.tones.cap)
	if row.dome > 0.2 then
		local radii = v3(row.cap, top - row.edge, row.cap) * h
		Shapes.spot(d.model, "Spot_01", d.at * CFrame.new(0, row.edge * h, 0), radii, d.rng:NextNumber(0, 360), 0.45, row.cap * 0.75 * h, d.tones.spot)
	end
	return stem
end

function Mushrooms.build(parent: Instance, at: CFrame, options: Options): Model
	local row = ROWS[options.species]
	assert(row, `unknown mushroom species {options.species}`)
	local rng = Shapes.rng(options.seed)
	local h = options.height or row.sizes[options.size or "M"]
	local tone = options.tone or row.tones[((options.variant or rng:NextInteger(1, #row.tones)) - 1) % #row.tones + 1]
	local model = Kit.model(parent, "Mushroom_" .. options.species)
	-- Walkable ones stand straight, the others lean a little so that groups do not look stamped.
	local lean = options.lean or (if row.solid then 0 else 4)
	local tilt = CFrame.Angles(math.rad(rng:NextNumber(-1, 1) * lean), 0, math.rad(rng:NextNumber(-1, 1) * lean))
	local solid = if options.solid == nil then row.solid == true or h >= 5 else options.solid == true
	local draft: Draft = { model = model, at = at * tilt, h = h, row = row, tones = Shapes.tones(tone), rng = rng, solid = solid, light = options.light == true }
	local primary = if options.far then drawFar(draft) else draw[options.species](draft)
	model:SetAttribute("Species", options.species)
	return Shapes.finish(model, primary, at)
end

-- Low fence: posts every `gap` studs along world points (on the ground), one soft rope between neighbours.
function Mushrooms.fence(parent: Instance, points: { Vector3 }, options: { height: number?, tone: string?, seed: (number | Random)? }?): Model
	local chosen: { height: number?, tone: string?, seed: (number | Random)? } = options or {}
	local rng = Shapes.rng(chosen.seed)
	local h = chosen.height or 3
	local model = Kit.model(parent, "MushroomFence")
	local first: BasePart? = nil
	for index, point in points do
		local post = Mushrooms.build(model, CFrame.new(point), { species = "fencePost", height = h * rng:NextNumber(0.92, 1.1), tone = chosen.tone, seed = rng })
		first = first or post.PrimaryPart
		local after = points[index + 1]
		if after then
			local lift = Vector3.yAxis * h * 0.5
			local low = (point + after) / 2 + lift - Vector3.yAxis * h * 0.16 -- the rope sags
			for _, rope in Shapes.tube(model, string.format("Rope_%02d", index), { point + lift, low, after + lift }, 0.28, P.sandEdge) do
				rope.CastShadow = false
			end
		end
	end
	return Shapes.finish(model, first :: BasePart, CFrame.new(points[1]))
end

return table.freeze(Mushrooms)
