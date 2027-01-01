--!strict
-- Pip Village, the first quarter of Bubble Meadow: elder tree, signal tower, landing terrace, kiosk, index board, market, pod
-- houses, bridges and the two catch spots. Models: tools/model/quarter_village.py, quarter_terraces.py and outpost.py.
-- Local studs, y comes from the ground unless a landmark needs its exact height.

local CollectionService = game:GetService("CollectionService")

local Kit = require(script.Parent.Kit)
local Field = require(script.Parent.Field)
local Lively = require(script.Parent.Lively)
local Models = require(script.Parent.Models)
local Ground = require(script.Parent.MeadowGround)
local Place = require(script.Parent.Place)

type Context = Kit.Context
local v3 = Vector3.new
local rgb = Color3.fromRGB

local Village = {} :: any

Village.SPAWN = { x = -4, z = 66, yaw = -12 }
local PALE = rgb(238, 232, 214)

-- Every thing here has somebody who put it there (docs/STIL.md, Platzierung): name, x, z, yaw, options.
-- `keep` = room around it where nothing grows. `lights` = anchor, range, brightness.
type Item = { any }
Village.ITEMS = {
	{ "bench_log", -8.5, 56.2, 75, { keep = 4 } }, -- to wait for friends at the arrival place
	{ "village_pump", 23, 41.2, 75, { keep = 6 } }, -- water for everybody, in the middle, between kiosk and main way
	{ "trial_beds", 24, 73.5, 0, { keep = 8 } }, -- seeds from the other meadows, tried out below the market
	{ "cook_place", 62, 84.5, -12, { keep = 10, lights = { { "lamp_table", 22, 0.9 } } } }, -- the residents eat here, between market and houses
	{ "market_store", 38, 113.2, 0, { keep = 6 } }, -- stock behind the stalls
	{ "laundry_line", 48.5, 117, 0, { keep = 6 } }, -- of the second pod house
	{ "pond_lab", 42.5, -19, -100, { keep = 7 } }, -- samples out of the pond
	{ "tower_power", -64.5, -52, 180, { keep = 8 } }, -- current for the signal tower
	-- arrival
	{ "port_workshop", -84, 31, -90, { keep = 8 } }, -- rockets are mended beside the field
	{ "port_freight", -86, 22, -90, { keep = 5 } }, -- what came last, ready to be carried to the market
	{ "port_tap", -56, -19, 180, { keep = 7 } }, -- fuel, at the quiet end of the field
	{ "arrival_board", -62.5, 57, 0, { keep = 5, lights = { { "lamp", 20, 0.9 } } } }, -- map for whoever comes off the field
	-- light where somebody has to see the step or the fork
	{ "lamp_hook", -15, 57, 90, { keep = 3, lights = { { "lamp", 22, 0.9 } } } }, -- bridge to the landing field
	{ "lamp_stone", 10.5, 75, 0, { keep = 3, lights = { { "lamp", 16, 0.8 } } } }, -- fork of the market way
	{ "lamp_hook", 20.5, 21.5, 0, { keep = 3, lights = { { "lamp", 22, 0.9 } } } }, -- bridge over the brook
} :: { Item }

local function put(context: Context, parent: Instance, item: Item): Place.Placed?
	local options = item[5] or {}
	if not Place.has(item[1]) then
		Kit.warn(context, "no model " .. item[1])
		return nil
	end
	local at = Place.stand(context, item[1], item[2], item[3], item[4], -0.05)
	local placed = Place.model(context, parent, item[1], at, { near = true, lights = options.lights, skip = { "sock" } })
	if item[1] == "port_tap" then -- the windsock hangs in the wind of the valley
		local sock = placed.anchor("sock").Position
		local part = Models.put(placed.model, "port_tap_sock", CFrame.lookAt(sock, sock + v3(0.55, -0.15, 0.8)), 1, {})
		part.Name = "sock"
	end
	return placed
end

-- Landing field -----------------------------------------------------------------

