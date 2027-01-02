"""Landmarks and shared nature of Pink Dunes (tools/model/AUFTRAG7.md, package A).
blender -b --factory-startup --python tools/model/dunes_giants.py -- OUT_DIR [names] [--dry]     JSON, pictures, sheet.jpg, world/anchors/dunes_a.json

Rock comes from dunes_rock.py (banded sandstone, basalt drums), leaves from cover.py and flora2.py, pictures from dunes_life.py.
Front -Y, world east is -X here (+X in Roblox), the wind comes from the west (+X). Every model is a dict: suffix -> (object, material).
"""
import contextlib
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.append(str(Path(__file__).parent))
import cover as c
import dunes_life as life
import dunes_rock as R
import flora2 as f
import geology as g
import kit as k
from far_stone import cracks

V, UP, TAU, EAST = Vector, Vector((0, 0, 1)), math.tau, Vector((-1, 0, 0))
rgb, mix, noise, step, smax, smin, blend, polar = k.rgb, k.mix, g.noise, g.step, g.smax, g.smin, g.blend, f.polar
SAND, BASALT, WORN, LIGHT = R.SAND, R.BASALT, R.WORN, R.LIGHT
FACTS = {}  # name -> {"colliders": [...], "anchors": {...}}


@contextlib.contextmanager
def other_stone(stone, worn, sand):
    """The prism tools of dunes_rock in another mineral."""
    keep = R.BASALT, R.WORN, R.SAND
    R.BASALT, R.WORN, R.SAND = stone, worn, sand
    try:
        yield
    finally:
        R.BASALT, R.WORN, R.SAND = keep


def block(at, size, yaw=0.0, walk=False):
    """Collider from Blender places (x, y, z) and sizes; `yaw` in degrees, seen from above, against the clock in Blender."""
    return {"at": [round(-at[0], 2), round(at[2], 2), round(at[1], 2)], "size": [round(size[0], 2), round(size[2], 2), round(size[1], 2)], "turn": [0.0, round(yaw, 1), 0.0], "walk": walk}


def point(at, yaw=None):
    out = {"at": [round(-at[0], 2), round(at[2], 2), round(at[1], 2)]}
    return out if yaw is None else {**out, "yaw": yaw}


