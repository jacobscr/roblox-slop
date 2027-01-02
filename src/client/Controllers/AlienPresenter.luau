--!strict
-- Shows the player's own catch in the world: treat, rustling, silhouette, moods, beam, capsule, escape.
-- Only listens to CatchController and never decides anything. One rig, built once and reused.
--
-- A single PreRender connection runs while something is visible. Poses are springs that chase targets, so
-- every state can interrupt every other one. The beam reacts inside the input event, not a frame later.
-- Readability: each mood has a face, a pose, a symbol, a sound and a colour.

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Economy = require(Shared.Config.Economy)
local Flight = require(Shared.Config.Flight)
local Held = require(Shared.Config.Held)
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local Treats = require(Shared.Config.Treats)
local Stats = require(Shared.Logic.Stats)

local State = require(script.Parent.Parent.State)
local Kit = require(script.Parent.Parent.UI.Kit)
local AlienModels = require(script.Parent.Parent.Util.AlienModels)
local CatchCamera = require(script.Parent.Parent.Util.CatchCamera)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local WorldText = require(script.Parent.Parent.Util.WorldText)
local Spring = require(script.Parent.Parent.Util.Spring)
local AudioController = require(script.Parent.AudioController)
local CatchController = require(script.Parent.CatchController)
local GroundCoverController = require(script.Parent.GroundCoverController)
local SpotController = require(script.Parent.SpotController)

type Mode = "none" | "treat" | "stand" | "celebrate" | "reveal" | "capture" | "leave"
type Flight = {
	part: Part,
	active: boolean,
	from: Vector3,
	time: number,
	duration: number,
	lift: number,
}

local rgb = Color3.fromRGB

local BAIT_OPENING = 0.7 -- how far the tall cover bends aside for the bait
local ANTICIPATION = 0.1 -- of the throw: pull back before letting go
local THROW_LIFT = 5
local WAY_LENGTH = 13 -- studs from the first rustle to the bait
local WAY_WIDTH = 2.2 -- it does not come in a straight line
local REVEAL_TIME = 0.55
local REVEAL_TIME_QUICK = 0.25
local REVEAL_STAY = 0.8 -- share of the suspense added to the reveal, so rare aliens can be looked at
local SHRINK_TIME = 0.2
local FLIGHT_TIME = 0.45
local LEAVE_TIME = 0.35
local STEP_EVERY = 0.09 -- between two footprints
local HIDE_DEPTH = 4.5 -- studs into the cover
local DUSK_FILL = 0.4 -- how much of the animal shows through its shadow while nobody knows the species
local STEP_FADE = 1.1
local HEART_RATE = 8

local WHITE = rgb(255, 255, 255)
local DARK = rgb(34, 40, 48)
local TREAT_COLOR = rgb(255, 196, 120)
local EMOTE_CURIOUS = Kit.Color.curious
local EMOTE_WARNING = Kit.Color.warning
local EMOTE_SHY = Kit.Color.shy
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"

-- The species is a secret until it is caught, so every silhouette of a kind looks the same.
local EYESHINE = Color3.fromRGB(206, 226, 150)
local MYSTERY_CUTE: any = {
	body = "blob",
	primary = DARK,
	secondary = DARK,
	accent = DARK,
	eyes = { count = 2, size = 0.28, style = "round" },
	extras = {},
	scale = 2.4,
	motion = "bounce",
	cute = true,
}
local MYSTERY_HARD: any = {
	body = "shard",
	primary = DARK,
	secondary = DARK,
	accent = DARK,
	eyes = { count = 2, size = 0.2, style = "narrow" },
	extras = {},
	scale = 3.6,
	motion = "hover",
	cute = false,
}

local localPlayer = Players.LocalPlayer :: Player

local AlienPresenter = {}

local started = false
local renderConnection: RBXScriptConnection? = nil

-- Rig ----------------------------------------------------------------------

type Eye = { white: Part, pupil: Part, glint: Part, side: number }
type Rig = {
	ground: Part,
	rustle: ParticleEmitter,
	poof: ParticleEmitter,
	sparkle: ParticleEmitter,
	beamStart: Part,
	beamStop: Part,
	beam: Beam, -- the bright core
	band: Beam, -- the wide streaks around it
	hearts: ParticleEmitter,
	packPoint: Part,
	packSparkle: ParticleEmitter,
	treat: Part,
	eyes: { Eye },
	emotePart: Part,
	emote: BillboardGui,
	emoteText: TextLabel,
	highlight: Highlight,
	glow: PointLight,
	flights: { Flight },
	steps: { Part },
}

local function newEmote(parent: Part): (BillboardGui, TextLabel)
	local gui = Instance.new("BillboardGui")
	gui.Name = "Emote"
	gui.Size = UDim2.fromScale(1.8, 1.8) -- studs
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.MaxDistance = 120
	gui.Enabled = false
	gui.Adornee = parent
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundColor3 = WorldText.SHADE
	label.BackgroundTransparency = 0.3
	label.TextColor3 = EMOTE_CURIOUS
	label.FontFace = WorldText.TEXT
	label.TextScaled = true -- world-space sign, not a ScreenGui
	label.Text = ""
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = label
	label.Parent = gui
	gui.Parent = parent
	return gui, label
end

