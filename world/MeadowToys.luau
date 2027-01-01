--!strict
-- Ways to get around that are fun: flumes, ropes to ride on, steam launchers and air shafts. Places: Meadow3Plan (LAUNCHES, LIFTS,
-- SLIDES, ZIPS). Models: tools/model/toys.py. What they do: client/Controllers/ToyController, limits: server/Services/ToyService.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local Big = require(script.Parent.Big)
local Kit = require(script.Parent.Kit)
local Field = require(script.Parent.Field)
local Place = require(script.Parent.Place)
local Plan = require(script.Parent.Meadow3Plan)

type Context = Kit.Context
local v3 = Vector3.new
local FLAT = v3(1, 0, 1)
local ROPE = Color3.fromRGB(58, 54, 50)

local Toys = {}

-- SL-03 and LP-01 are left out: no tower there, and a hop from water to water leads nowhere.
Toys.SLIDES = {
	-- The deck of the giant fungus has its own gate. High over the gorge it hangs on ropes from the fungus and a canopy tree.
	["SL-01"] = {
		points = {
			v3(-168, 135, -18), v3(-142, 117, -18), v3(-118, 99, -34), v3(-112, 81, -60), v3(-122, 62, -84), v3(-114, 44, -102),
			v3(-94, 26, -103), v3(-76, 8.2, -88),
		},
		gate = false, stays = { v3(-203, 150, -18), v3(-76, 122, -116) },
	},
	["SL-02"] = { points = Plan.SLIDES[2].points, gate = true, wet = true },
	["SL-04"] = { points = { v3(-75, 51, 240), v3(-80, 44, 224), v3(-79, 36, 210), v3(-76, 28, 200), v3(-71, 20, 192), v3(-62, 12.8, 189.8), v3(-50, 7, 189.5) }, gate = true },
} :: { [string]: { points: { Vector3 }, gate: boolean, wet: boolean?, stays: { Vector3 }? } }
Toys.ZIPS = {
	{ id = "ZB-01", points = { v3(26, 113, -62), v3(92, 92, -48), v3(162, 54, -28), v3(236.5, 14.4, -10) } },
	{ id = "ZB-02", points = { v3(-222, 96, -42), v3(-184, 88, -102), v3(-170, 64, -160), v3(-155.5, 31, -196) } },
	{ id = "ZB-03", points = { v3(182, 94, -270), v3(118, 100, -266), v3(74, 74, -266), v3(30, 41, -266) } },
}
Toys.SKIP = { ["LP-01"] = true }

Toys.BUILT = { "SL-01", "SL-02", "SL-04", "ZB-01", "ZB-02", "ZB-03" }
for _, launch in Plan.LAUNCHES do
	if not Toys.SKIP[launch.id] then
		table.insert(Toys.BUILT, launch.id)
	end
end
for _, lift in Plan.LIFTS do
	table.insert(Toys.BUILT, lift.id)
end

-- What is solid under a local point, searched from a little above it.
local function land(context: Context, point: Vector3, over: number?): Vector3
	local params = RaycastParams.new()
	params.FilterType, params.IgnoreWater, params.RespectCanCollide = Enum.RaycastFilterType.Include, true, true
	params.FilterDescendantsInstances = { Workspace.Terrain, context.container }
	local from = context.origin + point + v3(0, over or 7, 0)
	local hit = Workspace:Raycast(from, v3(0, -24, 0), params)
	if hit == nil then
		Kit.warn(context, string.format("toy: nothing under %d, %d, %d", point.X, point.Y, point.Z))
		return context.origin + point
	end
	return hit.Position
end

