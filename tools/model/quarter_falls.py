"""blender -b --factory-startup --python tools/model/quarter_falls.py -- OUT_DIR [models] [--quick] [--shot=NAME]

Falls quarter of Bubble Meadow (docs/STIL.md version 2, tools/model/AUFTRAG.md): the rock bridge over the middle pool, the gauge station
at the upper pool, steam vents, the basket lift, ways along the cliff and the floating islands.
Same table as outpost.py: BUILD[name] = (function returning {material: mesh}, materials). All pieces of a model share one origin.
FAR[name] = one light mesh for the distance. Blender (x, y, z) arrives in Roblox as (-x, z, y); `anchors()` writes world/anchors/falls.json like that.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import flora2 as fl
import geology as geo
import kit as k
import outpost as o
import quarter_terraces as qt
import quarter_village as qv
from outpost import C, FABRIC, GLOW, METAL, WOOD, beam, bolts, box, cloth, done, hang, lathe, make, mat, put, recolor, rod, tint, tube

mix, rgb, TAU, V, UP = k.mix, k.rgb, math.tau, Vector, Vector((0, 0, 1))
ROCK, GRASS, LEAVES, WATER = "rock", "grass", "leaves", "water"
ROBLOX = {**o.ROBLOX, ROCK: "Rock", GRASS: "Grass", LEAVES: "SmoothPlastic", WATER: "SmoothPlastic"}
OLD, ROPE, LOG, SILVER = qv.OLD, qt.ROPE, qt.LOG, qt.SILVER
SHADE = (0.45, 0.42, 0.5)
MOSSY = (mix(fl.C["moss"], fl.C["bark_dark"], 0.25), fl.C["moss"], mix(fl.C["olive"], fl.C["moss"], 0.3))
FERNY = (fl.C["deep"], fl.C["teal"], mix(fl.C["teal"], fl.C["olive"], 0.55))


# ---------------------------------------------------------------- helpers


def table(points):
    """Smooth curve through (x, value) pairs, for numbers and arrays."""
    fine = k.curve([(x, y, 0) for x, y in points], 10)
    xs, ys = np.array([p[0] for p in fine]), np.array([p[1] for p in fine])
    return lambda x: np.interp(x, xs, ys).astype(np.float32) if isinstance(x, np.ndarray) else float(np.interp(x, xs, ys))


def hit(tree, at, way, far=60):
    p, n, _, _ = tree.ray_cast(V(at), V(way).normalized(), far)
    return (p, n) if p is not None else (None, None)


def root(points, r, rng, seed, tip=0.12, sides=5):
    """Hanging or creeping root: thick where it leaves the rock."""
    n = len(points) - 1
    ob = fl.limb([(*p, r * (1 - (1 - tip) * (i / n) ** 0.8)) for i, p in enumerate(points)], sides=sides, steps=2, lobes=2, depth=0.16, seed=seed)
    top, low = points[0], points[-1]
    dark = mix(C["bark_dark"], C["earth"], 0.35)

    def f(p, c):
        t = min((p - V(top)).length / max((V(low) - V(top)).length, 0.1), 1)
        return mix(mix(dark, C["bark"], 0.5 + 0.4 * noise.noise(p * 1.3)), OLD, t * 0.55)

    return mat(WOOD, recolor(ob, f))


def hanging_roots(tree, spots, rng):
    """`spots`: (x, y, z below the rock, length, how many). They leave the underside together and part on the way down."""
    out = []
    for x, y, z, long, count in spots:
        for i in range(count):
            a = rng.uniform(0, TAU)
            start = V((x + math.cos(a) * 0.5 * i, y + math.sin(a) * 0.4 * i, z))
            p, n = hit(tree, start, UP)
            if p is None:
                continue
            far = long * rng.uniform(0.45, 1.05) if i else long
            bow = V((math.cos(a), math.sin(a), 0)) * rng.uniform(0.3, 1.1)
            pts = [p + UP * 0.6, p - UP * far * 0.16 + bow * 0.2, p - UP * far * 0.45 + bow * 0.9, p - UP * far * 0.75 + bow * 0.6 + V((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), 0)), p - UP * far + bow * 1.1]
            out += root(pts, 0.09 + 0.026 * far * (1.25 if i == 0 else 0.8), rng, i + x)
            if far > 4:  # a side root
                q = pts[2]
                b = V((-bow.y, bow.x, 0)) + bow * 0.3
                out += root([q, q - UP * far * 0.12 + b * 0.7, q - UP * far * 0.34 + b * 1.0], 0.05 + 0.011 * far, rng, i + 7, sides=4)
    return out


def fern_at(leaves, p, n, size, rng, count=5, tones=FERNY):
    """Fern that holds on to a ledge: the fronds lean away from the rock and hang over."""
    out = V((n.x, n.y, 0))
    out = out.normalized() if out.length > 0.25 else None
    start = math.atan2(out.y, out.x) if out else rng.uniform(0, TAU)
    for i in range(count):
        a = start + ((i - (count - 1) / 2) * 0.62 if out else i * TAU / count) + rng.uniform(-0.2, 0.2)
        d, s = fl.polar(a), size * rng.uniform(0.75, 1.15)
        fl.frond(leaves, V(p) - UP * 0.1, [(0, 0, 0), d * s * 0.34 + UP * s * 0.42, d * s * 0.74 + UP * s * 0.3, d * s * 1.08 - UP * s * 0.22], s * 0.27, 7, tones, C["bark"], wide=0.11 * s, hang=0.18, thick=0.028 * s, first=0.22)


def tuft_at(leaves, p, rng, high=1.3, count=7, spread=0.5):
    for i in range(count):
        a, h = rng.uniform(0, TAU), high * rng.uniform(0.6, 1.15)
        d = fl.polar(a)
        q = V(p) + d * rng.uniform(0, spread) - UP * 0.15
        leaves.strip([q, q + UP * h * 0.55 + d * h * 0.14, q + UP * h * 0.9 + d * h * 0.5], fl.polar(a + 1.57), 0.19, (fl.C["moss"], fl.C["grass"], fl.C["dry"] if i % 3 == 0 else fl.C["olive"]), d * 0.4 + UP, soft=0)


def moss_at(leaves, p, long, count=5, tones=MOSSY):
    """Curtain of thin threads on a seam."""
    rng = leaves.rng
    for i in range(count):
        a, q = rng.uniform(0, TAU), V(p) + V((rng.uniform(-0.7, 0.7), rng.uniform(-0.5, 0.5), 0.15))
        far, d = long * rng.uniform(0.35, 1.1), fl.polar(a) * 0.1
        leaves.strip([q, q - UP * far * 0.4 + d * far, q - UP * far * 0.75 + d * far * 0.4, q - UP * far + d * far], fl.polar(a + 1.2), rng.uniform(0.12, 0.24), tones, fl.polar(a), shape=lambda t: 1 - 0.3 * t)


def pebble(at, size, turn, seed, tone=None, wet=None, worn=0.05):
    """Loose stone; geology leaves some of them inside out."""
    ob = geo.piece(at, size, seed, turn, tone, worn, wet, 5)
    middle = sum((v.co for v in ob.data.vertices), V()) / len(ob.data.vertices)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.dot(f.calc_center_median() - middle) < 0])
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def skin_of(seed):
    return qv.Leaves(seed)


def merged(obs, name):
    obs = [ob for ob in o.flat(obs) if ob]
    return obs[0] if len(obs) == 1 else k.keep(obs, name)


def count_of(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def far_rock(field, strata, low, high, cell, triangles, green=None, extra=()):
    """The same rock from few triangles; `green(points)` > 0 is turf on what looks up."""
    clay = geo.Clay(low, high, cell)
    ob = clay.mesh(field(clay.p), triangles, None, 2, 0.05)

    def fn(p, n):
        i = strata.index(strata.height(p))
        c = np.array(geo.SIDE) * strata.tone[i][:, None]
        c = np.where(strata.dark[i][:, None], geo.blend(c, np.array(geo.GAP), np.full(len(p), 0.6)), c)
        c = geo.blend(c, np.array(geo.TOP), geo.step(0.35, 0.75, n[:, 2]))
        if green:
            c = np.where(((n[:, 2] > 0.5) & (green(p) > 0))[:, None], np.array(mix(fl.C["grass"], fl.C["olive"], 0.3)), c)
        return c

    geo.paint(ob, fn)
    if extra:
        ob = k.keep([ob] + o.flat(list(extra)), "Far")
        ob.data.materials.clear()
    return k.finish(ob, shade=0.45, shade_color=SHADE, light=0.04, ground=0.0, reach=8, mottled=0.03, smooth_angle=34)


# ---------------------------------------------------------------- the rock bridge

# What it is: the last roof of a fallen cave. A strut from the left cliff still carries the deck, so there are two openings, a small
# steep one and the wide one; the deck gets thinnest just behind the middle, where its front edge broke off and residents closed the gap.
# Silhouette: a slow bow with a window on the left, a hanging tooth on the right, roots below, a few crooked posts on top.

TOP = table([(-7, -0.9), (-3, -0.25), (0, 0), (8, 2.2), (18, 4.6), (30, 6.35), (42, 7.0), (54, 6.7), (66, 5.1), (76, 2.9), (86, 0), (89, -0.3), (93, -0.9)])
MID = table([(-7, 0), (0, 0), (14, 0.7), (30, -1.1), (46, 0.5), (60, 1.3), (74, 0.2), (86, 0), (93, 0)])
HALF = table([(-7, 5.0), (0, 5.3), (9, 6.3), (20, 5.7), (30, 6.6), (41, 6.0), (52, 5.7), (62, 6.5), (71, 5.9), (80, 6.6), (86, 5.5), (93, 5.0)])
BELOW = [(-6.5, -12), (1, -11), (7, -5.6), (12, -2.4), (19, -1.2), (26, -0.4), (31, -1.6), (36, -2.6), (41, -1.0), (47, -0.4), (51, 0.9), (56, 0.7), (59.5, -1.0), (62, -4.4), (65, -4.7), (66.8, -2.0), (70, -4.0), (73, -8.4), (77, -9.4), (79.4, -15), (83, -17.5), (85.4, -25), (92, -29)]
STRUT = [(-6, -12), (3, -15.0), (9, -14.0), (14.5, -10.8), (20, -6.6), (24.5, -2.6), (28, 2.5), (43, 2.5), (40.5, -3.0), (36.5, -7.6), (32, -11.2), (28.5, -16.2), (22, -19.6), (17, -24), (10, -27), (3, -29), (-6, -29)]
GAP_X = (47.2, 56.4)  # where the edge is gone


def bridge_field(strata, plain=False):
    over = [(x, TOP(float(x))) for x in np.linspace(-6.5, 92, 50)]

    def field(p):
        x, y, z, h = p[..., 0], p[..., 1], p[..., 2], strata.height(p)
        plane = geo.outline(x[:, 0, :], z[:, 0, :], over + BELOW[::-1])[:, None, :]
        deep = TOP(x) - z
        mid, half = MID(x), HALF(x)
        # the sides: a hard lid, a soft layer eaten back below it, then a keel
        side = np.abs(y - mid) - half + np.interp(deep, [0, 2.2, 3.2, 6, 10, 20, 34], [0, 0.1, 1.1, 1.5, 1.7, 0.6, 0.0]).astype(np.float32) + geo.noise(p, 7, 5) * 0.9
        d = np.maximum(np.maximum(plane, side), (plane + side) * 0.7071 + 0.75 * geo.step(1.2, 4, deep))
        strut = geo.outline(x[:, 0, :], z[:, 0, :], STRUT)[:, None, :]
        wide = np.abs(y - 0.8 - 0.03 * (x - 20)) - np.interp(z, [-36, -18, -6, 2], [5.6, 4.0, 3.3, 4.2]) + geo.noise(p, 6, 8) * 0.8
        lost = 0.9 + 0.6 * np.sin(strata.index(h) * 2.1)
        d = np.minimum(d, np.maximum(np.maximum(strut, wide), (strut + wide) * 0.7071 + lost))
        # rock that stands beside the path
        fin = geo.hew(p, [((0.1, -0.9, 0.30), (35, -1.0 + 4.9, 7.6)), ((0, 1, 0.1), (35, 5.6, 8)), ((-0.75, 0, 0.66), (28.6, 5, 7.8)), ((-0.3, 0, 1), (33, 5, 10.2)), ((0.28, 0.1, 1), (37, 5, 10.0)), ((0.9, 0, 0.45), (43.0, 5, 8.2)), ((0, 0, -1), (35, 5, 4))], 0.12)
        d = np.minimum(d, fin)
        rough = np.maximum(geo.step(0.9, 2.4, deep), geo.step(4.9, 5.7, np.abs(y - mid)))
        d = d + (strata.eaten(p, h) + strata.blocks(x + y * 0.35, h, (4, 10), 0.85)) * rough * (1 - 0.15 * geo.step(-3, -6, z) * geo.step(44, 38, x)) * (1 - 0.35 * geo.step(40, 46, x) * geo.step(62, 58, x))
        if not plain:
            for values in ((16.5, 0.15, 0.5, 9, 0.5, 2.5), (44.6, -0.12, 0, 7.5, 0.35, 2.2), (59.0, 0.2, -6, 7, 0.45, 2.2), (72.0, -0.1, -12, 4.4, 0.6, 3.0)):
                d = geo.fissure(d, p, *values)
        for values in (((8, -5.6, -3), (-0.1, -0.8, -0.5), (16, 9), 10), ((66, -5.4, -1.5), (0.2, -0.86, -0.4), (11, 8), -6), ((27, -5.8, 2.0), (0.1, -0.8, -0.6), (14, 6), 4), ((82, -5, -9), (-0.35, -0.8, -0.3), (12, 12), 12), ((22, 5.2, 1), (0, 0.8, -0.6), (16, 7), 0), ((68, 6.4, -1), (0.1, 0.8, -0.5), (13, 9), 8)):
            d = geo.smax(d, -geo.chip(p, *values), 0.15)
        d = np.minimum(d, np.maximum(np.maximum(-deep, deep - 1.5), np.abs(y - mid) - 5.0 + 0.35 * geo.noise(p, 3, 6)))  # the walk itself stays whole
        d = geo.smax(d, -geo.box(p, (sum(GAP_X) / 2, -5.3, 6.0), (GAP_X[1] - GAP_X[0], 6.2, 9.0), geo.spin(6, 0, -5), 0.3), 0.15)  # the broken edge
        return d

    return field


def beds(start, end, dip, seed, faults=(), bite=1.0, least=0.5, thick=(1.5, 4.4)):
    """Pile of uneven beds: hard ones in three tones, thin soft ones between them, some of those dark slate."""
    rng, layers, tones, z = random.Random(seed), [], [], start
    while z < end:
        t = rng.uniform(*thick)
        layers.append((t, rng.uniform(-0.4, 0.3), 0))
        tones.append(rng.choice((1.1, 1.02, 0.9)) * rng.uniform(0.97, 1.03))
        soft = rng.uniform(0.35, 1.0)
        slate = rng.random() < 0.45
        layers.append((soft, rng.uniform(0.7, 1.25) if slate else rng.uniform(0.4, 0.8), 1 if slate else 0))
        tones.append(0.74)
        z += t + soft
    layers.append((30, 0, 0))
    strata = geo.Strata(start, layers, dip, seed, faults, bite, least)
    strata.tone = np.array(tones + [1.0], np.float32)
    return strata


def bridge_strata():
    return beds(-46, 14, (3.5, 2), 41, [(25, 0.3, 1.5), (61, -0.2, -1.8)], 1.0, 0.6)


BRIDGE_BOX = ((-6, -9, -31), (91.6, 9.5, 11.5))


def rail_line(x, side):
    """Foot of the rail at the edge of the path."""
    return V((x, MID(x) + side * 4.75, TOP(x)))


def rock_bridge():
    rng = random.Random(41)
    strata = bridge_strata()
    low, high = BRIDGE_BOX
    path = lambda p: np.abs(p[:, 1] - np.interp(p[:, 0], range(-7, 94), [MID(float(i)) for i in range(-7, 94)]))
    turf = lambda p: geo.growth(41)(p) + 1.4 * geo.step(4.3, 2.6, path(p)) - 0.15
    curb = []
    spots = [(3.5, -1, 1.5), (5.4, -1, 0.9), (9.5, 1, 1.7), (11.6, 1, 1.0), (14.5, -1, 1.2), (21.5, 1, 1.3), (22.9, -1, 1.9), (25.4, -1, 1.1), (26.2, 1, 1.5), (45.6, 1, 1.4), (58.6, -1, 1.8), (60.5, -1, 1.2), (61.8, 1, 1.9), (64.5, 1, 1.1), (69, -1, 1.0), (72.6, 1, 1.6), (76.4, -1, 2.0), (78.8, -1, 1.1), (81.5, 1, 1.4), (84.6, 1, 0.9)]
    for i, (x, s, r) in enumerate(spots):
        p = rail_line(x, s) + V((0, s * 0.55, r * 0.22))
        curb.append(((p.x, p.y, p.z), (r * 1.5, r * 1.05, r * 1.05), (rng.uniform(-14, 14), rng.uniform(-16, 16), rng.uniform(-30, 30))))
    quick = "--quick" in sys.argv
    rock = geo.quarry(bridge_field(strata), strata, low, high, 0.5 if quick else 0.34, 7000 if quick else 11500, lambda c: (c[:, 0] < -5.6) | (c[:, 0] > 91.2), 41, turf, lambda: [pebble(*c, i + 410) for i, c in enumerate(curb)], relax=1, grain=2.2, reach=6, ground=0.0)
    walked(rock, path)
    tree = k._tree_of(rock)
    leaves = skin_of(42)

    wood, ropes, metal, glow = [], [], [], []
    # roots of plants that grew on top come out below
    wood += hanging_roots(tree, [(10.5, 1.5, -12, 4.5, 3), (20.5, -1.6, -5.4, 4.4, 2), (33.5, -1.8, -24, 7.5, 4), (39, 2.0, -24, 5.0, 3), (46.2, 1.6, -24, 3.6, 2), (57.6, 0.6, -24, 5.6, 3), (64, -1.0, -24, 9.5, 5), (68.4, 2.2, -24, 4.0, 2), (75, -1.6, -30, 8.0, 4), (81, 1.5, -40, 5.0, 3), (22, 0.8, -40, 7.0, 4), (28.6, 1.2, -30, 4.5, 3)], rng)
    for i, (x, s, long) in enumerate(((7.0, -1, 7), (17.5, -1, 5), (31.0, -1, 7.5), (40.5, -1, 5.0), (62.5, -1, 7.5), (74.2, -1, 9), (79.5, -1, 6), (24, 1, 6), (50, 1, 6), (67, 1, 7))):
        pts, slip = [], rng.uniform(-0.25, 0.25)  # crawls over the edge and down the face
        for j in range(7):
            t = j / 6
            z = TOP(x) + 0.1 - long * max(t - 0.12, 0)
            xx = x + math.sin(t * 5 + i) * 0.6 + slip * long * t
            if t < 0.13:
                pts.append(V((xx, MID(x) + s * 4.0, TOP(x) + 0.05)))
                continue
            p, n = hit(tree, (xx, MID(x) + s * 14, z), (0, -s, 0), 14)
            if p is None:
                break
            pts.append(p + n * 0.08)
        if len(pts) > 3:
            wood += root(pts, 0.3, rng, i * 3, tip=0.2)
            if i % 2 == 0:
                q = pts[len(pts) // 2]
                wood += root([q, q + V((0.9 * (1 if i % 4 else -1), 0, -0.9)), q + V((1.3 * (1 if i % 4 else -1), 0, -2.3))], 0.14, rng, i, sides=4)
    # ferns and moss where water runs out of the seams
    for i, (x, s, dz) in enumerate(((5, -1, 0.6), (12.5, -1, 2.6), (19.5, -1, 0.5), (28.5, -1, 2.8), (34, -1, 0.5), (36.2, -1, 3.0), (43, -1, 0.5), (61.2, -1, 2.6), (66.5, -1, 0.6), (70.5, -1, 3.2), (78, -1, 2.8), (83, -1, 0.5), (15, 1, 0.5), (48, 1, 0.5), (56, 1, 2.6), (71, 1, 0.6), (82, 1, 2.0))):
        p, n = hit(tree, (x, MID(x) + s * 14, TOP(x) - dz), (0, -s, 0), 14)
        if p is not None:
            fern_at(leaves, p, n, rng.uniform(1.7, 2.7), rng, 5)
    for i in range(26):
        x = 6 + i * 2.95 + rng.uniform(-1, 1)
        if GAP_X[0] - 1 < x < GAP_X[1] + 1:
            continue
        p, n = hit(tree, (x, MID(x) + rng.uniform(-4.4, 3.5), -40 if x > 42 or i % 2 else TOP(x) - 9), UP)
        if p is not None:
            moss_at(leaves, p, rng.uniform(1.8, 5.5), 6)
    for i, (x, s) in enumerate([(x, s) for x in range(4, 86, 5) for s in (-1, 1)]):
        x = x + rng.uniform(-2, 2)
        if s < 0 and GAP_X[0] - 1 < x < GAP_X[1] + 1 or s > 0 and 27 < x < 44:
            continue
        p = rail_line(x, s) + V((0, s * rng.uniform(-0.5, 0.5), 0))
        tuft_at(leaves, p, rng, rng.uniform(0.9, 1.7), rng.randint(5, 8))

    bridge_repair(rng, tree, wood, ropes, metal, leaves)
    bridge_rails(rng, tree, wood, ropes, metal)
    for x, s in ((1.2, 1), (84.6, -1), (46.4, -1)):  # resin lamps at both ends and at the repair
        p = rail_line(x, s) + V((0, s * 0.2, 0))
        a = -s
        wood += mat(WOOD, [fl.limb([(p.x, p.y, p.z - 0.7, 0.3), (p.x + 0.15, p.y + s * 0.25, p.z + 3.6, 0.22), (p.x + 0.1, p.y + s * 0.1, p.z + 6.2, 0.18), (p.x, p.y + a * 0.9, p.z + 7.3, 0.14), (p.x, p.y + a * 1.7, p.z + 7.3, 0.08)], sides=6, steps=2, lobes=2, depth=0.12, seed=x)])
        for ob in qv.lantern((p.x, p.y + a * 1.5, p.z + 6.5), rng, 0.85, 0.8):
            ob["mat"] = {"timber": WOOD}.get(ob["mat"], ob["mat"])
            glow.append(ob)
    out = done([wood, ropes, metal, glow], reach=1.6, ground=0.0)
    out[ROCK], out[LEAVES] = rock, leaves.object("Leaves")
    return out


def walked(ob, path):
    """Feet polish the middle of the path: lighter and dusty, without an edge."""
    p, n = geo.places(ob), geo.normals(ob)
    t = geo.step(3.4, 1.0, path(p) + geo.noise(p, 3.5, 4) * 1.3) * geo.step(0.75, 0.9, n[:, 2]) * 0.55
    layer, dusty = ob.data.color_attributes["Col"], mix(geo.TOP, C["canvas"], 0.3)
    for d, x in zip(layer.data, t):
        if x > 0.01:
            d.color = (*mix(tuple(d.color[:3]), dusty, float(x)), 1)


def bridge_repair(rng, tree, wood, ropes, metal, leaves):
    """Two grown beams span the broken edge, short split boards lie across them, all of it lashed to pegs in the rock."""
    x0, x1 = GAP_X[0] - 2.2, GAP_X[1] + 2.2
    for j, y in enumerate((-5.3, -2.6)):
        pts = []
        for t in (0, 0.25, 0.5, 0.75, 1):
            x = x0 + (x1 - x0) * t + (0.8 if j else -0.3)
            pts.append((x, MID(x) + y + 0.25 * math.sin(t * 5), TOP(x) - 0.55 - (0.25 if 0.1 < t < 0.9 else 0.0), 0.42 - 0.06 * t))
        wood.append(qt.log(pts, sides=7, steps=2, seed=j + 3))
    # raking prop from below, wedged into the face
    for x, xx in ((50.0, 48.4), (53.6, 55.0)):
        p, n = hit(tree, (xx, -12, 1.9), (0, 1, 0), 14)
        if p is None:
            p = V((xx, -2, 1.5))
        wood.append(qt.log([(p.x, p.y + 0.6, p.z, 0.36), ((p.x + x) / 2, (p.y + MID(x) - 5.0) / 2 - 0.3, (p.z + TOP(x) - 1.0) / 2 - 0.2, 0.34), (x, MID(x) - 5.0, TOP(x) - 0.9, 0.3)], sides=6, steps=2, seed=int(x)))
        ropes.append(qt.lashing((x, MID(x) - 5.2, TOP(x) - 0.8), (1, 0, 0), 0.46, 3, 0.11, 8))
    count = 15
    for i in range(count):
        x = GAP_X[0] - 1.0 + (i + 0.5) * (GAP_X[1] - GAP_X[0] + 2.0) / count
        wide = (GAP_X[1] - GAP_X[0] + 2.0) / count
        far, near = -6.1 + rng.uniform(-0.35, 0.3), -1.3 + rng.uniform(-0.5, 0.35)
        fresh = i in (4, 5, 11)
        color = mix(C["canvas"], C["bark"], 0.2) if fresh else tint(mix(LOG, SILVER, rng.uniform(0.1, 0.7)), rng, 0.1)
        pitch = math.degrees(math.atan((TOP(x + 0.5) - TOP(x - 0.5))))
        wood += mat(WOOD, box((x, MID(x) + (far + near) / 2, TOP(x) + 0.06), (wide - 0.07, near - far, 0.26), color, (rng.uniform(-0.8, 0.8), -pitch + rng.uniform(-1, 1), rng.uniform(-1.6, 1.6)), bevel=0, crook=0.05, seed=i))
    for y in (-5.3, -2.6):  # rope wound round beam and boards
        pts = []
        for i in range(2 * count + 1):
            x = GAP_X[0] - 1.0 + i / 2 * (GAP_X[1] - GAP_X[0] + 2.0) / count
            pts.append((x, MID(x) + y + (0.3 if i % 2 else -0.3), TOP(x) + (0.25 if i % 4 < 3 else 0.17), 0.085))
        ropes += mat(FABRIC, k.tube(pts, ROPE, sides=4, steps=1))
    for x in (x0 - 0.2, x1 + 0.3):  # pegs with rope round them hold the beams
        for y in (-4.4, -1.7):
            p = V((x, MID(x) + y, TOP(x)))
            wood.append(qt.log([(p.x, p.y, p.z - 0.7, 0.2), (p.x + 0.1, p.y, p.z + 0.75, 0.15)], sides=5, steps=1, seed=int(x * 3 + y)))
            ropes.append(qt.lashing((p.x, p.y, p.z + 0.25), (0, 0, 1), 0.2, 2, 0.1, 6))
            e = V((GAP_X[0] - 0.3 if x < 50 else GAP_X[1] + 0.3, MID(x) + y - 0.6, TOP(x) + 0.05))
            ropes.append(qt.rope(p + UP * 0.25, e, 0.03, 0.08, 2))
    # net below catches what falls: rope mesh from the outer beam to the face
    knots = []
    for i in range(7):
        x = GAP_X[0] + 0.2 + i * (GAP_X[1] - GAP_X[0] - 0.4) / 6
        a = V((x, MID(x) - 5.3, TOP(x) - 1.0))
        b, n = hit(tree, (x, -12, 3.0 - 0.5 * (i % 2)), (0, 1, 0), 14)
        b = b if b is not None else V((x, -2, 3))
        row = [a.lerp(b, t) - UP * 1.9 * math.sin(math.pi * t) * (0.8 + 0.2 * (i % 2)) for t in (0, 0.25, 0.5, 0.75, 1)]
        knots.append(row)
        ropes += mat(FABRIC, k.tube([(*q, 0.05) for q in row], ROPE, sides=3, steps=1))
    for a, b in zip(knots, knots[1:]):
        for j in range(1, 4):
            ropes += mat(FABRIC, rod(a[j], b[j], 0.045, ROPE, 3))
    # researchers watch the long crack behind the repair: two bolted feet, a rod, a small box with a green light
    x = 59.9
    p = V((x, MID(x) - 2.9, TOP(x)))
    metal += mat(METAL, [box(p + V((-0.9, 0, 0.1)), (0.5, 0.5, 0.25), C["metal_dark"], bevel=0), box(p + V((0.9, 0.1, 0.07)), (0.5, 0.5, 0.25), C["metal_dark"], bevel=0), rod(p + V((-0.9, 0, 0.3)), p + V((0.9, 0.1, 0.27)), 0.07, C["steel"], 5), box(p + V((0.25, 0.05, 0.42)), (0.75, 0.46, 0.34), C["paint"], bevel=0.05, edge=True), *bolts([p + V((-0.9, 0, 0.23)), p + V((0.9, 0.1, 0.2))], (0, 0, 1), 0.1)])
    metal += mat(GLOW, box(p + V((0.45, -0.1, 0.61)), (0.12, 0.12, 0.05), C["glow"], bevel=0))


def bridge_posts():
    front = [3.0, 10.5, 18.6, 27.0, 35.0, 42.6, 46.6, 51.8, 57.4, 65.2, 73.4, 81.4, 85.2]
    back = [1.2, 8.0, 15.6, 22.6, 28.4], [43.6, 50.6, 57.8, 65.8, 74.6, 83.6]
    return front, back


def bridge_rails(rng, tree, wood, ropes, metal):
    """Driftwood posts of every height in the edge, two ropes; behind the middle the rock itself is the rail."""
    front, back = bridge_posts()
    for s, line in ((-1, front), (1, back[0]), (1, back[1])):
        tops = []
        for i, x in enumerate(line):
            far = 0.9 if s < 0 and GAP_X[0] < x < GAP_X[1] else 0.1
            p = rail_line(x, s) + V((0, s * far, 0))
            high = 3.5 + rng.uniform(-0.2, 0.9)
            lean = V((rng.uniform(-0.25, 0.25), s * rng.uniform(0.0, 0.35), 0))
            wood.append(qt.log([(p.x, p.y, p.z - 0.9, 0.26), (p.x + lean.x * 1.4, p.y + lean.y * 0.3, p.z + high * 0.5, 0.2), (p.x + lean.x, p.y + lean.y, p.z + high, 0.15)], sides=6, steps=1, seed=i + int(x), color=tint(LOG, rng, 0.2)))
            hold = lambda h, p=p, lean=lean, high=high: V((p.x + lean.x * (1.2 if h < 2.4 else 1), p.y + lean.y * h / high, p.z + h))
            tops.append((hold(3.05), hold(1.6)))
            for q in tops[-1]:
                ropes.append(qt.lashing(q, (0, 0, 1), 0.19, 2, 0.08, 6))
        for i, (a, b) in enumerate(zip(tops, tops[1:])):
            long = (b[0] - a[0]).length
            ropes.append(qt.rope(a[0], b[0], long * rng.uniform(0.045, 0.085), 0.11, 5))
            ropes.append(qt.rope(a[1], b[1], long * rng.uniform(0.035, 0.07), 0.08, 4))
    # strips of cloth show the edge in fog
    for i, (x, s) in enumerate(((14.6, -1), (38.9, -1), (61.2, -1), (69.4, -1), (54.1, 1), (70.2, 1), (12, 1))):
        p = rail_line(x, s) + V((0, s * 0.25, 2.55))
        c = (C["paint"], mix(C["canvas"], C["bark"], 0.2), C["teal"])[i % 3]
        ropes += mat(FABRIC, cloth([[(p.x + 0.34 * a + 0.1 * math.sin(j), p.y + 0.1 * math.sin(j * 1.5 + a), p.z + 0.15 - 0.4 * j) for j in range(4)] for a in range(2)], 0.04, c, lambda t, u, c=c: mix(c, C["earth"], 0.45 * u)))


def rock_bridge_far():
    strata = bridge_strata()
    posts = []
    front, back = bridge_posts()
    for s, line in ((-1, front), (1, back[0]), (1, back[1])):
        for x in line[:: 2]:
            p = rail_line(x, s)
            posts.append(rod(p, p + UP * 3.6, 0.3, LOG, 3))
    return far_rock(bridge_field(strata, True), strata, *BRIDGE_BOX, 0.7, 500, lambda p: np.abs(p[:, 1]) - 3.6 - geo.noise(p, 6, 2) * 2, posts)


# ---------------------------------------------------------------- floating islands

# What they are: pieces that stayed in the air when the cave roof fell; below the turf the beds are torn off at uneven depth.
# Silhouette: a flat green lid that leans over, under it blocks of different length side by side, one long tooth out of the middle.

# blocks: x, y, half width, depth, slope of the walls, tilt of the broken end to x and y
ISLES = {
    "isle_a": dict(rx=15, ry=13, dome=2.0, seed=5, dip=(6, -4), waves=(0.07, 0.05, 0.035), lid=4.2,
                   blocks=[(-3.6, 0.5, 5.2, 18.4, 0.10, 0.3, 0.2), (1.8, -1.8, 4.6, 13.4, 0.08, -0.35, 0.3), (6.8, -2.4, 4.4, 9.8, 0.14, -0.5, 0.2), (-9.0, -1.6, 4.0, 9.2, 0.12, 0.45, -0.2), (3.0, 5.6, 5.0, 11.0, 0.16, 0.1, -0.4), (-5.4, 5.6, 4.0, 7.2, 0.2, 0.4, -0.2), (-1.0, -6.4, 4.2, 8.2, 0.14, 0.25, 0.4), (11.2, 1.8, 3.0, 5.6, 0.3, -0.5, 0)],
                   notch=238.0),
    "isle_b": dict(rx=13, ry=12, dome=2.0, seed=12, dip=(-7, 3), waves=(0.05, 0.08, 0.03), lid=3.6,
                   blocks=[(4.4, -0.8, 4.8, 16.0, 0.08, 0.5, 0.1), (-1.6, -1.4, 4.0, 10.6, 0.08, 0.3, 0.3), (0.4, 4.6, 4.6, 12.6, 0.14, 0.2, -0.45), (-6.8, -1.0, 3.8, 6.6, 0.16, 0.5, 0), (8.8, 2.6, 2.8, 7.4, 0.2, -0.5, 0), (-7.6, 3.2, 3.2, 4.8, 0.3, 0.6, 0), (2.0, -6.2, 3.6, 8.4, 0.12, -0.3, 0.5)],
                   horn=(-7.4, 4.2, 3.0, 3.6, 20)),
    "isle_c": dict(rx=17, ry=15, dome=3.0, seed=23, dip=(5, 5), waves=(0.06, 0.06, 0.04), lid=5.0,
                   blocks=[(-5.2, -0.6, 5.6, 22.0, 0.08, 0.35, 0.25), (1.6, 1.0, 5.0, 17.4, 0.08, -0.3, 0.1), (7.4, -1.0, 4.8, 12.6, 0.1, -0.4, 0.2), (-11.2, 1.4, 4.2, 9.2, 0.14, 0.5, 0), (12.2, -2.6, 3.6, 7.2, 0.2, -0.5, 0.25), (0.4, -7.4, 4.8, 12.0, 0.1, 0.3, 0.4), (1.4, 7.6, 5.2, 11.2, 0.18, 0.1, -0.4), (-7.6, -6.6, 4.0, 15.0, 0.1, 0.35, 0.4), (8.8, 6.4, 4.0, 6.8, 0.25, -0.3, -0.3)],
                   horn=(11.0, 6.0, 3.6, 5.0, -35)),
}


def isle_rim(c, a):
    """Radius of the lid at an angle; works for numbers and arrays."""
    w, s = c["waves"], c["seed"]
    r = c["rx"] * c["ry"] / np.sqrt((c["ry"] * np.cos(a)) ** 2 + (c["rx"] * np.sin(a)) ** 2)
    r = r * (0.97 + w[0] * np.sin(2 * a + s) + w[1] * np.sin(3 * a + 1.7 * s) + w[2] * np.sin(7 * a + 2.3 * s) + 0.6 * w[2] * np.sin(11 * a + s))
    if "notch" in c:
        off = np.abs((a - math.radians(c["notch"]) + math.pi) % TAU - math.pi)
        r = r - 2.0 * np.exp(-((off / 0.13) ** 2))
    return r


def isle_brook(c):
    """Spring and the way to the notch, as points."""
    a = math.radians(c["notch"])
    d, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    far = float(isle_rim(c, np.array(a)))
    return [-d * 1.0, d * far * 0.25 + s * 1.2, d * far * 0.5 - s * 0.2, d * far * 0.75 - s * 0.7, d * far * 1.02]


def isle_top(c, x, y):
    """Height of the turf."""
    a, r = np.arctan2(y, x), np.hypot(x, y)
    t = np.clip(r / isle_rim(c, a), 0, 1.2)
    z = c["dome"] * np.clip(1 - t**2.2, 0, 1) + 0.16 * np.sin(x * 0.45 + c["seed"]) * np.cos(y * 0.5) * np.clip(1.2 - t, 0, 1)
    if "notch" in c:
        pts = isle_brook(c)
        near = np.full(np.shape(x), 99.0)
        for p, q in zip(pts, pts[1:]):
            ex, ey = q.x - p.x, q.y - p.y
            s = np.clip(((x - p.x) * ex + (y - p.y) * ey) / (ex * ex + ey * ey), 0, 1)
            near = np.minimum(near, np.hypot(x - p.x - s * ex, y - p.y - s * ey))
        near = np.minimum(near, np.maximum(np.hypot(x - pts[0].x, y - pts[0].y) - 1.5, 0))
        z = z - 0.85 * np.exp(-((near / 1.05) ** 2))
    return z


def isle_field(c, strata):
    def field(p):
        x, y, z, h = p[..., 0], p[..., 1], p[..., 2], strata.height(p)
        a, r = np.arctan2(y, x), np.hypot(x, y)
        rim = isle_rim(c, a) - 0.1
        top = isle_top(c, x, y) - 0.45
        down = np.clip(-z - 1.6, 0, 20)
        lid = np.maximum(r - rim + down * 0.6 + 1.3 * geo.noise(p, 5, c["seed"]), -z - c["lid"] - 2.2 * geo.noise(p * np.array([1, 1, 0.2], np.float32), 7, c["seed"] + 1))
        d = lid
        for i, (bx, by, half, deep, wall, tx, ty) in enumerate(c["blocks"]):
            rng, planes = random.Random(c["seed"] * 31 + i), []
            for q in range(7):
                b = q / 7 * TAU + rng.uniform(-0.25, 0.25)
                n = (math.cos(b), math.sin(b))
                f = half * rng.uniform(0.82, 1.12)
                planes.append(((*n, -wall * rng.uniform(0.5, 1.6)), (bx + n[0] * f, by + n[1] * f, -deep * 0.45)))
            planes.append(((tx, ty, -1), (bx, by, -deep * 0.9)))
            planes.append(((-tx * 1.6 + 0.15, -ty * 1.6 + 0.2, -1), (bx - tx * half * 0.5, by - ty * half * 0.5, -deep * 0.86)))
            d = np.minimum(d, geo.hew(p, planes, 0.15))
        d = np.maximum(d, r - rim + 0.3)  # the lid leans over everything
        rough = geo.step(0.9, 2.2, top - z)
        d = d + (strata.eaten(p, h) + strata.blocks(np.arctan2(y, x) * 8.5, h, (2.6, 7), 0.9)) * rough
        d = np.maximum(d, z - top)
        if "horn" in c:
            hx, hy, half, high, yaw = c["horn"]
            e = geo.hew(p, [(((math.cos(math.radians(yaw + b))), math.sin(math.radians(yaw + b)), lean), (hx + math.cos(math.radians(yaw + b)) * half * f, hy + math.sin(math.radians(yaw + b)) * half * f, 0)) for b, f, lean in ((0, 1, 0.3), (62, 0.8, 0.2), (118, 0.9, 0.34), (180, 1.1, 0.5), (243, 0.75, 0.2), (300, 0.8, 0.12))]
                        + [((0.35, 0.1, 1), (hx, hy, high)), ((-0.5, -0.2, 1), (hx, hy, high * 0.93)), ((0, 0, -1), (hx, hy, -3))], 0.12)
            d = np.minimum(d, e + 0.5 * strata.eaten(p, h))
        return d

    return field


def isle_strata(c):
    return beds(-c["blocks"][0][3] - 6, 9, c["dip"], c["seed"], [(3.0, 0.2, 1.3), (-5.5, -0.15, -1.1)], 0.9, 0.5, (1.2, 3.2))


def isle_box(c):
    deep = max(b[3] for b in c["blocks"])
    return (-c["rx"] * 1.2, -c["ry"] * 1.2, -deep - 2.5), (c["rx"] * 1.2, c["ry"] * 1.2, 6.5)


def isle_turf(c, rng, sides=84):
    """The green lid: its lip is thicker than the rock below is wide, tongues of turf hang over."""
    shares = [0.0, 0.14, 0.28, 0.42, 0.56, 0.69, 0.8, 0.89, 0.96, 1.0]
    jag = [rng.uniform(-0.28, 0.32) for _ in range(sides)]
    hangs = [0.55 + 0.9 * max(0, noise.noise(V((math.cos(i / sides * TAU) * 3.1, math.sin(i / sides * TAU) * 3.1, c["seed"])))) * 2 + rng.uniform(0, 0.35) for i in range(sides)]
    verts, faces, paints = [], [], []
    green, dry, moss = fl.C["grass"], fl.C["dry"], fl.C["moss"]
    for i in range(sides):
        a = i / sides * TAU
        rim = float(isle_rim(c, np.array(a)))
        for j, t in enumerate(shares):
            r = rim * t + jag[i] * t**6
            x, y = math.cos(a) * r, math.sin(a) * r
            verts.append(V((x, y, float(isle_top(c, np.array(x), np.array(y))))))
            n1, n2 = noise.noise(V((x, y, c["seed"])) * 0.16), noise.noise(V((x, y, c["seed"] + 5)) * 0.5)
            tone = mix(mix(green, fl.C["olive"], 0.45 + 0.5 * n1), dry, min(max(n2 * 1.1 + n1 * 0.6 - 0.25, 0), 0.5))
            paints.append(mix(tone, moss, 0.45 * t**5))
        edge = verts[-1]
        out = V((math.cos(a), math.sin(a), 0))
        for push, drop, tone in ((0.3, 0.32, mix(green, moss, 0.5)), (0.22, hangs[i], moss), (-0.5, hangs[i] * 0.75, mix(moss, C["earth"], 0.6))):
            verts.append(edge + out * push - UP * drop)
            paints.append(tone)
    m = len(shares) + 3
    for i in range(sides):
        e = (i + 1) % sides
        faces.append((i * m, i * m + 1, e * m + 1))
        for j in range(1, m - 1):
            faces.append((i * m + j, i * m + j + 1, e * m + j + 1, e * m + j))
    bm = bmesh.new()
    points = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([points[q] for q in f])
    ob = k._object("Turf", bm, green)
    k._paint(ob, paints)
    _weld(ob)
    return k.finish(ob, shade=0.35, shade_color=SHADE, light=0.04, ground=0.0, reach=3, mottled=0.04, smooth_angle=65)


def _weld(ob):
    """Joins the points of the middle; the colour stays with the point."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v.co.xy.length < 0.01], dist=0.05)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    if sum(f.normal.z * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def vine(leaves, p, out, long, rng):
    """Creeper that hangs over an edge: thin stem, small leaves on both sides that get smaller to the tip."""
    n = max(int(long / 0.9), 3)
    bend = V((-out.y, out.x, 0)) * rng.uniform(-0.12, 0.12)
    pts = [p - out * 0.7 + UP * 0.25, p + out * 0.25 - UP * 0.05]
    pts += [p + out * (0.32 + 0.1 * math.sin(i * 1.3 + long)) - UP * long * i / n + bend * long * (i / n) ** 2 for i in range(1, n + 1)]
    leaves.stick([(q, 0.075 * (1 - 0.7 * i / len(pts))) for i, q in enumerate(pts)], mix(fl.C["bark"], fl.C["moss"], 0.4))
    for i, q in enumerate(pts[1:]):
        t = i / len(pts)
        for s in (-1, 1):
            if rng.random() < 0.16:
                continue
            way = (V((-out.y, out.x, 0)) * s + out * 0.5 - UP * rng.uniform(0.3, 0.9)).normalized()
            size = (0.95 - 0.5 * t) * rng.uniform(0.75, 1.2)
            leaves.leaf(q - UP * (0.3 if s > 0 else 0), way, (out + UP * 0.4).normalized(), size, size * 0.62, fl.C["deep"], mix(fl.C["teal"], fl.C["olive"], rng.uniform(0.1, 0.7)), soft=0)