local function createRig(): Rig
	local root = Fx.folder()

	local ground = Fx.carrier("CatchGround")
	local rustle = Fx.emitter("Rustle", ground, {
		texture = nil,
		size = 0.5,
		lifetime = 0.7,
		speed = 7,
		gravity = 14,
		glow = 0.4,
		fade = 0,
	})
	local poof = Fx.emitter("Poof", ground, {
		texture = SMOKE,
		size = 2.2,
		lifetime = 0.7,
		speed = 6,
		gravity = -2,
		glow = 0.3,
		fade = 0.35,
	})
	local sparkle = Fx.emitter("Sparkle", ground, {
		texture = nil,
		size = 0.8,
		lifetime = 0.8,
		speed = 14,
		gravity = 10,
		glow = 1,
		fade = 0,
	})

	local beamStart, startAttachment = Fx.carrier("BeamStart")
	local beamStop, stopAttachment = Fx.carrier("BeamStop")
	local beam, band = Fx.stream(startAttachment, stopAttachment)
	beam.Parent = beamStart
	local hearts = Fx.emitter("Trust", beamStop, {
		texture = nil,
		size = 0.6,
		lifetime = 0.7,
		speed = 4,
		gravity = -5,
		glow = 1,
		fade = 0.1,
	})

	local packPoint = Fx.carrier("PackPoint")
	local packSparkle = Fx.emitter("PackSparkle", packPoint, {
		texture = nil,
		size = 0.5,
		lifetime = 0.5,
		speed = 6,
		gravity = 4,
		glow = 1,
		fade = 0,
	})

	local eyes: { Eye } = {}
	for _, side in { -1, 1 } do
		table.insert(eyes, {
			white = Fx.egg("EyeWhite", Vector3.one, EYESHINE, Enum.Material.Neon), -- eyes of an animal in the lamp light
			pupil = Fx.egg("EyePupil", Vector3.one, DARK, Enum.Material.SmoothPlastic),
			glint = Fx.egg("EyeGlint", Vector3.one, WHITE, Enum.Material.Neon),
			side = side,
		})
	end

	local emotePart = Fx.carrier("EmotePoint")
	local emote, emoteText = newEmote(emotePart)

	local highlight = Instance.new("Highlight")
	highlight.Name = "AlienGlow"
	highlight.DepthMode = Enum.HighlightDepthMode.Occluded
	local glow = Instance.new("PointLight")
	glow.Range = 12
	glow.Brightness = 1.5
	glow.Shadows = false
	glow.Enabled = false
	glow.Parent = beamStop

	local flights: { Flight } = {}
	for index = 1, 2 do
		flights[index] = {
			part = Fx.ball("Capsule", 1.1, WHITE, Enum.Material.Neon),
			active = false,
			from = Vector3.zero,
			time = 0,
			duration = FLIGHT_TIME,
			lift = 3,
		}
	end
	local steps: { Part } = {}
	for index = 1, 6 do
		steps[index] = Fx.egg("Footprint", Vector3.new(0.45, 0.08, 0.7), DARK, Enum.Material.SmoothPlastic)
	end

	return {
		ground = ground,
		rustle = rustle,
		poof = poof,
		sparkle = sparkle,
		beamStart = beamStart,
		beamStop = beamStop,
		beam = beam,
		band = band,
		hearts = hearts,
		packPoint = packPoint,
		packSparkle = packSparkle,
		treat = Fx.ball("Treat", 0.8, TREAT_COLOR, Enum.Material.Neon),
		eyes = eyes,
		emotePart = emotePart,
		emote = emote,
		emoteText = emoteText,
		highlight = highlight,
		glow = glow,
		flights = flights,
		steps = steps,
	}
end

local cachedRig: Rig? = nil
local function getRig(): Rig
	local existing = cachedRig
	if existing then
		return existing
	end
	local created = createRig()
	cachedRig = created
	return created
end

-- Current visual state (one catch at a time) --------------------------------

local mode: Mode = "none"
local modeTime = 0
local clock = 0
local calm = false -- reduced motion
local home = CFrame.identity -- feet of the alien, facing the player
local built: AlienModels.Built? = nil
local builtIsMystery = false
local builtIsAnimal = false -- a black shape of a real species: it has its own head and moves by itself
local hideout: number? = nil -- rise of the ground per stud behind `home`; nil = nothing to walk into, it comes up from below
local mystery: { [string]: AlienModels.Built } = {}
local appliedScale = 1
local appliedEye = -1
local motionId = "bounce"

local rise = Spring.new(0, 16, 0.55) -- 0 hidden in the ground, 1 standing
local size = Spring.new(1, 18, 0.6)
local lean = Spring.new(0, 14, 0.7) -- negative = towards the player
local turn = Spring.new(0, 14, 0.8)
local eyeOpen = Spring.new(1, 26, 0.6) -- 1 normal, 1.5 wide, 0.1 closed
local power = Spring.new(0, 30, 0.7) -- beam width
local liveliness = 0 -- strength of the idle motion
local shiver = 0
local progress = 0
local beamWanted = false
local beamWidth = 1

local treatFrom = Vector3.zero
local treatLanded = false
local treatHeight = 0.4 -- middle of the treat above the soil
local bait: Model? = nil -- the modelled treat; the ball `rig.treat` still leads the way, unseen
local baitTurn = CFrame.identity
local baits: { [string]: Model } = {}
local shuttered = false -- the lamp has let go by itself: no light until the alien looks again
local luring = false
local lureSide = 1
local throwTime = Economy.catch.throwTime

local stepsActive = false
local stepsTime = 0
local stepsShown = 0
local quickMode = false

local character: Model? = nil
local handSource: Instance? = nil

local function setMode(newMode: Mode)
	mode = newMode
	modeTime = 0
	if newMode == "none" then
		GroundCoverController.close()
	end
end

local function amount(count: number): number
	return if calm then math.ceil(count / 2) else count
end

-- Body points --------------------------------------------------------------

local function rootPart(): BasePart?
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- Looks for the beamer tip once per catch. An attachment called "BeamerTip" wins.
local function findHand()
	character = localPlayer.Character
	handSource = nil
	local model = character
	if model == nil then
		return
	end
	local tip = model:FindFirstChild("BeamerTip", true)
	if tip and tip:IsA("Attachment") then
		handSource = tip
		return
	end
	local hand = model:FindFirstChild("RightHand") or model:FindFirstChild("Right Arm")
	if hand and hand:IsA("BasePart") then
		handSource = hand
	end
