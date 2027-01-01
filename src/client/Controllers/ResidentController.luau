--!strict
-- The friendly residents, built and moved on this client at the parts tagged "Resident". They do their thing,
-- turn to whoever comes close, say a line in a speech bubble and offer a "Talk" prompt.
-- A dialogue window can take over with setDialogueHandler; without one the bubble itself runs the quest:
-- the first talk accepts it, a later one tells how far it is, and a finished one is handed in.
-- Also shows the quest items (tag "QuestItem") only to players who are looking for them.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Residents = require(Shared.Config.Residents)
local Strings = require(Shared.Config.Strings)
local Treats = require(Shared.Config.Treats)
local ResidentQuests = require(Shared.Logic.ResidentQuests)

local State = require(script.Parent.Parent.State)
local AlienModels = require(script.Parent.Parent.Util.AlienModels)
local BotModel = require(script.Parent.Parent.Util.BotModel)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local Cost = require(script.Parent.Parent.Util.Cost)
local Request = require(script.Parent.Parent.Util.Request)
local Spring = require(script.Parent.Parent.Util.Spring)
local AudioController = require(script.Parent.AudioController)

export type Tracked = {
	id: string, -- resident id
	name: string,
	text: string,
	progress: number,
	goal: number,
	ready: boolean, -- go back and hand it in
}
-- What a dialogue window needs. Buttons call accept(id) or claim(id), closing calls endDialogue().
export type Dialogue = {
	id: string,
	name: string,
	text: string, -- what the resident says now
	hint: string,
	view: ResidentQuests.View,
	short: string,
	progress: number,
	goal: number,
	stardust: number, -- before the rocket multiplier is applied by the server
	treat: string?,
	treatCount: number,
}

local rgb = Color3.fromRGB
local V = Vector3.new

local SHOW_RADIUS, HIDE_RADIUS = 130, 150
local FULL_RADIUS = 60 -- beyond it only every third frame
local LOOK_RADIUS = 16
local BUBBLE_IN, BUBBLE_OUT = 14, 18
local BUBBLE_SECONDS = 6
local BUBBLE_PAUSE = 12 -- seconds before the same resident starts talking again
local HEAD_TURN, BODY_TURN = math.rad(75), math.rad(120)
local SCAN_SECONDS = 0.35
local ITEM_RETRY = 1.5
local DEBUG_DAYS = "SP_DebugDayOffset"

local FONT = Font.new("rbxasset://fonts/families/FredokaOne.json")
local PAPER, INK = rgb(255, 250, 240), rgb(74, 62, 112)
local CREAM, DARK, PINK = rgb(206, 198, 180), rgb(44, 48, 54), rgb(196, 104, 52) -- bone, slate and orange of the outpost
local MARKS: { [string]: { text: string, color: Color3 } } = {
	offer = { text = "!", color = rgb(255, 214, 90) },
	active = { text = "...", color = PAPER },
	ready = { text = "✓", color = rgb(150, 240, 180) },
}

type Group = "body" | "head" | "sway" | "eye" | "prop" | "fixed"
type Piece = { part: BasePart, offset: CFrame, size: Vector3, group: Group, hinge: Vector3 }
type Rig = {
	model: Model,
	pieces: { Piece },
	height: number,
	lift: number,
	isRobot: boolean,
	drops: ParticleEmitter?,
	mark: BillboardGui,
	markText: TextLabel,
	prompt: ProximityPrompt,
	head: Attachment, -- the speech bubble hangs here
}
type Resident = {
	def: Residents.ResidentDef,
	home: BasePart,
	base: CFrame,
	rig: Rig?,
	building: boolean,
	yaw: number,
	spring: Spring.Spring, -- squash; kicked when they notice or answer somebody
	phase: number,
	distance: number,
	line: number,
	quietUntil: number,
	greeted: boolean,
	blinkAt: number,
	closed: boolean,
}
type Item = { instance: PVInstance, quest: string, place: number?, shown: boolean, askedAt: number }

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()

local ResidentController = {}

ResidentController.trackerChanged = Signal.new() :: Signal.Signal<{ Tracked }>
ResidentController.questFinished = Signal.new() :: Signal.Signal<string, number, string?> -- resident, Stardust, treat

local started = false
local clock = 0
local frame = 0
local nextScan, nextGlint = 0, 0
local calm = false
local viewer = Vector3.zero
local body: Vector3? = nil
local residents: { [Instance]: Resident } = {}
local items: { [Instance]: Item } = {}
local byPrompt: { [ProximityPrompt]: Resident } = {}
local dialogueHandler: ((Dialogue) -> ())? = nil
local talking: Resident? = nil -- while a dialogue window is open
local busy = false -- one request at a time
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}
local glintCarrier: Part? = nil
local glint: ParticleEmitter? = nil

local bubbleGui: BillboardGui? = nil
local bubbleName: TextLabel? = nil
local bubbleText: TextLabel? = nil
local bubbleScale: UIScale? = nil
local bubbleOwner: Resident? = nil
local bubbleUntil = 0
local bubbleSpring = Spring.new(0, 18, 0.55)

