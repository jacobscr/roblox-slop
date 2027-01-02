--!strict
-- What happens in the world right now: a banner for a sighting or a star shower, the list of accepted quests of
-- the residents, and the parties for a golden capsule and a secret spot.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Rarities = require(Shared.Config.Rarities)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local Format = require(Shared.Logic.Format)

local GroundController = require(script.Parent.Parent.Controllers.GroundController)
local HiddenSpotController = require(script.Parent.Parent.Controllers.HiddenSpotController)
local MeteorController = require(script.Parent.Parent.Controllers.MeteorController)
local ResidentController = require(script.Parent.Parent.Controllers.ResidentController)
local ShardController = require(script.Parent.Parent.Controllers.ShardController)
local SightingController = require(script.Parent.Parent.Controllers.SightingController)
local State = require(script.Parent.Parent.State)
local CatchView = require(script.Parent.CatchView)
local Celebrate = require(script.Parent.Celebrate)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local Thumb = require(script.Parent.Thumb)

local C = Kit.C
local TUTORIAL_DONE = 6
local BANNER_HEIGHT = 58
local TICK = 0.33
local HURRY = 20 -- seconds left from which the time turns red
local MAX_ROWS = 3 -- on phones one
local TOAST_PAUSE = 2.9 -- messages use the same corner; the list steps aside while one shows
local METEOR_COLOR = Kit.Color.gold
local ARROW = 24
local THERE = 12 -- studs from which an arrow would only spin

local WorldHud = {}

-- Banner --------------------------------------------------------------------------

