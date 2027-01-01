--!strict
-- Builds an alien from its `look` (Config/Aliens) out of anchored Studio parts and animates it on the client.
-- All shapes are written in body heights (1 = look.scale studs) with the origin at the feet; front is -Z.
-- The model's pivot is the bottom centre. No Humanoid, no collisions, about 25 parts at most.
-- A look with `beast` is an animal made in Blender: one mesh with bones from StarPals.Assets.Beasts (tools/beasts.py stock),
-- moved by the client in Util/BeastMotion. The shapes stay as the fallback.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Types = require(script.Parent.Types)
local Conditions = require(script.Parent.Config.Conditions)
local Economy = require(script.Parent.Config.Economy)

type Look = Types.Look
export type BuildOptions = { size: Types.SizeId?, shiny: boolean?, weatherVariant: string?, silhouette: boolean?, dusk: boolean? }
export type Animation = {
	base: CFrame, -- where the alien stands; change it to move the alien
	stop: (self: Animation) -> (),
}

type Ellipsoid = { center: Vector3, radii: Vector3 }
type Body = {
	face: { Ellipsoid }, -- face parts sit on whichever of these is in front
	head: Ellipsoid, -- extras grow from this one
	eyeY: number,
	eyeX: number, -- half the distance between the eyes
	neck: { y: number, width: number, depth: number }, -- scarf
	back: Vector3, -- where a tail starts
	arms: Vector3?, -- right arm or side fin; mirrored
	feet: Vector3?, -- right foot; mirrored
	skin: Color3, -- colour around the face
	mouth: "smile" | "grin" | "tooth" | "small",
}
type Kit = {
	look: Look,
	add: (name: string, color: Color3, size: Vector3, cf: CFrame, role: string?, hinge: Vector3?) -> BasePart,
}

local AlienBuilder = {}

local V = Vector3.new
local WHITE = Color3.new(1, 1, 1)
local EYE = Color3.fromRGB(38, 28, 48)
local MOUTH = Color3.fromRGB(120, 44, 66)
local BLUSH = Color3.fromRGB(255, 132, 152)
local PEACH = Color3.fromRGB(255, 196, 200)
local LEAF = Color3.fromRGB(158, 222, 84)
local SILHOUETTE = Color3.fromRGB(34, 30, 52)
local SPARKLE_TEXTURE = "rbxasset://textures/particles/sparkles_main.dds"

-- Small helpers -------------------------------------------------------------

local function has(look: Look, extra: string): boolean
	return table.find(look.extras, extra) ~= nil
end

local function mix(a: Color3, b: Color3, share: number): Color3
	return a:Lerp(b, share)
end

local function darker(color: Color3, share: number): Color3
	local h, s, v = color:ToHSV()
	return Color3.fromHSV(h, math.min(1, s * (1 + share * 0.6)), v * (1 - share))
end

local function brighter(color: Color3): Color3
	local h, s, v = color:ToHSV()
	return Color3.fromHSV(h, math.min(1, s * 1.05), math.min(1, v * 1.12 + 0.08))
end

local function ellipsoid(center: Vector3, size: Vector3): Ellipsoid
	return { center = center, radii = size / 2 }
end

-- Frame on the front of the body at (x, y), looking outwards.
local function onFace(shapes: { Ellipsoid }, x: number, y: number): CFrame
	local bestZ, best = math.huge, shapes[1]
	for _, shape in shapes do
		local dx = (x - shape.center.X) / shape.radii.X
		local dy = (y - shape.center.Y) / shape.radii.Y
		local rest = 1 - dx * dx - dy * dy
		if rest > 0 then
			local z = shape.center.Z - shape.radii.Z * math.sqrt(rest)
			if z < bestZ then
				bestZ, best = z, shape
			end
		end
	end
	if bestZ == math.huge then
		bestZ = best.center.Z
	end
	local point = V(x, y, bestZ)
	local delta = point - best.center
	local normal = V(delta.X / best.radii.X ^ 2, delta.Y / best.radii.Y ^ 2, delta.Z / best.radii.Z ^ 2)
	return CFrame.lookAt(point, point + normal)
end

-- Frame on the surface in a direction, with +Y pointing outwards.
local function onSurface(shape: Ellipsoid, direction: Vector3): CFrame
	local d = direction.Unit
	local r = shape.radii
	local reach = 1 / math.sqrt((d.X / r.X) ^ 2 + (d.Y / r.Y) ^ 2 + (d.Z / r.Z) ^ 2)
	local point = shape.center + d * reach
	local offset = d * reach
	local up = V(offset.X / r.X ^ 2, offset.Y / r.Y ^ 2, offset.Z / r.Z ^ 2).Unit
	local right = up:Cross(V(0, 0, 1))
	right = if right.Magnitude < 0.05 then V(1, 0, 0) else right.Unit
	return CFrame.fromMatrix(point, right, up)
end

-- Bodies ----------------------------------------------------------------------

local bodies: { [string]: (Kit) -> Body } = {}

function bodies.blob(kit: Kit): Body
	local c = kit.look.primary
	local top, topSize = V(0, 0.5, 0), V(1.12, 0.98, 1.04)
	local base, baseSize = V(0, 0.29, 0.01), V(1.22, 0.56, 1.12)
	kit.add("Body", c, topSize, CFrame.new(top))
	kit.add("Body", c, baseSize, CFrame.new(base))
	return {
		face = { ellipsoid(top, topSize), ellipsoid(base, baseSize) },
		head = ellipsoid(top, topSize),
		eyeY = 0.47,
		eyeX = 0.235,
		neck = { y = 0.17, width = 1.23, depth = 1.12 },
		back = V(0, 0.2, 0.5),
		arms = V(0.6, 0.34, -0.12),
		feet = V(0.25, 0.05, -0.4),
		skin = c,
		mouth = "grin",
	}
end

