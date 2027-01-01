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
DEEP, MIDDLE, SHALLOW = rgb(30, 78, 88), rgb(70, 126, 120), rgb(178, 172, 138)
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
TINT = (0.1, 0.0, 0.5, 0.2, 0.85, 0.55, 1.0, 0.95)  # share of algae and iron: cooler pools are browner
SPILLS = [(0, 1, 1.3), (0, 2, 0.7), (1, 3, 1.5), (1, 4, 0.9), (2, 3, 0.7), (3, 5, 1.3), (2, 6, 0.9), (4, 5, 0.8), (5, 7, 1.4)]  # from, to, width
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


def notch(i, a):
    """The lip is worn down where water runs over it."""
    out = 0
    for one, two, wide in SPILLS:
        if one == i:
            way = math.atan2(POOLS[two][1] - POOLS[i][1], -(POOLS[two][0] - POOLS[i][0]))
            turn = np.abs((a - way + math.pi) % TAU - math.pi) * POOLS[i][2]
            out = out + 0.13 * geo.step(wide * 0.75, wide * 0.3, turn)
    if i == 7:
        out = 0.13 * geo.step(1.2, 0.5, np.abs(a - 0.15) * POOLS[7][2])
    return out


def apron(x, y):
    """Studs inside the ragged border of the lime, below 0 outside. Keeps off the road and the launcher."""
    p = np.stack([x, y, np.zeros_like(x)], -1).astype(np.float32)
    wobble = 1.5 * geo.noise(p, 4.2, 3) + 0.8 * geo.noise(p, 1.7, 5) + 0.35 * geo.noise(p, 0.8, 8)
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


def crust(x, y):
    """Upper side of the lime skin."""
    inside = apron(x, y)
    p = np.stack([x, y, np.zeros_like(x)], -1).astype(np.float32)
    top = under(x, y) - 1.0 + 0.95 * geo.step(-1.3, 0.3, inside) + 0.42 * geo.step(0.0, 3.4, inside) + 0.07 * geo.noise(p, 1.1, 12)
    ripple = np.abs(np.sin(inside * 2.1 + 1.6 * geo.noise(p, 2.4, 14)))
    top = top + 0.13 * np.exp(-((ripple / 0.28) ** 2)) * geo.step(0.8, 2.0, inside)  # small rims where films of water dried
    gap = qh_path_gap(-x, y)
    return top + 0.2 * np.exp(-(((gap - 0.85) / 0.3) ** 2)) - 0.2 * geo.step(0.75, 0.35, gap)