end

local function handPosition(): Vector3
	local source = handSource
	if source and source:IsDescendantOf(workspace) then
		if source:IsA("Attachment") then
			return source.WorldPosition
		elseif source:IsA("BasePart") then
			return source.Position
		end
	end
	local root = rootPart()
	if root then
		return (root.CFrame * CFrame.new(1.2, 0, -1)).Position
	end
	return home.Position + Vector3.new(0, 3, 0)
end

local function backpackPosition(): Vector3
	local root = rootPart()
	if root then
		return (root.CFrame * CFrame.new(0, 0.6, 0.8)).Position
	end
	return home.Position + Vector3.new(0, 3, 0)
end

local function facePlayerFrom(position: Vector3): CFrame
	local root = rootPart()
	if root then
		local flat = Vector3.new(root.Position.X, position.Y, root.Position.Z)
		if (flat - position).Magnitude > 0.5 then
			return CFrame.lookAt(position, flat)
		end
	end
	return CFrame.new(position)
end

-- A standing player turns to the spot, so that throw and beam leave from the front.
local function turnPlayer(target: Vector3)
	local root = rootPart()
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if root == nil or humanoid == nil or humanoid.MoveDirection.Magnitude > 0.1 or humanoid.Sit then
		return
	end
	local flat = Vector3.new(target.X, root.Position.Y, target.Z)
	if (flat - root.Position).Magnitude > 2 then
		root.CFrame = CFrame.lookAt(root.Position, flat)
	end
end

-- Emotes, eyes, beam ---------------------------------------------------------

local function showEmote(rig: Rig, text: string, color: Color3)
	rig.emoteText.Text = text
	rig.emoteText.TextColor3 = color
	rig.emote.Enabled = true
end

local function hideEyes(rig: Rig)
	for _, eye in rig.eyes do
		eye.white.Parent = nil
		eye.pupil.Parent = nil
		eye.glint.Parent = nil
	end
	appliedEye = -1
end

-- How far it is still back in the cover. A player sees it walk out of the grass instead of growing out of the ground.
local function retreat(): CFrame
	if hideout == nil then
		return CFrame.identity
	end
	local back = math.clamp(1 - rise.value, -0.1, 1) * HIDE_DEPTH
	return CFrame.new(0, back * hideout, back) -- +Z = away from the player
end

-- Looks at the ground behind the spot. A wall or a hole there means: no way to walk.
local function findHideout(): number?
	if State.isInSpace() then
		return nil
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace.Terrain }
	local behind = (home * CFrame.new(0, 4, HIDE_DEPTH)).Position
	local hit = workspace:Raycast(behind, Vector3.new(0, -8, 0), params)
	if hit == nil then
		return nil
	end
	local slope = (hit.Position.Y - home.Position.Y) / HIDE_DEPTH
	return if math.abs(slope) < 0.7 then slope else nil
end

local function chestPosition(): Vector3
	local height = if built then built.size.Y else 2
	return (home * retreat()).Position + Vector3.new(0, height * 0.5 * math.clamp(rise.value, 0.3, 1) * size.value, 0)
end

local function placeBeam(rig: Rig)
	rig.beamStart.CFrame = CFrame.new(handPosition())
	rig.beamStop.CFrame = CFrame.new(chestPosition())
	local wave = if calm then 1 else 1 + math.sin(clock * (8 + progress * 10)) * 0.12
	local width = beamWidth * math.max(0, power.value) * wave
	rig.beam.Width0 = 0.1 * width
	rig.beam.Width1 = (0.24 + progress * 0.2) * width
	rig.beam.Brightness = 1.6 + progress * 1.6
	rig.band.Width0 = 0.3 * width
	rig.band.Width1 = (1.5 + progress * 1.2) * width
	rig.band.Brightness = 1.2 + progress * 1.4
	rig.band.TextureSpeed = if calm then 0.6 else 1.8 + progress * 2.2 -- faster the more it trusts
end

local function refreshHearts(rig: Rig, mood: string)
	rig.hearts.Rate = if beamWanted and mood ~= "shy" and mood ~= "peek" then amount(HEART_RATE) else 0
end

local currentMood = ""

local function setBeam(on: boolean)
	if beamWanted == on then
		return
	end
	beamWanted = on
	local rig = getRig()
	if on then
		-- Visible in this very frame at half width, the spring does the rest.
		power.value = math.max(power.value, 0.5)
		power.target = 1
		placeBeam(rig)
		rig.beam.Enabled, rig.band.Enabled = true, true
		AudioController.play("catch.beamOn")
		AudioController.startLoop("catch.beam")
	else
		power.value = math.min(power.value, 0.4)
		power.target = 0
		placeBeam(rig)
		AudioController.stopLoop("catch.beam")
		if mode == "stand" then
			AudioController.play("catch.beamOff")
		end
	end
	refreshHearts(rig, currentMood)
end

local function dropBeam(rig: Rig)
	beamWanted = false
	Spring.snap(power, 0)
	rig.beam.Enabled, rig.band.Enabled = false, false
	rig.hearts.Rate = 0
	AudioController.stopLoop("catch.beam")
end

-- Alien model ---------------------------------------------------------------

local function removeAlien(rig: Rig)
	local old = built
	if old then
		rig.highlight.Parent = nil
		rig.highlight.Adornee = nil
		if builtIsMystery then
			old.model.Parent = nil -- kept for the next catch
		else
			old.model:Destroy()
		end
	end
	built = nil
	rig.glow.Enabled = false
	rig.emote.Enabled = false
	hideEyes(rig)
