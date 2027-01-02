-- Pink Dunes: what one can ride. Two zip lines, two surf runs on a board, the sail car round the salt, two updrafts.
-- Run after layout.py place: python tools/sync.py --run tools/dunes4/toys.luau   Behaviour: ToyController.
local CollectionService = game:GetService("CollectionService")
local lib = game.ServerStorage.StarPalsWorld:Clone()
local Kit, Place = require(lib.Kit), require(lib.Place)
local world = workspace.World.pompom_dunes
local quarters = world.Quarters
local v3, FLAT = Vector3.new, Vector3.new(1, 0, 1)
local O = v3(3000, 0, 0)
local ROPE = Color3.fromRGB(74, 70, 72)
local LAKE = -26
local before = world:FindFirstChild("Toys")
local folder = Instance.new("Folder")
folder.Name = "Toys"
local params = RaycastParams.new()
params.FilterType, params.IgnoreWater, params.RespectCanCollide = Enum.RaycastFilterType.Include, true, true
params.FilterDescendantsInstances = { workspace.Terrain, quarters, world.Grounds }
local context: any = { origin = O, container = world, warnings = {}, rayParams = params, contacts = world, pending = 0, ceiling = 130 }
local out = {}
local function say(text: string, ...: any) table.insert(out, string.format(text, ...)) end

local function find(name: string, near: Vector3?): Model
	local best, gap = nil, math.huge
	for _, from in { quarters, before } do
		for _, one in from and from:GetDescendants() or {} do
			if one:IsA("Model") and (one.Name == name or one:GetAttribute("From") == name) then
				local far = if near then ((one:GetPivot().Position - O - near) * FLAT).Magnitude else 0
				if far < gap then best, gap = one, far end
			end
		end
		if best then break end
	end
	return assert(best, "no " .. name)
end
local function copy(name: string, parent: Instance, as: string, at: CFrame, soft: boolean?): Model
	local model = find(name):Clone()
	model.Name = as
	model:SetAttribute("From", name)
	model:PivotTo(at)
	if soft then
		for _, part in model:GetDescendants() do if part:IsA("BasePart") then part.CanCollide, part.CanQuery = false, false end end
	end
	model.Parent = parent
	return model
end
local function ground(x: number, z: number, from: number?): (Vector3, Vector3)
	local hit = workspace:Raycast(O + v3(x, from or 130, z), v3(0, -220, 0), params)
	assert(hit, `no ground at {x}, {z}`)
	return hit.Position, hit.Normal
end
local function stops(pad: BasePart, list: { Vector3 })
	for index, place in list do
		local point = Instance.new("Attachment")
		point.Name = string.format("Stop_%02d", index - 1)
		point.Parent = pad
		point.WorldPosition = place
	end
end
-- is the room for a hanging rider free from stop to stop?
local function check(id: string, list: { Vector3 }, size: Vector3, drop: number, from: number, to: number)
	local low = math.huge
	local look = RaycastParams.new()
	look.FilterType, look.IgnoreWater, look.RespectCanCollide = Enum.RaycastFilterType.Include, true, true
	look.FilterDescendantsInstances = { workspace.Terrain, world }
	local length = 0
	for index = 2, #list do
		length += (list[index] - list[index - 1]).Magnitude
		if index > from and index <= #list - to then
			local a, b = list[index - 1], list[index]
			local hit = workspace:Blockcast(CFrame.new(a - v3(0, drop, 0)), size, b - a, look)
			if hit then say("  %s: %s in the way at stop %d", id, hit.Instance:GetFullName(), index) end
			local below = workspace:Raycast(b, v3(0, -200, 0), look)
			if below then low = math.min(low, below.Distance - 3) end
		end
	end
	say("%s: %d studs, feet at least %.1f over the ground", id, length, low)
end
local function rope(a: Vector3, b: Vector3, sag: number): { Vector3 }
	local list, long = {}, ((b - a) * FLAT).Magnitude
	for index = 0, 24 do
		local part = index / 24
		table.insert(list, a:Lerp(b, part) - v3(0, sag * long * part * (1 - part), 0))
	end
	return list
end
local function finish(model: Model, pad: BasePart, tag: string, values: { [string]: any })
	for name, value in values do model:SetAttribute(name, value) end
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	Kit.setPivot(model, pad, pad.CFrame)
	CollectionService:AddTag(model, tag)
end

