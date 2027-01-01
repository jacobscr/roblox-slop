-- Measures the catch grounds that stand in the place against docs/KONZEPT.md, section 14. Changes nothing. In Edit, after the
-- world is built and the folders with the tag CatchGround are set:
--   python tools/sync.py --run tools/check_grounds.luau
-- Reads the real ground with rays, the ways from world/pompom_meadow.luau, the buildings from what stands there. Last line:
-- GROUNDS OK or GROUNDS NOT OK. "Walkable" means as in tools/grounds.py: reached from the ways without a climb over 45 degrees
-- and without water deeper than 2.5 studs.

local SITE = "pompom_meadow"
local STEP = 4 -- studs between two samples
local HALF, TOP, BOTTOM = 360, 200, -104
local CLIMB = 1.05 -- rise per stud
local DEEP = 2.5

-- Nature may stand in a ground. The same list as BUILT_FREE in tools/grounds.py.
local NATURE = {
	"water", "cloud", "far", "ways", "ground", "grass", "steam_launcher", "bridge_long", "rope_bridge", "zip_", "flume", "isle",
	"flower", "fern", "bush", "boulder", "rubble", "tree", "reeds", "shore", "lily", "driftwood", "cliff", "outcrop", "slab", "mycel",
	"ring_", "log", "giant", "cave", "grotto", "root", "bubble", "sinter", "elder", "canopy", "leaning", "hollow", "falls", "moss",
	"glow", "puff",
}
local KEEP = { LandingPad = 24, Kiosk = 10, BubbleLift = 9, Slide = 9, Resident = 7 } -- tag -> studs that stay free

local ServerStorage, CollectionService = game:GetService("ServerStorage"), game:GetService("CollectionService")

-- Clones, so that freshly synced sources are used instead of cached modules.
local shared = game:GetService("ReplicatedStorage").StarPals.Shared:Clone()
local GroundScan, GroundCheck = require(shared.GroundScan), require(shared.Logic.GroundCheck)
local builders = ServerStorage.StarPalsWorld:Clone()
builders.Parent = ServerStorage
local good, Site = pcall(require, builders[SITE])
builders:Destroy()
assert(good, Site)

local folder = workspace.World[SITE]
local grounds, mistakes = GroundScan.site(folder, SITE)
if #grounds == 0 then
	return "No folder with the tag CatchGround below " .. folder:GetFullName() .. "\n" .. table.concat(mistakes, "\n") .. "\nGROUNDS NOT OK"
end

local function rays(water: boolean): RaycastParams
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace.Terrain }
	params.IgnoreWater = not water
	return params
end
local dry, wet = rays(false), rays(true)
local origin = Site.ORIGIN
local across = 2 * HALF // STEP

local function cellOf(x: number, z: number): (number, number)
	return (x - origin.X + HALF) // STEP, (z - origin.Z + HALF) // STEP
end
local function key(i: number, k: number): number
	return i * 1000 + k
end

-- Height and depth of the water of every cell.
local height: { [number]: number } = {}
local depth: { [number]: number } = {}
for i = 0, across - 1 do
	for k = 0, across - 1 do
		local from = origin + Vector3.new((i + 0.5) * STEP - HALF, TOP, (k + 0.5) * STEP - HALF)
		local down = Vector3.new(0, BOTTOM - TOP, 0)
		local hit = workspace:Raycast(from, down, dry)
		if hit then
			local surface = workspace:Raycast(from, down, wet)
			height[key(i, k)] = hit.Position.Y
			depth[key(i, k)] = if surface then surface.Position.Y - hit.Position.Y else 0
		end
	end
	if i % 20 == 0 then
		task.wait()
	end
end

-- Where one gets on foot, starting on the ways.
local ways = {}
local reached: { [number]: boolean } = {}
local queue: { { number } } = {}
for index, way in Site.ways do
	local points = {}
	for n, p in way.points do
		points[n] = p + origin
	end
	table.insert(ways, { name = `{way.kind} {index}`, half = way.half, points = points })
	for n = 1, #points - 1 do
		local a, b = points[n], points[n + 1]
		local steps = math.max(1, math.ceil((b - a).Magnitude / 2))
		for s = 0, steps do
			local p = a:Lerp(b, s / steps)
			local i, k = cellOf(p.X, p.Z)
			local y = height[key(i, k)]
			if y and math.abs(y - p.Y) < 6 and depth[key(i, k)] < DEEP and not reached[key(i, k)] then
				reached[key(i, k)] = true
				table.insert(queue, { i, k })
			end
		end
	end
