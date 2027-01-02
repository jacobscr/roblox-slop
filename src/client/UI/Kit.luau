--!strict
-- The look of the interface, "Klare Sicht" (docs/STIL.md): light type and fine lines over the world, no boxes, one warm
-- colour for what the player can do. Owns colours, fonts, layer order, the one scale rule (docs/recherche/ui-regeln.md,
-- section 1), text, icons, key caps, buttons. Sizes are "units": phone pixels at a safe area of 730 x 334.

local ContentProvider = game:GetService("ContentProvider")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.StarPals.Shared
local LineIcons = require(Shared.Config.LineIcons)
local PaintIds = require(Shared.Config.PaintIds)
local Format = require(Shared.Logic.Format)

local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Motion = require(script.Parent.Parent.Util.Motion)
local Parts = require(script.Parent.Parts)

local rgb = Color3.fromRGB

-- Look -----------------------------------------------------------------------

local INK, LIGHT = rgb(16, 32, 39), Parts.HAIR

local Kit = {}

Kit.C = Parts

Kit.Color = {
	gold = rgb(255, 212, 138), -- the one warm colour, only for things the player can use or has reached
	goldDark = rgb(214, 160, 84),
	ink = INK, -- type on light surfaces, and the shade round light type
	line = LIGHT, -- Parts.outline draws it as a hairline
	veil = rgb(9, 20, 26), -- over the world while a window is open
	dusk = rgb(9, 20, 26),
	raised = rgb(30, 50, 58),
	sunken = rgb(52, 72, 79), -- the empty part of bars and rings
	textHi = LIGHT,
	textMid = rgb(190, 200, 198),
	textLow = rgb(140, 154, 154),
	good = rgb(168, 220, 152),
	bad = rgb(255, 158, 132),
	-- Moods of an alien. AlienPresenter shows them above the alien and should use the same colours.
	curious = rgb(168, 220, 152),
	warning = rgb(255, 176, 104),
	shy = rgb(150, 204, 244),
	calm = rgb(186, 196, 198),
	shiny = rgb(255, 240, 180),
	variant = rgb(150, 216, 232),
	gate = rgb(150, 200, 226), -- ways between the places
	danger = rgb(190, 72, 54),
	medalGold = rgb(236, 196, 104),
	medalSilver = rgb(206, 212, 216),
	medalBronze = rgb(208, 146, 102),
}

local SANS = "rbxasset://fonts/families/SourceSansPro.json"
Kit.Font = {
	title = Font.new("rbxasset://fonts/families/JosefinSans.json", Enum.FontWeight.SemiBold), -- names of places, aliens, windows
	strong = Font.new(SANS, Enum.FontWeight.SemiBold),
	body = Font.new(SANS, Enum.FontWeight.Regular),
}

-- Corners. `round` is for discs, dots and buttons. Surfaces are rare.
Kit.Radius = { panel = UDim.new(0, 10), card = UDim.new(0, 8), chip = UDim.new(0.5, 0), round = UDim.new(0.5, 0) }

local function luminance(color: Color3): number
	local function linear(value: number): number
		return if value <= 0.04045 then value / 12.92 else ((value + 0.055) / 1.055) ^ 2.4
	end
	return 0.2126 * linear(color.R) + 0.7152 * linear(color.G) + 0.0722 * linear(color.B)
end

-- Outline that belongs to a surface: dark round bright things, a hairline round dark ones.
function Kit.edge(surface: Color3?): Color3
	return if surface and luminance(surface) > 0.18 then INK else Kit.Color.line
end

local READABLE = 4.5

-- The colour of a place or an event as text: as light as it takes to be read on the veil and on the black of space.
function Kit.readable(color: Color3): Color3
	local floor = (luminance(Kit.Color.raised) + 0.05) * READABLE - 0.05
	for step = 0, 10 do
		local lighter = color:Lerp(LIGHT, step / 10)
		if luminance(lighter) >= floor then
			return lighter
		end
	end
	return LIGHT
end

-- DisplayOrder of every layer.
Kit.Order = {
	edge = 1, -- the soft shade at the edges of the screen
	marker = 5,
	hud = 10,
	catch = 12,
	popover = 20,
	veil = 40,
	window = 41,
	reveal = 50,
	toast = 60,
	travel = 80,
	loading = 90,
}

-- Text sizes in units. Nothing is smaller than `small`.
Kit.TextSize = { small = 15, body = 17, number = 22, title = 26, hint = 32 }

-- Every icon has a glyph as its name inside texts. What the player sees is the line icon of tools/ui/icons.js in the colour
-- of the text, where an icon stands alone and in one-line texts (see inlineArt). Before its picture is uploaded the
-- painted ones of Config/PaintIds.icons stand in.
local GLYPHS: { [string]: string } = {
	stardust = "✨",
	pack = "🎒",
	beamer = "🔦",
	scanner = "📡",
	rocket = "🚀",
	suit = "🧥",
	chances = "🎲",
	treat = "🍬",
	speedy_snack = "🥨",
	star_candy = "🍭",
	moon_cake = "🥮",
	lock = "🔒",
	star = "⭐",
	book = "📖",
	tasks = "📋",
	settings = "🔧",
	gift = "🎁",
	map = "🗺️",
	day = "☀️",
	night = "🌙",
	bubble_rain = "🌧️",
	aurora = "🌌",
	buddy = "👯",
	music = "🎵",
	sounds = "🔊",
	calm = "🍃",
	alien = "👽",
	tap = "👆",
	left = "👈",
	auto = "🤖",
	click = "🖱️",
	check = "✅",
	clock = "⏰",
	hand = "✋",
	sell = "🏷️",
	leaf = "🌿",
	drop = "💧",
	gem = "💎",
	skull = "⚠️", -- danger
	kiosk = "🏪",
	lure = "📶",
	close = "✖️",
	next = "▶️",
	up = "🔼",
	heart = "💗",
	talk = "💬",
	unknown = "❔",
	out = "🔵",
	away = "⭕",
	trace = "🌾",
}

