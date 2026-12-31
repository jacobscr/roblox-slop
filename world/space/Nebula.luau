--!strict
-- Nebula clouds: seven large soft shapes side by side, two thin discs that tie them together, sparkles inside.
-- `at` is the middle. Size at scale 1: about 560 x 255 x 340 studs. 17 parts.
-- Overdraw: the positions come out of a search with test rays, so that no line of sight meets more than 4 see-through layers
-- (docs/weltraum/modelle.md). Do not move, turn or enlarge single shapes, and do not let two clouds overlap. The camera inside a shape sees that shape not at all, so a flight
-- through the cloud passes from one soft wall to the next and never gets foggy.

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

export type Options = { palette: ("rose" | "teal" | "violet")?, scale: number?, seed: number? }

local rgb = Color3.fromRGB
local V = Vector3.new

local PALETTES: { [string]: { light: Color3, main: Color3, deep: Color3, spark: Color3 } } = {
	rose = { light = rgb(255, 196, 214), main = rgb(240, 124, 180), deep = rgb(150, 84, 190), spark = rgb(255, 236, 200) },
	teal = { light = rgb(190, 255, 236), main = rgb(84, 204, 214), deep = rgb(72, 110, 206), spark = rgb(236, 255, 240) },
	violet = { light = rgb(222, 200, 255), main = rgb(154, 116, 246), deep = rgb(88, 70, 190), spark = rgb(255, 214, 246) },
}

-- Position, size, tone. Big in the middle, small at the ends; like a cloud lying on its side.
local PUFFS: { { at: Vector3, size: Vector3, tone: "light" | "main" | "deep", alpha: number } } = {
	{ at = V(0, -17, 97), size = V(240, 192, 211), tone = "main", alpha = 0.8 },
	{ at = V(136, 67, -47), size = V(178, 149, 168), tone = "deep", alpha = 0.76 },
	{ at = V(-159, -52, -24), size = V(173, 134, 163), tone = "deep", alpha = 0.76 },
	{ at = V(29, 74, -41), size = V(125, 96, 115), tone = "light", alpha = 0.8 },
	{ at = V(224, -15, 37), size = V(106, 86, 100), tone = "main", alpha = 0.78 },
	{ at = V(-233, 19, 61), size = V(92, 77, 92), tone = "light", alpha = 0.8 },
	{ at = V(-68, -66, -86), size = V(115, 81, 96), tone = "light", alpha = 0.82 },
}
local DISCS: { { at: Vector3, size: Vector3 } } = {
	{ at = V(67, -63, 57), size = V(230, 13, 96) },
	{ at = V(-108, 71, -16), size = V(182, 11, 77) },
}

local Nebula = {}

-- Example: the first puff at scale 0.5 in a cloud at (0, 50, 0) lies at (-10, 50, 20) and is 125 wide.
function Nebula.build(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local name: string = options.palette or "rose"
	local look = PALETTES[name]
	assert(look, `unknown nebula palette {name}`)
	local scale = options.scale or 1
	local rng = Random.new(options.seed or 2)
	local model = Forms.model(parent, "Nebula_" .. name, true)
	local add = Forms.adder(model, at)
	local first: Part? = nil
	for index, puff in PUFFS do
		local color = if puff.tone == "light" then look.light elseif puff.tone == "deep" then look.deep else look.main
		local part = add(`Puff_0{index}`, "Egg", puff.size * scale, CFrame.new(puff.at * scale), color, Forms.glow(puff.alpha))
		first = first or part
		Forms.motion(part, { bob = 6 * scale, bobSeconds = 11 + index * 1.7 })
	end
	for index, disc in DISCS do
		add(`Veil_0{index}`, "Egg", disc.size * scale, CFrame.new(disc.at * scale), look.light, Forms.glow(0.72))
	end
	for index = 1, 8 do
		local out = Forms.direction(rng:NextNumber(-40, 45), index * 45 + rng:NextNumber(-18, 18))
		local spot = V(out.X * 210, out.Y * 110, out.Z * 130) * scale
		local spark = add(`Spark_0{index}`, "Ball", Vector3.one * rng:NextNumber(4, 9) * math.sqrt(scale), CFrame.new(spot), look.spark, Forms.NEON)
		Forms.motion(spark, { pulse = 0.8, pulseSeconds = rng:NextNumber(2, 5) })
	end
	Kit.setPivot(model, first :: Part, at)
	return model
end

return Nebula
