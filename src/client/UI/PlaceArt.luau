--!strict
-- The picture of a landing site, for the star map and the flight curtain: one landscape per place, 16:9, cropped to fit.
-- Bubble Meadow is a picture from the game, the others are modelled ahead (tools/model/postcards.py) until they are built.
-- The image ids are in Config/PaintIds.places (tools/upload_paints.py places). Until an image has arrived the
-- sky colours of the place stand in for it, so nothing flashes white.

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local PaintIds = require(ReplicatedStorage.StarPals.Shared.Config.PaintIds)
local Kit = require(script.Parent.Kit)

local rgb = Color3.fromRGB

-- top of the sky, horizon, ground
local TONES: { [string]: { Color3 } } = {
	pompom_meadow = { rgb(58, 146, 172), rgb(176, 206, 208), rgb(70, 84, 62) },
	pompom_dunes = { rgb(110, 140, 152), rgb(226, 184, 152), rgb(168, 104, 74) },
	glimmer_hollow = { rgb(16, 20, 48), rgb(32, 46, 88), rgb(22, 30, 48) },
	glimmer_lake = { rgb(52, 74, 122), rgb(150, 146, 180), rgb(62, 92, 122) },
}

local PlaceArt = {}

local function tones(siteId: string): ColorSequence
	local tone = TONES[siteId] or TONES.pompom_meadow
	return ColorSequence.new({
		ColorSequenceKeypoint.new(0, tone[1]),
		ColorSequenceKeypoint.new(0.6, tone[2]),
		ColorSequenceKeypoint.new(1, tone[3]),
	})
end

-- Fills the parent. GroupTransparency fades all of it.
function PlaceArt.new(parent: Instance, siteId: string, radius: UDim?): CanvasGroup
	local root = Instance.new("CanvasGroup")
	root.Name = "Art_" .. siteId
	root.Size = UDim2.fromScale(1, 1)
	root.BorderSizePixel = 0
	root.BackgroundColor3 = Color3.new(1, 1, 1)
	if radius then
		Kit.C.corner(root, radius)
	end
	local back = Kit.box(root, { name = "Tones", color = Color3.new(1, 1, 1) })
	local gradient = Instance.new("UIGradient")
	gradient.Rotation = 90
	gradient.Color = tones(siteId)
	gradient.Parent = back
	local picture = Instance.new("ImageLabel")
	picture.Name = "Picture"
	picture.BackgroundTransparency = 1
	picture.Size = UDim2.fromScale(1, 1)
	picture.ScaleType = Enum.ScaleType.Crop
	picture.ZIndex = 2
	picture.Image = PaintIds.places[siteId] or ""
	picture.Parent = root
	root.Parent = parent
	return root
end

-- Loads all pictures ahead, so that the star map opens complete. Yields.
function PlaceArt.preload()
	local images: { any } = {}
	for _, image in PaintIds.places do
		table.insert(images, image)
	end
	if #images > 0 then
		ContentProvider:PreloadAsync(images)
	end
end

return PlaceArt
