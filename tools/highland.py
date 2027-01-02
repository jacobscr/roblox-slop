"""Bubble Meadow at its place (0, 0, 0), see world/pompom_meadow.luau.

  python tools/highland.py build
  python tools/highland.py look B|dusk             light in Edit; the old values are kept, tools/stil.py clear restores them
  python tools/highland.py backdrop                only the far scenery again, after stocking new models
  python tools/highland.py shores                  wet, dark ground along every waterline, after build and all digging
  python tools/highland.py grow                    only trees, bushes and rocks again (models must be in stock)
  python tools/highland.py quarters [still]        only buildings, spots, signs and what lives there again (still: without life)
  python tools/highland.py clear --everything      takes the whole meadow and all stocked models away. NOT before save_place
  python tools/highland.py shots OUT_DIR [names or x,y,z,x,y,z]      also writes sheet.jpg
"""

import json
import sys
import time
from pathlib import Path

from PIL import Image

import build_world
import stil
import terrain_patch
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

CHUNK = 40000


def long_answer(studio: Studio, code: str) -> str:
    """Studio cuts long answers off, so the text is left in attributes and fetched in pieces."""
    size = int(studio.run(code))
    text = "".join(studio.run(f'return "<" .. game.ServerStorage.LongAnswer:GetAttribute("P{n}") .. ">"').strip()[1:-1] for n in range((size + CHUNK - 1) // CHUNK))
    studio.run("game.ServerStorage.LongAnswer:Destroy() return 1")
    assert len(text) == size, (len(text), size)
    return text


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
        studio = Studio()
        try:
            terrain_patch.apply(studio)  # ground shaped after the build: ramps, pads, filled holes
        finally:
            studio.close()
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
