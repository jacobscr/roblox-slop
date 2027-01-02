--!strict
-- Movement toys for the local character: bounce pads, bubble lifts, slides, speed paths, launch flowers,
-- zip lines (a bubble on a rope) and gliders (a dandelion to float with).
-- Everything happens on this client, which owns the character's physics, so a toy answers at once.
-- Only one ride at a time. Rides use a LinearVelocity with a limited force and always end by themselves:
-- at the goal, after a time limit, by jumping, on death and before a flight.
-- Tags and attributes: docs/integration/living-world.md. Limits must match server/ToyService.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local StarterPlayer = game:GetService("StarterPlayer")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)

local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local Cost = require(script.Parent.Parent.Util.Cost)
local Spring = require(script.Parent.Parent.Util.Spring)
local AudioController = require(script.Parent.AudioController)
local SoundscapeController = require(script.Parent.SoundscapeController)
local CatchController = require(script.Parent.CatchController)
local HiddenSpotController = require(script.Parent.HiddenSpotController)
local TravelController = require(script.Parent.TravelController)

export type ToyKind = "BouncePad" | "BubbleLift" | "Slide" | "SpeedPath" | "LaunchFlower" | "ZipLine" | "Glider"

local KINDS: { ToyKind } = { "BouncePad", "BubbleLift", "Slide", "SpeedPath", "LaunchFlower", "ZipLine", "Glider" }

local SCAN_SECONDS = 0.25
local AWAKE_RADIUS = 70 -- from the edge of the toy
local FEET_ABOVE, FEET_BELOW = 1.6, 1.2 -- how far the feet may be from the surface to count as standing on it
local EDGE = 0.8 -- studs of footprint added on every side, feet are wide

local BOUNCE_COOLDOWN = 0.35
local LAUNCH_HOLD = 0.1 -- seconds in which the upward speed is set again if the humanoid swallowed it
local MAX_FLAT_SPEED = 40 -- kept from running into a pad

local RIDE_FORCE = 1400 -- force per mass: gentle enough not to shove anything, stronger than walking
local RIDE_COOLDOWN = 0.8
local JUMP_GRACE = 0.35 -- a jump held while entering does not end the ride
local LIFT_EXIT = 8 -- studs in front (-Z) of the base where the player is put down, unless there is a "LiftExit"
local LIFT_ARC = 2.5
local LIFT_STEER = 5
local SLIDE_ACCEL = 34
local SLIDE_START = 12
local SLIDE_STEER = 10
local SLIDE_MIN_SLOPE = 0.12 -- fall per stud
local SLIDE_LOST = 0.25 -- seconds without the slide below before letting go
local SLIDE_MAX_SECONDS = 25
local SLIDE_STUCK = 3 -- studs per second
local LAUNCH_MAX_FLAT = 110
local LAUNCH_MAX_DISTANCE = 220
local LAUNCH_OFF_COURSE = 14 -- studs; something is in the way

local ZIP_ACCEL = 20
local ZIP_HOLD = 0.25 -- seconds to bring the rider under the rope before it goes
local ZIP_SAFE = 2 -- seconds in which whoever loses the rope comes back to the deck
local ZIP_BRAKE, ZIP_END = 20, 7 -- studs before the end in which the ride slows down to this speed
local ZIP_BEHIND, ZIP_STUCK = 7, 0.6 -- studs behind the trolley, and seconds of it: something holds the rider
local ZIP_BAR_BACK = 2.5 -- seconds after which the bar of the deck closes again
local GLIDE_LIFT = 26 -- the first puff upwards
local GLIDE_SPEED, GLIDE_SINK = 24, 5
local GLIDE_TURN = 2.4 -- how quickly the flight follows the stick

local SPEED_FADE = 0.7 -- seconds the boost lasts after leaving
local SQUASH_STEP = 0.004

local BUBBLE = Color3.fromRGB(206, 240, 255)

type Squash = { part: BasePart, size: Vector3, frame: CFrame, axis: number }
type Toy = {
	kind: ToyKind,
	instance: Instance,
	surface: BasePart,
	awake: boolean,
	coolUntil: number,
	inside: boolean,
	spring: Spring.Spring,
	shown: number,
	visuals: { Squash }?,
	base: Vector3,
}
type Body = { character: Model, humanoid: Humanoid, root: BasePart, attachment: Attachment }
type Ride = {
	kind: "lift" | "slide" | "launch" | "zip" | "glide",
	toy: Toy,
	body: Body,
	mover: LinearVelocity,
	turner: AlignOrientation?,
	age: number,
	limit: number,
	goal: number, -- lift: height of the root at which it ends
	from: Vector3, -- launch
	velocity: Vector3, -- launch: at the start; slide: now
	lost: number,
	exiting: boolean?, -- lift: on the way out at the top
	path: { Vector3 }?, -- zip: where the root hangs, from the deck to the ground at the end
	along: number?, -- zip: studs from the start; nil = not under the rope yet
	length: number?,
	rolled: number?, -- zip: seconds since it left
	free: boolean?, -- zip: jump was let go since the start, a new press counts
	stopZip: (() -> ())?, -- zip: puts trolley and bar back; slide: the board
	board: Model?, -- slide: what the rider sits on
	sits: boolean?, -- zip: on a seat instead of in a harness
}

local localPlayer = Players.LocalPlayer :: Player

