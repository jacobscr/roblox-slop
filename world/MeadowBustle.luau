--!strict
-- Bubble Meadow: something is going on everywhere (docs/KONZEPT.md, "Lebendigkeits-Regel").
-- First the movement with a fixed place, then the gaps: wherever a player can stand, wild aliens, small swarms and
-- things that answer are added until the rule holds. tools/liveliness.py measures the result in a playtest.

local CollectionService = game:GetService("CollectionService")

local Kit = require(script.Parent.Kit)
local Lively = require(script.Parent.Lively)
local Plan = require(script.Parent.MeadowPlan)

type Context = Kit.Context
type Rules = Kit.Rules
type Spot = { x: number, z: number }

local v3 = Vector3.new
local C = Plan.COLORS
local rgb = Color3.fromRGB

local Bustle = {}

local GRID = 60 -- the same raster as the measurement
local REACT_STEP, REACT_NEAR = 30, 25
local MIN_WILD, WILD_NEAR = 8, 46 -- aliens that belong within this distance of every grid point
local MORE = 5 -- among trees and hills, where half of them stand behind something

local PETALS = { rgb(255, 172, 198), rgb(206, 174, 255), rgb(255, 214, 150), rgb(255, 250, 244), rgb(255, 150, 150) }
local LANTERNS: { Kit.Palette } = {
	{ stem = C.cream, cap = C.pink, dot = C.white },
	{ stem = C.cream, cap = C.lilac, dot = C.white },
	{ stem = C.cream, cap = C.water, dot = C.white },
}
local NOTES = { 0, 2, 4, 7, 9, 12, 7, 4 }

local FISH = {
	{ 150, -10 }, { 262, -72 }, { 240, 60 }, { 190, -74 }, { 180, 72 }, { 150, 44 }, { 270, -10 }, { 205, -152 }, { 150, -80 }, { 232, -110 }, { 278, 84 },
}
local SKY = {
	{ x = 180, y = 150, z = 90, size = 70 }, { x = -210, y = 165, z = 120, size = 80 }, { x = 60, y = 180, z = -250, size = 90 },
	{ x = -120, y = 145, z = -260, size = 60 }, { x = 310, y = 170, z = -120, size = 85 }, { x = -330, y = 150, z = -60, size = 75 },
	{ x = 40, y = 160, z = 300, size = 80 }, { x = -40, y = 190, z = 60, size = 55 }, { x = 300, y = 185, z = 260, size = 70 },
}
local BIRDS = { { 40, 60 }, { -200, 200 }, { 180, 190 }, { -120, -200 }, { 200, -40 }, { -210, -20 }, { 210, -240 }, { 20, -240 }, { 0, 230 } }

-- Wild aliens by ground: what lives there, and what they do together.
local FIELD = { "tuftle, blumsy", "blibbo, tuftle", "blumsy, blibbo" }
local FOREST = { "tuftle, blibbo", "blibbo, blumsy", "tuftle, blumsy" }
local SHORE = { "wadlo, lillop", "wadlo, blibbo" }
local GAMES = { "herd", "tag", "herd", "float", "herd", "tag", "roam" }

local function flat(a: Vector3, x: number, z: number): number
	return math.sqrt((a.X - x) ^ 2 + (a.Z - z) ^ 2)
end

-- Ground on which a player can walk, not the lake bed and not a cliff.
local function walkable(context: Context, rules: Rules, x: number, z: number): Vector3?
	if Kit.borderDistance(rules.border, x, z) > -9 then
		return nil
	end
	local ground, normal = Kit.ground(context, x, z)
	if normal.Y < 0.82 or ground.Y - context.origin.Y < Plan.WATER_TOP + 0.4 then
		return nil
	end
	return ground
end

-- A free place around a point, or nil.
local function placeNear(context: Context, rules: Rules, rng: Random, x: number, z: number, reach: number, room: number): Vector3?
	for try = 0, 24 do
		local angle, distance = rng:NextNumber(0, 2 * math.pi), reach * math.sqrt(try / 24)
		local px, pz = x + math.sin(angle) * distance, z + math.cos(angle) * distance
		if Kit.isFree(rules, px, pz, room) then
			local ground = walkable(context, rules, px, pz)
			if ground then
				return ground
			end
		end
	end
	return nil
end

