--!strict
-- Shows star shards and golden capsules and picks them up when the player walks into them. The shard flies
-- to the player in the same frame; the server decides afterwards and a refused shard simply comes back.
-- One PreRender connection, at most MAX_VISIBLE shards drawn, all parts pooled.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Shards = require(Shared.Config.Shards)
local SpaceZones = require(Shared.Config.SpaceZones)
local Treats = require(Shared.Config.Treats)

local Net = require(script.Parent.Parent.Net) :: any
local State = require(script.Parent.Parent.State)
local Fx = require(script.Parent.Parent.Util.Fx)
local Motion = require(script.Parent.Parent.Util.Motion)
local Stock = require(script.Parent.Parent.Util.Stock)
local Cost = require(script.Parent.Parent.Util.Cost)
local Request = require(script.Parent.Parent.Util.Request)
local AudioController = require(script.Parent.AudioController)

export type CollectInfo = { amount: number, count: number, stardust: number }
export type CapsuleInfo = { treat: string, count: number, amount: number, found: number, total: number }

local N = Shards.numbers
local rgb = Color3.fromRGB

local MAX_VISIBLE = 40
local VIEW_RADIUS = 110
local NEAR_RADIUS = 45 -- farther shards turn only every third frame
local SPACE_VIEW, SPACE_NEAR, SPACE_SCALE = 600, 200, 3 -- a ship comes at 90 to 400 studs per second
local SCAN_SECONDS = 0.25
local PICKUP_HEIGHT = 6.5
local FLY_SECONDS = 0.24
local SEND_EVERY = 0.15
local MAX_TRIES = 3
local RETRY_AFTER = 1.5 -- seconds before a refused shard can be touched again
local SPIN, BOB, BOB_SPEED = 1.9, 0.28, 2.3
local GLINT_EVERY, GLINT_RADIUS = 0.22, 60
local COMBO_SECONDS, COMBO_STEP, COMBO_MAX = 1.6, 0.05, 10
local POPUP_SECONDS = 1.3

local SHARD_FRONT, SHARD_BACK = rgb(255, 206, 74), rgb(255, 226, 130) -- like the stardust icon; no Neon, it burned out to white
local GOLD, CREAM, INK = rgb(255, 214, 90), rgb(255, 250, 240), rgb(74, 62, 112)
local PLATE = Vector3.new(0.72, 2.3, 0.5) -- without the model: two crossed drops
local DIAGONAL = CFrame.Angles(0, 0, math.pi / 2)
local LEAN = CFrame.Angles(0, 0, math.rad(12))
local CAPSULE_TOP, CAPSULE_LOW = CFrame.new(0, 0.42, 0), CFrame.new(0, -0.42, 0)
local CAPSULE_BAND = CFrame.Angles(0, 0, math.rad(90))
local HIDDEN = CFrame.new(0, -300, 0) -- above FallenPartsDestroyHeight

type Item = {
	key: string, -- "s<id>" or "c<slot>"
	id: number,
	capsule: boolean,
	kind: string,
	position: Vector3,
	scale: number,
	awayUntil: number, -- clock; taken, comes back then
	diesAt: number,
	blockedUntil: number, -- refused a moment ago
	state: "idle" | "fly" | "asked",
	flight: number,
	flyFrom: Vector3,
	tries: number,
	distance: number,
	phase: number,
	parts: { BasePart }?,
}

local localPlayer = Players.LocalPlayer :: Player
local random = Random.new()

local ShardController = {}

ShardController.collected = Signal.new() :: Signal.Signal<CollectInfo> -- the server paid
ShardController.capsuleFound = Signal.new() :: Signal.Signal<CapsuleInfo>

local started = false
local clock = 0
local frame = 0
local calm = false
local inSpace = false -- the last list came from the Starsea
local nextScan, nextSend, nextGlint = 0, 0, 0
local items: { [string]: Item } = {}
local visible: { Item } = {}
local queue: { Item } = {}
local asking = false
local askingCapsule = false
local combo, comboUntil = 0, 0
local popupWanted = true
local capsuleToast = true

local shardPool: { { BasePart } } = {}
local capsulePool: { { BasePart } } = {}
local moveParts: { BasePart } = {}
local moveFrames: { CFrame } = {}
local candidates: { Item } = {}

local glintCarrier: Part? = nil
local glint: ParticleEmitter? = nil
local burstCarrier: Part? = nil
local burst: ParticleEmitter? = nil

local function move(part: BasePart, target: CFrame)
	table.insert(moveParts, part)
	table.insert(moveFrames, target)
end

