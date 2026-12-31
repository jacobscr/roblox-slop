--!strict
-- Adapter between Star Pals and the LihFolk UI kit (required from ReplicatedStorage, never copied).
-- Owns: colours of our game on top of the kit theme, layer order, the one scale rule (docs/recherche/ui-regeln.md,
-- section 1), text, icons, key caps and rarity chips. Sizes are "units": phone pixels at a safe area of 730 x 334.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.StarPals.Shared
local Rarities = require(Shared.Config.Rarities)

local AudioController = require(script.Parent.Parent.Controllers.AudioController)

local LihFolk = ReplicatedStorage.LihFolk.UI
local Theme = require(LihFolk.LihFolkUITheme)
local Icons = require(LihFolk.LihFolkUIIcons)
local Components = require(LihFolk.LihFolkUIComponents)

local rgb = Color3.fromRGB

local Kit = {}

Kit.Theme = Theme
Kit.C = Components

Kit.Color = {
	gold = rgb(255, 214, 90), -- only for things the player can use
	goldDark = rgb(176, 112, 16),
	ink = Theme.Palette.ink,
	dusk = Theme.Palette.dusk,
	sunken = Theme.Palette.duskSunken,
	textHi = Theme.Palette.textHi,
	textMid = Theme.Palette.textMid,
	good = Theme.Palette.positive,
	bad = Theme.Palette.negative,
	-- The same three colours AlienPresenter shows above the alien.
	curious = rgb(255, 120, 170),
	warning = rgb(255, 140, 70),
	shy = rgb(110, 170, 255),
	calm = rgb(190, 184, 226),
}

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

-- Icons ship as emoji glyphs: the engine brings its own emoji font, so they look the same everywhere.
-- Icons.register(name, "rbxassetid://...") replaces any of them with real art later.
local GLYPHS: { [string]: string } = {
	stardust = "✨",
	pack = "🎒",
	beamer = "🔦",
	scanner = "📡",
	rocket = "🚀",
	chances = "🎲",
	treat = "🍬",
	speedy_snack = "🥨",
	star_candy = "🍬",
	moon_cake = "🥮",
	kiosk = "🤖",
	lock = "🔒",
	star = "⭐",
}
for name, glyph in GLYPHS do
	Icons.Fallbacks[name] = { glyph = glyph, shape = "none", color = Color3.new(1, 1, 1) }
end

local RARITY_GLYPHS: { [string]: string } = {
	dot = "•",
	leaf = "🍃",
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
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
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
	strokeColor: Color3?,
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
		Components.outline(frame, props.stroke, props.strokeColor)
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
		-- Round fonts close their counters above about 7 % of the text size.
		local stroke = Instance.new("UIStroke")
		stroke.Color = Theme.Palette.ink
		stroke.Thickness = math.max(1, props.size * 0.075)
		stroke.LineJoinMode = Enum.LineJoinMode.Round
		stroke.Parent = label
	end
	label.Parent = parent
	return label
end

-- An emoji or symbol without an outline, centred in a square.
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
	label.Parent = parent
	return label
end

function Kit.iconGlyph(name: string): string
	return GLYPHS[name] or "?"
end

-- A slab button of the kit with our click sound. setEnabled(false) needs a matching role (locked or done).
function Kit.button(props: Components.ButtonProps): Components.Button
	local onActivated = props.onActivated
	local own = table.clone(props)
	own.onActivated = function()
		AudioController.play("ui.click")
		if onActivated then
			onActivated()
		end
	end
	return Components.Button(own)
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
	Components.list(frame, Enum.FillDirection.Vertical, 10, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Top)
	frame.Parent = parent
	return frame
end

-- Rarity -------------------------------------------------------------------

export type RarityChip = { root: Frame, set: (rarityId: string) -> () }

-- Colour, symbol and word together, always.
function Kit.rarityChip(parent: Instance, order: number?): RarityChip
	local root = Kit.box(parent, {
		name = "Rarity",
		size = UDim2.fromOffset(0, 26),
		order = order,
		color = Kit.Color.ink,
		radius = Theme.Radius.pill,
	})
	root.AutomaticSize = Enum.AutomaticSize.X
	local border = Components.outline(root, 2)
	Components.pad(root, 0, 10, 0, 6)
	Components.list(root, Enum.FillDirection.Horizontal, 4)
	local symbol = Kit.glyph(root, "Symbol", "", 20, 1)
	local word = Kit.text(root, { name = "Word", size = Kit.TextSize.small, order = 2 })
	return {
		root = root,
		set = function(rarityId: string)
			local rarity = Rarities.byId[rarityId]
			if rarity == nil then
				return
			end
			root.BackgroundColor3 = rarity.colorDark:Lerp(Theme.Palette.ink, 0.55)
			border.Color = rarity.color
			symbol.Text = RARITY_GLYPHS[rarity.symbol] or "•"
			symbol.TextColor3 = if rarity.symbol == "dot" then rarity.color else Color3.new(1, 1, 1)
			word.Text = rarity.name
			word.TextColor3 = rarity.color:Lerp(Color3.new(1, 1, 1), 0.3)
		end,
	}
end

-- Small tag such as "Shiny" or "Big". Returned label holds the text.
function Kit.tag(parent: Instance, name: string, color: Color3, order: number): (Frame, TextLabel)
	local root = Kit.box(parent, {
		name = name,
		size = UDim2.fromOffset(0, 26),
		order = order,
		color = color:Lerp(Theme.Palette.ink, 0.72),
		radius = Theme.Radius.pill,
		stroke = 2,
		strokeColor = color,
	})
	root.AutomaticSize = Enum.AutomaticSize.X
	Components.pad(root, 0, 10, 0, 10)
	local label = Kit.text(root, {
		name = "Label",
		size = Kit.TextSize.small,
		position = UDim2.fromScale(0, 0.5),
		anchor = Vector2.new(0, 0.5),
	})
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
		color = Color3.new(1, 1, 1),
		radius = UDim.new(0.25, 0),
		stroke = 2,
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
	return GuiService.ReducedMotionEnabled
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

-- Shared stack at the top for Pip and announcements ------------------------------

local topStack: Frame? = nil

-- Top centre; on phones top left, because the HUD row on the right needs the width.
function Kit.topStack(): Frame
	if topStack then
		return topStack
	end
	local gui = Kit.screen("Top", Kit.Order.hud)
	local root = Kit.box(gui, { name = "TopStack", size = UDim2.fromOffset(340, 0) })
	root.AutomaticSize = Enum.AutomaticSize.Y
	local layout = Components.list(root, Enum.FillDirection.Vertical, 8, Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Top)
	Kit.fit(root)
	Kit.onLayout(function()
		local small = Kit.isSmall()
		root.AnchorPoint = Vector2.new(if small then 0 else 0.5, 0)
		root.Position = if small then UDim2.fromOffset(8, 6) else UDim2.new(0.5, 0, 0, 12)
		layout.HorizontalAlignment = if small then Enum.HorizontalAlignment.Left else Enum.HorizontalAlignment.Center
	end)
	topStack = root
	return root
end

return Kit
