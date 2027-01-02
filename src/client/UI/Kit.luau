--!strict
-- Adapter between Star Pals and the LihFolk UI kit (required from ReplicatedStorage, never copied).
-- Owns: colours of our game on top of the kit theme, layer order, the one scale rule (docs/recherche/ui-regeln.md,
-- section 1), text, icons, key caps and rarity chips. Sizes are "units": phone pixels at a safe area of 730 x 334.

local ContentProvider = game:GetService("ContentProvider")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.StarPals.Shared
local PaintIds = require(Shared.Config.PaintIds)
local Rarities = require(Shared.Config.Rarities)
local Format = require(Shared.Logic.Format)

local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Motion = require(script.Parent.Parent.Util.Motion)

local LihFolk = ReplicatedStorage.LihFolk.UI
local LihTheme = require(LihFolk.LihFolkUITheme)

local rgb = Color3.fromRGB

-- Look -----------------------------------------------------------------------
-- The one place for the colours of the interface: slate, weathered metal and cream, amber for what the player can do
-- (docs/STIL.md). The theme is changed before the icons and components of the kit are loaded, because both read it while
-- loading. Every text pair below has a contrast of at least 4.5 : 1.

local INK, CREAM = rgb(13, 16, 20), rgb(240, 234, 220)

-- A frozen theme cannot be changed. Then our own elements still get our colours from a copy, only windows keep theirs.
local Theme: typeof(LihTheme) = if table.isfrozen(LihTheme) then table.clone(LihTheme) else LihTheme
if Theme ~= LihTheme then
	warn("[StarPals] LihFolkUITheme is frozen: windows keep the colours of the kit")
end

-- In place, so that whoever holds the table sees the new values; only a frozen table gives way to a copy.
local function override(name: string, values: { [string]: any })
	local owner = Theme :: any
	if table.isfrozen(owner[name]) then
		owner[name] = table.clone(owner[name])
	end
	for key, value in values do
		owner[name][key] = value
	end
end

-- One colour from top to bottom: painted metal, no shine.
local function flat(face: Color3, shade: Color3, text: Color3, outlined: boolean)
	return { top = face, bottom = face, shade = shade, text = text, textStroke = if outlined then INK else nil }
end

override("Palette", {
	ink = INK,
	dusk = rgb(30, 36, 44),
	duskRaised = rgb(42, 50, 60),
	duskRaisedHi = rgb(52, 62, 73),
	duskSunken = rgb(19, 23, 29),
	line = rgb(88, 100, 112),
	textHi = CREAM,
	textMid = rgb(182, 190, 182),
	textLow = rgb(158, 168, 162),
	positive = rgb(138, 196, 122),
	negative = rgb(244, 140, 116), -- brick red, light enough for text
	backdrop = rgb(8, 10, 13),
	white = CREAM,
	gold = rgb(255, 178, 84),
})
override("Roles", {
	go = flat(rgb(255, 178, 84), rgb(168, 98, 30), INK, false),
	neutral = flat(rgb(66, 77, 90), rgb(38, 45, 54), CREAM, true),
	premium = flat(rgb(236, 200, 112), rgb(146, 110, 42), INK, false),
	danger = flat(rgb(168, 62, 48), rgb(98, 32, 24), CREAM, true),
	info = flat(rgb(58, 100, 126), rgb(30, 56, 74), CREAM, true),
	done = flat(rgb(214, 207, 192), rgb(136, 130, 116), INK, false),
	locked = flat(rgb(46, 54, 64), rgb(28, 33, 40), rgb(160, 168, 164), false),
})
-- Headers: weathered versions of what the expedition is made of.
override("Menus", {
	shop = flat(rgb(150, 76, 36), rgb(88, 42, 18), CREAM, true), -- rust
	codes = flat(rgb(40, 88, 94), rgb(20, 50, 54), CREAM, true), -- verdigris
	rebirth = flat(rgb(72, 88, 58), rgb(40, 50, 31), CREAM, true), -- moss
	settings = flat(rgb(52, 80, 108), rgb(28, 46, 64), CREAM, true), -- steel
	daily = flat(rgb(108, 82, 50), rgb(62, 46, 26), CREAM, true), -- leather
	neutral = flat(rgb(62, 72, 84), rgb(36, 43, 51), CREAM, true), -- slate
})
override("Radius", { panel = 10, header = 6, card = 8, button = 8, input = 6, pill = UDim.new(0, 8) })
override("Stroke", { panel = 2, card = 1.5, button = 1.5, input = 1.5, divider = 1 })
local LIP = 3 -- units: the dark edge under a button
override("Size", { depth = LIP, depthSmall = LIP })
local outlines: { [string]: any } = {}
for name, width in { display = 2, title = 1.5, button = 1.5, number = 1.5, small = 1.25 } :: { [string]: number } do
	local style = table.clone((Theme.Text :: any)[name])
	style.stroke = width
	outlines[name] = style
