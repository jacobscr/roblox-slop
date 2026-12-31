"""Style sample at (-3000, 0, -3000), see docs/STIL.md.

  python tools/stil.py build                      terrain, water and everything that is in stock
  python tools/stil.py look A|B|dusk              light and air in Edit (the old values are kept in an attribute)
  python tools/stil.py shots OUT_DIR [names]
  python tools/stil.py clear                      removes all of it and restores the light; always before save_place
"""

import sys
import time
from pathlib import Path

from edit_shots import capture
from sync import Studio

AT = (-3000, 0, -3000)
SHOTS = {
    "wide": ([-6, 34, 150], [4, 22, -40]),
    "hero": ([33, 22, 112], [33, 20, 75]),
    "eye1": ([-4, 14, 106], [7, 19, -40]),
    "eye2": ([-17, 10.5, 60], [30, 15, -20]),
    "fall": ([-6, 8.5, 4], [6, 19, -56]),
    "camp": ([30, 21, 58], [66, 17, 22]),
    "rocket": ([14, 13, 104], [50, 15, 66]),
    "ridge": ([10, 11, 88], [21.5, 9.8, 78]),
    "hoppers": ([24.8, 11.4, 66.5], [31, 10.6, 57.5]),
    "gliders": ([-10, 14, 74], [4, 15.5, 55]),
    "top": ([0, 230, 170], [0, 0, 10]),
}
LOOK = """
local mood = "%s"
local L, T = game.Lighting, workspace.Terrain
local keep = game.ServerStorage:FindFirstChild("StilKeep")
if not keep then
	keep = Instance.new("Folder") keep.Name = "StilKeep"
	for _, p in { "ClockTime", "GeographicLatitude", "Brightness", "Ambient", "OutdoorAmbient", "ColorShift_Top", "ColorShift_Bottom", "ExposureCompensation", "ShadowSoftness", "EnvironmentDiffuseScale", "EnvironmentSpecularScale" } do keep:SetAttribute(p, L[p]) end
	keep:SetAttribute("Style", L.LightingStyle.Name)
	for _, p in { "WaterColor", "WaterReflectance", "WaterTransparency", "WaterWaveSize", "WaterWaveSpeed" } do keep:SetAttribute(p, T[p]) end
	for _, c in L:GetChildren() do c.Parent = keep end
	keep.Parent = game.ServerStorage
end
for _, c in L:GetChildren() do c:Destroy() end
local rgb = Color3.fromRGB
local function add(class, values) local i = Instance.new(class) for k, v in values do i[k] = v end i.Parent = L return i end
L.LightingStyle = Enum.LightingStyle.Realistic
L.GeographicLatitude = 38 L.ShadowSoftness = 0.35 L.EnvironmentDiffuseScale = 1 L.EnvironmentSpecularScale = 0.6
if mood == "dusk" then
	L.ClockTime = 17.93 L.Brightness = 1.4 L.ExposureCompensation = 0.45 L.Ambient = rgb(58, 70, 100) L.OutdoorAmbient = rgb(112, 134, 184)
	L.ColorShift_Top = rgb(40, 16, 0)
	add("Atmosphere", { Density = 0.38, Offset = 0.2, Color = rgb(112, 132, 176), Decay = rgb(214, 128, 84), Glare = 1, Haze = 2.2 })
	add("BloomEffect", { Intensity = 0.45, Size = 22, Threshold = 1.3 })
	add("ColorCorrectionEffect", { Contrast = 0.08, Saturation = 0.05 })
	T.WaterColor = rgb(24, 66, 78)
else
	local strong = mood == "B"
	L.ClockTime = 16.35 L.Brightness = 3.1 L.ExposureCompensation = 0 L.Ambient = rgb(52, 56, 62) L.OutdoorAmbient = rgb(100, 106, 112)
	L.ColorShift_Top = rgb(56, 30, 0)
	add("Atmosphere", { Density = 0.4, Offset = 0.08, Color = rgb(214, 216, 208), Decay = rgb(150, 160, 164), Glare = 0.35, Haze = 2.4 })
	add("BloomEffect", { Intensity = 0.25, Size = 18, Threshold = 1.8 })
	add("ColorCorrectionEffect", { Contrast = 0.08, Saturation = if strong then 0.15 else 0.02 })
	add("SunRaysEffect", { Intensity = 0.05, Spread = 0.6 })
	T.WaterColor = if strong then rgb(34, 66, 62) else rgb(38, 66, 60)
end
pcall(function() L:FindFirstChildOfClass("Atmosphere").StartDistance = 70 end)
add("Sky", { SunAngularSize = 14, MoonAngularSize = 9, StarCount = 4000 })
local clouds = T:FindFirstChildOfClass("Clouds") or Instance.new("Clouds")
clouds.Cover, clouds.Density, clouds.Color, clouds.Parent = if mood == "dusk" then 0.52 else 0.58, 0.55, if mood == "dusk" then rgb(150, 120, 130) else rgb(240, 236, 226), T
T.WaterReflectance = 0.35 T.WaterTransparency = 0.8 T.WaterWaveSize = 0.12 T.WaterWaveSpeed = 14
-- Buds and rims glow by night only.
local probe = workspace.World:FindFirstChild("stilprobe")
for _, p in if probe then probe:GetDescendants() else {} do
	if p:IsA("MeshPart") and (p.Name == "glow_reed_glow" or p.Name == "glow_shelf_glow" or p.Name == "giant_glow" or string.find(p.Name, "^crystal")) then
		if string.find(p.Name, "_rock$") then continue end
		p.Material = if mood == "dusk" then Enum.Material.Neon else Enum.Material.SmoothPlastic
		p.Color = if mood == "dusk" then rgb(140, 255, 236) else rgb(120, 170, 150)
	end
end
T:SetMaterialSlot(43, Enum.Material.Sandstone, "", if mood == "B" then rgb(118, 106, 92) else rgb(150, 118, 84))
T:SetMaterialSlot(44, Enum.Material.Slate, "", if mood == "B" then rgb(82, 74, 68) else rgb(92, 76, 66))
-- Version B: slate rock and fuller leaf colours, the rest stays.
for _, p in if probe then probe:GetDescendants() else {} do
	if p:IsA("MeshPart") and (p.Material == Enum.Material.Sandstone or p.Material == Enum.Material.Slate) and not p.Parent:GetAttribute("Index") then
		p.Material = if mood == "B" then Enum.Material.Slate else Enum.Material.Sandstone
		p.Color = if mood == "B" then rgb(140, 150, 164) else rgb(226, 204, 176)
	elseif p:IsA("MeshPart") and string.find(p.Name, "_leaves$") then
		p.Color = if mood == "B" then rgb(255, 238, 200) else rgb(255, 232, 186)
	end
end
-- Lamps and windows: amber glass by day, light by night.
for _, p in if probe then probe:GetDescendants() else {} do
	if p:IsA("MeshPart") and string.find(p.Name, "_glow$") and p:FindFirstChildOfClass("PointLight") and p.Name ~= "giant_glow" then
		p.Material = if mood == "dusk" then Enum.Material.Neon else Enum.Material.SmoothPlastic
		p.Color = if mood == "dusk" then (if string.find(p.Name, "^shelter") then rgb(214, 168, 142) else rgb(206, 136, 92)) else rgb(226, 186, 150)
		p:FindFirstChildOfClass("PointLight").Enabled = mood == "dusk"
	end
end
return "look " .. mood
"""
CLEAR = """
for _, name in { "stilprobe", "landform_lab" } do local s = workspace.World:FindFirstChild(name) if s then s:Destroy() end end
for _, name in { "StarPalsWorldRun", "StarPalsModels" } do local s = game.ServerStorage:FindFirstChild(name) if s then s:Destroy() end end
for _, v in game:GetService("MaterialService"):GetChildren() do if string.find(v.Name, "^SP_Stil_") then v:Destroy() end end
for y = -48, 240, 96 do
	workspace.Terrain:FillBlock(CFrame.new(-3000, y + 48, -3000), Vector3.new(720, 96, 720), Enum.Material.Air)
	task.wait()
end
local keep, L, T = game.ServerStorage:FindFirstChild("StilKeep"), game.Lighting, workspace.Terrain
if keep then
	for _, c in L:GetChildren() do c:Destroy() end
	for name, value in keep:GetAttributes() do
		if name == "Style" then L.LightingStyle = Enum.LightingStyle[value] elseif string.find(name, "^Water") then T[name] = value else L[name] = value end
	end
	for _, c in keep:GetChildren() do c.Parent = L end
	keep:Destroy()
	local clouds = T:FindFirstChildOfClass("Clouds") if clouds then clouds:Destroy() end
end
return "sample cleared, light restored"
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "build":
        import build_world

        sys.argv = ["build_world.py", "stilprobe", "full"]
        build_world.main()
        return
    studio = Studio()
    try:
        if sys.argv[1] == "clear":
            print(studio.run(CLEAR))
        elif sys.argv[1] == "look":
            print(studio.run(LOOK % sys.argv[2]))
        else:
            folder = Path(sys.argv[2])
            folder.mkdir(parents=True, exist_ok=True)
            studio.run("local c = workspace.CurrentCamera c.CameraType = Enum.CameraType.Scriptable c.CFrame = CFrame.lookAt(Vector3.new(-3000, 40, -2900), Vector3.new(-3000, 20, -3000)) return 1")
            time.sleep(5)
            for name in sys.argv[3:] or SHOTS:
                if "," in name:  # free view: x,y,z,x,y,z
                    numbers = [float(n) for n in name.split(",")]
                    SHOTS[name] = numbers[:3], numbers[3:]
                eye, to = SHOTS[name]
                (folder / f"{name.replace(',', '_')}.jpg").write_bytes(capture(studio, name, [a + b for a, b in zip(AT, eye)], [a + b for a, b in zip(AT, to)]))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
