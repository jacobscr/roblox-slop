--!strict
-- The one sign of all catch grounds: seeds with little parachutes rise slowly out of the cover, by night they glow. One sees
-- from far away where something lives, like the water in Fisch. Over water a thin mist lies under them.
-- Traces are something else: short bursts at one place (TraceController). Where the places are says Logic/Motes.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Grounds = require(Shared.Config.Grounds)
local PaintIds = require(Shared.Config.PaintIds)
local Motes = require(Shared.Logic.Motes)
local Types = require(Shared.Types)

local Cost = require(script.Parent.Parent.Util.Cost)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local State = require(script.Parent.Parent.State)
local GroundController = require(script.Parent.GroundController)
local GroundCoverController = require(script.Parent.GroundCoverController)

local STEP = 0.5
local LIMITS = { 12, 22, 34 } -- emitters at the same time, by graphics level
local VIEW = 190 -- studs
local AREA = Vector3.new(13, 1.6, 13)
local LIFE_MIN, LIFE_MAX = 6.5, 9
local RISE_MIN, RISE_MAX = 0.9, 1.7 -- studs per second
local RATE, RATE_FAR = 0.8, 0.55 -- seeds per second and place
local SIZE, GROW = 0.5, 1 / 65 -- studs at the camera, and how much bigger per stud of distance, so that one still sees them
local RETRY = 3 -- seconds until the ground of a place is asked for again
local DAY = Color3.fromRGB(255, 240, 200)
local NIGHT = Color3.fromRGB(255, 214, 130)
local MIST = "rbxasset://textures/particles/smoke_main.dds"
local RAY_ROOM = 2.5 -- below the roof of a cave

type Shown = { part: Part, seeds: ParticleEmitter, mist: ParticleEmitter, size: number, dark: boolean?, place: number }

local MoteController = {}

local started = false
local siteId = ""
local grounds: { Types.Ground } = {}
local places: { Motes.Place } = {}
local heights: { [number]: number } = {}
local retryAt: { [number]: number } = {}
local shown: { [number]: Shown } = {} -- by place
local free: { Shown } = {}

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { Workspace.Terrain }
params.IgnoreWater = false

local function fade(strength: number): NumberSequence
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.15, 1 - strength),
		NumberSequenceKeypoint.new(0.7, 1 - strength),
		NumberSequenceKeypoint.new(1, 1),
	})
end

local function build(): Shown
	local part = Fx.carrier("Mote") :: Part
	part.Size = AREA
	local function emitter(name: string, texture: string): ParticleEmitter
		local new = Fx.emitter(name, part, { texture = texture, size = SIZE, lifetime = LIFE_MAX, speed = RISE_MAX, gravity = 0, glow = 0, fade = 0 })
		new.Shape = Enum.ParticleEmitterShape.Box
		new.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
		new.EmissionDirection = Enum.NormalId.Top
		new.Drag = 0
		return new
	end
	local seeds = emitter("Seeds", PaintIds.textures.SP_Mote)
	seeds.Lifetime = NumberRange.new(LIFE_MIN, LIFE_MAX)
	seeds.Speed = NumberRange.new(RISE_MIN, RISE_MAX)
	seeds.SpreadAngle = Vector2.new(14, 14)
	seeds.Rotation = NumberRange.new(-16, 16) -- a parachute hangs upright
	seeds.RotSpeed = NumberRange.new(-5, 5)
	seeds.Acceleration = Vector3.new(0.07, 0.02, -0.05) -- the wind of the site
	local mist = emitter("Mist", MIST)
	mist.Lifetime = NumberRange.new(7, 10)
	mist.Speed = NumberRange.new(0.05, 0.2)
	mist.Size = NumberSequence.new(5, 10)
	mist.Transparency = fade(0.1)
	mist.Color = ColorSequence.new(Color3.fromRGB(214, 232, 234))
	mist.LightInfluence = 1
	return { part = part, seeds = seeds, mist = mist, size = 0, dark = nil, place = 0 }
end

local function hide(place: number)
	local item = shown[place]
	shown[place] = nil
	item.seeds.Rate, item.mist.Rate = 0, 0 -- what is in the air fades by itself
	table.insert(free, item)
end

-- Height of the cover's ground or of the water there; nil while the terrain has not arrived.
local function heightOf(index: number): number?
	local known = heights[index]
	if known then
		return known
	end
	local now = os.clock()
	if now < (retryAt[index] or 0) then
		return nil
	end
	local place = places[index]
	local ground = grounds[place.ground]
	local top = ground.maxY + RAY_ROOM
	local hit = Workspace:Raycast(Vector3.new(place.x, top, place.z), Vector3.new(0, ground.minY - top - 8, 0), params)
	if hit == nil then
		retryAt[index] = now + RETRY
		return nil
	end
	heights[index] = hit.Position.Y
	return hit.Position.Y
end

local function show(index: number, height: number, distance: number, dark: boolean, calm: boolean)
	local place = places[index]
	local habitat = Grounds.habitats.byId[grounds[place.ground].habitat]
	local item = shown[index]
	if item == nil then
		-- The oldest free one: its last seeds are gone by now.
		item = table.remove(free, 1) or build()
		shown[index] = item
		item.place = index
		item.part.CFrame = CFrame.new(place.x, height + 1, place.z)
		item.mist.Rate = if habitat and habitat.cover == "water" then 0.25 else 0
	end
	local size = SIZE * (1 + distance * GROW)
	if math.abs(size - item.size) > 0.12 then
		item.size = size
		item.seeds.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size * 0.4), NumberSequenceKeypoint.new(0.25, size), NumberSequenceKeypoint.new(1, size * 0.8) })
	end
	if item.dark ~= dark then
		item.dark = dark
		item.seeds.Color = ColorSequence.new(if dark then NIGHT else DAY)
		item.seeds.LightEmission = if dark then 1 else 0.45
		item.seeds.LightInfluence = if dark then 0 else 0.25
		item.seeds.Transparency = fade(if dark then 0.95 else 0.85)
	end
	item.seeds.Rate = (if distance > 70 then RATE_FAR else RATE) * (if calm then 0.5 else 1)
end

local function step()
	if State.getSite() ~= siteId or #grounds ~= #GroundController.getGrounds() then
		for place in table.clone(shown) do
			hide(place)
		end
		siteId = State.getSite()
		grounds = GroundController.getGrounds()
		places = Motes.places(grounds)
		table.clear(heights)
		table.clear(retryAt)
	end
	local camera = Workspace.CurrentCamera
	if #places == 0 or camera == nil then
		return
	end
	local eye = camera.CFrame.Position
	local dark, calm = State.isNight(), Motion.isReduced()
	local wanted: { [number]: boolean } = {}
	for _, index in Motes.choose(places, eye.X, eye.Z, VIEW, LIMITS[GroundCoverController.detail()]) do
		local height = heightOf(index)
		if height then
			wanted[index] = true
			local place = places[index]
			show(index, height, (Vector3.new(place.x, height, place.z) - eye).Magnitude, dark, calm)
		end
	end
	for place in table.clone(shown) do
		if not wanted[place] then
			hide(place)
		end
	end
end

function MoteController.start()
	if started then
		return
	end
	started = true
	local measured = Cost.wrap("Mote", step :: any)
	task.spawn(function()
		while true do
			local good, problem = pcall(measured, STEP)
			if not good then
				warn("[StarPals] MoteController step failed: " .. tostring(problem))
				break
			end
			task.wait(STEP)
		end
	end)
end

return MoteController
