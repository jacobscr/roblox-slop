--!strict
-- Right side of the book and the backpack: the chosen alien large, its facts as short lines, one button at the bottom.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)

local Kit = require(script.Parent.Kit)
local Portrait = require(script.Parent.Portrait)
local SignView = require(script.Parent.SignView)

local C = Kit.C
local BUTTON_HEIGHT = 52
local LINE_HEIGHT = 22
local SIGN = 34

local AlienPane = {}

export type Line = { glyph: string?, text: string, color: Color3?, dim: boolean? }
export type Content = {
	key: string, -- the picture is only built again when this changes
	caught: Types.CaughtAlien,
	known: boolean,
	name: string,
	tags: { { text: string, color: Color3, loud: boolean? } },
	lines: { Line },
	sign: boolean?, -- show the light sign: lit when known
}
export type Pane = {
	root: Frame,
	button: any, -- a kit button; the owner sets text and role
	show: (content: Content) -> (),
	setEmpty: (text: string) -> (),
}

-- withButton: leaves room for the button at the bottom.
function AlienPane.new(parent: Instance, withButton: boolean, onButton: () -> ()): Pane
	local root = Kit.box(parent, {
		name = "Pane",
		size = UDim2.fromScale(1, 1),
		color = Kit.Color.raised,
		radius = Kit.Radius.panel,
		stroke = 1.5,
	})
	local content = Kit.box(root, { name = "Content" })
	local plate = Kit.box(content, { name = "Plate", color = Kit.Color.sunken, radius = Kit.Radius.card })
	local portrait = Portrait.new(plate)
	portrait.frame.Size = UDim2.fromScale(0.94, 0.94)
	portrait.frame.AnchorPoint = Vector2.new(0.5, 0.5)
	portrait.frame.Position = UDim2.fromScale(0.5, 0.5)

	local sign = SignView.new(plate, SIGN)
	sign.root.AnchorPoint = Vector2.new(1, 1)
	sign.root.Position = UDim2.new(1, -4, 1, -4)
	sign.root.ZIndex = 5

	local head = Kit.box(content, { name = "Head" })
	local headList = C.list(head, Enum.FillDirection.Vertical, 5, Enum.HorizontalAlignment.Left, Enum.VerticalAlignment.Top)
	local name = Kit.text(head, { name = "Name", size = 24, order = 1 })
	local tags = Kit.box(head, { name = "Tags", size = UDim2.new(1, 0, 0, 0), order = 3 })
	tags.AutomaticSize = Enum.AutomaticSize.Y
	local tagList = C.list(tags, Enum.FillDirection.Horizontal, 5, Enum.HorizontalAlignment.Left)
	tagList.Wraps = true

	local facts = Kit.box(content, { name = "Facts" })
	C.list(facts, Enum.FillDirection.Vertical, 2, Enum.HorizontalAlignment.Left, Enum.VerticalAlignment.Top)
	local empty = Kit.text(root, { name = "Empty", size = 20, box = UDim2.new(1, -30, 1, 0), position = UDim2.fromOffset(15, 0) })
	empty.Visible = false

	local button = Kit.button({
		name = "Act",
		text = "",
		textStyle = "small",
		role = "go",
		size = UDim2.new(1, -20, 0, BUTTON_HEIGHT),
		anchor = Vector2.new(0.5, 1),
		position = UDim2.new(0.5, 0, 1, -9),
		parent = root,
		onActivated = onButton,
	})
	button.root.Visible = withButton

	-- Phones: picture and name side by side. Computers: the picture gets the whole width.
	Kit.onLayout(function()
		local small = Kit.isSmall()
		local picture = if small then (if withButton then 78 else 92) else 176 -- with a button the worth still has to fit in between
		local bottom = if withButton then BUTTON_HEIGHT + 14 else 6
		plate.Size = UDim2.fromOffset(picture, picture)
		if small then
			plate.AnchorPoint = Vector2.zero
			plate.Position = UDim2.fromOffset(9, 9)
			head.Position = UDim2.fromOffset(picture + 18, 9)
			head.Size = UDim2.new(1, -(picture + 26), 0, picture)
			facts.Position = UDim2.fromOffset(12, picture + 15)
			facts.Size = UDim2.new(1, -20, 1, -(picture + 15 + bottom))
		else
			plate.AnchorPoint = Vector2.new(0.5, 0)
			plate.Position = UDim2.new(0.5, 0, 0, 14)
			head.Position = UDim2.fromOffset(12, picture + 24)
			head.Size = UDim2.new(1, -24, 0, 96)
			facts.Position = UDim2.fromOffset(18, picture + 128)
			facts.Size = UDim2.new(1, -32, 1, -(picture + 128 + bottom))
		end
		local side = if small then Enum.HorizontalAlignment.Left else Enum.HorizontalAlignment.Center
		headList.HorizontalAlignment = side
		tagList.HorizontalAlignment = side
	end)

	local tagFrames: { Instance } = {}
	local lineFrames: { { root: Frame, glyph: TextLabel, label: TextLabel } } = {}
	local shown = ""

	local function newLine(order: number)
		local row = Kit.box(facts, { name = "Line", size = UDim2.new(1, 0, 0, LINE_HEIGHT), order = order })
		row.AutomaticSize = Enum.AutomaticSize.Y
		local glyph = Kit.glyph(row, "Glyph", "", 19)
		local label = Kit.text(row, { name = "Text", size = 18, calm = true, align = Enum.TextXAlignment.Left, position = UDim2.fromOffset(25, 0) })
		label.TextWrapped = true
		label.AutomaticSize = Enum.AutomaticSize.Y
		label.Size = UDim2.new(1, -25, 0, 0)
		return { root = row, glyph = glyph, label = label }
	end

	return {
		root = root,
		button = button,
		setEmpty = function(text: string)
			content.Visible = false
			empty.Visible = true
			empty.Text = text
			button.root.Visible = false
			shown = ""
			portrait.clear()
		end,
		show = function(info: Content)
			content.Visible = true
			empty.Visible = false
			button.root.Visible = withButton
			if info.key ~= shown then
				shown = info.key
				plate.BackgroundColor3 = if info.known then Kit.Color.sunken else Kit.Color.line
				portrait.setDark(not info.known, 0)
				task.spawn(portrait.show, info.caught, true)
			end
			name.Text = info.name
			sign.root.Visible = info.sign == true
			sign.show(info.caught.a, info.known)
			for _, item in tagFrames do
				item:Destroy()
			end
			table.clear(tagFrames)
			for index, tag in info.tags do
				local frame, label = Kit.tag(tags, "Tag", tag.color, index, tag.loud)
				label.Text = tag.text
				table.insert(tagFrames, frame)
			end
			for index, line in info.lines do
				local row = lineFrames[index]
				if row == nil then
					row = newLine(index)
					lineFrames[index] = row
				end
				row.root.Visible = true
				row.glyph.Text = line.glyph or ""
				row.glyph.TextTransparency = if line.dim then 0.65 else 0
				row.label.Text = line.text
				row.label.TextColor3 = line.color or Kit.Color.textMid
			end
			for index = #info.lines + 1, #lineFrames do
				lineFrames[index].root.Visible = false
			end
		end,
	}
end

return AlienPane
