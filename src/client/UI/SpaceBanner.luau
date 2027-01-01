--!strict
-- What the big banner says in space: the zone the ship flies into, and the start and end of a tide.
-- The banner itself belongs to FlightHud. A catch is never covered: what comes up meanwhile waits for its end.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Gear = require(Shared.Config.Gear)
local SpaceZones = require(Shared.Config.SpaceZones)
local Strings = require(Shared.Config.Strings)
local Format = require(Shared.Logic.Format)
local Index = require(Shared.Logic.Index)

local FlightController = require(script.Parent.Parent.Controllers.FlightController)
local HiddenSpotController = require(script.Parent.Parent.Controllers.HiddenSpotController)
local SpaceController = require(script.Parent.Parent.Controllers.SpaceController)
local State = require(script.Parent.Parent.State)
local CatchView = require(script.Parent.CatchView)
local FlightHud = require(script.Parent.FlightHud)
local Kit = require(script.Parent.Kit)

type Message = { title: string, line: string?, color: Color3, zone: string? }

local AGAIN = 60 -- seconds the same zone stays quiet
local AFTER_CATCH = 1
local TIDE_DELAY = 3 -- after a zone banner

local SpaceBanner = {}

local started = false
local waiting: Message? = nil
local saidAt: { [string]: number } = {}
local lastAt = -math.huge

local function isCatching(): boolean
	return CatchView.isCatching(CatchView.get().stage)
end

local function show(message: Message)
	if not State.isInSpace() then
		return
	elseif isCatching() then
		waiting = message
		return
	end
	if message.zone then
		-- The ship may be somewhere else after a catch.
		if FlightController.getZone() ~= message.zone then
			return
		end
		saidAt[message.zone] = os.clock()
	end
	lastAt = os.clock()
	-- Some places are as dark as the space behind the title.
	FlightHud.showBanner(message.title, message.line, Kit.readable(message.color))
end

local function zoneMessage(id: string): Message?
	local zone = SpaceZones.byId[id]
	local profile = State.getProfile()
	if zone == nil or profile == nil or id == SpaceZones.open.id then
		return nil
	end
	local _, locked = FlightController.getZone()
	if zone.hidden and not HiddenSpotController.shouldMark(id) then
		return { title = "???", color = zone.color, zone = id }
	elseif locked then
		local rocket = Gear.byId.rocket.tiers[zone.minRocket + 1]
		return {
			title = zone.name,
			line = Strings.get("space.zone.locked", { rocket = rocket.name }),
			color = Kit.Color.calm,
			zone = id,
		}
	end
	local found, total = Index.spotProgress(profile.index, id)
	return {
		title = zone.name,
		line = Strings.get("space.zone.found", { found = found, total = total }),
		color = zone.color,
		zone = id,
	}
end

local function onZone(id: string?)
	if id == nil or os.clock() - (saidAt[id] or -math.huge) < AGAIN then
		return
	end
	local message = zoneMessage(id)
	if message then
		show(message)
	end
end

local function onTide(id: string?, before: string?)
	local def = SpaceZones.tides.byId[id or before or ""]
	if def == nil or not State.isInSpace() then
		return
	end
	local message: Message = {
		title = def.name,
		line = Strings.get(
			if id then `tide.{def.id}.start` else `tide.{def.id}.end`,
			{ luck = Format.luck(def.luck) }
		),
		color = def.color,
	}
	-- Two banners at once: the second would swallow the first.
	task.delay(math.max(0, lastAt + TIDE_DELAY - os.clock()), show, message)
end

function SpaceBanner.start()
	if started then
		return
	end
	started = true
	FlightController.zoneChanged:Connect(onZone)
	local tide = SpaceController.getTide().active
	SpaceController.tideChanged:Connect(function(new: string?)
		local before = tide
		tide = new
		onTide(new, before)
	end)
	CatchView.changed:Connect(function(view: CatchView.View)
		if waiting and not CatchView.isCatching(view.stage) then
			local message = waiting :: Message
			waiting = nil
			task.delay(AFTER_CATCH, show, message)
		end
	end)
end

return SpaceBanner
