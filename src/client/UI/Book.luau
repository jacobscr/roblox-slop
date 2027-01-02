--!strict
-- The alien book, one open page: on the left the places and, below the open one, its grounds; the chosen alien large in
-- the middle with its facts beside it; at the bottom everybody who lives on that ground. Who is out right now comes from
-- State.getOdds, the table of the server's roll. Nobody is told how rare an alien is, and a species never caught is a
-- question mark (Jacob, 2027-01-02).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Economy = require(Shared.Config.Economy)
local LightSigns = require(Shared.Config.LightSigns)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local SpaceZones = require(Shared.Config.SpaceZones)
local Strings = require(Shared.Config.Strings)
local Tempers = require(Shared.Config.Tempers)
local Format = require(Shared.Logic.Format)
local Index = require(Shared.Logic.Index)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local Request = require(script.Parent.Parent.Util.Request)
local HiddenSpotController = require(script.Parent.Parent.Controllers.HiddenSpotController)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local AlienCard = require(script.Parent.AlienCard)
local AlienPane = require(script.Parent.AlienPane)
local BookStarsea = require(script.Parent.BookStarsea)
local Celebrate = require(script.Parent.Celebrate)
local Kit = require(script.Parent.Kit)
local Windows = require(script.Parent.Windows)

local C = Kit.C
local NAME = "Book"
local PLACE_HEIGHT, GROUND_HEIGHT = 48, 44
local STRIP, STRIP_SMALL = 124, 92
local CARD, CARD_SMALL = Vector2.new(108, 118), Vector2.new(84, 88)
local REWARD_HEIGHT = 48
local SPACE = "space" -- the entry with races and photos below the Starsea

local Book = {}

type Pick = { alien: string, spot: string }
type Entry = { root: TextButton, label: TextLabel, count: TextLabel, dot: Frame }
type Reward = { root: Frame, text: TextLabel, button: Kit.Button, key: string }

local window: Windows.Window? = nil
local pane: AlienPane.Pane? = nil
local strip: ScrollingFrame? = nil
local progress: TextLabel? = nil
local placeList: ScrollingFrame? = nil
local places: { [string]: Entry } = {} -- site id -> line
local grounds: { Entry } = {} -- lines below the open place
local cards: { AlienCard.Card } = {}
local groundReward: Reward? = nil
local siteReward: Reward? = nil
local spacePage: ScrollingFrame? = nil
local drawStarsea: ((siteId: string) -> ())? = nil
local site = Sites.startSite
local ground = Sites.startSpot -- spot id or SPACE
local pick: Pick? = nil
local waiting = false

local draw: () -> ()

-- Data -----------------------------------------------------------------------

local function entryOf(alienId: string): Types.IndexEntry?
	local profile = State.getProfile()
	return if profile then profile.index[alienId] else nil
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