local function today(): number
	local offset = workspace:GetAttribute(DEBUG_DAYS)
	return ResidentQuests.dayOf(workspace:GetServerTimeNow()) + (if type(offset) == "number" then math.floor(offset) else 0)
end

local function stateOf(def: Residents.ResidentDef): ResidentQuests.ResidentState?
	local profile = State.getProfile()
	local all = if profile then profile.residents else nil
	return if all then all[def.id] else nil
end

local function viewOf(def: Residents.ResidentDef): ResidentQuests.View
	return ResidentQuests.view(def.quest, stateOf(def), today())
end

local function wrapAngle(angle: number): number
	return (angle + math.pi) % (2 * math.pi) - math.pi
end

-- Building ------------------------------------------------------------------------------------

type Add = (name: string, shape: "egg" | "stick" | "neon", size: Vector3, frame: CFrame, color: Color3, group: Group, hinge: Vector3?) -> BasePart

-- Lengths of a stick are on Y. All sizes are studs, the origin is between the feet, front is -Z.
local function adder(model: Model, pieces: { Piece }): Add
	return function(name, shape, size, frame, color, group, hinge)
		local material = if shape == "neon" then Enum.Material.Neon else Enum.Material.SmoothPlastic
		local part: Part
		local offset = frame
		if shape == "stick" then
			part = Fx.ball(name, 1, color, material)
			part.Shape = Enum.PartType.Cylinder
			part.Size = V(size.Y, size.X, size.Z)
			offset = frame * CFrame.Angles(0, 0, math.pi / 2)
		else
			part = Fx.egg(name, size, color, material)
		end
		part.Parent = model
		table.insert(pieces, { part = part, offset = offset, size = part.Size, group = group, hinge = hinge or offset.Position })
		return part
	end
end

-- A chunky little robot, cousin of Pip but with feet and a round hat. k = studs per design unit.
local function addRobot(add: Add, look: Residents.RobotLook, k: number)
	local shell, trim, light = look.shell, look.trim, look.light
	local function put(name: string, shape: "egg" | "stick" | "neon", size: Vector3, at: Vector3, color: Color3, group: Group, hinge: Vector3?, roll: number?)
		add(name, shape, size * k, CFrame.new(at * k) * CFrame.Angles(0, 0, math.rad(roll or 0)), color, group, if hinge then hinge * k else nil)
	end
	put("Body", "egg", V(2.8, 2.6, 2.4), V(0, 1.8, 0), shell, "body")
	put("Belly", "neon", V(0.8, 0.8, 0.2), V(0, 1.95, -1.18), light, "body")
	put("Belt", "egg", V(2.95, 0.6, 2.55), V(0, 1.15, 0), trim, "body")
	put("Head", "egg", V(3.2, 2.6, 2.7), V(0, 4.1, 0), shell, "head")
	put("Screen", "egg", V(2.5, 1.7, 0.6), V(0, 4.1, -1.15), DARK, "head")
	put("Smile", "neon", V(0.46, 0.15, 0.12), V(0, 3.68, -1.42), light, "head")
	put("Hat", "egg", V(3.5, 1.35, 3.1), V(0, 5.3, 0.1), trim, "head")
	put("HatBall", "egg", V(0.8, 0.8, 0.8), V(0, 6.05, 0.1), CREAM, "head")
	for _, side in { -1, 1 } do
		put("Foot", "egg", V(1.05, 0.65, 1.4), V(0.66 * side, 0.32, -0.15), trim, "fixed")
		put("Eye", "neon", V(0.42, 0.68, 0.2), V(0.55 * side, 4.22, -1.44), light, "head")
		put("SmileEnd", "neon", V(0.32, 0.14, 0.12), V(0.27 * side, 3.76, -1.41), light, "head", nil, 35 * side)
		put("Cheek", "egg", V(0.4, 0.25, 0.1), V(0.95 * side, 3.82, -1.36), PINK, "head")
		put("Arm", "egg", V(0.62, 1.4, 0.62), V(1.5 * side, 2.05, -0.25), trim, "sway", V(1.4 * side, 2.6, -0.1), 20 * side)
	end
end

