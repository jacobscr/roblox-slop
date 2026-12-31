--!strict
-- Small picture of a species for lists: the real alien as a still, or a dark face with "?" while it is unknown.
-- A thumb only rebuilds when it has to show something else; Portrait keeps the finished models for the next one.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)

local Face = require(script.Parent.Face)
local Kit = require(script.Parent.Kit)
local Portrait = require(script.Parent.Portrait)

export type Thumb = {
	root: Frame,
	-- shape = an unknown species shows as its own dark shape instead of the "?" face.
	show: (alien: Types.AlienDef, known: boolean, shiny: boolean?, variant: boolean?, shape: boolean?) -> (),
}

local UNKNOWN = "?"

local Thumb = {}

function Thumb.new(parent: Instance, size: number, order: number?): Thumb
	local root = Kit.box(parent, {
		name = "Thumb",
		size = UDim2.fromOffset(size, size),
		order = order,
		color = Kit.Color.sunken,
		radius = UDim.new(0.26, 0),
	})
	local picture = Kit.box(root, {
		name = "Picture",
		size = UDim2.fromScale(0.94, 0.94),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
	})
	local portrait = Portrait.new(picture)
	local face: Face.Face? = nil
	local shown = ""

	local function buildFace()
		local mark = Face.new(root, size * 0.84) -- a new face shows "?"
		mark.setColors(Kit.Theme.Palette.line, Kit.Theme.Palette.line) -- light enough for the dark plate
		mark.root.AnchorPoint = Vector2.new(0.5, 0.5)
		mark.root.Position = UDim2.fromScale(0.5, 0.5)
		face = mark
	end

	return {
		root = root,
		show = function(alien: Types.AlienDef, known: boolean, shiny: boolean?, variant: boolean?, shape: boolean?)
			local picturesIt = known or shape == true
			local key = if known then `{alien.id}:{shiny == true}:{variant == true}` elseif shape then `{alien.id}:?` else UNKNOWN
			if key == shown then
				return
			end
			shown = key
			root.BackgroundColor3 = if known or not shape then Kit.Color.sunken else Kit.Theme.Palette.line
			portrait.setDark(not known, 0)
			if picturesIt then
				local caught: Types.CaughtAlien = { u = "", a = alien.id, z = "normal", sh = shiny, wv = variant, t = 0 }
				task.spawn(portrait.show, caught, true)
			elseif face == nil then
				buildFace()
			end
			picture.Visible = picturesIt
			if face then
				face.root.Visible = not picturesIt
			end
		end,
	}
end

return Thumb