end
override("Text", outlines)

local Icons = require(LihFolk.LihFolkUIIcons)
local Components = require(LihFolk.LihFolkUIComponents)

local Kit = {}

Kit.Theme = Theme
Kit.C = Components

Kit.Color = {
	gold = Theme.Palette.gold, -- the warm main colour, only for things the player can use
	goldDark = Theme.Roles.go.shade,
	ink = Theme.Palette.ink,
	line = Theme.Palette.line, -- thin outline of dark surfaces
	dusk = Theme.Palette.dusk,
	raised = Theme.Palette.duskRaised,
	sunken = Theme.Palette.duskSunken,
	textHi = Theme.Palette.textHi,
	textMid = Theme.Palette.textMid,
	good = Theme.Palette.positive,
	bad = Theme.Palette.negative,
	-- Moods of an alien. AlienPresenter shows them above the alien and should use the same colours.
	curious = rgb(150, 206, 128),
	warning = rgb(244, 150, 78),
	shy = rgb(122, 180, 226),
	calm = rgb(168, 178, 182),
	shiny = rgb(255, 240, 180),
	variant = rgb(132, 204, 220),
	gate = rgb(150, 200, 226), -- ways between the places
	medalGold = rgb(236, 196, 104),
	medalSilver = rgb(206, 212, 216),
	medalBronze = rgb(208, 146, 102),
}

-- Corners. `round` is for discs and dots, and for the big thumb buttons; everything else has small corners.
Kit.Radius = { panel = UDim.new(0, 10), card = UDim.new(0, 8), chip = Theme.Radius.pill, round = UDim.new(0.5, 0) }

local function luminance(color: Color3): number
	local function linear(value: number): number
		return if value <= 0.04045 then value / 12.92 else ((value + 0.055) / 1.055) ^ 2.4
	end
	return 0.2126 * linear(color.R) + 0.7152 * linear(color.G) + 0.0722 * linear(color.B)
end

-- Outline that belongs to a surface: dark round bright things, a thin light line round dark ones.
function Kit.edge(surface: Color3?): Color3
	return if surface and luminance(surface) > 0.18 then INK else Kit.Color.line
end

local READABLE = 4.5

-- The colour of a place or an event as text: as light as it takes to be read on slate and on the black of space.
function Kit.readable(color: Color3): Color3
	local floor = (luminance(Kit.Color.dusk) + 0.05) * READABLE - 0.05
	for step = 0, 10 do
		local lighter = color:Lerp(CREAM, step / 10)
		if luminance(lighter) >= floor then
			return lighter
		end
	end
	return CREAM
end

-- DisplayOrder of every layer. The windows of the LihFolk controller use 40 (dimmer) and 41.
Kit.Order = {
	marker = 5,
	hud = 10,
	catch = 12,
	popover = 20,
	reveal = 50,
	toast = 60,
	travel = 80,
	loading = 90,
}

-- Text sizes in units. Nothing is smaller than `small`.
Kit.TextSize = { small = 15, body = 17, number = 22, title = 26, hint = 32 }

-- Every icon has an emoji glyph; the ones painted by tools/paint/icons.py (Config/PaintIds.icons) are shown as pictures
-- wherever an icon stands alone, and in one-line texts of Kit.text and Kit.button (see inlineArt).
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
	skull = "💀",
}
for name, glyph in GLYPHS do
	Icons.Fallbacks[name] = { glyph = glyph, shape = "none", color = Color3.new(1, 1, 1) }
