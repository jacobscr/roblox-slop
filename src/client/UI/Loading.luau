--!strict
-- Cover until the profile is there. It opens as soon as State says "profile"; after a while it admits that it takes long.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Strings = require(Shared.Config.Strings)

local State = require(script.Parent.Parent.State)
local Face = require(script.Parent.Face)
local Kit = require(script.Parent.Kit)

local SLOW_SECONDS = 12
local FADE_SECONDS = 0.3

local Loading = {}

function Loading.start()
	if State.isReady() then
		return
	end
	local gui = Kit.screen("Loading", Kit.Order.loading, Enum.ScreenInsets.None)
	local cover = Kit.box(gui, { name = "Cover", color = Kit.Color.dusk })
	cover.Active = true
	cover.InputSink = Enum.InputSink.All
	local content = Kit.box(cover, {
		name = "Content",
		size = UDim2.fromOffset(420, 200),
		position = UDim2.fromScale(0.5, 0.5),
		anchor = Vector2.new(0.5, 0.5),
	})
	Kit.C.list(content, Enum.FillDirection.Vertical, 10)
	Kit.fit(content)
	local face = Face.new(content, 84, 1)
	face.setColors(Color3.fromRGB(140, 232, 226), Color3.fromRGB(255, 176, 92))
	Kit.text(content, { name = "Title", text = Strings.get("game.title"), size = 38, order = 2 })
	local status = Kit.text(content, { name = "Status", text = Strings.get("common.loading"), size = 20, calm = true, order = 3 })

	task.delay(SLOW_SECONDS, function()
		status.Text = Strings.get("error.loading")
		face.setMood("curious")
	end)
	task.spawn(function()
		State.waitReady()
		content.Visible = false
		Kit.fade(cover, FADE_SECONDS, { BackgroundTransparency = 1 })
		task.wait(FADE_SECONDS)
		gui.Enabled = false -- kept, because Kit still scales its content
	end)
end

return Loading
