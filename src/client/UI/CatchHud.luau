--!strict
-- Catch display at the bottom centre: trust ring around a footprint, one big word, mood, name and time left.
-- It stays below the alien. Everything is built once; during a catch only properties change.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Strings = require(Shared.Config.Strings)
local Rarities = require(Shared.Config.Rarities)

local CatchController = require(script.Parent.Parent.Controllers.CatchController)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local FlightController = require(script.Parent.Parent.Controllers.FlightController)
local CatchButton = require(script.Parent.CatchButton)
local CatchView = require(script.Parent.CatchView)
local Face = require(script.Parent.Face)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)

local C = Kit.C
local PILL = Kit.Radius.round

local PANEL = Vector2.new(284, 100)
local RING = 88 -- outer diameter
local RING_WIDTH = 10
local BAR_WIDTH = 142
local MAX_CALM = 4 -- dots for the scares it still takes
local LOW_TIME = 0.25 -- the last quarter turns red
local TEXT_X = 104

local READY_WIDTH = 270
local READY_TEXT = 200
local NUMBERS_HEIGHT = 58 -- units: panel of FlightHud

-- Mood = colour + symbol + word.
type MoodLook = { color: Color3, symbol: string, word: string }
local MOODS: { [string]: MoodLook } = {
	curious = { color = Kit.Color.curious, symbol = "heart", word = "catch.curious" },
	warning = { color = Kit.Color.warning, symbol = "!", word = "catch.careful" },
	shy = { color = Kit.Color.shy, symbol = "z", word = "catch.shy" },
	peek = { color = Kit.Color.shy, symbol = "z", word = "catch.peek" },
}

local CatchHud = {}

-- Studio screenshots only; start() fills it in.
CatchHud.setPreviewProgress = function(_value: number) end

type Ring = { setProgress: (value: number) -> (), setColor: (color: Color3) -> () }

-- Two half circles, each cut off by its own clip frame. A hard step in the stroke's transparency turns with
-- the progress, so filling the ring only changes two rotations.
local function newRing(parent: Frame): Ring
	local inner = RING - RING_WIDTH * 2
	local track = Kit.box(parent, {
		name = "Track",
		size = UDim2.fromOffset(inner, inner),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
		radius = PILL,
	})
	C.outline(track, RING_WIDTH, Kit.Color.sunken)

	local strokes: { UIStroke } = {}
	local gradients: { UIGradient } = {}
	for index = 1, 2 do -- 1 = right half (0 to 50 %), 2 = left half (50 to 100 %)
		local clip = Kit.box(parent, {
			name = if index == 1 then "Right" else "Left",
			size = UDim2.fromScale(0.5, 1),
			position = UDim2.fromScale(if index == 1 then 0.5 else 0, 0),
			z = 2,
		})
		clip.ClipsDescendants = true
		local circle = Kit.box(clip, {
			name = "Arc",
			size = UDim2.fromOffset(inner, inner),
			position = UDim2.fromScale(if index == 1 then 0 else 1, 0.5),
			anchor = Vector2.new(0.5, 0.5),
			radius = PILL,
		})
		local stroke = C.outline(circle, RING_WIDTH, Kit.Color.calm)
		local gradient = Instance.new("UIGradient")
		gradient.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0),
			NumberSequenceKeypoint.new(0.499, 0),
			NumberSequenceKeypoint.new(0.501, 1),
			NumberSequenceKeypoint.new(1, 1),
		})
		gradient.Parent = stroke
		table.insert(strokes, stroke)
		table.insert(gradients, gradient)
	end

	return {
		setProgress = function(value: number)
			local degrees = math.clamp(value, 0, 1) * 360
			gradients[1].Rotation = math.min(degrees, 180)
			gradients[2].Rotation = math.max(degrees, 180)
			strokes[2].Enabled = degrees > 180 -- at exactly half its hard edge would show as a line
		end,
		setColor = function(color: Color3)
			for _, stroke in strokes do
				stroke.Color = color
			end
		end,
	}
end

