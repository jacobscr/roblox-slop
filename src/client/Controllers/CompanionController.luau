--!strict
-- Shows the companion alien of every player, only on this client. The server writes the player attributes
-- CompanionAlien, CompanionSize, CompanionShiny, CompanionVariant and, always last, CompanionId.
-- CompanionId == nil means no companion.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local Sites = require(Shared.Config.Sites)

local AlienModels = require(script.Parent.Parent.Util.AlienModels)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)

type Follower = {
	player: Player,
	connection: RBXScriptConnection?,
	id: string?, -- CompanionId that `built` shows
	dirty: boolean,
	built: AlienModels.Built?,
	motion: string,
	position: Vector3,
	yaw: number,
	ground: number, -- height of the floor below it
	groundAt: number, -- clock of the next floor check
	skipped: number, -- seconds not simulated yet (far followers update less often)
	phase: number, -- so that a group does not bounce in step
}

local CULL_DISTANCE = 150
local NEAR_DISTANCE = 60 -- beyond this only every third frame
local SNAP_DISTANCE = 50 -- teleports and flights
local MAX_HEIGHT = 4.5 -- studs; a giant stays smaller than its owner
local OFFSET = CFrame.new(3, 0, 3.2) -- right behind the owner
local FOLLOW_SPEED = 5
local TURN_SPEED = 8
local GROUND_EVERY = 0.25

local CompanionController = {}

local started = false
local followers: { [Player]: Follower } = {}
local clock = 0
local frame = 0
local rayParams = RaycastParams.new()

local function removeModel(follower: Follower)
	if follower.built then
		follower.built.model:Destroy()
		follower.built = nil
	end
	follower.id = nil
end

-- Builds what the attributes ask for. Returns false when there is nothing to show.
local function buildModel(follower: Follower, root: BasePart): boolean
	removeModel(follower)
	follower.dirty = false
	local player = follower.player
	local id = player:GetAttribute("CompanionId")
	local alienId = player:GetAttribute("CompanionAlien")
	local alien = if type(alienId) == "string" then Aliens.byId[alienId] else nil
	if type(id) ~= "string" or alien == nil then
		return false
	end
	local size = player:GetAttribute("CompanionSize")
	local site = Sites.byId[alien.site]
	local built = AlienModels.build(alien.look, {
		size = if type(size) == "string" then size else "normal",
		shiny = player:GetAttribute("CompanionShiny") == true,
		weatherVariant = if player:GetAttribute("CompanionVariant") and site then site.weather else nil,
	})
	-- Building may yield once; the player may be gone or have picked another one meanwhile.
	if followers[player] ~= follower or player:GetAttribute("CompanionId") ~= id then
		built.model:Destroy()
		follower.dirty = true
		return false
	end
	if built.size.Y > MAX_HEIGHT then
		local factor = MAX_HEIGHT / built.size.Y
		built.model:ScaleTo(built.scale * factor)
		built.lift *= factor
	end
	built.model.Name = "Companion"
	follower.built = built
	follower.id = id
	follower.motion = alien.look.motion
	follower.position = (root.CFrame * OFFSET).Position
	follower.ground = follower.position.Y - 3
	follower.groundAt = 0
	return true
end

local function checkGround(follower: Follower, root: BasePart)
	if clock < follower.groundAt then
		return
	end
	follower.groundAt = clock + GROUND_EVERY
	local from = Vector3.new(follower.position.X, root.Position.Y + 2, follower.position.Z)
	local hit = workspace:Raycast(from, Vector3.new(0, -16, 0), rayParams)
	follower.ground = if hit then hit.Position.Y else root.Position.Y - 3
end

