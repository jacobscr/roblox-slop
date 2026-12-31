--!strict
-- Style sample (docs/STIL.md): 150 x 150 studs of a believable alien highland on the test stage. Never saved with the place.

local Kit = require(script.Parent.Kit)
local Landforms = require(script.Parent.Landforms)
local Models = require(script.Parent.Models)
local Rig = require(script.Parent.Rig)

local v3 = Vector3.new
local rgb = Color3.fromRGB
local M = Enum.Material

local Sample = {}

Sample.leaf = rgb(255, 232, 186) -- takes the blue out of the teal leaves
Sample.stone = rgb(226, 204, 176)
local ORIGIN = v3(-3000, 0, -3000)
local FAR = 1e4
Sample.water = { { x1 = -80, x2 = 80, z1 = -60, z2 = 240, top = 0 } } -- one level, no step in the brook

local function look(slot: number, material: Enum.Material, tile: number, color: Color3): any
	return { slot = slot, material = material, variant = "SP_Stil_" .. material.Name, studsPerTile = tile, color = color }
end

function Sample.build(_options: any): any
	local context = Kit.begin("stilprobe", ORIGIN)
	Kit.terrain(context, {
		base = 5,
		discY = -38,
		seed = 23,
		half = 240,
		top = 200,
		steep = 0.95,
		strata = 11,
		plain = true,
		border = { { x = -FAR, z = -FAR, kind = "None", top = 0 }, { x = FAR, z = -FAR, kind = "None", top = 0 }, { x = FAR, z = FAR, kind = "None", top = 0 }, { x = -FAR, z = FAR, kind = "None", top = 0 } },
		shapes = {
			{ kind = "mound", x = -120, z = 70, rx = 90, rz = 90, height = 46 },
			{ kind = "mound", x = 150, z = 90, rx = 80, rz = 100, height = 38 },
			{ kind = "mound", x = -34, z = 66, rx = 26, rz = 20, height = 5 },
			{ kind = "mound", x = 30, z = 108, rx = 30, rz = 22, height = 6 },
			{ kind = "ridge", points = { v3(-240, 96, -120), v3(-130, 158, -170), v3(-30, 112, -200), v3(90, 172, -190), v3(170, 118, -150), v3(240, 130, -90) }, slope = 1.15, rough = 46, sharp = true },
			{ kind = "plateau", x = 62, z = 34, rx = 34, rz = 32, top = 13, edge = 16 },
			{ kind = "mound", x = 8, z = -30, rx = 22, rz = 17, height = -14 },
			{ kind = "plateau", x = 47, z = 84, rx = 17, rz = 17, top = 8, edge = 14 },
			{ kind = "canyon", points = { v3(9, -10, -56), v3(9, -9, -22), v3(-4, -5, -4), v3(-15, -5, 16), v3(-6, -5, 36), v3(6, -8, 52), v3(8, -9, 70), v3(-10, -9, 90), v3(-14, -11, 118), v3(12, -12, 150), v3(16, -13, 240) }, width = 7, edge = 10 },
		},
		slots = {
			ground = look(40, M.Grass, 12, rgb(104, 118, 58)),
			dry = look(41, M.Grass, 12, rgb(118, 112, 60)),
			moss = look(42, M.LeafyGrass, 10, rgb(74, 92, 50)),
			slope = look(43, M.Sandstone, 16, rgb(150, 118, 84)),
			band = look(44, M.Slate, 14, rgb(92, 76, 66)),
			earth = look(45, M.Ground, 9, rgb(108, 88, 68)),
			bed = look(46, M.Mud, 9, rgb(98, 86, 68)),
			patch = look(47, M.Ground, 10, rgb(128, 112, 74)),
		},
		zones = {
			{ slot = "dry", x = -110, z = 80, rx = 70, rz = 60, edge = 22 },
			{ slot = "dry", x = 120, z = 100, rx = 60, rz = 60, edge = 20 },
			{ slot = "moss", x = 0, z = -24, rx = 60, rz = 22, edge = 16 },
			{ slot = "moss", x = -40, z = 40, rx = 20, rz = 14, edge = 12 },
			{ slot = "earth", x = 60, z = 34, rx = 24, rz = 21, edge = 9 },
			{ slot = "earth", below = 3 },
			{ slot = "patch", x = 98, z = 92, rx = 16, rz = 11, edge = 8 },
			{ slot = "moss", x = 112, z = 64, rx = 20, rz = 14, edge = 10 },
			{ slot = "patch", x = -98, z = 96, rx = 18, rz = 12, edge = 8 },
			{ slot = "moss", x = -92, z = 62, rx = 18, rz = 20, edge = 10 },
			{ slot = "bed", below = 1.3 }, -- wet edge
		},
		solids = Landforms.solids({
			{ kind = "mesa", x = -10, z = -92, rx = 64, rz = 32, foot = -6, top = 45, layer = 50, step = 0, lobes = 0.12 },
			{ kind = "mesa", x = 88, z = -84, rx = 48, rz = 28, foot = -4, top = 31, layer = 34, step = 0, lobes = 0.12 },
			{ kind = "mesa", x = -92, z = -84, rx = 34, rz = 24, foot = 0, top = 30, layer = 30, step = 0, lobes = 0.12 },
		}, 23, { icing = 1.4, band = 7 }),
	} :: any)
	for _, reach in Sample.water do
		local low, high = ORIGIN + v3(reach.x1, -24, reach.z1), ORIGIN + v3(reach.x2, reach.top, reach.z2)
		workspace.Terrain:ReplaceMaterial(Region3.new(low, high), 4, M.Air, M.Water)
	end
	context.ceiling = 180
	local things = Kit.folder(context.container, "Things")
	Sample.place(context, things)
	Sample.scatter(context, things)
	Sample.air(context, things)
	Sample.animals(context, things)
	return Kit.stats(context)
