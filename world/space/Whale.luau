--!strict
-- The Star Whale: 190 studs of kindness. Swims to -Z, `at` is the middle of the body. Nothing is solid.
--
--   body     four eggs from head to tail (table BODY), one cream belly; reads as one form
--   Fin_L/R  models, pivot in the shoulder, Sway around the swimming direction (Z)
--   TailEnd  model with the last piece and the flukes, pivot in the last joint, Sway around X
--   Back     garden with lanterns and five tiny pals who came along
-- Markers: FeedPoint (in front of the mouth), RideAlong_L / RideAlong_R (where a ship may fly beside it).

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

type Add = Forms.Add
export type Options = { seed: number?, scale: number? }

local rgb = Color3.fromRGB
local V = Vector3.new
local S = Forms.SPACE
local WHITE, CREAM = Kit.WHITE, Kit.CREAM
local SKIN, SKIN_LIGHT = rgb(104, 118, 214), rgb(142, 156, 238)
local BELLY = rgb(226, 236, 255)
local GLOW = Forms.GLIMMER.vein

type Egg = { at: Vector3, size: Vector3 }
local HEAD: Egg = { at = V(0, 0, -24), size = V(86, 68, 124) }
local MIDDLE: Egg = { at = V(0, 2.5, 16), size = V(74, 58, 124) }
local HIPS: Egg = { at = V(0, 9, 52), size = V(47, 36, 92) }
local BELLY_EGG: Egg = { at = V(0, -9, -26), size = V(80, 55, 116) }

local Whale = {}

-- Frame on the skin of an egg in the direction (latitude, longitude), Y axis out, Z axis towards the tail where possible.
local function skin(egg: Egg, latitude: number, longitude: number, lift: number?): CFrame
	local out = Forms.direction(latitude, longitude)
	local radii = egg.size / 2
	local place = out / (out / radii).Magnitude
	local normal = (place / (radii * radii)).Unit
	local right = normal:Cross(Vector3.zAxis)
	if right.Magnitude < 0.05 then
		right = Vector3.xAxis
	end
	return CFrame.fromMatrix(egg.at + place + normal * (lift or 0), right.Unit, normal)
end

-- Where a line along +Z first meets the whale's face at (x, y): on the head or on the belly, whichever is in front.
-- Y axis out of the skin, X axis up, Z axis sideways.
local function onFace(x: number, y: number, lift: number?): CFrame
	local place, normal = V(x, y, 0), Vector3.zAxis
	for _, egg in { HEAD, BELLY_EGG } do
		local radii = egg.size / 2
		local inside = 1 - (x / radii.X) ^ 2 - ((y - egg.at.Y) / radii.Y) ^ 2
		if inside > 0 then
			local z = egg.at.Z - radii.Z * math.sqrt(inside)
			if z < place.Z then
				place = V(x, y, z)
				normal = ((place - egg.at) / (radii * radii)).Unit
			end
		end
	end
	local side = Vector3.yAxis:Cross(normal).Unit
	return CFrame.fromMatrix(place + normal * (lift or 0), normal:Cross(side).Unit, normal)
end

local function face(add: Add)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "L" else "R"
		-- Eyes low and far apart: that is what makes a whale look kind.
		local x = 30 * side
		add("EyeWhite" .. suffix, "Egg", V(17, 5, 16), onFace(x, 1), WHITE)
		add("Eye" .. suffix, "Egg", V(14.4, 6, 13), onFace(x, 1, 0.5), S.deep)
		add("GlintBig" .. suffix, "Egg", V(5, 2, 5), onFace(x + 1.6, 4.4, 3.2), WHITE)
		add("GlintSmall" .. suffix, "Egg", V(2.6, 1.6, 2.6), onFace(x - 2, -2.4, 3.2), WHITE)
		add("Blush" .. suffix, "Egg", V(7, 2, 12), onFace(27 * side, -14, 0.3), S.rose)
	end
	-- A wide smile on the pale belly: the corners turn up.
	for index = -5, 5 do
		local share = index / 5
		local lean = CFrame.Angles(0, -0.5 * share, 0)
		local spot = onFace(share * 19, -20 + 6 * share * share, 0.1) * lean
		add(string.format("Smile_%02d", index + 6), "Egg", V(2.2, 2.2, 5.4), spot, S.deep)
	end
