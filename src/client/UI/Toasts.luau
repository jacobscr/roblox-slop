--!strict
-- Short messages (at most three, on phones two; equal ones are counted), the banner for legendary and mythic catches of other
-- players, and the two "unlocked" messages for Quick Catch and Auto Catch.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Economy = require(Shared.Config.Economy)
local Rarities = require(Shared.Config.Rarities)
local Strings = require(Shared.Config.Strings)

local State = require(script.Parent.Parent.State)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local CatchView = require(script.Parent.CatchView)
local FlightController = require(script.Parent.Parent.Controllers.FlightController)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local Thumb = require(script.Parent.Thumb)
local TreatMenu = require(script.Parent.TreatMenu)

local C = Kit.C
local MAX_TOASTS = 3
local MAX_SMALL = 2 -- on phones the catch button starts below the second one
local MAX_CATCHING = 1 -- phones during a catch: "Stop" starts below the first one
local TOAST_SECONDS = 2.5
local FLIGHT_SIDE = 250 -- units kept free for the flight buttons of a phone
local TOAST_TOP = 112 -- units: below the HUD buttons
local TOAST_TOP_CATCH = 54 -- phones during a catch: the HUD buttons are gone, but "Stop" needs the room below
local BANNER_SECONDS = 5
local BANNER_PAUSE = 0.3 -- between two of them, longer than the exit
local BANNER_QUEUE = 3

local LOOKS: { [string]: { symbol: string, color: Color3 } } = {
	info = { symbol = "i", color = Kit.Color.calm },
	success = { symbol = "✓", color = Kit.Color.good },
	error = { symbol = "!", color = Kit.Color.bad },
}

local Toasts = {}

type Slot = {
	root: Frame,
	border: UIStroke,
	badge: Kit.Badge,
	label: TextLabel,
	motion: UIScale,
	text: string, -- "" = free
	count: number,
	token: number,
	order: number,
	stopLeaving: () -> (),
}

local function newSlot(parent: Frame): Slot
	local root = Kit.box(parent, { name = "Toast", size = UDim2.fromOffset(0, 40), color = Kit.Color.dusk, radius = Kit.Radius.panel })
	root.AutomaticSize = Enum.AutomaticSize.XY
	root.Visible = false
	Kit.glass(root, 0.08)
	local border = C.outline(root, 2, Kit.Color.line)
	C.pad(root, 8, 14, 8, 10)
	C.list(root, Enum.FillDirection.Horizontal, 7)
	local badge = Kit.badge(root, "Badge", 22, 1)
	local label = Kit.text(root, { name = "Text", size = Kit.TextSize.body, align = Enum.TextXAlignment.Left, maxWidth = 260, order = 2 })
	return {
		root = root,
		border = border,
		badge = badge,
		label = label,
		motion = Kit.motionScale(root),
		text = "",
		count = 0,
		token = 0,
		order = 0,
		stopLeaving = function() end,
	}
end

local function startToasts()
	local gui = Kit.screen("Toasts", Kit.Order.toast)
	local stack = Kit.box(gui, { name = "Stack", size = UDim2.fromOffset(320, 0) })
	stack.AutomaticSize = Enum.AutomaticSize.Y
	Kit.fit(stack)
	local layout = C.list(stack, Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Right, Enum.VerticalAlignment.Top)

	local slots: { Slot } = {}
	local function limit(): number
		if not Kit.isSmall() then
			return MAX_TOASTS
		end
		return if CatchView.isCatching(CatchView.get().stage) then MAX_CATCHING else MAX_SMALL
	end

	-- With a window open the HUD corner is covered, so messages move to the lower edge. The treat chooser is only
	-- a column on the right, so they stay beside it.
	local function place()
		if TreatMenu.isOpen() then
			stack.AnchorPoint = Vector2.new(1, 1)
			stack.Position = UDim2.new(1, -(TreatMenu.WIDTH + 20) * Kit.getScale(), 1, -10)
			layout.HorizontalAlignment = Enum.HorizontalAlignment.Right
			return
		end
		-- A catch begins while several messages show: only the newest one stays.
		local newest = 0
		for _, slot in slots do
			newest = math.max(newest, if slot.text ~= "" then slot.order else 0)
		end
		if limit() == MAX_CATCHING then
			for _, slot in slots do
				if slot.text ~= "" and slot.order < newest then
					slot.token += 1
					slot.text = ""
					slot.root.Visible = false
				end
			end
		end
		local open = Menus.isAnyOpen()
		local catching = Kit.isSmall() and CatchView.isCatching(CatchView.get().stage)
		local top = if catching then TOAST_TOP_CATCH else TOAST_TOP
		-- While flying on a phone the right side belongs to the buttons.
		local side = if Kit.isSmall() and FlightController.isActive() then FLIGHT_SIDE * Kit.getScale() else 8
		stack.AnchorPoint = if open then Vector2.new(0.5, 1) else Vector2.new(1, 0)
		stack.Position = if open then UDim2.new(0.5, 0, 1, -10) else UDim2.new(1, -side, 0, top * Kit.getScale())
		layout.HorizontalAlignment = if open then Enum.HorizontalAlignment.Center else Enum.HorizontalAlignment.Right
	end
	Menus.changed:Connect(place)
	CatchView.changed:Connect(place)
	Kit.onLayout(place)
	FlightController.stateChanged:Connect(place)

	for _ = 1, MAX_TOASTS do
		table.insert(slots, newSlot(stack))
	end
	local counter = 0

	-- The same message again, otherwise a free slot while there is room, otherwise the oldest one.
	local function pick(text: string): Slot
		local free: Slot? = nil
		local oldest: Slot? = nil
		local used = 0
		for _, slot in slots do
			if slot.text == text then
				return slot
			elseif slot.text == "" then
				free = free or slot
			else
				used += 1
				if oldest == nil or slot.order < oldest.order then
					oldest = slot
				end
			end
		end
		if free and used < limit() then
			return free
		end
		return oldest or slots[1]
	end

	State.toast:Connect(function(toast: State.Toast)
		local text = Strings.get(toast.key, toast.values)
		local look = LOOKS[toast.kind] or LOOKS.info
		local slot = pick(text)
		local again = slot.text == text
		counter += 1
		slot.token += 1
		slot.count = if again then slot.count + 1 else 1
		slot.text = text
		if not again then
			slot.order = counter
			slot.root.LayoutOrder = counter
		end
		slot.stopLeaving()
		slot.border.Color = look.color
		slot.badge.set(look.symbol, look.color)
		slot.label.Text = if slot.count > 1 then `{text} ×{slot.count}` else text
		slot.root.Visible = true
		Kit.bump(slot.motion, if again then 1.08 else 0.7)

		if toast.kind == "error" then
			AudioController.play("ui.error")
		elseif not Menus.isAnyOpen() then
			AudioController.play("ui.toast") -- windows already play their own sound for a purchase
		end

		local token = slot.token
		task.delay(TOAST_SECONDS, function()
			if token ~= slot.token then
				return
			end
			slot.stopLeaving = Kit.leave(slot.root, slot.motion, function()
				slot.root.Visible = false
				slot.text = ""
			end)
		end)
	end)
