"""Looks at a place of the map without Studio, out of the last `placement.py export`: real shapes, real ground, plain colours.

  python tools/offline_view.py OUT.jpg eyeX,eyeY,eyeZ toX,toY,toZ [eye to ...] [--near 70] [--add LIST.json] [--caves] [--mesh FILE.json,X,Y,Z ...]
--caves = the terrain with everything below ground (the voxels, not only the surface seen from above), and back faces are left out the way Roblox leaves
them out: a skin of rock that is drawn from one side only is a hole from the other. --mesh = a model that is not in stock yet, its json and its place.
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
COLOURS = {"ground": (.44, .36, .29), "leaves": (.25, .42, .3), "grass": (.3, .5, .32), "timber": (.42, .3, .2), "wood": (.45, .33, .22), "rock": (.36, .38, .42), "stone": (.4, .4, .42), "metal": (.75, .76, .78), "fabric": (.85, .45, .2),
           "glow": (1, .8, .4), "water": (.2, .5, .7), "cap": (.55, .3, .45), "stem": (.6, .55, .5), "paint": (.9, .42, .1)}


DOUBLE = re.compile("leaves|fabric|water")  # drawn from both sides, see world/Place.luau and "double" in world/model_ids.json


def voxels(ground, low, high, cell=1.0):
    """The surface of the terrain between two corners, caves included: corners and triangles that look into the air. Surface nets over the same
    trilinear field that Ground.inside reads, so picture and check agree."""
    low, n = np.asarray(low, float), np.ceil((np.asarray(high, float) - np.asarray(low, float)) / cell).astype(int) + 1
    axes = [low[i] + np.arange(n[i]) * cell for i in range(3)]
    d = ground._take(ground.solid, np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)).reshape(n) - ground.ISO  # above 0 in the rock
    total, count = np.zeros((*(n - 1), 3)), np.zeros(n - 1)
    cut = lambda grid, axis, a, b: grid[tuple(slice(a, b) if k == axis else slice(None) for k in range(3))]
    crossed = []
    for axis in range(3):
        a, b = cut(d, axis, 0, -1), cut(d, axis, 1, None)
        hit = (a > 0) != (b > 0)
        crossed.append((hit, a > 0))
        i = np.argwhere(hit)
        t = a[hit] / (a[hit] - b[hit])
        at = i.astype(float)
        at[:, axis] += t
        u, w = [k for k in range(3) if k != axis]
        for du in (0, 1):
            for dw in (0, 1):
                j = i.copy()
                j[:, u] -= du
                j[:, w] -= dw
                ok = ((j >= 0) & (j < n - 1)).all(1)
                np.add.at(total, tuple(j[ok].T), at[ok])
                np.add.at(count, tuple(j[ok].T), 1)
    number = np.full(n - 1, -1)
    used = count > 0
    number[used] = np.arange(used.sum())
    v = low + total[used] / count[used][:, None] * cell
    faces = []
    for axis, (hit, inside) in enumerate(crossed):
        u, w = (axis + 1) % 3, (axis + 2) % 3
        i = np.argwhere(hit)
        i = i[(i[:, u] > 0) & (i[:, w] > 0) & (i[:, u] < n[u] - 1) & (i[:, w] < n[w] - 1)]
        quad = []
        for du, dw in ((1, 1), (0, 1), (0, 0), (1, 0)):
            j = i.copy()
            j[:, u] -= du
            j[:, w] -= dw
            quad.append(number[tuple(j.T)])
        quad = np.stack(quad, 1)
        turn = ~inside[tuple(i.T)]
        quad[turn] = quad[turn][:, ::-1]
        faces += [quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]]
    return v, np.concatenate(faces)


def placed(middle, near, skip=()):
    """Every placed part within `near` studs: mesh, corners in the map, triangles."""
    import placement as pl
    shapes = pickle.loads((pl.CACHE / "shapes.pkl").read_bytes())
    out = []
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
    return out, shapes


def scene(points, near, add, caves=False, extra=()):
    import placement as pl
    middle = np.mean(points, axis=0)
    out, shapes = placed(middle, near, [s for s in add if "skip" in s])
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
    for file, *at in extra:
        data = json.loads(Path(file).read_text(encoding="utf-8"))
        out.append((Path(file).stem, np.array(data["v"], float)[:, :3] + at, np.array([f[:3] for f in data["f"]])))
    if caves:
        r = near * 0.75
        low = np.maximum(middle - r, [-pl.HALF + 2, pl.BOTTOM + 2, -pl.HALF + 2])
        out.append(("ground", *voxels(ground, low, np.minimum(middle + r, [pl.HALF - 2, pl.TOP - 2, pl.HALF - 2]), 1.0 if near <= 100 else 2.0)))
        return [(name, v, np.concatenate([f, f[:, ::-1]]) if DOUBLE.search(name) else f) for name, v, f in out]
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
    near, add, extra = 70.0, [], []
    caves = "--caves" in arguments
    arguments = [a for a in arguments if a != "--caves"]
    while "--mesh" in arguments:
        i = arguments.index("--mesh")
        file, x, y, z = arguments[i + 1].rsplit(",", 3)
        extra.append((file, float(x), float(y), float(z)))
        del arguments[i:i + 2]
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
    parts = scene(points, near, add, caves, extra)
    data = Path(out).with_suffix(".npz")
    names = {}
    for n, (name, v, f) in enumerate(parts):
        names[f"v{n}"], names[f"f{n}"] = v.astype(np.float32), f.astype(np.int32)
    colours = [next((c for k, c in COLOURS.items() if name.endswith(k) or k in name.split("_")), (.6, .6, .6)) for name, _, _ in parts]
    np.savez(data, caves=caves, colours=np.array(colours), views=np.array(points).reshape(-1, 2, 3), **names)
    blender = os.environ.get("BLENDER") or next(iter(sorted(Path("C:/Program Files/Blender Foundation").glob("*/blender.exe"), reverse=True)), "blender")
    done = subprocess.run([str(blender), "-b", "--factory-startup", "--python", str(HERE / "model" / "offline_view.py"), "--", str(data), str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(line for line in done.stdout.splitlines() if "Error" in line or "saved" in line.lower())[-800:], done.stderr[-800:])
    data.unlink()


if __name__ == "__main__":
    main()
