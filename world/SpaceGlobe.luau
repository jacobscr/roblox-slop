--!strict
-- Pompom seen from space: a smooth ball in eight pieces with painted ground, a shell of clouds in two halves and a ring in four
-- quarters (tools/model/planet_paint.py, pictures: tools/planet.py). Light, shadows of the clouds and of the ring are painted for
-- this turn of the planet and the fixed star, so nothing in here may turn by itself. The bright rim is made by the client
-- (SpaceSceneController), because it always faces the camera. The same script hides clouds and ring until their pictures are there.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Kit = require(script.Parent.Kit)
local Models = require(script.Parent.Models)
-- A copy, because Studio remembers a module it has loaded once: after an upload the old list without ids would come back.
local PaintIds = (require :: any)(ReplicatedStorage.StarPals.Shared.Config.PaintIds:Clone())

local SpaceGlobe = {}

SpaceGlobe.MESHES = { "space_planet_eighth", "space_planet_half", "space_planet_arc" }
local CLOUDS = 1.01 -- height of the clouds, as painted
local SOUTH = Vector3.new(0.90631, 0, 0.42262) -- a northern piece turned around this lies in the south
local GROUND = Color3.fromRGB(85, 108, 104) -- mean colour of the painted ground, seen until its picture is there
local RING = Vector3.new(0.29715, 0.87397, 0.38455) -- axis of the ring

function SpaceGlobe.ready(): boolean
	for _, name in SpaceGlobe.MESHES do
		if not Models.has(name) then
			return false
		end
	end
	return true
end

-- `frame`: middle and turn of the planet.
function SpaceGlobe.build(parent: Instance, name: string, frame: CFrame): Model
	local model = Kit.model(parent, name)
	local pictures = PaintIds.planet or {}
	local function piece(mesh: string, picture: string, at: CFrame, scale: number, glass: boolean, double: boolean)
		local part = Models.put(model, mesh, at, scale, { color = if glass then Color3.new(1, 1, 1) else GROUND, material = Enum.Material.Fabric, shadow = false })
		part.Name = picture
		part.DoubleSided = double
		part:SetAttribute("Paint", picture) -- tools/planet.py puts its preview on it
		local id = pictures[picture]
		if not id then
			warn("[world] no picture " .. picture .. ", the planet stays plain (tools/planet.py, then tools/sync.py)")
		end
		if glass then
			part.Transparency = 0.02 -- below this soft edges are cut hard
			part.Material = Enum.Material.SmoothPlastic
			local skin = Instance.new("SurfaceAppearance")
			skin.AlphaMode = Enum.AlphaMode.Transparency
			if string.find(picture, "ring") then
				skin.Color = Color3.fromRGB(214, 200, 180) -- dust and ice, not white paint
			end
			if id then
				(skin :: any).ColorMapContent = Content.fromUri(id)
			end
			skin.Parent = part
		elseif id then
			part.TextureID = id
		end
	end
	for k = 0, 3 do
		local turn = frame * CFrame.Angles(0, math.rad(90 * k), 0)
		piece("space_planet_eighth", "planet_land_" .. k, turn, 1, false, false)
		piece("space_planet_eighth", "planet_land_" .. k + 4, turn * CFrame.fromAxisAngle(SOUTH, math.pi), 1, false, false)
		piece("space_planet_arc", if k == 0 then "planet_ring_shadow" else "planet_ring", frame * CFrame.fromAxisAngle(RING, math.rad(-90 * k)), 1, true, true)
	end
	piece("space_planet_half", "planet_cloud_a", frame, CLOUDS, true, false)
	piece("space_planet_half", "planet_cloud_b", frame * CFrame.Angles(0, math.pi, 0), CLOUDS, true, false)
	return model
end

return SpaceGlobe
