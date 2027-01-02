--!strict
-- Dangers: nothing deadly in the weather of the start site, storms never meet the good weather, a better suit reaches
-- farther, and the meters do what the texts promise.
local Shared = script.Parent.Parent
local Conditions = require(Shared.Config.Conditions)
local Gear = require(Shared.Config.Gear)
local Hazards = require(Shared.Config.Hazards)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local HazardRules = require(Shared.Logic.HazardRules)
local Stats = require(Shared.Logic.Stats)

local STEP = 0.2
local NOW = 1798700400 -- a whole slot of 600 s

local function around(changes: { [string]: any }): any
	local result: { [string]: any } = { underWater = false, inLava = false, threat = nil, sheltered = false, shield = 1 }
	for key, value in changes do
		result[key] = value
	end
	return result
end

-- Seconds until dead from full health, or nil within `limit`.
local function survive(surroundings: any, limit: number): (number?, string?)
	local meters, health, time = HazardRules.fresh(), 1, 0
	while time < limit do
		local hit = HazardRules.step(meters, surroundings, STEP)
		time += STEP
		health -= hit.damage
		if health <= 1e-6 then
			return time, hit.cause
		end
	end
	return nil, nil
end

return function(t: any)
	-- Where
	t.ok(not Hazards.isDeadly(Sites.startSite), "the weather of the start site kills nobody")
	t.ok(not Hazards.isDeadly("starsea") and not Hazards.isDeadly("nowhere"), "no weather in space")
	for _, site in Sites.list do
		if site.rocketTier == 0 then
			t.eq(Hazards.stormAt(site.id, NOW), nil, "no storm on " .. site.id)
		else
			t.ok(Hazards.storms.bySite[site.id] ~= nil, "a storm on " .. site.id)
		end
	end

	-- When
	for _, def in Hazards.storms.list do
		local active, warned, before = 0, 0, "calm"
		for second = 0, 2 * Conditions.weatherInterval - 1 do
			local state = Hazards.stormAt(def.site, NOW + second) :: any
			local good = second % Conditions.weatherInterval < Conditions.weatherDuration
			if state.phase == "active" then
				active += 1
				t.ok(not good, def.id .. " never meets the good weather")
				t.ok(before ~= "calm", def.id .. " is announced")
				t.ok(state.left > 0 and state.left <= def.duration, "time left")
			elseif state.phase == "warning" then
				warned += 1
				t.ok(not good and state.nextIn <= Hazards.warn, "warning")
			end
			before = state.phase
		end
		t.eq(active, 2 * def.duration, def.id .. " lasts as long as it says")
		t.eq(warned, 2 * Hazards.warn, def.id .. " warning")
		t.ok(Hazards.warn < def.seconds + def.lethal, "the way to a roof is longer than the warning")
	end

	-- Storms against suits: on its own site the suit of that rocket lasts, the one before does not.
	local function shield(level: number): number
		return Stats.of({ beamer = 0, scanner = 0, pack = 0, suit = level, rocket = 0 }, nil).shield
	end
	t.eq(Stats.of({ beamer = 0, scanner = 0, pack = 0, rocket = 0 } :: any, nil).shield, 1, "an old save has no suit")
	for _, def in Hazards.storms.list do
		local level = Sites.byId[def.site].rocketTier
		t.eq(survive(around({ threat = def, shield = shield(level) }), def.duration), nil, `{def.id}: suit {level} lasts`)
		local time, cause = survive(around({ threat = def, shield = 1 }), def.duration)
		t.ok(time ~= nil and cause == def.id, def.id .. " kills without a suit")
		t.near(time or 0, def.seconds + def.lethal, 1, def.id .. " needs its time")
		t.eq(survive(around({ threat = def, sheltered = true }), def.duration * 3), nil, "a roof keeps it away")
	end
	for index = 2, #Gear.byId.suit.tiers do
		local low, high = Gear.byId.suit.tiers[index - 1], Gear.byId.suit.tiers[index]
		t.ok((high.shield or 0) > (low.shield or 0) and high.price > low.price, "every suit is better")
		for _, climate in Hazards.climates.list do
			t.ok(HazardRules.reach(climate, high.shield or 1) > HazardRules.reach(climate, low.shield or 1) + 50, "and reaches farther")
		end
	end

	-- Climates
	local cold = Hazards.climates.byId.cold
	t.eq(HazardRules.withSeconds(cold, 40).seconds, 40, "a part sets its own time")
	t.eq(HazardRules.withSeconds(cold, "x").seconds, cold.seconds, "nonsense is ignored")
	t.eq(HazardRules.withSeconds(cold, 0 / 0).seconds, cold.seconds, "NaN is ignored")
	t.eq(HazardRules.withSeconds(cold, 0).seconds, 2, "never at once")
	t.near(HazardRules.reach(cold, 1), 16 * (cold.seconds + cold.lethal), 0.01, "reach")

	-- The worst one
	local heat, blizzard = Hazards.climates.byId.heat, Hazards.storms.bySite.glimmer_lake
	local worst, safe = HazardRules.worst({ blizzard, cold }, false)
	t.ok(worst == cold and not safe, "the faster one")
	worst, safe = HazardRules.worst({ blizzard, cold }, true)
	t.ok(worst == cold and not safe, "a roof does not warm")
	worst, safe = HazardRules.worst({ heat, blizzard }, true)
	t.ok(worst ~= nil and safe, "both stay outside")
	worst, safe = HazardRules.worst({}, true)
	t.ok(worst == nil and not safe, "nothing there")

	-- Water and lava
	local time, cause = survive(around({ underWater = true }), 60)
	t.near(time or 0, Hazards.water.air + Hazards.water.lethal, 0.5, "drowning takes its time")
	t.eq(cause, "water", "cause")
	time, cause = survive(around({ inLava = true }), 60)
	t.ok((time or 99) < 2 and cause == "lava", "lava is quick")
	local meters = { air = 0, exposure = 1 }
	t.eq(HazardRules.step(meters, around({}), STEP).damage, 0, "no damage in the open air")
	for _ = 1, 50 do
		HazardRules.step(meters, around({}), STEP)
	end
	t.ok(meters.air == 1 and meters.exposure == 0, "everything recovers")

	-- Texts
	for _, key in { "hazard.warning", "hazard.warning.hint", "hazard.warning.toast", "hazard.storm", "hazard.roof", "hazard.leave", "hazard.hurt", "hazard.shelter", "hazard.over", "hazard.water", "hazard.water.hint", "hazard.lava", "hazard.lava.hint", "hazard.died.water", "hazard.died.lava", "hazard.died.weather", "stat.shield" } do
		t.ok(Strings.texts[key] ~= nil, "text " .. key)
	end
end
