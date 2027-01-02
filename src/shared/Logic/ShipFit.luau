--!strict
-- Does the ship stand up to what waits at a place? A place is never bought: the ship has to be fitted for it.
-- The star map reads only this. `ready` = the ship withstands the place, `mayFly` = the map offers the flight.
-- TEMPORARY RULE: the level of the rocket stands for its fitting, until the rules for ship parts replace the inside of
-- `check` (the shape of the answer stays).

local Types = require(script.Parent.Parent.Types)
local Sites = require(script.Parent.Parent.Config.Sites)

export type Fit = { ready: boolean, mayFly: boolean, danger: string?, part: string? }

local ShipFit = {}

function ShipFit.check(gear: Types.GearLevels, siteId: string): Fit
	local site = Sites.byId[siteId]
	if site == nil then
		return { ready = false, mayFly = false }
	end
	local ready = gear.rocket >= site.rocketTier
	local need = site.ship
	return { ready = ready, mayFly = ready, danger = need and need.danger, part = need and need.part }
end

return table.freeze(ShipFit)