type Art = { image: string, offset: Vector2, size: Vector2, line: boolean } -- line = white, takes the colour of the text
local ART: { [string]: Art } = {} -- glyph -> picture
local function assetOf(uri: string?): string?
	return if uri then string.match(uri, "^rbxassetid://%d+") else nil
end
local sheet = assetOf(PaintIds.lines.ui)
for name, uri in PaintIds.icons do
	local plain = assetOf(uri)
	if plain and GLYPHS[name] then
		ART[GLYPHS[name]] = { image = plain, offset = Vector2.zero, size = Vector2.zero, line = false }
	end
end
if sheet then
	for name, index in LineIcons.index do
		if GLYPHS[name] then
			local cell = LineIcons.cell
			ART[GLYPHS[name]] = {
				image = sheet,
				offset = Vector2.new(index % LineIcons.columns, math.floor(index / LineIcons.columns)) * cell,
				size = Vector2.new(cell, cell),
				line = true,
			}
		end
	end
end
task.spawn(function()
	local list: { string } = {}
	if sheet then
		table.insert(list, sheet)
	else
		for _, art in ART do
			table.insert(list, art.image)
		end
	end
	ContentProvider:PreloadAsync(list :: any)
end)

local function putArt(picture: ImageLabel, art: Art?, color: Color3)
	picture.Image = if art then art.image else ""
	if art then
		picture.ImageRectOffset = art.offset
		picture.ImageRectSize = art.size
		picture.ImageColor3 = if art.line then color else Color3.new(1, 1, 1)
	end
end

-- Scale --------------------------------------------------------------------

-- factor = clamp(min(width / ref, height / ref)); `unit` turns phone units into the larger desktop and TV layouts.
type ScaleRule = { width: number, height: number, min: number, max: number, unit: number }
local SMALL: ScaleRule = { width = 730, height = 334, min = 0.92, max = 1.5, unit = 1 }
local MEDIUM: ScaleRule = { width = 1920, height = 1020, min = 0.7, max = 1.25, unit = 1.35 }
local LARGE: ScaleRule = { width = 1920, height = 1020, min = 1, max = 2, unit = 1.75 }

local LOW_SCREEN = 480 -- pixels of safe height

local reference: ScreenGui? = nil -- its AbsoluteSize is the safe area
local scale = 1
local scaled: { UIScale } = {}
local layoutListeners: { () -> () } = {}

-- A low window on a computer needs the phone layout as well.
function Kit.isSmall(): boolean
	local height = if reference then reference.AbsoluteSize.Y else 0
	return GuiService.ViewportDisplaySize == Enum.DisplaySize.Small or (height > 0 and height < LOW_SCREEN)
end

local function currentRule(): ScaleRule
	if Kit.isSmall() then
		return SMALL
	elseif GuiService.ViewportDisplaySize == Enum.DisplaySize.Large then
		return LARGE
	end
	return MEDIUM
end

local function refreshScale()
	local gui = reference
	if gui == nil or gui.AbsoluteSize.X <= 0 then
		return
	end
	local rule = currentRule()
	local area = gui.AbsoluteSize
	scale = math.clamp(math.min(area.X / rule.width, area.Y / rule.height), rule.min, rule.max) * rule.unit
	for _, item in scaled do
		item.Scale = scale
	end
	for _, listener in layoutListeners do
		task.spawn(listener)
	end
end

-- Side notes are three units larger on computers and TVs, where the screen is further away. Kit.text does it by itself.
function Kit.small(size: number): number
	return if size < 20 and not Kit.isSmall() then size + 3 else size
end

function Kit.getScale(): number
	return scale
end

-- Pixels of the safe area. A disabled ScreenGui reports an old size, so nobody should ask their own.
function Kit.getArea(): Vector2
	return if reference then reference.AbsoluteSize else Vector2.zero
end

Kit.MENU_WIDTH = 146 -- units: the block of menu buttons in the top left corner on phones, with its gap
Kit.HUD_HEIGHT = 96 -- units: both rows in the top right corner

-- Pixels between the HUD and the edges of the safe area.
function Kit.hudMargin(): number
	return if Kit.isSmall() then 6 else 26
end

-- Gives an anchored module its layout UIScale. Never tween this one.
function Kit.fit(frame: GuiObject)
	local item = Instance.new("UIScale")
	item.Name = "Fit"
	item.Scale = scale
	item.Parent = frame
	table.insert(scaled, item)
end

-- Runs now and after every change of the safe area or the display class.
function Kit.onLayout(listener: () -> ())
	table.insert(layoutListeners, listener)
	listener()
end

-- A second UIScale for pops, so motion never fights with the layout.
function Kit.motionScale(frame: GuiObject): UIScale
	local item = Instance.new("UIScale")
	item.Name = "Motion"
	item.Parent = frame
	return item
end

-- Screens ------------------------------------------------------------------

function Kit.screen(name: string, order: number, insets: Enum.ScreenInsets?): ScreenGui
	local gui = Instance.new("ScreenGui")
	gui.Name = "StarPals_" .. name
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.ScreenInsets = insets or Enum.ScreenInsets.CoreUISafeInsets
	gui.SafeAreaCompatibility = Enum.SafeAreaCompatibility.None
	gui.DisplayOrder = order
	gui.Parent = (Players.LocalPlayer :: Player):WaitForChild("PlayerGui")
	if reference == nil and gui.ScreenInsets == Enum.ScreenInsets.CoreUISafeInsets then
		reference = gui
		gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(refreshScale)
		GuiService:GetPropertyChangedSignal("ViewportDisplaySize"):Connect(refreshScale)
		refreshScale()
	end
	return gui
end

-- Building blocks ----------------------------------------------------------

export type BoxProps = {
	name: string,
	size: UDim2?,
	position: UDim2?,
	anchor: Vector2?,
	order: number?,
	z: number?,
	color: Color3?, -- nil = invisible
	radius: UDim?,
	stroke: number?,
	strokeColor: Color3?, -- nil = Kit.edge of the surface
}

