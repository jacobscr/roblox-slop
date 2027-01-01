-- One stretch of the walk over all grid points, see tools/liveliness.py. Needs POINTS = { {x, z}, ... } and WAIT.
local CS = game:GetService("CollectionService")
local RS = game:GetService("ReplicatedStorage")
local HttpService = game:GetService("HttpService")
local me = game.Players.LocalPlayer
local dev, client = RS:WaitForChild("DevBridge", 10), RS:WaitForChild("DevClient", 10)
local site = workspace.World:FindFirstChildOfClass("Folder") or workspace.World:GetChildren()[1]
local LIVING, REACTS = 70, 30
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

local function count(tag, eye, reach, wanted)
	local near, seen = 0, 0
	for _, item in CS:GetTagged(tag) do
		local position = item:IsDescendantOf(workspace) and positionOf(item)
		if position and (position - eye).Magnitude <= reach and (wanted == nil or wanted(item)) then
			near += 1
			if sees(eye, position + Vector3.new(0, 1, 0), item) then seen += 1 end
		end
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
	local living, livingSeen = count("SP_Living", eye, LIVING)
	local swarm, swarmSeen = count("SP_Moving", eye, 120)
	local moves, movesSeen = count("SP_Move", eye, 160, function(item) return item:GetAttribute("Motion") ~= "orbit" end)
	local sway, swaySeen = count("SP_Sway", eye, 60)
	local answer, kind = nearestAnswer(eye)
	table.insert(result, {
		x = point[1], z = point[2], living = living, livingSeen = livingSeen, moving = swarm + moves + sway,
		movingSeen = swarmSeen + movesSeen + swaySeen, answer = math.round(answer * 10) / 10, kind = kind,
		out = out, rate = math.round(rate),
	})
end
local cost = client:Invoke("call", "Util/Cost", "read")
return HttpService:JSONEncode({ points = result, cost = cost, fps = workspace:GetRealPhysicsFPS() })
