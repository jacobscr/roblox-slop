--!strict
-- FlightHud and SpaceMarkers draw signs on the same screen without knowing each other. Here each says where its signs
-- stand; the less important of two that lie on each other keeps its dot and hides its words.

local SignRoom = {}

type Claim = { x: number, y: number, rank: number }

local WIDTH, HEIGHT = 120, 44 -- units of the interface, between two signs with words

local claims: { [string]: Claim } = {}

-- `rank`: lower = more important. True if the words may stand there.
function SignRoom.take(key: string, x: number, y: number, rank: number, scale: number): boolean
	local own = claims[key]
	if own then
		own.x, own.y, own.rank = x, y, rank
	else
		claims[key] = { x = x, y = y, rank = rank }
	end
	for other, claim in claims do
		if
			other ~= key
			and (claim.rank < rank or claim.rank == rank and other < key)
			and math.abs(claim.x - x) < WIDTH * scale
			and math.abs(claim.y - y) < HEIGHT * scale
		then
			return false
		end
	end
	return true
end

function SignRoom.leave(key: string)
	claims[key] = nil
end

return SignRoom
