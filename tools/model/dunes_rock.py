"""Rock of Pink Dunes: black basalt columns, banded sandstone and the Wind Ring (docs/welt/pompom_dunes_fassung4.md, section 6).
blender -b --factory-startup --python tools/model/dunes_rock.py -- OUT_DIR [names] [--clay]     JSON, pictures and sheet.jpg

Basalt: prisms of a cracked plan (far_stone.cracks), every column a pile of drums with worn edges and a broken crown.
Sandstone: carved as a distance field (geology.Clay). `BANDS` counts in studs above the model's origin and repeats every 24 studs, so
bands run on from model to model when all stand on the same height. Hard beds stand out, soft ones are eaten away.
The wind comes from the west: sand lies in the lee. EAST is -X here (+X in Roblox).
"""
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
import geology as g
import kit as k
from far_stone import cracks

rgb, mix, noise, step, smax, smin, blend = k.rgb, k.mix, g.noise, g.step, g.smax, g.smin, g.blend
ROSE, RUST, CREAM, SAND = rgb(190, 118, 92), rgb(140, 74, 58), rgb(224, 186, 152), rgb(214, 160, 122)
BASALT, WORN = rgb(74, 70, 76), rgb(108, 102, 104)
SUNK = -1.6
LIGHT = dict(shade=0.55, shade_color=(0.52, 0.42, 0.46), light=0.03, ground=0.0)

# Sandstone --------------------------------------------------------------------------------------------------------

PERIOD = 24.0
# from, colour, how far the bed is eaten back
BANDS = [(0.0, ROSE, 0.1), (2.7, RUST, 1.0), (4.0, mix(ROSE, CREAM, 0.15), -0.1), (4.9, CREAM, -0.4), (5.7, ROSE, 0.15), (9.4, RUST, 0.55), (9.9, mix(ROSE, CREAM, 0.3), -0.2),
         (12.6, RUST, 1.1), (14.5, CREAM, -0.45), (16.6, ROSE, 0.3), (17.3, CREAM, -0.1), (17.75, mix(ROSE, RUST, 0.15), 0.2), (20.6, RUST, 0.75), (21.4, mix(ROSE, RUST, 0.35), -0.15)]
STARTS, TONES = np.array([b[0] for b in BANDS]), np.array([b[1] for b in BANDS])


def pile(p):
    """Height in the pile of beds: level, only a breath uneven."""
    return p[..., 2] + noise(p * np.array([1, 1, 0.05], np.float32), 11, 3) * 0.2


def eaten(h, soft):
    at, depth = [], []
    for turn in (-1, 0, 1, 2, 3, 4):
        for i, (start, _, now) in enumerate(BANDS):
            at += [turn * PERIOD + start - soft, turn * PERIOD + start + soft]
            depth += [BANDS[i - 1][2], now]
    order = np.argsort(at, kind="stable")
    return np.interp(h, np.array(at)[order], np.array(depth)[order]).astype(np.float32)


def blocks(u, h, seed, spacing=(3.2, 7.5), much=0.6, groove=0.35):
    """Joints part a group of beds into blocks that stand further out or in and face a little apart. No joint runs through all groups."""
    group = (np.floor(h / PERIOD) * 5 + np.digitize(np.mod(h, PERIOD), (4.0, 9.9, 14.5, 20.6))).astype(int)
    out = np.zeros(h.shape, np.float32)
    for i in np.unique(group):
        rng, lines = random.Random(seed * 131 + int(i)), [-62.0]
        while lines[-1] < 62:
            lines.append(lines[-1] + rng.uniform(*spacing))
        mask = group == i
        x = u[mask]
        cell = np.clip(np.digitize(x, lines), 1, len(lines) - 1)
        line = np.array(lines)
        shift, slope = np.array([rng.uniform(-1, 1) for _ in lines]), np.array([rng.uniform(-0.2, 0.2) for _ in lines])
        near = np.minimum(np.abs(x - line[cell - 1]), np.abs(x - line[cell])) / (groove + 1e-6)
        out[mask] = much * (shift[cell] + slope[cell] * (x - (line[cell - 1] + line[cell]) / 2)) + groove * np.exp(-near ** 2)
    return out


def scoured(d, p, seed, much=1.0, soft=0.16, size=1.0, block=0.55):
    """What wind does to a block: soft beds hollow, long level flutes, deeper on the windward side (west, +X)."""
    come = np.clip(0.75 + noise(p, 9 * size, seed + 4) * 1.1, 0.12, 1.35)  # ledges come and go
    flute = noise(p * np.array([0.3, 0.3, 1.5], np.float32), 1.9 * size, seed + 9)
    if block:
        d = d + blocks(p[..., 0] + 0.4 * p[..., 1], pile(p), seed, (3.2 * size, 7.5 * size), block * much, 0.3 * size)
    return d + eaten(pile(p), soft) * come * much + flute * 0.24 * much + noise(p * np.array([1, 1, 0.55], np.float32), 5.5 * size, seed + 1) * 0.3 * much


def edges_between(low, high):
    return [e for turn in range(-1, 5) for e in STARTS + turn * PERIOD if low < e < high]


def sandstone(field, low, high, cell, triangles, seed, loose=(), drop=None, relax=1, angle=34, extra=None, finish=True, **light):
    """Field to painted rock. Bands are parted by real edges, so their borders stay sharp at any distance."""
    clay = g.Clay(low, high, cell)
    d = field(clay.p)
    heights = pile(clay.p)[np.abs(d) < cell * 2]
    lines = edges_between(float(heights.min()) + 0.3, float(heights.max()) - 0.3)
    drop = drop or (lambda c: c[:, 2] < low[2] + 0.25)
    aim = triangles * 0.6
    for attempt in range(4):
        ob = g.calm(clay.mesh(d, int(aim), drop, relax, 0.05, "Sandstone"))
        g.cut(ob, [lambda p, e=e: pile(p) - e for e in lines], tiny=0.05)
        have = len(ob.data.polygons)
        if have <= triangles * 1.03 or attempt == 3:
            break
        aim *= triangles / have * 0.97
        bpy.data.objects.remove(ob)
    edge = g.edges_of(ob)

    def fn(p, n):
        q = g.inside_of(ob, p)
        z = pile(q)
        index = np.digitize(np.mod(z, PERIOD), STARTS) - 1
        c = TONES[index] * (1 + noise(p * np.array([0.4, 0.4, 2.4], np.float32), 2.2, seed)[:, None] * 0.07)  # fine beds
        upright = step(0.6, 0.25, np.abs(n[:, 2]))
        run = np.clip(noise(p * np.array([1, 1, 0.1], np.float32), 1.7, seed + 11) * 1.7, 0, 1)
        c = blend(c, c * np.array((0.74, 0.66, 0.66)), run * upright * 0.6)  # desert varnish in streaks
        c = blend(c, np.minimum(c * 1.13 + 0.02, 1), np.clip(edge * 2, 0, 1) * 0.5)
        c = blend(c, c * 0.66, np.clip(-edge * 2.2, 0, 1) * 0.6)
        lee = np.clip(0.55 - n[:, 0] * 0.6, 0.2, 1)
        c = blend(c, np.array(SAND), step(0.72, 0.95, n[:, 2]) * 0.7 * lee)  # dust on ledges
        c = blend(c, np.array(SAND), step(1.4, -0.2, p[:, 2]) * 0.45)
        return extra(p, n, c) if extra else c

    g.paint(ob, fn)
    parts = [ob] + (loose() if loose else [])
    if not finish:
        return parts
    return g.dress(k.keep(parts) if len(parts) > 1 else ob, angle, **{**LIGHT, **light})


