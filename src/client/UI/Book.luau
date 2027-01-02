--!strict
-- The alien book: one tab per landing site, the species of both catch spots as cards, the chosen one large beside
-- them, and the rewards for complete spots and sites. Chances come from State.getOdds, the table of the server's roll.
-- Unknown species show only their shape and rarity.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Economy = require(Shared.Config.Economy)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Tempers = require(Shared.Config.Tempers)
local Format = require(Shared.Logic.Format)
local Index = require(Shared.Logic.Index)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local Request = require(script.Parent.Parent.Util.Request)
local HiddenSpotController = require(script.Parent.Parent.Controllers.HiddenSpotController)
local AlienCard = require(script.Parent.AlienCard)
local AlienPane = require(script.Parent.AlienPane)
local BookStarsea = require(script.Parent.BookStarsea)
local Celebrate = require(script.Parent.Celebrate)
local Kit = require(script.Parent.Kit)
local Windows = require(script.Parent.Windows)

local C = Kit.C
local NAME = "Book"
local TAB_HEIGHT = 48
local GAP = 8
local CLAIM_WIDTH = 126
local BAR_WIDTH = 220

local Book = {}

type Reward = { root: Frame, bar: any, title: TextLabel, note: TextLabel, button: any, key: string }
type Section = { reward: Reward, grid: Frame, cards: { AlienCard.Card } }
type Pick = { alien: string, spot: string }

local window: Windows.Window? = nil
local pane: AlienPane.Pane? = nil
local list: ScrollingFrame? = nil
local progress: TextLabel? = nil
local tabs: { [string]: any } = {}
local siteReward: Reward? = nil
local drawStarsea: ((siteId: string) -> ())? = nil
local sections: { Section } = {}
local site = Sites.startSite
local pick: Pick? = nil
local waiting = false

local draw: () -> ()

-- Data -----------------------------------------------------------------------

local function entryOf(alienId: string): Types.IndexEntry?
	local profile = State.getProfile()
	return if profile then profile.index[alienId] else nil
end

local function starCount(entry: Types.IndexEntry?): number
	local found, big, special = Index.stars(entry)
	return (if found then 1 else 0) + (if big then 1 else 0) + (if special then 1 else 0)
end

local function sortedPool(spotId: string): { Types.AlienDef }
	local pool: { Types.AlienDef } = {}
	for _, id in Sites.spots.byId[spotId].pool do
		table.insert(pool, Aliens.byId[id])
	end
	table.sort(pool, function(a: Types.AlienDef, b: Types.AlienDef): boolean
		local first, second = Rarities.byId[a.rarity].order, Rarities.byId[b.rarity].order
		return if first == second then a.name < b.name else first < second
	end)
	return pool
end

local function weatherOf(alien: Types.AlienDef): Types.WeatherDef?
	return Conditions.weather.byId[Sites.byId[alien.site].weather]
end

-- A complete spot or site whose reward is still waiting.
local function isWaiting(profile: Types.Profile, key: string): boolean
	return not profile.claimed[key] and Index.isComplete(profile.index, key)
end

local function siteHasReward(profile: Types.Profile, siteId: string): boolean
	if isWaiting(profile, "site:" .. siteId) then
		return true
	end
	for _, spotId in Sites.pages[siteId] do
		if isWaiting(profile, "spot:" .. spotId) then
			return true
		end
	end
	return false
end

-- For the mark on the HUD button.
function Book.hasReward(): boolean
	local profile = State.getProfile()
	if profile then
		for _, def in Sites.bookList do
			if siteHasReward(profile, def.id) then
				return true
			end
		end
	end
	return false
end

-- Claiming ---------------------------------------------------------------------

