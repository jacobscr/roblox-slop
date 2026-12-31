"""The new Bubble Meadow on the test stage at (-3000, 0, -3000), see world/meadow_highland.luau.

  python tools/highland.py build
  python tools/highland.py look B|dusk             light in Edit; the old values are kept, tools/stil.py clear restores them
  python tools/highland.py shots OUT_DIR [names or x,y,z,x,y,z]      also writes sheet.jpg
"""

import sys
import time
from pathlib import Path

from PIL import Image

import stil
from edit_shots import capture
from sync import Studio

AT = stil.AT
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


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "build":
        import build_world

        sys.argv = ["build_world.py", "meadow_highland", "full"]
        build_world.main()
        return
    studio = Studio()
    try:
        if sys.argv[1] == "look":
            studio.run(stil.LOOK % sys.argv[2])
            print(studio.run(f"""local copy = game.ServerStorage.StarPalsWorld.Look:Clone() copy.Parent = game.ServerStorage
local Look = require(copy) Look.apply() Look.applyLight("{'dusk' if sys.argv[2] == 'dusk' else 'day'}") copy:Destroy() return "light " .. Look.VERSION"""))
            return
        folder = Path(sys.argv[2])
        folder.mkdir(parents=True, exist_ok=True)
        studio.run("local c = workspace.CurrentCamera c.CameraType = Enum.CameraType.Scriptable c.CFrame = CFrame.lookAt(Vector3.new(-3000, 60, -2900), Vector3.new(-3000, 20, -3000)) return 1")
        time.sleep(3)
        pictures = []
        for name in sys.argv[3:] or SHOTS:
            if "," in name:
                numbers = [float(n) for n in name.split(",")]
                SHOTS[name] = numbers[:3], numbers[3:]
            eye, to = SHOTS[name]
            path = folder / f"{name.replace(',', '_')}.jpg"
            path.write_bytes(capture(studio, name, [a + b for a, b in zip(AT, eye)], [a + b for a, b in zip(AT, to)]))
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
