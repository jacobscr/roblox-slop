--!strict
-- The part of the alien book that only the Starsea has: which tide a species likes, and below the species the page
-- with races, photo spots and wormholes. Book.luau owns the window and calls the two functions here.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Gear = require(Shared.Config.Gear)
local SpaceAliens = require(Shared.Config.SpaceAliens)
local SpaceZones = require(Shared.Config.SpaceZones)
local Strings = require(Shared.Config.Strings)
local SpaceRules = require(Shared.Logic.SpaceRules)

local SpaceController = require(script.Parent.Parent.Controllers.SpaceController)
local State = require(script.Parent.Parent.State)
local AlienPane = require(script.Parent.AlienPane)
local Kit = require(script.Parent.Kit)

local ROW_HEIGHT, ROW_HEIGHT_SMALL = 34, 28
local PILL = UDim.new(0.5, 0)
local MEDALS = { "bronze", "silver", "gold" }
local MEDAL_COLORS = { Color3.fromRGB(222, 160, 112), Color3.fromRGB(214, 222, 236), Color3.fromRGB(255, 214, 90) }

type Row = { root: Frame, dot: Frame, name: TextLabel, value: TextLabel }

local BookStarsea = {}

-- "Loves Solar Wind", or nil. Three times as common within its rarity while that tide runs.
function BookStarsea.tideLine(alienId: string): AlienPane.Line?
	local id = SpaceAliens.tides[alienId]
	local tide = if id then SpaceZones.tides.byId[id] else nil
	if tide == nil then
		return nil
	end
	local isNow = State.isInSpace() and SpaceController.getTide().active == id
	return {
		text = Strings.get(if isNow then "space.book.tideNow" else "space.book.tide", { tide = tide.name }),
		color = if isNow then Kit.Color.good else tide.color,
	}
end

local function newRow(parent: Instance, order: number): Row
	local root = Kit.box(parent, { name = "Row" .. order, size = UDim2.new(1, 0, 0, ROW_HEIGHT), order = order })
	local dot = Kit.box(root, {
		name = "Dot",
		size = UDim2.fromOffset(14, 14),
		position = UDim2.new(0, 8, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
		color = Kit.Color.sunken,
		radius = PILL,
		stroke = 2,
	})
	return {
		root = root,
		dot = dot,
		name = Kit.text(root, {
			name = "Name",
			size = Kit.TextSize.body,
			calm = true,
			align = Enum.TextXAlignment.Left,
			box = UDim2.new(0.55, -34, 1, 0),
			position = UDim2.fromOffset(34, 0),
		}),
		value = Kit.text(root, {
			name = "Value",
			size = Kit.TextSize.body,
			calm = true,
			color = Kit.Color.textMid,
			align = Enum.TextXAlignment.Right,
			box = UDim2.new(0.45, -8, 1, 0),
			position = UDim2.fromScale(0.55, 0),
		}),
	}
end

local function rocketName(tier: number): string
	return Gear.byId.rocket.tiers[tier + 1].name
end

-- Builds the page once and returns its drawing function: draw(siteId) hides it for every other place.
function BookStarsea.attach(parent: Instance, order: number): (siteId: string) -> ()
	local root = Kit.box(parent, { name = "Starsea", size = UDim2.new(1, 0, 0, 0), order = order })
	root.AutomaticSize = Enum.AutomaticSize.Y
	root.Visible = false
	Kit.C.list(root, Enum.FillDirection.Vertical, 2, Enum.HorizontalAlignment.Left)

	local rows: { Row } = {}
	local count = 0
	local function heading(key: string): TextLabel
		count += 1
		local label = Kit.text(root, {
			name = "Heading" .. count,
			text = Strings.get(key),
			size = 20,
			align = Enum.TextXAlignment.Left,
			box = UDim2.new(1, 0, 0, 34),
			order = count,
		})
		return label
	end
	local function row(): Row
		count += 1
		local created = newRow(root, count)
		table.insert(rows, created)
		return created
	end

	local raceHead = heading("space.book.races")
	local raceRows: { { race: SpaceZones.RingRace, row: Row } } = {}
	for _, item in SpaceRules.courses.list do
		table.insert(raceRows, { race = item.race, row = row() })
	end
	local photoHead = heading("space.book.photos")
	local photoRows: { { id: string, name: string, minRocket: number, row: Row } } = {}
	for _, photo in SpaceZones.photos.list do
		table.insert(photoRows, { id = photo.id, name = photo.name, minRocket = photo.minRocket, row = row() })
	end
	local holeHead = heading("space.book.holes")
	local holeRows: { { hole: SpaceZones.Wormhole, row: Row } } = {}
	for _, hole in SpaceZones.wormholes do
		table.insert(holeRows, { hole = hole, row = row() })
	end
	Kit.onLayout(function()
		for _, item in rows do
			item.root.Size = UDim2.new(1, 0, 0, if Kit.isSmall() then ROW_HEIGHT_SMALL else ROW_HEIGHT)
		end
	end)

	local function set(item: Row, name: string, value: string, color: Color3?)
		item.name.Text = name
		item.name.TextColor3 = if color then Kit.Color.textHi else Kit.Color.textMid
		item.value.Text = value
		item.dot.BackgroundColor3 = color or Kit.Color.sunken
	end

	return function(siteId: string)
		root.Visible = siteId == SpaceZones.siteId
		local profile = State.getProfile()
		if not root.Visible or profile == nil then
			return
		end
		local tier = State.getStats().rocketTier
		local mine = profile.space
		local function needs(minRocket: number): string
			return Strings.get("space.book.needs", { rocket = rocketName(minRocket) })
		end

		local medals = 0
		for _, item in raceRows do
			local race = item.race
			local record = mine.races[race.id]
			if record and record.medal > 0 then
				medals += 1
			end
			local value = if record and record.best > 0
				then SpaceRules.clock(record.best)
				elseif race.minRocket > tier then needs(race.minRocket)
				else Strings.get("space.book.noTime")
			local medal = if record then record.medal else 0
			if medal > 0 then
				value = `{Strings.get("space.medal." .. MEDALS[medal])}  {value}`
			end
			set(item.row, race.name, value, MEDAL_COLORS[medal])
		end
		raceHead.Text = `{Strings.get("space.book.races")}  {medals} / {#raceRows}`

		local taken = 0
		for _, item in photoRows do
			local done = mine.photos[item.id] == true
			taken += if done then 1 else 0
			local value = if done
				then Strings.get("space.book.taken")
				elseif item.minRocket > tier then needs(item.minRocket)
				else Strings.get("space.book.open")
			set(item.row, item.name, value, if done then Kit.Color.good else nil)
		end
		photoHead.Text = `{Strings.get("space.book.photos")}  {taken} / {#photoRows}`

		local open = 0
		for index, item in holeRows do
			local ends = (if mine.holes[item.hole.id .. ":a"] then 1 else 0) + (if mine.holes[item.hole.id .. ":b"] then 1 else 0)
			open += if ends == 2 then 1 else 0
			local value = if ends == 2
				then Strings.get("space.book.holeOpen")
				elseif item.hole.minRocket > tier then needs(item.hole.minRocket)
				else Strings.get("space.book.holeEnds", { count = ends })
			set(item.row, Strings.get("space.book.hole", { number = index }), value, if ends == 2 then Kit.Color.good else nil)
		end
		holeHead.Text = `{Strings.get("space.book.holes")}  {open} / {#holeRows}`
	end
end

return BookStarsea
