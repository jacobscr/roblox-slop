"""blender -b --factory-startup --python tools/model/stage6_port.py -- OUT_DIR [models] [--clay] [--shot=NAME] [--nopics] [--facts]

Port of the village and landing platform of the lake researchers (tools/model/AUFTRAG6.md). One landing place for two rockets that stands free on
legs, one on piles in the lake, and beside them four small places where somebody works: fuel, engine repair, freight, the board for newcomers. Three lamps.

BUILD[name] = (function returning {piece: mesh}, pieces). Blender (x, y, z) arrives in Roblox as (-x, z, y): west of the landing deck (Roblox -X,
where the ramp is) is +X here, the front (-Z) is -Y. `_pulse` and `_sock` are extra pieces because code moves them.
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

import kit as k
import outpost as o
import quarter_lake as lake
import quarter_terraces as t
from outpost import C, FABRIC, GLOW, METAL, STONE, WOOD, beam, box, cloth, done, dust, flat, hang, lathe, make, mat, panel, put, recolor, rod, tint, worn
from quarter_lake import LOG, MOSSY, ROPE, SILVER, bar, coil, lashing, log, plank, rope, solid, sp, timber

mix, TAU, V, UP = k.mix, math.tau, Vector, Vector((0, 0, 1))
PULSE, SOCK, DARK, STEEL, CREAM, PAINT = "pulse", "sock", C["metal_dark"], C["steel"], C["metal"], C["paint"]
ROBLOX = {**o.ROBLOX, PULSE: "Neon", SOCK: "Fabric"}
PLATE = mix(C["steel"], C["metal"], 0.22)
FACTS = Path(__file__).parents[2] / "world" / "anchors" / "stage6_port.json"


# ---------------------------------------------------------------- helpers

def sheet(corners, color, nu=3, nv=3, gap=0.06, rim=0.24, thick=0.16, edge=None, z=0.0):
    """Floor plate between four corners (x, y), anticlockwise: a skirt, a worn rim and inner points that can carry soot."""
    p = [V((*c[:2], 0)) for c in corners]
    wide, deep = ((p[1] - p[0]).length + (p[2] - p[3]).length) / 2, ((p[3] - p[0]).length + (p[2] - p[1]).length) / 2
    lines = lambda n, long: [gap / long, (gap + rim) / long] + [(gap + rim) / long + (1 - 2 * (gap + rim) / long) * i / n for i in range(1, n)] + [1 - (gap + rim) / long, 1 - gap / long]
    us, vs = lines(nu, wide), lines(nv, deep)
    at = lambda u, v: p[0].lerp(p[1], u).lerp(p[3].lerp(p[2], u), v)
    edge = edge or mix(color, worn(color), 0.6)
    verts = [at(u, v) + UP * z for v in vs for u in us]
    n, m = len(us), len(vs)
    colors = [edge if i in (0, n - 1) or j in (0, m - 1) else color for j in range(m) for i in range(n)]
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]
    ring, start = [0, n - 1, m * n - 1, (m - 1) * n], len(verts)  # the skirt needs only the corners
    verts += [verts[i] for i in ring] + [verts[i] - UP * thick for i in ring]
    colors += [edge] * 4 + [mix(color, C["soot"], 0.7)] * 4
    faces += [(start + 4 + i, start + 4 + (i + 1) % 4, start + (i + 1) % 4, start + i) for i in range(4)]
    return make(verts, faces, color, colors, face_out=(0, 0, 1), name="Sheet")


def inset(corners, by):
    """Convex outline (x, y), anticlockwise, moved inwards."""
    out, n = [], len(corners)
    for i in range(n):
        a, b, c = (V(corners[j % n][:2]) for j in (i - 1, i, i + 1))
        n1, n2 = V((-(b - a).y, (b - a).x)).normalized(), V((-(c - b).y, (c - b).x)).normalized()
        half = n1 + n2
        out.append(b + half / max(half.length_squared / 2, 0.2) * by)
    return out


def clip(poly, outline):
    """Convex polygon cut to a convex outline, both anticlockwise, (x, y)."""
    poly = [V(p[:2]) for p in poly]
    for i in range(len(outline)):
        a, b = V(outline[i - 1][:2]), V(outline[i][:2])
        e = b - a
        side = lambda p: e.x * (p.y - a.y) - e.y * (p.x - a.x)
        out = []
        for j in range(len(poly)):
            p, q = poly[j - 1], poly[j]
            sp_, sq = side(p), side(q)
            if (sp_ < 0) != (sq < 0):
                out.append(p.lerp(q, sp_ / (sp_ - sq)))
            if sq >= 0:
                out.append(q)
        poly = out
        if len(poly) < 3:
            return []
    return poly


def paint(shapes, plates, color, z=0.03, fade=0.35, seed=0, under=PLATE):
    """Flat paint on plates: every shape is cut at the joints, worn away in patches."""
    verts, faces, paints = [], [], []
    for plate in plates:
        for shape in shapes:
            poly = clip(shape, plate)
            if len(poly) < 3 or abs(sum(a.x * b.y - b.x * a.y for a, b in zip(poly, poly[1:] + poly[:1]))) < 0.02:
                continue
            faces.append(tuple(range(len(verts), len(verts) + len(poly))))
            for p in poly:
                verts.append((p.x, p.y, z))
                paints.append(mix(color, under, min(max(fade + 0.9 * noise.noise(V((p.x * 0.8, p.y * 0.8, seed * 3.1))), 0), 0.85)))
    return make(verts, faces, color, paints, face_out=(0, 0, 1), name="Paint")


def arc(c, r0, r1, a0, a1, rng, step=8.0, drop=0.0, rough=0.0):
    """Quads of a painted ring from a0 to a1 (degrees)."""
    n = max(round((a1 - a0) / step), 1)
    at = lambda r, a: (c[0] + math.cos(math.radians(a)) * r, c[1] + math.sin(math.radians(a)) * r)
    lows, highs = [r0 + rng.uniform(0, rough) for _ in range(n + 1)], [r1 - rng.uniform(0, rough) for _ in range(n + 1)]
    out = []
    for i in range(n):
        if rng.random() >= drop:
            a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            out.append([at(lows[i], a), at(highs[i], a), at(highs[i + 1], b), at(lows[i + 1], b)])
    return out


def dots(points, radius, color, z=0.025, sides=5):
    """Flat bolt heads in a floor."""
    verts, faces = [], []
    for x, y in points:
        faces.append(tuple(range(len(verts), len(verts) + sides)))
        verts += [(x + math.cos(i / sides * TAU) * radius, y + math.sin(i / sides * TAU) * radius, z) for i in range(sides)]
    return make(verts, faces, color, face_out=(0, 0, 1), name="Dots")


def section(a, b, width, high, color, flange=0.14, web=0.16, up=UP, light=True, caps=True):
    """I-beam from a to b; a and b lie in the middle of its top."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    side = way.cross(up).normalized()
    top = side.cross(way).normalized()
    w, s = width / 2, web / 2
    shape = [(-w, 0), (w, 0), (w, -flange), (s, -flange), (s, flange - high), (w, flange - high), (w, -high), (-w, -high), (-w, flange - high), (-s, flange - high), (-s, -flange), (-w, -flange)]
    n = len(shape)
    verts = [p + side * x + top * y for p in (a, b) for x, y in shape]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    for base in (0, n) if caps else ():
        faces += [tuple(base + i for i in f) for f in ((11, 0, 1, 2), (10, 11, 2, 3), (9, 10, 3, 4), (8, 9, 4, 5), (7, 8, 5, 6))]
    inner, rim = mix(color, C["soot"], 0.3), mix(color, worn(color), 0.55) if light else color
    return make(verts, faces, color, [inner if i % n in (3, 4, 9, 10) else rim if i % n in (1, 2, 5, 6, 7, 8, 11, 0) else color for i in range(2 * n)], name="Section")


def fin(at, way, wide, high, color):
    """Stiffener on a beam: plate that stands out by `wide` along `way`, three sides."""
    at, way = V(at), V(way)
    side, h = V((-way.y, way.x, 0)) * 0.07, UP * high / 2
    a, b = at - way * 0.02, at + way * wide
    pts = [p + q for q in (-h, h) for p in (a - side, b - side, b + side, a + side)]
    dark = mix(color, C["soot"], 0.35)
    return make(pts, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], color, [dark, worn(color), worn(color), dark] * 2, face_out=way, name="Fin")


def footing(x, y, top, low, size, seed=0):
    """Block of cast stone with broken edges, wider below."""
    rng = random.Random(seed)
    ob = box((0, 0, (top + low) / 2), (size * 1.2, size * 1.2, top - low), tint(mix(C["rock"], C["rock_dark"], 0.25), rng, 0.1), (0, 0, rng.uniform(-4, 4)), bevel=0.13 if size > 2.2 else 0, crook=0.03, taper=0.8, cuts=size > 1.6, seed=seed)
    return mat(STONE, put(ob, (x, y, 0)))


def grating(x0, x1, y0, y1, along="x", pitch=0.56, bar_=0.2, z=0.0, cross=2.2):
    """Steel grating: bearing bars over a dark pan, so nothing flickers from afar."""
    out = [make([(x0, y0, z - 0.3), (x1, y0, z - 0.3), (x1, y1, z - 0.3), (x0, y1, z - 0.3)], [(0, 1, 2, 3)], mix(C["soot"], DARK, 0.35), face_out=(0, 0, 1), name="Pan")]
    long, wide = (x1 - x0, y1 - y0) if along == "x" else (y1 - y0, x1 - x0)
    def strip(c, w, lo, hi, color, flip, drop=0.0):
        a, b = c - w / 2, c + w / 2
        pts = [(lo, a, -0.3), (lo, a, -drop), (lo, b, -drop), (lo, b, -0.3), (hi, a, -0.3), (hi, a, -drop), (hi, b, -drop), (hi, b, -0.3)]
        pts = [(x0 + p, y0 + q, z + h) if not flip else (x0 + q, y0 + p, z + h) for p, q, h in pts]
        dark = mix(color, C["soot"], 0.6)
        return make(pts, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], color, [dark, color, color, dark] * 2, face_out=(0, 0, 1), name="Bar")
    n = max(round(wide / pitch), 2)
    tone = mix(STEEL, CREAM, 0.1)
    for i in range(n + 1):
        out.append(strip(min(max(i * wide / n, bar_ / 2), wide - bar_ / 2), bar_, 0, long, tone if i not in (0, n) else mix(tone, CREAM, 0.3), along != "x"))
    m = max(round(long / cross), 1)
    for i in range(m + 1):
        out.append(strip(min(max(i * long / m, 0.12), long - 0.12), 0.24 if i in (0, m) else 0.13, 0, wide, tone, along == "x", 0.0 if i in (0, m) else 0.05))
    return out


def flush_lamp(x, y, r=0.42, z=0.0):
    """Lamp let into the floor: steel ring, pane below its rim."""
    return [put(lathe([(r, 0.0), (r * 0.82, 0.07), (r * 0.7, 0.03)], DARK, 6, [DARK, worn(DARK), C["soot"]]), (x, y, z)),
            *mat(GLOW, put(lathe([(r * 0.72, 0.035), (0, 0.05)], C["lamp"], 6), (x, y, z)))]


def soot(centres, reach=4.6, fan=(0, 0), strong=0.84, seed=0, low=-0.25):
    """Blast marks round each centre: long uneven streaks, further to one side."""
    def f(p, c):
        if p.z < low:
            return c
        for i, (x, y) in enumerate(centres):
            r, a = math.hypot(p.x - x, p.y - y), math.atan2(p.y - y, p.x - x)
            way = reach + 3.4 * noise.noise(V((math.cos(a) * 3.1, math.sin(a) * 3.1, seed + i * 5.3))) + fan[1] * max(math.cos(a - math.radians(fan[0] + 150 * i)), 0) ** 2
            x_ = min(max(1.25 - r / way, 0), 1)
            if r < 11:
                c = mix(c, C["soot"], strong * x_ ** 0.8)
        return c
    return f


def count(pieces):
    out = {}
    for m, ob in pieces.items():
        ob.data.calc_loop_triangles()
        out[m] = len(ob.data.loop_triangles)
    return out


# ---------------------------------------------------------------- landing deck of the village

# What it is: a steel table for two rockets, level on its own legs although the slope falls away below it.
# Silhouette: one long thin line with a shadow gap under it, short feet on the hill side, tall braced legs on the valley side, one ramp.
STANDS = ((0, -11.5), (0, 11.5))
HX, HY, LANE = 11.0, 23.0, 1.5
RAMP = (HX, 18.5, -1.9, 3.5)  # x at the top, x at the foot, height of the foot, half width
NEW_PLATE = (1, 1, 2)  # side, row, column: replaced, the ring was never painted again


