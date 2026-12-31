--!strict
-- A flat little alien face made of a few frames. Used in the trust ring, the lists and for Pip.
-- Only properties change after building.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Kit = require(script.Parent.Kit)

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)

export type Mood = "happy" | "curious" | "warning" | "shy" | "unknown"
export type Face = {
	root: Frame,
	setMood: (mood: Mood) -> (),
	setColors: (body: Color3, detail: Color3) -> (),
	setLook: (look: Types.Look, known: boolean) -> (), -- unknown species become a dark shape with "?"
}

local Face = {}

local WHITE = Color3.new(1, 1, 1)
local BLUSH = Color3.fromRGB(255, 120, 150)
local SHADOW = Color3.fromRGB(34, 30, 52)
local PILL = UDim.new(0.5, 0)

-- eye: share of the normal height. The mouth is a letter, turned by `turn` degrees.
type Pose = { eye: number, pupil: number, mouth: string, turn: number, blush: boolean }
local POSES: { [string]: Pose } = {
	happy = { eye = 1, pupil = 0.62, mouth = ")", turn = 90, blush = false },
	curious = { eye = 1.1, pupil = 0.72, mouth = ")", turn = 90, blush = true },
	warning = { eye = 1.35, pupil = 0.36, mouth = "o", turn = 0, blush = false },
	shy = { eye = 0.16, pupil = 0, mouth = "~", turn = 0, blush = true },
	unknown = { eye = 0, pupil = 0, mouth = "?", turn = 0, blush = false },
}

local function disc(parent: Instance, name: string, x: number, y: number, width: number, height: number, color: Color3, z: number): Frame
	return Kit.box(parent, {
		name = name,
		size = UDim2.fromScale(width, height),
		position = UDim2.fromScale(x, y),
		anchor = Vector2.new(0.5, 0.5),
		color = color,
		radius = PILL,
		z = z,
	})
end

function Face.new(parent: Instance, size: number, order: number?): Face
	local root = Kit.box(parent, { name = "Face", size = UDim2.fromOffset(size, size), order = order })
	local outline = math.max(1.5, size * 0.045)
	local ears: { Frame } = {}
	for _, side in { -1, 1 } do
		local ear = disc(root, "Ear", 0.5 + side * 0.3, 0.18, 0.26, 0.26, WHITE, 1)
		Kit.C.outline(ear, outline)
		table.insert(ears, ear)
	end
	local body = disc(root, "Body", 0.5, 0.54, 0.92, 0.88, WHITE, 2)
	Kit.C.outline(body, outline)

	local whites: { Frame } = {}
	local pupils: { Frame } = {}
	local cheeks: { Frame } = {}
	for _, side in { -1, 1 } do
		local white = disc(body, "Eye", 0.5 + side * 0.2, 0.42, 0.28, 0.3, WHITE, 3)
		local pupil = disc(white, "Pupil", 0.5, 0.52, 0.62, 0.62, SHADOW, 4)
		disc(pupil, "Glint", 0.34, 0.3, 0.36, 0.36, WHITE, 5)
		table.insert(whites, white)
		table.insert(pupils, pupil)
		table.insert(cheeks, disc(body, "Cheek", 0.5 + side * 0.34, 0.64, 0.16, 0.1, BLUSH, 3))
	end

	local mouth = Instance.new("TextLabel")
	mouth.Name = "Mouth"
	mouth.BackgroundTransparency = 1
	mouth.AnchorPoint = Vector2.new(0.5, 0.5)
	mouth.FontFace = Kit.Theme.Fonts.display
	mouth.ZIndex = 4
	mouth.Parent = body

	local function setMood(mood: Mood)
		local pose = POSES[mood]
		local unknown = mood == "unknown"
		for index, white in whites do
			white.Visible = not unknown
			white.Size = UDim2.fromScale(0.28, 0.3 * pose.eye)
			white.BackgroundColor3 = if pose.pupil > 0 then WHITE else SHADOW
			pupils[index].Visible = pose.pupil > 0
			pupils[index].Size = UDim2.fromScale(pose.pupil, pose.pupil)
			cheeks[index].Visible = pose.blush
		end
		mouth.Text = pose.mouth
		mouth.Rotation = pose.turn
		mouth.TextSize = size * (if unknown then 0.56 else 0.26)
		mouth.TextColor3 = if unknown then WHITE else SHADOW
		mouth.Size = UDim2.fromOffset(size * 0.6, size * 0.6)
		mouth.Position = UDim2.fromScale(0.5, if unknown then 0.5 else 0.72)
	end

	local function setColors(bodyColor: Color3, detail: Color3)
		body.BackgroundColor3 = bodyColor
		for _, ear in ears do
			ear.BackgroundColor3 = detail
		end
	end

	setMood("happy")
	return {
		root = root,
		setMood = setMood,
		setColors = setColors,
		setLook = function(look: Types.Look, known: boolean)
			if known then
				setColors(look.primary, look.accent)
			else
				setColors(SHADOW, SHADOW)
			end
			setMood(if known then "happy" else "unknown")
		end,
	}
end

return Face
