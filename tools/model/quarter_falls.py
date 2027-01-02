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


def root(points, r, rng, seed, tip=0.12, sides=4):
    """Hanging or creeping root: thick where it leaves the rock."""
    n = len(points) - 1
    ob = fl.limb([(*p, r * (1 - (1 - tip) * (i / n) ** 0.8)) for i, p in enumerate(points)], sides=sides, steps=1, lobes=2, depth=0.16, seed=seed)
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
                out += root([q, q - UP * far * 0.12 + b * 0.7, q - UP * far * 0.34 + b * 1.0], 0.05 + 0.011 * far, rng, i + 7, sides=3)
    return out


def fern_at(leaves, p, n, size, rng, count=4, tones=FERNY):
    """Fern that holds on to a ledge: the fronds lean away from the rock and hang over."""
    out = V((n.x, n.y, 0))
    out = out.normalized() if out.length > 0.25 else None
    start = math.atan2(out.y, out.x) if out else rng.uniform(0, TAU)
    for i in range(count):
        a = start + ((i - (count - 1) / 2) * 0.62 if out else i * TAU / count) + rng.uniform(-0.2, 0.2)
        d, s = fl.polar(a), size * rng.uniform(0.75, 1.15)
        q = [V(p) - UP * 0.1 + e for e in (V(), d * s * 0.34 + UP * s * 0.42, d * s * 0.74 + UP * s * 0.3, d * s * 1.08 - UP * s * 0.22)]
        side = V((-d.y, d.x, 0))
        leaves.strip(q, side, 0.07 * s, (C["bark"], tones[1], tones[2]), d * 0.3 + UP, soft=0)
        for t in (0.9, 1.45, 2.0, 2.5):
            r, long = q[int(t)].lerp(q[int(t) + 1], t % 1), s * 0.34 * (1 - 0.5 * abs(t - 1.5) / 1.5)
            for e in (-1, 1):
                leaves.leaf(r, (side * e + d * 0.55 - UP * 0.25).normalized(), (UP + d * 0.3).normalized(), long, 0.17 * s, tones[0], mix(tones[1], tones[2], min(t / 2.5, 1)), droop=0.12, soft=0)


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


def band(at, way, r, high=0.16, color=None):
    """Few turns of rope round a post, as one bulged ring: 20 triangles."""
    c = color or ROPE
    ob = lathe([(r * 0.95, -high), (r + 0.09, 0), (r * 0.95, high)], c, 5, [mix(c, C["bark_dark"], 0.6), c, mix(c, C["bark_dark"], 0.5)])
    ob.data.transform(Matrix.Translation(at) @ V(way).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return mat(FABRIC, ob)[0]


def skin_of(seed):
    return qv.Leaves(seed)


def merged(obs, name):
    obs = [ob for ob in o.flat(obs) if ob]
    return obs[0] if len(obs) == 1 else k.keep(obs, name)


def count_of(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def lean_rock(field, strata, low, high, cell, triangles, drop=None, green=None, loose=(), reach=6, relax=1):
    """Layered rock for a small budget: no cuts along the seams, the colour of a bed sits in the corners; parted only at hard edges."""
    clay = geo.Clay(low, high, cell)
    ob = geo.calm(clay.mesh(field(clay.p), triangles, drop, relax, 0.04, "Rock"))
    bend = ob.data.attributes.new("edge", "FLOAT", "POINT")
    bend.data.foreach_set("value", np.asarray(geo.edges_of(ob), np.float32))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(36)])
    bm.to_mesh(ob.data)
    bm.free()
    corner = np.array([x.value for x in ob.data.attributes["edge"].data], np.float32)

    def fn(p, n):
        q = geo.inside_of(ob, p)
        i = strata.index(strata.height(q))
        side = np.array(geo.SIDE) * strata.tone[i][:, None]
        c = geo.blend(side, side * 0.78, geo.step(-0.2, -0.7, n[:, 2]))
        c = np.where((strata.dark[i] & (n[:, 2] < 0.6))[:, None], geo.blend(c, np.array(geo.GAP), np.full(len(p), 0.65)), c)
        c = geo.blend(c, np.array(geo.TOP), geo.step(0.35, 0.75, n[:, 2]))
        c = geo.blend(c, np.array(geo.TOP), np.clip(corner * 2, 0, 1) * 0.35 * (n[:, 2] > -0.2))
        c = geo.blend(c, np.array(geo.GAP), np.clip(-corner * 2.2, 0, 1) * 0.7)
        if green:
            c = geo.blend(c, np.array(geo.TURF), np.clip(0.5 - green(p), 0, 1) * (n[:, 2] > 0.7))
        return c

    geo.paint(ob, fn)
    if loose:
        ob = k.keep([ob] + list(loose(k._tree_of(ob))), "Rock")
    return k.finish(ob, shade=0.5, shade_color=SHADE, light=0.04, ground=0.0, reach=reach, mottled=0.03, smooth_angle=34)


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


def rooted(tree, p, deep):
    """How deep a post may go: where the slab hangs over, its foot ends inside the rock instead of below it."""
    under = tree.ray_cast(V((p.x, p.y, p.z - 0.05)), V((0, 0, -1)))[3]
    return min(deep, 0.6 * (under + 0.05)) if under else deep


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
    rock = lean_rock(bridge_field(strata), strata, low, high, 0.34, 5500, lambda c: (c[:, 0] < -5.6) | (c[:, 0] > 91.2), turf, lambda tree: curb_stones(tree, curb))
    walked(rock, path)
    tree = k._tree_of(rock)
    leaves = skin_of(42)

    wood, ropes, metal, glow = [], [], [], []
    # roots of plants that grew on top come out below
    wood += hanging_roots(tree, [(10.5, 1.5, -12, 4.5, 2), (33.5, -1.8, -24, 7.5, 4), (39, 2.0, -24, 5.0, 2), (46.2, 1.6, -24, 3.6, 2), (57.6, 0.6, -24, 5.6, 3), (64, -1.0, -24, 9.5, 5), (75, -1.6, -30, 8.0, 4), (22, 0.8, -40, 7.0, 3)], rng)
    for i, (x, s, long) in enumerate(((7.0, -1, 7), (17.5, -1, 5), (31.0, -1, 7.5), (40.5, -1, 5.0), (62.5, -1, 7.5), (74.2, -1, 9), (24, 1, 6), (67, 1, 7))):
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
                wood += root([q, q + V((0.9 * (1 if i % 4 else -1), 0, -0.9)), q + V((1.3 * (1 if i % 4 else -1), 0, -2.3))], 0.14, rng, i, sides=3)
    # ferns and moss where water runs out of the seams
    for i, (x, s, dz) in enumerate(((5, -1, 0.6), (12.5, -1, 2.6), (19.5, -1, 0.5), (28.5, -1, 2.8), (34, -1, 0.5), (36.2, -1, 3.0), (43, -1, 0.5), (61.2, -1, 2.6), (66.5, -1, 0.6), (70.5, -1, 3.2), (78, -1, 2.8), (83, -1, 0.5), (15, 1, 0.5), (48, 1, 0.5), (56, 1, 2.6), (71, 1, 0.6), (82, 1, 2.0))):
        p, n = hit(tree, (x, MID(x) + s * 14, TOP(x) - dz), (0, -s, 0), 14)
        if p is not None:
            fern_at([] if (x, s) == (5, -1) else leaves, p, n, rng.uniform(1.9, 2.9), rng, 4)  # the first one grew in the way onto the slide
    for i in range(15):
        x = 6 + i * 5.1 + rng.uniform(-1, 1)
        if GAP_X[0] - 1 < x < GAP_X[1] + 1:
            continue
        p, n = hit(tree, (x, MID(x) + rng.uniform(-4.4, 3.5), -40 if x > 42 or i % 2 else TOP(x) - 9), UP)
        if p is not None:
            moss_at(leaves, p, rng.uniform(2.4, 5.5), 5)
    for i, (x, s) in enumerate([(x, s) for x in range(4, 86, 7) for s in (-1, 1)]):
        x = x + rng.uniform(-2, 2)
        if s < 0 and GAP_X[0] - 1 < x < GAP_X[1] + 1 or s > 0 and 27 < x < 44:
            continue
        p = rail_line(x, s) + V((0, s * rng.uniform(-0.5, 0.5), 0))
        tuft_at(leaves, p, rng, rng.uniform(1.0, 1.8), rng.randint(4, 6))

    bridge_repair(rng, tree, wood, ropes, metal, leaves)
    bridge_rails(rng, tree, wood, ropes, metal)
    for x, s in ((1.2, 1), (84.6, -1), (46.4, -1)):  # resin lamps at both ends and at the repair
        p = rail_line(x, s) + V((0, s * 0.2, 0))
        a = -s
        wood += mat(WOOD, [fl.limb([(p.x, p.y, p.z - rooted(tree, p, 0.7), 0.3), (p.x + 0.15, p.y + s * 0.25, p.z + 3.6, 0.22), (p.x + 0.1, p.y + s * 0.1, p.z + 6.2, 0.18), (p.x, p.y + a * 0.9, p.z + 7.3, 0.14), (p.x, p.y + a * 1.7, p.z + 7.3, 0.08)], sides=5, steps=1, lobes=2, depth=0.12, seed=x)])
        for ob in qv.lantern((p.x, p.y + a * 1.5, p.z + 6.5), rng, 0.85, 0.8):
            ob["mat"] = {"timber": WOOD}.get(ob["mat"], ob["mat"])
            glow.append(ob)
    out = done([wood, ropes, metal, glow], reach=1.6, ground=0.0)
    out[ROCK], out[LEAVES] = rock, leaves.object("Leaves")
    return out


