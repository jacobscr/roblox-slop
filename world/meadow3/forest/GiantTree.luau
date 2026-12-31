--!strict
-- The giant pompom trees of the Canopy Village, 100 to 120 studs tall.
--
--   part of the tree      where                        size (tree 120, trunk 17)
--   trunk                 0 to H - 16, 8 pieces        17 wide at the foot, 9 at the top, bends 2.5 to one side
--   bark folds            7 long eggs                  half sunk, hide the steps between the trunk pieces
--   roots                 7 around the foot            reach 17 to 21 from the middle, 9 high at the trunk
--   boughs                given by the caller          2 bars, a knee and a cloud of 4 puffs each
--   crown                 H - 30 to H                  about 62 wide, 30 puffs in three tones
--
-- Example: height 120, trunk 17, y = 30. Radius = 8.5 * (1 - 0.46 * (30 / 104) ^ 0.8) = 8.5 * 0.83 = 7.05.
-- Bend = 2.5 * sin(30 / 104 * pi) = 1.96 studs along bendYaw. So a deck at 30 sits around that point, not around x 0, z 0.

local Shape = require(script.Parent.Shape)
local Kit = Shape.Kit
local v3 = Vector3.new

export type Bough = { yaw: number, y: number, reach: number, size: number }
export type Opts = {
	name: string?,
	height: number?, -- 100 to 120
	trunk: number?, -- diameter at the foot
	bend: number?,
	bendYaw: number?,
	palette: Shape.TreePalette?,
	boughs: { Bough }?, -- default: four on alternating sides
	sink: number?, -- how far trunk and roots go below the pivot, for slopes; default 5
	clear: { from: number, to: number }?, -- no roots between these yaws, for the foot of a stair (from < to)
	knotYaw: number?, -- side of the round knot window; default 0 = front
	far: boolean?, -- 5 parts, for the view across the site
	seed: number?,
	rng: Random?,
}

local GiantTree = {}

local CROWN = 16 -- the trunk ends this far below the top

-- Middle of the trunk at height y in the space of the tree, and its radius there.
function GiantTree.trunkAt(opts: Opts, y: number): (Vector3, number)
	local height, trunk = opts.height or 112, opts.trunk or 16.5
	local t = math.clamp(y / (height - CROWN), 0, 1)
	local lean = Shape.direction(opts.bendYaw or 0) * ((opts.bend or 2.5) * math.sin(t * math.pi))
	return v3(lean.X, y, lean.Z), trunk / 2 * (1 - 0.46 * t ^ 0.8)
end

local function crown(model: Model, top: CFrame, colors: Shape.TreePalette, rng: Random)
	-- `top` = highest point. One core, a wide dark skirt, a middle ring, a light cap and loose puffs on the outline.
	local list: { Shape.Puff } = { { d = 27, x = 0, y = -15, z = 0, tone = "crown" } }
	local turn = rng:NextNumber(0, 360)
	local function ring(count: number, radius: number, y: number, size: number, tone: Shape.Tone, offset: number)
		for index = 1, count do
			local out = Shape.direction(turn + offset + index / count * 360 + rng:NextNumber(-7, 7)) * (radius * rng:NextNumber(0.94, 1.06))
			local d = size * rng:NextNumber(0.86, 1.12)
			local shown: Shape.Tone = if tone == "crownDark" and index % 3 == 0 then "crown" else tone
			table.insert(list, { d = d, x = out.X, y = y + rng:NextNumber(-1.4, 1.4), z = out.Z, tone = shown })
		end
	end
	ring(5, 12, -23, 14, "crownDark", 20)
	ring(8, 20, -19, 19, "crownDark", 0)
	ring(7, 17.5, -12.5, 17.5, "crown", 24)
	ring(5, 9.5, -7.5, 14, "crownLight", 0)
	table.insert(list, { d = 14, x = 1.5, y = -6, z = 1, tone = "crownLight" })
	ring(3, 22.5, -12.5, 10, "crown", 14)
	Shape.puffs(model, "Crown", top, 1, list, colors)
end

local function bough(model: Model, index: number, at: CFrame, opts: Opts, item: Bough, colors: Shape.TreePalette, rng: Random)
	local middle, radius = GiantTree.trunkAt(opts, item.y)
	local out = Shape.direction(item.yaw)
	local size = item.size
	local start = middle + out * (radius * 0.5)
	local elbow = middle + out * (radius + (item.reach - radius) * 0.45) + v3(0, item.reach * 0.08, 0)
	local tip = middle + out * item.reach + v3(0, item.reach * 0.38, 0)
	Shape.tube(model, `Bough_{index}_1`, at * start, at * elbow, 4.6, colors.trunk)
	Shape.ball(model, `Bough_{index}_Knee`, 4.8, at * elbow, colors.trunk)
	Shape.tube(model, `Bough_{index}_2`, at * elbow, at * tip, 3.6, colors.trunk)
	local frame = at * CFrame.new(tip + v3(0, size * 0.18, 0)) * CFrame.Angles(0, math.rad(item.yaw + rng:NextNumber(-20, 20)), 0)
	Shape.puffs(model, `Cloud_{index}`, frame, size, {
		{ d = 1, x = 0, y = 0, z = 0, tone = "crown" },
		{ d = 0.7, x = 0.5, y = -0.2, z = 0.08, tone = "crownDark" },
		{ d = 0.62, x = -0.48, y = -0.16, z = -0.12, tone = "crownDark" },
		{ d = 0.58, x = -0.1, y = 0.34, z = -0.22, tone = "crownLight" },
	}, colors)