-- Looks --------------------------------------------------------------------------

local function plate(name: string, color: Color3): Part
	return Fx.egg(name, PLATE, color, Enum.Material.SmoothPlastic)
end

-- Size and place of every piece of a model, by part. Parts without an entry are the simple shapes.
local modelSize: { [BasePart]: Vector3 } = {}
local modelOffset: { [BasePart]: Vector3 } = {}
local function fromStock(model: string, names: { string }): { BasePart }?
	local pieces = Stock.pieces(model, names)
	if pieces == nil then
		return nil
	end
	local parts: { BasePart } = {}
	for _, piece in pieces do
		piece.part.CastShadow = false
		modelSize[piece.part], modelOffset[piece.part] = piece.part.Size, piece.offset.Position
		table.insert(parts, piece.part)
	end
	return parts
end

local function newShard(): { BasePart }
	local parts = fromStock("star_shard", { "stone", "glow" })
	if parts then
		return parts
	end
	return { plate("StarShardFront", SHARD_FRONT), plate("StarShardBack", SHARD_BACK) }
end

local function newCapsule(): { BasePart }
	local parts = fromStock("golden_capsule", { "metal", "glass", "glow" })
	if parts then
		return parts
	end
	local band = Fx.ball("CapsuleBand", 1, INK, Enum.Material.SmoothPlastic)
	band.Shape = Enum.PartType.Cylinder
	return {
		Fx.egg("CapsuleTop", Vector3.new(1.5, 1.5, 1.5), GOLD, Enum.Material.SmoothPlastic),
		Fx.egg("CapsuleLow", Vector3.new(1.5, 1.5, 1.5), CREAM, Enum.Material.SmoothPlastic),
		band,
	}
end

local function setSize(item: Item, parts: { BasePart }, factor: number)
	local scale = item.scale * factor
	if modelSize[parts[1]] then
		for _, part in parts do
			part.Size = modelSize[part] * scale
		end
	elseif item.capsule then
		parts[1].Size = Vector3.new(1.5, 1.3, 1.5) * scale
		parts[2].Size = Vector3.new(1.5, 1.3, 1.5) * scale
		parts[3].Size = Vector3.new(0.32, 1.62, 1.62) * scale
	else
		parts[1].Size = PLATE * scale
		parts[2].Size = PLATE * (scale * 0.92)
	end
end

local function pose(item: Item, parts: { BasePart }, root: CFrame, factor: number)
	if modelOffset[parts[1]] then
		for _, part in parts do
			move(part, root * CFrame.new(modelOffset[part] * (item.scale * factor)))
		end
	elseif item.capsule then
		local lift = item.scale * factor
		move(parts[1], root * CFrame.new(CAPSULE_TOP.Position * lift))
		move(parts[2], root * CFrame.new(CAPSULE_LOW.Position * lift))
		move(parts[3], root * CAPSULE_BAND)
	else
		move(parts[1], root)
		move(parts[2], root * DIAGONAL)
	end
end

local function show(item: Item)
	if item.parts then
		return
	end
	local pool = if item.capsule then capsulePool else shardPool
	local parts = table.remove(pool) or (if item.capsule then newCapsule() else newShard())
	setSize(item, parts, 1)
	for _, part in parts do
		part.CFrame = CFrame.new(item.position)
		part.Parent = Fx.folder()
	end
	item.parts = parts
	table.insert(visible, item)
end

