--!strict
-- One alien in a row or grid of the book and the backpack: picture, name, marks, no box. A warm line above it = chosen.
-- Everything else about the alien stands in AlienPane.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)

local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Kit = require(script.Parent.Kit)
local Thumb = require(script.Parent.Thumb)

local RADIUS = Kit.Radius.card
local PICTURE = 72

local AlienCard = {}

AlienCard.SIZE = Vector2.new(104, 130) -- units

export type Look = {
	alien: Types.AlienDef,
	known: boolean,
	shiny: boolean?,
	variant: boolean?,
	text: string,
	corner: string?, -- top right, for example "×12" or "Big"
	cornerColor: Color3?,
	price: string?,
	follows: boolean?, -- walks with the player
	selected: boolean,
}
export type Card = { button: TextButton, show: (look: Look) -> (), setSelected: (on: boolean) -> (), setSize: (size: Vector2) -> () }

function AlienCard.new(parent: Instance, onPick: () -> ()): Card
	local button = Instance.new("TextButton")
	button.Name = "Alien"
	button.Text = ""
	button.AutoButtonColor = false
	button.BorderSizePixel = 0
	button.Size = UDim2.fromOffset(AlienCard.SIZE.X, AlienCard.SIZE.Y)
	button.BackgroundColor3 = Kit.Color.textHi
	button.BackgroundTransparency = 1
	local line = Kit.box(button, {
		name = "Chosen",
		size = UDim2.new(1, -12, 0, 2),
		position = UDim2.fromScale(0.5, 0),
		anchor = Vector2.new(0.5, 0),
		color = Kit.Color.gold,
	})
	Kit.focusRing(button, RADIUS)

	local thumb = Thumb.new(button, PICTURE)
	thumb.root.AnchorPoint = Vector2.new(0.5, 0)
	thumb.root.Position = UDim2.new(0.5, 0, 0, 7)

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
		radius = Kit.Radius.round,
		z = 3,
	})
	local spark = Kit.glyph(shiny, "Icon", Kit.iconGlyph("star"), 20)
	spark.AnchorPoint = Vector2.new(0.5, 0.5)
	spark.Position = UDim2.fromScale(0.5, 0.5)
	spark.TextColor3 = Kit.Color.ink

	local label = Kit.text(button, {
		name = "Text",
		size = 18,
		box = UDim2.new(1, -8, 0, 22),
		position = UDim2.new(0.5, 0, 0, 7 + PICTURE + 2),
		anchor = Vector2.new(0.5, 0),
	})
	label.TextWrapped = false
	local price = Kit.text(button, {
		name = "Price",
		size = 17,
		position = UDim2.new(0.5, 0, 1, -4),
		anchor = Vector2.new(0.5, 1),
	})

	local selected = false
	local over = false
	local function paint()
		line.Visible = selected
		button.BackgroundTransparency = if over and not selected then 0.94 else 1
	end
	button.MouseEnter:Connect(function()
		over = true
		paint()
	end)
	button.MouseLeave:Connect(function()
		over = false
		paint()
	end)

	button.Activated:Connect(function()
		AudioController.play("ui.click")
		onPick()
	end)
	-- With a gamepad the picture beside the list follows the focus.
	button.SelectionGained:Connect(onPick)
	button.Parent = parent

	return {
		button = button,
		-- A smaller card gets a smaller picture.
		setSize = function(size: Vector2)
			button.Size = UDim2.fromOffset(size.X, size.Y)
			local picture = math.min(size.X - 16, size.Y - 36)
			thumb.root.Size = UDim2.fromOffset(picture, picture)
			label.Position = UDim2.new(0.5, 0, 0, 7 + picture + 2)
		end,
		setSelected = function(on: boolean)
			selected = on
			paint()
		end,
		show = function(look: Look)
			selected = look.selected
			thumb.show(look.alien, look.known, look.shiny, look.variant)
			label.Text = look.text
			label.TextColor3 = if look.known then Kit.Color.textHi else Kit.Color.textMid
			corner.Text = look.corner or ""
			corner.TextColor3 = look.cornerColor or Kit.Color.textHi
			follow.root.Visible = look.follows == true
			shiny.Visible = look.shiny == true
			price.Text = look.price or ""
			paint()
		end,
	}
end

return AlienCard
