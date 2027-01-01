--!strict
-- Optional: a very simple picture of other players' catches. HOOK: the server does not replicate this yet.
-- It starts to work as soon as the server sets these player attributes:
--   CatchSpot (string, nil = no catch), CatchRarity (string), CatchBeam (boolean).
-- One glowing ball and one beam per player, half transparent, 6 studs towards that player.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Rarities = require(Shared.Config.Rarities)
local Sites = require(Shared.Config.Sites)
local Stats = require(Shared.Logic.Stats)

local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local SpotController = require(script.Parent.SpotController)

type Ghost = {
	ball: Part,
	start: Part,
	beam: Beam,
	connections: { RBXScriptConnection },
	spot: string?,
}

local SIDE_OFFSET = 6
local VIEW_DISTANCE = 120
local WHITE = Color3.new(1, 1, 1)

local localPlayer = Players.LocalPlayer :: Player

local RemoteCatchController = {}

local started = false
local ghosts: { [Player]: Ghost } = {}
local frameConnection: RBXScriptConnection? = nil
local clock = 0

local function hide(ghost: Ghost)
	ghost.ball.Parent = nil
	ghost.beam.Enabled = false
end

local function onFrame(deltaTime: number)
	clock += deltaTime
	local camera = workspace.CurrentCamera
	local any = false
	for player, ghost in ghosts do
		if ghost.spot == nil then
			continue
		end
		any = true
		-- In a habitat the anchor is the one of this player, not of the other.
		local anchor = if SpotController.isGround(ghost.spot) then nil else SpotController.getAnchor(ghost.spot)
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		-- In space the alien floats in front of the ship of its catcher.
		local spot = Sites.spots.byId[ghost.spot]
		if spot and spot.site == "starsea" and root and root:IsA("BasePart") then
			anchor = root.CFrame * CFrame.new(0, -3, -22)
		end
		if
			anchor == nil
			or camera == nil
			or root == nil
			or not root:IsA("BasePart")
			or (anchor.Position - camera.CFrame.Position).Magnitude > VIEW_DISTANCE
		then
			hide(ghost)
			continue
		end
		local away = Vector3.new(root.Position.X - anchor.Position.X, 0, root.Position.Z - anchor.Position.Z)
		local side = if away.Magnitude > SIDE_OFFSET then away.Unit * SIDE_OFFSET else away * 0.5
		local bob = if Motion.isReduced() then 0 else math.abs(math.sin(clock * 4)) * 0.4
		ghost.ball.Position = anchor.Position + side + Vector3.new(0, 1.2 + bob, 0)
		ghost.start.Position = root.Position
		ghost.ball.Parent = Fx.folder()
		ghost.beam.Enabled = player:GetAttribute("CatchBeam") == true
	end
	if not any and frameConnection then
		frameConnection:Disconnect()
		frameConnection = nil
	end
end

local function refresh(player: Player, ghost: Ghost)
	local spot = player:GetAttribute("CatchSpot")
	ghost.spot = if type(spot) == "string" then spot else nil
	if ghost.spot == nil then
		hide(ghost)
		return
	end
	local rarityId = player:GetAttribute("CatchRarity")
	local rarity = if type(rarityId) == "string" then Rarities.byId[rarityId] else nil
	ghost.ball.Color = if rarity then rarity.color else WHITE
	local level = player:GetAttribute("BeamerLevel")
	local tier = Stats.tier("beamer", if type(level) == "number" then level else 0)
	ghost.beam.Color = ColorSequence.new(if tier then tier.color else WHITE)
	if frameConnection == nil then
		frameConnection = RunService.PreRender:Connect(onFrame)
	end
end

local function removePlayer(player: Player)
	local ghost = ghosts[player]
	if ghost == nil then
		return
	end
	ghosts[player] = nil
	for _, connection in ghost.connections do
		connection:Disconnect()
	end
	ghost.ball:Destroy()
	ghost.start:Destroy()
end

local function addPlayer(player: Player)
	if player == localPlayer or ghosts[player] then
		return
	end
	local ball = Fx.ball("OtherCatch", 1.8, WHITE, Enum.Material.Neon)
	ball.Transparency = 0.5
	local target = Instance.new("Attachment")
	target.Parent = ball
	local start, from = Fx.carrier("OtherCatchStart")
	local beam = Fx.beam(from, target)
	beam.Width0 = 0.2
	beam.Width1 = 1.2
	beam.Transparency = NumberSequence.new(0.6, 0.9)
	beam.Parent = start
	local ghost: Ghost = { ball = ball, start = start, beam = beam, connections = {}, spot = nil }
	ghosts[player] = ghost
	for _, attribute in { "CatchSpot", "CatchRarity" } do
		table.insert(
			ghost.connections,
			player:GetAttributeChangedSignal(attribute):Connect(function()
				refresh(player, ghost)
			end)
		)
	end
	refresh(player, ghost)
end

function RemoteCatchController.start()
	if started then
		return
	end
	started = true
	Players.PlayerAdded:Connect(addPlayer)
	Players.PlayerRemoving:Connect(removePlayer)
	for _, player in Players:GetPlayers() do
		addPlayer(player)
	end
end

return RemoteCatchController
