--!strict
-- The robots with a fixed place, built and moved on this client at the parts tagged "Resident". They do their work,
-- turn their head to whoever comes close, say a line in a speech bubble and offer a "Talk" prompt.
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
local HEAD_TURN = math.rad(75)
local TOOL_RANGE = 70 -- farther away nobody sees sparks and water
local NOD_SECONDS = 3
local SCAN_SECONDS = 0.35
local ITEM_RETRY = 1.5
local DEBUG_DAYS = "SP_DebugDayOffset"

local FONT = Font.new("rbxasset://fonts/families/FredokaOne.json")
local PAPER, INK = rgb(255, 250, 240), rgb(74, 62, 112)
local MARKS: { [string]: { text: string, color: Color3 } } = {
	offer = { text = "!", color = rgb(255, 214, 90) },
	active = { text = "...", color = PAPER },
	ready = { text = "✓", color = rgb(150, 240, 180) },
}

type Rig = {
	model: Model,
	bot: BotModel.Bot?, -- nil = no robot models in the place; prompt and mark work without
	height: number,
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
	gait: BotModel.Gait, -- only its head moves, `slope` is the ground below
	nodAt: number, -- when they last noticed or answered somebody
	phase: number,
	distance: number,
	line: number,
	quietUntil: number,
	greeted: boolean,
}
type Item = { instance: PVInstance, quest: string, place: number?, shown: boolean, askedAt: number }

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()
local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.RespectCanCollide = true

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

-- May yield once (PlayerGui).
local function buildRig(resident: Resident): Rig
	local def = resident.def
	local height = def.robot.height
	local model = Instance.new("Model")
	model.Name = "Resident_" .. def.id
	local bot = BotModel.build(model, def.robot)
	if bot == nil then
		warn(`[StarPals] no robot models in StarPals.Assets, resident '{def.id}' has no body`)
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
	head.Position = V(0, (if bot then bot.top.Y else height) + 0.4 - post.Size.Y / 2, 0)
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
		bot = bot,
		height = height,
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
	resident.nodAt = clock
	AudioController.play("world.talk", { speed = math.clamp(4.6 / rig.height, 0.7, 1.4) })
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
		resident.nodAt = clock
		AudioController.play("world.talk")
		local good, problem = pcall(handler, info)
		if not good then
			talking = nil
			warn(`[StarPals] dialogue handler failed: {tostring(problem)}`)
		end
		return
	end
	if info.view == "ready" then
		resident.nodAt = clock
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

-- Whoever drives stands on the slope itself, as in TownsfolkController; legs stay upright. Nothing below (not streamed in yet): level.
local function lookAtGround(resident: Resident, rig: Rig)
	local bot = rig.bot
	if bot == nil or bot.drive == "legs" then
		return
	end
	local hit = workspace:Raycast(resident.base.Position + V(0, 4, 0), V(0, -8, 0), groundParams)
	local slope = 0
	if hit and hit.Normal.Y > 0.5 then
		local look = resident.base.LookVector
		slope = -(look.X * hit.Normal.X + look.Z * hit.Normal.Z) / hit.Normal.Y
	end
	resident.gait.slope = slope
end

local function draw(resident: Resident, rig: Rig, deltaTime: number)
	local bot = rig.bot
	if bot == nil then
		return
	end
	local base, gait = resident.base, resident.gait
	local t = clock + resident.phase
	local lean, wanted, work = CFrame.identity, 0, 0
	if not calm then
		lean, wanted, work = BotModel.pose(resident.def.activity, t, t)
	end
	local target = body
	if target and (resident.distance < LOOK_RADIUS or talking == resident) then
		local look, home = base.LookVector, base.Position
		wanted = wrapAngle(math.atan2(home.X - target.X, home.Z - target.Z) - math.atan2(-look.X, -look.Z))
		wanted = math.clamp(wanted, -HEAD_TURN, HEAD_TURN)
	end
	gait.head += (wanted - gait.head) * (1 - math.exp(-5 * deltaTime))
	if not calm and clock - resident.nodAt < NOD_SECONDS then
		lean *= (BotModel.pose("wave", t, clock - resident.nodAt))
	end
	BotModel.setTool(bot, if resident.distance < TOOL_RANGE then work else 0)
	BotModel.draw(bot, base, gait, lean, moveParts, moveFrames)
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
		lookAtGround(resident, rig)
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
	local world = workspace:FindFirstChild("World")
	local solid: { Instance } = { workspace.Terrain }
	if world then
		table.insert(solid, world)
	end
	groundParams.FilterDescendantsInstances = solid
	local nearest: Resident? = nil
	for _, resident in residents do
		resident.distance = (resident.base.Position - viewer).Magnitude
		local rig = resident.rig
		if rig == nil then
			if not resident.building and resident.distance < SHOW_RADIUS then
				showResident(resident)
			end
		elseif resident.distance > HIDE_RADIUS then
			hideResident(resident)
		else
			lookAtGround(resident, rig)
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
	-- Feet on the underside of the part, upright whatever its tilt is (lookAtGround tilts those that drive).
	local look = instance.CFrame.LookVector
	local flat = V(look.X, 0, look.Z)
	local feet = instance.Position - V(0, instance.Size.Y / 2, 0)
	residents[instance] = {
		def = def,
		home = instance,
		base = CFrame.lookAt(feet, feet + (if flat.Magnitude > 0.01 then flat.Unit else -Vector3.zAxis)),
		rig = nil,
		building = false,
		gait = BotModel.gait(),
		nodAt = -math.huge,
		phase = random:NextNumber(0, 10),
		distance = math.huge,
		line = 0,
		quietUntil = 0,
		greeted = false,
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