end

local function useModel(rig: Rig, new: AlienModels.Built, isMystery: boolean, color: Color3)
	removeAlien(rig)
	built = new
	builtIsMystery = isMystery
	builtIsAnimal = isMystery and new.model:GetAttribute("Beast") ~= nil
	appliedScale = -1 -- forces ScaleTo in the next pose
	rig.highlight.OutlineColor = color
	rig.highlight.OutlineTransparency = 0.5
	-- On the black of space a dark shape is invisible, there it is a pale one.
	rig.highlight.FillColor = if State.isInSpace() then color:Lerp(WHITE, 0.35) else DARK
	rig.highlight.FillTransparency = if not isMystery then 1 elseif State.isInSpace() then 0.45 elseif builtIsAnimal then DUSK_FILL else 0.2
	if builtIsAnimal then
		rig.highlight.OutlineTransparency = 0.55 -- a soft rim; the leaves in front of it cut it into pieces
	end
	rig.highlight.Adornee = new.model
	rig.glow.Color = color
	rig.glow.Enabled = true
	new.model:SetAttribute("Mood", currentMood)
end

local function getMystery(hard: boolean, shape: string?): AlienModels.Built
	local species = if shape then Aliens.byId[shape] else nil
	local key = if species and species.look.beast then species.id elseif hard then "hard" else "cute"
	local existing = mystery[key]
	if existing then
		return existing
	end
	if species and species.look.beast then
		local animal = AlienModels.build(species.look, { dusk = true })
		if animal.model:GetAttribute("Beast") then
			mystery[key] = animal
			return animal
		end
		animal.model:Destroy()
	end
	local created = AlienModels.build(if hard then MYSTERY_HARD else MYSTERY_CUTE, { silhouette = true })
	-- The presenter draws its own eyes, because only they can change with the mood.
	for _, descendant in created.model:GetDescendants() do
		if descendant:IsA("BasePart") then
			local name = string.lower(descendant.Name)
			if string.find(name, "eye") or string.find(name, "pupil") or string.find(name, "glint") then
				descendant.Transparency = 1
			end
		end
	end
	mystery[key] = created
	return created
end

local function poseEyes(rig: Rig, feet: CFrame, model: AlienModels.Built, scale: number)
	local open = math.clamp(eyeOpen.value, 0.08, 1.8) -- never 0, a part cannot vanish
	local diameter = model.size.Y * 0.11 * scale
	if math.abs(open - appliedEye) > 0.02 then
		appliedEye = open
		-- Wide eyes grow in both directions, closed ones only get flat.
		local width = diameter * math.max(1, 1 + (open - 1) * 0.6)
		local height = diameter * open
		local pupil = if open > 1.15 then 0.5 else 0.3 -- a slit that opens when it is startled
		for _, eye in rig.eyes do
			eye.white.Size = Vector3.new(width, height, diameter * 0.5)
			eye.pupil.Size = Vector3.new(width * pupil, height * 0.85, diameter * 0.3)
			eye.glint.Size = Vector3.one * 0.05
		end
	end
	local front = -model.size.Z * 0.46 * scale
	for _, eye in rig.eyes do
		local center = feet * CFrame.new(eye.side * diameter * 1.25, model.size.Y * 0.62 * scale, front)
		eye.white.CFrame = center
		eye.pupil.CFrame = center * CFrame.new(0, 0, -diameter * 0.16)
		eye.glint.CFrame = center * CFrame.new(diameter * 0.12, diameter * 0.16 * math.min(open, 1), -diameter * 0.28)
	end
end

local function poseAlien(rig: Rig, extraHeight: number)
	local model = built
	if model == nil then
		return
	end
	local scale = math.clamp(size.value, 0.1, 1.6) * (if State.isInSpace() then Flight.catching.grow else 1)
	if math.abs(scale - appliedScale) > 0.01 then
		appliedScale = scale
		appliedEye = -1 -- eyes scale with the body
		model.model:ScaleTo(model.scale * scale)
	end
	local hidden = if hideout then 0 else (1 - rise.value) * (model.size.Y * scale + 0.4)
	local place = home * retreat()
	local shake = if shiver > 0 and not calm then math.sin(clock * 55) * 0.06 * shiver else 0
	local feet = place
		* CFrame.new(shake, extraHeight - hidden, 0)
		* CFrame.Angles(0, turn.value, 0)
		* CFrame.Angles(lean.value, 0, 0)
	if not calm then
		feet *= Motion.offset(motionId, clock, liveliness)
	end
	model.model:PivotTo(feet * CFrame.new(0, model.lift * scale, 0))
	if model.model.Parent == nil then
		model.model.Parent = Fx.folder()
		rig.highlight.Parent = Fx.folder()
		if builtIsMystery and not builtIsAnimal then
			for _, eye in rig.eyes do
				eye.white.Parent = Fx.folder()
				eye.pupil.Parent = Fx.folder()
				eye.glint.Parent = Fx.folder()
			end
		end
	end
	if builtIsMystery and not builtIsAnimal then
		poseEyes(rig, feet, model, scale)
	end
	rig.emotePart.CFrame = place * CFrame.new(0, extraHeight - hidden + model.size.Y * scale + 1.4, 0)
end

