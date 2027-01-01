--!strict
-- Settings, one switch per line. The server keeps them; State.setSetting shows the change at once.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Economy = require(Shared.Config.Economy)
local Strings = require(Shared.Config.Strings)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local Motion = require(script.Parent.Parent.Util.Motion)
local Kit = require(script.Parent.Kit)
local Windows = require(script.Parent.Windows)

local NAME = "Settings"
local ROW_HEIGHT = 64

type RowDef = { id: Types.SettingId, glyph: string }
local ROWS: { RowDef } = {
	{ id = "tapToggle", glyph = "tap" },
	{ id = "autoCatch", glyph = "auto" },
	{ id = "leftHanded", glyph = "left" },
	{ id = "music", glyph = "music" },
	{ id = "sounds", glyph = "sounds" },
	{ id = "calm", glyph = "calm" },
}

local SettingsMenu = {}

type Row = { id: Types.SettingId, root: Frame, toggle: any, glyph: TextLabel, title: TextLabel, note: TextLabel, hit: TextButton }

local window: Windows.Window? = nil
local rows: { Row } = {}

-- Settings that live on this device, not in a controller that reads State by itself.
local function apply()
	AudioController.setVolume(if State.getSetting("sounds") then 1 else 0)
	AudioController.setMusic(State.getSetting("music"))
	Motion.setReduced(State.getSetting("calm"))
	pcall(function()
		Kit.Theme.setReducedMotion(if State.getSetting("calm") then true else nil)
	end)
end

local function draw()
	local touch = InputController.kind() == "touch"
	for _, row in rows do
		-- Only what does something here: the round button is for fingers, and without a song there is nothing to switch.
		row.root.Visible = not (row.id == "leftHanded" and not touch) and not (row.id == "music" and not AudioController.hasMusic())
		local words = if row.id == "tapToggle" and not touch then "clickToggle" else row.id
		row.title.Text = Strings.get("settings." .. words)
		if row.id == "tapToggle" then
			row.glyph.Text = Kit.iconGlyph(if touch then "tap" else "click")
		end
		row.toggle.set(State.getSetting(row.id), true)
		local locked = row.id == "autoCatch" and not State.isAutoCatchUnlocked()
		row.toggle.root.Visible = not locked
		local profile = State.getProfile()
		row.note.Text = if locked
			then `{Kit.iconGlyph("lock")} {Strings.get("settings.autoLocked", {
				count = if profile then profile.stats.catches else 0,
				goal = Economy.autoCatch.totalCatches,
			})}`
			else Strings.get("settings." .. words .. ".note")
	end
end

local function newRow(parent: Instance, def: RowDef, order: number): Row
	local card = Kit.card({ name = def.id, size = UDim2.new(1, 0, 0, ROW_HEIGHT), layout = "none", padding = 0, layoutOrder = order, parent = parent })
	local content = card.content
	local glyph = Kit.glyph(content, "Icon", Kit.iconGlyph(def.glyph), 38)
	glyph.AnchorPoint = Vector2.new(0, 0.5)
	glyph.Position = UDim2.new(0, 14, 0.5, 0)
	local title = Kit.text(content, {
		name = "Title",
		size = 21,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -180, 0, 27),
		position = UDim2.fromOffset(64, 6),
	})
	local note = Kit.text(content, {
		name = "Note",
		size = 18,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -180, 0, 22),
		position = UDim2.fromOffset(64, 34),
	})
	local toggle = Kit.toggle({
		value = State.getSetting(def.id),
		anchor = Vector2.new(1, 0.5),
		position = UDim2.new(1, -14, 0.5, 0),
		parent = content,
		onChanged = function(on: boolean)
			State.setSetting(def.id, on)
		end,
	})
	toggle.hit.Selectable, toggle.hit.Interactable = false, false
	-- The whole line is the target.
	local hit = Instance.new("TextButton")
	hit.Name = "Hit"
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.BackgroundTransparency = 1
	hit.Size = UDim2.fromScale(1, 1)
	hit.ZIndex = 20
	Kit.focusRing(hit, Kit.Radius.card)
	hit.Activated:Connect(function()
		if def.id == "autoCatch" and not State.isAutoCatchUnlocked() then
			AudioController.play("ui.error")
			return
		end
		AudioController.play("ui.click")
		toggle.set(not toggle.get())
	end)
	hit.Parent = content
	return { id = def.id, root = card.root, glyph = glyph, title = title, toggle = toggle, note = note, hit = hit }
end

local function build()
	local created = Windows.create({
		name = NAME,
		title = Strings.get("settings.title"),
		theme = "neutral",
		icon = "settings",
		size = Vector2.new(720, 450),
		onChanged = function() end,
	})
	window = created
	local list = Kit.scroller(created.body, "List")
	for index, def in ROWS do
		rows[index] = newRow(list, def, index)
	end
	created.defaultSelection = rows[1].hit
end

function SettingsMenu.open()
	if not State.isReady() then
		State.showError("loading")
		return
	end
	if window == nil then
		build()
	end
	draw()
	Windows.open(NAME)
end

function SettingsMenu.toggle()
	if Windows.isOpen(NAME) then
		Windows.close(NAME)
	else
		SettingsMenu.open()
	end
end

function SettingsMenu.start()
	InputController.kindChanged:Connect(function()
		if Windows.isOpen(NAME) then
			draw()
		end
	end)
	State.changed:Connect(function(key: string)
		if key == "settings" or key == "profile" then
			apply()
		end
		if Windows.isOpen(NAME) and (key == "settings" or key == "stats") then
			draw()
		end
	end)
end

return SettingsMenu
