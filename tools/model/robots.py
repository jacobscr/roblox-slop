"""blender -b --factory-startup --python tools/model/robots.py -- OUT_DIR [models] [--json] [--facts] [--nopics] [--clash] [--view=front,back]

Eight service robots of the outpost (docs/STIL.md version 2, tools/model/AUFTRAG6.md), the same maker as pip_bot in quarter_village.py:
chamfered hulls on a dark frame, steel knuckles, rubber feet, one lens in a deep ring, a back that carries the tools of the trade.
Front is -Y, ground is z = 0, origin between the feet; Blender (x, y, z) stands at Roblox (-x, z, y). The robot's left is +X.
Pieces: `metal`, `paint` (near white, the game tints it), `metal_head` and `glow_head` (turn around `head_axis`), `leg_l` and `leg_r` (swing
around `hip_l`, `hip_r`, axis X) or `wheel` (turns around `axle`, axis X). --facts writes world/anchors/robots.json, --json one file per piece.
"""
import json
import math
import random
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import kit as k
import outpost as o
import quarter_village as v

mix, rgb, TAU, UP, V = k.mix, k.rgb, math.tau, Vector((0, 0, 1)), Vector
C, GOLD = v.C, v.GOLD
METAL, PAINT, GLOW = o.METAL, "paint", o.GLOW
box, rod, beam, put, mat, cloth, lathe, make, flat, dust, recolor, worn = o.box, o.rod, o.beam, o.put, o.mat, o.cloth, o.lathe, o.make, o.flat, o.dust, o.recolor, o.worn
anchor, collider, at = v.anchor, v.collider, v.at
DARK, STEEL, BONE, RUBBER, SOOT = C["metal_dark"], C["steel"], C["metal"], C["rubber"], C["soot"]
CANVAS, OLIVE, EARTH, RUST = C["canvas"], C["olive"], C["earth"], C["rust"]
LAC, LAC_LOW, GRIME = rgb(226, 223, 216), rgb(196, 193, 186), rgb(132, 122, 110)  # lacquer before the tint, its shaded parts, dirt on it
PAPER, AMBER = rgb(214, 202, 172), mix(C["lamp"], C["paint"], 0.25)
FACTS = Path(__file__).parents[2] / "world" / "anchors" / "robots.json"
ROBLOX = {"metal": "Metal", "paint": "Metal", "glow": "Neon", "leg": "Metal", "wheel": "Metal"}
ANCHORS = {}


# ---------------------------------------------------------------- helpers

def hull(rings, color, colors=None):
    """Closed body from chamfered rectangles, bottom to top: (z, half width, half depth, chamfer[, x, y])."""
    verts, paints = [], []
    for i, (z, w, d, c, *shift) in enumerate(rings):
        x, y = shift or (0, 0)
        verts += [(x + a, y + b, z) for a, b in ((-w, -d + c), (-w + c, -d), (w - c, -d), (w, -d + c), (w, d - c), (w - c, d), (-w + c, d), (-w, d - c))]
        paints += [colors[i] if colors else color] * 8
    n = len(rings)
    faces = [(j * 8 + i, j * 8 + (i + 1) % 8, j * 8 + 8 + (i + 1) % 8, j * 8 + 8 + i) for j in range(n - 1) for i in range(8)] + [tuple(range(8))[::-1], tuple(range(8 * n - 8, 8 * n))]
    return make(verts, faces, color, paints, name="Hull")


def prism(outline, x0, x1, color, side=None):
    """Closed slab from a (y, z) outline between two x. `side`: colour of the two cheeks, with an edge in between."""
    n = len(outline)
    my, mz = sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n
    verts = [(x, y, z) for x in (x0, x1) for y, z in outline]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    paints = [color] * (2 * n)
    if side:
        verts += [(x, my + (y - my) * 0.86, mz + (z - mz) * 0.8) for x in (x0, x1) for y, z in outline]
        paints += [side] * (2 * n)
        faces += [(s * n + i, s * n + (i + 1) % n, (s + 2) * n + (i + 1) % n, (s + 2) * n + i) for s in (0, 1) for i in range(n)]
    last = 2 * n if side else 0
    faces += [tuple(range(last, last + n)), tuple(range(last + n, last + 2 * n))]
    return make(verts, faces, color, paints, name="Prism")


def knuckle(p, r, wide, way=(1, 0, 0), color=None, cap=None, sides=8, hub=None):
    """Joint: drum with a worn rim, the large ones with the dark head of the axle on both ends."""
    p, way = V(p), V(way).normalized()
    c, cap, h = color or STEEL, cap or DARK, wide / 2
    if r >= 0.29 if hub is None else hub:
        half = [(0, h + 0.06, worn(cap)), (r * 0.46, h + 0.06, cap), (r * 0.5, h, c), (r, h, worn(c))]
    else:
        half = [(0, h, mix(c, cap, 0.3)), (r, h, worn(c))]
    row = [(q, -z, t) for q, z, t in half] + half[::-1]
    ob = lathe([q[:2] for q in row], c, sides, [q[2] for q in row])
    ob.data.transform(Matrix.Translation(p) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4())
    return ob


def bar(a, b, wide, color, depth=None, taper=1.0):
    """Limb with broken edges, `taper` at the end b; its broad side like `beam`."""
    a, b = V(a), V(b)
    w, d = wide / 2, (depth or wide) / 2
    c, h = min(w, d) * 0.45, (b - a).length / 2
    return o.along(hull([(-h, w, d, c), (h, w * taper, d * taper, c * taper)], color, [color, worn(color)]), a, b)


def turned(profile, a, b, color, sides=8, colors=None):
    """Lathe along a line; z of the profile runs 0..1 from a to b. Open ends are closed."""
    a, b = V(a), V(b)
    long = (b - a).length
    row, paints = list(profile), list(colors or [color] * len(profile))
    if row[0][0] > 0:
        row, paints = [(0, row[0][1])] + row, paints[:1] + paints
    if row[-1][0] > 0:
        row, paints = row + [(0, row[-1][1])], paints + paints[-1:]
    ob = lathe([(r, z * long) for r, z in row], color, sides, paints)
    ob.data.transform(Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return ob


def foot(p, r, stem=0.22, mud=EARTH):
    """Rubber pad with a steel socket; `p` is the middle of the pad, 0.14 above the ground."""
    return put(lathe([(0, -0.14), (r * 0.94, -0.14), (r, 0.0), (r * 0.5, 0.14), (stem, 0.34), (0, 0.34)], RUBBER, 9, [mud, mud, mix(RUBBER, mud, 0.3), DARK, STEEL, DARK]), p)


def piston(a, b, r=0.07):
    a, b = V(a), V(b)
    return [rod(a, a.lerp(b, 0.55), r, DARK, 6), rod(a.lerp(b, 0.5), b, r * 0.6, BONE, 5)]


def lens(p, r, deep=0.4, sides=10, pitch=0.0, yaw=0.0, glow=0.5):
    """Deep dark ring with a small light at its bottom, looks to -Y."""
    ring = lathe([(0, -0.12), (r * 0.98, -0.12), (r * 1.05, deep * 0.85), (r * 0.9, deep), (r * 0.78, deep * 0.62), (0, deep * 0.5)], DARK, sides, [DARK, DARK, STEEL, worn(STEEL), SOOT, SOOT])
    light = lathe([(0, deep * 0.45), (r * glow, deep * 0.45), (r * glow * 0.9, deep * 0.66), (0, deep * 0.76)], C["glow"], 8, [C["glow"], C["glow"], mix(C["glow"], (1, 1, 1), 0.2), mix(C["glow"], (1, 1, 1), 0.4)])
    return put(put([ring] + mat(GLOW, light), pitch=90), p, yaw=yaw, pitch=pitch)


def neck(p, top, r=0.24):
    """Pan joint: `p` is the turn point. Returns (fixed, turning)."""
    fixed = put([lathe([(0, -0.3), (r * 2.0, -0.3), (r * 1.8, -0.05), (0, -0.03)], DARK, 8, [DARK, DARK, STEEL, DARK])], p)
    return fixed, put([rod((0, 0, -0.1), (0, 0, top), r, DARK, 7), lathe([(0, 0.0), (r * 1.55, 0.0), (r * 1.5, 0.16), (0, 0.18)], STEEL, 8, [DARK, worn(STEEL), STEEL, STEEL])], p)


def claw(p, way, size=1.0, up=(0, 0, 1), color=None, open_=1.0):
    """Hand of the family: palm and three jointed fingers, points along `way`."""
    s, c = size, color or DARK
    out = [box((0, 0, 0.08 * s), (0.4 * s, 0.34 * s, 0.26 * s), STEEL, bevel=0)]
    for x, y in ((-0.13, 0.15), (0.13, 0.15), (0, -0.16)):
        m = V((x * s * 1.25, y * s * 1.7 * open_, 0.42 * s))
        out += [beam((x * s, y * s * 0.9, 0.14 * s), m, 0.12 * s, c, bevel=0), beam(m, (x * s, y * s * 0.9 * open_, 0.68 * s), 0.1 * s, RUBBER, bevel=0, taper=0.7)]
    z = V(way).normalized()
    y = (V(up) - z * V(up).dot(z)).normalized()
    m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    for ob in out:
        ob.data.transform(Matrix.Translation(p) @ m)
    return out


def lac(*objects, low=0.0, high=2.0, seed=0.0, dirt=0.6):
    """Lacquer: near white, dirt from below, streaks that run down, sun-bleached on top."""
    def f(p, c):
        t = min(max(1 - (p.z - low) / max(high - low, 0.1) + noise.noise(p * 1.4 + V((seed, 0, 0))) * 0.7, 0), 1)
        c = mix(c, GRIME, dirt * t)
        streak = noise.noise(V((p.x * 2.6 + seed, p.y * 2.6, p.z * 0.45)))
        return mix(c, GRIME, 0.45 * min(max(streak * 3 - 0.2, 0), 1))
    return mat(PAINT, recolor(list(objects), f))


def nick(p, way, out, long=0.3, wide=0.05):
    """Lacquer knocked off an edge: two ragged slivers of bare metal that lie on the surface looking to `out`."""
    p, way, out = V(p), V(way).normalized(), V(out).normalized()
    side = out.cross(way).normalized()
    parts = []
    for shift, size in ((0, 1.0), (0.78, 0.42)):
        pts = [(-0.55, 0.1), (-0.15, -0.6), (0.5, -0.4), (0.25, 0.55)] if shift else [(-0.55, 0.1), (-0.2, -0.7), (0.5, -0.45), (0.3, 0.55), (-0.15, 0.3)]
        n = len(pts)
        m = p + way * shift * long - side * wide * shift * 0.8
        ring = [m + way * a * long * size + side * b * wide * 2 * size for a, b in pts]
        verts = [q + out * 0.014 for q in ring] + [q - out * 0.05 for q in ring]
        parts.append(make(verts, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], mix(STEEL, DARK, 0.55), name="Nick"))
    return parts


def strap(points, wide, color=None, thick=0.06, out=None):
    """Flat band along points; `out(p)` gives the direction its broad side looks to."""
    pts = [V(p) for p in points]
    verts, n = [], len(pts)
    for i, p in enumerate(pts):
        way = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        face = V(out(p) if callable(out) else out or (0, -1, 0))
        side = way.cross(face).normalized() * wide / 2
        face = side.cross(way).normalized()
        if face.dot(V(out(p) if callable(out) else out or (0, -1, 0))) < 0:
            face = -face
        verts += [p - side, p + side, p + side + face * thick, p - side + face * thick]
    faces = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(n - 1) for j in range(4)] + [(0, 1, 2, 3), tuple(range(4 * n - 4, 4 * n))]
    return make(verts, faces, color or RUBBER, name="Strap")


def cable(points, r, color=None, sides=5, steps=3):
    return k.tube([(*p, r) for p in points], color or RUBBER, sides=sides, steps=steps)


def crate(p, size, color, yaw=0.0, irons=True):
    """Transport case: worn shell with broken edges, a lid line, corner irons on the lid, two bands."""
    w, d, h = (q / 2 for q in size)
    c = 0.1
    out = [hull([(-h, w - 0.05, d - 0.05, c), (-h + 0.08, w, d, c), (h - 0.08, w, d, c), (h, w - 0.05, d - 0.05, c)], color, [DARK, mix(color, EARTH, 0.3), worn(color), color])]
    out += [hull([(h * 0.5 - 0.05, w + 0.03, d + 0.03, c), (h * 0.5 + 0.05, w + 0.03, d + 0.03, c)], DARK)]
    out += [box((sx * (w - 0.1), sy * (d - 0.1), h - 0.08), (0.26, 0.26, 0.22), STEEL, bevel=0) for sx in (-1, 1) for sy in (-1, 1) if irons]
    out += [box((sx * w * 0.45, 0, 0), (0.13, d * 2 + 0.1, h * 2 + 0.08), RUBBER, bevel=0) for sx in (-1, 1)]
    return put(out, p, yaw=yaw)


