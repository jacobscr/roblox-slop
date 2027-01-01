--!strict
-- The body of every robot that is somebody: residents, townsfolk and the crew of the visitor rocket.
-- Templates: StarPals.Assets.Bots.<kind>, put there by world/pompom_meadow (docs/integration/robots.md). Without the kind
-- the old service robot StarPals.Assets.Bot stands in, without that one there is no body.
-- draw() only fills the lists for BulkMoveTo. All points are studs in the space of the model: feet at 0, front is -Z.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Robots = require(ReplicatedStorage.StarPals.Shared.Config.Robots)
local Fx = require(script.Parent.Fx)

export type Group = "body" | "head" | "legL" | "legR" | "wheel"
export type Drive = "legs" | "wheel" | "tracks"
export type Piece = { part: MeshPart, offset: CFrame, group: Group }
export type Bot = {
	pieces: { Piece },
	height: number,
	top: Vector3, -- bubbles and signs hang above it
	drive: Drive,
	neck: Vector3, hipL: Vector3, hipR: Vector3, axle: Vector3,
	spread: number, -- studs from the middle to each foot, the legs stand further out than the hips
	tool: ParticleEmitter?, -- water of a gardener, sparks of a mechanic
	frames: { [Group]: CFrame }, -- of this draw
}
-- How somebody moves right now. The owner changes it, draw() reads it.
export type Gait = {
	distance: number, -- studs walked so far, turns wheels and swings legs
	pace: number, -- 0 = stands, 1 = walks
	slope: number, -- studs up per stud ahead
	side: number, -- studs up per stud to the right: one leg stands higher than the other
	head: number, -- yaw, radians
}

local STRIDE = 0.84 -- studs a foot is on the ground, per stud of leg
local STEP_HEIGHT = 0.1 -- of the leg
local TURN_WALK = 0.9 -- studs of walking per radian on the spot
local MAX_SLOPE = 0.6
local SOLE = { across = 0.15, along = 0.24 } -- studs a level sole is lifted per stud of slope, so that its uphill edge does not sink in

local SPREAD: { [string]: number } = { surveyor = 0.98, gardener = 1.12, mechanic = 0.95, trader = 0.76, marshal = 0.58, warden = 1.3 } -- feet in tools/model/robots.py

-- The stand-in, before there were eight of them.
local OLD_HEIGHT = 6.5
local OLD_NECK = Vector3.new(0.15, 4.1, 0.1)

local GROUPS: { [string]: Group } = { metal_head = "head", glow_head = "head", leg_l = "legL", leg_r = "legR", wheel = "wheel", Head = "head", HeadEye = "head" }

local BotModel = {}

