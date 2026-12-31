--!strict
-- The two planets as globes in the Starsea. Toy planets: few, huge shapes that break the outline.
-- `at` is the middle of the globe, +Y the north pole, longitude 0 the front (-Z). Everything is anchored, nothing is solid:
-- the flight code lets ships slide around it. Attribute SurfaceRadius.
--
-- Drawn with a radius of 700 (Pompom) and 800 (Glimmer). `radius` makes any other size: the flight code in
-- Config/SpaceZones works with 420, so pass { radius = SpaceZones.globeRadius } there. Numbers below at the drawn size.
--
--              Pompom                                   Glimmer
--   Radius     700                                      800
--   CloudShell 785  (fades to 0 for the entry)          885
--   Air_01/02  820 / 860                                920 / 960
--   highest    bubble ring 930..1070                    aurora up to 1010
-- Shells are 35 studs or more apart. A Roblox ball is a mesh: on a radius of 700 its faces lie up to 4 studs under
-- the true sphere, so anything closer than 10 studs would cut through its neighbour as soon as one of them turns.
--
-- Markers: Site_<siteId>  on the surface, Y axis out of the planet. Put a beacon there (Beacons.build).

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

type Add = Forms.Add
export type Options = { seed: number?, radius: number? }

local V = Vector3.new
local WHITE = Kit.WHITE
local P, G = Forms.POMPOM, Forms.GLIMMER

local Globes = {}

type Site = { latitude: number, longitude: number }
-- The same directions as the gates in Config/SpaceZones (seen from the middle of the planet).
Globes.SITES = {
	pompom = {
		pompom_meadow = { latitude = 8, longitude = 115 },
		pompom_dunes = { latitude = 8, longitude = 174 },
	},
	glimmer = {
		glimmer_hollow = { latitude = 6, longitude = -69 },
		glimmer_lake = { latitude = 6, longitude = -6 },
	},
} :: { [string]: { [string]: Site } }
Globes.RADIUS = { pompom = 700, glimmer = 800 } :: { [string]: number }

-- Where a site lies: position on the surface, Y axis out of the planet.
function Globes.siteFrame(planet: string, at: CFrame, siteId: string, radius: number?): CFrame
	local site = Globes.SITES[planet][siteId]
	assert(site, `{planet} has no site {siteId}`)
	local out = Forms.direction(site.latitude, site.longitude)
	return at * Forms.outward(out * (radius or Globes.RADIUS[planet]), out)
end

-- Surface tools for one globe ---------------------------------------------------------

type Ground = {
	radius: number,
	add: Add,
	-- Studs along the surface from the point `out`, x to its right and z to its back.
	step: (out: Vector3, x: number, z: number) -> Vector3,
	-- Soft round land: `spread` = radius of its visible edge, `rise` = height of its middle.
	patch: (name: string, out: Vector3, spread: number, rise: number, color: Color3, look: Forms.Look?) -> (),
	-- An egg on the surface, `lift` = height of its middle.
	bump: (name: string, out: Vector3, size: Vector3, lift: number, yaw: number, color: Color3, look: Forms.Look?) -> Part,
}

local function ground(radius: number, add: Add): Ground
	local function step(out: Vector3, x: number, z: number): Vector3
		local frame = Forms.outward(Vector3.zero, out)
		return (frame * V(x, radius, z)).Unit
	end
	local function bump(name: string, out: Vector3, size: Vector3, lift: number, yaw: number, color: Color3, look: Forms.Look?): Part
		return add(name, "Egg", size, Forms.outward(out * (radius + lift), out, yaw), color, look)
	end
	-- The egg is 1.15 times as wide as the visible edge and meets the globe exactly there. Example, globe 700:
	-- spread 200 -> the globe has dropped 29.2 studs at that distance. An egg reaches 0.494 of its height at 1/1.15 of
	-- its width, so with rise 14 half its height is (14 + 29.2) / 0.506 = 85 and its middle lies 71 under the surface.
	local function patch(name: string, out: Vector3, spread: number, rise: number, color: Color3, look: Forms.Look?)
		local drop = radius - math.sqrt(radius * radius - spread * spread)
		local half = (rise + drop) / 0.506
		bump(name, out, V(2.3 * spread, 2 * half, 2.3 * spread), rise - half, 0, color, look)
	end
	return { radius = radius, add = add, step = step, patch = patch, bump = bump }
end

