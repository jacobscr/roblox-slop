--!strict
-- Catching. The server draws everything at Begin and replays the player's taps and inputs at Finish.
-- A rare alien that runs off hides in the same place for a while, and the next throw there brings it again.
-- One open catch per player. Handlers never yield, so two calls cannot interleave.

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Aliens = require(Shared.Config.Aliens)
local LightSigns = require(Shared.Config.LightSigns)
local Economy = require(Shared.Config.Economy)
local Rarities = require(Shared.Config.Rarities)
local WorldEvents = require(Shared.Config.WorldEvents)
local Grounds = require(Shared.Config.Grounds)
local Sites = require(Shared.Config.Sites)
local Treats = require(Shared.Config.Treats)
local CatchSim = require(Shared.Logic.CatchSim)
local Index = require(Shared.Logic.Index)
local LureSim = require(Shared.Logic.LureSim)
local Luck = require(Shared.Logic.Luck)
local Roll = require(Shared.Logic.Roll)
local Stats = require(Shared.Logic.Stats)
local Value = require(Shared.Logic.Value)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local ConditionService = require(script.Parent.ConditionService)
local InventoryService = require(script.Parent.InventoryService)
local ProfileOps = require(script.Parent.ProfileOps)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

local MAX_SEED = 2 ^ 31 - 1
local SWEEP_TIME = 5

type OpenCatch = {
	token: string,
	profile: Types.Profile,
	spot: string, -- in a ground the id of its habitat
	place: Types.GroundPlace?, -- only in a ground
	plan: Types.Plan,
	lure: Types.LurePlan,
	startedAt: number, -- os.clock
	lureTime: number, -- without a single tap
	expiresAt: number,
	alien: string,
	size: Types.SizeId,
	shiny: boolean,
	variant: boolean,
	atMoment: boolean, -- the favourite moment of the species, as it was at the throw
	night: boolean,
	quick: boolean,
	treat: string?, -- used up at Begin, given back unless the catch succeeds
}

export type CaughtInfo = {
	caught: Types.CaughtAlien,
	rarity: Types.RarityId,
	spot: string,
	place: Types.GroundPlace?,
	night: boolean,
	perfect: boolean,
	quick: boolean,
	isNew: boolean,
	value: number,
}

local CatchService = {}

local begun: Signal.Signal<Player, string, Types.GroundPlace?> = Signal.new() -- spot id, place in a ground
local caughtSignal: Signal.Signal<Player, CaughtInfo> = Signal.new()
-- reason: "fled" (played and lost), "missed" (never held, or Back), "expired", "cancelled"
local lost: Signal.Signal<Player, string> = Signal.new()
CatchService.begun = begun
CatchService.caught = caughtSignal
CatchService.lost = lost

local rng = Random.new()
local open: { [Player]: OpenCatch } = {}

-- The alien that ran off last and still hides. key = ground or single place; one at a time per player.
type Hiding = { key: string, alien: string, size: Types.SizeId, shiny: boolean, variant: boolean, tries: number, untilTime: number }
local hidingOf: { [Player]: Hiding } = {}
-- Dropping a catch early must not reroll faster than playing it: the next lure is stretched
-- until this time. Otherwise a cheater would skip everything that is not legendary.
local nextPeekAt: { [Player]: number } = {}
local forced: { [Player]: { alien: string, size: Types.SizeId?, shiny: boolean?, variant: boolean? } } = {}

-- Rules of other services for spots and grounds (sightings, hidden spots, traces). None of these functions may yield.
-- `place` is only there in a ground; spotId is its habitat then.
export type SpotRule = {
	allow: ((player: Player, spotId: string, place: Types.GroundPlace?) -> string?)?, -- an error code refuses the lure
	luck: ((player: Player, spotId: string, place: Types.GroundPlace?) -> number)?, -- added to the luck as `source`
	source: ("hidden" | "trace" | "fresh")?, -- nil = "hidden"
	lure: ((player: Player, spotId: string, place: Types.GroundPlace?) -> number)?, -- the waiting time is multiplied by this
	odds: ((player: Player, spotId: string, base: Types.OddsTable) -> Types.OddsTable?)?, -- nil = unchanged
	-- last word on what was drawn; not asked for the very first catch of a player
	settle: ((
		player: Player,
		spotId: string,
		alien: string,
		size: Types.SizeId,
		shiny: boolean,
		variant: boolean
	) -> (string, Types.SizeId, boolean, boolean))?,
}
local rules: { SpotRule } = {}

function CatchService.addRule(rule: SpotRule)
	table.insert(rules, rule)
end

