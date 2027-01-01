--!strict
-- The inhabitants who walk through Bubble Meadow, only on this client and only as decor: no Humanoid, no
-- collisions, no quests. Their timetable is Config/Townsfolk: the place is a pure function of the server clock,
-- so everybody sees the same walker at the same spot. A chat with this player only makes them late on this
-- client; they catch up on the way. Routes are Folders tagged "TownRoute", see the head of Config/Townsfolk.
-- Bodies exist only near the player; far ones move less often and lose their small face parts.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Townsfolk = require(Shared.Config.Townsfolk)

local AlienModels = require(script.Parent.Parent.Util.AlienModels)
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
local DETAIL_RANGE = 55 -- farther away cheeks, glints and teeth are hidden
local WAVE_SECONDS = 2.6
local BUBBLE_GAP = 2 -- seconds between the bubbles of two walkers
local GROUND_NEAR, GROUND_FAR = 0.12, 0.5 -- seconds between two looks at the ground
local MAX_LIFT = 12 -- studs between the route and the real ground
local HEAD_TURN = math.rad(70)
local ROBOT_REACH = 0.9 -- radians an arm that carries something points forward
local DEBUG_TIME = "SP_DebugTimeOffset" -- same Studio switch as in the ConditionService

local FONT = Font.new("rbxasset://fonts/families/FredokaOne.json")
local PAPER, INK = rgb(255, 250, 240), rgb(74, 62, 112)
local CREAM, DARK, PINK = rgb(206, 198, 180), rgb(44, 48, 54), rgb(196, 104, 52) -- bone, slate and orange of the outpost
local WOOD, LILAC, AQUA = rgb(128, 98, 70), rgb(92, 98, 104), rgb(74, 122, 118)
local GLOW = rgb(255, 196, 150) -- gold is reserved for things that can be used

local DETAILS: { [string]: boolean } = {
	Cheek = true, Lip = true, Tongue = true, Tooth = true, EyeGlint = true, EyeIris = true, Mouth = true,
	Medal = true, Bud = true, ScarfStripe = true, EarInner = true,
}
local SIGNS: { [string]: string } = { nap = "Zzz", play = "♪", chat = "..." }
-- Half the distance between the hands, in body heights.
local HANDS: { [string]: number } = { bean = 0.5, blob = 0.66, drop = 0.6, puff = 0.62 }

