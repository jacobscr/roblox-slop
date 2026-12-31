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
local Pip = require(script.Parent.Pip)
local Windows = require(script.Parent.Windows)

local C = Kit.C
local NAME = "Kiosk"
local POLL_SECONDS = 0.25
local TAB_WIDTH = 116
local BALANCE_WIDTH = 136
local CLUSTER_GAP = 14
-- The closed tab: a dark part of the orange header, but still a raised button with bright text.
local CLOSED_TAB = {
	top = Color3.fromHex("#B9480A"),
	bottom = Color3.fromHex("#A03D07"),
	shade = Color3.fromHex("#6E2904"),
	text = Color3.new(1, 1, 1),
	textStroke = Kit.Color.ink,
}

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
		if id == tab then
			button.setRole("done") -- pale: this is where you are
		else
			button.setSwatch(CLOSED_TAB)
		end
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
	local cluster = created.closeButton.root.Parent :: Instance
	local purse = Kit.box(cluster, {
		name = "Balance",
		size = UDim2.fromOffset(BALANCE_WIDTH, 44),
		order = -3,
		color = Kit.Color.sunken,
		radius = UDim.new(0.5, 0),
		stroke = 2.5,
	})
	local spacing = cluster:FindFirstChildOfClass("UIListLayout")
	if spacing then
		spacing.Padding = UDim.new(0, CLUSTER_GAP) -- a slip beside "Upgrade" must not close the window
	end
	C.list(purse, Enum.FillDirection.Horizontal, 5)
	Kit.glyph(purse, "Icon", Kit.iconGlyph("stardust"), 24, 1)
	balance = Kit.text(purse, { name = "Value", size = 22, order = 2 })

	local tabs: { { id: Tab, text: string } } = {
		{ id = "sell", text = Strings.get("kiosk.sell") },
		{ id = "upgrade", text = Strings.get("kiosk.upgrade") },
	}
	for index, tab in tabs do
		tabButtons[tab.id] = Kit.button({
			name = "Tab_" .. tab.id,
			text = tab.text,
			textStyle = "small",
			depth = 4,
			size = UDim2.fromOffset(TAB_WIDTH, 52),
			layoutOrder = index - 3,
			parent = cluster,
			onActivated = function()
				showTab(tab.id)
			end,
		})
	end

	local icon = created.header:FindFirstChild("Icon_kiosk", true)
	if icon and icon:IsA("GuiObject") then
		local pip = Pip.new(icon, 50)
		pip.root.AnchorPoint = Vector2.new(0.5, 0.5)
		pip.root.Position = UDim2.fromScale(0.5, 0.5)
	end

	local title = created.header:FindFirstChild("Title", true)
	if title and title:IsA("TextLabel") then
		local taken = BALANCE_WIDTH + TAB_WIDTH * 2 + 52 + CLUSTER_GAP * 4 + 8
		title.Size = UDim2.new(1, -(title.Position.X.Offset + taken + 8), title.Size.Y.Scale, title.Size.Y.Offset)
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
		theme = "shop",
		icon = "kiosk",
		size = Vector2.new(860, 580),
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