end
local first = 1
while queue[first] do
	local i, k = queue[first][1], queue[first][2]
	first += 1
	for _, side in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
		local other = key(i + side[1], k + side[2])
		local y = height[other]
		if y and not reached[other] and depth[other] < DEEP and math.abs(y - height[key(i, k)]) <= CLIMB * STEP then
			reached[other] = true
			table.insert(queue, { i + side[1], k + side[2] })
		end
	end
end

-- What stands there: buildings by the footprint of their parts, special places by their tag.
local taken: { [number]: string } = {}
local function isNature(name: string): boolean
	for _, start in NATURE do
		if string.sub(name, 1, #start) == start then
			return true
		end
	end
	return false
end
for _, part in folder:GetDescendants() do
	if not part:IsA("MeshPart") or not part.CanCollide or string.find(part.Name, "_far") then
		continue
	end
	if part:FindFirstAncestor("Far") or part:FindFirstAncestor("Backdrop") or part:FindFirstAncestor("Ways") then
		continue
	end
	local name = part:GetAttribute("Mesh") or part.Name
	if isNature(name) then
		continue
	end
	local frame, half = part.CFrame, part.Size / 2
	local r, u, l = frame.RightVector * half.X, frame.UpVector * half.Y, frame.LookVector * half.Z
	local low = frame.Position.Y - math.abs(r.Y) - math.abs(u.Y) - math.abs(l.Y)
	local wide = math.abs(r.X) + math.abs(u.X) + math.abs(l.X)
	local long = math.abs(r.Z) + math.abs(u.Z) + math.abs(l.Z)
	local i1, k1 = cellOf(frame.Position.X - wide, frame.Position.Z - long)
	local i2, k2 = cellOf(frame.Position.X + wide, frame.Position.Z + long)
	for i = i1, i2 do
		for k = k1, k2 do
			local y = height[key(i, k)]
			if y == nil or low - y > 6 then
				continue -- hangs in the air
			end
			local at = Vector3.new(origin.X + (i + 0.5) * STEP - HALF, y, origin.Z + (k + 0.5) * STEP - HALF)
			local inside = frame:PointToObjectSpace(Vector3.new(at.X, frame.Position.Y, at.Z))
			if math.abs(inside.X) <= half.X and math.abs(inside.Z) <= half.Z then
				taken[key(i, k)] = name
			end
		end
	end
end
for tag, radius in KEEP do
	for _, one in CollectionService:GetTagged(tag) do
		if not one:IsDescendantOf(folder) or not one:IsA("PVInstance") then
			continue
		end
		local at = one:GetPivot().Position
		local i1, k1 = cellOf(at.X - radius, at.Z - radius)
		local i2, k2 = cellOf(at.X + radius, at.Z + radius)
		for i = i1, i2 do
			for k = k1, k2 do
				local y = height[key(i, k)]
				local x, z = origin.X + (i + 0.5) * STEP - HALF, origin.Z + (k + 0.5) * STEP - HALF
				if y and math.abs(y - at.Y) < 15 and (x - at.X) ^ 2 + (z - at.Z) ^ 2 <= radius * radius then
					taken[key(i, k)] = `{tag} {one.Name}`
				end
			end
		end
	end
end

local report = GroundCheck.run(grounds, {
	low = Vector2.new(origin.X - HALF, origin.Z - HALF),
	high = Vector2.new(origin.X + HALF, origin.Z + HALF),
	step = STEP,
	surface = function(x, z)
		local at = key(cellOf(x, z))
		if height[at] and depth[at] >= DEEP then
			return height[at] + depth[at], true
		end
		return if reached[at] then height[at] else nil, false
	end,
	ways = ways,
	blocked = function(x, z)
		return taken[key(cellOf(x, z))]
	end,
})
for _, mistake in mistakes do
	table.insert(report.problems, mistake)
end
return GroundCheck.text(grounds, report)
