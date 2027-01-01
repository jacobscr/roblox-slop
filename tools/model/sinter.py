"""blender -b --factory-startup --python tools/model/sinter.py -- OUT_DIR GROUND.txt [names] [--dry] [--shots=a,b] [--boxes]

The spring plateau above the falls (docs/STIL.md version 2): one terrace of hot springs, crusted ground around it, broken rock for the edge.
GROUND.txt = measured heights (tools/ground_at.py). The terrace is made for ONE place: its crust follows the real ground round (227, 95.9, -265).

Blender (x, y, z) arrives in Roblox as (-x, z, y). OUT_DIR gets final/*.json, sinter.json (anchors, boxes) and places.json.
"""
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path += [str(Path(__file__).parent), str(ROOT / "tools")]
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import flora2 as f
import geology as geo
import ground_at
import kit as k
import outpost as o
import quarter_falls as qf
import quarter_hill as qh
import quarter_village as qv
from outpost import C, make, mat
from quarter_village import at as polar

mix, rgb, TAU, V, UP = k.mix, k.rgb, math.tau, Vector, Vector((0, 0, 1))
ROBLOX = {"sinter": "Sandstone", "water": "SmoothPlastic", "rock": "Rock", "grass": "Grass", "far": "SmoothPlastic"}
ORIGIN = (227.0, 95.9, -265.0)
CREAM, BONE, OCHRE, RUST, BROWN = rgb(216, 204, 178), rgb(200, 184, 150), rgb(182, 140, 82), rgb(142, 86, 52), rgb(98, 76, 58)
ALGAE = rgb(112, 112, 62)
SLATE = rgb(112, 105, 94)  # wet stone: what the lime turns into at its border
DEEP, MIDDLE, SHALLOW = rgb(18, 84, 92), rgb(62, 132, 124), rgb(186, 172, 128)
ANCHORS = {}
GROUND = {}  # (x, z) -> height, measured


# ---------------------------------------------------------------- the place

def load_ground(path):
    grid = ground_at.load(path)
    xs = np.arange(-321, 322, 3)
    table = np.full((len(xs), len(xs)), np.nan)
    wet = np.zeros_like(table)
    for (x, z), (h, w) in grid.items():
        i, j = (x + 321) // 3, (z + 321) // 3
        if 0 <= i < len(xs) and 0 <= j < len(xs):
            table[i, j] = np.nan if h is None else h
            wet[i, j] = w is not None
    GROUND["table"], GROUND["wet"] = table, wet


def height(x, z):
    """Measured ground in world coordinates, between the points straight."""
    u, v = (np.asarray(x, float) + 321) / 3, (np.asarray(z, float) + 321) / 3
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b, t = u - i, v - j, GROUND["table"]
    return (t[i, j] * (1 - b) + t[i, j + 1] * b) * (1 - a) + (t[i + 1, j] * (1 - b) + t[i + 1, j + 1] * b) * a


def under(x, y):
    """Ground below a point of the terrace, in its own axes."""
    return height(ORIGIN[0] - np.asarray(x), ORIGIN[2] + np.asarray(y)) - ORIGIN[1]


def road():
    points = [V(p) for p in ((190, 96, -284), (222, 96, -284), (244, 95, -264), (254, 89, -240))]
    out = []
    for i in range(3):
        a, b = points[i], points[i + 1]
        p, n = points[i - 1] if i else a * 2 - b, points[i + 2] if i < 2 else b * 2 - a
        out += [(a * 2 + (b - p) * t + (p * 2 - a * 5 + b * 4 - n) * t * t + (a * 3 - p - b * 3 + n) * t ** 3) / 2 for t in (q / 16 for q in range(16))]
    return np.array([(p.x, p.z) for p in out + [points[-1]]])


ROAD = road()
LAUNCH = (224.0, -244.0)
SELLER = (226.0, -276.0)  # PipBot_Spring, looks towards the terrace


def road_gap(x, z):
    x, z = np.asarray(x, np.float32), np.asarray(z, np.float32)
    best = np.full(np.broadcast(x, z).shape, 1e9, np.float32)
    for (ax, az), (bx, bz) in zip(ROAD, ROAD[1:]):
        ex, ez = bx - ax, bz - az
        t = np.clip(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * ex, z - az - t * ez))
    return best


# ---------------------------------------------------------------- the terrace

# What it is: a crack in the plateau lets hot water out at three spouts. Lime settled round it for ages: a stair of shallow basins, each
# fed by the one above, thin lips, curtains below them, and a skin of lime on the ground that ends ragged in the grass.
# Silhouette: a low broad stair, highest at its northern end, two crooked spouts beside each other and a small one away from them.

# pools in Roblox studs from the origin: x, z, radius, height of the lip, depth
POOLS = [(3.1, -3.1, 2.25, 3.75, 0.75), (-1.1, -1.4, 2.95, 2.75, 0.8), (5.1, 0.7, 2.5, 2.6, 0.65), (0.9, 3.3, 3.15, 1.65, 0.8),
         (-5.7, -2.6, 2.7, 1.5, 0.65), (-4.7, 2.8, 2.8, 0.55, 0.7), (5.9, 5.7, 2.1, 0.75, 0.5), (-8.7, 1.6, 2.0, -0.75, 0.55)]
LEVEL = (3.5, 2.65, 2.5, 1.48, 1.38, 0.45, 0.42, -1.0)  # water, 0.15 to 0.25 below the lowest point of the finished lip; `levels` checks it
TINT = (0.1, 0.0, 0.5, 0.2, 0.85, 0.55, 1.0, 0.95)  # share of algae and iron: cooler pools are browner
SPILLS = [(0, 1, 1.0), (0, 2, 0.7), (1, 3, 1.25), (3, 5, 1.6), (2, 6, 0.9), (5, 7, 1.15)]  # from, to, width: one clear way from the top to the pond
VENTS = [(5.3, -5.4, 1.6, 6.0, 0.55, 0.5, 0.45), (-3.1, -5.0, 1.3, 4.2, 0.42, -0.4, 0.25), (9.3, 3.3, 1.15, 2.3, 0.36, 0.15, -0.25)]  # x, z, radius, height, mouth, lean
RUNNEL = [(-9.9, 2.2), (-10.8, 3.1), (-11.9, 3.0), (-13.2, 4.0)]


def rim(i, a):
    s, r = i * 1.9 + 0.7, POOLS[i][2]
    return r * (1 + 0.14 * np.sin(2 * a + s) + 0.1 * np.sin(3 * a + 2.3 * s) + 0.06 * np.sin(5 * a + s) + 0.03 * np.sin(8 * a + 3 * s))


def flat(x, y):
    return np.stack([x, y, np.zeros_like(x)], -1).astype(np.float32)


def around(i, x, y):
    """Angle and distance from the middle of a pool, in Blender axes."""
    qx, qy = x + POOLS[i][0], y - POOLS[i][1]
    return np.arctan2(qy, qx), np.hypot(qx, qy)


def beside(i, x, y):
    """Studs outside the rim of a pool, below 0 inside."""
    a, far = around(i, x, y)
    return far - rim(i, a) + 0.45 * geo.noise(flat(x, y), 2.1, i + 60)


def shore(i, a, gap):
    """Distance from the middle to the line `gap` studs from the rim."""
    out = 0.3
    while out < 6 and float(beside(i, np.array([-POOLS[i][0] + math.cos(a) * out]), np.array([POOLS[i][1] + math.sin(a) * out]))[0]) < gap:
        out += 0.04
    return out


def outlets(i):
    """Direction (Blender angle) and width of every place where a pool runs over."""
    out = [(math.atan2(POOLS[two][1] - POOLS[i][1], -(POOLS[two][0] - POOLS[i][0])), wide) for one, two, wide in SPILLS if one == i]
    return out + ([(0.15, 1.2)] if i == 7 else [])


def outlet(i, a):
    """1 in the gap of the lip where the water leaves, 0 beside it."""
    out = np.zeros_like(a)
    for way, wide in outlets(i):
        turn = np.abs((a - way + math.pi) % TAU - math.pi) * POOLS[i][2]
        out = np.maximum(out, geo.step(wide * 0.5 + 0.16, wide * 0.42, turn))
    return out


def crest(i, x, y):
    """Height of the lip: uneven, raised above the wall, open at the outlets."""
    a, _ = around(i, x, y)
    top = POOLS[i][3]
    q = flat(x, y)
    high = top + 0.24 + 0.1 * np.clip(geo.noise(q, 1.5, 80 + i) * 1.6, -1, 1) + 0.07 * geo.noise(q, 0.6, i)
    gone = outlet(i, a)
    return high * (1 - gone) + (LEVEL[i] - 0.06) * gone


def apron(x, y):
    """Studs inside the ragged border of the lime, below 0 outside. Keeps off the road and the launcher."""
    p = np.stack([x, y, np.zeros_like(x)], -1).astype(np.float32)
    wobble = 2.3 * geo.noise(p, 4.0, 3) + 1.5 * geo.noise(p, 1.9, 5) + 0.45 * geo.noise(p, 0.8, 8)
    rx, rz = -x, y
    body = 1 - np.sqrt(((rx - 0.3) / 12.2) ** 2 + ((rz + 0.2) / 10.6) ** 2)
    far = body * 10 + wobble
    along = qh_path_gap(rx, rz)
    far = np.maximum(far, 1.9 + 0.5 * wobble - along)  # a tongue accompanies the runnel
    wx, wz = ORIGIN[0] + rx, ORIGIN[2] + rz
    far = np.minimum(far, np.hypot(wx - SELLER[0], wz - SELLER[1]) - 2.6 + 0.3 * wobble)
    return np.minimum(np.minimum(far, road_gap(wx, wz) - 3.6 + 0.3 * wobble), np.hypot(wx - LAUNCH[0], wz - LAUNCH[1]) - 9.6)


