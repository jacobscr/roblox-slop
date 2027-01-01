--!strict
-- "Fresh ground": the first catches in a ground one has not used for a while bring a little more luck. Nothing ever runs
-- empty. One table per player; the server decides, the client keeps the same book to show it.

local Grounds = require(script.Parent.Parent.Config.Grounds)

export type Visits = { [string]: { n: number, last: number } } -- ground id -> catches of this visit, time of the last one

local RULE = Grounds.fresh

local Fresh = {}

function Fresh.isFresh(visits: Visits, groundId: string, now: number): boolean
	local visit = visits[groundId]
	return visit == nil or now - visit.last >= RULE.pause or visit.n < RULE.catches
end

-- After every catch that worked. Forgets what is long over, so the table stays small.
function Fresh.count(visits: Visits, groundId: string, now: number)
	for id, visit in visits do
		if now - visit.last >= RULE.pause then
			visits[id] = nil
		end
	end
	local visit = visits[groundId]
	if visit then
		visit.n += 1
		visit.last = now
	else
		visits[groundId] = { n = 1, last = now }
	end
end

return table.freeze(Fresh)