local ToyController = {}

ToyController.used = Signal.new() :: Signal.Signal<ToyKind> -- the player just started using a toy

local started = false
local clock = 0
local nextScan = 0
local calm = false
local toys: { [Instance]: Toy } = {}
local awake: { Toy } = {}
local ride: Ride? = nil
local rideAfter = 0
local holdSpeed, holdUntil = 0, 0
local boost, boostUntil = 1, 0
local boosted: { humanoid: Humanoid, base: number, set: number }? = nil
local bubble: Part? = nil
local puffCarrier: Part? = nil
local puff: ParticleEmitter? = nil

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude
rayParams.RespectCanCollide = true
local rayCharacter: Model? = nil -- the one rayParams ignores right now

-- Helpers ------------------------------------------------------------------------------

local function numberOf(toy: Toy, name: string, low: number, high: number, default: number): number
	local value = toy.instance:GetAttribute(name)
	if type(value) ~= "number" or value ~= value then
		return default
	end
	return math.clamp(value, low, high)
end

local function getBody(): Body?
	local character = localPlayer.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if character == nil or humanoid == nil or humanoid.Health <= 0 or root == nil or not root:IsA("BasePart") then
		return nil
	end
	local attachment = root:FindFirstChild("RootAttachment")
	if attachment == nil or not attachment:IsA("Attachment") or root.Anchored then
		return nil
	end
	return { character = character, humanoid = humanoid, root = root, attachment = attachment }
end

local function feetOf(body: Body): Vector3
	local height = body.humanoid.HipHeight + body.root.Size.Y / 2
	if body.humanoid.RigType == Enum.HumanoidRigType.R6 then
		height += 2 -- the hip height of R6 does not include the legs
	end
	return body.root.Position - Vector3.new(0, height, 0)
end

-- Size of the surface along its own axes with the up axis on Y. An upright cylinder has its height on X.
local function footprint(surface: BasePart): (Vector3, boolean)
	local isCylinder = surface:IsA("Part") and surface.Shape == Enum.PartType.Cylinder
	if isCylinder and math.abs(surface.CFrame.RightVector.Y) > 0.7 then
		return Vector3.new(surface.Size.Z, surface.Size.X, surface.Size.Y), true
	end
	return surface.Size, false
end

-- Are these feet on top of the surface? `above` = how far over it still counts.
local function isOn(surface: BasePart, feet: Vector3, above: number): boolean
	local size, round = footprint(surface)
	local offset = feet - surface.Position
	if round then
		local flat = math.sqrt(offset.X * offset.X + offset.Z * offset.Z)
		local height = offset.Y - size.Y / 2
		return flat <= size.X / 2 + EDGE and height <= above and height >= -FEET_BELOW
	end
	local inside = surface.CFrame:VectorToObjectSpace(offset)
	local height = inside.Y - size.Y / 2
	return math.abs(inside.X) <= size.X / 2 + EDGE
		and math.abs(inside.Z) <= size.Z / 2 + EDGE
		and height <= above
		and height >= -FEET_BELOW
end

local function puffAt(position: Vector3, count: number)
	local carrier, emitter = puffCarrier, puff
	if carrier and emitter then
		carrier.Position = position
		emitter:Emit(if calm then math.ceil(count / 2) else count)
	end
end

-- Squash and stretch ---------------------------------------------------------------------

-- Which axis of the part points up: 1 = X, 2 = Y, 3 = Z, 0 = none, then the part only moves.
local function upAxis(frame: CFrame): number
	if math.abs(frame.UpVector.Y) > 0.9 then
		return 2
	elseif math.abs(frame.RightVector.Y) > 0.9 then
		return 1
	elseif math.abs(frame.LookVector.Y) > 0.9 then
		return 3
	end
	return 0
end

local function visualsOf(toy: Toy): { Squash }
	local list: { Squash } = {}
	local function add(part: BasePart)
		table.insert(list, { part = part, size = part.Size, frame = part.CFrame, axis = upAxis(part.CFrame) })
	end
	if toy.instance:IsA("BasePart") then
		add(toy.instance)
	end
	for _, part in toy.instance:GetDescendants() do
		if part:IsA("BasePart") then
			add(part)
		end
	end
	return list
end

local function kick(toy: Toy, amount: number)
	if calm then
		amount *= 0.4
	end
	if toy.visuals == nil then
		toy.visuals = visualsOf(toy)
		local size = footprint(toy.surface)
		toy.base = toy.surface.Position - Vector3.new(0, size.Y / 2, 0)
	end
	toy.spring.velocity -= amount
end

local function applySquash(toy: Toy, visuals: { Squash }, height: number)
	local width = 1 / math.sqrt(height)
	for _, item in visuals do
		local size = item.size
		if item.axis == 2 then
			item.part.Size = Vector3.new(size.X * width, size.Y * height, size.Z * width)
		elseif item.axis == 1 then
			item.part.Size = Vector3.new(size.X * height, size.Y * width, size.Z * width)
		elseif item.axis == 3 then
			item.part.Size = Vector3.new(size.X * width, size.Y * width, size.Z * height)
		end
		local offset = item.frame.Position - toy.base
		local position = toy.base + Vector3.new(offset.X * width, offset.Y * height, offset.Z * width)
		item.part.CFrame = CFrame.new(position) * item.frame.Rotation
	end
