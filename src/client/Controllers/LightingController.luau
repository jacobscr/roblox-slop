--!strict
-- The ONLY script that writes Lighting. Shows the preset of the current site (Config/Sites.lighting),
-- blends on day/night and weather changes, switches at once when the player lands somewhere else,
-- and hides the backdrops of the other sites.
--
-- Optional data: Sites.lighting[key].event (without it the look is derived from day or night).
-- Skies: Config/PaintIds holds six images per site and mood. A site without them shows the default sky.

local CollectionService = game:GetService("CollectionService")
local ContentProvider = game:GetService("ContentProvider")
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local Signal = require(Shared.Signal)
local Conditions = require(Shared.Config.Conditions)
local Hazards = require(Shared.Config.Hazards)
local PaintIds = require(Shared.Config.PaintIds)
local Sites = require(Shared.Config.Sites)

local State = require(script.Parent.Parent.State)

export type Mood = { site: string, night: boolean, weather: string?, aurora: number }

local BLEND_TIME = 6
local BACKDROP_TAG = "SP_Backdrop"
local WEATHER_TINT = 0.12
local WEATHER_AIR = 0.25

local FACES = { "Back", "Down", "Front", "Left", "Right", "Up" }

local LightingController = {}

-- For world effects such as the aurora ribbon; fires after every change of site, day/night or weather.
LightingController.moodChanged = Signal.new() :: Signal.Signal<Mood>

local started = false
local atmosphere: Atmosphere
local bloom: BloomEffect
local colorCorrection: ColorCorrectionEffect
local sky: Sky
local savedWater: Types.WaterLook -- of the place itself
local clock: NumberValue -- runs past 24 while blending over midnight

local storm: Hazards.StormDef? = nil -- set by HazardController
local shownKey = ""
local shownSite = ""
local settled = false
local blendId = 0
local activeTweens: { Tween } = {}
local mood: Mood = { site = Sites.startSite, night = false, weather = nil, aurora = 0 }

local function own(className: string, name: string): any
	local instance = Instance.new(className :: any)
	instance.Name = name
	return instance
end

local function createChildren()
	-- Effects saved in the place would fight with ours. Only this client's copy goes away.
	for _, child in Lighting:GetChildren() do
		if
			child:IsA("Sky")
			or child:IsA("Atmosphere")
			or child:IsA("BloomEffect")
			or child:IsA("ColorCorrectionEffect")
		then
			child:Destroy()
		end
	end
	atmosphere = own("Atmosphere", "StarPalsAtmosphere")
	bloom = own("BloomEffect", "StarPalsBloom")
	colorCorrection = own("ColorCorrectionEffect", "StarPalsColor")
	local newSky: Sky = own("Sky", "StarPalsSky")
	sky = newSky
	sky.SunAngularSize = 9
	sky.MoonAngularSize = 0
	atmosphere.Parent = Lighting
	bloom.Parent = Lighting
	colorCorrection.Parent = Lighting
	sky.Parent = Lighting

	local terrain = workspace.Terrain
	savedWater = {
		color = terrain.WaterColor,
		reflectance = terrain.WaterReflectance,
		transparency = terrain.WaterTransparency,
		waveSize = terrain.WaterWaveSize,
		waveSpeed = terrain.WaterWaveSpeed,
	}

	clock = Instance.new("NumberValue")
	clock.Value = Lighting.ClockTime
	clock.Changed:Connect(function(value: number)
		Lighting.ClockTime = value % 24
	end)

	Lighting.GlobalShadows = true
	Lighting.EnvironmentDiffuseScale = 0.6
	Lighting.EnvironmentSpecularScale = 0.3
	Lighting.ShadowSoftness = 0.4
end

