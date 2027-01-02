"""Pink Dunes, style sample around (45, 5): puts the models of tools/model/dunes_rock.py and dunes_life.py onto relief.py.

  python tools/dunes4/sample.py place                  everything again (models must be in stock: tools/model_preview.py stock DIR)
  python tools/dunes4/sample.py light day|gold|night   light in Edit; the old values are kept
  python tools/dunes4/sample.py shots OUT_DIR [names]  the five fixed cameras
  python tools/dunes4/sample.py clear                  models away, old light back. Always before save_place

Every height comes from the relief, so nothing can float: a model sinks to the lowest ground under its foot.
Yaw 0 keeps the wind: plants lean and sand lies to the east.
"""

import json
import random
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
import relief  # noqa: E402
from relief import HALF, VOXEL  # noqa: E402
from edit_shots import capture  # noqa: E402
from sync import Studio  # noqa: E402

AT = (3000, 0, 0)
R = relief.build()
RNG = random.Random(11)
ROWS: list = []


def read(grid, x, z) -> float:
    a, b = (x + HALF) / VOXEL - 0.5, (z + HALF) / VOXEL - 0.5
    i, k = int(np.floor(a)), int(np.floor(b))
    s, t = a - i, b - k
    return float((grid[i, k] * (1 - s) + grid[i + 1, k] * s) * (1 - t) + (grid[i, k + 1] * (1 - s) + grid[i + 1, k + 1] * s) * t)


def ground(x, z) -> float:
    return read(R["h"], x, z)


def low(x, z, r) -> float:
    return min(ground(x + r * np.cos(a), z + r * np.sin(a)) for a in np.linspace(0, 6.283, 9)) if r else ground(x, z)


def put(name, x, z, yaw=0.0, scale=1.0, foot=0.0, lie=False, sink=0.0, y=None, why="") -> None:
    """foot = radius that must touch the ground; lie = tilts with the slope."""
    row = dict(n=name, p=[x, (low(x, z, foot) if y is None else y) - sink, z], yaw=yaw, s=scale)
    if lie:
        gx, gz = (ground(x + 3, z) - ground(x - 3, z)) / 6, (ground(x, z + 3) - ground(x, z - 3)) / 6
        up = np.array([-gx, 1, -gz])
        row["up"] = (up / np.linalg.norm(up)).round(4).tolist()
        row["p"][1] = ground(x, z) - sink
    row["p"] = [round(float(v), 2) for v in row["p"]]
    ROWS.append(row)


def shore(angle, out) -> tuple:
    """A place `out` studs behind the waterline of the oasis, seen from its middle."""
    a = np.radians(angle)
    r = 4.0
    while ground(14 + np.cos(a) * r, 16 + np.sin(a) * r) < relief.OASIS + 0.2 and r < 60:
        r += 0.5
    return 14 + np.cos(a) * (r + out), 16 + np.sin(a) * (r + out)


def face(z, x0, x1, want=None) -> float:
    """x of the steepest step of the badlands on this line, looking west to east."""
    xs = np.arange(x0, x1, 1.0)
    rise = [ground(x + 4, z) - ground(x - 4, z) for x in xs]
    return float(xs[int(np.argmax(rise))])


def even(x, z, r=6) -> bool:
    """Flat patches only where the land is flat or an even slope, else their corners stand out."""
    ring = [ground(x + r * np.cos(a), z + r * np.sin(a)) for a in np.linspace(0, 6.283, 9)[:-1]]
    return max(abs((ring[i] + ring[i + 4]) / 2 - ground(x, z)) for i in range(4)) < 0.4


def taken(x, z, r) -> bool:
    return any(np.hypot(x - a, z - b) < r + c for a, b, c in KEEP)


KEEP = [(-18, 36, 12), (-4, 46, 5), (12, 45, 12), (-44, 8, 6), (10, -14, 9), (20, -9, 8), (64, 25, 6), (60, 14, 5), (76, 47, 6)]  # the last two: free view to the soft sand