end

local function updateSquash(toy: Toy, deltaTime: number)
	local visuals = toy.visuals
	if visuals == nil then
		return
	end
	local value = math.clamp(Spring.step(toy.spring, deltaTime, calm), 0.55, 1.4)
	local resting = math.abs(value - 1) < SQUASH_STEP and math.abs(toy.spring.velocity) < 0.05
	if resting then
		applySquash(toy, visuals, 1)
		Spring.snap(toy.spring, 1)
		toy.shown = 1
		toy.visuals = nil -- measured again next time, in case the world changed
	elseif math.abs(value - toy.shown) > SQUASH_STEP then
		toy.shown = value
		applySquash(toy, visuals, value)
	end
end

-- Rides ------------------------------------------------------------------------------------

local function endRide(push: Vector3?)
	local current = ride
	if current == nil then
		return
	end
	ride = nil
	rideAfter = clock + RIDE_COOLDOWN
	current.toy.coolUntil = clock + RIDE_COOLDOWN
	current.mover:Destroy()
	if current.turner then
		current.turner:Destroy()
	end
	local body = current.body
	if body.humanoid.Parent and (current.kind == "slide" or current.sits) then
		body.humanoid.Sit = false
	end
	if push and body.root.Parent then
		body.root.AssemblyLinearVelocity = push
	end
	if current.stopZip then
		current.stopZip()
	end
	if current.board then
		SoundscapeController.setMotion("surf", 0)
	end
	if current.kind == "zip" then
		AudioController.play("world.pop")
	end
	if current.kind == "lift" and bubble and bubble.Parent then
		bubble.Parent = nil
		puffAt(body.root.Position, 14)
		AudioController.play("world.pop")
	end
end

local function beginRide(kind: "lift" | "slide" | "launch" | "zip" | "glide", toy: Toy, body: Body, limit: number): Ride
	local mover = Instance.new("LinearVelocity")
	mover.Name = "StarPalsRide"
	mover.Attachment0 = body.attachment
	mover.RelativeTo = Enum.ActuatorRelativeTo.World
	mover.VelocityConstraintMode = Enum.VelocityConstraintMode.Vector
	mover.ForceLimitsEnabled = true
	mover.ForceLimitMode = Enum.ForceLimitMode.Magnitude
	mover.MaxForce = body.root.AssemblyMass * RIDE_FORCE
	mover.VectorVelocity = Vector3.zero
	mover.Parent = body.root
	local new: Ride = {
		kind = kind,
		toy = toy,
		body = body,
		mover = mover,
		turner = nil,
		age = 0,
		limit = limit,
		goal = 0,
		from = body.root.Position,
		velocity = Vector3.zero,
		lost = 0,
	}
	ride = new
	ToyController.used:Fire(toy.kind)
	return new
end

local function startLift(toy: Toy, body: Body)
	local height = numberOf(toy, "Height", 6, 120, 24)
	local speed = numberOf(toy, "Speed", 6, 24, 12)
	local size = footprint(toy.surface)
	local new = beginRide("lift", toy, body, height / speed + 3)
	new.goal = toy.surface.Position.Y + size.Y / 2 + height
	new.velocity = Vector3.new(0, speed, 0)
	body.humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
	if toy.instance:GetAttribute("Updraft") == true then -- warm air with dust instead of a bubble
		puffAt(feetOf(body), 14)
	else
		local shell = bubble or Fx.ball("LiftBubble", 7.4, BUBBLE, Enum.Material.Glass)
		shell.Transparency = 0.6
		shell.Position = body.root.Position
		shell.Parent = Fx.folder()
		bubble = shell
		kick(toy, 5)
	end
	AudioController.play("world.lift")
end

-- Speed at which a throw from `from` lands on `to`, `arc` studs above the higher end. Returns velocity, seconds.
local function throwTo(from: Vector3, to: Vector3, arc: number): (Vector3, number)
	local gravity = math.max(workspace.Gravity, 1)
	local rise = math.max(to.Y - from.Y, 0) + arc
	local up = math.sqrt(2 * gravity * rise)
	local seconds = up / gravity + math.sqrt(2 * (from.Y + rise - to.Y) / gravity)
	local flat = Vector3.new(to.X - from.X, 0, to.Z - from.Z) / seconds
	return flat + Vector3.new(0, up, 0), seconds
end

-- Follows the curve exactly, because a falling humanoid would brake sideways.
local function updateLaunch(current: Ride): Vector3?
	local time = current.age
	local gravity = Vector3.new(0, -workspace.Gravity, 0)
	local expected = current.from + current.velocity * time + gravity * (0.5 * time * time)
	local miss = expected - current.body.root.Position
	local velocity = current.velocity + gravity * time
	if miss.Magnitude > LAUNCH_OFF_COURSE then
		return Vector3.new(velocity.X * 0.3, math.min(velocity.Y, 0), velocity.Z * 0.3)
	end
	current.mover.VectorVelocity = velocity + miss * 6
	return nil
end

