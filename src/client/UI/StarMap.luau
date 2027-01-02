--!strict
-- The star map at the rocket: a card per planet, in it one picture per landing site. Words and button stand in a column on
-- the left, the words on a shade, so that the landscape stays free. A locked site says which rocket it needs and what that costs at the
-- kiosk, an unlocked one has the start button, one that is not built yet says "Opens soon" (Config/Sites `open`).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Conditions = require(Shared.Config.Conditions)
local Gear = require(Shared.Config.Gear)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)
local Index = require(Shared.Logic.Index)
local SiteAccess = require(Shared.Logic.SiteAccess)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local FlightController = require(script.Parent.Parent.Controllers.FlightController)
local TravelController = require(script.Parent.Parent.Controllers.TravelController)
local Kit = require(script.Parent.Kit)
local PlaceArt = require(script.Parent.PlaceArt)
local Windows = require(script.Parent.Windows)

local NAME = "StarMap"
local GAP = 12
local HEAD = 66 -- name, blurb and weather of the planet; gone on a phone
local ROW_GAP = 8
local COLUMN = 212 -- width of the words in a picture
local BUTTON_WIDTH = 118

local StarMap = {}

type SiteRow = { site: Types.SiteDef, root: Frame, note: TextLabel, button: any, check: TextLabel }
type PlanetCard = { planet: Types.PlanetDef, weather: Types.WeatherDef, name: TextLabel, tag: Frame, tagText: TextLabel }

local window: Windows.Window? = nil
local money: TextLabel? = nil
local rows: { SiteRow } = {}
local cards: { PlanetCard } = {}
local loop = 0 -- only the newest clock runs, also after a quick close and reopen

local function fly(site: Types.SiteDef)
	Windows.close(NAME)
	if FlightController.isActive() then
		task.spawn(FlightController.autopilot, site.id)
	else
		task.spawn(TravelController.go, site.id)
	end
end

local function newSiteRow(parent: Instance, site: Types.SiteDef, order: number): SiteRow
	local root = Kit.box(parent, {
		name = site.id,
		size = UDim2.new(1, 0, 0.5, -ROW_GAP / 2),
		position = UDim2.fromScale(0, order - 1),
		anchor = Vector2.new(0, order - 1),
		radius = Kit.Radius.card,
		stroke = 2,
		strokeColor = Kit.Color.line,
	})
	PlaceArt.new(root, site.id, Kit.Radius.card)
	local shade = Kit.box(root, { name = "Shade", color = Kit.Color.ink, radius = Kit.Radius.card, z = 2 })
	local fall = Instance.new("UIGradient")
	fall.Rotation = 35 -- darkest in the corner with the words
	fall.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.12),
		NumberSequenceKeypoint.new(0.3, 0.38),
		NumberSequenceKeypoint.new(0.58, 1),
		NumberSequenceKeypoint.new(1, 1),
	})
	fall.Parent = shade
	local content = Kit.box(root, { name = "Content", z = 3 })
	Kit.text(content, {
		name = "Name",
		text = site.name,
		size = 24,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(0, COLUMN, 0, 30),
		position = UDim2.fromOffset(12, 8),
	})
	local note = Kit.text(content, {
		name = "Note",
		size = 17,
		calm = true,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(0, COLUMN, 0, 40),
		position = UDim2.fromOffset(12, 40),
	})
	note.TextYAlignment = Enum.TextYAlignment.Top
	local button = Kit.button({
		name = "Fly",
		text = "",
		icon = "rocket",
		textStyle = "small",
		size = UDim2.fromOffset(BUTTON_WIDTH, 54),
		parent = content,
		onActivated = function()
			fly(site)
		end,
	})
	Kit.onLayout(function() -- on a phone there is no room below the words
		local side = if Kit.isSmall() then 1 else 0
		note.Size = UDim2.fromOffset(if side == 1 then COLUMN - 26 else COLUMN, 40) -- ends before the button
		button.root.AnchorPoint = Vector2.new(side, 1)
		button.root.Position = UDim2.new(side, if side == 1 then -10 else 12, 1, -12)
	end)
	local check = Kit.glyph(content, "Check", Kit.iconGlyph("check"), 40)
	check.AnchorPoint = Vector2.new(1, 0)
	check.Position = UDim2.new(1, -12, 0, 10)
	return { site = site, root = root, note = note, button = button, check = check }
end