function Kit.box(parent: Instance?, props: BoxProps): Frame
	local frame = Instance.new("Frame")
	frame.Name = props.name
	frame.BorderSizePixel = 0
	frame.Size = props.size or UDim2.fromScale(1, 1)
	frame.Position = props.position or UDim2.new()
	frame.AnchorPoint = props.anchor or Vector2.zero
	frame.LayoutOrder = props.order or 0
	frame.ZIndex = props.z or 1
	if props.color then
		frame.BackgroundColor3 = props.color
	else
		frame.BackgroundTransparency = 1
	end
	if props.radius then
		Parts.corner(frame, props.radius)
	end
	if props.stroke then
		Parts.outline(frame, props.stroke, props.strokeColor or Kit.edge(props.color))
	end
	frame.Parent = parent
	return frame
end

-- For text in the middle of the world: no box, only a dark breath behind the words that fades out to both sides.
-- Follows the player's transparency setting. left = the words start at the left edge, so only the right side fades.
function Kit.glass(frame: Frame, _transparency: number?, left: boolean?)
	frame.BackgroundColor3 = Kit.Color.veil
	local function apply()
		frame.BackgroundTransparency = 0.36 * GuiService.PreferredTransparency
	end
	GuiService:GetPropertyChangedSignal("PreferredTransparency"):Connect(apply)
	apply()
	local fade = Instance.new("UIGradient")
	local start = if left then 0.25 else 1
	fade.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, start),
		NumberSequenceKeypoint.new(0.16, 0),
		NumberSequenceKeypoint.new(if left then 0.55 else 0.84, 0),
		NumberSequenceKeypoint.new(1, 1),
	})
	fade.Parent = frame
	local corner = frame:FindFirstChildOfClass("UICorner")
	if corner then
		corner:Destroy()
	end
	-- An outline would draw the box again. Its owner may still set colours on it.
	local function hide(item: Instance)
		if item:IsA("UIStroke") then
			item.Enabled = false
		end
	end
	for _, item in frame:GetChildren() do
		hide(item)
	end
	frame.ChildAdded:Connect(hide)
end

export type TextProps = {
	name: string,
	text: string?,
	size: number,
	calm: boolean?, -- quiet body font without the shade round it
	title: boolean?, -- the font for names
	color: Color3?,
	align: Enum.TextXAlignment?,
	box: UDim2?, -- fixed box; without it the label grows with its text
	maxWidth: number?, -- wraps at this width and grows downwards
	position: UDim2?,
	anchor: Vector2?,
	order: number?,
	z: number?,
}

local EM = "\u{2003}\u{2002}" -- spaces one and a half em wide: the room for a picture inside a text
local ART_SIZE = 1.02 -- picture height in text heights
local widths: { [string]: number } = {} -- of a text at size 100

local function widthOf(font: Font, text: string): number?
	if text == "" then
		return 0
	end
	local key = `{font.Family}{font.Weight.Name}{text}`
	if widths[key] == nil then
		local params = Instance.new("GetTextBoundsParams")
		params.Text = text
		params.Font = font
		params.Size = 100
		params.Width = 1e5
		local fine, bounds = pcall(TextService.GetTextBoundsAsync, TextService, params)
		if not fine then
			return nil
		end
		widths[key] = bounds.X
	end
	return widths[key]
end

local function findGlyph(text: string): (string?, number, number)
	if string.find(text, "[\226-\240]") then
		for glyph in ART do
			local first, last = string.find(text, glyph, 1, true)
			if first and last then
				return glyph, first, last
			end
		end
	end
	return nil, 0, 0
end

-- "✨ 300": swaps the first glyph of a one-line text for its picture. The glyph gives way to a wide space and the
-- picture lies on top of it, in shares of the label, so it follows every size and scale. Texts that wrap must not
-- carry a glyph.
local function inlineArt(label: TextLabel)
	local art: ImageLabel? = nil
	local before, written = "", ""
	local shown: Art? = nil
	local token = 0

	local function place()
		local picture = art
		if picture == nil or not picture.Visible then
			return
		end
		token += 1
		local mine = token
		local total = widthOf(label.FontFace, label.Text)
		local start = widthOf(label.FontFace, before)
		local gap = widthOf(label.FontFace, before .. EM .. "x")
		local tail = widthOf(label.FontFace, "x")
		local size, bounds = label.AbsoluteSize, label.TextBounds
		if mine ~= token or not (total and start and gap and tail) or total <= 0 or size.X <= 0 or size.Y <= 0 then
			return
		end
		local em = bounds.X / total * 100 -- the real text height on the screen, also with TextScaled
		local free = size.X - bounds.X
		local left = if label.TextXAlignment == Enum.TextXAlignment.Left
			then 0
			elseif label.TextXAlignment == Enum.TextXAlignment.Right then free
			else free / 2
		local middle = left + (start + (gap - tail - start) / 2) / 100 * em
		local top = if label.TextYAlignment == Enum.TextYAlignment.Top
			then bounds.Y / 2
			elseif label.TextYAlignment == Enum.TextYAlignment.Bottom then size.Y - bounds.Y / 2
			else size.Y / 2
		-- A label that grows with its content also grows with this picture: without a tolerance the two chase each other.
		local wide = Vector2.new(em, em) * ART_SIZE
		local at = Vector2.new(middle, top) - wide / 2 + label.AbsolutePosition
		if (picture.AbsoluteSize - wide).Magnitude < 0.1 and (picture.AbsolutePosition - at).Magnitude < 0.3 then
			return
		end
		picture.Position = UDim2.fromScale(middle / size.X, top / size.Y)
		picture.Size = UDim2.fromScale(wide.X / size.X, wide.Y / size.Y)
	end

	local function read()
		local text = label.Text
		if text == written and art and art.Visible then
			return
		end
		local glyph, first, last = findGlyph(text)
		if glyph == nil then
			if art then
				art.Visible = false
			end
			return
		end
		local picture = art
		if picture == nil then
			picture = Instance.new("ImageLabel")
			picture.Name = "Art"
			picture.BackgroundTransparency = 1
			picture.AnchorPoint = Vector2.new(0.5, 0.5)
			picture.ScaleType = Enum.ScaleType.Fit
			picture.ZIndex = label.ZIndex
			picture.ImageTransparency = label.TextTransparency
			picture.Parent = label
			art = picture
			for _, property in { "TextBounds", "AbsoluteSize", "TextXAlignment" } do
				label:GetPropertyChangedSignal(property):Connect(place)
			end
			label:GetPropertyChangedSignal("TextTransparency"):Connect(function()
				picture.ImageTransparency = label.TextTransparency
			end)
			label:GetPropertyChangedSignal("TextColor3"):Connect(function()
				putArt(picture, shown, label.TextColor3)
			end)
		end
		shown = ART[glyph]
		putArt(picture, shown, label.TextColor3)
		picture.Visible = true
		before = string.sub(text, 1, first - 1)
		written = before .. EM .. string.sub(text, last + 1)
		label.Text = written
		task.spawn(place)
	end
	label:GetPropertyChangedSignal("Text"):Connect(read)
	read()
