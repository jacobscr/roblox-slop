--!strict
-- The one place for player input. Uses the Input Action System (InputContext, InputAction, InputBinding).
--
--   primary  : left mouse button, Space, gamepad R2, touch button (UI calls pressPrimary)
--              Nobody wants to throw a treat by accident (Jacob, 2027-01-02): Space only joins in once a catch runs, and
--              mouse and R2 have to be held for a moment before a throw, see throwWay and CatchController.
--   cancel   : Q, gamepad B, touch button (UI calls pressCancel)
--   interact : E, gamepad X (never sunk, ProximityPrompts keep working)
--
-- Outside a catch nothing is swallowed: the catch context only listens while the player stands at a spot,
-- and it only sinks its keys while a catch runs. Space then no longer jumps, provided that
-- Workspace.PlayerScriptsUseInputActionSystem is Enabled (Studio setting, scripts cannot set it).

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)

export type Kind = "touch" | "keyboard" | "gamepad"
export type ActionName = "primary" | "cancel" | "interact"
type Source = "mouse" | "keys" | "space" | "ui"

local CATCH_PRIORITY = 2000 -- above the default player scripts, value from the Roblox docs

local localPlayer = Players.LocalPlayer :: Player

local InputController = {}

InputController.primaryDown = Signal.new() :: Signal.Signal<>
InputController.primaryUp = Signal.new() :: Signal.Signal<>
InputController.cancel = Signal.new() :: Signal.Signal<>
InputController.interact = Signal.new() :: Signal.Signal<>
InputController.dropped = Signal.new() :: Signal.Signal<> -- just before primaryUp, when a menu or another window ends the press
InputController.kindChanged = Signal.new() :: Signal.Signal<Kind>

local started = false
local catchContext: InputContext? = nil
local worldContext: InputContext? = nil

local armed = false -- the player stands at a catch spot
local catchActive = false
local holdPhase = false -- "hold" matters now, so tap-to-toggle applies
local tapToggle = false
local openMenus: { [string]: boolean } = {}

local pressed: { [Source]: boolean } = { mouse = false, keys = false, space = false, ui = false }
local logicalDown = false

local function isBlocked(): boolean
	return next(openMenus) ~= nil
end

local function physicalDown(): boolean
	return pressed.mouse or pressed.keys or pressed.space or pressed.ui
end

local function refreshContexts()
	local open = not isBlocked()
	local context = catchContext
	if context then
		-- Sinking while a key is still down would hide its release from the default scripts
		-- (endless jumping after "Space to lure"), so wait until nothing is held.
		if not catchActive then
			context.Sink = false
		elseif not (pressed.mouse or pressed.keys or pressed.space or UserInputService:IsKeyDown(Enum.KeyCode.Space)) then
			context.Sink = true
		end
		context.Enabled = open and (armed or catchActive)
	end
	local world = worldContext
	if world then
		world.Enabled = open
	end
end

local function setLogical(down: boolean)
	if logicalDown == down then
		return
	end
	logicalDown = down
	if down then
		InputController.primaryDown:Fire()
	else
		InputController.primaryUp:Fire()
	end
end

local function setSource(source: Source, down: boolean)
	if pressed[source] == down then
		return
	end
	if down and isBlocked() then
		return
	end
	local before = physicalDown()
	pressed[source] = down
	local after = physicalDown()
	if after ~= before then
		if holdPhase and tapToggle then
			if after then
				setLogical(not logicalDown)
			end
		else
			setLogical(after)
		end
	end
	refreshContexts()
end

local function releaseAll()
	if logicalDown then
		InputController.dropped:Fire()
	end
	pressed.mouse = false
	pressed.keys = false
	pressed.space = false
	pressed.ui = false
	setLogical(false)
	refreshContexts()
end

-- Clicks on UI must not lure. The docs do not say whether MouseLeftButton bindings respect GUI sinking.
local function isPointerOverGui(): boolean
	local playerGui = localPlayer:FindFirstChildOfClass("PlayerGui")
	if playerGui == nil then
		return false
	end
	local position = UserInputService:GetMouseLocation()
	local inset = GuiService:GetGuiInset()
	for _, object in playerGui:GetGuiObjectsAtPosition(position.X - inset.X, position.Y - inset.Y) do
		if object:IsA("GuiObject") and object.InputSink ~= Enum.InputSink.None then
			return true
		end
	end
	return false
end

local function newAction(context: InputContext, name: string, keys: { Enum.KeyCode }): InputAction
	local action = Instance.new("InputAction")
	action.Name = name
	action.Type = Enum.InputActionType.Bool
	for _, key in keys do
		local binding = Instance.new("InputBinding")
		binding.Name = key.Name
		binding.KeyCode = key
		binding.Parent = action
	end
	action.Parent = context
	return action
end

local function kindOf(preferred: Enum.PreferredInput): Kind
	if preferred == Enum.PreferredInput.Touch then
		return "touch"
	elseif preferred == Enum.PreferredInput.KeyboardAndMouse then
		return "keyboard"
	end
	return "gamepad" -- Gamepad and MicroGamepad
end

