--!strict
-- Pip Village, the first quarter of Bubble Meadow: elder tree, signal tower, landing terrace, kiosk, index board, market, pod
-- houses, bridges and the two catch spots. Models: tools/model/quarter_village.py, quarter_terraces.py and outpost.py.
-- Local studs, y comes from the ground unless a landmark needs its exact height.

local CollectionService = game:GetService("CollectionService")

local Kit = require(script.Parent.Kit)
local Lively = require(script.Parent.Lively)
local Place = require(script.Parent.Place)

type Context = Kit.Context
local v3 = Vector3.new
local rgb = Color3.fromRGB

local Village = {} :: any

Village.SPAWN = { x = -4, z = 66, yaw = -12 }
local PALE, TEAL, AMBER = rgb(238, 232, 214), rgb(126, 226, 214), rgb(255, 190, 110)
local CABLE = rgb(46, 46, 50)

-- Things that only stand there: name, x, z, yaw, options.
local ITEMS: { { any } } = {
	-- around the spawn
	{ "signpost", 7.5, 52, 168 },
	{ "bench_log", -15, 70, 70, { lying = true } },
	{ "bench_log", 9, 73, -100, { lying = true } },
	{ "cairn", -17, 56, 30 },
	{ "field_lamp", 5.5, 62, 200, { lights = { { "", 26, 1.2 } } } },
	{ "crate_frame", 12.5, 60, 24 },
	-- kiosk corner
	{ "crate_case", 33, 42.5, 40 },
	{ "crate_frame", 47, 44, -20 },
	{ "crate_case", 49, 47.6, 66 },
	{ "sample_rack", 49.5, 51, 60 },
	{ "field_lamp", 30, 58.5, -50 },
	{ "solar_panel", 52, 40, 200 },
	{ "bench_log", 46, 64, 15, { lying = true } },
	-- market
	{ "crate_frame", 17.5, 103, 12 },
	{ "crate_case", 20.5, 105, 70 },
	{ "crate_frame", 58.5, 90.5, 40 },
	{ "cable_reel", 62, 93, 110 },
	{ "drystone_wall", 20, 110.5, 4, { lying = true } },
	{ "drystone_wall", 32.5, 112, 8, { lying = true } },
	{ "drystone_wall", 46, 82.5, -4, { lying = true } },
	{ "field_lamp", 20, 88, 30 },
	-- brook and pond
	{ "wind_gauge", 46, -34, 200 },
	{ "bench_log", 47, -20.5, -95, { lying = true } },
	{ "workbench", 41, -31, 160 },
	{ "folding_chair", 44.5, -27, 110 },
	{ "signpost", 17, -11, -10 },
	-- foot of the tower
	{ "cable_reel", -36, -55, 30 },
	{ "crate_case", -33.5, -51, 75 },
	{ "fuel_drum", -58, -52, 10 },
	{ "solar_panel", -62, -46, 120 },
}

local function put(context: Context, parent: Instance, item: { any })
	local options = item[5] or {}
	local at = if options.lying then Place.lying(context, item[2], item[3], item[4], -0.15) else Place.ground(context, item[2], item[3], item[4], -0.15)
	local lights = options.lights
	local placed = Place.model(context, parent, item[1], at, { near = true, solid = true, scale = options.scale })
	if #(placed.model:GetChildren()) > 0 and not placed.model:FindFirstChild("Solid") then -- outpost things came without boxes
		local _, size = placed.model:GetBoundingBox()
		local part = Kit.carrier(placed.model, "Solid", at * CFrame.new(0, size.Y * 0.4, 0), v3(size.X * 0.7, size.Y * 0.8, size.Z * 0.7))
		part.CanCollide, part.CanQuery = true, true
	end
	if lights then
		local carrier = Kit.carrier(placed.model, "Lamp", at * CFrame.new(0, 7.6, 0))
		Kit.light(carrier, "Light", lights[1][2], lights[1][3], rgb(255, 214, 160))
	end
end

-- Landing terrace ---------------------------------------------------------------

Village.PADS = {
	{ id = "LandingPad", x = -52, z = 22, yaw = -90, use = "own" },
	{ id = "Pad_2", x = -72, z = 49, yaw = -60, use = "visitors" },
	{ id = "Pad_3", x = -72, z = -6, yaw = -115, use = "visitors" },
}

