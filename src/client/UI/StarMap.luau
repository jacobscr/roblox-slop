--!strict
-- The star map at the rocket: both planets as painted cards with their landing sites. A closed site says which rocket
-- it needs and what that costs at the kiosk; an open one has the start button.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Conditions = require(Shared.Config.Conditions)
local Gear = require(Shared.Config.Gear)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)
local Index = require(Shared.Logic.Index)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local FlightController = require(script.Parent.Parent.Controllers.FlightController)
local TravelController = require(script.Parent.Parent.Controllers.TravelController)
local Kit = require(script.Parent.Kit)
local PlanetArt = require(script.Parent.PlanetArt)
local Windows = require(script.Parent.Windows)

local C = Kit.C
local NAME = "StarMap"
local GAP = 12
local ROW_HEIGHT = 74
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
		size = UDim2.new(1, 0, 0, ROW_HEIGHT),
		order = order,
		color = Kit.Color.ink,
		radius = Kit.Radius.card,
	})
	Kit.glass(root, 0.22)
	Kit.text(root, {
		name = "Name",
		text = site.name,
		size = 22,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -(BUTTON_WIDTH + 30), 0, 28),
		position = UDim2.fromOffset(12, 5),
	})
	local note = Kit.text(root, {
		name = "Note",
		size = 17,
		calm = true,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -(BUTTON_WIDTH + 30), 0, 36),
		position = UDim2.fromOffset(12, 33),
	})
	note.TextYAlignment = Enum.TextYAlignment.Top
	local button = Kit.button({
		name = "Fly",
		text = "",
		icon = "rocket",
		textStyle = "small",
		size = UDim2.fromOffset(BUTTON_WIDTH, 54),
		anchor = Vector2.new(1, 0.5),
		position = UDim2.new(1, -10, 0.5, 0),
		parent = root,
		onActivated = function()
			fly(site)
		end,
	})
	local check = Kit.glyph(root, "Check", Kit.iconGlyph("check"), 40)
	check.AnchorPoint = Vector2.new(1, 0.5)
	check.Position = UDim2.new(1, -48, 0.5, 0)
	return { site = site, root = root, note = note, button = button, check = check }
end

local function newPlanet(parent: Instance, planet: Types.PlanetDef, order: number)
	local root = Kit.box(parent, {
		name = planet.id,
		size = UDim2.new(0.5, -GAP / 2, 1, 0),
		position = if order == 1 then UDim2.new() else UDim2.fromScale(1, 0),
		anchor = Vector2.new(order - 1, 0),
		radius = Kit.Radius.panel,
		stroke = 2,
		strokeColor = Kit.Color.line,
	})
	PlanetArt.new(root, planet.id, Kit.Radius.panel)
	local content = Kit.box(root, { name = "Content", z = 2 })
	C.pad(content, 8, 10, 10, 10)
	local name = Kit.text(content, { name = "Name", text = planet.name, size = 30, align = Enum.TextXAlignment.Left, position = UDim2.fromOffset(4, 0) })
	local blurb = Kit.text(content, {
		name = "Blurb",
		text = planet.blurb,
		size = 17,
		align = Enum.TextXAlignment.Left,
		position = UDim2.fromOffset(4, 40),
	})
	local weather = Conditions.weather.byId[Sites.byId[planet.sites[1]].weather]
	local tag, tagText = Kit.tag(content, "Weather", weather.color, 1)
	tag.AnchorPoint = Vector2.new(1, 0)
	tag.Position = UDim2.new(1, 0, 0, 5)
	tagText.TextSize = Kit.TextSize.body
	local list = Kit.box(content, { name = "Sites", size = UDim2.new(1, 0, 1, 0) })
	C.list(list, Enum.FillDirection.Vertical, 8, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Bottom)
	for index, siteId in planet.sites do
		table.insert(rows, newSiteRow(list, Sites.byId[siteId], index))
	end
	table.insert(cards, { planet = planet, weather = weather, name = name, tag = tag, tagText = tagText })
	Kit.onLayout(function()
		blurb.Visible = not Kit.isSmall()
		name.Visible = not Kit.isSmall() -- on a phone the two places fill the whole card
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
		local open = rocket >= site.rocketTier
		local found, total = Index.siteProgress(profile.index, site.id)
		if here then
			row.note.Text = Strings.get("map.here")
			row.note.TextColor3 = Kit.Color.good
		elseif open then
			row.note.Text = Strings.get("map.found", { found = found, total = total })
			row.note.TextColor3 = Kit.Color.textMid
		else
			local tier = Gear.byId.rocket.tiers[site.rocketTier + 1]
			local afford = site.rocketTier == rocket + 1 and State.getStardust() >= tier.price
			row.note.Text = Strings.get("map.buyRocket", { name = tier.name })
			row.note.TextColor3 = if afford then Kit.Color.gold else Kit.Color.textMid
		end
		-- Where the player already is, there is nothing to press.
		row.button.root.Visible = not here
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
	State.changed:Connect(function(key: string)
		if Windows.isOpen(NAME) and (key == "stats" or key == "site" or key == "conditions" or key == "stardust" or key == "index") then
			draw()
		end
	end)
end

return StarMap