def curb_stones(tree, curb):
    """Stones of the edge sit on the rock that is really there; where it broke off there is none."""
    out = []
    for i, ((x, y, z), size, turn) in enumerate(curb):
        spots = [hit(tree, (x + u * size[0] * 0.3, y + v * size[1] * 0.3, z + 4), -UP)[0] for u, v in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
        if None in spots or min(p.z for p in spots) < z - 1.6:
            continue
        out.append(pebble((x, y, min(p.z for p in spots) + size[2] * 0.3), size, turn, i + 410, None, None, 0))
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
        wood.append(qt.log(pts, sides=6, steps=1, seed=j + 3))
    # raking prop from below, wedged into the face
    for x, xx in ((50.0, 48.4), (53.6, 55.0)):
        p, n = hit(tree, (xx, -12, 1.9), (0, 1, 0), 14)
        if p is None:
            p = V((xx, -2, 1.5))
        wood.append(qt.log([(p.x, p.y + 0.6, p.z, 0.36), ((p.x + x) / 2, (p.y + MID(x) - 5.0) / 2 - 0.3, (p.z + TOP(x) - 1.0) / 2 - 0.2, 0.34), (x, MID(x) - 5.0, TOP(x) - 0.9, 0.3)], sides=5, steps=1, seed=int(x)))
        ropes.append(band((x, MID(x) - 5.2, TOP(x) - 0.8), (1, 0, 0), 0.46, 0.3))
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
        for i in range(count + 1):
            x = GAP_X[0] - 1.0 + i * (GAP_X[1] - GAP_X[0] + 2.0) / count
            pts.append((x, MID(x) + y + (0.3 if i % 2 else -0.3), TOP(x) + 0.25, 0.085))
        ropes += mat(FABRIC, k.tube(pts, ROPE, sides=3, steps=1))
    for x in (x0 - 0.2, x1 + 0.3):  # pegs with rope round them hold the beams
        for y in (-4.4, -1.7):
            p = V((x, MID(x) + y, TOP(x)))
            wood.append(qt.log([(p.x, p.y, p.z - 0.7, 0.2), (p.x + 0.1, p.y, p.z + 0.75, 0.15)], sides=5, steps=1, seed=int(x * 3 + y)))
            ropes.append(band((p.x, p.y, p.z + 0.25), (0, 0, 1), 0.2))
            e = V((GAP_X[0] - 0.3 if x < 50 else GAP_X[1] + 0.3, MID(x) + y - 0.6, TOP(x) + 0.05))
            ropes.append(qt.rope(p + UP * 0.25, e, 0.03, 0.08, 1, 3))
    # net below catches what falls: rope mesh from the outer beam to the face
    knots = []
    for i in range(7):
        x = GAP_X[0] + 0.2 + i * (GAP_X[1] - GAP_X[0] - 0.4) / 6
        a = V((x, MID(x) - 5.3, TOP(x) - 1.0))
        b, n = hit(tree, (x, -12, 3.0 - 0.5 * (i % 2)), (0, 1, 0), 14)
        b = b if b is not None else V((x, -2, 3))
        row = [a.lerp(b, t) - UP * 1.9 * math.sin(math.pi * t) * (0.8 + 0.2 * (i % 2)) for t in (0, 0.33, 0.67, 1)]
        knots.append(row)
        ropes += mat(FABRIC, k.tube([(*q, 0.05) for q in row], ROPE, sides=3, steps=1))
    for a, b in zip(knots, knots[1:]):
        for j in range(1, 3):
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
            way_in = s < 0 and i == 0  # the slide SL-02 begins here: no post, no rope, no fern in front of it
            (wood if not way_in else []).append(qt.log([(p.x, p.y, p.z - rooted(tree, p, 0.9), 0.26), (p.x + lean.x * 1.4, p.y + lean.y * 0.3, p.z + high * 0.5, 0.2), (p.x + lean.x, p.y + lean.y, p.z + high, 0.15)], sides=5, steps=1, seed=i + int(x), color=tint(LOG, rng, 0.2)))
            hold = lambda h, p=p, lean=lean, high=high: V((p.x + lean.x * (1.2 if h < 2.4 else 1), p.y + lean.y * h / high, p.z + h))
            tops.append((hold(3.05), hold(1.6)))
            (ropes if not way_in else []).append(band(tops[-1][0], (0, 0, 1), 0.19))
        for i, (a, b) in enumerate(zip(tops, tops[1:])):
            long = (b[0] - a[0]).length
            into = [] if s < 0 and i == 0 else ropes
            into.append(qt.rope(a[0], b[0], long * rng.uniform(0.045, 0.085), 0.11, 4, 3))
            into.append(qt.rope(a[1], b[1], long * rng.uniform(0.035, 0.07), 0.08, 3, 3))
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


def isle_turf(c, rng, sides=48):
    """The green lid: its lip is thicker than the rock below is wide, tongues of turf hang over."""
    shares = [0.0, 0.22, 0.45, 0.66, 0.85, 1.0]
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
        for push, drop, tone in ((0.3, 0.32, mix(green, moss, 0.5)), (0.22, hangs[i], moss), (-1.9, hangs[i] * 0.7, mix(moss, C["earth"], 0.7))):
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
    n = max(int(long / 1.35), 2)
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
            size = (1.25 - 0.6 * t) * rng.uniform(0.75, 1.2)
            leaves.leaf(q - UP * (0.3 if s > 0 else 0), way, (out + UP * 0.4).normalized(), size, size * 0.62, fl.C["deep"], mix(fl.C["teal"], fl.C["olive"], rng.uniform(0.1, 0.7)), soft=0)


def isle(name):
    c = ISLES[name]
    rng = random.Random(c["seed"])
    strata = isle_strata(c)
    low, high = isle_box(c)
    deep = c["blocks"][0][3]
    quick = "--quick" in sys.argv
    # turf keeps the top; what is hidden below it goes away
    rock = lean_rock(isle_field(c, strata), strata, low, high, 0.3, 2000, lambda q: isle_hidden(c, q), reach=5)
    tree = k._tree_of(rock)
    grass = isle_turf(c, rng)
    wood, leaves = [], skin_of(c["seed"])
    spots = []
    for i, (x, y, half, d, *_) in enumerate(c["blocks"]):
        spots.append((x + rng.uniform(-0.3, 0.3) * half, y + rng.uniform(-0.3, 0.3) * half, -40, (5.5 if i == 0 else 3.6) * rng.uniform(0.8, 1.3), 3 if i == 0 else 1 + i % 2))
    wood += hanging_roots(tree, spots, rng)
    for i in range(5):  # roots come out under the turf and run down the face
        a = i / 7 * TAU + rng.uniform(-0.3, 0.3)
        d, pts, long, turn = fl.polar(a), [], rng.uniform(3.5, 8.5), rng.uniform(-0.05, 0.05)
        for j in range(6):
            e = fl.polar(a + turn * j + 0.05 * math.sin(j * 2 + i))
            z = -0.7 - long * j / 5
            p, n = hit(tree, e * (c["rx"] * 1.4) + UP * z, -e, c["rx"] * 1.4)
            if p is None or pts and (p - pts[-1]).length > 3.2:
                break
            pts.append(p + n * 0.06)
        if len(pts) > 3:
            wood += root(pts, rng.uniform(0.24, 0.36), rng, i * 3, tip=0.2)
            if len(pts) > 5:
                q = pts[3]
                s = V((-d.y, d.x, 0)) * rng.choice((-1, 1))
                wood += root([q, q + s * 0.7 - UP * 0.8 + d * 0.1, q + s * 1.1 - UP * 2.2 + d * 0.2], 0.12, rng, i, sides=3)
    notch = math.radians(c.get("notch", 9999))
    for group in range(5):  # creepers hang in groups, between them the edge stays clear
        a0 = group / 5 * TAU + rng.uniform(-0.4, 0.4)
        longest = rng.uniform(4, 10.5)
        for i in range(3):
            a = a0 + (i - 1) * 0.085 + rng.uniform(-0.03, 0.03)
            if "notch" in c and abs((a - notch + math.pi) % TAU - math.pi) < 0.2:
                continue
            d = fl.polar(a)
            r = float(isle_rim(c, np.array(a))) + 0.3
            q = d * r
            q.z = float(isle_top(c, np.array(q.x), np.array(q.y))) - 0.1
            vine(leaves, q, d, longest * rng.uniform(0.35, 1.0), rng)
    for i in range(9):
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
    for i in range(11):  # tufts at the edge only, the middle is left for the plants of the game
        a = rng.uniform(0, TAU)
        r = float(isle_rim(c, np.array(a))) * rng.uniform(0.84, 0.97)
        x, y = math.cos(a) * r, math.sin(a) * r
        tuft_at(leaves, (x, y, float(isle_top(c, np.array(x), np.array(y)))), rng, rng.uniform(0.9, 1.7), rng.randint(4, 6))
    out = {ROCK: rock, GRASS: grass}
    if "notch" in c:
        out[WATER], stones = isle_spring(c, rng, k._tree_of(grass))
        out[ROCK] = k.keep([rock, geo.gather(stones, 1.5, ground=0.0)], "Rock")
    out[WOOD] = done(wood, reach=1.5, ground=0.0)[WOOD]
    out[LEAVES] = leaves.object("Leaves")
    return out


def isle_hidden(c, q):
    """Top of the rock under the turf, with a margin at the edge."""
    r = np.hypot(q[:, 0], q[:, 1])
    hidden = (r < isle_rim(c, np.arctan2(q[:, 1], q[:, 0])) - 3.2) & (np.abs(q[:, 2] - isle_top(c, q[:, 0], q[:, 1]) + 0.45) < 0.3)
    if "horn" in c:
        hidden &= np.hypot(q[:, 0] - c["horn"][0], q[:, 1] - c["horn"][1]) > c["horn"][2] * 1.9
    return hidden


def isle_spring(c, rng, turf):
    """Clear water on dark ground, a thread of it finds the notch."""
    pts = isle_brook(c)
    def high(p):
        q = hit(turf, (p.x, p.y, 20), -UP)[0]
        return q.z if q else float(isle_top(c, np.array(p.x), np.array(p.y)))

    pool, deep = rgb(70, 112, 112), rgb(38, 66, 70)
    level = max(high(pts[0] + fl.polar(i / 10 * TAU) * r) for i in range(10) for r in (1.2, 2.3)) + 0.08
    ring = [pts[0] + fl.polar(i / 14 * TAU) * (2.1 + 0.3 * math.sin(i * 2.1)) for i in range(14)]
    verts = [V((pts[0].x, pts[0].y, level))] + [V((p.x, p.y, level)) for p in ring]
    parts = [make(verts, [(0, i + 1, (i + 1) % 14 + 1) for i in range(14)], pool, [deep] + [pool] * 14, face_out=(0, 0, 1))]
    path = k.curve([tuple(p) for p in pts], 6)
    rows = []
    for i, p in enumerate(path):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        s = V((-(b[1] - a[1]), b[0] - a[0], 0)).normalized()
        z = min(level, max(high(V(p[:3]) + s * u) for u in (-0.7, 0, 0.7)) + 0.1)
        rows.append([V((p[0], p[1], z)) + s * w * (0.62 + 0.12 * math.sin(i * 1.7)) for w in (-1, 0, 1)])
    rows.append([q + (V(path[-1][:3]) - V(path[-2][:3])).normalized() * 0.5 - UP * 0.5 for q in rows[-1]])
    n = len(rows)
    parts.append(make([q for r in rows for q in r], [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(n - 1) for j in (0, 1)], pool, [mix(pool, geo.FOAM, 0.35 * (i > n - 4)) if j != 1 else mix(deep, pool, i / n) for i in range(n) for j in range(3)], face_out=(0, 0, 1)))
    water = k.keep(parts, "Water")
    stones = []
    for i in range(8):
        a = i / 8 * TAU + rng.uniform(-0.15, 0.15)
        p = pts[0] + fl.polar(a) * 2.45
        if (pts[1] - pts[0]).normalized().dot(fl.polar(a)) > 0.85:
            continue
        r = rng.uniform(0.7, 1.5)
        stones.append(pebble((p.x, p.y, high(p) + r * 0.12), (r * 1.3, r, r * 0.8), None, i + 60, None, level + 0.1, 0))
    for i, p in enumerate(path[5:], 5):
        for s in (-1, 1):
            if rng.random() < 0.45:
                a, b = path[i - 1], path[min(i + 1, len(path) - 1)]
                d = V((-(b[1] - a[1]), b[0] - a[0], 0)).normalized() * s * rng.uniform(1.0, 1.35)
                q, r = V(p[:3]) + d, rng.uniform(0.45, 1.0)
                stones.append(pebble((q.x, q.y, high(q) + r * 0.1), (r * 1.4, r, r * 0.8), None, i * 2 + s + 90, None, high(V(p[:3])) + 0.45, 0))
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
        place(n, folder / "final2", p)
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
        far_piece(n, folder / "final2").location = p
    shoot(folder / "isle_lod", (10, -250, 20), (3, 10, 42), 70, (1300, 760))


# ---------------------------------------------------------------- steam vents

# What they are: hot springs that built their own basins, layer by layer; the big one has a bench all round its lowest pool, worn
# smooth by people who warm their hands there. Silhouette: a crooked stack of half bowls with a broken spout on top.

SINTER = "sinter"
ROBLOX[SINTER] = "Sandstone"
ROBLOX["ray"] = "SmoothPlastic"
BONE, OCHRE, RUST_STONE, MINERAL = rgb(208, 196, 168), rgb(184, 140, 78), rgb(146, 88, 54), rgb(74, 140, 134)
# pools: x, y, radius, height of the lip, depth of the hollow
VENTS = {
    "steam_vent_a": dict(seed=3, size=(4.6, 4.6, 6.4), triangles=2300, mouth=(-0.35, 0.35, 0.62), foot=2.5,
                         pools=[(0.75, -1.55, 2.3, 1.5, 0.5), (-1.95, -0.7, 1.75, 2.25, 0.45), (1.85, 0.95, 1.85, 2.0, 0.45), (-0.9, 1.55, 1.95, 2.85, 0.45), (0.55, -0.15, 1.5, 3.3, 0.4), (-0.6, 0.35, 1.3, 4.45, 0.35), (-0.3, 0.45, 0.98, 5.55, 0.3),
                                (-2.35, -2.35, 1.15, 0.75, 0.3), (3.05, -0.85, 0.9, 0.95, 0.3), (2.45, 2.5, 1.15, 0.7, 0.3), (-2.85, 1.45, 1.05, 1.2, 0.3), (-0.6, 3.0, 0.95, 1.1, 0.3)]),
    "steam_vent_b": dict(seed=8, size=(3.1, 3.1, 3.4), triangles=1300, mouth=(0.05, 0.1, 0.42), foot=1.5,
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
    d = np.maximum(d, (z - high + 0.35 + 0.3 * np.sin(np.arctan2(p[..., 1] - my, p[..., 0] - mx) + 1)) * 0.8)  # the spout is broken off slanting
    d = np.maximum(d, -0.45 - z)
    ob = geo.calm(clay.mesh(d, c["triangles"], lambda q: q[:, 2] < -0.38, 1, name="Sinter"))
    edge_ = geo.edges_of(ob)

    def fn(q, n):
        out = np.tile(np.array(mix(mix(OCHRE, RUST_STONE, 0.3), rgb(128, 118, 104), 0.5), np.float32), (len(q), 1))
        t = geo.noise(q * np.array([1, 1, 0.12], np.float32), 0.55, 4)  # streaks run down
        out = geo.blend(out, np.array(BONE), np.clip(0.25 + t * 1.1, 0, 0.85))
        out = geo.blend(out, np.array(mix(RUST_STONE, C["rock_dark"], 0.3)), np.clip(geo.noise(q * np.array([1, 1, 0.15], np.float32), 0.9, 9) * 1.4 - 0.25, 0, 0.75))
        wet = np.zeros(len(q))
        for i, (x, y, r, top, deep) in enumerate(c["pools"]):
            far = np.hypot(q[:, 0] - x, q[:, 1] - y)
            rim = pool_edge(c, i, np.arctan2(q[:, 1] - y, q[:, 0] - x))
            at_lip = np.exp(-(((q[:, 2] - top) / 0.16) ** 2)) * geo.step(rim + 0.35, rim, far) * geo.step(rim - 0.5, rim - 0.25, far)
            out = geo.blend(out, np.array(BONE) * 0.97, np.clip(at_lip * (0.75 + 0.9 * geo.noise(q, 1.3, 2)), 0, 0.85))
            wet = np.maximum(wet, geo.step(rim - 0.12, rim - 0.3, far) * (q[:, 2] < top - 0.1) * (q[:, 2] > top - deep - 0.3))
        bed = np.sin(q[:, 2] * 7.5 + 1.2 * geo.noise(q, 2.5, 6)) * 0.5 + 0.5  # thin layers, one a year
        out = geo.blend(out, out * 0.72, bed * 0.55 * (n[:, 2] < 0.6))
        out = geo.blend(out, np.array(mix(MINERAL, C["rock_dark"], 0.25)), np.clip(geo.noise(q * np.array([1, 1, 0.2], np.float32), 0.7, 21) * 1.5 - 0.35, 0, 0.5) * (n[:, 2] < 0.6))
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
        n = 12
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
HUB = V((-13.4, -5.0, 1.7))  # low enough that the cups dip into water that falls over the edge
MAST = V((-6.3, -4.2, DK))


def lrod(a, b, radius, color, sides=6, end=None):
    """Bar for small budgets: thin ones are three-sided and open at the ends."""
    if radius < 0.1:
        a, b = V(a), V(b)
        ob = rod(a, b, radius * 1.1, color, 3, None if end is None else end * 1.1)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.dot((b - a).normalized())) > 0.9], context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
        return ob
    return rod(a, b, radius, color, 5 if radius < 0.2 else min(sides, 6), end)


def lbox(at, size, color, turn=(0, 0, 0), bevel=None, edge=False, **more):
    big = max(size) > 3 and sorted(size)[1] > 1.5
    return box(at, size, color, turn, bevel=bevel if big and edge else 0, edge=edge and big, **more)


def lbeam(a, b, width, color, depth=None, **more):
    return beam(a, b, width, color, depth, **{**more, "bevel": 0})


def lbolts(points, normal, radius=0.09, color=None):
    way = V(normal).normalized()
    return [rod(V(p) - way * 0.02, V(p) + way * radius * 0.7, radius * 1.1, color or C["steel"], 4) for p in points[::1]]


def pipe_rail(points, rng, high=3.4, skip=()):
    """Researchers' rail: steel posts, one pipe on top, two cables, corner posts orange."""
    parts, points = [], [V(p) for p in points]
    for i, p in enumerate(points):
        corner = 0 < i < len(points) - 1 and abs((points[i] - points[i - 1]).normalized().dot((points[i + 1] - p).normalized())) < 0.5
        parts.append(lrod(p - UP * 0.5, p + UP * high, 0.13, C["paint"] if corner else C["steel"], 6))
        parts.append(lbox(p + UP * 0.06, (0.5, 0.5, 0.12), C["metal_dark"], bevel=0))
    for i, (a, b) in enumerate(zip(points, points[1:])):
        if i in skip:
            continue
        parts.append(lrod(a + UP * (high - 0.1), b + UP * (high - 0.1), 0.11, tint(C["metal"], rng, 0.1), 6))
        for h in (1.15, 2.25):
            parts.append(lrod(a + UP * h, b + UP * h, 0.05, C["metal_dark"], 3))
    return mat(METAL, parts)


def gauge_station():
    rng = random.Random(61)
    parts, wood, cloths, glow = [], [], [], []
    dark, steel, bone = C["metal_dark"], C["steel"], C["metal"]
    zf = DK - 0.62
    # frame under the deck
    for y in (DY0 + 0.3, -2.0, DY1 - 0.3):
        parts.append(lbeam((-DX - 0.2, y, zf), (DX + 0.2, y, zf), 0.45, dark, 0.7, bevel=0.05))
    for x in (-DX + 0.3, -2.4, 2.4, DX - 0.3):
        parts.append(lbeam((x, DY0, zf + 0.02), (x, DY1, zf + 0.02), 0.36, dark, 0.55, bevel=0.04))
    # legs: short at the back, raking over the edge in front
    for s in (-1, 1):
        x = s * (DX - 0.9)
        parts += [lrod((x, DY1 - 0.5, -1.0), (x, DY1 - 0.5, zf), 0.26, steel, 8), lrod((x, -0.4, -1.6), (x, -0.4, zf), 0.26, steel, 8)]
        foot, head = V((x - s * 0.8, -2.0, -7.6)), V((x, DY0 + 0.7, zf - 0.2))
        parts += [lrod(foot, head, 0.3, steel, 8), lrod(foot + UP * 0.3, (x, -2.1, zf), 0.2, steel, 7), lbeam(foot.lerp(head, 0.52), (x, -1.0, -1.1), 0.24, dark, bevel=0), lbeam(foot.lerp(head, 0.52), (x, -2.1, zf), 0.2, dark, bevel=0)]
        parts += [lbox(foot + V((0, 0.35, 0.1)), (1.5, 0.5, 2.2), dark, (-8, 0, 0), bevel=0.06), *lbolts([foot + V((u, 0.05, v)) for u in (-0.5, 0.5) for v in (-0.6, 0.8)], (0, -1, 0), 0.14)]
        for y in (DY1 - 0.5, -0.4):
            parts += [lbox((x, y, 0.05 if y > 0 else -0.45), (1.3, 1.3, 0.24), dark, (0, 0, 6 * s), bevel=0.05), *lbolts([(x + u, y + v, 0.18 if y > 0 else -0.32) for u in (-0.45, 0.45) for v in (-0.45, 0.45)], UP, 0.11)]
        ring = foot.lerp(head, 0.9)
        parts.append(lrod(ring - (head - foot).normalized() * 0.3, ring + (head - foot).normalized() * 0.3, 0.37, C["paint"], 8))
    for a, b in (((-DX + 1.7, -2.0, -7.2), (DX - 1.3, DY0 + 1.3, zf - 0.7)), ((DX - 1.7, -2.0, -7.2), (-DX + 1.3, DY0 + 1.3, zf - 0.7))):
        parts.append(qt.cable(a, b, 0, 0.08, steel, 4))
        parts += qt.turnbuckle(a, b, 0.2)
    # deck: grating panels in front, where the water sprays; boards behind, they came later
    for i in range(4):
        for j in range(2):
            x0, x1 = -DX + i * 2 * DX / 4 + 0.04, -DX + (i + 1) * 2 * DX / 4 - 0.04
            y0, y1 = DY0 + j * 3.1 + 0.04, DY0 + (j + 1) * 3.1 - 0.04
            tone = tint(mix(bone, dark, 0.45 if (i + j) % 3 else 0.6), rng, 0.06)
            parts.append(lbox(((x0 + x1) / 2, (y0 + y1) / 2, DK - 0.12), (x1 - x0, y1 - y0, 0.24), tone))
            for q in range(5):
                u, w = y0 + (q + 0.5) * (y1 - y0) / 5, x1 - x0 - 0.5
                parts.append(make([((x0 + x1) / 2 + a * w / 2, u + b * 0.12, DK + 0.03) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], mix(tone, dark, 0.5), face_out=(0, 0, 1)))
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
        parts.append(lbeam((3.6 + s * 1.65, DY1 + 4.0, -0.15), (3.6 + s * 1.65, DY1, DK - 0.5), 0.2, dark, 0.7, bevel=0))
    parts += pipe_rail([(1.5, DY1 - 0.25, DK), (-2.4, DY1 - 0.25, DK), (-DX + 0.25, DY1 - 0.25, DK), (-DX + 0.25, 0.2, DK), (-DX + 0.25, -4.0, DK), (-DX + 0.25, DY0 + 0.25, DK), (-2.4, DY0 + 0.25, DK), (2.4, DY0 + 0.25, DK), (DX - 0.25, DY0 + 0.25, DK), (DX - 0.25, -4.0, DK), (DX - 0.25, 0.2, DK), (DX - 0.25, DY1 - 0.25, DK), (5.7, DY1 - 0.25, DK)], rng)
    parts.append(lbox((0, DY0 + 0.06, DK + 0.2), (2 * DX, 0.1, 0.42), C["paint"], bevel=0))  # toe board
    # ladder down to the foot of the legs
    for s in (-1, 1):
        parts.append(lrod((DX + 0.25, -3.2 + s * 0.7, DK + 3.0), (DX + 0.25, -3.2 + s * 0.7, -7.0), 0.09, steel, 5))
    for i in range(10):
        parts.append(lrod((DX + 0.25, -3.9, -6.6 + i), (DX + 0.25, -2.5, -6.6 + i), 0.07, bone, 5))
    for z in (-5.6, 0.2):
        parts.append(lrod((DX + 0.25, -3.2, z), (DX - 1.0, -2.2, z), 0.09, dark, 5))
    parts += gauge_roof(rng, cloths)
    gauge_cabinet(rng, parts, wood, cloths, glow)
    gauge_boom(rng, parts, cloths, glow)
    # staff gauge: how high the pool stands today
    parts += [lbeam((-DX - 1.3, 2.2, -1.5), (-DX - 1.3, 2.2, 5.2), 0.5, bone, 0.16, bevel=0), lrod((-DX - 1.3, 2.35, -1.6), (-DX - 1.3, 2.35, 5.5), 0.1, dark, 5), lrod((-DX - 1.3, 2.35, 3.2), (-DX + 0.2, 2.35, 3.0), 0.07, dark, 4)]
    for i in range(13):
        parts.append(lbox((-DX - 1.3 + (0.1 if i % 4 else 0.0), 2.10, -1.0 + i * 0.48), (0.28 if i % 4 else 0.48, 0.05, 0.09 if i % 4 else 0.16), C["soot"] if i % 4 else C["paint"], bevel=0))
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
            parts.append(lrod((s * 5.0, y, DK), (s * 5.2, y, high(5.2, y) - 0.12), 0.15, steel, 7))
        parts.append(lrod((s * 5.2, 3.4, high(5.2, 3.4) - 0.12), (s * 5.2, -6.6, high(5.2, -6.6) - 0.12), 0.12, steel, 6))
        parts.append(lrod((s * 5.1, -2.2, DK + 4.3), (s * 5.2, -5.3, high(5.2, -5.4) - 0.5), 0.09, C["metal_dark"], 5))
    for y in (3.0, -1.4, -6.2):
        parts.append(tube([(x, y, high(x, y) - 0.14) for x in (-5.4, -2.7, 0, 2.7, 5.4)], 0.11, steel, 6, 1))
    rows = []
    for i in range(13):
        x = -6.1 + 12.2 * i / 12
        row = []
        for j in range(5):
            y = 3.9 - 10.9 * j / 4
            sag = 0.28 * (j % 2) * (0.6 + 0.4 * math.cos(i * 1.1))
            drop = 0.45 * max(abs(x) - 5.3, 0) + (0.5 if j == 0 else 0) * (0.6 + 0.4 * math.sin(i * 1.9)) + (0.35 if j == 4 else 0) * (0.6 + 0.4 * math.cos(i * 1.7))
            row.append((x, y, high(x, y) - sag - drop))
        rows.append(row)
    base = mix(C["canvas"], BONE, 0.3)
    cloths += qt.sheets(rows, [base, tint(base, rng, 0.05), mix(base, C["bark"], 0.1), base, C["paint"], mix(base, C["bark"], 0.06)], 0.1)
    side = [[(5.35 + 0.16 * math.sin(i * 1.5 + j), 2.4 - 4.2 * i / 8, high(5.2, 2.4 - 4.2 * i / 8) - 0.15 - (3.3 + 0.2 * math.sin(i)) * j / 4) for j in range(5)] for i in range(9)]
    cloths += qt.sheets(side, [mix(base, C["earth"], 0.12), mix(base, C["bark"], 0.15)], 0.08)
    for x, y in ((-6.0, 3.8), (6.0, 3.8), (-6.0, -6.9), (6.0, -6.9)):
        cloths.append(mat(FABRIC, lrod((x, y, high(x, y) - 0.45), (x * 1.13, 3.7 if y > 0 else -7.7, DK + 3.3), 0.045, ROPE, 4))[0])
    return parts


def gauge_cabinet(rng, parts, wood, cloths, glow):
    """Instrument cabinet, recorder on a bench, chair of crates, lamp."""
    dark, bone = C["metal_dark"], C["metal"]
    x, y = -2.6, 1.9
    parts += [lbox((x, y, DK + 0.25), (4.2, 1.9, 0.5), dark, bevel=0.06), lbox((x, y, DK + 2.9), (4.0, 1.7, 4.9), bone, bevel=0.1, edge=True), lbox((x, y, DK + 5.45), (4.3, 2.0, 0.24), C["paint"], bevel=0.06)]
    f = y - 0.86
    parts += [lbox((x - 1.0, f, DK + 3.9), (1.7, 0.1, 1.9), dark, bevel=0.0), lbox((x + 1.0, f, DK + 3.0), (1.7, 0.1, 4.0), mix(bone, dark, 0.15), bevel=0.0, edge=True)]
    glow += mat(GLOW, [make([(x - 1.7, f - 0.06, DK + 3.25), (x - 0.35, f - 0.06, DK + 3.25), (x - 0.35, f - 0.06, DK + 4.6), (x - 1.7, f - 0.06, DK + 4.6)], [(0, 1, 2, 3)], mix(C["glow"], C["teal_deep"], 0.6), face_out=(0, -1, 0))])
    line = [(x - 1.62 + 0.13 * i, f - 0.09, DK + 3.7 + 0.3 * math.sin(i * 1.3) * math.cos(i * 0.5)) for i in range(10)]
    glow += mat(GLOW, [tube(line, 0.03, C["glow"], 3, 1)])
    for i in range(3):
        parts += [lrod((x - 1.5 + i * 0.5, f - 0.02, DK + 2.45), (x - 1.5 + i * 0.5, f - 0.16, DK + 2.45), 0.14, C["soot"] if i else C["paint"], 8)]
    parts += [lbox((x + 1.0, f - 0.07, DK + 4.1 - 0.9 * i), (1.3, 0.08, 0.12), dark, bevel=0) for i in range(4)] + o.put(o.louvre(1.5, 1.0, 4, bone), (x - 1.0, f - 0.02, DK + 1.35))
    # bench with the chart recorder and sample bottles
    bx, by = 2.9, -4.9
    wood += [qt.plank((bx, by + 0.28 * i, DK + 2.75), (4.4, 0.27, 0.16), rng) for i in (-2, -1, 0, 1, 2)]
    parts += [lrod((bx + u, by + v, DK), (bx + u * 0.95, by + v, DK + 2.68), 0.08, C["steel"], 5) for u in (-2.0, 2.0) for v in (-0.5, 0.5)]
    parts += [lbox((bx - 0.9, by, DK + 3.2), (1.5, 1.0, 0.75), mix(bone, dark, 0.2), bevel=0.08, edge=True), lrod((bx - 1.45, by, DK + 3.75), (bx - 0.35, by, DK + 3.75), 0.3, BONE, 9)]
    parts += [put(lathe([(0.17, 0), (0.17, 0.45), (0.07, 0.55), (0.07, 0.68)], C["teal"], 7, [C["teal_deep"], C["teal"], C["metal"], C["metal"]]), (bx + 0.5 + 0.42 * i, by + 0.18 * (i % 2), DK + 2.83))[0] for i in range(4)]
    parts += [lbox((bx + 0.2, by + 2.0, DK + 0.62), (1.5, 1.3, 1.24), C["paint"], (0, 0, 14), bevel=0.08, edge=True)]
    cloths += mat(FABRIC, [lbox((bx + 0.2, by + 2.0, DK + 1.34), (1.35, 1.2, 0.2), C["canvas"], (0, 0, 14), bevel=0.06)])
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
        parts += [lbox((0.95, q - 0.12, z), (1.1, 0.16, 0.36), C["steel"], bevel=0), lrod((0.95, q, z), (0.95, q + 1.3, z + 0.1), 0.09, dark, 5)]
    for ob in qt.lantern((1.6, -1.4, 10.35), 0.95):
        glow.append(ob)


def gauge_boom(rng, parts, cloths, glow):
    """Mast at the corner, a lattice boom that can be swung in; its end carries the axle of the cup wheel and the small generator."""
    dark, steel = C["metal_dark"], C["steel"]
    top = V((MAST.x, MAST.y, 16.0))
    parts += [lrod(MAST - UP * 1.0, top, 0.24, steel, 8, end=0.14), lrod(MAST + UP * 0.2, MAST + UP * 1.6, 0.36, C["paint"], 8), lbox(MAST + UP * 0.1, (1.2, 1.2, 0.2), dark, bevel=0)]
    a0, b0 = MAST + V((-0.3, 0, 1.4)), HUB + V((0.2, 0.95, 0.0))
    way = (b0 - a0).normalized()
    up = (UP - way * way.z).normalized()
    side = way.cross(up)
    n = 7
    long = (b0 - a0).length
    at = lambda i, k_: a0 + way * long * i / n + {0: up * (0.95 - 0.5 * i / n), 1: side * 0.42 - up * 0.25, 2: -side * 0.42 - up * 0.25}[k_]
    for k_ in range(3):
        parts.append(lrod(at(0, k_), at(n, k_), 0.1, C["paint"] if k_ == 0 else steel, 5))
    for i in range(n):
        for k_ in (1, 2):
            parts.append(lrod(at(i, 0), at(i + 1, k_), 0.055, steel, 3))
            parts.append(lrod(at(i + 1, 0), at(i + 1, k_), 0.055, steel, 3))
        parts.append(lrod(at(i, 1), at(i + 1, 2), 0.05, steel, 3))
    # fork with bearings; the wheel turns in front of it
    parts += [lbox(HUB + V((0.1, 1.25, 0.1)), (1.5, 1.0, 1.5), mix(C["metal"], dark, 0.25), bevel=0.12, edge=True), lrod(HUB + V((0, 0.9, 0)), HUB + V((0, 0.35, 0)), 0.42, dark, 9), lrod(HUB + V((0.1, 1.7, 0.1)), HUB + V((0.1, 2.3, 0.1)), 0.5, C["paint"], 9)]
    parts += [lbox(HUB + V((0.1, 1.25, 1.0)), (1.1, 0.7, 0.3), dark, bevel=0)]
    for z0, t in ((15.4, 1.0), (12.0, 0.55)):  # stays
        parts.append(lrod((MAST.x, MAST.y, z0), a0 + way * long * t + up * 0.5, 0.055, dark, 4))
    for x, y in ((DX - 0.4, DY0 + 0.4), (DX - 0.4, DY1 - 0.4)):
        parts.append(lrod((MAST.x, MAST.y, 15.2), (x, y, DK + 3.3), 0.05, dark, 4))
    parts.append(hang(at(n, 1), (MAST.x, MAST.y, 5.2), 0.9, 0.09, C["rubber"], 4, 8))
    parts.append(hang((MAST.x, MAST.y, 5.2), (-4.6, 1.9, DK + 5.0), 0.8, 0.09, C["rubber"], 4, 6))
    # wind and rain on the mast
    for i in range(3):
        d = fl.polar(i * TAU / 3 + 0.4)
        parts += [lrod(top + UP * 0.2, top + UP * 0.2 + d * 0.95, 0.04, steel, 4), k.blob(top + UP * 0.2 + d * 1.0, (0.42, 0.42, 0.34), dark, detail=1, flat_below=0.4)]
    parts.append(lrod(top, top + UP * 0.35, 0.1, dark, 6))
    parts += [lrod((MAST.x, MAST.y, 13.6), (MAST.x + 1.5, MAST.y, 13.7), 0.06, steel, 4), put(lathe([(0.1, 0), (0.3, 0.12), (0.34, 0.9), (0.28, 0.9), (0.2, 0.3)], C["metal"], 8), (MAST.x + 1.5, MAST.y, 13.6))]
    glow += mat(GLOW, put(lathe([(0, 0), (0.17, 0.05), (0.17, 0.35), (0, 0.45)], C["lamp"], 6), (MAST.x, MAST.y, 16.35)))
    rag = [[(MAST.x - 0.1 - 1.9 * i / 4, MAST.y + 0.18 * math.sin(i * 1.7), 14.9 - 0.9 * j * (1 - 0.14 * i) - 0.1 * i) for j in range(2)] for i in range(5)]
    cloths += mat(FABRIC, cloth(rag, 0.05, C["paint"], lambda t, u: mix(C["paint"], C["canvas"], 0.35 * t)))


def gauge_station_wheel():
    """Cup wheel, axis along Y, origin on the axle: two rims, bent spokes, eleven cups; one of them is new."""
    rng = random.Random(62)
    parts, r, n = [], 2.55, 11
    for y in (-0.55, 0.3):
        parts.append(tube([(math.cos(i / 22 * TAU) * r, y, math.sin(i / 22 * TAU) * r) for i in range(23)], 0.1, C["steel"], 3, 1))
    for i in range(n):
        a = i / n * TAU
        d, t = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        new = i == 4
        tone = C["paint"] if new else tint(mix(C["metal"], C["metal_dark"], 0.25), rng, 0.1)
        rows = [[d * (r - 0.2 + 0.95 * u) + t * (0.55 * math.sin(u * 2.4)) + V((0, y, 0)) + d * (0.16 * (1 - (y + 0.12) ** 2 * 2)) * (u > 0.9) for y in (-0.85, -0.12, 0.6)] for u in (0, 0.35, 0.7, 1.0)]
        parts.append(cloth(rows, 0.09, tone, lambda p, q, tone=tone: mix(tone, C["rust"], 0.5 * max(0, p - 0.55) + 0.12 * math.sin(q * 9 + i))))
        if i % 2 == 0 or i == n - 1:
            for y, e in ((-0.55, -0.5), (0.3, 0.25)):
                parts.append(lrod(d * 0.25 + V((0, e * 0.6, 0)), d * r + V((0, y, 0)), 0.08, C["steel"], 4))
    parts += [lrod((0, -0.95, 0), (0, 0.95, 0), 0.16, C["metal_dark"], 8), lrod((0, -0.6, 0), (0, 0.35, 0), 0.42, C["metal_dark"], 10), lrod((0, -0.75, 0), (0, -0.6, 0), 0.3, C["paint"], 8)]
    return done(mat(METAL, parts), reach=1.0, ground=0.0)


def gauge_station_far():
    """Deck, roof, legs, mast, boom and wheel in flat pieces."""
    dark, canvas = C["metal_dark"], mix(C["canvas"], BONE, 0.3)
    p = [lbox((0, -2, DK - 0.4), (14, 12, 0.8), mix(dark, C["metal"], 0.25), bevel=0), lbox((-2.6, 1.9, DK + 2.8), (4.2, 1.9, 5.4), C["metal"], bevel=0), lbox((0, -7.8, DK + 1.9), (14, 0.15, 0.2), C["steel"], bevel=0), lbox((0, -7.8, DK + 3.3), (14, 0.15, 0.25), C["steel"], bevel=0)]
    p.append(make([(x, y, 9.0 + (2.6 - y) * 0.42 + dz) for dz in (0, -0.3) for x, y in ((-6.1, 3.9), (6.1, 3.9), (6.1, -7), (-6.1, -7))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], canvas))
    for s in (-1, 1):
        p += [lrod((s * 5.3, -2, -7.6), (s * 6.1, -7.3, DK - 0.8), 0.35, C["steel"], 4), lrod((s * 6.1, 3.5, -1), (s * 6.1, 3.5, DK - 0.8), 0.3, C["steel"], 4), lrod((s * 5.1, 2.6, DK), (s * 5.1, 2.6, 9), 0.2, C["steel"], 3), lrod((s * 5.1, -5.4, DK), (s * 5.1, -5.4, 12.3), 0.2, C["steel"], 3)]
    p += [lrod((MAST.x, MAST.y, DK), (MAST.x, MAST.y, 16.4), 0.26, C["steel"], 4), lbeam(MAST + UP * 1.8, HUB + V((0, 1, 0)), 0.9, mix(C["paint"], dark, 0.3), 0.7, bevel=0), lrod((MAST.x, MAST.y, 15.4), HUB + V((0, 1, 0.4)), 0.1, dark, 3), lbox(HUB + V((0, 1.2, 0)), (1.5, 1.2, 1.6), C["metal"], bevel=0)]
    n = 11
    rim = [tuple(HUB + V((math.cos(i / (2 * n) * TAU) * (3.4 if i % 2 else 2.7), y, math.sin(i / (2 * n) * TAU) * (3.4 if i % 2 else 2.7)))) for y in (-0.6, 0.4) for i in range(2 * n)]
    inner = [tuple(HUB + V((math.cos(i / (2 * n) * TAU) * 2.3, y, math.sin(i / (2 * n) * TAU) * 2.3))) for y in (-0.6, 0.4) for i in range(2 * n)]
    m = 2 * n
    faces = [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [(i, (i + 1) % m, 2 * m + (i + 1) % m, 2 * m + i) for i in range(m)] + [(m + i, m + (i + 1) % m, 3 * m + (i + 1) % m, 3 * m + i) for i in range(m)] + [(2 * m + i, 2 * m + (i + 1) % m, 3 * m + (i + 1) % m, 3 * m + i) for i in range(m)]
    p.append(make(rim + inner, faces, mix(C["metal"], dark, 0.3)))
    p += [lrod(HUB - V((math.cos(a), 0, math.sin(a))) * 2.5, HUB + V((math.cos(a), 0, math.sin(a))) * 2.5, 0.12, dark, 3) for a in (0.3, 1.35, 2.4)]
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
    place("gauge_station", folder / "final2")
    place("gauge_station_wheel", folder / "final2", HUB)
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
    far_piece("gauge_station", folder / "final2")
    shoot(folder / "gauge_lod", (40, -245, -20), (-3, 0, 3), 200, (900, 760))


# ---------------------------------------------------------------- Bubble Grotto: pieces that stand in front of the terrain wall

# What it is: the hall behind the lowest fall. Motif from the mouth: under a hole in the roof water runs down a pale flowstone into
# a sinter basin, dark layered walls and dripstone frame it, and where the light does not reach, mushrooms and moss glow.
# Every model has at most 900 triangles in all its pieces. Walls: origin on the floor at the terrain wall, front to -Y.

DRIP, DRIP_DARK, DRIP_PALE = mix(BONE, OCHRE, 0.25), mix(RUST_STONE, C["rock_dark"], 0.45), mix(BONE, (1, 1, 1), 0.12)

MOSSY = mix(fl.C["moss"], C["bark"], 0.45)
CAVE_STONE = mix(C["rock_dark"], (0.16, 0.15, 0.14), 0.35)


def cave_lean(z):
    """How far the wall of the hall has come inwards at this height."""
    return 22 * (1 - np.sqrt(np.maximum(1 - (np.clip(z, 0, 22) / 24) ** 2, 0)))


def loft(rows, colors, name="Loft", cap=(True, True)):
    """Skin through closed rings of points; a ring of one point closes the form."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_vector.new("paint")
    rings = []
    for row, tones in zip(rows, colors):
        ring = []
        for p, c in zip(row, tones):
            v = bm.verts.new(p)
            v[layer] = c
            ring.append(v)
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        n = max(len(a), len(b))
        for i in range(n):
            if len(a) == 1:
                bm.faces.new((a[0], b[(i + 1) % n], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[(i + 1) % n], b[0]))
            else:
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.normal_update()
    bm.verts.index_update()
    paints = [tuple(v[layer]) for v in bm.verts]
    bm.verts.layers.float_vector.remove(layer)
    ob = k._object(name, bm, DRIP)
    k._paint(ob, paints)
    return ob


def outward(ob, centre=None):
    """Turns a closed-sided form right side out: most faces look away from its axis."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    middle = centre or sum((v.co for v in bm.verts), V()) / len(bm.verts)
    total = 0.0
    for f in bm.faces:
        d = f.calc_center_median() - middle
        d.z = 0
        total += f.normal.dot(d) * f.calc_area()
    if total < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def drip(at, long, r, seed, down=True, sides=8, rows=7, lean=(0, 0), root=1.6):
    """Dripstone: hanging ones slim with a fine tip, standing ones blunt and stepped. Flutes wind a little, the foot melts into the rock."""
    rng = random.Random(seed)
    at, sign = V(at), -1 if down else 1
    lobes, phase = rng.choice((3, 4)), rng.uniform(0, TAU)
    oval = rng.uniform(0.8, 1.0)
    out, tones = [], []
    heights = [-root / long] + [(i / rows) ** (0.85 if down else 1.0) for i in range(rows)] + [1.0]
    for i, t in enumerate(heights):
        s = max(t, 0)
        if down:
            w = (1 - s) ** 0.8 * 0.88 + 0.1 + 0.9 * max(1 - s / 0.16, 0) ** 2
            w *= 1 + (0.16 if i % 2 else -0.07) * (1 - s)
        else:
            w = 1 - 0.62 * s**1.5 + 0.75 * max(1 - s / 0.2, 0) ** 2
            w *= 1.13 if i % 2 else 0.9
        if t < 0:
            w = 2.3 if down else 1.95
        bow = V((lean[0], lean[1], 0)) * s * s
        z = sign * long * t
        if i == len(heights) - 1:
            out.append([at + bow + UP * z])
            tones.append([DRIP_PALE])
            continue
        row, paint = [], []
        for q in range(sides):
            a = q / sides * TAU
            f = 1 + 0.13 * math.cos(lobes * a + phase + s * 1.6) + 0.06 * math.cos((lobes + 2) * a - phase)
            row.append(at + bow + V((math.cos(a) * r * w * f, math.sin(a) * r * w * f * oval, z + 0.12 * r * math.sin(a * 2 + i))))
            wet = 0.5 + 0.5 * math.cos(lobes * a + phase + 2.4)
            c = mix(DRIP, DRIP_DARK, 0.55 * wet * (1 - s) + 0.25 * max(0.3 - s, 0))
            c = mix(c, DRIP_PALE, min(max(s - 0.45, 0) * 1.3 + (0.3 if i % 2 else 0), 0.8))
            paint.append(mix(c, MINERAL, 0.22 * max(0.25 - s, 0) * 4 if not down else 0.0))
        out.append(row)
        tones.append(paint)
    return outward(loft(out, tones), None)


def sinter_done(parts, reach=2.5, angle=40):
    ob = k.keep(o.flat(parts), "Sinter")
    return k.finish(ob, shade=0.55, shade_color=(0.42, 0.42, 0.5), light=0.04, ground=0.0, reach=reach, mottled=0.05, smooth_angle=angle)


def pad(points, z0, z1, seed, down=True):
    """Skin of flowstone that a group grows from: it widens into roof or floor without an edge."""
    n = len(points)
    middle = sum((V((*p, 0)) for p in points), V()) / n
    rng = random.Random(seed)
    s = -1 if down else 1
    at = lambda f, z: [middle.lerp(V((*p, 0)), f * rng.uniform(0.93, 1.07)) + UP * s * (z + rng.uniform(-0.12, 0.12)) for p in points]
    rows = [at(1.75, -3.4), at(1.3, -1.3), at(0.98, z0 - 0.25), at(0.62, z1), [middle + UP * s * (z1 + 0.1)]] if down else [at(1.9, -1.6), at(1.35, -0.25), at(0.98, z0 + 0.12), at(0.62, z1), [middle + UP * s * z1]]
    return outward(loft(rows, [[CAVE_STONE] * n, [mix(CAVE_STONE, DRIP_DARK, 0.5)] * n, [mix(mix(DRIP, DRIP_DARK, 0.55), CAVE_STONE, 0.35)] * n, [mix(DRIP, DRIP_DARK, 0.25)] * n, [DRIP]]))


def ring_points(rx, ry, n, seed, jag=0.18):
    rng = random.Random(seed)
    return [(math.cos(i / n * TAU) * rx * rng.uniform(1 - jag, 1 + jag), math.sin(i / n * TAU) * ry * rng.uniform(1 - jag, 1 + jag)) for i in range(n)]


def grotto_hang_a():
    """Big group: one long stone off the middle, 7.5 studs, companions of every length. Origin at the ceiling."""
    parts = [pad(ring_points(3.0, 2.0, 11, 1), 0.1, 0.7, 1)]
    for x, y, long, r, sides, rows, lean in ((-0.7, 0.1, 7.6, 0.82, 8, 7, (0.15, 0)), (1.15, -0.4, 5.0, 0.62, 7, 5, (-0.1, 0.1)), (-2.1, -0.5, 3.6, 0.5, 6, 4, (0, 0)), (0.35, 0.95, 3.9, 0.5, 6, 4, (0, 0.1)), (2.4, 0.35, 2.5, 0.42, 6, 3, (0, 0)), (0.3, -1.15, 1.9, 0.3, 5, 3, (0, 0)), (-1.55, 0.95, 1.7, 0.3, 5, 3, (0, 0)), (1.8, -1.0, 1.3, 0.24, 5, 2, (0, 0))):
        parts.append(drip((x, y, -0.35), long, r, int(x * 10 + 50), True, sides, rows, lean, 0.3))
    return {SINTER: sinter_done(parts)}


def grotto_hang_b():
    """Small row along a crack in the roof, up to 3.8 studs."""
    parts = [pad(ring_points(2.7, 1.0, 9, 4), 0.05, 0.5, 2)]
    for x, y, long, r, sides, rows in ((-0.5, 0, 3.8, 0.48, 7, 5), (0.75, 0.25, 2.7, 0.38, 6, 4), (-1.7, -0.15, 2.0, 0.34, 5, 3), (1.85, -0.1, 1.5, 0.28, 5, 3), (0.15, -0.5, 1.2, 0.22, 5, 2)):
        parts.append(drip((x, y, -0.2), long, r, int(x * 10 + 80), True, sides, rows, (0, 0), 0.3))
    return {SINTER: sinter_done(parts)}


def grotto_stand_a():
    """Standing group, 5.6 high, the small ones still wet."""
    parts = [pad(ring_points(3.1, 2.3, 11, 7), 0.0, 0.5, 3, False)]
    for x, y, long, r, sides, rows, lean in ((-0.6, 0.35, 5.4, 0.95, 8, 7, (0.25, 0)), (1.35, -0.1, 3.5, 0.75, 8, 5, (-0.1, 0)), (-2.2, -0.35, 2.2, 0.6, 7, 4, (0, 0)), (0.4, -1.35, 1.5, 0.5, 6, 3, (0, 0)), (2.7, 0.7, 1.2, 0.42, 6, 2, (0, 0)), (-1.3, -1.5, 0.8, 0.36, 5, 2, (0, 0))):
        parts.append(drip((x, y, 0.2), long, r, int(x * 10 + 120), False, sides, rows, lean, 0.3))
    return {SINTER: sinter_done(parts)}


def grotto_stand_b():
    """Low group, 2.6 high."""
    parts = [pad(ring_points(1.9, 1.4, 9, 9), 0.0, 0.3, 4, False)]
    for x, y, long, r, sides, rows in ((-0.35, 0.2, 2.5, 0.55, 7, 4), (0.95, -0.15, 1.5, 0.45, 6, 3), (-1.3, -0.3, 0.9, 0.36, 5, 2), (0.25, -0.85, 0.6, 0.28, 5, 2)):
        parts.append(drip((x, y, 0.1), long, r, int(x * 10 + 160), False, sides, rows, (0, 0), 0.3))
    return {SINTER: sinter_done(parts)}


def grotto_column():
    """Floor and roof have met: a fluted pillar, waist above the middle, 19 high with 2 studs to sink into the roof."""
    zs = [-1.5, 0, 0.9, 2.3, 4.0, 6.2, 8.2, 10.2, 12.2, 14.0, 15.6, 17.0, 19.0]
    rs = [3.3, 2.7, 2.0, 1.85, 1.45, 1.5, 1.05, 0.95, 1.15, 1.25, 1.75, 2.5, 3.9]
    rows, tones, sides = [], [], 12
    for i, (z, r) in enumerate(zip(zs, rs)):
        row, paint = [], []
        for q in range(sides):
            a = q / sides * TAU
            f = 1 + 0.13 * math.cos(5 * a + z * 0.13) + 0.1 * math.cos(2 * a - z * 0.2 + 1)
            row.append(V((math.cos(a) * r * f + 0.45 * math.sin(z * 0.23), math.sin(a) * r * f * 0.9 + 0.3 * math.cos(z * 0.3), z + 0.25 * math.sin(a * 2 + z))))
            groove = 0.5 - 0.5 * math.cos(5 * a + z * 0.13)
            paint.append(mix(mix(DRIP, DRIP_PALE, 0.5 if i % 2 else 0), DRIP_DARK, 0.65 * groove + (0.2 if z > 14 or z < 1 else 0)))
        rows.append(row)
        tones.append(paint)
    parts = [outward(loft(rows, tones))]
    for a, r, long, w in ((0.5, 2.3, 3.4, 0.4), (2.3, 2.2, 4.4, 0.45), (3.9, 2.4, 2.6, 0.36), (5.2, 2.2, 3.8, 0.4)):  # hangs from the capital
        parts.append(drip((math.cos(a) * r, math.sin(a) * r, 17.0), long, w, int(a * 10), True, 6, 3, (0, 0), 0.3))
    for a, r, long, w in ((1.2, 2.6, 1.7, 0.5), (4.6, 2.7, 2.3, 0.55), (5.6, 2.9, 1.0, 0.4)):
        parts.append(drip((math.cos(a) * r, math.sin(a) * r, 0.1), long, w, int(a * 10 + 3), False, 6, 3, (0, 0), 0.6))
    return {SINTER: sinter_done(parts, 4)}


def bowl(x, y, rx, ry, top, sides, seed, low=-2.4, floor=0.55):
    """Sinter basin: curtain wall outside, a thin lip, pale green inside."""
    rng = random.Random(seed)
    s = [rng.uniform(0, TAU) for _ in range(3)]
    edge = lambda a: 1 + 0.09 * math.sin(2 * a + s[0]) + 0.07 * math.sin(3 * a + s[1]) + 0.03 * math.sin(7 * a + s[2])
    plan = ((1.34, low, 0), (1.2, 0.0, 0), (1.1, top * 0.5, 1), (1.06, top - 0.16, 1), (0.99, top, 0), (0.92, top - 0.1, 0), (0.82, top - floor, 0))
    rows, tones = [], []
    for j, (f, z, flute) in enumerate(plan):
        row, paint = [], []
        for q in range(sides):
            a = q / sides * TAU
            g = f * edge(a) + (0.035 if q % 2 else -0.035) * flute
            row.append(V((x + math.cos(a) * rx * g, y + math.sin(a) * ry * g, z + (0.07 * math.sin(4 * a + s[1]) if 2 < j < 6 else 0))))
            paint.append({0: DRIP_DARK, 1: mix(OCHRE, DRIP_DARK, 0.65), 2: mix(DRIP, OCHRE, 0.15 if q % 2 else 0.5), 3: mix(BONE, OCHRE, 0.2), 4: DRIP_PALE, 5: mix(BONE, MINERAL, 0.45), 6: mix(MINERAL, C["teal_deep"], 0.3)}[j])
        rows.append(row)
        tones.append(paint)
    rows.append([V((x, y, top - floor - 0.05))])
    tones.append([mix(MINERAL, C["teal_deep"], 0.6)])
    wall = loft(rows, tones)
    bm = bmesh.new()
    bm.from_mesh(wall.data)
    bm.normal_update()
    if sum(f.normal.z * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(wall.data)
    bm.free()
    n = sides // 2
    pool, deep = rgb(104, 172, 166), rgb(34, 92, 100)
    ring = [V((x + math.cos(i / n * TAU) * rx * 0.94 * edge(i / n * TAU), y + math.sin(i / n * TAU) * ry * 0.94 * edge(i / n * TAU), top - 0.2)) for i in range(n)]
    inner = [V((x, y, top - 0.2)).lerp(p, 0.6) for p in ring]
    water = make([V((x, y, top - 0.2))] + inner + ring, [(0, i + 1, (i + 1) % n + 1) for i in range(n)] + [(i + 1, n + i + 1, n + (i + 1) % n + 1, (i + 1) % n + 1) for i in range(n)], pool, [deep] + [mix(deep, pool, 0.35)] * n + [mix(pool, BONE, 0.25)] * n, face_out=(0, 0, 1))
    return wall, water


def grotto_basin():
    """11 wide, 7 deep: the big basin runs over into two small ones in front. The back stays open to the flowstone."""
    made = [bowl(0, 0.6, 4.5, 2.9, 1.15, 28, 3), bowl(-3.5, -2.2, 1.75, 1.3, 0.68, 14, 5, floor=0.35), bowl(1.9, -2.9, 1.5, 1.1, 0.5, 14, 8, floor=0.3)]
    return {SINTER: sinter_done([a for a, _ in made], 1.5, 48), WATER: k.keep([b for _, b in made], "Water")}


def grotto_flow():
    """Flowstone up the leaning wall, 9 wide, 18 high: curtains and bulges. From the lip high up the water falls free into the basin 5.6 in front."""
    nx, nz = 12, 18
    zs = [-2.0 + 21.0 * j / (nz - 1) for j in range(nz)]
    half = table([(-2, 5.4), (1, 4.9), (4, 4.1), (8, 3.5), (12, 3.4), (15, 3.9), (17.5, 4.6), (19, 5.2)])
    steps = ((1.7, 1.5), (4.3, 1.2), (7.0, 1.0), (10.2, 0.9), (13.6, 1.7))  # where a bulge ends below, how far it stands out

    def depth(u, z):
        d = 1.3 + 0.16 * max(7 - z, 0) + float(cave_lean(z)) * (1 if z < 17 else 1.0)
        for low, far in steps:
            t = (z - low - 0.5 * math.sin(u * 2.4 + low)) / 2.6
            if 0 <= t <= 1:
                d += far * (1 - t) ** 1.5 * min(t * 9, 1)
        flute = 0.26 * math.cos(u * 9.5 + math.sin(z * 0.35) * 0.9)
        return d + flute * (1 - u * u) - 2.6 * abs(u) ** 3.5

    at = lambda u, z: V((u * half(z) + 0.35 * math.sin(z * 0.5), -depth(u, z), z + 0.25 * math.sin(u * 5)))
    verts, paints = [], []
    for z in zs:
        for i in range(nx):
            u = -1 + 2 * i / (nx - 1)
            verts.append(at(u, z))
            bulge = depth(u, z) - 0.5 * (depth(u, z - 0.9) + depth(u, z + 0.9))
            c = mix(DRIP, DRIP_PALE, min(max(bulge * 1.1 + 0.15, 0), 1))
            c = mix(c, OCHRE, 0.3 * max(0, math.sin(u * 6 + 1)))
            c = mix(c, DRIP_DARK, min(max(-bulge * 1.3, 0) + 0.35 * math.exp(-((u - 0.05) / 0.25) ** 2), 0.8))
            c = mix(c, CAVE_STONE, min(0.95 * abs(u) ** 4 + 0.6 * max(z - 15.5, 0) / 3, 0.95))
            paints.append(mix(c, MINERAL, 0.3 * max(1 - max(z, 0) / 3, 0)))
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)]
    parts = [make(verts, faces, DRIP, paints, face_out=(0, -1, 0), name="Flow")]
    for u, z, long, r in ((-0.72, 13.9, 3.0, 0.34), (-0.42, 13.6, 4.4, 0.42), (0.46, 13.7, 3.6, 0.38), (0.74, 14.1, 2.2, 0.3), (-0.5, 7.0, 1.7, 0.26), (0.55, 4.4, 1.8, 0.28)):
        parts.append(drip(at(u, z + 0.7) + V((0, 0.3, 0)), long + 0.5, r, int(z * 7 + u * 9), True, 6 if long > 2.5 else 5, 4 if long > 2.5 else 3, (0, 0), 0.2))
    lip = at(0.03, 14.4)
    m, tones, rows = 10, [], []
    for j in range(m):
        t = max(j - 1, 0) / (m - 2)
        y = lip.y + (1.3 if j == 0 else -0.3 if j == 1 else -0.55)
        z = 15.15 if j == 0 else 14.85 - 13.95 * t ** 1.1
        w = 0.65 + 0.6 * t
        for i, q in enumerate((-1, -0.45, 0.1, 0.55, 1)):
            rows.append(V((lip.x + q * w + 0.07 * math.sin(j * 2.1 + i * 1.7), y - 0.16 * (i in (1, 3)) + 0.05 * math.sin(j + i), z - 0.25 * (i % 2))))
            tones.append(mix(rgb(120, 182, 184), geo.FOAM, min((0.55 if i in (1, 3) else 0.15) + 0.35 * t ** 4, 1)))
    water = make(rows, [(j * 5 + i, j * 5 + i + 1, (j + 1) * 5 + i + 1, (j + 1) * 5 + i) for j in range(m - 1) for i in range(4)], rgb(120, 182, 184), tones, face_out=(0, -1, 0), name="Water")
    print("LIP", [round(v, 2) for v in lip])
    return {SINTER: sinter_done(parts, 2, 50), WATER: water}


def grotto_wall(seed, width, high, profile, tops, dip, triangles, cracks=(), gone=(), stones=(), extra=None, thick=(1.5, 3.2)):
    """Layered rock in front of the terrain: `profile` (z, how far it stands out), `tops` (x, height). The flanks run back into the wall."""
    strata = beds(-4, high + 8, dip, seed, [(width * 0.12, 0.25, 0.9)], 1.0, 0.75, thick)
    out = table([(z, d) for z, d in profile])
    top = table([(x, z) for x, z in tops])
    half = width / 2

    def field(p):
        x, y, z, h = p[..., 0], p[..., 1], p[..., 2], strata.height(p)
        front = out(z) * (1 - 0.45 * np.clip(np.abs(x) / half, 0, 1.2) ** 3) + cave_lean(z) + 0.5 * np.sin(x * 0.55 + seed) - 0.012 * x * x
        d = (-y - front) * 0.9
        d = d + strata.eaten(p, h) * 0.9 + strata.blocks(x, h, (2.4, 5.5), 0.95)
        d = geo.smax(d, np.abs(x + 0.25 * z * 0.2) - half + 0.5 * np.sin(z * 0.9 + seed) + np.clip(-y, 0, 9) * 0.25, 0.2)
        d = geo.smax(d, z - top(x) - 0.25 * np.clip(y + 2, -3, 3), 0.15)
        for values in gone:
            d = geo.missing(d, p, h, *values)
        for values in cracks:
            d = geo.fissure(d, p, *values)
        return np.maximum(np.maximum(d, y - 1.9), -2.4 - z)

    rubble = (lambda: [pebble(at, size, turn, seed * 10 + i, None, None, 0) for i, (at, size, turn) in enumerate(stones)]) if stones else ()
    return geo.quarry(field, strata, (-half - 1, -10, -2.4), (half + 1, 1.9, max(t for _, t in tops) + 1.5), 0.29, triangles, lambda c: (c[:, 1] > 1.6) | (c[:, 2] < -2.1) | (c[:, 1] > 1.5 - cave_lean(c[:, 2] - 2)), seed, None, rubble, relax=1, reach=4, ground=0.05)


def grotto_wall_a():
    """14 wide, 12 high: the upper beds stand out like a roof, below them a dry hollow one can look into."""
    rock = grotto_wall(81, 14, 12, [(-2, 3.4), (0.5, 3.2), (1.8, 2.5), (3.2, 1.2), (5.5, 0.9), (7.2, 1.9), (8.4, 4.0), (10, 4.5), (11.5, 4.0), (13, 3.2)], [(-7, 12.6), (-5.2, 12.8), (-5.0, 10.4), (-2.6, 10.9), (-2.4, 13.4), (2.2, 13.0), (2.5, 11.4), (7, 12.2)], (4, 0), 800,
                       [(-2.4, 0.08, 6.4, 13, 0.5, 3.5), (3.6, -0.05, -1, 5.5, 0.4, 2.5)], [((4.6, -4.4, 9.6), (3.4, 3.6, 2.6), 8)], [((-4.4, -4.1, 0.2), (2.2, 1.7, 1.4), (8, 12, 20)), ((1.2, -4.2, 0.0), (1.3, 1.1, 0.9), (0, 10, 60))])
    return {ROCK: rock}


def grotto_wall_b():
    """14 wide, 12 high: three ledges that step back, split by a deep cleft."""
    rock = grotto_wall(84, 14, 12, [(-2, 4.6), (0.6, 4.5), (2.4, 4.2), (3.1, 3.0), (5.6, 2.9), (6.4, 3.3), (7.2, 2.3), (9.6, 2.4), (10.4, 3.2), (13, 2.8)], [(-7, 10.4), (-4.2, 11.6), (-3.9, 9.6), (-1.0, 9.9), (-0.7, 13.2), (3.4, 13.6), (3.7, 11.9), (7, 11.2)], (-6, 0), 800,
                       [(-0.9, 0.1, -2, 11, 1.0, 5.0), (4.4, -0.04, 3, 12, 0.4, 2.5)], [((-4.8, -4.2, 5.2), (3.6, 3.0, 2.4), -6)], [((2.8, -5.0, 0.1), (2.0, 1.7, 1.3), (0, 16, 30))])
    return {ROCK: rock}


def grotto_wall_c():
    """12 wide, 9.5 high: a leaning slab on a heap of its own blocks, for corners beside the ways."""
    rock = grotto_wall(87, 12, 9, [(-2, 2.8), (0.5, 2.6), (2.2, 2.2), (4, 2.6), (6, 3.6), (7.6, 4.3), (9, 3.9), (11, 3.2)], [(-6, 7.6), (-3.2, 8.4), (-2.9, 10.6), (1.0, 10.1), (1.3, 7.6), (4, 7.1), (4.3, 5.2), (6, 4.6)], (11, 0), 640,
                       [(1.7, 0.16, -2, 9, 0.7, 4)], [], [((3.0, -3.9, 0.5), (3.0, 2.4, 2.1), (12, 18, 20)), ((-2.6, -4.0, 0.2), (2.3, 1.9, 1.5), (0, -14, 50)), ((0.6, -4.9, 0.0), (1.4, 1.2, 0.9), (0, 8, 0))])
    return {ROCK: rock}


def grotto_skylight():
    """Collar of rock round a hole in the roof, 14 wide, opening 6.5, tilted like the roof there (front higher). The pane inside is the sky, roots and creepers come in."""
    strata = beds(-8, 6, (5, -4), 93, [(1.5, 0.2, 0.8)], 1.0, 0.8, (0.9, 1.9))

    def field(p):
        x, y, z, h = p[..., 0], p[..., 1], p[..., 2] + 0.5 * p[..., 1], strata.height(p)
        a, r = np.arctan2(y, x), np.hypot(x, y * 1.12)
        outer = r - (6.9 + 0.55 * np.sin(2 * a + 1) + 0.5 * np.sin(5 * a)) + np.clip(0.2 - z, 0, 9) * 0.62
        hole = (3.25 + 0.35 * np.sin(3 * a + 2) + 0.3 * np.sin(4 * a)) + np.clip(-z, 0, 9) * 0.12 - r
        d = geo.smax(outer, -z - 2.9 - 0.8 * np.sin(a * 2 + 0.6) - 0.5 * np.sin(5 * a + 1), 0.15)
        d = d + strata.eaten(p, h) * 0.7 + strata.blocks(a * 5, h, (2.0, 4.6), 0.55)
        return np.maximum(geo.smax(d, hole + 0.5 * strata.eaten(p, h), 0.15), z - 2.0)

    rock = geo.quarry(field, strata, (-8.4, -8, -8.5), (8.4, 8, 6.5), 0.29, 600, lambda c: c[:, 2] + 0.5 * c[:, 1] > 1.75, 93, None, (), relax=1, reach=3, ground=0.0)
    n = 9
    pane = make([V((0, 0, -1.3))] + [V((math.cos(i / n * TAU) * 4.0, math.sin(i / n * TAU) * 3.7, -1.3 - 1.85 * math.sin(i / n * TAU))) for i in range(n)], [(0, i + 1, (i + 1) % n + 1) for i in range(n)], BONE, [rgb(226, 240, 236)] + [rgb(150, 196, 200)] * n, face_out=(0, 0, -1))
    leaves = skin_of(94)
    rng = leaves.rng
    for a, long in ((0.7, 4.6), (1.1, 2.8), (3.6, 3.6), (4.1, 5.4), (5.5, 2.6)):
        d = fl.polar(a)
        p = d * 3.3 - UP * (2.2 + 0.5 * d.y * 3.3)
        pts = [p + UP * 1.2, p - d * 0.35 - UP * 0.4, p - d * 0.3 - UP * long * 0.5, p - d * 0.45 - UP * long]
        leaves.stick([(q, 0.11 * (1 - 0.22 * i)) for i, q in enumerate(pts)], [C["bark_dark"], C["bark"], fl.C["moss"]])
        for i in range(1, int(long)):
            q = pts[1].lerp(pts[3], i / long)
            for s in (-1, 1):
                leaves.leaf(q, (V((-d.y, d.x, 0)) * s - UP * 0.5).normalized(), (-d + UP * 0.4).normalized(), rng.uniform(0.5, 0.8), 0.42, fl.C["deep"], mix(fl.C["teal"], fl.C["olive"], 0.5), soft=0)
    return {ROCK: rock, GLOW: pane, LEAVES: leaves.object("Leaves")}


def cave_shroom(leaves, glow, at, high, size, lean, seed, sides=9):
    """Slim stalk with a skirt, a drawn-down hat with a torn edge; the light sits under the hat."""
    rng = random.Random(seed)
    at, lean = V(at), V((*lean, 0))
    top = at + lean * high + UP * high
    pts = [at - UP * 0.3, at + lean * high * 0.15 + UP * high * 0.35, at + lean * high * 0.55 + UP * high * 0.72, top]
    leaves.stick([(p, size * f) for p, f in zip(pts, (0.2, 0.12, 0.1, 0.12))], [mix(C["bark"], BONE, 0.35), mix(BONE, C["teal"], 0.2), BONE], 5)
    way = (lean * 0.6 + UP).normalized()
    side = way.orthogonal().normalized()
    other = way.cross(side)
    dome, rim, inner = [], [], []
    for i in range(sides):
        a = i / sides * TAU
        d = side * math.cos(a) + other * math.sin(a)
        w = 1 + 0.12 * math.sin(i * 2.4 + seed) + rng.uniform(-0.05, 0.05)
        dome.append(top + d * size * 0.52 * w + way * size * 0.34)
        rim.append(top + d * size * w - way * size * (0.2 + 0.14 * math.sin(i * 1.9 + seed)))
        inner.append(top + d * size * 0.93 * w - way * size * (0.22 + 0.14 * math.sin(i * 1.9 + seed)))
    tip = top + way * size * 0.62 + side * size * 0.1
    dark, lit = mix(C["teal_deep"], C["bark_dark"], 0.35), mix(C["teal"], BONE, 0.25)
    n = sides
    leaves.patch([tip, *dome, *rim], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [q for i in range(n) for q in ((1 + i, 1 + n + i, 1 + n + (i + 1) % n), (1 + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n))], [mix(dark, lit, 0.5)] + [dark if i % 2 else mix(dark, lit, 0.4) for i in range(n)] + [lit] * n, way, top - way * size * 0.5, 0.75)
    hub = top + way * size * 0.08
    glow.patch([hub, *inner], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], [mix(C["glow"], C["teal"], 0.45)] + [C["glow"] if i % 2 else mix(C["glow"], C["teal"], 0.25) for i in range(n)], -way)


