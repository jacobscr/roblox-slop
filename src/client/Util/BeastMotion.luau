--!strict
-- Moves the bones of the animals made in Blender (Config/Beasts). Whoever owns the model only moves the whole model;
-- walking, breathing, blinking and the mood come from here. AlienModels.build hands every new animal over.
--
-- All poses are degrees per bone. They are blended as numbers, which is good enough below 90 degrees and very cheap.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Beasts = require(ReplicatedStorage.StarPals.Shared.Config.Beasts)
local Cost = require(script.Parent.Cost)
local Motion = require(script.Parent.Motion)

local NEAR, FAR = 45, 130 -- studs: every frame, every third frame, not at all
local ZERO = Vector3.zero
-- How a species gets along. `stride` = body heights per full cycle of the legs.
type Gait = { kind: "walk" | "hop" | "fly" | "float", stride: number }
local WALK: Gait = { kind = "walk", stride = 1.5 }
local GAITS: { [string]: Gait } = {
	blibbo = { kind = "hop", stride = 2.6 },
	lillop = { kind = "walk", stride = 1.9 },
	glubbin = { kind = "walk", stride = 1.3 },
	pearlo = { kind = "walk", stride = 0.8 },
	hummbo = { kind = "fly", stride = 1 },
	solmellow = { kind = "float", stride = 2 },
	razkorn = { kind = "walk", stride = 2.4 },
}
-- Soft parts swing a little all the time: degrees and speed.
local SOFT: { { any } } = {
	{ "^tail", 5, 1.3 }, { "^gill", 7, 1.7 }, { "^fan", 4, 1.1 }, { "^ray", 4, 0.9 }, { "^lobe", 5, 0.8 }, { "^feeler", 9, 2.1 }, { "^trunk", 6, 1.2 },
	{ "^mat", 2, 1.5 }, { "^mane", 2, 1.5 }, { "^fringe", 3, 1.6 }, { "^neck", 2.5, 0.8 }, { "^stalk", 7, 1.1 }, { "^arm", 2, 0.8 }, { "^shell", 3, 0.7 },
	{ "^flap", 3, 1.4 }, { "^tube", 5, 1 }, { "^belly", 2, 1.6 }, { "^brush", 8, 1.9 }, { "^sac", 0, 0 }, { "^head", 3, 0.7 }, { "^chest", 1, 1.6 }, { "^body", 0.8, 1.6 },
}

local BLACK = Color3.new(0, 0, 0)

type Joint = {
	bones: { Bone }, -- the same bone in the skin and in the glowing part
	root: boolean,
	rest: Vector3, curious: Vector3, shy: Vector3, step: Vector3, back: Vector3, blink: Vector3,
	restMove: Vector3, curiousMove: Vector3, shyMove: Vector3, stepMove: Vector3,
	swing: number, pace: number, shift: number, wing: number,
}
type Animal = {
	model: Model, skin: BasePart, joints: { Joint }, gait: Gait, full: number, -- height it was modelled with
	lifts: { rest: Vector3, curious: Vector3, shy: Vector3, step: Vector3 },
	glows: { { part: BasePart, color: Color3 } }, dim: number, -- share of the glow that is left when it is shy
	last: Vector3, seen: number, phase: number, speed: number, moving: number, curious: number, shy: number, blinkAt: number, shift: number,
}

local BeastMotion = {}

local animals: { [Model]: Animal } = {}
local turn = 0
local started = false

local function mirrored(name: string): string
	if string.find(name, "_l$") or string.find(name, "_l_") then
		return (string.gsub(string.gsub(name, "_l$", "_r"), "_l_", "_r_"))
	elseif string.find(name, "_r$") or string.find(name, "_r_") then
		return (string.gsub(string.gsub(name, "_r$", "_l"), "_r_", "_l_"))
	end
	return name
end

local function pose(animal: Animal, now: number, stepTime: number)
	local calm = Motion.isReduced()
	local model = animal.model
	local at = model:GetPivot().Position
	local moved = (at - animal.last) * Vector3.new(1, 0, 1)
	animal.last = at
	local height = animal.skin.Size.Y
	local scale = height / animal.full
	local gait = animal.gait
	local speed = if stepTime > 0 and moved.Magnitude < 8 then moved.Magnitude / stepTime else 0
	animal.speed += (speed - animal.speed) * math.min(1, stepTime * 9)
	local ease = math.min(1, stepTime * 6)
	local mood = model:GetAttribute("Mood")
	animal.moving += ((if animal.speed > 0.4 then 1 else 0) - animal.moving) * ease
	animal.curious += ((if mood == "curious" then 1 else 0) - animal.curious) * ease
	animal.shy += ((if mood == "shy" then 1 elseif mood == "warning" then 0.25 else 0) - animal.shy) * ease
	animal.phase += stepTime * math.min(animal.speed / math.max(0.5, gait.stride * height), 2.6) * 2 * math.pi

	local wave = math.sin(animal.phase)
	local ahead, behind = math.max(wave, 0) * animal.moving, math.max(-wave, 0) * animal.moving
	if gait.kind == "hop" then
		behind = 0
	elseif gait.kind == "fly" or gait.kind == "float" then
		ahead, behind = animal.moving * 0.8, 0
	end
	local curious, shy = animal.curious * (1 - animal.moving * 0.5), animal.shy
	if animal.dim < 1 then
		for _, one in animal.glows do
			one.part.Color = one.color:Lerp(BLACK, shy * (1 - animal.dim))
		end
	end
	local still = if calm then 0.3 elseif mood == "warning" then 0 else 1
	local closed = 0
	if now >= animal.blinkAt then
		closed = 1
		if now >= animal.blinkAt + 0.14 then
			animal.blinkAt = now + 2 + math.random() * 4
		end
	end
	local t = now + animal.shift
	local lifts = animal.lifts
	local lift = lifts.rest + (lifts.curious - lifts.rest) * curious + (lifts.shy - lifts.rest) * shy + (lifts.step - lifts.rest) * (ahead + behind) * 0.4

	for _, joint in animal.joints do
		local rest = joint.rest
		local angles = rest + (joint.curious - rest) * curious + (joint.shy - rest) * shy
		if ahead > 0 then
			angles += (joint.step - rest) * ahead
		elseif behind > 0 then
			angles += (joint.back - rest) * behind
		end
		if closed > 0 then
			angles += joint.blink * closed
		end
		if joint.swing > 0 and still > 0 then
			local way = math.sin(t * joint.pace + joint.shift)
			angles += Vector3.new(way, math.sin(t * joint.pace * 0.63 + joint.shift * 2) * 0.7, way * 0.4) * (joint.swing * still)
		end
		if joint.wing ~= 0 then
			angles += Vector3.new(0, 0, math.sin(t * (if calm then 12 else 38)) * 26 * joint.wing)
		end
		local move = joint.restMove + (joint.curiousMove - joint.restMove) * curious + (joint.shyMove - joint.restMove) * shy + (joint.stepMove - joint.restMove) * ahead
		if joint.root then
			move += lift
		end
		local transform = CFrame.Angles(math.rad(angles.X), math.rad(angles.Y), math.rad(angles.Z)) + move * scale
		for _, bone in joint.bones do
			bone.Transform = transform
		end
	end
