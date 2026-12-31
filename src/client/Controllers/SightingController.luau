--!strict
-- Shows the sighting of the current site: light column (seen from everywhere), ground ring and the alien
-- itself, a dark silhouette until somebody has caught it. The server decides everything; this module draws,
-- feeds the boosted odds into State and offers the numbers for banner and compass. No UI in here.
--
-- For the UI: changed(view?), getActive(), getSecondsLeft(), getDistance(), getTarget(), attachBanner().
-- Start it after SpotController, CatchController and GuideController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Aliens = require(Shared.Config.Aliens)
local Rarities = require(Shared.Config.Rarities)
local WorldEvents = require(Shared.Config.WorldEvents)
local Sighting = require(Shared.Logic.Sighting)

local Net = require(script.Parent.Parent.Net) :: any
local State = require(script.Parent.Parent.State)
local AlienModels = require(script.Parent.Parent.Util.AlienModels)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local Spring = require(script.Parent.Parent.Util.Spring)
local AudioController = require(script.Parent.AudioController)
local CatchController = require(script.Parent.CatchController)

export type View = {
	site: string,
	spot: string,
	district: string, -- "" when the builder gave none
	alien: string,
	rarity: Types.RarityId,
	position: Vector3,
	radius: number,
	endsAt: number, -- Workspace:GetServerTimeNow()
	revealed: boolean, -- show the name; before that it is "???"
	used: boolean, -- this player already had the boosted catch
}

local rgb = Color3.fromRGB

local TUTORIAL_DONE = 6
local COLUMN_HEIGHT = 170
local COLUMN_FADE = 0.8 -- seconds
local COLUMN_USED = 0.5 -- share of the light that stays after the player's own catch
local DASHES = 18
local DASH_SIZE = Vector3.new(2.6, 0.25, 0.7)
local PLACE_EVERY, PLACE_TIMES = 3, 4 -- the ground may stream in after the message
local ALIEN_SIZE = "big"
local LOOK_RANGE = 30
local EXCITED_RANGE = 16
local GREET_EVERY = 6
local TURN_SPEED = 6
local HURRY = 10 -- the light pulses in the last seconds
local DARK = rgb(40, 34, 62)
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"

local localPlayer = Players.LocalPlayer :: Player

local SightingController = {}

-- Fires when a sighting starts, changes (revealed, used) or ends (nil), and after a flight.
local changed: Signal.Signal<View?> = Signal.new()
SightingController.changed = changed

local started = false
local bannerAttached = false
local latest: { [string]: View } = {} -- newest message by site
local active: View? = nil
local catching = false -- AlienPresenter shows its own silhouette at this spot

-- Rig: built once, reused -------------------------------------------------------

type Rig = {
	bottom: Part,
	top: Part,
	outer: Beam,
	inner: Beam,
	dashes: { Part },
	poof: ParticleEmitter,
	poofPart: Part,
	highlight: Highlight,
}

local cachedRig: Rig? = nil

local function getRig(): Rig
	local existing = cachedRig
	if existing then
		return existing
	end
	local bottom, from = Fx.carrier("SightingBottom")
	local top, to = Fx.carrier("SightingTop")
	local outer = Fx.beam(from, to)
	outer.Name = "Outer"
	outer.Width0, outer.Width1 = 11, 7
	outer.Segments = 1
	outer.Parent = bottom
	local inner = Fx.beam(from, to)
	inner.Name = "Inner"
	inner.Width0, inner.Width1 = 3.5, 2
	inner.Segments = 1
	inner.Parent = bottom
	local dashes: { Part } = {}
	for index = 1, DASHES do
		dashes[index] = Fx.egg("SightingRing", DASH_SIZE, Color3.new(1, 1, 1), Enum.Material.Neon)
	end
	local poofPart = Fx.carrier("SightingPoof")
	local poof = Fx.emitter("Poof", poofPart, {
		texture = SMOKE,
		size = 2.6,
		lifetime = 0.8,
		speed = 8,
		gravity = -2,
		glow = 0.4,
		fade = 0.35,
	})
	local highlight = Instance.new("Highlight")
	highlight.Name = "SightingGlow"
	highlight.DepthMode = Enum.HighlightDepthMode.Occluded
	highlight.FillColor = DARK
	highlight.OutlineTransparency = 0
	highlight.Enabled = false
	highlight.Parent = Fx.folder()
	local created: Rig = {
		bottom = bottom,
		top = top,
		outer = outer,
		inner = inner,
		dashes = dashes,
		poof = poof,
		poofPart = poofPart,
		highlight = highlight,
	}
	cachedRig = created
	return created
end

-- What is drawn right now ---------------------------------------------------------

