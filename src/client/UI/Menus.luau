--!strict
-- Knows which menus are open (kiosk, odds, treat chooser, big reveal card).
-- While one is open: world input pauses, proximity prompts hide, Q or gamepad B closes the newest menu,
-- and Space, Enter or gamepad A confirm if the menu wants that.

local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)

local InputController = require(script.Parent.Parent.Controllers.InputController)

type Entry = { id: string, back: () -> (), confirm: (() -> ())? }

local PRIORITY = 2500 -- above the catch context of InputController (2000)

local Menus = {}

Menus.changed = Signal.new() :: Signal.Signal<boolean> -- is any menu open?

local open: { Entry } = {}
local backContext: InputContext? = nil
local confirmContext: InputContext? = nil

local function newContext(name: string, keys: { Enum.KeyCode }, pressed: () -> ()): InputContext
	local context = Instance.new("InputContext")
	context.Name = name
	context.Priority = PRIORITY
	context.Sink = true
	context.Enabled = false
	local action = Instance.new("InputAction")
	action.Name = "Press"
	action.Type = Enum.InputActionType.Bool
	for _, key in keys do
		local binding = Instance.new("InputBinding")
		binding.KeyCode = key
		binding.Parent = action
	end
	action.Pressed:Connect(pressed)
	action.Parent = context
	context.Parent = ReplicatedStorage:FindFirstChild("Inputs") or ReplicatedStorage
	return context
end

local function pressBack()
	local top = open[#open]
	if top then
		top.back()
	end
end

local function pressConfirm()
	local top = open[#open]
	if top and top.confirm then
		top.confirm()
	end
end

local function refresh()
	local top = open[#open]
	if backContext == nil then
		backContext = newContext("StarPalsMenuBack", { Enum.KeyCode.Q, Enum.KeyCode.ButtonB }, pressBack)
		confirmContext = newContext(
			"StarPalsMenuConfirm",
			{ Enum.KeyCode.Space, Enum.KeyCode.Return, Enum.KeyCode.ButtonA },
			pressConfirm
		)
	end
	if backContext and confirmContext then
		backContext.Enabled = top ~= nil
		confirmContext.Enabled = top ~= nil and top.confirm ~= nil
	end
	ProximityPromptService.Enabled = top == nil
	Menus.changed:Fire(top ~= nil)
end

local function find(id: string): number?
	for index, entry in open do
		if entry.id == id then
			return index
		end
	end
	return nil
end

function Menus.opened(id: string, back: () -> (), confirm: (() -> ())?)
	if find(id) then
		return
	end
	table.insert(open, { id = id, back = back, confirm = confirm })
	InputController.setMenuOpen(id, true)
	refresh()
end

function Menus.closed(id: string)
	local index = find(id)
	if index == nil then
		return
	end
	table.remove(open, index)
	InputController.setMenuOpen(id, false)
	refresh()
end

function Menus.isAnyOpen(): boolean
	return #open > 0
end

return Menus
