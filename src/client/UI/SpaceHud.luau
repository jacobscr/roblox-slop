--!strict
-- What the ship can do right here, above its numbers: dock at the station, sell at a buoy, feed Luma, take a photo.
-- In the same place the running race with ring, time and next medal. Below both: shoal, Luma's luck and comet dust.
-- Touch gets one button, everybody else the key E, on a gamepad the right stick.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local SpaceZones = require(Shared.Config.SpaceZones)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)
local SpaceRules = require(Shared.Logic.SpaceRules)

local FlightController = require(script.Parent.Parent.Controllers.FlightController)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local SpaceController = require(script.Parent.Parent.Controllers.SpaceController)
local State = require(script.Parent.Parent.State)
local CatchView = require(script.Parent.CatchView)
local Kiosk = require(script.Parent.Kiosk)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)

local C = Kit.C
local PILL = UDim.new(0.5, 0)
local KEYS = { keyboard = Enum.KeyCode.E, gamepad = Enum.KeyCode.ButtonR3 }
local NUMBERS_HEIGHT = 58 -- panel of FlightHud below
local PILL_HEIGHT = 46 -- of CatchHud
local TICK = 0.1
local RESULT_TIME = 5
local MEDALS = { "bronze", "silver", "gold" }
local MEDAL_COLORS: { [string]: Color3 } = {
	gold = Color3.fromRGB(255, 214, 90),
	silver = Color3.fromRGB(214, 222, 236),
	bronze = Color3.fromRGB(222, 160, 112),
}

local SpaceHud = {}

local started = false

local function run()
	local action = SpaceController.getAction()
	if action == nil or Menus.isAnyOpen() then
		return
	elseif action.kind == "station" or action.kind == "buoy" then
		-- The ship stops by itself while a window is open; the server checks the distance of every sale.
		Kiosk.open("sell", nil, action.kind == "buoy")
	else
		SpaceController.act()
	end
end

-- The next medal that can still be reached, with its limit.
local function nextMedal(race: SpaceController.Race, seconds: number): (string?, number)
	for index = #MEDALS, 1, -1 do
		local name = MEDALS[index]
		local limit = (race.times :: { [string]: number })[name]
		if seconds <= limit then
			return name, limit
		end
	end
	return nil, 0
end

