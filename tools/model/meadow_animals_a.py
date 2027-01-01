"""Five animals of Bubble Meadow as one skinned mesh each: tuftle, blibbo, wadlo, blumsy, lillop.

  blender -b --factory-startup --python tools/model/meadow_animals_a.py -- OUT_DIR build [species ...]   <species>_skin.json, _glow, world/rigs/<species>.json
  ... -- OUT_DIR look [species ...]                                                                      pictures from the exported files: clay, colour, poses
  ... -- OUT_DIR outline                                                                                 all five as black shapes, 64 px high

Sculpted in Blender axes (Z up, animal looks to -Y, ground z = 0), exported in Roblox axes (Y up, front -Z): (-x, z, y).
`_l` is the animal's own left (+X here, -X in Roblox).
The pictures are made from the exported JSON with linear blend skinning, so they test the file that Studio gets.

ANIMALS[species]: bones (name, parent, joint, what it is for, limbs (a, b, ra, rb) that belong to it), field + paint + detail for the
skin, extras (eyes, lids, blades ...), poses in degrees in Roblox axes: +x nose up / foot forward, +y turn to its left, +z right side up.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree
from mathutils.bvhtree import BVHTree

sys.path.append(str(Path(__file__).parent))
import kit as k
import species as s
from species import blend, both, chain, cone, cut, ell, slope, step, su, turned

A = np.array
ROOT = Path(__file__).resolve().parents[2]
hexa = lambda h: A([int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)])
unit = lambda v: A(v, float) / max(np.linalg.norm(v), 1e-9)


# Mesh parts: dict v, f (triangles), c, n, w (points x bones), lit (False = keep the colour as painted) -----------------------


class Rig:
    def __init__(self, bones):
        self.names = [b[0] for b in bones]
        self.parent = [self.names.index(b[1]) if b[1] else -1 for b in bones]
        self.joint = A([b[2] for b in bones], float)
        self.why = [b[3] for b in bones]
        self.limbs = [b[4] if len(b) > 4 else [] for b in bones]

    def only(self, count, **share):
        w = np.zeros((count, len(self.names)))
        for name, value in share.items():
            w[:, self.names.index(name)] = value
        return w


def soft_normals(v, f):
    n = np.zeros_like(v)
    across = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3):
        np.add.at(n, f[:, i], across)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def part(v, f, c, w, n=None, lit=True):
    tri = A([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1) if len({q[0], q[i], q[i + 1]}) == 3])
    v = A(v, float)
    c = np.broadcast_to(A(c, float), v.shape).copy()
    return {"v": v, "f": tri, "c": c, "w": w, "n": soft_normals(v, tri) if n is None else A(n, float), "lit": lit}


def mirror(p, rig):
    """The other side: x mirrored, faces turned round, _l bones become _r bones."""
    swap = [rig.names.index(n[:-2] + {"_l": "_r", "_r": "_l"}[n[-2:]]) if n[-2:] in ("_l", "_r") else i for i, n in enumerate(rig.names)]
    return {**p, "v": p["v"] * (-1, 1, 1), "n": p["n"] * (-1, 1, 1), "f": p["f"][:, ::-1], "c": p["c"].copy(), "w": p["w"][:, swap]}


def together(parts):
    out, first = {key: [] for key in ("v", "f", "c", "w", "n", "lit")}, 0
    for p in parts:
        for key in ("v", "c", "w", "n"):
            out[key].append(p[key])
        out["f"].append(p["f"] + first)
        out["lit"].append(np.full(len(p["v"]), p["lit"]))
        first += len(p["v"])
    return {key: np.concatenate(value) for key, value in out.items()}


def spread(verts, edges, w, rounds):
    """Lets the bone weights flow over the surface, so that a joint bends over a stretch instead of a line."""
    a, b = np.concatenate([edges, edges[:, ::-1]]).T
    count = np.maximum(np.bincount(a, minlength=len(verts)), 1)
    for _ in range(rounds):
        near = np.stack([np.bincount(a, w[b, i], len(verts)) for i in range(w.shape[1])], axis=1) / count[:, None]
        w = w * 0.35 + near * 0.65
    return w


def skin(rig, field, triangles, paint, region, detail=None, cell=0.045, soft=0.14, even=True):
    """Field -> dense mesh (weights flow here) -> half of it thinned out, more left where `detail` is high -> mirrored -> back onto the field."""
    low, high = s.auto_box(field, *region, 0.1)
    if even:
        low[0] = -(math.floor(max(high[0], -low[0]) / cell) + 0.5) * cell
        high[0] = -low[0]
    verts, quads = s.skin(field, low, high, cell)
    for _ in range(2):
        verts = verts - np.clip(field(verts), -cell, cell)[:, None] * slope(field, verts) * 0.8
    edges = np.unique(np.sort(np.concatenate([quads[:, [i, (i + 1) % 4]] for i in range(4)]), axis=1), axis=0)
    w = np.zeros((len(verts), len(rig.names)))
    far = np.stack([np.min([cone(verts, *limb) for limb in limbs], axis=0) if limbs else np.full(len(verts), 1e9) for limbs in rig.limbs], axis=1)
    w[np.arange(len(verts)), far.argmin(axis=1)] = 1
    w = spread(verts, edges, w, int((soft / cell) ** 2 * 2.3))
    ob = s.mesh_object("Skin", verts, quads)
    if even:
        k._select([ob])
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
        bpy.ops.object.mode_set(mode="OBJECT")
    want = triangles / 2 if even else triangles
    k._select([ob])
    ob.data.calc_loop_triangles()
    m = ob.modifiers.new("Less", "DECIMATE")
    m.ratio = min(want * 5 / len(ob.data.loop_triangles), 1)
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=m.name)
    v, f = remesh(ob, field, detail or (lambda p: np.zeros(len(p))), want, even)
    if even:
        count = np.zeros(len(v), int)
        pairs = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        once, times = np.unique(pairs, axis=0, return_counts=True)
        rim = np.zeros(len(v), bool)
        rim[once[times == 1].ravel()] = True
        rim |= v[:, 0] < 1e-4
        v[rim, 0] = 0
        other = np.where(rim, np.arange(len(v)), len(v) + np.cumsum(~rim) - 1)
        v = np.concatenate([v, v[~rim] * (-1, 1, 1)])
        f = np.concatenate([f, other[f][:, ::-1]])
    for _ in range(3):
        push = np.clip(field(v), -cell, cell)[:, None] * slope(field, v) * 0.8
        if even:
            push[np.abs(v[:, 0]) < 1e-6, 0] = 0
        v = v - push
    f = relax(v, f)
    n = slope(field, v, cell * 0.5)
    tree = kdtree.KDTree(len(verts))
    for i, q in enumerate(verts):
        tree.insert(q, i)
    tree.balance()
    weights = np.zeros((len(v), len(rig.names)))
    for i, q in enumerate(v):
        for _, j, d in tree.find_n(q, 4):
            weights[i] += w[j] / (d + 0.01)
    weights /= weights.sum(axis=1, keepdims=True)
    bpy.data.objects.remove(ob)
    return {"v": v, "f": f, "c": np.clip(paint(v, n), 0, 1), "n": n, "w": weights, "lit": True}


def remesh(ob, field, detail, want, even, rounds=14):
    """Even triangles whose size follows `detail` (0 = coarse, 1 = a third of that): split, collapse, flip, slide along the skin."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    fix = 1.0
    for turn in range(rounds):
        fix *= max(min((len(bm.faces) / want) ** 0.4, 1.15), 0.87) if turn > 4 else 1
        spots, areas = A([q.calc_center_median()[:] for q in bm.faces]), A([q.calc_area() for q in bm.faces])
        base = math.sqrt((areas / (0.433 * (1 - 0.72 * np.clip(detail(spots), 0, 1)) ** 2)).sum() / want) * fix

        def sizes():
            bm.verts.ensure_lookup_table()
            bm.verts.index_update()
            return base * (1 - 0.72 * np.clip(detail(A([q.co[:] for q in bm.verts])), 0, 1))

        size = sizes()
        long = [e for e in bm.edges if e.calc_length() > 1.4 * min(size[e.verts[0].index], size[e.verts[1].index])]
        if turn < rounds - 1 and long:
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
            bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 3])
        for _ in range(5):
            size = sizes()
            rim = {q for e in bm.edges if e.is_boundary for q in e.verts}
            used, merge = set(), {}
            for e in sorted(bm.edges, key=lambda e: e.calc_length()):
                p, q = e.verts
                if e.calc_length() > 0.72 * min(size[p.index], size[q.index]) or p in used or q in used:
                    continue
                if p in rim and q in rim and not e.is_boundary:
                    continue
                around = [{o.other_vert(x) for o in x.link_edges} for x in (p, q)]
                if len(around[0] & around[1]) != len(e.link_faces) or (around[0] | around[1]) & used:
                    continue
                if q in rim and p not in rim:
                    p, q = q, p
                if (p in rim) == (q in rim):
                    p.co = (p.co + q.co) / 2
                merge[q] = p
                used |= {p, q} | around[0] | around[1]
            if not merge:
                break
            bmesh.ops.weld_verts(bm, targetmap=merge)
        bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 3])
        bmesh.ops.beautify_fill(bm, faces=bm.faces, edges=[e for e in bm.edges if not e.is_boundary], method="ANGLE")
        rim = {q for e in bm.edges if e.is_boundary for q in e.verts}
        bm.verts.ensure_lookup_table()
        for _ in range(2):
            goal = [(q.co * 0.6 + sum((e.other_vert(q).co for e in q.link_edges if q not in rim or e.is_boundary), Vector()) / max(sum(1 for e in q.link_edges if q not in rim or e.is_boundary), 1) * 0.4) for q in bm.verts]
            p = A([q[:] for q in goal])
            for _ in range(2):
                p = p - np.clip(field(p), -0.1, 0.1)[:, None] * slope(field, p) * 0.9
            for q, at in zip(bm.verts, p):
                q.co = (0 if even and q in rim else at[0], at[1], at[2])
    bm.verts.index_update()
    print("REMESH", len(bm.faces), "wanted", int(want), "base", round(base, 3))
    v, f = A([q.co[:] for q in bm.verts]), A([[q.index for q in face.verts] for face in bm.faces])
    bm.free()
    return v, f


def relax(v, f):
    """Drops empty triangles that the thinning may leave behind."""
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    return f[area > 1e-7]


# Building blocks -------------------------------------------------------------------------------------------------------------


def eye(rig, bone, at, r, out, iris, pupil=(24, 24), wide=50, sides=10, up=(0, 0, 1), rim=(0.07, 0.06, 0.07), glint=True):
    """A real eye: dark rim, iris that is darker under the lid and lighter below, matt pupil, one small light."""
    out = unit(out)
    right = unit(np.cross(up, out))
    top = np.cross(out, right)
    iris = A(iris, float)
    rings = [(pupil[0], pupil[1], 0), (pupil[0] + 1.2, pupil[1] + 1.2, 1), (wide, wide, 2), (wide + 7, wide + 7, 3), (100, 100, 3)]
    v, c, f = [A(at) + out * r], [rim], []
    for ring, (a, b, kind) in enumerate(rings):
        for i in range(sides):
            t = i / sides * math.tau
            angle = math.radians(1 / math.hypot(math.cos(t) / a, math.sin(t) / b))
            v.append(A(at) + r * (out * math.cos(angle) + (right * math.cos(t) + top * math.sin(t)) * math.sin(angle)))
            light = 0.62 - 0.38 * math.sin(t)
            c.append({0: A(rim), 1: iris * (0.55 + 0.4 * light), 2: iris * (0.5 + 0.75 * light), 3: A(rim) * 1.3}[kind])
            j = (i + 1) % sides
            f.append((0, 1 + i, 1 + j) if ring == 0 else (1 + (ring - 1) * sides + i, 1 + ring * sides + i, 1 + ring * sides + j, 1 + (ring - 1) * sides + j))
    n = [unit(q - A(at)) for q in v]
    parts = [part(v, f, np.clip(c, 0, 1), rig.only(len(v), **{bone: 1}), n, lit=False)]
    if glint:
        way = unit(out + top * 0.42 - right * 0.24 * np.sign(at[0] or 1))
        x, y = unit(np.cross(top, way)), unit(np.cross(way, np.cross(top, way)))
        g = [A(at) + unit(way + x * math.cos(a) * 0.13 + y * math.sin(a) * 0.15) * r * 1.008 for a in (i / 5 * math.tau for i in range(5))]
        parts.append(part(g, [(0, 1, 2, 3, 4)], (0.8, 0.83, 0.78), rig.only(5, **{bone: 1}), [way] * 5, lit=False))
    return parts


