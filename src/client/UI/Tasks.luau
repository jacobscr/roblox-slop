--!strict
-- Pip's three tasks of the day and the play time gift, with claim buttons. New tasks come at 00:00 UTC.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Economy = require(Shared.Config.Economy)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local Format = require(Shared.Logic.Format)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local Request = require(script.Parent.Parent.Util.Request)
local Celebrate = require(script.Parent.Celebrate)
local Kit = require(script.Parent.Kit)
local Pip = require(script.Parent.Pip)
local Windows = require(script.Parent.Windows)

local C = Kit.C
local NAME = "Tasks"
local ROW_HEIGHT, SMALL_ROW = 72, 51 -- four rows fit on a phone without scrolling
local CLAIM_WIDTH = 132
local SECONDS_PER_DAY = 86400

local Tasks = {}

type Row = { root: Frame, title: TextLabel, bar: any, reward: TextLabel, button: any, check: TextLabel, id: string }

local window: Windows.Window? = nil
local giftNote: TextLabel? = nil
local giftBar: any = nil
local giftButton: any = nil
local footer: TextLabel? = nil
local rows: { Row } = {}
local waiting = false
local loop = 0 -- only the newest clock runs, also after a quick close and reopen

local draw: () -> ()

local function factor(): number
	return Economy.rocketMult[State.getStats().rocketTier + 1]
end

local function isDone(quest: Types.QuestProgress): boolean
	return quest.progress >= Economy.quests.byId[quest.id].goal
end

local function today(): number
	return math.floor(workspace:GetServerTimeNow() / SECONDS_PER_DAY)
end

-- For the mark on the HUD button.
function Tasks.hasReward(): boolean
	local profile = State.getProfile()
	if profile == nil then
		return false
	elseif State.getGiftLeft() <= 0 then
		return true
	end
	for _, quest in profile.quests.list do
		if Economy.quests.byId[quest.id] and not quest.claimed and isDone(quest) then
			return true
		end
	end
	return false
end

-- Claiming --------------------------------------------------------------------

local function send(run: () -> ())
	if waiting then
		return
	end
	waiting = true
	draw()
	run()
	waiting = false
	draw()
end

local function claimGift()
	send(function()
		local reply = Request.call("Gift.Claim")
		if not reply.ok then
			State.showError(reply.error)
			return
		end
		local items = { { glyph = "stardust", text = Format.commas(reply.amount or 0) } }
		local treat = if reply.treat then Treats.byId[reply.treat] else nil
		if treat then
			table.insert(items, { glyph = treat.id, text = `{treat.name} ×{reply.count}` })
		end
		Celebrate.show({ glyph = "gift", title = Strings.get("gift.yours"), items = items })
	end)
end

local function claimQuest(id: string)
	send(function()
		local reply = Request.call("Quest.Claim", id)
		if reply.ok then
			Celebrate.show({ glyph = "star", title = Strings.get("quest.doneShort"), items = { { glyph = "stardust", text = `+{Format.commas(reply.amount or 0)}` } } })
		else
			State.showError(reply.error)
		end
	end)
end

-- Building --------------------------------------------------------------------

