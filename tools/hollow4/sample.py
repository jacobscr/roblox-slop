"""Crystal Hollow in Edit: the light of the place and fixed cameras (the light of the game itself: Config/Sites.lighting).

  python tools/hollow4/sample.py light day|night [SKY]   light in Edit; the old values are kept
  python tools/hollow4/sample.py shots OUT_DIR [names]   fixed cameras, or x,y,z,x,y,z
  python tools/hollow4/sample.py clear                   old light back. Always before save_place
"""

import importlib.util
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]
import land  # noqa: E402
from edit_shots import capture  # noqa: E402
from sync import Studio  # noqa: E402

AT = (0, 0, 3000)
H = land.build()["h"]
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
L.ShadowSoftness = 0.3 L.EnvironmentDiffuseScale = 0.5 L.EnvironmentSpecularScale = 0.6
local night = mood == "night"
local one = ({ -- clock, latitude, brightness, ambient, outdoor, shift, exposure, density, offset, air, decay, start, contrast, tint
	day = { 15.6, 30, 2.4, rgb(118, 124, 142), rgb(166, 174, 194), rgb(0, 10, 30), 0.25, 0.3, 0.05, rgb(104, 136, 182), rgb(80, 104, 160), 110, 0.08, rgb(236, 242, 255) },
	night = { 14.6, 30, 0.85, rgb(76, 84, 112), rgb(98, 110, 146), rgb(40, 80, 170), 0.05, 0.3, 0.05, rgb(40, 58, 100), rgb(44, 64, 116), 90, 0.1, rgb(224, 234, 255) },
})[mood]
L.ClockTime, L.GeographicLatitude, L.Brightness, L.Ambient, L.OutdoorAmbient, L.ColorShift_Top, L.ExposureCompensation = one[1], one[2], one[3], one[4], one[5], one[6], one[7]
local air = add("Atmosphere", { Density = one[8], Offset = one[9], Color = one[10], Decay = one[11], Haze = 0, Glare = 0 })
pcall(function() air.StartDistance = one[12] end)
add("ColorCorrectionEffect", { Contrast = one[13], Saturation = 0.08, TintColor = one[14] })
add("BloomEffect", { Intensity = if night then 0.5 else 0.3, Size = 24, Threshold = if night then 1.15 else 1.4 })
local sky = add("Sky", { SunAngularSize = 0, MoonAngularSize = 0, StarCount = 0 })
T.WaterColor = rgb(10, 50, 62) T.WaterReflectance = 0.35 T.WaterTransparency = 0.95 T.WaterWaveSize = 0.03 T.WaterWaveSpeed = 5
for _, d in workspace.World.glimmer_hollow:GetDescendants() do
	local lit = d:GetAttribute(if night then "Night" else "Day")
	if lit and d:IsA("Light") then d.Brightness = lit end
	if lit and d:IsA("BasePart") then d.Color = lit end
end
return "light " .. mood
"""
spec = importlib.util.spec_from_file_location("dunes_sample", Path(__file__).resolve().parents[1] / "dunes4" / "sample.py")


def ground(x, z) -> float:
    return float(H[int((x + land.HALF) // land.VOXEL), int((z + land.HALF) // land.VOXEL)])


CAMERAS = {  # eye: x, z, studs over the ground; look at: x, y, z
    "1_arrival": ((-42, 158, 7), (4, 36, -24)),
    "2_water": ((14, 66, 4), (-4, 30, -24)),
    "3_cap": ((-64, 50, 4), (-76, 27, 72)),
    "4_foot": ((-22, -42, 6), (4, 22, -18)),
    "5_field": ((30, 92, 7), (52, 8, 66)),
    "6_slope": ((-30, 20, 4), (-84, 26, -6)),
    "high": ((20, 190, 150), (0, 10, -10)),
    "over": ((-20, 110, 60), (0, 14, 0)),
    "rim": ((96, -140, 8), (-10, 10, 40)),
    "grove": ((-88, 50, 8), (-142, 30, 14)),
    "cut": ((126, -56, 8), (142, -20, 40)),
    "mouth": ((150, 116, 8), (136, 0, 40)),
    "climb": ((-120, -96, 8), (40, 70, -150)),
    "fall": ((20, 30, 3), (58, 30, -30)),
}


def spot_of(name: str) -> tuple:
    if name in CAMERAS:
        (x, z, over), look = CAMERAS[name]
        eye = (x, max(ground(x, z), 6) + over, z)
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
            if len(sys.argv) > 3:  # folder of tools/paint/sky_hollow.py
                import subprocess
                studio.close()
                subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "paint" / "sky_hollow.py"), sys.argv[3], "--try", sys.argv[2]], stdout=subprocess.DEVNULL)
        elif what == "clear":
            sys.path.append(str(Path(__file__).resolve().parents[1] / "dunes4"))
            dunes = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(dunes)
            print(studio.run(dunes.CLEAR))
            print(studio.run('local s = workspace:FindFirstChild("SkyTry") if s then s:Destroy() end return "sky plates away"'))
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