end

function Kit.text(parent: Instance, props: TextProps): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = props.name
	label.BackgroundTransparency = 1
	label.FontFace = if props.title then Kit.Font.title elseif props.calm then Kit.Font.body else Kit.Font.strong
	label.TextSize = Kit.small(props.size)
	label.TextColor3 = props.color or Kit.Color.textHi
	label.TextXAlignment = props.align or Enum.TextXAlignment.Center
	label.Text = props.text or ""
	label.Position = props.position or UDim2.new()
	label.AnchorPoint = props.anchor or Vector2.zero
	label.LayoutOrder = props.order or 0
	label.ZIndex = props.z or 1
	if props.box then
		label.Size = props.box
		label.TextWrapped = true
		label.TextTruncate = Enum.TextTruncate.AtEnd
	else
		label.Size = UDim2.new()
		label.AutomaticSize = Enum.AutomaticSize.XY
		if props.maxWidth then
			label.TextWrapped = true
			local limit = Instance.new("UISizeConstraint")
			limit.MaxSize = Vector2.new(props.maxWidth, math.huge)
			limit.Parent = label
		end
	end
	if not props.calm then
		-- A breath of shade, so light type stands on a bright sky as well.
		local stroke = Instance.new("UIStroke")
		stroke.Color = Kit.Color.veil
		stroke.Thickness = 2
		stroke.Transparency = 0.5
		stroke.LineJoinMode = Enum.LineJoinMode.Round
		stroke.Parent = label
	end
	inlineArt(label)
	label.Parent = parent
	return label
end

-- An arrow that can be turned, pointing up, for a row or column. The square it stands in takes the place in the list: what a
-- UIListLayout arranges itself ignores Rotation. Hide the square (Parent), turn the arrow.
function Kit.turningArrow(parent: Instance, size: number, order: number): TextLabel
	local square = Instance.new("Frame")
	square.Name = "ArrowPlace"
	square.BackgroundTransparency = 1
	square.Size = UDim2.fromOffset(size * 1.35, size * 1.35)
	square.LayoutOrder = order
	square.Parent = parent
	return Kit.text(square, { name = "Arrow", text = "▲", size = size, box = UDim2.fromScale(1, 1) })
end

-- An emoji or symbol without an outline, centred in a square.
-- Shows the painted picture in place of the glyph. The label stays in charge: its Text, TextSize and TextTransparency
-- also drive the picture, so callers need not know which icons have one.
local function addArt(label: TextLabel)
	local art = Instance.new("ImageLabel")
	art.Name = "Art"
	art.BackgroundTransparency = 1
	art.AnchorPoint = Vector2.new(0.5, 0.5)
	art.Position = UDim2.fromScale(0.5, 0.5)
	art.ScaleType = Enum.ScaleType.Fit
	local function draw()
		local picture = ART[label.Text]
		art.Visible = picture ~= nil
		putArt(art, picture, label.TextColor3)
		art.ImageTransparency = label.TextTransparency
		art.ZIndex = label.ZIndex
		local size = label.TextSize / 0.82
		art.Size = UDim2.fromOffset(size, size)
		label.MaxVisibleGraphemes = if picture then 0 else -1
	end
	for _, property in { "Text", "TextSize", "TextColor3", "TextTransparency", "ZIndex" } do
		label:GetPropertyChangedSignal(property):Connect(draw)
	end
	draw()
	art.Parent = label
end

function Kit.glyph(parent: Instance, name: string, glyph: string, size: number, order: number?): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.BackgroundTransparency = 1
	label.FontFace = Kit.Font.strong
	label.TextColor3 = Kit.Color.textHi
	label.TextSize = size * 0.85
	label.Size = UDim2.fromOffset(size, size)
	label.Text = glyph
	label.LayoutOrder = order or 0
	addArt(label)
	label.Parent = parent
	return label
end

-- An icon of any size (text sizes end at 100), without a glyph behind it.
function Kit.picture(parent: Instance, name: string, icon: string): ImageLabel
	local art = Instance.new("ImageLabel")
	art.Name = name
	art.BackgroundTransparency = 1
	art.Size = UDim2.fromScale(1, 1)
	art.ScaleType = Enum.ScaleType.Fit
	putArt(art, ART[GLYPHS[icon] or ""], Kit.Color.textHi)
	art.Parent = parent
	return art
end

function Kit.iconGlyph(name: string): string
	return GLYPHS[name] or "?"
end

-- "✨ 300": an amount of Stardust inside a text.
function Kit.price(amount: number): string
	return `{GLYPHS.stardust} {Format.compact(amount)}`
end

