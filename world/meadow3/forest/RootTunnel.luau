--!strict
-- Giant roots that rise out of the ground as arches, gateways and woven tunnels.
--
--   piece        size (span 14, height 13)                      parts
--   rootArch     22 wide outside, 15 high, 9 long at the feet   30
--   rootGateway  24 wide, 21 high, two arches that cross         38 to 42
--   rootTunnel   rib every 8 studs, 6 long roots between ribs   133 for 40 studs
--
-- Example, arch with span 14 and height 13: t runs from 0 to 1, the angle is 180 * t. t = 0.5: x = -cos(90) * 7 = 0,
-- y = sin(90) ^ 0.85 * 13 = 13. t = 1/7: x = -6.3, y = 0.434 ^ 0.85 * 13 = 6.4. Steep sides, round top.
-- With a thickness of 4.2 at the feet the free way is 14 - 4.2 = 9.8 wide and 13 - 1.6 = 11.4 high.

local Shape = require(script.Parent.Shape)
local Kit = Shape.Kit
local C = Shape.C
local SOLID = Shape.SOLID
local v3 = Vector3.new

local RootTunnel = {}

export type ArchOpts = {
	name: string?,
	span: number?, -- between the middles of the feet, 14
	height: number?, -- 13, middle line of the root
	thickness: number?, -- at the feet, 4.2; at the top 72 % of it
	twist: number?, -- how far the arch leans along Z in the middle
	buds: number?, -- glowing buds, default 3
	moss: boolean?, -- default true
	segments: number?, -- pieces along the arch, default 7
	strand: boolean?, -- a thinner root winds around the arch, default true
	toes: number?, -- per foot, 0 to 2, default 2
	color: Color3?,
	seed: number?,
	rng: Random?,
}

local SEGMENTS = 7

local function archPoint(span: number, height: number, twist: number, t: number): Vector3
	local angle = math.pi * t
	return v3(-math.cos(angle) * span / 2, math.max(math.sin(angle), 0) ^ 0.85 * height, math.sin(angle) * twist)
end

-- One root into `model`; `label` keeps the names apart.
local function rib(model: Model, label: string, at: CFrame, opts: ArchOpts, rng: Random)
	local span, height, thick = opts.span or 14, opts.height or 13, opts.thickness or 4.2
	local twist, color = opts.twist or 0, opts.color or C.bark
	local segments = opts.segments or SEGMENTS
	local line: { Vector3 } = {}
	local before = Vector3.zero
	for index = 0, segments do
		local t = index / segments
		local point = archPoint(span, height, twist, t)
		if index > 0 and index < segments then
			-- Wobbles outwards more than inwards, so the way through stays free.
			point += v3(math.sign(t - 0.5) * rng:NextNumber(-0.2, 1), rng:NextNumber(-0.2, 0.9), rng:NextNumber(-1.1, 1.1))
		else
			point -= v3(0, 2.5, 0)
		end
		table.insert(line, point)
		if index > 0 then
			local mid = 1 - math.abs((index - 0.5) / segments * 2 - 1)
			local d = thick * (1 - 0.36 * mid)
			local shade = if index % 2 == 0 then color else Kit.mix(color, Shape.BARK_LIGHT, 0.35)
			Shape.tube(model, `{label}_{index}`, at * before, at * point, d, shade, SOLID)
			if index < segments then -- a ball closes the bend
				Shape.ball(model, `{label}_Knot_{index}`, d * 1.02, at * point, color, SOLID)
			end
		end
		before = point
	end
	if opts.strand ~= false then
		-- Example: thickness 4.2, point 3 (angle 2.2): 2.1 * 0.95 = 2 studs off the middle line, so half of it shows.
		local last: Vector3? = nil
		for index = 2, segments do
			local around = index * 1.1
			local out = v3(line[index].X * 0.12, 1, 0).Unit * math.cos(around) + v3(0, 0, 1) * math.sin(around)
			local ends = index == 2 or index == segments -- dives back into the thick root
			local point = line[index] + out * (if ends then 0 else thick * 0.36 + 0.25)
			if last then
				Shape.tube(model, `{label}_Strand_{index}`, at * last, at * point, thick * 0.36, Kit.mix(color, Shape.BARK_LIGHT, 0.6))
			end
			last = point
		end
	end
	for _, side in { -1, 1 } do
		-- The foot swells like a bulb and sends toes outwards.
		local name = if side < 0 then "Right" else "Left"
		local foot = at * CFrame.new(side * span / 2, 0, 0)
		Kit.part(model, `{label}_Bulb{name}`, "Egg", v3(thick * 1.5, thick * 1.9, thick * 1.5), foot * CFrame.new(side * thick * 0.18, 0, 0), color)
		for toe = 1, opts.toes or 2 do
			local turn = side * -90 + (if opts.toes == 1 then 0 else (toe * 2 - 3) * 42) + rng:NextNumber(-12, 12)
			local frame = foot * CFrame.Angles(0, math.rad(turn), 0) * CFrame.new(0, thick * 0.1, -thick * 1.05) * CFrame.Angles(math.rad(-24), 0, 0)
			Kit.part(model, `{label}_Toe{name}_{toe}`, "Egg", v3(thick * 0.62, thick * 0.6, thick * 1.9), frame, color)
		end
	end
