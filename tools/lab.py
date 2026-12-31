"""Test stage for landforms and models at (-3000, 0, -3000).

  python tools/lab.py build            builds world/landform_lab.luau
  python tools/lab.py shots OUT_DIR    looks at it (no playtest)
  python tools/lab.py clear            removes stage and terrain; always before save_place
"""

import sys
import time
from pathlib import Path

from edit_shots import capture
from sync import Studio

AT = (-3000, 0, -3000)
SHOTS = {
    "wide": ([-20, 60, 155], [20, 45, -60]),
    "eye1": ([-70, 26, 120], [10, 40, -20]),
    "eye2": ([14, -10, 110], [20, 30, -20]),
    "eye3": ([120, 20, 60], [40, 40, -60]),
    "top": ([0, 330, 150], [0, 0, -10]),
    "close": ([40, 20, -20], [96, 36, -70]),
    "water": ([0, 345, -95], [0, 315, 0]),
    "waterback": ([60, 322, -60], [22, 312, 0]),
    "flora": ([-60, 335, 120], [-60, 308, 200]),
    "flora2": ([110, 335, 120], [110, 308, 200]),
    "town": ([84, 26, 24], [106, 18, 110]),
    "town2": ([60, 20, 108], [110, 20, 102]),
    "town3": ([112, 60, 210], [96, 16, 70]),
    "fall": ([-30, 44, 0], [60, 30, -62]),
    "fallnear": ([18, 14, -30], [62, 26, -64]),
    "rocks": ([0, 330, 0], [0, 303, 90]),
}
CLEAR = """
local world = workspace.World:FindFirstChild("landform_lab") if world then world:Destroy() end
local run = game.ServerStorage:FindFirstChild("StarPalsWorldRun") if run then run:Destroy() end
for y = -48, 240, 96 do
	workspace.Terrain:FillBlock(CFrame.new(-3000, y + 48, -3000), Vector3.new(720, 96, 720), Enum.Material.Air)
	task.wait()
end
return "lab cleared"
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "build":
        import build_world

        sys.argv = ["build_world.py", "landform_lab", "full"]
        build_world.main()
        return
    studio = Studio()
    try:
        if sys.argv[1] == "clear":
            print(studio.run(CLEAR))
            return
        folder = Path(sys.argv[2])
        folder.mkdir(parents=True, exist_ok=True)
        # Terrain gets its fine mesh only around the real camera, and not at once.
        studio.run("local c = workspace.CurrentCamera c.CameraType = Enum.CameraType.Scriptable c.CFrame = CFrame.lookAt(Vector3.new(-3000, 60, -2900), Vector3.new(-3000, 20, -3000)) return 1")
        time.sleep(6)
        for name in sys.argv[3:] or SHOTS:
            eye, to = SHOTS[name]
            place = [a + b for a, b in zip(AT, eye)], [a + b for a, b in zip(AT, to)]
            (folder / f"{name}.jpg").write_bytes(capture(studio, name, *place))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
