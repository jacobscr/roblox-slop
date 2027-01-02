--!strict
-- Shows the protective suit every player has bought, only on this client. The server writes SuitLevel; tier 0 is the avatar as it is.
-- Two layers: a classic shirt and trousers lie exactly on the body (Config/PaintIds.suits), and pieces that stand off hang on the limbs
-- (Util/SuitFit). Clothes of the avatar that would stick through are hidden and come back when the suit is taken off.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local StarPals = ReplicatedStorage.StarPals
local PaintIds = require(StarPals.Shared.Config.PaintIds)

local SuitFit = require(script.Parent.Parent.Util.SuitFit)

type Wearer = {
	player: Player,
	connections: { RBXScriptConnection },
	dirty: boolean,
	character: Model?,
	suit: Model?,
	shirt: Shirt?,
	pants: Pants?,
	undo: { () -> () },
}

local VIEW_DISTANCE = 140
local CHECK_EVERY = 0.5
local HIDDEN: { [Enum.AccessoryType]: boolean } = {
	[Enum.AccessoryType.Jacket] = true,
	[Enum.AccessoryType.Sweater] = true,
	[Enum.AccessoryType.Shirt] = true,
	[Enum.AccessoryType.TShirt] = true,
	[Enum.AccessoryType.Pants] = true,
	[Enum.AccessoryType.Shorts] = true,
	[Enum.AccessoryType.DressSkirt] = true,
	[Enum.AccessoryType.LeftShoe] = true,
	[Enum.AccessoryType.RightShoe] = true,
	[Enum.AccessoryType.Neck] = true,
	[Enum.AccessoryType.Shoulder] = true,
	[Enum.AccessoryType.Front] = true,
	[Enum.AccessoryType.Waist] = true,
}

local SuitController = {}

local started = false
local wearers: { [Player]: Wearer } = {}
local sinceCheck = 0

local function clear(wearer: Wearer)
	for index = #wearer.undo, 1, -1 do
		wearer.undo[index]()
	end
	table.clear(wearer.undo)
	wearer.suit, wearer.character, wearer.shirt, wearer.pants = nil, nil, nil, nil
end

-- Writes a picture into the shirt or the trousers of the avatar; a figure without any gets one for the time.
local function paint(wearer: Wearer, character: Model, class: "Shirt" | "Pants", field: string, picture: string): Instance
	local cloth = character:FindFirstChildOfClass(class :: any) :: any
	if cloth then
		local was = cloth[field]
		cloth[field] = picture
		table.insert(wearer.undo, function()
			cloth[field] = was
		end)
	else
		cloth = Instance.new(class :: any)
		cloth.Name = "SuitCloth"
		cloth[field] = picture
		cloth.Parent = character
		table.insert(wearer.undo, function()
			cloth:Destroy()
		end)
	end
	return cloth
end

local function hide(wearer: Wearer, character: Model)
	for _, one in character:GetChildren() do
		if one:IsA("Accessory") and HIDDEN[one.AccessoryType] then
			for _, part in one:GetDescendants() do
				if part:IsA("BasePart") and part.Transparency < 1 then
					local was = part.Transparency
					part.Transparency = 1
					table.insert(wearer.undo, function()
						part.Transparency = was
					end)
				end
			end
		elseif one:IsA("ShirtGraphic") then
			local was = one.Graphic
			one.Graphic = ""
			table.insert(wearer.undo, function()
				one.Graphic = was
			end)
		end
	end
end

local function build(wearer: Wearer, character: Model, name: string)
	local assets = StarPals:FindFirstChild("Assets")
	local suits = assets and assets:FindFirstChild("Suits")
	local template = suits and suits:FindFirstChild(name)
	local suit = template and SuitFit.dress(character, template)
	if suit == nil then
		return
	end
	table.insert(wearer.undo, function()
		suit:Destroy()
	end)
	local shirt, pants = PaintIds.suits[name .. "_shirt"], PaintIds.suits[name .. "_pants"]
	if shirt and pants then
		wearer.shirt = paint(wearer, character, "Shirt", "ShirtTemplate", shirt) :: Shirt
		wearer.pants = paint(wearer, character, "Pants", "PantsTemplate", pants) :: Pants
	end
	hide(wearer, character)
	suit.Parent = character
	wearer.suit, wearer.character = suit, character
end

-- The avatar may get new clothes or limbs while it stands there (HumanoidDescription, respawn).
local function worn(wearer: Wearer, character: Model): boolean
	local suit, shirt, pants = wearer.suit, wearer.shirt, wearer.pants
	return suit ~= nil
		and wearer.character == character
		and suit.Parent == character
		and (shirt == nil or shirt.Parent == character)
		and (pants == nil or pants.Parent == character)
end

local function check(wearer: Wearer, eye: Vector3)
	local player = wearer.player
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local tier = (player:GetAttribute("SuitLevel") :: number?) or 0
	local near = root ~= nil and root:IsA("BasePart") and (root.Position - eye).Magnitude < VIEW_DISTANCE
	if not near or tier < 1 or character == nil then
		if wearer.character then
			clear(wearer)
		end
		return
	end
	if wearer.dirty or not worn(wearer, character) then
		clear(wearer)
		build(wearer, character, `suit_{tier}`)
	end
	wearer.dirty = false
end

local function onHeartbeat(deltaTime: number)
	local camera = workspace.CurrentCamera
	if camera == nil then
		return
	end
	sinceCheck += deltaTime
	if sinceCheck < CHECK_EVERY then
		return
	end
	sinceCheck = 0
	for _, wearer in wearers do
		check(wearer, camera.CFrame.Position)
	end
end

local function add(player: Player)
	if wearers[player] then
		return
	end
	local wearer: Wearer = { player = player, connections = {}, dirty = true, character = nil, suit = nil, shirt = nil, pants = nil, undo = {} }
	wearers[player] = wearer
	table.insert(wearer.connections, player:GetAttributeChangedSignal("SuitLevel"):Connect(function()
		wearer.dirty = true
	end))
end

local function remove(player: Player)
	local wearer = wearers[player]
	if wearer then
		wearers[player] = nil
		for _, connection in wearer.connections do
			connection:Disconnect()
		end
		clear(wearer)
	end
end

function SuitController.start()
	if started then
		return
	end
	started = true
	for _, player in Players:GetPlayers() do
		add(player)
	end
	Players.PlayerAdded:Connect(add)
	Players.PlayerRemoving:Connect(remove)
	RunService.Heartbeat:Connect(onHeartbeat)
end

return SuitController
