--!strict
-- The Starsea out of Blender models (tools/model/space_*.py): planets, station, gates, rock fields, moons, wrecks,
-- and the templates SpaceSceneController moves around. Edit mode: python tools/build_world.py starsea full.
-- Where things are comes from Config/SpaceZones; here are only the things nobody steers by.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Kit = require(script.Parent.Kit)
local Place = require(script.Parent.Place)
local SpaceGlobe = require(script.Parent.SpaceGlobe)
local Shared = ReplicatedStorage.StarPals.Shared
local Flight = require(Shared.Config.Flight)
local SpaceZones = require(Shared.Config.SpaceZones)
local SpaceRules = require(Shared.Logic.SpaceRules)

local V = Vector3.new

local Site = {}
local TEMPLATES = "StarPalsSpaceScene"
local ROCKS = { "space_rock_coal_a", "space_rock_coal_b", "space_rock_coal_a", "space_rock_coal_b", "space_rock_ice_a", "space_rock_ice_b" }
local RUST: { [number]: Color3 } = { [3] = Color3.fromRGB(255, 160, 116), [4] = Color3.fromRGB(255, 184, 140) } -- same rocks, ore in them

-- Rock fields: middle, reach, height, number, sizes, and which rocks (numbers in ROCKS).
type Belt = { at: Vector3, reach: number, high: number, count: number, size: { number }, kinds: { number } }
local BELTS: { Belt } = {
	{ at = V(-2300, -200, 50), reach = 430, high = 190, count = 90, size = { 12, 120 }, kinds = { 1, 1, 2, 2, 3, 4 } }, -- Boulder Drift
	{ at = V(300, 400, -700), reach = 420, high = 140, count = 34, size = { 8, 60 }, kinds = { 5, 6, 5, 6, 1 } }, -- Comet Trail
	{ at = V(100, -1100, 1100), reach = 340, high = 160, count = 26, size = { 10, 70 }, kinds = { 1, 2, 3 } }, -- around the Lost Moon
	{ at = V(-1650, 120, -1900), reach = 420, high = 220, count = 22, size = { 8, 46 }, kinds = { 1, 3, 4 } }, -- between home and harbour
	{ at = V(2500, 600, -1700), reach = 500, high = 260, count = 24, size = { 10, 70 }, kinds = { 5, 6 } }, -- Aurora Veil
	{ at = V(-980, 290, -2700), reach = 430, high = 260, count = 40, size = { 12, 130 }, kinds = { 3, 4, 3, 4, 1 } }, -- Rust Nebula
	{ at = V(900, 200, 700), reach = 700, high = 320, count = 30, size = { 14, 110 }, kinds = { 1, 2, 4 } }, -- on the way to Glimmer
}
-- Landmarks: model, place, turn, scale.
local LANDMARKS: { { any } } = {
	{ "space_moon_quarry", V(-3150, 260, -950), V(8, 40, 12), 1 },
	{ "space_moon_lost", V(100, -1100, 1100), V(0, 200, 10), 1 },
	{ "space_rock_hole", V(-2540, -60, 250), V(12, 70, 20), 1 },
	{ "space_isle", V(-1520, 330, -2050), V(6, 30, -10), 1 },
	{ "space_isle", V(-2720, -260, -780), V(-14, 210, 18), 0.7 },
	{ "space_wreck_a", V(-1560, 40, -640), V(14, 118, -22), 1 },
	{ "space_wreck_b", V(-560, 300, -1620), V(-20, 60, 34), 1 },
	{ "space_wreck_b", V(1400, 120, 420), V(40, 200, 10), 1.3 },
}

local function turned(at: Vector3, turn: Vector3): CFrame
	return CFrame.new(at) * CFrame.fromEulerAnglesYXZ(math.rad(turn.X), math.rad(turn.Y), math.rad(turn.Z))
end

local function zoneColor(id: string): Color3
	local zone = (SpaceZones.byId :: any)[id]
	return if zone then zone.color else Color3.fromRGB(135, 147, 184)
end

