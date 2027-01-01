--!strict
-- Chances at one catch spot, read from State.getOdds: the same table the server draws from.
-- Species the player never caught stay a dark shape with "???".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Gear = require(Shared.Config.Gear)
local Grounds = require(Shared.Config.Grounds)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)
local Luck = require(Shared.Logic.Luck)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local Kit = require(script.Parent.Kit)
local Thumb = require(script.Parent.Thumb)
local Windows = require(script.Parent.Windows)

local C = Kit.C
local NAME = "Odds"
local ROW_HEIGHT = 58
local ROW_GAP = 6

-- Fixed order of the luck sources; the texts are Strings "luck.<id>".
local SOURCES = { "scanner", "treat", "weather", "buddy", "index", "hidden", "trace", "fresh" }

local Odds = {}

type Row = {
	root: Frame,
	thumb: Thumb.Thumb,
	name: TextLabel,
	chip: Kit.RarityChip,
	note: TextLabel,
	percent: TextLabel,
	oneIn: TextLabel,
}

local window: Windows.Window? = nil
local scroll: ScrollingFrame? = nil
local head: Frame? = nil
local cells: Frame? = nil
local total: TextLabel? = nil
local tags: { [string]: { root: Frame, label: TextLabel } } = {}
local rows: { Row } = {}
local spotId: string? = nil

-- Narrow enough for two columns on a phone: name and rarity on the left, chance or reason on the right.
local function newRow(parent: Instance, order: number): Row
	local card = Kit.card({ name = "Row", size = UDim2.new(1, 0, 0, ROW_HEIGHT), layout = "none", padding = 0, layoutOrder = order, parent = parent })
	local content = card.content
	local thumb = Thumb.new(content, 46)
	thumb.root.AnchorPoint = Vector2.new(0, 0.5)
	thumb.root.Position = UDim2.new(0, 7, 0.5, 0)
	local name = Kit.text(content, {
		name = "Name",
		size = 21,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -176, 0, 25),
		position = UDim2.fromOffset(62, 3),
	})
	local chip = Kit.rarityChip(content, nil, Kit.TextSize.body)
	chip.root.Position = UDim2.fromOffset(62, 29)
	local note = Kit.text(content, {
		name = "Note",
		size = 16,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Right,
		box = UDim2.fromOffset(130, 44),
		position = UDim2.new(1, -10, 0.5, 0),
		anchor = Vector2.new(1, 0.5),
	})
	local percent = Kit.text(content, {
		name = "Percent",
		size = 24,
		align = Enum.TextXAlignment.Right,
		box = UDim2.fromOffset(110, 28),
		position = UDim2.new(1, -10, 0, 3),
		anchor = Vector2.new(1, 0),
	})
	local oneIn = Kit.text(content, {
		name = "OneIn",
		size = 17,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Right,
		box = UDim2.fromOffset(110, 20),
		position = UDim2.new(1, -10, 0, 32),
		anchor = Vector2.new(1, 0),
	})
	return { root = card.root, thumb = thumb, name = name, chip = chip, note = note, percent = percent, oneIn = oneIn }
end

-- Why an alien cannot come right now.
local function hintFor(alien: Types.AlienDef, inGround: boolean): string
	if inGround and alien.onlyAt == "trace" then
		return Strings.get("book.hint.trace")
	end
	if alien.night and not State.isNight() then
		return Strings.get("book.hint.night")
	elseif alien.weatherOnly then
		local site = Sites.byId[alien.site]
		local weather = site and Conditions.weather.byId[site.weather]
		if weather then
			return Strings.get("book.hint.weather", { weather = weather.name })
		end
	end
	return Strings.get("odds.none")
end

-- In the large grounds the scanner has to be good enough for numbers; who lives there is always shown.
local function needsScanner(): string?
	local level = State.getGear().scanner
	if level >= Grounds.scanner.percent then
		return nil
	end
	return Gear.byId.scanner.tiers[Grounds.scanner.percent + 1].name
end

local function drawRow(row: Row, alien: Types.AlienDef, chance: number, inGround: boolean)
	local known = State.isKnown(alien.id)
	local here = chance > 0
	row.thumb.show(alien, known)
	row.name.Text = if known then alien.name else Strings.get("book.unknown")
	row.chip.set(alien.rarity)
	local scanner = if inGround then needsScanner() else nil
	row.note.Text = if not here then hintFor(alien, inGround) elseif scanner then Strings.get("odds.scanner", { scanner = scanner }) else ""
	row.percent.Text = if here and scanner == nil then Format.percent(chance) else ""
	row.oneIn.Text = if here and scanner == nil then Format.oneIn(chance) else ""
	row.root.Visible = true