-- Round off the corners of a line; the ends stay.
local function soften(points: { Vector3 }): { Vector3 }
	for _ = 1, 2 do
		local new = { points[1] }
		for index = 1, #points - 1 do
			local a, b = points[index], points[index + 1]
			if index > 1 then
				table.insert(new, a:Lerp(b, 0.25))
			end
			if index < #points - 1 then
				table.insert(new, a:Lerp(b, 0.75))
			end
		end
		table.insert(new, points[#points])
		points = new
	end
	return points
end

-- The same line in even steps of about `step`.
local function even(points: { Vector3 }, step: number): { Vector3 }
	local length = 0
	for index = 2, #points do
		length += (points[index] - points[index - 1]).Magnitude
	end
	local count = math.max(math.round(length / step), 1)
	local each, result, done, next = length / count, { points[1] }, 0, 1
	for index = 2, #points do
		local a, b = points[index - 1], points[index]
		local long = (b - a).Magnitude
		while next < count and each * next <= done + long do
			table.insert(result, a:Lerp(b, (each * next - done) / long))
			next += 1
		end
		done += long
	end
	table.insert(result, points[#points])
	return result
end

-- The middle of a flume, for the animals that go down it.
function Toys.line(id: string): { Vector3 }
	return even(soften(Toys.SLIDES[id].points), 5)
end

local function flume(context: Context, parent: Instance, id: string, slide: any)
	local points: { Vector3 }, gate: boolean = slide.points, slide.gate
	local model = Kit.model(parent, id)
	local world = {}
	for index, point in points do
		world[index] = context.origin + point
	end
	local line = even(soften(world), 8)
	for index = 2, #line - 1 do -- never through the ground
		local params = RaycastParams.new()
		params.FilterType, params.FilterDescendantsInstances, params.IgnoreWater = Enum.RaycastFilterType.Include, { Workspace.Terrain }, true
		local hit = Workspace:Raycast(line[index] + v3(0, 9, 0), v3(0, -12, 0), params)
		if hit and hit.Position.Y + 2 > line[index].Y then
			line[index] = v3(line[index].X, hit.Position.Y + 2, line[index].Z)
		end
		if line[index].Y > line[index - 1].Y - 0.9 then
			Kit.warn(context, string.format("%s runs uphill at %d, %d, %d", id, line[index].X, line[index].Y, line[index].Z))
		end
	end
	local first: BasePart? = nil
	for index = 1, #line - 1 do
		local a, b = line[index], line[index + 1]
		local placed = Place.model(context, model, if index % 2 == 1 then "flume_straight" else "flume_straight_b", CFrame.lookAt((a + b) / 2, b), { stretch = (b - a).Magnitude / 8 })
		if first == nil then
			first = placed.model:FindFirstChild("Walk") :: BasePart?
		end
		-- The ground beside the middle may be higher than the floor of the trough: take it away there.
		local seen = RaycastParams.new()
		seen.FilterType, seen.FilterDescendantsInstances, seen.IgnoreWater = Enum.RaycastFilterType.Include, { Workspace.Terrain }, true
		local way = CFrame.lookAt((a + b) / 2, b)
		local long, poke = (b - a).Magnitude, false
		for along = -0.5, 0.5, 0.125 do
			for side = -4, 4 do
				local at = way * v3(side, 0, along * long)
				local hit = Workspace:Raycast(at + v3(0, 9, 0), v3(0, -12, 0), seen)
				poke = poke or hit ~= nil and hit.Position.Y > at.Y - 0.9
			end
		end
		if poke then
			Workspace.Terrain:FillBlock(way * CFrame.new(0, 2.6, 0), v3(9.5, 8, long + 1.5), Enum.Material.Air)
		end
		if index % 3 == 2 then -- a support, where the ground is near enough
			local params = RaycastParams.new()
			params.FilterType, params.FilterDescendantsInstances, params.IgnoreWater = Enum.RaycastFilterType.Include, { Workspace.Terrain }, true
			local hit = Workspace:Raycast(a - v3(0, 2, 0), v3(0, -44, 0), params)
			if hit == nil and slide.stays then
				local best: Vector3? = nil
				for _, stay in slide.stays do
					local from = context.origin + stay
					if best == nil or (from - a).Magnitude < (best - a).Magnitude then
						best = from
					end
				end
				local across = (b - a):Cross(Vector3.yAxis).Unit * 3.8
				for side = -1, 1, 2 do
					Place.cable(model, a + across * side + v3(0, 2, 0), best :: Vector3, 0, 0.14, ROPE)
				end
			elseif hit and hit.Distance > 3 then
				local top = a.Y - 1.56 / math.max(((b - a) * FLAT).Magnitude / (b - a).Magnitude, 0.5)
				local stand = CFrame.lookAt(hit.Position, hit.Position + (b - a) * FLAT)
				local low = hit.Position.Y -- all four legs reach the ground; on the uphill side they stand in it
				for turn = 0, 3 do
					local leg = Workspace:Raycast(stand * v3(if turn % 2 == 0 then 3 else -3, 6, if turn < 2 then 1.6 else -1.6), v3(0, -16, 0), params)
					low = math.min(low, if leg then leg.Position.Y else -math.huge)
				end
				if low < hit.Position.Y - 6 then
					continue -- over the edge of a cliff nobody builds a support
				end
				local trestle = Place.model(context, model, "flume_trestle", stand.Rotation + v3(hit.Position.X, low - 0.3, hit.Position.Z), { solid = false })
				local tall = (top - low + 0.3) / 16
				for _, part in trestle.pieces do
					local at = part:GetPivot()
					part.Size *= v3(1, tall, 1)
					part.PivotOffset = CFrame.new(part.PivotOffset.Position * v3(1, tall, 1))
					part:PivotTo(at)
				end
			end
		end
	end
	if gate then
		Place.model(context, model, "flume_start", CFrame.lookAt(line[1], line[1] + (line[2] - line[1]) * FLAT), {})
	end
	local last, before = line[#line], line[#line - 1]
	if not slide.wet then
		Place.model(context, model, "flume_end", CFrame.lookAt(last, last + (last - before) * FLAT), {})
	end
	model:SetAttribute("MaxSpeed", 42)
	CollectionService:AddTag(model, "Slide")
	if first then
		Kit.setPivot(model, first, first.CFrame)
	end
end

local function zip(context: Context, parent: Instance, id: string, points: { Vector3 })
	local model = Kit.model(parent, id)
	local from, to = land(context, points[1], 4), land(context, points[#points], 4)
	local second, before = context.origin + points[2], context.origin + points[#points - 1]
	local mast = Place.model(context, model, "zip_mast", CFrame.lookAt(from, from + (second - from) * FLAT), {})
	local stop = Place.model(context, model, "zip_end", CFrame.lookAt(to, to + (before - to) * FLAT), {})
	local world = { mast.anchor("rope").Position }
	for index = 2, #points - 1 do
		table.insert(world, context.origin + points[index])
	end
	table.insert(world, stop.anchor("rope").Position)
	local rope = Big.curve(world, 16)
	for index = 1, #rope - 1 do
		Place.cable(model, rope[index], rope[index + 1], 0, 0.2, ROPE)
	end
	local pad = Kit.carrier(model, "Pad", mast.anchor("pad") * CFrame.new(0, -0.25, 0), v3(6, 0.5, 6))
	rope[#rope] = rope[#rope] + (rope[#rope - 1] - rope[#rope]).Unit * 5
	for index = 2, #rope do
		local at = Instance.new("Attachment")
		at.Name = string.format("Stop_%02d", index - 1)
		at.Parent = pad
		at.WorldPosition = rope[index] - v3(0, 4, 0)
	end
	local ahead = (rope[2] - rope[1]) * FLAT
	Place.model(context, model, "zip_harness", CFrame.lookAt(rope[1] + ahead.Unit * 1.5, rope[1] + ahead), {})
	model:SetAttribute("MaxSpeed", 34)
	CollectionService:AddTag(model, "ZipLine")
	Kit.setPivot(model, pad, pad.CFrame)
end

-- `from` may float: the plate then stands in the water on its rock.
local function launcher(context: Context, parent: Instance, launch: any)
	local model = Kit.model(parent, launch.id)
	local wet = launch.on and launch.on.from == "water"
	local from = if wet then context.origin + launch.from else land(context, launch.from)
	local to = land(context, launch.to)
	local at = CFrame.lookAt(from, from + (to - from) * FLAT)
	if not (launch.on and launch.on.from) then
		local _, turn = at:ToOrientation()
		at = Place.ground(context, launch.from.X, launch.from.Z, math.deg(turn), 0.1)
	end
	local placed = Place.model(context, model, "steam_launcher", at, {})
	local base = Kit.part(model, "Plate", "Upright", v3(6, 1, 6), at, ROPE, { transparency = 1 })
	base.CastShadow = false
	local hiss = Kit.carrier(placed.model, "Hiss", placed.anchor("vent"), v3(0.3, 0.1, 0.3))
	local puffs = Instance.new("ParticleEmitter")
	puffs.Texture = "rbxasset://textures/particles/smoke_main.dds"
	puffs.Rate, puffs.Lifetime, puffs.Speed = 3, NumberRange.new(0.8, 1.6), NumberRange.new(2, 4)
	puffs.EmissionDirection, puffs.SpreadAngle = Enum.NormalId.Top, Vector2.new(10, 10)
	puffs.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.3), NumberSequenceKeypoint.new(1, 1.8) })
	puffs.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(1, 1) })
	puffs.Color, puffs.LightInfluence = ColorSequence.new(Color3.fromRGB(226, 232, 232)), 1
	puffs.Parent = hiss
	local target = Instance.new("Attachment")
	target.Name = "LaunchTarget"
	target.Parent = base
	target.WorldPosition = to
	model:SetAttribute("Arc", launch.arc)
	CollectionService:AddTag(model, "LaunchFlower")
	Kit.setPivot(model, base, at)
end

function Toys.build(context: Context, parent: Instance)
	if not Place.has("air_lift") then
		return
	end
	local folder = Kit.folder(parent, "Toys")
	for _, lift in Plan.LIFTS do
		if lift.id ~= "BL-03" then -- the nest has its own, MeadowVillage
			Field.lift(context, folder, lift.id, lift.from, lift.to)
		end
	end
	for id, slide in Toys.SLIDES do
		flume(context, folder, id, slide)
	end
	for _, one in Toys.ZIPS do
		zip(context, folder, one.id, one.points)
	end
	for _, launch in Plan.LAUNCHES do
		if not Toys.SKIP[launch.id] then
			launcher(context, folder, launch)
		end
	end
end

return Toys
