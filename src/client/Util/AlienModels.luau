--!strict
-- Client-side access to Shared.AlienBuilder. Builds local models that never collide, and knows how far
-- the pivot sits above the feet. Falls back to a plain ball when the builder is missing or fails,
-- so a bad look can never break catching.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local BeastMotion = require(script.Parent.BeastMotion)

export type BuildOptions = { size: string?, shiny: boolean?, weatherVariant: string?, silhouette: boolean?, dusk: boolean? }
export type Built = {
	model: Model,
	lift: number, -- studs from the feet to the pivot, at the scale it was built with
	size: Vector3, -- bounding box when standing upright
	scale: number, -- Model:GetScale() right after building
}

local AlienModels = {}

local builder: any = nil
local builderTried = false

local function getBuilder(): any
	if builderTried then
		return builder
	end
	builderTried = true
	local module = Shared:WaitForChild("AlienBuilder", 5)
	if module == nil or not module:IsA("ModuleScript") then
		warn("[StarPals] Shared.AlienBuilder is missing, using plain balls")
		return nil
	end
	local good, result = pcall(function(): any
		return (require :: any)(module)
	end)
	if good then
		builder = result
	else
		warn(`[StarPals] AlienBuilder failed to load: {tostring(result)}`)
	end
	return builder
end

local function fallbackModel(look: any): Model
	local model = Instance.new("Model")
	model.Name = "AlienFallback"
	local body = Instance.new("Part")
	body.Name = "Body"
	body.Shape = Enum.PartType.Ball
	body.Size = Vector3.one * look.scale
	body.Color = look.primary
	body.Material = Enum.Material.SmoothPlastic
	body.Parent = model
	model.PrimaryPart = body
	return model
end

-- Builds an unparented model. May yield on the very first call (waits for the builder module).
function AlienModels.build(look: any, options: BuildOptions): Built
	local model: Model? = nil
	local loaded = getBuilder()
	if loaded then
		local good, result = pcall(loaded.build, look, options)
		if good and typeof(result) == "Instance" and result:IsA("Model") then
			model = result :: any
		else
			warn(`[StarPals] AlienBuilder.build failed: {tostring(result)}`)
		end
	end
	local final: Model = if model then model else fallbackModel(look)
	for _, descendant in final:GetDescendants() do
		if descendant:IsA("BasePart") then
			descendant.Anchored = true
			descendant.CanCollide = false
			descendant.CanTouch = false
			descendant.CanQuery = false
		end
	end
	BeastMotion.adopt(final)
	local box, size = final:GetBoundingBox()
	local lift = final:GetPivot().Position.Y - (box.Position.Y - size.Y / 2)
	return { model = final, lift = lift, size = size, scale = final:GetScale() }
end

return table.freeze(AlienModels)
