--!strict
-- The robots who walk their rounds through Bubble Meadow, only on this client and only as decor: no Humanoid, no
-- collisions, no quests. Their timetable is Config/Townsfolk: the place is a pure function of the server clock,
-- so everybody sees the same walker at the same spot. A chat with this player only makes them late on this
-- client; they catch up on the way. Routes are Folders tagged "TownRoute", see the head of Config/Townsfolk.
-- Bodies exist only near the player, far ones move less often. What a robot looks like and how it walks: Util/BotModel.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Townsfolk = require(Shared.Config.Townsfolk)

local BotModel = require(script.Parent.Parent.Util.BotModel)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local Cost = require(script.Parent.Parent.Util.Cost)
local Spring = require(script.Parent.Parent.Util.Spring)
local AudioController = require(script.Parent.AudioController)

local rgb = Color3.fromRGB
local V = Vector3.new
local N = Townsfolk.numbers

local SCAN_SECONDS = 0.35
local NEAR, MIDDLE = 35, 80 -- closer than NEAR every frame, then every 2nd, then every 4th
local BEHIND_EVERY = 6 -- frames between two updates behind the camera
local WAVE_SECONDS = 2.6
local BUBBLE_GAP = 2 -- seconds between the bubbles of two walkers
local FOOT_REACH = 1.2 -- studs above and below the middle where a foot looks for the ground
local GROUND_NEAR, GROUND_FAR = 0, 0.5 -- seconds between two looks at the ground
local MAX_LIFT = 12 -- studs between the route and the real ground
local HEAD_TURN = math.rad(70)
local TOOL_RANGE = 70 -- farther away nobody sees sparks and water
local DEBUG_TIME = "SP_DebugTimeOffset" -- same Studio switch as in the ConditionService

local FONT = Font.new("rbxasset://fonts/families/FredokaOne.json")
local PAPER, INK = rgb(255, 250, 240), rgb(74, 62, 112)

local SIGNS: { [string]: string } = { charge = "Standby", chat = "..." }

type Rig = {
	model: Model,
	bot: BotModel.Bot,
	head: Attachment, -- bubble and sign hang here
	sign: BillboardGui,
	signText: TextLabel,
}
type Walker = {
	folder: Instance,
	def: Townsfolk.WalkerDef,
	source: string,
	known: { [number]: { point: string, act: string } }, -- stops seen so far, when the folder has no Points
	route: Townsfolk.Route?,
	rig: Rig?,
	building: boolean,
	failed: boolean,
	index: number,
	phase: number,
	distance: number,
	skipped: number,
	-- on the way
	lag: number, -- seconds behind the timetable
	position: Vector3, -- of the feet, as drawn
	placed: boolean, -- false until the first draw: nothing to smooth yet
	wantedRise: number, -- real ground minus the height of the route
	groundAt: number,
	yaw: number,
	gait: BotModel.Gait,
	wantedSlope: number, -- of the ground below, studs up per stud ahead
	wantedSide: number, -- and per stud to the right
	lean: CFrame,
	asleep: boolean,
	-- talking
	helloUntil: number,
	waveUntil: number,
	quietUntil: number,
	line: number,
	signAct: string,
}

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()

local TownsfolkController = {}

local started = false
local clock = 0
local frame = 0
local nextScan = 0
local serial = 0
local calm = false
local viewer = Vector3.zero
local hasBody = false
local walkers: { [Instance]: Walker } = {}
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}

local bubbleGui: BillboardGui? = nil
local bubbleName: TextLabel? = nil
local bubbleText: TextLabel? = nil
local bubbleScale: UIScale? = nil
local bubbleOwner: Walker? = nil
local bubbleUntil = 0
local nextBubble = 0
local bubbleSpring = Spring.new(0, 18, 0.55)

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.RespectCanCollide = true

local function serverTime(): number
	local offset = workspace:GetAttribute(DEBUG_TIME)
	return workspace:GetServerTimeNow() + (if type(offset) == "number" then offset else 0)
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

-- A little text over the head: on standby, chatter.
local function newSign(head: Attachment): (BillboardGui, TextLabel)
	local gui = Instance.new("BillboardGui")
	gui.Name = "Sign"
	gui.Adornee = head
	gui.Size = UDim2.fromOffset(110, 30)
	gui.StudsOffsetWorldSpace = V(0, 0.8, 0)
	gui.MaxDistance = 60
	gui.LightInfluence = 0
	gui.Enabled = false
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.FontFace = FONT
	label.TextSize = 24
	label.TextColor3 = PAPER
	label.Text = ""
	local stroke = Instance.new("UIStroke")
	stroke.Color = INK
	stroke.Thickness = 2.5
	stroke.Parent = label
	label.Parent = gui
	return gui, label