def fallen(stones, seed):
    """Rounded blocks that fell off the ledges above them."""
    def make():
        rng = random.Random(seed)
        return [g.piece(at, size, seed * 9 + i, turn, rng.choice((ROSE, mix(ROSE, CREAM, 0.45), CREAM, mix(ROSE, RUST, 0.4))), 0.13, None, 6) for i, (at, size, turn) in enumerate(stones)]
    return make


def split(d, p, x, lean, low, high, wide, deep):
    """Upright joint, widened and rounded by the wind."""
    u = np.abs(p[..., 0] - x - lean * p[..., 2] - 0.4 * np.sin(p[..., 2] * 0.45 + x))
    along = np.minimum(p[..., 2] - low, high - p[..., 2])
    return smax(d, np.minimum(wide * (1 + np.minimum(d, 0) / deep) - u, along * 0.4), 0.4)


def wall(masses, core, back, seed, splits=(), extra=None, much=1.0):
    """masses: (x, front, half, yaw, top, slope of the top). core: [(x, height)], solid rock behind the masses."""
    def field(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        d = None
        for i, (mx, front, half, yaw, top, slope) in enumerate(masses):
            e = g.buttress(p, mx, front, half, yaw, 99, seed * 10 + i, 0.07, 0.4)
            e = smax(e, g.hew(p, [((slope, -0.16, 1), (mx, front, top)), ((-math.copysign(0.9, slope), -0.5, 0.9), (mx, front, top + half * 0.55))], 0.35), 0.35)
            d = e if d is None else smin(d, e, 0.25)
        solid = smax(np.maximum(np.abs(x - (core[0][0] + core[-1][0]) / 2) - (core[-1][0] - core[0][0]) / 2, 0.2 - y), (z - np.interp(x, *zip(*core))) * 0.8, 1.2)
        d = scoured(smin(d, solid, 0.6), p, seed, much)
        for values in splits:
            d = split(d, p, *values)
        if extra:
            d = extra(d, p)
        return np.maximum(np.maximum(d, y - back), SUNK - z)
    return field


def sand_wall():
    """Two heavy noses, a sunken middle and a low shoulder at the lee end."""
    masses = [(7.4, -3.4, 4.4, 8, 25.8, 0.08), (1.0, -1.2, 3.4, -8, 20.6, -0.12), (-5.0, -3.2, 3.6, 10, 24.2, 0.16), (-10.9, -1.4, 3.1, -14, 14.5, 0.1), (12.2, -1.2, 2.2, 26, 17.2, -0.15)]
    field = wall(masses, [(-13.6, 13), (-9, 19), (-4, 23.6), (1, 21.8), (7, 25.4), (13.4, 18)], 4, 3, [(4.9, 0.03, 4, 24, 0.55, 2.4), (-1.9, -0.05, 2, 17, 0.4, 2), (-7.6, 0.04, 0, 12, 0.35, 1.6)])
    stones = [((-5.6, -5.0, 0.5), (3.2, 2.5, 2.0), (8, 14, 30)), ((-2.6, -4.7, 0.2), (1.7, 1.5, 1.1), (0, 10, 70)), ((3.4, -4.4, 0.3), (2.2, 1.6, 1.4), (12, 0, 10))]
    return sandstone(field, (-14.5, -6.5, SUNK), (14.6, 4, 29), 0.27, 6600, 3, fallen(stones, 3))


def sand_wall_low():
    """A bank that the sand has half swallowed: one hard roof bed sticks out over a worn foot."""
    masses = [(5.4, -2.0, 4.2, 10, 10.9, 0.1), (-1.8, -1.0, 3.4, -8, 9.2, -0.1), (-7.2, -1.6, 2.6, 16, 5.9, 0.22)]
    field = wall(masses, [(-9.8, 3.4), (-5, 7), (0, 9.4), (6, 10.4), (9.6, 7.5)], 3, 7, [(1.4, 0.06, 0, 10, 0.45, 1.8), (-4.8, -0.05, -1, 8, 0.35, 1.4)], much=0.9)
    stones = [((1.9, -3.4, 0.3), (2.3, 1.8, 1.5), (10, 12, 40)), ((3.9, -3.7, 0.1), (1.2, 1.0, 0.8), (0, 0, 10))]
    return sandstone(field, (-10.6, -4.6, SUNK), (10.6, 3, 14), 0.2, 3600, 7, fallen(stones, 7))


def sand_niche():
    """A shelter: the wind has dug out the soft beds below a thick roof. 9 wide, 9 high, 6 deep, its floor is the sand."""
    masses = [(6.6, -4.0, 3.9, 10, 17.4, 0.1), (-6.4, -3.6, 3.8, -12, 14.2, 0.16), (0.4, -4.1, 5.2, 2, 16.2, -0.07)]
    mouth = [(-4.9, -4), (-4.7, 2.4), (-4.1, 5.6), (-2.6, 8.0), (-0.2, 9.5), (2.4, 9.3), (4.0, 7.4), (4.6, 4.6), (4.3, 1.8), (4.6, -4)]

    def dig(d, p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        flat = g.outline(x[:, 0, :], z[:, 0, :], mouth)[:, None, :]
        hollow = smax(flat + np.clip(y + 4.5, 0, 9) * 0.17, y - 1.5 + np.clip(z - 4, 0, 9) * 0.28, 1.4)
        return smax(d, -scoured(hollow, p, 5, -0.45), 0.5)

    field = wall(masses, [(-9.8, 11), (-5, 15.2), (3, 17.4), (9.6, 15.4)], 4, 11, [(8.0, 0.05, 6, 18, 0.4, 2)], dig)
    stones = [((-6.6, -5.4, 0.4), (2.4, 1.9, 1.6), (10, 10, 20)), ((6.3, -5.6, 0.2), (1.5, 1.3, 1.0), (0, 14, 60))]
    return sandstone(field, (-10.6, -6.8, SUNK), (10.8, 4, 21.5), 0.25, 5600, 11, fallen(stones, 11), reach=5)


def sand_arch():
    """Free-standing: a stout windward leg with a shoulder, the span sweeps down to a thin lee leg."""
    over = [(14.6, -3), (14.0, 1.5), (13.0, 6), (13.4, 10), (11.8, 15.5), (11.2, 20), (7.6, 23.4), (3.2, 24.0), (-1.6, 22.2), (-6.0, 20.8), (-9.4, 17.4), (-11.2, 12), (-10.9, 6.5), (-11.6, 2.5), (-12.0, -3)]
    under = [(-7.2, -3), (-7.6, 3), (-7.3, 7.5), (-5.8, 11.8), (-2.8, 14.6), (0.6, 15.2), (3.6, 13.9), (5.8, 10.6), (6.7, 6), (6.3, 2), (6.9, -3)]

    def field(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        flat = g.outline(x[:, 0, :], z[:, 0, :], over + under)[:, None, :]
        half = np.interp(x, [-12, -6, 0, 6, 11, 15], [2.6, 2.3, 2.4, 3.3, 4.2, 3.6]) + np.interp(z, [-2, 1, 5, 24], [0.9, 0.5, 0, -0.3])
        thick = np.abs(y - 0.7 * np.sin(x * 0.2)) - half
        d = np.maximum(smax(flat, thick, 0.4), (flat + thick) * 0.7071 + 0.8 + 0.5 * noise(p, 6, 2))
        d = scoured(d, p, 17, 0.8)
        d = smax(d, -g.chip(p, (12.6, -3.0, 12), (0.75, -0.66, 0.1), (9, 12), 8), 0.7)
        d = smax(d, -g.chip(p, (2.0, -2.2, 22.6), (-0.1, -0.75, 0.66), (9, 7), -6), 0.6)
        d = split(d, p, 9.4, 0.05, 11, 24, 0.4, 1.8)
        return np.maximum(d, SUNK - z)

    stones = [((-4.4, -2.8, 0.4), (2.8, 2.1, 1.7), (12, 10, 30)), ((-2.0, -3.6, 0.1), (1.4, 1.2, 0.9), (0, 8, 0)), ((9.0, -6.0, 0.4), (2.5, 2.0, 1.7), (8, 16, 70))]
    return sandstone(field, (-15, -6.5, SUNK), (17, 6.5, 25.2), 0.28, 6400, 17, fallen(stones, 17), reach=5)


def prism(q, sides, r, worn):
    d = None
    for a, much in sides:
        e = q[..., 0] * math.cos(math.radians(a)) + q[..., 1] * math.sin(math.radians(a)) - r * much
        d = e if d is None else smax(d, e, worn)
    return d


def sand_tower():
    """A sail of rock: ground hollow on the windward side, a stepped back in the lee, one splinter still stands on top."""
    shape = [(6.0, -3), (4.9, 2), (3.3, 6.0), (3.7, 9.9), (2.2, 13), (2.6, 17), (0.5, 20.8), (0.7, 24.5), (-0.7, 27.4), (-1.3, 30.2), (-2.3, 34.2), (-3.9, 33.0), (-5.3, 29.9), (-5.9, 27.9), (-6.6, 26.6), (-6.3, 23.4), (-5.5, 21.6),
             (-7.6, 20.5), (-7.2, 17.4), (-4.7, 15.2), (-4.9, 12.4), (-6.6, 9.8), (-6.2, 4.6), (-5.6, 2), (-6.0, -3)]

    def field(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        bent = x + 2.8 * np.clip(z / 34, 0, 1) ** 2  # the whole sail gives way to the wind
        flat = g.outline(bent[:, 0, :], z[:, 0, :], shape)[:, None, :]
        thick = np.abs(y - 0.6 * np.sin(z * 0.17)) - np.interp(z, [-2, 2, 7, 14, 24, 31, 34], [4.3, 3.7, 2.9, 2.9, 2.2, 2.1, 1.5])
        d = np.maximum(smax(flat, thick, 0.4), (flat + thick) * 0.7071 + 0.9 + 0.5 * noise(p, 6, 5))
        d = d + (scoured(d, p, 23, 0.72) - d) * np.interp(z, [24, 31], [1, 0.4])  # the slim tip keeps its strength
        d = smax(d, -g.chip(p, (2.0, -2.2, 18), (0.62, -0.76, 0.14), (7, 14), 8), 0.3)
        d = smax(d, -g.chip(p, (-4.6, -2.0, 26), (-0.5, -0.84, 0.1), (6, 9), -12), 0.3)
        return np.maximum(d, SUNK - z)

    stones = [((-6.0, -3.6, 0.5), (3.0, 2.4, 2.0), (10, 20, 20)), ((-7.4, -1.2, 0.1), (1.6, 1.3, 1.0), (0, 10, 50)), ((2.6, -5.6, 0.2), (1.8, 1.5, 1.2), (14, 0, 0))]
    return sandstone(field, (-10, -7, SUNK), (8, 7, 36), 0.27, 5200, 23, fallen(stones, 23), reach=5)


# Basalt -----------------------------------------------------------------------------------------------------------


class Basalt:
    """Collects flat faces, each with its own points and colours."""

    def __init__(self, seed):
        self.rng, self.r = np.random.default_rng(seed), random.Random(seed)
        self.v, self.c, self.f = [], [], []

    def face(self, points, color):
        at = len(self.v)
        self.v += [tuple(p) for p in points]
        self.c += [tuple(x) for x in color] if isinstance(color[0], (tuple, list, np.ndarray)) else [tuple(color)] * len(points)
        self.f += [(at, at + i, at + i + 1) for i in range(1, len(points) - 1)]

    def drum(self, poly, low, top, planes=(), worn=0.11, matrix=None, tone=1.0, hidden=-9.0):
        """Closed block over a plan; `planes` ((normal), (point)) break pieces off. Worn edges are lighter."""
        bm = bmesh.new()
        poly = tidy(poly, 0.3)
        under, upper = [bm.verts.new((x, y, low)) for x, y in poly], [bm.verts.new((x, y, top)) for x, y in poly]
        bm.faces.new(under[::-1])
        bm.faces.new(upper)
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            bm.faces.new((under[i], under[j], upper[j], upper[i]))
        for normal, point in planes:
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=point, plane_no=normal, clear_outer=True)
            bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.06)
        bmesh.ops.dissolve_limit(bm, angle_limit=0.05, verts=bm.verts, edges=bm.edges)
        light = set()
        if worn:
            light = set(bmesh.ops.bevel(bm, geom=list(bm.edges), offset=worn, segments=1, affect="EDGES", clamp_overlap=True)["faces"])
        if matrix is not None:
            bm.transform(matrix)
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            if f.calc_area() < 1e-4 or (f.normal.z < -0.5 and max(v.co.z for v in f.verts) < hidden):
                continue
            own = tone * self.r.uniform(0.93, 1.07) * (1 + 0.16 * max(f.normal.z, 0))
            c = mix(BASALT, WORN, self.r.uniform(0.25, 0.85)) if f in light else BASALT
            self.face([v.co for v in f.verts], tuple(x * own for x in c))
        bm.free()

    def column(self, poly, low, top, size, lean=(0, 0), sand=None, rough=1.0, tall=(3.0, 6.5), flat_back=None, worn=0.11, tone=None):
        """A pile of drums. The crown is broken at a slant; `sand`: studs of sand on it, higher against the west."""
        r, middle = self.r, poly.mean(0)
        tone = tone or r.uniform(0.84, 1.14)
        cuts = [low]
        while cuts[-1] < top - tall[1]:
            cuts.append(min(cuts[-1] + r.uniform(*tall), top - 1.4))
        cuts.append(top)
        slant = (r.uniform(-0.3, 0.3) * rough, r.uniform(-0.38, 0.12) * rough, 1)
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            last = i == len(cuts) - 2
            grow = r.uniform(0.955, 0.99)
            at = middle + np.array(lean) * (a - low) + np.array([r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05)]) * size * 0.5
            own = at + (poly - middle) * grow
            if flat_back is not None:
                own[:, 1] = np.minimum(own[:, 1], flat_back)
            planes = []
            if last:
                planes.append((slant, (at[0], at[1], b - 0.35 * size * (abs(slant[0]) + abs(slant[1])))))
                if sand is None and r.random() < 0.5 * rough:  # a corner is gone
                    w = r.uniform(-2.6, -0.5)
                    n = (math.cos(w), math.sin(w), r.uniform(0.5, 0.9))
                    planes.append((n, (at[0] + n[0] * size * 0.22, at[1] + n[1] * size * 0.22, b - size * 0.25)))
            elif r.random() < 0.3 * rough:  # a splinter broke from the joint
                w = r.uniform(-2.8, -0.3)
                planes.append(((math.cos(w), math.sin(w), 0.9), (at[0] + math.cos(w) * size * 0.4, at[1] + math.sin(w) * size * 0.4, b - size * 0.1)))
            self.drum(own, a, b + (size if last else 0), planes, worn, None, tone * r.uniform(0.94, 1.06), SUNK + 0.6)
            if last and sand:
                n, o = slant, planes[0][1]
                level = lambda q: o[2] - (n[0] * (q[0] - o[0]) + n[1] * (q[1] - o[1]))
                ring = at + (poly - middle) * 0.93
                u = (ring[:, 0] - ring[:, 0].min()) / np.ptp(ring[:, 0])
                rim = [(q[0] + 0.12 * size * w, q[1], level(q) + 0.04 + sand * w ** 4) for q, w in zip(ring, u)]
                centre = (at[0], at[1], level(at) + 0.08 + sand * 0.3)
                for p, q in zip(rim, rim[1:] + rim[:1]):
                    self.face([p, q, centre], SAND)
                    self.face([(p[0], p[1], p[2] - sand - 0.3), (q[0], q[1], q[2] - sand - 0.3), q, p], mix(SAND, RUST, 0.12))

    def colony(self, cells, height, size, base=SUNK, back=None, low_limit=None, sand=0.32, **more):
        """Columns of one plan. Only as much of each is built as its neighbours leave open."""
        plan = [(s, poly, height(s)) for s, poly in cells]
        plan = [(s, poly, t) for s, poly, t in plan if t is not None]
        for s, poly, top in plan:
            near = [(o, t) for o, _, t in plan if 0 < np.linalg.norm(o - s) < size * 1.55]
            low = base if len(near) < 6 or back is not None and poly[:, 1].max() > back - 0.1 else max(base, min(t for _, t in near) - 1.8)
            if low_limit:
                low = max(low, low_limit(s))
            west = max([t for o, t in near if o[0] - s[0] > size * 0.4], default=-9)
            self.column(poly, low, top, size, sand=sand * self.r.uniform(0.7, 1.4) if sand and west > top + 1.0 and self.r.random() < 0.6 else None, flat_back=back, **more)

    def chunk(self, at, size, turn=None, worn=0.08, tone=None):
        """Piece of a column as it lies after the fall."""
        r = self.r
        corners = r.choice((5, 6, 6))
        poly = np.array([(math.cos(a) * size[0] / 2 * m, math.sin(a) * size[1] / 2 * m) for a, m in ((2 * math.pi * (i + r.uniform(-0.18, 0.18)) / corners, r.uniform(0.86, 1.08)) for i in range(corners))])
        planes = [((r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), 1), (0, 0, size[2] * 0.36)), ((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), -1), (0, 0, -size[2] * 0.42))]
        if r.random() < 0.7:
            w = r.uniform(0, math.tau)
            planes.append(((math.cos(w), math.sin(w), r.uniform(0.2, 0.9)), (math.cos(w) * size[0] * 0.24, math.sin(w) * size[1] * 0.24, size[2] * 0.15)))
        turn = turn or (r.uniform(-50, 50), r.uniform(-50, 50), r.uniform(0, 360))
        m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X")
        self.drum(poly, -size[2], size[2], planes, worn * min(size) if worn else 0, m, tone or r.uniform(0.85, 1.15))

    def lying(self, start, way, size, lengths, sink=0.0, tip=0.0):
        """A fallen column: its drums in a row, a little apart and turned. `way`: degrees on the ground."""
        r, a = self.r, math.radians(way)
        poly = np.array([(math.cos(t) * size / 2 * m, math.sin(t) * size / 2 * m) for t, m in ((math.tau * (i + r.uniform(-0.1, 0.1)) / 6, r.uniform(0.94, 1.06)) for i in range(6))])
        run, tone = 0.0, r.uniform(0.9, 1.1)
        for i, length in enumerate(lengths):
            m = Matrix.Translation((start[0] + math.cos(a) * run, start[1] + math.sin(a) * run, start[2] - sink * i)) @ Matrix.Rotation(a + r.uniform(-0.07, 0.07) * (i > 0), 4, "Z")
            m = m @ Matrix.Rotation(math.radians(90 + tip + r.uniform(-3, 3)), 4, "Y") @ Matrix.Rotation(r.uniform(-0.15, 0.15) * i, 4, "Z")
            planes = [((r.uniform(-0.35, 0.35), r.uniform(-0.35, 0.35), 1), (0, 0, length))] if i == len(lengths) - 1 else []
            self.drum(poly, 0, length + (size if planes else 0), planes, 0.1, m, tone)
            run += length + r.uniform(0.05, 0.35)

    def drift(self, at, long, tall, wide, rows=9, lines=8, steep=0.62):
        """Sand in the lee: two slopes meet in a crest that runs out to the east (-X). The rim dives below the ground."""
        r, grid = self.r, []
        for i in range(rows + 1):
            t = i / rows
            crest, half = tall * (1 - t) ** 1.25, wide * (1 - t) ** 0.7 + 0.5
            bend = 0.9 * math.sin(t * 2.6) * wide * 0.2
            grid.append([(at[0] - long * t, at[1] + bend + half * s, max(at[2] + crest * max(0, 1 - abs(s) ** 1.15) - 0.45 * abs(s) ** 3 - 0.35 * t ** 2, -1.0)) for s in np.linspace(-1, 1, lines + 1)])
        for a, b in zip(grid, grid[1:]):
            for i in range(lines):
                up = Vector(b[i]) - Vector(a[i])
                n = (Vector(a[i + 1]) - Vector(a[i])).cross(up).normalized()
                self.face([a[i], b[i], b[i + 1], a[i + 1]] if n.z < 0 else [a[i], a[i + 1], b[i + 1], b[i]], tuple(x * r.uniform(0.985, 1.015) for x in SAND))

    def object(self, name="Basalt"):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p) for p in self.v], [], self.f)
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        k._paint(ob, self.c)

        def dust(p, n):
            c = np.array([d.color[:3] for d in ob.data.color_attributes["Col"].data], np.float32)
            lee = np.clip(0.35 - n[:, 0] * 0.65, 0, 1)
            return blend(c, np.array(SAND), step(1.6, -0.3, p[:, 2]) * 0.4 * lee + step(0.8, 0.97, n[:, 2]) * 0.16 * lee)

        return g.paint(ob, dust)

    def done(self, **light):
        return g.dress(self.object(), 32, **{**LIGHT, "shade": 0.5, **light})