-- h = height of the resident. Props sit where the right hand would be, or in front.
local function addProp(add: Add, prop: Residents.Prop, h: number): BasePart?
	local hand = V(0.36 * h, 0.36 * h, -0.3 * h)
	if prop == "can" then
		local metal = rgb(150, 156, 154)
		add("Can", "egg", V(1.3, 1.2, 1.3), CFrame.new(hand), metal, "prop", hand)
		add("CanRim", "stick", V(1, 0.3, 1), CFrame.new(hand + V(0, 0.55, 0)), CREAM, "prop", hand)
		add("CanHandle", "stick", V(0.3, 1.1, 0.3), CFrame.new(hand + V(0, 0.45, 0.72)) * CFrame.Angles(0.5, 0, 0), CREAM, "prop", hand)
		add("CanSpout", "stick", V(0.32, 1.3, 0.32), CFrame.new(hand + V(0, 0.25, -0.95)) * CFrame.Angles(-0.95, 0, 0), metal, "prop", hand)
		return add("CanRose", "egg", V(0.7, 0.45, 0.7), CFrame.new(hand + V(0, 0.68, -1.5)) * CFrame.Angles(-0.95, 0, 0), CREAM, "prop", hand)
	elseif prop == "rod" then
		-- The rod leans out over the water, the line hangs from its tip.
		local wood, tip = rgb(178, 128, 104), hand + V(0, 2.6, -3.4)
		local middle = (hand + tip) / 2
		local tilt = math.atan2(3.4, 2.6)
		add("Rod", "stick", V(0.32, 4.4, 0.32), CFrame.new(middle) * CFrame.Angles(-tilt, 0, 0), wood, "fixed", hand)
		add("Reel", "egg", V(0.6, 0.6, 0.6), CFrame.new(hand + V(0, 0.45, -0.4)), PINK, "fixed", hand)
		add("Line", "stick", V(0.3, 3.6, 0.3), CFrame.new(tip - V(0, 1.8, 0)), CREAM, "prop", tip).Transparency = 0.5
		add("Bobber", "egg", V(0.8, 0.8, 0.8), CFrame.new(tip - V(0, 3.7, 0)), rgb(255, 122, 120), "prop", tip)
		add("BobberTop", "egg", V(0.5, 0.5, 0.5), CFrame.new(tip - V(0, 3.35, 0)), CREAM, "prop", tip)
	elseif prop == "telescope" then
		local top = V(0, 0.62 * h, -0.62 * h)
		for index = 0, 2 do
			local out = CFrame.Angles(0, index * math.pi * 2 / 3, 0) * V(0, 0, -0.7)
			local foot = V(top.X, 0, top.Z) + out
			local leg = top - foot
			local frame = CFrame.lookAt((top + foot) / 2, top) * CFrame.Angles(math.pi / 2, 0, 0)
			add("Leg", "stick", V(0.32, leg.Magnitude, 0.32), frame, rgb(178, 128, 104), "fixed")
		end
		local aim = CFrame.new(top) * CFrame.Angles(math.rad(-55), 0, 0)
		add("Tube", "stick", V(0.9, 2.6, 0.9), aim * CFrame.new(0, 0.7, 0), rgb(176, 130, 255), "fixed")
		add("TubeEnd", "stick", V(1.15, 0.5, 1.15), aim * CFrame.new(0, 2, 0), CREAM, "fixed")
		add("Lens", "neon", V(0.8, 0.2, 0.8), aim * CFrame.new(0, 2.25, 0), rgb(150, 228, 255), "fixed")
	elseif prop == "nightcap" then
		local top, wool = V(0, 0.98 * h, 0.02 * h), rgb(120, 176, 255)
		add("CapBand", "egg", V(0.62 * h, 0.17 * h, 0.58 * h), CFrame.new(top), CREAM, "body")
		add("Cap", "egg", V(0.5 * h, 0.36 * h, 0.46 * h), CFrame.new(top + V(0, 0.1 * h, 0)), wool, "body")
		add("CapTip", "egg", V(0.2 * h, 0.4 * h, 0.2 * h), CFrame.new(top + V(-0.2 * h, 0.17 * h, 0)) * CFrame.Angles(0, 0, 1.2), wool, "sway", top)
		add("CapPompom", "egg", V(0.18, 0.18, 0.18) * h, CFrame.new(top + V(-0.4 * h, 0.12 * h, 0)), CREAM, "sway", top)
	elseif prop == "maracas" then
		for _, side in { -1, 1 } do
			local grip = V(0.5 * h * side, 0.4 * h, -0.14 * h)
			local frame = CFrame.new(grip) * CFrame.Angles(0, 0, -0.5 * side)
			add("Grip", "stick", V(0.32, 1, 0.32), frame, CREAM, "prop", grip)
			add("Maraca", "egg", V(0.95, 1.1, 0.95), frame * CFrame.new(0, 0.9, 0), if side < 0 then rgb(176, 130, 255) else rgb(130, 224, 236), "prop", grip)
		end
	end
	return nil
end

local function rounded(parent: Instance, radius: UDim)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = radius
	corner.Parent = parent
end

local function outline(parent: Instance, thickness: number)
	local stroke = Instance.new("UIStroke")
	stroke.Color = INK
	stroke.Thickness = thickness
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = parent
end

local function newMark(head: Attachment): (BillboardGui, TextLabel)
	local gui = Instance.new("BillboardGui")
	gui.Name = "QuestMark"
	gui.Adornee = head
	gui.Size = UDim2.fromOffset(34, 34)
	gui.StudsOffsetWorldSpace = V(0, 1.4, 0)
	gui.MaxDistance = 90
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	gui.Enabled = false
	local label = Instance.new("TextLabel")
	label.Name = "Mark"
	label.Size = UDim2.new(1, -6, 1, -6)
	label.Position = UDim2.fromOffset(3, 3)
	label.FontFace = FONT
	label.TextSize = 22
	label.TextColor3 = INK
	label.BorderSizePixel = 0
	label.Parent = gui
	rounded(label, UDim.new(0.5, 0))
	outline(label, 2.5)
	gui.Parent = localPlayer:WaitForChild("PlayerGui")
	return gui, label
end

