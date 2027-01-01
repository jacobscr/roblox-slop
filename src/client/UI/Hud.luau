--!strict
-- Permanent HUD, top right: backpack and Stardust, below them the chances of the current spot and the treat.
-- The lower corners stay empty for the thumbstick and the jump button.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Conditions = require(Shared.Config.Conditions)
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
local BUTTON_WIDTH = 150
local COUNT_TIME = 0.4

local Hud = {}

local row: Frame? = nil

type Pill = { root: Frame, label: TextLabel, border: UIStroke, motion: UIScale }

local function newPill(parent: Frame, name: string, glyph: string, order: number): Pill
	local slot = Kit.box(parent, { name = name, size = UDim2.fromOffset(0, ROW_HEIGHT), order = order })
	slot.AutomaticSize = Enum.AutomaticSize.X
	local root = Kit.box(slot, {
		name = "Pill",
		size = UDim2.fromOffset(0, ROW_HEIGHT),
		color = Kit.Color.dusk,
		radius = Kit.Radius.chip,
	})
	root.AutomaticSize = Enum.AutomaticSize.X
	Kit.glass(root, 0.15)
	local border = C.outline(root, 2, Kit.Color.line)
	C.pad(root, 0, 14, 0, 8)
	C.list(root, Enum.FillDirection.Horizontal, 5)
	Kit.glyph(root, "Icon", glyph, 26, 1)
	local label = Kit.text(root, { name = "Value", size = Kit.TextSize.number, order = 2 })
	return { root = root, label = label, border = border, motion = Kit.motionScale(root) }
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
	label.TextSize = Kit.TextSize.body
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
	C.list(values, Enum.FillDirection.Horizontal, 8, Enum.HorizontalAlignment.Right)
	row = values
	local sky = newPill(values, "Sky", "", 0)
	local pack = newPill(values, "Backpack", Kit.iconGlyph("pack"), 1)
	local stardust = newPill(values, "Stardust", Kit.iconGlyph("stardust"), 2)

	local buttons = Kit.box(root, {
		name = "Buttons",
		size = UDim2.new(1, 0, 0, BUTTON_HEIGHT),
		position = UDim2.fromScale(0, 1),
		anchor = Vector2.new(0, 1),
	})
	C.list(buttons, Enum.FillDirection.Horizontal, 14, Enum.HorizontalAlignment.Right)
	local chances = Kit.button({
		name = "Chances",
		text = Strings.get("hud.chances"),
		icon = "chances",
		role = "neutral",
		textStyle = "small",
		depth = 4,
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
		role = "neutral",
		textStyle = "small",
		depth = 4,
		size = UDim2.fromOffset(BUTTON_WIDTH, BUTTON_HEIGHT),
		layoutOrder = 2,
		parent = buttons,
		onActivated = TreatMenu.toggle,
	})
	local treatKey = Kit.keyCap(treat.root, 20)
	treatKey.root.Position = UDim2.new(0, 6, 1, -8)
	treatKey.root.AnchorPoint = Vector2.new(0, 1)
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
		pack.border.Color = if full then Kit.Color.bad else Kit.Color.line
		if full and not wasFull then
			Kit.bump(pack.motion, 1.2)
		end
		wasFull = full
	end

	-- Day or night and the weather here, each with the time left. Newcomers on phones see it after the tutorial.
	local skyIcon = sky.root:FindFirstChild("Icon") :: TextLabel
	local function drawSky()
		local weatherId, weatherLeft = State.getWeather()
		local time = Format.time(State.getPhaseLeft())
		-- One time only, with its picture. A computer has room to say what it means.
		skyIcon.Text = Kit.iconGlyph(weatherId or (if State.isNight() then "night" else "day"))
		if weatherId then
			local left = Format.time(weatherLeft)
			sky.label.Text = if Kit.isSmall() then left else `{Conditions.weather.byId[weatherId].name} {left}`
		elseif Kit.isSmall() then
			sky.label.Text = time
		else
			sky.label.Text = Strings.get(if State.isNight() then "hud.dayIn" else "hud.nightIn", { time = time })
		end
		sky.border.Color = if weatherId then Conditions.weather.byId[weatherId].color else Kit.Color.line
		local step = State.getTutorialStep()
		local learning = step > 0 and step < 6
		-- No day and no night in space: TideClock stands here instead.
		sky.root.Visible = State.getConditions() ~= nil and not (learning and Kit.isSmall()) and not State.isInSpace()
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
			treat.setRole("neutral")
		end
		-- Nothing to choose before the first treat, so the HUD stays small for newcomers.
		treat.root.Visible = totalTreats() > 0 or active ~= nil
	end

	-- On phones a window or the big card fills the screen, and the HUD and Pip would stick out behind it.
	local function drawVisible()
		local covered = Menus.isAnyOpen() and not TreatMenu.isOpen()
		root.Visible = State.isReady() and not covered
		Kit.topStack().Visible = not covered
	end
	Menus.changed:Connect(drawVisible)
	Kit.onLayout(drawVisible)

	local function drawAll()
		drawVisible()
		drawSky()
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
		elseif key == "conditions" or key == "tutorial" or key == "site" then
			drawSky()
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
	task.spawn(function()
		while true do
			drawSky()
			task.wait(1)
		end
	end)
	drawAll()
end

return Hud
