--!strict
-- Models that the client moves itself (vehicles, shards, capsules): pieces of StarPals.Assets.Moving, put there by
-- world/pompom_meadow. nil = not there, the caller uses its own simple shapes.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

export type StockPiece = { part: MeshPart, offset: CFrame, name: string }

local Stock = {}

-- `names` = the pieces in the order wanted; without it all of them.
function Stock.pieces(model: string, names: { string }?): { StockPiece }?
	local assets = ReplicatedStorage.StarPals:FindFirstChild("Assets")
	local moving = assets and assets:FindFirstChild("Moving")
	local source = moving and moving:FindFirstChild(model)
	if source == nil then
		return nil
	end
	local list: { StockPiece } = {}
	local wanted: { string } = names or {}
	if names == nil then
		for _, one in source:GetChildren() do
			table.insert(wanted, one.Name)
		end
		table.sort(wanted)
	end
	for _, name in wanted do
		local one = source:FindFirstChild(name)
		if not (one and one:IsA("MeshPart")) then
			return nil
		end
		local part = one:Clone()
		part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery = true, false, false, false
		table.insert(list, { part = part, offset = CFrame.new(-one.PivotOffset.Position), name = name })
	end
	return list
end

return table.freeze(Stock)
