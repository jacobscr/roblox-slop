--!strict
-- What the player can do in the large catch grounds: which one a throw would reach, the nearest one, where the cover moves
-- and whether the ground is fresh. Uses the same Logic/GroundMap as the server, which decides again with every lure.
-- No visuals: TraceController, CatchView and GroundPanel show what stands here.
--
-- SpotController asks `update` a few times per second while the player is at no single place.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Grounds = require(Shared.Config.Grounds)
local GroundScan = require(Shared.GroundScan)
local Footing = require(Shared.Footing)
local Fresh = require(Shared.Logic.Fresh)
local GroundMap = require(Shared.Logic.GroundMap)

local Net = require(script.Parent.Parent.Net) :: any
local State = require(script.Parent.Parent.State)

-- The nearest ground while none is in reach. angle = radians clockwise on the screen, 0 = straight ahead.
export type Seek = { title: string, habitat: string, distance: number, angle: number, inReach: boolean }

local STILL_SPEED = 2 -- studs per second
local TURN = math.rad(4) -- a smaller change of the angle is not worth a redraw

local localPlayer = Players.LocalPlayer :: Player

local GroundController = {}

GroundController.entered = Signal.new() :: Signal.Signal<Types.Ground> -- feet inside, not only looking at it
GroundController.seekChanged = Signal.new() :: Signal.Signal<>
GroundController.tracesChanged = Signal.new() :: Signal.Signal<>

local started = false
local cached: { [string]: { Types.Ground } } = {}
local traces: { [string]: { Types.Trace } } = {} -- by site id
local visits: Fresh.Visits = {}

local aim: Types.GroundAim? = nil
local held: Types.GroundAim? = nil -- of the catch that runs
local heldAnchor: CFrame? = nil
local inside: string? = nil -- ground id
local seek: Seek? = nil
local luckKey = "" -- what the displayed chances depend on

-- World ----------------------------------------------------------------------

local function siteGrounds(): { Types.Ground }
	local siteId = State.getSite()
	local known = cached[siteId]
	if known then
		return known
	end
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild(siteId)
	if folder == nil then
		return {}
	end
	local list = GroundScan.site(folder, siteId) -- the server names mistakes
	cached[siteId] = list
	return list
end

function GroundController.getGrounds(): { Types.Ground }
	return siteGrounds()
end

-- Traces that still run on this site.
function GroundController.getTraces(): { Types.Trace }
	local now = Workspace:GetServerTimeNow()
	local list: { Types.Trace } = {}
	for _, trace in traces[State.getSite()] or {} do
		if now < trace.endsAt then
			table.insert(list, trace)
		end
	end
	return list
end

local function rootPart(): BasePart?
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- Where a throw goes: the way the camera looks, on every device.
local function lookVector(): Vector3
	local camera = Workspace.CurrentCamera
	local look = if camera then camera.CFrame.LookVector * Vector3.new(1, 0, 1) else Vector3.zero
	if look.Magnitude > 0.05 then
		return look.Unit
	end
	-- The camera looks straight down: then the character shows the way.
	local root = rootPart()
	local ahead = if root then root.CFrame.LookVector * Vector3.new(1, 0, 1) else Vector3.zero
	return if ahead.Magnitude > 0.05 then ahead.Unit else Vector3.new(0, 0, -1)
end

-- The open place at the point of an aim, water included. A trace has been put into one already.
local function surface(target: Types.GroundAim): Vector3
	if target.trace then
		return target.point
	end
	local ignore: { Instance } = {}
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	return (Footing.find(target.ground, target.point.X, target.point.Z, ignore))
end

local function anchorOf(target: Types.GroundAim): CFrame
	local feet = surface(target)
	local root = rootPart()
	local away = if root then (root.Position - feet) * Vector3.new(1, 0, 1) else Vector3.zero
	return if away.Magnitude > 0.1 then CFrame.lookAlong(feet, away.Unit) else CFrame.new(feet)
end

-- Luck -------------------------------------------------------------------------

local function isFresh(groundId: string): boolean
	return Fresh.isFresh(visits, groundId, os.clock())
end

local function current(): Types.GroundAim?
	return held or aim
end

-- The chances on screen only change with the habitat, a trace or the last fresh catch.
local function refreshLuck()
	local now = current()
	local key = if now then `{now.ground.habitat}:{now.trace ~= nil}:{isFresh(now.ground.id)}` else ""
	if key ~= luckKey then
		luckKey = key
		State.refreshOdds()
	end
end

-- Following the player ---------------------------------------------------------

local function setSeek(new: Seek?)
	local old = seek
	local same = (old == nil and new == nil)
		or (
			old ~= nil
			and new ~= nil
			and old.title == new.title
			and math.floor(old.distance) == math.floor(new.distance)
			and old.inReach == new.inReach
			and math.abs(old.angle - new.angle) < TURN
		)
	if same then
		return
	end
	seek = new
	GroundController.seekChanged:Fire()
end

-- Radians clockwise on the screen from straight ahead to a place on the map (x, z), for every arrow of the UI.
local function angleTo(from: Vector3, to: Vector2): number
	local way, look = Vector2.new(to.X - from.X, to.Y - from.Z), lookVector()
	if way.Magnitude < 0.1 then
		return 0
	end
	-- right of the view = (-look.Z, look.X)
	return math.atan2(way.Y * look.X - way.X * look.Z, way.X * look.X + way.Y * look.Z)
end

GroundController.angleTo = angleTo

