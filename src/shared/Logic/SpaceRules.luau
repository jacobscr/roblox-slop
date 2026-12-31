--!strict
-- Pure rules of everything to do in the Starsea besides catching: flown way, ring races, comet dust, Luma, kiosks and
-- the list of function marks in the world. No services, no state, so server, client and tests share it.
-- Positions are relative to the middle of the Starsea like in Config/SpaceZones, times seconds.

local Types = require(script.Parent.Parent.Types)
local Flight = require(script.Parent.Parent.Config.Flight)
local Shards = require(script.Parent.Parent.Config.Shards)
local SpaceZones = require(script.Parent.Parent.Config.SpaceZones)
local Treats = require(script.Parent.Parent.Config.Treats)

export type Sample = { at: number, position: Vector3 }
export type Course = { race: SpaceZones.RingRace, rings: { Vector3 } }
export type Run = {
	race: string,
	rocket: number, -- the ship that started; its speed sets the medal times
	next: number, -- ring to fly through, #rings + 1 = back to the first one
	startedAt: number,
	limit: number, -- older than this the run ends
}
export type RaceEvent = {
	kind: string, -- "start", "ring", "finish" or "lost"
	race: string,
	ring: number?, -- "ring": the one just passed
	at: number,
	seconds: number?, -- "finish"
	medal: number?, -- "finish": 0 none, 1 bronze, 2 silver, 3 gold
}
export type RaceRecord = { day: number, medal: number, best: number } -- medal of that UTC day
export type Dust = { pass: number, seconds: number, paid: number }
export type Mark = { tag: string, name: string, frame: CFrame, attributes: { [string]: any } }

local RULES = SpaceZones.races.rules
local MEDALS = { "bronze", "silver", "gold" }

local SpaceRules = {}

-- Slack of the server around a ring: the ship it sees is up to one report behind.
SpaceRules.ringSlack = 30
-- Races start by themselves, so whoever flies this far outside of the loop does not want this one.
SpaceRules.raceLeave = 250
-- Seconds of flown way that still count for a pick-up. At full boost a request needs that long to arrive.
SpaceRules.trailTime = 1.5

-- Flown way ------------------------------------------------------------------------------

-- Distance of a point to the way between two positions, and the share of the way where it was closest.
function SpaceRules.segment(from: Vector3, to: Vector3, point: Vector3): (number, number)
	local way = to - from
	local length = way:Dot(way)
	local share = if length > 0 then math.clamp((point - from):Dot(way) / length, 0, 1) else 1
	return (from + way * share - point).Magnitude, share
end

-- Adds a position and forgets everything older than trailTime, but never the last one.
function SpaceRules.addSample(trail: { Sample }, at: number, position: Vector3)
	table.insert(trail, { at = at, position = position })
	while #trail > 2 and trail[2].at < at - SpaceRules.trailTime do
		table.remove(trail, 1)
	end
end

-- Smallest distance of a point to the way flown lately. math.huge without any.
function SpaceRules.trailDistance(trail: { Sample }, point: Vector3): number
	local first = trail[1]
	if first == nil then
		return math.huge
	end
	local best = (first.position - point).Magnitude
	for index = 2, #trail do
		best = math.min(best, (SpaceRules.segment(trail[index - 1].position, trail[index].position, point)))
	end
	return best
end

-- Races ----------------------------------------------------------------------------------

local courses: { Course } = {}
local courseById: { [string]: Course } = {}
for _, race in SpaceZones.races.list do
	local course: Course = { race = race, rings = SpaceZones.raceRings(race) }
	table.insert(courses, course)
	courseById[race.id] = course
end
SpaceRules.courses = { list = courses, byId = courseById }

function SpaceRules.medalOf(race: SpaceZones.RingRace, rocket: number, seconds: number): number
	local times = SpaceZones.raceTimes(race, rocket)
	if seconds <= times.gold then
		return 3
	elseif seconds <= times.silver then
		return 2
	end
	return if seconds <= times.bronze then 1 else 0
end

local function newRun(course: Course, rocket: number, at: number): Run
	local par = SpaceZones.raceTimes(course.race, rocket).gold / RULES.gold
	return { race = course.race.id, rocket = rocket, next = 2, startedAt = at, limit = par * RULES.giveUp }