def isle(name):
    c = ISLES[name]
    rng = random.Random(c["seed"])
    strata = isle_strata(c)
    low, high = isle_box(c)
    deep = c["blocks"][0][3]
    quick = "--quick" in sys.argv
    # turf keeps the top; what is hidden below it goes away
    rock = geo.quarry(isle_field(c, strata), strata, low, high, 0.4 if quick else 0.27, 3200 if quick else 4800, lambda q: isle_hidden(c, q), c["seed"], lambda p: geo.growth(c["seed"])(p) + np.where(p[:, 2] > 0.2, 9, 0.1), relax=1, grain=1.6, reach=5, ground=0.0)
    tree = k._tree_of(rock)
    grass = isle_turf(c, rng)
    wood, leaves = [], skin_of(c["seed"])
    spots = []
    for i, (x, y, half, d, *_) in enumerate(c["blocks"]):
        spots.append((x + rng.uniform(-0.3, 0.3) * half, y + rng.uniform(-0.3, 0.3) * half, -40, (5.5 if i == 0 else 3.6) * rng.uniform(0.8, 1.3), 4 if i == 0 else rng.choice((2, 3))))
    wood += hanging_roots(tree, spots, rng)
    for i in range(7):  # roots come out under the turf and run down the face
        a = i / 7 * TAU + rng.uniform(-0.3, 0.3)
        d, pts, long, turn = fl.polar(a), [], rng.uniform(3.5, 8.5), rng.uniform(-0.05, 0.05)
        for j in range(7):
            e = fl.polar(a + turn * j + 0.05 * math.sin(j * 2 + i))
            z = -0.7 - long * j / 6
            p, n = hit(tree, e * (c["rx"] * 1.4) + UP * z, -e, c["rx"] * 1.4)
            if p is None or pts and (p - pts[-1]).length > 3.2:
                break
            pts.append(p + n * 0.06)
        if len(pts) > 3:
            wood += root(pts, rng.uniform(0.24, 0.36), rng, i * 3, tip=0.2)
            if len(pts) > 5:
                q = pts[3]
                s = V((-d.y, d.x, 0)) * rng.choice((-1, 1))
                wood += root([q, q + s * 0.7 - UP * 0.8 + d * 0.1, q + s * 1.1 - UP * 2.2 + d * 0.2], 0.12, rng, i, sides=4)
    notch = math.radians(c.get("notch", 9999))
    for group in range(6):  # creepers hang in groups, between them the edge stays clear
        a0 = group / 6 * TAU + rng.uniform(-0.4, 0.4)
        longest = rng.uniform(4, 10.5)
        for i in range(rng.randint(3, 5)):
            a = a0 + (i - 2) * 0.085 + rng.uniform(-0.03, 0.03)
            if "notch" in c and abs((a - notch + math.pi) % TAU - math.pi) < 0.2:
                continue
            d = fl.polar(a)
            r = float(isle_rim(c, np.array(a))) + 0.3
            q = d * r
            q.z = float(isle_top(c, np.array(q.x), np.array(q.y))) - 0.1
            vine(leaves, q, d, longest * rng.uniform(0.35, 1.0), rng)
    for i in range(16):
        a, z = rng.uniform(0, TAU), -rng.uniform(0.25, 0.8) * deep
        d = fl.polar(a)
        p, n = hit(tree, d * 30 + UP * z, -d, 30)
        if p is None:
            continue
        up, _ = hit(tree, p + d * 0.6 - UP * 2, UP, 8)
        if i % 2 and up is not None:
            moss_at(leaves, up, rng.uniform(1.5, 4), 5)
        else:
            fern_at(leaves, p, n, rng.uniform(1.3, 2.1), rng, 4)
    for i in range(15):  # tufts at the edge only, the middle is left for the plants of the game
        a = rng.uniform(0, TAU)
        r = float(isle_rim(c, np.array(a))) * rng.uniform(0.84, 0.97)
        x, y = math.cos(a) * r, math.sin(a) * r
        tuft_at(leaves, (x, y, float(isle_top(c, np.array(x), np.array(y)))), rng, rng.uniform(0.9, 1.7), rng.randint(5, 8))
    out = {ROCK: rock, GRASS: grass}
    if "notch" in c:
        out[WATER], stones = isle_spring(c, rng)
        out[ROCK] = k.keep([rock, geo.gather(stones, 1.5, ground=0.0)], "Rock")
    out[WOOD] = done(wood, reach=1.5, ground=0.0)[WOOD]
    out[LEAVES] = leaves.object("Leaves")
    return out


