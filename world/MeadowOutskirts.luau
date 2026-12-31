--!strict
-- The five quarters around the village of Bubble Meadow. Numbers: MeadowPlan, pieces: Big.
-- So far a clay model: every thing stands at its place in its rough size, in one or two colours.

local Big = require(script.Parent.Big)
local Kit = require(script.Parent.Kit)
local Plan = require(script.Parent.MeadowPlan)

type Context = Kit.Context
type Rules = Kit.Rules

local v2, v3 = Vector2.new, Vector3.new
local C = Plan.COLORS

local PINK_TREE: Kit.Palette = { trunk = C.bark, crown = Color3.fromRGB(255, 172, 188), crownDark = Color3.fromRGB(244, 138, 166) }
local BERRY_TREE: Kit.Palette = { trunk = Color3.fromRGB(140, 100, 120), crown = Color3.fromRGB(240, 138, 176), crownDark = C.berry }
local PALE_TREE: Kit.Palette = { trunk = C.bark, crown = Color3.fromRGB(255, 206, 210), crownDark = Color3.fromRGB(255, 172, 188) }
local LILAC_TREE: Kit.Palette = { trunk = C.bark, crown = Color3.fromRGB(206, 174, 255), crownDark = Color3.fromRGB(172, 130, 242) }
local FOREST_TREES = { BERRY_TREE, PINK_TREE, BERRY_TREE, LILAC_TREE }
local RIM_TREES = { PINK_TREE, PALE_TREE, LILAC_TREE }

local TWIRLY = { x = -138, y = 5.9, z = 233, yaw = -43 }
local LIGHTHOUSE = { x = 222, y = 3, z = -25, yaw = 102 }
local STUMP = { x = -62, y = 20, z = -240, yaw = -137 }
local BIG_CAP = { x = -206, y = 34, z = -42, yaw = -115 }

local Outskirts = {}