-- 1 Kite Line: from the post on the crest down to the post by the village -----------------------------------------------
do
	local high, low = find("dn_kite_post", v3(-108, 0, -106)):GetPivot(), find("dn_kite_post", v3(-61, 0, 42)):GetPivot()
	local model = Kit.model(folder, "KiteLine")
	local a, b = high * v3(0, 17.95, -3), low * v3(0, 17.95, -3)
	local line = rope(a, b, 0.06)
	for index = 1, #line - 1 do Place.cable(model, line[index], line[index + 1], 0, 0.2, ROPE) end
	local list = { high * v3(0, 15.05, -1), high * v3(0, 15.05, -5.6) }
	for _, place in line do
		if ((place - a) * FLAT).Magnitude > 10 and ((place - b) * FLAT).Magnitude > 9 then table.insert(list, place - v3(0, 4, 0)) end
	end
	table.insert(list, low * v3(0, 15.1, -6))
	table.insert(list, low * v3(0, 15.1, 0.5))
	local pad = Kit.carrier(model, "Pad", high * CFrame.new(0, 11.75, -0.8), v3(5, 0.5, 4.5))
	stops(pad, list)
	local ahead = ((b - a) * FLAT).Unit
	Place.model(context, model, "zip_harness", CFrame.lookAlong(a + ahead * 1.5, ahead), {})
	Place.model(context, model, "zip_bar", high * CFrame.new(-2.55, 14.4, -4.95), {})
	for _, post in { high, low } do
		Kit.carrier(model, "GateWall", post * CFrame.new(0, 15.7, -4.9), v3(6.8, 7.4, 0.4)).CanCollide = true
	end
	check("KiteLine", list, v3(4, 6.5, 1), 0.5, 2, 1)
	finish(model, pad, "ZipLine", { MaxSpeed = 40 })
end

-- 2 Salt Line: from the shelf behind the Ember Cleft over the hull to the salt ------------------------------------------
do
	local model = Kit.model(folder, "SaltLine")
	local from, to = ground(189, 98), ground(78, 127)
	local ahead = ((to - from) * FLAT).Unit
	local at = CFrame.lookAlong(from, ahead)
	local turn = function(degrees: number) return at * CFrame.Angles(0, math.rad(degrees), 0) end
	local deck = Place.model(context, model, "zip_deck", at, {})
	Place.model(context, model, "zip_rail_open", at, {})
	Place.model(context, model, "zip_rail", turn(90), {})
	Place.model(context, model, "zip_rail", turn(-90), {})
	Place.model(context, model, "zip_tank", turn(90), {})
	Place.model(context, model, "zip_step", turn(180), {})
	Place.model(context, model, "zip_bar", at * CFrame.new(-2.55, 3.3, -4.6), {})
	Kit.carrier(model, "GateWall", at * CFrame.new(0, 4.65, -4.3), v3(5.4, 7.5, 0.5)).CanCollide = true
	local gate = Place.model(context, model, "zip_portal", CFrame.lookAlong(to, -ahead), {})
	local a, b = deck.anchor("rope").Position, gate.anchor("rope").Position
	local line, list = rope(a, b, 0.07), {}
	for index = 1, #line - 1 do Place.cable(model, line[index], line[index + 1], 0, 0.2, ROPE) end
	for _, place in line do
		if ((b - place) * FLAT).Magnitude > 9 then table.insert(list, place - v3(0, 4, 0)) end
	end
	local land = gate.anchor("stop").Position - O
	table.insert(list, ground(land.X, land.Z, -12) + v3(0, 3, 0))
	local pad = Kit.carrier(model, "Pad", deck.anchor("pad") * CFrame.new(0, -0.25, 0), v3(5, 0.5, 4.5))
	stops(pad, list)
	Place.model(context, model, "zip_harness", CFrame.lookAlong(a + ahead * 1.5, ahead), {})
	check("SaltLine", list, v3(4, 6.5, 1), 0.5, 2, 1)
	finish(model, pad, "ZipLine", { MaxSpeed = 38 })
end