def solid(b, name="Stone"):
    """Collected faces to an object, without the dust of Basalt.object."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(p) for p in b.v], [], b.f)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    k._paint(ob, [tuple(min(max(x, 0), 1) for x in q) for q in b.c])
    return ob


# Cave mouths ------------------------------------------------------------------------------------------------------


def dn_cave_mouth_a():
    """Sandstone. The slope meets it at y = 0: 3 to 4 stand free in front, 6 go into the hill. A heavy western shoulder, a broken eastern one."""
    over = [(13.0, -4), (12.7, 4), (11.7, 8.6), (12.4, 12.6), (10.2, 17), (7.0, 18.0), (4.6, 20), (-1.4, 19.3), (-5.4, 17.2), (-8.6, 16.8), (-10.2, 13.2), (-12.4, 11.6), (-12.0, 6), (-13.0, 2.6), (-13.0, -4)]
    mouth = [(7.3, -6), (7.2, 0), (6.9, 4.4), (7.0, 8.2), (5.2, 11.6), (2.0, 13.3), (-2.0, 12.9), (-5.0, 11.2), (-6.8, 7.6), (-6.9, 3.6), (-7.3, 0), (-7.3, -6)]

    def field(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        flat = g.outline(x[:, 0, :], z[:, 0, :], over)[:, None, :]
        hole = g.outline(x[:, 0, :], z[:, 0, :], mouth)[:, None, :]
        front = np.interp(x, [-13, -9, -6.5, 0, 6, 9, 13], [-1.4, -2.7, -3.0, -3.7, -3.2, -4.4, -2.6]) + np.interp(z, [-2, 3, 11, 14, 20], [-0.6, 0, 0.5, -0.5, 1.6])
        d = smax(smax(flat, front - y, 0.9), y - 5.6, 0.6)
        d = R.scoured(d, p, 61, 0.95)
        hole = hole - 0.05 * np.abs(y - 1) + R.blocks(y + 0.3 * x, R.pile(p), 63, (2.6, 5), 0.25, 0.3)
        d = smax(d, -hole, 0.5)
        d = smax(d, -g.chip(p, (-9.6, -2.4, 13), (-0.5, -0.8, 0.3), (7, 8), 14), 0.3)
        d = smax(d, -g.chip(p, (9.6, -4.0, 9), (0.55, -0.8, 0.1), (6, 9), -8), 0.3)
        d = R.split(d, p, 9.2, 0.04, 2, 17, 0.4, 2)
        d = R.split(d, p, -8.3, -0.05, -1, 12, 0.35, 1.6)
        return np.maximum(d, -2.6 - z)

    stones = [((10.0, -6.4, 0.5), (2.8, 2.2, 1.9), (8, 14, 30)), ((8.4, -7.2, 0.1), (1.4, 1.2, 0.9), (0, 10, 70)), ((-9.6, -4.6, 0.3), (2.2, 1.7, 1.4), (12, 0, 10))]
    ob = R.sandstone(field, (-14.4, -6.6, -2.6), (14.6, 6.6, 21.4), 0.25, 6600, 61, R.fallen(stones, 61), reach=6)
    FACTS["dn_cave_mouth_a"] = {"anchors": {"door": point((0, -5, 0), 0.0), "inside": point((0, 7, 0))}}
    return {"": (ob, "Rock")}


def dn_cave_mouth_b():
    """Basalt. Two unlike bundles; between them the columns broke off below and hang from their neighbours."""
    b = R.Basalt(71)
    cells = [(s, q) for s, q in cracks(b.rng, 14, 6, 2.15, 0.2) if abs(s[0]) < 12.3 + 0.7 * math.sin(s[1] * 1.9) and -3.4 < s[1] < 5.4]
    hangs = [(s, q) for s, q in cells if np.abs(q[:, 0]).min() < 6.5]
    stand = [(s, q) for s, q in cells if np.abs(q[:, 0]).min() >= 6.5]

    def height(s):
        x, y = s
        high = np.interp(x, [-13, -10, -7, 7, 10, 13], [9.5, 13.5, 17.2, 19.2, 19.6, 14]) + b.r.uniform(-1.6, 0.9)
        if y < -1.5:
            high *= b.r.choice((0.3, 0.45, 0.62, 0.9))
        return float(high)

    b.colony(stand, height, 2.15, base=-2.6, tall=(5, 9), sand=0.4)
    for s, q in hangs:
        x, y = s
        low = 12.4 + 1.5 * max(0, 1 - (x / 7) ** 2) + b.r.uniform(0, 1.3) + (0.8 if y < -1.5 else 0)
        top = np.interp(x, [-8, 0, 8], [16.8, 18.2, 19.6]) + b.r.uniform(-1.3, 0.5) - (1.2 if y < -1.5 else 0)
        b.column(q, low, top, 2.15, tall=(5, 9), rough=0.7)
    dark = 0.55
    b.drum(np.array([(-7, 0.4), (7.4, 0.4), (7.4, 3.2), (-7, 3.2)]), 15.6, 16.4, (), 0, None, dark)
    for x in (-10.0, 9.8):
        b.drum(np.array([(x - 1.2, 1.0), (x + 1.2, 1.0), (x + 1.2, 3.4), (x - 1.2, 3.4)]), -2.6, 9.5, (), 0, None, dark)
    for at, size in (((8.8, -5.4, 0.5), (2.5, 2.2, 2.0)), ((10.9, -4.9, 0.2), (1.6, 1.4, 1.2)), ((-8.9, -5.0, 0.3), (1.9, 1.6, 1.4)), ((-10.4, -4.5, 0.0), (1.0, 0.9, 0.8))):
        b.chunk(at, size)
    FACTS["dn_cave_mouth_b"] = {"anchors": {"door": point((0, -5, 0), 0.0), "inside": point((0, 7, 0))}}
    return {"": (b.done(reach=5), "Rock")}


# Lava stones ------------------------------------------------------------------------------------------------------


def ribbon(b, points, widths, colors, normal):
    """Flat crack along points on a surface; it closes at both ends."""
    left, right = [], []
    for i, p in enumerate(points):
        ahead = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = ahead.cross(normal).normalized() * widths[i] / 2
        left.append(p - side)
        right.append(p + side)
    for i in range(len(points) - 1):
        quad = [left[i], left[i + 1], right[i + 1], right[i]]
        tone = [colors[i], colors[i + 1], colors[i + 1], colors[i]]
        if (quad[1] - quad[0]).cross(quad[3] - quad[0]).dot(normal) < 0:
            quad, tone = quad[::-1], tone[::-1]
        b.face(quad, tone)


def dn_ember_heads():
    """Stepping stone in the lava: seven heads on one level to stand on, lower broken neighbours around, heat in the joints of the foot."""
    b = R.Basalt(83)
    spots = [(np.zeros(2), 0)] + [(np.array((math.cos(a), math.sin(a))) * 2.35, i + 1) for i, a in enumerate(np.arange(6) * TAU / 6 + 0.3)]
    spots += [(np.array((math.cos(a), math.sin(a))) * (4.3 if i % 2 else 4.05), i + 7) for i, a in enumerate(np.arange(12) * TAU / 12 + 0.06)]
    spots = [(s + b.rng.uniform(-0.18, 0.18, 2) * (i > 0), i) for s, i in spots]
    from far_stone import clip
    boxes = [block((0, 0, 6.5), (5.1, 5.1, 17.0), 17, True), block((0, 0, 6.5), (5.1, 5.1, 17.0), 62, True)]
    lows = {7: 9.6, 8: 0, 9: 5.2, 10: 11.8, 11: 7.4, 12: 0, 13: 3.6, 14: 8.4, 15: 12.4, 16: 0, 17: 6.3, 18: 4.1}
    for s, i in spots:
        q = [s + np.array(x) * 1.45 for x in ((-1, -1), (1, -1), (1, 1), (-1, 1), )]
        q = [s + np.array((math.cos(a), math.sin(a))) * 1.75 for a in np.arange(7) * TAU / 7 + i]
        for o, j in spots:
            if j != i and np.linalg.norm(o - s) < 4:
                q = clip(q, (o + s) / 2, o - s)
        q = np.array(q)
        if i < 7:
            b.column(q, -1.6, 15.0, 2.4, rough=0, tall=(6, 8.5), worn=0.12)
        elif lows[i]:
            b.column(q, -1.6, lows[i], 2.3, rough=0.7, tall=(6, 8.5))
            boxes.append(block((s[0], s[1], lows[i] / 2 - 1.1), (1.9, 1.9, lows[i] + 1.6), math.degrees(math.atan2(s[1], s[0]))))
    stone = b.object()

    def heat(p, n):
        q = np.array([d.color[:3] for d in stone.data.color_attributes["Col"].data], np.float32)
        return blend(blend(q, np.array(rgb(96, 46, 38)), step(3.2, -0.4, p[:, 2]) * 0.75), np.array(rgb(50, 44, 46)), step(5, 2.5, p[:, 2]) * step(0.8, 2.4, p[:, 2]) * 0.4)

    g.paint(stone, heat)
    tree = k._tree_of(stone)
    glow = R.Basalt(84)
    hot, dim = rgb(255, 132, 42), rgb(206, 62, 22)
    for i in range(17):
        a = i / 17 * TAU + glow.r.uniform(-0.1, 0.1)
        high, points, widths, colors = glow.r.uniform(1.1, 2.9), [], [], []
        steps, z = 7, -0.7
        for j in range(steps):
            t = j / (steps - 1)
            z = -0.7 + (high + 0.7) * t
            w = a + glow.r.uniform(-0.05, 0.05) * (1 + 0.6 * t)
            out = V((math.cos(w), math.sin(w), 0))
            hit, n, _, _ = tree.ray_cast(out * 12 + UP * z, -out, 20)
            if hit is None:
                break
            points.append(hit + n * 0.05 + out * 0.03)
            widths.append(max(0.34 * (1 - t) ** 0.8 * glow.r.uniform(0.7, 1.3), 0.03))
            colors.append(mix(hot, dim, t))
        if len(points) == steps and max((p - q).length for p, q in zip(points, points[1:])) < 1.1:
            ribbon(glow, points, widths, colors, V((math.cos(a), math.sin(a), 0)))
    FACTS["dn_ember_heads"] = {"colliders": boxes, "anchors": {"stand": point((0, 0, 15))}}
    return {"rock": (g.dress(stone, 32, **{**LIGHT, "reach": 4}), "Rock"), "glow": (solid(glow, "Glow"), "Neon")}


# Quartz -----------------------------------------------------------------------------------------------------------

ROSY = (rgb(136, 98, 90), rgb(174, 140, 128), rgb(204, 190, 180), rgb(224, 232, 230))  # milky dusky rose at the foot, clear at the tip
TURQUOISE = (rgb(30, 130, 132), rgb(72, 196, 184))


LIT = [ROSY[0], mix(ROSY[len(ROSY) // 2], rgb(120, 176, 170), 0.35), rgb(122, 196, 188), rgb(150, 226, 214)]  # a crystal that turns turquoise towards its tip


def needle(b, foot, way, long, r, seed, tones=ROSY, broken=False, worn=0.05, taper=0.86, deep=1.0, cap=None, steep=38, under=False):
    """Six-sided quartz: uneven prism, three large and three small faces at the tip, a light worn edge. `cap`: only the tip, a little proud.
    `broken`: snapped across. `under`: its lower end is closed (a piece that lies free)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    turn = rng.uniform(0, TAU)
    around = [(turn + (i + rng.uniform(-0.13, 0.13)) * TAU / 6, rng.uniform(0.9, 1.08)) for i in range(6)]
    grow = 1.0 if cap is None else 1.035
    ring = lambda z, s: [bm.verts.new((math.cos(a) * r * m * s * grow, math.sin(a) * r * m * s * 0.88 * grow, z)) for a, m in around]
    low, high = ring(-deep, 1.0), ring(long * 1.02, taper)
    bm.faces.new(low[::-1])
    bm.faces.new(high)
    for i in range(6):
        bm.faces.new((low[i], low[(i + 1) % 6], high[(i + 1) % 6], high[i]))
    apex = V((rng.uniform(-0.25, 0.25) * r, rng.uniform(-0.25, 0.25) * r, long * (1 if cap is None else 1.0) + (0 if cap is None else 0.035 * r)))
    planes = []
    if broken:
        a = rng.uniform(0, TAU)
        planes = [(V((math.cos(a) * 0.5, math.sin(a) * 0.5, 1)), V((0, 0, long - r * 0.5))), (V((math.cos(a + 2.4) * 0.9, math.sin(a + 2.4) * 0.9, 1)), V((0, 0, long - r * 0.3)))]
    else:
        for i in range(6):
            a = (around[i][0] + around[(i + 1) % 6][0] + (TAU if i == 5 else 0)) / 2
            e = math.radians(steep + rng.uniform(-3, 3))
            n = V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
            planes.append((n, apex + n * r * (rng.uniform(0, 0.04) if i % 2 else rng.uniform(0.1, 0.3))))
    for n, at in planes:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=at, plane_no=n, clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02 * r)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.03, verts=bm.verts, edges=bm.edges)
    for q in bm.faces:
        q.material_index = 0
    if worn and cap is None:
        for q in bmesh.ops.bevel(bm, geom=list(bm.edges), offset=worn * r, segments=1, affect="EDGES", clamp_overlap=True)["faces"]:
            q.material_index = 1
    if cap is not None:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, long - cap * r), plane_no=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1), clear_inner=True)
    else:
        for t in (0.0, 0.3, 0.62):
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, long * t + rng.uniform(0, 0.08) * long), plane_no=(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 1))
    layer = bm.verts.layers.float.new("up")
    for v in bm.verts:
        v[layer] = min(max(v.co.z / long, 0), 1)
    bm.transform(Matrix.Translation(foot) @ UP.rotation_difference(V(way).normalized()).to_matrix().to_4x4())
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if cap is not None and sum(q.normal.dot(V(way)) for q in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for q in bm.faces:
        if q.calc_area() < 1e-5 or (not under and cap is None and q.normal.dot(V(way).normalized()) < -0.9):
            continue
        tone = rng.uniform(0.9, 1.08)
        row = []
        for v in q.verts:
            col = f.ramp(tones, v[layer])
            if cap is None:
                col = mix(tuple(x * tone for x in col), (1, 0.98, 0.95), 0.34 if q.material_index else 0)
                if broken and not q.material_index and q.normal.dot(V(way).normalized()) > 0.5:
                    col = mix(col, tones[-1], 0.6)
            row.append(col)
        b.face([v.co for v in q.verts], row)
    bm.free()


def crust(b, spots):
    for at, size in spots:
        b.chunk(at, size, (b.r.uniform(-16, 16), b.r.uniform(-16, 16), b.r.uniform(0, 360)))


def quartz(name, seed, needles, stones, lit):
    """needles: (foot, lean x, lean y, long, radius)"""
    stone, clear, glow = R.Basalt(seed), R.Basalt(seed), R.Basalt(seed)
    with other_stone(rgb(66, 56, 62), rgb(112, 92, 90), rgb(120, 92, 88)):
        crust(stone, stones)
        rock = stone.object()
    for i, (foot, lx, ly, long, r) in enumerate(needles):
        needle(clear, foot, (lx, ly, 1), long, r, seed + i, LIT if i in lit else ROSY, broken=i == len(needles) - 1, worn=0.07)
        if i in lit:  # only outside at night; in the cave the colour of the body is enough, a neon tip is a flat bright patch
            needle(glow, foot, (lx, ly, 1), long, r, seed + i, TURQUOISE, worn=0, cap=lit[i])
    light = {**LIGHT, "shade_color": (0.5, 0.38, 0.44), "shade": 0.5}
    return {"rock": (g.dress(rock, 32, **{**light, "reach": 2}), "Rock"), "": (g.dress(solid(clear, "Quartz"), 14, **{**light, "reach": 3}), "SmoothPlastic"), "glow": (solid(glow, "Glow"), "Neon")}


def dn_quartz_a():
    """Stands up from its crust; the foot may sink into floor or wall, +Z is the way it grows."""
    needles = [((0.1, 0.2, 0.3), 0.10, -0.04, 8.7, 0.92), ((-1.0, -0.3, 0.3), -0.34, -0.14, 6.3, 0.7), ((1.25, 0.0, 0.3), 0.42, 0.02, 5.6, 0.66), ((0.3, -1.1, 0.2), 0.12, -0.5, 4.3, 0.56), ((-0.5, 1.1, 0.2), -0.16, 0.44, 4.9, 0.6),
               ((-1.9, 0.5, 0.1), -0.8, 0.2, 3.1, 0.42), ((1.9, -0.9, 0.1), 0.85, -0.5, 2.7, 0.38), ((-1.2, -1.4, 0.0), -0.5, -0.8, 2.3, 0.34), ((1.3, 1.3, 0.1), 0.6, 0.7, 2.6, 0.38), ((2.2, 0.5, 0.0), 1.0, 0.2, 1.6, 0.28), ((0.9, -1.0, 0.1), 0.35, -0.3, 2.9, 0.5)]
    stones = [((0, 0, -0.1), (3.6, 3.2, 1.5)), ((-1.7, 0.4, -0.2), (2.4, 2.2, 1.2)), ((1.8, -0.4, -0.2), (2.6, 2.2, 1.2)), ((0.3, -1.6, -0.3), (2.4, 1.8, 1.1)), ((0.2, 1.7, -0.3), (2.6, 1.9, 1.1)), ((-1.6, -1.4, -0.4), (1.7, 1.4, 1.0)), ((2.9, 0.8, -0.4), (1.3, 1.1, 0.9))]
    return quartz("dn_quartz_a", 210, needles, stones, {0: 1.05, 2: 0.95, 4: 0.9})


def dn_quartz_b():
    """Flat rosette: the crystals lie outwards close above the crust, for walls and low places."""
    needles = [((0.2, 0, 0.5), 0.5, -0.2, 4.1, 0.62), ((0.7, 0.3, 0.3), 2.0, 0.5, 4.4, 0.55), ((-0.6, 0.2, 0.4), -1.6, 0.3, 4.2, 0.58), ((0.1, -0.6, 0.3), 0.2, -1.9, 3.5, 0.5), ((-0.2, 0.7, 0.3), -0.4, 1.7, 3.3, 0.48), ((-0.6, -0.5, 0.3), -1.5, -1.5, 3.0, 0.42),
               ((0.7, 0.8, 0.2), 1.5, 1.9, 2.7, 0.4), ((-0.3, 0.1, 0.5), -0.35, 0.3, 2.8, 0.44), ((0.9, -0.5, 0.2), 1.9, -1.3, 2.3, 0.44)]
    stones = [((0, 0, -0.1), (3.0, 2.8, 1.3)), ((1.3, 0.4, -0.3), (2.2, 1.9, 1.0)), ((-1.3, 0.1, -0.3), (2.3, 2.0, 1.0)), ((0.1, -1.3, -0.3), (2.0, 1.6, 1.0)), ((-0.2, 1.3, -0.35), (2.0, 1.6, 1.0))]
    return quartz("dn_quartz_b", 251, needles, stones, {1: 1.0, 2: 0.9, 7: 0.9})


# Canyon plants ----------------------------------------------------------------------------------------------------

SHADY = (rgb(42, 58, 48), rgb(66, 100, 80), rgb(108, 142, 100), rgb(168, 172, 116))
OLD = (rgb(84, 64, 46), rgb(136, 112, 72), rgb(176, 148, 92), rgb(196, 164, 110))


def dn_hanging():
    """Origin = its root in the crack, at the wall (y = 0); everything hangs down from there. Long and short strands, the eldest dry at the tips."""
    keep, c.ROOT = c.ROOT, -30.0
    s = c.Skin(611)
    rng = s.rng
    strands = [(-2.3, 6.2), (-1.7, 8.3), (-1.2, 4.4), (-0.8, 9.0), (-0.3, 6.9), (0.2, 7.9), (0.6, 5.1), (1.0, 6.3), (1.5, 3.7), (1.9, 5.4), (2.4, 2.9), (-2.7, 3.3), (0.0, 3.4), (-1.5, 2.6)]
    for i, (x, long) in enumerate(strands):
        out = rng.uniform(0.7, 1.9) if i % 2 else rng.uniform(0.4, 1.0)
        spread = x * 0.28 + rng.uniform(-0.3, 0.3)
        root = V((x * 0.72, 0.35, rng.uniform(-0.25, 0.15)))
        path = f.even([root, root + V((spread * 0.5, -0.35 - out * 0.6, 0.35)), root + V((spread, -0.35 - out, -0.22 * long)), root + V((spread * 1.15, -0.3 - out * 0.9, -0.62 * long)), root + V((spread * 1.1 + rng.uniform(-0.3, 0.3), -0.3 - out * 0.75, -long))], 8)
        tones = c.tone(rng, SHADY, 0.1)
        s.stick([(p, 0.075 - 0.006 * j) for j, p in enumerate(path)], mix(SHADY[1], OLD[1], 0.55))
        pairs = round(long * 2.1)
        for j in range(pairs):
            t = 0.1 + 0.9 * j / (pairs - 1)
            q = min(t * 8, 7.999)
            p = path[int(q)].lerp(path[int(q) + 1], q % 1)
            size = 0.95 * (1 - 0.45 * t) * rng.uniform(0.85, 1.15)
            dry = t > 0.8 and i % 4 == 1
            low, tip = (OLD[1], OLD[3]) if dry else (mix(tones[1], tones[0], 0.4), mix(tones[2], tones[3], 0.55 * t))
            for d in (-1, 1):
                if d > 0:  # they sit in turn, never as a ladder
                    u = min(q + 4 / pairs, 7.999)
                    p, size = path[int(u)].lerp(path[int(u) + 1], u % 1), size * rng.uniform(0.7, 1.15)
                way = V((d * rng.uniform(0.6, 1.0), rng.uniform(-0.9, 0.0), -0.55 - 0.3 * t))
                s.leaf(p, way, V((0, -1, 0.7)), size, size * 0.52, low, tip, fold=0.2, droop=0.14, broad=t < 0.55)
    for i in range(22):  # tuft in the crack
        x = rng.uniform(-2.3, 2.1)
        s.leaf(V((x, 0.2, rng.uniform(-0.3, 0.1))), V((x * 0.25, -1, rng.uniform(-0.2, 1.1))), UP, rng.uniform(0.9, 1.6), 0.5, SHADY[1], SHADY[2], broad=True, droop=0.3)
    ob = s.object("Leaves")
    c.ROOT = keep
    return {"leaves": (ob, "SmoothPlastic")}


def dn_canyon_fern():
    """One open funnel, two old fronds on the ground, rolled shoots in the middle."""
    s = c.Skin(623)
    rng = s.rng
    tones = (rgb(40, 58, 50), rgb(62, 102, 84), rgb(104, 146, 104), rgb(168, 176, 118))
    for i, size in enumerate((4.0, 3.3, 3.8, 3.0, 3.7, 3.4)):
        a = 0.3 + i / 6 * TAU + rng.uniform(-0.22, 0.22)
        c.frond(s, polar(a) * 0.2, a, size, rng.uniform(0.9, 1.03), c.tone(rng, tones, 0.1), round(size * 7), 0.27, 0.36, high=3.8)
    for a in (0.8, 2.1, 3.3, 5.4):
        c.frond(s, polar(a) * 0.2, a, rng.uniform(2.5, 3.1), 0.68, c.tone(rng, tones, 0.1), 19, 0.27, 0.45, high=3.4)
    for a in (1.5, 4.1):
        c.frond(s, polar(a) * 0.2, a, 3.2, 0.34, c.tone(rng, (OLD[0], *OLD[1:]), 0.1), 13, 0.22, 0.3, high=2)
    for x, y, a, tall in ((0.1, 0.15, 0.5, 2.9), (-0.2, 0.0, 2.9, 2.2), (0.15, -0.2, 4.9, 1.7)):
        c.crozier(s, (x, y), a, tall, (tones[1], tones[2], rgb(140, 138, 84), rgb(150, 118, 74)))
    return {"leaves": (s.object("Leaves"), "SmoothPlastic")}


# Salt -------------------------------------------------------------------------------------------------------------

SALT, SALT_LIGHT, SALT_LOW = rgb(222, 208, 194), rgb(242, 236, 226), rgb(184, 160, 144)


def dn_salt_crust():
    """Dried lake floor: the salt grows in the joints and lifts the rims of the plates. Lies on flat ground."""
    b = R.Basalt(91)
    for s, q in cracks(b.rng, 7, 7, 2.9, 0.3):
        far, a = math.hypot(*s), math.atan2(s[1], s[0])
        if far > 5.3 + 0.6 * math.sin(3 * a + 1):
            continue
        q, rim = R.tidy(q, 0.35), []
        for u, w in zip(q, q[1:] + q[:1]):
            n = max(1, round(np.linalg.norm(w - u) / 0.85))
            rim += [u + (w - u) * i / n for i in range(n)]
        middle = np.mean(rim, 0)
        rise, rows = b.r.uniform(0.7, 1.25) * (1.1 - 0.6 * (far / 6) ** 2), []
        wob = [b.r.uniform(0.75, 1.3) for _ in rim]
        for share, z, much in ((1.0, -1.0, 0), (0.985, 0.02, 0.08), (0.93, 0.34 * rise, 0.16), (0.84, 0.2 * rise, 0.1), (0.7, 0.07, 0.03)):
            rows.append([(*(middle + (p - middle) * (share + b.r.uniform(-0.02, 0.02) * (z > 0))), z * (w if z > 0 else 1) + b.r.uniform(-much, much) * 0.5) for p, w in zip(rim, wob)])
        tone = b.r.uniform(0.96, 1.03)
        colors = [tuple(x * tone for x in t) for t in (SALT_LOW, mix(SALT_LOW, SALT, 0.3), SALT_LIGHT, mix(SALT, SALT_LIGHT, 0.5), SALT)]
        m = len(rim)
        for i in range(4):
            for j in range(m):
                n = (j + 1) % m
                b.face([rows[i][j], rows[i][n], rows[i + 1][n], rows[i + 1][j]], [colors[i], colors[i], colors[i + 1], colors[i + 1]])
        for j in range(m):
            b.face([rows[4][j], rows[4][(j + 1) % m], (*middle, 0.05)], [colors[4], colors[4], mix(colors[4], SALT_LOW, 0.35)])
    return {"": (g.dress(solid(b), 40, **{**LIGHT, "reach": 1.0, "shade": 0.35, "shade_color": (0.6, 0.5, 0.5)}), "Rock")}


def dn_salt_ridge():
    """The crust has nowhere to go: two plates push, break and stand up against each other. Runs along X."""
    with other_stone(SALT, SALT_LIGHT, SALT_LIGHT):
        b = R.Basalt(97)
        for i in range(11):
            x = -5.9 + i * 1.18 + b.r.uniform(-0.2, 0.2)
            side = -1 if i % 2 else 1
            size = (1.25 + 0.75 * math.sin((i + 0.6) / 11.2 * math.pi)) * b.r.uniform(0.85, 1.15)
            n = b.r.choice((5, 6))
            poly = np.array([(math.cos(a) * size * b.r.uniform(0.75, 1.05), math.sin(a) * size * b.r.uniform(0.75, 1.05)) for a in (np.arange(n) + b.rng.uniform(-0.2, 0.2, n)) * TAU / n])
            m = Matrix.Translation((x, side * 0.55 + 0.45 * math.sin(x * 0.5), 0.42)) @ Matrix.Rotation(math.radians(b.r.uniform(-24, 24)), 4, "Z") @ Matrix.Rotation(math.radians(side * b.r.uniform(-68, -40)), 4, "X") @ Matrix.Rotation(math.radians(b.r.uniform(-10, 10)), 4, "Y")
            b.drum(poly, -0.24, 0.2, (), 0.09, m, b.r.uniform(0.92, 1.05))
        for i in range(20):
            x = b.r.uniform(-6.6, 6.6)
            size = b.r.uniform(0.5, 1.2)
            b.chunk((x, b.r.choice((-1, 1)) * b.r.uniform(1.0, 2.3) + 0.45 * math.sin(x * 0.5), 0.05), (size * 1.3, size, size * 0.5), (b.r.uniform(-25, 25), b.r.uniform(-25, 25), b.r.uniform(0, 360)), 0.1)
        ob = solid(b)
    low = lambda p, n: blend(np.array([d.color[:3] for d in ob.data.color_attributes["Col"].data], np.float32), np.array(SALT_LOW), step(0.7, -0.2, p[:, 2]) * 0.45)
    g.paint(ob, low)
    return {"": (g.dress(ob, 32, **{**LIGHT, "reach": 1.6, "shade": 0.5, "shade_color": (0.58, 0.48, 0.5)}), "Rock")}


# The Dune Organ ---------------------------------------------------------------------------------------------------


def mouth(centre, a, r, half, tall, at, through=False, lip=0.5):
    """Tool: a slit or round mouth cut into a pipe towards `a`, worn wide at the lip. Material 2 = lip, 3 = inside."""
    d, side = polar(a), polar(a + math.pi / 2)
    n = 10
    rings = [(r + 2.5, lip * 2.2), (r + 0.1, lip), (r - lip * 1.1, 0.0), (-(r + 2.5) if through else -0.25 * r, 0.0 if through else -0.12 * half)]
    bm = bmesh.new()
    rows = []
    for s, wider in rings:
        row = []
        for i in range(n):
            w = (i + 0.5) / n * TAU
            x, z = math.cos(w), math.sin(w)
            row.append(bm.verts.new(V((centre[0], centre[1], at)) + d * s + side * math.copysign(abs(x) ** 0.8, x) * (half + wider) + UP * math.copysign(abs(z) ** 0.9, z) * (tall + wider)))
        rows.append(row)
    for i, (p, q) in enumerate(zip(rows, rows[1:])):
        for j in range(n):
            bm.faces.new((p[j], p[(j + 1) % n], q[(j + 1) % n], q[j])).material_index = 2 if i < 2 else 3
    bm.faces.new(rows[0]).material_index = 3
    bm.faces.new(rows[-1][::-1]).material_index = 3
    return bm


def bore(centre, r, low, top):
    bm = bmesh.new()
    rows = [[bm.verts.new((centre[0] + math.cos(i / 9 * TAU) * r * s, centre[1] + math.sin(i / 9 * TAU) * r * s, z)) for i in range(9)] for z, s in ((low, 0.8), (top - 1.0, 1.0), (top + 12, 1.0))]
    for p, q in zip(rows, rows[1:]):
        for j in range(9):
            bm.faces.new((p[j], p[(j + 1) % 9], q[(j + 1) % 9], q[j])).material_index = 3
    bm.faces.new(rows[0][::-1]).material_index = 3
    bm.faces.new(rows[-1]).material_index = 3
    return bm


def carved(bm, tools):
    """Boolean with materials kept as face numbers; gives a triangulated bmesh back."""
    def thing(m):
        bmesh.ops.recalc_face_normals(m, faces=m.faces)
        mesh = bpy.data.meshes.new("Cut")
        for i in range(4):
            mesh.materials.append(bpy.data.materials.get(f"Cut{i}") or bpy.data.materials.new(f"Cut{i}"))
        m.to_mesh(mesh)
        m.free()
        ob = bpy.data.objects.new("Cut", mesh)
        bpy.context.collection.objects.link(ob)
        return ob
    body = thing(bm)
    for tool in tools:
        ob = thing(tool.copy())
        m = body.modifiers.new("Cut", "BOOLEAN")
        m.operation, m.object, m.solver = "DIFFERENCE", ob, "EXACT"
        k._select([body])
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(ob)
    out = bmesh.new()
    out.from_mesh(body.data)
    bpy.data.objects.remove(body)
    bmesh.ops.remove_doubles(out, verts=out.verts, dist=0.02)
    bmesh.ops.triangulate(out, faces=out.faces)
    out.normal_update()
    return out


def pipe(b, poly, low, top, size, mouths=(), deep=8.0, tall=(8.0, 14.0), matrix=None, hidden=-3.0):
    """Hollow column of drums. mouths: (angle, height, half width, half height, through)."""
    r, middle = b.r, poly.mean(0)
    reach = float(np.mean(np.linalg.norm(poly - middle, axis=1))) * 0.9
    cuts = [low]
    while cuts[-1] < top - tall[1]:
        cuts.append(min(cuts[-1] + r.uniform(*tall), top - 2.5))
    cuts.append(top)
    tone = r.uniform(0.86, 1.14)
    tools = [(z - t - 1.5, z + t + 1.5, mouth(middle, a, reach, w, t, z, through)) for a, z, w, t, through in mouths]
    if deep:
        tools.append((top - deep, top + 20, bore(middle, reach * 0.62, top - deep, top)))
    for i, (lo, hi) in enumerate(zip(cuts, cuts[1:])):
        last = i == len(cuts) - 2
        own = middle + np.array((r.uniform(-0.1, 0.1), r.uniform(-0.1, 0.1))) + (poly - middle) * r.uniform(0.82, 0.94)
        bm = bmesh.new()
        own = R.tidy(own, 0.5)
        under, upper = [bm.verts.new((x, y, lo)) for x, y in own], [bm.verts.new((x, y, hi + (size if last else 0))) for x, y in own]
        bm.faces.new(under[::-1])
        bm.faces.new(upper)
        for j in range(len(own)):
            n = (j + 1) % len(own)
            bm.faces.new((under[j], under[n], upper[n], upper[j]))
        planes = []
        if last:
            planes.append(((r.uniform(-0.45, 0.1), r.uniform(-0.35, 0.35), 1), (*middle, hi - 0.1 * size)))
        elif r.random() < 0.35:
            w = r.uniform(0, TAU)
            planes.append(((math.cos(w), math.sin(w), 0.9), (middle[0] + math.cos(w) * size * 0.42, middle[1] + math.sin(w) * size * 0.42, hi - size * 0.1)))
        for normal, at in planes:
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=at, plane_no=normal, clear_outer=True)
            bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.1)
        bmesh.ops.dissolve_limit(bm, angle_limit=0.05, verts=bm.verts, edges=bm.edges)
        for q in bm.faces:
            q.material_index = 0
        for q in bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.2, segments=1, affect="EDGES", clamp_overlap=True)["faces"]:
            q.material_index = 1
        mine = [t for a, z, t in tools if a < hi and z > lo]
        if mine:
            bm = carved(bm, mine)
        bm.normal_update()
        drum = tone * r.uniform(0.93, 1.07)
        for q in bm.faces:
            if q.calc_area() < 1e-4 or (q.normal.z < -0.5 and max(v.co.z for v in q.verts) < hidden):
                continue
            kind, row = q.material_index, []
            light = mix(BASALT, WORN, r.uniform(0.25, 0.85))
            for v in q.verts:
                far = math.hypot(v.co.x - middle[0], v.co.y - middle[1]) / reach
                col = (BASALT, light, mix(WORN, SAND, 0.22), mix(rgb(30, 24, 28), mix(BASALT, rgb(120, 84, 66), 0.35), min(max(far - 0.15, 0), 1)))[kind]
                row.append(tuple(x * (drum * (1 + 0.16 * max(q.normal.z, 0)) if kind < 2 else 1) for x in col))
            b.face([(matrix @ v.co) if matrix is not None else v.co.copy() for v in q.verts], row)
        bm.free()
    for _, _, t in tools:
        t.free()