def vent(p, width, height, slats=3, yaw=0.0, pitch=0.0):
    """Air vent looking to -Y: thick frame, dark inside, slanted slats."""
    f = 0.08
    ring = [[(sx * (width / 2 + a), y, sz * (height / 2 + a)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, y in ((f, 0.08), (f, -0.1), (0, -0.1), (0, 0.0))]
    verts = [q for r in ring for q in r]
    faces = [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(3) for i in range(4)] + [(12, 13, 14, 15), (3, 2, 1, 0)]
    out = [make(verts, faces, STEEL, [STEEL] * 4 + [worn(STEEL)] * 4 + [STEEL] * 4 + [SOOT] * 4)]
    out += [box((0, -0.05, (-0.5 + (i + 0.5) / slats) * height), (width, 0.04, height / slats * 0.7), DARK, turn=(-35, 0, 0), bevel=0) for i in range(slats)]
    return put(out, p, yaw=yaw, pitch=pitch)


def hatch(p, width, height, yaw=0.0, pitch=0.0, color=None, latch=True):
    """Service lid on a wall looking to -Y, closed block with a latch."""
    out = [box((0, 0, 0), (width, 0.14, height), color or STEEL, bevel=0), box((0, -0.05, 0), (width - 0.14, 0.14, height - 0.14), worn(color or STEEL), bevel=0)]
    if latch:
        out.append(box((width * 0.28, -0.14, 0), (0.1, 0.1, 0.22), DARK, bevel=0))
    return put(out, p, yaw=yaw, pitch=pitch)


def buried(parts):
    """Drops faces that lie completely inside another closed part of the same rigid piece: nobody can see them, in no pose."""
    parts = flat(parts)
    ray = V((0.5377, 0.2713, 0.7983)).normalized()
    solids = []
    for ob in parts:
        points = [q.co for q in ob.data.vertices]
        low, high = [V([fn(p[i] for p in points) for i in range(3)]) for fn in (min, max)]
        ends = {}
        for p in ob.data.polygons:
            for e in p.edge_keys:
                ends[e] = ends.get(e, 0) + 1
        solids.append((low, high, k._tree_of(ob) if all(n == 2 for n in ends.values()) else None))

    def inside(p, solid):
        low, high, tree = solid
        if tree is None or any(p[i] < low[i] or p[i] > high[i] for i in range(3)):
            return False
        hits, start = 0, p
        while hits < 40:
            at_, _, _, far = tree.ray_cast(start, ray)
            if far is None:
                break
            hits, start = hits + 1, at_ + ray * 1e-4
        return hits % 2 == 1

    gone = 0
    for i, ob in enumerate(parts):
        mesh, dead = ob.data, []
        for p in mesh.polygons:
            ring = [mesh.vertices[q].co for q in p.vertices]
            tests = [p.center, *ring, *[(a + b) / 2 for a, b in zip(ring, ring[1:] + ring[:1])], *[(a + p.center) / 2 for a in ring]]
            tests = [q + p.normal * 0.006 for q in tests]
            if any(all(inside(q, solid) for q in tests) for j, solid in enumerate(solids) if j != i):
                dead.append(p.index)
        if dead:
            gone += sum(len(mesh.polygons[q].vertices) - 2 for q in dead)
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[q] for q in dead], context="FACES")
            bm.to_mesh(mesh)
            bm.free()
    print("BURIED", gone, "parts", len(parts), "not closed", [ob.name for ob, solid in zip(parts, solids) if solid[2] is None])
    return [ob for ob in parts if len(ob.data.polygons)]


def settle(parts):
    """Lays the chips of `nick` exactly on the lacquer below them."""
    parts = flat(parts)
    trees = [k._tree_of(ob) for ob in parts if ob.get("mat") == PAINT]
    for ob in parts:
        if ob.name.startswith("Nick"):
            n = len(ob.data.vertices) // 2
            for i in range(n):
                top, low = ob.data.vertices[i], ob.data.vertices[i + n]
                at_, way, _, far = min((t.find_nearest(top.co) for t in trees), key=lambda q: q[3])
                if far > 0.2:
                    print("ERROR chip far from the lacquer", [round(q, 2) for q in top.co], round(far, 2))
                top.co, low.co = at_ + way * 0.016, at_ - way * 0.04
            ob.data.update()
    return parts


def finish(body, head, legs, reach=0.7, dirt=1.6, seed=1):
    """Shades body, head and legs on their own and names the pieces. `legs`: {piece: parts}."""
    dust([q for q in flat(body) if q.get("mat", METAL) == METAL], 0, dirt, amount=0.5)
    out, body, head = {}, buried(settle(body)), buried(head)
    shaded = o.done(body, reach=reach, ground=0.03, shade=0.5)
    out.update(metal=shaded["metal"], paint=shaded["paint"])
    shaded = o.done(head, reach=reach * 0.85, ground=0.0, shade=0.42)
    out.update(metal_head=shaded["metal"], glow_head=shaded["glow"])
    for name, parts in legs.items():
        parts = buried(parts)
        dust(parts, 0, 1.3, amount=0.6)
        out[name] = o.done(parts, reach=reach, ground=0.03, shade=0.45)["metal"]
    return out


def facts(name, axis, hips, hand, top, body, **more):
    """`hips`: point of the left hip (the right one is its mirror image), or {"axle": point}, or None on tracks."""
    points = {"head_axis": anchor(axis)}
    if isinstance(hips, dict):
        points.update({n: anchor(p) for n, p in hips.items()})
    elif hips:
        points.update(hip_l=anchor(hips), hip_r=anchor((-hips[0], *hips[1:])))
    points.update(hand=anchor(hand, (0, -1, 0)), top=anchor(top), **{n: anchor(p) for n, p in more.items()})
    ANCHORS[name] = {"anchors": points, "colliders": [collider(*body)]}


# ---------------------------------------------------------------- 1 carrier

def bot_carrier():
    """Walks the crates from the landing field to the store: tracks, a fork in front, the load frame behind it. Silhouette: low, as wide as long, a stack."""
    body, paint = [], []
    belt = [(-2.35, 0.8), (-2.15, 1.28), (-1.7, 1.5), (1.6, 1.5), (2.05, 1.28), (2.25, 0.8), (1.75, 0.1), (-1.7, 0.1)]
    for s in (-1, 1):
        x = s * 1.7
        body.append(prism(belt, x - 0.45, x + 0.45, RUBBER, SOOT))
        for (y0, z0), (y1, z1) in zip(belt, belt[1:] + belt[:1]):
            long = math.hypot(y1 - y0, z1 - z0)
            n = max(round(long / 0.62), 1) if min(z0, z1) < 1.49 else 0  # nobody sees the top under the mudguard
            tilt = math.degrees(math.atan2(z1 - z0, y1 - y0))
            for i in range(n):
                t = (i + 0.5) / n
                body.append(box((x, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t), (0.98, 0.22, 0.2), mix(RUBBER, DARK, 0.5), (tilt, 0, 0), bevel=0))
        for y, z, r in ((-1.75, 0.82, 0.42), (-0.62, 0.52, 0.34), (0.5, 0.52, 0.34), (1.65, 0.82, 0.42)):
            body.append(turned([(r, 0.0), (r, 0.9), (r * 0.48, 0.84), (r * 0.36, 1.04)], (x, y, z), (x + s * 0.52, y, z), STEEL, 8, [STEEL, worn(STEEL), DARK, STEEL]))
        # mudguard, bent down at both ends
        line = [(-2.5, 1.5), (-2.2, 1.78), (1.95, 1.78), (2.3, 1.5), (2.3, 1.38), (1.9, 1.64), (-2.15, 1.64), (-2.5, 1.38)]
        guard = prism([(y, z + 0.06) for y, z in line], x - 0.52, x + 0.52, LAC)
        paint.append(guard)
        body += [nick((x + s * 0.5, y, 1.84), (0, 1, 0), (s, 0, 1), long) for y, long in ((-1.2 + 0.5 * s, 0.5),)]
    body += [hull([(0.55, 1.2, 1.9, 0.3), (0.8, 1.25, 2.1, 0.3), (1.75, 1.25, 2.1, 0.25), (1.9, 1.2, 2.0, 0.25)], DARK), box((0, -2.15, 1.25), (1.7, 0.22, 0.55), STEEL, bevel=0), box((0, 2.12, 1.3), (1.9, 0.2, 0.3), STEEL, bevel=0), box((0, 2.28, 1.3), (0.24, 0.2, 0.16), DARK, bevel=0)]
    # front hull with the shoulders
    cy = -0.95
    paint.append(hull([(1.95, 1.05, 0.72, 0.28, 0, cy), (2.3, 1.3, 0.85, 0.3, 0, cy), (3.0, 1.38, 0.9, 0.32, 0, cy), (3.45, 1.2, 0.82, 0.3, 0, cy), (3.62, 0.9, 0.62, 0.25, 0, cy)], LAC, [LAC_LOW, LAC, LAC, worn(LAC), LAC_LOW]))
    body += [hull([(1.85, 0.95, 0.66, 0.25, 0, cy), (2.0, 0.95, 0.66, 0.25, 0, cy)], DARK)] + vent((0.45, cy - 0.89, 2.65), 0.9, 0.5) + hatch((-0.55, cy - 0.89, 2.65), 0.7, 0.6)
    body += [nick((-1.2, cy - 0.74, 2.6), (0.1, 0, 1), (-1, -1, 0), 0.36), nick((1.05, cy - 0.78, 3.15), (0.3, 0, 1), (1, -1, 0.2), 0.34), nick((0.3, cy - 0.72, 3.5), (1, 0, 0), (0, -1, 1), 0.5)]
    # two arms carry one fork
    for s in (-1, 1):
        a, b, c = V((s * 1.62, cy, 3.0)), V((s * 2.0, -1.95, 2.45)), V((s * 1.05, -2.95, 1.95))
        body += [knuckle(a, 0.42, 0.62), bar(a, b, 0.46, DARK, depth=0.4), knuckle(b, 0.34, 0.56, (0, 0, 1), hub=False), bar(b, c, 0.34, BONE, depth=0.42), knuckle(c, 0.26, 0.5, (0, 0, 1))]
        body += piston(a + V((s * 0.1, -0.35, -0.38)), b.lerp(c, 0.35) - UP * 0.22, 0.09)
        body += [prism([(-3.15, 1.3), (-3.15, 2.35), (-3.28, 2.35), (-3.32, 1.42), (-4.35, 1.34), (-4.35, 1.28)], s * 0.8 - 0.22, s * 0.8 + 0.22, STEEL)]
    body += [box((0, -3.1, 2.15), (2.7, 0.2, 0.26), DARK, bevel=0), box((0, -3.1, 1.55), (2.3, 0.16, 0.2), DARK, bevel=0)]
    # load frame: ladder towards the head, two posts behind, low rails
    y0, y1 = 0.28, 2.35
    body += [box((0, (y0 + y1) / 2, 2.0), (2.6, y1 - y0 + 0.2, 0.16), STEEL, bevel=0)]
    for s in (-1, 1):
        body += [beam((s * 1.3, y0, 1.7), (s * 1.3, y0, 5.1), 0.17, DARK, bevel=0), beam((s * 1.3, y1, 1.7), (s * 1.3, y1, 3.5), 0.17, DARK, bevel=0), beam((s * 1.3, y0, 2.75), (s * 1.3, y1, 2.75), 0.12, STEEL, bevel=0), beam((s * 1.3, y0, 4.6), (s * 1.3, y1, 3.45), 0.12, STEEL, bevel=0)]
    body += [beam((-1.3, y0, z), (1.3, y0, z), 0.13, STEEL if z < 5 else DARK, bevel=0) for z in (4.5, 5.05)] + [beam((-1.3, y1, 2.75), (1.3, y1, 2.75), 0.12, STEEL, bevel=0)]
    body += crate((0.03, 1.33, 2.84), (2.3, 1.75, 1.5), mix(OLIVE, DARK, 0.35), irons=False) + crate((-0.38, 1.25, 4.06), (1.45, 1.4, 0.9), mix(CANVAS, C["bark"], 0.25), 5, False)
    body += [turned([(0, 0), (0.3, 0), (0.34, 0.06), (0.34, 0.94), (0.3, 1), (0, 1)], (0.78, 0.5, 3.94), (0.84, 2.15, 3.94), CANVAS, 8, [EARTH, CANVAS, CANVAS, CANVAS, CANVAS, EARTH])] + [turned([(0.37, 0), (0.37, 1)], (0.8, y, 3.94), (0.8, y + 0.1, 3.94), RUBBER, 8) for y in (0.85, 1.7)]
    # head: wide and flat, one large lens, a range finder beside it
    axis = V((0, cy, 3.72))
    fixed, head = neck(axis, 0.3, 0.26)
    body += fixed
    hz = axis.z + 0.62
    head += [hull([(hz - 0.38, 0.72, 0.5, 0.2, 0, cy), (hz - 0.25, 0.86, 0.6, 0.2, 0, cy), (hz + 0.2, 0.86, 0.6, 0.2, 0, cy), (hz + 0.36, 0.74, 0.5, 0.18, 0, cy)], BONE, [STEEL, BONE, worn(BONE), worn(BONE)]), box((0, cy - 0.18, hz + 0.42), (1.9, 1.1, 0.1), DARK, (-5, 0, 0), bevel=0)]
    head += lens((-0.3, cy - 0.58, hz - 0.02), 0.34, 0.34) + [box((0.48, cy - 0.64, hz - 0.02), (0.44, 0.2, 0.34), DARK, bevel=0), rod((0.48, cy - 0.7, hz), (0.48, cy - 0.8, hz), 0.11, SOOT, 7)]
    head += [box((0, cy + 0.62, hz - 0.03), (0.9, 0.16, 0.42), DARK, bevel=0)] + [box((s * 0.9, cy + 0.05, hz - 0.05), (0.14, 0.5, 0.34), STEEL, bevel=0) for s in (-1, 1)] + [rod((0.6, cy + 0.4, hz + 0.3), (0.66, cy + 0.5, hz + 1.15), 0.035, DARK, 4)]
    facts("bot_carrier", axis, None, (0, -3.85, 1.5), (0, cy, 5.6), ((0, -0.4, 2.5), (4.5, 5.2, 5.0)), load=(0, 1.3, 4.5))
    return finish(body + lac(*paint, low=1.3, high=2.6, seed=1), head, {})


# ---------------------------------------------------------------- 2 surveyor