def terrace_field(p, plain=False):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    flat_x, flat_y = x[:, :, 0], y[:, :, 0]
    land, d = (z - crust(flat_x, flat_y)[:, :, None]) * 0.8, None
    for i, (_, _, r, top, deep) in enumerate(POOLS):
        a, _ = around(i, flat_x, flat_y)
        far = beside(i, flat_x, flat_y)[:, :, None]
        lip = (top + 0.07 * np.sin(4 * a + i) + 0.06 * geo.noise(flat(flat_x, flat_y), 0.9, i) - notch(i, a))[:, :, None]
        below = np.clip(lip - z, 0, 9)
        stair = below / (0.62 + 0.1 * (i % 3)) + 0.5 * geo.noise(p, 2.2, 70 + i)  # small ledges, each once a rim
        stair = (np.floor(stair) + geo.step(0.45, 1.0, stair % 1) - 0.5 * geo.noise(p, 2.2, 70 + i)) * (0.62 + 0.1 * (i % 3))
        folds = np.abs(np.sin(a * (3 + 1.7 * r) + 1.3 * np.sin(a * 3 + i)))[:, :, None]
        if plain:
            part = np.maximum(far - 0.6 * below, z - lip)
            d = part if d is None else np.minimum(d, part)
            continue
        wall = far - 0.26 * below - 0.36 * np.clip(stair, 0, 9) + (0.2 * folds - 0.1) * geo.step(0.1, 0.5, below)
        bowl = geo.smax(wall * 0.85, z - lip, 0.1)
        floor = lip - deep * np.clip(-far / (r * 0.62), 0.1, 1) ** 0.6
        hollow = np.maximum(far + 0.26, floor - z)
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
        if plain:
            d = np.minimum(d, np.maximum(far - size * 1.1, z - high))
            continue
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
        out = geo.blend(out, np.array(OCHRE), geo.step(3.6, 1.8, far) * 0.75 * level * (over < 0.9))
        out = geo.blend(out, np.array(RUST), geo.step(2.1, 0.9, far) * 0.75 * (over < 0.9))
        out = geo.blend(out, np.array(BROWN), geo.step(1.1, 0.0, far) * 0.92 * (over < 0.9))
        for i, (_, _, r, top, deep) in enumerate(POOLS):
            far = beside(i, x, y)
            lip = np.exp(-(((z - top + 0.06) / 0.17) ** 2)) * geo.step(0.4, 0.05, far) * geo.step(-0.6, -0.3, far)
            worn = np.clip(0.35 + 1.1 * geo.noise(q, 1.3, 2), 0, 0.85)
            out = geo.blend(out, np.array(CREAM) * 1.02, lip * worn)
            out = geo.blend(out, np.array(mix(OCHRE, RUST, TINT[i])), lip * np.clip(0.75 * TINT[i] + 0.6 * geo.noise(q, 0.8, 90), 0, 0.7))
            bowl = geo.step(-0.1, -0.35, far) * (z < top - 0.1) * (z > top - deep - 0.35)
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