function SpaceHud.start()
	if started then
		return
	end
	started = true
	local gui = Kit.screen("Space", Kit.Order.hud)
	gui.Enabled = false

	local stack = Kit.box(gui, { name = "Stack", size = UDim2.fromOffset(0, 0), anchor = Vector2.new(0.5, 1) })
	stack.AutomaticSize = Enum.AutomaticSize.XY
	C.list(stack, Enum.FillDirection.Vertical, 8, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Bottom)
	Kit.fit(stack)
	local function place()
		-- CatchHud shows its pill in the same column, right above the numbers.
		local stage = CatchView.get().stage
		local isPill = stage == "full" or (stage == "ready" and InputController.kind() ~= "touch")
		local below = NUMBERS_HEIGHT + 10 + (if isPill then PILL_HEIGHT + 10 else 0)
		stack.Position = UDim2.new(0.5, 0, 1, -(Kit.hudMargin() + below * Kit.getScale()))
	end
	Kit.onLayout(place)
	CatchView.changed:Connect(place)
	InputController.kindChanged:Connect(place)

	-- Race -------------------------------------------------------------------------------
	local panel = Kit.box(stack, { name = "Race", size = UDim2.fromOffset(0, 40), order = 1, color = Kit.Color.dusk, radius = PILL })
	panel.AutomaticSize = Enum.AutomaticSize.X
	panel.Visible = false
	Kit.glass(panel, 0.15)
	local border = C.outline(panel, 3)
	C.pad(panel, 0, 18, 0, 18)
	C.list(panel, Enum.FillDirection.Horizontal, 14)
	local rings = Kit.text(panel, { name = "Rings", size = Kit.TextSize.body, order = 1 })
	-- Fixed box: digits of different width would make the panel tremble.
	local time = Kit.text(panel, { name = "Time", size = Kit.TextSize.number, order = 2, box = UDim2.fromOffset(84, 30) })
	local medal = Kit.text(panel, { name = "Medal", size = Kit.TextSize.body, order = 3 })
	local panelMotion = Kit.motionScale(panel)

	-- Action -------------------------------------------------------------------------------
	local button = Kit.button({
		name = "Action",
		text = "",
		role = "go",
		textStyle = "small",
		depth = 5,
		size = UDim2.fromOffset(196, 50),
		layoutOrder = 2,
		parent = stack,
		onActivated = run,
	})
	button.hit.Selectable = false
	button.root.Visible = false
	local hint = Kit.box(stack, { name = "Hint", size = UDim2.fromOffset(0, 42), order = 2, color = Kit.Color.dusk, radius = PILL })
	hint.AutomaticSize = Enum.AutomaticSize.X
	hint.Visible = false
	Kit.glass(hint, 0.15)
	C.pad(hint, 0, 16, 0, 8)
	C.list(hint, Enum.FillDirection.Horizontal, 8)
	local cap = Kit.keyCap(hint, 30, 1)
	local hintText = Kit.text(hint, { name = "Text", size = Kit.TextSize.body, order = 2 })
	local hintMotion = Kit.motionScale(hint)

	-- Shoal, Luma and comet ---------------------------------------------------------------------------
	local chips = Kit.box(stack, { name = "Chips", size = UDim2.fromOffset(0, 26), order = 3 })
	chips.AutomaticSize = Enum.AutomaticSize.X
	C.list(chips, Enum.FillDirection.Horizontal, 8)
	local shoal, shoalText = Kit.tag(chips, "Shoal", Kit.Color.variant, 0)
	local shoalBorder = shoal:FindFirstChildOfClass("UIStroke")
	local song, songText = Kit.tag(chips, "Luma", Color3.fromRGB(130, 190, 220), 1)
	local dust, dustText = Kit.tag(chips, "Dust", Color3.fromRGB(255, 190, 120), 2)

	-- Key ----------------------------------------------------------------------------------------
	local context = Instance.new("InputContext")
	context.Name = "StarPalsSpace"
	context.Priority = 1910 -- just above the flight, only while there is something to do
	context.Sink = true
	context.Enabled = false
	local input = Instance.new("InputAction")
	input.Name = "Act"
	input.Type = Enum.InputActionType.Bool
	for name, key in KEYS :: { [string]: Enum.KeyCode } do
		local binding = Instance.new("InputBinding")
		binding.Name = name
		binding.KeyCode = key
		binding.Parent = input
	end
	input.Pressed:Connect(function()
		if UserInputService:GetFocusedTextBox() == nil then
			run()
		end
	end)
	input.Parent = context
	context.Parent = ReplicatedStorage:FindFirstChild("Inputs") or ReplicatedStorage

	-- Drawing --------------------------------------------------------------------------------------
	local result: SpaceController.RaceResult? = nil
	local resultUntil = 0
	local shownAction = ""

	local function drawRace()
		local race = SpaceController.getRace()
		if race then
			local seconds = os.clock() - race.startedAt
			local name, limit = nextMedal(race, seconds)
			rings.Text = Strings.get("space.race.ring", { ring = race.passed, rings = race.rings })
			time.Text = SpaceRules.clock(seconds)
			medal.Text = if name then Strings.get("space.race.limit", { medal = Strings.get("space.medal." .. name), time = SpaceRules.clock(limit) }) else ""
			medal.Visible = name ~= nil
			medal.TextColor3 = if name then MEDAL_COLORS[name] else Kit.Color.textMid
			border.Color = Kit.Color.ink
		elseif result and os.clock() < resultUntil then
			local name = MEDALS[result.medal]
			rings.Text = if name then Strings.get("space.race.medal", { medal = Strings.get("space.medal." .. name) }) else result.name
			time.Text = SpaceRules.clock(result.seconds)
			medal.Text = if result.amount > 0
				then "+" .. Kit.price(result.amount)
				else Strings.get("space.race.best", { time = SpaceRules.clock(result.best) })
			medal.Visible = result.amount > 0 or result.best > 0
			medal.TextColor3 = Kit.Color.textHi
			border.Color = if name then MEDAL_COLORS[name] else Kit.Color.ink
		else
			result = nil
			panel.Visible = false
			return
		end
		panel.Visible = true
	end

	local function drawAction()
		local action = SpaceController.getAction()
		local key = if action then `{action.kind}:{action.id}` else ""
		local kind = InputController.kind()
		local offered = action ~= nil and not panel.Visible
		button.root.Visible = offered and kind == "touch"
		hint.Visible = offered and kind ~= "touch"
		context.Enabled = offered
		if action and key ~= shownAction then
			local text = Strings.get("space.action." .. action.kind)
			button.setText(text)
			hintText.Text = text
			Kit.bump(hintMotion, 1.12)
		end
		shownAction = key
		if hint.Visible then
			cap.set(if kind == "gamepad" then KEYS.gamepad else KEYS.keyboard)
		end
	end

	local function drawChips()
		local songs = SpaceController.getSong()
		local gathered, limit = SpaceController.getDust()
		local here = SpaceController.getShoal()
		shoal.Visible = here ~= nil
		if here then
			local alien = Aliens.byId[here.alien]
			shoalText.Text = Strings.get("space.shoal.here", {
				name = if State.isKnown(alien.id) then alien.name else Strings.get("book.unknown"),
				luck = Format.luck(SpaceZones.shoals.luck),
			})
			if shoalBorder then
				shoalBorder.Color = SpaceZones.byId[here.zone].color
			end
		end
		song.Visible = songs > 0
		dust.Visible = gathered ~= nil
		chips.Visible = shoal.Visible or song.Visible or dust.Visible
		if songs > 0 then
			songText.Text = Strings.get("space.whale.left", { count = songs })
		end
		if gathered then
			dustText.Text = Strings.get("space.comet.count", { count = gathered, max = limit })
		end
	end

	local loop = 0
	local function refresh()
		local wanted = State.isInSpace()
			and FlightController.canSteer()
			and not Menus.isAnyOpen()
			and not CatchView.isCatching(CatchView.get().stage)
		if wanted == gui.Enabled then
			return
		end
		gui.Enabled = wanted
		context.Enabled = false
		loop += 1
		local mine = loop
		if wanted then
			task.spawn(function()
				while mine == loop do
					drawRace()
					drawAction()
					drawChips()
					task.wait(TICK)
				end
			end)
		end
	end
	SpaceController.marksChanged:Connect(refresh)
	FlightController.stateChanged:Connect(refresh)
	Menus.changed:Connect(refresh)
	CatchView.changed:Connect(refresh)
	SpaceController.raceChanged:Connect(function(race: SpaceController.Race?)
		if race then
			result = nil
			Kit.bump(panelMotion, 1.08)
		end
	end)
	SpaceController.raceFinished:Connect(function(info: SpaceController.RaceResult)
		result = info
		resultUntil = os.clock() + RESULT_TIME
		Kit.bump(panelMotion, 1.2)
	end)
end

return SpaceHud
