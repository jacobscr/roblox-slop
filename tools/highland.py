"""Bubble Meadow at its place (0, 0, 0), see world/pompom_meadow.luau.

  python tools/highland.py build
  python tools/highland.py look B|dusk             light in Edit; the old values are kept, tools/stil.py clear restores them
  python tools/highland.py ways OUT_DIR            worn paths as ribbons on the real ground, way_01.json ...
  python tools/highland.py lay DIR                 puts way_*.json on the stage (preview, nothing uploaded)
  python tools/highland.py backdrop                only the far scenery again, after stocking new models
  python tools/highland.py shores                  wet, dark ground along every waterline, after build and all digging
  python tools/highland.py grow                    only trees, bushes and rocks again (models must be in stock)
  python tools/highland.py quarters [still]        only buildings, spots, signs and what lives there again (still: without life)
  python tools/highland.py clear --everything      takes the whole meadow and all stocked models away. NOT before save_place
  python tools/highland.py shots OUT_DIR [names or x,y,z,x,y,z]      also writes sheet.jpg
"""

import json
import math
import random
import sys
import time
from pathlib import Path

from PIL import Image

import build_world
import stil
from edit_shots import capture
from model_preview import STOCK, mesh_code
from sync import Studio

AT = (0, 0, 0)
SHOTS = {
    "top": ([0, 620, 330], [0, -20, 20]),
    "map": ([0, 900, 1], [0, 0, 0]),
    "spawn": ([-1.5, 9, 92], [6, 16, 0]),
    "summit": ([-196, 104, -20], [16, 10, -40]),
    "wind": ([-46, 58, 268], [40, 0, -60]),
    "lake": ([108, 14, 30], [215, -10, -60]),
    "falls": ([200, -14, -88], [205, 40, -215]),
    "ravine": ([-60, 4, -160], [-122, -6, -110]),
    "river": ([-104, 6, 40], [-112, -12, -40]),
    "mountain": ([-128, 14, 60], [-215, 50, -20]),
    "terraces": ([10, 12, 160], [-60, 40, 256]),
    "forest": ([24, 26, -140], [-70, 34, -250]),
    "rim": ([288, 26, -66], [150, -10, 0]),
    "grotto": ([205, -16, -182], [205, -14, -214]),
}

# One line per way: "half;x,y,z,inside x,y,z,inside ..." with ROWS points across, `inside` 0 at the rim to 1 in the middle.
ROWS = 7
CHUNK = 40000
TINTS = {"earth": (222, 200, 172), "gravel": (255, 250, 240), "slabs": (232, 216, 192)}  # times the colour of the part
WAYS = """
local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local Site = require(copy.pompom_meadow)
local origin, noise = Site.ORIGIN, math.noise
local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.FilterDescendantsInstances = { workspace.Terrain } params.IgnoreWater = true
local out = {}
for index, way in Site.ways do
	local dense, total = {}, 0
	for n = 1, #way.points - 1 do
		local a, b = way.points[n] * Vector3.new(1, 0, 1), way.points[n + 1] * Vector3.new(1, 0, 1)
		local steps = math.max(1, math.ceil((b - a).Magnitude / 2))
		for s = 0, steps - 1 do table.insert(dense, a:Lerp(b, s / steps)) end
	end
	table.insert(dense, way.points[#way.points] * Vector3.new(1, 0, 1))
	for _ = 1, 6 do -- round the corners
		local calm = table.clone(dense)
		for n = 2, #dense - 1 do calm[n] = (dense[n - 1] + dense[n] * 2 + dense[n + 1]) / 4 end
		dense = calm
	end
	local line = {}
	for n, p in dense do
		local ahead = dense[math.min(n + 1, #dense)] - dense[math.max(n - 1, 1)]
		if ahead.Magnitude < 0.01 then continue end
		ahead = ahead.Unit
		local side = Vector3.new(-ahead.Z, 0, ahead.X)
		local taper = math.min(1, 0.35 + math.min(n - 1, #dense - n) / 5)
		local centre = p + side * noise(n / 9, index, 0.3) * way.half * 0.35
		local left = way.half * taper * (0.86 + 0.55 * noise(n / 6.3, index, 3.1) + 0.12 * noise(n / 2.7, index, 5.7))
		local right = way.half * taper * (0.86 + 0.55 * noise(n / 6.3, index, 8.4) + 0.12 * noise(n / 2.7, index, 9.9))
		for r = 0, %d - 1 do
			local t = r / (%d - 1) * 2 - 1
			local at = centre + side * (if t < 0 then t * left else t * right)
			local top = Site.height(at.X, at.Z)
			local hit = workspace:Raycast(origin + Vector3.new(at.X, top + 5, at.Z), Vector3.new(0, -14, 0), params)
			local inside = 1 - math.abs(t)
			table.insert(line, string.format("%%.2f,%%.2f,%%.2f,%%.2f", at.X, if hit then hit.Position.Y - origin.Y else -999, at.Z, inside))
		end
		if n %% 40 == 0 then task.wait() end
	end
	table.insert(out, string.format("%%.1f,%%s;", way.half, way.kind) .. table.concat(line, " "))
end
copy:Destroy()
local text = table.concat(out, "\\n")
local box = game.ServerStorage:FindFirstChild("LongAnswer") or Instance.new("Folder") box.Name = "LongAnswer" box.Parent = game.ServerStorage
for n = 1, #text, %d do box:SetAttribute("P" .. (n - 1) // %d, string.sub(text, n, n + %d - 1)) end
return tostring(#text)
""" % (ROWS, ROWS, CHUNK, CHUNK, CHUNK)


