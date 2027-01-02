--!strict
-- The way of the sun over the top of the screen: the solid part is the day, the dotted part the night, the warm part is
-- over. Needs no number. First in the stack at the top; the weather stands below it while there is one.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Conditions = require(Shared.Config.Conditions)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)

local State = require(script.Parent.Parent.State)
local Kit = require(script.Parent.Kit)

local PIECES = 36
local WIDTH, SMALL_WIDTH = 236, 176
local HEIGHT, SMALL_HEIGHT = 24, 16 -- of the curve
local DOT = 10
local NIGHT_FROM = Conditions.dayLength / Conditions.cycleLength

local DayArc = {}

-- A flat parabola: x and y as shares, y downwards.
local function curve(share: number): Vector2
	return Vector2.new(share, (2 * share - 1) ^ 2)
end

function DayArc.start()
	local root = Kit.box(Kit.topStack(), { name = "Day", order = -5 })
	root.Visible = false
	local pieces: { Frame } = {}
	for index = 1, PIECES do
		pieces[index] = Kit.box(root, { name = "Piece", anchor = Vector2.new(0.5, 0.5), color = Kit.Color.textHi })
	end
	local sun = Kit.box(root, { name = "Sun", size = UDim2.fromOffset(DOT, DOT), anchor = Vector2.new(0.5, 0.5), color = Kit.Color.gold, radius = Kit.Radius.round, z = 2 })
	local weather = Kit.text(Kit.topStack(), { name = "Weather", size = Kit.TextSize.body, order = -4 })
	weather.Visible = false

	local size = Vector2.zero
	Kit.onLayout(function()
		local small = Kit.isSmall()
		size = Vector2.new(if small then SMALL_WIDTH else WIDTH, if small then SMALL_HEIGHT else HEIGHT)
		root.Size = UDim2.fromOffset(size.X, size.Y + DOT)
		for index, piece in pieces do
			local from, to = curve((index - 1) / PIECES) * size, curve(index / PIECES) * size
			local night = (index - 0.5) / PIECES >= NIGHT_FROM
			local way, middle = to - from, (from + to) / 2
			piece.Size = if night then UDim2.fromOffset(2, 2) else UDim2.fromOffset(way.Magnitude + 0.6, 1.5)
			piece.Rotation = if night then 0 else math.deg(math.atan2(way.Y, way.X))
			piece.Position = UDim2.fromOffset(middle.X, middle.Y + DOT / 2)
		end
	end)

	local function draw()
		root.Visible = State.isReady() and State.getConditions() ~= nil and not State.isInSpace()
		local id, left = State.getWeather()
		weather.Visible = root.Visible and id ~= nil
		if not root.Visible then
			return
		end
		if id then
			local def = Conditions.weather.byId[id]
			weather.Text = `{Kit.iconGlyph(id)} {def.name} {Format.time(left)}`
			weather.TextColor3 = Kit.readable(def.color)
		end
		local now = (if State.isNight() then Conditions.cycleLength else Conditions.dayLength) - State.getPhaseLeft()
		local share = math.clamp(now / Conditions.cycleLength, 0, 1)
		local at = curve(share) * size
		sun.Position = UDim2.fromOffset(at.X, at.Y + DOT / 2)
		for index, piece in pieces do
			local over = index / PIECES <= share
			piece.BackgroundColor3 = if over then Kit.Color.gold else Kit.Color.textHi
			piece.BackgroundTransparency = if over then 0 else 0.3
		end
	end
	State.changed:Connect(function(key: string)
		if key == "conditions" or key == "site" or key == "profile" then
			draw()
		end
	end)
	task.spawn(function()
		while true do
			draw()
			task.wait(1)
		end
	end)
end

return DayArc