end

-- One step of the ship from one position to the next. Returns the run that goes on, or nil, and what happened.
-- Races start by themselves at the first ring. Rings count in their order only. Coming back to the first ring with rings
-- missing starts again. `closedUntil`: the first ring of a race sleeps after its finish (restart), by race id.
function SpaceRules.raceStep(
	run: Run?,
	rocket: number,
	from: Sample,
	to: Sample,
	slack: number,
	closedUntil: { [string]: number }
): (Run?, { RaceEvent })
	local events: { RaceEvent } = {}
	local current = run
	local function timeAt(share: number): number
		return from.at + (to.at - from.at) * share
	end

	if current then
		local race = courseById[current.race].race
		if to.at - current.startedAt > current.limit or (to.position - race.center).Magnitude > race.size + SpaceRules.raceLeave then
			table.insert(events, { kind = "lost", race = current.race, at = to.at })
			current = nil
		end
	end
	if current then
		local course = courseById[current.race]
		local count = #course.rings
		local done = 0 -- share of the way that is used up; two rings may lie in one step
		while current.next <= count + 1 do
			local index = if current.next > count then 1 else current.next
			local distance, share = SpaceRules.segment(from.position, to.position, course.rings[index])
			if distance > course.race.ringRadius + slack or share < done then
				break
			end
			done = share
			if current.next > count then
				local seconds = timeAt(share) - current.startedAt
				table.insert(events, {
					kind = "finish",
					race = current.race,
					at = timeAt(share),
					seconds = seconds,
					medal = SpaceRules.medalOf(course.race, current.rocket, seconds),
				})
				closedUntil[current.race] = to.at + RULES.restart
				return nil, events
			end
			table.insert(events, { kind = "ring", race = current.race, ring = current.next, at = timeAt(share) })
			current.next += 1
		end
		if #events > 0 then
			return current, events
		end
	end

	for _, course in courses do
		local id = course.race.id
		if rocket < course.race.minRocket or to.at < (closedUntil[id] or 0) then
			continue
		elseif current and current.race == id and to.at - current.startedAt < RULES.restart then
			continue -- still flying out of the first ring
		end
		local distance, share = SpaceRules.segment(from.position, to.position, course.rings[1])
		if distance <= course.race.ringRadius + slack then
			table.insert(events, { kind = "start", race = id, at = timeAt(share) })
			return newRun(course, rocket, timeAt(share)), events
		end
	end
	return current, events
end

-- The new record after a finished run, and the Stardust it earns before Economy.worldMult. The best medal of a day is
-- paid once; a better one later that day pays the difference.
function SpaceRules.raceReward(old: RaceRecord?, day: number, medal: number, seconds: number): (RaceRecord, number)
	local reward = RULES.reward :: any
	local before = if old and old.day == day then old.medal else 0
	local best = if old and old.best > 0 then math.min(old.best, seconds) else seconds
	local function worth(which: number): number
		return if MEDALS[which] then reward[MEDALS[which]] else 0
	end
	return { day = day, medal = math.max(before, medal), best = best }, math.max(0, worth(medal) - worth(before))
end

function SpaceRules.medalName(medal: number): string?
	return MEDALS[medal]
end

-- Comet ------------------------------------------------------------------------------------

-- Number of the running comet pass, or nil. The same on every server.
function SpaceRules.cometPass(now: number): number?
	return if SpaceZones.tideAt(now).active == "comet_pass"
		then math.floor(now / SpaceZones.tides.times.interval)
		else nil
end

function SpaceRules.inTail(position: Vector3, now: number): boolean
	local comet, ahead = SpaceZones.cometAt(now)
	if comet == nil or ahead == nil then
		return false
	end
	local distance = SpaceRules.segment(comet, comet - ahead * SpaceZones.comet.tailLength, position)
	return distance <= SpaceZones.comet.tailRadius
end

function SpaceRules.newDust(pass: number): Dust
	return { pass = pass, seconds = 0, paid = 0 }
end

-- Dust gathered in this pass that has not been paid, before Economy.worldMult.
function SpaceRules.dustOwed(dust: Dust): number
	local comet = SpaceZones.comet
	return math.floor(math.min(comet.dustMax, dust.seconds * comet.dustPerSecond)) - dust.paid
