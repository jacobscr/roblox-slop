--!strict
-- Satellite buoys that mark the zones. A round frame with a picture of the zone, readable from both sides, on a float with
-- a lamp. No text. 30 tall, `at` is the middle of the picture, front -Z. At most 40 parts.

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

type Add = Forms.Add
export type Icon = "planet" | "nebula" | "asteroid" | "comet" | "crystal" | "aurora" | "deep" | "station" | "whale" | "race" | "sell"
export type Options = { icon: Icon?, color: Color3? }

local V = Vector3.new
local S = Forms.SPACE
local WHITE, CREAM, INK = Kit.WHITE, Kit.CREAM, Kit.INK
local PLATE = V(17, 17, 2.4)

local Signs = {}
Signs.ICONS = { "planet", "nebula", "asteroid", "comet", "crystal", "aurora", "deep", "station", "whale", "race", "sell" }

type Picture = { color: Color3, draw: (put: Add) -> () }

-- Pictures are drawn flat in a circle of radius 7. Every piece is thicker than the plate, so it shows on both sides.
local function egg(put: Add, name: string, x: number, y: number, width: number, height: number, color: Color3, roll: number?, depth: number?)
	put(name, "Egg", V(width, height, depth or 4), CFrame.new(x, y, 0) * Forms.turn(0, 0, roll or 0), color)
end

local PICTURES: { [string]: Picture } = {
	planet = { color = Forms.POMPOM.base, draw = function(put)
		egg(put, "Ball", 0, 0, 7.6, 7.6, CREAM, nil, 5)
		egg(put, "Ring", 0, 0, 13, 2.4, Forms.POMPOM.bubble, 20, 6)
	end },
	nebula = { color = S.rose, draw = function(put)
		egg(put, "Cloud_1", 0, 0.8, 7.6, 6.6, WHITE)
		egg(put, "Cloud_2", 3.8, -1.4, 5.6, 4.2, WHITE, nil, 4.6)
		egg(put, "Cloud_3", -3.8, -1.2, 6, 4.6, WHITE, nil, 4.4)
		egg(put, "Spark", 3.6, 4.2, 1.8, 1.8, S.lamp)
	end },
	asteroid = { color = Forms.STATION.leaf, draw = function(put)
		egg(put, "Rock", 0, -1.6, 10, 7, S.rock)
		egg(put, "Crater", 2, -2.4, 2.8, 2.2, S.rockDark, nil, 4.8)
		egg(put, "Trunk", -1, 2.6, 1.2, 4, CREAM)
		egg(put, "Crown", -1, 4.6, 4.4, 3.8, S.rose, nil, 4.6)
	end },
	comet = { color = S.night, draw = function(put)
		for index, y in { 1.8, 0, -1.8 } do
			egg(put, `Tail_{index}`, 2.4 + index * 0.4, 2.2 + y, 9 - math.abs(y) * 1.6, 1.4, Forms.GLIMMER.vein, 34)
		end
		egg(put, "Head", -2.4, -2, 6.4, 6.4, Forms.GLIMMER.ice, nil, 5)
	end },
	crystal = { color = Forms.GLIMMER.land, draw = function(put)
		for index, item in { V(0, 0, 11), V(3, -1.4, 7), V(-3, -1.2, 8) } do
			local lean = -item.X * 9
			put(`Crystal_{index}`, "Block", V(3.2, item.Z * 0.7, 3.4), CFrame.new(item.X * 1.1, item.Y, 0) * Forms.turn(0, 0, lean), Forms.GLIMMER.crystals[index])
			local tip = CFrame.new(item.X * 1.1, item.Y, 0) * Forms.turn(0, 0, lean) * CFrame.new(0, item.Z * 0.35, 0) * Forms.turn(0, 0, 45)
			put(`Tip_{index}`, "Block", V(2.26, 2.26, 3.38), tip, Forms.GLIMMER.crystals[index])
		end
	end },
	aurora = { color = S.deep, draw = function(put)
		for index = 1, 5 do
			local x = (index - 3) * 2.5
			egg(put, `Wave_{index}`, x, math.sin(index * 1.5) * 1.3, 2.3, 9 - math.abs(index - 3) * 1.4, Forms.GLIMMER.aurora[index % 3 + 1])
		end
	end },
	deep = { color = S.night, draw = function(put)
		for index = 1, 7 do -- a spiral that gets smaller to the middle
			local turn, radius = index * 0.95, 6.2 - index * 0.75
			egg(put, `Spiral_{index}`, math.cos(turn) * radius, math.sin(turn) * radius, 5.8 - index * 0.35, 2, S.haze, math.deg(turn) + 80)
		end
	end },
	station = { color = S.lamp, draw = function(put) -- Pip
		egg(put, "Head", 0, -0.6, 10, 8.4, CREAM, nil, 4.4)
		egg(put, "Screen", 0, -0.6, 7.6, 5.4, INK, nil, 5)
		for _, side in { -1, 1 } do
			egg(put, if side < 0 then "EyeLeft" else "EyeRight", 1.7 * side, -0.4, 1.3, 2, Forms.GLIMMER.vein, nil, 5.6)
		end
		egg(put, "Rod", 0, 4.4, 0.8, 3, INK)
		egg(put, "Bulb", 0, 5.8, 1.8, 1.8, S.rose)
	end },
	whale = { color = Forms.POMPOM.lake, draw = function(put)
		egg(put, "Body", -1, -1, 10, 6.6, S.night)
		egg(put, "Belly", -1.6, -2.4, 8, 3.8, WHITE, nil, 4.4)
		egg(put, "Eye", -3.8, -0.4, 1.1, 1.3, WHITE, nil, 4.8)
		egg(put, "Tail", 4.4, 1.2, 4.4, 1.9, S.night, 50)
		egg(put, "FlukeA", 5.2, 3.4, 3.4, 1.4, S.night, 10)
		egg(put, "FlukeB", 4.6, 3.8, 3.2, 1.4, S.night, 110)
		egg(put, "Spout", -2, 4.4, 1.2, 2.8, S.teal)
	end },
	-- The selling buoy: a golden star coin, because gold means "you can use this".
	sell = { color = Forms.STATION.trim, draw = function(put)
		egg(put, "Coin", 0, 0, 11.4, 11.4, Kit.GOLD)
		for index = 1, 3 do
			egg(put, `Star_{index}`, 0, 0, 1.8, 8, CREAM, index * 60, 5)
		end
	end },
	race = { color = Forms.STATION.ink, draw = function(put)
		for index = 1, 9 do
			local x, y = (index - 1) % 3 - 1, (index - 1) // 3 - 1
			if index % 2 == 1 then
				put(`Check_{index}`, "Block", V(3.2, 3.2, 4), CFrame.new(x * 3.2, y * 3.2, 0), WHITE)
			end
		end
	end },
}

