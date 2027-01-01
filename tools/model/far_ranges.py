"""Lighter versions of the distant mountains and the sea of clouds (backdrop.py), same names, same origin.

  blender -b --factory-startup --python tools/model/far_ranges.py -- IN OUT name:triangles ...
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

LOW = -4.0  # below this the mountains stand in the clouds


def lighter(source, out, goal):
    d = json.loads(source.read_text())
    sea = source.stem == "cloud_sea"
    v, c, n = (np.array(d[k], float) for k in "vcn")
    rows = np.array(d["f"])
    keys = {}
    weld = np.array([keys.setdefault(tuple(p), len(keys)) for p in v.round(2)])
    points = np.array(list(keys))
    faces = weld[rows[:, :3]]
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    m = bpy.data.meshes.new("m")
    m.from_pydata(points.tolist(), [], faces.tolist())
    ob = bpy.data.objects.new("m", m)
    bpy.context.scene.collection.objects.link(ob)
    less = ob.modifiers.new("less", "DECIMATE")
    less.use_collapse_triangulate = True
    edge = np.zeros(len(points), bool)
    group = ob.vertex_groups.new(name="free")
    if sea:  # the next quarter starts at the two straight sides: their points stay
        edge = (np.abs(points[:, 0]) < 0.02) | (np.abs(points[:, 2]) < 0.02)
        weights = np.where(edge, 0.0, 1.0)
    else:  # the foot in the clouds may go first, the crest against the sky last
        weights = np.where(points[:, 1] < LOW, 1.0, np.clip(0.75 - points[:, 1] / 400, 0.3, 1))
    for i, w in enumerate(weights):
        group.add([i], float(w), "REPLACE")
    less.vertex_group, less.vertex_group_factor = "free", 1.0 if sea else 0.5
    low, high = 0.0, 1.0
    for _ in range(14):  # the ratio is only roughly kept with weights
        less.ratio = (low + high) / 2
        done = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        low, high = (less.ratio, high) if len(done.polygons) <= goal else (low, less.ratio)
    less.ratio = low
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    x, y = np.array([p.co for p in done.vertices]), np.array([p.vertices for p in done.polygons])
    if sea:
        now = {tuple(p) for p in x.round(2)}
        print("  border points kept", sum(tuple(p) in now for p in points[edge]), "of", edge.sum(), "new", sum((abs(p[0]) < 0.02 or abs(p[2]) < 0.02) for p in x))
    flat = np.cross(x[y[:, 1]] - x[y[:, 0]], x[y[:, 2]] - x[y[:, 0]])
    size = np.linalg.norm(flat, axis=1)
    y, flat = y[size > 1e-2], (flat / np.maximum(size, 1e-9)[:, None])[size > 1e-2]
    tree = BVHTree.FromPolygons(v.tolist(), rows[:, :3].tolist())

    def near(p):
        q, _, i, _ = tree.find_nearest(Vector(p))
        a, b, e = v[rows[i, :3]]
        w = np.linalg.lstsq(np.stack((b - a, e - a), 1), np.array(q) - a, rcond=None)[0]
        w = np.clip((1 - w.sum(), *w), 0, 1)[:, None]
        return (c[rows[i, :3]] * w).sum(0) / w.sum(), (n[rows[i, 3:]] * w).sum(0)

    if sea:
        both = [near(p) for p in x]
        px, pc, pn, f = x, [b[0] for b in both], np.array([b[1] for b in both]), [[*t, *t] for t in y.tolist()]
    else:
        px = x[y].reshape(-1, 3)
        soft = np.zeros_like(x)
        for i in range(3):
            np.add.at(soft, y[:, i], flat)
        soft /= np.maximum(np.linalg.norm(soft, axis=1), 1e-6)[:, None]
        pn = soft[y].reshape(-1, 3) * 0.35 + np.repeat(flat, 3, 0) * 0.65
        pc = []
        for t in y:  # three looks into the triangle per corner: one colour of rock or green, not the chance of a point
            middle = x[t].mean(0)
            pc += [(near(p + (middle - p) * 0.25)[0] + near(p + (middle - p) * 0.5)[0] + near(p + (middle - p) * 0.75)[0]) / 3 for p in x[t]]
        f = [[3 * i, 3 * i + 1, 3 * i + 2] * 2 for i in range(len(y))]
    pn = pn / np.maximum(np.linalg.norm(pn, axis=1), 1e-9)[:, None]
    d.update(v=px.round(2).tolist(), c=np.clip(pc, 0, 255).round().astype(int).tolist(), n=pn.round(3).tolist(), f=f)
    (out / source.name).write_text(json.dumps(d, separators=(",", ":")))
    print("LIGHT", source.stem, len(rows), "->", len(f), "size", np.ptp(v, 0).round(), np.ptp(px, 0).round())
    bpy.data.objects.remove(ob)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for word in args[2:]:
        name, goal = word.split(":")
        lighter(Path(args[0]) / f"{name}.json", Path(args[1]), int(goal))
