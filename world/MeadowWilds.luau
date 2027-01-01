--!strict
-- The quarters outside the village: forest (canopy village, rope bridges, hollow stump), falls (stone bridge, gauge station,
-- floating islands, hot springs), hill (the giant fungus, hut, cave mouth, standing stones) and lake (lighthouse, boardwalk).
-- Places: world/places/*.json, written into MeadowPlaces by tools/places.py. Models: tools/model/quarter_*.py.

local Big = require(script.Parent.Big)
local Field = require(script.Parent.Field)
local Kit = require(script.Parent.Kit)
local Lively = require(script.Parent.Lively)
local Place = require(script.Parent.Place)
local Plan = require(script.Parent.Meadow3Plan)
local Places = require(script.Parent.MeadowPlaces)

type Context = Kit.Context
type Placed = Place.Placed
local v3 = Vector3.new
local rgb = Color3.fromRGB

local Wilds = {}

-- Which quarters stand. Ids of Plan.LANDMARK_SLOTS and toys that are there because of them, for MeadowLife.
Wilds.QUARTERS = { "forest", "falls", "hill", "lake" }
Wilds.BUILT = { "CanopyVillage", "HollowStump", "PompomTitan", "KingMushroom", "SpireLighthouse" }

-- Lamps of a model: anchor, range, brightness. Few: 23 per site, 12 in sight (TECHNIK.md).
local LIGHTS: { [string]: { { any } } } = {
	canopy_tree_a = { { "lamp_30_0", 30, 1 }, { "lamp_55_352", 26, 0.9 } },
	canopy_tree_b = { { "lamp_30_0", 30, 1 } },
	canopy_tree_c = { { "lamp_30_60", 30, 1 } },
	hollow_stump = { { "lamp_shaft", 24, 1 } },
	gauge_station = { { "lamp", 24, 1 } },
	mycel_giant = { { "lamp_hollow", 26, 1 }, { "lamp_deck", 28, 1 } },
	hill_hut = { { "lamp_door", 22, 0.9 } },
	spore_gate = { { "lamp", 26, 0.9 } },
	lighthouse = { { "lamp_gate_left", 26, 1 }, { "lamp_lens", 40, 1.4 } },
	stilt_house = { { "lamp_porch", 22, 0.9 } },
	lake_platform = { { "lamp", 24, 1 } },
}
-- Seen from far away: never streamed out as long as they have no coarse copy.
local ALWAYS = { rock_bridge = true, isle_a = true, isle_b = true, isle_c = true }
local GILLS = { glow = rgb(84, 190, 178) }
local LIT = { mycel_cluster_a = true, mycel_cluster_b = true, mycel_wall = true, mycel_tall_a = true, mycel_tall_b = true, mycel_tall_c = true }

local function frame(context: Context, spot: any): CFrame
	local pitch, roll = math.rad(spot.pitch or 0), math.rad(spot.roll or 0)
	if spot.y then
		return CFrame.new(context.origin + v3(spot.x, spot.y, spot.z)) * CFrame.fromOrientation(pitch, math.rad(spot.yaw), 0) * CFrame.Angles(0, 0, roll)
	end
	if string.find(spot.model, "^mycel_[wt]") then
		return Place.ground(context, spot.x, spot.z, spot.yaw, -0.25)
	end
	return Place.stand(context, spot.model, spot.x, spot.z, spot.yaw, -0.05)
end

local HEAD = { "head_fabric", "head_metal" } -- of the spore collector, it turns

-- White steam, straight up; `power` 1 = a lazy wisp.
local function steam(parent: Instance, at: CFrame, power: number)
	local carrier = Kit.carrier(parent, "Steam", at, v3(0.8, 0.2, 0.8))
	local puffs = Instance.new("ParticleEmitter")
	puffs.Texture = "rbxasset://textures/particles/smoke_main.dds"
	puffs.Rate, puffs.Lifetime, puffs.Speed = 5 * power, NumberRange.new(2.5, 4.5), NumberRange.new(3 * power, 5 * power)
	puffs.EmissionDirection, puffs.SpreadAngle = Enum.NormalId.Top, Vector2.new(6, 6)
	puffs.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.8), NumberSequenceKeypoint.new(1, 5.5) })
	puffs.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.12, 0.7), NumberSequenceKeypoint.new(1, 1) })
	puffs.Color, puffs.LightInfluence, puffs.RotSpeed = ColorSequence.new(rgb(226, 232, 232)), 1, NumberRange.new(-16, 16)
	puffs.Acceleration = v3(0.6, 0.3, 0.2)
	puffs.Parent = carrier
end

local function truss(parent: Instance, foot: CFrame, height: number)
	local ladder = Instance.new("TrussPart")
	ladder.Name = "Ladder"
	ladder.Anchored, ladder.Transparency, ladder.CastShadow = true, 1, false
	ladder.Size = v3(2, height, 2)
	ladder.CFrame = foot * CFrame.new(0, height / 2, 0)
	ladder.Parent = parent
end

-- What a model needs besides its meshes.
local EXTRA: { [string]: (context: Context, folder: Instance, placed: Placed) -> () } = {
	lake_platform = function(context, folder, placed)
		Field.pad(context, folder, "Pad_Lake", "Pad_Lake", placed.anchor("stand"), 10.5)
	end,
	landing_field = function(context, folder, placed)
		Field.pad(context, folder, "Pad_Falls", "Pad_Falls", placed.at * CFrame.new(0, 0.55, 0), 12.5)
	end,
	canopy_tree_c = function(_, _, placed)
		truss(placed.model, placed.anchor("ladder_foot"), 32)
	end,
	sinter_terrace = function(_, _, placed)
		for index, size in { 1.6, 0.9, 0.7 } do
			steam(placed.model, placed.anchor("steam_" .. index), size)
		end
	end,
	sinter_patch_b = function(_, _, placed)
		steam(placed.model, placed.anchor("steam"), 0.45)
	end,
	gauge_station = function(context, folder, placed)
		local wheel = Place.model(context, folder, "gauge_station_wheel", placed.anchor("wheel"), { solid = false })
		for _, part in wheel.pieces do
			Lively.move(part, { motion = "spin", axis = "Z", speed = 24, range = 160 })
		end
	end,
	spore_collector = function(context, folder, placed)
		local head = Place.model(context, folder, "spore_collector", placed.anchor("head"), { only = HEAD, solid = false })
		for _, part in head.pieces do
			Lively.move(part, { motion = "swing", axis = "Y", amount = 24, seconds = 9, range = 120 })
		end
	end,
	kite_winch = function(context, folder, placed)
		-- the kite stands in the wind high above the south rim, its line runs back to the winch
		local line = placed.anchor("line").Position
		local knot = line + placed.at:VectorToWorldSpace(v3(0, 0, 1)) * 44 + v3(0, 46, 0)
		local kite = Place.model(context, folder, "weather_kite", CFrame.lookAt(knot, knot + placed.at:VectorToWorldSpace(v3(0, 0, -1)) * v3(1, 0, 1)), { solid = false })
		for _, part in kite.pieces do
			Lively.move(part, { motion = "swing", axis = "Z", amount = 4, seconds = 7, range = 260 })
		end
		Place.cable(folder, knot, line, 3, 0.1, rgb(60, 60, 64))
	end,
	lighthouse_lens = function(_, _, placed)
		for _, part in placed.pieces do
			Lively.move(part, { motion = "spin", axis = "Y", speed = 7, range = 400 })
		end
	end,
	boat = function(_, _, placed)
		for _, part in placed.pieces do
			Lively.move(part, { motion = "bob", amount = 0.22, seconds = 5, range = 90 })
		end
	end,
	lift_cage = function(_, _, placed) -- BL-01 throws its rider into it: only the floor is solid
		for _, part in placed.model:GetChildren() do
			if part.Name == "Solid" then
				part:Destroy()
			end
		end
	end,
	lift_mast = function(context, folder, placed)
		-- its cage hangs on the cable
		local top = placed.anchor("cable").Position
		for _, spot in Places.falls do
			if spot.model == "lift_cage" then
				local hook = frame(context, spot) * v3(0, 9, 0)
				if (hook - top).Magnitude > 0.5 then
					Place.cable(folder, top, hook, 0, 0.14, rgb(46, 46, 50))
				end
			end
		end
	end,
}

-- Bridges of the plan that are laid here, piece after piece along their curve: name, model, scale (the tram needs the room).
local BRIDGES: { [string]: { piece: string, scale: number, wide: number } } = {
	RavineBridge = { piece = "bridge_long", scale = 1.3, wide = 1.3 },
	CandyBridge = { piece = "bridge_long", scale = 1.3, wide = 1.3 },
	SouthBridge = { piece = "bridge_long", scale = 1.1, wide = 1.3 },
	WestBridge = { piece = "rope_bridge", scale = 1.1, wide = 1.35 },
}

local function bridges(context: Context, parent: Instance)
	for _, plan in Plan.BRIDGES do
		local how = BRIDGES[plan.name]
		if how == nil or not Place.has(how.piece) then
			continue
		end
		local folder = Kit.folder(parent, plan.name)
		local ground = {}
		for index, point in plan.points do
			ground[index] = context.origin + point
		end
		for _, index in { 1, #ground } do -- the ends lie on the bank
			local bank = Kit.ground(context, ground[index].X - context.origin.X, ground[index].Z - context.origin.Z)
			local up = bank.Y + 0.1 - ground[index].Y
			if math.abs(up) < 9 then
				ground[index] += v3(0, up, 0)
				ground[2] += v3(0, up / 2, 0) -- all of them have one point between the banks
			end
		end
		local line = Big.curve(ground, 12 * how.scale)
		for index = 1, #line - 1 do
			local a, b = line[index], line[index + 1]
			Place.model(context, folder, how.piece, CFrame.lookAt((a + b) / 2, b), { scale = how.scale, wide = how.wide, stretch = (b - a).Magnitude / (12 * how.scale) })
			if how.piece == "bridge_long" and index > 1 and index % 2 == 0 then
				local along = (line[index + 1] - line[index - 1]) * v3(1, 0, 1)
				Place.model(context, folder, "bridge_long_pylon", CFrame.lookAt(a, a + along), { scale = how.scale, wide = how.wide })
			end
		end
		if how.piece == "rope_bridge" then
			local first, last = line[1], line[#line]
			local flat = (last - first) * v3(1, 0, 1)
			Place.model(context, folder, "rope_bridge_end", CFrame.lookAt(first, first + flat), {})
			Place.model(context, folder, "rope_bridge_end", CFrame.lookAt(last, last - flat), {})
		end
	end
end

function Wilds.build(context: Context, parent: Instance)
	local all = Kit.folder(parent, "Wilds")
	for _, quarter in Wilds.QUARTERS do
		local folder = Kit.folder(all, quarter)
		for _, spot in (Places :: any)[quarter] do
			if spot.model == "gauge_station_wheel" or not Place.has(spot.model) then
				continue -- the wheel comes with its station
			end
			local placed = Place.model(context, folder, spot.model, frame(context, spot), {
				skip = HEAD, stretch = spot.stretch, wide = spot.wide, scale = spot.scale, lights = LIGHTS[spot.model],
				tint = if LIT[spot.model] then GILLS else nil, lit = LIT[spot.model],
			})
			if ALWAYS[spot.model] then
				placed.model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
			end
			local extra = EXTRA[spot.model]
			if extra then
				extra(context, folder, placed)
			end
		end
		task.wait()
	end
	bridges(context, all)
end

-- Circles where nothing grows.
function Wilds.keep(): { { x: number, y: number?, z: number, radius: number } }
	local room: { [string]: number } = {
		canopy_tree_a = 24, canopy_tree_b = 24, canopy_tree_c = 24, hollow_stump = 17, leaning_giant = 14, mycel_giant = 30, hill_hut = 11,
		spore_ring = 18, spore_gate = 12, root_gate = 11, observer_hide = 9, gauge_station = 11, rock_bridge = 0, isle_a = 0, isle_b = 0, isle_c = 0,
		lift_mast = 9, lift_cage = 0, lookout = 7, sinter_terrace = 21, sinter_patch_a = 3, sinter_patch_b = 3, rim_rocks_a = 4, rim_rocks_b = 4, mycel_tall_a = 6, mycel_tall_b = 6, mycel_tall_c = 6,
		rope_bridge = 0, rope_bridge_end = 7, lighthouse = 26, lighthouse_lens = 0, sea_arch = 0, sea_stack_a = 8, sea_stack_b = 10, stilt_house = 0,
		boardwalk_straight = 0, boardwalk_bend = 0, boardwalk_end = 0, bridge_long = 0, bridge_long_pylon = 0, lily_pad_a = 0, lily_pad_b = 0, water_plant = 0, boat = 0,
		landing_field = 17, shelter = 9, mast = 5, lake_platform = 16, boat_repair = 8, kite_winch = 7, core_drill = 8, paint_place = 7, cave_kit = 6, rope_workshop = 8, nest_boxes = 5, spyglass = 4, rest_tarp = 8,
		shore_ledge = 0, shore_mud = 0, shore_reeds = 0, shore_pebbles = 0, driftwood_a = 3, driftwood_b = 3, net_rack = 4, dock_gear = 0,
		 mycel_wall = 0, mycel_cluster_a = 1.5, mycel_cluster_b = 1.5,
	}
	local list = {}
	for _, quarter in Wilds.QUARTERS do
		for _, spot in (Places :: any)[quarter] do
			local radius = (room[spot.model] or 6) * (spot.scale or 1)
			if radius > 0 then
				table.insert(list, { x = spot.x, y = spot.y, z = spot.z, radius = radius })
			end
		end
	end
	return list
end

return Wilds