end

-- All pieces of one model (<name>, <name>_wood, <name>_leaves, ...) at one place.
local PIECES = { "", "_wood", "_stalk", "_leaves", "_rock", "_stone", "_moss", "_metal", "_fabric", "_paint", "_glow", "_water", "_rope" }
local function put(parent: Instance, name: string, at: CFrame, scale: number | Vector3, solid: boolean?): boolean
	local found = false
	for _, piece in PIECES do
		if Models.has(name .. piece) then
			found = true
			local part = Models.put(parent, name .. piece, at, scale, { solid = solid and piece ~= "_leaves" })
			part.Material = (Models.original(name .. piece) :: MeshPart).Material
			if piece == "_leaves" then
				part.Color = Sample.leaf
			end
			if part.Material == M.Rock then
				part.Material, part.Color = M.Sandstone, Sample.stone -- the Rock picture is one dark blotch pattern on everything
			end
			local clear = Sample.clear[name]
			if clear then
				part.Transparency = clear
				part.CastShadow = false
			end
			if piece == "_glow" then
				part.CastShadow = false
				local light = Sample.lights[name]
				if light then
					local lamp = Instance.new("PointLight")
					lamp.Color, lamp.Range, lamp.Brightness, lamp.Shadows = if name == "giant" or string.find(name, "^glow") then rgb(96, 240, 220) else rgb(255, 186, 112), light[1], light[2], false
					lamp.Parent = part
				end
			end
		end
	end
	return found
end
Sample.put = put

local function ground(context: any, x: number, z: number): (Vector3, Vector3)
	return Kit.ground(context, x, z)
end

-- Ground under a thing with a footprint: lowest point below it and the slope of the whole patch, so nothing hangs in the air.
local function settle(context: any, x: number, z: number, reach: number): (Vector3, Vector3)
	local at = ground(context, x, z)
	local low = at.Y
	local east, west, south, north = ground(context, x + reach, z), ground(context, x - reach, z), ground(context, x, z + reach), ground(context, x, z - reach)
	for _, point in { east, west, south, north } do
		low = math.min(low, point.Y)
	end
	local normal = (south - north):Cross(east - west)
	return v3(at.X, math.max(low, at.Y - reach * 0.8), at.Z), normal.Unit
end
Sample.settle = settle

local ROCKS = { "^boulder", "^slab", "^rubble", "^scree", "^outcrop", "^crystal", "^log" }
local function isRock(name: string): boolean
	for _, pattern in ROCKS do
		if string.find(name, pattern) then return true end
	end
	return false
end
local function reachOf(name: string, scale: number | Vector3): number
	local widest = 0
	for _, piece in PIECES do
		local source = Models.original(name .. piece)
		if source then widest = math.max(widest, math.min(source.Size.X, source.Size.Z)) end
	end
	return widest * 0.42 * (if type(scale) == "number" then scale else scale.X)
end

local function heightOf(name: string): number
	local source = Models.original(name) or Models.original(name .. "_rock")
	return if source then source.Size.Y else 0
end

function Sample.place(context: any, parent: Instance)
	for _, item in Sample.items do
		local at, up = ground(context, item.x, item.z), Vector3.yAxis
		if item.reach or (not item.y and isRock(item.name)) then
			local normal
			at, normal = settle(context, item.x, item.z, item.reach or reachOf(item.name, item.scale or 1))
			if isRock(item.name) then
				-- leaning with the slope the middle may stay at its own height
				at, up = ground(context, item.x, item.z):Lerp(at, 0.35), Vector3.yAxis:Lerp(normal, 0.85).Unit
			end
		end
		local y = if item.y then context.origin.Y + item.y else at.Y + (item.lift or 0)
		local frame = Kit.alignUp(v3(at.X, y, at.Z), up, math.rad(item.yaw or 0)) * CFrame.Angles(math.rad(item.pitch or 0), 0, math.rad(item.roll or 0))
		if not put(parent, item.name, frame, item.scale or 1, item.solid ~= false) then
			Kit.warn(context, "no model " .. item.name)
		end
	end