-- 3 Surf runs: thin invisible plates just over the sand along the line of fall, a board lies ready at the top -----------
local function surf(id: string, x0: number, z0: number, x1: number, z1: number)
	local model = Kit.model(folder, id)
	local way = v3(x1 - x0, 0, z1 - z0)
	local side = way.Unit:Cross(Vector3.yAxis)
	local count = math.ceil(way.Magnitude / 6)
	local points, skew = {}, 0
	for index = 0, count do
		local p = v3(x0, 0, z0) + way * (index / count)
		local low, high = math.huge, -math.huge
		for _, off in { -3, 0, 3 } do
			local y = ground(p.X + side.X * off, p.Z + side.Z * off).Y
			low, high = math.min(low, y), math.max(high, y)
		end
		skew = math.max(skew, high - low)
		points[index] = O + v3(p.X, (low + high) / 2 + (high - low) * 0.3 + 0.3, p.Z)
	end
	local first
	for index = 1, count do
		local a, b = points[index - 1], points[index]
		local plate = Instance.new("Part")
		plate.Name, plate.Size = "Run", v3(8, 0.4, (b - a).Magnitude + 0.5)
		plate.CFrame = CFrame.lookAt((a + b) / 2, b) * CFrame.new(0, -0.2, 0)
		plate.Anchored, plate.CanTouch, plate.CastShadow, plate.Transparency = true, false, false, 1
		plate.Material = Enum.Material.Sand
		plate.Parent = model
		first = first or plate
		if (a.Y - b.Y) / ((a - b) * FLAT).Magnitude < 0.2 then say("  %s: flat at plate %d", id, index) end
	end
	local dir = (points[1] - points[0]).Unit
	local right = way.Unit:Cross(Vector3.yAxis)
	copy("dn_board", model, "ride_board", CFrame.fromMatrix(points[0]:Lerp(points[1], 0.75), right, right:Cross(dir).Unit, -dir), true)
	-- two more stand in the sand beside the start, lights mark both ends
	local yaw = CFrame.lookAlong(Vector3.zero, way.Unit)
	local start, goal = v3(x0, 0, z0), v3(x1, 0, z1)
	for number, off in { -6.3, -8.1 } do
		local p = start + side * off + way.Unit * (number * 0.5)
		copy("dn_board", model, "board_up", CFrame.new(ground(p.X, p.Z) + v3(0, 2.3, 0)) * yaw * CFrame.Angles(math.rad(80 + number * 4), 0, math.rad(number * 5 - 7)), true)
	end
	for _, p in { start + side * 6.5, goal + side * 6.5 } do
		copy("dn_lantern", model, "dn_lantern", CFrame.new((ground(p.X, p.Z))) * yaw)
	end
	say("%s: %d plates, from %.0f to %.0f, sideways at most %.1f", id, count, points[0].Y, points[count].Y, skew)
	finish(model, first, "Slide", { MaxSpeed = 46 })
end
surf("LongRun", -95, -100, -58, -23)
surf("BowlRun", -81, -108.9, -19, -86.4)