-- One field on stilts over the slope to the brook, with two stands: one for the players, one for the visitors (Config/Traffic).
-- The field lies free: nothing else stands on it, the ground is lower everywhere.
Village.FIELD = { x = -52, y = 10.7, z = 10 }

local function field(context: Context, parent: Instance, rocketLevel: number)
	local at = Kit.at(context.origin + v3(Village.FIELD.x, Village.FIELD.y, Village.FIELD.z), 0)
	local placed = Place.model(context, parent, "landing_deck", at, { lights = { { "lamp_1", 24, 0.9 }, { "lamp_3", 28, 1 }, { "lamp_4", 28, 1 } } })
	placed.model.Name = "LandingDeck"
	local stand = placed.anchor("stand_1")
	Field.pad(context, context.container, "LandingPad", "LandingPad", stand, 10.5)
	local own = stand * CFrame.Angles(0, math.rad(-60), 0)
	local rocket = Kit.model(context.container, "Rocket")
	local hitbox = Kit.carrier(rocket, "Hitbox", own * CFrame.new(0, 6, 0), v3(6, 12, 6))
	hitbox.CanCollide = true
	local promptPart = Kit.carrier(rocket, "PromptPart", own * CFrame.new(0, 4, -5))
	Kit.prompt(promptPart, { name = "StarMap", action = "Star Map", object = "Rocket", distance = 12 })
	local visual = Place.model(context, rocket, "rocket", own, {}).model
	visual.Name = "Visual"
	visual:SetAttribute("RocketLevel", rocketLevel)
	Kit.setPivot(rocket, hitbox, own)
end

-- Kiosk and index ---------------------------------------------------------------

local function kiosk(context: Context, parent: Instance)
	local at = Place.stand(context, "kiosk", 40, 49, 110)
	local placed = Place.model(context, parent, "kiosk", at, { lights = { { "lamp", 22, 0.9 } } })
	local model = placed.model
	model.Name = "Kiosk"
	CollectionService:AddTag(model, "Kiosk")
	local sell = Kit.carrier(model, "SellPrompt", placed.anchor("sell"))
	Kit.prompt(sell, { name = "Sell", action = "Sell", object = "Pip's Kiosk", distance = 12 })
	local upgrade = Kit.carrier(model, "UpgradePrompt", placed.anchor("upgrade"))
	Kit.prompt(upgrade, {
		name = "Upgrade", action = "Upgrade", object = "Pip's Kiosk", distance = 12, key = Enum.KeyCode.F, gamepad = Enum.KeyCode.ButtonY,
	})
	Place.sign(model, "SignPlate", placed.anchor("sign"), Vector2.new(7, 2.2), "SHOP", PALE)
	local bot = Place.model(context, model, "pip_bot", placed.anchor("robot") * CFrame.new(1.2, 0, 2.6), {})
	for name, part in bot.pieces do
		if string.find(name, "_head$") then
			part:SetAttribute("PipHead", true)
		end
	end
end

local function index(context: Context, parent: Instance)
	local at = Place.stand(context, "index_board", 57, 54, 122)
	local placed = Place.model(context, parent, "index_board", at, {})
	local model = placed.model
	model.Name = "IndexBoard"
	local gui = Place.sign(model, "PageLeft", placed.anchor("page_left") * CFrame.Angles(0, math.rad(-16), 0), Vector2.new(4.6, 6.4), "ALIEN\nBOOK", rgb(70, 58, 46))
	local title = gui:FindFirstChild("Title") :: TextLabel
	title.Position, title.Size = UDim2.fromScale(0.08, 0.1), UDim2.fromScale(0.84, 0.36)
	Place.sign(model, "PageRight", placed.anchor("page_right") * CFrame.Angles(0, math.rad(16), 0), Vector2.new(4.6, 4.4), "? ? ?\n? ? ?\n? ? ?", rgb(70, 58, 46))
	local prompt = Kit.carrier(model, "PromptPart", placed.anchor("prompt"))
	Kit.prompt(prompt, { name = "AlienBook", action = "Alien Book", object = "Collection", distance = 10 })
end

-- Landmarks ---------------------------------------------------------------------

