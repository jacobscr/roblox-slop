--!strict
-- What the Starsea looks like while something happens there: shoals, comet, Luma, race rings, photo frames, wormholes
-- and sales buoys. Local only, all places come from the shared clock (Config/SpaceZones), nothing here has a value.
-- Planets, station, asteroids and clouds stand still and belong to the builder of the world.
--
-- Models come from the folder ReplicatedStorage.StarPalsSpaceScene, built once in Studio from world/space (how: see
-- docs/integration/weltraum-reihenfolge.md): Shoal, Comet, Whale, Ring, RingStart, PhotoFrame, Wormhole, Buoy.
-- "Shoal_<zone id>" and "Buoy_<zone id>" win over the plain name. A missing model is replaced by simple parts.
-- With the attribute Radius on a template it is scaled to the radius the game needs (shoals, rings, wormholes).
-- Front of a model is -Z, its pivot the middle. Every model is anchored and without collision.

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local PaintIds = require(Shared.Config.PaintIds)
local SpaceZones = require(Shared.Config.SpaceZones)
local SpaceRules = require(Shared.Logic.SpaceRules)

local State = require(script.Parent.Parent.State)
local Cost = require(script.Parent.Parent.Util.Cost)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local FlightController = require(script.Parent.FlightController)
local SpaceController = require(script.Parent.SpaceController)

type Limb = { part: BasePart, rest: CFrame, move: (time: number) -> CFrame } -- rest and move relative to the pivot of the model
type Thing = {
	key: string,
	kind: string,
	model: Model,
	parts: { BasePart },
	limbs: { Limb }, -- pieces that move by themselves
	frame: ((time: number) -> CFrame?)?, -- moves; relative to the centre of the Starsea
	spin: number, -- radians per second around the front axis or, for a shoal, around the vertical one
	at: Vector3,
	faded: boolean,
}
type Wanted = {
	kind: string,
	variant: string?,
	color: Color3,
	at: Vector3,
	place: CFrame?,
	frame: ((time: number) -> CFrame?)?,
	spin: number?,
	faded: boolean?,
	size: number?,
}

local TEMPLATES = "StarPalsSpaceScene"
local SCAN = 0.5
local VIEW = { shoal = 1800, comet = 3500, whale = 2600, ring = 1200, photo = 700, hole = 1100, buoy = 1100 }
local FAR = 900 -- behind this a thing moves only every third frame
local FADE = 0.65 -- rings that are not the next one
local RINGS_AHEAD = 3
local GOLD = Color3.fromRGB(255, 214, 90)
local HOLE, PHOTO, WHALE = Color3.fromRGB(150, 120, 220), Color3.fromRGB(226, 230, 240), Color3.fromRGB(74, 104, 150)
-- docs/stil/welten.md, section 6: ice-blue tail with warm sparks, warm light means that somebody is there.
local ICE, SPARK = Color3.fromRGB(191, 228, 242), Color3.fromRGB(255, 194, 122)
local ROCK, HULL = Color3.fromRGB(75, 70, 66), Color3.fromRGB(74, 80, 88)

-- The whale swims: a slow wave from the body into the fluke, the long fins follow. Joints are the anchors of
-- world/anchors/space_bodies.json. Names are the pieces of the model.
local STROKE = 2 * math.pi / 7 -- one stroke in seven seconds, she weighs as much as a town
local TAIL, FLUKE = CFrame.new(0, 4, 52), CFrame.new(0, 6.5, 97)
local function tail(time: number): CFrame
	return TAIL * CFrame.Angles(math.rad(8) * math.sin(time * STROKE), math.rad(3) * math.sin(time * STROKE * 0.31), 0) * TAIL:Inverse()
end
local function fluke(time: number): CFrame
	return tail(time) * FLUKE * CFrame.Angles(math.rad(9) * math.sin(time * STROKE - 1.1), 0, 0) * FLUKE:Inverse()
end
local function fin(side: number): (time: number) -> CFrame
	local joint = CFrame.new(31 * side, -13, -40)
	return function(time: number): CFrame
		return joint * CFrame.Angles(0, 0, side * math.rad(11) * math.sin(time * STROKE * 0.5 + 0.6)) * joint:Inverse()
	end
