--!nonstrict
-- Client side of the two player test (tools/two_players.py): does what the server test asks and says what this player sees.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RS = game:GetService("ReplicatedStorage")
assert(game:GetService("RunService"):IsStudio(), "test helper outside Studio")
local me = Players.LocalPlayer
local dev = RS:WaitForChild("DevClient", 30)
local run = RS:WaitForChild("TwoRun", 30)
local Net = require(me.PlayerScripts:WaitForChild("StarPals"):WaitForChild("Net"))
local function rootOf(name)
	local player = Players:FindFirstChild(name)
	return player and player.Character and player.Character:FindFirstChild("HumanoidRootPart")
end
local actions = {
	call = function(path, name, ...) return dev:Invoke("call", path, name, ...) end,
	net = function(name, ...) return Net.call(name, ...) end,
	fire = function(name, ...) Net.fire(name, ...) return true end,
	attributes = function(name) return Players[name]:GetAttributes() end,
	-- How many pets walk in the world, and how far the nearest one is from that player
	pets = function(name)
		local count, nearest = 0, math.huge
		for _, item in workspace:GetDescendants() do
			if item:IsA("Model") and item.Name == "Companion" then
				count += 1
				nearest = math.min(nearest, (item:GetPivot().Position - rootOf(name).Position).Magnitude)
			end
		end
		return { count = count, nearest = nearest }
	end,
	where = function(name) local root = rootOf(name) return root and root.Position end,
	ship = function(name)
		local flights = workspace:FindFirstChild("StarPalsFlights")
		local ship = flights and flights:FindFirstChild("Rocket_" .. Players[name].UserId)
		return ship and ship:FindFirstChild("Hull") and ship.Hull.Position
	end,
	steer = function(x, y) return dev:Invoke("call", "Controllers/FlightController", "setTouchSteer", x and Vector2.new(x, y)) end,
	trace = function(seconds) -- where the ride leads, and what is in the way when it suddenly slows down
		local out, last, pace = {}, nil, 0
		local near = OverlapParams.new()
		near.RespectCanCollide = true
		near.FilterDescendantsInstances = { me.Character }
		for _ = 1, seconds * 2 do
			local p = me.Character.HumanoidRootPart.Position
			local now = if last then (p - last).Magnitude else 0
			local text = string.format("%d,%d,%d%s", p.X, p.Y, p.Z, if dev:Invoke("call", "Controllers/TrafficController", "isRiding") then "" else "!")
			if pace > 4 and now < pace * 0.7 then
				for _, part in workspace:GetPartBoundsInBox(CFrame.new(p), Vector3.new(7, 7, 7), near) do text ..= " <" .. part:GetFullName() .. ">" end
			end
			table.insert(out, text)
			last, pace = p, now
			task.wait(0.5)
		end
		return table.concat(out, " ") .. " ended: " .. dev:Invoke("call", "Controllers/TrafficController", "getLastEnd")
	end,
	hop = function(seconds)
		local began, closest = os.clock(), math.huge
		local traffic = "Controllers/TrafficController"
		repeat
			task.wait(0.1)
			for _, item in workspace:GetDescendants() do
				if item:IsA("ProximityPrompt") and item.Name == "Tram" then
					local away = (item.Parent.WorldPosition - me.Character.HumanoidRootPart.Position).Magnitude
					if item.Enabled then closest = math.min(closest, away) end
					if item.Enabled and away < item.MaxActivationDistance then task.wait(0.4) -- a hint counts only once it is on the screen
						item:InputHoldBegin() task.wait(item.HoldDuration + 0.1) item:InputHoldEnd()
						task.wait(0.2)
						local early = dev:Invoke("call", traffic, "isRiding")
						task.wait(1)
						return { on = dev:Invoke("call", traffic, "isRiding"), early = early, away = away, after = os.clock() - began, sit = me.Character.Humanoid.Sit, ended = dev:Invoke("call", traffic, "getLastEnd") }
					end
				end
			end
		until os.clock() - began > seconds
		return { on = false, closest = closest, after = seconds }
	end,
	shards = function(ids) return Net.call("Shard.Collect", ids) end,
	quit = function() task.delay(0.3, function() game:GetService("StudioTestService"):LeaveTest() end) return true end,
}
run.OnClientInvoke = function(action, ...) return actions[action](...) end
run:SetAttribute("Loaded", true)
me:SetAttribute("TwoReady", true)
RS:WaitForChild("TwoHello"):FireServer()