local function elder(context: Context, parent: Instance)
	local at = Kit.at(context.origin + v3(16, 16, -66), 174)
	local placed = Place.model(context, parent, "elder_tree", at, { lights = { { "lamp_2", 26, 1 }, { "lamp_4", 26, 0.9 }, { "lamp_7", 24, 0.8 } } })
	placed.model.Name = "Landmark"
	placed.model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	Village.elder = placed
end

local function tower(context: Context, parent: Instance)
	local at = Place.stand(context, "signal_tower", -46, -46, -166)
	local placed = Place.model(context, parent, "signal_tower", at, { skip = { "hand_hour_metal", "hand_minute_metal" }, lights = { { "lamp_top", 30, 1.2 } } })
	placed.model.Name = "SignalTower"
	placed.model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	for _, side in { "clock_front", "clock_back" } do
		for hand, speed in { hand_hour_metal = -0.5, hand_minute_metal = -6 } do
			local part = Place.model(context, placed.model, "signal_tower", placed.anchor(side), { only = { hand }, solid = false }).pieces[hand]
			if part then
				Lively.move(part, { motion = "spin", axis = "Z", speed = speed, range = 160 })
			end
		end
	end
	local ladder = Instance.new("TrussPart")
	ladder.Name = "Ladder"
	ladder.Anchored, ladder.Transparency, ladder.CastShadow = true, 1, false
	ladder.Size = v3(2, 22, 2)
	ladder.CFrame = placed.anchor("ladder_foot") * CFrame.new(0, 11, 0)
	ladder.Parent = placed.model
	Village.tower = placed
end

-- Market and houses -------------------------------------------------------------

local function market(context: Context, parent: Instance)
	local folder = Kit.folder(parent, "Market")
	for number, x in { 31.8, 46.5 } do
		local at = Place.ground(context, x, 97, 90)
		Place.model(context, folder, "market_awning", at, { lights = { { "lamp_2", 22, 0.9 } } })
		for side = -1, 1, 2 do
			local name = if (number + side) % 4 < 2 then "market_stall_a" else "market_stall_b"
			local stall = at * CFrame.new(10.6 * side, 0, 0) * CFrame.Angles(0, math.rad(90 * side), 0)
			local low = math.huge -- its four feet stand on uneven ground: the lowest one counts
			for _, corner in { v3(-5, 0, -3), v3(5, 0, -3), v3(-5, 0, 4), v3(5, 0, 4) } do
				local foot = stall * corner - context.origin
				low = math.min(low, (Kit.ground(context, foot.X, foot.Z)).Y)
			end
			Place.model(context, folder, name, CFrame.new(stall.X, math.max(low, stall.Y - 1.4) + 0.05, stall.Z) * stall.Rotation, {})
		end
	end
end

local function houses(context: Context, parent: Instance)
	for _, one in { { 79, 31, -35 }, { 69, 105, 64 } } do
		local placed = Place.model(context, parent, "pod_house", Place.stand(context, "pod_house", one[1], one[2], one[3]), { lights = { { "lamp_porch", 18, 0.8 } } })
		local smoke = Kit.carrier(placed.model, "Smoke", placed.anchor("smoke"), v3(0.6, 0.2, 0.6))
		local puffs = Instance.new("ParticleEmitter")
		puffs.Texture = "rbxasset://textures/particles/smoke_main.dds"
		puffs.Rate, puffs.Lifetime, puffs.Speed = 2, NumberRange.new(4, 7), NumberRange.new(1, 1.8)
		puffs.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 3.6) })
		puffs.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.15, 0.72), NumberSequenceKeypoint.new(1, 1) })
		puffs.Color = ColorSequence.new(rgb(206, 208, 206))
		puffs.LightInfluence, puffs.Acceleration, puffs.RotSpeed = 1, v3(0.5, 0.15, 0.2), NumberRange.new(-12, 12)
		puffs.Parent = smoke
	end
end

-- Bridges -----------------------------------------------------------------------

