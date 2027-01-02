--!strict
-- The chosen alien of the book and the backpack: large in front of the veil, its name, its facts as short lines, and for
-- the backpack one button. wide = picture beside the words (book), otherwise above them (backpack on computers).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)

local Kit = require(script.Parent.Kit)
local Portrait = require(script.Parent.Portrait)
local SignView = require(script.Parent.SignView)

local C = Kit.C
local BUTTON_HEIGHT = 52
local CAPTION = 92 -- width of the quiet word before a fact

local AlienPane = {}

-- caption = a quiet word in front ("Caught"); glyph = an icon instead.
export type Line = { glyph: string?, caption: string?, text: string, color: Color3?, dim: boolean? }
export type Content = {
	key: string, -- the picture is only built again when this changes
	caught: Types.CaughtAlien,
	known: boolean,
	name: string,
	blurb: string?, -- computers only
	tags: { { text: string, color: Color3, loud: boolean? } },
	lines: { Line },
	sign: boolean?, -- show the light sign: lit when known
}
export type Options = { wide: boolean, button: boolean }
export type Pane = {
	root: Frame,
	button: Kit.Button, -- the owner sets text and role
	show: (content: Content) -> (),
	setEmpty: (text: string) -> (),
}
type Row = { root: Frame, glyph: TextLabel, caption: TextLabel, label: TextLabel }

function AlienPane.new(parent: Instance, options: Options, onButton: () -> ()): Pane
	local root = Kit.box(parent, { name = "Pane" })
	local content = Kit.box(root, { name = "Content" })
	local stage = Kit.box(content, { name = "Stage" })
	local portrait = Portrait.new(stage, 1)
	local question = Kit.glyph(stage, "Unknown", Kit.iconGlyph("unknown"), 110)
	question.AnchorPoint = Vector2.new(0.5, 0.5)
	question.Position = UDim2.fromScale(0.5, 0.5)
	question.TextColor3 = Kit.Color.textLow

	local sign = SignView.new(stage, 40)
	sign.root.AnchorPoint = Vector2.new(1, 1)
	sign.root.Position = UDim2.new(1, -6, 1, -6)
	sign.root.ZIndex = 5

	local words = Kit.box(content, { name = "Words" })
	C.list(words, Enum.FillDirection.Vertical, 10, Enum.HorizontalAlignment.Left, Enum.VerticalAlignment.Top)
	local name = Kit.text(words, { name = "Name", size = 44, title = true, align = Enum.TextXAlignment.Left, order = 1 })
	local tags = Kit.box(words, { name = "Tags", size = UDim2.new(1, 0, 0, 0), order = 2 })
	tags.AutomaticSize = Enum.AutomaticSize.Y
	C.list(tags, Enum.FillDirection.Horizontal, 12, Enum.HorizontalAlignment.Left).Wraps = true
	local function paragraph(title: string, order: number): TextLabel
		local label = Kit.text(words, { name = title, size = 20, calm = true, align = Enum.TextXAlignment.Left, order = order })
		label.TextWrapped = true
		label.AutomaticSize = Enum.AutomaticSize.Y
		label.Size = UDim2.fromScale(1, 0)
		return label
	end
	local blurb = paragraph("Blurb", 3)
	local facts = Kit.box(words, { name = "Facts", size = UDim2.new(1, 0, 0, 0), order = 4 })
	facts.AutomaticSize = Enum.AutomaticSize.Y
	C.list(facts, Enum.FillDirection.Vertical, 7, Enum.HorizontalAlignment.Left, Enum.VerticalAlignment.Top)
	local empty = Kit.text(root, { name = "Empty", size = 22, color = Kit.Color.textMid, box = UDim2.fromScale(1, 1) })
	empty.Visible = false

	local button = Kit.button({
		name = "Act",
		text = "",
		role = "go",
		size = UDim2.new(1, -8, 0, BUTTON_HEIGHT),
		anchor = Vector2.new(0.5, 1),
		position = UDim2.new(0.5, 0, 1, -4),
		parent = root,
		onActivated = onButton,
	})
	button.root.Visible = options.button

	Kit.onLayout(function()
		local small = Kit.isSmall()
		local bottom = if options.button then BUTTON_HEIGHT + 10 else 0
		name.TextSize = if small then 29 else 46
		if options.wide then
			local column = if small then 292 else 400
			stage.Size = UDim2.new(1, -(column + 12), 1, -bottom)
			words.Position = UDim2.new(1, -column, 0, if small then 0 else 30)
			words.Size = UDim2.new(0, column, 1, -bottom)
		else
			local share = if small then 0.42 else 0.5
			stage.Size = UDim2.new(1, 0, share, -bottom / 2)
			words.Position = UDim2.new(0, 8, share, 4 - bottom / 2)
			words.Size = UDim2.new(1, -16, 1 - share, -bottom / 2)
		end
	end)

	local tagFrames: { Instance } = {}
	local rows: { Row } = {}
	local shown = ""

	local function newLine(order: number): Row
		local row = Kit.box(facts, { name = "Line", size = UDim2.new(1, 0, 0, 22), order = order })
		row.AutomaticSize = Enum.AutomaticSize.Y
		local label = Kit.text(row, { name = "Text", size = 19, align = Enum.TextXAlignment.Left })
		label.TextWrapped = true
		label.AutomaticSize = Enum.AutomaticSize.Y
		return {
			root = row,
			glyph = Kit.glyph(row, "Glyph", "", 20),
			caption = Kit.text(row, { name = "Caption", size = 19, calm = true, color = Kit.Color.textMid, align = Enum.TextXAlignment.Left }),
			label = label,
		}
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
			button.root.Visible = options.button
			question.Visible = not info.known
			portrait.frame.Visible = info.known
			if info.key ~= shown then
				shown = info.key
				if info.known then
					task.spawn(portrait.show, info.caught, true)
				end
			end
			name.Text = info.name
			sign.root.Visible = info.sign == true
			sign.show(info.caught.a, info.known)
			blurb.Text = info.blurb or ""
			blurb.Visible = info.blurb ~= nil and not Kit.isSmall()
			for _, item in tagFrames do
				item:Destroy()
			end
			table.clear(tagFrames)
			tags.Visible = #info.tags > 0
			for index, tag in info.tags do
				local frame, label = Kit.tag(tags, "Tag", tag.color, index, tag.loud)
				label.Text = tag.text
				table.insert(tagFrames, frame)
			end
			for index, line in info.lines do
				local row = rows[index]
				if row == nil then
					row = newLine(index)
					rows[index] = row
				end
				local color = line.color or (if line.dim then Kit.Color.textMid else Kit.Color.textHi)
				local left = if line.caption then CAPTION elseif line.glyph then 28 else 0
				row.root.Visible = true
				row.glyph.Text = line.glyph or ""
				row.glyph.TextColor3 = color
				row.caption.Text = line.caption or ""
				row.label.Text = line.text
				row.label.TextColor3 = color
				row.label.Position = UDim2.fromOffset(left, 0)
				row.label.Size = UDim2.new(1, -left, 0, 0)
			end
			for index = #info.lines + 1, #rows do
				rows[index].root.Visible = false
			end
		end,
	}
end

return AlienPane