local function updateLift(current: Ride): Vector3?
	local body = current.body
	local position = body.root.Position
	local center = current.toy.surface.Position
	local feet = feetOf(body)
	if current.exiting then
		return updateLaunch(current)
	end
	if feet.Y >= current.goal then
		-- A short guided hop onto solid ground: a free fall would brake and drop back into the shaft.
		local surface = current.toy.surface
		local exit = current.toy.instance:FindFirstChild("LiftExit", true)
		local look = surface.CFrame.LookVector
		local flat = Vector3.new(look.X, 0, look.Z)
		local spot = if exit and exit:IsA("Attachment")
			then exit.WorldPosition
			else center + (if flat.Magnitude > 0.1 then flat.Unit * LIFT_EXIT else Vector3.zero)
		local to = Vector3.new(spot.X, current.goal + (position.Y - feet.Y) + 0.3, spot.Z)
		local velocity, seconds = throwTo(position, to, LIFT_ARC)
		current.exiting = true
		current.from = position
		current.velocity = velocity
		current.age = 0
		current.limit = seconds
		current.mover.VectorVelocity = velocity
		return nil
	end
	local steer = body.humanoid.MoveDirection * LIFT_STEER
	local inward = Vector3.new(center.X - position.X, 0, center.Z - position.Z) * 2
	-- Slow start, so the bubble picks the player up instead of hitting them.
	local rise = current.velocity.Y * math.min(1, 0.3 + current.age * 1.4)
	current.mover.VectorVelocity = steer + inward + Vector3.new(0, rise, 0)
	if bubble then
		local wobble = if calm then 0 else math.sin(current.age * 7) * 0.25
		bubble.Size = Vector3.one * (7.4 + wobble)
		bubble.Position = position
	end
	return nil
end

local function slideBelow(body: Body): (Toy?, RaycastResult?)
	if rayCharacter ~= body.character then
		rayCharacter = body.character
		rayParams.FilterDescendantsInstances = { body.character, Fx.folder() }
	end
	local hit = workspace:Raycast(body.root.Position, Vector3.new(0, -6.5, 0), rayParams)
	if hit == nil then
		return nil, nil
	end
	local node: Instance? = hit.Instance
	while node and node ~= workspace do
		local toy = toys[node]
		if toy and toy.kind == "Slide" then
			return toy, hit
		end
		node = node.Parent
	end
	return nil, hit
end

-- A copy of a model of the toy runs along with the rider, only for this player; the one in the world is away meanwhile.
local function borrow(toy: Toy, name: string): (Model?, () -> ())
	local original = toy.instance:FindFirstChild(name)
	if original == nil or not original:IsA("Model") then
		return nil, function() end
	end
	local twin = original:Clone()
	local solid: { BasePart } = {}
	local hidden: { BasePart } = {}
	for _, part in original:GetDescendants() do
		if part:IsA("BasePart") then
			part.LocalTransparencyModifier = 1
			table.insert(hidden, part)
			if part.CanCollide then
				part.CanCollide = false
				table.insert(solid, part)
			end
		end
	end
	for _, part in twin:GetDescendants() do
		if part:IsA("BasePart") then
			part.CanCollide, part.CanQuery, part.CanTouch = false, false, false
			part.LocalTransparencyModifier = 0
		end
	end
	twin.Parent = Fx.folder()
	return twin, function()
		twin:Destroy()
		for _, part in hidden do
			part.LocalTransparencyModifier = 0
		end
		for _, part in solid do
			part.CanCollide = true
		end
	end
end

-- Downhill along the surface, or nil where it is too flat.
local function downhill(normal: Vector3): Vector3?
	local fall = Vector3.new(normal.X, 0, normal.Z)
	if fall.Magnitude < SLIDE_MIN_SLOPE then
		return nil
	end
	return normal:Cross(Vector3.yAxis):Cross(normal).Unit * -1
end

local function startSlide(toy: Toy, body: Body, direction: Vector3)
	local before = body.root.AssemblyLinearVelocity
	local new = beginRide("slide", toy, body, SLIDE_MAX_SECONDS)
	new.velocity = direction * math.clamp(before:Dot(direction), SLIDE_START, MAX_FLAT_SPEED)
	local turner = Instance.new("AlignOrientation")
	turner.Name = "StarPalsRideTurn"
	turner.Mode = Enum.OrientationAlignmentMode.OneAttachment
	turner.Attachment0 = body.attachment
	turner.MaxTorque = body.root.AssemblyMass * 4000
	turner.Responsiveness = 25
	turner.CFrame = body.root.CFrame.Rotation
	turner.Parent = body.root
	new.turner = turner
	new.board, new.stopZip = borrow(toy, "ride_board")
	body.humanoid.Sit = true
	AudioController.play("world.slide")
end

