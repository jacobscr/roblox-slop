-- What toys, living and events leave open: rides that end badly, the speed lanes, less motion, night, a sighting that runs out.
local CollectionService = game:GetService("CollectionService")
local controllers = "Controllers/"
local dev = RS:WaitForChild("DevClient", 10)
local function client(path, name, ...) return dev:Invoke("call", path, name, ...) end
debug("set", "tutorial", 6)
debug("set", "gear", { beamer = 0, scanner = 0, pack = 0, rocket = 1 })
experienced()
task.wait(4) -- arrival
local function root() return me.Character:WaitForChild("HumanoidRootPart", 10) end
local function human() return me.Character:WaitForChild("Humanoid", 10) end
local function riding() return root():FindFirstChild("StarPalsRide") ~= nil end
local function toy(kind, name)
	for _, item in debug("tagged", kind) do
		if item.name == name then
			me:RequestStreamAroundAsync(item.position, 4)
			debug("place", item.position + Vector3.new(0, 30, 0))
			root().Anchored = true
			local start, found = os.clock(), nil
			while found == nil and os.clock() - start < 6 do
				for _, instance in CollectionService:GetTagged(kind) do
					if instance.Name == name and instance:IsDescendantOf(workspace) and (not instance:IsA("Model") or instance.PrimaryPart) then found = instance end
				end
				task.wait(0.1)
			end
			task.wait(0.6)
			return found
		end
	end
	error("no toy " .. name)
end
local function drop(at)
	root().Anchored = false
	root().CFrame = CFrame.new(at + Vector3.new(0, 4, 0))
	root().AssemblyLinearVelocity = Vector3.zero
end
local function getOn(kind, name)
	local model = toy(kind, name)
	drop(if model:IsA("Model") then model.PrimaryPart.Position else model.Position)
	local start = os.clock()
	while not riding() and os.clock() - start < 3 do task.wait() end
	return riding(), model
end
local function clean(id)
	local body = human()
	local moved = root().Position
	body:MoveTo(moved + Vector3.new(0, 0, 12))
	task.wait(0.8)
	check(id, not riding() and math.abs(body.WalkSpeed - 16) < 0.05 and body.Health > 0 and (root().Position - moved).Magnitude > 4, { riding = riding(), speed = body.WalkSpeed, walked = math.floor((root().Position - moved).Magnitude) })
