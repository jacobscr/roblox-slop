--!strict
-- The way through the clouds: heat at the nose, streaks, vapour that rushes in and closes, and a cloud deck that
-- hangs above a landing site until the site is really there. Vapour is particles: half clear meshes look like glass.
-- The clouds stay closed until open() is called, so nobody ever sees an empty world. FlightController decides when.
-- With less motion (settings.calm) it is only a soft white fade: no streaks, no rushing vapour, no glow.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Flight = require(Shared.Config.Flight)
local FlightSim = require(Shared.Logic.FlightSim)

local AudioController = require(script.Parent.AudioController)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local Stock = require(script.Parent.Parent.Util.Stock)

export type Direction = "down" | "up"

local VAPOUR = 46 -- particles per second in front of the camera, at full strength
local STREAKS = 16
local VAPOUR_FAR = 120
local STREAK_FAR = 90
local DECK_PUFFS = 34
local DECK_RADIUS = 760
local DECK_FADE = 0.28 -- gone at once; the vapour covers it
local DECK_VAPOUR = 1.5 -- seconds
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local HIDDEN = CFrame.new(0, 12000, 0) -- pooled parts wait here; far above everything
local WHITE = Color3.fromRGB(255, 252, 255)
local CLOUD = Color3.fromRGB(205, 215, 224) -- the closed view; pure white blinds
local HOT = Color3.fromRGB(255, 176, 120)
local COOL = Color3.fromRGB(150, 200, 255)
local GUI_ORDER = 8 -- below the HUD, so buttons and texts stay readable

type Puff = { part: BasePart, x: number, y: number, z: number, size: number }
type Run = {
	direction: Direction,
	elapsed: number,
	openedAt: number?,
	calm: boolean,
	covered: boolean,
}
type Deck = { model: Folder, plate: BasePart, puffs: { BasePart }, transparency: number, target: number }

local EntryFxController = {}

local started = false
local run: Run? = nil
local deck: Deck? = nil
local vapour: BasePart? = nil
local vapourLeft = 0 -- seconds of vapour after the deck has opened
local streaks: { Puff } = {}
local heat: BasePart? = nil
local correction: ColorCorrectionEffect? = nil
local gui: ScreenGui? = nil
local white: Frame? = nil
local edges: { Frame } = {}
local frameConnection: RBXScriptConnection? = nil
local rng = Random.new()

-- Building -----------------------------------------------------------------------

local function newEdge(parent: Instance, name: string, size: UDim2, position: UDim2, anchor: Vector2, rotation: number): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.BorderSizePixel = 0
	frame.Size = size
	frame.Position = position
	frame.AnchorPoint = anchor
	frame.BackgroundTransparency = 1
	local gradient = Instance.new("UIGradient")
	gradient.Rotation = rotation
	gradient.Transparency = NumberSequence.new(0, 1)
	gradient.Parent = frame
	frame.Parent = parent
	return frame
end

-- A bank of cloud from Blender; an egg as long as the stock is not there.
local function cloudPart(name: string, index: number): BasePart
	local pieces = Stock.pieces("cloud_bank")
	local part: BasePart
	if pieces then
		part = pieces[index % #pieces + 1].part
		part.Name, part.CastShadow, part.Color = name, false, WHITE
	else
		part = Fx.egg(name, Vector3.one, WHITE, Enum.Material.SmoothPlastic)
	end
	return part
end

-- An invisible part with one emitter on its front.
local function carrier(name: string, size: Vector3, look: (ParticleEmitter) -> ()): BasePart
	local part = Fx.egg(name, size, WHITE, Enum.Material.SmoothPlastic)
	part.Transparency = 1
	part.CFrame = HIDDEN
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = "Emitter"
	emitter.Enabled = false
	emitter.Texture = SMOKE
	emitter.Shape = Enum.ParticleEmitterShape.Box
	emitter.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	look(emitter)
	emitter.Parent = part
	part.Parent = Fx.folder()
	return part
end

-- Comes towards the camera and is gone before it gets there.
local function vapourLook(emitter: ParticleEmitter)
	emitter.EmissionDirection = Enum.NormalId.Back
	emitter.LockedToPart = true
	emitter.Lifetime = NumberRange.new(1, 1.35)
	emitter.Speed = NumberRange.new(70, 84)
	emitter.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 30), NumberSequenceKeypoint.new(1, 52) })
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.3, 0.45),
		NumberSequenceKeypoint.new(0.75, 0.6),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.Color = ColorSequence.new(CLOUD)
	emitter.LightInfluence = 0.4
	emitter.Rotation = NumberRange.new(0, 360)
	emitter.RotSpeed = NumberRange.new(-20, 20)
end

-- Hot air that tears off at the nose.
local function heatLook(emitter: ParticleEmitter)
	emitter.EmissionDirection = Enum.NormalId.Back
	emitter.LockedToPart = true
	emitter.Lifetime = NumberRange.new(0.16, 0.28)
	emitter.Speed = NumberRange.new(40, 62)
	emitter.SpreadAngle = Vector2.new(16, 10)
	emitter.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.2), NumberSequenceKeypoint.new(1, 4) })
	emitter.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(1, 1) })
	emitter.LightEmission = 0.9
	emitter.LightInfluence = 0
	emitter.Rotation = NumberRange.new(0, 360)