def bot_surveyor():
    """Measures the ground before anybody builds on it. It is a walking tripod: clamped tube legs, the theodolite is its head. Silhouette: two stilts, a small box, staffs across the back."""
    body, paint = [], []
    hip = V((0.46, 0, 3.75))

    def leg(s):
        h, n, f = V((s * hip.x, 0, hip.z)), V((s * 0.72, -0.14, 1.95)), V((s * 0.98, 0, 0.14))
        side = V((0.16, 0, 0))
        out = [knuckle(h, 0.3, 0.34)]
        out += [beam(h + side * q, n + side * q, 0.13, BONE, depth=0.24, bevel=0) for q in (-1, 1)] + [box(h.lerp(n, 0.45), (0.42, 0.2, 0.16), DARK, bevel=0)]
        out += [rod(h.lerp(n, 0.5), n, 0.09, STEEL, 6), knuckle(n, 0.2, 0.52), box(n - UP * 0.22, (0.34, 0.34, 0.34), DARK, bevel=0), rod(n + V((0, -0.15, -0.24)), n + V((0, -0.42, -0.24)), 0.05, STEEL, 5), box(n + V((0, -0.44, -0.24)), (0.26, 0.06, 0.1), C["paint"], bevel=0)]
        out += [turned([(0.14, 0), (0.14, 0.62), (0.1, 0.64), (0.09, 1)], n - UP * 0.2, f + UP * 0.1, BONE, 8, [BONE, BONE, DARK, STEEL])]
        out += foot(f, 0.43, 0.15)
        return out

    body += [hull([(3.5, 0.2, 0.3, 0.1), (3.6, 0.22, 0.36, 0.12), (4.0, 0.22, 0.36, 0.12)], DARK), hull([(3.95, 0.4, 0.3, 0.1), (4.1, 0.46, 0.34, 0.1), (5.05, 0.46, 0.34, 0.1), (5.32, 0.28, 0.24, 0.08)], DARK)]
    for y, d in ((-0.28, -1), (0.28, 1)):  # lacquered front and back shell, the dark frame shows between them
        paint.append(hull([(4.08, 0.42, 0.18, 0.1, 0, y), (4.2, 0.5, 0.24, 0.12, 0, y), (4.95, 0.6, 0.26, 0.14, 0, y), (5.22, 0.52, 0.2, 0.1, 0, y)], LAC, [LAC_LOW, LAC, LAC, worn(LAC)]))
    body += hatch((0.12, -0.54, 4.66), 0.5, 0.42, pitch=-2) + [rod((-0.34, -0.5, 4.75), (-0.34, -0.58, 4.75), 0.1, DARK, 7), nick((-0.42, -0.5, 4.35), (0.1, 0, 1), (-1, -1, 0), 0.3), nick((0.48, 0.46, 5.0), (0, 0, 1), (1, 1, 0), 0.28)]
    body += [knuckle((0.6, 0.1, 4.35), 0.2, 0.2, color=C["paint"], hub=True), box((0.62, -0.1, 4.2), (0.1, 0.22, 0.1), STEEL, bevel=0)]  # measuring tape
    body += [rod((x, -0.5, z), (x, -0.56, z), 0.045, STEEL, 5) for x in (-0.34, 0.4) for z in (4.28, 4.98)]
    body += [rod((0, 0, 3.5), (0, 0, 2.75), 0.025, CANVAS, 4), turned([(0, 0), (0.11, 0.35), (0.12, 0.8), (0.05, 1), (0, 1)], (0, 0, 2.38), (0, 0, 2.8), GOLD, 7)]  # plumb bob
    # quiver across the back
    a, b = V((0.42, 0.78, 3.75)), V((-0.42, 0.9, 5.2))
    way = (b - a).normalized()
    body += [turned([(0, 0), (0.24, 0), (0.28, 0.05), (0.32, 0.97), (0.34, 1.0), (0.26, 1.0), (0.25, 0.9), (0, 0.9)], a, b, mix(OLIVE, DARK, 0.3), 9, [DARK, DARK, DARK, mix(OLIVE, DARK, 0.3), worn(OLIVE), SOOT, SOOT, SOOT])]
    for t in (0.22, 0.75):
        body += [turned([(0.335, 0), (0.335, 1)], a.lerp(b, t), a.lerp(b, t + 0.07), RUBBER, 9), box(V((0, 0.58, 0)) + UP * a.lerp(b, t).z + V((a.lerp(b, t).x * 0.6, 0, 0)), (0.2, 0.26, 0.2), DARK, bevel=0)]
    side = way.cross(V((0, 1, 0))).normalized()
    for dx, dy, long, kind in ((-0.1, 0.1, 2.5, 0), (0.1, 0.1, 2.2, 0), (-0.03, -0.12, 1.1, 1), (0.16, -0.05, 0.8, 1)):
        p = a.lerp(b, 0.6) + side * dx + V((0, dy, 0))
        if kind == 0:  # ranging rods, banded so that one sees them from afar
            n, e = 4, p + way * (long + 0.6)
            for i in range(n):
                body.append(rod(p.lerp(e, i / n), p.lerp(e, (i + 1) / n), 0.055, (BONE, C["paint"])[i % 2], 5))
            body.append(rod(e, e + way * 0.18, 0.05, STEEL, 5, 0.01))
        else:
            body.append(turned([(0, 0), (0.1, 0), (0.1, 1), (0.06, 1), (0.05, 0.95), (0, 0.95)], p, p + way * (long + 0.5), PAPER, 7, [PAPER, PAPER, PAPER, mix(PAPER, EARTH, 0.4), SOOT, SOOT]))
    # right arm reaches forward, the left one holds the field board
    a, b, c = V((-0.68, 0, 5.0)), V((-1.15, -0.25, 4.15)), V((-0.95, -1.15, 4.3))
    body += [knuckle(a, 0.2, 0.3), beam(a, b, 0.17, DARK, bevel=0), knuckle(b, 0.16, 0.26), beam(b, c, 0.15, BONE, bevel=0)] + claw(c, c - b, 0.72)
    a, b, c = V((0.68, 0, 5.0)), V((1.15, -0.2, 4.1)), V((0.72, -0.95, 4.16))
    body += [knuckle(a, 0.2, 0.3), beam(a, b, 0.17, DARK, bevel=0), knuckle(b, 0.16, 0.26), beam(b, c, 0.15, BONE, bevel=0), box(c + V((0, -0.08, 0.03)), (0.22, 0.26, 0.2), STEEL, bevel=0)]
    board = [box((0, 0, 0), (1.0, 0.76, 0.07), C["wood"], bevel=0), box((0.02, -0.03, 0.045), (0.86, 0.6, 0.03), PAPER, bevel=0), box((0, 0.33, 0.07), (0.4, 0.12, 0.08), STEEL, bevel=0)]
    board += [cable([(-0.34, -0.2, 0.065), (-0.1, 0.02, 0.065), (0.12, -0.08, 0.065), (0.34, 0.16, 0.065)], 0.012, C["teal_deep"], 3, 1), rod((0.44, -0.3, 0.07), (0.47, 0.12, 0.07), 0.03, C["paint"], 5)]
    body += put(board, c + V((-0.1, -0.42, 0.18)), pitch=24, yaw=-8)
    # head: levelling base with three screws, yoke, telescope
    axis = V((0, 0, 5.45))
    fixed, head = neck(axis, 0.16, 0.2)
    body += fixed
    head += put([lathe([(0, 0.14), (0.36, 0.14), (0.4, 0.2), (0.36, 0.26), (0, 0.26)], DARK, 9), hull([(0.4, 0.5, 0.3, 0.1), (0.62, 0.52, 0.32, 0.1)], BONE)] + [rod(at(d, 0.28, 0.24), at(d, 0.28, 0.42), 0.07, GOLD, 6) for d in (90, 210, 330)], axis)
    for s in (-1, 1):
        head += put([prism([(-0.28, 0.58), (0.28, 0.58), (0.18, 1.5), (-0.18, 1.5)], s * 0.47 - 0.09, s * 0.47 + 0.09, BONE, worn(BONE))], axis)
    head += put([box((0, 0, 1.56), (1.16, 0.24, 0.12), DARK, bevel=0), box((0, 0, 1.66), (0.6, 0.16, 0.12), RUBBER, bevel=0)], axis)
    eye = axis + UP * 1.06
    head += [knuckle(eye, 0.15, 1.22), knuckle(eye + V((0.64, 0, 0)), 0.33, 0.1, sides=10), box(eye + V((-0.62, 0, -0.1)), (0.14, 0.34, 0.42), DARK, bevel=0)]
    head += [turned([(0, 0), (0.13, 0), (0.15, 0.1), (0.15, 0.25), (0.24, 0.32), (0.27, 0.75), (0.27, 1), (0, 1)], eye + V((0, 0.82, 0)), eye - V((0, 0.55, 0)), BONE, 10, [SOOT, DARK, DARK, DARK, STEEL, BONE, worn(BONE), DARK])] + lens(eye - V((0, 0.5, 0)), 0.31, 0.32, 12)
    head += [rod(eye + V((0, -0.35, 0.34)), eye + V((0, 0.4, 0.34)), 0.055, DARK, 6)]
    facts("bot_surveyor", axis, hip, (-0.93, -1.75, 4.4), (0, 0, 7.7), ((0, 0.1, 3.6), (2.0, 1.6, 7.2)), board=c + V((-0.1, -0.42, 0.3)))
    return finish(body + lac(*paint, low=3.4, high=4.6, seed=2, dirt=0.4), head, {"leg_l": leg(1), "leg_r": leg(-1)}, reach=0.6)


# ---------------------------------------------------------------- 3 gardener