def long_answer(studio: Studio, code: str) -> str:
    """Studio cuts long answers off, so the text is left in attributes and fetched in pieces."""
    size = int(studio.run(code))
    text = "".join(studio.run(f'return "<" .. game.ServerStorage.LongAnswer:GetAttribute("P{n}") .. ">"').strip()[1:-1] for n in range((size + CHUNK - 1) // CHUNK))
    studio.run("game.ServerStorage.LongAnswer:Destroy() return 1")
    assert len(text) == size, (len(text), size)
    return text


def write_ways(studio: Studio, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    rng = random.Random(4)
    for index, text in enumerate(long_answer(studio, WAYS).splitlines(), 1):
        points = [[float(n) for n in p.split(",")] for p in text.split(";")[1].split()]
        tint = TINTS[text.split(";")[0].split(",")[1]]
        v, c, f = [], [], []
        for x, y, z, inside in points:
            v.append([x, y + (0.14 if inside > 0.4 else 0.1 if inside > 0.01 else -0.12), z])
            worn = 0.72 + 0.28 * min(1, inside * 1.6) + rng.uniform(-0.05, 0.05)
            c.append([round(k * worn) for k in tint])
        for n in range(len(points) // ROWS - 1):
            for r in range(ROWS - 1):
                a, b, d, e = n * ROWS + r, n * ROWS + r + 1, (n + 1) * ROWS + r, (n + 1) * ROWS + r + 1
                if min(points[i][1] for i in (a, b, d, e)) < -900 or max(points[i][1] for i in (a, b, d, e)) - min(points[i][1] for i in (a, b, d, e)) > 5:
                    continue  # a bridge or a break in the ground
                f += [[a, d, b], [b, d, e]]
        if not f:
            print("way", index, "has no ground")
            continue
        normal = [[0.0, 1e-6, 0.0] for _ in v]
        for a, b, d in f:
            p, q, s = v[a], v[b], v[d]
            u, w = [q[k] - p[k] for k in range(3)], [s[k] - p[k] for k in range(3)]
            cross = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            for i in (a, b, d):
                normal[i] = [m + k for m, k in zip(normal[i], cross)]
        up = sum(m[1] for m in normal) > 0
        if not up:
            f, normal = [[a, d, b] for a, b, d in f], [[-k for k in m] for m in normal]
        normal = [[k / math.sqrt(sum(j * j for j in m)) for k in m] for m in normal]
        name = f"way_{index:02d}"
        data = {"name": name, "v": v, "c": c, "n": normal, "f": [[*t, *t] for t in f], "info": {"material": "Ground", "tile": 9, "double": False}}
        (folder / f"{name}.json").write_text(json.dumps(data))
        print(name, len(f), "triangles")


def merge(folder: Path, names: list, name: str) -> None:
    """Several meshes as one, so that a site needs fewer parts and fewer uploads."""
    all_: dict = {"name": name, "v": [], "c": [], "n": [], "f": []}
    for one in names:
        data = json.loads((folder / f"{one}.json").read_text())
        v, n = len(all_["v"]), len(all_["n"])
        all_["f"] += [[f[0] + v, f[1] + v, f[2] + v, f[3] + n, f[4] + n, f[5] + n] for f in data["f"]]
        for key in "vcn":
            all_[key] += [[round(k, 3) for k in p] for p in data[key]]
        all_["info"] = data["info"]
    (folder / f"{name}.json").write_text(json.dumps(all_, separators=(",", ":")))


def merge_ways(folder: Path) -> None:
    parts: dict = {}
    for path in sorted(folder.glob("way_*.json")):
        v = json.loads(path.read_text())["v"]
        x, z = sum(p[0] for p in v) / len(v), sum(p[2] for p in v) / len(v)
        parts.setdefault(("n" if z < 0 else "s") + ("w" if x < 0 else "e"), []).append(path.stem)
    for where, names in parts.items():
        merge(folder, names, f"ways_{where}")


LAY = """
local folder = workspace.World.pompom_meadow:FindFirstChild("Ways") or Instance.new("Folder")
folder.Name = "Ways" folder.Parent = workspace.World.pompom_meadow
folder:ClearAllChildren()
local n = 0
for _, source in game.ServerStorage.StarPalsModels:GetChildren() do
	if string.find(source.Name, "^ways_") then
		local part = source:Clone() part.Color = Color3.fromRGB(%s) part.CanCollide = false part.CanQuery = false part.CanTouch = false part.CastShadow = false
		part:PivotTo(CFrame.new(0, 0, 0)) part.Parent = folder n += 1
	end
end
return n .. " ways"
"""


GROW = '''local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local clock = os.clock()
local counts = require(copy.pompom_meadow).growth({ origin = Vector3.new(0, 0, 0), container = workspace.World.pompom_meadow, warnings = {} })
copy:Destroy()
counts.seconds = os.clock() - clock
local meshes = {}
for _, part in workspace.World.pompom_meadow.Growth:GetDescendants() do
	if part:IsA("MeshPart") then meshes[part.Name] = (meshes[part.Name] or 0) + 1 end
end
counts.meshes = meshes
return game:GetService("HttpService"):JSONEncode(counts)'''


QUARTERS = """local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local Kit, Site = require(copy.Kit), require(copy.pompom_meadow)
local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.IgnoreWater = true params.FilterDescendantsInstances = { workspace.Terrain }
local context = { origin = Site.ORIGIN, container = workspace.World.pompom_meadow, warnings = {}, rayParams = params, contacts = workspace.World.pompom_meadow.Contacts, pending = 0, ceiling = 190 }
local good, problem = xpcall(Site.quarters, debug.traceback, context, { still = STILL })
copy:Destroy()
return (if good then "quarters\\n" else "FAILED " .. tostring(problem) .. "\\n") .. table.concat(context.warnings, "\\n")
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "build":
        sys.argv = ["build_world.py", "pompom_meadow", "full"]
        build_world.main()
        return
    studio = Studio()
    try:
        if sys.argv[1] == "look":
            studio.run(stil.LOOK % sys.argv[2])
            print(studio.run(f"""local copy = game.ServerStorage.StarPalsWorld.Look:Clone() copy.Parent = game.ServerStorage
local Look = require(copy) Look.apply() Look.applyLight("{'dusk' if sys.argv[2] == 'dusk' else 'day'}") copy:Destroy() return "light " .. Look.VERSION"""))
            return
        if sys.argv[1] == "clear":
            if "--everything" not in sys.argv:  # the meadow stands at its real place now: this once took the whole world away right before a save
                raise SystemExit("clear takes the whole Bubble Meadow, its ground and every stocked model away. Nothing of that is a preview any more. If that is what you want: clear --everything")
            print(studio.run(stil.CLEAR.replace('"landform_lab"', '"landform_lab", "pompom_meadow"').replace("for y = -48, 240, 96", "for y = -144, 240, 96")))
            return
        if sys.argv[1] == "shores":
            build_world.push_site(studio, "pompom_meadow")
            print(studio.run("""local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local good, answer = pcall(function() return require(copy.Highland).shores(Vector3.zero, 360, -72, 200) end)
copy:Destroy() return "wet voxels " .. tostring(answer)"""))
            return
        if sys.argv[1] == "grow":
            build_world.push_site(studio, "pompom_meadow")
            print(studio.run(GROW))
            return
        if sys.argv[1] == "quarters":
            build_world.push_site(studio, "pompom_meadow")
            print(studio.run(QUARTERS.replace("STILL", "true" if sys.argv[2:] == ["still"] else "false")))
            return
        if sys.argv[1] == "backdrop":
            build_world.push_site(studio, "pompom_meadow")
            print(studio.run("""local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local site = workspace.World.pompom_meadow
local old = site:FindFirstChild("Backdrop") if old then old:Destroy() end
local Kit = require(copy.Kit)
require(copy.pompom_meadow).backdrop({ origin = Vector3.new(0, 0, 0), container = site, warnings = {} })
copy:Destroy() return #site.Backdrop:GetChildren()"""))
            return
        folder = Path(sys.argv[2])
        if sys.argv[1] == "ways":
            write_ways(studio, folder)
            merge_ways(folder)
            return
        if sys.argv[1] == "lay":
            if str(folder) != "-":  # "-": the models are there already
                names = sorted(p.stem for p in folder.glob("ways_*.json"))
                studio.run(STOCK % json.dumps(names))
                for name in names:
                    print(studio.run(mesh_code(folder / f"{name}.json")))
            print(studio.run(LAY % "136, 122, 104"))
            return
        folder.mkdir(parents=True, exist_ok=True)
        studio.run("local c = workspace.CurrentCamera c.CameraType = Enum.CameraType.Scriptable c.CFrame = CFrame.lookAt(Vector3.new(0, 60, 100), Vector3.new(0, 20, 0)) return 1")
        time.sleep(3)
        pictures = []
        for name in sys.argv[3:] or SHOTS:
            if "," in name:
                numbers = [float(n) for n in name.split(",")]
                SHOTS[name] = numbers[:3], numbers[3:]
            eye, to = SHOTS[name]
            path = folder / f"{name.replace(',', '_')}.jpg"
            view = [a + b for a, b in zip(AT, eye)], [a + b for a, b in zip(AT, to)]
            capture(studio, name, *view)  # the first picture only makes Studio load the near ground
            time.sleep(1.5)
            path.write_bytes(capture(studio, name, *view))
            pictures.append(path)
    finally:
        studio.close()
    images = [Image.open(p).convert("RGB") for p in pictures]
    wide = 960
    images = [i.resize((wide, i.height * wide // i.width)) for i in images]
    for page in range(0, len(images), 4):
        some = images[page : page + 4]
        sheet = Image.new("RGB", (wide * min(2, len(some)), some[0].height * ((len(some) + 1) // 2)))
        for n, image in enumerate(some):
            sheet.paste(image, (n % 2 * wide, n // 2 * some[0].height))
        sheet.save(folder / f"sheet{page // 4 + 1}.jpg", quality=88)


if __name__ == "__main__":
    main()