end

function GiantTree.build(parent: Instance, at: CFrame, options: Opts?): Model
	local opts: Opts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local height, trunk, sink = opts.height or 112, opts.trunk or 16.5, opts.sink or 5
	local colors = opts.palette or Shape.PALETTES.pink
	local model = Kit.model(parent, opts.name or "GiantTree")

	if opts.far then
		Shape.tube(model, "Trunk", at * v3(0, -sink, 0), at * v3(0, height - CROWN, 0), trunk * 0.8, colors.trunk, Shape.SOLID)
		Shape.puffs(model, "Crown", at * CFrame.new(0, height, 0), 1, {
			{ d = 25, x = -16, y = -21, z = 7, tone = "crownDark" },
			{ d = 25, x = 15, y = -21, z = 8, tone = "crownDark" },
			{ d = 25, x = 2, y = -21, z = -17, tone = "crownDark" },
			{ d = 38, x = 0, y = -19, z = 0, tone = "crown" },
		}, colors)
		return Shape.finish(model, at)
	end

	local pieces = 8
	local previous = v3(0, -sink, 0)
	for index = 1, pieces do
		local y = (height - CROWN) * index / pieces
		local point = GiantTree.trunkAt(opts, y)
		local _, radius = GiantTree.trunkAt(opts, y - (height - CROWN) / pieces / 2)
		local along = (point - previous).Unit * 0.5 -- a little overlap closes the bends
		local color = Kit.mix(colors.trunk, colors.trunkLight, (index - 1) / (pieces - 1) * 0.6)
		Shape.tube(model, `Trunk_0{index}`, at * (previous - along), at * (point + along), radius * 2, color, Shape.SOLID)
		previous = point
	end

	-- Folds in the bark: long soft bulges that run over the joints.
	for index = 1, 7 do
		local yaw = index * 135 + rng:NextNumber(-14, 14) + 40
		local y = height * (0.13 + index * 0.055)
		local middle, radius = GiantTree.trunkAt(opts, y)
		local frame = at * CFrame.new(middle + Shape.direction(yaw) * (radius - 0.7)) * CFrame.Angles(0, math.rad(yaw), 0)
		local color = if index % 2 == 0 then Shape.DEEP_BARK else colors.trunkLight
		Kit.part(model, `Fold_0{index}`, "Egg", v3(4.4, height * 0.3, 3.2), frame, Kit.mix(colors.trunk, color, 0.45))
	end

	for index = 1, 7 do
		local yaw = index / 7 * 360 + rng:NextNumber(-9, 9)
		if opts.clear and (yaw - opts.clear.from) % 360 < opts.clear.to - opts.clear.from then
			continue
		end
		local reach = rng:NextNumber(0.95, 1.2) * trunk
		local foot = at * CFrame.Angles(0, math.rad(yaw), 0)
		-- A high shoulder at the trunk and a long toe that dives into the ground.
		local shoulder = foot * CFrame.new(0, trunk * 0.2, -trunk * 0.44) * CFrame.Angles(math.rad(-50), 0, 0)
		Kit.part(model, `Root_0{index}`, "Egg", v3(trunk * 0.42, trunk * 0.42, trunk * 1.25), shoulder, colors.trunk, Shape.SOLID)
		local toe = foot * CFrame.new(0, -0.3, -reach * 0.84) * CFrame.Angles(math.rad(-16), math.rad(rng:NextNumber(-24, 24)), 0)
		Kit.part(model, `Toe_0{index}`, "Egg", v3(trunk * 0.27, trunk * 0.24, trunk * 0.74), toe, colors.trunk)
	end

	-- Round knot window with a warm light, as if somebody lived in there.
	local knotY = height * 0.165
	local middle, radius = GiantTree.trunkAt(opts, knotY)
	local knot = at * CFrame.new(middle) * CFrame.Angles(0, math.rad(opts.knotYaw or 0), 0) * CFrame.new(0, 0, -radius)
	Kit.part(model, "KnotRim", "Front", v3(5.6, 5.6, 1.6), knot, colors.trunkLight)
	Kit.part(model, "KnotHollow", "Front", v3(4.2, 4.2, 1.8), knot, Shape.DEEP_BARK)
	Kit.glowsAtNight(Kit.part(model, "KnotLight", "Front", v3(3.2, 3.2, 2), knot, Shape.LANTERN), Shape.LANTERN_NIGHT)
	Kit.part(model, "KnotBrow", "Egg", v3(6.6, 2, 3), knot * CFrame.new(0, 2.9, -0.3), Shape.MOSS)

	local boughs = opts.boughs or {
		{ yaw = rng:NextNumber(0, 60), y = height * 0.36, reach = 23, size = 19 },
		{ yaw = rng:NextNumber(170, 230), y = height * 0.44, reach = 25, size = 22 },
		{ yaw = rng:NextNumber(80, 130), y = height * 0.56, reach = 21, size = 17 },
		{ yaw = rng:NextNumber(260, 320), y = height * 0.6, reach = 23, size = 20 },
	}
	for index, item in boughs do
		bough(model, index, at, opts, item, colors, rng)
	end
	crown(model, at * CFrame.new(0, height, 0), colors, rng)
	model:SetAttribute("Height", height)
	return Shape.finish(model, at)
end

return table.freeze(GiantTree)