end

-- Glowing lines under the chin, and star freckles along the sides.
local function pattern(add: Add, rng: Random)
	for line = -2, 2 do
		for index = 1, 5 do
			-- Placed by x and z: under the chin the longitudes would all come together.
			local z = -66 + index * 13
			local x = line * 12
			local radii = BELLY_EGG.size / 2
			local inside = math.max(1 - (x / radii.X) ^ 2 - ((z - BELLY_EGG.at.Z) / radii.Z) ^ 2, 0.05)
			local place = V(x, BELLY_EGG.at.Y - radii.Y * math.sqrt(inside), z)
			local normal = (V(x, place.Y - BELLY_EGG.at.Y, z - BELLY_EGG.at.Z) / (radii * radii)).Unit
			local spot = CFrame.fromMatrix(place, normal:Cross(Vector3.zAxis).Unit, normal)
			local part = add(`Groove_{line + 3}_{index}`, "Egg", V(2.6, 2.6, 14.6), spot, GLOW, Forms.NEON)
			part:SetAttribute("Pulse", 0.6)
			part:SetAttribute("PulseSeconds", 4)
			part:SetAttribute("PulsePhase", index / 5) -- the light runs from chin to tail
		end
	end
	for _, side in { -1, 1 } do
		for index = 1, 9 do
			local egg = if index <= 5 then HEAD else MIDDLE
			local longitude = if index <= 5 then 62 + index * 13 else 88 + (index - 5) * 13
			local spot = skin(egg, 22 + 12 * math.sin(index * 1.9), longitude * side, 0.2)
			local size = 3 + index * 5 % 4 * 1.3
			add(`Freckle_{if side < 0 then "L" else "R"}_{index}`, "Egg", V(size, 1.6, size), spot, S.star, Forms.NEON)
		end
	end
	for index = 1, 7 do -- lighter spots on the head
		local spot = skin(HEAD, rng:NextNumber(36, 62), index * 51)
		add(`Patch_0{index}`, "Egg", V(1, 0.16, 1) * rng:NextNumber(10, 17), spot, SKIN_LIGHT)
	end
end

local function fin(model: Model, at: CFrame, side: number)
	local suffix = if side < 0 then "L" else "R"
	local wing = Forms.model(model, "Fin_" .. suffix)
	local shoulder = at * CFrame.new(36 * side, -16, -26)
	local add = Forms.adder(wing, shoulder)
	local blade = CFrame.new(0, 0, 0) * Forms.turn(0, -34 * side, -20 * side)
	local root = add("Root", "Egg", V(40, 11, 30), blade * CFrame.new(12 * side, 0, 0), SKIN)
	add("Blade", "Egg", V(56, 8, 25), blade * CFrame.new(32 * side, -1, 3), SKIN)
	add("Tip", "Egg", V(26, 6.4, 17), blade * CFrame.new(52 * side, -1.4, 6), SKIN_LIGHT)
	for index = 1, 4 do
		add(`Spot_0{index}`, "Egg", V(5.4, 2, 5.4) * (1.1 - index * 0.13), blade * CFrame.new((12 + index * 9) * side, 3.1 - index * 0.25, 2 + index), GLOW, Forms.NEON)
	end
	Kit.setPivot(wing, root, shoulder)
	Forms.motion(wing, { sway = 15, swayAxis = "Z", swaySeconds = 5, swayPhase = if side < 0 then 0.5 else 0 })
end