local function move(follower: Follower, built: AlienModels.Built, root: BasePart, deltaTime: number)
	local look = root.CFrame.LookVector
	local flatLook = Vector3.new(look.X, 0, look.Z)
	if flatLook.Magnitude < 0.01 then
		flatLook = Vector3.new(0, 0, -1)
	end
	local target = (CFrame.lookAt(root.Position, root.Position + flatLook) * OFFSET).Position
	checkGround(follower, root)

	local before = follower.position
	if (target - before).Magnitude > SNAP_DISTANCE then
		follower.position = target
		follower.groundAt = 0
		checkGround(follower, root)
		before = Vector3.new(target.X, follower.ground, target.Z)
	end
	local follow = 1 - math.exp(-FOLLOW_SPEED * deltaTime)
	local wanted = Vector3.new(target.X, follower.ground, target.Z)
	local position = before:Lerp(wanted, follow)
	follower.position = position

	local stepX = position.X - before.X
	local stepZ = position.Z - before.Z
	local speed = math.sqrt(stepX * stepX + stepZ * stepZ) / math.max(deltaTime, 1e-3)
	-- Walking: look where it goes. Standing: look where the owner looks.
	local wantedYaw = if speed > 1.5 then math.atan2(-stepX, -stepZ) else math.atan2(-flatLook.X, -flatLook.Z)
	local difference = (wantedYaw - follower.yaw + math.pi) % (2 * math.pi) - math.pi
	follower.yaw += difference * (1 - math.exp(-TURN_SPEED * deltaTime))

	local pivot = CFrame.new(position) * CFrame.Angles(0, follower.yaw, 0)
	if not Motion.isReduced() then
		pivot *= Motion.offset(follower.motion, clock + follower.phase, math.clamp(0.6 + speed / 16, 0.6, 1.6))
	end
	built.model:PivotTo(pivot * CFrame.new(0, built.lift, 0))
end

local function onFrame(deltaTime: number)
	clock += deltaTime
	frame += 1
	local camera = workspace.CurrentCamera
	if camera == nil then
		return
	end
	local eye = camera.CFrame.Position
	local mayBuild = true -- one new model per frame at most
	for player, follower in followers do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root == nil or not root:IsA("BasePart") then
			if follower.built then
				follower.built.model.Parent = nil
			end
			continue
		end
		local distance = (root.Position - eye).Magnitude
		if distance > CULL_DISTANCE then
			if follower.built then
				follower.built.model.Parent = nil
			end
			continue
		end
		if follower.dirty then
			if not mayBuild then
				continue
			end
			mayBuild = false
			follower.dirty = false
			task.spawn(buildModel, follower, root)
		end
		local built = follower.built
		if built == nil then
			continue
		end
		follower.skipped += deltaTime
		if distance > NEAR_DISTANCE and frame % 3 ~= 0 and built.model.Parent ~= nil then
			continue
		end
		local elapsed = math.min(follower.skipped, 0.25)
		follower.skipped = 0
		move(follower, built, root, elapsed)
		if built.model.Parent == nil then
			built.model.Parent = Fx.folder()
		end
	end
end

local function addPlayer(player: Player)
	if followers[player] then
		return
	end
	local follower: Follower = {
		player = player,
		connection = nil,
		id = nil,
		dirty = true,
		built = nil,
		motion = "wobble",
		position = Vector3.zero,
		yaw = 0,
		ground = 0,
		groundAt = 0,
		skipped = 0,
		phase = (player.UserId % 100) * 0.13,
	}
	follower.connection = player:GetAttributeChangedSignal("CompanionId"):Connect(function()
		follower.dirty = true
	end)
	followers[player] = follower
end

local function removePlayer(player: Player)
	local follower = followers[player]
	if follower == nil then
		return
	end
	followers[player] = nil
	if follower.connection then
		follower.connection:Disconnect()
	end
	removeModel(follower)
end

function CompanionController.start()
	if started then
		return
	end
	started = true
	rayParams.FilterType = Enum.RaycastFilterType.Exclude
	rayParams.FilterDescendantsInstances = { Fx.folder() }
	rayParams.RespectCanCollide = true
	Players.PlayerAdded:Connect(addPlayer)
	Players.PlayerRemoving:Connect(removePlayer)
	for _, player in Players:GetPlayers() do
		addPlayer(player)
	end
	RunService.PreRender:Connect(onFrame)
end

-- The model of a player's companion right now, for example to point a camera at it.
function CompanionController.getModel(player: Player): Model?
	local follower = followers[player]
	return if follower and follower.built then follower.built.model else nil
end

return CompanionController
