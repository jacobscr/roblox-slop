--!strict
-- Our own look for proximity prompts: one pill per key, stacked above the thing they belong to.
-- The engine's prompts of the kiosk covered each other and did not match the rest of the interface.
-- Menus turns all prompts off while something is open.

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local Workspace = game:GetService("Workspace")

local InputController = require(script.Parent.Parent.Controllers.InputController)
local Kit = require(script.Parent.Kit)

local C = Kit.C
local AREA = Vector2.new(260, 150) -- units, room for two pills
local ROW_HEIGHT = 48 -- also a full touch target
local ROW_GAP = 10
local LIFT = 2 -- studs, so the pills stay clear of faces at the counter

type Row = { root: Frame, key: Kit.KeyCap, prompt: ProximityPrompt }

local PromptView = {}

local rows: { [ProximityPrompt]: Row } = {}

local function dress(instance: Instance)
	if instance:IsA("ProximityPrompt") then
		instance.Style = Enum.ProximityPromptStyle.Custom
	end
end

local function keyOf(prompt: ProximityPrompt): Enum.KeyCode?
	local kind = InputController.kind()
	if kind == "touch" then
		return nil
	end
	return if kind == "gamepad" then prompt.GamepadKeyCode else prompt.KeyboardKeyCode
end

local function newRow(parent: Instance, prompt: ProximityPrompt): Row
	local root = Kit.box(parent, {
		name = "Prompt_" .. prompt.Name,
		size = UDim2.fromOffset(0, ROW_HEIGHT),
		order = if prompt.KeyboardKeyCode == Enum.KeyCode.E then 1 else 2,
		color = Kit.Color.dusk,
		radius = UDim.new(0.5, 0),
		stroke = 3,
	})
	root.AutomaticSize = Enum.AutomaticSize.X
	Kit.glass(root, 0.08)
	C.pad(root, 0, 18, 0, 12)
	C.list(root, Enum.FillDirection.Horizontal, 8)
	local key = Kit.keyCap(root, 30, 1)
	key.set(keyOf(prompt))
	Kit.text(root, { name = "Word", text = prompt.ActionText, size = Kit.TextSize.number, color = Kit.Color.gold, order = 2 })

	-- The pill itself is the button. Gamepads use the key that is drawn on it.
	root.Active = true
	root.InputBegan:Connect(function(input: InputObject)
		if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
			prompt:InputHoldBegin()
		end
	end)
	root.InputEnded:Connect(function(input: InputObject)
		if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
			prompt:InputHoldEnd()
		end
	end)
	Kit.bump(Kit.motionScale(root), 0.7)
	return { root = root, key = key, prompt = prompt }
end

function PromptView.start()
	local gui = Instance.new("BillboardGui")
	gui.Name = "StarPalsPrompts"
	gui.ResetOnSpawn = false
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.Active = true
	gui.StudsOffsetWorldSpace = Vector3.new(0, LIFT, 0)
	gui.Enabled = false
	gui.Parent = (Players.LocalPlayer :: Player):WaitForChild("PlayerGui")
	local stack = Kit.box(gui, {
		name = "Stack",
		size = UDim2.fromOffset(AREA.X, AREA.Y),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
	})
	Kit.fit(stack)
	C.list(stack, Enum.FillDirection.Vertical, ROW_GAP)
	Kit.onLayout(function()
		gui.Size = UDim2.fromOffset(AREA.X * Kit.getScale(), AREA.Y * Kit.getScale())
	end)

	-- Sits at the prompt of the upper pill, so it does not jump with the order in which they appear.
	local function place()
		local best: Row? = nil
		for _, row in rows do
			if best == nil or row.root.LayoutOrder < best.root.LayoutOrder then
				best = row
			end
		end
		gui.Enabled = best ~= nil
		local parent = if best then best.prompt.Parent else nil
		if parent and (parent:IsA("Attachment") or parent:IsA("BasePart")) then
			gui.Adornee = parent
		end
	end

	-- Style only changes on this client; new places stream in later.
	for _, instance in Workspace:GetDescendants() do
		dress(instance)
	end
	Workspace.DescendantAdded:Connect(dress)

	ProximityPromptService.PromptShown:Connect(function(prompt: ProximityPrompt)
		if prompt.Style ~= Enum.ProximityPromptStyle.Custom or rows[prompt] then
			return
		end
		rows[prompt] = newRow(stack, prompt)
		place()
	end)
	ProximityPromptService.PromptHidden:Connect(function(prompt: ProximityPrompt)
		local row = rows[prompt]
		if row then
			rows[prompt] = nil
			row.root:Destroy()
		end
		place()
	end)
	InputController.kindChanged:Connect(function()
		for prompt, row in rows do
			row.key.set(keyOf(prompt))
		end
	end)
end

return PromptView