local function claim(key: string)
	if waiting then
		return
	end
	waiting = true
	draw()
	local reply = Request.call("Index.Claim", key)
	waiting = false
	if reply.ok then
		local luck = reply.luck or 0
		local amount = Format.commas(reply.amount or 0)
		Celebrate.show({
			glyph = "book",
			title = Strings.get("book.complete", {
				name = if luck > 0 then Sites.byId[string.sub(key, 6)].name else Sites.spots.byId[string.sub(key, 6)].name,
			}),
			text = if luck > 0
				then Strings.get("book.reward.site", { amount = amount, luck = Format.luck(luck) })
				else Strings.get("book.reward.spot", { amount = amount }),
		})
	else
		State.showError(reply.error)
	end
	draw()
end

-- Building -----------------------------------------------------------------------

local function layoutReward(reward: Reward)
	local flat = Kit.isSmall() and not reward.button.root.Visible
	reward.root.Size = UDim2.new(1, 0, 0, if flat then 26 else 52)
	-- Phones have no room for bars; the numbers beside the name say the same.
	reward.bar.root.Visible = not Kit.isSmall() and not reward.button.root.Visible
	reward.bar.root.Position = UDim2.new(1, -6, 0, 20)
	reward.title.Size = if flat then UDim2.new(0.43, 0, 0, 25) else UDim2.new(1, -(CLAIM_WIDTH + 12), 0, 25)
	reward.note.Size = if flat then UDim2.new(0.57, -8, 0, 25) else UDim2.new(1, -(CLAIM_WIDTH + 12), 0, 21)
	reward.note.Position = if flat then UDim2.new(0.43, 4, 0, 2) else UDim2.fromOffset(4, 27)
	reward.note.TextXAlignment = if flat then Enum.TextXAlignment.Right else Enum.TextXAlignment.Left
end

local function newReward(parent: Instance, name: string, order: number, height: number): Reward
	local root = Kit.box(parent, { name = name, size = UDim2.new(1, 0, 0, height), order = order })
	local title = Kit.text(root, {
		name = "Title",
		size = 20,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -(CLAIM_WIDTH + 12), 0, 25),
		position = UDim2.fromOffset(4, 2),
	})
	local note = Kit.text(root, {
		name = "Note",
		size = 18,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -(CLAIM_WIDTH + 12), 0, 21),
		position = UDim2.fromOffset(4, 27),
	})
	local bar = Kit.progressBar({ name = "Progress", role = "info", size = UDim2.fromOffset(BAR_WIDTH, 14), parent = root })
	bar.root.AnchorPoint = Vector2.new(1, 0)
	local reward: Reward
	local button = Kit.button({
		name = "Claim",
		text = "",
		textStyle = "small",
		depth = 4,
		size = UDim2.fromOffset(CLAIM_WIDTH, 48),
		anchor = Vector2.new(1, 0.5),
		position = UDim2.new(1, -2, 0.5, 0),
		parent = root,
		onActivated = function()
			claim(reward.key)
		end,
	})
	reward = { root = root, bar = bar, title = title, note = note, button = button, key = "" }
	-- Phones: one line, unless there is something to claim. Every line counts there.
	Kit.onLayout(function()
		layoutReward(reward)
	end)
	return reward
end