-- Dark text on a bright surface needs no outline, white text does.
function Kit.setOutlined(label: TextLabel, outlined: boolean)
	local stroke = label:FindFirstChildOfClass("UIStroke")
	if stroke then
		stroke.Enabled = outlined
	end
	label.TextColor3 = if outlined then Kit.Color.textHi else Kit.Color.ink
end

-- State badge: an ink symbol on a disc in the colour of the state, readable on every surface.
export type Badge = { root: Frame, set: (symbol: string, color: Color3) -> () }

local CHECK = "✓" -- not part of the display font
local CHECK_FONT = Font.fromEnum(Enum.Font.SourceSansBold)

-- A heart made of a turned square and two discs, because the heart character is a red emoji.
local function newHeart(parent: Instance, size: number): Frame
	local root = Kit.box(parent, {
		name = "Heart",
		size = UDim2.fromOffset(size, size),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
	})
	local function piece(name: string, x: number, y: number, radius: UDim?): Frame
		return Kit.box(root, {
			name = name,
			size = UDim2.fromScale(0.5, 0.5),
			position = UDim2.fromScale(x, y),
			anchor = Vector2.new(0.5, 0.5),
			color = Kit.Color.ink,
			radius = radius,
		})
	end
	piece("Tip", 0.5, 0.55).Rotation = 45
	piece("Left", 0.323, 0.373, Kit.Radius.round)
	piece("Right", 0.677, 0.373, Kit.Radius.round)
	return root
end

-- symbol: one character of the display font, "✓" or "heart".
function Kit.badge(parent: Instance, name: string, size: number, order: number?): Badge
	local root = Kit.box(parent, {
		name = name,
		size = UDim2.fromOffset(size, size),
		order = order,
		color = Kit.Color.calm,
		radius = Kit.Radius.round,
	})
	local label = Kit.glyph(root, "Symbol", "", size)
	label.Size = UDim2.fromScale(1, 1)
	label.TextColor3 = Kit.Color.ink
	local heart = newHeart(root, size * 0.72)
	return {
		root = root,
		set = function(symbol: string, color: Color3)
			root.BackgroundColor3 = color
			heart.Visible = symbol == "heart"
			label.Visible = symbol ~= "heart"
			label.Text = symbol
			label.FontFace = if symbol == CHECK then CHECK_FONT else Kit.Font.strong
		end,
	}
end

-- For labels that Kit does not make itself.
Kit.inlineArt = inlineArt

-- Controls -----------------------------------------------------------------

-- What a button says with its look. setEnabled(false) needs a role without a surface (locked or done).
--   go = the thing to do here, a light surface; premium = the same in the warm colour, something is waiting
--   neutral = anything else, a hairline; danger = a question before something is lost
--   tab, here = one of several views, and the one that is open; done, locked = nothing to press
export type Role = "go" | "premium" | "neutral" | "danger" | "tab" | "here" | "done" | "locked"
type Style = { face: Color3, fill: number, text: Color3, ring: number, mark: boolean? } -- fill and ring are transparencies
local ROLES: { [string]: Style } = {
	go = { face = LIGHT, fill = 0.05, text = INK, ring = 1 },
	premium = { face = Kit.Color.gold, fill = 0, text = INK, ring = 1 },
	neutral = { face = Kit.Color.veil, fill = 0.6, text = LIGHT, ring = 0.55 },
	danger = { face = Kit.Color.danger, fill = 0, text = LIGHT, ring = 1 },
	tab = { face = LIGHT, fill = 1, text = Kit.Color.textMid, ring = 1 },
	here = { face = LIGHT, fill = 1, text = LIGHT, ring = 1, mark = true },
	done = { face = LIGHT, fill = 1, text = Kit.Color.textMid, ring = 1 },
	locked = { face = LIGHT, fill = 1, text = Kit.Color.textLow, ring = 0.8 },
}
local PHONE_TEXT, LARGE_TEXT = { small = 18, normal = 21 }, { small = 20, normal = 22 }

export type ButtonProps = {
	name: string,
	text: string,
	icon: string?,
	role: string?,
	textStyle: string?, -- "small"
	size: UDim2?,
	position: UDim2?,
	anchor: Vector2?,
	layoutOrder: number?,
	parent: Instance?,
	onActivated: (() -> ())?,
	depth: number?, -- without use since the buttons are flat
}
export type Button = {
	root: Frame,
	hit: TextButton,
	label: TextLabel,
	setText: (text: string) -> (),
	setIcon: (name: string?) -> (),
	setRole: (role: string) -> (),
	setEnabled: (on: boolean) -> (),
	isEnabled: () -> boolean,
}

