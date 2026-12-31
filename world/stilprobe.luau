--!strict
-- Style sample (docs/STIL.md): 150 x 150 studs of a believable alien highland on the test stage. Never saved with the place.

local Kit = require(script.Parent.Kit)
local Landforms = require(script.Parent.Landforms)
local Models = require(script.Parent.Models)

local v3 = Vector3.new
local rgb = Color3.fromRGB
local M = Enum.Material

local Sample = {}

local ORIGIN = v3(-3000, 0, -3000)
local FAR = 1e4
Sample.water = { { x1 = -60, x2 = 60, z1 = -60, z2 = 52, top = 0 }, { x1 = -80, x2 = 80, z1 = 52, z2 = 240, top = -4 } }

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
			{ kind = "canyon", points = { v3(6, -9, -30), v3(2, -7, -8), v3(-10, -5, 24), v3(-14, -8, 52), v3(4, -10, 86), v3(-6, -11, 130), v3(16, -13, 240) }, width = 13, edge = 15 },
		},
		slots = {
			ground = look(40, M.Grass, 12, rgb(104, 118, 58)),
			dry = look(41, M.Grass, 12, rgb(146, 134, 74)),
			moss = look(42, M.LeafyGrass, 10, rgb(74, 92, 50)),
			slope = look(43, M.Sandstone, 16, rgb(158, 116, 74)),
			band = look(44, M.Slate, 14, rgb(92, 76, 66)),
			earth = look(45, M.Ground, 9, rgb(108, 88, 68)),
			bed = look(46, M.Mud, 9, rgb(122, 112, 98)),
		},
		zones = {
			{ slot = "dry", x = -110, z = 80, rx = 70, rz = 60, edge = 22 },
			{ slot = "dry", x = 120, z = 100, rx = 60, rz = 60, edge = 20 },
			{ slot = "moss", x = 0, z = -24, rx = 60, rz = 22, edge = 16 },
			{ slot = "moss", x = -40, z = 40, rx = 20, rz = 14, edge = 12 },
			{ slot = "earth", x = 60, z = 34, rx = 24, rz = 21, edge = 9 },
			{ slot = "earth", below = 3 },
			{ slot = "bed", below = 0.5 },
		},
		solids = Landforms.solids({
			{ kind = "mesa", x = -6, z = -84, rx = 66, rz = 34, foot = -6, top = 46, layer = 17, step = 4, lobes = 0.42 },
			{ kind = "mesa", x = 78, z = -58, rx = 34, rz = 26, foot = -4, top = 28, layer = 16, step = 5, lobes = 0.5 },
			{ kind = "mesa", x = -88, z = -40, rx = 26, rz = 22, foot = 0, top = 24, layer = 14, step = 4, lobes = 0.5 },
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
	return Kit.stats(context)
end

-- All pieces of one model (<name>, <name>_wood, <name>_leaves, ...) at one place.
local PIECES = { "", "_wood", "_leaves", "_rock", "_moss", "_metal", "_cloth", "_paint", "_glow", "_water", "_rope" }
local function put(parent: Instance, name: string, at: CFrame, scale: number | Vector3, solid: boolean?): boolean
	local found = false
	for _, piece in PIECES do
		if Models.has(name .. piece) then
			found = true
			local part = Models.put(parent, name .. piece, at, scale, { solid = solid and piece ~= "_leaves" })
			part.Material = (Models.original(name .. piece) :: MeshPart).Material
			if piece == "_glow" then
				part.CastShadow = false
			end
		end
	end
	return found
end
Sample.put = put

local function ground(context: any, x: number, z: number): (Vector3, Vector3)
	return Kit.ground(context, x, z)
end

function Sample.place(context: any, parent: Instance)
	for _, item in Sample.items do
		local at, _ = ground(context, item.x, item.z)
		local y = if item.y then context.origin.Y + item.y else at.Y + (item.lift or 0)
		local frame = CFrame.new(at.X, y, at.Z) * CFrame.Angles(0, math.rad(item.yaw or 0), 0) * CFrame.Angles(math.rad(item.pitch or 0), 0, math.rad(item.roll or 0))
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
						local up = Vector3.yAxis:Lerp(normal, kind[5] or 0.5).Unit
						put(parent, kind[1], Kit.alignUp(at, up, rng:NextNumber(0, math.pi * 2)), scale, false)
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
	emitter("Mist", v3(7, 3, -33), v3(16, 3, 8), {
		Texture = soft, Rate = 16, Lifetime = NumberRange.new(2.5, 4.5), Speed = NumberRange.new(2, 5), SpreadAngle = Vector2.new(50, 50), Acceleration = v3(0, 0.6, 1.2),
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 4), NumberSequenceKeypoint.new(1, 13) }), Color = ColorSequence.new(rgb(232, 240, 240)), LightInfluence = 1,
		Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.25, 0.72), NumberSequenceKeypoint.new(1, 1) }), RotSpeed = NumberRange.new(-12, 12), Rotation = NumberRange.new(0, 360),
	})
	emitter("Spores", v3(-4, 12, 40), v3(120, 20, 110), {
		Texture = "rbxasset://textures/particles/sparkles_main.dds", Rate = 22, Lifetime = NumberRange.new(6, 11), Speed = NumberRange.new(0.3, 1.1), SpreadAngle = Vector2.new(180, 180),
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.3, 0.22), NumberSequenceKeypoint.new(1, 0) }), Color = ColorSequence.new(rgb(96, 240, 220)), LightEmission = 1, LightInfluence = 0,
	})
end

-- What stands where. Filled in as the models arrive.
Sample.items = {} :: { any }
Sample.groups = {} :: { any } -- { x, z, rx, rz?, low?, high?, steep?, kinds = { { name, count, scale?, radius?, lean? } } }
Sample.keep = {} :: { any } -- free circles { x, z, radius }

return Sample