end

-- Not parented yet. nil = the place has no robot models.
local function buildRig(def: Townsfolk.WalkerDef): Rig?
	local model = Instance.new("Model")
	model.Name = "Townsfolk_" .. def.id
	local bot = BotModel.build(model, def.robot)
	if bot == nil then
		model:Destroy()
		return nil
	end
	local head = BotModel.headPoint(bot)
	local sign, signText = newSign(head)
	sign.Parent = head
	return { model = model, bot = bot, head = head, sign = sign, signText = signText }
end

-- Speech bubble --------------------------------------------------------------------------------

local function makeBubble(): BillboardGui
	local gui = Instance.new("BillboardGui")
	gui.Name = "TownsfolkBubble"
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
	local stroke = Instance.new("UIStroke")
	stroke.Color = INK
	stroke.Thickness = 3
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = card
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
	bubbleGui = gui
	gui.Parent = localPlayer:WaitForChild("PlayerGui")
	return gui
end

local function speak(walker: Walker, rig: Rig, text: string)
	bubbleOwner = walker
	bubbleUntil = clock + N.bubbleSeconds
	local gui = bubbleGui or makeBubble()
	gui.Adornee = rig.head
	gui.Enabled = true
	if bubbleName and bubbleText then
		bubbleName.Text = walker.def.name
		bubbleText.Text = text
	end
	Spring.snap(bubbleSpring, if calm then 1 else 0.6)
	bubbleSpring.target = 1
	AudioController.play("world.talk", { speed = math.clamp(4.6 / rig.bot.height, 0.7, 1.5), volume = 0.8 })
end

local function dropBubble()
	bubbleOwner = nil
	nextBubble = clock + BUBBLE_GAP
	local gui = bubbleGui
	if gui then
		gui.Enabled = false
		gui.Adornee = nil
	end
end

local function updateBubble(deltaTime: number)
	local scale, owner = bubbleScale, bubbleOwner
	if scale == nil or owner == nil then
		return
	end
	if owner.rig == nil or not hasBody or owner.distance > N.leaveRange then
		bubbleUntil = math.min(bubbleUntil, clock)
		owner.helloUntil = math.min(owner.helloUntil, clock)
	end
	if clock >= bubbleUntil then
		bubbleSpring.target = 0
	end
	local value = Spring.step(bubbleSpring, deltaTime, calm)
	scale.Scale = math.max(value, 0)
	if bubbleSpring.target == 0 and value < 0.05 then
		dropBubble()
	end
end

local function greet(walker: Walker, rig: Rig)
	local def = walker.def
	if walker.asleep then
		walker.quietUntil = clock + N.bubbleSeconds + N.sleepPause
		speak(walker, rig, def.sleepLine or "Charging.")
		return
	end
	walker.quietUntil = clock + N.bubbleSeconds + N.bubblePause
	walker.line = walker.line % #def.lines + 1
	if walker.lag + N.bubbleSeconds <= N.maxLag then
		walker.helloUntil = clock + N.bubbleSeconds
	end
	walker.waveUntil = clock + WAVE_SECONDS
	speak(walker, rig, def.lines[walker.line])
end

-- Moving -----------------------------------------------------------------------------------------

local function isWatched(position: Vector3): boolean
	local camera = workspace.CurrentCamera
	if camera == nil then
		return false
	end
	local offset = position - camera.CFrame.Position
	return offset.Magnitude > 0.1 and offset.Unit:Dot(camera.CFrame.LookVector) > 0.4
end

