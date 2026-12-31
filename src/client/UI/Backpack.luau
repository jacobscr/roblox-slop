--!strict
-- The backpack: every caught alien as a card, sorted by value, rarity or age, and the choice who walks along.
-- Selling stays at the kiosk, so nobody sells a treasure by accident out in the world.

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

local Net = require(script.Parent.Parent.Net) :: any
local State = require(script.Parent.Parent.State)
local AlienCard = require(script.Parent.AlienCard)
local AlienPane = require(script.Parent.AlienPane)
local Kit = require(script.Parent.Kit)
local VirtualGrid = require(script.Parent.VirtualGrid)
local Windows = require(script.Parent.Windows)

local C = Kit.C
local NAME = "Backpack"
local SORT_HEIGHT = 48
local SORT_CAPTION = 54
local GAP = 8
-- Short words for the corner of a card; "Normal" says nothing.
local SIZE_COLOR = { tiny = Kit.Color.textMid, big = Kit.Color.textHi, giant = Kit.Color.curious } :: { [string]: Color3 }

type SortId = "value" | "rarity" | "new"
local SORTS: { SortId } = { "value", "rarity", "new" }

local Backpack = {}

local window: Windows.Window? = nil
local pane: AlienPane.Pane? = nil
local grid: VirtualGrid.Grid? = nil
local count: TextLabel? = nil
local sortButtons: { [string]: any } = {}
local sorting: SortId = "value"
local chosen: string? = nil -- u of the picked alien
local waitingFor = 0 -- os.clock() until which the companion button waits for the server

local function orderOf(caught: Types.CaughtAlien): number
	local alien = Aliens.byId[caught.a]
	return if alien then Rarities.byId[alien.rarity].order else 0
end

local function sorted(profile: Types.Profile): { Types.CaughtAlien }
	local list: { Types.CaughtAlien } = {}
	for _, caught in profile.backpack do
		if Aliens.byId[caught.a] then
			table.insert(list, caught)
		end
	end
	table.sort(list, function(a: Types.CaughtAlien, b: Types.CaughtAlien): boolean
		if sorting == "new" and a.t ~= b.t then
			return a.t > b.t
		elseif sorting == "rarity" and orderOf(a) ~= orderOf(b) then
			return orderOf(a) > orderOf(b)
		end
		local first, second = Value.of(a), Value.of(b)
		return if first == second then a.u < b.u else first > second
	end)
	return list
end

local function find(profile: Types.Profile, u: string?): Types.CaughtAlien?
	for _, caught in profile.backpack do
		if caught.u == u then
			return caught
		end
	end
	return nil
end

local function drawPane()
	local profile = State.getProfile()
	local view = pane
	if profile == nil or view == nil then
		return
	end
	local caught = find(profile, chosen)
	local alien = if caught then Aliens.byId[caught.a] else nil
	if caught == nil or alien == nil then
		view.setEmpty(Strings.get("pack.empty"))
		return
	end
	local weather = Conditions.weather.byId[Sites.byId[alien.site].weather]
	local tags: { { text: string, color: Color3, loud: boolean? } } = {}
	if caught.z ~= "normal" then
		table.insert(tags, { text = Economy.sizes.byId[caught.z].name, color = SIZE_COLOR[caught.z] })
	end
	if caught.sh then
		table.insert(tags, { text = Strings.get("reveal.shiny"), color = Kit.Color.shiny, loud = true })
	end
	if caught.wv and weather then
		table.insert(tags, { text = weather.variantName, color = Kit.Color.variant })
	end
	local follows = profile.companion == caught.u
	local lines: { AlienPane.Line } = {
		{
			glyph = Kit.iconGlyph("stardust"),
			text = Strings.get("reveal.value", { amount = Format.commas(Value.of(caught)) }),
			color = Kit.Color.textHi,
		},
		if follows
			then { glyph = "💗", text = Strings.get("kiosk.companion"), color = Kit.Color.good }
			else { glyph = Kit.iconGlyph("sell"), text = Strings.get("pack.sellHint") },
	}
	if not Kit.isSmall() then
		table.insert(lines, { glyph = "💬", text = alien.blurb })
	end
	view.show({
		key = `{caught.a}:{caught.z}:{caught.sh}:{caught.wv}`,
		caught = caught,
		known = true,
		name = alien.name,
		rarity = alien.rarity,
		tags = tags,
		lines = lines,
	})
	local waiting = os.clock() < waitingFor
	view.button.setText(Strings.get(if follows then "pack.unfollow" else "pack.follow"))
	view.button.setRole(if waiting then "locked" elseif follows then "neutral" else "go")
	view.button.setEnabled(not waiting)
end

local function choose(u: string)
	if chosen == u then
		return
	end
	chosen = u
	if grid then
		grid.refresh()
	end
	drawPane()
end