def grotto_shrooms(spots, seed):
    leaves, glow = skin_of(seed), skin_of(seed + 1)
    for i, (x, y, high, size, lx, ly) in enumerate(spots):
        cave_shroom(leaves, glow, (x, y, 0), high, size, (lx, ly), seed + i, 9 if size > 0.6 else 7 if size > 0.35 else 5)
    rng = leaves.rng
    for i in range(6):  # scales at the foot
        x, y, *_ = spots[i % len(spots)]
        d = fl.polar(rng.uniform(0, TAU))
        leaves.leaf(V((x, y, -0.05)) + d * 0.2, d + UP * 0.5, UP, 0.7, 0.4, C["bark_dark"], mix(C["teal"], BONE, 0.3), soft=0)
    return {LEAVES: leaves.object("Leaves"), GLOW: glow.object("Glow")}


def grotto_shrooms_a():
    """Nine cave mushrooms up to 4.6 high, they lean away from the wall behind them (+Y)."""
    return grotto_shrooms([(0, 0.3, 4.3, 1.25, 0.06, -0.14), (-1.25, 0.1, 3.0, 0.95, -0.12, -0.1), (1.2, 0.35, 2.3, 0.8, 0.16, -0.08), (-0.5, -0.8, 1.7, 0.62, -0.05, -0.2), (0.75, -0.75, 1.2, 0.5, 0.1, -0.2), (-2.1, -0.4, 1.3, 0.48, -0.2, -0.1), (1.95, -0.25, 0.95, 0.38, 0.2, -0.1), (0.1, -1.35, 0.6, 0.27, 0, -0.1), (-1.4, -1.1, 0.7, 0.3, -0.1, -0.1)], 300)


