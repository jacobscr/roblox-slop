--!strict
-- The alien that walks with the player. Clients render it from player attributes:
-- CompanionAlien, CompanionSize, CompanionShiny, CompanionVariant, and CompanionId, which is
-- always written last. CompanionId == nil means no companion.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Types = require(Shared.Types)
local NetPort = require(script.Parent.Parent.Ports.NetPort) :: any
local InventoryService = require(script.Parent.InventoryService)
local ProfileOps = require(script.Parent.ProfileOps)

local CompanionService = {}

local function show(player: Player, profile: Types.Profile)
	local companion = if profile.companion then InventoryService.find(profile, profile.companion) else nil
	player:SetAttribute("CompanionAlien", if companion then companion.a else nil)
	player:SetAttribute("CompanionSize", if companion then companion.z else nil)
	player:SetAttribute("CompanionShiny", if companion then companion.sh == true else nil)
	player:SetAttribute("CompanionVariant", if companion then companion.wv == true else nil)
	player:SetAttribute("CompanionId", if companion then companion.u else nil)
end

local function set(player: Player, u: unknown)
	local profile = ProfileOps.get(player)
	if profile == nil then
		return
	end
	if u == nil then
		profile.companion = nil
	elseif type(u) == "string" and InventoryService.find(profile, u) then
		profile.companion = u
	end
	-- Also sent after a refused request, so the client shows the truth again.
	ProfileOps.changed(player, "companion")
	show(player, profile)
end

function CompanionService.init()
	ProfileOps.ready:Connect(function(player: Player, profile: Types.Profile)
		if profile.companion and InventoryService.find(profile, profile.companion) == nil then
			profile.companion = nil
			ProfileOps.changed(player, "companion")
		end
		show(player, profile)
	end)
	InventoryService.companionLost:Connect(function(player: Player)
		local profile = ProfileOps.get(player)
		if profile then
			show(player, profile)
		end
	end)
end

function CompanionService.start()
	NetPort.on("Companion.Set", set)
end

return table.freeze(CompanionService)