function bodies.bean(kit: Kit): Body
	local look = kit.look
	local head, headSize = V(0, 0.63, 0), V(1, 0.76, 0.9)
	local hip, hipSize = V(0, 0.28, 0.02), V(0.76, 0.54, 0.7)
	kit.add("Body", look.primary, headSize, CFrame.new(head))
	kit.add("Body", look.primary, hipSize, CFrame.new(hip))
	kit.add("Belly", look.secondary, V(0.5, 0.38, 0.3), CFrame.new(0, 0.25, -0.215))
	return {
		face = { ellipsoid(head, headSize) },
		head = ellipsoid(head, headSize),
		eyeY = 0.58,
		eyeX = 0.235,
		neck = { y = 0.32, width = 0.93, depth = 0.86 },
		back = V(0, 0.2, 0.34),
		arms = V(0.41, 0.3, -0.1),
		feet = V(0.2, 0.05, -0.18),
		skin = look.primary,
		mouth = if look.eyes.style == "sleepy" then "small" else "smile",
	}
end

function bodies.drop(kit: Kit): Body
	local look = kit.look
	local main, mainSize = V(0, 0.52, 0), V(1.06, 1.02, 0.98)
	kit.add("Body", look.primary, mainSize, CFrame.new(main))
	kit.add("Tip", look.primary, V(0.3, 0.36, 0.28), CFrame.new(0, 1.05, 0.1) * CFrame.Angles(0.6, 0, 0), "sway", V(0, 0.95, 0.05))
	kit.add("Belly", look.secondary, V(0.62, 0.36, 0.3), CFrame.new(0, 0.2, -0.33) * CFrame.Angles(-0.35, 0, 0))
	return {
		face = { ellipsoid(main, mainSize) },
		head = ellipsoid(main, mainSize),
		eyeY = 0.45,
		eyeX = 0.235,
		neck = { y = 0.16, width = 0.98, depth = 0.92 },
		back = V(0, 0.22, 0.44),
		arms = V(0.52, 0.32, -0.1),
		feet = V(0.21, 0.04, -0.28),
		skin = look.primary,
		mouth = "small",
	}
end

function bodies.puff(kit: Kit): Body
	local look = kit.look
	local center, size = V(0, 0.5, -0.04), V(0.98, 0.9, 0.9)
	local fluff = if has(look, "crown") then mix(look.primary, look.accent, 0.4) else mix(look.primary, look.secondary, 0.25)
	kit.add("Body", look.primary, size, CFrame.new(center))
	local k = if has(look, "crown") then 0.88 else 1
	kit.add("Fluff", fluff, k * V(0.56, 0.44, 0.56), CFrame.new(0, 0.82, 0.08))
	for _, side in { -1, 1 } do
		kit.add("Fluff", fluff, k * V(0.52, 0.52, 0.6), CFrame.new(side * 0.36, 0.64, 0.1))
		kit.add("Fluff", fluff, k * V(0.56, 0.46, 0.62), CFrame.new(side * 0.32, 0.27, 0.06))
	end
	return {
		face = { ellipsoid(center, size) },
		head = ellipsoid(V(0, 0.55, 0.04), V(1.12, 0.98, 0.84)),
		eyeY = 0.47,
		eyeX = 0.215,
		neck = { y = 0.15, width = 1.02, depth = 0.98 },
		back = V(0, 0.22, 0.38),
		arms = nil,
		feet = V(0.2, 0.04, -0.26),
		skin = look.primary,
		mouth = if has(look, "crown") then "grin" else "smile",
	}
end

function bodies.star(kit: Kit): Body
	local look = kit.look
	local center, size = V(0, 0.5, 0), V(0.86, 0.82, 0.62)
	kit.add("Body", look.primary, size, CFrame.new(center))
	for index = 0, 4 do
		local angle = math.rad(90 + index * 72)
		local out = V(math.cos(angle), math.sin(angle), 0)
		local arm = CFrame.fromMatrix(center + out * 0.31, V(out.Y, -out.X, 0), out)
		kit.add("Body", look.primary, V(0.36, 0.62, 0.38), arm)
	end
	return {
		face = { ellipsoid(center, size) },
		head = ellipsoid(V(0, 0.56, 0), V(0.8, 1.02, 0.5)),
		eyeY = 0.47,
		eyeX = 0.2,
		neck = { y = 0.24, width = 0.8, depth = 0.6 },
		back = V(0, 0.35, 0.22),
		arms = nil,
		feet = nil,
		skin = look.primary,
		mouth = "tooth",
	}
end

function bodies.jelly(kit: Kit): Body
	local look = kit.look
	local dome, domeSize = V(0, 0.7, 0), V(1.12, 0.84, 1.04)
	kit.add("Body", look.primary, domeSize, CFrame.new(dome))
	kit.add("Rim", look.secondary, V(1.18, 0.34, 1.1), CFrame.new(0, 0.48, 0))
	local color = mix(look.accent, look.secondary, 0.35)
	for _, spec in { V(-0.36, 0.52, -0.2), V(-0.12, 0.4, -0.32), V(0.13, 0.55, -0.32), V(0.36, 0.44, -0.18), V(0, 0.56, 0.28) } do
		-- X and Z are the place, Y is the length.
		kit.add("Tentacle", color, V(0.18, spec.Y, 0.18), CFrame.new(spec.X, 0.47 - spec.Y / 2, spec.Z), "sway", V(spec.X, 0.45, spec.Z))
	end
	return {
		face = { ellipsoid(dome, domeSize) },
		head = ellipsoid(dome, domeSize),
		eyeY = 0.71,
		eyeX = 0.235,
		neck = { y = 0.4, width = 1.1, depth = 1 },
		back = V(0, 0.45, 0.45),
		arms = nil,
		feet = nil,
		skin = look.primary,
		mouth = "small",
	}
end

function bodies.shell(kit: Kit): Body
	local look = kit.look
	local head, headSize = V(0, 0.36, -0.27), V(0.92, 0.7, 0.76)
	local shell = ellipsoid(V(0, 0.54, 0.16), V(1.16, 0.9, 0.98))
	kit.add("Body", look.secondary, headSize, CFrame.new(head))
	kit.add("Shell", look.primary, shell.radii * 2, CFrame.new(shell.center))
	kit.add("Rim", darker(look.primary, 0.14), V(1.24, 0.22, 1.08), CFrame.new(0, 0.25, 0.15))
	if not has(look, "spots") then
		kit.add("Swirl", mix(look.primary, look.accent, 0.55), V(0.62, 0.12, 0.56), onSurface(shell, V(0, 1, -0.25)) * CFrame.new(0, -0.03, 0))
	end
	return {
		face = { ellipsoid(head, headSize) },
		head = shell,
		eyeY = 0.38,
		eyeX = 0.215,
		neck = { y = 0.14, width = 0.9, depth = 0.8 },
		back = V(0, 0.18, 0.6),
		arms = nil,
		feet = V(0.28, 0.05, -0.42),
		skin = look.secondary,
		mouth = "smile",
	}
