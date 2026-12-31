--!strict
-- Pip's speech bubble with the skip button, and the marker that shows the way: above the target while it is on
-- screen, at the edge of the screen otherwise. The frame loop only runs while there is something to point at.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Strings = require(Shared.Config.Strings)

local State = require(script.Parent.Parent.State)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local CatchController = require(script.Parent.Parent.Controllers.CatchController)
local GuideController = require(script.Parent.Parent.Controllers.GuideController)
local CatchView = require(script.Parent.CatchView)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local Pip = require(script.Parent.Pip)

local C = Kit.C

local STEP_HOLD = 3
local STEP_DONE = 6
local DONE_SECONDS = 6
local ASK_SECONDS = 3 -- "Sure?" stays this long
local ASK_LOCK = 0.4 -- a double tap must not skip the tutorial

local LOOP_NAME = "StarPalsGuideMarker"
local MARKER = 46
local LIFT: { [string]: number } = { spot = 2.5, kiosk = 9 } -- studs above the target
local ARRIVED = 14 -- studs; at the spot the marker is only in the way
-- Units kept free at the edges: HUD above, thumbs below.
local EDGE = { side = 40, top = 120, bottom = 125 }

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
	skip.FontFace = Kit.Theme.Fonts.body
	skip.TextSize = Kit.TextSize.body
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
		radius = UDim.new(0, 20),
		stroke = 3,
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
		if step == STEP_HOLD and CatchController.getPhase() == "Beaming" and mood == "shy" then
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

local function startMarker()
	-- The camera counts its viewport points from the device safe area (without the notch), so this layer does too.
	-- The other layer only tells where the Roblox buttons leave room.
	local gui = Kit.screen("Marker", Kit.Order.marker, Enum.ScreenInsets.DeviceSafeInsets)
	local safe = Kit.screen("MarkerArea", Kit.Order.marker)
	local root = Kit.box(gui, { name = "Marker", size = UDim2.fromOffset(MARKER, MARKER), anchor = Vector2.new(0.5, 0.5) })
	root.Visible = false
	Kit.fit(root)
	local disc = Kit.box(root, { name = "Disc", color = Kit.Color.gold, radius = UDim.new(0.5, 0), stroke = 4 })
	local arrow = Instance.new("TextLabel")
	arrow.Name = "Arrow"
	arrow.BackgroundTransparency = 1
	arrow.Size = UDim2.fromScale(1, 1)
	arrow.FontFace = Kit.Theme.Fonts.body
	arrow.Text = "▼"
	arrow.TextSize = 28
	arrow.TextColor3 = Kit.Color.ink
	arrow.Parent = disc

	local running = false

	local function step()
		local target = GuideController.getTarget()
		local camera = workspace.CurrentCamera
		if target == nil or camera == nil then
			root.Visible = false
			return
		end
		local distance = (camera.Focus.Position - target.position).Magnitude
		if (target.kind == "spot" and distance < ARRIVED) or CatchController.getPhase() ~= "Idle" then
			root.Visible = false
			return
		end

		local position = target.position + Vector3.new(0, LIFT[target.kind], 0)
		local point, inFront = camera:WorldToViewportPoint(position)
		local scale = Kit.getScale()
		local corner = safe.AbsolutePosition - gui.AbsolutePosition
		local low = corner + Vector2.new(EDGE.side, EDGE.top) * scale
		local high = corner + safe.AbsoluteSize - Vector2.new(EDGE.side, EDGE.bottom) * scale
		local x, y = point.X, point.Y
		-- WorldToViewportPoint's second value is false outside the screen as well as behind the camera.
		local inside = inFront and x >= low.X and x <= high.X and y <= high.Y
		if inside then
			y = math.max(y, corner.Y + MARKER * scale)
			if not Kit.isCalm() then
				y += math.sin(os.clock() * 5) * 5 * scale
			end
			arrow.Rotation = 0
		else
			local center = (low + high) / 2
			local relative = camera.CFrame:PointToObjectSpace(position)
			local direction = Vector2.new(relative.X, -relative.Y)
			if relative.Z > 0 then
				direction = Vector2.new(relative.X, math.abs(relative.Y) + relative.Z * 0.5) -- behind: point down
			end
			if direction.Magnitude < 0.01 then
				direction = Vector2.yAxis
			end
			-- Follow the direction from the middle until it meets the frame.
			local half = (high - low) / 2
			local reach = math.min(
				half.X / math.max(math.abs(direction.X), 0.001),
				half.Y / math.max(math.abs(direction.Y), 0.001)
			)
			x = center.X + direction.X * reach
			y = center.Y + direction.Y * reach
			arrow.Rotation = math.deg(math.atan2(direction.Y, direction.X)) - 90 -- the glyph points down
		end
		root.Position = UDim2.fromOffset(x, y)
		root.Visible = true
	end

	local function refresh()
		local wanted = GuideController.isRunning() and GuideController.getTarget() ~= nil and not Menus.isAnyOpen()
		if wanted == running then
			return
		end
		running = wanted
		if wanted then
			RunService:BindToRenderStep(LOOP_NAME, Enum.RenderPriority.Camera.Value + 1, step)
		else
			RunService:UnbindFromRenderStep(LOOP_NAME)
			root.Visible = false
		end
	end
	GuideController.targetChanged:Connect(refresh)
	GuideController.stepChanged:Connect(refresh)
	Menus.changed:Connect(refresh)
	refresh()
end

function PipGuide.start()
	startBubble()
	startMarker()
end

return PipGuide
