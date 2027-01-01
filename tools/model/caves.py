"""blender -b --factory-startup --python tools/model/caves.py -- OUT_DIR [glow spore root mole blue] [--quick] [--shot=NAME]

Linings for five caves of Bubble Meadow, built from the measured terrain (OUT_DIR/../caves/<Name>.json: rays from the middle).
One model per cave, origin on the floor below the middle, yaw 0, 1:1. `stone` is one skin of rock that stands 0.4 to 3 studs in front
of the terrain, runs down below the floor and dives back into the terrain a few studs inside every tunnel. It is carved as a distance
field: solid = everything further out than terrain minus thickness; ways, launchers and shafts are cut out afterwards.
Blender (x, y, z) = (middle X - X, Z - middle Z, Y - floor); kit.export turns that back into Roblox axes.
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
import numpy as np
from mathutils import Matrix, Vector, noise

import flora2 as fl
import geology as geo
import kit as k
import outpost as o
import quarter_falls as qf
import quarter_terraces as qt
import quarter_village as qv
from outpost import C, FABRIC, GLOW, METAL, STONE, WOOD, make, mat

mix, rgb, TAU, V, UP = k.mix, k.rgb, math.tau, Vector, Vector((0, 0, 1))
LEAVES, WATER, SINTER, GLASS, FLESH = "leaves", "water", "sinter", "glass", "flesh"
ROBLOX = {**qf.ROBLOX, STONE: "Slate", SINTER: "Sandstone", GLASS: "Glass", FLESH: "SmoothPlastic"}
ROOT = Path(__file__).resolve().parents[2]

# Studio multiplies `stone` with a slate blue (0.57, 0.65, 0.78): these warm greys arrive there as slate
SIDE, TOP, GAP, WORN = rgb(166, 148, 128), rgb(208, 192, 168), rgb(112, 99, 90), rgb(232, 220, 200)
NEAREST, FURTHEST = 0.55, 2.95  # studs in front of the terrain

# ---------------------------------------------------------------- the caves, in studs of the map

# tunnels as they are carved in the game (pompom_meadow widens the plan by 4 and 3, shafts by 1.5)
CAVES = {
    "glow": {
        "id": "GlowCave", "seed": 4, "dip": (3.0, -2.0), "triangles": 6900,
        "tunnels": [([(-58, -2, -200), (-60, 0, -214), (-65, 3, -232)], 16, 14), ([(-54, 3, -246), (-44, 3, -246), (-18, 1, -226), (-10, 0, -210)], 15, 14)],
        "way": [(-58, -2.2, -197), (-60, 0, -214), (-68, 3, -240), (-44, 3, -246), (-18, 1, -226), (-8, 0, -206)],
        "shaft": (-70, -256, 6.5, 5, 56), "launch": (-70, -256, 8.0, 15.5),
        "columns": [(-50.5, -259.5, 1.5)], "drips": 15, "keep": [(-82.5, -246, 6.5)],
    },
    "spore": {
        "id": "SporeCave", "seed": 8, "dip": (-2.5, 3.0), "triangles": 7300,
        "tunnels": [([(-178, 15.4, 36), (-184, 16, 27), (-198, 16, 8), (-206, 16, -4)], 17, 15), ([(-240, 17, -9), (-252, 22, -3), (-275, 30, 10)], 17, 15)],
        "way": [(-178, 15.4, 36), (-198, 16, 8), (-220, 16, -18), (-240, 17, -9), (-252, 22, -3), (-275, 30, 10)],
        "columns": [(-224, 3.6, 1.7), (-199.5, -24, 1.35)], "drips": 13, "keep": [(-221, -35, 8)],
    },
    "root": {
        "id": "RootCellar", "seed": 12, "dip": (2.0, 2.5), "triangles": 7000,
        "tunnels": [([(136, -28, -40), (124, -26, -42), (112, -26, -44), (66, -26, -56), (30, -26, -64)], 16, 14), ([(2, -26, -66), (-18, -26, -67), (-84, -19, -62), (-108, -9.4, -60)], 16, 14)],
        "way": [(136, -28.5, -40), (112, -26, -44), (66, -26, -56), (16, -26, -66), (-18, -26, -67), (-84, -19, -62), (-110, -9.2, -60)],
        "columns": [(27.5, -76.5, 1.35)], "drips": 11, "keep": [(13, -54, 6.5), (10, -77, 5)],
    },
    "mole": {
        "id": "MoleRun", "seed": 21, "dip": (-3.0, -2.0), "triangles": 7000,
        "tunnels": [([(86, -4, 210), (56, -6, 218), (38, -7, 217)], 16, 14), ([(24, -7, 206), (18, -15.5, 190), (16, -16.5, 157)], 12, 9)],
        "way": [(84, -4, 210), (56, -6, 218), (28, -7, 214), (24, -7, 206), (18, -15.5, 190), (16, -16.5, 157)],  # the river end as the game carves it, not as UNDER_PATHS draws it
        "columns": [(20.5, 218.5, 1.3)], "drips": 11, "keep": [(29, 227, 5)],
    },
    "blue": {
        "id": "BlueGrotto", "seed": 33, "dip": (2.0, -3.0), "triangles": 7000,
        "tunnels": [([(218, -48, -50), (228, -48, -42), (238, -49, -28)], 16, 14), ([(250, -49, -12), (256, -46, 0), (266, -28.5, 38)], 15, 13)],
        "way": [(206, -48, -54), (226, -48, -44), (244, -49, -20), (256, -46, 0), (266, -28.5, 38)],
        "columns": [(251.6, -23.4, 1.4), (237.2, -16.0, 1.25)], "drips": 10, "keep": [],
    },
}


class Cave:
    """Measured terrain and everything that has to stay free, as functions of points in the axes of the model."""

    def __init__(self, name, folder):
        self.name, plan = name, CAVES[name]
        self.__dict__.update(plan)
        data = json.loads((folder.parent / "caves" / f"{self.id}.json").read_text())
        self.middle, self.floor, self.radii = data["centre"], data["floor"], data["radii"]
        self.eye = V((0, 0, self.middle[1] - self.floor))
        self.el, self.az, self.far = np.array(data["elevations"], np.float32), np.array(data["azimuths"], np.float32), np.array(data["distance"], np.float32)
        self.half = np.array([self.radii[0], self.radii[2], self.radii[1]], np.float32)  # Blender x, y, z
        flip = lambda q: self.at(*q)
        self.tubes = [([flip(q) for q in points], w, h) for points, w, h in plan["tunnels"]]
        self.way = [flip(q) for q in plan["way"]]
        self.pillars = [(*self.at(x, self.floor, z)[:2], r) for x, z, r in plan["columns"]]
        self.keep = [(*self.at(x, self.floor, z)[:2], r) for x, z, r in plan["keep"]]
        self.chimney = self.start = None
        if "shaft" in plan:
            x, z, r, low, high = plan["shaft"]
            self.chimney = (*self.at(x, 0, z)[:2], r, low - self.floor, high - self.floor)
            x, z, r, high = plan["launch"]
            self.start = (*self.at(x, 0, z)[:2], r, high)
        self.rest = self._rest()
        self.rings = []  # (x, y, radius): things that stand on the floor and get stones round their foot
        self._floor()

    def at(self, x, y, z):
        return V((self.middle[0] - x, z - self.middle[2], y - self.floor))

    def back(self, q):
        return (self.middle[0] - q[0], q[2] + self.floor, q[1] + self.middle[2])

    # terrain
    def dome(self, p):
        q = p / self.half
        a, b = np.sqrt((q * q).sum(-1)), np.sqrt(((q / self.half) ** 2).sum(-1))
        return (a * (a - 1) / np.maximum(b, 1e-4)).astype(np.float32)

    def tunnel(self, p):
        """(gap to the next tunnel wall without its floor, floor height there)"""
        best, low = np.full(p.shape[:-1], 1e3, np.float32), np.zeros(p.shape[:-1], np.float32)
        for points, width, high in self.tubes:
            for a, b in zip(points, points[1:]):
                side, floor = along(p, a, b)
                over = np.maximum(p[..., 2] - floor - (high - width / 2), 0)
                gap = np.hypot(side, over) - width / 2
                low = np.where(gap < best, floor, low)
                best = np.minimum(best, gap)
        return best, low

    def hole(self, p):
        if not self.chimney:
            return np.full(p.shape[:-1], 1e3, np.float32)
        x, y, r, low, high = self.chimney
        return np.maximum(np.hypot(p[..., 0] - x, p[..., 1] - y) - r, low + 6 - p[..., 2])

    def rays(self):
        el, az = np.meshgrid(np.radians(self.el), np.radians(self.az), indexing="ij")
        return np.stack([-np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)], -1).astype(np.float32)

    def _rest(self):
        """How much further out than the ellipsoid the terrain really is, per direction. Careful: the nearest of the neighbours counts."""
        p = np.array(self.eye, np.float32) + self.rays() * self.far[..., None]
        dome = self.dome(p)
        sure = (self.far > 0) & (p[..., 2] > 1.6) & (dome < self.tunnel(p)[0] - 0.5) & (dome < self.hole(p) - 0.5) & (np.abs(dome) < 2.6)
        out = np.where(sure, dome, 0)
        near = out.copy()
        for de in (-1, 0, 1):
            for da in (-1, 0, 1):
                e = np.clip(np.arange(len(self.el)) + de, 0, len(self.el) - 1)
                near = np.minimum(near, np.where(np.roll(sure, da, 1)[e], np.roll(out, da, 1)[e], 9))
        value, known = np.where(sure, near, 0).astype(np.float64), sure.astype(np.float64)
        filled, weight = value.copy(), known.copy()
        for _ in range(40):  # unknown directions take what their neighbours know
            s = sum(np.roll(filled * weight, d, 1) for d in (-1, 1)) + np.vstack([filled[1:] * weight[1:], filled[-1:] * weight[-1:]]) + np.vstack([filled[:1] * weight[:1], filled[:-1] * weight[:-1]])
            w = sum(np.roll(weight, d, 1) for d in (-1, 1)) + np.vstack([weight[1:], weight[-1:]]) + np.vstack([weight[:1], weight[:-1]])
            filled = np.where(sure, value, np.where(w > 0, s / np.maximum(w, 1e-6), 0))
            weight = np.where(sure, 1.0, np.minimum(w, 1) * 0.9)
        self.sure = sure
        return filled.astype(np.float32)

    def _floor(self):
        """Height of the ground from the rays that met it, on a grid of half studs."""
        p = (np.array(self.eye, np.float32) + self.rays() * self.far[..., None])[self.far > 0]
        out = np.hypot(p[:, 0] / self.half[0], p[:, 1] / self.half[1])
        p = p[(p[:, 2] < 1.7) & (out < 0.93)]
        nx, ny = int(self.half[0] * 4) + 9, int(self.half[1] * 4) + 9
        x, y = (np.arange(nx) - nx // 2) * 0.5, (np.arange(ny) - ny // 2) * 0.5
        rows = []
        for v in x:
            d = (p[None, :, 0] - v) ** 2 + (p[None, :, 1] - y[:, None]) ** 2
            w = 1 / (d + 0.25) ** 2
            rows.append((w * p[None, :, 2]).sum(1) / w.sum(1))
        self.ground_map = np.array(rows, np.float32)

    def ground(self, x, y):
        m = self.ground_map
        i, j = np.clip(np.asarray(x) * 2 + m.shape[0] // 2, 0, m.shape[0] - 1.001), np.clip(np.asarray(y) * 2 + m.shape[1] // 2, 0, m.shape[1] - 1.001)
        a, b = np.floor(i).astype(int), np.floor(j).astype(int)
        u, v = i - a, j - b
        out = (m[a, b] * (1 - v) + m[a, b + 1] * v) * (1 - u) + (m[a + 1, b] * (1 - v) + m[a + 1, b + 1] * v) * u
        return float(out) if np.ndim(out) == 0 else out.astype(np.float32)

    def gap(self, p):
        """Terrain without the floor: below 0 in the air. Also how far outside the hall a point is, and the local floor."""
        q = p.copy()
        q[..., 2] = np.maximum(q[..., 2], 1.3)
        way = q - np.array(self.eye, np.float32)
        r = np.maximum(np.sqrt((way * way).sum(-1)), 1e-3)
        el = np.degrees(np.arcsin(np.clip(way[..., 2] / r, -1, 1)))
        az = np.degrees(np.arctan2(-way[..., 0], way[..., 1])) % 360
        i, j = np.clip((el - self.el[0]) / 3, 0, len(self.el) - 1.001), az / 3
        i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int) % 120
        fi, fj, j1 = i - i0, j - np.floor(j), (j0 + 1) % 120
        rest = (self.rest[i0, j0] * (1 - fj) + self.rest[i0, j1] * fj) * (1 - fi) + (self.rest[i0 + 1, j0] * (1 - fj) + self.rest[i0 + 1, j1] * fj) * fi
        dome = self.dome(q) - rest.astype(np.float32)
        tube, low = self.tunnel(p)
        return np.minimum(np.minimum(dome, tube), self.hole(p)), dome, np.where(dome > 0.5, low, 0)

    # what stays free
    def free(self, p, half=4.75, high=9.35):
        """Below 0 inside the corridor of the way."""
        best = np.full(p.shape[:-1], 1e3, np.float32)
        for a, b in zip(self.way, self.way[1:]):
            side, floor = along(p, a, b)
            h = p[..., 2] - floor
            arch = (np.hypot(side / (half + 1.0), (h - 4.6) / (high - 2.6)) - 1) * half
            best = np.minimum(best, np.minimum(geo.smax(side - half, h - high, 0.5), arch))
        return best

    def off_way(self, x, y):
        q = np.array([[x, y, 0]], np.float32)
        return min(float(along(q, a, b)[0][0]) for a, b in zip(self.way, self.way[1:]))


def along(p, a, b):
    """Flat distance to a-b and the height of the line there."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    t = np.clip(((p[..., 0] - a[0]) * ex + (p[..., 1] - a[1]) * ey) / (ex * ex + ey * ey), 0, 1)
    return np.hypot(p[..., 0] - a[0] - ex * t, p[..., 1] - a[1] - ey * t).astype(np.float32), (a[2] + (b[2] - a[2]) * t).astype(np.float32)


