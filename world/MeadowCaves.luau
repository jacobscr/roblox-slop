--!strict
-- What the caves of the meadow hold: rock, glowing fungi and a few lights, along the walls and never on the way.
-- The places are found by rays at build time, the same seed gives the same cave. Waterfall Grotto is built in pompom_meadow.
-- Models: tools/model/quarter_falls.py (grotto_*), quarter_hill.py (mycel_*). Light budget: DistanceController.

local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)
local Place = require(script.Parent.Place)
local Plan = require(script.Parent.Meadow3Plan)

type Context = Kit.Context
local v3, rgb = Vector3.new, Color3.fromRGB

local Caves = {}

-- `walls` stand with their back to the rock in two storeys, `small` in front of and between them, `roof` hangs.
-- `feature` = what the eye finds first: model, scale, what hangs over it. Light comes from it and from the fungi; the rest stays dim.
type Cave = { id: string, x: number, z: number, floor: number, glow: Color3, seed: number, feature: { any }, walls: { string }, small: { string }, roof: { string } }
Caves.LIST = {
	{
		id = "GlowCave", x = -66, z = -248, floor = 3, glow = rgb(150, 224, 96), seed = 4, feature = { "grotto_basin", 1.1, "grotto_skylight" },
		walls = { "grotto_wall_a", "mycel_shelf_rock", "grotto_wall_c" }, small = { "grotto_shrooms_a", "mycel_cluster_a", "grotto_shrooms_b", "mycel_cluster_b", "ring_young", "grotto_moss" },
		roof = { "grotto_hang_b", "grotto_hang_a", "grotto_hang_b" },
	},
	{
		id = "SporeCave", x = -220, z = -18, floor = 16, glow = rgb(178, 128, 232), seed = 8, feature = { "mycel_tall_a", 0.72 },
		walls = { "grotto_wall_b", "grotto_wall_a", "mycel_shelf_rock", "grotto_column" }, small = { "ring_funnel", "grotto_shrooms_a", "grotto_stand_b", "ring_young", "grotto_shrooms_b", "grotto_moss" },
		roof = { "grotto_hang_b", "grotto_hang_a", "grotto_hang_b" },
	},
	{
		id = "RootCellar", x = 16, z = -66, floor = -26, glow = rgb(92, 206, 190), seed = 15, feature = { "mycel_tall_b", 0.5 },
		walls = { "grotto_wall_c", "grotto_wall_a" }, small = { "grotto_shrooms_b", "crate_case", "grotto_shrooms_a", "fuel_drum", "grotto_moss", "grotto_stand_b" },
		roof = { "grotto_hang_b", "grotto_hang_a", "grotto_hang_b" },
	},
	{
		id = "MoleRun", x = 28, z = 216, floor = -7, glow = rgb(240, 172, 84), seed = 16, feature = { "mycel_tall_c", 0.62 },
		walls = { "grotto_wall_a", "grotto_wall_b" }, small = { "grotto_shrooms_a", "ring_young", "grotto_moss", "grotto_shrooms_b" },
		roof = { "grotto_hang_b", "grotto_hang_a", "grotto_hang_b" },
	},
	{
		id = "BlueGrotto", x = 244, z = -20, floor = -49, glow = rgb(96, 168, 240), seed = 23, feature = { "mycel_tall_b", 0.42 },
		walls = { "grotto_wall_c", "grotto_wall_b" }, small = { "water_plant", "grotto_shrooms_a", "grotto_moss", "water_plant", "grotto_stand_b" },
		roof = { "grotto_hang_b", "grotto_hang_a", "grotto_hang_b" },
	},
} :: { Cave }

local BLOCKS = 4.5 -- studs between the middle of a way and whatever one can run into
local SOFT: { [string]: boolean } = { grotto_moss = true, grotto_shrooms_b = true, mycel_cluster_a = true, mycel_cluster_b = true, water_plant = true, ring_young = true }
local DEPTH: { [string]: number } = { grotto_wall_a = 4, grotto_wall_b = 3.6, grotto_wall_c = 3.2, mycel_shelf_rock = 4.4, grotto_column = 5 }

-- Distance from the nearest way through the caves.
local function fromWay(x: number, z: number, y: number): number
	local best = 99
	for _, way in Plan.UNDER_PATHS do
		for index = 1, #way.points - 1 do
			local a, b = way.points[index], way.points[index + 1]
			local flat = (b - a) * v3(1, 0, 1)
			local t = math.clamp((v3(x, 0, z) - a * v3(1, 0, 1)):Dot(flat) / flat:Dot(flat), 0, 1)
			local at = a:Lerp(b, t)
			if math.abs(at.Y - y) < 9 then
				best = math.min(best, ((at - v3(x, 0, z)) * v3(1, 0, 1)).Magnitude)
			end
		end
	end
	for _, lift in Plan.LIFTS do
		if math.abs(lift.from.Y - y) < 9 then
			best = math.min(best, ((lift.from - v3(x, 0, z)) * v3(1, 0, 1)).Magnitude - 4)
		end
	end
	return best