function Kit.button(props: ButtonProps): Button
	local root = Kit.box(nil, {
		name = props.name,
		size = props.size or UDim2.fromOffset(160, 48),
		position = props.position,
		anchor = props.anchor,
		order = props.layoutOrder,
	})
	local face = Kit.box(root, {
		name = "Face",
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
		color = LIGHT,
		radius = Kit.Radius.round,
	})
	local ring = Parts.outline(face, 1)
	local motion = Kit.motionScale(face)
	local row = Kit.box(face, { name = "Row", z = 2 })
	Parts.list(row, Enum.FillDirection.Horizontal, 6)
	local icon = Kit.glyph(row, "Icon", "", 24, 1)
	icon.Visible = false
	local label = Instance.new("TextLabel")
	label.Name = "Label"
	label.BackgroundTransparency = 1
	label.FontFace = Kit.Font.strong
	label.AutomaticSize = Enum.AutomaticSize.X
	label.Size = UDim2.fromScale(0, 1)
	label.LayoutOrder = 2
	label.Parent = row
	inlineArt(label)
	local mark = Kit.box(face, {
		name = "Mark",
		size = UDim2.new(1, -24, 0, 2),
		position = UDim2.fromScale(0.5, 1),
		anchor = Vector2.new(0.5, 1),
		color = Kit.Color.gold,
		z = 2,
	})
	local hit = Instance.new("TextButton")
	hit.Name = "Hit"
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.BackgroundTransparency = 1
	hit.Size = UDim2.fromScale(1, 1)
	hit.ZIndex = 10
	hit.Parent = root
	Kit.focusRing(hit, Kit.Radius.round)

	local enabled, over = true, false
	local style = ROLES[props.role or "go"]
	local sizes = { PHONE_TEXT.normal, LARGE_TEXT.normal }
	if props.textStyle == "small" then
		sizes = { PHONE_TEXT.small, LARGE_TEXT.small }
	end

	local function paint()
		local lit = over and enabled and style.fill > 0.5 and style.fill < 1
		face.BackgroundColor3 = style.face
		face.BackgroundTransparency = if lit then 0.82 else style.fill
		ring.Transparency = if lit then 0.2 else style.ring
		ring.Enabled = style.ring < 1
		label.TextColor3 = style.text
		icon.TextColor3 = style.text
		mark.Visible = style.mark == true
	end
	-- The words get smaller before they leave the button.
	local token = 0
	local function fitWords()
		token += 1
		local mine = token
		local wanted = if Kit.isSmall() then sizes[1] else sizes[2]
		label.TextSize = wanted
		icon.Size = UDim2.fromOffset(wanted * 1.2, wanted * 1.2)
		icon.TextSize = wanted * 1.02
		task.spawn(function()
			local wide = widthOf(label.FontFace, label.Text)
			local room = root.AbsoluteSize.X / scale - 20 - (if icon.Visible then wanted * 1.2 + 6 else 0)
			if mine == token and wide and wide > 0 and room > 0 then
				label.TextSize = math.max(13, math.min(wanted, math.floor(room / wide * 100)))
			end
		end)
	end
	local function setIcon(name: string?)
		icon.Visible = name ~= nil
		icon.Text = if name then Kit.iconGlyph(name) else ""
		fitWords()
	end
	local function setText(text: string)
		if label.Text ~= text then
			label.Text = text
			label.Visible = text ~= ""
			fitWords()
		end
	end
	local function setEnabled(on: boolean)
		enabled = on
		hit.Interactable = on
		hit.Selectable = on
		paint()
	end

	hit.Activated:Connect(function()
		if enabled then
			AudioController.play("ui.click")
			if props.onActivated then
				props.onActivated()
			end
		end
	end)
	hit.MouseEnter:Connect(function()
		over = true
		paint()
	end)
	local function up()
		Kit.move(motion, 0.12, Enum.EasingStyle.Quad, { Scale = 1 })
	end
	hit.MouseLeave:Connect(function()
		over = false
		paint()
		up()
	end)
	hit.MouseButton1Down:Connect(function()
		Kit.move(motion, 0.06, Enum.EasingStyle.Quad, { Scale = 0.95 })
	end)
	hit.MouseButton1Up:Connect(up)
	root:GetPropertyChangedSignal("AbsoluteSize"):Connect(fitWords)
	label.Visible = false
	setText(props.text)
	setIcon(props.icon)
	Kit.onLayout(fitWords)
	paint()
	root.Parent = props.parent
	return {
		root = root,
		hit = hit,
		label = label,
		setText = setText,
		setIcon = setIcon,
		setRole = function(role: string)
			style = ROLES[role]
			paint()
		end,
		setEnabled = setEnabled,
		isEnabled = function(): boolean
			return enabled
		end,
	}
end

export type CardProps = { name: string, size: UDim2, layoutOrder: number?, parent: Instance?, layout: string?, padding: number? }

-- One line of a list: nothing but a hairline below it. `layout` and `padding` are without use, the caller places everything.
function Kit.card(props: CardProps): { root: Frame, content: Frame }
	local root = Kit.box(props.parent, { name = props.name, size = props.size, order = props.layoutOrder })
	Kit.hairline(root, UDim2.fromScale(0, 1))
	return { root = root, content = Kit.box(root, { name = "Content" }) }
end

-- A line across the whole width.
function Kit.hairline(parent: Instance, position: UDim2, order: number?): Frame
	local line = Kit.box(parent, { name = "Hairline", size = UDim2.new(1, 0, 0, 1), position = position, order = order, color = LIGHT })
	line.BackgroundTransparency = 0.78
	return line
end

export type BarProps = { name: string, size: UDim2, role: string?, parent: Instance? }

-- A thin line that fills up in the warm colour, with small words above it.
function Kit.progressBar(props: BarProps): { root: Frame, setValue: (value: number) -> (), setText: (text: string) -> () }
	local root = Kit.box(props.parent, { name = props.name, size = props.size })
	local track = Kit.box(root, {
		name = "Track",
		size = UDim2.new(1, 0, 0, 3),
		position = UDim2.fromScale(0, 1),
		anchor = Vector2.new(0, 1),
		color = Kit.Color.sunken,
		radius = Kit.Radius.round,
	})
	local fill = Kit.box(track, { name = "Fill", size = UDim2.fromScale(0, 1), color = Kit.Color.gold, radius = Kit.Radius.round })
	local words = Kit.text(root, {
		name = "Words",
		size = Kit.TextSize.body,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		position = UDim2.fromOffset(0, -1),
	})
	return {
		root = root,
		setValue = function(value: number)
			fill.Size = UDim2.fromScale(math.clamp(value, 0, 1), 1)
			fill.Visible = value > 0
		end,
		setText = function(text: string)
			words.Text = text
		end,
	}
end

export type ToggleProps = { value: boolean, anchor: Vector2?, position: UDim2?, parent: Instance?, onChanged: (on: boolean) -> () }
export type Toggle = { root: Frame, hit: TextButton, get: () -> boolean, set: (on: boolean, silent: boolean?) -> () }