def isle_hidden(c, q):
    """Top of the rock under the turf, with a margin at the edge."""
    r = np.hypot(q[:, 0], q[:, 1])
    hidden = (r < isle_rim(c, np.arctan2(q[:, 1], q[:, 0])) - 1.6) & (np.abs(q[:, 2] - isle_top(c, q[:, 0], q[:, 1]) + 0.45) < 0.3)
    if "horn" in c:
        hidden &= np.hypot(q[:, 0] - c["horn"][0], q[:, 1] - c["horn"][1]) > c["horn"][2] * 1.9
    return hidden


def isle_spring(c, rng):
    """Clear water on dark ground, a thread of it finds the notch."""
    pts = isle_brook(c)
    high = lambda p: float(isle_top(c, np.array(p.x), np.array(p.y)))
    pool, deep = rgb(70, 112, 112), rgb(38, 66, 70)
    level = high(pts[0]) + 0.42
    ring = [pts[0] + fl.polar(i / 14 * TAU) * (2.1 + 0.3 * math.sin(i * 2.1)) for i in range(14)]
    verts = [V((pts[0].x, pts[0].y, level))] + [V((p.x, p.y, level)) for p in ring]
    parts = [make(verts, [(0, i + 1, (i + 1) % 14 + 1) for i in range(14)], pool, [deep] + [pool] * 14, face_out=(0, 0, 1))]
    path = k.curve([tuple(p) for p in pts], 6)
    rows = []
    for i, p in enumerate(path):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        s = V((-(b[1] - a[1]), b[0] - a[0], 0)).normalized()
        z = min(level, high(V(p[:3])) + 0.36)
        rows.append([V((p[0], p[1], z)) + s * w * (0.62 + 0.12 * math.sin(i * 1.7)) for w in (-1, 0, 1)])
    rows.append([q + (V(path[-1][:3]) - V(path[-2][:3])).normalized() * 0.5 - UP * 0.5 for q in rows[-1]])
    n = len(rows)
    parts.append(make([q for r in rows for q in r], [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(n - 1) for j in (0, 1)], pool, [mix(pool, geo.FOAM, 0.35 * (i > n - 4)) if j != 1 else mix(deep, pool, i / n) for i in range(n) for j in range(3)], face_out=(0, 0, 1)))
    water = k.keep(parts, "Water")
    stones = []
    for i in range(11):
        a = i / 11 * TAU + rng.uniform(-0.15, 0.15)
        p = pts[0] + fl.polar(a) * 2.45
        if (pts[1] - pts[0]).normalized().dot(fl.polar(a)) > 0.85:
            continue
        r = rng.uniform(0.7, 1.5)
        stones.append(pebble((p.x, p.y, high(p) + r * 0.12), (r * 1.3, r, r * 0.8), None, i + 60, None, level + 0.1, 0.05))
    for i, p in enumerate(path[5:], 5):
        for s in (-1, 1):
            if rng.random() < 0.45:
                a, b = path[i - 1], path[min(i + 1, len(path) - 1)]
                d = V((-(b[1] - a[1]), b[0] - a[0], 0)).normalized() * s * rng.uniform(1.0, 1.35)
                q, r = V(p[:3]) + d, rng.uniform(0.45, 1.0)
                stones.append(pebble((q.x, q.y, high(q) + r * 0.1), (r * 1.4, r, r * 0.8), None, i * 2 + s + 90, None, high(V(p[:3])) + 0.45, 0.05 if r > 0.7 else 0))
    return water, stones