function Signs.build(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local icon: string = options.icon or "planet"
	local picture = PICTURES[icon]
	assert(picture, `unknown zone icon {icon}`)
	local model = Forms.model(parent, "Buoy_" .. icon)
	local add = Forms.adder(model, at)
	local plate = add("Plate", "Front", PLATE, CFrame.identity, options.color or picture.color)
	Forms.ring(add, "Frame", Forms.turn(90, 0, 0), { radius = 9, tube = 2.6, segments = 16, colors = { CREAM } })
	picture.draw(add)

	add("Mast", "Upright", V(1.8, 9, 1.8), CFrame.new(0, -13, 0), INK)
	add("Float", "Egg", V(12, 8.4, 12), CFrame.new(0, -19, 0), CREAM)
	add("FloatBelt", "Egg", V(12.6, 3, 12.6), CFrame.new(0, -19, 0), Forms.STATION.coral)
	for _, side in { -1, 1 } do
		local suffix = if side < 0 then "Left" else "Right"
		add("Wing" .. suffix, "Block", V(8, 0.8, 5.4), CFrame.new(10.4 * side, -19, 0) * Forms.turn(0, 0, 8 * side), Forms.GLIMMER.crystals[1], { reflectance = 0.1 })
	end
	local lamp = add("Lamp", "Ball", Vector3.one * 3.4, CFrame.new(0, 12.2, 0), S.lamp, Forms.NEON)
	Forms.motion(lamp, { pulse = 0.8, pulseSeconds = 1.8 })
	Kit.setPivot(model, plate, at)
	Forms.motion(model, { bob = 1.6, bobSeconds = 6, sway = 4, swayAxis = "Z", swaySeconds = 7 })
	return model
end

return Signs