-- May yield once (alien builder, PlayerGui).
local function buildRig(resident: Resident): Rig
	local def = resident.def
	local model: Model
	local pieces: { Piece } = {}
	local height, lift = 4, 0
	local alien, robot = def.alien, def.robot
	if alien then
		local built = AlienModels.build(alien, {})
		model = built.model
		lift = built.lift
		height = alien.scale
		local pivot = model:GetPivot()
		for _, item in model:GetDescendants() do
			if item:IsA("Light") then
				item:Destroy()
			elseif item:IsA("BasePart") then
				local role = item:GetAttribute("Role")
				local hinge = item:GetAttribute("Hinge")
				local offset = pivot:ToObjectSpace(item.CFrame)
				table.insert(pieces, {
					part = item,
					offset = offset,
					size = item.Size,
					group = if role == "eye" then "eye" elseif role ~= nil then "sway" else "body",
					hinge = if typeof(hinge) == "Vector3" then hinge else offset.Position,
				})
			end
		end
	else
		model = Instance.new("Model")
		if robot then
			height = robot.height
			local bot, neck = BotModel.build(model, height, robot.trim)
			for _, item in bot or {} do
				table.insert(pieces, {
					part = item.part, offset = item.offset, size = item.part.Size, group = if item.head then "head" else "fixed",
					hinge = if item.head then neck else item.offset.Position,
				})
			end
			if bot == nil then
				addRobot(adder(model, pieces), robot, height / 6.4)
			end
		end
	end
	model.Name = "Resident_" .. def.id
	local isBeast = model:GetAttribute("Beast") ~= nil -- no hands; only what stands on its own stays
	local spout = if isBeast and def.prop ~= "telescope" then nil else addProp(adder(model, pieces), def.prop, height)
	local drops: ParticleEmitter? = nil
	if spout then
		drops = Fx.emitter("Water", spout, {
			texture = nil,
			size = 0.3,
			lifetime = 0.7,
			speed = 2,
			gravity = 18,
			glow = 0.4,
			fade = 0.1,
		})
		drops.Color = ColorSequence.new(rgb(150, 220, 255))
	end

	-- Something to bump into and to hang the prompt on. It never moves.
	local post = Instance.new("Part")
	post.Name = "Post"
	post.Size = V(2.2, math.max(height, 4), 2.2)
	post.CFrame = resident.base * CFrame.new(0, post.Size.Y / 2, 0)
	post.Anchored = true
	post.Transparency = 1
	post.CanCollide = true
	post.CanTouch = false
	post.CanQuery = false
	post.CastShadow = false
	post.Parent = model
	local head = Instance.new("Attachment")
	head.Name = "Head"
	head.Position = V(0, height + (if def.prop == "nightcap" then 0.8 else 0.4) - post.Size.Y / 2, 0)
	head.Parent = post
	local spot = Instance.new("Attachment")
	spot.Name = "PromptPoint"
	spot.Position = V(0, height * 0.35 - post.Size.Y / 2, 0)
	spot.Parent = post
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Talk"
	prompt.ActionText = Strings.get("resident.talk")
	prompt.ObjectText = def.name
	prompt.MaxActivationDistance = Residents.promptRange
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = 0
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.GamepadKeyCode = Enum.KeyCode.ButtonX
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by UI/PromptView
	prompt.Parent = spot
	local mark, markText = newMark(head)
	return {
		model = model,
		pieces = pieces,
		height = height,
		lift = lift,
		isRobot = robot ~= nil and alien == nil,
		drops = drops,
		mark = mark,
		markText = markText,
		prompt = prompt,
		head = head,
	}
end

local function updateMark(resident: Resident)
	local rig = resident.rig
	if rig == nil then
		return
	end
	local mark = MARKS[viewOf(resident.def)]
	local speaking = bubbleOwner == resident and clock < bubbleUntil
	rig.mark.Enabled = mark ~= nil and not speaking and State.isReady()
	if mark then
		rig.markText.Text = mark.text
		rig.markText.BackgroundColor3 = mark.color
	end
end

-- Speech bubble --------------------------------------------------------------------------------

