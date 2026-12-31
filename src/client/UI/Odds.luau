--!strict
-- Chances at one catch spot, read from State.getOdds: the same table the server draws from.
-- Species the player never caught stay a dark shape with "???".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)
local Luck = require(Shared.Logic.Luck)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local Face = require(script.Parent.Face)
local Kit = require(script.Parent.Kit)
local Windows = require(script.Parent.Windows)

local C = Kit.C
local NAME = "Odds"
local ROW_HEIGHT = 62

-- Fixed order of the luck sources; the texts are Strings "luck.<id>".
local SOURCES = { "scanner", "treat", "weather", "buddy", "index" }

local Odds = {}

type Row = {
	root: Frame,
	face: Face.Face,
	name: TextLabel,
	chip: Kit.RarityChip,
	note: TextLabel,
	percent: TextLabel,
	oneIn: TextLabel,
}

local window: Windows.Window? = nil
local scroll: ScrollingFrame? = nil
local total: TextLabel? = nil
local tags: { [string]: { root: Frame, label: TextLabel } } = {}
local rows: { Row } = {}
local spotId: string? = nil

local function newRow(parent: Instance, order: number): Row
	local card = C.Card({ name = "Row", size = UDim2.new(1, 0, 0, ROW_HEIGHT), layout = "none", padding = 0, layoutOrder = order, parent = parent })
	local content = card.content
	local face = Face.new(content, 46)
	face.root.AnchorPoint = Vector2.new(0, 0.5)
	face.root.Position = UDim2.new(0, 10, 0.5, 0)
	local name = Kit.text(content, {
		name = "Name",
		size = 21,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -260, 0, 26),
		position = UDim2.fromOffset(68, 5),
	})
	local line = Kit.box(content, { name = "Line", size = UDim2.new(1, -230, 0, 26), position = UDim2.fromOffset(68, 32) })
	C.list(line, Enum.FillDirection.Horizontal, 8, Enum.HorizontalAlignment.Left)
	local chip = Kit.rarityChip(line, 1)
	local note = Kit.text(line, { name = "Note", size = 17, calm = true, color = Kit.Color.textMid, order = 2 })
	local percent = Kit.text(content, {
		name = "Percent",
		size = 26,
		align = Enum.TextXAlignment.Right,
		box = UDim2.fromOffset(150, 30),
		position = UDim2.new(1, -14, 0, 4),
		anchor = Vector2.new(1, 0),
	})
	local oneIn = Kit.text(content, {
		name = "OneIn",
		size = 18,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Right,
		box = UDim2.fromOffset(150, 22),
		position = UDim2.new(1, -14, 0, 35),
		anchor = Vector2.new(1, 0),
	})
	return { root = card.root, face = face, name = name, chip = chip, note = note, percent = percent, oneIn = oneIn }
end

-- Why an alien cannot come right now.
local function hintFor(alien: Types.AlienDef): string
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

local function drawRow(row: Row, alien: Types.AlienDef, chance: number)
	local known = State.isKnown(alien.id)
	local here = chance > 0
	row.face.setLook(alien.look, known)
	row.name.Text = if known then alien.name else Strings.get("book.unknown")
	row.chip.set(alien.rarity)
	row.note.Text = if here then "" else hintFor(alien)
	row.percent.Text = if here then Format.percent(chance) else "–"
	row.percent.TextColor3 = if here then Kit.Color.textHi else Kit.Color.textMid
	row.oneIn.Text = if here then Format.oneIn(chance) else Strings.get("odds.none")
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

local function drawLuck(site: string)
	local sources: { [string]: number? } = State.getLuckSources(site) :: any
	if total then
		total.Text = Strings.get("odds.luck", { luck = Format.luck(Luck.total(State.getLuckSources(site))) })
	end
	for _, id in SOURCES do
		local value = sources[id] or 0
		local tag = tags[id]
		tag.root.Visible = value > 0
		tag.label.Text = `{Strings.get("luck." .. id)} {Format.luck(value)}`
	end
end

local function draw()
	local list = scroll
	local id = spotId
	local spot = if id then Sites.spots.byId[id] else nil
	local odds = if spot then State.getOdds(spot.id) else nil
	if list == nil or window == nil or spot == nil or odds == nil then
		return
	end
	window.setTitle(spot.name)
	drawLuck(spot.site)
	local pool = sortedPool(spot)
	for index, alien in pool do
		local row = rows[index]
		if row == nil then
			row = newRow(list, index)
			rows[index] = row
		end
		drawRow(row, alien, odds.aliens[alien.id] or 0)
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
		size = Vector2.new(680, 600),
		onChanged = function(isOpen: boolean)
			if not isOpen then
				spotId = nil
			end
		end,
	})
	local list = Kit.scroller(created.body, "List")
	list.Selectable = true -- there is nothing else to focus, so the stick scrolls the list
	created.defaultSelection = list

	local head = Kit.box(list, { name = "Luck", size = UDim2.new(1, 0, 0, 0), order = -1 })
	head.AutomaticSize = Enum.AutomaticSize.Y
	local layout = C.list(head, Enum.FillDirection.Horizontal, 8, Enum.HorizontalAlignment.Left)
	layout.Wraps = true
	total = Kit.text(head, { name = "Total", size = 22, order = 0 })
	for index, id in SOURCES do
		local root, label = Kit.tag(head, id, Kit.Color.good, index)
		tags[id] = { root = root, label = label }
	end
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
		if spotId and (key == "odds" or key == "index" or key == "conditions") then
			draw()
		end
	end)
end

return Odds