end

local ART: { [string]: string } = {} -- glyph -> picture
for name, uri in PaintIds.icons do
	local plain = string.match(uri, "^rbxassetid://%d+")
	if plain and GLYPHS[name] then
		ART[GLYPHS[name]] = plain
		Icons.register(name, plain)
	end
end
task.spawn(function()
	local list: { string } = {}
	for _, uri in ART do
		table.insert(list, uri)
	end
	ContentProvider:PreloadAsync(list :: any)
end)

-- Empty on purpose: the kiosk puts Pip's portrait there.
Icons.Fallbacks.kiosk = { glyph = "", shape = "none", color = Color3.new(1, 1, 1) }

-- "dot" is missing on purpose: the character is tiny, so the chip draws a disc.
local RARITY_GLYPHS: { [string]: string } = {
	leaf = "🌿",
	drop = "💧",
	gem = "💎",
	star = "⭐",
	skull = "💀",
}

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

function Kit.getScale(): number
	return scale
end

-- Pixels of the safe area. A disabled ScreenGui reports an old size, so nobody should ask their own.
function Kit.getArea(): Vector2
	return if reference then reference.AbsoluteSize else Vector2.zero
end

Kit.MENU_WIDTH = 134 -- units: the block of menu buttons in the top left corner on phones, with its gap
Kit.HUD_HEIGHT = 96 -- units: both rows in the top right corner

-- Pixels between the HUD and the edges of the safe area.
function Kit.hudMargin(): number
	return if Kit.isSmall() then 6 else 14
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

function Kit.box(parent: Instance, props: BoxProps): Frame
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
		Components.corner(frame, props.radius)
	end
	if props.stroke then
		Components.outline(frame, props.stroke, props.strokeColor or Kit.edge(props.color))
	end
	frame.Parent = parent
	return frame
end

-- Dark see-through surface for text above the world. Follows the player's transparency setting.
function Kit.glass(frame: Frame, transparency: number)
	local function apply()
		frame.BackgroundTransparency = transparency * GuiService.PreferredTransparency
	end
	GuiService:GetPropertyChangedSignal("PreferredTransparency"):Connect(apply)
	apply()
end

export type TextProps = {
	name: string,
	text: string?,
	size: number,
	calm: boolean?, -- quiet body font without outline
	color: Color3?,
	align: Enum.TextXAlignment?,
	box: UDim2?, -- fixed box; without it the label grows with its text
	maxWidth: number?, -- wraps at this width and grows downwards
	position: UDim2?,
	anchor: Vector2?,
	order: number?,
	z: number?,
}

local EM = "\u{2003}" -- a space as wide as the text is high: the room for a picture inside a text
local ART_SIZE = 1.08 -- picture height in text heights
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
		picture.Position = UDim2.fromScale(middle / size.X, top / size.Y)
		picture.Size = UDim2.fromScale(em * ART_SIZE / size.X, em * ART_SIZE / size.Y)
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
		end
		picture.Image = ART[glyph]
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
	label.FontFace = if props.calm then Theme.Fonts.body else Theme.Fonts.display
	label.TextSize = props.size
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
		-- Just enough to stand in front of the world; more looks like a sticker.
		local stroke = Instance.new("UIStroke")
		stroke.Color = Theme.Palette.ink
		stroke.Thickness = math.max(1, props.size * 0.05)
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
		art.Image = picture or ""
		art.ImageTransparency = label.TextTransparency
		art.ZIndex = label.ZIndex
		local size = label.TextSize / 0.82
		art.Size = UDim2.fromOffset(size, size)
		label.MaxVisibleGraphemes = if picture then 0 else -1
	end
	for _, property in { "Text", "TextSize", "TextTransparency", "ZIndex" } do
		label:GetPropertyChangedSignal(property):Connect(draw)
	end
	draw()
	art.Parent = label
end

