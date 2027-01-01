--!strict
-- What a resident says when the player talks to them: a card at the bottom with their picture, one sentence, the
-- reward and two buttons at most. ResidentController decides what there is to say.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Residents = require(Shared.Config.Residents)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local Format = require(Shared.Logic.Format)
local ResidentQuests = require(Shared.Logic.ResidentQuests)

local InputController = require(script.Parent.Parent.Controllers.InputController)
local ResidentController = require(script.Parent.Parent.Controllers.ResidentController)
local TravelController = require(script.Parent.Parent.Controllers.TravelController)
local State = require(script.Parent.Parent.State)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local Pip = require(script.Parent.Pip)
local Portrait = require(script.Parent.Portrait)

local C = Kit.C
local ID = "resident"
local PICTURE = 92
local WIDTH, HEIGHT = 580, 214
local TEXT_HEIGHT, LONG_TEXT = 52, 88 -- two lines above a reward, four without one
local CLOSE_WIDTH = 170

type Info = ResidentController.Dialogue
type Chip = { root: Frame, glyph: TextLabel, text: TextLabel }
type View = {
	gui: ScreenGui,
	root: Frame,
	motion: UIScale,
	portrait: Portrait.Portrait,
	pip: Pip.Pip,
	name: TextLabel,
	text: TextLabel,
	bar: any,
	chips: { Chip },
	main: any,
	other: any,
}

local Dialogue = {}

local view: View? = nil
local pictured = "" -- resident in the picture
local current: Info? = nil
local stopLeaving = function() end

function Dialogue.close()
	local v = view
	if current == nil or v == nil then
		return
	end
	current = nil
	Menus.closed(ID)
	ResidentController.endDialogue()
	stopLeaving = Kit.leave(v.root, v.motion, function()
		v.gui.Enabled = false
	end)
end

function Dialogue.confirm()
	local info = current
	if info == nil then
		return
	end
	Dialogue.close()
	if info.view == "offer" then
		task.spawn(ResidentController.accept, info.id)
	elseif info.view == "ready" then
		task.spawn(ResidentController.claim, info.id)
	end
end

local function build(): View
	local gui = Kit.screen("Dialogue", Kit.Order.popover)
	gui.Enabled = false
	local slot = Kit.box(gui, { name = "Slot", anchor = Vector2.new(0.5, 1) })
	Kit.fit(slot)
	local root = Kit.box(slot, { name = "Card", color = Kit.Color.dusk, radius = Kit.Radius.panel, stroke = 2 })
	-- Swallows clicks beside the buttons, so they do not go to the world.
	root.Active = true

	local plate = Kit.box(root, {
		name = "Plate",
		size = UDim2.fromOffset(PICTURE + 16, PICTURE + 16),
		position = UDim2.fromOffset(16, 18),
		color = Kit.Color.sunken,
		radius = Kit.Radius.card,
		stroke = 1.5,
	})
	local portrait = Portrait.new(plate)
	portrait.frame.Size = UDim2.fromOffset(PICTURE, PICTURE)
	local pip = Pip.new(plate, PICTURE)
	for _, picture in { portrait.frame, pip.root } :: { GuiObject } do
		picture.AnchorPoint = Vector2.new(0.5, 0.5)
		picture.Position = UDim2.fromScale(0.5, 0.5)
	end

	local left = PICTURE + 16 + 16 + 16
	local name = Kit.text(root, {
		name = "Name",
		size = 24,
		color = Kit.Color.gold,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -(left + 16), 0, 30),
		position = UDim2.fromOffset(left, 14),
	})
	local text = Kit.text(root, {
		name = "Text",
		size = 21,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -(left + 16), 0, TEXT_HEIGHT),
		position = UDim2.fromOffset(left, 44),
	})
	text.TextWrapped = true
	text.TextYAlignment = Enum.TextYAlignment.Top
	local bar = Kit.progressBar({ name = "Progress", role = "info", size = UDim2.new(1, -(CLOSE_WIDTH + 54), 0, 28), parent = root })
	bar.root.Position = UDim2.new(0, 20, 1, -54) -- beside the only button of a running quest

	local row = Kit.box(root, { name = "Reward", size = UDim2.new(1, -(left + 16), 0, 34), position = UDim2.fromOffset(left, 98) })
	C.list(row, Enum.FillDirection.Horizontal, 8, Enum.HorizontalAlignment.Left)
	local chips: { Chip } = {}
	for index = 1, 2 do
		local chip = Kit.box(row, {
			name = "Item" .. index,
			size = UDim2.fromOffset(0, 32),
			order = index,
			color = Kit.Color.sunken,
			radius = Kit.Radius.chip,
			stroke = 1.5,
		})
		chip.AutomaticSize = Enum.AutomaticSize.X
		C.pad(chip, 0, 12, 0, 6)
		C.list(chip, Enum.FillDirection.Horizontal, 4)
		chips[index] = {
			root = chip,
			glyph = Kit.glyph(chip, "Icon", "", 26, 1),
			text = Kit.text(chip, { name = "Word", size = 18, order = 2 }),
		}
	end

	local buttons = Kit.box(root, {
		name = "Buttons",
		size = UDim2.new(1, -32, 0, 56),
		position = UDim2.new(0.5, 0, 1, -14),
		anchor = Vector2.new(0.5, 1),
	})
	C.list(buttons, Enum.FillDirection.Horizontal, 14, Enum.HorizontalAlignment.Right)
	local other = Kit.button({
		name = "Close",
		text = "",
		textStyle = "small",
		role = "neutral",
		depth = 4,
		size = UDim2.fromOffset(CLOSE_WIDTH, 52),
		layoutOrder = 1,
		parent = buttons,
		onActivated = Dialogue.close,
	})
	local main = Kit.button({
		name = "Confirm",
		text = "",
		textStyle = "small",
		role = "go",
		depth = 4,
		size = UDim2.fromOffset(200, 52),
		layoutOrder = 2,
		parent = buttons,
		onActivated = Dialogue.confirm,
	})
	-- Which keys do the same as the two buttons.
	local mainKey, otherKey = Kit.keyCap(main.root, 22), Kit.keyCap(other.root, 22)
	for _, key in { mainKey, otherKey } do
		key.root.AnchorPoint = Vector2.new(0.5, 0.5) -- on the corner, clear of the words
		key.root.Position = UDim2.fromOffset(10, 2)
		key.root.ZIndex = 12
	end
	local function drawKeys()
		local kind = InputController.kind()
		mainKey.set(if kind == "gamepad" then Enum.KeyCode.ButtonA elseif kind == "keyboard" then Enum.KeyCode.Return else nil)
		otherKey.set(if kind == "gamepad" then Enum.KeyCode.ButtonB elseif kind == "keyboard" then Enum.KeyCode.Q else nil)
	end
	InputController.kindChanged:Connect(drawKeys)
	drawKeys()

	Kit.onLayout(function()
		local small = Kit.isSmall()
		slot.Size = UDim2.fromOffset(if small then 440 else WIDTH, HEIGHT)
		slot.Position = UDim2.new(0.5, 0, 1, if small then -8 else -56)
	end)
	return {
		gui = gui,
		root = root,
		motion = Kit.motionScale(root),
		portrait = portrait,
		pip = pip,
		name = name,
		text = text,
		bar = bar,
		chips = chips,
		main = main,
		other = other,
	}
