"""blender -b --factory-startup --python tools/model/sinter2.py -- OUT_DIR GROUND.txt [--dry] [--shots=a,b] [--boxes] [--far] [--sink=0.5]

The large sinter stair on the spring plateau (replaces sinter_terrace of sinter.py; patches, rim rocks, road and scenery stay there).
Lime came out of a crack on the plateau and ran down the bank into the spring pond: eight basins on seven levels, one clearly the largest,
thick lips that hang over, drip noses, rust where water runs. Made for ONE place, origin as before: (227, 95.9, -265).

Blender (x, y, z) arrives in Roblox as (-x, z, y). Lists below are in Roblox studs from the origin (x, z).
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path += [str(Path(__file__).parent), str(Path(__file__).resolve().parents[1])]
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

import geology as geo
import kit as k
import sinter as s
from outpost import make

mix, rgb, TAU, V, UP, step, noise, blend, flat = k.mix, k.rgb, math.tau, Vector, Vector((0, 0, 1)), geo.step, geo.noise, geo.blend, s.flat
CREAM, BONE, OCHRE, RUST, BROWN = rgb(204, 195, 175), rgb(172, 161, 139), rgb(155, 122, 80), rgb(122, 74, 46), rgb(80, 62, 48)
ALGAE, SLATE = rgb(88, 88, 56), rgb(108, 102, 92)
DEEP, MIDDLE, SHALLOW = rgb(16, 52, 60), rgb(44, 88, 92), rgb(126, 128, 104)
POND = 91.4 - s.ORIGIN[1]
SUNK = 0.14  # the water of a pool stands that much below its `lip`: the stone closes the basin all the way round
PARTY = (222.0, -252.0)  # a scene of the villagers, 5.4 studs round this point stay free

# x, z, half length, half width, direction of the length (degrees, 0 = x), lip, depth, slope of the flank outside, share of iron
POOLS = [(4.4, 1.5, 3.6, 2.4, 75, 2.0, 0.8, 0.45, 0.15),
         (-1.3, -0.6, 5.4, 3.6, 70, 1.25, 0.9, 0.6, 0.05),
         (1.7, 6.3, 3.3, 2.1, 20, 1.0, 0.6, 0.55, 0.6),
         (-6.3, 4.5, 4.3, 2.7, 118, 0.3, 0.7, 1.2, 0.3),
         (-6.9, -5.8, 4.7, 3.7, 78, -0.1, 0.8, 1.0, 0.45),
         (-9.6, 1.3, 5.0, 3.6, 95, -1.3, 0.7, 1.3, 0.2),
         (-11.0, -8.3, 4.5, 3.5, 62, -1.9, 0.6, 1.1, 0.8),
         (-12.6, -2.6, 5.6, 3.7, 85, -3.0, 0.6, 1.4, 0.5)]
# from, direction (degrees in x/z), width along the lip, level it falls to (pool number, "pond" or "land")
SPILLS = [(0, 185, 2.6, 1), (0, 128, 1.0, 2), (1, 160, 2.3, 3), (1, 222, 3.0, 4), (1, 192, 1.0, 5), (2, 165, 1.2, 3), (3, 190, 2.4, 5), (4, 196, 2.0, 6), (4, 168, 1.1, 7),
          (5, 215, 1.9, 7), (5, 150, 1.5, "pond"), (6, 150, 1.5, 7), (6, 205, 2.3, "pond"), (7, 175, 2.6, "pond"), (7, 215, 1.2, "pond")]
RIDGE = [(7.9, -1.9), (9.0, 0.6), (8.9, 3.6), (7.7, 6.3), (7.0, 8.4)]  # the crack the lime came from
HIGH = (0.4, 1.3, 2.0, 1.0, 0.2)
FIELDS = [(8.0, 10.2, 2.2, 1.0), (11.9, 3.4, 1.5, 0.9), (2.2, -6.2, 1.9, 0.85), (-4.2, -10.6, 1.8, 0.95)]  # x, z, radius, size of a plate
CONES = [(-3.6, 7.0, 1.5, 1.15, 0.3), (-8.9, -12.4, 1.3, 0.0, 0.26)]  # x, z, radius, top, mouth


# ---------------------------------------------------------------- the form

def warp(x, y):
    p = flat(x, y)
    return -x + 1.15 * noise(p, 3.3, 61) + 0.42 * noise(p, 1.3, 62), y + 1.15 * noise(p, 3.3, 63) + 0.42 * noise(p, 1.3, 64)


def beside(i, x, y):
    """Studs outside the lip of a pool, below 0 inside. Scalloped like grown lime."""
    px, pz, a, b, way = POOLS[i][:5]
    wx, wz = warp(np.asarray(x, np.float32), np.asarray(y, np.float32))
    c, n = math.cos(math.radians(way)), math.sin(math.radians(way))
    u, v = (wx - px) * c + (wz - pz) * n, -(wx - px) * n + (wz - pz) * c
    near = np.sqrt((u / a) ** 2 + (v / b) ** 2) + 1e-6
    far = near * (near - 1) / (np.sqrt((u / a**2) ** 2 + (v / b**2) ** 2) + 1e-6)
    turn = np.arctan2(v / b, u / a)
    far = np.maximum(far, -b) + (0.2 - 0.36 * np.abs(np.sin(turn * (0.9 * a) + i + 0.8 * np.sin(2 * turn + i))) + 0.3 * np.sin(2 * turn + 2.3 * i) + 0.22 * np.sin(3 * turn + 1.7 * i)) * step(-1.4, 0.0, far)
    bank = (s.under(x, y) + 0.35 - POOLS[i][5]) / 0.35  # a pool ends where the hill is higher than its water
    return geo.smax(far, np.clip(bank, -4, 4).astype(np.float32), 0.5)


def reach(i, angle, gap, middle=None):
    """Point (Blender) on the ray from the middle of pool i where `beside` is gap."""
    cx, cy = -POOLS[i][0], POOLS[i][1]
    t = np.arange(0.2, 11, 0.04)
    x, y = cx - math.cos(angle) * t, cy + math.sin(angle) * t
    hit = np.nonzero(beside(i, x, y) >= gap)[0]
    j = hit[0] if len(hit) else -1
    return float(x[j]), float(y[j])


GAPS = []  # per spill: points along the lip


def gaps():
    if not GAPS:
        for i, way, wide, _ in SPILLS:
            a, far = math.radians(way), 1.0
            x, y = reach(i, a, 0)
            far = math.hypot(x + POOLS[i][0], y - POOLS[i][1])
            GAPS.append([reach(i, a + q * wide / far, 0) for q in (-0.5, -0.25, 0, 0.25, 0.5)])
    return GAPS


def runs(i, x, y):
    """1 where water leaves pool i."""
    out = np.zeros(np.shape(x), np.float32)
    for (one, _, wide, _), points in zip(SPILLS, gaps()):
        if one == i:
            far = np.min([np.hypot(x - a, y - b) for a, b in points], 0)
            out = np.maximum(out, step(wide * 0.16 + 0.42, wide * 0.16 + 0.12, far))
    return out


def solid(x, y):
    """Studs from the nearest pool."""
    return np.min([beside(i, x, y) for i in range(len(POOLS))], 0)


def line_gap(x, y, line):
    """Distance from a line (Roblox x, z) and how far along it (0 .. number of pieces)."""
    best, along = np.full(np.shape(x), 1e9, np.float32), np.zeros(np.shape(x), np.float32)
    for j, ((ax, az), (bx, bz)) in enumerate(zip(line, line[1:])):
        ex, ez = bx - ax, bz - az
        t = np.clip(((-x - ax) * ex + (y - az) * ez) / (ex * ex + ez * ez), 0, 1)
        far = np.hypot(-x - ax - t * ex, y - az - t * ez)
        along = np.where(far < best, j + t, along)
        best = np.minimum(best, far)
    return best, along


def apron(x, y):
    """Studs inside the ragged border of the lime, below 0 outside. Keeps off the road, the launcher, the seller."""
    x, y = np.asarray(x, np.float32), np.asarray(y, np.float32)
    p = flat(x, y)
    wobble = 1.9 * noise(p, 4.2, 3) + 1.3 * noise(p, 1.9, 5) + 0.5 * noise(p, 0.8, 8)
    far = np.minimum(solid(x, y), line_gap(x, y, RIDGE)[0] - 1.6)
    for cx, cz, r, _, _ in CONES:
        far = np.minimum(far, np.hypot(x + cx, y - cz) - r)
    out = 2.9 + wobble - far
    wx, wz = s.ORIGIN[0] - x, s.ORIGIN[2] + y
    out = np.minimum(out, np.hypot(wx - PARTY[0], wz - PARTY[1]) - 5.0 + 0.2 * wobble)
    out = np.minimum(out, np.hypot(wx - s.SELLER[0], wz - s.SELLER[1]) - 3.2 + 0.3 * wobble)
    return np.minimum(np.minimum(out, s.road_gap(wx, wz) - 4.9 + 0.35 * wobble), np.hypot(wx - s.LAUNCH[0], wz - s.LAUNCH[1]) - 10.0 + 0.2 * wobble)


CRACKS = []


def cracks():
    """Breaks that run from the border into the crust, each with a fork."""
    rng = random.Random(4)
    for _ in range(6000):
        if len(CRACKS) >= 13:
            break
        x, y = rng.uniform(-13, 17), rng.uniform(-16, 13)
        here = float(apron(np.array([x]), np.array([y]))[0])
        if not -0.2 < here < 0.3 or s.under(x, y) < -3.5 or any(math.hypot(x - c[0][0], y - c[0][1]) < 2.6 for c in CRACKS):
            continue
        e = 0.3
        gx, gy = (float((apron(np.array([x + a]), np.array([y + b])) - apron(np.array([x - a]), np.array([y - b])))[0]) for a, b in ((e, 0), (0, e)))
        way = math.atan2(gy, gx)
        line = [(x - math.cos(way) * 0.9, y - math.sin(way) * 0.9)]
        for j in range(4):
            way += rng.uniform(-0.55, 0.55)
            line.append((line[-1][0] + math.cos(way) * 0.85, line[-1][1] + math.sin(way) * 0.85))
        CRACKS.append(line)
        turn = way + rng.choice((-1, 1)) * 1.0
        m = line[2]
        CRACKS.append([m, (m[0] + math.cos(turn) * 1.0, m[1] + math.sin(turn) * 1.0), (m[0] + math.cos(turn + 0.4) * 1.8, m[1] + math.sin(turn + 0.4) * 1.8)])
    return CRACKS


def crack_gap(x, y):
    return np.min([line_gap(x, y, [(-a, b) for a, b in line])[0] for line in CRACKS or cracks()], 0)


def crust(x, y):
    """Upper side of the lime on the ground: a thin skin that slides under the soil at a shallow angle and only deep down ends."""
    inside, p, ground = apron(x, y), flat(x, y), s.under(x, y)
    top = 0.3 * step(0.0, 2.6, inside) + 0.05 * np.clip(inside, 0, 3) - 0.2 * np.clip(-inside, 0, 2.2) + 0.05 * noise(p, 1.1, 12) + 0.04 * noise(p, 0.5, 13)
    ripple = np.abs(np.sin(inside * 1.9 + 1.7 * noise(p, 2.4, 14)))
    top = top + 0.13 * np.exp(-((ripple / 0.3) ** 2)) * step(1.0, 2.2, inside)
    top = top - 0.3 * step(0.24, 0.08, crack_gap(x, y)) * step(-1.0, 0.1, inside)
    top = ground + top - 2.9 * step(-2.0, -3.7, inside)
    hold = step(-0.3, 0.9, inside)  # flanks of flowstone that lean against the pools
    for i, pool in enumerate(POOLS):
        far = np.clip(beside(i, x, y), 0, 9)
        lean = pool[5] - (0.3 if i < 3 else 0.5) - pool[7] * (far + 0.5 * np.abs(np.sin(2.0 * (x - 0.6 * y) + 1.9 * noise(p, 1.5, 150))) * step(0.2, 0.9, far))
        high = 0.45 if i < 3 else 0.85
        small = lean / high + 0.7 * noise(p, 1.9, 30 + i)
        lean = (np.floor(small) + step(0.45, 0.95, small % 1) - 0.7 * noise(p, 1.9, 30 + i)) * high
        top = np.where(far < 4.5, np.maximum(top, np.minimum(lean, ground + 6) * hold + top * (1 - hold)), top)
    return top


def field(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    fx, fy = x[:, :, 0], y[:, :, 0]
    q2 = flat(fx, fy)
    land, d = (z - crust(fx, fy)[:, :, None]) * 0.7, None
    for i, (px, pz, a, b, way, top, deep, _, _) in enumerate(POOLS):
        far2 = beside(i, fx, fy)
        far, lip = far2[:, :, None], top - 0.24 - 0.1 * runs(i, fx, fy)[:, :, None]  # the lip itself is laid on top of this, see `lips`
        below = np.clip(top + 0.3 - z, 0, 9)
        folds = np.abs(np.sin(2.3 * (fx + 0.7 * fy) + 2.2 * noise(q2, 1.3, 50 + i)))[:, :, None]
        wall = far + 0.1 - 0.3 * np.clip(below - 0.9, 0, 9) + (0.26 * folds - 0.13) * step(0.6, 1.2, below) + 0.12 * noise(p * np.array([1, 1, 0.5], np.float32), 0.9, 20 + i)
        body = geo.smax(wall * 0.85, z - lip, 0.1)
        floor = np.maximum(top - 0.1 - deep * np.clip(-far / (b * 0.6), 0.1, 1) ** 0.6, s.under(fx, fy)[:, :, None] + 0.45)
        hollow = np.maximum(far + 0.85 + 0.15 * noise(q2, 0.9, 40 + i)[:, :, None], floor - z)
        land = np.maximum(land, -hollow)
        part = geo.smax(body, -hollow, 0.12)
        d = part if d is None else np.minimum(d, part)
    d = np.minimum(d, land)
    return d


def worth(q):
    """Where the eye needs the points."""
    x, y, z = q[:, 0], q[:, 1], q[:, 2]
    seen = z > s.under(x, y) - 0.8
    out = 0.3 * np.exp(-((apron(x, y) / 1.1) ** 2)) * seen
    out = np.maximum(out, 0.6 * step(0.4, 0.15, crack_gap(x, y)) * (apron(x, y) > -0.5) * (z < s.under(x, y) + 1))
    for i, pool in enumerate(POOLS):
        far, top = beside(i, x, y), pool[5]
        out = np.maximum(out, 0.5 * (far > 0.0) * (far < 1.4) * (z < top - 0.3) * (z > top - 2.2) * seen)
    out = np.maximum(out, 0.45 * (s.under(x, y) < -1.0) * (solid(x, y) > 0.1) * (apron(x, y) > 0.4) * (z > POND - 0.3))
    far, t = line_gap(x, y, RIDGE)
    out = out * np.where((far < 1.3) & (t > 0.1) & (t < 3.9), 0.1, 1.0)  # below the ridge
    for cx, cz, r, high, mouth in CONES:
        out = np.maximum(out, 0.9 * (np.hypot(x + cx, y - cz) < mouth * 2.8) * (z > high - 1.0))
    return out * seen


# ---------------------------------------------------------------- colour

def colours(ob):
    worn = geo.edges_of(ob)

    def fn(q, n):
        x, y, z = q[:, 0], q[:, 1], q[:, 2]
        inside, over = apron(x, y), z - s.under(x, y)
        long = q * np.array([1, 1, 0.1], np.float32)
        run, run2, wide = noise(long, 0.55, 4), noise(long, 0.9, 19), noise(q, 2.8, 31)
        out = np.tile(np.array(BONE, np.float32), (len(q), 1))
        out = blend(out, np.array(CREAM), np.clip(0.25 + run * 1.1 + 0.4 * wide, 0, 0.85))
        upright = step(0.8, 0.4, n[:, 2])
        out = blend(out, np.array(OCHRE), np.clip(run2 * 1.6 + 0.1 + 0.6 * wide, 0, 0.85) * upright)
        out = blend(out, np.array(RUST), np.clip(noise(long, 0.55, 29) * 2.2 - 0.35 + 0.4 * wide, 0, 0.8) * upright)
        out = blend(out, np.array(BROWN), np.clip(noise(long, 0.6, 39) * 2.0 - 0.55, 0, 0.8) * upright)
        level, far = 1 - upright, inside + 1.2 * noise(q, 1.6, 40)
        low = step(1.3, 0.7, over)
        out = blend(out, np.array(OCHRE), np.clip(0.3 + 0.9 * noise(q, 1.9, 44), 0, 0.6) * level * low)
        out = blend(out, np.array(mix(OCHRE, SLATE, 0.5)), step(3.6, 2.0, far) * 0.75 * low)
        out = blend(out, np.array(mix(BROWN, SLATE, 0.6)), step(2.2, 1.0, far) * np.clip(0.6 + 0.6 * noise(q, 0.9, 45), 0, 0.9) * low)
        out = blend(out, np.array(SLATE) * (0.95 + 0.14 * noise(q, 0.7, 41)[:, None]), step(1.3, 0.3, far) * low)
        out = blend(out, np.array(BROWN) * 0.7, step(0.35, 0.05, crack_gap(x, y)) * step(-0.6, 0.3, inside) * (over < 0.9) * 0.8)
        for i, (_, _, a, b, _, top, deep, _, iron) in enumerate(POOLS):
            gap = beside(i, x, y)
            lip = step(top - 0.3, top - 0.05, z) * step(0.75, 0.3, gap) * step(-0.9, -0.5, gap) * (z < top + 0.6)
            out = blend(out, np.array(CREAM) * 1.03, lip * np.clip(0.45 + 1.0 * noise(q, 1.3, 2), 0, 0.85))
            out = blend(out, np.array(mix(OCHRE, RUST, iron)), lip * np.clip(0.2 + 0.5 * iron + 0.9 * noise(q, 0.8, 90), 0, 0.75))
            bowl = step(-0.2, -0.45, gap) * (z < top) * (z > top - deep - 0.6)
            tone = blend(np.array(mix(mix(OCHRE, BONE, 0.4), ALGAE, iron * 0.7)), np.array(mix(DEEP, BONE, 0.2)), step(-0.5, -b * 0.6, gap))
            out = np.where(bowl[:, None] > 0.02, blend(out, tone, bowl * 0.95), out)
        for number, (i, _, wide_, to) in enumerate(SPILLS):  # below a run-over the wall is wet and dark, rusty at both sides
            turn = turn_of(number, x, y)
            floor = POOLS[to][5] - 0.3 if isinstance(to, int) else POND - 0.8
            gap = beside(i, x, y)
            here = (gap > -0.3) * (gap < 3.0) * (z < POOLS[i][5] + 0.3) * (z > floor)
            side = np.abs(turn) + 0.5 * run
            out = blend(out, np.array(RUST), here * step(wide_ * 0.5 + 1.2, wide_ * 0.5 + 0.2, side) * 0.7)
            out = blend(out, np.array(mix(ALGAE, BROWN, 0.45)), here * step(wide_ * 0.5 + 0.4, wide_ * 0.5 - 0.2, side) * np.clip(0.6 + run2, 0.2, 0.9))
        out = blend(out, np.array(mix(ALGAE, BROWN, 0.6)), step(POND + 0.55, POND + 0.05, z + 0.2 * wide) * 0.85)  # the water line of the pond
        far, t = line_gap(x, y, RIDGE)
        out = blend(out, np.array(mix(OCHRE, RUST, 0.5)), step(3.2, 1.4, far + 1.4 * run) * (over > 0.1) * np.clip(0.3 + 1.1 * run2, 0, 0.6))
        out = blend(out, out * 0.5, np.clip(-worn * 1.8, 0, 1) * 0.7)
        return blend(out, np.minimum(out * 1.12, 1), np.clip(worn * 1.6, 0, 1) * 0.45)

    return geo.paint(ob, fn)


# ---------------------------------------------------------------- water

def ring_of(f, x0, y0, cell, start):
    """The line f = 0 round the region below 0 that holds `start`: marching triangles on a grid."""
    links = {}
    n, m = f.shape
    low = f < 0
    for i, j in zip(*np.nonzero((low[:-1, :-1] | low[1:, :-1] | low[:-1, 1:] | low[1:, 1:]) & ~(low[:-1, :-1] & low[1:, :-1] & low[:-1, 1:] & low[1:, 1:]))):
        for tri in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
            cross = [tuple(sorted((tri[q], tri[(q + 1) % 3]))) for q in range(3) if low[tri[q]] != low[tri[(q + 1) % 3]]]
            if len(cross) == 2:
                links.setdefault(cross[0], []).append(cross[1])
                links.setdefault(cross[1], []).append(cross[0])
    rings, left = [], set(links)
    while left:
        first = here = left.pop()
        ring = [first]
        while True:
            on = [q for q in links[here] if q in left]
            if not on:
                break
            here = on[0]
            left.discard(here)
            ring.append(here)
        if len(ring) > 8:
            out = []
            for a, b in ring:
                t = f[a] / (f[a] - f[b])
                out.append((x0 + (a[0] + (b[0] - a[0]) * t) * cell, y0 + (a[1] + (b[1] - a[1]) * t) * cell))
            rings.append(out)
    return max((r for r in rings if within(start, r)), key=len, default=max(rings, key=len))


def within(p, ring):
    odd = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if (ay > p[1]) != (by > p[1]) and p[0] < (bx - ax) * (p[1] - ay) / (by - ay) + ax:
            odd = not odd
    return odd


def thin_out(line, much):
    """Douglas and Peucker."""
    if len(line) < 3:
        return line
    (ax, ay), (bx, by) = line[0], line[-1]
    long = math.hypot(bx - ax, by - ay) or 1e-9
    far = [abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / long for x, y in line]
    j = max(range(len(line)), key=far.__getitem__)
    return [line[0], line[-1]] if far[j] < much else thin_out(line[:j + 1], much)[:-1] + thin_out(line[j:], much)


def over(tree, x, y, top=9.0):
    hit = tree.ray_cast(V((x, y, top)), -UP, 40)[0]
    return hit.z if hit else -99.0


def pool_sheet(tree, i):
    """Still water that ends inside the stone: nowhere further out than the crest of the lip, and below it."""
    px, pz, a, b, _, top, deep, _, iron = POOLS[i]
    top -= SUNK
    cell, half = 0.16, a + 1.4
    axis = np.arange(-half, half, cell)
    gx, gy = np.meshgrid(-px + axis, pz + axis, indexing="ij")
    gap = beside(i, gx, gy)
    buried = np.min([beside(j, gx, gy) for j in range(len(POOLS)) if POOLS[j][5] > top + SUNK] or [gx * 0 + 9], 0) < -0.25  # below a higher pool
    rock = np.array([[9.0 if near > 0.5 or under_ else over(tree, x, y, top + 0.6) for x, y, near, under_ in zip(*row)] for row in zip(gx, gy, gap, buried)])
    f = np.maximum(rock - top - 0.03, (gap + 0.1) * 1.5)  # the crest lies at -0.08
    f[0], f[-1], f[:, 0], f[:, -1] = 1, 1, 1, 1
    start = np.unravel_index(np.argmin(gap + (rock > top - 0.2) * 9), gap.shape)
    ring = ring_of(f, gx[0, 0], gy[0, 0], cell, (gx[start], gy[start]))
    far = max(range(len(ring)), key=lambda j: math.dist(ring[0], ring[j]))
    ring = thin_out(ring[:far + 1], 0.1)[:-1] + thin_out(ring[far:] + ring[:1], 0.1)[:-1]
    points, shore = [V(q) for q in ring], []
    dist = lambda x, y: min(math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)) for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1])
                            for t in (min(max(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / (math.dist((ax, ay), (bx, by)) ** 2 + 1e-9), 0), 1),))
    for u in np.arange(-half, half, 1.5):
        for j, v in enumerate(np.arange(-half, half, 1.3)):
            x, y = -px + u + 0.75 * (j % 2), pz + v
            if within((x, y), ring) and dist(x, y) > 0.5:
                points.append(V((x, y)))
    n = len(ring)
    verts, _, faces, *_ = delaunay_2d_cdt(points, [(q, (q + 1) % n) for q in range(n)], [list(range(n))], 1, 1e-5)
    out, colors = [], []
    rust = mix(ALGAE, OCHRE, 0.3)
    for q in verts:
        d = dist(*q)
        cloud = float(noise(np.array([[q.x, q.y, 0.0]], np.float32), 1.8, 33 + i)[0])
        t = min(max((d + 0.5 * cloud * (d > 0.05)) / (b * 0.75), 0), 1)
        c = mix(SHALLOW, MIDDLE, min(t * 2.6, 1)) if t < 0.385 else mix(MIDDLE, DEEP, (t - 0.385) / 0.615)
        out.append(V((q.x, q.y, top)))
        colors.append(mix(c, rust, iron * (0.5 if d < 0.1 else 0.28)))
    leak = [(round(-x, 1), round(y, 1)) for x, y in ring if over(tree, x, y, top + 0.8) < top - 0.06
            and all(p[5] <= top + SUNK or float(beside(j, np.array([x]), np.array([y]))[0]) > 0.3 for j, p in enumerate(POOLS))]
    print("LEVEL pool", i + 1, "points", n, "area", round(float((f < 0).sum() * cell * cell), 1), "border where no lip holds it", len(leak), leak[:6])
    return make(out, faces, MIDDLE, colors, face_out=UP)


def turn_of(number, x, y):
    """Studs along the lip from the middle of a run-over."""
    i = SPILLS[number][0]
    points, px, pz = gaps()[number], -POOLS[i][0], POOLS[i][1]
    far = math.hypot(points[2][0] - px, points[2][1] - pz)
    middle = math.atan2(points[2][1] - pz, points[2][0] - px)
    return ((np.arctan2(y - pz, x - px) - middle + math.pi) % TAU - math.pi) * far


def contour(i, apart=0.58):
    """The line of a lip, in even steps, with the direction outwards at every point."""
    px, pz, a = -POOLS[i][0], POOLS[i][1], POOLS[i][2]
    cell, half = 0.14, a + 2.6
    axis = np.arange(-half, half, cell)
    gx, gy = np.meshgrid(px + axis, pz + axis, indexing="ij")
    f = beside(i, gx, gy)
    at_ = np.unravel_index(np.argmin(f), f.shape)
    ring = ring_of(f, gx[0, 0], gy[0, 0], cell, (gx[at_], gy[at_]))
    for _ in range(3):
        ring = [tuple((ring[j - 1][c] + 2 * ring[j][c] + ring[(j + 1) % len(ring)][c]) / 4 for c in (0, 1)) for j in range(len(ring))]
    long = np.r_[0, np.cumsum([math.dist(p, q) for p, q in zip(ring, ring[1:] + ring[:1])])]
    n = round(long[-1] / apart)
    places = np.linspace(0, long[-1], n, endpoint=False)
    line = np.stack([np.interp(places, long, [p[c] for p in ring + ring[:1]]) for c in (0, 1)], 1)
    way = np.roll(line, -1, 0) - np.roll(line, 1, 0)
    out = np.stack([way[:, 1], -way[:, 0]], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    if beside(i, line[:, 0] + out[:, 0] * 0.4, line[:, 1] + out[:, 1] * 0.4).mean() < 0:
        out = -out
    return line, out


LIPS = {}


def lips(i):
    """A thick rolled lip, swept along the border of a pool: it hangs over, its lower edge runs out in drip noses."""
    rng = random.Random(i * 31 + 3)
    line, out = contour(i)
    n, top, iron = len(line), POOLS[i][5], POOLS[i][8]
    x, y = line[:, 0], line[:, 1]
    gone = runs(i, x, y)
    q = flat(x, y)
    crest = (top + 0.2 + 0.2 * noise(q, 1.6, 80 + i) * (noise(q, 1.6, 80 + i) > 0) + 0.07 * noise(q, 0.6, i)) * (1 - gone) + (top - 0.02 + 0.06 * noise(q, 0.45, 90 + i)) * gone
    thick = np.clip(1.0 + 0.75 * noise(q, 1.7, 100 + i) + 0.3 * noise(q, 0.7, 110 + i), 0.5, 1.7) * (1 - 0.25 * gone)
    chip_ = np.array([rng.random() < 0.1 for _ in range(n)]) * (gone < 0.3)  # a piece broke out
    crest, thick = crest - 0.13 * chip_, thick * (1 - 0.45 * chip_)
    broad = np.clip(1.0 + 0.7 * noise(q, 1.5, 120 + i), 0.5, 1.6)
    stained = np.clip(0.5 + 1.1 * noise(q, 2.2, 130 + i) + 0.35 * POOLS[i][8], 0, 1)
    hide = np.zeros(n, bool)
    for j, other in enumerate(POOLS):
        if j != i and other[5] > top:
            hide |= beside(j, x, y) < -0.15 + 0.3 * np.clip(top - other[5] + 1, 0, 1)
    hide |= crust(x + out[:, 0] * 0.5, y + out[:, 1] * 0.5)[...] > crest + 0.05
    drop = []
    for j in range(n):  # where a nose hangs, and how long
        free = (not drop or drop[-1] == 0 or rng.random() < 0.15) and gone[j] < 0.3
        drop.append(rng.choice((0.14, 0.24, 0.4, 0.62)) * rng.uniform(0.8, 1.35) if free and rng.random() < 0.8 else 0.0)
    streaks = [rng.choice((0.0, 0.0, 0.25, 0.5, 0.75)) for _ in range(n)]
    # studs outwards, down, does it scale with the thickness, belongs to the basin
    rows = ((-0.46, -0.45, 2, 1), (-0.08, 0.0, 0, 0), (0.3, -0.07, 1, 0), (0.42, -0.24, 1, 0), (0.27, -0.33, 1, 0), (0.35, -0.5, 1, 0), (-0.14, -0.62, 0, 0))
    verts, colors, tones = [], [], [rng.random() for _ in range(n)]
    under_lip = []
    for r, (away, down, scaled, water) in enumerate(rows, 1):
        for j in range(n):
            layered = 0.5 + 0.5 * math.sin(j * 0.9 + i) * math.sin(j * 0.37 + 2 * i)  # the groove between two layers comes and goes
            w = (away + (0.13 * (1 - layered) if r == 5 else 0)) * (1, thick[j], broad[j])[scaled] + (0.0, 0.0, 0.0, 0.12, 0.2, 0.14, 0.16, 0.0)[r] * (tones[j] - 0.5)
            z = crest[j] + down * (0.6 + 0.4 * thick[j] if r > 3 else 1)
            if r == 6:
                z -= drop[j]
                w -= 0.1 * (drop[j] > 0)
                under_lip.append(z)
            if water:
                z = min(z, top + down + 0.05)
            verts.append(V((x[j] + out[j, 0] * w, y[j] + out[j, 1] * w, z)))
            pale = mix(mix(BONE, OCHRE, 0.25 * tones[j]), CREAM, 0.75 * (1 - stained[j]))
            stain = mix(OCHRE, RUST, min(0.25 + iron * 0.5 + 0.4 * tones[j - 1], 1))
            c = (None, mix(pale, mix(OCHRE, ALGAE, 0.35), 0.6), mix(pale, stain, 0.3 * stained[j]), mix(pale, stain, 0.6 * stained[j]), mix(pale, stain, 0.35 + 0.5 * (tones[j] > 0.5)),
                 mix(stain, BROWN, 0.6), mix(stain, BROWN, 0.5 if drop[j] else 0.15), mix(BROWN, OCHRE, 0.2))[r]
            c = mix(c, (RUST, BROWN, mix(BROWN, ALGAE, 0.5))[(j + i) % 3], streaks[j] * (0, 0, 0.35, 0.7, 0.9, 0.8, 0.9, 0.5)[r])
            colors.append(mix(c, mix(ALGAE, BROWN, 0.5), 0.6 * float(gone[j]) * (r > 1)))
    faces = []
    for r in range(len(rows) - 1):
        for j in range(n):
            m = (j + 1) % n
            if not (hide[j] and hide[m]):
                faces.append((r * n + j, r * n + m, (r + 1) * n + m, (r + 1) * n + j))
    for j in range(n):  # a lip that ends sinks into what lies behind
        if hide[j]:
            for r in range(0, 6):
                verts[r * n + j].z -= 0.22
    LIPS[i] = dict(line=line, out=out, crest=crest, thick=thick, hide=hide, rows=[verts[r * n:(r + 1) * n] for r in range(len(rows))])
    used = sorted({v for f in faces for v in f})
    new = {v: j for j, v in enumerate(used)}
    return make([verts[v] for v in used], [tuple(new[v] for v in f) for f in faces], BONE, [colors[v] for v in used], face_out=UP)


def rivulets(tree, number):
    """What runs over at one place: a few thin threads of water that lie on the stone, each on its own way down."""
    i, _, wide, to = SPILLS[number]
    rng, lip, parts = random.Random(number * 7 + 1), LIPS[i], []
    line, out, n = lip["line"], lip["out"], len(lip["line"])
    floor, iron = (POOLS[to][5] - SUNK if isinstance(to, int) else POND), POOLS[i][8]
    along = turn_of(number, line[:, 0], line[:, 1])
    spots = [j for j in range(n) if abs(along[j]) < wide * 0.5 + 0.2 and not lip["hide"][j]]
    spots.sort(key=lambda j: lip["crest"][j])  # water finds the lowest places
    chosen = []
    for j in spots:
        if all(abs(along[j] - along[q]) > (0.5 if wide > 1.5 else 0.4) * rng.uniform(0.9, 1.6) for q in chosen) and len(chosen) < (3 if wide > 1.8 else 2):
            chosen.append(j)
    if not chosen:
        print("WARN run-over", number, "has no room")
    for order, j in enumerate(chosen):
        broad = (0.32, 0.18, 0.12)[order] * rng.uniform(0.85, 1.15)
        part = thread(tree, V((*line[j], 0)), V((*out[j], 0)), POOLS[i][5], floor, broad, rng, iron, dry=order == 2 or (order == 1 and number % 3 == 0))
        if part:
            parts.append(part)
    return parts


def thread(tree, at_, away, top, floor, broad, rng, iron, dry):
    side, seed = V((-away.y, away.x, 0)), rng.uniform(0, 9)

    def wander(z):
        down = max(top - z, 0)
        return 0.13 * (math.sin(down * 1.7 + seed) - math.sin(seed)) * min(down * 1.2, 1)

    def surface(shift):
        """Outline of the stone from the water over the lip and down the wall: (studs outwards, height)."""
        line = []
        for w in np.arange(-0.62, 0.9, 0.05):
            p = at_ + away * float(w) + side * shift
            hit = tree.ray_cast(V((p.x, p.y, top + 0.6)), -UP, 30)[0]
            if not hit or hit.z < top - 0.42 and w > -0.1:
                break
            if w < 0 and hit.z < top - SUNK:
                line = []  # still in the pool: it starts where the stone comes out of the water
            line.append((float(w), max(hit.z, top - SUNK - 0.08)))
        if not line:
            return line
        w, z = line[-1]
        while z > floor:
            z -= 0.07
            p = at_ + side * (shift + wander(z)) + UP * z
            reach_ = w + 1.0
            hit = tree.ray_cast(p + away * reach_, -away, reach_ + 1.2)[0]
            new = (hit - p).dot(away) if hit else w - 1
            if new > w + 0.35:
                break  # a stone stands in front
            w = new if new > w else max(new, w - 0.045)  # under an overhang it lets go and comes back to the wall lower down
            line.append((w, z))
        return line

    half = broad / 2
    edges = [surface(s_) for s_ in (-half, 0.0, half)]
    m = min(len(e) for e in edges)
    if m < 14:
        return None
    middle = [(w, z) for w, z in edges[1][:m]]
    last = m - 1
    if dry:  # seeps away on the wall
        last = max(int(m * rng.uniform(0.5, 0.75)), 14)
        last = min(last, m - 1)
    keep_ = [q for q in range(last + 1) if (middle[q][0], middle[q][1]) in set(thin_out(middle[:last + 1], 0.045))]
    q = 1
    while q < len(keep_):  # no piece longer than half a stud, it would not follow the stone
        if keep_[q] - keep_[q - 1] > 8:
            keep_.insert(q, (keep_[q] + keep_[q - 1]) // 2)
        else:
            q += 1
    verts, colors = [], []
    for row, q in enumerate(keep_):
        share = q / last
        swell = (1 + 0.3 * math.sin(q * 0.17 + seed)) * (0.35 if q == 0 else 1)
        if dry:
            swell *= max(1 - share ** 2, 0.04)
        for e, s_ in ((0, -1), (1, 0), (2, 1)):
            w, z = edges[e][q] if abs(edges[e][q][0] - middle[q][0]) < 0.2 else middle[q]
            lift = (0.055 if e == 1 else 0.012)
            steep = min(max((top - middle[q][1]) * 4 - 0.4, 0), 1)
            p = at_ + side * (s_ * half * swell + (wander(z) if q > 0 else 0)) + away * (w + lift * steep) + UP * (z + lift * (1 - steep))
            verts.append(p)
            fall = min(max(top - z, 0) * 0.9, 1)
            c = mix(mix(MIDDLE, SHALLOW, 0.25), mix(MIDDLE, rgb(150, 162, 156), 0.55), fall)
            c = mix(c, rgb(196, 204, 196), (0.5 if e == 1 else 0.08) * (0.4 + 0.6 * abs(math.sin(q * 0.33 + seed))) * min(fall * 3, 1))
            if e != 1:
                c = mix(c, mix(ALGAE, RUST, iron), 0.3)
            if not dry and share > 0.97:
                c = mix(c, rgb(206, 212, 204), 0.5)  # touches the water below
            colors.append(c)
    faces = []
    for r in range(len(keep_) - 1):
        for e in (0, 1):
            faces.append((3 * r + e, 3 * r + e + 1, 3 * r + e + 4, 3 * r + e + 3))
    return make(verts, faces, MIDDLE, colors, face_out=(away + UP * 0.6))


# ---------------------------------------------------------------- small things

def noses(tree):
    """Drip noses under the lips: thin cones that taper down, in uneven groups."""
    rng, parts = random.Random(8), []
    for i, pool in enumerate(POOLS):
        a = rng.uniform(0, 0.3)
        while a < TAU:
            x, y = reach(i, a, 0.34)
            far = math.hypot(x + pool[0], y - pool[1])
            top, out = over(tree, x, y), V((-math.cos(a), math.sin(a), 0))
            foot = over(tree, x + out.x * 0.35, y + out.y * 0.35)
            wet = float(runs(i, np.array([x]), np.array([y]))[0]) > 0.1
            clear = min([float(beside(j, np.array([x]), np.array([y]))[0]) for j in range(len(POOLS)) if j != i and POOLS[j][5] > pool[5]] or [9])
            if abs(top - pool[5] - 0.1) < 0.4 and top - foot > 0.75 and not wet and clear > 0.5:
                drop = min((top - foot) * rng.uniform(0.35, 0.8), 1.3)
                r = rng.uniform(0.12, 0.24)
                rows, tones = [], []
                for w, h in ((r * 1.25, top - 0.3), (r * 0.8, top - 0.3 - drop * 0.45)):
                    for q in range(5):
                        b = q / 5 * TAU + a
                        rows.append(V((x - out.x * 0.06 + math.cos(b) * w, y - out.y * 0.06 + math.sin(b) * w, h)))
                        tones.append(mix(mix(BONE, CREAM, rng.random()), OCHRE, 0.3 if h > top - 0.25 else 0.6))
                rows.append(V((x - out.x * 0.1, y - out.y * 0.1, top - 0.3 - drop)))
                tones.append(mix(RUST, BROWN, rng.random() * 0.6))
                parts.append(make(rows, [(q, (q + 1) % 5, 5 + (q + 1) % 5, 5 + q) for q in range(5)] + [(5 + q, 5 + (q + 1) % 5, 10) for q in range(5)], BONE, tones, face_out=None))
                outward(parts[-1])
            a += rng.choice((0.5, 1.6, 3.0, 4.5, 6.0)) / max(far, 1)
    return parts


def plates(tree):
    """Where the crust dried out it broke into plates: cells side by side, each a little tilted, some missing."""
    rng, parts = random.Random(33), []
    for cx, cz, r, apart in FIELDS:
        seeds = [(-cx + (u + 0.5 * (w % 2)) * apart + rng.uniform(-0.36, 0.36) * apart, cz + w * apart * 0.87 + rng.uniform(-0.36, 0.36) * apart) for u in range(-6, 7) for w in range(-7, 8)]
        for i, (x, y) in enumerate(seeds):
            far = math.hypot(x + cx, (y - cz) * 1.2) / r + rng.uniform(-0.2, 0.2)
            wx, wz = s.ORIGIN[0] - x, s.ORIGIN[2] + y
            if far > 1 or rng.random() < 0.08 or float(solid(np.array([x]), np.array([y]))[0]) < 0.9 or s.road_gap(wx, wz) < 4.2 or math.dist((wx, wz), s.SELLER) < 3.6:
                continue
            cell = [(x + a * 2, y + b * 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for j, (ox, oy) in enumerate(seeds):
                if j != i and math.hypot(ox - x, oy - y) < apart * 2.4:
                    mx, my, nx, ny = (x + ox) / 2, (y + oy) / 2, ox - x, oy - y
                    new = []
                    for p, q in zip(cell, cell[1:] + cell[:1]):
                        dp, dq = (p[0] - mx) * nx + (p[1] - my) * ny, (q[0] - mx) * nx + (q[1] - my) * ny
                        if dp <= 0:
                            new.append(p)
                        if dp * dq < 0:
                            new.append((p[0] + (q[0] - p[0]) * dp / (dp - dq), p[1] + (q[1] - p[1]) * dp / (dp - dq)))
                    cell = new
            ring = []
            for p in cell:  # short sides cost points and show nothing
                if not ring or math.dist(p, ring[-1]) > 0.22 * apart:
                    ring.append(p)
            if len(ring) < 3:
                continue
            ring = [V((x + (p[0] - x) * 0.9, y + (p[1] - y) * 0.9, 0)) for p in ring]
            n, lift = len(ring), 0.05 + 0.12 * max(far, 0) * rng.random()
            tilt = V((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 0)) * (1 + far)
            up = [V((p.x, p.y, max(over(tree, p.x, p.y), float(s.under(p.x, p.y))) + lift + (p - V((x, y, 0))).dot(tilt))) for p in ring]
            tone = mix(mix(CREAM, BONE, rng.random()), mix(OCHRE, SLATE, 0.5), min(max(far, 0), 1) * 0.55 + 0.15 * rng.random())
            low = [V((p.x, p.y, q.z - 0.34)) for p, q in zip(ring, up)]
            parts.append(make(up + low, [tuple(range(n))] + [(q, n + q, n + (q + 1) % n, (q + 1) % n) for q in range(n)], tone, [mix(tone, CREAM, 0.3 * rng.random()) for _ in up] + [mix(tone, BROWN, 0.75)] * n, face_out=UP))
            outward(parts[-1])
    return parts


def outward(ob):
    middle = sum((v.co for v in ob.data.vertices), V()) / len(ob.data.vertices)
    if sum(p.normal.dot(p.center - middle) * p.area for p in ob.data.polygons) < 0:
        ob.data.flip_normals()


def splinters(tree):
    """Broken plates and crumbs of the crust along its border."""
    rng, spots, parts = random.Random(15), [], []
    for _ in range(9000):
        x, y = rng.uniform(-14, 17), rng.uniform(-17, 14)
        here = float(apron(np.array([x]), np.array([y]))[0])
        wx, wz = s.ORIGIN[0] - x, s.ORIGIN[2] + y
        if not -1.5 < here < 1.0 or s.under(x, y) < -3.9 or s.road_gap(wx, wz) < 4.2 or math.dist((wx, wz), s.SELLER) < 3.4 or math.dist((wx, wz), s.LAUNCH) < 9.8:
            continue
        if line_gap(np.array([x]), np.array([y]), RIDGE)[0][0] < 2.6:
            continue
        group = any(math.hypot(x - a, y - b) < 1.5 for a, b in spots)
        if any(math.hypot(x - a, y - b) < 0.75 for a, b in spots) or (not group and rng.random() < 0.9 and spots):
            continue
        spots.append((x, y))
        if len(spots) == 26:
            break
    for i, (x, y) in enumerate(spots):
        ground = max(over(tree, x, y), float(s.under(x, y)))
        tone = mix(mix(BONE, OCHRE, rng.uniform(0.1, 0.6)), SLATE, rng.uniform(0.1, 0.5))
        if i % 5 in (0, 2):
            size, n, turn = rng.uniform(0.45, 0.95), rng.choice((4, 5, 5)), rng.uniform(0, TAU)
            slope = V((float(s.under(x + 1, y) - s.under(x - 1, y)) / 2 + rng.uniform(-0.2, 0.2), float(s.under(x, y + 1) - s.under(x, y - 1)) / 2 + rng.uniform(-0.2, 0.2), 0))
            ring = [V((math.cos(b), math.sin(b) * 0.8, 0)) * size * rng.uniform(0.75, 1.2) for b in (turn + (q + rng.uniform(-0.25, 0.25)) / n * TAU for q in range(n))]
            up = [V((x + c.x, y + c.y, ground + 0.1 + c.dot(slope))) for c in ring]
            low = [V((x + c.x * 1.04, y + c.y * 1.04, ground - 0.1 + c.dot(slope))) for c in ring]
            parts.append(make(up + low, [tuple(range(n))] + [(q, n + q, n + (q + 1) % n, (q + 1) % n) for q in range(n)], tone, [mix(tone, CREAM, 0.3 * rng.random()) for _ in up] + [mix(tone, BROWN, 0.5)] * n, face_out=UP))
            outward(parts[-1])
        else:
            w = rng.choice((0.3, 0.42, 0.6, 0.85)) * rng.uniform(0.85, 1.1)
            parts.append(s.qh_stone((x, y, ground + w * 0.05), (w, w * rng.uniform(0.6, 0.9), w * 0.6), i + 40, tone, corners=1))
    return parts


def fissure(tree):
    """The long low ridge with the crack: layer on layer, the crack open in some places and grown shut in others."""
    rng, n = random.Random(12), 17
    verts, colors, faces = [], [], []
    line = np.array(RIDGE, float)
    spots = np.linspace(0, len(RIDGE) - 1, n)
    mid = [V((-np.interp(t, range(len(line)), line[:, 0]), np.interp(t, range(len(line)), line[:, 1]), 0)) for t in spots]
    for j, t in enumerate(spots):
        way = (mid[min(j + 1, n - 1)] - mid[max(j - 1, 0)]).normalized()
        side = V((way.y, -way.x, 0))
        centre = mid[j] + side * (0.22 * math.sin(j * 1.9) + rng.uniform(-0.05, 0.05))
        high = float(np.interp(t, range(len(HIGH)), HIGH)) * rng.uniform(0.9, 1.1)
        open_ = (0.0, 0.5, 1.0, 0.8, 0.25, 0.1, 0.7, 1.0, 1.0, 0.6, 0.15, 0.1, 0.6, 0.9, 0.5, 0.1, 0.0)[j]
        base = float(s.under(centre.x, centre.y))
        for m, (w, h) in enumerate(((-2.5, -0.5), (-1.75, 0.22), (-1.3, 0.3), (-1.05, 0.62), (-0.55, 0.72), (-0.16 - 0.14 * open_, 1.0), (0, 0.9 - 0.75 * open_), (0.16 + 0.14 * open_, 0.94), (0.5, 0.7), (0.95, 0.6), (1.2, 0.3), (1.8, 0.2), (2.6, -0.5))):
            wide = 0.55 + 0.33 * high if abs(w) > 0.4 else 1
            q = centre + side * (w * wide * rng.uniform(0.95, 1.05)) + way * rng.uniform(-0.05, 0.05)
            if h < 0:
                z = float(s.under(q.x, q.y)) - 0.5
            else:
                z = base + 0.25 + high * h * rng.uniform(0.97, 1.03) + (0.0 if abs(w) > 0.4 else 0.14 * rng.uniform(-1, 1))
            verts.append(V((q.x, q.y, z)))
            tone = mix(BONE, mix(CREAM, OCHRE, rng.random()), 0.6)
            c = {5: mix(tone, RUST, 0.45 + 0.3 * rng.random()), 7: mix(tone, RUST, 0.3 + 0.4 * rng.random()), 6: mix(mix(RUST, BROWN, 0.5), (0.1, 0.085, 0.08), min(open_ * 1.6, 1))}.get(m)
            if c is None:  # rust runs down in single streaks, the lower side of every layer is dark
                c = mix(tone, mix(RUST, OCHRE, 0.35), 0.7 * (rng.random() < 0.3) + 0.12)
                c = mix(c, BROWN, 0.35 * (m in (2, 10)))
            colors.append(c)
    k_ = 13
    for j in range(n - 1):
        faces += [(j * k_ + m, j * k_ + m + 1, (j + 1) * k_ + m + 1, (j + 1) * k_ + m) for m in range(k_ - 1)]
    return make(verts, faces, BONE, colors, face_out=UP)


def spout(i):
    """A small old vent: rings of lime, a crooked mouth broken open at one side."""
    cx, cz, r, high, mouth = CONES[i]
    rng, n = random.Random(50 + i), 11
    foot, verts, colors = float(s.under(-cx, cz)), [], []
    high -= foot
    skew = rng.uniform(0, TAU)
    rows = ((1.55, -0.45), (1.15, 0.2), (0.86, 0.36), (0.74, 0.52), (0.5, 0.64), (0.42, 0.95), (0.27, 1.0), (0.15, 0.45))
    for m, (w, h) in enumerate(rows):
        for q in range(n):
            a = q / n * TAU
            wide = r * w * (1 + 0.16 * math.sin(2 * a + skew) + 0.1 * math.sin(3 * a + 2 * skew) + rng.uniform(-0.05, 0.05))
            x, y = -cx + math.cos(a) * wide + 0.14 * h * high, cz + math.sin(a) * wide * 0.85
            broken = 0.45 * max(math.sin(a + skew), 0) ** 2 * (m in (5, 6))
            z = float(s.under(x, y)) - 0.5 if h < 0 else foot * h + float(s.under(x, y)) * (1 - h) + 0.25 * (h < 0.3) + high * h * (1 - broken) + 0.04 * rng.uniform(-1, 1)
            verts.append(V((x, y, z)))
            tone = mix(mix(BONE, SLATE, 0.3), mix(OCHRE, RUST, rng.random()), 0.15 + 0.5 * (rng.random() < 0.35))
            colors.append(mix(tone, BROWN, 0.4) if m in (2, 4) else mix(tone, CREAM, 0.45) if m == 5 else mix(RUST, BROWN, 0.5) if m == 6 else (0.1, 0.085, 0.08) if m == 7 else tone)
    faces = [(n * m + q, n * m + (q + 1) % n, n * m + n + (q + 1) % n, n * m + n + q) for m in range(len(rows) - 1) for q in range(n)] + [tuple(range(n * (len(rows) - 1), n * len(rows)))]
    return make(verts, faces, BONE, colors, face_out=UP)


def joined_tree(objects):
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for ob in objects:
        m = len(verts)
        verts += [v.co.copy() for v in ob.data.vertices]
        faces += [tuple(m + v for v in p.vertices) for p in ob.data.polygons]
    return BVHTree.FromPolygons(verts, faces)


FACTS = {}
AIM = 2830
LOW, HIGH_ = (-14.8, -17.6, -10.0), (19.8, 14.0, 4.2)


def sinter_terrace(cell=0.15):
    clay = geo.Clay(LOW, HIGH_, cell)
    gone = lambda c: c[:, 2] < s.under(c[:, 0], c[:, 1]) - 3.1
    ob = geo.calm(s.spare(clay.mesh(field(clay.p), 10**9, gone, 1, 0.0005, name="Sinter"), AIM, worth))
    colours(ob)
    rock = k._tree_of(ob)
    rolled = [lips(i) for i in range(len(POOLS))] + [fissure(rock)] + [spout(i) for i in range(len(CONES))]
    print("TOTAL rock", len(ob.data.polygons), "lips", sum(2 * len(r.data.polygons) for r in rolled))
    tree = joined_tree([ob] + rolled)
    sheets = [pool_sheet(tree, i) for i in range(len(POOLS))] + [w for j in range(len(SPILLS)) for w in rivulets(tree, j)]
    for w in sheets:
        w.data.polygons.foreach_set("use_smooth", [True] * len(w.data.polygons))
    drips, loose, dry = noses(tree), splinters(tree), plates(rock)
    print("TOTAL noses", len(drips), sum(len(d.data.loop_triangles) or 15 for d in drips), "splinters", len(loose), sum(len(d.data.polygons) for d in loose), "plates", len(dry), sum(2 * len(d.data.polygons) for d in dry))
    ob = k.finish(k.keep([ob] + rolled + drips + loose + dry, "Sinter"), shade=0.6, shade_color=(0.5, 0.42, 0.38), light=0.02, ground=0.0, reach=1.5, mottled=0.04, smooth_angle=30)
    water = k.keep(sheets, "Water")
    FACTS.update(facts(tree))
    return {"sinter": ob, "water": water}


def best_spot(i):
    """The deepest open water of a pool, where no higher pool covers it."""
    gx, gy = np.meshgrid(np.arange(-12, 18, 0.25), np.arange(-15, 12, 0.25), indexing="ij")
    f = beside(i, gx, gy)
    for j, other in enumerate(POOLS):
        if other[5] > POOLS[i][5]:
            f = np.maximum(f, 0.6 - beside(j, gx, gy))
    at_ = np.unravel_index(np.argmin(f), f.shape)
    return float(gx[at_]), float(gy[at_])


def facts(tree):
    """Boxes to stand on and the anchors, names as in the game."""
    boxes = []
    box = lambda x, z, top, bottom, sx, sz, yaw, walk=True: boxes.append({"at": [round(x, 2), round((top + bottom) / 2, 2), round(z, 2)], "size": [round(sx, 2), round(top - bottom, 2), round(sz, 2)], "turn": [0.0, round(yaw, 1), 0.0], "walk": walk})
    for i, (px, pz, a, b, way, top, deep, _, _) in enumerate(POOLS):
        base = min(float(s.under(-px, pz)), top - 1.2) - 0.8
        for along, across in ((0.95, 0.62), (0.66, 0.95)):  # one wades in the pools
            box(px, pz, top - 0.4, base, 2 * a * along, 2 * b * across, -way)
        if top - base > 2.2:  # a ledge below the lip
            box(px, pz, top - 1.4, base, 2 * a * 0.8 + 0.9, 2 * b * 0.8 + 0.9, -way)
    for (ax, az), (bx, bz), high in zip(RIDGE, RIDGE[1:], (1.1, 1.9, 1.7, 0.9)):
        x, z = (ax + bx) / 2, (az + bz) / 2
        ground = float(s.under(-x, z))
        box(x, z, ground + high * 0.85, ground - 0.6, math.dist((ax, az), (bx, bz)) + 0.5, 1.7, -math.degrees(math.atan2(bz - az, bx - ax)), False)
    for cx, cz, r, high, _ in CONES:
        box(cx, cz, high - 0.1, float(s.under(-cx, cz)) - 0.5, r * 1.2, r * 1.2, 20, False)
    for gx in np.arange(-11, 16, 3.3):  # flanks of flowstone
        for gy in np.arange(-14, 12, 3.3):
            pts = np.array([(gx + a, gy + b) for a in (-1.3, 0, 1.3) for b in (-1.3, 0, 1.3)], np.float32)
            x, y = pts[:, 0], pts[:, 1]
            if (apron(x, y) > 0.5).sum() < 7 or (solid(x, y) > 0.2).sum() < 5 or line_gap(x, y, RIDGE)[0].min() < 0.5:
                continue
            h = np.array([over(tree, *q) for q in pts])
            if h.min() < -50 or np.mean(h - s.under(x, y)) < 0.4 or s.under(x, y).min() < -6.5:
                continue
            good = solid(x, y) > 0.2
            m = np.linalg.lstsq(np.c_[pts[good] - (gx, gy), np.ones(good.sum())], h[good], rcond=None)[0]
            if abs(m[0]) + abs(m[1]) > 1.3:
                box(-gx, gy, float(np.percentile(h[good], 40)), float(s.under(gx, gy)) - 0.8, 3.0, 3.0, 0)
                continue
            boxes.append(s.tilt_box(gx, gy, m[2] - 0.05, 3.35 * math.hypot(1, m[0]), 3.35 * math.hypot(1, m[1]), 0.8, m[0], m[1]))
    fill(tree, boxes)
    check(tree, boxes)
    spots = [best_spot(i) for i in range(len(POOLS))]
    anchors = {"steam_1": {"at": [9.0, 1.7, 1.8]}} | {f"steam_{i + 2}": {"at": [c[0], round(c[3] - 0.1, 2), c[1]]} for i, c in enumerate(CONES)}
    anchors |= {f"pool_{i + 1}": {"at": [round(-x, 2), POOLS[i][5], round(y, 2)]} for i, (x, y) in enumerate(spots)}
    x, y = gaps()[13][2]
    anchors |= {"runnel": {"at": [round(-x - 0.8, 2), round(POND + 0.3, 2), round(y, 2)], "yaw": 90.0}, "view": {"at": [12.5, round(float(s.under(-12.5, 6.5)), 2), 6.5], "yaw": 62.0}}
    return {"anchors": anchors, "colliders": boxes, "note": "Made for one place only: x 227, y 95.9, z -265, yaw 0, scale 1. Leans on the bank of the spring pond; its crust goes on below the ground (3 studs deep). Steam straight up: steam_1 out of the crack of the ridge, steam_2 and steam_3 out of two small spouts. One wades in the pools. pool_1 to pool_8 lie on the water, from the top down."}


def stand(boxes, x, y):
    """Height of the feet: the ground or the highest box."""
    best = float(s.under(x, y))
    for b in boxes:
        m = Matrix.Rotation(math.radians(b["turn"][1]), 3, "Y") @ Matrix.Rotation(math.radians(b["turn"][0]), 3, "X") @ Matrix.Rotation(math.radians(b["turn"][2]), 3, "Z")
        up = m @ V((0, 1, 0))
        c = V(b["at"]) + up * b["size"][1] / 2
        h = c.y - ((-x - c.x) * up.x + (y - c.z) * up.z) / up.y
        q = m.transposed() @ (V((-x, h, y)) - c)
        if abs(q.x) <= b["size"][0] / 2 and abs(q.z) <= b["size"][2] / 2:
            best = max(best, h)
    return best


def places_(step_):
    """Points on the lime where one can get to."""
    for x in np.arange(-10, 17, step_):
        for y in np.arange(-14, 11, step_):
            p = np.array([x]), np.array([y])
            if not (apron(*p)[0] < 0.8 or line_gap(*p, RIDGE)[0][0] < 1.6 or any(math.hypot(x + c[0], y - c[1]) < c[2] * 1.2 for c in CONES) or s.under(x, y) < -4.4 and solid(*p)[0] > 0):
                yield float(x), float(y)


def fill(tree, boxes, most=22):
    """Where one would stand knee-deep in the stone, one more box each, the worst places first."""
    spots = {q: (over(tree, *q), stand(boxes, *q)) for q in places_(0.5)}
    for _ in range(most):
        worst, where = 0, None
        for x, y in spots:
            near = [spots[q] for q in ((x + a, y + b) for a in (-1, -0.5, 0, 0.5, 1) for b in (-1, -0.5, 0, 0.5, 1)) if q in spots]
            short = sum(max(seen - feet - 0.6, 0) for seen, feet in near)
            if short > worst:
                worst, where = short, (x, y)
        if worst < 4:
            break
        x, y = where
        near = [spots[q][0] for q in ((x + a, y + b) for a in (-1, -0.5, 0, 0.5, 1) for b in (-1, -0.5, 0, 0.5, 1)) if q in spots]
        top, base = float(min(np.percentile(near, 40), np.percentile(near, 15) + 0.7)), float(s.under(x, y)) - 0.8
        boxes.append({"at": [round(-x, 2), round((top + base) / 2, 2), round(y, 2)], "size": [2.4, round(top - base, 2), 2.4], "turn": [0.0, 0.0, 0.0], "walk": True})
        for q in spots:
            if abs(q[0] - x) <= 1.2 and abs(q[1] - y) <= 1.2:
                spots[q] = (spots[q][0], max(spots[q][1], top))


def check(tree, boxes):
    """How far the feet are above (+) or below (-) what one sees."""
    away = [(round(stand(boxes, x, y) - over(tree, x, y), 2), -x, y) for x, y in places_(0.5)]
    print("TOTAL feet over what one sees:", [round(float(v), 2) for v in np.percentile([a[0] for a in away], (1, 5, 25, 50, 75, 95, 99))], "boxes", len(boxes), "worst", sorted(away)[:20:4], sorted(away)[:-9:-2])


def sinter_terrace_far():
    """For the distance: the same steps, the ridge and the water from few triangles."""
    clay = geo.Clay((-13.0, -15.5, -6.6), (17.6, 12.0, 3.0), 0.3)
    fx, fy, z = clay.p[:, :, 0, 0], clay.p[:, :, 0, 1], clay.p[..., 2]
    d = (z - (crust(fx, fy) - 0.6 * step(1.3, 0.0, apron(fx, fy)))[:, :, None]) * 0.7
    for i, pool in enumerate(POOLS):
        d = np.minimum(d, np.maximum(beside(i, fx, fy)[:, :, None] - 0.2 - 0.25 * np.clip(pool[5] - z, 0, 9), z - pool[5] - 0.12))
    ob = geo.calm(clay.mesh(d, 240, lambda c: c[:, 2] < s.under(c[:, 0], c[:, 1]) - 0.5, 1, 0.02, name="Far"))
    colours(ob)
    parts = [ob]
    for i, pool in enumerate(POOLS):
        line, out = contour(i, 1.6)
        keep = [j for j in range(len(line)) if all(p[5] <= pool[5] or float(beside(q, line[j:j + 1, 0], line[j:j + 1, 1])[0]) > -0.3 for q, p in enumerate(POOLS))]
        ring = [V((*(line[j] - out[j] * 0.45), pool[5] + 0.2)) for j in keep]  # above the far stone, which is cut off at +0.12
        parts.append(make(ring, [tuple(range(len(ring)))], MIDDLE, [mix(mix(MIDDLE, DEEP, 0.25), SHALLOW, 0.12 + pool[8] * 0.15)] * len(ring), face_out=UP))
    rows = []
    for j, (x, z) in enumerate(RIDGE):
        (ax, az), (bx, bz) = RIDGE[max(j - 1, 0)], RIDGE[min(j + 1, len(RIDGE) - 1)]
        side, g = V((bz - az, bx - ax, 0)).normalized(), float(s.under(-x, z))
        rows += [V((-x, z, g - 0.4)) + side * 1.9, V((-x, z, g + 0.2 + HIGH[j] * 0.95)), V((-x, z, g - 0.4)) - side * 1.9]
    parts.append(make(rows, [(3 * j + q, 3 * j + q + 1, 3 * j + q + 4, 3 * j + q + 3) for j in range(len(RIDGE) - 1) for q in (0, 1)], BONE, [mix(BONE, OCHRE, 0.4), mix(RUST, BROWN, 0.4), mix(BONE, OCHRE, 0.2)] * len(RIDGE), face_out=UP))
    return {"far": k.finish(k.keep(parts, "Far"), shade=0.35, shade_color=(0.5, 0.42, 0.4), light=0.02, ground=0, reach=2.5, mottled=0.02, smooth_angle=45)}


VIEWS = {  # world: eye, goal, lens. "eye_*": 5 studs above the ground
    "q8": ((246, 112, -240), (222, 94, -266), 24), "q8near": ((240, 107, -247), (223, 94, -266), 30), "pond": ((203, 97.5, -262), (224, 94.5, -266), 24), "pondfar": ((196, 100, -248), (222, 94, -266), 28),
    "eye_bot": ((227, 101.3, -274), (221, 95.5, -262), 22), "eye_west": ((211.5, 98.6, -281.5), (222, 94.5, -264), 22), "eye_road": ((240, 100.0, -268), (226, 96.5, -263.5), 22),
    "eye_north": ((215.5, 99.5, -250.5), (222, 94, -268), 22), "lip": ((214.5, 96.4, -259.0), (219.5, 94.6, -264), 30), "edge": ((238.5, 100.3, -257.5), (233, 96, -263.5), 24), "gap": ((221.5, 99.5, -271.5), (222, 96, -265), 30), "top": ((221, 134, -262), (221, 95, -266), 36)}


def extents(ob, water):
    """What is covered: what one sees, and what lies under the ground."""
    from collections import namedtuple
    q = geo.places(ob)
    seen = q[:, 2] > s.under(q[:, 0], q[:, 1]) - 0.02
    wx, wz = s.ORIGIN[0] - q[:, 0], s.ORIGIN[2] + q[:, 1]
    for label, m in (("seen", seen), ("with what is buried", seen | True)):
        print("TOTAL", label, "x", round(float(wx[m].min()), 1), round(float(wx[m].max()), 1), "z", round(float(wz[m].min()), 1), round(float(wz[m].max()), 1), "to the middle of the road", round(float(s.road_gap(wx[m], wz[m]).min()), 1),
              "to PipBot", round(float(np.hypot(wx[m] - s.SELLER[0], wz[m] - s.SELLER[1]).min()), 1), "to the launcher", round(float(np.hypot(wx[m] - s.LAUNCH[0], wz[m] - s.LAUNCH[1]).min()), 1), "to the party", round(float(np.hypot(wx[m] - 222, wz[m] + 252).min()), 1))
    gx, gy = np.meshgrid(np.arange(-15, 20, 0.5), np.arange(-18, 14, 0.5), indexing="ij")
    low = solid(gx, gy)
    wx, wz = s.ORIGIN[0] - gx, s.ORIGIN[2] + gy
    print("TOTAL pools with lips: x", wx[low < 0.5].min(), wx[low < 0.5].max(), "z", wz[low < 0.5].min(), wz[low < 0.5].max(), "area", (low < 0.5).sum() / 4, "road", round(float(s.road_gap(wx[low < 0.5], wz[low < 0.5]).min()), 1),
          "PipBot", round(float(np.hypot(wx[low < 0.5] - s.SELLER[0], wz[low < 0.5] - s.SELLER[1]).min()), 1), "| lime above the ground: area", (apron(gx, gy) > 0).sum() / 4)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder = Path(arguments[0])
    target = folder / "final"
    target.mkdir(parents=True, exist_ok=True)
    s.load_ground(arguments[1])
    shots = next((a[8:].split(",") for a in arguments if a.startswith("--shots=")), None)
    k.reset()
    cracks()
    pieces, distant = sinter_terrace(), sinter_terrace_far()
    counts = {}
    for m, ob in {**pieces, **distant}.items():
        ob.name = f"sinter_terrace_{m}"
        k.export(ob, target / f"{ob.name}.json", {"material": s.ROBLOX[m]})
        counts[m] = len(ob.data.loop_triangles)
    print("TOTAL", sum(counts.values()), counts, "ERROR too many" if sum(counts.values()) > 9000 else "")
    points = [v.co for ob in pieces.values() for v in ob.data.vertices]
    low, high = ([fn(p[i] for p in points) for i in range(3)] for fn in (min, max))
    row = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "triangles": {m: counts[m] for m in pieces}, "materials": {m: s.ROBLOX[m] for m in pieces}, **FACTS, "far": True}
    (folder / "sinter.json").write_text(json.dumps({"sinter_terrace": row}, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")
    extents(pieces["sinter"], pieces["water"])
    if "--dry" not in arguments:
        s.PATCHES[:] = [p for p in s.PATCHES if p[1] != 215.5]
        s.ANCHORS["sinter_terrace"] = FACTS
        s.ROBLOX.setdefault("far", "SmoothPlastic")
        for ob in [*pieces.values()] if "--far" in arguments else [*distant.values()]:
            ob.hide_render = True
        s.scene({"sinter_terrace": distant if "--far" in arguments else pieces}, folder, shots, VIEWS, (s.SELLER, (240.5, -271), (217.5, -281)))


if __name__ == "__main__":
    main()