def spread(names, count, box, apart, test, scale=(0.85, 1.15), turn=25, lie=False, sink=0.0) -> None:
    """Scatters inside a box where `test` allows it; never on ways, never in something that stands."""
    done: list = []
    for _ in range(count * 60):
        if len(done) == count:
            break
        x, z = RNG.uniform(box[0], box[2]), RNG.uniform(box[1], box[3])
        if read(R["way"], x, z) < 3 or taken(x, z, 2) or not test(x, z) or any(np.hypot(x - a, z - b) < apart for a, b in done):
            continue
        done.append((x, z))
        put(RNG.choice(names), x, z, RNG.uniform(-turn, turn), RNG.uniform(*scale), lie=lie, sink=sink)
    print(names[0], len(done), "of", count)


def plan() -> None:
    dry = lambda x, z: ground(x, z) > read(np.maximum(R["water"], -50), x, z) + 0.8
    slope = lambda x, z: read(R["slope"], x, z)
    soft = lambda x, z: read(R["soft"].astype(float), x, z)
    sand = lambda x, z: dry(x, z) and read((R["rock"] > 0).astype(float), x, z) < 0.1
    # The giant
    for part in ("low", "mid", "high"):
        put(f"wind_ring_{part}", 30, -68, y=12.6)
    for x, z, yaw in ((6, -56, 40), (54, -60, 200), (44, -46.5, 130)):
        put("basalt_scree", x, z, yaw, 1.1, lie=True, sink=0.3)
    # The dark reef between the way and the oasis: the sand comes from the west and lies behind it
    put("basalt_columns", 10, -14, -12, 1.05, foot=4)
    put("basalt_broken", 21, -10, 25, 1.0, foot=3)
    put("basalt_slab", 3, -6, -18, 0.9, foot=2)
    put("basalt_scree", 15, -6, 70, 0.7, lie=True, sink=0.2)
    put("sand_drift", 22, -15, -4, 1.0, lie=True, sink=0.1)
    # Badlands: wall pieces where the land itself steps up
    for z, name, scale, back in ((-22, "sand_wall_low", 1.0, 2), (-4, "sand_wall", 0.72, 3), (16, "sand_niche", 0.95, 3), (33, "sand_wall_low", 1.05, 2), (52, "sand_wall_low", 0.9, 2)):
        x = face(z, 70, 100)
        put(name, x + back, z, 90 + RNG.uniform(-8, 8), scale, y=low(x - 4, z, 5) + 0.3)
    for (x, z, scale), yaw in zip(relief.NEEDLES[:4], (0, 70, -40, 150)):
        put("wind_rock", x, z, yaw, scale, sink=3.4 * scale)  # the pale foot of the model stays below the cone of the relief
    put("sand_tower", 106, 54, 0, 1.0, sink=3)
    # West wall of basalt, seen behind the village: one colonnade at the foot of the flows, the land rises right behind it
    spots = []
    for z in (-10, 11, 32, 53):
        x = next(float(v) for v in np.arange(-56, -100, -0.5) if read((R["rock"] == 2).astype(float), v, z) > 0.5 and ground(v, z) > ground(v + 9, z) + 4)
        spots.append((x, z))
    for i, (x, z) in enumerate(spots):
        (ax, az), (bx, bz) = spots[max(i - 1, 0)], spots[min(i + 1, 3)]
        yaw = -90 - float(np.degrees(np.arctan2(bx - ax, bz - az)))
        put("basalt_wall", x - 1, z, yaw, 0.94 if i % 2 else 0.82, y=low(x + 7, z, 4) + 0.2)
        put("basalt_scree", x + 9, z + 9, yaw, 0.8, lie=True, sink=0.35)
    # Oasis
    for name, angle, out, yaw, scale in (
        ("fan_palm_old", -12, 5, 10, 1.05), ("fan_palm", -32, 4, -20, 1.0), ("fan_palm_young", -20, 2.5, 30, 1.0), ("fan_palm_young", 4, 4, -40, 0.8),
        ("fan_palm", -118, 4, 25, 1.1), ("fan_palm_old", -134, 7, -15, 0.9), ("fan_palm_young", -106, 3, 0, 1.1), ("fan_palm_young", -146, 3.5, 60, 0.85),
        ("fan_palm", 58, 5, -30, 0.9), ("fan_palm_young", 70, 3.5, 15, 0.9),
    ):
        x, z = shore(angle, out)
        put(name, x, z, yaw, scale, foot=1)
        KEEP.append((x, z, 2))
    for angle in (*range(-98, -44, 8), *range(20, 52, 7), *range(150, 178, 7)):
        x, z = shore(angle + RNG.uniform(-2, 2), RNG.uniform(-0.8, 1.2))
        put("oasis_reed", x, z, RNG.uniform(-25, 25), RNG.uniform(0.85, 1.15))
    spread(["oasis_reed"], 9, (34, 24, 64, 70), 5, lambda x, z: 0.2 < ground(x, z) - read(np.maximum(R["water"], -50), x, z) < 2.6 and read(R["stream"], x, z) < 14)
    # Dry grass where the wind has nothing to hold on to sand: foot of the badlands, hem of the way
    spread(["dry_grass_a", "dry_grass_b"], 16, (22, 36, 42, 54), 4.2, lambda x, z: sand(x, z) and slope(x, z) < 0.5)
    spread(["dry_grass_a", "dry_grass_b"], 14, (54, 22, 72, 54), 4.2, lambda x, z: dry(x, z) and slope(x, z) < 0.7)
    spread(["dry_grass_b", "spear_grass"], 9, (-20, -32, 6, -4), 5, lambda x, z: sand(x, z) and soft(x, z) < 0.1)
    spread(["spear_grass"], 7, (74, 36, 104, 64), 6, dry)
    spread(["dry_grass_low"], 42, (-30, -34, 104, 64), 6, lambda x, z: dry(x, z) and slope(x, z) < 0.6 and soft(x, z) < 0.1)
    spread(["creeper_root_a", "creeper_root_b"], 6, (-28, -32, 66, 50), 18, lambda x, z: sand(x, z) and 0.12 < slope(x, z) < 0.45, lie=True, sink=0.15, turn=40)
    # What the wind writes
    spread(["sand_ripples"], 22, (-44, -34, 60, 74), 9, lambda x, z: sand(x, z) and slope(x, z) < 0.45 and soft(x, z) < 0.1 and even(x, z), lie=True, turn=12, scale=(0.9, 1.25))
    spread(["sand_ripples_soft"], 16, (-76, -32, 66, 60), 9, lambda x, z: min(soft(x + a, z + b) for a in (-7, 0, 7) for b in (-6, 0, 6)) > 0.8 and even(x, z, 5), lie=True, turn=20, scale=(0.7, 0.95))
    # People
    put("clay_house", -18, 36, 0, 1.0, foot=6)
    put("dune_well", -4, 46, 150, 1.0, foot=3)
    put("sail_roof", 12, 45, 6, 0.9, y=ground(12, 45))
    put("trader_place", 12, 44, 190, 1.0, foot=2)
    put("dust_filter", -44, 8, 0, 1.15, foot=2)