-- Pieces parented to `model`. nil = no template in the place.
function BotModel.build(model: Model, look: Robots.Look): Bot?
	local assets = ReplicatedStorage.StarPals:FindFirstChild("Assets")
	local bots = assets and assets:FindFirstChild("Bots")
	local own = bots and bots:FindFirstChild(look.kind)
	local template = own or (assets and assets:FindFirstChild("Bot"))
	if template == nil then
		return nil
	end
	local full = (if own then own:GetAttribute("Height") else nil) or OLD_HEIGHT
	local k = look.height / full
	local function point(name: string): Vector3?
		local value = if own then own:GetAttribute(name) else nil
		return if typeof(value) == "Vector3" then value * k else nil
	end

	local paint = look.paint:Lerp(Robots.worn, look.wear * 0.5)
	local pieces: { Piece } = {}
	local has: { [Group]: boolean } = {}
	local body: MeshPart? = nil
	for _, source in template:GetChildren() do
		if not source:IsA("MeshPart") then
			continue
		end
		local part = source:Clone()
		local group = GROUPS[part.Name] or "body" :: Group
		part.Size = source.Size * k
		part.PivotOffset = CFrame.new(source.PivotOffset.Position * k)
		part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery = true, false, false, false
		local glows = source.Material == Enum.Material.Neon
		part.CastShadow = not glows and group ~= "head"
		if glows then
			part.Color = look.light
		elseif part.Name == "paint" then
			part.Color = paint
		elseif own == nil then
			part.Color = Color3.new(1, 1, 1):Lerp(paint, 0.35) -- its paint is in the mesh
		end
		part.Parent = model
		has[group] = true
		if group == "body" and body == nil then
			body = part
		end
		table.insert(pieces, { part = part, offset = CFrame.new(-part.PivotOffset.Position), group = group })
	end
	if body == nil then
		return nil
	end

	local hipL, hipR, axle = point("HipL"), point("HipR"), point("Axle")
	local bot: Bot = {
		pieces = pieces,
		height = look.height,
		top = point("Top") or Vector3.new(0, look.height, 0),
		drive = if has.legL and has.legR and hipL and hipR then "legs" elseif has.wheel and axle then "wheel" else "tracks",
		neck = point("HeadAxis") or OLD_NECK * k,
		hipL = hipL or Vector3.zero,
		hipR = hipR or Vector3.zero,
		spread = (SPREAD[look.kind] or 0.9) * k,
		axle = axle or Vector3.zero,
		tool = nil,
		frames = { body = CFrame.identity, head = CFrame.identity, legL = CFrame.identity, legR = CFrame.identity, wheel = CFrame.identity },
	}
	local tip = point("Tool") or point("Hand")
	if tip and (look.kind == "gardener" or look.kind == "mechanic") then
		local wet = look.kind == "gardener"
		local nozzle = Instance.new("Attachment")
		nozzle.Name = "Tool"
		nozzle.CFrame = body.PivotOffset * CFrame.new(tip)
		nozzle.Parent = body
		local tool = Fx.emitter(if wet then "Water" else "Sparks", nozzle, {
			texture = nil,
			size = if wet then 0.3 else 0.16,
			lifetime = if wet then 0.7 else 0.35,
			speed = if wet then 2 else 7,
			gravity = if wet then 18 else 24,
			glow = if wet then 0.3 else 1,
			fade = 0.1,
		})
		tool.Color = ColorSequence.new(if wet then Color3.fromRGB(150, 200, 214) else Color3.fromRGB(255, 190, 120))
		bot.tool = tool
	end
	return bot
end

-- For bubbles and signs, above the head.
function BotModel.headPoint(bot: Bot): Attachment
	local body = bot.pieces[1].part
	for _, piece in bot.pieces do
		if piece.group == "body" then
			body = piece.part
			break
		end
	end
	local point = Instance.new("Attachment")
	point.Name = "Head"
	point.CFrame = body.PivotOffset * CFrame.new(bot.top + Vector3.new(0, 0.3, 0))
	point.Parent = body
	return point
end

function BotModel.gait(): Gait
	return { distance = 0, pace = 0, slope = 0, side = 0, head = 0 }
end

-- One step of walking: `flat` studs over the ground and `turned` radians since the last one.
function BotModel.step(bot: Bot, gait: Gait, flat: number, turned: number, moving: boolean, deltaTime: number)
	local wanted = if moving then 1 else 0
	if bot.drive == "legs" and not moving and math.abs(turned) > 0.3 * deltaTime then
		flat += math.abs(turned) * TURN_WALK -- small steps on the spot instead of gliding around
		wanted = 0.45
	end
	gait.distance += flat
	gait.pace += (wanted - gait.pace) * (1 - math.exp(-8 * deltaTime))
end

-- What they do: lean of the body, extra turn of the head, and how hard the tool works (0..1).
-- t = seconds of their own clock, into = seconds since it began. nil = just stands, the weight goes from side to side.
function BotModel.pose(act: string?, t: number, into: number): (CFrame, number, number)
	if act == "water" then
		local pour = math.clamp(math.sin(t * 0.9) * 1.6 + 0.4, 0, 1)
		return CFrame.Angles(-0.04 * pour, math.sin(t * 0.45) * 0.2, 0), 0, pour
	elseif act == "repair" then
		-- Works in bursts, and looks at it in between.
		local work = if into % 3.4 < 2.2 then 1 else 0
		return CFrame.Angles(-0.07 - math.sin(t * 17) * 0.008 * work, 0, 0), if work == 0 then math.sin(t * 2) * 0.3 else 0, work
	elseif act == "scan" then
		-- From mark to mark, with a rest at every one.
		local mark = into * 0.45
		local hold = math.floor(mark) + math.clamp((mark % 1 - 0.6) / 0.4, 0, 1)
		return CFrame.Angles(0, math.sin(hold * 1.9) * 0.18, 0), math.sin(hold * 1.9) * 0.8, 0
	elseif act == "look" then
		return CFrame.Angles(-0.03, math.sin(t * 0.5) * 0.1, 0), math.sin(t * 0.7) * 0.7, 0
	elseif act == "chat" then
		return CFrame.Angles(math.sin(t * 2.6) * 0.035 - 0.02, 0, math.sin(t * 0.9) * 0.02), math.sin(t * 0.8) * 0.15, 0
	elseif act == "load" then
		return CFrame.Angles(-0.16 * math.sin(math.clamp(into / 4, 0, 1) * math.pi) ^ 2, 0, 0), 0, 0
	elseif act == "wave" then
		return CFrame.Angles(-0.13 * math.abs(math.sin(into * 3.2)) * math.exp(-into * 0.7), 0, 0), 0, 0
	elseif act == "charge" then
		return CFrame.Angles(-0.09, 0, 0), 0, 0
	end
	return CFrame.Angles(0, 0, math.sin(t * 0.7) * 0.014), 0, 0
