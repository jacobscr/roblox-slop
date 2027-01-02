--!strict
-- What the caves of the meadow hold. Every cave has one lining of rock made for it (tools/model/caves.py, shaped after the
-- measured terrain): walls, roof, columns and what the eye finds first. Here come its lamps, the small growth at the foot of
-- the walls and in the tunnels. Places are found by rays, the same seed gives the same cave; nothing stands on a way.
-- Waterfall Grotto is built in pompom_meadow. Light budget: DistanceController.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local Kit = require(script.Parent.Kit)
local Place = require(script.Parent.Place)
local Plan = require(script.Parent.Meadow3Plan)

type Context = Kit.Context
local v3, rgb = Vector3.new, Color3.fromRGB

local Caves = {}

-- `own`: what only this cave has (tools/model/caves3.py), same origin as the lining.
-- `mouths`: where the rock frames (tools/model/cave_frames.py) close the rim of the lining, each with its lamp
-- `lamps`: range, brightness, colour of lamp_1 .. lamp_3 in world/anchors/caves.json
type Cave = { id: string, model: string, x: number, z: number, floor: number, glow: Color3, seed: number, lamps: { { any } }, own: string, mouths: { string } }
Caves.LIST = {
	{
		id = "GlowCave", model = "cave_glow", own = "cave_columns", mouths = { "south", "east" }, x = -66, z = -248, floor = 3, glow = rgb(150, 206, 190), seed = 4,
		lamps = { { 34, 1.6, rgb(196, 222, 228) }, { 20, 1.1, rgb(128, 200, 190) }, { 24, 1.1, rgb(232, 184, 128) } },
	},
	{
		id = "SporeCave", model = "cave_spore", own = "cave_fungus", mouths = { "east", "west" }, x = -220, z = -18, floor = 16, glow = rgb(184, 166, 214), seed = 8,
		lamps = { { 34, 1.5, rgb(208, 204, 210) }, { 16, 1.1, rgb(176, 162, 214) }, { 30, 1.2, rgb(236, 200, 160) } },
	},
	{
		id = "RootCellar", model = "cave_root", own = "cave_rootwall", mouths = { "east", "west" }, x = 16, z = -66, floor = -26, glow = rgb(214, 178, 122), seed = 15,
		lamps = { { 34, 1.8, rgb(255, 214, 168) }, { 28, 1.3, rgb(150, 186, 200) }, { 24, 1.2, rgb(240, 196, 150) } },
	},
	{
		id = "MoleRun", model = "cave_mole", own = "cave_amber", mouths = { "east", "river" }, x = 28, z = 216, floor = -7, glow = rgb(226, 166, 96), seed = 16,
		lamps = { { 26, 1, rgb(250, 212, 166) }, { 24, 1.6, rgb(255, 198, 138) }, { 22, 0.6, rgb(178, 196, 204) } },
	},
	{
		id = "BlueGrotto", model = "cave_blue", own = "cave_arch", mouths = { "west", "south" }, x = 244, z = -20, floor = -49, glow = rgb(140, 184, 214), seed = 23,
		lamps = { { 26, 1.6, rgb(140, 178, 222) }, { 24, 1.1, rgb(140, 196, 204) }, { 18, 1.1, rgb(168, 166, 204) } },
	},
} :: { Cave }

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

local WET, DRY = { "water_plant", "grotto_moss" }, { "grotto_shrooms_b", "mycel_cluster_a" }

-- Thick rock round both mouths, set into the terrain: the lining alone is a skin one sees through from behind.
function Caves.frames(context: Context, folder: Instance, cave: Cave)
	local name = cave.model .. "_frames"
	if not Place.has(name) then
		return
	end
	local lights = {}
	for _, mouth in cave.mouths do
		table.insert(lights, { "lamp_" .. mouth, 18, 0.9, rgb(236, 214, 190) })
	end
	local frames = Place.model(context, folder, name, CFrame.new(context.origin + v3(cave.x, cave.floor, cave.z)), {
		lit = true, lights = lights,
		tint = if cave.id == "BlueGrotto" then { stone = rgb(104, 112, 126) } else nil, -- seen between the dark rocks under the lighthouse
	})
	if cave.id ~= "BlueGrotto" then -- its frames also close the rocks under the lighthouse, seen from above
		CollectionService:AddTag(frames.model, "SP_Cave")
	end
end

function Caves.falls(context: Context, parent: Instance)
	local frames = Place.model(context, parent, "cave_falls_frames", CFrame.new(context.origin + v3(205, -24, -204)), { lit = true, tint = { stone = rgb(92, 94, 98) } })
	for _, part in frames.pieces do
		part.Material = Enum.Material.Rock -- like grotto_wall_a .. c beside it
	end
end