def grotto_shrooms_b():
    """Five small ones, 1.9 high."""
    return grotto_shrooms([(0, 0, 1.8, 0.68, 0.05, -0.1), (0.75, 0.15, 1.1, 0.46, 0.15, -0.05), (-0.7, -0.1, 1.3, 0.5, -0.14, -0.1), (0.25, -0.6, 0.6, 0.28, 0, -0.1), (-0.45, -0.65, 0.45, 0.22, -0.1, -0.1)], 320)


def grotto_moss():
    """Cushion of moss, 5 x 3, lies on the floor or over the foot of a wall; fine stalks carry drops of light."""
    leaves, glow = skin_of(340), skin_of(341)
    rng = leaves.rng
    # cushions of every size grow into each other; each one bulges to its own side, sags, and creeps out in tongues
    for cx, cy, r, h in ((-0.9, 0.1, 1.5, 0.52), (0.9, 0.35, 1.2, 0.42), (0.5, -0.75, 0.9, 0.3), (2.0, -0.2, 0.7, 0.24), (-1.75, -0.5, 0.6, 0.2), (0.0, 0.85, 0.62, 0.36), (-0.35, -0.8, 0.55, 0.34)):
        n = 7 if r > 0.65 else 5
        side = V((rng.uniform(-0.28, 0.28) * r, rng.uniform(-0.25, 0.25) * r, 0))
        middle = V((cx, cy, h)) + side
        turn = rng.uniform(0, TAU)
        ring = [side + V((cx + math.cos(i / n * TAU + turn) * r * rng.uniform(0.4, 0.74), cy + math.sin(i / n * TAU + turn) * r * rng.uniform(0.36, 0.66), h * rng.uniform(0.42, 0.98))) for i in range(n)]
        rim = [V((cx + math.cos(i / n * TAU + turn) * r * (wide := rng.uniform(0.72, 1.22)), cy + math.sin(i / n * TAU + turn) * r * wide * 0.85, -0.45)) for i in range(n)]
        leaves.patch([middle, *ring, *rim], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [q for i in range(n) for q in ((1 + i, 1 + n + i, 1 + n + (i + 1) % n), (1 + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n))], [mix(MOSSY, C["olive"], 0.45)] + [mix(mix(MOSSY, C["teal"], rng.uniform(0.05, 0.5)), C["olive"], rng.uniform(0, 0.4)) for _ in range(n)] + [mix(C["teal_deep"], MOSSY, rng.uniform(0.25, 0.6)) for _ in range(n)], UP, middle - UP * r, 0.7)
        for i in range(int(6 * r) if r > 0.65 else 0):
            a, f = rng.uniform(0, TAU), rng.uniform(0, 0.75)
            p = V((cx + math.cos(a) * r * f, cy + math.sin(a) * r * f * 0.9, h * (1 - 0.5 * f)))
            d = fl.polar(a)
            tall = rng.uniform(0.25, 0.6)
            leaves.strip([p - UP * 0.35, p + UP * tall * 0.6 + d * 0.05, p + UP * tall + d * 0.12], fl.polar(a + 1.57), 0.07, (fl.C["moss"], mix(C["teal"], C["glow"], 0.3)), d, soft=0)
            q, w = p + UP * tall + d * 0.12, rng.uniform(0.07, 0.12)
            b = V((-d.y, d.x, 0))
            glow.patch([q + UP * w * 1.3, q + b * w, q + d * w, q - b * w, q - d * w, q - UP * w], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)], [C["glow"]] * 6, UP, q, 1)
    return {LEAVES: leaves.object("Leaves"), GLOW: glow.object("Glow")}


