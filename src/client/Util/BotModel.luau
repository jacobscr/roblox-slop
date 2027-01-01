--!strict
-- The service robot of the outpost (model pip_bot) for everybody who is a robot: residents and townsfolk.
-- The template StarPals.Assets.Bot is put there by world/pompom_meadow. nil = not there, the caller uses its own shapes.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

export type BotPiece = { part: MeshPart, offset: CFrame, head: boolean }

local FULL = 6.5 -- studs, height of the model
local NECK = Vector3.new(0.15, 4.1, 0.1)

local BotModel = {}

-- Pieces for a robot of this height, parented to `model`, and the point its head turns around.
function BotModel.build(model: Model, height: number, trim: Color3): ({ BotPiece }?, Vector3)
	local assets = ReplicatedStorage.StarPals:FindFirstChild("Assets")
	local bot = assets and assets:FindFirstChild("Bot")
	if bot == nil then
		return nil, Vector3.zero
	end
	local k = height / FULL
	local pieces: { BotPiece } = {}
	for _, source in bot:GetChildren() do
		if not source:IsA("MeshPart") then
			continue
		end
		local part = source:Clone()
		local offset = CFrame.new(-source.PivotOffset.Position * k)
		part.Size = source.Size * k
		part.PivotOffset = CFrame.new(source.PivotOffset.Position * k)
		part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery = true, false, false, false
		part.CastShadow = part.Name == "Body"
		if part.Material ~= Enum.Material.Neon then
			part.Color = Color3.new(1, 1, 1):Lerp(trim, 0.22) -- everybody a little different, the paint is in the mesh
		end
		part.Parent = model
		table.insert(pieces, { part = part, offset = offset, head = string.find(part.Name, "Head") ~= nil })
	end
	return pieces, NECK * k
end

return table.freeze(BotModel)
