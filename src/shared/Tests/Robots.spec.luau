--!strict
-- Who lives in the outposts: robots in many builds and paints, and no alien that can be caught runs around.
local Shared = script.Parent.Parent
local Life = require(Shared.Config.Life)
local Residents = require(Shared.Config.Residents)
local Robots = require(Shared.Config.Robots)
local Townsfolk = require(Shared.Config.Townsfolk)

local KINDS = { "carrier", "surveyor", "gardener", "mechanic", "trader", "marshal", "warden", "courier" }
local PIP_BOTS = 5 -- world: one in the kiosk, four of Meadow3Plan.BOTS

return function(t: any)
	t.ok(table.isfrozen(Life), "switches are frozen")
	t.eq(Life.wildAliens, false, "no wild aliens")
	t.eq(Life.alienScenes, false, "no scenes with aliens")

	-- Builds --------------------------------------------------------------------
	local builds = 0
	for kind, build in Robots.kinds do
		builds += 1
		t.ok(table.find(KINDS, kind) ~= nil, kind .. " is known")
		t.ok(#build.paints >= 3, kind .. " has three paints")
		t.ok(build.height >= 4 and build.height <= 9, kind .. " height")
		local seen: { [string]: boolean } = {}
		for _, paint in build.paints do
			local _, saturation, value = paint:ToHSV()
			t.ok(saturation < 0.78 and value < 0.85, `{kind}: earthy paint {paint:ToHex()}`)
			t.ok(not seen[paint:ToHex()], kind .. " has different paints")
			seen[paint:ToHex()] = true
		end
	end
	t.eq(builds, #KINDS, "eight builds")

	-- Everybody --------------------------------------------------------------------
	local used: { [string]: boolean } = {}
	local pairsSeen: { [string]: string } = {}
	local perSite: { [string]: number } = { pompom_meadow = PIP_BOTS }
	local function check(def: any, place: string)
		local look = def.robot
		t.ok(look ~= nil and def.alien == nil, def.id .. " is a robot")
		local build = Robots.kinds[look.kind]
		t.ok(build ~= nil and table.find(build.paints, look.paint) ~= nil, def.id .. " wears a paint of its build")
		t.ok(look.wear >= 0 and look.wear <= 1, def.id .. " wear")
		t.ok(look.height > 0 and math.abs(look.height / build.height - 1) < 0.2, def.id .. " height")
		local key = `{place} {look.kind} {look.paint:ToHex()}`
		t.ok(pairsSeen[key] == nil, `{def.id} looks like {pairsSeen[key] or "nobody"}`)
		pairsSeen[key] = def.id
		used[look.kind] = true
	end
	for _, def in Residents.list do
		check(def, def.site)
		perSite[def.site] = (perSite[def.site] or 0) + 1
	end
	for _, def in Townsfolk.list do
		check(def, def.site)
		perSite[def.site] = (perSite[def.site] or 0) + 1
	end
	for _, kind in KINDS do
		t.ok(used[kind] == true, kind .. " has somebody who is one")
	end
	t.ok(perSite.pompom_meadow >= 12 and perSite.pompom_meadow <= 16, `12 to 16 robots on Bubble Meadow: {perSite.pompom_meadow}`)
	t.eq(perSite.pompom_dunes, 8, "eight robots on Pink Dunes, one of each build")
end