-- Places that stay free of rocks: rings, gates, buoys, photo spots, wormholes, the path of the comet.
local function keepFree(): { { at: Vector3, radius: number } }
	local list: { { at: Vector3, radius: number } } = {}
	local function keep(at: Vector3, radius: number)
		table.insert(list, { at = at, radius = radius })
	end
	for _, course in SpaceRules.courses.list do
		local rings = course.rings
		for index, ring in rings do
			keep(ring, 62)
			keep(ring:Lerp(rings[index % #rings + 1], 0.5), 50) -- and the way to the next one
		end
	end
	for _, gate in SpaceZones.gates.list do
		keep(gate.position, 190)
	end
	for _, spot in SpaceZones.photos.list do
		keep(spot.position, 90)
	end
	for _, hole in SpaceZones.wormholes do
		keep(hole.a, 130)
		keep(hole.b, 130)
	end
	for _, buoy in SpaceRules.buoys do
		keep(buoy.position, 110)
	end
	local path = SpaceZones.comet.path
	for index = 1, #path - 1 do
		for step = 0, 5 do
			keep(path[index]:Lerp(path[index + 1], step / 6), 60)
		end
	end
	for _, at in SpaceZones.planets do
		keep(at, SpaceZones.globeRadius + 130)
	end
	keep(SpaceZones.station.position, SpaceZones.station.radius + 90)
	for _, mark in LANDMARKS do
		keep(mark[2], 150 * mark[4])
	end
	return list
end

-- Large rocks can be bumped into: one ball, smaller than what one sees.
local function hard(parent: Instance, at: Vector3, diameter: number)
	local ball = Instance.new("Part")
	ball.Name, ball.Shape = "Hard", Enum.PartType.Ball
	ball.Size = Vector3.one * diameter
	ball.Position = at
	ball.Anchored, ball.CanTouch, ball.CastShadow, ball.Transparency = true, false, false, 1
	ball.Parent = parent
end

local function belts(context: any, parent: Instance)
	local free = keepFree()
	local random = Random.new(77)
	for number, belt in BELTS do
		local folder = Kit.folder(parent, "Belt_" .. number)
		local placed: { { at: Vector3, radius: number } } = {}
		for _ = 1, belt.count * 6 do
			if #placed >= belt.count then
				break
			end
			local angle, reach = random:NextNumber(0, math.pi * 2), belt.reach * math.sqrt(random:NextNumber(0.01, 1))
			local at = belt.at + V(math.cos(angle) * reach, random:NextNumber(-0.5, 0.5) * belt.high * 2 * (1 - 0.6 * reach / belt.reach), math.sin(angle) * reach)
			-- few large ones, many small ones
			local size = belt.size[1] + (belt.size[2] - belt.size[1]) * random:NextNumber() ^ 3
			local blocked = false
			for _, list in { free, placed } do
				for _, one in list do
					if (one.at - at).Magnitude < one.radius + size * 0.6 + 10 then
						blocked = true
						break
					end
				end
			end
			if blocked then
				continue
			end
			table.insert(placed, { at = at, radius = size / 2 })
			local kind = belt.kinds[random:NextInteger(1, #belt.kinds)]
			local name = ROCKS[kind]
			if Place.has(name) then
				local spin = CFrame.fromEulerAnglesYXZ(random:NextNumber(0, 6.28), random:NextNumber(0, 6.28), random:NextNumber(0, 6.28))
				local rock = Place.model(context, folder, name, CFrame.new(context.origin + at) * spin, { plain = true, scale = size / 40, solid = false, tint = if RUST[kind] then { whole = RUST[kind] } else nil })
				if size > 60 then
					rock.model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
				end
				if size > 16 then
					hard(rock.model, context.origin + at, size * 0.78)
				end
			end
		end
	end
end

local function planets(context: any, parent: Instance)
	for id, at in SpaceZones.planets do
		local name = "space_globe_" .. id
		if id == "pompom" and SpaceGlobe.ready() then
			local painted = SpaceGlobe.build(parent, name, turned(context.origin + at, V(0, 30, 14)))
			painted.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
			hard(painted, context.origin + at, SpaceZones.globeRadius * 2)
			continue
		end
		if not Place.has(name) then
			continue
		end
		local globe = Place.model(context, parent, name, turned(context.origin + at, V(0, if id == "pompom" then 30 else 200, 14)), { plain = true, farFrom = 480, lit = true, solid = false })
		globe.model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		for piece, part in globe.pieces do
			if part.Material == Enum.Material.SmoothPlastic then
				part.Material = Enum.Material.Fabric -- without shine: plastic gleams like a toy
			end
			if string.find(piece, "cloud") or string.find(piece, "ice") then
				part.Transparency, part.DoubleSided = 0.25, true
			end
		end
		hard(globe.model, context.origin + at, SpaceZones.globeRadius * 2)
	end
end

local function gates(context: any, parent: Instance)
	for _, gate in SpaceZones.gates.list do
		local middle = SpaceZones.planets[gate.planet]
		local out = (gate.position - middle) * V(1, 0, 1)
		local at = context.origin + gate.position
		local model = if Place.has("space_gate")
			then Place.model(context, parent, "space_gate", CFrame.lookAlong(at, out.Unit), { plain = true, farFrom = 480, lit = true, solid = false, tint = { glow = Color3.fromRGB(255, 194, 122) } }).model
			else Kit.model(parent, "Gate")
		model.Name = "Gate_" .. gate.siteId
		model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		model:SetAttribute("SiteId", gate.siteId)
		model:SetAttribute("MinRocket", gate.minRocket)
		model:SetAttribute("Radius", gate.radius)
		if model.PrimaryPart == nil then
			model.PrimaryPart = Kit.carrier(model, "Middle", CFrame.new(at))
		end
		CollectionService:AddTag(model, Flight.tags.gate)
	end
end

-- Who works on the deck (Config/SpaceZones residents): beside the thing they work with, off the worn way, face to whoever comes along it.
-- x, z on the deck of the station, yaw 0 looks at the front (-Z).
local STATION_RESIDENTS = {
	{ id = "captain_wick", x = -6.5, z = -43, yaw = 0 }, -- by the front rail, waves the ships in
	{ id = "marsha", x = 7.2, z = -26.6, yaw = 65 }, -- beside her stall
	{ id = "bolt", x = -12.6, z = -5, yaw = 70 }, -- at the crate of spare parts, on the way to the rockets
	{ id = "nana_nebula", x = 12.4, z = 2.6, yaw = -20 }, -- at the quiet back rail with the widest view
}

local function residents(context: any, parent: Instance, at: CFrame)
	local folder = Kit.folder(parent, "Residents")
	for _, one in STATION_RESIDENTS do
		local size = V(3.6, 5, 3.6)
		local part = Kit.carrier(folder, one.id, at * CFrame.new(one.x, size.Y / 2, one.z) * CFrame.Angles(0, math.rad(one.yaw), 0), size)
		part:SetAttribute("ResidentId", one.id)
		CollectionService:AddTag(part, "Resident")
	end
end

local function station(context: any, parent: Instance)
	if not Place.has("space_station") then
		return
	end
	local at = CFrame.new(context.origin + SpaceZones.station.position)
	local lights = {}
	for index = 1, 6 do
		table.insert(lights, { "lamp_" .. index, 44, 1.4 })
	end
	local placed = Place.model(context, parent, "space_station", at, { plain = true, farFrom = 480, lit = true, lights = lights })
	placed.model.Name = "Station"
	placed.model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	if Place.has("space_station_ring") then
		local ring = Place.model(context, parent, "space_station_ring", placed.anchor("ring"), { plain = true, farFrom = 480, lit = true, solid = false }).model
		ring.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		ring:SetAttribute("Motion", "spin") -- two minutes a turn: one sees it move when one stands still
		ring:SetAttribute("Axis", "Z")
		ring:SetAttribute("Speed", 3)
		ring:SetAttribute("Range", 900)
		CollectionService:AddTag(ring, "SP_Move")
	end
	residents(context, parent, at)
	for index = 1, SpaceZones.station.bays do
		local pad = Kit.model(parent, "StationPad_" .. index)
		local spot = placed.anchor("pad_" .. index)
		local plate = Kit.carrier(pad, "Plate", spot * CFrame.new(0, -0.5, 0), V(26, 1, 26)) -- the ship stands on it
		plate.CanCollide, plate.CanQuery = true, true
		pad.PrimaryPart = plate
		pad.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		pad:SetAttribute("SiteId", "starsea")
		pad:SetAttribute("PadId", "station_" .. index)
		CollectionService:AddTag(pad, Flight.tags.pad)
	end
end

-- What the client shows and moves (SpaceSceneController): one model each, pivot in the middle, front -Z.
local function templates(context: any)
	local old = ReplicatedStorage:FindFirstChild(TEMPLATES)
	if old then
		old:Destroy()
	end
	local folder = Kit.folder(ReplicatedStorage, TEMPLATES)
	local function template(name: string, source: string, radius: number?, glow: Color3?)
		if not Place.has(source) then
			return
		end
		local placed = Place.model(context, folder, source, CFrame.identity, { skip = { "far", "glow_far" }, plain = true, lit = true, solid = false, tint = if glow then { glow = glow } else nil })
		placed.model.Name = name
		for _, part in placed.pieces do
			if part.Material == Enum.Material.SmoothPlastic then
				part.Material = Enum.Material.Fabric
			end
		end
		if radius then
			placed.model:SetAttribute("Radius", radius)
		end
	end
	template("Comet", "space_comet")
	template("Whale", "space_whale")
	template("Shoal", "space_shoal", 90)
	template("Ring", "space_ring", 26)
	template("RingStart", "space_ring_start", 26)
	template("PhotoFrame", "space_photo")
	template("Wormhole", "space_hole", 45)
	for _, zone in SpaceZones.list do
		template("Buoy_" .. zone.id, "space_buoy", nil, zoneColor(zone.id))
	end
	template("Buoy", "space_buoy")
end

function Site.build(_options: any): any
	local context: any = Kit.begin("starsea", SpaceZones.center)
	local folder = Kit.folder(context.container, "Space")
	planets(context, folder)
	gates(context, folder)
	station(context, folder)
	for _, mark in LANDMARKS do
		if Place.has(mark[1]) then
			local placed = Place.model(context, folder, mark[1], turned(context.origin + mark[2], mark[3]), { scale = mark[4], plain = true, farFrom = 480, lit = true, solid = false })
			placed.model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
			if string.find(mark[1], "moon") then
				hard(placed.model, context.origin + mark[2], (if string.find(mark[1], "lost") then 132 else 226) * mark[4])
				if mark[1] == "space_moon_lost" then -- somebody left a light on
					local lamp = Kit.carrier(placed.model, "Lamp", placed.anchor("lamp"), V(1.4, 1.4, 1.4))
					lamp.Shape, lamp.Transparency, lamp.Material, lamp.Color = Enum.PartType.Ball, 0, Enum.Material.Neon, Color3.fromRGB(255, 214, 150)
				end
			end
		end
	end
	belts(context, folder)
	templates(context)
	return Kit.stats(context)
end

return Site