def sandbank(b, height, reach, rings=10, sectors=40, deep=-4.0):
    """Sand round a foot: height(a) against the rock, falls to 0 at reach(a), the rim dives below the ground."""
    rows = []
    for i in range(rings + 1):
        t = i / rings
        row = []
        for j in range(sectors):
            a = j / sectors * TAU
            far, wave = reach(a), 0.35 * math.sin(a * 5 + t * 6) * (1 - t) * t * 4
            z = height(a) * (1 - t) ** 1.55 + wave if i < rings else deep
            share = 0.55 + 0.45 * min(t * rings / (rings - 1), 1) + (0.015 if i == rings else 0)
            row.append((math.cos(a) * far[0] * share, math.sin(a) * far[1] * share, z if i != rings - 1 else -0.25))
        rows.append(row)
    for j in range(sectors):
        b.face([rows[0][j], rows[0][(j + 1) % sectors], (0, 0, 3.0)], SAND)
    for i in range(rings):
        for j in range(sectors):
            n = (j + 1) % sectors
            shade = mix(SAND, rgb(180, 124, 92), 0.1 + 0.1 * math.sin(j * 0.7 + i))
            b.face([rows[i][j], rows[i + 1][j], rows[i + 1][n], rows[i][n]], shade)


def dn_organ():
    """The wind comes from +X, bends round the bundle and plays on it: mouths look west and southwest. The highest pipes stand in the middle."""
    b = R.Basalt(141)
    cells = [(s, q) for s, q in cracks(b.rng, 17, 9, 5.3, 0.2) if (s[0] / 14.0) ** 2 + (s[1] / 8.4) ** 2 < 1]
    far = lambda s: math.hypot((s[0] - 1.0) / 13.5, (s[1] - 0.5) / 9.5)
    cells.sort(key=lambda q: far(q[0]))
    tops = [74, 52, 67, 38, 61, 45, 56, 27, 49, 33, 42, 21, 36, 16, 29, 12, 24]
    print("PART pipes", len(cells))
    for i, (s, q) in enumerate(cells):
        top = tops[i] if i < len(tops) else 9
        mouths = []
        count = 1 if top < 24 else 2 if top < 45 else 3
        for j in range(count):
            z = top * (0.9 - 0.27 * j) - b.r.uniform(3, 6) - (6 if j == 0 else 0)
            if z < 10:
                continue
            a = math.radians(b.r.uniform(-72, 15))
            slit = (i + j) % 3 != 1
            mouths.append((a, z, b.r.uniform(0.75, 1.0) if slit else b.r.uniform(1.3, 1.6), b.r.uniform(4.0, 6.5) if slit else b.r.uniform(1.5, 2.1), j == 0 and i in (0, 2, 4)))
        pipe(b, q, -4.0, top, 5.3, mouths, deep=b.r.uniform(5, 9))
    hexagon = lambda d: np.array([(math.cos(t) * d / 2 * m, math.sin(t) * d / 2 * m) for t, m in ((TAU * i / 6 + 0.3, b.r.uniform(0.94, 1.06)) for i in range(6))])
    for at, way, tip, long, d, holes in (((13.5, -9.6, 1.8), 177, 3, 16.5, 4.9, ((0.0, 9.5, 0.6, 2.6, False),)), ((-9.5, -10.2, 0.9), 192, -2, 8.5, 4.2, ())):
        m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(way), 4, "Z") @ Matrix.Rotation(math.radians(90 + tip), 4, "Y")
        pipe(b, hexagon(d), 0, long, d, [(math.pi, *h[1:]) for h in holes], 5.0, (4, 6.5), m, -99)
    for at, size in (((4.5, -10.6, 0.4), (2.4, 2.1, 2.0)), ((-3.2, -9.6, 1.0), (3.2, 2.8, 2.6)), ((-12.5, 6.5, 0.4), (2.6, 2.2, 2.0))):
        b.chunk(at, size)
    toward = lambda a: max(math.cos(a), 0)
    sandbank(b, lambda a: 3.4 + 5.0 * toward(a) ** 1.2 + 3.2 * max(-math.cos(a), 0) ** 3, lambda a: (17.0 + 2 * max(-math.cos(a), 0) ** 6, 11.2))
    ob = b.object()
    return {"": (g.dress(ob, 32, **{**LIGHT, "shade": 0.5, "reach": 9}), "Rock")}


