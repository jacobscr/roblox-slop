--!strict
-- The sign for an animal nobody has seen yet: its footprint on a disc, and "?" while not even the rarity is known.
-- In the trust ring, because the species stays secret until it is caught, and for species never caught.
-- No face on purpose. The mood shows as the colour of the rim; the word and the symbol stand beside it in CatchHud.
-- Only properties change after building.

local Kit = require(script.Parent.Kit)

export type Mood = "happy" | "curious" | "warning" | "shy" | "peek" | "unknown"
export type Face = {
	root: Frame,
	setMood: (mood: Mood) -> (),
	setColors: (mark: Color3, disc: Color3) -> (),
}

local Face = {}

local RIMS: { [string]: Color3 } = {
	happy = Kit.Color.line,
	curious = Kit.Color.curious,
	warning = Kit.Color.warning,
	shy = Kit.Color.shy,
	peek = Kit.Color.shy, -- looks out without meaning it
	unknown = Kit.Color.line,
}
-- One broad pad and three long toes: x, y, width and height as shares of the disc, and the turn in degrees.
local PRINT = {
	{ name = "Pad", x = 0.5, y = 0.65, width = 0.4, height = 0.3, turn = 0 },
	{ name = "ToeLeft", x = 0.27, y = 0.4, width = 0.15, height = 0.27, turn = -28 },
	{ name = "ToeMiddle", x = 0.5, y = 0.29, width = 0.16, height = 0.3, turn = 0 },
	{ name = "ToeRight", x = 0.73, y = 0.4, width = 0.15, height = 0.27, turn = 28 },
}

function Face.new(parent: Instance, size: number, order: number?): Face
	local root = Kit.box(parent, { name = "Face", size = UDim2.fromOffset(size, size), order = order })
	local disc = Kit.box(root, {
		name = "Disc",
		size = UDim2.fromScale(0.94, 0.94),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
		color = Kit.Color.sunken,
		radius = Kit.Radius.round,
	})
	local rim = Kit.C.outline(disc, math.max(1.5, size * 0.04), Kit.Color.line)
	local pieces: { Frame } = {}
	for _, spec in PRINT do
		local piece = Kit.box(disc, {
			name = spec.name,
			size = UDim2.fromScale(spec.width, spec.height),
			position = UDim2.fromScale(spec.x, spec.y),
			anchor = Vector2.new(0.5, 0.5),
			color = Kit.Color.textHi,
			radius = Kit.Radius.round,
			z = 2,
		})
		piece.Rotation = spec.turn
		table.insert(pieces, piece)
	end
	local question = Kit.text(disc, { name = "Unknown", text = "?", size = size * 0.56, box = UDim2.fromScale(1, 1), z = 2 })

	local function setMood(mood: Mood)
		local unknown = mood == "unknown"
		for _, piece in pieces do
			piece.Visible = not unknown
		end
		question.Visible = unknown
		rim.Color = RIMS[mood]
	end

	setMood("unknown")
	return {
		root = root,
		setMood = setMood,
		setColors = function(mark: Color3, surface: Color3)
			disc.BackgroundColor3 = surface
			question.TextColor3 = mark
			for _, piece in pieces do
				piece.BackgroundColor3 = mark
			end
		end,
	}
end

return Face
