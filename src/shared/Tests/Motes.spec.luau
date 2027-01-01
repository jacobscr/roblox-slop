--!strict
-- The seeds that mark a catch ground: inside the line, one place at least per ground, the nearest ones first.
local Shared = script.Parent.Parent
local GroundMap = require(Shared.Logic.GroundMap)
local Motes = require(Shared.Logic.Motes)

return function(t: any)
	local big = GroundMap.ground("big", "meadow", "Big", { Vector2.new(0, 0), Vector2.new(120, 0), Vector2.new(120, 90), Vector2.new(0, 90) }, 0, 5)
	local tiny = GroundMap.ground("tiny", "meadow", "Tiny", { Vector2.new(200, 0), Vector2.new(206, 0), Vector2.new(206, 6), Vector2.new(200, 6) }, 0, 5)
	local grounds = { big, tiny }
	local places = Motes.places(grounds)
	local count = { 0, 0 }
	for _, place in places do
		count[place.ground] += 1
		t.ok(GroundMap.depth(grounds[place.ground], place.x, place.z) > if place.ground == 1 then Motes.RIM else 1, "inside the line")
	end
	t.ok(count[1] >= 15 and count[1] <= 50, "a loose grid")
	t.eq(count[2], 1, "a small ground has one place")
	t.eq(#Motes.places(grounds), #places, "the same each time")

	local chosen = Motes.choose(places, 10, 10, 400, 6)
	t.eq(#chosen, 6, "not more than the limit")
	local both: { [number]: boolean } = {}
	for _, index in chosen do
		both[places[index].ground] = true
	end
	t.ok(both[1] and both[2], "every ground in view is marked")
	t.eq(#Motes.choose(places, 1000, 1000, 100, 6), 0, "nothing out of view")
end