# Rose quartz ------------------------------------------------------------------------------------------------------


def dn_rose_spires():
    """One druse out of one throat of basalt. Every needle has thinner ones grown to its side; two snapped, their pieces lie where they fell."""
    b, q = R.Basalt(161), R.Basalt(162)

    def height(s):
        far = math.hypot(s[0] / 15.5, s[1] / 12.5)
        if far > 1 + 0.1 * math.sin(3 * math.atan2(s[1], s[0]) + 0.5):
            return None
        return max(9.5 * (1 - far ** 1.7) * b.r.uniform(0.6, 1.25) + (2.5 if 0.45 < far < 0.75 else 0), 1.3)

    b.colony(cracks(b.rng, 17, 14, 4.0, 0.22), height, 4.0, base=-4.0, sand=0.5, tall=(5, 9), worn=0.18)
    for at, size in (((12, -11.5, 0.8), (3.4, 3.0, 2.8)), ((9, -13.2, 0.2), (1.8, 1.6, 1.4)), ((-12.5, -10.5, 0.6), (2.8, 2.5, 2.2)), ((-16.5, 4, 0.5), (2.4, 2.2, 2.0))):
        b.chunk(at, size)
    big = [((1, 1, 3), (0.04, 0.05), 69, 3.9, 0), ((5.5, -1, 3), (0.23, -0.07), 57, 3.1, 0), ((-4, 0.5, 3), (-0.19, -0.04), 49, 2.9, 0), ((-0.5, -4.5, 3), (-0.05, -0.3), 34, 2.4, 0), ((3, 5.5, 3), (0.12, 0.3), 41, 2.6, 0), ((8.5, 3, 3), (0.5, 0.12), 24, 2.5, 1), ((-8, -2.5, 3), (-0.5, -0.16), 17, 2.3, 1)]
    rng = random.Random(5)
    for i, (foot, lean, long, r, broken) in enumerate(big):
        way = V((*lean, 1)).normalized()
        needle(q, foot, way, long, r, 300 + i, broken=bool(broken), deep=6, steep=25, taper=0.8, worn=0.06)
        for j in range(2 if broken else 3):  # grown to its side, parallel
            a = rng.uniform(0, TAU) if j else -1.2 + i
            share = (0.62, 0.4, 0.26)[j] * rng.uniform(0.85, 1.15)
            at = V(foot) + polar(a) * r * 0.8
            needle(q, at, (way + polar(a) * 0.012).normalized(), long * share, r * (0.5, 0.42, 0.36)[j], 340 + i * 5 + j, deep=6, steep=27, taper=0.84, worn=0.07)
    for i in range(15):
        a = i * 2.4 + 0.3
        far = 6.5 + 4.5 * (i % 3) / 2
        needle(q, (math.cos(a) * far, math.sin(a) * far * 0.8, 2), V((math.cos(a) * 0.55, math.sin(a) * 0.5, 1)), rng.uniform(5.5, 13) * (1.15 - far * 0.045), rng.uniform(0.7, 1.25), 400 + i, deep=4, steep=30, worn=0.08)
    for i, (foot, way, long, r) in enumerate((((13.5, -7.5, 1.3), (0.75, -0.55, 0.0), 13.0, 2.2), ((-14, -5.5, 1.1), (-0.95, -0.25, -0.01), 8.5, 1.95), ((6.5, -14.2, 0.5), (-0.8, -0.3, 0.06), 4.0, 1.2))):
        needle(q, foot, way, long, r, 450 + i, tones=ROSY[1:], deep=0.5, steep=25, worn=0.06, under=True, broken=i == 2)
    light = {**LIGHT, "shade_color": (0.55, 0.42, 0.46)}
    return {"rock": (g.dress(b.object(), 32, **{**light, "reach": 7}), "Rock"), "": (g.dress(solid(q, "Quartz"), 14, **{**light, "shade": 0.45, "reach": 9}), "SmoothPlastic")}