-- Room for everything with a fixed place, before anything is scattered.
function Outskirts.reserve(rules: Rules)
	local function keep(x: number, z: number, radius: number)
		table.insert(rules.circles, { x = x, z = z, radius = radius })
	end
	keep(-32, -46, 7)
	keep(88, 28, 8)
	keep(-84, -44, 8)
	keep(-12, 162, 4)
	keep(TWIRLY.x, TWIRLY.z, 9)
	keep(LIGHTHOUSE.x, LIGHTHOUSE.z, 12)
	keep(STUMP.x, STUMP.z, 18)
	keep(BIG_CAP.x, BIG_CAP.z, 20)
	keep(Plan.MAZE.x, Plan.MAZE.z, Plan.MAZE.rings[#Plan.MAZE.rings].radius + 3)
	for _, bot in Plan.BOTS do
		keep(bot.x, bot.z, 8)
	end
	for _, resident in Plan.RESIDENTS do
		keep(resident.x, resident.z, 4)
	end
	for _, launch in Plan.LAUNCHES do
		keep(launch.from.X, launch.from.Z, 7)
		keep(launch.to.X, launch.to.Z, 5)
	end
	for _, lift in Plan.LIFTS do
		keep(lift.from.X, lift.from.Z, 7)
		keep(lift.to.X, lift.to.Z, 5)
	end
	for _, slide in Plan.SLIDES do
		for _, point in Big.curve(slide.points, 9) do
			keep(point.X, point.Z, 9)
		end
	end
	for _, deck in Plan.DECKS do
		keep(deck.at.X, deck.at.Z, 12)
	end
	for _, spot in Plan.SPOTS do
		keep(spot.sign.x, spot.sign.z, 5)
	end
	for _, small in Plan.SMALL do
		keep(small.x, small.z, small.size.X * 0.7 + 2)
	end
end

-- Distance to the lines from which the great tree must stay visible.
local function hidesTree(x: number, z: number): boolean
	local sight = Plan.SIGHT
	for _, from in sight.from do
		local along = sight.target - from
		local reach = math.min(sight.reach, along.Magnitude)
		local offset = v2(x, z) - from
		local t = offset:Dot(along.Unit)
		if t > 0 and t < reach and math.abs(offset:Cross(along.Unit)) < sight.halfWidth + 6 then
			return true
		end
	end
	return false
end

local function buildLandmarks(context: Context, parent: Folder)
	local function stand(name: string, spot: { x: number, y: number, z: number, yaw: number }): CFrame
		return Kit.stand(context, name, spot.x, spot.y, spot.z, spot.yaw)
	end
	Big.bubbleClock(parent, stand("BubbleClock", { x = -32, y = 0.2, z = -46, yaw = -166 }), 18, 9, C.cream, C.coral)
	Big.podHouse(parent, "PodHouseE", stand("PodHouseE", { x = 88, y = 0, z = 28, yaw = 52 }), 12, 11, C.cream, C.coral)
	Big.podHouse(parent, "PodHouseW", stand("PodHouseW", { x = -84, y = 1.4, z = -44, yaw = -104 }), 12, 11, C.cream, C.lilac)

	local twirly = Big.pinwheel(parent, "Twirly", stand("Twirly", TWIRLY), 30, 29, 6, { C.lilac, C.white, C.pink }, C.cream)
	twirly.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	Big.lighthouse(context, parent, stand("ShellLighthouse", LIGHTHOUSE), 26, C.pearl, C.coral)
	Big.stump(context, parent, stand("HollowStump", STUMP), 26, 20, Color3.fromRGB(140, 100, 120), C.forest)
	local cap = Big.giantMushroom(parent, "BigCap", stand("BigCap", BIG_CAP), {
		cap = 40, height = 20, dome = 7, capColor = C.raspberry, stemColor = C.cream, dots = 9, solid = true, stem = 10,
	})
	cap.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	Big.waterfall(context, parent, v3(205, -7.6, -172.5), 34.8, 22, C.water)

	local sign = Kit.model(parent, "SpinSign")
	local at = stand("SpinSign", { x = -12, y = 0.3, z = 162, yaw = -45 })
	local post = Kit.part(sign, "Post", "Upright", v3(1, 8, 1), at * CFrame.new(0, 3.6, 0), Kit.INK, { collide = true })
	for index = 1, 4 do
		local arrow = at * CFrame.Angles(0, math.rad(index * 80), 0) * CFrame.new(0, 3.4 + index, -1.4)
		Kit.part(sign, `Arrow_0{index}`, "Block", v3(0.5, 0.9, 3.6), arrow, ({ C.lilac, C.water, C.raspberry, C.berry })[index])
	end
	Kit.setPivot(sign, post, at)
end

local function buildWater(context: Context, parent: Folder)
	Big.lake(context, parent, {
		x1 = 108, x2 = 304, z1 = -178, z2 = 118, top = Plan.WATER_TOP,
		color = C.water, deepColor = C.deep,
		deeps = {
			{ x = 165, z = -5, diameter = 56 }, { x = 262, z = -72, diameter = 62 }, { x = 238, z = 60, diameter = 50 },
			{ x = 200, z = -78, diameter = 34 },
		},
	})
	Big.stream(context, parent, { v3(175, 36.1, -268), v3(189, 36.1, -222), v3(203, 36.1, -186), v3(205, 36.1, -172) }, 12, C.water)
	-- Through the basin in front of the falls, dry feet.
	for index = 0, 6 do
		local x = 178 + index * 8.6
		local z = -160.5 - 4 * math.sin(index / 6 * math.pi) - index * 0.8
		local frame = CFrame.new(context.origin + v3(x, -6.4, z))
		local stone = Kit.part(parent, `BasinStone_0{index + 1}`, "Upright", v3(5.4, 2, 5.4), frame, C.stone, { collide = true })
		Kit.markGround(context, stone)
	end
end

local function buildWays(context: Context, parent: Folder)
	local bridge = Big.arch(v3(106, 0.4, 0), v3(200, 3.2, -21), 3.4, 12)
	Big.bridge(context, parent, "PearlBridge", bridge, 7, C.pearl, C.coral)

	local decks = Plan.DECKS
	for index, deck in decks do
		Big.treeDeck(context, parent, `TreeDeck_0{index}`, deck.at, deck.diameter, FOREST_TREES[index])
	end
	local function ribbon(name: string, from: Vector3, to: Vector3, fromRadius: number, toRadius: number)
		local flat = v3(to.X - from.X, 0, to.Z - from.Z).Unit
		Big.bridge(context, parent, name, Big.arch(from + flat * fromRadius, to - flat * toRadius, -1.2, 7), 5, C.cream, C.pink)
	end
	ribbon("RibbonBridge_01", decks[1].at, decks[2].at, 6.5, 6.5)
	ribbon("RibbonBridge_02", decks[3].at, Plan.NEST.at, 7.5, Plan.NEST.diameter / 2 - 0.5)
	Big.crownNest(context, parent, Plan.NEST.at, Plan.NEST.diameter, Color3.fromRGB(255, 176, 196), C.bark)

	-- Ramps up to the two slides that start above the ground.
	for index, item in {
		{ top = v3(206, 22, 214), yaw = 90, length = 17, drop = 9 },
		{ top = v3(136, 41, -212), yaw = 15, length = 11, drop = 5.5 },
	} do
		local head = Kit.at(context.origin + item.top, item.yaw)
		Kit.part(parent, `SlideTop_0{index}`, "Block", v3(8, 1, 7), head * CFrame.new(0, -0.5, 3), C.cream, { collide = true })
		local from = head * v3(0, 0, 6.5)
		local to = head * v3(0, -item.drop, 6.5 + item.length)
		Big.strip(parent, `SlideRamp_0{index}`, { from, to }, v2(7, 1), C.cream, { collide = true }, 0, -0.5)
	end
end

local function buildToys(context: Context, parent: Folder)
	for _, item in Plan.LAUNCHES do
		local kind = string.sub(item.id, 1, 2)
		if kind == "BM" then
			Big.bounceMushroom(context, parent, item.id, item.from, item.to, item.arc, item.size, C.raspberry)
		elseif kind == "LP" then
			Big.lilyPad(context, parent, item.id, item.from, item.to, item.arc, item.size)
		else
			Big.puffCannon(context, parent, item.id, item.from, item.to, item.arc, item.size, C.lilac)
		end
	end
	for _, item in Plan.LIFTS do
		Big.bubbleLift(context, parent, item.id, item.from, item.to, item.deck)
	end
	for _, item in Plan.SLIDES do
		Big.slide(context, parent, item.id, item.points, item.width, item.lanes, item.color)
	end
	Big.zip(context, parent, "ZB-01", Plan.ZIP)
	Big.gliderFlower(context, parent, "DG-01", v3(215, 14, 215))
	Big.gliderFlower(context, parent, "DG-02", v3(-214, 53.4, -48))
end

local function buildPeople(context: Context, parent: Folder)
	for index, bot in Plan.BOTS do
		local accent = ({ C.lilac, C.raspberry, C.water })[index]
		Big.pipBot(context, parent, bot.id, Kit.stand(context, bot.id, bot.x, bot.y, bot.z, bot.yaw), accent)
	end
	for _, resident in Plan.RESIDENTS do
		local at = Kit.at(context.origin + v3(resident.x, resident.y, resident.z), resident.yaw)
		Kit.part(parent, "Resident_" .. resident.id, "Egg", v3(3.6, 5, 3.6), at * CFrame.new(0, 2.3, 0), C.cream)
	end
	for _, small in Plan.SMALL do
		local ground: Vector3 = Kit.ground(context, small.x, small.z)
		local frame = CFrame.new(ground + v3(0, small.size.Y * 0.4, 0))
		Kit.part(parent, small.id, if small.size.Y > small.size.X * 1.5 then "Upright" else "Egg", small.size, frame, small.color)
	end
end

local function buildSpots(context: Context, spots: Folder)
	for _, spot in Plan.SPOTS do
		if spot.id == "meadow_grotto" then
			context.ceiling = 8 -- below the roof of the cave
		end
		Kit.spot(context, spots, spot)
		context.ceiling = 120
	end
	-- The fairy ring, open to the west and the east.
	local ring = Plan.SPOTS[2]
	local habitat = Kit.folder(spots, "MushroomRingCaps")
	for index = 1, 12 do
		local compass = index * 30 - 15
		if math.abs(compass - 90) < 20 or math.abs(compass - 270) < 20 then
			continue
		end
		local angle = math.rad(compass)
		local x, z = ring.x + math.sin(angle) * 17, ring.z - math.cos(angle) * 17
		local ground: Vector3 = Kit.ground(context, x, z)
		Big.giantMushroom(habitat, string.format("RingCap_%02d", index), CFrame.new(ground), {
			cap = 6 + index % 3 * 1.6, height = 5 + index % 4, dome = 2.4, capColor = C.raspberry, stemColor = C.cream, dots = 3,
		})
	end
end

-- Curved rows of flowers that all run towards Twirly. In the clay model a low bar for every stretch.
local function buildRows(context: Context, parent: Folder, rules: Rules)
	local folder = Kit.folder(parent, "Rows")
	local colors = { C.lilac, C.white, C.pink }
	local center = v2(TWIRLY.x, TWIRLY.z)
	local number = 0
	for _, band in { { from = 46, to = 100, step = 17 }, { from = 100, to = 200, step = 8.5 }, { from = 200, to = 430, step = 4.25 } } do
		for index = 0, 360 // band.step do
			local compass = index * band.step
			local color = colors[index % 3 + 1]
			local last: Vector3? = nil
			for distance = band.from, band.to, 6 do
				local angle = math.rad(compass + math.sin(distance / 45) * 5)
				local x, z = center.X + math.sin(angle) * distance, center.Y - math.cos(angle) * distance
				local free = z > 128 and z < 290 and Kit.borderDistance(rules.border, x, z) < -12 and Kit.isFree(rules, x, z, 2)
				if not free then
					last = nil
					continue
				end
				local ground: Vector3 = Kit.ground(context, x, z)
				if last then
					number += 1
					Big.strip(folder, string.format("Row_%04d", number), { last, ground }, v2(3.4, 1.6), color, nil, 0, 0.5)
				end
				last = ground
			end
		end
		Kit.breathe(context, 700)
	end
end

local function buildTrees(context: Context, parent: Folder, rules: Rules, random: (number) -> Random)
	local forest = Kit.folder(parent, "Forest")
	Big.grove(context, forest, "Giant", { x1 = -285, x2 = 78, z1 = -285, z2 = -128 }, {
		template = "T_PompomGiant", spacing = 27, scaleMin = 0.85, scaleMax = 1.3, palettes = FOREST_TREES,
		inside = function(x: number, z: number): boolean
			local height = Kit.heightAt(Plan.TERRAIN, x, z)
			return Kit.borderDistance(rules.border, x, z) < -10 and not hidesTree(x, z) and height < 27
		end,
	}, rules, random(60))
	local rim = Kit.folder(parent, "Rim")
	local function anywhere(x: number, z: number): boolean
		return not hidesTree(x, z)
	end
	for index, row in {
		{ template = "T_PompomTree", spacing = 24, out = -9, low = 1, high = 1.5 },
		{ template = "T_PompomGiantPlain", spacing = 20, out = 5, low = 0.8, high = 1.1 },
		{ template = "T_PompomGiantPlain", spacing = 22, out = 18, low = 1, high = 1.35 },
	} do
		Big.rimTrees(context, rim, rules.border, "PompomHill", row.spacing, row.out, {
			template = row.template, spacing = row.spacing, scaleMin = row.low, scaleMax = row.high, palettes = RIM_TREES, inside = anywhere,
		}, rules, random(60 + index))
	end
	Kit.edge(context, rim, rules.border, "RoundRocks", 15, {
		{ template = "T_RoundRock", perCluster = 1, scaleMin = 2.2, scaleMax = 3.4, from = 2, to = 10, palettes = { { rock = C.stone } } },
		{ template = "T_RoundRock", perCluster = 2, scaleMin = 0.8, scaleMax = 1.4, from = -4, to = 4, palettes = { { rock = C.stone } } },
	}, rules, random(70))
	-- Mushrooms on the steps of the hill, larger towards the top.
	local caps = Kit.folder(parent, "Caps")
	local rng = random(71)
	for index = 1, 44 do
		for _ = 1, 30 do
			local angle, reach = rng:NextNumber(0, 2 * math.pi), rng:NextNumber(38, 92)
			local x, z = -200 + math.sin(angle) * reach, -20 + math.cos(angle) * reach * 0.95
			local ground, normal = Kit.ground(context, x, z)
			local size = rng:NextNumber(6, 17)
			if normal.Y > 0.93 and Kit.borderDistance(rules.border, x, z) < -8 and Kit.isFree(rules, x, z, size * 0.45) then
				Big.giantMushroom(caps, string.format("HillCap_%02d", index), CFrame.new(ground), {
					cap = size, height = size * rng:NextNumber(0.8, 1.3), dome = size * 0.3,
					capColor = if index % 3 == 0 then C.lilac else C.raspberry, stemColor = C.cream, dots = 4, solid = size > 9,
				})
				Kit.occupy(rules, x, z, size / 2)
				table.insert(rules.circles, { x = x, z = z, radius = size * 0.45 })
				break
			end
		end
	end
end

function Outskirts.build(context: Context, geometry: Folder, spots: Folder, rules: Rules, random: (number) -> Random)
	local folder = Kit.folder(geometry, "Outskirts")
	buildWater(context, folder)
	buildLandmarks(context, folder)
	task.wait()
	buildWays(context, folder)
	buildSpots(context, spots)
	task.wait()
	buildToys(context, folder)
	buildPeople(context, folder)
	Big.maze(context, folder, Plan.MAZE, C.forest, C.pink)
	task.wait()
	buildRows(context, folder, rules)
	task.wait()
	buildTrees(context, folder, rules, random)
end

return table.freeze(Outskirts)
