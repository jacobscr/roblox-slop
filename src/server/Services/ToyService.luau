--!strict
-- Movement toys (bounce pads, bubble lifts, slides, speed paths, launch flowers) run on the client that owns
-- the character; nothing here pays anything, so there is nothing to validate per jump.
-- This service checks once that the world builder's parts make sense and prepares them.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

local ToyService = {}

type Rule = { attribute: string, min: number, max: number, default: number }

-- The client clamps to the same limits, see ToyController.
local RULES: { [string]: { Rule } } = {
	BouncePad = { { attribute = "Power", min = 40, max = 130, default = 80 } },
	BubbleLift = {
		{ attribute = "Height", min = 6, max = 120, default = 24 },
		{ attribute = "Speed", min = 6, max = 24, default = 12 },
	},
	Slide = { { attribute = "MaxSpeed", min = 20, max = 60, default = 42 } },
	SpeedPath = { { attribute = "Boost", min = 1.1, max = 2, default = 1.6 } },
	ZipLine = { { attribute = "MaxSpeed", min = 12, max = 60, default = 34 } },
	Glider = { { attribute = "Seconds", min = 3, max = 15, default = 10 } },
	LaunchFlower = { { attribute = "Arc", min = 4, max = 40, default = 10 } },
}
local MAX_LAUNCH = 220 -- studs

-- The part whose top the player stands on: the instance itself or the PrimaryPart of a model.
local function surfaceOf(instance: Instance): BasePart?
	if instance:IsA("BasePart") then
		return instance
	elseif instance:IsA("Model") then
		return instance.PrimaryPart
	end
	return nil
end

local function prepare(tag: string, instance: Instance)
	if not instance:IsDescendantOf(Workspace) then
		return -- a template
	end
	local surface = surfaceOf(instance)
	if surface == nil then
		warn(`[StarPals] {tag} {instance:GetFullName()} needs to be a part or a model with a PrimaryPart`)
		return
	end
	if not surface.Anchored then
		warn(`[StarPals] {tag} {instance:GetFullName()} was not anchored`)
		surface.Anchored = true
	end
	for _, rule in RULES[tag] do
		local value = instance:GetAttribute(rule.attribute)
		if type(value) ~= "number" or value ~= value then
			instance:SetAttribute(rule.attribute, rule.default)
		elseif value < rule.min or value > rule.max then
			warn(`[StarPals] {tag} {instance:GetFullName()}: {rule.attribute} = {value} is outside {rule.min}..{rule.max}`)
			instance:SetAttribute(rule.attribute, math.clamp(value, rule.min, rule.max))
		end
	end
	if tag == "LaunchFlower" then
		local target = instance:FindFirstChild("LaunchTarget", true)
		if target == nil or not target:IsA("Attachment") then
			warn(`[StarPals] LaunchFlower {instance:GetFullName()} has no Attachment "LaunchTarget"`)
		elseif (target.WorldPosition - surface.Position).Magnitude > MAX_LAUNCH then
			warn(`[StarPals] LaunchFlower {instance:GetFullName()} aims farther than {MAX_LAUNCH} studs`)
		end
	end
end

function ToyService.start()
	for tag in RULES do
		CollectionService:GetInstanceAddedSignal(tag):Connect(function(instance: Instance)
			prepare(tag, instance)
		end)
		for _, instance in CollectionService:GetTagged(tag) do
			prepare(tag, instance)
		end
	end
end

return table.freeze(ToyService)
