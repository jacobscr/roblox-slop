--!strict
-- Everything that travels: the bubble tram with places for players, visitor rockets with guests, delivery bots,
-- balloons, boats and lantern carts (Config/Traffic, Logic/Route). All positions come from the server clock, so every
-- client sees the same without a remote. Nothing collides, nothing has value.
-- Riding: the client owns its character anyway; a LinearVelocity with limited force holds it at the seat, exactly like
-- a slide in ToyController. The server sees an ordinary moving character and must not trust anything about the tram.
-- One PreSimulation connection: vehicle and rider then belong to the same moment. Start it after ToyController.

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Sites = require(Shared.Config.Sites)
local Traffic = require(Shared.Config.Traffic)
local Route = require(Shared.Logic.Route)

local State = require(script.Parent.Parent.State)
local CastBody = require(script.Parent.Parent.Util.CastBody)
local Fx = require(script.Parent.Parent.Util.Fx)
local Cost = require(script.Parent.Parent.Util.Cost)
local Motion = require(script.Parent.Parent.Util.Motion)
local Stock = require(script.Parent.Parent.Util.Stock)
local AudioController = require(script.Parent.AudioController)
local CatchController = require(script.Parent.CatchController)
local ToyController = require(script.Parent.ToyController)
local TravelController = require(script.Parent.TravelController)

local N = Traffic.numbers

local SCAN_SECONDS = 0.25
local SLOW_FRAME, FAST_FRAME = 1 / 35, 1 / 45
local RAY_UP, RAY_DOWN = 6, 12
local NEAR = 70 -- farther away vehicles move every 2nd frame
local DETAIL_RANGE = 55

local CARS = 3 -- number 1 is the engine
local SEATS: { { car: number, at: Vector3 } } = { -- top of the cushion
	{ car = 2, at = Vector3.new(-1.05, 1.15, -0.5) },
	{ car = 2, at = Vector3.new(1.05, 1.15, -0.5) },
	{ car = 3, at = Vector3.new(-1.05, 1.15, -0.5) },
	{ car = 3, at = Vector3.new(1.05, 1.15, -0.5) },
}
local SIT_HEIGHT = 1.9 -- from the cushion to the HumanoidRootPart
local RIDE_FORCE = 1400 -- force per mass, like ToyController
local GLIDE = 40 -- studs/s at most while getting on
local HOLD = 12 -- how firmly the rider is kept at the seat
local LOST_DISTANCE, LOST_SECONDS = 14, 0.8 -- something is in the way: let go
local JUMP_GRACE = 0.6
local BOARD_SPEED = 3 -- the tram may be this fast for getting on
local LAG_LIMIT = 0.45 -- seconds a tram may be shown late to stay under other riders

local PLASTIC, NEON = Enum.Material.SmoothPlastic, Enum.Material.Neon
local rgb = Color3.fromRGB
local CREAM, INK, WHITE = rgb(255, 240, 222), rgb(74, 62, 112), Color3.new(1, 1, 1)
local PINK, WATER, LEAF = rgb(255, 158, 178), rgb(120, 226, 240), rgb(120, 208, 150)
local LANTERN, SKY = rgb(255, 214, 236), rgb(206, 240, 255)

type Item = { size: Vector3, at: CFrame, color: Color3, material: Enum.Material?, clear: number? }
type Vehicle = { model: Model, parts: { BasePart }, offsets: { CFrame }, shown: boolean }
type Rider = { body: CastBody.Body, car: number, at: CFrame }
type TramState = {
	number: number,
	cars: { Vehicle },
	frames: { CFrame }, -- of the cars, now
	floors: { number }, -- smoothed heights
	riders: { Rider },
	prompt: ProximityPrompt,
	speed: number,
	stop: number?,
	late: number, -- seconds
	lateGoal: number,
	nextBell: number,
	shown: boolean,
}
type MoverState = {
	def: Traffic.Mover,
	route: Route.Route,
	plan: Route.Timetable?,
	offset: number,
	vehicle: Vehicle?,
	rider: CastBody.Body?,
	position: Vector3,
	floorY: number,
	fresh: boolean,
	skipped: number,
}
type Guest = { body: CastBody.Body, position: Vector3, yaw: number, floorY: number, fresh: boolean }
type Ride = {
	tram: TramState,
	seat: number,
	humanoid: Humanoid,
	root: BasePart,
	mover: LinearVelocity,
	turner: AlignOrientation,
	age: number,
	lost: number,
	before: Vector3?, nextLook: number, -- the seat one frame ago
}

local localPlayer = Players.LocalPlayer :: Player

local TrafficController = {}

TrafficController.boarded = Signal.new() :: Signal.Signal<string> -- district of the next stop
TrafficController.left = Signal.new() :: Signal.Signal<>

local started = false
local clock = 0
local frame = 0
local nextScan = 0
local frameTime = 1 / 60
local slow, calm = false, false
local viewer = Vector3.zero
local hasBody = false
local site = ""
local origin = Vector3.zero
local data: Traffic.Site? = nil
local folder: Folder? = nil

local tramRoute: Route.Route? = nil
local tramPlan: Route.Timetable? = nil
local trams: { TramState } = {}
local ride: Ride? = nil
local boardAfter = 0

local movers: { MoverState } = {}

local rocket: { vehicle: Vehicle, flame: BasePart, paint: { BasePart } }? = nil
local rocketPhase = "away"
local guestRoute: Route.Route? = nil
local guestStops: { number } = {}
local guests: { [number]: { Guest } } = {}
local building = false

local puffCarrier: Part? = nil
local puff: ParticleEmitter? = nil
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}

local ROCKET_COLORS = { rgb(120, 176, 255), rgb(255, 158, 178), rgb(122, 226, 196), rgb(190, 150, 255) }

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.RespectCanCollide = true

-- Helpers ----------------------------------------------------------------------------------------

