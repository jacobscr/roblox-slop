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
    "eye1": ([-2, 13, 96], [6, 20, -40]),
    "eye2": ([-46, 17, 62], [40, 14, -10]),
    "fall": ([-22, 9, 8], [8, 20, -44]),
    "camp": ([22, 20, 78], [64, 17, 26]),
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
	L.ClockTime = 18.35 L.Brightness = 1.1 L.ExposureCompensation = 0.25 L.Ambient = rgb(26, 34, 52) L.OutdoorAmbient = rgb(62, 78, 112)
	L.ColorShift_Top = rgb(40, 16, 0)
	add("Atmosphere", { Density = 0.36, Offset = 0.1, Color = rgb(120, 140, 168), Decay = rgb(196, 120, 82), Glare = 0.4, Haze = 1.6 })
	add("BloomEffect", { Intensity = 0.45, Size = 22, Threshold = 1.3 })
	add("ColorCorrectionEffect", { Contrast = 0.08, Saturation = 0.05 })
	T.WaterColor = rgb(24, 66, 78)
else
	local strong = mood == "B"
	L.ClockTime = 16.35 L.Brightness = 3.1 L.ExposureCompensation = 0 L.Ambient = rgb(52, 56, 62) L.OutdoorAmbient = rgb(100, 106, 112)
	L.ColorShift_Top = rgb(56, 30, 0)
	add("Atmosphere", { Density = 0.36, Offset = 0, Color = rgb(222, 214, 198), Decay = rgb(168, 160, 150), Glare = 0.3, Haze = 1.9 })
	add("BloomEffect", { Intensity = 0.25, Size = 18, Threshold = 1.8 })
	add("ColorCorrectionEffect", { Contrast = 0.08, Saturation = if strong then 0.22 else 0.02 })
	add("SunRaysEffect", { Intensity = 0.05, Spread = 0.6 })
	T.WaterColor = if strong then rgb(28, 116, 122) else rgb(38, 66, 60)
end
pcall(function() L:FindFirstChildOfClass("Atmosphere").StartDistance = 70 end)
add("Sky", { SunAngularSize = 14, MoonAngularSize = 9, StarCount = 4000 })
T.WaterReflectance = 0.8 T.WaterTransparency = 0.6 T.WaterWaveSize = 0.12 T.WaterWaveSpeed = 14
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
                eye, to = SHOTS[name]
                (folder / f"{name}.jpg").write_bytes(capture(studio, name, [a + b for a, b in zip(AT, eye)], [a + b for a, b in zip(AT, to)]))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