local function updateSlide(current: Ride, deltaTime: number): Vector3?
	local body = current.body
	if not body.humanoid.Sit and current.age > JUMP_GRACE then
		return current.velocity + Vector3.new(0, 28, 0) -- jumped off
	end
	local toy, hit = slideBelow(body)
	local direction = if toy and hit then downhill(hit.Normal) else nil
	if current.age > 1 and body.root.AssemblyLinearVelocity.Magnitude < SLIDE_STUCK then
		direction = nil -- something is in the way
	end
	if direction == nil then
		current.lost += deltaTime
		if current.lost > SLIDE_LOST then
			return current.velocity
		end
		-- Over a gap or the flat end: keep the speed and fall.
		local fall = math.max(body.root.AssemblyLinearVelocity.Y - workspace.Gravity * deltaTime, -60)
		current.mover.VectorVelocity = Vector3.new(current.velocity.X, math.min(fall, 0), current.velocity.Z)
		return nil
	end
	current.lost = 0
	local top = numberOf(toy :: Toy, "MaxSpeed", 20, 60, 42)
	local along = math.max(current.velocity:Dot(direction), SLIDE_START)
	along = math.min(top, along + SLIDE_ACCEL * math.max(0.25, -direction.Y) * deltaTime)
	local flat = Vector3.new(direction.X, 0, direction.Z).Unit
	local side = flat:Cross(Vector3.yAxis)
	local steer = side * side:Dot(body.humanoid.MoveDirection) * SLIDE_STEER
	current.velocity = direction * along
	local press = (hit :: RaycastResult).Normal * -3 -- stays on the surface over small bumps
	current.mover.VectorVelocity = current.velocity + steer + press
	if current.turner then
		current.turner.CFrame = CFrame.lookAt(Vector3.zero, flat)
	end
	if current.board then
		local result = hit :: RaycastResult
		SoundscapeController.setMotion("surf", math.clamp(along / top, 0.2, 1))
		current.board:PivotTo(CFrame.fromMatrix(result.Position, direction:Cross(result.Normal).Unit, result.Normal, -direction))
	end
	return nil
end

local function startLaunch(toy: Toy, body: Body)
	toy.coolUntil = clock + RIDE_COOLDOWN -- also when there is nothing to aim at
	local target = toy.instance:FindFirstChild("LaunchTarget", true)
	if target == nil or not target:IsA("Attachment") then
		return
	end
	local from = body.root.Position
	local feet = body.root.Position.Y - feetOf(body).Y
	local to = target.WorldPosition + Vector3.new(0, feet + 0.5, 0)
	if (to - from).Magnitude > LAUNCH_MAX_DISTANCE then
		return
	end
	local arc = numberOf(toy, "Arc", 4, 40, 10)
	local velocity, seconds = throwTo(from, to, arc)
	-- Far targets need a higher arc, otherwise the flight would be too fast to follow.
	while Vector3.new(velocity.X, 0, velocity.Z).Magnitude > LAUNCH_MAX_FLAT and arc < 90 do
		arc += 10
		velocity, seconds = throwTo(from, to, arc)
	end
	local new = beginRide("launch", toy, body, seconds)
	new.velocity = velocity
	new.mover.VectorVelocity = velocity
	body.humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
	body.root.AssemblyLinearVelocity = velocity
	kick(toy, 9)
	puffAt(feetOf(body), 12)
	AudioController.play("world.launch")
end

-- Place and direction on a line of points, `along` studs from its start.
local function onPath(path: { Vector3 }, along: number): (Vector3, Vector3)
	for index = 1, #path - 1 do
		local a, b = path[index], path[index + 1]
		local long = (b - a).Magnitude
		if along <= long or index == #path - 1 then
			local way = if long > 0.01 then (b - a) / long else Vector3.zero
			return a + way * math.min(along, long), way
		end
		along -= long
	end
	return path[1], Vector3.zero
end

-- The trolley with the harness runs along with the rider, the bar of the deck swings up. Only for this player.
local function zipParts(toy: Toy): (((Vector3, Vector3) -> ())?, () -> ())
	local bar = toy.instance:FindFirstChild("zip_bar")
	local walls: { BasePart } = {} -- where a rope leaves, and where one arrives on a deck
	for _, part in toy.instance:GetChildren() do
		if part.Name == "GateWall" and part:IsA("BasePart") then
			table.insert(walls, part)
			part.CanCollide = false
		end
	end
	local twin, giveBack = borrow(toy, "zip_harness")
	-- "Hang": where the model is, seen from the root of the rider, looking along the way
	local hang = toy.instance:GetAttribute("Hang")
	local offset = CFrame.new(if typeof(hang) == "Vector3" then hang else Vector3.new(0, 4, 0))
	local closed = if bar and bar:IsA("Model") then bar:GetPivot() else nil
	if closed then
		(bar :: Model):PivotTo(closed * CFrame.Angles(0, 0, math.rad(-82)))
	end
	local began = clock
	local function put()
		giveBack()
		task.delay(math.max(ZIP_BAR_BACK - (clock - began), 0), function()
			if ride and ride.toy == toy then
				return -- the next ride has opened it again and closes it itself
			end
			if closed and bar and bar.Parent then
				(bar :: Model):PivotTo(closed)
			end
			for _, wall in walls do
				wall.CanCollide = true
			end
		end)
	end
	if twin == nil then
		return nil, put
	end
	return function(root: Vector3, way: Vector3)
		local flat = Vector3.new(way.X, 0, way.Z)
		if flat.Magnitude > 0.05 then
			(twin :: Model):PivotTo(CFrame.lookAlong(root, flat) * offset)
		end
	end, put
end
local zipTrolley: ((Vector3, Vector3) -> ())? = nil