-- The footbridge is 24 long and arched; both ends lie on the bank.
function Village.footbridge(context: Context, parent: Instance, from: Vector3, to: Vector3, width: number)
	local flat = (to - from) * v3(1, 0, 1)
	local middle = context.origin + (from + to) / 2
	local at = CFrame.lookAt(middle, middle + (to - from))
	local stretch, wide = flat.Magnitude / 22.5, width / 7
	local placed = Place.model(context, parent, "footbridge", at, { solid = false })
	for _, part in placed.pieces do -- longer and wider, not higher
		part.Size *= v3(wide, 1, stretch)
		part.PivotOffset = CFrame.new(part.PivotOffset.Position * v3(wide, 1, stretch))
		part:PivotTo(at)
	end
	local deck = Kit.carrier(placed.model, "Walk", at * CFrame.new(0, -0.15, 0), v3(6.6 * wide, 1, flat.Magnitude + 3))
	deck.CanCollide, deck.CanQuery = true, true
	Kit.markGround(context, deck)
	for side = -1, 1, 2 do
		local rail = Kit.carrier(placed.model, "Solid", at * CFrame.new(3.7 * wide * side, 2.2, 0), v3(0.5, 4, flat.Magnitude - 2))
		rail.CanCollide = true
	end
end

-- Catch spots ---------------------------------------------------------------------

Village.SPOTS = {
	{ id = "meadow_flowers", name = "Flower Patch", x = -8, z = 31, radius = 11, yaw = 150, sign = { x = 0.3, z = 36.5 } },
	{ id = "meadow_pond", name = "Still Pond", x = 56, z = -14, radius = 14, yaw = 95, over = -1.7, sign = { x = 46.5, z = -16.5 } },
	{ id = "meadow_crown", name = "Crown Nest", x = 16, z = -66, y = 113, radius = 12, yaw = 18, sign = { x = 28, z = -90 }, hidden = true },
} :: { Field.Spot }

-- Two signposts, each at a real crossing and beside the way. The boards point where the thing lies.
Village.POSTS = {
	{ -- main way, kiosk arm and the bridge to the landing field
		x = -6.3, z = 50, yaw = 180, goals = {
			{ icon = "sell", name = "Shop", x = 40, z = 49 }, { icon = "rocket", name = "Ships", x = -52, z = 10 }, { icon = "gift", name = "Market", x = 38, z = 97 },
		},
	},
	{ -- north of the brook: tower, pond, the way to the falls
		x = 2.4, z = -35.5, yaw = 180, goals = {
			{ icon = "drop", name = "Pond", x = 56, z = -14 }, { icon = "scanner", name = "Tower", x = -46, z = -46 }, { icon = "star", name = "Falls", x = 205, z = -190 },
		},
	},
} :: { { x: number, z: number, yaw: number, goals: { Field.Goal } } }

-- Flowers that turn to whoever comes, around the first catch spot.
local function flowers(context: Context, habitat: Instance)
	local rng = Random.new(9)
	for number = 1, 46 do
		local angle, far = rng:NextNumber(0, 6.28), 4 + 9 * math.sqrt(rng:NextNumber())
		local x, z = -8 + math.cos(angle) * far * 1.15, 31 + math.sin(angle) * far
		local ground, normal = Kit.ground(context, x, z)
		if normal.Y < 0.8 or ground.Y - context.origin.Y < -2.5 or x > 1 then -- not into the brook, not on the main way
			continue
		end
		local kind = if number % 3 == 0 then "flower_umbel" else "flower_nod"
		if Models.has(kind .. "_leaves") then
			local model = Kit.model(habitat, string.format("Flower_%02d", number))
			local at = CFrame.new(ground - v3(0, 0.1, 0)) * CFrame.Angles(0, rng:NextNumber(0, 6.28), 0)
			local part = Models.put(model, kind .. "_leaves", at, rng:NextNumber(0.9, 1.5), { shadow = false })
			part.DoubleSided = true
			Kit.setPivot(model, part, at)
			if number % 3 ~= 0 then
				model:SetAttribute("Kind", "flower")
				CollectionService:AddTag(model, "React")
			else
				model:SetAttribute("Kind", "grass")
				CollectionService:AddTag(model, "React")
			end
		end
	end
