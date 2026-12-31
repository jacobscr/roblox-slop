--!strict
-- Pip's head as a flat drawing, with the shapes and colours of the model at the kiosk (world/Kit.luau, Kit.pip):
-- white egg, dark screen, glowing eyes, golden ears and antenna. The one Pip for bubble, kiosk and loading cover.

local Kit = require(script.Parent.Kit)

export type Mood = "happy" | "alert"
export type Pip = {
	root: Frame,
	setMood: (mood: Mood) -> (),
	setColors: (shell: Color3, trim: Color3, light: Color3) -> (), -- for the other robots of Pip's kind
}

local FUR = Color3.fromRGB(255, 250, 244)
local SCREEN = Color3.fromRGB(46, 38, 84)
local GLOW = Color3.fromRGB(150, 255, 235)
local CHEEK = Color3.fromRGB(255, 150, 170)
local ROD = Color3.fromRGB(74, 62, 112)
local GOLD = Color3.fromRGB(255, 214, 90) -- Pip's own colour in the world, not a hint to press
local ROUND = UDim.new(0.5, 0)

local Pip = {}

-- x, y, width and height are shares of the parent.
local function shape(parent: Instance, name: string, x: number, y: number, width: number, height: number, color: Color3, z: number): Frame
	return Kit.box(parent, {
		name = name,
		size = UDim2.fromScale(width, height),
		position = UDim2.fromScale(x, y),
		anchor = Vector2.new(0.5, 0.5),
		color = color,
		radius = ROUND,
		z = z,
	})
end

function Pip.new(parent: Instance, size: number, order: number?): Pip
	local root = Kit.box(parent, { name = "Pip", size = UDim2.fromOffset(size, size), order = order })
	local outline = math.max(1.5, size * 0.04)

	Kit.C.outline(shape(root, "AntennaRod", 0.5, 0.19, 0.07, 0.24, ROD, 1), outline)
	local ball = shape(root, "AntennaBall", 0.5, 0.1, 0.17, 0.17, GOLD, 2)
	Kit.C.outline(ball, outline)
	local trims = { ball }
	for _, side in { -1, 1 } do
		local ear = shape(root, "Ear", 0.5 + side * 0.42, 0.62, 0.14, 0.28, GOLD, 1)
		Kit.C.outline(ear, outline)
		table.insert(trims, ear)
	end
	local head = shape(root, "Head", 0.5, 0.62, 0.84, 0.7, FUR, 3)
	Kit.C.outline(head, outline)
	local screen = shape(head, "Screen", 0.5, 0.52, 0.8, 0.68, SCREEN, 4)

	local eyes: { Frame } = {}
	for _, side in { -1, 1 } do
		table.insert(eyes, shape(screen, "Eye", 0.5 + side * 0.22, 0.42, 0.17, 0.42, GLOW, 5))
		shape(screen, "Cheek", 0.5 + side * 0.33, 0.72, 0.14, 0.14, CHEEK, 5)
	end
	-- The same smile as in Face: a turned bracket. Alert opens the mouth to a small round "oh!".
	local smile = Kit.glyph(screen, "Smile", ")", size * 0.32)
	smile.AnchorPoint = Vector2.new(0.5, 0.5)
	smile.Position = UDim2.fromScale(0.5, 0.76)
	smile.Rotation = 90
	smile.TextColor3 = GLOW
	smile.ZIndex = 5
	local open = shape(screen, "OpenMouth", 0.5, 0.78, 0.13, 0.2, GLOW, 5)
	open.Visible = false

	return {
		root = root,
		setMood = function(mood: Mood)
			local alert = mood == "alert"
			for _, eye in eyes do
				eye.Size = UDim2.fromScale(if alert then 0.22 else 0.17, if alert then 0.52 else 0.42)
			end
			smile.Visible = not alert
			open.Visible = alert
		end,
		setColors = function(shell: Color3, trim: Color3, light: Color3)
			head.BackgroundColor3 = shell
			for _, part in trims do
				part.BackgroundColor3 = trim
			end
			for _, part in { eyes[1], eyes[2], open } do
				part.BackgroundColor3 = light
			end
			smile.TextColor3 = light
		end,
	}
end

return Pip
