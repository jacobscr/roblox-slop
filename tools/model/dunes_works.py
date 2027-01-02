"""blender -b --factory-startup --python tools/model/dunes_works.py -- OUT_DIR [models] [--dry] [--sheet]

People and machines of Pink Dunes (tools/model/AUFTRAG7.md, package B). Blender (x, y, z) stands at Roblox (-x, z, y): front is -Y = world
north, world east is -X, the wind comes from the west (+X). One mesh per material, `<model>_<material>`, at most three per model.
Writes the JSON models, world/anchors/dunes_b.json (boxes and named points) and look.jpg of this run; `--sheet` puts all pictures into sheet.jpg.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import dunes_life as L
from dunes_life import (V, UP, TAU, EAST, mix, rgb, polar, box, rod, beam, hang, put, mat, tint, cloth, lathe, make, recolor, worn, nz, smooth, log, mound, finish, k, o, s6, f,
                        METAL, WOOD, FABRIC, GLOW, ROCK, SAND, SAND_LIGHT, SAND_LOW, WALL, WALL_LIGHT, WALL_LOW, OCHRE, INDIGO, RUST, LINEN, DARK_WOOD, WOOD_LIGHT, WHITE, GREY, ORANGE, SOOT)
from quarter_village import anchor, collider, slope

STEEL, DARK, LAMP = o.C["steel"], o.C["metal_dark"], o.C["lamp"]
CREAM, BASALT, SALT = rgb(224, 186, 152), rgb(74, 70, 76), rgb(232, 226, 214)
BEDS = (rgb(178, 122, 92), rgb(200, 148, 112), rgb(164, 104, 78), rgb(214, 172, 136))
ANCHORS, EXTRA = {}, {}  # model -> boxes and points / more pictures: (eye, goal, lens)


# ---------------------------------------------------------------- helpers

def tilted(middle, size, turn, walk=False):
    """Box with any rotation: `turn` is a Blender matrix, `size` in its own axes."""
    s = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    r = s @ turn.to_3x3() @ s.transposed()
    angles = math.asin(max(-1, min(1, -r[1][2]))), math.atan2(r[0][2], r[2][2]), math.atan2(r[1][0], r[1][1])
    return collider(middle, size, [math.degrees(a) for a in angles], walk)


def line_box(a, b, wide, thick):
    """Box along a strut."""
    a, b = V(a), V(b)
    return tilted((a + b) / 2, (wide, thick, (b - a).length), (b - a).to_track_quat("Z", "Y").to_matrix())


def wear(p, q):
    """The windward side is sanded, rust runs down, dust lies in the corners."""
    q = mix(q, rgb(130, 78, 52), 0.5 * max(nz(p.x * 1.1, p.y * 1.1, p.z * 0.35 + 3) * 1.5 - 0.3, 0))
    return mix(q, SAND, 0.14 + 0.22 * max(nz(p.x * 0.6, p.y * 0.6, p.z * 0.6), 0))


def pile_of(at, wide, deep, low, high, rng, courses=4, tones=BEDS):
    """Foot of split stones: every course two or three stones, joints crossed, a little narrower to the top."""
    out, step_ = [], (high - low) / courses
    for n in range(courses):
        t = 1 - 0.07 * n
        w, d, z = wide * t, deep * t, low + (n + 0.5) * step_
        cut = rng.uniform(-0.12, 0.12)
        for s in (-1, 1):
            if n % 2:
                size, mid = (w, d * (0.5 - s * cut) - 0.04, step_ * 1.02), (0, s * d * (0.25 + s * cut / 2), 0)
            else:
                size, mid = (w * (0.5 - s * cut) - 0.04, d, step_ * 1.02), (s * w * (0.25 + s * cut / 2), 0, 0)
            out.append(s6.stone(V(at) + V(mid) + UP * z, size, rng, tones[n % len(tones)], (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-2, 2)), crook=0.06, amount=0.14))
    return out


def lattice(a, b, w0, w1, cells, color, thick=0.14, square=True):
    """Mast of four (or three) corner bars with rungs and one diagonal per field."""
    a, b = V(a), V(b)
    turn = (b - a).to_track_quat("Z", "Y").to_matrix()
    n = 4 if square else 3
    at = lambda i, c: a.lerp(b, c / cells) + turn @ (polar((i + 0.5) / n * TAU) * (w0 + (w1 - w0) * c / cells) * (0.7071 if square else 0.577))
    out = [beam(at(i, 0), at(i, cells), thick, color) for i in range(n)]
    for c in range(cells):
        for i in range(n):
            out.append(rod(at(i, c + 1), at((i + 1) % n, c + 1), thick * 0.38, mix(color, DARK, 0.3), 4))
            out.append(rod(at(i + (c % 2), c) if i + (c % 2) < n else at(0, c), at((i + 1 - (c % 2)) % n, c + 1), thick * 0.38, mix(color, DARK, 0.3), 4))
    return out


def streamer(p, long, wide, color, seed=0, fall=0.35, cells=7):
    """Strip of cloth that flies east."""
    rows = []
    for i in range(cells + 1):
        t = i / cells
        w = wide * (1 - 0.45 * t) / 2
        mid = V(p) + EAST * long * t + V((0, 0.16 * long * 0.3 * math.sin(t * 6 + seed), -fall * long * t * t + 0.05 * long * math.sin(t * 8 + seed * 2)))
        rows.append([mid + UP * w, mid - UP * w])
    return cloth(rows, 0.06, color)


def rope(a, b, sag=0.15, r=0.07, cells=6, color=LINEN):
    return hang(a, b, sag, r, color, 4, cells)


def rail(points, rng, high=3.3, r=0.13, knots=True):
    """Posts and two ropes; `points` stand on the deck. Returns wood, fabric, boxes."""
    wood, fabric, boxes = [], [], []
    pts = [V(p) for p in points]
    for p in pts:
        wood.append(log(p - UP * 0.5, p + UP * (high + 0.25), r, rng.randint(0, 99), sides=6))
        if knots:
            fabric.append(s6.wrap(p + UP * (high - 0.1), r, rng, 2, 0.06, sides=6))
    for a, b in zip(pts, pts[1:]):
        fabric += [rope(a + UP * h, b + UP * h, 0.12, 0.065, 4) for h in (high - 0.1, high * 0.52)]
        boxes.append(slope(a, b, 0.3, high, False, drop=-high) if abs(a.z - b.z) > 0.05 else tilted((a + b) / 2 + UP * high / 2, ((b - a).length, 0.3, high), Matrix.Rotation(math.atan2(b.y - a.y, b.x - a.x), 3, "Z")))
    return wood, fabric, boxes


def heap(at, r, high, seed, tones=(mix(SALT, GREY, 0.35), SALT, rgb(246, 242, 234))):
    """Cone of raked salt."""
    return mound(at, r, r * 0.92, high, 0.0, tones, seed, 4, 13)


# ---------------------------------------------------------------- bridge and landing field

def dn_bridge():
    """Hanging bridge along Y. Level at both ends (z = 0.15), 1.5 lower in the middle; the rims of the gorge are at y = +-27."""
    rng = random.Random(801)
    wood, rocks, fabric, boxes = [], [], [], []
    half, sag = 26.6, 1.5
    deck = lambda y: 0.15 - sag * (1 - min(abs(y) / half, 1) ** 2)
    main = lambda y: deck(y) + 3.1 + 6.0 * (abs(y) / half) ** 2.2
    step_ = 1.19
    n = int(2 * half / step_)
    for i in range(n + 1):  # planks, some newer, one short, one cracked
        y = -half + 2 * half * i / n
        tone = rng.choice((DARK_WOOD, mix(DARK_WOOD, WOOD_LIGHT, 0.4), mix(DARK_WOOD, WOOD_LIGHT, 0.65), rgb(150, 124, 98)))
        w = 3.55 + rng.uniform(-0.12, 0.14)
        ob = box((0, 0, 0), (w * 2, step_ - 0.16, 0.2), tint(tone, rng, 0.1), (0, rng.uniform(-0.6, 0.6), rng.uniform(-1.0, 1.0)), bevel=0, crook=0.06, seed=i)
        slope_ = math.atan2(deck(y + 0.1) - deck(y - 0.1), 0.2) if abs(y) < half - 0.1 else 0
        wood += put([ob], (rng.uniform(-0.1, 0.1), y, deck(y) - 0.1), pitch=math.degrees(slope_))
    line = lambda fn, x, lift, cells=22: [V((x if not callable(x) else x(y), y, fn(y) + lift)) for y in [-half + 2 * half * i / cells for i in range(cells + 1)]]
    for s in (-1, 1):
        fabric.append(k.tube([(*p, 0.16) for p in line(deck, s * 2.5, -0.33)], LINEN, sides=5, steps=1))  # carrying ropes
        bow = lambda y, s=s: s * (3.75 + 0.35 * (abs(y) / half) ** 2)
        fabric.append(k.tube([(*p, 0.17) for p in line(main, bow, 0)], mix(LINEN, DARK_WOOD, 0.25), sides=6, steps=1))
        fabric.append(k.tube([(*p, 0.07) for p in line(deck, lambda y, s=s: s * 3.7, 1.55)], LINEN, sides=4, steps=1))
        for i in range(17):  # hangers go round the plank ends
            y = -half + 2 * half * (i + 0.5) / 17
            fabric.append(rod((bow(y), y, main(y)), (s * 3.45, y, deck(y) - 0.3), 0.06, tint(LINEN, rng, 0.14), 4))
            if i % 2:
                fabric.append(s6.wrap(V((bow(y), y, main(y))), 0.16, rng, 2, 0.06, (0, 1, 0), sides=6))
    for e in (-1, 1):  # portals
        y = e * 27.6
        tops = []
        for s in (-1, 1):
            rocks += pile_of((s * 4.9, y + e * 0.2, 0), 2.5, 2.9, -4, 2.2, rng, 5)
            foot, top = V((s * 4.9, y, 1.2)), V((s * 4.3, y, 10.4))
            wood.append(log(foot, top, 0.52, 5 + s + e, sides=8, thin=0.8))
            tops.append(top)
            fabric += [s6.wrap(foot.lerp(top, 0.865), 0.47, rng, 4, 0.13, top - foot, sides=8), s6.wrap(foot.lerp(top, 0.3), 0.52, rng, 3, 0.1, top - foot, sides=8)]
            shore = V((s * 4.9, e * 31.0, 0.2))  # the rope runs on to a stone ashore
            fabric.append(rope(foot.lerp(top, 0.87), shore + UP * 0.9, 0.1, 0.16, 4, mix(LINEN, DARK_WOOD, 0.25)))
            rocks.append(s6.stone(shore - UP * 0.3, (1.7, 1.6, 3.2), rng, BASALT, (4 * e, 0, rng.uniform(-9, 9)), crook=0.12))
            fabric.append(s6.wrap(shore + UP * 0.95, 0.78, rng, 2, 0.13, sides=8))
            boxes += [collider((s * 4.9, y + e * 0.2, -0.9), (2.5, 2.9, 6.2)), line_box(foot, top, 1.0, 1.0), collider(shore - UP * 0.3, (1.7, 1.6, 3.2))]
        wood += [log(tops[0] + V((-1.5, 0, -0.6)), tops[1] + V((1.5, 0, -0.5)), 0.36, 8 + e, sides=7, thin=0.95), log(tops[0] + V((-0.5, 0, -2.1)), tops[1] + V((0.5, 0, -2.0)), 0.22, 18 + e, sides=6)]
        fabric += [s6.wrap(tops[i] - UP * 0.55, 0.46, rng, 2, 0.12, (1, 0, 0), sides=7) for i in (0, 1)]
        for i, (x, tone) in enumerate(((-3.0, RUST), (-1.1, LINEN), (1.0, OCHRE), (2.9, INDIGO))):
            fabric.append(streamer((x, y, 9.35), 1.7 + 0.3 * (i % 2), 0.55, tone, i + e, 0.45, 5))
        rocks += [s6.stone((x, e * 28.9, -0.42), (w, 4.3, 1.1), rng, BEDS[i % 4], (0, 0, rng.uniform(-1, 1)), crook=0.04) for i, (x, w) in enumerate(((-2.35, 2.5), (0.05, 2.3), (2.4, 2.4)))]  # threshold
        boxes.append(collider((0, e * 28.85, -0.4), (7.3, 4.5, 1.1), walk=True))
    cells = 12
    ys = [-half + 2 * half * i / cells for i in range(cells + 1)]
    for a, b in zip(ys, ys[1:]):
        boxes.append(slope((0, a, deck(a)), (0, b, deck(b)), 7.2, 0.5, True, 0.06))
        boxes += [slope((s * 3.75, a, deck(a)), (s * 3.75, b, deck(b)), 0.3, 3.4, False, drop=-3.4) for s in (-1, 1)]
    ANCHORS["dn_bridge"] = {"anchors": {"north": anchor((0, -31, 0.15), (0, 1, 0)), "south": anchor((0, 31, 0.15), (0, -1, 0)), "middle": anchor((0, 0, deck(0)))}, "colliders": boxes,
                            "note": "Runs along Z. Ground at both ends level with the origin from |z| = 26.5 on, gorge between. Free underneath from y = -2.2."}
    EXTRA["dn_bridge"] = [((0, -31.5, 5.1), (0, 10, 1.5), 24)]
    o.dust(rocks, -1, 1.2, amount=0.5)
    return finish(mat(WOOD, wood) + rocks + mat(FABRIC, fabric), reach=1.2)


def dn_pad():
    """Landing field. Ring of stone, deck of plates, three towers outside: fuel (west), flood lights (south), wind sock (east). Ramp to the north (-Y)."""
    rng = random.Random(802)
    m, rocks, glow, boxes = [], [], [], []
    top = 1.2
    ring = lambda r, a, z: V((math.cos(a) * r, math.sin(a) * r, z))
    n = 30
    for i in range(n):  # stone ring
        a0, a1 = (i + 0.02) / n * TAU, (i + 0.98) / n * TAU
        h = top + rng.uniform(-0.03, 0.02)
        rows = [[ring(r, a, z) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))] for r0, r1, z in ((14.5, 17.0, -1.2), (14.5, 17.0, h - 0.14), (14.62, 16.84, h))]
        faces = [(j * 4 + q, j * 4 + (q + 1) % 4, (j + 1) * 4 + (q + 1) % 4, (j + 1) * 4 + q) for j in (0, 1) for q in range(4)] + [(8, 9, 10, 11)]
        tone = tint(rng.choice(BEDS), rng, 0.12)
        rocks.append(make([p for r in rows for p in r], faces, tone, [mix(tone, SAND, 0.4)] * 4 + [worn(tone)] * 4 + [tone] * 4, name="Wedge", face_out=(0, 0, 1)))
        b = rocks[-1].data  # open below: outside must look out
        if sum(p.normal.dot(p.center - V((*(ring(15.7, (a0 + a1) / 2, 0.3)),))) * p.area for p in b.polygons) < 0:
            b.flip_normals()
    mat(ROCK, rocks)
    m.append(s6.sheet([ring(14.6, i / 36 * TAU, top - 0.1) for i in range(36)], DARK))
    for r0, r1, count, tone in ((0.0, 3.6, 6, STEEL), (3.6, 9.0, 12, GREY), (9.0, 14.5, 18, WHITE)):  # plates
        for i in range(count):
            a0, a1, am = i / count * TAU, (i + 1) / count * TAU, (i + 0.5) / count * TAU
            pts = [ring(r0, a0, top - 0.11), ring(r1, a0, top - 0.11), ring(r1, am, top - 0.11), ring(r1, a1, top - 0.11)] + ([ring(r0, a1, top - 0.11), ring(r0, am, top - 0.11)] if r0 > 4 else [ring(r0, a1, top - 0.11)] if r0 else [])
            c = tint(mix(tone, GREY, rng.choice((0, 0, 0.3, 0.5))), rng, 0.07)
            m.append(o.panel(pts, c, 0.11, 0.05, 0.05, 0.2, out=UP))
    for i in range(24):  # circle one may land in, dashes of worn orange
        a0, a1 = (i + 0.14) / 24 * TAU, (i + 0.86) / 24 * TAU
        pts = [ring(11.7, a0, top + 0.02), ring(12.3, a0, top + 0.02), ring(12.3, a1, top + 0.02), ring(11.7, a1, top + 0.02)]
        m.append(make(pts, [(0, 1, 2, 3)], tint(ORANGE, rng, 0.15), face_out=UP))
    for a in (0, 90, 180, 270):  # cross in the middle
        t = math.radians(a)
        side = polar(t + math.pi / 2)
        m.append(make([polar(t) * r + side * s + UP * (top + 0.02) for r, s in ((4.2, -0.35), (7.6, -0.35), (7.6, 0.35), (4.2, 0.35))], [(0, 1, 2, 3)], tint(ORANGE, rng, 0.1), face_out=UP))
    def burnt(p, c):
        r = math.hypot(p.x, p.y)
        c = wear(p, c)
        t = max(1 - r / 8.5, 0) * (0.75 + 0.7 * nz(math.atan2(p.y, p.x) * 2.2, r * 0.12, 4)) + 0.3 * max(nz(p.x * 0.3, p.y * 0.3, 9), 0) * (r < 13)
        return mix(mix(c, SAND, 0.45 * smooth((r - 11.5) / 3.5) * smooth(0.5 + nz(p.x * 0.3, p.y * 0.3, 2))), SOOT, min(max(t, 0), 0.8))
    recolor(m, burnt)
    for i in range(8):  # lamps in the stone ring
        a = (i + 0.5) / 8 * TAU
        p = ring(15.75, a, top)
        m += put([lathe([(0.48, -0.1), (0.48, 0.12), (0.34, 0.2), (0.3, 0.14), (0, 0.14)], STEEL, 8)], p)
        glow += mat(GLOW, put([lathe([(0.27, 0.15), (0.2, 0.27), (0, 0.3)], LAMP, 8)], p))
    tw = len(m)
    # ramp
    for s in (-1, 1):
        m += [beam((s * 4.0, -23.3, -0.15), (s * 4.0, -16.9, top - 0.05), 0.34, ORANGE, 0.5), beam((s * 2.0, -21, 0.1), (s * 2.0, -21, -1), 0.3, DARK)]
    for i in range(3):
        y0, y1 = -23.2 + 2.1 * i, -23.2 + 2.1 * (i + 1)
        z = lambda y: (y + 23.2) / 6.3 * top
        m.append(o.panel([(-3.8, y0, z(y0) - 0.1), (3.8, y0, z(y0) - 0.1), (3.8, y1, z(y1) - 0.1), (-3.8, y1, z(y1) - 0.1)], tint(GREY, rng, 0.08), 0.12, 0.03, 0.04, 0.2, out=UP))
        m += [box((0, y0 + q, z(y0 + q) + 0.05), (7.2, 0.14, 0.1), STEEL, (math.degrees(math.atan(top / 6.3)), 0, 0), bevel=0) for q in (0.55, 1.5)]
    # fuel tower in the west
    c = V((math.cos(0.42) * 22.6, math.sin(0.42) * 22.6, 0))
    yaw = math.degrees(0.42) + 90
    t = []
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        t += [beam((x * 2.6, y * 2.6, -1.2), (x * 2.0, y * 2.0, 6.2), 0.34, GREY), box((x * 2.55, y * 2.55, 0.1), (1.3, 1.3, 0.3), DARK, bevel=0.06)]
        t += [rod((x * 2.5, y * 2.5, 0.6), (-y * 2.05, x * 2.05, 5.0), 0.09, STEEL, 5)]
    for z, w in ((5.0, 2.1),):
        t += [beam((a[0] * w, a[1] * w, z), (b[0] * w, b[1] * w, z), 0.28, GREY) for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))]
    skin = [(0, 3.7, GREY), (1.3, 3.9, GREY), (2.3, 4.7, WHITE), (2.3, 6.0, WHITE), (2.48, 6.05, GREY), (2.48, 6.4, GREY), (2.3, 6.45, WHITE), (2.3, 8.3, WHITE), (2.31, 8.32, ORANGE), (2.31, 9.3, ORANGE), (2.3, 9.32, WHITE), (2.3, 11.3, WHITE), (2.48, 11.35, GREY), (2.48, 11.7, GREY), (2.3, 11.75, WHITE), (2.3, 12.4, WHITE), (1.5, 13.4, WHITE), (0.5, 13.8, GREY), (0.5, 14.3, GREY), (0.18, 14.4, DARK), (0.18, 15.7, DARK), (0.34, 15.72, ORANGE), (0.34, 16.0, ORANGE), (0, 16.0, ORANGE)]
    t.append(lathe([(r, z) for r, z, _ in skin], WHITE, 16, [q for _, _, q in skin]))
    t += o.bolts([polar(i / 12 * TAU) * 2.4 + UP * z for z in (6.4, 11.7) for i in range(12)], UP, 0.09)
    t += [rod((s * 0.5, 2.95, -0.8), (s * 0.5, 2.6, 13.2), 0.08, GREY, 5) for s in (-1, 1)] + [rod((-0.5, 2.93 - 0.35 * i / 13, 0.6 + i), (0.5, 2.93 - 0.35 * i / 13, 0.6 + i), 0.06, STEEL, 4) for i in range(13)]
    t += [o.tube([(0, 0, 3.8), (0, 0, 2.6), (0, -1.2, 2.2), (0, -2.0, 2.2)], 0.28, GREY, 8), box((0, -2.3, 1.9), (1.5, 0.9, 2.0), WHITE, bevel=0.08, edge=True), box((0, -2.3, 0.45), (0.9, 0.6, 1.2), DARK, bevel=0), rod((0, -2.85, 2.3), (0, -2.7, 2.3), 0.3, ORANGE, 8)]
    t.append(o.tube([(0.5, -2.7, 1.6), (0.9, -3.4, 0.5), (1.6, -4.4, 0.16), (1.0, -5.4, 0.16), (0.3, -5.9, 0.9), (0.2, -6.6, 1.4)], 0.17, o.C["rubber"], 6))
    m += put(t, c, yaw=yaw - 180)
    boxes += [tilted(c + UP * 9.0, (4.2, 4.2, 10.6), Matrix.Rotation(math.radians(yaw), 3, "Z")), tilted(c + UP * 1.9, (5.6, 5.6, 4.6), Matrix.Rotation(math.radians(yaw), 3, "Z"))]
    # flood lights in the south
    c = V((math.cos(1.85) * 21.4, math.sin(1.85) * 21.4, 0))
    m += lattice(c - UP * 1.2, c + UP * 11.6, 2.7, 1.3, 6, GREY, 0.2) + [box(c + UP * 0.05, (3.2, 3.2, 0.5), DARK, bevel=0.08), box(c + UP * 11.7, (2.0, 2.0, 0.24), STEEL, bevel=0.04)]
    look = -c.normalized()
    side = V((-look.y, look.x, 0))
    m.append(beam(c + UP * 12.4 - side * 2.2, c + UP * 12.4 + side * 2.2, 0.24, GREY))
    m.append(rod(c + UP * 11.7, c + UP * 13.6, 0.12, DARK, 6))
    for q in (-1.7, 0, 1.7):
        p = c + UP * (12.4 + 0.1 * abs(q)) + side * q + look * 0.45
        lamp = [lathe([(0.3, -0.5), (0.5, -0.45), (0.72, 0.1), (0.8, 0.14), (0.8, 0.3), (0.66, 0.3), (0.6, 0.16), (0, 0.16)], WHITE, 10, [DARK, DARK, WHITE, ORANGE, ORANGE, GREY, GREY, GREY])]
        pane = mat(GLOW, lathe([(0.58, 0.2), (0, 0.24)], LAMP, 10))
        turn = (look - UP * 0.55 + side * -q * 0.1).to_track_quat("Z", "Y").to_matrix().to_4x4()
        for ob in lamp + pane:
            ob.data.transform(Matrix.Translation(p) @ turn)
        m += lamp
        glow += pane
    m += [box(c + look * 1.6 + UP * 1.7, (1.2, 0.7, 1.7), WHITE, (0, 0, math.degrees(math.atan2(look.y, look.x)) + 90), bevel=0.06, edge=True), o.tube([c + look * 1.6 + UP * 0.9, c + look * 2.2 + UP * 0.12, c + look * 4.3 + UP * 0.5], 0.1, o.C["rubber"], 5)]
    boxes.append(tilted(c + UP * 6.0, (2.3, 2.3, 13.0), Matrix.Rotation(0, 3, "Z")))
    # wind sock in the east
    c = V((math.cos(2.95) * 20.6, math.sin(2.95) * 20.6, 0))
    m += [rod(c - UP * 1.2, c + UP * 13.9, 0.2, GREY, 8, 0.12), lathe([(0.9, -0.4), (0.9, 0.3), (0.5, 0.5), (0.25, 1.3)], DARK, 8), ]
    put(m[-1:], c)
    for a in (0.6, 2.7, 4.8):
        peg = c + polar(a) * 3.0
        m += [rod(c + UP * 9.0, peg, 0.045, STEEL, 4), rod(peg - UP * 0.9, peg + UP * 0.35, 0.12, ORANGE, 5)]
    rows, paints = [], []
    for i in range(9):
        t_ = i / 8
        mid = c + UP * (13.2 - 1.9 * t_ ** 1.7 + 0.12 * math.sin(t_ * 9)) + EAST * (0.45 + 5.3 * t_) + V((0, 0.35 * math.sin(t_ * 5), 0))
        r = 0.95 * (1 - 0.55 * t_)
        rows.append([mid + V((0.25 * math.sin(a) * t_, math.cos(a) * r, math.sin(a) * r)) for a in [q / 9 * TAU for q in range(9)]])
        paints += [ORANGE if i // 2 % 2 == 0 else WHITE] * 9
    verts = [p for r in rows for p in r]
    faces = [(i * 9 + q, i * 9 + (q + 1) % 9, (i + 1) * 9 + (q + 1) % 9, (i + 1) * 9 + q) for i in range(8) for q in range(9)]
    sock = make(verts, faces, ORANGE, paints, face_out=(0, 0, 0.0001), name="Sock")
    if sum((p.center - c - UP * 12.6).dot(V((0, p.normal.y, p.normal.z))) for p in sock.data.polygons) < 0:
        sock.data.flip_normals()
    inner = sock.copy()
    inner.data = sock.data.copy()
    inner.data.flip_normals()
    bpy.context.scene.collection.objects.link(inner)
    recolor(inner, lambda p, q: mix(q, SOOT, 0.4))
    for v in inner.data.vertices:
        v.co += (V((v.co.x, c.y, c.z + 12.7)) - v.co).normalized() * 0.04
    m += [sock, inner] + [k.tube([(*(rows[0][q % 9]), 0.06) for q in range(10)], STEEL, sides=4, steps=1), rod(c + UP * 13.2, rows[0][2], 0.05, STEEL, 4), rod(c + UP * 12.6, rows[0][7], 0.05, STEEL, 4)]
    boxes += [collider(c + UP * 7, (0.6, 0.6, 14)), collider(c + UP * 0.3, (1.6, 1.6, 1.2))]
    recolor(m[tw:], wear)
    o.dust(m[tw:], -0.5, 1.6, amount=0.5)
    sand = [mound((-16.9, -4.5, -0.1), 1.6, 4.2, 0.95, 3.0, seed=2), mound((-15.5, 7.6, -0.1), 1.8, 2.6, 0.7, 2.5, seed=5)]
    boxes += [collider((0, 0, top / 2 - 0.4), (33.2, 7.4, top + 0.8), (0, a, 0), True) for a in range(0, 180, 25)][:8]
    boxes.append(slope((0, -23.3, 0), (0, -16.6, top), 7.8, 0.6))
    ANCHORS["dn_pad"] = {"anchors": {"land": anchor((0, 0, top), (0, -1, 0)), "stand": anchor((0, -14.5, top), (0, -1, 0)), "exit": anchor((0, -25, 0), (0, -1, 0)), "lamp": anchor((math.cos(1.85) * 20.5, math.sin(1.85) * 20.5, 12.4)), "fuel": anchor((math.cos(0.42) * 18.2, math.sin(0.42) * 18.2, 0))}, "colliders": boxes,
                         "note": "Ramp to world north. Level ground to radius 26 (fuel west, lights south, sock east). Free circle radius 12, orange dashes."}
    return finish(mat(METAL, m) + rocks + glow + sand, reach=1.8)


def dn_kite_post():
    """Start and arrival of rope slides. A frame of mast and post carries the pulley over the middle; the stair comes from behind."""
    rng = random.Random(803)
    wood, rocks, fabric, boxes = [], [], [], []
    top = 12.0
    for x in (-4.5, 4.5):  # legs
        for y in (-4.5, 4.5):
            wood.append(log((x * 1.14, y * 1.1, -2.5), (x, y, top - 0.9), 0.42, round(x + 2 * y), sides=7))
            rocks.append(s6.stone((x * 1.13, y * 1.09, -0.4), (1.9, 1.8, 1.8), rng, rng.choice(BEDS), crook=0.08))
            boxes.append(line_box((x * 1.14, y * 1.1, -1), (x, y, top - 0.5), 0.9, 0.9))
        wood += [log((x * 1.1, -4.8, 1.6), (x, 4.6, top - 2.4), 0.2, 30 + round(x), WOOD_LIGHT, 6), log((x * 1.1, 4.8, 1.6), (x * 1.02, -4.6, top - 2.4), 0.2, 33 + round(x), sides=6)]
        fabric.append(s6.wrap(V((x * 1.06, 0, 5.6)), 0.3, rng, 3, 0.09, (0, 0.6, 0.6), sides=7))
        wood.append(log((x, -5.5, top - 0.62), (x, 5.5, top - 0.62), 0.33, 40 + round(x), sides=7))
    wood += [log((-4.9, 4.55, 2.0), (4.5, 4.5, top - 2.2), 0.19, 37, sides=6)]
    wood += [log((-5.3, y, top - 1.15), (5.3, y, top - 1.15), 0.26, 50 + y, sides=6) for y in (-4, 0, 4)]
    for i in range(11):
        y = -4.55 + 0.91 * i
        wood.append(s6.board((-5.05 + rng.uniform(-0.15, 0.1), y, top - 0.12), (5.05 + rng.uniform(-0.1, 0.15), y, top - 0.12), 0.84, 0.24, rng, rng.choice((DARK_WOOD, mix(DARK_WOOD, WOOD_LIGHT, 0.5), mix(DARK_WOOD, WOOD_LIGHT, 0.75)))))
    boxes.append(collider((0, 0, top - 0.5), (10.2, 10.2, 1.0), walk=True))
    # mast on the windward side, short post in the lee, beam between them
    mast, low = V((6.5, -3.0, 0)), V((-6.5, -3.0, 0))
    rocks += pile_of(mast, 3.4, 3.2, -2.5, 2.6, rng, 5) + pile_of(low, 2.6, 2.4, -2.5, 1.3, rng, 4)
    wood += [log(mast + UP * 1.5, mast + V((0.25, 0, 18.5)), 0.66, 3, sides=9, thin=0.82), log(mast + V((0.55, 0.45, 15.0)), mast + V((0.2, 0.1, 29.6)), 0.42, 4, sides=8, thin=0.55)]
    fabric += [s6.wrap(mast + V((0.35, 0.2, z)), 0.72, rng, 5, 0.13, sides=9) for z in (15.8, 17.8)]
    wood.append(log(low + UP * 0.5, low + UP * 21.6, 0.5, 6, sides=8, thin=0.8))
    wood += [log(mast + V((1.2, 0, 20.6)), low + V((-1.2, 0, 20.4)), 0.4, 7, sides=8, thin=0.95), log(mast + V((0.1, 0, 17.6)), (3.1, -3.0, 20.5), 0.2, 8, sides=6), log(low + UP * 17.6, (-3.1, -3.0, 20.4), 0.2, 9, sides=6)]
    fabric += [s6.wrap(p, 0.5, rng, 3, 0.13, (1, 0, 0), sides=8) for p in (mast + UP * 20.6, low + UP * 20.42)]
    boxes += [collider(mast + UP * 0.05, (3.4, 3.2, 5.2)), collider(low - UP * 0.6, (2.6, 2.4, 3.8)), collider(mast + UP * 15.5, (1.3, 1.3, 28)), collider(low + UP * 11, (1.0, 1.0, 21)), collider((0, -3.0, 20.5), (13, 0.8, 0.8))]
    # pulley of wood with a groove, two cheeks, hung in a rope strop
    hub = V((0, -3.0, 18.9))
    wheel = lathe([(0, -0.22), (0.85, -0.22), (0.92, -0.16), (0.66, 0), (0.92, 0.16), (0.85, 0.22), (0, 0.22)], WOOD_LIGHT, 16, [DARK_WOOD, WOOD_LIGHT, WOOD_LIGHT, DARK_WOOD, WOOD_LIGHT, WOOD_LIGHT, DARK_WOOD])
    wood += put([wheel], hub, roll=90) + [box(hub + V((s * 0.36, 0, 0.35)), (0.16, 0.8, 2.3), DARK_WOOD, bevel=0.04) for s in (-1, 1)] + [rod(hub - V((0.6, 0, 0)), hub + V((0.6, 0, 0)), 0.13, rgb(162, 118, 62), 7), box(hub + UP * 1.35, (0.9, 0.7, 0.26), DARK_WOOD, bevel=0.03)]
    fabric += [s6.wrap((0, -3.0, 20.48), 0.42, rng, 3, 0.1, (1, 0, 0), sides=8), rod(hub + UP * 1.3, (0, -3.0, 20.3), 0.14, LINEN, 6)]
    # stays against the wind, go down in front and behind, clear of the rope
    for p in ((10.5, -10.5), (11.5, 5.5)):
        peg = V((*p, 0))
        out = (peg - V((mast.x, mast.y, 0))).normalized()
        fabric += [rope(mast + V((0.3, 0, 25)), peg + UP * 0.4, 0.5, 0.09, 8), s6.wrap(peg + UP * 0.35, 0.2, rng, 2, 0.08, sides=6)]
        wood.append(log(peg - out * 0.4 - UP * 1.4, peg + out * 0.25 + UP * 0.9, 0.2, round(p[1]), WOOD_LIGHT, 6))
    fabric.append(s6.wrap(mast + V((0.28, 0.1, 25)), 0.34, rng, 3, 0.1, sides=7))
    # kite of cloth, tied to the mast head, stands in the wind
    head = mast + V((0.2, 0.1, 29.3))
    cx, cz = head.x - 3.9, head.z - 1.6
    pts = {(0, 0): (0.6, 0), (1, 0): (0, 2.1), (0, 1): (0, -2.1), (1, 1): (-4.3, 0)}
    rows = []
    for i in range(6):
        row = []
        for j in range(6):
            u, w = i / 5, j / 5
            x = sum(pts[a, b][0] * (u if a else 1 - u) * (w if b else 1 - w) for a in (0, 1) for b in (0, 1)) * 1.1
            z = sum(pts[a, b][1] * (u if a else 1 - u) * (w if b else 1 - w) for a in (0, 1) for b in (0, 1)) * 1.25
            row.append(V((cx + 2.9 + x, head.y - 0.5 - 0.5 * math.sin(u * 3.1) * math.sin(w * 3.1) + 0.28 * x, cz + z)))
        rows.append(row)
    fabric.append(cloth(rows, 0.09, RUST, lambda a, b: mix(LINEN, SAND, 0.3) if abs(a - b) < 0.11 else RUST if a > b else mix(RUST, OCHRE, 0.55)))
    wood += [rod(rows[0][0] + V((0, 0.12, 0)), rows[5][5] + V((0, 0.12, 0)), 0.08, WOOD_LIGHT, 5), rod(rows[0][5] + V((0, 0.16, 0)), rows[5][0] + V((0, 0.16, 0)), 0.08, WOOD_LIGHT, 5)]
    fabric += [rope(head, rows[0][0], 0.05, 0.06, 2), rope(head - UP * 2.6, rows[0][5], 0.1, 0.05, 3)]
    tail = [rows[5][5] + EAST * 5.6 * t + V((0, 0.5 * math.sin(t * 6), -2.2 * t * t + 0.5 * math.sin(t * 7))) for t in [i / 9 for i in range(10)]]
    fabric.append(k.tube([(*p, 0.05) for p in tail], LINEN, sides=4, steps=1))
    for i in (2, 4, 6, 8):
        for s in (-1, 1):
            fabric.append(make([tail[i], tail[i] + V((-0.15, 0.1, s * 0.65)), tail[i] + V((0.3, 0.1, s * 0.6))], [(0, 1, 2)], (INDIGO, OCHRE)[i // 2 % 2], face_out=(0, -1, 0)))
            fabric.append(make([tail[i], tail[i] + V((-0.15, 0.13, s * 0.65)), tail[i] + V((0.3, 0.13, s * 0.6))], [(0, 1, 2)], (INDIGO, OCHRE)[i // 2 % 2], face_out=(0, 1, 0)))
    # stair
    a, b = V((0, 25.4, 0)), V((0, 5.0, top))
    steps = 17
    for s in (-1, 1):
        wood.append(beam(a + V((s * 2.85, 0.6, -0.95)), b + V((s * 2.85, 0, -0.55)), 0.3, DARK_WOOD, 0.75, crook=0.05))
        wood.append(log((s * 3.0, 15.2, -2.5), (s * 2.9, 15.2, 5.3), 0.32, 60 + s, sides=7))
        rocks.append(s6.stone((s * 3.0, 15.2, -0.4), (1.5, 1.4, 1.5), rng, rng.choice(BEDS), crook=0.08))
        w, c, bx = rail([a.lerp(b, t) + V((s * 2.95, 0, -0.05)) for t in (0.04, 0.35, 0.67, 0.985)], rng)
        wood, fabric, boxes = wood + w, fabric + c, boxes + bx
    wood.append(log((-3.0, 15.2, 0.8), (3.0, 15.2, 4.6), 0.17, 66, WOOD_LIGHT, 6))
    for i in range(steps):
        p = a.lerp(b, (i + 0.5) / steps)
        wood.append(s6.board(p + V((-3.05, 0, -0.1)), p + V((3.05, 0, -0.1)), 1.1, 0.2, rng, rng.choice((DARK_WOOD, WOOD_LIGHT, mix(DARK_WOOD, WOOD_LIGHT, 0.5)))))
    boxes.append(slope(a, b, 6.2, 0.6, extra=0.3))
    rocks.append(s6.stone((0, 26.0, -0.45), (6.4, 1.9, 1.1), rng, BEDS[1], (0, 0, 1), crook=0.05))
    for s in (-1, 1):  # railing leaves the stair and the way out free
        for pts_ in ([(s * 3.3, 4.85, top), (s * 4.85, 4.85, top), (s * 4.85, 0.2, top), (s * 4.85, -4.85, top), (s * 3.3, -4.85, top)],):
            w, c, bx = rail(pts_, rng)
            wood, fabric, boxes = wood + w, fabric + c, boxes + bx
    fabric.append(s6.coil((-3.3, 2.9, top), 0.8, rng, 3, 0.12, LINEN))
    fabric += [streamer((x, -3.0, 20.0), 1.6, 0.5, tone, x, 0.5, 5) for x, tone in ((3.6, LINEN), (-2.4, INDIGO), (-4.4, OCHRE))]
    o.dust(rocks + wood, -1, 1.3, amount=0.5)
    ANCHORS["dn_kite_post"] = {"anchors": {"rope": anchor(hub - UP * 0.95, (0, -1, 0)), "stand": anchor((0, 0, top), (0, -1, 0)), "exit": anchor((0, 27.5, 0), (0, 1, 0)), "kite": anchor(rows[2][2])}, "colliders": boxes,
                               "note": "The rope leaves or arrives over the front (-Z) between the rails (6.6 wide); the stair comes down to the back (+Z). Stays end at (-10.5, -10.5) and (-11.5, 5.5)."}
    return finish(mat(WOOD, wood) + rocks + mat(FABRIC, fabric), reach=1.4)


def dn_lantern():
    """Lantern of pierced clay on a split stone; the flame bowl stands inside."""
    rng = random.Random(804)
    rocks = [s6.stone((0, 0, -0.1), (1.9, 1.8, 1.9), rng, BASALT, (0, 1, 12), crook=0.08), s6.stone((0.03, 0, 1.15), (1.55, 1.5, 0.75), rng, BEDS[1], (1, -1, -8), crook=0.07), s6.stone((0, 0.02, 1.64), (1.95, 1.9, 0.3), rng, BEDS[3], (0, 0, 20), crook=0.05)]
    outer = [(0.62, 1.78), (0.78, 1.84), (0.98, 2.2), (1.08, 2.7), (1.04, 3.2), (0.86, 3.68), (0.62, 3.98), (0.44, 4.12)]
    inner = [(r - 0.16, z) for r, z in outer[::-1]]
    body = lathe([(0.0, 1.78)] + outer + inner[:-1] + [(0.5, 1.95), (0.0, 1.95)], WALL, 20)
    tools = []
    for row, (z, r) in enumerate(((2.3, 0.15), (2.74, 0.19), (3.2, 0.15), (3.6, 0.11))):
        for i in range(8):
            a = (i + 0.5 * (row % 2)) / 8 * TAU
            p = polar(a)
            tools.append(rod(p * 0.55 + UP * z, p * 1.35 + UP * z, r, WALL, 4 if row % 2 == 0 else 6))
    cutter = k.keep(tools, name="Cutter")
    b = body.modifiers.new("Holes", "BOOLEAN")
    b.operation, b.object, b.solver = "DIFFERENCE", cutter, "EXACT"
    k._select([body])
    bpy.ops.object.modifier_apply(modifier=b.name)
    bpy.data.objects.remove(cutter)
    def clay(p, _):
        r = math.hypot(p.x, p.y)
        c = mix(WALL, rgb(176, 104, 70), 0.55 + 0.4 * nz(p.x * 1.4, p.y * 1.4, p.z))
        c = mix(c, CREAM, 0.7) if abs(p.z - 2.0) < 0.12 or abs(p.z - 3.9) < 0.1 else c
        return mix(c, LAMP, 0.35) if r < 0.9 and p.z < 3.5 and r > 0.3 else c
    recolor(body, clay)
    lid = lathe([(0.3, 4.05), (0.74, 4.1), (0.78, 4.2), (0.5, 4.45), (0.2, 4.62), (0.14, 4.74), (0.24, 4.86), (0.16, 5.0), (0, 5.03)], WALL, 12, [WALL_LOW, rgb(150, 86, 62), rgb(188, 120, 84), rgb(168, 98, 70), rgb(168, 98, 70), WALL_LOW, rgb(188, 120, 84), rgb(188, 120, 84), CREAM])
    rocks += mat(ROCK, [body, lid])
    glow = mat(GLOW, lathe([(0.3, 1.96), (0.62, 2.1), (0.74, 2.6), (0.7, 3.1), (0.5, 3.6), (0, 3.8)], LAMP, 12, [ORANGE, mix(ORANGE, LAMP, 0.5), LAMP, mix(LAMP, (1, 1, 0.9), 0.3), LAMP, mix(ORANGE, LAMP, 0.5)]))
    rocks.append(mound((-0.3, 0, -0.06), 1.5, 1.35, 0.4, 0.9, seed=3, rings=4, sides=12))
    return finish(rocks + glow, reach=0.6)


def leaf_plate(points, color, out, thick=0.14, gap=0.05):
    """Plain sheet for far or dark places: 10 triangles."""
    mid = sum(points, V((0, 0, 0))) / len(points)
    pts = [p + (mid - p).normalized() * gap * 1.4 for p in points]
    way = (pts[1] - pts[0]).cross(pts[3] - pts[0]).normalized()
    way = way if way.dot(out) > 0 else -way
    n = len(pts)
    return make(pts + [p + way * thick for p in pts], [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], color, [mix(color, DARK, 0.5)] * n + [worn(color)] * 2 + [color] * (n - 2), face_out=way, name="Leaf")


def metal_rail(points, rng, high=3.3, color=ORANGE):
    """Tube railing; returns metal, boxes."""
    m, boxes, pts = [], [], [V(p) for p in points]
    for p in pts:
        m.append(rod(p - UP * 0.3, p + UP * high, 0.1, GREY, 4))
    for a, b in zip(pts, pts[1:]):
        m += [rod(a + UP * high, b + UP * high, 0.11, tint(color, rng, 0.1), 4), rod(a + UP * high * 0.5, b + UP * high * 0.5, 0.06, STEEL, 4)]
        boxes.append(slope(a, b, 0.3, high, False, drop=-high) if abs(a.z - b.z) > 0.05 else tilted((a + b) / 2 + UP * high / 2, ((b - a).length, 0.3, high), Matrix.Rotation(math.atan2(b.y - a.y, b.x - a.x), 3, "Z")))
    return m, boxes


def dn_hull():
    """The Fallen Hull. It came down nose first: nose in the salt, thrust frame, bells and exhaust pipe up in the sky, 14 degrees to the
    east. Half of its ring beam is still on, a piece lies beside. The salvage crew cut a door in the west, light the Engine Room and
    climb by a ramp of grating along the north side to an open deck, 20 high."""
    rng = random.Random(805)
    low, high, glow, boxes = [], [], [], []
    beam = lambda a, b, w, color, depth=None: globals()["beam"](a, b, w, color, depth, bevel=0)
    H = Matrix.Translation((6, 0, 0)) @ Matrix.Rotation(math.radians(-14), 4, "Y")
    at = lambda a, r, s: H @ V((math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, s))
    turn3 = lambda a: H.to_3x3() @ Matrix.Rotation(math.radians(a), 3, "Z")
    PROFILE = [(-9, 14.6), (4, 17.4), (13, 18.5), (21, 18.8), (29, 18.8), (37, 18.4), (40, 18.15), (48, 17.2), (56, 15.8)]
    radius = lambda s: float(np.interp(s, [q[0] for q in PROFILE], [q[1] for q in PROFILE]))
    sides = 20
    cos = math.cos(math.pi / sides)
    gone = {(5, 14), (5, 15), (6, 14), (6, 15), (6, 16), (7, 15), (3, 7), (4, 7), (4, 8), (2, 3), (6, 2), (1, 16)}
    dented = {(4, 9), (5, 13), (7, 16), (2, 4), (3, 8), (6, 17)}
    for row, ((s0, r0), (s1, r1)) in enumerate(zip(PROFILE, PROFILE[1:])):
        store = low if s1 <= 29 else high
        verts, faces = [], []  # dark body behind the plates
        for s, r in ((s0, r0), (s1, r1)):
            verts += [at((j - 0.5) * 18, r - 0.75, s) for j in range(sides)]
        for j in range(sides):
            if not (row < 2 and j == 0):
                faces.append((j, (j + 1) % sides, sides + (j + 1) % sides, sides + j))
        body = make(verts, faces, mix(DARK, SOOT, 0.45), name="Body", face_out=(0, 0, 1))
        if sum((p.center - H @ V((0, 0, (s0 + s1) / 2))).dot(p.normal) for p in body.data.polygons) < 0:
            body.data.flip_normals()
        store.append(body)
        for j in range(sides):
            if row == 0 and j == 0:
                continue
            a0, a1, am = (j - 0.5) * 18, (j + 0.5) * 18, j * 18
            if (row, j) in gone:  # frames and stringers show
                store += [beam(at(a, r0 - 0.4, s0), at(a, r1 - 0.4, s1), 0.4, STEEL) for a in (am, a1)]
                store += [beam(at(a0, radius(s) - 0.45, s), at(a1, radius(s) - 0.45, s), 0.36, mix(STEEL, ORANGE, 0.2)) for s in (s0 + (s1 - s0) * 0.33, s0 + (s1 - s0) * 0.67)]
                continue
            if row == 1 and j == 0:  # only above the door
                s0, r0 = 9.6, radius(9.6)
                store.append(make([at(a0, r0 - 0.5, s0), at(a1, r0 - 0.5, s0), at(a1, r1 - 0.5, s1), at(a0, r1 - 0.5, s1)], [(0, 1, 2, 3)], DARK, face_out=at(am, 30, s0) - at(am, 0, s0)))
            bump = rng.uniform(0.15, 0.3) if (row, j) in dented else 0
            quad = [at(a0, r0 + bump, s0), at(a1, r0, s0), at(a1, r1 + bump * 3, s1), at(a0, r1, s1)]
            s0, r0 = PROFILE[row]
            tone = ORANGE if row == 5 else mix(WHITE, GREY, rng.choice((0, 0.1, 0.25, 0.55))) if rng.random() > 0.08 else mix(GREY, ORANGE, 0.35)
            way_ = at(am, 30, s0) - at(am, 0, s0)
            store.append(o.panel(quad, tint(tone, rng, 0.06), 0.14, 0.05, 0.07, 0.3, out=way_) if row < 2 else leaf_plate([V(q) for q in quad], tint(tone, rng, 0.06), way_))
        if row:  # strap over the joint
            n0 = [at((j - 0.5) * 18, r, s) for s, r in ((s0 - 0.3, r0 + 0.1), (s0, r0 + 0.45), (s0 + 0.3, r0 + 0.1)) for j in range(sides)]
            skip = {0} if row == 1 else set()
            strap = make(n0, [(q * sides + j, q * sides + (j + 1) % sides, (q + 1) * sides + (j + 1) % sides, (q + 1) * sides + j) for q in range(2) for j in range(sides) if j not in skip], GREY, face_out=(0, 0, 1), name="Strap")
            if sum((p.center - H @ V((0, 0, s0))).dot(p.normal) for p in strap.data.polygons) < 0:
                strap.data.flip_normals()
            store.append(strap)
    for a, s, lit in ((72, 25, 0), (216, 25, 1), (252, 25, 1), (324, 34, 0), (18, 34, 0), (36, 17, 0), (306, 17, 0)):  # round windows
        t = H @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Translation((radius(s) * cos + 0.1, 0, s)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        ring = lathe([(1.5, 0), (1.5, 0.4), (1.2, 0.5), (1.05, 0.2)], GREY, 9, [STEEL, worn(GREY), GREY, DARK])
        pane = lathe([(1.08, 0.2), (0, 0.22)], LAMP if lit else rgb(40, 54, 60), 9)
        for ob in (ring, pane):
            ob.data.transform(t)
        (low if s < 29 else high).append(ring)
        (glow if lit else low if s < 29 else high).append(pane)
    # ---- top: thrust frame, three bells, exhaust pipe, fins
    top = [lathe([(15.0, 55.6), (16.5, 55.8), (16.5, 58.0), (15.2, 58.4), (11.0, 60.5), (4.0, 61.5), (0, 61.6)], GREY, 20, [DARK, GREY, worn(GREY), DARK, STEEL, DARK, DARK], start=-0.5)]
    for a in (90, 210, 330):
        bell = [(1.5, 60.0), (2.3, 62.6), (1.9, 63.4), (3.1, 65.4), (4.1, 68.0), (4.7, 71.0), (4.5, 71.1), (3.6, 67.6), (1.4, 63.8), (0, 63.6)]
        tones = [DARK, GREY, STEEL, rgb(150, 112, 92), rgb(120, 100, 98), worn(STEEL), SOOT, SOOT, SOOT, SOOT]
        ob = lathe(bell, STEEL, 12, tones)
        lean = {90: 0, 210: 6, 330: -3}[a]
        put([ob], (0, 0, -60))
        put([ob], (math.cos(math.radians(a)) * 7.6, math.sin(math.radians(a)) * 7.6, 60), yaw=a, roll=lean + 4)
        top.append(ob)
        for da in (-24, 24):
            p, q = [V((math.cos(math.radians(a + d)) * r, math.sin(math.radians(a + d)) * r, s)) for d, r, s in ((da, 13.5, 59.3), (da * 0.35, 8.9, 64.6))]
            top.append(rod(p, q, 0.3, GREY, 6))
    top += [o.tube([(0, 0, 61), (0, 0, 64.5), (2.5, 1.5, 65.5), (5.2, 3.0, 64), (5.5, 3.2, 61)], 0.55, rgb(150, 98, 70), 6, 2), lathe([(1.9, 61.2), (2.1, 61.6), (2.1, 63.4), (1.2, 64.2), (0, 64.3)], WHITE, 10)]
    pipe = [(16.5, 6.0, 44, 1.5), (18.9, 7.0, 47, 1.55), (19.3, 7.1, 53, 1.55), (17.0, 6.2, 60, 1.55), (14.8, 5.4, 66, 1.5), (14.2, 5.2, 74.2, 1.5)]
    top.append(k.tube(pipe, rgb(146, 104, 82), sides=9, steps=2))
    for s, x, y in ((54.5, 19.0, 7.0), (63.4, 15.7, 5.7), (70, 14.4, 5.3)):
        top.append(put([lathe([(1.5, -0.35), (1.95, -0.3), (1.95, 0.3), (1.5, 0.35)], GREY, 10)], (x, y, s))[0])
    top.append(put([lathe([(1.45, -0.2), (1.9, -0.1), (1.9, 0.5), (1.45, 0.5), (1.3, -1.2), (0, -1.2)], STEEL, 10, [STEEL, STEEL, ORANGE, SOOT, SOOT, SOOT])], (14.2, 5.2, 74.2))[0])
    top += [beam((14.0, 4.9, 60.8), (16.0, 5.8, 62.6), 0.5, DARK), beam((15.2, 5.6, 50.5), (18.2, 6.7, 50.5), 0.6, DARK)]
    for a, out in ((60, 1.0), (180, 1.0), (300, 0.45)):  # fins, one broke off
        shape = [(17.2, 41), (17.2 + 10.5 * out, 41 + 13 * out), (17.2 + 10.5 * out, 64 - 7 * (1 - out)), (15.4, 57.5)]
        if out < 1:
            shape = [(17.2, 41), (21.5, 46.5), (20.8, 50.0), (22.8, 52.0), (21.0, 58.3), (15.4, 57.5)]
        n = len(shape)
        verts = [(x, y, z) for y in (-0.45, 0.45) for x, z in shape]
        faces = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        fin = [make(verts, faces, mix(WHITE, GREY, 0.3))]
        inner = [(V((x, z)) - V((20.5 if out == 1 else 18.8, 52))) * 0.84 + V((20.5 if out == 1 else 18.8, 52)) for x, z in shape]
        for y in (-1, 1):
            fin.append(o.panel([(p.x, y * 0.45, p.y) for p in inner], mix(WHITE, GREY, 0.1), 0.1, 0, 0.04, 0.3, out=(0, y, 0)))
            if out == 1:
                fin.append(make([(x, y * 0.58, z) for x, z in ((22.6, 50.6), (27.0, 56.0), (27.0, 58.4), (22.6, 53.0))], [(0, 1, 2, 3)], ORANGE, face_out=(0, y, 0)))
        top += put(fin, yaw=a)
        boxes.append(tilted(at(a, 17 + 4.5 * out, 53), (10 * out, 1.1, 14), turn3(a)))
    for ob in o.flat(top):
        ob.data.transform(H)
    high += o.flat(top)
    # ---- ring beam
    def girder(place, a0, a1, cells, plates, seed):
        r_ = random.Random(seed)
        out, rows = [], []
        for c_ in range(cells + 1):
            a = a0 + (a1 - a0) * c_ / cells
            rows.append([place(a, r, h) for r, h in ((31.0, -1.5), (31.0, 1.5), (28.6, 0.0))])
        for c_ in range(cells):
            p, q = rows[c_], rows[c_ + 1]
            out += [beam(p[i], q[i] + (q[i] - p[i]) * (r_.uniform(0.05, 0.5) if c_ == cells - 1 else 0.02), 0.6, tint(GREY, r_, 0.08)) for i in range(3)]
            out += [rod(p[i], q[(i + 1) % 3], 0.17, STEEL, 4) for i in range(3)] + ([beam(p[i], p[(i + 1) % 3], 0.3, STEEL) for i in range(3)] if c_ % 2 == 0 else [])
            if c_ in plates:
                tone = ORANGE if c_ in plates[: len(plates) // 3] else WHITE
                out.append(o.panel([p[0], q[0], q[1], p[1]], tint(tone, r_, 0.06), 0.3, 0.08, 0.07, 0.25, out=p[0] - p[2]))
                out.append(make([p[0], q[0], q[1], p[1]], [(0, 1, 2, 3)], DARK, face_out=p[2] - p[0]))
        return out
    a0, a1, cells = -52, 186, 15
    high += girder(lambda a, r, h: at(a, r, 34 + h), a0, a1, cells, (7, 8, 1, 3, 4, 5, 9, 10, 12, 13), 5)
    for i in range(0, cells, 3):
        p, q = at(a0 + (a1 - a0) * i / cells, 30.2, 34), at(a0 + (a1 - a0) * (i + 3) / cells, 30.2, 34)
        boxes.append(line_box(p, q, 3.0, 3.0))
    for a in (-30, 24, 78, 132, 180):  # spokes
        high += [beam(at(a + d, 18.0, 33.6 + h), at(a + d * 0.4, 28.9, 34 + h * 0.3), 0.55, GREY) for d, h in ((-3.5, -1.6), (3.5, -1.6), (0, 1.8))]
        high.append(box((0, 0, 0), (0.9, 3.6, 4.6), DARK, bevel=0.1))
        high[-1].data.transform(Matrix.Translation(at(a, 18.5, 33.6)) @ turn3(a).to_4x4())
    way, up = V((0.35, -0.82, 0.42)).normalized(), V((-0.2, 0.35, 0.9))
    side = way.cross(up).normalized()
    up = side.cross(way).normalized()
    fell = lambda a, r, h: V((-33.5, 7.0, 4.2)) + way * math.sin(math.radians(a)) * r + up * (math.cos(math.radians(a)) * r - 30) + side * h
    low += girder(fell, -26, 22, 4, (0, 1, 3), 9)
    boxes.append(line_box(fell(-26, 29.5, 0), fell(24, 29.5, 0), 3.0, 3.0))
    # ---- door in the west, tunnel, Engine Room
    floor, mid, apo, ceil = 0.6, V((4, 0, 0)), 12.0, 14.6
    jamb = mix(WHITE, GREY, 0.3)
    low += [box((18.6, s * 3.75, 3.4), (14.0, 2.0, 12.8), jamb, bevel=0.15, edge=True) for s in (-1, 1)] + [box((18.3, 0, 11.7), (13.4, 9.5, 6.2), jamb, bevel=0.15, edge=True)]
    low += [box((25.68, s * 3.2, 4.6), (0.3, 0.6, 8.2), ORANGE, bevel=0.05) for s in (-1, 1)] + [box((25.1, 0, 9.05), (0.5, 7.0, 0.7), ORANGE, bevel=0.05)]
    low += [box((x, s * 2.66, 4.4), (0.5, 0.3, 7.8), STEEL, bevel=0) for x in (17.0, 20.0, 23.0) for s in (-1, 1)] + [box((x, 0, 8.5), (0.5, 5.4, 0.3), STEEL, bevel=0) for x in (17.0, 20.0, 23.0)]
    low += [box((20.3, 0, floor - 0.3), (11.0, 5.6, 0.6), GREY, bevel=0)] + [box((15.6 + 1.1 * i, 0, floor + 0.02), (0.16, 5.3, 0.08), STEEL, bevel=0) for i in range(10)]
    low.append(box((27.3, 0, 0.18), (3.6, 5.8, 0.22), STEEL, (0, 10, 0), bevel=0.04, edge=True))
    leaf = [box((0, 0, 0), (0.55, 5.6, 8.0), WHITE, bevel=0.2, edge=True), box((0.35, 0, 0), (0.2, 4.2, 6.4), GREY, bevel=0.06), rod((0.3, -1.0, 0.3), (0.75, -1.0, 0.3), 0.2, STEEL, 6)] + [rod((0.72, -1.0 + math.cos(t) * 0.8, 0.3 + math.sin(t) * 0.8), (0.72, -1.0 - math.cos(t) * 0.8, 0.3 - math.sin(t) * 0.8), 0.1, ORANGE, 5) for t in (0, 1.05, 2.1)]
    put(leaf, (0, 2.8, 4.7))
    low += put(leaf, (25.9, 4.9, 0), yaw=-62)
    low += [rod((25.9, 4.9, z), (25.9, 4.9, z + 1.0), 0.28, DARK, 7) for z in (2.2, 6.6)]
    n = 12
    corner = lambda i, z, r=apo: mid + polar((i - 0.5) / n * TAU) * (r / math.cos(math.pi / n)) + UP * z
    for i in range(1, n):
        for z0, z1 in ((floor - 0.2, 6.6), (6.6, ceil)):
            low.append(leaf_plate([corner(i, z0), corner(i + 1, z0), corner(i + 1, z1), corner(i, z1)], tint(mix(WHITE, rgb(150, 128, 104), 0.3 if z0 > 1 else 0.55), rng, 0.08), mid - corner(i, 0)))
    low += [beam(corner(i, floor - 0.3, apo - 0.15), corner(i, ceil, apo - 0.15), 0.5, STEEL) for i in range(2, n)] + [beam(corner(i, z, apo - 0.2), corner(i + 1, z, apo - 0.2), 0.34, mix(STEEL, ORANGE, 0.25 if z < 8 else 0)) for i in range(1, n) for z in (6.6,)]
    low.append(box((16.0, 0, 11.6), (0.5, 6.6, 6.2), mix(WHITE, GREY, 0.5), bevel=0))
    low.append(make([corner(i, ceil, apo + 0.6) for i in range(n)], [tuple(range(n))], mix(DARK, GREY, 0.3), face_out=(0, 0, -1)))
    low.append(make([corner(i, floor - 0.13, apo + 0.3) for i in range(n)], [tuple(range(n))], DARK, face_out=UP))
    low += [make([corner(i, floor - 0.3, apo + 0.1), corner(i + 1, floor - 0.3, apo + 0.1), corner(i + 1, ceil + 0.2, apo + 0.1), corner(i, ceil + 0.2, apo + 0.1)], [(0, 1, 2, 3)], DARK, face_out=mid - corner(i + 0.5, 0)) for i in range(1, n)]
    low += [beam(mid + V((-11.8, y, ceil - 0.35)), mid + V((11.8, y, ceil - 0.35)), 0.5, STEEL, 0.7) for y in (-4, 4)]
    for i in range(n):
        low.append(o.panel([mid + UP * (floor - 0.1), corner(i, floor - 0.1), corner(i + 1, floor - 0.1)], tint(mix(GREY, rgb(120, 100, 84), 0.4), rng, 0.08), 0.1, 0.04, 0.04, 0.2, out=UP))
    # boiler in the east: lying on feet against the wall, fire door glows
    b = mid + V((-8.3, 0, 0))
    skin = [(0, -4.6, DARK), (1.6, -4.6, GREY), (2.5, -4.0, WHITE), (2.5, -2.2, WHITE), (2.68, -2.15, GREY), (2.68, -1.8, GREY), (2.5, -1.75, WHITE), (2.5, 1.75, WHITE), (2.68, 1.8, GREY), (2.68, 2.15, GREY), (2.5, 2.2, WHITE), (2.5, 4.0, WHITE), (1.6, 4.6, GREY), (0, 4.6, DARK)]
    low += put([lathe([(r, z) for r, z, _ in skin], WHITE, 12, [mix(q, rgb(150, 100, 74), 0.25) for _, _, q in skin])], b + UP * 4.4, pitch=90)
    low += [box(b + V((0, y, 1.3)), (3.6, 0.8, 2.0), DARK, bevel=0.1) for y in (-2.6, 2.6)]
    low += put([lathe([(1.25, 0), (1.25, 0.35), (0.95, 0.45), (0.9, 0.2)], STEEL, 10)], b + V((2.35, 0, 3.9)), roll=90) + [box(b + V((2.85, 0, 3.9 + q)), (0.14, 1.9, 0.16), DARK, bevel=0) for q in (-0.5, 0, 0.5)]
    glow += put([lathe([(0.95, 0.2), (0, 0.25)], ORANGE, 10, [ORANGE, LAMP])], b + V((2.35, 0, 3.9)), roll=90)
    low += [lathe([(0.9, 6.7), (0.9, 8.2), (0.6, 8.6), (0, 8.7)], GREY, 10)]
    put(low[-1:], b)
    low += [o.tube([b + V((0, -1.5, 6.8)), b + V((0, -1.5, 9.5)), b + V((0.4, -3.0, 11.2)), corner(7, 11.2, apo - 1.3), corner(8.5, 11.2, apo - 1.0), corner(10.2, 11.2, apo - 1.0), corner(11.3, 11.2, apo - 1.1), corner(11.4, 15, apo - 1.1)], 0.42, rgb(160, 104, 74), 6, 2),
            o.tube([b + V((0, 2.6, 6.6)), b + V((0, 2.8, 8.6)), corner(5.6, 9.6, apo - 1.0), corner(4.5, 9.6, apo - 0.9), corner(3.0, 9.6, apo - 0.9), corner(2.2, 9.0, apo - 1.0), corner(2.1, 0.4, apo - 1.0)], 0.36, GREY, 6, 2)]
    for p, a in ((corner(4.5, 9.6, apo - 1.6), 108), (corner(9, 11.2, apo - 1.9), 240), (corner(2.1, 5.2, apo - 1.7), 48)):  # valve wheels
        t = math.radians(a)
        face, sd = polar(t), polar(t + math.pi / 2)
        pts = [p + sd * math.cos(q / 8 * TAU) * 0.7 + UP * math.sin(q / 8 * TAU) * 0.7 for q in range(9)]
        low += [k.tube([(*q, 0.1) for q in pts], ORANGE, sides=4, steps=1), rod(p, p + face * 0.8, 0.12, STEEL, 5), rod(pts[0], pts[4], 0.07, ORANGE, 4), rod(pts[2], pts[6], 0.07, ORANGE, 4)]
    def standing(items, i, r, z=floor):  # against wall i, front looks to the middle
        a = i / n * TAU
        return put(items, mid + polar(a) * r + UP * z, yaw=math.degrees(a) - 90)
    desk = [box((0, 0, 1.5), (4.6, 1.8, 3.0), mix(WHITE, GREY, 0.3), bevel=0.1, edge=True), box((0, 0.35, 4.3), (4.6, 1.0, 2.8), GREY, (-8, 0, 0), bevel=0.1, edge=True)]
    desk += [o.rod((x, -0.1, z), (x, -0.32, z - 0.03), 0.42, WHITE, 9) for x, z in ((-1.5, 4.8), (-0.3, 4.8), (0.9, 4.8))] + [box((x, -0.34, z + 0.08), (0.06, 0.04, 0.5), ORANGE, (0, t, 0), bevel=0) for x, z, t in ((-1.5, 4.8, 30), (-0.3, 4.8, -20), (0.9, 4.8, 60))] + [rod((x, -0.3, 3.1), (x + 0.1, -0.5, 3.6), 0.07, ORANGE if i % 2 else DARK, 5) for i, x in enumerate((-1.6, -0.9, -0.2, 0.5))]
    low += standing(desk, 3, apo - 1.5)
    for i, tall, r_ in ((8, 7.4, 1.35), (9.0, 6.0, 1.35)):  # pressure bottles
        low += standing([lathe([(r_, 0), (r_, tall - 1.2), (r_ * 0.7, tall - 0.4), (0.3, tall), (0.3, tall + 0.6), (0, tall + 0.6)], WHITE, 10, [DARK, WHITE, ORANGE, GREY, GREY, GREY]), lathe([(r_ + 0.02, tall * 0.5), (r_ + 0.14, tall * 0.52), (r_ + 0.14, tall * 0.58), (r_ + 0.02, tall * 0.6)], DARK, 10)], i, apo - 1.9)
    low += standing([box((0, 0, 1.1), (3.0, 2.2, 2.2), mix(ORANGE, GREY, 0.45), bevel=0.1, edge=True), box((0.5, 0.1, 2.9), (1.9, 1.7, 1.4), WHITE, (0, 0, 9), bevel=0.1, edge=True)], 10.6, apo - 1.9)
    for i, z in ((1.5, 8.0), (4.0, 8.0), (7.5, 8.0), (10, 8.0)):  # lamps
        low += standing([box((0, 0.2, 0), (0.7, 0.7, 1.7), DARK, bevel=0.06)] + [box((0, -0.5, q), (0.8, 0.06, 0.06), DARK, bevel=0) for q in (-0.4, 0.4)], i, apo - 0.55, z)
        glow += standing([box((0, -0.25, 0), (0.55, 0.45, 1.3), LAMP, bevel=0.1)], i, apo - 0.55, z)
    low += [box((21.5, 0, 8.45), (1.3, 0.8, 0.3), DARK, bevel=0), box((24.9, 0, 9.95), (1.6, 1.2, 0.3), DARK, bevel=0)]
    glow += [box((21.5, 0, 8.22), (1.0, 0.55, 0.22), LAMP, bevel=0), box((25.2, 0, 9.72), (0.9, 0.9, 0.22), LAMP, bevel=0)]
    # ---- ramp along the north side, deck in the north east
    a, b, deck = V((22.5, -23.2, 0)), V((-13.0, -23.2, 20)), 20.0
    for s in (-1, 1):
        low.append(beam(a + V((0, s * 2.95, -0.5)), b + V((0, s * 2.95, -0.4)), 0.35, GREY, 0.8))
    for i in range(12):
        p, q = a.lerp(b, i / 12), a.lerp(b, (i + 1) / 12)
        low.append(o.panel([p + V((0, -2.8, -0.1)), p + V((0, 2.8, -0.1)), q + V((0, 2.8, -0.1)), q + V((0, -2.8, -0.1))], tint(mix(GREY, STEEL, 0.4 * (i % 2)), rng, 0.08), 0.12, 0.04, 0.04, 0, out=UP))
        low += [make([p.lerp(q, t + d) + V((0, y, 0.05)) for d, y in ((-0.03, -2.7), (-0.03, 2.7), (0.03, 2.7), (0.03, -2.7))], [(0, 1, 2, 3)], DARK, face_out=UP) for t in (0.25, 0.5, 0.75)]
    low += [make([a + V((0, -2.8, d - 0.13)), a + V((0, 2.8, d - 0.13)), b + V((0, 2.8, d - 0.13)), b + V((0, -2.8, d - 0.13))], [(0, 1, 2, 3)], DARK, face_out=UP * d) for d in (-0.04, 0.04)]
    for t in (0.34, 0.68):
        p = a.lerp(b, t)
        low += [beam(p + V((0, s * 3.9, -p.z - 1.5)), p + V((0, s * 2.9, -0.6)), 0.4, GREY) for s in (-1, 1)] + [rod(p + V((0, -3.7, 1 - p.z)), p + V((0, 2.95, -1.5)), 0.12, STEEL, 5), rod(p + V((0, 3.7, 1 - p.z)), p + V((0, -2.95, -1.5)), 0.12, STEEL, 5)]
        boxes += [line_box(p + V((0, s * 3.9, -p.z - 1)), p + V((0, s * 2.9, -0.6)), 0.5, 0.5) for s in (-1, 1)]
    for s in (-1, 1):
        m, bx = metal_rail([a.lerp(b, t) + V((0, s * 2.9, 0)) for t in (0.03, 0.27, 0.51, 0.75, 1.0)], rng)
        low, boxes = low + m, boxes + bx
    boxes.append(slope(a, b, 6.0, 0.6, extra=0.3))
    x0, x1, y0, y1 = -27.5, -13.0, -27.0, -13.5
    for i in range(3):
        for j in range(3):
            xa, xb, ya, yb = x0 + (x1 - x0) * i / 3, x0 + (x1 - x0) * (i + 1) / 3, y0 + (y1 - y0) * j / 3, y0 + (y1 - y0) * (j + 1) / 3
            low.append(o.panel([(xa, ya, deck - 0.1), (xb, ya, deck - 0.1), (xb, yb, deck - 0.1), (xa, yb, deck - 0.1)], tint(mix(WHITE, GREY, rng.choice((0.2, 0.5, 0.8))), rng, 0.08), 0.12, 0.05, 0.05, 0.25, out=UP))
    low += [make([(x0, y0, deck - 0.12 + d), (x1, y0, deck - 0.12 + d), (x1, y1, deck - 0.12 + d), (x0, y1, deck - 0.12 + d)], [(0, 1, 2, 3)], DARK, face_out=UP * d) for d in (-0.04, 0.04)]
    low += [beam((x, y0, deck - 0.5), (x, y1, deck - 0.5), 0.5, ORANGE if x == x0 else GREY, 0.8) for x in (x0, -20, x1)] + [beam((x0, y, deck - 0.5), (x1, y, deck - 0.5), 0.4, GREY, 0.7) for y in (y0, y1)]
    for foot, head in (((-28.5, -28, -1.5), (-27, -26.5, deck - 0.9)), ((-28.5, -13, -1.5), (-27, -14, deck - 0.9)), ((-13, -28, -1.5), (-13.5, -26.6, deck - 0.9))):
        low.append(beam(foot, head, 0.55, GREY))
        boxes.append(line_box(foot, head, 0.7, 0.7))
    low += [rod((-28.3, -27.8, 2), (-27.1, -14, 17.5), 0.13, STEEL, 5), rod((-28.3, -13.2, 2), (-27.1, -26.5, 17.5), 0.13, STEEL, 5), beam((-15, -14, deck - 0.9), at(226, 17.5, 11), 0.45, GREY), beam((-22, -14, deck - 0.9), at(214, 17.5, 10), 0.45, GREY)]
    m, bx = metal_rail([(x1, y0 + 0.4, deck), (-20, y0 + 0.2, deck), (x0 + 0.2, y0 + 0.2, deck), (x0 + 0.2, -20, deck), (x0 + 0.2, y1 - 0.2, deck), (-20, y1 - 0.2, deck), (x1, y1 - 0.2, deck), (x1, -19.9, deck)], rng)
    low, boxes = low + m, boxes + bx
    low += [box((-25.3, -15.6, deck + 1.0), (2.6, 2.2, 2.0), mix(WHITE, GREY, 0.3), (0, 0, 12), bevel=0.1, edge=True), box((-25.0, -15.5, deck + 2.5), (1.7, 1.5, 1.0), ORANGE, (0, 0, -8), bevel=0.08, edge=True)]
    boxes += [collider(((x0 + x1) / 2, (y0 + y1) / 2, deck - 0.4), (x1 - x0, y1 - y0, 0.8), walk=True), collider((-25.2, -15.6, deck + 1.4), (2.8, 2.5, 3.0))]
    # ---- boxes of shell and room
    for i in range(10):
        s0 = 9.6 if i == 0 else -3
        boxes.append(tilted(at(i * 36, 17.0, (s0 + 57) / 2), (2.8, 11.8, 57 - s0), turn3(i * 36)))
    boxes += [tilted(at(0, 0, 63), (23, 23, 12), turn3(0)), tilted(at(0, 0, 70), (11, 11, 4), turn3(0))]
    boxes += [collider((18.3, s * 4.9, 5.6), (13.6, 4.3, 14)) for s in (-1, 1)] + [collider((18.0, 0, 11.2), (13.4, 6, 5.2)), collider((28.0, 7.0, 4.5), (4.6, 3.0, 8.4))]
    boxes += [collider(mid + V((0, 0, floor - 0.5)), (2 * apo + 0.6, 6.6, 1.0), (0, a_, 0), True) for a_ in range(0, 180, 30)] + [collider((20.6, 0, floor - 0.5), (10.4, 5.6, 1.0), walk=True), slope((29.1, 0, 0), (25.4, 0, floor), 5.8, 0.4)]
    for i in range(1, n):
        a_ = i / n * TAU
        boxes.append(tilted(mid + polar(a_) * (apo + 0.6) + UP * 7, (1.4, 7.0, 16), Matrix.Rotation(a_, 3, "Z")))
    boxes += [collider(mid + UP * (ceil + 0.6), (24, 24, 1.2)), collider(mid + V((-8.6, 0, 4)), (5.4, 9.2, 8))]
    boxes += [tilted(mid + polar(i / n * TAU) * r + UP * (h / 2 + floor), size + (h,), Matrix.Rotation(i / n * TAU - math.pi / 2, 3, "Z")) for i, r, size, h in ((3, apo - 1.4, (4.6, 2.2), 5.6), (8.5, apo - 1.8, (5.6, 2.8), 7.5), (10.6, apo - 1.9, (3.0, 2.3), 3.6))]
    recolor(low, wear)
    recolor(high, wear)
    def salted(p, q):  # crust that climbed up the plates, streaks of rust below the straps
        out = V((p.x - 6 + p.z * 0.249, p.y)).length
        if out < 16.4 and p.z < 16:
            return q
        t = smooth((5.5 + 4 * nz(p.x * 0.25, p.y * 0.25, 1) - p.z) / 5)
        return mix(q, SALT, 0.75 * t)
    recolor(low, salted)
    ANCHORS["dn_hull"] = {"anchors": {"door": anchor((29, 0, 0), (1, 0, 0)), "room": anchor(mid + UP * floor, (1, 0, 0)), "deck": anchor((-20, -20.5, deck), (0, -1, 0)), "ramp": anchor((24, -23.2, 0), (1, 0, 0)), "boiler": anchor(b * 0 + mid + V((-5.6, 0, 3.9)), (1, 0, 0)), "lamp_room": anchor(mid + UP * 11), "lamp_door": anchor((26, 0, 9)), "smoke": anchor(H @ V((14.2, 5.2, 75)))},
                          "colliders": boxes, "note": "Door and ramp foot look west (-X), ramp along the north side, deck north east. Ground level within radius 30. Shade lies under the eastern overhang and under deck and ramp."}
    EXTRA["dn_hull"] = [((24, 0.5, 5.6), (-4, 0, 4.5), 20), ((-2, -6, 5.6), (14, 4, 5), 16), ((48, 9, 5), (10, -2, 11), 24), ((14, 62, 5), (-2, 0, 36), 30)]
    return finish(mat("low_metal", low) + mat("high_metal", high) + mat(GLOW, glow), reach=3.5)


def dn_salt_pier():
    """Pier of the salt gatherers. Land is in the south (+Y), the roofed end in the north (-Y) over shallow water; a ladder goes down there."""
    rng = random.Random(806)
    wood, rocks, fabric, boxes = [], [], [], []
    top, y0, y1 = 2.0, -17.0, 12.2
    n = 25
    for i in range(n):  # planks across
        y = y0 + 0.58 + (y1 - y0) * i / n
        w = 3.5 + rng.uniform(-0.1, 0.18)
        wood.append(s6.board((-w, y, top - 0.11), (w, y, top - 0.11), 1.05, 0.22, rng, rng.choice((rgb(146, 126, 108), rgb(122, 102, 88), rgb(164, 146, 126), DARK_WOOD))))
    boxes.append(collider((0, (y0 + y1) / 2, top - 0.5), (7.0, y1 - y0, 1.0), walk=True))
    a, b = V((0, 17.0, 0.0)), V((0, 12.2, top))
    for i in range(5):
        p = a.lerp(b, (i + 0.5) / 5)
        q = s6.board((-3.4, 0, 0), (3.4, 0, 0), 1.05, 0.22, rng, rgb(146, 126, 108))
        wood += put([q], p - UP * 0.1, pitch=-math.degrees(math.atan2(top, 4.8)))
    boxes.append(slope(a, b, 7.0, 0.7, extra=0.2))
    wood += [log((s * 2.6, 17.2, -0.5), (s * 2.6, 12.0, top - 0.5), 0.26, 3 + s, sides=6) for s in (-1, 1)]
    for s in (-1, 1):
        wood.append(log((s * 2.7, y1 + 0.1, top - 0.5), (s * 2.7, y0 + 0.1, top - 0.5), 0.3, 5 + s, sides=7, thin=0.95))
    for i, y in enumerate((11.0, 4.5, -2.0, -8.0, -16.2)):  # piles, salt crust where the water stands
        wood.append(log((-3.9, y, top - 0.95), (3.9, y, top - 0.95), 0.26, 10 + i, sides=6))
        for s in (-1, 1):
            tall = 11.0 - 0.9 * (s > 0) if y < -7 else top + (1.5 if (i + (s > 0)) % 2 else 0.75)
            wood.append(log((s * 3.75, y, -4.5), (s * (3.62 if y > -7 else 3.5), y, tall), 0.36, 20 + i * 2 + s, sides=7, thin=0.85))
            fabric.append(s6.wrap(V((s * 3.68, y, top - 0.75)), 0.36, rng, 3, 0.09, sides=7))
            boxes.append(collider((s * 3.7, y, tall / 2 - 1), (0.75, 0.75, tall + 2)))
    def crust(p, c):
        return mix(c, SALT, 0.8 * max(1 - abs(p.z - 0.25 - 0.3 * nz(p.x, p.y, 1)) / 0.8, 0))
    recolor(wood, crust)
    # roof: cloth over two purlins, low to the west where the afternoon sun stands
    for s, z in ((1, 9.5), (-1, 10.4)):
        wood.append(log((s * 3.5, -17.6, z), (s * 3.5, -6.7, z + 0.1), 0.24, 40 + s, sides=6, thin=0.95))
    wood += [log((4.3, y, 9.6), (-4.3, y, 10.75), 0.18, 44 + round(y), sides=6) for y in (-16.2, -8.0)]
    grid = []
    for j in range(8):
        v = j / 7
        row = []
        for i in range(13):
            u = i / 12
            x = 5.0 - 10.0 * u
            hangs = 0.3 * math.sin(math.pi * v) * (0.4 + 0.6 * abs(math.sin(u * math.pi * 1.5))) + 0.05 * math.sin(u * 23 + v * 4)
            row.append(V((x, -17.5 + 10.9 * v, 10.05 + 1.25 * u - hangs - (1.5 * max(0.1 - u, 0) * 8 + 1.0 * max(u - 0.92, 0) * 10))))
        grid.append(row)
    fabric += s6.banded(grid, 0.09, [(2, mix(RUST, LINEN, 0.15)), (5, LINEN), (6, RUST), (9, mix(LINEN, SAND, 0.25)), (10, RUST), (12, LINEN)])
    fabric += [streamer((-5.0, y, 10.7), 1.5, 0.35, t, y, 0.5, 5) for y, t in ((-15.5, LINEN), (-9.5, RUST))]
    # railing under the roof, open to the ladder
    w, c, bx = rail([(3.35, -8.3, top), (3.35, -12.2, top), (3.35, -16.0, top)], rng, 3.0)
    wood, fabric, boxes = wood + w, fabric + c, boxes + bx
    w, c, bx = rail([(-3.35, -8.3, top), (-3.35, -12.2, top), (-3.35, -16.0, top)], rng, 3.0)
    wood, fabric, boxes = wood + w, fabric + c, boxes + bx
    for x in (-1.1, 1.1):
        wood.append(log((x, -18.6, -2.6), (x * 0.95, -17.05, top + 2.6), 0.16, 50 + round(x), WOOD_LIGHT, 6))
    wood += [rod((-1.25, -18.55 + 0.305 * i * 0.95, -2.2 + 0.93 * i), (1.25, -18.55 + 0.305 * i * 0.95, -2.2 + 0.93 * i), 0.11, WOOD_LIGHT, 5) for i in range(5)]
    boxes.append(slope((0, -19.4, -2.4), (0, -16.9, top), 2.4, 0.3, False))
    # work: salt in baskets, a heap on a mat, rakes at the post, a bench
    def basket(p, r, h, full=True):
        out = s6.wicker(V(p), r, h, rng, 9, 4)
        if full:
            rocks.append(heap(V(p) + UP * h * 0.82, r * 1.02, h * 0.55, rng.randint(1, 99)))
        return out
    for p, r, h, full in (((2.3, -14.9, top), 0.85, 1.25, True), ((2.45, -12.9, top), 0.75, 1.05, True), ((-2.5, 8.6, top), 0.8, 1.15, True), ((-2.3, -8.9, top), 0.72, 1.0, False)):
        got = basket(p, r, h, full)
        for ob in o.flat(got):
            (fabric if ob.get("mat") == FABRIC else wood).append(ob)
    rocks += [heap((1.9, -10.6, top - 0.03), 1.05, 1.0, 7)]
    wood += [s6.board((-2.75, -15.4, top + 1.35), (-2.75, -11.2, top + 1.35), 1.1, 0.18, rng, WOOD_LIGHT)] + [log((-2.75 + d, y, top - 0.05), (-2.75 + d * 0.6, y, top + 1.25), 0.12, 70 + round(y), sides=6) for y in (-14.7, -11.9) for d in (-0.35, 0.35)]
    boxes += [collider((-2.75, -13.3, top + 0.72), (1.1, 4.2, 1.44)), collider((2.35, -13.9, top + 0.8), (1.7, 3.6, 1.6))]
    for i, (x, lean) in enumerate(((3.05, 0.0), (2.75, 0.5))):  # rakes lean on the post at the land side of the roof
        foot, head = V((x - 1.1, -6.6 + 0.4 * i, top)), V((3.2, -7.55 + lean * 0.3, top + 6.0 - 0.5 * i))
        wood.append(rod(foot, head, 0.085, WOOD_LIGHT, 5))
        wood.append(box(foot + UP * 0.14, (0.16, 1.9, 0.3), DARK_WOOD, (0, 0, 8), bevel=0))
        wood += [rod(foot + V((0, t, 0.1)), foot + V((-0.35, t, 0.02)), 0.04, DARK_WOOD, 4) for t in (-0.75, -0.45, -0.15, 0.15, 0.45, 0.75)]
    fabric.append(s6.coil((2.6, 5.2, top), 0.6, rng, 3, 0.1, LINEN))
    ANCHORS["dn_salt_pier"] = {"anchors": {"land": anchor((0, 18.5, 0), (0, 1, 0)), "shade": anchor((0, -12.5, top), (0, -1, 0)), "stand": anchor((0, -9.5, top), (0, -1, 0)), "ladder": anchor((0, -19.6, -1.5), (0, -1, 0)), "size_shade": anchor((0, -12.2, top + 4))}, "colliders": boxes,
                               "note": "Land end at +Z, ground there at z = 0; deck 2.0 high. Water surface at 0 to 0.8, bed no deeper than -3.5 under the piles. Shade box 10 x 8 x 11 around size_shade."}
    return finish(mat(WOOD, wood) + rocks + mat(FABRIC, fabric), reach=1.3)


# ---------------------------------------------------------------- houses and work places

def dn_rock_house():
    """Front of a house that goes back into the cliff. Bands of milky quartz are its windows. Closed: cloth hangs in the door."""
    rng = random.Random(807)
    rocks, fabric, glow, boxes = [], [], [], []
    front, step_ = -1.0, 1.3
    door = (2.4, 7.6, 3.0, 10.4)  # x0, x1, z0, z1
    bands = [(-8.6, -1.2, 6.9, 8.2), (-5.2, 0.4, 12.1, 13.4)]
    holes = [door] + bands
    edge = lambda z: (-11, 11) if z < 10.3 else (-6.2, 9.2)
    row, z = 0, -1.0
    while z < 15.4:  # courses; stones end at door and windows
        tone, (x, end) = BEDS[(row * 7 + row // 3) % 4], edge(z + 0.3)
        if row % 4 == 2:
            tone = CREAM
        while x < end - 0.05:
            x2 = min(x + rng.uniform(1.7, 3.4), end)
            x2 = end if end - x2 < 0.9 else x2
            inside = None
            for h in holes:
                if h[2] - 0.35 < z + step_ / 2 < h[3] + 0.3:
                    if h[0] - 0.05 <= x < h[1] - 0.05:
                        inside = h
                    elif x < h[0] < x2 + 0.6:
                        x2 = h[0]
            if inside:
                x = inside[1]
                continue
            d = rng.uniform(-0.16, 0.1)
            side = 1.6 if x == edge(z + 0.3)[0] or x2 == end else 0.0
            lean = 0.05 * max(z, 0)
            rocks.append(s6.stone(((x + x2) / 2, front + lean + d + 0.7 + side, z + step_ / 2), (x2 - x + 0.03, 1.5 + 2 * side, step_ + 0.03), rng, tone, (rng.uniform(-0.8, 0.8), rng.uniform(-0.5, 0.5), rng.uniform(-0.8, 0.8)), crook=0.05, amount=0.13))
            x = x2
        z += step_
        row += 1
    back = mix(RUST, SAND, 0.3)
    rocks += [s6.stone((0, 3.3, 4.6), (21.4, 5.6, 11.2), rng, back, (0, 0, 0), 0, 0), s6.stone((1.5, 3.4, 12.2), (14.8, 5.4, 6.0), rng, back, (0, 0, 0), 0, 0)]
    rocks += [s6.stone((1.5 + x, front + 0.9, 15.6 + 0.1 * (i % 2)), (w, 2.4, 0.5), rng, BEDS[3], (0, rng.uniform(-1, 1), 0), crook=0.04) for i, (x, w) in enumerate(((-5.9, 4.2), (-1.7, 4.1), (2.5, 4.2), (6.3, 3.4)))]
    rocks += [s6.stone((-8.8, front + 0.9, 10.55), (4.9, 2.3, 0.45), rng, BEDS[3], (0, 0, 0), crook=0.04)]
    for x0, x1, z0, z1 in bands:  # quartz, upright pieces of uneven width between two slabs
        rocks += [s6.stone(((x0 + x1) / 2, front + 0.35 + 0.05 * zz, zz + s * 0.16), (x1 - x0 + 1.0, 1.7, 0.36), rng, CREAM, (0, 0, 0), crook=0.03) for zz, s in ((z0, -1), (z1, 1))]
        x = x0
        while x < x1 - 0.1:
            x2 = min(x + rng.uniform(0.7, 1.5), x1)
            glow.append(box(((x + x2) / 2, front + 0.75 + 0.05 * z0 + rng.uniform(-0.12, 0.12), (z0 + z1) / 2), (x2 - x - 0.05, 0.6, z1 - z0 - 0.3), mix(rgb(226, 150, 88), rgb(246, 200, 142), rng.random()), (0, 0, rng.uniform(-7, 7)), bevel=0.06))
            x = x2
    # door: frame stones, lintel, cloth
    dx, sill = (door[0] + door[1]) / 2, door[2]
    rocks += [s6.stone((dx + s * 2.95, front + 0.2, sill + 1.85 + 3.7 * i), (0.9, 1.9, 3.72), rng, CREAM if i else BEDS[1], (0, 0, 0), crook=0.05) for s in (-1, 1) for i in (0, 1)] + [s6.stone((dx, front + 0.1, door[3] + 0.3), (8.0, 2.1, 1.0), rng, BEDS[3], (0, 0.5, 0), crook=0.05)]
    grid = [[V((dx - 2.6 + 5.2 * u, front + 1.0 - 0.16 * math.sin(u * 20 + v) - 0.25 * v * v, sill + 7.2 - 7.0 * v)) for u in [i / 14 for i in range(15)]] for v in [j / 6 for j in range(7)]]
    fabric += s6.banded(grid, 0.08, [(2, RUST), (4, LINEN), (5, RUST), (9, mix(RUST, DARK_WOOD, 0.3)), (10, LINEN), (12, RUST), (14, LINEN)])
    # landing and stair
    y1, y2 = front - 3.4, front - 9.0
    rocks += [s6.stone((dx + x, front - 1.3, sill / 2 - 0.55), (3.5, 4.4, sill + 1.0), rng, BEDS[i], (0, 0, 0), crook=0.03) for i, x in enumerate((-1.75, 1.75))]
    n = 6
    for i in range(n):
        h = sill * (i + 1) / (n + 1)
        y = y2 + (y1 - y2) * (i + 0.5) / n
        rocks.append(s6.stone((dx + rng.uniform(-0.1, 0.1), y + 0.2, h / 2 - 0.5), (6.5 - 0.06 * i, (y1 - y2) / n + 0.45, h + 1.0), rng, BEDS[(i * 3) % 4], (0, 0, rng.uniform(-0.8, 0.8)), crook=0.03))
    boxes += [slope((dx, y2 - 0.1, 0), (dx, y1, sill), 6.4, 0.6, extra=0.1), collider((dx, front - 1.4, sill / 2 - 0.5), (7.0, 4.3, sill + 1), walk=True), collider((0, 2.5, 5), (22, 7, 12)), collider((1.5, 2.6, 13), (15.4, 6.6, 5.8))]
    # awning on two poles
    pole = lambda a, b, r, s: mat(FABRIC, log(a, b, r, s, sides=6))[0]
    for s in (-1, 1):
        fabric += [pole((dx + s * 3.15, front - 3.1, sill - 0.1), (dx + s * 3.2, front - 3.2, sill + 7.9), 0.18, 3 + s), pole((dx + s * 3.2, front + 0.6, sill + 9.2), (dx + s * 3.25, front - 4.3, sill + 7.75), 0.15, 9 + s)]
        boxes.append(collider((dx + s * 3.17, front - 3.15, sill + 4), (0.5, 0.5, 8)))
    fabric.append(pole((dx - 4.1, front - 3.3, sill + 8.15), (dx + 4.1, front - 3.3, sill + 8.15), 0.15, 21))
    grid = [[V((dx - 4.0 + 8.0 * u, front + 0.5 - 5.0 * v, sill + 9.5 - 1.55 * v - 0.3 * math.sin(math.pi * v) * abs(math.sin(u * math.pi)) - (0.8 if v == 1 else 0) + 0.05 * math.sin(u * 19))) for u in [i / 12 for i in range(13)]] for v in (0, 0.2, 0.4, 0.6, 0.8, 0.93, 1)]
    fabric += s6.banded(grid, 0.09, [(2, RUST), (4, LINEN), (6, RUST), (8, LINEN), (10, RUST), (12, LINEN)])
    # beam ends, jars, sand in the lee
    fabric += [pole((x, front + 1.0, 10.0 + 0.05 * nz(x, 1, 1)), (x + 0.05, front - 0.9 - 0.4 * rng.random(), 9.95), 0.27, round(x) + 40) for x in (-9.6, -7.2, -4.8, -2.4, 0.2)]
    fabric += [pole((x, front + 1.4, 14.7), (x, front - 0.4 - 0.4 * rng.random(), 14.65), 0.24, round(x) + 60) for x in (-4.6, -2.3, 0.1, 2.6, 5.1, 7.5)]
    rocks += s6.vessel((dx - 2.6, front - 1.2, sill - 0.03), 1.2, "jar", rng, rgb(150, 86, 62)) + s6.vessel((-2.8, front - 1.1, -0.05), 1.3, "tall", rng, rgb(160, 98, 70)) + s6.vessel((-4.1, front - 1.3, -0.05), 1.2, "wide", rng, rgb(118, 76, 62), lid=False)
    rocks += [s6.stone((-7.4, front - 1.1, 0.35), (4.6, 1.5, 1.9), rng, BEDS[1], (0, 0, 1), crook=0.05), mound((-10.2, front - 0.6, -0.05), 2.6, 1.7, 1.2, 1.0, seed=4), mound((8.9, front - 1.4, -0.05), 1.7, 2.1, 0.8, seed=8)]
    for ob in rocks:
        ob["mat"] = ROCK
    ANCHORS["dn_rock_house"] = {"anchors": {"door": anchor((dx, front - 2.4, sill), (0, -1, 0)), "stairs": anchor((dx, y2 - 2, 0), (0, -1, 0)), "lamp": anchor((dx, front - 1.8, sill + 7))}, "colliders": boxes,
                                "note": "Looks to -Z. Plain back and flanks from z = 1 on stand in the cliff (6 deep). Nobody goes in."}
    return finish(rocks + mat(FABRIC, fabric) + mat(GLOW, glow), reach=1.8)


def bank(points, rng, high=0.9, wide=1.5, low=-1.0):
    """Low wall of clay, pressed by hand: one swept piece."""
    pts = [V((*p, 0)) for p in points]
    fine = []
    for a, b in zip(pts, pts[1:]):
        n = max(int((b - a).length / 1.3), 1)
        fine += [a.lerp(b, i / n) for i in range(n)]
    fine.append(pts[-1])
    rows, paints = [], []
    for i, p in enumerate(fine):
        way = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized()
        side = V((-way.y, way.x, 0))
        p = p + side * 0.28 * nz(p.x * 0.4, p.y * 0.4, 7)
        h = high * (1 + 0.28 * nz(p.x * 0.5, p.y * 0.5, 3))
        for x, z, c in ((-0.62, low, WALL_LOW), (-0.5, 0.0, mix(WALL, SALT, 0.45)), (-0.32, h * 0.85, WALL), (0, h, WALL_LIGHT), (0.32, h * 0.85, WALL), (0.5, 0.0, mix(WALL, SALT, 0.45)), (0.62, low, WALL_LOW)):
            rows.append(p + side * x * wide + UP * z)
            paints.append(tint(c, rng, 0.06))
    m, n = 7, len(fine)
    faces = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)] + [tuple(range(m)), tuple(range((n - 1) * m, n * m))[::-1]]
    ob = make(rows, faces, WALL, paints, name="Bank", face_out=(0, 0, 1))
    return mat(ROCK, ob)[0]


def dn_salt_pans():
    """Six pans. Brine comes in at the south west, gets thicker from pan to pan and dries at last; the crust is raked to heaps."""
    rng = random.Random(808)
    rocks, wood, water = [], [], []
    X, Y = (-10.3, -3.4, 3.8, 10.3), (-7.3, 0.6, 7.3)
    rocks.append(bank([(0, Y[0] + 0.2), (X[3], Y[0]), (X[3] - 0.2, Y[2]), (X[0] + 0.2, Y[2] - 0.2), (X[0], Y[0]), (0.5, Y[0] + 0.2)], rng))
    rocks += [bank([(X[0], Y[1]), (X[1], Y[1] + 0.4), (X[2], Y[1] - 0.3), (X[3], Y[1])], rng, 0.8, 1.3), bank([(X[1], Y[0]), (X[1] + 0.3, Y[1]), (X[1], Y[2])], rng, 0.8, 1.3), bank([(X[2], Y[0]), (X[2] - 0.3, Y[1]), (X[2], Y[2])], rng, 0.8, 1.3)]
    stages = {(2, 1): (rgb(70, 142, 146), 0.5, 0), (1, 1): (rgb(122, 178, 172), 0.46, 1), (0, 1): (rgb(172, 200, 186), 0.42, 5), (0, 0): (rgb(214, 206, 178), 0.38, 14), (1, 0): (SALT, 0.3, 0), (2, 0): (SALT, 0.28, 0)}
    for (i, j), (tone, z, crust) in stages.items():
        x0, x1, y0, y1 = X[i], X[i + 1], Y[j], Y[j + 1]
        grid = [[V((x0 + (x1 - x0) * u / 6, y0 + (y1 - y0) * v / 5, z + (0.07 * nz(u * 1.7, v * 1.9, i + 5) if tone == SALT else 0))) for u in range(7)] for v in range(6)]
        pts = [p for r in grid for p in r]
        paint = [mix(tone, SALT, 0.5 * smooth(1.0 - min(p.x - x0, x1 - p.x, p.y - y0, y1 - p.y) / 2.2) + 0.25 * max(nz(p.x * 0.6, p.y * 0.6, 2), 0)) for p in pts]
        ob = make(pts, [(v * 7 + u, v * 7 + u + 1, (v + 1) * 7 + u + 1, (v + 1) * 7 + u) for v in range(5) for u in range(6)], tone, paint, face_out=UP, name="Pan")
        (rocks if tone == SALT else water).append(mat(ROCK if tone == SALT else METAL, ob)[0])
        for q in range(crust):  # plates of crust that float
            c = V((rng.uniform(x0 + 1.3, x1 - 1.3), rng.uniform(y0 + 1.3, y1 - 1.3), z + 0.04))
            r = rng.uniform(0.4, 1.0)
            rocks.append(mat(ROCK, o.slab([(c.x + math.cos(a) * r * rng.uniform(0.8, 1.1), c.y + math.sin(a) * r * 0.85) for a in [t / 6 * TAU for t in range(6)]], z, 0.09, rgb(244, 240, 230), 0.03, 0))[0])
    for x, y, r, h in ((-1.4, -2.0, 1.25, 1.5), (1.6, -2.7, 1.45, 1.75), (-0.6, -5.2, 1.3, 1.55), (5.9, -5.0, 1.7, 2.2), (8.3, -4.5, 1.25, 1.5), (6.6, -2.0, 0.9, 0.95)):
        rocks.append(heap((x, y, 0.25), r, h, round(x * 7)))
    for i in range(7):  # lines the rake left
        rocks.append(mat(ROCK, rod((4.9 + 0.35 * i, -1.3 + 0.1 * math.sin(i), 0.3), (4.8 + 0.35 * i, -0.4, 0.3), 0.06, rgb(246, 242, 234), 4))[0])
    for (x, y), turn in (((X[1] + 0.1, 4.0), 90), ((X[2] - 0.1, 3.6), 90), ((-6.8, Y[1] + 0.2), 0), ((X[1] + 0.1, -4.2), 90), ((X[3] - 0.1, 4.6), 90)):  # sluice boards
        wood += put([box((0, 0, 0.55), (1.5, 0.16, 1.5), DARK_WOOD, (0, 2, 0), bevel=0), box((-0.85, 0, 0.5), (0.24, 0.5, 2.2), mix(DARK_WOOD, WOOD_LIGHT, 0.4), bevel=0), box((0.85, 0, 0.5), (0.24, 0.5, 2.0), mix(DARK_WOOD, WOOD_LIGHT, 0.4), bevel=0), rod((-0.4, 0, 1.2), (0.4, 0, 1.25), 0.09, WOOD_LIGHT, 5)], (x, y, 0), yaw=turn)
    foot, head = V((3.0, -4.6, 0.5)), V((5.0, 0.2, 1.0))  # rake lies over the dividing wall
    wood += [rod(foot, head, 0.09, WOOD_LIGHT, 5), box(foot, (2.0, 0.18, 0.4), DARK_WOOD, (0, 0, -22), bevel=0)]
    wood += s6.wicker(V((9.0, -8.3, 0)), 0.8, 1.15, rng, 9, 4)
    rocks.append(heap((9.0, -8.3, 0.95), 0.82, 0.6, 9))
    wood += [s6.board((-9.5, -8.6, 0.12), (-6.0, -8.3, 0.1), 0.9, 0.16, rng, rgb(146, 126, 108))]
    ANCHORS["dn_salt_pans"] = {"anchors": {"stand": anchor((1.5, -10.5, 0), (0, -1, 0)), "work": anchor((7.2, -9.5, 0), (0, 1, 0))}, "colliders": [], "note": "Water comes in over the board on the west side at the back (x -10.2, z 4.6). Flat ground."}
    return finish(rocks + mat(WOOD, wood) + water, reach=0.9)


def dn_sail_car():
    """Land sailer for one. The sail fills to the east; three wide wheels do not sink into the salt."""
    rng = random.Random(809)
    m, fabric = [], []
    def wheel(p, r=1.55, wide=1.25):
        prof = [(0.35, -0.3), (r - 0.55, -0.34), (r - 0.5, -0.5), (r - 0.12, -0.5), (r, -0.32), (r, 0.32), (r - 0.12, 0.5), (r - 0.5, 0.5), (r - 0.55, 0.34), (0.35, 0.3)]
        ob = lathe([(0, -0.44)] + [(a, z * wide) for a, z in prof] + [(0, 0.44)], DARK, 18, [ORANGE, GREY, WHITE, DARK, o.C["rubber"], worn(o.C["rubber"]), worn(o.C["rubber"]), o.C["rubber"], DARK, WHITE, GREY, ORANGE])
        out = [ob] + [box(polar(a) * (r - 0.02), (0.14, 0.3, wide * 0.72), o.C["rubber"], (0, 0, math.degrees(a)), bevel=0) for a in [i / 18 * TAU for i in range(18)]]
        return put(out, p, roll=90)
    m += wheel((0, -5.0, 1.55)) + wheel((3.9, 4.3, 1.55)) + wheel((-3.9, 4.3, 1.55))
    spar = lambda a, b, r=0.17, c=WHITE: rod(a, b, r, c, 8)
    m += [spar((0, -3.0, 2.2), (0, 5.6, 1.9), 0.26), spar((0, -1.4, 2.1), (3.2, 4.3, 1.7)), spar((0, -1.4, 2.1), (-3.2, 4.3, 1.7)), spar((-3.9, 4.3, 1.55), (3.9, 4.3, 1.55), 0.2, GREY), spar((0, 5.5, 1.9), (2.6, 4.3, 1.65), 0.12, GREY), spar((0, 5.5, 1.9), (-2.6, 4.3, 1.65), 0.12, GREY)]
    m += [lathe([(0.3, -0.9), (0.36, -0.85), (0.36, 0.85), (0.3, 0.9)], ORANGE, 8)]  # steering head with fork
    put(m[-1:], (0, -3.2, 2.9), pitch=14)
    m += [spar((s * 0.95, -5.0, 1.55), (s * 0.8, -3.5, 3.4), 0.13, GREY) for s in (-1, 1)] + [spar((-0.95, -3.5, 3.4), (0.95, -3.5, 3.4), 0.16, GREY), o.tube([(-1.1, -0.1, 3.9), (-0.9, -1.0, 4.0), (0, -3.2, 3.9), (0.9, -1.0, 4.0), (1.1, -0.1, 3.9)], 0.1, STEEL, 6, 3)]
    m += [box((0, -5.0, 3.3), (1.5, 2.6, 0.1), WHITE, (-6, 0, 0), bevel=0.03, edge=True)]  # mud guard
    # mast with step, shrouds, boom
    mast, top = V((0, -1.6, 2.2)), V((0, -1.1, 15.0))
    m += [rod(mast, top, 0.2, WHITE, 8, 0.11), box((0, -1.6, 2.5), (0.9, 0.9, 0.7), DARK, bevel=0.06), rod((0, -1.3, 7.0), (0, 5.7, 7.5), 0.13, GREY, 7), rod((0, -1.35, 5.2), (0, 1.3, 7.1), 0.08, STEEL, 5)]
    m += [rod(top - UP * 0.5, p, 0.035, STEEL, 3) for p in ((3.2, 4.3, 1.8), (-3.2, 4.3, 1.8), (0, -3.3, 3.7))]
    rows = []
    for j in range(9):
        v = j / 8
        a, b = V((0, -1.28, 7.25)).lerp(top - UP * 0.35, v), V((0, 5.6, 7.7)).lerp(top + V((0, 0.35, -0.3)), v ** 0.9)
        row = []
        for i in range(8):
            u = i / 7
            p = a.lerp(b, u)
            bulge = 1.25 * math.sin(math.pi * u ** 0.75) * (1 - v) ** 0.5 * (0.35 + 0.65 * math.sin(math.pi * min(v + 0.25, 1)))
            row.append(p + EAST * bulge + V((0, 0.25 * math.sin(v * 3.1) * u, 0)))
        rows.append(row)
    sail = rgb(162, 78, 48)
    fabric.append(cloth(rows, 0.08, sail, lambda v, u: mix(LINEN, sail, 0.25) if 0.3 < v < 0.45 else mix(sail, DARK_WOOD, 0.18 * (round(v * 8) % 2)) if u < 0.95 else LINEN))
    fabric += [rod(rows[q][1] + EAST * 0.07, rows[q][6] + EAST * 0.07, 0.06, LINEN, 4) for q in (2, 5)] + [rope((0, 5.5, 7.4), (0, 4.6, 2.0), 0.1, 0.05, 3)]
    # seat, belt, box behind, small flag
    m += [box((0, 1.9, 2.55), (1.7, 1.9, 0.2), GREY, (4, 0, 0), bevel=0.05, edge=True), box((0, 3.05, 3.6), (1.7, 0.2, 2.2), GREY, (-14, 0, 0), bevel=0.05, edge=True)] + [box((s * 0.95, 2.1, 3.0), (0.16, 1.7, 0.8), ORANGE, bevel=0.05) for s in (-1, 1)]
    fabric += [box((0, 1.85, 2.75), (1.45, 1.7, 0.26), mix(OCHRE, DARK_WOOD, 0.3), (4, 0, 0), bevel=0.1), box((0, 2.9, 3.7), (1.45, 0.26, 1.8), mix(OCHRE, DARK_WOOD, 0.3), (-14, 0, 0), bevel=0.1)]
    m += [box((0, 4.4, 2.6), (1.9, 1.5, 1.2), WHITE, bevel=0.07, edge=True), box((0, 4.4, 3.24), (1.95, 0.4, 0.1), ORANGE, bevel=0)] + [spar((s * 0.9, 1.6, 2.2), (s * 0.5, -0.9, 2.1), 0.09, STEEL) for s in (-1, 1)] + [box((s * 0.85, -2.2, 2.1), (0.9, 0.5, 0.12), STEEL, (20, 0, 0), bevel=0) for s in (-1, 1)]
    fabric += [s6.sack((1.35, 4.4, 1.9), 0.5, 1.5, rng, LINEN, 10, 0, 12), streamer(top - UP * 0.1, 1.9, 0.45, ORANGE, 3, 0.25, 6)]
    recolor(m, wear)
    recolor(m, lambda p, q: mix(q, SALT, 0.55 * smooth((1.3 + 0.6 * nz(p.x, p.y, p.z) - p.z) / 1.3)))
    ANCHORS["dn_sail_car"] = {"anchors": {"seat": anchor((0, 1.9, 2.9), (0, -1, 0)), "stand": anchor((4.5, 0.5, 0), (-1, 0, 0))}, "colliders": [], "note": "Front -Z, sail to the east when it stands in world axes. Flat hard ground."}
    return finish(mat(METAL, m) + mat(FABRIC, fabric), reach=1.1)


def dn_crane():
    """Salvage crane. The jib looks to the front (-Y) and holds a plate of the hull over the crates; the winch stands at its foot."""
    rng = random.Random(810)
    m, wood, flat = [], [], lambda a, b, w, c: beam(a, b, w, c, bevel=0)
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        m += [flat((x * 1.2, y * 1.2, 1.6), (x * 4.0, y * 4.0, 0.25), 0.55, ORANGE), box((x * 4.1, y * 4.1, 0.1), (1.7, 1.7, 0.4), DARK, (0, 0, 45), bevel=0.06), rod((x * 1.1, y * 1.1, 5.0), (x * 3.5, y * 3.5, 0.6), 0.13, STEEL, 5), rod((x * 4.1, y * 4.1, -1.0), (x * 4.1, y * 4.1, 0.9), 0.16, STEEL, 6)]
    m += lattice((0, 0, 0.6), (0, 0, 13.0), 2.5, 2.1, 6, GREY, 0.28)
    m += [lathe([(1.7, 13.0), (1.9, 13.05), (1.9, 13.5), (1.6, 13.6), (1.6, 13.9), (0, 13.9)], STEEL, 14, [DARK, ORANGE, ORANGE, STEEL, STEEL, STEEL])]
    m += [box((0, 0.6, 14.1), (2.6, 5.4, 0.4), GREY, bevel=0.06, edge=True), box((0, 2.9, 15.0), (2.5, 1.5, 1.7), DARK, bevel=0.1, edge=True), box((0, 2.9, 16.0), (2.3, 1.3, 0.35), ORANGE, bevel=0.05)]
    tip = V((0, -11.4, 23.3))
    m += lattice((0, -1.2, 14.4), tip, 1.7, 0.7, 8, WHITE, 0.22)
    m += [flat((s * 1.0, 1.0, 14.2), (0, 1.6, 19.5), 0.25, GREY) for s in (-1, 1)] + [rod((0, 1.6, 19.4), tip, 0.07, STEEL, 4), rod((0, 1.6, 19.4), (0, 3.2, 16.0), 0.07, STEEL, 4), box(tip + UP * 0.1, (0.9, 0.8, 0.7), ORANGE, bevel=0.06)]
    m.append(put([lathe([(0, -0.2), (0.7, -0.2), (0.55, 0), (0.7, 0.2), (0, 0.2)], STEEL, 12)], tip + V((0, -0.5, -0.1)), roll=90)[0])
    # cable, hook, plate on four slings
    line = tip + V((0, -1.15, 0))
    hook = V((line.x, line.y, 14.4))
    m += [rod(line, hook, 0.07, DARK, 4), box(hook, (0.7, 0.5, 0.9), ORANGE, bevel=0.06), o.tube([hook - UP * 0.4, hook - UP * 0.9, hook + V((0.35, 0, -1.25)), hook + V((0.1, 0, -1.6)), hook + V((-0.3, 0, -1.3))], 0.11, STEEL, 6, 3)]
    rows = []
    arc = lambda u, v, d=0.0: V(((u - 0.5) * 7.2, line.y + (v - 0.5) * 5.6, 9.6 - 1.1 * (2 * u - 1) ** 2 + 0.5 * (v - 0.5) + d))
    for i in range(3):
        for j in range(2):
            q = [arc(i / 3, j / 2), arc((i + 1) / 3, j / 2), arc((i + 1) / 3, (j + 1) / 2), arc(i / 3, (j + 1) / 2)]
            m += [o.panel(q, tint(ORANGE if (i, j) == (2, 0) else WHITE, rng, 0.06), 0.14, 0.04, 0.05, 0.25, out=UP), make([p - UP * 0.02 for p in q], [(0, 1, 2, 3)], DARK, face_out=-UP)]
    m += [flat(arc(u0, v, -0.2), arc(u1, v, -0.2), 0.3, STEEL) for v in (0.04, 0.5, 0.96) for u0, u1 in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1.06 if v < 0.9 else 1))]
    m += [rod(hook - UP * 1.45, arc(u, v, 0.1), 0.045, DARK, 4) for u in (0.12, 0.88) for v in (0.1, 0.9)]
    # winch at the foot, cable runs up inside the mast
    m += [box((0, 3.6, 0.35), (3.0, 2.2, 0.4), DARK, bevel=0.05)] + [box((s * 1.2, 3.6, 1.3), (0.25, 1.6, 1.8), GREY, bevel=0.05) for s in (-1, 1)]
    m.append(put([lathe([(0, -1.0), (0.8, -1.0), (0.8, -0.85), (0.5, -0.8), (0.5, 0.8), (0.8, 0.85), (0.8, 1.0), (0, 1.0)], STEEL, 12, [GREY, GREY, GREY, rgb(150, 120, 92), rgb(150, 120, 92), GREY, GREY, GREY])], (0, 3.6, 1.55), roll=90)[0])
    m += [box((2.1, 3.6, 1.1), (1.5, 1.3, 1.3), ORANGE, bevel=0.08, edge=True), rod((-1.3, 3.6, 1.55), (-1.9, 3.6, 1.55), 0.1, STEEL, 6), rod((-1.9, 3.6, 1.55), (-1.9, 3.2, 2.5), 0.1, STEEL, 6), rod((-1.9, 3.2, 2.5), (-2.5, 3.2, 2.5), 0.12, ORANGE, 6), rod((0, 3.3, 2.0), (0, 0.3, 13.2), 0.06, DARK, 4)]
    m += [rod((s * 0.45, -1.35, 0.6), (s * 0.45, -1.15, 13.0), 0.07, ORANGE, 4) for s in (-1, 1)] + [rod((-0.45, -1.33 + 0.015 * i, 1.2 + i * 1.05), (0.45, -1.33 + 0.015 * i, 1.2 + i * 1.05), 0.05, STEEL, 4) for i in range(11)]
    # crates and salvaged ribs
    for x, y, w, d, h, turn, z in ((-3.4, -8.6, 2.8, 2.3, 2.1, 8, 0), (-3.1, -8.5, 2.0, 1.8, 1.5, -12, 2.1), (-5.6, -6.6, 2.3, 2.2, 1.9, 31, 0)):
        c = [box((0, 0, h / 2 - (0.5 if z == 0 else 0) / 2), (w - 0.1, d - 0.1, h + (0.5 if z == 0 else 0)), mix(WOOD_LIGHT, DARK_WOOD, 0.3), bevel=0)]
        c += [box((sx * w / 2, sy * d / 2, h / 2), (0.24, 0.24, h + 0.06), DARK_WOOD, bevel=0) for sx in (-1, 1) for sy in (-1, 1)] + [box((0, sy * d / 2, q), (w, 0.14, 0.26), WOOD_LIGHT, bevel=0) for sy in (-1, 1) for q in (0.2, h / 2, h - 0.15)] + [box((sx * w / 2, 0, q), (0.14, d, 0.26), WOOD_LIGHT, bevel=0) for sx in (-1, 1) for q in (0.2, h / 2, h - 0.15)] + [box((0, sy * 0.3 * d, h + 0.06), (w + 0.1, 0.55, 0.12), tint(WOOD_LIGHT, rng, 0.1), bevel=0) for sy in (-1, 0, 1)]
        wood += put(c, (x, y, z), yaw=turn)
    wood += [flat((x, -9.6, 0.15), (x, -4.8, 0.15), 0.4, DARK_WOOD) for x in (2.6, 4.6)]
    m += [flat((1.6, y, 0.55), (5.8, y + 0.3, 0.55), 0.36, tint(STEEL, rng, 0.1)) for y in (-8.9, -8.2, -7.4)] + [o.panel([(1.9, -7.0, 0.4), (5.4, -6.8, 0.4), (5.3, -5.0, 0.4), (1.8, -5.2, 0.4)], WHITE, 0.14, 0, 0.05, 0.2, out=UP)]
    recolor(m, wear)
    o.dust(m + wood, -0.5, 1.5, amount=0.45)
    ANCHORS["dn_crane"] = {"anchors": {"stand": anchor((-3.5, 5.2, 0), (-0.4, 1, 0)), "hook": anchor(hook), "load": anchor((0, line.y, 8.6)), "lamp": anchor(tip - UP * 1)}, "colliders": [], "note": "Jib to -Z, reach 12.6. The plate hangs free with 7.6 studs of air below. Feet on a square of 9."}
    return finish(mat(METAL, m) + mat(WOOD, wood), reach=1.3)


def sand_board(long=7.0, wide=1.75, body=WOOD_LIGHT, stripe=RUST, seed=1):
    """Board with a turned up nose at -Y; lies on z = 0. Returns wood, fabric."""
    rows = []
    for i in range(13):
        t = i / 12
        y = (t - 0.5) * long
        half = wide / 2 * (1 - max(0.32 - t, 0) ** 2 * 9.2) ** 0.6 * (1 - max(t - 0.8, 0) ** 2 * 7)
        z = 0.1 + 1.1 * max(0.3 - t, 0) ** 1.6 * 5 + 0.25 * max(t - 0.85, 0) * 2
        rows.append([V((half * q, y, z - 0.07 * (1 - q * q))) for q in (-1, -0.45, -0.18, 0.18, 0.45, 1)])
    def tone(a, b):
        c = mix(body, DARK_WOOD, 0.12 + 0.12 * math.sin(b * 30 + seed))
        if 0.35 < b < 0.65:
            c = stripe
        return stripe if 0.05 < a < 0.14 or a > 0.93 else c
    wood = [mat(WOOD, cloth(rows, 0.17, body, tone))[0]]
    fabric = []
    for y, turn in ((-0.75, 12), (1.3, -10)):
        strap = k.tube([(-0.55, 0, 0.14, 0.09), (-0.4, 0, 0.5, 0.09), (0, 0, 0.62, 0.09), (0.4, 0, 0.5, 0.09), (0.55, 0, 0.14, 0.09)], INDIGO, sides=5, steps=1)
        o.warp([strap], lambda p: V((p.x, p.y * 2.6, p.z)))
        pad = box((0, 0, 0.17), (1.1, 0.85, 0.07), mix(LINEN, DARK_WOOD, 0.3), bevel=0)
        fabric += put([strap, pad], (0, y, 0), yaw=turn)
    return wood, mat(FABRIC, fabric)


def dn_board():
    wood, fabric = sand_board()
    ANCHORS["dn_board"] = {"anchors": {"stand": anchor((0, 0.3, 0.25), (0, -1, 0))}, "colliders": [], "note": "Lies flat, nose to -Z, origin below the middle."}
    return finish(wood + fabric, reach=0.5)


def dn_board_shack():
    """Open hut of the board maker. Walls stand in the west and the south against wind and sun; the work looks to the north and the east."""
    rng = random.Random(812)
    wood, fabric, rocks, boxes = [], [], [], []
    deck = 0.8
    for i in range(12):
        y = -4.9 + 0.89 * i
        wood.append(s6.board((-6.2 + rng.uniform(-0.15, 0.15), y, deck - 0.11), (6.2 + rng.uniform(-0.15, 0.15), y, deck - 0.11), 0.83, 0.22, rng, rng.choice((DARK_WOOD, mix(DARK_WOOD, WOOD_LIGHT, 0.5), mix(DARK_WOOD, WOOD_LIGHT, 0.7)))))
    wood += [log((x, -5.4, deck - 0.5), (x, 5.4, deck - 0.5), 0.3, 3 + x, sides=6) for x in (-5, 0, 5)]
    tops = {(1, -1): 9.0, (1, 1): 8.2, (-1, -1): 10.2, (-1, 1): 9.4}
    for (sx, sy), z in tops.items():
        wood.append(log((sx * 6.0, sy * 4.9, -3.0), (sx * 5.9, sy * 4.8, z), 0.34, 10 + sx * 2 + sy, sides=7, thin=0.85))
        boxes.append(collider((sx * 5.95, sy * 4.85, z / 2 - 1), (0.7, 0.7, z + 2)))
        fabric.append(s6.wrap(V((sx * 5.9, sy * 4.8, z - 0.35)), 0.31, rng, 3, 0.09, sides=7))
    wood += [log((6.6, sy * 4.85, tops[1, sy] - 0.1), (-6.9, sy * 4.85, tops[-1, sy] + 0.05), 0.26, 20 + sy, sides=6) for sy in (-1, 1)]
    at = lambda u, v: V((6.9 - 13.8 * u, -6.2 + 12.2 * v, (9.15 + 1.2 * u) * (1 - v) + (8.3 + 1.25 * u) * v + 0.25))
    wood += [log(at(u, 0.01) - UP * 0.02, at(u, 0.99) - UP * 0.02, 0.17, 30 + i, sides=5) for i, u in enumerate((0.04, 0.27, 0.5, 0.73, 0.96))]
    # roof: reed mats in laps, cloth over the sunny half
    for j in range(5):
        v0, v1 = j / 5 - 0.02, (j + 1) / 5 + 0.03
        rows = [[at(i / 12, v0 + (v1 - v0) * q) + UP * (0.24 + 0.16 * (1 - q) + 0.05 * nz(i, j * 3, q)) for i in range(13)] for q in (0, 0.5, 1)]
        tone = tint(rgb(178, 146, 98), rng, 0.1)
        fabric.append(cloth(rows, 0.16, tone, lambda a, b, c=tone: mix(c, DARK_WOOD, 0.22 * (0.5 + 0.5 * math.sin(b * 70)) + 0.15 * a)))
    grid = [[at(u, v) + UP * (0.55 + 0.06 * math.sin(u * 30) - 0.06 * math.sin(v * 9)) for u in [0.06 + 0.5 * i / 9 for i in range(10)]] for v in [0.1 + 0.8 * j / 5 for j in range(6)]]
    fabric += s6.banded(grid, 0.08, [(2, RUST), (4, LINEN), (7, RUST), (9, LINEN)])
    boxes.append(tilted(at(0.5, 0.5) + UP * 0.2, (13.9, 12.4, 0.5), Matrix.Rotation(math.radians(4.1), 3, "X") @ Matrix.Rotation(math.radians(5.1), 3, "Y")))
    boxes[-1] = tilted(at(0.5, 0.5) + UP * 0.2, (13.9, 12.4, 0.5), Matrix([(at(0.9, 0.5) - at(0.1, 0.5)).normalized() * -1, (at(0.5, 0.9) - at(0.5, 0.1)).normalized(), (at(0.9, 0.5) - at(0.1, 0.5)).cross(at(0.5, 0.9) - at(0.5, 0.1)).normalized() * -1]).transposed())
    # walls: wattle of slats, west closed, south up to shoulder height
    for i in range(9):
        z = deck + 0.45 + 0.78 * i
        wood.append(s6.board((6.05, -4.6, z), (6.05, 4.6, z), 0.16, 0.7, rng, rng.choice((DARK_WOOD, mix(DARK_WOOD, WOOD_LIGHT, 0.35)))))
        if i < 6:
            wood.append(s6.board((-5.6, 5.0, z), (5.8, 5.0, z), 0.16, 0.7, rng, rng.choice((DARK_WOOD, mix(DARK_WOOD, WOOD_LIGHT, 0.35)))))
    wood += [log((5.75, 0, deck - 0.3), (5.75, 0, 7.9), 0.2, 41, sides=6), log((0, 4.7, deck - 0.3), (0, 4.7, deck + 4.9), 0.2, 42, sides=6)]
    boxes += [collider((6.05, 0, 4.4), (0.5, 9.6, 7.4)), collider((0, 5.0, 3.1), (12, 0.5, 4.8)), collider((0, 0, deck - 0.5), (12.6, 10.6, 1.0), walk=True), slope((0, -7.4, 0), (0, -5.3, deck), 12.0, 0.4), slope((-8.3, 0, 0), (-6.2, 0, deck), 10.0, 0.4)]
    rocks += [s6.stone((x, -6.2, -0.2), (w, 1.5, 1.1), rng, BEDS[i], (0, 0, rng.uniform(-3, 3)), crook=0.06) for i, (x, w) in enumerate(((-2.0, 2.3), (0.4, 2.4), (2.8, 2.2)))] + [s6.stone((-7.1, y, -0.2), (1.5, 2.3, 1.1), rng, BEDS[i + 1], (0, 0, rng.uniform(-3, 3)), crook=0.06) for i, y in enumerate((-1.3, 1.1))]
    # rack along the south wall: four boards stand in it
    wood += [log((-3.9, 4.1, deck + z), (3.6, 4.1, deck + z), 0.13, 50 + i, WOOD_LIGHT, 6) for i, z in enumerate((3.9,))] + [box((-0.15, 3.3, deck + 0.22), (7.6, 0.25, 0.44), DARK_WOOD, bevel=0)]
    wood += [log((x, 4.1, deck), (x, 4.1, deck + 4.2), 0.14, 53 + round(x), sides=6) for x in (-3.9, 3.6)]
    for x, tones, long in ((-2.9, (rgb(168, 130, 92), INDIGO), 6.6), (-0.95, (rgb(150, 108, 76), OCHRE), 7.0), (1.0, (rgb(178, 146, 104), RUST), 6.2), (2.75, (rgb(132, 96, 70), LINEN), 6.8)):
        w, c = sand_board(long, 1.6, *tones, seed=round(x))
        for ob in w + c:
            ob.data.transform(Matrix.Translation((x, 2.95, deck + long / 2 + 0.02)) @ Matrix.Rotation(math.radians(-81), 4, "X") @ Matrix.Rotation(0, 4, "Z"))
        wood, fabric = wood + w, fabric + c
    boxes.append(collider((-0.1, 3.5, deck + 3.2), (7.8, 1.9, 6.4)))
    # the one in work lies upside down on trestles, shavings below
    w, _ = sand_board(7.0, 1.75, rgb(206, 170, 124), rgb(196, 158, 112), 5)
    wood += put(w, (-0.6, -1.3, deck + 2.95), yaw=82, pitch=0, roll=180)
    for x in (-2.6, 1.3):
        wood += [log((x, -2.3, deck + 2.55), (x + 0.1, -0.3, deck + 2.55), 0.17, 60 + round(x), sides=6)] + [log((x + d, y, deck), (x, y + 0.1, deck + 2.5), 0.11, 62, WOOD_LIGHT, 5) for d in (-0.6, 0.6) for y in (-2.0, -0.6)]
    boxes.append(collider((-0.6, -1.3, deck + 1.45), (7.0, 2.0, 2.9)))
    for i in range(16):
        a, r = rng.uniform(0, TAU), rng.uniform(0.3, 1.5)
        c = V((-0.6 + math.cos(a) * r * 1.6, -1.3 + math.sin(a) * r, deck + 0.04))
        wood.append(make([c, c + V((0.5, 0.1, 0.12)), c + V((0.45, 0.35, 0.02)), c + V((0, 0.25, 0.1))], [(0, 1, 2, 3)], tint(rgb(214, 178, 128), rng, 0.1), face_out=UP))
    wood += put([box((0, 0, 0.16), (1.1, 0.34, 0.3), DARK_WOOD, bevel=0.04), rod((0.3, 0, 0.3), (0.38, 0, 0.62), 0.07, WOOD_LIGHT, 5), box((-0.25, 0, 0.36), (0.4, 0.26, 0.2), WOOD_LIGHT, bevel=0)], (0.4, -1.4, deck + 3.02), yaw=75)
    # bench in the west with wax pot and templates
    wood += [s6.board((4.9, -3.9, deck + 2.5), (4.9, 1.6, deck + 2.5), 1.5, 0.2, rng, WOOD_LIGHT)] + [log((4.9 + d, y, deck), (4.9 + d * 0.8, y, deck + 2.4), 0.14, 70 + round(y), sides=6) for y in (-3.5, 1.2) for d in (-0.5, 0.5)]
    boxes.append(collider((4.95, -1.15, deck + 1.3), (1.7, 5.7, 2.6)))
    rocks += s6.vessel((4.9, 0.7, deck + 2.6), 0.9, "wide", rng, rgb(118, 76, 62), lid=False) + s6.vessel((4.6, -0.4, deck + 2.6), 0.55, "bowl", rng, rgb(168, 116, 84))
    wood += s6.mallet(V((4.8, -2.4, deck + 2.75)), 40)
    fabric += [s6.sack((5.0, 3.2, deck), 0.75, 1.9, rng, LINEN, 20, 2, 3), s6.coil((-5.2, 2.6, deck), 0.6, rng, 3, 0.1, LINEN), streamer((-5.9, -4.8, 10.1), 1.8, 0.45, RUST, 2, 0.4, 5)]
    rocks.append(mound((6.9, 0.3, -0.05), 1.5, 5.4, 1.5, seed=6))
    ANCHORS["dn_board_shack"] = {"anchors": {"stand": anchor((-0.6, -3.9, deck), (0, -1, 0)), "counter": anchor((0, -8.5, 0), (0, 1, 0)), "rack": anchor((-0.1, 2.0, deck + 3)), "board": anchor((-0.6, -1.3, deck + 3.1))}, "colliders": boxes,
                                 "note": "Open to the north (-Z) and the east (+X). Deck 0.8 above the origin, posts go 3 deep. Shade under the roof, 13 x 12."}
    return finish(mat(WOOD, wood) + mat(FABRIC, fabric) + rocks, reach=1.3)


def cups(p, r, color, seed=0.0):
    """Wheel of three half balls."""
    out = [lathe([(0.16, -0.25), (0.2, 0.2), (0, 0.3)], DARK, 7)]
    for i in range(3):
        a = seed + i / 3 * TAU
        c, side = polar(a) * r, polar(a + math.pi / 2)
        out.append(rod((0, 0, 0), c, 0.05, STEEL, 4))
        ob = lathe([(0.06, -0.36), (0.3, -0.24), (0.38, 0.0), (0.33, 0.0), (0.2, -0.2), (0, -0.24)], color, 9, [color, color, worn(color), SOOT, SOOT, SOOT])
        ob.data.transform(Matrix.Translation(c) @ side.to_track_quat("Z", "X").to_matrix().to_4x4())
        out.append(ob)
    return put(out, p)


def dn_wind_mast():
    """Measures the wind at two heights. Three times two stays; the vane points into the wind, to the west."""
    rng = random.Random(813)
    m = lattice((0, 0, -1.2), (0, 0, 19.0), 1.35, 0.95, 10, WHITE, 0.16, False)
    m += [box((0, 0, 0.1), (2.6, 2.6, 0.5), DARK, (0, 0, 15), bevel=0.08), rod((0, 0, 18.6), (0, 0, 25.0), 0.13, GREY, 7), lathe([(0.75, 18.9), (0.75, 19.2), (0.16, 19.4)], ORANGE, 8)]
    for z0 in (6.0, 14.0):  # warning bands
        leg = lambda i, z: UP.to_track_quat("Z", "Y").to_matrix() @ (polar((i + 0.5) / 3 * TAU) * 0.577 * (1.35 - 0.4 * (z + 1.2) / 20.2)) + UP * z
        m += [beam(leg(i, z0), leg(i, z0 + 1.9), 0.21, ORANGE, bevel=0) for i in range(3)]
    m += [rod((-2.0, 0, 23.2), (2.0, 0, 23.2), 0.08, GREY, 5), rod((2.0, 0, 23.2), (2.0, 0, 24.3), 0.07, GREY, 5)]
    m += cups((2.0, 0, 24.5), 0.95, ORANGE, 0.4) + cups((0, 0, 25.5), 1.15, WHITE, 0.9)
    m += [rod((-2.0, 0, 23.2), (-2.0, 0, 24.2), 0.07, GREY, 5), rod((-3.3, 0.05, 24.3), (-0.7, -0.05, 24.3), 0.06, STEEL, 5), rod((-0.8, 0, 24.3), (-0.3, 0, 24.3), 0.16, ORANGE, 6, 0.02), box((-3.5, 0, 24.45), (1.1, 0.06, 1.1), ORANGE, (0, 12, 0), bevel=0)]
    m += [rod((0, 0, 11.6), (1.9, 0, 11.6), 0.07, GREY, 5), rod((1.9, 0, 11.6), (1.9, 0, 12.1), 0.06, GREY, 5)] + cups((1.9, 0, 12.3), 0.8, WHITE, 0.1)
    for a in (math.pi / 2, math.pi / 2 + TAU / 3, math.pi / 2 + 2 * TAU / 3):
        p = polar(a) * 9.0
        m += [rod(polar(a) * 0.5 + UP * z, p + UP * 0.55, 0.045, STEEL, 4) for z in (10.5, 18.8)] + [rod(p - UP * 1.1 - polar(a) * 0.4, p + polar(a) * 0.22 + UP * 0.75, 0.16, ORANGE, 6), rod((p + UP * 0.55).lerp(polar(a) * 0.5 + UP * 10.5, 0.06), (p + UP * 0.55).lerp(polar(a) * 0.5 + UP * 10.5, 0.11), 0.11, DARK, 6)]
    # box of instruments in the north with sun panel, cable
    m += [box((0, -1.0, 4.0), (1.7, 0.9, 2.2), WHITE, bevel=0.08, edge=True), box((0, -1.47, 4.0), (1.3, 0.06, 1.7), GREY, bevel=0), rod((0.45, -1.5, 4.0), (0.45, -1.62, 4.0), 0.12, ORANGE, 6), box((0, -1.0, 5.2), (1.9, 1.15, 0.14), ORANGE, bevel=0)]
    m += [box((0, 1.5, 6.6), (2.6, 1.7, 0.12), rgb(44, 56, 78), (-38, 0, 0), bevel=0.03, edge=True), beam((0, 0.4, 6.2), (0, 1.5, 6.5), 0.14, GREY, bevel=0), o.tube([(0, -1.0, 2.9), (0.3, -0.9, 1.6), (0.35, -0.6, 0.5)], 0.07, o.C["rubber"], 5)]
    recolor(m, wear)
    o.dust(m, -0.5, 1.5, amount=0.5)
    ANCHORS["dn_wind_mast"] = {"anchors": {"stand": anchor((0, -3.2, 0), (0, 1, 0)), "cups": anchor((0, 0, 25.5))}, "colliders": [], "note": "Stays end 9 studs out: south, and north west / north east at 30 degrees. Keep ways clear of them."}
    return finish(mat(METAL, m), reach=0.9)


def vertebra(tone=CREAM, seed=1, triangles=1300):
    """Neck bone of something huge, axis along Y: spool, arch with a high blade, two wings, two hooks."""
    parts = [k.tube([(0, -1.9, 0, 1.45), (0, -1.5, 0, 1.6), (0, -0.6, 0, 1.15), (0, 0.6, 0, 1.15), (0, 1.5, 0, 1.65), (0, 1.9, 0, 1.5)], tone, sides=14, steps=2)]
    parts += [k.tube([(0, 0.2, 0.9, 0.95), (0, 0.5, 2.1, 0.6), (0, 1.0, 3.3, 0.42), (0, 1.5, 4.1, 0.5)], tone, sides=8, steps=3), k.tube([(0, -0.6, 1.2, 0.6), (0, 0.4, 2.4, 0.5), (0, 1.1, 3.4, 0.3)], tone, sides=8, steps=2)]
    for s in (-1, 1):
        parts += [k.tube([(s * 0.8, 0.0, 0.4, 0.7), (s * 2.0, 0.3, 0.55, 0.45), (s * 3.1, 0.7, 0.3, 0.38), (s * 3.5, 0.9, 0.1, 0.45)], tone, sides=8, steps=3), k.tube([(s * 0.6, -0.9, 1.0, 0.5), (s * 0.9, -1.9, 1.7, 0.4), (s * 0.95, -2.5, 1.9, 0.3)], tone, sides=7, steps=2)]
    ob = k.fuse(parts, 0.2, triangles, 3)
    def g(p, _):
        c = mix(tone, rgb(150, 104, 76), min(max(0.1 + 0.8 * nz(p.x * 0.7, p.y * 0.7, p.z * 0.7 + seed), 0), 0.9))
        return mix(c, rgb(104, 72, 58), 0.6 * max(nz(p.x * 2.3, p.y * 0.8, p.z * 2.3 + seed) * 1.3 - 0.15, 0))
    recolor(ob, g)
    return mat(ROCK, ob)[0]


def dn_dig():
    """Dig site. One bone is half out of the cut face in the south, one lies free in the string grid; sieve and spoil in the east."""
    rng = random.Random(814)
    rocks, wood, fabric = [], [], []
    block = L.clay_block((2.2, 4.6, 0), 7.2, 2.5, -1, 4.3, 6, 40, 5, taper=0.1, rim=0.6, roof=0.12, power=4, rough=1.6)
    beds = ((0.6, ROSE_ := rgb(190, 118, 92)), (1.5, rgb(140, 74, 58)), (2.3, CREAM), (3.1, ROSE_), (3.7, rgb(206, 150, 116)), (9, SAND))
    recolor(block, lambda p, c: mix(next(t for z, t in beds if p.z + 0.25 * nz(p.x * 0.4, p.y * 0.4, 1) < z), SAND, 0.15 + 0.3 * max(nz(p.x, p.y, p.z), 0)))
    rocks.append(block)
    bone = vertebra(seed=3)
    bone.data.transform(Matrix.Translation((3.4, 1.7, 1.9)) @ Matrix.Rotation(math.radians(28), 4, "Z") @ Matrix.Rotation(math.radians(-16), 4, "X") @ Matrix.Rotation(math.radians(24), 4, "Y"))
    small = vertebra(mix(CREAM, WHITE, 0.3), 8, 900)
    small.data.transform(Matrix.Translation((-2.6, -2.6, 0.25)) @ Matrix.Rotation(math.radians(-52), 4, "Z") @ Matrix.Rotation(math.radians(74), 4, "Y") @ Matrix.Scale(0.66, 4))
    rocks += [bone, small]
    # floor of the dig, darker and brushed flat, bank of spoil round it
    gx, gy = [-7.0 + 2.6 * i for i in range(6)], [-5.6 + 2.5 * j for j in range(3)]
    pts = [V((-8.0 + 15.0 * i / 8, -6.4 + 8.2 * j / 5, 0.07 + 0.07 * nz(i * 0.9, j * 0.9, 4))) for j in range(6) for i in range(9)]
    rocks.append(mat(ROCK, make(pts, [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in range(5) for i in range(8)], rgb(168, 112, 84), [mix(rgb(160, 104, 78), SAND, 0.9 if p.x in (-8.0, 7.0) or p.y < -6.3 else 0.3 * abs(nz(p.x, p.y, 2))) for p in pts], face_out=UP, name="Floor"))[0])
    for x in gx:
        for y in gy:
            wood.append(rod((x, y, -0.8), (x + rng.uniform(-0.04, 0.04), y, 0.85), 0.07, ORANGE if (x, y) in ((gx[0], gy[0]), (gx[5], gy[0])) else WOOD_LIGHT, 5))
    fabric += [rope((gx[0], y, 0.7), (gx[5], y, 0.7), 0.03, 0.035, 5) for y in gy] + [rope((x, gy[0], 0.72), (x, gy[2], 0.72), 0.02, 0.035, 2) for x in gx]
    # ladder up the cut, board on the top
    foot, top = V((7.2, 0.0, -0.3)), V((6.9, 2.3, 5.9))
    wood += [log(foot + V((d, 0, 0)), top + V((d, 0, 0)), 0.14, 5 + round(d * 2), sides=6) for d in (-0.8, 0.8)] + [rod(foot.lerp(top, 0.12 + 0.14 * i) - V((0.95, 0.08, 0)), foot.lerp(top, 0.12 + 0.14 * i) + V((0.95, -0.08, 0)), 0.09, WOOD_LIGHT, 5) for i in range(6)]
    # roof of cloth over the bone and the cut
    poles = {(0, 0): (-3.6, -1.1, 8.4), (1, 0): (7.9, -1.3, 7.6), (0, 1): (-5.9, 6.0, 9.4), (1, 1): (8.9, 6.6, 8.6)}
    for (i, j), p in poles.items():
        wood.append(log((p[0] * 1.02, p[1], -1.2), p, 0.24, 20 + i * 2 + j, sides=7, thin=0.8))
        out = V((1 if i else -1, 1 if j else -1, 0)).normalized()
        peg = V((p[0], p[1], 0)) + out * (2.4 if j == 0 else 1.6)
        fabric += [rope(V(p) - UP * 0.2, peg + UP * 0.3, 0.15, 0.05, 5), s6.wrap(V(p) - UP * 0.3, 0.2, rng, 3, 0.07, sides=6)]
        wood.append(log(peg - UP * 0.8, peg + UP * 0.55 + out * 0.15, 0.12, 30 + i, WOOD_LIGHT, 5))
    grid = []
    for j in range(8):
        v = j / 7
        grid.append([sum((V(poles[a, b]) * ((u if a else 1 - u) * (v if b else 1 - v)) for a in (0, 1) for b in (0, 1)), V((0, 0, 0))) + UP * (0.1 - 1.1 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.06 * math.sin(u * 21 + v * 5)) for u in [i / 11 for i in range(12)]])
    fabric += s6.banded(grid, 0.09, [(3, LINEN), (4, RUST), (7, mix(LINEN, SAND, 0.25)), (8, RUST), (11, LINEN)])
    # sieve on four legs, fine heap below, spoil heap in the lee
    s = V((-8.0, 2.2, 0))
    wood += [box(s + V((0, y, 2.7)), (3.2, 0.16, 0.6), WOOD_LIGHT, bevel=0) for y in (-1.0, 1.0)] + [box(s + V((x, 0, 2.7)), (0.16, 2.1, 0.6), WOOD_LIGHT, bevel=0) for x in (-1.55, 1.55)] + [log(s + V((x * 1.9, y * 1.2, -0.6)), s + V((x * 1.3, y * 0.9, 2.6)), 0.12, 40, sides=5) for x in (-1, 1) for y in (-1, 1)]
    wood += [rod(s + V((x, -0.95, 2.55)), s + V((x, 0.95, 2.55)), 0.03, DARK, 3) for x in [-1.4 + 0.28 * i for i in range(11)]] + [rod(s + V((-1.5, y, 2.58)), s + V((1.5, y, 2.58)), 0.03, DARK, 3) for y in (-0.66, -0.33, 0, 0.33, 0.66)]
    rocks += [mound(s + UP * -0.05, 1.6, 1.3, 1.2, seed=5), mound((-7.8, -1.6, -0.05), 1.3, 1.6, 0.9, 1.4, seed=12)]
    rocks += [s6.stone((-7.9 + 0.5 * i, 2.0 + 0.3 * (i % 2), 2.78), (0.4, 0.34, 0.3), rng, CREAM if i == 1 else BEDS[i % 4], crook=0.2) for i in range(4)]
    # table with finds: jacket of plaster, brushes
    wood += [s6.board((-0.3, 0.55, 1.9), (-3.0, 0.9, 1.9), 1.2, 0.16, rng, WOOD_LIGHT)] + [log((x, y, -0.2), (x, y, 1.85), 0.1, 50, sides=5) for x in (-0.6, -2.7) for y in (0.35, 1.05)]
    rocks += [s6.stone((-1.1, 0.7, 2.25), (1.1, 0.7, 0.55), rng, rgb(226, 220, 206), (0, 0, 14), crook=0.15), s6.stone((-2.3, 0.85, 2.13), (0.6, 0.4, 0.3), rng, CREAM, (0, 0, 40), crook=0.2)]
    wood += [rod((-1.9, 0.4, 2.02), (-1.5, 0.55, 2.02), 0.05, DARK_WOOD, 5)] + s6.bucket((-0.9, -3.6, 0.1), 0.5, 0.9, rng, 20, False, 8)
    ANCHORS["dn_dig"] = {"anchors": {"stand": anchor((-5.0, -0.2, 0.1), (1, 0, 0)), "sieve": anchor((-8.0, -0.3, 0.1), (0, 1, 0)), "bone": anchor((3.4, 0.5, 2.4), (0, -1, 0)), "approach": anchor((0, -8.5, 0), (0, 1, 0))}, "colliders": [],
                         "note": "Open to the north (-Z). The cut face in the south may stand against a slope. Flat ground, shade under the cloth."}
    return finish(rocks + mat(WOOD, wood) + mat(FABRIC, fabric), reach=1.3)


def dn_grinder():
    """Stones are ground here. The stream passes on the west side and turns an undershot wheel; its shaft drives the grindstone over a tub."""
    rng = random.Random(815)
    wood, rocks, metal = [], [], []
    hub, r = V((4.2, 0.4, 2.5)), 3.0
    wheel = []
    for x in (-0.55, 0.55):
        wheel += [k.tube([(x, math.cos(a) * (r - 0.35), math.sin(a) * (r - 0.35), 0.17) for a in [i / 16 * TAU for i in range(17)]], DARK_WOOD, sides=5, steps=1)]
        wheel += [beam((x, -math.cos(a) * (r - 0.3), -math.sin(a) * (r - 0.3)), (x, math.cos(a) * (r - 0.3), math.sin(a) * (r - 0.3)), 0.2, mix(DARK_WOOD, WOOD_LIGHT, 0.3), bevel=0) for a in (0.2, 0.2 + math.pi / 4, 0.2 + math.pi / 2, 0.2 + 3 * math.pi / 4)]
    for i in range(12):
        a = i / 12 * TAU
        wheel.append(box((0, math.cos(a) * (r - 0.3), math.sin(a) * (r - 0.3)), (1.5, 1.05, 0.13), tint(WOOD_LIGHT, rng, 0.15), (math.degrees(a), 0, 0), bevel=0, crook=0.04))
    wood += put(wheel, hub)
    s6.wet(wood, lambda p: smooth((1.2 - p.z) / 1.6), 0.5)
    wood += [log(hub + V((1.5, 0, 0)), hub + V((-6.3, 0, 0)), 0.3, 3, sides=8, thin=1.0)]
    metal += [lathe([(0.3, -0.12), (0.4, -0.12), (0.4, 0.12), (0.3, 0.12)], STEEL, 9) for _ in range(4)]
    for ob, x in zip(metal, (1.2, -1.2, -3.2, -6.0)):
        put([ob], hub + V((x, 0, 0)), roll=90)
    for x in (hub.x + 1.5, hub.x - 1.45, hub.x - 6.0):  # bearings
        wood += [log((x, hub.y - 1.3, -1.8 if x > 2 else -0.8), (x, hub.y - 0.1, hub.z - 0.25), 0.22, round(x), sides=6), log((x, hub.y + 1.3, -1.8 if x > 2 else -0.8), (x, hub.y + 0.1, hub.z - 0.25), 0.22, round(x) + 5, sides=6), box((x, hub.y, hub.z - 0.3), (0.5, 1.1, 0.4), DARK_WOOD, bevel=0.04)]
    # grindstone with worn rim, tub below
    gx = hub.x - 4.4
    rocks.append(put([lathe([(0.3, -0.45), (1.55, -0.45), (1.66, -0.36), (1.58, 0.05), (1.68, 0.38), (1.55, 0.45), (0.3, 0.45)], rgb(176, 150, 132), 20, [BEDS[1], rgb(186, 160, 140), rgb(206, 184, 164), rgb(150, 126, 112), rgb(206, 184, 164), rgb(186, 160, 140), BEDS[1]])], (gx, hub.y, hub.z), roll=90)[0])
    shape = [(gx - 0.95, hub.y - 1.9), (gx + 0.95, hub.y - 1.95), (gx + 1.05, hub.y + 1.9), (gx - 1.0, hub.y + 1.95)]
    rocks.append(s6.tub(shape, -0.9, 1.15, 0.3, 0.35, rgb(178, 122, 92), rng))
    metal.append(s6.sheet([(gx + (x - gx) * 0.8, hub.y + (y - hub.y) * 0.85, 0.9) for x, y in shape], rgb(122, 132, 122)))
    wood += [s6.board((gx - 1.3, hub.y - 2.3, 2.0), (gx + 1.3, hub.y - 2.3, 2.0), 0.8, 0.16, rng, WOOD_LIGHT)] + [log((gx + d, hub.y - 2.3, -0.5), (gx + d, hub.y - 2.3, 1.9), 0.13, 9, sides=5) for d in (-1.1, 1.1)]  # rest for the hands
    wood += [lathe([(0.6, 0), (0.55, 0.1), (0.5, 1.3), (0.62, 1.42), (0, 1.45)], mix(DARK_WOOD, WOOD_LIGHT, 0.5), 8)]
    put(wood[-1:], (gx, hub.y - 4.0, 0))
    # table in the east: from rough to polished
    wood += [s6.board((-5.2, -3.6, 2.45), (-5.2, 2.6, 2.45), 0.95, 0.2, rng, WOOD_LIGHT), s6.board((-4.2, -3.5, 2.45), (-4.2, 2.7, 2.45), 0.95, 0.2, rng, mix(DARK_WOOD, WOOD_LIGHT, 0.5))] + [log((x, y, -0.6), (x, y, 2.35), 0.17, round(x + y), sides=6) for x in (-5.4, -4.0) for y in (-3.0, 2.0)]
    gems = (rgb(84, 142, 138), rgb(196, 128, 66), rgb(226, 206, 180), rgb(70, 84, 112), rgb(150, 70, 52))
    for (x, y), size, tone in (((-4.8, -2.7), 0.95, rgb(150, 86, 62)), ((-4.5, -1.3), 0.85, rgb(112, 78, 66)), ((-5.0, 0.0), 0.95, rgb(168, 116, 84))):
        rocks += s6.vessel((x, y, 2.55), size, "bowl", rng, tone)
        for q in range(5):
            p = polar(q * 1.9) * 0.24 * size
            rocks.append(s6.stone((x + p.x, y + p.y, 2.55 + 0.42 * size), (0.26, 0.22, 0.2), rng, gems[(q + round(y)) % 5], crook=0.1, amount=0.05))
    for i, (x, y) in enumerate(((-4.4, 1.2), (-5.1, 1.9))):  # two finished ones
        ob = lathe([(0.05, 0), (0.42, 0.12), (0.5, 0.35), (0.34, 0.62), (0, 0.7)], gems[i], 10, [mix(gems[i], BASALT, 0.3), gems[i], mix(gems[i], WHITE, 0.25), gems[i], mix(gems[i], WHITE, 0.5)])
        rocks += put([ob], (x, y, 2.55))
    for i, (x, y, q) in enumerate(((-2.2, 3.6, 1.3), (-3.4, 3.9, 1.0), (-2.7, 4.3, 0.8), (-1.0, 4.0, 0.9), (-2.7, 3.7, 0.8))):  # rough ones wait in the south
        rocks.append(s6.stone((x, y, q * 0.3 + (0.95 if i == 4 else 0)), (q * 1.2, q, q), rng, (BASALT, BEDS[0], gems[0], CREAM, gems[1])[i], crook=0.25))
    wood += s6.wicker(V((-5.2, 4.1, 0)), 0.65, 0.95, rng, 9, 4) + s6.bucket((1.1, -2.9, 0), 0.5, 0.9, rng, 40, True, 9)
    rocks += [s6.stone((2.55, y, -0.45), (0.9, 1.9, 1.5), rng, BEDS[i % 4], (0, 0, rng.uniform(-3, 3)), crook=0.08) for i, y in enumerate((-3.6, -1.8, 2.6, 4.3))]  # edge of the stream
    for ob in rocks:
        ob["mat"] = ROCK
    ANCHORS["dn_grinder"] = {"anchors": {"stand": anchor((gx, hub.y - 5.4, 0), (0, 1, 0)), "table": anchor((-7.6, -0.5, 0), (1, 0, 0)), "wheel": anchor(hub)}, "colliders": [],
                             "note": "The stream runs along Z on the west side: water from x = -3 to -6 (Roblox), surface about -0.4, bed -1.2 or deeper. Everything east of x = -3 on flat ground."}
    return finish(rocks + mat(WOOD, wood) + mat(METAL, metal), reach=1.0)


def dn_gauge():
    """Water gauge: staff with marks, float in its cage, cable over the head to the pointer, cabinet on the land side (+Y)."""
    rng = random.Random(816)
    m, wood, rocks = [], [], []
    wood.append(beam((0, 0, -3.0), (0, 0, 11.4), 0.8, mix(DARK_WOOD, WOOD_LIGHT, 0.35), 0.7, bevel=0.06, crook=0.03, cuts=3))
    s6.wet(wood, lambda p: smooth((2.2 - p.z) / 2.0), 0.5)
    m.append(box((0, -0.42, 4.9), (1.15, 0.12, 10.6), WHITE, bevel=0.03, edge=True))
    for i in range(20):  # marks: every fifth runs across
        z = 0.0 + 0.5 * i + 0.25
        big = i % 5 == 0
        m.append(box(((0 if big else 0.28 * (1 if i // 5 % 2 else -1)), -0.5, z), (1.1 if big else 0.5, 0.05, 0.2), ORANGE if big else DARK, bevel=0))
    # cage with float
    cx = 1.25
    m += [rod((cx + a * 0.45, b * 0.45 - 0.1, -1.2), (cx + a * 0.45, b * 0.45 - 0.1, 9.4), 0.06, GREY, 5) for a in (-1, 1) for b in (-1, 1)]
    for z in (0.2, 3.2, 6.2, 9.2):
        m += [lathe([(0.66, -0.08), (0.74, -0.08), (0.74, 0.08), (0.66, 0.08), (0.66, -0.07)], STEEL, 10), beam((0.35, -0.1, z), (cx - 0.6, -0.1, z), 0.16, STEEL, bevel=0)]
        put([m[-2]], (cx, -0.1, z))
    fl = lathe([(0, -0.5), (0.3, -0.4), (0.42, 0), (0.3, 0.4), (0.08, 0.5), (0.08, 0.7), (0, 0.7)], ORANGE, 10, [ORANGE, ORANGE, ORANGE, WHITE, WHITE, STEEL, STEEL])
    m += put([fl], (cx, -0.1, 1.1))
    m += [rod((cx, -0.1, 1.7), (cx, -0.1, 11.3), 0.03, DARK, 3), rod((-cx, -0.1, 11.3), (-cx, -0.1, 6.0), 0.03, DARK, 3), lathe([(0, 0), (0.26, 0.04), (0.26, 0.9), (0.08, 1.0), (0, 1.0)], DARK, 8), box((-0.85, -0.42, 6.4), (0.7, 0.06, 0.16), ORANGE, bevel=0)]
    put([m[-2]], (-cx, -0.1, 5.1))
    m += [beam((-cx, -0.1, 11.5), (cx, -0.1, 11.5), 0.22, GREY, bevel=0)] + [put([lathe([(0, -0.1), (0.36, -0.1), (0.28, 0), (0.36, 0.1), (0, 0.1)], STEEL, 10)], (x - 0.3 * (1 if x > 0 else -1), -0.1, 11.45), pitch=90)[0] for x in (-cx, cx)]
    m += [box((0, 0, 11.85), (1.6, 1.3, 0.14), ORANGE, (0, 6, 0), bevel=0.02)]
    # cabinet and step for the reader
    m += [box((0, 1.1, 4.6), (1.9, 1.3, 2.5), WHITE, bevel=0.1, edge=True), box((0, 1.15, 5.98), (2.2, 1.7, 0.16), GREY, (-7, 0, 0), bevel=0.03), box((0, 1.78, 4.6), (1.5, 0.08, 2.0), GREY, bevel=0.02), rod((0, 1.8, 5.05), (0, 1.9, 5.05), 0.45, WHITE, 12), box((0.08, 1.93, 5.15), (0.06, 0.03, 0.5), ORANGE, (0, 35, 0), bevel=0), rod((0.5, 1.8, 4.0), (0.5, 1.95, 4.0), 0.1, ORANGE, 6)]
    m += [beam((s * 0.6, 0.3, 3.2), (s * 0.6, 1.5, 3.4), 0.16, GREY, bevel=0) for s in (-1, 1)]
    wood += [log((s * 0.3, 0.2, 7.2), (s * 2.3, 2.6, -1.5), 0.2, 4 + s, sides=6) for s in (-1, 1)]
    rocks += [s6.stone((x, y, z), (w, d, h), rng, t, crook=0.14) for x, y, z, w, d, h, t in ((-0.95, 0.5, -0.5, 1.6, 1.5, 1.7, BEDS[0]), (0.9, 0.95, -0.6, 1.5, 1.4, 1.5, BEDS[1]), (-0.1, -0.95, -0.9, 1.7, 1.2, 1.4, BASALT), (0, 2.9, -0.35, 2.6, 1.6, 1.1, BEDS[3]))]
    for ob in rocks:
        ob["mat"] = ROCK
    recolor(m, wear)
    recolor(m, lambda p, q: mix(q, rgb(84, 92, 74), 0.5 * smooth((2.0 - p.z) / 1.8)))
    ANCHORS["dn_gauge"] = {"anchors": {"stand": anchor((0, 4.6, 0), (0, -1, 0)), "float": anchor((cx, -0.1, 1.1)), "water": anchor((0, -0.5, 1.0))}, "colliders": [], "note": "Marks look to -Z (out over the water), the reader stands at +Z on the bank. Water level 1.0 above the origin, post goes 3 deep."}
    return finish(mat(METAL, m) + mat(WOOD, wood) + rocks, reach=0.9)



# ---------------------------------------------------------------- export, pictures

MATERIAL = {**L.MATERIAL, ROCK: "Sandstone"}
STONE = {"dn_lantern": "Slate"}
ORDER = ("dn_bridge", "dn_pad", "dn_kite_post", "dn_lantern", "dn_hull", "dn_salt_pier", "dn_rock_house", "dn_salt_pans", "dn_sail_car", "dn_crane", "dn_board_shack", "dn_board", "dn_wind_mast", "dn_dig", "dn_grinder", "dn_gauge")
MODELS = {n: globals()[n] for n in ORDER if n in globals()}


FLOOR = {"dn_bridge": -9.0}  # where the ground of the picture lies


def shoot(name, pieces, folder, size=(440, 360)):
    """0 black from the front, 1 from the north west, 2 from the south east (both at a player's eye), 3 from above; then EXTRA."""
    scene = bpy.context.scene
    L.shoot(name, pieces, folder / f"{name}_1.png", "color", size)  # builds stage, floor and figure
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.dimensions.x > 900:
            ob.location.z = FLOOR.get(name, 0)
    camera, points = scene.camera, [v.co for ob in pieces.values() for v in ob.data.vertices if v.co.z > FLOOR.get(name, 0) - 0.1]
    frame = points[:: max(len(points) // 900, 1)]
    middle = V([(min(p[i] for p in frame) + max(p[i] for p in frame)) / 2 for i in range(3)])
    reach = max((p - middle).length for p in frame)

    def take(key, eye, goal, lens=None):
        camera.location = eye
        camera.rotation_euler = (V(goal) - V(eye)).to_track_quat("-Z", "Y").to_euler()
        if lens:
            camera.data.lens = lens
        else:
            turn = camera.rotation_euler.to_matrix().transposed()
            wide = max(max(abs(q.x / q.z), abs(q.y / q.z) * size[0] / size[1]) for q in (turn @ (p - camera.location) for p in frame))
            camera.data.angle = 2 * math.atan(wide * 1.06)
        scene.render.filepath = str(folder / f"{name}_{key}.png")
        bpy.ops.render.render(write_still=True)

    for key, way, up in ((2, (-0.75, 1, 0), None), (3, (-0.55, -1, 0), 0.75)):
        way = V(way).normalized()
        eye = V((middle.x, middle.y, 5 if up is None else middle.z + reach * 1.7 * up)) + way * (reach * 2.0 + 3)
        take(key, eye, middle)
    for i, (eye, goal, lens) in enumerate(EXTRA.get(name, ())):
        take(4 + i, eye, goal, lens)
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            ob.data.materials.clear()
            ob.data.materials.append(L.look("figure", "black"))
            if len(ob.data.polygons) == 1 and ob.dimensions.x > 900:
                ob.hide_render = True
    node = scene.world.node_tree.nodes["Background"]
    node.inputs[0].default_value, node.inputs[1].default_value = (1, 1, 1, 1), 1
    take(0, V((middle.x, middle.y - reach * 2.2 - 3, 5)), middle)


def sheet(files, path, columns):
    cells = []
    for file in files:
        image = bpy.data.images.load(str(file))
        cells.append(np.array(image.pixels[:], dtype=np.float32).reshape(image.size[1], image.size[0], 4)[::-1])
    cells += [np.ones_like(cells[0])] * (-len(cells) % columns)
    full = np.concatenate([np.concatenate(cells[i : i + columns], 1) for i in range(0, len(cells), columns)])[::-1]
    image = bpy.data.images.new("Sheet", full.shape[1], full.shape[0])
    image.pixels.foreach_set(full.ravel())
    image.filepath_raw, image.file_format = str(path), "JPEG"
    image.save()


def boxes_look(name, folder):
    """Draws the boxes of dunes_b.json alone (back from Roblox axes), green = walked on."""
    data = json.loads((Path(__file__).parents[2] / "world" / "anchors" / "dunes_b.json").read_text(encoding="utf-8"))[name]
    k.reset()
    parts = []
    s = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    for c in data["colliders"]:
        x, y, z = (math.radians(t) for t in c["turn"])
        turn = s.transposed() @ (Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(z, 3, "Z")) @ s
        if c["walk"] and max(abs(c["turn"][0]), abs(c["turn"][2])) > 32:
            print("ERROR too steep", name, c)
        ob = box((0, 0, 0), (c["size"][0], c["size"][2], c["size"][1]), (0.3, 0.7, 0.35) if c["walk"] else (0.8, 0.45, 0.3), bevel=0)
        k._paint(ob, [tuple(ob["color"])] * len(ob.data.vertices))
        ob.data.transform(Matrix.Translation((-c["at"][0], c["at"][2], c["at"][1])) @ turn.to_4x4())
        parts.append(ob)
    shoot(f"{name}", {METAL: k.keep(parts)}, folder)


def write_anchors(name, pieces, low, high):
    file = Path(__file__).parents[2] / "world" / "anchors" / "dunes_b.json"
    known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    own = ANCHORS.get(name, {"anchors": {}, "colliders": [], "note": ""})
    known[name] = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "triangles": {m: len(ob.data.loop_triangles) for m, ob in pieces.items()}, **own}
    known = {n: known[n] for n in ORDER if n in known}
    file.write_text(json.dumps(known, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    shots = folder / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    names = [a for a in arguments[1:] if a[0] != "-"] or ([] if {"--sheet", "--boxes"} & set(arguments) else list(MODELS))
    for name in names:
        k.reset()
        pieces = MODELS[name]()
        for kind, ob in pieces.items():
            ob.name = f"{name}_{kind}"
            base = kind.split("_")[-1]
            k.export(ob, folder / f"{ob.name}.json", {"material": STONE.get(name, MATERIAL[base]) if base == ROCK else MATERIAL[base]})
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        low, high = ([round(fn(p[i] for p in points), 1) for i in range(3)] for fn in (min, max))
        count = {kind: len(ob.data.loop_triangles) for kind, ob in pieces.items()}
        print("TOTAL", name, sum(count.values()), count, "x", low[0], high[0], "y", low[1], high[1], "z", low[2], high[2], "boxes", len(ANCHORS.get(name, {}).get("colliders", [])))
        write_anchors(name, pieces, low, high)
        if "--dry" not in arguments:
            shoot(name, pieces, shots)
    if "--boxes" in arguments:
        (folder / "boxes").mkdir(exist_ok=True)
        own = [n for n in ("dn_bridge", "dn_pad", "dn_kite_post", "dn_hull", "dn_salt_pier", "dn_rock_house", "dn_board_shack")]
        for n in own:
            boxes_look(n, folder / "boxes")
        sheet([folder / "boxes" / f"{n}_{i}.png" for n in own for i in (1, 2, 3)], folder / "boxes.jpg", 6)
    k.reset()
    if names and "--dry" not in arguments:
        sheet([q for n in names for q in [shots / f"{n}_{i}.png" for i in range(4)] + sorted(shots.glob(f"{n}_[4-9].png"))], folder / "look.jpg", 4)
    if "--sheet" in arguments:
        sheet([shots / f"{n}_{i}.png" for n in MODELS for i in (1, 2, 3)], folder / "sheet.jpg", 6)


if __name__ == "__main__":
    main()
