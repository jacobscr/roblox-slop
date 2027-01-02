--!strict
-- The own rocket on this client: input, physics and the state machine. The rules are in Shared/Logic/FlightSim, the
-- server (FlightService) decides about rockets, transitions, landings and where the ship may be.
--
--   OnFoot -> Boarding -> Ascent -> SiteFlight -> EntryToSpace -> SpaceFlight <-> Catching
--   SpaceFlight -> EntryToSite (or Autopilot) -> Descent -> SiteFlight -> Landing -> Landed -> OnFoot
--
-- One PreSimulation connection while the player sits in a rocket, none on foot. Everything that yields belongs to a
-- `flight` table and compares it afterwards, so an old thread can never steer a new flight.

local CollectionService = game:GetService("CollectionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Flight = require(Shared.Config.Flight)
local Sites = require(Shared.Config.Sites)
local FlightSim = require(Shared.Logic.FlightSim)
local ShipFit = require(Shared.Logic.ShipFit)
local SiteAccess = require(Shared.Logic.SiteAccess)

local Net = require(script.Parent.Parent.Net) :: any
local State = require(script.Parent.Parent.State) :: any -- setInSpace comes from docs/integration/flight.md
local Request = require(script.Parent.Parent.Util.Request)
local AudioController = require(script.Parent.AudioController)
local CatchController = require(script.Parent.CatchController)
local EntryFxController = require(script.Parent.EntryFxController)
local InputController = require(script.Parent.InputController)
local SpotController = require(script.Parent.SpotController) :: any -- setOverride, same document

export type FlightState =
	"OnFoot"
	| "Boarding"
	| "Ascent"
	| "SiteFlight"
	| "EntryToSpace"
	| "SpaceFlight"
	| "Catching"
	| "EntryToSite"
	| "Autopilot"
	| "Descent"
	| "Landing"
	| "Landed"
export type Held = "boost" | "brake" | "go"
export type Button = "catch" | "land" | "autoLand" | "home" | "space"
export type Mark = { kind: "gate" | "pad", id: string, siteId: string, position: Vector3, locked: boolean, risky: boolean, taken: boolean }

type FlightData = {
	model: Model,
	hull: BasePart,
	drive: LinearVelocity,
	align: AlignOrientation,
	stand: number,
	tier: number,
	siteId: string?, -- nil in space
	sim: FlightSim.State,
	limits: FlightSim.Limits,
	commanded: Vector3, -- velocity of the last frame
	bumpedAt: number,
	climbTo: number, -- world height that ends Ascent
	climbUntil: number, -- os.clock(); an ascent never takes longer
	climbOut: boolean, -- Ascent goes on into space
	exitArmed: boolean, -- was below the clouds since the last entry
	autoLand: boolean, -- land right after the descent
	pad: Mark?,
	landTries: number,
	mayBreakOff: boolean, -- boost was up since the landing began
	isHoming: boolean, -- goHome is running
	landingSince: number,
	calling: boolean, -- a landing request is on its way
	hold: CFrame?, -- Catching: the ship stays exactly here
	tip: Attachment?, -- start of the beam
	connection: RBXScriptConnection?,
}

local POLL = 0.25
local TOAST_PAUSE = 5
local RISK_RANGE = 350 -- studs in front of a gate the ship is not made for: last chance to turn
local BUMP_PAUSE = 0.35
local ASCENT_LIMIT = 7

local localPlayer = Players.LocalPlayer :: Player

local FlightController = {}

FlightController.stateChanged = Signal.new() :: Signal.Signal<FlightState, FlightState> -- new, old
FlightController.zoneChanged = Signal.new() :: Signal.Signal<string?> -- spot id in space, nil elsewhere
FlightController.siteReached = Signal.new() :: Signal.Signal<string> -- the clouds open above this site
FlightController.landed = Signal.new() :: Signal.Signal<string, boolean> -- site id, first time
FlightController.bumped = Signal.new() :: Signal.Signal<>

local started = false
local state: FlightState = "OnFoot"
local flight: FlightData? = nil
local context: InputContext? = nil
local steerKeys: InputAction? = nil
local steerStick: InputAction? = nil
local held: { [string]: boolean } = {} -- "boost.key", "boost.ui", ...
local touchSteer: Vector2? = nil
local zoneId: string? = nil
local zoneLocked = false
local marks: { Mark } = {}
local gateBlockedUntil: { [string]: number } = {}
local gateArmed: { [string]: boolean } = {}
local catchWantedUntil = 0
local speedMult = 1
local lastPoll = 0
local nextToastAt: { [string]: number } = {}

local function setState(new: FlightState)
	if state == new then
		return
	end
	local old = state
	state = new
	FlightController.stateChanged:Fire(new, old)
end

-- Same hint at most every few seconds.
local function hint(key: string, values: { [string]: string | number }?)
	local now = os.clock()
	if now >= (nextToastAt[key] or 0) then
		nextToastAt[key] = now + TOAST_PAUSE
		State.showToast("info", key, values)
	end
end

-- World -------------------------------------------------------------------------

local function placeOf(instance: Instance): CFrame?
	if instance:IsA("BasePart") then
		return instance.CFrame
	elseif instance:IsA("Model") then
		return instance:GetPivot()
	elseif instance:IsA("Attachment") then
		return instance.WorldCFrame
	end
	return nil
end

local function numberOf(instance: Instance, name: string, default: number): number
	local value = instance:GetAttribute(name)
	return if type(value) == "number" then value else default
end

local function origin(siteId: string): Vector3
	return Sites.byId[siteId].origin
end

-- Does another rocket stand on this pad? Empty ones are stored after Flight.landing.parkTime.
local function isTaken(position: Vector3): boolean
	local folder = Workspace:FindFirstChild(Flight.folder)
	if folder == nil then
		return false
	end
	for _, model in folder:GetChildren() do
		local hull = if model:IsA("Model") then model.PrimaryPart else nil
		if hull and model:GetAttribute("OwnerId") ~= localPlayer.UserId then
			if (hull.Position - position).Magnitude <= Flight.landing.padRadius + 6 then
				return true
			end
		end
	end
	return false
end

local function padMarks(siteId: string): { Mark }
	local list: { Mark } = {}
	for _, instance in CollectionService:GetTagged(Flight.tags.pad) do
		if instance:GetAttribute("SiteId") == siteId and instance:IsDescendantOf(Workspace) then
			local surface = instance:GetAttribute("Surface") -- written by the server
			if typeof(surface) == "CFrame" then
				table.insert(list, {
					kind = "pad",
					id = tostring(instance:GetAttribute("PadId")),
					siteId = siteId,
					position = surface.Position,
					locked = false,
					risky = false,
					taken = isTaken(surface.Position),
				})
			end
		end
	end
	return list
end

local function gateRadius(siteId: string): number
	for _, instance in CollectionService:GetTagged(Flight.tags.gate) do
		if instance:GetAttribute("SiteId") == siteId then
			return numberOf(instance, "Radius", Flight.space.gateRadius)
		end
	end
	return Flight.space.gateRadius
end

local function gateMarks(tier: number): { Mark }
	local list: { Mark } = {}
	for _, instance in CollectionService:GetTagged(Flight.tags.gate) do
		local place = placeOf(instance)
		local siteId = instance:GetAttribute("SiteId")
		if place and type(siteId) == "string" and Sites.byId[siteId] and instance:IsDescendantOf(Workspace) then
			table.insert(list, {
				kind = "gate",
				id = siteId,
				siteId = siteId,
				position = place.Position,
				locked = not SiteAccess.isOpen(siteId),
				risky = ShipFit.missing(tier, siteId) > 0, -- open, but the ship is not made for it
				taken = false,
			})
		end
	end
	return list
end

local function spaceZones(): { FlightSim.Zone }
	local list: { FlightSim.Zone } = {}
	local function collect(tag: string, attribute: string, priority: number)
		for _, instance in CollectionService:GetTagged(tag) do
			local place = placeOf(instance)
			local id = instance:GetAttribute(attribute)
			if place and type(id) == "string" and instance:IsDescendantOf(Workspace) then
				table.insert(list, {
					id = id,
					position = place.Position,
					radius = numberOf(instance, "Radius", 90),
					inner = numberOf(instance, "Inner", 0),
					minRocket = numberOf(instance, "MinRocket", 0),
					priority = priority,
				})
			end
		end
	end
	collect(Flight.tags.zone, "ZoneId", 0)
	collect(Flight.tags.spot, "SpotId", 1)
	return list
end

-- A pad and solid ground around the middle: enough to open the deck without showing a hole.
local function isSiteReady(siteId: string): boolean
	if #padMarks(siteId) == 0 then
		return false
	end
	local params = RaycastParams.new()
	local ignored: { Instance } = {}
	if flight then
		table.insert(ignored, flight.model)
	end
	if localPlayer.Character then
		table.insert(ignored, localPlayer.Character)
	end
	params.FilterDescendantsInstances = ignored
	local from = origin(siteId) + Vector3.new(0, Flight.site.deck - 40, 0)
	for _, offset in { Vector3.zero, Vector3.new(90, 0, 0), Vector3.new(-90, 0, 0), Vector3.new(0, 0, 90), Vector3.new(0, 0, -90) } do
		if Workspace:Raycast(from + offset, Vector3.new(0, -Flight.site.deck - 60, 0), params) == nil then
			return false
		end
	end
	return true
end

-- Input -----------------------------------------------------------------------------

local function isHeld(name: Held): boolean
	return held[name .. ".key"] == true or held[name .. ".ui"] == true
end

local function releaseInput()
	table.clear(held)
	touchSteer = nil
end

local function mayControl(): boolean
	return not InputController.isMenuOpen() and UserInputService:GetFocusedTextBox() == nil
end

-- Mouse: while W or boost is held, the ship turns towards the pointer.
local function cursorSteer(): Vector2
	local camera = Workspace.CurrentCamera
	if camera == nil or not UserInputService.MouseEnabled then
		return Vector2.zero
	end
	local size = camera.ViewportSize
	local offset = UserInputService:GetMouseLocation() - size / 2
	local reach = math.max(1, size.Y / 2 * Flight.handling.cursorReach)
	return Vector2.new(offset.X / reach, -offset.Y / reach)
end

local byCursor = false -- the pointer steers right now

local function readInput(): FlightSim.Input
	byCursor = false
	if not mayControl() then
		return { steer = Vector2.zero, go = false, boost = false, brake = true } -- an open window stops the ship
	end
	local go, boost, brake = isHeld("go"), isHeld("boost"), isHeld("brake")
	local steer = Vector2.zero
	local touch = touchSteer
	if touch then
		return { steer = touch, go = true, boost = boost, brake = brake } -- one thumb: touching means flying
	end
	local stick = if steerStick then steerStick:GetState() else nil
	if typeof(stick) == "Vector2" and stick.Magnitude > Flight.handling.deadZone then
		return { steer = stick, go = true, boost = boost, brake = brake }
	end
	local keys = if steerKeys then steerKeys:GetState() else nil
	if typeof(keys) == "Vector2" then
		steer = keys
	end
	if steer.Magnitude < 0.01 and (go or boost) and InputController.kind() == "keyboard" then
		steer = cursorSteer()
		byCursor = true
	end
	return { steer = steer, go = go, boost = boost, brake = brake }
end

local function wantsToMove(input: FlightSim.Input): boolean
	return (input.go or input.boost) and not input.brake
end

local function refreshInput()
	if context then
		context.Enabled = state ~= "OnFoot" and mayControl()
	end
end

-- Spot in space ------------------------------------------------------------------------

-- SpotController looks for spots on the ground. In a rocket this controller says where the player is instead.
local function setSpot(id: string?)
	SpotController.setOverride({
		id = id,
		anchor = function(): CFrame?
			local current = flight
			if current == nil then
				return nil
			end
			local at = current.hold or current.hull.CFrame
			local ahead = current.hull.Size.Z / 2 + Flight.catching.ahead
			return CFrame.new(at * Vector3.new(0, -Flight.catching.below, -ahead))
		end,
	})
end

local function setZone(id: string?, locked: boolean)
	zoneLocked = locked
	if zoneId ~= id then
		zoneId = id
		FlightController.zoneChanged:Fire(id)
	end
end

-- Physics ----------------------------------------------------------------------------------

local function command(current: FlightData, velocity: Vector3)
	current.commanded = velocity
	current.drive.VectorVelocity = velocity
	current.align.CFrame = FlightSim.orientation(current.sim)
end

local function resync(current: FlightData, look: Vector3?)
	local energy = current.sim.energy
	current.sim = FlightSim.newState(look or current.hull.CFrame.LookVector)
	current.sim.energy = energy
	command(current, Vector3.zero) -- the new sim stands still as well
	current.bumpedAt = os.clock() -- no bump check on the frames of a jump
end

local function freeState(current: FlightData): FlightState
	return if current.siteId then "SiteFlight" else "SpaceFlight"
end

local release: () -> ()
local goToSpace: (current: FlightData) -> ()
local goToSite: (current: FlightData, siteId: string, isAuto: boolean) -> ()
local goHome: (current: FlightData) -> ()
local setDown: (current: FlightData) -> ()

local function startLanding(current: FlightData, wanted: Mark?)
	local site = current.siteId or Flight.space.siteId
	local best, bestScore = wanted, math.huge
	if best == nil then
		for _, mark in padMarks(site) do
			local score = (mark.position - current.hull.Position).Magnitude + (if mark.taken then 1e5 else 0)
			if score < bestScore then
				best, bestScore = mark, score
			end
		end
	end
	if best == nil then
		goHome(current) -- no pad has arrived here; the server knows one
		return
	end
	current.pad = best
	current.landingSince = os.clock()
	current.mayBreakOff = false
	setState("Landing")
end

local function freeFlight(current: FlightData, deltaTime: number)
	local input = readInput()
	local position = current.hull.Position
	if catchWantedUntil > 0 then
		if os.clock() > catchWantedUntil or input.boost then
			catchWantedUntil = 0
		else
			input.go, input.boost, input.brake = false, false, true
		end
	end
	local sim = current.sim
	if os.clock() - current.bumpedAt > BUMP_PAUSE then
		local bounced, hit = FlightSim.softBounce(current.commanded, current.hull.AssemblyLinearVelocity)
		if hit then
			sim.velocity = bounced
			current.bumpedAt = os.clock()
			AudioController.haptic("tick")
			FlightController.bumped:Fire()
		end
	end
	-- A rocket bought at the station flies at once; its shape follows at the next take-off.
	current.tier = math.max(current.tier, math.min(State.getStats().rocketTier, #Flight.rockets - 1))
	current.limits = FlightSim.limits(current.tier, current.siteId == nil, speedMult)
	FlightSim.step(sim, current.limits, input, deltaTime)

	local velocity = sim.velocity
	if current.siteId then
		local offset = position - origin(current.siteId)
		local strength
		velocity, strength = FlightSim.siteBounds(velocity, offset, nil)
		if strength > 0.35 then
			hint("flight.edge.site")
		end
		if offset.Y < Flight.site.deck then
			current.exitArmed = true
		elseif current.exitArmed and offset.Y >= Flight.site.exit then
			goToSpace(current)
			return
		end
		if offset.Y > Flight.site.exit then
			velocity = Vector3.new(velocity.X, math.min(velocity.Y, (Flight.site.ceiling - 60 - offset.Y) * 2), velocity.Z)
		end
		-- Slow and right above a pad: that is a landing.
		if not wantsToMove(input) then
			for _, mark in marks do
				local rest = mark.position + Vector3.new(0, current.stand, 0)
				if mark.kind == "pad" and not mark.taken and FlightSim.settles(position, rest, velocity.Magnitude) then
					startLanding(current, mark)
					return
				end
			end
		end
	else
		local edge, range
		velocity, edge, range = FlightSim.spaceBounds(velocity, position, current.tier)
		if range > 0.2 then
			hint("flight.edge.range")
		elseif edge > 0.2 then
			hint("flight.edge.space")
		end
	end
	command(current, velocity)
end

local function scriptedFlight(current: FlightData, deltaTime: number)
	local position = current.hull.Position
	local sim = current.sim
	local calm = { steer = Vector2.zero, go = false, boost = false, brake = true }
	local input = if state == "Ascent" or state == "Descent" then readInput() else calm
	-- The player may already look around; the way up and down is flown for them.
	FlightSim.turn(sim, current.limits, FlightSim.cleanSteer(Vector2.new(input.steer.X, 0)), deltaTime)
	local velocity = Vector3.zero

	if state == "Ascent" then
		local left = current.climbTo - position.Y
		velocity = Vector3.new(0, if current.climbOut then Flight.launch.climb else math.clamp(left * 2, 8, Flight.launch.speed), 0)
		if left <= 2 then
			if current.climbOut then
				goToSpace(current)
				return
			end
			setState(freeState(current))
		elseif os.clock() > current.climbUntil or (current.climbOut and input.brake) then
			-- Stuck under something, or the player changed their mind.
			setState(freeState(current))
		end
	elseif state == "Descent" and current.siteId then
		local offset = position - origin(current.siteId)
		local closed = EntryFxController.isDeckClosed()
		velocity = Vector3.new(0, -Flight.launch.descend, 0)
		if closed then
			velocity = (FlightSim.siteBounds(velocity, offset, Flight.site.deck + Flight.site.deckClear))
		elseif offset.Y <= Flight.site.deck - Flight.site.deckClear then
			current.exitArmed = true
			if current.autoLand then
				startLanding(current, nil)
			else
				setState("SiteFlight")
			end
			return
		end
	elseif state == "Landing" then
		local pad = current.pad
		if pad and not current.calling then
			local rest = pad.position + Vector3.new(0, current.stand, 0)
			local ground = if current.siteId then origin(current.siteId).Y else pad.position.Y - 1000
			local isDown
			velocity, isDown = FlightSim.autoLand(position, rest, ground)
			if isDown then
				current.calling = true
				task.spawn(setDown, current)
			elseif os.clock() - current.landingSince > Flight.landing.stuckAfter then
				goHome(current)
				return
			end
			-- A fresh press on boost breaks off a landing.
			local boost = readInput().boost
			if not boost then
				current.mayBreakOff = true
			elseif current.mayBreakOff and not current.calling then
				current.autoLand = false
				current.landTries = 0
				setState(freeState(current))
			end
		end
	elseif state == "EntryToSpace" then
		velocity = Vector3.new(0, Flight.launch.climb * 0.6, 0)
	elseif state == "EntryToSite" and not EntryFxController.isCovered() then
		velocity = current.commanded * math.exp(-1.2 * deltaTime) -- keeps gliding into the glow
	end
	-- Speed changes softly; only a hold is exact.
	local eased = current.commanded:Lerp(velocity, FlightSim.blend(5, deltaTime))
	command(current, if velocity == Vector3.zero and eased.Magnitude < 1 then velocity else eased)
	sim.velocity = current.commanded -- free flight goes on from here
end

local function isSteady(current: FlightData): boolean
	return current.hull.AssemblyLinearVelocity.Magnitude <= Flight.catching.maxSpeed
end

-- A few times per second: marks for the HUD, zone, gates, "holding still".
local function poll(current: FlightData)
	local position = current.hull.Position
	if current.siteId then
		marks = padMarks(current.siteId)
		setZone(nil, false)
		setSpot(nil)
		return
	elseif state ~= "SpaceFlight" and state ~= "Catching" then
		setSpot(nil)
		return
	end

	marks = gateMarks(current.tier)
	for _, mark in padMarks(Flight.space.siteId) do
		table.insert(marks, mark)
	end
	if state == "SpaceFlight" then
		for _, mark in marks do
			if mark.kind ~= "gate" then
				continue
			end
			local radius = gateRadius(mark.siteId)
			local distance = (mark.position - position).Magnitude
			if distance > radius + Flight.space.gateRearm then
				gateArmed[mark.siteId] = true
			elseif distance <= radius and gateArmed[mark.siteId] ~= false and os.clock() >= (gateBlockedUntil[mark.siteId] or 0) then
				if mark.locked then
					gateBlockedUntil[mark.siteId] = os.clock() + Flight.entry.retry
					hint("flight.notOpen", { name = Sites.byId[mark.siteId].name })
				else
					task.spawn(goToSite, current, mark.siteId, false)
					return
				end
			elseif distance <= RISK_RANGE and mark.risky and not mark.locked then
				local site = Sites.byId[mark.siteId]
				if site.ship then
					hint("flight.risky", { name = site.name, part = site.ship.part })
				end
			end
		end
	end

	local id, locked, blocked = FlightSim.pickZone(position, current.tier, spaceZones())
	if id == nil and not blocked then
		id = Flight.space.openZone
	end
	setZone(id, locked)
	if locked and state == "SpaceFlight" then
		hint("flight.zoneLocked")
	end
	if state == "Catching" then
		return -- the running catch keeps its spot
	end
	-- Without the space design in Config/Sites there is nothing to catch, only to fly.
	local usable = id ~= nil and not locked and isSteady(current) and Sites.spots.byId[id] ~= nil
	setSpot(if usable then id else nil)
	if usable and catchWantedUntil > 0 and SpotController.getCurrent() == id then
		catchWantedUntil = 0
		CatchController.lure()
	elseif catchWantedUntil > 0 and (locked or id == nil) then
		catchWantedUntil = 0
		hint("flight.noCatch")
	end
end

local function onStep(deltaTime: number)
	local current = flight
	if current == nil then
		return
	end
	if not current.hull:IsDescendantOf(Workspace) then
		return -- streamed out or destroyed; the server ends the flight or it comes back
	end
	if ProximityPromptService.Enabled then
		ProximityPromptService.Enabled = false -- a closed menu turns the prompts back on
	end
	refreshInput()
	if state == "SiteFlight" or state == "SpaceFlight" then
		freeFlight(current, deltaTime)
	elseif state == "Catching" then
		local hold = current.hold
		if hold then
			-- Back to the same place, if something nudged the ship.
			local way = (hold.Position - current.hull.Position) * 2
			current.commanded = way
			current.sim.velocity = Vector3.zero
			current.drive.VectorVelocity = if way.Magnitude > 20 then way.Unit * 20 else way
		end
	elseif state == "Landed" or state == "Boarding" then
		command(current, Vector3.zero)
	else
		scriptedFlight(current, deltaTime)
	end
	if flight == current and os.clock() - lastPoll >= POLL then
		lastPoll = os.clock()
		poll(current)
	end
end

-- Transitions ------------------------------------------------------------------------------------

local function isAlive(current: FlightData): boolean
	return flight == current
end

local function waitFor(current: FlightData, seconds: number, condition: () -> boolean): boolean
	local deadline = os.clock() + seconds
	while isAlive(current) and not condition() do
		if os.clock() >= deadline then
			return false
		end
		RunService.Heartbeat:Wait()
	end
	return isAlive(current)
end

-- The ship has arrived where the server put it.
local function waitForArrival(current: FlightData, reply: Request.Reply): boolean
	local target = reply.position
	if typeof(target) ~= "Vector3" then
		return false
	end
	return waitFor(current, Flight.entry.arriveTimeout, function(): boolean
		return EntryFxController.isCovered() and (current.hull.Position - target).Magnitude < 250
	end)
end

local function refused(current: FlightData, before: FlightState, code: string?)
	EntryFxController.open()
	if not isAlive(current) then
		return
	end
	resync(current, nil)
	State.showError(code)
	setState(before)
end

goToSpace = function(current: FlightData)
	if state == "EntryToSpace" then
		return
	end
	current.climbOut = false
	setState("EntryToSpace")
	local from = current.siteId
	task.spawn(function()
		EntryFxController.begin("up")
		local reply = Request.callWithTimeout(Flight.entry.requestTimeout, "Flight.Exit")
		if not isAlive(current) then
			return
		elseif reply.timedOut then
			goHome(current) -- nobody knows whether the server moved the ship; home is right in both cases
			return
		elseif not reply.ok then
			current.exitArmed = false -- has to go below the clouds before it asks again
			refused(current, "SiteFlight", reply.error)
			return
		end
		if not waitForArrival(current, reply) and isAlive(current) then
			goHome(current)
			return
		elseif not isAlive(current) then
			return
		end
		resync(current, reply.look)
		current.siteId = nil
		State.setInSpace(true)
		EntryFxController.hideDeck()
		if from then
			gateArmed[from] = false -- leave the ring first
		end
		setState("SpaceFlight")
		EntryFxController.open()
	end)
end

-- Above the site: clouds open, the ship sinks, and the deck below stays closed until the site is there.
local function arriveAbove(current: FlightData, siteId: string)
	current.siteId = siteId
	current.exitArmed = false
	State.setInSpace(false)
	State.setSite(siteId) -- light and sky change behind the clouds
	setZone(nil, false)
	setSpot(nil)
	EntryFxController.showDeck(origin(siteId))
	waitFor(current, Flight.entry.holdMax, function(): boolean
		return isSiteReady(siteId)
	end)
	if not isAlive(current) then
		return
	end
	local isReady = isSiteReady(siteId)
	if isReady then
		EntryFxController.setDeckReady()
	end
	setState("Descent")
	EntryFxController.open()
	FlightController.siteReached:Fire(siteId)
	if not isReady then
		hint("flight.waitClouds")
		if waitFor(current, Flight.entry.giveUp, function(): boolean
			return isSiteReady(siteId)
		end) then
			EntryFxController.setDeckReady()
		elseif isAlive(current) then
			goHome(current)
		end
	end
end

goToSite = function(current: FlightData, siteId: string, isAuto: boolean)
	local before = state
	if before ~= "SpaceFlight" and before ~= "SiteFlight" then
		return
	end
	setState(if isAuto then "Autopilot" else "EntryToSite")
	catchWantedUntil = 0
	EntryFxController.begin("down")
	local reply = Request.callWithTimeout(Flight.entry.requestTimeout, if isAuto then "Flight.Autopilot" else "Flight.Enter", siteId)
	if not isAlive(current) then
		return
	elseif reply.timedOut then
		goHome(current)
		return
	elseif not reply.ok then
		gateBlockedUntil[siteId] = os.clock() + Flight.entry.retry
		refused(current, before, reply.error)
		return
	end
	if not waitForArrival(current, reply) then
		if isAlive(current) then
			goHome(current)
		end
		return
	end
	resync(current, reply.look)
	current.autoLand = isAuto
	arriveAbove(current, siteId)
end

-- On foot again. The rocket belongs to the server from here on.
local function getOut(current: FlightData)
	local reply = Request.call("Flight.Leave")
	if not isAlive(current) then
		return
	end
	if not reply.ok and not reply.timedOut then
		reply = Request.call("Flight.Leave") -- once more; the pal would sit there forever
	end
	if isAlive(current) then
		release()
	end
end

local function onDown(current: FlightData, reply: Request.Reply)
	resync(current, reply.look)
	-- The server has set the ship on its feet; what this client simulated last may still show it a little off.
	if typeof(reply.position) == "Vector3" and (current.hull.Position - reply.position).Magnitude > 0.1 then
		local look = if typeof(reply.look) == "Vector3" then reply.look else current.hull.CFrame.LookVector
		current.model:PivotTo(CFrame.lookAlong(reply.position, look))
	end
	setState("Landed")
	AudioController.play("travel.land")
	AudioController.haptic("success")
	if type(reply.site) == "string" then
		FlightController.landed:Fire(reply.site, reply.first == true)
		if Sites.byId[reply.site] and reply.site ~= Flight.space.siteId then
			State.showToast("info", "map.welcome", { name = Sites.byId[reply.site].name })
		end
	end
	task.wait(Flight.landing.getOutAfter)
	if isAlive(current) then
		getOut(current)
	end
end

setDown = function(current: FlightData)
	local pad = current.pad
	if pad == nil then
		current.calling = false
		return
	end
	local reply = Request.call("Flight.Land", pad.id)
	if not isAlive(current) then
		return
	end
	if reply.ok then
		current.calling = false
		onDown(current, reply)
		return
	end
	current.landTries += 1
	current.calling = false
	if current.landTries >= 3 then
		goHome(current)
		return
	end
	-- Somebody was faster: take the pad the server suggests, else the next free one.
	for _, mark in padMarks(current.siteId or Flight.space.siteId) do
		if mark.id == reply.pad then
			startLanding(current, mark)
			return
		end
	end
	task.wait(0.6)
	if isAlive(current) and state == "Landing" then
		startLanding(current, nil)
	end
end

-- The way out of everything: clouds, then the ship stands on a pad of the last site.
goHome = function(current: FlightData)
	if state == "Landed" or current.isHoming or not isAlive(current) then
		return
	end
	current.isHoming = true
	setState("Autopilot")
	catchWantedUntil = 0
	task.spawn(function()
		if not EntryFxController.isCovered() then
			EntryFxController.begin("down")
		end
		local reply: Request.Reply = { ok = false }
		for _ = 1, 4 do
			reply = Request.callWithTimeout(Flight.entry.requestTimeout, "Flight.Home")
			if reply.ok or reply.error == "here" or not isAlive(current) then
				break
			end
			task.wait(1)
		end
		if not isAlive(current) then
			EntryFxController.open()
			return
		end
		local profile = State.getProfile()
		local siteId: string = Sites.startSite
		if type(reply.site) == "string" then
			siteId = reply.site
		elseif current.siteId then
			siteId = current.siteId
		elseif profile then
			siteId = profile.site
		end
		if reply.landed == true then
			waitForArrival(current, reply)
		end
		if not isAlive(current) then
			EntryFxController.open()
			return
		end
		current.siteId = siteId
		State.setInSpace(false)
		State.setSite(siteId)
		EntryFxController.hideDeck()
		waitFor(current, Flight.entry.giveUp, function(): boolean
			return isSiteReady(siteId)
		end)
		EntryFxController.open()
		if isAlive(current) then
			if reply.landed == true or reply.error == "here" then
				onDown(current, reply)
			else
				getOut(current) -- also when the server has already put the pal on its feet
			end
		end
	end)
end

-- Getting in and out ---------------------------------------------------------------------------------

release = function()
	local current = flight
	flight = nil
	if current and current.connection then
		current.connection:Disconnect()
	end
	if current and current.tip then
		current.tip:Destroy()
	end
	local character = localPlayer.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, true)
		humanoid.Sit = false
	end
	releaseInput()
	marks = {}
	catchWantedUntil = 0
	setZone(nil, false)
	SpotController.setOverride(nil)
	GuiService.TouchControlsEnabled = true
	ProximityPromptService.Enabled = not InputController.isMenuOpen()
	EntryFxController.clear()
	-- At the station the pal walks around in space.
	if current == nil or current.siteId ~= nil or state ~= "Landed" then
		State.setInSpace(false)
	end
	setState("OnFoot")
	refreshInput()
end

local function waitForModel(): (Model?, BasePart?)
	local folder = Workspace:WaitForChild(Flight.folder, 5)
	local model = folder and folder:WaitForChild(`Rocket_{localPlayer.UserId}`, 6)
	local hull = model and model:WaitForChild("Hull", 3)
	if model and model:IsA("Model") and hull and hull:IsA("BasePart") then
		hull:WaitForChild("Drive", 3)
		hull:WaitForChild("Align", 3)
		return model, hull
	end
	return nil, nil
end

-- The presenter of the minigame starts its beam at an attachment "BeamerTip" inside the character.
local function addBeamTip(model: Model): Attachment?
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local mount = model:FindFirstChild("BeamMount", true)
	local place = if mount then placeOf(mount) else nil
	if place == nil or root == nil or not root:IsA("BasePart") then
		return nil
	end
	local tip = Instance.new("Attachment")
	tip.Name = "BeamerTip"
	tip.CFrame = root.CFrame:ToObjectSpace(place)
	tip.Parent = root
	return tip
end

local function board(padId: string)
	if state ~= "OnFoot" or CatchController.getPhase() ~= "Idle" or not State.isReady() then
		return
	end
	setState("Boarding")
	local reply = Request.callWithTimeout(12, "Flight.Board", padId)
	if not reply.ok then
		State.showError(reply.error)
		setState("OnFoot")
		return
	end
	local model, hull = waitForModel()
	if model == nil or hull == nil or state ~= "Boarding" then
		-- The ship never arrived here. Home puts it on a pad, Leave lets the pal out.
		Request.callWithTimeout(Flight.entry.requestTimeout, "Flight.Home")
		Request.call("Flight.Leave")
		release()
		State.showError("invalid")
		return
	end
	local character = localPlayer.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, false) -- Space must not throw the pal out
		humanoid.Sit = true
	end
	local tier: number = if type(reply.tier) == "number" then reply.tier else 0
	local inSpace = reply.inSpace == true
	local stand = numberOf(model, "Stand", hull.Size.Y / 2)
	local current: FlightData = {
		model = model,
		hull = hull,
		drive = hull:FindFirstChild("Drive") :: LinearVelocity,
		align = hull:FindFirstChild("Align") :: AlignOrientation,
		stand = stand,
		tier = tier,
		siteId = if inSpace then nil else reply.site,
		sim = FlightSim.newState(hull.CFrame.LookVector),
		limits = FlightSim.limits(tier, inSpace),
		commanded = Vector3.zero,
		bumpedAt = os.clock(),
		climbTo = hull.Position.Y + Flight.launch.lift,
		climbUntil = os.clock() + ASCENT_LIMIT,
		climbOut = false,
		exitArmed = true,
		autoLand = false,
		pad = nil,
		landTries = 0,
		mayBreakOff = false,
		isHoming = false,
		landingSince = 0,
		calling = false,
		hold = nil,
		tip = addBeamTip(model),
		connection = nil,
	}
	flight = current
	releaseInput()
	GuiService.TouchControlsEnabled = false -- our own steering pad; the default stick would lie under it
	State.setInSpace(inSpace)
	setSpot(nil)
	AudioController.play("travel.launch")
	current.connection = RunService.PreSimulation:Connect(onStep)
	setState("Ascent")
	refreshInput()
end

-- For the HUD and other controllers ----------------------------------------------------------------------

function FlightController.getState(): FlightState
	return state
end

-- In a rocket, also while it changes places.
function FlightController.isActive(): boolean
	return flight ~= nil
end

function FlightController.canSteer(): boolean
	return state == "SiteFlight" or state == "SpaceFlight"
end

function FlightController.getHull(): BasePart?
	return if flight then flight.hull else nil
end

function FlightController.getModel(): Model?
	return if flight then flight.model else nil
end

-- For the HUD: where the pointer would turn the ship (1 = full turn), nil without a mouse or while a window is open.
function FlightController.getCursor(): Vector2?
	return if mayControl() and UserInputService.MouseEnabled then cursorSteer() else nil
end

function FlightController.isSteeringByCursor(): boolean
	return byCursor
end

-- Where the nose should point; smoother than the hull itself, for the camera.
function FlightController.getAim(): CFrame?
	local current = flight
	return if current then CFrame.fromOrientation(current.sim.pitch, current.sim.yaw, 0) else nil
end

function FlightController.getSpeed(): number
	return if flight then flight.hull.AssemblyLinearVelocity.Magnitude else 0
end

function FlightController.getEnergy(): number
	return if flight then flight.sim.energy else 1
end

function FlightController.isBoosting(): boolean
	return flight ~= nil and flight.sim.boosting and FlightController.canSteer()
end

-- Site below the ship, nil in space and on foot.
function FlightController.getSite(): string?
	return if flight then flight.siteId else nil
end

function FlightController.getAltitude(): number
	local current = flight
	if current == nil or current.siteId == nil then
		return 0
	end
	return math.max(0, current.hull.Position.Y - origin(current.siteId).Y)
end

function FlightController.getZone(): (string?, boolean)
	return zoneId, zoneLocked
end

-- Gates and station pads in space, pads above a site. Refreshed four times per second; read only.
function FlightController.getMarks(): { Mark }
	return marks
end

function FlightController.getLandingPad(): Mark?
	return if flight and state == "Landing" then flight.pad else nil
end

-- The nearest pad that is close enough for the Land button.
function FlightController.getPadInReach(): Mark?
	local current = flight
	if current == nil or not FlightController.canSteer() then
		return nil
	end
	local best: Mark? = nil
	local bestDistance = Flight.landing.offer
	for _, mark in marks do
		if mark.kind == "pad" then
			local distance = (mark.position - current.hull.Position).Magnitude
			if distance <= bestDistance then
				best, bestDistance = mark, distance
			end
		end
	end
	return best
end

-- Steering pad on touch screens: a vector of length 0 to 1 while the thumb is down, nil when it is lifted.
function FlightController.setTouchSteer(steer: Vector2?)
	touchSteer = if flight then steer else nil
end

function FlightController.setHeld(name: Held, down: boolean)
	held[name .. ".ui"] = if down then true else nil
end

function FlightController.press(button: Button)
	local current = flight
	if current == nil or not mayControl() then
		return
	end
	if button == "catch" then
		if state == "SpaceFlight" and catchWantedUntil == 0 then
			catchWantedUntil = os.clock() + Flight.catching.brakeWait -- brakes, then poll() throws the lure
		end
	elseif button == "land" then
		local pad = FlightController.getPadInReach()
		if pad then
			current.autoLand = false
			current.landTries = 0
			startLanding(current, pad)
		end
	elseif button == "autoLand" then
		if current.siteId and ShipFit.missing(current.tier, current.siteId) > 0 then
			hint("flight.noAutoLand") -- the way down is the whole trick
		elseif state == "SiteFlight" or state == "Ascent" then
			current.climbOut = false
			current.autoLand = false
			current.landTries = 0
			startLanding(current, nil)
		end
	elseif button == "home" then
		if state == "SpaceFlight" or state == "SiteFlight" then
			goHome(current)
		end
	elseif button == "space" then
		if state == "SiteFlight" and current.siteId then
			current.climbTo = origin(current.siteId).Y + Flight.site.exit
			current.climbUntil = os.clock() + ASCENT_LIMIT * 2
			current.climbOut = true
			setState("Ascent")
		end
	end
end

-- Star map while the player sits in a rocket. Yields. Same answer as TravelController.go.
function FlightController.autopilot(siteId: string): (boolean, string?)
	local current = flight
	if current == nil or Sites.byId[siteId] == nil then
		return false, "invalid"
	elseif not FlightController.canSteer() then
		State.showError("flying")
		return false, "flying"
	elseif current.siteId == siteId then
		State.showError("here")
		return false, "here"
	elseif not SiteAccess.isOpen(siteId) then
		State.showError("closed")
		return false, "closed"
	elseif ShipFit.missing(current.tier, siteId) > 0 then
		State.showError("ship")
		return false, "ship"
	end
	goToSite(current, siteId, true)
	return isAlive(current) and current.siteId == siteId, nil
end

-- Tides of the space design: 1.2 = twenty percent faster. Capped by Config/Flight.
function FlightController.setSpeedMult(mult: number)
	speedMult = mult
end

-- Asked for by the prompt on the pad; tests may call it as well. Yields.
function FlightController.board(padId: string)
	board(padId)
end

-- Start -----------------------------------------------------------------------------------------------------

local function newAction(parent: InputContext, name: string, kind: Enum.InputActionType): InputAction
	local action = Instance.new("InputAction")
	action.Name = name
	action.Type = kind
	action.Parent = parent
	return action
end

local function bind(action: InputAction, key: Enum.KeyCode)
	local binding = Instance.new("InputBinding")
	binding.Name = key.Name
	binding.KeyCode = key
	binding.Parent = action
end

local function createInput()
	local created = Instance.new("InputContext")
	created.Name = "StarPalsFlight"
	created.Priority = 1900 -- above walking and jumping, below the catch (2000) and menus (2500)
	created.Sink = true
	created.Enabled = false

	local keys = newAction(created, "SteerKeys", Enum.InputActionType.Direction2D)
	local letters = Instance.new("InputBinding")
	letters.Name = "Letters"
	letters.Left = Enum.KeyCode.A
	letters.Right = Enum.KeyCode.D
	letters.Parent = keys
	local arrows = Instance.new("InputBinding")
	arrows.Name = "Arrows"
	arrows.Left = Enum.KeyCode.Left
	arrows.Right = Enum.KeyCode.Right
	arrows.Up = Enum.KeyCode.Up
	arrows.Down = Enum.KeyCode.Down
	arrows.Parent = keys
	steerKeys = keys
	local stick = newAction(created, "SteerStick", Enum.InputActionType.Direction2D)
	bind(stick, Enum.KeyCode.Thumbstick1)
	steerStick = stick

	local holds: { { name: Held, keys: { Enum.KeyCode } } } = {
		{ name = "go", keys = { Enum.KeyCode.W, Enum.KeyCode.ButtonA } },
		{ name = "boost", keys = { Enum.KeyCode.LeftShift, Enum.KeyCode.ButtonR1 } },
		{ name = "brake", keys = { Enum.KeyCode.S, Enum.KeyCode.ButtonL2 } },
	}
	for _, entry in holds do
		local action = newAction(created, "Hold_" .. entry.name, Enum.InputActionType.Bool)
		for _, key in entry.keys do
			bind(action, key)
		end
		action.Pressed:Connect(function()
			held[entry.name .. ".key"] = true
		end)
		action.Released:Connect(function()
			held[entry.name .. ".key"] = nil
		end)
	end

	-- F and X: the main button. H and L1: the way home or up into space.
	local main = newAction(created, "Main", Enum.InputActionType.Bool)
	bind(main, Enum.KeyCode.F)
	bind(main, Enum.KeyCode.ButtonX)
	main.Pressed:Connect(function()
		FlightController.press(FlightController.getMainButton())
	end)
	local second = newAction(created, "Second", Enum.InputActionType.Bool)
	bind(second, Enum.KeyCode.H)
	bind(second, Enum.KeyCode.ButtonL1)
	second.Pressed:Connect(function()
		FlightController.press(FlightController.getSecondButton())
	end)

	created.Parent = ReplicatedStorage:FindFirstChild("Inputs") or ReplicatedStorage -- made by InputController
	context = created
end

-- What the two buttons mean right now. HUD and keys ask the same functions.
function FlightController.getMainButton(): Button
	if FlightController.getPadInReach() then
		return "land"
	end
	return if FlightController.getSite() then "autoLand" else "catch"
end

function FlightController.getSecondButton(): Button
	return if FlightController.getSite() then "space" else "home"
end

local function onServerState(info: any)
	local current = flight
	if type(info) ~= "table" then
		return
	elseif current == nil then
		if info.reason == "ended" then
			State.setInSpace(false) -- fell off the station on foot
		end
		return
	end
	if info.reason == "ended" then
		if state ~= "Boarding" then
			release()
		end
		if type(info.site) == "string" and current.siteId and info.site ~= current.siteId then
			State.setSite(info.site) -- back from a place the ship did not withstand
		end
	elseif info.reason == "strained" then
		local site = if current.siteId then Sites.byId[current.siteId] else nil
		if site and site.ship then
			State.showToast("error", "flight.strained", { part = site.ship.part })
		end
		goHome(current)
	elseif info.reason == "corrected" or info.reason == "warped" then
		if state == "Catching" then
			CatchController.cancel("travel")
		end
		resync(current, if typeof(info.look) == "Vector3" then info.look else nil)
	end
end

local function onCatchPhase(phase: CatchController.Phase)
	local current = flight
	if current == nil then
		return
	end
	local isRunning = phase == "Throwing" or phase == "Luring" or phase == "Greeting" or phase == "Beaming"
	if isRunning and state == "SpaceFlight" then
		current.hold = current.hull.CFrame
		setState("Catching")
	elseif not isRunning and state == "Catching" then
		current.hold = nil
		command(current, Vector3.zero)
		current.bumpedAt = os.clock()
		setState("SpaceFlight")
	end
end

function FlightController.start()
	if started then
		return
	end
	started = true
	createInput()
	Net.on("Flight.State", onServerState)
	CatchController.phaseChanged:Connect(onCatchPhase)
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt)
		if prompt.Name ~= Flight.prompt then
			return
		end
		local node: Instance? = prompt.Parent
		while node and node ~= Workspace do
			local padId = node:GetAttribute("PadId")
			if padId ~= nil then
				task.spawn(board, tostring(padId))
				return
			end
			node = node.Parent
		end
	end)
	localPlayer.CharacterRemoving:Connect(function()
		if flight then
			release()
		end
		State.setInSpace(false) -- the next pal starts at a site
	end)
	UserInputService.WindowFocusReleased:Connect(releaseInput)
end

return FlightController
