--!strict
-- Rockets that players fly by hand: getting in, take-off, the ways between sites and space, landing, getting out.
-- The pilot's client flies the ship (network ownership), this service owns everything around it: which rocket, where
-- a transition leads, what the player may use, and where the ship really is. Flying itself is worth nothing, so a
-- ship in an impossible place is only put back.
-- Design: docs/weltraum/TECHNIK-FLUG.md. Needs the snippets of docs/integration/flight.md in TravelService and CatchService.
--
-- A pilot is always in one of these modes:
--   "site" above a landing site, "space" in the Starsea, "busy" between the two, "landed" on a pad (anchored).

local CollectionService = game:GetService("CollectionService")
local PhysicsService = game:GetService("PhysicsService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Flight = require(Shared.Config.Flight)
local Gear = require(Shared.Config.Gear)
local Sites = require(Shared.Config.Sites)
local Strings = require(Shared.Config.Strings)
local FlightSim = require(Shared.Logic.FlightSim)
local ShipFit = require(Shared.Logic.ShipFit)
local SiteAccess = require(Shared.Logic.SiteAccess)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)
local GearService = require(script.Parent.GearService)
local ProfileOps = require(script.Parent.ProfileOps)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

export type Mode = "site" | "space" | "busy" | "landed"
type Pad = { instance: Instance, siteId: string, padId: string, surface: CFrame }
type Gate = { siteId: string, position: Vector3, radius: number }
type Pilot = {
	player: Player,
	tier: number,
	model: Model,
	hull: BasePart,
	stand: number, -- middle of the hull above the ground when it stands
	weld: Weld?,
	mode: Mode,
	siteId: string?, -- nil in space
	base: string, -- where the ship belongs: it stood there last, or flew in fit for the place. Every way home leads there
	strain: number, -- of the hull, see ShipFit.strain
	gaveIn: number?, -- since when the hull is broken
	last: CFrame, -- last place we believe
	credit: number, -- see FlightSim.checkMove
	graceUntil: number,
	readyAt: number, -- next transition
	focus: BasePart?, -- extra streaming focus
	focusSite: string?,
	catchFrom: Vector3?,
	strikes: { number },
}

local FlightService = {}

local boarded: Signal.Signal<Player> = Signal.new()
local entered: Signal.Signal<Player, string> = Signal.new() -- site id, or Flight.space.siteId
local landedSignal: Signal.Signal<Player, string, boolean> = Signal.new() -- site id, first time
FlightService.boarded = boarded
FlightService.entered = entered
FlightService.landed = landedSignal

local pilots: { [Player]: Pilot } = {}
local parked: { [Player]: { model: Model, hull: BasePart, untilTime: number } } = {}
local onStation: { [Player]: Vector3 } = {} -- on foot at the station, next to this pad
local boardedAt: { [Player]: number } = {}
local focusParts: { [string]: BasePart } = {}
local flightFolder: Folder? = nil
local surfaces: { [Instance]: CFrame } = {}

local function fail(code: string): any
	return { ok = false, error = code }
end

local function warnOnce(): (key: string, message: string) -> ()
	local seen: { [string]: boolean } = {}
	return function(key: string, message: string)
		if not seen[key] then
			seen[key] = true
			warn("[StarPals] FlightService: " .. message)
		end
	end
end
local complain = warnOnce()

-- World ----------------------------------------------------------------------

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
	return if type(value) == "number" and value == value then value else default
end

-- The pad's top: found once with a ray that only sees the pad itself.
local function surfaceOf(instance: Instance): CFrame?
	local cached = surfaces[instance]
	if cached then
		return cached
	end
	local place = placeOf(instance)
	if place == nil then
		return nil
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { instance }
	local hit = Workspace:Raycast(place.Position + Vector3.new(0, 40, 0), Vector3.new(0, -80, 0), params)
	local _, yaw = place:ToOrientation()
	local top = if hit then hit.Position else place.Position
	local surface = CFrame.new(top) * CFrame.fromOrientation(0, yaw, 0)
	surfaces[instance] = surface
	return surface
end

local function pads(siteId: string): { Pad }
	local list: { Pad } = {}
	for _, instance in CollectionService:GetTagged(Flight.tags.pad) do
		if instance:IsDescendantOf(Workspace) and instance:GetAttribute("SiteId") == siteId then
			local surface = surfaceOf(instance)
			if surface then
				table.insert(list, {
					instance = instance,
					siteId = siteId,
					padId = tostring(instance:GetAttribute("PadId")),
					surface = surface,
				})
			end
		end
	end
	return list
end

local function findPad(siteId: string, padId: string): Pad?
	for _, pad in pads(siteId) do
		if pad.padId == padId then
			return pad
		end
	end
	return nil
end

-- Somebody else sits in a rocket on this pad, or has just left one there (Flight.landing.parkTime).
local function isTaken(pad: Pad, except: Player): boolean
	for player, pilot in pilots do
		if player ~= except and pilot.mode == "landed" then
			if (pilot.hull.Position - pad.surface.Position).Magnitude <= Flight.landing.padRadius + pilot.stand then
				return true
			end
		end
	end
	for player, rocket in parked do
		if player ~= except and (rocket.hull.Position - pad.surface.Position).Magnitude <= Flight.landing.padRadius + 6 then
			return true
		end
	end
	return false
end

