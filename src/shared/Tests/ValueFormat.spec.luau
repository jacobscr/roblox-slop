--!strict
local Shared = script.Parent.Parent
local Types = require(Shared.Types)
local Format = require(Shared.Logic.Format)
local Index = require(Shared.Logic.Index)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Value = require(Shared.Logic.Value)

local function caught(id: string, size: Types.SizeId, shiny: boolean?, variant: boolean?): Types.CaughtAlien
	return { u = "x", a = id, z = size, sh = shiny, wv = variant, t = 0 }
end

return function(t: any)
	t.eq(Value.of(caught("tuftle", "normal")), 8, "common 10 x 0.8")
	t.eq(Value.of(caught("tuftle", "tiny")), 5, "4.8 rounds to 5")
	t.eq(Value.of(caught("tuftle", "giant")), 24, "giant x3")
	t.eq(Value.of(caught("solmellow", "normal")), 1500, "legendary")
	t.eq(Value.of(caught("solmellow", "big", true, true)), 14400, "1500 x 1.6 x 3 x 2")
	t.eq(Value.of(caught("razkorn", "normal")), 10000, "mythic")
	t.eq(Value.of(caught("nobody", "normal")), 0, "unknown species is worth nothing")
	t.eq(Value.total({ caught("tuftle", "normal"), caught("solmellow", "normal") }), 1508, "total")
	t.eq(Value.perfectBonus(caught("solmellow", "normal")), 150, "perfect bonus is 10 %")

	t.eq(Format.compact(0), "0", "compact 0")
	t.eq(Format.compact(999), "999", "compact 999")
	t.eq(Format.compact(1000), "1K", "compact 1000")
	t.eq(Format.compact(1200), "1.2K", "compact 1200")
	t.eq(Format.compact(12345), "12.3K", "compact 12345")
	t.eq(Format.compact(100000), "100K", "compact 100000")
	t.eq(Format.compact(999950), "999.9K", "compact rounds down")
	t.eq(Format.compact(2500000), "2.5M", "compact millions")
	t.eq(Format.compact(-1200), "-1.2K", "compact negative")
	t.eq(Format.commas(7), "7", "commas 7")
	t.eq(Format.commas(1234567), "1,234,567", "commas")
	t.eq(Format.oneIn(0.004), "1 in 250", "one in 250")
	t.eq(Format.oneIn(0.5), "1 in 2", "one in 2")
	t.eq(Format.oneIn(0.6), "1 in 1.7", "one in 1.7")
	t.eq(Format.oneIn(0.1), "1 in 10", "one in 10")
	t.eq(Format.oneIn(0.0001), "1 in 10,000", "one in 10,000")
	t.eq(Format.oneIn(0), "-", "one in never")
	t.eq(Format.percent(0.6), "60%", "percent 60")
	t.eq(Format.percent(0.253), "25.3%", "percent 25.3")
	t.eq(Format.percent(0.009), "0.9%", "percent 0.9")
	t.eq(Format.percent(0.0005), "0.05%", "percent 0.05")
	t.eq(Format.percent(1), "100%", "percent 100")
	t.eq(Format.percent(0), "0%", "percent 0")
	t.eq(Format.luck(0.35), "+35%", "luck")
	t.eq(Format.time(0), "00:00", "time 0")
	t.eq(Format.time(75), "01:15", "time 75")
	t.eq(Format.time(59.2), "01:00", "time rounds up")
	t.eq(Format.time(3725), "1:02:05", "time with hours")

	t.eq(Strings.get("catch.success", { name = "Tuftle" }), "Tuftle is your pal now!", "filled text")
	t.eq(Strings.get("pack.count", { count = 3, max = 15 }), "3 / 15", "filled numbers")
	t.eq(Strings.get("no.such.key"), "no.such.key", "unknown key")

	-- Alien book.
	local book: { [string]: Types.IndexEntry } = {}
	local found, total = Index.spotProgress(book, "dunes_rocks")
	t.ok(found == 0 and total == 6, "mythic does not count for the spot")
	found, total = Index.siteProgress(book, "pompom_dunes")
	t.ok(found == 0 and total == 10, "shared species count once")
	for _, alienId in Sites.spots.byId.dunes_rocks.pool do
		if alienId ~= "razkorn" then
			book[alienId] = { n = 1, best = "normal" }
		end
	end
	t.ok(Index.isComplete(book, "spot:dunes_rocks"), "spot complete without the mythic")
	t.ok(not Index.isComplete(book, "site:pompom_dunes"), "site not complete yet")
	t.ok(not Index.isComplete(book, "spot:nowhere"), "unknown key is never complete")
	t.ok(not Index.isComplete(book, "junk"), "junk key is never complete")
	t.eq(Index.completedSites({ ["site:pompom_dunes"] = true, ["spot:dunes_rocks"] = true }), 1, "completed sites")
end