def water_sheets(tree, rock):
    sheets = []
    for i, (px, pz, r, top, deep) in enumerate(POOLS):
        z, n = top - 0.17, 16
        iron = mix(ALGAE, OCHRE, 0.35)
        tones = [mix(c, iron, TINT[i] * w) for c, w in ((DEEP, 0.3), (mix(DEEP, MIDDLE, 0.45), 0.4), (mix(MIDDLE, SHALLOW, 0.3), 0.55), (SHALLOW, 0.5))]
        ox, oy = 0.18 * r * math.cos(i * 2.1), 0.18 * r * math.sin(i * 2.1)
        verts, colors = [V((-px + ox, pz + oy, z))], [tones[0]]
        for j, t in enumerate((0.45, 0.8, 1.0)):
            for q in range(n):
                a = (q + 0.5 * (j == 1)) / n * TAU
                e = shore(i, a, -0.2)
                verts.append(V((-px + math.cos(a) * e * t + ox * (1 - t), pz + math.sin(a) * e * t + oy * (1 - t), z)))
                sway = 0.5 + 0.5 * math.sin(2 * a + i) * math.cos(a * 3 + 2 * i)
                colors.append(mix(tones[j + 1], tones[min(j + 2, 3)], 0.35 * sway))
        faces = [(0, 1 + q, 1 + (q + 1) % n) for q in range(n)]
        for q in range(n):
            w = (q + 1) % n
            faces += [(1 + q, 1 + n + q, 1 + w), (1 + w, 1 + n + q, 1 + n + w), (1 + n + q, 1 + 2 * n + q, 1 + 2 * n + w), (1 + n + q, 1 + 2 * n + w, 1 + n + w)]
        sheets.append(make(verts, faces, MIDDLE, colors, face_out=UP))

    def film(points, widths, floor, seed):
        """Running water = the rock it runs over, cut out along a line and lifted a little."""
        out = []
        for j, (a, b) in enumerate(zip(points, points[1:])):
            a, b = V((*a, 0)), V((*b, 0))
            way = (b - a).normalized()
            side = V((-way.y, way.x, 0))
            bm = bmesh.new()
            bm.from_mesh(rock.data)
            middle, reach = (a + b) / 2, (b - a).length / 2 + widths[j] + 1.2
            bmesh.ops.delete(bm, geom=[q for q in bm.faces if (V((*q.calc_center_median()[:2], 0)) - middle).length > reach + 0.8 or q.normal.z < -0.1], context="FACES")
            before = (way + (a - V((*points[j - 1], 0))).normalized()).normalized() if j else way
            after = (way + (V((*points[j + 2], 0)) - b).normalized()).normalized() if j + 2 < len(points) else way
            lean = side * (b - a).length
            w0, w1 = widths[j] / 2, widths[j + 1] / 2
            edge_l, edge_r = (b + side * w1) - (a + side * w0), (b - side * w1) - (a - side * w0)
            for at_, normal in ((a, -before), (b, after), (a + side * w0, V((-edge_l.y, edge_l.x, 0))), (a - side * w0, V((edge_r.y, -edge_r.x, 0))), (V((0, 0, floor)), -UP)):
                bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=at_, plane_no=normal.normalized(), clear_outer=True, dist=0.02)
            if not bm.faces:
                bm.free()
                continue
            mesh = bpy.data.meshes.new("Film")
            for v in bm.verts:
                v.co += v.normal * 0.05
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.09)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()
            ob = bpy.data.objects.new("Film", mesh)
            bpy.context.collection.objects.link(ob)
            ob["color"] = MIDDLE

            def colour(p, n, a=a, side=side, w=(w0 + w1) / 2):
                off = np.abs((p[:, :2] - np.array(a[:2])) @ np.array(side[:2])) / w
                steep = 1 - np.clip(n[:, 2], 0, 1)
                c = geo.blend(np.array(MIDDLE), np.array(SHALLOW), np.clip(off * 0.8, 0, 0.8))
                streak = np.clip(0.3 + geo.noise(p * np.array([1, 1, 0.2], np.float32), 0.4, seed), 0, 1)
                return geo.blend(c, np.array(geo.FOAM), np.clip(steep * 0.75 * streak + 0.45 * geo.step(floor + 0.4, floor, p[:, 2]), 0, 0.8))

            out.append(geo.paint(ob, colour))
        return out

    for n_, (a_, b_, wide) in enumerate(SPILLS):
        a, b = POOLS[a_], POOLS[b_]
        way = V((-(b[0] - a[0]), b[1] - a[1], 0)).normalized()
        side = V((-way.y, way.x, 0))
        e = shore(a_, math.atan2(way.y, way.x), 0.0)
        start = V((-a[0], a[1], 0)) + way * (e - 0.14)
        for shift, part in (((-0.26, 0.55), (0.34, 0.3)) if wide > 1.2 else ((0, 0.8),)):  # a wide spill parts into two
            one = start + side * wide * shift
            line = [one, one + way * 0.9 + side * 0.1 * shift, one + way * 2.9 + side * 0.5 * shift]
            sheets.extend(film([tuple(q[:2]) for q in line], [wide * part, wide * part * 1.1, wide * part * 1.35], b[3] - 0.17, n_))
    line = k.curve([(-x, z, 0) for x, z in [(0.3 - 8.7 - shore(7, 0.15, 0.0), 1.9)] + RUNNEL[1:]], 2)
    sheets.extend(film([(q[0], q[1]) for q in line], [0.8 + 0.07 * j for j in range(len(line))], 91.45 - ORIGIN[1], 20))
    return sheets


def sinter_stones(tree, spots):
    out = []
    for i, (rx, rz, w) in enumerate(spots):
        h = tree.ray_cast(V((-rx, rz, 9)), -UP, 30)[0]
        if h is None:
            print("WARN stone beside the lime", rx, rz)
            continue
        out.append(qh_stone((-rx, rz, h.z + 0.05), (w, w * 0.8, w * 0.62), i + 5, mix(OCHRE, BONE, 0.25 + 0.15 * (i % 3))))
    return out