end

local function update(_deltaTime: number)
	local camera = workspace.CurrentCamera
	if camera == nil then
		return
	end
	turn += 1
	local now, eye = os.clock(), camera.CFrame.Position
	local number = 0
	for model, animal in animals do
		number += 1
		if not model:IsDescendantOf(workspace) then
			animal.seen = 0
			continue
		end
		local away = (model:GetPivot().Position - eye).Magnitude
		if away > FAR or (away > NEAR and (turn + number) % 3 ~= 0) then
			continue
		end
		if animal.seen == 0 or now - animal.seen > 0.5 then -- was away: do not take the jump for a step
			animal.last = model:GetPivot().Position
			animal.seen = now
		end
		pose(animal, now, now - animal.seen)
		animal.seen = now
	end
end

-- Takes over the bones of a model made by AlienBuilder. Everything else is left alone.
function BeastMotion.adopt(model: Model)
	local id = model:GetAttribute("Beast")
	local beast = if type(id) == "string" then Beasts[id] else nil
	local skin = model:FindFirstChild("Body")
	if beast == nil or skin == nil or not skin:IsA("BasePart") then
		return
	end
	local joints: { [string]: Joint } = {}
	local list: { Joint } = {}
	for _, bone in model:GetDescendants() do
		if not bone:IsA("Bone") then
			continue
		end
		local name = bone.Name
		local known = joints[name]
		if known then
			table.insert(known.bones, bone)
			continue
		end
		local other = mirrored(name)
		local back = beast.step.turns[other] or ZERO
		local swing, pace = 0, 0
		for _, soft in SOFT do
			if string.find(name, soft[1]) then
				swing, pace = soft[2], soft[3]
				break
			end
		end
		local rest = beast.rest
		local joint: Joint = {
			bones = { bone },
			root = not (bone.Parent :: Instance):IsA("Bone"),
			rest = rest.turns[name] or ZERO,
			curious = beast.curious.turns[name] or ZERO,
			shy = beast.shy.turns[name] or ZERO,
			step = beast.step.turns[name] or ZERO,
			back = Vector3.new(back.X, -back.Y, -back.Z),
			blink = beast.blink[name] or ZERO,
			restMove = rest.moves[name] or ZERO,
			curiousMove = beast.curious.moves[name] or ZERO,
			shyMove = beast.shy.moves[name] or ZERO,
			stepMove = beast.step.moves[name] or ZERO,
			swing = swing,
			pace = pace,
			shift = #list * 0.9,
			wing = if string.find(name, "^wing") then (if string.find(name, "_l") then -1 else 1) else 0,
		}
		joints[name] = joint
		table.insert(list, joint)
	end
	local glows = {}
	for _, part in model:GetChildren() do
		if beast.dim and part:IsA("BasePart") and part.Name == "Glow" then
			table.insert(glows, { part = part, color = part.Color })
		end
	end
	local animal: Animal = {
		glows = glows, dim = beast.dim or 1,
		model = model, skin = skin, joints = list, gait = GAITS[id :: string] or WALK, full = skin.Size.Y / math.max(0.01, model:GetScale()),
		lifts = { rest = beast.rest.lift, curious = beast.curious.lift, shy = beast.shy.lift, step = beast.step.lift },
		last = model:GetPivot().Position, seen = 0, phase = math.random() * 6, speed = 0, moving = 0, curious = 0, shy = 0,
		blinkAt = os.clock() + math.random() * 4, shift = math.random() * 20,
	}
	animals[model] = animal
	model.Destroying:Once(function()
		animals[model] = nil
	end)
	pose(animal, os.clock(), 0) -- portraits keep this one
	if not started then
		started = true
		RunService.PreRender:Connect(Cost.wrap("Beasts", update))
	end
end

-- "curious", "shy", "warning" or nil.
function BeastMotion.mood(model: Model, mood: string?)
	model:SetAttribute("Mood", mood)
end

return table.freeze(BeastMotion)