local function startBanner()
	local root = Kit.box(Kit.topStack(), {
		name = "Event",
		size = UDim2.new(1, 0, 0, BANNER_HEIGHT),
		order = 2,
		color = Kit.Color.dusk,
		radius = Kit.Radius.panel,
	})
	root.Visible = false
	Kit.glass(root, 0.1)
	local border = C.outline(root, 2, Kit.Color.line)
	local motion = Kit.motionScale(root)
	local mark = Thumb.new(root, 42)
	mark.root.AnchorPoint = Vector2.new(0, 0.5)
	mark.root.Position = UDim2.new(0, 9, 0.5, 0)
	local star = Kit.glyph(root, "Star", Kit.iconGlyph("star"), 42)
	star.AnchorPoint = Vector2.new(0, 0.5)
	star.Position = UDim2.new(0, 9, 0.5, 0)
	local title = Kit.text(root, {
		name = "Title",
		size = 19,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -124, 0, 25),
		position = UDim2.fromOffset(60, 5),
	})
	local place = Kit.text(root, {
		name = "Place",
		size = 16,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -156, 0, 22),
		position = UDim2.fromOffset(60, 30),
	})
	local clock = Kit.text(root, {
		name = "Time",
		size = 21,
		align = Enum.TextXAlignment.Right,
		box = UDim2.fromOffset(56, 30),
		position = UDim2.new(1, -10, 0.5, 0),
		anchor = Vector2.new(1, 0.5),
	})
	-- The only arrow to the event: turns with the camera.
	local arrow = Kit.turningArrow(root, ARROW, 0)
	local arrowPlace = arrow.Parent :: Frame
	arrowPlace.AnchorPoint = Vector2.new(0.5, 0.5)
	arrowPlace.Visible = false
	local target: Vector3? = nil

	-- The banner is narrow on phones: the time moves up beside the title, and the place gets the whole second line.
	Kit.onLayout(function()
		local small = Kit.isSmall()
		clock.Position = UDim2.new(1, -10, 0, if small then 18 else BANNER_HEIGHT / 2)
		place.Size = UDim2.new(1, if small then -100 else -156, 0, 22)
		arrowPlace.Position = if small then UDim2.new(1, -24, 0, 41) else UDim2.new(1, -84, 0.5, 0)
	end)

	local function flatTo(there: Vector3): (number?, Vector3?)
		local character = (Players.LocalPlayer :: Player).Character
		local at = character and character:GetPivot().Position
		return if at then (Vector2.new(there.X, there.Z) - Vector2.new(at.X, at.Z)).Magnitude else nil, at
	end

	local turning: RBXScriptConnection? = nil
	local function turn()
		local there = target
		local distance, at = nil, nil
		if there then
			distance, at = flatTo(there)
		end
		arrowPlace.Visible = distance ~= nil and distance > THERE
		if there and at and arrowPlace.Visible then
			arrow.Rotation = math.deg(GroundController.angleTo(at, Vector2.new(there.X, there.Z)))
		end
	end
	local function point(there: Vector3?, color: Color3?)
		target = there
		if color then
			arrow.TextColor3 = color
		end
		if there and turning == nil then
			turning = RunService.PreRender:Connect(turn)
		elseif there == nil and turning then
			turning:Disconnect()
			turning = nil
		end
		turn()
	end

	local shown = "" -- what the banner is about
	local loop = 0

	-- Answers false when there is nothing to tell.
	local function draw(): boolean
		local sighting, shower = SightingController.getActive(), MeteorController.getView()
		local key = ""
		if State.getTutorialStep() < TUTORIAL_DONE or CatchView.isCatching(CatchView.get().stage) then
			key = ""
		elseif sighting and not sighting.used then
			key = "sighting:" .. sighting.alien
			local rarity = Rarities.byId[sighting.rarity]
			mark.show(Aliens.byId[sighting.alien], sighting.revealed or State.isKnown(sighting.alien))
			border.Color = rarity.color
			title.TextColor3 = Kit.readable(rarity.color)
			title.Text = if sighting.revealed or State.isKnown(sighting.alien)
				then Strings.get("sighting.named", { name = Aliens.byId[sighting.alien].name })
				else Strings.get(if Kit.isSmall() then "sighting.short" else "sighting.title")
			place.Text = Strings.get("sighting.place", {
				district = sighting.district,
				distance = math.floor(SightingController.getDistance() or 0),
			})
			point(sighting.position, title.TextColor3)
			local left = SightingController.getSecondsLeft()
			clock.Text = Format.time(left)
			clock.TextColor3 = if left <= HURRY then Kit.Color.bad else Kit.Color.textHi
		elseif shower then
			key = "meteor"
			border.Color = METEOR_COLOR
			title.TextColor3 = Kit.Color.gold
			title.Text = Strings.get(if shower.phase ~= "warning" then "meteor.falling" elseif Kit.isSmall() then "meteor.short" else "meteor.title")
			local distance = flatTo(shower.position)
			place.Text = if distance then Strings.get("sighting.place", { district = shower.district, distance = math.floor(distance) }) else shower.district
			point(shower.position, Kit.Color.gold)
			clock.Text = Format.time(shower.secondsLeft)
			clock.TextColor3 = Kit.Color.textHi
		end
		if key == "" then
			point(nil)
		end
		mark.root.Visible = key ~= "meteor"
		star.Visible = key == "meteor"
		root.Visible = key ~= ""
		if key ~= shown then
			shown = key
			if key ~= "" then
				Kit.bump(motion, 1.12)
			end
		end
		return (sighting ~= nil and not sighting.used) or shower ~= nil
	end

	-- Only ticks while something is going on.
	local function run()
		loop += 1
		local mine = loop
		task.spawn(function()
			while mine == loop and draw() do
				task.wait(TICK)
			end
		end)
	end
	SightingController.changed:Connect(run)
	MeteorController.changed:Connect(run)
	State.changed:Connect(function(key: string)
		if key == "tutorial" then
			run()
		end
	end)
	SightingController.attachBanner()
	MeteorController.attachBanner()
	run()
end

-- Quests of the residents -------------------------------------------------------------

type Row = { root: Frame, tick: TextLabel, text: TextLabel, count: TextLabel, motion: UIScale }

