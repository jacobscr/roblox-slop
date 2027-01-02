--!strict
-- Does the ship stand up to what waits at a place? No place is bought or locked: the ship has to be fitted for it. Each rocket
-- carries one more part (Config/Sites `ship.part`) and keeps those of the smaller ones, so its level tells what it withstands.
-- Nobody is held back at a gate. Below the clouds the hull of a ship without the right part gives in after a while:
-- one part short, a straight dive just makes it; two parts short, nobody does. Then the ship goes back to where it came from.
-- The star map reads `check`; the server counts with `strain`. Numbers: Config/Flight `strain`.

local Types = require(script.Parent.Parent.Types)
local Flight = require(script.Parent.Parent.Config.Flight)
local Sites = require(script.Parent.Parent.Config.Sites)

-- `ready` = the ship withstands the place, `mayFly` = the star map takes the player there (never into trouble).
export type Fit = { ready: boolean, mayFly: boolean, danger: string?, part: string? }

local ShipFit = {}

-- How many parts a rocket of this level lacks for a site. 0 = it withstands everything there.
function ShipFit.missing(rocket: number, siteId: string): number
	local site = Sites.byId[siteId]
	return if site then math.max(0, site.rocketTier - rocket) else 0
end

function ShipFit.check(gear: Types.GearLevels, siteId: string): Fit
	local site = Sites.byId[siteId]
	if site == nil then
		return { ready = false, mayFly = false }
	end
	local ready = ShipFit.missing(gear.rocket, siteId) == 0
	local need = site.ship
	return { ready = ready, mayFly = ready, danger = need and need.danger, part = need and need.part }
end

-- Seconds below the clouds until the hull gives in, nil = forever.
function ShipFit.hold(missing: number): number?
	local hold = Flight.strain.hold
	return if missing > 0 then hold[math.min(missing, #hold)] else nil
end

-- The next strain of a hull, 0 = fine, 1 = gives in. `height` above the origin of the site; above the clouds it recovers.
function ShipFit.strain(strain: number, missing: number, height: number, seconds: number): number
	local hold = ShipFit.hold(missing)
	if hold == nil then
		return 0
	elseif height > Flight.site.deck then
		return math.max(0, strain - seconds / Flight.strain.recover)
	end
	return math.min(1, strain + seconds / hold)
end

return table.freeze(ShipFit)