end

function bodies.worm(kit: Kit): Body
	local look = kit.look
	-- A stack of rings that gets wider towards the ground, the tail end peeks out behind.
	local head, headSize = V(0, 0.76, -0.06), V(0.9, 0.72, 0.82)
	kit.add("Body", look.primary, headSize, CFrame.new(head))
	kit.add("Body", look.secondary, V(0.74, 0.28, 0.7), CFrame.new(0, 0.44, -0.02))
	kit.add("Body", look.primary, V(0.86, 0.28, 0.8), CFrame.new(0, 0.28, 0))
	kit.add("Body", look.secondary, V(0.98, 0.28, 0.9), CFrame.new(0, 0.13, 0.02))
	kit.add("Body", look.primary, V(0.46, 0.46, 0.46), CFrame.new(0.5, 0.27, 0.36), "sway", V(0, 0.2, 0.2))
	kit.add("TailEnd", look.accent, V(0.28, 0.3, 0.28), CFrame.new(0.64, 0.53, 0.36), "sway", V(0, 0.2, 0.2))
	return {
		face = { ellipsoid(head, headSize) },
		head = ellipsoid(head, headSize),
		eyeY = 0.72,
		eyeX = 0.22,
		neck = { y = 0.44, width = 0.8, depth = 0.76 },
		back = V(-0.2, 0.2, 0.3),
		arms = nil,
		feet = nil,
		skin = look.primary,
		mouth = "tooth",
	}
end

-- Face, limbs and extras of the cute aliens -----------------------------------

local function addFace(kit: Kit, body: Body)
	local look = kit.look
	local size = look.eyes.size
	local sleepy, sparkle = look.eyes.style == "sleepy", look.eyes.style == "sparkle"
	local eyeSize = V(if sparkle then 0.94 else 0.86, 1, 0.4) * size
	local eyeShape = ellipsoid(Vector3.zero, eyeSize)
	-- A pale accent would look like a blind eye, so the iris takes the body colour then.
	local _, saturation = look.accent:ToHSV()
	local iris = mix(if saturation < 0.4 then brighter(look.primary) else look.accent, WHITE, if sparkle then 0.35 else 0.15)

	-- On a pink body a pink cheek looks like a dent.
	local pink = V(BLUSH.R - body.skin.R, BLUSH.G - body.skin.G, BLUSH.B - body.skin.B).Magnitude < 0.2
	local blush = if pink then PEACH else mix(BLUSH, body.skin, 0.12)

	-- Closed eyes are dark strokes, light ones on a dark body.
	local _, _, light = body.skin:ToHSV()
	local lash = if light < 0.75 then mix(look.accent, WHITE, 0.4) else EYE

	local function onEye(eye: CFrame, x: number, y: number): CFrame
		return eye * onFace({ eyeShape }, x * eyeSize.X, y * eyeSize.Y)
	end

	for _, side in { -1, 1 } do
		local eye = onFace(body.face, side * body.eyeX, body.eyeY)
		local hinge = eye.Position
		if sleepy then
			-- Closed and content: a thin arc of three strokes that hangs down in the middle.
			for step = -1, 1 do
				local stroke = onFace(body.face, side * body.eyeX + step * size * 0.27, body.eyeY + (if step == 0 then -0.12 else 0) * size)
				kit.add("EyeLash", lash, V(0.52, 0.26, 0.24) * size, stroke * CFrame.Angles(0, 0, step * 0.72))
			end
		else
			eye *= CFrame.new(0, 0, size * 0.1) -- sunk in, so the outer rim does not stand off the head
			kit.add("Eye", EYE, eyeSize, eye, "eye", hinge)
			kit.add("EyeIris", iris, V(if sparkle then 0.48 else 0.4, 0.26, 0.08) * size, onEye(eye, 0, -0.29), "eye", hinge)
			kit.add("EyeGlint", WHITE, V(0.34, 0.36, 0.1) * size, onEye(eye, 0.14, 0.2), "eye", hinge)
			local small = if sparkle then 0.2 else 0.16
			kit.add("EyeGlint", WHITE, V(small, small, 0.08) * size, onEye(eye, -0.2, -0.1), "eye", hinge)
		end
		local cheek = onFace(body.face, side * (body.eyeX + size * 0.38), body.eyeY - size * 0.6)
		kit.add("Cheek", blush, V(0.17, 0.1, 0.03), cheek)
	end

	local mouthY = body.eyeY - size * 0.46
	if body.mouth == "small" then
		kit.add("Mouth", MOUTH, V(0.12, 0.13, 0.05), onFace(body.face, 0, mouthY + size * 0.05))
		return
	end
	-- An open smile: a dark oval whose upper half is hidden by the upper lip.
	local width = if body.mouth == "grin" then 0.23 else 0.18
	kit.add("Mouth", MOUTH, V(width, 0.16, 0.028), onFace(body.face, 0, mouthY))
	kit.add("Lip", body.skin, V(width * 1.12, 0.085, 0.034), onFace(body.face, 0, mouthY + 0.05))
	if body.mouth == "tooth" then
		kit.add("Tooth", WHITE, V(0.05, 0.05, 0.03), onFace(body.face, 0.03, mouthY - 0.005) * CFrame.new(0, 0, -0.014))
	elseif body.mouth == "grin" then
		kit.add("Tongue", mix(BLUSH, MOUTH, 0.2), V(0.11, 0.06, 0.03), onFace(body.face, 0, mouthY - 0.045) * CFrame.new(0, 0, -0.014))
	end
end

local extras: { [string]: (Kit, Body) -> () } = {}

