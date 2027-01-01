--!strict
-- Hands out the Blender models (tools/model). The originals lie in ServerStorage.StarPalsModels as one MeshPart each, put
-- there by tools/model_preview.py stock (edit session only, for looking) or later from uploaded ids. The pivot of every
-- original is the origin of the Blender file: ground, middle, front -Z.

local ServerStorage = game:GetService("ServerStorage")

local Models = {}

export type Look = { color: Color3?, solid: boolean?, shadow: boolean?, material: Enum.Material? }

local function original(name: string): MeshPart?
	local stock = ServerStorage:FindFirstChild("StarPalsModels")
	return stock and stock:FindFirstChild(name) :: MeshPart?
end

function Models.original(name: string): MeshPart?
	return original(name)
end

function Models.has(name: string): boolean
	return original(name) ~= nil
end

function Models.put(parent: Instance, name: string, at: CFrame, scale: number | Vector3, look: Look?): MeshPart
	local source = assert(original(name), "no model " .. name)
	source:SetAttribute("Used", true) -- tools/upload_models.py only uploads what stands somewhere
	local wanted: Look = look or {}
	local grow = if type(scale) == "number" then Vector3.one * scale else scale :: Vector3
	local part = source:Clone()
	part:SetAttribute("Used", nil)
	local offset = source.PivotOffset
	part.Size = source.Size * grow
	part.PivotOffset = CFrame.new(offset.Position * grow) * offset.Rotation
	part.Anchored = true
	part.Color = wanted.color or source.Color
	part.Material = wanted.material or Enum.Material.SmoothPlastic
	part.CanCollide = wanted.solid == true
	part.CanQuery = wanted.solid == true
	part.CanTouch = false
	part.CastShadow = wanted.shadow ~= false
	part:PivotTo(at)
	part.Parent = parent
	return part
end

return table.freeze(Models)