function InputController.start()
	if started then
		return
	end
	started = true

	local catch = Instance.new("InputContext")
	catch.Name = "StarPalsCatch"
	catch.Priority = CATCH_PRIORITY
	catch.Sink = false
	catch.Enabled = false
	local world = Instance.new("InputContext")
	world.Name = "StarPalsWorld"
	world.Sink = false

	local mouse = newAction(catch, "PrimaryMouse", { Enum.KeyCode.MouseLeftButton })
	mouse.Pressed:Connect(function()
		if not isPointerOverGui() then
			setSource("mouse", true)
		end
	end)
	mouse.Released:Connect(function()
		setSource("mouse", false)
	end)

	for name, key in { PrimaryKeys = Enum.KeyCode.ButtonR2, PrimarySpace = Enum.KeyCode.Space } :: { [string]: Enum.KeyCode } do
		local keys = newAction(catch, name, { key })
		local source: Source = if key == Enum.KeyCode.Space then "space" else "keys"
		keys.Pressed:Connect(function()
			if UserInputService:GetFocusedTextBox() == nil and (source ~= "space" or catchActive) then
				setSource(source, true)
			end
		end)
		keys.Released:Connect(function()
			setSource(source, false)
			refreshContexts() -- a jump that was held while the treat flew is over
		end)
	end

	local cancel = newAction(catch, "Cancel", { Enum.KeyCode.Q, Enum.KeyCode.ButtonB })
	cancel.Pressed:Connect(function()
		if UserInputService:GetFocusedTextBox() == nil then
			InputController.pressCancel()
		end
	end)

	local interact = newAction(world, "Interact", { Enum.KeyCode.E, Enum.KeyCode.ButtonX })
	interact.Pressed:Connect(function()
		if UserInputService:GetFocusedTextBox() == nil then
			InputController.pressInteract()
		end
	end)

	local folder = ReplicatedStorage:FindFirstChild("Inputs")
	if folder == nil then
		local created = Instance.new("Folder")
		created.Name = "Inputs"
		created.Parent = ReplicatedStorage
		folder = created
	end
	catch.Parent = folder
	world.Parent = folder
	catchContext = catch
	worldContext = world

	UserInputService.WindowFocusReleased:Connect(releaseAll)
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(function()
		InputController.kindChanged:Fire(InputController.kind())
	end)
	refreshContexts()
end

-- Which prompts and buttons to show right now. Listen to kindChanged as well.
function InputController.kind(): Kind
	return kindOf(UserInputService.PreferredInput)
end

-- Key to show next to an action, nil on touch. Use UserInputService:GetImageForKeyCode on it.
function InputController.hintKey(action: ActionName): Enum.KeyCode?
	local kind = InputController.kind()
	if kind == "touch" then
		return nil
	end
	local gamepad = kind == "gamepad"
	if action == "primary" then
		return if gamepad then Enum.KeyCode.ButtonR2 else Enum.KeyCode.MouseLeftButton
	elseif action == "cancel" then
		return if gamepad then Enum.KeyCode.ButtonB else Enum.KeyCode.Q
	end
	return if gamepad then Enum.KeyCode.ButtonX else Enum.KeyCode.E
end

-- The state after tap-to-toggle: true means "beam on".
function InputController.isPrimaryDown(): boolean
	return logicalDown
end

-- What the press that is down now may do with a treat. The on-screen button says "Lure", so it throws at once.
-- Mouse and R2 are pressed for many reasons: they draw back first. Space never throws.
function InputController.throwWay(): "now" | "draw" | "never"
	return if pressed.ui then "now" elseif pressed.mouse or pressed.keys then "draw" else "never"
end

-- For the big on-screen button: true on InputBegan, false on InputEnded (also when the finger slides off).
function InputController.pressPrimary(down: boolean)
	setSource("ui", down)
end

function InputController.pressCancel()
	if not isBlocked() then
		InputController.cancel:Fire()
	end
end

function InputController.pressInteract()
	if not isBlocked() then
		InputController.interact:Fire()
	end
end

-- Menus call this while they are open, each with its own id. Input for the world pauses meanwhile.
function InputController.isMenuOpen(): boolean
	return next(openMenus) ~= nil
end

function InputController.setMenuOpen(id: string, open: boolean)
	if open then
		openMenus[id] = true
		releaseAll()
	else
		openMenus[id] = nil
		refreshContexts()
	end
end

function InputController.setTapToggle(enabled: boolean)
	if tapToggle == enabled then
		return
	end
	tapToggle = enabled
	setLogical(physicalDown() and not (enabled and holdPhase))
end

function InputController.isTapToggle(): boolean
	return tapToggle
end

-- The next three are for CatchController only.

function InputController.setArmed(value: boolean)
	armed = value
	refreshContexts()
end

function InputController.setCatchActive(value: boolean)
	catchActive = value
	refreshContexts()
end

-- While on, tap-to-toggle turns every press into on/off. Entering or leaving always starts from "off"
-- in toggle mode; in hold mode a key that is already down stays down.
function InputController.setHoldPhase(value: boolean)
	if holdPhase == value then
		return
	end
	holdPhase = value
	if tapToggle then
		setLogical(false)
	end
end

return InputController
