--!strict
-- Grass, flowers, ferns, moss and creepers on the ground around the camera (Logic/GroundCover says what grows where).
-- Runs on sites whose folder in Workspace.World has the attribute GroundCover = true (origin: attribute Origin). The
-- plants are clones of the MeshParts in ReplicatedStorage.StarPals.Assets.GroundCover, one per kind, pivot on the
-- ground; the tall cover of the catch grounds (Logic/Cover, folders tagged CatchGround) grows the same way; without them nothing happens. Pooled, never resized, moved with one BulkMoveTo per frame. Client only.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.StarPals.Shared
local Grounds = require(Shared.Config.Grounds)
local Cover = require(Shared.Logic.Cover)
local GroundCover = require(Shared.Logic.GroundCover)
local GroundMap = require(Shared.Logic.GroundMap)

local Fx = require(script.Parent.Parent.Util.Fx)
local Cost = require(script.Parent.Parent.Util.Cost)
local Motion = require(script.Parent.Parent.Util.Motion)

-- Numbers ----------------------------------------------------------------------

-- limit = plants at the same time; near, middle, far = radius of the rings in studs; sway = plants that move in the wind
type Level = { limit: number, near: number, middle: number, far: number, sway: number }
local LEVELS: { Level } = {
	{ limit = 300, near = 26, middle = 52, far = 100, sway = 0 }, -- graphics 1..3
	{ limit = 800, near = 40, middle = 80, far = 160, sway = 60 }, -- 4..7
	{ limit = 1700, near = 58, middle = 112, far = 230, sway = 110 }, -- 8 and more
}
local LOW_LEVEL, MID_LEVEL = 3, 7

local SITE_RADIUS = 420 -- farther from the origin of the site nothing grows
local SCAN_SECONDS = 0.25
local PLATE_RADIUS, OVERHEAD = 5.4, 5
local MARGIN = 9 -- studs a cell keeps its ring on the way out
local REACH_MIN, REACH_MAX, REACH_STEP = 0.5, 1.2, 0.03 -- the rings shrink and grow to fit the limit

local BUDGET = 0.0005 -- seconds per frame for rays and new plants
local MAX_RAYS = 40 -- per frame
local MAX_CLONES = 12 -- per frame
local RETRY_SECONDS = 1 -- the terrain of a cell is not here yet
local CHECK_EVERY = 2 -- frames; a standing cell is looked at again, a rock may have streamed in

local RISE_SECONDS = 0.5
local MAX_MOVING = 120 -- growing or sinking at the same time; the others appear at once
local SETTLE_SECONDS = 1.5 -- after the arrival nothing grows, it is there

local SWAY_RADIUS, SWAY_FADE = 32, 10
local SWAY_STEP = 1 / 20
local PUSH_RADIUS, PUSH = 4.5, math.rad(26) -- the tall cover leans away from the player who walks through it

local SLOW_FRAME, FAST_FRAME = 1 / 35, 1 / 45
local STEP_DOWN_SECONDS, STEP_UP_SECONDS = 8, 10

local RAY_TOP, RAY_LENGTH = 360, 640 -- from above, so that every client finds the same ground
local MAX_LAYERS = 4 -- things one can walk through, above the ground
local EYE_HEIGHT = 12 -- the camera is normally this high; above that the rings get smaller
local CAMERA_RAY = 400
local MAX_MISSES = 4
local PARKED_Y = -300 -- above FallenPartsDestroyHeight
local FORGET_SECONDS = 30

local RUSTLE, RUSTLE_SPEED = math.rad(13), 26 -- how far tall cover shakes, radians per second of the shaking
local MAX_RUSTLE = 12 -- plants in one go
local OPEN_RADIUS, OPEN_LANE, OPEN_LENGTH = 7, 3.2, 15 -- the cover lies down around a caught alien and on the line to the camera, or nobody sees it
local OPEN_BEHIND = 2.6 -- behind it the cover stays up: that is where it looks out of
local OPEN_LEAN, OPEN_SECONDS, OPEN_AGAIN = math.rad(74), 0.35, 0.4
local WIND_AXIS = Vector3.new(0.6, 0, -0.8) -- across the wind of GroundCover.wind

-- State ------------------------------------------------------------------------