end

-- One line in the chat, for everyone including the catcher.
local function writeChat(info: State.AnnounceInfo)
	local alien, rarity = Aliens.byId[info.alien], Rarities.byId[info.rarity]
	local channels = TextChatService:FindFirstChild("TextChannels")
	local channel = channels and channels:FindFirstChild("RBXGeneral")
	if alien and rarity and channel and channel:IsA("TextChannel") then
		local text = Strings.get("announce." .. rarity.id, { player = info.player, name = alien.name })
		-- A display name must not bring its own tags.
		local safe = string.gsub(text, "[<>&]", { ["<"] = "&lt;", [">"] = "&gt;", ["&"] = "&amp;" })
		channel:DisplaySystemMessage(`<font color="#{rarity.color:ToHex()}">{safe}</font>`)
	end
end

local function startBanner()
	local root = Kit.box(Kit.topStack(), {
		name = "Announcement",
		size = UDim2.new(1, 0, 0, 0),
		order = 2,
		color = Kit.Color.dusk,
		radius = Kit.Radius.panel,
	})
	root.AutomaticSize = Enum.AutomaticSize.Y
	root.Visible = false
	Kit.glass(root, 0.08)
	local border = C.outline(root, 2, Kit.Color.line)
	local motion = Kit.motionScale(root)
	C.pad(root, 8, 12)
	C.list(root, Enum.FillDirection.Horizontal, 8, Enum.HorizontalAlignment.Left)
	local thumb = Thumb.new(root, 40, 1)
	local label = Kit.text(root, { name = "Text", size = Kit.TextSize.body, align = Enum.TextXAlignment.Left, maxWidth = 262, order = 2 })

	local queue: { State.AnnounceInfo } = {}
	local running = false

	local function run()
		running = true
		while #queue > 0 do
			local info = table.remove(queue, 1) :: State.AnnounceInfo
			local alien = Aliens.byId[info.alien]
			local rarity = Rarities.byId[info.rarity]
			if alien and rarity then
				thumb.show(alien, true) -- the line names it anyway
				label.Text = Strings.get("announce." .. rarity.id, { player = info.player, name = alien.name })
				border.Color = rarity.color
				root.Visible = true
				Kit.bump(motion, 0.7)
				AudioController.play("ui.toast")
				task.wait(BANNER_SECONDS)
				Kit.leave(root, motion, function()
					root.Visible = false
				end)
				task.wait(BANNER_PAUSE)
			end
		end
		running = false
	end

	State.announced:Connect(function(info: State.AnnounceInfo)
		writeChat(info)
		-- The own catch already has the big card.
		if info.userId == (Players.LocalPlayer :: Player).UserId or #queue >= BANNER_QUEUE then
			return
		end
		table.insert(queue, info)
		if not running then
			run()
		end
	end)
end

local function startUnlocks()
	local counts: { [string]: number }? = nil -- catches per species as last seen
	local catches = 0

	local function read(): ({ [string]: number }, number)
		local result: { [string]: number } = {}
		local profile = State.getProfile()
		if profile then
			for id, entry in profile.index do
				result[id] = entry.n
			end
		end
		return result, if profile then profile.stats.catches else 0
	end

	State.changed:Connect(function(key: string)
		if key ~= "index" and key ~= "stats" and key ~= "profile" then
			return
		end
		local old = counts
		local new, total = read()
		if old and key ~= "profile" then
			local needed = Economy.quickCatch.speciesCatches
			for id, count in new do
				local alien = Aliens.byId[id]
				local allowed = alien ~= nil and table.find(Economy.quickCatch.rarities, alien.rarity) ~= nil
				if allowed and count >= needed and (old[id] or 0) < needed then
					State.showToast("success", "catch.quick.unlocked", { name = alien.name })
				end
			end
			if total >= Economy.autoCatch.totalCatches and catches < Economy.autoCatch.totalCatches then
				State.showToast("success", "catch.auto.unlocked")
			end
		end
		if State.isReady() then
			counts, catches = new, total
		end
	end)
end

function Toasts.start()
	startToasts()
	startBanner()
	startUnlocks()
end

return Toasts