-- Attachments "Stop_00", "Stop_01", ... below the toy: where the root of the rider hangs, the last one on the ground.
local function startZip(toy: Toy, body: Body)
	toy.coolUntil = clock + RIDE_COOLDOWN
	local found: { Attachment } = {}
	for _, item in toy.instance:GetDescendants() do
		if item:IsA("Attachment") and string.sub(item.Name, 1, 5) == "Stop_" then
			table.insert(found, item)
		end
	end
	table.sort(found, function(a: Attachment, b: Attachment): boolean
		return a.Name < b.Name
	end)
	local path: { Vector3 } = {}
	local length = 0
	for index, stop in found do
		table.insert(path, stop.WorldPosition)
		if index > 1 then
			length += (path[index] - path[index - 1]).Magnitude
		end
	end
	if #path < 2 then
		return
	end
	local new = beginRide("zip", toy, body, length / 12 + 6)
	new.path, new.length = path, length
	new.goal = 8 -- speed, grows on the way
	local turner = Instance.new("AlignOrientation")
	turner.Name = "StarPalsTurn"
	turner.Mode = Enum.OrientationAlignmentMode.OneAttachment
	turner.Attachment0 = body.attachment
	turner.MaxTorque, turner.Responsiveness = math.huge, 24
	local _, way = onPath(path, 1)
	turner.CFrame = CFrame.lookAlong(Vector3.zero, Vector3.new(way.X, 0, way.Z))
	turner.Parent = body.root
	new.turner = turner
	zipTrolley, new.stopZip = zipParts(toy)
	if toy.instance:GetAttribute("Seated") == true then
		new.sits = true
		body.humanoid.Sit = true
	else
		body.humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
	end
	AudioController.play("world.lift")
end

-- Lost the rope right after the start: nobody falls off the deck, they stand on it again.
local function backToDeck(current: Ride)
	local root, toy = current.body.root, current.toy
	endRide(Vector3.zero)
	toy.coolUntil = clock + 2.5
	root.CFrame = CFrame.new(toy.surface.Position + Vector3.new(0, 3.3, 0)) * root.CFrame.Rotation
	root.AssemblyLinearVelocity = Vector3.zero
end

local function updateZip(current: Ride, deltaTime: number): Vector3?
	local root, humanoid = current.body.root, current.body.humanoid
	local path, length = current.path :: { Vector3 }, current.length :: number
	local position = root.Position
	if not humanoid.Jump then
		current.free = true
	end
	local along = current.along
	if along == nil then
		local off = path[1] - position
		if current.age < ZIP_HOLD and off.Magnitude > 0.4 then
			local push = off / math.max(ZIP_HOLD - current.age, 1 / 30)
			current.mover.VectorVelocity = if push.Magnitude > 60 then push.Unit * 60 else push
			return nil
		end
		if off.Magnitude > 1.2 then -- a rail or another player was in the way
			root.CFrame = CFrame.new(path[1]) * root.CFrame.Rotation
			position = path[1]
		end
		along = 0
		current.along, current.rolled = 0, 0
	end
	current.rolled = (current.rolled :: number) + deltaTime
	local rolled, done = current.rolled :: number, along :: number
	local place, way = onPath(path, done)
	local now = current.velocity
	if current.free and humanoid.Jump then
		if rolled > ZIP_SAFE then
			return Vector3.new(now.X * 0.6, 20, now.Z * 0.6)
		end
		current.free = false
	end
	if (place - position).Magnitude > ZIP_BEHIND then
		current.lost += deltaTime
		if current.lost > ZIP_STUCK then
			if rolled < ZIP_SAFE + ZIP_STUCK then
				backToDeck(current)
				return nil
			end
			return Vector3.zero
		end
	else
		current.lost = 0
		local top = numberOf(current.toy, "MaxSpeed", 12, 60, 34)
		local left = math.max(length - done, 0)
		local slow = (top * top - ZIP_END * ZIP_END) / (2 * ZIP_BRAKE)
		current.goal = math.min(top, current.goal + ZIP_ACCEL * deltaTime, math.sqrt(ZIP_END * ZIP_END + 2 * slow * left))
		done = math.min(done + current.goal * deltaTime, length)
		current.along = done
		place, way = onPath(path, done)
	end
	local flat = Vector3.new(way.X, 0, way.Z)
	if done >= length - 0.05 then
		local exit = current.toy.instance:FindFirstChild("RideExit", true)
		if exit and exit:IsA("Attachment") then -- a round tour ends beside the seat, not in it
			humanoid.Sit = false
			root.CFrame = CFrame.new(exit.WorldPosition) * root.CFrame.Rotation
			root.AssemblyLinearVelocity = Vector3.zero
			return Vector3.zero
		end
		humanoid:ChangeState(Enum.HumanoidStateType.GettingUp)
		return if flat.Magnitude > 0.01 then flat.Unit * 5 else Vector3.zero
	end
	current.velocity = way * current.goal
	local pull = (place - position) * 8
	current.mover.VectorVelocity = current.velocity + (if pull.Magnitude > 30 then pull.Unit * 30 else pull)
	if current.turner and flat.Magnitude > 0.05 then
		current.turner.CFrame = CFrame.lookAlong(Vector3.zero, flat)
	end
	if zipTrolley then
		zipTrolley(position, way)
	end
	return nil
end

local function startGlide(toy: Toy, body: Body)
	local new = beginRide("glide", toy, body, numberOf(toy, "Seconds", 3, 15, 10))
	local look = body.root.CFrame.LookVector
	local flat = Vector3.new(look.X, 0, look.Z)
	new.velocity = if flat.Magnitude > 0.1 then flat.Unit * GLIDE_SPEED else Vector3.zero
	body.humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
	puffAt(feetOf(body), 14)
	AudioController.play("world.launch")
