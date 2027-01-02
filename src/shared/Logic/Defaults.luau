--!strict
-- The profile of a brand-new player, and filling in keys that an older save does not have yet.

local Types = require(script.Parent.Parent.Types)
local Economy = require(script.Parent.Parent.Config.Economy)
local Sites = require(script.Parent.Parent.Config.Sites)

local Defaults = {}

-- A fresh, unfrozen table on every call.
function Defaults.profile(): Types.Profile
	return {
		version = 1,
		stardust = Economy.startStardust,
		gear = { beamer = 0, scanner = 0, pack = 0, suit = 0, rocket = 0 },
		treats = {},
		activeTreat = nil,
		backpack = {},
		companion = nil,
		index = {},
		claimed = {},
		stats = { catches = 0, flees = 0, playtime = 0, sold = 0 },
		tutorial = 1,
		site = Sites.startSite,
		settings = { tapToggle = false, autoCatch = false, leftHanded = false, music = true, sounds = true, calm = false },
		fleeStreak = 0,
		gift = { nextAt = Economy.gift.interval, day = 0, count = 0 },
		quests = { day = 0, list = {} },
		stamps = {},
		stones = {},
		residents = {},
		capsules = { day = 0, sites = {} },
		landed = { [Sites.startSite] = true },
		space = { photos = {}, holes = {}, races = {} },
	}
end

local function fillFrom(target: any, template: any)
	for key, value in template do
		local current = target[key]
		if current == nil then
			target[key] = value
		elseif type(current) == "table" and type(value) == "table" then
			fillFrom(current, value)
		end
	end
end

-- Adds missing keys in place. Existing values are never changed.
function Defaults.fill(profile: any)
	fillFrom(profile, Defaults.profile())
end

return table.freeze(Defaults)