# The Long Neck ----------------------------------------------------------------------------------------------------

BONE, BONE_LOW, BONE_LIGHT = rgb(206, 182, 146), rgb(128, 92, 70), rgb(232, 216, 186)


def vertebra(kind, triangles):
    """Local: +Z to the head, +Y the back of the animal, about 5 long. kind 0: neck, 1: trunk, 2: neck, weathered."""
    clay = g.Clay((-3.6, -3.0, -5.2), (3.6, 5.2, 3.6), 0.15)
    p = clay.p
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    m = np.stack([ax, y, z], -1)
    d = np.maximum(np.hypot(x, y * 1.08) - (1.02 + 0.62 * np.clip(np.abs(z + 0.1) / 2.1, 0, 1.1) ** 3), np.abs(z) - 2.2)
    d = smin(d, g.length(p - np.array((0, 0, 2.0), np.float32)) - 1.25, 0.3)
    d = smax(d, -(g.length(p - np.array((0, 0, -2.9), np.float32)) - 1.35), 0.2)
    d = smin(d, g.box(p, (0, 1.3, -0.1), (1.7, 1.4, 3.0), None, 0.4), 0.5)
    high = (3.0, 4.6, 2.5)[kind]
    spine = np.maximum(np.maximum(np.abs(x) - 0.34 - 0.12 * np.clip(y - 2, 0, 2), np.abs(z + 0.5 + 0.2 * (y - 1)) - (1.25 - 0.12 * y)), np.maximum(y - high, 1.0 - y))
    d = smin(d, spine, 0.35)
    if kind != 1:
        d = smin(d, g.limb(m, (0.7, 1.3, 1.0), (1.05, 1.7, 2.9), 0.5, 0.34), 0.3)
        d = smin(d, g.limb(m, (0.7, 0.2, 0.3), (2.3, -0.5, 0.1), 0.62, 0.42), 0.4)
        if kind == 0:
            d = smin(d, g.limb(m, (2.2, -0.6, 0.5), (1.9, -1.5, -4.6), 0.4, 0.13), 0.3)
    else:
        d = smin(d, g.limb(m, (0.7, 1.4, 0.0), (3.0, 2.1, -0.3), 0.6, 0.46), 0.4)
    d = d + noise(p, 1.3, 7 + kind) * 0.12
    if kind == 2:
        d = smax(d, -g.chip(p, (1.0, 2.0, 0.6), (0.7, 0.6, 0.4), (4, 5), 10), 0.15)
    return g.calm(clay.mesh(d, triangles, None, 1, 0.05, "Bone"))


