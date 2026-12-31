--!strict
-- Floating islands inside giant glass bubbles, three sizes. They hang in the air: `at` is the lowest point of the bubble, so
-- put it as high as the island should fly. The island itself has no `Bob`: if the client moves it, it has to move the whole
-- model, or players and trees drift apart.
--
-- DIMENSIONS   bubble   grass top   top above `at`   on it                                               parts
--   size 1       20        14          8.6            one bubble tree, stones                            27
--   size 2       32        23          13.8           tree, pool, seat of stone                          33
--   size 3       46        34          19.8           two levels, tree, spring; its water leaves the bubble   44
--
-- WORKED EXAMPLE size 2: radius 16, centre at y 16. Top at 0.43 * 32 = 13.8, that is 2.2 below the centre: the ball is there
-- 2 * sqrt(256 - 4.8) = 31.7 wide, the grass 23. So 4.3 studs of air remain all around, wide enough to land on the rim.

local Forms = require(script.Parent.Forms)

local C, ROCK, SOLID = Forms.C, Forms.ROCK, Forms.SOLID
local Kit = Forms.Kit
local v3 = Vector3.new

local Islands = {}

-- Little tree whose crown is a heap of soft balls. 6 parts.
local function bubbleTree(model: Model, foot: CFrame, height: number, color: Color3, rng: Random)
	Forms.loaf(model, "TreeStem", v3(height * 0.17, height * 0.66, height * 0.17), foot * CFrame.new(0, height * 0.28, 0), C.bark)
	local crowns = { { 0, 0.78, 0, 0.62 }, { -0.24, 0.62, 0.05, 0.4 }, { 0.25, 0.66, -0.06, 0.42 }, { 0.03, 0.6, -0.24, 0.38 } }
	for index, item in crowns do
		local place = foot * CFrame.new(item[1] * height, item[2] * height, item[3] * height)
		local size = v3(1, 0.86, 1) * (item[4] * height)
		local puff = Forms.egg(model, "TreeCrown", size, place, Forms.vary(color, rng, 0.12))
		Forms.move(puff, "Sway", 1.5, 5, index / 4)
	end
	Forms.bubble(model, "TreeBubble", height * 0.16, (foot * CFrame.new(height * 0.3, height * 0.98, 0)).Position, rng, 0.4)
end

