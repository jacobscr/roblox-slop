-- 7 book, quests, gift, 8 tutorial, companion
fresh()
debug("place", Vector3.new(0, 5, 78))
check("7.1", call("Index.Claim", "spot:meadow_flowers").error == "locked" and call("Index.Claim", "spot:x").error == "invalid")
local Sites = require(Shared.Config.Sites)
local index = {}
local function fillBook(spotId)
	local n = 0
	for _, alien in Aliens.list do
		if table.find(alien.spots, spotId) then
			index[alien.id] = { n = 1, best = "normal" }
			n += 1
		end
	end
	return n
end
local good, count = pcall(fillBook, "meadow_flowers")
if not good then
	for id in Aliens.byId do
		index[id] = { n = 1, best = "normal" }
	end
end
debug("set", "index", index)
local a = call("Index.Claim", "spot:meadow_flowers")
local again = call("Index.Claim", "spot:meadow_flowers")
check("7.2", a.ok and a.amount == 300 and again.error == "claimed", { a = a.amount, aliens = count })
for id in Aliens.byId do
	index[id] = { n = 1, best = "normal" }
end
debug("set", "index", index)
a = call("Index.Claim", "site:pompom_meadow")
check("7.3", a.ok and a.amount == 1000 and a.luck == 0.05, a)
debug("set", "quests", { day = math.floor(os.time() / 86400), list = { { id = "sell_20", progress = 19, claimed = false } } })
check("7.4", call("Quest.Claim", "sell_20").error == "locked")
debug("fill", 1)
debug("kiosk")
task.wait(0.4)
call("Inv.SellAll")
a = call("Quest.Claim", "sell_20")
check("7.5", a.ok and a.amount == 120 and call("Quest.Claim", "sell_20").error == "claimed", a)
check("7.6", call("Quest.Claim", "rare_3").error == "none")
local gift = call("Gift.Claim")
check("7.8a", gift.error == "locked" and gift.left > 0, gift)
debug("gift")
a = call("Gift.Claim")
local next_ = call("Gift.Claim")
check("7.8b", a.ok and a.amount == 50 and a.treat == "speedy_snack" and a.count == 3 and next_.error == "locked" and next_.left > 590, next_)
debug("set", "quests", { day = math.floor(os.time() / 86400) - 1, list = { { id = "sell_20", progress = 5, claimed = false } } })
task.wait(16)
local q = debug("get").quests
check("7.7", q.day == math.floor(os.time() / 86400) and #q.list == 3 and q.list[1].progress == 0)

debug("place", Vector3.new(0, 5, 78))
task.wait(0.5)
debug("reset")
fire("Guide.Reached", 1)
check("8.1a", debug("get").tutorial == 1)
debug("standAt", "meadow_flowers")
task.wait(1)
fire("Guide.Reached", 1)
check("8.1b", debug("get").tutorial == 2)
local b = call("Catch.Begin", "meadow_flowers")
local during = debug("get").tutorial
call("Catch.Finish", b.token, {})
check("8.2", during == 3 and debug("get").tutorial == 2, { during = during })
local f = play("meadow_flowers")
local afterCatch = debug("get").tutorial
debug("kiosk")
task.wait(0.4)
call("Inv.SellAll")
local afterSale = debug("get").tutorial
debug("set", "stardust", 60)
call("Gear.Buy", "beamer")
check("8.3", f.ok and afterCatch == 4 and afterSale == 5 and debug("get").tutorial == 6, { catch = afterCatch, sale = afterSale })
debug("reset")
local step
local connection = Net.on("Guide.Step", function(n) step = n end)
fire("Guide.Skip")
check("8.4", debug("get").tutorial == 6 and step == 0, { step = step })
connection:Disconnect()
local synced = false
connection = Net.on("Data.Sync", function(key) synced = synced or key == "companion" end)
fire("Companion.Set", "falsch")
check("8.5", debug("get").companion == nil and synced)
connection:Disconnect()