# ---------------------------------------------------------------- the rock


def slabs(p, spacing, seed, much):
    """Broken plates of a roof: every cell of a loose pattern hangs at its own height and a little askew."""
    rng = np.random.default_rng(seed)
    n = 12
    shift, tilt, lift = rng.uniform(0.15, 0.85, (n, n, 2)), rng.uniform(-0.16, 0.16, (n, n, 2)), rng.uniform(-1, 1, (n, n))
    q = np.stack([p[..., 0] + geo.noise(p, 7, seed) * 1.2, p[..., 1] + geo.noise(p, 7, seed + 1) * 1.2], -1) / spacing
    cell = np.floor(q).astype(int)
    best, out = np.full(q.shape[:-1], 1e9), np.zeros(q.shape[:-1], np.float32)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            c = cell + np.array([dx, dy])
            m = c % n
            to = q - c - shift[m[..., 0], m[..., 1]]
            d = (to * to).sum(-1)
            near = d < best
            best = np.where(near, d, best)
            out = np.where(near, lift[m[..., 0], m[..., 1]] * much + (to * tilt[m[..., 0], m[..., 1]]).sum(-1) * spacing, out)
    return out.astype(np.float32)


def strata_of(c):
    return qf.beds(-6, c.half[2] + 8, c.dip, c.seed, [(-c.half[0] * 0.45, 0.25, 1.3), (c.half[0] * 0.5, -0.3, -1.5)], 1.35, 0.5, (1.2, 3.6))


def rock_field(c, strata, p):
    gap, dome, low = c.gap(p)
    h = strata.height(p)
    flat = np.hypot(p[..., 0], p[..., 1])
    steep = geo.step(0.45, 0.8, flat / np.maximum(np.sqrt(flat**2 + np.maximum(p[..., 2] - 3, 0) ** 2), 0.1))  # 1 at the walls, 0 in the roof
    turn = np.arctan2(p[..., 1], p[..., 0])
    mean = float(c.half[:2].mean())
    thick = 1.95 - strata.eaten(p, h, 0.2) * (0.65 + 0.35 * steep)
    thick = thick + strata.blocks(turn * 18, h, (3.5, 8.0), 1.0) * steep
    thick = thick + slabs(p, 5.2, c.seed, 0.95) * (1 - steep)
    thick = thick + geo.noise(p, 9, c.seed) * 0.8
    round_ = np.stack([np.cos(turn) * mean, np.sin(turn) * mean, p[..., 2] * 0.1], -1)
    cleft = geo.noise(round_, 2.6, c.seed + 2)
    thick = thick - np.clip(cleft - 0.28, 0, 1) * 4.2 * steep
    crack = geo.noise(p * np.array([1, 1, 0.45], np.float32), 1.7, c.seed + 12)
    thick = thick - np.clip(0.1 - np.abs(crack), 0, 1) * 5 * (geo.noise(p, 6, c.seed + 13) > 0.1) + geo.noise(p, 1.9, c.seed + 14) * 0.2
    foot = np.clip(1 - (p[..., 2] - low) / 2.6, 0, 1) ** 2
    thick = thick + foot * (0.9 + geo.noise(p, 3.4, c.seed + 3) * 0.9) * steep
    # mouth of a tunnel: a heavier ring of blocks, then the skin dives into the terrain
    out = dome + geo.noise(p, 3.5, c.seed + 5) * 0.9
    ring = geo.step(-3.5, -0.5, out) * geo.step(0.0, 0.6, (c.tunnel(p)[0] < dome + 0.5) * 1.0)
    thick = thick + ring * (0.7 + slabs(p[..., [2, 0, 1]], 3.4, c.seed + 9, 0.55))
    thick = np.clip(thick, NEAREST, FURTHEST)
    thick = thick - (thick + 1.4) * geo.step(1.6, 5.0, out)
    solid = -(gap + thick)
    for x, y, r in c.pillars:
        solid = pillar(c, strata, solid, p, h, x, y, r)
    solid = boulders(c, solid, p)
    solid = bosses(c, solid, p)
    air = c.free(p) + geo.noise(p, 2.8, c.seed + 6) * 0.5 - 0.4
    if c.start:
        x, y, r, high = c.start
        air = np.minimum(air, np.maximum(np.hypot(p[..., 0] - x, p[..., 1] - y) - r, p[..., 2] - high))
    for x, y, r in c.keep:
        air = np.minimum(air, np.maximum(np.hypot(p[..., 0] - x, p[..., 1] - y) - r, np.abs(p[..., 2]) - 6))
    solid = geo.smax(solid, -air, 0.35)
    # where the terrain itself leaves no room for that, a thin skin stays
    lean = np.where(out < 3, NEAREST, 0.0) - 1.4 * geo.step(2.6, 5.0, out)
    return np.minimum(solid, -(gap + lean))


def near(p, at, reach):
    """Slices of the grid round a place, so that a stone does not cost the whole hall."""
    first, cell, out = p[0, 0, 0], p[1, 0, 0, 0] - p[0, 0, 0, 0], []
    for axis in range(3):
        a, b = (at[axis] - reach[axis] - first[axis]) / cell, (at[axis] + reach[axis] - first[axis]) / cell
        out.append(slice(max(int(a), 0), max(int(b) + 2, 1)))
    return tuple(out)


def pillar(c, strata, solid, p, h, x, y, r):
    """Flowstone grew over a pier of the same beds: waist above the middle, wide foot, the head opens into the roof."""
    top = float(c.half[2]) * math.sqrt(max(1 - (x / c.half[0]) ** 2 - (y / c.half[1]) ** 2, 0.05))
    s = near(p, (x, y, top / 2), (r * 5, r * 5, top))
    q = p[s]
    t = np.clip(q[..., 2] / top, 0, 1)
    cx, cy = x + 0.5 * np.sin(q[..., 2] * 0.35 + x), y + 0.4 * np.sin(q[..., 2] * 0.28 + y)
    wide = r * (0.85 + 1.0 * np.clip(1 - t / 0.3, 0, 1) ** 2 + 1.5 * np.clip((t - 0.66) / 0.34, 0, 1) ** 2)
    a = np.arctan2(q[..., 1] - cy, q[..., 0] - cx)
    wide = wide * (1 + 0.13 * np.cos(4 * a + q[..., 2] * 0.25 + x) + 0.06 * np.cos(7 * a + x)) - strata.eaten(q, h[s], 0.2) * 0.42 + geo.noise(q, 2.2, c.seed + 7) * 0.3
    solid = solid.copy()
    solid[s] = geo.smin(solid[s], (np.hypot(q[..., 0] - cx, q[..., 1] - cy) - wide) * 0.9, 1.3)
    return solid


def boulders(c, solid, p):
    """Fallen stones along the foot of the wall, grown together with it."""
    rng = random.Random(c.seed * 5)
    solid, count, tries = solid.copy(), 0, 0
    while count < 15 and tries < 200:
        tries += 1
        a = rng.uniform(0, TAU)
        size = [rng.uniform(2.0, 4.6), rng.uniform(1.8, 3.4), rng.uniform(1.5, 3.4)]
        far = rng.uniform(1.6, 3.4)
        d = V((math.cos(a), math.sin(a), 0))
        edge = 1 / math.sqrt((d.x / c.half[0]) ** 2 + (d.y / c.half[1]) ** 2)
        at = d * (edge - far) + UP * size[2] * rng.uniform(0.1, 0.3)
        if c.off_way(at.x, at.y) < 5.2 + size[0] * 0.45:
            continue
        s = near(p, at, [max(size)] * 3)
        solid[s] = geo.smin(solid[s], geo.facets(p[s], at, size, 11, c.seed * 9 + tries, 0.18, geo.spin(rng.uniform(-20, 20), rng.uniform(-20, 20), math.degrees(a))), 0.3)
        count += 1
    return solid


def drip_places(c):
    """Groups of dripstones: (x, y, length, radius, standing partner). None hangs lower than 10.5 over a way."""
    if hasattr(c, "stones"):
        return c.stones
    rng, out, tries = random.Random(c.seed * 3 + 1), [], 0
    groups = []
    while len(groups) < 5 and tries < 400:
        tries += 1
        a, f = rng.uniform(0, TAU), rng.uniform(0.15, 0.72)
        x, y = math.cos(a) * c.half[0] * f, math.sin(a) * c.half[1] * f
        if any(math.hypot(x - u, y - v) < 8.5 for u, v in groups) or any(math.hypot(x - u, y - v) < 5 for u, v, _ in c.pillars):
            continue
        if c.start and math.hypot(x - c.start[0], y - c.start[1]) < 11:
            continue
        groups.append((x, y))
    each = [c.drips // len(groups) + (i < c.drips % len(groups)) for i in range(len(groups))]
    for (gx, gy), n in zip(groups, each):
        for i in range(n):
            a = i * 2.4 + gx
            x, y = gx + math.cos(a) * (0 if i == 0 else rng.uniform(1.3, 2.7)), gy + math.sin(a) * (0 if i == 0 else rng.uniform(1.3, 2.7))
            roof = c.half[2] * math.sqrt(max(1 - (x / c.half[0]) ** 2 - (y / c.half[1]) ** 2, 0.05))
            off = c.off_way(x, y)
            long = (rng.uniform(0.3, 0.42) if i == 0 else rng.uniform(0.1, 0.24)) * roof
            if off < 6.2:
                long = min(long, roof - 2.5 - 10.5)
            if long < 0.9 or any(math.hypot(x - u, y - v) < r * 1.9 + 1.6 for u, v, r in c.pillars):
                continue
            stand = off > 7.2 and i < 2 and all(math.hypot(x - u, y - v) > r + 0.5 for u, v, r in c.keep)
            out.append((x, y, long, 0.34 + long * 0.085, stand))
    c.stones = out
    return out


def bosses(c, solid, p):
    """The roof bulges down where a dripstone grows, and the floor of the wall foot where one stands."""
    solid = solid.copy()
    for x, y, long, r, stand in drip_places(c):
        roof = c.half[2] * math.sqrt(max(1 - (x / c.half[0]) ** 2 - (y / c.half[1]) ** 2, 0.05)) - 1.6
        s = near(p, (x, y, roof), (r * 6, r * 6, 4))
        q = p[s]
        cone = np.hypot(q[..., 0] - x, q[..., 1] - y) - (r * 1.15 + np.maximum(q[..., 2] - (roof - 1.2), -3) * 0.9)
        solid[s] = geo.smin(solid[s], cone * 0.75, 1.0)
    return solid


def dripstones(c, tree):
    """Lofted stones on the bosses: they start as wide as the boss and in the colour of the roof."""
    out, rng = [], random.Random(c.seed)
    for i, (x, y, long, r, stand) in enumerate(drip_places(c)):
        p, n = qf.hit(tree, (x, y, 4.0), UP)
        if p is None:
            continue
        out.append(stone(p, long, r, c.seed * 11 + i, True, 8 if long > 3 else 6, 6 if long > 3 else 4, tree))
        if stand:
            high = min(long * 0.75 + 0.8, 5.0)
            melts = c.name == "spore"  # the other four keep the stone that is uploaded; their floor piece covers the feet
            out.append(stone(V((x, y, c.ground(x, y) if melts else -0.1)), high, r * 1.15, c.seed * 13 + i, False, 8, 6, None, melts))
            c.rings.append((x, y, r * 1.9))
            a = max((i / 12 * TAU for i in range(12)), key=lambda a: c.off_way(x + math.cos(a) * 2, y + math.sin(a) * 2))  # on the side away from the way
            out.append(stone(V((x + math.cos(a) * r * 2.3, y + math.sin(a) * r * 2.3, c.ground(x + math.cos(a) * r * 2.3, y + math.sin(a) * r * 2.3) if melts else -0.1)), high * 0.45, r * 0.75, c.seed * 17 + i, False, 6, 4, None, melts))
            c.rings.append((x + math.cos(a) * r * 2.3, y + math.sin(a) * r * 2.3, r * 1.3))
    return out


def stone(at, long, r, seed, down, sides, rows, tree=None, skirt=False):
    """Flowstone cone. Hanging: a broad collar, then slim with a fine tip. Standing: a stack of worn rings with a blunt top."""
    rng = random.Random(seed)
    sign, phase, lobes = -1 if down else 1, rng.uniform(0, TAU), rng.choice((3, 4))
    lean = V((rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), 0)) * long
    base, rings, tones = mix(SIDE, GAP, 0.25), [], []
    steps = [-1.3 / long] + [(i / rows) ** (1.25 if down else 1.0) for i in range(rows)] + [1.0]
    for i, t in enumerate(steps):
        s = max(t, 0)
        if i == len(steps) - 1:
            rings.append([at + lean + UP * sign * long])
            tones.append([WORN])
            break
        if down:
            w = (1 - s) ** 0.9 * 0.85 + 0.08 + 1.2 * max(1 - s / 0.28, 0) ** 2 + (0.9 if t < 0 else 0)
            w *= 1 + (0.1 if i % 2 else -0.06) * (1 - s)
        else:
            w = 1.0 - 0.72 * s + 0.22 * max(1 - s / 0.2, 0) ** 2 + (0.2 if t < 0 else 0)
            own = rng.uniform(1.1, 1.2) if i % 2 else rng.uniform(0.82, 0.92)
            if skirt:
                own = (own + 2) / 3
            w *= own
            if skirt and i < 4:  # from the third ring down it only gets wider: 0.25 over the ground, then under it
                w = (2.3, 1.7, 1.38, 1.12)[i]
        ring, paint = [], []
        for q in range(sides):
            a = q / sides * TAU
            f = 1 + 0.15 * math.cos(lobes * a + phase + s * 1.5) + rng.uniform(-0.05, 0.05)
            e = at + lean * s * s + V((math.cos(a) * r * w * f, math.sin(a) * r * w * f, (sign * long * t if not skirt or i > 2 else (-0.95, 0.0, 0.6)[i]) + 0.12 * r * math.sin(a * 2 + i) * (not skirt or i > 1)))
            if tree and i < 2:  # the collar lies on the roof wherever that is
                roof, _ = qf.hit(tree, (e.x, e.y, at.z - 2.5), UP, 6)
                e.z = at.z + min(max((roof.z if roof else at.z) - at.z, -0.9), 1.3) + (0.35 if i == 0 else -0.12)
            ring.append(e)
            c = mix(mix(base, GAP, 0.45 if skirt and i < 2 else 0), WORN, min(s * (0.75 if skirt else 1.05) + (0.15 if i % 2 else 0) * (s > 0), 0.85))
            paint.append(mix(c, GAP, 0.5 * max(0, -math.cos(lobes * a + phase + s * 1.5)) * (1 - s)))
        rings.append(ring)
        tones.append(paint)
    return qf.outward(qf.loft(rings, tones, cap=(False, False)))