end
for _, group in ROUNDS do
	if group == "launch" then
		for round = 1, 4 do
			local on, model = getOn("LaunchFlower", "BM-01")
			local goal = model:FindFirstChild("LaunchTarget", true).WorldPosition
			local start = os.clock()
			while riding() and os.clock() - start < 6 do task.wait() end
			local miss = ((root().Position - goal) * Vector3.new(1, 0, 1)).Magnitude
			task.wait(1)
			check("BM-01 round " .. round, on and miss < 3 and math.abs(root().Position.Y - 3 - goal.Y) < 3, { on = on, miss = string.format("%.1f", miss), y = string.format("%.1f", root().Position.Y - 3 - goal.Y) })
			task.wait(1)
		end
	elseif group == "ends" then
		for _, case in { { "BubbleLift", "BL-01" }, { "LaunchFlower", "BM-03" }, { "ZipLine", "ZB-01" } } do
			local on = getOn(case[1], case[2])
			task.wait(0.25)
			local old = me.Character
			debug("kill")
			local start = os.clock()
			while (me.Character == nil or me.Character == old) and os.clock() - start < 12 do task.wait(0.1) end
			task.wait(1.5)
			check("17 got on " .. case[2], on)
			clean("17 death on " .. case[2])
		end
		local on = getOn("BubbleLift", "BL-01")
		task.wait(0.4)
		human().Jump = true
		task.wait(0.1)
		human():ChangeState(Enum.HumanoidStateType.Jumping)
		game:GetService("RunService").Heartbeat:Wait()
		task.wait(3)
		check("13 on the lift", on)
		clean("13 after the lift")
		on = getOn("BubbleLift", "BL-01")
		task.wait(0.3)
		task.spawn(client, controllers .. "TravelController", "go", "pompom_dunes")
		task.wait(0.5)
		local away = Net.call("Shard.Collect", { 1 })
		local talk = Net.call("Resident.Accept", "dot")
		check("A12 while flying", away.error == "flying" and talk.error == "flying", { shard = away.error, resident = talk.error })
		local start = os.clock()
		while client(controllers .. "TravelController", "isTravelling") and os.clock() - start < 20 do task.wait(0.2) end
		task.wait(1)
		check("17 flew away", debug("get").site == "pompom_dunes", { site = debug("get").site })
		clean("17 flight from the lift")
	elseif group == "speed" then
		local lane = toy("SpeedPath", debug("tagged", "SpeedPath")[1].name)
		local at = lane:GetPivot()
		local size = if lane:IsA("BasePart") then lane.Size else lane:GetExtentsSize()
		drop(at.Position)
		task.wait(0.5)
		local along = if size.X > size.Z then at.RightVector * size.X else at.LookVector * size.Z
		local top = 0
		drop(at.Position - along * 0.4)
		task.wait(0.4)
		human():MoveTo(at.Position + along * 0.45)
		local start = os.clock()
		while os.clock() - start < 1.6 do top = math.max(top, human().WalkSpeed) task.wait() end
		check("16 faster", top > 22 and top <= 28.1, { top = string.format("%.1f", top) })
		debug("place", Vector3.new(0, 5, 78))
		task.wait(3)
		clean("16 normal again")
	elseif group == "calm" then
		debug("set", "settings", { tapToggle = false, autoCatch = false, leftHanded = false, music = true, sounds = true, calm = true })
		task.wait(1)
		for _, case in { { "LaunchFlower", "BM-02" }, { "BubbleLift", "BL-01" }, { "Slide", "SL-01" } } do
			if case[1] ~= "Slide" then
				local on = getOn(case[1], case[2])
				local start = os.clock()
				while riding() and os.clock() - start < 12 do task.wait() end
				check("20 less motion " .. case[2], on and not riding())
			end
		end
		debug("sighting", "hummbo")
		task.wait(1)
		debug("standAt", "pompom_meadow_sighting")
		task.wait(1.5)
		local folder = workspace:FindFirstChild("StarPalsClientFx")
		check("13 sighting with less motion", client(controllers .. "SightingController", "getActive") ~= nil and folder ~= nil)
		local result = play("pompom_meadow_sighting")
		check("13 catch with less motion", result.ok, { error = result.error })
	elseif group == "night" then
		local function near(position)
			debug("place", position + Vector3.new(0, 30, 0))
			me:RequestStreamAroundAsync(position, 4)
			root().Anchored = true
			workspace.CurrentCamera.CameraType = Enum.CameraType.Scriptable
			workspace.CurrentCamera.CFrame = CFrame.lookAlong(position + Vector3.new(0, 20, 0), Vector3.new(0, 0, 1))
			task.wait(5)
			root().Anchored = false
			return client(controllers .. "WildlifeController", "getCount")
		end
		local zone = debug("tagged", "WildZone", "Species")[1]
		debug("sky", 300)
		task.wait(2)
		local day = near(zone.position)
		debug("sky", 1500)
		task.wait(14)
		local night = near(zone.position)
		check("4 night", client("State", "isNight") == true and night > 0, { day = day, night = night })
	elseif group == "expire" then
		-- E6 a catch that began in time still counts; A2 afterwards nobody can begin
		debug("sighting", "hummbo")
		task.wait(1)
		debug("standAt", "pompom_meadow_sighting")
		task.wait(1)
		while client(controllers .. "SightingController", "getSecondsLeft") > 1.2 do task.wait(0.1) end
		local open = Net.call("Catch.Begin", "pompom_meadow_sighting")
		local result = if open.ok then finish(open, perfectInputs(open.plan)) else open
		check("E6 finished after the end", result.ok, { error = result.error, left = client(controllers .. "SightingController", "getSecondsLeft") })
		task.wait(1)
		local late = call("Catch.Begin", "pompom_meadow_sighting")
		check("A2 too late", late.error == "expired" or late.error == "far", { error = late.error })
		task.wait(2)
		check("E6 model gone", workspace.World.pompom_meadow:FindFirstChild("pompom_meadow_sighting") == nil)
	end
end