end

local function waterside(context: Context, habitat: Instance)
	for number, one in { { 47, -8, 1.1 }, { 50, -25, 1 }, { 66, -12, 1.2 }, { 64, -20, 0.9 }, { 52, -2.5, 1 }, { 61, -4, 1.1 } } do
		local ground = Kit.ground(context, one[1], one[2])
		local model = Kit.model(habitat, "Reed_" .. number)
		local at = CFrame.new(ground - v3(0, 0.2, 0)) * CFrame.Angles(0, number * 2, 0)
		local first: BasePart? = nil
		for _, piece in { "glow_reed_leaves", "glow_reed_glow" } do
			if Models.has(piece) then
				first = Models.put(model, piece, at, one[3] * 1.3, { shadow = false, material = if piece == "glow_reed_glow" then Enum.Material.Neon else nil })
			end
		end
		if first then
			Kit.setPivot(model, first, at)
		end
	end
end

-- The elder tree has to stand: one spot is its nest.
function Village.spots(context: Context, parent: Instance)
	for _, spot in Village.SPOTS do
		local _, habitat = Field.spot(context, parent, spot)
		if spot.id == "meadow_crown" then
			local nest = Place.model(context, habitat, "crown_nest", Kit.at(context.origin + v3(14.7, 113, -65.5), -27), { scale = 0.9 })
			for _, part in nest.pieces do
				part.DoubleSided = part.Name ~= "shell"
			end
		elseif spot.id == "meadow_flowers" then
			flowers(context, habitat)
		elseif spot.id == "meadow_pond" then
			waterside(context, habitat)
		end
	end
	local tree = CFrame.new(16, 16, -66) * CFrame.Angles(0, math.rad(174), 0)
	Field.lift(context, parent.Parent :: Instance, "BL-03", v3(34, 0, -92) * v3(1, 0, 1) + v3(0, (Kit.ground(context, 34, -92)).Y - context.origin.Y, 0), (tree * v3(-2.9, 97.5, 10.4)), "meadow_crown")
end

function Village.build(context: Context, parent: Instance, options: { rocketLevel: number? })
	local folder = Kit.folder(parent, "Village")
	elder(context, context.container)
	tower(context, folder)
	field(context, Kit.folder(folder, "Port"), options.rocketLevel or 0)
	kiosk(context, context.container)
	index(context, context.container)
	market(context, folder)
	houses(context, folder)
	for _, bridge in Ground.bridges do
		Village.footbridge(context, folder, bridge.from, bridge.to, bridge.width)
	end
	local things = Kit.folder(folder, "Things")
	for _, item in Village.ITEMS do
		put(context, things, item)
	end
	for number, post in Village.POSTS do
		Field.signpost(context, things, post.x, post.z, post.yaw, post.goals).Name = "Signpost_" .. number
	end
end

-- Circles where nothing grows: every thing of this file with the room it needs.
function Village.keep(): { { x: number, z: number, radius: number } }
	local list = {}
	local function add(x: number, z: number, radius: number)
		table.insert(list, { x = x, z = z, radius = radius })
	end
	for _, item in Village.ITEMS do
		add(item[2], item[3], (item[5] and item[5].keep) or 5)
	end
	add(-52, 10, 26) -- the landing field and its ramp
	add(-52, -6, 15)
	add(-52, 26, 15)
	add(-68, 10, 8)
	for _, spot in Village.SPOTS do
		add(spot.x, spot.z, spot.radius)
		add(spot.sign.x, spot.sign.z, 3)
	end
	for _, post in Village.POSTS do
		add(post.x, post.z, 3.5)
	end
	add(34, -92, 7) -- lift to the nest
	add(9, 72, 15) -- free view from the spawn
	add(20, 58, 9)
	add(-46, -46, 14)
	add(40, 49, 12)
	add(57, 54, 9)
	add(79, 31, 14) -- the two houses and their stairs
	add(72, 105, 13)
	return list
end

return Village
