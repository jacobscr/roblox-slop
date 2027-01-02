--!strict
-- What was caught. A new species or a legendary gets the big card: a short dark moment, the pop, then rest.
-- Everything else gets a small line at the bottom that never stops the player.
-- AlienPresenter plays the catch sounds, so there are none in here.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Conditions = require(Shared.Config.Conditions)
local Economy = require(Shared.Config.Economy)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)
local Types = require(Shared.Types)

local State = require(script.Parent.Parent.State)
local CatchController = require(script.Parent.Parent.Controllers.CatchController)
local InputController = require(script.Parent.Parent.Controllers.InputController)
local CatchButton = require(script.Parent.CatchButton)
local CatchView = require(script.Parent.CatchView)
local Kit = require(script.Parent.Kit)
local Menus = require(script.Parent.Menus)
local Portrait = require(script.Parent.Portrait)
local SignView = require(script.Parent.SignView)
local Thumb = require(script.Parent.Thumb)

local C = Kit.C
local WHITE = Color3.new(1, 1, 1)
local MENU_ID = "reveal"

local BIG_FROM = Rarities.byId.legendary.order
local CARD = Vector2.new(480, 280)
local PICTURE = 200
local HERO_ROOM = 0.92 -- the alien fills the picture
local SUSPENSE = 0.35 -- seconds of dark shape
local SUSPENSE_RARE = 0.9
local INPUT_LOCK = 0.35 -- the player was still pressing for the catch
local STAY = 4
local STAY_RARE = 5.5
local STAY_AUTO = 2.3 -- auto catch goes on after 2.5 s
local LINE_STAY = 2.2
local LINE = Vector2.new(300, 72)
local LINE_TAGS = 3

local CONFIRM_KEYS: { [string]: Enum.KeyCode } = { keyboard = Enum.KeyCode.Space, gamepad = Enum.KeyCode.ButtonA }

local RevealCard = {}

type Tags = { size: Frame, sizeText: TextLabel, shiny: Frame, variant: Frame, variantText: TextLabel, record: Frame }

-- The most special one comes first.
local function newTags(parent: Instance, order: number): Tags
	local shiny, shinyText = Kit.tag(parent, "Shiny", Kit.Color.shiny, order, true)
	local variant, variantText = Kit.tag(parent, "Variant", Kit.Color.variant, order + 1)
	local record, recordText = Kit.tag(parent, "Record", Kit.Color.good, order + 2)
	local size, sizeText = Kit.tag(parent, "Size", Kit.Color.calm, order + 3)
	recordText.Text = Strings.get("reveal.record")
	shinyText.Text = Strings.get("reveal.shiny")
	return { size = size, sizeText = sizeText, shiny = shiny, variant = variant, variantText = variantText, record = record }
end

-- Where it comes from. How rare it is stands nowhere; only the light around it is different.
local function newHome(parent: Instance): (alien: Types.AlienDef) -> ()
	local root, label = Kit.tag(parent, "Home", Kit.Color.calm, 1)
	return function(alien: Types.AlienDef)
		local site = Sites.byId[alien.site]
		root.Visible = site ~= nil
		label.Text = if site then site.name else ""
	end
end

-- Shows at most `limit` of them.
local function drawTags(tags: Tags, info: CatchController.CatchInfo, alien: Types.AlienDef, limit: number)
	local caught = info.caught
	local size = Economy.sizes.byId[caught.z]
	tags.sizeText.Text = if size then size.name else ""
	tags.size.Visible = size ~= nil and size.id ~= "normal"
	tags.shiny.Visible = caught.sh == true
	local site = Sites.byId[alien.site]
	local weather = site and Conditions.weather.byId[site.weather]
	tags.variant.Visible = caught.wv == true and weather ~= nil
	tags.variantText.Text = if weather then weather.variantName else ""
	-- The first of a species is always its biggest, so that is no news.
	tags.record.Visible = info.isRecord and not info.isNew

	local left = limit
	for _, tag in { tags.shiny, tags.variant, tags.record, tags.size } do
		if tag.Visible then
			tag.Visible = left > 0
			left -= 1
		end
	end
end

-- Small line -----------------------------------------------------------------