local function trafficFolder(): Folder
	local existing = folder
	if existing then
		return existing
	end
	local created = Instance.new("Folder")
	created.Name = "Traffic"
	created.Parent = Fx.folder()
	folder = created
	return created
end

-- The debug offset only works in Studio, see docs/integration/scenes-traffic.md, section 9.
local function serverTime(): number
	local now = Workspace:GetServerTimeNow()
	if RunService:IsStudio() then
		local offset = Workspace:GetAttribute("SP_DebugTrafficOffset")
		if type(offset) == "number" then
			now += offset
		end
	end
	return now
end

local function ease(speed: number, step: number): number
	return 1 - math.exp(-speed * step)
end

local function groundAt(position: Vector3): number
	local from = Vector3.new(position.X, position.Y + RAY_UP, position.Z)
	local hit = Workspace:Raycast(from, Vector3.new(0, -(RAY_UP + RAY_DOWN), 0), groundParams)
	return if hit then hit.Position.Y else position.Y
end

local function cloud(position: Vector3, count: number)
	if puff and puffCarrier then
		puffCarrier.Position = position
		puff:Emit(if calm then math.ceil(count / 2) else count)
	end
end

local function sound(cue: string, position: Vector3, range: number, volume: number)
	local distance = (position - viewer).Magnitude
	if distance < range then
		AudioController.play(cue, { volume = volume * (1 - distance / range) })
	end
end

local function build(name: string, items: { Item }, stock: string?): Vehicle
	local model = Instance.new("Model")
	model.Name = name
	local vehicle: Vehicle = { model = model, parts = {}, offsets = {}, shown = false }
	local pieces = if stock then Stock.pieces(stock) else nil
	for _, piece in pieces or {} do
		piece.part.Parent = model
		table.insert(vehicle.parts, piece.part)
		table.insert(vehicle.offsets, piece.offset)
	end
	for index, item in if pieces then {} else items do
		local part = Fx.egg(`Part_{index}`, item.size, item.color, item.material or PLASTIC)
		part.Transparency = item.clear or 0
		part.Parent = model
		table.insert(vehicle.parts, part)
		table.insert(vehicle.offsets, item.at)
	end
	vehicle.parts[1]:AddTag("SP_Moving") -- counted by tools/liveliness.py
	return vehicle
end

local function show(vehicle: Vehicle, on: boolean)
	if vehicle.shown ~= on then
		vehicle.shown = on
		vehicle.model.Parent = if on then trafficFolder() else nil
	end
end

local function draw(vehicle: Vehicle, at: CFrame)
	for index, part in vehicle.parts do
		table.insert(moveParts, part)
		table.insert(moveFrames, at * vehicle.offsets[index])
	end
end

-- Yaw and slope of a way at a distance.
local function headingAt(route: Route.Route, distance: number): (Vector3, CFrame)
	local position, direction = Route.at(route, distance, 3)
	local ahead = Route.at(route, distance + 3, 1)
	local behind = Route.at(route, distance - 3, 1)
	local pitch = math.atan2(ahead.Y - behind.Y, 6)
	return position, CFrame.Angles(0, math.atan2(-direction.X, -direction.Z), 0) * CFrame.Angles(pitch, 0, 0)
end

-- Looks --------------------------------------------------------------------------------------------

local function engineItems(): { Item }
	return {
		{ size = Vector3.new(4.4, 1.2, 5.6), at = CFrame.new(0, 0.5, 0), color = INK },
		{ size = Vector3.new(4.2, 3.6, 5), at = CFrame.new(0, 2, -0.3), color = PINK },
		{ size = Vector3.new(1.9, 1.9, 0.5), at = CFrame.new(0, 1.9, -2.7), color = CREAM },
		{ size = Vector3.new(0.42, 0.6, 0.2), at = CFrame.new(-0.45, 2.15, -2.95), color = INK },
		{ size = Vector3.new(0.42, 0.6, 0.2), at = CFrame.new(0.45, 2.15, -2.95), color = INK },
		{ size = Vector3.new(1, 1.6, 1), at = CFrame.new(0, 4, -1.4), color = CREAM },
		{ size = Vector3.new(1.4, 0.6, 1.4), at = CFrame.new(0, 4.8, -1.4), color = WATER },
		{ size = Vector3.one * 0.7, at = CFrame.new(-1.6, 1.4, -2.2), color = LANTERN, material = NEON },
		{ size = Vector3.one * 0.7, at = CFrame.new(1.6, 1.4, -2.2), color = LANTERN, material = NEON },
	}
end

local function carItems(color: Color3): { Item }
	return {
		{ size = Vector3.new(4.6, 1.3, 5.8), at = CFrame.new(0, 0.5, 0), color = color },
		{ size = Vector3.new(4, 0.6, 1.9), at = CFrame.new(0, 0.95, -0.4), color = CREAM },
		{ size = Vector3.new(4, 0.6, 1.5), at = CFrame.new(0, 0.95, 1.5), color = CREAM },
		{ size = Vector3.new(5.2, 6.6, 6), at = CFrame.new(0, 2.9, 0), color = SKY, clear = 0.8 },
		{ size = Vector3.one * 0.6, at = CFrame.new(0, 6.3, 0), color = LANTERN, material = NEON },
	}
end

