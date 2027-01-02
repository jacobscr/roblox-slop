--!strict
-- Five tool lines. tiers[1] is level 0 (owned from the start), tiers[level + 1] is level `level`.
-- Prices are tuned with tools/pacing_sim.py; change them there and here together.

local Types = require(script.Parent.Parent.Types)
local Freeze = require(script.Parent.Parent.Freeze)

local rgb = Color3.fromRGB

local list: { Types.GearLine } = {
	{
		id = "beamer",
		name = "Beamer",
		blurb = "Calls aliens out of hiding and wins their trust.",
		maxTier = 5,
		-- Every rarity needs a lamp level (Rarities.catch.need). Below it each missing level makes the alien slower to
		-- come, slower to trust and quicker to take fright (Economy.lampGap). So a better lamp opens a class of aliens.
		-- power: fills faster. grace: seconds of holding on that a shy alien forgives. beat: seconds between two rustles.
		-- perk: see Logic/CatchSim and Logic/LureSim; a lamp keeps the perks of all smaller ones.
		-- These numbers and those in Rarities are balanced together: change one, then run tools/catch_balance.luau,
		-- tools/pacing_sim.py and the specs (docs/FANGSYSTEM.md).
		tiers = {
			{ tier = 0, name = "Can Lamp", price = 0, color = rgb(255, 244, 200), power = 1.0, grace = 0.10, beat = 1.5 },
			{ tier = 1, name = "Hand Lamp", price = 60, color = rgb(150, 240, 160), power = 1.1, grace = 0.13, beat = 1.4, perk = "warm" },
			{ tier = 2, name = "Shutter Lamp", price = 400, color = rgb(120, 220, 255), power = 1.2, grace = 0.16, beat = 1.3, perk = "shutter" },
			{ tier = 3, name = "Ring Lamp", price = 3000, color = rgb(255, 140, 190), power = 1.3, grace = 0.19, beat = 1.2, perk = "halo" },
			{ tier = 4, name = "Tri-Arm Lamp", price = 36000, color = rgb(180, 130, 255), power = 1.45, grace = 0.23, beat = 1.1, perk = "arms" },
			{ tier = 5, name = "Heliograph", price = 110000, color = rgb(255, 205, 80), power = 1.6, grace = 0.29, beat = 1.0, perk = "signal" },
		},
	},
	{
		id = "scanner",
		name = "Scanner",
		blurb = "More luck, and aliens come sooner.",
		maxTier = 5,
		-- luck is added to total luck, lureSpeed is the share of the time between two rustles that is removed
		tiers = {
			{ tier = 0, name = "Tin Dish", price = 0, color = rgb(200, 206, 216), luck = 0, lureSpeed = 0 },
			{ tier = 1, name = "Signal Box", price = 250, color = rgb(150, 240, 160), luck = 0.15, lureSpeed = 0.06 },
			{ tier = 2, name = "Yagi Scanner", price = 1200, color = rgb(120, 220, 255), luck = 0.35, lureSpeed = 0.12 },
			{ tier = 3, name = "Sweep Radar", price = 7500, color = rgb(255, 140, 190), luck = 0.60, lureSpeed = 0.18 },
			{ tier = 4, name = "Deep Dish", price = 45000, color = rgb(180, 130, 255), luck = 1.0, lureSpeed = 0.24 },
			{ tier = 5, name = "Gimbal Array", price = 160000, color = rgb(255, 205, 80), luck = 1.5, lureSpeed = 0.30 },
		},
	},
	{
		id = "pack",
		name = "Bag",
		blurb = "Room for more aliens.",
		maxTier = 5,
		tiers = {
			{ tier = 0, name = "Patched Sack", price = 0, color = rgb(214, 180, 140), capacity = 15 },
			{ tier = 1, name = "Day Pack", price = 100, color = rgb(150, 240, 160), capacity = 25 },
			{ tier = 2, name = "Frame Pack", price = 800, color = rgb(120, 220, 255), capacity = 40 },
			{ tier = 3, name = "Porthole Pack", price = 4500, color = rgb(255, 140, 190), capacity = 60 },
			{ tier = 4, name = "Carousel Pack", price = 38000, color = rgb(180, 130, 255), capacity = 90 },
			{ tier = 5, name = "Biosphere Pack", price = 80000, color = rgb(255, 205, 80), capacity = 150 },
		},
	},
	{
		id = "suit",
		name = "Suit",
		blurb = "Keeps you alive longer in storms, heat and cold.",
		maxTier = 3,
		-- shield multiplies the time until the weather hurts (Config/Hazards). Level n lasts through a whole storm on the
		-- n-th site after the first one; HazardRules.spec checks that.
		tiers = {
			{ tier = 0, name = "Day Clothes", price = 0, color = rgb(200, 206, 216), shield = 1 },
			{ tier = 1, name = "Dust Coat", price = 900, color = rgb(150, 240, 160), shield = 1.7 },
			{ tier = 2, name = "Storm Suit", price = 7000, color = rgb(120, 220, 255), shield = 2.7 },
			{ tier = 3, name = "Polar Suit", price = 33000, color = rgb(255, 205, 80), shield = 4.2 },
		},
	},
	{
		id = "rocket",
		name = "Rocket",
		blurb = "Flies farther and withstands more.",
		maxTier = 3,
		tiers = {
			{ tier = 0, name = "Hopper", price = 0, color = rgb(230, 234, 242), site = "pompom_meadow" },
			{ tier = 1, name = "Scout", price = 750, color = rgb(255, 150, 170), site = "pompom_dunes" },
			{ tier = 2, name = "Ranger", price = 6500, color = rgb(170, 130, 255), site = "glimmer_hollow" },
			{ tier = 3, name = "Ring Cruiser", price = 32000, color = rgb(110, 240, 200), site = "glimmer_lake" },
		},
	},
}

local byId: { [string]: Types.GearLine } = {}
for _, def in list do
	byId[def.id] = def
end

return Freeze.deep({ list = list, byId = byId })
