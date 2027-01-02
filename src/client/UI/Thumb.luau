--!strict
-- Small picture of a species for lists: the real alien as a still, or a quiet "?" while it is unknown.
-- A thumb only rebuilds when it has to show something else; Portrait keeps the finished models for the next one.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)

local Kit = require(script.Parent.Kit)
local Portrait = require(script.Parent.Portrait)

export type Thumb = {
	root: Frame,
	show: (alien: Types.AlienDef, known: boolean, shiny: boolean?, variant: boolean?) -> (),
}

local UNKNOWN = "?"

local Thumb = {}

function Thumb.new(parent: Instance, size: number, order: number?): Thumb
	local root = Kit.box(parent, {
		name = "Thumb",
		size = UDim2.fromOffset(size, size),
		order = order,
	})
	local picture = Kit.box(root, {
		name = "Picture",
		size = UDim2.fromScale(0.94, 0.94),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
	})
	local portrait = Portrait.new(picture)
	local question = Kit.glyph(root, "Unknown", Kit.iconGlyph("unknown"), size * 0.6)
	question.AnchorPoint = Vector2.new(0.5, 0.5)
	question.Position = UDim2.fromScale(0.5, 0.5)
	question.TextColor3 = Kit.Color.textLow
	question.Visible = false
	local shown = ""

	return {
		root = root,
		show = function(alien: Types.AlienDef, known: boolean, shiny: boolean?, variant: boolean?)
			local key = if known then `{alien.id}:{shiny == true}:{variant == true}` else UNKNOWN
			if key == shown then
				return
			end
			shown = key
			if known then
				local caught: Types.CaughtAlien = { u = "", a = alien.id, z = "normal", sh = shiny, wv = variant, t = 0 }
				task.spawn(portrait.show, caught, true)
			end
			picture.Visible = known
			question.Visible = not known
		end,
	}
end

return Thumb
