-- Pink Dunes: what can hurt and what protects. Run: python tools/sync.py --run tools/dunes4/hazards.luau
-- Numbers: docs/integration/gefahren.md, section 2. The terrain CrackedLava burns by itself, the box only makes its edge clean.
local CollectionService = game:GetService("CollectionService")
local world = workspace.World.pompom_dunes
local old = world:FindFirstChild("Hazards") if old then old:Destroy() end
local folder = Instance.new("Folder") folder.Name = "Hazards" folder.Parent = world
local v = Vector3.new
local function box(name: string, tag: string, low: Vector3, high: Vector3, kind: string?, seconds: number?)
	local part = Instance.new("Part")
	part.Name, part.Size, part.Position = name, high - low, v(3000, 0, 0) + (low + high) / 2
	part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow, part.Transparency = true, false, false, false, false, 1
	part:SetAttribute("Kind", kind)
	part:SetAttribute("Seconds", seconds)
	CollectionService:AddTag(part, tag)
	part.Parent = folder
end
box("EmberCleft", "HazardLava", v(170, 8, -25), v(194, 12.1, 24))
box("FlatsHeat", "HazardClimate", v(26, -32, 126), v(200, -9, 208), "heat", 12)
box("SummitHeat", "HazardClimate", v(-132, 66, -186), v(-56, 140, -94), "heat", 8)
box("EngineRoom", "HazardShelter", v(114, -25, 150), v(160, -6, 174))
box("PierRoof", "HazardShelter", v(33, -27, 113), v(47, -14, 130))
return #folder:GetChildren() .. " hazard boxes"