local function newRow(parent: Instance, name: string, order: number, onClaim: () -> ()): (Frame, TextLabel, any, TextLabel, any)
	local card = C.Card({ name = name, size = UDim2.new(1, 0, 0, ROW_HEIGHT), layout = "none", padding = 0, layoutOrder = order, parent = parent })
	local content = card.content
	local title = Kit.text(content, {
		name = "Title",
		size = 21,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -(CLAIM_WIDTH + 190), 0, 27),
		position = UDim2.fromOffset(72, 7),
	})
	local bar = C.ProgressBar({
		name = "Progress",
		role = "info",
		size = UDim2.new(1, -(CLAIM_WIDTH + 96), 0, 26),
		parent = content,
	})
	bar.root.Position = UDim2.fromOffset(72, 38)
	local reward = Kit.text(content, {
		name = "Reward",
		size = 20,
		align = Enum.TextXAlignment.Right,
		box = UDim2.fromOffset(110, 27),
		position = UDim2.new(1, -(CLAIM_WIDTH + 24), 0, 7),
		anchor = Vector2.new(1, 0),
	})
	local button = Kit.button({
		name = "Claim",
		text = "",
		textStyle = "small",
		size = UDim2.fromOffset(CLAIM_WIDTH, 54),
		anchor = Vector2.new(1, 0.5),
		position = UDim2.new(1, -10, 0.5, 0),
		parent = content,
		onActivated = onClaim,
	})
	local plate = Kit.box(content, {
		name = "Plate",
		size = UDim2.fromOffset(52, 52),
		position = UDim2.new(0, 10, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
		color = Kit.Color.sunken,
		radius = UDim.new(0, 14),
		stroke = 2,
	})
	local glyph = Kit.glyph(plate, "Icon", Kit.iconGlyph("star"), 38)
	glyph.AnchorPoint = Vector2.new(0.5, 0.5)
	glyph.Position = UDim2.fromScale(0.5, 0.5)
	Kit.onLayout(function()
		local small = Kit.isSmall()
		card.root.Size = UDim2.new(1, 0, 0, if small then SMALL_ROW else ROW_HEIGHT)
		title.Position = UDim2.fromOffset(72, if small then 1 else 7)
		reward.Position = UDim2.new(1, -(CLAIM_WIDTH + 24), 0, if small then 1 else 7)
		bar.root.Position = UDim2.fromOffset(72, if small then 28 else 38)
		bar.root.Size = UDim2.new(1, -(CLAIM_WIDTH + 96), 0, if small then 22 else 26)
		button.root.Size = UDim2.fromOffset(CLAIM_WIDTH, if small then 46 else 54)
		plate.Size = if small then UDim2.fromOffset(44, 44) else UDim2.fromOffset(52, 52)
	end)
	return card.root, title, bar, reward, button
end

-- One picture per kind of task.
local KIND_GLYPH: { [string]: string } = { catch = "beamer", rare = "drop", big = "scanner", sell = "stardust", perfect = "chances", night = "night" }

local function drawRow(row: Row, quest: Types.QuestProgress)
	local def = Economy.quests.byId[quest.id]
	local done = isDone(quest)
	row.id = quest.id
	row.root.Visible = true
	row.title.Text = Strings.get(def.textKey, { goal = def.goal })
	row.bar.setValue(quest.progress / def.goal)
	row.bar.setText(`{quest.progress} / {def.goal}`)
	row.reward.Text = Kit.price(def.reward * factor())
	local icon = row.root:FindFirstChild("Icon", true)
	if icon and icon:IsA("TextLabel") then
		icon.Text = Kit.iconGlyph(KIND_GLYPH[def.kind] or "star")
	end
	local ready = done and not quest.claimed
	-- A finished one steps back behind a green tick, so it never looks like a task that is still going.
	row.check.Visible = quest.claimed
	row.button.root.Visible = not quest.claimed
	row.root.BackgroundTransparency = if quest.claimed then 0.5 else 0
	row.title.TextTransparency = if quest.claimed then 0.35 else 0
	row.reward.TextTransparency = if quest.claimed then 0.5 else 0
	row.button.setText(Strings.get(if quest.claimed then "quest.claimed" elseif done then "book.claim" else "quest.going"))
	row.button.setRole(if ready and not waiting then "go" else "locked")
	row.button.setEnabled(ready and not waiting)
end

local function drawTimes()
	local left = State.getGiftLeft()
	local ready = left <= 0
	if giftNote then
		giftNote.Text = Strings.get(if ready then "gift.ready" else "gift.title")
	end
	if giftBar then
		giftBar.setValue(1 - math.clamp(left / Economy.gift.interval, 0, 1))
		giftBar.setText(if ready then "" else Strings.get("gift.next", { time = Format.time(left) }))
	end
	if giftButton then
		giftButton.setText(Strings.get(if ready then "book.claim" else "quest.going"))
		giftButton.setRole(if ready and not waiting then "go" else "locked")
		giftButton.setEnabled(ready and not waiting)
	end
	if footer then
		local seconds = SECONDS_PER_DAY - workspace:GetServerTimeNow() % SECONDS_PER_DAY
		footer.Text = Strings.get("quest.new", { time = string.format("%d:%02d:%02d", seconds // 3600, seconds // 60 % 60, seconds % 60 // 1) })
	end
end

draw = function()
	local profile = State.getProfile()
	if window == nil or profile == nil then
		return
	end
	local focus: GuiObject? = if State.getGiftLeft() <= 0 then giftButton.hit else nil
	local shown = 0
	-- Around midnight the old list may still be here for a moment; its tasks are over.
	local list = if profile.quests.day >= today() then profile.quests.list else {}
	for _, quest in list do
		if Economy.quests.byId[quest.id] and rows[shown + 1] then
			shown += 1
			drawRow(rows[shown], quest)
			if isDone(quest) and not quest.claimed then
				focus = focus or rows[shown].button.hit
			end
		end
	end
	for index = shown + 1, #rows do
		rows[index].root.Visible = false
		rows[index].button.setEnabled(false)
	end
	drawTimes()
	window.defaultSelection = focus
	if not waiting then
		Windows.keepFocus(window)
	end
end

local function build()
	local created = Windows.create({
		name = NAME,
		title = Strings.get("quest.title"),
		theme = "shop",
		icon = "kiosk",
		size = Vector2.new(820, 470),
		onChanged = function() end,
	})
	window = created
	footer = Windows.headerPill(created, Kit.iconGlyph("clock"), 236, -3)
	footer.TextSize = 19
	Windows.shortenTitle(created, 236 + 52 + 20)
	local icon = created.header:FindFirstChild("Icon_kiosk", true)
	if icon and icon:IsA("GuiObject") then
		local pip = Pip.new(icon, 50)
		pip.root.AnchorPoint = Vector2.new(0.5, 0.5)
		pip.root.Position = UDim2.fromScale(0.5, 0.5)
	end
	local list = Kit.scroller(created.body, "List")
	local root, title, bar, reward, button = newRow(list, "Gift", 0, claimGift)
	giftNote, giftBar, giftButton = title, bar, button
	reward.Text = Strings.get("gift.inside", { glyph = Kit.iconGlyph("stardust") })
	local glyph = root:FindFirstChild("Icon", true)
	if glyph and glyph:IsA("TextLabel") then
		glyph.Text = Kit.iconGlyph("gift")
	end
	for index = 1, Economy.quests.perDay do
		local row: Row
		local rowRoot, rowTitle, rowBar, rowReward, rowButton = newRow(list, "Task" .. index, index, function()
			claimQuest(row.id)
		end)
		local check = Kit.glyph(rowButton.root.Parent, "Check", Kit.iconGlyph("check"), 40)
		check.AnchorPoint = Vector2.new(0.5, 0.5)
		check.Position = UDim2.new(1, -(10 + CLAIM_WIDTH / 2), 0.5, 0)
		row = { root = rowRoot, title = rowTitle, bar = rowBar, reward = rowReward, button = rowButton, check = check, id = "" }
		rows[index] = row
	end
end

function Tasks.open()
	if not State.isReady() then
		State.showError("loading")
		return
	end
	if window == nil then
		build()
	end
	draw()
	Windows.open(NAME)
	loop += 1
	local mine = loop
	task.spawn(function()
		local wasReady = State.getGiftLeft() <= 0
		local day = today()
		while mine == loop and Windows.isOpen(NAME) do
			local ready = State.getGiftLeft() <= 0
			if ready ~= wasReady or today() ~= day then
				wasReady = ready
				day = today()
				draw()
			else
				drawTimes()
			end
			task.wait(1)
		end
	end)
end

function Tasks.toggle()
	if Windows.isOpen(NAME) then
		Windows.close(NAME)
	else
		Tasks.open()
	end
end

function Tasks.start()
	State.changed:Connect(function(key: string)
		if Windows.isOpen(NAME) and (key == "quests" or key == "gift" or key == "stats") then
			draw()
		end
	end)
end

return Tasks