local LOOKS: { [string]: (Color3) -> { Item } } = {
	bot = function(color: Color3): { Item }
		return {
			{ size = Vector3.new(2, 1.9, 1.8), at = CFrame.new(0, 1.3, 0), color = color },
			{ size = Vector3.new(1.7, 1.4, 1.5), at = CFrame.new(0, 2.7, 0), color = CREAM },
			{ size = Vector3.new(1.2, 0.8, 0.3), at = CFrame.new(0, 2.75, -0.68), color = INK },
			{ size = Vector3.new(0.22, 0.34, 0.12), at = CFrame.new(-0.27, 2.8, -0.84), color = WATER, material = NEON },
			{ size = Vector3.new(0.22, 0.34, 0.12), at = CFrame.new(0.27, 2.8, -0.84), color = WATER, material = NEON },
			{ size = Vector3.one * 0.4, at = CFrame.new(0, 3.65, 0), color = PINK },
			{ size = Vector3.new(1.7, 1.3, 1.2), at = CFrame.new(0, 1.6, 1.4), color = rgb(232, 190, 160) },
			{ size = Vector3.new(1.75, 0.3, 1.25), at = CFrame.new(0, 1.6, 1.4), color = PINK },
			{ size = Vector3.new(2.1, 0.5, 2.1), at = CFrame.new(0, 0.3, 0), color = INK },
		}
	end,
	balloon = function(color: Color3): { Item }
		return {
			{ size = Vector3.new(3, 1.9, 3), at = CFrame.new(0, 0.6, 0), color = rgb(232, 190, 160) },
			{ size = Vector3.new(3.3, 0.6, 3.3), at = CFrame.new(0, 1.3, 0), color = CREAM },
			{ size = Vector3.new(7.4, 8.4, 7.4), at = CFrame.new(0, 9.2, 0), color = color },
			{ size = Vector3.new(7.6, 1.6, 7.6), at = CFrame.new(0, 9, 0), color = CREAM },
			{ size = Vector3.new(0.14, 4.6, 0.14), at = CFrame.new(-1.3, 3.4, 0), color = CREAM },
			{ size = Vector3.new(0.14, 4.6, 0.14), at = CFrame.new(1.3, 3.4, 0), color = CREAM },
			{ size = Vector3.one * 0.8, at = CFrame.new(0, 4.6, 0), color = LANTERN, material = NEON },
		}
	end,
	boat = function(color: Color3): { Item }
		return {
			{ size = Vector3.new(3.6, 2, 6.4), at = CFrame.new(0, 0.3, 0), color = color },
			{ size = Vector3.new(3, 0.6, 5.2), at = CFrame.new(0, 0.95, 0), color = CREAM },
			{ size = Vector3.new(0.3, 5.4, 0.3), at = CFrame.new(0, 3.4, 0.6), color = rgb(172, 124, 132) },
			{ size = Vector3.new(0.3, 3.8, 3), at = CFrame.new(0, 3.9, 1.8), color = WHITE },
			{ size = Vector3.one * 0.7, at = CFrame.new(0, 6.3, 0.6), color = LANTERN, material = NEON },
		}
	end,
	cart = function(color: Color3): { Item } -- pulled by a snail
		return {
			{ size = Vector3.new(1.5, 1, 3), at = CFrame.new(0, 0.5, -2.8), color = CREAM },
			{ size = Vector3.new(1.4, 2.2, 2.2), at = CFrame.new(0, 1.7, -2.4), color = color },
			{ size = Vector3.new(1.5, 1.1, 1.1), at = CFrame.new(0, 1.7, -2.4), color = CREAM },
			{ size = Vector3.one * 0.42, at = CFrame.new(-0.4, 1.7, -4.1), color = INK },
			{ size = Vector3.one * 0.42, at = CFrame.new(0.4, 1.7, -4.1), color = INK },
			{ size = Vector3.new(2.8, 1.3, 3.4), at = CFrame.new(0, 0.9, 1.2), color = rgb(172, 124, 132) },
			{ size = Vector3.new(2.4, 1, 2.8), at = CFrame.new(0, 1.5, 1.4), color = LEAF },
			{ size = Vector3.one * 0.8, at = CFrame.new(-0.8, 2.3, 2), color = LANTERN, material = NEON },
			{ size = Vector3.one * 0.8, at = CFrame.new(0.8, 2.3, 2), color = PINK },
		}
	end,
}
local MODELS: { [string]: string } = { bot = "service_bot", balloon = "survey_balloon", boat = "reed_boat", cart = "track_cart" }
local ROLLS: { [string]: boolean } = { bot = true, cart = true } -- wheels do not bob
-- Where the passenger stands, per look.
local RIDER_AT: { [string]: CFrame } = {
	balloon = CFrame.new(0, 1, 0),
	boat = CFrame.new(0, 1.1, -1.4),
	cart = CFrame.new(0, 1.7, 0.7),
	bot = CFrame.new(0, 3, 0),
}

-- Tram ------------------------------------------------------------------------------------------------

local function newTram(def: Traffic.Tram, number: number): TramState
	local cars = { build("TramEngine", engineItems(), "tram_engine"), build("TramCar", carItems(WATER), "tram_car"), build("TramCar", carItems(rgb(190, 150, 255)), "tram_car") }
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Tram"
	prompt.ActionText = def.prompt
	prompt.ObjectText = "Bubble Tram"
	prompt.MaxActivationDistance = N.boardRange
	prompt.RequiresLineOfSight = false
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by UI/PromptView
	prompt.Enabled = false
	local point = Instance.new("Attachment") -- the hint floats above the seats
	point.Name = "PromptPoint"
	point.Parent = cars[2].parts[1]
	point.WorldPosition = (cars[2].parts[1].CFrame * cars[2].offsets[1]:Inverse() * CFrame.new(0, 2.9, 0)).Position
	prompt.Parent = point
	return {
		number = number,
		cars = cars,
		frames = {},
		floors = {},
		riders = {},
		prompt = prompt,
		speed = 0,
		stop = nil,
		late = 0,
		lateGoal = 0,
		nextBell = 0,
		shown = false,
	}
end

local CREW: { { species: string, car: number, at: CFrame, wear: string? } } = {
	{ species = "lillop", car = 1, at = CFrame.new(0, 3.3, 0.6), wear = "cap" },
	{ species = "blibbo", car = 2, at = CFrame.new(0, 1.2, 1.5) },
	{ species = "tuftle", car = 3, at = CFrame.new(0, 1.2, 1.5) },
}