def tidy(poly, least):
    """Without the tiny sides that a cracked plan has."""
    out = [np.asarray(q, float) for q in poly]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(out, out[1:] + out[:1]))
    if area < 0:
        out.reverse()
    i = 0
    while i < len(out) and len(out) > 4:
        a, b = out[i], out[(i + 1) % len(out)]
        if np.linalg.norm(a - b) < least:
            out[i] = (a + b) / 2
            out.pop((i + 1) % len(out))
            i = 0
        else:
            i += 1
    return out


def basalt_columns():
    """A bundle that breaks down towards the lee: the highest columns stand west of the middle."""
    b = Basalt(5)

    def height(s):
        x, y = s
        if (x / 6.3) ** 2 + (y / 4.6) ** 2 > 1:
            return None
        far = math.hypot((x - 2.0) / 7.5, (y - 1.0) / 6.2)
        top = 18.3 * (1 - 0.95 * far ** 1.3) + b.r.uniform(-1.6, 1.0)
        return max(top * (b.r.choice((1, 1, 0.8, 0.55)) if far > 0.45 else 1), 2.2)

    b.colony(cracks(b.rng, 8, 7, 2.5, 0.2), height, 2.5)
    b.drift((-4.4, -0.2, 0.2), 6.0, 2.4, 3.6)
    for at, size in (((-3.2, -5.4, 0.3), (1.9, 1.7, 1.6)), ((3.4, -5.2, 0.2), (1.5, 1.3, 1.2)), ((4.9, -4.7, 0.0), (0.9, 0.8, 0.7))):
        b.chunk(at, size)
    return b.done(reach=5)