local function newPlanet(parent: Instance, planet: Types.PlanetDef, order: number)
	local root = Kit.box(parent, {
		name = planet.id,
		size = UDim2.new(0.5, -GAP / 2, 1, 0),
		position = if order == 1 then UDim2.new() else UDim2.fromScale(1, 0),
		anchor = Vector2.new(order - 1, 0),
	})
	local name = Kit.text(root, { name = "Name", text = planet.name, size = 30, align = Enum.TextXAlignment.Left, position = UDim2.fromOffset(4, 0) })
	local blurb = Kit.text(root, {
		name = "Blurb",
		text = planet.blurb,
		size = 17,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		position = UDim2.fromOffset(4, 38),
	})
	local weather = Conditions.weather.byId[Sites.byId[planet.sites[1]].weather]
	local tag, tagText = Kit.tag(root, "Weather", weather.color, 1)
	tag.AnchorPoint = Vector2.new(1, 0)
	tag.Position = UDim2.new(1, 0, 0, 5)
	tagText.TextSize = Kit.TextSize.body
	local list = Kit.box(root, { name = "Sites" })
	for index, siteId in planet.sites do
		table.insert(rows, newSiteRow(list, Sites.byId[siteId], index))
	end
	table.insert(cards, { planet = planet, weather = weather, name = name, tag = tag, tagText = tagText })
	Kit.onLayout(function()
		local head = if Kit.isSmall() then 0 else HEAD -- on a phone the two places fill the whole card
		blurb.Visible = head > 0
		name.Visible = head > 0
		list.Position = UDim2.fromOffset(0, head)
		list.Size = UDim2.new(1, 0, 1, -head)
	end)
end

local function drawWeather()
	for _, card in cards do
		local active, left = State.getWeather(card.planet.sites[1])
		local soon = State.getNextWeather(card.planet.sites[1])
		local glyph = Kit.iconGlyph(card.weather.id)
		card.tag.Visible = card.name.Visible and (active ~= nil or soon ~= nil)
		if active then
			card.tagText.Text = `{glyph} {Strings.get("map.weatherNow", { name = card.weather.name, time = Format.time(left) })}`
		elseif soon then
			card.tagText.Text = `{glyph} {Strings.get("map.weatherNext", { name = card.weather.name, time = Format.time(soon) })}`
		end
	end
end

local function draw()
	local profile = State.getProfile()
	if window == nil or profile == nil then
		return
	end
	local rocket = State.getStats().rocketTier
	if money then
		money.Text = Format.commas(State.getStardust())
	end
	local focus: GuiObject? = nil
	for _, row in rows do
		local site = row.site
		local here = State.getSite() == site.id
		local ready = SiteAccess.isOpen(site.id)
		local open = ready and rocket >= site.rocketTier
		local found, total = Index.siteProgress(profile.index, site.id)
		if here then
			row.note.Text = Strings.get("map.here")
			row.note.TextColor3 = Kit.Color.good
		elseif not ready then
			row.note.Text = `{Kit.iconGlyph("lock")} {Strings.get("map.soon")}`
			row.note.TextColor3 = Kit.Color.textHi
		elseif open then
			row.note.Text = Strings.get("map.found", { found = found, total = total })
			row.note.TextColor3 = Kit.Color.textHi
		else
			local tier = Gear.byId.rocket.tiers[site.rocketTier + 1]
			local afford = site.rocketTier == rocket + 1 and State.getStardust() >= tier.price
			row.note.Text = Strings.get("map.buyRocket", { name = tier.name })
			row.note.TextColor3 = if afford then Kit.Color.gold else Kit.Color.textHi
		end
		-- Where the player already is, and where nobody can go yet, there is nothing to press.
		row.button.root.Visible = ready and not here
		row.check.Visible = here
		row.button.setIcon(if open then "rocket" else "lock")
		row.button.setText(if open
			then Strings.get("map.fly")
			else Kit.price(Gear.byId.rocket.tiers[site.rocketTier + 1].price))
		row.button.setRole(if open then "go" else "locked")
		row.button.setEnabled(open and not here)
		if open and not here then
			focus = focus or row.button.hit
		end
	end
	window.defaultSelection = focus
	drawWeather()
	Windows.keepFocus(window)
end

local function build()
	local created = Windows.create({
		name = NAME,
		title = Strings.get("map.title"),
		theme = "settings",
		icon = "map",
		size = Vector2.new(980, 600),
		onChanged = function() end,
	})
	window = created
	money = Windows.headerPill(created, Kit.iconGlyph("stardust"), 140, -3)
	Windows.shortenTitle(created, 140 + 52 + 20)
	for index, planet in Sites.planets.list do
		newPlanet(created.body, planet, index)
	end
end

function StarMap.open()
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
		while mine == loop and Windows.isOpen(NAME) do
			drawWeather()
			task.wait(1)
		end
	end)
end

function StarMap.start()
	task.spawn(PlaceArt.preload)
	State.changed:Connect(function(key: string)
		if Windows.isOpen(NAME) and (key == "stats" or key == "site" or key == "conditions" or key == "stardust" or key == "index") then
			draw()
		end
	end)
end

return StarMap
