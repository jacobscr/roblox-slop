--!strict
-- Pip's kiosk: one window with the tabs Sell and Upgrade. Opens from the prompts at the kiosk and closes when
-- the player walks away. The server checks the distance and every price again.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Economy = require(Shared.Config.Economy)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)

local State = require(script.Parent.Parent.State)
local Kit = require(script.Parent.Kit)
local KioskSell = require(script.Parent.KioskSell)
local KioskUpgrade = require(script.Parent.KioskUpgrade)
local Windows = require(script.Parent.Windows)

local NAME = "Kiosk"
local POLL_SECONDS = 0.25
local TAB_WIDTH = 116

export type Tab = "sell" | "upgrade"

local Kiosk = {}

local window: Windows.Window? = nil
local pages: { [string]: { root: ScrollingFrame, draw: () -> (), first: () -> GuiObject? } } = {}
local tabButtons: { [string]: any } = {}
local balance: TextLabel? = nil
local current: Tab = "sell"
local pollToken = 0

local function draw()
	if balance then
		balance.Text = Format.compact(State.getStardust())
	end
	local page = pages[current]
	if page and window then
		page.draw()
		window.defaultSelection = page.first() or tabButtons[current].hit
		Windows.keepFocus(window)
	end
end

local function showTab(tab: Tab)
	current = tab
	for id, page in pages do
		page.root.Visible = id == tab
	end
	for id, button in tabButtons do
		button.setRole(if id == tab then "here" else "tab")
	end
	draw()
end

local function distanceTo(position: Vector3): number
	local character = (Players.LocalPlayer :: Player).Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then (root.Position - position).Magnitude else math.huge
end

local function watchDistance(position: Vector3)
	pollToken += 1
	local token = pollToken
	task.spawn(function()
		while token == pollToken and Windows.isOpen(NAME) do
			if distanceTo(position) > Economy.kioskRange then
				Windows.close(NAME)
				return
			end
			task.wait(POLL_SECONDS)
		end
	end)
end

-- Balance and tabs sit in the header, so the list gets the whole height on a phone.
local function buildHeader(created: Windows.Window)
	balance = Windows.headerPill(created, Kit.iconGlyph("stardust"), -1)
	local tabs: { { id: Tab, text: string } } = {
		{ id = "sell", text = Strings.get("kiosk.sell") },
		{ id = "upgrade", text = Strings.get("kiosk.upgrade") },
	}
	for index, tab in tabs do
		tabButtons[tab.id] = Kit.button({
			name = "Tab_" .. tab.id,
			text = tab.text,
			role = "tab",
			size = UDim2.fromOffset(TAB_WIDTH, 48),
			layoutOrder = index - 4,
			parent = created.corner,
			onActivated = function()
				showTab(tab.id)
			end,
		})
	end
end

local function onChanged(isOpen: boolean)
	if not isOpen then
		pollToken += 1
		KioskSell.reset()
	end
end

local function build()
	local created = Windows.create({
		name = NAME,
		title = Strings.get("kiosk.title"),
		size = Vector2.new(980, 660),
		onChanged = onChanged,
	})
	window = created
	pages.sell = KioskSell.build(created.body)
	pages.upgrade = KioskUpgrade.build(created.body)
	buildHeader(created)
end

-- position = where the kiosk stands; nil skips the distance check (Studio previews).
-- onlySells = a robot out in the field, without the Upgrade page.
function Kiosk.open(tab: Tab, position: Vector3?, onlySells: boolean?)
	if not State.isReady() then
		State.showError("loading")
		return
	end
	if window == nil then
		build()
	end
	tabButtons.upgrade.root.Visible = not onlySells
	showTab(tab)
	Windows.open(NAME)
	if position then
		watchDistance(position)
	end
end

function Kiosk.start()
	State.changed:Connect(function(key: string)
		if
			Windows.isOpen(NAME)
			and (key == "stardust" or key == "backpack" or key == "companion" or key == "gear" or key == "treats" or key == "activeTreat")
		then
			draw()
		end
	end)
end

return Kiosk
