--!nonstrict
-- Studio test helper, installed by tools/server_plan.py and removed afterwards.
-- Lets the test client use StarPalsDebug and move its own character.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

assert(RunService:IsStudio(), "test helper outside Studio")

workspace:SetAttribute("SP_AllSitesOpen", true) -- places that are not built yet can be tested too (Logic/SiteAccess)

local bridge = Instance.new("RemoteFunction")
bridge.Name = "DevBridge"

local extra: { [string]: (Player, ...any) -> any } = {
	standAt = function(player, spotId)
		for _, zone in CollectionService:GetTagged("CatchSpot") do
			if zone:GetAttribute("SpotId") == spotId then
				player.Character:PivotTo(CFrame.new(zone.Position - Vector3.new(0, 2, 0)) * CFrame.new(0, 0, 9))
				return true
			end
		end
		return false
	end,
	place = function(player, position)
		player.Character:PivotTo(CFrame.new(position))
		return true
	end,
	kiosk = function(player, bot)
		for _, kiosk in CollectionService:GetTagged("Kiosk") do
			if ((kiosk:GetAttribute("KioskKind") == "bot") == (bot == true)) and (kiosk:GetPivot().Position - player.Character:GetPivot().Position).Magnitude < 1000 then
				player.Character:PivotTo(kiosk:GetPivot() * CFrame.new(0, 4, -9))
				return true
			end
		end
		return false
	end,
	-- Positions of everything with a tag, so that a test finds its way without knowing the world.
	tagged = function(_, tag, attribute)
		local list = {}
		for _, instance in CollectionService:GetTagged(tag) do
			local at = if instance:IsA("Attachment") then instance.WorldCFrame else instance:GetPivot()
			table.insert(list, { name = instance.Name, position = at.Position, value = attribute and instance:GetAttribute(attribute) })
		end
		return list
	end,
	setTag = function(_, name, attribute, value)
		for _, instance in workspace.World:GetDescendants() do
			if instance.Name == name then
				instance:SetAttribute(attribute, value)
			end
		end
		return true
	end,
	allSitesOpen = function(_, open)
		workspace:SetAttribute("SP_AllSitesOpen", open)
		return true
	end,
	offset = function(_, seconds)
		workspace:SetAttribute("SP_DebugTimeOffset", seconds)
		return true
	end,
	sky = function(_, target)
		workspace:SetAttribute("SP_DebugTimeOffset", target - workspace:GetServerTimeNow() % 3600)
		return true
	end,
	-- Moves the ship of a pilot in space the way a wormhole does; `look` is a direction.
	warp = function(player, position, look)
		local flight = require(game:GetService("ServerScriptService").StarPals.Services.FlightService)
		return flight.warp(player, CFrame.lookAlong(position, look or Vector3.new(0, 0, -1)))
	end,
	kill = function(player)
		player.Character:FindFirstChildOfClass("Humanoid").Health = 0
		return true
	end,
	-- A part for HazardService under, over or around the player; gone again with clearHazards.
	hazardPart = function(player, tag, offset, size, kind)
		local part = Instance.new("Part")
		part.Name = "TestHazard"
		part.Anchored, part.CanCollide = true, tag == nil
		part.Transparency = 0.5
		part.Size = size
		part.CFrame = CFrame.new(player.Character:GetPivot().Position + offset)
		part:SetAttribute("Kind", kind)
		if tag then
			part:AddTag(tag)
		end
		part.Parent = workspace
		return true
	end,
	clearHazards = function()
		for _, child in workspace:GetChildren() do
			if child.Name == "TestHazard" then
				child:Destroy()
			end
		end
		return true
	end,
	kickSoon = function(player)
		task.delay(0.05, player.Kick, player, "test 5.8")
		return true
	end,
	seat = function(player)
		local seat = Instance.new("Seat")
		seat.Anchored = true
		seat.CFrame = player.Character:GetPivot() * CFrame.new(0, -1, -4)
		seat.Parent = workspace
		seat:Sit(player.Character:FindFirstChildOfClass("Humanoid"))
		task.wait(0.5)
		return player.Character:FindFirstChildOfClass("Humanoid").SeatPart ~= nil
	end,
}

bridge.OnServerInvoke = function(player, action, ...)
	if extra[action] then
		return extra[action](player, ...)
	end
	return ServerStorage:WaitForChild("StarPalsDebug", 5):Invoke(action, player, ...)
end
bridge.Parent = ReplicatedStorage
