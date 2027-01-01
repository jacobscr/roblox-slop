--!strict
-- Hides the small growth (bushes, flowers, little stones) that is too far away to be missed. Trees and cliffs stay.
-- Landmarks with a coarse copy (world/Place, tags SP_Near and SP_Far) change to it in the distance and when they are streamed out.
-- Works by cells, so a step of the camera costs next to nothing. The reach follows the graphics level of GroundCoverController.

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local Cost = require(script.Parent.Parent.Util.Cost)
local GroundCoverController = require(script.Parent.GroundCoverController)

local CELL = 48
local REACH = { 120, 200, 360 } -- studs, by graphics level 1 to 3
local SLACK = 14 -- a cell on the line must not flicker
local EVERY = 0.3
local COARSE = { 130, 240, 420 } -- from here on the coarse copy of a landmark, counted from its edge
local SMALL = { "^bush_", "^flower_", "^fern", "^reeds", "^glow_reed", "^log_", "^boulder_small", "^rubble" }

type Cell = { middle: Vector3, parts: { [BasePart]: boolean }, hidden: boolean }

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

local function keyOf(part: BasePart): Vector3
	local at = part.Position
	return Vector3.new(at.X // CELL, 0, at.Z // CELL)
end

local function add(instance: Instance)
	if not instance:IsA("MeshPart") or not isSmall(instance.Name) then
		return
	end
	local key = keyOf(instance)
	local cell = cells[key]
	if cell == nil then
		cell = { middle = (key + Vector3.new(0.5, 0, 0.5)) * CELL, parts = {}, hidden = false }
		cells[key] = cell
	end
	cell.parts[instance] = true
	homes[instance] = cell
	if cell.hidden then
		instance.LocalTransparencyModifier = 1
	end
end

local function remove(instance: Instance)
	local cell = homes[instance]
	if cell then
		cell.parts[instance :: BasePart] = nil
		homes[instance] = nil
	end
end

local function watch(growth: Instance)
	for _, instance in growth:GetDescendants() do
		add(instance)
	end
	watched[growth] = { growth.DescendantAdded:Connect(add), growth.DescendantRemoving:Connect(remove) }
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
		local far = model == nil or away > from + (if was then -SLACK else SLACK)
		if far ~= was or model ~= nearOf[coarse] then
			coarseNow[coarse], nearOf[coarse] = far, model :: any
			setShown(coarse, far)
			if model then
				setShown(model, not far)
			end
		end
	end
end

local function look()
	local world = workspace:FindFirstChild("World")
	for _, site in if world then world:GetChildren() else {} do
		local growth = site:FindFirstChild("Growth")
		if growth and not watched[growth] then
			watch(growth)
		end
	end
	local camera = workspace.CurrentCamera
	if camera == nil then
		return
	end
	local eye = camera.CFrame.Position * Vector3.new(1, 0, 1)
	swap(eye)
	local reach = REACH[GroundCoverController.detail()]
	for _, cell in cells do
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
