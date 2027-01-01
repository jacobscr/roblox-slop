"""glider_stock.py: the ship the player flies, from the uploaded meshes into ServerStorage.StarPalsRockets (contract: docs/integration/flight.md).
One model for all four tiers so far."""
import json

from model_preview import STOCK
from sync import Studio
from upload_models import IDS, take

MESHES = ("glider_metal", "glider_legs_metal", "glider_glow", "glider_glass")
BUILD = """
local stock = game.ServerStorage.StarPalsModels
local folder = game.ServerStorage:FindFirstChild("StarPalsRockets") or Instance.new("Folder")
folder.Name, folder.Parent = "StarPalsRockets", game.ServerStorage
folder:ClearAllChildren()
for tier = 0, 3 do
	local model = Instance.new("Model")
	model.Name = "Glider_" .. tier
	model:SetAttribute("Tier", tier)
	local hull = Instance.new("Part") -- the only solid part; upright, front -Z
	hull.Name, hull.Size, hull.CFrame, hull.Transparency, hull.Parent = "Hull", Vector3.new(6, 5, 12), CFrame.identity, 1, model
	hull.CastShadow = false
	local legs = Instance.new("Model")
	legs.Name, legs.Parent = "Legs", model
	local function mesh(name, parent)
		local part = stock[name]:Clone()
		part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.Massless = false, false, false, false, true
		part:PivotTo(CFrame.identity)
		part.Parent = parent
		return part
	end
	mesh("glider_metal", model).Material = Enum.Material.SmoothPlastic
	mesh("glider_legs_metal", legs)
	mesh("glider_glow", model)
	local glass = mesh("glider_glass", model)
	glass.Material, glass.Transparency, glass.Color = Enum.Material.Glass, 0.55, Color3.fromRGB(190, 222, 232)
	for _, side in { -1, 1 } do
		for index, look in { { 1.15, 6, Color3.fromRGB(255, 150, 70), 0.35 }, { 0.65, 4, Color3.fromRGB(255, 226, 170), 0 } } do
			local flame = Instance.new("Part")
			flame.Name, flame.Size, flame.CFrame = "Flame", Vector3.new(look[1], look[1], look[2]), CFrame.new(1.78 * side, 0.1, 6.6)
			flame.Color, flame.Transparency, flame.Material = look[3], look[4], Enum.Material.Neon
			flame.CanCollide, flame.CanTouch, flame.CanQuery, flame.CastShadow, flame.Massless = false, false, false, false, true
			flame:SetAttribute("Thrust", 1)
			local egg = Instance.new("SpecialMesh") egg.MeshType = Enum.MeshType.Sphere egg.Parent = flame
			flame.Parent = model
		end
	end
	for name, at in { SeatPoint = Vector3.new(0, 1.1, 0.5), BeamMount = Vector3.new(0, -0.4, -6.8) } do
		local point = Instance.new("Attachment")
		point.Name, point.Position, point.Parent = name, at, hull
	end
	model.PrimaryPart = hull
	model.Parent = folder
end
return "gliders " .. #folder:GetChildren()
"""

if __name__ == "__main__":
    ids = json.loads(IDS.read_text())
    studio = Studio()
    try:
        studio.run(STOCK % json.dumps(list(MESHES)))
        for name in MESHES:
            studio.run(take(name, ids[name]))
        print(studio.run(BUILD))
    finally:
        studio.close()
