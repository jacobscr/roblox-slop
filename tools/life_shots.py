"""life_shots.py OUT_DIR [1,3,...]: own playtest, one eye-level view per place as leben-N.jpg and a small moving
leben-N.gif from FRAMES pictures. Only looks, changes nothing in the place."""
import io
import sys
import time
from pathlib import Path

from PIL import Image

from server_plan import CLEAN, HELPERS, PROFILE
from shots import EVENT_LIB, Camera
from sync import Studio, push

FRAMES = 8
# name, where the player stands, where they look
VIEWS = [
    ("Spawn", (-4, 7, 69), (6, 8, 30)),
    ("Market", (24, 10, 80), (40, 8, 100)),
    ("Pond", (30, 5, -20), (58, 0, -8)),
    ("Landing field", (-20, 6, -20), (-52, 8, 16)),
    ("Nest", (18, 118, -62), (-20, 80, 60)),
    ("Pinwheel", (-106, 40, 205), (-126, 34, 215)),
    ("Mushroom", (-190, 55, -60), (-170, 50, -80)),
    ("Grotto", (203, -19, -203), (205, -20, -220)),
    ("Robots: marshal and rockets", (-46, 11, 24), (-61, 10, 6)),
    ("Robots: scales at the market", (35, 7, 92), (47, 7, 108)),
    ("Robots: gardener", (20, 5, 56), (28, 4, 67)),
]
STAND = """debug("sky", 300) call("Controllers/GuideController", "skip") debug("set", "tutorial", 6)
go(Vector3.new(%s), 6)
local root = me.Character.HumanoidRootPart
local dir = ((Vector3.new(%s) - root.Position) * Vector3.new(1, 0, 1)).Unit
root.CFrame = CFrame.lookAt(root.Position, root.Position + dir) task.wait(0.5)
local eye = root.Position - dir * 12 + Vector3.new(0, 4.5, 0) + dir:Cross(Vector3.yAxis) * 4
local to = root.Position + dir * 20 + Vector3.new(0, 1, 0)
return string.format("%%f,%%f,%%f,%%f,%%f,%%f", eye.X, eye.Y, eye.Z, to.X, to.Y, to.Z)"""


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    wanted = [int(n) for n in sys.argv[2].split(",")] if len(sys.argv) > 2 else range(1, len(VIEWS) + 1)
    studio = Studio()
    camera = Camera(studio, folder, "leben")
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(9)
        for number in wanted:
            name, at, to = VIEWS[number - 1]
            text = studio.run(EVENT_LIB + STAND % (",".join(map(str, at)), ",".join(map(str, to))), "Client", 60)
            values = [float(value) for value in str(text).split(",")]
            frames, began = [], time.time()
            for index in range(FRAMES):
                camera.shoot("frame", (values[:3], values[3:]))
                raw = (folder / "leben_frame.jpg").read_bytes()
                if index == 0:
                    (folder / f"leben-{number}.jpg").write_bytes(raw)
                picture = Image.open(io.BytesIO(raw)).convert("RGB")
                size = (560, round(560 * picture.height / picture.width))
                frames.append(picture.resize(size, Image.LANCZOS).quantize(96, dither=Image.Dither.NONE))
            gap = (time.time() - began) / FRAMES
            frames[0].save(folder / f"leben-{number}.gif", save_all=True, append_images=frames[1:], duration=350, loop=0)
            print(number, name, f"{gap:.1f} s between frames")
    finally:
        (folder / "leben_frame.jpg").unlink(missing_ok=True)
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