def skull(triangles):
    """Local: +X to the snout, +Z up, 12 long, narrow. Sockets high and far back, one large opening before them, the jaw a little open."""
    clay = g.Clay((-3, -2.8, -4.6), (11.2, 2.8, 3.4), 0.13)
    p = clay.p
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    m = np.stack([x, np.abs(y), z], -1)
    q = np.stack([x, y * 1.15, z], -1)
    d = smin(g.limb(q, (-0.6, 0, 0.1), (2.8, 0, 0.5), 1.75, 1.7), g.limb(q, (2.8, 0, 0.1), (9.8, 0, -1.1), 1.35, 0.72), 0.9)
    d = smin(d, g.limb(q, (-1.6, 0, 1.3), (1.6, 0, 1.9), 0.5, 0.6), 0.6)
    d = smin(d, g.limb(m, (-0.4, 1.25, -0.6), (-0.3, 1.25, -2.5), 0.6, 0.42), 0.4)
    d = smax(d, -(g.length((m - np.array((2.3, 1.75, 0.65), np.float32)) * np.array((0.95, 0.8, 1.0), np.float32)) - 0.82), 0.16)
    d = smax(d, -(g.length((m - np.array((5.0, 1.25, -0.2), np.float32)) * np.array((0.42, 1.0, 1.05), np.float32)) - 0.5), 0.14)
    d = smax(d, -(g.length((m - np.array((8.6, 0.75, -0.55), np.float32)) * np.array((0.6, 1, 1.3), np.float32)) - 0.34), 0.1)
    jaw = smin(g.limb(m, (-0.3, 1.25, -2.5), (4.5, 0.95, -3.1), 0.52, 0.5), g.limb(m, (4.5, 0.95, -3.1), (9.3, 0.25, -3.1), 0.5, 0.42), 0.2)
    d = smin(d, jaw, 0.12)
    for i in range(7):
        t = i / 6
        for base, up, jawline in ((-1.35 - 0.35 * t, -0.62, 0), (-2.75, 0.55, 1)):
            at = (4.6 + 4.7 * t, 0.9 - 0.45 * t, base)
            d = smin(d, g.limb(m, at, (at[0] + 0.1, at[1], at[2] + up), 0.2, 0.07), 0.08)
    d = d + noise(p, 1.5, 5) * 0.09
    return g.calm(clay.mesh(d, triangles, None, 1, 0.02, "Skull"))