-- Keeps `wantedRise` and `wantedSlope` up to date. Nothing below (not streamed in yet): the height of the route counts.
local function lookAtGround(walker: Walker, at: Vector3)
	if clock < walker.groundAt then
		return
	end
	walker.groundAt = clock + (if walker.distance < 60 then GROUND_NEAR else GROUND_FAR)
	local from = at + V(0, math.clamp(walker.position.Y - at.Y, -MAX_LIFT, MAX_LIFT) + 4, 0)
	local hit = workspace:Raycast(from, V(0, -11, 0), groundParams)
	if hit == nil then
		-- The route may run below a hill between two corners.
		hit = workspace:Raycast(at + V(0, MAX_LIFT, 0), V(0, -2 * MAX_LIFT, 0), groundParams)
	end
	walker.wantedRise = if hit then math.clamp(hit.Position.Y - at.Y, -MAX_LIFT, MAX_LIFT) else 0
	walker.wantedSlope, walker.wantedSide = 0, 0
	if hit and hit.Normal.Y > 0.5 then
		local sin, cos, normal = math.sin(walker.yaw), math.cos(walker.yaw), hit.Normal
		walker.wantedSlope = (sin * normal.X + cos * normal.Z) / normal.Y
		walker.wantedSide = (sin * normal.Z - cos * normal.X) / normal.Y
	end
	-- On a crest or in a dip the ground under the feet is not where the middle says: near ones feel for it with each foot.
	local bot = if walker.rig then walker.rig.bot else nil
	if hit and bot and bot.drive == "legs" and walker.distance < 60 then
		local right = CFrame.Angles(0, walker.yaw, 0).RightVector
		local heights = {}
		for index, across in { -bot.spread, bot.spread } do
			local under = workspace:Raycast(hit.Position + right * across + V(0, FOOT_REACH, 0), V(0, -2 * FOOT_REACH, 0), groundParams)
			heights[index] = if under then under.Position.Y else nil
		end
		if heights[1] and heights[2] then
			walker.wantedSide = (heights[2] - heights[1]) / (2 * bot.spread)
			walker.wantedRise = math.clamp((heights[1] + heights[2]) / 2 - at.Y, -MAX_LIFT, MAX_LIFT)
		end
	end
end

-- The sign is switched and not moved.
local function updateSign(walker: Walker, rig: Rig, act: string?)
	local text = if act and bubbleOwner ~= walker then SIGNS[act] or "" else ""
	if walker.signAct ~= text then
		walker.signAct = text
		rig.signText.Text = text
		rig.sign.Enabled = text ~= ""
	end
end

local function update(walker: Walker, rig: Rig, route: Townsfolk.Route, now: number, deltaTime: number)
	local held = clock < walker.helloUntil and not walker.asleep
	walker.lag = Townsfolk.nextLag(walker.lag, deltaTime, held)
	local plan = Townsfolk.sample(route, now - walker.lag)
	local act: string? = plan.act
	walker.asleep = act == "charge"
	local waving = clock < walker.waveUntil and not walker.asleep
	local moving = plan.moving and not held

	-- Place. The way is made of straight lines, a short memory rounds its corners.
	local before, turnedFrom = walker.position, walker.yaw
	local way = plan.position
	local jump = not walker.placed or (way - before).Magnitude > 12 + MAX_LIFT
	local across = if jump then way else V(before.X, way.Y, before.Z):Lerp(way, 1 - math.exp(-10 * deltaTime))
	-- The ground is asked for where the feet are drawn, so they neither sink in uphill nor float downhill.
	if jump then
		walker.position = across
		walker.groundAt = 0
	end
	lookAtGround(walker, across)
	local height = across.Y + walker.wantedRise
	if jump then
		before = V(across.X, height, across.Z)
	else
		height = before.Y + (height - before.Y) * (1 - math.exp(-(if walker.distance < 60 then 30 else 10) * deltaTime))
	end
	walker.position = V(across.X, height, across.Z)

	-- Direction: to the player during a chat, otherwise the way or the thing they are busy with.
	local wantedYaw, wantedHead = plan.yaw, 0
	if hasBody and not walker.asleep and walker.distance < N.leaveRange then
		local away = walker.position - viewer
		if away.X * away.X + away.Z * away.Z > 1 then
			local toPlayer = math.atan2(away.X, away.Z)
			if held or waving and not moving then
				wantedYaw = toPlayer
			end
			if walker.distance < N.noticeRange then
				wantedHead = math.clamp(wrapAngle(toPlayer - walker.yaw), -HEAD_TURN, HEAD_TURN)
			end
		end
	end
	if walker.placed then
		walker.yaw = wrapAngle(walker.yaw + wrapAngle(wantedYaw - walker.yaw) * (1 - math.exp(-6 * deltaTime)))
	else
		walker.yaw = wantedYaw
	end
	-- Pose.
	local ease = if walker.placed then deltaTime else math.huge
	local busy: string? = if waving then "wave" elseif held then "chat" else act
	local into = if waving then clock - (walker.waveUntil - WAVE_SECONDS) else plan.actTime
	local lean, look, work = CFrame.identity, 0, 0
	if not calm then
		lean, look, work = BotModel.pose(busy, clock + walker.phase, into)
	end
	walker.lean = walker.lean:Lerp(lean, 1 - math.exp(-12 * ease))
	BotModel.setTool(rig.bot, if walker.distance < TOOL_RANGE then work else 0)

	-- Steps.
	local gait = walker.gait
	if wantedHead == 0 then
		wantedHead = look -- nobody near: it looks at its work
	end
	gait.head += (wantedHead - gait.head) * (1 - math.exp(-6 * ease))
	gait.slope += (walker.wantedSlope - gait.slope) * (1 - math.exp(-6 * ease))
	gait.side += (walker.wantedSide - gait.side) * (1 - math.exp(-6 * ease))
	local step = walker.position - before
	local turned = if walker.placed then wrapAngle(walker.yaw - turnedFrom) else 0
	BotModel.step(rig.bot, gait, math.sqrt(step.X * step.X + step.Z * step.Z), turned, moving, deltaTime)
	walker.placed = true

	updateSign(walker, rig, if held then nil else act)
	BotModel.draw(rig.bot, CFrame.new(walker.position) * CFrame.Angles(0, walker.yaw, 0), gait, walker.lean, moveParts, moveFrames)