type Source = { part: MeshPart, pivot: CFrame, second: MeshPart? }
type Plant = {
	part: MeshPart,
	second: MeshPart?, -- what has another material: cushions on stones, glowing caps
	toSecond: CFrame, -- from the middle of the part to the middle of the second
	deep: number?, -- water over its ground
	pool: string,
	kind: GroundCover.Kind,
	toPart: CFrame, -- from the pivot on the ground to the middle of the part
	height: number,
	parked: CFrame,
	rest: CFrame, -- pivot while it stands
	frame: CFrame, -- of the part, as of the next flush
	dirty: boolean,
	lift: number, -- 0 = under the ground, 1 = there
	goal: number,
	moving: boolean,
}
type Cell = {
	key: number,
	x: number,
	z: number,
	ring: number,
	distance: number,
	plan: GroundCover.Plan?,
	tried: number, -- items that have their answer
	plants: { [number]: Plant },
	grounds: { [number]: GroundCover.Ground }, -- by clump: what its middle stands on
	centers: { [number]: Vector3 },
	look: number, -- ring whose models the tall cover shows
	waitUntil: number,
}
type Found = { kind: string, size: number?, position: Vector3, normal: Vector3, deep: number? }

local GroundCoverController = {}

local started = false
local clock = 0
local frame = 0
local nextScan = 0
local frameTime = 1 / 60

local site: Instance? = nil
local origin = Vector3.zero
local since = 0 -- clock of the arrival
local leftAt = 0
local viewer = Vector3.zero -- the camera
local clearance = 0
local misses = 0

local level = LEVELS[1]
local stepsDown = 0
local steppedAt = 0
local patience = STEP_UP_SECONDS
local reach = 1

local folder: Folder? = nil
local sources: { [string]: Source } = {}
local hasSources = false
local pools: { [string]: { Plant } } = {}
local created = 0
local shown = 0

local cells: { [number]: Cell } = {}
local standing: { Cell } = {} -- nearest first, as of the last scan
local queue: { Cell } = {}
local queueAt = 1
local checkAt = 1
local around: { Vector3 } = {}
local aroundRadius = -1
local spots: { GroundCover.Spot } = {}
local plates: { Vector3 } = {} -- launchers, wider than their colliders
local areas: { Cover.Area } = {}
local areaCount = 0

local moving: { Plant } = {}
local swaying: { Plant } = {}
local nextSway = 0

-- Cover that something rummages in, set off by TraceController.
type Rustle = { plant: Plant, rest: CFrame, axis: Vector3, strength: number, began: number, ends: number }
local rustling: { Rustle } = {}

-- Cover that lies down during a catch. amount eases to goal; at 0 everything stands again.
type Bent = { rest: CFrame, axis: Vector3, lean: number }
local bent: { [Plant]: Bent } = {}
local opening: { at: Vector3, amount: number, goal: number, lookAt: number }? = nil

local dirty: { Plant } = {}
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}

local rays, clones = 0, 0 -- in this frame

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Include
groundParams.IgnoreWater = false
local bedParams = RaycastParams.new()
bedParams.FilterType = Enum.RaycastFilterType.Include
bedParams.IgnoreWater = true

-- Plants -------------------------------------------------------------------------

-- At most one entry per part and frame, the last one counts.
local function move(plant: Plant, to: CFrame)
	plant.frame = to
	if not plant.dirty then
		plant.dirty = true
		table.insert(dirty, plant)
	end
end

local function flush()
	if #dirty == 0 then
		return
	end
	for index, plant in dirty do
		table.insert(moveParts, plant.part)
		table.insert(moveFrames, plant.frame)
		if plant.second then
			table.insert(moveParts, plant.second)
			table.insert(moveFrames, plant.frame * plant.toSecond)
		end
		plant.dirty = false
	end
	Workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
	table.clear(dirty)
	table.clear(moveParts)
	table.clear(moveFrames)
end

local function findSources()
	if hasSources then
		return
	end
	local starPals = ReplicatedStorage:FindFirstChild("StarPals")
	local assets = starPals and starPals:FindFirstChild("Assets")
	local models = assets and assets:FindFirstChild("GroundCover")
	if models == nil then
		return
	end
	for _, kinds in { GroundCover.KINDS, Cover.KINDS } do
		for name in kinds do
			local part = models:FindFirstChild(name) or models:FindFirstChild(name .. "_leaves")
			if part and part:IsA("MeshPart") then
				local second = models:FindFirstChild(name .. "_second")
				sources[name] = { part = part, pivot = part.PivotOffset, second = if second and second:IsA("MeshPart") then second else nil }
				hasSources = true
			end
		end
	end
end

local function plantFolder(): Folder
	local existing = folder
	if existing then
		return existing
	end
	local new = Instance.new("Folder")
	new.Name = "GroundCover"
	new.Parent = Fx.folder()
	folder = new
	return new
end