def basalt_broken():
    """Stumps of one bundle; its columns fell to the lee and came apart into drums."""
    b = Basalt(12)

    def height(s):
        x, y = s[0] - 2.8, s[1] - 1.0
        if (x / 3.3) ** 2 + (y / 2.9) ** 2 > 1:
            return None
        return max(1.1, 5.9 - 1.15 * math.hypot(x - 1.0, y - 0.6) + b.r.uniform(-1.3, 0.5))

    b.colony(cracks(b.rng, 8, 6, 2.2, 0.2), height, 2.2)
    b.lying((0.4, -1.3, 0.75), 196, 2.1, (2.4, 1.9, 1.6), 0.12)
    b.lying((-0.6, 1.7, 0.7), 168, 1.9, (2.9, 1.7), 0.2, 2)
    b.lying((1.2, -3.1, 1.9), 205, 1.8, (3.0,), 0, 21)
    for at, size in (((-5.4, 0.2, 0.3), (1.3, 1.2, 1.1)), ((3.6, -3.4, 0.3), (1.6, 1.4, 1.2)), ((-3.0, -3.9, 0.1), (1.0, 0.9, 0.8)), ((5.1, -2.6, 0.0), (0.8, 0.7, 0.6)), ((-0.9, -4.4, 0.0), (0.7, 0.6, 0.5))):
        b.chunk(at, size)
    b.drift((-3.4, 1.0, 0.0), 3.4, 1.0, 2.6, 6, 6)
    return b.done(reach=3)