-- Two rows, narrow enough to stay clear of the catch button: picture, name and value, below them the tags.
local function buildLine(): (info: CatchController.CatchInfo?) -> ()
	local gui = Kit.screen("RevealLine", Kit.Order.catch)
	local root = Kit.box(gui, {
		name = "Line",
		size = UDim2.fromOffset(LINE.X, LINE.Y),
		anchor = Vector2.new(0.5, 1),
	})
	root.Visible = false
	Kit.fit(root)
	local plate = Kit.box(root, {
		name = "Plate",
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
		color = Kit.Color.dusk,
		radius = Kit.Radius.panel,
	})
	Kit.glass(plate, 0.12)
	local border = C.outline(plate, 2)
	local motion = Kit.motionScale(plate)
	local thumb = Thumb.new(plate, 34)
	thumb.root.Position = UDim2.fromOffset(10, 5)
	local name = Kit.text(plate, {
		name = "Name",
		size = Kit.TextSize.number,
		align = Enum.TextXAlignment.Left,
		box = UDim2.new(1, -176, 0, 30),
		position = UDim2.fromOffset(52, 7),
	})
	local worth = Kit.box(plate, {
		name = "Worth",
		size = UDim2.fromOffset(120, 30),
		position = UDim2.new(1, -12, 0, 7),
		anchor = Vector2.new(1, 0),
	})
	C.list(worth, Enum.FillDirection.Horizontal, 5, Enum.HorizontalAlignment.Right)
	local value = Kit.text(worth, { name = "Value", size = Kit.TextSize.number, order = 1 })
	local bonus = Kit.text(worth, { name = "Bonus", size = Kit.TextSize.body, color = Kit.Color.good, order = 2 })
	local tagRow = Kit.box(plate, { name = "Tags", size = UDim2.new(1, -20, 0, 26), position = UDim2.fromOffset(10, 41) })
	C.list(tagRow, Enum.FillDirection.Horizontal, 6, Enum.HorizontalAlignment.Left)
	local home = newHome(tagRow)
	local tags = newTags(tagRow, 2)

	local token = 0
	local showing = false
	local stopLeaving = function() end

	-- The pill with "Lure" or "Backpack full!" uses the lower edge too, so the line moves above it.
	local function place()
		local pill = InputController.kind() ~= "touch" or CatchView.get().stage == "full" or State.isBackpackFull()
		root.Position = UDim2.new(0, CatchButton.centreFor(LINE.X), 1, if pill then -80 * Kit.getScale() else -16)
	end
	place()
	CatchButton.moved:Connect(place)
	CatchView.changed:Connect(place)

	local function hide()
		token += 1
		if showing then
			showing = false
			stopLeaving = Kit.leave(plate, motion, function()
				root.Visible = false
			end)
		end
	end

	return function(info: CatchController.CatchInfo?)
		local alien = if info then Aliens.byId[info.caught.a] else nil
		if info == nil or alien == nil then
			hide()
			return
		end
		token += 1
		stopLeaving()
		thumb.show(alien, true, info.caught.sh, info.caught.wv)
		name.Text = alien.name
		home(alien)
		border.Color = Rarities.byId[alien.rarity].color
		drawTags(tags, info, alien, LINE_TAGS)
		value.Text = Kit.price(info.value)
		bonus.Text = `+{Format.compact(info.bonus)}`
		bonus.Visible = info.bonus > 0
		place()
		showing = true
		root.Visible = true
		Kit.bump(motion, 0.8)
		local mine = token
		task.delay(LINE_STAY, function()
			if mine == token then
				hide()
			end
		end)
	end
end

-- Big card -------------------------------------------------------------------

