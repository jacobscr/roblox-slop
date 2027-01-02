--!strict
-- The four menus and the gift clock: a line icon with its word, no box. Phones: a small block in the top left corner.
-- Computers: a column on the left edge. Keys 1 to 4 and the D-pad open the same menus. A warm dot = something waits there.

local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.StarPals.Shared
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)

local State = require(script.Parent.Parent.State)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local FlightController = require(script.Parent.Parent.Controllers.FlightController)
local TravelController = require(script.Parent.Parent.Controllers.TravelController)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Backpack = require(script.Parent.Backpack)
local Book = require(script.Parent.Book)
local CatchView = require(script.Parent.CatchView)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local SettingsMenu = require(script.Parent.SettingsMenu)
local SignRoom = require(script.Parent.SignRoom)
local Tasks = require(script.Parent.Tasks)

local SMALL_CELL, LARGE_CELL = Vector2.new(60, 50), Vector2.new(150, 48)
local GIFT_HEIGHT = 48
local KEY_WIDTH = 24 -- computers: the key stands before the icon

type Entry = {
	id: string,
	icon: string,
	toggle: () -> (),
	marked: (() -> boolean)?,
	key: Enum.KeyCode,
	pad: Enum.KeyCode,
}
local ENTRIES: { Entry } = {
	{ id = "book", icon = "book", toggle = Book.toggle, marked = Book.hasReward, key = Enum.KeyCode.One, pad = Enum.KeyCode.DPadUp },
	{ id = "pack", icon = "pack", toggle = Backpack.toggle, key = Enum.KeyCode.Two, pad = Enum.KeyCode.DPadLeft },
	{ id = "tasks", icon = "tasks", toggle = Tasks.toggle, marked = Tasks.hasReward, key = Enum.KeyCode.Three, pad = Enum.KeyCode.DPadDown },
	{ id = "settings", icon = "settings", toggle = SettingsMenu.toggle, key = Enum.KeyCode.Four, pad = Enum.KeyCode.DPadRight },
}

local HudMenu = {}

type Item = { entry: Entry?, root: Frame, label: TextLabel, glyph: TextLabel, dot: Frame, key: TextLabel, pad: Kit.KeyCap }

-- An icon and a word that can be pressed.
local function newItem(parent: Instance, name: string, icon: string, order: number, onPress: () -> ()): Item
	local root = Kit.box(parent, { name = name, order = order })
	local glyph = Kit.glyph(root, "Glyph", Kit.iconGlyph(icon), 26)
	local label = Kit.text(root, { name = "Label", size = Kit.TextSize.body })
	local dot = Kit.box(glyph, {
		name = "Mark",
		size = UDim2.fromOffset(10, 10),
		position = UDim2.new(1, 1, 0, 0),
		anchor = Vector2.new(0.5, 0.5),
		color = Kit.Color.gold,
		radius = Kit.Radius.round,
		z = 3,
	})
	dot.Visible = false
	local key = Kit.text(root, { name = "Key", size = Kit.TextSize.small, color = Kit.Color.textMid, position = UDim2.new(0, 6, 0.5, 0), anchor = Vector2.new(0, 0.5) })
	local pad = Kit.keyCap(root, 20)
	pad.root.AnchorPoint = Vector2.new(0, 0.5)
	pad.root.Position = UDim2.fromScale(0, 0.5)
	local hit = Instance.new("TextButton")
	hit.Name = "Button"
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.BackgroundTransparency = 1
	hit.Size = UDim2.fromScale(1, 1)
	hit.ZIndex = 5
	Kit.focusRing(hit, Kit.Radius.card)
	local function light(on: boolean)
		glyph.TextColor3 = if on then Kit.Color.gold else Kit.Color.textHi
		label.TextColor3 = glyph.TextColor3
	end
	hit.MouseEnter:Connect(function()
		light(true)
	end)
	hit.MouseLeave:Connect(function()
		light(false)
	end)
	hit.Activated:Connect(function()
		light(false)
		AudioController.play("ui.click")
		onPress()
	end)
	hit.Parent = root
	return { entry = nil :: Entry?, root = root, label = label, glyph = glyph, dot = dot, key = key, pad = pad }
end

-- Phones: the word below the icon. Computers: in one line.
local function layItem(item: Item, small: boolean)
	item.glyph.Size = UDim2.fromOffset(if small then 24 else 28, if small then 24 else 28)
	item.glyph.TextSize = if small then 21 else 24
	item.glyph.AnchorPoint = if small then Vector2.new(0.5, 0) else Vector2.new(0, 0.5)
	item.glyph.Position = if small then UDim2.new(0.5, 0, 0, 3) else UDim2.new(0, KEY_WIDTH, 0.5, 0)
	item.label.TextSize = if small then Kit.TextSize.small else 22
	item.label.AnchorPoint = if small then Vector2.new(0.5, 1) else Vector2.new(0, 0.5)
	item.label.Position = if small then UDim2.new(0.5, 0, 1, -3) else UDim2.new(0, KEY_WIDTH + 40, 0.5, 0)
end

local function mayOpen(): boolean
	return State.isReady() and not TravelController.isTravelling() and not CatchView.isCatching(CatchView.get().stage)
end

