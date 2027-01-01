--!strict
-- Everything on the screen while flying: speed and height, boost, zone banner, signs for gates and pads, buttons.
-- Touch: one thumb steers anywhere in the lower corner (touching = flying, lifting = braking), the other thumb has
-- Boost, Brake and one main button that is Catch, Land or Auto-Land. Keys go straight to FlightController.
-- Left-handed: everything mirrored. On foot the whole part is off and costs nothing.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Flight = require(Shared.Config.Flight)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)

local State = require(script.Parent.Parent.State)
local FlightController = require(script.Parent.Parent.Controllers.FlightController)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local SpotController = require(script.Parent.Parent.Controllers.SpotController)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local SignRoom = require(script.Parent.SignRoom)

local PILL = UDim.new(0.5, 0)
local MIDDLE = Vector2.new(0.5, 0.5)

-- Units from the lower corner of the button thumb, to the middle of each button.
local BOOST = { size = 92, x = 62, y = 62 }
local BRAKE = { size = 72, x = 58, y = 160 }
local MAIN = { size = 100, x = 165, y = 70 } -- the same place as the catch button that takes over
local SECOND = { size = 72, x = 160, y = 172 }
local STEER_RADIUS = 58 -- units from the first touch to full steering
local STEER_WIDTH = 0.45 -- share of the screen that belongs to the steering thumb
local STEER_HEIGHT = 0.65
local KNOB = 46

local SIGNS = 6 -- signs at the same time
local SIGN_EDGE = 54 -- pixels from the border of the screen
local SIGN_SIDE = 150 -- times the scale; at the sides: the menu buttons stand there
local SIGN_SIDE_TOUCH = 245 -- also clear of the four big buttons of the thumb
local SIGN_APART = Vector2.new(104, 34) -- between two signs at the border
local PAD_NEAR = 500 -- studs; from space the pads of the station only count close by
local TEXT_STEP = 0.1 -- seconds between two updates of the numbers
local BANNER_TIME = 2.6
local GATE_COLOR = Color3.fromRGB(150, 220, 255)
local PAD_COLOR = Color3.fromRGB(150, 240, 180)
local AIM_COLOR = Color3.fromRGB(236, 226, 206)
local NUMBERS = Vector2.new(190, 128) -- units round the numbers in the middle below: half width, height
local FILL = Color3.fromRGB(255, 190, 120)

type Sign = { root: Frame, dot: Frame, name: TextLabel, distance: TextLabel, stroke: UIStroke? }
type HoldButton = { root: GuiObject, release: () -> () }

local FlightHud = {}

local started = false
local banner: Frame? = nil
local bannerTitle: TextLabel? = nil
local bannerLine: TextLabel? = nil
local bannerScale: UIScale? = nil
local bannerRun = 0

-- A short sign in the upper middle. Other modules may use it as well (tides, sites). subtitle may be nil.
function FlightHud.showBanner(title: string, subtitle: string?, color: Color3?)
	local root, big, small, motion = banner, bannerTitle, bannerLine, bannerScale
	if root == nil or big == nil or small == nil or motion == nil then
		return
	end
	bannerRun += 1
	local run = bannerRun
	big.Text = title
	big.TextColor3 = color or Kit.Color.textHi
	small.Text = subtitle or ""
	small.Visible = subtitle ~= nil and subtitle ~= ""
	root.Visible = true
	Kit.bump(motion, 0.85)
	task.delay(BANNER_TIME, function()
		if run == bannerRun then
			root.Visible = false
		end
	end)
end

-- Building ------------------------------------------------------------------------

-- A round button that knows "down" and "up". The same finger ends it wherever it is lifted.
local function holdButton(parent: Instance, name: string, text: string, size: number, onDown: (boolean) -> ()): HoldButton
	local button = Kit.button({
		name = name,
		text = text,
		role = "neutral",
		textStyle = "small",
		depth = 6,
		size = UDim2.fromOffset(size, size),
		anchor = MIDDLE,
		parent = parent,
	})
	Kit.fit(button.root)
	local finger: InputObject? = nil
	local function release()
		if finger then
			finger = nil
			onDown(false)
		end
	end
	button.hit.Selectable = false
	button.hit.InputBegan:Connect(function(input: InputObject)
		local kind = input.UserInputType
		if finger == nil and (kind == Enum.UserInputType.Touch or kind == Enum.UserInputType.MouseButton1) then
			finger = input
			onDown(true)
		end
	end)
	UserInputService.InputEnded:Connect(function(input: InputObject)
		if input == finger then
			release()
		end
	end)
	return { root = button.root, release = release }