end

-- Groups with a reason (bank, tree foot, cliff foot), large ones in the middle, gaps between the groups.
function Sample.scatter(context: any, parent: Instance)
	local rng = Random.new(5)
	local taken: { Vector3 } = {}
	local count = 0
	for _, group in Sample.groups do
		for _, kind in group.kinds do
			if not (Models.has(kind[1]) or Models.has(kind[1] .. "_leaves") or Models.has(kind[1] .. "_wood") or Models.has(kind[1] .. "_rock")) then
				Kit.warn(context, "no plant " .. kind[1])
				continue
			end
			for _ = 1, kind[2] do
				for _ = 1, 6 do
					local far = rng:NextNumber() ^ 0.7
					local angle = rng:NextNumber(0, math.pi * 2)
					local x, z = group.x + math.cos(angle) * far * group.rx, group.z + math.sin(angle) * far * (group.rz or group.rx)
					local at, normal = ground(context, x, z)
					local low, high = group.low or 1.2, group.high or 200
					local y = at.Y - context.origin.Y
					if normal.Y < (group.steep or 0.8) or y < low or y > high then
						continue
					end
					local scale = (kind[3] or 1) * rng:NextNumber(0.75, 1.2) * (1.15 - far * 0.45)
					local own = (kind[4] or 1.6) * scale
					local free = true
					for _, other in taken do
						if (other.X - x) ^ 2 + (other.Y - z) ^ 2 < (own + other.Z) ^ 2 * 0.5 then
							free = false
							break
						end
					end
					for _, circle in Sample.keep do
						if (circle[1] - x) ^ 2 + (circle[2] - z) ^ 2 < (circle[3] + own * 0.5) ^ 2 then
							free = false
						end
					end
					if free then
						table.insert(taken, v3(x, z, own))
						local rock = isRock(kind[1])
						local low, slope = settle(context, x, z, if rock then reachOf(kind[1], scale) else math.min(own * 0.3, 1.6))
						local up = Vector3.yAxis:Lerp(if rock then slope else normal, if rock then 0.85 else kind[5] or 0.5).Unit
						if rock then
							low = at:Lerp(low, 0.35) - up * (if string.find(kind[1], "^boulder") then heightOf(kind[1]) * 0.4 else 0.5) * scale
						end
						put(parent, kind[1], Kit.alignUp(low, up, rng:NextNumber(0, math.pi * 2)), scale, false)
						count += 1
						if count % 60 == 0 then task.wait() end
						break
					end
				end
			end
		end
	end
	Kit.warn(context, "scattered " .. count)
end

-- Animals in the middle of a movement; `t` shifts all of them, for pictures in a row.
function Sample.animals(context: any, parent: Instance, t: number?)
	for index, one in Sample.herd do
		local animal = Rig.build(parent, one.species, one.scale or 1)
		animal.model:SetAttribute("Index", index)
		local at = ground(context, one.x, one.z)
		local y = if one.y then context.origin.Y + one.y else at.Y
		if not one.y then
			local _, normal = settle(context, one.x, one.z, 2.4 * (one.scale or 1))
			local frame = Kit.alignUp(at, Vector3.yAxis:Lerp(normal, 0.9).Unit, math.rad(one.yaw))
			local time = (t or 0) + (one.t or index * 0.37)
			Rig.pose(animal, frame, time, one.moving == true)
			Rig.pose(animal, frame - v3(0, Rig.gap(animal, function(x: number, z: number): number
				return ground(context, x - context.origin.X, z - context.origin.Z).Y
			end), 0), time, one.moving == true)
			continue
		end
		local frame = CFrame.new(at.X, y, at.Z) * CFrame.Angles(0, math.rad(one.yaw), 0) * CFrame.Angles(math.rad(one.pitch or 0), 0, math.rad(one.roll or 0))
		Rig.pose(animal, frame, (t or 0) + (one.t or index * 0.37), one.moving == true)
	end
end