-- Opening a menu with a key: only in the open world, because the D-pad moves the focus inside a window.
local function bindKeys()
	local context = Instance.new("InputContext")
	context.Name = "StarPalsMenuKeys"
	context.Priority = 1500
	context.Sink = false
	for _, entry in ENTRIES do
		local action = Instance.new("InputAction")
		action.Name = entry.id
		action.Type = Enum.InputActionType.Bool
		for _, key in { entry.key, entry.pad } do
			local binding = Instance.new("InputBinding")
			binding.KeyCode = key
			binding.Parent = action
		end
		action.Pressed:Connect(function()
			-- Typing in the chat, or walking through the HUD buttons with the D-pad.
			if UserInputService:GetFocusedTextBox() or GuiService.SelectedObject then
				return
			end
			if mayOpen() and not Menus.isAnyOpen() then
				entry.toggle()
			end
		end)
		action.Parent = context
	end
	context.Parent = ReplicatedStorage:FindFirstChild("Inputs") or ReplicatedStorage
	Menus.changed:Connect(function(open: boolean)
		context.Enabled = not open
	end)
end

local buttons: GuiObject? = nil

-- The menu buttons on the screen: upper left corner and size in pixels, for what has to stay clear of them.
function HudMenu.area(): (Vector2, Vector2)
	local grid = buttons
	if grid == nil then
		return Vector2.zero, Vector2.zero
	end
	return grid.AbsolutePosition, grid.AbsoluteSize
end

function HudMenu.start()
	local gui = Kit.screen("Menu", Kit.Order.hud)
	local root = Kit.box(gui, { name = "Menu" })
	Kit.fit(root)
	SignRoom.reserve(root)
	local grid = Kit.box(root, { name = "Buttons" })
	buttons = grid
	local layout = Instance.new("UIGridLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = grid

	local items: { Item } = {}
	for order, entry in ENTRIES do
		local item = newItem(grid, entry.id, entry.icon, order, function()
			if mayOpen() then
				entry.toggle()
			end
		end)
		item.entry = entry
		items[order] = item
	end
	-- The gift clock leads to the tasks, where the gift is claimed.
	local gift = newItem(root, "Gift", "gift", 0, function()
		if mayOpen() then
			Tasks.toggle()
		end
	end)

	Kit.onLayout(function()
		local small = Kit.isSmall()
		local margin = Kit.hudMargin()
		local cell = if small then SMALL_CELL else LARGE_CELL
		local columns = if small then 2 else 1
		local rows = math.ceil(#ENTRIES / columns)
		layout.CellPadding = UDim2.fromOffset(2, 2)
		layout.FillDirectionMaxCells = columns
		layout.CellSize = UDim2.fromOffset(cell.X, cell.Y)
		local width, height = columns * cell.X + (columns - 1) * 2, rows * (cell.Y + 2)
		grid.Size = UDim2.fromOffset(width, height)
		root.Size = UDim2.fromOffset(width, height + GIFT_HEIGHT)
		root.AnchorPoint = Vector2.new(0, if small then 0 else 0.5)
		root.Position = if small then UDim2.fromOffset(margin, margin) else UDim2.new(0, margin, 0.46, 0)
		for _, item in items do
			layItem(item, small)
			if item.entry then
				item.label.Text = Strings.get((if small then "menu.short." else "menu.") .. item.entry.id)
			end
		end
		layItem(gift, small)
		gift.root.Size = UDim2.fromOffset(cell.X, GIFT_HEIGHT)
		gift.root.Position = UDim2.fromOffset(0, height)
	end)

	local function drawKeys()
		local kind = InputController.kind()
		for order, item in items do
			item.key.Text = if kind == "keyboard" then tostring(order) else ""
			item.pad.set(if kind == "gamepad" and item.entry then item.entry.pad else nil)
		end
	end
	InputController.kindChanged:Connect(drawKeys)
	drawKeys()

	local function drawVisible()
		local catching = CatchView.isCatching(CatchView.get().stage)
		root.Visible = State.isReady() and not Menus.isAnyOpen() and not catching
		-- On a phone it would lie under the steering thumb.
		gift.root.Visible = not (Kit.isSmall() and FlightController.isActive())
	end
	FlightController.stateChanged:Connect(drawVisible)
	Kit.onLayout(drawVisible)
	Menus.changed:Connect(drawVisible)
	CatchView.changed:Connect(drawVisible)

	local function drawMarks()
		for _, item in items do
			local marked = item.entry and item.entry.marked
			item.dot.Visible = marked ~= nil and marked()
		end
	end
	local wasReady: boolean? = nil
	local function drawGift()
		if not State.isReady() then
			return
		end
		local left = State.getGiftLeft()
		local ready = left <= 0
		gift.label.Text = if ready then Strings.get("gift.open") else Format.time(left)
		if ready ~= wasReady then
			gift.dot.Visible = ready
			if ready and wasReady == false then
				State.showToast("success", "gift.ready")
				AudioController.haptic("tick")
			end
			wasReady = ready
			drawMarks()
		end
	end

	State.changed:Connect(function(key: string)
		if key == "profile" then
			drawVisible()
			drawGift()
			drawMarks()
		elseif key == "index" or key == "claimed" or key == "quests" or key == "gift" then
			drawGift()
			drawMarks()
		end
	end)
	drawVisible()
	bindKeys()
	task.spawn(function()
		while true do
			drawGift()
			task.wait(1)
		end
	end)
end

return HudMenu
