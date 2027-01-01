--!strict
-- Life in the large catch grounds (docs/KONZEPT.md, section 14).
--   Traces: at 5 to 8 places of a site the cover moves. Who throws there waits half as long and has more luck. A trace
--   ends after 3 catches by anyone or after 2 minutes and comes back in another ground.
--   Fresh ground: the first catches in a ground one has not used for 5 minutes bring a little more luck.
-- Both only act through CatchService.addRule. There is no remote from the client, which only shows what Trace.State says.
-- Shared by everybody on the site, and only while somebody is there.

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Grounds = require(Shared.Config.Grounds)
local Sites = require(Shared.Config.Sites)
local Net = require(Shared.Net)
local Fresh = require(Shared.Logic.Fresh)
local GroundMap = require(Shared.Logic.GroundMap)
local Traces = require(Shared.Logic.Traces)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)
local DataService = require(script.Parent.DataService)
local ProfileOps = require(script.Parent.ProfileOps)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

local REMOTE = "Trace.State"
local STEP_SECONDS = 1
local RULE = Grounds.trace

local GroundService = {}

local rng = Random.new()
local traces: { [string]: { Types.Trace } } = {} -- by site id
local lastGround: { [string]: string } = {} -- the ground that lost a trace last
-- By user id, so that leaving and coming back does not make a ground fresh again.
local visits: { [number]: Fresh.Visits } = {}

-- Players ---------------------------------------------------------------------

local function playersAt(siteId: string): { Player }
	local list: { Player } = {}
	for _, player in Players:GetPlayers() do
		local profile = ProfileOps.get(player)
		if profile and WorldMap.placeOf(player, profile) == siteId and not TravelService.isFlying(player) then
			table.insert(list, player)
		end
	end
	return list
end

local function send(player: Player, siteId: string)
	NetPort.fire(player, REMOTE, { site = siteId, list = traces[siteId] or {} })
end

local function broadcast(siteId: string)
	for _, player in playersAt(siteId) do
		send(player, siteId)
	end
end

-- Traces ------------------------------------------------------------------------

-- Top of whatever lies there, water included: a ripple is on the water, not on the bed.
local function surface(ground: Types.Ground, point: Vector2): Vector3
	local low: number, high: number = math.huge, -math.huge
	for _, shape in ground.shapes do
		low = math.min(low, shape.low)
		high = math.max(high, shape.high)
	end
	local ignore: { Instance } = {}
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	params.IgnoreWater = false
	local hit = Workspace:Raycast(Vector3.new(point.X, high, point.Y), Vector3.new(0, low - high - 4, 0), params)
	return if hit then hit.Position else Vector3.new(point.X, low, point.Y)
end

local function add(siteId: string, ground: Types.Ground, point: Vector2)
	local list = traces[siteId] or {}
	traces[siteId] = list
	local trace: Types.Trace = {
		id = HttpService:GenerateGUID(false),
		ground = ground.id,
		habitat = ground.habitat,
		position = surface(ground, point),
		endsAt = Workspace:GetServerTimeNow() + RULE.duration * rng:NextNumber(0.75, 1), -- so they do not all jump at once
		left = RULE.catches,
	}
	table.insert(list, trace)
end

local function step(siteId: string)
	local list: { Types.Trace } = traces[siteId] or {}
	local grounds = WorldMap.grounds(siteId)
	if #grounds == 0 or #playersAt(siteId) == 0 then
		traces[siteId] = nil
		return
	end
	local now = Workspace:GetServerTimeNow()
	local changed = false
	for index = #list, 1, -1 do
		if now >= list[index].endsAt or list[index].left <= 0 then
			lastGround[siteId] = list[index].ground
			table.remove(list, index)
			changed = true
		end
	end
	for _ = #list + 1, Traces.count(#grounds) do
		local ground, point = Traces.pick(rng, grounds, traces[siteId] or {}, lastGround[siteId])
		if ground == nil or point == nil then
			break
		end
		add(siteId, ground, point)
		changed = true
	end
	if changed then
		broadcast(siteId)
	end
