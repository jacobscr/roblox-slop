--!strict
-- Building blocks that keep a landing site moving. Nothing here has any value; the client does the moving:
--   Lively.move    tag SP_Move, played by client/Controllers/ScenicController
--   Lively.swarm   tag SwarmZone, same controller: butterfly, firefly, bubble, fish, petal, bird
--   Lively.zone    tag WildZone, client/Controllers/WildlifeController
--   Lively.react*  tag React, client/Controllers/ReactiveController

local CollectionService = game:GetService("CollectionService")

local Big = require(script.Parent.Big)
local Kit = require(script.Parent.Kit)

type Context = Kit.Context
local v3 = Vector3.new

local Lively = {}

export type Motion = {
	motion: "spin" | "swing" | "bob" | "flag" | "orbit",
	axis: string?,
	speed: number?, -- degrees per second
	amount: number?, -- degrees or studs
	seconds: number?,
	range: number?,
	center: Vector3?,
}

function Lively.move(instance: Instance, look: Motion)
	instance:SetAttribute("Motion", look.motion)
	instance:SetAttribute("Axis", look.axis)
	instance:SetAttribute("Speed", look.speed)
	instance:SetAttribute("Amount", look.amount)
	instance:SetAttribute("Seconds", look.seconds)
	instance:SetAttribute("Range", look.range)
	instance:SetAttribute("Center", look.center)
	CollectionService:AddTag(instance, "SP_Move")
end

function Lively.marker(parent: Instance, tag: string, name: string, position: Vector3): Part
	local part = Kit.carrier(parent, name, CFrame.new(position))
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	CollectionService:AddTag(part, tag)
	return part
end

function Lively.swarm(parent: Instance, name: string, position: Vector3, kind: string, count: number, radius: number): Part
	local part = Lively.marker(parent, "SwarmZone", name, position)
	part:SetAttribute("Kind", kind)
	part:SetAttribute("Count", count)
	part:SetAttribute("Radius", radius)
	return part
end

