--!strict
-- Far things nobody reaches: star clusters, a galaxy, distant planets. Flat colours (Neon, darkened), so that they look
-- like painted cards and never compete with what the player can fly to. `at` is the middle, front -Z.
-- Sizes at scale 1 are meant for a distance of about 2,500 to 4,000 studs.

local Kit = require(script.Parent.Parent.Kit)
local Forms = require(script.Parent.Forms)

type Add = Forms.Add
export type Options = {
	kind: ("cluster" | "galaxy" | "mama" | "mint" | "twins" | "ember")?,
	seed: number?,
	scale: number?,
}

local rgb = Color3.fromRGB
local V = Vector3.new
local S = Forms.SPACE
local FLAT = Forms.NEON

local Backdrop = {}
Backdrop.KINDS = { "cluster", "galaxy", "mama", "mint", "twins", "ember" }

local DRAW: { [string]: (add: Add, rng: Random) -> Part } = {
	-- 26 stars in a drop: many small ones, five large ones with a cross of light.
	cluster = function(add, rng)
		local first: Part? = nil
		for index = 1, 26 do
			local out = rng:NextUnitVector() * 300 * rng:NextNumber() ^ 0.7
			local large = index <= 5
			local size = if large then rng:NextNumber(17, 24) else rng:NextNumber(6, 12)
			local color = if index % 4 == 0 then S.teal elseif index % 3 == 0 then S.lamp else S.star
			local spot = CFrame.new(out.X, out.Y * 0.7, out.Z * 0.4)
			local part = add(string.format("Star_%02d", index), "Ball", Vector3.one * size, spot, color, FLAT)
			first = first or part
			if large then
				add(`RayUp_0{index}`, "Egg", V(size * 0.3, size * 3.4, size * 0.3), spot, color, FLAT)
				add(`RayWide_0{index}`, "Egg", V(size * 2.6, size * 0.3, size * 0.3), spot, color, FLAT)
			end
		end
		return first :: Part
	end,

	-- A flat spiral, 760 wide, tipped to the viewer. Two arms of eggs that get paler and smaller.
	galaxy = function(add, _rng)
		local tilt = Forms.turn(52, 0, 0) * Forms.turn(0, 0, 14)
		local heart = add("Heart", "Egg", V(150, 84, 150), tilt, rgb(255, 224, 196), FLAT)
		add("HeartGlow", "Egg", V(270, 60, 270), tilt, S.rose, Forms.glow(0.72))
		add("Disc", "Egg", V(690, 16, 690), tilt, S.dusk, Forms.glow(0.86))
		for arm = 0, 1 do
			for index = 1, 13 do
				local share = (index - 1) / 12
				local frame = tilt * Forms.around(arm * 180 + share * 235, 86 + 268 * share) * Forms.turn(0, -24, 0)
				local color = Kit.mix(Kit.mix(rgb(255, 196, 206), S.haze, share), S.night, share * 0.3)
				local size = V(128, 22, 66) * (1 - share * 0.5)
				add(string.format("Arm_%d_%02d", arm + 1, index), "Egg", size, frame, color, Forms.glow(0.18 + share * 0.45))
			end
		end
		return heart
	end,

	-- Mama Pompom, the ringed planet in the sky of both Pompom sites (docs/welt/README.md).
	mama = function(add, _rng)
		local tilt = Forms.turn(0, 0, 22) * Forms.turn(12, 0, 0)
		local ball = add("Ball", "Ball", Vector3.one * 320, tilt, rgb(226, 150, 172), FLAT)
		add("Band_01", "Egg", V(326, 150, 326), tilt, rgb(236, 180, 176), FLAT)
		add("Band_02", "Egg", V(332, 60, 332), tilt, rgb(226, 150, 172), FLAT)
		for index = 1, 30 do -- 30 flat pieces, outer edge 640 wide
			local frame = tilt * Forms.around(index * 12, 262)
			add(string.format("Ring_%02d", index), "Block", V(66, 5, 104), frame, rgb(236, 212, 190), FLAT)
		end
		return ball
	end,

	mint = function(add, _rng)
		local tilt = Forms.turn(0, 0, -16)
		local ball = add("Ball", "Ball", Vector3.one * 260, tilt, rgb(94, 176, 176), FLAT)
		add("Band_01", "Egg", V(265, 118, 265), tilt, rgb(122, 200, 190), FLAT)
		add("Band_02", "Egg", V(270, 34, 270), tilt, rgb(166, 220, 204), FLAT)
		add("Eye", "Egg", V(56, 34, 20), tilt * CFrame.new(46, -44, -110) * Forms.turn(0, -20, 0), rgb(236, 206, 190), FLAT)
		add("Moon", "Ball", Vector3.one * 40, CFrame.new(-190, 96, -40), rgb(206, 196, 232), FLAT)
		return ball
	end,

	twins = function(add, _rng)
		local large = add("Large", "Ball", Vector3.one * 210, CFrame.new(-90, 30, 0), rgb(128, 104, 206), FLAT)
		add("LargeCap", "Egg", V(150, 60, 150), CFrame.new(-90, 112, 0), rgb(170, 148, 232), FLAT)
		add("Small", "Ball", Vector3.one * 120, CFrame.new(100, -46, -30), rgb(214, 132, 176), FLAT)
		for index = 1, 9 do -- a bridge of bubbles from one to the other
			local share = index / 10
			local sag = math.sin(share * math.pi) * 34
			local spot = CFrame.new(-10 + share * 66, 16 - share * 46 + sag, -70)
			add(`Bridge_0{index}`, "Ball", Vector3.one * (11 + index % 3 * 5), spot, rgb(196, 196, 240), FLAT)
		end
		return large
	end,

	-- A small warm sun with a soft edge.
	ember = function(add, _rng)
		local ball = add("Ball", "Ball", Vector3.one * 190, CFrame.identity, rgb(255, 222, 170), FLAT)
		add("Glow_01", "Ball", Vector3.one * 236, CFrame.identity, rgb(255, 178, 130), Forms.glow(0.7))
		add("Glow_02", "Ball", Vector3.one * 300, CFrame.identity, rgb(255, 150, 160), Forms.glow(0.86))
		add("Glow_03", "Ball", Vector3.one * 390, CFrame.identity, rgb(214, 130, 200), Forms.glow(0.93))
		return ball
	end,
}

-- Example: galaxy, first piece of arm 1: share 0 -> 86 to the front of the disc, then the disc is tipped by 52 degrees:
-- (0, 0, -86) -> (0, 86 * sin 52, -86 * cos 52) = (0, 67.8, -52.9).
function Backdrop.build(parent: Instance, at: CFrame, opts: Options?): Model
	local options: Options = opts or {}
	local kind: string = options.kind or "cluster"
	local draw = DRAW[kind]
	assert(draw, `unknown backdrop piece {kind}`)
	local scale = options.scale or 1
	local model = Forms.model(parent, "Far_" .. kind, true)
	local add: Add = function(name, shape, size, offset, color, look)
		local frame = at * CFrame.new(offset.Position * scale) * offset.Rotation
		local part = Kit.part(model, name, shape, size * scale, frame, color, look)
		part.CastShadow = false
		return part
	end
	local root = draw(add, Random.new(options.seed or 6))
	Kit.setPivot(model, root, at)
	return model
end

return Backdrop