def basalt_slab():
    """A piece of pavement, broken out whole and tipped up; you see the heads of its columns. Sand fills the lee below the raised edge."""
    b = Basalt(21)
    tilt = Matrix.Translation((0.5, 0.2, 1.9)) @ Matrix.Rotation(math.radians(9), 4, "X") @ Matrix.Rotation(math.radians(25), 4, "Y") @ Matrix.Rotation(math.radians(12), 4, "Z")
    for s, poly in cracks(b.rng, 6, 5, 1.9, 0.24):
        x, y = s
        if (x / 4.7) ** 2 + (y / 3.3) ** 2 > 1 + 0.16 * math.sin(3 * math.atan2(y, x)):
            continue
        own = s + (poly - s) * 0.985
        up, down = b.r.uniform(-0.14, 0.16), b.r.uniform(-0.35, 0.3)
        b.drum(own, -1.0 + down, 3, [((b.r.uniform(-0.09, 0.09), b.r.uniform(-0.09, 0.09), 1), (x, y, 0.85 + up))], 0.1, tilt, b.r.uniform(0.86, 1.14))
    b.drift((1.0, 0.0, 0.0), 8.0, 2.3, 3.2, 9, 8)
    for at, size in (((1.6, -3.9, 0.3), (1.5, 1.3, 1.2)), ((3.2, -3.5, 0.0), (0.9, 0.8, 0.6)), ((-0.6, -3.7, 0.1), (0.8, 0.7, 0.7))):
        b.chunk(at, size)
    return b.done(reach=3)


