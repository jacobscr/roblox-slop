--!strict
-- Sell page of the kiosk. Aliens are grouped by species; Shiny and weather variants get their own row, so a
-- treasure never hides in a pile. "Sell 1" always takes the cheapest of the group. The companion is never sold here.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Economy = require(Shared.Config.Economy)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)
local Value = require(Shared.Logic.Value)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local Request = require(script.Parent.Parent.Util.Request)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Kit = require(script.Parent.Kit)
local Thumb = require(script.Parent.Thumb)

local C = Kit.C
local ROW_HEIGHT = 60
local BUTTON_WIDTH = 132
local WARNING_TEXT = Kit.Color.warning:Lerp(Color3.new(1, 1, 1), 0.35) -- readable at small sizes
local CONFIRM_SECONDS = 3
local CONFIRM_LOCK = 0.6 -- the second half of a double tap is no answer
local CONFIRM_FROM = Rarities.byId.epic.order -- from here on selling asks once more

local KioskSell = {}

type Group = {
	key: string,
	alien: Types.AlienDef,
	shiny: boolean,
	variant: boolean,
	list: { Types.CaughtAlien }, -- cheapest first
	total: number,
	isCompanion: boolean,
}
type Row = {
	root: Frame,
	thumb: Thumb.Thumb,
	name: TextLabel,
	chip: Kit.RarityChip,
	shiny: Frame,
	variant: Frame,
	variantText: TextLabel,
	note: TextLabel,
	one: any,
	all: any,
	group: Group?,
}
type Summary = { root: Frame, title: TextLabel, note: TextLabel, button: any }

local scroll: ScrollingFrame? = nil
local summary: Summary? = nil
local empty: TextLabel? = nil
local rows: { Row } = {}
local waiting = false
local confirmKey: string? = nil -- which button currently asks "Sure?"
local confirmToken = 0
local confirmAt = 0

local draw: () -> ()

-- Data ---------------------------------------------------------------------

local function groupsOf(profile: Types.Profile): { Group }
	local byKey: { [string]: Group } = {}
	local groups: { Group } = {}
	for _, caught in profile.backpack do
		local alien = Aliens.byId[caught.a]
		if alien == nil then
			continue
		end
		local isCompanion = caught.u == profile.companion
		local shiny, variant = caught.sh == true, caught.wv == true
		local key = if isCompanion then "companion" else `{caught.a}:{shiny}:{variant}`
		local group = byKey[key]
		if group == nil then
			group = { key = key, alien = alien, shiny = shiny, variant = variant, list = {}, total = 0, isCompanion = isCompanion }
			byKey[key] = group
			table.insert(groups, group)
		end
		table.insert(group.list, caught)
		group.total += Value.of(caught)
	end
	for _, group in groups do
		table.sort(group.list, function(a: Types.CaughtAlien, b: Types.CaughtAlien): boolean
			return Value.of(a) < Value.of(b)
		end)
	end
	table.sort(groups, function(a: Group, b: Group): boolean
		if a.isCompanion ~= b.isCompanion then
			return b.isCompanion -- the companion goes last
		end
		local first, second = Rarities.byId[a.alien.rarity].order, Rarities.byId[b.alien.rarity].order
		if first ~= second then
			return first > second
		end
		return if a.total == b.total then a.key < b.key else a.total > b.total
	end)
	return groups
end

local function idsOf(list: { Types.CaughtAlien }): { string }
	local ids: { string } = {}
	for _, caught in list do
		table.insert(ids, caught.u)
	end
	return ids
end