def grotto_threads():
    """Curtain of glow threads under the roof, 5 wide: fine lines, drops of light on them, closest at the ends. Origin at the ceiling."""
    leaves, glow = skin_of(360), skin_of(361)
    rng = leaves.rng
    for i in range(15):
        x, y = -2.2 + 4.4 * i / 14 + rng.uniform(-0.25, 0.25), 0.7 * math.sin(i * 1.9) + rng.uniform(-0.3, 0.3)
        long = rng.uniform(1.2, 2.4) + 2.6 * math.exp(-((x - 0.5) / 1.0) ** 2)
        a = rng.uniform(0, math.pi)
        leaves.strip([V((x, y, 3)), V((x, y, -long))], fl.polar(a), 0.06, (C["bark_dark"], mix(C["teal"], BONE, 0.4)), fl.polar(a + 1.57), soft=0)
        for t in ((0.3, 0.62, 0.84, 1.0) if long > 2.6 else (0.55, 1.0)):
            q, w = V((x, y, -long * t)), 0.03 + 0.035 * t
            ring = [q + fl.polar(a + s * TAU / 3) * w for s in range(3)]
            glow.patch([q + UP * w * 2.6, *ring, q - UP * w * 1.6], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)], [C["glow"]] * 5, UP, q, 1)
    return {LEAVES: leaves.object("Threads"), GLOW: glow.object("Glow")}


# The hall as tools and terrain know it (world/Meadow3Plan.luau CAVES, widened in pompom_meadow.luau), in the axes of Roblox
HALL = V((205, -24, -204))
HALL_R = V((24, 24, 22))
TUNNELS = [([(205, -28.5, -158), (205, -24, -178), (205, -24, -196)], 21, 17), ([(190, -24, -208), (184, -24, -210), (140, -10, -222)], 16, 14)]
SHAFT = (223, -200, 6.5, -22, 20)


def cave_gap(X, Y, Z):
    """Kit.caveDistance for the hall, arrays."""
    wall = (np.sqrt(((X - HALL.x) / HALL_R.x) ** 2 + ((Y - HALL.y) / HALL_R.y) ** 2 + ((Z - HALL.z) / HALL_R.z) ** 2) - 1) * 22
    best = np.maximum(wall, HALL.y - Y)
    best = np.minimum(best, np.maximum(np.hypot(X - SHAFT[0], Z - SHAFT[1]) - SHAFT[2], np.maximum(SHAFT[3] - Y, Y - SHAFT[4])))
    for points, width, high in TUNNELS:
        for a, b in zip(points, points[1:]):
            ex, ez = b[0] - a[0], b[2] - a[2]
            t = np.clip(((X - a[0]) * ex + (Z - a[2]) * ez) / (ex * ex + ez * ez), 0, 1)
            side = np.hypot(X - a[0] - ex * t, Z - a[2] - ez * t)
            floor = a[1] + (b[1] - a[1]) * t
            over = np.maximum(Y - floor - (high - width / 2), 0)
            best = np.minimum(best, np.maximum(np.hypot(side, over) - width / 2, floor - Y))
    return best


def on_wall(model, phi, scale=1.0, back=0.97, dy=0.0, turn=0.0):
    """Place on the wall: phi in degrees from north (-Z) to east (+X), looks to the middle."""
    a = math.radians(phi)
    return (model, HALL.x + HALL_R.x * math.sin(a) * back, HALL.y + dy, HALL.z - HALL_R.z * math.cos(a) * back, 180 - phi + turn, scale)


def roof(x, z):
    return HALL.y + HALL_R.y * math.sqrt(max(1 - ((x - HALL.x) / HALL_R.x) ** 2 - ((z - HALL.z) / HALL_R.z) ** 2, 0))


def up_there(model, x, z, yaw, scale=1.0, dy=0.0):
    return (model, x, roof(x, z) + dy, z, yaw, scale)


# model, x, y, z, yaw (Roblox axes, studs of the map)
GROTTO = [
    ("grotto_flow", 205, -24, -225.0, 180, 1), ("grotto_basin", 205, -24, -219.2, 180, 1), up_there("grotto_skylight", 205, -213.5, 180),
    on_wall("grotto_wall_b", 35, 1.2), on_wall("grotto_wall_a", -32, 1.2), on_wall("grotto_wall_c", 71, 1.1), on_wall("grotto_wall_a", -124, 1.25), on_wall("grotto_wall_c", 133, 1.25),
    ("grotto_column", 216.8, -24, -213.8, 30, 1),
    up_there("grotto_hang_a", 196.0, -213.0, 200, 1.15), up_there("grotto_hang_a", 215, -199, 60), up_there("grotto_hang_b", 212.5, -211, 170), up_there("grotto_hang_b", 194, -199, 100, 1.2), up_there("grotto_hang_b", 200.5, -190.5, 10),
    ("grotto_stand_a", 196.0, -24, -218.0, 190, 1), ("grotto_stand_b", 211.8, -24, -218.4, 150, 1), ("grotto_stand_b", 223.6, -24, -210.5, 110, 1.1), ("grotto_stand_b", 191.5, -24, -192.5, 320, 1.2),
    ("grotto_shrooms_a", 212.9, -24, -220.8, 165, 1), ("grotto_shrooms_a", 191.6, -24, -214.6, 220, 1.15), ("grotto_shrooms_b", 220.0, -24, -213.2, 130, 1), ("grotto_shrooms_b", 189.2, -24, -195.4, 290, 1.1), ("grotto_shrooms_b", 220.0, -24, -189.8, 50, 1.1),
    ("grotto_moss", 199.4, -24, -215.4, 200, 1), ("grotto_moss", 213.6, -24, -216.6, 130, 0.9), ("grotto_moss", 221.0, -24, -192.5, 70, 1), ("grotto_moss", 188.4, -24, -198.6, 280, 1),
    up_there("grotto_threads", 200, -206, 15), up_there("grotto_threads", 210, -204.5, 340), up_there("grotto_threads", 196.5, -193, 60),
]


def hall_land():
    """Inside of the cave as the terrain shows it: soft, without any edge."""
    clay = geo.Clay((-26, -26, -6), (38, 50, 27), 1.5)
    p = clay.p
    gap = cave_gap(HALL.x - p[..., 0], HALL.y + p[..., 2], HALL.z + p[..., 1]) + geo.noise(p, 9, 4) * 1.3
    ob = clay.mesh(-gap, 9000, lambda q: (np.abs(q[:, 1]) > 49) | (q[:, 0] > 37) | (q[:, 2] > 26) | (q[:, 0] < -25.5) | (q[:, 1] < -25.5), 2, name="Floor")
    geo.paint(ob, lambda q, n: geo.blend(np.array(rgb(96, 90, 84)), np.array(rgb(72, 70, 70)), np.clip(0.5 + geo.noise(q, 6, 3), 0, 1)))
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob["scene"], ob["look"] = 1, "plain"
    return ob


def to_blender(x, y, z):
    return V((HALL.x - x, z - HALL.z, y - HALL.y))


def grotto_scene(folder, args):
    made, total = {}, 0
    for model, x, y, z, yaw, scale in GROTTO:
        at = to_blender(x, y, z)
        if model not in made:
            made[model] = place(model, folder / "final", at, yaw)
            copies = made[model]
        else:
            copies = again(made[model], at, yaw)
        for ob in copies:
            ob.scale = (scale,) * 3
        total += sum(count_of(ob) for ob in made[model])
        print("PUT", model, round(x, 1), round(y, 1), round(z, 1), round(yaw, 1), scale)
    print("GROTTO all", total)
    hall_land()
    qt.studio()
    scene = bpy.context.scene
    sun = bpy.data.objects["Sun"]
    sun.hide_render = True
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.3

    def lamp(kind, at, power, color, size=1.0, to=None, angle=50):
        light = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", kind))
        light.data.energy, light.data.color = power, color
        light.data.shadow_soft_size = size
        light.location = at
        if kind == "SPOT":
            light.data.spot_size, light.data.spot_blend = math.radians(angle), 0.5
            light.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(light)
    lamp("SPOT", to_blender(205, -5.2, -213.5), 16000, (0.78, 0.95, 1.0), 2.0, to_blender(205, -24, -219), 74)
    lamp("POINT", to_blender(215, -17, -197), 5000, (1, 0.72, 0.4), 0.6)
    lamp("POINT", to_blender(203, -14, -200), 3500, (0.55, 0.85, 0.85), 3)
    for model, x, y, z, yaw, scale in GROTTO:
        if "shrooms_a" in model:
            lamp("POINT", to_blender(x + (205 - x) * 0.12, y + 3, z + (-204 - z) * 0.12), 700, (0.4, 1, 0.9), 0.5)
    lamp("POINT", to_blender(205, -14, -166), 9000, (0.8, 0.92, 1), 4)
    dummy(to_blender(209, -24, -200))
    eye = lambda *p: to_blender(*p)
    frames(folder, "grotto", {
        "mouth": (eye(205, -17, -172), eye(205, -16, -215), 20, (1300, 850)),
        "middle": (eye(212.5, -16, -185), eye(202, -17, -214), 18, (1300, 850)),
        "north": (eye(206, -19, -203), eye(205, -17, -222), 18, (1200, 850)),
        "west": (eye(221, -18, -207), eye(190, -17, -205), 18, (1200, 850)),
        "east": (eye(188, -18, -204), eye(222, -17, -206), 18, (1200, 850)),
        "south": (eye(206, -17, -220), eye(204, -18, -190), 16, (1200, 850)),
    }, args)