PLACE = """
local Models = require(game.ServerStorage.StarPalsWorld.Models:Clone())
local world = workspace.World.pompom_dunes
local folder = world:FindFirstChild("SAMPLE") or Instance.new("Folder") folder.Name = "SAMPLE" folder.Parent = world
local M = Enum.Material
local missing, count = {}, 0
for _, row in game.HttpService:JSONDecode([==[%s]==]) do
	local found = false
	for _, piece in { "", "_wood", "_leaves", "_rock", "_metal", "_fabric", "_paint", "_glow" } do
		local name = row.n .. piece
		if not Models.has(name) then continue end
		found = true
		local at = CFrame.new(Vector3.new(%d, 0, 0) + Vector3.new(row.p[1], row.p[2], row.p[3]))
		if row.up then
			local up = Vector3.new(row.up[1], row.up[2], row.up[3])
			local right = up:Cross(Vector3.zAxis).Unit
			at = CFrame.fromMatrix(at.Position, right, up)
		end
		local part = Models.put(folder, name, at * CFrame.Angles(0, math.rad(row.yaw), 0), row.s, { solid = piece ~= "_leaves" })
		local source = Models.original(name)
		part.Material = if source.Material == M.Rock then (if string.find(name, "^basalt") then M.Slate else M.Sandstone) else source.Material
		if string.find(name, "^wind_r") then part.Material = M.Sandstone end
		if string.find(name, "^sand_ripples") then part.CastShadow = false part.CanCollide = false end
		if row.n == "sand_ripples_soft" then part.Color = Color3.fromRGB(190, 203, 255) end -- painted for the first colour of the soft sand
		if piece == "_glow" then
			local lamp = Instance.new("PointLight") lamp.Color = Color3.fromRGB(255, 188, 110) lamp.Name = "Lamp" lamp.Range = 20 lamp.Brightness = 0 lamp.Shadows = true lamp.Parent = part
		end
		count += 1
	end
	if not found then missing[row.n] = true end
end
local names = {} for name in missing do table.insert(names, name) end
return count .. " parts, missing: " .. table.concat(names, " ")
"""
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
local s = workspace.World.pompom_dunes:FindFirstChild("SAMPLE") if s then s:Destroy() end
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
CAMERAS = {  # eye: x, z, studs over the ground; look at: x, y, z
    "1_arrival": ((-2, 68, 6), (26, 22, -40)),
    "2_oasis": ((14, 38, 5), (22, 5, 4)),
    "3_wind_rocks": ((70, 50, 5), (92, 24, 50)),
    "4_soft_sand": ((-24, 60, 6), (-58, 1, 30)),
    "5_back_to_ring": ((47, 60, None), (28, 30, -50)),
    "over": ((45, 130, 90), (35, 0, -10)),
}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    studio, what = Studio(), sys.argv[1]
    try:
        if what == "light":
            print(studio.run(LIGHT % sys.argv[2]))
        elif what == "clear":
            print(studio.run(CLEAR))
        elif what == "place":
            plan()
            studio.run('local s = workspace.World.pompom_dunes:FindFirstChild("SAMPLE") if s then s:Destroy() end return 1')
            for start in range(0, len(ROWS), 60):
                print(studio.run(PLACE % (json.dumps(ROWS[start : start + 60]), AT[0])))
        else:
            folder = Path(sys.argv[2]); folder.mkdir(parents=True, exist_ok=True)
            for name in sys.argv[3:] or CAMERAS:
                if name in CAMERAS:
                    (x, z, over), look = CAMERAS[name]
                    eye = (x, 8 if over is None else ground(x, z) + over, z)  # None: on the bridge of stone
                else:  # x,y,z,x,y,z
                    numbers = [float(v) for v in name.split(",")]
                    eye, look = numbers[:3], numbers[3:]
                spot = [a + b for a, b in zip(AT, eye)], [a + b for a, b in zip(AT, look)]
                # Studio builds the near terrain only where its own camera stands: go there first, and stay
                studio.run("local c = workspace.CurrentCamera c.CameraType = Enum.CameraType.Scriptable c.CFrame = CFrame.lookAt(Vector3.new(%f,%f,%f), Vector3.new(%f,%f,%f)) c.Focus = c.CFrame return 1" % (*spot[0], *spot[1]))
                time.sleep(6)
                (folder / f"{name.replace(',', '_')}.jpg").write_bytes(capture(studio, name[:20].replace(",", "_"), *spot))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