def visor(rig, bone, at, r, out, start, end, color, edge, up=(0, 0, 1), across=6, rows=3, tilt=0.0, bulge=1.14, reach=86):
    """Eyelid: a piece of a hollow ball from `start` to `end` degrees above the line of sight, with corners at both ends and a thick rim at `start`."""
    out = unit(out)
    right = unit(np.cross(up, out))
    top = np.cross(out, right)
    right, top = right * math.cos(tilt) + top * math.sin(tilt), top * math.cos(tilt) - right * math.sin(tilt)
    v, c, f = [], [], []
    levels = [(start, bulge * 0.965, edge), (start, bulge * 1.02, edge)] + [(start + (end - start) * i / rows, bulge, color) for i in range(1, rows + 1)]
    levels.insert(2, (start + math.copysign(9, end - start), bulge * 1.01, color))
    for angle, size, paint in levels:
        a = math.radians(angle)
        for i in range(across + 1):
            b = math.radians(-reach + 2 * reach * i / across)
            v.append(A(at) + r * size * (right * math.sin(b) + (out * math.cos(a) + top * math.sin(a)) * math.cos(b)))
            c.append(paint)
    for row in range(len(levels) - 1):
        for i in range(across):
            q = (row * (across + 1) + i, row * (across + 1) + i + 1, (row + 1) * (across + 1) + i + 1, (row + 1) * (across + 1) + i)
            f.append(q if end > start else q[::-1])
    p = part(v, f, c, rig.only(len(v), **{bone: 1}))
    if (p["n"][-across // 2] @ (p["v"][-across // 2] - A(at))) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return p


def paddle(rig, share, line, across, widths, thick, color, droop=0.0, ribs=1, face=(0, 0, 1)):
    """Flat form with a soft middle and thin rims (bill, flap, membrane lobe). `across` = direction(s) of the width, one or one per row;
    `color(t, u, top)`: t along, u -1 .. 1 across, top = the side that looks towards `face`; `droop` lets the rims hang; `ribs` = points between middle and rim per side.
    `share` = {bone: weight} or function t -> dict."""
    line, across = A(line, float), np.broadcast_to(A(across, float), A(line).shape)
    n, ahead = len(line), np.gradient(A(line, float), axis=0)
    us = [i / ribs for i in range(-ribs, ribs + 1)]
    v, c, w, f = [], [], [], []
    for i in range(n):
        t = i / (n - 1)
        fore = unit(ahead[i])
        side = unit(across[i] - fore * (across[i] @ fore))
        up = np.cross(side, fore)
        up = up * (1 if up @ A(face, float) > 0 else -1)
        ring = [(u, 1) for u in us] + [(u, 0) for u in us[-2:0:-1]]
        for u, top in ring:
            high = thick[i] * (1 - abs(u) ** 2) * (1 if top else -1)
            v.append(line[i] + side * u * widths[i] + up * (high - droop * abs(u) ** 1.5 * widths[i]))
            c.append(color(t, u, top))
            w.append(rig.only(1, **(share(t) if callable(share) else share))[0])
    m = len(ring)
    for i in range(n - 1):
        for a in range(m):
            b = (a + 1) % m
            f.append((i * m + a, i * m + m + a, i * m + m + b, i * m + b))
    f.append(tuple(range((n - 1) * m, n * m))[::-1])
    p = part(v, f, np.clip(c, 0, 1), A(w))
    k0 = m + len(us) // 2
    if p["n"][k0] @ (p["v"][k0] - line[1]) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return p


def seam(rig, points, wide, color, lift=0.014):
    """Thin dark line that lies on the skin, such as the closed mouth; moves with the skin below it."""
    line = A(k.curve([tuple(p) for p in points], 3))
    v, w, normals = [], [], []
    for i, q in enumerate(line):
        ahead = Vector(line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)])
        near, normal, face, _ = rig.skin.find_nearest(Vector(q))
        up = ahead.cross(normal).normalized()
        half = wide * (1 - abs(2 * i / (len(line) - 1) - 1) ** 3 * 0.75)
        for s_ in (-1, 1):
            at, normal, face, _ = rig.skin.find_nearest(near + up * half * s_)
            v.append(A(at) + A(normal) * lift)
            normals.append(A(normal))
            corners = rig.body["f"][face]
            far = 1 / (np.linalg.norm(rig.body["v"][corners] - A(at), axis=1) + 1e-3) ** 2
            w.append((rig.body["w"][corners] * far[:, None]).sum(axis=0) / far.sum())
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)]
    p = part(v, f, color, A(w), normals, lit=False)
    a, b, d = p["v"][p["f"][0]]
    if np.cross(b - a, d - a) @ normals[0] < 0:
        p["f"] = p["f"][:, ::-1]
    return p


def patch(rig, bone, start, way, across, long, wide, color, lift=0.008, dome=0.0, corners=6):
    """Small leaf-shaped scale that lies on the finished skin: nostril slit (dark, flat) or toenail (`dome` studs thick)."""
    way = Vector(way).normalized()
    at, n = None, None
    here = Vector(start)
    while True:  # last surface on the way out
        found, normal, _, _ = rig.skin.ray_cast(here, way)
        if found is None:
            break
        at, n, here = found, normal, found + way * 1e-3
        if n.dot(way) > 0:
            break
    if at is None:
        raise RuntimeError("no skin that way")
    n = A(n)
    x = unit(A(across, float) - n * (A(across, float) @ n))
    y = np.cross(n, x)
    v = []
    for i in range(corners):
        a = i / corners * math.tau
        near, normal, _, _ = rig.skin.find_nearest(Vector(A(at) + x * math.cos(a) * long + y * math.sin(a) * wide * (1 if math.sin(a) > 0 else 0.75)))
        v.append(A(near) + unit(A(normal) + n) * lift)
    w = rig.only(corners + bool(dome), **{bone: 1})
    if dome:
        return part(v + [A(at) + n * (dome + lift)], [(i, (i + 1) % corners, corners) for i in range(corners)], color, w, lit=False)
    return part(v, [tuple(range(corners))], color, w, [n] * corners, lit=False)


def blink(at, out, degrees, up=(0, 0, 1), tilt=0.0):
    """Turn of the lid bone that closes the eye, as Roblox angles (CFrame.Angles order)."""
    out = unit(out)
    right = unit(np.cross(up, out))
    top = np.cross(out, right)
    right = right * math.cos(tilt) + top * math.sin(tilt)
    m = A(Matrix.Rotation(math.radians(degrees), 3, Vector(right)))
    return angles(TURN @ m @ TURN.T)