local function shells(model: Model, at: CFrame, radius: number, list: { { name: string, up: number, alpha: number, color: Color3 } })
	local add = Forms.adder(model, at)
	for _, shell in list do
		local size = Vector3.one * 2 * (radius + shell.up)
		local part = add(shell.name, "Ball", size, CFrame.identity, shell.color, Forms.pale(shell.alpha))
		part:SetAttribute("ShellRadius", radius + shell.up)
	end
end

local function siteMarkers(model: Model, planet: string, at: CFrame)
	for siteId in Globes.SITES[planet] do
		Forms.marker(model, "Site_" .. siteId, Globes.siteFrame(planet, at, siteId), Vector3.one * 4):SetAttribute("SiteId", siteId)
	end
end

local function finish(model: Model, core: Part, at: CFrame, planet: string, radius: number?)
	local drawn = Globes.RADIUS[planet]
	local scale = (radius or drawn) / drawn
	siteMarkers(model, planet, at)
	Kit.setPivot(model, core, at)
	Forms.rescale(model, scale)
	model:SetAttribute("Planet", planet)
	model:SetAttribute("SurfaceRadius", drawn * scale)
	for _, item in model:GetChildren() do
		local shell = item:GetAttribute("ShellRadius")
		if type(shell) == "number" then
			item:SetAttribute("ShellRadius", shell * scale)
		end
	end
end

-- Pompom -----------------------------------------------------------------------------

-- Bands like layers of icing: caps from the pole down to `latitude`, each smaller one lies a little higher.
local function candyCap(land: Ground, name: string, pole: number, latitude: number, rise: number, color: Color3)
	land.patch(name, V(0, pole, 0), land.radius * math.cos(math.rad(latitude)), rise, color)
end

