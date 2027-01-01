-- flight_grey: edit mode, only in the place Speichertest. A gate in space for the flight test; remove workspace.FlightGrey afterwards.
local CollectionService = game:GetService("CollectionService")
assert(game.PlaceId == 87060657048024, "wrong place")
local AT = {} -- pads: the meadow has its own
local old = workspace:FindFirstChild("FlightGrey")
if old then old:Destroy() end
local root = Instance.new("Folder")
root.Name = "FlightGrey"
root.Parent = workspace
local function piece(name, size, position, tag, attributes)
	local model = Instance.new("Model")
	model.Name = name
	local part = Instance.new("Part")
	part.Name = "Part"
	part.Size, part.Position, part.Anchored, part.Parent = size, position, true, model
	model.PrimaryPart = part
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	for key, value in attributes do model:SetAttribute(key, value) end
	CollectionService:AddTag(model, tag)
	model.Parent = root
	return part
end
for index, place in AT do
	local hit = workspace:Raycast(place + Vector3.new(0, 500, 0), Vector3.new(0, -1000, 0))
	local ground = if hit then hit.Position else place
	piece("Pad" .. index, Vector3.new(24, 1, 24), ground + Vector3.new(0, 0.5, 0), "LandingPad",
		{ SiteId = "pompom_meadow", PadId = "grey_" .. index })
end
local gate = piece("Gate", Vector3.new(20, 20, 20), Vector3.new(-180, 7080, 145), "LandingGate",
	{ SiteId = "pompom_meadow", MinRocket = 0, Radius = 60 })
gate.CanCollide, gate.Transparency = false, 0.5
local out = {}
for _, m in root:GetChildren() do table.insert(out, m.Name .. " " .. tostring(m:GetPivot().Position)) end
return table.concat(out, "\n")