-- Mood targets. Curious leans in and bounces, warning freezes with wide eyes, shy turns away and hides.
local function applyMood(mood: string)
	currentMood = mood
	if built then
		built.model:SetAttribute("Mood", mood) -- for Util/BeastMotion
	end
	local rig = getRig()
	if mood == "curious" then
		rise.target = 1
		size.target = 1
		lean.target = if beamWanted then -0.24 else -0.08
		turn.target = 0
		eyeOpen.target = 1
		liveliness = if beamWanted then 1.1 else 0.5
		shiver = 0
		showEmote(rig, if beamWanted then "…" else "?", EMOTE_CURIOUS)
	elseif mood == "warning" then
		rise.target = 0.92
		size.target = 0.88
		lean.target = 0.14
		turn.target = 0
		eyeOpen.target = 1.55
		liveliness = 0
		shiver = 0.6
		showEmote(rig, "!", EMOTE_WARNING)
	elseif mood == "shy" then
		rise.target = 0.6
		size.target = 0.82
		lean.target = -0.1
		turn.target = 2.5
		eyeOpen.target = 0.1
		liveliness = 0
		shiver = if beamWanted then 1 else 0
		showEmote(rig, "...", EMOTE_SHY)
	elseif mood == "peek" then
		-- Turns round as if it meant it. The symbol and the low pose tell the truth.
		rise.target = 0.7
		size.target = 0.9
		lean.target = -0.08
		turn.target = 0
		eyeOpen.target = 0.8
		liveliness = 0.2
		shiver = 0
		showEmote(rig, "...", EMOTE_SHY)
	end
	refreshHearts(rig, mood)
end

-- Capsules and footprints -----------------------------------------------------

local function launchCapsule(rig: Rig, from: Vector3, color: Color3)
	local chosen = rig.flights[1]
	for _, flight in rig.flights do
		if not flight.active then
			chosen = flight
			break
		end
	end
	chosen.active = true
	chosen.from = from
	chosen.time = 0
	chosen.duration = if calm then 0.2 else FLIGHT_TIME
	chosen.part.Color = color
	chosen.part.Position = from
	chosen.part.Parent = Fx.folder()
	AudioController.play("catch.capsule")
end

local function updateFlights(rig: Rig, deltaTime: number): boolean
	local any = false
	for _, flight in rig.flights do
		if flight.active then
			flight.time += deltaTime
			local t = math.clamp(flight.time / flight.duration, 0, 1)
			local target = backpackPosition()
			if t >= 1 then
				flight.active = false
				flight.part.Parent = nil
				rig.packPoint.Position = target
				rig.packSparkle:Emit(amount(6))
				AudioController.play("catch.backpack")
			else
				any = true
				-- Slow start, fast end: the backpack seems to pull it in.
				local eased = t * t * (1.6 - 0.6 * t)
				flight.part.Position = Fx.arc(flight.from, target, if calm then 0 else flight.lift, eased)
			end
		end
	end
	return any
end

local function hideSteps(rig: Rig)
	stepsActive = false
	for _, part in rig.steps do
		part.Parent = nil
	end
end

local function startSteps(rig: Rig)
	hideSteps(rig)
	stepsActive = true
	stepsTime = 0
	stepsShown = 0
end

local function updateSteps(rig: Rig, deltaTime: number)
	if not stepsActive then
		return
	end
	stepsTime += deltaTime
	local count = #rig.steps
	while stepsShown < count and stepsTime >= stepsShown * STEP_EVERY do
		stepsShown += 1
		local part = rig.steps[stepsShown]
		local side = if stepsShown % 2 == 0 then 0.35 else -0.35
		part.CFrame = home * CFrame.new(side, 0.06, 1.2 + stepsShown * 1.1) -- +Z = away from the player
		part.Transparency = 0.2
		part.Parent = Fx.folder()
	end
	for index = 1, stepsShown do
		local age = stepsTime - (index - 1) * STEP_EVERY
		rig.steps[index].Transparency = math.clamp(0.2 + age / STEP_FADE, 0.2, 1)
	end
	if stepsTime >= (count - 1) * STEP_EVERY + STEP_FADE then
		hideSteps(rig)
	end
end

-- Frame ----------------------------------------------------------------------

-- A bought treat has a model of its own (StarPals.Assets.Held); without one the glowing ball is the bait.
local function dressTreat(rig: Rig, id: string?)
	local held = if id then Held[id] else nil
	local made = if id then baits[id] else nil
	if id and held and held.ground and made == nil then
		local assets = ReplicatedStorage.StarPals:FindFirstChild("Assets")
		local folder = assets and assets:FindFirstChild("Held")
		local template = folder and folder:FindFirstChild(id)
		if template and template:IsA("Model") then
			made = template:Clone()
			baits[id] = made :: Model
		end
	end
	local lies = if held and made then held.ground else nil
	bait = made
	treatHeight = if lies then lies.height else 0.4
	baitTurn = if lies then CFrame.Angles(math.rad(lies.turn.X), math.rad(lies.turn.Y), math.rad(lies.turn.Z)) else CFrame.identity
	rig.treat.Transparency = if made then 1 else 0
end

-- `grown` 0 in the hand, 1 thrown; `spin` full turns still to go before it lands on its foot.
local function placeTreat(rig: Rig, grown: number, spin: number)
	local model = bait
	if model then
		model:ScaleTo(0.5 + 0.5 * grown)
		model:PivotTo(home.Rotation * baitTurn * CFrame.Angles(-spin * math.pi * 2, 0, 0) + rig.treat.Position)
		model.Parent = rig.treat.Parent
	end
end

local function dropTreat(rig: Rig)
	rig.treat.Parent = nil
	if bait then
		bait.Parent = nil
	end
end