-- Mist at the fall, drifting spores.
function Sample.air(context: any, parent: Instance)
	local function emitter(name: string, at: Vector3, size: Vector3, values: { [string]: any })
		local part = Instance.new("Part")
		part.Name, part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch, part.Transparency = name, true, false, false, false, 1
		part.Size, part.Position = size, context.origin + at
		local particles = Instance.new("ParticleEmitter")
		for key, value in values do (particles :: any)[key] = value end
		particles.Parent = part
		part.Parent = parent
	end
	local soft = "rbxasset://textures/particles/smoke_main.dds"
	-- Falling streaks: the only thing that moves on the curtain itself.
	for index = 1, 9 do
		emitter("Drops", v3(9 + (index - 5) * 1.6, 43 - (index * 5) % 7, -53), v3(1, 0.5, 0.5), {
			Texture = "rbxasset://textures/particles/smoke_main.dds", Rate = 2.3 + (index * 7) % 5 * 0.83, Lifetime = NumberRange.new(1, 1.5), Speed = NumberRange.new(0, 6), EmissionDirection = Enum.NormalId.Back,
			Acceleration = v3(0, -44, 0), Orientation = Enum.ParticleOrientation.VelocityParallel, SpreadAngle = Vector2.new(3, 3), LightInfluence = 1, Squash = NumberSequence.new(-1.8), ZOffset = 1.5,
			Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.6), NumberSequenceKeypoint.new(1, 1.7) }), Color = ColorSequence.new(rgb(236, 244, 242)),
			Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.75), NumberSequenceKeypoint.new(0.7, 0.55), NumberSequenceKeypoint.new(1, 1) }),
		})
	end
	emitter("Mist", v3(9, 2, -49), v3(16, 3, 8), {
		Texture = soft, Rate = 20, Lifetime = NumberRange.new(2.5, 4.5), Speed = NumberRange.new(2, 5), SpreadAngle = Vector2.new(50, 50), Acceleration = v3(0, 0.8, 1.6),
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 4), NumberSequenceKeypoint.new(1, 13) }), Color = ColorSequence.new(rgb(232, 240, 240)), LightInfluence = 1,
		Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.25, 0.8), NumberSequenceKeypoint.new(1, 1) }), RotSpeed = NumberRange.new(-12, 12), Rotation = NumberRange.new(0, 360),
	})
	emitter("Spores", v3(-4, 12, 40), v3(120, 20, 110), {
		Texture = "rbxasset://textures/particles/sparkles_main.dds", Rate = 22, Lifetime = NumberRange.new(6, 11), Speed = NumberRange.new(0.3, 1.1), SpreadAngle = Vector2.new(180, 180),
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.3, 0.22), NumberSequenceKeypoint.new(1, 0) }), Color = ColorSequence.new(rgb(96, 240, 220)), LightEmission = 1, LightInfluence = 0,
	})
end