function Caves.build(context: Context, parent: Instance)
	local all = Kit.folder(parent, "Caves")
	local params = RaycastParams.new()
	params.FilterType, params.IgnoreWater = Enum.RaycastFilterType.Include, true
	params.FilterDescendantsInstances = { Workspace.Terrain :: Instance }
	local function ray(from: Vector3, by: Vector3): Vector3?
		local hit = Workspace:Raycast(context.origin + from, by, params)
		return hit and hit.Position - context.origin
	end
	if Place.has("cave_falls_frames") then -- the grotto behind the falls has no lining, only open backs of its rocks
		Caves.falls(context, all)
	end
	for _, cave in Caves.LIST do
		local folder = Kit.folder(all, cave.id)
		local rng = Random.new(cave.seed)
		local lining = Place.model(context, folder, cave.model, CFrame.new(context.origin + v3(cave.x, cave.floor, cave.z)), { lit = true })
		CollectionService:AddTag(lining.model, "SP_Cave") -- DistanceController hides it from above
		Caves.frames(context, folder, cave)
		for piece, part in lining.pieces do
			if piece == "glow" and cave.id == "RootCellar" then
				part.Color = rgb(255, 204, 196) -- a flame, not a lemon
			end
		end
		if Place.has(cave.own) then
			local own = Place.model(context, folder, cave.own, CFrame.new(context.origin + v3(cave.x, cave.floor, cave.z)), { lit = true, tint = { wood = rgb(196, 200, 204) } })
			CollectionService:AddTag(own.model, "SP_Cave")
			if own.pieces.resin then -- old resin lets the light through: a lamp low inside it, so it glows from within
				local resin = own.pieces.resin
				resin.Material, resin.Transparency, resin.Reflectance = Enum.Material.Glass, 0.12, 0
				local carrier = Kit.carrier(own.model, "Ember", resin.CFrame * CFrame.new(0, -resin.Size.Y * 0.2, 0))
				Kit.light(carrier, "Light", 14, 0.9, rgb(255, 158, 66))
			end
		end
		for index, lamp in cave.lamps do
			local carrier = Kit.carrier(lining.model, "Lamp", lining.anchor("lamp_" .. index))
			Kit.light(carrier, "Light", lamp[1], lamp[2], lamp[3])
		end
		local function put(name: string, x: number, y: number, z: number, front: Vector3, scale: number, _hangs: boolean)
			if not Place.has(name) then
				return
			end
			local at = CFrame.lookAt(context.origin + v3(x, y, z), context.origin + v3(x, y, z) + front)
			local placed = Place.model(context, folder, name, at, { scale = scale, lit = true, tint = { glow = cave.glow }, solid = false })
			if placed.pieces.leaves then
				placed.pieces.leaves.DoubleSided = true
			end
		end
		local eye = v3(cave.x, cave.floor + 4, cave.z)
		-- moss and small fungi in groups at the foot of the wall
		local small = if cave.id == "BlueGrotto" then WET elseif cave.id == "GlowCave" then { "grotto_moss", "grotto_shrooms_b" } else DRY
		for angle = 0, 359, 24 do
			if rng:NextNumber() < 0.35 then
				continue
			end
			local turn = math.rad(angle + rng:NextNumber(-8, 8))
			local out = v3(math.sin(turn), 0, math.cos(turn))
			local wall = ray(eye, out * 34)
			local at = wall and wall - out * rng:NextNumber(6, 7.6) -- the lining stands up to five studs in front of the terrain
			local ground = at and ray(v3(at.X, eye.Y, at.Z), v3(0, -14, 0))
			if ground and fromWay(ground.X, ground.Z, cave.floor) > 2.5 then
				local kind = small[rng:NextInteger(1, #small)]
				put(kind, ground.X, ground.Y - (if kind == "mycel_cluster_a" then 0.5 else 0.3), ground.Z, -out, rng:NextNumber(0.8, 1.15), false)
			end
		end
		-- the middle: two or three islands beside the way, stone and something growing, so the floor is not one bare sheet
		if cave.id ~= "BlueGrotto" then
			local dice = Random.new(cave.seed + 100)
			local islands: { Vector3 } = {}
			for _ = 1, 60 do
				if #islands >= 3 then
					break
				end
				local turn, far = dice:NextNumber(0, 6.28), dice:NextNumber(5, 17)
				local spot = v3(cave.x + math.sin(turn) * far, eye.Y, cave.z + math.cos(turn) * far)
				local ground = ray(spot, v3(0, -14, 0))
				local wall = ray(spot, v3(math.sin(turn), 0, math.cos(turn)) * 30)
				local crowded = false
				for _, other in islands do
					crowded = crowded or (other - spot).Magnitude < 11
				end
				if ground and wall and (wall - spot).Magnitude > 9 and not crowded and fromWay(spot.X, spot.Z, cave.floor) > 5 then
					table.insert(islands, spot)
					local front = v3(math.cos(turn), 0, math.sin(turn))
					put(if #islands % 2 == 1 then "grotto_stand_a" else "grotto_stand_b", ground.X, ground.Y - 0.5, ground.Z, front, dice:NextNumber(0.5, 0.8), false)
					for index = 1, 4 do
						local angle = turn + index * 1.5
						local side = ray(spot + v3(math.sin(angle), 0, math.cos(angle)) * dice:NextNumber(2, 3.6), v3(0, -14, 0))
						if side then
							put(if index == 1 then "boulder_small" else small[dice:NextInteger(1, #small)], side.X, side.Y - (if index == 1 then 0.25 else 0.6), side.Z, front, if index == 1 then 1.1 else dice:NextNumber(0.7, 1.05), false)
						end
					end
				end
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
						local glowing = small[rng:NextInteger(1, #small)]
						put(glowing, ground.X, ground.Y - (if glowing == "mycel_cluster_a" then 1.7 else 0.3), ground.Z, across * -side, rng:NextNumber(0.9, 1.2), false)
					end
				end
			end
		end
		task.wait()
	end
end

return Caves