local function updateTreat(rig: Rig)
	local rest = home.Position + Vector3.new(0, treatHeight, 0)
	if modeTime < throwTime then
		local hand = handPosition()
		if modeTime < ANTICIPATION then
			local pull = modeTime / ANTICIPATION
			local away = hand - rest
			local back = if away.Magnitude > 0.1 then away.Unit * 0.7 * pull else Vector3.zero
			rig.treat.Position = hand + back + Vector3.new(0, 0.4 * pull, 0)
			rig.treat.Size = Vector3.one * (0.4 + 0.4 * pull)
			treatFrom = rig.treat.Position
			placeTreat(rig, pull, 1)
		else
			local t = (modeTime - ANTICIPATION) / (throwTime - ANTICIPATION)
			rig.treat.Position = Fx.arc(treatFrom, rest, if calm then 1.5 else THROW_LIFT, t)
			placeTreat(rig, 1, if calm then 0 else 1 - t)
		end
		return
	end
	if not treatLanded then
		treatLanded = true
		rig.rustle:Emit(amount(5))
		GroundCoverController.open(home.Position, BAIT_OPENING) -- one should see the bait lie there
		AudioController.play("catch.land")
	end
	local since = modeTime - throwTime
	local bounce = if calm then 0 else math.abs(math.sin(since * 12)) * 0.7 * math.exp(-since * 5)
	local wiggle = if calm then 0 else math.sin(clock * 6) * 0.05
	rig.treat.Position = rest + Vector3.new(wiggle, bounce, 0)
	placeTreat(rig, 1, 0)
end

-- Where it is right now on its way to the bait: behind it in the cover, a little to the left and right.
local function wayPoint(share: number): Vector3
	if State.isInSpace() then
		return home.Position
	end
	local place = home * CFrame.new(lureSide * WAY_WIDTH * math.min(1, share * 2), 0, share * WAY_LENGTH) -- +Z = away from the player
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace.Terrain }
	local hit = workspace:Raycast(place.Position + Vector3.new(0, 6, 0), Vector3.new(0, -14, 0), params)
	return if hit then hit.Position else place.Position
end

local function onLured(event: CatchController.LureEvent, left: number, total: number)
	if not luring then
		return
	end
	local rig = getRig()
	if event == "quiet" then
		rig.emote.Enabled = false
		return
	elseif event == "miss" then
		showEmote(rig, "...", EMOTE_SHY)
		AudioController.play("catch.beamOff")
		return
	end
	lureSide = -lureSide
	local share = left / math.max(1, total)
	local place = wayPoint(share)
	rig.ground.CFrame = CFrame.new(place + Vector3.new(0, 0.5, 0))
	rig.emotePart.Position = place + Vector3.new(0, 2.6, 0)
	GroundCoverController.rustle(place, 4, 0.7)
	if event == "hit" then
		rig.emote.Enabled = false
		rig.rustle:Emit(amount(10))
		AudioController.haptic("tick")
	else
		rig.rustle:Emit(amount(5))
		showEmote(rig, "!", EMOTE_CURIOUS)
	end
	AudioController.play(if left <= 1 then "catch.notice" else "catch.rustle", { volume = 1 - share * 0.5 })
end

local revealColor = WHITE
local suspense = 0 -- of the running reveal
local sparkAt = 0
local shownSuspense = 0 -- kept for the reveal after the tremble
local showId = 0 -- counts throws, so a waiting reveal knows it is out of date

local function updateMode(rig: Rig)
	if mode == "treat" then
		updateTreat(rig)
	elseif mode == "stand" then
		poseAlien(rig, 0)
	elseif mode == "celebrate" then
		-- Still a silhouette: the server has not told the species yet.
		if suspense > 0 then
			-- Trembles faster and faster, with sparks in the colour of what is coming.
			local heat = math.clamp(modeTime / suspense, 0, 1)
			poseAlien(rig, if calm then 0 else math.sin(modeTime * (30 + heat * 30)) * 0.05 * (1 + heat * 2))
			size.target = 1 - heat * 0.14
			if modeTime >= sparkAt then
				sparkAt = modeTime + 0.16 - heat * 0.1
				rig.sparkle:Emit(amount(2 + math.floor(heat * 4)))
			end
		else
			poseAlien(rig, if calm then 0 else math.abs(math.sin(modeTime * 9)) * 0.7)
		end
	elseif mode == "reveal" then
		local time = if quickMode then REVEAL_TIME_QUICK else REVEAL_TIME + shownSuspense * REVEAL_STAY
		poseAlien(rig, if calm then 0 else math.abs(math.sin(modeTime * 11)) * 1.1)
		if modeTime >= time then
			setMode("capture")
			-- Swell a little before shrinking (anticipation).
			size.value = 1.12
			size.target = 0.12
		end
	elseif mode == "capture" then
		poseAlien(rig, modeTime * 3)
		if modeTime >= SHRINK_TIME then
			local from = chestPosition()
			removeAlien(rig)
			launchCapsule(rig, from, revealColor)
			setMode("none")
		end
	elseif mode == "leave" then
		poseAlien(rig, 0)
		if modeTime >= LEAVE_TIME then
			removeAlien(rig)
			setMode("none")
		end
	end
end

local function onRender(deltaTime: number)
	local rig = getRig()
	clock += deltaTime
	modeTime += deltaTime
	Spring.step(rise, deltaTime, calm)
	Spring.step(size, deltaTime, calm)
	Spring.step(lean, deltaTime, calm)
	Spring.step(turn, deltaTime, calm)
	Spring.step(eyeOpen, deltaTime, calm)
	Spring.step(power, deltaTime, calm)

	updateMode(rig)
	local flying = updateFlights(rig, deltaTime)
	updateSteps(rig, deltaTime)
	if rig.beam.Enabled then
		if not beamWanted and power.value < 0.05 then
			rig.beam.Enabled, rig.band.Enabled = false, false
		else
			placeBeam(rig)
		end
	elseif built then
		rig.beamStop.CFrame = CFrame.new(chestPosition()) -- carries the glow
	end

	if mode == "none" and not flying and not stepsActive and not rig.beam.Enabled then
		if renderConnection then
			renderConnection:Disconnect()
			renderConnection = nil
		end
	end
