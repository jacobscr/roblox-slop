"""Contact sheet of single assets for the critique rounds: front, side, three-quarter.

  python tools/asset_sheet.py OUT_DIR clay Rocket Kiosk ...     one grey material, only the shape counts
  python tools/asset_sheet.py OUT_DIR color Rocket Kiosk ...    real colours

Names are looked up in Workspace.World.<site> (--site), then in ServerStorage.StarPalsTemplates.
"""

import base64
import sys
import time
from pathlib import Path

from sync import Studio

PLACE = "Vector3.new(0, 600, -900)"
SETUP = """
local name, clay = "%s", %s
local world = workspace.World:FindFirstChild("%s")
local templates = game.ServerStorage:FindFirstChild("StarPalsTemplates")
local source = world and world:FindFirstChild(name, true) or templates and templates:FindFirstChild(name)
if not source then return "missing" end
local old = workspace:FindFirstChild("AssetSheet") if old then old:Destroy() end
local stage = Instance.new("Folder") stage.Name = "AssetSheet"
local model = Instance.new("Model")
local copy = source:Clone()
for _, tag in copy:GetTags() do copy:RemoveTag(tag) end
copy.Parent = model
for _, d in model:GetDescendants() do
	for _, tag in d:GetTags() do d:RemoveTag(tag) end
	if d:IsA("BasePart") then
		d.Anchored = true
		if clay then
			if d.Transparency > 0.7 then d.Transparency = 1 end
			d.Color = Color3.fromRGB(196, 190, 186) d.Material = Enum.Material.SmoothPlastic d.MaterialVariant = "" d.Reflectance = 0
		end
	elseif clay and (d:IsA("Light") or d:IsA("Beam") or d:IsA("ParticleEmitter") or d:IsA("LayerCollector")) then
		d.Enabled = false
	end
end
model.Parent = stage
stage.Parent = workspace
-- upright, facing -Z like its pivot
local pivot = if copy:IsA("PVInstance") then copy:GetPivot() else CFrame.new(model:GetBoundingBox().Position)
local turn = pivot.Rotation
model.WorldPivot = pivot
model:PivotTo(CFrame.new(%s))
local low, high = Vector3.one * math.huge, -Vector3.one * math.huge
for _, d in model:GetDescendants() do
	if d:IsA("BasePart") and d.Transparency < 1 then
		local c, s = d.CFrame, d.Size / 2
		local r = Vector3.new(
			math.abs(c.RightVector.X) * s.X + math.abs(c.UpVector.X) * s.Y + math.abs(c.LookVector.X) * s.Z,
			math.abs(c.RightVector.Y) * s.X + math.abs(c.UpVector.Y) * s.Y + math.abs(c.LookVector.Y) * s.Z,
			math.abs(c.RightVector.Z) * s.X + math.abs(c.UpVector.Z) * s.Y + math.abs(c.LookVector.Z) * s.Z)
		low = low:Min(c.Position - r) high = high:Max(c.Position + r)
	end
end
local mid, size = (low + high) / 2, high - low
local floor = Instance.new("Part") floor.Anchored = true floor.Size = Vector3.new(400, 1, 400) floor.Color = Color3.fromRGB(120, 126, 140)
floor.Material = Enum.Material.SmoothPlastic floor.Position = Vector3.new(mid.X, low.Y - 0.5, mid.Z) floor.Parent = stage
local back = Instance.new("Part") back.Shape = Enum.PartType.Ball back.Name = "Scale" back.Anchored = true back.Size = Vector3.one back.Parent = stage back.Transparency = 1
workspace.CurrentCamera.FieldOfView = 30
return string.format("%%f %%f %%f %%f", mid.X, mid.Y, mid.Z, math.max(size.Magnitude, 2)) .. string.format(" size %%.1f x %%.1f x %%.1f", size.X, size.Y, size.Z)
"""
ANGLES = {"front": (0, 0.12, -1), "side": (1, 0.12, 0), "quarter": (0.62, 0.45, -0.78)}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    arguments = sys.argv[1:]
    site = "pompom_meadow"
    if "--site" in arguments:
        at = arguments.index("--site")
        site = arguments[at + 1]
        del arguments[at : at + 2]
    folder, mode, names = Path(arguments[0]), arguments[1], arguments[2:]
    folder.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        for name in names:
            answer = studio.run(SETUP % (name, "true" if mode == "clay" else "false", site, PLACE))
            print(name, answer)
            if answer == "missing":
                continue
            x, y, z, size = (float(v) for v in answer.split()[:4])
            for angle, (ax, ay, az) in ANGLES.items():
                length = (ax * ax + ay * ay + az * az) ** 0.5
                distance = size * 1.75
                result = studio._request(
                    "tools/call",
                    {
                        "name": "screen_capture",
                        "arguments": {
                            "studio_id": studio.studio_id,
                            "datamodel_type": "Edit",
                            "capture_id": f"sheet_{name}_{angle}",
                            "camera_position": [x + ax / length * distance, y + ay / length * distance, z + az / length * distance],
                            "look_at_position": [x, y, z],
                        },
                    },
                )
                for part in result["content"]:
                    if part.get("type") == "image":
                        (folder / f"{name}_{mode}_{angle}.jpg").write_bytes(base64.b64decode(part["data"]))
    finally:
        studio.run('local s = workspace:FindFirstChild("AssetSheet") if s then s:Destroy() end workspace.CurrentCamera.FieldOfView = 70 return "clean"')
        studio.close()


if __name__ == "__main__":
    main()