local function newPlant(name: string, size: number, pool: string): Plant
	local source = sources[name]
	local kind = GroundCover.KINDS[name] or Cover.KINDS[name]
	local scale = kind.sizes[size]
	local parked = CFrame.new(origin.X + created % 32 * 8, PARKED_Y, origin.Z + created // 32 * 8)
	local function clone(from: MeshPart): MeshPart
		local part = from:Clone()
		part.Name = name
		part.Size = from.Size * scale
		part.PivotOffset = CFrame.new(from.PivotOffset.Position * scale) * from.PivotOffset.Rotation
		part.Anchored = true
		part.CanCollide = false
		part.CanTouch = false
		part.CanQuery = false
		part.CastShadow = false
		part.CFrame = parked
		part.Parent = plantFolder()
		return part
	end
	local part = clone(source.part)
	part.CanCollide = kind.solid == true
	local second = if source.second then clone(source.second) else nil
	created += 1
	clones += 1
	return {
		part = part,
		second = second,
		toSecond = if second then part.PivotOffset * second.PivotOffset:Inverse() else CFrame.identity,
		deep = nil,
		pool = pool,
		kind = kind,
		toPart = part.PivotOffset:Inverse(),
		height = part.Size.Y,
		parked = parked,
		rest = parked,
		frame = parked,
		dirty = false,
		lift = 0,
		goal = 0,
		moving = false,
	}
end

local function takePlant(name: string, size: number): Plant
	local pool = `{name} {size}`
	local ready = pools[pool]
	local plant = if ready then table.remove(ready) else nil
	if plant == nil and created >= level.limit * 1.3 then
		-- Enough parts exist: another size of the same kind is as good.
		for other = 1, 4 do
			local spare = pools[`{name} {other}`]
			plant = if spare then table.remove(spare) else nil
			if plant then
				break
			end
		end
	end
	return plant or newPlant(name, size, pool)
end

local function park(plant: Plant)
	plant.lift, plant.goal = 0, 0
	move(plant, plant.parked)
	local pool = pools[plant.pool]
	if pool == nil then
		pool = {}
		pools[plant.pool] = pool
	end
	table.insert(pool, plant)
end

local function setMoving(plant: Plant): boolean
	if not plant.moving then
		if #moving >= MAX_MOVING then
			return false
		end
		plant.moving = true
		table.insert(moving, plant)
	end
	return true
end

local function release(cell: Cell, index: number, quick: boolean)
	local plant = cell.plants[index]
	if plant == nil then
		return
	end
	cell.plants[index] = nil
	shown -= 1
	plant.goal = 0
	-- While it is in the list, updateMoving parks it.
	if quick and plant.moving then
		plant.lift = 0
	elseif quick or not setMoving(plant) then
		park(plant)
	end
end

local function place(cell: Cell, index: number, found: Found)
	local item = (cell.plan :: GroundCover.Plan).items[index]
	local plant = takePlant(found.kind, found.size or item.size)
	plant.rest = GroundCover.stand(found.position, found.normal, item.yaw, plant.kind.lean)
	plant.goal = 1
	plant.deep = found.deep
	cell.plants[index] = plant
	shown += 1
	if clock - since > SETTLE_SECONDS and not Motion.isReduced() and setMoving(plant) then
		plant.lift = 0
		move(plant, plant.rest * CFrame.new(0, -plant.height, 0) * plant.toPart)
	else
		plant.lift = 1
		move(plant, plant.rest * plant.toPart)
	end
end

local function updateMoving(step: number)
	for index = #moving, 1, -1 do
		local plant = moving[index]
		local growing = plant.goal == 1
		plant.lift = math.clamp(plant.lift + (if growing then step else -step) / RISE_SECONDS, 0, 1)
		local done = plant.lift == plant.goal
		if done then
			plant.moving = false
			moving[index] = moving[#moving]
			moving[#moving] = nil
		end
		if done and not growing then
			park(plant)
		else
			move(plant, plant.rest * CFrame.new(0, -GroundCover.depth(plant.lift) * plant.height, 0) * plant.toPart)
		end
	end
end

-- Ground ---------------------------------------------------------------------------

-- Looks down at a place of the site. nil = nothing there yet. Solid things count as rock: covered.
local function probe(x: number, z: number, top: number?): (GroundCover.Ground?, Vector3, Vector3)
	local from = Vector3.new(origin.X + x, top or origin.Y + RAY_TOP, origin.Z + z)
	local left = RAY_LENGTH
	for _ = 1, MAX_LAYERS do
		rays += 1
		local hit = Workspace:Raycast(from, Vector3.new(0, -left, 0), groundParams)
		if hit == nil then
			return nil, from, Vector3.yAxis
		end
		local instance = hit.Instance
		if instance:IsA("Terrain") then
			return GroundCover.ground(hit.Material.Name, hit.Normal.Y), hit.Position, hit.Normal
		end
		if instance:IsA("BasePart") and instance.CanCollide then
			break
		end
		-- a zone, a flag, leaves: look again from just below its skin
		from = hit.Position - Vector3.new(0, 0.1, 0)
		left -= hit.Distance + 0.1
		if left <= 0 then
			break
		end
	end
	return "rock", from, Vector3.xAxis
end

-- Tall cover grows neither through a jetty or a deck just above the ground nor through the plate of a launcher.
local function covered(position: Vector3, surface: number): boolean
	for _, plate in plates do
		local away = position - plate
		if away.X * away.X + away.Z * away.Z < PLATE_RADIUS * PLATE_RADIUS and math.abs(away.Y) < 6 then
			return true
		end
	end
	rays += 1
	local hit = Workspace:Raycast(Vector3.new(position.X, surface + OVERHEAD, position.Z), Vector3.new(0, 0.3 - OVERHEAD, 0), groundParams)
	return hit ~= nil and hit.Instance:IsA("BasePart") and not hit.Instance:IsA("Terrain") and hit.Instance.CanCollide
end

-- The same for a clump of the tall cover. Reeds stand on the bed, not on the water.
local function evaluateCover(cell: Cell, item: GroundCover.Item, clump: GroundCover.Clump, cover: string): (boolean, Found?)
	local ground, position, normal = probe(clump.x, clump.z, clump.top)
	if ground == nil then
		return false, nil
	end
	local deep, surface = 0, position.Y
	if ground == "water" then
		rays += 1
		local bed = Workspace:Raycast(position, Vector3.new(0, -12, 0), bedParams)
		if bed == nil then
			return true, nil
		end
		deep = position.Y - bed.Position.Y
		position, normal = bed.Position, bed.Normal
	end
	if not Cover.stands(cover, ground, normal.Y, deep) or covered(position, surface) then
		return true, nil
	end
	local kind, size = Cover.look(cover, item, cell.look, deep)
	if sources[kind] == nil then
		return true, nil
	end
	return true, { kind = kind, size = size, position = position, normal = normal, deep = deep }
end

-- What stands at item `index`: a plant, or nothing. false = the ground is not here yet.
local function evaluate(cell: Cell, index: number): (boolean, Found?)
	local plan = cell.plan :: GroundCover.Plan
	local item = plan.items[index]
	local clump = plan.clumps[item.clump]
	if clump.cover then
		return evaluateCover(cell, item, clump, clump.cover)
	end
	local x: number, z: number
	local ground: GroundCover.Ground?, position: Vector3, normal: Vector3
	if item.lead then
		x, z = clump.x, clump.z
		ground, position, normal = probe(x, z)
		if ground and GroundCover.blocked(ground) then
			local other, place2, normal2 = probe(clump.x2, clump.z2)
			if other and GroundCover.carries(other) then
				x, z, ground, position, normal = clump.x2, clump.z2, other, place2, normal2
			end
		end
		if ground == nil then
			return false, nil
		end
		cell.grounds[item.clump] = ground
		cell.centers[item.clump] = Vector3.new(x, 0, z)
	else
		if not GroundCover.carries(cell.grounds[item.clump]) then
			return true, nil
		end
		local center = cell.centers[item.clump]
		x, z = center.X + item.dx, center.Z + item.dz
		ground, position, normal = probe(x, z)
		if ground and GroundCover.blocked(ground) then
			-- pressed against the rock instead of inside it
			x, z = center.X + item.dx / 2, center.Z + item.dz / 2
			ground, position, normal = probe(x, z)
		end
		if ground == nil then
			return false, nil
		end
	end
	-- A solid part has the normal (1, 0, 0), so no creeper grows on it.
	if ground == "rock" and normal.Y < GroundCover.GENTLE then
		return true, nil
	end
	local spot = GroundCover.atSpot(spots, x, z)
	if spot == "ring" then
		return true, nil
	end
	local kind = GroundCover.kind(clump, item, ground :: GroundCover.Ground, cell.grounds[item.clump], spot == "inside")
	if kind == nil or sources[kind] == nil then
		return true, nil
	end
	return true, { kind = kind, position = position, normal = normal }
end

local function wantedItems(cell: Cell): number
	local plan = cell.plan
	return if plan and cell.ring > 0 then plan.counts[cell.ring] else 0
end

-- Cells ------------------------------------------------------------------------------

-- The cell came closer or went away: its tall cover changes between the real models and the coarse ones, at the same places.
local function relook(cell: Cell)
	local plan = cell.plan :: GroundCover.Plan
	cell.look = cell.ring
	for index, plant in cell.plants do
		local item = plan.items[index]
		local cover = plan.clumps[item.clump].cover
		if cover == nil or plant.goal == 0 then
			continue
		end
		local kind, size = Cover.look(cover, item, cell.look, plant.deep)
		if plant.pool == `{kind} {size}` or sources[kind] == nil then
			continue
		end
		local new = takePlant(kind, size)
		new.rest, new.goal, new.lift, new.deep = plant.rest, 1, 1, plant.deep
		move(new, new.rest * new.toPart)
		cell.plants[index] = new
		if plant.moving then
			plant.lift, plant.goal = 0, 0
		else
			park(plant)
		end
	end
end

-- Plants a cell as far as the budget of this frame goes. true = nothing left to do for now.
local function work(cell: Cell, deadline: number): boolean
	if cells[cell.key] ~= cell or clock < cell.waitUntil then
		return true
	end
	if cell.plan == nil then
		local small = if site and site:GetAttribute("SmallPlants") == false then GroundCover.bare() else GroundCover.plan(cell.x, cell.z)
		cell.plan = Cover.extend(small, cell.x, cell.z, areas, spots)
		cell.look = cell.ring
	elseif cell.look ~= cell.ring then
		if clones >= MAX_CLONES or os.clock() > deadline then
			return false
		end
		relook(cell)
	end
	while cell.tried < wantedItems(cell) do
		if rays >= MAX_RAYS or clones >= MAX_CLONES or os.clock() > deadline then
			return false
		end
		if shown >= level.limit then
			return true
		end
		local index = cell.tried + 1
		local known, found = evaluate(cell, index)
		if not known then
			cell.waitUntil = clock + RETRY_SECONDS
			return true
		end
		cell.tried = index
		if found then
			place(cell, index, found)
		end
	end
	return true
end

-- Looks again at a cell that stands: streamed rocks push plants away, streamed ground moves them.
local function check(cell: Cell)
	if cells[cell.key] ~= cell then
		return
	end
	for index = 1, cell.tried do
		local known, found = evaluate(cell, index)
		if not known then
			return -- the terrain went away; keep everything as it is
		end
		local plant = cell.plants[index]
		if plant and found and plant.part.Name == found.kind and (plant.rest.Position - found.position).Magnitude < 0.3 then
			continue
		end
		if plant then
			release(cell, index, false)
		end
		if found and shown < level.limit then
			place(cell, index, found)
		end
	end
end

local function shrink(cell: Cell, ring: number, quick: boolean)
	cell.ring = ring
	local keep = wantedItems(cell)
	for index = cell.tried, keep + 1, -1 do
		release(cell, index, quick)
	end
	cell.tried = math.min(cell.tried, keep)
end

local function clearAll()
	for _, cell in cells do
		shrink(cell, 0, true)
	end
	updateMoving(RISE_SECONDS) -- parks what was still sinking
	table.clear(cells)
	table.clear(standing)
	table.clear(queue)
	table.clear(swaying)
	queueAt, checkAt = 1, 1
	reach = 1
end

-- Forgets the parts after a while in space.
local function destroyAll()
	if folder then
		folder:Destroy()
		folder = nil
	end
	table.clear(pools)
	table.clear(moving)
	table.clear(dirty)
	created, shown = 0, 0
end

-- Scan ---------------------------------------------------------------------------------

local function readQuality()
	if clock - steppedAt > STEP_DOWN_SECONDS and frameTime > SLOW_FRAME and stepsDown < 2 then
		-- Every new try takes longer, so a weak device does not swing between two levels.
		stepsDown += 1
		steppedAt = clock
		patience *= 2
	elseif stepsDown > 0 and clock - steppedAt > patience and frameTime < FAST_FRAME then
		stepsDown -= 1
		steppedAt = clock
	end
	local good, saved = pcall(function(): number
		return UserSettings():GetService("UserGameSettings").SavedQualityLevel.Value
	end)
	local wish: number
	if not good or saved < 1 then -- "Automatic" does not tell its level
		wish = if UserInputService.TouchEnabled and not UserInputService.MouseEnabled then 2 else 3
	else
		wish = if saved <= LOW_LEVEL then 1 elseif saved <= MID_LEVEL then 2 else 3
	end
	local test = if RunService:IsStudio() then workspace:GetAttribute("TestDetail") else nil -- tools/playtest/perf.luau
	level = LEVELS[if type(test) == "number" then test else math.max(1, wish - stepsDown)]
end

local function findSite(): (Instance?, Vector3)
	local world = Workspace:FindFirstChild("World")
	local best: Instance? = nil
	local bestOrigin, bestDistance = Vector3.zero, SITE_RADIUS
	for _, child in if world then world:GetChildren() else {} do
		if child:GetAttribute("GroundCover") ~= true then
			continue
		end
		local value = child:GetAttribute("Origin")
		local at = if typeof(value) == "Vector3" then value else Vector3.zero
		local distance = ((viewer - at) * Vector3.new(1, 0, 1)).Magnitude
		if distance < bestDistance then
			best, bestOrigin, bestDistance = child, at, distance
		end
	end
	return best, bestOrigin
end

local function findSpots(here: Instance)
	table.clear(plates)
	for _, tagged in CollectionService:GetTagged("LaunchFlower") do
		if tagged:IsA("PVInstance") and tagged:IsDescendantOf(here) then
			table.insert(plates, tagged:GetPivot().Position)
		end
	end
	table.clear(spots)
	for _, tagged in CollectionService:GetTagged("CatchSpot") do
		if not tagged:IsDescendantOf(here) then
			continue
		end
		local zone = if tagged:IsA("BasePart") then tagged else tagged:FindFirstChild("Zone")
		local radius = tagged:GetAttribute("Radius") or (zone and zone:GetAttribute("Radius"))
		if zone and zone:IsA("BasePart") and type(radius) == "number" then
			local at = zone.Position - origin
			table.insert(spots, { x = at.X, z = at.Z, radius = radius })
		end
	end
end

-- The tall cover grows where the folders of the catch grounds say, the same line the server asks.
local function findAreas(here: Instance): boolean
	local found: { Instance } = {}
	for _, tagged in CollectionService:GetTagged("CatchGround") do
		local style = tagged:GetAttribute("Cover")
		if type(style) == "string" and Cover.STYLES[style] and tagged:IsDescendantOf(here) then
			table.insert(found, tagged)
		end
	end
	if #found == areaCount then
		return false -- they never change while one plays
	end
	areaCount = #found
	table.clear(areas)
	for _, tagged in found do
		local outline, cover = tagged:GetAttribute("Outline"), tagged:GetAttribute("Cover") :: string
		if type(outline) ~= "string" then
			continue
		end
		local points = GroundMap.parse(outline)
		if points then
			for index, point in points do
				points[index] = point - Vector2.new(origin.X, origin.Z)
			end
			local top = tagged:GetAttribute("MaxY")
			local height = if type(top) == "number" then top + Grounds.headroom else 0
			table.insert(areas, { cover = cover, ground = GroundMap.ground(tagged.Name, "", "", points, 0, height) })
		end
	end
	return true
end

-- How high the camera is above the ground. Over nothing it flies.
local function measureClearance()
	local hit = Workspace:Raycast(viewer, Vector3.new(0, -CAMERA_RAY, 0), groundParams)
	if hit then
		misses = 0
		clearance = math.max(0, hit.Distance - EYE_HEIGHT)
	else
		misses += 1
		if misses >= MAX_MISSES then
			clearance = CAMERA_RAY
		end
	end
end

local function updateCells()
	if shown >= level.limit then
		reach = math.max(REACH_MIN, reach - REACH_STEP)
	elseif shown < level.limit * 0.82 and queueAt > #queue then
		reach = math.min(REACH_MAX, reach + REACH_STEP)
	end
	-- The rings are a ball around the camera, cut by the ground.
	local function onGround(radius: number): number
		return math.sqrt(math.max(0, (radius * reach) ^ 2 - clearance * clearance))
	end
	local near, middle, far = onGround(level.near), onGround(level.middle), onGround(level.far)
	local size = GroundCover.CELL
	local wanted = level.far * REACH_MAX
	if wanted ~= aroundRadius then
		aroundRadius = wanted
		around = GroundCover.around(wanted)
	end

	local eyeX, eyeZ = viewer.X - origin.X, viewer.Z - origin.Z
	local function distanceTo(x: number, z: number): number
		local dx, dz = (x + 0.5) * size - eyeX, (z + 0.5) * size - eyeZ
		return math.sqrt(dx * dx + dz * dz)
	end
	for key, cell in cells do
		cell.distance = distanceTo(cell.x, cell.z)
		local ring = GroundCover.ring(cell.distance, near, middle, far, cell.ring, MARGIN)
		if ring < cell.ring then
			shrink(cell, ring, false)
		end
		if ring == 0 then
			cells[key] = nil
		end
	end

	table.clear(standing)
	table.clear(queue)
	queueAt = 1
	local homeX, homeZ = eyeX // size, eyeZ // size
	for _, offset in around do
		local x, z = homeX + offset.X, homeZ + offset.Z
		local key = (x + 4096) * 8192 + z + 4096
		local cell = cells[key]
		if cell == nil then
			local distance = distanceTo(x, z)
			local ring = GroundCover.ring(distance, near, middle, far, 0, MARGIN)
			if ring == 0 then
				continue
			end
			cell = {
				key = key, x = x, z = z, ring = ring, distance = distance, plan = nil, tried = 0,
				plants = {}, grounds = {}, centers = {}, look = ring, waitUntil = 0,
			}
			cells[key] = cell
		else
			cell.ring = GroundCover.ring(cell.distance, near, middle, far, cell.ring, MARGIN)
		end
		table.insert(standing, cell)
		if cell.plan == nil or cell.look ~= cell.ring or cell.tried < wantedItems(cell) then
			table.insert(queue, cell)
		end
	end
end

local function chooseSwaying()
	local old = table.clone(swaying)
	table.clear(swaying)
	local chosen: { [Plant]: boolean } = {}
	if level.sway > 0 and not Motion.isReduced() then
		for _, cell in standing do
			if cell.distance > SWAY_RADIUS + GroundCover.CELL or #swaying >= level.sway then
				break
			end
			for _, plant in cell.plants do
				local near = (plant.rest.Position - viewer).Magnitude < SWAY_RADIUS
				if near and plant.kind.sway > 0 and plant.lift == 1 and plant.goal == 1 and #swaying < level.sway then
					chosen[plant] = true
					table.insert(swaying, plant)
				end
			end
		end
	end
	for _, plant in old do
		if not chosen[plant] and not bent[plant] and plant.lift == 1 and plant.goal == 1 then
			move(plant, plant.rest * plant.toPart)
		end
	end
end

local function walker(): Vector3?
	local character = Players.LocalPlayer and Players.LocalPlayer.Character
	local root = character and character.PrimaryPart
	return root and root.Position
end

local function updateSwaying()
	local here = walker()
	for _, plant in swaying do
		if plant.lift ~= 1 or plant.goal ~= 1 or bent[plant] then
			continue
		end
		local at = plant.rest.Position
		local strength = math.clamp((SWAY_RADIUS - (at - viewer).Magnitude) / SWAY_FADE, 0, 1)
		local angle = GroundCover.wind(clock, at.X, at.Z) * plant.kind.sway * strength
		local turn = CFrame.fromAxisAngle(WIND_AXIS, angle)
		if here and Cover.KINDS[plant.part.Name] then
			local away = (at - here) * Vector3.new(1, 0, 1)
			local far = away.Magnitude
			if far < PUSH_RADIUS and far > 0.05 and math.abs(at.Y - here.Y) < 7 then
				turn = CFrame.fromAxisAngle(Vector3.yAxis:Cross(away.Unit), PUSH * (1 - far / PUSH_RADIUS)) * turn
			end
		end
		move(plant, CFrame.new(at) * turn * plant.rest.Rotation * plant.toPart)
	end
end

local function updateRustling()
	for index = #rustling, 1, -1 do
		local one = rustling[index]
		local plant = one.plant
		local stands = plant.rest == one.rest and plant.lift == 1 and plant.goal == 1
		if clock >= one.ends or not stands then
			rustling[index] = rustling[#rustling]
			rustling[#rustling] = nil
			if stands and not bent[plant] then
				move(plant, plant.rest * plant.toPart)
			end
			continue
		elseif bent[plant] then
			continue
		end
		local through = (clock - one.began) / (one.ends - one.began)
		local angle = math.sin((clock - one.began) * RUSTLE_SPEED) * one.strength * math.sin(through * math.pi)
		move(plant, CFrame.new(one.rest.Position) * CFrame.fromAxisAngle(one.axis, angle) * one.rest.Rotation * plant.toPart)
	end
end

-- What stands on the alien or between it and the camera.
local function findBent(at: Vector3)
	local line = (viewer - at) * Vector3.new(1, 0, 1)
	local along = if line.Magnitude > 0.1 then line.Unit else Vector3.zAxis
	local length = math.min(line.Magnitude, OPEN_LENGTH)
	for _, cell in standing do
		if cell.distance > SWAY_RADIUS * 2 then
			break
		end
		for _, plant in cell.plants do
			if bent[plant] or plant.lift ~= 1 or plant.goal ~= 1 or plant.kind.solid or not Cover.KINDS[plant.part.Name] then
				continue
			end
			local offset = (plant.rest.Position - at) * Vector3.new(1, 0, 1)
			if math.abs(plant.rest.Position.Y - at.Y) > 9 then
				continue
			end
			local on = math.clamp(offset:Dot(along), 0, length)
			local aside = offset - along * on
			local wide = if on > 0 then OPEN_LANE + (OPEN_RADIUS - OPEN_LANE) * math.max(1 - on / OPEN_RADIUS, 0) else OPEN_RADIUS
			if offset:Dot(along) < 0 then
				wide = OPEN_BEHIND + (OPEN_RADIUS - OPEN_BEHIND) * math.max(1 + offset:Dot(along) / OPEN_BEHIND, 0)
			end
			local far = aside.Magnitude
			if far < wide then
				local out = if far > 0.1 then aside / far else Vector3.new(-along.Z, 0, along.X)
				bent[plant] = { rest = plant.rest, axis = Vector3.yAxis:Cross(out), lean = OPEN_LEAN * (1 - 0.45 * (far / wide) ^ 2) }
			end
		end
	end
end

local function updateOpening(deltaTime: number)
	local now = opening
	if now == nil then
		return
	end
	if now.goal > 0 and clock >= now.lookAt then
		now.lookAt = clock + OPEN_AGAIN
		findBent(now.at)
	end
	local step = if Motion.isReduced() then 1 else deltaTime / OPEN_SECONDS
	now.amount = if now.amount < now.goal then math.min(now.amount + step, now.goal) else math.max(now.amount - step * 0.5, now.goal)
	local eased = now.amount * now.amount * (3 - 2 * now.amount)
	for plant, one in bent do
		if plant.rest ~= one.rest or plant.lift ~= 1 or plant.goal ~= 1 then
			bent[plant] = nil -- taken away or used elsewhere
			continue
		end
		move(plant, CFrame.new(one.rest.Position) * CFrame.fromAxisAngle(one.axis, one.lean * eased) * one.rest.Rotation * plant.toPart)
	end
	if now.goal == 0 and now.amount == 0 then
		table.clear(bent)
		opening = nil
	end
end

local function scan()
	readQuality()
	findSources()
	local here: Instance?, at = nil, Vector3.zero
	if hasSources then
		here, at = findSite()
	end
	if here ~= site or at ~= origin then
		if site then
			clearAll()
			leftAt = clock
		end
		site, origin = here, at
		since = clock
		clearance, misses = 0, 0
		if here then
			groundParams.FilterDescendantsInstances = { Workspace.Terrain :: Instance, here }
			bedParams.FilterDescendantsInstances = { Workspace.Terrain :: Instance }
		end
		areaCount = 0
		table.clear(areas)
	end
	if here == nil then
		if folder and clock - leftAt > FORGET_SECONDS then
			destroyAll()
		end
		return
	end
	findSpots(here)
	if findAreas(here) then
		clearAll() -- the plans of the cells know the old ones
	end
	measureClearance()
	updateCells()
	chooseSwaying()
	plantFolder():SetAttribute("Shown", shown) -- for the measuring tools
end

-- Every frame ------------------------------------------------------------------------------

local function onFrame(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	frame += 1
	frameTime += (step - frameTime) * 0.02
	local camera = Workspace.CurrentCamera
	if camera == nil then
		return
	end
	viewer = camera.CFrame.Position
	if clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan()
	end
	if site then
		rays, clones = 0, 0
		if queueAt <= #queue then
			local deadline = os.clock() + BUDGET
			while queueAt <= #queue and work(queue[queueAt], deadline) do
				queueAt += 1
			end
		elseif #standing > 0 and frame % CHECK_EVERY == 0 then
			checkAt = checkAt % #standing + 1
			check(standing[checkAt])
		end
		updateMoving(step)
		if clock >= nextSway then
			nextSway = clock + SWAY_STEP
			updateSwaying()
		end
		updateRustling()
		updateOpening(deltaTime)
	end
	flush()
end

-- Shakes the tall cover around `at`, strongest in the middle. Answers how many plants move.
function GroundCoverController.rustle(at: Vector3, radius: number, seconds: number): number
	if Motion.isReduced() then
		return 0
	end
	local count = 0
	for _, cell in standing do
		if math.abs(origin.X + cell.x - at.X) > radius + GroundCover.CELL or math.abs(origin.Z + cell.z - at.Z) > radius + GroundCover.CELL then
			continue
		end
		for _, plant in cell.plants do
			local away = (plant.rest.Position - at) * Vector3.new(1, 0, 1)
			if count < MAX_RUSTLE and away.Magnitude < radius and plant.lift == 1 and plant.goal == 1 and Cover.KINDS[plant.part.Name] and not plant.kind.solid then
				local axis = if away.Magnitude > 0.1 then Vector3.yAxis:Cross(away.Unit) else Vector3.xAxis
				table.insert(rustling, {
					plant = plant, rest = plant.rest, axis = axis, strength = RUSTLE * (1 - 0.6 * away.Magnitude / radius), began = clock, ends = clock + seconds,
				})
				count += 1
			end
		end
	end
	return count
end

-- The tall cover lies down around `at` and towards the camera until close(). `share` below 1: it only bends aside.
function GroundCoverController.open(at: Vector3, share: number?)
	local now = opening
	if now and now.goal > 0 and (now.at - at).Magnitude < 1 then
		now.goal = share or 1
		return
	end
	for plant, one in bent do -- of the catch before
		if plant.rest == one.rest and plant.lift == 1 and plant.goal == 1 then
			move(plant, plant.rest * plant.toPart)
		end
	end
	table.clear(bent)
	opening = { at = at, amount = 0, goal = share or 1, lookAt = 0 }
end

function GroundCoverController.close()
	if opening then
		opening.goal = 0
	end
end

function GroundCoverController.getCount(): number
	return shown
end

-- Graphics level, 1 (phone) to 3, as used for everything that grows.
function GroundCoverController.detail(): number
	return table.find(LEVELS, level) or 1
end

function GroundCoverController.start()
	if started then
		return
	end
	started = true
	RunService.PreRender:Connect(Cost.wrap("GroundCover", onFrame))
end

return GroundCoverController