end

local function emit(part: BasePart?, rate: number)
	local emitter = if part then part:FindFirstChildOfClass("ParticleEmitter") else nil
	if emitter then
		emitter.Enabled = rate > 0.5
		emitter.Rate = rate
	end
end

local function build()
	if gui then
		return
	end
	local screen = Instance.new("ScreenGui")
	screen.Name = "StarPals_Entry"
	screen.ResetOnSpawn = false
	screen.ScreenInsets = Enum.ScreenInsets.None
	screen.DisplayOrder = GUI_ORDER
	screen.Enabled = false
	-- Strong at the border of the screen, clear towards the middle.
	edges = {
		newEdge(screen, "Left", UDim2.fromScale(0.3, 1), UDim2.new(), Vector2.zero, 0),
		newEdge(screen, "Right", UDim2.fromScale(0.3, 1), UDim2.fromScale(1, 0), Vector2.new(1, 0), 180),
		newEdge(screen, "Top", UDim2.fromScale(1, 0.35), UDim2.new(), Vector2.zero, 90),
		newEdge(screen, "Bottom", UDim2.fromScale(1, 0.35), UDim2.fromScale(0, 1), Vector2.new(0, 1), -90),
	}
	local cover = Instance.new("Frame")
	cover.Name = "Clouds"
	cover.BorderSizePixel = 0
	cover.Size = UDim2.fromScale(1, 1)
	cover.BackgroundColor3 = CLOUD
	cover.BackgroundTransparency = 1
	cover.ZIndex = 2
	cover.Parent = screen
	white = cover
	screen.Parent = (Players.LocalPlayer :: Player):WaitForChild("PlayerGui")
	gui = screen

	vapour = carrier("EntryVapour", Vector3.new(150, 84, 1), vapourLook)
	for index = 1, STREAKS do
		local part = Fx.egg("EntryStreak", Vector3.new(0.25, 0.25, 14), HOT, Enum.Material.Neon)
		part.CFrame = HIDDEN
		part.Parent = Fx.folder()
		local angle = index * 2.4
		streaks[index] = { part = part, x = math.cos(angle), y = math.sin(angle), z = index / STREAKS, size = rng:NextNumber(5, 13) }
	end
	heat = carrier("EntryHeat", Vector3.new(7, 2, 1), heatLook)

	-- On the camera: Lighting belongs to LightingController.
	local color = Instance.new("ColorCorrectionEffect")
	color.Name = "StarPalsEntry"
	color.Enabled = false
	correction = color
end

local function hideParts()
	emit(vapour, 0)
	emit(heat, 0)
	for _, item in streaks do
		item.part.CFrame = HIDDEN
	end
end

-- Frames ----------------------------------------------------------------------------

local function drawRun(current: Run, deltaTime: number)
	current.elapsed += deltaTime
	local look = FlightSim.entryLook(current.elapsed, current.openedAt, current.calm)
	local camera = workspace.CurrentCamera
	local tone = if current.direction == "down" then HOT else COOL
	if white then
		-- The frame alone closes the view; the vapour only makes it look like clouds.
		white.BackgroundTransparency = 1 - look.cloud
	end
	for _, edge in edges do
		edge.BackgroundColor3 = tone
		edge.BackgroundTransparency = 1 - look.glow * 0.75
	end
	if correction then
		correction.Parent = camera
		correction.Enabled = not current.calm
		correction.TintColor = WHITE:Lerp(tone, look.glow * 0.25 * (1 - look.cloud))
		correction.Brightness = look.glow * 0.05
	end
	if look.covered and not current.covered then
		current.covered = true
	end
	if camera and not current.calm then
		local view = camera.CFrame
		if vapour then
			vapour.CFrame = view * CFrame.new(0, 0, -VAPOUR_FAR)
		end
		emit(vapour, VAPOUR * math.clamp(look.cloud + look.glow * 0.4, 0, 1))
		for _, item in streaks do
			item.z -= deltaTime * 3.2
			if item.z <= 0 then
				item.z += 1
			end
			item.part.Color = tone
			item.part.Transparency = 1 - look.glow * (1 - look.cloud) * 0.7
			item.part.CFrame = view * CFrame.new(item.x * item.size, item.y * item.size, -STREAK_FAR * item.z)
		end
	end
	if look.finished then
		run = nil
		hideParts()
		if gui then
			gui.Enabled = false
		end
		if correction then
			correction.Enabled = false
			correction.Parent = nil
		end
	end
end

local function drawDeck(current: Deck, deltaTime: number)
	local blend = math.min(1, deltaTime * 3 / DECK_FADE)
	current.transparency += (current.target - current.transparency) * blend
	local clear = math.clamp(current.transparency, 0, 1)
	for _, part in current.puffs do
		part.Transparency = clear
	end
	current.plate.Transparency = clear
	if current.target >= 1 and clear > 0.985 then
		current.model:Destroy()
		deck = nil
	end