def basalt_wall():
    """Colonnade: a high western block, a bay where the front columns broke off half way, a lower end."""
    b = Basalt(33)

    def height(s):
        x, y = s
        if abs(x) > 12.6 or y < -3.6 or y > 4.4:
            return None
        deep = (y + 3.6) / 7.6
        top = np.interp(x, [-13, -9, -5.5, -4, 1, 4, 9, 13], [17, 21.5, 23.6, 22.6, 20, 21, 23.6, 22]) + b.r.uniform(-1.4, 0.6)
        front = np.interp(x, [-13, -10, -7, -3, 0, 2.6, 4, 9, 13], [0.5, 0.75, 0.95, 0.8, 0.3, 0.26, 0.85, 0.95, 0.55])  # share that still stands
        if deep < 0.3:
            return max(top * front * b.r.uniform(0.86, 1.1), 2.5)
        return top * (min(1, front * 1.5) if deep < 0.66 else 1)

    b.colony(cracks(b.rng, 14, 6, 2.7, 0.2), height, 2.7, back=4.0, sand=None)  # sand on the heads looked like pale plates stuck into the wall
    for at, size in (((0.6, -5.0, 0.6), (2.3, 2.0, 2.2)), ((2.9, -4.9, 0.3), (1.6, 1.5, 1.3)), ((-1.6, -5.2, 0.2), (1.3, 1.2, 1.0)), ((-9.8, -4.9, 0.3), (1.8, 1.6, 1.4)), ((1.5, -6.3, 0.0), (0.8, 0.7, 0.6))):
        b.chunk(at, size)
    b.drift((-5.6, -3.6, 0.0), 6.5, 2.0, 2.4, 7, 6)
    return b.done(reach=6)