end

local function dressing(model: Model, label: string, at: CFrame, opts: ArchOpts, rng: Random)
	local span, height, thick, twist = opts.span or 14, opts.height or 13, opts.thickness or 4.2, opts.twist or 0
	if opts.moss ~= false then
		for index, t in { 0.4, 0.68 } do
			local point = archPoint(span, height, twist, t + rng:NextNumber(-0.04, 0.04)) + v3(0, thick * 0.24, 0)
			local tilt = CFrame.Angles(0, 0, math.rad((0.5 - t) * 95))
			Kit.part(model, `{label}_Moss_{index}`, "Egg", v3(thick * 1.25, thick * 0.6, thick * 0.95), at * CFrame.new(point) * tilt, Shape.MOSS)
		end
	end
	for index = 1, opts.buds or 3 do
		-- Buds hang from the inside, never lower than 7 studs in the middle third.
		local t = 0.24 + (index - 0.5) / (opts.buds or 3) * 0.52
		local point = archPoint(span, height, twist, t)
		local inward = v3(-math.sign(point.X) * math.min(math.abs(point.X), 1) * 0.6, -0.8, 0).Unit
		local tip = point + inward * (thick * 0.5 + 0.9)
		local color = if index % 2 == 0 then Shape.GLOW_MINT else Shape.GLOW_ROSE
		local bud = Shape.bud(model, `{label}_Bud_{index}`, v3(1.2, 1.9, 1.2), at * CFrame.new(tip), color)
		Shape.sway(bud, "hang", 6, 2.6)
	end
end

function RootTunnel.rootArch(parent: Instance, at: CFrame, options: ArchOpts?): Model
	local opts: ArchOpts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local model = Kit.model(parent, opts.name or "RootArch")
	rib(model, "Root", at, opts, rng)
	dressing(model, "Root", at, opts, rng)
	return Shape.finish(model, at)
end

-- Entrance of the root world: two arches that cross above, a hollow between them and a lamp in the middle.
function RootTunnel.rootGateway(parent: Instance, at: CFrame, options: ArchOpts?): Model
	local opts: ArchOpts = options or {}
	local rng = Shape.rng(opts.seed, opts.rng)
	local model = Kit.model(parent, opts.name or "RootGateway")
	local span, height, thick = opts.span or 18, opts.height or 17, opts.thickness or 5
	for index, turn in { -17, 17 } do
		local rise = height + (index - 1) * thick * 0.55 -- the second root lies on top of the first
		local item: ArchOpts = { span = span, height = rise, thickness = thick, twist = 0, buds = 2, segments = 6, strand = false, toes = 1, color = if index == 1 then C.bark else Kit.mix(C.bark, Shape.DEEP_BARK, 0.55) }
		local frame = at * CFrame.Angles(0, math.rad(turn), 0)
		rib(model, `Root{index}`, frame, item, rng)
		dressing(model, `Root{index}`, frame, item, rng)
	end
	Shape.tube(model, "LampCord", at * v3(0, height, 0), at * v3(0, height - 4, 0), 0.4, C.cream)
	Shape.lamp(model, "GateLamp", 2.4, at * v3(0, height - 5, 0))
	return Shape.finish(model, at)
end

export type TunnelOpts = { name: string?, span: number?, height: number?, seed: number?, rng: Random?, dense: boolean? }