local renderConnection: RBXScriptConnection? = nil
local calm = false
local clock = 0
local home: View? = nil -- the sighting the rig stands at; stays until it has faded out
local columnLight = 0 -- 0..1
local appliedLight = -1
local ringShown = false
local placeAt, placed = 0, 0

local built: AlienModels.Built? = nil
local builtKey = ""
local buildingKey = ""
local appliedScale = -1
local size = Spring.new(0, 14, 0.6)
local yaw = 0
local greetAt = 0
local hopFrom = -math.huge

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function removeModel()
	if built then
		local rig = getRig()
		rig.highlight.Enabled = false
		rig.highlight.Adornee = nil
		built.model:Destroy()
		built = nil
	end
	builtKey = ""
	appliedScale = -1
end

local function keyOf(view: View): string
	return `{view.site}|{view.alien}|{view.endsAt}|{tostring(view.revealed)}`
end

-- The first build may yield, so it runs in its own thread and checks afterwards if it is still wanted.
local function ensureModel(view: View)
	local key = keyOf(view)
	if builtKey == key or buildingKey == key then
		return
	end
	local alien = Aliens.byId[view.alien]
	if alien == nil then
		return
	end
	buildingKey = key
	task.spawn(function()
		local created = AlienModels.build(alien.look, { size = ALIEN_SIZE, silhouette = not view.revealed })
		if buildingKey ~= key then
			created.model:Destroy()
			return
		end
		buildingKey = ""
		local current = active
		if current == nil or keyOf(current) ~= key then
			created.model:Destroy()
			return
		end
		removeModel()
		local rig = getRig()
		built = created
		builtKey = key
		created.model.Name = "Sighting"
		rig.highlight.OutlineColor = Rarities.byId[view.rarity].color
		rig.highlight.FillTransparency = if view.revealed then 1 else 0.2
		rig.highlight.Adornee = created.model
	end)
end

local function poof(position: Vector3, count: number)
	local rig = getRig()
	rig.poofPart.Position = position + Vector3.new(0, 1.5, 0)
	rig.poof:Emit(if calm then math.ceil(count / 2) else count)
end

-- Column and ring --------------------------------------------------------------------

local function applyLight(rig: Rig)
	if math.abs(columnLight - appliedLight) < 0.03 and columnLight ~= 0 and columnLight ~= 1 then
		return
	end
	if columnLight == appliedLight then
		return
	end
	appliedLight = columnLight
	local function clear(value: number): number
		return 1 - (1 - value) * columnLight
	end
	rig.outer.Enabled = columnLight > 0
	rig.inner.Enabled = columnLight > 0
	rig.outer.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, clear(0.55)),
		NumberSequenceKeypoint.new(0.5, clear(0.75)),
		NumberSequenceKeypoint.new(1, 1),
	})
	rig.inner.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, clear(0.15)),
		NumberSequenceKeypoint.new(0.6, clear(0.45)),
		NumberSequenceKeypoint.new(1, 1),
	})
	for _, dash in rig.dashes do
		dash.Transparency = clear(0.1)
	end
end

local function hideRing(rig: Rig)
	ringShown = false
	for _, dash in rig.dashes do
		dash.Parent = nil
	end
end

-- Lays every dash on the ground below it.
local function placeRing(rig: Rig, view: View)
	local ignore: { Instance } = { Fx.folder() }
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	ringShown = true
	for index, dash in rig.dashes do
		local angle = index / DASHES * 2 * math.pi
		local flat = view.position + Vector3.new(math.cos(angle), 0, math.sin(angle)) * view.radius
		local hit = Workspace:Raycast(flat + Vector3.new(0, 7, 0), Vector3.new(0, -16, 0), params)
		local ground = if hit then hit.Position else flat
		dash.CFrame = CFrame.new(ground + Vector3.new(0, 0.12, 0))
			* CFrame.Angles(0, math.atan2(-math.cos(angle), -math.sin(angle)), 0)
		dash.Parent = Fx.folder()
	end
end

local function setHome(view: View)
	local rig = getRig()
	home = view
	columnLight = 0
	appliedLight = -1
	placeAt, placed = 0, 0
	hideRing(rig)
	removeModel()
	Spring.snap(size, 0)
	yaw = 0
	rig.bottom.Position = view.position - Vector3.new(0, 1, 0)
	rig.top.Position = view.position + Vector3.new(0, COLUMN_HEIGHT, 0)
	local rarity = Rarities.byId[view.rarity]
	local white = Color3.new(1, 1, 1)
	rig.outer.Color = ColorSequence.new(rarity.color)
	rig.inner.Color = ColorSequence.new(rarity.color:Lerp(white, 0.6))
	rig.poof.Color = ColorSequence.new(rarity.color, white)
	for _, dash in rig.dashes do
		dash.Color = rarity.color
	end