local function tailEnd(model: Model, at: CFrame)
	local tail = Forms.model(model, "TailEnd")
	local joint = at * CFrame.new(0, 13, 72)
	local add = Forms.adder(tail, joint)
	local root = add("Stalk", "Egg", V(24, 19, 50), CFrame.new(0, 2, 10) * Forms.turn(-10, 0, 0), SKIN)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "L" else "R"
		local fluke = CFrame.new(0, 7, 27) * Forms.turn(-10, -30 * side, 8 * side)
		add("Fluke" .. suffix, "Egg", V(46, 6.4, 22), fluke * CFrame.new(18 * side, 0, 0), SKIN)
		add("FlukeTip" .. suffix, "Egg", V(20, 5.2, 14), fluke * CFrame.new(33 * side, 0, 2), SKIN_LIGHT)
		add("FlukeGlow" .. suffix, "Egg", V(20, 2, 3), fluke * CFrame.new(20 * side, 2.6, 2), GLOW, Forms.NEON)
	end
	Kit.setPivot(tail, root, joint)
	Forms.motion(tail, { sway = 9, swayAxis = "X", swaySeconds = 5 })
end

-- A tiny pal: ball body, two eyes, something on the head, feet over the edge. 7 parts.
local function pal(add: Add, name: string, foot: CFrame, size: number, color: Color3, hat: number)
	add(name .. "Body", "Egg", V(size, size * 0.94, size * 0.92), foot * CFrame.new(0, size * 0.42, 0), color)
	add(name .. "Belly", "Egg", V(size * 0.5, size * 0.36, size * 0.3), foot * CFrame.new(0, size * 0.16, -size * 0.3), Kit.mix(color, WHITE, 0.6))
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "L" else "R"
		add(name .. "Eye" .. suffix, "Egg", V(size * 0.15, size * 0.21, size * 0.1), foot * CFrame.new(size * 0.19 * side, size * 0.56, -size * 0.42), S.deep)
		local ear = foot * CFrame.new(size * 0.26 * side, size * 0.92, 0) * Forms.turn(0, 0, -16 * side)
		if hat == 1 then
			add(name .. "Ear" .. suffix, "Egg", V(size * 0.2, size * 0.62, size * 0.16), ear, color)
		else
			add(name .. "Horn" .. suffix, "Ball", Vector3.one * size * 0.26, ear, S.lamp, Forms.NEON)
		end
	end
	if hat == 3 then
		add(name .. "Hat", "Egg", V(size * 0.56, size * 0.44, size * 0.56), foot * CFrame.new(0, size * 0.96, 0), S.rose)
	end
end