def basalt_scree():
    """Fan below a wall: pieces of columns, the big ones rolled furthest, sand has filled the gaps in the lee."""
    b = Basalt(44)

    def slope(x, y):  # the wall stands at y = 4.5
        t = min(max((y + 5) / 9.5, 0), 1)
        return 2.0 * t ** 1.2 * max(1 - (abs(x - 0.6) / (7.4 - 2.6 * t)) ** 2.2, 0) - 0.3

    xs, ys = np.linspace(-7, 7, 12), np.linspace(-5, 4.5, 8)
    for y0, y1 in zip(ys, ys[1:]):
        for x0, x1 in zip(xs, xs[1:]):
            pts = [(x, y, slope(x, y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            shade = [mix(SAND, mix(BASALT, SAND, 0.3), min(max(0.35 + p[0] * 0.07 + 0.25 * math.sin(p[0] * 1.3 + p[1] * 0.9), 0), 0.85)) for p in pts]
            b.face(pts, shade)
    taken = []
    for size, middle, count in ((2.3, -2.6, 5), (1.5, -1.4, 10), (0.95, 0.8, 17), (0.6, 2.2, 16)):
        done = tries = 0
        while done < count and tries < 600:
            tries += 1
            x, y, much = b.r.gauss(0.6, 3.1), min(max(b.r.gauss(middle, 1.7), -4.9), 4.0), size * b.r.uniform(0.75, 1.25)
            if slope(x, y) < -0.22 or any(math.hypot(x - a, y - c) < (much + o) * 0.46 for a, c, o in taken):
                continue
            taken.append((x, y, much))
            b.chunk((x, y, slope(x, y) + much * 0.14), (much * 1.1, much, much * b.r.uniform(0.7, 1.3)), None, 0.07 if size > 0.9 else 0)
            done += 1
    return b.done(reach=2)


def wind_rock():
    """Hoodoo: a plate of columns has kept the soft stone below it from the rain; the blown sand gnaws at the lower third."""
    def field(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        q = np.stack([x - np.interp(z, [0, 7, 19], [0.9, 0.2, -0.9]), y - np.interp(z, [0, 7, 19], [0, 0.35, 0]), z], -1)
        r = np.interp(z, [-2, 0, 2, 4.4, 6.6, 9, 12, 15, 17.5, 20], [5.0, 4.5, 3.6, 2.6, 2.3, 2.7, 3.4, 3.8, 3.9, 4.3])
        d = prism(q, [(10, 1.0), (63, 0.92), (118, 1.0), (168, 1.06), (221, 0.94), (274, 0.96), (322, 1.0)], r, 0.25)
        d = scoured(smax(d, z - 19.6, 0.4), p, 29, 0.6, block=0.8)
        d = smax(d, -g.chip(p, (2.6, -2.6, 14), (0.62, -0.76, -0.1), (6, 8), 10), 0.2)
        d = smax(d, -g.chip(p, (-2.6, -2.2, 10.5), (-0.66, -0.7, -0.28), (7, 9), -14), 0.2)
        d = smax(d, -g.chip(p, (-0.8, 2.6, 13), (-0.2, 0.96, -0.15), (9, 9), 6), 0.2)
        d = split(d, p, -1.3, 0.05, 9, 19, 0.3, 1.2)
        return np.maximum(d, SUNK - z)

    stem = sandstone(field, (-6, -6, SUNK), (6.5, 6, 20), 0.21, 3600, 29, fallen([((-4.3, -3.4, 0.3), (1.9, 1.5, 1.2), (8, 14, 20))], 29), finish=False)
    b = Basalt(30)
    far = lambda s: math.hypot((s[0] + 1.0) / 5.9, s[1] / 4.9)
    cells = [(s, poly) for s, poly in cracks(b.rng, 8, 7, 2.1, 0.2) if far(s) < 1]
    for s, poly in cells:
        if sum(0 < np.linalg.norm(o - s) < 2.9 for o, _ in cells) < 3:
            continue  # a column that hangs on one side only would fall
        x, out = s[0] + 1.0, far(s)
        top = 24.0 - 1.7 * max(0, out - 0.25) - 0.22 * max(0, -x) + b.r.uniform(-0.9, 0.3)
        b.column(poly, 18.7 + b.r.uniform(-0.35, 0.55) + 1.1 * out ** 2, top, 2.1, tall=(3.2, 6), rough=0.8)
    b.chunk((3.6, -4.2, 0.5), (2.3, 2.0, 1.9))  # one head has already come down
    b.chunk((5.0, -3.2, 0.1), (1.0, 0.9, 0.8))
    b.drift((-3.0, 0.4, 0.1), 4.0, 1.5, 2.6, 6, 6)
    return g.dress(k.keep(stem + [b.object()]), 36, **LIGHT, reach=5)


# The Wind Ring ----------------------------------------------------------------------------------------------------

HUB = (0.0, 52.5)
# angle (0 = west, 90 = up, 180 = east), outer radius, inner radius, half depth
RING = [(-180, 36.0, 27.0, 5.2), (-162, 38.5, 27.5, 6.0), (-146, 37.0, 25.5, 7.4), (-128, 40.5, 26.5, 8.6), (-108, 44, 25.5, 10.0), (-90, 47, 27.0, 10.8), (-70, 47, 24.0, 11.2), (-52, 46.5, 23.0, 11.0), (-36, 46.0, 21.5, 10.2), (-20, 42.0, 23.5, 9.2),
        (-6, 43.0, 25.0, 8.4), (10, 40.5, 24.5, 7.8), (26, 43.5, 27.5, 7.2), (40, 41.5, 29.5, 6.6), (56, 44.5, 29.0, 6.2), (72, 42.0, 31.5, 5.6), (88, 43.6, 31.0, 5.2), (104, 40.5, 32.5, 4.6), (118, 40.5, 32.0, 3.9), (130, 37.8, 33.2, 3.0), (140, 37.9, 33.0, 2.8), (152, 39.0, 31.0, 3.8), (166, 37.5, 29.0, 4.6), (180, 36.0, 27.0, 5.2)]


def ring_at(turn):
    """The table, kinks slightly softened."""
    a = np.arange(-180, 180, 1.0)
    out = []
    for column in (1, 2, 3):
        v = np.interp(a, [r[0] for r in RING], [r[column] for r in RING])
        v = sum(np.roll(v, s) * w for s, w in zip(range(-4, 5), (1, 2, 3, 4, 5, 4, 3, 2, 1))) / 25
        out.append(np.interp(turn, np.append(a, 180), np.append(v, v[0])).astype(np.float32))
    return out


def ring_field(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    u, w = x - HUB[0], z - HUB[1]
    turn, far = np.degrees(np.arctan2(w, u)), np.hypot(u, w)
    outer, inner, half = ring_at(turn)
    flat = np.maximum(far - outer, inner - far)
    thick = np.abs(y - 1.6 * np.sin(np.radians(turn) * 1.0 + 0.8)) - half
    d = np.maximum(smax(flat, thick, 2.0), (flat + thick) * 0.7071 + np.minimum(1.9, half * 0.42))
    thin = np.clip((half - 2.6) / 3.5, 0.3, 1)  # the thin place must not tear
    gone = scoured(d, p, 51, 1.5, 0.4, 3.0, 1.0) - d
    lee = np.clip((-x - 20) / 16, 0, 1)
    d = d + gone * thin * np.where(gone < 0, 1 + 1.3 * lee, 1)  # hard beds run out into long lips to the east
    for bx, top, end, wide, lean in ((-25.2, 78, 47, 3.8, 0.08), (-19.0, 83, 60, 3.0, 0.12), (-10.5, 88, 74, 2.6, 0.18)):  # curtains left standing in the lee
        t = np.clip((z - end) / (top - end), 0, 1)
        blade = np.maximum(np.abs(x - bx + lean * (top - z)) - wide * t ** 0.7, np.abs(y - 0.8) - (0.8 + 1.6 * t))
        d = smin(d, np.maximum(blade, np.maximum(end - z, z - top)), 0.9)
    for at, a, long, wide in (((33.0, 57.5), 78, 6.2, 2.6), ((13.5, 90.5), -18, 3.4, 1.5), ((-18.5, 24.5), -28, 3.6, 1.5)):  # windows
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        m, n = (x - at[0]) * c + (z - at[1]) * s, (z - at[1]) * c - (x - at[0]) * s
        flare = np.abs(y) * 0.13
        hole = (np.sqrt((m / (long + flare)) ** 2 + ((n + 0.05 * m * m / long) / (wide + flare)) ** 2) - 1) * wide
        d = smax(d, -hole, 0.9)
    for values in (((38, -7, 40), (0.72, -0.68, 0.1), (26, 24), 12), ((24, -6.5, 76), (0.45, -0.85, 0.28), (24, 15), -32), ((-33, -6, 30), (-0.6, -0.78, 0.15), (22, 20), -10), ((38, 7, 62), (0.7, 0.7, 0.1), (26, 22), 0), ((-28, 5, 74), (-0.6, 0.75, 0.25), (18, 10), 30)):
        d = smax(d, -g.chip(p, *values), 0.9)
    return np.maximum(d, 4.0 + 7.0 * step(15, 18, np.abs(x)) - z)  # nothing hangs down beside the foot


def wind_ring():
    """Thick and low in the west, worn through almost at the upper east. It grows out of the last stump of a basalt plug."""
    stone = sandstone(ring_field, (-46, -14, 4), (50, 14, 99), 0.56, 21000, 51, finish=False, relax=2, drop=lambda c: c[:, 2] < 4.4)
    b = Basalt(52)

    def height(s):
        x, y = s
        far = math.hypot(x / 25, y / 22)
        if far > 1 + 0.08 * math.sin(3 * math.atan2(y, x) + 1):
            return None
        below = HUB[1] - math.sqrt(46.5 ** 2 - min(abs(x), 40) ** 2)  # underside of the ring
        if abs(y) < 7.5 and abs(x) < 11:
            return below + 1
        top = min((25 + 0.35 * x) * (1 - 0.8 * far ** 1.8) * b.r.uniform(0.68, 1.12), 15.5 + b.r.uniform(-2, 2))
        return max(top * b.r.choice((1, 1, 0.7, 0.5)) if far > 0.7 else top, 2.5)

    b.colony(cracks(b.rng, 29, 26, 4.4, 0.22), height, 4.4, base=-2.0, sand=0.7, tall=(5, 10), worn=0.2)
    for at, size in (((9, -23.5, 1.2), (4.6, 4.0, 4.4)), ((14.5, -22, 0.5), (2.6, 2.3, 2.2)), ((-13, -22.5, 0.8), (3.6, 3.2, 3.0)), ((21, 15.5, 0.8), (3.4, 3.0, 3.0))):
        b.chunk(at, size)
    b.drift((-17.5, 0.0, 0.0), 14, 6.0, 12, 9, 9)
    return g.dress(k.keep(stone + [b.object()]), 38, **LIGHT, reach=12)


def parts_of(path, name, cuts):
    """One finished model into several files that share origin, points and normals along their seams."""
    data = json.loads(path.read_text())
    path.unlink()
    faces, v = np.array(data["f"]), np.array(data["v"])
    level = np.digitize(v[faces[:, :3], 1].mean(1), cuts[1])
    for i, part in enumerate(cuts[0]):
        own = faces[level == i]
        used, row = np.unique(own[:, :3], return_inverse=True)
        normals, turn = np.unique(own[:, 3:], return_inverse=True)
        new = np.hstack([row.reshape(-1, 3), turn.reshape(-1, 3)])
        out = {"name": part, "v": [data["v"][j] for j in used], "c": [data["c"][j] for j in used], "n": [data["n"][j] for j in normals], "f": new.tolist(), "info": data["info"]}
        (path.parent / f"{part}.json").write_text(json.dumps(out, separators=(",", ":")))
        print("PART", part, "triangles", len(own))


# Pictures ---------------------------------------------------------------------------------------------------------


def stage():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in type(scene.render).bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    world = scene.world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.3, 0.02, (1, 0.94, 0.84)
    sun.rotation_euler = (math.radians(50), 0, math.radians(42))
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.lens, camera.data.clip_end = 42, 3000
    for ob in (sun, camera):
        scene.collection.objects.link(ob)
    scene.camera = camera
    bpy.ops.mesh.primitive_plane_add(size=4000)
    bpy.context.object.data.materials.append(g.material("Sand", color=SAND))
    return scene, world, sun, camera, bpy.context.object


def look(ob, name, folder, clay):
    """_0 from the west corner, _1 from the east corner, both at a player's height, _2 black outline from the front, _3 from above."""
    scene, world, sun, camera, floor = stage()
    p = g.places(ob)
    low, high = p.min(0), p.max(0)
    low[2] = 0
    middle, reach = Vector((low + high) / 2), float(np.linalg.norm(high - low))
    figure = g.dummy((float(low[0]) - 2.4, float(low[1] + high[1]) / 2, 0))
    for part in figure:
        part.data.materials.append(g.material("Dummy", color=(0.72, 0.74, 0.78)))
    bright = world.node_tree.nodes["Background"]
    for i, way in enumerate(((0.75, -1, 0), (-0.85, -1, 0), (0, -1, 0), (-0.7, -0.9, 0.8))):
        ob.data.materials.clear()
        ob.data.materials.append(g.material("Ink", color=(0.001, 0.001, 0.001)) if i == 2 else g.material("Paint", clay=clay))
        bright.inputs[0].default_value, bright.inputs[1].default_value = ((1, 1, 1, 1), 1.0) if i == 2 else ((0.55, 0.62, 0.72, 1), 0.65)
        floor.hide_render, sun.hide_render = i == 2, i == 2
        away = Vector(way).normalized() * (400 if i == 2 and reach > 90 else reach * 1.3 + 2)
        camera.location = middle + away
        if i < 3:
            camera.location.z = 5.5
        camera.data.lens = 42 if away.length < 399 else 105
        scene.render.resolution_x = scene.render.resolution_y = 560
        camera.rotation_euler = (middle - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(folder / "pictures" / f"{name}_{i}.png")
        bpy.ops.render.render(write_still=True)


def sheet(folder, names, views=(0, 1, 2)):
    """All pictures in rows of two models."""
    def load(path):
        image = bpy.data.images.load(str(path))
        out = np.empty(len(image.pixels), np.float32)
        image.pixels.foreach_get(out)
        return out.reshape(image.size[1], image.size[0], 4)
    tiles = [np.concatenate([load(folder / "pictures" / f"{n}_{i}.png") for i in views], 1) for n in names]
    tiles += [np.ones_like(tiles[0])] * (-len(tiles) % 2)
    whole = np.concatenate([np.concatenate(tiles[i : i + 2], 1) for i in range(0, len(tiles), 2)][::-1], 0)
    image = bpy.data.images.new("Sheet", whole.shape[1], whole.shape[0])
    image.pixels.foreach_set(whole.ravel())
    image.filepath_raw, image.file_format = str(folder / "sheet.jpg"), "JPEG"
    image.save()


MODELS = {f.__name__: f for f in (basalt_columns, basalt_broken, basalt_slab, basalt_wall, basalt_scree, wind_rock, sand_wall, sand_wall_low, sand_niche, sand_arch, sand_tower, wind_ring)}

if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    clay = "--clay" in arguments
    arguments = [a for a in arguments if a != "--clay"]
    folder = Path(arguments[0])
    (folder / "pictures").mkdir(parents=True, exist_ok=True)
    for name in arguments[1:] or MODELS:
        k.reset()
        ob = MODELS[name]()
        ob.name = name
        k.export(ob, folder / f"{name}.json", {"material": "Rock"})
        if name == "wind_ring":
            parts_of(folder / f"{name}.json", name, (("wind_ring_low", "wind_ring_mid", "wind_ring_high"), (30.0, 62.0)))
        look(ob, name, folder, clay)
    have = [n for n in MODELS if (folder / "pictures" / f"{n}_0.png").exists()]
    k.reset()
    sheet(folder, have)
