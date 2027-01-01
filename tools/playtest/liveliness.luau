-- One stretch of the walk over all grid points, see tools/liveliness.py. Needs POINTS = { {x, z}, ... } and WAIT.
local CS = game:GetService("CollectionService")
local RS = game:GetService("ReplicatedStorage")
local HttpService = game:GetService("HttpService")
local me = game.Players.LocalPlayer
local dev, client = RS:WaitForChild("DevBridge", 10), RS:WaitForChild("DevClient", 10)
local site = workspace.World:FindFirstChildOfClass("Folder") or workspace.World:GetChildren()[1]
local REACH = 70
local KINDS = { "fauna", "particles", "nature", "traffic", "robots" }
local result = {}

local down = RaycastParams.new()
down.FilterType = Enum.RaycastFilterType.Include
down.FilterDescendantsInstances = { workspace.Terrain }

local function positionOf(item)
	if item:IsA("Attachment") then return item.WorldPosition end
	if item:IsA("Model") and item.PrimaryPart == nil then -- moved part by part, the pivot stays behind
		item = item:FindFirstChildWhichIsA("BasePart") or item
	end
	return if item:IsA("PVInstance") then item:GetPivot().Position else nil
end

-- Things in the way that one can see through do not count.
local function sees(eye, target, item)
	local params = RaycastParams.new()
	local skip = { me.Character, item }
	for _ = 1, 4 do
		params.FilterDescendantsInstances = skip
		local offset = target - eye
		local hit = workspace:Raycast(eye, offset, params)
		if hit == nil or hit.Distance > offset.Magnitude - 2.5 then return true end
		if hit.Instance == workspace.Terrain or hit.Instance.Transparency < 0.4 then return false end
		table.insert(skip, hit.Instance)
	end
	return false
end

local function isOn(emitter)
	return emitter.Enabled and emitter.Rate > 0
end

-- River or lake within reach: water moves by itself.
local wet = RaycastParams.new()
wet.FilterType = Enum.RaycastFilterType.Include
wet.FilterDescendantsInstances = { workspace.Terrain }
wet.IgnoreWater = false
local function hasWater(eye)
	for ring = 1, 4 do
		for turn = 0, 11 do
			local out = Vector3.new(math.sin(turn * math.pi / 6), 0, math.cos(turn * math.pi / 6)) * ring * 16
			local hit = workspace:Raycast(eye + out + Vector3.new(0, 30, 0), Vector3.new(0, -90, 0), wet)
			if hit and hit.Material == Enum.Material.Water and (hit.Position - eye).Magnitude <= REACH then return true end
		end
	end
	return false
end

-- Everything that moves within reach by kind, and how much of it nothing hides.
local function count(eye)
	local near, seen = {}, {}
	for _, kind in KINDS do near[kind], seen[kind] = 0, 0 end
	local function add(kind, item, position)
		if position and (position - eye).Magnitude <= REACH then
			near[kind] += 1
			if sees(eye, position + Vector3.new(0, 1, 0), item) then seen[kind] += 1 end
		end
	end
	local function tagged(tag, kindOf)
		for _, item in CS:GetTagged(tag) do
			local kind = item:IsDescendantOf(workspace) and kindOf(item)
			if kind then add(kind, item, positionOf(item)) end
		end
	end
	tagged("SP_Living", function() return "robots" end)
	tagged("Kiosk", function(item) return if item:GetAttribute("KioskKind") == "bot" then "robots" else nil end)
	tagged("SP_Moving", function(item) return item:GetAttribute("Counts") or "nature" end)
	tagged("SP_Move", function(item) return if item:GetAttribute("Motion") ~= "orbit" then "nature" else nil end)
	tagged("SP_Sway", function() return "nature" end)
	for _, item in workspace:GetDescendants() do
		if item:IsA("ParticleEmitter") and isOn(item) then
			local parent = item.Parent
			add("particles", parent, if parent then positionOf(parent) else nil)
		end
	end
	if hasWater(eye) then
		near.nature += 1
		seen.nature += 1
	end
	return near, seen
end

local answers = { "React", "BouncePad", "BubbleLift", "Slide", "LaunchFlower", "ZipLine", "Glider", "Resident", "ShardPoint", "CatchSpot", "Kiosk", "SP_Reacts", "SpeedPath" }
local function nearestAnswer(eye)
	local best, name = math.huge, "nothing"
	for _, tag in answers do
		for _, item in CS:GetTagged(tag) do
			local position = item:IsDescendantOf(workspace) and positionOf(item)
			local distance = if position then (position - eye).Magnitude else math.huge
			if distance < best then best, name = distance, tag end
		end
	end
	return best, name
end

pcall(function() client:Invoke("call", "Controllers/GuideController", "skip") end)
client:Invoke("call", "Util/Cost", "read")
for _, point in POINTS do
	local ground = workspace:Raycast(Vector3.new(point[1], 110, point[2]), Vector3.new(0, -160, 0), down)
	local top = if ground then ground.Position else Vector3.new(point[1], 0, point[2])
	me:RequestStreamAroundAsync(top, 2)
	dev:InvokeServer("place", top + Vector3.new(0, 3, 0))
	local frames, from = 0, os.clock()
	local counter = game:GetService("RunService").RenderStepped:Connect(function() frames += 1 end)
	task.wait(WAIT)
	counter:Disconnect()
	local rate = frames / (os.clock() - from)
	local out = 0
	for _, item in CS:GetTagged("SP_Living") do if item:IsDescendantOf(workspace) then out += 1 end end
	local eye = top + Vector3.new(0, 5, 0)
	local near, seen = count(eye)
	local answer, kind = nearestAnswer(eye)
	table.insert(result, {
		x = point[1], z = point[2], near = near, seen = seen, answer = math.round(answer * 10) / 10, kind = kind,
		out = out, rate = math.round(rate),
	})
end
local cost = client:Invoke("call", "Util/Cost", "read")
return HttpService:JSONEncode({ points = result, cost = cost, fps = workspace:GetRealPhysicsFPS() })