local function garden(model: Model, at: CFrame, rng: Random)
	local back = Forms.model(model, "Back")
	local add = Forms.adder(back, at)
	local top = HEAD.at.Y + HEAD.size.Y / 2
	local lawn = add("Lawn", "Egg", V(46, 11, 62), CFrame.new(0, top - 3.6, -20), Forms.STATION.leaf)
	add("LawnSide", "Egg", V(28, 8, 30), CFrame.new(6, top - 3.4, 10), Forms.POMPOM.meadowDark)
	local ground = top + 1.6
	for index, tree in { V(9, 17, -4), V(-9, 12, 3), V(5, 9, 15) } do
		local crown = Forms.POMPOM.puffs[index]
		local drop = if index == 3 then 3 else 0
		add(`Trunk_0{index}`, "Upright", V(tree.Y * 0.16, tree.Y, tree.Y * 0.16), CFrame.new(tree.X, ground + tree.Y * 0.4 - drop, tree.Z), CREAM)
		add(`Crown_0{index}`, "Ball", Vector3.one * tree.Y * 0.8, CFrame.new(tree.X, ground + tree.Y - drop, tree.Z), crown)
		add(`CrownSide_0{index}`, "Ball", Vector3.one * tree.Y * 0.5, CFrame.new(tree.X + tree.Y * 0.32, ground + tree.Y * 0.78 - drop, tree.Z - 1), Kit.mix(crown, S.dusk, 0.18))
	end
	for index = 1, 5 do -- two posts with a string of lanterns between them
		local share = (index - 3) / 2
		local spot = CFrame.new(share * 13, ground + 8 + share * share * 3, -34)
		add(`Lantern_0{index}`, "Egg", V(1.9, 2.4, 1.9), spot, if index % 2 == 0 then S.teal else S.lamp, Forms.NEON)
	end
	for _, side in { -1, 1 } do
		add(if side < 0 then "PostL" else "PostR", "Upright", V(1.2, 14, 1.2), CFrame.new(14 * side, ground + 4.4, -34), Kit.INK)
	end
	local pals = {
		{ x = 0, z = -40, size = 7.4, yaw = 0, color = Forms.POMPOM.puffs[1], hat = 1 }, -- the lookout, nearest to the head
		{ x = -8, z = -30, size = 6, yaw = 24, color = Forms.POMPOM.meadow, hat = 2 },
		{ x = 8.6, z = -28, size = 5.4, yaw = -30, color = Forms.POMPOM.puffs[3], hat = 3 },
		{ x = -12, z = -14, size = 6.6, yaw = 80, color = Forms.POMPOM.puffs[4], hat = 1 },
		{ x = 1, z = -18, size = 5, yaw = 170, color = S.teal, hat = 2 },
	}
	for index, item in pals do
		local lower = if index == 1 then 2 elseif math.abs(item.x) > 10 then 1.4 else 0.2
		local foot = CFrame.new(item.x, ground - lower, item.z) * Forms.turn(0, item.yaw, 0)
		pal(add, `Pal{index}`, foot, item.size, item.color, item.hat)
	end
	Kit.setPivot(back, lawn, at)
	-- The spout: a fountain of stars.
	for index = 1, 8 do
		local lift = index * 4.4
		local spread = 1.4 + index * 0.95
		local spot = CFrame.new(math.cos(index * 2.4) * spread, top - 6 + lift, -58 + math.sin(index * 2.4) * spread)
		local star = Forms.adder(model, at)(`Spout_0{index}`, "Ball", Vector3.one * rng:NextNumber(2, 3.8), spot, if index % 3 == 0 then GLOW else S.star, Forms.NEON)
		Forms.motion(star, { bob = 2 + index * 0.3, bobSeconds = 2.4 })
	end
end

-- Example: the right eye at x 30, y 1 on the head with radii (43, 34, 62): 1 - 0.487 - 0.001 = 0.512, root 0.716,
-- so z = -24 - 62 * 0.716 = -68.4. Its normal is (0.0162, 0.0009, -0.0116).Unit = (0.81, 0.04, -0.58): it looks to the side
-- and to the front, so both a ship beside the whale and one ahead of it see an eye.
function Whale.build(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local rng = Random.new(options.seed or 9)
	local model = Forms.model(parent, "StarWhale", true)
	local add = Forms.adder(model, at)
	local root = add("Head", "Egg", HEAD.size, CFrame.new(HEAD.at), SKIN)
	add("Middle", "Egg", MIDDLE.size, CFrame.new(MIDDLE.at) * Forms.turn(-5, 0, 0), SKIN)
	add("Hips", "Egg", HIPS.size, CFrame.new(HIPS.at) * Forms.turn(-9, 0, 0), SKIN)
	add("Belly", "Egg", BELLY_EGG.size, CFrame.new(BELLY_EGG.at), BELLY)
	add("BellyBack", "Egg", V(56, 42, 100), CFrame.new(0, -3.6, 18) * Forms.turn(-6, 0, 0), BELLY)
	face(add)
	pattern(add, rng)
	fin(model, at, -1)
	fin(model, at, 1)
	tailEnd(model, at)
	garden(model, at, rng)
	Forms.marker(model, "FeedPoint", at * CFrame.new(0, -10, -104), Vector3.one * 8)
	Forms.marker(model, "RideAlong_L", at * CFrame.new(-110, 6, -10), Vector3.one * 8)
	Forms.marker(model, "RideAlong_R", at * CFrame.new(110, 6, -10), Vector3.one * 8)
	local glow = Forms.marker(model, "BellyLight", at * CFrame.new(0, -44, -24))
	Kit.light(glow, "Light", 60, 0.8, GLOW)
	Kit.setPivot(model, root, at)
	Forms.rescale(model, options.scale)
	return model
end

return Whale