end

local function onFrame(deltaTime: number)
	if run then
		drawRun(run, deltaTime)
	end
	if deck then
		drawDeck(deck, deltaTime)
	end
	if run == nil and vapourLeft > 0 then
		vapourLeft = math.max(0, vapourLeft - deltaTime)
		local camera = workspace.CurrentCamera
		if vapour and camera then
			vapour.CFrame = camera.CFrame * CFrame.new(0, 0, -VAPOUR_FAR)
		end
		emit(vapour, VAPOUR * 0.8 * vapourLeft / DECK_VAPOUR)
	end
	if run == nil and deck == nil and vapourLeft <= 0 and frameConnection then
		frameConnection:Disconnect()
		frameConnection = nil
	end
end

local function wake()
	if frameConnection == nil then
		frameConnection = RunService.PreRender:Connect(onFrame)
	end
end

-- For FlightController --------------------------------------------------------------------

-- Glow, then closed clouds. They stay closed until open().
function EntryFxController.begin(direction: Direction)
	build()
	run = { direction = direction, elapsed = 0, openedAt = nil, calm = Motion.isReduced(), covered = false }
	if gui then
		gui.Enabled = true
	end
	AudioController.play("travel.launch", { volume = 0.7, speed = if direction == "down" then 0.8 else 1.1 })
	AudioController.haptic("warning")
	wake()
end

-- True as soon as nothing of the world can be seen any more.
function EntryFxController.isCovered(): boolean
	return run ~= nil and run.covered and run.openedAt == nil
end

function EntryFxController.isRunning(): boolean
	return run ~= nil
end

-- Lets the clouds part. Called too early, they close first and open right after.
function EntryFxController.open()
	local current = run
	if current and current.openedAt == nil then
		current.openedAt = current.elapsed
	end
end

-- For the camera: 0 to 1.
function EntryFxController.getShake(): number
	local current = run
	if current == nil then
		return 0
	end
	return FlightSim.entryLook(current.elapsed, current.openedAt, current.calm).shake
end

-- Heat at the nose, placed every frame by whoever knows the ship. The glow follows the run.
function EntryFxController.wrap(hull: CFrame)
	local part, current = heat, run
	if part == nil or current == nil or current.calm then
		return
	end
	local look = FlightSim.entryLook(current.elapsed, current.openedAt, current.calm)
	local emitter = part:FindFirstChildOfClass("ParticleEmitter")
	if emitter then
		emitter.Color = ColorSequence.new(if current.direction == "down" then HOT else COOL)
	end
	part.CFrame = hull * CFrame.new(0, 0, -8)
	emit(part, 70 * look.glow * (1 - look.cloud))
end

-- Clouds above a site. Closed (opaque, with a plate) until setDeckReady.
function EntryFxController.showDeck(origin: Vector3)
	EntryFxController.hideDeck()
	local folder = Instance.new("Folder")
	folder.Name = "CloudDeck"
	local height = origin.Y + Flight.site.deck
	local plate = Fx.egg("DeckPlate", Vector3.new(DECK_RADIUS * 2.4, 6, DECK_RADIUS * 2.4), WHITE, Enum.Material.SmoothPlastic)
	plate.CFrame = CFrame.new(origin.X, height - 6, origin.Z)
	plate.Parent = folder
	local list: { BasePart } = {}
	for index = 1, DECK_PUFFS do
		local angle = index * 2.39996
		local reach = DECK_RADIUS * math.sqrt(index / DECK_PUFFS)
		local size = rng:NextNumber(150, 270)
		local puff = cloudPart("DeckPuff", index)
		puff.Size = Vector3.new(size * 1.5, size * 0.3, size)
		puff.CFrame = CFrame.new(
			origin.X + math.cos(angle) * reach,
			height + rng:NextNumber(-14, 14),
			origin.Z + math.sin(angle) * reach
		) * CFrame.Angles(0, rng:NextNumber(0, math.pi), 0)
		puff.Parent = folder
		list[index] = puff
	end
	folder.Parent = Fx.folder()
	deck = { model = folder, plate = plate, puffs = list, transparency = 0, target = 0 }
	wake()
end

function EntryFxController.setDeckReady()
	if deck and deck.target == 0 then
		deck.target = 1
		if not Motion.isReduced() then
			vapourLeft = DECK_VAPOUR
		end
	end
end

-- True while a closed deck still hides a site that is not there yet.
function EntryFxController.isDeckClosed(): boolean
	return deck ~= nil and deck.target == 0
end

function EntryFxController.hideDeck()
	if deck then
		deck.model:Destroy()
		deck = nil
	end
end

-- Everything off at once, for a respawn or a flight that ended.
function EntryFxController.clear()
	EntryFxController.hideDeck()
	EntryFxController.open()
end

function EntryFxController.start()
	if started then
		return
	end
	started = true
	build() -- now, so that the first entry does not hitch
end

return EntryFxController