-- The nearest free pad; with everything taken simply the nearest, because nobody may be stranded.
local function bestPad(siteId: string, near: Vector3, except: Player): Pad?
	local best: Pad? = nil
	local bestScore = math.huge
	for _, pad in pads(siteId) do
		local score = (pad.surface.Position - near).Magnitude + (if isTaken(pad, except) then 1e5 else 0)
		if score < bestScore then
			best, bestScore = pad, score
		end
	end
	return best
end

local function findGate(siteId: string): Gate?
	for _, instance in CollectionService:GetTagged(Flight.tags.gate) do
		local place = placeOf(instance)
		if place and instance:IsDescendantOf(Workspace) and instance:GetAttribute("SiteId") == siteId then
			return {
				siteId = siteId,
				position = place.Position,
				radius = numberOf(instance, "Radius", Flight.space.gateRadius),
			}
		end
	end
	return nil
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

local function removeParked(player: Player)
	local old = parked[player]
	if old then
		parked[player] = nil
		old.model:Destroy()
	end
end

local function clearPad(pad: Pad)
	for player, rocket in table.clone(parked) do
		if (rocket.hull.Position - pad.surface.Position).Magnitude <= Flight.landing.padRadius * 2 then
			removeParked(player)
		end
	end
end

-- Rocket -----------------------------------------------------------------------

-- For the grey test, and if a model is missing: nobody stays on the ground because of a missing asset.
local function greyRocket(tier: number): Model
	local model = Instance.new("Model")
	model.Name = "GreyRocket"
	local function part(name: string, size: Vector3, at: CFrame, color: Color3): Part
		local new = Instance.new("Part")
		new.Name = name
		new.Size = size
		new.CFrame = at
		new.Color = color
		new.Material = Enum.Material.SmoothPlastic
		new.TopSurface = Enum.SurfaceType.Smooth
		new.BottomSurface = Enum.SurfaceType.Smooth
		new.Parent = model
		return new
	end
	local color = Gear.byId.rocket.tiers[tier + 1].color
	local hull = part("Hull", Vector3.new(6, 5, 12), CFrame.new(), color)
	local legs = Instance.new("Model")
	legs.Name = "Legs"
	legs.Parent = model
	for _, side in { -1, 1 } do
		part("Leg", Vector3.new(0.8, 2.4, 6), CFrame.new(3.2 * side, -3.2, 0), Color3.fromRGB(90, 84, 120)).Parent = legs
		part("Thruster", Vector3.new(1.8, 1.8, 2), CFrame.new(1.7 * side, 0, 6.6), Color3.fromRGB(90, 84, 120))
		-- An egg around the mouth, half of it hides in the nozzle.
		local flame = part("Flame", Vector3.new(1.4, 1.4, 9), CFrame.new(1.7 * side, 0, 7.6), Color3.fromRGB(255, 190, 120))
		flame.Material = Enum.Material.Neon
		flame:SetAttribute("Thrust", 1)
		local egg = Instance.new("SpecialMesh")
		egg.MeshType = Enum.MeshType.Sphere
		egg.Parent = flame
	end
	part("Nose", Vector3.new(3.4, 2.6, 2), CFrame.new(0, -0.6, -6.8), Color3.new(1, 1, 1))
	local seat = Instance.new("Attachment")
	seat.Name = "SeatPoint"
	seat.CFrame = CFrame.new(0, 2.5, 0.5)
	seat.Parent = hull
	local beam = Instance.new("Attachment")
	beam.Name = "BeamMount"
	beam.CFrame = CFrame.new(0, -0.6, -7.8)
	beam.Parent = hull
	model.PrimaryPart = hull
	return model
end

local function newModel(tier: number): Model
	local folder = ServerStorage:FindFirstChild(Flight.templates)
	if folder then
		for _, child in folder:GetChildren() do
			if child:IsA("Model") and child:GetAttribute("Tier") == tier then
				local hull = child:FindFirstChild("Hull", true)
				if hull and hull:IsA("BasePart") then
					return child:Clone()
				end
			end
		end
	end
	complain("model" .. tier, `no rocket model with Tier = {tier} and a Hull in ServerStorage.{Flight.templates}, using the grey one`)
	return greyRocket(tier)
end

-- Distance from the middle of the hull down to the feet, measured on the model as it was built (upright).
local function standHeight(model: Model, hull: BasePart): number
	local lowest = hull.Size.Y / 2
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part:GetAttribute("Thrust") == nil then
			local at = hull.CFrame:ToObjectSpace(part.CFrame)
			local size = part.Size
			-- Half height of the turned box, seen along the hull's up axis.
			local half = (math.abs(at.RightVector.Y) * size.X + math.abs(at.UpVector.Y) * size.Y + math.abs(at.LookVector.Y) * size.Z) / 2
			lowest = math.max(lowest, half - at.Y)
		end
	end
	return lowest
end

-- PivotTo keeps every offset inside the model, and the pal follows through the Weld.
local function moveHull(model: Model, hull: BasePart, target: CFrame)
	model:PivotTo(target * hull.CFrame:ToObjectSpace(model:GetPivot()))
	hull.AssemblyLinearVelocity = Vector3.zero
	hull.AssemblyAngularVelocity = Vector3.zero
end

