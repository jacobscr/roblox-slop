--!strict
-- Small card of one alien for the book and the backpack: picture, rarity symbol, one line of text, marks.
-- The selected card is raised with a bright border. Everything else about the alien stands in AlienPane.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Rarities = require(Shared.Config.Rarities)
local Types = require(Shared.Types)

local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Kit = require(script.Parent.Kit)
local Thumb = require(script.Parent.Thumb)

local C = Kit.C
local RADIUS = UDim.new(0, 14)
local PICTURE = 72
local MARK = 26
local STARS = 3

local AlienCard = {}

AlienCard.SIZE = Vector2.new(104, 122) -- units

export type Look = {
	alien: Types.AlienDef,
	known: boolean,
	shiny: boolean?,
	variant: boolean?,
	text: string,
	corner: string?, -- top right, for example "×12" or "Big"
	cornerColor: Color3?,
	stars: number?, -- 0 to 3; nil hides the row
	price: string?, -- shown in place of the stars
	follows: boolean?, -- walks with the player
	selected: boolean,
}
export type Card = { button: TextButton, show: (look: Look) -> (), setSelected: (on: boolean) -> () }

function AlienCard.new(parent: Instance, onPick: () -> ()): Card
	local button = Instance.new("TextButton")
	button.Name = "Alien"
	button.Text = ""
	button.AutoButtonColor = false
	button.BorderSizePixel = 0
	button.Size = UDim2.fromOffset(AlienCard.SIZE.X, AlienCard.SIZE.Y)
	button.BackgroundColor3 = Kit.Theme.Palette.duskRaised
	C.corner(button, RADIUS)
	local border = C.outline(button, 3)
	Kit.focusRing(button, RADIUS)

	local thumb = Thumb.new(button, PICTURE)
	thumb.root.AnchorPoint = Vector2.new(0.5, 0)
	thumb.root.Position = UDim2.new(0.5, 0, 0, 7)

	local rarity = Kit.rarityMark(button, MARK)
	rarity.root.Position = UDim2.fromOffset(5, 5)
	rarity.root.ZIndex = 3

	local corner = Kit.text(button, {
		name = "Corner",
		size = 17,
		position = UDim2.new(1, -7, 0, 5),
		anchor = Vector2.new(1, 0),
		z = 3,
	})
	local follow = Kit.badge(button, "Follows", 24)
	follow.set("heart", Kit.Color.curious)
	follow.root.AnchorPoint = Vector2.new(1, 1)
	follow.root.Position = UDim2.new(0.5, PICTURE / 2 + 6, 0, 7 + PICTURE)
	follow.root.ZIndex = 3

	-- Shiny ones must stand out in the grid, not only once they are picked.
	local shiny = Kit.box(button, {
		name = "Shiny",
		size = UDim2.fromOffset(26, 26),
		position = UDim2.new(0.5, -PICTURE / 2 - 6, 0, 7 + PICTURE),
		anchor = Vector2.new(0, 1),
		color = Kit.Color.shiny,
		radius = UDim.new(0.5, 0),
		stroke = 2.5,
		z = 3,
	})
	local spark = Kit.glyph(shiny, "Icon", "✨", 22)
	spark.AnchorPoint = Vector2.new(0.5, 0.5)
	spark.Position = UDim2.fromScale(0.5, 0.5)

	local label = Kit.text(button, {
		name = "Text",
		size = 18,
		box = UDim2.new(1, -8, 0, 22),
		position = UDim2.new(0.5, 0, 0, 7 + PICTURE + 2),
		anchor = Vector2.new(0.5, 0),
	})
	label.TextWrapped = false
	local starRow = Kit.box(button, {
		name = "Stars",
		size = UDim2.new(1, 0, 0, 18),
		position = UDim2.new(0, 0, 1, -21),
	})
	C.list(starRow, Enum.FillDirection.Horizontal, 2)
	local stars: { TextLabel } = {}
	for index = 1, STARS do
		stars[index] = Kit.glyph(starRow, "Star" .. index, Kit.iconGlyph("star"), 18, index)
	end

	local price = Kit.text(button, {
		name = "Price",
		size = 17,
		position = UDim2.new(0.5, 0, 1, -4),
		anchor = Vector2.new(0.5, 1),
	})

	local selected = false
	local color = Kit.Color.ink
	local function paint()
		button.BackgroundColor3 = if selected then Kit.Theme.Palette.duskRaisedHi else Kit.Theme.Palette.duskRaised
		border.Color = if selected then Color3.new(1, 1, 1) else color
		border.Thickness = if selected then 4 else 3
	end

	button.Activated:Connect(function()
		AudioController.play("ui.click")
		onPick()
	end)
	-- With a gamepad the picture beside the list follows the focus.
	button.SelectionGained:Connect(onPick)
	button.Parent = parent

	return {
		button = button,
		setSelected = function(on: boolean)
			selected = on
			paint()
		end,
		show = function(look: Look)
			local def = Rarities.byId[look.alien.rarity]
			selected = look.selected
			color = if look.shiny
				then Kit.Color.shiny
				elseif look.known then def.color:Lerp(Kit.Color.ink, 0.25) else Kit.Theme.Palette.line
			thumb.show(look.alien, look.known, look.shiny, look.variant, true)
			rarity.set(look.alien.rarity)
			label.Text = look.text
			label.TextColor3 = if look.known then Kit.Color.textHi else Kit.Color.textMid
			corner.Text = look.corner or ""
			corner.TextColor3 = look.cornerColor or Kit.Color.textHi
			follow.root.Visible = look.follows == true
			shiny.Visible = look.shiny == true
			price.Text = look.price or ""
			local count = look.stars
			starRow.Visible = count ~= nil
			for index, star in stars do
				local reached = count ~= nil and index <= count
				star.TextTransparency = if reached then 0 else 0.7
			end
			paint()
		end,
	}
end

return AlienCard