end

function Caves.build(context: Context, parent: Instance)
	if not Place.has("grotto_wall_a") then
		return
	end
	local all = Kit.folder(parent, "Caves")
	local params = RaycastParams.new()
	params.FilterType, params.IgnoreWater = Enum.RaycastFilterType.Include, true
	params.FilterDescendantsInstances = { Workspace.Terrain :: Instance }
	local function ray(from: Vector3, by: Vector3): Vector3?
		local hit = Workspace:Raycast(context.origin + from, by, params)
		return hit and hit.Position - context.origin
	end
	for _, cave in Caves.LIST do
		local folder = Kit.folder(all, cave.id)
		local rng = Random.new(cave.seed)
		local lights = 0
		local function put(name: string, x: number, y: number, z: number, front: Vector3, scale: number, hangs: boolean, lean: number?): any
			if not Place.has(name) then
				return nil
			end
			local glows = name == "grotto_shrooms_a" and lights < 5
			if glows then
				lights += 1
			end
			local at = CFrame.lookAt(context.origin + v3(x, y, z), context.origin + v3(x, y, z) + front) * CFrame.Angles(-(lean or 0), 0, 0)
			local placed = Place.model(context, folder, name, at, {
				scale = scale, lit = true, tint = { glow = cave.glow }, solid = not SOFT[name] and not hangs and not lean,
				lights = if glows then { { "light", 17, 1.5, cave.glow:Lerp(rgb(255, 255, 255), 0.5) } } else nil,
			})
			for piece, part in placed.pieces do
				if piece == "leaves" then
					part.DoubleSided = true
				elseif piece == "water" then
					part.Transparency, part.DoubleSided, part.CastShadow = 0.3, true, false
				end
			end
			return placed
		end
		local eye = v3(cave.x, cave.floor + 4, cave.z)
		local roof = ray(eye, v3(0, 50, 0))
		local tallEnough = roof ~= nil and roof.Y - cave.floor > 18 -- room for a second storey
		-- the feature: where there is most room beside the way
		local room, spot = 0, nil :: Vector3?
		for x = cave.x - 20, cave.x + 20, 2 do
			for z = cave.z - 20, cave.z + 20, 2 do
				local ground = ray(v3(x, eye.Y, z), v3(0, -14, 0))
				if ground then
					local free = fromWay(x, z, cave.floor) - 3
					for turn = 0, 7 do
						local wall = ray(v3(x, eye.Y, z), v3(math.sin(turn * math.pi / 4), 0, math.cos(turn * math.pi / 4)) * 24)
						free = math.min(free, if wall then ((wall - v3(x, 0, z)) * v3(1, 0, 1)).Magnitude else 24)
					end
					if free > room then
						room, spot = free, ground
					end
				end
			end
		end
		if spot then
			local to = (v3(cave.x, 0, cave.z) - spot) * v3(1, 0, 1)
			local front = if to.Magnitude > 1 then to.Unit else v3(0, 0, 1)
			put(cave.feature[1], spot.X, spot.Y - 0.5, spot.Z, front, cave.feature[2], false)
			local top = ray(spot + v3(0, 4, 0), v3(0, 50, 0))
			if cave.feature[3] and top then
				put(cave.feature[3], spot.X, top.Y + 0.6, spot.Z, front, 1, true)
			end
			local lamp = Kit.carrier(folder, "Feature", CFrame.new(context.origin + spot + v3(0, if top then math.min(top.Y - spot.Y - 1, 24) else 16, 0)))
			local light = Instance.new("SpotLight")
			light.Face, light.Angle, light.Range, light.Brightness, light.Shadows = Enum.NormalId.Bottom, 95, 34, 2.6, false
			light.Color, light.Parent = cave.glow:Lerp(rgb(255, 255, 255), 0.6), lamp
			for index = 1, 5 do -- moss and small fungi round its foot
				local turn = index * 1.257 + cave.seed
				local at = spot + v3(math.sin(turn), 0, math.cos(turn)) * 7.5
				local ground = ray(v3(at.X, eye.Y, at.Z), v3(0, -14, 0))
				if ground and fromWay(at.X, at.Z, cave.floor) > 3 then
					put(if index % 2 == 0 then "grotto_moss" else "grotto_shrooms_b", ground.X, ground.Y - 0.2, ground.Z, at - spot, rng:NextNumber(0.8, 1.2), false)
				end
			end
		end
		-- the hall: a wall piece every 30 degrees, small things between
		local number = 0
		for angle = 0, 359, 15 do
			number += 1
			local turn = math.rad(angle + rng:NextNumber(-5, 5))
			local out = v3(math.sin(turn), 0, math.cos(turn))
			local wall = ray(eye, out * 34)
			if wall == nil then
				continue -- a door
			end
			local big = number % 2 == 1
			local list = if big then cave.walls else cave.small
			local name = list[(number // 2) % #list + 1]
			local scale = rng:NextNumber(0.9, 1.25)
			local at = wall - out * ((DEPTH[name] or 2.2) * scale - 1.2)
			local ground = ray(v3(at.X, eye.Y, at.Z), v3(0, -14, 0))
			if ground and fromWay(at.X, at.Z, cave.floor) > (if big then 8 elseif SOFT[name] then 2.5 else BLOCKS) then
				put(name, at.X, ground.Y - 0.3, at.Z, -out, scale, false)
			end
			-- the second storey leans in over the first
			if big and tallEnough then
				local high = ray(eye + v3(0, 10, 0), out * 34)
				if high then
					local size = rng:NextNumber(1, 1.25)
					local name2 = cave.walls[(number // 2 + 1) % #cave.walls + 1]
					if name2 ~= "grotto_column" then
						local seat = high - out * ((DEPTH[name2] or 3) * size - 2.6)
						put(name2, seat.X, cave.floor + 11, seat.Z, -out, size, false, 0.2)
					end
				end
			end
			-- at the foot of the wall pieces something that glows
			if big then
				local side = at - out * rng:NextNumber(3.5, 5) + v3(out.Z, 0, -out.X) * rng:NextNumber(-3, 3)
				local below = ray(v3(side.X, eye.Y, side.Z), v3(0, -14, 0))
				local low = cave.small[rng:NextInteger(1, #cave.small)]
				if below and fromWay(side.X, side.Z, cave.floor) > (if SOFT[low] then 2.5 else BLOCKS) then
					put(low, side.X, below.Y - 0.2, side.Z, -out, rng:NextNumber(0.8, 1.1), false)
				end
			end
		end
		for index = 1, 10 do
			local turn, far = index * 2.4, 4 + index * 1.4
			local x, z = cave.x + math.sin(turn) * far, cave.z + math.cos(turn) * far
			local top = ray(v3(x, eye.Y, z), v3(0, 40, 0))
			if top then
				put(cave.roof[index % #cave.roof + 1], x, top.Y + 0.4, z, v3(math.cos(index), 0, math.sin(index)), rng:NextNumber(0.85, 1.2), true)
			end
		end
		-- the tunnels: a patch of fungi every 11 studs, left and right in turn
		for _, way in Plan.UNDER_PATHS do
			if way.name ~= cave.id then
				continue
			end
			local since, side = 0, 1
			for index = 1, #way.points - 1 do
				local a, b = way.points[index], way.points[index + 1]
				local along = (b - a) * v3(1, 0, 1)
				local across = v3(along.Z, 0, -along.X).Unit
				for step = 0, along.Magnitude, 2 do
					since += 2
					local at = a:Lerp(b, step / along.Magnitude) + v3(0, 3.5, 0)
					if since < 11 or ((at - eye) * v3(1, 0, 1)).Magnitude < 24 or ray(at, v3(0, 24, 0)) == nil then
						continue
					end
					local wall = ray(at, across * side * 12)
					local foot = wall and wall - across * side * 1.1
					local ground = foot and ray(foot + v3(0, 1, 0), v3(0, -12, 0))
					if ground then
						since, side = 0, -side
						local rock = cave.walls[rng:NextInteger(1, #cave.walls)]
						if wall and rock ~= "grotto_column" and ((wall - at) * v3(1, 0, 1)).Magnitude > 5 then -- a thin face of rock behind them
							put(rock, wall.X, ground.Y - 1, wall.Z, across * -side, rng:NextNumber(0.6, 0.75), false, 0.12)
						end
						local glowing = if lights < 4 and rng:NextNumber() < 0.4 then "grotto_shrooms_a" else ({ "grotto_shrooms_b", "grotto_moss", "grotto_shrooms_b", "mycel_cluster_a" })[rng:NextInteger(1, 4)]
						put(glowing, ground.X, ground.Y - 0.2, ground.Z, across * -side, rng:NextNumber(0.9, 1.2), false)
					end
				end
			end
		end
		local air = Kit.carrier(folder, "Air", CFrame.new(context.origin + v3(cave.x, cave.floor + 9, cave.z)))
		Kit.light(air, "Light", 56, if cave.id == "RootCellar" then 2 else 1.1, rgb(150, 166, 182))
		task.wait()
	end
end

return Caves