def qh_path_gap(rx, rz):
    best = np.full(np.shape(rx), 1e9, np.float32)
    for (ax, az), (bx, bz) in zip(RUNNEL, RUNNEL[1:]):
        ex, ez = bx - ax, bz - az
        t = np.clip(((rx - ax) * ex + (rz - az) * ez) / (ex * ex + ez * ez), 0, 1)
        best = np.minimum(best, np.hypot(rx - ax - t * ex, rz - az - t * ez))
    return best


def islands():
    """Scraps of lime in front of the border: x, y, radius."""
    rng, out = random.Random(11), []
    for _ in range(4000):
        x, y = rng.uniform(-13.5, 15), rng.uniform(-12.5, 11.5)
        far = float(apron(np.array([x]), np.array([y]))[0])
        r = rng.uniform(0.35, 0.95)
        wx, wz = ORIGIN[0] - x, ORIGIN[2] + y
        if -1.9 < far < -0.7 - r * 0.5 and all(math.hypot(x - a, y - b) > 2.6 for a, b, _ in out) and road_gap(wx, wz) > 3.3 + r and math.hypot(wx - SELLER[0], wz - SELLER[1]) > 2.5 + r and under(x, y) > -4:
            out.append((x, y, r))
        if len(out) == 11:
            break
    return out


SKIRT = 1.9  # studs the lime goes on below the ground


def crust(x, y):
    """Upper side of the lime skin. It thins out, runs on just under the ground and only then dips away."""
    inside = apron(x, y)
    p = flat(x, y)
    ground = under(x, y)
    top = 0.3 * geo.step(0.6, 3.6, inside) + 0.07 * np.clip(inside, 0, 2) - 0.2 * np.clip(-inside, 0, 1.5) + 0.05 * geo.noise(p, 1.1, 12) + 0.05 * geo.noise(p, 0.5, 13)
    ripple = np.abs(np.sin(inside * 2.1 + 1.6 * geo.noise(p, 2.4, 14)))
    top = top + 0.11 * np.exp(-((ripple / 0.28) ** 2)) * geo.step(1.4, 2.8, inside)  # small rims where films of water dried
    gap = qh_path_gap(-x, y)
    top = top + 0.16 * np.exp(-(((gap - 1.0) / 0.3) ** 2)) * geo.step(0.0, 1.0, inside) - 0.2 * geo.step(0.9, 0.3, gap)
    top = top - 2.3 * geo.step(-1.0, -2.4, inside)
    for ix, iy, r in islands():
        far = np.hypot(x - ix, (y - iy) * 1.25) / r + 0.35 * geo.noise(p, 0.7, 21)
        top = np.maximum(top, 0.2 - 0.26 * far**2)
    return ground + np.maximum(top, -2.4)


