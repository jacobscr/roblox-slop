--!strict
-- The full-screen pages of the game: a dark veil over the world, the title small at the top left, the way out at the top
-- right, everything else belongs to the caller. One page at a time. Focus stays inside, taps never reach the world, and
-- every page reports to Menus.

local GuiService = game:GetService("GuiService")

local Kit = require(script.Parent.Kit)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Menus = require(script.Parent.Menus)

local VEIL = 0.1 -- transparency; the world stays as a hint behind the page
local HEADER, HEADER_SMALL = 64, 44
local MARGIN, MARGIN_SMALL = 24, 8 -- units at the edges of the safe area
local FADE = 0.16

export type Window = {
	name: string,
	root: ScreenGui,
	panel: Frame,
	header: Frame,
	corner: Frame, -- row at the top right; lower LayoutOrder = further left, the X has 0
	body: Frame,
	closeButton: Kit.Button,
	defaultSelection: GuiObject?,
	setTitle: (text: string) -> (),
}
export type WindowProps = {
	name: string,
	title: string,
	size: Vector2, -- the most it takes on a big screen; on phones it takes everything
	onChanged: ((isOpen: boolean) -> ())?,
}
type Entry = { window: Window, size: Vector2, motion: UIScale, onChanged: ((isOpen: boolean) -> ())? }

local Windows = {}

local entries: { [string]: Entry } = {}
local current: string? = nil
local veil: Frame? = nil
local veilGui: ScreenGui? = nil
local veilToken = 0

local function lay(entry: Entry)
	local small = Kit.isSmall()
	local area = Kit.getArea() / Kit.getScale()
	local margin = if small then MARGIN_SMALL else MARGIN
	local room = Vector2.new(area.X - margin * 2, area.Y - margin * (if small then 1 else 2))
	local header = if small then HEADER_SMALL else HEADER
	local window = entry.window
	window.panel.Size = UDim2.fromOffset(
		if small then room.X else math.min(entry.size.X, room.X),
		if small then room.Y else math.min(entry.size.Y, room.Y)
	)
	window.header.Size = UDim2.new(1, 0, 0, header)
	window.body.Position = UDim2.fromOffset(0, header)
	window.body.Size = UDim2.new(1, 0, 1, -header)
end

local function setVeil(on: boolean)
	if veilGui == nil then
		-- A screen of its own, because it also covers the notch and the top bar.
		local gui = Kit.screen("Veil", Kit.Order.veil, Enum.ScreenInsets.None)
		local frame = Kit.box(gui, { name = "Veil", color = Kit.Color.veil })
		frame.BackgroundTransparency = 1
		frame.Active = true
		frame.InputSink = Enum.InputSink.All
		veilGui, veil = gui, frame
	end
	veilToken += 1
	local token = veilToken
	local gui, frame = veilGui :: ScreenGui, veil :: Frame
	gui.Enabled = true
	Kit.fade(frame, FADE, { BackgroundTransparency = if on then VEIL * GuiService.PreferredTransparency else 1 })
	if not on then
		task.delay(FADE, function()
			if token == veilToken then
				gui.Enabled = false
			end
		end)
	end
end

-- The body is an empty frame; the caller fills it.
function Windows.create(props: WindowProps): Window
	local gui = Kit.screen(props.name, Kit.Order.window)
	gui.Enabled = false
	local panel = Kit.box(gui, { name = props.name, position = UDim2.fromScale(0.5, 0.5), anchor = Vector2.new(0.5, 0.5) })
	Kit.fit(panel)
	panel.Active = true
	panel.InputSink = Enum.InputSink.All
	panel.SelectionGroup = true
	panel.SelectionBehaviorUp = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorDown = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorLeft = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorRight = Enum.SelectionBehavior.Stop
	local content = Kit.box(panel, { name = "Content", position = UDim2.fromScale(0.5, 0.5), anchor = Vector2.new(0.5, 0.5) })
	local motion = Kit.motionScale(content)

	local header = Kit.box(content, { name = "Header" })
	local title = Kit.text(header, {
		name = "Title",
		text = props.title,
		size = 26,
		title = true,
		align = Enum.TextXAlignment.Left,
		position = UDim2.new(0, 4, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
	})
	Kit.onLayout(function()
		title.TextSize = if Kit.isSmall() then 21 else 26
	end)
	local corner = Kit.box(header, { name = "Corner", size = UDim2.fromScale(0, 1), position = UDim2.fromScale(1, 0), anchor = Vector2.new(1, 0) })
	corner.AutomaticSize = Enum.AutomaticSize.X
	Kit.C.list(corner, Enum.FillDirection.Horizontal, 14, Enum.HorizontalAlignment.Right)
	local close = Kit.button({
		name = "Close",
		text = "",
		icon = "close",
		role = "here",
		size = UDim2.fromOffset(48, 48),
		layoutOrder = 0,
		parent = corner,
		onActivated = function()
			Windows.close(props.name)
		end,
	})
	local mark = close.root:FindFirstChild("Mark", true)
	if mark then
		mark:Destroy() -- nothing is chosen here
	end

	local window: Window = {
		name = props.name,
		root = gui,
		panel = panel,
		header = header,
		corner = corner,
		body = Kit.box(content, { name = "Body" }),
		closeButton = close,
		defaultSelection = nil :: GuiObject?,
		setTitle = function(text: string)
			title.Text = text
		end,
	}
	local entry: Entry = { window = window, size = props.size, motion = motion, onChanged = props.onChanged }
	entries[props.name] = entry
	Kit.onLayout(function()
		lay(entry)
	end)
	return window
end

function Windows.isOpen(name: string): boolean
	return current == name
end

local function shut(name: string)
	local entry = entries[name]
	current = nil
	entry.window.root.Enabled = false
	GuiService.SelectedObject = nil
	Menus.closed("window." .. name)
	if entry.onChanged then
		entry.onChanged(false)
	end
end

function Windows.close(name: string)
	if current == name then
		shut(name)
		setVeil(false)
		AudioController.play("ui.close")
	end
end

function Windows.open(name: string)
	local entry = entries[name]
	if entry == nil or current == name then
		return
	end
	if current then
		shut(current)
	end
	current = name
	entry.window.root.Enabled = true
	setVeil(true)
	Kit.bump(entry.motion, 0.97)
	AudioController.play("ui.open")
	Menus.opened("window." .. name, function()
		Windows.close(name)
	end)
	if entry.onChanged then
		entry.onChanged(true)
	end
	Windows.keepFocus(entry.window)
end

-- An icon with a number at the top right, for example the purse. Returns the label.
function Windows.headerPill(window: Window, glyph: string, order: number): TextLabel
	local pill = Kit.box(window.corner, { name = "Pill", size = UDim2.fromOffset(0, 44), order = order })
	pill.AutomaticSize = Enum.AutomaticSize.X
	Kit.C.list(pill, Enum.FillDirection.Horizontal, 6)
	Kit.glyph(pill, "Icon", glyph, 22, 1)
	return Kit.text(pill, { name = "Value", size = Kit.TextSize.number, order = 2 })
end

-- Content changed: when the focused button is gone, the gamepad focus moves to another one.
function Windows.keepFocus(window: Window)
	if InputController.kind() ~= "gamepad" or current ~= window.name then
		return
	end
	local selected = GuiService.SelectedObject
	if selected == nil or not selected.Selectable or not selected:IsDescendantOf(window.root) then
		GuiService.SelectedObject = window.defaultSelection or window.closeButton.hit
	end
end

return Windows