def seedling(p, size, rng, tone):
    """Small plant with closed, folded leaves."""
    out = [rod(p, V(p) + UP * 0.22 * size, 0.03 * size, tone, 3)]
    a0 = rng.uniform(0, 360)
    for i in range(4):
        d, e = at(a0 + i * 90 + rng.uniform(-15, 15), 1), at(a0 + i * 90 + 90, 1)
        root = V(p) + UP * (0.1 + 0.05 * i) * size
        long = size * rng.uniform(0.34, 0.5)
        m = root + d * long * 0.5 + UP * long * 0.45
        tip = root + d * long + UP * long * rng.uniform(0.35, 0.8)
        pts = [root, m + e * long * 0.24 + UP * 0.03, tip, m - e * long * 0.24 + UP * 0.03, m - UP * 0.05 * size]
        out.append(make(pts, [(0, 1, 3), (1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], tone, [mix(tone, C["bark_dark"], 0.3), tone, worn(tone), tone, tone]))
    return out


def bot_gardener():
    """Waters the trial beds and carries the trays out: tank on the back, a jointed spray arm over its head. Silhouette: bow legs, big drum, an arm like a crane."""
    rng = random.Random(3)
    body, paint = [], []
    hip = V((0.82, 0.05, 1.95))

    def leg(s):
        h, n, f = V((s * hip.x, hip.y, hip.z)), V((s * 1.3, -0.42, 1.25)), V((s * 1.12, 0.05, 0.16))
        out = [knuckle(h, 0.36, 0.44), bar(h, n, 0.4, BONE, depth=0.34, taper=0.88), knuckle(n, 0.27, 0.5), bar(f + UP * 0.3, n, 0.36, BONE, depth=0.4, taper=0.85)]
        out += piston(h + V((s * 0.1, 0.24, -0.1)), n.lerp(f, 0.55) + V((0, 0.2, 0)), 0.07)
        out += foot(f - UP * 0.02, 0.62, 0.26)
        return out

    body += [hull([(1.62, 0.5, 0.5, 0.18), (1.78, 0.62, 0.6, 0.2), (2.2, 0.62, 0.6, 0.2)], DARK), hull([(3.2, 0.9, 0.55, 0.2), (3.72, 0.62, 0.45, 0.2)], DARK)]
    paint += [hull([(2.08, 0.7, 0.58, 0.25, 0, -0.12), (2.3, 0.95, 0.74, 0.3, 0, -0.12), (2.95, 1.02, 0.78, 0.3, 0, -0.12), (3.35, 0.9, 0.68, 0.28, 0, -0.12), (3.5, 0.72, 0.52, 0.24, 0, -0.12)], LAC, [LAC_LOW, LAC, LAC, LAC, worn(LAC)])]
    # tank: pressed rings, filler cap, water gauge, straps to the frame
    ty = 1.28
    tone, low = mix(BONE, C["teal"], 0.22), mix(STEEL, C["teal_deep"], 0.4)
    body += [put(lathe([(0, 1.9), (0.6, 1.9), (0.85, 2.12), (0.85, 2.72), (0.8, 2.82), (0.85, 2.92), (0.85, 3.84), (0.8, 3.92), (0.85, 4.02), (0.82, 4.4), (0.5, 4.68), (0, 4.74)], tone, 10, [DARK, DARK, low, tone, low, worn(tone), tone, low, worn(tone), tone, worn(tone), tone]), (0, ty, 0))[0]]
    body += [put(lathe([(0, 4.55), (0.3, 4.55), (0.3, 4.86), (0, 4.92)], DARK, 8, [DARK, DARK, STEEL, DARK]), (-0.3, ty, 0))[0], box((-0.3, ty, 4.97), (0.44, 0.1, 0.1), STEEL, bevel=0)]
    for z in (2.81, 3.91):
        body.append(strap([V((0, ty, z)) + at(d, 0.82) for d in range(-30, 211, 30)], 0.14, RUBBER, 0.07, lambda p: p - V((0, ty, p.z))))
        body.append(box((0, 0.55, z), (1.3, 0.3, 0.2), DARK, bevel=0))
    body += [box((0.5, ty + 0.72, 3.35), (0.16, 0.14, 1.0), DARK, (0, 0, -35), bevel=0), box((0.53, ty + 0.765, 3.25), (0.08, 0.1, 0.66), mix(C["teal"], C["glow"], 0.25), (0, 0, -35), bevel=0)]
    # pump beside the tank, hose, spray arm
    body += [box((0.98, ty - 0.35, 2.45), (0.5, 0.62, 0.72), DARK, bevel=0.05), rod((0.98, ty - 0.35, 2.8), (0.98, ty - 0.35, 3.0), 0.16, STEEL, 8)]
    m0, m1, m2, m3 = V((0.92, 0.95, 3.0)), V((0.92, 0.95, 5.75)), V((0.8, -1.35, 6.75)), V((0.72, -2.15, 5.95))
    body += [beam(m0, m1, 0.24, DARK, bevel=0), box((0.86, 1.02, 3.91), (0.34, 0.34, 0.3), STEEL, bevel=0), box((0.86, 1.02, 2.81), (0.34, 0.34, 0.3), STEEL, bevel=0), knuckle(m1, 0.3, 0.4), bar(m1, m2, 0.24, BONE, depth=0.3, taper=0.75), knuckle(m2, 0.22, 0.34), beam(m2, m3, 0.17, BONE, bevel=0)]
    body += piston(m1 - V((0, -0.05, 0.95)) + V((0, -0.1, 0)), m1.lerp(m2, 0.42) - UP * 0.1, 0.075)
    d = (m3 - m2).normalized()
    body += [turned([(0.11, 0.1), (0.36, 0.85), (0.38, 1), (0.31, 1.0), (0, 0.93)], m3 - d * 0.05, m3 + d * 0.55, STEEL, 9, [DARK, STEEL, GOLD, GOLD, SOOT])]
    body += [cable([(0.98, ty - 0.35, 2.98), (1.2, 0.95, 3.5), (1.12, 1.05, 5.2), (1.14, 0.75, 6.2), (1.02, -0.3, 6.5), (1.0, -1.3, 6.98), (0.86, -1.95, 6.5), (0.74, -2.05, 6.12)], 0.075, C["teal_deep"], 4, 2)]
    # tray with seedlings in both hands
    tz = 2.72
    for s in (-1, 1):
        a, b, c = V((s * 1.12, -0.15, 3.2)), V((s * 1.55, -0.55, 2.4)), V((s * 1.02, -1.5, 2.62))
        body += [knuckle(a, 0.28, 0.4), beam(a, b, 0.24, DARK, bevel=0), knuckle(b, 0.2, 0.34), beam(b, c, 0.2, BONE, bevel=0), box(c + V((s * 0.02, -0.2, 0.02)), (0.2, 0.6, 0.28), DARK, bevel=0)]
    tray = [box((0, 0, 0), (1.9, 1.15, 0.12), DARK, bevel=0)] + [box((0, y, 0.12), (1.96, 0.1, 0.3), STEEL, bevel=0) for y in (-0.56, 0.56)] + [box((x, 0, 0.12), (0.1, 1.06, 0.3), STEEL, bevel=0) for x in (-0.94, 0.94)] + [box((0, 0, 0.12), (1.8, 1.05, 0.2), mix(EARTH, C["bark_dark"], 0.5), bevel=0)]
    for i, x in enumerate((-0.6, 0, 0.6)):
        for j, y in enumerate((-0.27, 0.27)):
            tray += seedling((x + rng.uniform(-0.05, 0.05), y, 0.2), rng.uniform(0.95, 1.45), rng, mix(OLIVE, (C["teal"], C["moss"] if "moss" in C else OLIVE)[(i + j) % 2], 0.35))
    body += put(tray, (0, -1.92, tz), pitch=-3)
    # hand tools on the left flank, soil splashes on the lacquer
    body += [box((-1.0, 0.18, 2.95), (0.12, 0.6, 0.12), DARK, bevel=0), rod((-1.1, 0.05, 2.9), (-1.1, 0.05, 2.5), 0.06, C["wood"], 6), prism([(-0.05, 2.5), (0.15, 2.5), (0.19, 2.2), (0.05, 1.98), (-0.09, 2.2)], -1.13, -1.07, STEEL), rod((-1.1, 0.35, 2.9), (-1.1, 0.35, 2.5), 0.06, C["wood"], 6)] + [rod((-1.1, 0.35 + q, 2.5), (-1.1, 0.35 + q * 1.2, 2.1), 0.025, STEEL, 4) for q in (-0.09, 0, 0.09)] + [box((-1.1, 0.35, 2.5), (0.06, 0.26, 0.06), STEEL, bevel=0)]
    body += vent((0.45, -0.9, 2.75), 0.55, 0.4, 2) + [nick((-0.86, -0.7, 3.1), (0.1, 0, 1), (-1, -1, 0), 0.34), nick((-0.3, -0.72, 3.4), (1, 0, 0), (0, -1, 1), 0.4)]
    # head: drum housing that looks down at the beds, under a rain shield against its own spray
    axis = V((0, -0.3, 3.82))
    fixed, head = neck(axis, 0.3, 0.22)
    body += fixed
    case = [hull([(-0.36, 0.46, 0.5, 0.18), (-0.22, 0.56, 0.58, 0.2), (0.26, 0.52, 0.55, 0.2), (0.4, 0.38, 0.42, 0.16)], BONE, [STEEL, BONE, BONE, worn(BONE)]), prism([(-0.95, 0.36), (-0.98, 0.43), (-0.86, 0.5), (0.72, 0.66), (0.78, 0.6), (0.7, 0.54), (-0.8, 0.38)], -0.68, 0.68, STEEL), box((0, 0.05, 0.47), (0.5, 0.6, 0.16), DARK, bevel=0)]
    case += lens((0, -0.54, 0), 0.34, 0.38) + [box((0, 0.58, 0), (0.56, 0.18, 0.4), DARK, bevel=0)] + [rod((s * 0.52, 0.05, 0), (s * 0.66, 0.05, 0), 0.17, DARK, 8) for s in (-1, 1)] + [rod((-0.62, 0.05, 0), (-0.66, -0.62, -0.3), 0.03, STEEL, 4), box((-0.66, -0.64, -0.31), (0.09, 0.14, 0.09), GOLD, bevel=0)]
    head += put(case, axis + UP * 0.62, pitch=9)
    facts("bot_gardener", axis, hip, (0, -2.5, 2.9), (0, -0.3, 5.1), ((0, 0.2, 2.6), (2.9, 3.6, 5.2)), spray=m3 + d * 0.55)
    return finish(body + lac(*paint, low=1.9, high=3.3, seed=5, dirt=0.75), head, {"leg_l": leg(1), "leg_r": leg(-1)}, dirt=2.3)


# ---------------------------------------------------------------- 4 mechanic

def spanner(a, b, r, color=None):
    """Ring spanner."""
    a, b = V(a), V(b)
    c = color or STEEL
    return [beam(a, b, r * 0.6, c, depth=0.07, bevel=0), knuckle(b, r, 0.11, (0, 1, 0), c, SOOT, 6)]


def bot_mechanic():
    """Repairs landers: the right arm is a hoist with a clamp, the left one holds the torch, the welding visor is flipped up. Silhouette: lopsided, one huge arm, stout legs."""
    body, paint = [], []
    hip = V((0.78, 0.1, 1.85))

    def leg(s):
        h, f = V((s * hip.x, hip.y, hip.z)), V((s * 0.95, 0, 0))
        out = [knuckle(h, 0.46, 0.5), hull([(1.1, 0.3, 0.32, 0.1, f.x, 0.02), (1.75, 0.26, 0.3, 0.1, h.x + s * 0.04, 0.08)], DARK), knuckle((f.x, -0.02, 1.1), 0.34, 0.74, hub=False)]
        out += [hull([(0.34, 0.5, 0.52, 0.16, f.x, 0), (0.55, 0.46, 0.48, 0.15, f.x, 0), (0.98, 0.36, 0.4, 0.12, f.x, 0)], BONE, [STEEL, BONE, worn(BONE)]), hull([(0, 0.52, 0.78, 0.18, f.x, -0.1), (0.2, 0.54, 0.8, 0.18, f.x, -0.1), (0.42, 0.42, 0.55, 0.16, f.x, 0)], RUBBER, [EARTH, RUBBER, DARK])]
        out += [hull([(0.06, 0.45, 0.2, 0.1, f.x, -0.78), (0.3, 0.4, 0.16, 0.1, f.x, -0.72)], STEEL)] + piston((f.x + s * 0.2, 0.36, 1.68), (f.x + s * 0.2, 0.44, 0.7), 0.08)
        return out

    body += [hull([(1.5, 0.45, 0.5, 0.15, 0, 0.1), (1.7, 0.5, 0.6, 0.18, 0, 0.1), (2.15, 0.5, 0.6, 0.18, 0, 0.1)], DARK), hull([(2.05, 0.86, 0.66, 0.24, 0, 0.05), (2.35, 0.92, 0.7, 0.24, 0, 0.03), (2.75, 0.92, 0.7, 0.24)], DARK, [DARK, STEEL, DARK])]
    paint += [hull([(2.55, 1.02, 0.78, 0.3, 0, -0.02), (2.8, 1.2, 0.9, 0.32, 0, -0.05), (3.6, 1.42, 1.0, 0.36, 0, -0.14), (4.05, 1.3, 0.92, 0.34, 0, -0.16), (4.25, 1.0, 0.7, 0.3, 0, -0.16)], LAC, [LAC_LOW, LAC, LAC, worn(LAC), LAC_LOW])]
    body += vent((-0.5, -1.08, 3.3), 0.75, 0.6, 3, pitch=-6) + hatch((0.55, -1.07, 3.3), 0.75, 0.62, pitch=-6)
    body += [nick((-1.12, -0.82, 3.1), (0.1, 0, 1), (-1, -1, 0), 0.34), nick((0.35, -1.0, 4.12), (1, 0, 0), (0, -1, 1), 0.5)]
    # right arm: hoist
    a, b, c = V((-1.85, -0.12, 3.65)), V((-2.45, -0.15, 2.45)), V((-2.25, -1.55, 1.95))
    paint += put([hull([(-0.2, 0.55, 0.62, 0.2), (0.15, 0.58, 0.66, 0.22), (0.5, 0.42, 0.48, 0.18), (0.62, 0.25, 0.3, 0.12)], LAC, [LAC_LOW, LAC, worn(LAC), LAC])], a + V((-0.12, 0, 0.12)), roll=-14)
    body += [knuckle(a, 0.5, 0.95), bar(a, b, 0.56, DARK, depth=0.5), knuckle(b, 0.48, 0.72, sides=12)]
    d = (c - b).normalized()
    fore = [hull([(-0.42, 0.34, 0.34, 0.1), (-0.2, 0.46, 0.46, 0.14), (0.75, 0.5, 0.5, 0.16), (1.02, 0.36, 0.36, 0.12), (1.3, 0.3, 0.3, 0.1)], BONE, [STEEL, BONE, worn(BONE), STEEL, DARK]), rod((0, 0, 1.2), (0, 0, 1.5), 0.42, DARK, 10), rod((0, 0, 1.5), (0, 0, 1.6), 0.5, STEEL, 10)]
    for q in (0, 120, 240):  # clamp
        e0, e1, e2 = at(q + 90, 0.36, 1.55), at(q + 90, 0.62, 2.05), at(q + 90, 0.24, 2.62)
        fore += [beam(e0, e1, 0.24, STEEL, bevel=0), beam(e1, e2, 0.22, DARK, bevel=0, taper=0.6)]
    fore += [box((0, 0.52, 0.3), (0.44, 0.14, 0.9), DARK, bevel=0)]
    m = Matrix.Translation(b + d * 0.35) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    for ob in fore:
        ob.data.transform(m)
    body += fore + piston(a + V((-0.1, -0.5, -0.25)), b + d * 0.95 + V((-0.1, -0.1, 0.5)), 0.11) + [cable([(-1.3, 0.72, 3.5), (-2.0, 0.75, 3.1), (-2.75, 0.5, 2.5), (-2.72, -0.15, 2.35)], 0.075, RUBBER, 5, 2)]
    # left arm with the torch, its hose goes to the bottle
    a, b, c = V((1.62, -0.1, 3.6)), V((2.1, -0.15, 2.65)), V((1.75, -1.2, 2.75))
    body += [knuckle(a, 0.34, 0.55), beam(a, b, 0.28, DARK, bevel=0), knuckle(b, 0.24, 0.4), bar(b, c, 0.24, BONE), box(c + V((0, -0.12, 0)), (0.3, 0.34, 0.32), DARK, bevel=0)]
    body += [rod(c + V((0, -0.25, -0.15)), c + V((-0.02, -0.2, 0.42)), 0.1, RUBBER, 7), rod(c + V((-0.02, -0.2, 0.4)), c + V((-0.05, -0.75, 0.62)), 0.05, GOLD, 5), rod(c + V((-0.05, -0.75, 0.62)), c + V((-0.06, -0.98, 0.5)), 0.07, SOOT, 6, 0.04)]
    body += [cable([c + V((0, -0.24, -0.14)), (1.95, -1.1, 2.2), (2.35, -0.1, 2.15), (1.75, 0.95, 2.3), (1.0, 1.45, 3.2), (1.02, 1.5, 4.2), (0.72, 1.4, 4.62)], 0.06, C["paint"], 4, 2)]
    # back: gas bottle in a cradle, tool roll beside it
    body += [hull([(2.3, 1.0, 0.14, 0.05, 0, 0.92), (4.05, 1.15, 0.14, 0.05, 0, 0.92)], DARK)]
    body += [put(lathe([(0, 2.15), (0.34, 2.15), (0.38, 2.25), (0.38, 4.0), (0.28, 4.25), (0.12, 4.4), (0, 4.46)], mix(C["teal"], DARK, 0.25), 8, [DARK, DARK, mix(C["teal"], DARK, 0.4), mix(C["teal"], DARK, 0.1), BONE, STEEL, STEEL]), (0.62, 1.38, 0))[0], rod((0.62, 1.38, 4.42), (0.62, 1.38, 4.72), 0.1, GOLD, 6), knuckle((0.62, 1.38, 4.78), 0.16, 0.1, (0, 0, 1), C["paint"])]
    body += [strap([(0.1, 1.05, z), (0.24, 1.55, z), (0.5, 1.78, z), (0.74, 1.78, z), (1.0, 1.55, z), (1.12, 1.05, z)], 0.14, RUBBER, 0.06, lambda p: p - V((0.62, 1.38, p.z))) for z in (2.7, 3.65)] + [box((0.62, 1.35, 2.15), (0.8, 0.9, 0.14), DARK, bevel=0)]
    body += [box((-0.52, 1.14, 3.15), (0.98, 0.16, 1.5), CANVAS, bevel=0), box((-0.52, 1.24, 2.72), (1.02, 0.12, 0.5), mix(CANVAS, EARTH, 0.35), bevel=0), turned([(0, 0), (0.17, 0), (0.17, 1), (0, 1)], (-1.04, 1.2, 3.98), (0.0, 1.2, 3.98), mix(CANVAS, EARTH, 0.15), 8)]
    for i, (x, z, r) in enumerate(((-0.86, 3.5, 0.1), (-0.6, 3.64, 0.13), (-0.34, 3.42, 0.09))):
        body += spanner((x, 1.29, 2.6), (x, 1.29, z), r)
    body += [rod((-0.14, 1.28, 2.6), (-0.14, 1.28, 3.1), 0.03, STEEL, 5), rod((-0.14, 1.28, 3.05), (-0.14, 1.28, 3.45), 0.07, C["paint"], 5)]
    # belt pouches
    body += [box((s * 0.95, -0.25, 2.3), (0.3, 0.6, 0.5), mix(CANVAS, C["bark"], 0.5), (0, 0, 0), bevel=0) for s in (-1, 1)] + [box((s * 0.98, -0.25, 2.5), (0.32, 0.64, 0.14), C["bark_dark"], bevel=0) for s in (-1, 1)]
    # head: sunk between the shoulders, visor up
    axis = V((0, -0.35, 4.32))
    fixed, head = neck(axis, 0.24, 0.28)
    body += fixed
    hz = axis.z + 0.6
    head += put([hull([(-0.4, 0.5, 0.5, 0.18), (-0.25, 0.62, 0.62, 0.22), (0.2, 0.62, 0.6, 0.22), (0.38, 0.45, 0.42, 0.18)], BONE, [STEEL, BONE, BONE, worn(BONE)])] + lens((0.02, -0.58, -0.02), 0.38, 0.36) + [box((0, 0.62, -0.05), (0.7, 0.16, 0.4), DARK, bevel=0)], (0, axis.y, hz))
    head += [knuckle((0, axis.y, hz + 0.1), 0.18, 1.42)] + [beam((s * 0.72, axis.y, hz + 0.1), (s * 0.74, axis.y - 0.36, hz + 0.92), 0.1, DARK, depth=0.18, bevel=0) for s in (-1, 1)]
    shield = []  # curved plate with a dark window, hinged at the temples
    rows = [[(x, -0.05 - 0.3 * (1 - (x / 0.78) ** 2), z) for z in (-0.45, -0.15, 0.3, 0.62)] for x in (-0.78, -0.45, 0, 0.45, 0.78)]
    shield += [cloth(rows, 0.09, STEEL, lambda i, j: worn(STEEL) if i in (0, 1) or j in (0, 1) else STEEL), box((0, -0.36, 0.1), (0.72, 0.12, 0.34), SOOT, bevel=0), box((0, -0.35, 0.1), (0.84, 0.1, 0.46), DARK, bevel=0)]
    head += put(shield, (0, axis.y - 0.3, hz + 0.85), pitch=-62)
    facts("bot_mechanic", axis, hip, b + d * 2.9, (0, -0.35, 6.3), ((-0.2, 0.1, 2.5), (4.2, 2.6, 5.0)), torch=c + V((-0.06, -1.0, 0.5)))
    return finish(body + lac(*paint, low=2.3, high=3.6, seed=9, dirt=0.65), head, {"leg_l": leg(1), "leg_r": leg(-1)}, dirt=2.0)


# ---------------------------------------------------------------- 5 trader

def bot_trader():
    """Market on two legs: a chest of drawers as its body, a folding roof over it, scales in the hand. Silhouette: a cabinet under an awning."""
    rng = random.Random(5)
    body, paint = [], []
    hip = V((0.62, 0.05, 1.6))

    def leg(s):
        h = V((s * hip.x, hip.y, hip.z))
        out = [knuckle(h, 0.38, 0.46), bar(h, (s * 0.72, -0.08, 0.95), 0.4, BONE, depth=0.44, taper=0.72), knuckle((s * 0.72, -0.08, 0.92), 0.26, 0.5), rod((s * 0.74, -0.06, 0.85), (s * 0.76, 0, 0.3), 0.19, STEEL, 8)]
        out += [hull([(0, 0.44, 0.62, 0.18, s * 0.76, -0.06), (0.16, 0.44, 0.62, 0.18, s * 0.76, -0.06), (0.36, 0.26, 0.32, 0.12, s * 0.76, 0)], RUBBER, [EARTH, RUBBER, DARK])]
        return out

    w, y0, y1, z0, z1 = 1.28, -0.85, 0.85, 1.95, 4.25
    body += [hull([(1.35, 0.3, 0.45, 0.12), (1.5, 0.36, 0.55, 0.15), (2.0, 0.36, 0.55, 0.15)], DARK), box((0, 0, 2.02), (2.5, 1.66, 0.2), DARK, bevel=0), box((0, 0.02, 3.1), (2.44, 1.6, 2.2), mix(C["bark_dark"], DARK, 0.4), bevel=0)]
    # lacquered carcass: cheeks, top, back with a pressed frame
    for s in (-1, 1):
        paint.append(box((s * w, 0, 3.12), (0.14, 1.8, 2.34), LAC, bevel=0, cuts=2))
        paint.append(box((s * (w + 0.06), 0, 3.12), (0.1, 1.3, 1.8), LAC_LOW, bevel=0, cuts=1))
        body += [nick((s * (w + 0.07), y0 + 0.07, z), (0, 0, 1), (s, 0, 0), 0.34) for z in ((2.3, 3.8) if s > 0 else (3.3,))]
    paint += [hull([(4.2, 1.36, 0.92, 0.1), (4.32, 1.36, 0.92, 0.1), (4.42, 1.24, 0.8, 0.1)], LAC, [LAC, worn(LAC), LAC]), box((0, 0.9, 3.12), (2.42, 0.1, 2.3), LAC, bevel=0, cuts=1)]
    # drawers: no two woods are the same, one is pulled out
    woods = (C["wood"], mix(C["bark"], RUST, 0.25), mix(C["wood"], CANVAS, 0.35), mix(C["bark"], DARK, 0.25))
    rows = ((2.14, 0.58, 2), (2.74, 0.48, 3), (3.24, 0.42, 3), (3.68, 0.42, 4))
    for j, (z, h, n) in enumerate(rows):
        dw = 2.36 / n
        for i in range(n):
            x, out = -1.18 + dw * (i + 0.5), 0.5 if (i, j) == (1, 2) else 0.0
            c = o.tint(woods[rng.randrange(4)], rng, 0.1)
            body.append(box((x, y0 - 0.02 - out / 2, z + h / 2), (dw - 0.07, 0.16 + out, h - 0.07), c, bevel=0))
            if out:
                body.append(box((x, y0 - 0.32, z + h - 0.05), (dw - 0.17, 0.36, 0.05), mix(OLIVE, EARTH, 0.3), bevel=0))
            body += [box((x + q * dw * 0.2, y0 - 0.14 - out, z + h / 2), (0.09 if n > 2 else 0.3, 0.1, 0.09), GOLD, bevel=0) for q in ((0,) if n > 2 else (0,))]
    # back: bed rolls, kettle, a flat case
    for z, r, c in ((3.95, 0.27, CANVAS), (3.42, 0.25, mix(C["teal"], CANVAS, 0.3))):
        body.append(turned([(0, 0), (r, 0.0), (r, 1), (0, 1)], (-1.12, 1.24, z), (1.12, 1.24, z), c, 9, [EARTH, c, c, EARTH]))
    body += [strap([(x, 0.98, 4.27), (x, 1.36, 4.24), (x, 1.55, 3.95), (x, 1.51, 3.3), (x, 0.98, 3.12)], 0.14, RUBBER, 0.05, (0, 1, 0.01)) for x in (-0.72, 0.72)]
    body += [hull([(2.03, 0.7, 0.2, 0.06, 0.35, 1.18), (2.1, 0.75, 0.25, 0.08, 0.35, 1.18), (2.9, 0.75, 0.25, 0.08, 0.35, 1.18), (2.97, 0.7, 0.2, 0.06, 0.35, 1.18)], mix(OLIVE, DARK, 0.35), [DARK, mix(OLIVE, DARK, 0.45), worn(mix(OLIVE, DARK, 0.35)), mix(OLIVE, DARK, 0.35)]), box((0.35, 1.45, 2.72), (0.3, 0.08, 0.16), STEEL, bevel=0), rod((-0.78, 1.0, 2.95), (-0.78, 1.35, 2.95), 0.05, STEEL, 5)]
    body += put([lathe([(0, 0), (0.24, 0), (0.28, 0.12), (0.24, 0.34), (0.12, 0.42), (0, 0.44)], RUST, 9, [SOOT, SOOT, RUST, RUST, STEEL, STEEL]), cable([(-0.22, 0, 0.32), (-0.2, 0, 0.6), (0, 0, 0.68), (0.2, 0, 0.6), (0.22, 0, 0.32)], 0.03, STEEL, 4, 1), rod((0.2, 0, 0.18), (0.42, 0, 0.36), 0.05, RUST, 5)], (-0.78, 1.24, 2.28))
    # folding roof on two posts
    for s in (-1, 1):
        body += [beam((s * 1.2, 0.98, 2.3), (s * 1.2, 0.98, 6.55), 0.16, DARK, bevel=0), box((s * 1.2, 0.98, 4.2), (0.28, 0.26, 0.3), STEEL, bevel=0), beam((s * 1.2, 0.98, 5.35), (s * 1.45, -1.35, 6.28), 0.1, STEEL, bevel=0), box((s * 1.2, 0.98, 5.35), (0.24, 0.24, 0.24), STEEL, bevel=0)]
    body += [beam((-1.9, 0.98, 6.5), (1.9, 0.98, 6.5), 0.14, DARK, bevel=0), beam((-1.9, -1.35, 6.3), (1.9, -1.35, 6.3), 0.12, DARK, bevel=0)]
    line = [(1.75, 6.2), (1.35, 6.62), (0.5, 6.85), (-0.55, 6.79), (-1.45, 6.5), (-2.05, 6.15)]
    n = 6
    for i in range(n):  # six sheet slats, each with a lip, the front ends hang a little uneven
        x0, x1 = -2.1 + 4.2 * i / n, -2.1 + 4.2 * (i + 1) / n
        drop = (0, 0.07)[i % 2]
        slat = prism([(y, z + 0.03 * (i % 2)) for y, z in line] + [(-2.12, 5.86 - drop), (-2.02, 5.86 - drop)] + [(y * 0.97, z - 0.1 + 0.03 * (i % 2)) for y, z in line[::-1][1:]], x0 - 0.03 * (i % 2), x1 + 0.03 * (i % 2), LAC if i % 2 else rgb(168, 164, 156))
        paint.append(slat)
    # lamp under the front edge
    body += [rod((1.5, -1.45, 6.25), (1.5, -1.45, 5.95), 0.025, STEEL, 4)] + put([lathe([(0, 0.27), (0.27, 0.27), (0.06, 0.48), (0, 0.48)], DARK, 7, [DARK, worn(DARK), DARK, DARK]), lathe([(0, 0), (0.14, 0), (0.19, 0.12), (0.17, 0.29), (0, 0.29)], AMBER, 7, [DARK, DARK, AMBER, AMBER, AMBER])], (1.5, -1.45, 5.48))
    # right hand: balance; left hand: open palm
    a, b, c = V((-1.55, -0.2, 3.9)), V((-2.1, -0.5, 3.05)), V((-1.72, -1.5, 3.45))
    body += [knuckle(a, 0.27, 0.4), beam(a, b, 0.24, DARK, bevel=0), knuckle(b, 0.2, 0.34), beam(b, c, 0.2, BONE, bevel=0), box(c + V((0.0, -0.1, 0)), (0.3, 0.3, 0.26), DARK, bevel=0)]
    top = c + V((0, -0.14, 1.05))
    body += [rod(c + V((0, -0.14, -0.2)), top, 0.05, GOLD, 6), rod(top + V((0, 0, 0)), top + UP * 0.16, 0.08, GOLD, 6), beam(top + V((-0.72, 0, 0.1)), top + V((0.72, 0, -0.02)), 0.09, GOLD, bevel=0)]
    for s, dz in ((-1, 0.1), (1, -0.02)):
        q = top + V((s * 0.7, 0, dz))
        pan = q - UP * 0.72
        body += [rod(q, pan + at(d, 0.28, 0.04), 0.018, STEEL, 3) for d in (30, 150, 270)] + put(lathe([(0, -0.06), (0.18, -0.05), (0.31, 0.05), (0.27, 0.06), (0, 0.0)], GOLD, 9, [STEEL, STEEL, GOLD, GOLD, STEEL]), pan)
    body += [box(top + V((-0.7, 0, -0.52)), (0.2, 0.2, 0.18), RUST, (0, 0, 20), bevel=0), rod(top + V((0.66, 0, -0.74)), top + V((0.66, 0, -0.56)), 0.09, STEEL, 7)]
    a, b, c = V((1.55, -0.2, 3.9)), V((2.1, -0.4, 3.0)), V((1.6, -1.4, 2.85))
    body += [knuckle(a, 0.27, 0.4), beam(a, b, 0.24, DARK, bevel=0), knuckle(b, 0.2, 0.34), beam(b, c, 0.2, BONE, bevel=0)] + claw(c, (c - b) + V((0, 0, 0.1)), 0.85)
    # head
    axis = V((0, -0.3, 4.52))
    fixed, head = neck(axis, 0.24, 0.24)
    body += fixed
    hz = axis.z + 0.62
    head += put([hull([(-0.42, 0.34, 0.4, 0.14), (-0.28, 0.5, 0.54, 0.18), (0.24, 0.5, 0.54, 0.18), (0.4, 0.36, 0.4, 0.14)], BONE, [STEEL, BONE, BONE, worn(BONE)])] + lens((-0.06, -0.5, 0.02), 0.32, 0.36), (0, axis.y, hz))
    # jeweller's loupe on a hinge, a card with prices is not needed: it knows them
    head += put([rod((0.5, -0.1, 0.12), (0.62, -0.1, 0.12), 0.12, DARK, 7), beam((0.6, -0.1, 0.12), (0.6, -0.82, 0.3), 0.07, STEEL, bevel=0), turned([(0.13, 0), (0.17, 1), (0.13, 1), (0, 0.7)], (0.6, -0.72, 0.38), (0.6, -0.98, 0.38), GOLD, 7, [DARK, GOLD, GOLD, SOOT]), box((0, 0.55, 0), (0.6, 0.14, 0.4), DARK, bevel=0), rod((-0.4, 0.2, 0.3), (-0.46, 0.3, 0.9), 0.035, DARK, 4)], (0, axis.y, hz))
    facts("bot_trader", axis, hip, c + V((-0.2, -0.65, 0.05)), (0, -0.3, 7.2), ((0, 0, 3.5), (3.2, 2.4, 7.0)), lamp=(1.5, -1.45, 5.65), scales=top)
    return finish(body + lac(*paint, low=1.8, high=3.0, seed=12, dirt=0.5), head, {"leg_l": leg(1), "leg_r": leg(-1)})


# ---------------------------------------------------------------- 6 marshal

def paddle(p, way, face=(0, -1, 0)):
    """Signal lamp: grip, round housing with an amber pane on both sides, hood."""
    out = [rod((0, 0, -0.28), (0, 0, 0.3), 0.085, RUBBER, 7), rod((0, 0, 0.28), (0, 0, 0.42), 0.13, STEEL, 7)]
    disc = lathe([(0, -0.13), (0.34, -0.12), (0.38, -0.16), (0.47, -0.12), (0.47, 0.12), (0.38, 0.16), (0.34, 0.12), (0, 0.13)], DARK, 12, [mix(AMBER, (1, 1, 0.9), 0.3), AMBER, DARK, worn(DARK), worn(DARK), DARK, AMBER, mix(AMBER, (1, 1, 0.9), 0.3)])
    out += put(disc, (0, 0, 0.84), pitch=90) + [box((0, s * 0.17, 0.84), (0.68, 0.03, 0.05), DARK, bevel=0) for s in (-1, 1)]
    z = V(way).normalized()
    y = -(V(face) - z * V(face).dot(z)).normalized()
    m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    for ob in out:
        ob.data.transform(Matrix.Translation(p) @ m)
    return out


def bot_marshal():
    """Brings the landers down: two signal lamps, a beacon on its head, reflecting bands. Silhouette: upright, one arm up, one out."""
    body, paint = [], []
    hip = V((0.44, 0.02, 2.95))

    def leg(s):
        h, n, f = V((s * hip.x, hip.y, hip.z)), V((s * 0.52, -0.1, 1.72)), V((s * 0.58, 0.02, 0.3))
        out = [knuckle(h, 0.32, 0.4), bar(h, n, 0.36, DARK, depth=0.4, taper=0.85), knuckle(n, 0.24, 0.44)]
        out += [hull([(0.42, 0.24, 0.3, 0.1, f.x, 0.02), (0.7, 0.28, 0.34, 0.11, f.x - s * 0.01, 0), (1.45, 0.2, 0.24, 0.08, n.x, -0.07), (1.62, 0.16, 0.18, 0.06, n.x, -0.09)], BONE, [STEEL, BONE, worn(BONE), STEEL]), box((f.x - s * 0.01, -0.02, 1.0), (0.54, 0.64, 0.14), C["paint"], bevel=0)]
        out += [hull([(0, 0.34, 0.56, 0.14, f.x, -0.14), (0.18, 0.34, 0.56, 0.14, f.x, -0.14), (0.46, 0.22, 0.28, 0.1, f.x, 0.02)], RUBBER, [EARTH, RUBBER, DARK])] + piston((f.x, 0.3, 1.85), (f.x, 0.36, 0.75), 0.06)
        return out

    body += [hull([(2.6, 0.21, 0.3, 0.1), (2.75, 0.23, 0.4, 0.12), (3.25, 0.23, 0.4, 0.12)], DARK), hull([(3.15, 0.5, 0.38, 0.14), (3.6, 0.52, 0.4, 0.14), (3.9, 0.6, 0.4, 0.14)], DARK, [DARK, STEEL, DARK])]
    paint += [hull([(3.55, 0.62, 0.46, 0.18), (3.72, 0.7, 0.52, 0.2), (4.5, 0.96, 0.6, 0.22), (4.8, 0.86, 0.52, 0.2), (4.92, 0.6, 0.4, 0.16)], LAC, [LAC_LOW, LAC, LAC, worn(LAC), LAC_LOW])]
    for y in (-1, 1):  # reflecting bands: two braces and a belt, front and back
        d = lambda z: 0.52 + (z - 3.72) / 0.78 * 0.08 if z < 4.5 else 0.6 - (z - 4.5) * 0.27
        for s in (-1, 1):
            body.append(strap([(s * (0.3 + 0.1 * (z - 3.72)), y * (d(z) - 0.02), z) for z in (4.0, 4.5, 4.78)], 0.17, mix(BONE, (1, 1, 1), 0.4), 0.05, (0, y, 0)))
        body.append(strap([(x, y * 0.535, 3.98) for x in (-0.56, 0.56)], 0.17, mix(BONE, (1, 1, 1), 0.4), 0.06, (0, y, 0)))
    for s in (-1, 1):  # side plates below the belt, pouch, shoulder caps
        paint.append(hull([(2.72, 0.05, 0.26, 0.04, s * 0.76, 0), (3.3, 0.06, 0.34, 0.04, s * 0.72, 0), (3.62, 0.05, 0.3, 0.04, s * 0.6, 0)], LAC, [LAC_LOW, LAC, worn(LAC)]))
        body += [box((s * 0.76, 0, 3.02), (0.13, 0.62, 0.14), mix(BONE, (1, 1, 1), 0.4), bevel=0), box((s * 0.55, 0, 3.45), (0.2, 0.3, 0.16), DARK, bevel=0)]
        paint.append(put(hull([(-0.16, 0.3, 0.38, 0.12), (0.06, 0.34, 0.42, 0.14), (0.28, 0.22, 0.28, 0.1)], LAC, [LAC_LOW, LAC, worn(LAC)]), (s * 1.14, 0, 4.72), roll=s * 16)[0])
    body += [nick((0.8, -0.5, 4.3), (0.25, 0, 1), (1, -1, 0), 0.32), nick((-0.66, 0.44, 3.9), (-0.25, 0, 1), (-1, 1, 0), 0.26)]
    # arms: right one up, left one out to the side
    hi = V((-1.78, -0.42, 6.0))
    a, b = V((-1.12, 0, 4.66)), V((-1.85, -0.15, 5.05))
    body += [knuckle(a, 0.25, 0.42), beam(a, b, 0.24, DARK, bevel=0), knuckle(b, 0.2, 0.34, (0, 1, 0)), beam(b, hi, 0.2, BONE, bevel=0), box(hi, (0.3, 0.32, 0.3), DARK, bevel=0), bar(b.lerp(hi, 0.4), b.lerp(hi, 0.62), 0.27, mix(BONE, (1, 1, 1), 0.4))] + paddle(hi + V((0, -0.1, 0.12)), (0.12, -0.05, 1))
    body += [cable([(-0.62, 0.62, 4.3), (-1.25, 0.5, 4.55), (-1.95, 0.15, 4.95), (-1.98, -0.15, 5.6), (-1.8, -0.5, 5.8)], 0.045, RUBBER, 4, 2)]
    a, b, lo = V((1.12, 0, 4.66)), V((1.95, -0.1, 4.2)), V((2.75, -0.55, 4.45))
    body += [knuckle(a, 0.25, 0.42), beam(a, b, 0.24, DARK, bevel=0), knuckle(b, 0.2, 0.34, (0, 1, 0)), beam(b, lo, 0.2, BONE, bevel=0), box(lo, (0.3, 0.32, 0.3), DARK, bevel=0), bar(b.lerp(lo, 0.4), b.lerp(lo, 0.62), 0.27, mix(BONE, (1, 1, 1), 0.4))] + paddle(lo + V((0.05, -0.08, 0.1)), (0.75, -0.1, 0.72))
    body += [cable([(0.62, 0.62, 4.3), (1.3, 0.42, 4.2), (2.05, 0.15, 3.95), (2.6, -0.3, 4.15), (2.62, -0.55, 4.25)], 0.045, RUBBER, 4, 2)]
    # back: battery with cooling ribs
    body += [box((0, 0.86, 4.12), (1.15, 0.55, 1.25), mix(OLIVE, DARK, 0.45), bevel=0.07, edge=True)] + [box((0, 1.16, 3.72 + 0.2 * i), (0.8, 0.12, 0.08), STEEL, bevel=0) for i in range(4)] + [box((s * 0.35, 0.88, 4.78), (0.22, 0.3, 0.12), (C["paint"], STEEL)[s > 0], bevel=0) for s in (-1, 1)] + [box((0, 0.55, 3.45), (0.7, 0.3, 0.3), DARK, bevel=0)]
    body += hatch((0, -0.6, 4.4), 0.3, 0.34, pitch=-4, latch=False)
    # whistle cord is a radio: small box on the belt
    body += [box((0.5, -0.38, 3.35), (0.3, 0.2, 0.44), DARK, bevel=0), rod((0.58, -0.38, 3.5), (0.6, -0.38, 3.95), 0.025, STEEL, 4)]
    axis = V((0, -0.05, 5.02))
    fixed, head = neck(axis, 0.24, 0.2)
    body += fixed
    hz = axis.z + 0.55
    head += put([hull([(-0.36, 0.3, 0.36, 0.12), (-0.22, 0.42, 0.46, 0.15), (0.2, 0.42, 0.46, 0.15), (0.34, 0.34, 0.36, 0.12)], BONE, [STEEL, BONE, BONE, worn(BONE)]), prism([(-0.95, 0.14), (-0.95, 0.19), (-0.42, 0.42), (0.3, 0.42), (0.3, 0.34), (-0.42, 0.34)], -0.5, 0.5, DARK)] + lens((0, -0.43, -0.02), 0.3, 0.32) + [box((0, 0.48, -0.04), (0.5, 0.14, 0.36), DARK, bevel=0)] + [rod((s * 0.42, 0, -0.02), (s * 0.52, 0, -0.02), 0.2, DARK, 9) for s in (-1, 1)], (0, axis.y, hz))
    beacon = [lathe([(0, 0.4), (0.26, 0.4), (0.28, 0.48), (0.2, 0.52), (0, 0.52)], DARK, 10)] + mat(GLOW, lathe([(0, 0.5), (0.18, 0.5), (0.19, 0.72), (0.12, 0.84), (0, 0.86)], AMBER, 8)) + [rod(at(d, 0.22, 0.48), at(d, 0.22, 0.86), 0.022, STEEL, 4) for d in (45, 135, 225, 315)] + [lathe([(0, 0.85), (0.25, 0.85), (0.22, 0.92), (0, 0.95)], DARK, 10)]
    head += put(beacon, (0, axis.y + 0.02, hz))
    facts("bot_marshal", axis, hip, hi + V((0, -0.35, 0)), (0, 0, 6.9), ((0, 0.1, 3.3), (2.4, 1.6, 6.6)), lamp_r=hi + V((0.1, -0.15, 0.95)), lamp_l=lo + V((0.65, -0.18, 0.7)))
    return finish(body + lac(*paint, low=3.2, high=4.1, seed=21, dirt=0.4), head, {"leg_l": leg(1), "leg_r": leg(-1)}, reach=0.6)


# ---------------------------------------------------------------- 7 warden

def bot_warden():
    """Looks after a catch spot at night: lantern pole, net roll, rope, field glasses. Silhouette: wide stance, a cape of sheets like a roof, a tall pole with a lamp."""
    rng = random.Random(7)
    body, paint = [], []
    hip = V((0.66, 0.05, 2.35))

    def leg(s):
        h, n, f = V((s * hip.x, hip.y, hip.z)), V((s * 1.02, -0.12, 1.3)), V((s * 1.3, 0.02, 0.12))
        out = [knuckle(h, 0.38, 0.46), bar(h, n, 0.44, BONE, depth=0.46, taper=0.8), knuckle(n, 0.3, 0.56, hub=False), bar(f + UP * 0.45, n, 0.38, BONE, depth=0.42, taper=0.85), rod(f + UP * 0.6, f, 0.17, STEEL, 8)]
        out += foot(f + UP * 0.02, 0.58, 0.24)
        return out

    body += [hull([(1.95, 0.4, 0.45, 0.15), (2.1, 0.46, 0.55, 0.18), (2.7, 0.46, 0.55, 0.18)], DARK), hull([(2.55, 0.72, 0.58, 0.24), (2.8, 0.86, 0.7, 0.28), (3.6, 0.95, 0.74, 0.3), (4.3, 0.7, 0.55, 0.24)], BONE, [DARK, BONE, BONE, STEEL])]
    body += [hull([(2.72, 0.9, 0.74, 0.28), (2.9, 0.94, 0.78, 0.28)], C["bark_dark"]), box((0, -0.79, 2.81), (0.34, 0.12, 0.28), STEEL, bevel=0)]
    # cape: eighteen sheets in two rows that overlap like shingles
    for r0, z0, r1, z1, turn in ((1.6, 3.28, 1.02, 3.98, 0.0), (1.47, 3.82, 0.52, 4.62, 0.5)):
        for i in range(9):
            if i == 0 and turn == 0:
                continue  # open in front, the field glasses hang there
            a0, a1 = (i + turn) * 40 - 90 - 20 + 1.2, (i + 1 + turn) * 40 - 90 - 20 - 1.2
            low = rng.uniform(-0.05, 0.05)
            pts = [at(a0, r0, z0 + low), at(a1, r0, z0 + low), at(a1, r1, z1), at(a0, r1, z1)]
            pts = [V((p.x, p.y * 0.84, p.z)) for p in pts]
            out = (pts[1] - pts[0]).cross(pts[3] - pts[0]).normalized()
            q = [p - out * 0.07 for p in pts]
            m = [pts[0].lerp(pts[3], 0.5), pts[1].lerp(pts[2], 0.5)]
            verts = [*pts, *q, *m]
            paint.append(make(verts, [(0, 1, 9, 8), (8, 9, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 9, 1), (6, 7, 3, 2), (7, 4, 0, 8, 3)], LAC, [worn(LAC)] * 2 + [LAC_LOW] * 2 + [GRIME] * 4 + [LAC] * 2))
    body += [turned([(0.6, 0), (0.64, 0.2), (0.52, 1)], (0, 0, 4.47), (0, 0, 4.77), DARK, 9, [DARK, STEEL, DARK])]
    for a in (-50, 70, 150):
        p = at(a, 1.47, 3.36)
        body += nick((p.x, p.y * 0.84, p.z), (-p.y, p.x, 0), (p.x, p.y / 0.84, 0.9), 0.34)
    # right arm holds the pole
    pole = V((-2.05, -0.85, 0))
    a, b, c = V((-0.98, -0.05, 3.25)), V((-1.72, -0.1, 2.72)), pole + V((0.1, 0.1, 3.15))
    body += [knuckle(a, 0.28, 0.4), beam(a, b, 0.28, DARK, bevel=0), knuckle(b, 0.24, 0.4), bar(b, c, 0.24, BONE), box(c + V((-0.08, -0.08, 0)), (0.36, 0.36, 0.34), DARK, bevel=0)]
    body += [turned([(0.05, 0), (0.1, 0.06), (0.1, 1)], pole + UP * 0.03, pole + UP * 2.7, C["wood"], 7, [STEEL, STEEL, C["wood"]]), rod(pole + UP * 2.7, pole + UP * 3.6, 0.115, C["bark_dark"], 7), rod(pole + UP * 3.6, pole + UP * 6.35, 0.095, C["wood"], 7), rod(pole + UP * 6.15, pole + UP * 6.5, 0.14, STEEL, 7)]
    body += [cable([pole + V((0, 0, 6.45)), pole + V((0, -0.05, 6.9)), pole + V((0, -0.45, 7.15)), pole + V((0, -0.85, 6.95)), pole + V((0, -0.88, 6.68))], 0.065, STEEL, 5, 2)]
    lamp = pole + V((0, -0.88, 5.62))
    body += put([lathe([(0, 0), (0.33, 0), (0.33, 0.12), (0, 0.16)], DARK, 8, [DARK, DARK, STEEL, DARK]), lathe([(0, 0.1), (0.19, 0.13), (0.25, 0.4), (0.19, 0.68), (0, 0.7)], AMBER, 8, [AMBER, AMBER, mix(AMBER, (1, 1, 0.9), 0.35), AMBER, AMBER]), lathe([(0, 0.66), (0.4, 0.64), (0.4, 0.7), (0.1, 0.98), (0, 1.0)], DARK, 8, [DARK, DARK, worn(DARK), STEEL, STEEL]), cable([(0, 0.07, 0.96), (0, 0, 1.13), (0, -0.07, 0.96)], 0.025, STEEL, 4, 1)] + [rod(at(d, 0.28, 0.1), at(d, 0.28, 0.67), 0.028, STEEL, 4) for d in (30, 150, 270)], lamp)
    # left arm rests on the belt, rope coil on the hip
    a, b, c = V((0.98, -0.05, 3.25)), V((1.75, 0.05, 2.7)), V((1.12, -0.62, 2.5))
    body += [knuckle(a, 0.28, 0.4), beam(a, b, 0.28, DARK, bevel=0), knuckle(b, 0.24, 0.4), bar(b, c, 0.24, BONE)] + claw(c, (c - b) + V((0, 0, 0.12)), 0.75)
    ring = [(1.02 + 0.07 * (i // 9), 0.32 + math.sin(i / 9 * TAU) * (0.34 + 0.04 * (i // 9)), 2.4 + math.cos(i / 9 * TAU) * 0.38) for i in range(19)]
    body += [cable(ring, 0.08, C["rope"], 4, 1), box((1.05, 0.32, 2.78), (0.26, 0.2, 0.2), C["bark_dark"], bevel=0)]
    # net roll across the back, floats in the rim, a loose end
    y, z = 1.3, 2.72
    net = mix(C["teal_deep"], CANVAS, 0.38)
    body += [turned([(0.3, 0), (0.42, 0.05), (0.39, 0.16), (0.46, 0.32), (0.42, 0.5), (0.46, 0.68), (0.41, 0.95), (0.3, 1)], (-1.45, y, z), (1.45, y, z), net, 8, [mix(net, SOOT, 0.5), net, mix(net, SOOT, 0.35), worn(net), mix(net, SOOT, 0.35), worn(net), net, mix(net, SOOT, 0.5)])]
    body += [turned([(0.49, 0), (0.49, 1)], (x, y, z), (x + 0.16, y, z), C["rope"], 9) for x in (-0.86, 0.7)] + [box((x + 0.08, 0.84, z + 0.02), (0.2, 0.3, 0.3), DARK, bevel=0) for x in (-0.86, 0.7)]
    body += [turned([(0.15, 0), (0.15, 1)], (x, y + 0.3, z + 0.37), (x + 0.3, y + 0.3, z + 0.37), (CANVAS, RUST)[i % 2], 7, [mix((CANVAS, RUST)[i % 2], EARTH, 0.4), (CANVAS, RUST)[i % 2]]) for i, x in enumerate((-0.5, -0.13, 0.24))] + [rod((-0.72, y + 0.3, z + 0.37), (0.72, y + 0.3, z + 0.37), 0.035, C["rope"], 4)]
    # field glasses on the chest
    body += [turned([(0.11, 0), (0.15, 0.6), (0.15, 1), (0.11, 1), (0, 0.85)], (s * 0.17, -0.82, 3.3), (s * 0.17, -1.2, 3.22), DARK, 7, [DARK, DARK, STEEL, STEEL, SOOT]) for s in (-1, 1)] + [box((0, -0.92, 3.3), (0.2, 0.16, 0.1), STEEL, bevel=0)]
    body += [beam((s * 0.2, -0.84, 3.36), (s * 0.4, -0.66, 4.0), 0.08, C["bark_dark"], depth=0.05, bevel=0) for s in (-1, 1)]
    # head: cowl over one lens
    axis = V((0, -0.08, 4.78))
    fixed, head = neck(axis, 0.24, 0.24)
    body += fixed
    hz = axis.z + 0.62
    head += put([hull([(-0.44, 0.4, 0.42, 0.16, 0, 0.06), (-0.3, 0.52, 0.52, 0.2, 0, 0.06), (0.15, 0.52, 0.56, 0.2, 0, 0.04), (0.42, 0.4, 0.46, 0.16, 0, 0), (0.52, 0.22, 0.28, 0.1, 0, 0)], BONE, [STEEL, BONE, BONE, worn(BONE), worn(BONE)])] + lens((0, -0.44, -0.04), 0.33, 0.34), (0, axis.y, hz))
    hood = []
    arc = [(-0.62, -0.42), (-0.64, 0.1), (-0.46, 0.5), (0, 0.68), (0.46, 0.5), (0.64, 0.1), (0.62, -0.42)]
    n = len(arc)
    verts = [(x * q, yy, zz * q + dz) for yy, q, dz in ((-0.98, 1.0, 0.03), (0.2, 1.0, 0.0), (0.2, 0.88, 0.0), (-0.98, 0.9, 0.03)) for x, zz in arc]
    verts = [(x, yy + (0.22 * (0.5 - zz) if yy < 0 else 0), zz) for x, yy, zz in verts]
    faces = [(j * n + i, j * n + i + 1, ((j + 1) % 4) * n + i + 1, ((j + 1) % 4) * n + i) for j in range(4) for i in range(n - 1)] + [(0, n, 2 * n, 3 * n), (n - 1, 4 * n - 1, 3 * n - 1, 2 * n - 1)]
    hood.append(make(verts, faces, STEEL, [worn(STEEL)] * n + [STEEL] * n + [DARK] * 2 * n))
    head += put(hood + [box((0, 0.62, -0.02), (0.6, 0.18, 0.46), DARK, bevel=0)], (0, axis.y, hz))
    facts("bot_warden", axis, hip, c + V((-0.35, -0.5, 0.1)), (0, 0, 6.5), ((0, 0.1, 3.0), (3.2, 2.6, 6.0)), lamp=lamp + UP * 0.42, pole=pole)
    return finish(body + lac(*paint, low=2.9, high=3.9, seed=30, dirt=0.5), head, {"leg_l": leg(1), "leg_r": leg(-1)})


# ---------------------------------------------------------------- 8 courier

def bot_courier():
    """Carries letters between the camps: one driven wheel, a narrow body that leans into the ride, satchel and pennant. Silhouette: a wheel, a slash, a whip with a flag."""
    body, paint = [], []
    axle = V((0, 0.1, 1.17))
    R = 1.12
    tyre = [(0.84, -0.2), (1.0, -0.26), (R - 0.03, -0.16), (R, 0), (R - 0.03, 0.16), (1.0, 0.26), (0.84, 0.2), (0.74, 0.14), (0.74, -0.14), (0.84, -0.2)]
    wheel = [lathe(tyre, RUBBER, 18, [DARK, RUBBER, RUBBER, mix(RUBBER, EARTH, 0.4), RUBBER, RUBBER, DARK, STEEL, STEEL, DARK])]
    for i in range(18):  # tread blocks left and right of the middle
        s = 1 if i % 2 else -1
        wheel += put(box((R + 0.0, 0, s * 0.11), (0.1, 0.2, 0.18), mix(RUBBER, SOOT, 0.3), bevel=0), yaw=(i + 0.5) * 20)
    for i in range(6):
        wheel += put([beam((0.2, 0, 0.1), (0.78, 0, 0), 0.13, STEEL, depth=0.09, bevel=0), beam((0.2, 0, -0.1), (0.78, 0, 0), 0.13, STEEL, depth=0.09, bevel=0)], yaw=i * 60)
    wheel += [lathe([(0, -0.2), (0.2, -0.2), (0.3, -0.12), (0.3, 0.12), (0.2, 0.2), (0, 0.2)], DARK, 10, [STEEL, STEEL, DARK, DARK, STEEL, STEEL])]
    for ob in flat(wheel):
        ob.data.transform(Matrix.Translation(axle) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    # fork, hub motors, mudguard
    hipz = V((0, 0.3, 2.62))
    for s in (-1, 1):
        p = axle + V((s * 0.4, 0, 0))
        body += [knuckle(p, 0.26, 0.16, color=STEEL), bar(p, hipz + V((s * 0.38, 0, 0)), 0.16, BONE, depth=0.34)] + piston(p + V((s * 0.02, 0.26, 0.1)), hipz + V((s * 0.3, 0.36, -0.1)), 0.06)
    body += [hull([(2.45, 0.46, 0.3, 0.1, 0, 0.3), (2.6, 0.48, 0.34, 0.12, 0, 0.3), (2.86, 0.36, 0.3, 0.1, 0, 0.24)], DARK, [DARK, STEEL, DARK])]
    arc = [at(d, 1.3) for d in range(-22, 111, 19)]
    inner = [at(d, 1.22) for d in range(-22, 111, 19)]
    n = len(arc)
    verts = [(x, axle.y + p.x, axle.z + p.y) for x in (-0.3, 0.3) for p in arc + inner]
    faces = [(i, i + 1, 2 * n + i + 1, 2 * n + i) for i in range(n - 1)] + [(n + i, n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)] + [(q + i, q + i + 1, q + n + i + 1, q + n + i) for q in (0, 2 * n) for i in range(n - 1)] + [(e, n + e, 3 * n + e, 2 * n + e) for e in (0, n - 1)]
    paint.append(make(verts, faces, LAC, [LAC] * n + [GRIME] * n + [LAC] * n + [GRIME] * n))
    body += [rod((s * 0.3, axle.y + 1.05, axle.z + 0.72), (s * 0.4, axle.y + 0.1, axle.z + 0.1), 0.035, STEEL, 4) for s in (-1, 1)]
    # body: two lacquered shells on a dark spine, leaning forward
    body += [hull([(2.8, 0.26, 0.28, 0.1, 0, 0.22), (4.75, 0.3, 0.24, 0.1, 0, -0.3)], DARK)]
    paint += [hull([(2.88, 0.3, 0.3, 0.14, 0, 0.16), (3.1, 0.44, 0.42, 0.18, 0, 0.1), (3.5, 0.5, 0.46, 0.2, 0, 0.0), (3.72, 0.46, 0.42, 0.18, 0, -0.05)], LAC, [LAC_LOW, LAC, LAC, worn(LAC)]), hull([(3.84, 0.48, 0.42, 0.18, 0, -0.08), (4.05, 0.58, 0.5, 0.2, 0, -0.14), (4.5, 0.6, 0.5, 0.2, 0, -0.26), (4.8, 0.44, 0.42, 0.14, 0, -0.34)], LAC, [LAC_LOW, LAC, LAC, worn(LAC)])]
    body += [nick((0.44, -0.58, 4.3), (0, -0.2, 1), (1, -1, 0), 0.3), nick((-0.4, -0.34, 3.4), (0, -0.2, 1), (-1, -1, 0), 0.26)]
    # satchel on the back, flap, buckles, letter tubes; its strap runs over the chest
    bag = mix(C["bark"], RUST, 0.3)
    sack = [hull([(-0.72, 0.66, 0.24, 0.1), (-0.55, 0.78, 0.34, 0.12), (0.35, 0.78, 0.32, 0.12), (0.5, 0.72, 0.26, 0.1)], bag, [C["bark_dark"], bag, bag, bag]), hull([(-0.2, 0.8, 0.06, 0.03, 0, 0.35), (0.42, 0.82, 0.06, 0.03, 0, 0.34), (0.58, 0.8, 0.32, 0.06, 0, 0.06)], mix(bag, CANVAS, 0.25), [worn(bag), mix(bag, CANVAS, 0.25), worn(bag)])]
    sack += [box((s * 0.42, 0.42, -0.08), (0.14, 0.08, 0.5), C["bark_dark"], bevel=0) for s in (-1, 1)] + [box((s * 0.42, 0.47, -0.2), (0.2, 0.06, 0.14), GOLD, bevel=0) for s in (-1, 1)]
    sack += [turned([(0, 0), (0.12, 0), (0.12, 0.93), (0.14, 0.94), (0.14, 1), (0, 1)], (x, -0.02, 0.1), (x + lean, 0.05, h), PAPER, 7, [PAPER, PAPER, PAPER, RUST, RUST, RUST]) for x, lean, h in ((-0.42, -0.1, 1.0), (-0.1, 0.04, 1.2))]
    body += put(sack, (0.1, 0.94, 3.42), pitch=12)
    body += [box((0, 0.52, z), (0.4, 0.5, 0.18), DARK, bevel=0) for z in (3.1, 3.75)]
    body += [strap([(0.5, 0.72, 3.92), (0.48, 0.3, 4.42), (0.36, -0.22, 4.82), (0.2, -0.78, 4.47), (-0.1, -0.61, 3.95), (-0.4, -0.42, 3.5), (-0.53, 0.05, 3.3), (-0.5, 0.64, 3.22)], 0.17, C["bark_dark"], 0.06, lambda p: V((p.x * 1.2, p.y + 0.15, max(p.z - 4.3, 0) * 2.5)))]
    # arms: long and thin, the right one holds out, the left one is laid back
    a, b, c = V((-0.72, -0.24, 4.35)), V((-1.1, 0.25, 3.55)), V((-0.92, -0.85, 3.42))
    body += [knuckle(a, 0.2, 0.32), beam(a, b, 0.17, DARK, bevel=0), knuckle(b, 0.16, 0.26), beam(b, c, 0.15, BONE, bevel=0)] + claw(c, c - b, 0.75)
    a, b, c = V((0.72, -0.24, 4.35)), V((1.22, 0.35, 3.75)), V((1.0, 0.9, 3.05))
    body += [knuckle(a, 0.2, 0.32), beam(a, b, 0.17, DARK, bevel=0), knuckle(b, 0.16, 0.26), beam(b, c, 0.15, BONE, bevel=0)] + claw(c, V((-0.1, 0.3, -0.7)), 0.7, up=(-1, 0, 0))
    # whip with the pennant of the post
    p0, p1, p2, p3 = V((-0.42, 0.5, 4.3)), V((-0.48, 0.78, 5.4)), V((-0.52, 1.06, 6.5)), V((-0.56, 1.48, 7.35))
    body += [k.tube([(*p0, 0.06), (*p1, 0.045), (*p2, 0.035), (*p3, 0.025)], DARK, sides=5, steps=2), rod(p0 - V((0, 0.02, 0.2)), p0 + V((0.01, 0.03, 0.2)), 0.1, STEEL, 7), box((-0.36, 0.34, 4.25), (0.2, 0.36, 0.16), DARK, bevel=0)]
    flagrows = [[p2.lerp(p3, 0.97 - 0.02 * i) * (1 - t) + p2.lerp(p3, 0.1) * t + V((0.13 * math.sin(i * 1.3), 0.42 * i, -0.06 * i)) + V((0, 0, (0.5 - t) * -0.2 * i)) for t in (0, 0.5, 1)] for i in range(5)]
    body += [cloth(flagrows, 0.045, C["paint"], lambda i, j: mix(C["paint"], BONE, 0.75) if i in (0.5,) else mix(C["paint"], EARTH, 0.3 * i))]
    # head: wedge with a fin, one lens low in the nose
    axis = V((0, -0.38, 4.92))
    fixed, head = neck(axis, 0.2, 0.17)
    body += fixed
    hz = axis.z + 0.48
    nose = [(-0.66, -0.2, 0.2, 0.2), (-0.3, -0.3, 0.3, 0.36), (0.2, -0.3, 0.38, 0.38), (0.62, -0.16, 0.36, 0.28), (1.0, 0.06, 0.32, 0.12)]  # y, low, high, half width
    verts, paints = [], []
    for i, (y, lo_, up_, w_) in enumerate(nose):
        c_ = (up_ - lo_) * 0.28
        verts += [(x, y, z) for x, z in ((-w_, lo_ + c_), (-w_ * 0.6, lo_), (w_ * 0.6, lo_), (w_, lo_ + c_), (w_, up_ - c_), (w_ * 0.6, up_), (-w_ * 0.6, up_), (-w_, up_ - c_))]
        paints += [STEEL if i in (0, 4) else BONE if j < 4 else worn(BONE) for j in range(8)]
    faces = [(j * 8 + i, j * 8 + (i + 1) % 8, j * 8 + 8 + (i + 1) % 8, j * 8 + 8 + i) for j in range(4) for i in range(8)] + [tuple(range(8))[::-1], tuple(range(32, 40))]
    head += put([make(verts, faces, BONE, paints), prism([(0.0, 0.34), (0.9, 0.3), (1.1, 0.62), (0.75, 0.58)], -0.045, 0.045, DARK)] + lens((0, -0.6, 0.0), 0.27, 0.3, 11) + [box((s * 0.36, 0.05, 0.02), (0.1, 0.55, 0.22), DARK, bevel=0) for s in (-1, 1)], (0, axis.y, hz))
    facts("bot_courier", axis, {"axle": axle}, V((-0.9, -1.5, 3.4)), (0, -0.3, 6.2), ((0, 0.2, 2.9), (2.0, 2.4, 5.8)))
    return finish(body + lac(*paint, low=1.9, high=3.6, seed=40, dirt=0.55), head, {"wheel": wheel}, reach=0.6, dirt=2.6)


# ---------------------------------------------------------------- table, pictures, export

LEGS = [METAL, PAINT, "metal_head", "glow_head", "leg_l", "leg_r"]
BUILD = {
    "bot_carrier": (bot_carrier, LEGS[:4]),
    "bot_surveyor": (bot_surveyor, LEGS),
    "bot_gardener": (bot_gardener, LEGS),
    "bot_mechanic": (bot_mechanic, LEGS),
    "bot_trader": (bot_trader, LEGS),
    "bot_marshal": (bot_marshal, LEGS),
    "bot_warden": (bot_warden, LEGS),
    "bot_courier": (bot_courier, LEGS[:4] + ["wheel"]),
}
TINT = {  # only for the pictures, the game chooses its own
    "bot_carrier": rgb(196, 104, 52), "bot_surveyor": rgb(74, 122, 118), "bot_gardener": rgb(110, 116, 72), "bot_mechanic": rgb(190, 146, 70),
    "bot_trader": rgb(150, 78, 56), "bot_marshal": rgb(206, 198, 180), "bot_warden": rgb(82, 100, 128), "bot_courier": rgb(92, 120, 84),
}
eye = lambda a, r, z: (math.sin(math.radians(a)) * r, -math.cos(math.radians(a)) * r, z)
VIEWS = {  # eye, goal, lens, pose; angle 0 = in front, 90 = on the robot's left
    "front": (eye(0, 15, 4), (0, 0, 3.55), 58, None), "back": (eye(180, 15, 4.5), (0, 0, 3.55), 58, None), "left": (eye(90, 15, 4), (0, -0.5, 3.55), 58, None), "right": (eye(-90, 15, 4), (0, -0.5, 3.55), 58, None),
    "top": ((0, -3.0, 18), (0, -0.3, 2.5), 60, None), "below": (eye(25, 11, -6.5), (0, -0.2, 3.2), 50, None), "near": (eye(-32, 8.2, 5.2), (0, -0.3, 4.1), 44, None), "near_back": (eye(145, 8.2, 5.6), (0, 0.2, 3.9), 44, None),
    "low": (eye(-35, 8, 2.6), (0, -0.2, 1.7), 44, None), "low_back": (eye(140, 8, 2.9), (0, 0.1, 1.8), 44, None),
    "far": (eye(28, 60, 5), (0, 0, 3.3), 60, None), "walk": (eye(-62, 15, 3.4), (0, -0.2, 3.5), 52, "walk"), "walk_back": (eye(150, 15, 3.4), (0, 0, 3.5), 52, "walk2"), "turn": (eye(-20, 10.5, 6.5), (0, -0.2, 4.4), 48, "turn"), "turn_back": (eye(165, 10.5, 7), (0, 0.2, 4.4), 48, "turn2"),
    "sheet_front": (eye(-30, 17, 5), (0, 0, 3.55), 56, None), "sheet_side": (eye(-90, 17, 4.5), (0, -0.3, 3.55), 56, None), "sheet_back": (eye(150, 17, 5), (0, 0, 3.55), 56, None),
    "black_front": (eye(-25, 17, 3.6), (0, 0, 3.6), 56, None), "black_side": (eye(-90, 17, 3.6), (0, -0.3, 3.6), 56, None),
}


def look(kind, mode, tint):
    """Colours as the game shows them: vertex colour times the tint. Backs of faces are culled, so holes are seen."""
    if mode == "black":
        return v.look(kind, "black") if kind == "Floor" else flat_black()
    m = v.look("glow" if kind.startswith("glow") else "metal" if kind != "Floor" else "Floor", "color")
    shader = m.node_tree.nodes["Principled BSDF"]
    if kind == "Floor":
        shader.inputs["Base Color"].default_value = (0.27, 0.26, 0.24, 1)
    elif kind == PAINT:
        link = next(q for q in m.node_tree.links if q.to_socket == shader.inputs["Base Color"])
        mul = m.node_tree.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs["Factor"].default_value = 1
        mul.inputs[7].default_value = (*(q ** 2.2 for q in tint), 1)
        m.node_tree.links.new(link.from_socket, mul.inputs[6])
        m.node_tree.links.new(mul.outputs[2], shader.inputs["Base Color"])
    return m


def flat_black():
    m = bpy.data.materials.new("Black")
    m.use_nodes = True
    shader = m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    shader.inputs["Specular IOR Level"].default_value = 0
    return m


def pose(pieces, name, kind):
    """Turns the pieces around the anchors that go to the game, read back from there."""
    points = {n: V((-p["at"][0], p["at"][2], p["at"][1])) for n, p in ANCHORS[name]["anchors"].items()}
    around = lambda p, a, axis: Matrix.Translation(p) @ Matrix.Rotation(math.radians(a), 4, axis) @ Matrix.Translation(-p)
    for m, ob in pieces.items():
        ob.matrix_world = Matrix.Identity(4)
        if kind in ("walk", "walk2") and m in ("leg_l", "leg_r"):
            ob.matrix_world = around(points["hip_" + m[-1]], 25 * (1 if m == "leg_l" else -1) * (1 if kind == "walk" else -1), "X")
        if kind in ("walk", "walk2") and m == "wheel":
            ob.matrix_world = around(points["axle"], 33, "X")
        if kind in ("turn", "turn2") and m.endswith("_head"):
            ob.matrix_world = around(points["head_axis"], 60 if kind == "turn" else -60, "Z")


def shoot(name, pieces, folder, only=None):
    v.scene_for(pieces, None, [])
    scene = bpy.context.scene
    floor = bpy.data.objects["Floor"]
    tint = TINT[name]
    looks = {}
    for key, (from_, goal, lens_, kind) in VIEWS.items():
        if only and key not in only or not only and key.startswith(("sheet", "black")):
            continue
        mode = "black" if key.startswith("black") else "color"
        scene.render.resolution_x, scene.render.resolution_y = (560, 640)
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1) if mode == "black" else (0.62, 0.68, 0.74, 1)
        floor.hide_render = key == "below" or mode == "black"
        pose(pieces, name, kind)
        for m, ob in [*pieces.items(), ("Floor", floor)]:
            if (m, mode) not in looks:
                looks[m, mode] = look(m, mode, tint)
            ob.data.materials.clear()
            ob.data.materials.append(looks[m, mode])
            ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
        camera = scene.camera
        camera.data.lens = lens_
        camera.location = from_
        camera.rotation_euler = (V(goal) - V(from_)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(folder / f"{name}_{key}.png")
        bpy.ops.render.render(write_still=True)
    pose(pieces, name, None)


def clash(name, pieces):
    """Where turned pieces run into the body, more than 0.62 away from their joint: head 60 degrees to both sides, legs 25."""
    points = {n: V((-p["at"][0], p["at"][2], p["at"][1])) for n, p in ANCHORS[name]["anchors"].items()}
    def cuts(a, ma, b, mb):
        """Points where the edges of `a` pass through the faces of `b`."""
        t = tree(b, mb)
        for e in a.data.edges:
            p0, p1 = (ma @ a.data.vertices[i].co for i in e.vertices)
            hit = t.ray_cast(p0, (p1 - p0).normalized(), (p1 - p0).length)[0]
            if hit is not None:
                yield hit
    def tree(ob, m):
        return BVHTree.FromPolygons([m @ q.co for q in ob.data.vertices], [p.vertices for p in ob.data.polygons])
    still = {m: ob for m, ob in pieces.items() if m in (METAL, PAINT)}
    for m, joint, axis, angles in (("metal_head", "head_axis", "Z", range(-60, 61, 10)), ("leg_l", "hip_l", "X", (-25, -12, 12, 25)), ("leg_r", "hip_r", "X", (-25, -12, 12, 25))):
        if m not in pieces:
            continue
        p, hits = points[joint], {}
        for a in angles:
            turn = Matrix.Translation(p) @ Matrix.Rotation(math.radians(a), 4, axis) @ Matrix.Translation(-p)
            for other, ob in still.items():
                one = Matrix.Identity(4)
                for c in [*cuts(pieces[m], turn, ob, one), *cuts(ob, one, pieces[m], turn)]:
                    if (c - p).length > 0.62:
                        hits.setdefault((a, other), []).append(tuple(round(q, 2) for q in c))
        if hits:
            print("CLASH", name, m, {key: sorted(set(q), key=lambda c: -(V(c) - p).length)[:3] for key, q in hits.items()})


def write_facts(name, pieces):
    data = json.loads(FACTS.read_text(encoding="utf-8")) if FACTS.exists() else {}
    points = [q.co for ob in pieces.values() for q in ob.data.vertices]
    low, high = ([fn(p[i] for p in points) for i in range(3)] for fn in (min, max))
    data[name] = {"size": [round(high[i] - low[i], 1) for i in (0, 2, 1)], "low": round(low[2], 2), "high": round(high[2], 2), "triangles": {m: len(ob.data.loop_triangles) for m, ob in pieces.items()}, **ANCHORS[name]}
    data = {n: data[n] for n in BUILD if n in data}
    text = re.sub(r"\[\s+([-\d.,\s]+?)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)) + "]", json.dumps(data, indent=1))
    FACTS.write_text(text + "\n", encoding="utf-8")


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    (folder / "pics").mkdir(parents=True, exist_ok=True)
    only = next((a[7:].split(",") for a in arguments if a.startswith("--view=")), None)
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
        k.reset()
        function, kinds = BUILD[name]
        pieces = function()
        pieces = {m: pieces[m] for m in kinds if m in pieces} | {m: ob for m, ob in pieces.items() if m not in kinds}
        if set(pieces) != set(kinds):
            print("ERROR pieces of", name, sorted(pieces))
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}"
            ob.data.calc_loop_triangles()
            if "--json" in arguments:
                k.export(ob, folder / f"{ob.name}.json", {"material": ROBLOX[m.split("_")[0]]})
        points = [q.co for ob in pieces.values() for q in ob.data.vertices]
        low, high = ([round(fn(p[i] for p in points), 2) for i in range(3)] for fn in (min, max))
        triangles = {m: len(ob.data.loop_triangles) for m, ob in pieces.items()}
        print("TOTAL", name, sum(triangles.values()), "OVER" if sum(triangles.values()) > 2600 else "ok", triangles, "low", low, "high", high, {m: q for m, ob in pieces.items() if any((q := k.problems(ob)).values())})
        if "--clash" in arguments:
            clash(name, pieces)
        if "--facts" in arguments:
            write_facts(name, pieces)
        if "--nopics" not in arguments:
            shoot(name, pieces, folder / "pics", only)


if __name__ == "__main__":
    main()