-- Ships are not at a ground spot. true or false decides, nil = the normal rule.
local placeCheck: ((player: Player, spotId: string) -> boolean?)? = nil

function CatchService.setPlaceCheck(check: (player: Player, spotId: string) -> boolean?)
	placeCheck = check
end

-- Where the cover moves on a site right now; a throw that passes close by goes there (GroundMap.aim).
local tracesOf: ((siteId: string) -> { Types.Trace })? = nil

function CatchService.setTraces(list: (siteId: string) -> { Types.Trace })
	tracesOf = list
end

-- Studio tests only: decides what the player's next lure brings.
function CatchService.forceNext(player: Player, alienId: string, size: Types.SizeId?, shiny: boolean?, variant: boolean?)
	assert(RunService:IsStudio() and Aliens.byId[alienId], "forceNext: Studio and a known alien only")
	forced[player] = { alien = alienId, size = size, shiny = shiny, variant = variant }
end

-- Sightings end by themselves and bring their own alien, so nothing hides there.
local function hidingKey(spotId: string, place: Types.GroundPlace?): string?
	if place then
		return place.ground.id
	end
	return if string.sub(spotId, -#WorldEvents.sighting.spotSuffix) == WorldEvents.sighting.spotSuffix then nil else spotId
end

local function hidingAt(player: Player, spotId: string, place: Types.GroundPlace?): Hiding?
	local hiding = hidingOf[player]
	if hiding and os.clock() >= hiding.untilTime then
		hidingOf[player] = nil
		return nil
	end
	return if hiding and hiding.key == hidingKey(spotId, place) then hiding else nil
end

-- After a lost catch. Only a real flight costs a try; the time never starts again.
local function hide(player: Player, lostCatch: OpenCatch, fled: boolean)
	local rarity = Rarities.byId[lostCatch.plan.rarity]
	local key = hidingKey(lostCatch.spot, lostCatch.place)
	local tries = Economy.secondChance.tries[rarity.id]
	if key == nil or tries == nil then
		return
	end
	local hiding = hidingAt(player, lostCatch.spot, lostCatch.place)
	if hiding == nil or hiding.alien ~= lostCatch.alien then
		hidingOf[player] = {
			key = key,
			alien = lostCatch.alien,
			size = lostCatch.size,
			shiny = lostCatch.shiny,
			variant = lostCatch.variant,
			tries = tries,
			untilTime = os.clock() + Economy.secondChance.seconds,
		}
	elseif fled then
		hiding.tries -= 1
		if hiding.tries <= 0 then
			hidingOf[player] = nil
		end
	end
end

-- For the answer to the client: { key, tries, seconds }, or nil when nothing hides.
local function describeHiding(player: Player): { [string]: any }?
	local hiding = hidingOf[player]
	return if hiding then { key = hiding.key, tries = hiding.tries, seconds = math.max(0, hiding.untilTime - os.clock()) } else nil
end

function CatchService.isBusy(player: Player): boolean
	return open[player] ~= nil
end

local function buddyNear(player: Player): boolean
	local root = WorldMap.root(player)
	if root == nil then
		return false
	end
	for _, other in Players:GetPlayers() do
		if other ~= player then
			local otherRoot = WorldMap.root(other)
			if otherRoot and (otherRoot.Position - root.Position).Magnitude <= Economy.luck.buddyRange then
				return true
			end
		end
	end
	return false
end

-- Ends an open catch without success and gives the treat back. earlyUntil = see nextPeekAt.
local function giveUp(player: Player, reason: string, earlyUntil: number)
	local current = open[player]
	if current == nil then
		return
	end
	open[player] = nil
	nextPeekAt[player] = earlyUntil
	hide(player, current, reason == "fled")
	-- current.profile, not get(): on leaving, the port may already have let go of the player.
	if current.treat then
		ProfileOps.addTreat(player, current.profile, current.treat, 1)
	end
	lost:Fire(player, reason)
end

local function cancel(player: Player, reason: string)
	local current = open[player]
	if current then
		giveUp(player, reason, current.startedAt + current.lureTime + Economy.catch.greetTime)
	end
end

-- The treat to use for this catch, or nil. Clears an active treat that ran out.
local function treatFor(player: Player, profile: Types.Profile): string?
	local active = profile.activeTreat
	if active == nil then
		return nil
	end
	if (profile.treats[active] or 0) >= 1 then
		return active
	end
	profile.activeTreat = nil
	ProfileOps.changed(player, "activeTreat")
	return nil
end

-- { x, z } from the client as a direction, or nil. Only the direction comes from there, never the place.
local function direction(look: unknown): Vector3?
	if type(look) ~= "table" then
		return nil
	end
	local x, z = (look :: any)[1], (look :: any)[2]
	if type(x) ~= "number" or type(z) ~= "number" or x ~= x or z ~= z then
		return nil
	end
	local way = Vector3.new(math.clamp(x, -1, 1), 0, math.clamp(z, -1, 1))
	return if way.Magnitude > 0.01 then way.Unit else nil
end

-- wanted = id of a single place, or Grounds.word with a direction.
local function begin(player: Player, wanted: unknown, look: unknown): any
	if type(wanted) ~= "string" then
		return { ok = false, error = "invalid" }
	end
	local way = if wanted == Grounds.word then direction(look) else nil
	local spot = Sites.spots.byId[wanted]
	-- A habitat can not be asked for by name: which one it is depends on where the player stands.
	if way == nil and (spot == nil or spot.kind == "ground") then
		return { ok = false, error = "invalid" }
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return { ok = false, error = "loading" }
	end
	if TravelService.isFlying(player) then
		return { ok = false, error = "flying" }
	end
	local now = os.clock()
	local current = open[player]
	if current and now >= current.expiresAt then
		cancel(player, "expired")
	elseif current then
		-- The token lets a client that lost track close the old catch with Finish(token, {}).
		return { ok = false, error = "busy", token = current.token }
	end
	local place: Types.GroundPlace? = nil
	if way then
		-- Nobody throws out of a ship: any answer but nil means that the player is flying one.
		local aim = if placeCheck and placeCheck(player, Grounds.word) ~= nil
			then nil
			else WorldMap.groundAt(player, profile.site, way, if tracesOf then tracesOf(profile.site) else nil)
		if aim == nil then
			return { ok = false, error = "noGround" }
		end
		place = { ground = aim.ground, point = aim.point, trace = aim.trace }
		spot = Sites.spots.byId[aim.ground.habitat]
	else
		local placed = if placeCheck then placeCheck(player, wanted) else nil
		if placed == nil then
			placed = profile.site == spot.site and WorldMap.isAtSpot(player, wanted)
		end
		if not placed then
			return { ok = false, error = "far" }
		end
	end
	local spotId = spot.id
	local ruleLuck: { [string]: number } = { hidden = 0, trace = 0, fresh = 0 }
	local lureMult = 1
	for _, rule in rules do
		local refused = if rule.allow then rule.allow(player, spotId, place) else nil
		if refused then
			return { ok = false, error = refused }
		end
		ruleLuck[rule.source or "hidden"] += if rule.luck then rule.luck(player, spotId, place) else 0
		lureMult *= if rule.lure then rule.lure(player, spotId, place) else 1
	end
	if InventoryService.isFull(profile) then
		return { ok = false, error = "full" }
	end

	-- The first catch is plain and quick, so a treat would be wasted on it.
	local isFirst = profile.stats.catches == 0
	local hiding = if isFirst or forced[player] then nil else hidingAt(player, spotId, place)
	local treat: string? = nil
	if not isFirst then
		treat = treatFor(player, profile)
	end
	if treat and hiding and Treats.byId[treat].lureMult == 1 then
		treat = nil -- it brings luck only, and who comes is known already
	end

	local stats = Stats.withFleeStreak(Stats.of(profile.gear, treat), profile.fleeStreak)
	local conditions = ConditionService.getContext(spot.site)
	local luck = Luck.total(
		Luck.sources(
			stats,
			conditions.weather,
			buddyNear(player),
			Index.completedSites(profile.claimed),
			ruleLuck.hidden,
			ruleLuck.trace,
			ruleLuck.fresh
		)
	)
	local ctx: Types.CatchContext = {
		luck = luck,
		night = conditions.night,
		golden = conditions.golden,
		weather = conditions.weather,
		trace = place ~= nil and place.trace ~= nil,
	}

	local alienId: string, size: Types.SizeId, shiny: boolean, variant: boolean
	if isFirst then
		alienId, size, shiny, variant = Roll.firstCatch(rng, spotId)
	elseif hiding then
		alienId, size, shiny, variant = hiding.alien, hiding.size, hiding.shiny, hiding.variant
	else
		local odds = Luck.odds(spotId, ctx)
		for _, rule in rules do
			odds = if rule.odds then rule.odds(player, spotId, odds) or odds else odds
		end
		alienId, size, shiny, variant = Roll.withOdds(rng, odds, ctx)
		for _, rule in rules do
			if rule.settle then
				alienId, size, shiny, variant = rule.settle(player, spotId, alienId, size, shiny, variant)
			end
		end
	end
	local fixed = forced[player]
	if fixed then
		forced[player] = nil
		alienId, size = fixed.alien, fixed.size or size
		shiny, variant = fixed.shiny == true, fixed.variant == true
	end
	local alien = Aliens.byId[alienId]
	local plan = CatchSim.plan(rng:NextInteger(1, MAX_SEED), alien.rarity, stats, alienId, size)
	-- The stretch against rerolls comes before the first rustle, so neither rules nor taps can shorten it.
	local stretch = math.max(0, (nextPeekAt[player] or 0) - now)
	local lure = if isFirst then LureSim.firstPlan(stretch) else LureSim.plan(rng, alien.rarity, stats, lureMult, stretch)
	local lureTime = LureSim.waitTime(lure)

	local entry = profile.index[alienId]
	local quick = entry ~= nil
		and entry.n >= Economy.quickCatch.speciesCatches
		and table.find(Economy.quickCatch.rarities, alien.rarity) ~= nil

	local token = HttpService:GenerateGUID(false)
	open[player] = {
		token = token,
		profile = profile,
		spot = spotId,
		place = place,
		plan = plan,
		lure = lure,
		startedAt = now,
		lureTime = lureTime,
		-- Auto Catch may wait `callWait` for the player, which is longer than the greeting.
		expiresAt = now
			+ lureTime
			+ math.max(Economy.catch.greetTime, Economy.autoCatch.callWait)
			+ plan.patience
			+ Economy.catch.expireMargin,
		alien = alienId,
		size = size,
		shiny = shiny,
		variant = variant,
		night = conditions.night,
		atMoment = LightSigns.isMoment(alienId, ctx),
		quick = quick,
		treat = treat,
	}
	if treat then
		profile.treats[treat] -= 1
		ProfileOps.changed(player, "treats")
	end
	begun:Fire(player, spotId, place)
	return {
		ok = true,
		token = token,
		lureTime = lureTime, -- without a tap; taps shorten it (Logic/LureSim)
		lure = lure,
		rarity = alien.rarity,
		shape = alienId, -- only for the black shape that looks out of the cover; the prize itself is told by Catch.Finish
		plan = plan,
		quick = quick,
		isNew = entry == nil,
		treat = treat,
		spot = spotId,
		ground = if place then place.ground.id else nil,
		point = if place then place.point else nil,
		trace = if place then place.trace else nil,
		fresh = ruleLuck.fresh > 0,
		again = hiding ~= nil,
	}
end

-- Marks the species in the alien book. Returns isNew, isRecord.
local function record(profile: Types.Profile, caught: Types.CaughtAlien, atMoment: boolean, perfect: boolean): (boolean, boolean)
	local entry = profile.index[caught.a]
	if entry == nil then
		profile.index[caught.a] = { n = 1, best = caught.z, sh = caught.sh, wv = caught.wv, mo = atMoment or nil, pf = perfect or nil }
		return true, false
	end
	entry.n += 1
	entry.sh = entry.sh or caught.sh
	entry.wv = entry.wv or caught.wv
	entry.mo = entry.mo or atMoment or nil
	entry.pf = entry.pf or perfect or nil
	if Economy.sizes.byId[caught.z].order > Economy.sizes.byId[entry.best].order then
		entry.best = caught.z
		return false, true
	end
	return false, false
end

local function succeed(player: Player, current: OpenCatch, perfect: boolean, quick: boolean): any
	open[player] = nil
	nextPeekAt[player] = nil
	local hiding = hidingAt(player, current.spot, current.place)
	if hiding and hiding.alien == current.alien then
		hidingOf[player] = nil
	end
	local profile = current.profile
	local caught: Types.CaughtAlien = {
		u = HttpService:GenerateGUID(false),
		a = current.alien,
		z = current.size,
		sh = if current.shiny then true else nil,
		wv = if current.variant then true else nil,
		t = os.time(),
	}
	InventoryService.add(player, profile, caught)
	local isNew, isRecord = record(profile, caught, current.atMoment, perfect)
	ProfileOps.changed(player, "index")
	profile.stats.catches += 1
	ProfileOps.changed(player, "stats")
	if profile.fleeStreak ~= 0 then
		profile.fleeStreak = 0
		ProfileOps.changed(player, "fleeStreak")
	end
	if current.treat and profile.activeTreat == current.treat and (profile.treats[current.treat] or 0) < 1 then
		profile.activeTreat = nil
		ProfileOps.changed(player, "activeTreat")
	end
	local bonus = if perfect then Value.perfectBonus(caught) else 0
	ProfileOps.addStardust(player, profile, bonus)

	local value = Value.of(caught)
	caughtSignal:Fire(player, {
		caught = caught,
		rarity = current.plan.rarity,
		spot = current.spot,
		place = current.place,
		night = current.night,
		perfect = perfect,
		quick = quick,
		isNew = isNew,
		value = value,
	})
	return {
		ok = true,
		caught = caught,
		value = value,
		isNew = isNew,
		isRecord = isRecord,
		fled = false,
		perfect = perfect,
		bonus = bonus,
		stardust = profile.stardust,
	}
end

-- Returns the open catch that belongs to the token, or an error code.
local function claim(player: Player, token: unknown): (OpenCatch?, string)
	if type(token) ~= "string" then
		return nil, "invalid"
	end
	local profile = ProfileOps.get(player)
	if profile == nil then
		return nil, "loading"
	end
	local current = open[player]
	if current == nil or current.token ~= token then
		return nil, "expired"
	end
	if os.clock() >= current.expiresAt or current.profile ~= profile then
		cancel(player, "expired")
		return nil, "expired"
	end
	return current, ""
end

-- Seconds the alien took to come out, for the taps the client reports. nil = the list makes no sense.
local function lureTimeOf(current: OpenCatch, taps: unknown): number?
	if taps == nil then
		return current.lureTime
	end
	return if type(taps) == "table" then LureSim.evaluate(current.lure, taps :: any) else nil
end

-- "early" keeps the catch open; `wait` is the number of seconds until the same call can work.
local function tooEarly(current: OpenCatch, lureTime: number, playTime: number): any
	local wait = current.startedAt + lureTime + playTime - Economy.catch.timeTolerance - os.clock()
	if wait > 0 then
		return { ok = false, error = "early", wait = wait }
	end
	return nil
end

local function finish(player: Player, token: unknown, inputs: unknown, taps: unknown): any
	if type(inputs) ~= "table" then
		return { ok = false, error = "invalid" }
	end
	local current, problem = claim(player, token)
	if current == nil then
		return { ok = false, error = problem }
	end
	local result = CatchSim.evaluate(current.plan, inputs :: any)
	local lureTime = lureTimeOf(current, taps)
	if not result.valid or lureTime == nil then
		return { ok = false, error = "invalid" }
	end
	if result.success then
		local early = tooEarly(current, lureTime, result.finishTime)
		if early then
			return early
		end
		return succeed(player, current, result.perfect, false)
	end

	local played = #(inputs :: any) > 0
	if played then
		local profile = current.profile
		profile.stats.flees += 1
		profile.fleeStreak += 1
		ProfileOps.changed(player, "stats")
		ProfileOps.changed(player, "fleeStreak")
		giveUp(player, "fled", current.startedAt + lureTime + result.finishTime)
	else
		cancel(player, "missed")
	end
	return { ok = true, fled = true, value = 0, isNew = false, treatBack = current.treat, hiding = describeHiding(player) }
end

local function quickCatch(player: Player, token: unknown, taps: unknown): any
	local current, problem = claim(player, token)
	if current == nil then
		return { ok = false, error = problem }
	end
	if not current.quick then
		return { ok = false, error = "locked" }
	end
	local lureTime = lureTimeOf(current, taps)
	if lureTime == nil then
		return { ok = false, error = "invalid" }
	end
	local early = tooEarly(current, lureTime, Economy.quickCatch.time)
	if early then
		return early
	end
	return succeed(player, current, false, true) -- full value, no perfect bonus
end

function CatchService.init()
	TravelService.departing:Connect(function(player: Player, _siteId: string)
		cancel(player, "cancelled")
	end)
	-- Runs before the save, so the treat is back in the profile.
	ProfileOps.releasing:Connect(function(player: Player, _profile: Types.Profile)
		cancel(player, "cancelled")
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		cancel(player, "cancelled")
		nextPeekAt[player] = nil
		forced[player] = nil
		hidingOf[player] = nil
	end)
end

function CatchService.start()
	NetPort.on("Catch.Begin", begin)
	NetPort.on("Catch.Finish", finish)
	NetPort.on("Catch.Quick", quickCatch)

	local function watch(player: Player)
		player.CharacterRemoving:Connect(function()
			cancel(player, "cancelled")
		end)
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end

	task.spawn(function()
		while true do
			task.wait(SWEEP_TIME)
			local now = os.clock()
			for player, current in table.clone(open) do
				if now >= current.expiresAt then
					cancel(player, "expired")
				end
			end
		end
	end)
end

return table.freeze(CatchService)
