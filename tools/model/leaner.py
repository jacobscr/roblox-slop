"""Fewer triangles for finished models that stand on the map by the dozen. Keeps silhouette, colours and pivot.

  blender -b --factory-startup --python tools/model/leaner.py -- IN_DIR OUT_DIR name:ratio[:angle] ...

ratio = share of the triangles to keep, angle = edges sharper than this stay hard (default 32, 80 for bark).
"""
import json
import math
import sys
from pathlib import Path

import bpy


def lean(source: Path, target: Path, ratio: float, angle: float) -> None:
    data = json.loads(source.read_text())
    place, verts, colors = {}, [], []
    index = []
    for p, c in zip(data["v"], data["c"]):  # the seams of hard edges are welded first
        key = tuple(round(k, 2) for k in p)
        if key not in place:
            place[key] = len(verts)
            verts.append(p)
            colors.append([0, 0, 0, 0])
        at = place[key]
        index.append(at)
        colors[at] = [a + b for a, b in zip(colors[at], [*c, 1])]
    faces = []
    for f in data["f"]:
        t = [index[i] for i in f[:3]]
        if len(set(t)) == 3:
            faces.append(t)
    mesh = bpy.data.meshes.new(source.stem)
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    paint = mesh.color_attributes.new("paint", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(colors):
        paint.data[i].color = [c[0] / c[3] / 255, c[1] / c[3] / 255, c[2] / c[3] / 255, 1]
    ob = bpy.data.objects.new(source.stem, mesh)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    less = ob.modifiers.new("less", "DECIMATE")
    less.ratio, less.use_collapse_triangulate = ratio, True
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    done.set_sharp_from_angle(angle=math.radians(angle))
    done.calc_loop_triangles()
    paint = done.color_attributes["paint"]
    out = {"name": data["name"], "v": [[round(k, 3) for k in v.co] for v in done.vertices], "c": [[round(max(0, min(1, k)) * 255) for k in paint.data[i].color[:3]] for i in range(len(done.vertices))], "n": [], "f": [], "info": data["info"]}
    normals = {}
    for t in done.loop_triangles:
        n = []
        for loop in t.loops:
            key = tuple(round(k, 2) for k in done.corner_normals[loop].vector)
            if key not in normals:
                normals[key] = len(out["n"])
                out["n"].append(key)
            n.append(normals[key])
        out["f"].append([*t.vertices, *n])
    target.write_text(json.dumps(out, separators=(",", ":")))
    print("LEAN", source.stem, len(data["f"]), "->", len(out["f"]))


args = sys.argv[sys.argv.index("--") + 1 :]
Path(args[1]).mkdir(parents=True, exist_ok=True)
for one in args[2:]:
    name, ratio, *angle = one.split(":")
    lean(Path(args[0]) / f"{name}.json", Path(args[1]) / f"{name}.json", float(ratio), float(angle[0]) if angle else 32)