local function draw()
	local profile = State.getProfile()
	local view = grid
	if profile == nil or view == nil or window == nil then
		return
	end
	if count then
		local full = State.isBackpackFull()
		count.Text = Strings.get("pack.count", { count = State.getBackpackCount(), max = State.getBackpackCapacity() })
		count.TextColor3 = if full then Kit.Color.bad else Kit.Color.textHi
	end
	for id, button in sortButtons do
		button.setRole(if id == sorting then "done" else "neutral")
	end
	local list = sorted(profile)
	if find(profile, chosen) == nil then
		chosen = if list[1] then list[1].u else nil
	end
	view.setItems(list)
	drawPane()
	window.defaultSelection = view.first() or sortButtons[sorting].hit
	Windows.keepFocus(window)
end

local function newCell(parent: Instance): VirtualGrid.Cell
	local shown: Types.CaughtAlien? = nil
	local card = AlienCard.new(parent, function()
		if shown then
			choose(shown.u)
		end
	end)
	return {
		button = card.button,
		bind = function(item: any, _index: number)
			local caught = item :: Types.CaughtAlien
			local profile = State.getProfile()
			shown = caught
			card.show({
				alien = Aliens.byId[caught.a],
				known = true,
				shiny = caught.sh,
				variant = caught.wv,
				text = Aliens.byId[caught.a].name,
				corner = if caught.z == "normal" then nil else Economy.sizes.byId[caught.z].name,
				cornerColor = SIZE_COLOR[caught.z],
				price = Kit.price(Value.of(caught)),
				follows = profile ~= nil and profile.companion == caught.u,
				selected = caught.u == chosen,
			})
		end,
	}
end

local function toggleCompanion()
	local profile = State.getProfile()
	if profile == nil or chosen == nil or os.clock() < waitingFor then
		return
	end
	-- The server always answers with the valid companion, also when it refuses.
	waitingFor = os.clock() + 1
	drawPane()
	if profile.companion == chosen then
		Net.fire("Companion.Set")
	else
		Net.fire("Companion.Set", chosen)
	end
	task.delay(1.05, drawPane)
end

local function build()
	local created = Windows.create({
		name = NAME,
		title = Strings.get("pack.title"),
		theme = "daily",
		icon = "pack",
		size = Vector2.new(1090, 660),
		onChanged = function() end,
	})
	window = created
	count = Windows.headerPill(created, Kit.iconGlyph("pack"), 140, -3)
	Windows.shortenTitle(created, 140 + 52 + 20)

	local left = Kit.box(created.body, { name = "Left" })
	local right = Kit.box(created.body, { name = "Right", anchor = Vector2.new(1, 0), position = UDim2.fromScale(1, 0) })
	Kit.onLayout(function()
		local wide = if Kit.isSmall() then 262 else 330
		left.Size = UDim2.new(1, -(wide + GAP), 1, 0)
		right.Size = UDim2.new(0, wide, 1, 0)
	end)
	local row = Kit.box(left, { name = "Sort", size = UDim2.new(1, 0, 0, SORT_HEIGHT + 4) })
	C.list(row, Enum.FillDirection.Horizontal, 6)
	Kit.text(row, { name = "Caption", text = Strings.get("pack.sort"), size = 19, order = 0, box = UDim2.new(0, SORT_CAPTION, 1, 0) })
	for index, id in SORTS do
		sortButtons[id] = Kit.button({
			name = "Sort_" .. id,
			text = Strings.get("pack.sort." .. id),
			textStyle = "small",
			depth = 4,
			size = UDim2.new(1 / #SORTS, -(6 + math.ceil(SORT_CAPTION / #SORTS)), 0, SORT_HEIGHT),
			layoutOrder = index,
			parent = row,
			onActivated = function()
				sorting = id
				if grid then
					grid.toTop()
				end
				draw()
			end,
		})
	end
	local holder = Kit.box(left, { name = "Holder", size = UDim2.new(1, 0, 1, -(SORT_HEIGHT + 8)), position = UDim2.fromOffset(0, SORT_HEIGHT + 8) })
	grid = VirtualGrid.new(holder, { name = "Aliens", cell = AlienCard.SIZE, gap = GAP, create = newCell })
	pane = AlienPane.new(right, true, toggleCompanion)
end

function Backpack.open()
	if not State.isReady() then
		State.showError("loading")
		return
	end
	if window == nil then
		build()
	end
	chosen = nil
	if grid then
		grid.toTop()
	end
	draw()
	Windows.open(NAME)
end

function Backpack.toggle()
	if Windows.isOpen(NAME) then
		Windows.close(NAME)
	else
		Backpack.open()
	end
end

function Backpack.start()
	State.changed:Connect(function(key: string)
		if Windows.isOpen(NAME) and (key == "backpack" or key == "companion" or key == "stats") then
			if key == "companion" then
				waitingFor = 0
			end
			draw()
		end
	end)
end

return Backpack
