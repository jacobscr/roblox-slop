--!strict
-- Shows the three signs on every sign stone, lit for the species this player knows, and says what a stone told.
-- The server decides when a stone is read.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local StarPals = script.Parent.Parent
local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local LightSigns = require(Shared.Config.LightSigns)
local Sites = require(Shared.Config.Sites)

local Net = require(StarPals.Net) :: any
local State = require(StarPals.State)
local SignView = require(StarPals.UI.SignView)
local AudioController = require(script.Parent.AudioController)

local PIXELS = 40 -- per stud
local VIEW_DISTANCE = 120 -- studs

local SignStoneController = {}

local faces: { [Instance]: { gui: SurfaceGui, draw: () -> () } } = {}

local function add(part: Instance)
	local stoneId = part:GetAttribute("StoneId")
	local stone = if type(stoneId) == "string" then LightSigns.stones.byId[stoneId] else nil
	if stone == nil or not part:IsA("BasePart") or faces[part] then
		return
	end
	local gui = Instance.new("SurfaceGui")
	gui.Name = "Signs"
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = PIXELS
	gui.LightInfluence = 0
	gui.MaxDistance = VIEW_DISTANCE
	-- One above the other on an upright stone, side by side on a wide one.
	local width, height = part.Size.X * PIXELS, part.Size.Y * PIXELS
	local upright = height > width
	local size = math.min(if upright then width else height, math.max(width, height) / #stone.signs) * 0.8
	local views: { SignView.View } = {}
	for index in stone.signs do
		local view = SignView.new(gui, size)
		local along = (index - 0.5) / #stone.signs
		view.root.AnchorPoint = Vector2.new(0.5, 0.5)
		view.root.Position = if upright then UDim2.fromScale(0.5, along) else UDim2.fromScale(along, 0.5)
		views[index] = view
	end
	local function draw()
		for index, alienId in stone.signs do
			views[index].show(alienId, State.isKnown(alienId))
		end
	end
	draw()
	gui.Parent = part
	faces[part] = { gui = gui, draw = draw }
end

local function remove(part: Instance)
	local face = faces[part]
	if face then
		faces[part] = nil
		face.gui:Destroy()
	end
end

local function onRead(message: any)
	local stone = if type(message) == "table" then LightSigns.stones.byId[message.stone] else nil
	if stone == nil then
		return
	end
	AudioController.play("catch.new")
	AudioController.haptic("success")
	if stone.call then
		State.showToast("success", "stone.call", {
			name = Aliens.byId[stone.call.alien].name,
			place = Sites.spots.byId[stone.call.at].name,
		})
	elseif stone.spot then
		State.showToast("success", "stone.spot", { name = Sites.spots.byId[stone.spot].name })
	end
end

function SignStoneController.start()
	Net.on("Stone.Read", onRead)
	CollectionService:GetInstanceAddedSignal(LightSigns.tag):Connect(add)
	CollectionService:GetInstanceRemovedSignal(LightSigns.tag):Connect(remove)
	for _, part in CollectionService:GetTagged(LightSigns.tag) do
		add(part)
	end
	State.changed:Connect(function(key: string)
		if key == "index" or key == "profile" then
			for _, face in faces do
				face.draw()
			end
		end
	end)
end

return SignStoneController