local function newEntry(parent: Instance, name: string, order: number, small: boolean, onPress: () -> ()): Entry
	local root = Instance.new("TextButton")
	root.Name = name
	root.Text = ""
	root.AutoButtonColor = false
	root.BackgroundTransparency = 1
	root.LayoutOrder = order
	root.Size = UDim2.new(1, 0, 0, if small then GROUND_HEIGHT else PLACE_HEIGHT)
	Kit.focusRing(root, Kit.Radius.card)
	local label = Kit.text(root, {
		name = "Name",
		size = if small then 19 else 26,
		title = not small,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, if small then -62 else -16, 1, 0),
		position = UDim2.fromOffset(if small then 16 else 4, 0),
	})
	local count = Kit.text(root, {
		name = "Count",
		size = Kit.TextSize.body,
		calm = true,
		color = Kit.Color.textMid,
		position = UDim2.new(1, -6, 0.5, 0),
		anchor = Vector2.new(1, 0.5),
	})
	local dot = Kit.box(root, {
		name = "Mark",
		size = UDim2.fromOffset(9, 9),
		position = UDim2.new(0, if small then 2 else -8, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
		color = Kit.Color.gold,
		radius = Kit.Radius.round,
	})
	dot.Visible = false
	root.Activated:Connect(function()
		AudioController.play("ui.click")
		onPress()
	end)
	root.Parent = parent
	return { root = root, label = label, count = count, dot = dot }
end

-- "3 / 6 found, reward": one quiet line; the button comes when there is something to take.
local function newReward(parent: Instance, name: string, side: number): Reward
	local root = Kit.box(parent, {
		name = name,
		size = UDim2.new(0.5, -8, 1, 0),
		position = UDim2.fromScale(side, 0),
		anchor = Vector2.new(side, 0),
	})
	C.list(root, Enum.FillDirection.Horizontal, 12, if side == 0 then Enum.HorizontalAlignment.Left else Enum.HorizontalAlignment.Right)
	local reward: Reward
	reward = {
		root = root,
		text = Kit.text(root, { name = "Text", size = Kit.TextSize.body, calm = true, color = Kit.Color.textMid, order = 1 }),
		button = Kit.button({
			name = "Claim",
			text = Strings.get("book.claim"),
			role = "premium",
			textStyle = "small",
			size = UDim2.fromOffset(104, 44),
			layoutOrder = 2,
			parent = root,
			onActivated = function()
				claim(reward.key)
			end,
		}),
		key = "",
	}
	return reward
end

-- Drawing -------------------------------------------------------------------------

local function drawReward(reward: Reward, key: string, name: string, found: number, total: number, note: string)
	local profile = State.getProfile()
	reward.key = key
	local claimed = profile ~= nil and profile.claimed[key] == true
	local ready = not claimed and total > 0 and found >= total
	local last = if claimed then Strings.get("book.claimed") else Strings.get("book.reward", { reward = note })
	reward.text.Text = `{name}  {found} / {total}   {last}`
	reward.text.TextColor3 = if ready then Kit.Color.gold else Kit.Color.textMid
	reward.button.root.Visible = ready
	reward.button.setRole(if waiting then "locked" else "premium")
	reward.button.setEnabled(ready and not waiting)
end

local function conditionLines(alien: Types.AlienDef, lines: { AlienPane.Line })
	if alien.onlyAt == "trace" and pick and Sites.habitats.byId[pick.spot] then
		table.insert(lines, { glyph = Kit.iconGlyph("leaf"), text = Strings.get("book.hint.trace") })
	end
	if alien.night then
		table.insert(lines, { glyph = Kit.iconGlyph("night"), text = Strings.get("book.hint.night") })
	end
	if alien.golden then
		table.insert(lines, { glyph = Kit.iconGlyph("day"), text = Strings.get("book.hint.golden") })
	end
	local weather = weatherOf(alien)
	local tideLine = BookStarsea.tideLine(alien.id)
	if alien.weatherOnly and weather then
		table.insert(lines, { glyph = Kit.iconGlyph(weather.id), text = Strings.get("book.hint.weather", { weather = weather.name }) })
	elseif tideLine then
		table.insert(lines, tideLine)
	end
end

local function factsOf(alien: Types.AlienDef, spotId: string, entry: Types.IndexEntry?): { AlienPane.Line }
	local small = Kit.isSmall()
	local lines: { AlienPane.Line } = {}
	local odds = State.getOdds(spotId)
	local out = odds ~= nil and (odds.aliens[alien.id] or 0) > 0
	local now: AlienPane.Line = {
		caption = Strings.get("book.now"),
		text = Strings.get(if out then "odds.here" else "odds.none"),
		color = if out then Kit.Color.good else nil,
		dim = not out,
	}
	if entry == nil then
		table.insert(lines, { caption = Strings.get("book.lives"), text = Sites.spots.byId[spotId].name })
		table.insert(lines, now)
		conditionLines(alien, lines)
		return lines
	end
	table.insert(lines, now)
	conditionLines(alien, lines)
	if not small then
		table.insert(lines, {
			caption = Strings.get("book.count"),
			text = `{Format.commas(entry.n)}   {Strings.get("book.best", { size = Economy.sizes.byId[entry.best].name })}`,
		})
		table.insert(lines, { caption = Strings.get("book.tip"), text = Strings.get(Tempers.of(alien.id).hintKey) })
	end
	local notes = Index.notes(entry)
	local weather = weatherOf(alien)
	local function goal(key: string, done: boolean, values: { [string]: string | number }?)
		if small and done then
			return -- a phone only has room for what is still open
		end
		table.insert(lines, {
			glyph = Kit.iconGlyph(if done then "check" else "away"),
			text = Strings.get(key, values),
			color = if done then Kit.Color.gold else nil,
			dim = not done,
		})
	end
	local moment = Strings.get("moment." .. LightSigns.moments[alien.id], { weather = if weather then weather.name else "" })
	goal("book.star.found", true)
	goal("book.star.big", notes.big)
	goal("book.star.special", notes.special, { variant = if weather then weather.variantName else "" })
	goal("book.star.moment", notes.moment, { moment = moment })
	goal("book.star.clean", notes.clean)
	return lines
end

local function drawPane()
	local view = pane
	local chosen = pick
	if view == nil then
		return
	elseif chosen == nil then
		view.setEmpty(Strings.get("hidden.unknown"))
		return
	end
	local alien = Aliens.byId[chosen.alien]
	local entry = entryOf(alien.id)
	local known = entry ~= nil
	local tags: { { text: string, color: Color3, loud: boolean? } } = {}
	local weather = weatherOf(alien)
	if entry and entry.sh then
		table.insert(tags, { text = Strings.get("book.shiny"), color = Kit.Color.shiny })
	end
	if entry and entry.wv and weather then
		table.insert(tags, { text = Strings.get("book.variant", { variant = weather.variantName }), color = Kit.Color.variant })
	end
	view.show({
		key = `{alien.id}:{known}`,
		caught = { u = "", a = alien.id, z = "normal", t = 0 },
		known = known,
		name = if known then alien.name else Strings.get("book.unknown"),
		blurb = if known then alien.blurb else nil,
		tags = if Kit.isSmall() then {} else tags,
		lines = factsOf(alien, chosen.spot, entry),
		sign = true,
	})
end

local function choose(alienId: string, spotId: string)
	if pick and pick.alien == alienId and pick.spot == spotId then
		return
	end
	pick = { alien = alienId, spot = spotId }
	for order, alien in sortedPool(spotId) do
		cards[order].setSelected(alien.id == alienId)
	end
	drawPane()
end

local function drawStrip()
	local pool = if pick then sortedPool(ground) else {}
	for order, alien in pool do
		local card = cards[order]
		if card == nil then
			card = AlienCard.new(strip :: ScrollingFrame, function()
				local shown = if ground == SPACE then nil else sortedPool(ground)[order]
				if shown then
					choose(shown.id, ground)
				end
			end)
			card.button.LayoutOrder = order
			cards[order] = card
		end
		local size = if Kit.isSmall() then CARD_SMALL else CARD
		card.setSize(size)
		card.button.Visible = true
		local known = entryOf(alien.id) ~= nil
		card.show({
			alien = alien,
			known = known,
			text = if known then alien.name else Strings.get("book.unknown"),
			selected = pick ~= nil and pick.alien == alien.id,
		})
	end
	for order = #pool + 1, #cards do
		cards[order].button.Visible = false
	end
end

local showGround: (spotId: string) -> ()

local function drawPlaces(profile: Types.Profile)
	for index, def in Sites.bookList do
		local entry = places[def.id]
		local open = def.id == site
		entry.root.LayoutOrder = index * 100
		entry.label.TextColor3 = if open then Kit.Color.textHi else Kit.Color.textMid
		entry.label.TextSize = (if open then 27 else 22) - (if Kit.isSmall() then 6 else 0)
		entry.dot.Visible = not open and siteHasReward(profile, def.id)
	end
	local base = (table.find(Sites.bookList, Sites.byId[site]) or 1) * 100
	local list: { string } = table.clone(Sites.pages[site])
	if site == SpaceZones.siteId then
		table.insert(list, SPACE)
	end
	for index, id in list do
		local entry = grounds[index]
		if entry == nil then
			entry = newEntry(placeList :: ScrollingFrame, "Ground" .. index, 0, true, function()
				local now = if site == SpaceZones.siteId and index > #Sites.pages[site] then SPACE else Sites.pages[site][index]
				showGround(now)
			end)
			grounds[index] = entry
		end
		local secret = id ~= SPACE and not HiddenSpotController.shouldMark(id)
		local found, total = 0, 0
		if id ~= SPACE then
			found, total = Index.spotProgress(profile.index, id)
		end
		entry.root.Visible = true
		entry.root.LayoutOrder = base + index
		entry.label.Text = if id == SPACE
			then Strings.get("book.space")
			elseif secret then Strings.get("hidden.unknown")
			else Sites.spots.byId[id].name
		entry.label.TextColor3 = if id == ground then Kit.Color.gold else Kit.Color.textMid
		entry.label.TextSize = if Kit.isSmall() then 17 else 22
		entry.count.Text = if id == SPACE or secret then "" else `{found} / {total}`
		entry.dot.Visible = id ~= SPACE and isWaiting(profile, "spot:" .. id)
	end
	for index = #list + 1, #grounds do
		grounds[index].root.Visible = false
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
	drawPlaces(profile)
	local isSpace = ground == SPACE
	if spacePage and pane then
		spacePage.Visible = isSpace
		pane.root.Visible = not isSpace
	end
	if groundReward and siteReward then
		groundReward.root.Visible = not isSpace
		if not isSpace then
			local spotFound, spotTotal = Index.spotProgress(profile.index, ground)
			drawReward(
				groundReward,
				"spot:" .. ground,
				if HiddenSpotController.shouldMark(ground) then Sites.spots.byId[ground].name else Strings.get("hidden.unknown"),
				spotFound,
				spotTotal,
				Strings.get("book.reward.short", { amount = Format.commas(Economy.indexRewards.spots[ground]) })
			)
		end
		local siteFound, siteTotal = Index.siteProgress(profile.index, site)
		drawReward(
			siteReward,
			"site:" .. site,
			Sites.byId[site].name,
			siteFound,
			siteTotal,
			Strings.get("book.reward.shortLuck", {
				amount = Format.commas(Economy.indexRewards.sites[site]),
				luck = Format.luck(Economy.luck.perCompletedSite),
			})
		)
		-- A phone has room for one of the two: the ground, unless the place can be claimed.
		if Kit.isSmall() then
			local whole = siteReward.button.root.Visible
			siteReward.root.Visible = whole
			groundReward.root.Visible = not whole and not isSpace
			groundReward.root.Size, siteReward.root.Size = UDim2.fromScale(1, 1), UDim2.fromScale(1, 1)
		end
	end
	if isSpace and drawStarsea then
		drawStarsea(site)
	end
	drawStrip()
	if not isSpace then
		drawPane()
	end
	-- The focus belongs on the picked card: gaining it picks a card, so any other place would change the choice.
	window.defaultSelection = places[site].root
	if pick then
		for order, alien in sortedPool(ground) do
			if pick.alien == alien.id then
				window.defaultSelection = cards[order].button
			end
		end
	end
	if not waiting then
		Windows.keepFocus(window)
	end
end

showGround = function(id: string)
	ground = id
	pick = nil
	if id ~= SPACE and HiddenSpotController.shouldMark(id) then
		-- Start with a species the player knows, so the first look is a friendly face.
		local pool = sortedPool(id)
		pick = { alien = pool[1].id, spot = id }
		for _, alien in pool do
			if State.isKnown(alien.id) then
				pick = { alien = alien.id, spot = id }
				break
			end
		end
	end
	if strip then
		strip.CanvasPosition = Vector2.zero
	end
	draw()
end

local function showSite(id: string, spotId: string?)
	site = id
	local pages = Sites.pages[id]
	showGround(if spotId and table.find(pages, spotId) then spotId else pages[1])
	if placeList then
		placeList.CanvasPosition = Vector2.zero
	end
end

local function build()
	local created = Windows.create({
		name = NAME,
		title = Strings.get("book.title"),
		size = Vector2.new(1360, 720),
	})
	window = created
	progress = Windows.headerPill(created, Kit.iconGlyph("alien"), -3)

	local upper = Kit.box(created.body, { name = "Upper" })
	local left = Kit.box(upper, { name = "Left" })
	local right = Kit.box(upper, { name = "Right", anchor = Vector2.new(1, 0), position = UDim2.fromScale(1, 0) })
	local list = Kit.scroller(left, "Places")
	placeList = list
	local gaps = list:FindFirstChildOfClass("UIListLayout")
	Kit.onLayout(function()
		if gaps then
			gaps.Padding = UDim.new(0, 0)
		end
	end)
	for index, def in Sites.bookList do
		local entry = newEntry(list, "Place_" .. def.id, index * 100, false, function()
			showSite(def.id)
		end)
		entry.label.Text = def.name
		places[def.id] = entry
	end
	pane = AlienPane.new(right, { wide = true, button = false }, function() end)
	local page = Kit.scroller(right, "Space")
	page.Visible = false
	spacePage = page
	drawStarsea = BookStarsea.attach(page, 1)

	local rewards = Kit.box(created.body, { name = "Rewards", size = UDim2.new(1, 0, 0, REWARD_HEIGHT), anchor = Vector2.new(0, 1) })
	groundReward = newReward(rewards, "Ground", 0)
	siteReward = newReward(rewards, "Site", 1)
	local foot = Kit.box(created.body, { name = "Foot", position = UDim2.fromScale(0, 1), anchor = Vector2.new(0, 1) })
	Kit.hairline(foot, UDim2.new())
	local row = Instance.new("ScrollingFrame")
	row.Name = "Species"
	row.BackgroundTransparency = 1
	row.BorderSizePixel = 0
	row.Size = UDim2.fromScale(1, 1)
	row.ScrollingDirection = Enum.ScrollingDirection.X
	row.AutomaticCanvasSize = Enum.AutomaticSize.X
	row.CanvasSize = UDim2.new()
	row.ScrollBarThickness = 2
	row.ScrollBarImageColor3 = Kit.Color.textLow
	row.Selectable = false
	C.list(row, Enum.FillDirection.Horizontal, 8, Enum.HorizontalAlignment.Left, Enum.VerticalAlignment.Top)
	row.Parent = foot
	strip = row

	Kit.onLayout(function()
		local small = Kit.isSmall()
		local height = if small then STRIP_SMALL else STRIP
		local between = if small then 34 else REWARD_HEIGHT
		foot.Size = UDim2.new(1, 0, 0, height)
		rewards.Position = UDim2.new(0, 0, 1, -height)
		rewards.Size = UDim2.new(1, 0, 0, between)
		upper.Size = UDim2.new(1, 0, 1, -(height + between))
		local wide = if small then 196 else 300
		left.Size = UDim2.new(0, wide, 1, 0)
		right.Size = UDim2.new(1, -(wide + 12), 1, 0)
		if Windows.isOpen(NAME) then
			draw()
		end
	end)
end

function Book.open()
	if not State.isReady() then
		State.showError("loading")
		return
	end
	if window == nil then
		build()
	end
	showSite(State.getSite(), State.getSpot())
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
		if Windows.isOpen(NAME) and (key == "index" or key == "claimed" or key == "stamps" or key == "stones" or key == "odds" or key == "conditions" or key == "space") then
			draw()
		end
	end)
end

return Book
