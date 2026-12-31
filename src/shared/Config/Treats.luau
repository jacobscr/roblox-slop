--!strict
-- Treats are optional boosts. One is used up per successful catch; a fleeing alien gives it back.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)

local rgb = Color3.fromRGB

local list: { Types.TreatDef } = {
	{
		id = "speedy_snack",
		name = "Speedy Snack",
		blurb = "Aliens come twice as fast.",
		price = 10,
		luck = 0,
		lureMult = 0.5,
		color = rgb(120, 230, 255),
	},
	{
		id = "star_candy",
		name = "Star Candy",
		blurb = "+20% luck for one catch.",
		price = 10,
		luck = 0.2,
		lureMult = 1,
		color = rgb(255, 214, 90),
	},
	{
		id = "moon_cake",
		name = "Moon Cake",
		blurb = "+50% luck for one catch.",
		price = 25,
		luck = 0.5,
		lureMult = 1,
		color = rgb(214, 190, 255),
	},
}

local byId: { [string]: Types.TreatDef } = {}
for _, def in list do
	byId[def.id] = def
end

return Freeze.deep({ list = list, byId = byId })