local function makeBubble(): BillboardGui
	local gui = Instance.new("BillboardGui")
	gui.Name = "ResidentBubble"
	gui.Size = UDim2.fromOffset(270, 120)
	gui.SizeOffset = Vector2.new(0, 0.5) -- grows upwards from the head
	gui.StudsOffsetWorldSpace = V(0, 0.6, 0)
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	gui.AlwaysOnTop = true
	gui.Enabled = false
	local card = Instance.new("Frame")
	card.Name = "Card"
	card.AnchorPoint = Vector2.new(0.5, 1)
	card.Position = UDim2.new(0.5, 0, 1, -6)
	card.Size = UDim2.fromOffset(250, 0)
	card.AutomaticSize = Enum.AutomaticSize.Y
	card.BackgroundColor3 = PAPER
	card.BorderSizePixel = 0
	card.Parent = gui
	rounded(card, UDim.new(0, 18))
	outline(card, 3)
	local pad = Instance.new("UIPadding")
	pad.PaddingTop, pad.PaddingBottom = UDim.new(0, 8), UDim.new(0, 10)
	pad.PaddingLeft, pad.PaddingRight = UDim.new(0, 14), UDim.new(0, 14)
	pad.Parent = card
	local list = Instance.new("UIListLayout")
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Padding = UDim.new(0, 2)
	list.Parent = card
	local scale = Instance.new("UIScale")
	scale.Scale = 0
	scale.Parent = card
	local function label(name: string, size: number, color: Color3, order: number): TextLabel
		local text = Instance.new("TextLabel")
		text.Name = name
		text.Size = UDim2.fromScale(1, 0)
		text.AutomaticSize = Enum.AutomaticSize.Y
		text.BackgroundTransparency = 1
		text.FontFace = FONT
		text.TextSize = size
		text.TextColor3 = color
		text.TextWrapped = true
		text.TextXAlignment = Enum.TextXAlignment.Left
		text.LayoutOrder = order
		text.Parent = card
		return text
	end
	bubbleName = label("Name", 16, rgb(176, 96, 160), 1)
	bubbleText = label("Line", 19, INK, 2)
	bubbleScale = scale
	gui.Parent = localPlayer:WaitForChild("PlayerGui")
	bubbleGui = gui
	return gui
end

local function hop(resident: Resident)
	resident.spring.velocity -= if calm then 2 else 7
end

local function speak(resident: Resident, text: string, seconds: number)
	local rig = resident.rig
	if rig == nil then
		return
	end
	local before = bubbleOwner
	bubbleOwner = resident
	bubbleUntil = clock + seconds
	local gui = bubbleGui or makeBubble()
	gui.Adornee = rig.head
	gui.Enabled = true
	if bubbleName and bubbleText then
		bubbleName.Text = resident.def.name
		bubbleText.Text = text
	end
	Spring.snap(bubbleSpring, if calm then 1 else 0.6)
	bubbleSpring.target = 1
	hop(resident)
	AudioController.play("world.talk", { speed = math.clamp(4.6 / rig.height, 0.8, 1.4) })
	updateMark(resident)
	if before and before ~= resident then
		updateMark(before)
	end
end

local function updateBubble(deltaTime: number)
	local gui, scale, owner = bubbleGui, bubbleScale, bubbleOwner
	if gui == nil or scale == nil or owner == nil then
		return
	end
	if owner.rig == nil or owner.distance > BUBBLE_OUT + 6 then
		bubbleUntil = math.min(bubbleUntil, clock)
	end
	if clock >= bubbleUntil then
		bubbleSpring.target = 0
	end
	local value = Spring.step(bubbleSpring, deltaTime, calm)
	scale.Scale = math.max(value, 0)
	if bubbleSpring.target == 0 and value < 0.05 then
		gui.Enabled = false
		bubbleOwner = nil
		updateMark(owner)
	end
end

-- Quests ----------------------------------------------------------------------------------------

function ResidentController.getTracked(): { Tracked }
	local list: { Tracked } = {}
	for _, def in Residents.list do
		local state = stateOf(def)
		if state and not state.claimed then
			table.insert(list, {
				id = def.id,
				name = def.name,
				text = def.quest.short,
				progress = state.progress,
				goal = def.quest.goal,
				ready = state.progress >= def.quest.goal,
			})
		end
	end
	return list
end

local function describe(resident: Resident): Dialogue
	local def = resident.def
	local quest, state, view = def.quest, stateOf(def), viewOf(def)
	local text = def.hint
	if view == "offer" then
		text = quest.ask
	elseif view == "ready" then
		text = Strings.get("resident.ready")
	elseif view == "active" and state then
		text = Strings.get("resident.progress", { text = quest.short, progress = state.progress, goal = quest.goal })
	end
	return {
		id = def.id,
		name = def.name,
		text = text,
		hint = def.hint,
		view = view,
		short = quest.short,
		progress = if state and not state.claimed then state.progress else 0,
		goal = quest.goal,
		stardust = quest.stardust,
		treat = quest.treat,
		treatCount = quest.treatCount,
	}
end

local function residentById(id: string): Resident?
	for _, resident in residents do
		if resident.def.id == id then
			return resident
		end
	end
	return nil
end

-- Both yield and answer true when the server agreed. The profile follows through Data.Sync.
function ResidentController.accept(id: string): boolean
	if busy then
		return false
	end
	busy = true
	local reply = Request.call("Resident.Accept", id)
	busy = false
	if not reply.ok then
		State.showError(reply.error)
		return false
	end
	AudioController.play("world.quest")
	return true
end

function ResidentController.claim(id: string): boolean
	if busy then
		return false
	end
	busy = true
	local reply = Request.call("Resident.Claim", id)
	busy = false
	if not reply.ok then
		State.showError(reply.error)
		return false
	end
	local def = Residents.byId[id]
	AudioController.play("world.questDone")
	AudioController.haptic("success")
	local treat = if type(reply.treat) == "string" then Treats.byId[reply.treat] else nil
	if treat and reply.count > 0 then
		State.showToast("success", "resident.reward", { amount = reply.amount, count = reply.count, treat = treat.name })
	else
		State.showToast("success", "quest.done", { amount = reply.amount })
	end
	local resident = residentById(id)
	if resident and def then
		speak(resident, def.quest.thanks, BUBBLE_SECONDS)
	end
	ResidentController.questFinished:Fire(id, reply.amount, reply.treat)
	return true