end

local function updateGlide(current: Ride, deltaTime: number): Vector3?
	local body = current.body
	local humanoid = body.humanoid
	local grounded = current.age > 1 and humanoid.FloorMaterial ~= Enum.Material.Air
	if grounded or current.age > 0.8 and humanoid.Jump then
		return Vector3.new(current.velocity.X * 0.4, 0, current.velocity.Z * 0.4)
	end
	if humanoid.MoveDirection.Magnitude > 0.1 then
		local wanted = humanoid.MoveDirection.Unit * GLIDE_SPEED
		current.velocity = current.velocity:Lerp(wanted, 1 - math.exp(-GLIDE_TURN * deltaTime))
	end
	-- A puff at the start, then a slow sinking.
	local rise = -GLIDE_SINK + (GLIDE_LIFT + GLIDE_SINK) * math.clamp(1 - current.age / 0.9, 0, 1)
	current.mover.VectorVelocity = Vector3.new(current.velocity.X, rise, current.velocity.Z)
	return nil
end

local function updateRide(current: Ride, deltaTime: number)
	current.age += deltaTime
	local body = current.body
	if not body.root:IsDescendantOf(workspace) or body.humanoid.Health <= 0 or not current.toy.surface:IsDescendantOf(workspace) then
		endRide(nil)
		return
	end
	if current.age >= current.limit then
		local now = body.root.AssemblyLinearVelocity
		endRide(if current.kind == "launch" or current.exiting then Vector3.new(now.X * 0.3, now.Y, now.Z * 0.3) else nil)
		return
	end
	local leaving: Vector3? = nil
	if current.kind == "lift" then
		leaving = updateLift(current)
	elseif current.kind == "slide" then
		leaving = updateSlide(current, deltaTime)
	elseif current.kind == "zip" then
		leaving = updateZip(current, deltaTime)
	elseif current.kind == "glide" then
		leaving = updateGlide(current, deltaTime)
	else
		leaving = updateLaunch(current)
	end
	if leaving then
		endRide(leaving)
	elseif current.kind == "lift" and not current.exiting and current.age > JUMP_GRACE and body.humanoid.Jump then
		endRide(Vector3.new(0, 30, 0))
	end
end

-- One-shot toys ------------------------------------------------------------------------------

local function bounce(toy: Toy, body: Body)
	local power = numberOf(toy, "Power", 40, 130, 80)
	local before = body.root.AssemblyLinearVelocity
	local flat = Vector3.new(before.X, 0, before.Z)
	if flat.Magnitude > MAX_FLAT_SPEED then
		flat = flat.Unit * MAX_FLAT_SPEED
	end
	toy.coolUntil = clock + BOUNCE_COOLDOWN
	body.humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
	body.root.AssemblyLinearVelocity = flat + Vector3.new(0, power, 0)
	holdSpeed, holdUntil = power, clock + LAUNCH_HOLD
	kick(toy, 11)
	puffAt(feetOf(body), 10)
	AudioController.play("world.bounce", { speed = 1.25 - power / 260 })
	AudioController.haptic("tick")
	ToyController.used:Fire("BouncePad")
end

-- The humanoid may cancel the first push while it still thinks it stands on the floor.
local function holdBounce(body: Body)
	if clock >= holdUntil then
		return
	end
	local velocity = body.root.AssemblyLinearVelocity
	local wanted = holdSpeed - workspace.Gravity * (LAUNCH_HOLD - (holdUntil - clock))
	if velocity.Y < wanted * 0.85 then
		body.root.AssemblyLinearVelocity = Vector3.new(velocity.X, wanted, velocity.Z)
	end
end

local function restoreSpeed()
	local current = boosted
	boosted = nil
	-- Only take back what is still ours.
	if current and current.humanoid.Parent and math.abs(current.humanoid.WalkSpeed - current.set) < 0.01 then
		current.humanoid.WalkSpeed = current.base
	end
end

local function updateSpeed(body: Body?, deltaTime: number)
	local wanted = if clock < boostUntil then boost else 1
	local current = boosted
	if body == nil or (current and current.humanoid ~= body.humanoid) then
		restoreSpeed()
		return
	end
	if current == nil then
		if wanted <= 1 then
			return
		end
		local base = body.humanoid.WalkSpeed
		if base <= 0 then
			base = StarterPlayer.CharacterWalkSpeed
		end
		current = { humanoid = body.humanoid, base = base, set = base }
		boosted = current
	end
	local active = current :: { humanoid: Humanoid, base: number, set: number }
	if math.abs(active.humanoid.WalkSpeed - active.set) >= 0.01 then
		boosted = nil -- somebody else took over
		return
	end
	local target = active.base * wanted
	local rate = if wanted > 1 then 8 else 3
	local new = active.set + (target - active.set) * (1 - math.exp(-rate * deltaTime))
	if wanted <= 1 and math.abs(new - active.base) < 0.1 then
		restoreSpeed()
		return
	end
	active.humanoid.WalkSpeed = new
	active.set = active.humanoid.WalkSpeed
end