function Kit.glyph(parent: Instance, name: string, glyph: string, size: number, order: number?): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.BackgroundTransparency = 1
	label.FontFace = Theme.Fonts.display
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextSize = size * 0.85
	label.Size = UDim2.fromOffset(size, size)
	label.Text = glyph
	label.LayoutOrder = order or 0
	addArt(label)
	label.Parent = parent
	return label
end

-- A painted icon of any size (text sizes end at 100), without a glyph behind it.
function Kit.picture(parent: Instance, name: string, icon: string): ImageLabel
	local art = Instance.new("ImageLabel")
	art.Name = name
	art.BackgroundTransparency = 1
	art.Size = UDim2.fromScale(1, 1)
	art.ScaleType = Enum.ScaleType.Fit
	art.Image = ART[GLYPHS[icon] or ""] or ""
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
		stroke = 1.5,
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
			label.FontFace = if symbol == CHECK then CHECK_FONT else Theme.Fonts.display
		end,
	}
end

-- The kit gives the text all the room beside the icon and centres it there, which pulls the two apart.
-- Here the text is only as wide as itself, so icon and text sit in the middle as one group.
local function centreContent(button: Components.Button)
	local label = button.label
	label.TextScaled = false
	label.TextWrapped = false
	label.AutomaticSize = Enum.AutomaticSize.X
	local function shrink()
		label.Size = UDim2.fromScale(0, 1)
	end
	local setText, setIcon = button.setText, button.setIcon
	button.setText = function(text: string)
		setText(text)
		shrink()
	end
	button.setIcon = function(name: string?)
		setIcon(name)
		shrink()
	end
	shrink()
end

local LARGE_BUTTON_TEXT = 20 -- design units, on computers and TVs

-- UITextSizeConstraint counts real pixels after UIScale, so text with a limit stays small on a big screen.
function Kit.liftLimit(label: TextLabel, size: number)
	local limit = label:FindFirstChildOfClass("UITextSizeConstraint")
	if limit then
		limit.MaxTextSize = size * math.max(1, scale)
	end
end

function Kit.growCaption(button: Components.Button)
	local label = button.label
	local phoneSize = label.TextSize
	Kit.onLayout(function()
		local size = if Kit.isSmall() then phoneSize else LARGE_BUTTON_TEXT
		label.TextSize = size
		Kit.liftLimit(label, size)
	end)
end

-- For labels that Kit does not make itself.
Kit.inlineArt = inlineArt

-- A slab button of the kit with our click sound and a low edge. setEnabled(false) needs a matching role (locked or done).
function Kit.button(props: Components.ButtonProps): Components.Button
	local onActivated = props.onActivated
	local own = table.clone(props)
	own.onActivated = function()
		AudioController.play("ui.click")
		if onActivated then
			onActivated()
		end
	end
	own.depth = LIP
	local button = Components.Button(own)
	button.setRole = function(role: LihTheme.RoleName)
		button.setSwatch(Theme.Roles[role])
	end
	-- A new button always has outlined text; this takes the outline off dark text.
	button.setSwatch(props.swatch or Theme.Roles[props.role or "go"])
	if props.icon then
		centreContent(button)
	end
	if props.textStyle == "small" then
		Kit.growCaption(button)
	end
	inlineArt(button.label)
	return button
end

-- The parts of the kit with a built-in shine, without it.

function Kit.card(props: Components.CardProps): Components.Card
	local card = Components.Card(props)
	local shine = card.root:FindFirstChildOfClass("UIGradient")
	if shine then
		shine:Destroy()
	end
	card.root.BackgroundColor3 = Kit.Color.raised
	local border = card.root:FindFirstChildOfClass("UIStroke")
	if border then
		border.Color = Kit.Color.line
	end
	return card
end

function Kit.progressBar(props: Components.ProgressBarProps): Components.ProgressBar
	local bar = Components.ProgressBar(props)
	local gloss = bar.root:FindFirstChild("Gloss", true)
	if gloss then
		gloss:Destroy()
	end
	return bar
end

