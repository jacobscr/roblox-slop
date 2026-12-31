--!strict
-- A little painted landscape for each planet, made of plain shapes: for the star map and the flight curtain.
-- Planets are never shown as balls, always as a place somebody could stand in.

local Kit = require(script.Parent.Kit)

local rgb = Color3.fromRGB
local ROUND = UDim.new(0.5, 0)

-- Hills are big circles, so their tops are really round. x = middle, y = top edge, size = share of the picture's width.
type Hill = { x: number, y: number, size: number, color: Color3 }

local HILLS: { [string]: { Hill } } = {
	pompom = {
		{ x = 0.16, y = 0.52, size = 0.6, color = rgb(214, 150, 214) },
		{ x = 0.84, y = 0.47, size = 0.62, color = rgb(232, 160, 200) },
		{ x = 0.45, y = 0.64, size = 1.3, color = rgb(84, 200, 186) },
		{ x = 1, y = 0.72, size = 0.8, color = rgb(60, 176, 170) },
		{ x = 0, y = 0.78, size = 0.7, color = rgb(48, 158, 158) },
	},
	glimmer = {
		{ x = 0.2, y = 0.58, size = 0.7, color = rgb(72, 52, 132) },
		{ x = 0.8, y = 0.53, size = 0.7, color = rgb(84, 62, 150) },
		{ x = 0.5, y = 0.68, size = 1.5, color = rgb(62, 48, 120) },
		{ x = 1, y = 0.78, size = 0.8, color = rgb(48, 38, 98) },
		{ x = 0, y = 0.82, size = 0.7, color = rgb(40, 32, 84) },
	},
}
-- The three nearest hills, from far to near.
local GROUND: { [string]: { Color3 } } = {
	pompom_dunes = { rgb(250, 178, 190), rgb(240, 150, 172), rgb(226, 128, 158) },
	glimmer_lake = { rgb(150, 206, 240), rgb(112, 170, 224), rgb(86, 138, 204) },
}
local SKIES: { [string]: ColorSequence } = {
	pompom = ColorSequence.new({
		ColorSequenceKeypoint.new(0, rgb(120, 130, 220)),
		ColorSequenceKeypoint.new(0.4, rgb(240, 150, 200)),
		ColorSequenceKeypoint.new(0.75, rgb(255, 206, 170)),
		ColorSequenceKeypoint.new(1, rgb(255, 230, 190)),
	}),
	glimmer = ColorSequence.new({
		ColorSequenceKeypoint.new(0, rgb(26, 20, 66)),
		ColorSequenceKeypoint.new(0.5, rgb(64, 46, 132)),
		ColorSequenceKeypoint.new(1, rgb(70, 150, 170)),
	}),
}

local PlanetArt = {}

local function circle(parent: Instance, name: string, x: number, y: number, size: number, color: Color3, clear: number): Frame
	local item = Kit.box(parent, {
		name = name,
		size = UDim2.fromScale(size, size),
		position = UDim2.fromScale(x, y),
		anchor = Vector2.new(0.5, 0.5),
		color = color,
		radius = ROUND,
	})
	item.SizeConstraint = Enum.SizeConstraint.RelativeYY
	item.BackgroundTransparency = clear
	return item
end

local function pompom(root: Instance)
	for _, cloud in { { 0.13, 0.36 }, { 0.87, 0.27 } } do
		for index, puff in { { -0.05, 0.02, 0.12 }, { 0, -0.02, 0.17 }, { 0.055, 0.02, 0.13 } } do
			circle(root, "Cloud" .. index, cloud[1] + puff[1], cloud[2] + puff[2], puff[3], rgb(255, 244, 248), 0.15)
		end
	end
	for _, bubble in { { 0.33, 0.45, 0.08 }, { 0.7, 0.42, 0.11 }, { 0.93, 0.44, 0.06 }, { 0.05, 0.2, 0.06 } } do
		local ball = circle(root, "Bubble", bubble[1], bubble[2], bubble[3], rgb(200, 245, 255), 0.65)
		local ring = Instance.new("UIStroke")
		ring.Color = rgb(255, 255, 255)
		ring.Transparency = 0.35
		ring.Thickness = 2
		ring.Parent = ball
		circle(ball, "Shine", 0.32, 0.3, 0.24, rgb(255, 255, 255), 0.1)
	end
end