local function prepare(player: Player, tier: number, at: CFrame): (Model, BasePart, number)
	local model = newModel(tier)
	local hull = model:FindFirstChild("Hull", true) :: BasePart
	local stand = standHeight(model, hull)
	model.Name = `Rocket_{player.UserId}`
	model.PrimaryPart = hull
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model:SetAttribute("OwnerId", player.UserId)
	model:SetAttribute("Tier", tier)
	model:SetAttribute("Stand", stand)
	hull.RootPriority = 127
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local isHull = part == hull
			part.Anchored = false
			part.CanCollide = isHull or part.Name == "Bumper" -- wings and wheel that reach over the hull (tools/rocket_stock.py)
			part.CanTouch = isHull -- for rings and shards of the space design
			part.Massless = not isHull
			part.CollisionGroup = Flight.collisionGroup
		end
	end
	hull.Anchored = true

	local root = Instance.new("Attachment")
	root.Name = "FlightRoot"
	root.Parent = hull
	-- Both exist on the server, so a ship without a flying client simply hovers. The pilot's client steers them.
	local drive = Instance.new("LinearVelocity")
	drive.Name = "Drive"
	drive.Attachment0 = root
	drive.RelativeTo = Enum.ActuatorRelativeTo.World
	drive.VelocityConstraintMode = Enum.VelocityConstraintMode.Vector
	drive.VectorVelocity = Vector3.zero
	drive.ForceLimitsEnabled = true
	drive.ForceLimitMode = Enum.ForceLimitMode.Magnitude
	drive.Parent = hull
	local align = Instance.new("AlignOrientation")
	align.Name = "Align"
	align.Mode = Enum.OrientationAlignmentMode.OneAttachment
	align.Attachment0 = root
	align.MaxTorque = math.huge
	align.Responsiveness = Flight.handling.align
	align.CFrame = at.Rotation
	align.Parent = hull

	moveHull(model, hull, at)
	model.Parent = flightFolder
	-- A model with a loose part would fall to pieces in the sky.
	local connected = hull:GetConnectedParts(true)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part ~= hull and not table.find(connected, part) then
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = hull
			weld.Part1 = part
			weld.Parent = part
		end
	end
	drive.MaxForce = (hull.AssemblyMass + 40) * (Workspace.Gravity + Flight.handling.force)
	return model, hull, stand
end

local function seatFrame(model: Model, hull: BasePart): CFrame
	local seat = model:FindFirstChild("SeatPoint", true)
	local place = if seat then placeOf(seat) else nil
	return (place or hull.CFrame * CFrame.new(0, hull.Size.Y / 2, 0)) * CFrame.new(0, Flight.seatOffset, 0)
end

local function own(hull: BasePart, player: Player)
	if not hull.Anchored and hull:CanSetNetworkOwnership() then
		hull:SetNetworkOwner(player)
	end
end

local function sitDown(pilot: Pilot, character: Model, root: BasePart)
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local seat = seatFrame(pilot.model, pilot.hull)
	character:PivotTo(seat * root.CFrame:ToObjectSpace(character:GetPivot()))
	-- Weld, not WeldConstraint: the pal has to follow every move of the hull.
	local weld = Instance.new("Weld")
	weld.Name = "PilotWeld"
	weld.Part0 = pilot.hull
	weld.Part1 = root
	weld.C0 = pilot.hull.CFrame:ToObjectSpace(seat)
	weld.Parent = pilot.hull
	pilot.weld = weld
	if humanoid then
		humanoid.Sit = true
	end
end

local function standUp(pilot: Pilot, target: CFrame?)
	local weld = pilot.weld
	pilot.weld = nil
	if weld then
		weld:Destroy()
	end
	local character = pilot.player.Character
	local root = WorldMap.root(pilot.player)
	if character == nil or root == nil then
		return
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.Sit = false
	end
	if target then
		character:PivotTo(target)
	end
	root.AssemblyLinearVelocity = Vector3.zero
	root.AssemblyAngularVelocity = Vector3.zero
	own(root, pilot.player)
end

-- Pilot ------------------------------------------------------------------------

-- Everybody can read these: other players' effects, and later the zone name above a rocket.
local function publish(pilot: Pilot?, player: Player)
	player:SetAttribute("FlightMode", if pilot then pilot.mode else nil)
	player:SetAttribute("FlightZone", if pilot and pilot.mode == "space" then FlightService.getZone(player) else nil)
end

local function setMode(pilot: Pilot, mode: Mode, siteId: string?)
	pilot.mode = mode
	pilot.siteId = siteId
	publish(pilot, pilot.player)
end

local function tell(player: Player, reason: string, at: CFrame?)
	local profile = ProfileOps.get(player)
	NetPort.fire(player, "Flight.State", {
		reason = reason, -- "corrected" | "warped" | "strained" (the client has to bring the ship home) | "ended"
		site = if profile then profile.site else nil,
		position = if at then at.Position else nil,
		look = if at then at.LookVector else nil,
	})
end

-- Focus parts are shared, one per site; each player adds and removes them alone.
local function setFocus(pilot: Pilot, siteId: string?)
	if pilot.focusSite == siteId then
		return
	end
	local player = pilot.player
	local old = pilot.focus
	pilot.focus = nil
	pilot.focusSite = siteId
	if old and player.Parent == Players then
		pcall(player.RemoveReplicationFocus, player, old)
	end
	local site = if siteId then Sites.byId[siteId] else nil
	if site == nil or siteId == nil then
		return
	end
	local part = focusParts[siteId]
	if part == nil then
		part = Instance.new("Part")
		part.Name = "Focus_" .. siteId
		part.Size = Vector3.one
		part.Transparency = 1
		part.Anchored = true
		part.CanCollide = false
		part.CanTouch = false
		part.CanQuery = false
		part.Position = site.origin + Flight.site.focus
		part.Parent = flightFolder
		focusParts[siteId] = part
	end
	local good, problem = pcall(player.AddReplicationFocus, player, part)
	if good then
		pilot.focus = part
	else
		complain("focus", "AddReplicationFocus failed: " .. tostring(problem))
	end