function extras.antenna(kit: Kit, body: Body)
	for _, side in { -1, 1 } do
		local root = onSurface(body.head, V(side * 0.34, 1, -0.1)) * CFrame.Angles(0, 0, side * -0.12)
		local hinge = root.Position
		kit.add("Stem", darker(kit.look.primary, 0.12), V(0.08, 0.22, 0.08), root * CFrame.new(0, 0.06, 0), "sway", hinge)
		kit.add("Bulb", kit.look.accent, V(0.2, 0.2, 0.2), root * CFrame.new(0, 0.21, 0), "sway", hinge)
	end
end

function extras.ears(kit: Kit, body: Body)
	local look = kit.look
	if look.body == "worm" then
		-- A worm only has two soft nubs.
		for _, side in { -1, 1 } do
			local root = onSurface(body.head, V(side * 0.5, 1, -0.1))
			kit.add("Nub", look.accent, V(0.19, 0.26, 0.19), root * CFrame.new(0, 0.03, 0), "sway", root.Position)
		end
		return
	end
	local fins = has(look, "fin")
	local long = look.body == "bean" or look.body == "star"
	local outer = if fins then V(0.24, 0.42, 0.12) elseif long then V(0.27, 0.5, 0.16) else V(0.36, 0.36, 0.16)
	local color = if fins then look.accent else look.primary
	for _, side in { -1, 1 } do
		local direction = if long then V(side * 0.6, 1, 0.05) else V(side * 0.85, 1, 0)
		local root = onSurface(body.head, direction)
		-- Next to fins the ears are fins too: pointed and leaning out.
		local lean = if fins then side * -0.5 elseif long then side * 0.12 else 0
		local ear = root * CFrame.Angles(0, 0, lean) * CFrame.new(0, outer.Y * 0.32, 0)
		kit.add("Ear", color, outer, ear, "sway", root.Position)
		kit.add("EarInner", mix(BLUSH, WHITE, if fins then 0.55 else 0.3), outer * V(0.58, 0.62, 0.5), ear * CFrame.new(0, -0.01, -outer.Z * 0.36), "sway", root.Position)
	end
end

function extras.tail(kit: Kit, body: Body)
	local look = kit.look
	local root = CFrame.new(body.back) * CFrame.Angles(0.75, 0, -0.75)
	kit.add("Tail", look.primary, V(0.22, 0.46, 0.22), root * CFrame.new(0, 0.16, 0), "wag", body.back)
	kit.add("TailTip", look.accent, V(0.3, 0.32, 0.3), root * CFrame.new(0, 0.4, 0), "wag", body.back)
end

function extras.wings(kit: Kit, body: Body)
	local look = kit.look
	local color = mix(look.accent, WHITE, 0.45)
	local width = body.head.radii.X
	for _, side in { -1, 1 } do
		local hinge = V(side * width * 0.75, 0.52, 0.24)
		local root = CFrame.new(hinge) * CFrame.Angles(0, side * 0.3, side * 0.5)
		kit.add("Wing", color, V(0.56, 0.34, 0.09), root * CFrame.new(side * 0.26, 0.04, 0), "flap", hinge)
		kit.add("Wing", mix(color, look.accent, 0.4), V(0.38, 0.24, 0.08), root * CFrame.new(side * 0.18, -0.16, 0.02), "flap", hinge)
	end
end

function extras.spots(kit: Kit, body: Body)
	local look = kit.look
	local color = if look.body == "shell" then look.accent else mix(look.accent, look.secondary, 0.25)
	local places = { { V(-0.45, 1, -0.45), 0.25 }, { V(0.5, 0.95, -0.2), 0.19 }, { V(0.95, 0.55, 0.05), 0.22 } }
	if look.body == "shell" then
		places = { { V(-0.55, 0.85, -0.55), 0.36 }, { V(0.42, 1, -0.6), 0.29 }, { V(0.95, 0.5, -0.25), 0.32 } } -- above the face
	end
	for index, place in places do
		local size = place[2] :: number
		local tone = if look.body == "shell" and index == 2 then mix(BLUSH, WHITE, 0.35) else color
		kit.add("Spot", tone, V(size, 0.05, size), onSurface(body.head, place[1] :: Vector3))
	end
end

function extras.crown(kit: Kit, body: Body)
	local look = kit.look
	if look.body == "puff" then
		-- A sun: rays around the head instead of a crown.
		for index = 0, 7 do
			local angle = math.rad(-35 + index * 250 / 7)
			local out = V(math.cos(angle), math.sin(angle), 0)
			local ray = CFrame.fromMatrix(V(0, 0.52, 0.12) + out * V(0.66, 0.6, 0), V(out.Y, -out.X, 0), out)
			kit.add("Ray", if index % 2 == 0 then look.accent else brighter(look.accent), V(0.24, 0.36, 0.18), ray, "sway", ray.Position)
		end
		return
	end
	local root = onSurface(body.head, V(0, 1, -0.12)) * CFrame.new(0, 0.05, 0)
	local h, s, v = look.secondary:ToHSV()
	local crystal = Color3.fromHSV(h, math.min(1, s * 1.35 + 0.05), v)
	for index = -1, 1 do
		local height = if index == 0 then 0.42 else 0.32
		local tip = root * CFrame.new(index * 0.145, height * 0.3, -0.05) * CFrame.Angles(0, 0, index * -0.28)
		kit.add("CrownTip", if index == 0 then mix(crystal, WHITE, 0.2) else crystal, V(0.15, height, 0.15), tip)
	end
	kit.add("CrownRing:Cylinder", look.accent, V(0.13, 0.5, 0.47), root * CFrame.Angles(0, 0, math.pi / 2))
end

function extras.fin(kit: Kit, body: Body)
	local look = kit.look
	local root = onSurface(body.head, V(0, 1, 0.25))
	kit.add("Fin", look.accent, V(0.2, 0.4, 0.42), root * CFrame.new(0, 0.08, 0.04) * CFrame.Angles(0.5, 0, 0), "sway", root.Position)
	local x = body.head.radii.X
	for _, side in { -1, 1 } do
		local hinge = V(side * x * 0.9, 0.38, -0.05)
		local fin = CFrame.new(hinge) * CFrame.Angles(0, side * 0.25, side * -0.3) * CFrame.new(side * 0.2, 0, 0)
		kit.add("SideFin", look.accent, V(0.5, 0.32, 0.11), fin, "flap", hinge)
	end
