--!strict
-- Hides the small growth (bushes, flowers, little stones) that is too far away to be missed. Trees and cliffs change to
-- their coarse copy ("_far" in the name, world/Growth).
-- Landmarks with a coarse copy (world/Place, tags SP_Near and SP_Far) change to it in the distance and when they are streamed out.
-- Works by cells, so a step of the camera costs next to nothing. The reach follows the graphics level of GroundCoverController.

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local Cost = require(script.Parent.Parent.Util.Cost)
local GroundCoverController = require(script.Parent.GroundCoverController)

local CELL = 48
local REACH = { 120, 200, 360 } -- studs, by graphics level 1 to 3
local TREES = { 80, 150, 260 } -- from here on the coarse copies of trees
local ROCKS = 1.5 -- cliffs change this much farther out: their steps are seen longer
local SLACK = 14 -- a cell on the line must not flicker
local EVERY = 0.3
local COARSE = { 130, 240, 420 } -- from here on the coarse copy of a landmark, counted from its edge; large ones later
-- Props of the quarters vanish when they are this many times their own size away. Only what is smaller than BIG.
local PROPS = { 14, 26, 44 }
local BIG, LEAST = 22, 4 -- studs; smaller things count as LEAST
local SMALL = { "^bush_", "^flower_", "^fern", "^reeds", "^glow_reed", "^log_", "^boulder_small", "^boulder_medium", "^slab_", "^rubble" }

-- `parts` are small ones, `fine` and `coarse` the two looks of the large ones.
type Cell = { middle: Vector3, parts: { [BasePart]: boolean }, hidden: boolean, fine: { [BasePart]: boolean }, coarse: { [BasePart]: boolean }, far: boolean, more: number }

local DistanceController = {}

local cells: { [Vector3]: Cell } = {}
local homes: { [Instance]: Cell } = {}
local watched: { [Instance]: { RBXScriptConnection } } = {}

local function isSmall(name: string): boolean
	for _, pattern in SMALL do
		if string.find(name, pattern) then
			return true
		end
	end
	return false
end

local function isRock(name: string): boolean
	return string.find(name, "^cliff_") ~= nil or string.find(name, "^outcrop_") ~= nil
end

local function isLarge(name: string): boolean
	return string.find(name, "^tree_") ~= nil or string.find(name, "^giant") ~= nil or isRock(name)
end

