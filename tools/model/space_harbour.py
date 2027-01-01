"""blender -b --factory-startup --python tools/model/space_harbour.py -- OUT_DIR SCENE... [--shot=NAME]

Lantern Harbour and what marks the ways through the Starsea (docs/STIL.md, docs/stil/welten.md section 6): a harbour that has grown
around a turning wheel, landing gates, race rings, sales buoy, photo frame, wormhole, two wrecks. Origin = middle, front -Y here
= -Z in Studio, 1 unit = 1 stud. Scenes: station, small, hole, wrecks, count, facts (export + anchors), colliders.
"""
import json
import math
import random
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import geology as geo
import kit as k
import outpost as o
import quarter_lake as q
import quarter_terraces as t
import space_gate2 as gate2
from outpost import FABRIC, GLOW, METAL, flat, hang, lathe, make, mat, put, recolor, tint
from quarter_lake import bar, shoot, solid, sp, tree_of, wanted

mix, rgb, TAU, V = k.mix, k.rgb, math.tau, Vector
UP, X, Y = V((0, 0, 1)), V((1, 0, 0)), V((0, 1, 0))
LATTICE, GLASS, ROCK, LEAVES = "lattice", "glass", "rock", "leaves"
ROBLOX = {METAL: "Metal", "metal_b": "Metal", LATTICE: "Metal", FABRIC: "Fabric", GLOW: "Neon", GLASS: "Glass", ROCK: "Slate", LEAVES: "SmoothPlastic", "dark": "Neon", "dust": "SmoothPlastic", "glow_1": "Neon", "glow_2": "Neon", "glow_3": "Neon", "rock_outer": "Slate"}
q.ROBLOX.update(ROBLOX)

HULL, GREY, DARK, SOOT = rgb(214, 207, 192), rgb(140, 142, 142), rgb(74, 80, 88), rgb(36, 38, 44)
ORANGE, WARM, RUST = rgb(217, 105, 47), rgb(255, 194, 122), rgb(122, 74, 52)
OCHRE, PETROL, SAND = rgb(168, 138, 92), rgb(70, 96, 100), rgb(178, 164, 138)
SEAM = mix(DARK, SOOT, 0.45)


# ---------------------------------------------------------------- helpers

def raw(verts, faces, paints, name="Piece"):
    """Mesh as given: no cleaning, no guessing which side is out."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob["color"] = (1, 1, 1)
    k._paint(ob, paints)
    return ob


def quads(items, name="Plates"):
    """items: (four corners, outward direction, colour, rim, lift). A rim draws a dark seam around a plate that stands out a little."""
    verts, faces, paints = [], [], []
    for corners, out, color, rim, lift in items:
        corners = [V(p) for p in corners]
        n = (corners[2] - corners[0]).cross(corners[3] - corners[1])
        if n.dot(out) < 0:
            corners.reverse()
            n = -n
        n = n.normalized()
        s = len(verts)
        if rim:
            mid = sum(corners, V((0, 0, 0))) / 4
            inner = [p + (mid - p).normalized() * min(rim * 1.4, (mid - p).length * 0.4) + n * lift for p in corners]
            verts += corners + inner
            paints += [mix(color, SEAM, 0.8)] * 4 + [color] * 4
            faces += [(s + i, s + (i + 1) % 4, s + 4 + (i + 1) % 4, s + 4 + i) for i in range(4)] + [(s + 4, s + 5, s + 6, s + 7)]
        else:
            verts += corners
            paints += [color] * 4
            faces.append((s, s + 1, s + 2, s + 3))
    return raw(verts, faces, paints, name)


def loft(rows, tone, rim=0.22, lift=0.1, closed=True, name="Hull"):
    """Plates between rows of points. tone(i, j) -> colour, (colour, False) for a flat plate without rim, or None for a hole."""
    items, n = [], len(rows[0])
    for i in range(len(rows) - 1):
        mid = (sum(rows[i], V((0, 0, 0))) + sum(rows[i + 1], V((0, 0, 0)))) / (2 * n)
        for j in range(n if closed else n - 1):
            c = [rows[i][j], rows[i][(j + 1) % n], rows[i + 1][(j + 1) % n], rows[i + 1][j]]
            color = tone(i, j)
            if color is None:
                continue
            flat_ = len(color) == 2
            items.append((c, sum(c, V((0, 0, 0))) / 4 - mid, color[0] if flat_ else color, 0 if flat_ else rim, lift))
    return quads(items, name)


def cap(row, out, color, rim=0.0):
    """Closes the end of a loft; with a rim the middle stands back like a lid."""
    mid = sum(row, V((0, 0, 0))) / len(row)
    row = list(row)
    if (row[0] - mid).cross(row[1] - mid).dot(V(out)) < 0:
        row.reverse()
    n = len(row)
    if not rim:
        return raw(row, [tuple(range(n))], [color] * n, "Cap")
    inner = [p.lerp(mid, rim) for p in row]
    deep = [p - V(out).normalized() * 0.5 for p in inner]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [tuple(range(2 * n, 3 * n))]
    return raw(row + inner + deep, faces, [mix(color, SEAM, 0.3)] * n + [o.worn(color)] * n + [mix(color, SOOT, 0.5)] * n, "Cap")


def section(w, h, c, step=99.0):
    """Rectangle with cut corners around 0, long sides divided into plates of about `step`."""
    a, b = w / 2, h / 2
    c = min(c, a * 0.95, b * 0.95)
    pts = [(-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c)]
    out = []
    for p, r in zip(pts, pts[1:] + pts[:1]):
        long = math.hypot(r[0] - p[0], r[1] - p[1])
        n = max(round(long / step), 1)
        out += [(p[0] + (r[0] - p[0]) * i / n, p[1] + (r[1] - p[1]) * i / n) for i in range(n)]
    return out


def windows(rows, rng, lit=0.72, dim=0.5):
    """rows: (start, end, outward, count, width, height). Small panes, some dark, in runs as people live."""
    glow, blind = [], []
    for a, b, out, count, w, h in rows:
        a, b, out = V(a), V(b), V(out).normalized()
        way = (b - a).normalized()
        up = out.cross(way).normalized()
        mood = rng.random() * 9
        for i in range(count):
            p = a.lerp(b, (i + 0.5) / count) + out * 0.24
            pane = [p + way * x * w / 2 + up * z * h / 2 for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            alive = noise.noise(V((mood, i * 0.45, 0))) * 0.9 + rng.random() * 0.75 + 0.1 > 1 - lit
            if alive:
                glow.append((pane, out, mix(WARM, rgb(255, 226, 178) if rng.random() < 0.3 else rgb(206, 122, 62), rng.random() * dim), 0, 0))
            else:
                blind.append((pane, out, SOOT, 0, 0))
    return (mat(GLOW, quads(glow, "Panes")) if glow else []) + (mat(METAL, quads(blind, "Blind")) if blind else [])


def truss(a, b, w, h, bays, color=GREY, chord=0.32, lace=0.17, up=UP, end=1.0, sides=4, material=LATTICE, skip=()):
    """Lattice girder. sides 3: two chords on top, one below."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    side = way.cross(V(up)).normalized()
    top = side.cross(way)
    shape = [(-1, 1), (1, 1), (1, -1), (-1, -1)] if sides == 4 else [(-1, 1), (1, 1), (0, -1)]
    at = lambda u, i: a.lerp(b, u) + (side * shape[i][0] * w / 2 + top * shape[i][1] * h / 2) * (1 + (end - 1) * u)
    parts = [bar(at(0, i), at(1, i), chord, color, 4, chord * (1 + (end - 1) * 0.6)) for i in range(sides)]
    dark = mix(color, DARK, 0.5)
    for n in range(bays):
        if n in skip:
            continue
        for i in range(sides):
            j = (i + 1) % sides
            p, r = (i, j) if (n + i) % 2 else (j, i)
            parts.append(bar(at(n / bays, p), at((n + 1) / bays, r), lace, dark, 3))
        if n % 2 == 0:
            parts += [bar(at(n / bays, i), at(n / bays, (i + 1) % sides), lace * 1.2, dark, 3) for i in range(sides)]
    return mat(material, parts)


CARGO = [HULL, SAND, OCHRE, RUST, PETROL, DARK, GREY, mix(PETROL, DARK, 0.5), mix(RUST, DARK, 0.4)]


def container(rng, size=(13, 5.4, 5.6), color=None, open_=False, n=10):
    """Freight box: folded side walls, corner posts, doors at one end. Long side X, floor at 0. `open_`: one wall is gone, a stall inside."""
    lx, ly, lz = size
    color = color or rng.choice(CARGO)
    color = tint(color, rng, 0.12)
    low, items, parts = mix(color, SOOT, 0.35), [], []
    for s in (-1, 1):
        if open_ and s < 0:
            continue
        pts = [V((lx * (i / n - 0.5), s * (ly / 2 - (0.34 if i % 4 in (1, 2) else 0.08)), 0)) for i in range(n + 1)]
        for i, (p, r) in enumerate(zip(pts, pts[1:])):
            items.append(([p + UP * 0.3, r + UP * 0.3, r + UP * (lz - 0.2), p + UP * (lz - 0.2)], (0, s, 0), color if i % 4 in (1, 3) else low if i % 4 == 2 else o.worn(color), 0, 0))
    a, b = lx / 2 - 0.1, ly / 2 - 0.1
    items.append(([(-a, -b, lz - 0.1), (a, -b, lz - 0.1), (a, b, lz - 0.1), (-a, b, lz - 0.1)], (0, 0, 1), mix(color, HULL, 0.15), 0.3, -0.12))
    items.append(([(-a, -b, 0.1), (a, -b, 0.1), (a, b, 0.1), (-a, b, 0.1)], (0, 0, -1), low, 0, 0))
    for s in (-1, 1):
        for e in ((-1, 0), (0, 1)):
            items.append(([(s * a, b * e[0], 0.2), (s * a, b * e[1], 0.2), (s * a, b * e[1], lz - 0.2), (s * a, b * e[0], lz - 0.2)], (s, 0, 0), color, 0.25, 0.08))
    if open_:
        dark = mix(color, SOOT, 0.6)
        items += [([(-a, b - 0.5, 0.2), (a, b - 0.5, 0.2), (a, b - 0.5, lz - 0.2), (-a, b - 0.5, lz - 0.2)], (0, -1, 0), dark, 0, 0), ([(-a, -b, 0.3), (a, -b, 0.3), (a, b, 0.3), (-a, b, 0.3)], (0, 0, 1), dark, 0, 0), ([(-a, -b, lz - 0.3), (a, -b, lz - 0.3), (a, b, lz - 0.3), (-a, b, lz - 0.3)], (0, 0, -1), dark, 0, 0)]
        items += [([(s * (a - 0.1), -b, 0.2), (s * (a - 0.1), b, 0.2), (s * (a - 0.1), b, lz - 0.2), (s * (a - 0.1), -b, lz - 0.2)], (-s, 0, 0), dark, 0, 0) for s in (-1, 1)]
    parts.append(quads(items, "Container"))
    edge = mix(color, DARK, 0.55)
    parts += [bar((sx * a, sy * b, 0), (sx * a, sy * b, lz), 0.32, edge, 4) for sx in (-1, 1) for sy in (-1, 1)]
    parts += [bar((-lx / 2, sy * b, z), (lx / 2, sy * b, z), 0.28, edge, 4) for sy in (-1, 1) for z in (0.15, lz - 0.15)]
    return mat(METAL, parts)


def tank(radius, long, color, rng, sides=12, bands=2):
    """Pressure vessel standing on its lower dome, z = 0 .. long."""
    d = radius * 0.55
    rows = [(0.0, 0.0), (radius * 0.55, d * 0.18), (radius * 0.9, d * 0.6), (radius, d), (radius, long * 0.36), (radius, long * 0.37), (radius, long * 0.62), (radius, long * 0.63), (radius, long - d), (radius * 0.9, long - d * 0.6), (radius * 0.55, long - d * 0.18), (0.0, long)]
    low, belt = mix(color, DARK, 0.45), mix(color, rng.choice([ORANGE, RUST, DARK, DARK]), 0.55)
    tones = [low, low, low, color, color, belt, belt, color, color, low, low, low]
    parts = [lathe(rows, color, sides, tones)]
    for i in range(bands):
        z = d + (long - 2 * d) * (0.12 + 0.76 * i / max(bands - 1, 1))
        parts.append(lathe([(radius - 0.1, z - 0.5), (radius + 0.28, z - 0.4), (radius + 0.28, z + 0.4), (radius - 0.1, z + 0.5)], DARK, sides, [SEAM, GREY, GREY, SEAM]))
    parts += [bar((radius * 1.04, 0, d), (radius * 1.04, 0, long - d), 0.2, DARK, 3), lathe([(0.9, -0.7), (1.0, 0.5)], DARK, 6), lathe([(0.9, long - 0.4), (0.7, long + 0.9), (0, long + 0.9)], DARK, 6)]
    return mat(METAL, parts)


def block(at, size, chamfer, rng, color=HULL, step=5.0, lit=(), vertical=True, count=None, rim=0.2, pane=(1.3, 1.6), levels=None):
    """Cabin: plated walls, lid with a low parapet. `lit`: sides with windows out of "xXyY" (X = +x)."""
    w, d, h = size
    ring = section(w, d, chamfer, step)
    zs = [0, 0.8] + [0.8 + (h - 2.2) * (i + 1) / max(round((h - 2) / step), 1) for i in range(max(round((h - 2) / step), 1))] + [h - 0.6, h]
    size_at = lambda z: 0.94 if z == 0 or z == h else 1.0
    rows = [[V((x * size_at(z), y * size_at(z), z)) for x, y in ring] for z in zs]
    n = len(rows) - 1
    tones = {}

    def tone(i, j):
        if i in (0, n - 1):
            return (mix(color, DARK, 0.6), False)
        c = tint(color, rng, 0.09)
        r = rng.random()
        return mix(c, DARK, 0.45) if r < 0.1 else mix(c, OCHRE, 0.25) if r < 0.18 else c
    parts = mat(METAL, [loft(rows, tone, rim), cap(rows[-1], UP, mix(color, DARK, 0.35), 0.12), cap(rows[0], -UP, SEAM)])
    runs = []
    for side in lit:
        out = {"x": -X, "X": X, "y": -Y, "Y": Y}[side]
        along = V((-out.y, out.x, 0))
        far, half = (w / 2, d / 2 - chamfer) if side in "xX" else (d / 2, w / 2 - chamfer)
        for z in levels or [3.4 + 5.2 * i for i in range(max(int((h - 2.5) / 5.2), 1))]:
            c = count or max(int(half * 2 / 2.6), 1)
            runs.append((out * far - along * half * 0.92 + UP * z, out * far + along * half * 0.92 + UP * z, out, c, *pane))
    return put(parts + (windows(runs, rng) if runs else []), at)


def roof_kit(at, w, d, rng, count=5):
    """What stands on a roof: coolers, pipes, a hatch, a whip aerial."""
    x0, y0, z = at
    parts = []
    for i in range(count):
        x, y = x0 + rng.uniform(-0.38, 0.38) * w, y0 + rng.uniform(-0.38, 0.38) * d
        kind = i % 4
        if kind == 0:
            sx, sy, sz = rng.uniform(1.6, 3.2), rng.uniform(1.4, 2.4), rng.uniform(0.9, 1.9)
            parts += [q.box((x, y, z + sz / 2), (sx, sy, sz), mix(GREY, DARK, rng.random() * 0.6), (0, 0, rng.choice((0, 90))))]
            parts += [bar((x - sx * 0.3, y, z + sz), (x - sx * 0.3, y, z + sz + 0.5), 0.5, SOOT, 6, None, True)]
        elif kind == 1:
            parts.append(k.tube([(x, y, z, 0.28), (x, y, z + 1.2, 0.28), (x + 1.2, y, z + 1.6, 0.28), (x + rng.uniform(2, 4), y, z + 1.6, 0.28)], GREY, sides=4, steps=1))
        elif kind == 2:
            parts.append(bar((x, y, z), (x, y, z + rng.uniform(3.5, 8)), 0.14, GREY, 3, 0.05))
        else:
            parts += [put(lathe([(1.0, 0), (1.1, 0.5), (0.8, 0.8), (0, 0.9)], DARK, 8, [DARK, ORANGE, GREY, GREY]), (x, y, z))]
    return mat(METAL, parts)


def dish(at, way, r, color=HULL, sides=14):
    """Bowl with ribs behind it and a horn on three legs."""
    bowl = lathe([(0.3, 0.0), (r * 0.5, r * 0.09), (r * 0.85, r * 0.26), (r, r * 0.37), (r * 0.97, r * 0.42), (r * 0.82, r * 0.3), (r * 0.45, r * 0.13), (0, r * 0.05)], color, sides, [DARK, GREY, GREY, GREY, o.worn(color), color, color, mix(color, DARK, 0.3)])
    tip = V((0, 0, r * 0.75))
    parts = [bowl, lathe([(0.0, r * 0.66), (r * 0.09, r * 0.68), (r * 0.06, r * 0.86), (0, r * 0.88)], DARK, 6), bar((0, 0, -r * 0.22), (0, 0, 0.1), r * 0.12, DARK, 6)]
    parts += [bar((math.cos(a) * r * 0.8, math.sin(a) * r * 0.8, r * 0.3), tip, 0.13, DARK, 3) for a in (0.3, 2.4, 4.5)]
    for ob in parts:
        ob.data.transform(Matrix.Translation(at) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return mat(METAL, parts)


def lantern(at, size=1.0, color=WARM):
    """Ship's lantern on a cable: cap, cage, flame. 2 high."""
    small = size < 1.2
    parts = mat(METAL, [lathe([(0.15, 0.3), (0.95, -0.4)], DARK, 6), lathe([(0.75, -2.0), (0, -2.35)], DARK, 6)] + [bar((math.cos(a) * 0.78, math.sin(a) * 0.78, -0.45), (math.cos(a) * 0.78, math.sin(a) * 0.78, -2.05), 0.1, DARK) for a in (() if small else (0.4, 2.5, 4.6))])
    parts += mat(GLOW, lathe([(0.45, -0.45), (0.7, -1.1), (0.5, -2.0)], color, 5 if small else 6))
    for ob in parts:
        ob.data.transform(Matrix.Scale(size, 4))
    return put(parts, at)


def garland(a, b, sag, count, rng, size=0.8):
    """Cable from tower to pad with lanterns on it: what a pilot steers by."""
    a, b = V(a), V(b)
    at = lambda u: a.lerp(b, u) - UP * sag * 4 * u * (1 - u)
    parts = mat(LATTICE, k.tube([(*at(i / 8), 0.13) for i in range(9)], SOOT, sides=3, steps=1))
    for i in range(count):
        parts += lantern(at((i + 1) / (count + 1)) - UP * 0.2, size * rng.uniform(0.85, 1.15))
    return parts


def rail(points, high=3.4, color=GREY, gap=6.0):
    parts, points = [], [V(p) for p in points]
    for a, b in zip(points, points[1:]):
        n = max(round((b - a).length / gap), 1)
        parts += [bar(a.lerp(b, i / n), a.lerp(b, i / n) + UP * high, 0.16, color, 3) for i in range(n + 1)]
        parts += [bar(a + UP * z, b + UP * z, r, c, 3) for z, r, c in ((high, 0.2, mix(ORANGE, GREY, 0.55)), (high * 0.5, 0.1, DARK))]
    return mat(LATTICE, parts)


def sheet(parts, reach=6.0, shade=0.55):
    return o.done(parts, reach=reach, shade=shade, ground=0.0, smooth=32)


# ---------------------------------------------------------------- the harbour

# number: middle of the pad (top), root of its pier on the edge of the deck
PADS = [((-27, -93, 0), (-9, -50, 0)), ((28, -97, -6), (10, -50, 0)), ((-74, -50, 6), (-21, -33, 0)), ((74, -45, 0), (21, -30, 0)), ((-90, -3, 0), (-21, -7, 0)), ((90, 3, 7), (21, 0, 0))]
PAD_R = 14.0
WHEEL = V((0, 38, 4))  # axis of the turning wheel, along Y
WHEEL_R = 60.0


def pad(number, rng):
    """Landing pad, top at 0, approach from outside (-Y): plates, painted ring, catch arms, lamps, lattice cone below."""
    n = 16
    ring = lambda r, z=0.0: [V((math.cos((i + 0.5) / n * TAU) * r, math.sin((i + 0.5) / n * TAU) * r, z)) for i in range(n)]
    plate = mix(DARK, GREY, 0.35)
    steps = [(0.02, plate), (4.2, plate), (8.6, mix(ORANGE, DARK, 0.25)), (9.7, plate), (13.2, mix(HULL, DARK, 0.3)), (14.2, None)]
    items = []
    for (r0, c), (r1, _) in zip(steps, steps[1:]):
        a, b = ring(r0), ring(r1)
        for i in range(n):
            worn = 0.55 if c != plate and noise.noise(V((i * 0.9, r0, number))) > 0.12 else 0.0
            items.append(([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]], UP, mix(tint(c, rng, 0.14), plate, worn), 0.16 if r1 - r0 > 2 else 0, 0.0))
    parts = mat(METAL, [quads(items, "Pad")])
    rows = [ring(14.2, 0.0), ring(14.8, -0.5), ring(14.8, -1.6), ring(12.6, -2.6), ring(6.0, -3.2)]
    parts += mat(METAL, [loft(rows, lambda i, j: (GREY if i < 1 else (mix(ORANGE, DARK, 0.2) if j % 4 == 0 else DARK) if i == 1 else SEAM, False), 0), cap(rows[-1], -UP, SOOT)])
    bars = [([(-4 + i * 1.5, -7.4, 0.14), (-3.1 + i * 1.5, -7.4, 0.14), (-3.1 + i * 1.5, -4.8, 0.14), (-4 + i * 1.5, -4.8, 0.14)], UP, HULL, 0, 0) for i in range(number)]  # the number, as strokes
    parts += mat(METAL, quads(bars, "Strokes"))
    for i in range(8):
        a = (i + 0.5) / 8 * TAU
        d = V((math.cos(a), math.sin(a), 0))
        parts += put(mat(METAL, lathe([(0.8, -0.3), (0.62, 0.3)], DARK, 4)) + mat(GLOW, lathe([(0.6, 0.28), (0, 0.75)], WARM, 4)), d * 14.25)
    for i in range(0, n, 2):  # ribs of the belly
        parts += mat(LATTICE, bar(ring(13.6, -2.1)[i], ring(5.8, -3.5)[i], 0.34, mix(ORANGE, DARK, 0.3) if i % 8 == 0 else GREY, 3))
    low = ring(5.6, -3.0)
    for i in range(0, n, 4):  # struts of the cone
        parts += mat(LATTICE, [bar(low[i], V((0, 0, -11)), 0.32, GREY, 3), bar(ring(12.2, -2.5)[i], V((0, 0, -11)), 0.28, GREY, 3)])
    parts += mat(METAL, [lathe([(0, -13.6), (1.5, -13.0), (1.9, -11.2), (1.2, -9.6), (0, -9.4)], DARK, 8, [SOOT, DARK, ORANGE, GREY, GREY])])
    for s in (-1, 1):  # catch arms, folded back beside the pier
        root, knee, hand = V((s * 9.5, 11.6, -0.6)), V((s * 12.8, 13.6, 4.2)), V((s * 15.6, 10.2, 6.0))
        parts += mat(METAL, [bar(root, knee, 0.55, GREY, 5), bar(knee, hand, 0.42, ORANGE, 5, 0.3), put(lathe([(0.0, -0.8), (0.8, -0.6), (0.8, 0.6), (0, 0.8)], DARK, 6), knee, pitch=90), q.box(hand, (0.8, 2.2, 1.4), SOOT, (20, 0, s * 30))])
    return parts


