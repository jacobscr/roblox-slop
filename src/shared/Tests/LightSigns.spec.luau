--!strict
-- Signs, notes and sign stones.

local Shared = script.Parent.Parent
local Aliens = require(Shared.Config.Aliens)
local LightSigns = require(Shared.Config.LightSigns)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Index = require(Shared.Logic.Index)
local Signs = require(Shared.Logic.Signs)

-- All strokes of a sign in one of its eight turned and mirrored forms, moved to the top left.
local function strokes(code: string, form: number): string
	local points: { { x: number, y: number } } = {}
	local minX, minY = 9, 9
	for index = 1, #code do
		local node = tonumber(string.sub(code, index, index)) :: number
		local x, y = (node - 1) % 3, math.floor((node - 1) / 3)
		x = if form % 2 == 1 then 2 - x else x
		y = if math.floor(form / 2) % 2 == 1 then 2 - y else y
		if form >= 4 then
			x, y = y, x
		end
		minX, minY = math.min(minX, x), math.min(minY, y)
		points[index] = { x = x, y = y }
	end
	local list: { string } = {}
	for index = 2, #points do
		local a = (points[index - 1].y - minY) * 3 + points[index - 1].x - minX
		local b = (points[index].y - minY) * 3 + points[index].x - minX
		table.insert(list, `{math.min(a, b)}{math.max(a, b)}`)
	end
	table.sort(list)
	return table.concat(list, ",")
end

return function(t: any)
	local seen: { [string]: string } = {}
	for _, alien in Aliens.list do
		local code = LightSigns.codes[alien.id]
		t.ok(code ~= nil and string.match(code, "^[1-9]+$") ~= nil, `{alien.id} has a sign`)
		t.ok(LightSigns.moments[alien.id] ~= nil, `{alien.id} has a favourite moment`)
		t.ok(Strings.get("moment." .. LightSigns.moments[alien.id]) ~= "moment." .. LightSigns.moments[alien.id], `{alien.id}: text`)
		t.ok(not (alien.night and LightSigns.moments[alien.id] == "day"), `{alien.id} can be met then`)
		local own: { [string]: boolean } = {}
		for form = 0, 7 do
			own[strokes(code, form)] = true
		end
		for key in own do
			t.ok(seen[key] == nil, `{alien.id} looks like {seen[key]}`)
			seen[key] = alien.id
		end
	end

	for _, stone in LightSigns.stones.list do
		t.eq(#stone.signs, 3, stone.id)
		for _, alienId in stone.signs do
			t.eq(Aliens.byId[alienId].site, stone.site, `{stone.id}: {alienId} lives there`)
		end
		if stone.spot then
			t.eq(Sites.spots.byId[stone.spot].hidden, true, `{stone.id} tells of a hidden place`)
		end
		if stone.call then
			t.ok(table.find(Sites.spots.byId[stone.call.at].pool, stone.call.alien) ~= nil, `{stone.id}: lives where it is called`)
		end
	end

	local entry = { n = 1, best = "normal" } :: any
	local index: any = { tuftle = entry, blibbo = entry }
	local stones: { [string]: number } = {}
	t.eq(Signs.read(index, stones, "meadow_1"), false, "one sign is missing")
	index.wadlo = entry
	t.eq(Signs.isTold(stones, "meadow_crown"), false, "nothing told yet")
	t.eq(Signs.read(index, stones, "meadow_1"), true, "read")
	t.eq(Signs.read(index, stones, "meadow_1"), false, "only once")
	t.eq(Signs.isTold(stones, "meadow_crown"), true, "told of the place")
	t.eq(Signs.read(index, stones, "nothing"), false, "unknown stone")
	stones.meadow_3 = 1
	t.eq(Signs.calledAt(stones, "meadow_scree"), "solmellow", "called")
	t.eq(Signs.calledAt(stones, "meadow_grass"), nil, "only at its place")
	t.eq(Signs.answer(stones, "tuftle"), false, "another species does not end it")
	t.eq(Signs.answer(stones, "solmellow"), true, "caught")
	t.eq(Signs.calledAt(stones, "meadow_scree"), nil, "the call is over")

	local isMoment = LightSigns.isMoment
	t.eq(isMoment("tuftle", { luck = 0, night = false }), true, "day")
	t.eq(isMoment("tuftle", { luck = 0, night = true }), false, "not at night")
	t.eq(isMoment("noctulip", { luck = 0, night = true, trace = true }), true, "trace")
	t.eq(isMoment("twinkip", { luck = 0, night = false, weather = "comet_pass" }), false, "another tide")
	t.eq(isMoment("twinkip", { luck = 0, night = false, weather = "solar_wind" }), true, "its tide")

	t.eq(Index.noteCount(nil), 0, "unknown")
	t.eq(Index.noteCount({ n = 3, best = "normal" }), 1, "an old save has no notes of the new kind")
	t.eq(Index.noteCount({ n = 3, best = "giant", sh = true, mo = true, pf = true }), 5, "all five")
end