local function newSection(parent: Instance, order: number): Section
	local reward = newReward(parent, "Spot", order, 52)
	local grid = Kit.box(parent, { name = "Cards", size = UDim2.new(1, 0, 0, 0), order = order + 1 })
	grid.AutomaticSize = Enum.AutomaticSize.Y
	local layout = Instance.new("UIGridLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.CellSize = UDim2.fromOffset(AlienCard.SIZE.X, AlienCard.SIZE.Y)
	layout.CellPadding = UDim2.fromOffset(GAP, GAP)
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	layout.Parent = grid
	return { reward = reward, grid = grid, cards = {} }
end

-- Drawing -------------------------------------------------------------------------

local function drawReward(reward: Reward, key: string, name: string, found: number, total: number, note: string)
	local profile = State.getProfile()
	reward.key = key
	reward.title.Text = `{name}  {found} / {total}`
	reward.note.Text = note
	reward.bar.setValue(if total > 0 then found / total else 0)
	local claimed = profile ~= nil and profile.claimed[key] == true
	local ready = not claimed and total > 0 and found >= total
	reward.note.TextColor3 = if ready then Kit.Color.good else Kit.Color.textMid
	reward.button.root.Visible = claimed or ready
	reward.button.setText(Strings.get(if claimed then "book.claimed" else "book.claim"))
	reward.button.setRole(if claimed then "done" elseif waiting then "locked" else "go")
	reward.button.setEnabled(ready and not waiting)
	layoutReward(reward)
	if reward == siteReward then
		reward.root.LayoutOrder = if Kit.isSmall() and not reward.button.root.Visible then 100 else 1
	end
end

local function chanceLine(alien: Types.AlienDef, spotId: string): AlienPane.Line
	local odds = State.getOdds(spotId)
	local chance = if odds then odds.aliens[alien.id] or 0 else 0
	if chance > 0 then
		return {
			glyph = Kit.iconGlyph("chances"),
			text = Strings.get("book.chance", { chance = Format.percent(chance), one = Format.oneIn(chance) }),
			color = Kit.Color.textHi,
		}
	end
	return { glyph = Kit.iconGlyph("chances"), text = Strings.get("odds.none"), dim = true }
end

local function conditionLines(alien: Types.AlienDef, lines: { AlienPane.Line })
	if alien.onlyAt == "trace" and pick and Sites.habitats.byId[pick.spot] then
		table.insert(lines, { glyph = Kit.iconGlyph("leaf"), text = Strings.get("book.hint.trace") })
	end
	if alien.night then
		table.insert(lines, { glyph = Kit.iconGlyph("night"), text = Strings.get("book.hint.night") })
	end
	local weather = weatherOf(alien)
	local tideLine = BookStarsea.tideLine(alien.id)
	if alien.weatherOnly and weather then
		table.insert(lines, { glyph = Kit.iconGlyph(weather.id), text = Strings.get("book.hint.weather", { weather = weather.name }) })
	elseif tideLine then
		table.insert(lines, tideLine)
	end
end

local function drawPane()
	local view = pane
	local chosen = pick
	if view == nil or chosen == nil then
		return
	end
	local alien = Aliens.byId[chosen.alien]
	local entry = entryOf(alien.id)
	local known = entry ~= nil
	local lines: { AlienPane.Line } = {}
	local tags: { { text: string, color: Color3, loud: boolean? } } = {}
	local weather = weatherOf(alien)
	table.insert(lines, chanceLine(alien, chosen.spot))
	conditionLines(alien, lines)
	if entry then
		local _, big, special = Index.stars(entry)
		if entry.sh then
			table.insert(tags, { text = Strings.get("reveal.shiny"), color = Kit.Color.shiny, loud = true })
		end
		if entry.wv and weather then
			table.insert(tags, { text = weather.variantName, color = Kit.Color.variant })
		end
		table.insert(lines, {
			glyph = Kit.iconGlyph("pack"),
			text = Strings.get("book.caught", { count = Format.commas(entry.n) })
				.. " · "
				.. Strings.get("book.best", { size = Economy.sizes.byId[entry.best].name }),
		})
		-- The three stars of the card, in the same order.
		local star = Kit.iconGlyph("star")
		table.insert(lines, { glyph = star, text = Strings.get("book.star.found"), color = Kit.Color.good })
		table.insert(lines, { glyph = star, text = Strings.get("book.star.big"), dim = not big, color = if big then Kit.Color.good else nil })
		table.insert(lines, {
			glyph = star,
			text = Strings.get("book.star.special", { variant = if weather then weather.variantName else "" }),
			dim = not special,
			color = if special then Kit.Color.good else nil,
		})
		table.insert(lines, { glyph = Kit.iconGlyph("beamer"), text = Strings.get(Tempers.of(alien.id).hintKey) })
		if not Kit.isSmall() then
			table.insert(lines, { glyph = "💬", text = alien.blurb })
		end
	else
		table.insert(lines, { glyph = Kit.iconGlyph("map"), text = Strings.get("book.hint.spot", { spot = Sites.spots.byId[chosen.spot].name }) })
		if alien.rarity == "mythic" then
			table.insert(lines, { text = Strings.get("book.mythicBonus") })
		end
	end
	view.show({
		key = `{alien.id}:{known}`,
		caught = { u = "", a = alien.id, z = "normal", t = 0 },
		known = known,
		name = if known then alien.name else Strings.get("book.unknown"),
		rarity = alien.rarity,
		tags = tags,
		lines = lines,
	})
end

local function choose(alienId: string, spotId: string)
	if pick and pick.alien == alienId and pick.spot == spotId then
		return
	end
	pick = { alien = alienId, spot = spotId }
	for index, spot in Sites.pages[site] do
		for order, alien in sortedPool(spot) do
			local card = sections[index].cards[order] -- a hidden place has no cards before it is found
			if card then
				card.setSelected(spot == spotId and alien.id == alienId)
			end
		end
	end
	drawPane()
end

local function drawSection(section: Section, spotId: string)
	local profile = State.getProfile()
	if profile == nil then
		return
	end
	local spot = Sites.spots.byId[spotId]
	local found, total = Index.spotProgress(profile.index, spotId)
	local reward = Strings.get("book.reward.short", { amount = Format.commas(Economy.indexRewards.spots[spotId]) })
	local secret = not HiddenSpotController.shouldMark(spotId)
	local name = if secret then Strings.get("hidden.unknown") else spot.name
	drawReward(section.reward, "spot:" .. spotId, name, found, total, Strings.get("book.reward", { reward = reward }))
	local pool = if secret then {} else sortedPool(spotId)
	for order, alien in pool do
		local card = section.cards[order]
		if card == nil then
			card = AlienCard.new(section.grid, function()
				local current = Sites.pages[site][table.find(sections, section) :: number]
				local shown = sortedPool(current)[order]
				if shown then
					choose(shown.id, current)
				end
			end)
			card.button.LayoutOrder = order
			section.cards[order] = card
		end
		local entry = entryOf(alien.id)
		card.button.Visible = true
		card.show({
			alien = alien,
			known = entry ~= nil,
			text = if entry then alien.name else Strings.get("book.unknown"),
			corner = if entry then `×{Format.compact(entry.n)}` else nil,
			stars = starCount(entry),
			selected = pick ~= nil and pick.alien == alien.id and pick.spot == spotId,
		})
	end
	for order = #pool + 1, #section.cards do
		section.cards[order].button.Visible = false
	end
end

draw = function()
	local profile = State.getProfile()
	if window == nil or profile == nil then
		return
	end
	local found = 0
	for _, alien in Aliens.list do
		if profile.index[alien.id] then
			found += 1
		end
	end
	if progress then
		progress.Text = Strings.get("book.found", { found = found, total = #Aliens.list })
	end
	for id, tab in tabs do
		tab.setRole(if id == site then "done" else "neutral")
		tab.badge.Visible = siteHasReward(profile, id)
	end
	local def = Sites.byId[site]
	if siteReward then
		local siteFound, siteTotal = Index.siteProgress(profile.index, site)
		local reward = Strings.get(if Kit.isSmall() then "book.reward.shortLuck" else "book.reward.site", {
			amount = Format.commas(Economy.indexRewards.sites[site]),
			luck = Format.luck(Economy.luck.perCompletedSite),
		})
		drawReward(siteReward, "site:" .. site, def.name, siteFound, siteTotal, Strings.get("book.reward", { reward = reward }))
	end
	for index, section in sections do
		local spotId = Sites.pages[site][index]
		section.reward.root.Visible = spotId ~= nil
		section.grid.Visible = spotId ~= nil and HiddenSpotController.shouldMark(spotId)
		if spotId then
			drawSection(section, spotId)
		end
	end
	if drawStarsea then
		drawStarsea(site)
	end
	drawPane()
	-- The focus belongs on the picked card: gaining it picks a card, so any other place would change the choice.
	for index, spotId in Sites.pages[site] do
		for order, alien in sortedPool(spotId) do
			if pick and pick.spot == spotId and pick.alien == alien.id then
				window.defaultSelection = sections[index].cards[order].button
			end
		end
	end
	if not waiting then
		Windows.keepFocus(window)
	end
end

local function showSite(id: string)
	site = id
	pick = nil
	-- Start with a species the player knows, so the first look is a friendly face.
	local first = Sites.pages[id][1]
	local pool = sortedPool(first)
	pick = { alien = pool[1].id, spot = first }
	for _, alien in pool do
		if State.isKnown(alien.id) then
			pick = { alien = alien.id, spot = first }
			break
		end
	end
	if list then
		list.CanvasPosition = Vector2.zero
	end
	draw()
end

local function newTab(parent: Instance, def: Types.SiteDef, order: number)
	local tab = Kit.button({
		name = "Tab_" .. def.id,
		text = def.name,
		textStyle = "small",
		depth = 4,
		size = UDim2.new(1 / #Sites.bookList, -6, 0, TAB_HEIGHT),
		layoutOrder = order,
		parent = parent,
		onActivated = function()
			showSite(def.id)
		end,
	})
	local badge = Kit.badge(tab.root, "Badge", 22)
	badge.set("!", Kit.Color.gold)
	badge.root.AnchorPoint = Vector2.new(1, 0)
	badge.root.Position = UDim2.new(1, 5, 0, -6)
	badge.root.ZIndex = 12;
	(tab :: any).badge = badge.root
	tabs[def.id] = tab
end

local function build()
	local created = Windows.create({
		name = NAME,
		title = Strings.get("book.title"),
		theme = "rebirth",
		icon = "book",
		size = Vector2.new(1090, 660),
		onChanged = function() end,
	})
	window = created
	progress = Windows.headerPill(created, Kit.iconGlyph("alien"), 176, -3)
	Windows.shortenTitle(created, 176 + 52 + 20)

	local left = Kit.box(created.body, { name = "Left" })
	local right = Kit.box(created.body, { name = "Right", anchor = Vector2.new(1, 0), position = UDim2.fromScale(1, 0) })
	Kit.onLayout(function()
		local wide = if Kit.isSmall() then 262 else 330
		left.Size = UDim2.new(1, -(wide + GAP), 1, 0)
		right.Size = UDim2.new(0, wide, 1, 0)
	end)
	local tabRow = Kit.box(left, { name = "Tabs", size = UDim2.new(1, 0, 0, TAB_HEIGHT + 4) })
	C.list(tabRow, Enum.FillDirection.Horizontal, 6)
	for index, def in Sites.bookList do
		newTab(tabRow, def, index)
	end
	local holder = Kit.box(left, { name = "Holder", size = UDim2.new(1, 0, 1, -(TAB_HEIGHT + 8)), position = UDim2.fromOffset(0, TAB_HEIGHT + 8) })
	local scroller = Kit.scroller(holder, "Species")
	list = scroller
	local whole = newReward(scroller, "Site", 1, 52)
	siteReward = whole
	-- The biggest reward of the site stands first. Phones show the cards first, unless it can be claimed.
	Kit.onLayout(function()
		whole.root.LayoutOrder = if Kit.isSmall() and not whole.button.root.Visible then 100 else 1
	end)
	for _, def in Sites.bookList do
		for index = #sections + 1, #Sites.pages[def.id] do
			sections[index] = newSection(scroller, index * 10)
		end
	end
	drawStarsea = BookStarsea.attach(scroller, 200) -- below everything else
	pane = AlienPane.new(right, false, function() end)
end

function Book.open()
	if not State.isReady() then
		State.showError("loading")
		return
	end
	if window == nil then
		build()
	end
	showSite(State.getSite())
	Windows.open(NAME)
end

function Book.toggle()
	if Windows.isOpen(NAME) then
		Windows.close(NAME)
	else
		Book.open()
	end
end

function Book.start()
	State.changed:Connect(function(key: string)
		if Windows.isOpen(NAME) and (key == "index" or key == "claimed" or key == "stamps" or key == "odds" or key == "conditions" or key == "space") then
			draw()
		end
	end)
end

return Book