-- Pole with two pennants that flutter.
function Lively.flag(parent: Instance, name: string, at: CFrame, height: number, colors: { Color3 }): Model
	local model = Kit.model(parent, name)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	local pole = Kit.part(model, "Pole", "Upright", v3(0.5, height + 1, 0.5), at * CFrame.new(0, height / 2 - 0.5, 0), Kit.CREAM)
	Kit.part(model, "Knob", "Ball", Vector3.one * 1.1, at * CFrame.new(0, height + 0.3, 0), colors[1])
	for index = 1, 2 do
		local size = v3(3.6 - index * 0.7, 1.5, 0.16)
		local hinge = at * CFrame.new(0.2, height + 0.7 - index * 1.7, 0)
		local cloth = Kit.part(model, `Cloth_0{index}`, "Block", size, hinge * CFrame.new(size.X / 2, 0, 0), colors[index % #colors + 1])
		cloth.PivotOffset = CFrame.new(-size.X / 2, 0, 0)
		cloth.CastShadow = false
		Lively.move(cloth, { motion = "flag", amount = 24, seconds = 1.5, range = 130 })
	end
	Kit.setPivot(model, pole, at)
	return model
end

function Lively.pinwheel(parent: Instance, name: string, at: CFrame, wheel: number, height: number, colors: { Color3 }): Model
	local model = Big.pinwheel(parent, name, at, wheel, height, 5, colors, Kit.CREAM)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	return model
end

-- Slow puffs high over the site.
function Lively.skyClouds(context: Context, parent: Instance, list: { { x: number, y: number, z: number, size: number } }, color: Color3)
	local folder = Kit.folder(parent, "SkyClouds")
	for index, item in list do
		local model = Kit.model(folder, string.format("SkyCloud_%02d", index))
		model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		local at = Kit.at(context.origin + v3(item.x, item.y, item.z), index * 67)
		local s = item.size
		local body = Kit.part(model, "Puff_01", "Egg", v3(s, s * 0.45, s * 0.6), at, color)
		Kit.part(model, "Puff_02", "Egg", v3(s * 0.55, s * 0.42, s * 0.5), at * CFrame.new(s * 0.22, s * 0.16, 0), color)
		Kit.part(model, "Puff_03", "Egg", v3(s * 0.45, s * 0.34, s * 0.45), at * CFrame.new(-s * 0.26, s * 0.1, s * 0.05), color)
		for _, part in model:GetChildren() do
			(part :: BasePart).CastShadow = false
		end
		Kit.setPivot(model, body, at)
		Lively.move(model, { motion = "orbit", speed = if index % 2 == 0 then 0.5 else 0.35, center = context.origin, range = 3000 })
	end
end

-- Things that answer ---------------------------------------------------------------------------

local function react(instance: Instance, kind: string)
	CollectionService:RemoveTag(instance, "SP_Sway")
	instance:SetAttribute("Sway", nil)
	instance:SetAttribute("Kind", kind)
	if instance:IsA("Model") then
		instance.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	end
	CollectionService:AddTag(instance, "React")
end

-- `at` stands on the ground, the face looks to -Z.
function Lively.flower(context: Context, parent: Instance, name: string, at: CFrame, scale: number, palette: Kit.Palette)
	local model = Kit.prop(context, parent, "T_LoopFlower", name, at, scale, palette)
	local eyes = at * CFrame.new(0, 2.6 * scale, 0) * CFrame.Angles(math.rad(-35), 0, 0)
	for _, side in { -1, 1 } do
		local eye = eyes * CFrame.new(0.22 * side * scale, 0.36 * scale, -0.06 * scale)
		Kit.part(model, if side < 0 then "EyeRight" else "EyeLeft", "Egg", v3(0.17, 0.12, 0.26) * scale, eye, Kit.INK).CastShadow = false
	end
	react(model, "flower")
end

function Lively.grass(context: Context, parent: Instance, name: string, at: CFrame, scale: number, palette: Kit.Palette)
	react(Kit.prop(context, parent, "T_GrassTuft", name, at, scale, palette), "grass")
end

function Lively.bubble(parent: Instance, name: string, at: Vector3, diameter: number, color: Color3)
	local part = Kit.part(parent, name, "Ball", Vector3.one * diameter, CFrame.new(at), color, { material = Enum.Material.Glass, transparency = 0.45 })
	part.CastShadow = false
	react(part, "bubble")
end

-- A bent stalk with a bell flower on it.
function Lively.bell(parent: Instance, name: string, at: CFrame, note: number, color: Color3, stem: Color3)
	Kit.part(parent, name .. "_Stalk", "Upright", v3(0.6, 6, 0.6), at * CFrame.new(0, 2.6, 0), stem)
	Kit.part(parent, name .. "_Arm", "Side", v3(2.2, 0.6, 0.6), at * CFrame.new(0, 5.5, -0.9) * CFrame.Angles(0, math.rad(90), 0), stem)
	local model = Kit.model(parent, name)
	local hook = at * CFrame.new(0, 5.4, -1.9)
	local cup = Kit.part(model, "Cup", "Egg", v3(2.2, 2.6, 2.2), hook * CFrame.new(0, -1.2, 0), color)
	Kit.part(model, "Rim", "Upright", v3(2.8, 0.5, 2.8), hook * CFrame.new(0, -2.2, 0), Kit.mix(color, Color3.new(1, 1, 1), 0.45))
	Kit.part(model, "Clapper", "Ball", Vector3.one * 0.8, hook * CFrame.new(0, -2.7, 0), Kit.CREAM)
	Kit.setPivot(model, cup, hook)
	model:SetAttribute("Note", note)
	react(model, "bell")
end

function Lively.lantern(context: Context, parent: Instance, name: string, at: CFrame, scale: number, palette: Kit.Palette)
	local model = Kit.prop(context, parent, "T_GlowMushroom", name, at, scale, palette)
	local cap = model:FindFirstChild("Cap")
	assert(cap, "a glow mushroom has a cap")
	cap.Name = "GlowCap"
	react(model, "lantern")
end

return table.freeze(Lively)