function Kit.toggle(props: ToggleProps): Toggle
	local root = Kit.box(props.parent, {
		name = "Toggle",
		size = UDim2.fromOffset(54, 30),
		anchor = props.anchor,
		position = props.position,
		color = Kit.Color.gold,
		radius = Kit.Radius.round,
	})
	local ring = Parts.outline(root, 1)
	local knob = Kit.box(root, { name = "Knob", size = UDim2.fromOffset(22, 22), anchor = Vector2.new(0.5, 0.5), color = LIGHT, radius = Kit.Radius.round })
	local hit = Instance.new("TextButton")
	hit.Name = "Hit"
	hit.Text = ""
	hit.BackgroundTransparency = 1
	hit.Size = UDim2.fromScale(1, 1)
	hit.ZIndex = 5
	hit.Parent = root
	local value = props.value
	local function paint(seconds: number)
		Kit.move(knob, seconds, Enum.EasingStyle.Quad, { Position = UDim2.new(if value then 1 else 0, if value then -15 else 15, 0.5, 0) })
		knob.BackgroundColor3 = if value then INK else LIGHT
		root.BackgroundTransparency = if value then 0 else 1
		ring.Enabled = not value
		ring.Transparency = 0.4
	end
	local function set(on: boolean, silent: boolean?)
		if on == value then
			return
		end
		value = on
		paint(0.12)
		if not silent then
			props.onChanged(on)
		end
	end
	hit.Activated:Connect(function()
		set(not value)
	end)
	paint(0)
	return {
		root = root,
		hit = hit,
		get = function(): boolean
			return value
		end,
		set = set,
	}
end

-- Touch screens fade the engine's scroll bar out, so nobody sees that a list goes on. On phones this one stays.
local function addScrollMark(parent: Instance, list: ScrollingFrame)
	local mark = Kit.box(parent, {
		name = list.Name .. "ScrollMark",
		anchor = Vector2.new(1, 0),
		color = Kit.Color.textLow,
		radius = Kit.Radius.round,
		z = 5,
	})
	local function draw()
		local window, canvas = list.AbsoluteWindowSize.Y, list.AbsoluteCanvasSize.Y
		local small = Kit.isSmall()
		list.ScrollBarImageTransparency = if small then 1 else 0
		mark.Visible = small and list.Visible and window > 0 and canvas > window + 1
		if mark.Visible then
			local share = window / canvas
			local place = math.clamp(list.CanvasPosition.Y / canvas, 0, 1 - share)
			mark.Size = UDim2.new(0, 3, share, 0)
			mark.Position = UDim2.new(1, -1, place, 0)
		end
	end
	for _, property in { "AbsoluteWindowSize", "AbsoluteCanvasSize", "CanvasPosition", "Visible" } do
		list:GetPropertyChangedSignal(property):Connect(draw)
	end
	Kit.onLayout(draw)
end

function Kit.scroller(parent: Instance, name: string): ScrollingFrame
	local frame = Instance.new("ScrollingFrame")
	frame.Name = name
	frame.BackgroundTransparency = 1
	frame.BorderSizePixel = 0
	frame.Size = UDim2.fromScale(1, 1)
	frame.ScrollingDirection = Enum.ScrollingDirection.Y
	frame.AutomaticCanvasSize = Enum.AutomaticSize.Y
	frame.CanvasSize = UDim2.new()
	frame.ScrollBarThickness = 4
	frame.ScrollBarImageColor3 = Kit.Color.textLow
	frame.VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar
	frame.Selectable = false
	Parts.pad(frame, 4, 12, 6, 6)
	local layout = Parts.list(frame, Enum.FillDirection.Vertical, 10, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Top)
	Kit.onLayout(function()
		layout.Padding = UDim.new(0, if Kit.isSmall() then 6 else 10)
	end)
	frame.Parent = parent
	addScrollMark(parent, frame)
	return frame
end

-- Bright ring around the selected thing for gamepads, for buttons that do not come from the kit.
function Kit.focusRing(button: GuiButton, radius: UDim)
	local ring = Instance.new("Frame")
	ring.Name = "Focus"
	ring.BackgroundTransparency = 1
	ring.Size = UDim2.new(1, 8, 1, 8)
	ring.Position = UDim2.fromOffset(-4, -4)
	Parts.corner(ring, UDim.new(radius.Scale, radius.Offset + 4))
	Parts.outline(ring, 2, Kit.Color.gold)
	button.SelectionImageObject = ring
end

-- Small tag such as "Shiny" or "Big": the word in its colour. Returned label holds the text. A loud tag is filled.
function Kit.tag(parent: Instance, name: string, color: Color3, order: number, loud: boolean?): (Frame, TextLabel)
	local root = Kit.box(parent, {
		name = name,
		size = UDim2.fromOffset(0, 24),
		order = order,
		color = if loud then color else nil,
		radius = Kit.Radius.round,
	})
	root.AutomaticSize = Enum.AutomaticSize.X
	Parts.pad(root, 0, if loud then 10 else 2, 0, if loud then 10 else 0)
	local label = Kit.text(root, {
		name = "Label",
		size = Kit.TextSize.body,
		color = Kit.readable(color),
		position = UDim2.fromScale(0, 0.5),
		anchor = Vector2.new(0, 0.5),
	})
	if loud then
		Kit.setOutlined(label, false)
	end
	return root, label
end

-- Key cap ------------------------------------------------------------------

-- Keys without a printable character.
local KEY_NAMES: { [Enum.KeyCode]: string } = {
	[Enum.KeyCode.Space] = "Space",
	[Enum.KeyCode.Return] = "Enter",
}

export type KeyCap = { root: Frame, set: (key: Enum.KeyCode?) -> () }