-- 4 The sail car: a round over the salt road, back beside where it started ----------------------------------------------
do
	local model = Kit.model(folder, "SailCar")
	local home = CFrame.new(O + v3(32, 0, 162)) * CFrame.Angles(0, math.rad(-60), 0)
	local y0 = ground(32, 162, -10)
	home += v3(0, y0.Y, 0)
	local SEAT = v3(0, 4.4, 1.9) -- the root of whoever sits in it
	copy("dn_sail_car", model, "zip_harness", home)
	local way = { { 32, 162 }, { 38, 158.6 }, { 45, 154 }, { 54, 149 }, { 62, 146 }, { 70, 144.2 }, { 80, 141 }, { 90, 138.6 }, { 96, 138.8 }, { 99.5, 141.2 }, { 97, 144 },
		{ 89, 144.2 }, { 80, 144 }, { 71, 145.6 }, { 63, 148 }, { 54, 152 }, { 46, 156 }, { 40, 157.6 }, { 33, 156 }, { 27, 156.4 }, { 23.5, 159.5 }, { 23.5, 163.5 }, { 27, 165 }, { 32, 162 } }
	local smooth: { Vector3 } = {}
	for index = 1, #way - 1 do
		local p = function(k: number) local q = way[math.clamp(k, 1, #way)] return v3(q[1], 0, q[2]) end
		local a, b, c, d = p(index - 1), p(index), p(index + 1), p(index + 2)
		for step = 0, 1 do
			local t = step / 2
			table.insert(smooth, 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t))
		end
	end
	table.insert(smooth, v3(32, 0, 162))
	local list, deep, close = {}, 0, math.huge
	for index, p in smooth do
		local q = smooth[math.min(index + 1, #smooth)] - smooth[math.max(index - 1, 1)]
		local here = CFrame.lookAlong(O + p, q)
		if index == 1 or index == #smooth then here = CFrame.new(O + p) * home.Rotation end
		local y = -math.huge
		for _, spot in { v3(0, 0, 0), v3(3.5, 0, 3), v3(-3.5, 0, 3), v3(0, 0, -5) } do
			local foot = here * spot - O
			y = math.max(y, ground(foot.X, foot.Z, -14).Y)
		end
		deep = math.max(deep, LAKE - y)
		table.insert(list, here * (v3(0, math.max(y - 0.25, LAKE - 0.5), 0) + SEAT))
		for _, one in quarters:GetDescendants() do
			if one:IsA("Model") and one.Name ~= "dn_sail_car" and one.Name ~= "dn_salt_crust" then
				local gap = ((one:GetPivot().Position - O - p) * FLAT).Magnitude
				if gap < 8 then say("  SailCar: %s %.1f beside %d, %d", one.Name, gap, p.X, p.Z) end
			end
		end
	end
	local pad = Kit.carrier(model, "Pad", home * CFrame.new(-5.2, 0.1, 1.9), v3(3.4, 0.5, 4))
	stops(pad, list)
	local exit = Instance.new("Attachment")
	exit.Name = "RideExit"
	exit.Parent = pad
	local beside = home * v3(-6, 0, 8.5) - O
	exit.WorldPosition = ground(beside.X, beside.Z, -14) + v3(0, 3.2, 0)
	say("SailCar: %d stops, deepest water under it %.1f", #list, math.max(deep, 0))
	finish(model, pad, "ZipLine", { MaxSpeed = 30, Seated = true, Hang = -SEAT })
	for _, one in quarters:GetDescendants() do if one.Name == "dn_sail_car" then one:Destroy() break end end
end

-- 5 Updrafts: warm air with dust out of a crack in the ground --------------------------------------------------------------
local function updraft(id: string, x: number, z: number, from: number, ex: number, ez: number)
	local model = Kit.model(folder, id)
	local foot, edge = ground(x, z, from), ground(ex, ez, 120)
	local pad = Kit.carrier(model, "Pad", CFrame.new(foot + v3(0, 0.1, 0)), v3(5, 0.5, 5))
	local exit = Instance.new("Attachment")
	exit.Name = "LiftExit"
	exit.Parent = pad
	exit.WorldPosition = edge
	local height = edge.Y - foot.Y + 1
	local dust = Instance.new("ParticleEmitter")
	dust.Name = "Dust"
	dust.Texture = "rbxasset://textures/particles/smoke_main.dds"
	local speed = 16
	dust.Rate, dust.Speed = 18, NumberRange.new(speed * 0.8, speed * 1.2)
	dust.Lifetime = NumberRange.new(height / speed * 0.5, height / speed * 0.9)
	dust.EmissionDirection, dust.SpreadAngle = Enum.NormalId.Top, Vector2.new(3, 3)
	dust.RotSpeed, dust.Rotation = NumberRange.new(-60, 60), NumberRange.new(0, 360)
	dust.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.5), NumberSequenceKeypoint.new(1, 5.5) })
	dust.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.12, 0.45), NumberSequenceKeypoint.new(1, 1) })
	dust.Color, dust.LightInfluence = ColorSequence.new(Color3.fromRGB(255, 226, 206)), 0.6
	dust.Parent = pad
	local grains = dust:Clone()
	grains.Name = "Grains"
	grains.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	grains.Rate = 30
	grains.Size = NumberSequence.new(0.32)
	grains.Transparency = NumberSequence.new(0.1)
	grains.SpreadAngle = Vector2.new(5, 5)
	grains.Parent = pad
	local hop = ((edge - foot) * FLAT).Magnitude
	local clear = workspace:Spherecast(foot + v3(0, 5, 0), 2.2, v3(0, height - 2, 0), params)
	say("%s: %.0f up, hop %.0f, %s", id, height, hop, if clear then "hits " .. clear.Instance.Name .. " at " .. tostring(clear.Position - O) else "free")
	finish(model, pad, "BubbleLift", { Height = height, Speed = if height > 50 then 20 else 15, Updraft = true })
end
updraft("HumDraft", -86.5, -140.5, 30, -98, -140)
updraft("CanyonDraft", 114, -77.5, 10, 95, -78)

folder.Parent = world
if before then before:Destroy() end
for _, warning in context.warnings do say("! %s", warning) end
return table.concat(out, "\n")