-- Woven tunnel along `points` (world, on the ground). Ribs about 8 studs apart, long roots run from rib to rib and
-- wander, so there are holes to look out of. Pivot = first point, looking along the tunnel.
function RootTunnel.rootTunnel(parent: Instance, points: { Vector3 }, options: TunnelOpts?): Model
	local opts: TunnelOpts = options or {}
	assert(#points >= 2, "rootTunnel needs two points")
	local rng = Shape.rng(opts.seed, opts.rng)
	local span, height = opts.span or 13, opts.height or 12
	local model = Kit.model(parent, opts.name or "RootTunnel")

	-- Even stops along the line.
	local total = 0
	for index = 1, #points - 1 do
		total += (points[index + 1] - points[index]).Magnitude
	end
	local bays = math.max(math.round(total / 8), 1)
	local stops: { Vector3 } = {}
	for index = 0, bays do
		local want = total * index / bays
		local place = points[#points]
		for leg = 1, #points - 1 do
			local long = (points[leg + 1] - points[leg]).Magnitude
			if want <= long + 1e-3 then
				place = points[leg]:Lerp(points[leg + 1], math.clamp(want / long, 0, 1))
				break
			end
			want -= long
		end
		table.insert(stops, place)
	end

	local frames: { CFrame } = {}
	local ribs: { ArchOpts } = {}
	for index, stop in stops do
		local ahead = (stops[index + 1] or stop) - (stops[index - 1] or stop)
		local flat = v3(ahead.X, 0, ahead.Z).Unit
		table.insert(frames, CFrame.lookAt(stop, stop + flat))
		local mouth = index == 1 or index == #stops
		local item: ArchOpts = {
			span = span + (if mouth then 2.5 else rng:NextNumber(-0.6, 0.8)),
			height = height + (if mouth then 2 else rng:NextNumber(-0.6, 0.8)),
			thickness = if mouth then 4.4 else rng:NextNumber(2.8, 3.5),
			twist = rng:NextNumber(-1.4, 1.4),
			segments = if mouth then 6 else 5,
			strand = mouth,
			toes = if mouth then 1 else 0,
			buds = if mouth then 2 else 1,
			moss = mouth or index % 2 == 0,
			color = if index % 2 == 0 then Kit.mix(C.bark, Shape.DEEP_BARK, 0.6) else C.bark,
		}
		table.insert(ribs, item)
		rib(model, string.format("Rib%02d", index), frames[index], item, rng)
		dressing(model, string.format("Rib%02d", index), frames[index], item, rng)
	end

	-- Long roots at six places of the arch; they lie outside on the ribs and swap places a little.
	local lanes = { 0.12, 0.29, 0.43, 0.57, 0.71, 0.88 }
	for lane, base in lanes do
		local before: Vector3? = nil
		for index = 1, #stops do
			local item = ribs[index]
			local t = math.clamp(base + rng:NextNumber(-0.07, 0.07), 0.08, 0.92)
			local point = archPoint((item.span or 13) + 2.4, (item.height or 12) + 1.2, item.twist or 0, t)
			local place = frames[index] * point
			if before then
				local color = if lane % 2 == 0 then Shape.DEEP_BARK else Kit.mix(C.bark, Shape.BARK_LIGHT, 0.4)
				Shape.tube(model, string.format("Long%d_%02d", lane, index), before, place, 2.8 - lane % 2 * 0.5, color, SOLID)
			end
			before = place
		end
	end

	-- Leaves on the back, so that it reads as a green hump from outside.
	for index = 1, #stops - 1 do
		local middle = frames[index]:Lerp(frames[index + 1], 0.5)
		for _, side in { -1, 1 } do
			if opts.dense or (index + (side + 1) / 2) % 2 == 0 then
				local spot = archPoint(span + 4.5, height + 2, 0, 0.5 + side * rng:NextNumber(0.1, 0.2))
				local color = if index % 2 == 0 then Shape.LEAF else Shape.LEAF_DARK
				local size = rng:NextNumber(5, 6.8)
				Kit.part(model, string.format("Leaves_%02d_%d", index, side + 2), "Egg", v3(size, size * 0.5, size * 1.15), middle * CFrame.new(spot) * CFrame.Angles(0, 0, math.rad(-side * 32)), color)
			end
		end
	end
	return Shape.finish(model, frames[1])
end

return table.freeze(RootTunnel)
