--!strict
-- Upgrade page of the kiosk: the tool lines with "now -> next" numbers, then the treats.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Gear = require(Shared.Config.Gear)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local SiteAccess = require(Shared.Logic.SiteAccess)
local Format = require(Shared.Logic.Format)
local Stats = require(Shared.Logic.Stats)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local Request = require(script.Parent.Parent.Util.Request)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Kit = require(script.Parent.Kit)

local C = Kit.C
local GEAR_HEIGHT = 84
local LAMP_NAMES = 3
local LAMP_HEIGHT = 104 -- one line more: what the lamp can do
local TREAT_HEIGHT = 76
local PRICE_WIDTH = 150
local PACK_OF = 5

local KioskUpgrade = {}

type GearRow = { line: Types.GearLine, title: TextLabel, pips: { Pip }, stats: TextLabel, button: any, short: TextLabel }
type Pip = { dot: Frame, ring: UIStroke } -- one level
type TreatRow = { treat: Types.TreatDef, count: TextLabel, one: any, many: any }

local gearRows: { GearRow } = {}
local treatRows: { TreatRow } = {}
local waiting = false

local draw: () -> ()

-- Numbers -------------------------------------------------------------------

local function share(value: number): string
	return string.format("%d%%", math.floor(value * 100 + 0.5))
end

type Stat = { key: string, text: (tier: Types.GearTier) -> string } -- "" = nothing to show
local STATS: { [string]: { Stat } } = {
	beamer = {
		{ key = "stat.power", text = function(tier: Types.GearTier): string
			return "+" .. share((tier.power or 1) - 1)
		end },
		-- How much later you may let go. The first beamer is the measure, so it shows nothing.
		{ key = "stat.gentle", text = function(tier: Types.GearTier): string
			local more = (tier.grace or 0) / (Gear.byId.beamer.tiers[1].grace or 1) - 1
			return if more > 0 then "+" .. share(more) else ""
		end },
	},
	scanner = {
		{ key = "stat.luck", text = function(tier: Types.GearTier): string
			return Format.luck(tier.luck or 0)
		end },
		-- lureSpeed is the share of the waiting time that is gone.
		{ key = "stat.lure", text = function(tier: Types.GearTier): string
			return "+" .. share(1 / (1 - (tier.lureSpeed or 0)) - 1)
		end },
	},
	pack = {
		{ key = "stat.space", text = function(tier: Types.GearTier): string
			return tostring(tier.capacity or 0)
		end },
	},
	suit = {
		{ key = "stat.shield", text = function(tier: Types.GearTier): string
			return string.format("×%.1f", tier.shield or 1)
		end },
	},
}

-- The aliens that a lamp level is made for, by name: first those of this place, else of any other. Names only of species
-- from the own book, the others are counted as "???". nil = no alien needs exactly this lamp.
local function lampAliens(level: number): string?
	local here: { Types.AlienDef }, elsewhere: { Types.AlienDef } = {}, {}
	for _, alien in Aliens.list do
		if Rarities.byId[alien.rarity].catch.need == level then
			table.insert(if alien.site == State.getSite() then here else elsewhere, alien)
		end
	end
	local names: { string } = {}
	local hidden = false
	for _, alien in if #here > 0 then here else elsewhere do
		if not State.isKnown(alien.id) then
			hidden = true
		elseif #names < LAMP_NAMES then
			table.insert(names, alien.name)
		end
	end
	if hidden then
		table.insert(names, Strings.get("book.unknown"))
	end
	return if #names > 0 then table.concat(names, ", ") else nil
end

-- What a better lamp is for: whom it suits, and what it can do that the old one could not.
local function lampText(nextTier: Types.GearTier): string
	local aliens = lampAliens(nextTier.tier)
	local suits = if aliens then Strings.get("stat.suits", { aliens = aliens }) else Strings.get("stat.suits.all")
	return if nextTier.perk then `{suits}\n{Strings.get("perk." .. nextTier.perk)}` else suits
end

-- One line: the numbers now and after buying.
local function statText(line: Types.GearLine, now: Types.GearTier?, nextTier: Types.GearTier?): string
	if line.id == "rocket" then
		local site = nextTier and nextTier.site and Sites.byId[nextTier.site]
		if site == nil then
			return line.blurb
		end
		-- Money buys a better ship, never a place: the text names the part it brings along.
		local part = if site.ship then site.ship.part else line.blurb
		return Strings.get(if SiteAccess.isOpen(site.id) then "stat.ship" else "stat.shipSoon", { part = part, name = site.name })
	end
	local parts: { string } = {}
	for _, stat in STATS[line.id] do
		local values: { string } = {}
		local function add(tier: Types.GearTier?)
			local value = if tier then stat.text(tier) else ""
			if value ~= "" then
				table.insert(values, value)
			end
		end
		add(now)
		add(nextTier)
		if #values > 0 then
			table.insert(parts, `{Strings.get(stat.key)} {table.concat(values, " → ")}`)
		end
	end
	return table.concat(parts, "   ")