# Boxes and named points, by eye from the profiles; the meshes themselves never collide
def grotto_facts():
    lean = lambda z: float(cave_lean(z))
    face = lambda z, out: -(lean(z) + out)
    def wall(width, rows):
        return [solid((x, (face((z0 + z1) / 2, out) + 1.5) / 2, (z0 + z1) / 2), (w * width, 1.5 - face((z0 + z1) / 2, out), z1 - z0)) for x, w, z0, z1, out in rows]
    lamp = lambda x, y, z: {"light": spot(x, y, z)}
    return {
        "grotto_flow": ({"lip": spot(0.4, -7.8, 14.7, (0, -1)), "foot": spot(0.4, -7.8, 1.0, (0, -1))}, [solid((0, -1.0, 7), (6.4, 4.6, 16))], "Stands against the back wall, origin 21 studs north of the middle of the hall. Water falls free from `lip` to `foot`, 5.6 to 7.8 in front of the wall: into grotto_basin 5.8 in front."),
        "grotto_basin": ({"splash": spot(0.4, -2, 1.0), "seat": spot(-3.2, 3.0, 1.15, (-1, 0.5))}, [solid((0, 0.6, 0.05), (8.4, 5.6, 1.1), walk=True), solid((-3.5, -2.2, -0.1), (3.3, 2.4, 0.9), walk=True), solid((1.9, -2.9, -0.2), (2.8, 2.0, 0.9), walk=True)], "Water 0.95 over the floor, rim 1.15. One can wade in: the floor box ends at 0.6."),
        "grotto_skylight": ({"light": spot(0, 0, -2.4), "spray": spot(0, 0, -5)}, [], "Origin at the roof. Tilted with the roof there: front (-Z) higher. `glow` is the sky: place with lit = true; hang a SpotLight that looks down on `light`."),
        "grotto_wall_a": ({}, wall(14, [(0, 0.95, -2, 2.2, 2.4), (0, 0.9, 2.2, 7, 0.9), (0, 0.9, 7, 11, 3.6)]), "Dry hollow under a roof of rock. Back to the terrain, leans in with the wall of the hall."),
        "grotto_wall_b": ({}, wall(14, [(0, 0.95, -2, 2.6, 3.8), (0, 0.9, 2.6, 6.8, 2.4), (0, 0.9, 6.8, 11, 1.9)]), "Ledges that step back. Back to the terrain."),
        "grotto_wall_c": ({}, wall(12, [(0, 0.95, -2, 4, 2.0), (-0.6, 0.85, 4, 8, 3.2)]) + [solid((3.0, -3.9, 0.5), (3.0, 2.4, 2.1), Matrix.Rotation(math.radians(18), 3, "Z"))], "Slab on its own blocks. Back to the terrain."),
        "grotto_column": ({}, [solid((0.2, 0.1, 8), (3.4, 3.2, 18))], "19 high: 2 to 3 studs belong into the roof."),
        "grotto_stand_a": ({}, [solid((-0.5, 0.35, 2.4), (1.9, 1.8, 5.2)), solid((1.35, -0.1, 1.5), (1.5, 1.4, 3.4))], ""),
        "grotto_stand_b": ({}, [solid((-0.3, 0.2, 1.1), (1.2, 1.1, 2.6))], ""),
        "grotto_hang_a": ({"drip": spot(-0.55, 0.1, -7.9)}, [], "Origin at the roof."),
        "grotto_hang_b": ({"drip": spot(-0.5, 0, -4.0)}, [], "Origin at the roof."),
        "grotto_shrooms_a": (lamp(0.1, -1.0, 3.4), [], "Leans away from what stands behind it. Light (70, 255, 225), range 14."),
        "grotto_shrooms_b": (lamp(0, -0.4, 1.4), [], "Light only if the budget allows."),
        "grotto_moss": ({}, [], "Lies on the floor or over the foot of a wall."),
        "grotto_threads": ({}, [], "Origin at the roof, lines run 3 studs into it. No shadow."),
    }


spot, solid = qt.spot, qt.solid


def box_frames(boxes, at, yaw=0.0):
    """Collider boxes as thin frames, read back from Roblox axes."""
    back = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).transposed()
    spin = Matrix.Rotation(math.radians(yaw), 3, "Z")
    for c in boxes:
        rx, ry, rz = (math.radians(a) for a in c["turn"])
        r = Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rz, 3, "Z")
        h = V(c["size"]) / 2
        corner = lambda n: V(at) + spin @ (back @ (V(c["at"]) + r @ V([(1 if n & b else -1) * e for b, e in zip((1, 2, 4), h)])))
        for a in range(8):
            for bit in (1, 2, 4):
                if not a & bit:
                    ob = rod(corner(a), corner(a | bit), 0.06, (0.1, 0.5, 1) if c["walk"] else (1, 0.3, 0), 4)
                    k._paint(ob, [tuple(ob["color"])] * len(ob.data.vertices))
                    ob.name, ob["look"] = "Frame", "plain"


def sheet_scene(folder, args):
    """All parts side by side in plain daylight; second picture with the boxes."""
    rows = (("wall_a", "wall_b", "wall_c", "flow"), ("column", "skylight", "basin", "stand_a", "stand_b"), ("hang_a", "hang_b", "threads", "shrooms_a", "shrooms_b", "moss"))
    lift = {"hang_a": 8.5, "hang_b": 5, "threads": 6, "skylight": 9}
    facts = grotto_facts()
    for r, names in enumerate(rows):
        x = 0
        wide = {0: 15, 1: 13, 2: 7.5}[r]
        for n in names:
            at = V((x, r * 200, lift.get(n, 0)))
            place("grotto_" + n, folder / "final", at)
            if "--boxes" in args:
                box_frames(facts["grotto_" + n][1], at)
            x += wide
        dummy((x - wide * 0.45 if r != 1 else x - 5, r * 200 - 4, 0))
    meadow()
    qt.studio()
    for r, (mx, far, z) in enumerate(((23, 46, 7), (26, 50, 8), (19, 30, 4.4))):
        shoot(folder / f"parts_{r}", (mx - 6, r * 200 - far, z + 5), (mx, r * 200, z), 24, (1500, 620))


# ---------------------------------------------------------------- anchors, written from the finished JSON files

def measure(name, folder):
    """Triangles per piece and the size of the whole model (Roblox axes) as exported."""
    low, high, tris, kinds = [1e9] * 3, [-1e9] * 3, {}, {}
    for piece in BUILD[name][1]:
        data = json.loads((folder / f"{name}_{piece}.json").read_text())
        tris[piece], kinds[piece] = len(data["f"]), data["info"]["material"]
        for axis in range(3):
            low[axis], high[axis] = min(low[axis], *(v[axis] for v in data["v"])), max(high[axis], *(v[axis] for v in data["v"]))
    return [round(b - a, 1) for a, b in zip(low, high)], tris, kinds


def anchors(folder):
    path = Path(__file__).resolve().parents[2] / "world" / "anchors" / "falls.json"
    table = {}
    for facts in (grotto_facts,):
        for name, (points, boxes, note) in facts().items():
            size, tris, kinds = measure(name, folder)
            table[name] = {"size": size, "triangles": tris, "materials": kinds, "anchors": points, "colliders": boxes, "far": name in FAR, "note": note}
    rows = []
    for name, entry in table.items():
        inner = [f'    "{key}": ' + (json.dumps(value) if key not in ("anchors", "colliders") or not value else ("{\n" + ",\n".join(f'      "{a}": {json.dumps(b)}' for a, b in value.items()) + "\n    }" if key == "anchors" else "[\n" + ",\n".join("      " + json.dumps(b) for b in value) + "\n    ]")) for key, value in entry.items()]
        rows.append(f'  "{name}": {{\n' + ",\n".join(inner) + "\n  }")
        print("ANCHORS", name, entry["size"], sum(entry["triangles"].values()), len(entry["colliders"]), "boxes")
    path.write_text("{\n" + ",\n".join(rows) + "\n}\n")


def vent_scene(folder, args):
    place("steam_vent_a", folder / "final2")
    place("steam_vent_b", folder / "final2", (9.5, -1, 0))
    meadow()
    qt.studio()
    dummy((-6.2, -2, 0))
    frames(folder, "vent", {
        "front": ((3, -21, 5), (2.5, 0, 2.6), 32, (1200, 760)),
        "near": ((5, -9, 7.5), (0, 0, 3), 30, (1000, 800)),
    }, args)


# ---------------------------------------------------------------- the basket lift

# What it is: the researchers' steel hoop and brake, in it a basket the residents wove because the first cage let the spray in.
# Silhouette: round belly, open waist, a pointed woven hat, all of it on one eye at the top.

WOVEN = mix(ROPE, C["bark"], 0.25)


def weave(radius, z0, z1, rows, cells, open_=0, color=None, seed=0):
    """Woven wall: bands go in and out between the stakes, every other row the other way round. `open_` cells in front stay free."""
    rng = random.Random(seed)
    color = color or WOVEN
    verts, faces, paints = [], [], []
    first = (1.5 * math.pi) + open_ / 2 / cells * TAU
    n = cells - open_
    tones = [tint(mix(color, C["bark_dark"] if j % 3 == 1 else SILVER, 0.18), rng, 0.08) for j in range(rows)]
    for j in range(rows):
        za, zb = z0 + (z1 - z0) * j / rows, z0 + (z1 - z0) * (j + 1) / rows
        base = len(verts)
        for i in range(n + 1):
            a = first + i / cells * TAU
            push = 0.11 * (1 if (i + j) % 2 else -1)
            for z in (za + 0.02, zb - 0.02):
                r = radius((z - z0) / (z1 - z0)) + push
                verts.append(V((math.cos(a) * r, math.sin(a) * r, z)))
                paints.append(mix(tones[j], C["bark_dark"], 0.5 if push < 0 else 0.0))
        faces += [(base + 2 * i, base + 2 * i + 2, base + 2 * i + 3, base + 2 * i + 1) for i in range(n)]
    outside = make(verts, faces, color, paints, face_out=None, name="Weave")
    bm = bmesh.new()
    bm.from_mesh(outside.data)
    bm.normal_update()
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.dot(V((*f.calc_center_median().xy, 0))) < 0])
    bm.to_mesh(outside.data)
    inner = outside.copy()
    inner.data = outside.data.copy()
    bpy.context.collection.objects.link(inner)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(inner.data)
    bm.free()
    for v in inner.data.vertices:
        v.co.x, v.co.y = v.co.x * 0.985, v.co.y * 0.985
    return [*mat(WOOD, outside), *mat(WOOD, inner)]