-- Pale dial with two hands, so the time bar is not mistaken for a second trust display.
local function newClock(parent: Frame, position: UDim2)
	local dial = Kit.box(parent, {
		name = "Clock",
		size = UDim2.fromOffset(15, 15),
		position = position,
		anchor = Vector2.new(0, 0.5),
		color = Kit.Color.textHi,
		radius = PILL,
		stroke = 1.5,
	})
	for name, size in { Minute = UDim2.fromOffset(2, 6), Hour = UDim2.fromOffset(5, 2) } :: { [string]: UDim2 } do
		Kit.box(dial, {
			name = name,
			size = size,
			position = UDim2.fromScale(0.5, 0.5),
			anchor = if name == "Minute" then Vector2.new(0.5, 1) else Vector2.new(0, 0.5),
			color = Kit.Color.ink,
		})
	end
end

function CatchHud.start()
	local gui = Kit.screen("Catch", Kit.Order.catch)

	-- Panel during a catch ----------------------------------------------------
	local panel = Kit.box(gui, {
		name = "CatchPanel",
		size = UDim2.fromOffset(PANEL.X, PANEL.Y),
		anchor = Vector2.new(0.5, 1),
	})
	panel.Visible = false
	Kit.fit(panel)
	Kit.onLayout(function()
		panel.Position = UDim2.new(0.5, 0, 1, if Kit.isSmall() then -8 else -14)
	end)
	local plate = Kit.box(panel, {
		name = "Plate",
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
		color = Kit.Color.dusk,
		radius = Kit.Radius.panel,
	})
	Kit.glass(plate, 0.15)
	local border = C.outline(plate, 2, Kit.Color.line)
	local motion = Kit.motionScale(plate)

	local ringFrame = Kit.box(plate, {
		name = "Ring",
		size = UDim2.fromOffset(RING, RING),
		position = UDim2.new(0, 6, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
	})
	local ring = newRing(ringFrame)
	local face = Face.new(ringFrame, 58)
	face.root.AnchorPoint = Vector2.new(0.5, 0.5)
	face.root.Position = UDim2.fromScale(0.5, 0.5)
	face.root.ZIndex = 3

	local hint = Kit.text(plate, {
		name = "Hint",
		size = Kit.TextSize.hint,
		align = Enum.TextXAlignment.Left,
		box = UDim2.fromOffset(172, 42),
		position = UDim2.fromOffset(TEXT_X, 14),
	})
	local moodRow = Kit.box(plate, { name = "Mood", size = UDim2.fromOffset(172, 20), position = UDim2.fromOffset(TEXT_X, 54) })
	C.list(moodRow, Enum.FillDirection.Horizontal, 5, Enum.HorizontalAlignment.Left)
	local moodSymbol = Kit.badge(moodRow, "Symbol", 20, 1)
	local moodWord = Kit.text(moodRow, { name = "Word", size = Kit.TextSize.body, order = 2 })

	-- One dot per scare that it still takes, at the end of the mood row.
	local calmRow = Kit.box(plate, {
		name = "Calm",
		size = UDim2.fromOffset(MAX_CALM * 14, 20),
		position = UDim2.fromOffset(TEXT_X + 172, 54),
		anchor = Vector2.new(1, 0),
	})
	C.list(calmRow, Enum.FillDirection.Horizontal, 4, Enum.HorizontalAlignment.Right)
	local calmDots: { Frame } = {}
	for index = 1, MAX_CALM do
		calmDots[index] = Kit.box(calmRow, {
			name = "Scare" .. index,
			size = UDim2.fromOffset(10, 10),
			order = index,
			radius = PILL,
			stroke = 1.5,
		})
	end

	local timeRow = Kit.box(plate, { name = "Time", size = UDim2.fromOffset(172, 16), position = UDim2.fromOffset(TEXT_X, 78) })
	newClock(timeRow, UDim2.new(0, 2, 0.5, 0))
	local bar = Kit.box(timeRow, {
		name = "TimeLeft",
		size = UDim2.fromOffset(BAR_WIDTH, 8),
		position = UDim2.new(0, 24, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
		color = Kit.Color.sunken,
		radius = PILL,
	})
	local fill = Kit.box(bar, { name = "Fill", color = Kit.Color.calm, radius = PILL })

	-- Tags on the upper edge: who it is on the left, key for "Back" on the right.
	local who, whoName = Kit.tag(plate, "Who", Kit.Color.calm, 0)
	who.Position = UDim2.fromOffset(TEXT_X, -14)
	who.ZIndex = 4
	local backTag = Kit.box(plate, {
		name = "BackHint",
		size = UDim2.fromOffset(0, 28),
		position = UDim2.new(1, -10, 0, -15),
		anchor = Vector2.new(1, 0),
		color = Kit.Color.ink,
		radius = Kit.Radius.chip,
		stroke = 1.5,
		strokeColor = Kit.Color.line,
		z = 4,
	})
	backTag.AutomaticSize = Enum.AutomaticSize.X
	C.pad(backTag, 0, 10, 0, 6)
	C.list(backTag, Enum.FillDirection.Horizontal, 5)
	local backKey = Kit.keyCap(backTag, 20, 1)
	Kit.text(backTag, { name = "Word", text = Strings.get("catch.cancel"), size = Kit.TextSize.small, order = 2 })

	-- Pill while standing at a spot: key + "Lure", or why it does not work --------
	local ready = Kit.box(gui, {
		name = "ReadyHint",
		size = UDim2.fromOffset(0, 46),
		position = UDim2.new(0.5, 0, 1, -14),
		anchor = Vector2.new(0.5, 1),
		color = Kit.Color.dusk,
		radius = Kit.Radius.chip,
	})
	local readyBorder = C.outline(ready, 2)
	ready.AutomaticSize = Enum.AutomaticSize.XY
	ready.Visible = false
	Kit.fit(ready)
	C.pad(ready, 7, 18, 7, 12)
	C.list(ready, Enum.FillDirection.Horizontal, 8)
	local readyKey = Kit.keyCap(ready, 30, 1)
	local readyIcon = Kit.glyph(ready, "Icon", Kit.iconGlyph("pack"), 28, 2)
	local readyArrow = Kit.turningArrow(ready, 20, 1)
	local arrowPlace = readyArrow.Parent :: Frame
	local readyText = Kit.text(ready, { name = "Word", size = 24, maxWidth = READY_TEXT, order = 3 })
	local readyMotion = Kit.motionScale(readyText) -- the pill itself already has the scale of the screen

	-- Drawing -------------------------------------------------------------------
	local shownStage = ""
	local lastHint = ""
	local barTween: Tween? = nil
	local barToken = 0

	local function startBar(seconds: number?)
		if barTween then
			barTween:Cancel()
			barTween = nil
		end
		barToken += 1
		timeRow.Visible = seconds ~= nil and seconds > 0
		fill.Size = UDim2.fromScale(1, 1)
		fill.BackgroundColor3 = Kit.Color.calm
		if seconds and seconds > 0 then
			barTween = Kit.fade(fill, seconds, { Size = UDim2.fromScale(0, 1) }, Enum.EasingStyle.Linear)
			local token = barToken
			task.delay(seconds * (1 - LOW_TIME), function()
				if token == barToken then
					fill.BackgroundColor3 = Kit.Color.bad
				end
			end)
		end
	end

	local function placeReady()
		-- The numbers of the ship stand in the lowest place while flying.
		local lift = if FlightController.isActive() then (NUMBERS_HEIGHT + 10) * Kit.getScale() else 0
		ready.Position = UDim2.new(0, CatchButton.centreFor(READY_WIDTH), 1, -14 - lift)
	end

	local function drawReady(view: CatchView.View)
		local touch = InputController.kind() == "touch"
		local full = view.stage == "full"
		local seek = view.seek
		ready.Visible = not Menus.isAnyOpen() and (full or ((view.stage == "ready" or seek ~= nil) and not touch))
		placeReady()
		readyIcon.Visible = full
		arrowPlace.Visible = seek ~= nil
		readyKey.set(if full or seek then nil else InputController.hintKey("primary"))
		readyText.TextSize = if seek then 17 else 24
		if seek then -- grey: nothing to throw at from here, the arrow shows the way to the nearest ground
			readyArrow.Rotation = math.deg(seek.angle)
			readyText.Text = Strings.get(if seek.inReach then "ground.seek.near" else "ground.seek", { name = seek.title, distance = math.floor(seek.distance) })
			ready.BackgroundColor3 = Kit.Color.dusk
			readyBorder.Color = Kit.Color.line
			Kit.setOutlined(readyText, true)
			readyText.TextColor3 = Kit.Color.textMid
			return
		end
		readyText.Text = Strings.get(view.hint)
		-- The main thing to do is bright, as on phones; a full bag is only a message.
		ready.BackgroundColor3 = if full then Kit.Color.dusk else Kit.Color.gold
		readyBorder.Color = Kit.edge(ready.BackgroundColor3)
		Kit.setOutlined(readyText, full)
		if full then
			readyText.TextColor3 = Kit.Color.bad
		end
	end

	-- One line, one message: what just happened, else how it behaves, else the mood or the steps it still has to come.
	local function drawMoodRow(view: CatchView.View, look: MoodLook)
		local waiting, note = view.stage == "wait", view.note
		local symbol, color, word = look.symbol, look.color, ""
		if note then
			color = if note.good then Kit.Color.good else Kit.Color.bad
			symbol = if note.good then "+" else "!"
			word = Strings.get(note.key)
		elseif waiting then
			symbol, color = tostring(view.steps), Kit.Color.calm
			word = Strings.get(if view.steps == 1 then "catch.step" else "catch.steps")
		elseif view.stage == "greet" and view.trait then
			if view.tough then
				symbol, color = "!", Kit.Color.warning
			end
			word = Strings.get(view.trait)
		else
			word = Strings.get(look.word)
		end
		moodRow.Visible = not waiting or view.steps > 0 or note ~= nil
		moodSymbol.set(symbol, color)
		moodWord.Text = word
		moodWord.TextColor3 = color
		calmRow.Visible = view.stage == "beam" and not view.quick
		for index, dot in calmDots do
			dot.Visible = index <= view.calmMax
			dot.BackgroundColor3 = if index <= view.calmLeft then Kit.Color.good else Kit.Color.sunken
		end
	end

	local function drawCatch(view: CatchView.View)
		local waiting = view.stage == "wait"
		local look = MOODS[view.mood]
		local color = if waiting then Kit.Color.calm else look.color
		ring.setColor(color)
		border.Color = if waiting then Kit.Color.line else color
		face.setMood(if waiting then "unknown" else view.mood)

		hint.Text = Strings.get(view.hint)
		-- A long sentence gets a smaller size and the room of the mood row.
		hint.TextSize = if waiting and not view.act then Kit.TextSize.body else (if #hint.Text > 8 then 22 else Kit.TextSize.hint)
		hint.TextColor3 = if view.act then Kit.Color.gold else Kit.Color.textHi
		drawMoodRow(view, look)
		if waiting then
			ring.setProgress(view.near)
		end

		local rarity = if waiting then nil else view.rarity
		who.Visible = rarity ~= nil
		if rarity then
			whoName.Text = view.name or Strings.get("book.unknown") -- only a species from the own book has a name
			local def = Rarities.byId[rarity]
			face.setColors(if def then def.color else Kit.Color.textHi, Kit.Color.sunken)
		else
			face.setColors(Kit.Color.textMid, Kit.Color.sunken)
		end
		local cancelKey = InputController.hintKey("cancel")
		backKey.set(cancelKey)
		backTag.Visible = view.canCancel and cancelKey ~= nil

		if view.hint ~= lastHint and not waiting then
			Kit.bump(motion, 1.08)
		end
		lastHint = view.hint
	end

	local function draw(view: CatchView.View)
		local catching = CatchView.isCatching(view.stage)
		drawReady(view)
		if catching then
			drawCatch(view)
			if view.seconds or view.stage ~= shownStage then
				startBar(if view.stage == "wait" then nil else view.seconds)
				if view.stage == "greet" then
					ring.setProgress(0)
				end
			end
		elseif view.stage == "done" then
			ring.setProgress(CatchController.getProgress())
			startBar(nil)
			backTag.Visible = false
		end
		-- "done" keeps the full ring until the reveal card takes its place.
		panel.Visible = catching or (view.stage == "done" and shownStage ~= "away" and CatchController.getPhase() == "Result")
		shownStage = view.stage
	end

	CatchButton.moved:Connect(placeReady)
	CatchController.drawn:Connect(function(event: CatchController.DrawEvent)
		if event == "ready" or event == "short" then -- after a stray click the pill says how it really works
			Kit.bump(readyMotion, if event == "ready" then 1.1 else 1.06)
		end
	end)
	CatchView.changed:Connect(draw)
	CatchController.progressChanged:Connect(function(progress: number)
		ring.setProgress(progress)
	end)
	CatchController.result:Connect(function()
		panel.Visible = false
	end)
	InputController.kindChanged:Connect(function()
		draw(CatchView.get())
	end)
	Menus.changed:Connect(function()
		drawReady(CatchView.get())
	end)
	draw(CatchView.get())
	CatchHud.setPreviewProgress = ring.setProgress
end

return CatchHud
