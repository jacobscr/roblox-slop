--!strict
-- Draws the light sign of a species: a line over a 3 x 3 grid of lights. Lit = the player knows it, dark = not yet.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local LightSigns = require(ReplicatedStorage.StarPals.Shared.Config.LightSigns)
local Kit = require(script.Parent.Kit)

local DARK = 0.72 -- transparency of a sign that is not known

local SignView = {}

export type View = { root: Frame, show: (alienId: string, lit: boolean) -> () }

-- size in units (or pixels of a SurfaceGui). The sign is square.
function SignView.new(parent: Instance, size: number): View
	local root = Kit.box(parent, { name = "Sign", size = UDim2.fromOffset(size, size) })
	local thick = math.max(2, size * 0.07)
	local dot = math.max(5, size * 0.17)
	local shown = ""

	local function at(node: number): Vector2
		return Vector2.new(0.16 + (node - 1) % 3 * 0.34, 0.16 + math.floor((node - 1) / 3) * 0.34) * size
	end
	local function piece(name: string, middle: Vector2, box: Vector2, color: Color3, alpha: number, z: number): Frame
		local frame = Kit.box(root, {
			name = name,
			size = UDim2.fromOffset(box.X, box.Y),
			position = UDim2.fromOffset(middle.X, middle.Y),
			anchor = Vector2.new(0.5, 0.5),
			color = color,
			radius = Kit.Radius.round,
			z = z,
		})
		frame.BackgroundTransparency = alpha
		return frame
	end

	return {
		root = root,
		show = function(alienId: string, lit: boolean)
			local key = `{alienId}:{lit}`
			if key == shown then
				return
			end
			shown = key
			for _, child in root:GetChildren() do
				if child:IsA("Frame") then
					child:Destroy()
				end
			end
			local code = LightSigns.codes[alienId]
			if code == nil then
				return
			end
			local color = if lit then Kit.Color.gold else Kit.Color.textMid
			local alpha = if lit then 0 else DARK
			local last: Vector2? = nil
			for index = 1, #code do
				local here = at(tonumber(string.sub(code, index, index)) :: number)
				if last then
					local way = here - last
					local line = piece("Line", (here + last) / 2, Vector2.new(way.Magnitude, thick), color, alpha, 1)
					line.Rotation = math.deg(math.atan2(way.Y, way.X))
				end
				piece("Light", here, Vector2.new(dot, dot), if lit then Kit.Color.textHi else color, alpha, 2)
				last = here
			end
		end,
	}
end

return SignView