def lift_cage():
    """For two, 6 across, 9 high. Floor on 0.5, opening to -Y. Hangs on the eye at 9."""
    rng = random.Random(71)
    dark, steel = C["metal_dark"], C["steel"]
    wood, metal, soft, glow = [], [], [], []
    belly = table([(0, 2.45), (0.35, 2.85), (0.7, 2.9), (1, 2.7)])
    wood += weave(belly, 0.45, 3.1, 6, 22, 5, seed=1)
    for i in range(22):  # stakes end in the rim, every fourth goes on to the hat
        a = i / 22 * TAU + 1.5 * math.pi
        if i in (0, 1, 2, 20, 21):
            continue
        d = fl.polar(a)
        wood += mat(WOOD, lrod(d * 2.5 + UP * 0.3, d * 2.72 + UP * (3.25 + rng.uniform(0, 0.15)), 0.085, mix(LOG, C["bark_dark"], 0.3)))
    rim = [(math.cos(a) * 2.74, math.sin(a) * 2.74, 3.15, 0.15) for a in (1.5 * math.pi + (2.45 + 17.1 * i / 14) / 22 * TAU for i in range(15))]
    wood += mat(WOOD, k.tube(rim, mix(LOG, SILVER, 0.3), sides=5, steps=1))
    for i in range(9):
        soft.append(band(V(rim[1 + int(i * 1.5)][:3]), (V(rim[2 + int(i * 1.5)][:3]) - V(rim[int(i * 1.5)][:3])), 0.16, 0.2))
    for i in range(7):  # floor boards
        x = -2.25 + i * 0.75
        wide = 2 * math.sqrt(max(2.62**2 - (abs(x) + 0.3) ** 2, 0.4))
        wood.append(qt.plank((x, 0, 0.38), (0.7, wide, 0.22), rng, color=mix(C["canvas"], C["bark"], 0.15) if i == 5 else None))
    wood.append(qt.plank((0, -2.75, 0.42), (2.9, 0.75, 0.18), rng))  # sill
    # frame: ring below, three ribs that bend to the head, head with brake and eye
    ring = [(math.cos(i / 14 * TAU) * 2.6, math.sin(i / 14 * TAU) * 2.6, 0.16) for i in range(15)]
    metal += mat(METAL, tube(ring, 0.16, dark, 4, 1))
    metal += mat(METAL, [lbeam((-2.5, 0.9 * s, 0.12), (2.5, 0.9 * s, 0.12), 0.22, dark, 0.26) for s in (-1, 1)])
    for a in (math.radians(212), math.radians(328), math.radians(90)):
        d = fl.polar(a)
        pts = [d * 2.6 + UP * 0.1, d * 3.0 + UP * 1.6, d * 2.95 + UP * 3.3, d * 2.75 + UP * 5.2, d * 1.9 + UP * 7.0, d * 0.32 + UP * 7.9]
        metal += mat(METAL, tube([tuple(p) for p in pts], 0.13, C["paint"] if a > 5 else steel, 5, 1))
        metal += mat(METAL, lbox(d * 2.97 + UP * 3.2, (0.42, 0.42, 0.3), dark, (0, 0, math.degrees(a))))
    metal += mat(METAL, [rod((0, 0, 7.6), (0, 0, 8.35), 0.42, dark, 7), lbox((0.5, 0, 7.95), (0.7, 0.5, 0.55), C["paint"]), rod((0, 0, 8.3), (0, 0, 8.6), 0.16, steel, 5), tube([(0.3 * math.cos(i / 7 * TAU), 0, 8.78 + 0.3 * math.sin(i / 7 * TAU)) for i in range(8)], 0.09, steel, 4, 1)])
    # hat: woven cone, a bit crooked, one patch of canvas
    cells, hat, tones = 14, [], []
    for r, z, dz in ((0.5, 7.55, 0), (1.5, 6.95, 0.05), (2.45, 6.2, 0.1), (3.0, 5.62, 0.16)):
        for i in range(cells):
            a = i / cells * TAU
            w = r * (1 + 0.05 * math.sin(3 * a + 1)) + 0.07 * (1 if i % 2 else -1) * (r > 1)
            hat.append(V((math.cos(a) * w, math.sin(a) * w, z + dz * math.sin(2 * a + 0.5) + 0.05 * (1 if i % 2 else -1))))
            c = mix(WOVEN, SILVER if (i // 2) % 2 else C["bark_dark"], 0.28)
            tones.append(mix(c, C["bark_dark"], 0.35 if r > 2.9 else 0.0))
    quads = [(j * cells + i, j * cells + (i + 1) % cells, (j + 1) * cells + (i + 1) % cells, (j + 1) * cells + i) for j in range(3) for i in range(cells)]
    wood += mat(WOOD, [make(hat, quads, WOVEN, tones, face_out=(0, 0, 1)), make([p - UP * 0.1 for p in hat], quads, WOVEN, [mix(t, C["bark_dark"], 0.5) for t in tones], face_out=(0, 0, -1))])
    soft += mat(FABRIC, make([hat[2 * cells + 9] * 1.01 + UP * 0.07, hat[2 * cells + 11] * 1.01 + UP * 0.07, hat[cells + 11] * 1.01 + UP * 0.07, hat[cells + 9] * 1.01 + UP * 0.07], [(0, 1, 2, 3)], C["teal"], face_out=(0, 0, 1)))
    # lamp under the hat, rope across the gate, sack at the side
    glow += qt.lantern((0, 0.2, 7.0), 0.8)
    a, b = V(rim[0][:3]), V(rim[-1][:3])
    soft.append(qt.rope(a - UP * 0.5, b - UP * 0.5, 0.35, 0.1, 4, 3))
    soft += mat(FABRIC, put(lathe([(0.1, 1.5), (0.22, 1.35), (0.5, 0.9), (0.6, 0.4), (0.4, 0.0), (0, -0.05)][::-1], C["canvas"], 7, [mix(C["canvas"], C["earth"], t) for t in (0.5, 0.45, 0.25, 0.15, 0.1, 0.2)]), (2.55, 1.9, 1.3)))
    soft.append(qt.rope((2.55, 1.9, 2.75), (2.1, 1.7, 3.2), 0, 0.06, 1, 3))
    return done([_kind(x, METAL) for x in o.flat([wood, metal, soft, glow])], reach=1.6, ground=0.0)


MAST_TIP, MAST_TOP = V((0, -5.5, 11.0)), V((0, 0.25, 11.5))


def sheave(at, r, axis=(1, 0, 0), color=None):
    """Grooved wheel for a cable."""
    ob = lathe([(0, -0.13), (r, -0.13), (r * 0.8, 0), (r, 0.13), (0, 0.13)], color or C["paint"], 10, [C["metal_dark"], color or C["paint"], C["metal_dark"], color or C["paint"], C["metal_dark"]])
    ob.data.transform(Matrix.Translation(at) @ V(axis).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return mat(METAL, ob)[0]


def lift_mast():
    """Shear legs of three trunks, a boom over the edge (-Y), winch and motor at the foot. 12 high, the cable leaves the boom at `cable`."""
    rng = random.Random(72)
    dark, steel = C["metal_dark"], C["steel"]
    wood, metal, soft, glow = [], [], [], []
    for s, seed in ((-1, 1), (1, 5)):
        wood.append(qt.log([(s * 3.0, 1.2, -1.2, 0.5), (s * 1.75, 0.95, 4.2, 0.42), (s * 0.7, 0.55, 8.8, 0.36), (-s * 0.35, 0.2, 12.3, 0.26)], sides=7, steps=1, seed=seed))
    wood.append(qt.log([(0.3, 6.6, -1.0, 0.46), (0.1, 3.9, 4.6, 0.38), (0, 0.6, 11.3, 0.3)], sides=6, steps=1, seed=9))
    boom0 = V((0, 3.4, 8.0))
    wood.append(qt.log([(0, 3.9, 7.75, 0.3), (0.05, 0.3, 9.15, 0.33), (0, MAST_TIP.y - 0.5, MAST_TIP.z + 0.25, 0.24)], sides=6, steps=1, seed=13))
    wood.append(qt.log([(-2.2, 1.0, 2.9, 0.24), (2.3, 1.05, 2.7, 0.24)], sides=5, steps=1, seed=17))
    for p, way, r in (((0, 0.3, 11.45), (0.1, 0, 1), 0.6), ((0, 0.45, 9.2), (0, -1, 0.35), 0.52), ((0, 3.3, 8.0), (0, 1, 0.2), 0.5), ((-2.05, 1.0, 2.85), (0.2, 0, 1), 0.52), ((2.05, 1.0, 2.75), (-0.2, 0, 1), 0.52)):
        for d in (-0.24, 0, 0.24):
            soft.append(band(V(p) + V(way).normalized() * d, way, r, 0.13))
    # head of the boom: steel shoe with two cheeks, the sheave between them
    t = MAST_TIP
    metal += mat(METAL, [lbox(t + V((0, 0.9, 0.0)), (0.75, 1.3, 0.75), dark, (-14, 0, 0)), *(lbox(t + V((x, 0, -0.15)), (0.12, 1.0, 1.5), C["paint"]) for x in (-0.3, 0.3)), lrod(t + V((-0.5, 0, 0)), t + V((0.5, 0, 0)), 0.14, steel)])
    metal += [sheave(t, 0.62, color=steel), sheave(V((0, -0.45, 10.6)), 0.5, color=steel)]
    metal += mat(METAL, lbox((0, -0.3, 10.75), (0.5, 0.5, 0.7), dark))
    # stays from the top to the tip and back to the ground
    metal += [qt.cable((0, 0.2, 12.0), t + V((0, 0.5, 0.5)), 0, 0.07), qt.cable((0.2, 0.3, 12.0), (4.6, 5.6, 0.1), 0, 0.07), qt.cable((-0.2, 0.3, 12.0), (-4.6, 5.6, 0.1), 0, 0.07)]
    for s in (-1, 1):
        metal += qt.turnbuckle((s * 4.6, 5.6, 0.1), (s * 0.2, 0.3, 12.0), 0.12)
        metal += mat(METAL, rod((s * 4.75, 5.8, -0.8), (s * 4.5, 5.45, 0.5), 0.13, C["rust"], 5))
    # winch: drum on a frame, motor box, hand crank for when the power is out
    c = V((0, 3.1, 1.7))
    metal += mat(METAL, [lbeam((s * 1.25, 1.9, 0.12), (s * 1.25, 4.3, 0.12), 0.3, dark, 0.24) for s in (-1, 1)] + [lbeam((s * 1.25, y, 0.1), (s * 1.25, 3.1, 1.75), 0.2, dark) for s in (-1, 1) for y in (2.1, 4.1)])
    metal += mat(METAL, [rod(c - V((1.7, 0, 0)), c + V((1.45, 0, 0)), 0.13, steel, 5), rod(c - V((1.0, 0, 0)), c - V((0.85, 0, 0)), 0.85, C["paint"], 10), rod(c + V((0.85, 0, 0)), c + V((1.0, 0, 0)), 0.85, C["paint"], 10)])
    drum = lathe([(0.55, -0.85), (0.62, -0.6), (0.54, -0.35), (0.63, -0.1), (0.55, 0.15), (0.62, 0.4), (0.55, 0.85)], dark, 8, [dark, steel, dark, steel, dark, steel, dark])
    drum.data.transform(Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    metal += mat(METAL, [drum, lbox((-2.15, 3.1, 1.2), (0.95, 1.5, 1.9), mix(C["metal"], dark, 0.1)), lbox((-2.15, 3.1, 2.22), (1.05, 1.65, 0.16), C["paint"]), lbox((-2.15, 2.3, 1.45), (0.5, 0.08, 0.5), dark)])
    metal += mat(METAL, [lrod(c + V((1.45, 0, 0)), c + V((1.5, -0.3, 0.9)), 0.11, steel), rod(c + V((1.45, -0.3, 0.9)), c + V((2.1, -0.3, 0.9)), 0.12, C["canvas"], 5)])
    metal += [qt.cable(c + V((0.1, -0.6, 0.1)), (0, -0.35, 11.05), 0, 0.085, dark), qt.cable((0, -0.45, 11.08), t + V((0, 0.1, 0.62)), 0, 0.085, dark), qt.cable(t + V((0, -0.6, 0)), t + V((0, -0.6, -1.2)), 0, 0.085, dark)]
    metal += mat(GLOW, lbox((-2.15, 2.25, 1.55), (0.14, 0.06, 0.14), C["glow"]))
    glow += qt.lantern((0, -3.0, 9.95), 0.85)
    for i, (y, z) in enumerate(((-1.6, 9.7), (-4.2, 10.35))):  # strips of cloth show the wind
        col = (C["paint"], C["teal"])[i]
        soft += mat(FABRIC, cloth([[(0.3 * a - 0.15 + 0.12 * math.sin(j + i), y + 0.1 * math.sin(j * 1.4), z - 0.05 - 0.55 * j) for j in range(4)] for a in range(2)], 0.04, col, lambda u, v, col=col: mix(col, C["earth"], 0.4 * v)))
    stones = []
    for i, (x, y, r) in enumerate(((-3.3, 0.5, 1.5), (-2.3, 0.3, 1.1), (-3.9, 1.6, 1.2), (3.4, 0.6, 1.6), (2.5, 0.4, 1.0), (3.9, 1.7, 1.1), (0.9, 7.0, 1.4), (-0.5, 7.2, 1.2), (0.2, 7.9, 1.0), (-2.7, 1.9, 0.9), (2.7, 2.0, 0.8))):
        stones.append(pebble((x, y, r * 0.22), (r * 1.3, r * 1.05, r * 0.95), (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360)), i + 720, None, None, 0))
    out = done([_kind(x, METAL) for x in o.flat([wood, metal, soft, glow])], reach=2.0, ground=0.0)
    out[ROCK] = geo.gather(stones, 1.5, ground=0.0)
    return out


# ---------------------------------------------------------------- ways along the cliff

ROCK_AT = 3.2  # the cliff stands here behind the ways
RISE = 5 / 8


def cliff_stair():
    """8 long to +X, 5 up, 6 wide, next one at (8, 0, 5). Rock behind at y 3.2, iron pins go 1.4 into it."""
    rng = random.Random(81)
    wood, metal = [], []
    n = 7
    for i in range(n):
        x, z = -4 + (i + 0.5) * 8 / n, (i + 1) * 5 / n
        for j in (-1, 1):
            new = i == 4 and j == 1
            out = rng.uniform(-0.25, 0.1)
            wood.append(qt.plank((x + j * 0.29, 0.05 + out / 2, z - 0.15), (0.54, 6.0 + out, 0.3), rng, color=mix(C["canvas"], C["bark"], 0.15) if new else None))
        y1 = -2.55
        metal += mat(METAL, rod((x, ROCK_AT + 1.4, z - 0.42), (x, y1, z - 0.42), 0.13, C["rust"] if i % 3 else C["metal_dark"], 5))
        metal += mat(METAL, lbox((x, ROCK_AT - 0.06, z - 0.42), (0.6, 0.14, 0.6), C["metal_dark"], (0, 6 * (i % 3 - 1), 0)))
        if i % 2 == 0:
            metal += mat(METAL, rod((x, y1 + 0.6, z - 0.5), (x, ROCK_AT + 0.3, z - 3.4), 0.11, C["rust"], 5))
            metal += mat(METAL, lbox((x, ROCK_AT - 0.06, z - 3.25), (0.55, 0.14, 0.7), C["metal_dark"]))
    for y in (-2.45,):  # log that ties the outer ends together; it ends half a stud inside the next module
        wood.append(qt.log([(-4.35, y, -0.42, 0.24), (-1.5, y - 0.06, 1.38, 0.27), (1.5, y + 0.05, 3.2, 0.25), (4.3, y, 4.98, 0.22)], sides=6, steps=1, seed=4))
    for i in (1, 3, 5):  # iron straps hold boards and log
        x, z = -4 + (i + 0.5) * 8 / n, (i + 1) * 5 / n
        metal += mat(METAL, lbox((x, -2.45, z + 0.02), (0.24, 0.75, 0.06), C["metal_dark"], (0, 0, 4)))
    return done([wood, metal], reach=1.4, ground=0.0)


def rail_piece(slope, seed):
    """Iron pins with an eye, two ropes; the pin at +X belongs to the next piece (`cliff_rail_post` is missing there on purpose)."""
    rng = random.Random(seed)
    metal, soft, tops = [], [], []
    at = lambda x: V((x, 0, (x + 4) * slope))
    for i, x in enumerate((-4, -1.33, 1.33)):
        p = at(x)
        lean = V((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.06), 0))
        metal += mat(METAL, [rod(p - UP * 0.9, p + lean + UP * 3.5, 0.13, C["rust"] if i == 1 else C["metal_dark"], 5), lbox(p + UP * 0.04, (0.55, 0.55, 0.12), C["metal_dark"], (0, 0, 20 * i))])
        e = p + lean + UP * 3.5
        metal += mat(METAL, tube([(e.x, e.y + 0.24 * math.cos(q / 6 * TAU), e.z + 0.2 + 0.24 * math.sin(q / 6 * TAU)) for q in range(7)], 0.07, C["steel"], 3, 1))
        tops.append((e + UP * 0.18, p + lean * 0.5 + UP * 1.8))
        soft += [band(tops[-1][1], (0, 0, 1), 0.14, 0.18), band(tops[-1][0], (1, 0, 0.1), 0.1, 0.2)]
    end = at(4)
    tops.append((end + UP * 3.68, end + UP * 1.8))
    for i, (a, b) in enumerate(zip(tops, tops[1:])):
        soft.append(qt.rope(a[0], b[0], rng.uniform(0.15, 0.3), 0.12, 4, 4))
        soft.append(qt.rope(a[1], b[1], rng.uniform(0.1, 0.25), 0.08, 3, 3))
    p = tops[1][0].lerp(tops[2][0], 0.45) - UP * 0.25
    soft += mat(FABRIC, cloth([[(p.x + 0.3 * a, p.y + 0.1 * math.sin(j * 1.4), p.z - 0.45 * j) for j in range(4)] for a in range(2)], 0.04, C["paint"], lambda u, v: mix(C["paint"], C["earth"], 0.45 * v)))
    return done([metal, soft], reach=1.0, ground=0.0)


def cliff_rail():
    """8 long, level. Foot of the first pin at (-4, 0, 0)."""
    return rail_piece(0.0, 82)


def cliff_rail_stair():
    """8 long, climbs 5: for the outer edge of cliff_stair (put it at y -2.7)."""
    return rail_piece(RISE, 83)


# ---------------------------------------------------------------- the lookout

# What it is: a deck nailed out over the drop so that one can look down the falls; the telescope is the researchers', the wind vane with
# the long tails and the bench are the residents'. Silhouette: a flat board on two raking logs, one tall crooked pole with tails.

def lookout():
    """9 wide, 8 out to -Y. Origin: edge of the rock, on top of the deck. The logs go 2.5 into the rock."""
    rng = random.Random(91)
    dark, steel = C["metal_dark"], C["steel"]
    wood, metal, soft, glow = [], [], [], []
    for s in (-1, 1):
        x = s * 3.2
        wood.append(qt.log([(x + s * 0.2, 2.5, -0.95, 0.46), (x, -3, -0.8, 0.44), (x - s * 0.1, -8.5, -0.72, 0.34)], sides=7, steps=1, seed=s + 2))
        wood.append(qt.log([(x - s * 0.5, 1.2, -8.2, 0.46), (x - s * 0.2, -2.6, -4.6, 0.42), (x, -6.6, -1.0, 0.34)], sides=7, steps=1, seed=s + 6))
        wood.append(qt.log([(x - s * 0.35, 0.9, -4.0, 0.26), (x - s * 0.15, -3.2, -3.9, 0.24)], sides=5, steps=1, seed=s + 8))
        for d in (-0.25, 0.05, 0.35):
            soft.append(band(V((x, -6.45 + d, -0.95)), (0, 1, -0.2), 0.5, 0.15))
        metal += mat(METAL, [lbox((x - s * 0.45, 0.1, -7.1), (1.5, 0.3, 1.6), dark, (10, 0, 0)), *lbolts([(x - s * 0.45 + u, -0.08, -7.1 + v) for u in (-0.5, 0.5) for v in (-0.5, 0.5)], (0, -1, 0), 0.15)])
    wood.append(qt.log([(-4.2, -6.7, -1.15, 0.22), (4.3, -6.5, -1.1, 0.22)], sides=5, steps=1, seed=20))
    n = 12
    for i in range(n):
        y = 0.35 - (i + 0.5) * 8.35 / n
        long = 9.0 + rng.uniform(-0.35, 0.45)
        wood.append(qt.plank((rng.uniform(-0.15, 0.15), y, -0.15), (long, 8.35 / n - 0.06, 0.3), rng, color=mix(C["canvas"], C["bark"], 0.15) if i == 7 else None))
    # rail: driftwood posts, rope woven between them
    posts = [(-4.2, -0.3), (-4.25, -3.9), (-4.2, -7.7), (-0.1, -7.8), (4.2, -7.7), (4.25, -3.9), (4.2, -0.3)]
    tops = []
    for i, (x, y) in enumerate(posts):
        high = 3.7 + rng.uniform(0, 0.5)
        if i == 2:
            continue_high = 11.5  # the vane stands on this one
            wood.append(qt.log([(x, y, -1.2, 0.34), (x - 0.25, y - 0.1, 3.5, 0.28), (x + 0.1, y, 7.5, 0.21), (x - 0.1, y - 0.15, continue_high, 0.12)], sides=6, steps=1, seed=31))
        else:
            wood.append(qt.log([(x, y, -1.0, 0.27), (x + rng.uniform(-0.12, 0.12), y, high * 0.5, 0.22), (x + rng.uniform(-0.2, 0.2), y, high, 0.17)], sides=5, steps=1, seed=i + 40))
        tops.append([V((x - (0.2 if i == 2 else 0), y, h)) for h in (3.4, 1.0)])
        soft += [band(p, (0, 0, 1), 0.27 if i == 2 else 0.21, 0.18) for p in tops[-1]]
    for a, b in zip(tops, tops[1:]):
        for q, (sag, r) in enumerate(((0.16, 0.13), (0.06, 0.1))):
            soft.append(qt.rope(a[q], b[q], sag, r, 4, 4 if q == 0 else 3))
        m = 6
        zig = [(a[0].lerp(b[0], i / m) - UP * 0.6 * (i / m) * (1 - i / m)) if i % 2 == 0 else a[1].lerp(b[1], i / m) for i in range(m + 1)]
        soft += mat(FABRIC, k.tube([(*p, 0.055) for p in zig], ROPE, sides=3, steps=1))
    # vane: hoop with long tails that stream away from the falls
    c = V((-4.3, -7.85, 10.4))
    wood += mat(WOOD, k.tube([(c.x + 1.0 * math.cos(a), c.y + 0.25 * math.sin(a), c.z + 1.0 * math.sin(a), 0.09) for a in (i / 10 * TAU for i in range(11))], LOG, sides=4, steps=1))
    for i, col in enumerate((C["paint"], mix(C["canvas"], C["bark"], 0.15), C["teal"])):
        a = math.radians(210 + i * 55)
        p = c + V((math.cos(a), 0, math.sin(a)))
        rows = [[p + V((0.4 * u + 0.9 * j, 0.15 * math.sin(j * 1.3 + i), -0.42 * j * (1 + 0.06 * j) - 0.18 * math.sin(j * 1.7 + i) + 0.0 * u)) + UP * (-0.5 * u) for j in range(5 - i % 2)] for u in range(2)]
        soft += mat(FABRIC, cloth(rows, 0.05, col, lambda u, v, col=col: mix(col, C["earth"], 0.35 * v)))
    # bench from half a trunk, its back to the rock side
    wood.append(qt.log([(0.9, -1.2, 1.25, 0.44), (2.4, -1.1, 1.3, 0.48), (3.9, -1.2, 1.25, 0.42)], sides=7, steps=1, seed=51, color=mix(LOG, SILVER, 0.3)))
    for x in (1.4, 3.4):
        wood.append(qt.log([(x, -0.7, 0, 0.26), (x + 0.05, -1.2, 1.1, 0.24)], sides=5, steps=1, seed=int(x)))
        wood.append(qt.log([(x, -1.7, 0, 0.26), (x + 0.05, -1.2, 1.1, 0.24)], sides=5, steps=1, seed=int(x) + 7))
    soft += qt.sheets([[(1.7 + 0.45 * i, -1.2 + y, 1.72 + z) for y, z in ((-0.72, -0.75), (-0.42, -0.06), (0.1, 0.05), (0.5, -0.08), (0.62, -0.6))] for i in range(4)], [C["teal"], mix(C["canvas"], C["bark"], 0.1), mix(C["teal"], C["bark"], 0.25)], 0.08)
    # telescope on its tripod
    head = V((-1.5, -5.7, 3.7))
    for a in (0.5, 2.6, 4.7):
        foot = V((head.x, head.y, 0)) + fl.polar(a) * 1.35
        metal += mat(METAL, [lrod(foot, foot.lerp(head, 0.55), 0.1, dark), lrod(foot.lerp(head, 0.45), head - UP * 0.2, 0.13, C["paint"])])
    aim = V((0.25, -1, -0.28)).normalized()
    eye, lens = head + UP * 0.35 - aim * 1.5, head + UP * 0.35 + aim * 1.7
    tone = mix(C["metal"], C["canvas"], 0.3)
    body = lathe([(0.0, -0.05), (0.2, 0), (0.17, 0.5), (0.27, 0.55), (0.3, 1.5), (0.4, 1.6), (0.42, 3.1), (0.5, 3.15), (0.5, 3.5), (0.38, 3.5), (0.36, 3.3), (0, 3.3)], tone, 9, [C["soot"], dark, dark, tone, tone, C["paint"], tone, dark, dark, C["soot"], C["teal_deep"], C["teal"]])
    body.data.transform(Matrix.Translation(eye) @ aim.to_track_quat("Z", "Y").to_matrix().to_4x4())
    metal += mat(METAL, [body, lbox(head, (0.5, 0.6, 0.55), dark), lrod(head + V((0.2, 0, 0)), head + V((1.1, 0.5, -0.5)), 0.1, dark), lbox((1.2, -6.9, 0.5), (1.3, 0.9, 1.0), C["paint"], (0, 0, 10))])
    # lamp on the corner post at the front right
    wood.append(qt.log([(4.2, -7.7, 2.5, 0.18), (4.25, -7.6, 5.6, 0.15), (4.0, -6.9, 6.3, 0.1)], sides=5, steps=1, seed=61))
    for ob in qt.lantern((4.0, -6.8, 6.25), 0.9):
        glow.append(ob)
    return done([_kind(x, METAL) for x in o.flat([wood, metal, soft, glow])], reach=1.8, ground=0.0)


def cliff_wall(x0, x1, y, z0, z1):
    """Rock face for a picture."""
    nx, nz = int((x1 - x0) / 1.5), int((z1 - z0) / 1.5)
    verts = [V((x0 + i * 1.5, y + 0.45 + 0.9 * noise.noise(V((i * 0.5, j * 0.25, 3))), z0 + j * 1.5)) for j in range(nz + 1) for i in range(nx + 1)]
    ob = make(verts, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)], rgb(92, 92, 92), face_out=(0, -1, 0), name="Floor")
    k._paint(ob, [mix(rgb(96, 94, 92), rgb(66, 66, 70), 0.5 + 0.5 * noise.noise(v.co * 0.3)) for v in ob.data.vertices])
    ob["scene"], ob["look"] = 1, "plain"


