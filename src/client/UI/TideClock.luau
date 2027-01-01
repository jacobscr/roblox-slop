--!strict
-- The clock of the Starsea: which tide runs, or which one comes next, with the time left. It stands in the row of the
-- HUD where the planets show day and night. A tap opens a small sheet: what the tide does and which species like it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Aliens = require(Shared.Config.Aliens)
local Rarities = require(Shared.Config.Rarities)
local SpaceAliens = require(Shared.Config.SpaceAliens)
local SpaceZones = require(Shared.Config.SpaceZones)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)

local SpaceController = require(script.Parent.Parent.Controllers.SpaceController)
local State = require(script.Parent.Parent.State)
local Hud = require(script.Parent.Hud)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local Thumb = require(script.Parent.Thumb)

local C = Kit.C
local ROW_HEIGHT = 40
local SHEET_WIDTH = 300
local THUMB = 48
local PER_ROW = 5
local SHEET_TIME = 12 -- closes by itself, nothing has to be done there

local TideClock = {}

local started = false

local function favouritesOf(tideId: string): { Types.AlienDef }
	local list: { Types.AlienDef } = {}
	for alienId, id in SpaceAliens.tides do
		if id == tideId then
			table.insert(list, Aliens.byId[alienId])
		end
	end
	table.sort(list, function(a: Types.AlienDef, b: Types.AlienDef): boolean
		local first, second = Rarities.byId[a.rarity].order, Rarities.byId[b.rarity].order
		return if first == second then a.name < b.name else first < second
	end)
	return list
end

