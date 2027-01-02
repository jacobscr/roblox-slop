--!strict
-- Writing that floats in the world, in the look of the interface (docs/STIL.md, "Klare Sicht"): speech of the residents,
-- marks over heads, short numbers. Light type with a breath of shade, no white cards. Carved signs: world/Kit.sign.

local WorldText = {}

WorldText.LIGHT = Color3.fromRGB(246, 244, 236)
WorldText.SHADE = Color3.fromRGB(9, 20, 26)
WorldText.GOLD = Color3.fromRGB(255, 212, 138)
WorldText.GOOD = Color3.fromRGB(168, 220, 152)
WorldText.TITLE = Font.new("rbxasset://fonts/families/JosefinSans.json", Enum.FontWeight.SemiBold)
WorldText.TEXT = Font.new("rbxasset://fonts/families/SourceSansPro.json", Enum.FontWeight.SemiBold)

-- The shade round letters that stand in front of the world.
function WorldText.shade(label: TextLabel)
	local stroke = Instance.new("UIStroke")
	stroke.Color = WorldText.SHADE
	stroke.Thickness = 1.5
	stroke.Transparency = 0.45
	stroke.Parent = label
end

-- Letters without a surface.
function WorldText.label(name: string, size: number, color: Color3?): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.FontFace = WorldText.TEXT
	label.TextSize = size
	label.TextColor3 = color or WorldText.LIGHT
	label.Text = ""
	WorldText.shade(label)
	return label
end

export type Bubble = { gui: BillboardGui, name: TextLabel, text: TextLabel, scale: UIScale }

-- What somebody says: the name in the warm colour, the words light, on a dark breath that grows upwards from the head.
function WorldText.bubble(name: string): Bubble
	local gui = Instance.new("BillboardGui")
	gui.Name = name
	gui.Size = UDim2.fromOffset(290, 130)
	gui.SizeOffset = Vector2.new(0, 0.5)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 0.6, 0)
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	gui.AlwaysOnTop = true
	gui.Enabled = false
	local card = Instance.new("Frame")
	card.Name = "Card"
	card.AnchorPoint = Vector2.new(0.5, 1)
	card.Position = UDim2.new(0.5, 0, 1, -6)
	card.Size = UDim2.fromOffset(270, 0)
	card.AutomaticSize = Enum.AutomaticSize.Y
	card.BackgroundColor3 = WorldText.SHADE
	card.BackgroundTransparency = 0.22
	card.BorderSizePixel = 0
	card.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 10)
	corner.Parent = card
	local pad = Instance.new("UIPadding")
	pad.PaddingTop, pad.PaddingBottom = UDim.new(0, 9), UDim.new(0, 11)
	pad.PaddingLeft, pad.PaddingRight = UDim.new(0, 16), UDim.new(0, 16)
	pad.Parent = card
	local list = Instance.new("UIListLayout")
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Padding = UDim.new(0, 2)
	list.Parent = card
	local scale = Instance.new("UIScale")
	scale.Scale = 0
	scale.Parent = card
	local function line(title: string, font: Font, size: number, color: Color3, order: number): TextLabel
		local text = Instance.new("TextLabel")
		text.Name = title
		text.Size = UDim2.fromScale(1, 0)
		text.AutomaticSize = Enum.AutomaticSize.Y
		text.BackgroundTransparency = 1
		text.FontFace = font
		text.TextSize = size
		text.TextColor3 = color
		text.TextWrapped = true
		text.TextXAlignment = Enum.TextXAlignment.Left
		text.LayoutOrder = order
		text.Parent = card
		return text
	end
	return {
		gui = gui,
		name = line("Name", WorldText.TITLE, 17, WorldText.GOLD, 1),
		text = line("Line", WorldText.TEXT, 21, WorldText.LIGHT, 2),
		scale = scale,
	}
end

return table.freeze(WorldText)