def small_scene(folder, args):
    out = folder / "final2"
    place("lift_cage", out, (0, -5.5 - 0.6, 0.9))
    place("lift_mast", out)
    dummy((0.2, -5.6, 1.4))
    stair = place("cliff_stair", out, (30, 0, 0))
    again(stair, (38, 0, 5))
    rail = place("cliff_rail_stair", out, (30, -2.7, 0.35))
    again(rail, (38, -2.7, 5.35))
    again(stair, (22, 0, -5))
    dummy((31, -0.5, 3.0))
    flat_ = place("cliff_rail", out, (48, -6, 0))
    place("lookout", out, (70, 0, 4))
    dummy((70.2, -4.8, 4))
    cliff_wall(16, 46, ROCK_AT, -14, 16)
    def height(x, y):
        if x > 58:
            return 3.9 if y > 0.6 else -20 if y < -0.9 else 3.9 - 23.9 * (0.6 - y) / 1.5
        if 15 < x < 43:
            return -14
        return -0.02 if y > -3.2 or x > 43 else -12 if y < -4.6 else -0.02 - 12 * (-3.2 - y) / 1.4
    land(height, (-22, -46), (92, 24), 0.8)
    qt.studio()
    frames(folder, "small", {
        "lift": ((-13, -20, 8), (0, -1.5, 5.5), 30, (1000, 900)),
        "cage": ((4.5, -17, 6), (0, -6, 5), 34, (900, 900)),
        "liftback": ((9, 15, 8), (0, 0, 5), 30, (1000, 900)),
        "stair": ((24, -21, 6), (32, 0, 1.5), 30, (1100, 800)),
        "look": ((58, -19, 2), (70, -3, 5), 30, (1100, 900)),
        "lookfar": ((40, -44, 8), (69, -4, 5), 42, (1000, 800)),
        "deck": ((76, 5, 12), (69, -4.5, 5), 26, (1000, 800)),
        "rail": ((48, -16, 4), (48, -6, 2), 30, (1000, 600)),
    }, args)


# ---------------------------------------------------------------- boxes and named points of the quarter

ramp_box, rail_box, trunk_box = qt.ramp_box, qt.rail_box, qt.trunk_box


def bridge_facts():
    on = lambda x, y=0.0, up=0.0: V((x, MID(float(x)) + y, TOP(float(x)) + up))
    xs = [-4, 0, 4, 8, 13, 18, 24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 90]
    boxes = [ramp_box(on(a, 0, -0.1), on(b, 0, -0.1), 9.6, 2.4) for a, b in zip(xs, xs[1:])]
    front, (back0, back1) = bridge_posts()
    for side, line in ((-1, [front[i] for i in (0, 2, 4, 6, 8, 10, 12)]), (1, [back0[i] for i in (0, 2, 4)]), (1, [back1[i] for i in (0, 2, 4, 5)])):
        for a, b in zip(line, line[1:]):
            out = side * (5.5 if side < 0 and 46 < (a + b) / 2 < 57 else 4.9)
            boxes.append(rail_box(on(a, out), on(b, out)))
    boxes += [solid((35.5, 6.4, 7.0), (15, 4.4, 5.6)), trunk_box((2, 0.8, -21.5), (32, 0.8, -4.5), 8.5), solid((64, 0.5, 0.0), (9, 9, 7)), solid((76, 0, -3.5), (10, 9, 9)), solid((87, 0, -12), (10, 9, 22)), solid((3, 0, -6.5), (11, 9, 9))]
    lamps = {f"lamp_{i}": spot(x, MID(x) + s * 4.95 - s * 1.5, TOP(x) + 4.6) for i, (x, s) in enumerate(((1.2, 1), (46.4, -1), (84.6, -1)), 1)}
    return {"start": spot(0, 0, 0, (-1, 0)), "end": spot(86, 0, 0, (1, 0)), "top": spot(42, 0.2, 7.0, (0, -1)), "repair": spot(51.8, -3.2, TOP(51.8) + 0.2, (0, -1)), **lamps}, boxes, "Runs from the origin to local x -86, rises 7. Turn 180 and pitch it so that `end` comes to the height of the far side. Front (-Z): strut on one side, mended edge near the far end."


def isle_facts(name):
    c = ISLES[name]
    high = lambda r, a, c=c: float(isle_top({q: v for q, v in c.items() if q != "notch"}, np.array(math.cos(a) * r), np.array(math.sin(a) * r)))
    rim = lambda a: float(isle_rim({q: v for q, v in c.items() if q != "notch"}, np.array(a)))
    boxes = [solid((0, 0, high(2.5, 0.3) - 0.9), (10, 10, 1.8), walk=True), solid((0, 0, high(2.5, 0.3) - 0.92), (10, 10, 1.8), Matrix.Rotation(math.pi / 4, 3, "Z"), True)]
    for rings, n in (((4.4, 0.62), 8), ((0.58, 1.0), 12)):
        for i in range(n):
            a = (i + 0.5) / n * TAU
            r0 = rings[0] if rings[0] > 1 else rings[0] * rim(a)
            r1 = rings[1] * rim(a) + (0.25 if rings[1] == 1 else 0)
            d = fl.polar(a)
            boxes.append(ramp_box(d * r0 + UP * high(r0, a), d * r1 + UP * (high(min(r1, rim(a)), a) - (0.1 if rings[1] == 1 else 0)), 2 * r1 * math.tan(math.pi / n) * 0.97, 1.8))
    for bx, by, half, deep, *_ in sorted(c["blocks"], key=lambda b: -b[3])[:6]:
        boxes.append(solid((bx, by, -1.8 - deep * 0.39), (half * 1.5, half * 1.5, deep * 0.78)))
    points = {"land": spot(0 if name != "isle_a" else 3.5, 0, high(0, 0), (0, -1)), "below": spot(c["blocks"][0][0], c["blocks"][0][1], -c["blocks"][0][3])}
    if "notch" in c:
        a = math.radians(c["notch"])
        e = fl.polar(a) * (float(isle_rim(c, np.array(a))) + 0.6)
        points["spill"] = spot(e.x, e.y, -0.9, (math.cos(a), math.sin(a)))
    if "horn" in c:
        hx, hy, half, up, _ = c["horn"]
        boxes.append(solid((hx, hy, up / 2 - 1), (half * 1.3, half * 1.3, up + 1)))
    return points, boxes, f"Origin: level of the turf at the rim, middle. {c['rx']} x {c['ry']} half axes, {c['blocks'][0][3]:.0f} deep, dome {c['dome']}. Replaces the terrain island."


def gauge_facts():
    d = DK
    x0, x1, y0, y1 = -DX + 0.25, DX - 0.25, DY0 + 0.25, DY1 - 0.25
    boxes = [solid((0, (DY0 + DY1) / 2, d - 0.4), (2 * DX, DY1 - DY0, 0.8), walk=True), ramp_box((3.6, DY1 + 4.0, 0.0), (3.6, DY1 - 0.1, d), 3.6)]
    boxes += [rail_box(a, b) for a, b in (((x0, y0, d), (x1, y0, d)), ((x0, y0, d), (x0, y1, d)), ((x1, y0, d), (x1, y1, d)), ((x0, y1, d), (1.5, y1, d)), ((5.7, y1, d), (x1, y1, d)))]
    for s in (-1, 1):
        x = s * (DX - 0.9)
        boxes += [trunk_box((x - s * 0.8, -2, -7.6), (x, DY0 + 0.7, d - 0.8), 0.7), solid((x, DY1 - 0.5, 0.7), (0.9, 0.9, 3.4)), solid((x, -0.4, 0.4), (0.9, 0.9, 4.0)), solid((s * 5.1, 2.6, d + 3), (0.5, 0.5, 6)), solid((s * 5.1, -5.4, d + 4.6), (0.5, 0.5, 9.2))]
    boxes += [solid((-2.6, 1.9, d + 2.8), (4.3, 2.0, 5.6)), solid((2.9, -4.9, d + 1.5), (4.5, 1.6, 3.0)), solid((3.1, -2.9, d + 0.7), (1.6, 1.4, 1.4), Matrix.Rotation(math.radians(14), 3, "Z")), solid((MAST.x, MAST.y, 9.5), (0.7, 0.7, 13)), trunk_box(MAST + UP * 1.4, HUB + V((0.6, 1, 0)), 1.1)]
    points = {"wheel": spot(*HUB, (0, -1)), "lamp": spot(1.6, -1.4, 9.3), "screen": spot(-3.6, 0.9, d + 3.9, (0, -1)), "work": spot(-3.2, -1.0, d, (0, 1)), "bench": spot(2.9, -2.6, d, (0, -1)), "foot": spot(3.6, DY1 + 4.6, 0, (0, -1)), "mast": spot(MAST.x, MAST.y, 16.6), "cable_end": spot(0.8, -3.5, -17)}
    return points, boxes, "Origin on the ground 1 behind the edge of the cliff, front (-Z) over the drop, deck at 3. gauge_station_wheel belongs on `wheel` and turns about its local Z. The water has to fall past local x 13 to 17. Ladder on the right side (-X)."


def vent_facts(name):
    c = VENTS[name]
    mx, my, mr = c["mouth"]
    high = max(q[3] for q in c["pools"])
    pools = sorted(c["pools"], key=lambda q: -q[2] * q[3])
    boxes = [solid((x, y, top / 2 - 0.3), (r * 1.7, r * 1.7, top + 0.4 - 0.25)) for x, y, r, top, _ in pools[:7]]
    for b, q in zip(boxes, pools):
        b["walk"] = q[3] < 2.3
    x, y, r, top, _ = c["pools"][0]
    return {"jet": spot(mx, my, high - 0.1), "steam": spot(mx, my, high + 0.6), "sit": spot(x + 0.3, y - r * 0.95, top, (0, -1))}, boxes, "Hot spring. Steam or jet out of `jet`, straight up. `sit` is on the rim of the lowest pool."


def falls_facts():
    R = lambda deg: Matrix.Rotation(math.radians(deg), 3, "Z")
    out = {"rock_bridge": bridge_facts(), "gauge_station": gauge_facts(), "gauge_station_wheel": ({"axle": spot(0, 0, 0, (0, -1))}, [], "Turns about its local Z (the axle). Goes on gauge_station `wheel`."), "steam_vent_a": vent_facts("steam_vent_a"), "steam_vent_b": vent_facts("steam_vent_b")}
    walls = []
    for i in range(7):  # the basket, free in front
        a = math.radians(-90 + 52 + i * (360 - 104) / 6)
        walls.append(solid(fl.polar(a) * 2.7 + UP * 1.75, (0.3, 2.4, 3.1), R(math.degrees(a))))
    out["lift_cage"] = ({"hook": spot(0, 0, 9), "lamp": spot(0, 0.2, 6.2), "rider_a": spot(-0.9, 0, 0.5, (0, -1)), "rider_b": spot(0.9, 0.3, 0.5, (0, -1)), "gate": spot(0, -3.1, 0.5, (0, -1))}, [solid((0, 0, 0.25), (4.9, 5.0, 0.5), walk=True), *walls, solid((0, 0, 6.6), (4.4, 4.4, 1.4))], "Hangs on `hook`; move the whole model. Floor at 0.5, gate to the front, rope across it is only a picture.")
    t = MAST_TIP
    boxes = [trunk_box((s * 3.0, 1.2, -1), (-s * 0.1, 0.3, 11.6), 0.9) for s in (-1, 1)] + [trunk_box((0.3, 6.6, -1), (0, 0.6, 11.3), 0.8), trunk_box((0, 3.9, 7.75), (0, -6, 11.2), 0.7), solid((0, 3.1, 1.3), (3.4, 1.9, 2.6)), solid((-2.15, 3.1, 1.2), (1.1, 1.7, 2.3))]
    out["lift_mast"] = ({"cable": spot(t.x, t.y - 0.6, t.z - 1.2), "lamp": spot(0, -3.0, 9.0), "winch": spot(0, 4.8, 0, (0, -1))}, boxes, "Front (-Z) over the edge, which should lie 2 to 3 in front of the origin. The cable of the cage starts at `cable` (5.5 + 0.6 in front, 9.8 high).")
    out["cliff_stair"] = ({"foot": spot(-4, 0, 0, (1, 0)), "next": spot(4, 0, 5, (1, 0)), "rail": spot(0, -2.7, 0.35)}, [ramp_box((-4.1, 0, 0.3), (4, 0, 5.3), 6.0, 0.7), trunk_box((-4.2, -2.45, -0.35), (4.2, -2.45, 4.85), 0.5)], "Climbs to local -X. The next one stands at `next` (8 on, 5 up). Rock behind at z +3.2; the pins go 1.4 into it. 32 degrees.")
    out["cliff_rail"] = ({"next": spot(4, 0, 0)}, [rail_box((-4, 0, 0), (4, 0, 0))], "Pins at 0, 2.7 and 5.3 of 8; the pin at the far end comes with the next piece. Runs to local -X.")
    out["cliff_rail_stair"] = ({"next": spot(4, 0, 5)}, [rail_box((-4, 0, 0), (4, 0, 5))], "Like cliff_rail, climbs 5: outer edge of cliff_stair, put it on its anchor `rail`.")
    c = V((-4.3, -7.85, 10.4))
    boxes = [solid((0, -3.85, -0.3), (9, 8.5, 0.6), walk=True), rail_box((-4.2, -0.3, 0), (-4.2, -7.7, 0)), rail_box((-4.2, -7.75, 0), (4.2, -7.75, 0)), rail_box((4.2, -7.7, 0), (4.2, -0.3, 0)), solid((2.4, -1.2, 0.85), (3.2, 1.0, 1.75)), solid((-1.5, -5.7, 2.0), (1.5, 1.5, 4.0)), solid((1.2, -6.9, 0.5), (1.4, 1.1, 1.0), R(10)), trunk_box((-4.25, -7.7, 0), (-4.25, -7.8, 11.5), 0.6)]
    boxes += [trunk_box((s * 2.7, 1.2, -8.2), (s * 3.2, -6.6, -1.0), 0.9) for s in (-1, 1)]
    out["lookout"] = ({"view": spot(-1.4, -3.6, 0, (0.25, -1)), "sit": spot(2.4, -1.2, 1.75, (0, -1)), "lamp": spot(4.0, -6.8, 5.3), "vane": spot(c.x, c.y, c.z)}, boxes, "Origin: edge of the rock, top of the deck, front (-Z) over the drop. 9 wide, 8 out. The struts reach 8.2 down and go into the rock.")
    for n in ("isle_a", "isle_b", "isle_c"):
        out[n] = isle_facts(n)
    return out


def falls_anchors(folder):
    """Adds the quarter to falls.json; what stands there under other names is not touched."""
    path = Path(__file__).resolve().parents[2] / "world" / "anchors" / "falls.json"
    table = json.loads(path.read_text())
    for name, (points, boxes, note) in falls_facts().items():
        size, tris, kinds = measure(name, folder)
        table[name] = {"size": size, "triangles": tris, "materials": kinds, "anchors": points, "colliders": boxes, "far": name in FAR, "note": note}
        print("ANCHORS", name, size, sum(tris.values()), len(boxes), "boxes", "TOO MANY" if len(boxes) > 60 else "")
    rows = []
    for name, entry in table.items():
        inner = [f'    "{key}": ' + (json.dumps(value) if key not in ("anchors", "colliders") or not value else ("{\n" + ",\n".join(f'      "{a}": {json.dumps(b)}' for a, b in value.items()) + "\n    }" if key == "anchors" else "[\n" + ",\n".join("      " + json.dumps(b) for b in value) + "\n    ]")) for key, value in entry.items()]
        rows.append(f'  "{name}": {{\n' + ",\n".join(inner) + "\n  }")
    path.write_text("{\n" + ",\n".join(rows) + "\n}\n")


def collider_scene(folder, args):
    """Every model with its boxes; prints how far the walk boxes are from the real surface."""
    out, facts = folder / "final2", falls_facts()
    spots = {"rock_bridge": (-43, 0, 40), "isle_a": (100, 0, 40), "isle_b": (145, 0, 40), "isle_c": (195, 0, 40), "gauge_station": (0, -200, 30), "lift_mast": (40, -200, 30), "lift_cage": (55, -200, 30), "cliff_stair": (72, -200, 30), "lookout": (92, -200, 30), "steam_vent_a": (112, -200, 30), "steam_vent_b": (123, -200, 30), "cliff_rail": (135, -200, 30)}
    back = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).transposed()
    for n, at in spots.items():
        obs = place(n, out, at)
        trees = [k._tree_of(ob) for ob in obs if ob["look"] in (ROCK, GRASS, WOOD, METAL, SINTER)]
        gaps = []
        for c in facts[n][1]:
            if not c["walk"]:
                continue
            rx, ry, rz = (math.radians(a) for a in c["turn"])
            r = Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rz, 3, "Z")
            for u in (-0.3, 0, 0.3):
                for w in (-0.3, 0, 0.3):
                    p = back @ (V(c["at"]) + r @ V((u * c["size"][0], c["size"][1] / 2, w * c["size"][2])))
                    tops = [q.z for q in (hit(t, p + UP * 1.6, -UP, 6)[0] for t in trees) if q]
                    if tops:
                        gaps.append(p.z - max(tops))
        if gaps:
            print("WALK", n, "box minus mesh: mean", round(sum(gaps) / len(gaps), 2), "min", round(min(gaps), 2), "max", round(max(gaps), 2))
        box_frames(facts[n][1], at)
    qt.studio()
    frames(folder, "boxes", {
        "bridge": ((-10, -95, 62), (0, 0, 32), 36, (1400, 760)),
        "isles": ((150, -95, 70), (150, 0, 34), 30, (1400, 760)),
        "left": ((18, -242, 44), (26, -200, 34), 26, (1400, 760)),
        "right": ((100, -240, 42), (104, -200, 33), 26, (1400, 760)),
    }, args)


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
for _n in ("hang_a", "hang_b", "stand_a", "stand_b", "column"):
    _register("grotto_" + _n, _find("grotto_" + _n), "sinter")
for _n in ("basin", "flow"):
    _register("grotto_" + _n, _find("grotto_" + _n), "sinter", WATER)
for _n in ("wall_a", "wall_b", "wall_c"):
    _register("grotto_" + _n, _find("grotto_" + _n), ROCK)
_register("grotto_skylight", _find("grotto_skylight"), ROCK, GLOW, LEAVES)
for _n in ("shrooms_a", "shrooms_b", "moss", "threads"):
    _register("grotto_" + _n, _find("grotto_" + _n), LEAVES, GLOW)
FAR = {n: f for n, f in (("rock_bridge", _find("rock_bridge_far")), ("gauge_station", _find("gauge_station_far")), ("isle_a", _find("isle_a_far")), ("isle_b", _find("isle_b_far")), ("isle_c", _find("isle_c_far"))) if f}


# ---------------------------------------------------------------- pictures


def look(name, mode):
    key = f"Look_{name}_{mode}"
    m = bpy.data.materials.get(key)
    if m:
        return m
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    m.use_backface_culling = name not in (LEAVES, "ray")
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
        if name == "ray":
            tree.links.new(out, shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1
            shader.inputs["Alpha"].default_value = 0.1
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
    out = []
    for ob in obs:
        new = bpy.data.objects.new("Copy", ob.data)
        new["look"] = ob["look"]
        bpy.context.collection.objects.link(new)
        new.location, new.rotation_euler = at, (0, 0, math.radians(yaw))
        out.append(new)
    return out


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
    place("rock_bridge", folder / "final2")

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
    far_piece("rock_bridge", folder / "final2")
    shoot(folder / "rock_bridge_lod", (25, -250, -40), (43, 0, -8), 60, (1200, 760))


SCENES = {n: f for n, f in (("rock_bridge", bridge_scene), ("isles", _find("isle_scene")), ("gauge_station", _find("gauge_scene")), ("vents", _find("vent_scene")), ("small", _find("small_scene")), ("colliders", _find("collider_scene")), ("grotto", _find("grotto_scene")), ("parts", _find("sheet_scene"))) if f}

if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in [a for a in arguments[1:] if a[0] != "-"] or SCENES:
        k.reset()
        SCENES[name](folder, arguments)
    if "--facts" in arguments:
        k.reset()
        falls_anchors(folder / "final2")