local function startTracker()
	local gui = Kit.screen("Tracker", Kit.Order.hud)
	local root = Kit.box(gui, { name = "Quests", anchor = Vector2.new(1, 0), size = UDim2.fromOffset(320, 0) })
	root.AutomaticSize = Enum.AutomaticSize.Y
	C.list(root, Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Right, Enum.VerticalAlignment.Top)
	Kit.fit(root)

	local rows: { Row } = {}
	for index = 1, MAX_ROWS do
		local row = Kit.box(root, {
			name = "Quest" .. index,
			size = UDim2.fromOffset(0, 32),
			order = index,
			color = Kit.Color.dusk,
			radius = Kit.Radius.chip,
		})
		row.AutomaticSize = Enum.AutomaticSize.X
		Kit.glass(row, 0.25)
		C.pad(row, 0, 12, 0, 10)
		C.list(row, Enum.FillDirection.Horizontal, 6)
		rows[index] = {
			root = row,
			tick = Kit.glyph(row, "Done", Kit.iconGlyph("check"), 22, 1),
			text = Kit.text(row, { name = "Text", size = 17, order = 2 }),
			count = Kit.text(row, { name = "Count", size = 17, color = Kit.Color.gold, order = 3 }),
			motion = Kit.motionScale(row),
		}
		row.Visible = false
	end

	local before: { [string]: number } = {}
	local newest: { [string]: number } = {} -- quest -> when it last moved
	local function draw()
		local list = ResidentController.getTracked()
		for _, quest in list do
			if before[quest.id] ~= quest.progress then
				before[quest.id] = quest.progress
				newest[quest.id] = os.clock()
			end
		end
		-- What just moved stands on top; phones only have room for that one.
		table.sort(list, function(a, b): boolean
			if a.ready ~= b.ready then
				return a.ready
			end
			return newest[a.id] > newest[b.id]
		end)
		local limit = if Kit.isSmall() then 1 else MAX_ROWS
		for index, row in rows do
			local quest = if index <= limit then list[index] else nil
			row.root.Visible = quest ~= nil
			if quest then
				local count = if quest.ready then "" else `{quest.progress}/{quest.goal}`
				if row.count.Text ~= count and quest.progress > 0 then
					Kit.bump(row.motion, 1.12)
				end
				row.tick.Visible = quest.ready
				row.text.Text = if quest.ready then Strings.get("resident.back", { name = quest.name }) else quest.text
				row.count.Text = count
				row.count.Visible = count ~= ""
			end
		end
	end
	local function place()
		local margin = Kit.hudMargin()
		root.Position = UDim2.new(1, -margin, 0, margin + (Kit.HUD_HEIGHT + 10) * Kit.getScale())
		draw()
	end
	Kit.onLayout(place)
	local quietUntil = 0
	local function drawVisible()
		root.Visible = State.isReady() and os.clock() >= quietUntil and not Menus.isAnyOpen() and not CatchView.isCatching(CatchView.get().stage)
	end
	State.toast:Connect(function()
		quietUntil = os.clock() + TOAST_PAUSE
		drawVisible()
		task.delay(TOAST_PAUSE + 0.05, drawVisible)
	end)
	Menus.changed:Connect(drawVisible)
	CatchView.changed:Connect(drawVisible)
	ResidentController.trackerChanged:Connect(draw)
	State.changed:Connect(function(key: string)
		if key == "profile" or key == "residents" then
			drawVisible()
			draw()
		end
	end)
	drawVisible()
end

-- Parties -----------------------------------------------------------------------------

local function startParties()
	ShardController.setCapsuleToast(false)
	ShardController.capsuleFound:Connect(function(info: ShardController.CapsuleInfo)
		local treat = Treats.byId[info.treat]
		local items = { { glyph = "stardust", text = `+{Format.commas(info.amount)}` } }
		if treat then
			table.insert(items, { glyph = treat.id, text = `{treat.name} ×{info.count}` })
		end
		Celebrate.show({
			glyph = "gift",
			title = Strings.get(if info.found >= info.total then "capsule.all" else "capsule.title"),
			text = Strings.get("capsule.count", { found = info.found, total = info.total }),
			items = items,
		})
	end)
	HiddenSpotController.attachBanner()
	HiddenSpotController.discovered:Connect(function(info: HiddenSpotController.Discovery)
		Celebrate.show({
			glyph = "map",
			title = Strings.get("hidden.title", { name = info.name }),
			text = Strings.get("hidden.count", { found = info.found, total = info.total }),
			items = { { glyph = "stardust", text = `+{Format.commas(info.amount)}` } },
		})
	end)
end

function WorldHud.start()
	startBanner()
	startTracker()
	startParties()
end

return WorldHud
