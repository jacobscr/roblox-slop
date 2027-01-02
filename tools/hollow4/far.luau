-- Crystal Hollow, the distance: needles of slate with crystals between them near, broken ridges behind, a pale chain, a sea of clouds.
-- Run: python tools/sync.py --run tools/hollow4/far.luau
local Models = require(game.ServerStorage.StarPalsWorld.Models:Clone())
local CollectionService = game:GetService("CollectionService")
local world, origin, SEA = workspace.World.glimmer_hollow, Vector3.new(0, 0, 3000), -96
local old = world:FindFirstChild("Backdrop") if old then old:Destroy() end
local model = Instance.new("Model")
model.Name, model.ModelStreamingMode = "Backdrop", Enum.ModelStreamingMode.Persistent
CollectionService:AddTag(model, "SP_Backdrop")
local rgb, v = Color3.fromRGB, Vector3.new
local CLOUD, NEAR, MIDDLE, PALE = rgb(112, 140, 186), rgb(120, 132, 160), rgb(132, 150, 186), rgb(140, 162, 204)
local function put(name: string, at: CFrame, scale: any, color: Color3)
	return Models.put(model, name, at, scale, { material = Enum.Material.Fabric, color = color, shadow = false })
end
for turn = 0, 3 do
	local at = CFrame.new(origin + Vector3.yAxis * SEA) * CFrame.Angles(0, math.rad(90 * turn), 0)
	put("cloud_sea", at, 1, CLOUD)
	put("cloud_far", at, 1, CLOUD)
end
-- name, compass (0 north, 90 east), distance, yaw, size, sunk, colour
for _, one in {
	{ "gh_far_a", 40, 520, 30, v(0.9, 0.9, 0.9), 16, NEAR }, { "gh_far_b", 105, 560, 100, v(1, 0.8, 1), 18, NEAR }, { "gh_far_a", 196, 540, 200, v(1, 0.75, 1), 18, NEAR }, { "gh_far_b", 318, 500, 320, v(1, 1, 1), 16, NEAR },
	{ "gh_far_b", 5, 700, 10, v(1.5, 1.2, 1.2), 20, MIDDLE }, { "gh_far_a", 76, 720, 80, v(1.3, 1.1, 1.3), 20, MIDDLE }, { "gh_far_b", 150, 700, 150, v(1.4, 1.1, 1.2), 20, MIDDLE }, { "gh_far_b", 240, 700, 240, v(1.4, 1.3, 1.2), 20, MIDDLE }, { "gh_far_a", 282, 720, 280, v(1.4, 1.2, 1.2), 20, MIDDLE },
	{ "dn_far_range_a", 20, 950, 198, v(1.4, 0.8, 1.2), 20, PALE }, { "dn_far_range_b", 90, 960, 270, v(1.45, 0.75, 1.2), 20, PALE }, { "dn_far_range_a", 150, 950, 330, v(1.4, 0.7, 1.2), 20, PALE },
	{ "dn_far_range_b", 212, 960, 32, v(1.4, 0.8, 1.2), 20, PALE }, { "dn_far_range_a", 268, 950, 88, v(1.4, 0.7, 1.2), 20, PALE }, { "dn_far_range_b", 332, 960, 152, v(1.4, 0.85, 1.2), 20, PALE },
	{ "cloud_bank_a", 60, 620, 115, v(1, 1, 1), 4, CLOUD }, { "cloud_bank_b", 130, 600, 15, v(1, 1, 1), 4, CLOUD }, { "cloud_bank_a", 222, 600, 300, v(1, 1, 1), 4, CLOUD }, { "cloud_bank_b", 300, 600, 210, v(1, 1, 1), 4, CLOUD },
} :: { any } do
	local angle = math.rad(one[2])
	local at = CFrame.new(origin + v(math.sin(angle) * one[3], SEA - one[6], -math.cos(angle) * one[3])) * CFrame.Angles(0, math.rad(one[4]), 0)
	if string.sub(one[1], 1, 3) == "gh_" then
		put(one[1] .. "_rock", at, one[5], one[7])
		if Models.has(one[1] .. "_body") then
			local body = put(one[1] .. "_body", at, one[5], rgb(96, 190, 214))
			body.Material = Enum.Material.Neon
			body.Color = rgb(58, 120, 150)
		end
	else
		put(one[1], at, one[5], one[7])
	end
end
model.Parent = world
return #model:GetChildren() .. " pieces"
