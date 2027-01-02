--!strict
-- Sign stones: who stands at one and knows its three species has read it. The server measures the distance itself, there
-- is no remote from the client. A stone with a call makes its species come for certain until it is caught.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local LightSigns = require(Shared.Config.LightSigns)
local Signs = require(Shared.Logic.Signs)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)
local ProfileOps = require(script.Parent.ProfileOps)
local TravelService = require(script.Parent.TravelService)
local WorldMap = require(script.Parent.WorldMap)

local SignStoneService = {}

local function step()
	local parts = CollectionService:GetTagged(LightSigns.tag)
	for _, player in Players:GetPlayers() do
		local profile = ProfileOps.get(player)
		local root = WorldMap.root(player)
		if profile == nil or root == nil or TravelService.isFlying(player) then
			continue
		end
		for _, part in parts do
			local stoneId = part:GetAttribute("StoneId")
			local stone = if type(stoneId) == "string" then LightSigns.stones.byId[stoneId] else nil
			if
				stone
				and stone.site == profile.site
				and part:IsA("BasePart")
				and (part.Position - root.Position).Magnitude <= LightSigns.range
				and Signs.read(profile.index, profile.stones, stone.id)
			then
				ProfileOps.changed(player, "stones")
				NetPort.fire(player, "Stone.Read", { stone = stone.id })
			end
		end
	end
end

function SignStoneService.init()
	CatchService.addRule({
		settle = function(
			player: Player,
			spotId: string,
			alien: string,
			size: Types.SizeId,
			shiny: boolean,
			variant: boolean
		): (string, Types.SizeId, boolean, boolean)
			local profile = ProfileOps.get(player)
			local called = if profile then Signs.calledAt(profile.stones, spotId) else nil
			return called or alien, size, shiny, variant
		end,
	})
	CatchService.caught:Connect(function(player: Player, info: CatchService.CaughtInfo)
		local profile = ProfileOps.get(player)
		if profile and Signs.answer(profile.stones, info.caught.a) then
			ProfileOps.changed(player, "stones")
		end
	end)
end

function SignStoneService.start()
	task.spawn(function()
		while true do
			task.wait(LightSigns.pollEvery)
			local good, problem = pcall(step)
			if not good then
				warn("[StarPals] SignStoneService step failed: " .. tostring(problem))
			end
		end
	end)
end

return table.freeze(SignStoneService)
