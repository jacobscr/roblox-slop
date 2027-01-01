--!strict
-- Touch only: the big round catch button next to the jump button (or on the left for left-handed players)
-- and a small "Stop" button above it. Keys and gamepad go through InputController directly.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Strings = require(Shared.Config.Strings)

local Sites = require(Shared.Config.Sites)

local State = require(script.Parent.Parent.State)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local CatchView = require(script.Parent.CatchView)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)

local C = Kit.C
local PILL = Kit.Radius.round -- a thumb button like the jump button beside it

local SIZE = 100
local LIP = 5
local BACK_WIDTH = 72
local BACK_HEIGHT = 48
local GAP = 12
local BACK_GAP = 28 -- the big button is pressed again and again, so "Stop" keeps its distance
local JUMP_GAP = 20
local JUMP_FALLBACK = Vector2.new(95, 90) -- from the lower right corner, until the real button is found
local JUMP_FALLBACK_SIZE = 70

type Look = { face: Color3, shade: Color3, symbol: string, outlined: boolean }
local ACT: Look = {
	face = Kit.Color.gold,
	shade = Kit.Color.goldDark,
	symbol = "",
	outlined = false, -- pale text on amber is unreadable, so the text is ink
}
local REST: Look = {
	face = Kit.Theme.Roles.locked.bottom,
	shade = Kit.Theme.Roles.locked.shade,
	symbol = "",
	outlined = true,
}
local RELEASE: Look = {
	face = Kit.Color.shy,
	shade = Kit.Theme.Roles.info.bottom,
	symbol = Kit.iconGlyph("hand"),
	outlined = false,
}

local CatchButton = {}

CatchButton.moved = Signal.new() :: Signal.Signal<> -- centreFor may give a new answer

local forced = false -- Studio screenshots
local leftEdge: number? = nil -- pixels; nil while the button is on the left side of the screen

-- Where the middle of something at the bottom centre belongs (pixels): the middle of the screen, or further left
-- if it would come too close to the catch button.
function CatchButton.centreFor(widthInUnits: number): number
	local scale = Kit.getScale()
	local centre = Kit.getArea().X / 2
	local onTouch = forced or InputController.kind() == "touch"
	if leftEdge and onTouch then
		centre = math.min(centre, leftEdge - (GAP + widthInUnits / 2) * scale)
	end
	return math.max(centre, widthInUnits / 2 * scale + 4)
end

function CatchButton.forceTouch(on: boolean)
	forced = on
	CatchView.changed:Fire(CatchView.get())
end

local function findJumpButton(): GuiObject?
	local playerGui = (Players.LocalPlayer :: Player):FindFirstChildOfClass("PlayerGui")
	local touchGui = playerGui and playerGui:FindFirstChild("TouchGui")
	local jump = touchGui and touchGui:FindFirstChild("JumpButton", true)
	return if jump and jump:IsA("GuiObject") then jump else nil
end