local function keyOf(part: BasePart): Vector3
	local at = part.Position
	return Vector3.new(at.X // CELL, 0, at.Z // CELL)
end

local function add(instance: Instance)
	if not instance:IsA("MeshPart") then
		return
	end
	local small, coarse = isSmall(instance.Name), string.find(instance.Name, "_far") ~= nil
	if not small and not coarse and not isLarge(instance.Name) then
		return
	end
	local key = keyOf(instance)
	local rock = isRock(instance.Name)
	if rock then
		key += Vector3.yAxis -- cells of their own
	end
	local cell = cells[key]
	if cell == nil then
		cell = { middle = (key * Vector3.new(1, 0, 1) + Vector3.new(0.5, 0, 0.5)) * CELL, more = if rock then ROCKS else 1, parts = {}, hidden = false, fine = {}, coarse = {}, far = false }
		cells[key] = cell
	end
	homes[instance] = cell
	local gone
	if small then
		cell.parts[instance], gone = true, cell.hidden
	elseif coarse then
		cell.coarse[instance], gone = true, not cell.far
	else
		cell.fine[instance], gone = true, cell.far -- every large one has a coarse copy
	end
	instance.LocalTransparencyModifier = if gone then 1 else 0
end

local function remove(instance: Instance)
	local cell = homes[instance]
	if cell then
		local part = instance :: BasePart
		cell.parts[part], cell.fine[part], cell.coarse[part] = nil, nil, nil
		homes[instance] = nil
	end
end

local function watch(growth: Instance)
	for _, instance in growth:GetDescendants() do
		add(instance)
	end
	watched[growth] = { growth.DescendantAdded:Connect(add), growth.DescendantRemoving:Connect(remove) }
end

-- Props ----------------------------------------------------------------------------------------------

type Prop = { part: BasePart, size: number, hidden: boolean }
local props: { [Vector3]: { Prop } } = {} -- by cell
local propHome: { [Instance]: Vector3 } = {}

local function addProp(instance: Instance)
	if not instance:IsA("MeshPart") or instance.Transparency >= 1 or propHome[instance] or CollectionService:HasTag(instance, "HiddenMark") then
		return
	end
	local size = instance.Size.Magnitude
	local model = instance:FindFirstAncestorWhichIsA("Model")
	if size > BIG or model and (CollectionService:HasTag(model, "SP_Near") or CollectionService:HasTag(model, "SP_Cave")) then
		return
	end
	local key = keyOf(instance)
	props[key] = props[key] or {}
	table.insert(props[key], { part = instance, size = math.max(size, LEAST), hidden = false })
	propHome[instance] = key
end

local function removeProp(instance: Instance)
	local key = propHome[instance]
	if key == nil then
		return
	end
	propHome[instance] = nil
	for index, prop in props[key] do
		if prop.part == instance then
			table.remove(props[key], index)
			break
		end
	end
end

local lastProps = Vector3.new(0, -1, 0)

local function lookProps(eye: Vector3, force: boolean)
	if not force and (eye - lastProps).Magnitude < 6 then
		return
	end
	lastProps = eye
	local times = PROPS[GroundCoverController.detail()]
	for key, list in props do
		local middle = (key + Vector3.new(0.5, 0, 0.5)) * CELL
		local away = (middle - eye).Magnitude
		for _, prop in list do
			local limit = prop.size * times + CELL / 2
			local hide = away > limit + (if prop.hidden then -SLACK else SLACK)
			if hide ~= prop.hidden then
				prop.hidden = hide
				prop.part.LocalTransparencyModifier = if hide then 1 else 0
			end
		end
	end
end

local lamps: { [Light]: boolean } = {}
local lampSites: { [Instance]: boolean } = {}

local function addLamp(instance: Instance)
	if instance:IsA("Light") and not CollectionService:HasTag(instance, "HiddenMark") then
		lamps[instance] = true
	end
end

local function removeLamp(instance: Instance)
	lamps[instance :: Light] = nil
end

-- Which landmarks show their coarse copy; the near model may be missing (streamed out).
local coarseNow: { [Instance]: boolean } = {}
local nearOf: { [Instance]: Instance } = {}

local function setShown(model: Instance, on: boolean)
	for _, part in model:GetDescendants() do
		if part:IsA("MeshPart") then
			part.LocalTransparencyModifier = if on then 0 else 1
		end
	end
end

local function swap(eye: Vector3)
	local near: { [number]: Instance } = {}
	for _, model in CollectionService:GetTagged("SP_Near") do
		near[model:GetAttribute("FarId") :: number] = model
	end
	local from = COARSE[GroundCoverController.detail()]
	for _, coarse in CollectionService:GetTagged("SP_Far") do
		local box, size = (coarse :: Model):GetBoundingBox()
		local away = ((box.Position - eye) * Vector3.new(1, 0, 1)).Magnitude - math.max(size.X, size.Z) / 2
		local model = near[coarse:GetAttribute("FarId") :: number]
		local was = coarseNow[coarse]
		local reach = (coarse:GetAttribute("From") :: number?) or from * (1 + math.clamp((size.Magnitude - 60) / 160, 0, 0.6))
		local far = model == nil or away > reach + (if was then -SLACK else SLACK)
		if far ~= was or model ~= nearOf[coarse] then
			coarseNow[coarse], nearOf[coarse] = far, model :: any
			setShown(coarse, far)
			if model then
				setShown(model, not far)
			end
		end
	end
end

-- Linings of caves (world/MeadowCaves): thousands of triangles below the ground that nobody sees from above.
local CAVE_REACH = 95
local buried: { [Instance]: boolean } = {}

local function caves(eye: Vector3)
	for _, model in CollectionService:GetTagged("SP_Cave") do
		local box, size = (model :: Model):GetBoundingBox()
		local away = ((box.Position - eye) * Vector3.new(1, 0, 1)).Magnitude
		local hide = away > CAVE_REACH + (if buried[model] then -SLACK else SLACK) or eye.Y > box.Position.Y + size.Y / 2 + 4
		if hide ~= buried[model] then
			buried[model] = hide
			setShown(model, not hide)
		end
	end
end

-- Lights ---------------------------------------------------------------------------------------------
-- Only the nearest lamps of the site really give light; the glass of the others glows anyway.

local LIGHTS = { 7, 10, 14 }

local function dim(eye: Vector3)
	local list: { { light: Light, away: number } } = {}
	for light in lamps do
		local holder = light.Parent
		local at = if holder:IsA("Attachment") then holder.WorldPosition elseif holder:IsA("BasePart") then holder.Position else nil
		local cave = light:FindFirstAncestorWhichIsA("Model")
		if at and not (cave and buried[cave]) then
			table.insert(list, { light = light, away = (at - eye).Magnitude - (light :: any).Range })
		end
	end
	table.sort(list, function(a, b)
		return a.away < b.away
	end)
	local most = LIGHTS[GroundCoverController.detail()]
	for index, one in list do
		one.light.Enabled = index <= most and one.away < 160
	end
end

local PROP_FOLDERS = { "Quarters", "Spots", "Stir", "Town" }
local ticks = 0

local function look()
	local world = workspace:FindFirstChild("World")
	for _, site in if world then world:GetChildren() else {} do
		local growth = site:FindFirstChild("Growth")
		if growth and not watched[growth] then
			watch(growth)
		end
		if not lampSites[site] then
			lampSites[site] = true
			for _, instance in site:GetDescendants() do
				addLamp(instance)
			end
			site.DescendantAdded:Connect(addLamp)
			site.DescendantRemoving:Connect(removeLamp)
		end
		for _, name in PROP_FOLDERS do
			local folder = site:FindFirstChild(name)
			if folder and not watched[folder] then
				for _, instance in folder:GetDescendants() do
					addProp(instance)
				end
				watched[folder] = { folder.DescendantAdded:Connect(addProp), folder.DescendantRemoving:Connect(removeProp) }
			end
		end
	end
	local camera = workspace.CurrentCamera
	if camera == nil then
		return
	end
	local eye = camera.CFrame.Position * Vector3.new(1, 0, 1)
	swap(eye)
	caves(camera.CFrame.Position)
	dim(camera.CFrame.Position)
	ticks += 1
	lookProps(eye, ticks % 10 == 0) -- now and then also without a step: things are streamed in
	local reach, change = REACH[GroundCoverController.detail()], TREES[GroundCoverController.detail()]
	for _, cell in cells do
		local far = (cell.middle - eye).Magnitude > change * cell.more + (if cell.far then -SLACK else SLACK)
		if far ~= cell.far and next(cell.coarse) then
			cell.far = far
			for part in cell.fine do
				part.LocalTransparencyModifier = if far then 1 else 0
			end
			for part in cell.coarse do
				part.LocalTransparencyModifier = if far then 0 else 1
			end
		end
		local hide = (cell.middle - eye).Magnitude > reach + (if cell.hidden then -SLACK else SLACK)
		if hide ~= cell.hidden then
			cell.hidden = hide
			for part in cell.parts do
				part.LocalTransparencyModifier = if hide then 1 else 0
			end
		end
	end
end

function DistanceController.start()
	local wait = 0
	RunService.Heartbeat:Connect(Cost.wrap("Distance", function(deltaTime: number)
		wait -= deltaTime
		if wait <= 0 then
			wait = EVERY
			look()
		end
	end))
end

return DistanceController
