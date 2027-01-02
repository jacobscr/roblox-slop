--!strict
-- Ships and places: every place past the start asks for a part, the next rocket brings it, and an unfit ship that is one
-- part short just makes it down when it dives straight, two parts short never.
local Shared = script.Parent.Parent
local Flight = require(Shared.Config.Flight)
local Gear = require(Shared.Config.Gear)
local Sites = require(Shared.Config.Sites)
local SpaceZones = require(Shared.Config.SpaceZones)
local Strings = require(Shared.Config.Strings)
local FlightSim = require(Shared.Logic.FlightSim)
local ShipFit = require(Shared.Logic.ShipFit)

local STEP = 0.1
local PAD_SIDE = 200 -- studs from the middle of a site to a far pad
local PAD_HEIGHT = 40

local function gearWith(rocket: number): any
	return { beamer = 0, scanner = 0, pack = 0, suit = 0, rocket = rocket }
end

-- Seconds from the clouds to a pad by hand: nose down and towards the pad, boost at once, then set down.
local function dive(tier: number): number
	local limits = FlightSim.limits(tier, false)
	local pitch = Flight.handling.maxPitch
	local height, side, time = Flight.site.deck, PAD_SIDE, 0
	while height > PAD_HEIGHT + Flight.landing.hover do
		local speed = if time < Flight.handling.boostTime then limits.boost else limits.cruise
		height -= speed * math.sin(pitch) * STEP
		side = math.max(0, side - speed * math.cos(pitch) * STEP)
		time += STEP
	end
	return time + side / Flight.landing.sideSpeed + Flight.landing.hover / Flight.landing.downSpeed
end

return function(t: any)
	for _, site in Sites.list do
		if site.id == SpaceZones.siteId then
			continue
		end
		local need = site.ship
		t.eq(need ~= nil, site.rocketTier > 0, site.id .. " names its danger and its part")
		for tier = 0, Gear.byId.rocket.maxTier do
			local fit = ShipFit.check(gearWith(tier), site.id)
			t.eq(fit.ready, tier >= site.rocketTier, `{site.id} with rocket {tier}`)
			t.eq(fit.mayFly, fit.ready, "the star map never leads into trouble")
			t.eq(fit.part, if need then need.part else nil, site.id .. " part")
			t.eq(ShipFit.missing(tier, site.id) == 0, fit.ready, site.id .. " missing")
		end
		-- The rocket that the kiosk sells for a place withstands it.
		for _, tier in Gear.byId.rocket.tiers do
			if tier.site == site.id then
				t.eq(ShipFit.missing(tier.tier, site.id), 0, tier.name .. " is made for " .. site.name)
			end
		end
	end
	t.ok(not ShipFit.check(gearWith(3), "nowhere").ready and ShipFit.missing(0, "nowhere") == 0, "unknown place")

	-- Strain.
	local deck = Flight.site.deck
	local one, two = ShipFit.hold(1) :: number, ShipFit.hold(2) :: number
	t.eq(ShipFit.hold(0), nil, "a fit ship holds forever")
	t.eq(ShipFit.hold(3), two, "three short is like two")
	t.eq(ShipFit.strain(0.7, 0, 10, 1), 0, "a fit ship has no strain")
	t.near(ShipFit.strain(0, 1, 100, one / 2), 0.5, 1e-9, "half the time, half the hull")
	t.eq(ShipFit.strain(0.9, 1, 100, one), 1, "never more than broken")
	t.ok(ShipFit.strain(0.5, 1, deck + 1, 1) < 0.5, "recovers above the clouds")
	t.eq(ShipFit.strain(0.1, 1, deck + 1, 60), 0, "never less than fine")
	for tier = 0, Gear.byId.rocket.maxTier do
		local needed = dive(tier)
		t.ok(needed < one * 0.85, `rocket {tier}: a straight dive of {needed} s leaves some air in {one} s`)
		t.ok(needed > one * 0.4, `rocket {tier}: {needed} s of {one} s is still exciting`)
		t.ok(needed > two, `rocket {tier}: nobody dives in {two} s`)
	end
	-- Out again after such a landing, straight up with the Space button.
	t.ok(deck / Flight.launch.climb + Flight.launch.lift / Flight.launch.speed < one / 2, "leaving is no trap")

	for _, key in { "error.ship", "flight.risky", "flight.noAutoLand", "flight.strained", "flight.strain.hint", "flight.strain.above", "stat.ship", "stat.shipSoon" } do
		t.ok(Strings.get(key, { name = "A", part = "B" }) ~= key, key .. " has words")
	end
end
