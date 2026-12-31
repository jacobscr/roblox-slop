--!strict
-- Small moons with a character. Lumi, Pim and Pam already hang in the skies of Glimmer (docs/welt/README.md); here they
-- are near enough to have a face. `at` is the middle, the face looks to -Z. Nothing is solid.
--
--   lumi    radius 110, asleep, violet, craters, with a nightcap
--   lost    the Lost Moon far below: a cream Lumi without a cap, one lantern burns beside its face
--   pimpam  radius 64 and 50, two moons cheek to cheek that share one scarf
--   crumb   radius 90, a cookie moon of Pompom, somebody took a bite

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

type Add = Forms.Add
export type Options = { kind: ("lumi" | "pimpam" | "crumb" | "lost")?, radius: number? }

local rgb = Color3.fromRGB
local V = Vector3.new
local LUMI, LUMI_DARK = rgb(150, 136, 232), rgb(118, 104, 204)
local LOST, LOST_DARK = rgb(255, 240, 214), rgb(226, 204, 190)
local PIM, PAM = rgb(214, 240, 236), rgb(206, 214, 250)
local COOKIE, COOKIE_DARK, CHIP = rgb(240, 196, 146), rgb(222, 168, 118), rgb(122, 78, 84)
local BLUSH = Forms.SPACE.rose

local Moons = {}

-- A round spot that follows the ball and stands out by `rise`; same maths as `patch` in Globes.
local function spot(add: Add, name: string, radius: number, out: Vector3, width: number, rise: number, color: Color3)
	local drop = radius - math.sqrt(radius * radius - width * width / 4)
	local half = (rise + drop) / 0.506
	add(name, "Egg", V(width * 1.15, half * 2, width * 1.15), Forms.outward(out * (radius + rise - half), out), color)
end

local function lumi(model: Model, at: CFrame, lost: boolean): Part
	local add = Forms.adder(model, at)
	local radius = 110
	local skin, dark = if lost then LOST else LUMI, if lost then LOST_DARK else LUMI_DARK
	local body = add("Body", "Ball", Vector3.one * 2 * radius, CFrame.identity, skin)
	for index, crater in { V(-34, 62, 52), V(-50, 20, 36), V(40, 96, 48), V(10, 150, 64), V(-28, -78, 50) } do
		local out = Forms.direction(crater.X, crater.Y)
		spot(add, `CraterRim_0{index}`, radius, out, crater.Z * 1.25, 3, Kit.mix(skin, Kit.WHITE, 0.25))
		spot(add, `Crater_0{index}`, radius, out, crater.Z * 0.9, 4.6, dark)
	end
	Forms.face(add, CFrame.identity, {
		radii = Vector3.one * radius, size = 24, spread = 36, height = 4, ink = Forms.SPACE.deep, blush = BLUSH, asleep = true,
	})
	if lost then
		add("LanternPost", "Upright", V(3, 26, 3), CFrame.new(-62, 100, -8) * Forms.turn(0, 0, 30), Kit.INK)
		add("Lantern", "Egg", V(17, 20, 17), CFrame.new(-70, 116, -8), Forms.SPACE.lamp, Forms.NEON)
		return body
	end
	-- The nightcap: a chain of balls that gets thinner and falls to one side, with a pompom.
	local cap = CFrame.new(20, 78, 0) * Forms.turn(0, 0, -18)
	Forms.ring(add, "CapHem", cap * CFrame.new(0, -4, 0), { radius = 66, tube = 24, segments = 12, colors = { Kit.CREAM } })
	for index, puff in { V(0, 6, 124), V(18, 40, 92), V(46, 62, 66), V(76, 64, 46), V(98, 48, 32) } do
		add(`Cap_0{index}`, "Egg", V(puff.Z, puff.Z * 0.86, puff.Z), cap * CFrame.new(puff.X, puff.Y, 0), rgb(255, 150, 176))
	end
	add("CapPompom", "Ball", Vector3.one * 34, cap * CFrame.new(112, 28, 0), Kit.CREAM)
	return body
end