def terrace_field(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    flat_x, flat_y = x[:, :, 0], y[:, :, 0]
    land, d = (z - crust(flat_x, flat_y)[:, :, None]) * 0.8, None
    for i, (_, _, r, top, deep) in enumerate(POOLS):
        a, _ = around(i, flat_x, flat_y)
        far = beside(i, flat_x, flat_y)[:, :, None]
        lip = crest(i, flat_x, flat_y)[:, :, None]
        below = np.clip(lip - z, 0, 9)
        stair = below / (0.62 + 0.1 * (i % 3)) + 0.5 * geo.noise(p, 2.2, 70 + i)  # small ledges, each once a rim
        stair = (np.floor(stair) + geo.step(0.45, 1.0, stair % 1) - 0.5 * geo.noise(p, 2.2, 70 + i)) * (0.62 + 0.1 * (i % 3))
        folds = np.abs(np.sin(a * (3 + 1.7 * r) + 1.3 * np.sin(a * 3 + i)))[:, :, None]
        wall = far - 0.26 * below - 0.36 * np.clip(stair, 0, 9) + (0.2 * folds - 0.1) * geo.step(0.1, 0.5, below) - 0.1 * np.exp(-(((below - 0.16) / 0.16) ** 2))  # the lip stands out a little
        bowl = geo.smax(wall * 0.85, z - lip, 0.1)
        floor = top - (deep + 0.3) * np.clip(-far / (r * 0.62), 0.1, 1) ** 0.6
        hollow = np.maximum(far + 0.3 + 0.06 * np.sin(5 * a + i)[:, :, None], floor - z)
        land = np.maximum(land, -hollow)  # the ground does not fill a pool
        part = geo.smax(bowl, -hollow, 0.08)
        d = part if d is None else np.minimum(d, part)
    d = np.minimum(d, land)
    for i, (vx, vz, r, high, mouth, lx, lz) in enumerate(VENTS):
        t = np.clip(z / high, -0.3, 1.2)
        cx, cy = -vx - lx * t**2, vz + lz * t**2
        qx, qy = x - cx, y - cy
        a, far = np.arctan2(qy, qx), np.hypot(qx, qy)
        size = (mouth * 1.55 + (r - mouth * 1.5) * np.clip(1 - t, 0, 1.4) ** 1.3) * (1 + 0.1 * np.sin(2 * a + i) + 0.07 * np.sin(3 * a + 2 * i))
        rings = 0.09 * np.sin(z * 4.2 + 1.5 * np.sin(a + i)) + 0.07 * np.abs(np.sin(a * 4 + i + 0.4 * z))
        cone = (far - size - rings) * 0.85
        cone = geo.smax(cone, (z - high + 0.5 * np.sin(a + 1.3 * i) + 0.12 * np.sin(2 * a + 1)) * 0.8, 0.12)
        cone = np.maximum(cone, mouth * (1 + 0.15 * np.sin(3 * a + i)) * np.clip((z - high + 3) * 0.9, 0, 1) - far)
        d = geo.smin(d, cone, 0.25) if i == 2 else np.minimum(d, cone)
    return d


def terrace_colours(ob):
    edge_ = geo.edges_of(ob)

    def fn(q, n):
        x, y, z = q[:, 0], q[:, 1], q[:, 2]
        inside = apron(x, y)
        over = z - under(x, y)
        run = geo.noise(q * np.array([1, 1, 0.14], np.float32), 0.6, 4)  # streaks run down
        wide = geo.noise(q, 2.6, 31)
        out = np.tile(np.array(BONE, np.float32), (len(q), 1))
        out = geo.blend(out, np.array(CREAM), np.clip(0.35 + run * 1.2, 0, 0.9))
        upright = geo.step(0.75, 0.35, n[:, 2])
        out = geo.blend(out, np.array(OCHRE), np.clip(geo.noise(q * np.array([1, 1, 0.12], np.float32), 0.85, 9) * 1.7 + 0.25 + 0.6 * wide, 0, 0.9) * upright)
        out = geo.blend(out, np.array(RUST), np.clip(geo.noise(q * np.array([1, 1, 0.12], np.float32), 1.0, 19) * 1.9 - 0.15, 0, 0.85) * upright)
        bed = np.sin(z * 8 + 1.3 * geo.noise(q, 2.5, 6)) * 0.5 + 0.5
        out = geo.blend(out, out * 0.74, bed * 0.45 * upright)
        level = 1 - upright  # lime on the ground: cream by the pools, ochre, rust, then earth
        far = inside + 1.1 * geo.noise(q, 1.5, 40)
        low = geo.step(1.1, 0.6, over)
        out = geo.blend(out, np.array(OCHRE), geo.step(4.4, 2.4, far) * 0.7 * level * low)
        out = geo.blend(out, np.array(RUST), geo.step(3.0, 1.7, far) * 0.55 * low)
        out = geo.blend(out, np.array(mix(BROWN, SLATE, 0.5)), geo.step(2.3, 1.1, far) * 0.8 * low)
        out = geo.blend(out, np.array(SLATE) * (1 + 0.1 * geo.noise(q, 0.7, 41)[:, None]), geo.step(1.5, 0.5, far) * low)
        out = geo.blend(out, np.array(SLATE) * 0.9, geo.step(0.35, 0.0, over))  # also where a wall meets the soil
        for i, (_, _, r, top, deep) in enumerate(POOLS):
            far = beside(i, x, y)
            lip = geo.step(top - 0.12, top + 0.02, z) * geo.step(0.4, 0.05, far) * geo.step(-0.6, -0.3, far)
            worn = np.clip(0.35 + 1.1 * geo.noise(q, 1.3, 2), 0, 0.85)
            out = geo.blend(out, np.array(CREAM) * 1.02, lip * worn)
            out = geo.blend(out, np.array(mix(OCHRE, RUST, TINT[i])), lip * np.clip(0.75 * TINT[i] + 0.6 * geo.noise(q, 0.8, 90), 0, 0.7))
            bowl = geo.step(-0.1, -0.35, far) * (z < top - 0.08) * (z > top - deep - 0.7)
            tone = geo.blend(np.array(mix(mix(OCHRE, CREAM, 0.45), ALGAE, TINT[i] * 0.6)), np.array(mix(DEEP, CREAM, 0.25)), geo.step(-0.4, -r * 0.6, far))
            out = np.where(bowl[:, None] > 0.02, geo.blend(out, tone, bowl * 0.95), out)
            for one, two, wide in SPILLS:  # where it runs over, living colour on the wall
                if one == i:
                    bx, by = POOLS[two][0] - POOLS[i][0], POOLS[two][1] - POOLS[i][1]
                    long = math.hypot(bx, by)
                    off = np.abs((-x - POOLS[i][0]) * by - (y - POOLS[i][1]) * bx) / long
                    ahead = (-x - POOLS[i][0]) * bx + (y - POOLS[i][1]) * by > 0
                    wet = geo.step(wide * 0.95, wide * 0.4, off + 0.35 * run) * (far > -0.15) * (far < 2.2) * ahead * (z < top + 0.1) * (z > POOLS[two][3] - 0.2)
                    out = geo.blend(out, geo.blend(np.array(RUST), np.array(ALGAE), np.clip(0.4 + run, 0, 1)), wet * 0.7)
        gap = qh_path_gap(-x, y)
        mats = geo.step(1.9, 0.7, gap + 0.5 * geo.noise(q, 0.7, 50)) * (over < 1.2)  # living mats where warm water always runs
        out = geo.blend(out, geo.blend(np.array(RUST), np.array(ALGAE), np.clip(0.5 + 1.2 * geo.noise(q, 0.9, 51), 0, 1)), mats * 0.85)
        out = geo.blend(out, out * 0.55, np.clip(-edge_ * 1.8, 0, 1) * 0.7)
        out = geo.blend(out, np.minimum(out * 1.12, 1), np.clip(edge_ * 1.6, 0, 1) * 0.5)
        for vx, vz, r, high, mouth, lx, lz in VENTS:
            t = np.clip(z / high, 0, 1.2)
            ox, oy = x + vx + lx * t**2, y - vz - lz * t**2
            dist = np.hypot(ox, oy)
            inward = ox * n[:, 0] + oy * n[:, 1] < 0
            out = geo.blend(out, np.array(RUST), (dist < r * 1.2) * geo.step(0.72, 1.0, z / high + 0.15 * wide) * 0.5)
            out = np.where(((dist < mouth * 1.4) & inward & (z < high + 0.3) & (z > high - 3.4))[:, None], np.array((0.13, 0.11, 0.1)) + 0.25 * np.clip((z - high + 0.5)[:, None], 0, 1), out)
        return out

    return geo.paint(ob, fn)


def levels(tree):
    """Water level of every pool, measured on the finished rock: 0.18 below the lowest point of the lip beside the outlets."""
    out = []
    for i, (px, pz, r, top, _) in enumerate(POOLS):
        tops = []
        for q in range(72):
            a = q / 72 * TAU
            if float(outlet(i, np.array([a]))[0]) > 0.02:
                continue
            e = shore(i, a, -0.15)
            hits = [tree.ray_cast(V((-px + math.cos(a) * (e + t), pz + math.sin(a) * (e + t), 12)), -UP, 30)[0] for t in (-0.25, -0.15, -0.05, 0.05, 0.15, 0.25)]
            tops.append(max(h.z for h in hits if h))
        out.append(LEVEL[i])
        gap = min(tops) - LEVEL[i]
        print("LEVEL pool", i + 1, "water", LEVEL[i], "lowest lip", round(gap, 2), "above it", "" if 0.145 <= gap <= 0.255 else "ERROR set LEVEL to %.2f" % (min(tops) - 0.19))
    return out


def tones_of(i):
    """Water from the middle to the shore."""
    iron = mix(ALGAE, OCHRE, 0.35)
    return [mix(c, iron, TINT[i] * w) for c, w in ((DEEP, 0.15), (mix(DEEP, MIDDLE, 0.5), 0.25), (mix(MIDDLE, SHALLOW, 0.25), 0.4), (mix(SHALLOW, CREAM, 0.15), 0.35))]


def water_sheets(tree):
    sheets, level = [], levels(tree)
    for i, (px, pz, r, top, deep) in enumerate(POOLS):
        z, n, tones = level[i], 26, tones_of(i)
        bank = []  # every few degrees: where the rock rises out of the water and where it drops below it again
        for q in range(n * 4):
            a = q / n / 4 * TAU
            here, rise, fall = 0.4, None, None
            end = shore(i, a, 0.0)
            while here < end + 1.0:
                hit = tree.ray_cast(V((-px + math.cos(a) * here, pz + math.sin(a) * here, 12)), -UP, 30)[0]
                dry = hit is not None and hit.z > z + 0.02
                if dry and rise is None:
                    rise = here
                if rise is not None and not dry:
                    fall = here - 0.03
                    break
                here += 0.03
            gap = float(outlet(i, np.array([a]))[0]) > 0.02
            bank.append((end, end + 0.1) if rise is None or gap and rise > end else (rise, here if fall is None else fall))
        rims = [min(bank[4 * q][0] + 0.08, sum(bank[4 * q]) / 2) for q in range(n)]
        for _ in range(60):  # the straight pieces between the points stay on the lip, too
            bad = 0
            for q in range(4 * n):
                j, u = q // 4, (q % 4) / 4
                turn = TAU / n
                one, two = rims[j], rims[(j + 1) % n]
                far = one * two * math.sin(turn) / (one * math.sin(u * turn) + two * math.sin((1 - u) * turn))
                much = 0.02 if far < bank[q][0] else -0.02 if far > bank[q][1] else 0
                bad += bool(much)
                for m, w in ((j, 1 - u), ((j + 1) % n, u)):
                    rims[m] = min(max(rims[m] + much * w, bank[4 * m][0]), bank[4 * m][1])
            if not bad:
                break
        print("LEVEL pool", i + 1, "border points off the lip:", bad, "of", 4 * n)
        verts, colors = [V((-px, pz, z))], [tones[0]]
        for j, t in enumerate((0.5, 0.84, 1.0)):
            for q in range(n):
                a = q / n * TAU
                verts.append(V((-px + math.cos(a) * rims[q] * t, pz + math.sin(a) * rims[q] * t, z)))
                sway = 0.5 + 0.5 * math.sin(2 * a + i) * math.cos(a * 3 + 2 * i)
                colors.append(mix(tones[j + 1], tones[max(j, 0)], 0.3 * sway))
        faces = [(0, 1 + q, 1 + (q + 1) % n) for q in range(n)]
        for j in (0, 1):
            for q in range(n):
                w, m = (q + 1) % n, 1 + j * n
                faces += [(m + q, m + n + q, m + n + w), (m + q, m + n + w, m + w)]
        open_ = [float(outlet(i, np.array([q / n * TAU]))[0]) > 0.0 for q in range(n)]
        fold = {}
        for q in range(n):  # at an outlet the sheet folds down onto the sill, so that nobody looks under it
            if open_[q] or open_[q - 1] or open_[(q + 1) % n]:
                a, far = q / n * TAU, rims[q] + 0.14
                hit = tree.ray_cast(V((-px + math.cos(a) * far, pz + math.sin(a) * far, z + 2)), -UP, 30)[0]
                fold[q] = len(verts)
                verts.append(V((-px + math.cos(a) * far, pz + math.sin(a) * far, max(min(hit.z if hit else z, z) - 0.04, z - 0.6))))
                colors.append(tones[2])
        faces += [(1 + 2 * n + q, fold[q], fold[(q + 1) % n], 1 + 2 * n + (q + 1) % n) for q in fold if (q + 1) % n in fold]
        sheets.append(make(verts, faces, MIDDLE, colors, face_out=UP))

    def film(line, widths, start, stop, tones, seed):
        """A thin skin of water: sampled from the rock, smoothed, arched across and sunk into the rock at both sides."""
        across = (-0.5, -0.28, 0.0, 0.28, 0.5)
        sides, rows = [], []
        for j, c in enumerate(line):
            way = (V(line[min(j + 1, len(line) - 1)]) - V(line[max(j - 1, 0)])).normalized()
            sides.append(V((-way.y, way.x, 0)))
        for c, side, w in zip(line, sides, widths):
            row = []
            for s in across:
                q = V((c[0], c[1], 0)) + side * s * w
                hit = tree.ray_cast(V((q.x, q.y, start + 0.9)), -UP, 30)[0]
                row.append([q.x, q.y, max(hit.z if hit else stop, stop - 0.12)])
            rows.append(row)
        rock = [[p[2] for p in row] for row in rows]
        for _ in range(2):  # no corner of the rock shows through, but the water does not copy every one
            new = [[p[2] for p in row] for row in rows]
            for j in range(1, len(rows) - 1):
                for m in range(5):
                    near = [rows[j - 1][m][2], rows[j + 1][m][2], rows[j][max(m - 1, 0)][2], rows[j][min(m + 1, 4)][2]]
                    new[j][m] = max(rock[j][m], 0.4 * rows[j][m][2] + 0.6 * sum(near) / 4)
            for j, row in enumerate(new):
                for m, value in enumerate(row):
                    rows[j][m][2] = value
        for _ in range(4):  # lifted wherever the rock stands above the skin between two points
            for j in range(len(rows) - 1):
                for m in range(4):
                    four = [rows[j][m], rows[j][m + 1], rows[j + 1][m], rows[j + 1][m + 1]]
                    short = 0
                    for u, w in ((0.5, 0.5), (0.5, 0.0), (0.0, 0.5), (0.5, 1.0), (1.0, 0.5)):
                        part = [(1 - u) * (1 - w), (1 - u) * w, u * (1 - w), u * w]
                        q = [sum(t * p[c] for t, p in zip(part, four)) for c in range(3)]
                        hit = tree.ray_cast(V((q[0], q[1], start + 0.9)), -UP, 30)[0]
                        if hit and hit.z > stop - 0.05:
                            short = max(short, hit.z - q[2])
                    if short > 0.01:
                        for p in four:
                            p[2] += min(short, 0.3) * 0.6
        verts, colors, count = [], [], 0
        for j, row in enumerate(rows):
            before, after = rows[max(j - 1, 0)], rows[min(j + 1, len(rows) - 1)]
            along = V(after[2]) - V(before[2])
            normal = sides[j].cross(along)
            normal = (normal if normal.z > 0 else -normal).normalized()
            for m, (s, p) in enumerate(zip(across, row)):
                lift = (-0.05, 0.06, 0.1, 0.06, -0.05)[m]
                v = V(p) + normal * lift
                if j and v.z < stop - 0.05:  # ends just below the surface it falls into, no sheet lies under it
                    last = verts[-5]
                    v = last.lerp(v, min(max((last.z - stop + 0.05) / max(last.z - v.z, 1e-4), 0.0), 1.0))
                if j == 0:
                    v.z = start - 0.03
                v.z = min(v.z, start + (0.0 if m in (0, 4) else 0.03))  # water does not climb over the lip
                verts.append(v)
                steep = 1 - normal.z
                streak = 0.5 + 0.5 * math.sin(s * 9 + seed * 2 + 0.25 * j)
                c = mix(tones[1], tones[2], min(0.25 + steep * 0.6, 1))
                c = mix(c, tones[3], (0.75, 0.25, 0.0, 0.25, 0.75)[m])
                colors.append(mix(c, geo.FOAM, 0.22 * streak * steep * (m in (1, 2, 3)) + (0.22 if p[2] < stop + 0.25 and j > 2 and stop > -3 else 0)))
            count += 1
            if sorted(p[2] for p in row)[2] <= stop - 0.02:
                break
        faces = [(5 * j + m, 5 * j + m + 1, 5 * j + m + 6, 5 * j + m + 5) for j in range(count - 1) for m in range(4)]
        return make(verts, faces, MIDDLE, colors, face_out=UP)

    for n_, (a_, b_, wide) in enumerate(SPILLS):
        a, b = POOLS[a_], POOLS[b_]
        angle = math.atan2(b[1] - a[1], -(b[0] - a[0]))
        way = V((math.cos(angle), math.sin(angle), 0))
        side = V((-way.y, way.x, 0))
        e = shore(a_, angle, 0.0)
        steps = (-0.22, 0.0, 0.16, 0.34, 0.56, 0.82, 1.12, 1.46, 1.84, 2.26, 2.7, 3.2)
        line = [tuple((V((-a[0], a[1], 0)) + way * (e + t) + side * 0.1 * math.sin(t * 2.1 + n_) * max(t, 0))[:2]) for t in steps]
        sheets.append(film([(*q, 0) for q in line], [wide * max(1.0, e / a[2]) * (1.2 + 0.1 * max(t, 0)) for t in steps], level[a_], level[b_], tones_of(b_), n_))
    out = shore(7, 0.15, 0.0)
    path = [(-(-8.7 - math.cos(0.15) * (out + t)), 1.6 + math.sin(0.15) * (out + t), 0) for t in (-0.22, 0.1)] + [(-x, z, 0) for x, z in RUNNEL[2:]]
    path = k.curve([(p[0], p[1], 0) for p in path], 4)
    sheets.append(film([(p[0], p[1], 0) for p in path], [1.4 + 0.03 * j for j in range(len(path))], level[7], 91.4 - ORIGIN[1], tones_of(5), 9))
    for ob in sheets:
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return sheets


def sinter_stones(tree, spots):
    out = []
    for i, (rx, rz, w) in enumerate(spots):
        h = tree.ray_cast(V((-rx, rz, 9)), -UP, 30)[0]
        if h is None:
            print("WARN stone beside the lime", rx, rz)
            continue
        out.append(qh_stone((-rx, rz, h.z - 0.06 * w), (w, w * 0.8, w * 0.55), i + 5, mix(OCHRE, BONE, 0.25 + 0.15 * (i % 3))))
    return out


def qh_stone(at_, size, seed, tone=None, **more):
    """geology.piece comes out inside-out about every second time."""
    ob = geo.piece(at_, size, seed, tone=tone, **{"corners": 3, **more})
    middle = sum((v.co for v in ob.data.vertices), V()) / len(ob.data.vertices)
    if sum(p.normal.dot(p.center - middle) * p.area for p in ob.data.polygons) < 0:
        ob.data.flip_normals()
    return ob


AIM = 4100
LOW, HIGH = (-16.4, -14.6, -7.8), (17.2, 13.6, 7.3)


def spare(ob, triangles, weight):
    """Fewer triangles, but not where `weight(points)` is near 1."""
    group = ob.vertex_groups.new(name="Keep")
    for v, w in zip(ob.data.vertices, weight(geo.places(ob))):
        group.add([v.index], float(1 - 0.95 * min(max(w, 0.0), 1.0)), "REPLACE")
    k._select([ob])
    ob.data.calc_loop_triangles()
    m = ob.modifiers.new("Less", "DECIMATE")
    m.ratio = triangles / len(ob.data.loop_triangles)
    m.vertex_group, m.vertex_group_factor = "Keep", 4.0  # weight 0 would lock a point, low weights only make it dear
    bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


def worth(p):
    """Where the eye needs the points: the lips and the strip where the lime ends."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    out = 0.35 * np.exp(-((apron(x, y) / 1.0) ** 2)) * (z > under(x, y) - 0.7)
    for i, (_, _, _, top, _) in enumerate(POOLS):
        far = beside(i, x, y)
        out = np.maximum(out, (np.abs(far + 0.12) < 0.35) * (np.abs(z - top) < 0.4) * 1.0)
    for vx, vz, _, high, mouth, lx, lz in VENTS:  # the mouths of the spouts
        out = np.maximum(out, 0.9 * (np.hypot(x + vx + lx, y - vz - lz) < mouth * 2.4) * (z > high - 1.7))
    return out * (z > under(x, y) - 1.0)


def crumbs(tree):
    """Broken lime along the border, half sunk."""
    rng, out = random.Random(5), []
    for _ in range(3000):
        x, y = rng.uniform(-13.5, 15), rng.uniform(-12.5, 11.5)
        far = float(apron(np.array([x]), np.array([y]))[0])
        wx, wz = ORIGIN[0] - x, ORIGIN[2] + y
        if not -1.5 < far < 0.9 or under(x, y) < -4 or road_gap(wx, wz) < 3.3 or math.hypot(wx - SELLER[0], wz - SELLER[1]) < 3.2 or any(math.hypot(x - a, y - b) < 1.7 for a, b in out):
            continue
        out.append((x, y))
        if len(out) == 20:
            break
    parts = []
    for i, (x, y) in enumerate(out):
        w = (0.8, 0.36, 0.55, 0.3, 0.45)[i % 5] * rng.uniform(0.85, 1.15)
        tone = mix(mix(OCHRE, BONE, rng.uniform(0.1, 0.7)), SLATE, rng.uniform(0.25, 0.75))
        parts.append(qh_stone((x, y, float(under(x, y)) + w * 0.02), (w, w * rng.uniform(0.6, 0.9), w * 0.62), i + 40, tone, corners=2))
    return parts


def sinter_terrace(cell=0.14):
    clay = geo.Clay(LOW, HIGH, cell)
    d = terrace_field(clay.p)
    drop = lambda c: c[:, 2] < under(c[:, 0], c[:, 1]) - SKIRT
    ob = geo.calm(spare(clay.mesh(d, 10**9, drop, 1, 0.0005, name="Sinter"), AIM, worth))
    terrace_colours(ob)
    tree = k._tree_of(ob)
    sheets = water_sheets(tree)
    stones = sinter_stones(tree, ((8.4, -2.4, 0.8), (-3.0, -7.6, 1.1), (-4.1, -7.0, 0.55), (-1.9, 7.2, 0.85), (-1.1, 7.7, 0.45), (8.9, 5.9, 0.6), (-7.4, 5.4, 0.7))) + crumbs(tree)
    ob = k.finish(k.keep([ob] + stones, "Sinter"), shade=0.55, shade_color=(0.5, 0.42, 0.4), light=0.03, ground=0.0, reach=1.6, mottled=0.03, smooth_angle=42)
    known = ROOT / "world" / "anchors" / "sinter.json"
    if known.exists() and "--facts" not in sys.argv:  # anchors and boxes stay as they are in the game
        ANCHORS["sinter_terrace"] = json.loads(known.read_text(encoding="utf-8"))["sinter_terrace"]
        check_boxes(tree, ANCHORS["sinter_terrace"]["colliders"])
    else:
        terrace_facts(tree)
    return {"sinter": ob, "water": k.keep(sheets, "Water")}


def tilt_box(x, y, top, sx, sy, thick, slope_x=0.0, slope_y=0.0, walk=True, yaw=0.0):
    """Box with its top in a plane (Blender slopes) through (x, y, top)."""
    n = V((slope_x, slope_y, 1)).normalized()  # Roblox: X = -x, Z = y; normal = (-(-slope_x)...)
    nr = V((slope_x, 1, -slope_y)).normalized()
    turn = (math.degrees(math.atan2(nr.z, nr.y)), yaw, -math.degrees(math.asin(nr.x)))
    middle = V((-x, top, y)) - nr * thick / 2
    return {"at": [round(v, 2) for v in middle], "size": [round(sx, 2), round(thick, 2), round(sy, 2)], "turn": [round(t, 1) + 0.0 for t in turn], "walk": walk}


def check_boxes(tree, boxes):
    """How far the feet are above (+) or below (-) the visible surface."""
    away = []
    for x in np.arange(-11, 13, 0.5):
        for y in np.arange(-10, 10, 0.5):
            if apron(np.array([x]), np.array([y]))[0] < 0.8 or any(math.hypot(x + v[0], y - v[1]) < v[2] * 1.3 for v in VENTS):
                continue
            seen = tree.ray_cast(V((x, y, 12)), -UP, 30)[0]
            best = float(under(x, y))
            for b in boxes:
                m = Matrix.Rotation(math.radians(b["turn"][1]), 3, "Y") @ Matrix.Rotation(math.radians(b["turn"][0]), 3, "X") @ Matrix.Rotation(math.radians(b["turn"][2]), 3, "Z")
                up = m @ V((0, 1, 0))
                c = V(b["at"]) + up * b["size"][1] / 2
                h = c.y - ((-x - c.x) * up.x + (y - c.z) * up.z) / up.y
                q = m.transposed() @ (V((-x, h, y)) - c)
                if abs(q.x) <= b["size"][0] / 2 and abs(q.z) <= b["size"][2] / 2:
                    best = max(best, h)
            if seen:
                away.append(best - seen.z)
    print("TOTAL feet over the surface:", [round(float(v), 2) for v in np.percentile(away, (1, 5, 25, 50, 75, 95, 99))], "boxes", len(boxes))


def terrace_facts(tree):
    boxes = []
    for gx in np.arange(-10.5, 12, 4.2):  # skin of lime on the ground
        for gy in np.arange(-8.4, 9, 4.2):
            pts = np.array([(gx + a, gy + b) for a in (-1.8, 0, 1.8) for b in (-1.8, 0, 1.8)], np.float32)
            if (apron(pts[:, 0], pts[:, 1]) > 0.5).sum() < 7:
                continue
            h = under(pts[:, 0], pts[:, 1]) + 0.36
            m = np.linalg.lstsq(np.c_[pts - (gx, gy), np.ones(9)], h, rcond=None)[0]
            if all(math.hypot(gx + p[0], gy - p[1]) < p[2] * 0.6 for p in POOLS[:1]):
                continue
            boxes.append(tilt_box(gx, gy, m[2], 4.25 * math.hypot(1, m[0]), 4.25 * math.hypot(1, m[1]), 0.8, m[0], m[1]))
    for i, (x, z, r, top, deep) in enumerate(POOLS):  # one wades in the pools; below the lip two steps down the flank
        base = float(under(-x, z)) - 0.5
        for low, wide in ((top - deep * 0.72, r * 1.66), (top - 1.0, r * 1.62 + 1.1), (top - 2.2, r * 1.62 + 2.3), (top - 3.4, r * 1.62 + 3.4)):
            if low - base < 0.7:
                continue
            for yaw in (0, 45):
                boxes.append({"at": [x, round((low + base) / 2, 2), z], "size": [round(wide, 2), round(low - base, 2), round(wide, 2)], "turn": [0.0, float(yaw + 11 * i % 45), 0.0], "walk": True})
    for i, (x, z, r, high, mouth, lx, lz) in enumerate(VENTS):
        boxes.append({"at": [round(x + lx * 0.3, 2), round(high / 2 - 0.3, 2), round(z + lz * 0.3, 2)], "size": [round(r * 1.25, 2), round(high, 2), round(r * 1.25, 2)], "turn": [0.0, 20.0 * i, 0.0], "walk": False})
    check_boxes(tree, boxes)
    anchors = {f"steam_{i + 1}": {"at": [round(v[0] + v[5], 2), round(v[3] - 0.2, 2), round(v[1] + v[6], 2)]} for i, v in enumerate(VENTS)}
    anchors |= {f"pool_{i + 1}": {"at": [p[0], round(p[3] - 0.15, 2), p[1]]} for i, p in enumerate(POOLS)}
    end = RUNNEL[-2]
    anchors |= {"runnel": {"at": [end[0], round(float(under(-end[0], end[1])) + 0.3, 2), end[1]], "yaw": 90.0}, "view": {"at": [12.5, round(float(under(-12.5, 6.5)), 2), 6.5], "yaw": 62.0}}
    ANCHORS["sinter_terrace"] = {"anchors": anchors, "colliders": boxes, "note": "Made for one place only: x 227, y 95.9, z -265, yaw 0, scale 1. The crust follows the measured ground there and ends below it. Steam out of steam_1 (largest), steam_2, steam_3 (small), straight up. One wades in the pools."}


def sinter_terrace_far():
    clay = geo.Clay((-13.5, -12.5, -6.2), (15.0, 12.0, 7.0), 0.34)
    flat_x, flat_y = clay.p[:, :, 0, 0], clay.p[:, :, 0, 1]
    skin = under(flat_x, flat_y) - 0.7 + 0.95 * geo.step(-0.8, 1.2, apron(flat_x, flat_y))
    d = (clay.p[..., 2] - skin[:, :, None]) * 0.8
    for i, pool in enumerate(POOLS):
        far = beside(i, flat_x, flat_y)[:, :, None]
        d = np.minimum(d, np.maximum(far - 0.6 * np.clip(pool[3] + 0.1 - clay.p[..., 2], 0, 9), clay.p[..., 2] - pool[3] - 0.1))
    ob = geo.calm(clay.mesh(d, 238, lambda c: c[:, 2] < under(c[:, 0], c[:, 1]) - 0.45, 1, 0.02, name="Far"))
    terrace_colours(ob)
    parts = [ob]
    for i, (px, pz, r, top, _) in enumerate(POOLS):
        ring = [V((-px + math.cos(a) * shore(i, a, -0.3), pz + math.sin(a) * shore(i, a, -0.3), top + 0.16)) for a in (q / 7 * TAU + i for q in range(7))]
        parts.append(make(ring, [tuple(range(7))], MIDDLE, [mix(mix(MIDDLE, DEEP, 0.55), ALGAE, TINT[i] * 0.3)] * 7, face_out=UP))
    for vx, vz, r, high, mouth, lx, lz in VENTS:
        rows = [V((-vx - lx * t * t + math.cos(a) * w, vz + lz * t * t + math.sin(a) * w, z_)) for t, w, z_ in ((0, r * 1.1, -0.7), (1, mouth * 1.6, high)) for a in (q / 6 * TAU for q in range(6))]
        parts.append(make(rows, [(q, (q + 1) % 6, 6 + (q + 1) % 6, 6 + q) for q in range(6)] + [tuple(range(6, 12))], OCHRE, [BONE] * 6 + [mix(OCHRE, RUST, 0.5)] * 6))
    return {"far": k.finish(k.keep(parts, "Far"), shade=0.35, shade_color=(0.5, 0.42, 0.4), light=0.03, ground=0, reach=2.5, mottled=0.02, smooth_angle=45)}


# ---------------------------------------------------------------- crusted patches

def patch(seed, half, basins, plates, stones, tufts, cone=None):
    """A dried-up spring: a skin of lime with a ragged border, small empty basins, lifted plates at one end, stones and straw."""
    rng = random.Random(seed)
    clay = geo.Clay((-half[0] * 1.95, -half[1] * 2.1, -1.5), (half[0] * 1.95, half[1] * 2.1, 1.3 if not cone else cone[3] + 0.3), 0.1)
    p = clay.p
    x, y, z = p[..., 0], p[..., 1], p[..., 2]

    def inner(x, y):
        q = flat(x, y)
        return (1 - np.sqrt((x / half[0]) ** 2 + (y / half[1]) ** 2)) * min(half) + 1.1 * geo.noise(q, 1.9, seed) + 0.65 * geo.noise(q, 0.9, seed + 1)

    fx, fy = x[:, :, 0], y[:, :, 0]
    edge = inner(fx, fy)
    top = 0.17 * geo.step(-0.2, 1.3, edge) - 0.5 * np.clip(-edge, 0, 3) + 0.05 * geo.noise(flat(fx, fy), 0.7, seed + 2)
    bits = []
    for _ in range(900):  # scraps in front of the border
        q = (rng.uniform(-half[0] * 1.5, half[0] * 1.5), rng.uniform(-half[1] * 1.5, half[1] * 1.5))
        if -1.3 < float(inner(np.array([q[0]]), np.array([q[1]]))[0]) < -0.45 and all(math.hypot(q[0] - b[0], q[1] - b[1]) > 2.0 for b in bits):
            bits.append(q)
        if len(bits) == 2:
            break
    d = (z - np.maximum(top, -1.45)[:, :, None]) * 0.8
    used = 24 * len(plates) + 24 * len(stones) + 16 * len(bits) + 84 * len(basins) + (52 if cone else 0)

    def worth_(q):
        out = 0.3 * np.exp(-((inner(q[:, 0], q[:, 1]) / 0.8) ** 2))
        return out * (q[:, 2] > -0.6)

    ob = geo.calm(spare(clay.mesh(d, 10**9, lambda c: c[:, 2] < -1.1, 0, 0.0005, name="Patch"), (385 if cone is None else 369) - used, worth_))

    def fn(q, n):
        far = inner(q[:, 0], q[:, 1]) + 0.35 * geo.noise(q, 0.8, seed + 20)
        out = geo.blend(np.array(BONE), np.array(CREAM), np.clip(0.5 + geo.noise(q, 1.2, seed + 9), 0, 1))
        out = geo.blend(out, np.array(OCHRE), np.clip(geo.step(1.7, 0.6, far) * 0.8 + 0.5 * geo.noise(q, 1.5, seed + 4), 0, 0.85))
        out = geo.blend(out, np.array(RUST), geo.step(1.3, 0.6, far) * 0.5 * (q[:, 2] < 0.35))
        out = geo.blend(out, np.array(SLATE) * (1 + 0.1 * geo.noise(q, 0.6, seed + 30)[:, None]), np.maximum(geo.step(0.3, -0.35, far) * (q[:, 2] < 0.45), geo.step(-0.06, -0.26, q[:, 2])))
        return out

    parts = [geo.paint(ob, fn)]
    ground = k._tree_of(ob)
    for bx, by, r, high in basins:  # an empty basin: foot, worn lip, hollow
        n, rows, tones = 12, [], (mix(OCHRE, SLATE, 0.35), CREAM, mix(BONE, OCHRE, 0.5), mix(RUST, ALGAE, 0.4))
        for j, (wide, up_) in enumerate(((1.75, 0), (1.14, 1), (0.98, 0.8), (0.72, 0))):
            for q in range(n):
                a = q / n * TAU
                w = r * wide * (1 + 0.16 * math.sin(2 * a + bx) + 0.1 * math.sin(3 * a + seed) + rng.uniform(-0.04, 0.04))
                worn = float(geo.step(-0.5, 0.9, np.array(math.sin(a + seed * 1.3) + 0.35 * math.sin(3 * a + seed))))
                x_, y_ = bx + math.cos(a) * w, by + math.sin(a) * w
                hit = ground.ray_cast(V((x_, y_, 3)), -UP, 6)[0]
                base = hit.z if hit else -0.3
                rows.append(V((x_, y_, base - 0.1 if j == 0 else 0.17 if j == 3 else max(base, 0.1) + 0.05 + high * up_ * worn * rng.uniform(0.85, 1.1))))
        rows.append(V((bx, by, 0.15)))
        faces = [(j * n + q, j * n + (q + 1) % n, (j + 1) * n + (q + 1) % n, (j + 1) * n + q) for j in range(3) for q in range(n)] + [(3 * n + q, 3 * n + (q + 1) % n, 4 * n) for q in range(n)]
        parts.append(make(rows, faces, OCHRE, [mix(t, OCHRE, 0.35 * (q % 4 == 1)) for t in tones for q in range(n)] + [mix(RUST, SLATE, 0.5)], face_out=UP))
    if cone:  # a spout that went dry
        cx, cy, r, h = cone
        rows = [V((cx + 0.16 * z_ + math.cos(a) * w * (1 + 0.14 * math.sin(2 * a + 1)), cy + math.sin(a) * w, z_ + 0.16 * math.sin(a + 2) * (z_ > 0.9))) for w, z_ in ((r * 1.15, -0.1), (r * 0.62, h * 0.45), (r * 0.42, h), (r * 0.22, h * 0.55)) for a in (q / 8 * TAU for q in range(8))]
        faces = [(8 * j + q, 8 * j + (q + 1) % 8, 8 * j + 8 + (q + 1) % 8, 8 * j + 8 + q) for j in range(3) for q in range(8)] + [tuple(range(24, 32))]
        parts.append(make(rows, faces, OCHRE, [mix(t, RUST, 0.4 * (q % 3 == 0)) for t in (mix(OCHRE, SLATE, 0.3), BONE, CREAM, (0.13, 0.11, 0.1)) for q in range(8)], face_out=UP))
    for i, (px, py, size, lift) in enumerate(plates):  # thin sheets that dried, broke and curled up
        n = 5
        while True:  # slides towards the middle until it lies on the lime
            hits = [ground.ray_cast(V((px + ex * size * 0.7, py + ey * size * 0.7, 3)), -UP, 6)[0] for ex, ey in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
            if all(hits) and min(h.z for h in hits) > 0.0 or math.hypot(px, py) < 0.3:
                break
            px, py = px * 0.93, py * 0.93
        rest = max(h.z for h in hits if h) + 0.02 + 0.1 * i
        turn, tone = rng.uniform(0, TAU), mix(CREAM, BONE, rng.uniform(0, 1))
        corners = [f.polar(turn + q / n * TAU + rng.uniform(-0.25, 0.25)) * size * rng.uniform(0.75, 1.2) for q in range(n)]
        slope = f.polar(turn + 1.0) * lift
        up = [V((px + c.x, py + c.y, rest + 0.06 + c.dot(slope))) for c in corners]
        low = [p_ - UP * 0.24 for p_ in up]
        mid = V((px, py, rest + 0.03))
        parts.append(make([mid] + up + low + [mid - UP * 0.24], [(0, 1 + q, 1 + (q + 1) % n) for q in range(n)] + [(1 + q, 1 + n + q, 1 + n + (q + 1) % n, 1 + (q + 1) % n) for q in range(n)] + [(2 * n + 1, 1 + n + (q + 1) % n, 1 + n + q) for q in range(n)], tone,
                          [tone] + [mix(tone, CREAM, 0.5)] * n + [OCHRE] * n + [RUST]))
    for i, (sx, sy, size) in enumerate(stones):
        parts.append(qh_stone((sx, sy, size[2] * 0.12), size, seed * 10 + i, mix(geo.STONE, BONE, 0.35 if i else 0.1), corners=3))
    for i, (bx, by) in enumerate(bits):
        w = (0.6, 0.4, 0.5, 0.35)[i % 4]
        parts.append(qh_stone((bx, by, -0.24), (w, w * 0.75, w * 1.2), seed * 20 + i, mix(mix(OCHRE, BONE, 0.5), SLATE, 0.3 + 0.15 * i), corners=1))
    leaves = f.Skin(seed)
    straw = (mix(C["earth"], C["canvas"], 0.3), rgb(150, 132, 84), rgb(196, 178, 122))
    for tx, ty, high, blades in tufts:
        for i in range(blades):
            a = i * 2.4 + rng.uniform(-0.3, 0.3)
            way = f.polar(a)
            h = high * rng.uniform(0.6, 1.1)
            at_ = V((tx, ty, -0.15)) + way * 0.13 * (i % 3)
            leaves.strip([at_ - UP * 0.4, at_ + UP * h * 0.6 + way * h * 0.16, at_ + UP * h * (0.85 if i % 4 else 0.5) + way * h * 0.62], f.polar(a + 1.57), 0.13, straw, way * 0.5 + UP, soft=0)
    ob = k.finish(k.keep(parts, "Sinter"), shade=0.5, shade_color=(0.5, 0.42, 0.4), light=0.03, ground=0.0, reach=0.7, mottled=0.05, smooth_angle=36)
    grass = k.finish(k.keep([leaves.object("Straw")], "Straw"), shade=0.25, shade_color=(0.5, 0.45, 0.4), light=0.0, ground=0.1, reach=0.4, mottled=0.05, smooth_angle=60)
    return {"sinter": ob, "grass": grass}


def sinter_patch_a():
    ANCHORS["sinter_patch_a"] = {"anchors": {}, "colliders": [], "note": "Lies on the ground, 0.3 high, no boxes. Skirt reaches 0.4 below."}
    return patch(3, (3.5, 2.5), ((-0.7, 0.1, 1.3, 0.24),), ((1.75, -0.45, 0.7, 0.26), (2.5, 0.35, 0.5, 0.35)), ((2.3, 1.5, (1.3, 1.0, 0.95)), (-2.8, -1.0, (0.75, 0.6, 0.5))), ((-2.6, 1.3, 1.35, 9), (2.9, 0.5, 1.0, 7), (-0.4, -2.2, 0.85, 6)))


def sinter_patch_b():
    ANCHORS["sinter_patch_b"] = {"anchors": {"steam": {"at": [-1.1, 0.95, 0.3]}}, "colliders": [], "note": "Like sinter_patch_a, with a spout that went dry; a thin wisp of steam may come from it."}
    return patch(8, (3.2, 2.6), ((-1.2, 0.7, 0.85, 0.2),), ((0.3, -1.35, 0.62, 0.28),), ((-2.5, -1.3, (1.5, 1.1, 0.9)), (-1.7, -2.1, (0.6, 0.55, 0.45))), ((-2.8, 0.6, 1.2, 8), (2.6, -1.2, 1.1, 8)), (1.2, 0.4, 1.05, 1.1))


# ---------------------------------------------------------------- rock for the edge

def rim_rocks(name, seed, strata, blocks, stones, cracks=()):
    """Jointed blocks along the edge of the plateau. Front (-Y) hangs over and runs back into the slope below. Origin: edge, ground level.
    blocks: x, front, half width, yaw, top, back, height where the overhang begins, how far it goes back per stud down."""
    def field(p):
        h, d = strata.height(p), None
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        for i, (bx, front, half, yaw, top, back, nose, under_) in enumerate(blocks):
            rng = random.Random(seed * 13 + i)
            b = math.radians(yaw)
            u, v = np.array((math.cos(b), math.sin(b))), np.array((math.sin(b), -math.cos(b)))
            at_ = lambda s, t, z_: (bx + u[0] * s - v[0] * t, front + u[1] * s - v[1] * t, z_)  # along the front, into the slope
            side = rng.choice((-1, 1))
            planes = [((*v, rng.uniform(-0.05, 0.1)), at_(0, 0, 0)), ((*v, -under_), at_(0, 0.25, nose)), ((*u, rng.uniform(0.0, 0.12)), at_(half, 0, 0)), ((*-u, rng.uniform(0.0, 0.12)), at_(-half, 0, 0)),
                      ((*-v, 0.5), at_(0, back - front, 0)), ((rng.uniform(-0.12, 0.12), -0.1, 1), at_(0, 0, top)), ((*(u * side * 0.75 + v * 0.66), 0.12), at_(side * half * 0.75, 0, 0)),
                      ((*(-u * side * 0.6 + v * 0.3), 0.8), at_(-side * half * 0.75, 0, top))]
            e = geo.hew(p, planes, 0.06)
            d = e if d is None else np.minimum(d, e)
        wide = max(abs(b_[0]) + b_[2] for b_ in blocks) - 1.0
        d = np.minimum(d, geo.hew(p, [((0.1, -1, 0.12), (0, -0.9, -1)), ((1, -0.35, 0.2), (wide, 0, -1)), ((-1, -0.35, 0.2), (-wide, 0, -1)), ((0.04, -0.05, 1), (0, 0, 0.1)), ((0, 1, 0.5), (0, 2.6, 0))], 0.06))  # the ledge they stand on
        d = d + strata.eaten(p, h, 0.1) + strata.blocks(x + 0.35 * y, h, (2.2, 5.0), 0.25)
        for values in cracks:
            d = geo.fissure(d, p, *values)
        return np.maximum(d, -4.9 - z)

    hidden = lambda c: (c[:, 2] < -4.7) | ((c[:, 1] > 1.9) & (c[:, 2] < -1.0))
    loose = lambda: [qh_stone(at_, size, seed * 9 + i, mix(geo.SIDE, geo.TOP, 0.3), turn=turn, corners=5) for i, (at_, size, turn) in enumerate(stones)]
    ob = geo.quarry(field, strata, (-8.4, -5.2, -4.9), (8.4, 5.0, 3.6), 0.13, 890 - 26 * len(stones), hidden, seed, None, loose, reach=2.6)
    boxes = []
    for bx, front, half, yaw, top, back, nose, under_ in blocks:
        b, deep = math.radians(yaw), (back - front) * 0.78
        boxes.append(qv.collider((bx - math.sin(b) * (deep / 2 + 0.15), front + math.cos(b) * (deep / 2 + 0.15), (top + nose) / 2 - 0.35), (half * 1.8, deep, top - nose + 0.5), (0, yaw, 0), walk=True))
    ANCHORS[name] = {"anchors": {"top": {"at": [round(-blocks[0][0], 2), blocks[0][4], round(blocks[0][1] + 1.5, 2)]}}, "colliders": boxes,
                     "note": "Front (-Z) hangs over the edge, origin on the ground at the edge. Open at the bottom (4.9 below the origin) and behind: both stand in the ground."}
    return {"rock": ob}


def rim_rocks_a():
    strata = geo.Strata(-7, [(4.1, 0.3, 0), (1.4, 0.75, 0), (0.4, 1.0, 1), (2.9, 0.0, 0), (0.25, 0.35, 0), (9, 0.05, 0)], (-5, 6), 3, [(1.6, 0.06, 0.6)], 1.0, 0.8)
    blocks = [(-4.0, -3.4, 2.2, -10, 2.1, 3.0, -0.9, 0.8), (0.1, -2.2, 2.1, 7, 1.2, 3.2, -1.6, 0.55), (4.0, -3.7, 2.0, 13, 1.7, 2.6, -0.5, 0.95), (6.3, -1.6, 1.3, 24, 0.6, 2.2, -1.8, 0.4), (-6.4, -1.5, 1.1, -25, 1.0, 2.2, -2.2, 0.35)]
    return rim_rocks("rim_rocks_a", 4, strata, blocks, [((0.6, 2.6, 0.9), (1.5, 1.1, 0.9), (8, 5, 25)), ((-2.2, 3.9, 0.2), (1.2, 1.0, 0.8), (0, 10, 60)), ((5.4, 2.9, 0.15), (0.9, 0.8, 0.6), (5, 0, 10))], [(-1.9, 0.05, -6, 4, 0.3, 2.4), (2.1, -0.05, -6, 4, 0.28, 2.4)])


def rim_rocks_b():
    strata = geo.Strata(-7, [(3.2, 0.4, 0), (1.9, 0.6, 0), (0.45, 1.0, 1), (2.2, -0.05, 0), (0.25, 0.4, 0), (9, 0.05, 0)], (7, 5), 9, [(-2.4, -0.05, -0.5)], 1.0, 0.8)
    blocks = [(4.0, -3.1, 2.6, 11, 2.6, 3.2, -1.2, 0.7), (0.0, -3.9, 1.8, -5, 1.1, 2.6, -0.6, 1.0), (-3.5, -2.3, 2.0, -13, 1.6, 3.0, -1.7, 0.5), (-6.0, -2.9, 1.3, -20, 0.4, 2.0, -0.9, 0.8)]
    return rim_rocks("rim_rocks_b", 7, strata, blocks, [((1.2, 3.1, 0.3), (1.7, 1.2, 0.9), (10, 4, 40)), ((-5.0, 3.1, 0.15), (1.3, 1.0, 0.7), (0, 8, 15))], [(1.6, 0.04, -6, 4, 0.3, 2.4), (-1.7, 0.05, -6, 4, 0.25, 2.4)])


# ---------------------------------------------------------------- places

PATCHES = [("sinter_patch_a", 215.5, -276.5, 20, 0.95), ("sinter_patch_a", 241.5, -250.5, 200, 0.9), ("sinter_patch_b", 232.5, -291.0, 250, 1.0), ("sinter_patch_a", 245.5, -279.5, 75, 1.1), ("sinter_patch_b", 219.0, -292.0, 340, 0.85), ("sinter_patch_b", 206.5, -291.5, 130, 1.0)]
ROCKS = [("rim_rocks_a", 226.0, -298.0, 0, 1.0), ("rim_rocks_b", 211.5, -300.0, 0, 0.95), ("rim_rocks_b", 239.5, -294.5, -25, 1.05), ("rim_rocks_a", 262.5, -284.0, -40, 1.0), ("rim_rocks_a", 250.0, -291.0, 10, 0.85)]


def slope_turn(x, z, yaw, r=2.5):
    """Pitch and roll (degrees, CFrame.fromOrientation) that lay a model on the ground."""
    h = [float(height(x + a, z + b)) for a, b in ((r, 0), (-r, 0), (0, r), (0, -r))]
    n = V((-(h[0] - h[1]) / (2 * r), 1, -(h[2] - h[3]) / (2 * r))).normalized()
    b = math.radians(yaw)
    lx, lz = n.x * math.cos(b) - n.z * math.sin(b), n.x * math.sin(b) + n.z * math.cos(b)  # into the turned frame
    return round(math.degrees(math.atan2(lz, n.y)), 1), round(-math.degrees(math.asin(lx)), 1)


def place_rows():
    rows = [{"model": "sinter_terrace", "x": ORIGIN[0], "y": ORIGIN[1], "z": ORIGIN[2], "yaw": 0}]
    for name, x, z, yaw, size in PATCHES:
        pitch, roll = slope_turn(x, z, yaw)
        rows.append({"model": name, "x": x, "y": round(float(height(x, z)), 2), "z": z, "yaw": yaw, "pitch": pitch, "roll": roll, "scale": size})
    for name, x, z, yaw, size in ROCKS:
        b = math.radians(yaw)
        inner = float(height(x + math.sin(b) * 2.2, z + math.cos(b) * 2.2))  # level of the plateau behind the edge
        rows.append({"model": name, "x": x, "y": round(inner - 0.15, 2), "z": z, "yaw": yaw, "scale": size})
    return rows


# ---------------------------------------------------------------- pictures and table

BUILD = {"sinter_terrace": (sinter_terrace, ["sinter", "water"]), "sinter_terrace_far": (sinter_terrace_far, ["far"]), "sinter_patch_a": (sinter_patch_a, ["sinter", "grass"]), "sinter_patch_b": (sinter_patch_b, ["sinter", "grass"]),
         "rim_rocks_a": (rim_rocks_a, ["rock"]), "rim_rocks_b": (rim_rocks_b, ["rock"])}
MOST = {"sinter_terrace": 5862, "sinter_terrace_far": 340, "sinter_patch_a": 446, "sinter_patch_b": 417, "rim_rocks_a": 900, "rim_rocks_b": 900}


def look(kind):
    m = bpy.data.materials.new("Look")
    m.use_nodes = True
    m.use_backface_culling = kind not in ("grass", "Land")
    tree, shader = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.12 if kind == "water" else 0.9
    shader.inputs["Specular IOR Level"].default_value = 0.5 if kind == "water" else 0.15
    node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
    node.layer_name = "Col"
    gamma.inputs[1].default_value = 2.2
    tree.links.new(node.outputs[0], gamma.inputs[0])
    out = gamma.outputs[0]
    if kind == "rock":
        grey = tree.nodes.new("ShaderNodeMix")
        grey.data_type, grey.blend_type = "RGBA", "MULTIPLY"
        grey.inputs[0].default_value = 1
        grey.inputs[7].default_value = (0.5, 0.56, 0.66, 1)
        tree.links.new(out, grey.inputs[6])
        out = grey.outputs[2]
    tree.links.new(out, shader.inputs["Base Color"])
    if kind == "water":
        shader.inputs["Alpha"].default_value = 0.75  # as Place.luau shows it
        m.surface_render_method = "BLENDED"
    return m


def to_scene(x, y, z):
    return V((-(x - ORIGIN[0]), z - ORIGIN[2], y - ORIGIN[1]))


def scene(stock, folder, shots, more_views=None, figures=(SELLER, (218.5, -256.5), (237, -285))):
    """The measured plateau with everything on its place."""
    for name, pieces in stock.items():
        for kind, ob in pieces.items():
            ob["look"] = kind
    used = []
    turn_ = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    for row in place_rows():
        r = [math.radians(row.get(q, 0)) for q in ("pitch", "yaw", "roll")]
        m = turn_ @ (Matrix.Rotation(r[1], 3, "Y") @ Matrix.Rotation(r[0], 3, "X") @ Matrix.Rotation(r[2], 3, "Z")) @ turn_
        for kind, ob in stock.get(row["model"], {}).items():
            new = bpy.data.objects.new("At", ob.data.copy())
            bpy.context.collection.objects.link(new)
            new["look"] = kind
            new.matrix_world = Matrix.Translation(to_scene(row["x"], row["y"], row["z"])) @ m.to_4x4() @ Matrix.Scale(row.get("scale", 1), 4)
            used.append(new)
    if "--boxes" in sys.argv:
        for row in place_rows():
            if row["model"] not in stock:
                continue
            for one in ANCHORS[row["model"]]["colliders"]:
                a = [math.radians(t) for t in one["turn"]]
                m = turn_ @ (Matrix.Rotation(math.radians(row["yaw"]), 3, "Y") @ Matrix.Rotation(a[1], 3, "Y") @ Matrix.Rotation(a[0], 3, "X") @ Matrix.Rotation(a[2], 3, "Z"))
                ob = o.box((0, 0, 0), one["size"], (0.1, 0.9, 0.2) if one["walk"] else (0.9, 0.1, 0.1), bevel=0)
                at_ = Matrix.Rotation(math.radians(row["yaw"]), 3, "Y") @ (V(one["at"]) * row.get("scale", 1))
                ob.data.transform(m.to_4x4() @ Matrix.Scale(row.get("scale", 1), 4))
                ob.data.transform(Matrix.Translation(to_scene(row["x"] + at_.x, row["y"] + at_.y, row["z"] + at_.z)))
                w = ob.modifiers.new("W", "WIREFRAME")
                w.thickness = 0.06
                k._paint(ob, [tuple(ob["color"])] * len(ob.data.vertices))
                ob["look"] = "grass"
    for pieces in stock.values():
        for ob in pieces.values():
            ob.hide_render = True
    n, verts, colors = 130, [], []
    grid = np.linspace(-62, 62, n)
    gx, gy = np.meshgrid(grid, grid, indexing="ij")
    wx, wz = ORIGIN[0] - gx, np.clip(ORIGIN[2] + gy, -319, 319)
    h = np.nan_to_num(height(wx, wz), nan=60.0)
    p3 = np.stack([gx, gy, gx * 0], -1).astype(np.float32)
    way = geo.step(4.2, 2.6, road_gap(wx, wz) + 0.6 * geo.noise(p3, 1.5, 2))
    sx, sy = np.gradient(h, grid, grid)
    steep = geo.step(0.55, 1.0, np.hypot(sx, sy))
    c = geo.blend(np.array(rgb(92, 98, 50)), np.array(rgb(112, 106, 60)), np.clip(0.5 + geo.noise(p3, 5, 7), 0, 1))
    c = geo.blend(geo.blend(c, np.array(rgb(86, 78, 72)), way), np.array(rgb(84, 82, 82)), steep)
    sunk = next((float(a[7:]) for a in sys.argv if a.startswith("--sink=")), 0.0)  # what if the real ground lies lower than measured
    land = make([V(q) for q in zip(gx.ravel().tolist(), gy.ravel().tolist(), (h - sunk - ORIGIN[1] + 0.05 * geo.noise(p3, 1.2, 9)).ravel().tolist())], [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)], C["earth"], [tuple(q) for q in c.reshape(-1, 3).tolist()], face_out=UP)
    land.data.polygons.foreach_set("use_smooth", [True] * len(land.data.polygons))
    land["look"] = "Land"
    pond = make([to_scene(x, 91.4, z) for x, z in ((195, -276), (217.2, -276), (217.2, -236), (195, -236))], [(0, 1, 2, 3)], MIDDLE, [rgb(52, 100, 108)] * 4, face_out=UP)
    pond["look"] = "water"
    views = {  # world coordinates: eye, goal, lens
        "q8": ((246, 112, -240), (224, 97, -268), 24), "east": ((244.5, 99.8, -259), (228, 97, -266), 24), "north": ((226, 100.9, -283), (228, 97.4, -266), 24), "west": ((207, 96.5, -256), (225, 95, -266), 26),
        "near": ((237.5, 100.2, -255), (228.5, 97.2, -265), 26), "south": ((228, 101.0, -252), (227, 97.0, -268), 24), "rim": ((250, 97.5, -284), (230, 95.5, -298), 26), "rimlow": ((236, 90, -312), (228, 93.5, -297), 30), "out": ((214.5, 98.5, -259), (222.5, 96, -263), 34), "star": ((227, 99, -254), (222.5, 96, -262.5), 40), "patch": ((210, 101, -270.5), (215.5, 95.5, -277), 30), "patchb": ((227, 101.2, -285), (232.5, 96.5, -291.5), 30), "rimfar": ((222, 99, -328), (224, 94, -298), 30), "top": ((227, 130, -262), (227, 95, -266), 36)}
    qv.scene_for({}, None, [tuple(to_scene(x, float(height(x, z)), z)) for x, z in figures])
    for ob in list(bpy.data.objects):
        if ob.name.startswith("Floor"):
            bpy.data.objects.remove(ob)
    s = bpy.context.scene
    s.eevee.taa_render_samples = 32
    s.render.resolution_x, s.render.resolution_y = 1200, 720
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            if ob.name.startswith("Dummy"):
                o.recolor(ob, lambda p, c: (0.75, 0.6, 0.45) if p.z > 4 else (0.25, 0.35, 0.5))
            ob.data.materials.clear()
            ob.data.materials.append(look(ob.get("look", "Body")))
            ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    for key, (eye, goal, lens) in (views if more_views is None else more_views).items():
        if shots and key not in shots:
            continue
        s.camera.data.lens = lens
        s.camera.location = to_scene(*eye)
        s.camera.rotation_euler = (to_scene(*goal) - to_scene(*eye)).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = str(folder / f"view_{key}.png")
        bpy.ops.render.render(write_still=True)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder = Path(arguments[0])
    target = folder / next((a[5:] for a in arguments if a.startswith("--to=")), "final")
    target.mkdir(parents=True, exist_ok=True)
    load_ground(arguments[1])
    shots = next((a[8:].split(",") for a in arguments if a.startswith("--shots=")), None)
    names = [a for a in arguments[2:] if a[0] != "-"] or list(BUILD)
    k.reset()
    stock, file = {}, folder / "sinter.json"
    known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    for name in names:
        function, kinds = BUILD[name]
        pieces = function()
        counts = {}
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}" if m != "far" else name
            k.export(ob, target / f"{ob.name}.json", {"material": ROBLOX[m]})
            counts[m] = len(ob.data.loop_triangles)
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        low, high = ([fn(p[i] for p in points) for i in range(3)] for fn in (min, max))
        total = sum(counts.values())
        print("TOTAL", name, total, "of", MOST[name], "ERROR too many" if total > MOST[name] else "", counts, "low", [round(v, 1) for v in low], "high", [round(v, 1) for v in high])
        if name in ANCHORS:
            known[name] = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "triangles": counts, "materials": {m: ROBLOX[m] for m in counts}, **ANCHORS[name], "far": name == "sinter_terrace"}
        if name != "sinter_terrace_far":
            stock[name] = pieces
        else:
            far_ = pieces
            for ob in pieces.values():
                ob.hide_render = True
    if "--facts" in arguments:
        file.write_text(json.dumps(known, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")
    solid = [(f"vent {i + 1}", v[0], v[1], v[2]) for i, v in enumerate(VENTS)] + [(f"pool {i + 1}", p_[0], p_[1], p_[2] + 0.5) for i, p_ in enumerate(POOLS)]
    for label, x, z, r in solid:
        gap = float(road_gap(ORIGIN[0] + x, ORIGIN[2] + z)) - r
        if gap < 3.5:
            print("TOTAL close to the middle of the road:", label, round(gap, 1))
    print("TOTAL nearest to PipBot", min((round(math.hypot(ORIGIN[0] + x - SELLER[0], ORIGIN[2] + z - SELLER[1]) - r, 1), label) for label, x, z, r in solid), "to the launcher", min((round(math.hypot(ORIGIN[0] + x - LAUNCH[0], ORIGIN[2] + z - LAUNCH[1]) - r, 1), label) for label, x, z, r in solid))
    print("TOTAL patches, middle to road", [round(float(road_gap(p_[1], p_[2])), 1) for p_ in PATCHES], "rocks", [round(float(road_gap(p_[1], p_[2])), 1) for p_ in ROCKS])
    if "--facts" in arguments:
        (folder / "places.json").write_text("[\n" + ",\n".join(json.dumps(row) for row in place_rows()) + "\n]\n", encoding="utf-8")
    if "--far" in arguments:  # pictures with the distance copy in its place
        for ob in stock["sinter_terrace"].values():
            ob.hide_render = True
        stock["sinter_terrace"] = far_
    if "--dry" not in arguments:
        scene(stock, folder, shots)


if __name__ == "__main__":
    main()
