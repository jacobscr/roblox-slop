-- S6 to S10: tasks, gift, book rewards, companion, announcement. Real catches and claims, seen from the client.
local TextChatService = game:GetService("TextChatService")
local dev = RS:WaitForChild("DevClient", 10)
local function client(path, name, ...)
	return dev:Invoke("call", path, name, ...)
end
fresh("meadow_flowers")
experienced()
debug("sky", 300)
debug("set", "tutorial", 6)
debug("gear", "beamer", 5)

-- S6 a real catch moves the task, the claim pays once, times the rocket factor
debug("gear", "rocket", 1)
local today = math.floor(workspace:GetServerTimeNow() / 86400)
debug("set", "quests", { day = today, list = { { id = "catch_20", progress = 19, claimed = false }, { id = "rare_3", progress = 0, claimed = false }, { id = "sell_20", progress = 0, claimed = false } } })
local early = call("Quest.Claim", "catch_20")
debug("next", "tuftle", "normal")
play("meadow_flowers")
task.wait(0.4)
local progress = client("State", "getProfile").quests.list[1].progress
local marked = client("UI/Tasks", "hasReward")
local before = debug("get").stardust
local claim, again = call("Quest.Claim", "catch_20"), call("Quest.Claim", "catch_20")
check("S6 task", not early.ok and progress == 20 and marked and claim.ok and claim.amount == 300 and debug("get").stardust == before + 300 and not again.ok, { early = early.error, progress = progress, amount = claim.amount, again = again.error })

-- S7 the gift
local tooEarly = call("Gift.Claim")
debug("gift")
task.wait(0.4)
local ready = client("State", "getGiftLeft")
before = debug("get").stardust
local gift, second = call("Gift.Claim"), call("Gift.Claim")
task.wait(0.4)
check("S7 gift", not tooEarly.ok and ready <= 0.1 and gift.ok and debug("get").stardust == before + (gift.amount or 0) and not second.ok and client("State", "getGiftLeft") > 590, { early = tooEarly.error, amount = gift.amount, treat = gift.treat, second = second.error, next = math.floor(client("State", "getGiftLeft")) })

-- S8 book: the last missing species completes a spot; the whole site adds luck for good
local Sites = require(Shared.Config.Sites)
local index = {}
for _, spot in Sites.byId.pompom_meadow.spots do
	for _, id in Sites.spots.byId[spot].pool do
		if Aliens.byId[id].rarity ~= "mythic" and id ~= "tuftle" then
			index[id] = { n = 1, best = "normal" }
		end
	end
end
debug("set", "index", index)
debug("set", "claimed", {})
local missing = call("Index.Claim", "spot:meadow_flowers")
debug("next", "tuftle", "normal")
play("meadow_flowers")
task.wait(0.4)
local luck0 = client("State", "getLuck")
local rare0 = client("State", "getOdds", "meadow_flowers").aliens.hummbo
local spot = call("Index.Claim", "spot:meadow_flowers")
local luck1 = client("State", "getLuck")
local site = call("Index.Claim", "site:pompom_meadow")
task.wait(0.4)
local luck2 = client("State", "getLuck")
local rare2 = client("State", "getOdds", "meadow_flowers").aliens.hummbo
check("S8 book", not missing.ok and spot.ok and spot.amount == 300 and luck1 == luck0 and site.ok and math.abs(luck2 - luck0 - 0.05) < 1e-6 and not call("Index.Claim", "site:pompom_meadow").ok, { missing = missing.error, spot = spot.amount, site = site.amount, luck = `{luck0} -> {luck2}`, hummbo = `{rare0} -> {rare2}` })

-- S9 companion: right model, bigger when giant, stays close while walking, gone after "stay home"
debug("set", "backpack", {
	{ u = "c1", a = "blibbo", z = "normal", t = 1 },
	{ u = "c2", a = "blibbo", z = "giant", sh = true, t = 2 },
})
local heights = {}
for _, u in { "c1", "c2" } do
	fire("Companion.Set", u)
	task.wait(1.5)
	local model = workspace:FindFirstChild("Companion", true)
	heights[u] = model and model:GetExtentsSize().Y or 0
end
me.Character:FindFirstChildOfClass("Humanoid"):MoveTo(me.Character:GetPivot().Position + Vector3.new(0, 0, 24))
task.wait(3)
local model = workspace:FindFirstChild("Companion", true)
local distance = model and (model:GetPivot().Position - me.Character:GetPivot().Position).Magnitude
fire("Companion.Set", nil)
task.wait(0.8)
check("S9 companion", heights.c1 > 0.5 and heights.c2 > heights.c1 * 1.2 and me:GetAttribute("CompanionId") == nil and distance and distance < 9 and workspace:FindFirstChild("Companion", true) == nil, { normal = heights.c1, giant = heights.c2, distance = distance })

-- S10 announcement of a legendary catch: banner and one chat line
local chat = {}
TextChatService.MessageReceived:Connect(function(message)
	if not message.TextSource then
		table.insert(chat, message.Text)
	end
end)
debug("standAt", "meadow_flowers")
task.wait(0.5)
for _, id in { "blibbo", "mirajoo" } do
	debug("next", id, "normal")
	play("meadow_flowers")
	task.wait(2)
end
-- the own catch has the big card, so the banner is for everybody else's; the preview sends one like that
me.PlayerGui:SetAttribute("StarPalsPreview", "announce")
task.wait(0.8)
local shown = me.PlayerGui:FindFirstChild("Announcement", true)
check("S10 announcement", #chat >= 1 and string.find(chat[1], Aliens.byId.mirajoo.name) ~= nil and shown ~= nil and shown.Visible, { lines = #chat, text = chat[1] and (string.gsub(chat[1], "<[^>]+>", "")) })