end

local function wake()
	calm = Motion.isReduced()
	if renderConnection == nil then
		renderConnection = RunService.PreRender:Connect(onRender)
	end
end

-- Phases ---------------------------------------------------------------------

-- Removes the alien and the treat at once. Capsules already in the air finish their flight.
local function clear()
	local rig = getRig()
	dropTreat(rig)
	rig.emote.Enabled = false
	dropBeam(rig)
	removeAlien(rig)
	luring = false
	suspense = 0
	showId += 1
	setMode("none")
end

local function onThrowing(info: CatchController.PhaseInfo)
	local rig = getRig()
	if built and (mode == "reveal" or mode == "capture") then
		launchCapsule(rig, chestPosition(), revealColor) -- the player was faster than the show
	end
	clear()
	hideSteps(rig)
	findHand()
	calm = Motion.isReduced()
	local anchor = info.spotId and SpotController.getAnchor(info.spotId)
	if anchor == nil then
		return -- spot streamed out: play without visuals
	end
	home = facePlayerFrom(anchor.Position)
	rig.ground.CFrame = CFrame.new(anchor.Position + Vector3.new(0, 0.5, 0))
	turnPlayer(anchor.Position)
	if not calm then
		CatchCamera.turnTo(anchor.Position)
	end

	local profile = State.getProfile()
	local treat = if profile and profile.activeTreat then Treats.byId[profile.activeTreat] else nil
	rig.treat.Color = if treat then treat.color else TREAT_COLOR
	rig.rustle.Color = ColorSequence.new(rig.treat.Color, WHITE)
	rig.treat.Position = handPosition()
	rig.treat.Size = Vector3.one * 0.4
	rig.treat.Parent = Fx.folder()
	dressTreat(rig, if treat then treat.id else nil)
	treatFrom = rig.treat.Position
	treatLanded = false
	shuttered = false

	local level = State.getGear().beamer
	local tier = Stats.tier("beamer", level)
	local beamColor = if tier then tier.color else WHITE
	rig.beam.Color = ColorSequence.new(WHITE, beamColor:Lerp(WHITE, 0.4))
	rig.band.Color = ColorSequence.new(beamColor:Lerp(WHITE, 0.3), beamColor)
	rig.hearts.Color = ColorSequence.new(beamColor)
	beamWidth = 1 + level * 0.14

	setMode("treat")
	wake()
	AudioController.play("catch.throw")
end

local function onLuring(info: CatchController.PhaseInfo)
	if mode ~= "treat" then
		return
	end
	-- In a large ground the server may have moved the place a little; the treat rests where `home` is.
	local anchor = if info.spotId and SpotController.isGround(info.spotId) then SpotController.getAnchor(info.spotId) else nil
	if anchor and (anchor.Position - home.Position).Magnitude > 1 then
		home = facePlayerFrom(anchor.Position)
		getRig().ground.CFrame = CFrame.new(anchor.Position + Vector3.new(0, 0.5, 0))
	end
	luring = true
end

local function onGreeting(info: CatchController.PhaseInfo)
	if mode ~= "treat" then
		return
	end
	local rig = getRig()
	luring = false
	dropTreat(rig) -- eaten
	quickMode = info.quick
	currentMood = ""
	progress = Economy.catch.startProgress / Economy.catch.target
	home = facePlayerFrom(home.Position)
	rig.ground.CFrame = CFrame.new(home.Position + Vector3.new(0, 0.5, 0)) -- the rustling has led it here

	local rarity = info.rarity and Rarities.byId[info.rarity]
	local color = if rarity then rarity.color else WHITE
	revealColor = color
	local hard = info.rarity == "mythic"
	motionId = if hard then "hover" else "bounce"
	local shape = getMystery(hard, info.shape)
	hideout = if shape.model:GetAttribute("Beast") then findHideout() else nil
	if shape.model:GetAttribute("Beast") then
		local species = Aliens.byId[info.shape :: string]
		motionId = species.look.motion
	end
	useModel(rig, shape, true, color)
	rig.sparkle.Color = ColorSequence.new(color, WHITE)

	GroundCoverController.open(home.Position) -- tall grass lies down, so that one sees what comes out
	Spring.snap(rise, 0)
	Spring.snap(size, 0.6)
	Spring.snap(lean, 0)
	Spring.snap(turn, 0)
	Spring.snap(eyeOpen, 1)
	rise.target = if hideout then 0.5 else 0.8 -- peeks out, comes out once the beam starts
	size.target = 1
	liveliness = 0.4
	shiver = 0
	setMode("stand")
	poseAlien(rig, 0)
	showEmote(rig, if info.call then "!" else "?", if info.call then EMOTE_WARNING else EMOTE_CURIOUS)
	rig.rustle:Emit(amount(8))
	wake()
	AudioController.play("catch.pop")
	if rarity and rarity.order >= 3 then
		-- The colour of the glow is the first hint, the sound says the same.
		AudioController.play(AudioController.rarityCue(rarity.id), { volume = 0.6 })
	end
end

local function onResult(info: CatchController.PhaseInfo)
	if mode ~= "stand" then
		return
	end
	local rig = getRig()
	currentMood = ""
	rise.target = 1
	size.target = 1.08
	lean.target = 0
	turn.target = 0
	eyeOpen.target = 1.15
	liveliness = 0
	shiver = 0
	showEmote(rig, "!", EMOTE_CURIOUS)
	setMode("celebrate")
	rig.sparkle:Emit(amount(14))
	AudioController.play(if info.quick then "catch.quick" else "catch.success")
	AudioController.haptic("success")
end