end

function extras.leaf(kit: Kit, body: Body)
	local look = kit.look
	local root = onSurface(body.head, V(0, 1, -0.05))
	local top = root * CFrame.new(0, 0.15, 0)
	kit.add("Stem", darker(LEAF, 0.18), V(0.08, 0.26, 0.08), root * CFrame.new(0, 0.05, 0), "sway", root.Position)
	for _, side in { -1, 1 } do
		local leaf = top * CFrame.Angles(0, side * 0.35, side * -1.05) * CFrame.new(0, 0.23, 0)
		kit.add("Leaf", if side == 1 then LEAF else darker(LEAF, 0.08), V(0.24, 0.48, 0.1), leaf, "sway", root.Position)
	end
	kit.add("Bud", look.accent, V(0.2, 0.2, 0.2), top * CFrame.new(0, 0.06, 0), "sway", root.Position)
end

function extras.scarf(kit: Kit, body: Body)
	local look = kit.look
	local neck = body.neck
	local color = if look.body == "blob" then look.secondary else look.accent
	if neck.y < 0.25 then
		-- Round bodies wear it low, like a royal collar with a medal: a long end would cover the ground.
		kit.add("Scarf", darker(color, 0.12), V(neck.width * 1.02, 0.42, neck.depth * 1.02), CFrame.new(0, neck.y, 0))
		kit.add("Medal", look.accent, V(0.17, 0.17, 0.07), CFrame.new(0, neck.y, -neck.depth * 0.515))
		return
	end
	local tall = if look.body == "bean" then 0.42 else 0.32
	kit.add("Scarf", color, V(neck.width, tall, neck.depth), CFrame.new(0, neck.y, 0))
	local hinge = V(-0.3, neck.y, -neck.depth * 0.38)
	local finish = CFrame.new(-0.31, neck.y - 0.1, -neck.depth * 0.42) * CFrame.Angles(0, 0.6, 0) * CFrame.Angles(0.12, 0, -0.18)
	kit.add("ScarfEnd", darker(color, 0.06), V(0.3, 0.44, 0.14), finish, "sway", hinge)
	for index = 0, 1 do
		kit.add("ScarfStripe", mix(look.secondary, WHITE, 0.5), V(0.29 - index * 0.06, 0.07, 0.152 - index * 0.02), finish * CFrame.new(0, -0.03 - index * 0.1, 0), "sway", hinge)
	end
	if look.body == "bean" and #look.extras == 1 then
		-- Nothing on its head yet: a knitted hat that matches.
		local knit = mix(look.secondary, WHITE, 0.5)
		kit.add("Hat", color, V(0.82, 0.56, 0.76), CFrame.new(0, 0.93, 0.03))
		kit.add("HatBand", knit, V(0.92, 0.19, 0.84), CFrame.new(0, 0.86, 0.02))
		kit.add("Pompom", knit, V(0.25, 0.25, 0.25), CFrame.new(0, 1.26, 0.03), "sway", V(0, 1.16, 0.03))
	end
end

local function addLimbs(kit: Kit, body: Body)
	local look = kit.look
	local walks = look.motion ~= "float" and look.motion ~= "hover"
	local color = if body.skin == look.secondary then darker(look.secondary, 0.08) else darker(look.primary, 0.1)
	for _, side in { -1, 1 } do
		if body.feet and walks then
			local p = body.feet
			kit.add("Foot", color, V(0.26, 0.15, 0.32), CFrame.new(side * p.X, p.Y + 0.02, p.Z))
		end
		if body.arms and not has(look, "wings") and not has(look, "fin") and not has(look, "crown") then
			local p = V(side * body.arms.X, body.arms.Y, body.arms.Z)
			kit.add("Arm", color, V(0.17, 0.27, 0.19), CFrame.new(p) * CFrame.Angles(-0.3, 0, side * 0.55), "sway", p + V(0, 0.1, 0))
		end
	end
end

-- The two mythics: angular, dark, glowing ------------------------------------

type ShardTools = {
	block: (name: string, color: Color3, size: Vector3, cf: CFrame, role: string?, hinge: Vector3?) -> (),
	spike: (name: string, color: Color3, size: Vector3, cf: CFrame, role: string?, hinge: Vector3?) -> (),
	gable: (name: string, color: Color3, size: Vector3, cf: CFrame, role: string?, hinge: Vector3?) -> (),
	glow: (name: string, size: Vector3, cf: CFrame, role: string?, hinge: Vector3?) -> (),
}

local function shardTools(kit: Kit): ShardTools
	return {
		block = function(name, color, size, cf, role, hinge)
			kit.add(name .. ":Block", color, size, cf, role, hinge)
		end,
		-- Tapers to a point at the top; cf is the middle of the foot.
		spike = function(name, color, size, cf, role, hinge)
			kit.add(name .. ":Corner", color, size, cf * CFrame.new(0, size.Y / 2, 0), role, hinge)
		end,
		-- Two wedges: a triangle seen from the front, pointing up.
		gable = function(name, color, size, cf, role, hinge)
			for _, side in { -1, 1 } do
				local half = cf * CFrame.new(side * size.X / 4, 0, 0) * CFrame.Angles(0, side * -math.pi / 2, 0)
				kit.add(name .. ":Wedge", color, V(size.Z, size.Y, size.X / 2), half, role, hinge)
			end
		end,
		glow = function(name, size, cf, role, hinge)
			kit.add(name .. ":Neon", kit.look.accent, size, cf, role, hinge)
		end,
	}
end

local deg = math.rad

