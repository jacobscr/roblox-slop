--!strict
-- Thin layer over the LihFolk window and controller: readable size on phones, focus stays inside,
-- taps never reach the world, and every window reports to Menus.

local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

-- Kit comes first: it puts our colours into the theme before the components of the kit read them.
local Kit = require(script.Parent.Kit)

local LihFolk = ReplicatedStorage.LihFolk.UI
local Controller = require(LihFolk.LihFolkUIController)
local Components = require(LihFolk.LihFolkUIComponents)
local Theme = require(LihFolk.LihFolkUITheme)

local InputController = require(script.Parent.Parent.Controllers.InputController)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Menus = require(script.Parent.Menus)

export type Window = Components.Window
type Chrome = { header: UDim2, position: UDim2, body: UDim2 } -- header size, body position, body size
type Entry = { window: Window, size: Vector2, normal: Chrome, onChanged: (isOpen: boolean) -> () }

-- Below this scale 18-unit text would get too small, so the window becomes shorter and scrolls instead.
local MIN_SCALE = 0.9
local LARGE_SCALE = 1.3 -- on computers and TVs, so windows are as large as the HUD

-- On phones the header and the margins shrink, so the list shows one more row.
local SMALL: Chrome = {
	header = UDim2.new(1, -16, 0, 60),
	position = UDim2.fromOffset(10, 72),
	body = UDim2.new(1, -20, 1, -80),
}

local Windows = {}

local entries: { [string]: Entry } = {}
local started = false

local function refit()
	local gui = Controller.getGui()
	if gui == nil or gui.AbsoluteSize.X <= 0 then
		return
	end
	local margin = Theme.Size.screenMargin * 2
	local limit = (gui.AbsoluteSize - Vector2.new(margin, margin)) / MIN_SCALE
	for _, entry in entries do
		local window = entry.window
		local frame = if Kit.isSmall() then SMALL else entry.normal
		window.designSize = Vector2.new(math.min(entry.size.X, limit.X), math.min(entry.size.Y, limit.Y))
		window.header.Size = frame.header
		window.body.Position = frame.position
		window.body.Size = frame.body
	end
	Controller.setPlayerScale(if Kit.isSmall() then 1 else LARGE_SCALE) -- also lays out all windows again
end

local function onChanged(name: string, isOpen: boolean)
	local entry = entries[name]
	if entry == nil then
		return
	end
	if isOpen then
		Menus.opened("window." .. name, function()
			Controller.close(name)
		end)
	else
		Menus.closed("window." .. name)
	end
	AudioController.play(if isOpen then "ui.open" else "ui.close")
	entry.onChanged(isOpen)
end

local function start()
	if started then
		return
	end
	started = true
	Controller.start()
	Controller.onChanged(onChanged)
	local gui = Controller.getGui()
	if gui then
		gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(refit)
	end
	Kit.onLayout(refit) -- the display class can change without a new size
end

export type WindowProps = {
	name: string,
	title: string,
	theme: Theme.ThemeName,
	icon: string,
	size: Vector2,
	onChanged: (isOpen: boolean) -> (),
}

-- The body is an empty frame; the caller fills it.
function Windows.create(props: WindowProps): Window
	start()
	local window = Components.Window({
		name = props.name,
		title = props.title,
		theme = props.theme,
		icon = props.icon,
		size = props.size,
		scroll = false,
		bodyLayout = "none",
		pattern = false, -- no coloured bands behind the text
	})
	local panel = window.panel
	local border = panel:FindFirstChildOfClass("UIStroke")
	if border then
		border.Color = Kit.Color.line
	end
	panel.InputSink = Enum.InputSink.All
	panel.SelectionGroup = true
	panel.SelectionBehaviorUp = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorDown = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorLeft = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorRight = Enum.SelectionBehavior.Stop
	local title = window.header:FindFirstChild("Title", true)
	if title and title:IsA("TextLabel") then
		local size = title.TextSize
		Kit.onLayout(function()
			Kit.liftLimit(title, size)
		end)
	end
	entries[props.name] = {
		window = window,
		size = props.size,
		normal = { header = window.header.Size, position = window.body.Position, body = window.body.Size },
		onChanged = props.onChanged,
	}
	Controller.register(window)
	refit()
	return window
end

function Windows.open(name: string)
	Controller.open(name)
end

function Windows.close(name: string)
	Controller.close(name)
end

function Windows.isOpen(name: string): boolean
	return Controller.isOpen(name)
end

-- A dark pill in the header with a symbol and a number, for example the purse. Returns the label.
function Windows.headerPill(window: Window, glyph: string, width: number, order: number): TextLabel
	local cluster = window.closeButton.root.Parent :: Instance
	local pill = Kit.box(cluster, {
		name = "Pill",
		size = UDim2.fromOffset(width, 44),
		order = order,
		color = Kit.Color.sunken,
		radius = Kit.Radius.chip,
		stroke = 1.5,
	})
	Components.list(pill, Enum.FillDirection.Horizontal, 5)
	Kit.glyph(pill, "Icon", glyph, 24, 1)
	return Kit.text(pill, { name = "Value", size = 22, order = 2 })
end

-- The title ends where the things on the right side of the header begin. taken = their width in units.
function Windows.shortenTitle(window: Window, taken: number)
	local title = window.header:FindFirstChild("Title", true)
	if title and title:IsA("TextLabel") then
		title.Size = UDim2.new(1, -(title.Position.X.Offset + taken + 8), title.Size.Y.Scale, title.Size.Y.Offset)
	end
end

-- Content changed: when the focused button is gone, the gamepad focus moves to another one.
function Windows.keepFocus(window: Window)
	if InputController.kind() ~= "gamepad" or not Controller.isOpen(window.name) then
		return
	end
	local selected = GuiService.SelectedObject
	if selected == nil or not selected.Selectable or not selected:IsDescendantOf(window.root) then
		GuiService.SelectedObject = window.defaultSelection or window.closeButton.hit
	end
end

return Windows