def dn_longneck():
    """Head to the west (+X). Trunk in the east: under the ribs one walks through along X. The stone still holds the lower neck and the hip end."""
    line = [(-21, 15.2), (-10, 18.2), (1, 18.6), (11, 24), (16.4, 36), (13.4, 49), (8.2, 60), (8.6, 70), (14.2, 76.6)]
    path = k.curve([(x, 0.0, z) for x, z in line], 12)
    steps = [0.0]
    for p, q in zip(path, path[1:]):
        steps.append(steps[-1] + (V(q) - V(p)).length)

    def at(s):
        i = next((i for i in range(len(path) - 1) if steps[i + 1] >= s), len(path) - 2)
        a, b = V(path[i]), V(path[i + 1])
        return a.lerp(b, (s - steps[i]) / (steps[i + 1] - steps[i])), (b - a).normalized()

    bones, shapes = [], [vertebra(0, 375), vertebra(1, 300), vertebra(2, 320)]
    far, i, ribs = 1.5, 0, []
    while far < steps[-1] - 1.5:
        t = far / steps[-1]
        size = 1.28 - 0.42 * t if t > 0.24 else 1.15
        p, ahead = at(far)
        kind = 1 if p.x < -1 and t < 0.3 else 2 if i % 4 == 2 else 0
        back = V((-ahead.z, 0, ahead.x))
        side = back.cross(ahead)
        m = Matrix((side, back, ahead)).transposed().to_4x4()
        ob = shapes[kind].copy()
        ob.data = shapes[kind].data.copy()
        bpy.context.collection.objects.link(ob)
        sway = V((0, 0.5 * math.sin(i * 0.9) * (t > 0.3), 0))
        ob.data.transform(Matrix.Translation(p + sway) @ m @ Matrix.Rotation(math.radians(5 * math.sin(i * 1.7)), 4, "Z") @ Matrix.Scale(size, 4))
        bones.append(ob)
        if kind == 1:
            ribs.append(p)
        far += 5.15 * size
        i += 1
    print("PART vertebrae", i, "ribs", len(ribs))
    for n, p in enumerate(ribs):
        for d in (-1, 1):
            wide = 8.6 - 0.35 * n
            shape = [(p.x, d * 2.6, p.z + 2.0, 0.62), (p.x - 0.6, d * 6.2, p.z + 0.6, 0.72), (p.x - 1.1, d * wide, 11.0, 0.7), (p.x - 0.9, d * (wide + 0.2), 5.0, 0.6), (p.x - 0.1, d * (wide - 0.9), -4.0, 0.5)]
            if n == 1 and d == -1:  # broken; the rest lies in the sand below
                shape = shape[:2] + [(p.x - 0.95, d * 7.9, 12.9, 0.6)]
                bones.append(f.limb([(-18.0, -11.6, 0.1, 0.5), (-14.5, -12.6, 0.45, 0.66), (-10.6, -11.9, 0.35, 0.6), (-7.9, -10.2, -0.2, 0.42)], 7, 3, 2, 0.1, seed=9))
            bones.append(f.limb(shape, 7, 4, 2, 0.12, seed=n * 2 + d))
    head, ahead = at(steps[-1])
    top = skull(1350)
    top.data.transform(Matrix.Translation(head + V((1.0, 0, 0.9))) @ Matrix.Rotation(math.radians(7), 4, "Y") @ Matrix.Scale(1.14, 4))
    bones.append(top)
    for ob in shapes:
        bpy.data.objects.remove(ob)
    for ob in bones:
        k._paint(ob, [BONE] * len(ob.data.vertices))
    bone = k.keep(bones)
    edge = g.edges_of(bone)

    def fn(p, n):
        out = np.tile(np.array(BONE, np.float32), (len(p), 1)) * (1 + noise(p, 2.4, 3)[:, None] * 0.1)
        out = blend(out, np.array(BONE_LOW), np.clip(-edge * 2.2, 0, 1) * 0.7)
        out = blend(out, np.array(BONE_LIGHT), np.clip(edge * 1.3, 0, 1) * 0.5)
        out = blend(out, np.array(BONE_LOW), step(0.1, 0.6, noise(p * np.array([1, 1, 0.5], np.float32), 3.1, 8)) * 0.45)
        stone = step(46, 16, p[:, 2]) * step(-0.25, 0.35, noise(p, 4.2, 12))  # half turned to stone
        return blend(out, np.array(mix(R.ROSE, BONE, 0.3)), stone * 0.75)

    g.paint(bone, fn)
    fin = [(25, -4), (22.4, 2), (19.4, 8), (20.0, 13), (15.4, 19), (15.2, 25), (17.8, 32), (17.8, 38.5), (15.2, 37.5), (12.6, 31), (8.2, 25), (4.6, 20.5), (2.6, 14), (1.0, 6), (-1.5, 1), (-3, -4)]
    hip = [(-31, -4), (-29.6, 4), (-29.2, 10), (-26.4, 15.5), (-22.4, 17.6), (-19.6, 15.8), (-20.2, 11), (-22.6, 6), (-21.6, 1), (-20, -4)]

    def field(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        d = None
        for shape, half in ((fin, np.interp(z, [-4, 4, 14, 26, 36, 42], [7.6, 5.6, 3.6, 1.9, 1.3, 1.0])), (hip, np.interp(z, [-4, 4, 12, 18], [6.4, 5.0, 3.8, 2.2]))):
            flat = g.outline(x[:, 0, :], z[:, 0, :], shape)[:, None, :]
            thick = np.abs(y - 0.7 * np.sin(z * 0.22 + x * 0.1)) - half
            e = np.maximum(smax(flat, thick, 0.8), (flat + thick) * 0.7071 + 0.9)
            d = e if d is None else np.minimum(d, e)
        d = R.scoured(d, p, 173, 1.0, 0.2, 1.3)
        d = smax(d, -g.chip(p, (18.0, -4.6, 15), (0.55, -0.8, 0.2), (9, 14), 10), 0.4)
        d = R.split(d, p, 9.5, 0.1, 0, 22, 0.5, 2)
        return np.maximum(d, -4.0 - z)

    stones = [((6.5, -8.4, 0.7), (3.6, 2.8, 2.4), (8, 14, 30)), ((9.8, -9.6, 0.2), (1.9, 1.6, 1.3), (0, 10, 70)), ((23.5, 6.8, 0.5), (3.0, 2.3, 2.0), (12, 0, 10)), ((-25, -7.4, 0.4), (2.5, 2.0, 1.7), (10, 8, 50))]
    rock = R.sandstone(field, (-32.5, -10, -4), (28, 10, 43.5), 0.42, 4500, 173, R.fallen(stones, 173), reach=9)
    light = {**LIGHT, "shade_color": (0.48, 0.36, 0.34), "shade": 0.6, "reach": 3.5, "light": 0.08}
    return {"rock": (rock, "Rock"), "": (g.dress(bone, 46, **light), "Sandstone")}


# Sentinels: column plants of the fog side -------------------------------------------------------------------------

GREEN = (rgb(62, 74, 68), rgb(108, 122, 104), rgb(160, 162, 126))  # valley, flank, crest
CORK = (rgb(70, 54, 48), rgb(122, 98, 80), rgb(164, 138, 112))
DRY = (rgb(92, 70, 54), rgb(146, 116, 84), rgb(192, 164, 120))
THORN, FLOWER = (rgb(120, 92, 70), rgb(232, 212, 170)), (rgb(168, 84, 46), rgb(236, 214, 168), rgb(244, 234, 206))


def ribbed(points, ribs, rings, deep=0.16, tones=GREEN, season=6.5, cork=None, seed=0, sharp=0.15, dome=True):
    """Pleated stem through (x, y, z, radius), closed by a ribbed dome. cork(z, angle): 0..1, old bark. Gives the object and its crest points."""
    path = k.curve([tuple(p) for p in points], 10)
    far = [0.0]
    for a, b in zip(path, path[1:]):
        far.append(far[-1] + (V(b[:3]) - V(a[:3])).length)
    rows, i = [], 0
    for n in range(rings + 1):
        want = n / rings * far[-1]
        while i < len(path) - 2 and far[i + 1] < want:
            i += 1
        t = (want - far[i]) / max(far[i + 1] - far[i], 1e-6)
        p = V(path[i]).lerp(V(path[i + 1]), t)
        rows.append((V(p[:3]), (V(path[i + 1][:3]) - V(path[i][:3])).normalized(), p[3] * (1 - sharp * max(math.cos(want / season * TAU), 0) ** 4), want))
    if dome:
        p, ahead, _, want = rows[-1]
        r = path[-1][3]
        rows[-1] = (p, ahead, r, want)
        rows += [(p + ahead * r * math.sin(w) * 1.05, ahead, r * math.cos(w), want + r * w) for w in (0.5, 0.95, 1.3)]
    verts, paints, faces, crests, x = [], [], [], [], None
    sides = ribs * 2
    for n, (p, ahead, r, want) in enumerate(rows):
        x = ahead.orthogonal() if x is None else x - ahead * x.dot(ahead)
        x.normalize()
        y = ahead.cross(x)
        for j in range(sides):
            a = j / sides * TAU
            out = x * math.cos(a) + y * math.sin(a)
            crest = j % 2 == 0
            q = p + out * r * ((1 + 0.03 * math.sin(j * 2.1 + seed)) if crest else 1 - deep * 1.25)
            bark = min(max(cork(q.z, a), 0), 1) if cork else 0
            own = mix(tones[2], tones[1], 0.35 + 0.3 * math.sin(want * 0.9 + j)) if crest else tones[0]
            verts.append(q)
            paints.append(mix(own, CORK[2 if crest else 0] if n % 2 else CORK[1 if crest else 0], bark))
            if crest and r > 0.25 * rows[0][2] and bark < 0.5:
                crests.append((q, out, ahead, want / max(far[-1], 1e-6)))
    for n in range(len(rows) - 1):
        faces += [(n * sides + j, n * sides + (j + 1) % sides, (n + 1) * sides + (j + 1) % sides, (n + 1) * sides + j) for j in range(sides)]
    last = (len(rows) - 1) * sides
    verts.append(rows[-1][0] + rows[-1][1] * (0.02 if dome else 0) * path[-1][3])
    paints.append(mix(tones[1], THORN[1], 0.6) if dome else tones[0])
    faces += [(last + j, last + (j + 1) % sides, len(verts) - 1) for j in range(sides)]
    if not dome:  # lies free: the other end is closed too
        verts.append(rows[0][0])
        paints.append(tones[0])
        faces += [((j + 1) % sides, j, len(verts) - 1) for j in range(sides)]
    mesh = bpy.data.meshes.new("Stem")
    mesh.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new("Stem", mesh)
    bpy.context.collection.objects.link(ob)
    k._paint(ob, paints)
    return ob, crests


def thorns(s, crests, size, share=1.0, count=3):
    """Star of thorns on the crests."""
    for q, out, ahead, _ in crests:
        if s.rng.random() > share:
            continue
        side = out.cross(ahead)
        for i in range(count):
            a = s.rng.uniform(-0.5, 0.5) + (i - (count - 1) / 2) * 1.5
            s.dart(q - out * 0.05, out * 0.8 + (ahead * math.cos(a * 1.3) * (1 if i % 2 else -0.5) + side * math.sin(a)) * 0.9, out.cross(side) + side * 0.3, size * s.rng.uniform(0.6, 1.15), size * 0.13, *THORN)


def flowers(s, crests, size, count, low=0.8):
    """Only on the side the wind and the fog come from (west, +X), high on the stem."""
    spots = [q for q in crests if q[1].x > 0.35 and q[3] > low]
    for q, out, ahead, _ in s.rng.sample(spots, min(count, len(spots))):
        way = (out + ahead * 0.35).normalized()
        u = way.orthogonal().normalized()
        w = way.cross(u)
        grow = size * s.rng.uniform(0.75, 1.15)
        s.stick([(q - out * 0.1, grow * 0.16), (q + way * grow * 0.55, grow * 0.22)], FLOWER[0], 5)
        for ring, (lean, long) in enumerate(((0.9, 1.0), (0.35, 0.75))):
            for i in range(7 - ring * 2):
                a = i / (7 - ring * 2) * TAU + ring
                d = u * math.cos(a) + w * math.sin(a)
                s.leaf(q + way * grow * 0.5, d * lean + way * 0.6, way - d * 0.3, grow * long, grow * 0.42, mix(FLOWER[0], FLOWER[1], 0.6 + 0.3 * ring), FLOWER[2], fold=0.25)


def stems(parts, reach):
    return g.dress(k.keep(parts), 55, shade=0.55, shade_color=(0.4, 0.42, 0.46), light=0.05, ground=0.0, reach=reach)


def dn_sentinel_old():
    """Older than the village. The foot has rotted out from the lee side (door to the east, -X): a room, 9 wide and 9 high. Long arm west, short one east."""
    s = c.Skin(901)
    ragged = lambda z, a: (25.5 + 2.5 * math.sin(3 * a) + 1.5 * math.sin(7 * a + 1) - z) / 4
    main, one = ribbed([(0, 0, 13, 5.2), (0, 0, 24, 4.7), (0.3, 0, 42, 4.9), (-0.4, 0, 62, 4.7), (-1.6, 0, 78, 4.1), (-2.2, 0, 84.2, 3.6)], 15, 27, cork=ragged, seed=1)
    west, two = ribbed([(3.0, -0.4, 40, 2.3), (7.6, -1.0, 40.4, 2.7), (11.8, -1.5, 44.5, 3.0), (12.6, -1.6, 54, 3.1), (12.2, -1.6, 66, 2.9), (11.6, -1.6, 72, 2.5)], 11, 15, seed=2, season=5.5)
    east, three = ribbed([(-3.4, 0.5, 55, 2.0), (-7.4, 1.4, 55.2, 2.3), (-10.2, 2.0, 58.4, 2.5), (-10.4, 2.0, 66.2, 2.2)], 10, 9, seed=3, season=5)
    thorns(s, one + two + three, 1.5, 0.8)
    flowers(s, one, 1.9, 13, 0.9)
    flowers(s, two, 1.7, 9, 0.8)
    flowers(s, three, 1.5, 3, 0.75)

    def field(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        a, far = np.arctan2(y, x), np.hypot(x, y)
        r = np.interp(z, [-4, -1, 1, 4, 9, 15, 20, 24, 29], [11.2, 9.9, 8.9, 8.0, 7.4, 6.5, 5.55, 5.1, 4.6])
        pleat = 0.34 * np.cos(15 * a + 0.5 * np.sin(z * 0.35)) + np.interp(z, [-4, 0, 5, 9], [1.3, 0.9, 0.2, 0]) * np.cos(5 * a + 0.9)
        d = (far - r - pleat) * 0.85 + noise(p * np.array([1, 1, 0.35], np.float32), 1.7, 21) * 0.34
        d = smax(d, (z - (24.0 + 2.2 * np.sin(3 * a) + 1.4 * np.sin(7 * a + 1))) * 0.7, 0.3)
        room = smax(far - 4.75 - 0.2 * np.cos(9 * a), np.hypot(far * 0.75, z - 3.0) - 7.0, 0.8)
        door = smax(np.abs(y + 0.15 * np.sin(z)) - np.interp(z, [-4, 0, 4, 6.5, 8.2], [3.2, 3.1, 3.0, 2.5, 0.9]), np.maximum(x + 2, z - 8.4), 0.4)
        d = smax(d, -np.minimum(room, door), 0.5)
        for at, w, h in ((0.55, 0.42, 1.3), (-0.9, 0.36, 1.1), (1.9, 0.34, 1.0), (-2.0, 0.4, 1.2)):  # eyes in the wood, as in the skeleton of a cactus
            turn = np.abs(np.angle(np.exp(1j * (a - at)))) * far
            d = smax(d, -np.maximum((turn / w + np.abs(z - 6.6 - at) / h - 1) * w * 0.8, 3 - far), 0.25)
        return np.maximum(d, -4.0 - z)

    clay = g.Clay((-13, -13, -4), (13, 13, 28.5), 0.25)
    wood = g.calm(clay.mesh(field(clay.p), 4700, lambda q: q[:, 2] < -3.8, 1, 0.02, "Wood"))
    edge = g.edges_of(wood)

    def bark(p, n):
        far = np.hypot(p[:, 0], p[:, 1])
        out = np.tile(np.array(CORK[1], np.float32), (len(p), 1)) * (1 + noise(p * np.array([1, 1, 0.2], np.float32), 0.9, 4)[:, None] * 0.16)
        out = blend(out, np.array(CORK[2]), np.clip(edge * 1.8, 0, 1) * 0.6)
        out = blend(out, np.array(CORK[0]), np.clip(-edge * 2, 0, 1) * 0.7)
        out = blend(out, np.array(rgb(86, 64, 52)), step(5.6, 4.9, far) * (p[:, 2] < 11) * 0.75)
        return blend(out, np.array(SAND), step(1.3, -0.3, p[:, 2]) * 0.6)

    g.paint(wood, bark)
    wood = g.dress(wood, 42, shade=0.6, shade_color=(0.4, 0.34, 0.36), light=0.04, ground=0.0, reach=5)
    boxes = []
    for i in range(9):
        a = math.radians(180 + 47 + i * 33.25)
        boxes.append(block((math.cos(a) * 6.3, math.sin(a) * 6.3, 4.4), (2.8, 2.6 if i in (0, 8) else 3.9, 10.8), math.degrees(a)))
    boxes += [block((-6.4, 0, 9.0), (2.8, 6.2, 1.8)), block((0, 0, 12.9), (10.5, 10.5, 5.8)), block((0, 0, 29), (8.6, 8.6, 27)), block((-0.3, 0, 56), (8.8, 8.8, 28)), block((-1.7, 0, 78.5), (7.6, 7.6, 18)),
              block((7.5, -1, 41), (8, 5, 5)), block((12.2, -1.6, 58), (5.6, 5.6, 32)), block((-7.0, 1.4, 55.6), (6.5, 4.4, 4.4)), block((-10.3, 2, 62.5), (4.6, 4.6, 13))]
    FACTS["dn_sentinel_old"] = {"colliders": boxes, "anchors": {"door": point((-10.5, 0, 0), -90.0), "inside": point((0, 0, 0))}}
    return {"": (stems([main, west, east], 4), "SmoothPlastic"), "wood": (wood, "Wood"), "leaves": (s.object("Leaves"), "SmoothPlastic")}


def dn_sentinel_a():
    """In its best years: one arm, on the west side."""
    s = c.Skin(902)
    cork = lambda z, a: (5.5 + 1.6 * math.sin(3 * a + 1) - z) / 3
    main, one = ribbed([(0, 0, -1, 3.2), (0, 0, 3, 2.7), (0.2, 0, 14, 2.9), (-0.3, 0, 30, 2.8), (-1.3, 0, 43.6, 2.3)], 12, 19, cork=cork, seed=4, season=5)
    arm, two = ribbed([(1.8, -0.4, 19, 1.2), (4.9, -1.0, 19.2, 1.5), (7.0, -1.4, 22, 1.7), (7.2, -1.4, 28, 1.7), (6.9, -1.4, 33.2, 1.4)], 9, 10, seed=5, season=4)
    thorns(s, one + two, 1.1, 0.8)
    flowers(s, one, 1.4, 8, 0.88)
    flowers(s, two, 1.2, 4, 0.75)
    return {"": (stems([main, arm], 2.5), "SmoothPlastic"), "leaves": (s.object("Leaves"), "SmoothPlastic")}


def dn_sentinel_b():
    """A storm took its tip: it went on with two. An arm lies where it fell, in the lee, and dries."""
    s = c.Skin(903)
    cork = lambda z, a: (4.2 + 1.3 * math.sin(3 * a) - z) / 2.5
    main, one = ribbed([(0, 0, -1, 2.7), (0, 0, 3, 2.3), (0.1, 0, 10, 2.5), (0, 0, 15.4, 2.3)], 11, 8, cork=cork, seed=6, season=4.5)
    left, two = ribbed([(0.3, 0, 13.5, 1.5), (2.4, -0.3, 17, 1.9), (3.5, -0.5, 21, 1.9), (3.3, -0.5, 28.4, 1.6)], 9, 9, seed=7, season=4.5)
    right, three = ribbed([(-0.4, 0, 13.5, 1.4), (-2.3, 0.4, 16.4, 1.7), (-3.4, 0.6, 19.6, 1.7), (-3.9, 0.6, 23.4, 1.4)], 9, 7, seed=8, season=4)
    shed, _ = ribbed([(-4.6, -4.2, 0.9, 1.3), (-7.0, -5.0, 1.0, 1.5), (-10.0, -5.0, 0.95, 1.4), (-12.6, -4.0, 0.7, 0.9)], 9, 8, 0.2, DRY, 3.5, seed=9, dome=False)
    thorns(s, one + two + three, 1.0, 0.8)
    flowers(s, two, 1.2, 6, 0.7)
    flowers(s, three, 1.1, 4, 0.7)
    return {"": (stems([main, left, right, shed], 2.2), "SmoothPlastic"), "leaves": (s.object("Leaves"), "SmoothPlastic")}


def dn_ball_plant():
    """Three ages of ribbed balls; flowers only west."""
    s, parts = c.Skin(904), []
    for i, (x, y, r, tall, ribs) in enumerate(((0.6, 0.6, 3.3, 7.0, 15), (-3.0, -1.1, 2.1, 4.2, 12), (1.9, -3.2, 1.45, 2.7, 10))):
        half = (tall + 0.9) / 2
        line = [(x - 0.25 * t, y, -0.9 + half * (1 - math.cos(t * math.pi / 6)), max(r * math.sin(t * math.pi / 6) ** 0.8, 0.35)) for t in (1.2, 2, 3, 4, 5, 5.6)]
        ob, crests = ribbed(line, ribs, 8 - i, 0.15, GREEN, 50, seed=i, cork=lambda z, a: (0.9 - z) / 1.2, sharp=0)
        parts.append(ob)
        thorns(s, [q for q in crests if q[0].z > 0.3], 0.75, 1.0, 3)
        flowers(s, [(q, o, h, t) for q, o, h, t in crests], 0.8, 6 - 2 * i, 0.72)
    return {"": (stems(parts, 2), "SmoothPlastic"), "leaves": (s.object("Leaves"), "SmoothPlastic")}


def dn_disc_plant():
    """Every season sets one flat disc upon the last; the wind pushes the stacks to the east."""
    s, parts, rng = c.Skin(905), [], random.Random(905)
    for n, (x, y, count, r, lean) in enumerate(((0.9, 0.3, 6, 1.75, 0.34), (-1.1, -1.2, 4, 1.4, 0.5), (1.9, -1.9, 3, 1.15, 0.28))):
        at, axis = V((x, y, -0.35)), V((-0.05, 0, 1)).normalized()
        for i in range(count):
            size = r * (1 - 0.1 * i) * rng.uniform(0.92, 1.08)
            thick = size * 0.42
            axis = (axis + EAST * lean * 0.32 + V((0, rng.uniform(-0.12, 0.12), 0))).normalized()
            line = [(*(at + axis * thick * 2 * t), size * m) for t, m in ((0.02, 0.5), (0.2, 0.86), (0.5, 1.0), (0.78, 0.84))]
            tones = [mix(t, CORK[1], max(0.5 - 0.25 * i, 0)) for t in GREEN]
            ob, crests = ribbed(line, 10, 4, 0.1, tones, 50, seed=i + n, sharp=0, dome=False)
            parts.append(ob)
            rim = [q for q in crests if 0.25 < q[3] < 0.8 and q[0].z > 0.15]
            thorns(s, rim, 0.5, 0.9, 2)
            at = at + axis * thick * 1.5
        flowers(s, [(q, o, h, 1) for q, o, h, t in crests if t > 0.4], 0.6, 2, 0.5)
    return {"": (stems(parts, 1.2), "SmoothPlastic"), "leaves": (s.object("Leaves"), "SmoothPlastic")}


# List, pictures, export -------------------------------------------------------------------------------------------

MODELS = [dn_cave_mouth_a, dn_cave_mouth_b, dn_ember_heads, dn_quartz_a, dn_quartz_b, dn_hanging, dn_canyon_fern, dn_salt_crust, dn_salt_ridge,
          dn_organ, dn_rose_spires, dn_longneck, dn_sentinel_old, dn_sentinel_a, dn_sentinel_b, dn_ball_plant, dn_disc_plant]
RAISE = {"dn_hanging": 9.6}  # only for the picture
SPLIT = {"dn_organ": (33.0,)}  # name -> heights at which a giant is parted into low, (mid,) high
LIFT = {"dn_salt_crust": 8, "dn_salt_ridge": 6}


def export(name, pieces, folder):
    low, high, count = [1e9] * 3, [-1e9] * 3, {}
    for suffix, (ob, material) in pieces.items():
        ob.name = f"{name}_{suffix}" if suffix else name
        k.export(ob, folder / f"{ob.name}.json", {"material": material})
        count[ob.name] = len(ob.data.loop_triangles)
        for v in ob.data.vertices:
            for i in range(3):
                low[i], high[i] = min(low[i], v.co[i]), max(high[i], v.co[i])
        if ob.name in SPLIT:
            cuts = SPLIT[ob.name]
            R.parts_of(folder / f"{ob.name}.json", ob.name, ([f"{ob.name}_{x}" for x in (("low", "high") if len(cuts) == 1 else ("low", "mid", "high"))], cuts))
    print("TOTAL", name, sum(count.values()), count, "x", *(round(q, 1) for q in (low[0], high[0])), "y", *(round(q, 1) for q in (low[1], high[1])), "z", *(round(q, 1) for q in (low[2], high[2])))
    facts = FACTS.get(name)
    if facts:
        path = Path(__file__).parents[2] / "world" / "anchors" / "dunes_a.json"
        book = json.loads(path.read_text()) if path.exists() else {}
        book[name] = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "anchors": facts.get("anchors", {}), "colliders": facts.get("colliders", [])}
        path.write_text(json.dumps(book, indent=1))


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    (folder / "shots").mkdir(parents=True, exist_ok=True)
    every = {m.__name__: m for m in MODELS}
    names = [a for a in arguments[1:] if a[0] != "-"] or list(every)
    for name in names:
        k.reset()
        pieces = every[name]()
        export(name, pieces, folder)
        if "--dry" in arguments:
            continue
        kinds = {{"": "rock"}.get(s, s): ob for s, (ob, _) in pieces.items()} if "rock" not in pieces else {s or "bare": ob for s, (ob, _) in pieces.items()}
        for ob in kinds.values():
            ob.location.z = 0
            ob.data.transform(Matrix.Translation((0, 0, RAISE.get(name, 0))))
        for view, way, mode in (("front", (-0.35, -1), "color"), ("back", (-1, 0.2) if name == "dn_sentinel_old" else (0.5, 1), "color"), ("west", (1, -0.3), "color"), ("black", (0, -1), "black")):
            shots = set(bpy.data.objects)
            life.LOOK[name], life.LIFT[name] = way, LIFT.get(name, 5)
            life.shoot(name, kinds, folder / "shots" / f"{name}_{view}.png", mode)
            for ob in set(bpy.data.objects) - shots:
                bpy.data.objects.remove(ob)
    if "--dry" in arguments:
        return

    def load(path):
        image = bpy.data.images.load(str(path))
        return np.array(image.pixels[:], dtype=np.float32).reshape(image.size[1], image.size[0], 4)[::-1]

    def save(rows, path):
        full = np.concatenate(rows)[::-1]
        image = bpy.data.images.new("Sheet", full.shape[1], full.shape[0])
        image.pixels.foreach_set(full.ravel())
        image.filepath_raw, image.file_format = str(path), "JPEG"
        image.save()

    save([np.concatenate([load(folder / "shots" / f"{n}_{v}.png") for v in ("front", "back", "west", "black")], 1) for n in names], folder / "check.jpg")
    have = [n for n in every if (folder / "shots" / f"{n}_front.png").exists()]
    cells = [load(folder / "shots" / f"{n}_front.png") for n in have]
    cells += [np.ones_like(cells[0])] * (-len(cells) % 5)
    save([np.concatenate(cells[i : i + 5], 1) for i in range(0, len(cells), 5)], folder / "sheet.jpg")


if __name__ == "__main__":
    main()