end

-- "1:04.3"
function SpaceRules.clock(seconds: number): string
	local tenths = math.floor(math.max(0, seconds) * 10 + 0.5)
	return string.format("%d:%02d.%d", tenths // 600, tenths // 10 % 60, tenths % 10)
end

-- Luma -------------------------------------------------------------------------------------

-- What Luma gets: the treat in use, otherwise the cheapest one in the bag.
function SpaceRules.treatToFeed(treats: { [string]: number }, active: string?): string?
	if active and (treats[active] or 0) >= 1 then
		return active
	end
	local best: Types.TreatDef? = nil
	for _, treat in Treats.list do
		if (treats[treat.id] or 0) >= 1 and (best == nil or treat.price < best.price) then
			best = treat
		end
	end
	return if best then best.id else nil
end

-- Luck of a zone for CatchService.addRule and State.addRule. The services for hidden spots already add their part for a
-- hidden zone, so only the rest is returned; together the best single bonus counts.
function SpaceRules.extraLuck(zoneId: string, inShoal: boolean, whaleFriend: boolean, hiddenLuck: number): number
	local zone = SpaceZones.byId[zoneId]
	if zone == nil then
		return 0
	end
	return SpaceZones.spotLuck(zoneId, inShoal, whaleFriend, hiddenLuck) - (if zone.hidden then hiddenLuck else 0)
end

-- Kiosks -----------------------------------------------------------------------------------

export type KioskKind = "station" | "buoy"

local buoys: { { zone: string, position: Vector3 } } = {}
for _, zone in SpaceZones.list do
	local position = SpaceZones.buoyPosition(zone.id)
	if position then
		table.insert(buoys, { zone = zone.id, position = position })
	end
end
SpaceRules.buoys = buoys

-- The kiosk that serves a ship here. The station sells everything, buoys only buy aliens.
function SpaceRules.kioskAt(position: Vector3): (KioskKind?, Vector3?)
	local station = SpaceZones.station
	if (position - station.position).Magnitude <= station.radius + station.dockRange then
		return "station", station.position
	end
	for _, buoy in buoys do
		if (position - buoy.position).Magnitude <= station.buoyRange then
			return "buoy", buoy.position
		end
	end
	return nil, nil
end

-- Function marks -----------------------------------------------------------------------------

-- Everything other services look for by tag, in world coordinates. Pads are missing on purpose: they need a real floor.
function SpaceRules.worldMarks(): { Mark }
	local marks: { Mark } = {}
	for _, zone in SpaceZones.list do
		table.insert(marks, {
			tag = Flight.tags.zone,
			name = "Zone_" .. zone.id,
			frame = CFrame.new(SpaceZones.toWorld(zone.center)),
			attributes = { ZoneId = zone.id, Radius = zone.radius, Inner = zone.inner, MinRocket = zone.minRocket },
		})
		for index, point in SpaceZones.shardFrames(zone.id) do
			table.insert(marks, {
				tag = Shards.numbers.tag,
				name = `Shards_{zone.id}_{index}`,
				frame = point.frame + SpaceZones.center,
				attributes = {
					Kind = point.kind,
					Count = SpaceZones.shards.perPoint,
					Spacing = if point.kind == "trail" then SpaceZones.shards.spacing else SpaceZones.shards.clusterSpacing,
					Exact = true,
				},
			})
		end
	end
	for _, gate in SpaceZones.gates.list do
		table.insert(marks, {
			tag = Flight.tags.gate,
			name = "Gate_" .. gate.siteId,
			frame = CFrame.new(SpaceZones.toWorld(gate.position)),
			attributes = { SiteId = gate.siteId, MinRocket = gate.minRocket, Radius = gate.radius },
		})
	end
	for index, point in SpaceZones.capsulePoints do
		table.insert(marks, {
			tag = Shards.numbers.capsuleTag,
			name = "Capsule_" .. index,
			frame = CFrame.new(SpaceZones.toWorld(point.position)),
			attributes = { District = point.district, CapsuleId = index },
		})
	end
	return marks
end

return table.freeze(SpaceRules)
