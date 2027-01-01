--!strict
-- Small chooser below the treat button: which treat is used for the next catches. Opens by tap, T or gamepad Y.

local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)

local State = require(script.Parent.Parent.State)
local Request = require(script.Parent.Parent.Util.Request)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local CatchView = require(script.Parent.CatchView)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)

local C = Kit.C
local MENU_ID = "treats"

local WIDTH = 330
local ROW_HEIGHT = 52
local TITLE_HEIGHT = 22
local HUD_GAP = 10 -- the lip and the key cap of the treat button stay visible

local TreatMenu = {}

TreatMenu.WIDTH = WIDTH -- units; toasts keep to the left of it
TreatMenu.KEYS = { keyboard = Enum.KeyCode.T, gamepad = Enum.KeyCode.ButtonY } :: { [string]: Enum.KeyCode }

type Row = { treat: Types.TreatDef, root: Frame, border: UIStroke, name: TextLabel, note: TextLabel, button: any }

local gui: ScreenGui? = nil
local slot: Frame? = nil
local panel: Frame? = nil
local outside: TextButton? = nil
local rows: { Row } = {}
local motion: UIScale? = nil
local isOpen = false
local waiting = false
local stopLeaving = function() end

local function place()
	if slot then
		local scale = Kit.getScale()
		local margin = Kit.hudMargin()
		local top = margin + (Kit.HUD_HEIGHT + HUD_GAP) * scale
		local lowest = Kit.getArea().Y - slot.Size.Y.Offset * scale - 8
		slot.Position = UDim2.new(1, -margin, 0, math.max(0, math.min(top, lowest)))
	end
end

local function owned(treatId: string): number
	local profile = State.getProfile()
	return if profile then profile.treats[treatId] or 0 else 0
end

local function activeTreat(): string?
	local profile = State.getProfile()
	return if profile then profile.activeTreat else nil
end

local function draw()
	if not isOpen then
		return
	end
	local active = activeTreat()
	for _, row in rows do
		local count = owned(row.treat.id)
		local inUse = active == row.treat.id
		row.name.Text = `{row.treat.name} ×{count}`
		row.note.Text = if inUse
			then Strings.get("kiosk.using")
			elseif count == 0 then Strings.get("treats.getMore")
			else row.treat.blurb
		row.note.TextColor3 = if inUse then Kit.Color.good else Kit.Color.textMid
		row.border.Color = if inUse then Kit.Color.good else Kit.Color.line
		local usable = inUse or count > 0
		row.button.setText(Strings.get(if inUse then "treats.stop" else "kiosk.use"))
		row.button.setRole(if not usable or waiting then "locked" elseif inUse then "neutral" else "go")
		row.button.setEnabled(usable and not waiting)
	end
end

local function choose(treat: Types.TreatDef)
	if waiting or not isOpen then
		return
	end
	waiting = true
	draw()
	local reply = if activeTreat() == treat.id then Request.call("Treat.Use") else Request.call("Treat.Use", treat.id)
	waiting = false
	if reply.ok then
		TreatMenu.close()
	else
		State.showError(reply.error)
		draw()
	end
end

local function buildRow(parent: Frame, treat: Types.TreatDef, order: number): Row
	local root = Kit.box(parent, {
		name = treat.id,
		size = UDim2.new(1, 0, 0, ROW_HEIGHT),
		order = order,
		color = Kit.Color.raised,
		radius = Kit.Radius.card,
	})
	local border = C.outline(root, 1.5, Kit.Color.line)
	local icon = Kit.glyph(root, "Icon", Kit.iconGlyph(treat.id), 34)
	icon.AnchorPoint = Vector2.new(0, 0.5)
	icon.Position = UDim2.new(0, 8, 0.5, 0)
	local name = Kit.text(root, {
		name = "Name",
		size = Kit.TextSize.body,
		align = Enum.TextXAlignment.Left,
		position = UDim2.fromOffset(50, 6),
	})
	local note = Kit.text(root, {
		name = "Note",
		size = Kit.TextSize.small,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		box = UDim2.fromOffset(176, 18),
		position = UDim2.fromOffset(50, 27),
	})
	local button = Kit.button({
		name = "Use",
		text = "",
		size = UDim2.fromOffset(78, 48),
		depth = 4,
		textStyle = "small",
		anchor = Vector2.new(1, 0.5),
		position = UDim2.new(1, -6, 0.5, 0),
		parent = root,
		onActivated = function()
			choose(treat)
		end,
	})
	return { treat = treat, root = root, border = border, name = name, note = note, button = button }