end

local function show(info: Info)
	local v = view or build()
	view = v
	stopLeaving()
	current = info

	local def = Residents.byId[info.id]
	local look = if def then def.alien else nil
	v.portrait.frame.Visible = look ~= nil
	v.pip.root.Visible = look == nil
	if look and pictured ~= info.id then
		pictured = info.id
		task.spawn(v.portrait.showLook, look) -- may wait for the model the first time
	end
	local robot = if def then def.robot else nil
	if robot then
		v.pip.setColors(robot.shell, robot.trim, robot.light)
	end
	v.name.Text = info.name
	local open = info.view == "offer" or info.view == "ready"
	-- While a quest is running the bar tells how far it is, so the words can help instead.
	v.text.Text = if info.view == "active" then `{info.short}. {info.hint}` else info.text
	v.text.Size = UDim2.new(v.text.Size.X, UDim.new(0, if open then TEXT_HEIGHT else LONG_TEXT))
	v.bar.root.Visible = info.view == "active"
	v.bar.setValue(info.progress / math.max(info.goal, 1))
	v.bar.setText(`{info.progress} / {info.goal}`)

	local reward = if def then ResidentQuests.reward(def.quest, State.getStats().rocketTier) else info.stardust
	local treat = if info.treat then Treats.byId[info.treat] else nil
	v.chips[1].root.Visible = open
	v.chips[1].glyph.Text = Kit.iconGlyph("stardust")
	v.chips[1].text.Text = `+{Format.commas(reward)}`
	v.chips[2].root.Visible = open and treat ~= nil
	if treat then
		v.chips[2].glyph.Text = Kit.iconGlyph(treat.id)
		v.chips[2].text.Text = `{treat.name} ×{info.treatCount}`
	end

	v.main.root.Visible = open
	v.main.setText(Strings.get(if info.view == "ready" then "resident.handIn" else "resident.accept"))
	v.other.setText(Strings.get(if open then "resident.later" else "resident.bye"))
	v.gui.Enabled = true
	Kit.bump(v.motion, 0.85)
	Menus.opened(ID, Dialogue.close, if open then Dialogue.confirm else Dialogue.close)
end

function Dialogue.start()
	ResidentController.setDialogueHandler(show)
	TravelController.travelStarted:Connect(Dialogue.close)
end

return Dialogue