end

-- Bodies come and go --------------------------------------------------------------------------------

local function hide(walker: Walker)
	local rig = walker.rig
	if rig == nil then
		return
	end
	walker.rig = nil
	if bubbleOwner == walker then
		dropBubble()
	end
	rig.model:Destroy()
end

local function show(walker: Walker)
	walker.building = true
	task.spawn(function()
		local good, result = pcall(buildRig, walker.def)
		walker.building = false
		if not good then
			walker.failed = true -- not again
			warn(`[StarPals] townsfolk '{walker.def.id}' failed to build: {tostring(result)}`)
			return
		end
		local rig = result
		if rig == nil then
			walker.failed = true
			warn("[StarPals] no robot models in StarPals.Assets, the townsfolk stay at home")
			return
		end
		local route = walker.route
		if walkers[walker.folder] ~= walker or walker.rig ~= nil or route == nil then -- gone meanwhile
			rig.model:Destroy()
			return
		end
		walker.lag, walker.wantedRise = 0, 0
		walker.groundAt, walker.skipped = 0, 0
		walker.gait, walker.wantedSlope, walker.wantedSide = BotModel.gait(), 0, 0
		walker.placed, walker.asleep = false, false
		walker.helloUntil, walker.waveUntil = 0, 0
		walker.quietUntil = clock + 1
		walker.signAct = ""
		walker.rig = rig
		update(walker, rig, route, serverTime(), 0)
		rig.model:AddTag("SP_Living") -- counted by tools/liveliness.py
		rig.model.Parent = Fx.folder()
	end)
end

-- Routes ---------------------------------------------------------------------------------------------

-- The attributes hold everything. Without them the Stop parts are read; whatever has streamed out stays known.
local function readRoute(walker: Walker)
	local folder = walker.folder
	local listed, listedActs = folder:GetAttribute("Points"), folder:GetAttribute("Acts")
	local points, acts = "", ""
	if type(listed) == "string" and listed ~= "" then
		points = listed
		acts = if type(listedActs) == "string" then listedActs else ""
	else
		for _, child in folder:GetChildren() do
			local digits = string.match(child.Name, "^Stop_(%d+)$")
			local number = if digits then tonumber(digits) else nil
			if number == nil or not child:IsA("BasePart") then
				continue
			end
			local what, seconds, yaw = child:GetAttribute("Do"), child:GetAttribute("Seconds"), child:GetAttribute("Yaw")
			local at = child.Position
			walker.known[number] = {
				point = string.format("%.2f,%.2f,%.2f", at.X, at.Y, at.Z),
				act = if type(what) == "string"
					then `{what}:{if type(seconds) == "number" then seconds else ""}:{if type(yaw) == "number" then yaw else ""}`
					else "",
			}
		end
		local order: { number } = {}
		for number in walker.known do
			table.insert(order, number)
		end
		table.sort(order)
		local pointList: { string }, actList: { string } = {}, {}
		for _, number in order do
			table.insert(pointList, walker.known[number].point)
			table.insert(actList, walker.known[number].act)
		end
		points, acts = table.concat(pointList, ";"), table.concat(actList, ";")
	end
	local source = points .. "|" .. acts
	if source == walker.source then
		return
	end
	walker.source = source
	local route = Townsfolk.plan(Townsfolk.parse(points, acts), walker.def.sleeper, walker.def.start)
	if route then
		walker.route = route
	elseif type(listed) == "string" and listed ~= "" then
		warn(`[StarPals] {folder:GetFullName()} has unreadable Points`)
	end
