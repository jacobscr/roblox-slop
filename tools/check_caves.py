"""Does one see behind the rock of a cave? docs/STIL.md, "Höhleneingänge". No Studio needed, reads the last `placement.py export`.

  python tools/check_caves.py [glow spore root mole blue falls] [--frames DIR] [--list] [--fine] [--leaks FILE.json]
--frames = cave_*_frames_stone.json that do not stand on the map yet, each at the pivot of its cave. --list prints every place, not only the worst,
--fine looks into other and more directions (2300 instead of 900), --leaks adds the places where the rays slipped through to a file for cave_frames.py.
Exit code 1 when something is found.

Every 4 studs along the way through the cave (the same ways that tools/model/caves.py keeps free) and up its shaft the camera stands low, in the middle,
high and close to both walls and looks into every direction. What a ray meets first is what the player sees; back faces are not drawn. Two mistakes:
  BACK  the ray goes through the back of a rock: a wall that is not there from this side
  GAP   the ray ends on terrain that lies behind a skin of rock: one looks past its edge"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PIVOT = {"glow": (-66, 3, -248), "spore": (-220, 16, -18), "root": (16, -26, -66), "mole": (28, -7, 216), "blue": (244, -49, -20), "falls": (205, -24, -204)}  # world/MeadowCaves.luau, Meadow3Plan.SPOTS
ROCK = re.compile("_(stone|rock|sinter|floor|whole)$|_frames")  # what has to be closed; plants, crates and machines are not looked at


def shown(name, frames=None, edge=34):
    """Everything solid one can see round the way of a cave, and the way itself."""
    import offline_view as view
    import placement as pl
    table = WAYS
    way = np.array(table[name]["way"], float)
    shaft = table[name].get("shaft")
    points = np.concatenate([way, [[shaft[0], shaft[3], shaft[1]], [shaft[0], shaft[4], shaft[1]]]]) if shaft else way
    low, high = points.min(0) - [edge, 14, edge], points.max(0) + [edge, 26, edge]
    middle = (low + high) / 2
    parts, _ = view.placed(middle, np.linalg.norm(high - low) / 2)
    parts = [p for p in parts if ROCK.search(p[0]) and (p[1].max(0) > low).all() and (p[1].min(0) < high).all()]
    parts = [p for p in parts if not (frames and "_frames" in p[0])]
    if frames:
        for file in sorted(Path(frames).glob(f"cave_{name}_frames*.json")):
            data = json.loads(file.read_text(encoding="utf-8"))
            parts.append((file.stem, np.array(data["v"], float)[:, :3] + PIVOT[name], np.array([f[:3] for f in data["f"]])))
    edge_ = [pl.HALF - 2, pl.TOP - 2, pl.HALF - 2]
    terrain = view.voxels(pl.Ground(), np.maximum(low, [-pl.HALF + 2, pl.BOTTOM + 2, -pl.HALF + 2]), np.minimum(high, edge_), 1.0)
    return parts, terrain, way, shaft


# The ways through the caves as the game carves them (x, height of the floor, z) and the shafts (x, z, radius, from, to).
# The five are those of tools/model/caves.py, the sixth is BehindTheFalls in world/Meadow3Plan.luau.
WAYS = {
    "glow": {"way": [(-58, -2.2, -197), (-60, 0, -214), (-68, 3, -240), (-44, 3, -246), (-18, 1, -226), (-8, 0, -206)], "shaft": (-70, -256, 6.5, 5, 56)},
    "spore": {"way": [(-178, 15.4, 36), (-198, 16, 8), (-220, 16, -18), (-240, 17, -9), (-252, 22, -3), (-275, 30, 10)]},
    "root": {"way": [(136, -28.5, -40), (112, -26, -44), (66, -26, -56), (16, -26, -66), (-18, -26, -67), (-84, -19, -62), (-110, -9.2, -60)]},
    "mole": {"way": [(84, -4, 210), (56, -6, 218), (28, -7, 214), (24, -7, 206), (18, -15.5, 190), (16, -16.5, 157)]},
    "blue": {"way": [(206, -48, -54), (226, -48, -44), (244, -49, -20), (256, -46, 0), (266, -28.5, 38)]},
    "falls": {"way": [(205, -24, -170), (205, -24, -178), (205, -24, -206), (184, -24, -210), (140, -10, -222), (100, 5, -234)], "shaft": (223, -200, 6.5, -22, 70)},
}


def blender():
    return os.environ.get("BLENDER") or str(next(iter(sorted(Path("C:/Program Files/Blender Foundation").glob("*/blender.exe"), reverse=True)), "blender"))


def main():
    arguments = sys.argv[1:]
    frames = None
    if "--frames" in arguments:
        i = arguments.index("--frames")
        frames = arguments[i + 1]
        del arguments[i:i + 2]
    leaks = None
    if "--leaks" in arguments:
        i = arguments.index("--leaks")
        leaks = Path(arguments[i + 1])
        del arguments[i:i + 2]
    names = [a for a in arguments if not a.startswith("--")] or list(WAYS)
    import placement as pl
    bad = 0
    for name in names:
        parts, (v, f), way, shaft = shown(name, frames)
        data = pl.CACHE / f"check_caves_{name}.npz"
        np.savez(data, names=np.array([p[0] for p in parts]), way=way, shaft=np.array(shaft or []), tv=v, tf=f, **{f"v{n}": p[1] for n, p in enumerate(parts)}, **{f"f{n}": p[2] for n, p in enumerate(parts)})
        done = subprocess.run([blender(), "-b", "--factory-startup", "--python", str(HERE / "model" / "cave_rays.py"), "--", str(data), name, *[a for a in arguments if a.startswith("--")], *(["--leaks"] if leaks else [])], capture_output=True, text=True, encoding="utf-8", errors="replace")
        lines = [line for line in done.stdout.splitlines() if line.startswith(("CAVE", "  "))]
        print("\n".join(lines) or done.stdout[-1500:] + done.stderr[-1500:])
        bad += not any(line.startswith("CAVE") and line.endswith(" ok") for line in lines)
        data.unlink()
        slipped = Path(f"{data}.leaks")
        if slipped.exists():
            if leaks:
                table = json.loads(leaks.read_text()) if leaks.exists() else {}
                kept = table.setdefault(name, [])
                for x, y, z, *way_ in json.loads(slipped.read_text()):
                    if all((x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2 > 0.3 for a, b, c, *_ in kept):
                        kept.append([round(q, 2) for q in (x, y, z, *way_)])
                leaks.write_text("{\n" + ",\n".join(f' "{n}": {json.dumps(rows)}' for n, rows in table.items()) + "\n}\n", newline="\n")
                print("   leaks noted:", len(kept))
            slipped.unlink()
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
