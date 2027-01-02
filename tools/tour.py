"""A walk through the whole meadow at eye height: one picture from evenly spread points on the ways, looking along the way, and every second one to the side.

  python tools/tour.py OUT_DIR [count, default 48] [--seed N] [--play]      after placement.py export; --play: in the running game

OUT_DIR/list.json says where every picture was taken. Meant for a reviewer who has not built anything here.
"""
import json
import sys
import time
from io import BytesIO
from pathlib import Path

import numpy as np

from edit_shots import capture
from PIL import Image, ImageStat

from placement import ways
from server_plan import CLEAN, HELPERS, PROFILE
from shots import EVENT_LIB
from sync import Studio, push

EYES = 5.3


def points(count: int, seed: int) -> list:
    at, along = [], []
    for _, _, way in ways():
        way = np.asarray(way, float)
        for i in range(len(way)):
            step = way[min(i + 3, len(way) - 1)] - way[max(i - 3, 0)]
            if np.linalg.norm(step) > 0.5:
                at.append(way[i])
                along.append(step / np.linalg.norm(step))
    at, along = np.array(at), np.array(along)
    chosen = [int(np.random.default_rng(seed).integers(len(at)))]
    far = np.linalg.norm(at - at[chosen[0]], axis=1)
    while len(chosen) < count:  # always the point farthest from all others, so no corner is left out
        chosen.append(int(far.argmax()))
        far = np.minimum(far, np.linalg.norm(at - at[chosen[-1]], axis=1))
    return [(at[i], along[i]) for i in chosen]


def blank(picture: bytes) -> bool:
    """Studio sometimes stops drawing 3D after hours of work: then only the background is left."""
    return ImageStat.Stat(Image.open(BytesIO(picture)).convert("L").resize((60, 40))).stddev[0] < 8


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    numbers = [int(a) for a in sys.argv[2:] if a.isdigit()]
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
    play = "--play" in sys.argv  # in the running game: real light, robots, butterflies, no interface
    studio, rows = Studio(), []
    mode = "Client" if play else "Edit"
    try:
        if play:
            push(studio, HELPERS, [])
            studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
            studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
            time.sleep(11)
            studio.run(EVENT_LIB + """debug("sky", 300) call("Controllers/GuideController", "skip")
for _, gui in me.PlayerGui:GetChildren() do if gui:IsA("ScreenGui") then gui.Enabled = false end end
for _, part in me.Character:GetDescendants() do if part:IsA("BasePart") or part:IsA("Decal") then part.Transparency = 1 end end return 1""", "Client", 40)
        for n, (at, along) in enumerate(points(numbers[0] if numbers else 48, seed)):
            look = along if n % 2 == 0 else np.array([-along[2], along[1] * 0.3, along[0]]) * (1 if n % 4 == 1 else -1)
            eye = at + [0, EYES, 0]
            target = eye + look * 20 - [0, 2.5, 0]
            name = f"t{n:02d}"
            if play:
                x, y, z = (at - look * 9 + [0, 4, 0]).tolist()
                studio.run(EVENT_LIB + f"go(Vector3.new({x}, {y}, {z}), 0.3) return 1", "Client", 40)
            capture(studio, name, eye.tolist(), target.tolist(), mode)
            time.sleep(0.7)  # far models swap in
            picture = capture(studio, name, eye.tolist(), target.tolist(), mode)
            if blank(picture):
                raise SystemExit(f"{name}: Studio draws no 3D any more. Save, close the place, open it again.")
            (folder / f"{name}.jpg").write_bytes(picture)
            rows.append({"picture": name, "eye": eye.round(1).tolist(), "look": target.round(1).tolist()})
        (folder / "list.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
        print(len(rows), "pictures in", folder)
    finally:
        if play:
            studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
            time.sleep(1)
            print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