function TideClock.start()
	local row = Hud.getRow()
	if started or row == nil then
		return
	end
	started = true

	-- Pill --------------------------------------------------------------------------
	local slot = Kit.box(row, { name = "Tide", size = UDim2.fromOffset(0, ROW_HEIGHT), order = 0 })
	slot.AutomaticSize = Enum.AutomaticSize.X
	local pill = Kit.box(slot, { name = "Pill", size = UDim2.fromOffset(0, ROW_HEIGHT), color = Kit.Color.dusk, radius = Kit.Radius.chip })
	pill.AutomaticSize = Enum.AutomaticSize.X
	Kit.glass(pill, 0.15)
	local border = C.outline(pill, 2, Kit.Color.line)
	C.pad(pill, 0, 14, 0, 12)
	C.list(pill, Enum.FillDirection.Horizontal, 8)
	local dot = Kit.box(pill, { name = "Dot", size = UDim2.fromOffset(14, 14), order = 1, color = Kit.Color.calm, radius = Kit.Radius.round })
	local label = Kit.text(pill, { name = "Value", size = Kit.TextSize.number, order = 2 })
	local motion = Kit.motionScale(pill)
	local hit = Instance.new("TextButton")
	hit.Name = "Open"
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.BackgroundTransparency = 1
	hit.Size = UDim2.new(1, 0, 1, 14) -- taller than the pill: a thumb has to hit it
	hit.AnchorPoint = Vector2.new(0, 0.5)
	hit.Position = UDim2.fromScale(0, 0.5)
	hit.Selectable = false
	hit.ZIndex = 5
	hit.Parent = slot

	-- Sheet ---------------------------------------------------------------------------
	local gui = Kit.screen("Tide", Kit.Order.popover)
	gui.Enabled = false
	local sheet = Kit.box(gui, {
		name = "Sheet",
		size = UDim2.fromOffset(SHEET_WIDTH, 0),
		anchor = Vector2.new(1, 0),
		color = Kit.Color.dusk,
		radius = Kit.Radius.panel,
	})
	sheet.AutomaticSize = Enum.AutomaticSize.Y
	Kit.glass(sheet, 0.08)
	Kit.fit(sheet)
	local sheetBorder = C.outline(sheet, 2, Kit.Color.line)
	C.pad(sheet, 12, 16, 14, 16)
	C.list(sheet, Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Left)
	local function line(name: string, size: number, order: number): TextLabel
		return Kit.text(sheet, {
			name = name,
			size = size,
			order = order,
			calm = name ~= "Title",
			align = Enum.TextXAlignment.Left,
			maxWidth = SHEET_WIDTH - 32,
		})
	end
	local title = line("Title", Kit.TextSize.number, 1)
	local time = line("Time", Kit.TextSize.body, 2)
	time.TextColor3 = Kit.Color.textMid
	local effect = line("Effect", Kit.TextSize.body, 3)
	local likes = line("Likes", Kit.TextSize.body, 4)
	likes.TextColor3 = Kit.Color.textMid
	likes.Text = Strings.get("space.tide.likes")
	local grid = Kit.box(sheet, { name = "Species", size = UDim2.new(1, 0, 0, 0), order = 5 })
	grid.AutomaticSize = Enum.AutomaticSize.Y
	local cells = Instance.new("UIGridLayout")
	cells.SortOrder = Enum.SortOrder.LayoutOrder
	cells.CellSize = UDim2.fromOffset(THUMB, THUMB)
	cells.CellPadding = UDim2.fromOffset((SHEET_WIDTH - 32 - PER_ROW * THUMB) / (PER_ROW - 1), 6)
	cells.Parent = grid
	local thumbs: { Thumb.Thumb } = {}

	Kit.onLayout(function()
		local margin = Kit.hudMargin()
		sheet.Position = UDim2.new(1, -margin, 0, margin + (ROW_HEIGHT + 10) * Kit.getScale())
	end)

	local shown = "" -- tide the pictures belong to
	local function drawSheet(tide: SpaceZones.TideState)
		local id = tide.active or tide.next
		local def = SpaceZones.tides.byId[id]
		time.Text = if tide.active
			then Strings.get("space.tide.left", { time = Format.time(tide.left) })
			else Strings.get("space.tide.soon", { time = Format.time(tide.nextIn) })
		if shown == id then
			return
		end
		shown = id
		title.Text = def.name
		title.TextColor3 = Kit.readable(def.color)
		sheetBorder.Color = def.color
		effect.Text = Strings.get(`tide.{id}.start`, { luck = Format.luck(def.luck) })
		local list = favouritesOf(id)
		for index, alien in list do
			local thumb = thumbs[index]
			if thumb == nil then
				thumb = Thumb.new(grid, THUMB, index)
				thumbs[index] = thumb
			end
			thumb.root.Visible = true
			thumb.show(alien, State.isKnown(alien.id), false, false, true)
		end
		for index = #list + 1, #thumbs do
			thumbs[index].root.Visible = false
		end
	end

	local openedAt = 0
	local function close()
		gui.Enabled = false
	end

	-- Drawing ----------------------------------------------------------------------------
	local last: string? = nil
	local function draw()
		slot.Visible = State.isInSpace()
		if not slot.Visible then
			close()
			return
		end
		local tide = SpaceController.getTide()
		local def = SpaceZones.tides.byId[tide.active or tide.next]
		local clock = Format.time(if tide.active then tide.left else tide.nextIn)
		label.Text = if Kit.isSmall()
			then clock
			elseif tide.active then `{def.name} {clock}`
			else Strings.get("space.tide.next", { name = def.name, time = clock })
		-- The colour alone says "now": before the start only the dot has it.
		dot.BackgroundColor3 = def.color
		border.Color = if tide.active then def.color else Kit.Color.line
		label.TextColor3 = if tide.active then Kit.Color.textHi else Kit.Color.textMid
		if tide.active ~= last then
			last = tide.active
			if tide.active then
				Kit.bump(motion, 1.15)
			end
		end
		if gui.Enabled then
			if os.clock() - openedAt > SHEET_TIME then
				close()
			else
				drawSheet(tide)
			end
		end
	end

	hit.Activated:Connect(function()
		if gui.Enabled then
			close()
			return
		end
		openedAt = os.clock()
		gui.Enabled = true
		draw()
	end)
	Menus.changed:Connect(function()
		if Menus.isAnyOpen() then
			close()
		end
	end)
	State.changed:Connect(function(key: string)
		if key == "site" then
			draw()
		end
	end)
	SpaceController.tideChanged:Connect(draw)
	task.spawn(function()
		while true do
			draw()
			task.wait(1)
		end
	end)
end

return TideClock