TURN = A([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)  # Blender -> Roblox


def angles(m):
    """Roblox CFrame:ToEulerAnglesXYZ in degrees."""
    y = math.asin(max(min(m[0][2], 1), -1))
    return [round(math.degrees(a), 1) for a in (math.atan2(-m[1][2], m[2][2]), y, math.atan2(-m[0][1], m[0][0]))]


def turning(r):
    x, y, z = (math.radians(a) for a in r)
    X = A([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Y = A([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Z = A([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return X @ Y @ Z


def comb(field, start, heading, length, lift, fall=0.5, sway=(0, 0, 0), rows=4):
    """Path of a bristle that is combed over the body: starts in `heading`, sinks with its weight, keeps `lift` (list along the way) from the skin."""
    p, way = A(start, float), unit(heading)
    line, ups = [], []
    for i in range(rows * 4 + 1):
        t = i / (rows * 4)
        n = slope(field, p[None])[0]
        p = p + n * (np.interp(t, np.linspace(0, 1, len(lift)), lift) - field(p[None])[0]) * (0.9 if t < 0.7 else 0.55)
        if i % 4 == 0:
            line.append(p)
            ups.append(n)
        way = unit(way + A((0, 0, -fall * 0.25)) + A(sway) * 0.25)
        way = unit(way - n * (way @ n) * (0.95 if t < 0.7 else 0.6))
        p = p + way * length / (rows * 4)
        p[2] = max(p[2], 0.1)
    return A(line), A(ups)


def tongue(rig, share, line, ups, widths, keel, color):
    """Broad bristle or strap: three-edged, flat below, a soft ridge on top, pointed end. `color` = function of t (0 root .. 1 tip)."""
    n = len(line)
    ahead = np.gradient(line, axis=0)
    v, c, f = [], [], []
    for i in range(n):
        t = i / (n - 1)
        fore = unit(ahead[i])
        side = unit(np.cross(fore, ups[i]))
        up = np.cross(side, fore)
        w = np.interp(t, np.linspace(0, 1, len(widths)), widths)
        if i == n - 1:
            v.append(line[i])
            c.append(color(t))
        else:
            v += [line[i] - side * w, line[i] + side * w, line[i] + up * keel * w]
            c += [color(t) * 0.86, color(t) * 0.9, color(t) * 1.05]
    for i in range(n - 1):
        a = i * 3
        for e, g in ((0, 1), (1, 2), (2, 0)):
            f.append((a + e, a + 3 + e, a + 3 + g, a + g) if i < n - 2 else (a + e, a + 3, a + g))
    return part(v, f, np.clip(c, 0, 1), rig.only(len(v), **share))


# Tuftle ----------------------------------------------------------------------------------------------------------------------
# A wombat that wears a tussock: deep barrel, blunt snout with a wide plucking lip, long flat bristles parted on the spine.

T = {"bristle": hexa("6B7A3C"), "tip": hexa("A8AE62"), "skin": hexa("5B4936"), "lip": hexa("C08A97"), "deep": hexa("3B4426")}
T_EYE, T_OUT, T_R = (0.292, -1.02, 0.93), (0.8, -0.59, 0.12), 0.125


def tuftle_field(p):
    q = both(p)
    trunk = su(0.35, ell(p, (0, 0.4, 0.86), (0.7, 0.78, 0.62)), ell(p, (0, -0.25, 0.84), (0.6, 0.56, 0.56)))
    head = su(0.2, ell(p, (0, -0.88, 0.82), (0.42, 0.42, 0.37)), ell(p, (0, -1.13, 0.7), (0.29, 0.3, 0.26)), ell(q, (0.22, -0.98, 0.64), (0.18, 0.22, 0.17)))
    lip = su(0.12, ell(q, (0.13, -1.36, 0.555), (0.23, 0.15, 0.1), (0.75, 0, 0.25)), ell(p, (0, -1.34, 0.6), (0.24, 0.14, 0.11), (0.7, 0, 0)))
    jaw = ell(p, (0, -1.1, 0.45), (0.21, 0.23, 0.085), (0.12, 0, 0))
    head = su(0.09, head, lip)
    head = su(0.025, head, jaw)
    head = su(0.06, head, s.lid(q, T_EYE, T_OUT, T_R * 1.02, 0.035), ell(q, (0.29, -0.99, 1.045), (0.1, 0.13, 0.045), (0.25, 0.5, 0.3)))
    head = cut(0.03, head, ell(q, T_EYE, (0.12,) * 3))
    body = su(0.28, trunk, head)
    for y, x in ((-0.46, 0.36), (0.74, 0.4)):
        leg = su(0.1, cone(q, (x, y, 0.62), (x + 0.03, y - 0.02, 0.2), 0.24, 0.19), ell(q, (x + 0.04, y - 0.07, 0.1), (0.23, 0.28, 0.15)))
        leg = np.maximum(leg, -q[:, 2])
        body = su(0.14, body, leg)
    return body


def tuftle_paint(p, n):
    q = both(p)
    c = blend(T["skin"], T["skin"] * 1.4, step(-p[:, 1], 0.6, 1.25) * step(p[:, 2], 0.5, 0.7) * 0.7)
    c = blend(c, T["deep"], step(p[:, 2], 0.42, 0.72) * step(p[:, 1], -1.0, -0.65))
    c = blend(c, T["skin"] * 0.66, step(-p[:, 2], -0.22, -0.03))
    c = blend(c, T["skin"] * 0.62, step(0.1 - np.linalg.norm((q - A(T_EYE)) * (1, 0.8, 1), axis=1), -0.11, -0.04) * 0.8)
    c = blend(c, T["lip"] * 0.7 + T["skin"] * 0.12, step(-p[:, 1] - (p[:, 2] - 0.56) * 0.9, 1.3, 1.46) * step(n[:, 2], -0.75, -0.35))
    return blend(c, T["skin"] * 0.42, step(-n[:, 2], 0.5, 0.85) * step(-p[:, 1], 1.0, 1.15))


def tuftle_detail(p):
    face = step(-p[:, 1], 0.72, 1.0) * 0.8 + 0.2 * np.maximum(step(0.2 - np.linalg.norm(both(p) - A(T_EYE), axis=1), -0.05, 0.05), step(-p[:, 1], 1.15, 1.3) * step(0.62 - p[:, 2], 0, 0.1))
    legs = step(0.55 - p[:, 2], 0, 0.15) * 0.45 + step(0.28 - p[:, 2], 0, 0.08) * 0.33
    return np.maximum(face, legs)


def tuftle_blades(rig):
    rng = np.random.default_rng(4)
    parts = []

    def blade(x, y, heading, length, width, lift, bone, fall=0.7, keel=0.3, rows=4, dry=0.0, sway=(0, 0, 0)):
        """heading in degrees: 0 forward, 90 to the side, 180 back."""
        a, side = math.radians(heading), 1 if x >= 0 else -1
        start = s.hit(tuftle_field, (0, y, 0.7), (x, 0, 1))
        line, ups = comb(tuftle_field, start, (math.sin(a) * side, -math.cos(a), 0.05), length, lift, fall, sway, rows)
        shade = rng.uniform(0.82, 1.12)
        body, tip = T["bristle"] * (1 - dry) + T["tip"] * dry, T["tip"] * (1 + 0.12 * dry)
        color = lambda t: ((T["deep"] * (1 - step(t, 0.0, 0.4)) + body * step(t, 0.0, 0.4)) * (1 - step(t, 0.45, 1.0)) + tip * step(t, 0.45, 1.0)) * shade
        parts.append(tongue(rig, {bone: 1}, line, ups, A([0.6, 1.0, 0.95, 0.6, 0.0]) * width, keel, color))

    fan = lambda y: float(np.interp(y, (-0.6, -0.2, 0.5, 0.95), (48, 78, 102, 150)))
    for side, end in ((1, "l"), (-1, "r")):
        bone = lambda y: ("mane_" if y < 0.08 else "mat_") + end
        for y in np.linspace(-0.55, 1.0, 8):  # long under layer, the hem of the coat
            y += rng.uniform(-0.04, 0.04)
            blade(side * 0.12, y, fan(y) + rng.uniform(-6, 6), rng.uniform(1.25, 1.7) * (0.84 if y < -0.4 else 1), rng.uniform(0.115, 0.165), (0.0, 0.05, 0.06, 0.08, rng.uniform(0.12, 0.2)), bone(y))
        for y in np.linspace(-0.6, 0.92, 7):  # shorter upper layer, starts at the parting
            y += rng.uniform(-0.08, 0.08)
            blade(side * 0.05, y, fan(y) + rng.uniform(-14, 14), rng.uniform(0.6, 1.05), rng.uniform(0.11, 0.17), (0.0, 0.11, 0.13, rng.uniform(0.18, 0.3)), bone(y), dry=rng.uniform(0, 0.5), rows=3)
    for x, y, heading, length in ((0.02, 0.98, 178, 1.0), (0.1, 1.0, 165, 0.8), (-0.1, 0.94, 170, 0.92)):  # over the rump
        blade(x, y, heading, length, 0.18, (0.0, 0.08, 0.08, 0.1, 0.22), "mat_l" if x > 0 else "mat_r")
    # crest: tufts that got up on the wrong side
    for x, y, out, back, high, wide in ((0.05, -0.5, 0.16, 0.04, 0.24, 0.1), (0.05, -0.28, -0.14, 0.14, 0.34, 0.12), (-0.05, -0.02, -0.24, 0.2, 0.3, 0.13), (0.06, 0.14, 0.16, 0.22, 0.42, 0.12), (-0.03, 0.46, -0.1, 0.3, 0.34, 0.13), (0.06, 0.6, 0.26, 0.34, 0.24, 0.11), (-0.02, 0.84, -0.04, 0.42, 0.2, 0.12)):
        base = A(s.hit(tuftle_field, (0, y, 0.7), (x, 0, 1)))
        line = A([base - (0, 0, 0.06), base + (out * 0.2, back * 0.3, high * 0.55), base + (out * 0.6, back * 0.75, high * 0.92), base + (out, back * 1.35, high * 0.95)])
        parts.append(tongue(rig, {("mane" if y < 0.05 else "mat") + ("_l" if x > 0 else "_r"): 1}, line, A([(out * 0.5, -1, 0.8)] * 4), A([0.8, 1, 0.7, 0]) * wide, 0.4, lambda t: T["bristle"] * (1 - t) + T["tip"] * t))
    # fringe: falls over the brow, thins out to the sides
    for x, y, heading, length, wide in ((0.02, -0.66, 4, 0.5, 0.13), (0.13, -0.64, 22, 0.6, 0.12), (-0.12, -0.62, 16, 0.44, 0.13), (0.24, -0.6, 48, 0.5, 0.12), (-0.25, -0.6, 44, 0.62, 0.12)):
        blade(x, y, heading, length, wide, (0.02, 0.09, 0.08, 0.08, 0.1), "fringe", fall=0.2, rows=3, dry=0.3)
    return parts


def tuftle_extras(rig):
    parts = tuftle_blades(rig)
    skin_color, edge = T["skin"] * 1.25, T["skin"] * 0.6
    one = eye(rig, "head", T_EYE, T_R, T_OUT, hexa("B98A3E"), pupil=(36, 19), wide=54)
    one += [visor(rig, "lid_l", T_EYE, T_R, T_OUT, 31, 140, skin_color, edge), visor(rig, "head", T_EYE, T_R, T_OUT, -33, -115, skin_color, edge, rows=1)]
    one.append(patch(rig, "head", (0, -1.15, 0.72), (0.14, -0.3, 0.1), (0.8, 0.1, 0.35), 0.05, 0.02, T["skin"] * 0.28))
    for foot, x, y in (("f", 0.4, -0.53), ("h", 0.44, 0.67)):
        for dx, ahead in ((-0.13, 0.9), (0.0, 1.0), (0.13, 0.85)):
            one.append(patch(rig, f"foot_{foot}_l", (x + dx * 0.4, y, 0.07), (dx * 1.1, -0.2 * ahead, 0), (1, 0.4 * dx, 0), 0.05, 0.05, T["skin"] * 0.5, 0.004, 0.03, 5))
    return parts + one + [mirror(p, rig) for p in one]


def leg_bones(names, y, x, knee, up_from):
    """Upper and lower bone of a short pillar leg, both sides."""
    out = []
    for end, side in (("l", 1), ("r", -1)):
        out.append((f"leg_{names}_{end}", up_from, (side * x, y, 0.62), "swings the leg from the shoulder" if names == "f" else "swings the leg from the hip", [((side * (x + 0.04), y, 0.54), (side * (x + 0.03), y, 0.4), 0.2, 0.2)]))
        out.append((f"foot_{names}_{end}", f"leg_{names}_{end}", (side * (x + 0.02), y, knee), "bends the lower leg", [((side * (x + 0.03), y, 0.24), (side * (x + 0.04), y - 0.08, 0.08), 0.2, 0.22)]))
    return out


TUFTLE = {
    "height": 1.8, "limit": 2100, "region": ((-1.2, -1.8, -0.1), (1.2, 1.6, 1.8)), "triangles": 860, "soft": 0.1,
    "bones": [
        ("body", None, (0, 0.45, 0.8), "root: barrel and hips; lowers the whole animal", [((0, 0.25, 0.95), (0, 0.8, 0.9), 0.44, 0.42)]),
        ("chest", "body", (0, 0.05, 0.8), "breath and shoulders", [((0, -0.1, 0.95), (0, -0.4, 0.92), 0.42, 0.4)]),
        ("head", "chest", (0, -0.62, 0.82), "looks up out of the coat, grazes", [((0, -0.92, 0.85), (0, -1.1, 0.75), 0.36, 0.3)]),
        ("lip", "head", (0, -1.18, 0.64), "plucking lip, feels its way forward", [((0, -1.38, 0.6), (0, -1.4, 0.6), 0.2, 0.2)]),
        ("jaw", "head", (0, -0.92, 0.55), "chews", [((0, -1.05, 0.47), (0, -1.3, 0.47), 0.1, 0.08)]),
        ("lid_l", "head", T_EYE, "blinks"), ("lid_r", "head", (-T_EYE[0], *T_EYE[1:]), "blinks"),
        ("fringe", "head", (0, -0.72, 1.18), "bristles over the brow"),
        ("mane_l", "chest", (0.04, -0.3, 1.32), "bristle mat on the shoulders, hinge on the spine"), ("mane_r", "chest", (-0.04, -0.3, 1.32), "bristle mat on the shoulders"),
        ("mat_l", "body", (0.04, 0.5, 1.42), "bristle mat on the flank, hinge on the spine"), ("mat_r", "body", (-0.04, 0.5, 1.42), "bristle mat on the flank"),
        *leg_bones("f", -0.5, 0.36, 0.33, "chest"), *leg_bones("h", 0.72, 0.4, 0.33, "body"),
    ],
    "field": tuftle_field, "paint": tuftle_paint, "detail": tuftle_detail, "extras": tuftle_extras,
    "sink": {"shy": 0.05}, "floats": ("mat_", "mane_", "fringe"),
    "blink": {"lid_l": blink(T_EYE, T_OUT, 67), "lid_r": blink((-T_EYE[0], *T_EYE[1:]), (-T_OUT[0], *T_OUT[1:]), 67)},
    "poses": {
        "rest": {"head": [-6, 0, 0]},
        "curious": {"chest": [5, 0, 0], "head": [16, 10, 4], "lip": [16, 6, 0], "fringe": [24, 0, 0], "mane_l": [0, 0, -7], "mane_r": [0, 0, 7], "leg_f_l": [-6, 0, 0]},
        "shy": {"body": [0, 0, 0], "head": [-14, 0, 0], "lip": [-10, 0, 0], "fringe": [-26, 0, 0], "lid_l": blink(T_EYE, T_OUT, 32), "lid_r": blink((-T_EYE[0], *T_EYE[1:]), (-T_OUT[0], *T_OUT[1:]), 32),
                "mane_l": [0, 0, -14], "mane_r": [0, 0, 14], "mat_l": [0, 0, -16], "mat_r": [0, 0, 16],
                "leg_f_l": [-62, 0, -8], "foot_f_l": [-16, 0, 0], "leg_f_r": [-62, 0, 8], "foot_f_r": [-16, 0, 0], "leg_h_l": [66, 0, -10], "foot_h_l": [8, 0, 0], "leg_h_r": [66, 0, 10], "foot_h_r": [8, 0, 0]},
        "step": {"body": [0, 0, 2], "head": [-9, 4, 0], "leg_f_l": [28, 0, 0], "foot_f_l": [-16, 0, 0], "leg_h_r": [26, 0, 0], "foot_h_r": [-16, 0, 0], "leg_f_r": [-24, 0, 0], "foot_f_r": [-4, 0, 0], "leg_h_l": [-24, 0, 0], "foot_h_l": [-4, 0, 0],
                 "mat_l": [0, 0, 4], "mat_r": [0, 0, 5]},
    },
}

# Blibbo ----------------------------------------------------------------------------------------------------------------------
# A leaning drop on two folded jumping legs, no arms, eyes on humps, a throat bladder that shows its mood.

B = {"back": hexa("3E7A6E"), "belly": hexa("C6CFA6"), "spot": hexa("25493F"), "sac": hexa("5CCFC4")}
B_EYE, B_OUT, B_R = (0.225, -0.33, 1.44), (0.78, -0.6, 0.12), 0.142
B_SAC, B_SIZE = A((0, -0.6, 0.755)), A((0.37, 0.35, 0.325))
B_TOES = ((0.2, -0.36), (0.42, -0.5), (0.63, -0.33))


B_TILT = -0.3  # the inner corner of the lids sits higher: gentle instead of grim


def polygon(p, corners):
    """Distance to a flat outline (list of x, y), seen from above."""
    d, inside = np.full(len(p), 1e9), np.zeros(len(p), bool)
    for a, b in zip(corners, [*corners[1:], corners[0]]):
        a, b = A(a, float), A(b, float)
        e, w = b - a, p[:, :2] - a
        t = np.clip(w @ e / max(e @ e, 1e-9), 0, 1)
        d = np.minimum(d, np.linalg.norm(w - t[:, None] * e, axis=1))
        crosses = ((a[1] <= p[:, 1]) != (b[1] <= p[:, 1])) & (w[:, 0] < e[0] * w[:, 1] / (e[1] if abs(e[1]) > 1e-9 else 1e-9))
        inside ^= crosses
    return np.where(inside, -d, d)


def web(p, corners, height, thick):
    """Skin between toes: a flat outline with a rounded rim; `height` = z of its middle (number or array)."""
    flat_d = polygon(p, corners) + thick
    up = np.abs(p[:, 2] - height)
    return np.hypot(np.maximum(flat_d, 0), up) + np.minimum(flat_d, 0) * 0 - thick


def blibbo_field(p):
    q = both(p)
    body = su(0.22, ell(p, (0, 0.14, 0.82), (0.37, 0.37, 0.56), (0.55, 0, 0)), ell(p, (0, 0.36, 0.56), (0.32, 0.32, 0.27)))
    head = su(0.16, ell(p, (0, -0.24, 1.24), (0.38, 0.36, 0.22)), ell(p, (0, -0.42, 1.21), (0.34, 0.28, 0.125)))
    head = su(0.08, head, ell(q, (0.195, -0.24, 1.425), (0.175, 0.21, 0.172)))
    body = su(0.16, body, head)
    body = su(0.12, body, chain(p, ((0, 0.5, 0.5, 0.2), (0, 0.74, 0.38, 0.14), (0, 0.96, 0.33, 0.085)), 4))
    body = cut(0.02, body, ell(q, A(B_EYE) + unit(B_OUT) * 0.075, (0.128,) * 3))
    body = su(0.07, body, ell(p, B_SAC, B_SIZE))
    thigh = chain(q, ((0.24, 0.34, 0.62, 0.21), (0.42, 0.12, 0.62, 0.2), (0.5, -0.1, 0.6, 0.13)), 3)
    shank = chain(q, ((0.5, -0.1, 0.59, 0.12), (0.5, 0.14, 0.38, 0.12), (0.46, 0.4, 0.2, 0.108)), 3)
    foot = chain(q, ((0.46, 0.4, 0.185, 0.11), (0.45, 0.2, 0.09, 0.075), (0.43, -0.05, 0.065, 0.075)), 3)
    for x, y in B_TOES:
        foot = su(0.05, foot, cone(q, (0.44, -0.02, 0.06), (x, y, 0.045), 0.055, 0.04), ell(q, (x, y - 0.02, 0.05), (0.066, 0.075, 0.05)))
    foot = su(0.03, foot, web(q, ((0.4, 0.05), (0.24, -0.24), (0.31, -0.24), (0.4, -0.33), (0.48, -0.32), (0.54, -0.22), (0.6, -0.22), (0.48, 0.05)), 0.045, 0.028))
    leg = su(0.05, su(0.1, thigh, shank), foot)
    return np.maximum(su(0.1, body, leg), -p[:, 2])


def blibbo_paint(p, n):
    q = both(p)
    c = blend(B["back"] * 0.86, B["back"] * 1.02, step(p[:, 2], 0.5, 1.5))
    front = step(-n[:, 1] - 0.5 * n[:, 2], 0.1, 0.6) * step(0.5 - q[:, 0], 0.05, 0.2) * step(1.16 - p[:, 2], 0, 0.05)
    c = blend(c, B["belly"], front)
    blot = np.zeros(len(p))
    for at, size in (((0.1, 0.35, 1.25), 0.13), ((-0.17, 0.28, 1.05), 0.14), ((0.2, 0.5, 0.95), 0.12), ((-0.08, 0.6, 0.82), 0.12), ((0.05, -0.02, 1.48), 0.09), ((0.55, 0.0, 0.72), 0.12), ((-0.5, 0.12, 0.76), 0.13), ((-0.52, 0.2, 0.42), 0.08), ((0.5, 0.18, 0.42), 0.08), ((0.02, 0.8, 0.44), 0.09), ((0.3, 0.02, 1.16), 0.1), ((-0.32, 0.05, 1.2), 0.08), ((0.33, 0.36, 0.7), 0.1), ((-0.3, 0.42, 0.66), 0.11)):
        blot = np.maximum(blot, step(size - np.linalg.norm(p - A(at), axis=1), -0.05, 0.05))
    c = blend(c, B["spot"], blot)
    sac = step(0.05 - (np.linalg.norm((p - B_SAC) / B_SIZE, axis=1) - 1) * 0.3, 0.0, 0.05) * step(-n[:, 1] - n[:, 2] * 0.4, -0.35, 0.05)
    c = blend(c, blend(B["sac"] * 0.6, B["sac"] * 0.9, step(np.linalg.norm(p[:, [0, 2]] - A((0, 0.78)), axis=1), 0.36, 0.05)), sac)
    toes = step(0.11 - p[:, 2], 0, 0.05) * step(0.1 - p[:, 1], 0, 0.3)
    return blend(c, B["belly"] * 0.8, toes * 0.55)


def blibbo_detail(p):
    q = both(p)
    eye = step(0.24 - np.linalg.norm(q - A(B_EYE), axis=1), 0, 0.08)
    mouth = step(0.09 - np.abs(p[:, 2] - 1.12), 0, 0.05) * step(-p[:, 1], 0.2, 0.4) * 0.8
    foot = step(0.16 - p[:, 2], 0, 0.05)
    leg = np.maximum(step(q[:, 0], 0.38, 0.46) * step(0.75 - p[:, 2], 0, 0.1) * 0.6, step(p[:, 1], 0.62, 0.8) * 0.55)
    sac = step(0.46 - np.linalg.norm(p - B_SAC, axis=1), 0, 0.1) * 0.5
    return np.max([eye * 0.8, mouth * 0.75, foot, leg, sac, np.full(len(p), 0.36)], axis=0)


def blibbo_weights(rig, v, n, w):
    """The bladder hangs on five bones: pushing them outwards blows it up evenly, because the squares of a normal add up to 1."""
    away = (v - B_SAC) / B_SIZE
    on = step(1.14 - np.linalg.norm(away, axis=1), 0, 0.12) * step(-v[:, 1], 0.3, 0.44) * step(1.12 - v[:, 2], 0, 0.06)
    d = away / np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-9)
    share = np.zeros_like(w)
    share[:, rig.names.index("sac_front")] = np.maximum(-d[:, 1], 0) ** 2
    share[:, rig.names.index("sac_l")] = np.maximum(d[:, 0], 0) ** 2
    share[:, rig.names.index("sac_r")] = np.maximum(-d[:, 0], 0) ** 2
    share[:, rig.names.index("sac_low")] = np.maximum(-d[:, 2], 0) ** 2
    share[:, rig.names.index("sac")] = 1 - share.sum(axis=1)
    return w * (1 - on[:, None]) + share * on[:, None]


def blibbo_extras(rig):
    skin_color, edge = B["back"] * 1.0, B["spot"] * 0.8
    one = eye(rig, "head", B_EYE, B_R, B_OUT, hexa("A58A3C"), pupil=(36, 24), wide=62)
    one += [visor(rig, "lid_l", B_EYE, B_R, B_OUT, 40, 150, skin_color, edge, tilt=B_TILT), visor(rig, "head", B_EYE, B_R, B_OUT, -40, -120, skin_color, edge, rows=1, tilt=B_TILT)]
    one.append(patch(rig, "head", (0, -0.3, 1.24), (0.16, -0.8, 0.1), (1, 0.3, 0.5), 0.026, 0.013, B["spot"] * 0.5, corners=5))
    parts = one + [mirror(p, rig) for p in one]
    parts.append(seam(rig, ((0.37, -0.2, 1.1), (0.3, -0.5, 1.13), (0.0, -0.7, 1.145), (-0.3, -0.5, 1.13), (-0.37, -0.2, 1.1)), 0.013, B["spot"] * 0.6, lift=0.021))
    for at, way, size, bone in (((0, 0.1, 1.0), (0.3, 1, 0.75), 0.045, "body"), ((0, 0.1, 0.9), (-0.45, 1, 0.5), 0.05, "body"), ((0, 0.2, 0.8), (0.55, 1, 0.3), 0.04, "body"), ((0, 0.2, 0.75), (0.05, 1, 0.25), 0.05, "body"),
                                ((0, 0.0, 1.1), (-0.12, 1, 1.1), 0.042, "body"), ((0, 0.1, 0.95), (0.75, 0.6, 0.4), 0.04, "body"), ((0, 0.1, 1.0), (-0.8, 0.5, 0.55), 0.036, "body")):
        parts.append(patch(rig, bone, at, way, (1, 0.2, 0), size, size, B["back"] * 1.3, 0.0, 0.022, 6))
    return parts


def hind(name, side, x, points, up, why):
    """Bone of a leg from a pair (x, y, z) -> limb, both sides are made by the caller."""
    return (name, up, (side * points[0][0], *points[0][1:]), why, [((side * a[0], *a[1:3]), (side * b[0], *b[1:3]), ra, rb) for a, b, ra, rb in x])


BLIBBO = {
    "height": 1.7, "limit": 2100, "region": ((-1.0, -1.1, -0.1), (1.0, 1.3, 1.8)), "triangles": 1570, "soft": 0.075, "cell": 0.032,
    "bones": [
        ("body", None, (0, 0.34, 0.6), "root: hips and trunk; tips forward in a jump", [((0, 0.36, 0.6), (0, 0.0, 1.02), 0.28, 0.32), ((0, 0.0, 0.8), (0, -0.2, 0.62), 0.28, 0.24)]),
        ("head", "body", (0, -0.02, 1.12), "looks around", [((0, -0.2, 1.3), (0, -0.4, 1.25), 0.3, 0.28)]),
        ("lid_l", "head", B_EYE, "blinks"), ("lid_r", "head", (-B_EYE[0], *B_EYE[1:]), "blinks"),
        ("sac", "body", (0, -0.26, 0.92), "throat bladder, root"),
        ("sac_front", "sac", (0, -0.8, 0.76), "blows the bladder up: move it forward"), ("sac_l", "sac", (0.28, -0.5, 0.82), "move it to the side"), ("sac_r", "sac", (-0.28, -0.5, 0.82), "move it to the side"),
        ("sac_low", "sac", (0, -0.5, 0.56), "move it down"),
        ("tail", "body", (0, 0.6, 0.46), "short prop, balances the jump", [((0, 0.76, 0.35), (0, 0.98, 0.3), 0.1, 0.05)]),
        *[b for end, side in (("l", 1), ("r", -1)) for b in (
            (f"thigh_{end}", "body", (side * 0.26, 0.32, 0.62), "hip", [((side * 0.42, 0.14, 0.6), (side * 0.5, -0.06, 0.6), 0.15, 0.12)]),
            (f"shank_{end}", f"thigh_{end}", (side * 0.5, -0.1, 0.6), "knee", [((side * 0.5, 0.06, 0.45), (side * 0.47, 0.32, 0.26), 0.08, 0.07)]),
            (f"foot_{end}", f"shank_{end}", (side * 0.46, 0.4, 0.19), "ankle", [((side * 0.45, 0.26, 0.1), (side * 0.44, -0.02, 0.06), 0.06, 0.06)]),
            (f"toes_{end}", f"foot_{end}", (side * 0.44, -0.06, 0.06), "toes, roll off last", [((side * x, y, 0.05), (side * 0.44, -0.2, 0.05), 0.05, 0.05) for x, y in B_TOES]))],
    ],
    "field": blibbo_field, "paint": blibbo_paint, "detail": blibbo_detail, "weights": blibbo_weights, "extras": blibbo_extras,
    "blink": {"lid_l": blink(B_EYE, B_OUT, 76, tilt=B_TILT), "lid_r": blink((-B_EYE[0], *B_EYE[1:]), (-B_OUT[0], *B_OUT[1:]), 76, tilt=-B_TILT)},
    "air": {"step": 0.5}, "sink": {},
    "moves": {
        "rest": {"sac_front": [0, 0, 0.05], "sac_l": [0.07, 0, 0], "sac_r": [-0.07, 0, 0], "sac_low": [0, 0.06, 0]},
        "curious": {"sac_front": [0, 0, -0.09], "sac_l": [-0.09, 0, 0], "sac_r": [0.09, 0, 0], "sac_low": [0, -0.06, 0]},
        "shy": {"sac_front": [0, 0.06, 0.34], "sac_l": [0.16, 0.05, 0.06], "sac_r": [-0.16, 0.05, 0.06], "sac_low": [0, 0.34, 0.14]},
        "step": {"sac_front": [0, 0.02, 0.18], "sac_l": [0.12, 0, 0.02], "sac_r": [-0.12, 0, 0.02], "sac_low": [0, 0.16, 0.04]},
    },
    "poses": {
        "rest": {},
        "curious": {"body": [6, 0, 0], "head": [6, 8, 5], "thigh_l": [-6, 0, 0], "thigh_r": [-6, 0, 0], "tail": [-4, 0, 0]},
        "shy": {"body": [-16, 0, 0], "head": [14, 0, 0], "thigh_l": [30, 0, -6], "thigh_r": [30, 0, 6], "shank_l": [-32, 0, 0], "shank_r": [-32, 0, 0], "foot_l": [18, 0, 0], "foot_r": [18, 0, 0], "tail": [-16, 0, 0],
                "lid_l": blink(B_EYE, B_OUT, 32, tilt=B_TILT), "lid_r": blink((-B_EYE[0], *B_EYE[1:]), (-B_OUT[0], *B_OUT[1:]), 32, tilt=-B_TILT)},
        "step": {"body": [-26, 0, 0], "head": [20, 0, 0], "sac": [9, 0, 0], "thigh_l": [-78, 0, 0], "thigh_r": [-70, 0, 0], "shank_l": [66, 0, 0], "shank_r": [58, 0, 0], "foot_l": [-62, 0, 0], "foot_r": [-54, 0, 0], "toes_l": [-22, 0, 0], "toes_r": [-16, 0, 0], "tail": [-22, 0, 0]},
    },
}


# Wadlo -----------------------------------------------------------------------------------------------------------------------
# A wader: boat-shaped trunk, spoon bill, stiff skin flaps instead of wings, webbed feet that are too big for it.

W = {"back": hexa("4A6678"), "belly": hexa("D6CBAC"), "cap": hexa("2C3D49"), "foot": hexa("DE8A3A")}
W_EYE, W_OUT, W_R = (0.152, -0.56, 1.535), (0.84, -0.52, 0.1), 0.108
W_BILL = ((-0.6, 1.47, 0.12, 0.09), (-0.78, 1.42, 0.085, 0.06), (-0.98, 1.365, 0.085, 0.045), (-1.14, 1.33, 0.2, 0.042), (-1.28, 1.315, 0.25, 0.038), (-1.41, 1.325, 0.15, 0.03))
W_FOOT = ((0.2, 0.1), (0.08, -0.38), (0.15, -0.5), (0.22, -0.46), (0.3, -0.6), (0.42, -0.57), (0.48, -0.42), (0.6, -0.42), (0.6, -0.3), (0.34, 0.1))


def wadlo_field(p):
    q = both(p)
    body = su(0.25, ell(p, (0, 0.18, 0.98), (0.4, 0.62, 0.34), (-0.1, 0, 0)), ell(p, (0, -0.16, 0.98), (0.34, 0.36, 0.33)))
    body = su(0.18, body, chain(p, ((0, -0.24, 1.08, 0.27), (0, -0.36, 1.28, 0.185), (0, -0.44, 1.46, 0.17)), 4))
    head = su(0.1, ell(p, (0, -0.48, 1.54), (0.225, 0.265, 0.215)), ell(p, (0, -0.64, 1.48), (0.13, 0.16, 0.115)))
    body = su(0.1, body, head)
    body = su(0.14, body, cone(p, (0, 0.66, 1.03), (0, 0.88, 1.12), 0.13, 0.05))
    leg = su(0.09, chain(q, ((0.2, 0.22, 0.78, 0.17), (0.24, 0.12, 0.6, 0.12), (0.25, 0.1, 0.5, 0.075)), 3), chain(q, ((0.25, 0.1, 0.49, 0.084), (0.265, 0.19, 0.3, 0.072), (0.28, 0.23, 0.12, 0.08)), 3))
    g = (q - A((0.28, 0.24, 0))) / 1.16 + A((0.26, 0.24, 0))  # the feet are too big on purpose
    foot = web(g, W_FOOT, 0.05 + 0.05 * step(g[:, 1], -0.35, 0.1), 0.032)
    for x, y in ((0.13, -0.46), (0.36, -0.56), (0.58, -0.36)):
        foot = su(0.04, foot, chain(g, ((0.26, 0.16, 0.12, 0.062), (0.26 + (x - 0.26) * 0.5, (y + 0.1) * 0.5, 0.095, 0.05), (x, y, 0.045, 0.042)), 3))
    foot = su(0.04, foot, cone(g, (0.26, 0.2, 0.12), (0.25, 0.36, 0.05), 0.05, 0.032)) * 1.16
    return np.maximum(su(0.08, body, su(0.05, leg, foot)), -p[:, 2])


def wadlo_paint(p, n):
    q = both(p)
    c = blend(W["back"] * 0.94, W["back"] * 1.04, step(n[:, 2], 0.2, 0.9))
    belly = np.maximum(step(-n[:, 2] + 0.35 * step(-p[:, 1], 0.0, 0.3), -0.1, 0.45) * step(1.3 - p[:, 2], 0, 0.12), step(-n[:, 1], 0.3, 0.7) * step(1.42 - p[:, 2], 0, 0.14) * step(-p[:, 1], 0.1, 0.25))
    c = blend(c, W["belly"], belly * step(p[:, 2], 0.42, 0.58))
    for x, y, size in ((0.1, 0.1, 0.09), (-0.16, 0.24, 0.1), (0.12, 0.42, 0.1), (-0.06, 0.52, 0.08), (-0.2, 0.02, 0.07), (0.24, 0.28, 0.07)):  # rain marks
        c = blend(c, W["cap"], step(size - np.linalg.norm((p[:, :2] - A((x, y))) * (1.3, 0.8), axis=1), -0.04, 0.05) * step(n[:, 2], 0.3, 0.6) * 0.6)
    c = blend(c, W["cap"], np.maximum(step(p[:, 2], 1.55, 1.63) * step(-p[:, 1], 0.2, 0.35) * step(0.72 + p[:, 1], 0, 0.1), step(p[:, 1], 0.72, 0.95)))
    legs = step(0.6 - p[:, 2], 0, 0.1) * step(0.75 - q[:, 0], 0, 0.1)
    c = blend(c, blend(W["foot"] * 0.8, W["foot"], step(-p[:, 1], -0.1, 0.3)), legs)
    toes = np.min([np.linalg.norm(q[:, :2] - A((0.26 + (x - 0.26) * t, 0.16 + (y - 0.16) * t)), axis=1) for x, y in ((0.13, -0.46), (0.36, -0.56), (0.58, -0.36)) for t in (0.4, 0.6, 0.8, 1.0)], axis=0)
    return blend(c, W["foot"] * 0.66, step(0.16 - p[:, 2], 0, 0.04) * step(toes, 0.06, 0.12) * step(-p[:, 1], -0.05, 0.1))


def wadlo_detail(p):
    q = both(p)
    eye = step(0.2 - np.linalg.norm(q - A(W_EYE), axis=1), 0, 0.07)
    bill = step(-p[:, 1], 0.55, 0.7) * 0.8
    foot = step(0.17 - p[:, 2], 0, 0.05)
    leg = step(0.62 - p[:, 2], 0, 0.1) * 0.9
    thin = step(p[:, 1], 0.7, 0.9) * 0.3
    return np.max([eye * 0.85, bill, foot, leg, thin, step(p[:, 2], 1.2, 1.35) * 0.45, np.full(len(p), 0.1)], axis=0)


def wadlo_extras(rig):
    skin_color, edge = W["cap"] * 1.5, W["cap"] * 0.7
    one = eye(rig, "head", W_EYE, W_R, W_OUT, hexa("86A694"), pupil=(35, 35), wide=58)
    one += [visor(rig, "lid_l", W_EYE, W_R, W_OUT, 38, 150, skin_color, edge, tilt=-0.15), visor(rig, "head", W_EYE, W_R, W_OUT, -37, -120, W["back"] * 1.1, edge, rows=1)]
    for x, y in ((0.045, -0.76),):  # nostril slit on the bill
        v = [(x + dx, y + dy, 1.505 - (y + dy + 0.76) * -0.28 - abs(dx + 0.01) * 0.3) for dx, dy in ((0, 0.04), (0.012, 0.0), (0.004, -0.045), (-0.01, 0.0))]
        one.append(part(v, [(3, 2, 1, 0)], W["cap"] * 0.4, rig.only(4, head=1), [(0, 0, 1)] * 4, lit=False))
    orange, dark = W["foot"], W["cap"]
    line = A([(0, y, z) for y, z, _, _ in W_BILL])
    wide = [w for _, _, w, _ in W_BILL]
    upper = paddle(rig, {"head": 1}, line + (0, 0, 0.012), (1, 0, 0), wide, [h for *_, h in W_BILL],
                   lambda t, u, top: (orange if abs(u) > 0.9 or t > 0.95 else blend(dark * 1.5, dark * 1.9, [0.5])[0] if top else hexa("8A4A46")) * (1 if t > 0.15 else 0.75), droop=0.1, ribs=2)
    lower = paddle(rig, {"jaw": 1}, line - (0, -0.02, 0.022), (1, 0, 0), [w * 0.92 for w in wide], [h * 0.7 for *_, h in W_BILL],
                   lambda t, u, top: hexa("8A4A46") if top and abs(u) < 0.9 else orange * 0.85 if abs(u) > 0.9 else dark * 1.6, droop=0.1)
    flap = paddle(rig, {"flap_l": 1}, [(0.3, -0.16, 1.1), (0.42, -0.02, 1.07), (0.51, 0.18, 0.98), (0.57, 0.42, 0.87), (0.58, 0.66, 0.79), (0.56, 0.78, 0.78)], (0.1, 0.45, 1), [0.09, 0.15, 0.17, 0.15, 0.09, 0.03], [0.05, 0.05, 0.04, 0.032, 0.025, 0.01],
                  lambda t, u, top: (W["back"] * (1 - t) + dark * t) * (0.85 if abs(u) > 0.9 else 1.05) if top else W["belly"] * (0.8 - 0.3 * t), face=(1, 0, 0.3))
    fan = []
    for turn, long, wide_ in ((-36, 0.36, 0.075), (-18, 0.46, 0.08), (2, 0.5, 0.085), (21, 0.43, 0.08), (39, 0.38, 0.07)):  # five tail blades, one worn short
        a = math.radians(turn)
        way = A((math.sin(a), math.cos(a) * 0.95, 0.36))
        root = A((math.sin(a) * 0.05, 0.76, 1.08 - abs(turn) * 0.0006))
        fan.append(paddle(rig, {"tail": 1}, [root, root + way * long * 0.55, root + way * long * 0.9, root + way * long], (math.cos(a), -math.sin(a), 0.0), [0.05, wide_, wide_ * 0.85, wide_ * 0.3], [0.03, 0.022, 0.018, 0.01],
                          lambda t, u, top: (W["back"] * (1 - t) + dark * t) * (1 if top else 0.7)))
    one.append(flap)
    return [upper, lower, *fan] + one + [mirror(p, rig) for p in one]


WADLO = {
    "height": 1.8, "limit": 2100, "region": ((-0.9, -1.6, -0.1), (0.9, 1.4, 1.9)), "triangles": 1260, "soft": 0.07, "cell": 0.03,
    "bones": [
        ("body", None, (0, 0.18, 0.95), "root: boat-shaped trunk, rolls from side to side", [((0, -0.05, 0.98), (0, 0.5, 0.98), 0.28, 0.24)]),
        ("neck", "body", (0, -0.24, 1.08), "stretches forward", [((0, -0.33, 1.22), (0, -0.4, 1.36), 0.19, 0.16)]),
        ("head", "neck", (0, -0.42, 1.44), "swings the spoon left and right", [((0, -0.48, 1.56), (0, -0.64, 1.5), 0.2, 0.12), ((0, -0.7, 1.45), (0, -1.36, 1.32), 0.08, 0.08)]),
        ("jaw", "head", (0, -0.62, 1.43), "lower half of the spoon, clatters"),
        ("lid_l", "head", W_EYE, "blinks"), ("lid_r", "head", (-W_EYE[0], *W_EYE[1:]), "blinks"),
        ("tail", "body", (0, 0.72, 1.05), "short fan, balance", [((0, 0.9, 1.12), (0, 1.15, 1.2), 0.1, 0.12)]),
        *[b for end, side in (("l", 1), ("r", -1)) for b in (
            (f"flap_{end}", "body", (side * 0.34, -0.1, 1.09), "stiff flap, rows and balances", []),
            (f"thigh_{end}", "body", (side * 0.2, 0.22, 0.76), "hip", [((side * 0.23, 0.15, 0.64), (side * 0.25, 0.11, 0.55), 0.12, 0.09)]),
            (f"shank_{end}", f"thigh_{end}", (side * 0.25, 0.1, 0.5), "knee", [((side * 0.255, 0.15, 0.4), (side * 0.26, 0.21, 0.26), 0.06, 0.06)]),
            (f"foot_{end}", f"shank_{end}", (side * 0.26, 0.23, 0.15), "ankle", [((side * 0.26, 0.3, 0.07), (side * 0.27, 0.02, 0.09), 0.05, 0.08)]),
            (f"toes_{end}", f"foot_{end}", (side * 0.29, -0.14, 0.08), "front of the foot, curls when lifted", [((side * 0.15, -0.4, 0.05), (side * 0.54, -0.38, 0.05), 0.06, 0.06)]))],
    ],
    "field": wadlo_field, "paint": wadlo_paint, "detail": wadlo_detail, "extras": wadlo_extras,
    "blink": {"lid_l": blink(W_EYE, W_OUT, 78, tilt=-0.15), "lid_r": blink((-W_EYE[0], *W_EYE[1:]), (-W_OUT[0], *W_OUT[1:]), 78, tilt=0.15)},
    "poses": {
        "rest": {},
        "curious": {"body": [-4, 0, 0], "neck": [-52, 0, 0], "head": [50, 12, 8], "jaw": [-14, 0, 0], "tail": [16, 0, 0], "flap_l": [0, 0, -14], "flap_r": [0, 0, 14], "thigh_l": [4, 0, 0], "thigh_r": [4, 0, 0]},
        "shy": {"body": [6, 0, -4], "neck": [34, 24, 0], "head": [-46, 96, 0], "flap_l": [0, -12, -22], "thigh_r": [62, 0, 4], "shank_r": [-128, 0, 0], "foot_r": [60, 0, 0], "toes_r": [-30, 0, 0], "thigh_l": [-6, 0, 10], "foot_l": [0, 0, -6], "tail": [-12, 0, 0]},
        "step": {"body": [0, 0, 6], "neck": [-8, 0, -4], "head": [6, -14, -3], "thigh_r": [44, 0, 0], "shank_r": [-52, 0, 0], "foot_r": [20, 0, 0], "toes_r": [-20, 0, 0], "thigh_l": [-20, 0, 0], "shank_l": [2, 0, 0], "foot_l": [18, 0, -6], "flap_l": [0, 0, -18], "flap_r": [0, 0, 26], "tail": [6, 0, 0]},
    },
}

def shell(rig, grid, back, front_color, back_color, w, rim=None):
    """Membrane from two grids of points (rows, columns, 3): front, back and a closed rim."""
    rows, columns = grid.shape[:2]
    v = np.concatenate([grid.reshape(-1, 3), back.reshape(-1, 3)])
    c = np.concatenate([front_color.reshape(-1, 3), back_color.reshape(-1, 3)])
    size, f = rows * columns, []
    for i in range(rows - 1):
        for j in range(columns - 1):
            a = i * columns + j
            q = (a, a + 1, a + columns + 1, a + columns)
            f += [q, tuple(x + size for x in q[::-1])]
    edge = [*range(columns), *(i * columns + columns - 1 for i in range(1, rows)), *((rows - 1) * columns + j for j in range(columns - 2, -1, -1)), *(i * columns for i in range(rows - 2, 0, -1))]
    f += [(a, a + size, b + size, b) for a, b in zip(edge, edge[1:] + edge[:1])]
    p = part(v, f, np.clip(c, 0, 1), w)
    middle = (rows // 2) * columns + columns // 2
    if p["n"][middle] @ (v[middle] - v[middle + size]) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return p


# Blumsy ----------------------------------------------------------------------------------------------------------------------
# A small body far up on three stilts, a torn frill of skin round the neck that passes for a flower, a long soft trunk.

M = {"body": hexa("8A9468"), "fan": hexa("E0AE3C"), "vein": hexa("8C5A22"), "tip": hexa("8E3F73")}
M_EYE, M_OUT, M_R, M_TILT = (0.172, -0.5, 1.71), (0.6, -0.78, 0.12), 0.108, -0.32
M_HUB, M_FACE = A((0, -0.13, 1.42)), unit((0, -0.93, 0.36))
M_UP = unit(np.cross((1, 0, 0), M_FACE) * -1)
M_LOBES = ((0, 0.72), (47, 0.78), (-46, 0.69), (93, 0.72), (-94, 0.8), (138, 0.47), (-137, 0.5))  # degrees from straight up (+ = its left), length


def blumsy_field(p):
    q = both(p)
    body = su(0.16, ell(p, (0, 0.14, 1.22), (0.24, 0.3, 0.215), (-0.15, 0, 0)), chain(p, ((0, 0.0, 1.3, 0.19), (0, -0.16, 1.43, 0.145), (0, -0.32, 1.52, 0.15)), 4))
    head = su(0.1, ell(p, (0, -0.4, 1.54), (0.2, 0.21, 0.185)), ell(p, (0, -0.52, 1.47), (0.13, 0.13, 0.12)))
    body = su(0.1, body, head)
    body = su(0.07, body, cone(q, (0.11, -0.42, 1.6), (0.155, -0.46, 1.69), 0.085, 0.085))
    body = cut(0.02, body, ell(q, M_EYE, (0.1,) * 3))
    trunk = chain(p, ((0, -0.5, 1.47, 0.115), (0, -0.68, 1.39, 0.082), (0, -0.82, 1.2, 0.066), (0, -0.84, 0.98, 0.056), (0, -0.88, 0.82, 0.058), (0, -0.96, 0.74, 0.08)), 4)
    trunk = cut(0.03, trunk, ell(p, (0, -1.02, 0.7), (0.05, 0.05, 0.045)))
    body = su(0.07, body, trunk)
    front = chain(q, ((0.14, -0.02, 1.21, 0.125), (0.3, -0.2, 1.07, 0.088), (0.44, -0.33, 0.84, 0.07), (0.45, -0.34, 0.74, 0.08), (0.44, -0.3, 0.5, 0.053), (0.47, -0.36, 0.1, 0.06)), 4)
    rear = chain(p, ((0, 0.3, 1.19, 0.135), (0, 0.5, 1.07, 0.094), (0, 0.68, 0.84, 0.072), (0, 0.69, 0.74, 0.082), (0, 0.62, 0.5, 0.053), (0, 0.66, 0.1, 0.06)), 4)
    for x, y, leg in ((0.47, -0.36, 0), (0.0, 0.66, 1)):
        pad = ell(q, (x, y - 0.03, 0.055), (0.125, 0.14, 0.075))
        for dx, dy in ((-0.075, -0.13), (0.01, -0.165), (0.09, -0.12)):
            pad = su(0.04, pad, ell(q, (x + (dx if x else abs(dx)), y + dy, 0.045), (0.052, 0.07, 0.048)))
        if leg:
            rear = su(0.05, rear, pad)
        else:
            front = su(0.05, front, pad)
    return np.maximum(su(0.08, body, front, rear), -p[:, 2])


def blumsy_paint(p, n):
    q = both(p)
    c = blend(M["body"] * 0.85, M["body"] * 1.1, step(n[:, 2], -0.4, 0.7))
    c = blend(c, M["body"] * 1.32, step(-n[:, 2], 0.0, 0.7) * step(p[:, 2], 0.95, 1.05) * 0.5)
    legs = step(1.0 - p[:, 2], 0, 0.5)
    c = blend(c, M["vein"] * 0.72, legs * 0.55 * step(p[:, 1], -0.62, -0.55))
    rings = np.max([step(0.035 - np.abs(p[:, 2] - z), -0.01, 0.02) for z in (0.34, 0.48, 0.62)], axis=0) * step(p[:, 1], -0.62, -0.55)
    c = blend(c, M["vein"] * 0.55, rings * 0.55)
    for x, y, z, size in ((0.1, 0.3, 1.42, 0.09), (-0.14, 0.2, 1.4, 0.08), (0.2, 0.1, 1.34, 0.07), (-0.05, 0.42, 1.3, 0.08)):
        c = blend(c, M["vein"] * 0.8, step(size - np.linalg.norm(p - A((x, y, z)), axis=1), -0.03, 0.04) * 0.6)
    trunk = step(-p[:, 1], 0.6, 0.72)
    c = blend(c, M["tip"] * 0.88, trunk * step(1.15 - p[:, 2], 0, 0.4))
    return blend(c, M["tip"] * 0.5, step(0.085 - np.linalg.norm(p - A((0, -1.02, 0.69)), axis=1), 0, 0.04))


def blumsy_detail(p):
    q = both(p)
    eye = step(0.2 - np.linalg.norm(q - A(M_EYE), axis=1), 0, 0.07) * 0.9
    trunk = step(-p[:, 1], 0.55, 0.65) * 0.95
    legs = np.maximum(step(1.0 - p[:, 2], 0, 0.12), step(1.27 - p[:, 2], 0, 0.06) * np.maximum(step(q[:, 0], 0.17, 0.25), step(p[:, 1], 0.38, 0.48))) * 0.86
    feet = step(0.16 - p[:, 2], 0, 0.05)
    return np.max([eye, trunk, legs, feet, step(-p[:, 1], 0.2, 0.35) * 0.55, np.full(len(p), 0.25)], axis=0)


def lobe_frame(degrees):
    a = math.radians(degrees)
    out = A((1, 0, 0)) * math.sin(a) + M_UP * math.cos(a)
    return out, np.cross(M_FACE, out)


def lobe_turn(number, degrees, twist=0.0):
    """Roblox angles that fold a lobe of the frill forward (+) over the head or back (-)."""
    out, along = lobe_frame(M_LOBES[number][0])
    m = A(Matrix.Rotation(math.radians(degrees), 3, Vector(np.cross(out, M_FACE)))) @ A(Matrix.Rotation(math.radians(twist), 3, Vector(out)))
    return angles(TURN @ m @ TURN.T)


def blumsy_lobe(rig, number):
    degrees, long = M_LOBES[number]
    rng = np.random.default_rng(number + 3)
    torn = number == 3
    rows, us = 5, A([-1, -0.52, 0, 0.52, 1])
    reach = A([0.72, 0.9, 1.06, 0.84, 0.74]) + rng.uniform(-0.05, 0.05, 5)
    if torn:
        reach[3] = 0.56  # an old tear
    grid, colors = np.zeros((rows, 5, 3)), np.zeros((rows, 5, 3))
    for i in range(rows):
        t = i / (rows - 1)
        for j, u in enumerate(us):
            out, _ = lobe_frame(degrees + u * (25.5 + 2 * t))
            far = 0.12 + (long * reach[j] - 0.12) * t
            cup = 0.1 * t - 0.16 * max(t - 0.55, 0) + (0.045 * (1 - abs(u)) if j == 2 else 0.0) * math.sin(math.pi * min(t + 0.15, 1)) + 0.02 * (number % 2)
            grid[i, j] = M_HUB + out * far + M_FACE * cup
            vein = (0.75 if j == 2 else 0.35 if j in (0, 4) else 0.0) * (1 - 0.45 * t)
            edge = step(t, 0.7, 1.0) * 0.9
            base = (M["fan"] * 0.86 + M["vein"] * 0.1) * (0.74 + 0.26 * step(t, 0, 0.6)) * (0.94 + 0.05 * (number % 3))
            colors[i, j] = base + (M["vein"] - base) * max(vein, edge)
            if t == 0:
                colors[i, j] = M["vein"] * 0.8
    thick = np.linspace(0.05, 0.022, rows)[:, None, None]
    w = rig.only(rows * 10, **{f"fan_{number + 1}": 1})
    return shell(rig, grid, grid - M_FACE * thick, colors, colors * 0.62, w)


def blumsy_extras(rig):
    one = eye(rig, "eye_l", M_EYE, M_R, M_OUT, hexa("8A5A78"), pupil=(33, 33), wide=60)
    skin_color, edge = M["body"] * 1.0, M["body"] * 0.68
    one += [visor(rig, "lid_l", M_EYE, M_R, M_OUT, 43, 165, skin_color, edge, rows=3, tilt=M_TILT), visor(rig, "eye_l", M_EYE, M_R, M_OUT, -40, -150, skin_color, edge, tilt=M_TILT, reach=70)]
    return [blumsy_lobe(rig, i) for i in range(7)] + one + [mirror(p, rig) for p in one]


M_BLINK = lambda a: {"lid_l": blink(M_EYE, M_OUT, a, tilt=M_TILT), "lid_r": blink((-M_EYE[0], *M_EYE[1:]), (-M_OUT[0], *M_OUT[1:]), a, tilt=-M_TILT)}
M_FAN = lambda a, wild=0.0: {f"fan_{i + 1}": lobe_turn(i, a + wild * (1, -1, 0.5, 1.5, -0.6, -1.2, 0.8)[i]) for i in range(7)}
BLUMSY = {
    "height": 2.1, "limit": 2800, "region": ((-1.0, -1.3, -0.1), (1.0, 1.1, 2.0)), "triangles": 1690, "soft": 0.06, "cell": 0.028,
    "bones": [
        ("body", None, (0, 0.12, 1.2), "root: small trunk high up", [((0, 0.0, 1.25), (0, 0.24, 1.2), 0.2, 0.2)]),
        ("head", "body", (0, -0.16, 1.42), "turns frill, eyes and trunk towards you", [((0, -0.3, 1.5), (0, -0.48, 1.52), 0.15, 0.17)]),
        ("trunk_1", "head", (0, -0.56, 1.45), "root of the trunk", [((0, -0.68, 1.38), (0, -0.78, 1.26), 0.08, 0.07)]),
        ("trunk_2", "trunk_1", (0, -0.82, 1.2), "middle of the trunk", [((0, -0.83, 1.12), (0, -0.84, 1.0), 0.06, 0.055)]),
        ("trunk_3", "trunk_2", (0, -0.85, 0.94), "tip, picks and straightens flowers", [((0, -0.87, 0.85), (0, -0.96, 0.74), 0.055, 0.07)]),
        ("eye_l", "head", (0.11, -0.42, 1.6), "short eye stalk", [((0.16, -0.47, 1.7), (0.17, -0.5, 1.71), 0.1, 0.1)]), ("eye_r", "head", (-0.11, -0.42, 1.6), "short eye stalk", [((-0.16, -0.47, 1.7), (-0.17, -0.5, 1.71), 0.1, 0.1)]),
        ("lid_l", "eye_l", M_EYE, "blinks"), ("lid_r", "eye_r", (-M_EYE[0], *M_EYE[1:]), "blinks"),
        *[(f"fan_{i + 1}", "head", tuple(M_HUB + lobe_frame(a)[0] * 0.13), f"lobe of the frill at {a} degrees (0 = top, + = its left)") for i, (a, _) in enumerate(M_LOBES)],
        *[b for end, side in (("l", 1), ("r", -1)) for b in (
            (f"thigh_{end}", "body", (side * 0.17, -0.06, 1.17), "hip of a front stilt", [((side * 0.28, -0.18, 1.08), (side * 0.43, -0.32, 0.86), 0.1, 0.08)]),
            (f"shin_{end}", f"thigh_{end}", (side * 0.45, -0.34, 0.79), "knee", [((side * 0.45, -0.33, 0.7), (side * 0.47, -0.36, 0.06), 0.07, 0.1)]))],
        ("thigh_b", "body", (0, 0.33, 1.15), "hip of the rear stilt", [((0, 0.46, 1.07), (0, 0.67, 0.86), 0.1, 0.08)]), ("shin_b", "thigh_b", (0, 0.69, 0.79), "knee", [((0, 0.68, 0.7), (0, 0.66, 0.06), 0.07, 0.1)]),
    ],
    "field": blumsy_field, "paint": blumsy_paint, "detail": blumsy_detail, "extras": blumsy_extras, "floats": ("fan_",),
    "blink": M_BLINK(85),
    "poses": {
        "rest": {**M_FAN(-14, 5), "trunk_2": [4, 0, 0]},
        "curious": {"body": [6, 0, 0], "head": [-2, 12, 6], **M_FAN(6, 2), "trunk_1": [22, 6, 0], "trunk_2": [26, 0, 0], "trunk_3": [30, 0, 0], "eye_l": [-6, 0, -8], "eye_r": [-6, 0, 8], "thigh_l": [-6, 0, 0], "thigh_r": [-6, 0, 0], "thigh_b": [-6, 0, 0]},
        "shy": {"body": [-6, 0, 0], "head": [-20, 0, 0], **{f"fan_{i + 1}": lobe_turn(i, a) for i, a in enumerate((54, 50, 58, 54, 60, 57, 54))}, "eye_l": [-34, 0, 14], "eye_r": [-34, 0, -14], "trunk_1": [-34, 0, 0], "trunk_2": [-34, 0, 0], "trunk_3": [-20, 0, 0], **M_BLINK(47),
                "thigh_l": [26, 0, 6], "shin_l": [-20, 0, -6], "thigh_r": [26, 0, -6], "shin_r": [-20, 0, 6], "thigh_b": [-14, 0, 0], "shin_b": [20, 0, 0]},
        "step": {"body": [-5, 0, -5], "head": [6, -6, 7], **M_FAN(-10, 12), "trunk_1": [8, 14, 0], "trunk_2": [14, 0, 10], "trunk_3": [10, 0, 0],
                 "thigh_l": [52, -10, 4], "shin_l": [-22, 0, 2], "thigh_r": [-8, 0, 2], "shin_r": [-6, 0, 2], "thigh_b": [-4, 0, 6], "shin_b": [-4, 0, 0]},
    },
}


# Lillop ----------------------------------------------------------------------------------------------------------------------
# Carries a living leaf-shaped shield like a roof; flat body, pointed face, four legs that end in paddles, a breathing tube in the notch.

L = {"shield": hexa("2F664C"), "rim": hexa("93A65A"), "body": hexa("7A5A4A"), "under": hexa("B8486A")}
L_EYE, L_OUT, L_R, L_TILT = (0.17, -0.88, 1.0), (0.74, -0.62, 0.22), 0.112, -0.22
L_MID, L_NOTCH = A((0, 0.1)), math.radians(72)  # the notch is at the back, off the middle, where the tube comes through
L_LEGS = ((0.34, -0.3, -0.5, "f"), (0.36, 0.56, 0.74, "h"))


def lillop_field(p):
    q = both(p)
    body = su(0.2, ell(p, (0, 0.14, 0.96), (0.5, 0.68, 0.22)), ell(p, (0, 0.3, 1.1), (0.46, 0.5, 0.2)))
    head = su(0.12, ell(p, (0, -0.74, 0.95), (0.26, 0.32, 0.19)), cone(p, (0, -0.9, 0.9), (0, -1.16, 0.83), 0.16, 0.07), ell(q, (0.13, -0.8, 1.0), (0.13, 0.16, 0.12)))
    head = cut(0.02, head, ell(q, L_EYE, (0.104,) * 3))
    body = su(0.16, body, head)
    for x, y, far, _ in L_LEGS:
        s_ = 1 if y > 0 else -1
        leg = chain(q, ((x, y, 0.94, 0.15), (x + 0.26, (y + far) / 2, 0.86, 0.125), (x + 0.4, far, 0.66, 0.1), (x + 0.43, far + 0.02 * s_, 0.42, 0.078), (x + 0.46, far + 0.01, 0.14, 0.085)), 4)
        k_ = 1.62  # paddles, not feet
        foot = web((q - A((x + 0.49, far + 0.03, 0))) / (k_, k_, 1), ((-0.06, 0.1), (-0.17, -0.12), (-0.15, -0.27), (-0.06, -0.24), (0.02, -0.34), (0.1, -0.25), (0.2, -0.24), (0.19, -0.08), (0.08, 0.1)), 0.055 + 0.04 * step(q[:, 1] - far, -0.25, 0.05), 0.045)
        for dx, dy in ((-0.24, -0.34), (0.03, -0.45), (0.28, -0.3)):
            foot = su(0.04, foot, cone(q, (x + 0.47, far + 0.02, 0.1), (x + 0.48 + dx, far + dy, 0.05), 0.06, 0.042))
        body = su(0.09, body, su(0.05, leg, foot))
    return np.maximum(body, -p[:, 2])


def lillop_paint(p, n):
    q = both(p)
    c = blend(L["body"] * 0.82, L["body"] * 1.12, step(n[:, 2], -0.3, 0.8))
    c = blend(c, L["body"] * 1.5, step(-n[:, 2], 0.1, 0.8) * step(p[:, 2], 0.7, 0.78) * 0.6)
    c = blend(c, L["shield"] * 0.8, step(n[:, 2], 0.5, 0.9) * step(p[:, 2], 1.0, 1.15) * step(p[:, 1], -0.5, -0.2))
    stripe = step(0.05 - np.abs(p[:, 2] - 0.985 + (p[:, 1] + 0.88) * 0.1), -0.01, 0.03) * step(-p[:, 1], 0.4, 0.6) * step(q[:, 0], 0.05, 0.14)
    c = blend(c, L["body"] * 0.45, stripe * 0.85)  # dark band through the eyes
    c = blend(c, L["body"] * 1.3, step(-p[:, 1], 0.98, 1.14) * 0.6)
    legs = step(0.75 - p[:, 2], 0, 0.5)
    c = blend(c, L["shield"] * 1.05, legs * 0.6)
    return blend(c, L["rim"] * 0.8, step(0.1 - p[:, 2], 0, 0.06) * step(n[:, 2], 0.2, 0.7) * 0.6)


def lillop_detail(p):
    q = both(p)
    eye = step(0.21 - np.linalg.norm(q - A(L_EYE), axis=1), 0, 0.07) * 0.9
    head = step(-p[:, 1], 0.5, 0.65) * step(0.34 - q[:, 0], 0, 0.06) * step(p[:, 2], 0.6, 0.7) * 0.66
    legs = step(0.86 - p[:, 2], 0, 0.1) * step(q[:, 0], 0.5, 0.6) * 0.62
    return np.max([eye, head, legs, step(0.17 - p[:, 2], 0, 0.05) * 0.85, np.full(len(p), 0.08)], axis=0)


def lillop_shield(rig):
    rings, sectors = (0.0, 0.3, 0.44, 0.68, 0.86, 1.0), 24
    tops, lows, colors, unders = [], [], [], []
    bite = {7: 0.9, 8: 0.94, 17: 0.95}
    for i, rr in enumerate(rings):
        gap = 0.0 if rr <= 0.44 else 0.2 * ((rr - 0.44) / 0.56) ** 0.8
        for j in range(sectors + 1):
            a = L_NOTCH + gap + (math.tau - 2 * gap) * j / sectors
            far = rr * (1 + (0.035 * math.sin(3 * a + 0.6) + 0.02 * math.sin(7 * a)) * rr)
            if i == len(rings) - 1:
                far *= bite.get(j, 1)
            x, y = math.cos(a) * 1.17 * far, L_MID[1] + math.sin(a) * 1.28 * far
            bowl = 1.4 - 0.15 * min(rr / 0.7, 1) ** 2 + 0.38 * max(rr - 0.7, 0) ** 1.3 / 0.3 ** 0.3 * 1.6
            waves = 0.075 * math.sin(3 * a + 0.4) * rr ** 3 + 0.05 * x * rr
            vein = j % 3 == 0 and rr > 0  # all sectors meet in one middle point
            z = bowl + waves + (0.035 if vein else 0) * math.sin(math.pi * min(rr * 1.05 + 0.05, 1))
            tops.append((x, y, z))
            lows.append((x, y, z - 0.06 + 0.03 * rr - (0.02 if vein and 0.2 < rr < 0.9 else 0)))
            green = L["shield"] * (0.9 + 0.25 * math.sin(j * 2.4) * 0.5)
            c = green + (L["rim"] - green) * max(step(rr, 0.72, 1.0), 0.55 * vein * (1 - 0.5 * rr), 0.5 * (rr == 0))
            colors.append(c)
            dull = L["body"] * 0.8
            unders.append(dull + (L["under"] * 0.9 - dull) * float(step(rr, 0.55, 0.86)))
    columns = sectors + 1
    size = len(rings) * columns
    v = np.concatenate([tops, lows])
    f = []
    for i in range(len(rings) - 1):
        for j in range(sectors):
            a = i * columns + j
            q = (a, a + columns, a + columns + 1) if i == 0 else (a, a + columns, a + columns + 1, a + 1)
            f += [q, tuple(x + size for x in q[::-1])]
    last = (len(rings) - 1) * columns
    f += [(last + j, last + j + size, last + j + 1 + size, last + j + 1) for j in range(sectors)]
    for i in range(2, len(rings) - 1):  # both sides of the notch
        for j, way in ((0, 1), (sectors, -1)):
            a, b = i * columns + j, (i + 1) * columns + j
            f.append((a, a + size, b + size, b)[::way])
    c = np.concatenate([colors, unders])
    spots, back = np.unique(np.round(v, 5), axis=0, return_inverse=True)  # the seam in front of the notch and the middle are one point each
    back = back.ravel()
    first = np.zeros(len(spots), int)
    first[back[::-1]] = np.arange(len(v))[::-1]
    f = [tuple(int(back[x]) for x in q) for q in f]
    return part(spots, f, np.clip(c[first], 0, 1), rig.only(len(spots), shield=1))


def lillop_extras(rig):
    one = eye(rig, "head", L_EYE, L_R, L_OUT, hexa("7C9450"), pupil=(37, 32), wide=62)
    skin_color, edge = L["body"] * 1.05, L["body"] * 0.45
    one += [visor(rig, "lid_l", L_EYE, L_R, L_OUT, 42, 150, skin_color, edge, tilt=L_TILT), visor(rig, "head", L_EYE, L_R, L_OUT, -38, -120, skin_color, edge, rows=1, tilt=L_TILT)]
    one += eye(rig, "head", (0.222, -0.64, 1.01), 0.062, (0.9, -0.2, 0.38), hexa("7C9450") * 0.9, pupil=(36, 36), wide=66, sides=7, glint=False)
    one.append(patch(rig, "head", (0, -1.0, 0.9), (0.3, -1, 0.35), (0.5, 0, 1), 0.022, 0.011, L["body"] * 0.3, corners=5))
    parts = one + [mirror(p, rig) for p in one]
    parts.append(seam(rig, ((0.22, -0.82, 0.825), (0.1, -1.06, 0.82), (0.0, -1.2, 0.825), (-0.1, -1.06, 0.82), (-0.22, -0.82, 0.825)), 0.01, L["body"] * 0.3))
    nx, ny = math.cos(L_NOTCH) * 1.17, math.sin(L_NOTCH) * 1.28 + L_MID[1]
    line = A(k.curve([(0.14, 0.62, 1.0), (nx * 0.72, ny * 0.72, 1.2), (nx * 0.78, ny * 0.78, 1.56), (nx * 0.72, ny * 0.84, 1.86), (nx * 0.66, ny * 0.94, 1.98)], 2))
    wide = np.interp(np.linspace(0, 1, len(line)), (0, 0.5, 0.85, 1), (0.1, 0.06, 0.055, 0.075))
    hang = lambda t: {"tube_1": 1} if t < 0.35 else {"tube_1": 0.5, "tube_2": 0.5} if t < 0.6 else {"tube_2": 1}
    parts.append(paddle(rig, hang, line, (1, 0, 0), wide, wide * 1.0, lambda t, u, top: L["body"] * (1.15 - 0.4 * t) if t < 0.95 else L["under"] * 0.9, ribs=2, face=(0, -1, 0)))
    return [lillop_shield(rig)] + parts


L_BLINK = lambda a: {"lid_l": blink(L_EYE, L_OUT, a, tilt=L_TILT), "lid_r": blink((-L_EYE[0], *L_EYE[1:]), (-L_OUT[0], *L_OUT[1:]), a, tilt=-L_TILT)}


def four(front, rear):
    """The same pose for left and right; (upper, lower, paddle) each [rx, ry, rz] for the left side."""
    out = {}
    for name, rows in (("f", front), ("h", rear)):
        for bone, (x, y, z) in zip(("arm", "shin", "paddle"), rows):
            out[f"{bone}_{name}_l"], out[f"{bone}_{name}_r"] = [x, y, z], [x, -y, -z]
    return out


LILLOP = {
    "height": 2.0, "limit": 2800, "region": ((-1.3, -1.4, -0.1), (1.3, 1.3, 1.5)), "triangles": 1780, "soft": 0.08, "cell": 0.034,
    "bones": [
        ("body", None, (0, 0.2, 0.96), "root: flat trunk under the shield", [((0, -0.1, 0.98), (0, 0.5, 1.0), 0.3, 0.28)]),
        ("head", "body", (0, -0.5, 0.96), "looks out from under the rim", [((0, -0.72, 0.95), (0, -1.1, 0.85), 0.24, 0.1)]),
        ("lid_l", "head", L_EYE, "blinks"), ("lid_r", "head", (-L_EYE[0], *L_EYE[1:]), "blinks"),
        ("shield", "body", (0, 0.66, 1.18), "opens like a lid, hinge at the back"),
        ("tube_1", "body", (0.2, 0.72, 1.06), "breathing tube, root"), ("tube_2", "tube_1", (0.28, 1.02, 1.56), "breathing tube, tip"),
        *[b for x, y, far, name in L_LEGS for end, side in (("l", 1), ("r", -1)) for b in (
            (f"arm_{name}_{end}", "body", (side * x, y, 0.92), "shoulder" if name == "f" else "hip", [((side * (x + 0.16), (y * 0.7 + far * 0.3), 0.9), (side * (x + 0.38), far, 0.7), 0.12, 0.1)]),
            (f"shin_{name}_{end}", f"arm_{name}_{end}", (side * (x + 0.4), far, 0.66), "knee", [((side * (x + 0.42), far, 0.54), (side * (x + 0.45), far, 0.22), 0.08, 0.075)]),
            (f"paddle_{name}_{end}", f"shin_{name}_{end}", (side * (x + 0.46), far + 0.01, 0.14), "ankle, feathers the paddle", [((side * (x + 0.48), far, 0.06), (side * (x + 0.49), far - 0.24, 0.05), 0.08, 0.1)]))],
    ],
    "field": lillop_field, "paint": lillop_paint, "detail": lillop_detail, "extras": lillop_extras, "floats": ("shield",),
    "blink": L_BLINK(82), "air": {"step": 0.35}, "sink": {"shy": 0.05}, "moves": {"shy": {"head": [0, -0.06, 0.22]}},
    "poses": {
        "rest": {"head": [0, 5, 3], "arm_f_l": [7, 0, 0], "shin_f_l": [-7, 0, 0], "arm_h_r": [-7, 0, 0], "shin_h_r": [7, 0, 0]},
        "curious": {"body": [4, 0, 0], "shield": [20, 0, 3], "head": [12, 10, 4], "tube_2": [-14, 0, 0], **four(([-4, 0, 0], [0, 0, 0], [0, 0, 0]), ([-4, 0, 0], [0, 0, 0], [0, 0, 0]))},
        "shy": {"body": [0, 0, 0], "shield": [-8, 0, 0], "head": [-10, 0, 0], **L_BLINK(42), "tube_1": [0, 0, 0], "tube_2": [0, 0, 0],
                **four(([6, 0, -4], [-88, 0, 34], [80, 0, -20]), ([40, 0, -4], [-118, 0, 40], [76, 0, -20]))},
        "step": {"body": [7, 0, 0], "shield": [-5, 0, 0], "head": [4, 0, 0], "tube_1": [-8, 0, 0], "tube_2": [-16, 0, 0],
                 **four(([-34, 0, -10], [18, 0, 0], [-40, 0, 0]), ([-42, 0, -10], [22, 0, 0], [-46, 0, 0]))},
    },
}

ANIMALS = {"tuftle": TUFTLE, "blibbo": BLIBBO, "wadlo": WADLO, "blumsy": BLUMSY, "lillop": LILLOP}


# Files -----------------------------------------------------------------------------------------------------------------------


def shade_into(whole, shade):
    """Contact shade of the finished animal, painted by the kit; eyes keep their colours."""
    ob = s.mesh_object("Whole", whole["v"], whole["f"])
    if len(ob.data.vertices) != len(whole["v"]):
        raise RuntimeError("points got lost")
    k._paint(ob, [tuple(c) for c in whole["c"]])
    s.light_up(ob, shade)
    c = np.empty(len(whole["v"]) * 4)
    ob.data.color_attributes["Col"].data.foreach_get("color", c)
    bpy.data.objects.remove(ob)
    return np.where(whole["lit"][:, None], c.reshape(-1, 4)[:, :3], whole["c"])


def to_json(name, whole, rig, info):
    w = whole["w"]
    keep = np.argsort(-w, axis=1)[:, :4]
    rows = []
    for i, order in enumerate(keep):
        total = w[i, order].sum()
        share = [(int(b), w[i, b] / total) for b in order if w[i, b] / total > 0.02]
        total = sum(x for _, x in share)
        share = [[b + 1, round(x / total, 3)] for b, x in share]
        share[0][1] = round(share[0][1] + 1 - sum(x for _, x in share), 3)
        rows.append(share)
    turn = lambda p: [round(float(x), 4) + 0.0 for x in TURN @ p]
    normals, lookup, faces = [], {}, []
    index = []
    for q in whole["n"]:
        key = tuple(round(float(x), 2) + 0.0 for x in TURN @ q)
        if key not in lookup:
            lookup[key] = len(normals)
            normals.append(list(key))
        index.append(lookup[key])
    for f in whole["f"]:
        faces.append([int(i) for i in f] + [index[i] for i in f])
    return {"name": name, "v": [turn(p) for p in whole["v"]], "c": [[int(round(x * 255)) for x in c] for c in np.clip(whole["c"], 0, 1)], "n": normals, "f": faces,
            "bones": [{"name": n, "parent": rig.parent[i] + 1, "joint": turn(rig.joint[i])} for i, n in enumerate(rig.names)], "w": rows, "info": info}


def build(species, folder):
    k.reset()
    row = ANIMALS[species]
    rig = Rig(row["bones"])
    if len(rig.names) > 24:
        raise RuntimeError("too many bones")
    body = skin(rig, row["field"], row["triangles"], row["paint"], row["region"], row.get("detail"), row.get("cell", 0.045), row.get("soft", 0.12), row.get("even", True))
    if "weights" in row:
        body["w"] = row["weights"](rig, body["v"], body["n"], body["w"])
    rig.body = body
    rig.skin = BVHTree.FromPolygons([tuple(p) for p in body["v"]], [tuple(int(i) for i in f) for f in body["f"]])
    whole = together([body, *row["extras"](rig)])
    whole["c"] = shade_into(whole, row.get("shade", 0.5))
    grow = row["height"] / whole["v"][:, 2].max()  # exactly as high as look.scale says
    whole["v"], rig.joint = whole["v"] * grow, rig.joint * grow
    size = whole["v"].max(axis=0) - whole["v"].min(axis=0)
    info = {"species": species, "height": row["height"], "triangles": len(whole["f"]), "size": [round(float(size[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    data = to_json(f"{species}_skin", whole, rig, info)
    glow = None
    if "glow" in row:
        glow = together(row["glow"](rig))
        glow = to_json(f"{species}_glow", glow, rig, {**info, "triangles": len(glow["f"]), "material": "Neon"})
        (folder / f"{species}_glow.json").write_text(json.dumps(glow, separators=(",", ":")))
    (folder / f"{species}_skin.json").write_text(json.dumps(data, separators=(",", ":")))
    lift = {}
    for pose, turns in row["poses"].items():
        soft_bones = {i + 1 for i, n in enumerate(rig.names) if n.startswith(row.get("floats", ()))}  # coats may dip into the grass
        low = min(p[1] for p, w in zip(posed(data, turns, moves=row.get("moves", {}).get(pose))[0], data["w"]) if w[0][0] not in soft_bones)
        lift[pose] = [0, round(row.get("air", {}).get(pose, 0) - row.get("sink", {}).get(pose, 0) - low, 3), 0]
    out = {"name": species, "height": row["height"], "size": info["size"], "axes": "Roblox: up +Y, front -Z, ground Y = 0; _l is the animal's own left (-X)",
           "angles": "bone.Transform = CFrame.Angles(math.rad(rx), math.rad(ry), math.rad(rz)); +x nose up / foot forward, +y turn to its left, +z right side up; bones not named stay at 0. root_offset = studs added to the root bone; moves (if any) = studs in the bone's own frame: CFrame.new(move) * CFrame.Angles(...)",
           "bones": [{"name": n, "parent": rig.names[rig.parent[i]] if rig.parent[i] >= 0 else None, "joint": data["bones"][i]["joint"], "purpose": rig.why[i]} for i, n in enumerate(rig.names)],
           "poses": row["poses"], "root_offset": lift, **({"moves": row["moves"]} if "moves" in row else {}), "blink": row.get("blink", {}), **({"notes": row["notes"]} if "notes" in row else {})}
    (ROOT / "world/rigs").mkdir(parents=True, exist_ok=True)
    (ROOT / f"world/rigs/{species}.json").write_text(json.dumps(out, indent=1))
    edges = np.sort(np.concatenate([whole["f"][:, [0, 1]], whole["f"][:, [1, 2]], whole["f"][:, [2, 0]]]), axis=1)
    _, times = np.unique(edges, axis=0, return_counts=True)
    pairs = np.unique(edges, axis=0)
    long = lambda p: np.linalg.norm(p[pairs[:, 0]] - p[pairs[:, 1]], axis=1)
    first = A(data["v"])
    for pose, turns in row["poses"].items():
        now = posed(data, turns, moves=row.get("moves", {}).get(pose))[0]
        pull = long(now) - long(first)
        worst = np.argsort(-pull)[:3]
        print("  ", pose, "longest pull", [(round(float(pull[i]), 2), [round(float(x), 2) for x in first[pairs[i][0]]], [(rig.names[b - 1], w) for b, w in data["w"][pairs[i][0]]], [(rig.names[b - 1], w) for b, w in data["w"][pairs[i][1]]]) for i in worst[:1 if pull[worst[0]] < 0.15 else 3]])
    if (times > 2).any():
        print("   crowded edges", [[round(float(x), 2) for x in first[i]] for e in np.unique(edges, axis=0)[times > 2] for i in e])
    print("BUILT", species, "triangles", len(whole["f"]), "of", row["limit"], "skin", len(body["f"]), "points", len(whole["v"]), "size", info["size"], "bones", len(rig.names), "edges with 3+ faces", int((times > 2).sum()), "lift", lift)


def posed(data, turns, offset=(0, 0, 0), moves=None):
    """Linear blend skinning in Roblox axes, the way the engine does it."""
    joint = A([b["joint"] for b in data["bones"]], float)
    turn, move, moves = [], [], moves or {}
    for i, b in enumerate(data["bones"]):
        own, shift = turning(turns.get(b["name"], (0, 0, 0))), A(moves.get(b["name"], (0, 0, 0)), float)
        up = b["parent"] - 1
        if up < 0:
            turn.append(own)
            move.append(joint[i] + A(offset, float) + shift)
        else:
            turn.append(turn[up] @ own)
            move.append(move[up] + turn[up] @ (joint[i] - joint[up] + shift))
    v, f = A(data["v"], float), A(data["f"])
    n = np.zeros_like(v)
    n[f[:, :3].ravel()] = A(data["n"], float)[f[:, 3:6].ravel()]
    at, way = np.zeros_like(v), np.zeros_like(v)
    for i, row in enumerate(data["w"]):
        for b, w in row:
            at[i] += w * (turn[b - 1] @ (v[i] - joint[b - 1]) + move[b - 1])
            way[i] += w * (turn[b - 1] @ n[i])
    return at, way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)


# Pictures --------------------------------------------------------------------------------------------------------------------


def material(name, color=None, glow=False, flat=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    tree = m.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.62
    if color is not None:
        shader.inputs["Base Color"].default_value = (*color, 1)
    else:
        node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
        node.layer_name = "Col"
        gamma.inputs[1].default_value = 2.2
        tree.links.new(node.outputs[0], gamma.inputs[0])
        tree.links.new(gamma.outputs[0], shader.inputs["Base Color"])
        if glow:
            tree.links.new(gamma.outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.2
    return m


def show(data, turns, offset, look, moves=None):
    at, way = posed(data, turns, offset, moves)
    back = TURN.T
    v = at @ back.T
    ob = s.mesh_object(data["name"], v, [f[:3] for f in data["f"]])
    k._paint(ob, [tuple(x / 255 for x in c) for c in data["c"]])
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.normals_split_custom_set_from_vertices(way @ back.T)
    ob.data.materials.append(look)
    return ob


def studio(floor=(0.16, 0.2, 0.11)):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.74, 0.9, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.0, 0.1, (1, 0.94, 0.84)
    sun.rotation_euler = (0.75, 0.2, 0.7)
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.data.materials.append(material("Ground", floor))
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.lens = 70
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    return scene, camera


SLANT, SIDE, FRONT, BACK = (0.72, -1, 0.34), (1, -0.05, 0.1), (0, -1, 0.14), (0.6, 1, 0.45)


def shoot(scene, camera, path, view, middle, reach, size=560):
    away = Vector(view).normalized() * reach * 2.3
    camera.location = Vector(middle) + away
    camera.location.z = max(camera.location.z, 0.15)
    camera.rotation_euler = (Vector(middle) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def look(species, folder):
    """rest: clay and colour from slant, side, front, back; the other poses from slant and side."""
    k.reset()
    data = json.loads((folder / f"{species}_skin.json").read_text())
    rig = json.loads((ROOT / f"world/rigs/{species}.json").read_text())
    glow_file = folder / f"{species}_glow.json"
    glow = json.loads(glow_file.read_text()) if "glow" in ANIMALS[species] else None
    scene, camera = studio()
    paint, clay, shine = material("Paint"), material("Clay", (0.5, 0.47, 0.44)), material("Glow", glow=True)
    size = A(data["info"]["size"])
    reach, middle = float(np.linalg.norm(size)) * 0.95, (0, 0, size[1] * 0.46)
    shots = [("rest", v, m) for m in (clay, paint) for v in ("SLANT", "SIDE", "FRONT", "BACK")]
    shots += [(p, v, paint) for p in ("curious", "shy", "step") for v in ("SLANT", "SIDE")] + [("blink", v, paint) for v in ("SLANT", "FRONT")]
    for i, (pose, view, stuff) in enumerate(shots):
        turns = {**rig["poses"]["rest"], **rig["blink"]} if pose == "blink" else rig["poses"][pose]
        offset = rig["root_offset"]["rest" if pose == "blink" else pose]
        moves = rig.get("moves", {}).get("rest" if pose == "blink" else pose)
        obs = [show(data, turns, offset, stuff, moves)] + ([show(glow, turns, offset, shine if stuff is paint else stuff, moves)] if glow else [])
        if pose == "blink":
            head = A(posed(data, turns, offset)[0])[[j for j, c in enumerate(data["w"]) if data["bones"][c[0][0] - 1]["name"].startswith("lid")]].mean(axis=0) @ TURN
            shoot(scene, camera, folder / f"{species}_{i:02d}_{pose}_{view}.png", globals()[view], head, reach * 0.4)
        else:
            shoot(scene, camera, folder / f"{species}_{i:02d}_{pose}_{view}.png", globals()[view], (0, 0, middle[2] + offset[1] * 0.5), reach)
        if pose == "rest" and stuff is paint and view == "SLANT":
            head = A(posed(data, turns, offset)[0])[[j for j, c in enumerate(data["w"]) if data["bones"][c[0][0] - 1]["name"].startswith("lid")]].mean(axis=0) @ TURN
            shoot(scene, camera, folder / f"{species}_face.png", (0.5, -1, 0.15), head, reach * 0.4, 700)
        for ob in obs:
            bpy.data.objects.remove(ob)


def together_picture(names, folder):
    """All side by side: in colour next to a player of 5 studs, and as black shapes."""
    k.reset()
    scene, camera = studio()
    paint = material("Paint")
    x, obs = 0.0, []
    for name in names:
        data, rig = json.loads((folder / f"{name}_skin.json").read_text()), json.loads((ROOT / f"world/rigs/{name}.json").read_text())
        ob = show(data, rig["poses"]["rest"], rig["root_offset"]["rest"], paint, rig.get("moves", {}).get("rest"))
        x += 1.7
        ob.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(-0.75, 4, "Z")
        x += 1.5
        obs.append(ob)
    for at, size in (((0, 0, 1), (0.95, 0.95, 2)), ((0, 0, 3), (2, 1, 2)), ((-1.5, 0, 3), (0.95, 0.95, 2)), ((1.5, 0, 3), (0.95, 0.95, 2)), ((0, 0, 4.5), (1.1, 1.1, 1.0))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0] - 2.2, at[1] + 1, at[2]), scale=size)
        bpy.context.object.data.materials.append(material("Player", (0.5, 0.5, 0.52)))
    scene.render.resolution_x, scene.render.resolution_y = 1800, 620
    camera.data.lens = 44
    camera.location = (x / 2 - 0.9, -24, 6.0)
    camera.rotation_euler = (Vector((x / 2 - 0.9, 0, 1.9)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(folder / "lineup.png")
    bpy.ops.render.render(write_still=True)
    for ob in [o for o in bpy.data.objects if o.type == "MESH" and o not in obs]:
        bpy.data.objects.remove(ob)
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 1
    black = bpy.data.materials.new("Black")
    black.use_nodes = True
    black.node_tree.nodes.clear()
    out, light = black.node_tree.nodes.new("ShaderNodeOutputMaterial"), black.node_tree.nodes.new("ShaderNodeEmission")
    light.inputs[0].default_value = (0, 0, 0, 1)
    black.node_tree.links.new(light.outputs[0], out.inputs[0])
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3.4
    scene.render.resolution_x = scene.render.resolution_y = 512
    for ob, name in zip(obs, names):
        ob.data.materials.clear()
        ob.data.materials.append(black)
        for other in obs:
            other.hide_render = other is not ob
        for view, turn in (("side", 0.0), ("slant", -0.65), ("front", -math.pi / 2)):
            ob.matrix_world = Matrix.Rotation(turn, 4, "Z")
            camera.location = (-12, 0, 1.9)
            camera.rotation_euler = (Vector((0, 0, 1.1)) - camera.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str(folder / f"{name}_black_{view}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    folder, what, *names = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if "outline" in what:
        together_picture(names or list(ANIMALS), folder)
    for name in names or ANIMALS:
        if "build" in what:
            build(name, folder)
        if "look" in what:
            look(name, folder)
