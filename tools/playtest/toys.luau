-- Every toy of the site, one after the other: where the character stands before and where it comes to rest.
local CollectionService = game:GetService("CollectionService")
debug("set", "tutorial", 6)
task.wait(4) -- arrival
local function part(kind)
	local list = {}
	for _, toy in CollectionService:GetTagged(kind) do
		if toy:IsDescendantOf(workspace) then
			table.insert(list, toy)
		end
	end
	table.sort(list, function(a, b) return a.Name < b.Name end)
	return list
end
local function root() return me.Character.HumanoidRootPart end
local function human() return me.Character:FindFirstChildOfClass("Humanoid") end
local function feet() return root().Position - Vector3.new(0, 3, 0) end
local function rest(limit)
	local still, start = 0, os.clock()
	local highest = feet().Y
	while still < 0.4 and os.clock() - start < limit do
		local dt = task.wait()
		highest = math.max(highest, feet().Y)
		still = if root().AssemblyLinearVelocity.Magnitude < 1 and root():FindFirstChild("StarPalsRide") == nil then still + dt else 0
	end
	return os.clock() - start, highest
end
local function text(v) return string.format("(%.0f, %.1f, %.0f)", v.X, v.Y, v.Z) end
local function put(at)
	task.wait(1) -- the pause between two rides
	root().Anchored = false
	root().CFrame = CFrame.new(at + Vector3.new(0, 4, 0))
	root().AssemblyLinearVelocity = Vector3.zero
end
local function stream(at)
	me:RequestStreamAroundAsync(at, 3)
end
for _, group in ROUNDS do
	if group == "launch" then
		local names = {}
		for _, item in debug("tagged", "LaunchFlower") do
			table.insert(names, item)
		end
		table.sort(names, function(a, b) return a.name < b.name end)
		for _, item in names do
			debug("place", item.position + Vector3.new(0, 40, 0))
			root().Anchored = true
			stream(item.position)
			local model
			for _, toy in part("LaunchFlower") do
				if toy.Name == item.name then model = toy end
			end
			if model == nil or model.PrimaryPart == nil then
				check(item.name, false, { reason = "not streamed" })
				continue
			end
			local goal = model:FindFirstChild("LaunchTarget", true).WorldPosition
			put(model.PrimaryPart.Position)
			task.wait(0.15)
			local began = os.clock()
			while root():FindFirstChild("StarPalsRide") == nil and os.clock() - began < 2 do task.wait() end
			local flew = root():FindFirstChild("StarPalsRide") ~= nil
			local ended = os.clock()
			while root():FindFirstChild("StarPalsRide") and os.clock() - ended < 6 do task.wait() end
			local landed, seconds = feet(), os.clock() - ended
			rest(3)
			local flat = Vector3.new(landed.X - goal.X, 0, landed.Z - goal.Z).Magnitude
			local drop = feet().Y - goal.Y
			check(item.name, flew and flat < 3 and math.abs(drop) < 3, { miss = string.format("%.1f", flat), height = string.format("%.1f", drop), seconds = string.format("%.1f", seconds), stands = text(feet()) })
		end
	else
		local kind = ({ lift = "BubbleLift", slide = "Slide", zip = "ZipLine", glide = "Glider" })[group]
		local names = debug("tagged", kind)
		table.sort(names, function(a, b) return a.name < b.name end)
		debug("set", "stamps", { meadow_crown = true })
		task.wait(1)
		for _, item in names do
			debug("place", item.position + Vector3.new(0, 40, 0))
			root().Anchored = true
			stream(item.position)
			local model
			for _, toy in part(kind) do
				if toy.Name == item.name then model = toy end
			end
			if model == nil or model.PrimaryPart == nil then
				check(item.name, false, { reason = "not streamed" })
				continue
			end
			local pad = model.PrimaryPart
			local start = pad.Position + Vector3.new(0, if kind == "BubbleLift" then 0.45 else 0, 0)
			put(if kind == "Slide" then pad.CFrame * Vector3.new(pad.Size.X * 0.25, 0.5, -1) else pad.Position)
			local began, top, flat = os.clock(), feet().Y, 0
			while root():FindFirstChild("StarPalsRide") == nil and os.clock() - began < 2 do task.wait() end
			local rode = root():FindFirstChild("StarPalsRide") ~= nil
			local ended = os.clock()
			local fastest = 0
			while root():FindFirstChild("StarPalsRide") and os.clock() - ended < 24 do
				task.wait()
				top = math.max(top, feet().Y)
				fastest = math.max(fastest, root().AssemblyLinearVelocity.Magnitude)
			end
			local seconds = os.clock() - ended
			rest(3)
			local final = feet()
			local good = rode and not human().Sit and human().Health > 0
			if kind == "BubbleLift" then
				good = good and math.abs(final.Y - start.Y - model:GetAttribute("Height")) < 3
			elseif kind == "Slide" then
				good = good and final.Y < start.Y - 10
			end
			check(item.name, good, { rode = rode, seconds = string.format("%.1f", seconds), fastest = math.floor(fastest), from = text(start), stands = text(final), sit = human().Sit })
		end
	end
end