def isle_far(name):
    c = ISLES[name]
    strata = isle_strata(c)
    return far_rock(isle_field(c, strata), strata, *isle_box(c), 0.7, 620, lambda p: np.where(p[:, 2] > -1.5, 1, -1))


def isle_a():
    """15 x 13, 18 deep, with a spring whose water leaves through a notch."""
    return isle("isle_a")


def isle_b():
    """13 x 12, 16 deep, a low outcrop at the back left."""
    return isle("isle_b")


def isle_c():
    """17 x 15, 22 deep, the high one over the falls, with a horn of rock at the back right; the middle stays free for the lift."""
    return isle("isle_c")


isle_a_far, isle_b_far, isle_c_far = (lambda: isle_far("isle_a")), (lambda: isle_far("isle_b")), (lambda: isle_far("isle_c"))


def isle_scene(folder, args):
    spots = {"isle_a": (0, 0, 40), "isle_b": (-34, 26, 52), "isle_c": (40, 24, 56)}
    for n, p in spots.items():
        place(n, folder, p)
    meadow(160)
    qt.studio()
    dummy((3, -4, 41.8))
    dummy((40, 20, 59))
    dummy((-6, -40, 0))
    frames(folder, "isle", {
        "below": ((-6, -62, 5), (3, 8, 41), 22, (1300, 900)),
        "a": ((-16, -40, 30), (0, 0, 34), 32, (1100, 900)),
        "b": ((-60, -8, 40), (-34, 26, 46), 32, (1100, 900)),
        "c": ((52, -30, 42), (40, 24, 48), 32, (1100, 900)),
        "top": ((-15, -23, 55), (0, 0, 41), 28, (1100, 800)),
        "topc": ((20, 2, 69), (41, 25, 58), 28, (1100, 800)),
        "far": ((10, -250, 20), (3, 10, 42), 70, (1300, 760)),
    }, args)
    if "--quick" in args:
        return
    shoot(folder / "isle_black", (10, -250, 20), (3, 10, 42), 70, (1100, 640), "black")
    shoot(folder / "isle_clay", (-16, -40, 30), (0, 0, 34), 32, (1100, 900), "clay")
    for n, p in spots.items():
        drop_model(n)
        far_piece(n, folder).location = p
    shoot(folder / "isle_lod", (10, -250, 20), (3, 10, 42), 70, (1300, 760))