end
local LIMBS: { [string]: { [string]: (time: number) -> CFrame } } = {
	Whale = { tail_1 = tail, tail_1_glow = tail, tail_2 = fluke, tail_2_glow = fluke, fin_l = fin(-1), fin_r = fin(1) },
	Wormhole = { -- the outer stones fall behind
		rock_outer = function(time: number): CFrame
			return CFrame.Angles(0, 0, -time * 0.22 % (2 * math.pi))
		end,
	},
}

local SpaceSceneController = {}

local started = false
local things: { [string]: Thing } = {}
local spare: { [string]: { Model } } = {}
local frameEvent: RBXScriptConnection? = nil
local folder: Folder? = nil

-- Simple parts ------------------------------------------------------------------------------

local function newModel(name: string): Model
	local model = Instance.new("Model")
	model.Name = name
	model.WorldPivot = CFrame.identity
	return model
end

local function neon(name: string, diameter: number, color: Color3, transparency: number): Part
	local ball = Fx.ball(name, diameter, color, Enum.Material.Neon)
	ball.Transparency = transparency
	return ball
end

-- A ring around the front axis, made of straight pieces.
local function hoop(model: Model, radius: number, thickness: number, color: Color3, pieces: number, material: Enum.Material)
	local length = 2 * math.tan(math.pi / pieces) * (radius + thickness / 2)
	for index = 1, pieces do
		local part = Fx.ball("Piece", 1, color, material)
		part.Shape = Enum.PartType.Block
		part.Size = Vector3.new(length, thickness, thickness)
		part.CFrame = CFrame.Angles(0, 0, index / pieces * 2 * math.pi) * CFrame.new(0, radius, 0)
		part.Parent = model
	end
end

local FALLBACK: { [string]: (want: Wanted) -> Model } = {
	Shoal = function(want: Wanted): Model
		local model = newModel("Shoal")
		local size = want.size or SpaceZones.shoals.radius
		for index = 1, 26 do
			local turn = index * 2.39996
			local reach = size * (0.35 + 0.6 * ((index * 0.618) % 1))
			local light = neon("Light", 2.5 + index % 3, want.color:Lerp(Color3.new(1, 1, 1), 0.25 * (index % 3)), 0.15)
			light.Position = Vector3.new(math.cos(turn) * reach, math.sin(index * 1.9) * size * 0.3, math.sin(turn) * reach)
			light.Parent = model
		end
		return model
	end,
	Comet = function(): Model
		local model = newModel("Comet")
		local core = Fx.ball("Core", 46, ROCK, Enum.Material.Slate)
		core.Parent = model
		for index = 1, 12 do
			local puff = neon("Tail", 44 - index * 2.6, ICE, 0.45 + index * 0.04)
			puff.Position = Vector3.new(0, 0, 18 + index * SpaceZones.comet.tailLength / 13)
			puff.Parent = model
			local turn = index * 2.39996
			local spark = neon("Spark", 2.4, SPARK, 0.1)
			spark.Position = puff.Position + Vector3.new(math.cos(turn), math.sin(turn), 0) * (26 - index)
			spark.Parent = model
		end
		return model
	end,
	Whale = function(): Model
		local model = newModel("Whale")
		local length = SpaceZones.whale.size
		local function egg(name: string, size: Vector3, frame: CFrame, color: Color3)
			local part = Fx.egg(name, size, color, Enum.Material.SmoothPlastic)
			part.CFrame = frame
			part.Parent = model
		end
		local belly = WHALE:Lerp(Color3.new(1, 1, 1), 0.55)
		egg("Body", Vector3.new(0.34, 0.3, 0.78) * length, CFrame.new(0, 0, -0.08 * length), WHALE)
		egg("Belly", Vector3.new(0.3, 0.24, 0.66) * length, CFrame.new(0, -0.045 * length, -0.1 * length), belly)
		egg("Tail", Vector3.new(0.12, 0.11, 0.36) * length, CFrame.new(0, 0.02 * length, 0.34 * length), WHALE)
		for _, side in { -1, 1 } do
			egg("Fluke", Vector3.new(0.24, 0.03, 0.12) * length, CFrame.new(side * 0.1 * length, 0.03 * length, 0.5 * length) * CFrame.Angles(0, side * -0.5, 0), WHALE)
			egg("Fin", Vector3.new(0.3, 0.03, 0.12) * length, CFrame.new(side * 0.25 * length, -0.06 * length, -0.2 * length) * CFrame.Angles(0, side * -0.4, side * -0.35), WHALE)
			egg("Eye", Vector3.new(0.02, 0.03, 0.03) * length, CFrame.new(side * 0.145 * length, 0.01 * length, -0.32 * length), Color3.fromRGB(18, 20, 30))
		end
		return model
	end,
	Ring = function(want: Wanted): Model
		local model = newModel("Ring")
		hoop(model, (want.size or 26) + 2, 3, want.color, 20, Enum.Material.Neon)
		return model
	end,
	PhotoFrame = function(want: Wanted): Model
		local model = newModel("PhotoFrame")
		for _, bar in
			{
				{ Vector3.new(52, 2, 2), Vector3.new(0, 16, 0) },
				{ Vector3.new(52, 2, 2), Vector3.new(0, -16, 0) },
				{ Vector3.new(2, 34, 2), Vector3.new(25, 0, 0) },
				{ Vector3.new(2, 34, 2), Vector3.new(-25, 0, 0) },
			}
		do
			local part = Fx.ball("Bar", 1, want.color, Enum.Material.SmoothPlastic)
			part.Shape = Enum.PartType.Block
			part.Size = bar[1]
			part.Position = bar[2]
			part.Parent = model
		end
		return model
	end,
	Wormhole = function(want: Wanted): Model
		local model = newModel("Wormhole")
		local radius = want.size or 45
		local eye = Fx.egg("Eye", Vector3.new(radius * 1.7, radius * 1.7, 3), Color3.fromRGB(14, 10, 30), Enum.Material.SmoothPlastic)
		eye.Parent = model
		hoop(model, radius, 3, want.color, 24, Enum.Material.Neon)
		-- Two arms, so that the turning can be seen.
		for index = 1, 14 do
			local turn = index * 0.42 + (if index % 2 == 0 then math.pi else 0)
			local light = neon("Arm", 5, want.color:Lerp(Color3.new(1, 1, 1), 0.3), 0.2)
			light.Position = Vector3.new(math.cos(turn), math.sin(turn), 0) * radius * (0.3 + index * 0.045)
			light.Parent = model
		end
		return model
	end,
	Buoy = function(want: Wanted): Model
		local model = newModel("Buoy")
		local mast = Fx.ball("Mast", 1, HULL, Enum.Material.Metal)
		mast.Shape = Enum.PartType.Block
		mast.Size = Vector3.new(2, 34, 2)
		mast.Position = Vector3.new(0, -14, 0)
		mast.Parent = model
		hoop(model, 9, 1.6, want.color, 14, Enum.Material.Neon)
		local lamp = neon("Lamp", 4, SPARK, 0)
		lamp.Parent = model
		return model
	end,
}