end

-- Alien ------------------------------------------------------------------------------

local function nearestPlayer(position: Vector3): (Vector3?, number)
	local nearest: Vector3? = nil
	local best = LOOK_RANGE
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root then
			local distance = (root.Position - position).Magnitude
			if distance < best then
				best = distance
				nearest = root.Position
			end
		end
	end
	return nearest, best
end

local function poseAlien(view: View, deltaTime: number)
	local alien = built
	local config = Aliens.byId[view.alien]
	if alien == nil or config == nil then
		return
	end
	local scale = math.clamp(size.value, 0.05, 1.3)
	if math.abs(scale - appliedScale) > 0.01 then
		appliedScale = scale
		alien.model:ScaleTo(alien.scale * scale)
	end

	local friend, distance = nearestPlayer(view.position)
	local excited = friend ~= nil and distance < EXCITED_RANGE
	local wanted = math.sin(clock * 0.5) * 1.2 -- looks around while it is alone
	if friend then
		wanted = math.atan2(view.position.X - friend.X, view.position.Z - friend.Z)
	end
	local difference = (wanted - yaw + math.pi) % (2 * math.pi) - math.pi
	yaw += difference * (1 - math.exp(-TURN_SPEED * deltaTime))

	if excited and clock >= greetAt then
		greetAt = clock + GREET_EVERY
		hopFrom = clock
		local root = rootOf(localPlayer)
		if root and (root.Position - view.position).Magnitude < LOOK_RANGE then
			AudioController.play("catch.curious", { volume = 0.5 })
		end
	end
	local pivot = CFrame.new(view.position) * CFrame.Angles(0, yaw, 0)
	if not calm then
		local since = clock - hopFrom
		if since < 0.9 then -- two happy hops
			pivot *= CFrame.new(0, math.abs(math.sin(since / 0.9 * 2 * math.pi)) * 1.3, 0)
		end
		pivot *= Motion.offset(config.look.motion, clock, if excited then 1.3 else 0.7)
	end
	alien.model:PivotTo(pivot * CFrame.new(0, alien.lift * scale, 0))
	if alien.model.Parent == nil then
		alien.model.Parent = Fx.folder()
		getRig().highlight.Enabled = true
		poof(view.position, 10)
	end
end

-- Frame --------------------------------------------------------------------------------

local function stop()
	if renderConnection then
		renderConnection:Disconnect()
		renderConnection = nil
	end
	removeModel()
	buildingKey = ""
	home = nil
	local rig = getRig()
	hideRing(rig)
	rig.outer.Enabled = false
	rig.inner.Enabled = false
end

local function onRender(deltaTime: number)
	clock += deltaTime
	local current = active
	if current and home and (home.site ~= current.site or home.endsAt ~= current.endsAt) then
		setHome(current) -- a new one began before the old one had faded
	elseif current and home then
		home = current
	end
	local view = home
	local camera = Workspace.CurrentCamera
	if camera == nil then
		return
	elseif view == nil then
		stop()
		return
	end
	local rig = getRig()
	local isOn = current ~= nil

	local goal = if not isOn then 0 elseif view.used then COLUMN_USED else 1
	local change = deltaTime / COLUMN_FADE
	columnLight += math.clamp(goal - columnLight, -change, change)
	applyLight(rig)
	local left = Sighting.timeLeft(view.endsAt, Workspace:GetServerTimeNow())
	local pulse = if isOn and left < HURRY and not calm then 1 + math.sin(clock * 6) * 0.4 else 1
	rig.outer.Brightness = pulse
	rig.inner.Brightness = pulse * 1.5

	local near = (view.position - camera.CFrame.Position).Magnitude < WorldEvents.look.nearDistance
	if near and isOn then
		if placed < PLACE_TIMES and clock >= placeAt then
			placed += 1
			placeAt = clock + PLACE_EVERY
			placeRing(rig, view)
		end
	elseif not near and ringShown then
		hideRing(rig)
		placeAt, placed = 0, 0
	end

	local wanted = isOn and near and not view.used and not catching
	if wanted then
		ensureModel(view)
	end
	local before = size.target
	size.target = if wanted and built then 1 else 0
	if before == 1 and size.target == 0 and built and near and not catching then
		poof(view.position, 12)
	end
	Spring.step(size, deltaTime, calm)
	if size.target == 1 or size.value > 0.05 then
		poseAlien(view, deltaTime)
	elseif built and built.model.Parent ~= nil then
		built.model.Parent = nil
		rig.highlight.Enabled = false
	end

	if not isOn and columnLight == 0 and size.value <= 0.05 then
		stop()
	end
