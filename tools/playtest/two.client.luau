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
	hop = function(seconds)
		local began, closest = os.clock(), math.huge
		local traffic = "Controllers/TrafficController"
		repeat
			task.wait(0.1)
			for _, item in workspace:GetDescendants() do
				if item:IsA("ProximityPrompt") and item.Name == "Tram" then
					local away = (item.Parent.WorldPosition - me.Character.HumanoidRootPart.Position).Magnitude
					if item.Enabled then closest = math.min(closest, away) end
					if item.Enabled and away < item.MaxActivationDistance then
						item:InputHoldBegin() task.wait(item.HoldDuration + 0.1) item:InputHoldEnd()
						task.wait(0.2)
						local early = dev:Invoke("call", traffic, "isRiding")
						task.wait(1)
						return { on = dev:Invoke("call", traffic, "isRiding"), early = early, away = away, after = os.clock() - began, sit = me.Character.Humanoid.Sit }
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
