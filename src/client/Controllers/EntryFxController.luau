--!strict
-- The way through the clouds: glow and streaks around the ship, clouds that rush in and close, and a cloud deck that
-- hangs above a landing site until the site is really there. Built from parts, frames and one ColorCorrection, no images.
-- The clouds stay closed until open() is called, so nobody ever sees an empty world. FlightController decides when.
-- With less motion (settings.calm) it is only a soft white fade: no streaks, no rushing puffs, no glow.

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

local PUFFS = 14
local STREAKS = 16
local PUFF_NEAR, PUFF_FAR = 10, 130
local STREAK_FAR = 90
local DECK_PUFFS = 34
local DECK_RADIUS = 760
local DECK_OPEN = 0.5 -- transparency of the puffs once the site is there
local DECK_FADE = 0.8
local HIDDEN = CFrame.new(0, 12000, 0) -- pooled parts wait here; far above everything
local WHITE = Color3.fromRGB(255, 252, 255)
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
type Deck = { model: Folder, plate: BasePart, puffs: { BasePart }, height: number, transparency: number, target: number }

local EntryFxController = {}

local started = false
local run: Run? = nil
local deck: Deck? = nil
local puffs: { Puff } = {}
local streaks: { Puff } = {}
local shell: BasePart? = nil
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
	cover.BackgroundColor3 = WHITE
	cover.BackgroundTransparency = 1
	cover.ZIndex = 2
	cover.Parent = screen
	white = cover
	screen.Parent = (Players.LocalPlayer :: Player):WaitForChild("PlayerGui")
	gui = screen

	for index = 1, PUFFS do
		local part = cloudPart("EntryPuff", index)
		part.CFrame = HIDDEN
		part.Parent = Fx.folder()
		local angle = index * 2.4
		puffs[index] = { part = part, x = math.cos(angle), y = math.sin(angle), z = index / PUFFS, size = rng:NextNumber(26, 44) }
	end
	for index = 1, STREAKS do
		local part = Fx.egg("EntryStreak", Vector3.new(0.25, 0.25, 14), HOT, Enum.Material.Neon)
		part.CFrame = HIDDEN
		part.Parent = Fx.folder()
		local angle = index * 2.4
		streaks[index] = { part = part, x = math.cos(angle), y = math.sin(angle), z = index / STREAKS, size = rng:NextNumber(5, 13) }
	end
	local ball = Fx.egg("EntryShell", Vector3.new(16, 14, 22), HOT, Enum.Material.Neon)
	ball.Transparency = 1
	ball.CFrame = HIDDEN
	ball.Parent = Fx.folder()
	shell = ball

	-- On the camera: Lighting belongs to LightingController.
	local color = Instance.new("ColorCorrectionEffect")
	color.Name = "StarPalsEntry"
	color.Enabled = false
	correction = color
end

local function hideParts()
	for _, item in puffs do
		item.part.CFrame = HIDDEN
	end
	for _, item in streaks do
		item.part.CFrame = HIDDEN
	end
	if shell then
		shell.CFrame = HIDDEN
	end
end

-- Frames ----------------------------------------------------------------------------

local function drawRun(current: Run, deltaTime: number)
	current.elapsed += deltaTime
	local look = FlightSim.entryLook(current.elapsed, current.openedAt, current.calm)
	local camera = workspace.CurrentCamera
	local tone = if current.direction == "down" then HOT else COOL
	if white then
		-- The frame alone closes the view; the puffs only make it look like clouds.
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
		local closing = math.clamp(look.cloud + look.glow * 0.4, 0, 1)
		for _, item in puffs do
			item.z -= deltaTime * 1.7
			if item.z <= 0 then
				item.z += 1
			end
			local away = PUFF_NEAR + (PUFF_FAR - PUFF_NEAR) * item.z
			local spread = 8 + away * 0.45
			item.part.Size = Vector3.new(item.size * 1.6, item.size * 0.6, item.size)
			item.part.Transparency = 1 - closing * 0.75
			item.part.CFrame = CFrame.new((view * CFrame.new(item.x * spread, item.y * spread, -away)).Position)
		end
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
	-- The plate has to be gone early: a half open flat disc looks like glass.
	current.plate.Transparency = math.clamp(clear * 2.5, 0, 1)
	local camera = workspace.CurrentCamera
	if camera and camera.CFrame.Position.Y < current.height - 40 and current.target > 0 then
		current.target = 1 -- from below the sky is free
	end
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
	if run == nil and deck == nil and frameConnection then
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

-- A glowing shell around the nose, placed every frame by whoever knows the ship. glow follows the run.
function EntryFxController.wrap(hull: CFrame)
	local part, current = shell, run
	if part == nil or current == nil or current.calm then
		return
	end
	local look = FlightSim.entryLook(current.elapsed, current.openedAt, current.calm)
	part.Color = if current.direction == "down" then HOT else COOL
	part.Transparency = 1 - look.glow * (1 - look.cloud) * 0.16
	part.CFrame = hull * CFrame.new(0, 0, -4)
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
	deck = { model = folder, plate = plate, puffs = list, height = height, transparency = 0, target = 0 }
	wake()
end

function EntryFxController.setDeckReady()
	if deck and deck.target == 0 then
		deck.target = DECK_OPEN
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