end

-- The window closed (or a button in it did its work).
function ResidentController.endDialogue()
	talking = nil
end

-- nil gives the job back to the speech bubble.
function ResidentController.setDialogueHandler(handler: ((Dialogue) -> ())?)
	dialogueHandler = handler
end

local function talk(resident: Resident)
	resident.quietUntil = clock + BUBBLE_PAUSE
	local info = describe(resident)
	local handler = dialogueHandler
	if handler then
		talking = resident
		hop(resident)
		AudioController.play("world.talk")
		local good, problem = pcall(handler, info)
		if not good then
			talking = nil
			warn(`[StarPals] dialogue handler failed: {tostring(problem)}`)
		end
		return
	end
	if info.view == "ready" then
		hop(resident)
		ResidentController.claim(info.id) -- speaks by itself
	elseif info.view == "offer" and State.isReady() then
		speak(resident, info.text, BUBBLE_SECONDS + 1)
		ResidentController.accept(info.id)
	elseif info.view == "active" and resident.line % 2 == 1 then
		-- Every other time the hint, so that it is not lost while a quest is open.
		resident.line += 1
		speak(resident, info.hint, BUBBLE_SECONDS)
	else
		resident.line += 1
		speak(resident, info.text, BUBBLE_SECONDS)
	end
end