def settle(ob, clay, field):
    """The reduction throws single points off the surface, mostly at open borders. They go back to their neighbours; what stays thin is closed."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    moved = 0
    for _ in range(8):
        d = np.abs(geo.sample(field, clay, np.array([v.co[:] for v in bm.verts], np.float32)))
        bad = [v for v, e in zip(bm.verts, d) if e > 0.45 and v.link_edges]
        for v in bad:
            v.co = v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), V()) / len(v.link_edges), 0.7)
        moved += len(bad)
        if not bad:
            break
    bm.verts.ensure_lookup_table()
    d = np.abs(geo.sample(field, clay, np.array([v.co[:] for v in bm.verts], np.float32)))
    stray = [v for v, e in zip(bm.verts, d) if e > 0.9 and v.is_boundary]
    bmesh.ops.delete(bm, geom=stray, context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.12)
    count = 0
    for _ in range(4):
        needles = [f for f in bm.faces if (long := max(e.calc_length() for e in f.edges)) > 1.2 and f.calc_area() * 2 / long < 0.3 and any(e.is_boundary for e in f.edges)]
        bmesh.ops.delete(bm, geom=needles, context="FACES")
        count += len(needles)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    print("SETTLE", moved, "moves", len(stray), "stray", count, "needles")


def lump(at, size, seed, corners=8, tone=1.0, turn=None, lie=UP):
    """Broken stone from few corners: hull of points on a squared ball. 2 x corners - 4 triangles."""
    rng = random.Random(seed)
    spin = rng.uniform(0, TAU) if turn is None else turn
    lean = min(size[2] / max(size[:2]) * 1.2, 1)  # plates lie flat
    tilt = UP.rotation_difference(V(lie)).to_matrix() @ Matrix.Rotation(spin, 3, "Z") @ Matrix.Rotation(rng.uniform(-0.22, 0.22) * lean, 3, "X") @ Matrix.Rotation(rng.uniform(-0.22, 0.22) * lean, 3, "Y")
    bm = bmesh.new()
    for i in range(corners):
        z = 1 - 2 * (i + 0.5) / corners
        a = i * 2.399963 + rng.uniform(-0.4, 0.4)
        q = V((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
        q = q / max(abs(x) for x in q) * 0.62 + q * 0.36
        bm.verts.new(V(at) + tilt @ V([x * e / 2 * rng.uniform(0.85, 1.1) for x, e in zip(q, size)]))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ob = k._object("Lump", bm, SIDE)
    low, high = min(v.co.z for v in ob.data.vertices), max(v.co.z for v in ob.data.vertices)
    k._paint(ob, [mix(mix(GAP, SIDE, 0.75), TOP, (v.co.z - low) / max(high - low, 0.01)) if tone == 1.0 else tuple(x * tone for x in mix(mix(GAP, SIDE, 0.75), TOP, (v.co.z - low) / max(high - low, 0.01))) for v in ob.data.vertices])
    return ob


def sockets(c, tree):
    """Spore cave: stones round the crystals in the wall, so that they grow out of a pocket."""
    c.pockets, out = [], []
    if c.name != "spore":
        return out
    for n, (a, z) in enumerate(((math.radians(-62), 8.5), (math.radians(-118), 12.0))):
        p, d = wall(c, tree, a, z)
        flat = V((-d.y, d.x, 0))
        c.pockets.append((p, d))
        side = -1 if n else 1
        for i, (u, up, size) in enumerate(((0.2, -1.5, (3.8, 2.6, 1.7)), (-1.75, -0.2, (1.7, 2.3, 2.9)), (1.85, 0.1, (1.5, 2.1, 2.2)), (-0.6, 1.9, (3.0, 2.2, 1.5)))):
            at, _ = wall(c, tree, a + side * u / 24, z + up)  # broken blocks of the bed: a broad one below, a lintel above
            out.append(lump(at.lerp(p + flat * side * u + UP * up, 0.5) + d * 0.25, size, 700 + n * 20 + i, 10, 1.0, a + math.pi / 2 + 0.2 * math.sin(i * 2.3)))
            geo.paint(out[-1], lambda q, m, ob=out[-1]: geo.blend(np.array([x.color[:3] for x in ob.data.color_attributes["Col"].data]), *violet_tone(c, q, m)))
    return out


def lifted(ob, least=0.44):
    """No corner goes near black: lamps in the caves are few."""
    layer = ob.data.color_attributes["Col"].data
    for d in layer:
        high = max(d.color[:3])
        if high < least:
            f = (least + high) / 2 / max(high, 0.01)
            d.color = (*(min(x * f, 1) for x in d.color[:3]), 1)
    return ob


def lining(c):
    """The stone piece: skin, pillars, boulders and dripstones as one mesh."""
    strata = strata_of(c)
    low = (-c.half[0] - 6.5, -c.half[1] - 6.5, -4.2)
    high = (c.half[0] + 6.5, c.half[1] + 6.5, c.half[2] + 3.5)
    clay = geo.Clay(low, high, 0.5 if c.half[2] > 30 else 0.42)
    field = rock_field(c, strata, clay.p)

    def drop(q):
        q = q.astype(np.float32)
        gap, dome, floor = c.gap(q)
        return (gap > 0.35) | (q[:, 2] < np.minimum(floor, 0) - 1.5) | (q[:, 2] < floor - 1.5)

    ob = geo.calm(clay.mesh(field, c.triangles, drop, 1, 0.02, "Rock"))
    settle(ob, clay, field)
    bend = ob.data.attributes.new("edge", "FLOAT", "POINT")
    bend.data.foreach_set("value", np.asarray(geo.edges_of(ob), np.float32))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(34)])
    bm.to_mesh(ob.data)
    bm.free()
    corner = np.array([x.value for x in ob.data.attributes["edge"].data], np.float32)

    def fn(p, n):
        q = geo.inside_of(ob, p)
        i = strata.index(strata.height(q))
        side = np.array(SIDE) * np.clip(strata.tone[i] ** 1.5, 0.74, 1.16)[:, None]
        col = geo.blend(side, np.array(GAP), geo.step(-0.35, -0.9, n[:, 2]) * 0.3)
        col = np.where((strata.dark[i] & (n[:, 2] < 0.6))[:, None], geo.blend(col, np.array(GAP), np.full(len(p), 0.55)), col)
        col = geo.blend(col, np.array(TOP), geo.step(0.3, 0.75, n[:, 2]))
        wet = geo.noise(np.stack([p[:, 0], p[:, 1], p[:, 2] * 0.12], -1), 2.2, c.seed + 8)
        col = geo.blend(col, np.array(GAP), np.clip(wet - 0.3, 0, 1) * 0.7 * (np.abs(n[:, 2]) < 0.6))
        if "tone" in LOOK[c.name]:
            col = geo.blend(col, *LOOK[c.name]["tone"](c, p, n))
        col = geo.blend(col, np.array(WORN), np.clip(corner * 2.6, 0, 1) * 0.65)
        return geo.blend(col, np.array(GAP), np.clip(-corner * 2.2, 0, 1) * 0.6)

    geo.paint(ob, fn)
    c.tree = k._tree_of(ob)
    ob = k.keep([ob] + dripstones(c, c.tree) + sockets(c, c.tree), "Rock")
    for layer in [a.name for a in ob.data.attributes if a.name == "edge"]:
        ob.data.attributes.remove(ob.data.attributes[layer])
    return lifted(k.finish(ob, shade=0.3, shade_color=(0.5, 0.48, 0.52), light=0.05, ground=0.0, reach=4, mottled=0.05, smooth_angle=34))


# ---------------------------------------------------------------- what makes each cave its own place

SHADE = (0.45, 0.42, 0.5)
TEAL, AMBER, VIOLET, BLUE = rgb(110, 176, 168), rgb(226, 160, 84), rgb(164, 150, 196), rgb(112, 160, 208)  # the only colours that glow
HONEY, RESIN_DEEP, RESIN_PALE = rgb(172, 104, 46), rgb(88, 48, 30), rgb(214, 160, 92)
RESIN_RIM, RESIN = rgb(120, 72, 26), rgb(196, 128, 48)  # old resin: dark where it is thin over rock, warm where it is thick, never a pale seam
BONE, OCHRE = qf.BONE, qf.OCHRE


def wall(c, tree, angle, z, back=0.0):
    """Point on the skin of the cave in this direction (radians, Blender axes) and height; `back` steps away from it."""
    d = V((math.cos(angle), math.sin(angle), 0))
    edge = 1 / math.sqrt((d.x / c.half[0]) ** 2 + (d.y / c.half[1]) ** 2)
    p, n = qf.hit(tree, d * edge * 0.45 + UP * z, d)
    return (p if p else d * edge * math.sqrt(max(1 - (z / c.half[2]) ** 2, 0.1))) - d * back, d


def roof_at(tree, x, y, z=6.0):
    p, _ = qf.hit(tree, (x, y, z), UP)
    return p or V((x, y, 12))


def bead(glow, q, w, color, tall=1.5):
    """Drop of light: 6 triangles."""
    ring = [V(q) + fl.polar(s * TAU / 3 + w * 40) * w for s in range(3)]
    glow.patch([V(q) + UP * w * tall, *ring, V(q) - UP * w * tall], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)], [color] * 5, UP, V(q), 1)


def crust(c, tree, angle, spread, foot, head, nx, nz, thick, tone, name="Crust"):
    """Something that ran down the wall: a skin over the real rock that spans its clefts, the border runs into the stone.
    foot(u), head(u) = heights of the lower and upper edge, thick(u, v), tone(u, v, bulge); u -1..1, v 0..1."""
    reach, height = np.zeros((nx, nz)), np.zeros((nx, nz))
    way = []
    for i in range(nx):
        u = -1 + 2 * i / (nx - 1)
        a = angle + u * spread
        way.append(V((math.cos(a), math.sin(a), 0)))
        for j in range(nz):
            z = foot(u) + (head(u) - foot(u)) * j / (nz - 1)
            height[i, j] = z
            reach[i, j] = (wall(c, tree, a, max(z, 0.4))[0]).to_2d().length
    own = reach.copy()
    for _ in range(2):  # hangs free over what lies deeper, smooth over what stands out
        pad = np.pad(reach, 1, mode="edge")
        reach = np.minimum(reach, (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]) / 4)
    verts, paints = [], []
    for j in range(nz):
        for i in range(nx):
            u, v = -1 + 2 * i / (nx - 1), j / (nz - 1)
            rim = i in (0, nx - 1) or j in (0, nz - 1)
            verts.append(way[i] * (own[i, j] + 0.45 if rim else reach[i, j] - thick(u, v)) + UP * height[i, j])
            paints.append(tone(u, v, thick(u, v) - 0.5 * (thick(u, v - 0.08) + thick(u, v + 0.08))))
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)]
    return make(verts, faces, paints[0], paints, face_out=tuple(-way[nx // 2]), name=name)


def shroom(flesh, glow, at, high, size, lean, seed, color, light, sides=9):
    """Slim stalk, hat with a torn edge, pale below; only a few drops at the edge glow."""
    rng = random.Random(seed)
    at, lean = V(at), V((*lean, 0))
    top = at + lean * high + UP * high
    pts = [at - UP * 0.5, at + lean * high * 0.15 + UP * high * 0.35, at + lean * high * 0.55 + UP * high * 0.72, top]
    flesh.stick([(p, size * f) for p, f in zip(pts, (0.24, 0.13, 0.11, 0.14))], [mix(C["bark"], BONE, 0.35), mix(BONE, C["bark"], 0.3), BONE], 5)
    way = (lean * 0.6 + UP).normalized()
    side = way.orthogonal().normalized()
    other = way.cross(side)
    dome, rim, inner, n = [], [], [], sides
    for i in range(n):
        a = i / n * TAU
        d = side * math.cos(a) + other * math.sin(a)
        w = 1 + 0.12 * math.sin(i * 2.4 + seed) + rng.uniform(-0.05, 0.05)
        drop = 0.2 + 0.14 * math.sin(i * 1.9 + seed)
        dome.append(top + d * size * 0.55 * w + way * size * 0.34)
        rim.append(top + d * size * w - way * size * drop)
        inner.append(top + d * size * 0.92 * w - way * size * (drop + 0.02))
    tip = top + way * size * 0.58 + side * size * 0.1
    dark, pale = mix(color, C["bark_dark"], 0.35), mix(color, BONE, 0.45)
    flesh.patch([tip, *dome, *rim], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [q for i in range(n) for q in ((1 + i, 1 + n + i, 1 + n + (i + 1) % n), (1 + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n))], [color] + [dark if i % 2 else color for i in range(n)] + [pale] * n, way, top - way * size * 0.5, 0.75)
    flesh.patch([top + way * size * 0.08, *inner], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], [mix(BONE, color, 0.3)] + [mix(BONE, light, 0.35) if i % 2 else mix(BONE, color, 0.5) for i in range(n)], -way)
    for i in range(seed % 2, n, 3):
        bead(glow, rim[i] - UP * size * 0.05, 0.045 + size * 0.03, light)


def shroom_group(c, tree, flesh, glow, angle, seed, count, big, color, light):
    rng = random.Random(seed)
    foot, d = wall(c, tree, angle, 1.4, 1.3)
    flat = V((-d.y, d.x, 0))
    for i in range(count):
        s = big * (1 if i == 0 else rng.uniform(0.3, 0.7))
        p = foot + flat * (0 if i == 0 else rng.uniform(-1, 1) * big * 1.5) - d * (0 if i == 0 else rng.uniform(0.2, 1.4))
        if c.off_way(p.x, p.y) < 5.0 + s:
            continue
        shroom(flesh, glow, (p.x, p.y, c.ground(p.x, p.y) + 0.05 if c.name == "spore" else 0), s * 3.1, s, (-d.x * 0.14 + rng.uniform(-0.1, 0.1), -d.y * 0.14 + rng.uniform(-0.1, 0.1)), seed + i, color, light, 9 if s > 0.7 else 7)


def crystal(at, way, long, r, color, tip):
    """Six-sided, a blunt slanted point; worn at the foot."""
    way = V(way).normalized()
    a = way.orthogonal().normalized()
    b = way.cross(a)
    ring = lambda t, f: [V(at) + way * long * (t + 0.05 * math.sin(i * 2.1 + long)) + (a * math.cos(i * TAU / 6) + b * math.sin(i * TAU / 6) * 0.82) * r * f for i in range(6)]
    verts = ring(-0.18, 1.0) + ring(0.74, 0.86) + [V(at) + way * long + a * r * 0.15]
    faces = [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)]
    return mat(GLASS, make(verts, faces, color, [mix(color, C["bark_dark"], 0.45)] * 6 + [mix(color, tip, 0.45)] * 6 + [tip], name="Crystal"))


def crystals(at, way, seed, count, long, glow, light=VIOLET):
    """Druse: the longest in the middle, the others lean away from it."""
    rng, out = random.Random(seed), []
    way = V(way).normalized()
    a = way.orthogonal().normalized()
    for i in range(count):
        t = rng.uniform(0, TAU)
        off = (a * math.cos(t) + way.cross(a) * math.sin(t)) * (0 if i == 0 else 1)
        high = long * (1 if i == 0 else rng.uniform(0.35, 0.75))
        aim = (way + off * rng.uniform(0.35, 0.7)).normalized()
        color = mix(rgb(88, 78, 112), rgb(112, 102, 130), rng.random())
        p = V(at) + off * long * 0.14
        out += crystal(p, aim, high, high * 0.1 + 0.1, color, rgb(146, 134, 172))
        if i < 2:
            bead(glow, p + aim * (high + 0.04), 0.09, light, 1.3)
    return out


def finished(parts, leaves=None, flesh=None, glow=None, reach=2.0):
    if glow and glow.points:
        parts = parts + mat(GLOW, glow.object("Glow"))
    pieces = o.done(parts, reach=reach, shade=0.42, ground=0.0, smooth=38)
    if leaves and leaves.points:
        pieces[LEAVES] = leaves.object("Leaves")
    if flesh and flesh.points:
        small = flesh.object("Flesh")
        pieces[FLESH] = k.keep([pieces[FLESH], small], "Flesh") if FLESH in pieces else small
    return pieces


def pillar_boxes(c):
    out = []
    for x, y, r in c.pillars:
        top = float(c.half[2]) * math.sqrt(max(1 - (x / c.half[0]) ** 2 - (y / c.half[1]) ** 2, 0.05))
        out.append(qt.solid((x, y, top * 0.44), (r * 2.0, r * 2.0, top * 0.92)))
        out.append(qt.solid((x, y, 1.1), (r * 2.5, r * 2.5, 3.2)))
    return out


def lamps_of(*rows):
    """(x, y, z), colour 0..255, range"""
    return {
        "anchors": {f"lamp_{i + 1}": qt.spot(*at) for i, (at, _, _) in enumerate(rows)},
        "lamps": [(at, rgb(*color), reach) for at, color, reach in rows],
        "light": "Lights: " + "; ".join(f"lamp_{i + 1} rgb({', '.join(map(str, color))}) range {reach} brightness {'1.6' if i == 0 else '1.1'}" for i, (_, color, reach) in enumerate(rows)) + ".",
    }


def spread_out(pools, much=1.1):
    """The surface reaches into the rim: its outline has half the corners of the bowl."""
    for ob in pools:
        middle = ob.data.vertices[0].co.copy()
        for v in ob.data.vertices:
            v.co = middle + (v.co - middle) * much
    return pools


def glow_detail(c, tree):
    """Sinter terraces below the flowstone, daylight from the shaft beside them."""
    flesh, leaves, glow = qf.skin_of(1), qf.skin_of(2), qf.skin_of(3)
    angle = math.atan2(2.0, 16.5)
    bowls = [qf.bowl(16.2, 2.0, 4.1, 3.5, 0.95, 24, 3, low=-1.6, floor=0.5), qf.bowl(11.0, 4.7, 1.9, 1.5, 0.5, 14, 5, low=-1.4, floor=0.3), qf.bowl(11.6, -1.1, 1.5, 1.2, 0.36, 12, 8, low=-1.4, floor=0.25)]
    ledges = ((0.12, 0.9), (0.34, 0.75), (0.58, 0.8), (0.8, 0.9))

    def thick(u, v):
        t = 0.35 + 1.2 * max(0.2 - v, 0) * 5 * (1 - abs(u)) + 0.22 * math.cos(u * 10 + math.sin(v * 5))
        for low, far in ledges:
            s = (v - low - 0.03 * math.sin(u * 5 + low * 9)) / 0.17
            if 0 <= s <= 1:
                t += far * (1 - s) ** 1.5 * min(s * 7, 1) * (1 - u * u * 0.6)
        return t

    def tone(u, v, bulge):
        p = mix(rgb(148, 136, 122), rgb(196, 186, 168), min(max(bulge * 1.6 + 0.15, 0), 1))
        p = mix(p, rgb(150, 112, 78), 0.45 * max(0, math.sin(u * 8 + 1 + math.sin(v * 4))))
        p = mix(p, rgb(92, 84, 82), min(max(-bulge * 2, 0) + 0.3 * max(0, math.sin(u * 13 + 2)), 0.7))
        return mix(p, rgb(108, 106, 108), min(abs(u) ** 3 + max(v - 0.6, 0) * 2.2, 0.95))

    parts = mat(SINTER, o.recolor([a for a, _ in bowls], lambda p, q: mix(q, rgb(112, 106, 104), 0.5)) + [crust(c, tree, angle, 0.34, lambda u: -0.8 + 2.2 * abs(u) ** 3, lambda u: 12.6 - 5.5 * abs(u - 0.2) ** 1.5 + 0.8 * math.sin(u * 7), 13, 15, thick, tone)]) + mat(WATER, spread_out(o.recolor([b for _, b in bowls], lambda p, q: mix(q, rgb(58, 92, 96), 0.45))))
    x, y, r, *_ = c.chimney
    rng = random.Random(7)
    for a, s in ((angle + 0.3, 1.5), (angle - 0.45, 1.6)):
        p, d = wall(c, tree, a, 3.2 if a > angle else 2.2)
        qf.fern_at(leaves, p, -d, s, rng, 4)
    shroom_group(c, tree, flesh, glow, angle + 0.6, 410, 4, 1.15, rgb(96, 122, 112), TEAL)
    shroom_group(c, tree, flesh, glow, angle - 2.35, 430, 4, 0.95, rgb(134, 110, 84), TEAL)
    facts = lamps_of(((x, y, 17.5), (196, 222, 228), 34), ((13.2, 1.8, 5.0), (128, 200, 190), 20), ((-13, 7.0, 7.5), (232, 184, 128), 24))
    facts["anchors"].update(splash=qt.spot(16.2, 2.0, 0.85), shaft=qt.spot(x, y, 20))
    facts["boxes"] = pillar_boxes(c) + [qt.solid((16.4, 2.0, 0.0), (7.6, 6.2, 0.9), walk=True), qt.solid((11.0, 4.7, -0.2), (3.4, 2.7, 0.8), walk=True), qt.solid((11.6, -1.1, -0.3), (2.7, 2.1, 0.8), walk=True)]
    facts["note"] = "Water of the big bowl 0.75 over the floor. BL-04 stays free: 8 studs round its foot, nothing of the detail hangs inside the shaft."
    return finished(parts, leaves, flesh, glow), facts


def spore_detail(c, tree):
    """An old giant that leans out of the wall; where its spores settled, violet-grey crystals grew."""
    flesh, leaves, glow, parts = qf.skin_of(11), qf.skin_of(12), qf.skin_of(13), []
    rng = random.Random(5)
    pale, skin, old = rgb(140, 124, 112), rgb(112, 90, 90), rgb(74, 60, 62)
    path = [(1.8, -19.3, -1.0, 3.5), (1.5, -18.5, 2.2, 2.55), (0.1, -17.4, 7.0, 2.05), (-1.0, -15.4, 12.0, 1.8), (-0.3, -13.2, 16.6, 1.9), (0.1, -12.6, 18.6, 2.4)]
    trunk = fl.limb(path, sides=12, steps=2, lobes=5, depth=0.2, twist=0.16, seed=3)
    parts += mat(FLESH, o.recolor(trunk, lambda p, q: mix(mix(pale, old, min(max(0.45 + 0.9 * noise.noise(V((p.x * 1.6, p.y * 1.6, p.z * 0.25))), 0), 1)), SIDE, max(1 - p.z / 4, 0) * 0.5)))
    top, way = V((0.1, -12.4, 18.4)), V((0.06, 0.2, 1)).normalized()
    a0 = way.orthogonal().normalized()
    b0, n = way.cross(a0), 26
    rim = lambda q: 1 + 0.1 * math.sin(2 * q + 1) + 0.06 * math.sin(5 * q) - 0.24 * math.exp(-(((q - 1.1 + math.pi) % TAU - math.pi) / 0.2) ** 2)
    rows, tones, edge = [], [], []
    plan = ((0.26, 3.3, 0), (0.55, 2.5, 0), (0.8, 1.0, 0), (0.95, -0.7, 0), (1.0, -1.7, 0), (0.9, -1.25, 1), (0.58, -0.25, 1), (0.2, 0.1, 0))
    rows.append([top + way * 3.5])
    tones.append([old])
    for j, (f, h, gill) in enumerate(plan):
        row, paint = [], []
        for i in range(n):
            q = i / n * TAU
            w = f * (1 + (rim(q) - 1) * f)
            sag = 0.5 * math.sin(3 * q + 0.7) * f**3
            odd = i % 2
            p = top + (a0 * math.cos(q) + b0 * math.sin(q)) * 8.4 * w + way * (h - sag + (0.34 if odd else -0.34) * gill + (0.1 if odd else -0.1) * (j < 4))
            row.append(p)
            if j < 5:
                t = mix(old, skin, 0.3 + 0.5 * f + (0.15 if odd else 0))
                t = mix(t, pale, 0.55 * max(f - 0.85, 0) / 0.15 + 0.35 * max(noise.noise(p * 0.5), 0))
            else:
                t = mix(pale, old, 0.55 if odd else 0.1)
            paint.append(t)
            if j == 4:
                edge.append(p)
        rows.append(row)
        tones.append(paint)
    rows.append([top + way * 0.2])
    tones.append([old])
    cap = qf.loft(rows, tones)
    bm = bmesh.new()
    bm.from_mesh(cap.data)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(cap.data)
    bm.free()
    parts += mat(FLESH, cap)
    bark = k._tree_of(trunk)
    for z, turn, size in ((4.4, 2.2, 1.9), (5.9, 1.0, 1.3), (7.3, 2.6, 1.5), (11.0, 1.7, 1.25)):  # half brackets on the outside of the stem
        f = next(i for i, q in enumerate(path) if q[2] > z)
        t = (z - path[f - 1][2]) / (path[f][2] - path[f - 1][2])
        axis, rows, tones = V(path[f - 1][:3]).lerp(V(path[f][:3]), t), [], []
        for j, (reach, lift) in enumerate(((-0.35, 0.5), (0.45, 0.42), (0.85, 0.2), (1.0, -0.04), (0.8, -0.2), (0.35, -0.42), (-0.35, -0.8))):
            row, paint = [], []
            for i in range(7):
                q = (-1 + i / 3) * 0.62
                e = fl.polar(turn + q)
                at = axis + UP * lift * size
                on, _ = qf.hit(bark, at + e * 8, -e)
                on = on if on else at + e * 1.8
                round_ = math.sqrt(max(1 - (i / 3 - 1) ** 2, 0)) if 0 < j < 6 else 1
                row.append(on + e * (reach * size * round_ - 0.12) + UP * 0.05 * math.sin(i * 2.3 + z))
                paint.append((old, old, skin if i % 2 else old, pale, mix(pale, skin, 0.4), mix(pale, old, 0.5), old)[j])
            rows.append(row)
            tones.append(paint)
        verts, paints = [q for row in rows for q in row], [q for row in tones for q in row]
        faces = [(j * 7 + i, j * 7 + i + 1, j * 7 + i + 8, j * 7 + i + 7) for j in range(6) for i in range(6)]
        shelf = make(verts, faces, old, paints, face_out=tuple(fl.polar(turn)), name="Shelf")
        parts += mat(FLESH, shelf)
    for i in range(0, n, 2):  # threads of spores below the edge
        p = edge[i]
        if math.hypot(p.x / c.half[0], p.y / c.half[1]) > 0.72:
            continue
        long = rng.uniform(0.9, 3.2)
        leaves.strip([p + UP * 0.1, p - UP * long * 0.5 + fl.polar(i) * 0.06, p - UP * long], fl.polar(i * 1.3), 0.07, (old, VIOLET), fl.polar(i * 1.3 + 1.57), soft=0)
        bead(glow, p - UP * long, 0.075, VIOLET)
    for turn, long, r in ((0.35, 7.0, 0.55), (1.25, 4.5, 0.5), (2.2, 5.5, 0.55), (2.9, 7.5, 0.5)):  # cords along the floor
        d = fl.polar(turn)
        q = V((1.6, -18.8, 0))
        pts = [q + d * 1.4 + UP * 0.9, q + d * long * 0.45 + UP * 0.2 + fl.polar(turn + 1.57) * 0.6, q + d * long * 0.8 - UP * 0.02 - fl.polar(turn + 1.57) * 0.3, q + d * long - UP * 0.6]
        ob = fl.limb([(*p, r * f) for p, f in zip(pts, (1.3, 0.8, 0.5, 0.25))], sides=5, steps=2, lobes=2, depth=0.1, seed=int(turn * 9))
        parts += mat(FLESH, o.recolor(ob, lambda p, q: mix(pale, old, 0.45 + 0.3 * noise.noise(p))))
    for at, aim, seed, count, long in (((8.2, -18.2), (-0.2, 0.35, 1), 1, 6, 4.0), ((-5.8, -19.6), (0.15, 0.3, 1), 2, 5, 3.1), ((-13.5, -12.8), (0.4, 0.3, 1), 3, 4, 2.6)):
        parts += crystals((*at, c.ground(*at) - 0.45), aim, seed, count, long, glow)
        c.rings.append((*at, 0.95))
    for (p, d), seed in zip(c.pockets, (4, 5)):  # in the wall: a third of their length sits in the pocket
        parts += crystals(p + d * 0.5, -d + UP * 0.45, seed, 7, 3.5, glow)
    shroom_group(c, tree, flesh, glow, math.radians(165), 520, 5, 2.1, rgb(126, 98, 100), VIOLET)
    shroom_group(c, tree, flesh, glow, math.radians(-25), 540, 3, 1.0, rgb(140, 112, 92), VIOLET)
    facts = lamps_of(((0.5, -5.5, 13.0), (178, 172, 208), 36), ((7.0, -13.5, 4.0), (176, 162, 214), 20), ((-11.0, 7.0, 9.0), (226, 186, 142), 30))
    facts["anchors"].update(spores=qt.spot(0.1, -12.0, 15.5), stem=qt.spot(1.4, -15.5, 0))
    facts["boxes"] = pillar_boxes(c) + [qt.solid((1.4, -18.7, 2.5), (4.0, 3.6, 7)), qt.solid((-0.2, -16.0, 10), (3.0, 4.0, 9)), qt.solid((8.2, -18.2, 1.3), (1.6, 1.6, 3.2))]
    facts["note"] = "`spores`: middle below the hat, for a few slow particles (violet-grey, at most 12 a second)."
    return finished(parts, leaves, flesh, glow), facts


def root_detail(c, tree):
    """The great tree stands on top: three of its roots came through the roof and took hold of the floor. On the other side a store."""
    leaves, glow, parts, rng = qf.skin_of(21), qf.skin_of(22), [], random.Random(3)
    bark, dark = mix(C["bark"], BONE, 0.18), C["bark_dark"]

    def grown(points, sides, seed, steps=2):
        ob = fl.limb(points, sides=sides, steps=steps, lobes=3, depth=0.2, twist=0.22, seed=seed)
        axis = k.curve([tuple(p) for p in points], 3)

        def f(p, q):
            e = min(axis, key=lambda a: (V(a[:3]) - p).length_squared)
            out = (p - V(e[:3])).length / max(e[3], 0.05)
            t = mix(dark, bark, min(max(0.5 + (out - 1) * 3.2 + 0.3 * noise.noise(V((p.x, p.y, p.z * 0.3)) * 1.4), 0), 1))
            return mix(mix(t, C["earth"], max(1 - p.z / 1.5, 0) * 0.5), fl.C["moss"], 0.35 * max(noise.noise(p * 0.45 + V((3, 0, 0))), 0))
        return mat(WOOD, o.recolor(ob, f))

    up = lambda x, y: roof_at(tree, x, y).z
    a, b, e = up(7.6, -7.0), up(4.6, -7.9), up(9.6, -7.8)
    roots = [
        [(7.9, -6.5, a + 1.4, 2.7), (7.5, -7.1, a - 0.5, 2.0), (7.1, -7.8, a - 2.4, 1.5), (6.5, -8.7, 9.2, 1.2), (5.3, -10.2, 6.8, 1.0), (5.6, -11.3, 3.2, 0.95), (7.4, -10.0, 0.7, 0.75), (9.6, -8.6, -0.7, 0.35)],
        [(4.7, -7.3, b + 1.3, 2.2), (4.4, -7.9, b - 0.5, 1.6), (4.0, -8.5, b - 2.3, 1.2), (3.7, -9.4, 8.6, 1.0), (4.5, -11.2, 5.6, 0.85), (3.2, -12.0, 2.2, 0.8), (0.8, -11.4, 0.5, 0.6), (-1.6, -10.2, -0.7, 0.3)],
        [(9.3, -7.0, e + 1.2, 1.6), (9.6, -7.8, e - 0.6, 1.15), (9.8, -8.5, 9.0, 0.85), (10.4, -9.8, 5.0, 0.68), (12.0, -9.6, 1.6, 0.58), (13.6, -8.4, -0.7, 0.28)],
        [(5.5, -11.2, 3.6, 0.6), (4.6, -9.6, 1.6, 0.5), (4.0, -7.6, 0.25, 0.36), (3.4, -6.6, -0.6, 0.2)],
    ]
    for i, points in enumerate(roots):
        parts += grown(points, 9 if i < 2 else 7 if i == 2 else 5, i + 2)
    for (x, y, z), turn, r in (((7.1, -7.6, a), -0.35, 0.95), ((7.5, -7.3, a), 1.75, 0.8), ((7.0, -8.2, a), -1.3, 0.75), ((4.3, -8.1, b), 2.9, 0.85), ((4.5, -7.8, b), 1.9, 0.6)):  # side roots that part from the trunk and go back into the rock
        d, pts = fl.polar(turn), [(x, y, z - 3.0, r * 0.9)]
        for far, lift, f in ((1.5, -0.85, 1.0), (2.7, -0.15, 0.8), (4.0, 0.2, 0.6), (5.4, 0.9, 0.35)):
            q = V((x, y, 0)) + d * far + V((-d.y, d.x, 0)) * 0.3 * math.sin(far * 1.7 + turn)
            pts.append((q.x, q.y, up(q.x, q.y) + lift, r * f))
        parts += grown(pts, 6, int(turn * 10) % 7, 1)
    for line, r in (([(5.0, -7.0), (3.4, -2.5), (0.5, 2.0), (-0.5, 6.5), (-3.5, 9.5)], 0.62), ([(8.4, -6.8), (11.0, -2.0), (11.6, 3.0), (13.5, 7.0)], 0.5)):  # creep along the roof
        fine = [V((*p, 0)).lerp(V((*q, 0)), t) for p, q in zip(line, line[1:]) for t in (0, 0.33, 0.67)] + [V((*line[-1], 0))]
        pts = [roof_at(tree, q.x + 0.35 * math.sin(i * 1.9), q.y + 0.35 * math.cos(i * 2.3)) + UP * (0.15 if i else 0.4) for i, q in enumerate(fine)]
        pts = [(*p, r * (1 - 0.75 * i / (len(pts) - 1))) for i, p in enumerate(pts)]
        end = V(pts[-1][:3])
        pts.append((end.x - 0.4, end.y + 0.5, end.z - 2.4, 0.06))
        parts += grown(pts, 5, len(line), 1)
    parts += qf.hanging_roots(tree, [(6.2, -6.9, 7, 3.2, 3), (1.5, -7.5, 7, 2.2, 2), (11.5, -6.6, 7, 2.4, 2), (-4.0, 8.2, 7, 2.0, 2)], rng)
    # the store: rack at the wall, crates, a tub, the lantern on its post
    wood, band = qt.LOG, C["metal_dark"]

    def crate(x, y, z, size, yaw, tone):
        w, d, h = size
        out = [qf.lbox((0, 0, h / 2), (w * 0.94, d * 0.94, h * 0.96), mix(tone, dark, 0.45))]
        for s in (-1, 1):
            for e in (-1, 1):
                out.append(qf.lbox((s * w * 0.46, e * d * 0.46, h / 2), (0.24, 0.24, h * 1.02), o.tint(tone, rng, 0.1)))
            for lift in (0.2, 0.52, 0.84):
                out.append(qf.lbox((0, s * d * 0.49, h * lift), (w * 0.98, 0.09, h * 0.22), o.tint(tone, rng, 0.14)))
        return mat(WOOD, o.put(out, (x, y, z), yaw))

    parts += crate(5.6, 12.0, -0.1, (2.5, 2.2, 1.9), 12, wood) + crate(5.3, 12.2, 1.8, (2.0, 1.8, 1.5), -9, mix(wood, qt.SILVER, 0.5)) + crate(7.9, 10.6, -0.1, (1.9, 1.7, 1.4), 38, mix(wood, C["canvas"], 0.25))
    for x in (-1.9, 2.3):
        for y in (12.2, 13.5):
            parts += mat(WOOD, qf.lbeam((x, y, -0.5), (x + 0.05, y + 0.05, 5.0), 0.26, o.tint(wood, rng, 0.1)))
    for z in (1.1, 2.9, 4.6):
        parts += mat(WOOD, [qf.lbox((0.2, y, z), (4.8, 0.62, 0.14), o.tint(mix(wood, qt.SILVER, 0.4), rng, 0.1), (0, rng.uniform(-1, 1), rng.uniform(-1, 1))) for y in (12.5, 13.2)])
    for i, (x, z, r, h) in enumerate(((-1.2, 1.17, 0.45, 1.0), (-0.1, 1.17, 0.52, 0.8), (1.3, 1.17, 0.42, 1.15), (-0.9, 2.97, 0.36, 0.9), (0.4, 2.97, 0.48, 0.75), (1.5, 2.97, 0.34, 1.0), (0.0, 4.67, 0.5, 0.7))):
        clay = (rgb(146, 96, 70), rgb(120, 104, 90), rgb(104, 112, 104))[i % 3]
        parts += mat(SINTER, o.put(o.lathe([(r * 0.7, 0), (r, h * 0.45), (r * 0.62, h * 0.85), (r * 0.72, h), (0, h * 0.96)], clay, 7, [mix(clay, dark, 0.4), clay, mix(clay, dark, 0.2), mix(clay, BONE, 0.3), mix(C["canvas"], clay, 0.3)]), (x, 12.8, z)))
    parts += mat(WOOD, o.put(o.lathe([(0.85, 0), (1.0, 0.9), (0.92, 1.8), (0.82, 1.8), (0.8, 1.45), (0, 1.45)], wood, 10, [dark, wood, mix(wood, BONE, 0.2), wood, dark, rgb(58, 50, 46)]), (-4.3, 12.3, -0.1)))
    parts += mat(METAL, [o.put(o.lathe([(0.96 + 0.05 * i, 0), (1.0 + 0.03 * i, 0.16)], band, 10), (-4.3, 12.3, 0.35 + 0.85 * i))[0] for i in range(2)])
    parts += mat(WOOD, [qf.lbeam((-3.0, 9.6, -0.6), (-2.9, 9.7, 7.2), 0.34, wood), qf.lbeam((-2.95, 9.7, 6.7), (-1.2, 9.5, 7.0), 0.24, o.tint(wood, rng, 0.1)), qf.lbeam((-2.95, 9.7, 5.6), (-1.9, 9.6, 6.8), 0.16, dark)])
    parts += qt.lantern((-1.4, 9.5, 6.9), 0.95)
    facts = lamps_of(((-1.4, 9.3, 5.6), (255, 196, 124), 30), ((8.5, -2.2, 8.2), (168, 190, 186), 24), ((-13.5, -4.0, 7.0), (236, 180, 116), 20))
    facts["anchors"].update(store=qt.spot(0.2, 9.8, 0, (0, 1)), lantern=qt.spot(-1.4, 9.5, 6.0))
    facts["boxes"] = pillar_boxes(c) + [
        qf.trunk_box((7.0, -8.0, 14), (5.3, -10.2, 6.8), 2.1), qf.trunk_box((5.3, -10.2, 6.8), (6.4, -10.8, 1.0), 1.9), qf.trunk_box((3.9, -8.9, 13), (4.5, -11.2, 5.6), 1.8), qf.trunk_box((4.5, -11.2, 5.6), (1.6, -11.7, 0.8), 1.5), qf.trunk_box((9.5, -8.0, 12), (10.9, -9.8, 3.2), 1.4),
        qt.solid((0.2, 12.85, 2.3), (4.8, 1.7, 5.0)), qt.solid((5.5, 12.1, 1.6), (2.6, 2.3, 3.4), Matrix.Rotation(math.radians(6), 3, "Z")), qt.solid((7.9, 10.6, 0.6), (1.9, 1.7, 1.5), Matrix.Rotation(math.radians(38), 3, "Z")), qt.solid((-4.3, 12.3, 0.8), (1.9, 1.9, 1.9)), qt.solid((-3.0, 9.65, 3.3), (0.5, 0.5, 7.6))]
    facts["note"] = "`store`: where somebody stands who looks at the rack."
    return finished(parts, leaves, None, glow), facts


def mole_detail(c, tree):
    """Resin of old trees ran out of the rock and set: thin it lets light through, thick it is dark. Somebody taps it."""
    glow, parts, rng = qf.skin_of(31), [], random.Random(9)

    strata = strata_of(c)

    def mass(limbs, triangles, seed, blend=0.5, cell=0.2):
        """One body of resin from thick limbs (from, to, radius, radius). What lies deeper than 0.7 in the rock is dropped, so its rim always ends inside."""
        ends = np.array([[*q] for a, b, _, _ in limbs for q in (a, b)], np.float32)
        most = max(max(m, n) for _, _, m, n in limbs) + 0.6
        clay = geo.Clay(tuple(float(x) for x in ends.min(0) - most), tuple(float(x) for x in ends.max(0) + most), cell)
        p = clay.p
        rock, body = rock_field(c, strata, p), None
        for a, b, ra, rb in limbs:
            d = geo.limb(p, tuple(a), tuple(b + V((0.01, 0, 0))), ra, rb)
            body = d if body is None else geo.smin(body, d, blend)
        body = body + geo.noise(p * np.array([1, 1, 0.55], np.float32), 1.5, seed) * 0.13
        ob = geo.calm(clay.mesh(body, triangles, lambda q: geo.sample(rock, clay, q) < -0.7, 1, 0.0, "Resin"))

        def fn(q, n):
            out = np.clip(geo.sample(rock, clay, q) / 1.0, 0, 1)
            streak = geo.noise(q * np.array([1, 1, 0.3], np.float32), 0.9, seed + 2)
            return geo.blend(np.array(RESIN_RIM) * np.ones((len(q), 1)), np.array(RESIN), np.clip(out * 1.1 - 0.14 + 0.55 * streak * out, 0, 1))

        geo.paint(ob, fn)
        above = geo.sample(rock, clay, geo.places(ob))
        print("RESIN", seed, qf.count_of(ob), "stands out", np.round(np.percentile(above, [0, 50, 90, 100]), 2))
        return ob

    def tip(body, at):
        """A point of light at the lowest end of a drop that really is there."""
        low = min((v.co for v in body.data.vertices if (v.co - at).length < 0.9), key=lambda q: q.z, default=None)
        if low and qf.hit(tree, (low.x * 0.7, low.y * 0.7, low.z), (low.x, low.y, 0), low.to_2d().length * 0.3)[0] is None:
            bead(glow, low - UP * 0.02, 0.05, AMBER, 1.5)

    def strand(angle, high, foot, r, seed, ends):
        """One run: follows the skin of the rock, hangs free below a ledge, gets thicker to its lower end and sets there as a drop or on the floor."""
        line, last, reach, sides, heights = [], None, [], [], np.arange(high, foot - 0.01, -0.7)
        for z in heights:
            a = angle + 0.022 * math.sin(z * 0.8 + seed)
            p, d = wall(c, tree, a, z)
            far = (p + d * 0.05).to_2d().length
            far = max(min(far, last + 0.22), far - 1.05) if last else far
            last = far
            reach.append(far)
            sides.append(d)
        for _ in range(2):  # no steps in the run where the rock has one
            reach = [(reach[max(i - 1, 0)] + 2 * q + reach[min(i + 1, len(reach) - 1)]) / 4 for i, q in enumerate(reach)]
        for z, d, far in zip(heights, sides, reach):
            t = (high - z) / (high - foot)
            line.append((d * far + UP * z, r * (0.72 + 0.4 * t + 0.14 * math.sin(z * 2.1 + seed * 1.3))))
        p, m = line[-1]
        if ends:
            line += [(p - UP * 0.55, m * 0.62), (p - UP * 1.05, m * 0.3), (p - UP * 1.55, 0.1)]
        else:
            d = V((p.x, p.y, 0)).normalized()
            line.append((V((p.x - d.x * 0.35, p.y - d.y * 0.35, c.ground(p.x - d.x * 0.5, p.y - d.y * 0.5) - 0.1)), m * 1.25))
        return [(a, b, m, n) for (a, m), (b, n) in zip(line, line[1:])]

    def curtain(angle, high, runs, seed, triangles):
        """Runs that part from one joint: (turn beside the middle, start below `high`, lower end, radius, hangs free)."""
        limbs, tops = [], []
        for i, (turn, later, foot, r, ends) in enumerate(runs):
            limbs += strand(math.radians(angle + turn), high - later, foot, r, seed + i, ends)
            p, d = wall(c, tree, math.radians(angle + turn), high - later)
            tops.append((turn, p + d * 0.05, max(r, 0.45) * 1.15))
        tops.sort(key=lambda q: q[0])
        limbs += [(p, u, m, n) for (_, p, m), (_, u, n) in zip(tops, tops[1:])]  # the joint it came out of
        body = mass(limbs, triangles, seed, 0.34, 0.16)
        for i, (turn, later, foot, r, ends) in enumerate(runs):
            if ends and i % 2 == 0:
                a, b, _, _ = strand(math.radians(angle + turn), high - later, foot, r, seed + i, ends)[-1]
                tip(body, b)
        return mat(GLASS, body)

    parts += curtain(93, 9.8, ((-17, 2.6, 5.0, 0.3, True), (-13, 1.7, 0.4, 0.46, False), (-9, 0.6, 4.7, 0.42, True), (-5, 0.3, 3.0, 0.52, True), (-1, 0.0, 5.9, 0.36, True), (3, 0.1, 3.3, 0.58, True), (7, 0.5, 4.9, 0.4, True), (11, 1.5, 3.7, 0.44, True), (15, 2.4, 5.6, 0.3, True)), 2, 860)
    parts += curtain(-25, 8.6, ((-8, 1.4, 5.3, 0.32, True), (-4.5, 0.6, 3.1, 0.46, True), (-1, 0.0, 4.9, 0.4, True), (2.5, 0.3, 2.3, 0.5, True), (6, 1.2, 5.0, 0.34, True)), 12, 400)
    parts += curtain(-129, 8.9, ((-8, 1.2, 4.6, 0.36, True), (-4.5, 0.4, 2.4, 0.48, True), (-1, 0.1, 5.2, 0.38, True), (2.5, 0.0, 3.4, 0.5, True), (6, 1.0, 5.6, 0.32, True)), 18, 400)
    for x, y, long, turn in ((-3.4, 7.6, 2.5, 0.4), (3.0, 7.8, 1.9, 2.9), (-6.0, -6.2, 1.9, 1.2)):  # the same under the roof: out of a crack, in drops of different length
        seed, line, limbs = int(x * 10) + 99, [], []
        for i, (t, f, m) in enumerate(((-1.7, 0.3, 0.45), (-0.75, 0.62, 0.7), (0.15, 1.0, 0.85), (1.0, 0.45, 0.6), (1.8, 0.2, 0.42))):
            q = V((x, y, 0)) + fl.polar(turn) * t + fl.polar(turn + 1.57) * 0.25 * math.sin(i * 2.2)
            p = roof_at(tree, q.x, q.y)
            line.append((p + UP * 0.3, m))
            end = long * f
            limbs += [(p + UP * 0.2, p - UP * end * 0.5, m * 0.75, m * 0.42), (p - UP * end * 0.5, p - UP * end * 0.85, m * 0.42, m * 0.34), (p - UP * end * 0.85, p - UP * (end + 0.25), m * 0.34, 0.08)]
            if i == 2:
                lowest = p - UP * (end + 0.25)
        limbs += [(p, u, m, n) for (p, m), (u, n) in zip(line, line[1:])]
        body = mass(limbs, 190, seed, 0.3, 0.13)
        tip(body, lowest)
        parts += mat(GLASS, body)
    for x, y, s in ((-4.4, 10.6, 1.3), (-5.4, 9.6, 0.8), (3.6, 10.9, 1.1), (4.5, 10.1, 0.65)):  # broken lumps
        ob = geo.piece((x, y, c.ground(x, y) + s * 0.16), (s * 1.3, s, s * 0.9), int(s * 50), None, RESIN, 0.0, None, 4)
        parts += mat(GLASS, o.recolor(ob, lambda q, _, s=s: mix(RESIN_RIM, RESIN, min(max(q.z / s, 0), 1))))
    # the tap: a bark gutter on forked sticks, a pail below
    foot, d = wall(c, tree, math.radians(90), 2.6)
    start, end = foot + V((0.3, 0.3, 0.2)), foot + V((0.7, -3.0, -0.5))
    n, half = 7, 5
    side, verts = V((1, 0, 0)), []
    for i in range(n):
        q = start.lerp(end, i / (n - 1)) + UP * 0.05 * math.sin(i * 1.7)
        verts += [q + side * math.cos(a) * 0.36 + UP * (-math.sin(a) * 0.3) for a in np.linspace(0, math.pi, half)]
    faces = [(i * half + j, i * half + j + 1, (i + 1) * half + j + 1, (i + 1) * half + j) for i in range(n - 1) for j in range(half - 1)]
    parts += mat(WOOD, [make(verts, faces, C["bark"], face_out=(0, 0, -1)), make([v + UP * 0.04 for v in verts], faces, mix(C["bark"], HONEY, 0.4), face_out=(0, 0, 1))])
    for t, s in ((0.45, 0.5), (0.9, -0.45)):
        q = start.lerp(end, t) - UP * 0.28
        parts += mat(WOOD, [qf.lrod(V((q.x + s, q.y - 0.2, -0.4)), q + V((-s * 0.7, 0, 0.5)), 0.1, qt.LOG, 5), qf.lrod(V((q.x - s, q.y + 0.2, -0.4)), q + V((s * 0.7, 0, 0.5)), 0.1, C["bark"], 5)])
    pail = (end.x, end.y - 0.35, -0.05)
    parts += mat(WOOD, o.put(o.lathe([(0.62, 0), (0.78, 1.15), (0.68, 1.15), (0.64, 0.8), (0, 0.84)], qt.LOG, 10, [C["bark_dark"], qt.LOG, mix(qt.LOG, BONE, 0.2), C["bark"], HONEY]), pail))
    parts += mat(METAL, [o.put(o.lathe([(0.67 + 0.08 * i, 0), (0.7 + 0.08 * i, 0.13)], C["metal_dark"], 10), (pail[0], pail[1], 0.15 + 0.62 * i))[0] for i in range(2)])
    parts += mat(GLASS, qf.lrod(end + V((0, -0.05, -0.1)), V((end.x, pail[1], 0.8)), 0.05, RESIN, 3))
    facts = lamps_of(((0.5, 8.0, 4.0), (240, 172, 96), 26), ((9.0, -4.0, 5.0), (228, 156, 92), 18), ((-7.0, -3.5, 7.5), (206, 190, 168), 22))
    facts["anchors"].update(tap=qt.spot(end.x, end.y - 2.6, 0, (0, 1)), drip=qt.spot(end.x, pail[1], 0.9))
    facts["boxes"] = pillar_boxes(c) + [qt.solid((pail[0], pail[1], 0.55), (1.5, 1.5, 1.3)), qt.solid(((start.x + end.x) / 2, (start.y + end.y) / 2, 1.3), (1.2, 3.0, 2.8))]
    facts["note"] = "`glass` is resin, painted to be opaque: Transparency 0 to 0.15."
    return finished(parts, None, None, glow), facts


def blue_detail(c, tree):
    """Drowned: sponge chimneys with points of light at their mouths, sea fans, long weed that stands up in the water."""
    flesh, leaves, glow, parts, rng = qf.skin_of(41), qf.skin_of(42), qf.skin_of(43), [], random.Random(4)
    tone, rim_tone = rgb(104, 90, 106), rgb(156, 142, 138)
    spots = ((12.0, -0.5, 5.4, 0.95, 0.10, 0.05), (10.5, 0.8, 3.9, 0.78, -0.12, 0.10), (12.6, 1.4, 4.3, 0.7, 0.12, 0.16), (11.2, -2.0, 2.9, 0.72, -0.10, -0.14), (13.2, -1.6, 2.3, 0.55, 0.2, -0.1))
    for i, (x, y, high, r, lx, ly) in enumerate(spots):
        rows, tones, n = [], [], 9 if i < 3 else 8
        lean = V((lx, ly, 0))
        for j, (t, w) in enumerate(((-0.12, 1.25), (0.1, 0.85), (0.35, 1.0), (0.6, 0.86), (0.85, 1.08), (1.0, 1.0), (0.97, 0.72), (0.7, 0.5))):
            row, paint = [], []
            for q in range(n):
                a = q / n * TAU
                f = w * (1 + 0.09 * math.cos(3 * a + i + t * 2) + 0.05 * (q % 2))
                row.append(V((x, y, 0)) + lean * high * max(t, 0) ** 1.3 + V((math.cos(a) * r * f, math.sin(a) * r * f, high * t + 0.14 * math.sin(a * 2 + i) * (j in (5, 6)))))
                c0 = mix(mix(tone, GAP, 0.4 * (1 - max(t, 0))), rim_tone, 0.8 if j in (5, 6) else 0.25 * (q % 2))
                paint.append(c0 if j < 7 else rgb(48, 52, 70))
                if j == 5 and q % 3 == i % 3:
                    bead(glow, row[-1] + UP * 0.05, 0.085, BLUE, 1.0)
            rows.append(row)
            tones.append(paint)
        rows.append([V((x, y, 0)) + lean * high * 0.6 + UP * high * 0.62])
        tones.append([rgb(40, 44, 60)])
        parts += mat(FLESH, qf.outward(qf.loft(rows, tones), V((x + lx * high * 0.5, y + ly * high * 0.5, 0))))

    def fan(at, face, size, seed):
        """Flat branching coral: every branch parts twice, the plane faces the way."""
        r, side = random.Random(seed), V((-math.sin(face), math.cos(face), 0))
        low, tip = rgb(104, 72, 88), rgb(168, 138, 148)

        def grow(p, a, long, thick, left):
            q = p + (side * math.sin(a) + UP * math.cos(a)) * long + fl.polar(face) * r.uniform(-0.1, 0.1) * long
            f = left / 5
            flesh.stick([(p, thick), (q, thick * 0.72)], [mix(tip, low, f), mix(tip, low, max(f - 0.2, 0))], 3)
            if left == 0:
                if r.random() < 0.45:
                    bead(glow, q, 0.06, BLUE, 1.2)
                return
            for s in (-1, 1):
                if left > 3 or r.random() < 0.9:
                    grow(q, a * 0.8 + s * r.uniform(0.28, 0.55), long * r.uniform(0.7, 0.9), thick * 0.72, left - 1)
        grow(V(at) - UP * 0.4, 0.05, size * 0.27, size * 0.045, 4)

    fan((-11.3, -0.4, 0), math.radians(10), 5.6, 3)
    fan((6.0, 10.3, 0), math.radians(-100), 4.4, 5)
    weeds = [(14.0, 4.0), (9.3, -8.8), (-13.0, 3.4), (1.5, 11.6), (-8.2, -8.6), (3.9, 9.0)]
    for i, (x, y) in enumerate(weeds):
        if c.off_way(x, y) < 5.0:
            print("WEED on the way", x, y)
            continue
        for j in range(6):
            a, high = rng.uniform(0, TAU), rng.uniform(3.2, 7.6)
            p, sway = V((x, y, -0.5)) + fl.polar(a) * rng.uniform(0, 0.8), fl.polar(a + 1) * 0.35
            pts = [p + UP * high * t + sway * math.sin(t * 5 + j) * t * 1.6 for t in (0, 0.22, 0.45, 0.68, 0.86, 1.0)]
            leaves.strip(pts, fl.polar(a + 1.57), rng.uniform(0.4, 0.75), (mix(fl.C["deep"], C["bark_dark"], 0.3), rgb(72, 96, 80), rgb(122, 120, 82)), fl.polar(a), soft=0, shape=lambda t: 0.55 + 0.6 * math.sin(min(t * 1.2 + 0.2, 1) * math.pi))
        qf.tuft_at(leaves, (x - 0.6, y + 0.5, 0), rng, 1.5, 4, 0.9)
    for i in range(34):  # points of light that sit on the rock, closest over the chimneys
        a = rng.gauss(0.05, 0.55) if i < 22 else rng.uniform(0, TAU)
        d = V((math.cos(a), math.sin(a), rng.uniform(0.1, 1.5))).normalized()
        p, n = qf.hit(tree, (0, 0, 5), d)
        if p and math.hypot(p.x / c.half[0], p.y / c.half[1]) < 1:
            bead(glow, p + n * 0.03, rng.uniform(0.04, 0.075), BLUE, 1.0)
    facts = lamps_of(((6.8, -3.4, 5.5), (140, 178, 222), 26), ((-7.5, 8.0, 8.0), (140, 196, 204), 24), ((4.0, -8.5, 6.5), (168, 166, 204), 18))
    facts["anchors"].update(bubbles=qt.spot(12.3, -0.3, 5.6))
    facts["boxes"] = pillar_boxes(c) + [qt.solid((11.9, -0.2, 2.0), (3.6, 4.4, 4.6))]
    facts["note"] = "Everything stands below the lake surface. `bubbles`: mouth of the tallest sponge, for a few slow bubbles."
    return finished(parts, leaves, flesh, glow), facts


def resin_tone(c, p, n):
    """Rock takes a warm stain round the veins."""
    a = np.arctan2(p[:, 1], p[:, 0])
    t = sum(np.exp(-(((a - math.radians(m) + np.pi) % TAU - np.pi) / w) ** 2) for m, w in ((92, 0.8), (-24, 0.45), (-128, 0.45)))
    return np.array(rgb(176, 128, 82)), np.clip(t, 0, 1) * 0.45 * (p[:, 2] < 12)


def violet_tone(c, p, n):
    return np.array(rgb(158, 142, 152)), np.clip(0.35 + geo.noise(p, 11, 5) * 0.5, 0, 0.7)


def wet_tone(c, p, n):
    return np.array(rgb(140, 146, 138)), np.clip(0.45 + geo.noise(p, 8, 5) * 0.5, 0, 0.8) * (n[:, 2] > -0.3)


# the plan draws some ways a little beside the tunnel that is carved: both stay free
PATHS = {"mole": [(84, -4, 210), (56, -6, 218), (28, -7, 214), (16, -11, 186), (16, -16, 154)]}
LOOK = {"glow": {"detail": glow_detail}, "spore": {"detail": spore_detail, "tone": violet_tone}, "root": {"detail": root_detail}, "mole": {"detail": mole_detail, "tone": resin_tone}, "blue": {"detail": blue_detail, "tone": wet_tone}}

# ---------------------------------------------------------------- checks


def points_light(ob):
    c = np.array([d.color[:3] for d in ob.data.color_attributes["Col"].data])
    return (c * [0.57, 0.65, 0.78]).max(1)  # as tinted in Studio


def front(tree, eye, d):
    """Distance to the first face that looks at the eye: Studio does not draw the others."""
    at, gone = V(eye), 0.0
    for _ in range(8):
        p, n, _, s = tree.ray_cast(at, d)
        if p is None:
            return None
        gone += s
        if n.dot(d) < 0:
            return gone
        at, gone = p + d * 0.01, gone + 0.01
    return None


def leaks(c, tree):
    """From eye level along the ways: does any line of sight reach the terrain of the hall before the skin?"""
    walk = [a.lerp(b, t) for a, b in zip(c.way, c.way[1:]) for t in np.linspace(0, 1, max(int((b - a).length / 3), 2))]
    walk = [q for q in walk if math.hypot(q.x / c.half[0], q.y / c.half[1]) < 0.9]
    n, found = 2500, []
    i = np.arange(n) + 0.5
    z, a = 1 - 2 * i / n, i * 2.399963
    way = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], -1).astype(np.float32)
    steps = np.arange(0.5, 62, 0.3, np.float32)
    for q in walk:
        eye = q + UP * 5
        line = np.array(eye, np.float32) + way[:, None] * steps[None, :, None]
        gap, dome, low = c.gap(line)
        solid = (gap > 0) | (line[..., 2] < low)
        first = solid.argmax(1)
        for j, d in enumerate(way):
            e = first[j]
            p = line[j, e]
            if not solid[j, e] or p[2] < low[j, e] + 1.0 or dome[j, e] > 1.0:
                continue
            hit = front(tree, eye, V(d))
            if hit is None or hit > steps[e] + 0.3:
                found.append(tuple(round(float(x), 1) for x in c.back(p)))
    print("CHECK", c.name, "sight lines from", len(walk), "places on the way:", len(walk) * n, "terrain seen", len(found), found[:8])


def way_of_detail(c, pieces, boxes):
    """Nothing of the detail may stand in the corridor either, nor in the flight of a launcher."""
    for b in boxes:
        grid = np.array([[x, y, z] for x in np.linspace(-0.5, 0.5, 7) for y in np.linspace(-0.5, 0.5, 7) for z in np.linspace(-0.5, 0.5, 7)], np.float32) * np.array(b["size"])
        rx, ry, rz = (math.radians(a) for a in b["turn"])
        turn = np.array(Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rz, 3, "Z"))
        q = grid @ turn.T + np.array(b["at"])
        q = np.stack([-q[:, 0], q[:, 2], q[:, 1]], -1).astype(np.float32)
        if ((c.free(q, 4.5, 9.0) < 0) & (q[:, 2] > 0.1)).any() or (c.start and (np.hypot(q[:, 0] - c.start[0], q[:, 1] - c.start[1]) < 8).any()):
            print("BOX in the way", c.name, b)
    for m, ob in pieces.items():
        if m == STONE:
            continue
        p = np.array([v.co[:] for v in ob.data.vertices], np.float32)
        inside = (c.free(p, 4.5, 9.0) < 0) & (p[:, 2] > 0.3)
        fly = (np.hypot(p[:, 0] - c.start[0], p[:, 1] - c.start[1]) < np.where(p[:, 2] < 15, 8, 5.0)) & (p[:, 2] > 0.3) if c.start else np.zeros(len(p), bool)
        rocks = c.gap(p)[0]
        if inside.any() or fly.any():
            print("DETAIL in the way", c.name, m, int(inside.sum()), "launcher", int(fly.sum()), p[inside | fly][:3].round(1).tolist())
        if (rocks > 1.5).any():
            print("DETAIL far inside the terrain", c.name, m, int((rocks > 1.5).sum()))


def check(c, ob):
    """Measured rays against the mesh, ways, launcher, direction of the faces."""
    tree = k._tree_of(ob)
    eye, rays = c.eye, c.rays().reshape(-1, 3)
    far = c.far.reshape(-1)
    p = np.array(eye, np.float32) + rays * np.where(far > 0, far, 95)[:, None]
    _, dome, _ = c.gap(p.copy())
    low = (p[:, 2] < 1.5) | ((dome > -1.5) & (p[:, 2] < c.tunnel(p)[1] + 1.2) & (c.tunnel(p)[0] < 1))
    loose, behind, thick, lone = [], [], [], 0
    for i, d in enumerate(rays):
        hit, n, _, s = tree.ray_cast(eye, V(d))
        opening = far[i] < 0 or dome[i] > 1.3
        if s is None or (far[i] > 0 and s > far[i]):
            if not low[i] and not opening:
                (loose if s is None else behind).append((int(c.el[i // 120]), int(c.az[i % 120]), round(float(far[i]), 1), s and round(s, 1)))
            continue
        if n.dot(V(d)) > 0:
            lone += 1
            print("BACK", c.name, [round(x, 1) for x in hit], "ray", int(c.el[i // 120]), int(c.az[i % 120]))
        if not low[i] and not opening:
            thick.append(far[i] - s)
    thick = np.array(thick)
    bad, stuck = [0, 0], []
    for a, b in zip(c.way, c.way[1:]):  # a fan of points in the corridor: nothing solid between axis and edge
        side = (b - a).to_2d().normalized()
        side = V((-side.y, side.x, 0))
        for t in np.linspace(0, 1, max(int((b - a).length / 0.5), 2)):
            q = a.lerp(b, t)
            if math.hypot(q.x / c.half[0], q.y / c.half[1]) > 1.5:
                continue
            for h in (1.5, 3, 5, 7, 8.9):
                bad[1] += 1
                for s in (-1, 1):
                    if tree.ray_cast(q + UP * h, side * s, 4.5)[0] is not None:
                        bad[0] += 1
                        stuck.append((*(round(x, 1) for x in c.back(q)), h, [round(x, 1) for x in tree.ray_cast(q + UP * h, side * s, 4.5)[0]], round(float(c.gap(np.array([(q + UP * h + side * s * 4.5)[:]], np.float32))[0][0]), 1)))
                        break
            if tree.ray_cast(q + UP * 1.5, UP, 7.5)[0] is not None:
                bad[0] += 1
                stuck.append((*(round(x, 1) for x in c.back(q)), "roof"))
    print("CHECK", c.name, "rays", len(rays), "loose", len(loose), loose[:12], "behind the terrain", len(behind), behind[:12])
    points = np.array([v.co[:] for v in ob.data.vertices], np.float32)
    own, far_out, _ = c.gap(points)
    plain = (far_out < 0.5) & (points[:, 2] > 1.5) & (np.array([min([math.hypot(q[0] - x, q[1] - y) - r * 3 for x, y, r in c.pillars]) for q in points]) > 0)
    light = points_light(ob)
    print("CHECK", c.name, "studs off the terrain 0/2/50/90/98 %", np.round(np.percentile(-own[plain], [0, 2, 50, 90, 98]), 2), "behind", int((own[plain] > -0.05).sum()), "| light of the corners 0/5/50/95 %", np.round(np.percentile(light, [0, 5, 50, 95]), 2))
    leaks(c, tree)
    print("CHECK", c.name, "along the rays 0/5/50/95/100 %", np.round(np.percentile(thick, [0, 5, 50, 95, 100]), 2), "wrong side", lone, "way blocked", bad, stuck[:3], "of these the terrain itself", sum(isinstance(q[-1], float) and q[-1] > -0.6 for q in stuck))
    if c.start:
        x, y, r, high = c.start
        block = sum(tree.ray_cast(V((x, y, h)), V((math.cos(a), math.sin(a), 0)), r)[0] is not None for h in (1.5, 4, 8, 12, 15) for a in np.linspace(0, TAU, 24, False))
        print("CHECK launcher blocked", block, "of 120; straight up free:", tree.ray_cast(V((x, y, 1)), UP, 60)[0] is None)


# ---------------------------------------------------------------- the floor

FLOOR, SLATE = "floor", (0.57, 0.65, 0.78)
FLOOR_MOST = {"mole": 1200}


def rubble(c, tree, pieces, facts):
    """Scree, flat slabs and single stones on the measured ground: dense at the foot of the wall, nothing on the ways. Painted as slate already, needs no tint."""
    rng, out, lying, count = random.Random(c.seed * 7 + 1), [], [], {"scree": 0, "slab": 0, "stone": 0, "ring": 0}
    others = [k._tree_of(ob) for m, ob in pieces.items() if m != STONE]
    spots = [(-a["at"][0], a["at"][2]) for name, a in facts["anchors"].items() if not name.startswith("lamp") and a["at"][1] < 3]
    extra = PATHS.get(c.name, [])
    walks = list(zip(c.way, c.way[1:])) + [(c.at(*a), c.at(*b)) for a, b in zip(extra, extra[1:])]

    def room(x, y, r):
        q = np.array([[x, y, 0]], np.float32)
        if min(float(along(q, a, b)[0][0]) for a, b in walks) - r < 4.8 or (c.start and math.hypot(x - c.start[0], y - c.start[1]) - r < 8.1):
            return False
        return all(math.hypot(x - u, y - v) - r > 1.9 for u, v in spots) and all(math.hypot(x - u, y - v) - r > w * 1.0 for u, v, w in c.pillars)

    def bed(x, y, r):
        """Lowest ground under a stone, or the skirt of the wall if that covers it. None where the wall itself stands."""
        around = [c.ground(x + r * 0.7 * math.cos(a), y + r * 0.7 * math.sin(a)) for a in (0, 1.57, 3.14, 4.71)]
        if r > 0.8 and max(around) - min(around) > 0.9:
            return None
        g = min(c.ground(x, y), sum(around) / 4)
        on, n = qf.hit(tree, (x, y, 3.2), -UP, 6)
        if on is not None and on.z > g:
            if n.z < 0.45 or on.z > g + (1.6 if r < 0.8 else 0.25):  # only small ones lie on the skirt
                return None
            g = on.z - 0.1
        elif c.gap(np.array([[x, y, 1.5]], np.float32))[0][0] > -0.6 or qf.hit(tree, (x, y, 3.2), UP, 1.2)[0]:
            return None
        return g

    def slope(x, y, r):
        r = max(r, 0.6)
        return V((c.ground(x - r, y) - c.ground(x + r, y), c.ground(x, y - r) - c.ground(x, y + r), 2 * r)).normalized()

    most = FLOOR_MOST.get(c.name, 1440)
    total = lambda: sum(len(ob.data.polygons) for ob in out)

    def put(x, y, size, kind, seed, corners, much=0.8):
        if total() > most - 8:
            return False
        r = max(size[:2]) * 0.52
        if not room(x, y, r) or any(math.hypot(x - u, y - v) < (r + w) * much for u, v, w in lying):
            return False
        g = bed(x, y, r)
        if g is None or any((t.find_nearest(V((x, y, g + 0.4)))[3] or 9) < r + 0.1 for t in others):
            return False
        sink = min(max(size[2] * 0.3, 0.2), 0.5)
        ob = lump((x, y, g - sink + size[2] / 2), size, seed, corners, rng.uniform(0.82, 1.08), None, slope(x, y, r))
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < c.ground(v.co.x, v.co.y) - 0.1 for v in f.verts) and f.normal.z < 0.1], context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
        lying.append((x, y, r))
        out.append(ob)
        count[kind] += 1
        return True

    def foot(a):
        """Where the wall meets the floor in this direction, and the way back into the hall."""
        p, d = wall(c, tree, a, 1.1)
        return p, d

    fans, tries = [], 0
    while len(fans) < 7 and tries < 300:  # scree: big stones up at the wall, small ones run out
        tries += 1
        a = rng.uniform(0, TAU)
        p, d = foot(a)
        if any((p - q).length < 8 for q in fans) or c.off_way(p.x, p.y) < 7 or p.to_2d().length > 1.02 * c.half[0] * c.half[1] / math.hypot(c.half[1] * d.x, c.half[0] * d.y):
            continue
        side, got = V((-d.y, d.x, 0)), 0
        for i in range(21):
            t = min((i / 21) ** 0.8 + rng.uniform(0, 0.06), 1)  # 0 at the wall
            s = (1.9 - 1.35 * t) * rng.uniform(0.75, 1.2)
            q = p - d * (0.5 + t * 4.2) + side * rng.gauss(0, 0.7 + 1.5 * t)
            got += put(q.x, q.y, (s * rng.uniform(1.0, 1.4), s, min(s * rng.uniform(0.6, 0.85), 1.5 if t > 0.4 else 2.2)), "scree", int(a * 1000) + i, 10 if s > 1.1 else 8, 0.62)
        if got > 4:
            fans.append(p)
    for x, y, w in c.rings:  # round the feet of standing stones
        n = 6
        for i in range(n):
            a, s = i / n * TAU + x, rng.uniform(0.55, 1.0)
            put(x + math.cos(a) * (w + 0.05), y + math.sin(a) * (w + 0.05), (s * 1.3, s, s * 0.75), "ring", int(x * 90) + i, 8, 0.55)
    tries = 0
    while count["slab"] < 11 and tries < 500:  # plates that came off the roof
        tries += 1
        a, f = rng.uniform(0, TAU), 0.97 * rng.uniform(0.25, 1) ** 0.5
        s = rng.uniform(1.6, 3.2)
        put(math.cos(a) * c.half[0] * f, math.sin(a) * c.half[1] * f, (s * rng.uniform(1.1, 1.5), s, rng.uniform(0.5, 0.75)), "slab", 3000 + tries, 10)
    tries = 0
    while total() < most - 8 and tries < 1500 and count["stone"] < 60:
        tries += 1
        a, f = rng.uniform(0, TAU), 0.97 * rng.uniform(0.12, 1) ** 0.4
        s = rng.uniform(0.5, 1.15) * (0.7 + 0.5 * f)
        put(math.cos(a) * c.half[0] * f, math.sin(a) * c.half[1] * f, (s * 1.25, s, min(s * 0.8, 1.1)), "stone", 5000 + tries, 8)
    ob = k.keep(out, name="Floor")
    if "tone" in LOOK[c.name]:
        geo.paint(ob, lambda p, n: geo.blend(np.array([d.color[:3] for d in ob.data.color_attributes["Col"].data]), *LOOK[c.name]["tone"](c, p, n)))
    ob = k.finish(ob, shade=0.34, shade_color=(0.5, 0.48, 0.52), light=0.05, ground=0.0, reach=1.5, mottled=0.06, smooth_angle=26)
    for d in ob.data.color_attributes["Col"].data:
        d.color = (*(x * y for x, y in zip(d.color[:3], SLATE)), 1)
    p = np.array([v.co[:] for v in ob.data.vertices])
    print("FLOOR", c.name, count, "fans", len(fans), "triangles", qf.count_of(ob), "nearest to the way", round(min(c.off_way(*q[:2]) for q in p), 2), "height over ground", np.round(np.percentile(p[:, 2] - c.ground(p[:, 0], p[:, 1]), [0, 50, 95, 100]), 2))
    return ob


# ---------------------------------------------------------------- pictures


def terrain(c):
    """The terrain of the hall and the first studs of its tunnels, floor included."""
    clay = geo.Clay((-c.half[0] - 24, -c.half[1] - 24, -12), (c.half[0] + 24, c.half[1] + 24, c.half[2] + 16), 0.9)
    p = clay.p
    gap, dome, low = c.gap(p)
    tube, floor = c.tunnel(p)
    air = np.minimum(np.maximum(np.minimum(dome, c.hole(p)), c.ground(p[..., 0], p[..., 1]) - p[..., 2]), np.maximum(tube, floor - p[..., 2]))
    edge = lambda q: (np.abs(q[:, 0]) > c.half[0] + 23) | (np.abs(q[:, 1]) > c.half[1] + 23) | (q[:, 2] > c.half[2] + 15)
    ob = clay.mesh(-air + geo.noise(p, 5, 3) * 0.05, 26000, edge, 1, name="Floor")
    geo.paint(ob, lambda q, n: geo.blend(np.array(rgb(98, 92, 88)), np.array(rgb(72, 72, 76)), np.clip(0.5 + geo.noise(q, 6, 3), 0, 1)))
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob["scene"], ob["look"] = 1, "plain"
    return ob


def outlooks(c):
    """Eye level: from the first tunnel, from its mouth to the far side, from the middle to both halves."""
    inside = lambda q: math.hypot(q.x / c.half[0], q.y / c.half[1])
    walk = [a.lerp(b, t) for a, b in zip(c.way, c.way[1:]) for t in np.linspace(0, 1, 40)]
    first = next(i for i, q in enumerate(walk) if inside(q) < 1.0)
    back = max(j for j in range(first) if (walk[j] - walk[first]).length > 11)
    side = (walk[first + 8] - walk[first]).to_2d().normalized()
    side = V((-side.y, side.x, 0))
    last = max(i for i, q in enumerate(walk) if inside(q) < 1.0)
    def inner(q):
        for _ in range(30):
            if c.gap(np.array([q[:]], np.float32))[0][0] < -4.5 and c.dome(np.array([q[:]], np.float32))[0] < -4.5:
                break
            q = q.lerp(V((0, 0, 5)), 0.08)
        return q
    return {
        "star": tuple(V(q) for q in {"glow": ((2, 7, 5), (17, 1.5, 4.5)), "spore": ((5, 5, 5), (-0.5, -16, 10)), "root": ((-7, 1, 5), (7, -11, 6)), "mole": ((-3, -2, 5), (0, 14, 5)), "blue": ((2, -6, 5), (13, 0.5, 3.5))}[c.name]),
        "out": (V((0, 0, 5)), walk[last] + UP * 5),
        "mouth": (walk[back] + UP * 5, walk[first] + UP * 5.5),
        "hall": (walk[first] + UP * 5, V((0, 0, 6.5))),
        "left": (inner(walk[first].lerp(walk[last], 0.4) - side * c.half[1] * 0.45 + UP * 5), side * 16 + UP * 6.5),
        "right": (inner(walk[first].lerp(walk[last], 0.4) + side * c.half[1] * 0.45 + UP * 5), -side * 16 + UP * 6.5),
    }


NEW = {"glow": (LEAVES, FLOOR), "spore": (STONE, GLASS, FLESH, GLOW, FLOOR), "root": (WOOD, FLOOR), "mole": (GLASS, GLOW, FLOOR), "blue": (FLOOR,)}  # what this round changes; the rest stays as uploaded


def anchors(folder, names):
    """Only `triangles` and `materials` of the pieces in final2; everything else in world/anchors/caves.json belongs to others by now."""
    path = ROOT / "world" / "anchors" / "caves.json"
    table = json.loads(path.read_text(encoding="utf-8"))
    for name in names:
        for piece in NEW[name]:
            data = json.loads((folder / "final2" / f"cave_{name}_{piece}.json").read_text())
            table[f"cave_{name}"]["triangles"][piece], table[f"cave_{name}"]["materials"][piece] = len(data["f"]), data["info"]["material"]
        print("ANCHORS", name, table[f"cave_{name}"]["triangles"], sum(table[f"cave_{name}"]["triangles"].values()))
    text = re.sub(r"\[\s+(-?[\d.]+),\s+(-?[\d.]+),\s+(-?[\d.]+)\s+\]", r"[\1, \2, \3]", json.dumps(table, indent=1))  # same form as tools/cave_walls.py
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def lamp(at, power, color, size=0.6):
    light = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "POINT"))
    light.data.energy, light.data.color, light.data.shadow_soft_size = power, color, size
    light.location = at
    bpy.context.collection.objects.link(light)


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)


def run(folder, names, args):
    (folder / "final2").mkdir(exist_ok=True)
    for name in names:
        clear()
        c = Cave(name, folder)
        pieces = {STONE: lining(c)}
        check(c, pieces[STONE])
        detail = LOOK[name].get("detail")
        facts = {"anchors": {}, "boxes": [], "note": ""}
        if detail and "--bare" not in args:
            extra, facts = detail(c, k._tree_of(pieces[STONE]))
            pieces.update(extra)
            pieces[FLOOR] = rubble(c, k._tree_of(pieces[STONE]), pieces, facts)
        for m, ob in pieces.items():
            ob.name = f"cave_{name}_{m}"
            ob["look"] = qf.ROCK if m == STONE else "plain" if m == FLOOR else m
            if m in NEW[name] and "--dry" not in args and "--bare" not in args:
                k.export(ob, folder / "final2" / f"cave_{name}_{m}.json", {"material": "Slate" if m == FLOOR else ROBLOX[m]})
        print("TOTAL", name, {m: qf.count_of(ob) for m, ob in pieces.items()}, "detail", sum(qf.count_of(ob) for m, ob in pieces.items() if m != STONE))
        way_of_detail(c, pieces, facts["boxes"])
        if "--quick" in args:
            continue
        terrain(c)
        qt.studio()
        bpy.data.objects["Sun"].hide_render = True
        scene = bpy.context.scene
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.16
        for at, color, reach in facts.get("lamps") or [((0, 0, 9), (1, 0.9, 0.8), 30), ((c.half[0] * 0.55, c.half[1] * 0.2, 8), (0.6, 0.8, 1), 25), ((-c.half[0] * 0.5, -c.half[1] * 0.2, 8), (1, 0.75, 0.5), 25)]:
            lamp(at, 5.2 * reach**2, color)
        views = LOOK[name].get("views") or outlooks(c)
        if name == "mole":
            views = {**views, "behind": (V((2, 0.5, 5)), V((11, 1.1, 8.3))), "behind2": (V((3, 6, 5)), V((11, 1.1, 8.3)))}
        views["up"] = {"glow": (V((2, 2, 3)), V((4, -8, 18))), "spore": (V((5, -12, 7)), V((11, -21, 8.5))), "root": (V((-2, -1, 3)), V((6, -8, 13))), "mole": (V((1, 1, 4)), V((-5, -10, 6))), "blue": (V((-4, 3, 5)), V((-11, -6, 1)))}[name]
        views["ground"] = {"glow": (V((-3, 3, 5)), V((-16, 2, 0))), "spore": (V((0, 2, 5)), V((-1, -12, 0))), "root": (V((0, 0, 5)), V((-9, 10, 0))), "mole": (V((2, 4, 5)), V((8, 11, 0))), "blue": (V((-3, -2, 5)), V((-9, -9, 0)))}[name]
        if "--boxes" in args:
            qf.box_frames(facts["boxes"], (0, 0, 0))
        qf.frames(folder, name, {n: (eye, to, 17, (1200, 800)) for n, (eye, to) in views.items()}, args)
    if "--bare" not in args and "--dry" not in args:
        anchors(folder, names)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    want = [a for a in args[1:] if not a.startswith("--")] or list(CAVES)
    run(Path(args[0]), want, args)
