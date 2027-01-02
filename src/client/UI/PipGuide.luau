--!strict
-- Pip's speech bubble with the skip button. The marker that shows the way is in Marker.luau.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Strings = require(Shared.Config.Strings)

local State = require(script.Parent.Parent.State)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local CatchController = require(script.Parent.Parent.Controllers.CatchController)
local GuideController = require(script.Parent.Parent.Controllers.GuideController)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local CatchView = require(script.Parent.CatchView)
local Kit = require(script.Parent.Kit)
local Pip = require(script.Parent.Pip)

local C = Kit.C

local STEP_HOLD = 3
local STEP_DONE = 6
local DONE_SECONDS = 6
local ASK_SECONDS = 3 -- "Sure?" stays this long
local ASK_LOCK = 0.4 -- a double tap must not skip the tutorial

-- State keys that can change Pip's sentence within a step.
local MOVES_TEXT: { [string]: boolean } = { stardust = true, backpack = true, gear = true, settings = true }

local PipGuide = {}

-- Quiet on purpose: Pip's sentence matters, leaving does not. The first tap only asks.
local function newSkip(parent: Frame): TextButton
	local skip = Instance.new("TextButton")
	skip.Name = "Skip"
	skip.BackgroundTransparency = 1
	skip.AnchorPoint = Vector2.new(1, 0.5)
	skip.Position = UDim2.new(1, -6, 0.5, 0)
	skip.Size = UDim2.fromOffset(60, 48)
	skip.FontFace = Kit.Font.strong
	skip.TextSize = Kit.small(Kit.TextSize.body)
	skip.Parent = parent

	local askedAt: number? = nil
	local function draw()
		skip.Text = Strings.get(if askedAt then "common.sure" else "common.skip")
		skip.TextColor3 = if askedAt then Kit.Color.warning else Kit.Color.textMid
	end
	skip.MouseButton1Down:Connect(function()
		skip.TextTransparency = 0.4
	end)
	skip.MouseButton1Up:Connect(function()
		skip.TextTransparency = 0
	end)
	skip.MouseLeave:Connect(function()
		skip.TextTransparency = 0
	end)
	skip.Activated:Connect(function()
		AudioController.play("ui.click")
		local now = os.clock()
		if askedAt == nil then
			askedAt = now
			draw()
			task.delay(ASK_SECONDS, function()
				if askedAt == now then
					askedAt = nil
					draw()
				end
			end)
		elseif now - askedAt >= ASK_LOCK then
			askedAt = nil
			draw()
			GuideController.skip()
		end
	end)
	draw()
	return skip
end

local function startBubble()
	local root = Kit.box(Kit.topStack(), {
		name = "Pip",
		size = UDim2.new(1, 0, 0, 62),
		order = 1,
		color = Kit.Color.dusk,
		radius = Kit.Radius.panel,
		stroke = 2,
	})
	root.Visible = false
	Kit.glass(root, 0.08)
	local motion = Kit.motionScale(root)
	local pip = Pip.new(root, 52)
	pip.root.AnchorPoint = Vector2.new(0, 0.5)
	pip.root.Position = UDim2.new(0, 7, 0.5, 0)
	local label = Kit.text(root, {
		name = "Text",
		size = 19,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -140, 1, -8),
		position = UDim2.new(0, 64, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
	})
	local skip = newSkip(root)

	local shownKey = ""
	local mood: CatchView.Mood = "curious"
	local token = 0

	local function draw()
		local step = GuideController.getStep()
		local key = GuideController.getTextKey()
		if step == STEP_HOLD and CatchController.getPhase() == "Beaming" and (mood == "shy" or mood == "peek") then
			key = "guide.release"
		end
		if step <= 0 then
			root.Visible = false
			shownKey = ""
			return
		end
		if key == shownKey then
			return
		end
		shownKey = key
		label.Text = Strings.get(key)
		pip.setMood(if key == "guide.release" then "alert" else "happy")
		skip.Visible = step < STEP_DONE
		root.Visible = true
		Kit.bump(motion, 1.1)
	end

	GuideController.stepChanged:Connect(function(step: number)
		token += 1
		draw()
		if step == STEP_DONE then
			AudioController.play("guide.done")
			local mine = token
			task.delay(DONE_SECONDS, function()
				if mine == token then
					root.Visible = false
				end
			end)
		elseif step > 0 then
			AudioController.play("guide.step")
		end
	end)
	GuideController.targetChanged:Connect(draw)
	InputController.kindChanged:Connect(draw) -- the words name the key or the finger
	State.changed:Connect(function(key: string)
		if MOVES_TEXT[key] and GuideController.isRunning() then
			draw()
		end
	end)
	CatchView.changed:Connect(function(view: CatchView.View)
		if mood ~= view.mood then
			mood = view.mood
			if GuideController.getStep() == STEP_HOLD then
				draw()
			end
		end
	end)
	CatchController.phaseChanged:Connect(function()
		if GuideController.getStep() == STEP_HOLD then
			draw()
		end
	end)
	draw()
end

function PipGuide.start()
	startBubble()
end

return PipGuide