local function glimmer(root: Instance)
	-- An even net with a little disorder, so no two stars touch. The middle of the top belongs to the title.
	local random = Random.new(7)
	for column = 0, 11 do
		for row = 0, 4 do
			local x = (column + random:NextNumber(0.15, 0.85)) / 12
			local y = (row + random:NextNumber(0.15, 0.85)) / 5 * 0.5
			if (y < 0.36 and x > 0.2 and x < 0.8) or random:NextNumber() < 0.3 then
				continue
			end
			circle(root, "Star", x, y, random:NextNumber(0.006, 0.014), rgb(255, 252, 235), random:NextNumber(0, 0.25))
		end
	end
	for index, band in { { 0.24, 0.14, -9 }, { 0.36, 0.1, -5 } } do
		local ribbon = Kit.box(root, {
			name = "Aurora" .. index,
			size = UDim2.fromScale(1.3, band[2]),
			position = UDim2.fromScale(0.5, band[1]),
			anchor = Vector2.new(0.5, 0.5),
			color = Color3.new(1, 1, 1),
			radius = ROUND,
		})
		ribbon.Rotation = band[3]
		local gradient = Instance.new("UIGradient")
		gradient.Rotation = 90
		gradient.Color = ColorSequence.new(rgb(110, 255, 190), rgb(170, 130, 255))
		gradient.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.45, 0.55),
			NumberSequenceKeypoint.new(1, 1),
		})
		gradient.Parent = ribbon
	end
end

-- Pointed crystals: a column with a turned square as its tip. The foot is far below the edge of the hill in front.
local function crystals(root: Instance)
	for _, spec in { { 0.1, 0.62, 0.075, 10 }, { 0.16, 0.7, 0.05, -14 }, { 0.055, 0.72, 0.045, -8 }, { 0.89, 0.57, 0.085, -9 }, { 0.82, 0.68, 0.05, 15 }, { 0.95, 0.7, 0.045, 9 } } do
		local width = spec[3]
		local crystal = Kit.box(root, {
			name = "Crystal",
			size = UDim2.fromScale(width, 0.6),
			position = UDim2.fromScale(spec[1], spec[2]),
			anchor = Vector2.new(0.5, 0),
		})
		crystal.SizeConstraint = Enum.SizeConstraint.RelativeYY
		crystal.Rotation = spec[4]
		local function side(name: string, left: number, color: Color3)
			local half = Kit.box(crystal, { name = name, size = UDim2.fromScale(0.5, 1), position = UDim2.fromScale(left, 0), color = color })
			half.ZIndex = 2
		end
		local tip = Kit.box(crystal, {
			name = "Tip",
			size = UDim2.fromScale(math.sqrt(0.5), math.sqrt(0.5)),
			position = UDim2.fromScale(0.5, 0),
			anchor = Vector2.new(0.5, 0.5),
			color = Color3.new(1, 1, 1),
		})
		tip.SizeConstraint = Enum.SizeConstraint.RelativeXX
		tip.Rotation = 45
		local split = Instance.new("UIGradient")
		split.Rotation = -45 -- upright on the screen, light left and dark right like the column below
		split.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, rgb(206, 182, 255)),
			ColorSequenceKeypoint.new(0.499, rgb(206, 182, 255)),
			ColorSequenceKeypoint.new(0.5, rgb(142, 112, 228)),
			ColorSequenceKeypoint.new(1, rgb(142, 112, 228)),
		})
		split.Parent = tip
		side("Light", 0, rgb(206, 182, 255))
		side("Dark", 0.5, rgb(142, 112, 228))
	end
end

-- Fills the parent. radius rounds the corners of the whole picture.
-- siteId paints the ground in the colours of one landing site.
function PlanetArt.new(parent: Instance, planetId: string, radius: UDim, siteId: string?): CanvasGroup
	local root = Instance.new("CanvasGroup")
	root.Name = "Art_" .. planetId
	root.Size = UDim2.fromScale(1, 1)
	root.BorderSizePixel = 0
	root.BackgroundTransparency = 1
	Kit.C.corner(root, radius)
	-- On the group itself a gradient would tint everything inside.
	local back = Kit.box(root, { name = "Sky", color = Color3.new(1, 1, 1) })
	local sky = Instance.new("UIGradient")
	sky.Rotation = 90
	sky.Color = SKIES[planetId] or SKIES.glimmer
	sky.Parent = back
	if planetId == "pompom" then
		pompom(root)
	else
		glimmer(root)
	end
	local hills = HILLS[planetId] or HILLS.glimmer
	local ground = if siteId then GROUND[siteId] else nil
	for index, hill in hills do
		if index == 3 and planetId ~= "pompom" then
			crystals(root)
		end
		Kit.box(root, {
			name = "Hill" .. index,
			size = UDim2.fromScale(hill.size, hill.size),
			position = UDim2.fromScale(hill.x, hill.y),
			anchor = Vector2.new(0.5, 0),
			color = if index > #hills - 3 and ground then ground[index - #hills + 3] else hill.color,
			radius = ROUND,
		}).SizeConstraint = Enum.SizeConstraint.RelativeXX
	end
	root.Parent = parent
	return root
end

return PlanetArt