local function pimpam(model: Model, at: CFrame): Part
	local add = Forms.adder(model, at)
	local body = add("Pim", "Ball", Vector3.one * 128, CFrame.new(-44, 6, 0), PIM)
	add("Pam", "Ball", Vector3.one * 100, CFrame.new(58, -8, 0), PAM)
	Forms.face(add, CFrame.new(-44, 6, 0) * Forms.turn(0, -14, 0), {
		radii = Vector3.one * 64, size = 17, spread = 19, height = 8, ink = Forms.SPACE.deep, blush = BLUSH,
	})
	Forms.face(add, CFrame.new(58, -8, 0) * Forms.turn(0, 14, 0), {
		radii = Vector3.one * 50, size = 14, spread = 15, height = 6, ink = Forms.SPACE.deep, blush = BLUSH, asleep = true,
	})
	-- One scarf for both: a flat ring around each, a little under the face.
	add("ScarfPim", "Egg", V(122, 22, 122), CFrame.new(-44, -28, 0) * Forms.turn(0, 0, -8), Forms.SPACE.rose)
	add("ScarfPam", "Egg", V(98, 19, 98), CFrame.new(58, -33, 0) * Forms.turn(0, 0, 8), Forms.SPACE.rose)
	add("ScarfKnot", "Ball", Vector3.one * 24, CFrame.new(16, -38, -26), Forms.SPACE.rose)
	for index, side in { -1, 1 } do
		add(`ScarfEnd_0{index}`, "Egg", V(16, 44, 9), CFrame.new(16 + side * 9, -60, -28) * Forms.turn(0, 0, 14 * side), Kit.CREAM)
	end
	return body
end

local function crumb(model: Model, at: CFrame): Part
	local add = Forms.adder(model, at)
	local radius = 90
	-- Drawn with radius 10. Three balls bite a scalloped edge into the upper right side.
	local master = Forms.carving("CookieMoon", {
		smooth = 50,
		adds = function(): { BasePart }
			return { Forms.rawBall(20, 0, 0, 0) }
		end,
		cuts = function(): { BasePart }
			return { Forms.rawBall(11, 8.4, 6, -1), Forms.rawBall(7, 4.4, 9.6, -1.5), Forms.rawBall(7, 10.4, 0.6, -1.5) }
		end,
	})
	local body: BasePart
	if master then
		body = Forms.stamp(model, "Body", master, Vector3.one * radius / 10, at, COOKIE)
	else
		body = add("Body", "Ball", Vector3.one * 2 * radius, CFrame.identity, COOKIE)
	end
	for index, chip in { V(34, -34, 22), V(-38, -62, 26), V(-46, 30, 20), V(8, 78, 18), V(-20, 104, 28), V(30, 150, 24), V(-10, -110, 26), V(50, -140, 22), V(-50, 170, 24), V(4, -164, 18) } do
		local out = Forms.direction(chip.X, chip.Y)
		add(string.format("Chip_%02d", index), "Egg", V(chip.Z, 13, chip.Z), Forms.outward(out * (radius + 1), out), CHIP)
	end
	for index, patch in { V(-25, 60, 60), V(20, -90, 74), V(-5, 190, 80) } do
		spot(add, `Baked_0{index}`, radius, Forms.direction(patch.X, patch.Y), patch.Z, 2.5, COOKIE_DARK)
	end
	Forms.face(add, CFrame.identity, {
		radii = Vector3.one * radius, size = 20, spread = 24, height = -4, ink = Forms.SPACE.deep, blush = BLUSH,
	})
	for index, crumbAt in { V(108, 78, 13), V(92, 104, 9), V(126, 52, 8), V(118, 100, 6) } do
		local part = add(`Crumb_0{index}`, "Ball", Vector3.one * crumbAt.Z, CFrame.new(crumbAt.X, crumbAt.Y, -8), COOKIE_DARK)
		Forms.motion(part, { bob = 3, bobSeconds = 4 + index })
	end
	return body :: Part
end

-- Example: Lumi's face lies on a ball of radius 110; an eye at x 36, y 4 gets z = -sqrt(110^2 - 36^2 - 4^2) = -103.9.
function Moons.build(parent: Instance, at: CFrame, opts: Options?): Model
	local kind: string = if opts and opts.kind then opts.kind else "lumi"
	local model = Forms.model(parent, "Moon_" .. kind, true)
	local body = if kind == "pimpam" then pimpam(model, at) elseif kind == "crumb" then crumb(model, at) else lumi(model, at, kind == "lost")
	Kit.setPivot(model, body, at)
	Forms.motion(model, { sway = 4, swayAxis = "Z", swaySeconds = 14 })
	if opts and opts.radius then -- 110 is the drawn radius of Lumi; the others keep their proportion to it
		Forms.rescale(model, opts.radius / 110)
	end
	return model
end

return Moons
