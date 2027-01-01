"""blender -b --factory-startup --python tools/model/stage6_field.py -- OUT_DIR [models] [--dry] [--view=a,b]

Work places of the field researchers (tools/model/AUFTRAG6.md): one person, one job, one place. Front is -Y, the ground is z = 0 and level,
everything that stands on it goes on 0.6 to 0.9 below. Facts for Studio: world/anchors/stage6_field.json.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bpy
from mathutils import Matrix, Vector, noise

import kit as k
import outpost as o
import quarter_village as qv

C, TAU, UP, V = o.C, math.tau, Vector((0, 0, 1)), Vector
mix, rgb = k.mix, k.rgb
METAL, WOOD, FABRIC, GLOW, STONE = o.METAL, o.WOOD, o.FABRIC, o.GLOW, o.STONE
box, rod, beam, hang, put, mat, tint, cloth, lathe, panel, plate, make, flat, dust, recolor, tube, bolts, worn, warp, slab = (
    o.box, o.rod, o.beam, o.hang, o.put, o.mat, o.tint, o.cloth, o.lathe, o.panel, o.plate, o.make, o.flat, o.dust, o.recolor, o.tube, o.bolts, o.worn, o.warp, o.slab)
at, anchor, collider, slope = qv.at, qv.anchor, qv.collider, qv.slope
DARK, STEEL, BONE, PAINT, RUBBER = C["metal_dark"], C["steel"], C["metal"], C["paint"], C["rubber"]
GLASS, BRASS, PAPER = rgb(38, 62, 66), rgb(150, 114, 66), rgb(216, 208, 188)
OLD = mix(C["bark"], C["rock_light"], 0.28)
ANCHORS = {}


# ---------------------------------------------------------------- helpers

def sunk(x, y, w, d, yaw=0.0, color=None, top=0.08, deep=0.7):
    """Hidden foot below a thing that stands on the ground, so that no gap opens where the ground is not quite flat."""
    return put(box((0, 0, (top - deep) / 2), (w, d, top + deep), color or mix(DARK, C["earth"], 0.4), bevel=0), (x, y, 0), yaw=yaw)


def prism(section, x0, x1, color):
    n = len(section)
    return make([(x, y, z) for x in (x0, x1) for y, z in section], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))], color, name="Prism")


def hull(section, cuts, color, rng, thick=0.08, colors=None, skip=(), ends=(None, None), rim=0.1, amount=0.05):
    """Housing with a (y, z) section along X: dark core, one sheet per face and bay, sheets at both ends."""
    n = len(section)
    mid = V((sum(p[0] for p in section) / n, sum(p[1] for p in section) / n))
    parts = [prism(section, cuts[0], cuts[-1], C["soot"])]
    for b in range(len(cuts) - 1):
        for i in range(n):
            if (b, i) in skip:
                continue
            p, q = section[i], section[(i + 1) % n]
            quad = [(cuts[b], *p), (cuts[b + 1], *p), (cuts[b + 1], *q), (cuts[b], *q)]
            parts.append(panel(quad, tint((colors or {}).get((b, i), color), rng, amount), thick, 0.025, 0.035, rim, out=(0, (p[0] + q[0]) / 2 - mid.x, (p[1] + q[1]) / 2 - mid.y)))
    for x, s, c in ((cuts[0], -1, ends[0]), (cuts[-1], 1, ends[1])):
        parts.append(panel([(x, *p) for p in section], c or color, thick, 0.025, 0.035, rim, out=(s, 0, 0)))
    return parts


def disc(r, color, sides=12, out=(0, -1, 0), wob=0.0, seed=0):
    """Flat round patch looking to -Y."""
    rng = random.Random(seed)
    return make([(math.cos(i / sides * TAU) * r * (1 + rng.uniform(-wob, wob)), 0, math.sin(i / sides * TAU) * r * (1 + rng.uniform(-wob, wob))) for i in range(sides)], [tuple(range(sides))], color, face_out=out)


def timber(a, b, r0, r1, color, sides=6, bend=0.0, seed=0, cells=4):
    """Round wood, grown, not turned."""
    a, b = V(a), V(b)
    rng = random.Random(seed)
    side = (b - a).cross(V((0.3, 1, 0.1))).normalized()
    pts = []
    for i in range(cells + 1):
        t = i / cells
        p = a.lerp(b, t) + side * bend * math.sin(t * math.pi) + V([rng.uniform(-1, 1) * r0 * 0.12 for _ in range(3)])
        pts.append((*p, r0 + (r1 - r0) * t))
    ob = k.tube(pts, color, sides=sides, steps=1)
    return recolor(ob, lambda p, c: mix(c, C["bark_dark"] if noise.noise(V((p.x * 6, p.y * 6, p.z * 0.9 + seed))) > 0.05 else OLD, 0.35))[0]


def lashing(p, axis, r, turns=3, thick=0.05, color=None):
    """Rope wound round a post."""
    rows = [(r, -turns * thick)]
    for i in range(turns):
        z = (-turns + 1 + 2 * i) * thick
        rows += [(r + thick * 1.1, z - thick * 0.45), (r + thick * 1.1, z + thick * 0.45), (r + thick * 0.35, z + thick)]
    ob = lathe(rows, color or C["rope"], 8)
    ob.data.transform(Matrix.Translation(p) @ V(axis).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return ob


def rope(points, r=0.045, color=None, sides=4, steps=2):
    return k.tube([(*p, r) for p in points], color or C["rope"], sides=sides, steps=steps)


def stool(high=1.75, wide=1.3, seat=None, folded=False):
    """Camp stool: two crossed frames and a strip of canvas. Returns metal, fabric."""
    seat = seat or C["olive"]
    metal, soft = [], []
    h = wide / 2
    foot = h * 0.9 if not folded else 0.1
    top = h * 0.9 if not folded else 0.12
    long = high if not folded else high + 0.35
    for s, c, w in ((-1, STEEL, 0.02), (1, DARK, 0.12)):
        for y in (-1, 1):
            metal.append(rod((-s * foot, y * (h - w), -0.6 if not folded else 0), (s * top, y * (h - w), long), 0.065, c, 6))
        low = -0.6 if not folded else 0
        x = s * (-foot + (foot + top) * (0.14 - low) / (long - low))
        metal.append(rod((x, -h + w, 0.14), (x, h - w, 0.14), 0.055, c, 5))
        metal.append(rod((s * top, -h + w, long), (s * top, h - w, long), 0.065, c, 6))
    for y in (-1, 1):
        metal.append(rod((0, y * (h + 0.04), long * 0.42), (0, y * (h - 0.2), long * 0.42), 0.09, DARK, 6))
    drop = 0.2 if not folded else 0.95
    f = lambda t, s: mix(seat, C["earth"], 0.4 if s in (0, 1) else 0.08 + 0.2 * math.sin(t * math.pi))
    soft.append(cloth([[((t - 0.5) * 2 * (top + 0.05), (q - 0.5) * 2 * (h - 0.16), long + 0.06 - drop * (1 - (2 * t - 1) ** 2)) for q in (0, 0.33, 0.67, 1)] for t in (0, 0.15, 0.35, 0.5, 0.65, 0.85, 1)], 0.05, seat, f))
    return metal, soft


def given(name, anchors, colliders, note=""):
    ANCHORS[name] = {"anchors": anchors, "colliders": colliders, "note": note}


# ---------------------------------------------------------------- 1 the counter at every catch spot

def cupped(r, deep, petals, color, back, cols=40):
    """Listening dish: shallow, pressed from one sheet, stiffened by folds that run to the rim."""
    rows = [(0.16, -0.05), (0.16, 0.0), (0.5, 0.05), (0.8, 0.24), (1.0, 0.56), (1.03, 0.62), (0.98, 0.63), (0.78, 0.33), (0.48, 0.13), (0.15, 0.08), (0, 0.08)]
    rim = worn(color)
    ob = lathe([(a * r, z * deep) for a, z in rows], color, cols, [back, back, back, back, rim, rim, rim, color, mix(color, back, 0.25), mix(color, back, 0.5), DARK])

    def f(p):
        a, t = math.atan2(p.y, p.x), math.hypot(p.x, p.y) / r
        wave = abs(math.sin(a * petals / 2)) ** 0.6  # 1 in the middle of a flute, 0 on a fold
        t3 = max(t - 0.15, 0) ** 1.5
        s = 1 - 0.035 * (1 - wave) * t3
        return V((p.x * s, p.y * s, p.z - (0.5 * wave - 0.3) * 0.22 * deep * t3))

    warp(ob, f)
    return recolor(ob, lambda p, c: mix(c, DARK, 0.3 * (1 - abs(math.sin(math.atan2(p.y, p.x) * petals / 2)) ** 0.5) * min(math.hypot(p.x, p.y) / r * 1.5, 1)))[0]


COUNTER_TILT, PLATE_TILT = 27, 12


def spot_counter():
    """A drum on a low tripod watches the spot: one large lens, a listening dish on its own neck, and a ring of flaps round the top; for every animal seen
    one flap tips outward. The result is read at the back on a screen that folds out."""
    rng = random.Random(12)
    metal, glow = [], []
    c, low = V((0, -0.22, 0)), V((0, 0, -0.2))  # middle of the tripod; the drum is drawn 0.2 higher than it sits
    # tripod: three short box legs, wide flat feet with a spike
    for i, a in enumerate((270, 30, 150)):
        w, t = at(a, 1), at(a + 90, 1)
        far = 1.0 if i == 0 else 1.24
        foot = c + w * far
        foot = V((foot.x, foot.y, 0.13))
        hip = c + w * 0.44 + UP * 1.48
        knee = hip.lerp(foot, 0.52)
        metal += [beam(hip + UP * 0.05, knee, 0.34, BONE, depth=0.3, bevel=0.05, edge=True), rod(knee + (hip - knee) * 0.1, foot + UP * 0.1, 0.1, STEEL, 8), rod(knee + (hip - knee) * 0.12, knee - (hip - knee) * 0.1, 0.19, DARK, 8)]
        metal += [put(lathe([(0.3, -0.14), (0.32, -0.02), (0.26, 0.05), (0.15, 0.09), (0.14, 0.22), (0, 0.24)], DARK, 10, [C["earth"], worn(DARK), DARK, STEEL, STEEL, STEEL]), foot)[0], rod(foot - UP * 0.1, foot - UP * 0.85, 0.09, DARK, 5, 0.03)]
        metal += [rod(hip + t * 0.24 - UP * 0.02, hip - t * 0.24 - UP * 0.02, 0.13, DARK, 8), beam(c + UP * 0.8, knee - UP * 0.02, 0.07, STEEL, bevel=0)]
    metal += put([lathe([(0.1, 0.85), (0.14, 0.9), (0.14, 1.4), (0.5, 1.55), (0.56, 1.62), (0.56, 1.86), (0.5, 1.92), (0.4, 1.94), (0.4, 2.02)], DARK, 18, [DARK, DARK, DARK, DARK, worn(DARK), worn(DARK), STEEL, STEEL, STEEL])], c + low)
    legs, metal = metal, []
    # drum: foot ring, body of plates, orange band, flap ring, lid
    r, n = 0.84, 18
    rows = [(0.5, 2.0, DARK), (0.78, 2.04, DARK), (r, 2.12, worn(DARK)), (r, 2.24, DARK), (r - 0.05, 2.26, C["soot"]), (r - 0.05, 2.3, C["soot"]), (r, 2.32, worn(BONE)), (r, 2.36, BONE), (r, 3.0, BONE), (r, 3.04, worn(BONE)),
            (r - 0.04, 3.06, C["soot"]), (r - 0.04, 3.09, C["soot"]), (r + 0.01, 3.11, worn(PAINT)), (r + 0.01, 3.14, PAINT), (r + 0.01, 3.27, PAINT), (r + 0.01, 3.3, worn(PAINT)), (r + 0.1, 3.31, DARK), (r + 0.1, 3.4, worn(DARK)), (r - 0.06, 3.41, DARK), (r - 0.14, 3.5, STEEL), (0.3, 3.62, STEEL), (0, 3.62, STEEL)]
    metal += put([lathe([(a, z) for a, z, _ in rows], BONE, n, [q for *_, q in rows], start=0.5)], c)
    for i in range(n):  # seams between the plates of the body
        if i % 3 == 0:
            w = at(i / n * 360 + 90, r * math.cos(math.pi / n) + 0.002)
            metal += put([box((0, 0, 0), (0.035, 0.03, 0.66), C["soot"], bevel=0)], c + w + UP * 2.68, yaw=i / n * 360)
    up = (0, 1, 2, 3, 4, 5)
    for i in range(16):  # the count: six flaps are tipped out
        a = 270 + 11.25 + i * 22.5
        on = i in up
        flap = [box((0, 0, 0.13), (0.2, 0.05, 0.26), PAINT if on else BONE, bevel=0)]
        metal += put(put(flap, (0, 0, 0), pitch=62 if on else -8), c + at(a, r + 0.03) + UP * 3.4, yaw=a + 90)
    # lens: short barrel, stepped glass like in a lighthouse, two guard hoops
    z = 2.67
    lens = [lathe([(0.56, 0.0), (0.68, 0.02), (0.68, 0.12), (0.61, 0.16), (0.61, 0.24), (0.67, 0.27), (0.67, 0.33), (0.62, 0.36), (0.57, 0.34), (0.55, 0.22)], DARK, 24, [DARK, DARK, worn(DARK), STEEL, STEEL, worn(DARK), DARK, worn(DARK), DARK, C["soot"]])]
    steps, tones = [], []
    for q, (ra, rb) in enumerate(((0.55, 0.44), (0.44, 0.335), (0.335, 0.235))):  # each ring: steep dark edge, flat bright slope
        steps += [(ra, 0.2 + 0.02 * q), (ra - 0.025, 0.28 + 0.02 * q), (rb + 0.005, 0.3 + 0.02 * q)]
        tones += [C["teal_deep"], mix(C["teal"], BONE, 0.45), mix(C["teal_deep"], C["teal"], 0.7)]
    steps += [(0.23, 0.26), (0.205, 0.34), (0.12, 0.385), (0, 0.4)]
    tones += [C["teal_deep"], mix(C["teal"], C["glow"], 0.25), mix(C["teal"], BONE, 0.5), mix(C["teal"], BONE, 0.65)]
    lens.append(lathe(steps, GLASS, 24, tones))
    lens += [rod((math.cos(a) * 0.645, math.sin(a) * 0.645, 0.1), (math.cos(a) * 0.645, math.sin(a) * 0.645, 0.28), 0.045, DARK, 5) for a in [q / 6 * TAU + 0.2 for q in range(6)]]
    for x in (-0.24, 0.24):
        y = math.sqrt(0.64 ** 2 - x * x)
        lens.append(tube([(x, -y, 0.3), (x, -y * 0.8, 0.44), (x, 0, 0.53), (x, y * 0.8, 0.44), (x, y, 0.3)], 0.032, STEEL, 6, 3))
    metal += put(lens, c + V((0, -r + 0.04, z)), pitch=90)
    # neck and dish, beside the middle, turned a little
    neck = c + V((-0.16, 0.26, 3.55))
    joint = neck + V((0, 0.02, 0.44))
    metal += [rod(neck, joint, 0.13, DARK, 8), put(lathe([(0.24, 0), (0.24, 0.1), (0.15, 0.16)], DARK, 10), neck)[0], rod(joint - V((0.2, 0, 0)), joint + V((0.2, 0, 0)), 0.14, STEEL, 9)]
    dish = [cupped(0.68, 0.42, 9, BONE, STEEL, 45), rod((0, 0, 0), (0, 0, 0.36), 0.04, DARK, 6), lathe([(0.06, 0.32), (0.1, 0.37), (0.1, 0.46), (0.06, 0.5), (0, 0.5)], PAINT, 9, [DARK, DARK, worn(PAINT), PAINT, PAINT]), lathe([(0.3, -0.14), (0.3, 0.02), (0.1, 0.06)], DARK, 10), rod((0, 0, -0.2), (0, 0, 0.02), 0.13, DARK, 8)]
    metal += put(put(dish, (0, 0, 0.16)), joint, yaw=-12, pitch=90 - 30)
    metal.append(tube([joint + V((0.1, 0.12, -0.02)), joint + V((0.24, 0.2, -0.2)), c + V((0.16, 0.42, 3.55))], 0.035, RUBBER, 5, 3))
    # lamp on the lid: on while the counter works
    lamp = c + V((0.48, 0.1, 3.5))
    metal += [put(lathe([(0.13, 0), (0.13, 0.12), (0.1, 0.14)], DARK, 8), lamp)[0]]
    glow += mat(GLOW, put(lathe([(0.1, 0.13), (0.1, 0.27), (0.05, 0.33), (0, 0.34)], C["lamp"], 8), lamp))
    # side: reading window with blank counting wheels, and a carrying handle on the other side
    wheel = [box((0, 0, 0), (0.66, 0.16, 0.36), DARK, bevel=0.03)] + [put(rod((-0.085, 0, 0), (0.085, 0, 0), 0.15, (PAPER, PAPER, PAINT)[i], 10), (-0.19 + 0.19 * i, -0.02, 0))[0] for i in range(3)]
    metal += put(wheel, c + at(200, r + 0.02) + UP * 2.68, yaw=200 + 90)
    metal += [tube([c + at(-8, r - 0.02) + UP * 2.95, c + at(-8, r + 0.24) + UP * 2.9, c + at(-8, r + 0.24) + UP * 2.45, c + at(-8, r - 0.02) + UP * 2.4], 0.05, DARK, 6, 2)]
    put(metal + glow, low)
    metal += legs
    # screen and name plate, built looking to -Y, then turned to the back
    sw, sh = 2.12, 1.18
    screen = [box((0, 0.1, 0), (sw + 0.3, 0.16, sh + 0.28), DARK, bevel=0.05, edge=True), make([(-sw / 2, 0, -sh / 2), (sw / 2, 0, -sh / 2), (sw / 2, 0, sh / 2), (-sw / 2, 0, sh / 2)], [(0, 1, 2, 3)], GLASS, [C["soot"], C["soot"], C["teal_deep"], C["teal_deep"]], face_out=(0, -1, 0))]
    screen += [box((0, 0.24, 0.05), (1.3, 0.16, 0.7), STEEL, bevel=0.04)] + [box((x, 0.34, 0.05), (0.08, 0.08, 0.6), DARK, bevel=0) for x in (-0.4, -0.2, 0, 0.2, 0.4)]
    for s in (-1, 1):  # shades fold over the glass for the way home
        x = s * (sw / 2 + 0.15)
        shade = [(x, -0.0, -sh / 2 - 0.08), (x + s * 0.1, -0.34, -sh / 2 + 0.12), (x + s * 0.1, -0.34, sh / 2 + 0.02), (x, -0.0, sh / 2 + 0.1)]
        screen += [cloth([[shade[0], shade[3]], [shade[1], shade[2]]], 0.045, BONE, lambda t, q: worn(BONE) if t > 0.5 else BONE)]
        screen += [rod((x, -0.0, q - 0.13), (x, -0.0, q + 0.13), 0.05, DARK, 6) for q in (-0.38, 0.38)]
    screen.append(cloth([[(-sw / 2 - 0.1, 0.0, sh / 2 + 0.14), (sw / 2 + 0.1, 0.0, sh / 2 + 0.14)], [(-sw / 2 - 0.16, -0.36, sh / 2 + 0.1), (sw / 2 + 0.16, -0.36, sh / 2 + 0.1)]], 0.045, PAINT, lambda t, q: worn(PAINT) if t > 0.5 else PAINT))
    at_screen = V((0, 1.1, 2.86))
    metal += put(screen, at_screen, yaw=180, pitch=-COUNTER_TILT)
    sign = [box((0, 0.06, 0), (2.72, 0.1, 0.82), DARK, bevel=0.03), panel([(-1.3, 0.0, -0.35), (1.3, 0.0, -0.35), (1.3, 0.0, 0.35), (-1.3, 0.0, 0.35)], BONE, 0.03, 0, 0.01, 0.04, out=(0, -1, 0))]
    at_sign = V((0, 1.36, 1.78))
    metal += put(sign, at_sign, yaw=180, pitch=-PLATE_TILT)
    for s in (-1, 1):
        metal += [beam((s * 0.9, 1.02, 2.5), (s * 0.9, 1.26, 1.7), 0.1, STEEL, bevel=0), beam((s * 0.28, c.y + 0.3, 1.58), (s * 0.55, 0.9, 2.5), 0.12, DARK, bevel=0)]
    metal += [beam((-0.95, 1.0, 2.42), (0.95, 1.0, 2.42), 0.13, DARK, bevel=0), rod((-0.3, c.y + r - 0.1, 2.72), (-0.3, 0.9, 2.78), 0.09, DARK, 6), rod((0.3, c.y + r - 0.1, 2.72), (0.3, 0.9, 2.78), 0.09, DARK, 6)]
    # battery on the ground between two legs
    b = V((0.96, -0.86, 0))
    pack = [box((0, 0, 0.37), (0.86, 0.58, 0.6), C["olive"], bevel=0.05, edge=True), box((0, 0, 0.72), (0.9, 0.62, 0.14), DARK, bevel=0.03), box((0, -0.3, 0.42), (0.36, 0.04, 0.2), DARK, bevel=0), tube([(-0.26, 0, 0.78), (-0.24, 0, 0.94), (0.24, 0, 0.94), (0.26, 0, 0.78)], 0.045, STEEL, 5, 2), *sunk(0, 0, 0.8, 0.52, top=0.12)]
    metal += put(pack, b, yaw=38)
    metal += [tube([b + V((-0.3, 0.22, 0.5)), b + V((-0.52, 0.42, 0.16)), b + V((-0.75, 0.42, 0.22)), c + V((0.08, -0.05, 0.75))], 0.055, RUBBER, 6, 4)]
    glow += mat(GLOW, put(box((0, -0.33, 0.44), (0.1, 0.03, 0.08), C["glow"], bevel=0), b, yaw=38))
    for a, z_, q in ((232, 2.24, 0.1), (222, 2.3, 0.05), (318, 2.28, 0.08), (20, 2.62, 0.07)):
        metal += put(o.chip((0, 0, 0), q, int(a), "steel"), c + at(a, r - 0.005) + UP * z_, yaw=a + 90)
    for s, q in ((-1, 0.07), (1, 0.05)):
        metal += put(o.chip((s * 1.16, -0.045, 0.3 * s), q, 5 + s, "metal"), at_sign, yaw=180, pitch=-PLATE_TILT)
    dust(metal, 0, 0.9)
    given("spot_counter", {"screen": {**anchor(at_screen, (0, 1, 0)), "tilt": COUNTER_TILT, "width": sw, "height": sh}, "name": {**anchor(at_sign + V((0, math.cos(math.radians(PLATE_TILT)), math.sin(math.radians(PLATE_TILT)))) * 0.035, (0, 1, 0)), "tilt": PLATE_TILT, "width": 2.6, "height": 0.7},
          "reader": anchor((0, 3.2, 0), (0, -1, 0)), "lens": anchor((0, c.y - r - 0.5, z - 0.2), (0, -1, 0)), "lamp": anchor(lamp + UP * 0.05)},
          [collider((0, -0.1, 1.2), (2.2, 2.0, 2.4)), collider((0, 0.1, 3.0), (2.4, 2.4, 1.3))], "Lens looks to -Z at the animals. The player stands at +Z. tilt = degrees the face looks up.")
    return o.done(metal + glow, reach=0.55, shade=0.5, ground=0.05)


# ---------------------------------------------------------------- 2 power house below the signal tower

def stake_post(x, y, high, rng, lean=3):
    """Thin iron stake with two eyes."""
    top = V((x + rng.uniform(-1, 1) * lean * 0.02 * high, y + rng.uniform(-1, 1) * lean * 0.02 * high, high))
    foot = V((x, y, -0.8))
    parts = [rod(foot, top, 0.085, STEEL, 6), rod(top - UP * 0.42, top, 0.1, PAINT, 6), rod(V((x, y, -0.1)), V((x, y, 0.1)), 0.2, DARK, 7)]
    line = lambda z: V((x, y, 0)).lerp(top, z / high) + UP * 0
    for z in (high - 0.6, high * 0.48):
        q = line(z)
        parts.append(lathe([(0.1, q.z - 0.06), (0.16, q.z), (0.1, q.z + 0.06)], DARK, 7))
        put(parts[-1:], (q.x, q.y, 0))
    return parts, [line(high - 0.6), line(high * 0.48)]


def oil_drum(color, rng, r=0.82, h=2.5, seed=0):
    """Steel drum with two rolling hoops, rims, and a lid with two bungs."""
    edge, low = worn(color), mix(color, C["soot"], 0.25)
    rows = [(r * 0.9, 0.06, low), (r * 1.03, 0.0, low), (r * 1.03, 0.08, edge), (r, 0.12, color), (r, h * 0.33, color), (r * 1.05, h * 0.36, edge), (r, h * 0.39, color), (r, h * 0.63, color), (r * 1.05, h * 0.66, edge), (r, h * 0.69, color), (r, h - 0.1, color), (r * 1.03, h - 0.07, edge), (r * 1.03, h, edge), (r * 0.95, h, edge), (r * 0.94, h - 0.07, low), (0, h - 0.07, color)]
    ob = lathe([(a, z) for a, z, _ in rows], color, 12, [q for *_, q in rows])
    recolor(ob, lambda p, c: mix(c, C["rust"], 0.55 * max(0, min(1, noise.noise(p * 1.6 + V((seed, 0, 0))) * 2.2 - 0.15 + (0.35 if p.z < 0.3 else 0)))))
    return [ob] + [rod((math.cos(a) * r * q, math.sin(a) * r * q, h - 0.08), (math.cos(a) * r * q, math.sin(a) * r * q, h + 0.03), w, STEEL, 6) for a, q, w in ((0.6, 0.66, 0.13), (3.5, 0.7, 0.07))]


def tower_power():
    """The signal tower eats power: a generator in a pan that catches its oil, a cabinet with batteries that is being checked, fuel for a week on a pallet,
    one duct to the tower. Ropes keep people away from the hot and the live side."""
    rng = random.Random(21)
    metal, wood, glow = [], [], []
    gx, gy = 0.25, 0.15
    # pan
    pan = [slab([(-2.55, -1.45), (2.55, -1.45), (2.55, 1.45), (-2.55, 1.45)], -0.7, 0.82, mix(DARK, C["soot"], 0.35), 0.04, 0.2)]
    for s in (-1, 1):
        pan += [box((0, s * 1.48, 0.0), (5.3, 0.14, 0.86), STEEL, bevel=0.03), box((s * 2.58, 0, 0.0), (0.14, 3.0, 0.86), STEEL, bevel=0.03)]
    pan += [put(disc(0.62, C["soot"], 11, (0, 0, 1), 0.2, 3), pitch=-90)[0], put(disc(0.3, C["soot"], 9, (0, 0, 1), 0.25, 5), pitch=-90)[0]]
    put(pan[-2:-1], (1.2, -0.95, 0.135))
    put(pan[-1:], (-0.1, -1.15, 0.137))
    # set: skid, engine housing with folded shoulders, alternator, radiator
    gen = [box((0, s * 0.72, 0.36), (4.5, 0.26, 0.4), DARK, bevel=0.04, edge=True) for s in (-1, 1)] + [box((x, 0, 0.42), (0.26, 1.7, 0.24), DARK, bevel=0) for x in (-1.9, 0.2, 1.9)]
    body = [(-0.92, 0.72), (-0.92, 2.1), (-0.62, 2.62), (0.62, 2.62), (0.92, 2.1), (0.92, 0.72)]
    gen += hull(body, (-2.1, -0.75, 0.75), BONE, rng, colors={(0, 0): STEEL, (0, 2): mix(BONE, STEEL, 0.4), (1, 1): PAINT, (1, 2): PAINT, (1, 3): PAINT}, skip=((1, 0),), ends=(DARK, BONE))
    for x in (-2.1, -0.75, 0.75):
        gen.append(o.hoop(body, x, 0.16, 0.13, DARK))
    gen += put(o.louvre(0.95, 0.95, 5, STEEL), (-1.43, -1.06, 1.45))
    gen += put(o.louvre(1.4, 1.35, 7, STEEL), (-2.24, 0, 1.6), yaw=-90)
    # open bay: the engine behind it
    gen += [make([(-0.66, -0.94, 0.8), (0.66, -0.94, 0.8), (0.66, -0.94, 2.02), (-0.66, -0.94, 2.02)], [(0, 1, 2, 3)], C["soot"], face_out=(0, -1, 0)), box((0, -0.98, 1.08), (1.2, 0.12, 0.42), STEEL, bevel=0.03)]
    for i in range(3):
        gen += put([lathe([(0.15, 0), (0.15, 0.1), (0.1, 0.12), (0.1, 0.26)], STEEL, 7)], (-0.4 + 0.4 * i, -0.98, 1.68), pitch=90) + [tube([(-0.4 + 0.4 * i, -1.2, 1.68), (-0.4 + 0.4 * i, -1.26, 1.5), (-0.4 + 0.4 * i, -1.04, 1.22)], 0.045, C["rust"], 5, 2)]
    gen += put([lathe([(0.8, 0), (0.86, 0.06), (0.86, 0.3), (0.78, 0.36), (0.78, 0.9), (0.86, 0.96), (0.86, 1.14), (0.7, 1.24), (0.3, 1.28), (0.3, 1.4), (0, 1.4)], STEEL, 14, [DARK, worn(DARK), DARK, STEEL, STEEL, DARK, worn(DARK), DARK, DARK, DARK, DARK])], (0.78, 0, 1.5), pitch=90, yaw=90)
    gen += [put(box((0, -0.79, 0), (0.07, 0.07, 0.5), DARK, bevel=0), (1.43, 0, 1.5), pitch=a)[0] for a in range(0, 360, 40)]
    gen += [box((1.4, 0, 0.66), (0.9, 1.3, 0.3), DARK, bevel=0.04)]
    # control box on the alternator, looks to the front
    gen += [box((1.45, -0.35, 2.62), (1.15, 0.75, 0.85), DARK, bevel=0.06, edge=True), panel([(0.98, -0.73, 2.27), (1.92, -0.73, 2.27), (1.92, -0.73, 2.97), (0.98, -0.73, 2.97)], BONE, 0.03, 0, 0.01, 0.04, out=(0, -1, 0))]
    gen += [put(lathe([(0.13, 0), (0.15, 0.03), (0.15, 0.06), (0.12, 0.07), (0, 0.06)], DARK, 9, [DARK, DARK, DARK, PAPER, PAPER]), (1.2 + 0.32 * i, -0.76, 2.76), pitch=90)[0] for i in range(2)] + [box((1.76, -0.79, 2.48), (0.16, 0.08, 0.2), PAINT, bevel=0), box((1.3, -0.78, 2.45), (0.3, 0.05, 0.08), DARK, bevel=0)]
    # exhaust: manifold, silencer on brackets, pipe with a flap
    hot = [lathe([(0, -0.95), (0.2, -0.95), (0.36, -0.8), (0.36, 0.8), (0.2, 0.95), (0, 0.95)], mix(STEEL, C["rust"], 0.55), 11, [C["rust"], C["rust"], STEEL, C["rust"], C["rust"], C["rust"]])]
    put(hot, (-0.55, 0.15, 3.16), pitch=90, yaw=90)
    pipe = V((-1.85, 0.15, 5.25))
    hot += [k.tube([(-1.4, 0.15, 3.16, 0.15), (-1.72, 0.15, 3.18, 0.15), (-1.85, 0.15, 3.4, 0.15), (-1.85, 0.15, 4.2, 0.14), (*pipe, 0.14)], mix(DARK, C["rust"], 0.5), sides=8, steps=3), lathe([(0.16, 4.1), (0.26, 4.1), (0.26, 5.0), (0.16, 5.0)], STEEL, 9)]
    put(hot[-1:], (pipe.x, pipe.y, -0.55))
    hot += put([lathe([(0.22, -0.02), (0.22, 0.04), (0, 0.07)], C["rust"], 9), box((-0.24, 0, 0.0), (0.16, 0.12, 0.1), DARK, bevel=0)], pipe + V((0.02, 0, 0.16)), roll=-32)
    hot += [box((x, 0.15, 2.85), (0.1, 0.5, 0.5), DARK, bevel=0) for x in (-1.1, 0.0)] + [rod((0.35, 0.15, 3.16), (0.48, 0.15, 2.6), 0.13, C["rust"], 7)]
    recolor(hot, lambda p, c: mix(c, C["soot"], 0.55 * max(0, min(1, (p.z - 4.3) / 0.9))))
    gen += hot + [rod((-1.95, s * 0.5, 2.68), (-1.95, s * 0.5, 2.95), 0.05, DARK, 5) for s in (-1,)]
    metal += pan + gen
    put(metal, (gx, gy, 0))
    # battery cabinet, left door shut, right door open
    w, d, h, wall = 2.35, 1.5, 4.7, 0.12
    cab = [box((0, 0, 0.0), (w + 0.15, d + 0.15, 0.6), DARK, bevel=0.04), *sunk(0, 0, w, d)]
    cab += [box((s * (w / 2 - wall / 2), 0, h / 2 + 0.3), (wall, d, h), BONE, bevel=0.03) for s in (-1, 1)] + [box((0, d / 2 - wall / 2, h / 2 + 0.3), (w - 0.1, wall, h), BONE, bevel=0), box((0, -0.06, h + 0.36), (w + 0.35, d + 0.45, 0.16), STEEL, (4, 0, 0), bevel=0.04, edge=True), box((0, 0.06, 0.36), (w - 0.1, d - 0.15, 0.1), DARK, bevel=0), box((0, 0.1, h * 0.5 + 0.3), (wall * 0.7, d - 0.3, h - 0.1), DARK, bevel=0)]
    cab += [make([(-w / 2 + wall, d / 2 - wall - 0.01, 0.35), (w / 2 - wall, d / 2 - wall - 0.01, 0.35), (w / 2 - wall, d / 2 - wall - 0.01, h + 0.25), (-w / 2 + wall, d / 2 - wall - 0.01, h + 0.25)], [(0, 1, 2, 3)], mix(DARK, C["teal_deep"], 0.4), face_out=(0, -1, 0))]
    half = w / 2 - wall
    for i, z in enumerate((0.45, 1.55, 2.65)):
        cab.append(box((half / 2 + 0.02, 0.08, z), (half, d - 0.3, 0.07), STEEL, bevel=0))
        for j in range(2):
            x = half * (0.27 + 0.5 * j) + 0.02
            c = C["olive"] if (i, j) != (1, 1) else PAINT
            cab += [box((x, 0.02, z + 0.38), (half * 0.42, d - 0.5, 0.66), c, bevel=0.04), rod((x - 0.1, -0.35, z + 0.7), (x - 0.1, -0.35, z + 0.8), 0.05, STEEL, 5), rod((x + 0.1, -0.35, z + 0.7), (x + 0.1, -0.35, z + 0.8), 0.05, PAINT, 5)]
        cab.append(tube([(half * 0.27 + 0.12, -0.35, z + 0.78), (half * 0.52, -0.42, z + 0.92), (half * 0.77 - 0.08, -0.35, z + 0.78)], 0.035, RUBBER, 4, 2))
    cab += [box((half / 2 + 0.02, -0.1, 4.25), (half - 0.06, 0.9, 0.95), DARK, bevel=0.03)] + [box((0.24 + 0.2 * i, -0.58, 4.4), (0.12, 0.08, 0.26), (PAINT if i == 2 else BONE), bevel=0) for i in range(4)]
    glow += mat(GLOW, [put(make([(-0.06, 0, -0.06), (0.06, 0, -0.06), (0.06, 0, 0.06), (-0.06, 0, 0.06)], [(0, 1, 2, 3)], C["lamp"] if i == 2 else C["glow"], face_out=(0, -1, 0)), (0.24 + 0.2 * i, -0.56, 4.05))[0] for i in range(4)])

    def door(mirror):
        x = mirror * (w / 4)
        out = [box((x, 0, 0), (w / 2 - 0.03, 0.1, h - 0.14), BONE, bevel=0.03, edge=True), box((mirror * (w / 2 - 0.2), -0.09, 0.1), (0.1, 0.1, 0.55), DARK, bevel=0)]
        out += put(o.louvre(0.6, 0.45, 4, STEEL), (x, -0.1, -1.6)) + [rod((0, -0.04, z - 0.18), (0, -0.04, z + 0.18), 0.07, DARK, 6) for z in (-1.7, 0, 1.7)]
        if mirror > 0:  # bolt of lightning is not needed: an orange field marks what is live
            out += [panel([(0.3, -0.05, 0.9), (0.85, -0.05, 0.9), (0.85, -0.05, 1.5), (0.3, -0.05, 1.5)], PAINT, 0.02, 0, 0.005, 0.05, out=(0, -1, 0))]
        return out
    cab += put(door(1), (-w / 2, -d / 2 - 0.05, h / 2 + 0.34))
    opened = door(-1)
    opened += [box((-0.58, 0.07, 0.6), (0.7, 0.05, 0.9), PAPER, (0, 2, 0), bevel=0)]  # list of readings inside the door
    cab += put(opened, (w / 2, -d / 2 - 0.05, h / 2 + 0.34), yaw=93)
    for i, (x, z, s) in enumerate(((-0.95, 0.75, 0.14), (-0.3, 2.3, 0.09), (-1.0, 4.4, 0.1))):
        cab += o.chip((x, -d / 2 - 0.165, z), s, i, "rust")
    cx, cy = 4.0, 1.05
    metal += put(cab, (cx, cy, 0))
    put(glow, (cx, cy, 0))
    # duct: cabinet, generator, tower; one lid is off
    duct = [box((2.55, 2.55, -0.18), (5.9, 0.62, 0.9), DARK, bevel=0)]
    for i in range(5):
        x = 0.25 + 1.16 * i
        if i == 2:
            duct += [tube([(x - 0.62, 2.55 + q, 0.29), (x, 2.55 + q * 0.7, 0.33), (x + 0.62, 2.55 + q, 0.29)], 0.08, c, 5, 2) for q, c in ((-0.17, RUBBER), (0.03, PAINT), (0.2, RUBBER))]
        else:
            duct.append(box((x, 2.55, 0.33), (1.12, 0.8, 0.14), tint(STEEL, rng, 0.08), bevel=0.04, edge=True))
    duct += [put(box((0, 0, 0), (1.12, 0.8, 0.1), STEEL, bevel=0.03, edge=True), (2.45, 3.02, 0.36), pitch=72)[0], tube([(cx - 0.5, cy + 0.72, 1.0), (cx - 0.5, 2.2, 0.95), (cx - 0.5, 2.5, 0.4)], 0.1, RUBBER, 6, 3), tube([(1.45 + gx, gy + 0.2, 2.9), (1.5 + gx, 1.35, 2.75), (1.5 + gx, 2.0, 1.2), (1.5, 2.45, 0.35)], 0.1, RUBBER, 6, 3)]
    metal += duct
    # two drums on a pallet, hand pump and hose to the set
    px, py = -3.95, 1.0
    for i in range(5):
        wood.append(box((0, -1.55 + 0.775 * i, 0.5), (2.05, 0.62, 0.13), tint(C["wood"], rng, 0.12), (0, 0, rng.uniform(-1.5, 1.5)), bevel=0.02, crook=0.05, seed=i))
    wood += [box((x, 0, -0.1), (0.26, 3.5, 1.05), tint(C["bark"], rng, 0.1), bevel=0) for x in (-0.85, 0, 0.85)]
    put(wood, (px, py, 0), yaw=3)
    metal += put(oil_drum(C["teal"], rng, seed=1), (px + 0.02, py - 0.86, 0.56), yaw=40) + put(oil_drum(C["teal"], rng, seed=7), (px - 0.03, py + 0.88, 0.56), yaw=160)
    q = V((px + 0.4, py - 0.5, 3.05))
    metal += [rod(q - UP * 0.2, q + UP * 0.7, 0.1, STEEL, 7), lathe([(0.16, 0), (0.2, 0.05), (0.2, 0.34), (0.1, 0.42)], PAINT, 8), rod(q + UP * 0.9, q + V((-0.15, -0.75, 1.25)), 0.05, DARK, 5), rod(q + UP * 0.6, q + UP * 0.95, 0.06, DARK, 5)]
    put(metal[-3:-2], q + UP * 0.45)
    metal.append(tube([q + V((0.12, 0, 0.6)), q + V((0.5, -0.1, 0.55)), q + V((0.75, -0.3, -0.6)), (-2.35, 0.1, 1.2), (-2.05, 0.35, 0.75), (-1.6, 0.4, 0.75)], 0.07, RUBBER, 6, 4))
    # rope on the hot side and in front
    spots = [(-5.2, 3.1), (-5.25, -0.1), (-5.15, -3.15), (-2.3, -3.2), (0.75, -3.1)]
    eyes = []
    for x, y in spots:
        a, b = stake_post(x, y, 3.0, rng)
        metal += a
        eyes.append(b)
    ropes = [hang(a[j], b[j], 0.16 + 0.05 * j, 0.05, C["rope"], 5, 5) for a, b in zip(eyes, eyes[1:]) for j in (0, 1)]
    rag = []  # three strips of cloth, so that one sees the rope
    for (a, b), t in zip(((eyes[2][0], eyes[3][0]), (eyes[3][0], eyes[4][0]), (eyes[1][0], eyes[2][0])), (0.42, 0.6, 0.5)):
        q, along_ = a.lerp(b, t) - UP * 0.15, (b - a).normalized()
        rag.append(cloth([[q + along_ * (0.13 * u * (1 - 0.14 * v)) + V((0.03, -0.03, 0)) * math.sin(v * 1.6 + u) - UP * (0.2 * v + (0.06 * u if v == 3 else 0)) + UP * 0.05 for v in range(4)] for u in (-1, 1)], 0.03, PAINT, lambda t_, q_: mix(PAINT, C["earth"], 0.35 * q_)))
    wood += ropes + rag
    dust(metal, 0, 1.4)
    given("tower_power", {"exhaust": anchor(pipe + V((gx, gy, 0.25))), "duct": anchor((5.5, 2.55, 0.2), (1, 0, 0)), "cabinet": anchor((cx, -1.6, 0), (0, 1, 0)), "lamps": anchor((cx + 0.55, cy - 0.7, 4.05), (0, -1, 0)), "hum": anchor((gx, gy, 1.6))},
          [collider((gx, gy, 1.5), (4.9, 2.4, 3.0)), collider((gx, gy, 0.1), (5.3, 3.1, 0.7), walk=True), collider((cx, cy, 2.5), (2.5, 1.7, 5.1)), collider((cx + 1.2, cy - 1.4, 2.6), (0.3, 1.2, 4.6)), collider((px, py, 1.6), (2.1, 3.6, 3.1)), collider((2.55, 2.55, 0.1), (5.9, 0.8, 0.7), walk=True),
           collider((-5.3, 0, 1.5), (0.3, 6.3, 3.0)), collider((-2.25, -3.15, 1.5), (6.1, 0.3, 3.0))], "Front with the cabinet looks to -Z. The duct leaves to -X (Roblox), turn or mirror the place so that it points to the tower.")
    return o.done(mat(METAL, metal) + mat(WOOD, wood) + glow, reach=0.9, shade=0.5, ground=0.05)


# ---------------------------------------------------------------- 3 biologist at the pond

def folding_table(wide, deep, high, color, rng):
    """Two boards on crossed legs. Returns metal, wood."""
    wood = [box((s * wide / 4, 0, high - 0.08), (wide / 2 - 0.02, deep, 0.13), tint(color, rng, 0.06), bevel=0.03, edge=True) for s in (-1, 1)]
    metal = []
    for s in (-1, 1):
        x = s * (wide / 2 - 0.35)
        metal += [rod((x, -deep / 2 + 0.1, -0.65), (x, deep / 2 - 0.15, high - 0.15), 0.07, STEEL, 6), rod((x - s * 0.14, deep / 2 - 0.1, -0.65), (x - s * 0.14, -deep / 2 + 0.15, high - 0.15), 0.07, DARK, 6), rod((x + 0.03, 0, high / 2 - 0.36), (x - s * 0.18, 0, high / 2 - 0.36), 0.1, DARK, 6)]
    metal += [rod((-wide / 2 + 0.35, deep / 2 - 0.35, 0.35), (wide / 2 - 0.35, deep / 2 - 0.35, 0.35), 0.05, DARK, 5), box((0, -deep / 2 + 0.03, high - 0.2), (wide - 0.1, 0.08, 0.14), DARK, bevel=0), box((0, deep / 2 - 0.03, high - 0.2), (wide - 0.1, 0.08, 0.14), DARK, bevel=0)]
    return metal, wood


def microscope():
    """Looks to -Y with its eyepiece; 1.3 high."""
    out = [box((0, 0.05, 0.06), (0.62, 0.85, 0.12), DARK, bevel=0.03), box((0, 0.36, 0.42), (0.2, 0.22, 0.7), BONE, (-8, 0, 0), bevel=0.03)]
    out += [tube([(0, 0.4, 0.68), (0, 0.38, 0.98), (0, 0.2, 1.12), (0, 0.02, 1.02)], 0.09, BONE, 7, 3), box((0, 0.0, 0.46), (0.5, 0.5, 0.06), DARK, bevel=0), box((0, -0.02, 0.5), (0.2, 0.42, 0.02), mix(C["glow"], PAPER, 0.5), bevel=0)]
    barrel = [lathe([(0.05, -0.36), (0.07, -0.34), (0.07, -0.2), (0.12, -0.18), (0.12, 0.0), (0.15, 0.02), (0.15, 0.1), (0.1, 0.12), (0.1, 0.42), (0.13, 0.44), (0.13, 0.56), (0.08, 0.58), (0, 0.56)], BONE, 9, [DARK, DARK, DARK, STEEL, STEEL, worn(DARK), DARK, BONE, BONE, DARK, DARK, DARK, C["soot"]])]
    out += put(barrel, (0, -0.04, 0.92), pitch=18)
    out += [rod((-0.2, 0.36, 0.56), (0.2, 0.36, 0.56), 0.1, DARK, 8), lathe([(0.1, 0.13), (0.1, 0.17), (0, 0.17)], PAPER, 8)]
    return out


def bottle(r, h, color, cap, fill=0.75):
    glass = mix(rgb(170, 192, 186), color, 0.25)
    return [lathe([(r * 0.9, 0), (r, h * 0.06), (r, h * fill), (r, h * fill + 0.01), (r, h * 0.8), (r * 0.45, h * 0.9), (r * 0.45, h * 0.94)], color, 8, [mix(color, C["soot"], 0.3), color, worn(color), glass, glass, glass, glass]), lathe([(r * 0.6, h * 0.92), (r * 0.6, h * 1.08), (0, h * 1.1)], cap, 7)]


def pond_lab():
    """A biologist takes water and small animals from the pond and looks at them here. Right now nobody sits there: the stool is pushed back."""
    rng = random.Random(33)
    metal, wood, soft = [], [], []
    tx, ty, h = 0.7, 0.35, 2.75
    a, b = folding_table(4.6, 2.0, h, mix(BONE, C["canvas"], 0.35), rng)
    # rack: five bottles of water, from clear to green, one is out of its hole beside the microscope
    rack = [box((0, 0, z), (2.1, 0.55, 0.07), C["wood"], bevel=0) for z in (0.1, 0.55)] + [box((s * 1.02, 0, 0.38), (0.08, 0.55, 0.76), C["bark"], bevel=0) for s in (-1, 1)]
    water = [rgb(120, 156, 160), rgb(104, 150, 142), rgb(98, 136, 104), rgb(96, 120, 66), rgb(104, 100, 52)]
    for i in range(5):
        p = (-0.8 + 0.4 * i, 0, 0.13)
        if i == 3:
            continue
        a += put(put(bottle(0.155, 0.95, water[i], (PAINT, BONE, DARK, BONE, PAINT)[i], 0.72), p), (-1.15, 0.45, h), yaw=3)
    b += put(rack, (-1.15, 0.45, h), yaw=3)
    a += put(bottle(0.155, 0.95, water[3], BONE, 0.5), (1.72, -0.15, h)) + put(microscope(), (0.95, 0.05, h), yaw=-6)
    # tray with pond weed, notebook with pen
    a += put([lathe([(0.5, 0), (0.56, 0.03), (0.6, 0.16), (0.54, 0.14), (0.5, 0.07), (0, 0.07)], PAPER, 12, [PAPER, PAPER, worn(PAPER), PAPER, water[1], water[1]])], (-0.25, -0.35, h))
    weed = [k.leaf([(-0.25 + 0.3 * math.cos(q), -0.35 + 0.3 * math.sin(q), h + 0.1), (-0.25, -0.35, h + 0.17), (-0.25 - 0.28 * math.cos(q + 0.5), -0.35 - 0.28 * math.sin(q + 0.5), h + 0.1)], 0.12, mix(C["teal"], C["olive"], 0.5), 0.015, cells=2) for q in (0.3, 1.5)]
    b += weed
    b += put([box((0, 0, 0.03), (0.75, 0.95, 0.05), DARK, bevel=0), box((-0.02, 0.0, 0.065), (0.68, 0.88, 0.03), PAPER, bevel=0), rod((0.1, -0.2, 0.1), (0.25, 0.25, 0.1), 0.025, PAINT, 5)], (-1.35, -0.45, h), yaw=14)
    for x0, z0, long in ((-0.18, 0.2, 0.4), (-0.18, 0.05, 0.3), (-0.18, -0.1, 0.44)):
        b += put([box((x0 + long / 2 - 0.1, z0, 0.085), (long, 0.025, 0.006), C["bark_dark"], bevel=0)], (-1.35, -0.45, h), yaw=14)
    metal += put(a, (tx, ty, 0), yaw=-4)
    wood += put(b, (tx, ty, 0), yaw=-4)
    # stool pushed back and turned
    a, b = stool(1.75, 1.3, mix(C["canvas"], C["rust"], 0.25))
    metal += put(a, (1.9, -2.0, 0), yaw=28)
    soft += put(b, (1.9, -2.0, 0), yaw=28)
    # parasol: pole beside the table, eight sheets with a hanging edge, one is newer
    foot, top = V((0.15, 2.05, 0)), V((0.5, 0.8, 7.6))
    way = (top - foot).normalized()
    metal += [rod(foot - way * 0.9, foot + way * 3.4, 0.13, BONE, 8), rod(foot + way * 3.2, top, 0.09, STEEL, 8), rod(foot + way * 3.15, foot + way * 3.5, 0.18, PAINT, 8), put(lathe([(0.5, -0.1), (0.5, 0.1), (0.2, 0.28), (0.18, 0.5), (0, 0.5)], DARK, 9), foot)[0], lathe([(0.1, 0), (0.07, 0.3), (0, 0.34)], PAINT, 6)]
    turn = way.to_track_quat("Z", "Y").to_matrix().to_4x4()
    metal[-1].data.transform(Matrix.Translation(top) @ turn)
    n, reach = 8, 2.65
    for i in range(n):
        q0, q1 = i / n * TAU, (i + 1) / n * TAU
        color = (C["canvas"], mix(C["canvas"], PAPER, 0.5))[i % 2] if i != 5 else C["olive"]
        rows = []
        for t, z in ((0.02, 0.0), (0.35, -0.3), (0.7, -0.68), (1.0, -1.08), (1.02, -1.42)):
            row = []
            for u in range(4):
                q = q0 + (q1 - q0) * u / 3
                mid = math.sin(u / 3 * math.pi)
                r = reach * t * (math.cos(math.pi / n) / math.cos(q - (q0 + q1) / 2))
                row.append((math.cos(q) * r, math.sin(q) * r, z - 0.1 * mid * t + (0.1 * mid if t > 1.01 else 0)))
            rows.append(row)
        sheet = cloth(rows, 0.05, color, lambda t, s, c=color: mix(c, C["earth"], 0.35 if t > 0.95 else 0.05 + 0.18 * t * (1 if s in (0, 1) else 0)))
        sheet.data.transform(Matrix.Translation(top) @ turn)
        soft.append(sheet)
        rib = [rod((0, 0, -0.08), (math.cos(q0) * reach, math.sin(q0) * reach, -1.16), 0.035, DARK, 4), rod((0, 0, -1.7), (math.cos(q0) * reach * 0.55, math.sin(q0) * reach * 0.55, -0.66), 0.03, DARK, 4)]
        for ob in rib:
            ob.data.transform(Matrix.Translation(top) @ turn)
        metal += rib
    # waders dry on a post: soles up, so that the water runs out, the braces dangle
    wx, wy = -3.05, 1.5
    wood += [timber((0, 0, -0.9), (0.08, 0, 6.3), 0.17, 0.13, C["bark"], 6, 0.08, 2), timber((-1.0, -0.05, 5.75), (1.0, -0.02, 5.9), 0.1, 0.08, C["bark"], 5, 0.03, 4, 2), rod((-0.45, -0.1, 5.7), (-0.5, -0.45, 5.95), 0.05, C["bark"], 5)]
    put(wood[-3:], (wx, wy, 0), yaw=12)
    skin, dark = mix(C["olive"], C["teal_deep"], 0.4), mix(C["olive"], C["soot"], 0.55)
    def suit(z):  # half width, half depth of the bib part
        t = (z - 2.9) / 2.2
        return 0.62 - 0.1 * t, 0.3 - 0.1 * t
    sides, rows = 12, []
    for z in (2.75, 3.1, 3.5, 3.9, 4.3, 4.75):
        a_, b_ = suit(z)
        rows.append([(math.cos(q / sides * TAU) * a_ * (1 + 0.06 * noise.noise(V((q, z * 2, 1)))), -0.38 + math.sin(q / sides * TAU) * b_ * (1 + 0.25 * noise.noise(V((q * 1.3, z * 1.6, 5)))), z + (0.3 * max(0, -math.sin(q / sides * TAU)) if z > 4.7 else 0)) for q in range(sides)])
    verts = [p for row in rows for p in row]
    faces = [(i * sides + q, i * sides + (q + 1) % sides, (i + 1) * sides + (q + 1) % sides, (i + 1) * sides + q) for i in range(len(rows) - 1) for q in range(sides)] + [tuple(range(sides)), tuple(range(len(verts) - sides, len(verts)))]
    suit_ = [make(verts, faces, skin, [worn(skin) if p[2] > 4.7 else skin for p in verts])]
    for s in (-1, 1):
        suit_.append(k.tube([(s * 0.3, -0.38, 3.05, 0.34), (s * 0.34, -0.4, 2.4, 0.3), (s * 0.36, -0.36, 1.7, 0.24), (s * 0.37, -0.42, 1.1, 0.23), (s * 0.38, -0.42, 0.62, 0.22)], skin, sides=9, steps=2))
        suit_.append(k.tube([(s * 0.38, -0.42, 1.2, 0.27), (s * 0.38, -0.42, 0.75, 0.25), (s * 0.39, -0.46, 0.5, 0.25), (s * 0.41, -0.72, 0.42, 0.21), (s * 0.42, -0.95, 0.4, 0.15)], dark, sides=8, steps=2, flat=0.85))
        suit_.append(rope([(s * 0.34, -0.58, 4.85), (s * 0.4, -0.62, 5.5), (s * 0.33, -0.5, 5.95 + 0.12 * s), (s * 0.22, -0.3, 5.5), (s * 0.28, -0.2, 4.75)], 0.055, PAINT, 4, 2))
    suit_ += [box((0, -0.66, 4.2), (0.62, 0.06, 0.5), mix(skin, C["canvas"], 0.25), (-4, 0, 0), bevel=0)]
    for ob in suit_:  # drawn standing, hung by the boots
        for v in ob.data.vertices:
            v.co.z = 6.55 - v.co.z
        ob.data.flip_normals()
    metal += put([tube([(s * 0.39, -0.1, 5.8), (s * 0.39, -0.3, 6.02), (s * 0.39, -0.58, 5.98), (s * 0.39, -0.66, 5.82)], 0.04, STEEL, 5, 2) for s in (-1, 1)], (wx, wy, 0), yaw=12)
    soft += put(suit_, (wx, wy, 0), yaw=12)
    # landing net: hoop on the ground, the handle leans against the cross bar
    low, top = V((-3.72, -0.75, 0.02)), V((-3.82, 1.33, 6.35))
    d = (top - low).normalized()
    c0 = low + d * 0.8
    wood.append(rod(c0 + d * 0.78, top, 0.075, C["wood"], 7))
    metal += [rod(top - d * 0.7, top, 0.1, RUBBER, 7), rod(c0 + d * 0.66, c0 + d * 1.0, 0.11, DARK, 7)]
    side = V((1, 0, 0))
    ring = [c0 - d * 0.78 * math.cos(q / 12 * TAU) + side * 0.66 * math.sin(q / 12 * TAU) for q in range(13)]
    metal.append(rope(ring, 0.06, STEEL, 5, 1))
    bag = []
    for t, back_, sx in ((0, 0, 0.98), (1, 0.42, 0.9), (2, 0.8, 0.72), (3, 1.05, 0.4)):  # falls through the hoop to the back
        row = []
        for p in ring[:-1]:
            q = c0.lerp(p, sx) + V((0, back_, -0.17 * t))
            row.append(V((q.x, q.y, max(q.z, 0.06 + 0.03 * t))))
        bag.append(row)
    for r0, r1 in zip(bag, bag[1:]):  # coarse net: cords only
        for q in range(12):
            soft += [rod(r0[q], r1[(q + 1) % 12], 0.02, C["rope"], 3), rod(r0[(q + 1) % 12], r1[q], 0.02, C["rope"], 3)]
    # case, shut, strap round it
    metal += put(o.supply_box(2.0, 1.25, 1.25, C["teal"]) + sunk(0, 0, 1.8, 1.05) + [rod((-0.35, -0.72, 0.62), (0.35, -0.72, 0.62), 0.05, DARK, 5)], (3.3, 2.1, 0), yaw=-16)
    dust(metal, 0, 1.0)
    given("pond_lab", {"seat": anchor((1.9, -2.0, 1.75), (-0.35, 1, 0)), "table": anchor((tx, ty, h), (0, -1, 0)), "microscope": anchor((tx + 0.95, ty - 0.3, h + 1.4), (0, -1, 0)), "water_side": anchor((0, 3.5, 0), (0, 1, 0))},
          [collider((tx, ty, 1.4), (4.6, 2.0, 2.8)), collider((3.3, 2.1, 0.6), (2.0, 1.3, 1.25), (0, -16, 0), walk=True), collider((wx, wy - 0.3, 3.1), (1.5, 1.0, 6.2)), collider(foot + V((0, 0, 2)), (0.5, 0.5, 4.5)), collider((1.9, -2.0, 0.85), (1.2, 1.2, 1.7), walk=True)], "The pond should lie at the back (+Z), people come from -Z.")
    return o.done(mat(METAL, metal) + mat(WOOD, wood) + mat(FABRIC, soft), reach=0.8, shade=0.48, ground=0.04)


# ---------------------------------------------------------------- 4 somebody paints the falls

def painting(w, h, mirror=False):
    """Half finished: sky, rock and water are laid in, the right side and the foot are still bare canvas with a few lines. Looks to -Y, middle at the origin."""
    X, Z = lambda u: (0.5 - u if mirror else u - 0.5) * w, lambda v: (v - 0.5) * h
    base = mix(PAPER, C["canvas"], 0.2)
    out = [box((0, 0.06, 0), (w, 0.12, h), base, bevel=0.0)]

    def patch(points, color, layer, second=None):
        """Dab with thickness: the edge is what one sees of a brush."""
        pts = [(X(u), -0.008 * layer, Z(v)) for u, v in points]
        n = len(pts)
        tones = None
        if second:
            lo, hi = min(p[1] for p in points), max(p[1] for p in points)
            tones = [mix(second, color, (v - lo) / max(hi - lo, 1e-6)) for _, v in points]
        out.append(make(pts, [tuple(range(n))], color, tones, face_out=(0, -1, 0)))

    sky, grey, deep = rgb(150, 178, 186), rgb(112, 116, 120), rgb(66, 74, 82)
    blue, foam, green = rgb(64, 132, 158), rgb(206, 224, 224), rgb(98, 116, 62)
    patch([(0.03, 0.55), (0.03, 0.97), (0.5, 0.97), (0.72, 0.95), (0.8, 0.9), (0.69, 0.84), (0.77, 0.76), (0.6, 0.62)], sky, 1, rgb(206, 200, 178))
    patch([(0.03, 0.62), (0.1, 0.72), (0.2, 0.86), (0.28, 0.8), (0.35, 0.83), (0.43, 0.7), (0.45, 0.3), (0.03, 0.28)], grey, 2, deep)
    patch([(0.2, 0.86), (0.28, 0.8), (0.35, 0.83), (0.38, 0.6), (0.3, 0.45), (0.24, 0.62)], rgb(148, 148, 144), 3, grey)
    patch([(0.03, 0.5), (0.1, 0.55), (0.14, 0.4), (0.12, 0.28), (0.03, 0.28)], deep, 3)
    patch([(0.56, 0.7), (0.63, 0.78), (0.72, 0.74), (0.8, 0.79), (0.84, 0.66), (0.78, 0.55), (0.83, 0.42), (0.7, 0.3), (0.55, 0.28)], rgb(128, 130, 130), 2, deep)
    patch([(0.63, 0.78), (0.72, 0.74), (0.71, 0.52), (0.64, 0.44)], rgb(160, 158, 150), 3, grey)
    patch([(0.425, 0.73), (0.57, 0.71), (0.585, 0.4), (0.6, 0.24), (0.4, 0.24), (0.415, 0.45)], blue, 4, mix(blue, foam, 0.5))
    patch([(0.455, 0.725), (0.49, 0.72), (0.485, 0.45), (0.46, 0.27), (0.44, 0.27), (0.45, 0.5)], foam, 5, foam)
    patch([(0.525, 0.715), (0.545, 0.713), (0.555, 0.42), (0.55, 0.28), (0.52, 0.28), (0.53, 0.5)], foam, 5, mix(blue, foam, 0.6))
    patch([(0.36, 0.25), (0.42, 0.31), (0.5, 0.28), (0.58, 0.31), (0.65, 0.25), (0.6, 0.2), (0.42, 0.19)], foam, 6, mix(blue, foam, 0.4))
    patch([(0.25, 0.17), (0.38, 0.23), (0.62, 0.22), (0.7, 0.16), (0.6, 0.1), (0.42, 0.06), (0.3, 0.08)], blue, 5, rgb(44, 92, 110))
    patch([(0.03, 0.32), (0.14, 0.34), (0.27, 0.27), (0.36, 0.2), (0.28, 0.1), (0.22, 0.04), (0.03, 0.05)], green, 6, rgb(62, 82, 52))
    patch([(0.05, 0.25), (0.13, 0.28), (0.2, 0.2), (0.11, 0.15)], rgb(138, 142, 74), 7)
    line = lambda a, b: out.append(make([(X(a[0]), -0.012, Z(a[1]) - 0.011), (X(b[0]), -0.012, Z(b[1]) - 0.011), (X(b[0]), -0.012, Z(b[1]) + 0.011), (X(a[0]), -0.012, Z(a[1]) + 0.011)], [(0, 1, 2, 3)], C["bark_dark"], face_out=(0, -1, 0)))
    ridge = [(0.84, 0.66), (0.89, 0.74), (0.93, 0.7), (0.97, 0.76)], [(0.83, 0.42), (0.9, 0.5), (0.97, 0.45)], [(0.7, 0.16), (0.8, 0.24), (0.9, 0.2), (0.97, 0.25)], [(0.72, 0.08), (0.84, 0.12), (0.95, 0.07)]
    for row in ridge:
        for a, b in zip(row, row[1:]):
            line(a, b)
    return out


def paint_place():
    """After work somebody paints the falls. The painter has just stood up: brush in the cup, box open, the right side of the picture is still empty."""
    rng = random.Random(40)
    metal, wood, soft = [], [], []
    ash = mix(C["wood"], C["canvas"], 0.35)
    # easel: two front legs, one behind, mast, ledge
    ex, ey = -0.45, 0.55
    w, h, mid = 3.0, 2.25, 3.55
    lean = -9
    easel = []
    head = V((0, 0.62, 5.5))
    for s in (-1, 1):
        easel += [beam((s * 1.35, -0.32, -0.7), (s * 0.12, 0.6, 5.45), 0.17, ash, depth=0.12, bevel=0.02), beam((s * 1.02, -0.06, 1.15), (s * 0.84, 0.06, 1.75), 0.24, ash, depth=0.2, bevel=0)]
        metal += put([rod((s * 0.94, -0.2, 1.45), (s * 0.94, 0.22, 1.45), 0.07, BRASS, 6)], (ex, ey, 0), yaw=8)
    easel += [beam((0, 1.95, -0.7), (0, 0.66, 5.4), 0.16, ash, depth=0.13, bevel=0.02), beam((0, 0.02, 1.9), (0, 0.5, 5.95), 0.2, ash, depth=0.1, bevel=0.02), beam((-0.85, 0.05, 1.65), (0.85, 0.05, 1.65), 0.16, ash, depth=0.1, bevel=0)]
    easel += [box((0, -0.16, mid - h / 2 - 0.14), (2.5, 0.42, 0.12), ash, (lean, 0, 0), bevel=0.02), box((0, -0.36, mid - h / 2 - 0.05), (2.5, 0.06, 0.14), ash, (lean, 0, 0), bevel=0), box((0, 0.3, mid + h / 2 + 0.07), (0.34, 0.4, 0.2), C["bark"], (lean, 0, 0), bevel=0.02)]
    metal += put([rod((-0.2, 0.62, 5.38), (0.2, 0.62, 5.38), 0.08, BRASS, 6), rod((0, 0.42, 4.95), (0, 0.75, 4.95), 0.06, BRASS, 6)], (ex, ey, 0), yaw=8)
    wood += put(easel, (ex, ey, 0), yaw=8)
    canvas = put(painting(w, h), (0, 0.02, mid), pitch=lean)
    soft += put(canvas, (ex, ey, 0), yaw=8)
    # wiping rag over the ledge
    soft += put([cloth([[(0.95 + 0.17 * i, -0.3 - 0.1 * (j > 1) - 0.02 * math.sin(i * 2), mid - h / 2 - 0.02 - 0.3 * max(j - 1, 0) + (0.05 if j == 1 else 0) + 0.04 * math.sin(i * 1.7 + j)) for j in range(4)] for i in range(4)], 0.04, PAPER, lambda t, q: mix(PAPER, (rgb(64, 132, 158), rgb(98, 116, 62), rgb(112, 116, 120))[int(t * 2.9)], 0.55 if 0.5 < q < 0.9 else 0.12))], (ex, ey, 0), yaw=8)
    # stool
    a, b = stool(1.7, 1.3, C["rust"])
    metal += put(a, (-0.75, -1.55, 0), yaw=-18)
    soft += put(b, (-0.75, -1.55, 0), yaw=-18)
    # paint box on three thin legs, lid open, tubes in the trays
    box_ = [box((0, 0, 0.06), (1.7, 1.15, 0.1), C["bark"], bevel=0), box((0, -0.55, 0.2), (1.7, 0.07, 0.34), ash, bevel=0), box((0, 0.55, 0.2), (1.7, 0.07, 0.34), ash, bevel=0)] + [box((x, 0, 0.2), (0.07, 1.1, 0.34), ash, bevel=0) for x in (-0.82, -0.2, 0.82)]
    box_ += [put(box((0, 0, 0.58), (1.7, 0.08, 1.16), ash, bevel=0.02), (0, 0.6, 0.36), pitch=-16)[0], put(box((0, -0.06, 0.58), (1.5, 0.04, 0.96), mix(C["bark"], ash, 0.5), bevel=0), (0, 0.6, 0.36), pitch=-16)[0]]
    dabs = [rgb(64, 132, 158), rgb(206, 224, 224), rgb(98, 116, 62), rgb(112, 116, 120), rgb(176, 96, 52), rgb(190, 156, 74)]
    for i, c in enumerate(dabs):  # dried paint on the lid, it serves as palette
        q = disc(0.1 + 0.025 * (i % 3), c, 7, wob=0.25, seed=i)
        box_ += put(put([q], (-0.52 + 0.21 * i, -0.09, 0.4 + 0.22 * (i % 2) + 0.12 * (i // 3))), (0, 0.6, 0.36), pitch=-16)
    tubes = []
    for i, c in enumerate((0, 3, 2, 4, 5)):
        t = [lathe([(0.02, 0.0), (0.075, 0.16), (0.075, 0.5), (0.05, 0.53), (0.05, 0.62), (0, 0.62)], PAPER, 7, [BONE, dabs[c], dabs[c], BONE, DARK, DARK])]
        tubes += put(t, (-0.02 + 0.17 * i, -0.32 + rng.uniform(-0.05, 0.05), 0.19), pitch=-90, yaw=rng.uniform(-9, 9))
    legs = [rod((x, y, 0.05), (x * 1.35, y * 1.45, -2.85), 0.055, ash, 6) for x, y in ((-0.7, -0.4), (0.7, -0.4), (0, 0.5))]
    place = ((1.75, -0.35, 2.1), -24)
    wood += put(box_ + legs, *place[:1], yaw=place[1])
    metal += put(tubes, *place[:1], yaw=place[1])
    cup = [lathe([(0.17, 0), (0.2, 0.05), (0.2, 0.5), (0.215, 0.52), (0.17, 0.5), (0.16, 0.36), (0, 0.36)], BONE, 10, [BONE, BONE, BONE, PAINT, BONE, rgb(84, 120, 128), rgb(84, 120, 128)]), tube([(0.19, 0, 0.42), (0.34, 0, 0.38), (0.33, 0, 0.16), (0.19, 0, 0.12)], 0.028, BONE, 4, 2)]
    metal += put(cup, (1.24, -0.2, 2.2), yaw=40)
    for i, (dx, dy) in enumerate(((0.1, 0.05), (-0.1, 0.08), (0.02, -0.1))):
        a, b = V((1.24 - dx * 0.5, -0.2 - dy * 0.5, 2.55)), V((1.24 + dx * 1.7, -0.2 + dy * 1.7, 3.3 - 0.1 * i))
        wood += [rod(a, b, 0.022, (C["bark"], PAINT, C["teal"])[i], 4), rod(b, b + (b - a).normalized() * 0.16, 0.045, C["bark_dark"], 5, 0.012)]
    # a small finished study leans on a leg of the easel
    small = put(painting(1.15, 0.9, True), (0, 0, 0.5), pitch=-20)
    soft += put(small, (-1.95, 0.35, 0), yaw=-14)
    wood += sunk(-1.95, 0.5, 0.9, 0.12, -14, C["bark"], 0.1)
    dust(metal, 0, 0.8)
    given("paint_place", {"seat": anchor((-0.75, -1.55, 1.7), (0.15, 1, 0)), "picture": anchor((ex, ey - 0.1, mid), (math.sin(math.radians(8)), -1, 0)), "view": anchor((0, 2.4, 4.0), (0, 1, 0))},
          [collider((ex, ey + 0.3, 2.8), (3.1, 1.5, 5.6), (0, 8, 0)), collider((1.75, -0.35, 1.3), (1.8, 1.3, 2.6), (0, -24, 0)), collider((-0.75, -1.55, 0.85), (1.2, 1.2, 1.7), (0, -18, 0), walk=True)], "The falls should lie at the back (+Z): who sits here looks over the picture to them.")
    return o.done(mat(METAL, metal) + mat(WOOD, wood) + mat(FABRIC, soft), reach=0.7, shade=0.45, ground=0.04)


# ---------------------------------------------------------------- 5 meteorologist with a kite

def kite_winch():
    """Hand winch on a skid, two iron weights on its windward end, the line leaves over a wheel. Beside it the case with the spare kite, rolled up."""
    rng = random.Random(51)
    metal, soft = [], []
    win = []
    axis = 1.35
    for s in (-1, 1):
        x = s * 0.98
        win += [box((x, 0.1, 0.12), (0.26, 3.9, 0.24), DARK, bevel=0.04, edge=True), box((x, 0.1, -0.3), (0.2, 3.6, 0.7), mix(DARK, C["earth"], 0.4), bevel=0)]
        side = [(-0.95, 0.22), (0.95, 0.22), (0.42, axis + 0.28), (0.2, axis + 0.42), (-0.2, axis + 0.42), (-0.42, axis + 0.28)]
        plate_ = prism(side, x - 0.05, x + 0.05, PAINT)
        win += [plate_, panel([(x + s * 0.05, *q) for q in side], PAINT, 0.03, 0, 0.01, 0.07, out=(s, 0, 0)), rod((x - s * 0.1, 0, axis), (x + s * 0.2, 0, axis), 0.2, DARK, 10)]
        win += bolts([(x + s * 0.08, y, z) for y, z in ((-0.7, 0.4), (0.7, 0.4))], (s, 0, 0), 0.08)
        # crank
        way = V((0, math.sin(0.7), math.cos(0.7))) * s
        a = V((x + s * 0.28, 0, axis))
        win += [beam(a - way * 0.14, a + way * 0.72, 0.13, STEEL, depth=0.1, bevel=0), rod(a + way * 0.66, a + way * 0.66 + V((s * 0.42, 0, 0)), 0.085, C["wood"], 8)]
    win += [rod((-0.98, y, 0.24), (0.98, y, 0.24), 0.08, STEEL, 6) for y in (-1.5, 1.7)]
    reel = [(0.3, -0.84, DARK), (0.84, -0.84, DARK), (0.9, -0.8, worn(DARK)), (0.9, -0.74, worn(DARK)), (0.84, -0.7, DARK), (0.62, -0.69, DARK)]
    line, x = mix(C["canvas"], PAPER, 0.4), -0.68
    while x < 0.66:
        reel += [(0.58 + 0.03 * math.sin(x * 7), x + 0.01, mix(line, C["bark_dark"], 0.35)), (0.65 + 0.03 * math.sin(x * 7), x + 0.065, line)]
        x += 0.13
    reel += [(0.62, 0.69, DARK), (0.84, 0.7, DARK), (0.9, 0.74, worn(DARK)), (0.9, 0.8, worn(DARK)), (0.84, 0.84, DARK), (0.3, 0.84, DARK)]
    win += put(lathe([(a, z) for a, z, _ in reel], DARK, 18, [q for *_, q in reel]), (0, 0, axis), pitch=90, yaw=90)
    # band brake with its lever
    win += [lathe([(0.89, -0.065), (0.93, -0.05), (0.93, 0.05), (0.89, 0.065)], C["rust"], 18)]
    put(win[-1:], (-0.77, 0, axis), pitch=90, yaw=90)
    win += [beam((-0.77, -0.95, axis - 0.1), (-0.77, -1.5, axis + 0.95), 0.1, STEEL, bevel=0), rod((-0.77, -1.5, axis + 0.95), (-0.77, -1.62, axis + 1.18), 0.075, PAINT, 7)]
    # boom with the wheel the line runs over
    tip = V((0, 1.75, 3.05))
    win += [beam((s * 0.9, 0.55, 0.5), tip + V((s * 0.13, 0, 0)), 0.13, DARK, depth=0.18, bevel=0) for s in (-1, 1)] + [beam((s * 0.95, 1.7, 0.25), tip + V((s * 0.13, -0.05, -0.15)), 0.1, STEEL, bevel=0) for s in (-1, 1)]
    win += [rod(tip - V((0.24, 0, 0)), tip + V((0.24, 0, 0)), 0.07, STEEL, 7), beam((-0.52, 1.02, 1.5), (0.52, 1.02, 1.5), 0.08, DARK, bevel=0)]
    win += put(lathe([(0.1, -0.08), (0.3, -0.08), (0.24, 0), (0.3, 0.08), (0.1, 0.08)], BRASS, 14, [DARK, worn(BRASS), BRASS, worn(BRASS), DARK]), tip, yaw=90, pitch=90)
    off = V((0, 1.95, 3.24))
    win += [rope([(0.15, 0.5, axis + 0.34), (0.06, 1.1, 2.3), (0, 1.52, 3.1), (0, 1.66, 3.27), (0, 1.8, 3.32), off], 0.028, line, 4, 2)]
    # weights: flat iron blocks with a hoop, on the windward ends of the skid
    for s in (-1, 1):
        iron = [box((0, 0, 0.28), (0.8, 0.95, 0.52), mix(DARK, C["rust"], 0.25), bevel=0.09, edge=True), tube([(-0.2, 0, 0.5), (-0.2, 0, 0.74), (0, 0, 0.82), (0.2, 0, 0.74), (0.2, 0, 0.5)], 0.05, STEEL, 6, 2), box((0, -0.47, 0.3), (0.4, 0.04, 0.2), PAINT, bevel=0)]
        win += put(iron, (s * 0.98, -1.38, 0.24), yaw=s * 4)
    # cups that measure the wind down here
    pole_ = V((-0.98, 1.95, 0))
    win += [rod(pole_ + UP * 0.1, pole_ + UP * 3.75, 0.055, STEEL, 6), rod(pole_ + UP * 3.7, pole_ + UP * 3.95, 0.11, DARK, 8)]
    for i in range(3):
        a = 20 + 120 * i
        cup = [lathe([(0.02, -0.13), (0.1, -0.1), (0.16, 0), (0.13, 0.0), (0.07, -0.06), (0, -0.08)], BONE, 8, [BONE, BONE, worn(BONE), DARK, DARK, DARK])]
        cup[0].data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
        win += put(cup, pole_ + at(a, 0.46, 3.88), yaw=a) + [rod(pole_ + UP * 3.88, pole_ + at(a, 0.36, 3.88), 0.025, STEEL, 4)]
    metal += put(win, (-1.55, 0.0, 0), yaw=0)
    # case: open, foam bed, rolled spare kite with its sticks, spool, tail
    w, d, h = 3.1, 1.35, 0.62
    shell_, lid = mix(C["olive"], DARK, 0.25), 104
    case = [box((0, 0, 0.1), (w, d, 0.16), shell_, bevel=0.03)] + [box((0, s * (d / 2 - 0.05), h / 2 + 0.05), (w, 0.1, h), shell_, bevel=0.02, edge=True) for s in (-1, 1)] + [box((s * (w / 2 - 0.05), 0, h / 2 + 0.05), (0.1, d - 0.1, h), shell_, bevel=0.02) for s in (-1, 1)]
    case += [box((s * (w / 2 - 0.1), t * (d / 2 - 0.1), 0.32), (0.26, 0.26, 0.6), DARK, bevel=0.03) for s in (-1, 1) for t in (-1, 1)] + [box((x, -d / 2 - 0.02, h - 0.08), (0.2, 0.08, 0.26), STEEL, bevel=0) for x in (-0.85, 0.85)]
    case += sunk(0, 0, w - 0.2, d - 0.2)
    bed = [box((0, 0, 0.3), (w - 0.2, d - 0.2, 0.24), mix(C["soot"], DARK, 0.4), bevel=0)]
    top_ = [box((0, -d / 2, 0.12), (w, d, 0.2), shell_, bevel=0.03, edge=True), box((0, -d / 2, 0.0), (w - 0.24, d - 0.24, 0.08), mix(C["soot"], DARK, 0.4), bevel=0)]
    case += bed + put(top_, (0, d / 2, h + 0.06), pitch=-lid)
    case += [rod((s * 1.3, d / 2 - 0.55, h), (s * 1.3, d / 2 + 0.16, h + 0.75), 0.03, STEEL, 4) for s in (-1, 1)]
    roll = lathe([(0, -1.15), (0.16, -1.15), (0.24, -1.1), (0.22, -0.55), (0.25, 0), (0.22, 0.5), (0.24, 1.05), (0.17, 1.12), (0, 1.1)], BONE, 9, [PAINT, PAINT, PAINT, BONE, BONE, BONE, PAINT, PAINT, PAINT])
    goods = put([roll], (-0.05, 0.22, 0.58), pitch=90, yaw=90) + [cloth([[(-0.9 + 0.45 * i, 0.02 - 0.28 * j, 0.62 - 0.1 * j + 0.06 * math.sin(i * 2 + j)) for j in range(3)] for i in range(5)], 0.05, PAINT, lambda t, q: mix(PAINT, BONE, 0.0 if t < 0.5 else 0.85))]
    goods += [lathe([(0.24, z - 0.05), (0.28, z), (0.24, z + 0.05)], C["bark_dark"], 8) for z in ()]
    for x in (-0.6, 0.55):
        goods += put(lathe([(0.24, -0.05), (0.275, 0), (0.24, 0.05)], C["bark_dark"], 9), (x, 0.22, 0.58), pitch=90, yaw=90)
    case += [rod((-1.25, -0.42 + 0.09 * i, 0.48), (0.55 + 0.1 * i, -0.45 + 0.09 * i, 0.48), 0.035, STEEL, 5) for i in range(3)]
    case += put([lathe([(0.1, 0), (0.26, 0), (0.26, 0.06), (0.17, 0.08), (0.17, 0.26), (0.26, 0.28), (0.26, 0.34), (0.1, 0.34)], DARK, 11, [DARK, DARK, PAINT, line, line, PAINT, DARK, DARK])], (1.1, -0.28, 0.42))
    spot_ = ((1.85, -0.55, 0), -9)
    metal += put(case, spot_[0], yaw=spot_[1])
    soft += put(goods, spot_[0], yaw=spot_[1])
    # tail of the spare kite hangs over the edge
    soft += put([cloth([[(-1.0 + 0.16 * i, -0.3 - 0.13 * j if j < 3 else -0.74 - 0.02 * (j - 3), 0.56 + 0.1 * (j == 2) - 0.02 * j if j < 3 else 0.62 - 0.17 * (j - 2)) for j in range(6)] for i in range(2)], 0.035, PAINT)], spot_[0], yaw=spot_[1])
    dust(metal, 0, 0.9)
    line_at = V((-1.55, 0, 0)) + off
    given("kite_winch", {"line": anchor(line_at, (0, 1, 0)), "crank": anchor((-1.55, -2.4, 0), (0, 1, 0)), "case": anchor((1.85, -1.9, 0), (0, 1, 0))},
          [collider((-1.55, 0.05, 1.1), (2.9, 3.9, 2.2)), collider((-1.55, 1.6, 2.2), (0.9, 1.0, 2.2)), collider((1.85, -0.5, 0.35), (3.1, 1.4, 0.7), (0, -9, 0), walk=True)], "The line leaves over the wheel to the back (+Z) and up, about 50 to 60 degrees steep: the wind blows from -Z to +Z. Draw it as a beam to the origin of weather_kite.")
    return o.done(mat(METAL, metal) + mat(FABRIC, soft), reach=0.7, shade=0.48, ground=0.04)


def weather_kite():
    """Delta with a box keel, the kind that carries instruments. Origin = knot of the line. Nose looks to -Y into the wind, the kite stands above and behind the knot."""
    rng = random.Random(52)
    metal, soft = [], []
    sail, tip = mix(BONE, PAPER, 0.5), PAINT
    # own axes: y along the keel from the nose, z up from the sail; later tilted
    nose, keel = V((0, 0, 0)), -1.45
    root, far = V((0.72, 0.1, 0)), V((4.45, 4.5, 0.6))
    edge = lambda t: root.lerp(far, t)

    def wing(s, t, u):  # t from the root to the tip, u from the spar to the free edge
        a, b = edge(t), V((0.72 + 3.73 * t, 6.1 - 1.15 * t - 0.5 * math.sin(t * math.pi), 0.6 * t))
        q = a.lerp(b, u)
        return V((s * q.x, q.y, q.z + 0.34 * math.sin(u * math.pi) * (1 - 0.5 * t) * min(1, 4 * t)))

    for s in (-1, 1):
        for t0, t1, c in ((0, 0.76, sail), (0.76, 1, tip)):
            rows = [[wing(s, t0 + (t1 - t0) * i / 4, u) for u in (0, 0.25, 0.5, 0.75, 1)] for i in range(5)]
            soft.append(cloth(rows, 0.06, c, lambda t, u, c=c: mix(c, C["bark"], 0.18 if u in (0, 1) else 0.07 * (round(t * 4) % 2))))
        spar = [V((s * q.x, q.y, q.z + 0.02)) for q in (edge(-0.02), edge(1.02))]
        metal += [rod(*spar, 0.06, DARK, 6), rod((s * 0.72, 0.0, 0), (s * 0.72, 6.2, 0), 0.05, DARK, 5)]
        metal += [rod((0, 3.0, -0.05), V((s * edge(0.62).x, edge(0.62).y, edge(0.62).z - 0.05)), 0.045, STEEL, 5)]
    metal += [rod((0, 0.5, keel), (0, 6.3, keel), 0.055, DARK, 5)]
    for y in (0.6, 2.2, 4.6, 6.0):
        metal += [rod((s * 0.72, y, 0), (0, y, keel), 0.035, STEEL, 4) for s in (-1, 1)] + [rod((-0.72, y, 0), (0.72, y, 0), 0.035, STEEL, 4)]
    for y0, y1, c in ((0.45, 2.3, tip), (4.5, 6.15, sail)):  # two cells of the keel
        for s in (-1, 1):
            rows = [[V((s * 0.72, y, 0)).lerp(V((0, y, keel)), u) + V((s * 0.05 * math.sin(u * math.pi), 0, 0)) for u in (0, 0.33, 0.67, 1)] for y in (y0, (y0 + y1) / 2, y1)]
            soft.append(cloth(rows, 0.05, c, lambda t, u, c=c: mix(c, C["bark"], 0.2 if t in (0, 1) else 0.0)))
        rows = [[V((x, y, 0.02)) for x in (-0.72, 0, 0.72)] for y in (y0, (y0 + y1) / 2, y1)]
        soft.append(cloth(rows, 0.05, mix(sail, C["canvas"], 0.25)))
    # a repaired place in the left wing
    soft.append(cloth([[wing(-1, t, u) + UP * 0.03 for u in (0.45, 0.6, 0.75)] for t in (0.3, 0.37, 0.44)], 0.05, C["olive"]))
    # instrument: hangs under the keel on two straps; screen plates round a sensor, cups in front
    box_at = V((0, 3.35, keel - 0.75))
    metal += [rod(box_at + V((0, y, 0.2)), (0, 3.35 + y * 2.6, keel), 0.03, DARK, 4) for y in (-0.3, 0.3)]
    gear = [lathe([(0, -0.5), (0.16, -0.5), (0.2, -0.44), (0.2, -0.1), (0.24, -0.08), (0.24, 0.42), (0.18, 0.5), (0, 0.52)], BONE, 10, [DARK, DARK, DARK, DARK, worn(PAINT), PAINT, BONE, BONE])]
    gear += [lathe([(0.2, z), (0.33, z + 0.03), (0.2, z + 0.06)], BONE, 10) for z in (-0.42, -0.32, -0.22)]
    metal += put(gear, box_at, pitch=90)
    hub = box_at + V((0, 0.1, -0.5))
    metal += [rod(box_at + V((0, 0.1, -0.2)), hub, 0.03, DARK, 5)] + [q for i in range(3) for q in (rod(hub, hub + at(30 + 120 * i, 0.3), 0.018, STEEL, 3), put(k.blob((0, 0, 0), (0.16, 0.16, 0.16), BONE, detail=1, flat_below=0.6), hub + at(30 + 120 * i, 0.33))[0])]
    metal.append(rod(box_at + V((0, 0.55, 0)), box_at + V((0, 1.9, -0.35)), 0.016, DARK, 3))
    # tails
    for s in (-1, 1):
        rows = [[V((s * 0.6 + (q - 0.5) * 0.3 * (1 - 0.25 * i / 7), 6.15 + 0.42 * i, 0.16 * math.sin(i * 1.15 + s) - 0.05 * i + 0.05 * (q - 0.5) * math.cos(i))) for q in (0, 1)] for i in range(7)]
        soft.append(cloth(rows, 0.03, PAINT, lambda t, u: mix(PAINT, C["bark"], 0.3 * t)))
    # tilt into the wind, then put the knot at the origin
    pitch = -19
    joint = V((0, 2.1, keel - 3.2))
    bridle = [V((0, 0.9, keel)), V((0, 3.6, keel))]
    metal += [rod(joint, q, 0.024, C["rope"], 4) for q in bridle] + [put(lathe([(0.09, -0.03), (0.13, 0), (0.09, 0.03), (0.06, 0), (0.09, -0.03)], STEEL, 8), joint, pitch=90)[0]]
    put(metal + soft, -joint)
    put(metal + soft, pitch=pitch)
    mid = matrix_point((0, 3.2, 0.2), joint, pitch)
    given("weather_kite", {"line": anchor((0, 0, 0)), "nose": anchor(matrix_point((0, 0, 0), joint, pitch), (0, -1, 0)), "middle": anchor(mid)}, [], "No colliders, it flies. Origin = knot; the line from kite_winch ends here. Nose to -Z into the wind. Let it sway slowly round the origin: 4 degrees roll, 3 degrees pitch.")
    return o.done(mat(METAL, metal) + mat(FABRIC, soft), reach=0.7, shade=0.35, ground=0)


def matrix_point(p, joint, pitch):
    return o.matrix(pitch=pitch) @ (V(p) - joint)


# ---------------------------------------------------------------- 6 emergency shelter on the mountain

def stone(p, size, rng, yaw=0.0, tilt=5, color=None, crook=0.1, bevel=None):
    c = color or tint(mix(C["rock"], C["rock_dark"], rng.choice((0.1, 0.35, 0.6))), rng, 0.12)
    return put(box((0, 0, 0), size, c, (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), 0), bevel=min(size) * 0.16 if bevel is None else bevel, crook=crook, seed=rng.randint(0, 9999)), p, yaw=yaw + rng.uniform(-5, 5))[0]


def dry_wall(a, b, high, thick, rng, course=0.62, low=0.75):
    """Stones of all sizes laid without mortar, joints never above each other, large ones at the foot, flat ones on top. `high(t)` from a to b."""
    a, b = V((*a, 0)), V((*b, 0))
    long, way = (b - a).length, (b - a).normalized()
    yaw = math.degrees(math.atan2(way.y, way.x))
    out, z, row = [], -low, 0
    while True:
        h = course * (1.25 if row == 0 else rng.uniform(0.85, 1.1))
        x = -rng.uniform(0.0, 0.5)
        some = False
        while x < long:
            w = rng.uniform(0.85, 1.75)
            m = min(max(x + w / 2, 0.3), long - 0.3)
            if z + h * 0.55 < high(m / long):
                some = True
                wide = thick * rng.uniform(0.86, 1.06) * (1 - 0.05 * row)
                out.append(stone(a + way * m + V((-way.y, way.x, 0)) * rng.uniform(-0.05, 0.05) + UP * (z + h / 2), (w + 0.04, wide, h + 0.05), rng, yaw, 2.5))
            x += w
        z += h
        row += 1
        if not some or row > 9:
            return out


def rest_tarp():
    """Halfway up: who is caught by weather sits it out here. A wall of stones against the wind, a tarp over it, a bed, a radio that is kept charged, old ash."""
    rng = random.Random(63)
    metal, soft, rock = [], [], []
    back = lambda t: 2.75 - 0.5 * max(t - 0.75, 0) * 4 + 0.15 * math.sin(t * 9)
    left = lambda t: 2.7 - 1.1 * t
    rock += dry_wall((-4.1, 2.35), (2.9, 2.45), back, 0.95, rng)
    rock += dry_wall((-3.85, 1.75), (-3.95, -1.7), left, 0.9, rng)
    # tarp: from behind the wall up to two poles in front
    poles = [V((-3.35, -1.75, 0)), V((2.25, -1.9, 0))]
    tops = [V((-3.45, -1.9, 6.1)), V((2.35, -2.05, 6.4))]
    trees = [k._tree_of(ob) for ob in rock]

    def crest(u):  # highest stone under the cloth here
        x, found = -4.0 + 6.4 * u, []
        for dx in (-0.36, -0.12, 0.12, 0.36):
            for y in (2.05, 2.25, 2.5, 2.75):
                found += [h[0].z for h in (t.ray_cast(V((x + dx, y, 9)), -UP) for t in trees) if h[0] is not None]
        return max(found or [2.3])

    crests = [crest(j / 20) for j in range(21)]
    top_of = lambda u: (lambda q: crests[int(q)] + (crests[min(int(q) + 1, 20)] - crests[int(q)]) * (q % 1))(min(max(u, 0), 1) * 20)

    def sheet(t, u):  # t from the wall to the front; 0 to -0.3 lies on the wall, below that it hangs down behind; u from left to right
        x, z = -4.0 + 6.4 * u, top_of(u) + 0.05
        if t <= -0.29:
            d = (-0.3 - t) / 0.7
            return V((x + 0.04 * math.sin(u * 20), 3.0 + 0.06 * math.sin(u * 13) * d, z - 0.02 - 0.85 * d * (1 + 0.12 * math.sin(u * 9))))
        if t <= 0:
            return V((x, 1.92 - t / 0.29 * 1.02, z))
        p = V((x, 1.92, z)).lerp(tops[0].lerp(tops[1], u), t)
        sag = math.sin(u * math.pi) * (0.6 * t ** 1.3) + 0.3 * math.sin(t * math.pi)
        return p + V((0.0, 0.35 * math.sin(u * math.pi) * t, -sag + 0.07 * noise.noise(V((t * 5, u * 7, 3))) * min(t * 4, 1)))

    color = mix(C["paint"], C["canvas"], 0.42)
    ts, us = [-1, -0.3, -0.15] + [i / 7 for i in range(8)], [j / 10 for j in range(11)]
    soft.append(cloth([[sheet(t, u) for u in us] for t in ts], 0.07, color, lambda t, u: mix(color, C["bark_dark"], 0.3) if t in (0, 1) or u in (0, 1) else mix(color, C["earth"], 0.1 + 0.22 * max(0, noise.noise(V((t * 4, u * 4, 8)))) + 0.1 * (round(u * 10) % 5 == 0))))
    patch = [[sheet(2 / 7 + i / 7, 0.6 + 0.1 * j) + UP * 0.035 for j in range(3)] for i in range(3)]
    soft.append(cloth(patch, 0.04, C["olive"]))
    for f, q, pegs in ((poles[0], tops[0], ((-4.25, -2.75),)), (poles[1], tops[1], ((1.5, -2.85), (3.5, -2.7)))):
        metal += [rod(f - UP * 0.9, q + UP * 0.25, 0.11, STEEL, 7), rod(f.lerp(q, 0.5) - UP * 0.15, f.lerp(q, 0.5) + UP * 0.15, 0.16, PAINT, 7)]
        for x, y in pegs:
            soft.append(hang(q, (x, y, 0.25), 0.06, 0.045, C["rope"], 5, 4))
            metal.append(rod((x * 1.01, y * 1.0, -0.6), (x * 0.99, y * 1.02, 0.4), 0.075, DARK, 5))
    for u in (0.06, 0.36, 0.66, 0.94):  # the back hem is held by stones on the wall and by cords
        p = sheet(-0.16, u)
        rock.append(stone(p + UP * 0.15, (0.75, 0.55, 0.36), rng, 90 * u, 7))
    # bed in the lee of the wall: frame, canvas, mat, blanket thrown back
    bx, by, bw, bl, bh = -1.15, 0.85, 1.5, 4.1, 1.15
    bed, cover = [], []
    for s in (-1, 1):
        bed.append(rod((-bl / 2, s * bw / 2, bh), (bl / 2, s * bw / 2, bh), 0.07, STEEL, 6))
        for x in (-1.5, 0.0, 1.5):
            bed.append(rod((x - s * 0.28, -s * bw / 2 * 0.95, -0.65), (x + s * 0.28, s * bw / 2, bh), 0.055, DARK, 5))
    bed += [rod((x, -bw / 2, bh), (x, bw / 2, bh), 0.05, STEEL, 5) for x in (-bl / 2, bl / 2)]
    cover.append(cloth([[(-bl / 2 + bl * i / 6, -bw / 2 + bw * j / 4, bh + 0.05 - 0.14 * math.sin(j / 4 * math.pi)) for j in range(5)] for i in range(7)], 0.05, C["olive"]))
    wool, band = mix(C["teal_deep"], C["canvas"], 0.35), mix(C["canvas"], PAPER, 0.3)
    fold = []
    for i in range(10):
        x = -2.1 + 2.55 * i / 9
        row = []
        for j in range(7):
            v = j / 6
            y = -0.95 + 1.8 * v
            z = bh + 0.17 + 0.07 * noise.noise(V((x * 1.6, y * 1.8, 2)))
            if y < -0.72:
                z -= 0.55 * (-0.72 - y) / 0.23 * (1 + 0.25 * math.sin(x * 3))
                y = -0.8 - 0.05 * math.sin(x * 4)
            if i > 7:  # corner thrown back
                z += 0.16 + 0.1 * (i - 8)
                x -= 0.2 * (i - 7) * (1 - v)
            row.append((x, y, z))
        fold.append(row)
    cover.append(cloth(fold, 0.09, wool, lambda t, u: band if 0.72 < t < 0.9 or 0.08 < t < 0.14 else mix(wool, C["soot"], 0.1)))
    cover += [put(box((0, 0, 0), (0.8, 1.15, 0.3), band, bevel=0.11, crook=0.04, seed=4), (1.55, 0.02, bh + 0.2), yaw=5)[0]]
    metal += put(bed, (bx, by, 0))
    soft += put(cover, (bx, by, 0))
    # radio on a flat stone by the head of the bed, handset on its hook, crank, aerial
    rx, ry = 1.75, 1.15
    rock += [stone((rx, ry, 0.15), (1.5, 1.25, 1.5), rng, 8, 2, crook=0.07)]
    radio = [box((0, 0, 0.45), (1.1, 0.62, 0.9), PAINT, bevel=0.07, edge=True), box((0, -0.3, 0.45), (0.94, 0.06, 0.74), DARK, bevel=0), *put(o.louvre(0.4, 0.42, 4, STEEL), (-0.22, -0.34, 0.46))]
    radio += [put(rod((0, 0, 0), (0, -0.1, 0), q, STEEL if i else BONE, 9), (x, -0.32, z))[0] for i, (x, z, q) in enumerate(((0.26, 0.62, 0.13), (0.14, 0.3, 0.07), (0.36, 0.3, 0.07)))]
    radio += [rod((0.42, 0.16, 0.88), (0.62, 0.3, 2.9), 0.03, DARK, 5, 0.014), tube([(-0.35, 0, 0.9), (-0.33, 0, 1.06), (0.2, 0, 1.06), (0.22, 0, 0.9)], 0.045, DARK, 5, 2), rod((0.55, 0, 0.4), (0.72, 0, 0.4), 0.06, STEEL, 6), beam((0.7, 0, 0.4), (0.7, -0.05, 0.72), 0.06, STEEL, bevel=0), rod((0.7, -0.05, 0.7), (0.9, -0.05, 0.7), 0.05, DARK, 6)]
    radio += [beam((-0.62, -0.1, 0.18), (-0.62, -0.1, 0.72), 0.14, DARK, depth=0.12, bevel=0), box((-0.64, -0.2, 0.72), (0.16, 0.26, 0.16), DARK, bevel=0), box((-0.64, -0.2, 0.2), (0.16, 0.26, 0.16), DARK, bevel=0), tube([(-0.62, -0.12, 0.14), (-0.66, -0.4, -0.05), (-0.45, -0.5, 0.06), (-0.34, -0.36, 0.16)], 0.03, RUBBER, 4, 3)]
    metal += put(radio, (rx, ry, 0.9), yaw=-10)
    # fire ring outside the tarp: cold, ash and burnt ends
    fx, fy = 3.35, -0.75
    for i in range(8):
        a = i / 8 * 360 + 11
        q = rng.uniform(0.5, 0.72)
        rock.append(stone(V((fx, fy, 0.05)) + at(a, 0.82), (q * 0.8, q, q * 1.1), rng, a, 9, mix(C["rock_dark"], C["soot"], 0.3)))
    bowl = [(0.72 * math.cos(q / 12 * TAU) * (1 + 0.1 * math.sin(q * 2.2)), 0.72 * math.sin(q / 12 * TAU), 0.09) for q in range(12)]
    rock.append(make([(0, 0, 0.17)] + bowl, [(0, i + 1, (i + 1) % 12 + 1) for i in range(12)], C["soot"], [rgb(150, 146, 138)] + [C["soot"]] * 12, face_out=UP))
    put(rock[-1:], (fx, fy, 0))
    for a, long in ((20, 0.62), (150, 0.55), (265, 0.6)):
        p0, p1 = V((fx, fy, 0.2)) + at(a, 0.1), V((fx, fy, 0.3)) + at(a + 12, long)
        rock.append(recolor(rod(p0, p1, 0.085, C["soot"], 6), lambda p, c: mix(C["soot"], C["bark"], min(max((math.hypot(p.x - fx, p.y - fy) - 0.3) * 3, 0), 0.8)))[0])
    # water can at the foot of the bed
    metal += put([box((0, 0, 0.45), (0.75, 0.42, 0.95), C["olive"], bevel=0.07, edge=True), tube([(-0.25, 0, 0.9), (-0.22, 0, 1.08), (0.1, 0, 1.08), (0.13, 0, 0.9)], 0.045, DARK, 5, 2), rod((0.26, 0, 0.9), (0.26, 0, 1.05), 0.09, DARK, 7), *sunk(0, 0, 0.66, 0.34)], (-3.0, -0.95, 0), yaw=68)
    dust(metal, 0, 0.9)
    given("rest_tarp", {"bed": anchor((bx, by, bh + 0.2), (0, -1, 0)), "radio": anchor((rx, ry - 0.5, 1.4), (-0.17, -1, 0)), "fire": anchor((fx, fy, 0.3)), "inside": anchor((-0.6, -1.0, 0), (0, 1, 0))},
          [collider((-0.6, 2.4, 1.2), (7.0, 0.95, 2.6)), collider((-3.9, 0.0, 1.0), (0.9, 3.6, 2.2)), collider((bx, by, 0.6), (4.1, 1.5, 1.25), walk=True), collider((rx, ry, 0.85), (1.4, 1.2, 1.9)), slope((-0.75, 2.0, 2.95), (-0.55, -1.85, 5.65), 6.0, 0.3), collider((fx, fy, 0.15), (2.0, 2.0, 0.6), walk=True)], "The wall keeps the wind off from the back (+Z) and from +X (Roblox). Head room at the front edge 5.5 to 6.4, above the bed about 3.5.")
    return o.done(mat(METAL, metal) + mat(FABRIC, soft) + mat(STONE, rock), reach=1.1, shade=0.52, ground=0.03)


# ---------------------------------------------------------------- 7 geologist with a core drill

LAYERS = {"top": rgb(96, 78, 58), "clay": rgb(176, 112, 70), "sand": rgb(204, 180, 134), "grey": rgb(132, 130, 126), "slate": rgb(74, 78, 88), "ore": rgb(86, 138, 124), "pale": rgb(206, 200, 184)}
CORES = ((("top", 0.55), ("clay", 0.9), ("clay", 0.35), ("sand", 1.1)), (("sand", 0.8), ("sand", 0.45), ("grey", 1.0), ("grey", 0.65)), (("grey", 0.6), ("pale", 0.3), ("grey", 0.95), ("slate", 1.05)),
         (("slate", 1.2), ("ore", 0.45), ("slate", 0.7), ("slate", 0.55)), (("slate", 0.5), ("ore", 0.85)))  # from the surface down, the last one is not full yet


def core_drill():
    """A light frame turns the rod into the ground. What comes up lies in a tray in the order of its depth: earth, clay, sand, grey rock, slate, and at last the green ore."""
    rng = random.Random(70)
    metal, wood, rock = [], [], []
    dx, dy = -2.1, 0.45
    rig = []
    for s in (-1, 1):
        rig += [box((s * 0.95, 0.35, 0.12), (0.26, 3.7, 0.26), DARK, bevel=0.04, edge=True), box((s * 0.95, 0.35, -0.3), (0.2, 3.4, 0.7), mix(DARK, C["earth"], 0.4), bevel=0)]
        rig += [box((s * 0.36, 0.1, 3.9), (0.16, 0.2, 7.3), BONE, bevel=0.03, edge=True, cuts=3), beam((s * 0.36, 0.2, 5.6), (s * 0.95, 2.0, 0.25), 0.13, STEEL, bevel=0), beam((s * 0.95, -0.1, 0.25), (s * 0.4, 0.1, 2.0), 0.12, STEEL, bevel=0)]
    rig += [box((0, y, 0.2), (2.0, 0.24, 0.16), DARK, bevel=0.03) for y in (-1.3, 0.12, 2.0)] + [box((0, 0.1, z), (0.9, 0.24, 0.16), DARK, bevel=0.02) for z in (0.45, 7.45)] + [beam((-0.72, 1.35, 2.1), (0.72, 1.35, 2.1), 0.1, STEEL, bevel=0)]
    rig += [box((s * 0.36 + 0.0, -0.03, 0.9 + i * 0.5), (0.1, 0.04, 0.05), DARK, bevel=0) for i in range(13) for s in (-1,)]  # marks of depth
    # drive on its slide
    z = 4.75
    rig += [box((0, 0.0, z), (1.05, 0.42, 0.95), DARK, bevel=0.05, edge=True), box((0, -0.5, z + 0.05), (0.72, 0.72, 0.85), PAINT, bevel=0.09, edge=True)]
    rig += [lathe([(0.3, 0.45), (0.34, 0.5), (0.34, 1.0), (0.28, 1.08), (0.12, 1.12), (0, 1.12)], STEEL, 11, [DARK, DARK, STEEL, worn(STEEL), DARK, DARK])]
    put(rig[-1:], (0, -0.5, z))
    rig += [box((math.cos(a) * 0.33, -0.5 + math.sin(a) * 0.33, z + 0.76), (0.05, 0.05, 0.44), DARK, (0, 0, math.degrees(a)), bevel=0) for a in [q / 8 * TAU for q in range(8)]]
    for s in (-1, 1):
        rig += [tube([(s * 0.36, -0.55, z - 0.1), (s * 0.85, -0.7, z - 0.1), (s * 1.05, -0.95, z - 0.18)], 0.06, STEEL, 6, 2), rod((s * 0.98, -0.85, z - 0.15), (s * 1.14, -1.15, z - 0.24), 0.095, RUBBER, 7)]
    # rod, chuck, guide, collar
    rig += [rod((0, -0.5, -0.9), (0, -0.5, z - 0.3), 0.1, C["metal"], 9), lathe([(0.11, z - 0.95), (0.2, z - 0.9), (0.24, z - 0.6), (0.24, z - 0.42), (0.16, z - 0.36)], DARK, 9), lathe([(0.1, 2.2), (0.15, 2.22), (0.15, 2.5), (0.1, 2.52)], STEEL, 9), box((0, -0.2, 0.75), (0.85, 0.75, 0.14), DARK, bevel=0.02), lathe([(0.24, 0.68), (0.24, 0.9), (0.13, 0.92)], PAINT, 9), lathe([(0.3, -0.5), (0.3, 0.3), (0.34, 0.34), (0.34, 0.42), (0.2, 0.42)], STEEL, 12, [C["earth"], C["earth"], worn(STEEL), worn(STEEL), DARK])]
    for ob in rig[-6:]:
        if ob.name.startswith("Lathe"):
            put(ob, (0, -0.5, 0))
    # feed: wheel at the side, rope over a pulley, next rod waits in the clip
    rig += put([lathe([(0.5, -0.04), (0.57, 0), (0.5, 0.04), (0.45, 0), (0.5, -0.04)], STEEL, 16), *[rod((0, 0, 0), (math.cos(a) * 0.5, math.sin(a) * 0.5, 0), 0.035, DARK, 4) for a in (0.3, 2.4, 4.5)], rod((0, 0, -0.3), (0, 0, 0.06), 0.07, DARK, 7), rod((0.5, 0, 0), (0.5, 0, 0.26), 0.05, C["wood"], 6)], (0.72, 0.1, 3.1), yaw=90, pitch=90)
    rig += put([lathe([(0.08, -0.07), (0.3, -0.07), (0.22, 0), (0.3, 0.07), (0.08, 0.07)], DARK, 12, [DARK, worn(DARK), DARK, worn(DARK), DARK])], (0, -0.12, 7.5), yaw=90, pitch=90)
    rig += [rope([(0, -0.36, z + 0.5), (0, -0.37, 7.5)], 0.03, C["rope"], 4, 1), rope([(0, 0.15, 7.6), (0.05, 0.6, 5.0), (0.1, 1.3, 2.2)], 0.03, C["rope"], 4, 2), rod((-0.3, 1.35, 2.1), (0.3, 1.35, 2.1), 0.17, C["rope"], 8)]
    rig += [rod((-0.72, 0.2, 0.35), (-0.55, 0.28, 5.0), 0.075, C["metal"], 7), box((-0.5, 0.25, 4.6), (0.3, 0.2, 0.12), DARK, bevel=0)]
    # water that cools the bit: can and hose
    rig += put([box((0, 0, 0.55), (0.95, 0.6, 1.1), C["teal"], bevel=0.08, edge=True), rod((0.25, 0, 1.08), (0.25, 0, 1.24), 0.11, DARK, 8), tube([(-0.32, 0, 1.06), (-0.3, 0, 1.25), (0.0, 0, 1.25), (0.02, 0, 1.06)], 0.05, DARK, 5, 2), *sunk(0, 0, 0.85, 0.5)], (-1.45, -1.25, 0), yaw=24)
    rig += [tube([(-1.45, -1.4, 0.3), (-1.3, -1.75, 0.12), (-0.8, -1.65, 0.1), (-0.5, -1.2, 0.6), (-0.42, -0.75, 2.6), (-0.2, -0.56, z - 0.62)], 0.055, RUBBER, 6, 4)]
    metal += put(rig, (dx, dy, 0))
    # mud and crumbs round the hole
    heap = []
    for i in range(22):
        a, q = rng.uniform(0, 360), rng.uniform(0.35, 0.95)
        b = rng.uniform(0.12, 0.34)
        heap.append(stone(V((0, -0.5, 0.02)) + at(a, q), (b, b * 0.9, b * 0.8), rng, a, 25, tint(LAYERS[rng.choice(("slate", "slate", "ore", "grey"))], rng, 0.1), 0.15, 0))
    rim = [(math.cos(q / 14 * TAU) * (1.0 + 0.2 * math.sin(q * 1.9)), -0.5 + math.sin(q / 14 * TAU) * (0.9 + 0.15 * math.cos(q * 2.3)), -0.05) for q in range(14)]
    top = [(x * 0.42, -0.5 + (y + 0.5) * 0.42, 0.16) for x, y, _ in rim]
    heap.append(make(rim + top, [(i, (i + 1) % 14, 14 + (i + 1) % 14, 14 + i) for i in range(14)] + [tuple(range(14, 28))], LAYERS["slate"], [C["earth"]] * 14 + [mix(LAYERS["slate"], LAYERS["grey"], 0.3)] * 14, face_out=UP))
    rock += put(heap, (dx, dy, 0))
    # tray on two trestles, tilted to the one who looks
    w, d, high = 3.5, 2.35, 1.75
    tray = [box((0, 0, 0.05), (w, d, 0.1), C["wood"], bevel=0)] + [box((0, -d / 2 + d / 5 * i, 0.2), (w, 0.07, 0.34), tint(C["wood"], rng, 0.08), bevel=0) for i in range(6)] + [box((s * (w / 2 - 0.03), 0, 0.2), (0.08, d + 0.06, 0.38), C["bark"], bevel=0.01) for s in (-1, 1)]
    tray += [rod((s * (w / 2 + 0.06), -0.35, 0.24), (s * (w / 2 + 0.06), 0.35, 0.24), 0.05, C["rope"], 5) for s in (-1, 1)]
    cores = []
    for i, row in enumerate(CORES):
        y, x = d / 2 - d / 5 * (i + 0.5), -w / 2 + 0.12
        for j, (kind, long) in enumerate(row):
            a, b = x + 0.03, x + long * 1.08
            x = b
            c = LAYERS[kind]
            n = 9
            r_ = 0.165
            lean = rng.uniform(-0.05, 0.05)
            bands = [(0, a), (r_, a)]
            tones = [worn(c), c]
            for q in range(1, 4):
                bands.append((r_ * (1 + rng.uniform(-0.04, 0.04)), a + (b - a) * q / 4))
                tones.append(tint(mix(c, LAYERS["pale"] if kind != "pale" else LAYERS["grey"], rng.choice((0, 0, 0.3))), rng, 0.16))
            bands += [(r_, b), (0, b)]
            tones += [c, worn(c)]
            piece = put(lathe([(p, z_) for p, z_ in bands], c, n, tones), (0, 0, 0), pitch=90, yaw=90)
            warp(piece, lambda p, q=lean: V((p.x + p.y * q * 4, p.y, p.z)))
            cores += put(piece, (0, y, 0.27))
    tilt = 14
    place = ((1.6, -0.55, high), 7)
    wood += put(put(tray, pitch=tilt), *place[:1], yaw=place[1])
    rock += put(put(cores, pitch=tilt), *place[:1], yaw=place[1])
    for s in (-1, 1):
        x = s * 1.25
        leg = [beam((x, -0.85, -0.24), (x, -1.05, -high - 0.6), 0.15, C["bark"], bevel=0), beam((x, 0.85, 0.16), (x, 1.05, -high - 0.6), 0.15, C["bark"], bevel=0), beam((x, -1.02, -0.3), (x, 1.02, 0.2), 0.16, C["bark"], bevel=0), beam((x, -0.95, -1.15), (x, 0.97, -1.15), 0.1, C["bark"], bevel=0)]
        wood += put(leg, *place[:1], yaw=place[1])
    # hammer beside the last core, where the tray is empty; loupe
    ham = [rod((0, -0.5, 0), (0, 0.42, 0), 0.045, C["wood"], 6), rod((0, -0.52, 0), (0, -0.2, 0), 0.06, PAINT, 7), box((0, 0.46, 0.0), (0.18, 0.18, 0.17), STEEL, bevel=0), box((-0.17, 0.46, 0.0), (0.18, 0.14, 0.14), STEEL, bevel=0), beam((0.08, 0.46, 0.0), (0.42, 0.4, -0.03), 0.1, STEEL, depth=0.1, bevel=0)]
    metal += put(put(put(ham, (0.72, -0.72, 0.46), yaw=68), pitch=tilt), *place[:1], yaw=place[1])
    # folded stool leans against the trestle
    a, b = stool(1.75, 1.25, C["canvas"], folded=True)
    lay = lambda q: put(q, (3.3, 0.55, 0.02), yaw=97, pitch=0, roll=-14)
    metal += lay(a)
    wood += lay(b)
    dust(metal, 0, 1.0)
    dust(wood, 0, 0.8)
    given("core_drill", {"rod": anchor((dx, dy - 0.5, 0)), "drive": anchor((dx, dy - 0.5, z), (0, -1, 0)), "tray": anchor((1.6, -0.55, high + 0.4), (0.12, -1, 0)), "worker": anchor((dx, -2.0, 0), (0, 1, 0))},
          [collider((dx, dy + 0.3, 1.0), (2.2, 3.7, 2.0)), collider((dx, dy - 0.05, 4.7), (1.2, 1.1, 5.6)), collider((1.6, -0.55, 0.95), (3.6, 2.4, 2.2), (0, 7, 0)), collider((dx - 1.45, dy - 1.25, 0.6), (1.0, 0.7, 1.2), (0, 24, 0), walk=True)], "drive = middle of the orange motor, for a low hum. The rod stands still; nothing turns.")
    return o.done(mat(METAL, metal) + mat(WOOD, wood) + mat(STONE, rock), reach=0.8, shade=0.48, ground=0.04)


# ---------------------------------------------------------------- 8 nest boxes

def nest_boxes():
    """Which house do the flyers like? Three kinds hang at one pole: a box of boards, a woven ball, a hollow log. Each has its colour, and on the counting board
    below the beads of that colour are pushed over, one for every pair that moved in."""
    rng = random.Random(80)
    metal, wood, soft = [], [], []
    signs = [PAINT, C["teal"], rgb(196, 160, 72)]
    px, py = 0.35, 0.75
    lean = lambda z: V((px + 0.012 * z + 0.1 * math.sin(z * 0.35), py - 0.008 * z, z))
    trunk = k.tube([(*lean(z), 0.36 - 0.0145 * max(z, 0)) for z in (-0.9, 0.0, 2, 4, 6, 8, 10, 12, 13.6)], C["bark"], sides=9, steps=2)
    wood += recolor(trunk, lambda p, c: mix(c, C["bark_dark"] if noise.noise(V((p.x * 5, p.y * 5, p.z * 0.55))) > 0.02 else OLD, 0.4))
    wood += [timber(lean(0) + at(a, 1.35) - UP * 0.7, lean(2.3) + at(a, 0.28), 0.15, 0.12, C["bark"], 6, 0.05, a, 2) for a in (80, 205, 330)] + [lashing(lean(2.15), UP, 0.36, 4, 0.06)]
    straw = lambda p, way, n, seed: [rod(V(p) + V([random.Random(seed + i).uniform(-0.09, 0.09) for _ in range(3)]), V(p) + V(way) * random.Random(seed * 3 + i).uniform(0.2, 0.42) + V([random.Random(seed * 7 + i).uniform(-0.16, 0.16) for _ in range(3)]), 0.014, mix(C["canvas"], C["olive"], 0.3 * (i % 3)), 3) for i in range(n)]
    dark = C["soot"]
    # 1 box of boards, 6.3 up, looks to the front left
    one = [box((0, 0, 0.72), (1.15, 1.05, 1.5), tint(OLD, rng, 0.06), bevel=0.02, crook=0.03, seed=1)]
    one += [box((-0.29 + 0.58 * i, -0.56, 0.72), (0.56, 0.09, 1.56), tint(mix(OLD, C["canvas"], 0.25), rng, 0.1), (0, rng.uniform(-1, 1), 0), bevel=0.015, crook=0.06, seed=i) for i in range(2)]
    one += [box((-0.33 + 0.66 * i, -0.1, 1.68), (0.68, 1.6, 0.1), tint(C["bark"], rng, 0.1), (17, rng.uniform(-2, 2), 0), bevel=0.02, crook=0.06, seed=i + 4) for i in range(2)]
    one += put([lathe([(0.21, 0), (0.29, 0), (0.3, 0.05), (0.22, 0.07)], C["bark_dark"], 11, [OLD, OLD, worn(OLD), OLD]), make([(math.cos(q / 11 * TAU) * 0.22, math.sin(q / 11 * TAU) * 0.22, 0.02) for q in range(11)], [tuple(range(11))], dark, face_out=UP)], (0, -0.605, 0.95), pitch=90)
    one += [rod((0, -0.58, 0.55), (0.02, -0.98, 0.57), 0.045, C["bark"], 5), box((0.38, -0.615, 1.3), (0.26, 0.02, 0.2), signs[0], bevel=0), box((0, 0.62, 0.72), (0.42, 0.2, 2.1), C["bark"], bevel=0)]
    one += straw((0.0, -0.66, 0.8), (0, -0.5, -0.45), 6, 3)
    p1, y1 = lean(6.0), -74
    wood += put(one, p1 + at(y1 - 90, 1.0), yaw=y1)
    wood += [lashing(lean(z), UP, 0.3, 3, 0.05) for z in (5.85, 7.75)]
    # 2 woven ball, 9.2 up, hangs from an arm to the right
    arm0, arm1 = lean(11.1), lean(11.1) + V((1.75, -0.5, 0.35))
    wood += [timber(arm0 - (arm1 - arm0) * 0.16, arm1, 0.14, 0.1, C["bark"], 6, 0.06, 5, 3), timber(lean(10.1), arm0.lerp(arm1, 0.55), 0.08, 0.08, C["bark"], 5, 0.02, 6, 2), lashing(lean(11.1), UP, 0.27, 3, 0.05)]
    hook = arm0.lerp(arm1, 0.9)
    rows, tones = [], []
    for i in range(23):
        t = i / 22
        z = -0.95 + 1.9 * t
        r = 0.74 * math.sin(math.pi * (0.03 + 0.94 * t ** 0.9)) ** 0.62 * (1 - 0.22 * t)
        rows.append((r + (0.035 if i % 2 else -0.02), z))
        tones.append(mix(C["canvas"], C["bark"], 0.15 if i % 2 else 0.6))
    ball = lathe([(0, -0.97)] + rows + [(0, 0.98)], C["canvas"], 14, [C["bark"]] + tones + [C["bark"]])
    recolor(ball, lambda p, c: mix(c, C["bark_dark"], 0.28 * (math.sin(math.atan2(p.y, p.x) * 7 + p.z * 3) > 0.2)))
    two = [ball]
    two += put([lathe([(0.2, 0), (0.3, -0.03), (0.34, 0.06), (0.27, 0.15), (0.2, 0.1)], C["canvas"], 12, [dark, C["bark"], OLD, C["canvas"], dark]), make([(math.cos(q / 12 * TAU) * 0.22, math.sin(q / 12 * TAU) * 0.22, 0.05) for q in range(12)], [tuple(range(12))], dark, face_out=UP)], (0, -0.62, 0.12), pitch=82)
    two += [rope([(0, 0, 0.9), (0.03, 0, 1.3), (0, 0, 1.62)], 0.05, C["rope"], 5, 2), box((0.42, -0.56, -0.25), (0.2, 0.03, 0.2), signs[1], (0, 0, 36), bevel=0)] + straw((0, -0.72, 0.0), (0, -0.4, -0.5), 7, 11) + straw((0, 0, -0.9), (0, 0, -0.5), 5, 17)
    p2 = hook - UP * 1.6
    soft += put(two, p2, yaw=24)
    # 3 hollow log near the top, looks left, with a slit
    log = []
    sides = 11
    ring = lambda z, r, seed: [(math.cos(q / sides * TAU) * r * (1 + 0.07 * math.sin(q * 2.1 + seed)), math.sin(q / sides * TAU) * r * (1 + 0.07 * math.cos(q * 1.7)), z + 0.05 * math.sin(q * 3 + seed)) for q in range(sides)]
    rings = [ring(-1.05, 0.5, 0), ring(-0.9, 0.56, 1), ring(0, 0.54, 2), ring(0.85, 0.57, 3), ring(1.0, 0.55, 4)]
    verts = [p for q in rings for p in q]
    faces = [(i * sides + q, i * sides + (q + 1) % sides, (i + 1) * sides + (q + 1) % sides, (i + 1) * sides + q) for i in range(4) for q in range(sides)] + [tuple(range(sides)), tuple(range(4 * sides, 5 * sides))]
    log.append(make(verts, faces, C["bark"], [mix(C["bark"], C["bark_dark"] if i % 3 else OLD, 0.5) for i in range(len(verts))]))
    slit = [(-0.11, -0.28), (0.1, -0.3), (0.15, 0.1), (0.1, 0.5), (-0.07, 0.52), (-0.15, 0.1)]
    log += [put(make([(x * 1.7, 0, z * 1.22 - 0.03) for x, z in slit], [tuple(range(6))], OLD, face_out=(0, -1, 0)), (0, -0.585, 0.1))[0], put(make([(x, 0, z) for x, z in slit], [tuple(range(6))], dark, face_out=(0, -1, 0)), (0, -0.6, 0.1))[0]]
    log += [box((0.02 * i, 0, 1.12 + 0.07 * i), (1.55 - 0.3 * i, 1.65 - 0.35 * i, 0.09), tint(C["bark"], rng, 0.15), (9, 5 - 8 * i, 14 * i), bevel=0.02, crook=0.16, seed=20 + i) for i in range(3)]
    log += [rod((0, -0.5, -0.45), (0.05, -1.0, -0.4), 0.05, OLD, 5), box((-0.33, -0.56, 0.62), (0.2, 0.03, 0.2), signs[2], (0, 0, -32), bevel=0)]
    p3, y3 = lean(12.55), -24
    wood += put(log, p3 + at(y3 - 90, 0.78), yaw=y3)
    soft += put(straw((0, -0.6, -0.1), (0, -0.4, -0.4), 5, 29), p3 + at(y3 - 90, 0.78), yaw=y3)
    metal += [lathe([(0.24, z), (0.28, z + 0.02), (0.28, z + 0.1), (0.24, z + 0.12)], STEEL, 9) for z in (0,) for _ in range(2)]
    put(metal[-1:], lean(12.1))
    put(metal[-2:-1], lean(13.0))
    metal += [beam(lean(z) + at(y3 - 90, 0.2), lean(z) + at(y3 - 90, 0.45), 0.1, STEEL, bevel=0) for z in (12.15, 13.05)]
    # ladder leans at the front, tied at the top
    foot, high = V((0.95, -2.1, 0)), V((0.62, py - 0.25, 8.6))
    way = (high - foot).normalized()
    side = V((1, 0.02, 0))
    ash = mix(C["wood"], C["canvas"], 0.3)
    for s in (-1, 1):
        wood.append(timber(foot + side * s * 0.62 - way * 0.75, high + side * s * 0.46 + way * 0.75, 0.095, 0.08, ash, 6, 0.03 * s, 30 + s, 5))
    for i in range(10):
        t = 0.07 + i * 0.096
        q = foot.lerp(high, t)
        r = 0.62 - 0.16 * t
        new = i == 6
        wood.append(rod(q - side * (r + 0.13) + UP * rng.uniform(-0.03, 0.03), q + side * (r + 0.13), 0.065, C["canvas"] if new else tint(ash, rng, 0.1), 6))
        if i % 3 == 0 or new:
            soft += [lashing(q + side * s * r, way, 0.1, 2, 0.03) for s in (-1, 1)]
    soft += [rope([high + V((-0.5, 0, 0.1)), high + V((-0.45, 0.55, 0.05)), high + V((0.1, 0.62, 0.1)), high + V((0.46, 0.1, 0.1))], 0.05, C["rope"], 4, 2)]
    # counting board on its own two posts
    board, beads = [], []
    for s in (-1, 1):
        board.append(timber((s * 0.98, 0.06, -0.8), (s * 0.95, 0.03, 4.95), 0.115, 0.09, C["bark"], 6, 0.03, 50 + s, 3))
    board += [box((0, 0.08, 3.72), (1.9, 0.08, 1.75), mix(OLD, C["canvas"], 0.3), bevel=0.01, edge=True), box((0, -0.1, 4.72), (2.35, 0.8, 0.1), C["bark"], (16, 0, 1), bevel=0.02, crook=0.05, seed=3), box((0, -0.06, 2.84), (2.0, 0.24, 0.1), C["bark"], bevel=0)]
    for i, (moved, c) in enumerate(((4, signs[2]), (2, signs[1]), (6, signs[0]))):  # same order as they hang
        z = 4.25 - 0.5 * i
        metal += put([rod((-0.72, -0.14, z), (0.92, -0.14, z), 0.022, STEEL, 4)], (-1.3, -0.95, 0), yaw=-14)
        board += [box((-0.84, -0.02, z), (0.2, 0.06, 0.24), c, bevel=0)] + [box((x, -0.05, z), (0.06, 0.2, 0.1), C["bark"], bevel=0) for x in (-0.7, 0.9)]
        for j in range(8):
            x = -0.6 + 0.125 * j if j < moved else 0.84 - 0.125 * (7 - j)
            beads.append(put(lathe([(0.03, -0.05), (0.085, -0.035), (0.085, 0.035), (0.03, 0.05)], c if j < moved else OLD, 7), (x, -0.14, z), yaw=90, pitch=90)[0])
    wood += put(board + beads, (-1.3, -0.95, 0), yaw=-14)
    dust(wood, 0, 1.0)
    given("nest_boxes", {"nest_1": anchor(p1 + at(y1 - 90, 1.75) + UP * 0.95, at(y1 - 90, 1)), "nest_2": anchor(p2 + at(24 - 90, 0.85) + UP * 0.1, at(24 - 90, 1)), "nest_3": anchor(p3 + at(y3 - 90, 1.5) + UP * 0.1, at(y3 - 90, 1)), "board": anchor((-1.3, -1.2, 3.72), at(-104, 1)), "ladder_foot": anchor(foot + V((0, -0.6, 0)), (0, 1, 0)), "top": anchor(lean(13.8))},
          [collider(lean(6.5) + UP * 0.4, (0.9, 0.9, 13.8)), collider((-1.3, -0.95, 2.4), (2.2, 0.5, 5.0), (0, -14, 0)), collider(p1 + at(y1 - 90, 0.95) + UP * 0.8, (1.3, 1.4, 1.9), (0, y1, 0)), slope(foot, high + way * 0.6, 1.4, 0.3)], "The ladder is steep (about 72 degrees): no walk way, make it a climbable truss if somebody shall go up. nest_* = entrance, yaw = where a flyer comes out.")
    return o.done(mat(METAL, metal) + mat(WOOD, wood) + mat(FABRIC, soft), reach=0.8, shade=0.48, ground=0.03)


# ---------------------------------------------------------------- 9 telescope at a view point

def spyglass():
    """Column of cut stones, set by residents, the telescope came from the researchers. A lower stone in front for those who are not tall."""
    rng = random.Random(91)
    metal, rock = [], []
    cy = 0.45
    z = -0.8
    courses = ((1.72, 1.02, 0), (1.34, 0.72, 0.56), (1.27, 0.6, 0.42), (1.22, 0.7, 0.6), (1.16, 0.56, 0.45), (1.12, 0.62, 0.55), (1.52, 0.32, 0))
    for i, (w, h, cut) in enumerate(courses):  # two stones in each course, the joint turns from course to course
        tone = lambda: tint(mix(C["rock"], C["rock_light"], rng.uniform(0.0, 0.45) if 0 < i < 6 else 0.5), rng, 0.1)
        pieces = ((0, w),) if not cut else ((-w / 2 + w * cut / 2, w * cut), (w / 2 - w * (1 - cut) / 2, w * (1 - cut)))
        for m, long in pieces:
            ob = box((m, 0, 0), (long - 0.02, w * rng.uniform(0.94, 1.0), h - 0.02), tone(), bevel=0.055, crook=0.035, seed=i * 3 + round(m * 10))
            rock += put([ob], (rng.uniform(-0.02, 0.02), cy + rng.uniform(-0.02, 0.02), z + h / 2), yaw=90 * (i % 2) + rng.uniform(-2, 2))
        z += h
    top = z
    worn_ = stone((0.05, -0.93, 0.61), (1.72, 0.98, 0.34), rng, 3, 1, mix(C["rock"], C["rock_light"], 0.45), 0.12, 0.07)
    recolor(worn_, lambda p, c: mix(c, C["rock_light"], 0.5 * max(0, 1 - math.hypot(p.x - 0.05, (p.y + 0.9) * 1.4) / 0.9)))
    rock += [stone((-0.38, -0.92, -0.08), (0.98, 0.95, 1.06), rng, -4, 2, None, 0.1, 0.08), stone((0.55, -0.9, -0.1), (0.78, 0.86, 1.02), rng, 6, 2, None, 0.1, 0.08), worn_]
    rock += [stone((1.02, 0.95, 0.0), (0.62, 0.5, 0.7), rng, 30, 8), stone((-0.95, 1.05, -0.05), (0.5, 0.62, 0.55), rng, 70, 8)]
    moss = mix(C["olive"], C["teal"], 0.3)
    recolor(rock, lambda p, c: mix(c, moss, 0.6 * max(0, min(1, (0.9 - p.z) * 0.8 + noise.noise(p * 1.7) * 1.6 - 0.3))) if p.z > -0.1 else c)
    # foot plate, swivel, fork
    metal += [lathe([(0.5, top - 0.03), (0.5, top + 0.05), (0.42, top + 0.09), (0.22, top + 0.12), (0.2, top + 0.36), (0.3, top + 0.4), (0.3, top + 0.5), (0, top + 0.52)], DARK, 14, [DARK, worn(DARK), DARK, BRASS, BRASS, DARK, worn(DARK), DARK])]
    metal += bolts([(math.cos(a) * 0.4, math.sin(a) * 0.4, top + 0.08) for a in (0.8, 2.37, 3.9, 5.5)], UP, 0.055)
    axis = top + 1.02
    metal += [box((0, 0, top + 0.52), (0.72, 0.26, 0.1), DARK, bevel=0.02)] + [box((s * 0.33, 0, top + 0.8), (0.08, 0.24, 0.6), DARK, bevel=0.02) for s in (-1, 1)] + [rod((-0.44, 0, axis), (0.44, 0, axis), 0.085, BRASS, 9), rod((0.42, 0, axis), (0.56, 0, axis), 0.13, DARK, 9)]
    # tube: brass and dark leather, eyepiece to the front, large glass to the view
    leather = rgb(74, 50, 40)
    rows = [(0, -1.42, C["soot"]), (0.07, -1.43, C["soot"]), (0.17, -1.52, DARK), (0.19, -1.46, worn(DARK)), (0.13, -1.3, DARK), (0.11, -1.28, BRASS), (0.11, -0.98, BRASS), (0.155, -0.96, worn(BRASS)), (0.155, -0.88, worn(BRASS)), (0.145, -0.86, BRASS), (0.145, -0.5, BRASS), (0.215, -0.48, worn(BRASS)), (0.215, -0.38, worn(BRASS)), (0.2, -0.36, leather), (0.2, 0.28, leather), (0.215, 0.3, worn(BRASS)), (0.215, 0.38, worn(BRASS)),
            (0.205, 0.4, BRASS), (0.24, 0.9, BRASS), (0.3, 0.94, worn(BRASS)), (0.3, 1.3, BRASS), (0.31, 1.34, worn(BRASS)), (0.26, 1.35, worn(BRASS)), (0.25, 1.2, C["soot"]), (0, 1.22, mix(C["teal_deep"], C["teal"], 0.6))]
    scope = recolor(lathe([(a, q) for a, q, _ in rows], BRASS, 16, [c for *_, c in rows]), lambda p, c: mix(c, C["bark_dark"], 0.45 * max(0, min(1, noise.noise(p * 2.3) * 2.0))))
    scope += [lathe([(0.225, q - 0.05), (0.245, q - 0.03), (0.245, q + 0.03), (0.225, q + 0.05)], DARK, 14) for q in (-0.1, 0.08)]
    scope += [put(lathe([(0.05, -0.34), (0.07, -0.3), (0.07, 0.18), (0.09, 0.2), (0.09, 0.3), (0, 0.28)], DARK, 8), (0, -0.33, -0.15))[0], box((0, -0.26, -0.3), (0.05, 0.14, 0.06), DARK, bevel=0), box((0, -0.26, 0.0), (0.05, 0.14, 0.06), DARK, bevel=0)]  # finder
    scope += [rod((0.14, 0, -0.68), (0.27, 0, -0.68), 0.075, DARK, 9)]
    pitch = -90 + 3  # a little down, into the land
    put(scope, pitch=pitch)
    metal += put(scope, (0, 0, axis))
    # handle below for turning, lens cap on a chain
    metal += [rod((0, -0.16, axis - 0.1), (0, -0.62, axis - 0.42), 0.035, STEEL, 5), rod((0, -0.5, axis - 0.335), (0, -0.72, axis - 0.49), 0.06, leather, 7)]
    metal += [tube([(0.14, 1.05, axis - 0.24), (0.3, 1.02, axis - 0.55), (0.32, 0.94, axis - 0.8)], 0.02, STEEL, 4, 2)] + put([lathe([(0, -0.04), (0.27, -0.04), (0.28, 0.04), (0.24, 0.05), (0, 0.03)], leather, 12)], (0.33, 0.93, axis - 1.06), yaw=70, pitch=86)
    put(metal, (0, cy, 0))
    eye = V((0, cy - 1.5, axis + 0.08))
    given("spyglass", {"eye": anchor(eye, (0, 1, 0)), "stand": anchor((0, -2.2, 0), (0, 1, 0)), "step": anchor((0.05, -0.95, 0.78), (0, 1, 0)), "view": anchor((0, cy + 1.45, axis - 0.05), (0, 1, 0))},
          [collider((0, cy, top / 2), (1.5, 1.45, top)), collider((0.05, -0.92, 0.09), (1.8, 1.0, 1.38), walk=True), collider((0, cy, axis - 0.1), (0.8, 1.6, 0.9))], "Who looks through stands in front (-Z), the view lies at the back (+Z).")
    return o.done(mat(METAL, metal) + mat(STONE, rock), reach=0.7, shade=0.48, ground=0.04)


# ---------------------------------------------------------------- table, pictures, hand-over

BUILD = {"spot_counter": (spot_counter, [METAL, GLOW]), "tower_power": (tower_power, [METAL, WOOD, GLOW]), "pond_lab": (pond_lab, [METAL, WOOD, FABRIC]), "paint_place": (paint_place, [METAL, WOOD, FABRIC]),
         "kite_winch": (kite_winch, [METAL, FABRIC]), "weather_kite": (weather_kite, [METAL, FABRIC]), "rest_tarp": (rest_tarp, [METAL, FABRIC, STONE]), "core_drill": (core_drill, [METAL, WOOD, STONE]),
         "nest_boxes": (nest_boxes, [METAL, WOOD, FABRIC]), "spyglass": (spyglass, [METAL, STONE])}
FIGURES = {"spot_counter": [(3.3, 0.6, 0)], "tower_power": [(4.3, -3.9, 0)], "pond_lab": [(-1.0, 3.4, 0)], "paint_place": [(3.6, 1.6, 0)], "weather_kite": [(5, 4, -12)], "rest_tarp": [(3.9, 1.6, 0)], "nest_boxes": [(3.6, 0.2, 0)],
           "spyglass": [(2.6, 0.4, 0)], "core_drill": [(0.9, 2.2, 0)], "kite_winch": [(0.9, 2.2, 0)]}


def shoot(name, pieces, folder, only=None):
    points = [v.co for ob in pieces.values() for v in ob.data.vertices]
    low, high = (V([fn(p[i] for p in points) for i in range(3)]) for fn in (min, max))
    wide = max(high.x - low.x, high.y - low.y, high.z * 1.15, 4.6)
    goal = V((0, 0, high.z * 0.47))
    d = wide * 1.35 + 2.5
    views = {"a": (V((-0.5, -0.88, 0)) * d + UP * max(4.6, high.z * 0.5), 1), "b": (V((-0.7, 0.75, 0)) * d + UP * max(4.6, high.z * 0.5), 0), "c": (V((0.55, -0.7, 0)) * d + UP * (d * 0.62 + goal.z), 1), "d": (V((0.1, 1, 0)) * d * 0.8 + UP * max(4.8, high.z * 0.5), 0), "e": (V((-0.95, -0.35, 0)) * d + UP * max(4.6, high.z * 0.5), 0)}
    views.update(VIEWS.get(name, {}))
    qv.scene_for(pieces, None, FIGURES.get(name, [(high.x + 1.8, -1, 0)]))
    if name == "weather_kite":
        bpy.data.objects["Floor"].location.z = -12
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 960, 760
    for key, (eye, clay, *more) in views.items():
        if only and key not in only:
            continue
        for mode in ("color", "clay") if clay else ("color",):
            for ob in [q for q in bpy.data.objects if q.type == "MESH"]:
                own = next((m for m, p in pieces.items() if p == ob), ob.name.split(".")[0])
                ob.data.materials.clear()
                ob.data.materials.append(qv.look(own, mode))
                ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
            goal_ = V(more[0]) if more else goal
            scene.camera.data.lens = more[1] if len(more) > 1 else 36
            scene.camera.location = eye
            scene.camera.rotation_euler = (goal_ - V(eye)).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str(folder / f"{name}_{key}{'_clay' if mode == 'clay' else ''}.png")
            bpy.ops.render.render(write_still=True)


VIEWS = {"spot_counter": {"d": (V((-0.6, 5.2, 5.0)), 0, (0, 0.3, 2.5), 32), "f": (V((-1.6, -5.2, 4.4)), 0, (0, 0, 2.4), 42), "g": (V((0, -40, 5)), 0, (0, 0, 3), 60)}, "rest_tarp": {"d": (V((0.3, -7.5, 4.4)), 0, (0, 0.6, 2.2), 28)}, "weather_kite": {"a": (V((-7, -11, -7)), 1, (0, 2.6, 2.6), 36), "b": (V((9, 13, 7)), 0, (0, 2.6, 2.6), 36), "c": (V((7, -9, 10)), 1, (0, 2.6, 2.6), 36), "e": (V((-15, 2, 1)), 0, (0, 2.6, 2.6), 36)}}


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    file = Path(__file__).parents[2] / "world" / "anchors" / "stage6_field.json"
    only = next((a[7:].split(",") for a in arguments if a.startswith("--view=")), None)
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
        k.reset()
        function, kinds = BUILD[name]
        pieces = function()
        if set(pieces) != set(kinds):
            print("ERROR pieces of", name, sorted(pieces))
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}"
            k.export(ob, folder / f"{ob.name}.json", {"material": o.ROBLOX[m]})
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        low, high = ([fn(p[i] for p in points) for i in range(3)] for fn in (min, max))
        tris = {m: len(ob.data.loop_triangles) for m, ob in pieces.items()}
        print("TOTAL", name, sum(tris.values()), tris, "low", [round(v, 2) for v in low], "high", [round(v, 2) for v in high], "colliders", len(ANCHORS[name]["colliders"]))
        entry = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "triangles": tris, **ANCHORS[name]}
        known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
        known[name] = entry
        file.write_text(json.dumps(known, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")
        if "--dry" not in arguments:
            shoot(name, pieces, folder, only)


if __name__ == "__main__":
    main()