end

local function addRoute(instance: Instance)
	if walkers[instance] or not instance:IsDescendantOf(workspace) then
		return
	end
	local id = instance:GetAttribute("Walker")
	local def = if type(id) == "string" then Townsfolk.byId[id] else nil
	if def == nil then
		warn(`[StarPals] {instance:GetFullName()} has an unknown Walker: {tostring(id)}`)
		return
	end
	serial += 1
	walkers[instance] = {
		folder = instance,
		def = def,
		source = "",
		known = {},
		route = nil,
		rig = nil,
		building = false,
		failed = false,
		index = serial,
		phase = random:NextNumber(0, 10),
		distance = math.huge,
		skipped = 0,
		lag = 0,
		position = Vector3.zero,
		placed = false,
		wantedRise = 0,
		groundAt = 0,
		yaw = 0,
		gait = BotModel.gait(),
		wantedSlope = 0,
		wantedSide = 0,
		lean = CFrame.identity,
		asleep = false,
		helloUntil = 0,
		waveUntil = 0,
		quietUntil = 0,
		line = random:NextInteger(0, #def.lines - 1),
		signAct = "",
	}
end

local function removeRoute(instance: Instance)
	local walker = walkers[instance]
	if walker then
		walkers[instance] = nil
		hide(walker)
	end
end

-- Every frame ------------------------------------------------------------------------------------------

local function scan(now: number)
	calm = Motion.isReduced()
	local world = workspace:FindFirstChild("World")
	local solid: { Instance } = { workspace.Terrain }
	if world then
		table.insert(solid, world)
	end
	groundParams.FilterDescendantsInstances = solid

	local nearest: Walker? = nil
	for _, walker in walkers do
		readRoute(walker)
		local route = walker.route
		if route == nil then
			continue
		end
		local rig = walker.rig
		if rig == nil then
			walker.distance = (Townsfolk.sample(route, now).position - viewer).Magnitude
			if walker.distance < N.showRange and not walker.building and not walker.failed then
				show(walker)
			end
		elseif walker.distance > N.hideRange then
			hide(walker)
		elseif walker.distance < N.noticeRange and clock >= walker.quietUntil then
			if nearest == nil or walker.distance < nearest.distance then
				nearest = walker
			end
		end
	end
	if nearest and hasBody and bubbleOwner == nil and clock >= nextBubble then
		local rig = nearest.rig
		if rig then
			greet(nearest, rig)
		end
	end
end

-- Every how many frames this walker is worth an update.
local function rhythm(walker: Walker): number
	if walker.distance > N.leaveRange and not isWatched(walker.position) then
		return BEHIND_EVERY
	end
	return if walker.distance < NEAR then 1 elseif walker.distance < MIDDLE then 2 else 4
end

local function onFrame(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	frame += 1
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	hasBody = false
	if root and root:IsA("BasePart") then
		viewer = root.Position
		hasBody = true
	else
		local camera = workspace.CurrentCamera
		if camera then
			viewer = camera.CFrame.Position
		end
	end
	local now = serverTime()
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan(now)
	end
	for _, walker in walkers do
		local rig, route = walker.rig, walker.route
		if rig and route then
			walker.skipped += step
			walker.distance = (walker.position - viewer).Magnitude
			if (frame + walker.index) % rhythm(walker) == 0 then
				local elapsed = walker.skipped
				walker.skipped = 0
				update(walker, rig, route, now, elapsed)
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

-- Bodies that are standing in the world right now.
function TownsfolkController.getCount(): number
	local count = 0
	for _, walker in walkers do
		if walker.rig then
			count += 1
		end
	end
	return count
end

function TownsfolkController.start()
	if started then
		return
	end
	started = true
	CollectionService:GetInstanceAddedSignal(N.tag):Connect(addRoute)
	CollectionService:GetInstanceRemovedSignal(N.tag):Connect(removeRoute)
	for _, instance in CollectionService:GetTagged(N.tag) do
		addRoute(instance)
	end
	RunService.PreRender:Connect(Cost.wrap("Townsfolk", onFrame))
end

return TownsfolkController