local function pompomTree(land: Ground, name: string, out: Vector3, height: number, rng: Random)
	local crown = P.puffs[rng:NextInteger(1, #P.puffs)]
	land.bump(name .. "Trunk", out, V(height * 0.16, height, height * 0.16), height * 0.3, 0, P.cream)
	land.bump(name .. "Crown", out, Vector3.one * height * 0.72, height * 0.82, 0, crown)
	local side = land.step(out, height * 0.3, height * 0.12)
	land.bump(name .. "Puff", side, Vector3.one * height * 0.44, height * 0.58, 0, Kit.mix(crown, P.base, 0.35))
end

local function forest(land: Ground, name: string, middle: Vector3, count: number, spread: number, rng: Random)
	for index = 1, count do -- a dense heap: big in the middle, small at the edge
		local share = math.sqrt((index - 1) / count)
		local turn = index * 2.4 -- golden angle, never a visible pattern
		local out = land.step(middle, math.cos(turn) * share * spread, math.sin(turn) * share * spread)
		local size = 74 * (1 - share * 0.55) * rng:NextNumber(0.85, 1.15)
		local color = P.puffs[(index + rng:NextInteger(0, 1)) % #P.puffs + 1]
		land.bump(string.format("%s_%02d", name, index), out, Vector3.one * size, 14 + size * 0.24, 0, color)
	end
end

local function bubbleRing(model: Model, at: CFrame, rng: Random)
	local ring = Forms.model(model, "BubbleRing", true)
	-- Tipped so that it runs 25 degrees under the two gates and does not hang in front of them.
	local plane = at * Forms.turn(0, 35, 0) * Forms.turn(17, 0, 0)
	local add = Forms.adder(ring, plane)
	local first: Part? = nil
	for index = 1, 54 do
		-- Three lanes; the middle one has the big bubbles. Sizes come in waves, so the ring has thick and thin places.
		local lane = index % 3 - 1
		local wave = 0.65 + 0.35 * math.sin(index * 0.7)
		local size = (if lane == 0 then 92 else 50) * wave * rng:NextNumber(0.75, 1.2)
		local frame = Forms.around(index * 360 / 54 + rng:NextNumber(-2, 2), 1000 + lane * 46, rng:NextNumber(-12, 12))
		local tint = if index % 5 == 0 then P.puffs[index % #P.puffs + 1] else P.bubble
		local part = add(string.format("Bubble_%02d", index), "Ball", Vector3.one * size, frame, tint, { transparency = 0.25, reflectance = 0.1 })
		first = first or part
		if size > 62 then
			local glint = CFrame.new(frame.Position + V(0, size * 0.36, 0) + frame.Position.Unit * size * 0.3)
			add(string.format("Shine_%02d", index), "Ball", Vector3.one * size * 0.16, glint, WHITE)
		end
	end
	Kit.setPivot(ring, first :: Part, plane)
	Forms.motion(ring, { spin = 0.6 })
end

local function cloudLayer(model: Model, at: CFrame, land: Ground, rng: Random)
	local clouds = Forms.model(model, "Clouds", true)
	local layer = ground(land.radius, Forms.adder(clouds, at))
	local first: Part? = nil
	for index = 1, 15 do
		-- Spread over the sphere on a spiral, denser near the equator where the bands are.
		local latitude = math.deg(math.asin((index - 8) / 9))
		local middle = Forms.direction(latitude, index * 137.5)
		local size = rng:NextNumber(0.8, 1.3)
		for puffIndex, puff in { V(0, 150, 0), V(74, 104, 14), V(-78, 92, -10) } do
			local out = layer.step(middle, puff.X * size, puff.Z * size)
			local dims = V(puff.Y, puff.Y * 0.36, puff.Y * 0.62) * size
			local part = layer.bump(string.format("Cloud_%02d_%d", index, puffIndex), out, dims, 60, 0, P.cloud)
			first = first or part
		end
	end
	Kit.setPivot(clouds, first :: Part, at)
	Forms.motion(clouds, { spin = 0.25 })
end

function Globes.buildPompom(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local rng = Random.new(options.seed or 7)
	local model = Forms.model(parent, "Globe_pompom", true)
	local add = Forms.adder(model, at)
	local radius = Globes.RADIUS.pompom
	local land = ground(radius, add)

	local core = add("Core", "Ball", Vector3.one * 2 * radius, CFrame.identity, P.base)
	candyCap(land, "NorthBand_01", 1, 37, 24, P.cream)
	candyCap(land, "NorthBand_02", 1, 45, 33, P.base)
	candyCap(land, "NorthBand_03", 1, 60, 41, P.puffs[2])
	candyCap(land, "NorthBand_04", 1, 72, 48, WHITE)
	candyCap(land, "SouthBand_01", -1, 33, 24, P.band)
	candyCap(land, "SouthBand_02", -1, 48, 33, P.cream)
	candyCap(land, "SouthBand_03", -1, 56, 41, P.puffs[1])
	candyCap(land, "SouthBand_04", -1, 71, 48, P.puffs[4])

	-- Bubble Meadow: turquoise land with a lake, a forest and the one big tree.
	local sites = Globes.SITES.pompom
	local meadow = Forms.direction(sites.pompom_meadow.latitude, sites.pompom_meadow.longitude)
	land.patch("Meadow_01", meadow, 250, 16, P.meadow)
	land.patch("Meadow_02", land.step(meadow, 210, 90), 150, 13, P.meadowDark)
	land.patch("Meadow_03", land.step(meadow, -190, -130), 170, 14, P.meadow)
	land.patch("Meadow_04", land.step(meadow, -90, 230), 130, 12, P.meadowDark)
	land.patch("Lake_01", land.step(meadow, 120, 70), 74, 24, P.lake, { reflectance = 0.18 })
	land.patch("Lake_02", land.step(meadow, 180, 112), 46, 20, P.lake, { reflectance = 0.18 })
	land.bump("LakeGlint", land.step(meadow, 96, 52), V(46, 6, 14), 24, 30, WHITE)
	forest(land, "Forest_A", land.step(meadow, -170, -90), 20, 125, rng)
	forest(land, "Forest_B", land.step(meadow, 40, -205), 11, 80, rng)
	pompomTree(land, "BigTree", land.step(meadow, -30, 128), 175, rng)

	-- Pink Dunes: rose land with stacked swirls like soft ice.
	local dunes = Forms.direction(sites.pompom_dunes.latitude, sites.pompom_dunes.longitude)
	land.patch("Dunes_01", dunes, 230, 16, P.dune)
	land.patch("Dunes_02", land.step(dunes, 190, -70), 150, 13, P.duneLight)
	land.patch("Dunes_03", land.step(dunes, -150, 150), 140, 13, P.dune)
	for index, place in { V(150, 120, 40), V(-120, 92, -90), V(60, 74, 150), V(230, 96, -90), V(-190, 70, 130) } do
		local out = land.step(dunes, place.X, place.Z)
		local size = place.Y
		for layer, share in { 1, 0.74, 0.5, 0.26 } do
			local color = if layer % 2 == 1 then P.duneLight else P.cream
			local lift = 10 + size * 0.27 * (layer - 1)
			land.bump(`Swirl_{index}_{layer}`, out, V(size * share, size * 0.42, size * share), lift, 0, color)
		end
	end

	-- The far side has land, too: players fly around it.
	for index, place in { V(14, 0, -20), V(-26, 0, 50), V(8, 0, -100), V(-24, 0, -62), V(-44, 0, 140) } do
		local out = Forms.direction(place.X, place.Z)
		land.patch(`Land_0{index}`, out, 150 + index * 14, 14, if index % 2 == 0 then P.dune else P.meadow)
		forest(land, `Forest_{index}`, land.step(out, 30, -20), 8, 90, rng)
	end
	for index = 1, 11 do -- single trees, some always stand on the outline
		local out = Forms.direction(rng:NextNumber(-55, 60), index * 360 / 11 + rng:NextNumber(-10, 10))
		pompomTree(land, `Tree{index}`, out, rng:NextNumber(70, 110), rng)
	end

	cloudLayer(model, at, land, rng)
	bubbleRing(model, at, rng)
	shells(model, at, radius, {
		{ name = "CloudShell", up = 85, alpha = 0.9, color = P.cloud },
		{ name = "Air_01", up = 120, alpha = 0.9, color = P.air },
		{ name = "Air_02", up = 160, alpha = 0.94, color = P.air },
	})
	finish(model, core, at, "pompom", options.radius)
	return model
end

-- Glimmer ----------------------------------------------------------------------------

-- A glowing crack: a walk over the surface in straight pieces, one egg each, thinner towards its end.
local function vein(land: Ground, name: string, start: Vector3, heading: number, pieces: number, color: Color3, avoid: Vector3, rng: Random)
	local here, course = start, heading
	for index = 1, pieces do
		local length = 104 - index * 5
		local after = land.step(here, math.sin(course) * length, math.cos(course) * length)
		local from, to = here * land.radius, after * land.radius
		local frame, long = Forms.between(from, to)
		local width = 24 * (1 - (index - 1) / (pieces + 1))
		-- Turn the piece so that its Y axis points out of the planet.
		local out = (from + to).Unit
		local back = -frame.LookVector
		local flat = CFrame.fromMatrix(out * (land.radius + 3), out:Cross(back).Unit, out)
		if (out - avoid).Magnitude * land.radius > 270 then
			land.add(`{name}_{index}`, "Egg", V(width, 34, long * 1.25), flat, color, Forms.NEON)
		end
		-- `step` measures from the frame of each point, so the course is only roughly kept; a crack may wander.
		here = after
		course += rng:NextNumber(-0.75, 0.75)
	end
end

local function crystalField(model: Model, at: CFrame, land: Ground, name: string, middle: Vector3, size: number, rng: Random)
	-- Large, middle, small: one tall crystal, four that lean away from it.
	for index = 1, 5 do
		local turn = index * 1.7
		local away = if index == 1 then 0 else size * 0.34
		local out = land.step(middle, math.cos(turn) * away, math.sin(turn) * away)
		local height = size * (if index == 1 then 1 else rng:NextNumber(0.4, 0.72))
		local up = if index == 1 then out else (out + (out - middle).Unit * 0.42).Unit
		local foot = at * Forms.outward(out * (land.radius - 8), up, index * 40)
		local color = G.crystals[(index + math.round(size)) % #G.crystals + 1]
		local look: Forms.Look = if index == 2 then Forms.NEON else { reflectance = 0.08 }
		Forms.crystal(model, `{name}_{index}`, foot, height * 0.36, height, color, look)
	end
end

-- Curtains around the pole: two rows of upright panels on a waving line, green below, violet above.
local function auroraCrown(model: Model, at: CFrame, land: Ground)
	local crown = Forms.model(model, "AuroraCrown", true)
	local add = Forms.adder(crown, at)
	local count, sweep = 34, 330
	local function point(index: number): Vector3
		local turn = index / count * sweep
		return Forms.direction(62 + 6 * math.sin(math.rad(turn * 4)), turn)
	end
	local first: Part? = nil
	for index = 1, count do
		local from, to = point(index - 1), point(index)
		local out = (from + to).Unit
		local along = (to - from).Unit
		-- Ends are lower than the middle, so the curtain does not stop like a wall.
		local share = math.min(index, count + 1 - index) / 6
		local tall = math.clamp(share, 0.35, 1)
		for row, item in { { up = 34, high = 84, alpha = 0.35, color = G.aurora[1] }, { up = 34, high = 84, alpha = 0.68, color = G.aurora[3] } } do
			local lift = item.up + (row - 0.5) * item.high * tall
			local width = (to - from).Magnitude * (land.radius + lift) * 1.03
			local frame = CFrame.fromMatrix(out * (land.radius + lift), along, out)
			local name = string.format("Curtain_%d_%02d", row, index)
			local part = add(name, "Block", V(width, item.high * tall, 5), frame, item.color, Forms.glow(item.alpha + (1 - tall) * 0.4))
			first = first or part
		end
	end
	Kit.setPivot(crown, first :: Part, at)
	Forms.motion(crown, { spin = 0.5, pulse = 0.4, pulseSeconds = 6 })
end

function Globes.buildGlimmer(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local rng = Random.new(options.seed or 11)
	local model = Forms.model(parent, "Globe_glimmer", true)
	local add = Forms.adder(model, at)
	local radius = Globes.RADIUS.glimmer
	local land = ground(radius, add)

	local core = add("Core", "Ball", Vector3.one * 2 * radius, CFrame.identity, G.base)
	for index = 1, 13 do -- plates in two tones
		local out = Forms.direction(math.deg(math.asin((index - 8) / 9)), index * 137.5 + 40)
		land.patch(string.format("Plate_%02d", index), out, rng:NextNumber(130, 250), 11, if index % 2 == 0 then G.land else G.landDark)
	end

	-- Ice cap with a scalloped edge.
	land.patch("IceCap", Vector3.yAxis, 400, 26, G.ice)
	for index = 1, 9 do
		local out = Forms.direction(61 + index % 3 * 3, index * 40)
		land.patch(`IceEdge_0{index}`, out, 105 + index % 4 * 18, 20, G.ice)
	end
	land.patch("PoleSouth", -Vector3.yAxis, 210, 16, G.landDark)

	-- Frost Lake: jade ice in a white shore.
	local sites = Globes.SITES.glimmer
	local lake = Forms.direction(sites.glimmer_lake.latitude, sites.glimmer_lake.longitude)
	land.patch("Shore_01", lake, 200, 22, G.ice)
	land.patch("Shore_02", land.step(lake, -120, 90), 120, 18, G.ice)
	land.patch("FrostLake", land.step(lake, 20, 10), 130, 31, G.jade, { reflectance = 0.2 })
	land.bump("FrostGlint", land.step(lake, -20, -30), V(70, 6, 18), 31, 35, WHITE)

	-- Crystal Hollow: a dark bowl with a crown of crystals around it.
	local hollow = Forms.direction(sites.glimmer_hollow.latitude, sites.glimmer_hollow.longitude)
	land.patch("HollowRim", hollow, 215, 17, G.land)
	land.patch("HollowBowl", hollow, 120, 24, G.landDark)
	for index = 1, 6 do
		local turn = math.rad(index * 60 + 15)
		local out = land.step(hollow, math.cos(turn) * 172, math.sin(turn) * 172)
		crystalField(model, at, land, `HollowCrystal{index}`, out, 105 + index % 3 * 34, rng)
	end
	for index = 1, 9 do
		local out = Forms.direction(rng:NextNumber(-60, 34), index * 40 + 50 + rng:NextNumber(-12, 12))
		crystalField(model, at, land, `Crystal{index}`, out, rng:NextNumber(90, 190), rng)
	end

	for index = 1, 12 do
		local start = Forms.direction(-52 + index * 41 % 88, index * 137.5)
		vein(land, `Vein{index}`, start, rng:NextNumber(0, 6), 8, if index % 4 == 0 then G.veinWarm else G.vein, lake, rng)
	end

	auroraCrown(model, at, land)
	shells(model, at, radius, {
		{ name = "CloudShell", up = 85, alpha = 0.92, color = G.air },
		{ name = "Air_01", up = 120, alpha = 0.9, color = G.air },
		{ name = "Air_02", up = 160, alpha = 0.94, color = G.vein },
	})
	finish(model, core, at, "glimmer", options.radius)
	return model
end

export type GlobeOptions = { planet: string?, seed: number?, radius: number? }
function Globes.build(parent: Instance, at: CFrame, opts: GlobeOptions?): Model
	local options: GlobeOptions = opts or {}
	local make = if options.planet == "glimmer" then Globes.buildGlimmer else Globes.buildPompom
	return make(parent, at, { seed = options.seed, radius = options.radius })
end

return Globes