-- A heavy beast on four legs: low head, wide horns, a ridge of spikes.
local function buildBeast(kit: Kit)
	local look, tools = kit.look, shardTools(kit)
	local dark, plate = look.primary, look.secondary
	tools.block("Torso", dark, V(0.62, 0.36, 0.72), CFrame.new(0, 0.46, 0.14))
	tools.gable("Hump", plate, V(0.74, 0.3, 0.6), CFrame.new(0, 0.77, 0.12))
	tools.block("Skull", dark, V(0.62, 0.38, 0.44), CFrame.new(0, 0.45, -0.52))
	tools.gable("Forehead", plate, V(0.74, 0.24, 0.5), CFrame.new(0, 0.74, -0.54) * CFrame.Angles(deg(-8), 0, 0))
	tools.block("Snout", plate, V(0.3, 0.17, 0.2), CFrame.new(0, 0.33, -0.8))
	for _, side in { -1, 1 } do
		local tilt = CFrame.Angles(0, 0, deg(side * 20))
		local slit = V(side * 0.165, 0.53, -0.745)
		tools.glow("EyeSlit", V(0.23, look.eyes.size * 0.52, 0.04), CFrame.new(slit) * tilt, "eye", slit)
		tools.spike("Tusk", mix(look.accent, WHITE, 0.65), V(0.1, 0.2, 0.1), CFrame.new(side * 0.21, 0.24, -0.86) * CFrame.Angles(0, 0, deg(side * -8)))
		tools.block("Leg", dark, V(0.21, 0.4, 0.24), CFrame.new(side * 0.38, 0.2, -0.06) * CFrame.Angles(0, 0, deg(side * 7)))
		tools.glow("Claw", V(0.2, 0.07, 0.12), CFrame.new(side * 0.4, 0.05, -0.21))
		tools.block("Leg", dark, V(0.18, 0.32, 0.22), CFrame.new(side * 0.26, 0.16, 0.36))
		if has(look, "horns") then
			-- Out to the side, then up and forward.
			local root = CFrame.new(side * 0.26, 0.62, -0.5) * CFrame.Angles(0, 0, deg(side * -72))
			tools.block("Horn", plate, V(0.14, 0.3, 0.14), root * CFrame.new(0, 0.13, 0))
			tools.spike("HornTip", look.accent, V(0.15, 0.46, 0.15), CFrame.new(side * 0.51, 0.65, -0.51) * CFrame.Angles(deg(-22), 0, deg(side * -6)))
		end
	end
	if has(look, "spikes") then
		for index = 0, 2 do
			local size = 0.36 - index * 0.06
			tools.spike("Spike", if index == 0 then look.accent else plate, V(0.17, size, 0.2), CFrame.new(0, 0.84 - index * 0.06, -0.04 + index * 0.2) * CFrame.Angles(deg(12 + index * 16), 0, 0))
		end
	end
	if has(look, "tail") then
		local hinge = V(0, 0.45, 0.46)
		tools.block("Tail", dark, V(0.17, 0.17, 0.44), CFrame.new(0.1, 0.46, 0.66) * CFrame.Angles(deg(-14), deg(26), 0), "wag", hinge)
		tools.spike("TailTip", look.accent, V(0.17, 0.36, 0.17), CFrame.new(0.19, 0.5, 0.84) * CFrame.Angles(deg(50), 0, deg(-24)), "wag", hinge)
	end
end

-- A floating crystal spirit: kite body, loose claws, a fan of shards behind it.
local function buildSpirit(kit: Kit)
	local look, tools = kit.look, shardTools(kit)
	local dark, plate = look.primary, look.secondary
	local down = CFrame.Angles(0, 0, math.pi)
	local ice = mix(plate, look.accent, 0.5) -- the shards catch the light, only the core stays dark
	tools.gable("Torso", dark, V(0.78, 0.62, 0.36), CFrame.new(0, 0.35, 0) * down)
	tools.glow("Core", V(0.24, 0.24, 0.09), CFrame.new(0, 0.45, -0.17) * CFrame.Angles(0, 0, deg(45)))
	tools.gable("Skull", dark, V(0.68, 0.46, 0.42), CFrame.new(0, 0.8, -0.12) * down)
	tools.gable("Forehead", plate, V(0.74, 0.24, 0.46), CFrame.new(0, 1.12, -0.12))
	for _, side in { -1, 1 } do
		local slit = V(side * 0.15, 0.93, -0.335)
		tools.glow("EyeSlit", V(0.2, look.eyes.size * 0.6, 0.04), CFrame.new(slit) * CFrame.Angles(0, 0, deg(side * 22)), "eye", slit)
		tools.spike("Shoulder", ice, V(0.34, 0.56, 0.36), CFrame.new(side * 0.24, 0.52, 0) * CFrame.Angles(0, 0, deg(side * -58)))
		local hinge = V(side * 0.5, 0.5, 0)
		tools.gable("Claw", dark, V(0.27, 0.46, 0.22), CFrame.new(side * 0.56, 0.32, -0.1) * CFrame.Angles(0, 0, deg(side * 14)) * down, "sway", hinge)
		if has(look, "horns") then
			tools.spike("Horn", look.accent, V(0.14, 0.46, 0.15), CFrame.new(side * 0.25, 1.04, -0.1) * CFrame.Angles(0, 0, deg(side * -24)))
		end
		if has(look, "spikes") then
			tools.spike("Spike", ice, V(0.22, 0.82, 0.16), CFrame.new(side * 0.14, 0.6, 0.2) * CFrame.Angles(deg(10), 0, deg(side * -46)), "sway", V(0, 0.5, 0.2))
			tools.spike("Spike", look.accent, V(0.15, 0.64, 0.12), CFrame.new(side * 0.12, 0.46, 0.22) * CFrame.Angles(deg(10), 0, deg(side * -84)), "sway", V(0, 0.5, 0.2))
		end
	end
	tools.glow("Point", V(0.1, 0.1, 0.1), CFrame.new(0, 0, 0) * CFrame.Angles(0, 0, deg(45)))
end

local function buildShard(kit: Kit)
	if kit.look.motion == "hover" or kit.look.motion == "float" then
		buildSpirit(kit)
	else
		buildBeast(kit)
	end
end

-- Effects of variants ------------------------------------------------------------

local function sparkles(parent: Instance, color: ColorSequence, height: number, rate: number)
	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = "Sparkles"
	emitter.Texture = SPARKLE_TEXTURE
	emitter.Color = color
	emitter.LightEmission = 0.8
	emitter.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0),
		NumberSequenceKeypoint.new(0.3, height * 0.16),
		NumberSequenceKeypoint.new(1, 0),
	})
	emitter.Lifetime = NumberRange.new(0.7, 1.3)
	emitter.Speed = NumberRange.new(0.2, 0.8)
	emitter.SpreadAngle = Vector2.new(180, 180)
	emitter.Rate = rate
	emitter.Parent = parent