# ---------------------------------------------------------------- steam vents

# What they are: hot springs that built their own basins, layer by layer; the big one has a bench all round its lowest pool, worn
# smooth by people who warm their hands there. Silhouette: a crooked stack of half bowls with a broken spout on top.

SINTER = "sinter"
ROBLOX[SINTER] = "Sandstone"
BONE, OCHRE, RUST_STONE, MINERAL = rgb(208, 196, 168), rgb(184, 140, 78), rgb(146, 88, 54), rgb(74, 140, 134)
# pools: x, y, radius, height of the lip, depth of the hollow
VENTS = {
    "steam_vent_a": dict(seed=3, size=(4.6, 4.6, 6.4), triangles=5200, mouth=(-0.35, 0.35, 0.62), foot=2.5,
                         pools=[(0.75, -1.55, 2.3, 1.5, 0.5), (-1.95, -0.7, 1.75, 2.25, 0.45), (1.85, 0.95, 1.85, 2.0, 0.45), (-0.9, 1.55, 1.95, 2.85, 0.45), (0.55, -0.15, 1.5, 3.3, 0.4), (-0.6, 0.35, 1.3, 4.45, 0.35), (-0.3, 0.45, 0.98, 5.55, 0.3),
                                (-2.35, -2.35, 1.15, 0.75, 0.3), (3.05, -0.85, 0.9, 0.95, 0.3), (2.45, 2.5, 1.15, 0.7, 0.3), (-2.85, 1.45, 1.05, 1.2, 0.3), (-0.6, 3.0, 0.95, 1.1, 0.3)]),
    "steam_vent_b": dict(seed=8, size=(3.1, 3.1, 3.4), triangles=3400, mouth=(0.05, 0.1, 0.42), foot=1.5,
                         pools=[(0.55, -0.95, 1.45, 1.05, 0.4), (-1.1, 0.1, 1.15, 1.45, 0.35), (0.8, 0.75, 1.15, 1.3, 0.35), (0.0, 0.05, 0.95, 2.05, 0.3), (0.0, 0.1, 0.7, 2.8, 0.25), (-1.4, -1.2, 0.72, 0.5, 0.2), (1.75, -0.1, 0.72, 0.7, 0.2), (-0.5, 1.55, 0.8, 0.75, 0.25)]),
}


def pool_edge(c, i, a):
    s = c["seed"] * 3 + i * 1.7
    return c["pools"][i][2] * (1 + 0.07 * np.sin(2 * a + s) + 0.06 * np.sin(3 * a + 2 * s) + 0.03 * np.sin(6 * a + s))


def steam_vent(name):
    c = VENTS[name]
    sx, sy, sz = c["size"]
    clay = geo.Clay((-sx, -sy, -0.5), (sx, sy, sz), 0.095)
    p = clay.p
    z = p[..., 2]
    high = max(q[3] for q in c["pools"])
    mx, my, mr = c["mouth"]
    d = np.hypot(p[..., 0], p[..., 1]) - np.interp(z, [-0.5, 0.3, high * 0.6, high], [c["foot"] * 1.25, c["foot"] * 1.05, mr * 2, mr * 1.1]).astype(np.float32)
    for i, (x, y, r, top, deep) in enumerate(c["pools"]):
        qx, qy = p[..., 0] - x, p[..., 1] - y
        a, far = np.arctan2(qy, qx), np.hypot(qx, qy)
        edge = pool_edge(c, i, a)
        lip = top + 0.07 * np.sin(4 * a + i) + 0.05 * geo.noise(p, 0.8, i)
        below = np.clip(lip - z, 0, 9)
        curtain = 0.05 * np.sin(a * (9 + 5 * r) + 2 * np.sin(a * 3 + i)) * geo.step(0.15, 0.6, below)
        wall = far - edge - 0.24 * below**0.8 + 0.16 * np.exp(-(((below - 0.34) / 0.16) ** 2)) + curtain
        bowl = geo.smax(wall * 0.95, z - lip, 0.16)
        hollow = np.maximum(far - edge + 0.27, lip - deep - z)
        d = np.minimum(d, geo.smax(bowl, -hollow, 0.12))
    d = np.maximum(d, mr * (1 + 0.15 * np.sin(3 * np.arctan2(p[..., 1] - my, p[..., 0] - mx))) * np.interp(z, [high - 2.5, high - 1.5, high + 0.3], [0, 0.75, 1.15]) - np.hypot(p[..., 0] - mx, p[..., 1] - my))
    d = np.maximum(d, -geo.box(p, (mx + mr * 1.5, my - mr * 1.2, high + 0.12), (mr * 1.9, mr * 1.9, 0.9), geo.spin(12, -18, 30), 0.1))  # the spout has lost a piece
    d = np.maximum(d, -0.45 - z)
    ob = geo.calm(clay.mesh(d, c["triangles"], lambda q: q[:, 2] < -0.38, 1, name="Sinter"))
    edge_ = geo.edges_of(ob)

    def fn(q, n):
        out = np.tile(np.array(mix(OCHRE, RUST_STONE, 0.35), np.float32), (len(q), 1))
        t = geo.noise(q * np.array([1, 1, 0.12], np.float32), 0.55, 4)  # streaks run down
        out = geo.blend(out, np.array(BONE), np.clip(0.25 + t * 1.1, 0, 0.85))
        out = geo.blend(out, np.array(RUST_STONE), np.clip(geo.noise(q * np.array([1, 1, 0.15], np.float32), 0.9, 9) * 1.4 - 0.25, 0, 0.75))
        wet = np.zeros(len(q))
        for i, (x, y, r, top, deep) in enumerate(c["pools"]):
            far = np.hypot(q[:, 0] - x, q[:, 1] - y)
            rim = pool_edge(c, i, np.arctan2(q[:, 1] - y, q[:, 0] - x))
            at_lip = np.exp(-(((q[:, 2] - top) / 0.16) ** 2)) * geo.step(rim + 0.35, rim, far) * geo.step(rim - 0.5, rim - 0.25, far)
            out = geo.blend(out, np.array(BONE) * 1.08, np.clip(at_lip * 1.1, 0, 0.95))
            wet = np.maximum(wet, geo.step(rim - 0.12, rim - 0.3, far) * (q[:, 2] < top - 0.1) * (q[:, 2] > top - deep - 0.3))
        out = geo.blend(out, np.array(mix(MINERAL, BONE, 0.25)), wet * 0.9)
        out = geo.blend(out, np.array(mix(OCHRE, C["earth"], 0.55)), geo.step(0.55, -0.1, q[:, 2] + 0.25 * t) * 0.8)
        out = geo.blend(out, out * 0.6, np.clip(-edge_ * 1.8, 0, 1) * 0.7)
        throat = np.hypot(q[:, 0] - mx, q[:, 1] - my) < mr * 1.25
        return np.where((throat & (q[:, 2] < high - 0.35) & (q[:, 2] > high - 3))[:, None], np.array(mix(C["soot"], MINERAL, 0.15)), out)

    geo.paint(ob, fn)
    stones = [pebble((math.cos(a) * r * sx, math.sin(a) * r * sy, 0.02), (w, w * 0.8, w * 0.55), None, i + 5, mix(BONE, OCHRE, 0.5), None, 0) for i, (a, r, w) in enumerate(((0.6, 0.86, 0.6), (2.2, 0.88, 0.45), (3.9, 0.9, 0.7), (5.3, 0.93, 0.4)))]
    ob = k.finish(k.keep([ob] + stones, "Sinter"), shade=0.5, shade_color=(0.5, 0.42, 0.42), light=0.04, ground=0.0, reach=1.2, mottled=0.03, smooth_angle=44)
    sheets = []
    for i, (x, y, r, top, deep) in enumerate(c["pools"]):
        if math.hypot(x - mx, y - my) < 0.2 and r < mr * 2:
            continue
        n = 16
        ring = [V((x + math.cos(a) * (float(pool_edge(c, i, np.array(a))) - 0.2) * f, y + math.sin(a) * (float(pool_edge(c, i, np.array(a))) - 0.2) * f, top - 0.17)) for f in (0.55, 1) for a in (q / n * TAU for q in range(n))]
        pool, deep_ = rgb(108, 168, 158), rgb(46, 112, 116)
        faces = [(0, q + 1, (q + 1) % n + 1) for q in range(n)] + [(q + 1, q + n + 1, (q + 1) % n + n + 1, (q + 1) % n + 1) for q in range(n)]
        sheets.append(make([V((x, y, top - 0.17))] + ring, faces, pool, [deep_] + [mix(deep_, pool, 0.45)] * n + [mix(pool, BONE, 0.3)] * n, face_out=(0, 0, 1)))
    return {SINTER: ob, WATER: k.keep(sheets, "Water")}


def steam_vent_a():
    """8 wide, 6 high."""
    return steam_vent("steam_vent_a")


def steam_vent_b():
    """5 wide, 3 high."""
    return steam_vent("steam_vent_b")


# ---------------------------------------------------------------- the gauge station

# What it is: two researchers measure here how much water the upper pool gives every hour; the same water turns a cup wheel that
# feeds the cabinet. The cable goes down the cliff to the grotto.
# Silhouette: a box on raking legs over the edge, a canvas roof that rises to the front, and far out to one side a wheel on a boom that hangs from a mast.

DK = 3.0  # top of the deck
DX, DY0, DY1 = 7.0, -8.0, 4.0
HUB = V((-13.4, -5.0, 3.7))
MAST = V((-6.3, -4.2, DK))