-- Models -----------------------------------------------------------------------------------------

local function home(): Folder
	local existing = folder
	if existing then
		return existing
	end
	local created = Instance.new("Folder")
	created.Name = "SpaceScene"
	created.Parent = Fx.folder()
	folder = created
	return created
end

local function poolKey(want: Wanted): string
	return `{want.kind}:{want.variant or ""}:{want.size or 0}`
end

local function build(want: Wanted): Model
	local templates = ReplicatedStorage:FindFirstChild(TEMPLATES)
	local template: Instance? = nil
	local plain = if want.kind == "RingStart" then "Ring" else want.kind
	if templates then
		template = if want.variant then templates:FindFirstChild(`{want.kind}_{want.variant}`) else nil
		template = template or templates:FindFirstChild(want.kind) or templates:FindFirstChild(plain)
	end
	if template and template:IsA("Model") then
		local clone = template:Clone()
		local radius = template:GetAttribute("Radius")
		if want.size and type(radius) == "number" and radius > 0 then
			clone:ScaleTo(clone:GetScale() * want.size / radius)
		end
		return clone
	end
	return FALLBACK[plain](want)
end

local function setFaded(thing: Thing, faded: boolean)
	if thing.faded ~= faded then
		thing.faded = faded
		for _, part in thing.parts do
			part.LocalTransparencyModifier = if faded then FADE else 0
		end
	end
end

local rests: { [BasePart]: CFrame } = setmetatable({}, { __mode = "k" }) :: any -- models come back from the pool with bent limbs

