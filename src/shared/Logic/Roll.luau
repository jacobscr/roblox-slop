--!strict
-- Server-side draw of species, size, shiny and weather variant.

local Types = require(script.Parent.Parent.Types)
local Sites = require(script.Parent.Parent.Config.Sites)
local Economy = require(script.Parent.Parent.Config.Economy)
local Luck = require(script.Parent.Luck)

local Roll = {}

function Roll.alien(rng: Random, odds: Types.OddsTable): string
	local pick = rng:NextNumber()
	for _, entry in odds.list do
		pick -= entry.chance
		if pick < 0 then
			return entry.alien
		end
	end
	-- Only reachable through floating point rounding; common is the harmless fallback.
	return odds.list[1].alien
end

function Roll.size(rng: Random): Types.SizeId
	local pick = rng:NextNumber()
	for _, size in Economy.sizes.list do
		pick -= size.chance
		if pick < 0 then
			return size.id
		end
	end
	return "normal"
end

-- Like Roll.catch, but reuses an odds table. `ctx` must be the one the table was built with.
function Roll.withOdds(rng: Random, odds: Types.OddsTable, ctx: Types.CatchContext): (string, Types.SizeId, boolean, boolean)
	local alienId = Roll.alien(rng, odds)
	local size = Roll.size(rng)
	local shiny = rng:NextNumber() < Economy.shiny.chance
	-- Always drawn, so the number of random calls does not depend on the weather.
	local variantHit = rng:NextNumber() < Economy.weatherVariant.chance

	local weatherVariant = false
	local spot = Sites.spots.byId[odds.spot]
	if spot then
		local site = Sites.byId[spot.site]
		weatherVariant = variantHit and site ~= nil and ctx.weather == site.weather
	end
	return alienId, size, shiny, weatherVariant
end

-- Returns alienId, size, shiny, weatherVariant.
function Roll.catch(rng: Random, spotId: string, ctx: Types.CatchContext): (string, Types.SizeId, boolean, boolean)
	return Roll.withOdds(rng, Luck.odds(spotId, ctx), ctx)
end

-- The very first catch of a new player: always a normal-sized common.
function Roll.firstCatch(rng: Random, spotId: string): (string, Types.SizeId, boolean, boolean)
	local odds = Luck.odds(spotId, { luck = 0, night = false, weather = nil })
	local commons: { string } = {}
	local lowest = odds.list[1].rarity -- common, except where nothing common lives
	for _, entry in odds.list do
		if entry.rarity == lowest then
			table.insert(commons, entry.alien)
		end
	end
	return commons[rng:NextInteger(1, #commons)], "normal", false, false
end

return table.freeze(Roll)
