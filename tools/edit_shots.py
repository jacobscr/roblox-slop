"""Check shots of the big Bubble Meadow from Edit mode, all on one sheet per group. No playtest.

  python tools/edit_shots.py OUT_DIR [A1 A2 ...]
"""

import base64
import sys
from pathlib import Path

from sync import Studio

SHOTS = {  # docs/welt/pompom_meadow_gross.md, chapter 8
    "A1": ([-1.5, 9.5, 91.9], [8, 14, 0]),
    "A2": ([0, 140, 330], [0, 10, -40]),
    "A3": ([190, 60, 120], [0, 20, -60]),
    "A4": ([25, 18, 245], [16, 40, -66]),
    "F1": ([-60, 12, 150], [-138, 24, 233]),
    "F2": ([215, 26, 240], [16, 60, -66]),
    "F3": ([110, 8, 240], [110, 0, 200]),
    "L1": ([108, 8, 20], [222, 14, -25]),
    "L2": ([250, 6, 70], [700, 10, 0]),
    "L3": ([222, 34, -8], [205, 14, -172]),
    "W1": ([14, 9, -120], [-40, 24, -215]),
    "W2": ([-30, 26, -205], [-62, 30, -240]),
    "W3": ([2, 68, -112], [16, 76, -66]),
    "H1": ([-92, 8, 30], [-206, 44, -42]),
    "H2": ([-206, 60, -42], [60, 10, 0]),
    "H3": ([-160, 44, 20], [-190, 36, -10]),
    "G1": ([205, 8, -120], [205, 18, -172]),
    "G2": ([205, 5, -190], [205, 4, -225]),
    "G3": ([200, 42, -196], [120, 10, 0]),
    "Top": ([0, 520, 260], [0, 0, 10]),
}


def capture(studio: Studio, name: str, position: list, target: list, mode: str = "Edit") -> bytes:
    arguments = {
        "studio_id": studio.studio_id,
        "datamodel_type": mode,
        "capture_id": f"shot_{name}",
        "camera_position": position,
        "look_at_position": target,
    }
    result = studio._request("tools/call", {"name": "screen_capture", "arguments": arguments})
    for part in result["content"]:
        if part.get("type") == "image":
            return base64.b64decode(part["data"])
    raise SystemExit(f"no image for {name}: {str(result)[:300]}")


def main() -> None:
    folder, names = Path(sys.argv[1]), sys.argv[2:] or list(SHOTS)
    folder.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        for name in names:
            (folder / f"{name}.jpg").write_bytes(capture(studio, name, *SHOTS[name]))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
