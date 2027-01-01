--!strict
-- A still picture of one alien or robot in a ViewportFrame. `setDark` turns it into a black shape for the moment before the reveal.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Robots = require(Shared.Config.Robots)
local Sites = require(Shared.Config.Sites)
local Types = require(Shared.Types)

local AlienModels = require(script.Parent.Parent.Util.AlienModels)
local BotModel = require(script.Parent.Parent.Util.BotModel)
local Kit = require(script.Parent.Kit)

type Picture = { model: Model, size: Vector3 }
export type Portrait = {
	frame: ViewportFrame,
	-- May yield the very first time. keep = copy a stored model, for the many small pictures in lists.
	show: (caught: Types.CaughtAlien, keep: boolean?) -> (),
	-- A resident. false = the place has no robot models, nothing is shown.
	showRobot: (look: Robots.Look) -> boolean,
	setDark: (dark: boolean, seconds: number) -> (),
	clear: () -> (),
}

local FIELD_OF_VIEW = 30
local ROOM = 1.12 -- air around the alien; below 1 it fills the frame up to the edges
local TURN = math.rad(18) -- a little from the side looks rounder than straight on
local TILT = math.rad(-6)

local Portrait = {}

local stored: { [string]: AlienModels.Built } = {}

local function build(alien: Types.AlienDef, caught: Types.CaughtAlien): AlienModels.Built
	local site = Sites.byId[alien.site]
	return AlienModels.build(alien.look, {
		size = caught.z,
		shiny = caught.sh == true,
		weatherVariant = if caught.wv and site then site.weather else nil,
	})
end

local function copyStored(alien: Types.AlienDef, caught: Types.CaughtAlien): AlienModels.Built
	local key = `{caught.a}:{caught.z}:{caught.sh == true}:{caught.wv == true}`
	local original = stored[key]
	if original == nil then
		original = build(alien, caught)
		stored[key] = original
	end
	local copy = table.clone(original)
	copy.model = original.model:Clone()
	return copy
end

local function buildRobot(look: Robots.Look): Picture?
	local model = Instance.new("Model")
	local bot = BotModel.build(model, look)
	if bot == nil then
		model:Destroy()
		return nil
	end
	local parts: { BasePart }, frames: { CFrame } = {}, {}
	BotModel.draw(bot, CFrame.identity, BotModel.gait(), CFrame.identity, parts, frames)
	for index, part in parts do
		part.CFrame = frames[index]
	end
	return { model = model, size = model:GetExtentsSize() }
end

function Portrait.new(parent: Instance, room: number?): Portrait
	local frame = Instance.new("ViewportFrame")
	frame.Name = "Portrait"
	frame.BackgroundTransparency = 1
	frame.Size = UDim2.fromScale(1, 1)
	frame.Ambient = Color3.fromRGB(196, 200, 204)
	frame.LightColor = Color3.fromRGB(255, 248, 235)
	frame.LightDirection = Vector3.new(0.5, -1, 0.8)
	frame.Parent = parent
	local camera = Instance.new("Camera")
	camera.FieldOfView = FIELD_OF_VIEW
	camera.Parent = frame
	frame.CurrentCamera = camera

	local model: Model? = nil
	local request = 0

	local function clear()
		request += 1
		if model then
			model:Destroy()
			model = nil
		end
	end

	local function put(make: () -> Picture)
		clear()
		local token = request
		local built = make()
		if token ~= request then
			built.model:Destroy() -- another alien was asked for while this one was being built
			return
		end
		model = built.model
		built.model.Parent = frame
		-- Every size fills the frame; the card names the size in words.
		local box = built.model:GetBoundingBox()
		local reach = math.max(built.size.X, built.size.Y, built.size.Z) / 2
		local distance = reach * (room or ROOM) / math.tan(math.rad(FIELD_OF_VIEW / 2)) + built.size.Z / 2
		-- Models look along -Z, so the camera stands there and looks back.
		camera.CFrame = CFrame.new(box.Position)
			* CFrame.Angles(0, math.pi + TURN, 0)
			* CFrame.Angles(TILT, 0, 0)
			* CFrame.new(0, 0, distance)
	end

	return {
		frame = frame,
		clear = clear,
		setDark = function(dark: boolean, seconds: number)
			local color = if dark then Color3.new(0, 0, 0) else Color3.new(1, 1, 1)
			if seconds > 0 then
				Kit.fade(frame, seconds, { ImageColor3 = color })
			else
				frame.ImageColor3 = color
			end
		end,
		show = function(caught: Types.CaughtAlien, keep: boolean?)
			local alien = Aliens.byId[caught.a]
			if alien == nil then
				clear()
				return
			end
			put(function(): AlienModels.Built
				return if keep then copyStored(alien, caught) else build(alien, caught)
			end)
		end,
		showRobot = function(look: Robots.Look): boolean
			local picture = buildRobot(look)
			if picture == nil then
				clear()
				return false
			end
			put(function(): Picture
				return picture
			end)
			return true
		end,
	}
end

return Portrait