def qh_stone(at_, size, seed, tone=None, **more):
    """geology.piece comes out inside-out about every second time."""
    ob = geo.piece(at_, size, seed, tone=tone, **{"corners": 3, **more})
    middle = sum((v.co for v in ob.data.vertices), V()) / len(ob.data.vertices)
    if sum(p.normal.dot(p.center - middle) * p.area for p in ob.data.polygons) < 0:
        ob.data.flip_normals()
    return ob


AIM = 3930
LOW, HIGH = (-12.9, -12.0, -5.6), (14.6, 11.0, 7.3)


def sinter_terrace(cell=0.14):
    clay = geo.Clay(LOW, HIGH, cell)
    d = terrace_field(clay.p)
    drop = lambda c: c[:, 2] < under(c[:, 0], c[:, 1]) - 0.55
    ob = geo.calm(clay.mesh(d, AIM, drop, 1, 0.005, name="Sinter"))
    terrace_colours(ob)
    tree = k._tree_of(ob)
    sheets = water_sheets(tree, ob)
    stones = sinter_stones(tree, ((8.4, -2.4, 0.8), (-3.0, -7.6, 1.1), (-4.1, -7.0, 0.55), (-1.9, 7.2, 0.85), (-1.1, 7.7, 0.45), (8.9, 5.9, 0.6), (-7.4, 5.4, 0.7)))
    ob = k.finish(k.keep([ob] + stones, "Sinter"), shade=0.55, shade_color=(0.5, 0.42, 0.4), light=0.03, ground=0.0, reach=1.6, mottled=0.03, smooth_angle=42)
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
    clay = geo.Clay(LOW, HIGH, 0.34)
    ob = geo.calm(clay.mesh(terrace_field(clay.p, True), 256, lambda c: c[:, 2] < under(c[:, 0], c[:, 1]) - 0.1, 1, 0.02, name="Far"))
    terrace_colours(ob)
    discs = []
    for i, (px, pz, r, top, _) in enumerate(POOLS):
        ring = [V((-px + math.cos(a) * shore(i, a, -0.3), pz + math.sin(a) * shore(i, a, -0.3), top + 0.05)) for a in (q / 7 * TAU + i for q in range(7))]
        discs.append(make(ring, [tuple(range(7))], MIDDLE, [mix(mix(MIDDLE, DEEP, 0.45), ALGAE, TINT[i] * 0.4)] * 7, face_out=UP))
    return {"far": k.finish(k.keep([ob] + discs, "Far"), shade=0.35, shade_color=(0.5, 0.42, 0.4), light=0.03, ground=0, reach=2.5, mottled=0.02, smooth_angle=45)}


# ---------------------------------------------------------------- crusted patches