end

local function newSign(parent: Instance): Sign
	local root = Kit.box(parent, { name = "Sign", size = UDim2.fromOffset(0, 40), anchor = MIDDLE })
	root.AutomaticSize = Enum.AutomaticSize.X
	root.Visible = false
	Kit.fit(root)
	Kit.C.list(root, Enum.FillDirection.Vertical, 1)
	local dot = Kit.box(root, {
		name = "Dot",
		size = UDim2.fromOffset(14, 14),
		order = 1,
		color = GATE_COLOR,
		radius = PILL,
		stroke = 3,
		strokeColor = Kit.Color.ink,
	})
	local name = Kit.text(root, { name = "Name", size = Kit.TextSize.small, order = 2 })
	local distance = Kit.text(root, { name = "Distance", size = Kit.TextSize.small, order = 3, color = Kit.Color.textMid })
	return { root = root, dot = dot, name = name, distance = distance, stroke = dot:FindFirstChildOfClass("UIStroke") }
end

function FlightHud.start()
	if started then
		return
	end
	started = true

	local padGui = Kit.screen("FlightSteer", Kit.Order.hud - 1) -- under every other button
	local gui = Kit.screen("Flight", Kit.Order.hud)
	local signGui = Kit.screen("FlightSigns", Kit.Order.marker, Enum.ScreenInsets.None) -- same pixels as the camera
	padGui.Enabled, gui.Enabled, signGui.Enabled = false, false, false

	-- Numbers: bottom centre, small and quiet.
	local panel = Kit.box(gui, {
		name = "Numbers",
		size = UDim2.fromOffset(282, 58),
		anchor = Vector2.new(0.5, 1),
		color = Kit.Color.dusk,
		radius = UDim.new(0, 18),
	})
	Kit.glass(panel, 0.25)
	Kit.fit(panel)
	local speedText = Kit.text(panel, {
		name = "Speed",
		size = Kit.TextSize.number,
		box = UDim2.new(0.42, -14, 0, 30),
		position = UDim2.fromOffset(14, 6),
		align = Enum.TextXAlignment.Left,
	})
	local heightText = Kit.text(panel, {
		name = "Height",
		size = Kit.TextSize.body,
		box = UDim2.new(0.58, -14, 0, 30),
		position = UDim2.new(0.42, 0, 0, 6),
		align = Enum.TextXAlignment.Right,
		color = Kit.Color.textMid,
	})
	local bar = Kit.box(panel, {
		name = "BoostBar",
		size = UDim2.new(1, -28, 0, 10),
		position = UDim2.fromOffset(14, 40),
		color = Kit.Color.sunken,
		radius = PILL,
	})
	local fill = Kit.box(bar, { name = "Fill", size = UDim2.fromScale(1, 1), color = FILL, radius = PILL })

	-- Banner: below the top row, so Pip's stack stays free.
	local sign = Kit.box(gui, { name = "Banner", size = UDim2.fromOffset(360, 74), anchor = Vector2.new(0.5, 0.5) })
	sign.Visible = false
	Kit.fit(sign)
	local inner = Kit.box(sign, { name = "Inner", size = UDim2.fromScale(1, 1), position = UDim2.fromScale(0.5, 0.5), anchor = MIDDLE })
	Kit.C.list(inner, Enum.FillDirection.Vertical, 2)
	bannerScale = Kit.motionScale(inner)
	bannerTitle = Kit.text(inner, { name = "Title", size = Kit.TextSize.hint, order = 1 })
	bannerLine = Kit.text(inner, { name = "Line", size = Kit.TextSize.body, order = 2 })
	banner = sign

	-- Steering pad: the ring appears where the thumb lands.
	local zone = Kit.box(padGui, { name = "SteerZone" })
	zone.Active = true
	local ring = Kit.box(padGui, {
		name = "Ring",
		size = UDim2.fromOffset(STEER_RADIUS * 2, STEER_RADIUS * 2),
		anchor = MIDDLE,
		color = Kit.Color.dusk,
		radius = PILL,
		stroke = 3,
		strokeColor = Kit.Color.textHi,
	})
	ring.BackgroundTransparency = 0.6
	ring.Active = false
	Kit.fit(ring)
	local knob = Kit.box(ring, {
		name = "Knob",
		size = UDim2.fromOffset(KNOB, KNOB),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = MIDDLE,
		color = Kit.Color.textHi,
		radius = PILL,
	})
	local thumb: InputObject? = nil
	local home = Vector2.zero -- where the ring rests, pixels in the safe area
	local first = Vector2.zero

	local function restRing()
		ring.Position = UDim2.fromOffset(home.X, home.Y)
		ring.BackgroundTransparency = 0.75
		knob.Position = UDim2.fromScale(0.5, 0.5)
	end
	local function steer(input: InputObject)
		local reach = STEER_RADIUS * Kit.getScale()
		local offset = (Vector2.new(input.Position.X, input.Position.Y) - first) / reach
		if offset.Magnitude > 1 then
			offset = offset.Unit
		end
		knob.Position = UDim2.fromScale(0.5 + offset.X / 2, 0.5 + offset.Y / 2)
		FlightController.setTouchSteer(Vector2.new(offset.X, -offset.Y)) -- up on the glass = nose up
	end
	local function liftThumb()
		if thumb then
			thumb = nil
			FlightController.setTouchSteer(nil)
			restRing()
		end
	end
	zone.InputBegan:Connect(function(input: InputObject)
		if thumb == nil and input.UserInputType == Enum.UserInputType.Touch then
			thumb = input
			first = Vector2.new(input.Position.X, input.Position.Y)
			local place = first - padGui.AbsolutePosition
			ring.Position = UDim2.fromOffset(place.X, place.Y)
			ring.BackgroundTransparency = 0.5
			steer(input)
		end
	end)
	UserInputService.InputChanged:Connect(function(input: InputObject)
		if input == thumb then
			steer(input)
		end
	end)
	UserInputService.InputEnded:Connect(function(input: InputObject)
		if input == thumb then
			liftThumb()
		end
	end)

	-- Buttons.
	local boost = holdButton(gui, "Boost", Strings.get("flight.boost"), BOOST.size, function(down: boolean)
		FlightController.setHeld("boost", down)
	end)
	local brake = holdButton(gui, "Brake", Strings.get("flight.brake"), BRAKE.size, function(down: boolean)
		FlightController.setHeld("brake", down)
	end)
	local main = Kit.button({
		name = "Main",
		text = Strings.get("flight.catch"),
		role = "go",
		textStyle = "small",
		depth = 7,
		size = UDim2.fromOffset(MAIN.size, MAIN.size),
		anchor = MIDDLE,
		parent = gui,
		onActivated = function()
			FlightController.press(FlightController.getMainButton())
		end,
	})
	main.hit.Selectable = false
	Kit.fit(main.root)
	local second = Kit.button({
		name = "Second",
		text = Strings.get("flight.home"),
		role = "neutral",
		textStyle = "small",
		depth = 6,
		size = UDim2.fromOffset(SECOND.size, SECOND.size),
		anchor = MIDDLE,
		parent = gui,
		onActivated = function()
			FlightController.press(FlightController.getSecondButton())
		end,
	})
	second.hit.Selectable = false
	Kit.fit(second.root)

	-- Keyboard and gamepad: two lines of hints instead of buttons.
	local hints = Kit.box(gui, { name = "Hints", size = UDim2.fromOffset(0, 78), anchor = Vector2.new(1, 1) })
	hints.AutomaticSize = Enum.AutomaticSize.X
	Kit.fit(hints)
	Kit.C.list(hints, Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Right)
	local function hintRow(order: number)
		local row = Kit.box(hints, { name = "Row" .. order, size = UDim2.fromOffset(0, 34), order = order })
		row.AutomaticSize = Enum.AutomaticSize.X
		Kit.C.list(row, Enum.FillDirection.Horizontal, 8)
		local label = Kit.text(row, { name = "Label", size = Kit.TextSize.body, order = 1 })
		return { label = label, cap = Kit.keyCap(row, 32, 2) }
	end
	local mainHint, secondHint = hintRow(1), hintRow(2)

	-- Place -----------------------------------------------------------------------------
	local function place()
		local area = Kit.getArea()
		local scale = Kit.getScale()
		local leftHanded = State.getSetting("leftHanded")
		local function put(root: GuiObject, spot: { size: number, x: number, y: number })
			local x = spot.x * scale
			root.Position = UDim2.fromOffset(if leftHanded then x else area.X - x, area.Y - spot.y * scale)
		end
		put(boost.root, BOOST)
		put(brake.root, BRAKE)
		put(main.root, MAIN)
		put(second.root, SECOND)
		zone.Size = UDim2.fromScale(STEER_WIDTH, STEER_HEIGHT)
		zone.Position = UDim2.fromScale(if leftHanded then 1 - STEER_WIDTH else 0, 1 - STEER_HEIGHT)
		local inset = (STEER_RADIUS + 34) * scale
		home = Vector2.new(if leftHanded then area.X - inset else inset, area.Y - inset)
		if thumb == nil then
			restRing()
		end
		panel.Position = UDim2.new(0.5, 0, 1, -Kit.hudMargin())
		sign.Position = UDim2.fromScale(0.5, 0.3)
		hints.Position = UDim2.new(1, -Kit.hudMargin(), 1, -Kit.hudMargin())
	end
	Kit.onLayout(place)
	State.changed:Connect(function(key: string)
		if key == "settings" or key == "profile" then
			place()
		end
	end)

	-- Mouse: a ring round the pointer and a small one in the middle, joined by a line: how far and where the ship turns.
	local aimRoot = Kit.box(signGui, { name = "Aim" })
	local function circle(name: string, size: number, thick: number): (Frame, UIStroke)
		local root = Kit.box(aimRoot, { name = name, size = UDim2.fromOffset(size, size), anchor = MIDDLE, radius = PILL })
		local stroke = Instance.new("UIStroke")
		stroke.Thickness, stroke.Color, stroke.Parent = thick, AIM_COLOR, root
		return root, stroke
	end
	local middle, middleStroke = circle("Middle", 14, 1.5)
	local pointer, pointerStroke = circle("Pointer", 38, 2.5)
	local aimLine = Kit.box(aimRoot, { name = "Line", size = UDim2.fromOffset(0, 2), anchor = MIDDLE, color = AIM_COLOR })

	local function drawAim(mayAct: boolean)
		local steer = if mayAct and InputController.kind() == "keyboard" then FlightController.getCursor() else nil
		aimRoot.Visible = steer ~= nil
		local camera = Workspace.CurrentCamera
		if steer == nil or camera == nil then
			return
		end
		local view = camera.ViewportSize
		local reach = view.Y / 2 * Flight.handling.cursorReach
		local turn = if steer.Magnitude > 1 then steer.Unit else steer -- farther out it does not turn faster
		local offset = Vector2.new(turn.X, -turn.Y) * reach
		local active = FlightController.isSteeringByCursor()
		local fade = if active then 0.1 else 0.6
		middle.Position, pointer.Position = UDim2.fromScale(0.5, 0.5), UDim2.new(0.5, offset.X, 0.5, offset.Y)
		middleStroke.Transparency, pointerStroke.Transparency = math.max(fade, 0.35), fade
		local length = math.max(0, offset.Magnitude - 7 - 19)
		aimLine.Visible = length > 2
		if length > 2 then
			local way = offset.Unit
			local centre = way * (7 + length / 2)
			aimLine.Position = UDim2.new(0.5, centre.X, 0.5, centre.Y)
			aimLine.Size = UDim2.fromOffset(length, 2)
			aimLine.Rotation = math.deg(math.atan2(way.Y, way.X))
			aimLine.BackgroundTransparency = if active then 0.45 else 0.8
		end
	end

	-- Signs --------------------------------------------------------------------------------
	local signs: { Sign } = {}
	for index = 1, SIGNS do
		signs[index] = newSign(signGui)
	end

	local atBorder: { Vector2 } = {} -- places taken in this frame
	local function drawSign(item: Sign, index: number, mark: FlightController.Mark, from: Vector3, isTarget: boolean)
		local camera = Workspace.CurrentCamera
		if camera == nil then
			item.root.Visible = false
			return
		end
		local view = camera.ViewportSize
		local side = (if InputController.kind() == "touch" then SIGN_SIDE_TOUCH else SIGN_SIDE) * Kit.getScale()
		local at = camera:WorldToViewportPoint(mark.position)
		local x, y = at.X, at.Y
		local isOut = at.Z <= 0 or x < side or y < SIGN_EDGE or x > view.X - side or y > view.Y - SIGN_EDGE
		if isOut then
			-- To the border, in the direction in which the player has to turn.
			local way = camera.CFrame:PointToObjectSpace(mark.position)
			local flat = Vector2.new(way.X, -way.Y)
			flat = if flat.Magnitude < 1e-3 then Vector2.new(0, 1) else flat.Unit
			local half = view / 2 - Vector2.new(side, SIGN_EDGE)
			local stretch = math.min(half.X / math.max(1e-3, math.abs(flat.X)), half.Y / math.max(1e-3, math.abs(flat.Y)))
			x, y = view.X / 2 + flat.X * stretch, view.Y / 2 + flat.Y * stretch
			-- the sign that came first keeps its place, the next one moves towards the middle
			for _, other in atBorder do
				if math.abs(other.X - x) < SIGN_APART.X and math.abs(other.Y - y) < SIGN_APART.Y then
					if math.abs(math.abs(x - view.X / 2) - half.X) < 1 then
						y = other.Y + (if other.Y > view.Y / 2 then -SIGN_APART.Y else SIGN_APART.Y)
					else
						x = other.X + (if other.X > view.X / 2 then -SIGN_APART.X else SIGN_APART.X)
					end
				end
			end
			table.insert(atBorder, Vector2.new(x, y))
		end
		local numbers = Kit.getScale()
		if math.abs(x - view.X / 2) < NUMBERS.X * numbers then -- never over speed and height
			y = math.min(y, view.Y - NUMBERS.Y * numbers)
		end
		item.root.Position = UDim2.fromOffset(x, y)
		item.root.Visible = true
		local color = if mark.locked or mark.taken
			then Kit.Color.calm
			elseif isTarget then Kit.Color.gold
			elseif mark.kind == "pad" then PAD_COLOR
			else GATE_COLOR
		item.dot.BackgroundColor3 = color
		local hasRoom = SignRoom.take(`flight{index}`, x, y, index, Kit.getScale())
		item.name.Visible = hasRoom and (not isOut or mark.kind == "gate")
		item.distance.Visible = hasRoom
		local site = Sites.byId[mark.siteId]
		local label = if mark.kind == "gate" and site then site.name else Strings.get("flight.pad")
		if mark.locked then
			label = Kit.iconGlyph("lock") .. " " .. label
		end
		if item.name.Text ~= label then
			item.name.Text = label
		end
		local distance = math.floor((mark.position - from).Magnitude / 10 + 0.5) * 10
		local far = Strings.get("flight.distance", { distance = distance })
		if item.distance.Text ~= far then
			item.distance.Text = far
		end
	end

	local function rank(mark: FlightController.Mark, from: Vector3): number
		return (mark.position - from).Magnitude
			+ (if mark.kind == "pad" and FlightController.getSite() == nil then 400 else 0)
			+ (if mark.taken then 300 else 0)
	end

	local function drawSigns(hull: BasePart)
		local from = hull.Position
		local target = FlightController.getLandingPad()
		local list: { FlightController.Mark } = {}
		if target then
			list = { target } -- landing: only the pad that counts
		else
			local pads = 0
			local sorted = table.clone(FlightController.getMarks())
			table.sort(sorted, function(a: FlightController.Mark, b: FlightController.Mark): boolean
				return rank(a, from) < rank(b, from)
			end)
			for _, mark in sorted do
				local isFar = mark.kind == "pad" and State.isInSpace() and (mark.position - from).Magnitude > PAD_NEAR
				if mark.kind == "pad" and not isFar then
					pads += 1
				end
				if mark.kind == "gate" or (pads <= 2 and not isFar) then
					table.insert(list, mark)
				end
			end
		end
		table.clear(atBorder)
		for index, item in signs do
			local mark = list[index]
			if mark then
				drawSign(item, index, mark, from, mark == target)
			else
				item.root.Visible = false
				SignRoom.leave(`flight{index}`)
			end
		end
	end

	-- Every frame while flying ----------------------------------------------------------------
	local frame: RBXScriptConnection? = nil
	local sinceText = 0
	local lastMain, lastSecond = "", ""

	local function labels(isTouch: boolean, mayAct: boolean)
		local mainId: string, secondId: string = FlightController.getMainButton(), FlightController.getSecondButton()
		if mainId ~= lastMain then
			lastMain = mainId
			main.setText(Strings.get("flight." .. mainId))
			mainHint.label.Text = Strings.get("flight." .. mainId)
		end
		if secondId ~= lastSecond then
			lastSecond = secondId
			second.setText(Strings.get("flight." .. secondId))
			secondHint.label.Text = Strings.get("flight." .. secondId)
		end
		-- At a spot the real catch button stands exactly here.
		main.root.Visible = isTouch and mayAct and SpotController.getCurrent() == nil
		second.root.Visible = isTouch and mayAct
		hints.Visible = not isTouch and mayAct
		local gamepad = InputController.kind() == "gamepad"
		mainHint.cap.set(if gamepad then Enum.KeyCode.ButtonX else Enum.KeyCode.F)
		secondHint.cap.set(if gamepad then Enum.KeyCode.ButtonL1 else Enum.KeyCode.H)
	end

	local function onFrame(deltaTime: number)
		local hull = FlightController.getHull()
		if hull == nil then
			return
		end
		local state = FlightController.getState()
		local isTouch = InputController.kind() == "touch"
		local mayAct = FlightController.canSteer() or state == "Ascent"
		local isLanding = state == "Landing"
		local menu = Menus.isAnyOpen()
		gui.Enabled = not menu
		signGui.Enabled = not menu and (mayAct or isLanding)
		padGui.Enabled = not menu and isTouch and mayAct
		if not padGui.Enabled then
			liftThumb()
		end
		boost.root.Visible = isTouch and (mayAct or isLanding)
		brake.root.Visible = isTouch and mayAct
		if not boost.root.Visible or menu then
			boost.release()
		end
		if not brake.root.Visible or menu then
			brake.release()
		end
		panel.Visible = mayAct or isLanding
		if signGui.Enabled then
			drawSigns(hull)
			drawAim(mayAct)
		end
		sinceText += deltaTime
		if sinceText < TEXT_STEP then
			return
		end
		sinceText = 0
		labels(isTouch, mayAct)
		speedText.Text = Strings.get("flight.speed", { speed = math.floor(FlightController.getSpeed() + 0.5) })
		if FlightController.getSite() then
			heightText.Text = Strings.get("flight.height", { height = math.floor(FlightController.getAltitude() + 0.5) })
		else
			local id = FlightController.getZone()
			local spot = if id then Sites.spots.byId[id] else nil
			heightText.Text = if spot and not spot.hidden then spot.name else ""
		end
		local energy = FlightController.getEnergy()
		fill.Size = UDim2.fromScale(math.max(0.04, energy), 1)
		fill.BackgroundColor3 = if FlightController.isBoosting() or energy >= Flight.handling.boostRestart
			then FILL
			else Kit.Color.calm
	end

	local function stop()
		if frame then
			frame:Disconnect()
			frame = nil
		end
		liftThumb()
		boost.release()
		brake.release()
		gui.Enabled, padGui.Enabled, signGui.Enabled = false, false, false
		for index in signs do
			SignRoom.leave(`flight{index}`)
		end
		sign.Visible = false
	end

	FlightController.stateChanged:Connect(function(state: FlightController.FlightState)
		if state == "OnFoot" then
			stop()
		elseif FlightController.isActive() and frame == nil then
			sinceText = TEXT_STEP
			frame = RunService.PreRender:Connect(onFrame)
		end
	end)
	FlightController.siteReached:Connect(function(siteId: string)
		local site = Sites.byId[siteId]
		if site then
			FlightHud.showBanner(site.name, nil)
		end
	end)
	FlightController.landed:Connect(function(siteId: string, isFirst: boolean)
		local site = Sites.byId[siteId]
		if isFirst and site then
			gui.Enabled = true -- the banner may come after the last frame of the flight
			FlightHud.showBanner(Strings.get("flight.first"), site.name)
		end
	end)
end

return FlightHud