end

-- Animals with bones ---------------------------------------------------------------

local function template(id: string?): Model?
	local game_ = ReplicatedStorage:FindFirstChild("StarPals")
	local assets = game_ and game_:FindFirstChild("Assets")
	local beasts = assets and assets:FindFirstChild("Beasts")
	local found = if beasts and id then beasts:FindFirstChild(id) else nil
	return if found and found:IsA("Model") then found else nil
end

-- Still in the shade of its cover: one sees what kind of animal it is, not yet its colours.
-- A painted texture stays as it is (a tinted one takes seconds to load), the highlight of AlienPresenter darkens it.
local DUSK = Color3.fromRGB(88, 92, 122)

local function buildAnimal(source: Model, shown: Look, height: number, opts: BuildOptions, weather: any): Model
	local model = source:Clone()
	model.Name = "Alien"
	model:SetAttribute("Beast", source.Name)
	model:ScaleTo(height / (source:GetAttribute("Height") :: number))
	local body = (model :: any).Body :: MeshPart
	for _, part in model:GetChildren() do
		if not part:IsA("MeshPart") then
			continue
		end
		part.CastShadow = part == body
		local paint = part:FindFirstChildOfClass("SurfaceAppearance") -- hero pieces have a painted texture that hides part.Color
		if opts.silhouette then
			if paint then
				paint:Destroy()
			end
			part.Color = SILHOUETTE
			part.Material = Enum.Material.SmoothPlastic
		elseif opts.dusk then
			part.Color = if part == body then DUSK else mix(part.Color, DUSK, 0.6)
			part.Material = Enum.Material.SmoothPlastic -- nothing glows yet
		elseif part == body then -- the paint of the animal is in its vertices, this colour is laid over it
			local tint = if opts.shiny then mix(WHITE, shown.accent, 0.4) else WHITE
			part.Color = if weather then mix(tint, weather.color, 0.3) else tint
			part.Reflectance = if opts.shiny then 0.12 else 0
			if paint then -- the colour below it is seen only until the texture is there: that of the animal, not white
				paint.Color = part.Color
				part.Color = mix(source:FindFirstChild("Body") and (source :: any).Body.Color or WHITE, part.Color, 0.15)
			end
		end
	end
	if not opts.silhouette and not opts.dusk then
		if opts.shiny then
			sparkles(body, ColorSequence.new(WHITE, brighter(shown.accent)), height, 5)
		end
		if weather then
			sparkles(body, ColorSequence.new(weather.color), height, 4)
		end
		if model:FindFirstChild("Glow") then
			local light = Instance.new("PointLight")
			light.Color, light.Brightness, light.Range, light.Shadows = (model :: any).Glow.Color, 0.6, height * 2.5, false
			light.Parent = body
		end
	end
	model:SetAttribute("Height", height)
	return model
end

-- Public API -----------------------------------------------------------------------

function AlienBuilder.build(look: Look, options: BuildOptions?): Model
	local opts: BuildOptions = options or {}
	local size = Economy.sizes.byId[opts.size or "normal"]
	assert(size, "AlienBuilder: unknown size")
	local height = look.scale * size.scale
	local weather = if opts.weatherVariant then Conditions.weather.byId[opts.weatherVariant] else nil

	local animal = template(look.beast)
	if animal then
		return buildAnimal(animal, look, height, opts, weather)
	end

	local shown = table.clone(look)
	if opts.shiny then
		shown.primary = brighter(shown.primary)
		shown.secondary = mix(shown.secondary, WHITE, 0.4)
		shown.accent = brighter(shown.accent)
	end
	if weather then
		shown.primary = mix(shown.primary, weather.color, 0.35)
		shown.secondary = mix(shown.secondary, weather.color, 0.25)
	end

	local model = Instance.new("Model")
	model.Name = "Alien"
	local main: BasePart? = nil

	local function add(name: string, color: Color3, partSize: Vector3, cf: CFrame, role: string?, hinge: Vector3?): BasePart
		local label, kind = string.match(name, "^(%a+):(%a+)$")
		local part: BasePart
		if kind == "Wedge" then
			part = Instance.new("WedgePart")
		elseif kind == "Corner" then
			part = Instance.new("CornerWedgePart")
		else
			local plain = Instance.new("Part")
			if kind == "Cylinder" then
				plain.Shape = Enum.PartType.Cylinder
			elseif not kind then
				-- A sphere mesh stretches with the part, a Ball part would stay round.
				local mesh = Instance.new("SpecialMesh")
				mesh.MeshType = Enum.MeshType.Sphere
				mesh.Parent = plain
			end
			part = plain
		end
		part.Name = label or name
		part.Anchored = true
		part.CanCollide = false
		part.CanTouch = false
		part.CanQuery = false
		part.TopSurface = Enum.SurfaceType.Smooth
		part.BottomSurface = Enum.SurfaceType.Smooth
		part.Material = Enum.Material.SmoothPlastic
		part.Size = partSize * height
		part.CFrame = CFrame.new(cf.Position * height) * cf.Rotation
		part.Color = color
		part.CastShadow = part.Name == "Body" or part.Name == "Shell" or part.Name == "Torso"
		if opts.silhouette then
			part.Color = SILHOUETTE
		elseif kind == "Neon" or part.Name == "EyeGlint" or (part.Name == "Bulb" and has(look, "glow")) then
			part.Material = Enum.Material.Neon
		elseif opts.shiny then
			part.Reflectance = 0.16
		end
		if role then
			part:SetAttribute("Role", role)
			part:SetAttribute("Hinge", (hinge or cf.Position) * height)
		end
		part.Parent = model
		if not main then
			main = part
		end
		return part
	end

	local kit: Kit = { look = shown, add = add }
	if look.body == "shard" then
		buildShard(kit)
	else
		local makeBody = bodies[look.body]
		assert(makeBody, `AlienBuilder: unknown body '{look.body}'`)
		local body = makeBody(kit)
		addLimbs(kit, body)
		addFace(kit, body)
		for _, name in look.extras do
			local addExtra = extras[name]
			if addExtra then
				addExtra(kit, body)
			end
		end
	end

	local center = main :: BasePart
	if not opts.silhouette then
		if has(look, "glow") or look.body == "shard" then
			local light = Instance.new("PointLight")
			light.Color = shown.accent
			light.Brightness = 0.7
			light.Range = height * 2.5
			light.Shadows = false
			light.Parent = center
		end
		if opts.shiny then
			sparkles(center, ColorSequence.new(WHITE, brighter(look.accent)), height, 7)
		end
		if weather then
			sparkles(center, ColorSequence.new(weather.color, shown.accent), height, 5)
		end
		if weather and weather.id == "bubble_rain" then
			local bubble = add("Bubble", mix(weather.color, WHITE, 0.4), V(1.5, 1.5, 1.5), CFrame.new(0, 0.55, 0))
			bubble.Material = Enum.Material.Glass
			bubble.Transparency = 0.78
		end
	end

	model.WorldPivot = CFrame.identity
	model:SetAttribute("Height", height)
	return model