function Kit.toggle(props: Components.ToggleProps): Components.Toggle
	local toggle = Components.Toggle(props)
	local knob = toggle.root:FindFirstChild("Knob")
	local shine = knob and knob:FindFirstChildOfClass("UIGradient")
	if knob and knob:IsA("Frame") and shine then
		shine:Destroy()
		knob.BackgroundColor3 = CREAM
	end
	-- "ON" stands on amber, "OFF" on dark slate.
	local word = toggle.root:FindFirstChild("State")
	if word and word:IsA("TextLabel") then
		local function paint()
			Kit.setOutlined(word, not toggle.get())
		end
		word:GetPropertyChangedSignal("Text"):Connect(paint)
		paint()
	end
	return toggle
end

-- Touch screens fade the engine's scroll bar out, so nobody sees that a list goes on. On phones this one stays.
local function addScrollMark(parent: Instance, list: ScrollingFrame)
	local mark = Kit.box(parent, {
		name = list.Name .. "ScrollMark",
		anchor = Vector2.new(1, 0),
		color = Theme.Palette.textLow,
		radius = Theme.Radius.pill,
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
			mark.Size = UDim2.new(0, 6, share, 0)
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
	frame.ScrollBarThickness = 8
	frame.ScrollBarImageColor3 = Theme.Palette.textLow
	frame.VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar
	frame.Selectable = false
	Components.pad(frame, 6, 10, 6, 6)
	local layout = Components.list(frame, Enum.FillDirection.Vertical, 10, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Top)
	Kit.onLayout(function()
		layout.Padding = UDim.new(0, if Kit.isSmall() then 6 else 10)
	end)
	frame.Parent = parent
	addScrollMark(parent, frame)
	return frame
end

-- Rarity -------------------------------------------------------------------

export type RarityChip = { root: Frame, set: (rarityId: string) -> (), setBig: (big: boolean) -> () }

-- Colour, symbol and word together, always.
function Kit.rarityChip(parent: Instance, order: number?, textSize: number?): RarityChip
	local wordSize = textSize or Kit.TextSize.small
	local root = Kit.box(parent, {
		name = "Rarity",
		size = UDim2.fromOffset(0, 26),
		order = order,
		color = Kit.Color.ink,
		radius = Theme.Radius.pill,
	})
	root.AutomaticSize = Enum.AutomaticSize.X
	local border = Components.outline(root, 1.5)
	Components.pad(root, 0, 10, 0, 6)
	Components.list(root, Enum.FillDirection.Horizontal, 4)
	local symbol = Kit.glyph(root, "Symbol", "", 20, 1)
	local dot = Kit.box(symbol, {
		name = "Dot",
		size = UDim2.fromScale(0.5, 0.5),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
		color = Kit.Color.textHi,
		radius = Kit.Radius.round,
	})
	local word = Kit.text(root, { name = "Word", size = wordSize, order = 2 })
	return {
		root = root,
		set = function(rarityId: string)
			local rarity = Rarities.byId[rarityId]
			if rarity == nil then
				return
			end
			root.BackgroundColor3 = rarity.colorDark:Lerp(Theme.Palette.ink, 0.55)
			border.Color = rarity.color
			local glyph = RARITY_GLYPHS[rarity.symbol]
			symbol.Text = glyph or ""
			dot.Visible = glyph == nil
			dot.BackgroundColor3 = rarity.color
			word.Text = rarity.name
			word.TextColor3 = rarity.color:Lerp(Color3.new(1, 1, 1), 0.3)
		end,
		setBig = function(big: boolean)
			local icon = if big then 30 else 20
			root.Size = UDim2.fromOffset(0, if big then 38 else 26)
			symbol.Size = UDim2.fromOffset(icon, icon)
			symbol.TextSize = icon * 0.85
			word.TextSize = if big then Kit.TextSize.title else wordSize
		end,
	}
end

-- Only the symbol of a rarity on a disc in its colour, for small cards. The word stands beside the big picture.
export type RarityMark = { root: Frame, set: (rarityId: string) -> () }

function Kit.rarityMark(parent: Instance, size: number): RarityMark
	local root = Kit.box(parent, {
		name = "RarityMark",
		size = UDim2.fromOffset(size, size),
		color = Kit.Color.ink,
		radius = Kit.Radius.round,
	})
	local border = Components.outline(root, 1.5)
	local symbol = Kit.glyph(root, "Symbol", "", size * 0.78)
	symbol.AnchorPoint = Vector2.new(0.5, 0.5)
	symbol.Position = UDim2.fromScale(0.5, 0.5)
	local dot = Kit.box(root, {
		name = "Dot",
		size = UDim2.fromScale(0.45, 0.45),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
		color = Kit.Color.textHi,
		radius = Kit.Radius.round,
	})
	return {
		root = root,
		set = function(rarityId: string)
			local rarity = Rarities.byId[rarityId]
			if rarity then
				local glyph = RARITY_GLYPHS[rarity.symbol]
				root.BackgroundColor3 = rarity.colorDark:Lerp(Theme.Palette.ink, 0.55)
				border.Color = rarity.color
				symbol.Text = glyph or ""
				dot.Visible = glyph == nil
				dot.BackgroundColor3 = rarity.color
			end
		end,
	}
end

-- Bright ring around the selected thing for gamepads, for buttons that do not come from the kit.
function Kit.focusRing(button: GuiButton, radius: UDim)
	local ring = Instance.new("Frame")
	ring.Name = "Focus"
	ring.BackgroundTransparency = 1
	ring.Size = UDim2.new(1, 8, 1, 8)
	ring.Position = UDim2.fromOffset(-4, -4)
	Components.corner(ring, UDim.new(radius.Scale, radius.Offset + 4))
	Components.outline(ring, 3, CREAM)
	button.SelectionImageObject = ring
end

-- Small tag such as "Shiny" or "Big". Returned label holds the text. A loud tag is filled with its colour.
function Kit.tag(parent: Instance, name: string, color: Color3, order: number, loud: boolean?): (Frame, TextLabel)
	local root = Kit.box(parent, {
		name = name,
		size = UDim2.fromOffset(0, 26),
		order = order,
		color = if loud then color else color:Lerp(Theme.Palette.ink, 0.72),
		radius = Theme.Radius.pill,
		stroke = 1.5,
		strokeColor = if loud then Kit.Color.ink else color,
	})
	root.AutomaticSize = Enum.AutomaticSize.X
	Components.pad(root, 0, 10, 0, 10)
	local label = Kit.text(root, {
		name = "Label",
		size = Kit.TextSize.small,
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

-- Shows a key, mouse button or gamepad button. nil hides it (touch).
function Kit.keyCap(parent: Instance, size: number, order: number?): KeyCap
	local root = Kit.box(parent, {
		name = "KeyCap",
		size = UDim2.fromOffset(size, size),
		order = order,
		color = CREAM,
		radius = UDim.new(0.2, 0),
		stroke = 1.5,
	})
	local label = Instance.new("TextLabel")
	label.Name = "Key"
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.FontFace = Theme.Fonts.display
	label.TextSize = size * 0.65
	label.TextColor3 = Theme.Palette.ink
	label.Parent = root
	local image = Instance.new("ImageLabel")
	image.Name = "Button"
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.ScaleType = Enum.ScaleType.Fit
	image.Parent = root

	local function set(key: Enum.KeyCode?)
		root.Visible = key ~= nil
		if key == nil then
			return
		end
		local isMouse = key == Enum.KeyCode.MouseLeftButton
		local picture = if isMouse then "" else UserInputService:GetImageForKeyCode(key)
		image.Image = picture
		image.Visible = picture ~= ""
		label.Visible = picture == ""
		local text = if isMouse then "🖱" else KEY_NAMES[key] or UserInputService:GetStringForKeyCode(key)
		label.Text = text
		-- Words like "Space" need a wider key.
		local isWord = not isMouse and #text > 1
		root.Size = UDim2.fromOffset(if isWord then size * (0.5 + 0.38 * #text) else size, size)
		-- Gamepad art brings its own shape and is made for dark backgrounds.
		root.BackgroundTransparency = if picture ~= "" then 1 else 0
		local stroke = root:FindFirstChildOfClass("UIStroke")
		if stroke then
			stroke.Enabled = picture == ""
		end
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
	local layout = Components.list(root, Enum.FillDirection.Vertical, 8, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Top)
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