-- "Big ×2 · Giant ×1", without the normal ones.
local function sizeNote(list: { Types.CaughtAlien }): string
	local counts: { [string]: number } = {}
	for _, caught in list do
		counts[caught.z] = (counts[caught.z] or 0) + 1
	end
	local parts: { string } = {}
	for _, size in Economy.sizes.list do
		local count = counts[size.id]
		if count and size.id ~= "normal" then
			table.insert(parts, if #list == 1 then size.name else `{size.name} ×{count}`)
		end
	end
	return table.concat(parts, " · ")
end

-- Selling --------------------------------------------------------------------

local function sell(send: () -> Request.Reply)
	if waiting then
		return
	end
	waiting = true
	confirmKey = nil
	draw()
	local reply = send()
	waiting = false
	if reply.ok then
		AudioController.play("ui.coins")
		State.showToast("success", "kiosk.sold", { amount = Format.compact(reply.amount or 0) })
	else
		State.showError(reply.error)
	end
	draw()
end

-- Rare treasures: the first tap only asks, the second one within 3 s sells.
local function confirmed(key: string, needed: boolean): boolean
	if not needed then
		return true
	elseif confirmKey == key then
		return os.clock() - confirmAt >= CONFIRM_LOCK
	end
	confirmKey = key
	confirmAt = os.clock()
	confirmToken += 1
	local token = confirmToken
	draw()
	task.delay(CONFIRM_SECONDS, function()
		if token == confirmToken and confirmKey == key then
			confirmKey = nil
			draw()
		end
	end)
	return false
end

local function isPrecious(group: Group): boolean
	return group.shiny or Rarities.byId[group.alien.rarity].order >= CONFIRM_FROM
end

local function sellFrom(row: Row, everything: boolean)
	local group = row.group
	if waiting or group == nil or group.isCompanion then
		return
	end
	if confirmed(group.key .. (if everything then ":all" else ":one"), isPrecious(group)) then
		local ids = if everything then idsOf(group.list) else { group.list[1].u }
		sell(function()
			return Request.call("Inv.Sell", ids)
		end)
	end
end

-- Building -------------------------------------------------------------------

local function newRow(parent: Instance, order: number): Row
	local card = C.Card({ name = "Group", size = UDim2.new(1, 0, 0, ROW_HEIGHT), layout = "none", padding = 0, layoutOrder = order, parent = parent })
	local content = card.content
	local thumb = Thumb.new(content, 48)
	thumb.root.AnchorPoint = Vector2.new(0, 0.5)
	thumb.root.Position = UDim2.new(0, 8, 0.5, 0)
	local name = Kit.text(content, {
		name = "Name",
		size = 22,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -(BUTTON_WIDTH * 2 + 96), 0, 26),
		position = UDim2.fromOffset(66, 3),
	})
	local line = Kit.box(content, { name = "Line", size = UDim2.new(1, -(BUTTON_WIDTH * 2 + 96), 0, 26), position = UDim2.fromOffset(66, 30) })
	C.list(line, Enum.FillDirection.Horizontal, 6, Enum.HorizontalAlignment.Left)
	local chip = Kit.rarityChip(line, 1, Kit.TextSize.body)
	local shiny, shinyText = Kit.tag(line, "Shiny", Kit.Color.shiny, 2, true)
	shinyText.Text = Strings.get("reveal.shiny")
	shinyText.TextSize = Kit.TextSize.body
	local variant, variantText = Kit.tag(line, "Variant", Kit.Color.variant, 3)
	variantText.TextSize = Kit.TextSize.body
	local note = Kit.text(line, { name = "Note", size = 17, calm = true, color = Kit.Color.textMid, order = 4 })

	local row: Row
	local function button(id: string, offset: number, everything: boolean): any
		return Kit.button({
			name = id,
			text = "",
			role = "neutral",
			textStyle = "small",
			depth = 4,
			size = UDim2.fromOffset(BUTTON_WIDTH, 52),
			anchor = Vector2.new(1, 0.5),
			position = UDim2.new(1, -offset, 0.5, 0),
			parent = content,
			onActivated = function()
				sellFrom(row, everything)
			end,
		})
	end
	row = {
		root = card.root,
		thumb = thumb,
		name = name,
		chip = chip,
		shiny = shiny,
		variant = variant,
		variantText = variantText,
		note = note,
		one = button("SellOne", BUTTON_WIDTH + 20, false),
		all = button("SellGroup", 8, true),
		group = nil :: Group?,
	}
	return row
end

local function drawButton(button: any, key: string, text: string)
	local asking = confirmKey == key
	button.setText(if asking then Strings.get("common.sure") else text)
	button.setRole(if waiting then "locked" elseif asking then "danger" else "neutral")
	button.setEnabled(not waiting)
end

local function drawRow(row: Row, group: Group)
	local rarity = Rarities.byId[group.alien.rarity]
	local count = #group.list
	row.group = group
	row.root.Visible = true
	row.thumb.show(group.alien, true, group.shiny, group.variant)
	row.name.Text = if count > 1 then `{group.alien.name} ×{count}` else group.alien.name
	row.chip.set(group.alien.rarity)
	row.shiny.Visible = group.shiny
	row.variant.Visible = group.variant
	if group.variant then
		local site = Sites.byId[group.alien.site]
		local weather = site and Conditions.weather.byId[site.weather]
		row.variantText.Text = if weather then weather.variantName else ""
	end

	row.one.root.Visible = not group.isCompanion
	row.all.root.Visible = not group.isCompanion and count > 1
	if group.isCompanion then
		row.note.Text = Strings.get("kiosk.companion")
		row.note.TextColor3 = Kit.Color.good
		return
	end
	local asking = confirmKey == group.key .. ":one" or confirmKey == group.key .. ":all"
	row.note.Text = if asking then Strings.get("kiosk.sellRare", { rarity = rarity.name }) else sizeNote(group.list)
	row.note.TextColor3 = if asking then WARNING_TEXT else Kit.Color.textMid
	-- A single alien keeps its button at the right edge, where the thumb expects it.
	row.one.root.Position = UDim2.new(1, if count > 1 then -(BUTTON_WIDTH + 20) else -8, 0.5, 0)
	local cheapest = Kit.price(Value.of(group.list[1]))
	drawButton(row.one, group.key .. ":one", Strings.get(if count > 1 then "kiosk.sellOne" else "kiosk.sellSingle", { amount = cheapest }))
	drawButton(row.all, group.key .. ":all", Strings.get("kiosk.sellGroup", { count = count, amount = Kit.price(group.total) }))