def pipe_rail(points, rng, high=3.4, skip=()):
    """Researchers' rail: steel posts, one pipe on top, two cables, corner posts orange."""
    parts, points = [], [V(p) for p in points]
    for i, p in enumerate(points):
        corner = 0 < i < len(points) - 1 and abs((points[i] - points[i - 1]).normalized().dot((points[i + 1] - p).normalized())) < 0.5
        parts.append(rod(p - UP * 0.5, p + UP * high, 0.13, C["paint"] if corner else C["steel"], 6))
        parts.append(box(p + UP * 0.06, (0.5, 0.5, 0.12), C["metal_dark"], bevel=0))
    for i, (a, b) in enumerate(zip(points, points[1:])):
        if i in skip:
            continue
        parts.append(rod(a + UP * (high - 0.1), b + UP * (high - 0.1), 0.11, tint(C["metal"], rng, 0.1), 6))
        for h in (1.15, 2.25):
            parts.append(rod(a + UP * h, b + UP * h, 0.05, C["metal_dark"], 3))
    return mat(METAL, parts)


def gauge_station():
    rng = random.Random(61)
    parts, wood, cloths, glow = [], [], [], []
    dark, steel, bone = C["metal_dark"], C["steel"], C["metal"]
    zf = DK - 0.62
    # frame under the deck
    for y in (DY0 + 0.3, -2.0, DY1 - 0.3):
        parts.append(beam((-DX - 0.2, y, zf), (DX + 0.2, y, zf), 0.45, dark, 0.7, bevel=0.05))
    for x in (-DX + 0.3, -2.4, 2.4, DX - 0.3):
        parts.append(beam((x, DY0, zf + 0.02), (x, DY1, zf + 0.02), 0.36, dark, 0.55, bevel=0.04))
    # legs: short at the back, raking over the edge in front
    for s in (-1, 1):
        x = s * (DX - 0.9)
        parts += [rod((x, DY1 - 0.5, -1.0), (x, DY1 - 0.5, zf), 0.26, steel, 8), rod((x, -0.4, -1.6), (x, -0.4, zf), 0.26, steel, 8)]
        foot, head = V((x - s * 0.8, -2.0, -7.6)), V((x, DY0 + 0.7, zf - 0.2))
        parts += [rod(foot, head, 0.3, steel, 8), rod(foot + UP * 0.3, (x, -2.1, zf), 0.2, steel, 7), beam(foot.lerp(head, 0.52), (x, -1.0, -1.1), 0.24, dark, bevel=0), beam(foot.lerp(head, 0.52), (x, -2.1, zf), 0.2, dark, bevel=0)]
        parts += [box(foot + V((0, 0.35, 0.1)), (1.5, 0.5, 2.2), dark, (-8, 0, 0), bevel=0.06), *bolts([foot + V((u, 0.05, v)) for u in (-0.5, 0.5) for v in (-0.6, 0.8)], (0, -1, 0), 0.14)]
        for y in (DY1 - 0.5, -0.4):
            parts += [box((x, y, 0.05 if y > 0 else -0.45), (1.3, 1.3, 0.24), dark, (0, 0, 6 * s), bevel=0.05), *bolts([(x + u, y + v, 0.18 if y > 0 else -0.32) for u in (-0.45, 0.45) for v in (-0.45, 0.45)], UP, 0.11)]
        ring = foot.lerp(head, 0.9)
        parts.append(rod(ring - (head - foot).normalized() * 0.3, ring + (head - foot).normalized() * 0.3, 0.37, C["paint"], 8))
    for a, b in (((-DX + 1.7, -2.0, -7.2), (DX - 1.3, DY0 + 1.3, zf - 0.7)), ((DX - 1.7, -2.0, -7.2), (-DX + 1.3, DY0 + 1.3, zf - 0.7))):
        parts.append(qt.cable(a, b, 0, 0.08, steel, 4))
        parts += qt.turnbuckle(a, b, 0.2)
    # deck: grating panels in front, where the water sprays; boards behind, they came later
    for i in range(4):
        for j in range(2):
            x0, x1 = -DX + i * 2 * DX / 4 + 0.04, -DX + (i + 1) * 2 * DX / 4 - 0.04
            y0, y1 = DY0 + j * 3.1 + 0.04, DY0 + (j + 1) * 3.1 - 0.04
            tone = tint(mix(bone, dark, 0.45 if (i + j) % 3 else 0.6), rng, 0.06)
            parts.append(box(((x0 + x1) / 2, (y0 + y1) / 2, DK - 0.12), (x1 - x0, y1 - y0, 0.24), tone, bevel=0.04, edge=True))
            for q in range(5):
                parts.append(box(((x0 + x1) / 2, y0 + (q + 0.5) * (y1 - y0) / 5, DK + 0.015), (x1 - x0 - 0.5, 0.22, 0.05), mix(tone, dark, 0.45), bevel=0))
    n = 13
    for i in range(n):
        w = 2 * DX / n
        u = -DX + (i + 0.5) * w
        wood.append(qt.plank((u, (-1.8 + DY1) / 2, DK - 0.14), (w - 0.07, DY1 + 1.8 + rng.choice((0, 0.15, -0.2)), 0.28), rng, color=mix(C["canvas"], C["bark"], 0.15) if i == 4 else None))
    # steps at the back
    for i in range(4):
        z = DK * (i + 0.5) / 4.0
        y = DY1 + 3.5 - i * 0.95
        wood.append(qt.plank((3.6, y, z + 0.05), (3.6, 1.05, 0.26), rng))
    for s in (-1, 1):
        parts.append(beam((3.6 + s * 1.65, DY1 + 4.0, -0.15), (3.6 + s * 1.65, DY1, DK - 0.5), 0.2, dark, 0.7, bevel=0))
    parts += pipe_rail([(1.5, DY1 - 0.25, DK), (-2.4, DY1 - 0.25, DK), (-DX + 0.25, DY1 - 0.25, DK), (-DX + 0.25, 0.2, DK), (-DX + 0.25, -4.0, DK), (-DX + 0.25, DY0 + 0.25, DK), (-2.4, DY0 + 0.25, DK), (2.4, DY0 + 0.25, DK), (DX - 0.25, DY0 + 0.25, DK), (DX - 0.25, -4.0, DK), (DX - 0.25, 0.2, DK), (DX - 0.25, DY1 - 0.25, DK), (5.7, DY1 - 0.25, DK)], rng)
    parts.append(box((0, DY0 + 0.06, DK + 0.2), (2 * DX, 0.1, 0.42), C["paint"], bevel=0))  # toe board
    # ladder down to the foot of the legs
    for s in (-1, 1):
        parts.append(rod((DX + 0.25, -3.2 + s * 0.7, DK + 3.0), (DX + 0.25, -3.2 + s * 0.7, -7.0), 0.09, steel, 5))
    for i in range(10):
        parts.append(rod((DX + 0.25, -3.9, -6.6 + i), (DX + 0.25, -2.5, -6.6 + i), 0.07, bone, 5))
    for z in (-5.6, 0.2):
        parts.append(rod((DX + 0.25, -3.2, z), (DX - 1.0, -2.2, z), 0.09, dark, 5))
    parts += gauge_roof(rng, cloths)
    gauge_cabinet(rng, parts, wood, cloths, glow)
    gauge_boom(rng, parts, cloths, glow)
    # staff gauge: how high the pool stands today
    parts += [beam((-DX - 1.3, 2.2, -1.5), (-DX - 1.3, 2.2, 5.2), 0.5, bone, 0.16, bevel=0), rod((-DX - 1.3, 2.35, -1.6), (-DX - 1.3, 2.35, 5.5), 0.1, dark, 5), rod((-DX - 1.3, 2.35, 3.2), (-DX + 0.2, 2.35, 3.0), 0.07, dark, 4)]
    for i in range(13):
        parts.append(box((-DX - 1.3 + (0.1 if i % 4 else 0.0), 2.10, -1.0 + i * 0.48), (0.28 if i % 4 else 0.48, 0.05, 0.09 if i % 4 else 0.16), C["soot"] if i % 4 else C["paint"], bevel=0))
    return done([_kind(x, METAL) for x in o.flat([parts, wood, cloths, glow])], reach=2.2, ground=0.0)


def _kind(ob, other):
    if not ob.get("mat"):
        ob["mat"] = other
    return ob


def gauge_roof(rng, cloths):
    """Canvas over four posts, higher in front; the side to the spray has a curtain, half rolled up."""
    steel, parts = C["steel"], []
    high = lambda x, y: 9.0 + (2.6 - y) * 0.42 + 0.35 * math.cos(x / 5.6 * math.pi / 2)
    for s in (-1, 1):
        for y in (2.6, -5.4):
            parts.append(rod((s * 5.0, y, DK), (s * 5.2, y, high(5.2, y) - 0.12), 0.15, steel, 7))
        parts.append(rod((s * 5.2, 3.4, high(5.2, 3.4) - 0.12), (s * 5.2, -6.6, high(5.2, -6.6) - 0.12), 0.12, steel, 6))
        parts.append(rod((s * 5.1, -2.2, DK + 4.3), (s * 5.2, -5.3, high(5.2, -5.4) - 0.5), 0.09, C["metal_dark"], 5))
    for y in (3.0, -1.4, -6.2):
        parts.append(tube([(x, y, high(x, y) - 0.14) for x in (-5.4, -2.7, 0, 2.7, 5.4)], 0.11, steel, 6, 1))
    rows = []
    for i in range(13):
        x = -6.1 + 12.2 * i / 12
        row = []
        for j in range(9):
            y = 3.9 - 10.9 * j / 8
            sag = 0.28 * math.sin(math.pi * ((j * 1.0) % 4) / 4) * (0.6 + 0.4 * math.cos(i * 1.1))
            drop = 0.45 * max(abs(x) - 5.3, 0) + (0.5 if j == 0 else 0) * (0.6 + 0.4 * math.sin(i * 1.9)) + (0.35 if j == 8 else 0) * (0.6 + 0.4 * math.cos(i * 1.7))
            row.append((x, y, high(x, y) - sag - drop))
        rows.append(row)
    base = mix(C["canvas"], BONE, 0.3)
    cloths += qt.sheets(rows, [base, tint(base, rng, 0.05), mix(base, C["bark"], 0.1), base, C["paint"], mix(base, C["bark"], 0.06)], 0.1)
    side = [[(5.35 + 0.16 * math.sin(i * 1.5 + j), 2.4 - 4.2 * i / 8, high(5.2, 2.4 - 4.2 * i / 8) - 0.15 - (3.3 + 0.2 * math.sin(i)) * j / 4) for j in range(5)] for i in range(9)]
    cloths += qt.sheets(side, [mix(base, C["earth"], 0.12), mix(base, C["bark"], 0.15)], 0.08)
    for x, y in ((-6.0, 3.8), (6.0, 3.8), (-6.0, -6.9), (6.0, -6.9)):
        cloths.append(mat(FABRIC, rod((x, y, high(x, y) - 0.45), (x * 1.13, 3.7 if y > 0 else -7.7, DK + 3.3), 0.045, ROPE, 4))[0])
    return parts