end

local function trust(pilot: Pilot, at: CFrame)
	pilot.last = at
	pilot.credit = 0
	pilot.graceUntil = os.clock() + Flight.check.grace
end

local function setSite(pilot: Pilot, siteId: string)
	local profile = ProfileOps.get(pilot.player)
	if profile and profile.site ~= siteId then
		profile.site = siteId
		ProfileOps.changed(pilot.player, "site")
	end
end

-- Tells the client how the hull is doing, in twentieths. Nothing at all where the ship is made for the place.
local function showStrain(pilot: Pilot, missing: number)
	local value = if missing > 0 then math.floor(pilot.strain * 20) / 20 else nil
	if pilot.player:GetAttribute(Flight.strain.attribute) ~= value then
		pilot.player:SetAttribute(Flight.strain.attribute, value)
	end
end

local function mend(pilot: Pilot)
	pilot.strain = 0
	pilot.gaveIn = nil
	showStrain(pilot, 0)
end

-- Ends a flight. The character stays where it is unless somebody moves it afterwards.
local function endFlight(player: Player, reason: string?)
	local pilot = pilots[player]
	if pilot == nil then
		return
	end
	pilots[player] = nil
	setFocus(pilot, nil)
	setSite(pilot, pilot.base) -- a place the ship only tried to reach is not where the player wakes up
	mend(pilot)
	standUp(pilot, nil)
	pilot.model:Destroy()
	publish(nil, player)
	if reason and player.Parent == Players then
		tell(player, reason, nil)
	end
end

-- The last way out of every problem: on foot at the spawn of the saved site.
local function rescue(player: Player)
	local pilot = pilots[player]
	local base = if pilot and pilot.siteId and pilot.siteId ~= pilot.base then pilot.base else nil
	if base then
		TravelService.departing:Fire(player, base)
	end
	if pilot then
		endFlight(player, "ended")
	elseif player.Parent == Players then
		tell(player, "ended", nil) -- fell off the station on foot: the client has to leave the space look
	end
	onStation[player] = nil
	task.spawn(function()
		(TravelService :: any).placeAtSpawn(player)
		if base and player.Parent == Players then
			TravelService.arrived:Fire(player, base)
		end
	end)
end

-- Streams the site in behind the clouds. Never waits longer than `streamWait`, whatever the engine does.
local function waitForMove(pilot: Pilot, calledAt: number, ground: Vector3?)
	local done = ground == nil
	if ground then
		task.spawn(function()
			pcall(function()
				pilot.player:RequestStreamAroundAsync(ground, Flight.entry.streamWait)
			end)
			done = true
		end)
	end
	local latest = calledAt + math.max(Flight.entry.streamWait, Flight.entry.moveAfter)
	while os.clock() < calledAt + Flight.entry.moveAfter or (not done and os.clock() < latest) do
		task.wait()
	end
end

-- Yields. Moves a ship to another region behind the clouds of its client. siteId nil = space.
local function transfer(pilot: Pilot, siteId: string?, target: CFrame): any
	local player = pilot.player
	local calledAt = os.clock()
	local beforeMode, beforeSite = pilot.mode, pilot.siteId
	pilot.readyAt = calledAt + Flight.entry.cooldown
	setMode(pilot, "busy", beforeSite)
	TravelService.departing:Fire(player, siteId or Flight.space.siteId) -- ends an open catch
	local site = if siteId then Sites.byId[siteId] else nil
	if siteId then
		setFocus(pilot, siteId)
	end
	waitForMove(pilot, calledAt, if site then site.origin + Flight.site.focus else target.Position)

	if pilots[player] ~= pilot then
		return fail("invalid") -- left, died or rescued meanwhile
	elseif ProfileOps.get(player) == nil or not pilot.hull:IsDescendantOf(Workspace) then
		setMode(pilot, beforeMode, beforeSite)
		return fail("invalid")
	end
	moveHull(pilot.model, pilot.hull, target)
	trust(pilot, target)
	pilot.readyAt = os.clock() + Flight.entry.cooldown
	mend(pilot)
	if siteId then
		setSite(pilot, siteId)
		if ShipFit.missing(pilot.tier, siteId) == 0 then
			pilot.base = siteId
		end
		setMode(pilot, "site", siteId)
		TravelService.arrived:Fire(player, siteId) -- shards, sightings and showers of the new site
	else
		setFocus(pilot, nil)
		setSite(pilot, pilot.base)
		setMode(pilot, "space", nil)
	end
	entered:Fire(player, siteId or Flight.space.siteId)
	return { ok = true, site = siteId, position = target.Position, look = target.LookVector }
end

-- Sets a ship down on a pad and marks the site as visited. Does not yield.
local function setDown(pilot: Pilot, pad: Pad): any
	clearPad(pad)
	local _, yaw = pilot.hull.CFrame:ToOrientation()
	local target = CFrame.new(pad.surface.Position + Vector3.new(0, pilot.stand, 0)) * CFrame.fromOrientation(0, yaw, 0)
	moveHull(pilot.model, pilot.hull, target)
	pilot.hull.Anchored = true
	trust(pilot, target)
	local first = false
	local isStation = pad.siteId == Flight.space.siteId
	local profile = ProfileOps.get(pilot.player)
	mend(pilot)
	if profile and not isStation then
		pilot.base = pad.siteId
		setSite(pilot, pad.siteId)
		local landed: { [string]: boolean }? = (profile :: any).landed
		if landed == nil then
			complain("landed", "Profile.landed is missing, see docs/integration/flight.md")
		elseif not landed[pad.siteId] then
			landed[pad.siteId] = true
			first = true
			ProfileOps.changed(pilot.player, "landed")
		end
	end
	setMode(pilot, "landed", pad.siteId)
	landedSignal:Fire(pilot.player, pad.siteId, first)
	return { ok = true, landed = true, site = pad.siteId, pad = pad.padId, first = first, position = target.Position, look = target.LookVector }
