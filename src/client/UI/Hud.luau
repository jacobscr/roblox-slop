--!strict
-- Permanent HUD, top right: bag and Stardust, below them who lives here and the treat. Icons and words without boxes; a
-- soft shade at the edges of the screen keeps them readable on a bright sky. Day and night: DayArc.
-- The lower corners stay empty for the thumbstick and the jump button.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Economy = require(Shared.Config.Economy)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local Format = require(Shared.Logic.Format)

local State = require(script.Parent.Parent.State)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local CatchView = require(script.Parent.CatchView)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local Odds = require(script.Parent.Odds)
local SignRoom = require(script.Parent.SignRoom)
local TreatMenu = require(script.Parent.TreatMenu)

local C = Kit.C

local ROW_HEIGHT = 40
local BUTTON_HEIGHT = 48
local BUTTON_WIDTH = 118
local COUNT_TIME = 0.4

local Hud = {}

local row: Frame? = nil

-- Dark at the edge, nothing towards the middle.
local function startEdges(): ScreenGui
	local gui = Kit.screen("Edge", Kit.Order.edge, Enum.ScreenInsets.None)
	for _, edge in {
		{ name = "Top", size = UDim2.fromScale(1, 0.3), turn = 90, dark = 0.42 },
		{ name = "Left", size = UDim2.fromScale(0.24, 1), turn = 0, dark = 0.56 },
	} do
		local strip = Kit.box(gui, { name = edge.name, size = edge.size, color = Kit.Color.veil })
		local fade = Instance.new("UIGradient")
		fade.Rotation = edge.turn
		fade.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, edge.dark),
			NumberSequenceKeypoint.new(0.45, 1 - (1 - edge.dark) * 0.45),
			NumberSequenceKeypoint.new(1, 1),
		})
		fade.Parent = strip
	end
	return gui
end

type Value = { root: Frame, label: TextLabel, motion: UIScale }

local function newValue(parent: Frame, name: string, icon: string, order: number): Value
	local root = Kit.box(parent, { name = name, size = UDim2.fromOffset(0, ROW_HEIGHT), order = order })
	root.AutomaticSize = Enum.AutomaticSize.X
	C.list(root, Enum.FillDirection.Horizontal, 6)
	Kit.glyph(root, "Icon", Kit.iconGlyph(icon), 24, 1)
	local label = Kit.text(root, { name = "Value", size = Kit.TextSize.number, order = 2 })
	return { root = root, label = label, motion = Kit.motionScale(root) }
end

local function totalTreats(): number
	local profile = State.getProfile()
	local sum = 0
	if profile then
		for _, treat in Treats.list do
			sum += profile.treats[treat.id] or 0
		end
	end
	return sum
end

-- Line under Pip while another player stands close: both have more luck.
local function startBuddy()
	local tag, label = Kit.tag(Kit.topStack(), "Buddy", Kit.Color.good, 3)
	label.TextSize = Kit.small(Kit.TextSize.body)
	label.Text = `{Kit.iconGlyph("buddy")} {Strings.get("hud.buddy", { luck = Format.luck(Economy.luck.buddy) })}`
	local function draw()
		tag.Visible = State.isBuddyNear() and State.getSpot() ~= nil
	end
	State.changed:Connect(function(key: string)
		if key == "buddy" or key == "spot" then
			draw()
		end
	end)
	draw()
end

-- The row in the top right corner, after start. TideClock puts its pill there.
function Hud.getRow(): Frame?
	return row
end