def patch(seed, half, basins, plates, stones, tufts, cone=None):
    """A dried-up spring: a skin of lime with a ragged border, small empty basins, lifted plates at one end, stones and straw."""
    rng = random.Random(seed)
    clay = geo.Clay((-half[0] * 1.35, -half[1] * 1.35, -1.0), (half[0] * 1.35, half[1] * 1.35, 1.3 if not cone else cone[3] + 0.3), 0.1)
    p = clay.p
    x, y, z = p[..., 0], p[..., 1], p[..., 2]

    def inner(x, y):
        q = flat(x, y)
        return (1 - np.sqrt((x / half[0]) ** 2 + (y / half[1]) ** 2)) * min(half) + 0.75 * geo.noise(q, 2.0, seed) + 0.4 * geo.noise(q, 0.9, seed + 1)

    fx, fy = x[:, :, 0], y[:, :, 0]
    top = -0.75 + 0.9 * geo.step(-0.9, 0.9, inner(fx, fy)) + 0.05 * geo.noise(flat(fx, fy), 0.7, seed + 2)
    for bx, by, r, high in basins:
        a = np.arctan2(fy - by, fx - bx)
        far = np.hypot(fx - bx, fy - by) - r * (1 + 0.16 * np.sin(2 * a + bx) + 0.1 * np.sin(3 * a + seed))
        broken = geo.step(-0.55, 0.1, np.sin(a + seed * 1.3) + 0.3)
        top = np.maximum(top, np.where(far < 0, 0.14, 0.14 + high * broken * geo.step(0.55, 0.12, far) - 1.5 * geo.step(0.4, 1.5, far)))
    d = (z - top[:, :, None]) * 0.8
    if cone:
        cx, cy, r, h = cone
        far, a = np.hypot(x - cx - 0.2 * z, y - cy), np.arctan2(y - cy, x - cx)
        spout = geo.smax(far - (r * 0.42 + r * 0.58 * np.clip(1 - z / h, 0, 1.3) ** 1.6) * (1 + 0.12 * np.sin(2 * a)), z - h - 0.16 * np.sin(a + 1), 0.06)
        d = np.minimum(d, np.maximum(spout, r * 0.24 * np.clip((z - h + 0.7) * 3, 0, 1) - far))
    used = 24 * len(plates) + 24 * len(stones)
    ob = geo.calm(clay.mesh(d, 330 - used, lambda c: c[:, 2] < -0.45, 0, name="Patch"))

    def fn(q, n):
        far = inner(q[:, 0], q[:, 1]) + 0.35 * geo.noise(q, 0.8, seed + 20)
        out = geo.blend(np.array(BONE), np.array(CREAM), np.clip(0.5 + geo.noise(q, 1.2, seed + 9), 0, 1))
        out = geo.blend(out, np.array(OCHRE), np.clip(geo.step(1.7, 0.6, far) * 0.8 + 0.5 * geo.noise(q, 1.5, seed + 4), 0, 0.85))
        out = geo.blend(out, np.array(RUST), geo.step(0.75, 0.1, far) * 0.7 * (q[:, 2] < 0.35))
        out = geo.blend(out, np.array(BROWN), geo.step(0.3, -0.25, far) * 0.9 * (q[:, 2] < 0.3))
        for bx, by, r, _ in basins:
            floor = (np.hypot(q[:, 0] - bx, q[:, 1] - by) < r * 0.9) & (q[:, 2] < 0.22)
            out = np.where(floor[:, None], np.array(mix(RUST, ALGAE, 0.35)) * (1 + 0.15 * geo.noise(q, 0.6, 3)[:, None]), out)
        if cone:
            hole = (np.hypot(q[:, 0] - cone[0] - 0.2 * q[:, 2], q[:, 1] - cone[1]) < cone[2] * 0.33) & (q[:, 2] < cone[3] - 0.12)
            out = np.where(hole[:, None], np.array((0.15, 0.12, 0.11)), out)
        return out

    parts = [geo.paint(ob, fn)]
    ground = k._tree_of(ob)
    for i, (px, py, size, lift) in enumerate(plates):  # thin sheets that dried, broke and curled up
        n = 5
        while True:  # slides towards the middle until it lies on the lime
            hits = [ground.ray_cast(V((px + ex * size * 0.7, py + ey * size * 0.7, 3)), -UP, 6)[0] for ex, ey in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
            if all(hits) and min(h.z for h in hits) > 0.0 or math.hypot(px, py) < 0.3:
                break
            px, py = px * 0.93, py * 0.93
        rest = max(h.z for h in hits if h) + 0.02 + 0.07 * i
        turn, tone = rng.uniform(0, TAU), mix(CREAM, BONE, rng.uniform(0, 1))
        corners = [f.polar(turn + q / n * TAU + rng.uniform(-0.25, 0.25)) * size * rng.uniform(0.75, 1.2) for q in range(n)]
        slope = f.polar(turn + 1.0) * lift
        up = [V((px + c.x, py + c.y, rest + 0.06 + c.dot(slope))) for c in corners]
        low = [p_ - UP * 0.24 for p_ in up]
        mid = V((px, py, rest + 0.03))
        parts.append(make([mid] + up + low + [mid - UP * 0.24], [(0, 1 + q, 1 + (q + 1) % n) for q in range(n)] + [(1 + q, 1 + n + q, 1 + n + (q + 1) % n, 1 + (q + 1) % n) for q in range(n)] + [(2 * n + 1, 1 + n + (q + 1) % n, 1 + n + q) for q in range(n)], tone,
                          [tone] + [mix(tone, CREAM, 0.5)] * n + [OCHRE] * n + [RUST]))
    for i, (sx, sy, size) in enumerate(stones):
        parts.append(qh_stone((sx, sy, size[2] * 0.22), size, seed * 10 + i, mix(geo.STONE, BONE, 0.35 if i else 0.1), corners=3))
    leaves = f.Skin(seed)
    straw = (mix(C["earth"], C["canvas"], 0.3), rgb(150, 132, 84), rgb(196, 178, 122))
    for tx, ty, high, blades in tufts:
        for i in range(blades):
            a = i * 2.4 + rng.uniform(-0.3, 0.3)
            way = f.polar(a)
            h = high * rng.uniform(0.6, 1.1)
            at_ = V((tx, ty, -0.15)) + way * 0.13 * (i % 3)
            leaves.strip([at_, at_ + UP * h * 0.6 + way * h * 0.16, at_ + UP * h * (0.85 if i % 4 else 0.5) + way * h * 0.62], f.polar(a + 1.57), 0.13, straw, way * 0.5 + UP, soft=0)
    ob = k.finish(k.keep(parts, "Sinter"), shade=0.5, shade_color=(0.5, 0.42, 0.4), light=0.03, ground=0.0, reach=0.7, mottled=0.05, smooth_angle=36)
    grass = k.finish(k.keep([leaves.object("Straw")], "Straw"), shade=0.25, shade_color=(0.5, 0.45, 0.4), light=0.0, ground=0.1, reach=0.4, mottled=0.05, smooth_angle=60)
    return {"sinter": ob, "grass": grass}


def sinter_patch_a():
    ANCHORS["sinter_patch_a"] = {"anchors": {}, "colliders": [], "note": "Lies on the ground, 0.3 high, no boxes. Skirt reaches 0.4 below."}
    return patch(3, (3.5, 2.5), ((-0.7, 0.1, 1.35, 0.36),), ((1.6, -0.3, 0.7, 0.26), (2.5, 0.2, 0.5, 0.35), (1.3, -1.35, 0.55, -0.25)), ((2.3, 1.5, (1.3, 1.0, 0.95)), (-2.8, -1.0, (0.75, 0.6, 0.5))), ((-2.6, 1.3, 1.35, 9), (2.9, 0.5, 1.0, 7), (-0.4, -2.2, 0.85, 6)))


def sinter_patch_b():
    ANCHORS["sinter_patch_b"] = {"anchors": {"steam": {"at": [-1.1, 0.95, 0.3]}}, "colliders": [], "note": "Like sinter_patch_a, with a spout that went dry; a thin wisp of steam may come from it."}
    return patch(8, (3.2, 2.6), ((-1.2, 0.7, 0.85, 0.34),), ((-0.4, -1.3, 0.6, 0.28), (0.6, -1.6, 0.48, -0.3), (-1.5, -0.9, 0.5, 0.2)), ((-2.5, -1.3, (1.5, 1.1, 0.9)), (-1.7, -2.1, (0.6, 0.55, 0.45))), ((-2.8, 0.6, 1.2, 8), (2.6, -1.2, 1.1, 8)), (1.2, 0.4, 1.05, 1.1))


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
MOST = {"sinter_terrace": 5000, "sinter_terrace_far": 300, "sinter_patch_a": 400, "sinter_patch_b": 400, "rim_rocks_a": 900, "rim_rocks_b": 900}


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


def scene(stock, folder, shots):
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
    land = make([V(q) for q in zip(gx.ravel().tolist(), gy.ravel().tolist(), (h - ORIGIN[1] + 0.05 * geo.noise(p3, 1.2, 9)).ravel().tolist())], [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)], C["earth"], [tuple(q) for q in c.reshape(-1, 3).tolist()], face_out=UP)
    land.data.polygons.foreach_set("use_smooth", [True] * len(land.data.polygons))
    land["look"] = "Land"
    pond = make([to_scene(x, 91.4, z) for x, z in ((195, -276), (217.2, -276), (217.2, -236), (195, -236))], [(0, 1, 2, 3)], MIDDLE, [rgb(52, 100, 108)] * 4, face_out=UP)
    pond["look"] = "water"
    views = {  # world coordinates: eye, goal, lens
        "q8": ((246, 112, -240), (224, 97, -268), 24), "east": ((244.5, 99.8, -259), (228, 97, -266), 24), "north": ((226, 100.9, -283), (228, 97.4, -266), 24), "west": ((207, 96.5, -256), (225, 95, -266), 26),
        "near": ((237.5, 100.2, -255), (228.5, 97.2, -265), 26), "south": ((228, 101.0, -252), (227, 97.0, -268), 24), "rim": ((250, 97.5, -284), (230, 95.5, -298), 26), "rimlow": ((236, 90, -312), (228, 93.5, -297), 30), "patch": ((210, 101, -270.5), (215.5, 95.5, -277), 30), "patchb": ((227, 101.2, -285), (232.5, 96.5, -291.5), 30), "rimfar": ((222, 99, -328), (224, 94, -298), 30), "top": ((227, 130, -262), (227, 95, -266), 36)}
    qv.scene_for({}, None, [tuple(to_scene(x, float(height(x, z)), z)) for x, z in (SELLER, (218.5, -256.5), (237, -285))])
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
    for key, (eye, goal, lens) in views.items():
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
    (folder / "final").mkdir(parents=True, exist_ok=True)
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
            k.export(ob, folder / "final" / f"{ob.name}.json", {"material": ROBLOX[m]})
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
    file.write_text(json.dumps(known, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")
    solid = [(f"vent {i + 1}", v[0], v[1], v[2]) for i, v in enumerate(VENTS)] + [(f"pool {i + 1}", p_[0], p_[1], p_[2] + 0.5) for i, p_ in enumerate(POOLS)]
    for label, x, z, r in solid:
        gap = float(road_gap(ORIGIN[0] + x, ORIGIN[2] + z)) - r
        if gap < 3.5:
            print("TOTAL close to the middle of the road:", label, round(gap, 1))
    print("TOTAL nearest to PipBot", min((round(math.hypot(ORIGIN[0] + x - SELLER[0], ORIGIN[2] + z - SELLER[1]) - r, 1), label) for label, x, z, r in solid), "to the launcher", min((round(math.hypot(ORIGIN[0] + x - LAUNCH[0], ORIGIN[2] + z - LAUNCH[1]) - r, 1), label) for label, x, z, r in solid))
    print("TOTAL patches, middle to road", [round(float(road_gap(p_[1], p_[2])), 1) for p_ in PATCHES], "rocks", [round(float(road_gap(p_[1], p_[2])), 1) for p_ in ROCKS])
    (folder / "places.json").write_text("[\n" + ",\n".join(json.dumps(row) for row in place_rows()) + "\n]\n", encoding="utf-8")
    if "--far" in arguments:  # pictures with the distance copy in its place
        for ob in stock["sinter_terrace"].values():
            ob.hide_render = True
        stock["sinter_terrace"] = far_
    if "--dry" not in arguments:
        scene(stock, folder, shots)


if __name__ == "__main__":
    main()
