--!strict
-- Short messages (at most three, equal ones are counted), the banner for legendary and mythic catches of other
-- players, and the two "unlocked" messages for Quick Catch and Auto Catch.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Economy = require(Shared.Config.Economy)
local Rarities = require(Shared.Config.Rarities)
local Strings = require(Shared.Config.Strings)

local State = require(script.Parent.Parent.State)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local Face = require(script.Parent.Face)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)

local C = Kit.C
local MAX_TOASTS = 3
local TOAST_SECONDS = 2.5
local LEAVE_SECONDS = 0.15
local TOAST_TOP = 112 -- units: below the HUD buttons
local BANNER_SECONDS = 5
local BANNER_QUEUE = 3

local LOOKS: { [string]: { icon: string, color: Color3 } } = {
	info = { icon = "⭐", color = Kit.Color.calm },
	success = { icon = "✔", color = Kit.Color.good },
	error = { icon = "❗", color = Kit.Color.bad },
}

local Toasts = {}

type Slot = {
	root: Frame,
	border: UIStroke,
	icon: TextLabel,
	label: TextLabel,
	motion: UIScale,
	text: string, -- "" = free
	count: number,
	token: number,
	order: number,
}

local function newSlot(parent: Frame): Slot
	local root = Kit.box(parent, { name = "Toast", size = UDim2.fromOffset(0, 40), color = Kit.Color.dusk, radius = UDim.new(0, 16) })
	root.AutomaticSize = Enum.AutomaticSize.XY
	root.Visible = false
	Kit.glass(root, 0.08)
	local border = C.outline(root, 3)
	C.pad(root, 8, 14, 8, 10)
	C.list(root, Enum.FillDirection.Horizontal, 7)
	local icon = Kit.glyph(root, "Icon", "", 22, 1)
	local label = Kit.text(root, { name = "Text", size = Kit.TextSize.body, align = Enum.TextXAlignment.Left, maxWidth = 260, order = 2 })
	return { root = root, border = border, icon = icon, label = label, motion = Kit.motionScale(root), text = "", count = 0, token = 0, order = 0 }
end

local function startToasts()
	local gui = Kit.screen("Toasts", Kit.Order.toast)
	local stack = Kit.box(gui, { name = "Stack", size = UDim2.fromOffset(320, 0) })
	stack.AutomaticSize = Enum.AutomaticSize.Y
	Kit.fit(stack)
	local layout = C.list(stack, Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Right, Enum.VerticalAlignment.Top)

	-- With a window open the HUD corner is covered, so messages move to the lower edge.
	local function place()
		local open = Menus.isAnyOpen()
		stack.AnchorPoint = if open then Vector2.new(0.5, 1) else Vector2.new(1, 0)
		stack.Position = if open then UDim2.new(0.5, 0, 1, -10) else UDim2.new(1, -8, 0, TOAST_TOP * Kit.getScale())
		layout.HorizontalAlignment = if open then Enum.HorizontalAlignment.Center else Enum.HorizontalAlignment.Right
	end
	Menus.changed:Connect(place)
	Kit.onLayout(place)

	local slots: { Slot } = {}
	for _ = 1, MAX_TOASTS do
		table.insert(slots, newSlot(stack))
	end
	local counter = 0

	-- The same message again, otherwise a free slot, otherwise the oldest one.
	local function pick(text: string): Slot
		local best = slots[1]
		for _, slot in slots do
			if slot.text == text then
				return slot
			end
			if (slot.text == "" and best.text ~= "") or (slot.text ~= "" and best.text ~= "" and slot.order < best.order) then
				best = slot
			end
		end
		return best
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
		slot.border.Color = look.color
		slot.icon.Text = look.icon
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
			Kit.move(slot.motion, LEAVE_SECONDS, Enum.EasingStyle.Quad, { Scale = 0.5 }, Enum.EasingDirection.In)
			task.wait(LEAVE_SECONDS)
			if token == slot.token then
				slot.root.Visible = false
				slot.text = ""
			end
		end)
	end)
end

local function startBanner()
	local root = Kit.box(Kit.topStack(), {
		name = "Announcement",
		size = UDim2.new(1, 0, 0, 0),
		order = 2,
		color = Kit.Color.dusk,
		radius = UDim.new(0, 18),
	})
	root.AutomaticSize = Enum.AutomaticSize.Y
	root.Visible = false
	Kit.glass(root, 0.08)
	local border = C.outline(root, 3)
	local motion = Kit.motionScale(root)
	C.pad(root, 8, 12)
	C.list(root, Enum.FillDirection.Horizontal, 8)
	local face = Face.new(root, 38, 1)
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
				face.setLook(alien.look, State.isKnown(alien.id))
				label.Text = Strings.get("announce." .. rarity.id, { player = info.player, name = alien.name })
				border.Color = rarity.color
				root.Visible = true
				Kit.bump(motion, 0.7)
				AudioController.play("ui.toast")
				task.wait(BANNER_SECONDS)
				root.Visible = false
			end
		end
		running = false
	end

	State.announced:Connect(function(info: State.AnnounceInfo)
		-- The own catch already has the big card.
		if info.userId == Players.LocalPlayer.UserId or #queue >= BANNER_QUEUE then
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