type Group = "body" | "head" | "sway" | "flap" | "foot" | "armLeft" | "armRight" | "prop" | "beat"
type Piece = {
	part: BasePart,
	offset: CFrame,
	size: Vector3,
	group: Group,
	hinge: Vector3,
	side: number,
	blinks: boolean,
	hidden: boolean, -- far away or not needed right now; hidden pieces are not moved
}
type Rig = {
	model: Model,
	pieces: { Piece },
	details: { Piece },
	line: { Piece }, -- fishing line, only while fishing
	lamp: { Piece }, -- the lantern everybody carries at night
	height: number,
	lift: number,
	isRobot: boolean,
	hasArm: boolean,
	bothHands: boolean, -- carries it with the left arm too
	drops: ParticleEmitter?,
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
	rise: number, -- real ground minus the height of the route
	wantedRise: number,
	groundAt: number,
	yaw: number,
	headYaw: number,
	pace: number, -- 0 = stands, 1 = walks
	idle: CFrame,
	swing: CFrame,
	asleep: boolean,
	-- talking
	helloUntil: number,
	waveUntil: number,
	quietUntil: number,
	line: number,
	-- face and things that are switched
	blinkAt: number,
	closed: boolean,
	detailed: boolean,
	fishing: boolean,
	lit: boolean,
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
local night = false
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

type Shape = "egg" | "stick" | "neon" | "box"
type Add = (name: string, shape: Shape, size: Vector3, frame: CFrame, color: Color3, group: Group, hinge: Vector3?) -> Piece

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
		elseif shape == "box" then
			part = Fx.ball(name, 1, color, material)
			part.Shape = Enum.PartType.Block
			part.Size = size
		else
			part = Fx.egg(name, size, color, material)
		end
		part.Parent = model
		local at = hinge or offset.Position
		local piece: Piece = {
			part = part,
			offset = offset,
			size = part.Size,
			group = group,
			hinge = at,
			side = if at.X < 0 then -1 else 1,
			blinks = false,
			hidden = false,
		}
		table.insert(pieces, piece)
		return piece
	end
end

-- A thin stick from a to b.
local function bar(add: Add, name: string, a: Vector3, b: Vector3, thick: number, color: Color3, group: Group, hinge: Vector3): Piece
	local delta = b - a
	local up = if math.abs(delta.Unit.Y) > 0.95 then Vector3.zAxis else Vector3.yAxis
	local frame = CFrame.lookAt((a + b) / 2, b, up) * CFrame.Angles(math.pi / 2, 0, 0)
	return add(name, "stick", V(thick, delta.Magnitude, thick), frame, color, group, hinge)
end

-- A coloured capsule on two feet with a screen for a face. Written for a height of 6, k = studs per unit.
local function addRobot(add: Add, look: Townsfolk.RobotLook, k: number)
	local shell, trim, light = look.shell, look.trim, look.light
	local function put(name: string, shape: Shape, size: Vector3, at: Vector3, color: Color3, group: Group, hinge: Vector3?, turn: CFrame?): Piece
		return add(name, shape, size * k, CFrame.new(at * k) * (turn or CFrame.identity), color, group, if hinge then hinge * k else nil)
	end
	local lying = CFrame.Angles(math.pi / 2, 0, 0) -- a stick along Z
	local sideways = CFrame.Angles(0, 0, math.pi / 2) -- a stick along X

	put("Body", "stick", V(2.5, 1.8, 2.5), V(0, 1.75, 0), shell, "body").part.CastShadow = true
	put("Hip", "egg", V(2.5, 1.2, 2.5), V(0, 0.88, 0), shell, "body")
	put("Shoulders", "egg", V(2.5, 1.2, 2.5), V(0, 2.62, 0), shell, "body")
	put("Belt", "stick", V(2.64, 0.36, 2.64), V(0, 1.3, 0), trim, "body")
	put("Heart", "neon", V(0.5, 0.5, 0.24), V(0.5, 2.25, -1.14), light, "body")
	put("Neck", "stick", V(1, 0.6, 1), V(0, 3.2, 0), trim, "body")

	-- The face lies flat on a round television and bulges on the other heads.
	local flat = look.head == "tv"
	local face = if flat then -1.24 else -1.4
	if look.head == "tv" then
		put("Head", "stick", V(2.7, 1.9, 2.7), V(0, 4.3, 0), shell, "head", nil, lying)
		put("HeadBack", "egg", V(2.7, 2.7, 1.3), V(0, 4.3, 0.92), shell, "head")
		put("Frame", "stick", V(2.9, 0.42, 2.9), V(0, 4.3, -0.92), trim, "head", nil, lying)
		put("Screen", "stick", V(2.3, 0.3, 2.3), V(0, 4.3, -1.06), DARK, "head", nil, lying)
	elseif look.head == "bucket" then
		put("Head", "stick", V(2.5, 1.9, 2.5), V(0, 4.25, 0), shell, "head")
		put("Brim", "stick", V(3, 0.3, 3), V(0, 5.2, 0), trim, "head")
		put("Hat", "egg", V(2.3, 1.5, 2.3), V(0, 5.35, 0), trim, "head")
		put("Screen", "egg", V(2.2, 1.5, 0.7), V(0, 4.2, -1.05), DARK, "head")
	else
		put("Head", "stick", V(2.7, 0.9, 2.7), V(0, 3.75, 0), trim, "head")
		put("Dome", "egg", V(2.7, 2.7, 2.7), V(0, 4.2, 0), shell, "head")
		put("Screen", "egg", V(2.2, 1.5, 0.7), V(0, 4.25, -1.08), DARK, "head")
	end
	put("Smile", "neon", V(0.44, 0.14, 0.12), V(0, 3.86, face), light, "head")
	for _, side in { -1, 1 } do
		put("Eye", "neon", V(0.42, 0.62, 0.2), V(0.5 * side, 4.36, face), light, "head").blinks = true
		put("SmileEnd", "neon", V(0.3, 0.13, 0.12), V(0.27 * side, 3.94, face), light, "head", nil, CFrame.Angles(0, 0, 0.6 * side))
		put("Cheek", "egg", V(0.36, 0.22, 0.1), V(0.76 * side, 3.98, if flat then face else face + 0.1), PINK, "head")
		put("Foot", "egg", V(0.95, 0.62, 1.4), V(0.62 * side, 0.31, -0.16), trim, "foot")
		local shoulder = V(1.32 * side, 2.7, -0.05)
		local arm: Group = if side < 0 then "armLeft" else "armRight"
		put("Limb", "egg", V(0.52, 1.35, 0.52), V(1.5 * side, 2.1, -0.12), trim, arm, shoulder, CFrame.Angles(0, 0, 0.25 * side))
		put("Hand", "egg", V(0.62, 0.62, 0.62), V(1.66 * side, 1.5, -0.16), shell, arm, shoulder)
		if look.ears == "bolts" then
			put("Bolt", "stick", V(1, 0.5, 1), V(1.45 * side, 4.25, 0), trim, "head", nil, sideways)
			put("BoltLight", "neon", V(0.3, 0.5, 0.5), V(1.72 * side, 4.25, 0), light, "head")
		elseif look.ears == "bunny" then
			local tilt = CFrame.Angles(0, 0, -0.2 * side)
			put("LongEar", "egg", V(0.62, 1.6, 0.4), V(0.68 * side, 6.4, 0), shell, "head", nil, tilt)
			put("EarInner", "egg", V(0.34, 1.05, 0.3), V(0.68 * side, 6.38, -0.1), CREAM, "head", nil, tilt)
		end
	end
	if look.ears == "antenna" then
		put("Antenna", "stick", V(0.2, 1, 0.2), V(0.5, 5.95, 0), trim, "head", nil, CFrame.Angles(0, 0, -0.2))
		put("AntennaBall", "neon", V(0.5, 0.5, 0.5), V(0.6, 6.5, 0), light, "head")
	end
end

-- The thing that tells their job. `hand` = right hand, u = studs per body height.
local function addProp(add: Add, rig: { drops: ParticleEmitter?, line: { Piece } }, prop: Townsfolk.Prop, hand: Vector3, u: number)
	local function egg(name: string, size: Vector3, at: Vector3, color: Color3, group: Group?): Piece
		return add(name, "egg", size * u, CFrame.new(at), color, group or "prop", hand)
	end
	if prop == "can" then
		local metal = rgb(150, 156, 154)
		egg("Can", V(0.36, 0.33, 0.36), hand, metal)
		add("CanRim", "stick", V(0.27, 0.08, 0.27) * u, CFrame.new(hand + V(0, 0.15, 0) * u), CREAM, "prop", hand)
		bar(add, "CanHandle", hand + V(0, 0.18, 0.08) * u, hand + V(0, -0.02, 0.26) * u, 0.07 * u, CREAM, "prop", hand)
		bar(add, "CanSpout", hand + V(0, -0.04, -0.12) * u, hand + V(0, 0.18, -0.4) * u, 0.09 * u, metal, "prop", hand)
		local rose = add("CanRose", "egg", V(0.2, 0.12, 0.2) * u, CFrame.new(hand + V(0, 0.19, -0.42) * u) * CFrame.Angles(-0.95, 0, 0), CREAM, "prop", hand)
		local drops = Fx.emitter("Water", rose.part, {
			texture = nil,
			size = 0.3,
			lifetime = 0.7,
			speed = 2,
			gravity = 18,
			glow = 0.4,
			fade = 0.1,
		})
		drops.Color = ColorSequence.new(rgb(150, 220, 255))
		rig.drops = drops
	elseif prop == "balloon" then
		for index, spec in { { at = V(0.1, 1.5, 0.05), color = PINK }, { at = V(0.42, 1.2, 0.2), color = AQUA } } do
			local center = hand + spec.at * u
			local size = if index == 1 then V(0.56, 0.66, 0.56) else V(0.44, 0.52, 0.44)
			bar(add, "String", hand, center - V(0, size.Y / 2, 0) * u, 0.06, CREAM, "prop", hand)
			egg("Knot", V(0.09, 0.07, 0.09), center - V(0, size.Y / 2, 0) * u, spec.color)
			egg("Balloon", size, center, spec.color)
			egg("Shine", V(0.12, 0.17, 0.08), center + V(-0.13, 0.13, -0.2) * u * (size.X / 0.56), CREAM)
		end
	elseif prop == "rod" then
		-- Leans out over the water; pose() tips it back over the shoulder on the way.
		local tip = hand + V(0, 0.72, -0.95) * u
		bar(add, "Rod", hand + V(0, -0.14, 0.18) * u, tip, 0.07 * u, WOOD, "prop", hand)
		egg("Reel", V(0.17, 0.17, 0.17), hand + V(0, 0.12, -0.12) * u, PINK)
		table.insert(rig.line, bar(add, "Line", tip, tip - V(0, 0.95, 0) * u, 0.06, CREAM, "prop", hand))
		table.insert(rig.line, egg("Bobber", V(0.2, 0.2, 0.2), tip - V(0, 1, 0) * u, rgb(255, 122, 120)))
		table.insert(rig.line, egg("BobberTop", V(0.12, 0.12, 0.12), tip - V(0, 0.91, 0) * u, CREAM))
	elseif prop == "basket" then
		local low = hand - V(0, 0.08, 0) * u
		add("Basket", "stick", V(0.4, 0.2, 0.4) * u, CFrame.new(low), WOOD, "prop", hand)
		add("BasketRim", "stick", V(0.47, 0.07, 0.47) * u, CFrame.new(low + V(0, 0.1, 0) * u), rgb(214, 168, 136), "prop", hand)
		local left, right, top = low + V(0, 0.1, 0.2) * u, low + V(0, 0.1, -0.2) * u, low + V(0, 0.4, 0) * u
		bar(add, "Handle", left, top, 0.05 * u, WOOD, "prop", hand)
		bar(add, "Handle", right, top, 0.05 * u, WOOD, "prop", hand)
		egg("Berry", V(0.19, 0.19, 0.19), low + V(-0.08, 0.15, -0.05) * u, rgb(226, 84, 130))
		egg("Berry", V(0.17, 0.17, 0.17), low + V(0.09, 0.15, -0.07) * u, LILAC)
		egg("Bun", V(0.24, 0.17, 0.2), low + V(0.02, 0.15, 0.09) * u, rgb(255, 214, 170))
	elseif prop == "drum" then
		-- Low in front of the belly, so that the face stays free.
		local center = V(0, 0.17, -0.82) * u
		add("Drum", "stick", V(0.5, 0.24, 0.5) * u, CFrame.new(center), AQUA, "body")
		add("DrumTop", "stick", V(0.54, 0.05, 0.54) * u, CFrame.new(center + V(0, 0.12, 0) * u), CREAM, "body")
		add("DrumRim", "stick", V(0.54, 0.05, 0.54) * u, CFrame.new(center - V(0, 0.11, 0) * u), LILAC, "body")
		for _, side in { -1, 1 } do
			local grip, tip = V(0.44 * side, 0.36, -0.55) * u, V(0.13 * side, 0.36, -0.82) * u
			bar(add, "Drumstick", grip, tip, 0.05 * u, WOOD, "beat", grip)
			add("DrumstickTip", "egg", V(0.11, 0.11, 0.11) * u, CFrame.new(tip), CREAM, "beat", grip)
		end
	elseif prop == "kite" then
		local center = hand + V(0.3, 1.9, 0.75) * u
		bar(add, "String", hand, center, 0.06, CREAM, "prop", hand)
		local sail = CFrame.new(center) * CFrame.Angles(0.35, 0, 0)
		add("Kite", "box", V(0.6, 0.6, 0.06) * u, sail * CFrame.Angles(0, 0, math.pi / 4), rgb(255, 146, 120), "prop", hand)
		add("KiteStripe", "box", V(0.08, 0.84, 0.08) * u, sail, CREAM, "prop", hand)
		add("KiteStripe", "box", V(0.84, 0.08, 0.08) * u, sail, CREAM, "prop", hand)
		for index = 1, 4 do
			local color = if index % 2 == 0 then LILAC else PINK
			egg("KiteTail", V(0.19, 0.11, 0.08), center + V(math.sin(index * 1.6) * 0.07, -0.38 - index * 0.16, 0.12 + index * 0.07) * u, color)
		end
	elseif prop == "parcel" then
		local center = V(0, 0.36, -0.42) * u
		add("Parcel", "box", V(0.42, 0.32, 0.32) * u, CFrame.new(center), rgb(112, 116, 86), "body")
		add("Ribbon", "box", V(0.08, 0.335, 0.335) * u, CFrame.new(center), LILAC, "body")
		add("Ribbon", "box", V(0.435, 0.335, 0.08) * u, CFrame.new(center), LILAC, "body")
	elseif prop == "broom" then
		local foot, top = V(hand.X, 0.2 * u, hand.Z - 0.08 * u), V(hand.X, 1.05 * u, hand.Z + 0.1 * u)
		bar(add, "Broom", foot, top, 0.07 * u, WOOD, "prop", hand)
		egg("Bristles", V(0.42, 0.3, 0.2), V(foot.X, 0.13 * u, foot.Z), rgb(255, 206, 150))
		egg("BroomBand", V(0.24, 0.1, 0.17), V(foot.X, 0.27 * u, foot.Z), rgb(255, 122, 120))
	elseif prop == "lantern" then
		local top = V(hand.X, 1.25 * u, hand.Z)
		local hook = top + V(0, 0.02, -0.34) * u
		bar(add, "Pole", V(hand.X, 0.06 * u, hand.Z), top, 0.07 * u, WOOD, "prop", hand)
		bar(add, "Hook", top, hook, 0.06 * u, WOOD, "prop", hand)
		add("LanternCap", "stick", V(0.24, 0.06, 0.24) * u, CFrame.new(hook - V(0, 0.1, 0) * u), DARK, "prop", hand)
		add("LanternGlow", "neon", V(0.25, 0.3, 0.25) * u, CFrame.new(hook - V(0, 0.25, 0) * u), GLOW, "prop", hand)
		add("LanternBase", "stick", V(0.2, 0.06, 0.2) * u, CFrame.new(hook - V(0, 0.4, 0) * u), DARK, "prop", hand)
	end
end

local function rounded(parent: Instance, radius: UDim)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = radius
	corner.Parent = parent
end

-- A little text over the head: asleep, music, chatter.
local function newSign(head: Attachment): (BillboardGui, TextLabel)
	local gui = Instance.new("BillboardGui")
	gui.Name = "Sign"
	gui.Adornee = head
	gui.Size = UDim2.fromOffset(60, 30)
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

local function setHidden(piece: Piece, hidden: boolean)
	piece.hidden = hidden
	piece.part.LocalTransparencyModifier = if hidden then 1 else 0
end

local function setAllHidden(list: { Piece }, hidden: boolean)
	for _, piece in list do
		setHidden(piece, hidden)
	end
end

-- May yield once (alien builder). Not parented yet.
local function buildRig(def: Townsfolk.WalkerDef): Rig
	local model: Model
	local pieces: { Piece }, details: { Piece } = {}, {}
	local height, lift, top = 3.4, 0, 3.6
	local reach, unit = 1.6, 3.4 -- hand and size of the prop
	local hasArm = false
	local alien, robot = def.alien, def.robot
	if alien then
		local built = AlienModels.build(alien, {})
		model = built.model
		height, lift, top = alien.scale, built.lift, built.size.Y
		reach, unit = (HANDS[alien.body] or 0.6) * height, height
		local pivot = model:GetPivot()
		for _, item in model:GetDescendants() do
			if item:IsA("Light") or item:IsA("ParticleEmitter") then
				item:Destroy()
			elseif item:IsA("BasePart") then
				item.CastShadow = item.Name == "Body"
				local role = item:GetAttribute("Role")
				local hinge = item:GetAttribute("Hinge")
				local offset = pivot:ToObjectSpace(item.CFrame)
				local at = if typeof(hinge) == "Vector3" then hinge else offset.Position
				local group: Group = "body"
				if item.Name == "Arm" then
					group = if at.X < 0 then "armLeft" else "armRight"
					hasArm = true
				elseif item.Name == "Foot" then
					group = "foot"
				elseif role == "flap" then
					group = "flap"
				elseif role ~= nil and role ~= "eye" then
					group = "sway"
				end
				local piece: Piece = {
					part = item,
					offset = offset,
					size = item.Size,
					group = group,
					hinge = at,
					side = if at.X < 0 then -1 else 1,
					blinks = role == "eye",
					hidden = false,
				}
				table.insert(pieces, piece)
				if DETAILS[item.Name] then
					table.insert(details, piece)
				end
			end
		end
	else
		model = Instance.new("Model")
	end
	local add = adder(model, pieces)
	if alien == nil and robot then
		height = robot.height
		top = height * (if robot.ears == "bunny" then 1.2 elseif robot.ears == "antenna" then 1.13 else 0.95)
		reach, unit = 0.277 * height, height * 0.8
		hasArm = true
		local bot, neck = BotModel.build(model, height, robot.trim)
		for _, item in bot or {} do
			table.insert(pieces, {
				part = item.part, offset = item.offset, size = item.part.Size, group = if item.head then "head" else "body",
				hinge = if item.head then neck else item.offset.Position, side = 1, blinks = false, hidden = false,
			})
		end
		if bot == nil then
			addRobot(add, robot, height / 6)
		end
	end
	model.Name = "Townsfolk_" .. def.id

	-- Feet are at 0 for the props; the pivot of an alien sits `lift` above its feet.
	local extra: { drops: ParticleEmitter?, line: { Piece } } = { drops = nil, line = {} }
	local handY = (if alien then 0.29 else 0.325) * height
	local handZ = (if alien then -0.24 else -0.2) * height
	local first = #pieces + 1
	local isBeast = model:GetAttribute("Beast") ~= nil -- four legs and no hands: carries nothing
	if not isBeast then
		addProp(add, extra, def.prop, V(reach, handY, handZ), unit)
	end

	local lamp: { Piece } = {}
	if def.prop ~= "lantern" and not isBeast then
		local hand = V(-reach, handY, handZ)
		local function hang(name: string, shape: Shape, size: Vector3, down: number, color: Color3)
			table.insert(lamp, add(name, shape, size * unit, CFrame.new(hand - V(0, down * unit, 0)), color, "sway", hand))
		end
		hang("LampCap", "stick", V(0.2, 0.05, 0.2), 0.02, DARK)
		hang("LampGlow", "neon", V(0.21, 0.24, 0.21), 0.14, GLOW)
		hang("LampBase", "stick", V(0.17, 0.05, 0.17), 0.26, DARK)
	end

	local carrier = add("HeadPoint", "box", V(0.2, 0.2, 0.2), CFrame.new(0, top + 0.3, 0), CREAM, "body")
	carrier.part.Transparency = 1
	if lift ~= 0 then
		for index = first, #pieces do
			local piece = pieces[index]
			piece.offset = CFrame.new(0, -lift, 0) * piece.offset
			piece.hinge -= V(0, lift, 0)
		end
	end
	local head = Instance.new("Attachment")
	head.Name = "Head"
	head.Parent = carrier.part
	local sign, signText = newSign(head)
	sign.Parent = carrier.part

	setAllHidden(extra.line, true)
	setAllHidden(lamp, true)
	return {
		model = model,
		pieces = pieces,
		details = details,
		line = extra.line,
		lamp = lamp,
		height = height,
		lift = lift,
		isRobot = alien == nil,
		hasArm = hasArm,
		bothHands = def.prop == "parcel",
		drops = extra.drops,
		head = head,
		sign = sign,
		signText = signText,
	}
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
	AudioController.play("world.talk", { speed = math.clamp(4.6 / rig.height, 0.8, 1.5), volume = 0.8 })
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
		speak(walker, rig, def.sleepLine or "Zzz...")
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

-- Keeps `wantedRise` up to date. Nothing below (not streamed in yet): the height of the route counts.
local function lookAtGround(walker: Walker, at: Vector3)
	if clock < walker.groundAt then
		return
	end
	walker.groundAt = clock + (if walker.distance < 60 then GROUND_NEAR else GROUND_FAR)
	local from = at + V(0, walker.wantedRise + 4, 0)
	local hit = workspace:Raycast(from, V(0, -11, 0), groundParams)
	if hit == nil then
		-- The route may run below a hill between two corners.
		hit = workspace:Raycast(at + V(0, MAX_LIFT, 0), V(0, -2 * MAX_LIFT, 0), groundParams)
	end
	walker.wantedRise = if hit then math.clamp(hit.Position.Y - at.Y, -MAX_LIFT, MAX_LIFT) else 0
end

-- What they do: offset of the body, turn of the prop around the hand, squash. t and into in seconds.
local function pose(act: string?, prop: Townsfolk.Prop, t: number, into: number): (CFrame, CFrame, number)
	if act == "dance" then
		local beat = math.abs(math.sin(t * 5))
		return CFrame.new(0, beat * 0.45, 0) * CFrame.Angles(0, math.sin(t * 2.5) * 0.6, math.sin(t * 5) * 0.1),
			CFrame.Angles(math.sin(t * 5) * 0.12, 0, math.sin(t * 2.5) * 0.15),
			0.95 + beat * 0.08
	elseif act == "water" and prop == "can" then
		local pour = math.clamp(math.sin(into * 0.9) * 1.8 + 0.3, 0, 1)
		return CFrame.Angles(-0.05 * pour, math.sin(t * 0.45) * 0.25, 0), CFrame.Angles(-0.6 * pour, 0, 0), 1
	elseif act == "sweep" then
		local stroke = math.sin(t * 3.2)
		return CFrame.Angles(0, stroke * 0.22, 0), CFrame.Angles(0, stroke * 0.3, stroke * 0.28), 1
	elseif act == "fish" then
		-- Now and then something pulls.
		local cycle = into % 7
		local tug = if cycle > 5 and cycle < 6 then math.sin((cycle - 5) * math.pi * 5) * (6 - cycle) else 0
		return CFrame.Angles(math.abs(tug) * 0.12, 0, math.sin(t * 0.8) * 0.03), CFrame.Angles(-0.12 * tug, 0, 0), 1 + math.sin(t * 1.1) * 0.015
	elseif act == "nap" then
		return CFrame.Angles(0.1, 0, math.sin(t * 0.65) * 0.06), CFrame.identity, 1 + math.sin(t * 1.3) * 0.04
	elseif act == "look" or act == "water" then
		return CFrame.Angles(0.06, math.sin(t * 0.7) * 0.5, 0), CFrame.identity, 1
	elseif act == "chat" then
		return CFrame.new(0, math.max(0, math.sin(t * 2.6)) * 0.18, 0) * CFrame.Angles(math.sin(t * 5.2) * 0.05, math.sin(t * 0.9) * 0.2, 0), CFrame.identity, 1
	elseif act == "play" then
		local beat = math.abs(math.sin(t * 4))
		local sail = if prop == "kite" then CFrame.Angles(math.sin(t * 1.1) * 0.2, 0, math.sin(t * 1.7) * 0.35) else CFrame.Angles(0, 0, math.sin(t * 4) * 0.12)
		return CFrame.new(0, beat * 0.16, 0) * CFrame.Angles(0, 0, math.sin(t * 4) * 0.07), sail, 0.98 + beat * 0.03
	end
	return CFrame.identity, CFrame.identity, 1 + math.sin(t * 1.6) * 0.012
end

-- How the prop is carried while they walk or just stand.
local function carry(prop: Townsfolk.Prop, t: number, pace: number): CFrame
	if prop == "rod" then
		return CFrame.Angles(1 + math.sin(t * 5) * 0.03 * pace, 0, 0) -- over the shoulder
	elseif prop == "balloon" then
		return CFrame.Angles(0.22 * pace + math.sin(t * 1.3) * 0.06, 0, math.sin(t * 1.7) * 0.09)
	elseif prop == "kite" then
		return CFrame.Angles(0.15 * pace + math.sin(t * 1.1) * 0.08, 0, math.sin(t * 1.5) * 0.14)
	end
	return CFrame.Angles(math.sin(t * 5) * 0.07 * pace, 0, 0)
end

local function setBlink(walker: Walker, rig: Rig, closed: boolean)
	if walker.closed == closed then
		return
	end
	walker.closed = closed
	for _, piece in rig.pieces do
		if piece.blinks then
			piece.part.Size = if closed then piece.size * V(1, 0.13, 1) else piece.size
		end
	end
end

-- Everything that is switched on or off and not moved.
local function updateFace(walker: Walker, rig: Rig, act: string?)
	local detailed = walker.distance < DETAIL_RANGE
	if walker.detailed ~= detailed then
		walker.detailed = detailed
		setAllHidden(rig.details, not detailed)
	end
	local fishing = act == "fish"
	if walker.fishing ~= fishing then
		walker.fishing = fishing
		setAllHidden(rig.line, not fishing)
	end
	local lit = night and not walker.asleep
	if walker.lit ~= lit then
		walker.lit = lit
		setAllHidden(rig.lamp, not lit)
	end
	local text = if act and bubbleOwner ~= walker then SIGNS[act] or "" else ""
	if walker.signAct ~= text then
		walker.signAct = text
		rig.signText.Text = text
		rig.sign.Enabled = text ~= ""
	end
	if walker.asleep then
		setBlink(walker, rig, true)
		walker.blinkAt = clock + 0.4
	elseif clock >= walker.blinkAt then
		setBlink(walker, rig, not walker.closed and detailed)
		walker.blinkAt = clock + (if walker.closed then 0.13 else random:NextNumber(2, 5))
	end
end

local function draw(walker: Walker, rig: Rig, act: string?, into: number, waving: boolean, breath: number)
	local t = clock + walker.phase
	local pace = walker.pace
	local squash = breath
	local root = CFrame.new(walker.position) * CFrame.Angles(0, walker.yaw, 0) * walker.idle * CFrame.new(0, rig.lift, 0)
	local arm = waving and rig.hasArm and not walker.lit
	if waving and not arm then
		root *= CFrame.Angles(0, 0, if calm then 0.12 else math.sin(t * 9) * 0.14)
	end
	local head = if rig.isRobot then root * CFrame.Angles(0, walker.headYaw, 0) else root
	local stretch = V(2 - squash, squash, 2 - squash)
	local step = if calm then 0 else math.sin(t * 5) * pace
	local sway = if calm then CFrame.identity else CFrame.Angles(math.sin(t * 2.3) * 0.07, 0, math.sin(t * 2.9) * 0.08)
	local beating = act == "play" and not waving and not calm

	for _, piece in rig.pieces do
		if piece.hidden then
			continue
		end
		local offset, group = piece.offset, piece.group
		local turn: CFrame? = nil
		if group == "sway" then
			turn = sway
		elseif group == "prop" then
			turn = walker.swing
		elseif group == "foot" then
			-- One foot forward and up, the other one back.
			local swing = step * piece.side
			local up = if calm then 0 else math.max(0, math.cos(t * 5) * piece.side) * pace
			offset = CFrame.new(0, up * 0.07 * rig.height, -swing * 0.1 * rig.height) * offset
		elseif group == "armLeft" then
			if arm then
				turn = CFrame.Angles(0, 0, -2 - (if calm then 0 else math.sin(t * 12) * 0.45))
			elseif rig.isRobot and (rig.bothHands or walker.lit) then
				turn = CFrame.Angles(ROBOT_REACH, 0, 0)
			else
				turn = CFrame.Angles(step * 0.5, 0, 0)
			end
		elseif group == "armRight" and rig.isRobot then
			turn = CFrame.Angles(ROBOT_REACH, 0, 0)
		elseif group == "flap" then
			turn = CFrame.Angles(0, if calm then 0 else piece.side * math.sin(t * 9) * 0.45, 0)
		elseif group == "beat" and beating then
			turn = CFrame.Angles(math.max(0, math.sin(t * 8 + (if piece.side < 0 then math.pi else 0))) * 0.55, 0, 0)
		end
		if turn then
			offset = CFrame.new(piece.hinge) * turn * CFrame.new(-piece.hinge) * offset
		end
		if piece.blinks and walker.closed then
			offset = offset.Rotation + V(offset.X, piece.hinge.Y + (offset.Y - piece.hinge.Y) * 0.13, offset.Z)
		end
		table.insert(moveParts, piece.part)
		table.insert(moveFrames, (if group == "head" then head else root) * (offset.Rotation + offset.Position * stretch))
	end

	if rig.drops then
		local pouring = act == "water" and not calm and not waving and walker.distance < 70 and math.sin(into * 0.9) > 0
		rig.drops.Rate = if pouring then 9 else 0
	end
end

local function update(walker: Walker, rig: Rig, route: Townsfolk.Route, now: number, deltaTime: number)
	local held = clock < walker.helloUntil and not walker.asleep
	walker.lag = Townsfolk.nextLag(walker.lag, deltaTime, held)
	local plan = Townsfolk.sample(route, now - walker.lag)
	local act: string? = plan.act
	walker.asleep = act == "nap"
	local waving = clock < walker.waveUntil and not walker.asleep
	local moving = plan.moving and not held

	-- Place. The way is made of straight lines, a short memory rounds its corners.
	lookAtGround(walker, plan.position)
	if walker.placed then
		walker.rise += (walker.wantedRise - walker.rise) * (1 - math.exp(-9 * deltaTime))
	else
		walker.rise = walker.wantedRise
	end
	local target = plan.position + V(0, walker.rise, 0)
	if walker.placed and (target - walker.position).Magnitude < 12 then
		walker.position = walker.position:Lerp(target, 1 - math.exp(-10 * deltaTime))
	else
		walker.position = target
	end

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
	walker.headYaw += (wantedHead - walker.headYaw) * (1 - math.exp(-6 * deltaTime))
	walker.pace += ((if moving then 1 else 0) - walker.pace) * (1 - math.exp(-8 * deltaTime))

	-- Pose.
	local t = clock + walker.phase
	local prop = walker.def.prop
	local busy: string? = if held or waving then nil else act
	local idle, swing, breath = CFrame.identity, CFrame.identity, 1
	if not calm then
		idle, swing, breath = pose(busy, prop, t, plan.actTime)
		local alien = walker.def.alien
		if busy == nil then
			idle = Motion.offset(if alien then alien.motion else "waddle", t, 0.35 + 0.75 * walker.pace)
		elseif alien and (alien.motion == "float" or alien.motion == "hover") then
			idle = Motion.offset(alien.motion, t, 0.8) * idle -- never touches the ground
		end
	end
	if busy ~= "fish" and busy ~= "water" and busy ~= "sweep" and not (busy == "play" and prop == "kite") then
		swing *= carry(prop, if calm then 0 else t, if calm then 0 else walker.pace)
	end
	local ease = if walker.placed then 1 - math.exp(-12 * deltaTime) else 1
	walker.idle = walker.idle:Lerp(idle, ease)
	walker.swing = walker.swing:Lerp(swing, ease)
	walker.placed = true

	updateFace(walker, rig, busy)
	draw(walker, rig, busy, plan.actTime, waving, breath)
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
		local rig = result :: Rig
		local route = walker.route
		if walkers[walker.folder] ~= walker or walker.rig ~= nil or route == nil then -- gone meanwhile
			rig.model:Destroy()
			return
		end
		walker.lag, walker.rise, walker.wantedRise = 0, 0, 0
		walker.groundAt, walker.skipped = 0, 0
		walker.pace, walker.headYaw = 0, 0
		walker.placed, walker.asleep = false, false
		walker.helloUntil, walker.waveUntil = 0, 0
		walker.quietUntil = clock + 1
		walker.closed, walker.detailed, walker.fishing, walker.lit = false, true, false, false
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
		rise = 0,
		wantedRise = 0,
		groundAt = 0,
		yaw = 0,
		headYaw = 0,
		pace = 0,
		idle = CFrame.identity,
		swing = CFrame.identity,
		asleep = false,
		helloUntil = 0,
		waveUntil = 0,
		quietUntil = 0,
		line = random:NextInteger(0, #def.lines - 1),
		blinkAt = 0,
		closed = false,
		detailed = true,
		fishing = false,
		lit = false,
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
	night = Townsfolk.isNight(now)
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
