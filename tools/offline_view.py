"""Looks at a place of the map without Studio, out of the last `placement.py export`: real shapes, real ground, plain colours.

  python tools/offline_view.py OUT.jpg eyeX,eyeY,eyeZ toX,toY,toZ [eye to ...] [--near 70] [--add LIST.json]
LIST.json = models that do not stand there yet ({"model", "x", "y", "z", "yaw"}, or "skip": [names with place] to leave out). Needs BLENDER (default: the installed one).
"""
import json
import math
import os
import pickle
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
COLOURS = {"leaves": (.25, .42, .3), "grass": (.3, .5, .32), "timber": (.42, .3, .2), "wood": (.45, .33, .22), "rock": (.36, .38, .42), "stone": (.4, .4, .42), "metal": (.75, .76, .78), "fabric": (.85, .45, .2),
           "glow": (1, .8, .4), "water": (.2, .5, .7), "cap": (.55, .3, .45), "stem": (.6, .55, .5), "paint": (.9, .42, .1)}


def scene(points, near, add):
    import placement as pl
    shapes = pickle.loads((pl.CACHE / "shapes.pkl").read_bytes())
    middle = np.mean(points, axis=0)
    out = []
    skip = [s for s in add if "skip" in s]
    for line in (pl.CACHE / "units.txt").read_text(encoding="utf-8").splitlines():
        kind, mesh, path, size, frame, pivot, uri = line.split(";")
        size, frame = np.array(list(map(float, size.split(",")))), list(map(float, frame.split(",")))
        at, turn = np.array(frame[:3]), np.array(frame[3:]).reshape(3, 3)
        if np.linalg.norm(at - middle) > near + np.linalg.norm(size) / 2:
            continue
        if kind == "box":
            if mesh in ("Walk", "Solid", "Plate", "Pad", "Body") or max(size) > 120:
                continue
            v = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * size
            f = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
            out.append((mesh, v @ turn.T + at, f))
            continue
        if any(re.search(s["skip"], path) and np.linalg.norm(at - np.array([s["x"], at[1], s["z"]])) < s.get("within", 20) for s in skip):
            continue
        number = re.search(r"\d+", uri)
        mesh = pl.MESH_OF.get(number.group() if number else "", mesh)
        if mesh in shapes and not re.search("cloud|far_", mesh):
            v, f = shapes[mesh]
            low, high = v.min(0), v.max(0)
            out.append((mesh, ((v - (low + high) / 2) * (size / np.maximum(high - low, 1e-3))) @ turn.T + at, f))
    ground = pl.Ground()
    for one in add:
        if "model" in one:
            y = one.get("y", None)
            y = float(ground.top(np.array([one["x"]], float), np.array([one["z"]], float))[0]) if y is None else y
            a = math.radians(one.get("yaw", 0))
            turn = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
            for mesh, (v, f) in shapes.items():
                if pl.base(mesh) == one["model"] and not mesh.endswith("_far"):
                    out.append((mesh, v * one.get("scale", 1) @ turn.T + [one["x"], y, one["z"]], f))
    r = int(near + 30)
    xs, zs = np.arange(int(middle[0]) - r, int(middle[0]) + r), np.arange(int(middle[2]) - r, int(middle[2]) + r)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    h = ground.top(gx.ravel().astype(float), gz.ravel().astype(float))
    v = np.stack([gx.ravel(), np.maximum(h, -110), gz.ravel()], 1).astype(float)
    i = np.arange(len(v)).reshape(len(xs), len(zs))
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    f = np.concatenate([np.stack([a, c, b], 1), np.stack([a, d, c], 1)])
    out.append(("ground_grass", v, f[(v[f][:, :, 1] > -109).all(1)]))
    return out


def main():
    arguments = sys.argv[1:]
    near, add = 70.0, []
    for flag in ("--near", "--add"):
        if flag in arguments:
            i = arguments.index(flag)
            value = arguments[i + 1]
            del arguments[i:i + 2]
            if flag == "--near":
                near = float(value)
            else:
                add = json.loads(Path(value).read_text(encoding="utf-8"))
    out, *points = arguments
    points = [list(map(float, p.split(","))) for p in points]
    parts = scene(points, near, add)
    data = Path(out).with_suffix(".npz")
    names = {}
    for n, (name, v, f) in enumerate(parts):
        names[f"v{n}"], names[f"f{n}"] = v.astype(np.float32), f.astype(np.int32)
    colours = [next((c for k, c in COLOURS.items() if name.endswith(k) or k in name.split("_")), (.6, .6, .6)) for name, _, _ in parts]
    np.savez(data, colours=np.array(colours), views=np.array(points).reshape(-1, 2, 3), **names)
    blender = os.environ.get("BLENDER") or next(iter(sorted(Path("C:/Program Files/Blender Foundation").glob("*/blender.exe"), reverse=True)), "blender")
    done = subprocess.run([str(blender), "-b", "--factory-startup", "--python", str(HERE / "model" / "offline_view.py"), "--", str(data), str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(line for line in done.stdout.splitlines() if "Error" in line or "saved" in line.lower())[-800:], done.stderr[-800:])
    data.unlink()


if __name__ == "__main__":
    main()
