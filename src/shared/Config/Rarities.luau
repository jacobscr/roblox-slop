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
		catch = { curiousMin = 2.2, curiousMax = 3.2, shyMin = 0.7, shyMax = 0.9, warning = 0.75, fill = 30, fade = 0, scare = 8, nerves = 0, patience = 20, need = 0, steps = 3 },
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
		catch = { curiousMin = 1.9, curiousMax = 2.8, shyMin = 0.8, shyMax = 1.0, warning = 0.62, fill = 24, fade = 2, scare = 16, nerves = 4, patience = 22, need = 0, steps = 4 },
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
		catch = { curiousMin = 1.6, curiousMax = 2.4, shyMin = 0.9, shyMax = 1.2, warning = 0.46, fill = 15, fade = 5, scare = 22, nerves = 3, patience = 30, need = 1, steps = 5 },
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
		catch = { curiousMin = 1.4, curiousMax = 2.1, shyMin = 0.9, shyMax = 1.3, warning = 0.34, fill = 10.5, fade = 7, scare = 32, nerves = 2, patience = 40, need = 2, steps = 7 },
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
		catch = { curiousMin = 1.2, curiousMax = 1.9, shyMin = 0.9, shyMax = 1.4, warning = 0.28, fill = 8.5, fade = 8, scare = 26, nerves = 2, patience = 50, need = 3, steps = 9 },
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
		catch = { curiousMin = 1.1, curiousMax = 1.7, shyMin = 0.9, shyMax = 1.5, warning = 0.24, fill = 7, fade = 9, scare = 28, nerves = 2, patience = 60, need = 4, steps = 11 },
	},
}

local byId: { [string]: Types.RarityDef } = {}
for _, def in list do
	byId[def.id] = def
end

return Freeze.deep({ list = list, byId = byId })