function Islands.island(parent: Instance, at: CFrame, opts: { size: number?, seed: number?, bubble: boolean? }?): Model
	local options = opts or {}
	local kind = math.clamp(options.size or 2, 1, 3)
	local rng = Forms.rng((options.seed or 1) * 29 + kind)
	local model = Forms.model(parent, "BubbleIsland")
	local bubble = ({ 20, 32, 46 })[kind]
	local wide = ({ 14, 23, 34 })[kind]
	local top = bubble * 0.43
	local function put(x: number, y: number, z: number): CFrame
		return at * CFrame.new(x, top + y, z)
	end

	-- Body from above: thick grass, light belly, two smaller stones, tip.
	local grass = Forms.cake(model, "IslandGrass", v3(wide, 3.4, wide), put(0, -1.7, 0), C.grass, SOLID)
	local deep = top - bubble * 0.05
	local tiers: { { any } } = { { 0.92, 0.3, ROCK.light }, { 0.68, 0.24, ROCK.mid }, { 0.4, 0.2, ROCK.dark } }
	local y = -2.2
	for index, tier in tiers do
		local tall = deep * tier[2]
		local size = wide * tier[1]
		local shift = rng:NextNumber(-0.04, 0.04) * wide
		Forms.cake(model, "IslandRock", v3(size, tall + 1.4, size), put(shift, y - tall / 2, -shift) * CFrame.Angles(0, index, 0), tier[3], SOLID)
		y -= tall * 0.92
	end
	Forms.egg(model, "IslandTip", v3(wide * 0.18, deep * 0.2, wide * 0.18), put(0, y, 0), ROCK.mid)
	local drips = 4 + kind * 2
	for index = 1, drips do
		local angle = (index + rng:NextNumber(-0.2, 0.2)) / drips * math.pi * 2
		local long = rng:NextNumber(0.13, 0.24) * wide * 0.8
		local place = put(0, -1.9 - long * 0.25, 0) * CFrame.Angles(0, angle, 0) * CFrame.new(0, 0, -wide * 0.47)
		Forms.egg(model, "GrassDrip", v3(wide * 0.17, long, 2.4), place, Forms.vary(C.grass, rng, 0.07))
	end
	-- Soft crystals grow out of the belly.
	for index = 1, kind do
		local angle = index * 2.2
		local place = put(0, -deep * 0.5, 0) * CFrame.Angles(0, angle, 0) * CFrame.new(0, 0, -wide * 0.3) * CFrame.Angles(math.rad(40), 0, 0)
		Forms.loaf(model, "IslandCrystal", v3(1.7, 5 + kind, 1.7), place * CFrame.new(0, -1.6, 0), C.lilac)
	end

	if kind == 1 then
		bubbleTree(model, put(-1.4, -0.2, 1), 8.6, C.pink, rng)
		Forms.loaf(model, "IslandStone", v3(3.4, 2.2, 2.8), put(3.6, 0.5, -1.8), ROCK.light, SOLID)
		Forms.egg(model, "IslandBush", v3(3.6, 2.6, 3.2), put(3.2, 0.7, 2.8), C.forest)
	elseif kind == 2 then
		bubbleTree(model, put(-4.6, -0.2, 3), 13, C.lilac, rng)
		Forms.basin(model, "IslandPool", v3(9, 2.6, 9), put(4, 0.3, 2.6), ROCK.light, C.water)
		Forms.loaf(model, "IslandSeat", v3(5, 2.4, 3), put(-3.6, 0.7, -5.4) * CFrame.Angles(0, 0.4, 0), C.cream, SOLID)
		Forms.egg(model, "IslandBush", v3(4.6, 3.4, 4), put(7.4, 0.9, -3.4), C.forest)
		Forms.egg(model, "IslandBush", v3(3.2, 2.4, 3), put(6.2, 0.6, -5.6), C.moss)
	else
		-- Second level at the back, 4 studs up, with a step stone in front of it.
		Forms.cake(model, "IslandLevel", v3(20, 4.8, 17), put(3, 1.6, 7), ROCK.light, SOLID)
		Forms.cake(model, "IslandGrass", v3(19.4, 1.8, 16.4), put(3, 3.7, 7), C.grass, SOLID)
		Forms.loaf(model, "IslandStep", v3(6, 2.8, 5), put(-5.6, 0.8, 1), ROCK.mid, SOLID)
		bubbleTree(model, put(-1, 4.3, 9.6), 15.5, C.pink, rng)
		Forms.basin(model, "IslandPool", v3(9.6, 2.8, 9.6), put(7, 4.8, 5.4), ROCK.mid, C.glow)
		-- Water: over the step, along the grass, out through the bubble into the open.
		local wet = Kit.mix(C.water, C.white, 0.35)
		local pieces: { { any } } = {
			{ v3(3.6, 5.6, 2), put(8.6, 2.6, -0.7) * CFrame.Angles(0.12, 0, 0) },
			{ v3(3.8, 1, 13.6), put(9, 0.1, -6.6) },
			{ v3(4, 3, 3.6), put(9, -0.9, -13.6) },
			{ v3(3.4, 17, 2), put(9, -9.2, -14.9) },
			{ v3(2.4, 13, 1.6), put(9.3, -20, -15.2) },
		}
		for index, item in pieces do
			local strand = Forms.loaf(model, "IslandWater", item[1], item[2], if index % 2 == 0 then C.water else wet)
			strand.CastShadow = false
			Forms.move(strand, "Scroll", 10, 1.8, index / 5)
		end
		Forms.egg(model, "IslandBush", v3(5.6, 4, 5), put(-9, 1, -6), C.forest)
		Forms.egg(model, "IslandBush", v3(3.8, 2.8, 3.6), put(-6.4, 0.7, -8.4), C.moss)
		Forms.loaf(model, "IslandSeat", v3(5.6, 2.6, 3.2), put(0.6, 0.8, -8.6) * CFrame.Angles(0, -0.3, 0), C.cream, SOLID)
	end

	if options.bubble ~= false then
		local center = at * CFrame.new(0, bubble / 2, 0)
		local tint = Kit.mix(C.water, C.white, 0.55)
		local glass: Forms.Look = { material = Enum.Material.Glass, transparency = 0.8, reflectance = 0.08 }
		local ball = Forms.ball(model, "IslandBubble", bubble, center.Position, tint, glass)
		ball.CastShadow = false
		Forms.move(ball, "Pulse", 0.012, 6, rng:NextNumber())
		-- Three glints on the upper left: they carry the bubble from far away.
		for index, glint in { { 50, 34, 0.17, 0.09 }, { 30, 52, 0.07, 0.06 }, { -44, -38, 0.1, 0.05 } } do
			local turn = CFrame.Angles(0, math.rad(glint[2]), 0) * CFrame.Angles(math.rad(glint[1]), 0, 0)
			local size = v3(bubble * glint[3], bubble * glint[4], 0.4)
			local place = center * turn * CFrame.new(0, 0, -bubble * 0.497)
			Forms.egg(model, "BubbleGlint", size, place, C.white, { transparency = if index == 1 then 0.1 else 0.3 }).CastShadow = false
		end
	end
	Forms.point(model, "IslandTop", put(0, 0, -wide * 0.2))
	Forms.point(model, "ArrivalPoint", put(0, 0.2, -wide * 0.42))
	Forms.point(model, "SecretPoint", put(-wide * 0.2, if kind == 3 then 4.6 else 0.4, wide * 0.3))
	return Forms.finish(model, grass, at)
end

return Islands