end

local function drawSummary(groups: { Group })
	local view = summary
	if view == nil then
		return
	end
	local count, total, precious = 0, 0, 0
	for _, group in groups do
		if not group.isCompanion then
			count += #group.list
			total += group.total
			if isPrecious(group) then
				precious += #group.list
			end
		end
	end
	view.root.Visible = count > 0
	local asking = confirmKey == "everything"
	view.title.Text = Strings.get("kiosk.inPack", { count = State.getBackpackCount(), max = State.getBackpackCapacity() })
	local note = "kiosk.sellHint"
	if asking then
		note = if precious == 1 then "kiosk.sureOne" else "kiosk.sureAll"
	elseif precious > 0 then
		note = "kiosk.precious"
	end
	view.note.Text = Strings.get(note, { count = precious })
	view.note.TextColor3 = if precious > 0 then WARNING_TEXT else Kit.Color.textMid
	view.button.setText(if asking then Strings.get("common.sure") else Strings.get("kiosk.sellAll", { amount = Kit.price(total) }))
	view.button.setRole(if waiting then "locked" elseif asking then "danger" else "go")
	view.button.setEnabled(not waiting)
	view.button.setCallback(function()
		AudioController.play("ui.click")
		if not waiting and confirmed("everything", precious > 0) then
			sell(function()
				return Request.call("Inv.SellAll")
			end)
		end
	end)
	if empty then
		empty.Visible = #groups == 0
	end
end

draw = function()
	local list = scroll
	local profile = State.getProfile()
	if list == nil or profile == nil then
		return
	end
	local groups = groupsOf(profile)
	drawSummary(groups)
	for index, group in groups do
		local row = rows[index]
		if row == nil then
			row = newRow(list, index)
			rows[index] = row
		end
		drawRow(row, group)
	end
	for index = #groups + 1, #rows do
		rows[index].root.Visible = false
		rows[index].group = nil
	end
end

-- Forgets an open question when the window closes.
function KioskSell.reset()
	confirmKey = nil
	confirmToken += 1
end

function KioskSell.build(body: Instance): { root: ScrollingFrame, draw: () -> (), first: () -> GuiObject? }
	local list = Kit.scroller(body, "Sell")
	scroll = list
	local card = C.Card({ name = "Summary", size = UDim2.new(1, 0, 0, ROW_HEIGHT), layout = "none", padding = 0, layoutOrder = 0, parent = list })
	summary = {
		root = card.root,
		title = Kit.text(card.content, {
			name = "Title",
			size = 22,
			align = Enum.TextXAlignment.Left,
			box = UDim2.new(1, -270, 0, 28),
			position = UDim2.fromOffset(16, 4),
		}),
		note = Kit.text(card.content, {
			name = "Note",
			size = 17,
			calm = true,
			align = Enum.TextXAlignment.Left,
			box = UDim2.new(1, -270, 0, 22),
			position = UDim2.fromOffset(16, 32),
		}),
		button = Kit.C.Button({
			name = "SellAll",
			text = "",
			role = "go",
			textStyle = "small",
			size = UDim2.fromOffset(236, 52),
			anchor = Vector2.new(1, 0.5),
			position = UDim2.new(1, -10, 0.5, 0),
			parent = card.content,
		}),
	}
	Kit.growCaption(summary.button)
	Kit.inlineArt(summary.button.label)
	empty = Kit.text(list, {
		name = "Empty",
		text = Strings.get("pack.empty"),
		size = 22,
		box = UDim2.new(1, 0, 0, 90),
		order = 1,
	})
	return {
		root = list,
		draw = draw,
		first = function(): GuiObject?
			return if summary and summary.root.Visible then summary.button.hit else nil
		end,
	}
end

return KioskSell
