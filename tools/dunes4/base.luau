-- Pink Dunes, until the whole place is built: arrival point, landing stand, kiosk block and the two catch zones on the new ground.
-- The flat plate of before lies in ServerStorage.Archive.DunesPlate. Run: python tools/sync.py --run tools/dunes4/base.luau
local world = workspace.World.pompom_dunes
local origin = Vector3.new(3000, 0, 0)
local keep = game.ServerStorage:FindFirstChild("DunesPlateKeep")
if keep then
	for _, c in keep:GetChildren() do
		c.Parent = if c.Name == "Floor" then keep else world
	end
	keep.Name = "DunesPlate"
	keep.Parent = game.ServerStorage.Archive
end
local only = RaycastParams.new()
only.FilterType = Enum.RaycastFilterType.Include
only.FilterDescendantsInstances = { workspace.Terrain }
local function ground(x: number, z: number): Vector3
	local hit = workspace:Raycast(origin + Vector3.new(x, 130, z), Vector3.yAxis * -240, only)
	return assert(hit, "no ground").Position
end
world.Spawn.Position = ground(6, 62) + Vector3.new(0, -0.45, 0)
world.Spawn.Transparency = 1
world.Kiosk.Position = ground(-34, 50) + Vector3.new(0, 2, 0)
world.Kiosk.Transparency = 1 -- its model comes with the village
world.Kiosk.CanCollide = false
local zones = {}
for _, c in world:GetChildren() do if c.Name == "Zone" then table.insert(zones, c) end end
table.sort(zones, function(a, b) return a.Position.X < b.Position.X end)
zones[1].Position = ground(34, 46) + Vector3.new(0, 7, 0)
zones[2].Position = ground(-54, 32) + Vector3.new(0, 7, 0)
for _, zone in zones do zone.Transparency = 1 end
local old = world:FindFirstChild("LandingPad") if old then old:Destroy() end
local at = origin + Vector3.new(-12, 0.3, 94) -- top of dn_pad
local model = Instance.new("Model")
model.Name = "LandingPad"
local deck = Instance.new("Part")
deck.Name, deck.Shape, deck.Size = "Deck", Enum.PartType.Cylinder, Vector3.new(1.2, 21, 21)
deck.CFrame = CFrame.new(at - Vector3.new(0, 0.58, 0)) * CFrame.Angles(0, 0, math.rad(90))
deck.Anchored, deck.CanTouch, deck.CastShadow, deck.Transparency = true, false, false, 1
deck.Parent = model
model.PrimaryPart = deck
model.WorldPivot = CFrame.new(at)
model:SetAttribute("PadId", "pad_village")
model:SetAttribute("SiteId", "pompom_dunes")
game:GetService("CollectionService"):AddTag(model, "LandingPad")
model.Parent = world
local out = {}
for _, c in world:GetChildren() do table.insert(out, c.Name .. " " .. (if c:IsA("PVInstance") then tostring(c:GetPivot().Position) else "")) end
return table.concat(out, "\n")