local function buildCard(): (info: CatchController.CatchInfo) -> ()
	local back = Kit.screen("RevealBack", Kit.Order.reveal, Enum.ScreenInsets.None)
	back.Enabled = false
	local dim = Kit.box(back, { name = "Dim", color = Kit.Theme.Palette.backdrop })
	local catcher = Instance.new("TextButton")
	catcher.Name = "Press"
	catcher.Text = ""
	catcher.AutoButtonColor = false
	catcher.Selectable = false
	catcher.BackgroundTransparency = 1
	catcher.Size = UDim2.fromScale(1, 1)
	catcher.Parent = back

	local gui = Kit.screen("Reveal", Kit.Order.reveal + 1)
	gui.Enabled = false
	local root = Kit.box(gui, {
		name = "Card",
		size = UDim2.fromOffset(CARD.X, CARD.Y),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
	})
	Kit.fit(root)
	local plate = Kit.box(root, {
		name = "Plate",
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
		color = Kit.Color.dusk,
		radius = Kit.Radius.panel,
	})
	local border = C.outline(plate, 3)
	local motion = Kit.motionScale(plate)

	local picture = Kit.box(plate, {
		name = "Picture",
		size = UDim2.fromOffset(PICTURE, PICTURE),
		position = UDim2.new(0, 18, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
		color = WHITE,
		radius = Kit.Radius.card,
		stroke = 1.5,
	})
	local pictureColor = Instance.new("UIGradient")
	pictureColor.Rotation = 90
	pictureColor.Parent = picture
	local subject = Kit.box(picture, { name = "Subject", position = UDim2.fromScale(0.5, 0.5), anchor = Vector2.new(0.5, 0.5), z = 2 })
	local subjectMotion = Kit.motionScale(subject)
	local portrait = Portrait.new(subject, HERO_ROOM)

	local stamp = Kit.box(picture, {
		name = "New",
		size = UDim2.fromOffset(78, 34),
		position = UDim2.fromOffset(12, 10),
		anchor = Vector2.new(0.25, 0.25),
		color = Kit.Theme.Roles.danger.bottom,
		radius = Kit.Radius.chip,
		stroke = 1.5,
		z = 5,
	})
	stamp.Rotation = -8
	local stampMotion = Kit.motionScale(stamp)
	Kit.text(stamp, { name = "Word", text = Strings.get("common.new"), size = 20, box = UDim2.fromScale(1, 1) })

	-- A new species teaches its light sign.
	local sign = SignView.new(picture, 52)
	sign.root.AnchorPoint = Vector2.new(1, 1)
	sign.root.Position = UDim2.new(1, -8, 1, -8)
	sign.root.ZIndex = 5
	local signMotion = Kit.motionScale(sign.root)

	local column = Kit.box(plate, {
		name = "Info",
		size = UDim2.new(1, -(PICTURE + 52), 1, -28),
		position = UDim2.new(0, PICTURE + 36, 0.5, 0),
		anchor = Vector2.new(0, 0.5),
	})
	C.list(column, Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Left)
	local name = Kit.text(column, { name = "Name", size = 34, align = Enum.TextXAlignment.Left, order = 1 })
	local details = Kit.box(column, { name = "Details", size = UDim2.new(1, 0, 0, 0), order = 2 })
	details.AutomaticSize = Enum.AutomaticSize.Y
	C.list(details, Enum.FillDirection.Vertical, 6, Enum.HorizontalAlignment.Left)
	local tagRow = Kit.box(details, { name = "Tags", size = UDim2.new(1, 0, 0, 0), order = 1 })
	tagRow.AutomaticSize = Enum.AutomaticSize.Y
	local tagLayout = C.list(tagRow, Enum.FillDirection.Horizontal, 6, Enum.HorizontalAlignment.Left)
	tagLayout.Wraps = true
	local home = newHome(tagRow)
	local tags = newTags(tagRow, 2)
	local blurb = Kit.text(details, {
		name = "Blurb",
		size = Kit.TextSize.small,
		calm = true,
		color = Kit.Color.textMid,
		align = Enum.TextXAlignment.Left,
		maxWidth = CARD.X - PICTURE - 54,
		order = 2,
	})
	local value = Kit.text(details, { name = "Value", size = Kit.TextSize.number, order = 3 })
	local bonus = Kit.text(details, { name = "Bonus", size = Kit.TextSize.body, color = Kit.Color.good, order = 4 })
	local skip = Kit.box(details, { name = "Skip", size = UDim2.fromOffset(0, 24), order = 5 })
	skip.AutomaticSize = Enum.AutomaticSize.X
	C.list(skip, Enum.FillDirection.Horizontal, 6, Enum.HorizontalAlignment.Left)
	local skipKey = Kit.keyCap(skip, 22, 1)
	local skipWord = Kit.text(skip, { name = "Word", size = Kit.TextSize.small, calm = true, color = Kit.Color.textMid, order = 2 })

	-- Turning rays behind the alien, one set per rarity from legendary up. They stand still with reduced motion.
	local bursts: { [string]: any } = {}
	local function showBurst(rarity: Types.RarityDef?)
		if rarity and bursts[rarity.id] == nil then
			bursts[rarity.id] = C.Sunburst({
				size = UDim2.fromScale(1, 1),
				color = rarity.color,
				transparency = 0.15,
				zIndex = 1,
				parent = picture,
			})
		end
		for id, burst in bursts do
			local on = rarity ~= nil and rarity.id == id
			burst.root.Visible = on
			if burst.loop and on then
				burst.loop:Play()
			elseif burst.loop then
				burst.loop:Pause()
			end
		end
	end

	local stopLeaving = function() end
	local token = 0
	local openedAt = 0
	local shown: CatchController.CatchInfo? = nil -- nil = closed
	local popped = false

	local function close()
		if shown == nil then
			return
		end
		shown = nil
		token += 1
		-- The world gets its input back at once, only the picture needs a moment to leave.
		catcher.Visible = false
		Menus.closed(MENU_ID)
		local stopCard = Kit.leave(plate, motion, function()
			back.Enabled = false
			gui.Enabled = false
			portrait.clear()
			showBurst(nil)
		end)
		local dimTween = Kit.fade(dim, 0.13, { BackgroundTransparency = 1 })
		stopLeaving = function()
			dimTween:Cancel()
			stopCard()
		end
	end

	local function pop()
		local info = shown
		local alien = info and Aliens.byId[info.caught.a]
		if info == nil or alien == nil or popped then
			return
		end
		popped = true
		name.Text = alien.name
		details.Visible = true
		stamp.Visible = info.isNew
		sign.root.Visible = info.isNew
		sign.show(alien.id, true)
		Kit.bump(signMotion, 1.8)
		portrait.setDark(false, 0.12)
		Kit.bump(subjectMotion, 1.3)
		Kit.bump(motion, 1.06)
		Kit.bump(stampMotion, 1.8)
	end

	local function press()
		if os.clock() - openedAt < INPUT_LOCK then
			return
		end
		if popped then
			close()
		else
			pop()
		end
	end
	catcher.Activated:Connect(press)

	return function(info: CatchController.CatchInfo)
		local alien = Aliens.byId[info.caught.a]
		if alien == nil then
			return
		end
		stopLeaving()
		token += 1
		local mine = token
		local rarity = Rarities.byId[alien.rarity]
		local rare = rarity.order >= BIG_FROM
		shown = info
		popped = false
		openedAt = os.clock()

		home(alien)
		drawTags(tags, info, alien, 4)
		border.Color = rarity.color
		-- A dark stage in the colour of the rarity.
		if rarity.id == "mythic" then
			-- Its dark colour is almost black and would swallow the alien.
			pictureColor.Color = ColorSequence.new(rarity.color:Lerp(Kit.Color.ink, 0.45), Kit.Color.ink)
		else
			pictureColor.Color = ColorSequence.new(rarity.colorDark, Kit.Color.ink)
		end
		showBurst(if rare then rarity else nil)
		name.Text = Strings.get("book.unknown")
		blurb.Text = alien.blurb
		value.Text = `{Kit.iconGlyph("stardust")} {Strings.get("reveal.value", { amount = Format.compact(info.value) })}`
		bonus.Text = if info.bonus > 0 then Strings.get("catch.perfect", { amount = Format.compact(info.bonus) }) else ""
		bonus.Visible = info.bonus > 0
		local key = CONFIRM_KEYS[InputController.kind()]
		skipKey.set(key)
		skipWord.Text = Strings.get(if key then "reveal.keepKey" else "reveal.keep")
		details.Visible = false
		stamp.Visible = false
		sign.root.Visible = false

		portrait.setDark(true, 0)
		task.spawn(portrait.show, info.caught, nil)
		subjectMotion.Scale = 0.8
		Kit.move(subjectMotion, if rare then SUSPENSE_RARE else SUSPENSE, Enum.EasingStyle.Quad, { Scale = 0.95 })
		dim.BackgroundTransparency = 1
		Kit.fade(dim, 0.18, { BackgroundTransparency = 0.45 })
		Kit.bump(motion, 0.7)
		catcher.Visible = true
		back.Enabled = true
		gui.Enabled = true
		Menus.opened(MENU_ID, press, press)

		task.delay(if rare then SUSPENSE_RARE else SUSPENSE, function()
			if mine == token then
				pop()
			end
		end)
		task.delay(if info.auto then STAY_AUTO elseif rare then STAY_RARE else STAY, function()
			if mine == token then
				close()
			end
		end)
	end
end

-- Shows one result. Also used by App.debugShow.
RevealCard.show = function(_info: CatchController.CatchInfo) end

function RevealCard.start()
	local showLine = buildLine()
	local showCard = buildCard()

	RevealCard.show = function(info: CatchController.CatchInfo)
		local alien = Aliens.byId[info.caught.a]
		if alien == nil then
			return
		end
		if info.isNew or Rarities.byId[alien.rarity].order >= BIG_FROM then
			showLine(nil)
			showCard(info)
		else
			showLine(info)
		end
	end

	-- The alien in the world still hides for `suspense` seconds, and the UI must not tell first.
	local waiting: CatchController.CatchInfo? = nil
	CatchController.result:Connect(function(info: CatchController.CatchInfo)
		if info.suspense <= 0 then
			waiting = nil
			RevealCard.show(info)
			return
		end
		waiting = info
		task.delay(info.suspense, function()
			if waiting == info then
				waiting = nil
				RevealCard.show(info)
			end
		end)
	end)
	-- The catch panel uses the same place, so the line leaves when the next catch begins.
	CatchView.changed:Connect(function(view: CatchView.View)
		if CatchView.isCatching(view.stage) then
			waiting = nil
			showLine(nil)
		end
	end)
end

return RevealCard
