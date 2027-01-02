--!strict
-- Lamps, crystals and caps that shine stronger at night: everything with the tag SP_NightGlow and the attributes Day and Night.
-- Light: brightness. BasePart: colour (neon). SurfaceAppearance: strength of the shining cracks.

local CollectionService = game:GetService("CollectionService")
local TweenService = game:GetService("TweenService")

local LightingController = require(script.Parent.LightingController)

local TAG = "SP_NightGlow"
local BLEND = TweenInfo.new(3, Enum.EasingStyle.Sine)
local NEAR = 260 -- studs; what is farther away changes at once

local NightGlowController = {}

local started = false
local night = false

local function goal(instance: Instance): { [string]: any }?
	local value = instance:GetAttribute(if night then "Night" else "Day")
	if instance:IsA("Light") and type(value) == "number" then
		return { Brightness = value }
	elseif instance:IsA("SurfaceAppearance") and type(value) == "number" then
		return { EmissiveStrength = value }
	elseif instance:IsA("BasePart") and typeof(value) == "Color3" then
		return { Color = value }
	end
	return nil
end

local function set(instance: Instance, blend: boolean)
	local target = goal(instance)
	if target == nil then
		return
	end
	local carrier = instance:FindFirstAncestorWhichIsA("BasePart") or instance
	local camera = workspace.CurrentCamera
	if blend and camera and carrier:IsA("BasePart") and (carrier.Position - camera.CFrame.Position).Magnitude < NEAR then
		TweenService:Create(instance, BLEND, target):Play()
		return
	end
	for name, value in target do
		(instance :: any)[name] = value
	end
end

function NightGlowController.start()
	if started then
		return
	end
	started = true
	night = LightingController.getMood().night
	CollectionService:GetInstanceAddedSignal(TAG):Connect(function(instance)
		set(instance, false)
	end)
	for _, instance in CollectionService:GetTagged(TAG) do
		set(instance, false)
	end
	LightingController.moodChanged:Connect(function(mood)
		if mood.night ~= night then
			night = mood.night
			for _, instance in CollectionService:GetTagged(TAG) do
				set(instance, true)
			end
		end
	end)
end

return NightGlowController