end

-- Remotes ------------------------------------------------------------------------

-- A pilot who may start something new, or an error code.
local function ready(player: Player): (Pilot?, string)
	local pilot = pilots[player]
	if pilot == nil then
		return nil, "invalid"
	elseif pilot.mode == "busy" then
		return nil, "busy"
	elseif os.clock() < pilot.readyAt then
		return nil, "rate"
	end
	return pilot, ""
end

local function board(player: Player, padId: unknown): any
	if type(padId) ~= "string" then
		return fail("invalid")
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return fail("loading")
	elseif pilots[player] or TravelService.isFlying(player) then
		return fail("flying")
	elseif CatchService.isBusy(player) then
		return fail("busy")
	elseif os.clock() - (boardedAt[player] or -math.huge) < Flight.check.boardCooldown then
		return fail("rate")
	end
	local character = player.Character
	local root = WorldMap.root(player)
	if character == nil or root == nil then
		return fail("invalid")
	end
	-- PadIds are only unique within a site: take the one the player stands at.
	local pad: Pad? = nil
	for _, siteId in { profile.site, Flight.space.siteId } do
		local found = findPad(siteId, padId)
		if found and (found.surface.Position - root.Position).Magnitude <= Flight.landing.boardReach then
			pad = found
			break
		end
	end
	if pad == nil then
		return fail("far")
	end
	boardedAt[player] = os.clock()
	onStation[player] = nil
	removeParked(player)
	clearPad(pad)
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.Sit = false -- off the tram or a slide
	end

	local tier = math.clamp(profile.gear.rocket, 0, #Flight.rockets - 1)
	local model, hull, stand = prepare(player, tier, pad.surface)
	local at = pad.surface * CFrame.new(0, stand, 0)
	moveHull(model, hull, at)
	local inSpace = pad.siteId == Flight.space.siteId
	local pilot: Pilot = {
		player = player,
		tier = tier,
		model = model,
		hull = hull,
		stand = stand,
		weld = nil,
		mode = "busy",
		siteId = nil,
		last = at,
		credit = 0,
		graceUntil = 0,
		readyAt = 0,
		focus = nil,
		focusSite = nil,
		catchFrom = nil,
		strikes = {},
		base = if inSpace then profile.site else pad.siteId,
		strain = 0,
		gaveIn = nil,
	}
	pilots[player] = pilot
	sitDown(pilot, character, root)
	hull.Anchored = false
	own(hull, player)
	trust(pilot, at)
	if not inSpace then
		setFocus(pilot, pad.siteId)
	end
	setMode(pilot, if inSpace then "space" else "site", if inSpace then nil else pad.siteId)
	boarded:Fire(player)
	return {
		ok = true,
		site = pad.siteId,
		inSpace = inSpace,
		tier = tier,
		position = at.Position,
		look = at.LookVector,
	}
end

local function leave(player: Player): any
	local pilot = pilots[player]
	if pilot == nil then
		return fail("invalid")
	elseif pilot.mode ~= "landed" then
		return fail("flying")
	end
	local hull = pilot.hull
	local side = Flight.landing.sideStep
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { pilot.model, player.Character :: any }
	params.RespectCanCollide = true
	local from = hull.Position + hull.CFrame.RightVector * side + Vector3.new(0, 8, 0)
	local hit = Workspace:Raycast(from, Vector3.new(0, -40, 0), params)
	local feet = if hit then hit.Position else hull.Position - Vector3.new(0, pilot.stand, 0)
	local stand = CFrame.lookAlong(feet + Vector3.new(0, 3.5, 0), hull.CFrame.LookVector)
	pilots[player] = nil
	setFocus(pilot, nil)
	standUp(pilot, stand)
	publish(nil, player)
	removeParked(player)
	parked[player] = { model = pilot.model, hull = hull, untilTime = os.clock() + Flight.landing.parkTime }
	pilot.model.Name = `Parked_{player.UserId}`
	pilot.model:SetAttribute("Parked", true)
	if pilot.siteId == Flight.space.siteId then
		onStation[player] = stand.Position
	end
	return { ok = true, position = stand.Position, look = stand.LookVector }
end

local function siteEntry(siteId: string, look: Vector3?): CFrame
	local site = Sites.byId[siteId]
	local position = site.origin + Flight.site.entry
	local flat = if look then Vector3.new(look.X, 0, look.Z) else Vector3.zero
	return if flat.Magnitude > 0.05 then CFrame.lookAlong(position, flat.Unit) else CFrame.new(position)
end

-- Through a gate. Every ship may: what it is not made for it has to survive, see watchHull.
local function enter(player: Player, siteId: unknown): any
	local pilot, problem = ready(player)
	if pilot == nil then
		return fail(problem)
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return fail("loading")
	elseif type(siteId) ~= "string" or Sites.byId[siteId] == nil or siteId == Flight.space.siteId then
		return fail("invalid")
	elseif pilot.mode ~= "space" then
		return fail("flying")
	end
	local gate = findGate(siteId)
	if gate == nil or WorldMap.siteFolder(siteId) == nil or not SiteAccess.isOpen(siteId) then
		return fail("closed")
	elseif not FlightSim.nearGate(pilot.last.Position, gate.position, gate.radius) then
		return fail("far")
	end
	return transfer(pilot, siteId, siteEntry(siteId, pilot.hull.CFrame.LookVector))
end

local function exit(player: Player): any
	local pilot, problem = ready(player)
	if pilot == nil then
		return fail(problem)
	elseif pilot.mode ~= "site" or pilot.siteId == nil then
		return fail("flying")
	end
	local site = Sites.byId[pilot.siteId]
	if pilot.last.Position.Y - site.origin.Y < Flight.site.deck then
		return fail("far")
	end
	local gate = findGate(pilot.siteId)
	if gate == nil then
		return fail("closed")
	end
	local position, out = FlightSim.gateExit(gate.position, gate.radius)
	return transfer(pilot, nil, CFrame.lookAlong(position, out))
end

local function land(player: Player, padId: unknown): any
	local pilot = pilots[player]
	if pilot == nil or type(padId) ~= "string" then
		return fail("invalid")
	elseif (pilot.mode ~= "site" and pilot.mode ~= "space") or pilot.gaveIn then
		return fail("busy")
	end
	local pad = findPad(pilot.siteId or Flight.space.siteId, padId)
	if pad == nil then
		return fail("invalid")
	elseif not FlightSim.nearPad(pilot.last.Position, pad.surface.Position) then
		return fail("far")
	elseif isTaken(pad, player) then
		local other = bestPad(pad.siteId, pad.surface.Position, player)
		if other and not isTaken(other, player) then
			return { ok = false, error = "padBusy", pad = other.padId }
		end
	end
	return setDown(pilot, pad)
end

-- From anywhere to a site where the player has landed before. The client lands with Auto-Land afterwards.
local function autopilot(player: Player, siteId: unknown): any
	local pilot, problem = ready(player)
	if pilot == nil then
		return fail(problem)
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return fail("loading")
	elseif type(siteId) ~= "string" or Sites.byId[siteId] == nil or siteId == Flight.space.siteId then
		return fail("invalid")
	elseif pilot.mode == "landed" then
		return fail("flying")
	elseif not SiteAccess.isOpen(siteId) then
		return fail("closed")
	elseif not TravelService.isShipReady(profile, siteId) then
		return fail("ship")
	elseif not ((profile :: any).landed or {})[siteId] then
		return fail("unvisited")
	elseif WorldMap.siteFolder(siteId) == nil then
		return fail("closed")
	elseif pilot.mode == "site" and pilot.siteId == siteId then
		return fail("here")
	end
	return transfer(pilot, siteId, siteEntry(siteId, nil))
end

-- Always works: straight onto a pad of the site where the ship belongs, or on foot to its spawn when there is no pad.
local function home(player: Player): any
	local pilot = pilots[player]
	if pilot == nil then
		return fail("invalid")
	elseif pilot.mode == "busy" then
		return fail("busy")
	elseif pilot.mode == "landed" then
		return fail("here")
	end
	local siteId = pilot.base
	setSite(pilot, siteId)
	local calledAt = os.clock()
	setMode(pilot, "busy", pilot.siteId)
	TravelService.departing:Fire(player, siteId)
	setFocus(pilot, siteId)
	waitForMove(pilot, calledAt, Sites.byId[siteId].origin + Flight.site.focus)
	if pilots[player] ~= pilot then
		return fail("invalid")
	end
	local pad = bestPad(siteId, Sites.byId[siteId].origin, player)
	if pad == nil then
		rescue(player)
		return { ok = true, landed = false, site = siteId }
	end
	local reply = setDown(pilot, pad)
	TravelService.arrived:Fire(player, siteId)
	return reply
end

-- Watching --------------------------------------------------------------------------

local function correct(pilot: Pilot)
	local now = os.clock()
	local strikes: { number } = { now }
	for _, at in pilot.strikes do
		if now - at < Flight.check.strikeTime then
			table.insert(strikes, at)
		end
	end
	pilot.strikes = strikes
	moveHull(pilot.model, pilot.hull, pilot.last)
	trust(pilot, pilot.last)
	if #strikes >= Flight.check.strikes then
		rescue(pilot.player)
	else
		tell(pilot.player, "corrected", pilot.last)
	end
end

-- The hull of a ship that is not made for this place. Once it gives in, the client closes the clouds and calls
-- Flight.Home; when nothing comes, the player is put on foot at home. Nothing is lost but the way.
local function watchHull(pilot: Pilot, deltaTime: number)
	local siteId = pilot.siteId
	if siteId == nil then
		return
	end
	local now = os.clock()
	if pilot.gaveIn then
		if now - pilot.gaveIn > Flight.strain.backstop then
			rescue(pilot.player)
		end
		return
	end
	local missing = ShipFit.missing(pilot.tier, siteId)
	pilot.strain = ShipFit.strain(pilot.strain, missing, pilot.last.Position.Y - Sites.byId[siteId].origin.Y, deltaTime)
	showStrain(pilot, missing)
	if pilot.strain >= 1 then
		pilot.gaveIn = now
		tell(pilot.player, "strained", nil)
	end
end

local function watch(pilot: Pilot, deltaTime: number)
	local player, hull = pilot.player, pilot.hull
	if not hull:IsDescendantOf(Workspace) then
		rescue(player) -- fell out of the world or was destroyed
		return
	elseif pilot.mode ~= "site" and pilot.mode ~= "space" then
		return
	end
	local profile = ProfileOps.get(player)
	if profile then -- the rocket can be bought at the station, from inside of the old one
		pilot.tier = math.max(pilot.tier, math.clamp(profile.gear.rocket, 0, #Flight.rockets - 1))
	end
	if pilot.mode == "site" then
		watchHull(pilot, deltaTime)
		if pilots[player] ~= pilot then
			return
		end
	end
	local now = os.clock()
	local at = hull.CFrame
	local position = at.Position
	local inGrace = now < pilot.graceUntil
	if not FlightSim.isFinite(position) then
		correct(pilot)
		return
	end
	local inside: boolean
	if pilot.mode == "space" then
		inside = FlightSim.insideSpace(position)
	else
		inside = FlightSim.insideSite(position, Sites.byId[pilot.siteId :: string].origin)
	end
	local moved = (position - pilot.last.Position).Magnitude
	local good, credit = FlightSim.checkMove(pilot.credit, moved, deltaTime, FlightSim.topSpeed(pilot.tier, pilot.mode == "space"))
	if not (good and inside) then
		if not inGrace then -- right after a move old packets of the client may still arrive
			correct(pilot)
		end
		return
	end
	pilot.credit = credit
	pilot.last = at

	if pilot.mode == "space" then
		-- The site behind a near gate loads before the clouds close.
		local focus = pilot.focusSite
		local wanted: string? = nil
		local nearest = Flight.space.preloadOut
		for _, instance in CollectionService:GetTagged(Flight.tags.gate) do
			local place = placeOf(instance)
			local siteId = instance:GetAttribute("SiteId")
			if place and type(siteId) == "string" and SiteAccess.isOpen(siteId) then
				local distance = (place.Position - position).Magnitude
				if distance < nearest and (distance <= Flight.space.preloadIn or siteId == focus) then
					wanted, nearest = siteId, distance
				end
			end
		end
		setFocus(pilot, wanted)

		if CatchService.isBusy(player) then
			local from = pilot.catchFrom or position
			pilot.catchFrom = from
			if (position - from).Magnitude > Flight.catching.leash then
				TravelService.departing:Fire(player, Flight.space.siteId) -- ends the catch, the treat comes back
			end
		else
			pilot.catchFrom = nil
		end
	end
end

local function watchOnFoot(now: number)
	for player, rocket in table.clone(parked) do
		if now >= rocket.untilTime then
			removeParked(player)
		end
	end
	for player, place in table.clone(onStation) do
		local root = WorldMap.root(player)
		if root and (root.Position - place).Magnitude > Flight.check.stationReach then
			local far = root.Position.Y < Flight.space.center.Y - Flight.space.radius - 200
			onStation[player] = nil
			if not far then -- otherwise the pal is already back on a site
				rescue(player)
			end
		end
	end
end

-- For other services ------------------------------------------------------------------

function FlightService.getMode(player: Player): Mode?
	local pilot = pilots[player]
	return if pilot then pilot.mode else nil
end

-- Where the ship is, as far as the server believes it. For shoals, rings, shards and capsules in space.
function FlightService.getPosition(player: Player): Vector3?
	local pilot = pilots[player]
	return if pilot and pilot.mode == "space" then pilot.last.Position else nil
end

-- Spot id of the place in space where this player may catch right now, or nil with an error code.
function FlightService.getZone(player: Player): (string?, string?)
	local pilot = pilots[player]
	if pilot == nil or pilot.mode ~= "space" then
		return nil, "far"
	end
	local position = pilot.last.Position
	local id, locked, blocked = FlightSim.pickZone(position, pilot.tier, spaceZones())
	if locked then
		return nil, "locked"
	elseif id == nil and blocked then
		return nil, "far"
	end
	return id or Flight.space.openZone, nil
end

-- For CatchService.setPlaceCheck: nil = not flying, the normal rule counts.
function FlightService.isAtSpot(player: Player, spotId: string): boolean?
	local pilot = pilots[player]
	if pilot == nil then
		return nil
	elseif pilot.mode ~= "space" or pilot.hull.AssemblyLinearVelocity.Magnitude > Flight.catching.maxSpeedServer then
		return false
	end
	return (FlightService.getZone(player)) == spotId
end

-- Moves a ship inside its region, for wormholes. The caller has checked the right to do so.
function FlightService.warp(player: Player, target: CFrame): boolean
	local pilot = pilots[player]
	if pilot == nil or pilot.mode ~= "space" or not FlightSim.insideSpace(target.Position) then
		return false
	end
	moveHull(pilot.model, pilot.hull, target)
	trust(pilot, target)
	tell(player, "warped", target)
	return true
end

-- On foot at the spawn of the saved site, whatever is going on.
function FlightService.rescue(player: Player)
	rescue(player)
end

-- Start ---------------------------------------------------------------------------------

local function addPrompt(instance: Instance)
	if not instance:IsDescendantOf(Workspace) then
		return
	end
	if type(instance:GetAttribute("SiteId")) ~= "string" or instance:GetAttribute("PadId") == nil then
		complain(instance:GetFullName(), `{instance:GetFullName()} needs the attributes SiteId and PadId`)
		return
	end
	local surface = surfaceOf(instance)
	if surface == nil or instance:FindFirstChild(Flight.prompt, true) then
		return
	end
	instance:SetAttribute("Surface", surface) -- the client guides and lands with this
	local host = if instance:IsA("BasePart")
		then instance
		else (instance :: any).PrimaryPart or instance:FindFirstChildWhichIsA("BasePart", true)
	if host == nil then
		return
	end
	local point = Instance.new("Attachment")
	point.Name = "FlightBoardPoint"
	point.CFrame = host.CFrame:ToObjectSpace(surface * CFrame.new(0, 4, 0))
	point.Parent = host
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = Flight.prompt
	prompt.ActionText = Strings.get("flight.board")
	prompt.ObjectText = Strings.get("flight.board.object")
	prompt.KeyboardKeyCode = Enum.KeyCode.F -- E belongs to the star map that may stand right here
	prompt.GamepadKeyCode = Enum.KeyCode.ButtonL1
	prompt.HoldDuration = 0
	prompt.RequiresLineOfSight = false
	prompt.MaxActivationDistance = Flight.landing.boardReach - 8
	prompt.Parent = point
end

local function dressCharacter(character: Model)
	local function dress(instance: Instance)
		if instance:IsA("BasePart") then
			instance.CollisionGroup = Flight.pilotGroup
		end
	end
	character.DescendantAdded:Connect(dress)
	for _, instance in character:GetDescendants() do
		dress(instance)
	end
end

local function watchPlayer(player: Player)
	local function onCharacter(character: Model)
		dressCharacter(character)
		local humanoid = character:WaitForChild("Humanoid", 10)
		if humanoid and humanoid:IsA("Humanoid") then
			humanoid.Died:Connect(function()
				endFlight(player, "ended")
			end)
		end
	end
	player.CharacterAdded:Connect(onCharacter)
	player.CharacterRemoving:Connect(function()
		onStation[player] = nil
		endFlight(player, "ended")
	end)
	if player.Character then
		task.spawn(onCharacter, player.Character)
	end
end

function FlightService.init()
	local travel, catch = TravelService :: any, CatchService :: any
	assert(
		type(travel.setRocketCheck) == "function"
			and type(travel.placeAtSpawn) == "function"
			and type(catch.setPlaceCheck) == "function",
		"TravelService or CatchService is not prepared, see docs/integration/flight.md"
	)
	travel.setRocketCheck(FlightService.getMode)
	catch.setPlaceCheck(FlightService.isAtSpot)

	for _, group in { Flight.collisionGroup, Flight.pilotGroup } do
		if not PhysicsService:IsCollisionGroupRegistered(group) then
			PhysicsService:RegisterCollisionGroup(group)
		end
	end
	PhysicsService:CollisionGroupSetCollidable(Flight.collisionGroup, Flight.collisionGroup, false)
	PhysicsService:CollisionGroupSetCollidable(Flight.collisionGroup, Flight.pilotGroup, false)

	local folder = Instance.new("Folder")
	folder.Name = Flight.folder
	folder.Parent = Workspace
	flightFolder = folder

	-- Players from before this update have been where they are.
	ProfileOps.ready:Connect(function(player: Player, profile: Types.Profile)
		local landed: { [string]: boolean }? = (profile :: any).landed
		if landed and not landed[profile.site] then
			landed[profile.site] = true
			ProfileOps.changed(player, "landed")
		end
	end)
	ProfileOps.releasing:Connect(function(player: Player, profile: Types.Profile)
		local pilot = pilots[player]
		if pilot then
			profile.site = pilot.base -- this table is what gets saved
		end
		endFlight(player, nil)
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		endFlight(player, nil)
		removeParked(player)
		onStation[player] = nil
		boardedAt[player] = nil
	end)
end

function FlightService.start()
	NetPort.on("Flight.Board", board)
	NetPort.on("Flight.Leave", leave)
	NetPort.on("Flight.Enter", enter)
	NetPort.on("Flight.Exit", exit)
	NetPort.on("Flight.Land", land)
	NetPort.on("Flight.Autopilot", autopilot)
	NetPort.on("Flight.Home", home)
	-- A new rocket: the old one does not stay parked, the stand shows the new one at once.
	GearService.bought:Connect(function(player: Player, lineId: string)
		if lineId == "rocket" then
			removeParked(player)
		end
	end)

	CollectionService:GetInstanceAddedSignal(Flight.tags.pad):Connect(function(instance: Instance)
		task.defer(addPrompt, instance) -- attributes may follow the tag
	end)
	CollectionService:GetInstanceRemovedSignal(Flight.tags.pad):Connect(function(instance: Instance)
		surfaces[instance] = nil
	end)
	for _, instance in CollectionService:GetTagged(Flight.tags.pad) do
		addPrompt(instance)
	end

	-- The ship in the stand is solid for walkers only: a landing one must not come to rest on top of its box.
	local world = Workspace:FindFirstChild("World")
	for _, site in if world then world:GetChildren() else {} do
		local stand = site:FindFirstChild("Rocket")
		local box = stand and stand:FindFirstChild("Hitbox")
		if box and box:IsA("BasePart") then
			box.CollisionGroup = Flight.collisionGroup
		end
	end

	Players.PlayerAdded:Connect(watchPlayer)
	for _, player in Players:GetPlayers() do
		watchPlayer(player)
	end

	task.spawn(function()
		local slow = 0
		while true do
			local deltaTime = task.wait(Flight.check.step)
			slow += deltaTime
			local isSlow = slow >= 1
			if isSlow then
				slow = 0
			end
			for player, pilot in table.clone(pilots) do
				local good, problem = pcall(watch, pilot, deltaTime)
				if not good then
					warn("[StarPals] FlightService watch failed: " .. tostring(problem))
				end
				if isSlow and pilots[player] == pilot then
					publish(pilot, player)
				end
			end
			if isSlow then
				watchOnFoot(os.clock())
			end
		end
	end)
end

return table.freeze(FlightService)