local function fixed(context: Context, parent: Instance, rules: Rules, rng: Random)
	Lively.skyClouds(context, parent, SKY, Color3.fromRGB(255, 250, 252))
	local swarms = Kit.folder(parent, "Swarms")
	for index, place in FISH do
		Lively.swarm(swarms, string.format("Fish_%02d", index), context.origin + v3(place[1], Plan.WATER_TOP, place[2]), "fish", 2, 16)
	end
	for index, place in BIRDS do
		local ground: Vector3 = Kit.ground(context, place[1], place[2])
		Lively.swarm(swarms, string.format("Birds_%02d", index), ground, "bird", 5, 26)
	end
	for index, lift in Plan.LIFTS do
		Lively.swarm(swarms, string.format("LiftBubbles_%02d", index), context.origin + lift.from, "bubble", 5, 6)
	end
	Lively.swarm(swarms, "FallsBubbles_01", context.origin + v3(192, Plan.WATER_TOP, -158), "bubble", 7, 12)
	Lively.swarm(swarms, "FallsBubbles_02", context.origin + v3(218, Plan.WATER_TOP, -158), "bubble", 7, 12)
	Lively.swarm(swarms, "PondBubbles", context.origin + v3(62, -0.6, -22), "bubble", 6, 12)

	-- Flags and small pinwheels by the paths, in turns.
	local ways = Kit.folder(parent, "Wayside")
	local number = 0
	for _, path in rules.paths do
		local left = 18
		for index = 1, #path.points - 1 do
			local a, b = path.points[index], path.points[index + 1]
			local along = b - a
			local t = left
			while t < along.Magnitude do
				local side = if number % 2 == 0 then 1 else -1
				local point = a + along.Unit * t + Vector2.new(-along.Unit.Y, along.Unit.X) * side * (path.width / 2 + 5)
				local ground = placeNear(context, rules, rng, point.X, point.Y, 5, 1.6)
				if ground then
					number += 1
					local yaw = math.deg(math.atan2(-along.X * side, -along.Y * side)) + 90
					local colors = { PETALS[number % 5 + 1], PETALS[(number + 1) % 5 + 1] }
					if number % 3 == 0 then
						Lively.flag(ways, string.format("Flag_%02d", number), Kit.at(ground, yaw), rng:NextNumber(8, 10.5), colors)
					else
						Lively.pinwheel(ways, string.format("Wheel_%02d", number), Kit.at(ground, yaw + rng:NextNumber(-25, 25)), rng:NextNumber(4, 6.5), rng:NextNumber(5, 8.5), colors)
					end
					table.insert(rules.circles, { x = ground.X - context.origin.X, z = ground.Z - context.origin.Z, radius = 2 })
				end
				t += 42
			end
			left = t - along.Magnitude
		end
	end
end

local function grid(context: Context, rules: Rules, step: number, shift: number): { Vector3 }
	local list: { Vector3 } = {}
	for x = -300 + shift, 300, step do
		for z = -300 + shift, 300, step do
			local ground = walkable(context, rules, x, z)
			if ground then
				table.insert(list, ground)
			end
		end
	end
	return list
end