-- The parts stay in the world, far below: parenting is dearer than moving.
local function hide(item: Item)
	local parts = item.parts
	if parts == nil then
		return
	end
	item.parts = nil
	local index = table.find(visible, item)
	if index then
		visible[index] = visible[#visible]
		visible[#visible] = nil
	end
	for _, part in parts do
		part.CFrame = HIDDEN
	end
	table.insert(if item.capsule then capsulePool else shardPool, parts)
end

local function buildEmitters()
	local first = Fx.carrier("ShardGlint")
	local twinkle = Fx.emitter("Glint", first, {
		texture = nil,
		size = 0.5,
		lifetime = 0.8,
		speed = 0.8,
		gravity = -1,
		glow = 1,
		fade = 0.1,
	})
	glintCarrier, glint = first, twinkle
	local second = Fx.carrier("ShardBurst")
	local pop = Fx.emitter("Burst", second, {
		texture = nil,
		size = 0.45,
		lifetime = 0.5,
		speed = 9,
		gravity = 14,
		glow = 1,
		fade = 0,
	})
	burstCarrier, burst = second, pop
end

local function sparkle(position: Vector3, color: Color3, count: number)
	local carrier, emitter = burstCarrier, burst
	if carrier and emitter then
		carrier.Position = position
		emitter.Color = ColorSequence.new(color)
		emitter:Emit(if calm then math.ceil(count / 2) else count)
	end
end

-- "+3" over the head ------------------------------------------------------------------

local popup: BillboardGui? = nil
local popupLabel: TextLabel? = nil
local popupScale: UIScale? = nil
local popupAmount, popupUntil, popupKick = 0, 0, 0

local function addPopup(amount: number, root: BasePart?)
	if not popupWanted or root == nil then
		return
	end
	local gui, label = popup, popupLabel
	if gui == nil or label == nil then
		local board = Instance.new("BillboardGui")
		board.Name = "StardustPopup"
		board.ResetOnSpawn = false
		board.AlwaysOnTop = true
		board.LightInfluence = 0
		board.Size = UDim2.fromOffset(160, 40)
		board.StudsOffsetWorldSpace = Vector3.new(0, 4.6, 0)
		local text = Instance.new("TextLabel")
		text.Name = "Amount"
		text.Size = UDim2.fromScale(1, 1)
		text.BackgroundTransparency = 1
		text.FontFace = Font.new("rbxasset://fonts/families/FredokaOne.json")
		text.TextSize = 26
		text.TextColor3 = CREAM
		text.Parent = board
		local stroke = Instance.new("UIStroke")
		stroke.Color = INK
		stroke.Thickness = 2.5
		stroke.Parent = text
		local scale = Instance.new("UIScale")
		scale.Parent = text
		board.Parent = localPlayer:WaitForChild("PlayerGui")
		gui, label = board, text
		popup, popupLabel, popupScale = board, text, scale
	end
	popupAmount = (if clock < popupUntil then popupAmount else 0) + amount
	popupUntil = clock + POPUP_SECONDS
	popupKick = 1;
	(label :: TextLabel).Text = `★ +{popupAmount}`;
	(gui :: BillboardGui).Adornee = root;
	(gui :: BillboardGui).Enabled = true
end

local function updatePopup(deltaTime: number)
	local gui, scale = popup, popupScale
	if gui == nil or scale == nil or not gui.Enabled then
		return
	end
	if clock >= popupUntil then
		gui.Enabled = false
		return
	end
	popupKick = math.max(0, popupKick - deltaTime * 5)
	scale.Scale = if calm then 1 else 1 + popupKick * 0.35
end

-- Items ---------------------------------------------------------------------------------

local function forget(item: Item)
	hide(item)
	items[item.key] = nil
end

local function restore(item: Item)
	hide(item) -- it may be small and half way to the player; the next scan shows it again
	item.state = "idle"
	item.tries = 0
	item.flight = 0
	item.blockedUntil = clock + RETRY_AFTER
end

-- Taken for good or for a while. A shard that is still flying finishes its flight first.
local function takeAway(item: Item, seconds: number)
	item.tries = 0
	item.awayUntil = clock + seconds
	if item.state ~= "fly" then
		item.state = "idle"
		hide(item)
	end
end

local function putItem(key: string, id: number, capsule: boolean, kind: string, position: Vector3): Item
	local def = N.kinds.byId[kind]
	local item: Item = {
		key = key,
		id = id,
		capsule = capsule,
		kind = kind,
		position = position,
		scale = (if def and not capsule then def.scale else 1) * (if inSpace then SPACE_SCALE else 1),
		awayUntil = 0,
		diesAt = math.huge,
		blockedUntil = 0,
		state = "idle",
		flight = 0,
		flyFrom = position,
		tries = 0,
		distance = math.huge,
		phase = (position.X * 0.7 + position.Z * 1.3) % (2 * math.pi), -- a trail moves as a wave
		parts = nil,
	}
	items[key] = item
	return item
end

local function addInfos(list: any)
	if type(list) ~= "table" then
		return
	end
	for _, info in list do
		if type(info) == "table" and type(info.id) == "number" and typeof(info.position) == "Vector3" then
			local key = "s" .. info.id
			local old = items[key]
			if old then
				forget(old)
			end
			local item = putItem(key, info.id, false, tostring(info.kind), info.position)
			if type(info.left) == "number" then
				item.awayUntil = clock + info.left
			end
			if type(info.life) == "number" then
				item.diesAt = clock + info.life
			end
		end
	end
end

local function onSync(siteId: any, list: any, open: any)
	inSpace = siteId == SpaceZones.siteId
	for _, item in table.clone(visible) do
		hide(item)
	end
	table.clear(items)
	table.clear(queue)
	addInfos(list)
	if type(open) == "table" then
		for _, capsule in open do
			if type(capsule) == "table" and type(capsule.slot) == "number" and typeof(capsule.position) == "Vector3" then
				putItem("c" .. capsule.slot, capsule.slot, true, "capsule", capsule.position)
			end
		end
	end
	nextScan = 0
end

local function getRoot(): BasePart?
	local character = localPlayer.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		return root
	end
	return nil
end

-- Talking to the server ------------------------------------------------------------------

local function settleReply(list: any, isGot: boolean)
	if type(list) ~= "table" then
		return
	end
	for _, entry in list do
		local item = if type(entry) == "table" then items["s" .. tostring(entry.id)] else nil
		if item == nil or type(entry.left) ~= "number" then
			continue
		end
		if entry.left == 0 and not isGot then
			restore(item)
		else
			takeAway(item, if entry.left < 0 then math.huge else entry.left)
		end
	end
end

local function sendBatch()
	local batch: { Item } = {}
	local ids: { number } = {}
	while #queue > 0 and #batch < N.maxBatch do
		local item = table.remove(queue, 1) :: Item
		if items[item.key] == item then
			item.tries += 1
			table.insert(batch, item)
			table.insert(ids, item.id)
		end
	end
	if #ids == 0 then
		return
	end
	asking = true
	local reply = Request.call("Shard.Collect", ids)
	asking = false
	nextSend = clock + SEND_EVERY
	settleReply(reply.got, true)
	settleReply(reply.missed, false)
	if reply.got == nil and reply.missed == nil then
		-- The call itself failed (too many calls, loading, flying): the shards were not looked at.
		for _, item in batch do
			if items[item.key] ~= item then
				continue
			elseif item.tries < MAX_TRIES and reply.error == "rate" then
				table.insert(queue, item)
			else
				restore(item)
			end
		end
		nextSend = clock + 0.6
	end
	if reply.ok and type(reply.amount) == "number" and type(reply.got) == "table" then
		addPopup(reply.amount, getRoot())
		ShardController.collected:Fire({
			amount = reply.amount,
			count = #reply.got,
			stardust = if type(reply.stardust) == "number" then reply.stardust else State.getStardust(),
		})
	end
end

local function openCapsule(item: Item)
	askingCapsule = true
	local reply = Request.call("Capsule.Collect", item.id)
	askingCapsule = false
	if items[item.key] ~= item then
		return -- a new list arrived meanwhile
	end
	if reply.ok then
		takeAway(item, math.huge)
		AudioController.play("world.capsule")
		AudioController.haptic("success")
		local treat = Treats.byId[reply.treat]
		if capsuleToast then
			State.showToast("success", "world.capsule", {
				found = reply.found,
				total = reply.total,
				count = reply.count,
				name = if treat then treat.name else "",
			})
			addPopup(reply.amount, getRoot())
		end
		ShardController.capsuleFound:Fire({
			treat = reply.treat,
			count = reply.count,
			amount = reply.amount,
			found = reply.found,
			total = reply.total,
		})
	elseif reply.error == "claimed" or reply.error == "none" then
		forget(item)
	else
		restore(item)
	end
end

local function grab(item: Item)
	item.state = "fly"
	item.flight = 0
	item.flyFrom = item.position
	combo = if clock < comboUntil then math.min(combo + 1, COMBO_MAX) else 0
	comboUntil = clock + COMBO_SECONDS
	if item.capsule then
		AudioController.play("world.shard", { speed = 0.8 })
		task.spawn(openCapsule, item)
	else
		-- Every shard of a run sounds a little higher.
		AudioController.play("world.shard", { speed = 1 + combo * COMBO_STEP })
		table.insert(queue, item)
	end
end

-- Every frame ------------------------------------------------------------------------------

local function byDistance(a: Item, b: Item): boolean
	return a.distance < b.distance
end

local function isPresent(item: Item): boolean
	return clock >= item.awayUntil and clock < item.diesAt
end

local function scan(viewer: Vector3)
	calm = Motion.isReduced()
	table.clear(candidates)
	for _, item in items do
		if clock >= item.diesAt and item.state == "idle" then
			forget(item)
			continue
		end
		item.distance = (item.position - viewer).Magnitude
		if item.state == "idle" and isPresent(item) and item.distance < (if inSpace then SPACE_VIEW else VIEW_RADIUS) then
			table.insert(candidates, item)
		elseif item.state == "idle" then
			hide(item)
		end
	end
	table.sort(candidates, byDistance)
	for index = #candidates, 1, -1 do
		if index > MAX_VISIBLE then
			hide(candidates[index])
		else
			show(candidates[index])
		end
	end
end

local function updateItem(item: Item, parts: { BasePart }, index: number, root: BasePart?, deltaTime: number)
	if item.state == "fly" then
		item.flight += deltaTime / FLY_SECONDS
		local target = if root then root.Position + Vector3.new(0, 0.5, 0) else item.flyFrom
		if item.flight >= 1 then
			item.state = if item.awayUntil > clock then "idle" else "asked" -- the answer may already be here
			sparkle(target, if item.capsule then GOLD else SHARD_FRONT, if item.capsule then 18 else 5)
			hide(item)
			return
		end
		local t = item.flight * item.flight
		local factor = 1 - t * 0.75
		local position = if calm then item.flyFrom else Fx.arc(item.flyFrom, target, 1.2, t)
		setSize(item, parts, factor)
		pose(item, parts, CFrame.new(position) * CFrame.Angles(0, item.phase + item.flight * 6, 0), factor)
		return
	end
	if item.distance > (if inSpace then SPACE_NEAR else NEAR_RADIUS) and (frame + index) % 3 ~= 0 then
		return
	end
	if calm then
		pose(item, parts, CFrame.new(item.position) * CFrame.Angles(0, item.phase, 0) * LEAN, 1)
		return
	end
	local height = math.sin(clock * BOB_SPEED + item.phase) * BOB
	local turn = CFrame.Angles(0, clock * SPIN + item.phase, 0)
	pose(item, parts, CFrame.new(item.position + Vector3.new(0, height, 0)) * turn * LEAN, 1)
end

local function tryPickup(item: Item, position: Vector3)
	if item.state ~= "idle" or clock < item.blockedUntil or not isPresent(item) then
		return
	end
	if item.capsule and askingCapsule then
		return
	end
	if inSpace then
		if (item.position - position).Magnitude <= SpaceZones.shards.pickup then
			grab(item)
		end
		return
	end
	local dx, dz = item.position.X - position.X, item.position.Z - position.Z
	local reach = if item.capsule then N.capsulePickup else N.pickup
	if dx * dx + dz * dz <= reach * reach and math.abs(item.position.Y - position.Y) <= PICKUP_HEIGHT then
		grab(item)
	end
end

local function twinkle()
	local carrier, emitter = glintCarrier, glint
	if clock < nextGlint or carrier == nil or emitter == nil or #visible == 0 then
		return
	end
	nextGlint = clock + (if calm then GLINT_EVERY * 3 else GLINT_EVERY)
	local item = visible[random:NextInteger(1, #visible)]
	if item.distance < GLINT_RADIUS and item.state == "idle" then
		carrier.Position = item.position
		emitter.Color = ColorSequence.new(if item.capsule then GOLD else CREAM)
		emitter:Emit(1)
	end
end

local function onFrame(deltaTime: number)
	local step = math.min(deltaTime, 0.1)
	clock += step
	frame += 1
	local root = getRoot()
	local camera = workspace.CurrentCamera
	local viewer = if root then root.Position elseif camera then camera.CFrame.Position else nil
	if viewer and clock >= nextScan then
		nextScan = clock + SCAN_SECONDS
		scan(viewer)
	end
	-- Backwards: hide() swaps the last one into the free place.
	for index = #visible, 1, -1 do
		local item = visible[index]
		local parts = item.parts
		if parts then
			if root then
				tryPickup(item, root.Position)
			end
			updateItem(item, parts, index, root, step)
		end
	end
	if #moveParts > 0 then
		workspace:BulkMoveTo(moveParts :: { any }, moveFrames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moveParts)
		table.clear(moveFrames)
	end
	twinkle()
	updatePopup(step)
	if #queue > 0 and not asking and clock >= nextSend then
		task.spawn(sendBatch)
	end
end

-- false when the HUD shows the gain itself.
function ShardController.setPopupEnabled(enabled: boolean)
	popupWanted = enabled
	if not enabled and popup then
		popup.Enabled = false
	end
end

-- false = the UI celebrates a capsule itself (capsuleFound).
function ShardController.setCapsuleToast(enabled: boolean)
	capsuleToast = enabled
end

function ShardController.start()
	if started then
		return
	end
	started = true
	buildEmitters()
	Net.on("Shard.Sync", onSync)
	Net.on("Shard.Spawn", function(_siteId: any, list: any)
		addInfos(list)
		nextScan = 0
	end)
	RunService.PreRender:Connect(Cost.wrap("Shard", onFrame))
end

return ShardController
