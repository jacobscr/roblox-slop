--!strict
-- The four menu buttons and the gift clock. Phones: a small block in the top left corner. Computers: a column on the
-- left edge. Keys 1 to 4 and the D-pad open the same menus.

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

local SMALL_SIZE, LARGE_SIZE = 51, 62
local SMALL_WIDTH = 56 -- phones: the word stands inside the button
local LARGE_LABEL = 20
local GAP = 8
local SMALL_GAP = 11 -- the outlines take three of it
local GIFT_HEIGHT = 44

type Entry = {
	id: string,
	icon: string,
	role: any,
	toggle: () -> (),
	marked: (() -> boolean)?,
	key: Enum.KeyCode,
	pad: Enum.KeyCode,
}
local ENTRIES: { Entry } = {
	{ id = "book", icon = "book", role = "neutral", toggle = Book.toggle, marked = Book.hasReward, key = Enum.KeyCode.One, pad = Enum.KeyCode.DPadUp },
	{ id = "pack", icon = "pack", role = "neutral", toggle = Backpack.toggle, key = Enum.KeyCode.Two, pad = Enum.KeyCode.DPadLeft },
	{ id = "tasks", icon = "tasks", role = "neutral", toggle = Tasks.toggle, marked = Tasks.hasReward, key = Enum.KeyCode.Three, pad = Enum.KeyCode.DPadDown },
	{ id = "settings", icon = "settings", role = "neutral", toggle = SettingsMenu.toggle, key = Enum.KeyCode.Four, pad = Enum.KeyCode.DPadRight },
}

local HudMenu = {}

type Item = { entry: Entry, root: Frame, button: any, label: TextLabel, glyph: TextLabel, badge: Frame, key: Kit.KeyCap }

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
		local slot = Kit.box(grid, { name = entry.id, order = order })
		local button = Kit.button({
			name = "Button",
			text = "",
			role = entry.role,
			depth = 4,
			size = UDim2.fromOffset(SMALL_SIZE, SMALL_SIZE),
			position = UDim2.fromScale(0.5, 0),
			anchor = Vector2.new(0.5, 0),
			parent = slot,
			onActivated = function()
				if mayOpen() then
					entry.toggle()
				end
			end,
		})
		-- Bigger than the icon a button brings, because here it stands alone.
		local glyph = Kit.glyph(button.root, "Glyph", Kit.iconGlyph(entry.icon), SMALL_SIZE)
		glyph.AnchorPoint = Vector2.new(0.5, 0.5)
		glyph.Position = UDim2.new(0.5, 0, 0.5, -2)
		glyph.ZIndex = 11
		local label = Kit.text(slot, {
			name = "Label",
			text = Strings.get("menu." .. entry.id),
			size = 15,
			box = UDim2.new(1, 20, 0, LARGE_LABEL),
			position = UDim2.fromScale(0.5, 1),
			anchor = Vector2.new(0.5, 1),
		})
		label.TextWrapped = false
		label.ZIndex = 12
		label.TextTruncate = Enum.TextTruncate.None
		local badge = Kit.badge(slot, "Badge", 20)
		badge.set("!", Kit.Color.gold)
		badge.root.AnchorPoint = Vector2.new(1, 0)
		badge.root.Position = UDim2.new(1, 5, 0, -5)
		badge.root.ZIndex = 12
		local key = Kit.keyCap(slot, 20)
		key.root.AnchorPoint = Vector2.new(0, 0)
		key.root.Position = UDim2.fromOffset(-6, -5)
		key.root.ZIndex = 12
		items[order] = { entry = entry, root = slot, button = button, label = label, glyph = glyph, badge = badge.root, key = key }
	end

	-- The gift clock doubles as a button to the tasks window, where the gift is claimed.
	local gift = Kit.button({
		name = "Gift",
		text = "",
		icon = "gift",
		role = "neutral",
		textStyle = "small",
		depth = 4,
		size = UDim2.fromOffset(SMALL_WIDTH * 2 + GAP, GIFT_HEIGHT),
		parent = root,
		onActivated = function()
			if mayOpen() then
				Tasks.toggle()
			end
		end,
	})

	Kit.onLayout(function()
		local small = Kit.isSmall()
		local margin = Kit.hudMargin()
		local size = if small then SMALL_SIZE else LARGE_SIZE
		local cell = if small then Vector2.new(SMALL_WIDTH, size) else Vector2.new(size + 26, size + LARGE_LABEL + 2)
		local gap = if small then SMALL_GAP else 12
		local side = if small then SMALL_GAP else GAP
		local columns = if small then 2 else 1
		local rows = math.ceil(#ENTRIES / columns)
		local width = columns * cell.X + (columns - 1) * side
		local height = rows * cell.Y + (rows - 1) * gap
		layout.CellPadding = UDim2.fromOffset(side, gap)
		layout.FillDirectionMaxCells = columns
		layout.CellSize = UDim2.fromOffset(cell.X, cell.Y)
		grid.Size = UDim2.fromOffset(width, height)
		root.Size = UDim2.fromOffset(width, height + gap + GIFT_HEIGHT)
		root.AnchorPoint = Vector2.new(0, if small then 0 else 0.5)
		root.Position = if small then UDim2.fromOffset(margin, margin) else UDim2.new(0, margin + 4, 0.46, 0)
		for _, item in items do
			item.button.root.Size = UDim2.fromOffset(if small then SMALL_WIDTH else size, size)
			item.label.Text = Strings.get((if small then "menu.short." else "menu.") .. item.entry.id)
			item.label.TextSize = if small then 14 else 15
			item.label.Position = if small then UDim2.new(0.5, 0, 1, -5) else UDim2.fromScale(0.5, 1)
			item.label.Size = UDim2.new(1, if small then 0 else 20, 0, if small then 15 else LARGE_LABEL)
			item.glyph.TextSize = size * (if small then 0.46 else 0.58)
			item.glyph.Position = UDim2.new(0.5, 0, 0.5, if small then -9 else -2)
		end
		gift.root.Size = UDim2.fromOffset(if small then width else width + 14, GIFT_HEIGHT)
		gift.root.AnchorPoint = Vector2.new(0.5, 0)
		gift.root.Position = UDim2.fromOffset(width / 2, height + gap)
	end)

	local function drawKeys()
		local kind = InputController.kind()
		for _, item in items do
			item.key.set(if kind == "gamepad" then item.entry.pad elseif kind == "keyboard" then item.entry.key else nil)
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
			local marked = item.entry.marked
			item.badge.Visible = marked ~= nil and marked()
		end
	end
	local wasReady: boolean? = nil
	local function drawGift()
		if not State.isReady() then
			return
		end
		local left = State.getGiftLeft()
		local ready = left <= 0
		gift.setText(if ready then Strings.get("gift.open") else Format.time(left))
		if ready ~= wasReady then
			gift.setRole(if ready then "premium" else "neutral")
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