end

local function sortedPool(spot: Types.SpotDef): { Types.AlienDef }
	local pool: { Types.AlienDef } = {}
	for _, id in spot.pool do
		local alien = Aliens.byId[id]
		if alien then
			table.insert(pool, alien)
		end
	end
	table.sort(pool, function(a: Types.AlienDef, b: Types.AlienDef): boolean
		local first, second = Rarities.byId[a.rarity].order, Rarities.byId[b.rarity].order
		return if first == second then a.name < b.name else first < second
	end)
	return pool
end

local function drawLuck(site: string, spot: string)
	local sources: { [string]: number? } = State.getLuckSources(site, spot) :: any
	local luck = Luck.total(State.getLuckSources(site, spot))
	if head then
		head.Visible = luck > 0
	end
	if total then
		total.Text = Strings.get("odds.luck", { luck = Format.luck(luck) })
	end
	for _, id in SOURCES do
		local value = sources[id] or 0
		local tag = tags[id]
		tag.root.Visible = value > 0
		tag.label.Text = `{Strings.get("luck." .. id)} {Format.luck(value)}`
	end
end

local function draw()
	local list = cells
	local id = spotId
	local spot = if id then Sites.spots.byId[id] else nil
	local odds = if spot then State.getOdds(spot.id) else nil
	if list == nil or window == nil or spot == nil or odds == nil then
		return
	end
	window.setTitle(Strings.get("odds.titleAt", { name = spot.name }))
	drawLuck(spot.site, spot.id)
	local pool = sortedPool(spot)
	for index, alien in pool do
		local row = rows[index]
		if row == nil then
			row = newRow(list, index)
			rows[index] = row
		end
		drawRow(row, alien, odds.aliens[alien.id] or 0, spot.kind == "ground")
	end
	for index = #pool + 1, #rows do
		rows[index].root.Visible = false
	end
end

local function build(): Windows.Window
	local created = Windows.create({
		name = NAME,
		title = Strings.get("odds.title"),
		theme = "codes",
		icon = "chances",
		size = Vector2.new(760, 556),
		onChanged = function(isOpen: boolean)
			if not isOpen then
				spotId = nil
			end
		end,
	})
	local list = Kit.scroller(created.body, "List")
	list.Selectable = true -- there is nothing else to focus, so the stick scrolls the list
	created.defaultSelection = list

	local luckRow = Kit.box(list, { name = "Luck", size = UDim2.new(1, 0, 0, 0), order = -1 })
	luckRow.AutomaticSize = Enum.AutomaticSize.Y
	local layout = C.list(luckRow, Enum.FillDirection.Horizontal, 8, Enum.HorizontalAlignment.Left)
	layout.Wraps = true
	total = Kit.text(luckRow, { name = "Total", size = 22, order = 0 })
	for index, id in SOURCES do
		local root, label = Kit.tag(luckRow, id, Kit.Color.good, index)
		label.TextSize = Kit.TextSize.body
		tags[id] = { root = root, label = label }
	end
	head = luckRow

	local rowsFrame = Kit.box(list, { name = "Rows", size = UDim2.new(1, 0, 0, 0), order = 0 })
	rowsFrame.AutomaticSize = Enum.AutomaticSize.Y
	local grid = Instance.new("UIGridLayout")
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.CellPadding = UDim2.fromOffset(ROW_GAP, ROW_GAP)
	grid.Parent = rowsFrame
	Kit.onLayout(function()
		grid.CellSize = if Kit.isSmall()
			then UDim2.new(0.5, -ROW_GAP / 2, 0, ROW_HEIGHT)
			else UDim2.new(1, 0, 0, ROW_HEIGHT)
	end)
	cells = rowsFrame

	Kit.text(list, {
		name = "Rounded",
		text = Strings.get("odds.rounded"),
		size = 17,
		calm = true,
		color = Kit.Color.textMid,
		order = 1000,
	})
	scroll = list
	window = created
	return created
end

function Odds.open(id: string)
	if Sites.spots.byId[id] == nil or not State.isReady() then
		return
	end
	if window == nil then
		build()
	end
	spotId = id
	draw()
	if scroll then
		scroll.CanvasPosition = Vector2.zero
	end
	Windows.open(NAME)
end

function Odds.start()
	State.changed:Connect(function(key: string)
		if spotId and (key == "odds" or key == "index" or key == "conditions" or key == "gear") then
			draw()
		end
	end)
end

return Odds