end

local function wake()
	calm = Motion.isReduced()
	if renderConnection == nil then
		renderConnection = RunService.PreRender:Connect(onRender)
	end
end

-- Messages -------------------------------------------------------------------------------

local function refreshOdds()
	local refresh = (State :: any).refreshOdds
	if type(refresh) == "function" then
		refresh()
	end
end

-- Compares what the server said with where the player is and what time it is.
local function refresh()
	local view: View? = latest[State.getSite()]
	if view and Sighting.timeLeft(view.endsAt, Workspace:GetServerTimeNow()) <= 0 then
		view = nil
	end
	if view == active then
		return
	end
	active = view
	if view == nil then
		catching = false
	else
		if home == nil then
			setHome(view)
		end
		wake()
	end
	refreshOdds()
	changed:Fire(view)
end

local function isView(message: any): boolean
	return type(message.spot) == "string"
		and type(message.alien) == "string"
		and Aliens.byId[message.alien] ~= nil
		and Rarities.byId[message.rarity] ~= nil
		and typeof(message.position) == "Vector3"
		and type(message.radius) == "number"
		and type(message.endsAt) == "number"
end

local function onMessage(message: any)
	if type(message) ~= "table" or type(message.site) ~= "string" then
		return
	end
	local site: string = message.site
	if message.ended or not isView(message) then
		latest[site] = nil
		refresh()
		return
	end
	latest[site] = {
		site = site,
		spot = message.spot,
		district = if type(message.district) == "string" then message.district else "",
		alien = message.alien,
		rarity = message.rarity,
		position = message.position,
		radius = message.radius,
		endsAt = message.endsAt,
		revealed = message.revealed == true,
		used = message.used == true,
	}
	refresh()
	-- Not during the tutorial: the first minutes belong to Pip.
	if message.fresh and site == State.getSite() and State.getTutorialStep() >= TUTORIAL_DONE then
		AudioController.play(AudioController.rarityCue(message.rarity))
		AudioController.haptic("tick")
		if not bannerAttached then
			State.showToast("info", "sighting.start", { rarity = Rarities.byId[message.rarity].name })
		end
	end
end

-- For the UI -------------------------------------------------------------------------------

-- The sighting on the current site, or nil.
function SightingController.getActive(): View?
	return active
end

function SightingController.getSecondsLeft(): number
	return if active then Sighting.timeLeft(active.endsAt, Workspace:GetServerTimeNow()) else 0
end

-- Studs on the ground from the player to the alien. nil without a sighting or a character.
function SightingController.getDistance(): number?
	local root = rootOf(localPlayer)
	if active == nil or root == nil then
		return nil
	end
	local offset = root.Position - active.position
	return math.sqrt(offset.X * offset.X + offset.Z * offset.Z)
end

-- Where a compass arrow should point. nil once the player had the catch.
function SightingController.getTarget(): { kind: string, position: Vector3, color: Color3 }?
	if active == nil or active.used then
		return nil
	end
	return { kind = "sighting", position = active.position, color = Rarities.byId[active.rarity].color }
end

-- The UI layer calls this once when it shows its own banner; then the plain toast stays away.
function SightingController.attachBanner()
	bannerAttached = true
end

function SightingController.start()
	if started then
		return
	end
	started = true
	Net.on("Sighting.State", onMessage)

	-- Display and server draw use the same table: Luck.odds, then Sighting.boost.
	local addRule = (State :: any).addRule
	if type(addRule) == "function" then
		addRule({
			odds = function(spotId: string, odds: Types.OddsTable): Types.OddsTable?
				local view = active
				if view and view.spot == spotId and not view.used then
					return Sighting.boost(odds, view.alien)
				end
				return nil
			end,
		})
	else
		warn("[StarPals] State.addRule is missing, sightings show plain chances")
	end

	-- During the catch AlienPresenter owns the place, two aliens would stand inside each other.
	CatchController.phaseChanged:Connect(function(phase: CatchController.Phase, info: CatchController.PhaseInfo)
		if active and info.spotId == active.spot then
			catching = phase == "Greeting" or phase == "Beaming" or phase == "Result" or phase == "Fled"
		else
			catching = false
		end
	end)
	State.changed:Connect(function(key: string)
		if key == "site" or key == "profile" then
			refresh()
		end
	end)
	-- A lost "ended" message must not leave a light behind.
	task.spawn(function()
		while true do
			task.wait(1)
			if active then
				refresh()
			end
		end
	end)
end

return SightingController