local function limbsOf(kind: string, model: Model, parts: { BasePart }): { Limb }
	local moves = LIMBS[kind]
	local limbs: { Limb } = {}
	if moves == nil then
		return limbs
	end
	local pivot = model:GetPivot()
	for _, part in parts do
		local move = moves[part.Name]
		if move then
			local rest = rests[part] or pivot:ToObjectSpace(part.CFrame)
			rests[part] = rest
			table.insert(limbs, { part = part, rest = rest, move = move })
		end
	end
	return limbs
end

local function add(key: string, want: Wanted)
	local pool = poolKey(want)
	local waiting = spare[pool]
	local model = if waiting then table.remove(waiting) else nil
	model = model or build(want)
	local parts: { BasePart } = {}
	for _, item in (model :: Model):GetDescendants() do
		if item:IsA("BasePart") then
			table.insert(parts, item)
		end
	end
	local thing: Thing = {
		key = key,
		kind = pool,
		model = model :: Model,
		parts = parts,
		limbs = limbsOf(want.kind, model :: Model, parts),
		frame = want.frame,
		spin = want.spin or 0,
		at = want.at,
		faded = false,
	}
	if want.place then
		thing.model:PivotTo(want.place + SpaceZones.center)
	end
	setFaded(thing, want.faded == true)
	things[key] = thing
	thing.model.Parent = home()
end

local function remove(key: string)
	local thing = things[key]
	if thing then
		things[key] = nil
		setFaded(thing, false)
		thing.model.Parent = nil
		local waiting = spare[thing.kind] or {}
		spare[thing.kind] = waiting
		table.insert(waiting, thing.model)
	end
end

local function clear()
	for key in table.clone(things) do
		remove(key)
	end
	-- Back on a planet nothing of this is needed for a while.
	for _, waiting in spare do
		for _, model in waiting do
			model:Destroy()
		end
	end
	table.clear(spare)
end

-- What belongs into the picture ------------------------------------------------------------------

local function facing(at: Vector3, target: Vector3): CFrame
	local way = Vector3.new(target.X - at.X, 0, target.Z - at.Z)
	return if way.Magnitude < 1 then CFrame.new(at) else CFrame.lookAlong(at, way.Unit)
end