end

-- Traces that still run. CatchService asks for it with every throw, so none works after its end.
function GroundService.getTraces(siteId: string): { Types.Trace }
	local now = Workspace:GetServerTimeNow()
	local list: { Types.Trace } = {}
	for _, trace in traces[siteId] or {} do
		if now < trace.endsAt and trace.left > 0 then
			table.insert(list, trace)
		end
	end
	return list
end

-- Studio tests only: a new trace in the ground nearest to the player, in place of the one that is there. Returns its id.
function GroundService.force(player: Player, siteId: string): string?
	assert(RunService:IsStudio(), "GroundService.force: Studio only")
	local root = WorldMap.root(player)
	local ground = if root then GroundMap.nearest(WorldMap.grounds(siteId), root.Position) else nil
	if ground == nil then
		return nil
	end
	local others: { Types.Trace } = {}
	for _, trace in traces[siteId] or {} do
		if trace.ground ~= ground.id then
			table.insert(others, trace)
		end
	end
	local point = Traces.point(rng, ground, others)
	if point == nil then
		return nil
	end
	traces[siteId] = others
	add(siteId, ground, point)
	broadcast(siteId)
	return others[#others].id
end

-- Rules -------------------------------------------------------------------------

local function isFresh(player: Player, groundId: string): boolean
	return Fresh.isFresh(visits[player.UserId] or {}, groundId, os.clock())
end

local function onCaught(player: Player, info: CatchService.CaughtInfo)
	local place = info.place
	if place == nil then
		return
	end
	local mine = visits[player.UserId] or {}
	visits[player.UserId] = mine
	Fresh.count(mine, place.ground.id, os.clock())
	if place.trace == nil then
		return
	end
	local siteId = Sites.spots.byId[info.spot].site
	for _, trace in traces[siteId] or {} do
		if trace.id == place.trace then
			trace.left -= 1
			if trace.left <= 0 then
				step(siteId) -- goes away at once and comes back elsewhere
			end
			return
		end
	end
end

-- People who have been away longer than a ground needs to be fresh again.
local function forget()
	local now = os.clock()
	for userId, mine in visits do
		local recent = false
		for _, visit in mine do
			recent = recent or now - visit.last < Grounds.fresh.pause
		end
		if not recent then
			visits[userId] = nil
		end
	end
end

function GroundService.init()
	CatchService.setTraces(GroundService.getTraces)
	CatchService.addRule({
		source = "trace",
		luck = function(_player: Player, _spotId: string, place: Types.GroundPlace?): number
			return if place and place.trace then RULE.luck else 0
		end,
		lure = function(_player: Player, _spotId: string, place: Types.GroundPlace?): number
			return if place and place.trace then RULE.lure else 1
		end,
	})
	CatchService.addRule({
		source = "fresh",
		luck = function(player: Player, _spotId: string, place: Types.GroundPlace?): number
			return if place and isFresh(player, place.ground.id) then Grounds.fresh.luck else 0
		end,
	})
	CatchService.caught:Connect(onCaught)
	TravelService.arrived:Connect(send)
	DataService.requested:Connect(function(player: Player)
		local profile = ProfileOps.get(player)
		if profile then
			send(player, profile.site)
		end
	end)
	Players.PlayerRemoving:Connect(forget)
end

function GroundService.start()
	assert(Net.byName[REMOTE], "Shared/Net does not know " .. REMOTE)
	task.spawn(function()
		while true do
			task.wait(STEP_SECONDS)
			for _, site in Sites.list do
				if site.habitats then
					local good, problem = pcall(step, site.id)
					if not good then
						warn("[StarPals] GroundService step failed: " .. tostring(problem))
					end
				end
			end
		end
	end)
end

return table.freeze(GroundService)
