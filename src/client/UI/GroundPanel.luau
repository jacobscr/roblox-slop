--!strict
-- What the scanner says about a large ground. Comes for a few seconds when the player steps into one: its name, who lives
-- here (a picture, or "?" for a species never caught), and with a better scanner who is out right now and the way to
-- the nearest trace. The whole list stays behind the button "Aliens" (UI/Odds).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Grounds = require(Shared.Config.Grounds)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Types = require(Shared.Types)
local Format = require(Shared.Logic.Format)

local GroundController = require(script.Parent.Parent.Controllers.GroundController)
local State = require(script.Parent.Parent.State)
local CatchView = require(script.Parent.CatchView)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local Thumb = require(script.Parent.Thumb)

local C = Kit.C
local SHOW_SECONDS = 7
local AGAIN_AFTER = 45 -- seconds; stepping out and in again does not tell everything twice
local TICK = 0.3
local TUTORIAL_DONE = 6
local THUMB = 40
local MAX_SPECIES = 6
local TRACE_NEAR = 120 -- studs; farther away the scanner stays quiet

local GroundPanel = {}

type Cell = { root: Frame, thumb: Thumb.Thumb, state: TextLabel }

function GroundPanel.start()
	local root = Kit.box(Kit.topStack(), { name = "Ground", size = UDim2.new(1, 0, 0, 0), order = 4, color = Kit.Color.dusk, radius = Kit.Radius.panel })
	root.AutomaticSize = Enum.AutomaticSize.Y
	root.Visible = false
	Kit.glass(root, 0.1)
	C.outline(root, 2, Kit.Color.line)
	C.pad(root, 6, 10, 8, 10)
	C.list(root, Enum.FillDirection.Vertical, 4, Enum.HorizontalAlignment.Left)
	local motion = Kit.motionScale(root)
	local title = Kit.text(root, { name = "Title", size = 20, order = 1, maxWidth = 300 })
	local kind = Kit.text(root, { name = "Habitat", size = Kit.TextSize.small, color = Kit.Color.textMid, order = 2, maxWidth = 300 })
	local row = Kit.box(root, { name = "Species", size = UDim2.new(1, 0, 0, 0), order = 3 })
	row.AutomaticSize = Enum.AutomaticSize.Y
	C.list(row, Enum.FillDirection.Horizontal, 6, Enum.HorizontalAlignment.Left)
	local fresh = Kit.text(root, { name = "Fresh", size = Kit.TextSize.small, color = Kit.Color.good, order = 4, maxWidth = 300 })
	local traceRow = Kit.box(root, { name = "Trace", size = UDim2.new(1, 0, 0, 20), order = 5 })
	C.list(traceRow, Enum.FillDirection.Horizontal, 6, Enum.HorizontalAlignment.Left)
	local arrow = Kit.turningArrow(traceRow, 16, 1)
	local traceText = Kit.text(traceRow, { name = "Word", size = Kit.TextSize.small, order = 2, maxWidth = 270 })

	local cells: { Cell } = {}
	for index = 1, MAX_SPECIES do
		local cell = Kit.box(row, { name = "Species" .. index, size = UDim2.fromOffset(THUMB, 0), order = index })
		cell.AutomaticSize = Enum.AutomaticSize.Y
		C.list(cell, Enum.FillDirection.Vertical, 1, Enum.HorizontalAlignment.Center)
		cells[index] = {
			root = cell,
			thumb = Thumb.new(cell, THUMB, 1),
			state = Kit.text(cell, { name = "State", size = Kit.TextSize.small, order = 2, maxWidth = THUMB + 8 }),
		}
	end

	local shownUntil = 0
	local told: { [string]: number } = {} -- ground id -> when
	local habitat = ""
	local running = false

	local function mayShow(): boolean
		return State.isReady()
			and State.getTutorialStep() >= TUTORIAL_DONE
			and not Menus.isAnyOpen()
			and not CatchView.isCatching(CatchView.get().stage)
	end

	local function drawSpecies()
		local spot = Sites.spots.byId[habitat]
		local odds = if spot then State.getOdds(habitat) else nil
		if spot == nil or odds == nil then
			return
		end
		local senses = State.getGear().scanner >= Grounds.scanner.awake
		for index, cell in cells do
			local id = spot.pool[index]
			cell.root.Visible = id ~= nil
			if id then
				local alien = Aliens.byId[id] :: Types.AlienDef
				local chance = odds.aliens[id] or 0
				cell.thumb.show(alien, State.isKnown(id))
				cell.state.Visible = senses
				cell.state.Text = Strings.get(if chance > 0 then "ground.out" else "ground.away") -- away: night, weather or a trace is missing
				cell.state.TextColor3 = if chance > 0 then Kit.Color.good else Kit.Color.textMid
			end
		end
	end

	local function drawTrace()
		local distance, angle = nil, nil
		if State.getGear().scanner >= Grounds.scanner.trace then
			distance, angle = GroundController.getNearestTrace()
		end
		local near = distance ~= nil and distance <= TRACE_NEAR
		traceRow.Visible = near
		if near and distance and angle then
			arrow.Rotation = math.deg(angle)
			traceText.Text = Strings.get("ground.trace", { distance = math.floor(distance) })
		end
	end

	local function run()
		if running then
			return
		end
		running = true
		task.spawn(function()
			while os.clock() < shownUntil and mayShow() do
				drawTrace()
				task.wait(TICK)
			end
			running = false
			root.Visible = false
		end)
	end

	GroundController.entered:Connect(function(ground: Types.Ground)
		local now = os.clock()
		if not mayShow() or now - (told[ground.id] or -math.huge) < AGAIN_AFTER then
			return
		end
		told[ground.id] = now
		habitat = ground.habitat
		title.Text = ground.title
		kind.Text = Strings.get("ground.here", { name = Sites.spots.byId[habitat].name })
		fresh.Visible = GroundController.isFreshGround(ground.id)
		fresh.Text = Strings.get("ground.fresh", { luck = Format.luck(Grounds.fresh.luck) })
		drawSpecies()
		drawTrace()
		shownUntil = now + SHOW_SECONDS
		root.Visible = true
		Kit.bump(motion, 1.08)
		run()
	end)
	local function hideIfBusy()
		if root.Visible and not mayShow() then
			shownUntil = 0
			root.Visible = false
		end
	end
	Menus.changed:Connect(hideIfBusy)
	CatchView.changed:Connect(hideIfBusy)
end

return GroundPanel
