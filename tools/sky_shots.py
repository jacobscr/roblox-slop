"""Shows a painted sky with the light of the same mood in Edit and takes pictures. Puts everything back afterwards.

  python tools/sky_shots.py OUT_DIR pompom_meadow day night event
"""

import base64
import subprocess
import sys
from pathlib import Path

from sync import ROOT, Studio

LIGHT = """
local L = game:GetService("Lighting")
local shared = game.ReplicatedStorage.StarPals.Shared:Clone() shared.Parent = game.ServerStorage
local good, p = pcall(function() return require(shared.Config.Sites).lighting["%s"]["%s"] end)
shared:Destroy()
if not good then return p end
local store = game.ServerStorage:FindFirstChild("SkyShotsKeep")
if not store then
	store = Instance.new("Folder") store.Name = "SkyShotsKeep" store.Parent = game.ServerStorage
	for _, n in { "Ambient", "OutdoorAmbient", "Brightness", "ExposureCompensation", "ColorShift_Top", "ColorShift_Bottom", "GeographicLatitude", "ClockTime", "EnvironmentDiffuseScale", "EnvironmentSpecularScale", "ShadowSoftness" } do store:SetAttribute(n, L[n]) end
	for _, c in L:GetChildren() do if c.Name ~= "SP_Preview" then c.Parent = store end end
	for _, n in { "Atmosphere", "BloomEffect", "ColorCorrectionEffect" } do local e = Instance.new(n) e.Name = "SkyShots" e.Parent = L end
end
L.Ambient, L.OutdoorAmbient, L.Brightness, L.ExposureCompensation, L.ClockTime = p.ambient, p.outdoorAmbient, p.brightness, p.exposure, p.paintedClockTime or p.clockTime
L.ColorShift_Top, L.ColorShift_Bottom = p.colorShiftTop or Color3.new(), p.colorShiftBottom or Color3.new()
L.GeographicLatitude = p.latitude or L.GeographicLatitude
L.EnvironmentDiffuseScale, L.EnvironmentSpecularScale, L.ShadowSoftness = 0.6, 0.3, 0.4
local a, b, c = L:FindFirstChildOfClass("Atmosphere"), L:FindFirstChildOfClass("BloomEffect"), L:FindFirstChildOfClass("ColorCorrectionEffect")
a.Density, a.Offset, a.Color, a.Decay, a.Glare, a.Haze = p.atmosphere.density, p.atmosphere.offset, p.atmosphere.color, p.atmosphere.decay, p.atmosphere.glare, p.atmosphere.haze
b.Intensity, b.Size, b.Threshold = p.bloom.intensity, p.bloom.size, p.bloom.threshold
c.Brightness, c.Contrast, c.Saturation, c.TintColor = p.colorCorrection.brightness, p.colorCorrection.contrast, p.colorCorrection.saturation, p.colorCorrection.tint
return "light"
"""
BACK = """
local L, store = game:GetService("Lighting"), game.ServerStorage:FindFirstChild("SkyShotsKeep")
for _, c in L:GetChildren() do if c.Name == "SkyShots" or c.Name == "SP_Preview" then c:Destroy() end end
if store then
	for n, v in store:GetAttributes() do L[n] = v end
	for _, c in store:GetChildren() do c.Parent = L end
	store:Destroy()
end
local kept = game.ServerStorage:FindFirstChild("Sky")
if kept and not L:FindFirstChildOfClass("Sky") then kept.Parent = L end
return "restored"
"""
VIEWS = {
    "arrival": ([-1.5, 9.5, 92], [4, 20, 0]),
    "up": ([20, 9, 20], [-20, 38, -20]),
    "pond": ([28, 8, 10], [62, 14, -30]),
    "south": ([0, 9, -20], [-6, 24, 60]),
    "east": ([0, 9, 0], [60, 24, 6]),
    "west": ([0, 9, 0], [-60, 24, 6]),
    "ground": ([10, 7, 78], [2, 0, 56]),
    "cliff": ([-40, 14, -40], [-100, 10, -52]),
}


def main() -> None:
    out, site, moods = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
    out.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        for mood in moods:
            print(studio.run(LIGHT % (site, mood)))
            studio.close()
            print(subprocess.run([sys.executable, str(ROOT / "tools" / "paint_preview.py"), site, mood], capture_output=True, text=True).stdout.strip())
            studio = Studio()
            for view, (camera, target) in VIEWS.items():
                result = studio._request("tools/call", {"name": "screen_capture", "arguments": {
                    "studio_id": studio.studio_id, "datamodel_type": "Edit", "capture_id": f"{mood}_{view}",
                    "camera_position": camera, "look_at_position": target}})
                for part in result["content"]:
                    if part.get("type") == "image":
                        (out / f"{mood}_{view}.jpg").write_bytes(base64.b64decode(part["data"]))
    finally:
        print(studio.run(BACK))
        studio.close()


if __name__ == "__main__":
    main()