-- Moves an instance to its goals, blended or at once.
local function apply(instance: Instance, goals: { [string]: any }, seconds: number)
	if seconds <= 0 then
		for property, value in goals do
			(instance :: any)[property] = value
		end
		return
	end
	local info = TweenInfo.new(seconds, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
	local tween = TweenService:Create(instance, info, goals)
	table.insert(activeTweens, tween)
	tween:Play()
end

-- Space has only one painted sky: it counts for the night as well.
local function paintedSky(lighting: string, moodName: string): PaintIds.Faces?
	local preset = (Sites.lighting[lighting] :: any)[moodName] :: Types.LightingPreset?
	if preset and preset.sky then
		return PaintIds.skies[preset.sky]
	end
	local only = if PaintIds.skies[`{lighting}_night`] then nil else PaintIds.skies[`{lighting}_day`]
	return PaintIds.skies[`{lighting}_{moodName}`] or only
end

-- Falls back from event to day, and from a site without a painted sky to the default one.
local function setSky(lighting: string, moodName: string, preset: Types.LightingPreset)
	local painted = paintedSky(lighting, moodName) or (if moodName == "event" then paintedSky(lighting, "day") else nil)
	sky.StarCount = if painted then 0 else math.floor(preset.stars) -- the painted skies bring their own stars
	local hasDay = PaintIds.skies[`{lighting}_night`] ~= nil -- space has its star in the picture
	sky.SunAngularSize = if painted and (moodName ~= "day" or not hasDay) then 0 else preset.sun or 9
	sky.MoonAngularSize = if painted then 0 else preset.moon or 0
	local rays = Lighting:FindFirstChildOfClass("SunRaysEffect") -- comes with the place, works even without a visible sun
	if rays then
		rays.Enabled = sky.SunAngularSize > 0
	end
	for _, face in FACES do
		local property = `Skybox{face}Content`
		if painted then
			(sky :: any)[property] = Content.fromUri(painted[face])
		else
			sky:ResetPropertyToDefault(property)
		end
	end
end

local refresh: () -> ()
local goldTicket = 0
local loadedFor: { [string]: boolean } = {}

-- The other moods of a site load in the background, so the sky does not flash when the evening comes.
local function preload(lighting: string)
	if loadedFor[lighting] then
		return
	end
	loadedFor[lighting] = true
	local images: { string } = {}
	for _, moodName in { "day", "night", "event" } do
		for _, image in paintedSky(lighting, moodName) or {} do
			table.insert(images, image)
		end
	end
	if #images > 0 then
		task.spawn(function()
			ContentProvider:PreloadAsync(images :: any)
		end)
	end
end

local function show(siteId: string, night: boolean, golden: boolean, weatherId: string?, seconds: number)
	local site = Sites.byId[siteId]
	local set = site and Sites.lighting[site.lighting]
	if site == nil or set == nil then
		warn(`[StarPals] no lighting for site {siteId}`)
		return
	end
	local weather = if weatherId then Conditions.weather.byId[weatherId] else nil
	local eventPreset: Types.LightingPreset? = set.event
	-- A daytime event preset must not switch the sun on at night; then the weather only tints the night.
	local useEvent = weather ~= nil
		and eventPreset ~= nil
		and (not night or eventPreset.clockTime == set.night.clockTime)
	local preset: Types.LightingPreset = if useEvent
		then eventPreset :: Types.LightingPreset
		elseif night then set.night
		elseif golden and set.gold then set.gold
		else set.day

	local tint = preset.colorCorrection.tint
	local saturation = preset.colorCorrection.saturation
	local air = preset.atmosphere.color
	local aurora = preset.aurora
	if weather and not useEvent then
		tint = tint:Lerp(weather.color, WEATHER_TINT)
		air = air:Lerp(weather.color, WEATHER_AIR)
		saturation += 0.05
		if weather.id == "aurora" then
			aurora = 1
		end
	end

	-- A storm thickens the air and takes light away, on top of whatever the sky does.
	local density, decay = preset.atmosphere.density, preset.atmosphere.decay
	local brightness = preset.brightness
	if storm then
		local look = storm.air
		local dust = if night then storm.color:Lerp(Color3.new(0, 0, 0), 0.55) else storm.color
		air = air:Lerp(dust, look.blend)
		decay = decay:Lerp(dust, look.blend)
		density = math.max(density, look.density)
		brightness *= look.dim
		tint = tint:Lerp(storm.color, 0.15)
	end

	for _, tween in activeTweens do
		tween:Cancel()
	end
	table.clear(activeTweens)
	blendId += 1
	local id = blendId

	apply(Lighting, {
		Ambient = preset.ambient,
		OutdoorAmbient = preset.outdoorAmbient,
		Brightness = brightness,
		ExposureCompensation = preset.exposure,
		ColorShift_Top = preset.colorShiftTop or Color3.new(0, 0, 0),
		ColorShift_Bottom = preset.colorShiftBottom or Color3.new(0, 0, 0),
		GeographicLatitude = preset.latitude or Lighting.GeographicLatitude,
	}, seconds)
	local clouds = workspace.Terrain:FindFirstChildOfClass("Clouds")
	if clouds then
		clouds.Enabled = preset.atmosphere.density > 0 -- no air, no clouds: they would hang below the ship in space
	end
	atmosphere.Parent = if preset.atmosphere.density > 0 then Lighting else nil -- even empty air veils half the sky around the sun
	apply(atmosphere, {
		Density = density,
		Offset = preset.atmosphere.offset,
		Color = air,
		Decay = decay,
		Glare = preset.atmosphere.glare,
		Haze = preset.atmosphere.haze,
	}, seconds)
	apply(bloom, {
		Intensity = preset.bloom.intensity,
		Size = preset.bloom.size,
		Threshold = preset.bloom.threshold,
	}, seconds)
	apply(colorCorrection, {
		Brightness = preset.colorCorrection.brightness,
		Contrast = preset.colorCorrection.contrast,
		Saturation = saturation,
		TintColor = tint,
	}, seconds)

	atmosphere.StartDistance = preset.startDistance or 0
	local water = preset.water or savedWater
	apply(workspace.Terrain, {
		WaterColor = water.color,
		WaterReflectance = water.reflectance,
		WaterTransparency = water.transparency,
		WaterWaveSize = water.waveSize,
		WaterWaveSpeed = water.waveSpeed,
	}, seconds)

	local moodName = if useEvent then "event" elseif night then "night" else "day"
	-- The short way around the clock: 21:00 -> 00:00 runs forward over midnight.
	local from = clock.Value % 24
	local clockTime = if preset.paintedClockTime and paintedSky(site.lighting, moodName)
		then preset.paintedClockTime
		else preset.clockTime
	local delta = (clockTime - from + 12) % 24 - 12
	clock.Value = from
	apply(clock, { Value = from + delta }, seconds)

	if seconds <= 0 then
		setSky(site.lighting, moodName, preset)
	else
		-- A skybox cannot blend; swap it in the middle, when the colours are between both states.
		task.delay(seconds / 2, function()
			if id == blendId then
				setSky(site.lighting, moodName, preset)
			end
		end)
	end

	preload(site.lighting)
	mood = { site = siteId, night = night, weather = weatherId, aurora = aurora }
	LightingController.moodChanged:Fire(mood)
end

-- Backdrops are persistent models. They stay in place and only become invisible on this client.
local function setBackdropVisible(backdrop: Instance, visible: boolean)
	local modifier = if visible then 0 else 1
	for _, descendant in backdrop:GetDescendants() do
		if descendant:IsA("BasePart") or descendant:IsA("Decal") then
			descendant.LocalTransparencyModifier = modifier
		elseif
			descendant:IsA("Beam")
			or descendant:IsA("ParticleEmitter")
			or descendant:IsA("Light")
			or descendant:IsA("SurfaceGui")
			or descendant:IsA("BillboardGui")
		then
			(descendant :: any).Enabled = visible
		end
	end
end

local function backdropSite(backdrop: Instance): string?
	local parent = backdrop.Parent
	return if parent and Sites.byId[parent.Name] then parent.Name else nil
end

local function refreshBackdrops()
	local siteId = State.getSite()
	local world = workspace:FindFirstChild("World")
	if world == nil then
		return
	end
	for _, site in Sites.list do
		local folder = world:FindFirstChild(site.id)
		local backdrop = folder and folder:FindFirstChild("Backdrop")
		if backdrop then
			setBackdropVisible(backdrop, site.id == siteId)
		end
	end
end

function refresh()
	local siteId = State.getSite()
	local night = State.isNight()
	local weather = State.getWeather(siteId)
	local lights = Sites.lighting[(Sites.byId[siteId] or Sites.list[1]).lighting]
	local left = State.getPhaseLeft()
	local golden = not night and lights ~= nil and lights.gold ~= nil and State.getConditions() ~= nil and left <= Conditions.goldSeconds
	if lights and lights.gold and not night and not golden and left > 0 then -- nothing else would tell us when the sun goes down
		goldTicket += 1
		local ticket = goldTicket
		task.delay(left - Conditions.goldSeconds + 0.5, function()
			if ticket == goldTicket then
				refresh()
			end
		end)
	end
	local key = `{siteId}|{night}|{golden}|{weather or ""}|{if storm then storm.id else ""}`
	local wasSettled = settled
	settled = settled or (State.isReady() and State.getConditions() ~= nil)
	if key == shownKey then
		return
	end
	local sameSite = siteId == shownSite
	local blend = sameSite and wasSettled -- no blending while the first data comes in
	shownKey = key
	shownSite = siteId
	show(siteId, night, golden, weather, if blend then BLEND_TIME else 0)
	if not sameSite then
		refreshBackdrops()
	end
end

-- nil = no storm. Blends like the weather.
function LightingController.setStorm(def: Hazards.StormDef?)
	if storm == def then
		return
	end
	storm = def
	if started then
		refresh()
	end
end

function LightingController.getMood(): Mood
	return mood
end

function LightingController.start()
	if started then
		return
	end
	started = true
	createChildren()
	State.changed:Connect(function(key: string)
		if key == "site" or key == "conditions" or key == "profile" then
			refresh()
		end
	end)
	refresh()

	-- Backdrops can arrive after us.
	CollectionService:GetInstanceAddedSignal(BACKDROP_TAG):Connect(function(backdrop: Instance)
		task.defer(function()
			local siteId = backdropSite(backdrop)
			if siteId then
				setBackdropVisible(backdrop, siteId == State.getSite())
			end
		end)
	end)
	workspace.PersistentLoaded:Connect(refreshBackdrops)
end

return LightingController
