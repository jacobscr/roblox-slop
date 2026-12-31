--!strict
-- Flight sequence: the painted landscape of the target planet, the own rocket rising in front of it, then a short
-- fade. Waits with task.wait instead of tween events, so a cancelled tween can never leave the curtain closed,
-- and travelEnded always opens it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)

local State = require(script.Parent.Parent.State)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local TravelController = require(script.Parent.Parent.Controllers.TravelController)
local Kit = require(script.Parent.Kit)
local PlanetArt = require(script.Parent.PlanetArt)

local CLOSE_SECONDS = 0.35
local COUNT_SECONDS = 1.05 -- the rocket shakes on the ground
local RISE_SECONDS = 1.2
local OPEN_SECONDS = 0.45
local ROCKET, ROCKET_SMALL = 320, 150
local SMOKE = 9

local TravelFade = {}

-- Both yield until the animation is over. Set by start(); App.debugShow uses them too.
TravelFade.out = function(_siteId: string) end
TravelFade.back = function() end

function TravelFade.start()
	local gui = Kit.screen("Travel", Kit.Order.travel, Enum.ScreenInsets.None)
	gui.Enabled = false
	local curtain = Kit.box(gui, { name = "Curtain", color = Kit.Theme.Palette.backdrop })
	curtain.Active = true
	curtain.InputSink = Enum.InputSink.All

	-- Built for the first flight: nobody needs these shapes before.
	local arts: { [string]: CanvasGroup } = {}
	local scene = Kit.box(curtain, { name = "Scene" })
	local function showArt(site: any)
		if arts[site.id] == nil then
			arts[site.id] = PlanetArt.new(scene, site.planet, UDim.new(0, 0), site.id)
		end
		for id, art in arts do
			art.Visible = id == site.id
		end
	end

	local front = Kit.box(curtain, { name = "Front", z = 3 })
	local rocketSlot = Kit.box(front, {
		name = "Rocket",
		size = UDim2.fromOffset(ROCKET, ROCKET),
		position = UDim2.fromScale(0.5, 0.6),
		anchor = Vector2.new(0.5, 0.5),
	})
	Kit.fit(rocketSlot)
	Kit.onLayout(function()
		local size = if Kit.isSmall() then ROCKET_SMALL else ROCKET
		rocketSlot.Size = UDim2.fromOffset(size, size)
	end)
	local rocket = Kit.picture(rocketSlot, "Rocket", "rocket")
	rocket.AnchorPoint = Vector2.new(0.5, 0.5)
	rocket.Position = UDim2.fromScale(0.5, 0.5)
	rocket.Rotation = -45 -- the picture points to the upper right

	-- Soft clouds that swell under the engine and stay on the ground.
	local ground = Kit.box(front, {
		name = "Smoke",
		size = UDim2.fromOffset(ROCKET, ROCKET),
		position = UDim2.fromScale(0.5, 0.62),
		anchor = Vector2.new(0.5, 0),
		z = 0,
	})
	Kit.fit(ground)
	local puffs: { Frame } = {}
	for index = 1, SMOKE do
		puffs[index] = Kit.box(ground, {
			name = "Puff",
			anchor = Vector2.new(0.5, 0.5),
			color = Color3.fromRGB(255, 246, 252),
			radius = UDim.new(0.5, 0),
		})
	end
	local function smoke()
		local size = if Kit.isSmall() then ROCKET_SMALL else ROCKET
		for index, puff in puffs do
			local side = (index - (SMOKE + 1) / 2) / ((SMOKE - 1) / 2) -- -1 to 1
			local big = size * (0.55 - 0.22 * math.abs(side)) * (if index % 2 == 0 then 1.15 else 0.9)
			puff.Size = UDim2.new()
			puff.Position = UDim2.new(0.5, 0, 0, size * 0.42)
			puff.BackgroundTransparency = 0.06
			Kit.move(puff, COUNT_SECONDS + RISE_SECONDS * 0.6, Enum.EasingStyle.Quart, {
				Size = UDim2.fromOffset(big, big),
				Position = UDim2.new(0.5, side * size * 0.85, 0, size * (0.46 + 0.05 * math.abs(side))),
			})
		end
	end
	local words = Kit.box(front, {
		name = "Words",
		size = UDim2.fromOffset(640, 100),
		position = UDim2.fromScale(0.5, 0.12),
		anchor = Vector2.new(0.5, 0),
	})
	Kit.fit(words)
	local target = Kit.text(words, { name = "Target", size = 46, box = UDim2.new(1, 0, 0, 58) })
	local count = Kit.text(words, { name = "Count", size = 26, box = UDim2.new(1, 0, 0, 34), position = UDim2.fromOffset(0, 60) })

	local flight = 0
	TravelFade.out = function(siteId: string)
		flight += 1
		local mine = flight
		local site = Sites.byId[siteId]
		showArt(site)
		target.Text = Strings.get("map.nextStop", { name = site.name })
		count.Text = Strings.get("map.flying")
		scene.Visible = true
		front.Visible = true
		rocketSlot.Position = UDim2.fromScale(0.5, 0.62)
		gui.Enabled = true
		curtain.BackgroundTransparency = 1
		Kit.fade(curtain, CLOSE_SECONDS, { BackgroundTransparency = 0 })
		local art = arts[site.id]
		art.GroupTransparency = 1
		Kit.fade(art, CLOSE_SECONDS, { GroupTransparency = 0 })
		AudioController.play("travel.launch")
		smoke()

		-- A short tremble before the start, not with reduced motion.
		local started = os.clock()
		while os.clock() - started < COUNT_SECONDS do
			if not Kit.isCalm() then
				local t = os.clock() - started
				rocketSlot.Position = UDim2.new(0.5, math.sin(t * 70) * 3 * t, 0.62, 0)
			end
			task.wait()
		end
		if mine ~= flight then
			return
		end
		rocketSlot.Position = UDim2.fromScale(0.5, 0.62)
		Kit.move(rocketSlot, RISE_SECONDS, Enum.EasingStyle.Quad, { Position = UDim2.fromScale(0.5, -0.3) }, Enum.EasingDirection.In)
		task.wait(RISE_SECONDS)
		curtain.BackgroundTransparency = 0
	end
	TravelFade.back = function()
		front.Visible = false
		for _, art in arts do
			Kit.fade(art, OPEN_SECONDS, { GroupTransparency = 1 })
		end
		Kit.fade(curtain, OPEN_SECONDS, { BackgroundTransparency = 1 })
		task.wait(OPEN_SECONDS)
		gui.Enabled = false
	end

	TravelController.setFadeHandlers(function(info: TravelController.TravelInfo)
		TravelFade.out(info.to)
	end, function(info: TravelController.TravelInfo)
		local site = Sites.byId[info.to]
		if site and State.getSite() == info.to then
			AudioController.play("travel.land")
			State.showToast("info", "map.welcome", { name = site.name })
		end
		TravelFade.back()
	end)
	TravelController.travelEnded:Connect(function()
		gui.Enabled = false
	end)
end

return TravelFade