end

function TreatMenu.close()
	if not isOpen then
		return
	end
	isOpen = false
	-- The world gets its input back at once, only the picture needs a moment to leave.
	if outside then
		outside.Visible = false
	end
	if gui and panel and motion then
		local screen = gui
		stopLeaving = Kit.leave(panel, motion, function()
			screen.Enabled = false
		end)
	end
	AudioController.play("ui.close")
	Menus.closed(MENU_ID)
	GuiService.SelectedObject = nil
end

function TreatMenu.open()
	-- A menu lets go of the beam, so it stays shut during a catch.
	local busy = CatchView.isCatching(CatchView.get().stage)
	if isOpen or gui == nil or busy or Menus.isAnyOpen() or not State.isReady() then
		return
	end
	isOpen = true
	stopLeaving()
	draw()
	place()
	gui.Enabled = true
	if outside then
		outside.Visible = true
	end
	if motion then
		Kit.bump(motion, 0.86)
	end
	AudioController.play("ui.open")
	Menus.opened(MENU_ID, TreatMenu.close)
	if InputController.kind() == "gamepad" then
		GuiService.SelectedObject = nil
		for _, row in rows do
			if row.button.isEnabled() then
				GuiService.SelectedObject = row.button.hit
				break
			end
		end
	end
end

function TreatMenu.isOpen(): boolean
	return isOpen
end

function TreatMenu.toggle()
	if isOpen then
		TreatMenu.close()
	else
		TreatMenu.open()
	end
end

-- One extra key next to InputController's actions, only active while no menu is open.
local function bindKey()
	local context = Instance.new("InputContext")
	context.Name = "StarPalsHud"
	local action = Instance.new("InputAction")
	action.Name = "Treats"
	action.Type = Enum.InputActionType.Bool
	for _, key in TreatMenu.KEYS do
		local binding = Instance.new("InputBinding")
		binding.KeyCode = key
		binding.Parent = action
	end
	action.Pressed:Connect(function()
		local profile = State.getProfile()
		if profile and next(profile.treats) ~= nil and UserInputService:GetFocusedTextBox() == nil then
			TreatMenu.toggle()
		end
	end)
	action.Parent = context
	context.Parent = ReplicatedStorage:FindFirstChild("Inputs") or ReplicatedStorage
end

function TreatMenu.start()
	local screen = Kit.screen("Treats", Kit.Order.popover)
	screen.Enabled = false
	gui = screen

	-- Tapping anywhere else closes the chooser.
	local catcher = Instance.new("TextButton")
	catcher.Name = "Outside"
	catcher.Text = ""
	catcher.AutoButtonColor = false
	catcher.BackgroundTransparency = 1
	catcher.Size = UDim2.fromScale(1, 1)
	catcher.Selectable = false
	catcher.Parent = screen
	catcher.Activated:Connect(TreatMenu.close)
	outside = catcher

	local count = #Treats.list
	local holder = Kit.box(screen, {
		name = "Slot",
		size = UDim2.fromOffset(WIDTH, TITLE_HEIGHT + 12 + count * (ROW_HEIGHT + 6) + 6),
		anchor = Vector2.new(1, 0),
		z = 2,
	})
	slot = holder
	Kit.fit(holder)
	Kit.onLayout(place)
	local plate = Kit.box(holder, {
		name = "Panel",
		color = Kit.Color.dusk,
		radius = Kit.Radius.panel,
		stroke = 2,
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
	})
	plate.InputSink = Enum.InputSink.All
	plate.Active = true
	plate.SelectionGroup = true
	plate.SelectionBehaviorUp = Enum.SelectionBehavior.Stop
	plate.SelectionBehaviorDown = Enum.SelectionBehavior.Stop
	plate.SelectionBehaviorLeft = Enum.SelectionBehavior.Stop
	plate.SelectionBehaviorRight = Enum.SelectionBehavior.Stop
	panel = plate
	motion = Kit.motionScale(plate)
	C.pad(plate, 6, 8, 6, 8)
	C.list(plate, Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Top)
	Kit.text(plate, { name = "Title", text = Strings.get("treats.title"), size = 20, box = UDim2.new(1, 0, 0, TITLE_HEIGHT), order = 0 })
	for index, treat in Treats.list do
		table.insert(rows, buildRow(plate, treat, index))
	end

	State.changed:Connect(function(key: string)
		if key == "treats" or key == "activeTreat" then
			draw()
		end
	end)
	bindKey()
end

return TreatMenu
