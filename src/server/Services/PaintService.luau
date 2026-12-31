--!strict
-- Paints the skies and ground textures once per server and hands them to the clients.
-- In a published game this needs "Allow Mesh / Image APIs" (Experience Settings > Security). Without it, or if
-- the storage budget is spent, everything keeps the look of the plain materials and the default sky.

local MaterialService = game:GetService("MaterialService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Paints = require(Shared.Config.Paints)
local SkyPainter = require(Shared.SkyPainter)
local TexturePainter = require(Shared.TexturePainter)

local FOLDER = "StarPalsSkies"

local PaintService = {}

local function paintAll(folder: Folder)
	for name, texture in Paints.textures do
		local variant = MaterialService:FindFirstChild(name)
		if variant and variant:IsA("MaterialVariant") then
			local content = SkyPainter.toContent(TexturePainter.paint(texture, Paints.textureSize), Paints.textureSize)
			if content then
				(variant :: any).ColorMapContent = content
			end
		end
	end
	for lighting, moods in Paints.skies do
		for mood, recipe in moods do
			local sky = SkyPainter.paint(recipe, Paints.skySize)
			if sky then
				sky.Name = `{lighting}_{mood}`
				sky.Parent = folder
			end
		end
	end
end

function PaintService.start()
	local old = ReplicatedStorage:FindFirstChild(FOLDER)
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = FOLDER
	folder.Parent = ReplicatedStorage
	task.spawn(function()
		local good, problem = pcall(paintAll, folder)
		if not good then
			warn(`[StarPals] painting stopped: {tostring(problem)}`)
		end
	end)
end

return PaintService