end

-- Buying ----------------------------------------------------------------------

local function buy(send: () -> Request.Reply, boughtName: string)
	if waiting then
		return
	end
	waiting = true
	draw()
	local reply = send()
	waiting = false
	if reply.ok then
		AudioController.play("ui.buy")
		State.showToast("success", "kiosk.bought", { name = boughtName })
	else
		State.showError(reply.error)
	end
	draw()
end

local function buyGear(line: Types.GearLine)
	local nextTier = Stats.nextTier(State.getGear(), line.id)
	if nextTier then
		buy(function()
			return Request.call("Gear.Buy", line.id)
		end, nextTier.name)
	end
end

local function buyTreat(treat: Types.TreatDef, count: number)
	buy(function()
		return Request.call("Treat.Buy", treat.id, count)
	end, if count > 1 then `{treat.name} ×{count}` else treat.name)
end

-- Building ----------------------------------------------------------------------

local function newCard(parent: Instance, name: string, icon: string, height: number, order: number): Frame
	local card = Kit.card({ name = name, size = UDim2.new(1, 0, 0, height), layout = "none", padding = 0, layoutOrder = order, parent = parent })
	local plate = Kit.box(card.content, {
		name = "IconPlate",
		size = UDim2.fromOffset(56, 56),
		position = UDim2.new(0, 12, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
	})
	local glyph = Kit.glyph(plate, "Icon", Kit.iconGlyph(icon), 36)
	glyph.AnchorPoint = Vector2.new(0.5, 0.5)
	glyph.Position = UDim2.fromScale(0.5, 0.5)
	return card.content
end

local function newGearRow(parent: Instance, line: Types.GearLine, order: number): GearRow
	local content = newCard(parent, line.id, line.id, if line.id == "beamer" then LAMP_HEIGHT else GEAR_HEIGHT, order)
	local head = Kit.box(content, { name = "Head", size = UDim2.new(1, -260, 0, 28), position = UDim2.fromOffset(82, 7) })
	C.list(head, Enum.FillDirection.Horizontal, 8, Enum.HorizontalAlignment.Left)
	local title = Kit.text(head, { name = "Title", size = 22, order = 0 })
	local pips: { Pip } = {}
	for level = 1, line.maxTier do
		local dot = Kit.box(head, {
			name = "Level" .. level,
			size = UDim2.fromOffset(9, 9),
			order = level,
			color = Kit.Color.sunken,
			radius = Kit.Radius.round,
		})
		table.insert(pips, { dot = dot, ring = C.outline(dot, 1.5) })
	end
	local stats = Kit.text(content, {
		name = "Stats",
		size = 17,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -260, 0, if line.id == "beamer" then 62 else 40),
		position = UDim2.fromOffset(82, 37),
	})
	stats.TextYAlignment = Enum.TextYAlignment.Top
	local button = Kit.button({
		name = "Buy",
		text = "",
		icon = "stardust",
		role = "go",
		size = UDim2.fromOffset(PRICE_WIDTH, 54),
		anchor = Vector2.new(1, 0),
		position = UDim2.new(1, -12, 0, 5),
		parent = content,
		onActivated = function()
			buyGear(line)
		end,
	})
	local short = Kit.text(content, {
		name = "Missing",
		size = 16,
		calm = true,
		color = Kit.Color.bad,
		box = UDim2.fromOffset(PRICE_WIDTH + 30, 18),
		position = UDim2.new(1, 3, 1, -4),
		anchor = Vector2.new(1, 1),
	})
	return { line = line, title = title, pips = pips, stats = stats, button = button, short = short }
end

