--!strict
-- Builds Workspace.Dev.Gallery: 12 aliens for judging AlienBuilder. Run in Edit: python tools/sync.py --run tools/gallery.luau
-- Replaces only the previous gallery. Works on a clone of Shared, so the newest sources are used.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local shared = (ReplicatedStorage :: any).StarPals.Shared:Clone()
local AlienBuilder = require(shared.AlienBuilder) :: any
local Aliens = require(shared.Config.Aliens) :: any

local ORIGIN = CFrame.new(-2000, 0, 0)
local FRONT = {
	{ "tuftle" },
	{ "sandoo" },
	{ "mittsy" },
	{ "chimbo" },
	{ "opalou" },
	{ "kitelo" },
}
local BACK = {
	{ "glubbin", { shiny = true }, "Shiny " },
	{ "lunafin" },
	{ "solmellow" },
	{ "polaroo", { size = "giant" }, "Giant " },
	{ "razkorn" },
	{ "glaskrag" },
}
-- Hovering and floating aliens are shown at the height they have in the game.
local LIFT: { [string]: number } = { float = 0.15, hover = 0.25 }

local dev = Workspace:FindFirstChild("Dev")
assert(dev, "Workspace.Dev is missing")
local old = dev:FindFirstChild("Gallery")
if old then
	old:Destroy()
end
local gallery = Instance.new("Folder")
gallery.Name = "Gallery"

local function block(name: string, size: Vector3, cf: CFrame, color: Color3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Size = size
	part.CFrame = ORIGIN * cf
	part.Color = color
	part.Material = Enum.Material.SmoothPlastic
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = gallery
	return part
end

block("Floor", Vector3.new(90, 1, 70), CFrame.new(0, -0.5, 0), Color3.fromRGB(206, 210, 216))
block("Wall", Vector3.new(90, 34, 1), CFrame.new(0, 17, 26), Color3.fromRGB(178, 190, 206))

local report = {}
local function show(entry: { any }, x: number, z: number, step: number)
	local def = Aliens.byId[entry[1]]
	local model = AlienBuilder.build(def.look, entry[2] or {})
	model.Name = def.id
	local height = model:GetAttribute("Height")
	local radius = math.max(3, height * 0.75)
	local podium = block("Podium", Vector3.new(step, radius * 2, radius * 2), CFrame.new(x, step / 2, z) * CFrame.Angles(0, 0, math.pi / 2), Color3.fromRGB(236, 238, 242))
	podium.Shape = Enum.PartType.Cylinder
	local plate = block("Label", Vector3.new(5, 1, 0.3), CFrame.new(x, 0.5, z - math.max(3, radius) - 0.6), Color3.fromRGB(60, 62, 84))
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 60
	gui.Parent = plate
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextScaled = true
	label.FontFace = Font.fromEnum(Enum.Font.FredokaOne)
	label.Text = (entry[3] or "") .. def.name
	label.Parent = gui
	model:PivotTo(ORIGIN * CFrame.new(x, step + (LIFT[def.look.motion] or 0) * height, z))
	model.Parent = gallery
	local parts = 0
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			parts += 1
		end
	end
	table.insert(report, `{def.id}={parts}`)
end

for index, entry in FRONT do
	show(entry, 15 - (index - 1) * 6, -20, 0.6)
end
for index, entry in BACK do
	show(entry, 26 - (index - 1) * 10.4, 6, 4)
end
gallery.Parent = dev
shared:Destroy()
return "gallery parts per alien: " .. table.concat(report, " ")