end

-- Animation --------------------------------------------------------------------------

type Moving = { part: BasePart, offset: CFrame, role: string?, hinge: Vector3, side: number, size: Vector3 }
type Player = { update: (now: number) -> () }

local playing: { [Player]: boolean } = {}
local loop: RBXScriptConnection? = nil

local function startLoop()
	if loop then
		return
	end
	loop = RunService.PreRender:Connect(function()
		local now = os.clock()
		for player in playing do
			player.update(now)
		end
		if next(playing) == nil and loop then
			loop:Disconnect()
			loop = nil
		end
	end)
end

-- Pose of the whole body at time t: offset from the ground, tilt and squash (1 = none). Heights in body heights.
local motions: { [string]: (t: number) -> (number, number, number, number) } = {
	bounce = function(t: number)
		local phase = t % 1.1 / 1.1
		local hop = if phase < 0.45 then math.sin(phase / 0.45 * math.pi) else 0
		local land = if phase >= 0.45 and phase < 0.65 then math.sin((phase - 0.45) / 0.2 * math.pi) else 0
		return hop * 0.2, 0, 0, 1 + hop * 0.05 - land * 0.1
	end,
	float = function(t: number)
		return 0.18 + math.sin(t * 1.6) * 0.07, math.sin(t * 0.9) * 0.05, math.sin(t * 1.1) * 0.04, 1
	end,
	wobble = function(t: number)
		return 0, math.sin(t * 2.6) * 0.08, 0, 1 + math.sin(t * 5.2) * 0.03
	end,
	waddle = function(t: number)
		return math.abs(math.sin(t * 3.4)) * 0.035, math.sin(t * 3.4) * 0.1, 0, 1
	end,
	hover = function(t: number)
		return 0.28 + math.sin(t * 2.4) * 0.05, math.sin(t * 1.2) * 0.04, 0.05, 1
	end,
}

-- Client only. Moves the model around `animation.base` (set it to move the alien; the pivot of the model stays put); it stops by itself when the model is destroyed.
function AlienBuilder.animate(model: Model, motion: Types.MotionId): Animation
	assert(RunService:IsClient(), "AlienBuilder.animate runs on the client")
	local pose = motions[motion]
	assert(pose, `AlienBuilder: unknown motion '{motion}'`)
	local pivot = model:GetPivot()
	local height = (model:GetAttribute("Height") :: number?) or 2
	local moving: { Moving } = {}
	for _, child in model:GetDescendants() do
		if child:IsA("BasePart") then
			local offset = pivot:ToObjectSpace(child.CFrame)
			local hinge = (child:GetAttribute("Hinge") :: Vector3?) or offset.Position
			table.insert(moving, {
				part = child,
				offset = offset,
				role = child:GetAttribute("Role") :: string?,
				hinge = hinge,
				side = if hinge.X < 0 then -1 else 1,
				size = child.Size,
			})
		end
	end

	local parts = table.create(#moving) :: { BasePart }
	for index, item in moving do
		parts[index] = item.part
	end
	local frames = table.create(#moving, CFrame.identity) :: { CFrame }
	local shift = math.random() * 10 -- neighbours do not move in step
	local nextBlink = os.clock() + 1 + math.random() * 3
	local blinking = false
	local player: Player

	local animation: Animation = {
		base = pivot,
		stop = function(_self: Animation)
			playing[player] = nil
		end,
	}

	local function setBlink(closed: boolean)
		blinking = closed
		for _, item in moving do
			if item.role == "eye" then
				item.part.Size = if closed then item.size * V(1, 0.12, 1) else item.size
			end
		end
	end

	local function update(now: number)
		if not model.Parent then
			playing[player] = nil
			return
		end
		local t = now + shift
		if now >= nextBlink then
			setBlink(not blinking)
			nextBlink = now + (if blinking then 0.12 else 2 + math.random() * 3.5)
		end
		local lift, roll, pitch, squash = pose(t)
		local root = animation.base * CFrame.new(0, lift * height, 0) * CFrame.Angles(pitch, 0, roll)
		local stretch = V(2 - squash, squash, 2 - squash)
		for index, item in moving do
			local offset = item.offset
			local role = item.role
			local turn: CFrame? = nil
			if role == "flap" then
				turn = CFrame.Angles(0, item.side * math.sin(t * 9) * 0.45, 0)
			elseif role == "wag" then
				turn = CFrame.Angles(0, 0, math.sin(t * 5) * 0.22)
			elseif role == "sway" then
				turn = CFrame.Angles(math.sin(t * 2.3) * 0.07, 0, math.sin(t * 2.9 + item.side) * 0.08)
			elseif role == "eye" and blinking then
				offset = offset.Rotation + V(offset.X, item.hinge.Y + (offset.Y - item.hinge.Y) * 0.12, offset.Z)
			end
			if turn then
				offset = CFrame.new(item.hinge) * turn * CFrame.new(-item.hinge) * offset
			end
			frames[index] = root * (offset.Rotation + offset.Position * stretch)
		end
		Workspace:BulkMoveTo(parts :: { any }, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end

	player = { update = update }
	playing[player] = true
	startLoop()
	return animation
end

return AlienBuilder
