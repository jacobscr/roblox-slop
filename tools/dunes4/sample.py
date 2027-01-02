"""Pink Dunes in Edit: the light of the place and fixed cameras (the light of the game itself: Config/Sites.lighting).

  python tools/dunes4/sample.py light day|gold|night   light in Edit; the old values are kept
  python tools/dunes4/sample.py shots OUT_DIR [names]  fixed cameras, or x,y,z,x,y,z
  python tools/dunes4/sample.py clear                  old light back. Always before save_place
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from layout import AT, ground  # noqa: E402
from edit_shots import capture  # noqa: E402
from sync import Studio  # noqa: E402

LIGHT = """
local mood, L, T = "%s", game.Lighting, workspace.Terrain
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
L.GeographicLatitude = 30 L.ShadowSoftness = 0.25 L.EnvironmentDiffuseScale = 0.55 L.EnvironmentSpecularScale = 0.35 L.ExposureCompensation = 0
local one = ({
	day = { 15.1, 3.1, rgb(92, 84, 84), rgb(150, 140, 138), rgb(50, 26, 6), 0.27, 0.1, rgb(226, 206, 190), rgb(170, 150, 142), 170, rgb(255, 250, 244) },
	gold = { 16.9, 3.1, rgb(104, 78, 76), rgb(158, 120, 116), rgb(110, 44, 0), 0.36, 0.5, rgb(255, 190, 132), rgb(232, 128, 92), 60, rgb(255, 230, 200) },
	night = { 21.7, 5.2, rgb(46, 50, 88), rgb(70, 76, 124), rgb(10, 34, 84), 0.3, 0.35, rgb(58, 68, 120), rgb(40, 44, 92), 120, rgb(226, 234, 255) },
})[mood]
L.ExposureCompensation = if mood == "night" then 0.75 else 0
L.ClockTime, L.Brightness, L.Ambient, L.OutdoorAmbient, L.ColorShift_Top = one[1], one[2], one[3], one[4], one[5]
local air = add("Atmosphere", { Density = one[6], Offset = one[7], Color = one[8], Decay = one[9], Haze = 0, Glare = 0 })
pcall(function() air.StartDistance = one[10] end)
air.Haze = if mood == "gold" then 1.6 else 0
air.Glare = if mood == "gold" then 0.3 else 0
add("ColorCorrectionEffect", { Contrast = if mood == "night" then 0.16 else 0.08, Saturation = 0.06, TintColor = one[11] })
add("BloomEffect", { Intensity = 0.25, Size = 18, Threshold = 1.8 })
add("Sky", { SunAngularSize = 14, MoonAngularSize = 9, StarCount = 4000 })
T.WaterColor = rgb(30, 78, 80) T.WaterReflectance = 0.55 T.WaterTransparency = 0.92 T.WaterWaveSize = 0.16 T.WaterWaveSpeed = 9
for _, d in workspace.World.pompom_dunes:GetDescendants() do
	if d:IsA("PointLight") then d.Brightness = ({ day = 0, gold = 0.25, night = 1.1 })[mood] end
end
return "light " .. mood
"""
CLEAR = """
local keep, L, T = game.ServerStorage:FindFirstChild("StilKeep"), game.Lighting, workspace.Terrain
if keep then
	for _, c in L:GetChildren() do c:Destroy() end
	for name, value in keep:GetAttributes() do
		if name == "Style" then L.LightingStyle = Enum.LightingStyle[value] elseif string.find(name, "^Water") then T[name] = value else L[name] = value end
	end
	for _, c in keep:GetChildren() do c.Parent = L end
	keep:Destroy()
