--!strict
-- Sell value in Stardust: base value x species x size x variants, rounded, at least 1.

local Types = require(script.Parent.Parent.Types)
local Rarities = require(script.Parent.Parent.Config.Rarities)
local Aliens = require(script.Parent.Parent.Config.Aliens)
local Economy = require(script.Parent.Parent.Config.Economy)

local Value = {}

-- Returns 0 for an unknown species or size, so broken data can never be sold for profit.
function Value.of(caught: Types.CaughtAlien): number
	local alien = Aliens.byId[caught.a]
	local size = Economy.sizes.byId[caught.z]
	if alien == nil or size == nil then
		return 0
	end
	local value = Rarities.byId[alien.rarity].baseValue * alien.valueFactor * size.valueMult
	if caught.sh then
		value *= Economy.shiny.valueMult
	end
	if caught.wv then
		value *= Economy.weatherVariant.valueMult
	end
	return math.max(1, math.floor(value + 0.5))
end

function Value.total(list: { Types.CaughtAlien }): number
	local sum = 0
	for _, caught in list do
		sum += Value.of(caught)
	end
	return sum
end

-- Paid right away for a perfect catch; not stored on the alien.
function Value.perfectBonus(caught: Types.CaughtAlien): number
	return math.floor(Value.of(caught) * Economy.catch.perfectBonus + 0.5)
end

return table.freeze(Value)
