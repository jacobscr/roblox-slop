--!strict
-- Recursive table.freeze. table.freeze alone only protects the top level.

local Freeze = {}

local function deep(value: any)
	if type(value) ~= "table" or table.isfrozen(value) then
		return
	end
	for _, child in value do
		deep(child)
	end
	table.freeze(value)
end

function Freeze.deep<T>(value: T): T
	deep(value)
	return value
end

return table.freeze(Freeze)