-- Groups of wild aliens until every grid point has its share.
local function fillWild(context: Context, parent: Instance, rules: Rules, rng: Random, known: { BasePart })
	local number = 0
	for _, point in grid(context, rules, GRID, 0) do
		local rough = point.Z < context.origin.Z - 105 or point.X < context.origin.X - 130
		for _ = 1, 4 do
			local around = 0
			for _, zone in known do
				if flat(zone.Position, point.X, point.Z) < WILD_NEAR and math.abs(zone.Position.Y - point.Y) < 16 then
					around += zone:GetAttribute("Count") :: number
				end
			end
			if around >= MIN_WILD + (if rough then MORE else 0) then
				break
			end
			local x, z = point.X - context.origin.X, point.Z - context.origin.Z
			local place = placeNear(context, rules, rng, x, z, 26, 5) or placeNear(context, rules, rng, x, z, 34, 1) or point
			number += 1
			local part = Lively.marker(parent, "WildZone", string.format("Group_%02d", number), place)
			local act = GAMES[number % #GAMES + 1]
			local list = if x > 96 and z > -180 and z < 124 then SHORE elseif z < -120 then FOREST else FIELD
			part:SetAttribute("Act", act)
			part:SetAttribute("Count", if act == "float" then 2 elseif act == "tag" then 4 else 5)
			part:SetAttribute("Radius", if act == "tag" then 15 elseif act == "float" then 14 else 20)
			part:SetAttribute("Species", list[number % #list + 1])
			table.insert(known, part)
		end
	end
end

local function fillSwarms(context: Context, parent: Instance, rules: Rules)
	local kinds = { "butterfly", "petal", "butterfly", "bubble" }
	for index, point in grid(context, rules, GRID, 30) do
		local kind = kinds[index % #kinds + 1]
		Lively.swarm(parent, string.format("Swarm_%03d", index), point, kind, if kind == "petal" then 6 else 5, 18)
	end
end

local function fillReact(context: Context, parent: Instance, rules: Rules, rng: Random)
	local answers: { Vector3 } = {}
	for _, tag in { "React", "BouncePad", "BubbleLift", "Slide", "LaunchFlower", "ZipLine", "Glider", "Resident", "CatchSpot", "Kiosk" } do
		for _, instance in CollectionService:GetTagged(tag) do
			if instance:IsDescendantOf(context.container) and instance:IsA("PVInstance") then
				table.insert(answers, instance:GetPivot().Position)
			end
		end
	end
	for index, point in grid(context, rules, REACT_STEP, 11) do
		local covered = false
		for _, other in answers do
			covered = covered or (flat(other, point.X, point.Z) < REACT_NEAR and math.abs(other.Y - point.Y) < 12)
		end
		if covered then
			continue
		end
		local x, z = point.X - context.origin.X, point.Z - context.origin.Z
		local place = placeNear(context, rules, rng, x, z, 13, 2)
		if place == nil then
			continue
		end
		table.insert(answers, place)
		local name = string.format("Answer_%03d", index)
		local yaw = rng:NextNumber(0, 360)
		local color = PETALS[index % #PETALS + 1]
		local choice = index % 7
		if choice == 0 then
			Lively.bell(parent, name, Kit.at(place - v3(0, 0.3, 0), yaw), NOTES[index % #NOTES + 1], color, C.forest)
		elseif choice == 1 or choice == 4 then
			for part = 1, 3 do
				local offset = CFrame.Angles(0, part * 2.1 + yaw, 0) * v3(0, 0, 2.4)
				local ground: Vector3 = Kit.ground(context, x + place.X - point.X + offset.X, z + place.Z - point.Z + offset.Z)
				Lively.bubble(parent, `{name}_{part}`, ground + v3(0, 1.6 + part * 1.1, 0), 1.2 + part * 0.5, rgb(206, 240, 255))
			end
		elseif choice == 2 then
			Lively.lantern(context, parent, name, Kit.at(place - v3(0, 0.2, 0), yaw), rng:NextNumber(1.1, 1.45), LANTERNS[index % 3 + 1])
		elseif choice == 3 then
			for part = 1, 5 do
				local offset = CFrame.Angles(0, part * 1.26 + yaw, 0) * v3(0, 0, 1 + part * 0.55)
				local ground: Vector3 = Kit.ground(context, place.X - context.origin.X + offset.X, place.Z - context.origin.Z + offset.Z)
				Lively.grass(context, parent, `{name}_{part}`, Kit.at(ground, part * 70), rng:NextNumber(1.3, 1.9), { blade = Kit.mix(C.forest, C.field, part / 6) })
			end
		else
			for part = 1, 3 do
				local offset = CFrame.Angles(0, part * 2.1 + yaw, 0) * v3(0, 0, 2.2)
				local ground: Vector3 = Kit.ground(context, place.X - context.origin.X + offset.X, place.Z - context.origin.Z + offset.Z)
				local palette = { petal = PETALS[(index + part) % #PETALS + 1], center = rgb(255, 224, 130), centerNight = rgb(255, 224, 130), stem = C.forest }
				Lively.flower(context, parent, `{name}_{part}`, Kit.at(ground, yaw + part * 40), rng:NextNumber(1.2, 1.9), palette)
			end
		end
	end
end

-- After everything else: `wild` is the folder with the zones that have a fixed place.
function Bustle.build(context: Context, parent: Instance, rules: Rules, wild: Instance, rng: Random)
	local folder = Kit.folder(parent, "Bustle")
	fixed(context, folder, rules, rng)
	Kit.breathe(context, 700)
	local known: { BasePart } = {}
	for _, zone in wild:GetChildren() do
		if zone:IsA("BasePart") then
			table.insert(known, zone)
		end
	end
	fillWild(context, wild, rules, rng, known)
	fillSwarms(context, Kit.folder(folder, "SwarmFill"), rules)
	fillReact(context, Kit.folder(folder, "Answers"), rules, rng)
end

return table.freeze(Bustle)