local function wantRings(list: { [string]: Wanted }, position: Vector3)
	local race = SpaceController.getRace()
	for _, course in SpaceRules.courses.list do
		local rings = course.rings
		local first: number, amount: number = 1, 1
		if race and race.id == course.race.id then
			first = race.next
			amount = math.min(RINGS_AHEAD, race.rings - race.passed + 1)
		elseif race or course.race.minRocket > State.getStats().rocketTier or (rings[1] - position).Magnitude > VIEW.ring then
			continue
		end
		for step = 0, amount - 1 do
			local index = (first - 1 + step) % #rings + 1
			list[`ring:{course.race.id}:{index}`] = {
				kind = if index == 1 then "RingStart" else "Ring",
				color = GOLD,
				at = rings[index],
				place = CFrame.lookAt(rings[index], rings[index % #rings + 1]),
				size = course.race.ringRadius,
				faded = step > 0,
			}
		end
	end
end

local function collect(position: Vector3, time: number): { [string]: Wanted }
	local list: { [string]: Wanted } = {}
	local tier = State.getStats().rocketTier
	local function near(place: Vector3, reach: number): boolean
		return (place - position).Magnitude <= reach
	end
	for _, shoal in SpaceZones.shoalsAt(time) do
		if near(shoal.position, VIEW.shoal) then
			local lane = shoal.lane
			list[`shoal:{shoal.key}:{shoal.radius}`] = {
				kind = "Shoal",
				variant = shoal.zone,
				color = SpaceZones.byId[shoal.zone].color,
				at = shoal.position,
				size = shoal.radius,
				spin = 0.12,
				frame = function(now: number): CFrame?
					local current = SpaceZones.shoalOf(lane, now)
					return if current then CFrame.new(current.position) else nil
				end,
			}
		end
	end
	local comet = SpaceZones.cometAt(time)
	if comet and near(comet, VIEW.comet) then
		list.comet = {
			kind = "Comet",
			color = ICE,
			at = comet,
			frame = function(now: number): CFrame?
				local at: Vector3?, ahead: Vector3? = SpaceZones.cometAt(now)
				return if at and ahead then CFrame.lookAlong(at, ahead) else nil
			end,
		}
	end
	local whale = SpaceZones.whaleAt(time)
	if near(whale, VIEW.whale) then
		list.whale = {
			kind = "Whale",
			color = WHALE,
			at = whale,
			frame = function(now: number): CFrame?
				-- Her path has corners. Looking at where she will be turns her slowly around them.
				local at = SpaceZones.whaleAt(now)
				local later = SpaceZones.whaleAt(now + 12)
				return CFrame.lookAt(at, later)
			end,
		}
	end
	wantRings(list, position)
	local profile = State.getProfile()
	for _, photo in SpaceZones.photos.list do
		if profile and not profile.space.photos[photo.id] and photo.minRocket <= tier and near(photo.position, VIEW.photo) then
			local zone = SpaceZones.zoneAt(photo.position)
			local place = facing(photo.position, if zone and zone.id ~= SpaceZones.open.id then zone.center else SpaceZones.planets.pompom)
			if place.LookVector:Dot(SpaceZones.planets.pompom - photo.position) > 0 then
				place *= CFrame.Angles(0, math.pi, 0) -- lens and pad are on its back, ships come from Pompom
			end
			list["photo:" .. photo.id] = {
				kind = "PhotoFrame",
				color = PHOTO,
				at = photo.position,
				place = place,
			}
		end
	end
	for _, hole in SpaceZones.wormholes do
		for side, place in { a = hole.a, b = hole.b } :: { [string]: Vector3 } do
			if near(place, VIEW.hole) then
				list[`hole:{hole.id}:{side}`] = {
					kind = "Wormhole",
					color = HOLE,
					at = place,
					place = facing(place, if side == "a" then hole.b else hole.a),
					size = hole.radius,
					spin = 0.35,
				}
			end
		end
	end
	for _, buoy in SpaceRules.buoys do
		-- A buoy would give the Lost Moon away.
		local zone = SpaceZones.byId[buoy.zone]
		local secret = zone.hidden and not (profile and profile.stamps[zone.id])
		if not secret and near(buoy.position, VIEW.buoy) then
			list["buoy:" .. buoy.zone] = {
				kind = "Buoy",
				variant = buoy.zone,
				color = zone.color,
				at = buoy.position,
				place = facing(buoy.position, SpaceZones.station.position),
			}
		end
	end
	return list
end

-- Loops -----------------------------------------------------------------------------------------------

local places: { [string]: CFrame } = {} -- standing things that only turn

-- The bright rim of air around Pompom: a picture that always faces the camera, just behind the edge of the ball as it is
-- seen from here. Its bright side looks to the star (same direction as in the painted sky and on the painted planet).
local STAR = Vector3.new(-0.678, 0.678, 0.284)
local RIM_NEAR = 484 -- closer than this the edge of the ball is no longer a circle on the screen
local rim: Part? = nil
local function drawRim()
	local middle, radius = SpaceZones.planets.pompom + SpaceZones.center, SpaceZones.globeRadius
	local eye = (workspace.CurrentCamera :: Camera).CFrame.Position
	local away = (eye - middle).Magnitude
	if away < RIM_NEAR then
		if rim then
			rim.Parent = nil
		end
		return
	end
	local part = rim
	if part == nil then
		part = Instance.new("Part")
		part.Name, part.Transparency, part.Anchored = "PlanetRim", 1, true
		part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = false, false, false, false
		local gui = Instance.new("SurfaceGui")
		gui.Face, gui.LightInfluence, gui.MaxDistance = Enum.NormalId.Front, 0, 0
		gui.SizingMode, gui.CanvasSize = Enum.SurfaceGuiSizingMode.FixedSize, Vector2.new(512, 512)
		local picture = Instance.new("ImageLabel")
		picture.BackgroundTransparency, picture.Size, picture.Image = 1, UDim2.fromScale(1, 1), PaintIds.planet.planet_halo
		picture.Parent = gui
		gui.Parent = part
		rim = part
	end
	local wide = 2 * (away - radius) * math.tan(math.asin(radius / away)) / 0.84 -- the ball fills 84 % of the picture
	part.Size = Vector3.new(wide, wide, 0.1)
	part.CFrame = CFrame.lookAt(middle + (eye - middle).Unit * (radius + 1), eye, STAR)
	part.Parent = workspace
end

local count = 0
local function animate(_deltaTime: number)
	count += 1
	drawRim()
	local hull = FlightController.getHull()
	if hull == nil then
		return
	end
	local from = SpaceZones.toRelative(hull.Position)
	local time = SpaceController.now()
	local calm = Motion.isReduced()
	for _, thing in things do
		local spin = if calm then 0 else thing.spin
		if thing.frame == nil and spin == 0 then
			continue
		elseif (thing.at - from).Magnitude > FAR and count % 3 ~= 0 then
			continue
		end
		if thing.frame then
			local place = thing.frame(time)
			if place then
				thing.at = place.Position
				thing.model:PivotTo((place + SpaceZones.center) * CFrame.Angles(0, time * spin % (2 * math.pi), 0))
			end
		else
			local place = places[thing.key]
			if place then
				thing.model:PivotTo((place + SpaceZones.center) * CFrame.Angles(0, 0, time * spin % (2 * math.pi)))
			end
		end
		if #thing.limbs > 0 and not calm then
			local pivot = thing.model:GetPivot()
			for _, limb in thing.limbs do
				limb.part.CFrame = pivot * limb.move(time) * limb.rest
			end
		end
	end
end

local function scan()
	local hull = if State.isInSpace() then FlightController.getHull() else nil
	if hull == nil then
		if frameEvent then
			frameEvent:Disconnect()
			frameEvent = nil
			if rim then
				rim:Destroy()
				rim = nil
			end
			table.clear(places)
			clear()
		end
		return
	end
	local list = collect(SpaceZones.toRelative(hull.Position), SpaceController.now())
	for key in table.clone(things) do
		if list[key] == nil then
			remove(key)
			places[key] = nil
		end
	end
	for key, want in list do
		local thing = things[key]
		if thing == nil then
			if want.place then
				places[key] = want.place
			end
			add(key, want)
		else
			setFaded(thing, want.faded == true)
		end
	end
	if frameEvent == nil then
		frameEvent = RunService.PreRender:Connect(Cost.wrap("SpaceScene", animate))
	end
end

-- Clouds and ring are see-through pictures. Without the picture (slow line, Roblox still checking it) they would be solid
-- white shells around the planet, so each one stays hidden until its picture has arrived. The ground shows its mean colour.
local PAINT_TRIES = 20
local function revealWhenPainted(part: Instance)
	local skin = part:FindFirstChildOfClass("SurfaceAppearance")
	if not part:IsA("MeshPart") or part:GetAttribute("Paint") == nil then
		return
	end
	local ground = part.TextureID
	-- a game script may not read SurfaceAppearance.ColorMap, but it may preload the whole appearance
	local picture: any = if skin then skin else ground
	if skin == nil and ground == "" then
		return
	end
	local shown = part.Transparency
	if shown == 1 then
		return -- already waiting
	end
	if skin then
		part.Transparency = 1
	else
		part.TextureID = ""
	end
	task.spawn(function()
		for try = 1, PAINT_TRIES do
			local good, bad = false, false
			pcall(ContentProvider.PreloadAsync, ContentProvider, { picture } :: { any }, function(_, status: Enum.AssetFetchStatus)
				good = good or status == Enum.AssetFetchStatus.Success
				bad = bad or status ~= Enum.AssetFetchStatus.Success
			end)
			if good and not bad then
				if skin then
					part.Transparency = shown
				else
					part.TextureID = ground
				end
				return
			end
			task.wait(math.min(60, try * 5))
		end
	end)
end

function SpaceSceneController.start()
	if started then
		return
	end
	started = true
	task.spawn(function()
		local world = workspace:WaitForChild("World", 30)
		if world then
			for _, part in world:GetDescendants() do
				revealWhenPainted(part)
			end
			world.DescendantAdded:Connect(function(added)
				if added:IsA("SurfaceAppearance") and added.Parent then
					revealWhenPainted(added.Parent)
				elseif added:IsA("MeshPart") and added.TextureID ~= "" then
					revealWhenPainted(added)
				end
			end)
		end
	end)
	SpaceController.raceChanged:Connect(scan) -- the next ring must not wait for the loop
	task.spawn(function()
		while true do
			local good, problem = pcall(scan)
			if not good then
				warn("[StarPals] SpaceSceneController scan failed: " .. tostring(problem))
			end
			task.wait(SCAN)
		end
	end)
end

return SpaceSceneController
