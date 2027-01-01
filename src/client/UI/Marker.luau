--!strict
-- The one marker that shows the way: above the target while it is on screen. Only Pip's target in the tutorial also
-- gets it at the edge of the screen; for a sighting and a star shower the arrow in the banner (WorldHud) shows the way,
-- so that there is never more than one arrow. The frame loop only runs while there is something to point at.

local RunService = game:GetService("RunService")

local CatchController = require(script.Parent.Parent.Controllers.CatchController)
local GuideController = require(script.Parent.Parent.Controllers.GuideController)
local MeteorController = require(script.Parent.Parent.Controllers.MeteorController)
local SightingController = require(script.Parent.Parent.Controllers.SightingController)
local TravelController = require(script.Parent.Parent.Controllers.TravelController)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local HudMenu = require(script.Parent.HudMenu)
local State = require(script.Parent.Parent.State)

local TUTORIAL_DONE = 6
local LOOP_NAME = "StarPalsMarker"
local SIZE = 46
local LIFT: { [string]: number } = { spot = 2.5, kiosk = 9, sighting = 9, meteor = 9 } -- studs above the target
-- Studs at which the marker is only in the way.
local AT_EDGE: { [string]: boolean } = { spot = true, kiosk = true }
local ARRIVED: { [string]: number } = { spot = 14, kiosk = 0, sighting = 25, meteor = 25 }
-- Units kept free at the edges: HUD above, thumbs below.
local EDGE = { side = 40, top = 120, bottom = 125 }

type Target = { kind: string, position: Vector3, color: Color3 }

local Marker = {}

local function getTarget(): Target?
	if GuideController.isRunning() then
		local target = GuideController.getTarget()
		return if target then { kind = target.kind, position = target.position, color = Kit.Color.gold } else nil
	end
	if State.getTutorialStep() < TUTORIAL_DONE or TravelController.isTravelling() then
		return nil
	end
	return SightingController.getTarget() or MeteorController.getTarget()
end

function Marker.start()
	-- The camera counts its viewport points from the device safe area (without the notch), so this layer does too.
	-- The other layer only tells where the Roblox buttons leave room.
	local gui = Kit.screen("Marker", Kit.Order.marker, Enum.ScreenInsets.DeviceSafeInsets)
	local safe = Kit.screen("MarkerArea", Kit.Order.marker)
	local root = Kit.box(gui, { name = "Marker", size = UDim2.fromOffset(SIZE, SIZE), anchor = Vector2.new(0.5, 0.5) })
	root.Visible = false
	Kit.fit(root)
	local disc = Kit.box(root, { name = "Disc", color = Kit.Color.gold, radius = Kit.Radius.round, stroke = 2 })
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
		local target = getTarget()
		local camera = workspace.CurrentCamera
		if target == nil or camera == nil then
			root.Visible = false
			return
		end
		local offset = camera.Focus.Position - target.position
		local distance = if target.kind == "spot" then offset.Magnitude else Vector2.new(offset.X, offset.Z).Magnitude
		if distance < ARRIVED[target.kind] or CatchController.getPhase() ~= "Idle" then
			root.Visible = false
			return
		end
		disc.BackgroundColor3 = target.color

		local position = target.position + Vector3.new(0, LIFT[target.kind], 0)
		local point, inFront = camera:WorldToViewportPoint(position)
		local scale = Kit.getScale()
		local corner = safe.AbsolutePosition - gui.AbsolutePosition
		local low = corner + Vector2.new(EDGE.side, EDGE.top) * scale
		local high = corner + safe.AbsoluteSize - Vector2.new(EDGE.side, EDGE.bottom) * scale
		-- Never over the menu buttons, and not over the notices at the top.
		local room = (SIZE / 2 + 10) * scale
		local from, size = HudMenu.area()
		from -= gui.AbsolutePosition
		if size.X > 0 and from.X < corner.X + safe.AbsoluteSize.X / 2 then
			low = Vector2.new(math.max(low.X, from.X + size.X + room), low.Y)
		elseif size.X > 0 then
			high = Vector2.new(math.min(high.X, from.X - room), high.Y)
		end
		local notices = Kit.topStack()
		local under = notices.AbsolutePosition.Y - gui.AbsolutePosition.Y + notices.AbsoluteSize.Y
		low = Vector2.new(low.X, math.min(math.max(low.Y, under + room), high.Y - 40 * scale))
		local x, y = point.X, point.Y
		-- WorldToViewportPoint's second value is false outside the screen as well as behind the camera.
		local inside = inFront and x >= low.X and x <= high.X and y >= low.Y and y <= high.Y
		if inside then
			if not Kit.isCalm() then
				y += math.sin(os.clock() * 5) * 5 * scale
			end
			arrow.Rotation = 0
		elseif not AT_EDGE[target.kind] then
			root.Visible = false
			return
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
		local wanted = getTarget() ~= nil and not Menus.isAnyOpen()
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
	SightingController.changed:Connect(refresh)
	MeteorController.changed:Connect(refresh)
	Menus.changed:Connect(refresh)
	State.changed:Connect(function(key: string)
		if key == "tutorial" or key == "site" or key == "profile" then
			refresh()
		end
	end)
	TravelController.travelStarted:Connect(refresh)
	refresh()
end

return Marker
