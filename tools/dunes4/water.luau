-- Pink Dunes, the Amber Falls: a spring breaks out of a crack half way up the head of the canyon, two drops, one basin.
-- Run: python tools/sync.py --run tools/dunes4/water.luau        (pieces of the falls of Bubble Meadow, origin = lip, falls towards -Z)
local Models = require(game.ServerStorage.StarPalsWorld.Models:Clone())
local world = workspace.World.pompom_dunes
local old = world:FindFirstChild("Falls") if old then old:Destroy() end
local folder = Instance.new("Folder") folder.Name = "Falls" folder.Parent = world
local STREAKS = "rbxassetid://73779657128343"
local CLEAR = { water_core = 0.22, water_veil = 0.62, water_foam = 0.22 }
local origin, v = Vector3.new(3000, 0, 0), Vector3.new
local function water(name: string, x: number, y: number, z: number, yaw: number, scale: Vector3)
	local part = Models.put(folder, name, CFrame.new(origin + v(x, y, z)) * CFrame.Angles(0, math.rad(yaw), 0), scale, { shadow = false })
	part.Transparency, part.DoubleSided, part.Name = CLEAR[name], true, name
end
-- lip y, z, drop, run
for _, one in { { 36.4, -168.4, 16.4, 6.6 }, { 21.6, -164.6, 20.6, 6.2 } } do
	local y, z, drop, run = one[1], one[2], one[3] / 17.9, one[4] / 7
	for i, x in { 114.6, 117, 119.3 } do water("water_core", x, y - math.abs(i - 2) * 0.3, z - (i % 2) * 0.4, 180 + (i - 2) * 5, v(0.72 + i % 2 * 0.12, drop, run)) end
	for i, x in { 112.9, 121 } do water("water_veil", x, y - 0.7, z - 0.5, 180 + (i * 2 - 3) * 8, v(0.8, drop, run)) end
end
water("water_foam", 117, 20.9, -163.4, 180, v(0.9, 1, 0.45))
water("water_foam", 117, 1.55, -158.4, 180, v(1.15, 1, 0.9))
local holder = Instance.new("Part")
holder.Name, holder.Anchored, holder.Transparency, holder.Size = "Run", true, 1, Vector3.one
holder.CanCollide, holder.CanQuery, holder.CanTouch, holder.CastShadow = false, false, false, false
holder.Position = origin + v(117, 1, -158)
holder.Parent = folder
local function steps(list) local p = {} for i, one in list do p[i] = NumberSequenceKeypoint.new(one[1], one[2]) end return NumberSequence.new(p) end
for index, x in { 114.4, 115.8, 117.2, 118.4, 119.6 } do
	for _, one in { { 36.6, -167.4, 20.6, -162.2 }, { 21.8, -163.6, 1.4, -158.8 } } do
		local a, b = Instance.new("Attachment"), Instance.new("Attachment")
		a.Parent, b.Parent = holder, holder
		local out, down = v(0, -0.2, 1).Unit, v(0, -1, 0.12).Unit
		a.WorldCFrame = CFrame.fromMatrix(origin + v(x, one[1], one[2]), out, out:Cross(v(1, 0.02, 0)).Unit)
		b.WorldCFrame = CFrame.fromMatrix(origin + v(x + 0.3, one[3], one[4]), down, down:Cross(v(1, 0.02, 0)).Unit)
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1, beam.CurveSize0, beam.CurveSize1 = a, b, 4, 6
		beam.FaceCamera, beam.Segments, beam.Width0, beam.Width1 = true, 8, 1.3, 1.9
		beam.Texture, beam.TextureMode, beam.TextureLength, beam.TextureSpeed = STREAKS, Enum.TextureMode.Wrap, 11 + index % 4 * 2, 1.3
		beam.LightInfluence, beam.LightEmission, beam.Brightness, beam.Color = 1, 0.12, 1.15, ColorSequence.new(Color3.fromRGB(240, 248, 246))
		beam.Transparency = steps({ { 0, 1 }, { 0.14, 0.05 }, { 0.9, 0.05 }, { 1, 0.9 } })
		beam.ZOffset = index * 0.05
		beam.Parent = holder
	end
end
local mist = Instance.new("Part")
mist.Name, mist.Anchored, mist.Transparency, mist.Size = "Spray", true, 1, v(8, 0.5, 2.5)
mist.CanCollide, mist.CanQuery, mist.CanTouch, mist.CastShadow = false, false, false, false
mist.Position = origin + v(117, 1.6, -158)
mist.Parent = folder
local puff = Instance.new("ParticleEmitter")
puff.Texture, puff.Rate, puff.EmissionDirection, puff.Shape = "rbxasset://textures/particles/smoke_main.dds", 9, Enum.NormalId.Top, Enum.ParticleEmitterShape.Box
puff.LightInfluence, puff.Color = 1, ColorSequence.new(Color3.fromRGB(240, 236, 228))
puff.Lifetime, puff.Speed, puff.SpreadAngle = NumberRange.new(2, 4), NumberRange.new(1.5, 5), Vector2.new(55, 55)
puff.Size, puff.Transparency = steps({ { 0, 1.6 }, { 1, 5 } }), steps({ { 0, 1 }, { 0.2, 0.78 }, { 1, 1 } })
puff.Parent = mist
return #folder:GetChildren() .. " pieces"