local function greet(resident: Resident)
	resident.quietUntil = clock + BUBBLE_PAUSE
	local def = resident.def
	if viewOf(def) == "ready" then
		speak(resident, Strings.get("resident.ready"), BUBBLE_SECONDS)
		return
	end
	resident.line += 1
	speak(resident, def.lines[(resident.line - 1) % #def.lines + 1], BUBBLE_SECONDS)
end

-- Quest items ------------------------------------------------------------------------------------

local function showItem(item: Item, shown: boolean)
	item.shown = shown
	local function set(part: Instance)
		if part:IsA("BasePart") then
			part.LocalTransparencyModifier = if shown then 0 else 1
		end
	end
	set(item.instance)
	for _, part in item.instance:GetDescendants() do
		set(part)
	end
end

local function isWanted(item: Item): boolean
	local def = Residents.byQuest[item.quest]
	local state = if def then stateOf(def) else nil
	if def == nil or state == nil or state.claimed or state.progress >= def.quest.goal then
		return false
	end
	return item.place == nil or item.place == ResidentQuests.placeOf(def.quest, state)
end

local function pickUp(item: Item)
	item.askedAt = clock
	local position = item.instance:GetPivot().Position
	showItem(item, false)
	AudioController.play("world.item")
	if glintCarrier and glint then
		glintCarrier.Position = position
		glint:Emit(if calm then 6 else 14)
	end
	task.spawn(function()
		local reply = Request.call("Resident.PickUp", item.quest)
		local def = Residents.byQuest[item.quest]
		if reply.ok and def then
			State.showToast("success", "resident.found", { name = def.name })
		end
		-- Refused: the next scan shows it again, see ITEM_RETRY.
	end)
end

local function updateItems()
	for _, item in items do
		if clock < item.askedAt + ITEM_RETRY then
			continue -- the answer is on its way
		end
		local wanted = isWanted(item)
		-- Written on every scan, because parts may stream in later.
		showItem(item, wanted)
		local position = body
		if wanted and position then
			local offset = item.instance:GetPivot().Position - position
			local flat = math.sqrt(offset.X * offset.X + offset.Z * offset.Z)
			if flat < Residents.itemPickup and math.abs(offset.Y) < 6 then
				pickUp(item)
			elseif flat < 70 and clock >= nextGlint and glintCarrier and glint then
				nextGlint = clock + 0.7
				glintCarrier.Position = item.instance:GetPivot().Position + V(0, 0.6, 0)
				glint:Emit(2)
			end
		end
	end
end

-- Moving -----------------------------------------------------------------------------------------

-- Idle pose: body offset, prop swing, squash. t = seconds.
local function pose(activity: Residents.Activity, t: number): (CFrame, CFrame, number)
	if activity == "water" then
		local pour = math.clamp(math.sin(t * 0.9) * 1.6 + 0.4, 0, 1)
		return CFrame.Angles(-0.05 * pour, math.sin(t * 0.45) * 0.25, 0), CFrame.Angles(-0.55 * pour, 0, 0), 1
	elseif activity == "nap" then
		return CFrame.Angles(0.1, 0, math.sin(t * 0.65) * 0.05), CFrame.identity, 1 + math.sin(t * 1.3) * 0.035
	elseif activity == "dance" then
		local beat = math.abs(math.sin(t * 5))
		return CFrame.new(0, beat * 0.45, 0) * CFrame.Angles(0, math.sin(t * 2.5) * 0.55, math.sin(t * 5) * 0.1),
			CFrame.Angles(math.sin(t * 15) * 0.35, 0, 0),
			0.94 + beat * 0.09
	elseif activity == "fish" then
		-- Now and then something pulls.
		local cycle = t % 9
		local tug = if cycle < 0.9 then math.sin(cycle / 0.9 * math.pi * 5) * (1 - cycle / 0.9) else 0
		return CFrame.Angles(math.abs(tug) * 0.12, 0, math.sin(t * 0.8) * 0.03),
			CFrame.new(0, math.sin(t * 1.6) * 0.12 - tug * 0.5, 0),
			1 + math.sin(t * 1.1) * 0.015
	elseif activity == "stargaze" then
		return CFrame.Angles(-0.07 + math.sin(t * 0.4) * 0.04, math.sin(t * 0.27) * 0.12, 0), CFrame.identity, 1
	end
	-- "hum"
	return CFrame.new(0, 0.5 + math.sin(t * 1.3) * 0.2, 0) * CFrame.Angles(0, 0, math.sin(t * 1.7) * 0.12), CFrame.identity, 1 + math.sin(t * 3.4) * 0.02
end

local function setBlink(resident: Resident, rig: Rig, closed: boolean)
	resident.closed = closed
	for _, piece in rig.pieces do
		if piece.group == "eye" or piece.part.Name == "Eye" then
			piece.part.Size = if closed then piece.size * V(1, 0.14, 1) else piece.size
		end
	end
end

local function draw(resident: Resident, rig: Rig, deltaTime: number)
	local base = resident.base
	-- Turn to the player, robots with the head, aliens with the whole body.
	local limit = if rig.isRobot then HEAD_TURN else BODY_TURN
	local target = body
	local wanted = 0
	if target and (resident.distance < LOOK_RADIUS or talking == resident) then
		local look, home = base.LookVector, base.Position
		wanted = wrapAngle(math.atan2(home.X - target.X, home.Z - target.Z) - math.atan2(-look.X, -look.Z))
		wanted = math.clamp(wanted, -limit, limit)
	end
	resident.yaw += (wanted - resident.yaw) * (1 - math.exp(-5 * deltaTime))

	local t = clock + resident.phase
	local idle, swing, breath = CFrame.identity, CFrame.identity, 1
	if not calm then
		idle, swing, breath = pose(resident.def.activity, t)
	end
	local squash = breath * math.clamp(Spring.step(resident.spring, deltaTime, calm), 0.7, 1.25)
	local stretch = V(2 - squash, squash, 2 - squash)
	local turn = CFrame.Angles(0, resident.yaw, 0)
	local root = base * (if rig.isRobot then CFrame.identity else turn) * idle * CFrame.new(0, rig.lift, 0)
	local head = if rig.isRobot then root * turn else root
	local sway = if calm then CFrame.identity else CFrame.Angles(math.sin(t * 2.3) * 0.07, 0, math.sin(t * 2.9) * 0.08)

	for _, piece in rig.pieces do
		local offset, group = piece.offset, piece.group
		local frameOf = root
		if group == "head" then
			frameOf = head
		elseif group == "fixed" then
			table.insert(moveParts, piece.part)
			table.insert(moveFrames, base * offset)
			continue
		elseif group == "sway" or group == "prop" then
			local move = if group == "sway" then sway else swing
			offset = CFrame.new(piece.hinge) * move * CFrame.new(-piece.hinge) * offset
			if group == "prop" and resident.def.activity == "fish" then
				frameOf = base -- hangs from the rod, which does not turn
			end
		elseif group == "eye" and resident.closed then
			offset = offset.Rotation + V(offset.X, piece.hinge.Y + (offset.Y - piece.hinge.Y) * 0.14, offset.Z)
		end
		table.insert(moveParts, piece.part)
		table.insert(moveFrames, frameOf * (offset.Rotation + offset.Position * stretch))
	end

	if clock >= resident.blinkAt then
		setBlink(resident, rig, not resident.closed)
		resident.blinkAt = clock + (if resident.closed then 0.13 else random:NextNumber(2.5, 5))
	end
	if rig.drops then
		local pouring = not calm and math.sin(t * 0.9) > 0.25 and resident.distance < 70
		rig.drops.Rate = if pouring then 9 else 0
	end
end

local function showResident(resident: Resident)
	resident.building = true
	task.spawn(function()
		local good, result = pcall(buildRig, resident)
		resident.building = false
		if not good then
			warn(`[StarPals] resident '{resident.def.id}' failed to build: {tostring(result)}`)
			resident.building = true -- not again
			return
		end
		local rig = result :: Rig
		if residents[resident.home] ~= resident then -- streamed out meanwhile
			rig.mark:Destroy()
			rig.model:Destroy()
			return
		end
		resident.rig = rig
		byPrompt[rig.prompt] = resident
		draw(resident, rig, 0)
		rig.model:AddTag("SP_Living")
		rig.model.Parent = Fx.folder()
		updateMark(resident)
	end)
end

local function hideResident(resident: Resident)
	local rig = resident.rig
	if rig == nil then
		return
	end
	resident.rig = nil
	resident.greeted = false
	resident.closed = false
	byPrompt[rig.prompt] = nil
	if bubbleOwner == resident then
		bubbleOwner = nil
		if bubbleGui then
			bubbleGui.Enabled = false
			bubbleGui.Adornee = nil
		end
	end
	if talking == resident then
		talking = nil
	end
	rig.mark:Destroy()
	rig.model:Destroy()
end

local function scan()
	calm = Motion.isReduced()
	local nearest: Resident? = nil
	for _, resident in residents do
		resident.distance = (resident.base.Position - viewer).Magnitude
		if resident.rig == nil then
			if not resident.building and resident.distance < SHOW_RADIUS then
				showResident(resident)
			end
		elseif resident.distance > HIDE_RADIUS then
			hideResident(resident)
		else
			updateMark(resident)
			if resident.distance > BUBBLE_OUT then
				resident.greeted = false
			elseif resident.distance < BUBBLE_IN and (nearest == nil or resident.distance < nearest.distance) then
				nearest = resident
			end
		end
	end
	if nearest and body and talking == nil and not nearest.greeted and clock >= nearest.quietUntil then
		if bubbleOwner == nil or clock >= bubbleUntil then
			nearest.greeted = true
			greet(nearest)
		end
	end
	updateItems()
end

local function onFrame(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	frame += 1
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	body = nil
	if root and root:IsA("BasePart") then
		viewer = root.Position
		body = root.Position
	else
		local camera = workspace.CurrentCamera
		if camera then
			viewer = camera.CFrame.Position
		end
	end
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan()
	end
	for _, resident in residents do
		local rig = resident.rig
		if rig then
			if resident.distance < FULL_RADIUS then
				draw(resident, rig, step)
			elseif frame % 3 == 0 then
				draw(resident, rig, math.min(step * 3, 0.1))
			end
		end
	end
	if #moveParts > 0 then
		workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveFrames)
	end
	updateBubble(step)
end

-- Finding places -----------------------------------------------------------------------------------

local function addResident(instance: Instance)
	if residents[instance] or not instance:IsA("BasePart") or not instance:IsDescendantOf(workspace) then
		return
	end
	local id = instance:GetAttribute("ResidentId")
	local def = if type(id) == "string" then Residents.byId[id] else nil
	if def == nil then
		warn(`[StarPals] {instance:GetFullName()} has an unknown ResidentId: {tostring(id)}`)
		return
	end
	-- Feet on the underside of the part, upright whatever its tilt is.
	local look = instance.CFrame.LookVector
	local flat = V(look.X, 0, look.Z)
	local feet = instance.Position - V(0, instance.Size.Y / 2, 0)
	residents[instance] = {
		def = def,
		home = instance,
		base = CFrame.lookAt(feet, feet + (if flat.Magnitude > 0.01 then flat.Unit else -Vector3.zAxis)),
		rig = nil,
		building = false,
		yaw = 0,
		spring = Spring.new(1, 15, 0.35),
		phase = random:NextNumber(0, 10),
		distance = math.huge,
		line = 0,
		quietUntil = 0,
		greeted = false,
		blinkAt = 0,
		closed = false,
	}
end

local function removeResident(instance: Instance)
	local resident = residents[instance]
	if resident then
		residents[instance] = nil
		hideResident(resident)
	end
end

local function addItem(instance: Instance)
	if items[instance] or not instance:IsA("PVInstance") or not instance:IsDescendantOf(workspace) then
		return
	end
	local quest = instance:GetAttribute("QuestId")
	if type(quest) ~= "string" or Residents.byQuest[quest] == nil then
		warn(`[StarPals] {instance:GetFullName()} has an unknown QuestId: {tostring(quest)}`)
		return
	end
	local place = instance:GetAttribute("Place")
	local item: Item = {
		instance = instance,
		quest = quest,
		place = if type(place) == "number" then place else nil,
		shown = false,
		askedAt = -math.huge,
	}
	items[instance] = item
	showItem(item, false)
end

local function watch(tag: string, add: (Instance) -> (), remove: (Instance) -> ())
	CollectionService:GetInstanceAddedSignal(tag):Connect(add)
	CollectionService:GetInstanceRemovedSignal(tag):Connect(remove)
	for _, instance in CollectionService:GetTagged(tag) do
		add(instance)
	end
end

function ResidentController.start()
	if started then
		return
	end
	started = true
	local carrier = Fx.carrier("QuestGlint")
	local emitter = Fx.emitter("Glint", carrier, {
		texture = nil,
		size = 0.6,
		lifetime = 0.9,
		speed = 1.6,
		gravity = -1,
		glow = 1,
		fade = 0,
	})
	emitter.Color = ColorSequence.new(rgb(255, 244, 200))
	glintCarrier, glint = carrier, emitter

	watch(Residents.tag, addResident, removeResident)
	watch(Residents.itemTag, addItem, function(instance: Instance)
		items[instance] = nil
	end)
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt)
		local resident = byPrompt[prompt]
		if resident then
			talk(resident)
		end
	end)
	State.changed:Connect(function(key: string)
		if key == "residents" or key == "profile" then
			for _, resident in residents do
				updateMark(resident)
			end
			ResidentController.trackerChanged:Fire(ResidentController.getTracked())
		end
	end)
	RunService.PreRender:Connect(Cost.wrap("Resident", onFrame))
end

return ResidentController
