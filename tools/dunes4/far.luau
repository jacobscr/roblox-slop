-- Pink Dunes, the distance: table mountains near, needles and an arch behind them, a pale chain, the sea of clouds.
-- Run: python tools/sync.py --run tools/dunes4/far.luau        (models of the Bubble Meadow, tinted like sand and rust)
local Models = require(game.ServerStorage.StarPalsWorld.Models:Clone())
local CollectionService = game:GetService("CollectionService")
local world, origin, SEA = workspace.World.pompom_dunes, Vector3.new(3000, 0, 0), -104
local old = world:FindFirstChild("Backdrop") if old then old:Destroy() end
local model = Instance.new("Model")
model.Name, model.ModelStreamingMode = "Backdrop", Enum.ModelStreamingMode.Persistent
CollectionService:AddTag(model, "SP_Backdrop")
local rgb = Color3.fromRGB
local function put(name: string, at: CFrame, scale: any, color: Color3)
	Models.put(model, name, at, scale, { material = Enum.Material.Fabric, color = color, shadow = false })
end
local CLOUD, NEAR, MIDDLE, PALE = rgb(246, 226, 212), rgb(255, 255, 255), rgb(255, 250, 246), rgb(255, 255, 255)
for turn = 0, 3 do
	local at = CFrame.new(origin + Vector3.yAxis * SEA) * CFrame.Angles(0, math.rad(90 * turn), 0)
	put("cloud_sea", at, 1, CLOUD)
	put("cloud_far", at, 1, CLOUD)
end
-- name, compass (0 north, 90 east), distance, yaw, size, sunk, colour
for _, one in {
	{ "dn_far_mesa", 28, 470, 20, v = Vector3.new(0.8, 0.62, 0.8), 22, NEAR }, { "dn_far_mesa", 118, 580, 140, v = Vector3.new(0.9, 0.5, 0.7), 24, NEAR },
	{ "dn_far_needles", 64, 430, 70, v = Vector3.one * 0.85, 20, NEAR }, { "dn_far_mesa", 205, 480, 250, v = Vector3.new(0.75, 0.55, 0.9), 26, NEAR }, { "dn_far_needles", 318, 450, 190, v = Vector3.one * 0.75, 18, NEAR },
	{ "dn_far_arch", 166, 620, 200, v = Vector3.one * 0.9, 22, MIDDLE }, { "dn_far_mesa", 285, 640, 60, v = Vector3.new(1.25, 0.8, 1.1), 24, MIDDLE }, { "dn_far_mesa", 352, 680, 330, v = Vector3.new(1.3, 0.75, 1), 24, MIDDLE },
	{ "dn_far_mesa", 90, 700, 10, v = Vector3.new(1.2, 0.95, 1.2), 24, MIDDLE }, { "dn_far_needles", 240, 640, 20, v = Vector3.one * 1.2, 20, MIDDLE },
	{ "dn_far_range_a", 12, 950, 190, v = Vector3.new(1.4, 0.75, 1.2), 20, PALE }, { "dn_far_range_b", 75, 960, 255, v = Vector3.new(1.45, 0.7, 1.2), 20, PALE }, { "dn_far_range_a", 140, 950, 320, v = Vector3.new(1.4, 0.7, 1.2), 20, PALE },
	{ "dn_far_range_b", 200, 960, 20, v = Vector3.new(1.4, 0.75, 1.2), 20, PALE }, { "dn_far_range_a", 262, 950, 82, v = Vector3.new(1.4, 0.7, 1.2), 20, PALE }, { "dn_far_range_b", 322, 960, 142, v = Vector3.new(1.4, 0.75, 1.2), 20, PALE },
	{ "cloud_bank_a", 45, 620, 100, v = Vector3.one, 4, CLOUD }, { "cloud_bank_b", 145, 560, 30, v = Vector3.one, 4, CLOUD }, { "cloud_bank_a", 222, 600, 300, v = Vector3.one, 4, CLOUD }, { "cloud_bank_b", 300, 560, 210, v = Vector3.one, 4, CLOUD },
} :: { any } do
	local angle = math.rad(one[2])
	local at = origin + Vector3.new(math.sin(angle) * one[3], SEA - one[5], -math.cos(angle) * one[3])
	put(one[1], CFrame.new(at) * CFrame.Angles(0, math.rad(one[4]), 0), one.v, one[6])
end
model.Parent = world
return #model:GetChildren() .. " pieces"