end

local function around(point: Vector3, turn: CFrame): CFrame
	return CFrame.new(point) * turn * CFrame.new(-point)
end

-- Where a foot is in its cycle 0..1: studs ahead of the hip and above the ground. The first half it stands still
-- on the ground, so it goes back as fast as the body goes ahead.
local function footAt(cycle: number, stride: number): (number, number)
	if cycle < 0.5 then
		return stride * (0.5 - 2 * cycle), 0
	end
	local way = (cycle - 0.5) * 2
	return stride * (way * way * (3 - 2 * way) - 0.5), math.sin(way * math.pi)
end

-- `root` = feet and direction on the ground. Returns the frame of the body.
function BotModel.draw(bot: Bot, root: CFrame, gait: Gait, lean: CFrame, parts: { BasePart }, frames: { CFrame }): CFrame
	local own = bot.frames
	local slope = math.clamp(gait.slope, -MAX_SLOPE, MAX_SLOPE)
	local body: CFrame
	if bot.drive == "legs" then
		local leg = bot.hipL.Y
		local stride = leg * STRIDE
		local cycle = gait.distance / (2 * stride) % 1
		local left, leftUp = footAt(cycle, stride)
		local right, rightUp = footAt((cycle + 0.5) % 1, stride)
		left, leftUp, right, rightUp = left * gait.pace, leftUp * gait.pace, right * gait.pace, rightUp * gait.pace
		-- The leg on the ground is stiff: the further it stands out, the lower the body.
		local standing = if cycle < 0.5 then left else right
		local drop = leg - math.sqrt(leg * leg - standing * standing)
		body = root * CFrame.new(0, -drop, 0) * lean * CFrame.Angles(0, 0, math.sin(cycle * 2 * math.pi) * 0.025 * gait.pace)
		local side = math.clamp(gait.side, -MAX_SLOPE, MAX_SLOPE)
		for index = 1, 2 do
			local hip = if index == 1 then bot.hipL else bot.hipR
			local ahead, up = if index == 1 then left else right, if index == 1 then leftUp else rightUp
			local reach = math.sqrt(leg * leg - ahead * ahead)
			local lift = up * STEP_HEIGHT * leg + slope * ahead + side * bot.spread * (if index == 1 then -1 else 1) + reach - leg + math.abs(side) * SOLE.across + math.abs(slope) * SOLE.along
			own[if index == 1 then "legL" else "legR"] = root * CFrame.new(0, lift, 0) * around(hip, CFrame.Angles(math.asin(ahead / leg), 0, 0))
		end
	else
		-- Stands on the slope itself and leans into the ride.
		root *= CFrame.Angles(math.atan(slope), 0, 0)
		body = root * lean * CFrame.Angles(-0.05 * gait.pace, 0, 0)
		if bot.drive == "wheel" then
			own.wheel = root * around(bot.axle, CFrame.Angles(-gait.distance / math.max(bot.axle.Y, 0.1), 0, 0))
		end
	end
	own.body = body
	own.head = body * around(bot.neck, CFrame.Angles(0, gait.head, 0))
	for _, piece in bot.pieces do
		table.insert(parts, piece.part)
		table.insert(frames, own[piece.group] * piece.offset)
	end
	return body
end

-- Water or sparks, 0..1. Cheap to call every frame.
function BotModel.setTool(bot: Bot, power: number)
	local tool = bot.tool
	if tool then
		local rate = if power > 0.5 then (if tool.Name == "Water" then 10 else 26) else 0
		if tool.Rate ~= rate then
			tool.Rate = rate
		end
	end
end

return table.freeze(BotModel)