-- What stands where. Filled in as the models arrive.
Sample.items = {
	-- the cliff: facings side by side, sunk into the terrain behind, uneven in depth and height
	{ name = "cliff_wide", x = -86, z = -58, y = -3, yaw = 194, scale = v3(1.55, 1.3, 1.6) },
	{ name = "cliff_tall", x = -52, z = -55, y = -4, yaw = 174, scale = v3(1.15, 1.3, 1.4) },
	{ name = "cliff_wide", x = -20, z = -58, y = -4, yaw = 190, scale = v3(1.35, 1.72, 1.5) },
	{ name = "cliff_narrow", x = -3, z = -62, y = -4, yaw = 150, scale = v3(1.5, 1.12, 1.6) },
	{ name = "cliff_tall", x = 40, z = -57, y = -4, yaw = 168, scale = v3(1.05, 1.24, 1.4) },
	{ name = "cliff_wide", x = 74, z = -52, y = -3, yaw = 186, scale = v3(1.5, 1.3, 1.5) },
	{ name = "cliff_wide", x = 108, z = -54, y = -2, yaw = 164, scale = v3(1.4, 0.95, 1.4) },
	{ name = "cliff_back", x = -74, z = -58.5, y = -3, yaw = 183, scale = v3(1.05, 1.00, 1) },
	{ name = "cliff_back", x = -36, z = -58.0, y = -3, yaw = 178, scale = v3(1.05, 1.28, 1) },
	{ name = "cliff_back", x = 33, z = -59.0, y = -3, yaw = 183, scale = v3(1.05, 1.00, 1) },
	{ name = "cliff_back", x = 66, z = -57.0, y = -3, yaw = 177, scale = v3(1.05, 0.95, 1) },
	{ name = "cliff_back", x = 98, z = -58.0, y = -3, yaw = 182, scale = v3(1.05, 0.90, 1) },
	{ name = "rock_arch", x = 73, z = -14, yaw = 188, lift = -3, scale = 1.45 },
	{ name = "rock_tower", x = -66, z = -12, yaw = 200, lift = -2, scale = 1.15 },
	{ name = "waterfall_lip", x = 9, z = -56, y = 42.5, yaw = 180, scale = 1.3 },
	{ name = "plunge_stones", x = 9, z = -48, y = -1.5, yaw = 180, scale = 1.2 },
	{ name = "scree_fan", x = -34, z = -42, yaw = 180, lift = -0.6, scale = 1.1 },
	{ name = "scree_fan", x = 56, z = -40, yaw = 165, lift = -0.6 },
	{ name = "river_bank_stones", x = -6, z = -8, y = -0.6, yaw = 60 },
	{ name = "river_bank_stones", x = -8, z = 26, y = -0.6, yaw = 240 },
	{ name = "river_bank_stones", x = 14, z = 56, y = -0.6, yaw = 95 },
	{ name = "river_bank_stones", x = -8, z = 82, y = -0.6, yaw = 290 },
	{ name = "river_bank_stones", x = -4, z = 104, y = -0.6, yaw = 110 },
	{ name = "stepping_stones", x = -13, z = 12, y = -0.7, yaw = 90 },
	{ name = "slab_tilted", x = -44, z = 74, yaw = 30, lift = -0.8 },
	{ name = "outcrop_b", x = 25, z = 24, yaw = 100 },
	{ name = "boulder_medium", x = 33, z = 17, yaw = 200, lift = -2.4 },
	{ name = "outcrop_b", x = -30, z = 106, yaw = 160, lift = -0.6, scale = 1.5 },
	{ name = "rubble_cluster", x = -24, z = 109, yaw = 60 },
	-- the falling water breaks on these
	{ name = "boulder_small", x = 3.4, z = -50.2, y = 0.1, yaw = 25, scale = 0.62 },
	{ name = "boulder_small", x = 7.8, z = -49.2, y = -0.4, yaw = 160, scale = 0.5 },
	{ name = "boulder_small", x = 14.8, z = -50.4, y = 0.2, yaw = 280, scale = 0.72 },
	{ name = "slab_tilted", x = 71, z = 64, yaw = 238, lift = -1.6, scale = 0.95 },
	{ name = "boulder_small", x = 62.5, z = 69, yaw = 70, lift = -1.2, scale = 0.7 },
	{ name = "rubble_cluster", x = 66, z = 73, yaw = 20, scale = 0.8 },
	-- rock breaking out of the slopes
	{ name = "outcrop_a", x = 88, z = 72, yaw = 250, scale = 1.2 },
	{ name = "outcrop_b", x = 97, z = 88, yaw = 230, scale = 1.3 },
	{ name = "outcrop_a", x = 116, z = 96, yaw = 262, scale = 1.5 },
	{ name = "outcrop_b", x = 82, z = 106, yaw = 280 },
	{ name = "outcrop_a", x = -84, z = 74, yaw = 100, scale = 1.4 },
	{ name = "outcrop_b", x = -70, z = 92, yaw = 80, scale = 1.2 },
	{ name = "outcrop_a", x = -106, z = 48, yaw = 70, scale = 1.6 },
	{ name = "boulder_small", x = -5, z = 55, yaw = 40, lift = -1.7, scale = 1 },
	{ name = "boulder_small", x = -8, z = 67, yaw = 140, lift = -1.4, scale = 0.8 },
	{ name = "boulder_small", x = 21, z = 56, yaw = 240, lift = -1.7, scale = 0.9 },
	{ name = "boulder_small", x = 20.5, z = 67, yaw = 300, lift = -1.8, scale = 1.1 },
	{ name = "crystal_medium", x = -40, z = -30, yaw = 170, lift = -0.4 },
	{ name = "crystal_small", x = -52, z = 44, yaw = 200, lift = -0.3 },
	{ name = "giant", x = -40, z = 22, yaw = 200, scale = 1 },
	{ name = "root_arch", x = -46, z = 62, yaw = 12, lift = -1.6, scale = 1, reach = 7 },
	{ name = "log", x = 72, z = 112, yaw = 30, lift = -0.4 },
	{ name = "log", x = -66, z = -18, yaw = 110, lift = -0.5, scale = 0.8 },
	{ name = "landing_field", x = 47, z = 84, y = 8.05, yaw = 20 },
	{ name = "rocket", x = 47, z = 84, y = 8.5, yaw = 140 },
	{ name = "footbridge", x = 7, z = 61, y = 3.4, yaw = 90 },
	{ name = "signpost", x = 22, z = 49, yaw = 170 },
	{ name = "rope_fence", x = 35.00, z = 45.00, yaw = 280 },
	{ name = "rope_fence", x = 34.31, z = 41.11, yaw = 276 },
	{ name = "rope_fence", x = 33.90, z = 37.18, yaw = 272 },
	{ name = "rope_fence", x = 33.76, z = 33.23, yaw = 268 },
	{ name = "rope_fence", x = 33.90, z = 29.29, yaw = 262 },
	{ name = "rope_fence", x = 34.45, z = 25.37, yaw = 256 },
	{ name = "solar_panel", x = 84, z = 26, yaw = 160 },
	{ name = "folding_chair", x = 56, z = 30, yaw = 160 },
	{ name = "folding_chair", x = 52, z = 28, yaw = 210 },
	{ name = "fall_back", x = 9, z = -56, y = 0.6, yaw = 180, solid = false },
	{ name = "fall_front", x = 9, z = -56, y = 0.6, yaw = 180, solid = false },
	{ name = "foam", x = 9, z = -56, y = 0.15, yaw = 180, solid = false },
	{ name = "shore", x = 0, z = 0, y = 0.05, solid = false },
	{ name = "boulder_small", x = 5.2, z = -57, y = 42.4, yaw = 30, scale = 0.6 },
	{ name = "boulder_small", x = 13.4, z = -56.5, y = 42, yaw = 200, scale = 0.75 },
	-- outpost on the terrace, open side to the brook
	{ name = "shelter", x = 66, z = 24, yaw = 138 },
	{ name = "mast", x = 84, z = 10, yaw = 20 },
	{ name = "workbench", x = 49, z = 16, yaw = 160 },
	{ name = "field_lamp", x = 45, z = 33, yaw = 70 },
	{ name = "crate_case", x = 53, z = 39, yaw = 20 },
	{ name = "crate_case", x = 56.5, z = 41.5, yaw = 68 },
	{ name = "crate_frame", x = 50, z = 43, yaw = -14 },
	{ name = "fuel_drum", x = 80, z = 36, yaw = 200 },
	{ name = "fuel_drum", x = 83, z = 34, yaw = 150 },
} :: { any }
Sample.groups = {
	-- woods: tall ones first, then the layer below
	{ x = -66, z = 14, rx = 30, rz = 34, kinds = { { "tree_moss", 1, 1.05, 11, 0 }, { "tree_moss_olive", 1, 1.05, 11, 0 }, { "tree_highland", 2, 1.05, 8, 0 }, { "tree_highland_olive", 2, 1.05, 9, 0 }, { "tree_highland_young", 5, 1.2, 4, 0.1 }, { "tree_moss_young", 3, 1.2, 4, 0.1 }, { "bush_broad", 10, 1, 3 }, { "fern", 22, 0.9, 2 }, { "ground_creeper", 14, 1, 2 }, { "grass_sedge", 16, 0.8, 1.6 } } },
	{ x = 30, z = -20, rx = 18, rz = 13, kinds = { { "tree_highland", 2, 0.9, 8, 0 }, { "tree_moss_young", 3, 1.2, 4, 0.1 }, { "bush_broad", 7, 0.9, 3 }, { "fern", 12, 0.9, 2 }, { "grass_sedge", 10, 0.8, 1.6 } } },
	{ x = 104, z = 24, rx = 26, rz = 34, kinds = { { "tree_moss_olive", 1, 1.1, 11, 0 }, { "tree_highland", 2, 1.1, 8, 0 }, { "tree_highland_olive", 2, 1.1, 9, 0 }, { "tree_rust", 3, 0.9, 7, 0 }, { "bush_cane", 8, 1, 3 }, { "bush_broad", 6, 1, 3 }, { "fern", 12, 0.9, 2 } } },
	{ x = 82, z = 88, rx = 24, rz = 26, kinds = { { "tree_rust", 4, 0.85, 7, 0 }, { "tree_rust_young", 5, 1, 4, 0.1 }, { "bush_cane", 6, 0.9, 3 }, { "ground_spiky", 9, 0.8, 1.8 }, { "ground_rosette", 9, 0.8, 1.8 }, { "grass_tall", 26, 0.8, 1.4 }, { "grass_tussock", 26, 0.8, 1.6 } } },
	{ x = -44, z = 92, rx = 20, rz = 22, kinds = { { "tree_rust", 1, 0.9, 7, 0 }, { "bush_dry", 6, 0.9, 3 }, { "tree_rust_young", 2, 0.9, 4 }, { "grass_tall", 26, 0.8, 1.4 }, { "grass_tussock", 24, 0.8, 1.6 }, { "flower_umbel", 9, 0.8, 1.5 } } },
	{ x = -24, z = 44, rx = 15, rz = 16, kinds = { { "flower_nod", 14, 0.8, 1.2 }, { "flower_umbel", 6, 0.8, 1.5 }, { "grass_meadow", 34, 0.8, 1.4 }, { "bush_dry", 3, 0.8, 3 }, { "ground_rosette", 5, 0.7, 1.8 } } },
	{ x = 24, z = 40, rx = 13, rz = 24, kinds = { { "grass_meadow", 40, 0.8, 1.4 }, { "flower_nod", 12, 0.8, 1.2 }, { "ground_rosette", 7, 0.7, 1.8 }, { "bush_cane", 3, 0.8, 3 }, { "ground_spiky", 4, 0.7, 1.8 } } },
	-- foot of the cliff, damp
	{ x = -36, z = -34, rx = 40, rz = 8, kinds = { { "bush_broad", 12, 0.9, 3 }, { "fern", 26, 0.9, 1.8 }, { "ground_creeper", 14, 1, 2 }, { "tree_highland_young", 4, 1.1, 4 } } },
	{ x = 78, z = -26, rx = 32, rz = 9, kinds = { { "bush_broad", 8, 0.9, 3 }, { "bush_cane", 6, 0.9, 3 }, { "fern", 16, 0.9, 1.8 }, { "tree_highland", 2, 0.8, 7 } } },
	-- top of the cliff and the slopes far off
	{ x = -14, z = -84, rx = 58, rz = 22, low = 25, kinds = { { "tree_highland", 4, 0.85, 7, 0 }, { "tree_highland_olive", 5, 0.85, 8, 0 }, { "tree_moss_young", 6, 1.2, 4 }, { "bush_dry", 10, 1, 3 }, { "grass_tall", 14, 1, 1.5 } } },
	{ x = 84, z = -80, rx = 40, rz = 18, low = 18, kinds = { { "tree_highland", 5, 0.8, 7, 0 }, { "bush_dry", 8, 1, 3 } } },
	{ x = -130, z = 40, rx = 44, rz = 60, steep = 0.6, kinds = { { "tree_highland", 6, 1.1, 9, 0 }, { "tree_highland_olive", 6, 1.1, 10, 0 }, { "tree_moss", 4, 1.1, 12, 0 }, { "tree_rust", 5, 1, 7, 0 }, { "bush_dry", 16, 1.2, 4 } } },
	{ x = 150, z = 70, rx = 44, rz = 70, steep = 0.6, kinds = { { "tree_highland", 4, 1.1, 9, 0 }, { "tree_highland_olive", 6, 1.1, 10, 0 }, { "tree_rust", 12, 1, 7, 0 }, { "bush_dry", 16, 1.2, 4 }, { "bush_cane", 10, 1.2, 4 } } },
	-- banks
	{ x = -22, z = 14, rx = 9, rz = 26, low = 0.3, high = 3.6, steep = 0.5, kinds = { { "reeds", 16, 0.8, 1.4, 0 }, { "grass_sedge", 14, 0.7, 1.5 } } },
	{ x = 2, z = 14, rx = 9, rz = 30, low = 0.3, high = 3.6, steep = 0.5, kinds = { { "reeds", 14, 0.8, 1.4, 0 }, { "grass_sedge", 14, 0.7, 1.5 } } },
	{ x = -6, z = 78, rx = 16, rz = 30, low = 0.4, high = 4, steep = 0.5, kinds = { { "reeds", 26, 0.8, 1.4, 0 }, { "grass_sedge", 20, 0.7, 1.5 } } },
	{ x = -30, z = 78, rx = 20, rz = 24, kinds = { { "grass_meadow", 90, 0.9, 1.1 }, { "grass_tall", 24, 0.8, 1.3 }, { "flower_nod", 16, 0.8, 1.1 }, { "fern", 10, 0.8, 1.8 } } },
	{ x = 30, z = 66, rx = 22, rz = 20, kinds = { { "grass_meadow", 90, 0.9, 1.1 }, { "grass_tussock", 40, 0.9, 1.2 }, { "flower_nod", 12, 0.8, 1.1 }, { "ground_rosette", 8, 0.7, 1.8 } } },
	-- glow by night
	{ x = -36, z = 30, rx = 20, rz = 18, kinds = { { "glow_reed", 16, 1, 1.3 } } },
	{ x = -10, z = 88, rx = 26, rz = 24, kinds = { { "glow_reed", 14, 1, 1.3 } } },
	{ x = 26, z = -10, rx = 22, rz = 20, kinds = { { "glow_reed", 12, 1, 1.3 } } },
	{ x = 64, z = 98, rx = 22, rz = 18, kinds = { { "glow_reed", 8, 1, 1.3 } } },
	{ x = 30, z = 98, rx = 26, rz = 16, kinds = { { "grass_meadow", 80, 0.9, 1.1 }, { "grass_tussock", 40, 0.9, 1.2 }, { "flower_nod", 14, 0.8, 1.1 }, { "bush_dry", 4, 0.8, 3 }, { "ground_spiky", 5, 0.8, 1.8 } } },
	{ x = 70, z = 78, rx = 16, rz = 18, kinds = { { "grass_meadow", 40, 0.9, 1.1 }, { "bush_cane", 5, 0.8, 3 }, { "flower_umbel", 6, 0.8, 1.5 } } },
	-- slopes: thickets with bare ground between them
	{ x = 94, z = 62, rx = 11, rz = 10, steep = 0.6, kinds = { { "tree_rust", 2, 0.8, 6, 0 }, { "bush_cane", 6, 1, 2.6 }, { "bush_broad", 5, 1, 2.6 }, { "grass_tall", 20, 1, 1.2 }, { "ground_spiky", 6, 1, 1.8 } } },
	{ x = 106, z = 82, rx = 13, rz = 9, steep = 0.6, kinds = { { "bush_dry", 8, 1.1, 2.6 }, { "grass_tussock", 34, 1.1, 1.3 }, { "flower_umbel", 12, 1, 1.4 }, { "tree_rust_young", 4, 1.2, 3 } } },
	{ x = 88, z = 98, rx = 10, rz = 8, steep = 0.6, kinds = { { "bush_cane", 6, 1, 2.6 }, { "grass_tall", 22, 1, 1.2 }, { "fern", 8, 1, 1.8 } } },
	{ x = 122, z = 74, rx = 17, rz = 15, steep = 0.5, kinds = { { "tree_rust", 3, 0.9, 6, 0 }, { "tree_highland_olive", 1, 0.9, 9, 0 }, { "bush_dry", 10, 1.2, 2.8 }, { "bush_cane", 8, 1.1, 2.8 }, { "grass_tussock", 40, 1.2, 1.4 }, { "ground_spiky", 10, 1.1, 1.8 } } },
	{ x = 118, z = 106, rx = 18, rz = 14, steep = 0.5, kinds = { { "tree_rust", 2, 0.8, 6, 0 }, { "bush_dry", 10, 1.2, 2.8 }, { "grass_tall", 34, 1.2, 1.4 }, { "bush_cane", 8, 1.1, 2.8 } } },
	{ x = -80, z = 84, rx = 14, rz = 12, steep = 0.6, kinds = { { "bush_dry", 8, 1.1, 2.6 }, { "grass_tussock", 34, 1.1, 1.3 }, { "bush_cane", 6, 1, 2.6 }, { "tree_rust_young", 3, 1.2, 3 } } },
	{ x = -96, z = 56, rx = 14, rz = 14, steep = 0.6, kinds = { { "tree_moss_young", 4, 1.2, 4, 0 }, { "bush_broad", 8, 1.1, 2.8 }, { "fern", 16, 1, 1.8 }, { "grass_tall", 20, 1, 1.2 } } },
	-- pebbles across the water's edge
	{ x = -14, z = 20, rx = 20, rz = 60, low = -0.7, high = 0.7, steep = 0.3, kinds = { { "rubble_cluster", 26, 0.4, 1.6 }, { "boulder_small", 16, 0.4, 1.6 } } },
	{ x = 4, z = 84, rx = 26, rz = 50, low = -0.7, high = 0.7, steep = 0.3, kinds = { { "rubble_cluster", 30, 0.4, 1.6 }, { "boulder_small", 18, 0.4, 1.6 } } },
	-- loose stones, thickest at the foot of the rock
	{ x = -20, z = -40, rx = 60, rz = 7, kinds = { { "boulder_small", 12, 1, 2.4 }, { "rubble_cluster", 9, 1, 3 }, { "boulder_medium", 4, 0.9, 5 } } },
	{ x = 70, z = -34, rx = 40, rz = 8, kinds = { { "boulder_small", 9, 1, 2.4 }, { "rubble_cluster", 6, 1, 3 }, { "boulder_medium", 3, 0.9, 5 } } },
	{ x = 0, z = 50, rx = 90, rz = 70, kinds = { { "boulder_small", 16, 0.8, 2.4 } } },
	-- thin cover between the groups
	{ x = 0, z = 40, rx = 110, rz = 85, steep = 0.75, kinds = { { "grass_meadow", 150, 0.8, 1.3 }, { "grass_tussock", 90, 0.8, 1.3 }, { "ground_creeper", 30, 0.8, 2 }, { "bush_dry", 12, 0.8, 3 } } },
} :: { any } -- { x, z, rx, rz?, low?, high?, steep?, kinds = { { name, count, scale?, radius?, lean? } } }
Sample.herd = {
	{ species = "ridgeback", x = 21, z = 81, yaw = 142, scale = 1.15, moving = true, t = 0.35 },
	{ species = "hopper", x = 30, z = 60, yaw = 150, scale = 1.15 },
	{ species = "hopper", x = 35, z = 57, yaw = 215, scale = 0.9, t = 3 },
	{ species = "hopper", x = 25, z = 55, yaw = 120, scale = 1, t = 5 },
	{ species = "hopper", x = -13, z = 84, yaw = 250, scale = 1.1, t = 1 },
	{ species = "glider", x = 1, z = 64, y = 14, yaw = 215, roll = 14, moving = true },
	{ species = "glider", x = 12, z = 40, y = 19, yaw = 200, roll = -10, moving = true, t = 0.9 },
	{ species = "glider", x = -14, z = 20, y = 24, yaw = 240, roll = 8, moving = true, t = 1.6 },
} :: { any }
Sample.clear = { shore = 0.62, fall_back = 0.22, fall_front = 0.45, foam = 0.35 } :: { [string]: number }
Sample.lights = { rocket = { 16, 1 }, landing_field = { 20, 0.8 }, shelter = { 20, 0.8 }, field_lamp = { 34, 1.8 }, mast = { 14, 1 }, workbench = { 8, 0.6 }, giant = { 16, 0.5 } } :: { [string]: { number } }
Sample.keep = { { 19, 79, 8 }, { 30, 60, 4 }, { 35, 57, 3 }, { 25, 55, 3 }, { -13, 84, 4 }, { 30, 68, 3 }, { 66, 24, 15 }, { 50, 32, 13 }, { 82, 26, 9 }, { 34, 40, 5 }, { 24, 52, 5 }, { -40, 22, 7 }, { -46, 62, 8 }, { 72, 112, 8 }, { 47, 84, 16 }, { 7, 61, 6 }, { 22, 49, 4 }, { 26, 24, 8 }, { 33, 17, 5 }, { 41, -14, 13 }, { 105, -14, 12 }, { -66, -12, 13 }, { -44, 74, 7 }, { -30, 106, 10 }, { 68, 66, 5 }, { -8, 61, 4 } } :: { any } -- free circles { x, z, radius }

return Sample
