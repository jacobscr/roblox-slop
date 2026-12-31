--!strict
-- Small chooser below the treat button: which treat is used for the next catches. Opens by tap, T or gamepad Y.

local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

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
local ROW_HEIGHT = 58
local TOP = 108 -- units below the top edge: right under the HUD buttons

local TreatMenu = {}

TreatMenu.KEYS = { keyboard = Enum.KeyCode.T, gamepad = Enum.KeyCode.ButtonY } :: { [string]: Enum.KeyCode }

type Row = { treat: Types.TreatDef, root: Frame, border: UIStroke, count: TextLabel, button: any }

local gui: ScreenGui? = nil
local rows: { Row } = {}
local motion: UIScale? = nil
local isOpen = false
local waiting = false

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
		row.count.Text = if inUse
			then `{Strings.get("kiosk.using")} · {Strings.get("kiosk.treatLeft", { count = count })}`
			else Strings.get("kiosk.treatLeft", { count = count })
		row.count.TextColor3 = if inUse then Kit.Color.good else Kit.Color.textMid
		row.border.Color = if inUse then Kit.Color.good else Kit.Color.ink
		local usable = inUse or count > 0
		row.button.setText(Strings.get(if inUse then "treats.stop" else "kiosk.use"))
		row.button.setRole(if not usable or waiting then "locked" elseif inUse then "neutral" else "go")
		row.button.setEnabled(usable and not waiting)
	end
end

local function choose(treat: Types.TreatDef)
	if waiting then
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
		color = Kit.Theme.Palette.duskRaised,
		radius = UDim.new(0, 14),
	})
	local border = C.outline(root, 2.5)
	local icon = Kit.glyph(root, "Icon", Kit.iconGlyph(treat.id), 34)
	icon.AnchorPoint = Vector2.new(0, 0.5)
	icon.Position = UDim2.new(0, 8, 0.5, 0)
	Kit.text(root, {
		name = "Name",
		text = treat.name,
		size = Kit.TextSize.body,
		align = Enum.TextXAlignment.Left,
		position = UDim2.fromOffset(50, 4),
	})
	Kit.text(root, {
		name = "Blurb",
		text = treat.blurb,
		size = Kit.TextSize.small,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		box = UDim2.fromOffset(176, 17),
		position = UDim2.fromOffset(50, 22),
	})
	local count = Kit.text(root, {
		name = "Count",
		size = Kit.TextSize.small,
		calm = true,
		align = Enum.TextXAlignment.Left,
		position = UDim2.fromOffset(50, 38),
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
	return { treat = treat, root = root, border = border, count = count, button = button }
end

function TreatMenu.close()
	if not isOpen then
		return
	end
	isOpen = false
	if gui then
		gui.Enabled = false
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
	draw()
	gui.Enabled = true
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
		if profile and next(profile.treats) ~= nil then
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
	local outside = Instance.new("TextButton")
	outside.Name = "Outside"
	outside.Text = ""
	outside.AutoButtonColor = false
	outside.BackgroundTransparency = 1
	outside.Size = UDim2.fromScale(1, 1)
	outside.Selectable = false
	outside.Parent = screen
	outside.Activated:Connect(TreatMenu.close)

	local count = #Treats.list
	local slot = Kit.box(screen, {
		name = "Slot",
		size = UDim2.fromOffset(WIDTH, 40 + count * (ROW_HEIGHT + 6) + 6),
		anchor = Vector2.new(1, 0),
		z = 2,
	})
	Kit.fit(slot)
	Kit.onLayout(function()
		slot.Position = UDim2.new(1, -8, 0, math.min(TOP * Kit.getScale(), math.max(0, screen.AbsoluteSize.Y - slot.Size.Y.Offset * Kit.getScale() - 8)))
	end)
	local panel = Kit.box(slot, {
		name = "Panel",
		color = Kit.Color.dusk,
		radius = UDim.new(0, 20),
		stroke = 4,
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
	})
	panel.InputSink = Enum.InputSink.All
	panel.Active = true
	panel.SelectionGroup = true
	panel.SelectionBehaviorUp = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorDown = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorLeft = Enum.SelectionBehavior.Stop
	panel.SelectionBehaviorRight = Enum.SelectionBehavior.Stop
	motion = Kit.motionScale(panel)
	C.pad(panel, 6, 8, 6, 8)
	C.list(panel, Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Top)
	Kit.text(panel, { name = "Title", text = Strings.get("treats.title"), size = 20, box = UDim2.new(1, 0, 0, 28), order = 0 })
	for index, treat in Treats.list do
		table.insert(rows, buildRow(panel, treat, index))
	end

	State.changed:Connect(function(key: string)
		if key == "treats" or key == "activeTreat" then
			draw()
		end
	end)
	bindKey()
end

return TreatMenu
