--!strict
-- Short party for a gift, a finished task or a complete book page: rays, a big picture and what the player got.
-- It never takes input, so the player can go on right away.

local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Kit = require(script.Parent.Kit)

local C = Kit.C
local SHOW_SECONDS = 2.4
local CONFETTI = 14
local HEIGHT, TALL = 214, 246 -- tall: a line of text and the items below it
local COLORS = { Kit.Color.gold, Kit.Color.curious, Kit.Color.shy, Kit.Color.good, Kit.Color.variant }

export type Party = { glyph: string, title: string, text: string?, items: { { glyph: string, text: string } }? }

local Celebrate = {}

type Tile = { root: Frame, glyph: TextLabel, text: TextLabel }
type View = { gui: ScreenGui, slot: Frame, dim: Frame, tiles: { Tile }, card: Frame, motion: UIScale, glyph: TextLabel, title: TextLabel, text: TextLabel, spinner: Frame, bits: { Frame } }

local view: View? = nil
local token = 0
local stopLeaving = function() end

local function build(): View
	local gui = Kit.screen("Celebrate", Kit.Order.toast)
	gui.Enabled = false
	-- Everything behind steps back while the card shows. No input: the player can go on.
	-- A screen of its own, because this one ends at the safe area of phones.
	local shade = Kit.screen("CelebrateDim", Kit.Order.toast - 1, Enum.ScreenInsets.None)
	local dim = Kit.box(shade, { name = "Dim", color = Kit.Color.ink })
	dim.BackgroundTransparency = 1
	local slot = Kit.box(gui, {
		name = "Slot",
		size = UDim2.fromOffset(380, HEIGHT),
		position = UDim2.fromScale(0.5, 0.46),
		anchor = Vector2.new(0.5, 0.5),
	})
	Kit.fit(slot)
	Kit.onLayout(function()
		slot.Size = UDim2.new(0, if Kit.isSmall() then 340 else 400, slot.Size.Y.Scale, slot.Size.Y.Offset)
		slot.Position = UDim2.fromScale(0.5, if Kit.isSmall() then 0.56 else 0.42)
	end)
	local card = Kit.box(slot, { name = "Card", color = Kit.Color.dusk, radius = UDim.new(0, 26), stroke = 4, strokeColor = Kit.Color.gold })
	local rays = C.Sunburst({
		size = UDim2.fromOffset(190, 190),
		position = UDim2.new(0.5, 0, 0, 62),
		anchor = Vector2.new(0.5, 0.5),
		color = Kit.Color.gold,
		transparency = 0.55,
		spin = false,
		parent = card,
	})
	card.ClipsDescendants = true
	local glyph = Kit.glyph(card, "Glyph", "", 84)
	glyph.AnchorPoint = Vector2.new(0.5, 0.5)
	glyph.Position = UDim2.new(0.5, 0, 0, 62)
	glyph.ZIndex = 3
	local title = Kit.text(card, {
		name = "Title",
		size = 26,
		box = UDim2.new(1, -24, 0, 34),
		position = UDim2.new(0.5, 0, 0, 112),
		anchor = Vector2.new(0.5, 0),
		z = 3,
	})
	local text = Kit.text(card, {
		name = "Text",
		size = 20,
		box = UDim2.new(1, -24, 0, 50),
		position = UDim2.new(0.5, 0, 0, 150),
		anchor = Vector2.new(0.5, 0),
		z = 3,
	})
	local row = Kit.box(card, {
		name = "Items",
		size = UDim2.new(1, -24, 0, 44),
		position = UDim2.new(0.5, 0, 1, -14),
		anchor = Vector2.new(0.5, 1),
		z = 3,
	})
	C.list(row, Enum.FillDirection.Horizontal, 10)
	local tiles: { Tile } = {}
	for index = 1, 2 do
		local tile = Kit.box(row, {
			name = "Item" .. index,
			size = UDim2.fromOffset(0, 44),
			order = index,
			color = Kit.Color.sunken,
			radius = UDim.new(0, 14),
			stroke = 2.5,
		})
		tile.AutomaticSize = Enum.AutomaticSize.X
		C.pad(tile, 0, 12, 0, 8)
		C.list(tile, Enum.FillDirection.Horizontal, 5)
		tiles[index] = {
			root = tile,
			glyph = Kit.glyph(tile, "Icon", "", 36, 1),
			text = Kit.text(tile, { name = "Word", size = 20, order = 2 }),
		}
	end
	local bits: { Frame } = {}
	for index = 1, CONFETTI do
		local bit = Kit.box(slot, {
			name = "Confetti",
			size = UDim2.fromOffset(12, 12),
			anchor = Vector2.new(0.5, 0.5),
			color = COLORS[index % #COLORS + 1],
			radius = UDim.new(if index % 2 == 0 then 0.5 else 0.25, 0),
			stroke = 2,
			z = 0, -- they fly out from behind the card and never cover what it says
		})
		table.insert(bits, bit)
	end
	return { gui = gui, slot = slot, dim = dim, tiles = tiles, card = card, motion = Kit.motionScale(card), glyph = glyph, title = title, text = text, spinner = rays.spinner, bits = bits }
end

function Celebrate.show(party: Party)
	local v = view or build()
	view = v
	token += 1
	local mine = token
	stopLeaving()
	v.glyph.Text = Kit.iconGlyph(party.glyph)
	v.title.Text = party.title
	v.text.Text = party.text or ""
	local both = party.text ~= nil and party.items ~= nil
	v.slot.Size = UDim2.new(v.slot.Size.X, UDim.new(0, if both then TALL else HEIGHT))
	v.text.Size = UDim2.new(1, -24, 0, if both then 28 else 50)
	for index, tile in v.tiles do
		local item = if party.items then party.items[index] else nil
		tile.root.Visible = item ~= nil
		if item then
			tile.glyph.Text = Kit.iconGlyph(item.glyph)
			tile.text.Text = item.text
		end
	end
	Kit.fade(v.dim, 0.2, { BackgroundTransparency = 0.45 })
	v.gui.Enabled = true
	Kit.bump(v.motion, 0.6)
	AudioController.play("ui.coins")
	AudioController.play("catch.new")
	AudioController.haptic("success")

	local calm = Kit.isCalm()
	v.spinner.Rotation = 0
	Kit.move(v.spinner, SHOW_SECONDS, Enum.EasingStyle.Linear, { Rotation = 40 })
	for index, bit in v.bits do
		bit.Visible = not calm
		if not calm then
			local angle = index / CONFETTI * math.pi * 2
			local far = if index % 2 == 0 then 1 else 0.82
			bit.Position = UDim2.fromScale(0.5, 0.35)
			bit.Rotation = 0
			bit.BackgroundTransparency = 0
			Kit.move(bit, 0.7, Enum.EasingStyle.Quart, {
				Position = UDim2.new(0.5, math.cos(angle) * 250 * far, 0.45, math.sin(angle) * 150 * far),
				Rotation = index * 50,
			})
		end
	end
	task.delay(SHOW_SECONDS, function()
		if mine ~= token then
			return
		end
		Kit.fade(v.dim, 0.2, { BackgroundTransparency = 1 })
		stopLeaving = Kit.leave(v.card.Parent :: Frame, v.motion, function()
			v.gui.Enabled = false
		end)
	end)
end

return Celebrate
