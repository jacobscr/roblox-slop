-- Crystal Hollow: arrival point, kiosk block and landing stand. Run: python tools/sync.py --run tools/hollow4/base.luau
local world = workspace.World.glimmer_hollow
local origin = Vector3.new(0, 0, 3000)
local only = RaycastParams.new()
only.FilterType = Enum.RaycastFilterType.Include
only.FilterDescendantsInstances = { workspace.Terrain }
local function ground(x: number, z: number): Vector3
	return assert(workspace:Raycast(origin + Vector3.new(x, 40, z), Vector3.yAxis * -60, only), "no ground").Position
end
for _, name in { "Spawn", "Kiosk", "LandingPad" } do
	local old = world:FindFirstChild(name) if old then old:Destroy() end
end
local spawnPart = workspace.World.pompom_dunes.Spawn:Clone() -- with its tags and attributes
spawnPart.CFrame = CFrame.lookAt(ground(-22, 133), ground(-22, 133) + Vector3.new(14, 0, -42)) + Vector3.new(0, -0.45, 0)
spawnPart.Parent = world
local kiosk = workspace.World.pompom_dunes.Kiosk:Clone()
kiosk.Position = ground(-15, 114.5) + Vector3.new(0, 2, 0)
kiosk.Parent = world
for _, part in { spawnPart, kiosk } do
	for key, value in part:GetAttributes() do
		if value == "pompom_dunes" then part:SetAttribute(key, "glimmer_hollow") end
	end
end
local at = origin + Vector3.new(-46, 12.2, 156) -- top of dn_pad
local model = Instance.new("Model")
model.Name = "LandingPad"
local deck = Instance.new("Part")
deck.Name, deck.Shape, deck.Size = "Deck", Enum.PartType.Cylinder, Vector3.new(1.2, 21, 21)
deck.CFrame = CFrame.new(at - Vector3.new(0, 0.58, 0)) * CFrame.Angles(0, 0, math.rad(90))
deck.Anchored, deck.CanTouch, deck.CastShadow, deck.Transparency = true, false, false, 1
deck.Parent = model
model.PrimaryPart = deck
model.WorldPivot = CFrame.new(at)
model:SetAttribute("PadId", "pad_hollow")
model:SetAttribute("SiteId", "glimmer_hollow")
game:GetService("CollectionService"):AddTag(model, "LandingPad")
model.Parent = world
local out = {}
for _, part in { spawnPart, kiosk } do
	table.insert(out, part.Name .. " " .. tostring(part.Position) .. " " .. table.concat(part:GetTags(), ",") .. " " .. game.HttpService:JSONEncode(part:GetAttributes()))
end
return table.concat(out, "\n")
