--!strict
-- Curtain for flights. Waits with task.wait instead of tween events, so a cancelled tween can never leave it
-- closed, and travelEnded always opens it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)

local State = require(script.Parent.Parent.State)
local AudioController = require(script.Parent.Parent.Controllers.AudioController)
local TravelController = require(script.Parent.Parent.Controllers.TravelController)
local Kit = require(script.Parent.Kit)

local CLOSE_SECONDS = 0.3
local LAUNCH_SECONDS = 1.5
local OPEN_SECONDS = 0.4

local TravelFade = {}

-- Both yield until the animation is over. Set by start(); App.debugShow uses them too.
TravelFade.out = function() end
TravelFade.back = function() end

function TravelFade.start()
	local gui = Kit.screen("Travel", Kit.Order.travel, Enum.ScreenInsets.None)
	gui.Enabled = false
	local curtain = Kit.box(gui, { name = "Curtain", color = Kit.Theme.Palette.backdrop })
	curtain.Active = true
	curtain.InputSink = Enum.InputSink.All
	local content = Kit.box(curtain, {
		name = "Content",
		size = UDim2.fromOffset(400, 150),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
	})
	Kit.fit(content)
	local rocket = Kit.glyph(content, "Rocket", Kit.iconGlyph("rocket"), 84)
	rocket.AnchorPoint = Vector2.new(0.5, 0)
	Kit.text(content, {
		name = "Text",
		text = Strings.get("map.flying"),
		size = Kit.TextSize.title,
		box = UDim2.new(1, 0, 0, 40),
		position = UDim2.fromOffset(0, 104),
	})

	TravelFade.out = function()
		gui.Enabled = true
		content.Visible = true
		curtain.BackgroundTransparency = 1
		Kit.fade(curtain, CLOSE_SECONDS, { BackgroundTransparency = 0 })
		rocket.Position = UDim2.new(0.5, 0, 0, 14)
		Kit.move(rocket, LAUNCH_SECONDS, Enum.EasingStyle.Back, { Position = UDim2.new(0.5, 0, 0, -20) }, Enum.EasingDirection.In)
		AudioController.play("travel.launch")
		task.wait(LAUNCH_SECONDS)
		curtain.BackgroundTransparency = 0
	end
	TravelFade.back = function()
		content.Visible = false
		Kit.fade(curtain, OPEN_SECONDS, { BackgroundTransparency = 1 })
		task.wait(OPEN_SECONDS)
		gui.Enabled = false
	end

	TravelController.setFadeHandlers(function()
		TravelFade.out()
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
