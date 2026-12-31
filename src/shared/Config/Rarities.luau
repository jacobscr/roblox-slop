--!strict
-- Rarity tiers: odds, values, colours and minigame numbers. The only place where rarity colours live.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)

local rgb = Color3.fromRGB

local list: { Types.RarityDef } = {
	{
		id = "common",
		order = 1,
		name = "Common",
		baseWeight = 60,
		luckShare = 0,
		baseValue = 10,
		color = rgb(214, 220, 230),
		colorDark = rgb(120, 128, 145),
		symbol = "dot",
		catch = { curiousMin = 2.2, curiousMax = 3.2, shyMin = 0.7, shyMax = 0.9, fill = 30, drain = 8, patience = 20 },
	},
	{
		id = "uncommon",
		order = 2,
		name = "Uncommon",
		baseWeight = 25,
		luckShare = 0.5,
		baseValue = 25,
		color = rgb(76, 208, 125),
		colorDark = rgb(28, 112, 68),
		symbol = "leaf",
		catch = { curiousMin = 1.9, curiousMax = 2.8, shyMin = 0.8, shyMax = 1.0, fill = 26, drain = 12, patience = 20 },
	},
	{
		id = "rare",
		order = 3,
		name = "Rare",
		baseWeight = 10,
		luckShare = 1,
		baseValue = 80,
		color = rgb(63, 162, 255),
		colorDark = rgb(22, 78, 160),
		symbol = "drop",
		catch = { curiousMin = 1.6, curiousMax = 2.4, shyMin = 0.9, shyMax = 1.2, fill = 22, drain = 20, patience = 22 },
	},
	{
		id = "epic",
		order = 4,
		name = "Epic",
		baseWeight = 4,
		luckShare = 1,
		baseValue = 300,
		color = rgb(166, 107, 255),
		colorDark = rgb(82, 36, 160),
		symbol = "gem",
		catch = { curiousMin = 1.4, curiousMax = 2.0, shyMin = 1.0, shyMax = 1.3, fill = 18, drain = 32, patience = 24 },
	},
	{
		id = "legendary",
		order = 5,
		name = "Legendary",
		baseWeight = 0.9,
		luckShare = 1,
		baseValue = 1500,
		color = rgb(255, 184, 46),
		colorDark = rgb(176, 98, 10),
		symbol = "star",
		catch = { curiousMin = 1.2, curiousMax = 1.8, shyMin = 1.2, shyMax = 1.35, fill = 15, drain = 22.8, patience = 26 },
	},
	{
		id = "mythic",
		order = 6,
		name = "Mythic",
		baseWeight = 0.1,
		luckShare = 1,
		baseValue = 10000,
		color = rgb(235, 48, 66),
		colorDark = rgb(28, 8, 16),
		symbol = "skull",
		catch = { curiousMin = 1.1, curiousMax = 1.6, shyMin = 1.2, shyMax = 1.5, fill = 13, drain = 48, patience = 28 },
	},
}

local byId: { [string]: Types.RarityDef } = {}
for _, def in list do
	byId[def.id] = def
end

return Freeze.deep({ list = list, byId = byId })