def pier(a, b, rng, lamps=3):
    """Walkway from the deck to a pad: plates on a lattice girder, rails, low lamps, a supply pipe."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    side = V((-way.y, way.x, 0)).normalized()
    n = max(round((b - a).length / 4.6), 3)
    items = []
    for i in range(n):
        p, r = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
        c = tint(mix(DARK, GREY, 0.5), rng, 0.14)
        items.append(([p - side * 3.6, p + side * 3.6, r + side * 3.6, r - side * 3.6], UP, mix(c, OCHRE, 0.3) if rng.random() < 0.12 else c, 0.14, 0.0))
    for s in (-1, 1):
        items.append(([a + side * s * 3.6, b + side * s * 3.6, b + side * s * 3.75 - UP * 0.9, a + side * s * 3.75 - UP * 0.9], side * s, mix(ORANGE, GREY, 0.6), 0, 0))
    items.append(([a - side * 3.7 - UP * 0.9, a + side * 3.7 - UP * 0.9, b + side * 3.7 - UP * 0.9, b - side * 3.7 - UP * 0.9], -UP, SEAM, 0, 0))
    parts = mat(METAL, quads(items, "Pier"))
    parts += truss(a - UP * 3.2, b - UP * 2.6, 6.4, 4.6, max(round((b - a).length / 6.5), 3), sides=3, chord=0.36, lace=0.2, end=0.8)
    for s in (-1, 1):
        parts += rail([a + side * s * 3.45, b + side * s * 3.45], gap=7.5)
    parts += mat(METAL, k.tube([(*(a + side * 4.4 - UP * 1.2), 0.42), (*(b + side * 4.4 - UP * 1.2), 0.42)], RUST, sides=5, steps=1))
    for i in range(lamps):
        p = a.lerp(b, (i + 0.6) / lamps) - side * 3.5 * (1 if i % 2 else -1) + UP * 1.1
        parts += put(mat(GLOW, lathe([(0, -0.4), (0.4, -0.2), (0.4, 0.2), (0, 0.4)], WARM, 5)), p)
    return parts


def pad_frame(i):
    """Direction outward (from the pier to the pad), flat."""
    (px, py, _), (rx, ry, _) = PADS[i]
    return V((px - rx, py - ry, 0)).normalized()


def edge_point(i):
    """Where the pier of pad i ends."""
    p, d = V(PADS[i][0]), pad_frame(i)
    return p - d * 13.6


def piers(rng):
    parts = []
    for i, (at, root) in enumerate(PADS):
        d = pad_frame(i)
        parts += put(pad(i + 1, rng), at, yaw=math.degrees(math.atan2(d.x, -d.y)))
        parts += pier(root, edge_point(i), rng, 4 if i in (4, 5) else 3)
        # lamp mast at the inner edge, beside the pier
        side = V((-d.y, d.x, 0))
        foot = edge_point(i) + side * 4.6 - d * 2.0
        parts += truss(foot - UP * 2, foot + UP * 9.5, 1.3, 1.3, 4, GREY, 0.16, 0.08, up=d, sides=3, end=0.6)
        parts += lantern(foot + UP * 11.9, 1.5) + mat(METAL, bar(foot + UP * 9, foot + UP * 12.4, 0.16, DARK, 4))
    return parts


def lamp_point(i):
    d = pad_frame(i)
    return edge_point(i) + V((-d.y, d.x, 0)) * 4.6 - d * 2.0 + UP * 10


def hall(rng):
    """The belly under the deck: oldest part, once a freight lighter. Its flat top is the deck."""
    stations = [(-52, 19, 7), (-47, 33, 13), (-34, 41, 17), (-16, 42, 20), (2, 42, 21), (15, 36, 20), (25, 22, 15)]
    rows = []
    for y, w, h in stations:
        rows.append([V((x, y, z - h / 2 - 0.5)) for x, z in section(w, h, 4.2 if w > 25 else 3, 7.5)])
    n = min(len(r) for r in rows)
    shape = section(40, 20, 4.4, 7.0)  # all rows need the same points
    rows = []
    for y, w, h in stations:
        rows.append([V((x / 40 * w, y, (z - 10) / 20 * h - 0.5)) for x, z in shape])

    def tone(i, j):
        mid = sum((rows[i][j], rows[i][(j + 1) % len(shape)]), V((0, 0, 0))) / 2
        if mid.z > -0.8:
            return None  # the deck lies there
        c = tint(HULL, rng, 0.1)
        r = rng.random()
        if mid.z > -6:
            c = mix(c, ORANGE, 0.0)
        return mix(c, DARK, 0.55) if r < 0.16 else mix(c, RUST, 0.35) if r < 0.25 else c
    parts = mat(METAL, [loft(rows, tone, 0.26, 0.16), cap(rows[0], -Y, DARK, 0.25), cap(rows[-1], Y, DARK, 0.2)])
    runs = []
    for s in (-1, 1):
        for z, count in ((-6.6, 13), (-10.6, 13)):
            runs += [((s * 20.95, -32, z), (s * 20.95, 2, z), (s, 0, 0), count, 1.5, 1.7)]
        runs.append(((s * 18.5, -45.5, -6.4), (s * 20.6, -35, -6.6), (s, -0.28, 0), 4, 1.5, 1.7))
    runs.append(((-7, -52.2, -4.2), (7, -52.2, -4.2), (0, -1, 0), 6, 1.5, 1.6))
    parts += windows(runs, rng, 0.75)
    for s in (-1, 1):  # fenders and pipes along the sides
        parts += mat(METAL, [k.tube([(s * 21.6, -40, -2.2, 0.5), (s * 21.9, -10, -2.2, 0.5), (s * 21.4, 10, -2.2, 0.5), (s * 16, 22, -4, 0.5)], DARK, sides=5, steps=1)])
        parts += mat(METAL, [q.box((s * 21.6, y, -14), (2.2, 3.4, 3.6), mix(GREY, DARK, 0.5)) for y in (-26, -11, 3)])
    return parts


DECK = [(-20, -40), (-15, -51), (15, -51), (20, -40), (21, -20), (21, 4), (17, 20), (-17, 20), (-21, 4), (-21, -20)]


def deck(rng):
    """Roof of the belly: where people walk. Plates, a worn way from pier to pier, rails with gaps, stalls in open containers."""
    def inside(x, y):
        ok = True
        for (ax, ay), (bx, by) in zip(DECK, DECK[1:] + DECK[:1]):
            ok &= (bx - ax) * (y - ay) - (by - ay) * (x - ax) >= -0.01
        return ok
    step, items = 4.7, []
    ys = [-51 + i * 71 / 15 for i in range(16)]

    def half(y):  # half width of the deck at y
        return float(np.interp(y, [-51, -40, -20, 4, 20], [15, 20, 21, 21, 17]))
    for y0, y1 in zip(ys, ys[1:]):
        for i in range(9):
            u0, u1 = i / 4.5 - 1, (i + 1) / 4.5 - 1
            c = tint(mix(DARK, GREY, 0.42), rng, 0.13)
            mid = V(((u0 + u1) / 2 * 20, (y0 + y1) / 2))
            if abs(mid.x) < 3 or abs(mid.y + 31) < 3 or abs(mid.y + 3) < 3:
                c = mix(c, SAND, 0.28)  # walked bright
            items.append(([(u0 * half(y0), y0, 0), (u1 * half(y0), y0, 0), (u1 * half(y1), y1, 0), (u0 * half(y1), y1, 0)], UP, c, 0.12, 0.0))
    for a, b in zip(DECK, DECK[1:] + DECK[:1]):
        out = V((b[1] - a[1], a[0] - b[0], 0))
        items.append(([(*a, 0), (*b, 0), (b[0], b[1], -1.4), (a[0], a[1], -1.4)], out, mix(ORANGE, GREY, 0.45), 0, 0))
    parts = mat(METAL, quads(items, "Deck"))
    gaps = [V(r) for _, r in PADS]
    edge = DECK + DECK[:1]
    for a, b in zip(edge, edge[1:]):
        a, b = V((*a, 0)) * 0.985, V((*b, 0)) * 0.985
        if a.y > 15 and b.y > 15:
            continue
        way, long = (b - a).normalized(), (b - a).length
        cuts = [0.0]
        for g in gaps:
            s = (g - a).dot(way)
            if -3.9 < s < long + 3.9 and (a + way * s - g).length < 2.5:
                cuts += [max(s - 3.8, 0), min(s + 3.8, long)]
        cuts.append(long)
        for s0, s1 in zip(cuts[::2], cuts[1::2]):
            if s1 - s0 > 1:
                parts += rail([a + way * s0, a + way * s1], gap=5)
    # stalls: freight boxes with one wall cut out, warm inside
    for at, yaw, c in (((-14.5, -19.5, 0), 90, RUST), ((14.8, -15, 0), -90, PETROL), ((-9.5, -44.5, 0), 180, OCHRE)):
        if c is OCHRE:
            continue
        stall = container(rng, (12, 5.6, 6.6), c, True)
        stall += mat(GLOW, quads([([(-4.5, 1.9, 5.6), (4.5, 1.9, 5.6), (4.5, 2.1, 6.0), (-4.5, 2.1, 6.0)], (0, -1, -0.5), WARM, 0, 0), ([(-5.2, 2.05, 3.0), (5.2, 2.05, 3.0), (5.2, 2.05, 5.4), (-5.2, 2.05, 5.4)], -Y, mix(WARM, RUST, 0.45), 0, 0), ([(-5.6, -2.95, 6.05), (5.6, -2.95, 6.05), (5.6, -2.95, 6.35), (-5.6, -2.95, 6.35)], -Y, WARM, 0, 0)]))
        stall += mat(METAL, [q.box((0, -2.3, 1.7), (9.6, 1.2, 3.0), mix(c, DARK, 0.5)), q.box((-3, 1.2, 1.6), (2.6, 1.8, 2.6), OCHRE), q.box((1.2, 1.4, 1.3), (2.2, 1.6, 2.0), GREY)])
        awning = [V((x, y, z + (0.18 if i % 2 else 0))) for i, x in enumerate(np.linspace(-6, 6, 7)) for y, z in ((-2.6, 6.5), (-6.2, 5.3))]
        stall += mat(FABRIC, raw(awning, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(6)], [mix(c, SAND, 0.55) if i % 2 else SAND for i in range(14)], "Awning"))
        stall += mat(LATTICE, [bar((x, -6.1, 0), (x, -6.1, 5.3), 0.14, GREY, 3) for x in (-5.8, 5.8)])
        parts += put(stall, at, yaw=yaw)
    for i, (x, y, z, c) in enumerate(((-17, -37, 0, SAND), (-16.6, -34.6, 0, RUST), (-17, -36.4, 2.3, OCHRE), (16.6, -38.2, 0, PETROL), (16.4, -2, 0, SAND), (-16, 1, 0, GREY))):
        parts += mat(METAL, [q.box((x, y, z + 1.15), (2.6, 2.2, 2.3), c, (0, 0, rng.uniform(-14, 14)), edge=True)])
    parts += mat(METAL, [bar((3.5 * s, -47.5, 0.5), (3.5 * s + 4, -47.5, 0.5), 0.7, c, 6, None, True) for s, c in ((-3, OCHRE), (2, GREY))])
    return parts


def tower(rng):
    """Living quarters behind the deck: cabins piled up over the years, bridge with glass on top, mast."""
    parts = block((-2, 12, 0), (30, 15, 12.5), 2.0, rng, HULL, 5.0, "xXy", levels=[9.4], count=None)
    parts += block((6.5, 12.5, 12.5), (17, 13, 10.5), 1.6, rng, SAND, 4.6, "xXy")
    parts += block((-10.5, 13, 12.5), (12, 11, 8.0), 1.2, rng, PETROL, 4.4, "xy")
    parts += block((1.5, 13.5, 23), (15, 11, 9.6), 1.8, rng, HULL, 4.8, "xXy")
    parts += put(container(rng, (13, 5.4, 5.6), RUST), (-10, 13.5, 20.5), yaw=8)
    # bridge: wider than what carries it, leaning panes all round
    ring0, ring1, ring2 = section(15, 11, 3.0, 3.6), section(19, 14, 4.0, 4.6), section(17, 12.4, 3.6, 4.2)
    n = min(len(ring0), len(ring1), len(ring2))
    base = section(18, 13, 3.8, 4.4)
    rows = [[V((x * s + 1.5, y * s + 12.8, z)) for x, y in base] for s, z in ((0.78, 32.6), (0.98, 34.6), (1.0, 35.6), (1.1, 39.6), (1.1, 40.3), (0.9, 41.6))]
    parts += mat(METAL, [loft(rows, lambda i, j: None if i == 2 else tint(DARK if i in (0, 3) else HULL, rng, 0.08), 0.16), cap(rows[-1], UP, GREY, 0.15)])
    panes = []
    for j in range(len(base)):
        a, b, c, d = rows[2][j], rows[2][(j + 1) % len(base)], rows[3][(j + 1) % len(base)], rows[3][j]
        out = (a + b) / 2 - V((1.5, 12.8, 35.6))
        m = (a + b + c + d) / 4
        panes.append(([p.lerp(m, 0.1) for p in (a, b, c, d)], out, mix(WARM, rgb(150, 96, 60), rng.random() * 0.7), 0, 0))
        parts += mat(METAL, bar(a, d, 0.3, DARK, 4))
    parts += mat(GLOW, quads(panes, "Bridge"))
    # door to the deck
    parts += mat(METAL, [q.box((-2, 4.2, 4.8), (12, 1.2, 9.6), DARK), q.box((-2, 2.6, 9.4), (13.5, 3.6, 0.7), ORANGE)])
    parts += mat(GLOW, quads([([(-6.6, 3.45, 0.4), (2.6, 3.45, 0.4), (2.6, 3.45, 8.2), (-6.6, 3.45, 8.2)], (0, -1, 0), mix(WARM, rgb(150, 92, 56), 0.35), 0, 0)], "Door"))
    parts += mat(METAL, [bar((x, 3.2, 0), (x, 3.2, 8.4), 0.3, DARK, 4) for x in (-6.8, -3.6, -0.4, 2.8)])
    parts += roof_kit((-11, 13, 26.2), 8, 4, rng, 3) + roof_kit((13, 12, 23), 5, 10, rng, 4) + roof_kit((-14, 9, 12.5), 5, 5, rng, 3) + roof_kit((2, 13, 41.2), 12, 8, rng, 6)
    # stairs of pipes up the front, fire ladder
    for x in (-8.2, 10.8, 12.0):
        parts += mat(METAL, k.tube([(x, 4.8, 1, 0.42), (x, 4.6, 12, 0.42), (x * 0.9, 5.4, 14, 0.42), (x * 0.9, 5.6, 22, 0.42), (x * 0.7, 7, 24, 0.42), (x * 0.7, 7.4, 33, 0.42)], GREY if x < 11 else RUST, sides=5, steps=1))
    # mast
    top = V((1.5, 14.5, 41))
    parts += truss(top, top + UP * 30, 4.4, 4.4, 7, GREY, 0.3, 0.16, up=Y, sides=3, end=0.45)
    for z, long, turn in ((52, 11, 10), (60, 8, 70), (66, 6, 35)):
        d = V((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
        p = V((1.5, 14.5, z))
        parts += mat(METAL, [bar(p - d * long, p + d * long, 0.2, GREY, 3)] + [bar(p + d * x - UP * 1.6, p + d * x + UP * 1.6, 0.12, DARK, 3) for x in (-long, -long * 0.7, -long * 0.4, long * 0.4, long * 0.7, long)])
    parts += mat(METAL, [bar(top + UP * 30, top + UP * 45, 0.22, GREY, 4, 0.06)])
    parts += lantern(top + UP * 33.5, 2.2, rgb(255, 170, 96))
    parts += dish((-9, 13, 32), (-0.7, -0.6, 0.5), 7.0) + mat(LATTICE, [bar((-9, 14, 26), (-8.6, 13.4, 31.4), 0.4, DARK, 5), bar((-6, 15, 26), (-8.6, 13.4, 31.4), 0.25, DARK, 4)])
    return parts


def crane(rng):
    """Freight crane to the left, big dish to the right: two long gestures that make the outline lopsided."""
    root, head = V((-16, 20, 27)), V((-69, 22, 46))
    parts = truss(root, head, 4.6, 5.2, 9, mix(ORANGE, DARK, 0.18), 0.38, 0.2, end=0.55)
    parts += mat(METAL, [q.box((-15.5, 20, 24), (9, 8, 9), DARK, edge=True), q.box((-8, 21, 30), (7, 6, 5), GREY)])
    parts += truss((-16, 20, 27), (-20, 20, 50), 3, 3, 5, mix(ORANGE, DARK, 0.18), 0.28, 0.15, up=Y, end=0.5)
    parts += mat(LATTICE, [bar((-20, 20, 50), root.lerp(head, u) + UP * 2, 0.14, SOOT, 3) for u in (0.45, 0.72, 0.97)] + [bar((-20, 20, 50), (-6, 21, 32), 0.14, SOOT, 3)])
    hook = root.lerp(head, 0.86)
    parts += mat(LATTICE, [bar(hook + V((s * 1.2, 0, -2.4)), hook + V((s * 4.2, 0, -17)), 0.11, SOOT, 3) for s in (-1, 1)])
    parts += put(container(rng, (13, 5.4, 5.6), PETROL), hook + V((0, 0, -22.6)), yaw=12)
    parts += lantern(head - UP * 3, 1.5)
    # dish on its own arm
    foot, neck = V((16, 18, 20)), V((38, 20, 38))
    parts += truss(foot, neck, 4, 4, 5, GREY, 0.34, 0.18, end=0.7)
    parts += mat(METAL, [q.box(neck, (4.5, 4.5, 4.5), DARK, (0, 20, 30), edge=True)])
    parts += dish(neck + V((3, -2, 3)), (0.62, -0.45, 0.6), 13.5, HULL, 18)
    parts += mat(LATTICE, [bar(neck + V((3, -2, 3)) + V((math.cos(a) * 6, math.sin(a) * 5, math.sin(a + 1) * 4)) * 1.0, neck, 0.2, DARK, 3) for a in (0.5, 2.6, 4.7)])
    return parts


def keel(rng):
    """Below: fuel and water, freight on racks, the plumb lamp."""
    parts = []
    for (x, y), r, long, c in (((-7.5, -20), 6.0, 27, HULL), ((6.5, -24), 5.2, 23, SAND), ((-3, -6), 4.6, 31, GREY), ((8.5, -9), 5.6, 26, HULL)):
        parts += put(tank(r, long, c, rng, 14, 2), (x, y, -18 - long))
    parts += truss((0, -15, -20), (0, -15, -54), 5, 5, 7, GREY, 0.36, 0.2, up=Y, end=0.6)
    for z in (-26, -37):
        ring = section(27, 30, 7)
        parts += mat(LATTICE, [bar((a[0] + 0.5, a[1] - 15, z), (b[0] + 0.5, b[1] - 15, z), 0.34, DARK, 4) for a, b in zip(ring, ring[1:] + ring[:1])])
    parts += mat(METAL, [put(lathe([(0, -7), (1.6, -6.2), (3.4, -2.6), (3.4, 0), (2.2, 1.4), (0, 1.6)], DARK, 8, [SOOT, DARK, GREY, ORANGE, GREY, DARK]), (0, -15, -54))[0], bar((0, -15, -60), (0, -15, -66), 0.16, GREY, 3)])
    parts += mat(GLOW, put(lathe([(3.5, -2.3), (3.75, -1.8), (3.75, -0.8), (3.5, -0.3)], WARM, 8), (0, -15, -54)))
    # racks: rails under the belly, boxes hang on them
    for s, count, y0 in ((-1, 3, -36), (1, 2, -22)):
        x = s * 17.5
        parts += truss((x, -44, -23), (x, 14, -24.5), 3.6, 2.2, 9, DARK, 0.28, 0.15)
        parts += mat(LATTICE, [bar((x, y, -22), (x * 0.96, y, -15), 0.3, GREY, 4) for y in (-38, -20, -2, 11)])
        for i in range(count):
            for lay in range(2 if (i + s) % 2 else 1):
                parts += put(container(rng, (13, 5.4, 5.6)), (x + rng.uniform(-0.2, 0.2), y0 + i * 14.2, -30.2 - lay * 5.8), yaw=90)
    return parts


def spine(rng):
    """Fixed axle through the wheel, and behind it an old freighter that was welded on and never left: nose to the station, engines out."""
    oct_ = lambda y, r, z=4.0, n=12: [V((math.cos((i + 0.5) / n * TAU) * r, y, z + math.sin((i + 0.5) / n * TAU) * r)) for i in range(n)]
    parts = mat(METAL, [loft([oct_(y, r) for y, r in ((14, 7.0), (25, 7.0), (26, 8.2), (28.5, 8.2))], lambda i, j: tint(GREY if i != 1 else DARK, rng, 0.1), 0.2), loft([oct_(y, r) for y, r in ((47.5, 8.2), (50, 8.2), (51, 6.6), (58, 6.6))], lambda i, j: tint(GREY, rng, 0.1), 0.2)])
    # the ship
    n, old = 14, mix(RUST, GREY, 0.45)
    shape = [(56, 7.2, 6.4), (60, 9.6, 8.4), (66, 12.0, 10.4), (73, 12.8, 11.0), (80, 12.8, 11.0), (87, 12.8, 11.0), (93, 12.4, 10.6), (98, 11.0, 9.6), (102, 10.4, 9.2)]
    rows = [[V((math.cos((i + 0.5) / n * TAU) * rx, y, 4 + math.sin((i + 0.5) / n * TAU) * rz * (0.86 if math.sin((i + 0.5) / n * TAU) < 0 else 1.0))) for i in range(n)] for y, rx, rz in shape]
    gone = {(3, 1), (3, 2), (4, 2), (5, 9), (2, 12)}

    def tone(i, j):
        if (i, j) in gone:
            return None
        c = tint(mix(SAND, old, 0.55 if i % 2 else 0.35), rng, 0.13)
        if i == 2 and j % 7 in (0, 1, 5, 6):
            c = mix(ORANGE, old, 0.35)  # what is left of her company stripe
        return mix(c, DARK, 0.5) if rng.random() < 0.14 else c
    parts += mat(METAL, [loft(rows, tone, 0.24, 0.14), cap(rows[-1], Y, DARK, 0.1)])
    inner = [[p * 0.9 + V((0, p.y * 0.1, 0.4)) for p in row] for row in rows[2:7]]
    parts += mat(METAL, [loft(inner, lambda i, j: (SOOT, False), 0)])
    for i, j in gone:
        a, b = rows[i][j].lerp(rows[i][(j + 1) % n], 0.5), rows[i + 1][j].lerp(rows[i + 1][(j + 1) % n], 0.5)
        parts += mat(METAL, [bar(a, b, 0.3, RUST, 4)])
    for row, c in ((rows[1], DARK), (rows[3], GREY), (rows[6], DARK), (rows[8], GREY)):  # frames outside
        mid = sum(row, V((0, 0, 0))) / n
        big = [mid + (p - mid) * 1.05 for p in row]
        parts += mat(METAL, [loft([[p - Y * 0.7 for p in row], [p - Y * 0.5 for p in big], [p + Y * 0.5 for p in big], [p + Y * 0.7 for p in row]], lambda i, j: (c if i == 1 else SEAM, False), 0)])
    runs = [((s * 12.9, 74.5, 5.6), (s * 12.9, 92, 5.6), (s, 0, 0.1), 8, 1.2, 1.2) for s in (-1, 1)] + [((-6, 74, 14.4), (-6, 86, 14.4), (-0.45, 0, 1), 5, 1.3, 1.3)]
    parts += windows(runs, rng, 0.6)
    # engines, cold for a long time
    for x, z, r in ((-5, 7.4, 3.9), (5, 7.4, 3.9), (0, -0.6, 3.4)):
        bell = lathe([(r * 0.45, 0), (r * 0.5, 1.8), (r * 0.8, 4.4), (r, 8.0), (r * 0.94, 8.0), (r * 0.7, 4.2), (0, 1.6)], DARK, 12, [DARK, GREY, RUST, mix(RUST, SOOT, 0.3), SOOT, SOOT, SOOT])
        parts += mat(METAL, put(bell, (x, 101.6, z), pitch=-90))
    # fin, and stub wings that now carry radiators
    fin = [V((0, 84, 14)), V((0, 101, 12.5)), V((0, 104, 31)), V((0, 97, 33))]
    parts += mat(METAL, [quads([([(fin[0].lerp(fin[1], u) + X * s * 0.9).lerp(fin[3].lerp(fin[2], u) + X * s * 0.35, v) for u, v in ((u0, v0), (u0 + 0.5, v0), (u0 + 0.5, v0 + 1 / 3), (u0, v0 + 1 / 3))], X * s, mix(ORANGE, old, 0.3) if v0 > 0.6 else tint(old, rng, 0.14), 0.24, 0.1) for s in (-1, 1) for u0 in (0, 0.5) for v0 in (0, 1 / 3, 2 / 3)] + [([fin[i] + X * (0.9 if i in (0, 1) else 0.35), fin[(i + 1) % 4] + X * (0.9 if (i + 1) % 4 in (0, 1) else 0.35), fin[(i + 1) % 4] - X * (0.9 if (i + 1) % 4 in (0, 1) else 0.35), fin[i] - X * (0.9 if i in (0, 1) else 0.35)], (fin[i] + fin[(i + 1) % 4]) / 2 - V((0, 96, 22)), ORANGE if i == 2 else old, 0, 0) for i in range(4)])])
    for s, tilt in ((-1, 14), (1, -6)):
        parts += truss((s * 11, 82, 4), (s * 21, 82, 4 + s * tilt * 0.1), 3.4, 3.4, 2, GREY, 0.34, 0.18)
        items = []
        for i in range(5):
            for j in range(3):
                x0, y0 = i * 5.2, -13 + j * 8.8
                items += [([(x0, y0, 0), (x0 + 4.8, y0, 0), (x0 + 4.8, y0 + 8.3, 0), (x0, y0 + 8.3, 0)], UP * z, mix(tint(HULL, rng, 0.08), DARK, 0.12 if z > 0 else 0.5) if (i, j, s) != (3, 2, 1) else SOOT, 0.3 if z > 0 else 0, 0.05) for z in (1, -1)]
        wing = mat(METAL, [quads(items, "Radiator")] + [bar((0, y, -0.3), (26, y, -0.3), 0.3, DARK, 4) for y in (-8.6, 0, 9)] + [bar((-1, -13, 0), (-1, 13.5, 0), 0.5, RUST, 5)])
        parts += put(wing, (s * 21.5, 82, 4 + s * tilt * 0.1), yaw=0 if s > 0 else 180, roll=-tilt)
    # welded on: braces, cables, a patch
    for a in (40, 130, 215, 320):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        parts += mat(LATTICE, [bar(V((0, 51.4, 4)) + d * 7.6, V((0, 63, 4)) + d * 10.2, 0.5, ORANGE, 4)])
    return parts


def lights(rng):
    """Cables from the tower to every pad."""
    parts = []
    for i, (from_, sag, count) in enumerate((((-7, 7, 33), 7, 5), ((9, 7, 33), 7, 5), ((-7, 8, 31), 6, 6), ((11, 9, 32), 6, 6), ((-9, 12, 30), 6, 7), ((12, 13, 31), 6, 6))):
        parts += garland(from_, lamp_point(i) + UP * 1.6, sag, count, rng)
    parts += garland((1.5, 14.5, 69), (-67, 22, 47), 7, 6, rng, 1.1)  # never across the wheel
    return parts


def space_station():
    rng = random.Random(41)
    home = [hall(rng), deck(rng), tower(rng), spine(rng), lights(rng), piers(rng), crane(rng), keel(rng)]
    full = {METAL: 0, "metal_b": 0}  # everything of metal in two meshes, because one holds 15,000 at most
    weigh = lambda ob: sum(len(f.vertices) - 2 for f in ob.data.polygons)
    groups = [[ob for ob in part if ob.get("mat", METAL) in (METAL, LATTICE)] for part in home]
    for group in sorted(groups, key=lambda g: -sum(map(weigh, g))):
        mesh = min(full, key=full.get)
        full[mesh] += sum(map(weigh, group))
        for ob in group:
            ob["mat"] = mesh
    return sheet([ob for part in home for ob in part], 7.0)


# ---------------------------------------------------------------- the wheel: origin on its axis, turns about Y

def on_wheel(u, axial, radial):
    """u = angle in degrees; axial along Y; radial outwards from the middle line of the rim."""
    a = math.radians(u)
    return V((math.cos(a) * (WHEEL_R + radial), axial, math.sin(a) * (WHEEL_R + radial)))


def rim_hull(a0, a1, w, h, rng, color, off=0.0, cells=4, chamfer=2.2, step=8.2, lids=True):
    """Curved cabin between two angles. Section: w along the axis, h along the radius."""
    shape = section(w, h, chamfer, step)
    rows = [[on_wheel(a0 + (a1 - a0) * i / cells, x, z + off) for x, z in shape] for i in range(cells + 1)]

    def tone(i, j):
        c = tint(color, rng, 0.1)
        r = rng.random()
        return mix(c, DARK, 0.5) if r < 0.12 else mix(c, OCHRE, 0.3) if r < 0.18 else c
    parts = [loft(rows, tone, 0.24, 0.14)]
    if lids:
        parts += [cap(rows[0], rows[0][0] - rows[1][0], DARK, 0.15), cap(rows[-1], rows[-1][0] - rows[-2][0], DARK, 0.15)]
    return mat(METAL, parts)


def rim_windows(a0, a1, w, rows, rng, cells=4, count=3):
    runs = []
    for i in range(cells):
        u0, u1 = a0 + (a1 - a0) * i / cells, a0 + (a1 - a0) * (i + 1) / cells
        for s in (-1, 1):
            for r in rows:
                runs.append((on_wheel(u0 + 0.5, s * w / 2, r), on_wheel(u1 - 0.5, s * w / 2, r), (0, s, 0), count, 1.35, 1.6))
    return windows(runs, rng, 0.7)


def rim_truss(a0, a1, w, h, rng, bays=3, color=GREY):
    """Bare lattice between two collars, straight."""
    a, b = on_wheel(a0, 0, 0), on_wheel(a1, 0, 0)
    return truss(a, b, w, h, bays, color, 0.46, 0.26, up=(a + b).normalized())


def rim_put(parts, u, axial, radial, turn=0.0):
    """Stands a thing on the wheel: its floor is outwards (that is where weight pulls), its X runs along the rim."""
    a = math.radians(u)
    out = V((math.cos(a), 0, math.sin(a)))
    along = V((-math.sin(a), 0, math.cos(a)))
    m = Matrix((along, -Y if along.cross(-out).dot(Y) < 0 else Y, -out)).transposed()
    m = (m @ Matrix.Rotation(math.radians(turn), 3, "Z")).to_4x4()
    for ob in flat(parts):
        ob.data.transform(Matrix.Translation(on_wheel(u, axial, radial)) @ m)
    return flat(parts)


def space_station_ring():
    """Twelve modules from twelve decades: cabins, freight, tanks, one greenhouse, one gap that is being mended."""
    rng, parts = random.Random(77), []
    kinds = ["hab", "cargo", "double", "hab", "tank", "double", "green", "hab", "cargo", "mend", "hab", "tank"]
    tones = [HULL, GREY, HULL, SAND, GREY, mix(HULL, PETROL, 0.35), GREY, HULL, GREY, GREY, mix(SAND, RUST, 0.25), GREY]
    for i, (kind, color) in enumerate(zip(kinds, tones)):
        a0, a1 = i * 30 + 1.0, i * 30 + 29.0
        if kind in ("hab", "double"):
            w, h = (16, 10) if kind == "hab" else (17, 9)
            parts += rim_hull(a0, a1, w, h, rng, color)
            parts += rim_windows(a0, a1, w, (2.4, -1.6) if kind == "hab" else (1.6, -2.0), rng, count=4)
            if kind == "double":
                parts += rim_hull(a0 + 5, a1 - 4, 10, 6.5, rng, mix(color, GREY, 0.5), -7.4, 3, 1.6)
                parts += rim_windows(a0 + 5, a1 - 4, 10, (-7.2,), rng, 3, 3)
            for u in (a0 + 4, a0 + 15, a0 + 23):  # coolers and lockers on the outer side
                parts += rim_put(mat(METAL, [q.box((0, 0, -0.9), (rng.uniform(3, 5), rng.uniform(4, 9), 2.0), mix(GREY, DARK, rng.random()), edge=True)]), u, rng.uniform(-2, 2), h / 2)
            if kind == "hab":
                parts += rim_put(roof_kit((0, 0, 0), 16, 9, rng, 5), i * 30 + 15, 0, -h / 2)
            for s in (-1, 1):  # pipe along the edge
                parts += mat(METAL, k.tube([(*on_wheel(a0 + (a1 - a0) * j / 4, s * (w / 2 - 0.6), h / 2 + 0.3), 0.4) for j in range(5)], RUST if s > 0 else DARK, sides=4, steps=1))
        else:
            parts += rim_truss(a0 - 1, a1 + 1, 11 if kind != "tank" else 6, 6 if kind != "tank" else 7, rng, 4, mix(ORANGE, DARK, 0.35) if kind == "mend" else GREY)
            mid = i * 30 + 15
            sink = WHEEL_R * (1 - math.cos(math.radians(14)))
            if kind == "cargo":
                for j, x in enumerate((-9.6, 0, 9.6)):
                    for y in (-5.8, 5.8):
                        if (j, y, i) in ((2, 5.8, 1), (0, -5.8, 8)):
                            continue
                        parts += rim_put(put(container(rng, (9.0, 5.4, 5.6), n=5), (x, y, 0)), mid, 0, -sink - 0.0 + 2.8 - 5.0)
                        if (j + i) % 3 == 0:
                            parts += rim_put(put(container(rng, (9.0, 5.4, 5.6), n=5), (x, y, 5.8)), mid, 0, -sink + 2.8 - 5.0)
                parts += rim_put(mat(METAL, [q.box((0, 0, 0), (28, 12.5, 0.7), DARK)]), mid, 0, -sink - 1.6)
            elif kind == "tank":
                for y, r, c in ((-6.4, 4.0, HULL), (6.4, 4.0, mix(HULL, RUST, 0.3))):
                    parts += rim_put(put(tank(r, 26, c, rng, 12, 3), (-13, y, 0), roll=90), mid, 0, -sink + 0.5)
                parts += rim_put(put(tank(2.6, 20, OCHRE, rng, 10, 2), (-10, 0, 6.2), roll=90), mid, 0, -sink)
            elif kind == "green":
                parts += rim_hull(a0, a1, 15, 4.5, rng, GREY, 3.0, 4, 1.2)
                arch = [(-7.0, 0.8), (-6.4, -3.6), (-3.2, -6.8), (3.2, -6.8), (6.4, -3.6), (7.0, 0.8)]
                rows = [[on_wheel(a0 + 0.6 + (a1 - a0 - 1.2) * j / 6, x, z) for x, z in arch] for j in range(7)]
                glass = []
                for r0, r1 in zip(rows, rows[1:]):
                    for j in range(5):
                        c = [r0[j], r0[j + 1], r1[j + 1], r1[j]]
                        glass.append((c, sum(c, V((0, 0, 0))) / 4 - (sum(r0, V((0, 0, 0))) + sum(r1, V((0, 0, 0)))) / 12, rgb(190, 214, 206), 0, 0))
                parts += mat(GLASS, quads(glass, "Glass"))
                parts += mat(LATTICE, [bar(a, b, 0.32, HULL, 3) for row in rows for a, b in zip(row, row[1:])] + [bar(r0[j], r1[j], 0.2, GREY, 3) for r0, r1 in zip(rows, rows[1:]) for j in (1, 2, 3, 4)])
                for j in (0, -1):
                    parts += mat(METAL, cap(rows[j], rows[j][0] - rows[1 if j == 0 else -2][0], DARK, 0.1))
                strips = [([on_wheel(u, s * 1.6 - 0.35, -5.9), on_wheel(u, s * 1.6 + 0.35, -5.9), on_wheel(u + 3.4, s * 1.6 + 0.35, -5.9), on_wheel(u + 3.4, s * 1.6 - 0.35, -5.9)], on_wheel(u, 0, 1), rgb(255, 214, 160), 0, 0) for u in np.linspace(a0 + 2, a1 - 5, 5) for s in (-1, 1)]
                parts += mat(GLOW, quads(strips, "Growlight"))
                leaf = []
                for _ in range(90):
                    u, x = rng.uniform(a0 + 1.5, a1 - 1.5), rng.choice((-4.6, 0, 4.6)) + rng.uniform(-1.1, 1.1)
                    high, lean = rng.uniform(1.2, 3.8), rng.uniform(-1.4, 1.4)
                    c = mix(rgb(70, 96, 58), rgb(132, 140, 76), rng.random())
                    leaf.append(raw([on_wheel(u - 0.6, x, 0.9), on_wheel(u + 0.6, x + 0.3, 0.9), on_wheel(u + lean, x + rng.uniform(-1.2, 1.2), 0.9 - high)], [(0, 1, 2)], [mix(c, SOOT, 0.4)] * 2 + [c], "Leaf"))
                for ob in leaf[:60]:  # from both sides, then they can be part of the metal mesh: nobody gets closer than the glass
                    at, c = [v.co.copy() for v in ob.data.vertices], [tuple(d.color[:3]) for d in ob.data.color_attributes["Col"].data]
                    parts += mat(METAL, raw(at + at, [(0, 1, 2), (5, 4, 3)], c + c, "Leaf"))
            else:  # mend: two plates hang on cables, work lamps burn
                parts += rim_hull(a0, a0 + 8, 15, 9, rng, HULL, 0, 1)
                parts += mat(METAL, [loft([[on_wheel(u, x, z) for x, z in section(15, 9, 2.2, 6)] for u in (a1 - 9, a1 - 4.5, a1)], lambda r, j: None if (r, j) in ((0, 0), (0, 1), (0, 5), (0, 6), (1, 5), (0, 9), (0, 8)) else tint(mix(ORANGE, GREY, 0.75), rng, 0.1), 0.24)])
                for u, y, turn in ((mid - 1, -7.6, 12), (mid + 5, 7.6, -12)):
                    parts += rim_put(mat(METAL, quads([([(-3.4, 0, -3), (3.4, 0, -3), (3.4, 0, 3), (-3.4, 0, 3)], Y * s, HULL if s < 0 else DARK, 0.3, 0.1) for s in (-1, 1)], "Loose")) + mat(LATTICE, [bar((s * 3, 0, 3), (s, -y * 0.5, 9), 0.1, SOOT) for s in (-1, 1)]), u, y, 0, turn)
                parts += rim_put(lantern((0, 0, 0), 1.6), mid - 3, 0, -6) + rim_put(lantern((0, 0, 0), 1.6), mid + 4, 3, -5)
        # collar between two modules
        shape = section(18.5, 11.6, 3.0)
        r = lambda u, s: [on_wheel(u, x * s, z * s) for x, z in shape]
        u = i * 30
        parts += mat(METAL, [loft([r(u - 1.1, 0.8), r(u - 0.9, 1), r(u + 0.9, 1), r(u + 1.1, 0.8)], lambda a, j: (mix(ORANGE, DARK, 0.3) if i % 4 == 0 and a == 1 and j % 2 == 0 else GREY if a == 1 else SEAM, False), 0)])
        for s in (-1, 1):  # marker lamp on both faces
            parts += mat(GLOW, [put(lathe([(0.9, 0), (0.7, 0.5), (0, 0.6)], WARM, 6), on_wheel(u, s * 9.3, 0), pitch=90 if s < 0 else -90)[0]])
    # spokes
    hub = lambda u, y=0.0, r=9.5: V((math.cos(math.radians(u)) * r, y, math.sin(math.radians(u)) * r))
    for u, kind in ((75, "lift"), (195, "lift"), (315, "truss")):
        a, b = hub(u), on_wheel(u, 0, -4.5)
        if kind == "lift":
            way = (b - a).normalized()
            side = V((-way.z, 0, way.x))
            rows = [[a.lerp(b, i / 4) + Y * x * s + side * z * s for x, z in section(6.4, 6.4, 1.7)] for i, s in enumerate((1.25, 1, 1, 1, 1.25))]
            parts += mat(METAL, loft(rows, lambda i, j: tint(HULL if (i + j) % 5 else GREY, rng, 0.08), 0.22))
            parts += windows([(a.lerp(b, 0.12) + Y * s * 3.25, a.lerp(b, 0.9) + Y * s * 3.25, (0, s, 0), 9, 1.3, 1.5) for s in (-1, 1)], rng, 0.55)
            parts += mat(METAL, [k.tube([(*(a + side * 4.1), 0.45), (*(b + side * 4.1), 0.45)], RUST, sides=5, steps=1)])
        else:
            parts += truss(a, b, 6, 6, 8, GREY, 0.42, 0.22, up=Y)
            parts += mat(METAL, [k.tube([(*a, 1.1), (*b, 1.1)], DARK, sides=6, steps=1)])
    for i in range(12):  # tension cables
        if i * 30 in (30, 90, 150, 210, 270, 330, 0, 120, 240):
            for s in (-1, 1):
                parts += mat(LATTICE, [bar(hub(i * 30 + s * 12, s * 7, 10.5), on_wheel(i * 30, s * 7, -4.4), 0.17, DARK, 3)])
    # hub with its bearing
    n = 18
    circle = lambda y, r: [V((math.cos(i / n * TAU) * r, y, math.sin(i / n * TAU) * r)) for i in range(n)]
    rows = [circle(y, r) for y, r in ((-8.6, 8.9), (-8.6, 11.2), (-6.6, 12.0), (-3.4, 12.0), (-2.8, 10.6), (2.8, 10.6), (3.4, 12.0), (6.6, 12.0), (8.6, 11.2), (8.6, 8.9))]
    parts += mat(METAL, [loft(rows, lambda i, j: (mix(ORANGE, DARK, 0.25) if i in (2, 6) and j % 3 == 0 else DARK if i in (0, 8, 3, 4, 5) else tint(GREY, rng, 0.1), False) if i not in (2, 6) or j % 3 == 0 else tint(GREY, rng, 0.1), 0.2)])
    parts += mat(METAL, [loft([circle(y, 8.9) for y in (-8.6, 8.6)], lambda i, j: (SOOT, False), 0)])
    for i in range(0, n, 3):
        for s in (-1, 1):
            parts += mat(GLOW, put(lathe([(0.7, 0), (0.5, 0.35), (0, 0.4)], WARM, 5), circle(s * 8.5, 10.1)[i], pitch=90 if s < 0 else -90))
    parts = flat(parts)
    for ob in parts:
        if ob.get("mat", METAL) == LATTICE:
            ob["mat"] = METAL
    return sheet(parts, 6.0)


# ---------------------------------------------------------------- marks on the ways: gate, race rings, buoy, photo frame

def circle_at(r, a, y=0.0):
    a = math.radians(a)
    return V((math.cos(a) * r, y, math.sin(a) * r))


def ring_truss(n, chords, chord, lace, color, start=0.0, skip=()):
    """Closed lattice hoop around Y. chords: (radius, y) of each long tube."""
    parts, dark = [], mix(color, DARK, 0.5)
    at = lambda i, c: circle_at(chords[c][0], start + i * 360 / n, chords[c][1])
    for c in range(len(chords)):
        for i in range(n):
            parts.append(bar(at(i, c), at(i + 1, c), chord, color, 3))
    for i in range(n):
        if i in skip:
            continue
        for c in range(len(chords)):
            d = (c + 1) % len(chords)
            parts.append(bar(at(i, c if i % 2 else d), at(i + 1, d if i % 2 else c), lace, dark, 3))
            if i % 2 == 0:
                parts.append(bar(at(i, c), at(i, d), lace, dark, 3))
    return mat(METAL, parts)


def nozzle(at, way, size=1.0, color=DARK):
    ob = lathe([(0.35, 0), (0.5, 0.5), (0.95, 1.7), (0.75, 1.5), (0, 0.5)], color, 7, [GREY, color, mix(RUST, color, 0.5), SOOT, SOOT])
    ob.data.transform(Matrix.Translation(at) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Scale(size, 4))
    return mat(METAL, ob)


def solar(at, w, h, nx, nz, rng, yaw=0.0, pitch=0.0, broken=()):
    """Cells in a frame, standing in XZ, front -Y."""
    items = []
    for i in range(nx):
        for j in range(nz):
            x0, z0 = -w / 2 + w * i / nx, -h / 2 + h * j / nz
            c = [(x0 + 0.12, 0, z0 + 0.12), (x0 + w / nx - 0.12, 0, z0 + 0.12), (x0 + w / nx - 0.12, 0, z0 + h / nz - 0.12), (x0 + 0.12, 0, z0 + h / nz - 0.12)]
            if (i, j) in broken:
                continue
            items += [(c, -Y, tint(rgb(44, 58, 84), rng, 0.2), 0, 0), (c, Y, mix(GREY, DARK, 0.3), 0, 0)]
    frame = [bar((-w / 2, 0, z), (w / 2, 0, z), 0.2, GREY, 3) for z in (-h / 2, h / 2)] + [bar((x, 0, -h / 2), (x, 0, h / 2), 0.2, GREY, 3) for x in (-w / 2, w / 2)]
    return put(mat(METAL, [quads(items, "Cells")] + frame), at, yaw=yaw, pitch=pitch)


def space_gate():
    """Landing gate: a light hoop, 120 wide inside, hung to one tall lattice mast. Ships go through along -Y."""
    rng, n = random.Random(5), 24
    parts = ring_truss(n, [(62.6, 0.0), (67.2, -3.0), (67.2, 3.0)], 0.5, 0.24, mix(GREY, HULL, 0.3))
    for i in range(12):  # lamp tubes between clamps, inside the hoop where nothing knocks them off
        a = i * 30
        for s in (-1, 1):
            pts = [circle_at(61.3, a + 2.2 + 12.8 * j, s * 0.95) for j in range(3)]
            parts += mat(GLOW, [bar(p, r, 0.55, (1, 1, 1), 4) for p, r in zip(pts, pts[1:])])
        out = circle_at(1, a)
        box_ = q.box((0, 0, 0), (3.0, 4.8, 4.2), ORANGE if i % 3 == 0 else DARK)
        parts += mat(METAL, put(box_, circle_at(63.0, a), roll=-a))
    # mast
    foot, top = V((-71.5, 0, -62)), V((-71.5, 0, 74))
    parts += mat(METAL, truss(foot, top, 5.2, 5.2, 15, mix(GREY, HULL, 0.3), 0.42, 0.22, up=Y, end=0.62))
    for z in (-36, 0, 36):  # where the hoop is clamped on
        x = -math.sqrt(67 ** 2 - z ** 2)
        parts += mat(METAL, [bar((-71.5, s * 1.6, z + d), (x, s * 2.6, z), 0.4, ORANGE, 4) for s in (-1, 1) for d in (-4, 4)])
        parts += mat(METAL, [q.box((-71.5, 0, z), (6.2, 6.2, 2.0), DARK)])
    parts += mat(METAL, [q.box((-74.5, 1, -20), (6.0, 7.0, 12.0), HULL), q.box((-74.8, 1, -12.6), (4.6, 5.4, 2.0), DARK), q.box((-77.8, 1, -20), (0.8, 5.0, 8.0), DARK)])
    parts += solar((-82.5, 0, 14), 13, 24, 2, 4, rng, broken=((0, 0),)) + mat(METAL, [bar((-73, 0, z), (-76, 0, z), 0.45, GREY, 4) for z in (6, 22)])
    parts += put(tank(3.6, 12, mix(HULL, RUST, 0.2), rng, 9, 0), (-71.5, 0, -74.5))
    for a in (0, 120, 240):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        parts += nozzle(V((-71.5, 0, -62.5)) + d * 3.6, d - UP * 0.4, 1.5)
    # head: lamp basket, whip
    head = mat(METAL, [lathe([(1.6, -1.2), (3.0, 0), (3.0, 0.7), (0, 0.7)], DARK, 8), lathe([(2.6, 4.2), (1.2, 5.2), (0, 5.3)], DARK, 8), bar((0, 0, 5.2), (0, 0, 8.5), 0.16, GREY, 3)] + [bar((math.cos(a) * 2.3, math.sin(a) * 2.3, 0.7), (math.cos(a) * 2.3, math.sin(a) * 2.3, 4.3), 0.2, DARK, 3) for a in (0.8, 2.37, 3.94, 5.51)])
    head += mat(GLOW, lathe([(0.0, 0.7), (1.5, 1.0), (1.7, 2.6), (1.2, 4.0), (0, 4.2)], (1, 1, 1), 7))
    parts += put(head, top)
    for s, end in ((1, top - UP * 2), (-1, foot + UP * 2)):  # stays: to the near side, and over spreaders round the back of the hoop; the opening stays free
        line = [end, circle_at(72, s * 92), circle_at(72, s * 64), circle_at(72, s * 36), circle_at(67, s * 12)]
        parts += mat(METAL, [bar(p, r, 0.14, DARK, 3) for p, r in zip(line, line[1:])] + [bar(end, circle_at(67, s * 122), 0.14, DARK, 3)] + [bar(circle_at(67.2, s * a, y), circle_at(72.2, s * a), 0.22, GREY, 3) for a in (92, 64, 36) for y in (-3, 3)])
    return sheet(parts, 4.0, 0.45)


def race_frame(rng, start=22.5, rich=True):
    """Eight corners with their own little thrusters hold an opening of 60: nothing in space stays where it is put."""
    n, r, parts = 8, 33.2, []
    steel = mix(GREY, HULL, 0.45)
    for i in range(n):
        a0, a1 = start + i * 45, start + (i + 1) * 45
        mend = i == 5
        for y in (-1.5, 1.5):
            parts += mat(METAL, bar(circle_at(r, a0, y), circle_at(r, a1, y), 0.42, ORANGE if mend else steel, 4 if rich else 3))
        for j in range(4) if rich else (0, 3):
            f = lambda u, y: circle_at(r, a0, y).lerp(circle_at(r, a1, y), u)
            parts += mat(METAL, bar(f(j / 4, -1.5 if j % 2 else 1.5), f((j + 1) / 4, 1.5 if j % 2 else -1.5), 0.2, DARK, 3))
        mid = (circle_at(r, a0) + circle_at(r, a1)) / 2
        out = mid.normalized()
        along = (circle_at(r, a1) - circle_at(r, a0)).normalized()
        for s in (-1, 1):  # lamp bar in a tray, one to each side
            p = mid + Y * s * 2.3 - out * 0.1
            roll = math.degrees(math.atan2(-along.z, along.x))
            if rich or s < 0:
                parts += mat(METAL, put(q.box((0, 0, 0), (11.6, 0.9 if rich else 5.5, 2.0), DARK), p if rich else mid - out * 0.1, roll=roll))
            parts += mat(GLOW, quads([([p + along * u * 5.2 + out * v * 0.6 + Y * s * 0.62 for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], Y * s, WARM, 0, 0)], "Lampbar"))
        if (i != 1) if rich else i in (5, 6):  # outer chord: stiffens the side
            f0, f1 = circle_at(r + 4.2, a0 + 5), circle_at(r + 4.2, a1 - 5)
            parts += mat(METAL, [bar(f0, f1, 0.34, steel, 4), bar(f0, circle_at(r, a0), 0.3, steel, 3), bar(f1, circle_at(r, a1), 0.3, steel, 3)] + [bar(f0.lerp(f1, u), circle_at(r, a0, y).lerp(circle_at(r, a1, y), w), 0.16, DARK, 3) for u, w in ((0.0, 0.3), (0.5, 0.3), (0.5, 0.7), (1.0, 0.7)) for y in (-1.5, 1.5)])
        # corner
        c = circle_at(r + 0.6, a0)
        d = c.normalized()
        parts += mat(METAL, put(q.box((0, 0, 0), (4.4, 5.0, 3.6), DARK if i % 2 else HULL, taper=0.8), c, roll=90 - a0))
        if i % 2 == 0:
            parts += nozzle(c + d * 1.6, d, 1.1)
        else:
            parts += put(mat(METAL, lathe([(0, -1.9), (1.2, -1.2), (1.2, 1.2), (0, 1.9)], mix(OCHRE, GREY, 0.4), 7)), c + d * 2.4, pitch=90)
    return parts


def space_ring():
    rng = random.Random(8)
    parts = race_frame(rng)
    c = circle_at(36.5, 67.5)
    parts += solar(c + V((3.6, 0, 3.4)), 8, 5, 3, 1, rng, pitch=-25) + mat(METAL, [bar(c, c + V((3.6, 0, 3.4)), 0.25, GREY, 3), bar(circle_at(35, 112.5), circle_at(44, 109), 0.12, GREY, 3)])
    return sheet(parts, 2.5, 0.45)


def space_ring_start():
    """The same frame under a beam with the three start lamps (pieces glow_3, glow_2, glow_1), cloth banners at the sides."""
    rng = random.Random(9)
    parts = race_frame(rng, rich=False)
    parts += mat(METAL, truss((-27, 0, 39.5), (27, 0, 39.5), 3.2, 3.6, 7, mix(ORANGE, DARK, 0.15), 0.34, 0.18, sides=3))
    parts += mat(METAL, [bar((s * x, 0, 38), circle_at(33.5, 90 - s * a), 0.36, GREY, 4) for s in (-1, 1) for x, a in ((25, 22.5), (12, 22.5))])
    for i, x in enumerate((-9, 0, 9)):
        parts += mat(METAL, [q.box((x, 0, 40.5), (6.6, 5.0, 6.6), SOOT)])
        for s in (-1, 1):
            if s < 0:
                parts += mat(METAL, put(lathe([(2.4, 0), (2.9, 1.2), (2.6, 1.2), (2.3, 0.3)], DARK, 6), (x, s * 2.5, 40.5), pitch=90))
            parts += mat(f"glow_{3 - i}", put(lathe([(2.3, 0.1), (1.4, 0.7), (0, 0.85)], WARM, 6), (x, s * 2.5, 40.5), pitch=90 if s < 0 else -90))
    for s in (-1, 1):
        x = s * 41
        parts += mat(METAL, [bar((s * 33, 0, 15), (s * 46, 0, 17), 0.3, GREY, 4), bar((s * 33, 0, -13), (s * 46, 0, -15), 0.3, GREY, 4)])
        rows = [[V((s * 37.5 + s * 7 * u + 0.0, 0.9 * math.sin(v * 5 + u * 2), 15.2 - 28.6 * v + 0.6 * u * (1 - v))) for u in (0, 0.5, 1)] for v in np.linspace(0, 1, 6)]
        cloth = [([rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]], -Y, mix(ORANGE, DARK, 0.25) if j == 1 else tint(SAND, rng, 0.08), 0, 0) for j in range(5) for i in range(2)]
        parts += mat(FABRIC, quads(cloth, "Banner"))
    out = sheet(parts, 2.5, 0.45)
    for i in (1, 2, 3):  # all three the same to the last corner: one upload
        k._paint(out[f"glow_{i}"], [WARM] * len(out[f"glow_{i}"].data.vertices))
    return out


def space_buoy():
    """Sales buoy, 20 high: mast with its lamp, a stand with the machine, a tank and thrusters below. Customers come from -Y."""
    rng, parts = random.Random(12), []
    n = 8
    ring = lambda r, z: [V((math.cos((i + 0.5) / n * TAU) * r, math.sin((i + 0.5) / n * TAU) * r, z)) for i in range(n)]
    parts += mat(METAL, [loft([ring(3.6, -3.9), ring(4.6, -3.2), ring(4.7, -2.4), ring(4.4, -2.1)], lambda i, j: (mix(ORANGE, DARK, 0.15) if i == 1 and j % 2 else DARK, False), 0), cap(ring(4.4, -2.1), UP, mix(DARK, GREY, 0.5), 0.12), cap(ring(3.6, -3.9), -UP, SOOT)])
    parts += put(tank(2.5, 6.4, mix(HULL, OCHRE, 0.2), rng, 9, 1), (0, 0, -10))
    for i in range(4):
        d = V((math.cos(i * TAU / 4 + 0.78), math.sin(i * TAU / 4 + 0.78), 0))
        parts += mat(METAL, [bar(d * 3.9 - UP * 3.6, d * 2.3 - UP * 8.6, 0.16, GREY, 3)]) + nozzle(d * 3.6 - UP * 3.6, d - UP * 0.7, 0.75)
    # machine: screen, hatch where the finds go in, price lamps, little roof
    parts += mat(METAL, [q.box((0, 0.5, 0.9), (4.2, 2.9, 6.0), PETROL), q.box((0, -1.1, 3.3), (4.6, 1.2, 0.35), ORANGE), q.box((0, -1.15, -0.7), (2.7, 0.7, 1.5), DARK), q.box((0, -1.05, 1.75), (3.3, 0.3, 2.3), SOOT), q.box((1.5, -1.5, 0.1), (0.8, 0.9, 0.5), GREY)])
    parts += mat(GLOW, quads([([(-1.35, -1.3, 0.85), (1.35, -1.3, 0.85), (1.35, -1.3, 2.65), (-1.35, -1.3, 2.65)], -Y, mix(WARM, PETROL, 0.25), 0, 0), ([(-0.95, -1.56, -0.2), (0.95, -1.56, -0.2), (0.95, -1.56, -0.02), (-0.95, -1.56, -0.02)], -Y, WARM, 0, 0)], "Screen"))
    parts += mat(METAL, [q.box((-3.1, 0.6, -1.3), (1.7, 1.6, 1.5), OCHRE, (0, 0, 12)), q.box((3.0, 1.2, -1.2), (1.5, 1.5, 1.7), RUST, (0, 0, -20))])
    # mast behind the machine, lamp, wing of cells, dish
    parts += mat(METAL, truss((0, 2.4, -2.2), (0, 2.4, 7.4), 1.5, 1.5, 6, GREY, 0.15, 0.08, up=Y, sides=3, end=0.7))
    parts += lantern((0, 2.4, 10.0), 1.1) + mat(METAL, [bar((0, 2.4, 7.2), (0, 2.4, 7.9), 0.5, DARK, 6, None, True), bar((0, 2.4, 10.2), (0, 2.4, 12.0), 0.06, GREY, 3)])
    parts += solar((-4.6, 2.5, 5.6), 5.2, 3.2, 3, 2, rng, yaw=0, pitch=-18) + mat(METAL, bar((0, 2.4, 5.6), (-2.2, 2.5, 5.6), 0.14, GREY, 3))
    parts += dish((1.9, 2.0, 5.2), (0.7, -0.5, 0.4), 1.5, HULL, 9) + mat(METAL, bar((0, 2.4, 4.6), (1.8, 2.1, 5.1), 0.14, GREY, 3))
    parts += mat(METAL, [bar(ring(4.3, -2.1)[i], ring(4.3, 0.4)[i], 0.1, GREY, 3) for i in range(n) if i not in (5, 6)] + [bar(ring(4.3, 0.4)[i], ring(4.3, 0.4)[(i + 1) % n], 0.13, mix(ORANGE, GREY, 0.4), 3) for i in range(n) if i not in (5, 6, 4)])
    return sheet(parts, 1.6, 0.5)


def space_photo():
    """Frame for a picture, opening 56 x 40: plain bars in corner blocks, one arm with the viewfinder."""
    rng, parts = random.Random(13), []
    w, h = 29.4, 21.4
    corner = [V((-w, 0, -h)), V((w, 0, -h)), V((w, 0, h)), V((-w, 0, h))]
    for i in range(4):
        a, b = corner[i], corner[(i + 1) % 4]
        parts += mat(METAL, [bar(a + Y * y, b + Y * y, 0.45, mix(HULL, GREY, 0.3), 4) for y in (-1.1, 1.1)])
        parts += mat(METAL, [bar(a.lerp(b, u) - Y * 1.1, a.lerp(b, u) + Y * 1.1, 0.3, DARK, 3) for u in (0.2, 0.4, 0.6, 0.8)])
        parts += mat(METAL, q.box(a, (4.2, 4.6, 4.2), ORANGE if i == 2 else DARK, (0, 45, 0)))
        inner = V((-math.copysign(5.5, a.x), 0, 0)), V((0, 0, -math.copysign(5.5, a.z)))
        parts += mat(METAL, bar(a + inner[0], a + inner[1], 0.3, GREY, 3))
        parts += nozzle(a + a.normalized() * 1.5, a, 0.9)
    parts += mat(METAL, [bar((17, 0, h), (17, 0, h + 5), 0.4, GREY, 4), q.box((17, 0, h + 7), (6.6, 4.6, 4.4), HULL), q.box((17, 0, h + 9.5), (3.0, 3.0, 0.8), DARK), put(lathe([(1.5, 0), (1.7, 2.2), (1.35, 2.2), (1.1, 1.0), (0, 1.0)], DARK, 9, [DARK, GREY, SOOT, PETROL, PETROL]), (17, 2.2, h + 7), pitch=-90)])
    parts += mat(GLOW, [put(lathe([(0.55, 0), (0.4, 0.5), (0, 0.55)], WARM, 6), (-w + 7 * i, 0, h + 0.3)) for i in (1, 2, 3)] + [put(lathe([(0.5, 0), (0.35, 0.4), (0, 0.45)], ORANGE, 6), (19.2, 0, h + 9.2))])
    return sheet(parts, 2.0, 0.45)


# ---------------------------------------------------------------- wormhole

def shard(size, seed, tone):
    """Broken stone with flat faces: hull of a few points."""
    import bmesh
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(11):
        d = V((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * rng.uniform(0.75, 1.1)
        bm.verts.new((d.x * size[0], d.y * size[1], d.z * size[2]))
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tris = [[v.co.copy() for v in f.verts] for f in bm.faces]
    bm.free()
    verts, paints, faces = [], [], []
    for tri in tris:  # every face its own tone: fresh breaks are pale
        c = tint(tone, rng, 0.16)
        if rng.random() < 0.2:
            c = mix(c, rgb(150, 134, 116), 0.5)
        faces.append(tuple(range(len(verts), len(verts) + 3)))
        verts += tri
        paints += [c] * 3
    return raw(verts, faces, paints, "Shard")


def space_hole():
    """Wormhole, 45: black eye, torn wreath of boulders and dust that winds into it, thick on one side. Faces -Y."""
    rng, out = random.Random(21), {}
    # the eye: a funnel from both sides, colour only as a faint drag towards the edge
    n, rows = 26, [(0.02, -0.4), (9, 2.0), (18, 1.6), (26, 0.9), (33, 0.2)]
    verts, paints, faces = [], [], []
    for side in (-1, 1):
        s0 = len(verts)
        for j, (r, d) in enumerate(rows):
            for i in range(n):
                a = i / n * TAU + j * 0.33
                edge = (1 + 0.2 * noise.noise(V((math.cos(i / n * TAU) * 2.2, math.sin(i / n * TAU) * 2.2, 4.0))) + 0.05 * noise.noise(V((i * 1.7, 0.5, 4.0)))) if j == len(rows) - 1 else 1
                verts.append(V((math.cos(a) * r * edge, side * (1.2 - 0.25 * d), math.sin(a) * r * edge)))
                streak = max(noise.noise(V((math.cos(i / n * TAU) * 2.4, math.sin(i / n * TAU) * 2.4, j * 0.35))), 0)
                paints.append(mix(rgb(3, 4, 8), rgb(52, 50, 74), streak * (0, 0.0, 0.25, 0.7, 0.4)[j]))
        for j in range(len(rows) - 1):
            for i in range(n):
                f = (s0 + j * n + i, s0 + j * n + (i + 1) % n, s0 + (j + 1) * n + (i + 1) % n, s0 + (j + 1) * n + i)
                faces.append(f if side < 0 else f[::-1])
    eye = raw(verts, faces, paints, "Eye")
    eye.data.update()
    if sum(p.normal.y * p.area for p in eye.data.polygons if p.center.y < 0) > 0:
        eye.data.flip_normals()
    out["dark"] = eye
    # dust: long torn slivers on a spiral
    dust = []
    for i in range(52):
        a0 = rng.gauss(215, 95)
        r0, long, deep = rng.uniform(31, 47), rng.uniform(22, 62), 13
        if i % 4 == 0:  # some are already falling in
            r0, long, deep = rng.uniform(28, 34), rng.uniform(60, 110), rng.uniform(14, 20)
        wide = rng.uniform(0.7, 2.6) * (1.3 if 120 < a0 % 360 < 300 else 0.7)
        y0, steps = rng.gauss(0, 2.6), 5
        c = mix(rgb(120, 96, 80), rgb(74, 78, 104), rng.random())
        v, p = [], []
        for j in range(steps + 1):
            u = j / steps
            a, r = a0 + long * u, r0 - deep * u ** 1.4
            w = wide * math.sin(math.pi * (0.06 + 0.9 * u) ** 0.8)
            tilt = 0.5 * math.sin(i + u * 3)
            v += [circle_at(r - w, a, y0 * (1 - u) - w * tilt), circle_at(r + w, a, y0 * (1 - u) + w * tilt)]
            tone = mix(c, rgb(8, 9, 16), min(u * 1.1, 1) * 0.85)
            p += [tone, mix(tone, SOOT, 0.4)]
        f = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(steps)]
        m, front = len(v), []
        for g in [t_ for a_, b_, c_, d_ in f for t_ in ((a_, b_, c_), (a_, c_, d_))]:  # two skins a hand apart, each looking away from the other
            facing = (v[g[1]] - v[g[0]]).cross(v[g[2]] - v[g[0]])
            front.append(g if facing.y < 0 else g[::-1])
        thick = [0.35 * math.sin(math.pi * (x // 2) / steps) + 0.05 for x in range(m)]
        dust.append(raw([x - Y * h for x, h in zip(v, thick)] + [x + Y * h for x, h in zip(v, thick)], front + [tuple(x + m for x in g[::-1]) for g in front], p + p, "Dust"))
    # boulders, two rings that can turn at different speed
    for piece, count, r_mid, spread in (("rock", 24, 38, 3.0), ("rock_outer", 24, 44.5, 3.6)):
        stones = []
        for i in range(count):
            thick = rng.random() < 0.72
            a = rng.gauss(215, 52) if thick else rng.uniform(0, 360)
            size = (rng.uniform(1.6, 3.4) if rng.random() < 0.6 else rng.uniform(4.0, 6.8)) * (1.0 if thick else 0.6) * (0.8 if piece == "rock" else 1.0)
            ob = shard((size * rng.uniform(1.0, 1.6), size * rng.uniform(0.6, 0.9), size * rng.uniform(0.6, 1.0)), 100 + i + len(piece) * 50, mix(rgb(96, 84, 74), rgb(60, 58, 64), rng.random()))
            at = circle_at(r_mid + rng.gauss(0, spread), a, rng.gauss(0, 3.4))
            ob.data.transform(Matrix.Translation(at) @ Matrix.Rotation(-math.radians(a + 90 + rng.uniform(-25, 25)), 4, "Y") @ Matrix.Rotation(rng.uniform(-0.6, 0.6), 4, "X"))
            stones.append(ob)
        ob = k.keep(stones + (dust if piece == "rock" else []), "Rock")  # the dust turns with the inner ring
        recolor(ob, lambda p, c: mix(c, rgb(16, 16, 24), 0.75 * min(max((39 - math.hypot(p.x, p.z)) / 9, 0), 1)))  # the side to the eye gets no light
        out[piece] = ob
    # a few splinters still glow where they scrape along the edge
    chips = []
    for i in range(22):
        a = rng.gauss(235, 60)
        p, d = circle_at(rng.uniform(30, 35), a, rng.gauss(0, 1.2)), circle_at(1, a + 78)
        side = circle_at(1, a)
        long = rng.uniform(0.9, 3.0)
        v = [p - d * long, p + side * 0.22, p + d * long * 0.5, p - side * 0.22]
        chips.append(quads([(v, Y * s, mix(WARM, rgb(150, 190, 220), 0.0 if i % 3 else 0.9), 0, 0) for s in (-1, 1)], "Chip"))
    out[GLOW] = k.keep(chips, "Chips")
    for ob in out.values():
        ob.data.materials.clear()
    return out


# ---------------------------------------------------------------- wrecks

def cargo_spine(length, bays, rng, load, torn):
    """Long girder with portal frames; containers sit between them. Runs along +X from 0. torn: the far end is broken off."""
    parts = truss((0, 0, 0), (length, 0, 0), 9, 9, bays * 2, GREY, 0.7, 0.36, material=METAL, skip=(bays * 2 - 1,) if torn else ())
    step = length / bays
    for i in range(bays + 1):
        x = i * step
        shape = section(33, 27, 6)
        c = mix(RUST, GREY, 0.35) if i % 3 else mix(ORANGE, DARK, 0.3)
        bend = V((rng.uniform(1, 3), rng.uniform(-1, 1), rng.uniform(-1.5, 1.5))) if torn and i == bays else V((0, 0, 0))
        pts = [V((x, a, b)) + bend * abs(b / 13) for a, b in shape]
        for j, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
            if torn and i == bays and j in (1, 2, 3, 4):
                continue
            parts += mat(METAL, o.along(q.box((0, 0, 0), (1.5, 1.1, (b - a).length + 0.6), c), a, b))
        parts += mat(METAL, [bar((x, s * 4.5, u * 4.5), (x, s * 14, u * 11), 0.4, DARK, 4) for s in (-1, 1) for u in (-1, 1)])
    for i, rows in enumerate(load):
        for side, high in rows:
            at = {"l": (0, -10.4), "r": (0, 10.4)}[side]
            for h in range(high):
                box_ = container(rng, (step - 2.6, 7.4, 7.0))
                parts += put(box_, ((i + 0.5) * step, at[1], -11.6 + h * 7.3), roll=rng.uniform(-2, 2))
    return parts


def torn_end(at, way, radius, rng, count=12, long=9.0):
    """Ripped plates, bent beams and cables around a break."""
    at, way = V(at), V(way).normalized()
    u = way.orthogonal().normalized()
    w = way.cross(u)
    parts = []
    for i in range(count):
        a = i / count * TAU + rng.uniform(-0.2, 0.2)
        d = u * math.cos(a) + w * math.sin(a)
        p = at + d * radius * rng.uniform(0.75, 1.0)
        l = long * rng.uniform(0.4, 1.0)
        tip = p + way * l + d * rng.uniform(-3, 2.5)
        if i % 3 == 0:
            e = way.cross(d) * rng.uniform(1.6, 3.4)
            parts.append(quads([([p - e, p + e, tip + e * 0.35, tip - e * 0.5], d * s, mix(HULL if s > 0 else SOOT, RUST, 0.45), 0, 0) for s in (-1, 1)], "Rip"))
        elif i % 3 == 1:
            parts.append(bar(p, p.lerp(tip, 0.6), 0.5, GREY, 4))
            parts.append(bar(p.lerp(tip, 0.6), tip + d * 2, 0.45, mix(RUST, GREY, 0.5), 4, 0.25))
        else:
            parts.append(k.tube([(*p, 0.2), (*(p + way * l * 0.6 + w * 2), 0.18), (*(p + way * l * 1.2 - w * 1), 0.16), (*(p + way * l * 1.7 + w * 1.5), 0.1)], SOOT, sides=3, steps=2))
    return mat(METAL, parts)


def hull_along_x(stations, shape, rng, color, gone=(), rim=0.3, lift=0.18):
    """stations: (x, width, height, z middle)."""
    rows = [[V((x, a * w, z + b * h)) for a, b in shape] for x, w, h, z in stations]

    def tone(i, j):
        if (i, j) in gone:
            return None
        c = tint(color, rng, 0.13)
        r = rng.random()
        return mix(c, DARK, 0.5) if r < 0.14 else mix(c, RUST, 0.55) if r < 0.3 else c
    inner = [[p + (V((p.x, 0, rows[i][0].z * 0)) - p) * 0.08 for p in row] for i, row in enumerate(rows)]
    return mat(METAL, [loft(rows, tone, rim, lift), cap(rows[0], rows[0][0] - rows[1][0], DARK, 0.12), cap(rows[-1], rows[-1][0] - rows[-2][0], DARK, 0.12), loft(inner, lambda i, j: (SOOT, False), 0)]), rows


def wreck_bow(rng):
    """Front half: hammer head with the bridge, then the spine with what is left of the freight, broken at x = 0."""
    parts = put(cargo_spine(52, 4, rng, [[("l", 2), ("r", 3)], [("r", 2)], [("l", 1)], []], True), (-52, 0, 0))
    shape = [(a / 2, b / 2) for a, b in section(2, 2, 0.45, 0.62)]
    head, rows = hull_along_x([(-112, 20, 13, -3), (-107, 33, 20, -2), (-94, 38, 25, 0), (-78, 38, 27, 1), (-63, 34, 27, 0), (-54, 24, 22, 0)], shape, rng, mix(HULL, GREY, 0.35), {(2, 3), (2, 4), (3, 4), (1, 9), (3, 11)})
    parts += head
    parts += block((-82, 2, 13.5), (19, 21, 7.5), 3, rng, mix(HULL, RUST, 0.2), 5, rim=0.25)
    parts += block((-85, 2, 21), (11, 24, 5.5), 2, rng, GREY, 5, rim=0.25)
    dark = [([(-90.8, y, 22.6), (-90.8, y + 3, 22.6), (-90.8, y + 3, 24.9), (-90.8, y, 24.9)], -X, SOOT, 0, 0) for y in np.linspace(-8.4, 9.4, 6)]
    parts += mat(METAL, quads(dark, "Blind"))
    parts += mat(METAL, [bar((-82, 9, 26), (-79, 12, 41), 0.35, GREY, 4, 0.15), bar((-80.5, 10.5, 34), (-88, 6, 36), 0.2, GREY, 3)])
    parts += mat(METAL, [loft([[p - X * 0.8 for p in rows[3]], [V((p.x, p.y * 1.05, p.z * 1.05)) for p in rows[3]], [V((p.x + 1.6, p.y * 1.05, p.z * 1.05)) for p in rows[3]], [p + V((2.4, 0, 0)) for p in rows[3]]], lambda i, j: (mix(ORANGE, DARK, 0.3) if i == 1 and j % 2 else GREY, False), 0)])
    parts += mat(METAL, [q.box((-98, s * 19.5, -6), (14, 2.4, 5), DARK, edge=True) for s in (-1, 1)])
    parts += torn_end((0, 0, 0), (1, 0.1, 0), 7, rng, 15, 11)
    parts += mat(GLOW, put(lathe([(0.9, 0), (0.7, 0.7), (0, 0.85)], ORANGE, 7), (-79, 12, 41))) + mat(GLOW, quads([([(-90.95, 6.3, 22.9), (-90.95, 8.3, 22.9), (-90.95, 8.3, 24.6), (-90.95, 6.3, 24.6)], -X, mix(WARM, RUST, 0.3), 0, 0)], "Last"))
    return parts


def wreck_stern(rng):
    """Rear half: a short piece of spine, engine block with four bells, one radiator left."""
    parts = put(cargo_spine(39, 3, rng, [[], [("r", 1)], [("l", 3), ("r", 2)]], False), (4, 0, 0))
    shape = [(a / 2, b / 2) for a, b in section(2, 2, 0.5, 0.62)]
    body, rows = hull_along_x([(42, 24, 20, 0), (50, 40, 32, 0), (64, 46, 36, 0), (80, 46, 36, 0), (90, 38, 30, 0)], shape, rng, mix(GREY, HULL, 0.3), {(1, 2), (1, 3), (2, 3), (2, 8)})
    parts += body
    for y in (-10.5, 10.5):
        for z in (-8, 8):
            r = 7.4
            bell = lathe([(r * 0.42, 0), (r * 0.5, 2.4), (r * 0.82, 8), (r, 15.5), (r * 0.94, 15.5), (r * 0.7, 7), (0, 2.5)], DARK, 12, [DARK, GREY, mix(RUST, GREY, 0.3), RUST, SOOT, SOOT, SOOT])
            bell.data.transform(Matrix.Translation((89, y, z)) @ (Matrix.Rotation(math.radians(90 if (y, z) != (10.5, 8) else 72), 4, "Y")))
            parts += mat(METAL, bell)
    parts += put(tank(6.2, 30, OCHRE, rng, 12, 3), (48, -4, 21), pitch=0, roll=90) + put(tank(5.0, 24, HULL, rng, 12, 2), (52, 9, 20), roll=90)
    for s, n in ((-1, 5), (1, 2)):  # radiator: the other one has been torn off
        items = []
        for i in range(n):
            for j in range(4):
                if (i, j) in ((4, 0), (4, 3), (3, 0), (1, 3)) and (s < 0 or i == 1):
                    continue
                x0, y0 = 52 + j * 8.6, s * (23 + i * 8.2)
                zz = [(-i * 0.9), (-(i + 1) * 0.9)]
                items += [([(x0, y0, zz[0]), (x0 + 8, y0, zz[0]), (x0 + 8, y0 + s * 7.7, zz[1]), (x0, y0 + s * 7.7, zz[1])], UP * u, mix(tint(HULL, rng, 0.1), DARK, 0.2 if u > 0 else 0.5), 0.35 if u > 0 else 0, 0.06) for u in (1, -1)]
        parts += mat(METAL, [quads(items, "Radiator"), bar((60.5, s * 22, 0), (60.5, s * (23 + n * 8.2), -n * 0.9), 0.5, GREY, 4), bar((77, s * 22, 0), (77, s * (23 + n * 8.2), -n * 0.9), 0.5, GREY, 4)])
    parts += torn_end((4, 0, 0), (-1, 0, 0.15), 7, rng, 15, 12)
    return parts


def space_wreck_a():
    """Freighter, 260 long, broken in two; between the halves drifts what fell out."""
    rng = random.Random(31)
    parts = put(wreck_bow(rng), (-20, 3, 6), yaw=7, roll=9)
    parts += put(wreck_stern(rng), (22, -4, -7), yaw=-9, roll=13, pitch=16)
    for i, (x, y, z) in enumerate(((-4, -16, 13), (9, 15, -4), (3, 4, 24), (13, -22, -18), (-12, 20, -14))):
        parts += put(container(rng, (11, 6.4, 6.2)), (x, y, z), yaw=rng.uniform(0, 360), pitch=rng.uniform(-60, 60), roll=rng.uniform(-60, 60))
    for i in range(16):
        p = V((rng.gauss(1, 12), rng.gauss(0, 17), rng.gauss(0, 15)))
        e, f = V((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * rng.uniform(1, 2.8), V((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * rng.uniform(1, 2.2)
        parts += mat(METAL, quads([([p - e, p + f * 0.9, p + e, p - f], e.cross(f) * s, mix(HULL, RUST, rng.random() * 0.7) if s > 0 else DARK, 0, 0) for s in (-1, 1)], "Scrap"))
    return sheet(parts, 8.0, 0.5)


BOOMS = (47, 139, 226, 318)  # degrees; the last one has snapped at 38
HUB = -8.0  # where the booms sit along the hull
# long rips from the free edge towards the hull: sail -> (across 0..1, where it ends 0..1, width at the edge, curl)
RIPS = {0: ((0.40, 0.16, 10.0, 2.6),), 1: ((0.62, 0.30, 7.5, -2.2),), 2: ((0.28, 0.34, 7.0, 2.4), (0.70, 0.12, 11.0, -3.0)), 3: ((0.34, 0.22, 9.0, 2.6),)}
CREASE = 0.66  # of sail 3: from here to the boom the corner has fallen over
SPLIT = {1: (0.36, 0.55, 6.0)}  # one rip that starts at the boom: (how far across, at which height, width)
SNAP = V((15.0, -23.0, 7.5))  # how far the end of the snapped boom has drifted


def sail_point(s, u, v, side=0, low=0, fine=True):
    """The cloth between boom s and the next. u across, v from the hull to the free edge. side/low: which lip of a rip."""
    d0, d1 = circle_at(1, BOOMS[s]), circle_at(1, BOOMS[(s + 1) % 4])
    across, mid = (d1 - d0).normalized(), (d0 + d1).normalized()
    w = u + (0.10, -0.12, 0.09, -0.10)[s] * math.sin(math.pi * v * 0.95) * math.sin(math.pi * u)  # threads run in an arc, so do the rips
    belly = math.sin(math.pi * w)
    r = 10 + (69 * (1 - 0.17 * belly) - 10) * v
    p = (d0 * (1 - w) + d1 * w) * r
    # laced to the boom at three points, hollow between them
    slack = 0.9 + (4.2 * math.sin(math.pi * (v - 0.2) / 0.4) ** 2 * (0.4 + 0.6 * v) if fine else 2.0)
    p += across * slack * (max(1 - u / 0.16, 0) - max((u - 0.84) / 0.16, 0))
    deep = 12.5 * belly * v ** 0.75 * (1.2 - 0.4 * v)
    if fine:  # folds fan out from the corners under load
        deep += belly * (2.1 * math.sin(w * 16 + v * 2.4 + s * 1.7) * (0.35 + 0.65 * v) + 0.9 * math.sin(v * 9 - w * 5 + s) * (1 - v * 0.5))
    y = HUB + 3.0 * r / 74 + deep
    for c, end, wide, curl in RIPS.get(s, ()):
        if v > end:
            t = (v - end) / (1 - end)
            near = max(1 - abs(u - c) / 0.24, 0)
            way = side if abs(u - c) < 1e-6 else (1 if u > c else -1)
            p += across * way * near * wide / 2 * t ** 0.85
            y += way * curl * near ** 2 * t + 0.9 * near ** 3 * math.sin(v * 17 + way) * (1 if fine else 0)
    if s in SPLIT:
        reach, at, wide = SPLIT[s]
        if u < reach:
            t = 1 - u / reach
            near = max(1 - abs(v - at) / 0.3, 0)
            way = low if abs(v - at) < 1e-6 else (1 if v > at else -1)
            p += mid * way * near * wide / 2 * t
            y += way * near ** 2 * 1.8 * t
    flap = 0.0
    if s == 2:  # corner still tied to the piece that broke off: dragged along
        t = min(max((u - 0.45) / 0.55, 0), 1) ** 1.3 * min(max((v - 0.42) / 0.58, 0), 1)
        p += V((SNAP.x, 0, SNAP.z)) * t
        y += SNAP.y * t
    if s == 3:  # one corner flutters loose where the boom is gone, the other has come off and fallen over to the front
        t = min(max((0.5 - u) / 0.5, 0), 1) ** 1.3 * min(max((v - 0.45) / 0.55, 0), 1)
        p += V((-8, 0, 7)) * t
        y += 13 * t
        at = lambda u, v: (d0 * (1 - u) + d1 * u) * (10 + (69 * (1 - 0.17 * math.sin(math.pi * u)) - 10) * v)
        first, second, corner = at(1, 0.4), at(CREASE, 1), at(1, 1)  # the crease runs over the corners of the cells
        n = Y.cross(second - first).normalized()
        n = n if (corner - first).dot(n) > 0 else -n
        past = (p - first).dot(n)
        roll = (corner - first).dot(n) / 6 * 2 / math.pi
        if past > 0:
            a = min(past / roll, math.pi)
            over = max(past - math.pi * roll, 0)
            p += n * (-past + roll * math.sin(a) - over)
            y -= roll * (1 - math.cos(a)) + over * 0.05 - 0.8 * math.sin(over * 0.25)
            flap = a / math.pi
    return V((p.x, y, p.z)), flap


def sail(s, us, vs, tone, fine=True, stop=1.0):
    """Mesh of one sail on a grid. tone(i, j) -> colour of a cell. Cells of one colour share their points."""
    cuts = [next(i for i, u in enumerate(us) if abs(u - c[0]) < 1e-6) for c in RIPS.get(s, ())]
    ends = [c[1] for c in RIPS.get(s, ())]
    row = next((j for j, v in enumerate(vs) if s in SPLIT and abs(v - SPLIT[s][1]) < 1e-6), None)
    verts, paints, faces, known = [], [], [], {}

    def point(i, j, ci, cj, c):
        side = 0
        for cut, end in zip(cuts, ends):
            if i == cut and vs[j] > end + 1e-6:
                side = 1 if ci >= cut else -1
        low = (1 if cj >= row else -1) if row is not None and j == row and us[i] < SPLIT[s][0] - 1e-6 else 0
        key = (i, j, side, low, c)
        if key not in known:
            p, flap = sail_point(s, us[i], vs[j], side, low, fine)
            known[key] = len(verts)
            verts.append(p)
            paints.append(mix(c, rgb(104, 92, 78), 0.8 * (flap > 0.5)))  # the back of the foil is bare
        return known[key]
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            c = tone(i, j)
            a, b, d, e = (point(x, y, i, j, c) for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)))
            for f in [(a, d, b), (a, e, d)] if (i + j) % 2 and not (s == 3 and us[i] > CREASE - 0.01) else [(a, e, b), (b, e, d)]:
                out = (verts[f[1]] - verts[f[0]]).cross(verts[f[2]] - verts[f[0]])
                faces.append(f if out.y < 0 else f[::-1])  # every cell looks to the front, the fallen corner too
    return raw(verts, faces, paints, "Foil")


FOIL, FOIL_OLD, FOIL_SEAM = rgb(190, 181, 160), rgb(146, 136, 120), rgb(112, 102, 90)
PATCHES = {0: ((2, 5), (8, 3)), 1: ((3, 7), (9, 2)), 2: ((6, 3),), 3: ((1, 5), (7, 3))}


def sail_grid(s):
    """Lines across: even steps, the rips, and two narrow strips where the lengths of cloth are sewn together."""
    us = [i / 11 for i in range(12)]
    for c, *_ in RIPS[s]:
        us[min(range(1, 11), key=lambda i: abs(us[i] - c))] = c
    if s in SPLIT:
        us[min(range(1, 11), key=lambda i: abs(us[i] - SPLIT[s][0]))] = SPLIT[s][0]
    vs = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    if s in SPLIT:
        vs[vs.index(0.5)] = SPLIT[s][1]
    taken = [c[0] for c in RIPS[s]]
    seams = [next(u for u in us if u > goal and all(abs(u - c) > 1e-6 for c in taken)) for goal in ((0.15, 0.46, 0.76) if s != 3 else (0.15, 0.46))]
    if s == 3:  # as many columns as rows where the corner folds, so that the crease runs along the cells
        us = [u for u in us if u < CREASE - 0.05] + [CREASE + (1 - CREASE) * i / 6 for i in range(7)]
    return sorted(us + [u + 0.014 for u in seams]), vs, seams


def smooth_cloth(ob):
    """One normal per place, whatever the colours do: cloth has no edges."""
    mesh, sums = ob.data, {}
    key = lambda p: (round(p.x, 2), round(p.y, 2), round(p.z, 2))
    for f in mesh.polygons:
        for x in f.vertices:
            at = key(mesh.vertices[x].co)
            sums[at] = sums.get(at, V((0, 0, 0))) + f.normal * f.area
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.normals_split_custom_set_from_vertices([sums[key(v.co)].normalized() if sums.get(key(v.co)) else (0, -1, 0) for v in mesh.vertices])


def space_wreck_b():
    """Solar sailer, 140 across: four booms, one snapped; four great sails with long rips, one corner fallen over."""
    rng, parts = random.Random(47), []
    shape = [(a / 2, b / 2) for a, b in section(2, 2, 0.6, 0.9)]
    body, _ = hull_along_x([(-17, 4, 4, 0), (-13, 8, 8, 0), (-3, 10, 9.4, 0), (8, 10, 9.4, 0), (14, 7.6, 7, 0)], shape, rng, mix(HULL, PETROL, 0.25), {(2, 2), (1, 5)}, 0.2, 0.1)
    parts += put(body, yaw=90)
    parts += mat(METAL, put(lathe([(1.6, 0), (2.0, 1.2), (3.2, 5.4), (2.9, 5.4), (1.4, 1.2), (0, 1.0)], DARK, 9, [DARK, GREY, RUST, SOOT, SOOT, SOOT]), (0, 13.6, 0), pitch=-90))
    parts += put(tank(2.6, 11, OCHRE, rng, 9, 1), (5.6, 7, 0), pitch=90)
    tips = []
    for i, a in enumerate(BOOMS):
        d = circle_at(1, a)
        long = 74 if i != 3 else 38
        root, tip = d * 5 + Y * HUB, d * long + Y * (HUB + (3 if i != 3 else -1))
        parts += mat(METAL, truss(root, tip, 2.6, 2.6, 8 if i != 3 else 4, mix(GREY, HULL, 0.4), 0.28, 0.14, up=Y, sides=3, end=0.5))
        tips.append((root, tip, d))
    last = tips[3][2]  # the piece that snapped off: one sail still holds it
    parts += mat(METAL, truss(last * 43 + V((4, -9, 0)), last * 73 + V((16, -25, 8)), 2.0, 2.0, 4, GREY, 0.24, 0.12, up=Y, sides=3, end=0.6))
    parts += mat(METAL, k.tube([(*tips[3][1], 0.14), (*(last * 40 + V((6, -6, -7))), 0.14), (*(last * 43 + V((4, -9, 0))), 0.14)], SOOT, sides=3, steps=3))
    parts += torn_end(tips[3][1], last, 1.0, rng, 5, 4.0)
    for s in range(4):
        us, vs, seams = sail_grid(s)
        lengths = [tint(FOIL, rng, 0.05) for _ in range(4)]  # of cloth

        def tone(i, j):
            if us[i] in seams:
                return FOIL_SEAM
            for x, y in PATCHES[s]:
                if x <= i < x + 2 and y <= j < y + 2:
                    return FOIL_OLD
            return mix(lengths[sum(us[i] > u for u in seams)], FOIL_OLD, 0.45 if j == len(vs) - 2 else 0.0)  # hem
        parts += mat(FABRIC, sail(s, us, vs, tone))
        for u, boom in ((0.0, s), (1.0, (s + 1) % 4)):  # lacing
            root, tip, d = tips[boom]
            for v in (0.2, 0.6, 1.0):
                p = sail_point(s, u, v)[0]
                reach = p.dot(d)
                if boom == 3 and reach > 37 or s == 3 and u == 1.0 and v > 0.5:
                    continue
                parts += mat(METAL, bar(p, root.lerp(tip, min(max((reach - 5) / ((tip - root).dot(d)), 0), 1)), 0.13, DARK, 3))
    for s, u, v, drift in ((0, 0.40, 1.0, (3, -6, 9)), (3, 0.34, 1.0, (9, 5, -4)), (2, 0.28, 1.0, (-5, 6, -9))):  # threads still hanging from the rips
        p = sail_point(s, u, v, 1)[0]
        parts += mat(METAL, k.tube([(*p, 0.09), (*(p + V(drift) * 0.5 + Y * 2), 0.09), (*(p + V(drift)), 0.06)], FOIL_SEAM, sides=3, steps=2))
    parts += mat(METAL, [bar((0, -14, 0), (0, -30, 0), 0.3, GREY, 4, 0.1)] + [bar((0, -28, 0), t_[0] + t_[2] * 30, 0.1, DARK, 3) for t_ in tips])
    parts += dish((-5.4, 4, 4), (-0.6, 0.2, 0.8), 4.2, HULL, 10)
    parts += mat(GLOW, put(lathe([(0.7, 0), (0.5, 0.55), (0, 0.65)], rgb(150, 205, 230), 6), (0, 2, 4.7)))
    out = sheet(parts, 4.0, 0.4)
    smooth_cloth(out[FABRIC])
    return out


# ---------------------------------------------------------------- what there is, and pictures

BUILD, FAR = q.BUILD, q.FAR
BUILD.clear()
FAR.clear()


def register(name, function, *materials, far=None):
    q._register(name, function, *materials, far=far)


register("space_station", space_station, METAL, "metal_b", FABRIC, GLOW)
register("space_station_ring", space_station_ring, METAL, GLASS, GLOW)


gate2.h = sys.modules[__name__]  # the new gate and photo spot build with the helpers of this file
register("space_gate", gate2.space_gate, METAL, GLOW)
register("space_ring", space_ring, METAL, GLOW)
register("space_ring_start", space_ring_start, METAL, FABRIC, GLOW, "glow_1", "glow_2", "glow_3")
register("space_buoy", space_buoy, METAL, GLOW)
register("space_photo", gate2.space_photo, METAL, GLOW)
register("space_hole", space_hole, "dark", ROCK, "rock_outer", GLOW)
register("space_wreck_a", space_wreck_a, METAL, GLOW)
register("space_wreck_b", space_wreck_b, METAL, FABRIC, GLOW)


def space():
    """Black sky, one hard sun, weak blue light from behind."""
    t.studio()
    sky = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    sky[1].default_value = 1.0
    for ob in list(bpy.context.scene.objects):
        if ob.type == "LIGHT":
            bpy.data.objects.remove(ob)
    for name, energy, color, turn in (("Sun", 4.2, (1, 0.96, 0.9), (1.05, 0.0, 0.75)), ("Rim", 0.5, (0.45, 0.62, 1), (-1.2, 0.3, 0.4)), ("Fill", 0.16, (0.5, 0.62, 1), (0.9, 0, -1.2))):
        lamp = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        lamp.data.energy, lamp.data.color, lamp.data.angle = energy, color, 0.005
        lamp.data.use_shadow = name == "Sun"
        lamp.rotation_euler = turn
        bpy.context.collection.objects.link(lamp)
    bpy.context.scene.camera.data.clip_end = 4000


def snap(path, eye, target, lens=35, size=(1100, 800), mode="colour"):
    old = t.look

    def sky(*_):
        bpy.context.scene.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1) if mode == "black" else (0.0025, 0.004, 0.011, 1)
    render = bpy.ops.render.render
    shoot_dark(path, eye, target, lens, size, mode, sky)


def shoot_dark(path, eye, target, lens, size, mode, sky):
    scene, seen = bpy.context.scene, {}
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        base = ob.name.split(".")[0]
        name = next((m for m in sorted(ROBLOX, key=len, reverse=True) if base.endswith("_" + m)), "plain")
        if name not in seen:
            real = METAL if name in (LATTICE, "metal_b") else GLOW if name.startswith("glow") else LEAVES if name == "dust" else "rock_" if name.startswith("rock") else GLOW if name == "dark" else name
            seen[name] = q.look(real, mode)
            if name.startswith("dark") or base == "space_hole_glow_far":  # black Neon gives nothing back, a Blender surface would shine
                seen[name] = seen[name].copy()
                shader = seen[name].node_tree.nodes["Principled BSDF"]
                shader.inputs["Specular IOR Level"].default_value = 0
        ob.data.materials.clear()
        ob.data.materials.append(seen[name])
    sky()
    camera = scene.camera
    camera.data.lens = lens
    camera.location = eye
    camera.rotation_euler = (V(target) - V(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = f"{path}.png"
    bpy.ops.render.render(write_still=True)


def station_scene(folder, args):
    q.place("space_station", None)
    for ob in q.place("space_station_ring", None):
        ob.location = WHEEL
    space()
    t.dummy((0, -12, 0))
    t.dummy(PADS[0][0])
    shots = {
        "st_front": ((-60, -330, 70), (0, 0, 6), 42), "st_side": ((330, -110, 40), (0, 0, 6), 42), "st_back": ((170, 300, 90), (0, 10, 4), 42), "st_far": ((-420, -660, 170), (0, 0, 5), 60),
        "st_deck": ((-16, -62, 16), (4, 8, 12), 24), "st_pad": ((-58, -128, 22), (-10, -40, 8), 28), "st_low": ((120, -190, -70), (0, -10, -6), 40), "st_wheel": ((-60, 2, 62), (-20, 40, 50), 24), "st_tail": ((80, 130, 50), (0, 78, 6), 32), "st_eye": ((0, -30, 5.5), (0, 12, 14), 20),
    }
    for n in wanted(args, shots):
        snap(folder / n, *shots[n])
    if not [a for a in args if a.startswith("--shot")]:
        snap(folder / "st_black", (-420, -660, 170), (0, 0, 5), 60, (700, 500), "black")


def count_scene(folder, args):
    for name in BUILD:
        k.reset()
        q.build(name)


def line_up(args, folder, table):
    """One model after another, near, turned and from afar."""
    for name, shots in table.items():
        if [a for a in args if a.startswith("--only=")] and f"--only={name}" not in args:
            continue
        k.reset()
        q.place(name, None)
        space()
        t.dummy((0, 0, -2.1) if name == "space_buoy" else (0, 30, 0) if name == "space_hole" else (0, 0, 0))
        for i, (eye, goal, lens) in enumerate(shots):
            snap(folder / f"{name}_{i}", eye, goal, lens)


def small_scene(folder, args):
    line_up(args, folder, {
        "space_gate": (((-70, -230, 30), (-6, 0, 4), 36), ((-95, -60, 40), (-60, 0, 20), 28), ((-300, -740, 120), (0, 0, 0), 60)),
        "space_ring": (((-36, -95, 12), (0, 0, 1), 34), ((20, -26, 30), (24, 0, 24), 26), ((-90, -290, 30), (0, 0, 0), 50)),
        "space_ring_start": (((-36, -105, 12), (0, 0, 5), 34), ((8, -34, 34), (0, 0, 40), 26), ((-90, -290, 30), (0, 0, 0), 50)),
        "space_buoy": (((-11, -24, 6), (0, 0, 0.5), 34), ((5, -11, 3), (0, 0, 1), 26), ((-40, -110, 16), (0, 0, 0), 50)),
        "space_photo": (((-34, -90, 10), (0, 0, 2), 34), ((34, 34, 36), (18, 0, 24), 30), ((-90, -290, 30), (0, 0, 0), 50)),
    })


def hole_scene(folder, args):
    line_up(args, folder, {"space_hole": (((-20, -130, 14), (0, 0, 0), 32), ((-60, -50, 30), (-20, 0, -6), 26), ((-200, -770, 90), (0, 0, 0), 80))})


def wreck_scene(folder, args):
    line_up(args, folder, {"space_wreck_a": (((-90, -290, 70), (0, 0, 0), 34), ((-180, -90, 30), (-90, 0, 8), 30), ((30, -110, 30), (0, 0, 0), 28), ((190, -130, 50), (70, 0, 0), 32), ((-250, -760, 120), (0, 0, 0), 60)),
                            "space_wreck_b": (((-50, -170, 40), (0, 0, 0), 34), ((40, 70, 30), (0, 0, 0), 28), ((-200, -770, 90), (0, 0, 0), 60), ((10, -75, 22), (32, 0, 8), 32), ((-20, -70, 50), (-25, 0, 5), 24), ((60, -60, -40), (40, 0, -30), 24))})


# ---------------------------------------------------------------- far versions: one mesh with painted plates, windows as a second one

def prism(a, b, w, h, color, up=UP, ends=True, w2=None, h2=None):
    """Plain long box for the far meshes."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    side = way.cross(V(up)).normalized()
    top = side.cross(way)
    rows = [[p + side * x * ww / 2 + top * z * hh / 2 for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, ww, hh in ((a, w, h), (b, w2 or w, h2 or h))]
    tone = [mix(color, SOOT, 0.45), color, o.worn(color), color]
    parts = [loft(rows, lambda i, j: (tone[j], False), 0)]
    if ends:
        parts += [cap(rows[0], -way, color), cap(rows[1], way, color)]
    return parts


def far_done(parts, lit=()):
    """Like `sheet`, but everything ends up in one mesh (and the lamps in another)."""
    parts = flat(parts)
    for ob in parts:
        if ob.get("mat", METAL) != GLOW:
            ob["mat"] = METAL
    out = o.done(parts, reach=9.0, shade=0.45, ground=0.0, smooth=32)
    return out[METAL], out.get(GLOW)


def strip(a, b, out, high, rng, pieces):
    """Row of windows as a few long panes."""
    a, b, out = V(a), V(b), V(out).normalized()
    up = out.cross((b - a).normalized()).normalized()
    items = []
    for i in range(pieces):
        u0, u1 = (i + 0.08) / pieces, (i + rng.uniform(0.55, 0.92)) / pieces
        if rng.random() < 0.12:
            continue
        p, r = a.lerp(b, u0) + out * 0.5, a.lerp(b, u1) + out * 0.5
        items.append(([p - up * high / 2, r - up * high / 2, r + up * high / 2, p + up * high / 2], out, mix(WARM, rgb(170, 104, 58), rng.random() * 0.6), 0, 0))
    return mat(GLOW, quads(items, "Strip")) if items else []


def station_far():
    rng, parts = random.Random(5), []
    shape = section(40, 20, 4.4)
    rows = [[V((x / 40 * w, y, (z - 10) / 20 * h - 0.3)) for x, z in shape] for y, w, h in ((-52, 19, 7), (-47, 33, 13), (-34, 41, 17), (-10, 42, 21), (15, 36, 20), (25, 22, 15))]
    parts += [loft(rows, lambda i, j: (mix(DARK, GREY, 0.4) if j == 4 else mix(HULL, DARK, 0.5) if (i * 3 + j) % 7 == 0 else tint(HULL, rng, 0.08), False), 0), cap(rows[0], -Y, DARK), cap(rows[-1], Y, DARK)]
    for s in (-1, 1):
        parts += strip((s * 20.9, -33, -7), (s * 20.9, 3, -7), (s, 0, 0), 1.7, rng, 7) + strip((s * 20.9, -33, -10.8), (s * 20.9, 3, -10.8), (s, 0, 0), 1.7, rng, 6)
        parts += prism((s * 21, -39, 0.6), (s * 21, 4, 0.6), 0.5, 2.4, mix(ORANGE, GREY, 0.4), ends=False)
    for x, y, w, d, z0, z1, c in ((-2, 12, 30, 15, 0, 12.5, HULL), (6.5, 12.5, 17, 13, 12.5, 23, SAND), (-10.5, 13, 12, 11, 12.5, 20.5, PETROL), (1.5, 13.5, 15, 11, 23, 32.6, HULL), (-10, 13.5, 13, 5.4, 20.5, 26, RUST)):
        b = [[V((x + a, y + e, z)) for a, e in section(w, d, 1.6)] for z in (z0, z1)]
        parts += [loft(b, lambda i, j: (tint(c, rng, 0.07), False), 0), cap(b[1], UP, mix(c, DARK, 0.4))]
        if c is not RUST:
            parts += strip((x - w * 0.42, y - d / 2, z0 + (9.4 if z0 == 0 else 3.6)), (x + w * 0.42, y - d / 2, z0 + (9.4 if z0 == 0 else 3.6)), (0, -1, 0), 1.7, rng, 4)
    parts += mat(GLOW, quads([([(-6.6, 3.2, 0.4), (2.6, 3.2, 0.4), (2.6, 3.2, 8), (-6.6, 3.2, 8)], -Y, mix(WARM, RUST, 0.3), 0, 0)]))
    b = [[V((1.5 + x * s, 12.8 + y * s, z)) for x, y in section(18, 13, 3.8)] for s, z in ((0.78, 32.6), (1.0, 35.6), (1.1, 39.6), (0.9, 41.6))]
    parts += [loft([b[0], b[1]], lambda i, j: (DARK, False), 0), loft([b[2], b[3]], lambda i, j: (HULL, False), 0), cap(b[3], UP, GREY)] + mat(GLOW, loft([b[1], b[2]], lambda i, j: (mix(WARM, rgb(150, 96, 60), rng.random() * 0.6), False), 0))
    parts += prism((1.5, 14.5, 41), (1.5, 14.5, 72), 2.8, 2.8, mix(GREY, DARK, 0.4), Y, False, 1.2, 1.2) + [bar((1.5, 14.5, 71), (1.5, 14.5, 86), 0.3, GREY, 3)]
    for z, long, turn in ((52, 11, 10), (60, 8, 70)):
        d = V((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0)) * long
        parts.append(bar(V((1.5, 14.5, z)) - d, V((1.5, 14.5, z)) + d, 0.4, GREY, 3))
    parts += mat(GLOW, put(lathe([(0, -2.4), (1.6, -1), (0, 0.4)], rgb(255, 170, 96), 5), (1.5, 14.5, 73)))
    for i, (at, root) in enumerate(PADS):
        d = pad_frame(i)
        n = 12
        ring = lambda r, z: [V(at) + V((math.cos(j / n * TAU) * r, math.sin(j / n * TAU) * r, z)) for j in range(n)]
        plate = mix(DARK, GREY, 0.35)
        rs = [(14.4, -1.8, None), (14.6, 0, GREY), (9.8, 0, plate), (8.4, 0, mix(ORANGE, DARK, 0.25))]
        for (r0, z0, _), (r1, z1, c) in zip(rs, rs[1:]):
            r_0, r_1 = ring(r0, z0), ring(r1, z1)
            parts.append(quads([([r_0[j], r_0[(j + 1) % n], r_1[(j + 1) % n], r_1[j]], UP if z0 == z1 else r_0[j] - V(at), c, 0, 0) for j in range(n)]))
        parts += [cap(ring(8.4, 0), UP, plate), put(lathe([(0, -13), (1.8, -11), (6.0, -3.3), (14.4, -1.8)], DARK, n, [ORANGE, DARK, SOOT, DARK]), at)]
        a, b = V(root), edge_point(i)
        parts += prism(a - UP * 0.5, b - UP * 0.5, 7.4, 1.0, mix(ORANGE, GREY, 0.6), ends=False) + [bar(a - UP * 5.4, b - UP * 4.4, 0.5, GREY, 3)]
        m = max(round((b - a).length / 9), 3)
        parts += [bar(a.lerp(b, (j + 0.5 * (j % 2)) / m) - UP * (1 if j % 2 else 5), a.lerp(b, (j + 1) / m) - UP * (5 if j % 2 else 1), 0.35, DARK, 3) for j in range(m)]
        parts += mat(GLOW, [put(lathe([(0, -1.6), (1.1, -0.6), (0, 0.6)], WARM, 4), lamp_point(i))] + [put(lathe([(0.8, 0), (0, 0.8)], WARM, 3), V(at) + V((math.cos(j / 5 * TAU) * 14.2, math.sin(j / 5 * TAU) * 14.2, 0.3))) for j in range(5)])
        start = V((0, 8, 33))
        parts += mat(GLOW, [put(lathe([(0, -0.7), (0.75, 0), (0, 0.7)], WARM, 3), start.lerp(lamp_point(i), u) - UP * 26 * u * (1 - u)) for u in (0.25, 0.45, 0.65, 0.85)])
    parts += truss((-16, 20, 27), (-69, 22, 46), 4.6, 5.2, 6, mix(ORANGE, DARK, 0.18), 0.55, 0.35, end=0.55, sides=3) + prism((-16, 20, 27), (-20, 20, 50), 1.6, 1.6, mix(ORANGE, DARK, 0.18), Y, False)
    parts += prism((-20, 20, 24), (-11, 20, 24), 8, 9, DARK)
    hook = V((-16, 20, 27)).lerp(V((-69, 22, 46)), 0.86)
    parts += prism(hook + V((-6.3, -1.3, -19.8)), hook + V((6.3, 1.3, -19.8)), 5.4, 5.6, PETROL) + [bar(hook, hook - UP * 17, 0.2, SOOT, 3)]
    parts += prism((16, 18, 20), (38, 20, 38), 2.6, 2.6, mix(GREY, DARK, 0.3), ends=False)
    bowl = lathe([(0, -1.0), (13.5, 4.6), (12.0, 4.2), (0, 0.6)], HULL, 12, [DARK, GREY, HULL, mix(HULL, DARK, 0.3)])
    bowl.data.transform(Matrix.Translation((41, 18, 41)) @ V((0.62, -0.45, 0.6)).to_track_quat("Z", "Y").to_matrix().to_4x4())
    parts += [bowl]
    for (x, y), r, long, c in (((-7.5, -20), 6.0, 27, HULL), ((6.5, -24), 5.2, 23, SAND), ((-3, -6), 4.6, 31, GREY), ((8.5, -9), 5.6, 26, HULL)):
        parts.append(put(lathe([(0, 0), (r, r * 0.55), (r, long * 0.36), (r, long * 0.37), (r, long * 0.63), (r, long)], c, 8, [mix(c, DARK, 0.5), c, c, mix(c, RUST, 0.6), mix(c, RUST, 0.6), c]), (x, y, -18 - long)))
    parts += prism((0, -15, -44), (0, -15, -55), 3, 3, GREY, Y, False) + [put(lathe([(0, -7), (3.4, -2.6), (0, 1.6)], DARK, 6), (0, -15, -54))] + mat(GLOW, put(lathe([(3.4, -2.6), (4.0, -1.6), (3.4, -0.4)], WARM, 6), (0, -15, -54)))
    for s, ys in ((-1, (-36, -21.8, -7.6)), (1, (-22, -7.8))):
        parts += prism((s * 17.5, -44, -23), (s * 17.5, 14, -24.5), 3, 2, DARK, ends=False)
        for i, y in enumerate(ys):
            parts += prism((s * 17.5, y - 6.5, -27.5 - 2.9 * (i % 2)), (s * 17.5, y + 6.5, -27.5 - 2.9 * (i % 2)), 5.4, 5.6 * (1 + i % 2), rng.choice(CARGO))
    n, old = 10, mix(RUST, GREY, 0.45)
    ship = [[V((math.cos((i + 0.5) / n * TAU) * r, y, 4 + math.sin((i + 0.5) / n * TAU) * r * 0.9)) for i in range(n)] for y, r in ((14, 7), (29, 8), (48, 8), (56, 7), (66, 12), (74, 13), (92, 12.8), (102, 10.4))]
    parts += [loft(ship, lambda i, j: (GREY if i < 3 else mix(ORANGE, old, 0.35) if i == 4 and j % 5 in (0, 4) else SOOT if (i, j) in ((4, 1), (5, 6)) else tint(mix(SAND, old, 0.45), rng, 0.12), False), 0), cap(ship[-1], Y, DARK)]
    for x, z, r in ((-5, 7.4, 3.9), (5, 7.4, 3.9), (0, -0.6, 3.4)):
        parts.append(put(lathe([(r * 0.5, 0), (r, 8), (0, 2)], RUST, 7, [GREY, RUST, SOOT]), (x, 101.6, z), pitch=-90))
    fin = [V((0, 84, 14)), V((0, 101, 12.5)), V((0, 104, 31)), V((0, 97, 33))]
    parts.append(quads([([p + X * s * 0.5 for p in fin], X * s, old, 0, 0) for s in (-1, 1)]))
    for s, tilt in ((-1, 14), (1, -6)):
        z = 4 + s * tilt * 0.1
        drop = -math.tan(math.radians(tilt)) * 26 * -1
        c = [V((s * 21.5, 69, z)), V((s * 21.5, 95, z)), V((s * 47, 95, z + drop)), V((s * 47, 69, z + drop))]
        parts.append(quads([(c, UP * u, mix(HULL, DARK, 0.15 if u > 0 else 0.5), 0, 0) for u in (1, -1)]))
        parts += prism((s * 11, 82, 4), (s * 22, 82, z), 2.6, 2.6, GREY, ends=False)
        parts += strip((s * 12.9, 74.5, 5.6), (s * 12.9, 92, 5.6), (s, 0, 0), 1.3, rng, 4)
    return far_done(parts)


def ring_far():
    rng, parts = random.Random(6), []
    kinds = ["hab", "cargo", "double", "hab", "tank", "double", "green", "hab", "cargo", "mend", "hab", "tank"]
    tones = [HULL, GREY, HULL, SAND, GREY, mix(HULL, PETROL, 0.35), GREY, HULL, GREY, GREY, mix(SAND, RUST, 0.25), GREY]
    for i, (kind, c) in enumerate(zip(kinds, tones)):
        full = kind in ("hab", "double")
        w, h = (16, 10) if full else (13, 10) if kind == "cargo" else (15, 7) if kind == "green" else (12, 7)
        a0, a1, cells = i * 30, i * 30 + 30, 3 if full else 2
        shape = section(w, h, 2.2)
        rows = [[on_wheel(a0 + (a1 - a0) * j / cells, x, z) for x, z in shape] for j in range(cells + 1)]
        tone = (lambda a, j: (tint(c, rng, 0.1), False)) if full else (lambda a, j: (tint(mix(SOOT, rng.choice(CARGO), 0.75) if kind == "cargo" else mix(GREY, DARK, 0.4) if kind != "mend" else (DARK if a else HULL), rng, 0.1), False))
        parts.append(loft(rows, tone, 0))
        if full:
            for j in range(cells):
                u0, u1 = a0 + 10 * j + 0.8, a0 + 10 * j + 9.2
                for s in (-1, 1):
                    for r in (2.2, -1.8):
                        parts += strip(on_wheel(u0, s * w / 2, r), on_wheel(u1, s * w / 2, r), (0, s, 0), 1.7, rng, 2)
        if kind == "double":
            rows = [[on_wheel(u, x, z - 7.4) for x, z in section(10, 6.5, 1.6)] for u in (a0 + 6, a0 + 15, a0 + 25)]
            parts.append(loft(rows, lambda a, j: (mix(c, GREY, 0.5), False), 0))
        rows = [[on_wheel(a0 + u, x, z) for x, z in section(18.5, 11.6, 3)] for u in (-1, 1)]
        parts.append(loft(rows, lambda a, j: (mix(ORANGE, DARK, 0.3) if i % 4 == 0 and j % 2 == 0 else GREY, False), 0))
    for u, w in ((75, 6.4), (195, 6.4), (315, 4.5)):
        a, b = V((math.cos(math.radians(u)) * 9, 0, math.sin(math.radians(u)) * 9)), on_wheel(u, 0, -4.5)
        parts += prism(a, b, w, w, HULL if w > 5 else GREY, Y, False)
        if w > 5:
            parts += strip(a.lerp(b, 0.1) - Y * 3.2, a.lerp(b, 0.9) - Y * 3.2, -Y, 1.5, rng, 4) + strip(a.lerp(b, 0.1) + Y * 3.2, a.lerp(b, 0.9) + Y * 3.2, Y, 1.5, rng, 4)
    n = 12
    hub = [[V((math.cos(i / n * TAU) * r, y, math.sin(i / n * TAU) * r)) for i in range(n)] for y, r in ((-8.6, 8.9), (-8.0, 12), (8.0, 12), (8.6, 8.9))]
    parts.append(loft(hub, lambda i, j: (GREY if j % 3 else mix(ORANGE, DARK, 0.25), False), 0))
    return far_done(parts)


def gate_far():
    parts = [bar(circle_at(65, i * 22.5), circle_at(65, i * 22.5 + 22.5), 2.2, mix(GREY, DARK, 0.3), 4) for i in range(16)]
    parts += prism((-71.5, 0, -63), (-71.5, 0, 74), 4.4, 4.4, mix(GREY, DARK, 0.35), Y, False, 3, 3) + prism((-74.5, 1, -26), (-74.5, 1, -14), 6, 7, HULL, Y) + prism((-82.5, 0, 2), (-82.5, 0, 26), 13, 0.6, rgb(54, 66, 92), Y)
    parts += [bar((-71.5, 0, z), (-66, 0, z), 1.0, ORANGE, 3) for z in (-36, 0, 36)] + [put(lathe([(0, -74.5), (3.6, -72), (3.6, -64), (0, -62)], HULL, 6), (-71.5, 0, 0))]
    glow = mat(GLOW, [bar(circle_at(61.6, i * 30 + 2.2 + 12.8 * j), circle_at(61.6, i * 30 + 15 + 12.8 * j), 1.0, (1, 1, 1), 3) for i in range(12) for j in range(2)] + [put(lathe([(0, 0), (2, 2), (0, 4.4)], (1, 1, 1), 5), (-71.5, 0, 74))])
    return far_done(parts + glow)


def wreck_a_far():
    rng = random.Random(3)
    shape = [(a / 2, b / 2) for a, b in section(2, 2, 0.48)]
    hull = lambda st, c: [loft([[V((x, a * w, z + b * h)) for a, b in shape] for x, w, h, z in st], lambda i, j: (tint(mix(c, RUST, 0.5) if (i * 5 + j) % 6 == 0 else mix(c, DARK, 0.5) if (i + j * 3) % 7 == 0 else c, rng, 0.1), False), 0)] + [cap([V((x, a * w, z + b * h)) for a, b in shape], X * s, DARK) for (x, w, h, z), s in ((st[0], -1), (st[-1], 1))]
    frame = lambda x: [bar(V((x, *p)), V((x, *r)), 0.8, mix(RUST, ORANGE, 0.3), 3) for p, r in zip(section(33, 27, 6)[:8:2] , (section(33, 27, 6)[2:8:2] + section(33, 27, 6)[:1]))]
    a = hull([(-112, 20, 13, -3), (-107, 33, 20, -2), (-94, 38, 25, 0), (-63, 36, 27, 0), (-54, 24, 22, 0)], mix(HULL, GREY, 0.35)) + prism((-91, 2, 17), (-73, 2, 17), 21, 7, SAND) + prism((-90, 2, 24), (-80, 2, 24), 24, 5.5, DARK) + [bar((-82, 9, 26), (-79, 12, 41), 0.5, GREY, 3)]
    a += prism((-54, 0, 0), (2, 0, 0), 7, 7, mix(GREY, DARK, 0.5)) + [x for i in range(5) for x in frame(-52 + 13 * i)] + prism((-51, -10.4, -4.5), (-41, -10.4, -4.5), 7, 14, HULL) + prism((-51, 10.4, -1), (-41, 10.4, -1), 7, 21, RUST) + prism((-38, 10.4, -4.5), (-28, 10.4, -4.5), 7, 14, GREY)
    b = hull([(42, 24, 20, 0), (50, 40, 32, 0), (64, 46, 36, 0), (80, 46, 36, 0), (90, 38, 30, 0)], mix(GREY, HULL, 0.3)) + prism((2, 0, 0), (43, 0, 0), 7, 7, mix(GREY, DARK, 0.5)) + [x for i in range(4) for x in frame(4 + 13 * i)] + prism((31, -10.4, -1), (41, -10.4, -1), 7, 21, OCHRE)
    for y in (-10.5, 10.5):
        for z in (-8, 8):
            bell = lathe([(3.2, 0), (7.4, 15), (0, 2)], RUST, 7, [GREY, RUST, SOOT])
            bell.data.transform(Matrix.Translation((89, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
            b.append(bell)
    b += [put(lathe([(0, 0), (6.2, 3.4), (6.2, 26), (0, 30)], OCHRE, 7), (48, -4, 21), roll=90)]
    b.append(quads([([(52, -23, 0), (86, -23, 0), (78, -60, -4), (60, -60, -4)], UP * u, mix(HULL, DARK, 0.2 if u > 0 else 0.5), 0, 0) for u in (1, -1)]))
    c = [x for (p, r) in (((-4, -16, 13), RUST), ((9, 15, -4), DARK), ((3, 4, 24), RUST), ((13, -22, -18), PETROL)) for x in prism(V(p) - V((4, 2, 2)), V(p) + V((4, 2, 2)), 6, 6, r)]
    return far_done(put(a, (-20, 3, 6), yaw=7, roll=9) + put(b, (22, -4, -7), yaw=-9, roll=13, pitch=16) + c)


def wreck_b_far():
    """Same sails on a grid of a few cells, so the big rips and the fallen corner stay. Place shows far pieces from both sides."""
    parts = prism((0, -17, 0), (0, 19, 0), 9, 8.6, mix(HULL, PETROL, 0.25), UP)
    ds = [circle_at(1, a) for a in BOOMS]
    flat_bar = lambda a, b, w: quads([([a - w, b - w, b + w, a + w], -Y, GREY, 0, 0)])
    for d, long in zip(ds, (74, 74, 74, 38)):
        parts.append(flat_bar(d * 5 + Y * (HUB - 0.8), d * long + Y * (HUB + 1.5), d.cross(Y) * 0.9))
    parts.append(flat_bar(ds[3] * 43 + V((4, -9.5, 0)), ds[3] * 73 + V((16, -25.5, 8)), ds[3].cross(Y) * 0.8))
    for s in range(4):
        cuts = [c[0] for c in RIPS[s]]
        us = sorted({0.0, 1.0, *cuts, *({0.2: (0.22, 0.8), 1: (0.3,), 3: (CREASE,)}.get(s, ()))} | ({0.2, 0.72} if s == 0 else set()))
        vs = {0: [0.0, 0.16, 0.6, 1.0], 1: [0.0, 0.3, 0.55, 1.0], 2: [0.0, 0.12, 0.34, 0.7, 1.0], 3: [0.0, 0.22, 0.6, 0.8, 1.0]}[s]
        if s in SPLIT:
            us = sorted({0.0, SPLIT[s][0], *cuts, 1.0})
        parts.append(sail(s, us, vs, lambda i, j: mix(FOIL, FOIL_OLD, 0.25 if (i + j) % 2 else 0.05), False))
    far, glow = far_done(parts)
    return far, glow


def race_far():
    parts = []
    for i in range(8):
        a, b = circle_at(33.6, 22.5 + i * 45), circle_at(33.6, 67.5 + i * 45)
        parts += prism(a, b, 3.4, 1.3, ORANGE if i == 5 else mix(GREY, DARK, 0.25), Y, False)
        m, w, out = (a + b) / 2, (b - a).normalized() * 5.2, circle_at(0.7, 45 + i * 45)
        parts += mat(GLOW, quads([([m + w * u + out * v + Y * s * 2.9 for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], Y * s, WARM, 0, 0) for s in (-1, 1)]))
        parts += prism(a - Y * 2.5, a + Y * 2.5, 4.4, 4.4, DARK if i % 2 else HULL)
    return parts


def ring_plain_far():
    return far_done(race_far())


def start_far():
    parts = race_far() + prism((-27, 0, 39.5), (27, 0, 39.5), 2.4, 2.8, mix(ORANGE, DARK, 0.3)) + prism((-12.4, 0, 40.5), (12.4, 0, 40.5), 5, 6.6, SOOT)
    for s in (-1, 1):
        parts.append(quads([([(s * 37.5, 0, -13.4), (s * 44.5, 0, -13.4), (s * 44.5, 0, 15.5), (s * 37.5, 0, 15.5)], Y * u, SAND, 0, 0) for u in (-1, 1)]))
    return far_done(parts)


def hole_far():
    """Eye (black, goes into the Neon mesh) and the larger stones as four-cornered chips."""
    rng, parts, n = random.Random(22), [], 14
    rim = [circle_at(33 * (1 + 0.05 * math.sin(i * 1.3)), i * 360 / n) for i in range(n)]
    for s in (-1, 1):
        parts += mat(GLOW, [cap([p + Y * s * 0.9 for p in rim], Y * s, rgb(3, 4, 8))])
    for i in range(46):
        a, r = rng.gauss(215, 62) if i % 4 else rng.uniform(0, 360), rng.uniform(33, 46)
        long, high = rng.uniform(3, 9), rng.uniform(1.4, 4.2)
        d, side, at = circle_at(1, a + 82), circle_at(1, a), circle_at(r, a, rng.gauss(0, 3))
        parts.append(raw([at - d * long, at + side * high, at + d * long * 0.6, at - side * high * 0.8, at - Y * high, at + Y * high], [(3, 0, 4), (2, 3, 4), (1, 2, 4), (0, 1, 4), (0, 3, 5), (3, 2, 5), (2, 1, 5), (1, 0, 5)], [mix(rgb(96, 84, 74), rgb(66, 64, 78), rng.random())] * 6, "Chip"))
    return far_done(parts)


FARS = {"space_ring": ring_plain_far, "space_ring_start": start_far, "space_hole": hole_far, "space_station": station_far, "space_station_ring": ring_far, "space_gate": gate2.gate_far, "space_wreck_a": wreck_a_far, "space_wreck_b": wreck_b_far}


# Pieces that look exactly like another one: no file, they use its asset id, moved by `shift`. So are the lights of far versions.
SAME = {"space_gate_glow_far": "space_gate_glow", "space_ring_glow_far": "space_ring_glow", "space_ring_start_glow": "space_ring_glow", "space_ring_start_glow_far": "space_ring_glow",
        "space_ring_start_glow_2": "space_ring_start_glow_1", "space_ring_start_glow_3": "space_ring_start_glow_1", "space_hole_glow_far": "space_hole_dark"}


def drop_same(folder):
    """Compares each twin with its original, corner by corner, writes same.json and removes the spare file."""
    out = {}
    for name, source in SAME.items():
        spare, a = folder / f"{name}.json", json.loads((folder / f"{source}.json").read_text())
        shift = [0.0, 0.0, 0.0]
        if spare.exists():
            b = json.loads(spare.read_text())
            shift = [round(y - x, 3) for x, y in zip(a["v"][0], b["v"][0])]
            points = lambda d, move: sorted((round(p[0] - move[0], 2), round(p[1] - move[1], 2), round(p[2] - move[2], 2), *c) for p, c in zip(d["v"], d["c"]))
            off = max(abs(x - y) for p, r in zip(points(a, (0, 0, 0)), points(b, shift)) for x, y in zip(p, r))
            good = len(a["v"]) == len(b["v"]) and len(a["f"]) == len(b["f"]) and off < 0.03
            print("SAME", name, source, shift, "off %.3f" % off, "ok" if good else "DIFFERENT")
            if not good:
                continue
            spare.unlink()
        out[name] = {"use": source, "shift": shift}
    (folder / "same.json").write_text(json.dumps(out, indent=1), encoding="utf8")


def build_fars(name, folder=None):
    made = []
    for ob, ending, material in zip(FARS[name](), ("far", "glow_far"), ("SmoothPlastic", "Neon")):
        if ob is None:
            continue
        if f"{name}_{ending}" in SAME:  # the mesh of the near lights serves here too
            bpy.data.objects.remove(ob)
            continue
        ob.name = f"{name}_{ending}"
        ob.data.calc_loop_triangles()
        print("FAR", ob.name, len(ob.data.loop_triangles))
        if folder:
            k.export(ob, folder / f"{ob.name}.json", {"material": material})
        made.append(ob)
    return made


# ---------------------------------------------------------------- anchors and collision for world/anchors/space_harbour.json

def facts_station():
    boxes = []
    for i, (at, root) in enumerate(PADS):
        d = pad_frame(i)
        yaw = math.degrees(math.atan2(d.y, d.x))
        boxes += [solid((at[0], at[1], at[2] - 0.9), (27.4, 14.8, 1.8), q.turned(yaw + 90 + 60 * j), True) for j in range(3)]
        a, b = V(root), edge_point(i)
        side = V((-d.y, d.x, 0))
        boxes.append(t.ramp_box(a - d * 0.6, b + d * 0.6, 7.2, 1.2))
        boxes += [t.rail_box(a + side * s * 3.5, b + side * s * 3.5, 4) for s in (-1, 1)]
    boxes += [solid((0, -18, -0.8), (41.4, 44, 1.6), walk=True), solid((0, -45.5, -0.82), (31, 11.4, 1.6), walk=True), solid((0, 12, -0.84), (35, 16, 1.6), walk=True)]
    for a, b in (((-18.6, -42.6), (-15, -50.6)), ((18.6, -42.6), (15, -50.6)), ((-20.6, -28.8), (-20.8, -11)), ((20.6, -25.8), (20.8, -4)), ((-5, -50.6), (6, -50.6))):
        boxes.append(t.rail_box((*a, 0), (*b, 0), 4))
    boxes += [solid((0, -16, -11), (41, 62, 18)), solid((-2, 12, 6.2), (30, 15, 12.5)), solid((1, 13, 22.5), (28, 13, 20)), solid((1.5, 12.8, 37), (19, 14, 9.4)), solid((1.5, 14.5, 58), (4, 4, 32))]
    boxes += [solid((0, 80, 4), (26, 62, 23)), solid((-14.5, -19.5, 3.4), (5.8, 12.2, 6.8)), solid((14.8, -15, 3.4), (5.8, 12.2, 6.8)), solid((0, -15, -34), (26, 30, 28)), t.trunk_box((-16, 20, 27), (-69, 22, 46), 4.6), t.trunk_box((18, 18, 21), (42, 18, 42), 6)]
    anchors = {}
    for i, (at, _) in enumerate(PADS):
        anchors[f"pad_{i + 1}"] = sp(at, pad_frame(i))
        anchors[f"lamp_{i + 1}"] = sp(lamp_point(i))
    anchors.update({"kiosk": sp((0, -20, 0), (0, -1)), "plaza": sp((0, -34, 0), (0, 1)), "board": sp((-9, 2.8, 0), (0, -1)), "door": sp((-2, 2.0, 0), (0, -1)), "stall_1": sp((-8.2, -19.5, 0), (1, 0)), "stall_2": sp((8.5, -15, 0), (-1, 0)),
                    "ring": sp(WHEEL, (0, -1)), "mast_lamp": sp((1.5, 14.5, 73)), "keel_lamp": sp((0, -15, -56)), "door_lamp": sp((-2, 1.0, 8)), "crane_hook": sp(V((-16, 20, 27)).lerp(V((-69, 22, 46)), 0.86) - UP * 17), "bridge": sp((1.5, 5, 37.6), (0, -1))})
    return anchors, boxes, "Origin = middle of the deck level (y 0). space_station_ring stands on `ring` and turns about its own front axis (Z), 2 to 3 degrees a second. Nothing of the fixed part is in its way. Above every pad 40 and more are free."


def hoop_boxes(r, n, w, deep, start=0.0):
    out = []
    for i in range(n):
        a = start + (i + 0.5) * 360 / n
        p = circle_at(r, a)
        out.append(solid(p, (w, deep, 2 * r * math.tan(math.pi / n)), Matrix.Rotation(-math.radians(a), 3, "Y")))
    return out


def all_facts():
    spoke = lambda u: t.trunk_box(circle_at(9, u), circle_at(56, u), 6.6)
    wa = Matrix.Translation((-20, 3, 6)) @ o.matrix(yaw=7, roll=9)
    wb = Matrix.Translation((22, -4, -7)) @ o.matrix(yaw=-9, pitch=16, roll=13)
    placed = lambda m, at, size: solid(m @ V(at), size, m.to_3x3())
    sail = [circle_at(1, a) for a in (47, 139, 226, 318)]
    return {
        "space_station": facts_station(),
        "space_station_ring": ({"axis": sp((0, 0, 0), (0, -1))}, hoop_boxes(60, 12, 12, 17) + [solid((0, 0, 0), (24, 17, 24))] + [spoke(u) for u in (75, 195, 315)], "Turns about its front axis. The boxes only make sense if they turn with it; leave them out if the client turns the wheel."),
        "space_gate": ({"middle": sp((0, 0, 0), (0, -1)), "name": sp((0, 0, 74)), "lamp": sp((-71.5, 0, 76.5)), "lock": sp((0, -2, 0), (0, -1))}, hoop_boxes(65.5, 12, 9, 9) + [solid((-71.5, 0, 0), (5.4, 5.4, 148)), solid((-82.5, 0, 14), (13, 1, 24))], "Origin = middle of the opening, flown through along Z. `glow` and `glow_far` are painted white: give the part the colour of the zone."),
        "space_ring": ({"middle": sp((0, 0, 0), (0, -1))}, [], "Opening 60 between the flats, nothing solid."),
        "space_ring_start": ({"middle": sp((0, 0, 0), (0, -1)), "light_3": sp((-9, 0, 40.5)), "light_2": sp((0, 0, 40.5)), "light_1": sp((9, 0, 40.5)), "board": sp((0, -3, 47), (0, -1))}, [], "Pieces glow_3, glow_2, glow_1 are the start lamps, 3 first."),
        "space_buoy": ({"kiosk": sp((0, -4.2, -2.1), (0, -1)), "lamp": sp((0, 2.4, 8.7)), "screen": sp((0, -1.3, 1.75), (0, -1))}, [solid((0, 0, -3), (8.6, 8.6, 1.8), None, True), solid((0, 0.5, 0.9), (4.4, 3.2, 6.2)), solid((0, 0, -7), (5.2, 5.2, 6.6))], "Floor of the stand 2.1 below the origin."),
        "space_photo": ({"middle": sp((0, 0, 0), (0, -1)), "camera": sp((17, 2.2, 28.4), (0, 1))}, [], "Opening 56 x 40, nothing solid."),
        "space_hole": ({"middle": sp((0, 0, 0), (0, -1))}, [], "Turn `rock` (with the dust) slowly one way, `rock_outer` slower, all about the front axis. `dark` has to be Neon: painted black it takes no light at all."),
        "space_wreck_a": ({"break": sp((2, 0, 0)), "bridge": sp(wa @ V((-91, 2, 24)), (-1, 0)), "last_lamp": sp(wa @ V((-79, 12, 41.5))), "hold": sp(wa @ V((-30, 0, 0))), "engine": sp(wb @ V((100, 0, 0)), (1, 0))},
                          [placed(wa, (-83, 0, 0), (58, 37, 27)), placed(wa, (-82, 2, 20), (19, 24, 13)), placed(wa, (-26, 0, 0), (54, 10, 10)), placed(wa, (-46, 0, -2), (12, 30, 18)), placed(wb, (23, 0, 0), (40, 10, 10)), placed(wb, (67, 0, 0), (50, 44, 34)), placed(wb, (97, 0, 0), (16, 34, 28)), placed(wb, (64, 2, 21), (32, 24, 13)), placed(wb, (69, -44, -2), (36, 42, 3)), placed(wb, (35, 0, -2), (12, 30, 18))], "Blickpunkt. The gap between the halves is about 25 wide."),
        "space_wreck_b": ({"hull": sp((0, 0, 0)), "lamp": sp((0, 2, 5.4))}, [solid((0, 0, 0), (10, 34, 10))] + [t.trunk_box(d * 5 - Y * 8, d * long - Y * 6, 2.4) for d, long in zip(sail, (74, 74, 74, 38))], "The foil is not solid."),
    }


def facts_scene(folder, args):
    out, table = {}, all_facts()
    for name, (_, materials) in BUILD.items():
        k.reset()
        pieces = q.build(name, folder)
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        size = [round(max(p[i] for p in points) - min(p[i] for p in points), 1) for i in (0, 2, 1)]
        low = [round(min(-p.x for p in points), 1), round(min(p.z for p in points), 1), round(min(p.y for p in points), 1)]
        if name == "space_station":
            check_station(points)
        fars = [ob.name for ob in build_fars(name, folder)] if name in FARS else []
        anchors, boxes, note = table[name]
        triangles = {m: len(pieces[m].data.loop_triangles) for m in materials if m in pieces}
        out[name] = {"size": size, "low": low, "triangles": triangles, "materials": {m: ROBLOX[m] for m in triangles}, "far": name in FARS, "anchors": anchors, "colliders": boxes, "note": note}
        if name in FARS:
            out[name]["far_triangles"] = {ob.name[len(name) + 1:]: len(ob.data.loop_triangles) for ob in bpy.data.objects if ob.name in fars}
        twins = {n[len(name) + 1:]: source for n, source in SAME.items() if n.startswith(name + "_") and n[len(name) + 1:].startswith("glow")}
        if twins:
            out[name]["same_mesh_as"] = twins
        print("FACTS", name, sum(triangles.values()), "boxes", len(boxes), "size", size, "low", low)
    drop_same(folder)
    text = re.sub(r"\[\s+([-\d.,\s]+?)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)) + "]", json.dumps(out, indent=1))
    (Path(__file__).parents[2] / "world" / "anchors" / "space_harbour.json").write_text(text + "\n", encoding="utf8")


def check_station(points):
    """Free air over the pads and outside of them, free way for the wheel, nothing beyond 120."""
    for i, (at, _) in enumerate(PADS):
        d, c = pad_frame(i), V(at)
        over = [p for p in points if (V((p.x, p.y)) - V((c.x, c.y))).length < 13.9 and 1.2 < p.z - c.z < 60]
        out = [p for p in points if (p - c).z > 1.0 and (p - c).dot(d) > 0 and (V((p.x, p.y)) - V((c.x, c.y))).length < 60]
        print("PAD", i + 1, "in the column", len(over), "outside", len(out), [tuple(round(x, 1) for x in p - c) for p in (over + out)[:4]])
    way = [p for p in points if 28.5 < p.y < 47.5 and 9.5 < math.hypot(p.x, p.z - WHEEL.z) < 71]
    print("WHEEL in its way", len(way), [tuple(round(x, 1) for x in p) for p in way[:5]], "| radius", round(max(p.length for p in points), 1))


def collider_scene(folder, args):
    data = json.loads((Path(__file__).parents[2] / "world" / "anchors" / "space_harbour.json").read_text(encoding="utf8"))
    m = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    for name, eye, lens in (("space_station", (-150, -300, 130), 36), ("space_station_ring", (-90, -230, 60), 36), ("space_gate", (-150, -300, 80), 36), ("space_wreck_a", (-90, -290, 90), 34)):
        k.reset()
        made = []
        for b in data[name]["colliders"]:
            rx, ry, rz = (math.radians(a) for a in b["turn"])
            turn = m.transposed() @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(rz, 3, "Z") @ m
            ob = o.box((0, 0, 0), (b["size"][0], b["size"][2], b["size"][1]), PETROL if b["walk"] else ORANGE, bevel=0)
            ob.data.transform(Matrix.Translation(m.transposed() @ V(b["at"])) @ turn.to_4x4())
            k._paint(ob, [PETROL if b["walk"] else ORANGE] * 8)
            made.append((ob, b["walk"]))
        pieces = q.build(name)
        if name == "space_station":
            floor = tree_of(k.keep([pieces[m_] for m_ in (METAL, "metal_b")], "All"))
            gaps, rng = [], random.Random(1)
            for ob, walk in made:
                if walk:
                    f = max(ob.data.polygons, key=lambda f: f.normal.z)
                    a, b, c, d = (ob.data.vertices[i].co for i in f.vertices)
                    for _ in range(40):
                        u, v = rng.uniform(0.12, 0.88), rng.uniform(0.12, 0.88)
                        p = a.lerp(b, u).lerp(d.lerp(c, u), v)
                        hit = floor.ray_cast(p + UP * 0.8, V((0, 0, -1)), 5)[0]
                        gaps.append(p.z - hit.z if hit else None)
            seen = sorted(g for g in gaps if g is not None)
            print("PROBE floor median %.2f low %.2f high %.2f none %d of %d" % (seen[len(seen) // 2], seen[len(seen) // 20], seen[-len(seen) // 20], gaps.count(None), len(gaps)))
        space()
        snap(folder / f"box_{name}", eye, (0, 0, 0), lens)


def far_scene(folder, args):
    """Near and far version at the distance where they change, same eye."""
    for name in FARS:
        for kind in ("near", "far"):
            k.reset()
            pieces = list(q.build(name).values()) if kind == "near" else build_fars(name)
            if name == "space_station":
                for ob in list(q.build("space_station_ring").values()) if kind == "near" else build_fars("space_station_ring"):
                    ob.location = WHEEL
            source = SAME.get(f"{name}_glow_far")
            if kind == "far" and source:
                model = next(m for m in sorted(BUILD, key=len, reverse=True) if source.startswith(m + "_"))
                for piece, ob in q.build(model).items():
                    if f"{model}_{piece}" != source:
                        bpy.data.objects.remove(ob)
            space()
            snap(folder / f"far_{name}_{kind}", (-300, -560, 130), (0, 0, 0), 60)


SCENES = {"facts": facts_scene, "colliders": collider_scene, "fars": far_scene, "small": small_scene, "hole": hole_scene, "wrecks": wreck_scene, "station": station_scene, "count": count_scene}

if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in [a for a in arguments[1:] if a[0] != "-"]:
        k.reset()
        SCENES[name](folder, arguments)