-- A field of metal plates on rock. The name "LandingPad" and the tag "LandingPad" belong to TravelController and FlightService.
function Village.pad(context: Context, parent: Instance, name: string, at: CFrame): Model
	local placed = Place.model(context, parent, "landing_field", at, {})
	local model = placed.model
	model.Name = name
	local deck = Instance.new("Part")
	deck.Name = "Deck"
	deck.Shape = Enum.PartType.Cylinder
	deck.Size = v3(2, 25, 25)
	deck.CFrame = at * CFrame.new(0, -0.45, 0) * CFrame.Angles(0, 0, math.rad(90))
	deck.Anchored, deck.CanTouch, deck.CastShadow, deck.Transparency = true, false, false, 1
	deck.Parent = model
	Kit.markGround(context, deck)
	local lamp = Kit.carrier(model, "PadLight", at * CFrame.new(0, 5, 0))
	Kit.light(lamp, "Light", 24, 0.7, rgb(190, 232, 226))
	Kit.setPivot(model, deck, at)
	return model
end

local function terrace(context: Context, parent: Instance, rocketLevel: number)
	for _, pad in Village.PADS do
		local at = Place.ground(context, pad.x, pad.z, pad.yaw, 0.1)
		local model = Village.pad(context, if pad.id == "LandingPad" then context.container else parent, pad.id, at)
		CollectionService:AddTag(model, "LandingPad")
		model:SetAttribute("PadId", pad.id)
		model:SetAttribute("SiteId", "pompom_meadow")
	end
	local own = Place.ground(context, -52, 22, -125, 0.6)
	local rocket = Kit.model(context.container, "Rocket")
	local hitbox = Kit.carrier(rocket, "Hitbox", own * CFrame.new(0, 6, 0), v3(6, 12, 6))
	hitbox.CanCollide = true
	local promptPart = Kit.carrier(rocket, "PromptPart", own * CFrame.new(0, 4, -5))
	Kit.prompt(promptPart, { name = "StarMap", action = "Star Map", object = "Rocket", distance = 12 })
	local visual = Place.model(context, rocket, "rocket", own, {}).model
	visual.Name = "Visual"
	visual:SetAttribute("RocketLevel", rocketLevel)
	Kit.setPivot(rocket, hitbox, own)

	for _, item in {
		{ "shelter", -85, 24, -92 }, { "mast", -88, 3, 40 }, { "workbench", -79, 33.5, -100 }, { "fuel_drum", -60, 41, 60 }, { "fuel_drum", -63.6, 39.4, 130 },
		{ "fuel_drum", -59.6, 1, 20 }, { "crate_case", -84, 13, 10 }, { "crate_case", -81, 10.4, 64 }, { "crate_frame", -87, 36, 24 }, { "cable_reel", -56, 4.5, 70 },
		{ "solar_panel", -88, -16, 210 }, { "solar_panel", -83, -22, 205 }, { "field_lamp", -45, 40, -30, { lights = { { "", 28, 1.1 } } } }, { "field_lamp", -58.5, 7.5, 150 },
		{ "signpost", -44, 46, 120 }, { "folding_chair", -79.5, 27, 200 }, { "folding_chair", -78, 21, 260 },
	} :: { { any } } do
		put(context, parent, item)
	end
	-- a rope along the edge over the brook
	for _, edge in { { -37, 4, 96 }, { -36.2, 9, 92 }, { -36, 14, 90 }, { -36, 19, 88 }, { -36.6, 24, 84 }, { -37.4, 29, 80 } } do
		Place.model(context, parent, "rope_fence", Place.ground(context, edge[1], edge[2], edge[3], -0.1), { near = true })
	end
end

-- Kiosk and index ---------------------------------------------------------------

local function kiosk(context: Context, parent: Instance)
	local at = Place.ground(context, 40, 49, 110)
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
	local bot = Place.model(context, model, "pip_bot", placed.anchor("robot"), {})
	for name, part in bot.pieces do
		if string.find(name, "_head$") then
			part:SetAttribute("PipHead", true)
		end
	end
end

local function index(context: Context, parent: Instance)
	local at = Place.ground(context, 57, 54, 122)
	local placed = Place.model(context, parent, "index_board", at, {})
	local model = placed.model
	model.Name = "IndexBoard"
	Place.sign(model, "PageLeft", placed.anchor("page_left"), Vector2.new(4.6, 6.4), "ALIEN\nBOOK", rgb(70, 58, 46))
	Place.sign(model, "PageRight", placed.anchor("page_right"), Vector2.new(4.6, 4.4), "Who have\nyou met?", rgb(70, 58, 46))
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
	local at = Place.ground(context, -46, -46, -166)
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
	for number, x in { 30, 46.5 } do
		local at = Place.ground(context, x, 97, 90)
		Place.model(context, folder, "market_awning", at, { lights = { { "lamp_2", 22, 0.9 } } })
		for side = -1, 1, 2 do
			local name = if (number + side) % 4 < 2 then "market_stall_a" else "market_stall_b"
			local stall = at * CFrame.new(8.4 * side, 0, 0) * CFrame.Angles(0, math.rad(90 * side), 0)
			Place.model(context, folder, name, CFrame.new(stall.Position) * stall.Rotation, {})
		end
	end