function Hud.start()
	local gui = Kit.screen("Hud", Kit.Order.hud)
	local root = Kit.box(gui, {
		name = "TopRight",
		size = UDim2.fromOffset(320, Kit.HUD_HEIGHT),
		anchor = Vector2.new(1, 0),
	})
	Kit.fit(root)
	Kit.onLayout(function()
		local margin = Kit.hudMargin()
		root.Position = UDim2.new(1, -margin, 0, margin)
	end)

	local values = Kit.box(root, { name = "Values", size = UDim2.new(1, 0, 0, ROW_HEIGHT) })
	C.list(values, Enum.FillDirection.Horizontal, 18, Enum.HorizontalAlignment.Right)
	row = values
	local pack = newValue(values, "Backpack", "pack", 1)
	local stardust = newValue(values, "Stardust", "stardust", 2)
	local edges = startEdges()

	local buttons = Kit.box(root, {
		name = "Buttons",
		size = UDim2.new(1, 0, 0, BUTTON_HEIGHT),
		position = UDim2.fromScale(0, 1),
		anchor = Vector2.new(0, 1),
	})
	C.list(buttons, Enum.FillDirection.Horizontal, 6, Enum.HorizontalAlignment.Right)
	local chances = Kit.button({
		name = "Chances",
		text = Strings.get("hud.chances"),
		icon = "chances",
		role = "here",
		textStyle = "small",
		size = UDim2.fromOffset(BUTTON_WIDTH, BUTTON_HEIGHT),
		layoutOrder = 1,
		parent = buttons,
		onActivated = function()
			local spotId = State.getSpot()
			if spotId then
				Odds.open(spotId)
			end
		end,
	})
	local treat = Kit.button({
		name = "Treat",
		text = Strings.get("hud.treats"),
		icon = "treat",
		role = "here",
		textStyle = "small",
		size = UDim2.fromOffset(BUTTON_WIDTH, BUTTON_HEIGHT),
		layoutOrder = 2,
		parent = buttons,
		onActivated = TreatMenu.toggle,
	})
	for _, button in { chances, treat } do -- plain words here: nothing is chosen
		local mark = button.root:FindFirstChild("Mark", true)
		if mark then
			mark:Destroy()
		end
	end
	local treatKey = Kit.keyCap(treat.root, 20)
	treatKey.root.Position = UDim2.fromScale(0, 0.5)
	treatKey.root.AnchorPoint = Vector2.new(0.5, 0.5)
	treatKey.root.ZIndex = 12

	for _, frame in { values, buttons, Kit.topStack() } do
		SignRoom.reserve(frame)
	end

	-- Stardust counts up -----------------------------------------------------------
	local shown = Instance.new("NumberValue")
	local countTween: Tween? = nil
	local target = 0
	shown.Changed:Connect(function(value: number)
		-- Exact while it is short, so small sales are visible.
		stardust.label.Text = if value < 100000 then Format.commas(value + 0.5) else Format.compact(value)
	end)
	stardust.label.Text = "0"

	local function drawStardust(animate: boolean)
		local value = State.getStardust()
		if countTween then
			countTween:Cancel()
			countTween = nil
		end
		if animate and value ~= target and not Kit.isCalm() then
			countTween = Kit.fade(shown, COUNT_TIME, { Value = value })
			Kit.bump(stardust.motion, 1.12)
		else
			shown.Value = value
		end
		target = value
	end

	local wasFull = false
	local function drawPack()
		local full = State.isBackpackFull()
		local text = Strings.get("pack.count", { count = State.getBackpackCount(), max = State.getBackpackCapacity() })
		-- The row is short on phones, and the word says it all.
		pack.label.Text = if not full then text elseif Kit.isSmall() then Strings.get("hud.packFull") else `{text} {Strings.get("hud.packFull")}`
		pack.label.TextColor3 = if full then Kit.Color.bad else Kit.Color.textHi
		if full and not wasFull then
			Kit.bump(pack.motion, 1.2)
		end
		wasFull = full
	end

	local function drawTreat()
		local profile = State.getProfile()
		local active = profile and profile.activeTreat
		local count = if profile and active then profile.treats[active] or 0 else 0
		if active and count > 0 then
			treat.setIcon(active)
			treat.setText(Strings.get("hud.treatOn", { count = count }))
			treat.setRole("premium")
		else
			treat.setIcon("treat")
			treat.setText(Strings.get("hud.treats"))
			treat.setRole("here")
		end
		-- Nothing to choose before the first treat, so the HUD stays small for newcomers.
		treat.root.Visible = totalTreats() > 0 or active ~= nil
	end

	-- On phones a window or the big card fills the screen, and the HUD and Pip would stick out behind it.
	local function drawVisible()
		local covered = Menus.isAnyOpen() and not TreatMenu.isOpen()
		root.Visible = State.isReady() and not covered
		edges.Enabled = root.Visible
		Kit.topStack().Visible = not covered
	end
	Menus.changed:Connect(drawVisible)
	Kit.onLayout(drawVisible)

	local function drawAll()
		drawVisible()
		drawStardust(false)
		drawPack()
		drawTreat()
		chances.root.Visible = State.getSpot() ~= nil
	end

	State.changed:Connect(function(key: string)
		if key == "profile" then
			drawAll()
		elseif key == "stardust" then
			drawStardust(true)
		elseif key == "backpack" or key == "stats" then
			drawPack()
		elseif key == "treats" or key == "activeTreat" then
			drawTreat()
		elseif key == "spot" then
			chances.root.Visible = State.getSpot() ~= nil
		end
	end)
	-- Opening a menu would let go of the beam, so the buttons leave during a catch.
	CatchView.changed:Connect(function(view: CatchView.View)
		buttons.Visible = not CatchView.isCatching(view.stage)
	end)

	local function drawKey()
		local kind = InputController.kind()
		treatKey.set(TreatMenu.KEYS[kind])
	end
	InputController.kindChanged:Connect(drawKey)
	drawKey()
	startBuddy()
	drawAll()
end

return Hud