-- Builds one passenger at a time.
local function fillTram(tram: TramState)
	local entry = CREW[#tram.riders + 1]
	if building or entry == nil then
		return
	end
	building = true
	task.spawn(function()
		local body = CastBody.take(entry.species, "tiny")
		building = false
		if body == nil then
			return
		end
		CastBody.dress(body, entry.wear)
		body.model.Name = "TramGuest"
		if not tram.shown then
			CastBody.give(body)
			return
		end
		body.model.Parent = trafficFolder()
		table.insert(tram.riders, { body = body, car = entry.car, at = entry.at })
	end)
end

local function showTram(tram: TramState, on: boolean)
	if tram.shown == on then
		return
	end
	tram.shown = on
	for _, car in tram.cars do
		show(car, on)
	end
	if not on then
		tram.prompt.Enabled = false
		table.clear(tram.floors)
		for _, rider in tram.riders do
			CastBody.give(rider.body)
		end
		table.clear(tram.riders)
	end
end

local function updateTram(tram: TramState, def: Traffic.Tram, now: number, step: number)
	local route, plan = tramRoute, tramPlan
	if route == nil or plan == nil then
		return
	end
	local isMine = ride ~= nil and ride.tram == tram
	tram.late += ((if isMine then 0 else tram.lateGoal) - tram.late) * ease(3, step)
	local time = now + plan.period * (tram.number - 1) / def.trams - tram.late
	local distance, speed, stop = Route.ride(plan, time)
	tram.speed = speed
	local middle = origin + Route.at(route, distance - def.gap, 3)
	local range = (middle - viewer).Magnitude
	if range > N.tramRange + (if tram.shown then 20 else 0) then
		showTram(tram, false)
		tram.stop = stop
		return
	end
	showTram(tram, true)
	for index, car in tram.cars do
		local place, heading = headingAt(route, distance - (index - 1) * def.gap)
		local right = heading.RightVector
		local planned = origin + place + Vector3.new(right.X, 0, right.Z) * def.lane
		local floorY = if range < 130 then groundAt(planned) else planned.Y
		local before = tram.floors[index]
		floorY = if before then before + (floorY - before) * ease(14, step) else floorY
		tram.floors[index] = floorY
		local bob = if calm then 0 else math.sin(now * 2.2 + index * 0.9) * 0.02
		local at = CFrame.new(planned.X, floorY + def.hover + bob, planned.Z) * heading
		tram.frames[index] = at
		draw(car, at)
	end
	for _, rider in tram.riders do
		local at = tram.frames[rider.car] * rider.at
		if not calm then
			at *= CFrame.Angles(0, 0, math.sin(now * 2 + rider.car) * 0.08)
		end
		CastBody.setDetails(rider.body, range < DETAIL_RANGE)
		CastBody.draw(rider.body, at, 1, if stop and range < 30 then 1 else 0, if calm then 0 else clock, moveParts, moveFrames)
	end
	fillTram(tram)

	-- The bell: at every stop, and when somebody stands on the way.
	if stop ~= tram.stop then
		tram.stop = stop
		sound("world.bell", middle, N.bellRange, 0.8)
	elseif speed > 4 and hasBody and not isMine and clock >= tram.nextBell then
		local ahead = tram.frames[1]:PointToObjectSpace(viewer)
		if ahead.Z < 0 and ahead.Z > -26 and math.abs(ahead.X) < 4 and math.abs(ahead.Y) < 8 then
			tram.nextBell = clock + 4
			sound("world.bell", middle, N.bellRange, 1)
		end
	end
end

local function seatPlace(tram: TramState, seat: number): Vector3?
	local info = SEATS[seat]
	local at = tram.frames[info.car]
	return if at then at * info.at + Vector3.new(0, SIT_HEIGHT, 0) else nil
end

-- Other riders reach this client a moment late. Their tram is shown just as late, so they sit in it and not behind it.
local function measureLate(tram: TramState)
	tram.lateGoal = 0
	if tram.speed < 6 or not tram.shown then
		return
	end
	for _, player in Players:GetPlayers() do
		local character = if player ~= localPlayer then player.Character else nil
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root == nil or not root:IsA("BasePart") then
			continue
		end
		local along = root.AssemblyLinearVelocity
		if Vector3.new(along.X, 0, along.Z).Magnitude < tram.speed * 0.6 then
			continue
		end
		for index = 2, CARS do
			local at = tram.frames[index]
			local offset = if at then at:PointToObjectSpace(root.Position) else nil
			-- Sitting players are higher than those who run beside the tram.
			if offset and math.abs(offset.X) < 2 and offset.Y > 2.3 and offset.Y < 5 and offset.Z > -2 and offset.Z < tram.speed * LAG_LIMIT then
				tram.lateGoal = math.clamp(tram.late + (offset.Z - SEATS[1].at.Z) / tram.speed, 0, LAG_LIMIT)
				return
			end
		end
	end
end

-- Riding ------------------------------------------------------------------------------------------------

local lastEnd = "" -- why the last ride ended, for the tests
local function endRide(push: boolean, why: string)
	lastEnd = why
	local current = ride
	if current == nil then
		return
	end
	ride = nil
	boardAfter = clock + 1
	current.mover:Destroy()
	current.turner:Destroy()
	current.tram.prompt.Enabled = false
	if current.humanoid.Parent then
		current.humanoid.Sit = false
	end
	if push and current.root.Parent then
		-- Off to the side of the way, never in front of the tram.
		local at = current.tram.frames[SEATS[current.seat].car]
		local side = if at then at.RightVector else Vector3.xAxis
		current.root.AssemblyLinearVelocity = Vector3.new(side.X * 14, 30, side.Z * 14)
		AudioController.play("world.pop", { volume = 0.6 })
	end
	TrafficController.left:Fire()
end

local function mayBoard(): boolean
	return ride == nil
		and clock >= boardAfter
		and State.getTutorialStep() >= N.tutorialDone
		and not ToyController.isRiding()
		and not TravelController.isTravelling()
		and CatchController.getPhase() == "Idle"
end

-- The nearest place where nobody sits, 0 without one. Other players are seen where they were a moment ago, so this is
-- only exact while the tram stands.
local function freeSeat(tram: TramState, from: Vector3): number
	local best, bestDistance = 0, N.boardRange + 6
	for seat = 1, math.min(N.seats, #SEATS) do
		local place = seatPlace(tram, seat)
		if place == nil then
			continue
		end
		local free = true
		for _, player in Players:GetPlayers() do
			local other = if player ~= localPlayer then player.Character else nil
			local otherRoot = other and other:FindFirstChild("HumanoidRootPart")
			if otherRoot and otherRoot:IsA("BasePart") and (otherRoot.Position - place).Magnitude < 1.6 then
				free = false
			end
		end
		local distance = (place - from).Magnitude
		if free and distance < bestDistance then
			best, bestDistance = seat, distance
		end
	end
	return best
end

-- Two players can press in the same moment and get the same place. While the tram stands, the one with the higher id moves on.
local function giveWay(current: Ride, place: Vector3)
	for _, player in Players:GetPlayers() do
		local other = if player.UserId < localPlayer.UserId then player.Character else nil
		local otherRoot = other and other:FindFirstChild("HumanoidRootPart")
		if otherRoot and otherRoot:IsA("BasePart") and (otherRoot.Position - place).Magnitude < 1.6 then
			local seat = freeSeat(current.tram, place)
			if seat > 0 then
				current.seat = seat
				current.before = nil
			end
			return
		end
	end
end

local function board(tram: TramState)
	local character = localPlayer.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not mayBoard() or humanoid == nil or humanoid.Health <= 0 or humanoid.Sit then
		return
	end
	if root == nil or not root:IsA("BasePart") or root.Anchored then
		return
	end
	local attachment = root:FindFirstChild("RootAttachment")
	if attachment == nil or not attachment:IsA("Attachment") then
		return
	end
	local best = freeSeat(tram, root.Position)
	if best == 0 then
		return
	end
	local mover = Instance.new("LinearVelocity")
	mover.Name = "StarPalsTramRide"
	mover.Attachment0 = attachment
	mover.RelativeTo = Enum.ActuatorRelativeTo.World
	mover.VelocityConstraintMode = Enum.VelocityConstraintMode.Vector
	mover.ForceLimitsEnabled = true
	mover.ForceLimitMode = Enum.ForceLimitMode.Magnitude
	mover.MaxForce = root.AssemblyMass * RIDE_FORCE
	mover.VectorVelocity = Vector3.zero
	mover.Parent = root
	local turner = Instance.new("AlignOrientation")
	turner.Name = "StarPalsTramTurn"
	turner.Mode = Enum.OrientationAlignmentMode.OneAttachment
	turner.Attachment0 = attachment
	turner.MaxTorque = root.AssemblyMass * 4000
	turner.Responsiveness = 25
	turner.CFrame = root.CFrame.Rotation
	turner.Parent = root
	humanoid.Sit = true
	ride = { tram = tram, seat = best, humanoid = humanoid, root = root, mover = mover, turner = turner, age = 0, lost = 0, before = nil, nextLook = clock + 0.4 }
	tram.prompt.Enabled = false -- comes back as "Hop off"
	AudioController.play("world.lift", { volume = 0.7 })
	local def = data and data.tram
	local plan = tramPlan
	if def and plan then
		local _, _, _, stop = Route.ride(plan, serverTime() + plan.period * (tram.number - 1) / def.trams)
		TrafficController.boarded:Fire(def.stops[stop].district)
	end
end

local function updateRide(current: Ride, step: number)
	current.age += step
	local root, humanoid = current.root, current.humanoid
	if not root:IsDescendantOf(Workspace) or humanoid.Health <= 0 or TravelController.isTravelling() then
		endRide(false, "gone")
		return
	end
	if (not humanoid.Sit and current.age > JUMP_GRACE) or CatchController.getPhase() ~= "Idle" then
		endRide(true, "jumped") -- jumped, or the player catches something
		return
	end
	local place = seatPlace(current.tram, current.seat)
	if place == nil or not current.tram.shown then
		endRide(false, "hidden")
		return
	end
	local before = current.before or place
	current.before = place
	if clock >= current.nextLook and (place - before).Magnitude < step then
		current.nextLook = clock + 0.4
		giveWay(current, place)
	end
	local drive = (place - before) / math.max(step, 1 / 240)
	-- Where it will be after this step without a correction, compared with the seat.
	local miss = place - (root.Position + drive * step)
	local pull = miss * HOLD
	if pull.Magnitude > GLIDE then
		pull = pull.Unit * GLIDE
	end
	current.mover.VectorVelocity = drive + pull
	current.turner.CFrame = current.tram.frames[SEATS[current.seat].car].Rotation
	current.lost = if miss.Magnitude > LOST_DISTANCE then current.lost + step else 0
	if current.lost > LOST_SECONDS then
		endRide(false, "lost")
	end
end

local function updatePrompts(def: Traffic.Tram)
	for _, tram in trams do
		local current = ride
		local text = if current and current.tram == tram then def.leave else def.prompt
		local wanted: boolean
		if current then
			wanted = current.tram == tram and current.age > 1
		else
			wanted = tram.shown and tram.speed < BOARD_SPEED and mayBoard()
		end
		if tram.prompt.ActionText ~= text then
			tram.prompt.ActionText = text
			wanted = false -- one moment off, the interface reads the text when a hint appears
		end
		if tram.prompt.Enabled ~= wanted then
			tram.prompt.Enabled = wanted
		end
	end
end

-- Movers --------------------------------------------------------------------------------------------------

local function hideMover(mover: MoverState)
	if mover.vehicle then
		show(mover.vehicle, false)
	end
	if mover.rider then
		CastBody.give(mover.rider)
		mover.rider = nil
	end
	mover.fresh = true
end

local function moverRider(mover: MoverState)
	local species = mover.def.rider
	if species == nil or mover.rider or building then
		return
	end
	building = true
	task.spawn(function()
		local body = CastBody.take(species, "tiny")
		building = false
		if body == nil then
			return
		end
		if mover.vehicle == nil or not mover.vehicle.shown then
			CastBody.give(body)
			return
		end
		CastBody.dress(body, nil)
		body.model.Name = "Rider"
		body.model.Parent = trafficFolder()
		mover.rider = body
	end)
end

local function updateMover(mover: MoverState, now: number, step: number)
	local def = mover.def
	local time = now + mover.offset
	local distance = if mover.plan then (Route.ride(mover.plan, time)) else time * def.speed
	local place, heading = headingAt(mover.route, distance)
	local position = origin + place
	local range = (position - viewer).Magnitude
	local limit = if def.look == "balloon" then N.balloonRange else N.moverRange
	if range > limit + (if mover.fresh then 0 else 15) or (def.extra and (slow or calm)) then
		hideMover(mover)
		return
	end
	local vehicle = mover.vehicle
	if vehicle == nil then
		vehicle = build(def.id, LOOKS[def.look](def.color), MODELS[def.look])
		mover.vehicle = vehicle
	end
	local shown = vehicle :: Vehicle
	show(shown, true)
	mover.skipped += step
	if range > NEAR and not mover.fresh and frame % 2 == 0 then
		return
	end
	local elapsed = mover.skipped
	mover.skipped = 0
	local floorY = position.Y
	if not def.fixed then
		floorY = groundAt(position)
		floorY = if mover.fresh then floorY else mover.floorY + (floorY - mover.floorY) * ease(12, elapsed)
	end
	mover.fresh = false
	mover.floorY = floorY
	mover.position = position
	local bob, sway = 0, 0
	if not calm then
		if def.fixed then
			bob, sway = math.sin(now * 0.9 + mover.offset) * 0.35, math.sin(now * 0.7 + mover.offset) * 0.05
		elseif not ROLLS[def.look] then
			bob, sway = math.abs(math.sin(now * 5)) * 0.12, math.sin(now * 5) * 0.03
		end
	end
	local at = CFrame.new(position.X, floorY + def.hover + bob, position.Z) * heading * CFrame.Angles(0, 0, sway)
	draw(shown, at)
	local rider = mover.rider
	if rider then
		CastBody.setDetails(rider, range < DETAIL_RANGE)
		CastBody.draw(rider, at * RIDER_AT[def.look], 1, if range < 25 then 1 else 0, if calm then 0 else clock, moveParts, moveFrames)
	else
		moverRider(mover)
	end
end

-- Visitor rocket -----------------------------------------------------------------------------------------------

local function newRocket()
	local paint = ROCKET_COLORS[1]
	local vehicle = build("VisitorRocket", {
		{ size = Vector3.new(4, 6.4, 4), at = CFrame.new(0, 4.6, 0), color = CREAM },
		{ size = Vector3.new(3.2, 3, 3.2), at = CFrame.new(0, 6.9, 0), color = paint },
		{ size = Vector3.new(1.7, 1.7, 0.5), at = CFrame.new(0, 5, -1.9), color = SKY },
		{ size = Vector3.new(1, 2.8, 1.8), at = CFrame.Angles(0, math.rad(60), 0) * CFrame.new(0, 1.9, -1.9), color = paint },
		{ size = Vector3.new(1, 2.8, 1.8), at = CFrame.Angles(0, math.rad(180), 0) * CFrame.new(0, 1.9, -1.9), color = paint },
		{ size = Vector3.new(1, 2.8, 1.8), at = CFrame.Angles(0, math.rad(300), 0) * CFrame.new(0, 1.9, -1.9), color = paint },
		{ size = Vector3.one * 0.6, at = CFrame.new(0, 8.7, 0), color = LANTERN, material = NEON },
		{ size = Vector3.new(1.7, 3.4, 1.7), at = CFrame.new(0, -0.4, 0), color = rgb(255, 206, 226), material = NEON },
	}, "rocket")
	local parts = vehicle.parts
	if #parts == 8 then
		rocket = { vehicle = vehicle, flame = parts[8], paint = { parts[2], parts[4], parts[5], parts[6] } }
		return
	end
	-- the real model: unpainted, and a flame of its own
	local flame = Fx.egg("Flame", Vector3.new(1.9, 4.6, 1.9), rgb(255, 196, 120), NEON)
	flame.Parent = vehicle.model
	table.insert(parts, flame)
	table.insert(vehicle.offsets, CFrame.new(0, -0.6, 0))
	rocket = { vehicle = vehicle, flame = flame, paint = {} }
end

local function dropGuests(index: number)
	local group = guests[index]
	guests[index] = nil
	if group then
		for _, guest in group do
			CastBody.give(guest.body)
		end
	end
end

local function addGuest(index: number, species: string)
	building = true
	task.spawn(function()
		local body = CastBody.take(species, "normal")
		building = false
		local group = guests[index]
		if body == nil then
			return
		end
		if group == nil then
			CastBody.give(body)
			return
		end
		CastBody.dress(body, "helmet") -- travellers, not from here
		body.model.Name = "RocketGuest"
		table.insert(group, { body = body, position = viewer, yaw = 0, floorY = 0, fresh = true })
	end)
end

local function updateGuests(def: Traffic.Rockets, index: number, now: number, step: number)
	local route = guestRoute
	local begins, duration = Route.visit(def.plan, index, def.out)
	local elapsed = now - begins
	local near = (origin + def.berth - viewer).Magnitude < N.guestRange
	if route == nil or not near or elapsed < 0 or elapsed > duration then
		dropGuests(index)
		return
	end
	local crew = def.groups[index % #def.groups + 1]
	local size = if slow or calm then 1 else #crew
	local group = guests[index]
	if group == nil then
		group = {}
		guests[index] = group
	end
	local party = group :: { Guest }
	if #party < size and not building then
		addGuest(index, crew[#party + 1])
	end
	for number, guest in party do
		-- One after the other, and all back in time.
		local late = (number - 1) * 0.9
		local distance, stop = Route.stroll(route.length, guestStops, def.speed, duration - (#crew - 1) * 0.9, elapsed - late)
		local place, direction = Route.at(route, distance, 1.5)
		local position = origin + place
		local side = (number - 1 - (#crew - 1) / 2) * (if stop then 2.6 else 1)
		position += Vector3.new(-direction.Z, 0, direction.X) * side
		local floorY = groundAt(position)
		if math.abs(floorY - origin.Y - place.Y) > 2.5 then
			floorY = origin.Y + place.Y -- on top of something: rather through the grass than on the roof
		end
		local yaw = math.atan2(-direction.X, -direction.Z)
		local wave = 0
		local toPlayer = Vector3.new(position.X - viewer.X, 0, position.Z - viewer.Z)
		if stop then
			yaw += math.sin(now * 0.6 + number) * 1.1 -- looks around, everything is new
			if hasBody and toPlayer.Magnitude < 14 then
				yaw, wave = math.atan2(toPlayer.X, toPlayer.Z), 1
			end
		end
		if guest.fresh then
			guest.floorY, guest.yaw, guest.position = floorY, yaw, position
		end
		position = guest.position:Lerp(position, ease(6, step)) -- side by side at a stop, close together on the way
		guest.floorY += (floorY - guest.floorY) * ease(12, step)
		guest.yaw += ((yaw - guest.yaw + math.pi) % (2 * math.pi) - math.pi) * ease(8, step)
		guest.position = position
		-- A little jump out of the door and back in.
		local door = math.min(distance, route.length - distance) / 4
		local lift = if door < 1 then 4 * door * (1 - door) * 2 else 0
		local at = CFrame.new(position.X, guest.floorY + lift, position.Z) * CFrame.Angles(0, guest.yaw, 0)
		if not calm then
			at *= Motion.offset(guest.body.motion, clock + number, if stop then 0.6 else 1.4)
		end
		CastBody.setDetails(guest.body, (position - viewer).Magnitude < DETAIL_RANGE)
		CastBody.draw(guest.body, at, 1, wave, if calm then 0 else clock, moveParts, moveFrames)
		if guest.fresh then
			guest.fresh = false
			guest.body.model.Parent = trafficFolder()
		end
	end
end

local function updateRocket(def: Traffic.Rockets, now: number, step: number)
	local flight = Route.flight(def.plan, now)
	for index in table.clone(guests) do
		if index ~= flight.index and index ~= flight.index - 1 then
			dropGuests(index)
		end
	end
	updateGuests(def, flight.index, now, step)
	updateGuests(def, flight.index - 1, now, step)

	local berth = origin + def.berth
	local near = (berth - viewer).Magnitude < N.rocketRange
	if rocket == nil then
		if not near then
			return
		end
		newRocket()
	end
	local current = rocket :: { vehicle: Vehicle, flame: BasePart, paint: { BasePart } }
	if flight.phase ~= rocketPhase then
		if flight.phase == "landing" or not current.vehicle.shown then
			local color = ROCKET_COLORS[flight.index % #ROCKET_COLORS + 1]
			for _, part in current.paint do
				part.Color = color
			end
		end
		if near and flight.phase == "parked" and rocketPhase == "landing" then
			cloud(berth, 16)
			sound("travel.land", berth, 130, 0.5)
		elseif near and flight.phase == "leaving" and rocketPhase == "parked" then
			cloud(berth, 16)
			sound("travel.launch", berth, 130, 0.45)
		end
		rocketPhase = flight.phase
	end
	if flight.phase == "away" or not near then
		show(current.vehicle, false)
		return
	end
	local height = 0
	if flight.phase == "landing" then
		height = def.height * (1 - flight.progress) ^ 2
	elseif flight.phase == "leaving" then
		height = def.height * flight.progress ^ 2.2
	end
	local flying = flight.phase ~= "parked"
	local flicker = if calm then 0.2 else 0.2 + 0.15 * math.sin(clock * 22)
	current.flame.Transparency = if flying then flicker else 1
	local sway = if calm or not flying then 0 else math.sin(now * 1.7) * 0.05 * math.min(1, height / 20)
	show(current.vehicle, true)
	draw(current.vehicle, CFrame.new(berth + Vector3.new(0, height, 0)) * CFrame.Angles(0, math.rad(def.yaw), 0) * CFrame.Angles(sway, 0, sway))
end

-- Site ------------------------------------------------------------------------------------------------------------

local function clearSite()
	endRide(false, "asked")
	for _, tram in trams do
		showTram(tram, false)
		for _, car in tram.cars do
			car.model:Destroy()
		end
	end
	table.clear(trams)
	for _, mover in movers do
		hideMover(mover)
		if mover.vehicle then
			mover.vehicle.model:Destroy()
		end
	end
	table.clear(movers)
	for index in table.clone(guests) do
		dropGuests(index)
	end
	if rocket then
		show(rocket.vehicle, false)
	end
	rocketPhase = "away"
	tramRoute, tramPlan, guestRoute = nil, nil, nil
	data = nil
end

local function openSite(info: Traffic.Site)
	data = info
	local tram = info.tram
	if tram then
		local route = Route.new(tram.points, true)
		local stops: { number } = {}
		for _, stop in tram.stops do
			table.insert(stops, Route.nearest(route, stop.at))
		end
		tramRoute = route
		tramPlan = Route.timetable(route.length, stops, tram.speed, tram.ramp, tram.wait)
		for number = 1, tram.trams do
			table.insert(trams, newTram(tram, number))
		end
	end
	local rockets = info.rockets
	if rockets then
		local route = Route.new(rockets.way, true)
		guestRoute = route
		guestStops = {}
		for _, index in rockets.stops do
			table.insert(guestStops, route.starts[index])
		end
	end
	for index, def in info.movers do
		local route = Route.new(def.points, true)
		local plan: Route.Timetable? = nil
		if #def.stops > 0 then
			local stops: { number } = {}
			for _, point in def.stops do
				table.insert(stops, route.starts[point])
			end
			plan = Route.timetable(route.length, stops, def.speed, 1.2, def.wait)
		end
		table.insert(movers, {
			def = def, route = route, plan = plan, offset = index * 17, vehicle = nil, rider = nil,
			position = Vector3.zero, floorY = 0, fresh = true, skipped = 0,
		})
	end
end

local function report(now: number) -- for tests, see docs/integration/scenes-traffic.md
	local holder = trafficFolder()
	holder:SetAttribute("Riding", if ride then ride.tram.number else 0)
	for _, tram in trams do
		if tram.frames[2] then
			holder:SetAttribute(`Tram{tram.number}`, tram.frames[2].Position)
			holder:SetAttribute(`Tram{tram.number}Speed`, tram.speed)
		end
	end
	local rockets = data and data.rockets
	if rockets then
		local flight = Route.flight(rockets.plan, now)
		holder:SetAttribute("RocketPhase", flight.phase)
		local start = Route.flightStart(rockets.plan, flight.index)
		if start <= now then
			start = Route.flightStart(rockets.plan, flight.index + 1)
		end
		holder:SetAttribute("NextLanding", start - now)
	end
	local walking = 0
	for _, group in guests do
		walking += #group
	end
	holder:SetAttribute("Guests", walking)
	local driving = 0
	for _, mover in movers do
		driving += if mover.vehicle and mover.vehicle.shown then 1 else 0
	end
	holder:SetAttribute("Movers", driving)
	-- SP_DebugTram = 1 or 2 gets on without a key, 0 gets off.
	local wish = Workspace:GetAttribute("SP_DebugTram")
	if type(wish) == "number" then
		Workspace:SetAttribute("SP_DebugTram", nil)
		if wish == 0 then
			endRide(true, "asked")
		elseif trams[wish] and trams[wish].shown then
			board(trams[wish])
		end
	end
end

local function scan(now: number)
	slow = if slow then frameTime > FAST_FRAME else frameTime > SLOW_FRAME
	calm = Motion.isReduced()
	local siteId = State.getSite()
	local def = Sites.byId[siteId]
	local world = Workspace:FindFirstChild("World")
	local here = world and world:FindFirstChild(siteId)
	if siteId ~= site or here == nil or def == nil then
		clearSite()
		site = ""
		if here == nil or def == nil then
			return
		end
		site = siteId
		origin = def.origin
		local info = Traffic.sites[siteId]
		if info then
			openSite(info)
		end
	end
	groundParams.FilterDescendantsInstances = { Workspace.Terrain :: Instance, here :: Instance }
	local tram = data and data.tram
	if tram then
		for _, state in trams do
			measureLate(state)
		end
		updatePrompts(tram)
	end
	if RunService:IsStudio() then
		report(now)
	end
end

-- Every step --------------------------------------------------------------------------------------------------------

local function onStep(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	frame += 1
	frameTime += (step - frameTime) * 0.02
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	hasBody = false
	if root and root:IsA("BasePart") then
		viewer = root.Position
		hasBody = true
	else
		local camera = Workspace.CurrentCamera
		if camera then
			viewer = camera.CFrame.Position
		end
	end
	local now = serverTime()
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan(now)
	end
	local info = data
	if info == nil then
		return
	end
	if info.tram then
		for _, tram in trams do
			updateTram(tram, info.tram, now, step)
		end
	end
	if ride then
		updateRide(ride, step)
	end
	if info.rockets then
		updateRocket(info.rockets, now, step)
	end
	for _, mover in movers do
		updateMover(mover, now, step)
	end
	if #moveParts > 0 then
		Workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveFrames)
	end
end

-- Public --------------------------------------------------------------------------------------------------------------

-- Where riders of this tram sit right now, all places; for the test of the way.
function TrafficController.getSeats(): { Vector3 }
	local list = {}
	if ride then
		for seat = 1, math.min(N.seats, #SEATS) do
			local place = seatPlace(ride.tram, seat)
			if place then
				table.insert(list, place)
			end
		end
	end
	return list
end

function TrafficController.getLastEnd(): string
	return lastEnd
end

function TrafficController.isRiding(): boolean
	return ride ~= nil
end

-- Lets the player get off, for example before a cutscene.
function TrafficController.leave()
	endRide(true, "asked")
end

export type NextStop = { name: string, district: string, seconds: number, standing: boolean }

-- The stop the player's tram stands at or drives to, or nil without a ride. For a sign in the interface.
function TrafficController.getNextStop(): NextStop?
	local current, plan = ride, tramPlan
	local def = data and data.tram
	if current == nil or plan == nil or def == nil then
		return nil
	end
	local time = serverTime() + plan.period * (current.tram.number - 1) / def.trams
	local _, _, standing, stop, left = Route.ride(plan, time)
	local info = def.stops[stop]
	return { name = info.name, district = info.district, seconds = left, standing = standing ~= nil }
end

function TrafficController.start()
	if started then
		return
	end
	started = true
	local carrier = Fx.carrier("TrafficPuff")
	local emitter = Fx.emitter("Puff", carrier, { texture = nil, size = 1.6, lifetime = 0.9, speed = 11, gravity = 1, glow = 0.2, fade = 0.2 })
	emitter.Color = ColorSequence.new(CREAM)
	puffCarrier, puff = carrier, emitter
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt)
		for _, tram in trams do
			if tram.prompt == prompt then
				if ride then
					endRide(true, "asked")
				else
					board(tram)
				end
				return
			end
		end
	end)
	UserInputService.JumpRequest:Connect(function()
		if ride and ride.age > JUMP_GRACE then
			endRide(true, "asked")
		end
	end)
	TravelController.travelStarted:Connect(function()
		endRide(false, "asked")
	end)
	localPlayer.CharacterRemoving:Connect(function()
		endRide(false, "asked")
	end)
	RunService.PreSimulation:Connect(Cost.wrap("Traffic", onStep))
end

return TrafficController