-- Shows a key, mouse button or gamepad button: dark on a light cap, so it is the first thing one sees. The mouse is drawn
-- with its left button filled. nil hides it (touch).
function Kit.keyCap(parent: Instance, size: number, order: number?): KeyCap
	local root = Kit.box(parent, {
		name = "KeyCap",
		size = UDim2.fromOffset(size, size),
		order = order,
		color = LIGHT,
		radius = UDim.new(0.26, 0),
	})
	local label = Instance.new("TextLabel")
	label.Name = "Key"
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.FontFace = Kit.Font.strong
	label.TextSize = size * 0.65
	label.TextColor3 = Kit.Color.ink
	label.Parent = root
	local image = Instance.new("ImageLabel")
	image.Name = "Button"
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.ScaleType = Enum.ScaleType.Fit
	image.Parent = root
	local mouse = Kit.glyph(root, "Mouse", Kit.iconGlyph("click"), size * 0.78)
	mouse.AnchorPoint = Vector2.new(0.5, 0.5)
	mouse.Position = UDim2.fromScale(0.5, 0.5)
	mouse.TextColor3 = Kit.Color.ink

	local function set(key: Enum.KeyCode?)
		root.Visible = key ~= nil
		if key == nil then
			return
		end
		local isMouse = key == Enum.KeyCode.MouseLeftButton
		local picture = if isMouse then "" else UserInputService:GetImageForKeyCode(key)
		image.Image = picture
		image.Visible = picture ~= ""
		label.Visible = picture == "" and not isMouse
		mouse.Visible = isMouse
		local text = if isMouse then "" else KEY_NAMES[key] or UserInputService:GetStringForKeyCode(key)
		label.Text = text
		-- Words like "Space" need a wider key.
		local isWord = not isMouse and #text > 1
		root.Size = UDim2.fromOffset(if isWord then size * (0.5 + 0.38 * #text) else size, size)
		-- Gamepad art brings its own shape and is made for dark backgrounds.
		root.BackgroundTransparency = if picture ~= "" then 1 else 0
	end
	set(nil)
	return { root = root, set = set }
end

-- Motion -------------------------------------------------------------------

function Kit.isCalm(): boolean
	return Motion.isReduced()
end

-- Tween for size and place. Jumps to the end when the player wants less motion.
function Kit.move(target: Instance, seconds: number, style: Enum.EasingStyle, goals: { [string]: any }, direction: Enum.EasingDirection?)
	local time = if Kit.isCalm() then 0 else seconds
	TweenService:Create(target, TweenInfo.new(time, style, direction or Enum.EasingDirection.Out), goals):Play()
end

-- Tween for transparency, colour and time bars. Runs with reduced motion as well.
function Kit.fade(target: Instance, seconds: number, goals: { [string]: any }, style: Enum.EasingStyle?): Tween
	local tween = TweenService:Create(target, TweenInfo.new(seconds, style or Enum.EasingStyle.Quad), goals)
	tween:Play()
	return tween
end

-- Short "look here" pop on a motion scale.
function Kit.bump(motion: UIScale, from: number)
	motion.Scale = if Kit.isCalm() then 1 else from
	Kit.move(motion, 0.25, Enum.EasingStyle.Back, { Scale = 1 })
end

local LEAVE_SECONDS = 0.13

-- Every transparency that makes an instance visible.
local function fadeProperties(item: Instance): { string }
	local properties: { string } = {}
	if item:IsA("GuiObject") then
		table.insert(properties, "BackgroundTransparency")
	end
	if item:IsA("TextLabel") or item:IsA("TextButton") then
		table.insert(properties, "TextTransparency")
	elseif item:IsA("ImageLabel") or item:IsA("ViewportFrame") then
		table.insert(properties, "ImageTransparency")
	elseif item:IsA("UIStroke") then
		table.insert(properties, "Transparency")
	end
	return properties
end

-- Exit: shrinks a little and fades, then calls hide. The returned function ends it early and brings everything
-- back to normal, for something that is shown again while it is still leaving. Calling it later does nothing.
function Kit.leave(root: GuiObject, motion: UIScale, hide: () -> ()): () -> ()
	local saved: { { item: any, property: string, value: number, tween: Tween } } = {}
	local items: { Instance } = root:GetDescendants()
	table.insert(items, root)
	for _, item in items do
		for _, property in fadeProperties(item) do
			local value = (item :: any)[property]
			if value < 1 then
				table.insert(saved, { item = item, property = property, value = value, tween = Kit.fade(item, LEAVE_SECONDS, { [property] = 1 }) })
			end
		end
	end
	if not Kit.isCalm() then
		Kit.move(motion, LEAVE_SECONDS, Enum.EasingStyle.Quad, { Scale = 0.9 }, Enum.EasingDirection.In)
	end

	local over = false
	local function restore()
		if over then
			return
		end
		over = true
		for _, entry in saved do
			entry.tween:Cancel()
			entry.item[entry.property] = entry.value
		end
		Kit.move(motion, 0, Enum.EasingStyle.Quad, { Scale = 1 })
	end
	task.delay(LEAVE_SECONDS, function()
		if not over then
			hide()
			restore()
		end
	end)
	return restore
end

-- Shared stack at the top for Pip and announcements ------------------------------

local topStack: Frame? = nil

-- Top centre; on phones top left, because the HUD row on the right needs the width.
function Kit.topStack(): Frame
	if topStack then
		return topStack
	end
	local gui = Kit.screen("Top", Kit.Order.hud)
	local root = Kit.box(gui, { name = "TopStack", size = UDim2.fromOffset(340, 0) }) -- phones: 262, between the menu buttons and the HUD
	root.AutomaticSize = Enum.AutomaticSize.Y
	local layout = Parts.list(root, Enum.FillDirection.Vertical, 8, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Top)
	Kit.fit(root)
	Kit.onLayout(function()
		local small = Kit.isSmall()
		root.AnchorPoint = Vector2.new(if small then 0 else 0.5, 0)
		root.Size = UDim2.fromOffset(if small then 262 else 340, 0)
		root.Position = if small then UDim2.fromOffset(Kit.hudMargin() + Kit.MENU_WIDTH * scale, 6) else UDim2.new(0.5, 0, 0, 12)
		layout.HorizontalAlignment = if small then Enum.HorizontalAlignment.Left else Enum.HorizontalAlignment.Center
	end)
	topStack = root
	return root
end

return Kit