def gauge_cabinet(rng, parts, wood, cloths, glow):
    """Instrument cabinet, recorder on a bench, chair of crates, lamp."""
    dark, bone = C["metal_dark"], C["metal"]
    x, y = -2.6, 1.9
    parts += [box((x, y, DK + 0.25), (4.2, 1.9, 0.5), dark, bevel=0.06), box((x, y, DK + 2.9), (4.0, 1.7, 4.9), bone, bevel=0.1, edge=True), box((x, y, DK + 5.45), (4.3, 2.0, 0.24), C["paint"], bevel=0.06)]
    f = y - 0.86
    parts += [box((x - 1.0, f, DK + 3.9), (1.7, 0.1, 1.9), dark, bevel=0.0), box((x + 1.0, f, DK + 3.0), (1.7, 0.1, 4.0), mix(bone, dark, 0.15), bevel=0.0, edge=True)]
    glow += mat(GLOW, [make([(x - 1.7, f - 0.06, DK + 3.25), (x - 0.35, f - 0.06, DK + 3.25), (x - 0.35, f - 0.06, DK + 4.6), (x - 1.7, f - 0.06, DK + 4.6)], [(0, 1, 2, 3)], mix(C["glow"], C["teal_deep"], 0.6), face_out=(0, -1, 0))])
    line = [(x - 1.62 + 0.13 * i, f - 0.09, DK + 3.7 + 0.3 * math.sin(i * 1.3) * math.cos(i * 0.5)) for i in range(10)]
    glow += mat(GLOW, [tube(line, 0.03, C["glow"], 3, 1)])
    for i in range(3):
        parts += [rod((x - 1.5 + i * 0.5, f - 0.02, DK + 2.45), (x - 1.5 + i * 0.5, f - 0.16, DK + 2.45), 0.14, C["soot"] if i else C["paint"], 8)]
    parts += [box((x + 1.0, f - 0.07, DK + 4.1 - 0.9 * i), (1.3, 0.08, 0.12), dark, bevel=0) for i in range(4)] + o.put(o.louvre(1.5, 1.0, 4, bone), (x - 1.0, f - 0.02, DK + 1.35))
    # bench with the chart recorder and sample bottles
    bx, by = 2.9, -4.9
    wood += [qt.plank((bx, by + 0.28 * i, DK + 2.75), (4.4, 0.27, 0.16), rng) for i in (-2, -1, 0, 1, 2)]
    parts += [rod((bx + u, by + v, DK), (bx + u * 0.95, by + v, DK + 2.68), 0.08, C["steel"], 5) for u in (-2.0, 2.0) for v in (-0.5, 0.5)]
    parts += [box((bx - 0.9, by, DK + 3.2), (1.5, 1.0, 0.75), mix(bone, dark, 0.2), bevel=0.08, edge=True), rod((bx - 1.45, by, DK + 3.75), (bx - 0.35, by, DK + 3.75), 0.3, BONE, 9)]
    parts += [put(lathe([(0.17, 0), (0.17, 0.45), (0.07, 0.55), (0.07, 0.68)], C["teal"], 7, [C["teal_deep"], C["teal"], C["metal"], C["metal"]]), (bx + 0.5 + 0.42 * i, by + 0.18 * (i % 2), DK + 2.83))[0] for i in range(4)]
    parts += [box((bx + 0.2, by + 2.0, DK + 0.62), (1.5, 1.3, 1.24), C["paint"], (0, 0, 14), bevel=0.08, edge=True)]
    cloths += mat(FABRIC, [box((bx + 0.2, by + 2.0, DK + 1.34), (1.35, 1.2, 0.2), C["canvas"], (0, 0, 14), bevel=0.06)])
    # coil of cable, and the line down the cliff
    coil = [lathe([(0.75, 0), (1.0, 0.1), (0.75, 0.2)], C["rubber"], 12) for _ in range(3)]
    for i, ob in enumerate(coil):
        put(ob, (5.5, 1.9 + 0.05 * i, DK + 0.02 + 0.19 * i))
    parts += coil
    start = V((x + 1.2, y + 0.9, DK + 0.6))
    run = [start, (1.2, 2.9, DK - 0.7), (1.0, -0.2, DK - 1.1), (0.9, -1.5, 0.0), (0.7, -2.1, -3.5), (0.9, -2.6, -8.0), (0.6, -3.1, -13.0), (0.8, -3.5, -17.0)]
    parts.append(tube([tuple(p) for p in run], 0.17, C["rubber"], 6, 3))
    parts.append(tube([(p[0] + 0.34, p[1], p[2]) for p in run], 0.1, C["paint"], 5, 3))
    for q, z in ((-1.9, -2.6), (-2.5, -7.4), (-2.9, -12.0), (-3.3, -16.2)):
        parts += [box((0.95, q - 0.12, z), (1.1, 0.16, 0.36), C["steel"], bevel=0), rod((0.95, q, z), (0.95, q + 1.3, z + 0.1), 0.09, dark, 5)]
    for ob in qt.lantern((1.6, -1.4, 10.35), 0.95):
        glow.append(ob)


def gauge_boom(rng, parts, cloths, glow):
    """Mast at the corner, a lattice boom that can be swung in; its end carries the axle of the cup wheel and the small generator."""
    dark, steel = C["metal_dark"], C["steel"]
    top = V((MAST.x, MAST.y, 16.0))
    parts += [rod(MAST - UP * 1.0, top, 0.24, steel, 8, end=0.14), rod(MAST + UP * 0.2, MAST + UP * 1.6, 0.36, C["paint"], 8), box(MAST + UP * 0.1, (1.2, 1.2, 0.2), dark, bevel=0)]
    a0, b0 = MAST + V((-0.3, 0, 1.4)), HUB + V((0.2, 0.95, 0.0))
    way = (b0 - a0).normalized()
    up = (UP - way * way.z).normalized()
    side = way.cross(up)
    n = 7
    long = (b0 - a0).length
    at = lambda i, k_: a0 + way * long * i / n + {0: up * (0.95 - 0.5 * i / n), 1: side * 0.42 - up * 0.25, 2: -side * 0.42 - up * 0.25}[k_]
    for k_ in range(3):
        parts.append(rod(at(0, k_), at(n, k_), 0.1, C["paint"] if k_ == 0 else steel, 5))
    for i in range(n):
        for k_ in (1, 2):
            parts.append(rod(at(i, 0), at(i + 1, k_), 0.055, steel, 3))
            parts.append(rod(at(i + 1, 0), at(i + 1, k_), 0.055, steel, 3))
        parts.append(rod(at(i, 1), at(i + 1, 2), 0.05, steel, 3))
    # fork with bearings; the wheel turns in front of it
    parts += [box(HUB + V((0.1, 1.25, 0.1)), (1.5, 1.0, 1.5), mix(C["metal"], dark, 0.25), bevel=0.12, edge=True), rod(HUB + V((0, 0.9, 0)), HUB + V((0, 0.35, 0)), 0.42, dark, 9), rod(HUB + V((0.1, 1.7, 0.1)), HUB + V((0.1, 2.3, 0.1)), 0.5, C["paint"], 9)]
    parts += [box(HUB + V((0.1, 1.25, 1.0)), (1.1, 0.7, 0.3), dark, bevel=0)]
    for z0, t in ((15.4, 1.0), (12.0, 0.55)):  # stays
        parts.append(rod((MAST.x, MAST.y, z0), a0 + way * long * t + up * 0.5, 0.055, dark, 4))
    for x, y in ((DX - 0.4, DY0 + 0.4), (DX - 0.4, DY1 - 0.4)):
        parts.append(rod((MAST.x, MAST.y, 15.2), (x, y, DK + 3.3), 0.05, dark, 4))
    parts.append(hang(at(n, 1), (MAST.x, MAST.y, 5.2), 0.9, 0.09, C["rubber"], 4, 8))
    parts.append(hang((MAST.x, MAST.y, 5.2), (-4.6, 1.9, DK + 5.0), 0.8, 0.09, C["rubber"], 4, 6))
    # wind and rain on the mast
    for i in range(3):
        d = fl.polar(i * TAU / 3 + 0.4)
        parts += [rod(top + UP * 0.2, top + UP * 0.2 + d * 0.95, 0.04, steel, 4), k.blob(top + UP * 0.2 + d * 1.0, (0.42, 0.42, 0.34), dark, detail=1, flat_below=0.4)]
    parts.append(rod(top, top + UP * 0.35, 0.1, dark, 6))
    parts += [rod((MAST.x, MAST.y, 13.6), (MAST.x + 1.5, MAST.y, 13.7), 0.06, steel, 4), put(lathe([(0.1, 0), (0.3, 0.12), (0.34, 0.9), (0.28, 0.9), (0.2, 0.3)], C["metal"], 8), (MAST.x + 1.5, MAST.y, 13.6))]
    glow += mat(GLOW, put(lathe([(0, 0), (0.17, 0.05), (0.17, 0.35), (0, 0.45)], C["lamp"], 6), (MAST.x, MAST.y, 16.35)))
    rag = [[(MAST.x - 0.1 - 1.9 * i / 4, MAST.y + 0.18 * math.sin(i * 1.7), 14.9 - 0.9 * j * (1 - 0.14 * i) - 0.1 * i) for j in range(2)] for i in range(5)]
    cloths += mat(FABRIC, cloth(rag, 0.05, C["paint"], lambda t, u: mix(C["paint"], C["canvas"], 0.35 * t)))


def gauge_station_wheel():
    """Cup wheel, axis along Y, origin on the axle: two rims, bent spokes, eleven cups; one of them is new."""
    rng = random.Random(62)
    parts, r, n = [], 2.55, 11
    for y in (-0.55, 0.3):
        parts.append(tube([(math.cos(i / 22 * TAU) * r, y, math.sin(i / 22 * TAU) * r) for i in range(23)], 0.1, C["steel"], 5, 1))
    for i in range(n):
        a = i / n * TAU
        d, t = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        new = i == 4
        tone = C["paint"] if new else tint(mix(C["metal"], C["metal_dark"], 0.25), rng, 0.1)
        rows = [[d * (r - 0.2 + 0.95 * u) + t * (0.55 * math.sin(u * 2.4)) + V((0, y, 0)) + d * (0.16 * (1 - (y + 0.12) ** 2 * 2)) * (u > 0.9) for y in (-0.85, -0.5, -0.12, 0.26, 0.6)] for u in (0, 0.35, 0.7, 1.0)]
        parts.append(cloth(rows, 0.09, tone, lambda p, q, tone=tone: mix(tone, C["rust"], 0.5 * max(0, p - 0.55) + 0.12 * math.sin(q * 9 + i))))
        if i % 2 == 0 or i == n - 1:
            for y, e in ((-0.55, -0.5), (0.3, 0.25)):
                parts.append(rod(d * 0.25 + V((0, e * 0.6, 0)), d * r + V((0, y, 0)), 0.08, C["steel"], 4))
    parts += [rod((0, -0.95, 0), (0, 0.95, 0), 0.16, C["metal_dark"], 8), rod((0, -0.6, 0), (0, 0.35, 0), 0.42, C["metal_dark"], 10), rod((0, -0.75, 0), (0, -0.6, 0), 0.3, C["paint"], 8)]
    return done(mat(METAL, parts), reach=1.0, ground=0.0)