local function onFled(info: CatchController.PhaseInfo)
	local rig = getRig()
	dropTreat(rig)
	luring = false
	dropBeam(rig)
	rig.emote.Enabled = false
	if built == nil then
		setMode("none")
		return
	end
	local quietly = info.reason ~= "fled"
	rise.target = 0
	liveliness = 0
	setMode("leave")
	if not quietly then
		turn.target = math.pi
		size.target = 0.3
		rig.poof:Emit(amount(12))
		startSteps(rig)
		AudioController.play("catch.flee")
	end
	wake()
end

local function onIdle(info: CatchController.PhaseInfo)
	if info.reason == "done" then
		return -- reveal, capture and escape finish by themselves
	end
	if info.reason == "respawn" or info.reason == "travel" or built == nil then
		clear()
		return
	end
	onFled(info)
end

local function onPhase(phase: CatchController.Phase, info: CatchController.PhaseInfo)
	if phase == "Throwing" then
		onThrowing(info)
	elseif phase == "Luring" then
		onLuring(info)
	elseif phase == "Greeting" then
		onGreeting(info)
	elseif phase == "Beaming" then
		if mode == "stand" then
			applyMood("curious")
		end
	elseif phase == "Result" then
		onResult(info)
	elseif phase == "Fled" then
		onFled(info)
	elseif phase == "Idle" then
		onIdle(info)
	end
end

local function onMood(mood: string)
	if mode ~= "stand" then
		return
	end
	local before = currentMood
	if shuttered and mood == "curious" then
		shuttered = false
		setBeam(CatchController.isHolding())
	end
	applyMood(mood)
	if mood == "warning" then
		AudioController.play("catch.warning")
		AudioController.haptic("warning")
	elseif mood == "shy" then
		AudioController.play("catch.shy")
	elseif mood == "curious" and (before == "shy" or before == "peek") then
		AudioController.play("catch.curious")
	end
end

local function onHolding(holding: boolean)
	if holding and mode ~= "stand" then
		return
	end
	setBeam(holding and not shuttered)
	if mode == "stand" and currentMood ~= "" then
		applyMood(currentMood) -- the alien answers to the beam in the same moment
	end
end

local function onBeamed(event: CatchController.BeamEvent)
	if mode ~= "stand" then
		return
	end
	local rig = getRig()
	if event == "scare" then
		-- Jumps back into the cover with wide eyes.
		rise.value = math.min(rise.value, 0.25)
		size.value = 0.75
		eyeOpen.value = 1.8
		rig.poof:Emit(amount(6))
		showEmote(rig, "!!", EMOTE_WARNING)
		AudioController.play("catch.flee", { volume = 0.5 })
		AudioController.haptic("warning")
	elseif event == "clean" then
		size.value = 1.06
		rig.sparkle:Emit(amount(5))
		AudioController.haptic("tick")
	else
		shuttered = true
		setBeam(false)
		AudioController.haptic("tick")
	end
end

-- The server told the species: swap the silhouette for the real alien.
local function onCaught(info: CatchController.CatchInfo)
	if mode ~= "celebrate" then
		return
	end
	local alien = Aliens.byId[info.caught.a]
	if alien == nil then
		return
	end
	local rig = getRig()
	local site = Sites.byId[alien.site]
	local rarity = Rarities.byId[alien.rarity]
	local real = AlienModels.build(alien.look, {
		size = info.caught.z,
		shiny = info.caught.sh == true,
		weatherVariant = if info.caught.wv and site then site.weather else nil,
	})
	local wanted, id = info.suspense, showId
	if wanted > 0 and mode == "celebrate" then
		suspense = wanted
		sparkAt = 0
		modeTime = 0
		rig.sparkle.Color = ColorSequence.new(rarity.color, WHITE)
		AudioController.haptic("warning")
		task.wait(wanted)
	end
	if id == showId then
		suspense = 0
		shownSuspense = wanted
	end
	if mode ~= "celebrate" or id ~= showId then
		real.model:Destroy() -- building yielded and something newer started
		return
	end
	useModel(rig, real, false, rarity.color)
	motionId = alien.look.motion
	revealColor = rarity.color
	size.value = if wanted > 0 then 0.55 else 0.8 -- pops out of the crouch
	size.target = 1
	rig.emote.Enabled = false
	setMode("reveal")
	poseAlien(rig, 0)
	rig.sparkle:Emit(amount(14 + math.floor(wanted * 30)))
	if not info.quick then
		AudioController.play(AudioController.rarityCue(alien.rarity))
	end
	if info.isNew then
		AudioController.play("catch.new")
	end
end

-- The painted animals and lamps would stay white for a second on the first card they appear on.
local function preloadPaint()
	local assets = ReplicatedStorage.StarPals:FindFirstChild("Assets")
	local wanted: { Instance } = {}
	for _, name in { "Beasts", "Held" } do
		local folder = assets and assets:FindFirstChild(name)
		for _, paint in if folder then folder:GetDescendants() else {} do
			if paint:IsA("SurfaceAppearance") then
				table.insert(wanted, paint)
			end
		end
	end
	if #wanted > 0 then
		ContentProvider:PreloadAsync(wanted)
	end
end

function AlienPresenter.start()
	if started then
		return
	end
	started = true
	getRig() -- built now, so the first throw does not stutter
	task.spawn(getMystery, false)
	task.spawn(preloadPaint)
	CatchController.phaseChanged:Connect(onPhase)
	CatchController.moodChanged:Connect(onMood)
	CatchController.holdingChanged:Connect(onHolding)
	CatchController.lured:Connect(onLured)
	CatchController.beamed:Connect(onBeamed)
	CatchController.result:Connect(onCaught)
	CatchController.progressChanged:Connect(function(value: number)
		progress = value
		if beamWanted then
			AudioController.setLoopSpeed("catch.beam", 0.9 + value * 0.5)
		end
	end)
end

return AlienPresenter