local function newTreatRow(parent: Instance, treat: Types.TreatDef, order: number): TreatRow
	local content = newCard(parent, treat.id, treat.id, TREAT_HEIGHT, order)
	Kit.text(content, {
		name = "Title",
		text = treat.name,
		size = 21,
		align = Enum.TextXAlignment.Left,
		position = UDim2.fromOffset(82, 6),
	})
	Kit.text(content, {
		name = "Blurb",
		text = treat.blurb,
		size = 17,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -390, 0, 20),
		position = UDim2.fromOffset(82, 30),
	})
	local count = Kit.text(content, {
		name = "Count",
		size = 17,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		position = UDim2.fromOffset(82, 50),
	})
	local function button(name: string, amount: number, offset: number, icon: string?): any
		return Kit.button({
			name = name,
			text = "",
			icon = icon,
			textStyle = "small",
			size = UDim2.fromOffset(136, 52),
			anchor = Vector2.new(1, 0.5),
			position = UDim2.new(1, -offset, 0.5, 0),
			parent = content,
			onActivated = function()
				buyTreat(treat, amount)
			end,
		})
	end
	return { treat = treat, count = count, one = button("BuyOne", 1, 156, "stardust"), many = button("BuyMany", PACK_OF, 12) }
end

-- Drawing -------------------------------------------------------------------------

local function drawPrice(button: any, text: string, affordable: boolean)
	button.setText(text)
	button.setRole(if affordable and not waiting then "go" else "locked")
	button.setEnabled(affordable and not waiting)
end

local function drawGear(row: GearRow)
	local gear = State.getGear()
	local level = Stats.level(gear, row.line.id)
	local now = Stats.tier(row.line.id, level)
	local nextTier = Stats.nextTier(gear, row.line.id)
	row.title.Text = row.line.name
	for index, pip in row.pips do
		local reached = index <= level
		-- Reached = filled, still to come = an empty ring.
		pip.dot.BackgroundColor3 = if reached then Kit.Color.gold else Kit.Color.sunken
		pip.ring.Color = if reached then Kit.Color.gold else Kit.Color.textLow
	end
	local stats = statText(row.line, now, nextTier)
	if row.line.id == "beamer" then
		stats = if nextTier then lampText(nextTier) else `{Strings.get("stat.suits.max")}\n{stats}`
	end
	row.stats.Text = if nextTier then `{Strings.get("kiosk.next", { name = nextTier.name })}\n{stats}` else stats
	if nextTier == nil then
		row.button.setIcon("check")
		row.button.setText(Strings.get("common.max"))
		row.button.setRole("done")
		row.button.setEnabled(false)
		row.short.Text = ""
		return
	end
	local missing = nextTier.price - State.getStardust()
	drawPrice(row.button, Format.compact(nextTier.price), missing <= 0)
	row.short.Text = if missing > 0 then Strings.get("kiosk.need", { amount = Format.compact(math.max(1, missing)) }) else ""
end

local function drawTreat(row: TreatRow)
	local profile = State.getProfile()
	local count = if profile then profile.treats[row.treat.id] or 0 else 0
	local stardust = State.getStardust()
	local left = Strings.get("kiosk.treatLeft", { count = count })
	local inUse = profile ~= nil and profile.activeTreat == row.treat.id
	row.count.Text = if inUse then `{left} · {Strings.get("kiosk.using")}` else left
	row.count.TextColor3 = if inUse then Kit.Color.good else Kit.Color.textMid
	drawPrice(row.one, Format.compact(row.treat.price), stardust >= row.treat.price)
	drawPrice(row.many, `×{PACK_OF}  {Kit.price(row.treat.price * PACK_OF)}`, stardust >= row.treat.price * PACK_OF)
end

draw = function()
	for _, row in gearRows do
		drawGear(row)
	end
	for _, row in treatRows do
		drawTreat(row)
	end
end

function KioskUpgrade.build(body: Instance): { root: ScrollingFrame, draw: () -> (), first: () -> GuiObject? }
	local list = Kit.scroller(body, "Upgrade")
	local function heading(key: string, order: number): TextLabel
		return Kit.text(list, {
			name = "Heading",
			text = Strings.get(key),
			size = 21,
			title = true,
			color = Kit.Color.textMid,
			align = Enum.TextXAlignment.Left,
			box = UDim2.new(1, -24, 0, 34),
			order = order,
		})
	end
	-- On phones the tab says enough, and the row of the backpack needs the room.
	local tools = heading("kiosk.tools", 0)
	Kit.onLayout(function()
		tools.Visible = not Kit.isSmall()
	end)
	for index, line in Gear.list do
		table.insert(gearRows, newGearRow(list, line, index))
	end
	heading("kiosk.treats", 50)
	for index, treat in Treats.list do
		table.insert(treatRows, newTreatRow(list, treat, 50 + index))
	end
	return {
		root = list,
		draw = draw,
		first = function(): GuiObject?
			for _, row in gearRows do
				if row.button.isEnabled() then
					return row.button.hit
				end
			end
			for _, row in treatRows do
				if row.one.isEnabled() then
					return row.one.hit
				end
			end
			return nil
		end,
	}
end

return KioskUpgrade