def gauge_station_far():
    """Deck, roof, legs, mast, boom and wheel in flat pieces."""
    dark, canvas = C["metal_dark"], mix(C["canvas"], BONE, 0.3)
    p = [box((0, -2, DK - 0.4), (14, 12, 0.8), mix(dark, C["metal"], 0.25), bevel=0), box((-2.6, 1.9, DK + 2.8), (4.2, 1.9, 5.4), C["metal"], bevel=0), box((0, -7.8, DK + 1.9), (14, 0.15, 0.2), C["steel"], bevel=0), box((0, -7.8, DK + 3.3), (14, 0.15, 0.25), C["steel"], bevel=0)]
    p.append(make([(x, y, 9.0 + (2.6 - y) * 0.42 + dz) for dz in (0, -0.3) for x, y in ((-6.1, 3.9), (6.1, 3.9), (6.1, -7), (-6.1, -7))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], canvas))
    for s in (-1, 1):
        p += [rod((s * 5.3, -2, -7.6), (s * 6.1, -7.3, DK - 0.8), 0.35, C["steel"], 4), rod((s * 6.1, 3.5, -1), (s * 6.1, 3.5, DK - 0.8), 0.3, C["steel"], 4), rod((s * 5.1, 2.6, DK), (s * 5.1, 2.6, 9), 0.2, C["steel"], 3), rod((s * 5.1, -5.4, DK), (s * 5.1, -5.4, 12.3), 0.2, C["steel"], 3)]
    p += [rod((MAST.x, MAST.y, DK), (MAST.x, MAST.y, 16.4), 0.26, C["steel"], 4), beam(MAST + UP * 1.8, HUB + V((0, 1, 0)), 0.9, mix(C["paint"], dark, 0.3), 0.7, bevel=0), rod((MAST.x, MAST.y, 15.4), HUB + V((0, 1, 0.4)), 0.1, dark, 3), box(HUB + V((0, 1.2, 0)), (1.5, 1.2, 1.6), C["metal"], bevel=0)]
    n = 11
    rim = [tuple(HUB + V((math.cos(i / (2 * n) * TAU) * (3.4 if i % 2 else 2.7), y, math.sin(i / (2 * n) * TAU) * (3.4 if i % 2 else 2.7)))) for y in (-0.6, 0.4) for i in range(2 * n)]
    inner = [tuple(HUB + V((math.cos(i / (2 * n) * TAU) * 2.3, y, math.sin(i / (2 * n) * TAU) * 2.3))) for y in (-0.6, 0.4) for i in range(2 * n)]
    m = 2 * n
    faces = [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [(i, (i + 1) % m, 2 * m + (i + 1) % m, 2 * m + i) for i in range(m)] + [(m + i, m + (i + 1) % m, 3 * m + (i + 1) % m, 3 * m + i) for i in range(m)] + [(2 * m + i, 2 * m + (i + 1) % m, 3 * m + (i + 1) % m, 3 * m + i) for i in range(m)]
    p.append(make(rim + inner, faces, mix(C["metal"], dark, 0.3)))
    p += [rod(HUB - V((math.cos(a), 0, math.sin(a))) * 2.5, HUB + V((math.cos(a), 0, math.sin(a))) * 2.5, 0.12, dark, 3) for a in (0.3, 1.35, 2.4)]
    return qt.one_mesh(p, 690, "Far")


def cliff_land(edge=-1.0, deep=26.0, low=-26.0):
    """Ledge with a cliff in front, for the things that hang over an edge."""
    def height(x, y):
        e = edge + 0.8 * noise.noise(V((x * 0.15, 0, 2)))
        if y > e:
            return 0.25 * noise.noise(V((x, y, 0)) * 0.25) * min((y - e) / 3, 1) - 0.06
        t = min((e - y) / 2.2, 1)
        return low * t + 1.2 * noise.noise(V((x * 0.3, y, 5)) * 0.5) * t
    return land(height, (-60, -90), (60, 50), 0.9)


def gauge_scene(folder, args):
    place("gauge_station", folder)
    place("gauge_station_wheel", folder, HUB)
    cliff_land()
    w = make([(-26, 14, 0.25), (-14.6, 14, 0.25), (-14.6, -3.4, 0.25), (-26, -3.4, 0.25), (-26, -5, -26), (-14.6, -5, -26)], [(0, 1, 2, 3), (3, 2, 5, 4)], (0.6, 0.78, 0.82), face_out=(0, 0, 1))
    k._paint(w, [(0.5, 0.7, 0.75)] * 6)
    w["scene"], w["look"] = 1, WATER
    qt.studio()
    dummy((0.5, -3.6, DK))
    dummy((8.5, 8, 0))
    frames(folder, "gauge", {
        "front": ((6, -36, -3), (-3, -2, 4), 28, (1200, 900)),
        "left": ((-26, -24, 9), (-4, -2, 4.5), 30, (1200, 900)),
        "back": ((15, 24, 7), (0, 0, 5), 28, (1200, 900)),
        "deck": ((5.5, 7, 8.6), (-2, -4, 5), 20, (1200, 900)),
        "wheel": ((-18, -16, 4), (-12, -4, 4.5), 32, (1000, 800)),
        "under": ((10, -20, -14), (0, -2, 1), 26, (1000, 900)),
        "far": ((40, -245, -20), (-3, 0, 3), 200, (900, 760)),
    }, args)
    if "--quick" in args:
        return
    shoot(folder / "gauge_black", (40, -245, -20), (-3, 0, 3), 200, (900, 760), "black")
    shoot(folder / "gauge_clay", (6, -36, -3), (-3, -2, 4), 28, (1200, 900), "clay")
    drop_model("gauge_station")
    drop_model("gauge_station_wheel")
    far_piece("gauge_station", folder)
    shoot(folder / "gauge_lod", (40, -245, -20), (-3, 0, 3), 200, (900, 760))


# ---------------------------------------------------------------- table of models

BUILD = {}


def _register(name, function, *materials):
    if function:
        BUILD[name] = (function, materials)


def _find(name):
    return globals().get(name)


_register("rock_bridge", _find("rock_bridge"), ROCK, WOOD, FABRIC, METAL, LEAVES, GLOW)
_register("gauge_station", _find("gauge_station"), METAL, FABRIC, WOOD, GLOW)
_register("gauge_station_wheel", _find("gauge_station_wheel"), METAL)
_register("steam_vent_a", _find("steam_vent_a"), "sinter", WATER)
_register("steam_vent_b", _find("steam_vent_b"), "sinter", WATER)
_register("lift_cage", _find("lift_cage"), WOOD, METAL, FABRIC, GLOW)
_register("lift_mast", _find("lift_mast"), WOOD, METAL, FABRIC, ROCK, GLOW)
_register("cliff_stair", _find("cliff_stair"), WOOD, METAL)
_register("cliff_rail", _find("cliff_rail"), METAL, FABRIC)
_register("cliff_rail_stair", _find("cliff_rail_stair"), METAL, FABRIC)
_register("lookout", _find("lookout"), WOOD, METAL, FABRIC, GLOW)
_register("isle_a", _find("isle_a"), ROCK, GRASS, WOOD, LEAVES, WATER)
_register("isle_b", _find("isle_b"), ROCK, GRASS, WOOD, LEAVES)
_register("isle_c", _find("isle_c"), ROCK, GRASS, WOOD, LEAVES)
FAR = {n: f for n, f in (("rock_bridge", _find("rock_bridge_far")), ("gauge_station", _find("gauge_station_far")), ("isle_a", _find("isle_a_far")), ("isle_b", _find("isle_b_far")), ("isle_c", _find("isle_c_far"))) if f}


# ---------------------------------------------------------------- pictures


def look(name, mode):
    key = f"Look_{name}_{mode}"
    m = bpy.data.materials.get(key)
    if m:
        return m
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    m.use_backface_culling = name != LEAVES
    tree, shader = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = {METAL: 0.5, WATER: 0.15}.get(name, 0.88)
    if mode == "clay":
        shader.inputs["Base Color"].default_value = (0.5, 0.48, 0.46, 1)
    elif mode == "black":
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
        shader.inputs["Specular IOR Level"].default_value = 0
    else:
        node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
        node.layer_name = "Col"
        gamma.inputs[1].default_value = 2.2
        tree.links.new(node.outputs[0], gamma.inputs[0])
        out = gamma.outputs[0]
        if name == ROCK:  # Studio tints the rock to slate
            grey = tree.nodes.new("ShaderNodeMix")
            grey.data_type, grey.blend_type = "RGBA", "MULTIPLY"
            grey.inputs[0].default_value = 1
            grey.inputs[7].default_value = (0.52, 0.62, 0.78, 1)
            tree.links.new(out, grey.inputs[6])
            out = grey.outputs[2]
        tree.links.new(out, shader.inputs["Base Color"])
        if name == GLOW:
            tree.links.new(out, shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.2
    return m


def shoot(path, eye, target, lens=30, size=(960, 720), mode="colour"):
    scene = bpy.context.scene
    for ob in scene.objects:
        if ob.type == "MESH":
            kind = ob.get("look") or next((m for m in ROBLOX if ob.name.split(".")[0].endswith("_" + m)), "plain")
            ob.data.materials.clear()
            ob.data.materials.append(look(kind, mode if not ob.get("scene") or mode == "black" else "colour"))
            ob.hide_render = mode == "black" and bool(ob.get("scene"))
    sky = scene.world.node_tree.nodes["Background"].inputs
    sky[0].default_value = (1, 1, 1, 1) if mode == "black" else (0.42, 0.62, 0.8, 1)
    scene.camera.data.lens = lens
    scene.camera.location = eye
    scene.camera.rotation_euler = (V(target) - V(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = f"{path}.png"
    bpy.ops.render.render(write_still=True)


def land(height, low, high, cell, color=None, kind="plain"):
    """Ground of a picture from height(x, y); steep parts are rock."""
    nx, ny = int((high[0] - low[0]) / cell) + 1, int((high[1] - low[1]) / cell) + 1
    verts = []
    for j in range(ny):
        for i in range(nx):
            x, y = low[0] + i * cell, low[1] + j * cell
            verts.append(V((x, y, height(x, y))))
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    ob = make(verts, faces, (0.4, 0.45, 0.3), face_out=(0, 0, 1), name="Floor")
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    grass, stone = rgb(94, 118, 66), rgb(92, 92, 92)
    k._paint(ob, [color or mix(mix(grass, rgb(122, 130, 76), 0.5 + 0.5 * noise.noise(v.co * 0.12)), mix(stone, rgb(70, 70, 74), 0.5 + 0.5 * noise.noise(v.co * 0.3)), min(max((0.86 - v.normal.z) * 6, 0), 1)) for v in ob.data.vertices])
    ob["scene"], ob["look"] = 1, kind
    return ob


def meadow(radius=80):
    return land(lambda x, y: (noise.noise(V((x, y, 0)) * 0.05) * 1.6 if math.hypot(x, y) > 30 else 0) - 0.02, (-radius, -radius), (radius, radius), 4)


def dummy(at):
    ob = qt.dummy(at)
    ob["look"] = "plain"
    return ob


def place(name, folder, at=(0, 0, 0), yaw=0.0):
    pieces = BUILD[name][0]()
    if set(pieces) != set(BUILD[name][1]):
        print("ERROR materials of", name, sorted(pieces), sorted(BUILD[name][1]))
    for m, ob in pieces.items():
        ob.name = f"{name}_{m}"
        ob["look"] = m
        k.export(ob, folder / f"{name}_{m}.json", {"material": ROBLOX[m]})
        ob.location, ob.rotation_euler = at, (0, 0, math.radians(yaw))
    print("TOTAL", name, sum(count_of(ob) for ob in pieces.values()), {m: count_of(ob) for m, ob in pieces.items()})
    return list(pieces.values())


def far_piece(name, folder):
    ob = FAR[name]()
    ob.name, ob["look"] = name + "_far", ROCK if name != "gauge_station" else "plain"
    print("FAR", name, count_of(ob))
    k.export(ob, folder / f"{name}_far.json", {"material": "SmoothPlastic"})
    return ob


def again(obs, at, yaw=0.0):
    for ob in obs:
        new = bpy.data.objects.new("Copy", ob.data)
        new["look"] = ob["look"]
        bpy.context.collection.objects.link(new)
        new.location, new.rotation_euler = at, (0, 0, math.radians(yaw))


def frames(folder, prefix, shots, args):
    want = [a[7:] for a in args if a.startswith("--shot=")]
    for n, (eye, target, lens, size, *mode) in shots.items():
        if not want or n in want:
            shoot(folder / f"{prefix}_{n}", eye, target, lens, size, *(mode or ("colour",)))


def drop_model(name):
    for ob in list(bpy.data.objects):
        if ob.name.startswith(name + "_") or ob.name.startswith("Dummy"):
            bpy.data.objects.remove(ob)


def bridge_scene(folder, args):
    place("rock_bridge", folder)

    def height(x, y):
        bump = noise.noise(V((x, y, 3)) * 0.07) * 3 + noise.noise(V((x, y, 9)) * 0.2) * 1.2
        wide = max(-y - 30, 0) * 0.55  # the canyon opens to the lake
        t = min(max((x - 4 + wide) / 12, 0), 1) if x < 43 else min(max((82 + wide - x) / 13, 0), 1)
        t = t * t * (3 - 2 * t)
        back = min(max((y - 9) / 6, 0), 1)
        floor = -51 + 45 * back * back * (3 - 2 * back)
        top = -0.35 + bump * min(max(abs(y) - 7, 0) / 8, 1) * 0.5 - max(-y - 14, 0) * 0.5
        far = min(max((y - 27) / 8, 0), 1)
        under = floor * t + max(top, -45) * (1 - t)
        return under + (max(top, 0) + 28 * far - under) * far + bump * t * 0.6
    land(height, (-130, -270), (216, 70), 2.0)
    for (x0, x1, y0, z0, y1, z1) in ((31, 51, 15, -5.4, 8, -50), (34, 48, 33, 27, 26, -5.4)):
        w = make([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], [(0, 1, 2, 3)], (0.72, 0.84, 0.87), face_out=(0, -1, 0))
        k._paint(w, [(0.72, 0.84, 0.87)] * 4)
        w["scene"], w["look"] = 1, "plain"
    pool = make([(-90, -270, -49), (180, -270, -49), (74, 12, -49), (12, 12, -49)], [(0, 1, 2, 3)], (0.25, 0.48, 0.52), face_out=(0, 0, 1))
    k._paint(pool, [(0.25, 0.48, 0.52)] * 4)
    pool["scene"], pool["look"] = 1, WATER
    qt.studio()
    bpy.context.scene.objects["Sun"].rotation_euler = (0.95, 0.1, -0.55)
    tree = k._tree_of(bpy.data.objects["rock_bridge_rock"])
    off = []
    for i in range(0, 173):  # is the path where the boxes are?
        x = i / 2
        for s in (-3.6, -2, 0, 2, 3.6):
            if s < 0 and GAP_X[0] - 1 < x < GAP_X[1] + 1:
                continue
            p, _ = hit(tree, (x, MID(x) + s, TOP(x) + 7), -UP)
            if p is None or abs(p.z - TOP(x)) > 0.3:
                off.append((x, s, None if p is None else round(p.z - TOP(x), 2)))
    print("PATH off", len(off), off[:30])
    dummy((40, MID(40.0), TOP(40.0)))
    dummy((7, MID(7.0) - 1, TOP(7.0)))
    frames(folder, "rock_bridge", {
        "pool": ((38, -62, -45), (43, 0, -6), 26, (1300, 800)),
        "far": ((25, -250, -40), (43, 0, -8), 62, (1200, 760)),
        "path": ((-9, -1.5, 6.5), (30, 0, 5.5), 22, (1200, 800)),
        "repair": ((39, -17, 13), (53, -3, 6), 30, (1200, 800)),
        "over": ((66, 3, 10.5), (40, -1, 7), 24, (1200, 800)),
        "left": ((40, -34, -18), (17, 0, -7), 30, (1100, 900)),
        "right": ((48, -40, -14), (72, 0, -5), 32, (1100, 900)),
        "under": ((52, -14, -46), (40, 0, 0), 20, (1100, 900)),
        "back": ((60, 46, 6), (43, 0, 0), 24, (1200, 760)),
    }, args)
    if "--quick" in args:
        return
    shoot(folder / "rock_bridge_black", (25, -250, -40), (43, 0, -8), 60, (1000, 640), "black")
    shoot(folder / "rock_bridge_clay", (38, -62, -45), (43, 0, -6), 26, (1300, 800), "clay")
    drop_model("rock_bridge")
    far_piece("rock_bridge", folder)
    shoot(folder / "rock_bridge_lod", (25, -250, -40), (43, 0, -8), 60, (1200, 760))


SCENES = {n: f for n, f in (("rock_bridge", bridge_scene), ("isles", _find("isle_scene")), ("gauge_station", _find("gauge_scene")), ("small", _find("small_scene")), ("colliders", _find("collider_scene"))) if f}

if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    if _find("anchors"):
        k.reset()
        _find("anchors")()
    for name in [a for a in arguments[1:] if a[0] != "-"] or SCENES:
        k.reset()
        SCENES[name](folder, arguments)