function CatchButton.start()
	local gui = Kit.screen("CatchButton", Kit.Order.catch)

	local root = Kit.box(gui, { name = "Catch", size = UDim2.fromOffset(SIZE, SIZE), anchor = Vector2.new(0.5, 0.5) })
	root.Visible = false
	Kit.fit(root)
	local body = Kit.box(root, {
		name = "Body",
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
		radius = PILL,
		color = ACT.shade,
		stroke = 2,
		strokeColor = Kit.Color.ink,
	})
	local motion = Kit.motionScale(body)
	local top = Kit.box(body, { name = "Face", size = UDim2.new(1, 0, 1, -LIP), color = ACT.face, radius = PILL })
	C.list(top, Enum.FillDirection.Vertical, 0)
	local symbol = Kit.glyph(top, "Symbol", "", 30, 1)
	local label = Kit.text(top, { name = "Label", size = 24, order = 2, maxWidth = SIZE - 12 })
	-- Away from every ground the button is grey and an arrow shows where the next one is.
	local arrow = Kit.text(top, { name = "Arrow", text = "▲", size = 30, order = 0 })
	arrow.Visible = false

	local hit = Instance.new("TextButton")
	hit.Name = "Hit"
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.BackgroundTransparency = 1
	hit.Size = UDim2.fromScale(1, 1)
	hit.ZIndex = 10
	hit.Selectable = false -- gamepads use R2
	hit.Parent = root

	local back = Kit.button({
		name = "Back",
		text = Strings.get("catch.cancel"),
		role = "neutral",
		size = UDim2.fromOffset(BACK_WIDTH, BACK_HEIGHT),
		anchor = Vector2.new(0.5, 0.5),
		depth = 4,
		textStyle = "small",
		parent = gui,
		onActivated = InputController.pressCancel,
	})
	back.root.Visible = false
	Kit.fit(back.root)

	-- Press ---------------------------------------------------------------------
	local touch: InputObject? = nil
	local look = ACT
	local holding = false
	local pressed = false

	local function paint()
		-- Pressed = sunk in and a little darker.
		top.BackgroundColor3 = if pressed then look.face:Lerp(look.shade, 0.25) else look.face
		body.BackgroundColor3 = look.shade
	end

	-- Stays down as long as the beam is on, also with "tap instead of hold".
	local function settle()
		local down = touch ~= nil or holding
		if down == pressed then
			return
		end
		pressed = down
		paint()
		top.Position = UDim2.fromOffset(0, if pressed then LIP - 1 else 0)
		if pressed then
			Kit.move(motion, 0.08, Enum.EasingStyle.Quad, { Scale = 0.94 })
		else
			Kit.move(motion, 0.12, Enum.EasingStyle.Back, { Scale = 1 })
		end
	end

	local function release()
		if touch then
			touch = nil
			InputController.pressPrimary(false)
			settle()
		end
	end

	hit.InputBegan:Connect(function(input: InputObject)
		local kind = input.UserInputType
		if touch == nil and (kind == Enum.UserInputType.Touch or kind == Enum.UserInputType.MouseButton1) then
			touch = input
			settle()
			InputController.pressPrimary(true)
		end
	end)
	-- The same finger ends the press wherever it is lifted, so sliding off never drops the beam by accident
	-- and never leaves it stuck on.
	UserInputService.InputEnded:Connect(function(input: InputObject)
		if input == touch then
			release()
		end
	end)
	UserInputService.WindowFocusReleased:Connect(release)

	-- Place -----------------------------------------------------------------------
	local watched: GuiObject? = nil
	local place: () -> ()

	local function watchJump(): GuiObject?
		local jump = findJumpButton()
		if jump and jump ~= watched then
			watched = jump
			jump:GetPropertyChangedSignal("AbsolutePosition"):Connect(place)
			jump:GetPropertyChangedSignal("AbsoluteSize"):Connect(place)
		end
		return jump
	end

	place = function()
		local area = gui.AbsoluteSize
		local scale = Kit.getScale()
		local half = SIZE * scale / 2
		local leftHanded = State.getSetting("leftHanded")
		local x, y
		if leftHanded then
			-- Left edge at half height: above the resting thumbstick.
			x, y = GAP * scale + half, area.Y * 0.5
		else
			local corner = area - JUMP_FALLBACK
			local size = JUMP_FALLBACK_SIZE
			local jump = watchJump()
			if jump and jump.AbsoluteSize.X > 0 then
				corner = jump.AbsolutePosition - gui.AbsolutePosition
				size = jump.AbsoluteSize.Y
			end
			x, y = corner.X - JUMP_GAP * scale - half, corner.Y + size - half
		end
		x = math.clamp(x, half, math.max(half, area.X - half))
		y = math.clamp(y, half, math.max(half, area.Y - half - 4))
		root.Position = UDim2.fromOffset(x, y)
		leftEdge = if leftHanded then nil else x - half
		-- "Stop" sits above the button; on the left side Pip's bubble is there, so it moves beside it.
		back.root.Position = if leftHanded
			then UDim2.fromOffset(x + half + (BACK_GAP + BACK_WIDTH / 2) * scale, y)
			else UDim2.fromOffset(x, y - half - (BACK_GAP + BACK_HEIGHT / 2) * scale)
		CatchButton.moved:Fire()
	end

	-- Look ------------------------------------------------------------------------
	local lastHint = ""

	local function draw(view: CatchView.View)
		local onTouch = forced or InputController.kind() == "touch"
		local atSpot = view.stage ~= "away"
		local visible = onTouch and atSpot and not Menus.isAnyOpen()
		if visible and not root.Visible then
			place()
			Kit.bump(motion, 0.7)
		end
		holding = visible and view.holding
		root.Visible = visible
		back.root.Visible = visible and view.canCancel
		if not visible then
			release()
			settle()
			return
		end

		local key = if view.stage == "done" then "catch.lure" else view.hint
		look = REST
		if view.stage == "beam" and view.mood == "shy" and view.act then
			look = RELEASE
		elseif view.act or view.holding or view.stage == "done" or (view.stage == "beam" and view.hint ~= "catch.wait") then
			look = ACT
		end
		if view.stage == "wait" or view.stage == "full" then
			key = "catch.wait"
		end
		settle()
		paint()
		Kit.setOutlined(label, look.outlined)
		symbol.Text = if view.stage == "full" then Kit.iconGlyph("pack") else look.symbol
		symbol.Visible = symbol.Text ~= ""
		label.Text = Strings.get(if view.stage == "full" then "hud.packFull" else key)
		local seek = view.seek
		arrow.Visible = seek ~= nil
		if seek then
			arrow.Rotation = math.deg(seek.angle)
			label.Text = `{Sites.spots.byId[seek.habitat].name}\n{math.floor(seek.distance)}`
			label.TextSize = 15
			lastHint = view.hint
			return
		end
		-- Two words go on two lines.
		label.TextSize = if #label.Text > 11 then 20 elseif #label.Text > 8 then 22 else 24
		if view.hint ~= lastHint and view.act and not pressed then
			Kit.bump(motion, 1.12)
		end
		lastHint = view.hint
	end

	CatchView.changed:Connect(draw)
	InputController.kindChanged:Connect(function()
		draw(CatchView.get())
	end)
	Menus.changed:Connect(function()
		draw(CatchView.get())
	end)
	State.changed:Connect(function(key: string)
		if key == "settings" or key == "profile" then
			place()
		end
	end)
	Kit.onLayout(place)
	draw(CatchView.get())
end

return CatchButton
