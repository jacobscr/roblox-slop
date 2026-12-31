--!strict
-- Tells everyone about legendary and mythic catches. The chat line is up to the client:
-- TextChannel:DisplaySystemMessage works in LocalScripts only.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Economy = require(Shared.Config.Economy)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local CatchService = require(script.Parent.CatchService)

local AnnounceService = {}

local function onCaught(player: Player, info: CatchService.CaughtInfo)
	if table.find(Economy.announceRarities, info.rarity) == nil then
		return
	end
	local message = {
		player = player.DisplayName,
		userId = player.UserId,
		alien = info.caught.a,
		rarity = info.rarity,
		z = info.caught.z,
		sh = info.caught.sh,
		wv = info.caught.wv,
	}
	-- The catcher sees the reveal card first.
	task.delay(Economy.catch.resultTime, function()
		NetPort.fireAll("Announce.Catch", message)
	end)
end

function AnnounceService.init()
	CatchService.caught:Connect(onCaught)
end

return table.freeze(AnnounceService)