def landing_deck():
    rng = random.Random(61)
    top, frame, glow, pulse, stones, plates = [], [], [], [], [], []
    xs, ys = [-10.7, -5.4, 0, 5.4, 10.7], [LANE, 6.9, 12.2, 17.5, 22.7]
    # floor
    for s in (-1, 1):
        for i in range(4):
            for j in range(4):
                x0, x1, y0, y1 = xs[i], xs[i + 1], s * ys[j], s * ys[j + 1]
                y0, y1 = min(y0, y1), max(y0, y1)
                if j == 3 and i in (0, 3):
                    top += grating(x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, "y")
                    continue
                new = (s, j, i) == NEW_PLATE
                near = j in (1, 2) and i in (1, 2)
                base = mix(CREAM, STEEL, 0.12) if new else tint(mix(PLATE, DARK, rng.uniform(0, 0.16)), rng, 0.06)
                corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                top.append(sheet(corners, base, 4 if near else 3, 4 if near else 3))
                if not new:
                    plates.append(inset(corners, 0.07))
                d = 0.5
                top.append(dots([(x, y) for x in (x0 + d, x1 - d) for y in (y0 + d, y1 - d)], 0.13, C["soot"], sides=4))
    top += grating(-10.7, 10.7, -LANE + 0.05, LANE - 0.05, "x")
    # the two patterns: a broad broken ring, a thin double ring
    a, b = STANDS
    shapes = [q for i in range(4) for q in arc(a, 7.9, 9.2, 90 * i + 16, 90 * i + 74, rng, 7.3, 0.04, 0.1)]
    top.append(paint(shapes, plates, mix(k.rgb(214, 207, 192), CREAM, 0.3), seed=1, fade=0.12))
    shapes = arc(b, 8.55, 9.15, 0, 360, rng, 8, 0.03, 0.08) + arc(b, 7.1, 7.6, 0, 360, rng, 9, 0.05, 0.08)
    top.append(paint(shapes, plates, PAINT, seed=2, fade=0.12))
    # way out: two lines lead from the stands to the ramp
    lane = [[(6.3, s * 2.0 - 0.14), (10.5, s * 2.0 - 0.14), (10.5, s * 2.0 + 0.14), (6.3, s * 2.0 + 0.14)] for s in (-1, 1)]
    top.append(paint(lane, plates, k.rgb(214, 207, 192), seed=3, fade=0.2))
    for x, y in STANDS:
        ring = lathe([(1.35, -0.02), (1.35, 0.06), (1.2, 0.09), (0.78, 0.09), (0.74, 0.02)], DARK, 12, [DARK, worn(DARK), worn(DARK), STEEL, C["soot"]])
        top.append(put(ring, (x, y, 0)))
        top.append(dots([(x + math.cos(i * TAU / 6) * 1.0, y + math.sin(i * TAU / 6) * 1.0) for i in range(6)], 0.09, C["soot"], 0.1))
        pulse += mat(GLOW, put(lathe([(0.76, 0.05), (0, 0.08)], C["lamp"], 12), (x, y, 0)))
    for s in (-1, 1):
        for x, y in [(s * 10.15, y) for y in (-20.1, -11.5, -4.3, 4.3, 11.5, 20.1)] + [(s * 5.4, e) for e in (-22.1, 22.1)]:
            parts = flush_lamp(x, y)
            top, glow = top + parts[:1], glow + parts[1:]
    # kerb: short lengths with gaps where the rain runs off, orange at the corners and beside the ramp
    def kerb(p, q, n, ends=(True, True)):
        p, q = V((*p, 0)), V((*q, 0))
        way = (q - p).normalized()
        for i in range(n):
            a_, b_ = p.lerp(q, i / n) + way * 0.06, p.lerp(q, (i + 1) / n) - way * 0.06
            orange = (i == 0 and ends[0]) or (i == n - 1 and ends[1])
            c = mix(PAINT, C["rust"], rng.uniform(0.1, 0.4)) if orange else tint(mix(CREAM, STEEL, 0.3), rng, 0.08)
            side = V((-way.y, way.x, 0))
            pts = [e + side * w + UP * h for e in (a_, b_) for w, h in ((-0.15, -0.18), (-0.15, 0.24), (-0.08, 0.34), (0.08, 0.34), (0.15, 0.24), (0.15, -0.18))]
            frame.append(make(pts, [(j, j + 1, 7 + j, 6 + j) for j in range(5)] + [(0, 1, 2, 3, 4, 5), (6, 7, 8, 9, 10, 11)], c, [mix(c, C["soot"], 0.35), c, worn(c), worn(c), c, mix(c, C["soot"], 0.35)] * 2, name="Kerb"))
    kerb((-HX + 0.15, -HY), (-HX + 0.15, HY), 12)
    kerb((HX - 0.15, -HY), (HX - 0.15, -RAMP[3] - 0.1), 5)
    kerb((HX - 0.15, RAMP[3] + 0.1), (HX - 0.15, HY), 5)
    for s in (-1, 1):
        kerb((-HX + 0.35, s * (HY - 0.15)), (HX - 0.35, s * (HY - 0.15)), 6)
    # frame: dark tray under the floor, edge beams with stiffeners, cross beams, two long girders
    tray = [(-10.8, -22.8), (10.8, -22.8), (10.8, 22.8), (-10.8, 22.8)]
    frame.append(make([(x, y, -0.34) for x, y in tray], [(0, 1, 2, 3)], mix(C["soot"], DARK, 0.5), face_out=(0, 0, -1), name="Tray"))
    edge, inner = mix(STEEL, DARK, 0.35), mix(DARK, STEEL, 0.2)
    for s in (-1, 1):
        frame.append(section((s * 10.72, -22.9, -0.17), (s * 10.72, 22.9, -0.17), 0.5, 0.92, edge))
        frame.append(section((-10.5, s * 22.7, -0.17), (10.5, s * 22.7, -0.17), 0.5, 0.92, edge))
        for i in range(13):
            y = -20.7 + 3.45 * i
            if s < 0 or abs(y) > 3.6:
                frame.append(fin((s * 10.8, y, -0.63), (s, 0, 0), 0.15, 0.66, edge))
        for i in range(6):
            frame.append(fin((-8.5 + 3.4 * i, s * 22.78, -0.63), (0, s, 0), 0.15, 0.66, edge))
    rows = (-19.5, -7.0, 7.0, 19.5)
    for y in rows:
        frame.append(section((-10.6, y, -0.36), (10.6, y, -0.36), 0.7, 0.95, inner, caps=False))
    for y in (-13.2, 0, 13.2):
        frame.append(section((-10.6, y, -0.36), (10.6, y, -0.36), 0.4, 0.7, inner, caps=False))
    for x in (-9.3, 0):
        frame.append(section((x, -22.5, -0.5), (x, 22.5, -0.5), 0.6, 0.95, inner, caps=False))
    # legs
    def leg(x, y, foot_top, low, size, seed):
        stones.extend(footing(x, y, foot_top, low, size, seed))
        high = -1.3
        out = [box((x, y, foot_top + 0.1), (size * 0.72, size * 0.72, 0.24), DARK, bevel=0)]
        if high - foot_top > 0.6:
            out += [section((x, y, foot_top + 0.2), (x, y, high), 0.72, 0.72, edge, 0.13, 0.15, V((0, 1, 0)), caps=False)]
            out[-1].data.transform(Matrix.Translation((0, 0.36, 0)))
        else:
            out.append(box((x, y, (high + foot_top) / 2 + 0.1), (0.8, 0.8, high - foot_top), edge, bevel=0))
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)) if x < -5 else ():
            out.append(rod((x + sx * size * 0.28, y + sy * size * 0.28, foot_top + 0.2), (x + sx * size * 0.28, y + sy * size * 0.28, foot_top + 0.42), 0.1, CREAM, 5))
        return out
    east, mid, west = -9.3, 0.0, 9.3
    for i, y in enumerate(rows):
        frame += leg(west, y, -1.5, -4.0, 2.1, 10 + i) + leg(mid, y, -2.7, -6.4, 2.0, 20 + i) + leg(east, y, -5.5, -9.0, 2.3, 30 + i)
        frame.append(rod((east + 0.3, y, -5.0), (mid - 0.25, y, -1.5), 0.17, STEEL, 6))
        frame.append(box((east + 0.35, y, -4.95), (0.5, 0.16, 0.7), DARK, bevel=0))
        frame.append(rod((east - 0.1, y, -2.9), (east - 0.1 - 1.1, y, -1.35), 0.14, STEEL, 5))
    for y0, y1 in zip(rows, rows[1:]):  # valley side: crossed rods between the tall legs, plate where they meet
        lo, hi, mid_y = -4.9, -1.75, (y0 + y1) / 2
        for p, q in (((y0 + 0.3, lo), (y1 - 0.3, hi)), ((y0 + 0.3, hi), (y1 - 0.3, lo))):
            frame.append(rod((east, p[0], p[1]), (east, q[0], q[1]), 0.15, STEEL, 5))
        frame.append(box((east, mid_y, (lo + hi) / 2), (0.16, 0.9, 0.6), PAINT if y0 < 0 < y1 else DARK, bevel=0.04))
    # ramp: two beams, plates with cleats, kerb
    x0, x1, low, half = RAMP
    slope = V((x1 - x0, 0, low))
    at = lambda s, y, h=0.0: V((x0, y, 0)) + slope * s + UP * h
    for y in (-3.3, 3.3):
        frame.append(section(at(-0.01, y, -0.14), at(0.985, y, -0.14), 0.42, 0.72, edge))
    frame.append(beam(at(0.5, -3.2, -0.5), at(0.5, 3.2, -0.5), 0.4, inner, bevel=0))
    for i in range(3):
        a_, b_ = i / 3, (i + 1) / 3
        ob = sheet([(a_ * 7.5, -half), (b_ * 7.5, -half), (b_ * 7.5, half), (a_ * 7.5, half)], tint(mix(PLATE, DARK, 0.08), rng, 0.08), 2, 4)
        o.warp(ob, lambda p: V((x0 + p.x, p.y, p.z + low * p.x / 7.5)))
        top.append(ob)
    for i in range(8):
        s = (i + 0.6) / 8.2
        c = mix(STEEL, CREAM, 0.35)
        top.append(beam(at(s, -2.95, 0.0), at(s, 2.95, 0.0), 0.24, c, 0.13, bevel=0))
    for s in (-1, 1):
        frame.append(beam(at(0.0, s * 3.42, 0.14), at(0.99, s * 3.42, 0.14), 0.28, mix(PAINT, C["rust"], 0.25), 0.56, bevel=0.05))
        stones += footing(x1 - 3.4, s * 3.0, -1.35, -4.0, 1.2, 50 + s)
        stones += footing(x1 - 0.35, s * 2.6, -1.95, -4.0, 1.5, 52 + s)
        # lamp post at the foot
        px, py = x1 - 0.4, s * 4.35
        stones += footing(px, py, -1.45, -4.0, 1.0, 55 + s)
        post = [box((0, 0, 0.1), (0.62, 0.62, 0.16), DARK, bevel=0), rod((0, 0, 0.1), (0, 0, 2.35), 0.15, STEEL, 7), lathe([(0.17, 0.95), (0.21, 1.0), (0.21, 1.3), (0.17, 1.35)], PAINT, 7),
                lathe([(0.15, 2.28), (0.36, 2.36), (0.36, 2.46), (0.2, 2.5)], DARK, 8, [DARK, worn(DARK), DARK, DARK]), lathe([(0.25, 3.02), (0.46, 3.02), (0.4, 3.18), (0.12, 3.3), (0, 3.3)], DARK, 8, [DARK, worn(DARK), DARK, DARK, DARK])]
        post += [rod((math.cos(a_) * 0.33, math.sin(a_) * 0.33, 2.42), (math.cos(a_) * 0.33, math.sin(a_) * 0.33, 3.06), 0.035, DARK, 4) for a_ in (0.6, 2.17, 3.74, 5.31)]
        post += mat(GLOW, lathe([(0.24, 2.48), (0.27, 2.75), (0.24, 3.04)], C["lamp"], 7))
        frame += put(post, (px, py, -1.5))
    # power: box at the ramp, line along the edge beam, feed goes down the post into the ground
    frame += [box((10.98, -5.6, -0.72), (0.34, 1.1, 0.8), mix(C["olive"], DARK, 0.35), bevel=0.05), box((11.17, -5.6, -0.72), (0.05, 0.5, 0.3), PAINT, bevel=0)]
    frame.append(k.tube([(11.0, -6.2, -0.72, 0.07), (11.05, -9, -0.78, 0.07), (11.05, -15, -0.72, 0.07), (11.05, -20.8, -0.76, 0.07)], C["rubber"], sides=4, steps=2))
    frame.append(k.tube([(11.05, -5.3, -1.1, 0.09), (11.25, -5.1, -1.6, 0.09), (12.1, -5.0, -1.95, 0.09), (13.0, -5.0, -2.5, 0.09)], C["rubber"], sides=4, steps=2))
    # railing over the drop, a mast with a lamp at both ends of it
    rx = -HX + 0.15
    for i in range(9):
        y = -HY + 0.35 + i * (2 * HY - 0.7) / 8
        end = i in (0, 8)
        c = mix(PAINT, C["rust"], 0.2) if end else STEEL
        frame.append(box((rx, y, 0.42), (0.5, 0.5, 0.18), DARK, bevel=0))
        frame.append(rod((rx, y, 0.3), (rx, y, 5.9 if end else 3.15), 0.15 if end else 0.11, c, 7 if end else 5))
        if end:
            s = 1 if i else -1
            tip = V((rx + 1.15, y, 6.25))
            frame.append(rod((rx, y, 5.8), (rx + 0.35, y, 6.22), 0.11, c, 6))
            frame.append(rod((rx + 0.35, y, 6.22), tip, 0.11, c, 6))
            frame.append(put(lathe([(0.0, 0.12), (0.2, 0.1), (0.48, -0.16), (0.48, -0.24), (0.3, -0.24)], DARK, 9, [DARK, worn(DARK), worn(DARK), DARK, DARK]), tip))
            glow += mat(GLOW, put(lathe([(0.3, -0.2), (0.27, -0.46), (0, -0.52)], C["lamp"], 8), tip))
    for h, r in ((3.1, 0.13), (1.75, 0.08)):
        for i in range(4):  # four lengths, pushed into each other at the posts
            a_, b_ = (-HY + 0.35 + (i + f) * (2 * HY - 0.7) / 4 for f in (0, 1))
            frame.append(rod((rx, a_, h), (rx, b_, h), r, PAINT if h > 3 and i in (0, 3) else tint(mix(CREAM, STEEL, 0.4), rng, 0.08), 6))
    recolor(top, soot(STANDS, 5.2, (200, 2.6), seed=4))
    dust([ob for ob in flat(top) if max(v.co.x for v in ob.data.vertices) > 11.2], -2.1, -0.4, amount=0.5)
    dust(frame, -6.0, -1.6, amount=0.3)
    out = done(top + frame + glow + mat(STONE, stones), reach=1.6, shade=0.55, ground=0.0)
    out[PULSE] = done(pulse)[GLOW]
    return out


def facts_deck():
    x0, x1, low, half = RAMP
    anchors = {"stand_1": sp((*STANDS[0], 0), (1, 0)), "stand_2": sp((*STANDS[1], 0), (1, 0)), "ramp_top": sp((HX, 0, 0), (1, 0)), "ramp_foot": sp((x1, 0, low), (1, 0)),
               "lamp_1": sp((x1 - 0.4, -4.35, 1.25)), "lamp_2": sp((x1 - 0.4, 4.35, 1.25)), "lamp_3": sp((-HX + 1.3, -HY + 0.35, 5.6)), "lamp_4": sp((-HX + 1.3, HY - 0.35, 5.6)), "pulse_1": sp((*STANDS[0], 0.1)), "pulse_2": sp((*STANDS[1], 0.1))}
    boxes = [solid((0, 0, -0.6), (22, 46, 1.2), walk=True), t.ramp_box((x0 - 0.15, 0, 0.03), (x1 + 0.35, 0, low - 0.06), 7.0, 0.8)]
    boxes += [solid((-HX + 0.15, 0, 1.6), (0.3, 46, 3.4))] + [solid((0, s * (HY - 0.15), 0.1), (22, 0.3, 0.5)) for s in (-1, 1)] + [solid((HX - 0.15, s * (HY + half) / 2, 0.1), (0.3, HY - half, 0.5)) for s in (-1, 1)]
    for s in (-1, 1):
        kerb = t.ramp_box((x0, s * 3.42, 0.42), (x1, s * 3.42, low + 0.42), 0.3, 0.6, False)
        boxes += [kerb, solid((x1 - 0.4, s * 4.35, 0), (0.8, 0.8, 3.6))]
    for y in (-19.5, -7.0, 7.0, 19.5):  # tall legs: one can walk below on the valley side
        boxes.append(solid((-9.3, y, -5.0), (1.9, 1.9, 7.6)))
    return anchors, boxes, "Origin = middle of the floor. Ground wanted: y -1.7 at the ramp side (-X) and under the front half, it may fall to -7 at +X. Footings reach -4 at -X, -6.4 in the middle, -9 at +X. `_pulse` = the two panes in the middle of the stands, own piece so that they can pulse alone."


# ---------------------------------------------------------------- landing platform of the lake researchers

# What it is: an eight-sided timber stage on raking piles in open water, a steel floor let into it where the rocket stands, a walk to the shore.
# Silhouette: a flat crown, eight pile heads stick out above the floor, the legs spread below; the short walk and the sample boom make it lopsided.
# It stands between the boardwalk (front) and a low cliff close behind it: on that side nothing reaches past the rim, its piles stand under the floor.
WATER_AT, DEEP = -3.2, -18.0
AP = 13.0  # half width across the flats
TURN = 1 / math.cos(math.radians(22.5))
WALK = (3.0, 16.5, -1.2)  # half width, end, height of the end
BALCONY = (13.0, 21.0, 4.5)  # from, to (on -X here), half width
LADDER_X, BOLLARDS = 2.9, ((-4.1, 12.05), (-0.5, 12.05))  # drawn for the side +Y, `to_side` turns them to +X


def to_side(p):
    return V((p[1], -p[0], p[2]))


def walk_z(y):
    """Floor of the sloping walk."""
    return WALK[2] * min(max((-y - AP) / (WALK[1] - AP), 0), 1)


def oct_at(ap, q, z=0.0):
    """Corner q of an octagon with flats at the four sides; corner 0 lies at 22.5 degrees."""
    a = math.radians(22.5 + 45 * q)
    return V((math.cos(a) * ap * TURN, math.sin(a) * ap * TURN, z))


def board(a, b, c, d, z, thick, rng, color=None):
    """Floor board between four corners (ccw), sits a hair higher or lower than its neighbour; three stations so that it can carry shade."""
    color = color or tint(mix(LOG, SILVER, rng.uniform(0.15, 0.8)), rng, 0.1)
    z += rng.uniform(-0.035, 0.015)
    a, b, c, d = (V((p[0], p[1], z)) for p in (a, b, c, d))
    top = [a, b, c, d]
    verts = top + [p - UP * thick for p in top]
    end = mix(color, C["bark_dark"], 0.35)
    return mat(WOOD, make(verts, [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], color, [color] * 4 + [end] * 4, face_out=(0, 0, 1), name="Board"))[0]


def raking_pile(head, foot, r, top, seed):
    """Trunk from the lake bed through its deck corner; the head above the floor has a steel cap."""
    head, foot = V(head), V(foot)
    way = (head - foot).normalized()
    at = lambda z: head + way * ((z - head.z) / way.z)
    p = [(*at(z), q) for z, q in ((DEEP, r * 1.12), (-6, r * 1.06), (WATER_AT + 0.4, r), (top, r * 0.88))]
    return log(p, sides=6, steps=1, seed=seed), at