end

local function houses(context: Context, parent: Instance)
	for _, one in { { 90, 30, 32 }, { 72, 105, 64 } } do
		local placed = Place.model(context, parent, "pod_house", Place.ground(context, one[1], one[2], one[3]), { lights = { { "lamp_porch", 18, 0.8 } } })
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
function Village.footbridge(context: Context, parent: Instance, from: Vector3, to: Vector3)
	local flat = (to - from) * v3(1, 0, 1)
	local middle = context.origin + (from + to) / 2
	local at = CFrame.lookAt(middle, middle + (to - from))
	local stretch = flat.Magnitude / 22.5
	local placed = Place.model(context, parent, "footbridge", at, { solid = false })
	for _, part in placed.pieces do -- only longer, not wider
		part.Size *= v3(1, 1, stretch)
		part.PivotOffset = CFrame.new(part.PivotOffset.Position * v3(1, 1, stretch))
		part:PivotTo(at)
	end
	local deck = Kit.carrier(placed.model, "Walk", at * CFrame.new(0, -0.15, 0), v3(6.6, 1, flat.Magnitude + 3))
	deck.CanCollide, deck.CanQuery = true, true
	Kit.markGround(context, deck)
	for side = -1, 1, 2 do
		local rail = Kit.carrier(placed.model, "Solid", at * CFrame.new(3.7 * side, 2.2, 0), v3(0.5, 4, flat.Magnitude - 2))
		rail.CanCollide = true
	end
end

-- Ropes and cables -----------------------------------------------------------------

local function cables(context: Context, parent: Instance)
	local folder = Kit.folder(parent, "Cables")
	local poles = {}
	for _, one in { { 24, 41.5, 60 }, { 57, 66, 20 }, { 62, 84, 10 } } do
		local placed = Place.model(context, folder, "power_pole", Place.ground(context, one[1], one[2], one[3], -0.2), {})
		table.insert(poles, placed)
	end
	for number = 1, #poles - 1 do
		for _, wire in { "cable_1", "cable_2" } do
			Place.cable(folder, poles[number].anchor(wire).Position, poles[number + 1].anchor(wire).Position, 2.4, 0.16, CABLE)
		end
	end
end

-- Catch spots ---------------------------------------------------------------------

Village.SPOTS = {
	{
		id = "meadow_flowers", name = "Flower Hollow", x = -8, y = 0, z = 31, radius = 11, anchorY = 0.4, anchorYaw = 150,
		sign = { x = 1.5, y = 1, z = 38.5, yaw = 150 }, accent = TEAL,
	},
	{
		id = "meadow_pond", name = "Still Pond", x = 60, y = -3.4, z = -22, radius = 15, anchorY = -1.4, anchorYaw = 95,
		sign = { x = 46, y = 0, z = -13, yaw = 75 }, accent = AMBER,
	},
}

function Village.build(context: Context, parent: Instance, options: { rocketLevel: number? })
	local folder = Kit.folder(parent, "Village")
	elder(context, context.container)
	tower(context, folder)
	terrace(context, Kit.folder(folder, "Terrace"), options.rocketLevel or 0)
	kiosk(context, context.container)
	index(context, context.container)
	market(context, folder)
	houses(context, folder)
	for _, bridge in { { v3(11, 1.5, 20), v3(13, 1.5, -4) }, { v3(-21, 5, 63), v3(-45, 6, 57) } } do
		Village.footbridge(context, folder, bridge[1], bridge[2])
	end
	local things = Kit.folder(folder, "Things")
	for _, item in ITEMS do
		put(context, things, item)
	end
	cables(context, folder)
end

-- Circles where nothing grows: every thing of this file with the room it needs.
function Village.keep(): { { x: number, z: number, radius: number } }
	local list = {}
	local function add(x: number, z: number, radius: number)
		table.insert(list, { x = x, z = z, radius = radius })
	end
	for _, item in ITEMS do
		add(item[2], item[3], 4)
	end
	for _, spot in Village.SPOTS do
		add(spot.x, spot.z, spot.radius)
		add(spot.sign.x, spot.sign.z, 3)
	end
	add(-46, -46, 14)
	add(40, 49, 12)
	add(57, 54, 9)
	return list
end

return Village
