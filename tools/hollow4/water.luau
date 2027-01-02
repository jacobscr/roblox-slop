-- Crystal Hollow: the fall over the rim of the geode into the Mirror Pool, the fall of the brook into the Deep Cut, the glowing mist at
-- its mouth, and the floor nobody sees in the pool (its northern half has no bottom, docs/REZEPTE.md, mirror).
-- Run: python tools/sync.py --run tools/hollow4/water.luau
local Models = require(game.ServerStorage.StarPalsWorld.Models:Clone())
local world = workspace.World.glimmer_hollow
local old = world:FindFirstChild("Falls") if old then old:Destroy() end
local folder = Instance.new("Folder") folder.Name = "Falls" folder.Parent = world
local STREAKS, SMOKE = "rbxassetid://73779657128343", "rbxasset://textures/particles/smoke_main.dds"
local CLEAR = { water_core = 0.25, water_veil = 0.6, water_foam = 0.3 }
local origin, v, rgb = Vector3.new(0, 0, 3000), Vector3.new, Color3.fromRGB
local function steps(list) local p = {} for i, one in list do p[i] = NumberSequenceKeypoint.new(one[1], one[2]) end return NumberSequence.new(p) end
local function ghost(name: string, size: Vector3, at: Vector3): Part
	local part = Instance.new("Part")
	part.Name, part.Anchored, part.Transparency, part.Size, part.Position = name, true, 1, size, origin + at
	part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow = false, false, false, false
	part.Parent = folder
	return part
end
local function fall(lip: Vector3, turn: number, wide: number, drop: number, run: number) -- turn: 0 falls to the north, 180 to the south
	local frame = CFrame.new(origin + lip) * CFrame.Angles(0, math.rad(turn), 0)
	local function water(name: string, at: Vector3, yaw: number, scale: Vector3)
		local part = Models.put(folder, name, frame * CFrame.new(at) * CFrame.Angles(0, math.rad(yaw), 0), scale, { shadow = false })
		part.Transparency, part.DoubleSided, part.Name, part.Color = CLEAR[name], true, name, rgb(176, 226, 232)
	end
	local n = math.max(2, math.round(wide / 2.5))
	for i = 1, n do
		local s = (i - (n + 1) / 2) / n
		water("water_core", v(s * wide, -math.abs(s) * 0.8, (i % 2) * 0.5), -s * 14, v(0.8 + i % 2 * 0.15, drop / 17.9, run / 7))
	end
	for s = -1, 1, 2 do water("water_veil", v(s * wide * 0.56, -0.7, 0.4), -s * 7, v(0.85, drop / 17.9, run / 7)) end
	water("water_foam", v(0, -drop + 0.15, -run - 0.6), 0, v(wide / 8.5, 1, 0.9))
	local holder = ghost("Run", Vector3.one, lip)
	for i = 1, n + 1 do
		local x = ((i - 0.5) / (n + 1) - 0.5) * wide
		local a, b = Instance.new("Attachment"), Instance.new("Attachment")
		a.Parent, b.Parent = holder, holder
		local out, down = frame:VectorToWorldSpace(v(0, -0.2, -1).Unit), frame:VectorToWorldSpace(v(0, -1, -0.1).Unit)
		local side = frame:VectorToWorldSpace(v(1, 0.02, 0))
		a.WorldCFrame = CFrame.fromMatrix(frame * v(x, 0.2, -0.6), out, out:Cross(side).Unit)
		b.WorldCFrame = CFrame.fromMatrix(frame * v(x + 0.3, -drop, -run - 0.4), down, down:Cross(side).Unit)
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1, beam.CurveSize0, beam.CurveSize1 = a, b, run * 0.7, drop * 0.3
		beam.FaceCamera, beam.Segments, beam.Width0, beam.Width1 = true, 10, 1.4, 2.4
		beam.Texture, beam.TextureMode, beam.TextureLength, beam.TextureSpeed = STREAKS, Enum.TextureMode.Wrap, 12 + i % 4 * 2, 1.3
		beam.LightInfluence, beam.LightEmission, beam.Brightness, beam.Color = 0.8, 0.2, 1.3, ColorSequence.new(rgb(206, 244, 248))
		beam.Transparency = steps({ { 0, 1 }, { 0.1, 0.05 }, { 0.9, 0.05 }, { 1, 0.9 } })
		beam.ZOffset = i * 0.05
		beam.Parent = holder
	end
	local puff = Instance.new("ParticleEmitter")
	puff.Texture, puff.Rate, puff.EmissionDirection, puff.Shape = SMOKE, 10, Enum.NormalId.Top, Enum.ParticleEmitterShape.Box
	puff.LightInfluence, puff.Color = 0.8, ColorSequence.new(rgb(196, 232, 238))
	puff.Lifetime, puff.Speed, puff.SpreadAngle = NumberRange.new(2, 4), NumberRange.new(1.5, 5), Vector2.new(55, 55)
	puff.Size, puff.Transparency = steps({ { 0, 1.8 }, { 1, 6 } }), steps({ { 0, 1 }, { 0.2, 0.8 }, { 1, 1 } })
	puff.Parent = ghost("Spray", v(wide, 0.5, 3), (frame * v(0, -drop + 0.4, -run - 0.6)) - origin)
end
fall(v(57, 46.6, -12.5), 180, 9, 40.6, 7.5)
local sheet = ghost("Sheet", v(9, 0.3, 12), v(57, 46.5, -17.5)) -- the beck runs over the last block
sheet.Transparency, sheet.Material, sheet.Color = 0.35, Enum.Material.Glass, rgb(70, 128, 142)
fall(v(121.5, 3.4, 18), -90, 5, 21, 5)
-- glowing mist where the cut opens to the sea of clouds: the last of the brook
for _, one in { { 158, -40, 128, 26 }, { 176, -41, 152, 34 }, { 194, -44, 176, 40 } } do
	local cloud = Instance.new("ParticleEmitter")
	cloud.Texture, cloud.Rate, cloud.EmissionDirection, cloud.Shape = SMOKE, 2.4, Enum.NormalId.Top, Enum.ParticleEmitterShape.Box
	cloud.LightInfluence, cloud.LightEmission, cloud.Color = 0.35, 0.25, ColorSequence.new(rgb(96, 190, 200))
	cloud.Lifetime, cloud.Speed, cloud.SpreadAngle, cloud.Rotation, cloud.RotSpeed = NumberRange.new(9, 14), NumberRange.new(0.3, 1), Vector2.new(80, 80), NumberRange.new(0, 360), NumberRange.new(-5, 5)
	cloud.Size, cloud.Transparency = steps({ { 0, 9 }, { 1, 17 } }), steps({ { 0, 1 }, { 0.3, 0.86 }, { 0.7, 0.86 }, { 1, 1 } })
	cloud.Parent = ghost("Mist", v(one[4], 1, one[4]), v(one[1], one[2], one[3]))
end
-- what carries a swimmer over the dark room below the mirror
local floor = ghost("PoolFloor", v(104, 1, 70), v(1, -8.6, 10))
floor.CanCollide = true
return #folder:GetChildren() .. " pieces"