def lake_platform():
    rng = random.Random(83)
    top, metal, wood, glow = [], [], [], []
    # steel floor: eight sectors, an inner plate and two outer ones each
    a0, a1, a2 = 1.7, 5.3, 9.2
    plates, nut = [], []
    for q in range(8):
        i0, i1, m0, m1, e0, e1 = oct_at(a0, q), oct_at(a0, q + 1), oct_at(a1, q), oct_at(a1, q + 1), oct_at(a2, q), oct_at(a2, q + 1)
        for corners, n in (((i0, m0, m1, i1), 3), ((m0, e0, (e0 + e1) / 2, (m0 + m1) / 2), 3), (((m0 + m1) / 2, (e0 + e1) / 2, e1, m1), 3)):
            top.append(sheet(corners, tint(mix(mix(PLATE, DARK, rng.uniform(0.05, 0.3)), C["teal"], 0.06), rng, 0.07), n, n))
            plates.append(inset(corners, 0.07))
            nut += [tuple(p) for p in inset(corners, 0.45)] if n < 4 and len(plates) % 3 != 1 else []
    top.append(dots(nut, 0.1, mix(DARK, C["soot"], 0.3), sides=4))
    middle = [oct_at(a0 - 0.05, q) for q in range(8)]
    top.append(make([p + UP * 0.02 for p in middle] + [p * 0.62 + UP * 0.06 for p in middle] + [p - UP * 0.2 for p in middle], [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [(16 + i, 16 + (i + 1) % 8, (i + 1) % 8, i) for i in range(8)] + [tuple(range(8, 16))], DARK, [worn(DARK)] * 8 + [DARK] * 8 + [C["soot"]] * 8, face_out=(0, 0, 1), name="Hub"))
    shapes = arc((0, 0), 7.35, 8.5, -90 + 9, 270 - 9, rng, 7.0, 0.07, 0.16)
    top.append(paint(shapes, plates, mix(PAINT, C["rust"], 0.12), fade=0.28, seed=7))
    shapes = [[(-0.17 + s, -8.7), (0.17 + s, -8.7), (0.17 + s, -6.6), (-0.17 + s, -6.6)] for s in (-1.1, 1.1)]
    top.append(paint(shapes, plates, mix(PAINT, C["rust"], 0.12), fade=0.28, seed=8))  # the gap in the ring shows the way to the walk
    recolor(top, soot([(0, 0)], 4.4, (120, 2.8), seed=9))
    metal += top
    # steel curb between floor and timber
    for q in range(8):
        metal.append(beam(oct_at(a2 + 0.08, q, -0.1), oct_at(a2 + 0.08, q + 1, -0.1), 0.2, mix(STEEL, DARK, 0.3), 0.32, bevel=0))
    # timber ring: three boards to a side, butted over the spokes
    edges = [9.36, 10.62, 11.9, 13.15]
    for q in range(8):
        for r0, r1 in zip(edges, edges[1:]):
            p = [oct_at(r0 + 0.04, q), oct_at(r1 - 0.04, q), oct_at(r1 - 0.04, q + 1), oct_at(r0 + 0.04, q + 1)]
            e = (p[3] - p[0]).normalized() * 0.05
            cut = rng.uniform(0.32, 0.68)
            m0, m1 = p[0].lerp(p[3], cut), p[1].lerp(p[2], cut)
            wood += [board(p[0] + e, p[1] + e, m1 - e * 0.6, m0 - e * 0.6, 0, 0.34, rng), board(m0 + e * 0.6, m1 + e * 0.6, p[2] - e, p[3] - e, 0, 0.34, rng)]
    # frame: spokes, two rings of heavy beams, a dark tray below the steel
    metal.append(make([oct_at(a2, q, -0.36) for q in range(8)], [tuple(range(8))], mix(C["soot"], DARK, 0.5), face_out=(0, 0, -1), name="Tray"))
    for q in range(8):
        wood.append(timber(oct_at(1.0, q, -0.72), oct_at(12.6 if q in (1, 2) else 13.3, q, -0.72), 0.72, 100 + q, 0.72, tint(mix(LOG, C["bark_dark"], 0.3), rng, 0.1)))
        wood.append(timber(oct_at(12.62, q, -0.78), oct_at(12.62, q + 1, -0.78), 0.56, 110 + q, 0.95, tint(mix(LOG, C["bark_dark"], 0.15), rng, 0.1)))
        wood.append(timber(oct_at(7.4, q, -1.35), oct_at(7.4, q + 1, -1.35), 0.6, 120 + q, 0.6, mix(LOG, C["bark_dark"], 0.35)))
    # piles
    lines = []
    for q in range(8):
        a = math.radians(22.5 + 45 * q)
        d = V((math.cos(a), math.sin(a), 0))
        high = {5: -0.45, 6: -0.45, 3: 0.9, 4: 0.9, 0: 1.75, 1: -0.5, 2: -0.5, 7: 1.25}[q]
        r_ = 12.9 if q in (1, 2) else 14.42  # behind stands the cliff
        pile_, at = raking_pile(d * r_, d * (r_ if q in (1, 2) else 15.9) + UP * DEEP, 0.56, high, 130 + q)
        wood.append(pile_)
        lines.append(at)
        metal.append(put(lathe([(0.62, -0.2), (0.7, -0.16), (0.7, 0.16), (0.62, 0.2)], DARK, 6, [C["soot"], worn(DARK), DARK, C["soot"]]), at(-0.8)))
        if high > 0:
            metal.append(put(lathe([(0.58, -0.18), (0.6, 0.04), (0.3, 0.16), (0, 0.19)], mix(DARK, C["rust"], 0.3), 7, [C["soot"], worn(DARK), mix(DARK, C["rust"], 0.3), DARK]), at(high)))
            metal.append(beam(d * 13.0 + UP * -0.72, d * 14.5 + UP * -0.72, 0.3, DARK, 0.5, bevel=0))
        if q % 2 == 0:
            b = V((math.cos(a + 0.39), math.sin(a + 0.39), 0))
            wood.append(log([(*(b * 8.9 + UP * DEEP), 0.5), (*(b * 7.6 + UP * -6), 0.48), (*(b * 7.3 + UP * -1.2), 0.42)], sides=5, steps=1, seed=140 + q))
    for q in (7, 0, 1, 2, 3):  # raking braces; the side of the ladder has only the low one
        a, b = lines[q], lines[(q + 1) % 8]
        for i, (p, r) in enumerate(((a(-1.3), b(-7.6)), (b(-1.3), a(-7.6)))):
            if q == 7 and i:
                continue
            off = (V((p.x + r.x, p.y + r.y, 0))).normalized() * (0.5 if i else -0.45)
            wood.append(timber(p + off, r + off, 0.42, 150 + q * 2 + i, 0.3, mix(LOG, C["bark_dark"], 0.1)))
    # short walk down to the boardwalk: boards across two beams, a pair of posts at each end, rope between them
    half, end, fall = WALK
    n = 3
    for i in range(n):
        y0, y1 = -AP - 0.02 - (end - AP) * i / n, -AP - 0.02 - (end - AP) * (i + 1) / n
        ob = board((-half, y1 + 0.06), (half, y1 + 0.06), (half, y0 - 0.04), (-half, y0 - 0.04), 0, 0.3, rng)
        wood += o.warp(ob, lambda p: V((p.x, p.y, p.z + walk_z(p.y))))
        for x in (0,) if i else ():
            wood.append(mat(WOOD, box((x, y0 - 0.14, walk_z(y0 - 0.14) + 0.05), (4.8, 0.16, 0.1), mix(LOG, C["bark_dark"], 0.3), (19, 0, 0), bevel=0))[0])  # treads on the slope
    for s in (-1, 1):
        wood.append(timber((s * 2.2, -12.6, -0.5), (s * 2.2, -end + 0.1, fall - 0.52), 0.42, 160 + s, 0.44, mix(LOG, C["bark_dark"], 0.15)))
        posts = []
        for i, y in enumerate((-13.55, -end + 0.35)):
            z = walk_z(y)
            wood.append(log([(s * (half + 0.75), y, DEEP, 0.42), (s * (half + 0.42), y, -3, 0.38), (s * (half + 0.3), y, z + 3.4, 0.25)], sides=6, steps=1, seed=165 + i + 5 * s))
            posts.append(V((s * (half + 0.32), y, z)))
            wood.append(lashing((s * (half + 0.31), y, z + 2.95), (0, 0, 1), 0.27, 2, 0.11, 6))
        p, q = posts
        wood += [rope(p + UP * 2.95, q + UP * 2.95, 0.22, 0.09, 4), rope(p + UP * 1.5, q + UP * 1.5, 0.16, 0.07, 4)]
    wood.append(log([(-3.75, -end + 0.35, fall - 1.02, 0.28), (3.75, -end + 0.35, fall - 1.02, 0.3)], sides=5, steps=1, seed=181))
    wood.append(log([(-3.75, -13.55, -1.25, 0.28), (3.75, -13.55, -1.25, 0.3)], sides=5, steps=1, seed=182))
    # lamp at the end of the walk: a researchers' pipe strapped to the post, shade on a short arm
    px, py = half + 0.34, -end + 0.35
    metal += [rod((px + 0.3, py, fall + 0.6), (px + 0.3, py, 6.1), 0.13, STEEL, 6), k.tube([(px + 0.3, py, 6.0, 0.13), (px + 0.1, py, 6.55, 0.13), (px - 0.7, py, 6.7, 0.12), (px - 1.15, py, 6.55, 0.11)], STEEL, sides=5, steps=2)]
    metal += [put(lathe([(0.3, -0.12), (0.34, -0.06), (0.34, 0.06), (0.3, 0.12)], DARK, 7), (px + 0.14, py, z)) for z in (fall + 1.0, fall + 2.4)]
    shade = [lathe([(0.78, -0.42), (0.74, -0.36), (0.34, 0.0), (0.16, 0.12), (0, 0.14)], PAINT, 8, [worn(PAINT), PAINT, PAINT, DARK, DARK]), lathe([(0.3, 0.0), (0.72, -0.4)][::-1], CREAM, 8, [STEEL, DARK])]
    metal += put(shade, (px - 1.2, py, 6.42))
    glow += mat(GLOW, put(lathe([(0, -0.62), (0.26, -0.5), (0.3, -0.2), (0.14, 0.0)], C["lamp"], 7), (px - 1.2, py, 6.4)))
    metal.append(k.tube([(px + 0.46, py, 5.8, 0.06), (px + 0.5, py, 2.4, 0.06), (px + 0.45, py, -0.7, 0.06), (px + 0.1, py + 0.5, -1.7, 0.06), (2.9, -13.6, -0.95, 0.06), (2.7, -12.4, -0.75, 0.06)], C["rubber"], sides=3, steps=2))
    # balcony where the water is sampled every day
    bx0, bx1, bw = BALCONY
    x = bx0 + 0.16
    while x < bx1 - 0.05:
        d = min(1.3 + rng.uniform(-0.1, 0.1), bx1 - x)
        if bx1 - x - d < 0.7:
            d = bx1 - x
        u, w = bw + rng.uniform(-0.04, 0.1), bw + rng.uniform(-0.04, 0.1)
        wood.append(board((-x - d + 0.05, -w), (-x - 0.04, -w), (-x - 0.04, u), (-x - d + 0.05, u), 0, 0.3, rng))
        x += d
    for s in (-1, 1):
        wood.append(timber((-12.7, s * 3.5, -0.62), (-bx1 + 0.1, s * 3.5, -0.62), 0.5, 200 + s, 0.62, mix(LOG, C["bark_dark"], 0.15)))
        wood.append(log([(-21.6, s * 5.1, DEEP, 0.5), (-20.9, s * 4.9, -4, 0.44), (-bx1 + 0.3, s * (bw + 0.2), 3.5, 0.27)], sides=6, steps=1, seed=205 + s))
        wood.append(log([(-14.2, s * (bw + 0.28), -0.8, 0.26), (-14.2, s * (bw + 0.26), 3.4, 0.22)], sides=5, steps=1, seed=208 + s))
        wood.append(timber((-20.7, s * 4.6, -3.3), (-15.6, s * 3.7, -0.9), 0.36, 210 + s))
        wood += [lashing((-20.74, s * (bw + 0.22), 3.05), (0, 0, 1), 0.28, 2, 0.11, 6), lashing((-14.2, s * (bw + 0.26), 3.0), (0, 0, 1), 0.24, 2, 0.11, 6)]
        wood += [rope((-14.2, s * (bw + 0.26), 3.05), (-20.72, s * (bw + 0.22), 3.05), 0.45, 0.09, 5), rope((-14.2, s * (bw + 0.26), 1.6), (-20.76, s * (bw + 0.24), 1.6), 0.3, 0.07, 4)]
    wood.append(timber((-20.6, -4.7, -1.1), (-20.6, 4.7, -1.1), 0.5, 215, 0.5, mix(LOG, C["bark_dark"], 0.15)))
    wood += [rope((-20.72, s * (bw + 0.2), 3.05), (-20.8, s * 1.0 - 0.9, 3.0), 0.25, 0.09, 4) for s in (-1, 1)]
    # boom: short mast on the edge, arm out over the water, hand winch, bucket on its line
    mx, my = -20.55, -0.9
    boom = [box((mx, my, 0.1), (0.9, 0.9, 0.2), DARK, bevel=0.03), rod((mx, my, 0.1), (mx, my, 5.6), 0.2, CREAM, 7), rod((mx, my, 4.9), (mx - 4.6, my, 5.9), 0.14, CREAM, 6), rod((mx, my, 3.2), (mx - 2.4, my, 5.38), 0.1, STEEL, 5),
            lathe([(0.24, 0), (0.28, 0.06), (0.28, 0.4), (0.24, 0.46)], PAINT, 7), rod((mx, my, 5.5), (mx - 4.4, my, 5.95), 0.035, DARK, 3)]
    put(boom[4:5], (mx, my, 4.65))
    boom += put([lathe([(0.3, -0.07), (0.16, 0), (0.3, 0.07)], DARK, 8), box((0, 0, 0), (0.12, 0.8, 0.2), STEEL, bevel=0)], (mx - 4.5, my, 5.68), pitch=90)
    boom += put([lathe([(0.34, -0.3), (0.34, -0.24), (0.2, -0.2), (0.2, 0.2), (0.34, 0.24), (0.34, 0.3)], STEEL, 8, [DARK, DARK, ROPE, ROPE, DARK, DARK]), rod((0, 0, 0.3), (0, 0, 0.45), 0.06, DARK, 4), box((0.25, 0, 0.45), (0.6, 0.1, 0.08), DARK, bevel=0), rod((0.5, 0, 0.45), (0.5, 0, 0.8), 0.07, PAINT, 5)], (mx + 0.42, my, 2.6), pitch=90)
    metal += boom
    wood += [rope((mx + 0.3, my, 2.85), (mx - 0.1, my + 0.28, 5.05), 0, 0.045), rope((mx - 0.1, my + 0.28, 5.05), (mx - 4.45, my + 0.02, 5.95), 0, 0.045), rope((mx - 4.76, my, 5.7), (mx - 4.76, my, 0.4), 0, 0.045)]
    bucket = [lathe([(0, -0.5), (0.34, -0.5), (0.5, 0.45), (0.55, 0.5), (0.46, 0.45), (0.3, -0.3), (0, -0.3)], STEEL, 9, [DARK, DARK, STEEL, CREAM, DARK, C["teal_deep"], C["teal_deep"]]), k.tube([(-0.5, 0, 0.42, 0.04), (-0.3, 0, 0.95, 0.04), (0, 0, 1.12, 0.04), (0.3, 0, 0.95, 0.04), (0.5, 0, 0.42, 0.04)], DARK, sides=3, steps=1)]
    metal += put(bucket, (mx - 4.76, my, -0.7), roll=3)
    # slim rack with eight bottles; one is still empty, its lid hangs open
    rack, rx, ry = [], -17.6, 3.75
    for s in (-1, 1):
        rack += [box((s * 1.35, y, 1.9), (0.1, 0.1, 3.8), DARK, bevel=0) for y in (-0.34, 0.34)]
        rack.append(beam((s * 1.35, 0.34, 0.6), (s * 1.35, -0.34, 1.5), 0.07, DARK, bevel=0))
    for z in (0.55, 2.0, 3.72):
        rack.append(box((0, 0, z), (2.8, 0.78, 0.09), STEEL if z < 3 else mix(C["olive"], DARK, 0.3), bevel=0))
        if z < 3:
            rack.append(rod((-1.35, -0.36, z + 0.55), (1.35, -0.36, z + 0.55), 0.04, CREAM, 4))
    tones = [k.rgb(64, 122, 110), k.rgb(96, 128, 78), k.rgb(58, 104, 126), k.rgb(128, 128, 70)]
    for i in range(8):
        x_, z = -0.99 + 0.66 * (i % 4), 0.6 if i < 4 else 2.05
        fill = mix(CREAM, STEEL, 0.4) if i == 6 else tones[i % 4]
        rack.append(put(lathe([(0.23, 0), (0.24, 0.6), (0.24, 0.63), (0.23, 0.74), (0.11, 0.92)], fill, 6, [mix(fill, C["soot"], 0.55), fill, CREAM, CREAM, CREAM]), (x_, 0, z)))
        if i != 6:
            rack.append(put(lathe([(0.15, 0.9), (0.15, 1.12), (0, 1.13)], PAINT if i % 3 else DARK, 5), (x_, 0, z)))
    metal += put(rack, (rx, ry, 0), yaw=2)
    # clipboard on its string at the rack, folding stool
    pad = [box((0, 0, 0), (0.95, 0.07, 1.25), mix(C["bark"], DARK, 0.3), bevel=0), box((0.02, -0.05, -0.06), (0.8, 0.03, 1.0), mix(CREAM, (1, 1, 1), 0.25), (0, 2, 0), bevel=0), box((0, -0.07, 0.55), (0.4, 0.08, 0.16), STEEL, bevel=0)]
    pad += [box((-0.06 + 0.04 * (i % 2), -0.07, 0.25 - 0.17 * i), (0.5 + 0.08 * (i % 2), 0.01, 0.04), STEEL, bevel=0) for i in range(4)]
    metal += put(pad, (rx + 1.75, ry - 0.1, 2.9), yaw=-14, roll=4) + [rod((rx + 1.42, ry - 0.1, 3.7), (rx + 1.75, ry - 0.1, 3.5), 0.03, DARK, 3)]
    stool = []
    for s in (-1, 1):
        stool += [rod((s * 0.62, -0.6, 0.03), (s * 0.62, 0.6, 1.62), 0.07, STEEL, 5), rod((s * 0.52, 0.6, 0.03), (s * 0.52, -0.6, 1.62), 0.07, STEEL, 5)]
    stool += [rod((-0.62, y, 0.1), (0.62, y, 0.1), 0.06, STEEL, 4) for y in (-0.56, 0.56)] + [rod((-0.66, y, 1.62), (0.66, y, 1.62), 0.07, STEEL, 5) for y in (-0.6, 0.6)]
    seat = cloth([[(-0.56 + 1.12 * i / 3, -0.62 + 1.24 * j / 4, 1.66 - 0.22 * math.sin(j / 4 * math.pi)) for j in range(5)] for i in range(4)], 0.06, C["olive"])
    metal += put(stool + [seat], (-16.9, 1.3, 0), yaw=24)
    # ladder down to the boats, drawn for the side +Y
    keep_m, keep_w = len(metal), len(wood)
    for s in (-1, 1):
        x = LADDER_X + s * 1.05
        metal.append(k.tube([(x, 13.35, -6.4, 0.12), (x, 13.35, 2.0, 0.12), (x, 13.15, 2.5, 0.12), (x, 12.75, 2.7, 0.12), (x, 12.42, 2.5, 0.12), (x, 12.35, 2.0, 0.12), (x, 12.35, 0.0, 0.12)], mix(CREAM, STEEL, 0.3), sides=5, steps=1))
        metal.append(box((x, 13.2, -0.75), (0.3, 0.5, 0.3), DARK, bevel=0))
    metal += [rod((LADDER_X - 1.05, 13.35, -5.9 + 0.95 * i), (LADDER_X + 1.05, 13.35, -5.9 + 0.95 * i), 0.1, STEEL, 5) for i in range(7)]
    # two bollards, a line between them, its end goes down to the boat; a fender of old rope beside it
    for x, y in BOLLARDS:
        metal.append(put(lathe([(0.55, 0.0), (0.52, 0.14), (0.3, 0.22), (0.27, 0.7), (0.46, 0.92), (0.36, 1.1), (0, 1.14)], DARK, 8, [DARK, worn(DARK), DARK, DARK, worn(DARK), DARK, DARK]), (x, y, 0)))
        wood.append(put(lathe([(0.3, 0.26), (0.46, 0.34), (0.38, 0.42), (0.47, 0.5), (0.3, 0.6)], ROPE, 8, [C["bark_dark"], ROPE, mix(ROPE, C["bark_dark"], 0.5), ROPE, C["bark_dark"]]), (x, y, 0)))
    (b0, by), (b1, _) = BOLLARDS
    wood.append(k.tube([(b0 + 0.35, by, 0.45, 0.09), (b0 + 1.0, by - 0.15, 0.1, 0.09), (b0 + 1.8, by + 0.2, 0.08, 0.09), (b1 - 1.0, by - 0.1, 0.1, 0.09), (b1 - 0.35, by, 0.45, 0.09)], ROPE, sides=4, steps=2))
    wood.append(k.tube([(b0 - 0.3, by + 0.2, 0.42, 0.09), (b0 - 0.5, by + 1.0, 0.16, 0.09), (b0 - 0.5, by + 1.4, -0.9, 0.09), (b0 - 0.45, by + 1.5, -2.6, 0.09), (b0 - 0.2, by + 2.1, -3.5, 0.09)], ROPE, sides=4, steps=2))
    wood += coil((b0 + 0.3, by - 1.35, 0.0), 0.55, 2)
    for x in (-2.4,):
        wood.append(put(lathe([(0.1, -1.0), (0.38, -0.8), (0.46, -0.3), (0.46, 0.3), (0.36, 0.8), (0.1, 1.0)], ROPE, 8, [C["bark_dark"], ROPE, mix(ROPE, C["bark_dark"], 0.3), ROPE, mix(ROPE, C["bark_dark"], 0.3), C["bark_dark"]]), (x, 13.7, -1.9)))
        wood.append(rope((x, 13.6, -1.0), (x, 13.2, -0.1), 0, 0.06))
    o.warp(metal[keep_m:] + wood[keep_w:], to_side)
    flow = lambda p, c: mix(c, MOSSY, 0.85 * min(max((WATER_AT + 1.2 - p.z) / 0.9 + noise.noise(p * 1.3) * 0.5, 0), 1))
    recolor(wood, flow)
    recolor([ob for ob in flat(metal) if min(v.co.z for v in ob.data.vertices) < -3], flow)
    return done(mat(METAL, metal) + mat(WOOD, wood) + glow, reach=1.7, shade=0.55, ground=0.0)


def facts_platform():
    half, end, fall = WALK
    x0, x1, bw = BALCONY
    lamp = (half + 0.34 - 1.2, -end + 0.35, 6.1)
    anchors = {"stand": sp((0, 0, 0), (0, -1)), "gangway_end": sp((0, -end, fall), (0, -1)), "balcony": sp((-17.0, -0.9, 0), (-1, 0)), "stool": sp((-16.9, 1.3, 1.5), (-1, 0)), "bucket": sp((-20.55 - 4.76, -0.9, -0.7)),
               "ladder": sp(to_side((LADDER_X, 12.4, 0)), (1, 0)), "ladder_foot": sp(to_side((LADDER_X, 13.35, -6.2)), (1, 0)), "lamp": sp(lamp), "mooring": sp(to_side((BOLLARDS[0][0], 13.9, WATER_AT)), (1, 0))}
    turn = lambda a: Matrix.Rotation(math.radians(a), 3, "Z")
    boxes = [solid((0, 0, -0.5), (26.2, 10.9, 1.0), turn(a), True) for a in (0, 45, 90, 135)]
    boxes += [t.ramp_box((0, -AP + 0.1, 0.03), (0, -end, fall), 2 * half, 0.8)] + [t.rail_box((s * (half + 0.3), -13.3, 0), (s * (half + 0.3), -end, fall), 3.4) for s in (-1, 1)]
    boxes += [solid((-(x0 + x1) / 2 + 0.3, 0, -0.5), (x1 - x0 + 0.6, 2 * bw, 1.0), walk=True)] + [t.rail_box((-13.9, s * (bw + 0.1), 0), (-x1 + 0.1, s * (bw + 0.1), 0), 3.4) for s in (-1, 1)] + [t.rail_box((-x1 + 0.35, -bw, 0), (-x1 + 0.35, bw, 0), 3.4)]
    boxes += [solid((-17.6, 3.75, 1.95), (3.0, 1.0, 3.9))]
    boxes += [solid(to_side((x, y, 0.55)), (0.9, 0.9, 1.1)) for x, y in BOLLARDS]
    for q in (7, 0, 3, 4):
        a = math.radians(22.5 + 45 * q)
        boxes.append(solid((math.cos(a) * 14.42, math.sin(a) * 14.42, 0.2), (1.1, 1.1, 3.0), turn(22.5 + 45 * q)))
    return anchors, boxes, "Origin = middle of the floor, water at y -3.2, piles to y -18. Put a TrussPart 2 x 8 x 2 on ladder_foot. Nothing above 0.3 within 10.5 of the middle. Behind (+Z) nothing reaches past z 13.5; ladder and mooring on -X, balcony on +X. The walk falls to y -1.2 at z -16.5."


# ---------------------------------------------------------------- fuel

# A tank lies in its spill tray, the pump feeds one hose that reaches the next stand; the sock on the mast tells the pilot the wind.
MAST = (4.55, 1.45)
SOCK_AT, SOCK_YAW = (*MAST, 12.55), -60


def lying(objects, at):
    """Turned parts (axis Z) laid down along X."""
    return put(put(objects, pitch=90, yaw=90), at)


def windsock():
    """Origin = where it turns on the mast; blows towards -Y and hangs a little, as in light wind."""
    hoop = [rod((0, 0, -0.45), (0, 0, 0.3), 0.13, DARK, 6), rod((0, 0, 0.16), (0, -0.62, 0.5), 0.05, STEEL, 4), rod((0, 0, -0.3), (0, -0.62, -0.6), 0.05, STEEL, 4)]
    hoop += put([k.tube([(math.cos(i * TAU / 12) * 0.78, math.sin(i * TAU / 12) * 0.78, 0, 0.06) for i in range(13)], STEEL, sides=3, steps=1)], (0, -0.62, 0.0), pitch=90)
    n, m, colors, verts = 11, 12, [], []
    bands = [mix(PAINT, C["canvas"], 0.12), mix(CREAM, C["canvas"], 0.4)]
    path = [V((0.16 * math.sin(s * 5), -0.62 - 5.1 * s + 0.9 * s * s, -2.3 * s ** 1.7)) for s in (i / (n - 1) for i in range(n))]
    for i, c in enumerate(path):
        s = i / (n - 1)
        r = 0.78 - 0.36 * s + 0.05 * math.sin(s * 9)
        way = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        up = V((1, 0, 0)).cross(way).normalized()
        up = up if up.z > 0 else -up
        for j in range(m):
            a = j / m * TAU
            verts.append(c + V((1, 0, 0)) * math.cos(a) * r + up * math.sin(a) * r * (1 - 0.25 * s))
            fold = noise.noise(V((i * 0.5, j * 0.9, 3)))
            colors.append(mix(mix(bands[min(i // 2, 4) % 2], C["bark_dark"], 0.18 + 0.3 * fold), C["earth"], 0.1 + 0.02 * i))
    faces = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
    skin = make(verts, faces, PAINT, colors, name="Sock")
    skin.data.update()
    if max(skin.data.polygons, key=lambda p: p.center.z).normal.z < 0:
        skin.data.flip_normals()
    return done(mat(FABRIC, hoop + [skin]), reach=0.8, shade=0.3, ground=0)[FABRIC]


def port_tap():
    parts, glow = [], []
    # spill tray on two skids
    tx0, tx1, ty = -5.35, 0.75, 2.05
    for y in (-1.45, 1.45):
        parts.append(beam((tx0 - 0.05, y, -0.3), (tx1 + 0.05, y, -0.3), 0.45, DARK, 0.9, bevel=0))
    tray = mix(C["olive"], DARK, 0.35)
    parts.append(box(((tx0 + tx1) / 2, 0, 0.24), (tx1 - tx0, 2 * ty, 0.16), mix(tray, C["soot"], 0.45), bevel=0))
    for s in (-1, 1):
        parts.append(box(((tx0 + tx1) / 2, s * ty, 0.5), (tx1 - tx0 + 0.16, 0.16, 0.72), tray, bevel=0.04))
        parts.append(box((tx0 if s < 0 else tx1, 0, 0.5), (0.16, 2 * ty, 0.72), tray, bevel=0.04))
    parts += [box((x, -ty - 0.1, 0.5), (0.12, 0.08, 0.66), mix(tray, DARK, 0.5), bevel=0) for x in (-4.4, -2.3, -0.2)]
    # tank on two saddles, rust runs down its belly
    cx, cz, r, half = -2.3, 2.35, 1.38, 2.55
    skin = mix(CREAM, STEEL, 0.12)
    rows = [(0, -half, STEEL), (0.62, -half + 0.06, skin), (1.12, -half + 0.3, skin), (r, -half + 0.75, worn(skin)), (r, -0.62, skin), (r + 0.005, -0.6, PAINT), (r + 0.005, 0.0, PAINT), (r, 0.02, skin), (r, half - 0.75, worn(skin)), (1.12, half - 0.3, skin), (0.62, half - 0.06, skin), (0, half, STEEL)]
    tank = lying(lathe([(a, z) for a, z, _ in rows], skin, 14, [c for *_, c in rows]), (cx, 0, cz))
    parts += recolor(tank, lambda p, c: mix(c, mix(C["rust"], C["earth"], 0.5), 0.6 * min(max((2.0 - p.z) / 0.9 + 0.8 * noise.noise(p * 1.1), 0), 1)))
    for x in (cx - 1.45, cx + 1.45):
        parts += lying(lathe([(r + 0.01, -0.1), (r + 0.07, -0.1), (r + 0.07, 0.1), (r + 0.01, 0.1)], DARK, 14), (x, 0, cz))
        arch = [(-1.3, 0.3), (1.3, 0.3), (1.28, 1.55), (0.85, 1.18), (0, 1.0), (-0.85, 1.18), (-1.28, 1.55)]
        ring = [V((x + dx, y, z)) for dx in (-0.17, 0.17) for y, z in arch]
        parts.append(make(ring, [(0, 1, 2, 3), (0, 3, 4), (0, 4, 5, 6), (7, 10, 9, 8), (7, 11, 10), (7, 13, 12, 11)] + [(i, (i + 1) % 7, 7 + (i + 1) % 7, 7 + i) for i in range(7)], DARK, [worn(DARK) if z > 0.5 else DARK for _ in (0, 1) for _, z in arch]))
    # on top: manhole with bolts, vent with a bent hood
    parts += put([lathe([(0.5, 0), (0.5, 0.3), (0.62, 0.3), (0.62, 0.46), (0.5, 0.52), (0, 0.55)], STEEL, 10, [DARK, STEEL, worn(STEEL), STEEL, STEEL, STEEL]), rod((-0.3, 0, 0.62), (0.3, 0, 0.62), 0.05, PAINT, 4)], (cx + 0.85, 0, cz + r - 0.08))
    parts.append(k.tube([(cx - 1.0, 0, cz + r - 0.1, 0.1), (cx - 1.0, 0, cz + r + 0.95, 0.1), (cx - 1.12, 0, cz + r + 1.2, 0.1), (cx - 1.38, 0, cz + r + 1.12, 0.1), (cx - 1.42, 0, cz + r + 0.9, 0.11)], STEEL, sides=6, steps=1))
    # sight glass on the front
    parts += [rod((cx - 0.9, -r - 0.22, 1.5), (cx - 0.9, -r - 0.22, 3.2), 0.06, mix(C["teal"], CREAM, 0.4), 5)] + [rod((cx - 0.9, -r + 0.3, z), (cx - 0.9, -r - 0.3, z), 0.1, STEEL, 5) for z in (1.5, 3.2)]
    # drain valve with its wheel, line to the pump
    vx = cx + half
    parts += [rod((vx - 0.3, 0, 1.6), (vx + 0.5, 0, 1.6), 0.13, STEEL, 6), box((vx + 0.3, 0, 1.62), (0.3, 0.34, 0.34), DARK, bevel=0), rod((vx + 0.3, 0, 1.8), (vx + 0.3, 0, 2.05), 0.05, STEEL, 4)]
    parts += put(lathe([(0.3, -0.04), (0.34, 0), (0.3, 0.04), (0.24, 0), (0.3, -0.04)], PAINT, 8), (vx + 0.3, 0, 2.07))
    # pump cabinet
    px, py = 2.15, 0.15
    parts += [box((px, py, -0.1), (2.1, 1.9, 1.1), DARK, bevel=0.05), box((px, py, 2.25), (1.8, 1.5, 3.6), PAINT, bevel=0.1, edge=True), box((px, py - 0.05, 4.12), (2.1, 1.9, 0.16), DARK, (4, 0, 0), bevel=0.03)]
    parts += put(o.louvre(1.2, 0.8, 4, STEEL), (px, py - 0.77, 1.25))
    parts.append(panel([(px - 0.68, py - 0.75, 2.0), (px + 0.68, py - 0.75, 2.0), (px + 0.68, py - 0.75, 3.75), (px - 0.68, py - 0.75, 3.75)], mix(DARK, STEEL, 0.25), 0.07, 0, 0.02, 0.08, out=(0, -1, 0)))
    for x, rr in ((-0.33, 0.27), (0.32, 0.2)):
        parts += put([lathe([(rr, 0), (rr, 0.1), (rr * 0.8, 0.12), (0, 0.11)], STEEL, 10, [DARK, worn(STEEL), mix(CREAM, (1, 1, 1), 0.3), mix(CREAM, (1, 1, 1), 0.3)]), box((0.05, 0.05, 0.13), (0.04, rr * 1.1, 0.02), PAINT, (0, 0, -35), bevel=0)], (px + x, py - 0.82, 3.2), pitch=90)
    parts += [rod((px + 0.3, py - 0.8, 2.45), (px + 0.3, py - 1.05, 2.45), 0.07, STEEL, 5), box((px + 0.42, py - 1.06, 2.55), (0.12, 0.1, 0.5), C["soot"], (0, 30, 0), bevel=0)]
    parts.append(k.tube([(vx + 0.45, 0, 1.6, 0.13), (px - 1.1, 0.0, 1.6, 0.13), (px - 0.8, 0.05, 1.6, 0.13)], STEEL, sides=6, steps=1))
    parts.append(box((px, py - 0.98, 4.02), (0.9, 0.2, 0.14), DARK, bevel=0))
    glow += mat(GLOW, box((px, py - 0.98, 3.92), (0.74, 0.14, 0.07), C["lamp"], bevel=0))
    # extinguisher on the side of the cabinet
    red = k.rgb(150, 44, 34)
    ext = [lathe([(0.0, 0), (0.26, 0.02), (0.28, 0.1), (0.28, 1.25), (0.2, 1.45), (0.09, 1.52), (0.09, 1.7), (0, 1.7)], red, 9, [DARK, DARK, red, worn(red), red, DARK, DARK, DARK]), lathe([(0.285, 0.55), (0.285, 0.95)], CREAM, 9), box((0.06, 0, 1.74), (0.4, 0.1, 0.09), DARK, (0, -14, 0), bevel=0),
           k.tube([(0.0, -0.08, 1.58, 0.05), (0.1, -0.36, 1.4, 0.05), (0.12, -0.38, 0.7, 0.05), (0.14, -0.34, 0.3, 0.07)], C["rubber"], sides=4, steps=1)]
    parts += put(ext, (px - 1.22, py - 0.4, 1.9)) + [box((px - 0.98, py - 0.4, z), (0.2, 0.4, 0.1), DARK, bevel=0) for z in (2.0, 3.05)]
    # hose reel on its frame, the hose ends in a holster on the cabinet
    hx, hy, hz = 4.25, -1.0, 2.15
    wheel = []
    for z in (-0.42, 0.42):
        wheel.append(put(lathe([(1.0, -0.05), (1.14, -0.05), (1.14, 0.05), (1.0, 0.05), (1.0, -0.05)], PAINT, 14), (0, 0, z))[0])
        for i in range(5):
            a = i / 5 * TAU + 0.3
            wheel.append(beam((math.cos(a) * 0.15, math.sin(a) * 0.15, z), (math.cos(a) * 1.04, math.sin(a) * 1.04, z), 0.1, PAINT, 0.07, bevel=0))
    turns = [(0.5, -0.38)] + [q for i in range(4) for q in ((0.86, -0.34 + 0.19 * i), (0.97, -0.26 + 0.19 * i))] + [(0.86, 0.37), (0.5, 0.38)]
    wheel += [lathe(turns, C["rubber"], 14, [C["soot"]] + [C["soot"], mix(C["rubber"], STEEL, 0.3)] * 4 + [C["soot"]] * 2), rod((0, 0, -0.75), (0, 0, 0.72), 0.1, STEEL, 6), rod((0, 0, 0.5), (0, 0, 0.56), 0.24, DARK, 6)]
    parts += put(wheel, (hx, hy, hz), pitch=90)
    for y in (hy - 0.66, hy + 0.66):
        parts += [beam((hx + s * 0.75, y, -0.6), (hx + s * 0.05, y, hz + 0.16), 0.16, DARK, bevel=0) for s in (-1, 1)] + [beam((hx - 0.66, y, 0.14), (hx + 0.66, y, 0.14), 0.14, DARK, bevel=0)]
    parts += [beam((hx + s * 0.66, hy - 0.66, 0.12), (hx + s * 0.66, hy + 0.66, 0.12), 0.14, DARK, bevel=0) for s in (-1, 1)]
    parts.append(k.tube([(hx - 0.9, hy + 0.1, hz + 0.3, 0.1), (hx - 1.0, hy + 0.05, hz - 0.7, 0.1), (hx - 0.9, hy - 0.1, 0.5, 0.1), (hx - 1.1, hy - 0.3, 0.16, 0.1), (px + 1.12, py - 0.9, 0.5, 0.1), (px + 1.08, py - 0.6, 1.9, 0.1)], C["rubber"], sides=6, steps=3))
    nozzle = [rod((0, 0, -0.1), (0, 0, 0.3), 0.15, STEEL, 7), rod((0, 0, 0.3), (0, 0, 0.75), 0.11, PAINT, 6), rod((0, 0, 0.75), (0.0, 0, 1.1), 0.07, CREAM, 6), box((-0.18, 0, 0.5), (0.08, 0.08, 0.5), DARK, (0, 12, 0), bevel=0)]
    parts += put(nozzle, (px + 1.08, py - 0.6, 1.95)) + [box((px + 0.98, py - 0.6, 2.4), (0.24, 0.36, 0.2), DARK, bevel=0)]
    parts.append(k.tube([(hx, hy + 0.7, hz, 0.1), (hx - 0.1, hy + 1.1, hz - 0.3, 0.1), (px + 1.3, py + 0.35, 1.2, 0.1), (px + 0.85, py + 0.35, 1.2, 0.1)], STEEL, sides=5, steps=2))
    # mast with guys
    mx, my = MAST
    parts += [box((mx, my, -0.2), (1.2, 1.2, 1.0), DARK, bevel=0.06), rod((mx, my, 0.2), (mx, my, 5.4), 0.17, CREAM, 8), rod((mx, my, 5.4), (mx, my, 12.4), 0.13, CREAM, 8, 0.09)]
    parts += put([lathe([(0.19, -0.16), (0.24, -0.1), (0.24, 0.1), (0.15, 0.16)], DARK, 8)], (mx, my, 5.4)) + put([lathe([(0.14, -0.1), (0.22, 0), (0.14, 0.1)], PAINT, 8)], (mx, my, 9.3))
    for gx, gy in ((5.4, -2.3), (1.2, 2.35), (5.42, 2.42)):
        foot, head = V((gx, gy, 0.25)), V((mx, my, 9.25))
        way = (head - foot).normalized()
        parts += [rod(foot, head, 0.03, mix(STEEL, CREAM, 0.3), 3), rod(foot + way * 0.35, foot + way * 0.95, 0.075, PAINT, 5), rod((gx, gy, -0.7), (gx, gy, 0.32), 0.09, DARK, 5)]
    dust(parts, 0, 1.3, amount=0.45)
    out = done(parts + glow, reach=1.0, shade=0.55, ground=0.04)
    out[SOCK] = windsock()
    return out


def facts_tap():
    anchors = {"sock": sp(SOCK_AT, (0, -1)), "pump": sp((2.15, -2.3, 0), (0, 1)), "hose": sp((3.23, -0.45, 3.0), (0, -1)), "lamp": sp((2.15, -0.83, 3.85))}
    boxes = [solid((-2.3, 0, 0.4), (6.3, 4.3, 1.0)), solid((-2.3, 0, 2.5), (5.2, 2.7, 3.0)), solid((2.15, 0.15, 2.0), (2.1, 1.9, 4.4)), solid((4.25, -1.0, 1.7), (2.3, 1.5, 3.4)), solid((*MAST, 6.2), (0.9, 0.9, 12.6))]
    return anchors, boxes, "`_sock` has its own origin: put it on the anchor `sock`. At yaw 0 it blows towards -Z, so CFrame.lookAt(sock, sock + wind) is right; it may sway by 25 degrees round Y and 10 round X."


# ---------------------------------------------------------------- engine repair

# The engine of a rocket hangs from a trestle, head end opened; under the canvas the bench, the chest and the light the mechanic works by.
ENGINE = (-3.05, -0.35)


def port_workshop():
    rng = random.Random(33)
    parts, cloths, glow = [], [], []
    ex, ey = ENGINE
    chain = mix(STEEL, CREAM, 0.25)
    # trestle
    paint_ = mix(C["teal"], DARK, 0.3)
    for x in (-5.5, -0.85):
        for s in (-1, 1):
            parts += [beam((x, ey + s * 2.55, -0.8), (x, ey + s * 0.25, 8.35), 0.36, paint_, bevel=0), box((x, ey + s * 2.5, -0.1), (0.95, 0.8, 0.5), DARK, bevel=0.04)]
        parts += [beam((x, ey - 1.85, 2.3), (x, ey + 1.85, 2.3), 0.24, paint_, bevel=0), box((x, ey, 8.2), (0.3, 1.1, 0.7), DARK, bevel=0.03)]
    parts.append(section((-5.95, ey, 8.95), (-0.5, ey, 8.95), 0.55, 0.75, PAINT))
    for x, s in ((-5.5, 1), (-0.85, -1)):
        parts.append(beam((x, ey, 6.7), (x + s * 1.3, ey, 8.25), 0.2, paint_, bevel=0))
    # trolley and chain hoist
    parts += [box((ex, ey, 8.05), (0.9, 0.75, 0.3), DARK, bevel=0.03), rod((ex, ey, 7.35), (ex, ey, 8.0), 0.07, STEEL, 5)]
    parts += put([lathe([(0, -0.34), (0.25, -0.34), (0.48, -0.26), (0.48, 0.26), (0.25, 0.34), (0, 0.34)], PAINT, 9, [DARK, DARK, worn(PAINT), PAINT, DARK, DARK])], (ex, ey, 7.2), pitch=90)
    p, q = V((ex, ey, 6.1)), V((ex, ey, 6.85))
    for i in range(4):
        long = (q - p).length / 4 * 1.15
        parts.append(box(p.lerp(q, (i + 0.5) / 4), (0.15, 0.05, long) if i % 2 else (0.05, 0.15, long), chain, bevel=0))
    parts += [rod((ex + dx, ey - 0.42, 3.9), (ex + dx * 0.9, ey - 0.3, 7.2), 0.035, chain, 3) for dx in (-0.42, 0.42)]
    parts.append(k.tube([(ex - 0.42, ey - 0.42, 3.95, 0.035), (ex - 0.2, ey - 0.43, 3.7, 0.035), (ex + 0.2, ey - 0.43, 3.7, 0.035), (ex + 0.42, ey - 0.42, 3.95, 0.035)], chain, sides=3, steps=1))
    # engine: bell with cooling hoops, throat, head with studs, pump and pipes; hangs by its hook
    heat = mix(C["rust"], DARK, 0.45)
    bell = [(0, 1.9, C["soot"]), (0.35, 1.8, C["soot"]), (0.95, 1.0, C["soot"]), (1.42, 0.02, DARK), (1.52, 0.0, worn(DARK)), (1.5, 0.12, DARK), (1.32, 0.72, heat), (1.05, 1.3, mix(heat, PAINT, 0.25)), (0.7, 1.85, mix(C["rust"], CREAM, 0.3)), (0.46, 2.2, STEEL), (0.5, 2.4, STEEL), (0.82, 2.65, CREAM), (0.85, 3.05, CREAM), (0.98, 3.05, STEEL), (0.98, 3.2, worn(STEEL)), (0.5, 3.25, DARK), (0.5, 3.1, C["soot"]), (0, 3.1, C["soot"])]
    engine = [lathe([(a, z) for a, z, _ in bell], DARK, 14, [c for *_, c in bell])]
    for rr, z in ((1.47, 0.28), (1.3, 0.85), (1.03, 1.42)):
        engine.append(lathe([(rr, z - 0.07), (rr + 0.1, z - 0.05), (rr + 0.08, z + 0.07), (rr - 0.05, z + 0.09)], STEEL, 14, [DARK, worn(STEEL), STEEL, DARK]))
    for i in range(7):
        a = i / 7 * TAU
        engine.append(rod((math.cos(a) * 0.88, math.sin(a) * 0.88, 3.18), (math.cos(a) * 0.88, math.sin(a) * 0.88, 3.34 if i % 3 else 3.6), 0.07, CREAM, 4))
    engine += put([lathe([(0, 0), (0.3, 0.02), (0.38, 0.14), (0.38, 0.75), (0.24, 0.95), (0.24, 1.2), (0, 1.22)], STEEL, 8, [DARK, DARK, worn(STEEL), STEEL, DARK, PAINT, PAINT])], (1.25, 0.1, 1.95)) + [box((0.95, 0.1, 2.75), (0.6, 0.3, 0.16), DARK, bevel=0)]
    engine += [k.tube([(1.25, 0.1, 2.0, 0.12), (1.3, -0.15, 1.6, 0.12), (1.38, -0.6, 1.1, 0.12), (1.2, -0.78, 0.9, 0.12)], STEEL, sides=5, steps=2), k.tube([(1.2, 0.1, 3.1, 0.11), (1.05, 0.0, 3.55, 0.11), (0.5, -0.1, 3.6, 0.11), (0.3, -0.1, 3.1, 0.11)], CREAM, sides=5, steps=2), k.tube([(-0.8, 0.1, 2.8, 0.1), (-1.15, 0.05, 2.5, 0.1), (-1.2, 0.0, 1.9, 0.1), (-1.0, -0.1, 1.3, 0.1)], PAINT, sides=5, steps=2)]
    hook = V((0, 0, 4.75))
    for i in range(3):
        a = i / 3 * TAU + 0.5
        engine.append(rod((math.cos(a) * 0.9, math.sin(a) * 0.9, 3.2), hook, 0.045, chain, 3))
    engine.append(box(hook + UP * 0.05, (0.3, 0.16, 0.32), PAINT, bevel=0.03))
    engine = flat(engine)
    put(engine, -hook)
    parts += put(engine, (ex, ey, 6.05), yaw=-25, pitch=3, roll=-4)
    # oil pan with a film of oil; the ring that came off the head leans on it
    oil = mix(C["soot"], C["rust"], 0.25)
    parts += put(lathe([(1.5, -0.1), (1.68, 0.42), (1.6, 0.42), (1.5, 0.22), (0, 0.2)], STEEL, 12, [C["earth"], worn(STEEL), STEEL, oil, oil]), (ex + 0.05, ey, 0))
    ring = [lathe([(0.55, 0), (0.78, 0), (0.78, 0.18), (0.55, 0.18), (0.55, 0)], STEEL, 12, [DARK, worn(STEEL), STEEL, C["soot"], DARK])] + [rod((math.cos(i) * 0.66, math.sin(i) * 0.66, 0.18), (math.cos(i) * 0.66, math.sin(i) * 0.66, 0.24), 0.06, C["soot"], 4) for i in (0.3, 1.5, 2.8, 4.0, 5.2)]
    parts += put(ring, (ex + 1.05, ey - 1.75, 0.72), pitch=70, yaw=30)
    # canvas roof over the right half
    posts = [(0.55, -3.95, 8.3), (5.65, -3.95, 8.0), (0.55, 4.05, 7.1), (5.65, 4.05, 6.9)]
    for x, y, h in posts:
        parts += [rod((x, y, -0.9), (x, y, h), 0.15, STEEL, 7), box((x, y, 0.06), (0.75, 0.75, 0.16), DARK, bevel=0), rod((x, y, 3.2), (x, y, 3.5), 0.2, PAINT, 7)]
    for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)):
        parts.append(rod(V(posts[a]) - UP * 0.1, V(posts[b]) - UP * 0.1, 0.11, STEEL, 6))

    def skin(u, v):
        p = V(posts[0]).lerp(V(posts[1]), u).lerp(V(posts[2]).lerp(V(posts[3]), u), v)
        sag = -0.55 * (math.sin(u * math.pi) * math.sin(v * math.pi)) ** 0.8
        return p + V(((u - 0.5) * 0.55, (v - 0.5) * 0.7, 0.14 + sag))

    n, m = 9, 11
    shade_ = mix(C["canvas"], CREAM, 0.25)
    tone = lambda a, b: mix(shade_, C["bark"], 0.12 + 0.35 * abs(noise.noise(V((a * 4, b * 5, 2)))) + (0.3 if min(a, b, 1 - a, 1 - b) < 0.02 else 0) + (0.14 if abs(a - 0.5) < 0.05 else 0))
    cloths.append(cloth([[skin(i / (n - 1), j / (m - 1)) for j in range(m)] for i in range(n)], 0.07, C["canvas"], tone))
    flap = [[skin(i / 8, 0) + V((0, -0.05 * j, -0.38 * j + (0.1 * math.sin(i * 1.9) if j == 2 else 0))) for j in range(3)] for i in range(9)]
    cloths.append(cloth(flap, 0.05, C["canvas"], lambda a, b: mix(shade_, C["bark"], 0.15 + 0.3 * b)))
    for i in range(1, 6):  # lacing on the low side
        cloths.append(rod(skin(i / 6, 1), V(posts[2]).lerp(V(posts[3]), i / 6) - UP * 0.2, 0.05, ROPE, 3))
    # bench with vice
    bx, by = 3.1, 2.85
    top = mix(C["bark"], STEEL, 0.25)
    parts += [box((bx, by - 0.42 + 0.84 * i, 3.16), (4.7, 0.82, 0.22), tint(top, rng, 0.1), bevel=0.04) for i in (0, 1)]
    for s in (-1, 1):
        parts += [box((bx + s * 2.05, by + y, 1.1), (0.2, 0.2, 3.9), DARK, bevel=0) for y in (-0.65, 0.65)] + [beam((bx + s * 2.05, by - 0.6, 0.5), (bx + s * 2.05, by + 0.6, 2.8), 0.12, DARK, bevel=0)]
    parts.append(box((bx, by, 0.85), (4.2, 1.4, 0.12), mix(top, DARK, 0.4), bevel=0))
    parts += put(o.supply_box(1.5, 1.0, 1.0, mix(C["olive"], DARK, 0.2)), (bx + 1.1, by, 0.92), yaw=5)
    parts += put([lathe([(0, 0), (0.42, 0.02), (0.45, 0.08), (0.45, 0.95), (0.2, 1.1), (0.16, 1.28), (0, 1.3)], STEEL, 9, [DARK, DARK, PAINT, PAINT, STEEL, DARK, DARK])], (bx - 1.1, by + 0.1, 0.92))
    vice = [box((0, 0, 0.27), (0.62, 0.95, 0.5), C["teal"], bevel=0.05, edge=True), box((0, -0.42, 0.68), (0.9, 0.2, 0.46), STEEL, bevel=0.03), box((0, -0.02, 0.68), (0.9, 0.2, 0.46), STEEL, bevel=0.03), rod((0, -1.1, 0.4), (0, -0.4, 0.4), 0.09, CREAM, 6), rod((-0.4, -1.05, 0.4), (0.4, -1.05, 0.4), 0.05, CREAM, 4)]
    vice.append(rod((-0.1, -0.22, 0.5), (0.25, -0.22, 1.5), 0.11, mix(C["rust"], CREAM, 0.3), 6))
    parts += put(vice, (bx - 1.65, by - 0.35, 3.27))
    # what lies on it: the injector plate, a cloth with three bolts, a manual
    injector = [lathe([(0.62, 0), (0.62, 0.14), (0.52, 0.18), (0.5, 0.1), (0, 0.12)], CREAM, 12, [DARK, worn(CREAM), CREAM, C["soot"], STEEL])] + [rod((math.cos(i * TAU / 6) * 0.3, math.sin(i * TAU / 6) * 0.3, 0.1), (math.cos(i * TAU / 6) * 0.3, math.sin(i * TAU / 6) * 0.3, 0.2), 0.07, C["soot"], 4) for i in range(6)]
    parts += put(injector, (bx - 0.25, by - 0.1, 3.28))
    page = mix(CREAM, (1, 1, 1), 0.2)
    parts += put([box((0, 0, 0.03), (0.75, 1.0, 0.06), page, bevel=0), box((-0.77, 0, 0.06), (0.75, 1.0, 0.05), page, (0, 7, 0), bevel=0)] + [box((0, 0.3 - 0.2 * i, 0.065), (0.5, 0.05, 0.01), STEEL, bevel=0) for i in range(4)], (bx + 1.9, by - 0.25, 3.28), yaw=12)
    cloths += put(cloth([[(0.9 * i / 3, 0.8 * j / 3, 0.05 * math.sin(i * 2 + j)) for j in range(4)] for i in range(4)], 0.04, PAINT, lambda a, b: mix(mix(PAINT, C["canvas"], 0.45), C["soot"], min(max(0.25 + 0.4 * noise.noise(V((a * 3, b * 3, 9))), 0), 1))), (bx + 0.45, by - 0.65, 3.33), yaw=8)
    parts += [rod((bx + 0.6 + 0.2 * i, by - 0.35 + 0.07 * i, 3.45), (bx + 0.7 + 0.2 * i, by - 0.05 + 0.07 * i, 3.45), 0.07, STEEL, 5) for i in range(3)]
    # tool chest, third drawer open
    chest, cw, cd = [], 2.5, 1.6
    chest += [box((0, 0.04, 1.75), (cw, cd - 0.08, 2.5), mix(C["soot"], DARK, 0.5), bevel=0)] + [box((s * (cw / 2 - 0.02), 0, 1.75), (0.14, cd, 2.6), PAINT, bevel=0.03) for s in (-1, 1)] + [box((0, 0, 3.08), (cw + 0.1, cd + 0.06, 0.14), DARK, bevel=0.03), box((0, 0, 0.48), (cw, cd, 0.14), PAINT, bevel=0)]
    for z, h, out in ((0.9, 0.66, 0), (1.52, 0.48, 0), (2.05, 0.48, 0.85), (2.66, 0.56, 0)):
        front = -cd / 2 - 0.03 - out
        chest += [box((0, front, z), (cw - 0.3, 0.1, h), tint(mix(PAINT, C["rust"], 0.15), rng, 0.08), bevel=0.02), box((0, front - 0.09, z + h * 0.2), (cw - 1.1, 0.08, 0.08), CREAM, bevel=0)]
        if out:
            chest += [box((0, front + out / 2 + 0.04, z - 0.18), (cw - 0.34, out, 0.05), STEEL, bevel=0)] + [box((s * (cw / 2 - 0.19), front + out / 2, z - 0.02), (0.05, out, 0.34), STEEL, bevel=0) for s in (-1, 1)]
            chest += [box((-0.7 + 0.42 * i, front + 0.45, z - 0.1), (0.12, 0.6 - 0.07 * i, 0.08), CREAM if i % 2 else PAINT, (0, 0, 6 * i - 8), bevel=0) for i in range(4)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            chest += put([lathe([(0, -0.08), (0.2, -0.08), (0.2, 0.08), (0, 0.08)], C["rubber"], 8)], (sx * 0.95, sy * 0.55, 0.14), pitch=90, yaw=90)
            chest.append(box((sx * 0.95, sy * 0.55, 0.3), (0.26, 0.16, 0.26), DARK, bevel=0))
    chest += put([box((0, 0, 0.1), (0.14, 1.1, 0.1), CREAM, bevel=0), box((0, 0.6, 0.11), (0.34, 0.3, 0.12), CREAM, bevel=0)], (0.5, 0.1, 3.12), yaw=35)
    parts += put(chest, (4.75, -0.65, -0.03), yaw=-82)
    # work lamp under the roof, its cable along the pipe and down a post
    lx, ly, lz = 2.7, 1.1, 6.0
    teal = C["teal"]
    parts += put([lathe([(0.72, -0.5), (0.68, -0.44), (0.3, 0.0), (0.16, 0.14), (0, 0.16)], teal, 9, [worn(teal), teal, teal, DARK, DARK]), lathe([(0.66, -0.47), (0.27, -0.03), (0, 0.0)][::-1], CREAM, 9)], (lx, ly, lz))
    glow += mat(GLOW, put(lathe([(0, -0.72), (0.2, -0.62), (0.25, -0.38), (0.1, -0.05)], C["lamp"], 7), (lx, ly, lz)))
    parts += [rod((0.55, ly, 6.95), (5.65, ly, 6.85), 0.07, STEEL, 5), rod((0.55, ly, 6.95), (0.55, ly, 7.5), 0.05, STEEL, 4), rod((5.65, ly, 6.85), (5.65, ly, 7.3), 0.05, STEEL, 4), rod((lx, ly, lz + 0.1), (lx, ly, 6.9), 0.035, C["rubber"], 3)]
    parts.append(k.tube([(lx, ly, 6.85, 0.045), (1.6, ly + 0.05, 6.7, 0.045), (0.6, ly, 6.95, 0.045), (0.72, 3.9, 6.75, 0.045), (0.74, 4.05, 4.0, 0.045), (0.76, 4.05, -0.3, 0.045)], C["rubber"], sides=3, steps=2))
    dust(parts, 0, 1.2, amount=0.45)
    return done(parts + mat(FABRIC, cloths) + glow, reach=1.3, shade=0.55, ground=0.03)


def facts_workshop():
    ex, ey = ENGINE
    anchors = {"engine": sp((ex, ey, 3.2), (0, -1)), "work": sp((ex, ey - 2.6, 0), (0, 1)), "bench": sp((3.1, 1.2, 0), (0, 1)), "chest": sp((2.6, -0.9, 0), (1, 0)), "lamp": sp((2.7, 1.1, 5.5)), "sparks": sp((ex + 0.9, ey - 0.8, 2.6), (0, -1))}
    boxes = [t.trunk_box((x, ey + s * 2.55, -0.5), (x, ey + s * 0.25, 8.3), 0.6) for x in (-5.5, -0.85) for s in (-1, 1)]
    boxes += [solid((ex, ey, 2.9), (2.9, 2.9, 3.8)), solid((ex, ey, 0.15), (3.2, 3.2, 0.5)), solid((-3.2, ey, 8.55), (5.5, 0.7, 0.9)), solid((3.1, 2.85, 1.7), (4.8, 1.8, 3.4)), solid((4.75, -0.65, 1.55), (1.9, 2.7, 3.2))]
    boxes += [solid((3.1, 0.05, 7.55), (5.8, 8.9, 0.3), Matrix.Rotation(math.atan2(-1.15, 8.0), 3, "X"))] + [solid((x, y, 3.5), (0.5, 0.5, 7.4)) for x in (0.55, 5.65) for y in (-3.95, 4.05)]
    return anchors, boxes, "Walk in from the front between trestle and chest."


# ---------------------------------------------------------------- freight

def wheel_(r, color, rng, spokes=8):
    """Cart wheel, axis Z: wooden felloes with an iron tyre."""
    dark = C["bark_dark"]
    wood = [lathe([(r - 0.3, -0.1), (r - 0.05, -0.12), (r - 0.05, 0.12), (r - 0.3, 0.1), (r - 0.3, -0.1)], color, 14, [dark, color, color, dark, dark]), lathe([(0.12, -0.26), (0.24, -0.2), (0.28, 0), (0.24, 0.2), (0.12, 0.26)], color, 8, [dark, color, SILVER, color, dark])]
    for i in range(spokes):
        a = (i + 0.3) / spokes * TAU
        wood.append(beam((math.cos(a) * 0.2, math.sin(a) * 0.2, 0), (math.cos(a) * (r - 0.2), math.sin(a) * (r - 0.2), 0), 0.13, tint(color, rng, 0.12), 0.1, bevel=0))
    return mat(WOOD, wood) + mat(METAL, [lathe([(r - 0.07, -0.14), (r, -0.14), (r, 0.14), (r - 0.07, 0.14)], DARK, 14, [DARK, worn(DARK), worn(DARK), DARK]), rod((0, 0, -0.3), (0, 0, 0.32), 0.1, STEEL, 6)])


def crate(w, d, h, rng, open_=False):
    """Slatted box: boards on corner posts; origin middle of its floor."""
    tone = lambda: tint(mix(LOG, SILVER, rng.uniform(0.2, 0.8)), rng, 0.1)
    out = [box((sx * (w / 2 - 0.12), sy * (d / 2 - 0.12), h / 2), (0.24, 0.24, h), mix(LOG, C["bark_dark"], 0.3), bevel=0) for sx in (-1, 1) for sy in (-1, 1)]
    n = max(round(h / 0.5), 2)
    for i in range(n):
        z, high = (i + 0.5) * h / n, h / n - 0.06
        for s in (-1, 1):
            out += [box((0, s * d / 2, z), (w + rng.uniform(0, 0.08), 0.1, high), tone(), bevel=0, crook=0.05, seed=i), box((s * w / 2, 0, z), (0.1, d - 0.05 + rng.uniform(-0.04, 0.06), high), tone(), bevel=0, crook=0.05, seed=i + 9)]
    out.append(box((0, 0, 0.1), (w - 0.1, d - 0.1, 0.1), C["bark_dark"], bevel=0))
    if not open_:
        m = max(round(d / 0.55), 2)
        out += [box((0, -d / 2 + (i + 0.5) * d / m, h + 0.04), (w + 0.1, d / m - 0.05, 0.1), tone(), bevel=0, crook=0.05, seed=i + 20) for i in range(m)]
    return mat(WOOD, out)


def port_freight():
    rng = random.Random(44)
    parts = []
    # cart: built level, then tipped forward onto its drawbar
    cart, bed = [], 1.62
    for i in range(6):
        cart += mat(WOOD, [box((0.0, -1.1 + 0.44 * i, bed), (4.1 + rng.uniform(-0.05, 0.12), 0.4, 0.14), tint(mix(LOG, SILVER, rng.uniform(0.2, 0.8)), rng, 0.1), bevel=0, crook=0.08, seed=i)])
    cart += [timber((-4.0, 0.0, bed - 0.24), (1.95, 0, bed - 0.24), 0.26, 1)] + [timber((-2.05, s * 1.1, bed - 0.22), (2.05, s * 1.1, bed - 0.22), 0.24, 3 + s) for s in (-1, 1)] + [timber((x, -1.3, bed - 0.22), (x, 1.3, bed - 0.22), 0.2, 6 + int(x)) for x in (-1.85, 1.85)]
    for s in (-1, 1):
        cart += [timber((-1.9, s * 1.25, bed + 0.42), (2.0, s * 1.25, bed + 0.42), 0.14, 10 + s, 0.34)] + [timber((x, s * 1.22, bed - 0.3), (x, s * 1.22, bed + 0.62), 0.16, 14 + int(x * 2)) for x in (-1.6, 0.05, 1.7)]
        cart.append(timber((-1.9, s * 1.0, bed - 0.22), (-3.2, 0.06 * s, bed - 0.24), 0.16, 20 + s))
    cart += mat(METAL, [rod((-3.9, -0.5, bed - 0.24), (-3.9, 0.5, bed - 0.24), 0.08, DARK, 6), box((-3.2, 0, bed - 0.24), (0.3, 0.34, 0.34), DARK, bevel=0), rod((0.3, -1.75, bed - 0.47), (0.3, 1.75, bed - 0.47), 0.1, STEEL, 6)])
    cargo = put(crate(2.0, 2.0, 1.7, rng), (-0.75, 0.05, bed + 0.07), yaw=3) + put(mat(METAL, o.supply_box(1.35, 1.9, 1.15, mix(C["olive"], DARK, 0.25))), (1.1, -0.02, bed + 0.07), yaw=-4)

    def drape(u, v):
        x = -2.0 + 4.0 * u
        high = 2.0 - 0.7 * smooth(0.2, 0.6, x) - 0.5 * smooth(-1.7, -2.0, x) - 0.5 * smooth(1.75, 2.0, x)
        q, side = abs(v - 0.5) * 2, 1 if v > 0.5 else -1
        sag = 0.05 * math.sin(u * 17) * math.sin(v * 13)
        if q < 0.55:
            return V((x, side * q / 0.55 * 1.1, bed + high - 0.07 * (q / 0.55) ** 2 + sag))
        f = (q - 0.55) / 0.45
        return V((x, side * (1.12 + 0.2 * f ** 0.5), bed + high - 0.09 - (high - 0.62) * f + sag))

    cargo.append(lake.net(drape, 9, 11, mix(ROPE, C["teal_deep"], 0.15), 0.042))
    for u in (0.1, 0.5, 0.9):
        for v in (0, 1):
            p = drape(u, v)
            cargo.append(rope(p, (p.x, p.y, bed + 0.3), 0, 0.06))
    # freight list on the side of the cart
    pad = mat(METAL, [box((0, 0, 0), (0.8, 0.06, 1.05), mix(C["bark"], DARK, 0.3), bevel=0), box((0.01, -0.045, -0.05), (0.68, 0.03, 0.86), mix(CREAM, (1, 1, 1), 0.25), (0, 2, 0), bevel=0), box((0, -0.06, 0.45), (0.34, 0.08, 0.14), STEEL, bevel=0)] + [box((-0.05 + 0.05 * (i % 2), -0.065, 0.22 - 0.15 * i), (0.42 + 0.08 * (i % 2), 0.01, 0.04), STEEL, bevel=0) for i in range(4)])
    cargo += put(pad, (-0.95, -1.43, bed + 0.75), roll=-5, pitch=-4)
    everything = flat(cart + cargo)
    tilt = math.degrees(math.asin((1.14 + 0.23 - 0.1) / 4.2))
    put(everything, (-0.3, 0, -(bed - 0.47)))  # axle to the origin
    parts += put(everything, (0, 0, 1.14), roll=-tilt)
    for s in (-1, 1):
        parts += put(wheel_(1.18, tint(LOG, rng, 0.1), rng), (0, s * 1.62, 1.12), pitch=90 * s)
    put(parts, (0.37, 0.33, 0))
    # the opened box: straw with a hollow, one jar still in it, the lid against its back
    side = crate(1.6, 1.6, 1.35, rng, True)
    for s in (-1, 1):
        side.append(timber((-0.85, s * 0.5, -0.35), (0.85, s * 0.5, -0.35), 0.3, 30 + s, 0.75))
    straw, tones = [], [mix(C["canvas"], k.rgb(206, 178, 104), q) for q in (0.3, 0.6, 0.9)]
    heap = [[(-0.72 + 1.44 * i / 5, -0.72 + 1.44 * j / 5, 1.08 + 0.3 * noise.noise(V((i * 0.7, j * 0.7, 4))) - 0.25 * math.exp(-((i - 3.4) ** 2 + (j - 2) ** 2) / 1.6)) for j in range(6)] for i in range(6)]
    straw.append(cloth(heap, 0.05, tones[0], lambda a, b: tones[int((a * 7 + b * 13) * 3) % 3]))
    for i in range(85):  # stalks: the last nine fell on the ground
        low = i >= 76
        a = rng.uniform(2.7, 3.9) if low else rng.uniform(0, TAU)
        rr = rng.uniform(1.05, 1.25) if low else rng.uniform(0.1, 0.7)
        p = V((math.cos(a) * rr, math.sin(a) * rr, 0.05 if low else 1.1))
        turn = a + rng.uniform(-1, 1)
        d = V((math.cos(turn), math.sin(turn), 0.08 if low else rng.uniform(0.1, 0.9))).normalized() * rng.uniform(0.4, 0.7)
        w = V((-d.y, d.x, 0)).normalized() * 0.045
        end = p + d - UP * (0 if low else 0.12)
        if not low and max(abs(end.x), abs(end.y)) > 0.7 and end.z < 1.55:
            continue  # would stick through the boards
        straw.append(make([p - w, p + w, p + d * 0.6 + w, p + d * 0.6 - w, end], [(0, 1, 2, 3), (3, 2, 4)], tones[i % 3], face_out=UP, name="Straw"))
    jar = mat(METAL, put(lathe([(0.0, 0), (0.3, 0.05), (0.36, 0.3), (0.28, 0.6), (0.16, 0.7), (0.2, 0.78), (0, 0.8)], C["teal"], 9, [C["teal_deep"], C["teal_deep"], C["teal"], mix(C["teal"], CREAM, 0.35), C["teal"], DARK, DARK]), (-0.25, -0.2, 0.95), roll=24, pitch=-10))
    lid = mat(WOOD, [box((0, -0.57 + 0.38 * i, 0), (1.7, 0.34, 0.1), tint(mix(LOG, SILVER, rng.uniform(0.2, 0.8)), rng, 0.1), bevel=0, crook=0.06, seed=i + 40) for i in range(4)] + [box((s * 0.55, 0, -0.1), (0.2, 1.5, 0.1), mix(LOG, C["bark_dark"], 0.3), bevel=0) for s in (-1, 1)])
    put(lid, (0.0, 1.14, 0.68), pitch=72 + 180)
    parts += put(side + mat(FABRIC, straw) + jar + lid, (3.05, -1.2, 0), yaw=-7)
    dust([ob for ob in flat(parts) if ob.get("mat", METAL) != FABRIC], 0, 1.0, amount=0.5)
    return done(parts, reach=0.9, shade=0.55, ground=0.05)


def facts_freight():
    anchors = {"work": sp((1.0, -1.9, 0), (0, 1)), "box": sp((3.05, -1.2, 1.2), (0, -1)), "list": sp((-0.9, -1.2, 2.2), (0, -1))}
    boxes = [solid((0.0, 0.35, 1.9), (4.2, 3.6, 3.8)), solid((-2.9, 0.35, 0.5), (1.8, 0.8, 1.0)), solid((3.05, -1.0, 0.6), (1.8, 2.1, 1.9), Matrix.Rotation(math.radians(-7), 3, "Z"))]
    return anchors, boxes, "Drawbar points to +X."


# ---------------------------------------------------------------- board for newcomers

# Two grown posts carry a small roof of bark slabs; on the side of the landing place hangs the map, on the other side one can sit and wait.
MAP_AT, MAP_SIZE, MAP_TILT = (0, -0.72, 4.72), (5.4, 3.6), 8


def arrival_board():
    rng = random.Random(55)
    wood, metal, glow = [], [], []
    for s in (-1, 1):
        wood.append(log([(s * 3.25, 0.1, -0.9, 0.42), (s * 3.3, 0.05, 1.5, 0.36), (s * 3.15, 0.12, 5, 0.32), (s * 3.3, 0.1, 8.95, 0.26)], sides=6, steps=2, seed=3 + s))
        wood.append(timber((s * 3.28, -1.8, 7.62), (s * 3.28, 1.8, 7.55), 0.3, 8 + s, 0.34))
        for e in (-1, 1):  # crooked struts
            wood.append(log([(s * 3.2, 0.1 + e * 0.2, 5.5, 0.16), (s * 3.24, e * 0.75, 6.5, 0.17), (s * 3.28, e * 1.5, 7.5, 0.13)], sides=5, steps=1, seed=20 + s + 3 * e))
        wood += [t.lashing((s * 3.28, 0.1, 7.55), (0, 0, 1), 0.33, 4, 0.11, 7), t.lashing((s * 3.22, 0.1, 5.35), (0, 0, 1), 0.34, 3, 0.1, 7)]
    wood.append(log([(-3.85, 0.05, 9.0, 0.2), (0, 0.02, 9.05, 0.22), (3.9, 0.05, 8.98, 0.19)], sides=6, steps=1, seed=30))
    for y in (-1.7, 1.7):
        wood.append(log([(-3.85, y, 7.88, 0.15), (0, y, 7.93, 0.16), (3.85, y, 7.88, 0.14)], sides=5, steps=1, seed=int(y * 9)))
    # roof: slabs of bark, three rows a side, worn grey, each one shaped
    for e in (-1, 1):
        a, b = V((0, e * 0.02, 9.32)), V((0, e * 1.8, 8.114))
        down = (b - a).normalized()
        out = V((0, -down.z * e, abs(down.y)))
        q0, q1 = a.lerp(b, 0.0) - out * 0.03, a.lerp(b, 0.97) - out * 0.03
        wood.append(mat(WOOD, make([V((x, q.y, q.z)) - out * d for d in (0, 0.06) for x, q in ((-3.86, q0), (3.86, q0), (3.86, q1), (-3.86, q1))], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], mix(C["bark"], C["bark_dark"], 0.55), name="Lining"))[0])
        for row in range(3):
            n = 9 if row % 2 else 8
            edges = [-3.95 + 7.9 * i / n + (rng.uniform(-0.12, 0.12) if 0 < i < n else 0) for i in range(n + 1)]
            s0, s1 = max(row * 0.31 - 0.04, 0), row * 0.31 + 0.38
            for i in range(n):
                x0, x1, mid = edges[i] + 0.02, edges[i + 1] - 0.03, (edges[i] + edges[i + 1]) / 2
                p0, p1 = a.lerp(b, s0) + out * (0.02 + 0.02 * row), a.lerp(b, s1 + rng.uniform(-0.04, 0.03)) + out * (0.16 + 0.03 * row + rng.uniform(-0.02, 0.05))
                cup = out * 0.07
                c = tint(mix(mix(C["bark"], C["teal_deep"], 0.12), SILVER, rng.uniform(0.0, 0.55)), rng, 0.14)
                pts = [V((x0, p0.y, p0.z)), V((mid, p0.y, p0.z)) + cup, V((x1, p0.y, p0.z)), V((x1 - 0.06, p1.y, p1.z)), V((mid + rng.uniform(-0.1, 0.1), p1.y, p1.z)) + cup + down * rng.uniform(0.04, 0.1), V((x0 + 0.05, p1.y, p1.z))]
                faces = [(0, 1, 4, 5), (1, 2, 3, 4), (6, 11, 10, 7), (7, 10, 9, 8), (5, 4, 10, 11), (4, 3, 9, 10), (0, 5, 11, 6), (3, 2, 8, 9), (0, 6, 7, 1), (1, 7, 8, 2)]
                wood.append(mat(WOOD, make(pts + [p - out * 0.11 for p in pts], faces, c, [c] * 3 + [worn(c)] * 3 + [C["bark_dark"]] * 6, name="Slab"))[0])
    wood.append(log([(-3.92, 0, 9.42, 0.17), (0, 0, 9.48, 0.2), (3.92, 0.02, 9.4, 0.16)], sides=5, steps=1, seed=44))
    for x in (-2.6, 0.1, 2.5):
        wood.append(t.lashing((x, 0.02, 9.33), (1, 0, 0), 0.27, 3, 0.1, 7))
    # panel: dark sheet in a timber frame, two cross beams carry it
    (w, h), face = MAP_SIZE, []
    face += mat(METAL, [make([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 1, 2, 3)], mix(C["soot"], C["teal_deep"], 0.35), face_out=(0, -1, 0)), box((0, 0.1, 0), (w + 0.1, 0.16, h + 0.1), mix(C["metal"], C["earth"], 0.35), bevel=0)])
    # its back is for the one who repairs it: folded ribs, a hatch with two latches, the cable comes out below and runs to the post
    sheet = mix(C["metal"], C["earth"], 0.2)
    face += mat(METAL, [box((x, 0.24, 0), (0.2, 0.14, h), sheet, bevel=0) for x in (-2.35, -0.55, 2.35)] + [box((0.9, 0.22, -0.25), (1.9, 0.12, 1.5), mix(C["metal"], C["canvas"], 0.3), bevel=0.03)]
                + [box((1.66, 0.3, z), (0.3, 0.08, 0.16), DARK, bevel=0) for z in (-0.65, 0.15)] + [box((-0.02, 0.28, z), (0.1, 0.1, 0.34), DARK, bevel=0) for z in (-0.7, 0.2)]
                + [o.tube([(-1.1, 0.2, 0.55), (-1.15, 0.3, 0.2), (-1.5, 0.26, -0.5), (-1.3, 0.3, -1.1), (-1.9, 0.27, -1.45), (-2.95, 0.3, -1.3)], 0.06, C["rubber"], 4, 2), box((-1.1, 0.24, 0.72), (0.5, 0.16, 0.36), DARK, bevel=0)])
    for s in (-1, 1):
        face += [timber((-w / 2 - 0.35, -0.03, s * (h / 2 + 0.14)), (w / 2 + 0.35, -0.03, s * (h / 2 + 0.14)), 0.3, 50 + s, 0.34, tint(mix(LOG, SILVER, 0.35), rng, 0.08)), timber((s * (w / 2 + 0.14), -0.01, -h / 2 - 0.1), (s * (w / 2 + 0.14), -0.01, h / 2 + 0.1), 0.28, 54 + s, 0.3)]
        face += mat(METAL, [rod((sx * (w / 2 + 0.14), -0.25, s * (h / 2 + 0.14)), (sx * (w / 2 + 0.14), -0.15, s * (h / 2 + 0.14)), 0.1, DARK, 6) for sx in (-1, 1)])
    parts = put(face, MAP_AT, pitch=-MAP_TILT)
    for z, y in ((3.3, -0.55), (6.2, -0.15)):
        wood.append(timber((-3.35, y, z), (3.35, y, z), 0.26, int(z * 7), 0.3, mix(LOG, C["bark_dark"], 0.2)))
    # bench behind it, polished by use; a plank to lean on
    for i, y in enumerate((1.0, 1.5)):
        wood += mat(WOOD, box((0.1, y, 1.72 + 0.02 * i), (5.9, 0.47, 0.22), tint(mix(LOG, C["canvas"], 0.35), rng, 0.06), bevel=0.05, crook=0.05, cuts=2, seed=60 + i))
    wood += mat(WOOD, box((0.05, 0.52, 3.0), (5.9, 0.14, 0.62), tint(mix(LOG, SILVER, 0.4), rng, 0.06), (9, 0, 0), bevel=0, crook=0.05, cuts=1, seed=66))
    for x in (-2.3, 2.45):
        wood += [log([(x, 1.25, -0.9, 0.34), (x + 0.05, 1.25, 1.62, 0.29)], sides=6, steps=1, seed=70 + int(x)), timber((x, 0.55, 1.5), (x, 1.75, 1.5), 0.2, 75 + int(x)), timber((x, 0.72, 1.4), (x, 0.38, 3.3), 0.16, 78 + int(x))]
    # somebody waits for the next rocket: bundle on the bench, stick against the post
    roll_ = mix(C["canvas"], C["bark"], 0.3)
    bundle = [lathe([(0, -0.75), (0.3, -0.72), (0.38, -0.55), (0.36, 0.55), (0.3, 0.72), (0, 0.75)], C["canvas"], 9, [C["bark"], roll_, C["canvas"], C["canvas"], roll_, C["bark"]])] + [lathe([(0.37, z - 0.06), (0.43, z), (0.37, z + 0.06)], C["bark_dark"], 9) for z in (-0.38, 0.38)]
    wood += mat(WOOD, put(put(bundle, pitch=90, yaw=90), (1.9, 1.25, 2.2), yaw=7))
    wood.append(log([(-3.75, 1.55, -0.08, 0.09), (-3.65, 1.0, 2.6, 0.085), (-3.58, 0.48, 5.1, 0.1), (-3.64, 0.38, 5.5, 0.13)], sides=5, steps=1, seed=81))
    # lamp under the eaves, in front of the map
    lx, ly = 3.6, -1.6
    wood.append(rope((lx, ly, 7.85), (lx, ly, 7.4), 0, 0.05))
    metal += put([lathe([(0.1, 0.1), (0.37, -0.16), (0.3, -0.2)], DARK, 7, [DARK, worn(DARK), DARK]), lathe([(0.3, -0.92), (0.26, -1.02), (0, -1.04)][::-1], DARK, 7)] + [rod((math.cos(a) * 0.3, math.sin(a) * 0.3, -0.18), (math.cos(a) * 0.27, math.sin(a) * 0.27, -0.95), 0.035, DARK, 3) for a in (0.4, 1.97, 3.54, 5.11)], (lx, ly, 7.35))
    glow += mat(GLOW, put(lathe([(0.2, -0.92), (0.26, -0.55), (0.19, -0.2)], C["lamp"], 7), (lx, ly, 7.35)))
    dust(wood, -0.1, 1.3, amount=0.45)
    return done(mat(WOOD, wood) + parts + mat(METAL, metal) + glow, reach=1.3, shade=0.55, ground=0.05)


def facts_board():
    p = V(MAP_AT) + V((0, -0.03, 0))
    anchors = {"map": {**sp(p, (0, -1)), "pitch": MAP_TILT, "size": list(MAP_SIZE)}, "read": sp((0, -3.5, 0), (0, 1)), "bench": sp((-0.6, 1.25, 1.85), (0, 1)), "lamp": sp((3.6, -1.6, 6.8))}
    boxes = [solid((0, -0.45, 4.7), (6.2, 0.8, 4.3)), solid((0.1, 1.25, 0.9), (5.9, 1.1, 1.9), walk=True), solid((0.05, 0.5, 2.7), (5.9, 0.3, 1.4))]
    boxes += [solid((s * 3.25, 0.1, 4.2), (0.8, 0.8, 9.0)) for s in (-1, 1)] + [solid((0, e * 1.0, 8.72), (8.0, 2.5, 0.35), Matrix.Rotation(math.radians(-34 * e), 3, "X")) for e in (-1, 1)]
    return anchors, boxes, "`map` = middle of the visible dark face, 5.4 wide, 3.6 high. CFrame = at * yaw * CFrame.Angles(rad(pitch), 0, 0): the face leans back. The picture part sits 0.03 in front of it. Bench looks to +Z."


# ---------------------------------------------------------------- three lamps, each with its own place

def lamp_hook():
    """Residents, along the village path: a branch that grew crooked, woven lantern."""
    rng = random.Random(66)
    wood, stones, glow = [], [], []
    wood.append(t.log([(0.12, 0, -1.0, 0.34), (0.1, 0.02, 0.6, 0.29), (-0.16, 0.06, 3.0, 0.24), (0.14, -0.02, 5.6, 0.2), (-0.02, 0.0, 7.6, 0.17), (0.1, 0, 8.65, 0.14), (0.45, 0, 9.0, 0.12), (0.78, 0, 8.85, 0.1), (0.87, 0, 8.45, 0.08)], sides=7, steps=3, seed=5))
    wood += [t.log([(0.08, 0.0, 5.5, 0.12), (-0.32, 0.06, 6.0, 0.08), (-0.42, 0.08, 6.35, 0.05)], sides=5, steps=1, seed=6), t.log([(-0.12, 0.05, 2.5, 0.11), (-0.34, -0.1, 2.75, 0.07)], sides=5, steps=1, seed=7)]
    wood += [t.lashing((0.03, 0, 8.05), (0.1, 0, 1), 0.155, 4, 0.06, 7), t.lashing((0.02, 0.01, 1.55), (-0.08, 0, 1), 0.27, 4, 0.08, 7)]
    # lantern: canes from ring to ring, rings of withies, resin light inside
    lx, top = 0.84, 7.95
    wood.append(rope((0.87, 0, 8.55), (lx, 0, top), 0, 0.05))
    shape = [(0.16, 0.0), (0.4, -0.28), (0.5, -0.75), (0.41, -1.2), (0.22, -1.45)]
    cane = mix(C["canvas"], C["bark"], 0.35)
    for i in range(9):
        a = i / 9 * TAU
        pts = [(lx + math.cos(a + 0.125 * j) * r, math.sin(a + 0.125 * j) * r, top + z, 0.04) for j, (r, z) in enumerate(shape)]
        wood += mat(WOOD, k.tube(pts, tint(cane, rng, 0.15), sides=3, steps=1))
    for r, z in ((0.42, -0.28), (0.52, -0.62), (0.51, -0.88), (0.42, -1.2)):
        wood += mat(WOOD, put(lathe([(r - 0.03, -0.05), (r + 0.04, 0), (r - 0.03, 0.05)], tint(cane, rng, 0.12), 9), (lx, 0, top + z)))
    wood += mat(WOOD, put([lathe([(0.34, -0.14), (0.46, -0.16), (0.14, 0.1), (0, 0.14)], C["bark_dark"], 9, [C["bark_dark"], SILVER, C["bark"], C["bark_dark"]]), lathe([(0, -1.5), (0.24, -1.46), (0.2, -1.4)], C["bark_dark"], 8)], (lx, 0, top)))
    warm = lambda q: mix(C["lamp"], PAINT, q)
    glow += mat(GLOW, put(lathe([(0, -1.35), (0.24, -1.25), (0.33, -0.8), (0.28, -0.35), (0, -0.2)], C["lamp"], 7, [warm(0.35), warm(0.3), warm(0), warm(0.15), warm(0.3)]), (lx, 0, top)))
    for i, (a, r, s, high) in enumerate(((5, 0.56, 0.46, 1.05), (78, 0.5, 0.36, 0.9), (140, 0.56, 0.48, 1.2), (215, 0.54, 0.4, 0.95), (290, 0.54, 0.44, 1.12))):
        ob = flat_stone(0, 0, -0.65, s * 0.84, high, 50 + i, 0.72, 0.1 + 0.15 * (i % 3))
        stones += put(ob, (math.cos(math.radians(a)) * r * 0.72 + 0.12, math.sin(math.radians(a)) * r * 0.85, 0), yaw=a + 90, pitch=rng.uniform(-6, 2))
    put(wood + stones + glow, (-0.4, 0, 0))
    dust(wood, 0.2, 1.6, amount=0.4)
    return done(mat(WOOD, wood) + stones + glow, reach=0.8, shade=0.5, ground=0.05)


def flat_stone(x, y, z, r, high, seed, squash=0.85, tone=0.3):
    """Split stone for dry laying: eight uneven corners, belly, lighter broken edge on top."""
    g, n = random.Random(seed), 8
    ring = []
    for i in range(n):
        a = (i + g.uniform(-0.25, 0.25)) / n * TAU
        q = r * g.uniform(0.85, 1.08)
        ring.append((math.cos(a) * q, math.sin(a) * q * squash))
    c = tint(mix(C["rock"], C["rock_light"], tone), g, 0.1)
    verts, paints = [], []
    for q, h, shade_ in ((0.84, 0, mix(c, C["rock_dark"], 0.5)), (1.0, 0.25, c), (0.97, 0.75, c), (0.84, 1.0, mix(c, C["rock_light"], 0.5))):
        verts += [(x + px * q, y + py * q, z + high * h + (g.uniform(-0.03, 0.03) if h else 0)) for px, py in ring]
        paints += [shade_] * n
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(3 * n, 4 * n))]
    return mat(STONE, make(verts, faces, c, paints, name="Flat"))[0]


def lamp_stone():
    """Residents, beside stairs and on banks: split stones laid dry, a light in the hollow under the top one."""
    rng = random.Random(77)
    stones, glow, z = [], [], -0.75
    for i, (r, high, x, y) in enumerate(((0.92, 1.12, 0, 0), (0.8, 0.44, 0.06, 0.03), (0.86, 0.38, -0.05, -0.02), (0.7, 0.5, 0.05, 0.02), (0.76, 0.32, -0.02, 0.0))):
        stones.append(flat_stone(x, y, z, r, high, 10 + i, tone=0.15 + 0.12 * (i % 3)))
        z += high - 0.03
    for i, a in enumerate((35, 150, 268)):  # three uprights, open between them
        stones += mat(STONE, [box((math.cos(math.radians(a)) * 0.47, math.sin(math.radians(a)) * 0.4, z + 0.58), (0.3, 0.26, 1.22), tint(C["rock"], rng, 0.1), (rng.uniform(-4, 4), rng.uniform(-4, 4), a), bevel=0.05, crook=0.1, seed=i + 4)])
    stones += [flat_stone(0.03, 0.0, z + 1.12, 0.9, 0.36, 31, tone=0.3), flat_stone(0.12, 0.05, z + 1.45, 0.5, 0.28, 32, tone=0.45)]
    glow += put(mat(GLOW, lathe([(0, 0), (0.2, 0.02), (0.26, 0.36), (0.18, 0.8), (0, 0.94)], C["lamp"], 6, [mix(C["lamp"], PAINT, 0.4), mix(C["lamp"], PAINT, 0.35), C["lamp"], C["lamp"], C["lamp"]])), (0, 0, z - 0.01))
    moss = mix(C["olive"], C["teal"], 0.35)
    recolor(stones, lambda p, c: mix(c, moss, 0.75 * min(max(noise.noise(p * 1.7 + V((3, 1, 0))) * 2.2 - 0.25 + (0.25 if p.y > 0.2 else 0) - max(p.z - 1.6, 0) * 0.3, 0), 1)))
    return done(stones + glow, reach=0.7, shade=0.5, ground=0.05, smooth=28)


def lamp_bulkhead():
    """Researchers: pipe driven into the ground, caged ship's lamp, cable strapped to it that goes into the soil."""
    parts = []
    steel = mix(STEEL, DARK, 0.25)
    parts += [rod((0, 0, -1.0), (0, 0, 5.35), 0.16, steel, 8), lathe([(0.55, -0.1), (0.55, 0.06), (0.42, 0.12), (0.2, 0.16), (0.2, 0.4), (0.16, 0.42)], DARK, 8, [C["earth"], worn(DARK), DARK, DARK, DARK, DARK])]
    parts += [rod((math.cos(a) * 0.43, math.sin(a) * 0.43, 0.05), (math.cos(a) * 0.43, math.sin(a) * 0.43, 0.2), 0.07, CREAM, 5) for a in (0.8, 2.4, 3.9, 5.5)]
    parts.append(lathe([(0.176, 4.3), (0.176, 4.75)], PAINT, 8))
    # head: back plate, housing, glass, cage of hoops, small hood
    head = [box((0, 0.16, -0.1), (0.62, 0.14, 0.95), DARK, bevel=0.04), box((0, 0.25, 0.1), (0.5, 0.2, 0.22), steel, bevel=0)]
    head += put([lathe([(0.44, 0), (0.44, 0.26), (0.36, 0.34), (0.3, 0.34)], steel, 10, [DARK, worn(steel), steel, DARK])], (0, 0.12, 0), pitch=90)
    lens = mat(GLOW, put(lathe([(0.3, 0.3), (0.28, 0.5), (0.17, 0.66), (0, 0.72)], C["lamp"], 9), (0, 0.12, 0), pitch=90))
    for a in (45, 135):
        loop = [(math.cos(q) * 0.37, 0, 0.3 + math.sin(q) * 0.55, 0.035) for q in (0, 0.6, 1.1, 1.57, 2.04, 2.54, 3.1416)]
        head += put(put(k.tube(loop, DARK, sides=4, steps=1), yaw=a), (0, 0.12, 0), pitch=90)
    head += put([k.tube([(math.cos(i * TAU / 10) * 0.35, math.sin(i * TAU / 10) * 0.35, 0.58, 0.03) for i in range(11)], DARK, sides=3, steps=1)], (0, 0.12, 0), pitch=90)
    hood = [[(math.sin(q) * (0.5 + 0.05 * j), 0.16 - 0.62 * j, math.cos(q) * (0.5 + 0.05 * j) - 0.06 * j) for j in range(2)] for q in (-1.15, -0.8, -0.4, 0, 0.4, 0.8, 1.15)]
    head.append(cloth(hood, 0.05, PAINT, lambda a, b: mix(PAINT, C["rust"], 0.15 + 0.3 * b)))
    parts += put(head, (0, -0.36, 5.45), pitch=10)
    put(lens, (0, -0.36, 5.45), pitch=10)
    parts.append(rod((0, 0, 5.35), (0, 0, 5.42), 0.2, DARK, 8))
    parts.append(k.tube([(0.1, -0.2, 5.1, 0.05), (0.26, 0.0, 4.85, 0.05), (0.22, 0.06, 4.0, 0.05), (0.23, 0.05, 2.4, 0.05), (0.22, 0.08, 0.9, 0.05), (0.38, 0.15, 0.35, 0.05), (0.66, 0.22, 0.12, 0.05), (0.85, 0.28, -0.3, 0.05)], C["rubber"], sides=4, steps=2))
    parts += [put(lathe([(0.2, -0.05), (0.25, 0), (0.2, 0.05)], CREAM, 7), (0.04, 0.01, z))[0] for z in (1.4, 3.2)]
    dust(parts, -0.1, 1.2, amount=0.5)
    return done(parts + lens, reach=0.7, shade=0.5, ground=0.04)


def facts_lamps(name):
    lamp = {"lamp_hook": (0.44, 0, 7.15), "lamp_stone": (0, 0, 2.4), "lamp_bulkhead": (0, -0.85, 5.3)}[name]
    size = {"lamp_hook": (0.9, 0.9, 9.0), "lamp_stone": (1.5, 1.4, 4.4), "lamp_bulkhead": (0.7, 0.7, 6.4)}[name]
    note = {"lamp_hook": "Lantern hangs to -X; turn that side to the path.", "lamp_stone": "For stairs and banks.", "lamp_bulkhead": "Shines to -Z, cable goes into the soil at -X."}[name]
    return lambda: ({"lamp": sp(lamp, (0, -1))}, [solid((-0.3 * (name == "lamp_hook"), 0, size[2] / 2 - 0.5 * (name != "lamp_hook")), size)], note)


# ---------------------------------------------------------------- table, pictures, export

BUILD, TABLE, SHOTS = {}, {}, {}


def _register(name, function, facts, shots, *pieces):
    BUILD[name], TABLE[name], SHOTS[name] = (function, pieces), facts, shots


def land(f, near=60, step=2.0, color=(94, 122, 66)):
    """Ground f(x, y) for pictures."""
    n = int(near / step)
    at = [-400, -150] + [i * step for i in range(-n, n + 1)] + [150, 400]
    m = len(at)
    verts = [(x, y, f(x, y) + (noise.noise(V((x, y, 0)) * 0.13) * 0.12)) for y in at for x in at]
    ob = make(verts, [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(m - 1) for i in range(m - 1)], k.rgb(*color), face_out=(0, 0, 1), name="Floor")
    recolor(ob, lambda p, c: mix(c, k.rgb(120, 134, 76), 0.5 + 0.5 * noise.noise(p * 0.12)))
    ob.name = "Floor"
    return ob


def smooth(a, b, x):
    x = min(max((x - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def deck_scene():
    land(lambda x, y: -1.75 - 5.2 * smooth(3, -13, x) - 9 * smooth(-13, -45, x) + 3.0 * smooth(24, 60, x))
    t.dummy((4, 0.3, 0))
    t.dummy((21.5, 2.5, -1.75))


def lake_scene():
    """With the boardwalk it joins and the cliff close behind it."""
    lake.water(WATER_AT, 400)
    land(lambda x, y: -17 + 22 * smooth(15.4, 16.6, y) + 3 * smooth(20, 40, y), 50, 1.2, (122, 116, 104))
    for i in (-1, 0, 1):
        for m, ob in lake.boardwalk_straight().items():
            ob.name = f"walk_{m}"
            ob.location, ob.rotation_euler = (12 * i, -20.1, -1.2), (0, 0, math.radians(90))
    t.dummy((6.5, -4, 0))
    t.dummy((-18.9, -2.6, 0))


def with_rocket(at, yaw=0.0):
    for m, ob in o.rocket().items():
        ob.name = f"rocket_{m}"
        ob.location, ob.rotation_euler = at, (0, 0, math.radians(yaw))


_register("landing_deck", landing_deck, facts_deck, (deck_scene, {
    "ramp": ((42, -18, 4.5), (4, 0, 0), 30), "player": ((27, 9, 3.2), (0, -2, 0.5), 24), "top": ((38, -34, 36), (0, 0, -1), 32), "valley": ((-38, -26, -1.5), (0, 0, -2.5), 28), "on": ((-9, 19, 5), (1, -10, 0), 22),
    "rocket": ((46, 26, 13), (0, 1, 3), 30)}), METAL, STONE, GLOW, PULSE)


def _lake_platform():
    import landing2  # steel deck on pipe piles; `lake_platform` above is the first version, its sizes and facts still hold
    return landing2.lake_platform()


_register("lake_platform", _lake_platform, facts_platform, (lake_scene, {
    "shore": ((9, -40, 4.5), (-3, 0, 0), 28), "top": ((28, -36, 32), (-3, -3, -1), 32), "balcony": ((-7, -9, 5.2), (-19, 1.5, 1.5), 24), "side": ((40, 6, 2.0), (4, -2, -0.5), 30), "walk": ((-1.5, -24, 3.8), (0, 0, 1), 24), "back": ((-26, 30, 20), (-2, 2, -1), 30),
    "rocket": ((40, -28, 10), (0, -2, 3), 30)}), METAL, WOOD, GLOW)


def meadow(*dummies):
    def scene():
        land(lambda x, y: 0.0, 40)
        for p in dummies:
            t.dummy(p)
    return scene


def around_shots(h, near, goal=0.45):
    """Player height from the front, from the left and from behind, and one from above."""
    g = (0, 0, h * goal)
    return {"front": ((near * 0.35, -near, 5), g, 30), "left": ((-near * 0.85, -near * 0.6, 5), g, 30), "back": ((near * 0.5, near * 0.9, 5), g, 30), "top": ((near * 0.5, -near * 0.8, near * 0.75), (0, 0, h * 0.25), 30)}


_register("port_tap", port_tap, facts_tap, (meadow((7.6, -1.5, 0)), {**around_shots(8, 17), "close": ((3.4, -8.5, 4.4), (1.2, 0, 2.1), 26), "wide": ((9, -27, 5), (0, 0, 6.2), 32), "wind": ((-6, -14, 7), (2.5, 0, 11), 30)}), METAL, GLOW, SOCK)
_register("port_workshop", port_workshop, facts_workshop, (meadow((-8.2, -1.0, 0)), {**around_shots(8, 18), "close": ((-1.5, -9, 5), (0.2, 0.5, 3.3), 24)}), METAL, FABRIC, GLOW)
_register("port_freight", port_freight, facts_freight, (meadow((-5.6, 1.4, 0)), {**around_shots(4, 11), "close": ((4.6, -5.0, 4.6), (1.8, 0, 1.3), 28)}), WOOD, METAL, FABRIC)
_register("arrival_board", arrival_board, facts_board, (meadow((-4.9, -2.4, 0)), around_shots(9, 15)), WOOD, METAL, GLOW)
_register("lamp_hook", lamp_hook, facts_lamps("lamp_hook"), (meadow((-3.2, 0.4, 0)), {**around_shots(9, 12), "close": ((2.5, -4.5, 6.5), (0.6, 0, 7.3), 30)}), WOOD, STONE, GLOW)
_register("lamp_stone", lamp_stone, facts_lamps("lamp_stone"), (meadow((-3, 0.4, 0)), around_shots(4, 7)), STONE, GLOW)
_register("lamp_bulkhead", lamp_bulkhead, facts_lamps("lamp_bulkhead"), (meadow((-3, 0.4, 0)), {**around_shots(6, 9), "close": ((1.8, -3.5, 5.6), (0, 0, 5.2), 30)}), METAL, GLOW)


def build(name, folder=None):
    pieces = BUILD[name][0]()
    if set(pieces) != set(BUILD[name][1]):
        print("ERROR pieces of", name, sorted(pieces))
    for m, ob in pieces.items():
        ob.name = f"{name}_{m}"
        if folder:
            k.export(ob, folder / f"{name}_{m}.json", {"material": ROBLOX[m]})
    print("TOTAL", name, sum(count(pieces).values()), count(pieces))
    return pieces


def write_facts(name, pieces):
    """Measures the pieces and puts the model into world/anchors/stage6_port.json."""
    data = json.loads(FACTS.read_text(encoding="utf8")) if FACTS.exists() else {}
    points = [v.co for m, ob in pieces.items() if m != SOCK for v in ob.data.vertices]
    low, high = [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]
    anchors, boxes, note = TABLE[name]()
    data[name] = {"size": [round(high[i] - low[i], 1) for i in (0, 2, 1)], "low": round(low[2], 2), "high": round(high[2], 2), "triangles": count(pieces), "materials": {m: ROBLOX[m] for m in pieces}, "far": False, "anchors": anchors, "colliders": boxes, "note": note}
    data = {n: data[n] for n in BUILD if n in data}
    text = re.sub(r"\[\s+([-\d.,\s]+?)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)) + "]", json.dumps(data, indent=1))
    FACTS.write_text(text + "\n", encoding="utf8")
    print("FACTS", name, "boxes", len(boxes), "size", data[name]["size"], "x", [round(-high[0], 2), round(-low[0], 2)], "z", [round(low[1], 2), round(high[1], 2)])


def show_boxes(name):
    """Colliders as coloured blocks, read back from the file."""
    m = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    for b in json.loads(FACTS.read_text(encoding="utf8"))[name]["colliders"]:
        rx, ry, rz = (math.radians(a) for a in b["turn"])
        q = m.transposed() @ (Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(rz, 3, "Z")) @ m
        ob = o.box((0, 0, 0), (b["size"][0], b["size"][2], b["size"][1]), C["teal"] if b["walk"] else C["rust"], bevel=0)
        ob.data.transform(Matrix.Translation(m.transposed() @ V(b["at"])) @ q.to_4x4())
        k._paint(ob, [C["teal"] if b["walk"] else C["rust"]] * 8)
        ob.name = "Box"


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    folder = Path(args[0])
    folder.mkdir(parents=True, exist_ok=True)
    only = [a[7:] for a in args if a.startswith("--shot=")]
    for name in [a for a in args[1:] if a[0] != "-"] or BUILD:
        k.reset()
        pieces = build(name, folder if "--json" in args else None)
        if "--facts" in args:
            write_facts(name, pieces)
        if "--nopics" in args:
            continue
        scene, shots = SHOTS[name]
        t.studio()
        scene()
        if "--boxes" in args:
            show_boxes(name)
        if name == "port_tap":
            pieces[SOCK].location = V(SOCK_AT)
            pieces[SOCK].rotation_euler = (0, 0, math.radians(SOCK_YAW))
        rocket = False
        for shot, (eye, goal, lens) in sorted(shots.items(), key=lambda s: s[0].startswith("rocket")):
            if only and shot not in only:
                continue
            if shot.startswith("rocket") and not rocket:
                rocket = True
                for p in ((0, -11.5, 0),) if name == "landing_deck" else ((0, 0, 0),):
                    with_rocket(p, 90 if name == "landing_deck" else 0)
            mode = "clay" if "--clay" in args else "colour"
            lake.shoot(folder / f"{name}_{shot}{'_clay' if mode == 'clay' else ''}{'_boxes' if '--boxes' in args else ''}", eye, goal, lens, (1100, 760), mode)


if __name__ == "__main__":
    main()
