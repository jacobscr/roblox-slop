--!strict
-- The smallest pieces of the interface: rows, padding, corners, lines. No look of their own besides the hairline.

local RunService = game:GetService("RunService")

local Parts = {}

Parts.HAIR = Color3.fromRGB(246, 244, 236) -- a line in this colour is drawn thin and see-through

function Parts.list(
	parent: Instance,
	direction: Enum.FillDirection,
	gap: number,
	across: Enum.HorizontalAlignment?,
	down: Enum.VerticalAlignment?
): UIListLayout
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = direction
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, gap)
	layout.HorizontalAlignment = across or Enum.HorizontalAlignment.Center
	layout.VerticalAlignment = down or Enum.VerticalAlignment.Center
	layout.Parent = parent
	return layout
end

-- pad(frame, 8) on every side, pad(frame, 8, 12) above and below, then the sides, or all four from the top clockwise.
function Parts.pad(parent: Instance, top: number, right: number?, bottom: number?, left: number?): UIPadding
	local padding = Instance.new("UIPadding")
	local side = right or top
	padding.PaddingTop = UDim.new(0, top)
	padding.PaddingRight = UDim.new(0, side)
	padding.PaddingBottom = UDim.new(0, bottom or top)
	padding.PaddingLeft = UDim.new(0, left or side)
	padding.Parent = parent
	return padding
end

function Parts.corner(parent: Instance, radius: UDim): UICorner
	local corner = Instance.new("UICorner")
	corner.CornerRadius = radius
	corner.Parent = parent
	return corner
end

function Parts.outline(parent: Instance, thickness: number, color: Color3?): UIStroke
	local stroke = Instance.new("UIStroke")
	local hair = color == nil or color == Parts.HAIR
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Color = color or Parts.HAIR
	stroke.Thickness = if hair then 1 else thickness
	stroke.Transparency = if hair then 0.66 else 0
	stroke.Parent = parent
	return stroke
end

export type RaysProps = {
	size: UDim2,
	position: UDim2,
	anchor: Vector2,
	color: Color3,
	transparency: number,
	spin: boolean,
	parent: Instance,
}
local RAYS = 24

-- Fine rays round something special: every second one is shorter. `spinner` turns them.
function Parts.rays(props: RaysProps): { root: Frame, spinner: Frame }
	local root = Instance.new("Frame")
	root.Name = "Rays"
	root.BackgroundTransparency = 1
	root.Size = props.size
	root.Position = props.position
	root.AnchorPoint = props.anchor
	local spinner = Instance.new("Frame")
	spinner.Name = "Spinner"
	spinner.BackgroundTransparency = 1
	spinner.Size = UDim2.fromScale(1, 1)
	spinner.Parent = root
	for index = 1, RAYS do
		-- A full-length arm through the middle, of which only the outer end is seen.
		local arm = Instance.new("Frame")
		arm.Name = "Ray"
		arm.BorderSizePixel = 0
		arm.BackgroundColor3 = props.color
		arm.AnchorPoint = Vector2.new(0.5, 0.5)
		arm.Position = UDim2.fromScale(0.5, 0.5)
		arm.Size = UDim2.new(0, 2, 1, 0)
		arm.Rotation = (index - 1) * 360 / RAYS
		local fade = Instance.new("UIGradient")
		fade.Rotation = 90
		local from = if index % 2 == 0 then 0.08 else 0
		fade.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(from + 0.02, 1),
			NumberSequenceKeypoint.new(0.2, props.transparency),
			NumberSequenceKeypoint.new(0.26, 1),
			NumberSequenceKeypoint.new(1, 1),
		})
		fade.Parent = arm
		arm.Parent = spinner
	end
	root.Parent = props.parent
	if props.spin then
		local turning: RBXScriptConnection
		turning = RunService.RenderStepped:Connect(function(step: number)
			if root.Parent == nil then
				turning:Disconnect()
			elseif root.Visible then
				spinner.Rotation = (spinner.Rotation + step * 8) % 360
			end
		end)
	end
	return { root = root, spinner = spinner }
end

return table.freeze(Parts)