local function touch(toy: Toy, body: Body, feet: Vector3)
	local kind = toy.kind
	if kind == "Slide" then
		return -- found by the ray below the character
	end
	local on = isOn(toy.surface, feet, if kind == "BubbleLift" then 3 else FEET_ABOVE)
	local entered = on and not toy.inside
	toy.inside = on
	if not on then
		return
	end
	if kind == "SpeedPath" then
		boost = numberOf(toy, "Boost", 1.1, 2, 1.6)
		boostUntil = clock + SPEED_FADE
		if entered then
			puffAt(feet, 6)
			AudioController.play("world.speed")
			ToyController.used:Fire("SpeedPath")
		end
		return
	end
	if clock < toy.coolUntil or clock < rideAfter then
		return
	end
	if kind == "BouncePad" then
		if body.root.AssemblyLinearVelocity.Y < 12 then -- on the way up it does not catch twice
			bounce(toy, body)
		end
	elseif kind == "BubbleLift" then
		startLift(toy, body)
	elseif kind == "LaunchFlower" then
		startLaunch(toy, body)
	elseif kind == "ZipLine" then
		startZip(toy, body)
	elseif kind == "Glider" then
		startGlide(toy, body)
	end
end

-- Loop ---------------------------------------------------------------------------------------

local function scan(viewer: Vector3?)
	calm = Motion.isReduced()
	table.clear(awake)
	for _, toy in toys do
		local near = false
		if viewer then
			local reach = AWAKE_RADIUS + toy.surface.Size.Magnitude / 2
			near = (toy.surface.Position - viewer).Magnitude < reach
			-- Some toys belong to a hidden spot and only work for those who have found it.
			local secret = toy.instance:GetAttribute("SpotId")
			near = near and (type(secret) ~= "string" or HiddenSpotController.isDiscovered(secret))
		end
		toy.awake = near
		if not near then
			toy.inside = false
		end
		if near or toy.visuals then
			table.insert(awake, toy)
		end
	end
end

local function onStep(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	local body = getBody()
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan(if body then body.root.Position else nil)
	end
	if ride then
		updateRide(ride, step)
	elseif body and #awake > 0 and not TravelController.isTravelling() then
		holdBounce(body)
		-- Nothing starts during a catch; the player stands still then on purpose.
		if CatchController.getPhase() == "Idle" and not body.humanoid.Sit then
			local feet = feetOf(body)
			local hasSlide = false
			for _, toy in awake do
				if toy.awake then
					hasSlide = hasSlide or toy.kind == "Slide"
					touch(toy, body, feet)
					if ride then
						break
					end
				end
			end
			if hasSlide and ride == nil and clock >= rideAfter then
				local toy, hit = slideBelow(body)
				local direction = if toy and hit then downhill(hit.Normal) else nil
				if toy and hit and direction and hit.Position.Y > feet.Y - FEET_ABOVE then
					startSlide(toy, body, direction)
				end
			end
		end
	end
	updateSpeed(body, step)
	for _, toy in awake do
		updateSquash(toy, step)
	end
end

local function register(kind: ToyKind, instance: Instance)
	if toys[instance] or not instance:IsDescendantOf(workspace) then
		return
	end
	local surface: BasePart? = nil
	if instance:IsA("BasePart") then
		surface = instance
	elseif instance:IsA("Model") then
		surface = instance.PrimaryPart
		if surface == nil then
			-- With streaming the parts may follow a moment later.
			local connection: RBXScriptConnection? = nil
			connection = instance:GetPropertyChangedSignal("PrimaryPart"):Connect(function()
				if instance.PrimaryPart then
					if connection then
						connection:Disconnect()
					end
					register(kind, instance)
				end
			end)
			return
		end
	end
	if surface == nil then
		return
	end
	toys[instance] = {
		kind = kind,
		instance = instance,
		surface = surface,
		awake = false,
		coolUntil = 0,
		inside = false,
		spring = Spring.new(1, 16, 0.32),
		shown = 1,
		visuals = nil,
		base = surface.Position,
	}
end

function ToyController.isRiding(): boolean
	return ride ~= nil
end

function ToyController.start()
	if started then
		return
	end
	started = true
	local carrier = Fx.carrier("ToyPuff")
	local emitter = Fx.emitter("Puff", carrier, {
		texture = nil,
		size = 0.6,
		lifetime = 0.5,
		speed = 8,
		gravity = 4,
		glow = 0.5,
		fade = 0.1,
	})
	emitter.Color = ColorSequence.new(BUBBLE)
	puffCarrier, puff = carrier, emitter

	for _, kind in KINDS do
		CollectionService:GetInstanceAddedSignal(kind):Connect(function(instance: Instance)
			register(kind, instance)
		end)
		CollectionService:GetInstanceRemovedSignal(kind):Connect(function(instance: Instance)
			toys[instance] = nil
			nextScan = 0
		end)
		for _, instance in CollectionService:GetTagged(kind) do
			register(kind, instance)
		end
	end
	UserInputService.JumpRequest:Connect(function()
		local current = ride
		if current and current.kind == "lift" and not current.exiting and current.age > JUMP_GRACE then
			endRide(Vector3.new(0, 30, 0))
		end
	end)
	TravelController.travelStarted:Connect(function()
		endRide(nil)
		boostUntil = 0
	end)
	localPlayer.CharacterRemoving:Connect(function()
		endRide(nil)
		boosted = nil
		boostUntil = 0
	end)
	RunService.PreSimulation:Connect(Cost.wrap("Toy", onStep))
end

return ToyController