end
return "light restored"
"""
CAMERAS = {  # eye: x, z, studs over the ground; look at: x, y, z
    "1_arrival": ((-2, 68, 6), (26, 22, -40)),
    "2_oasis": ((14, 38, 5), (22, 5, 4)),
    "3_wind_rocks": ((70, 50, 5), (92, 24, 50)),
    "4_soft_sand": ((-24, 60, 6), (-58, 1, 30)),
    "5_back_to_ring": ((47, 60, None), (28, 30, -50)),
    "over": ((45, 130, 90), (35, 0, -10)),
    "6_canyon": ((126, -6, 7), (122, 8, -62)),
    "7_bridge": ((84, -70, 7), (140, 24, -60)),
    "8_ember": ((180, -50, 7), (182, 20, 10)),
    "9_bowl": ((2, -70, 7), (-60, 45, -140)),
    "10_crest": ((-112, -118, 8), (40, 0, 20)),
    "11_grove": ((-118, 88, 7), (-165, 25, 50)),
    "12_flats": ((12, 128, 12), (140, 8, 160)),
    "13_mouth": ((84, 132, 6), (126, 10, 96)),
    "14_spires": ((84, -130, 7), (124, 70, -188)),
    "15_geode": ((116, -103, None), (96, 4, -106)),
    "16_pad": ((-20, 54, 8), (-10, 4, 96)),
    "17_hull": ((92, 138, 12), (146, 8, 160)),
    "18_dig": ((140, 116, 8), (140, -18, 98)),
    "19_rock_house": ((94, -138, 7), (97, 40, -170)),
    "20_shack": ((-140, -92, 7), (-156, 55, -78)),
    "21_kite_high": ((-122, -136, 7), (-108, 92, -108)),
    "22_kite_low": ((-36, 34, 7), (-62, 12, 44)),
    "23_pans": ((18, 146, 8), (12, -24, 168)),
    "24_hangs": ((104, -62, 8), (150, 26, -62)),
    "25_grinder": ((128, 42, 6), (142, -18, 58)),
    "26_longneck": ((84, 92, 8), (122, 2, 102)),
    "27_dune_foot": ((-26, -44, 5), (-66, 16, -66)),
    "28_hoodoo": ((78, 40, 5), (98, 18, 60)),
    "29_fog": ((-154, 104, 6), (-190, 12, 138)),
    "30_soft": ((-88, 4, 7), (-130, 14, 2)),
    "31_pans_night": ((-20, 140, 14), (70, -28, 170)),
    "32_bowl_rim": ((20, -64, 5), (50, 10, -90)),
    "high": ((-30, 205, 190), (20, 0, 0)),
}


def spot_of(name: str) -> tuple:
    """Eye and target in the world, of a named camera or of x,y,z,x,y,z."""
    if name in CAMERAS:
        (x, z, over), look = CAMERAS[name]
        eye = (x, {"5_back_to_ring": 8, "15_geode": 3}[name] if over is None else ground(x, z) + over, z)  # None: on a bridge or in a cave
    else:
        numbers = [float(v) for v in name.split(",")]
        eye, look = numbers[:3], numbers[3:]
    return [a + b for a, b in zip(AT, eye)], [a + b for a, b in zip(AT, look)]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    studio, what = Studio(), sys.argv[1]
    try:
        if what == "light":
            print(studio.run(LIGHT % sys.argv[2]))
        elif what == "clear":
            print(studio.run(CLEAR))
        else:
            folder = Path(sys.argv[2]); folder.mkdir(parents=True, exist_ok=True)
            for name in sys.argv[3:] or CAMERAS:
                spot = spot_of(name)
                # Studio builds the near terrain only where its own camera stands: go there first, and stay
                studio.run("local c = workspace.CurrentCamera c.CameraType = Enum.CameraType.Scriptable c.CFrame = CFrame.lookAt(Vector3.new(%f,%f,%f), Vector3.new(%f,%f,%f)) c.Focus = c.CFrame return 1" % (*spot[0], *spot[1]))
                time.sleep(6)
                (folder / f"{name.replace(',', '_')}.jpg").write_bytes(capture(studio, name[:20].replace(",", "_"), *spot))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