-- Answers the habitat a throw would reach right now, or nil.
function GroundController.update(position: Vector3): string?
	local list = siteGrounds()
	if #list == 0 then
		GroundController.clear()
		return nil
	end
	local found = GroundMap.aim(list, position, lookVector(), Grounds.reach, GroundController.getTraces())
	aim = found

	local standing = GroundMap.at(list, position)
	local id = if standing then standing.id else nil
	if id ~= inside then
		inside = id
		if standing then
			GroundController.entered:Fire(standing)
		end
	end

	if found then
		setSeek(nil)
	else
		local ground, distance, edge = GroundMap.nearest(list, position)
		setSeek(if ground and edge
			then {
				title = ground.title, habitat = ground.habitat, distance = distance, angle = angleTo(position, edge),
				inReach = distance < Grounds.reach - 2 and GroundMap.gap(ground, position.Y) <= Grounds.height,
			}
			else nil)
	end
	refreshLuck()
	return if found then found.ground.habitat else nil
end

-- The player is at a single place, in a ship or gone.
function GroundController.clear()
	aim = nil
	inside = nil
	setSeek(nil)
	refreshLuck()
end

-- A catch ------------------------------------------------------------------------

-- Fixes the place of the next catch. Returns its habitat and the direction for the server, or nil if nothing is in reach.
function GroundController.take(): (string?, { number }?)
	local root = rootPart()
	if root == nil then
		return nil, nil
	end
	local look = lookVector()
	local target = GroundMap.aim(siteGrounds(), root.Position, look, Grounds.reach, GroundController.getTraces())
	if target == nil then
		return nil, nil
	end
	held = target
	heldAnchor = anchorOf(target)
	refreshLuck()
	return target.ground.habitat, { look.X, look.Z }
end

-- What the server made of it. Mostly the same; a few studs of difference are not worth moving the treat in the air.
function GroundController.correct(groundId: string, point: Vector3, trace: string?)
	local before = held
	if before == nil then
		return
	end
	local offset = (before.point - point) * Vector3.new(1, 0, 1)
	if before.ground.id == groundId and before.trace == trace and offset.Magnitude < 6 then
		return
	end
	for _, ground in siteGrounds() do
		if ground.id == groundId then
			local target: Types.GroundAim = { ground = ground, point = point, inside = before.inside, trace = trace }
			held = target
			heldAnchor = anchorOf(target)
			refreshLuck()
			return
		end
	end
end

function GroundController.release()
	held = nil
	heldAnchor = nil
	refreshLuck()
end

-- During a catch: habitat as long as the player stays close enough, else nil.
function GroundController.getHeld(position: Vector3): (boolean, string?)
	local target = held
	if target == nil then
		return false, nil
	end
	local offset = (target.point - position) * Vector3.new(1, 0, 1)
	return true, if offset.Magnitude <= Grounds.reach + Grounds.holdSlack then target.ground.habitat else nil
end

-- After a successful catch in the held ground; the server counts the same.
function GroundController.countCatch()
	local target = held
	if target then
		Fresh.count(visits, target.ground.id, os.clock())
		refreshLuck()
	end
end

-- Reading ---------------------------------------------------------------------------

-- Where the alien comes out: point of the running catch, else of the next throw. nil for any other habitat.
function GroundController.getAnchor(habitat: string): CFrame?
	local now = current()
	if now == nil or now.ground.habitat ~= habitat then
		return nil
	end
	return heldAnchor or anchorOf(now)
end

-- The ground that a throw would reach right now.
function GroundController.getAimId(): string?
	local now = current()
	return if now then now.ground.id else nil
end

function GroundController.getSeek(): Seek?
	return seek
end

function GroundController.isInside(): boolean
	return inside ~= nil
end

-- Auto Catch only works for someone who has sat down in the cover, not for everybody who walks past it.
function GroundController.isResting(): boolean
	local root = rootPart()
	return inside ~= nil and root ~= nil and (root.AssemblyLinearVelocity * Vector3.new(1, 0, 1)).Magnitude < STILL_SPEED
end

function GroundController.isFreshGround(groundId: string): boolean
	return isFresh(groundId)
end

-- Distance and screen angle of the nearest place where the cover moves.
function GroundController.getNearestTrace(): (number?, number?)
	local root = rootPart()
	if root == nil then
		return nil, nil
	end
	local best: Vector3? = nil
	local bestDistance = math.huge
	for _, trace in GroundController.getTraces() do
		local distance = (trace.position - root.Position).Magnitude
		if distance < bestDistance then
			best, bestDistance = trace.position, distance
		end
	end
	if best == nil then
		return nil, nil
	end
	return bestDistance, angleTo(root.Position, Vector2.new(best.X, best.Z))
end

local function onTraces(message: any)
	if type(message) ~= "table" or type(message.site) ~= "string" or type(message.list) ~= "table" then
		return
	end
	traces[message.site] = message.list
	GroundController.tracesChanged:Fire()
end

function GroundController.start()
	if started then
		return
	end
	started = true
	local function forget()
		table.clear(cached)
	end
	CollectionService:GetInstanceAddedSignal(Grounds.tag):Connect(forget)
	CollectionService:GetInstanceRemovedSignal(Grounds.tag):Connect(forget)
	Net.on("Trace.State", onTraces)
	State.addRule({
		source = "trace",
		luck = function(spotId: string): number
			local now = current()
			return if now and now.trace and now.ground.habitat == spotId then Grounds.trace.luck else 0
		end,
		trace = function(spotId: string): boolean
			local now = current()
			return now ~= nil and now.trace ~= nil and now.ground.habitat == spotId
		end,
	})
	State.addRule({
		source = "fresh",
		luck = function(spotId: string): number
			local now = current()
			return if now and now.ground.habitat == spotId and isFresh(now.ground.id) then Grounds.fresh.luck else 0
		end,
	})
end

return GroundController
