"""blender -b --factory-startup --python tools/model/quarter_hill.py -- OUT_DIR [names] [--dry] [--view=a,b] [--no-far]

Spore Mountain (west quarter of Bubble Meadow, docs/STIL.md version 2): mycelium country, fungi are the trees here.
Residents climb and live on the fungi with pegs, planks and woven things, the researchers collect spores with steel, cloth and glass.

Same table as outpost.py: BUILD[name] = (function returning {piece: mesh}, pieces). All pieces of a model share one origin (ground, middle);
spore_collector_head has its own on the bearing. Anchors and colliders go to world/anchors/hill.json in Roblox axes.
Blender (x, y, z) arrives in Roblox as (-x, z, y), because that is what kit.export writes.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import flora2 as f
import geology as geo
import kit as k
import outpost as o
import quarter_terraces as qt
import quarter_village as qv
from outpost import C, FABRIC, GLOW, METAL, STONE, beam, bolts, box, cloth, dust, flat, hang, lathe, make, mat, put, recolor, rod, tint
from quarter_village import OLD, anchor, at, collider, slope

mix, rgb, TAU, UP, V = k.mix, k.rgb, math.tau, Vector((0, 0, 1)), Vector
TIMBER, STEM, CAP = "timber", "stem", "cap"
ROBLOX = {"stem": "Wood", "cap": "SmoothPlastic", "timber": "Wood", "fabric": "Fabric", "metal": "Metal", "stone": "Slate", "glow": "Neon", "far": "SmoothPlastic", "rock": "Slate", "flesh": "SmoothPlastic", "shell": "SmoothPlastic", "lining": "SmoothPlastic", "glass": "Glass", "water": "Glass"}
ANCHORS = {}
SHADE = f.SHADE

# flesh of the fungi: umber and slate brown, old bone at the margin, never red
FLESH = rgb(164, 142, 112)  # stipe, sunlit rib
FURROW = rgb(70, 58, 50)
DEAD = rgb(150, 144, 130)
DEAD_DARK = rgb(74, 70, 68)
MARGIN = rgb(188, 168, 130)
GILL = rgb(178, 154, 118)
GILL_DEEP = rgb(66, 54, 48)
UMBER = (rgb(58, 46, 42), rgb(98, 76, 58), rgb(140, 114, 82))
SLATE = (rgb(44, 52, 54), rgb(70, 78, 74), rgb(124, 120, 96))
TEALED = (rgb(32, 58, 60), rgb(54, 86, 80), rgb(128, 128, 98))
ASHEN = (rgb(84, 80, 76), rgb(120, 114, 104), rgb(158, 152, 136))
GREEN = mix(C["teal_deep"], C["olive"], 0.35)


def clamp(x, a=0.0, b=1.0):
    return min(max(x, a), b)


def paint(ob, colors):
    k._paint(ob, colors)
    return ob


def tilted(p, lean=0.0, towards=0.0, turn=0.0):
    """Place of a cap: its plane falls by `lean` degrees towards the direction `towards`, then local +X looks to `turn`."""
    axis = V((-math.sin(math.radians(towards)), math.cos(math.radians(towards)), 0))
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(lean), 4, axis) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def shell(name, verts, faces, colors):
    """Open skin with given winding; points no face uses are left out."""
    used = sorted({i for q in faces for i in q})
    new = {old: i for i, old in enumerate(used)}
    bm = bmesh.new()
    made = [bm.verts.new(verts[i]) for i in used]
    for q in faces:
        bm.faces.new([made[new[i]] for i in q])
    return paint(k._object(name, bm, colors[0]), [colors[i] for i in used])


# ---------------------------------------------------------------- caps

class Cap:
    """Cap of a fungus: top skin, thin pale margin with tears, pleated gills below (every second gill is short).
    sector = None: whole cap on a stipe; sector = half angle in degrees: bracket that grows out of something at local -X."""

    def __init__(self, place, reach, side=None, gills=40, sector=None, dome=0.25, umbo=0.0, drop=0.06, flesh=0.14, depth=0.07, edge=0.022, inner=0.16, wave=0.04, waves=3,
                 tears=(), rows=6, under=4, tones=UMBER, seed=1, zones=0, green=0.3, dead=0.0, curl=0.0, flat_top=0.0, gill=GILL):
        self.m, self.reach, self.side, self.seed = place, reach, side or reach, seed
        self.sector = math.radians(sector) if sector else None
        self.dome, self.umbo, self.drop = dome * reach, umbo * reach, drop * reach
        self.flesh, self.depth, self.edge = flesh * reach, depth * reach, edge * reach
        self.inner, self.wave, self.waves, self.tears = inner, wave * reach, waves, [(math.radians(a), math.radians(w), d) for a, w, d in tears]
        self.zones, self.curl, self.flat_top = zones, curl * reach, flat_top
        self.gills, self.rows, self.under, self.tones, self.green, self.dead, self.gill = gills, rows, under, tones, green, dead, gill
        rng = self.rng = random.Random(seed * 13 + 7)
        n = 2 * gills
        if self.sector:
            self.angles = [-self.sector + 2 * self.sector * j / n for j in range(n + 1)]
        else:
            self.angles = [TAU * (j + 0.3 * math.sin(j * 1.7 + seed)) / n for j in range(n)]
        for a, w, _ in self.tears:  # columns lie exactly on the tear, so it stays sharp
            for q in (a - w, a, a + w):
                pool = range(0, len(self.angles), 2)
                j = min(pool, key=lambda i: abs((self.angles[i] - q + math.pi) % TAU - math.pi))
                self.angles[j] = q if self.sector else q % TAU if j else q
        self.jag = [1 + rng.uniform(-0.028, 0.028) for _ in self.angles]

    def radius(self, a, j=None):
        c, s = math.cos(a), math.sin(a)
        r = 1 / math.sqrt((c / self.reach) ** 2 + (s / self.side) ** 2)
        q = self.seed * 1.37
        r *= 1 + 0.05 * math.sin(2 * a + q) + 0.045 * math.sin(3 * a + 2 * q) + 0.03 * math.sin(7 * a + 3 * q)
        if self.sector:
            r *= 0.3 + 0.7 * max(math.cos(clamp(a / self.sector, -1, 1) * math.pi / 2), 0) ** 0.5
        for a0, w, d in self.tears:
            gap = abs((a - a0 + math.pi) % TAU - math.pi)
            if gap < w:
                r *= 1 - d * (1 - gap / w)
        return r * (self.jag[j] if j is not None else 1)

    def high(self, t, a):
        q, t = self.seed * 2.1, min(t, 1)
        z = self.dome * (1 - t ** (1.3 if self.sector else 1.9)) + self.umbo * math.exp(-((t / 0.2) ** 2)) - self.drop * t**5
        z += self.wave * t * t * (math.sin(self.waves * a + q) + 0.5 * math.sin((2 * self.waves + 1) * a - q))
        z += self.curl * t**4 * max(noise.noise(V((math.cos(a) * 1.3, math.sin(a) * 1.3, q))), 0) * 2
        if self.zones:
            z += 0.016 * self.reach * math.cos(t * self.zones * TAU) * t
        return z * (1 - self.flat_top) + self.flat_top * self.dome * 0.5 * (1 - t**6)

    def body(self, t):
        return self.edge + self.flesh * max(1 - t, 0) ** 1.4

    def local(self, t, a, j=None, below=0.0):
        r = self.radius(a, j) * t
        return V((math.cos(a) * r, math.sin(a) * r, self.high(t, a) - below))

    def point(self, t, a, below=0.0):
        """World point on the top skin; below = 1 lies on the lower side."""
        return self.m @ self.local(t, a, None, below * self.body(t))

    def gill_depth(self, t, j):
        full = (j // 2) % 2 == 0
        start = self.inner if full else 0.5
        return self.depth * clamp((t - start + (0.35 if full else 0)) / 0.3) * clamp((1.02 - t) / 0.22) ** 0.7

    def build(self, name=CAP):
        rng, n = self.rng, len(self.angles)
        ring = self.sector is None
        points, colors, faces = [], [], []
        q = self.seed * 3.3

        def add(p, c):
            points.append(p)
            colors.append(c)
            return len(points) - 1

        def face(idx, want):
            a, b, c = (points[i] for i in idx[:3])
            normal = (b - a).cross(c - a)
            faces.append(idx if normal.dot(want) >= 0 else idx[::-1])

        # top: every second column
        tops = list(range(0, n, 2))
        rows = [0.07] + [0.07 + 0.93 * ((i + 1) / self.rows) ** 0.85 for i in range(self.rows)]
        grid = []
        for i, t in enumerate(rows):
            row = []
            for j in tops:
                a = self.angles[j]
                p = self.local(t, a, j)
                c = f.ramp(self.tones, t * 1.02 + 0.13 * math.sin(a * 9 + q) * t)
                streak = noise.noise(V((math.cos(a) * 6, math.sin(a) * 6, q + t * 1.3)))
                c = mix(c, self.tones[0], clamp(streak * 1.1) * 0.6)
                if self.zones:
                    c = mix(c, mix(self.tones[0], (0.1, 0.1, 0.1), 0.2) if math.cos(t * self.zones * TAU) < 0 else self.tones[2], 0.42)
                lichen = noise.noise(V((p.x, p.y, 0)) * (2.6 / self.reach) + V((q, 0, 0))) + 0.5 * noise.noise(V((p.x, p.y, 0)) * (7 / self.reach) + V((0, q, 0)))
                c = mix(c, GREEN, clamp((lichen - 0.62 + self.green) * 3.2, 0, 0.75) * (1 - t**8))
                if t > 0.97:
                    c = mix(c, MARGIN, 0.65)
                row.append(add(p, mix(c, DEAD, self.dead * 0.75)))
            grid.append(row)
        m = len(tops)
        cols = range(m) if ring else range(m - 1)
        middle = add(V((0, 0, self.high(0, 0))), mix(self.tones[0], DEAD_DARK, self.dead))
        for j in cols:
            b = (j + 1) % m
            face((middle, grid[0][j], grid[0][b]), UP)
            for x, y in zip(grid, grid[1:]):
                face((x[j], y[j], y[b], x[b]), UP)
        # below: pleats, all columns
        unders = [1 - (1 - self.inner) * (i / self.under) ** 1.15 for i in range(self.under + 1)]
        lower = []
        for i, t in enumerate(unders):
            row = []
            for j in range(n):
                a = self.angles[j]
                ridge = j % 2 == 1
                down = self.body(t) + (self.gill_depth(t, j) if ridge and i else 0)
                p = self.local(t, a, j if j % 2 == 0 else None, down) if i else self.local(t, a, j, down)
                if i == 0:
                    c = MARGIN
                else:
                    c = mix(self.gill, GILL_DEEP, 0.1 + 0.45 * (1 - t) ** 1.2) if ridge else mix(GILL_DEEP, self.gill, 0.16 * t)
                row.append(add(p, mix(c, DEAD if ridge else DEAD_DARK, self.dead * 0.75)))
            lower.append(row)
        span = range(n) if ring else range(n - 1)
        for x, y in zip(lower, lower[1:]):
            for j in span:
                b = (j + 1) % n
                # the quad is cut along the gill, both sides of a ridge alike
                if j % 2:
                    face((x[j], y[j], y[b]), -UP), face((x[j], y[b], x[b]), -UP)
                else:
                    face((x[b], y[b], y[j]), -UP), face((x[b], y[j], x[j]), -UP)
        if ring:  # closed round the stipe
            plug = add(V((0, 0, self.high(0, 0) - self.body(0) - 0.4 * self.depth)), GILL_DEEP)
            for j in span:
                face((lower[-1][j], lower[-1][(j + 1) % n], plug), -UP)
        # margin: three triangles a column
        rim = [add(points[i].copy(), mix(MARGIN, DEAD, self.dead * 0.6)) for i in grid[-1]]
        edge = [add(points[i].copy(), mix(mix(MARGIN, GILL_DEEP, 0.25), DEAD, self.dead * 0.6)) for i in lower[0]]
        for j in cols:
            b, h, e = (j + 1) % m, 2 * j + 1, (2 * j + 2) % n
            out = V((math.cos(self.angles[h]), math.sin(self.angles[h]), 0))
            face((rim[j], edge[2 * j], edge[h]), out), face((rim[j], edge[h], rim[b]), out), face((rim[b], edge[h], edge[e]), out)
        bm = bmesh.new()
        made = [bm.verts.new(self.m @ p) for p in points]
        for idx in faces:
            bm.faces.new([made[i] for i in idx])
        ob = paint(k._object("Cap", bm, self.tones[1]), colors)
        return mat(name, ob)[0]

    def scales(self, count, size, name=CAP, first=0.16):
        """Shaggy scales: what is left of the skin after the cap grew, in loose rings, smaller outwards."""
        rng, verts, faces, colors = self.rng, [], [], []
        for i in range(count):
            t = first + (0.9 - first) * (i / count) ** 0.75
            a = i * 2.39996 + rng.uniform(-0.3, 0.3)
            if self.sector:
                a = (a % TAU / TAU * 2 - 1) * self.sector * 0.75
            s = size * rng.uniform(0.6, 1.3) * (1.15 - 0.5 * t)
            r = self.radius(a) * t
            da, dt = s * 0.55 / max(r, 0.1), s * 0.8 / self.reach
            q = len(verts)
            lift = 0.16 * s
            verts += [self.point(t, a) + UP * 0.02, self.point(t + dt * 0.7, a - da) + UP * lift, self.point(min(t + dt * 1.5, 0.98), a + rng.uniform(-0.3, 0.3) * da) + UP * lift * 1.1, self.point(t + dt * 0.75, a + da) + UP * lift]
            faces += [(q, q + 1, q + 2), (q, q + 2, q + 3)]
            c = mix(self.tones[0], (0.12, 0.1, 0.1), 0.25)
            colors += [c, mix(c, self.tones[2], 0.35), mix(c, self.tones[2], 0.55), mix(c, self.tones[2], 0.35)]
        return mat(name, make(verts, faces, self.tones[0], colors, face_out=UP))

    def flakes(self, count, long, name=CAP):
        """Old skin torn along its fibres: narrow pointed flakes, dense at the crest, gone at the margin, hardly darker than the cap."""
        rng, verts, faces, colors = self.rng, [], [], []
        for i in range(count):
            t = 0.1 + 0.62 * (i / count) ** 0.8 + rng.uniform(-0.03, 0.03)
            a = i * 2.39996 + rng.uniform(-0.25, 0.25)
            l = long * rng.uniform(0.6, 1.35) / self.reach
            r = max(self.radius(a) * t, 0.1)
            da = long * 0.17 * rng.uniform(0.8, 1.3) / r
            q = len(verts)
            lift = 0.035 * long
            skew = rng.uniform(-0.5, 0.5) * da
            verts += [self.point(t, a) + UP * 0.03, self.point(t + l * 0.6, a - da) + UP * lift, self.point(min(t + l, 0.95), a + skew) + UP * lift * 1.6, self.point(t + l * 0.5, a + da) + UP * lift]
            faces += [(q, q + 1, q + 2), (q, q + 2, q + 3)]
            c = f.ramp(self.tones, t * 0.8)
            colors += [mix(c, self.tones[0], 0.3), mix(c, self.tones[2], 0.2), mix(c, self.tones[2], 0.65), mix(c, self.tones[0], 0.25)]
        return mat(name, make(verts, faces, self.tones[0], colors, face_out=UP))

    def glow(self, count, a0, a1, t0=0.55, t1=0.93, width=0.0036):
        """Light on the edge of a few gills: thin strips that end in a point."""
        out = []
        ridges = [j for j in range(1, len(self.angles), 2) if (math.degrees(self.angles[j]) - a0) % 360 < (a1 - a0) % 361]
        self.rng.shuffle(ridges)
        for j in ridges[:count]:
            a = self.angles[j]
            s = self.rng.uniform(t0, t1 - 0.16)
            e = s + self.rng.uniform(0.1, 0.16)
            verts, colors, steps = [], [], 3
            for i in range(steps + 1):
                t = s + (e - s) * i / steps
                # straight between the rows of the pleats, a hair below
                p = self.under_point(t, j) - UP * 0.05
                w = width * self.reach * math.sin(math.pi * clamp(0.15 + 0.75 * i / steps))
                d = V((-math.sin(a), math.cos(a), 0))
                verts += [self.m @ (p - d * w), self.m @ (p + d * w)]
                colors += [mix(C["glow"], C["teal"], 0.25 + 0.5 * abs(i / steps - 0.5))] * 2
            out.append(make(verts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(steps)], C["glow"], colors, face_out=-UP))
        return mat(GLOW, out)

    def under_point(self, t, j):
        unders = [1 - (1 - self.inner) * (i / self.under) ** 1.15 for i in range(self.under + 1)]
        a = self.angles[j]
        at_ = lambda i: self.local(unders[i], a, None if i else j, self.body(unders[i]) + (self.gill_depth(unders[i], j) if i else 0))
        for i in range(self.under):
            if unders[i + 1] <= t <= unders[i]:
                return at_(i).lerp(at_(i + 1), (unders[i] - t) / (unders[i] - unders[i + 1]))
        return at_(self.under)

    def veil(self, a0, a1, long, name=CAP, color=None, step=1.25):
        """Remains of the veil: one torn curtain along a piece of the margin, threads and holes, seen from both sides."""
        rng, color = self.rng, color or mix(MARGIN, DEAD, self.dead)
        a0, a1 = math.radians(a0), math.radians(a1)
        count = max(3, round((a1 - a0) * self.radius((a0 + a1) / 2) / step))
        tops, mids, lows = [], [], []
        fall = rng.uniform(0.4, 0.7)
        for i in range(count + 1):
            a = a0 + (a1 - a0) * (i + (rng.uniform(-0.3, 0.3) if 0 < i < count else 0)) / count
            ends = min(i, count - i) / count * 2
            fall = clamp(fall + rng.uniform(-0.45, 0.45), 0.12, 1.0) if i % 3 else rng.uniform(0.5, 1.15)
            l = long * fall * (0.35 + 0.65 * ends**0.6)
            p, q = self.point(0.975, a, 1), self.point(0.93, a, 1)
            tops.append(p + UP * 0.05)
            mids.append(p.lerp(q, 0.4 + 0.3 * math.sin(i * 1.9)) - UP * l * 0.45)
            lows.append(p.lerp(q, 0.3 + 0.9 * math.sin(i * 1.3) * 0.6) - UP * l)
        verts, colors, faces, n = [], [], [], count + 1
        for s in (0, 1):
            verts += tops + mids + lows
            colors += [mix(color, FURROW, 0.08)] * n + [mix(color, FURROW, 0.22 + 0.12 * (i % 2)) for i in range(n)] + [mix(color, FURROW, 0.42)] * n
            b = 3 * n * s
            for i in range(count):
                hole = count > 5 and i % 5 == 3
                quads = [(b + i, b + i + 1, b + n + i + 1, b + n + i)]
                if not hole:
                    quads.append((b + n + i, b + n + i + 1, b + 2 * n + i + 1, b + 2 * n + i) if i % 2 else (b + n + i, b + n + i + 1, b + 2 * n + i))
                faces += [q if s else q[::-1] for q in quads]
        return mat(name, shell("Veil", verts, faces, colors))


def rag(p, side, long, wide, rng, color, steps=3, wind=(0.0, 0.0, 0.0), sheets=2):
    """Torn strip of skin that hangs down, seen from both sides: 4 * steps + 2 triangles a side."""
    side = V(side).normalized()
    out = side.cross(UP)
    bow = rng.uniform(-0.18, 0.18) * long
    rows = []
    for i in range(steps + 1):
        t = i / steps
        mid = p - UP * long * t + out * bow * math.sin(t * 2.2) + V(wind) * t * t * long + side * rng.uniform(-0.12, 0.12) * wide * t
        w = wide / 2 * (1 - 0.72 * t) * rng.uniform(0.8, 1.2)
        rows.append((mid - side * w - UP * rng.uniform(0, 0.1) * long * t, mid + out * 0.12 * wide * (1 if i % 2 else -0.5), mid + side * w * rng.uniform(0.7, 1.1)))
    verts, faces, colors = [], [], []
    for s in range(sheets):
        base = len(verts)
        for i, row in enumerate(rows):
            verts += [q + out * (0.02 if s else -0.02) for q in row]
            t = i / steps
            colors += [mix(color, FURROW, 0.15 + 0.35 * t)] * 3
        for i in range(steps):
            for j in (0, 1):
                quad = [base + i * 3 + j, base + i * 3 + j + 1, base + i * 3 + j + 4, base + i * 3 + j + 3]
                faces.append(quad if s else quad[::-1])
    return shell("Rag", verts, faces, colors)


def skirt(at_, axis, r, long, seed, color=None, cols=13, flare=0.55, gap=None, name=CAP):
    """Ring of the torn veil round a stipe: hangs, flares, has a ragged lower edge."""
    rng = random.Random(seed)
    color = color or MARGIN
    turn = V(axis).normalized().to_track_quat("Z", "Y").to_matrix()
    verts, colors, faces = [], [], []
    drop = [rng.uniform(0.45, 1.25) for _ in range(cols)]
    for s in (0, 1):
        for i, (t, e) in enumerate(((0, 0.0), (0.45, 0.75), (1, 1.0))):
            for j in range(cols):
                a = j / cols * TAU
                fall = long * t * (drop[j] if i == 2 else 0.9)
                out = r * (1 + flare * e * (1 + 0.25 * math.sin(a * 2 + seed))) + (0.1 * r if j % 2 else 0) * e
                verts.append(V(at_) + turn @ V((math.cos(a) * (out - 0.03 * s), math.sin(a) * (out - 0.03 * s), -fall)))
                colors.append(mix(color, FURROW, 0.1 + 0.3 * s + 0.18 * i * (j % 2)))
        base = s * 3 * cols
        for i in range(2):
            for j in range(cols):
                if gap and gap[0] < j < gap[1]:
                    continue
                b = (j + 1) % cols
                quad = (base + i * cols + j, base + i * cols + b, base + (i + 1) * cols + b, base + (i + 1) * cols + j)
                faces.append(quad if s else quad[::-1])
    ob = shell("Skirt", verts, faces, colors)
    return mat(name, ob)[0]


def ribs(place, reach, count, a0, a1, depth, rng, dome=0.2, inner=0.12, name=CAP, steps=4, whole=0.25):
    """What a dead cap leaves: the gills stand alone like the ribs of an umbrella, most of them broken."""
    out = []
    ends = []
    for i in range(count):
        a = math.radians(a0 + (a1 - a0) * (i + rng.uniform(-0.25, 0.25)) / max(count - 1, 1))
        far = 1.0 if rng.random() < whole else rng.uniform(0.45, 0.92)
        d, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        verts, colors = [], []
        sway = rng.uniform(-0.05, 0.05) * reach
        for j in range(steps + 1):
            t = inner + (far - inner) * j / steps
            p = d * reach * t + UP * reach * dome * (1 - t**1.8) + side * sway * t * t
            deep = depth * reach * (1 - 0.55 * j / steps) * (0.35 if j == steps else 1)
            w = 0.011 * reach * (1.3 - 0.8 * t)
            tone = mix(DEAD, DEAD_DARK, 0.25 + rng.uniform(-0.15, 0.25))
            verts += [p - side * w, p + side * w, p - UP * deep]
            colors += [mix(tone, MARGIN, 0.3), mix(tone, MARGIN, 0.3), mix(tone, DEAD_DARK, 0.5)]
        faces = []
        for j in range(steps):
            b = 3 * j
            faces += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4), (b + 2, b, b + 3, b + 5)]
        faces += [(3 * steps, 3 * steps + 1, 3 * steps + 2), (0, 2, 1)]
        ob = make(verts, faces, DEAD, colors)
        ob.data.transform(place)
        out.append(ob)
        ends.append((a, far))
    return mat(name, out), ends


def fibrous(ob, seed=1, light=FLESH, dark=FURROW, dead=None, hollows=(), ground=0.0, moss=0.35, moss_top=9.0, stretch=0.16):
    """Skin of a stipe by form: ribs pale and worn, furrows dark, long fibres, green at the wet foot."""
    mesh = ob.data
    around = [[] for _ in mesh.vertices]
    for e in mesh.edges:
        around[e.vertices[0]].append(e.vertices[1])
        around[e.vertices[1]].append(e.vertices[0])
    colors = []
    for i, v in enumerate(mesh.vertices):
        bend = 0.0
        if around[i]:
            middle = sum((mesh.vertices[j].co for j in around[i]), V()) / len(around[i])
            length = sum((mesh.vertices[j].co - v.co).length for j in around[i]) / len(around[i])
            bend = (v.co - middle).dot(v.normal) / max(length, 1e-4)
        p = v.co
        grain = noise.noise(V((p.x, p.y, p.z * stretch)) * 0.9 + V((seed * 5.1, 0, 0))) + 0.6 * noise.noise(V((p.x * 2.3, p.y * 2.3, p.z * stretch)))
        worn = clamp(0.56 + bend * 2.5 + 0.34 * grain)
        gone = dead(p) if dead else 0.0
        c = mix(mix(dark, DEAD_DARK, gone), mix(light, DEAD, gone), worn)
        if worn > 0.85:
            c = mix(c, MARGIN, (worn - 0.85) * 1.6)
        over = p.z - ground
        c = mix(c, C["earth"], clamp(1 - over / 1.8) * 0.6)
        wet = v.normal.z * 0.8 + noise.noise(p * 0.16 + V((seed, 0, 0))) * 1.1 + 0.5 * noise.noise(p * 0.6) - (1 - moss) - max(over - moss_top, 0) * 0.05
        c = mix(c, mix(GREEN, C["earth"], 0.25), clamp(wet * 5, 0, 0.8) * (1 - gone))
        for q, size in hollows:
            d = (p - V(q)).length / size
            if d < 1.15:
                c = mix(c, (0.13, 0.11, 0.11), clamp((1.15 - d) * 3.0, 0, 0.8))
        colors.append(c)
    return paint(ob, colors)


def sharpened(points):
    return [(*V(p[:3]), p[3]) for p in points]


def shaded(parts, reach, shade=0.58, ground=0.0, smooth=42):
    return o.done(parts, reach=reach, shade=shade, ground=ground, smooth=smooth)


def lessen(ob, triangles):
    ob.data.calc_loop_triangles()
    have = len(ob.data.loop_triangles)
    if have > triangles:
        m = ob.modifiers.new("Less", "DECIMATE")
        m.ratio = triangles / have
        k._select([ob])
        bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


# ---------------------------------------------------------------- the High Cap

# What it is: several fungi, a parasol and brackets of many years, fused into one organism that is older than the path. One half died; its
# stipe snapped and the gills of its cap stand bare. The residents drove pegs into the living half and laid planks on them, up to the
# slide on the eastern side cap and on to a lookout below the top cap.
# Silhouette: a leaning layered crown, highest left of the middle, one long arm to the left that carries the deck, a broken stump with
# umbrella ribs to the right, sky between all of them.

DECK, LOOK = 39.0, 60.0
TURN_A, TURN_B = (-60, 180), (180, 345)  # degrees of the way: ground to deck, deck to lookout
DECK_X = -52.0  # the slide begins here


def giant_ground(x, y):
    """The summit it needs: flat up to radius 26, then a wall down to the shoulder of the mountain and on to the foot."""
    r = math.hypot(x, y)
    return 0 if r < 26 else -(r - 26) * 6 if r < 32 else -36 - max(r - 54, 0) * 1.1 if r < 90 else -75.6


def giant_line(points):
    return [(*at(a, r, z), w) for a, r, z, w in points]


def stem_reach(z):
    """Outer radius of the living stem, without its ribs."""
    return qt.lerp_table([(0, 11.2), (4, 9.6), (10, 8.6), (20, 7.8), (30, 7.3), (40, 6.9), (52, 6.2), (62, 5.6), (72, 5.4)], z)


def giant_way():
    """Corners of the way: two runs, each with one slope."""
    runs = []
    for (a0, a1), (z0, z1), n, first in ((TURN_A, (0.1, DECK), 7, 21.5), (TURN_B, (DECK, LOOK), 5, None)):
        level = 17  # degrees beside the deck that are flat already
        angles = [a0 + (a1 - level - a0) * i / n for i in range(n + 1)] + [a1] if first else [a0] + [a0 + level + (a1 - a0 - level) * i / n for i in range(n + 1)]
        pts = []
        for i, a in enumerate(angles):
            z = z0 + (z1 - z0) * clamp((a - a0 - (0 if first else level)) / (a1 - a0 - level))
            r = stem_reach(z) + 4.3
            if first:
                r += (first - 15.5) * max(1 - i / 2, 0) + 5.2 * math.exp(-(((a - 46) / 34) ** 2))  # round the dead stipe
            pts.append(at(a, r, 0))
        rise = pts[:-1] if first else pts[1:]
        far = [0.0]
        for a, b in zip(rise, rise[1:]):
            far.append(far[-1] + (b - a).length)
        for p, d in zip(rise, far):
            p.z = z0 + (z1 - z0) * d / far[-1]
        (pts[-1] if first else pts[0]).z = DECK
        runs.append(pts)
    return runs


def giant_caps():
    """All caps of the giant with their places. Angles in the cap frame: 0 = the way it looks to."""
    caps = {}
    caps["top"] = Cap(tilted((2.5, 1, 68.5), 11, 214, 0), 33, 29, gills=44, dome=0.2, umbo=0.06, drop=0.13, flesh=0.085, depth=0.08, inner=0.15, wave=0.05, waves=3, edge=0.018,
                      tears=((238, 7, 0.44), (262, 4, 0.2), (18, 6, 0.3), (52, 9, 0.5), (118, 5, 0.25), (176, 7, 0.4), (318, 5, 0.22)), rows=5, under=3, tones=UMBER, seed=3, green=0.2, curl=0.05)
    caps["crown"] = Cap(tilted((-11.5, 4.5, 81.5), 15, 190, 0), 14.5, 13, gills=24, dome=0.3, umbo=0.12, drop=0.16, flesh=0.1, depth=0.09, inner=0.18, wave=0.06, tears=((200, 11, 0.4), (80, 8, 0.25), (292, 9, 0.35)), rows=4, under=2, tones=SLATE, seed=5, green=0.16)
    caps["north"] = Cap(tilted(at(122, 3, 52.5), 9, 122, 122), 21, 17, gills=22, sector=84, dome=0.18, drop=0.1, flesh=0.18, depth=0.08, inner=0.14, wave=0.05, tears=((20, 6, 0.34), (-46, 9, 0.4)), rows=4, under=2, tones=SLATE, seed=11, zones=3, green=0.24)
    caps["deck"] = Cap(tilted((-36.5, 0, 37.0), 3, 250, 0), 15.5, 14.5, gills=30, dome=0.1, drop=0.1, flesh=0.17, depth=0.11, inner=0.2, wave=0.03, waves=3, tears=((75, 9, 0.3), (250, 8, 0.36), (290, 6, 0.2)), rows=3, under=3, tones=TEALED, seed=14, green=0.25, flat_top=0.7)
    caps["front_low"] = Cap(tilted(at(-118, 5.5, 12.5), 8, -118, -118), 15, 12.5, gills=18, sector=100, dome=0.24, drop=0.12, flesh=0.24, depth=0.09, inner=0.15, tears=((28, 8, 0.3),), rows=4, under=2, tones=TEALED, seed=17, zones=3, green=0.34)
    caps["front_mid"] = Cap(tilted(at(-100, 4, 25), 9, -100, -100), 20, 15.5, gills=22, sector=102, dome=0.2, drop=0.12, flesh=0.2, depth=0.085, inner=0.15, tears=((-30, 7, 0.38), (14, 4, 0.2)), rows=4, under=2, tones=UMBER, seed=19, zones=4, green=0.22)
    caps["back"] = Cap(tilted(at(2, 4, 34.5), 7, 2, 2), 18, 14, gills=15, sector=84, dome=0.2, drop=0.1, flesh=0.2, depth=0.08, inner=0.15, tears=((-24, 9, 0.4),), rows=3, under=2, tones=TEALED, seed=27, zones=2, green=0.28)
    caps["look"] = Cap(tilted(at(20, 3, 56.0), 4, 0, 20), 20, 12, gills=15, sector=62, dome=0.08, drop=0.08, flesh=0.18, depth=0.09, inner=0.15, tears=((30, 9, 0.4),), rows=3, under=2, tones=ASHEN, seed=29, zones=2, green=0.0, dead=0.45)
    return caps


GIANT_LOW = ("deck", "front_low", "front_mid", "back")
DEAD_TOP = (52, 23.0, 54.0)  # angle, radius, height of the snapped stipe


def giant_stem(rng, quick=False):
    ring = [(-3, 9.6, 5.6), (0.5, 7.7, 4.6), (5, 6.0, 4.1), (12, 4.9, 3.7), (22, 4.3, 3.45), (34, 3.9, 3.2), (48, 3.4, 2.9), (60, 2.9, 2.6)]
    sway = lambda z: V((1.1 * math.sin(z / 17.0), 0.9 * math.sin(z / 13.0 + 1), 0))
    wood = []
    heads = ((2.5, 1, 71), (-10.8, 4.4, 82.3), (-3, 0, 64), (4.5, 3, 69.5))
    for i, a in enumerate((-95, -25, 105, 178)):
        pts = [(*(at(a + 62 * z / 60, r, z) + sway(z)), w * (1.1 if i in (0, 3) else 0.96)) for z, r, w in ring]
        x, y, z = heads[(1, 0, 3, 2)[i]]
        pts += [(x, y, z, 2.3 if i != 2 else 2.9)]
        wood.append(f.limb(pts, sides=18, steps=5, lobes=4, depth=0.3, twist=0.1, seed=i * 1.9))
    a, r, z = DEAD_TOP
    dead = giant_line([(36, 8.6, -3, 5.0), (37, 7.0, 1, 4.3), (39, 5.6, 8, 3.7), (42, 5.0, 18, 3.3), (45, 7.0, 27, 3.0), (48, 11.6, 34, 2.7), (50, 17.0, 41, 2.45), (51, 21.2, 48, 2.2), (a, r, z, 1.9)])
    wood.append(f.limb(dead, sides=16, steps=5, lobes=5, depth=0.34, twist=0.16, seed=4))
    wood.append(f.limb(giant_line([(180, 2.5, 22, 2.3), (181, 7.5, 27.5, 2.6), (181, 13, 31.2, 2.4), (180, 20, 33.0, 2.3), (180, 28, 33.6, 2.5), (180, 35, 34.6, 3.2), (180, 37, 36.2, 1.5)]), sides=14, steps=5, lobes=4, depth=0.24, twist=0.14, seed=2))
    wood.append(f.limb([(*sway(0), -3, 6), (0, 0, 4, 6), (0, 0, 20, 4.2), (0, 0, 40, 3.6), (0, 0, 62, 2.6)][1:], sides=12, steps=3, lobes=4, depth=0.1))
    # thick bodies where the brackets leave the stem
    for a, z, far, w in ((122, 49, 8, 2.5), (-100, 21.5, 8.5, 2.7), (-118, 9.5, 10, 2.5), (20, 53, 9, 2.3), (2, 31, 8, 2.3)):
        wood.append(f.limb(giant_line([(a, 2, z - 8.5, w * 0.7), (a, 5.0, z - 3.6, w), (a, far, z - 0.2, w * 0.6), (a, far + 3.5, z + 1.6, 0.25)]), sides=10, steps=4, lobes=3, depth=0.18, seed=a))
    # cords of mycelium: climb the foot, cross the summit, go into the rock. Free: the arrival of the path (-54) and the zip line (-85)
    for i, (a, far, w) in enumerate(((-112, 24, 1.5), (-140, 21.5, 1.25), (-168, 24.5, 1.7), (163, 22, 1.2), (138, 24.5, 1.6), (112, 22, 1.25), (84, 24, 1.5), (58, 22, 1.2), (34, 24.5, 1.7), (8, 22.5, 1.35), (-20, 20, 1.0))):
        bend = (1 if i % 2 else -1) * rng.uniform(6, 14)
        high = rng.uniform(7, 13)
        pts = [(a - bend * 0.3, 8.0, high, w * 0.6), (a, 10.4, high * 0.45, w * 0.95), (a + bend * 0.3, 13.5, high * 0.14 + 0.5, w), (a + bend * 0.9, 17, 0.35, w * 0.82), (a + bend * 0.6, far - 3, 0.1, w * 0.55), (a + bend, far, -1.2, w * 0.3)]
        wood.append(f.limb(giant_line(pts), sides=9, steps=5, lobes=2, depth=0.12, twist=0.1, seed=a, flat=1.1))
        side = -1 if bend > 0 else 1
        fork = [(a + bend * 0.5, 13.5, 0.9, w * 0.7), (a + bend * 0.5 + side * 9, 16.5, 0.25, w * 0.5), (a + bend * 0.5 + side * 13, 19.5, 0.05, w * 0.38), (a + bend * 0.5 + side * 12, 22.5, -1.0, w * 0.2)]
        wood.append(f.limb(giant_line(fork), sides=7, steps=4, lobes=2, depth=0.1, seed=a + 1))
    body = k.fuse(wood, voxel=0.5 if quick else 0.32, triangles=2700, smooth=1, name="Stem")
    for p, size, turn in (((-1.2, -11.2, 4.4), (5.4, 11, 10.5), 0.1), ((5.5, -6.4, 31.5), (2.6, 5, 7.5), 0.6), ((-7.8, -3.2, 44), (4, 2.4, 5.5), 0.4), ((7.0, 6.2, 9.5), (3.4, 4, 6), 0.8)):
        f.carve(body, p, size, turn)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if all(v.co.z < -1.6 for v in q.verts)], context="FACES")
    bm.to_mesh(body.data)
    bm.free()
    d = V((math.cos(math.radians(46)), math.sin(math.radians(46)), 0))
    gone = lambda p: clamp((p.dot(d) - 4.6 + 2.2 * noise.noise(p * 0.25)) / 2.6) * clamp((p.z + 2) / 9)
    fibrous(body, 4, dead=gone, moss_top=14, hollows=(((-1.2, -8.2, 4.4), 4.6), ((5.0, -5.4, 31.5), 2.6), ((-6.2, -3.0, 44), 2.3), ((6.0, 5.4, 9.5), 2.6)))
    return mat(STEM, body)[0]


def giant_dead(rng):
    """Right side: splinters on the snapped stipe, bare ribs of its cap and the piece of skin that is left."""
    a, r, z = DEAD_TOP
    p, parts = at(a, r, z), []
    for i in range(7):  # splinters
        q = i / 7 * 360
        foot = p + at(q, 1.5, -1.6)
        tall = (6.5 if i in (2, 3) else 4.4 if i in (1, 4) else 2.4) * rng.uniform(0.8, 1.15)
        parts.append(mat(STEM, twig([(*foot, 1.05), (*(foot + UP * tall * 0.5 + at(q, 0.25)), 0.66), (*(foot + UP * tall + at(q + 40, 0.7)), 0)], mix(DEAD, DEAD_DARK, rng.uniform(0.1, 0.5))))[0])
    place = tilted(at(a, r - 0.6, z - 3.5), 14, 62, 0)
    bones, _ = ribs(place, 19, 21, -98, 132, 0.1, rng, dome=0.2, inner=0.08, whole=0.4, steps=3)
    parts += bones
    left = Cap(place, 18.4, gills=14, sector=50, dome=0.2, drop=0.04, flesh=0.012, depth=0.02, inner=0.2, edge=0.012, tears=((-22, 8, 0.45), (12, 6, 0.3), (38, 6, 0.4)), rows=3, under=1, tones=ASHEN, seed=41, green=-0.1, dead=0.9)
    left.m = place @ Matrix.Rotation(math.radians(82), 4, "Z")
    parts.append(left.build("cap_top"))
    parts += left.veil(-34, -6, 6.5, "cap_top", DEAD, step=2.0)
    for ob in bones:
        ob["mat"] = "cap_top"
    return parts


def mycel_giant(quick=False):
    rng = random.Random(61)
    body = giant_stem(rng, quick)
    tree = k._tree_of(body)
    caps = giant_caps()
    parts = [body]
    for name, cap in caps.items():
        kind = "cap_low" if name in GIANT_LOW else "cap_top"
        parts.append(cap.build(kind))
    parts.append(caps["top"].flakes(44, 4.6, "cap_top"))
    parts.append(caps["crown"].flakes(12, 2.6, "cap_top"))
    for a0, a1, long in ((196, 224, 6.5), (272, 300, 7.5), (28, 43, 6.0), (80, 104, 6.5)):
        parts += caps["top"].veil(a0, a1, long, "cap_top", step=2.3)
    for a0, a1, long in ((214, 250, 3.8), (20, 60, 3.0)):
        parts += caps["crown"].veil(a0, a1, long, "cap_top", step=2.3)
    for name, a0, a1, long in (("north", -32, -6, 5.5), ("deck", 262, 285, 3.4), ("deck", 86, 118, 4.0), ("front_mid", -14, 10, 3.6)):
        parts += caps[name].veil(a0, a1, long, "cap_low" if name in GIANT_LOW else "cap_top", step=2.0)
    parts += giant_dead(rng)
    # the old veil below the top cap and round the arm of the deck
    parts.append(skirt((1.2, 0.6, 65.5), (0.1, 0.05, 1), 5.4, 3.4, 5, cols=11, flare=0.2, name="cap_top"))
    parts.append(skirt((-27.5, 0, 34.6), (-1, 0, 0.35), 2.5, 2.6, 9, cols=8, flare=0.8, name="cap_low"))
    # light on few gills only
    parts += caps["top"].glow(8, 200, 330) + caps["front_mid"].glow(3, -60, 60) + caps["deck"].glow(3, 200, 330) + caps["front_low"].glow(2, -50, 50) + caps["north"].glow(2, -50, 50)
    parts += giant_build(tree, caps, rng)
    out = shaded(parts, reach=7.0, shade=0.52)
    if "--check" in sys.argv:
        head_room(out)
    return out


def pole(points, color=None, sides=4, seed=0, **_):
    """Round wood of the residents, few sides, open where it is hidden: 2 * sides triangles a piece, sides - 2 for the end."""
    pts = [(V(p[:3]), p[3]) for p in points]
    color = color or C["bark"]
    verts, colors, faces = [], [], []
    d = (pts[-1][0] - pts[0][0]).normalized()
    u = d.cross(UP if abs(d.z) < 0.8 else V((1, 0, 0))).normalized()
    w = u.cross(d)
    for i, (p, r) in enumerate(pts):
        for j in range(sides):
            a = (j + 0.5) / sides * TAU
            bump = 1 + 0.13 * math.sin(j * 2.3 + i * 1.7 + seed)
            verts.append(p + (u * math.cos(a) + w * math.sin(a)) * r * bump)
            colors.append(mix(color, C["bark_dark"] if j % 2 else OLD, 0.25 + 0.1 * math.sin(i * 2 + j + seed)))
    for i in range(len(pts) - 1):
        for j in range(sides):
            b = (j + 1) % sides
            faces.append((i * sides + j, (i + 1) * sides + j, (i + 1) * sides + b, i * sides + b))
    n = len(pts) * sides
    faces.append(tuple(range(n - sides, n))[::-1])
    return shell("Pole", verts, faces, colors)


def jar_lamp(p, rng, size=1.0, cord=1.2, post=None):
    """Lamp of this quarter: luminous spores in an old sample jar, bark lid, held by a net of cord."""
    p = V(p)
    top = p - UP * cord
    out = mat(FABRIC, [rod(p, top, 0.06 * size, C["rope"], 3)])
    r = 0.42 * size
    out += mat(TIMBER, put(lathe([(0.1 * size, 0.2 * size), (r * 1.15, 0.0), (r * 0.9, -0.2 * size)], C["bark"], 6, [OLD, C["bark"], C["bark_dark"]]), top))
    out += mat(GLOW, put(lathe([(r * 0.55, -1.22 * size), (r, -0.9 * size), (r * 0.8, -0.18 * size)], C["glow"], 5, [C["glow"], mix(C["glow"], C["teal"], 0.1), mix(C["teal"], C["teal_deep"], 0.3)]), top))
    for i in range(3):
        d = at(120 * i + rng.uniform(0, 40), 1)
        out += mat(FABRIC, twig([(*(top + d * r * 1.1 - UP * 0.1 * size), 0.05 * size), (*(top + d * r * 1.14 - UP * 0.85 * size), 0.055 * size), (*(top - UP * 1.34 * size), 0)], C["rope"]))
    return out


def rope_rail(points, rng, high=3.5, lean=0.25, out=None, sink=0.9, ropes=(1.0, 0.52)):
    """Crooked posts with two ropes along points on the floor."""
    parts, tops = [], []
    for i, p in enumerate(points):
        p = V(p)
        q = p + V((rng.uniform(-lean, lean), rng.uniform(-lean, lean), high * rng.uniform(0.94, 1.1)))
        parts.append(mat(TIMBER, pole([(*(p - UP * sink), 0.25), (*q, 0.17)], tint(C["bark"], rng, 0.15), 4, i))[0])
        tops.append((p, q))
    for (p0, q0), (p1, q1) in zip(tops, tops[1:]):
        for t in ropes:
            h = t * 0.93
            a, b = p0.lerp(q0, h), p1.lerp(q1, h)
            pts = [a, (a + b) / 2 - UP * rng.uniform(0.15, 0.4), b] if t == ropes[0] else [a, b - UP * 0.05]
            verts, faces = [], []
            side = (b - a).cross(UP).normalized()
            for m in pts:
                verts += [m + UP * 0.1, m - UP * 0.06 + side * 0.09, m - UP * 0.06 - side * 0.09]
            for m in range(len(pts) - 1):
                faces += [(3 * m + e, 3 * m + 3 + e, 3 * m + 3 + (e + 1) % 3, 3 * m + (e + 1) % 3) for e in range(3)]
            rope = shell("Rope", verts, faces, [C["rope"], mix(C["rope"], C["bark"], 0.4), mix(C["rope"], C["bark"], 0.4)] * len(pts))
            parts.append(mat(FABRIC, rope)[0])
    return parts


def young(p, high, reach, lean, rng, tones=UMBER, seed=1, closed=0.0, kind="cap_low", gills=14, rows=4, under=2, sides=7):
    """Young parasol: stipe with a bulb, cap still bell-shaped."""
    p = V(p)
    d = at(lean, 1)
    top = p + UP * high + d * high * 0.16
    stipe = f.limb([(*(p - UP * 0.6), 0.16 * high ** 0.8), (*(p + UP * high * 0.12), 0.15 * high ** 0.8), (*(p + UP * high * 0.55 + d * high * 0.03), 0.075 * high ** 0.85), (*top, 0.07 * high ** 0.85)], sides=sides, steps=2 if rows > 3 else 1, lobes=3, depth=0.14, seed=seed)
    fibrous(stipe, seed, moss=0.5, moss_top=1.5)
    cap = Cap(tilted(top, 9, lean, rng.uniform(0, 360)), reach, gills=gills, dome=0.5 + closed, umbo=0.14, drop=0.3 + closed * 0.5, flesh=0.14, depth=0.1, inner=0.2, wave=0.05, tears=((rng.uniform(0, 360), 14, 0.35),), rows=rows, under=under, tones=tones, seed=seed, green=0.1)
    return mat(STEM, stipe) + [cap.build(kind)]


def giant_build(tree, caps, rng):
    """Everything the residents made, and the few instruments of the researchers."""
    wood, ropes, extra, boxes, points = [], [], [], [], {}
    run_a, run_b = giant_way()
    last = V((0, 0, 0))

    def inward(p, z):
        """Skin of the stem seen from p at height z."""
        d = V((-p.x, -p.y, 0)).normalized()
        hit = tree.ray_cast(V((p.x, p.y, z)) - d * 0.2, d, 30)
        return (hit[0], hit[1]) if hit[0] is not None else (V((0, 0, z)) - d * 5, -d)

    for w, way in enumerate((run_a, run_b)):
        far = [0.0]
        for a, b in zip(way, way[1:]):
            far.append(far[-1] + (b - a).length)
        long = far[-1]

        def on_way(d):
            i = max(j for j in range(len(way) - 1) if far[j] <= d + 1e-6)
            return way[i].lerp(way[i + 1], (d - far[i]) / (far[i + 1] - far[i]))

        def heading(d):
            a, b = on_way(max(d - 2.6, 0)), on_way(min(d + 2.6, long - 1e-3))
            return math.degrees(math.atan2(b.y - a.y, b.x - a.x))

        steps = int((way[-1].z - way[0].z) / 1.0)
        going = long / steps
        for s in range(steps):
            d = (s + 0.5) * going
            p, h = on_way(d), heading(d)
            tone = mix(C["canvas"], C["bark"], 0.15) if (w, s) in ((0, 17), (0, 18), (1, 9)) else tint(OLD, rng, 0.14)
            wood.append(put(box((0, 0, 0), (going * 1.06, 6.3 + rng.uniform(-0.5, 0.5), 0.36), tone, (rng.uniform(-1.6, 1.6), rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5)), bevel=0, crook=0.08, seed=s + 50 * w), p + UP * 0.28 + V((-p.x, -p.y, 0)).normalized() * 0.2, yaw=h)[0])
            radial = V((p.x, p.y, 0)).normalized()
            if s % 3 == 0 and p.length > 1:  # peg: driven into the stipe, sticks out a hand beyond the plank
                hit, _ = inward(p, p.z - 0.15)
                reach = (V((p.x, p.y, 0)) - V((hit.x, hit.y, 0))).length
                end = p + radial * (3.45 + rng.uniform(0, 0.5)) - UP * 0.12
                if reach < 7.5:
                    wood.append(pole([(*(hit - radial * 1.3 - UP * 0.55), 0.42), (*(p - UP * 0.2), 0.36), (*end, 0.27)], tint(C["bark"], rng, 0.16), sides=4))
                elif p.z > 1.2:  # first part of the way: trestles
                    wood.append(pole([(*(p - radial * 3.3 - UP * 0.15), 0.28), (*end, 0.28)], tint(C["bark"], rng, 0.14), sides=4))
                    for q in (-2.6, 2.7):
                        foot = p + radial * (q * 1.15)
                        wood.append(pole([(foot.x, foot.y, -0.8, 0.36), (*(p + radial * q - UP * 0.1), 0.27)], sides=4, seed=s))
            if s % 6 == 3 and p.z > 8:  # long prop down to the stipe
                hit, _ = inward(p, p.z - 7.5)
                wood.append(pole([(*(hit - radial * 0.8), 0.42), (*(p + radial * 1.9 - UP * 0.45), 0.3)], sides=4, seed=s))
        for a, b in zip(way, way[1:]):
            boxes.append(slope(a + UP * 0.46, b + UP * 0.46, 6.4, 0.8, extra=1.6))
            out = (b - a).cross(UP).normalized()
            out = -out if out.dot((a + b) / 2) < 0 else out
            boxes.append(slope(a + out * 3.2 + UP * 2.8, b + out * 3.2 + UP * 2.8, 0.4, 3.4, walk=False, extra=0.6))
        posts = []
        count = round(long / 6.2)
        for j in range(count + 1):
            d = min(max(long * j / count, 0.4), long - (3.6 if w == 0 else 0.5))
            p = on_way(d)
            posts.append(p + V((p.x, p.y, 0)).normalized() * 3.15)
        rail = rope_rail(posts, rng, 3.7, 0.3, sink=1.1)
        wood += [q for q in rail if q["mat"] == TIMBER]
        ropes += [q for q in rail if q["mat"] == FABRIC]
        for j in range(1 + w, len(posts), 5):
            out = V((posts[j].x, posts[j].y, 0)).normalized()
            extra += jar_lamp(posts[j] + UP * 3.5 + out * 0.42, rng, 0.95, 0.35)
            points[f"lamp_way_{w}_{j}"] = anchor(posts[j] + UP * 2.4 + out * 0.42)
    points["way_start"] = anchor(run_a[0] + UP * 0.4, run_a[0] - run_a[1])
    points["deck_landing"] = anchor((-11.2, 0, DECK + 0.1))

    # --- deck on the eastern cap: planks across two long logs, outline follows the cap
    half = [(8.0, 3.3), (15, 3.3), (25, 3.3), (30.5, 6.6), (36, 9.0), (43, 9.6), (48, 8.0), (51.6, 5.4)]
    wide = lambda x: qt.lerp_table(half, x)
    x, n = 8.2, 0
    while x < 51.4:
        step_ = rng.uniform(1.15, 1.45)
        w = wide(x + step_ / 2)
        cuts = [(-w, w)] if w < 4 else [(-w, c := rng.uniform(-3, 3)), (c, w)]
        for a, b in cuts:
            a, b = a - rng.uniform(0, 0.45) * (a < -2), b + rng.uniform(0, 0.45) * (b > 2)
            fresh = n in (21, 22, 40)
            wood.append(box((-x - step_ / 2, (a + b) / 2, DECK - 0.19 + rng.uniform(-0.03, 0.03)), (step_ - 0.1, b - a - 0.08, 0.38), mix(C["canvas"], C["bark"], 0.15) if fresh else tint(OLD, rng, 0.15), (rng.uniform(-0.4, 0.4), 0, rng.uniform(-1, 1)), bevel=0, crook=0.06, seed=n))
            n += 1
        x += step_
    for y, x1 in ((-2.3, 50.5), (2.3, 50.8)):
        wood.append(pole([(-7.5, y * 0.8, DECK - 0.9, 0.5), (-22, y, DECK - 0.85, 0.55), (-37, y * 1.3, DECK - 0.8, 0.5), (-x1, y * 1.1, DECK - 0.8, 0.42)], sides=4, seed=y))
    for x_, w in ((31, 6.6), (38, 9.2), (45, 9.0)):
        wood.append(pole([(-x_, -w - 0.4, DECK - 0.8, 0.32), (-x_, 0, DECK - 0.72, 0.4), (-x_ - 0.3, w + 0.5, DECK - 0.8, 0.3)], tint(C["bark"], rng, 0.1), sides=4))
    for s in (-1, 1):  # props from the arm up to the neck of the deck
        for x_ in (16, 24):
            wood.append(pole([(-x_ + 2.5, s * 1.0, 32.5, 0.42), (-x_ - 0.5, s * 3.0, DECK - 0.5, 0.3)], sides=4, seed=x_))
    for s in (-1, 1):
        edge_ = [(-16.2, s * 3.2, DECK)] + [(-x_, s * (wide(x_) - 0.1), DECK) for x_ in (23, 30.5, 36.5, 43, 48.5)] + [(-51.6, s * 4.0, DECK)]
        rail = rope_rail(edge_, rng, 3.5, 0.2)
        wood += [q for q in rail if q["mat"] == TIMBER]
        ropes += [q for q in rail if q["mat"] == FABRIC]
        for a, b in ((edge_[0], edge_[2]), (edge_[2], edge_[4]), (edge_[4], edge_[6])):
            boxes.append(slope(V(a) + UP * 3.5, V(b) + UP * 3.5, 0.4, 3.5, walk=False))
        # gate of the slide: two taller posts, worn where the hands hold, a narrow golden ring (usable)
        wood.append(pole([(-51.7, s * 3.4, DECK - 1.2, 0.42), (-51.9, s * 3.5, DECK + 3.5, 0.36), (-51.6, s * 3.1, DECK + 7.2, 0.3)], sides=4, seed=s))
        extra += mat(METAL, put(lathe([(0.36, -0.16), (0.47, 0), (0.36, 0.16)], qv.GOLD, 6), (-51.88, s * 3.48, DECK + 3.3)))
        ropes.append(qt.lashing((-51.65, s * 3.15, DECK + 6.5), (0, 0, 1), 0.34, 2, 0.12, 5))
    wood.append(pole([(-51.5, -4.6, DECK + 6.5, 0.24), (-51.6, 0, DECK + 7.3, 0.3), (-51.5, 4.5, DECK + 6.7, 0.22)], sides=4))
    for y, l in ((-2.1, 1.5), (-0.7, 2.1), (0.8, 1.3), (2.2, 1.8)):  # strips of veil show the wind to those who slide
        ropes.append(mat(FABRIC, rag(V((-51.6, y, DECK + 7.0)), (0, 1, 0), l, 0.75, rng, mix(MARGIN, C["teal"], 0.35 if y < 0 else 0.0), 3, (-0.25, 0, 0)))[0])
    extra += jar_lamp((-51.4, 4.3, DECK + 6.5), rng, 1.2, 0.5)
    # rack with slide mats of woven fibre, bench from a split log
    for s in (-1, 1):
        wood.append(beam((-39 + s * 1.9, 8.0, DECK), (-39 + s * 1.9, 8.5, DECK + 3.0), 0.3, C["bark"], bevel=0))
    wood.append(rod((-41.3, 8.3, DECK + 2.7), (-36.7, 8.3, DECK + 2.7), 0.17, OLD, 6))
    for i, x_ in enumerate((-40.3, -39.1, -37.9)):
        c = (C["canvas"], mix(C["canvas"], C["teal"], 0.45), mix(C["rust"], C["canvas"], 0.45))[i]
        ropes.append(cloth([[(x_ - 0.5 + 0.5 * q, 8.3 + y, DECK + z) for y, z in ((-0.45, 0.7 + 0.2 * i), (-0.3, 1.9), (0, 2.95), (0.3, 1.9), (0.42, 1.0))] for q in range(3)], 0.12, c, lambda t, s: mix(c, C["bark"], 0.25 * (round(s * 4) % 2))))
    wood += [pole([(-44.5, -8.0, DECK + 1.45, 0.66), (-41, -8.3, DECK + 1.5, 0.72), (-37.6, -8.0, DECK + 1.4, 0.62)], sides=5, seed=3)] + [pole([(x_, -8.1, DECK - 0.1, 0.5), (x_, -8.1, DECK + 1.3, 0.55)], sides=4, seed=x_) for x_ in (-43.2, -38.9)]
    boxes += [collider((-20.5, 0, DECK - 0.5), (25, 6.8, 1.0), walk=True), collider((-41.5, 0, DECK - 0.5), (12, 18.6, 1.0), walk=True), collider((-41.3, 0, DECK - 0.5), (21.4, 11, 1.0), walk=True), collider((-39, 8.3, DECK + 1.6), (4.8, 1, 3.2)), collider((-41, -8.1, DECK + 1), (7.4, 1.6, 2))]
    points |= {"slide_start": anchor((DECK_X, 0, DECK), (-1, 0, 0)), "deck": anchor((-40, 0, DECK), (-1, 0, 0)), "lamp_deck": anchor((-51.4, 4.3, DECK + 5)), "slide_mats": anchor((-39, 7.2, DECK), (0, -1, 0))}

    # --- lookout
    turn = -6
    spin = lambda u, v, z: at(turn, u) + at(turn + 90, v) + UP * z
    u = 6.4
    n = 0
    while u < 22:
        step_ = rng.uniform(1.15, 1.4)
        v0, v1 = (-1.1 if u < 13.3 else -5.4 + max(u - 19, 0) * 0.5), 5.2 - max(u - 18, 0) * 0.6
        wood.append(put(box((0, 0, 0), (step_ - 0.1, v1 - v0 + rng.uniform(-0.2, 0.5), 0.38), tint(OLD, rng, 0.15), (rng.uniform(-0.5, 0.5), 0, rng.uniform(-1, 1)), bevel=0, crook=0.06, seed=n + 200), spin(u + step_ / 2, (v0 + v1) / 2, LOOK - 0.19), yaw=turn)[0])
        u += step_
        n += 1
    for v0, v1 in ((-0.4, -0.2), (4.2, 3.2), (-4.4, -3.6)):
        wood.append(pole([(*spin(5.5 if v0 > -2 else 13, v0, LOOK - 0.85), 0.45), (*spin(21.6, v1, LOOK - 0.8), 0.36)], sides=4, seed=v0))
    for uu, v, d in ((20, -3.4, 4.6), (20, 2.8, 4.6), (12, 3.8, 5)):
        wood.append(pole([(*spin(uu - 6.5, v * 0.5, LOOK - 1 - d), 0.5), (*spin(uu, v, LOOK - 0.9), 0.34)], sides=4, seed=uu + v))
    edge_ = [spin(13.6, -5.2, LOOK), spin(18.6, -5.3, LOOK), spin(21.8, -3.9, LOOK), spin(22.0, 0.0, LOOK), spin(21.6, 2.9, LOOK), spin(17.5, 5.1, LOOK), spin(12, 5.2, LOOK), spin(7.2, 5.1, LOOK)]
    rail = rope_rail(edge_, rng, 3.5, 0.2)
    wood += [q for q in rail if q["mat"] == TIMBER]
    ropes += [q for q in rail if q["mat"] == FABRIC]
    for a, b in ((edge_[0], edge_[1]), (edge_[1], edge_[3]), (edge_[3], edge_[5]), (edge_[5], edge_[7])):
        boxes.append(slope(a + UP * 3.5, b + UP * 3.5, 0.4, 3.5, walk=False))
    boxes += [collider(spin(14, 2.1, LOOK - 0.5), (15.6, 6.4, 1), (0, turn, 0), True), collider(spin(17.5, -3.2, LOOK - 0.5), (8.4, 4.4, 1), (0, turn, 0), True)]
    # spotting scope of the researchers on a residents' post, seat, lamp
    p = spin(19.3, -1.2, LOOK)
    wood.append(pole([(*(p - UP * 0.3), 0.42), (*(p + UP * 2.0), 0.3), (*(p + UP * 3.5), 0.34)], sides=4, seed=5))
    scope = [lathe([(0, -1.5), (0.22, -1.5), (0.3, -0.85), (0.3, 0.9), (0.42, 1.0), (0.42, 1.7), (0, 1.5)], C["metal_dark"], 7, [C["soot"], C["soot"], C["metal"], C["metal"], C["paint"], C["paint"], C["soot"]])]
    put(scope, pitch=84)
    scope.append(box((0, 0.1, -0.35), (0.3, 0.5, 0.5), C["metal_dark"], bevel=0))
    extra += put(scope, p + UP * 4.15, yaw=turn + 75)
    wood += [pole([(*spin(9.0, 3.9, LOOK + 1.4), 0.6), (*spin(14.5, 3.9, LOOK + 1.45), 0.66)], sides=5, seed=6)] + [pole([(*spin(q, 3.9, LOOK - 0.1), 0.45), (*spin(q, 3.9, LOOK + 1.3), 0.5)], sides=4, seed=q) for q in (9.9, 13.5)]
    hook = spin(21.7, 2.6, LOOK)
    wood.append(pole([(*(hook - UP * 1), 0.3), (*(hook + UP * 4), 0.24), (*(hook + UP * 7.2 - at(turn, 0.8)), 0.17), (*(hook + UP * 7.6 - at(turn, 2.4)), 0.1)], sides=4, seed=8))
    extra += jar_lamp(hook + UP * 7.55 - at(turn, 2.2), rng, 1.2, 0.6)
    points |= {"lookout": anchor(spin(17, 0, LOOK), at(turn, 1)), "scope": anchor(p, at(turn, 1)), "lamp_lookout": anchor(hook + UP * 6 - at(turn, 2.2)), "way_end": anchor(run_b[-1] + UP * 0.1)}

    # --- foot: hollow with a store, young fungi, rope of the residents
    hollow = V((-1.2, -8.6, 0))
    extra += jar_lamp(hollow + V((0.4, 1.3, 8.0)), rng, 1.5, 1.6)
    for dx, dy, s in ((-1.7, -0.9, 1.15), (1.5, -1.3, 1.0)):
        wood += put([lathe([(0.6 * s, 0), (0.85 * s, 0.9 * s), (0.9 * s, 1.3 * s), (0.72 * s, 1.25 * s), (0, 0.8 * s)], OLD, 8, [C["bark_dark"], C["bark"], OLD, C["bark"], C["bark_dark"]])], hollow + V((dx, dy, 0.05 if dy < 0 else 0.5)))
    for i, (a, r, h, w, tones) in enumerate(((207, 20.5, 10.5, 4.6, UMBER), (214, 23.0, 6.2, 3.0, SLATE), (64, 22, 9.0, 4.2, UMBER))):
        extra += young(at(a, r), h, w, a, rng, tones, 50 + i, closed=0.25 if h < 7 else 0.0, gills=9, rows=3, under=1, sides=5)
    points |= {"hollow": anchor(hollow, (0, -1, 0)), "lamp_hollow": anchor(hollow + V((0.4, 1.3, 5.2))), "front": anchor((-1, -21, 0), (0, -1, 0)), "zip_ZB02": anchor((2, -24, 0), (0, -1, 0)), "path_end": anchor(at(-54, 29), at(-54, 1)), "top": anchor(caps["top"].point(0, 0))}
    # spore trap of the researchers: funnel and cable strapped to the stipe beside the hollow
    hit, normal = inward(at(-124, 20), 5.4)
    yaw = math.degrees(math.atan2(normal.y, normal.x)) + 90
    case = [box((0, -0.35, 0), (1.6, 0.9, 2.2), C["metal"], bevel=0.1, edge=True), box((0, -0.85, 0.5), (1.0, 0.1, 0.5), C["metal_dark"], bevel=0), lathe([(0.25, 1.1), (0.3, 1.9), (1.15, 2.9), (1.1, 2.9), (0.2, 1.95)], C["paint"], 9, [C["steel"], C["steel"], C["paint"], o.worn(C["paint"]), C["soot"]])]
    case += mat(GLOW, box((-0.3, -0.92, 0.5), (0.25, 0.05, 0.16), C["glow"], bevel=0))
    extra += put(case, hit - normal * 0.2, yaw=yaw)
    d = at(-124, 1)
    extra.append(o.tube([hit - UP * 1, hit - UP * 3 + d * 0.8, V((*(d * 14).xy, 0.5)), V((*(d * 20).xy, 0.12)), V((*at(-131, 23).xy, 0.08)), V((*at(-133, 25).xy, -0.6))], 0.13, C["rubber"], 3, 1))
    points["spore_trap"] = anchor(hit, at(-124, 1))

    # --- solid: stem, feet, arm, dead stipe, brackets one can land on
    for z0, z1, w in ((-1, 12, 15.5), (12, 34, 12.8), (34, 69, 11.2)):
        boxes += [collider((0, 0, (z0 + z1) / 2), (w if z0 > 0 else w - 3, w if z0 > 0 else w - 5, z1 - z0), (0, t, 0)) for t in (0, 45)]
    boxes.append(slope(at(46, 7.5, 27), at(*DEAD_TOP), 4.4, 4.4, walk=False))
    boxes.append(slope((-6, 0, 30), (-22, 0, 36), 4.4, 4.4, walk=False))
    for name, size in (("front_low", (15, 15)), ("front_mid", (19, 18)), ("north", (26, 26))):
        cap = caps[name]
        boxes.append(slope(cap.point(0.1, 0), cap.point(0.92, 0), size[1] * 0.8, 1.2))
    top = caps["top"]
    boxes += [slope(top.point(0.8, math.radians(a + 180)), top.point(0.8, math.radians(a)), 32, 3) for a in (155,)]
    for ob in flat(wood):
        ob["mat"] = TIMBER
    if "--check" in sys.argv:
        giant_check((run_a, run_b), caps, tree)
    ANCHORS["mycel_giant"] = {"anchors": points, "colliders": boxes, "note": "Yaw 0 on the summit: the deck looks east and slide_start lies exactly on the first point of SL-01; way_start opens to the arrival of the path, zip_ZB02 is free. Needs flat ground at its foot level up to radius 25; the path arrives at path_end."}
    return mat(TIMBER, wood) + mat(FABRIC, ropes) + flat(extra)


def head_room(pieces):
    """Free height over the floor of the finished meshes, torn veils, planks and lamps included."""
    worst = {}
    trees = {m: k._tree_of(ob) for m, ob in pieces.items()}
    spots = [(f"way{w}", a.lerp(b, t), s) for w, way in enumerate(giant_way()) for a, b in zip(way, way[1:]) for t in (0, 0.2, 0.4, 0.6, 0.8) for s in (-2.4, -1.2, 0, 1.2, 1.9)]
    spots += [("deck", V((-x, y, DECK)), 0) for x in range(10, 51, 3) for y in (-2.5, 0, 2.5)] + [("look", at(-6, u) + at(84, v) + UP * LOOK, 0) for u in range(8, 21, 2) for v in (0, 2, 4)]
    for what, p, s in spots:
        q = p + V((p.x, p.y, 0)).normalized() * s
        for m, tree in trees.items():
            hit = tree.ray_cast(q + UP * 1.6, UP, 30)
            if hit[0] is not None and 1.7 < hit[3] < 6.5:
                print('BLOCKED', what, m, round(hit[3] + 1.1, 1), [round(c, 1) for c in q], 'side', s)
            if hit[0] is not None and hit[3] > 1.7 and hit[3] + 1.1 < worst.get(what, (99,))[0]:
                worst[what] = (round(hit[3] + 1.1, 1), m, [round(c, 1) for c in q])
    print("TOTAL head room", worst)


def giant_check(runs, caps, tree):
    """Head room over the way, the deck and the lookout."""
    from mathutils.bvhtree import BVHTree
    solids = {"stem": tree}
    for name, cap in caps.items():
        ob = cap.build()
        solids[name] = k._tree_of(ob)
        bpy.data.objects.remove(ob)
    spots = [(f"way {w} {i}", a.lerp(b, t)) for w, way in enumerate(runs) for i, (a, b) in enumerate(zip(way, way[1:])) for t in (0.0, 0.33, 0.67)]
    spots += [("deck", V((-x, y, DECK))) for x in (12, 20, 30, 40, 50) for y in (-3, 0, 3)] + [("look", at(-6, u) + at(84, v) + UP * LOOK) for u in (10, 15, 20) for v in (0, 3)]
    for what, p in spots:
        out = V((p.x, p.y, 0)).normalized()
        for s in ((-2.6, 0, 2.6) if what.startswith("way") else (0,)):
            for name, solid in solids.items():
                hit = solid.ray_cast(p + out * s + UP * 0.6, UP, 7.2)
                if hit[0] is not None:
                    print("BLOCKED", what, [round(v, 1) for v in p], "side", s, name, round(hit[3], 1))


def mycel_giant_far():
    """Silhouette piece: bent stem, arm, every cap as a tilted plate with its tears, ribs of the dead half."""
    parts = []
    def way(pts, sides=5, dead=None):
        ob = f.limb(pts, sides=sides, steps=1, lobes=2, depth=0.06)
        return mat("far", fibrous(ob, 4, light=mix(FLESH, FURROW, 0.25), dark=mix(FURROW, FLESH, 0.15), dead=dead, moss_top=14))[0]
    parts.append(way([(0, 0, -2, 13.5), (0, 0, 5, 9.8), (0.6, 0.5, 14, 8.2), (0.6, 0.5, 26, 7.5), (0.5, 0, 44, 6.6), (1.5, 1, 66, 5.4), (2, 1, 74, 2.5)], 10))
    parts.append(way([(-1, 1, 62, 3.5), (-6, 3, 72, 2.6), (-8, 3, 81, 2)]))
    parts.append(way(giant_line([(42, 4, 16, 3.5), (45, 7, 27, 3.0), (50, 16, 41, 2.5), (52, 23, 54, 2.0), (54, 23.5, 60, 0.2)]), 6, lambda p: 1.0))
    parts.append(way([(-2, 0, 23, 2.3), (-13, 0, 31, 2.5), (-28, 0, 34, 2.5), (-36, 0, 37, 3.5)], 6))
    # wooden things as strips: the way, the deck with its rail and gate, the lookout
    runs = giant_way()
    for a, b in [q for run in runs for q in zip(run, run[1:])]:
        side = (b - a).cross(UP).normalized() * 3.2
        parts.append(beam(a + UP * 0.1, b + UP * 0.1, 5.8, mix(OLD, C["bark"], 0.5), depth=0.5, bevel=0))
        out = side if side.dot((a + b) / 2) > 0 else -side
        parts.append(beam(a + out + UP * 2.6, b + out + UP * 2.6, 0.25, C["bark"], depth=1.2, bevel=0))
    parts.append(beam((-8, 0, DECK - 0.4), (-31, 0, DECK - 0.4), 6.6, OLD, depth=0.9, bevel=0))
    parts.append(beam((-31, 0, DECK - 0.4), (-51.6, 0, DECK - 0.4), 15.5, OLD, depth=0.9, bevel=0))
    for s in (-1, 1):
        for a, b in (((-16, s * 3.2), (-30.5, s * 6.5)), ((-30.5, s * 6.5), (-43, s * 9.5)), ((-43, s * 9.5), (-51.6, s * 4))):
            parts.append(beam((*a, DECK + 3.1), (*b, DECK + 3.1), 0.2, C["bark"], depth=0.35, bevel=0))
        parts.append(beam((-51.7, s * 3.4, DECK), (-51.6, s * 3.2, DECK + 7.2), 0.6, C["bark"], bevel=0))
    parts.append(beam((-51.6, -4.4, DECK + 7), (-51.6, 4.4, DECK + 7), 0.7, C["bark"], bevel=0))
    parts.append(beam(at(-6, 7) + UP * (LOOK - 0.3), at(-6, 21.5) + UP * (LOOK - 0.3), 9, OLD, depth=0.7, bevel=0))
    for a in (-112, -168, 138, 84, 34, -20):
        p = [V((*at(a - 9, 9.5).xy, -1)), V((*at(a + 9, 9.5).xy, -1)), V((*at(a, 8.5).xy, 7)), V((*at(a + 6, 25).xy, -1))]
        parts.append(make(p, [(0, 1, 2), (1, 3, 2), (3, 0, 2), (0, 3, 1)], FURROW))
    for name, cap in giant_caps().items():
        n = {"top": 26, "crown": 16}.get(name, 12)
        if cap.sector:
            angles = [cap.sector * (-0.94 + 1.88 * i / n) for i in range(n + 1)]
        else:
            angles = [i / n * TAU for i in range(n)]
        for a, w, d in cap.tears:
            if d > 0.2:
                j = min(range(len(angles)), key=lambda i: abs((angles[i] - a + math.pi) % TAU - math.pi))
                angles[j] = a
        rim = [cap.point(1, a) for a in angles]
        mid = [cap.point(0.5, a) for a in angles]
        crest, low = cap.point(0, 0), cap.point(cap.inner, 0, 1) - UP * cap.depth * 1.5
        if name in ("top", "crown"):  # the torn veil makes the margin look deeper
            rim = [q - UP * cap.reach * (0.03 + 0.05 * (i % 3 == 0)) for i, q in enumerate(rim)]
        c0, c1 = mix(cap.tones[1], DEAD, cap.dead * 0.7), mix(cap.tones[2], DEAD, cap.dead * 0.7)
        m, big = len(rim), name == "top"
        loop = range(m) if not cap.sector else range(m - 1)
        verts = [crest, low] + rim + (mid if big else [])
        colors = [c0, mix(GILL_DEEP, GILL, 0.2)] + [c1] * m + ([c0] * m if big else [])
        faces = []
        for j in loop:
            b = (j + 1) % m
            faces += ([(0, 2 + m + j, 2 + m + b), (2 + m + j, 2 + j, 2 + b, 2 + m + b)] if big else [(0, 2 + j, 2 + b)]) + [(1, 2 + b, 2 + j)]
        if cap.sector:
            faces += [(0, 1, 2), (0, 2 + m - 1, 1)]
        parts.append(make(verts, faces, c0, colors))
    a, r, z = DEAD_TOP
    bones, _ = ribs(tilted(at(a, r - 0.6, z - 3.5), 14, 62, 0), 19, 16, -98, 132, 0.12, random.Random(3), dome=0.2, inner=0.08, whole=0.6, steps=2)
    parts += bones
    return {"far": qv.far_mesh(parts, 5)}


# ---------------------------------------------------------------- catch spot "Mushroom Ring": five fungi of different age

# What it is: a ring that has grown outwards for a hundred years. One old parasol, an ink cap that melts into drops, a split funnel, one
# that broke last autumn and the young ones that come up beside it. Everything one mesh ("flesh") and the lit gills as the second ("glow").
BONE = rgb(198, 182, 150)
OCHRE = (rgb(92, 66, 44), rgb(150, 110, 68), rgb(196, 160, 108))
MOUSE = (rgb(66, 60, 58), rgb(112, 100, 88), rgb(172, 156, 128))
RUSTY = (rgb(112, 70, 42), rgb(168, 112, 62), rgb(206, 166, 108))
PALE = rgb(204, 184, 146)


def twig(points, color, tip=None, turn=0.0):
    """Three-sided stick that ends in a point, open at its buried start: 6 triangles a piece, 3 for the end."""
    pts = [(V(p[:3]), p[3]) for p in points]
    verts, colors, faces = [], [], []
    for i, (p, r) in enumerate(pts[:-1]):
        d = (pts[i + 1][0] - pts[max(i - 1, 0)][0]).normalized()
        u = d.cross(UP)
        u = u.normalized() if u.length > 0.1 else V((1, 0, 0))
        w = u.cross(d)
        for j in range(3):
            a = turn + j / 3 * TAU
            verts.append(p + u * math.cos(a) * r + w * math.sin(a) * r)
            colors.append(mix(mix(color, tip or color, i / max(len(pts) - 2, 1)), (0.08, 0.07, 0.07), 0.22 * (j == 1)))
    verts.append(pts[-1][0])
    colors.append(tip or color)
    n = len(pts) - 1
    for i in range(n - 1):
        faces += [(3 * i + j, 3 * i + (j + 1) % 3, 3 * i + 3 + (j + 1) % 3, 3 * i + 3 + j) for j in range(3)]
    faces += [(3 * n - 3 + j, 3 * n - 3 + (j + 1) % 3, 3 * n) for j in range(3)]
    middle = sum(verts, V()) / len(verts)
    a, b, c = (verts[i] for i in faces[0][:3])
    if (b - a).cross(c - a).dot((a + b) / 2 - pts[0][0]) < 0:
        faces = [q[::-1] for q in faces]
    return shell("Twig", verts, faces, colors)


def stipe(points, sides, steps, seed, moss=0.55, moss_top=0.9, depth=0.16, light=BONE, lobes=3):
    return mat(CAP, fibrous(f.limb(points, sides=sides, steps=steps, lobes=lobes, depth=depth, twist=0.25, seed=seed), seed, light=light, dark=rgb(104, 86, 66), moss=moss, moss_top=moss_top, stretch=0.4))


def lit_gills(cap, count, a0=0, a1=360, t0=0.3, t1=0.96, width=0.011):
    """Two triangles a gill: kites on the lower edge."""
    ridges = [j for j in range(1, len(cap.angles), 4) if (math.degrees(cap.angles[j]) - a0) % 360 <= a1 - a0]
    verts, faces, colors = [], [], []
    for j in ridges[:: max(1, len(ridges) // count)][:count]:
        a, q = cap.angles[j], len(verts)
        d = V((-math.sin(a), math.cos(a), 0))
        e = t1 - cap.rng.uniform(0, 0.1)
        p = [cap.under_point(t, j) - UP * 0.025 for t in (t0, 0.72, e)]
        w = width * cap.reach
        verts += [cap.m @ x for x in (p[0], p[1] - d * w, p[2], p[1] + d * w)]
        faces += [(q, q + 1, q + 2), (q, q + 2, q + 3)]
        colors += [mix(C["glow"], C["teal"], 0.6), C["glow"], mix(C["glow"], C["teal"], 0.15), C["glow"]]
    want = cap.m.to_3x3() @ -UP
    return mat(GLOW, [make(verts, faces, C["glow"], colors, face_out=want)])


def fleshy(parts, reach=1.6, shade=0.5):
    out = shaded(parts, reach=reach, shade=shade, ground=0.04, smooth=48)
    return {{"cap": "flesh"}.get(name, name): ob for name, ob in out.items()}


def spot_solid(name, boxes):
    ANCHORS[name] = {"anchors": {"front": anchor((0, -3, 0), (0, -1, 0))}, "colliders": boxes, "note": "Part of the ring, see ring_places() and final/places.json."}


def ring_parasol():
    """9 high: old parasol with a shaggy cap, torn ring on the stipe, cap tilted to the light."""
    top = V((0.75, -0.35, 7.5))
    cap = Cap(tilted(top, 11, -35, 0), 4.3, 3.9, gills=20, dome=0.27, umbo=0.1, drop=0.17, flesh=0.1, depth=0.1, inner=0.13, wave=0.05, tears=((250, 11, 0.34), (70, 8, 0.2), (150, 12, 0.42)), rows=4, under=2, tones=OCHRE, seed=3, green=-0.05, gill=PALE)
    parts = stipe([(0, 0, -0.5, 0.85), (0.02, 0, 0.5, 0.78), (-0.12, 0.05, 1.5, 0.42), (-0.05, 0.1, 4.2, 0.36), (0.5, -0.2, 6.7, 0.36), (0.78, -0.36, 7.9, 0.55)], 8, 1, 3)
    parts += [cap.build(), cap.scales(22, 0.95, first=0.2), skirt((0.22, -0.02, 5.6), (0.18, -0.08, 1), 0.42, 0.95, 4, color=PALE, cols=9, flare=1.5)]
    spot_solid("ring_parasol", [qt.trunk_box((0, 0, 0), (0.3, -0.1, 6.9), 1.1)])
    return fleshy(parts + lit_gills(cap, 10))


def ring_inkcap():
    """6.5 high: tall bell that melts from the edge, black drops, second one still closed."""
    parts, drops = [], []
    for (x, y, h, reach, lean, seed, n) in ((0, 0, 4.9, 2.15, 200, 6, 15), (1.75, 0.7, 2.4, 0.85, 20, 9, 6)):
        d = at(lean, 1)
        top = V((x, y, h)) + d * h * 0.1
        cap = Cap(tilted(top, 8, lean, 0), reach, gills=n, dome=0.7, umbo=0.07, drop=0.62 if n > 8 else 1.25, flesh=0.1, depth=0.1, inner=0.2, wave=0.08, curl=0.16 if n > 8 else 0, tears=((120, 15, 0.3), (290, 12, 0.24)) if n > 8 else (), rows=4 if n > 8 else 3, under=2, tones=(rgb(178, 158, 122), rgb(150, 132, 108), rgb(58, 52, 54)), seed=seed, green=-0.25, gill=rgb(96, 84, 78))
        parts += stipe([(x, y, -0.4, 0.3 + 0.03 * h), (x, y, 0.35, 0.3 + 0.025 * h), (*(V((x, y, h * 0.5)) + d * h * 0.02), 0.2 + 0.015 * h), (*top, 0.2 + 0.015 * h)], 6, 1, seed, moss=0.3)
        cap_ob = cap.build()
        ink = rgb(44, 40, 44)
        rim = [cap.m @ cap.local(1, a, j, down) for j, a in enumerate(cap.angles) for down in (0, cap.body(1))]
        recolor(cap_ob, lambda p, c: mix(c, ink, 0.8 if any((p - r).length < 0.02 for r in rim) else 0.0))  # the edge turns to ink
        parts.append(cap_ob)
        parts.append(cap.scales(14 if n > 8 else 4, 0.55 if n > 8 else 0.34, first=0.3))
        if n > 8:
            for a in (15, 62, 100, 168, 215, 262, 318):  # ink
                l = cap.rng.uniform(0.35, 1.0)
                j = min(range(0, len(cap.angles), 2), key=lambda j: abs(math.degrees(cap.angles[j]) % 360 - a))
                p = cap.m @ cap.local(0.99, cap.angles[j], j, cap.body(1) * 0.6)  # out of a corner of the edge itself: a thread that swells to a drop
                drop = lathe([(0, -l), (0.1, -l + 0.16), (0.04, -l * 0.45), (0.05, 0.0)], ink, 4, [mix(ink, PALE, 0.25), mix(ink, PALE, 0.1), ink, ink])
                drop.data.transform(Matrix.Translation(p))
                drops.append(drop)
            glow = lit_gills(cap, 9, t0=0.45, width=0.02)
    spot_solid("ring_inkcap", [qt.trunk_box((0, 0, 0), (0, 0, 4.4), 1.0), qt.trunk_box((1.75, 0.7, 0), (1.75, 0.7, 2.2), 0.8)])
    return fleshy(parts + mat(CAP, drops) + glow)


def ring_funnel():
    """5 high: split funnel with a rolled lip, its gills run down the stipe; a small one leans on it."""
    parts, glow = [], []
    for x, y, h, reach, lean, seed, n in ((0, 0, 4.6, 2.9, 165, 2, 20), (1.9, -0.9, 2.1, 1.15, -30, 7, 10)):
        d = at(lean, 1) * 0.16
        rng = random.Random(seed)
        rows = [(0.0, 0.17), (0.28, 0.15), (0.55, 0.24), (0.78, 0.5), (0.91, 0.83), (0.915, 1.0), (0.93, 1.09)]  # height, radius: outside up to the rolled lip, its underside stays below the top skin
        inside = [(1.0, 0.94), (0.93, 0.66), (0.72, 0.3), (0.5, 0.06)]
        verts, colors, faces = [], [], []
        split = 6 if n > 10 else 99
        for i, (z, r) in enumerate(rows + inside):
            for j in range(n):
                a = j / n * TAU
                lobe = 1 + (0.1 * math.sin(3 * a + seed) + 0.07 * math.sin(5 * a)) * r
                rise = (0.07 * math.sin(2 * a + seed) + 0.04 * math.sin(5 * a + 1)) * r
                outer = i < len(rows)
                rib = (0.055 if j % 2 else -0.045) * (1 if outer and 0 < i < len(rows) - 1 else 0)
                cut_ = (0.3 if j == split else 0.1 if abs(j - split) == 1 else 0) * max(r - 0.35, 0)
                rr = (r * lobe - 0.5 * cut_ + rib * (0.5 + r)) * reach if r > 0.2 or not outer else (r + rib * 0.3) * reach
                p = V((x, y, 0)) + d * h * z + V((math.cos(a) * rr, math.sin(a) * rr, h * (z + rise - cut_ * 0.9)))
                if i == 0:
                    p.z = -0.4
                verts.append(p)
                c = mix(mix(RUSTY[1], PALE, 0.5 if j % 2 else 0.0), RUSTY[0], 0.35 * (j % 2 == 0)) if outer else f.ramp((PALE, RUSTY[1], RUSTY[0], rgb(60, 42, 34)), (i - len(rows)) / 3)
                if i in (5, 6):
                    c = mix(PALE, RUSTY[2], 0.3 + rng.uniform(-0.15, 0.15))
                if i < 2:
                    c = mix(BONE, C["earth"], 0.5 if i == 0 else 0.12 + 0.2 * (j % 2 == 0))
                colors.append(c)
        m = len(rows + inside)
        for i in range(m - 1):
            for j in range(n):
                b = (j + 1) % n
                quad = (i * n + j, i * n + b, (i + 1) * n + b, (i + 1) * n + j)
                faces.append(quad)
        ob = make(verts, faces + [tuple(range((m - 1) * n, m * n)), tuple(range(n))[::-1]], RUSTY[1], colors)
        parts.append(mat(CAP, ob)[0])
        if n > 10:  # light runs down the outer ribs
            gv, gf, gc = [], [], []
            for j in (1, 3, 9, 11, 13, 15, 17, 19):
                a, q = j / n * TAU, len(gv)
                side = V((-math.sin(a), math.cos(a), 0)) * 0.035
                out = V((math.cos(a), math.sin(a), -0.5)).normalized() * 0.03
                p = [verts[i * n + j] + out for i in (2, 3, 4)]
                gv += [p[0], p[1] - side, p[1] + side, p[2]]
                gf += [(q, q + 1, q + 3, q + 2)]
                gc += [mix(C["glow"], C["teal"], 0.6), C["glow"], C["glow"], mix(C["glow"], C["teal"], 0.2)]
            bm = bmesh.new()
            made = [bm.verts.new(v) for v in gv]
            for face_ in gf:
                fc = bm.faces.new([made[i] for i in face_])
                fc.normal_update()
                mid = fc.calc_center_median() - V((x, y, 0)) - d * h * 0.8
                if fc.normal.dot(V((mid.x, mid.y, 0))) < 0:
                    fc.normal_flip()
            glow = mat(GLOW, [paint(k._object("Glow", bm, C["glow"]), gc)])
    spot_solid("ring_funnel", [qt.trunk_box((0, 0, 0), (-0.4, 0.1, 3.0), 1.5), qt.trunk_box((1.9, -0.9, 0), (1.9, -0.9, 1.6), 0.7)])
    return fleshy(parts + glow)


def ring_fallen():
    """Broke last autumn: stump with splinters, stipe on the ground, the cap on its edge with the gills open, half of it eaten away."""
    rng = random.Random(8)
    place = Matrix.Translation((2.9, -0.5, 1.75)) @ Matrix.Rotation(math.radians(66), 4, V((-0.25, 1, 0)).normalized()) @ Matrix.Rotation(math.radians(20), 4, "Z")
    cap = Cap(place, 3.1, 2.9, gills=18, dome=0.2, umbo=0.06, drop=0.1, flesh=0.1, depth=0.11, inner=0.14, wave=0.07, tears=((196, 22, 0.62), (232, 10, 0.3), (120, 12, 0.3)), rows=3, under=2, tones=MOUSE, seed=12, green=0.2, gill=PALE, dead=0.25)
    parts = [cap.build()]
    parts += stipe([(-2.6, 0.9, -0.4, 0.95), (-2.6, 0.9, 0.5, 0.72), (-2.5, 0.85, 1.5, 0.5), (-2.35, 0.8, 2.0, 0.42)], 8, 1, 5, moss=0.75)
    for i in range(4):  # splinters
        p = V((-2.35, 0.8, 1.85)) + at(i * 90 + 10, 0.27)
        parts.append(mat(CAP, twig([(*(p - UP * 0.3), 0.2), (*(p + UP * rng.uniform(0.35, 1.0) + at(i * 72, 0.1)), 0)], mix(BONE, FURROW, 0.25)))[0])
    parts += stipe([(-1.72, 0.05, 0.27, 0.36), (-1.1, 0.0, 0.3, 0.41), (0.2, -0.25, 0.42, 0.42), (1.7, -0.45, 1.05, 0.42), (2.6, -0.5, 1.6, 0.5)], 7, 1, 6, moss=0.7, moss_top=2)
    for i in range(3):  # its torn fibres lie where it came down, at the foot of the stump
        a = math.radians(i * 120 + 50)
        p = V((-1.6, 0.05 + 0.2 * math.cos(a), 0.3 + 0.2 * math.sin(a)))
        parts.append(mat(CAP, twig([(*p, 0.17), (*(p + V((-0.62 - 0.14 * i, 0.06 * math.cos(a), -0.04))), 0)], mix(BONE, FURROW, 0.25)))[0])
    for a, r, h in ((-1.0, -0.9, 0.9), (0.3, 0.75, 0.7)):  # new ones feed on it
        d = V((a, r, 0))
        parts += small_bonnet(d, h, 0.42 * h ** 0.6, rng, RUSTY)
    parts += lit_gills(cap, 9, width=0.014)
    spot_solid("ring_fallen", [qt.trunk_box((0.2, -2.1, 0), (0.2, -2.1, 1.9), 1.2), collider((0.6, 3.0, 1.7), (4.6, 1.3, 3.4))])
    return fleshy(put(parts, (-0.3, 0.3, 0), yaw=72))  # the open gills look to the front


def small_bonnet(p, high, reach, rng, tones, sides=7):
    """Young one: cone with a wavy edge and a dark hollow below, bent stipe. About 40 triangles."""
    lean = at(rng.uniform(0, 360), high * rng.uniform(0.06, 0.2))
    top = V(p) + UP * high + lean
    turn = tilted(top, rng.uniform(4, 16), rng.uniform(0, 360), rng.uniform(0, 90))
    verts, colors = [], []
    for z, r, c in ((0.55, 0.12, tones[0]), (0.25, 0.62, tones[1]), (-0.28, 1.0, tones[2])):
        for j in range(sides):
            a = j / sides * TAU
            w = 1 + 0.08 * math.sin(3 * a + high * 9)
            verts.append(turn @ V((math.cos(a) * r * reach * w, math.sin(a) * r * reach * w, (z + (0.08 * math.sin(2 * a) if r == 1 else 0)) * reach)))
            colors.append(c)
    verts += [turn @ V((0, 0, 0.72 * reach)), turn @ V((0, 0, 0.1 * reach))]
    colors += [tones[0], GILL_DEEP]
    n = sides
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)] + [(3 * n, j, (j + 1) % n) for j in range(n)] + [(3 * n + 1, 2 * n + (j + 1) % n, 2 * n + j) for j in range(n)]
    cap = make(verts, faces, tones[1], colors)
    stem = k.tube([(*(V(p) - UP * 0.25), 0.2 * reach + 0.05), (*(V(p) + UP * high * 0.5 + lean * 0.3), 0.15 * reach + 0.03), (*(top + UP * 0.1 * reach), 0.15 * reach + 0.03)], BONE, sides=4, steps=1)
    return mat(CAP, [cap, stem])


def ring_young():
    """Knee-high group, 0.6 to 2.4 high, all from one foot; two are still closed."""
    rng = random.Random(15)
    parts, glow = [], []
    for i, (x, y, h, r) in enumerate(((0, 0, 2.3, 0.85), (0.75, -0.55, 1.75, 0.7), (-0.8, -0.35, 1.5, 0.66), (-0.25, 0.8, 1.9, 0.6), (1.15, 0.45, 1.2, 0.5), (-1.35, 0.5, 0.95, 0.4), (0.25, -1.25, 0.95, 0.42), (1.75, -0.4, 0.7, 0.28), (-0.75, -1.25, 0.6, 0.24))):
        made = small_bonnet((x, y, 0), h, r, rng, OCHRE if i % 3 else RUSTY, 8 if i < 4 else 6)
        parts += made
        if i < 5:  # light below the edge
            cap = made[0]
            n = 8 if i < 4 else 6
            rim = [cap.data.vertices[2 * n + j].co.copy() for j in range(n)]
            eye = cap.data.vertices[3 * n + 1].co.copy()
            verts, faces = [], []
            for j in range(0, n, 2):
                q = len(verts)
                d = (rim[(j + 1) % n] - rim[j]).normalized() * 0.04
                verts += [eye.lerp(rim[j], 0.35) - UP * 0.03, rim[j].lerp(eye, 0.07) - UP * 0.03 - d, rim[j].lerp(eye, 0.07) - UP * 0.03 + d]
                faces.append((q, q + 1, q + 2))
            glow.append(make(verts, faces, C["glow"], face_out=-UP))
    for i in range(7):  # threads of the mycelium
        a = i * 51 + 8
        parts.append(mat(CAP, twig([(*at(a, 0.3, 0.12), 0.13), (*at(a + 8, 1.3, 0.05), 0.09), (*at(a - 5, rng.uniform(1.9, 2.5), -0.1), 0)], mix(BONE, C["earth"], 0.35)))[0])
    spot_solid("ring_young", [])
    return fleshy(parts + mat(GLOW, glow), reach=0.9)


# where they stand: model, angle (Roblox, from +x to +z), distance, turn away from "looks inwards", scale.
# Free: the way in from the sign (150) and the bouncer BM-02 (-63)
RING = (("ring_parasol", 19, 13.4, 20, 1.0), ("ring_young", 38, 14.4, 40, 1.25), ("ring_inkcap", 58, 14.0, 130, 1.05), ("ring_fallen", 78, 12.3, -8, 1.15), ("ring_young", 98, 12.2, 190, 1.0),
        ("ring_parasol", 112, 13.0, 75, 0.74), ("ring_funnel", 128, 12.3, 20, 0.95), ("ring_young", 172, 12.4, 300, 1.3), ("ring_funnel", 187, 12.9, 160, 1.3), ("ring_inkcap", 204, 12.4, 10, 0.85),
        ("ring_parasol", 224, 13.2, -30, 0.95), ("ring_young", 240, 12.0, 100, 1.1), ("ring_fallen", 264, 12.8, 14, 0.95), ("ring_inkcap", 322, 12.8, 250, 1.15), ("ring_funnel", 339, 12.2, 80, 0.85), ("ring_young", 352, 12.7, 10, 1.45), ("ring_young", 4, 13.4, 220, 0.9))


def ring_places(x=-174, z=-76):
    """Roblox: model, x, z, yaw, scale."""
    return [(name, round(x + math.cos(math.radians(a)) * r, 1), round(z + math.sin(math.radians(a)) * r, 1), round((90 - a + turn) % 360), size) for name, a, r, turn, size in RING]


# ---------------------------------------------------------------- catch spot "Pinwheel Field": wind pump of the researchers

# What it is: a steel paddle wheel on a three-legged lattice mast; it measures the wind and charges the field station at its foot.
# Silhouette: a clear disc of paddles with sky in between, one paddle missing, a large tail fin behind it, thin legs that spread.
WHEEL_HUB = V((0, -1.25, 11.6))


def pinwheel_tower():
    rng = random.Random(33)
    dark, steel, bone = C["metal_dark"], C["steel"], qt.BONE
    parts, soft, rocks = [], [], []
    leg = lambda i, z: at(-90 + 120 * i + 60, 3.0 - 2.55 * z / 10.9, z)
    for i in range(3):
        a, b = leg(i, -0.3), leg(i, 10.9)
        parts.append(beam(a, b, 0.3, steel, bevel=0))
        foot = leg(i, 0)
        rocks.append(put(box((0, 0, 0), (1.5, 1.3, 0.8), tint(mix(C["rock"], C["rock_dark"], 0.4), rng, 0.1), bevel=0.14, crook=0.1, seed=i), (foot.x, foot.y, 0.05), yaw=40 * i)[0])
        parts.append(box((foot.x, foot.y, 0.5), (0.62, 0.62, 0.14), dark, bevel=0))
    levels = (1.1, 4.1, 6.7, 8.9, 10.7)
    for j, z in enumerate(levels):
        for i in range(3):
            p, q = leg(i, z), leg((i + 1) % 3, z)
            parts.append(rod(p, q, 0.09, dark, 4))
            if j + 1 < len(levels):
                up = leg((i + 1) % 3, levels[j + 1]), leg(i, levels[j + 1])
                parts.append(rod(p, up[0], 0.055, steel, 3))
                if (i + j) % 3:
                    parts.append(rod(q, up[1], 0.055, steel, 3))
    for s in range(9):  # rungs on the left front leg
        z = 1.4 + s * 0.95
        p = leg(2, z)
        parts.append(rod(p + V((-0.5, 0.1, 0)), p + V((0.5, -0.1, 0)), 0.06, C["paint"] if s in (0, 8) else dark, 4))
    # shaft in the middle, turntable, gear head
    parts += [rod((0, 0, 2.2), (0, 0, 10.8), 0.09, steel, 5), put(lathe([(0.55, 10.7), (0.75, 10.8), (0.75, 11.0), (0.42, 11.05), (0.42, 11.2)], dark, 10), (0, 0, 0))[0]]
    parts += [box((0, 0.05, 11.65), (1.05, 1.9, 1.0), bone, bevel=0.14, edge=True), box((0, 0.1, 12.2), (0.8, 1.5, 0.16), C["paint"], bevel=0.04), rod(WHEEL_HUB + V((0, 0.5, 0)), WHEEL_HUB + V((0, 0.1, 0)), 0.26, steel, 8)]
    # tail: two booms, fin of three sheets, one patched, strip of cloth at the end
    for z in (-0.25, 0.25):
        parts.append(rod((0, 0.9, 11.65 + z), (0, 5.2, 11.85 + 3.0 * z), 0.075, dark, 4))
    for (y0, y1, h0, h1, c) in ((3.4, 4.5, 0.55, 1.0, bone), (4.5, 5.6, 1.0, 1.35, C["paint"]), (5.6, 6.7, 1.35, 1.1, bone)):
        out = [(0, y0 + 0.02, 11.85 - h0), (0, y1 - 0.02, 11.85 - h1), (0, y1 - 0.02, 11.9 + h1), (0, y0 + 0.02, 11.9 + h0)]
        for s in (-1, 1):
            parts.append(o.panel([(x + s * 0.01, y, z) for x, y, z in out], tint(c, rng, 0.05), 0.05, 0, 0.02, 0.12, out=(s, 0, 0)))
    parts.append(rod((0, 6.6, 12.9), (0, 7.0, 13.7), 0.04, steel, 3))
    soft.append(rag(V((0, 7.0, 13.65)), (0, 1, 0), 1.6, 0.7, rng, C["paint"], 3, (0.1, 0.55, 0.35)))
    # station at the foot: recorder with two dials, battery, cable from the shaft, folded stool
    parts += [beam((-0.75, -0.95, 0), (-0.75, -0.95, 2.9), 0.16, dark, bevel=0), beam((0.75, -0.95, 0), (0.75, -0.95, 2.9), 0.16, dark, bevel=0), box((0, -1.1, 3.0), (2.1, 0.75, 1.5), bone, bevel=0.1, edge=True), box((0, -1.2, 3.84), (2.35, 1.15, 0.14), C["paint"], (8, 0, 0), bevel=0)]
    x = 0.52
    parts += [rod((x, -1.46, 3.2), (x, -1.56, 3.2), 0.4, dark, 10), make([(x + math.cos(q / 10 * TAU) * 0.32, -1.57, 3.2 + math.sin(q / 10 * TAU) * 0.32) for q in range(10)], [tuple(range(10))], mix(bone, (1, 1, 1), 0.3), face_out=(0, -1, 0)), beam((x, -1.585, 3.12), (x + 0.16, -1.585, 3.42), 0.045, C["paint"], depth=0.02, bevel=0)]
    parts += [box((-0.42, -1.47, 2.95), (0.95, 0.08, 1.2), dark, bevel=0.03), *[box((-0.7 + 0.28 * q, -1.53, 2.62), (0.13, 0.08, 0.26), C["paint"] if q == 1 else steel, bevel=0) for q in range(3)], *[box((-0.3, -1.52, 2.95 + 0.14 * q), (0.5 - 0.1 * (q % 2), 0.03, 0.05), steel, bevel=0) for q in range(4)]]
    parts += mat(GLOW, box((-0.72, -1.52, 3.2), (0.14, 0.05, 0.5), C["glow"], bevel=0))
    parts += [box((0.1, 0.35, 0.55), (1.5, 0.9, 1.0), C["olive"], bevel=0.07, edge=True), o.tube([(0, 0, 2.3), (0.15, 0.05, 1.6), (0.3, 0.2, 1.05)], 0.07, C["rubber"], 4, 2), o.tube([(0.85, 0.35, 0.6), (1.7, 0.7, 0.1), (2.9, 2.0, 0.06), (3.6, 3.6, -0.15)], 0.08, C["rubber"], 4, 2)]
    dust(parts, 0, 1.6)
    ANCHORS["pinwheel_tower"] = {"anchors": {"rotor": anchor(WHEEL_HUB, (0, -1, 0)), "station": anchor((0, -2.6, 0), (0, -1, 0)), "screen": anchor((0, -1.6, 2.6), (0, -1, 0)), "cable_out": anchor((3.6, 3.6, 0))},
                                 "colliders": [collider((0, -0.9, 1.9), (2.4, 1.3, 3.8)), collider((0.1, 0.35, 0.55), (1.5, 0.9, 1.1))] + [qt.trunk_box(leg(i, 0), leg(i, 7), 0.5) for i in range(3)],
                                 "note": "pinwheel_tower_rotor turns round its own Z axis (Roblox) at the anchor rotor."}
    return shaded(mat(METAL, [q for q in parts if "mat" not in q]) + [q for q in parts if "mat" in q and q["mat"] == GLOW] + mat(FABRIC, soft) + mat(STONE, rocks), reach=1.2, shade=0.5, ground=0.03, smooth=35)


def pinwheel_tower_rotor():
    """Ten paddles on two hoops, radius 4.4, axle along Y, seen side to the front. One paddle is gone, one is sewn from sail cloth."""
    rng = random.Random(34)
    steel, bone = C["steel"], qt.BONE
    parts, soft = [], []
    turn = lambda a: V((math.cos(a), 0, math.sin(a)))
    for r, t in ((1.55, 0.07), (3.35, 0.08)):
        parts.append(k.tube([(*(turn(i / 20 * TAU) * r + V((0, 0.06, 0))), t) for i in range(21)], C["metal_dark"], sides=3, steps=1))
    for i in range(5):
        a = (i + 0.5) / 5 * TAU
        parts.append(rod(turn(a) * 0.3 + V((0, 0.02, 0)), turn(a) * 3.4 + V((0, 0.06, 0)), 0.075, steel, 4, 0.05))
        parts.append(rod(V((0, -0.85, 0)), turn(a) * 3.3, 0.03, steel, 3))
    for i in range(10):
        if i == 7:
            parts.append(rod(turn(7 / 10 * TAU) * 1.5, turn(7 / 10 * TAU) * 2.2 + V((0, -0.15, 0)), 0.06, C["rust"], 4))
            continue
        a = i / 10 * TAU
        u, v = turn(a), turn(a + math.pi / 2)
        rows = []
        bent = 0.35 if i == 3 else 0
        for p in range(3):
            r = 1.25 + 1.58 * p
            half, twist = 0.34 + 0.36 * p, math.radians(34 - 9 * p)
            rows.append([u * (r + 0.1 * (1 - abs(q)) * (p == 2)) + v * half * q * math.cos(twist) + V((0, half * q * math.sin(twist) - 0.16 * (1 - q * q) - bent * (p == 2), 0)) for q in (-1, 0, 1)])
        c = C["paint"] if i in (0, 5) else C["canvas"] if i == 2 else tint(bone, rng, 0.07)
        sheet = cloth(rows, 0.07, c, lambda t, s: mix(c, C["rust"], 0.55 * clamp(0.35 - t) + 0.16 * (rng.random() < 0.3)))
        (soft if i == 2 else parts).append(sheet)
    hub = put(lathe([(0.3, -0.3), (0.5, -0.22), (0.5, 0.22), (0.34, 0.5), (0.16, 0.85), (0, 0.95)], C["paint"], 9, [C["metal_dark"], steel, steel, C["paint"], o.worn(C["paint"]), C["paint"]]), pitch=90)
    parts += hub
    return shaded(mat(METAL, parts) + mat(FABRIC, soft), reach=0.9, shade=0.35, ground=0.0, smooth=35)


# ---------------------------------------------------------------- catch spot "Crown Nest": the nest of something large

NEST_R, NEST_IN = 7.6, 5.0  # middle of the wall, inner floor


def crown_nest():
    """Woven by an animal, not by people: thick sticks below, thin ones above, all laid slanting over each other, lined with grass and its
    own feathers. The side to the front is trodden down. Three shells are hatched, one egg never was."""
    rng = random.Random(71)
    sticks, lining = [], f.Skin(72)

    def wall(a):
        """Height of the rim: low where the animal (and the player) gets in at -90."""
        gap = abs((a + 90 + 180) % 360 - 180)
        return 0.85 + 2.3 * clamp((gap - 14) / 46) + 0.35 * math.sin(math.radians(a * 3))

    # dark core, so that nobody looks through
    cols, prof = 22, ((NEST_R + 1.0, -0.1), (NEST_R + 0.9, 0.45), (NEST_R + 0.1, 0.92), (NEST_R - 1.0, 0.7), (NEST_IN - 0.4, 0.2), (2.4, 0.08))
    verts, colors, faces = [], [], []
    for i, (r, t) in enumerate(prof):
        for j in range(cols):
            a = j / cols * 360
            z = t * wall(a) if i < 4 else t * 1.6
            verts.append(at(a, r + rng.uniform(-0.15, 0.15), z))
            colors.append(mix(mix(C["bark_dark"], C["earth"], 0.35), C["dry"] if "dry" in C else C["canvas"], (0.05 + 0.22 * ((i + j) % 2)) if i < 3 else 0.3 + rng.uniform(-0.16, 0.16)))
    for i in range(len(prof) - 1):
        for j in range(cols):
            b = (j + 1) % cols
            faces.append((i * cols + j, i * cols + b, (i + 1) * cols + b, (i + 1) * cols + j))
    faces.append(tuple(range((len(prof) - 1) * cols, len(prof) * cols)))
    first, own = len(verts), random.Random(5)  # the sole: pressed flat, older and darker than the rest, hollow in the middle; the nest lies open on a fork, one sees it from below
    for i, (r, z) in enumerate(((NEST_IN + 0.9, -0.06), (2.6, 0.0))):
        for j in range(cols):
            a = j / cols * 360
            verts.append(at(a, r + own.uniform(-0.3, 0.3), z + own.uniform(-0.04, 0.04)))
            colors.append(mix(mix(C["bark_dark"], C["earth"], 0.35), C["canvas"], 0.04 + 0.16 * ((i + j) % 2)))
    for i, k_ in ((0, first), (first, first + cols)):
        for j in range(cols):
            b = (j + 1) % cols
            faces.append((k_ + j, k_ + b, i + b, i + j))
    faces.append(tuple(range(first + 2 * cols - 1, first + cols - 1, -1)))
    sticks.append(shell("Core", verts, faces, colors))
    for i in range(9):  # bearers under the sole, laid first, across each other
        a, b = i * 137.5, i * 137.5 + own.uniform(120, 165)
        p, q = at(a, 8.2, -0.02), at(b, 8.2, -0.12)
        mid = p.lerp(q, 0.5)
        tone = mix(C["bark"], OLD, own.random() * 0.8)
        sticks.append(twig([(*p, 0.2), (mid.x + own.uniform(-0.6, 0.6), mid.y + own.uniform(-0.6, 0.6), -0.16, 0.19), (*q, 0.06)], tone, mix(tone, C["canvas"], 0.25), i))
    # sticks: each follows the ring for a while, climbs or dives through the wall, its end stands out
    tones = (mix(C["bark_dark"], C["bark"], 0.4), C["bark"], OLD, mix(C["canvas"], C["bark"], 0.25), mix(C["metal"], C["bark"], 0.4))
    for i in range(86):
        a = i * 137.5 % 360
        kind = "out" if i < 54 else "rim" if i < 71 else "in"
        level = i / 54 if kind == "out" else 1.0 if kind == "rim" else rng.uniform(0.35, 0.95)
        long = rng.uniform(24, 46) * (1.0 if kind != "rim" else 1.25)
        thick = {"out": 0.34 - 0.13 * level, "rim": 0.22, "in": 0.17}[kind] * rng.uniform(0.85, 1.25)
        side = 1 if rng.random() < 0.68 else -1
        climb, out = rng.uniform(-0.7, 1.0), rng.uniform(0.3, 1.7) * (1 if rng.random() < 0.85 else -0.4)
        pts = []
        for t in (-0.5, -0.15, 0.2, 0.5):
            b = a + side * long * t
            h = wall(b)
            if kind == "in":
                r, z, out_ = NEST_IN - 0.2 + 1.9 * level, 0.25 + 0.85 * level * h, 0.35 * abs(out)
            else:
                r, z, out_ = NEST_R + 1.0 - (1.0 * level if kind == "out" else 1.0 + 0.5 * math.sin(i)), h * (0.06 + 0.94 * level) + (0.14 if kind == "rim" else 0), out
            r += 0.2 * math.cos(t * 9 + i) + (out_ if t == 0.5 else 0)
            pts.append((*at(b, r, max(z + climb * t * (0.5 if kind == "in" else 1), 0.1)), thick * (0.8 if t < -0.4 else 1)))
        tone = tint(f.ramp(tones, clamp((level if kind == "out" else 0.75) + rng.uniform(-0.45, 0.35))), rng, 0.14)
        sticks.append(twig(pts, tone, mix(tone, C["canvas"], 0.3), i))
    for a in (48, 128, 205):  # forked branches, the animal carried them up
        foot, tip = at(a, NEST_R + 0.3, wall(a) * 0.6), at(a + 9, NEST_R + 1.9, wall(a) + 1.7)
        sticks += [twig([(*foot, 0.3), (*foot.lerp(tip, 0.55), 0.2), (*tip, 0)], C["bark"]), twig([(*foot.lerp(tip, 0.5), 0.16), (*(tip + at(a - 60, 1.2) - UP * 0.5), 0)], C["bark"])]
    # lining: long dry grass pressed in rounds, climbs the inner wall, hangs over the rim here and there
    dry = (mix(C["canvas"], C["bark"], 0.5), C["canvas"], mix(C["canvas"], (1, 0.95, 0.75), 0.35), mix(C["olive"], C["canvas"], 0.5))
    for i in range(100):
        a, r = i * 137.5 % 360, 0.6 + (NEST_R - 0.5) * math.sqrt((i + 0.5) / 100)
        climb = clamp((r - NEST_IN + 0.5) / (NEST_R - NEST_IN))
        d = at(a + 90 + rng.uniform(-38, 38), 1) + UP * rng.uniform(0.0, 0.16)
        lining.leaf(at(a, r, 0.24 + climb * 0.9 * wall(a) * 0.95), d, (UP - at(a, climb * 0.9)).normalized(), rng.uniform(2.0, 3.5), rng.uniform(0.3, 0.5), dry[0], rng.choice(dry[1:]), None, droop=-0.05 * climb + 0.05, soft=0)
    # feathers as long as a leg: vanes on both sides of the quill, notched, dark band and pale tip, most stand in the wall
    for a, r, z, way, up, long in ((-58, 3.9, 0.5, 15, 0.1, 4.2), (172, 3.6, 0.5, 75, 0.1, 3.8), (66, NEST_R - 0.3, 2.3, 60, 1.3, 5.2), (104, NEST_R, 2.5, 125, 1.7, 4.4), (186, NEST_R, 2.3, 200, 1.1, 4.8), (16, NEST_R, 2.1, -10, 1.3, 4.0)):
        feather(lining, at(a, r, z), at(way, 1) + UP * up, long, rng)
    grass = lining.object("Lining")
    # shells
    eggs = egg(at(112, 3.0, 0.25), 1.3, 0.5, (16, -10), rng) + egg(at(212, 3.0, 0.2), 1.3, 0.36, (-62, 25), rng) + egg(at(8, 3.1, 0.25), 1.25, 0.62, (74, 200), rng) + egg(at(70, 1.2, 0.15), 1.3, 1.0, (24, 70), rng)
    for i in range(7):  # splinters
        p = at(150 + 23 * i, rng.uniform(1.2, 3.6), 0.34)
        s = rng.uniform(0.25, 0.48)
        q = [p + at(rng.uniform(0, 60) + 120 * j, s) + UP * (0.16 * s if j else 0.5 * s) for j in range(3)]
        eggs.append(make(q, [(0, 1, 2)], SHELL if i % 2 else mix(SHELL, SPECK, 0.3), face_out=UP))
    ring_ = [collider(at(a, NEST_R, wall(a) * 0.45), (2.4, 4.4, wall(a) * 0.9), (0, a, 0)) for a in range(-45, 226, 30)]
    ANCHORS["crown_nest"] = {"anchors": {"entrance": anchor((0, -9, 0), (0, -1, 0)), "middle": anchor((0, 0, 0.25)), "egg": anchor(at(70, 1.2, 1.4))}, "colliders": ring_ + [collider((0, -NEST_R, 0.2), (7.5, 2.6, 0.7), walk=True)],
                             "note": "Inner floor radius 5, outer edge 8.6, single sticks up to 10; lift, zip line and way of the elder tree stay free (they arrive at 10.8 and more)."}
    out = shaded(mat(TIMBER, sticks) + mat("shell", eggs), reach=1.3, shade=0.5, smooth=40)
    out["lining"] = grass
    return out


SHELL, SPECK = rgb(206, 208, 190), rgb(84, 104, 100)


def feather(skin, p, way, long, rng):
    way, side, n = skin.frame(V(way), UP)
    bend = -n * long * 0.16
    quill = lambda t: V(p) + way * long * t + bend * t * t
    tones = (mix(C["teal_deep"], C["soot"], 0.3), C["teal"], mix(C["teal_deep"], C["soot"], 0.45), rgb(206, 196, 164))
    wide = long * 0.15
    for s in (-1, 1):
        for face_ in (1, -1):
            dots, colors, faces = [], [], []
            steps = ((0.16, 0.25), (0.34, 0.95), (0.58, 1.0), (0.64, 0.66), (0.86, 0.72), (1.0, 0.05))
            for t, w in steps:
                w *= 0.72 if s < 0 else 1
                c = f.ramp(tones, t)
                dots += [quill(t), quill(min(t + 0.05, 1.02)) + side * s * wide * w + n * 0.12 * wide]
                colors += [mix(c, (0.9, 0.86, 0.74), 0.35), c]
            for i in range(len(steps) - 1):
                faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
            skin.patch(dots, faces, colors, n * face_, None, 0)
    skin.stick([(quill(-0.02), 0.06), (quill(0.3), 0.045)], rgb(206, 196, 164))


def egg(p, size, left, turn, rng, cols=8):
    """Large speckled egg; `left` = how much of it still stands, below 1 the edge is broken and one sees the inside."""
    verts, colors, faces = [], [], []
    rows = 3
    ragged = [rng.uniform(-0.1, 0.12) * (1.5 if j % 2 else 1) for j in range(cols)]
    place = Matrix.Rotation(math.radians(turn[1]), 4, "Z") @ Matrix.Rotation(math.radians(turn[0]), 4, "X")
    for inner in ((0, 1) if left < 1 else (0,)):
        for i in range(rows + 1):
            for j in range(cols):
                t = i / rows * (min(left + ragged[j], 0.97) if left < 1 else 0.965) * 0.98 + 0.02
                z = -math.cos(t * math.pi)
                r = math.sin(t * math.pi) * (0.74 - 0.1 * z) * (0.88 if inner else 1)
                verts.append(place @ V((math.cos(j / cols * TAU) * r, math.sin(j / cols * TAU) * r, z * (0.92 if inner else 1))) * size)
                spot_ = noise.noise(verts[-1] * 2.6 + V((turn[0], 0, 0)))
                colors.append(mix(rgb(226, 216, 190), (0.5, 0.45, 0.4), 0.3 * (1 - t)) if inner else mix(SHELL, SPECK, clamp(0.15 + spot_ * 3.0, 0, 0.8)))
    for inner in range(len(verts) // ((rows + 1) * cols)):
        b0 = inner * (rows + 1) * cols
        for i in range(rows):
            for j in range(cols):
                b = (j + 1) % cols
                q = (b0 + i * cols + j, b0 + i * cols + b, b0 + (i + 1) * cols + b, b0 + (i + 1) * cols + j)
                faces.append(q[::-1] if inner else q)
        end = tuple(range(b0, b0 + cols))
        faces.append(end if inner else end[::-1])
    if left < 1:
        o_, i_ = rows * cols, (2 * rows + 1) * cols
        faces += [(o_ + j, o_ + (j + 1) % cols, i_ + (j + 1) % cols, i_ + j) for j in range(cols)]
    else:
        faces.append(tuple(range(rows * cols, (rows + 1) * cols)))
    low = min(v.z for v in verts)
    return [shell("Egg", [v + V(p) - UP * (low + 0.12) for v in verts], faces, colors)]


# ---------------------------------------------------------------- the wood of the hill: tall fungi, 15 to 30 high

def toes(count, r, far, thick, rng, seed, start=0.0, high=1.6):
    """Cords of mycelium that leave the foot of a stipe."""
    out = []
    for i in range(count):
        a = start + i / count * 360 + rng.uniform(-16, 16)
        l, b = far * rng.uniform(0.7, 1.2), rng.uniform(-18, 18)
        out.append(f.limb(giant_line([(a, r * 0.35, high, thick * 0.75), (a + b * 0.3, r * 1.15, high * 0.32, thick * 0.8), (a + b * 0.8, r + l * 0.55, 0.12, thick * 0.5), (a + b * 1.4, r + l, -0.45, thick * 0.18)]), sides=5, steps=2, lobes=2, depth=0.1, seed=seed + i))
    return out


def threads(cap, angles, long, rng, name=CAP, t=0.9):
    """Single threads below a margin."""
    out = []
    for a in angles:
        p = cap.point(t, math.radians(a), 1)
        l = long * rng.uniform(0.5, 1.1)
        out.append(twig([(*(p + UP * min(0.25, 0.5 * cap.body(t))), 0.1),  # the start stays inside the flesh, never above the cap
                          (*(p - UP * l * 0.5 + at(a, 0.15)), 0.06), (*(p - UP * l), 0)], mix(MARGIN, FURROW, 0.25)))
    return mat(name, out)


def mycel_tall_a():
    """30 high: slender parasol that leans out of the wind; the veil of its youth still hangs in tatters, a younger one in its lee."""
    rng = random.Random(21)
    line = [(0, 0, -0.8, 2.1), (0.1, 0, 1.2, 1.75), (-0.5, 0.1, 6, 1.05), (-0.2, 0.3, 14, 0.86), (1.3, 0.2, 21.5, 0.8), (2.6, 0, 26.0, 1.15)]
    stem = [f.limb(line, sides=10, steps=3, lobes=3, depth=0.24, twist=0.12, seed=2)] + toes(6, 1.6, 4.0, 0.75, rng, 3)
    for ob in stem:
        fibrous(ob, 6, moss=0.5, moss_top=5)
    cap = Cap(tilted((2.6, 0, 25.6), 13, 165, 0), 9.6, 8.6, gills=28, dome=0.3, umbo=0.13, drop=0.2, flesh=0.1, depth=0.1, inner=0.14, wave=0.05, tears=((205, 8, 0.45), (40, 7, 0.3), (300, 10, 0.36), (118, 5, 0.22)), rows=5, under=3, tones=UMBER, seed=8, green=0.14)
    parts = mat(STEM, stem) + [cap.build(), skirt((0.6, 0.2, 19.0), (0.22, 0, 1), 1.0, 2.4, 6, cols=10, flare=1.3)]
    parts += cap.flakes(20, 1.9) + cap.veil(215, 262, 3.6, step=1.5) + cap.veil(318, 352, 2.6, step=1.5) + cap.veil(62, 100, 3.0, step=1.5)
    parts += threads(cap, (12, 130, 150, 190, 275), 3.4, rng)
    parts += cap.glow(5, 180, 340, width=0.008)
    parts += young(at(-118, 3.6), 11.5, 3.3, -120, rng, UMBER, 9, closed=0.3, kind=CAP, gills=12, rows=4, under=2, sides=6) + young(at(10, 4.4), 6.0, 2.2, 30, rng, SLATE, 12, closed=0.55, kind=CAP, gills=9, rows=3, under=1, sides=5)
    ANCHORS["mycel_tall_a"] = {"anchors": {"front": anchor((0, -6, 0), (0, -1, 0)), "top": anchor(cap.point(0, 0))}, "colliders": [qt.trunk_box((0, 0, 0), (-0.4, 0.2, 10), 2.4), qt.trunk_box((-0.4, 0.2, 10), (2.6, 0, 26), 1.9), qt.trunk_box(at(-118, 3.6), at(-118, 3.6, 10), 1.3), slope(cap.point(0.85, math.pi), cap.point(0.85, 0), 13, 1.2)], "note": "The cap can be landed on."}
    return shaded(parts, reach=3.2, shade=0.52)


def mycel_tall_a_far():
    parts = [mat("far", fibrous(f.limb([(0, 0, -0.8, 2.3), (-0.5, 0.1, 6, 1.1), (0.2, 0.3, 16, 0.9), (2.6, 0, 26, 1.1)], sides=5, steps=1, lobes=2, depth=0.05), 6))[0]]
    parts.append(mat("far", fibrous(f.limb([(*at(-118, 3.6), 0.9), (*at(-118, 4.4, 11), 0.5)], sides=4, steps=1, lobes=2, depth=0.05), 6))[0])
    for m, r, n, h, tone in ((tilted((2.6, 0, 25.6), 13, 165, 0), 9.4, 14, 0.42, UMBER), (tilted(at(-118, 5.2, 11), 9, -120, 0), 3.3, 8, 0.75, UMBER)):
        rng = random.Random(n)
        rim = [m @ V((math.cos(i / n * TAU) * r * rng.uniform(0.82, 1.05), math.sin(i / n * TAU) * r * 0.92, -0.3 * r - (0.16 * r if i % 3 == 0 else 0))) for i in range(n)]
        mid = [m @ V((math.cos(i / n * TAU) * r * 0.55, math.sin(i / n * TAU) * r * 0.5, h * r * 0.55)) for i in range(n)]
        verts = [m @ V((0, 0, h * r)), m @ V((0, 0, -0.02 * r))] + rim + mid
        faces = [q for i in range(n) for b in [(i + 1) % n] for q in ((0, 2 + n + i, 2 + n + b), (2 + n + i, 2 + i, 2 + b, 2 + n + b), (1, 2 + b, 2 + i))]
        parts.append(make(verts, faces, tone[1], [tone[0], mix(GILL_DEEP, GILL, 0.3)] + [tone[2]] * n + [tone[1]] * n))
    return {"far": qv.far_mesh(parts, 5)}


def mycel_tall_b():
    """22 high: dead trunk, broken in a storm, that shelf fungi have eaten into from one side; one shelf has fallen and grows on."""
    rng = random.Random(22)
    line = [(0, 0, -1.2, 3.1), (0, 0, 1.0, 2.55), (0.3, 0.1, 6, 2.05), (0.2, -0.1, 12, 1.85), (-0.5, 0.2, 17.2, 1.6)]
    wood = [f.limb(line, sides=12, steps=3, lobes=4, depth=0.3, twist=0.16, seed=5)] + toes(6, 2.3, 3.8, 1.05, rng, 30, 20, 2.3)
    wood.append(f.limb([(0.2, 0.2, 11.5, 1.0), (1.9, 1.6, 14.2, 0.75), (2.9, 2.7, 17.4, 0.5), (2.7, 3.4, 19.6, 0.22)], sides=7, steps=2, lobes=3, depth=0.2, seed=8))
    body = k.fuse(wood, voxel=0.24, triangles=900, smooth=1, name="Trunk")
    f.carve(body, (0.6, -2.3, 7.2), (1.3, 1.5, 2.6), 0.2)
    gone = lambda p: clamp((p.z - 7 + 3 * noise.noise(p * 0.5)) / 8) * 0.85
    fibrous(body, 7, light=mix(FLESH, C["bark"], 0.45), dark=mix(FURROW, C["bark_dark"], 0.5), dead=gone, moss=0.55, moss_top=7, hollows=(((0.5, -1.4, 7.2), 1.7),))
    parts = [mat(STEM, body)[0]]
    for i in range(7):
        a = i / 7 * 360
        foot = V((-0.5, 0.2, 16.4)) + at(a, 1.15)
        tall = (5.6 if i == 2 else 3.8 if i in (1, 3) else 1.8) * rng.uniform(0.85, 1.15)
        parts.append(mat(STEM, twig([(*foot, 0.95), (*(foot + UP * tall * 0.5 + at(a, 0.15)), 0.55), (*(foot + UP * tall + at(a + 30, 0.35)), 0)], mix(DEAD, FURROW, rng.uniform(0.1, 0.5))))[0])
    shelves = ((-62, 3.3, 5.6, 4.9, UMBER, 3, 16), (-118, 5.6, 4.6, 4.2, UMBER, 5, 13), (-38, 8.3, 4.5, 3.9, UMBER, 7, 13), (-92, 10.6, 3.7, 3.4, TEALED, 9, 11), (-140, 12.4, 2.8, 2.5, TEALED, 11, 9), (-58, 13.9, 2.9, 2.5, UMBER, 13, 9), (150, 6.4, 3.2, 2.7, SLATE, 15, 9))
    caps = []
    for a, z, reach, side, tones, seed, g in shelves:
        inner = qt.lerp_table([(0, 2.3), (6, 1.75), (12, 1.5), (18, 1.3)], z)
        cap = Cap(tilted(at(a, inner * 0.55, z), rng.uniform(4, 11), a + rng.uniform(-25, 25), a), reach, side, gills=g, sector=92, dome=0.2, drop=0.1, flesh=0.2, depth=0.09, inner=0.2, wave=0.05, tears=((rng.uniform(-40, 40), 9, 0.3),), rows=4, under=2, tones=tones, seed=seed, zones=3, green=0.2)
        caps.append(cap)
        parts.append(cap.build())
    fallen = Cap(tilted(at(-20, 6.4, 0.75), 24, 160, 40), 3.3, 2.9, gills=11, sector=95, dome=0.2, drop=0.1, flesh=0.2, depth=0.09, inner=0.2, tears=((10, 12, 0.45),), rows=3, under=2, tones=ASHEN, seed=19, zones=3, green=0.25, dead=0.4)
    parts.append(fallen.build())
    for a, r, h in ((-28, 5.2, 1.5), (-10, 7.4, 1.0), (-44, 6.0, 0.8)):
        parts += small_bonnet(at(a, r), h, 0.4 * h ** 0.6, rng, RUSTY, 6)
    parts += threads(caps[0], (-40, -15, 20, 44), 1.8, rng) + threads(caps[2], (-30, 10, 35), 1.6, rng)
    parts += caps[0].glow(3, -60, 60, width=0.012) + caps[1].glow(2, -60, 60, width=0.013) + caps[3].glow(2, -60, 60, width=0.014)
    ANCHORS["mycel_tall_b"] = {"anchors": {"front": anchor((0, -7, 0), (0, -1, 0)), "hollow": anchor((0.5, -1.6, 6.2), (0, -1, 0))}, "colliders": [qt.trunk_box((0, 0, 0), (0.2, 0, 9), 4.0), qt.trunk_box((0.2, 0, 9), (-0.5, 0.2, 19), 3.2)] + [slope(c.point(0.15, 0), c.point(0.85, 0), c.side * 1.3, 0.8) for c in caps[:4]], "note": "The four lower shelves carry a player."}
    return shaded(parts, reach=2.4, shade=0.54)


def trumpet(x, y, high, reach, lean, seed, n, tones=RUSTY, rows=None, split=None, bend=0.16):
    """Funnel with a rolled, wavy lip; the folds of the outer side run down the stipe. Returns mesh, its points, points a row."""
    d = at(lean, 1) * bend
    rng = random.Random(seed)
    outside = rows or [(0.0, 0.15), (0.14, 0.11), (0.36, 0.105), (0.56, 0.17), (0.74, 0.34), (0.88, 0.64), (0.955, 0.9), (0.965, 1.02), (0.91, 1.08)]
    inside = [(0.985, 0.95), (0.93, 0.68), (0.78, 0.34), (0.55, 0.08)]
    verts, colors, faces = [], [], []
    m = len(outside + inside)
    for i, (z, r) in enumerate(outside + inside):
        outer = i < len(outside)
        for j in range(n):
            a = j / n * TAU
            lobe = 1 + (0.09 * math.sin(3 * a + seed) + 0.06 * math.sin(5 * a + 2 * seed)) * r
            rise = (0.05 * math.sin(2 * a + seed) + 0.035 * math.sin(5 * a + 1)) * r
            rib = (0.05 if j % 2 else -0.045) * (1 if outer and 0 < i < len(outside) - 1 else 0)
            gap = 0 if split is None else (0.34 if j == split else 0.12 if abs(j - split) == 1 else 0) * max(r - 0.3, 0)
            rr = (r * lobe - 0.5 * gap + rib * (0.25 + r)) * reach
            p = V((x, y, 0)) + d * high * z * z + V((math.cos(a) * rr, math.sin(a) * rr, high * (z + rise - gap * 0.7)))
            if i == 0:
                p.z = -0.5
            verts.append(p)
            if outer:
                c = mix(mix(tones[1], PALE, 0.45 if j % 2 else 0.0), tones[0], 0.4 * (j % 2 == 0))
                c = mix(c, GREEN, clamp(0.5 - z * 2.2) * 0.7)
            else:
                c = f.ramp((PALE, tones[1], tones[0], rgb(52, 38, 32)), (i - len(outside)) / 3)
                c = mix(c, tones[0], 0.3 * (noise.noise(V((math.cos(a) * 2, math.sin(a) * 2, z * 4 + seed))) > 0.1))
            if i in (len(outside) - 2, len(outside) - 1):
                c = mix(PALE, tones[2], 0.3 + rng.uniform(-0.18, 0.18))
            colors.append(c)
    for i in range(m - 1):
        for j in range(n):
            b = (j + 1) % n
            faces.append((i * n + j, i * n + b, (i + 1) * n + b, (i + 1) * n + j))
    ob = make(verts, faces + [tuple(range((m - 1) * n, m * n)), tuple(range(n))[::-1]], tones[1], colors)
    return ob, verts, d


def trumpet_glow(verts, n, ridges, rows, middle, width):
    gv, gf, gc = [], [], []
    for j in ridges:
        a, q = j / n * TAU, len(gv)
        side, out = V((-math.sin(a), math.cos(a), 0)) * width, V((math.cos(a), math.sin(a), -0.5)).normalized() * 0.04
        p = [verts[i * n + j] + out for i in rows]
        gv += [p[0], p[1] - side, p[1] + side, p[2]]
        gf += [(q, q + 1, q + 3, q + 2)]
        gc += [mix(C["glow"], C["teal"], 0.6), C["glow"], C["glow"], mix(C["glow"], C["teal"], 0.2)]
    bm = bmesh.new()
    made = [bm.verts.new(v) for v in gv]
    for idx in gf:
        fc = bm.faces.new([made[i] for i in idx])
        fc.normal_update()
        mid = fc.calc_center_median() - V(middle)
        if fc.normal.dot(V((mid.x, mid.y, 0))) < 0:
            fc.normal_flip()
    return mat(GLOW, [paint(k._object("Glow", bm, C["glow"]), gc)])


def mycel_tall_c():
    """17 high: three trumpets from one foot, rain stands in the largest, its lip is split and rolled."""
    rng = random.Random(23)
    parts = []
    for x, y, h, reach, lean, seed, n, split in ((0, 0, 16.5, 6.4, 155, 4, 26, 19), (2.6, -1.9, 10.2, 3.9, -35, 9, 20, None), (-1.9, -2.3, 5.6, 2.1, -115, 12, 14, None)):
        ob, verts, d = trumpet(x, y, h, reach, lean, seed, n, RUSTY if seed != 9 else (rgb(104, 72, 48), rgb(156, 112, 70), rgb(200, 164, 112)), split=split)
        parts.append(mat(CAP, ob)[0])
        if n > 14:
            parts += trumpet_glow(verts, n, [j for j in range(1, n, 2) if rng.random() < 0.38], (3, 4, 5), V((x, y, 0)) + d * h * 0.6, 0.0045 * h)
        if n == 26:  # water inside, flat and dark
            c = V((0, 0, 0)) + d * h * 0.6 + UP * h * 0.73
            parts.append(mat("water", make([c + at(i * 30, reach * 0.33 * (1 + 0.06 * math.sin(i * 2))) for i in range(12)], [tuple(range(12))], rgb(60, 92, 92), [mix(rgb(60, 92, 92), rgb(120, 150, 140), 0.5 * (i % 3 == 0)) for i in range(12)], face_out=UP))[0])
    parts += mat(STEM, [fibrous(ob, 9, moss=0.6, moss_top=3) for ob in toes(6, 1.1, 3.6, 0.7, rng, 50, 30, 1.0)])
    for a, r, h in ((-70, 5.2, 1.5), (-58, 6.2, 0.9), (100, 3.6, 1.7), (190, 4.2, 1.2)):
        ob, *_ = trumpet(*at(a, r).xy, h, h * 0.42, a, int(a) % 7, 8, rows=[(0, 0.2), (0.4, 0.15), (0.8, 0.6), (1.0, 1.0)], bend=0.2)
        parts.append(mat(CAP, ob)[0])
    ANCHORS["mycel_tall_c"] = {"anchors": {"front": anchor((0, -7, 0), (0, -1, 0)), "water": anchor((-1.5, 0.7, 12.2))}, "colliders": [qt.trunk_box((0, 0, 0), (-0.8, 0.4, 9), 2.0), slope((-7, 0.8, 15.2), (4, 0.8, 15.2), 10, 1.5), qt.trunk_box((2.6, -1.9, 0), (3.2, -2.3, 6), 1.3), slope((0, -2.4, 9.6), (6.6, -2.4, 9.6), 6, 1.0), qt.trunk_box((-1.9, -2.3, 0), (-2.1, -2.7, 4.5), 1.0)], "note": "Rain water stands in the large trumpet (piece water)."}
    return shaded(parts, reach=2.4, shade=0.5)


# ---------------------------------------------------------------- small ones

def mycel_cluster_a():
    """Knee-high troop of bonnets round a rotten twig, umber and slate."""
    rng = random.Random(25)
    parts = mat(CAP, [fibrous(f.limb([(-1.75, -0.55, 0.03, 0.15), (-0.95, -0.32, 0.1, 0.19), (-0.1, 0.02, 0.07, 0.16), (0.9, 0.12, 0.07, 0.13), (1.75, 0.5, 0.0, 0.07)], sides=5, steps=1, lobes=2, depth=0.1, seed=4), 4, light=C["bark"], dark=C["bark_dark"], moss=0.5, moss_top=0.3),
                      twig([(-0.5, -0.15, 0.1, 0.09), (-0.62, -0.95, 0.12, 0)], C["bark"])])  # lies between the stems, half sunk
    glow = []
    for i, (x, y, h, r, n) in enumerate(((-0.35, 0.55, 2.3, 0.8, 8), (0.55, 0.45, 1.8, 0.72, 8), (-1.15, 0.1, 1.5, 0.6, 7), (0.1, -0.5, 1.25, 0.56, 6), (1.2, -0.25, 1.0, 0.42, 5), (-0.75, -0.75, 0.75, 0.34, 5))):
        made = small_bonnet((x, y, 0), h, r, rng, SLATE if i in (1, 4) else UMBER, n)
        parts += made
        if i < 3:
            co = made[0].data.vertices
            rim, eye = [co[2 * n + j].co.copy() for j in range(n)], co[3 * n + 1].co.copy()
            for j in range(0, n, 2):
                e = (rim[(j + 1) % n] - rim[j]).normalized() * 0.035
                glow.append(make([eye.lerp(rim[j], 0.35) - UP * 0.03, rim[j].lerp(eye, 0.08) - UP * 0.03 - e, rim[j].lerp(eye, 0.08) - UP * 0.03 + e], [(0, 1, 2)], C["glow"], face_out=-UP))
    ANCHORS["mycel_cluster_a"] = {"anchors": {"front": anchor((0, -2.5, 0), (0, -1, 0))}, "colliders": [], "note": "Small plant, no collision."}
    return shaded(parts + mat(GLOW, glow), reach=0.9, shade=0.45, ground=0.04)


def mycel_cluster_b():
    """Knee-high coral fungus: forked fingers, pale at the tips; two cups beside it."""
    rng = random.Random(26)
    parts = []
    for i in range(9):
        a = i * 137.5
        r, h = 0.16 + 0.2 * (i % 3), rng.uniform(1.0, 2.0) * (1.15 - 0.07 * i)
        foot, knee = at(a, r, -0.1), at(a, r + 0.3, h * 0.5)
        tone = mix(rgb(150, 104, 70), rgb(120, 92, 78), rng.random())
        parts.append(twig([(*foot, 0.2), (*knee, 0.17), (*(at(a + 12, r + 0.45) + UP * h), 0)], tone, PALE, i))
        for s in (-1, 1) if i < 6 else (1,):
            parts.append(twig([(*(knee - UP * 0.06), 0.12), (*(at(a + s * 30, r + 0.75) + UP * h * rng.uniform(0.72, 0.95)), 0)], tone, PALE, i))
    cups = []
    for x, y, h, reach in ((1.5, -0.55, 1.05, 0.62), (-1.35, -0.75, 0.75, 0.46)):
        ob, *_ = trumpet(x, y, h, reach, rng.uniform(0, 360), 3, 8, rows=[(0, 0.3), (0.35, 0.2), (0.75, 0.7), (1.0, 1.0)], bend=0.12)
        cups.append(ob)
    ANCHORS["mycel_cluster_b"] = {"anchors": {"front": anchor((0, -2.5, 0), (0, -1, 0))}, "colliders": [], "note": "Small plant, no collision."}
    return shaded(mat(CAP, parts + cups), reach=0.9, shade=0.45, ground=0.04)


def mycel_wall():
    """Shelf fungi for a cliff, 8 wide and 7 high: the back (y = 0) goes into the rock, everything grows to the front."""
    rng = random.Random(27)
    parts, caps = [], []
    for x, z, reach, side, seed, tones, g in ((-1.3, 1.0, 3.3, 3.2, 3, UMBER, 10), (1.9, 2.5, 2.6, 2.3, 5, UMBER, 8), (-1.9, 3.9, 2.4, 2.2, 8, TEALED, 8), (0.8, 5.1, 1.9, 1.9, 10, UMBER, 6), (-0.7, 6.6, 1.2, 1.2, 14, TEALED, 5)):
        cap = Cap(tilted((x, 0.35, z), rng.uniform(5, 12), -90 + rng.uniform(-30, 30), -90 + rng.uniform(-8, 8)), reach, side, gills=g, sector=88, dome=0.24, drop=0.1, flesh=0.26, depth=0.1, inner=0.15, tears=((rng.uniform(-40, 40), 12, 0.3),), rows=3, under=1, tones=tones, seed=seed, zones=2, green=0.16)
        parts.append(cap.build())
        caps.append(cap)
    parts += threads(caps[0], (-30, 15), 1.3, rng) + threads(caps[1], (20,), 1.2, rng)
    parts += lit_gills(caps[0], 3, -50, 50, width=0.014) + lit_gills(caps[1], 2, -50, 50, width=0.016) + lit_gills(caps[2], 2, -50, 50, width=0.016)
    ANCHORS["mycel_wall"] = {"anchors": {"front": anchor((0, -4, 0), (0, -1, 0))}, "colliders": [slope((c.m @ V((0, 0, 0))), c.point(0.85, 0), c.side * 1.3, 0.6) for c in caps[:3]], "note": "Set the back (+Z side in Roblox, y = 0 here) into the cliff; origin is the lower edge in the plane of the rock."}
    return shaded(parts, reach=1.8, shade=0.5)


# ---------------------------------------------------------------- the spore cave: frame of the mouth

def crystals(foot, out, count, long, rng, tone=None):
    """Dull spore crystals: six-sided, broken or pointed, dusty, they lean out of one crack."""
    obs = []
    tone = tone or rgb(92, 122, 118)
    out = V(out).normalized()
    side = out.cross(UP).normalized() if abs(out.z) < 0.9 else V((1, 0, 0))
    for i in range(count):
        d = (out + side * rng.uniform(-0.7, 0.7) + UP * rng.uniform(-0.1, 0.55)).normalized()
        l, r = long * rng.uniform(0.45, 1.05) * (1.1 if i == 0 else 0.8), long * rng.uniform(0.1, 0.16)
        p = V(foot) + side * ((i + 0.5) / count - 0.5) * 0.95 * long + UP * rng.uniform(-0.3, 0.3) * long * 0.6
        u = d.cross(side if abs(d.dot(side)) < 0.9 else UP).normalized()
        w = d.cross(u)
        verts, n = [], 5
        for t, q in ((-0.35, 0.8), (0.72, 1.0)):
            verts += [p + d * l * t + (u * math.cos(j / n * TAU) + w * math.sin(j / n * TAU)) * r * q * (1 + 0.1 * math.sin(j * 2.2 + i)) for j in range(n)]
        verts.append(p + d * l + u * r * rng.uniform(-0.35, 0.35))
        c = mix(tone, (0.25, 0.27, 0.27), rng.uniform(0, 0.4))
        colors = [mix(c, C["earth"], 0.5)] * n + [mix(c, PALE, 0.2 + 0.25 * (j % 2)) for j in range(n)] + [mix(c, PALE, 0.55)]
        faces = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [(n + j, n + (j + 1) % n, 2 * n) for j in range(n)]
        ob = make(verts, faces, c, colors)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mid = p + d * l * 0.3
        bm.normal_update()
        if sum(1 if q.normal.dot(q.calc_center_median() - mid) > 0 else -1 for q in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        obs.append(ob)
    return mat("glass", obs)


GATE_HALF, GATE_HIGH = 6.5, 12.0


def spore_gate():
    """Mouth of the spore cave. Old roots have grown round the hole and hold the rock; the researchers wired it: lamp, cable on hooks, a
    plank sill and a filter curtain that is tied to one side."""
    rng = random.Random(28)
    arch = lambda s, a, out, y: V((s * math.cos(math.radians(a)) * (GATE_HALF + out), y, 1.8 + math.sin(math.radians(a)) * (GATE_HIGH - 1.8 + out)))
    roots = []
    for i, (s, w, y, out0, a1, lift) in enumerate(((-1, 1.75, 0.0, 1.9, 128, 0.2), (1, 1.5, 0.3, 1.7, 118, 1.2), (-1, 1.0, -1.5, 1.0, 74, 0.0), (1, 1.15, -1.3, 1.2, 96, 0.5), (-1, 0.8, 1.9, 1.4, 104, 2.4), (1, 0.75, 1.8, 2.8, 80, 2.6))):
        pts = [(s * (GATE_HALF + out0 + 2.6), y - 1.2, -1.0, w * 1.05), (s * (GATE_HALF + out0 + 0.7), y - 0.4, 0.9, w * 1.15)]
        for q in range(5):
            a = 8 + (a1 - 8) * q / 4
            pts.append((*(arch(s, a, out0 + lift * q / 4 + 0.35 * math.sin(q * 2 + i), y + 0.6 * math.sin(q * 1.7 + i))), w * (1 - 0.13 * q)))
        if a1 > 100:  # its end turns up over the crown
            pts.append((*(arch(s, a1 + 10, out0 + lift + 2.4, y + 0.8)), w * 0.2))
        roots.append(f.limb(pts, sides=9, steps=3, lobes=3, depth=0.2, twist=0.3, seed=i * 2.1))
    for i, (x, y, far, w) in enumerate(((-9.0, -2.6, -6.5, 0.8), (-11.2, -1.0, -4.6, 0.7), (9.2, -2.2, -6.0, 0.75), (11.0, 0.2, -3.6, 0.6))):  # feelers over the ground
        roots.append(f.limb([(x * 0.93, y + 2, 1.7, w), (x, y, 0.5, w * 0.9), (x * 1.06, (y + far) / 2, 0.15, w * 0.6), (x * (1.0 + 0.1 * (-1) ** i), far, -0.5, w * 0.2)], sides=6, steps=2, lobes=2, depth=0.1, seed=i))
    strands = []
    for i, (s, w, out0, phase, a1) in enumerate(((1, 0.42, 1.7, 0.4, 112), (1, 0.34, 1.5, 3.2, 84), (-1, 0.38, 1.9, 1.9, 96), (1, 0.27, 2.0, 5.0, 60), (-1, 0.3, 1.7, 4.6, 70))):
        pts = []
        for q in range(8):
            a = 2 + (a1 - 2) * q / 7
            turn = phase + q * 0.85
            big = 1.5 * (1 - 0.055 * q)
            p = arch(s, a, out0 + big * math.cos(turn), 0.1 + big * math.sin(turn) * (1 if s < 0 else 1.05) - 0.4)
            pts.append((*(p if q else V((p.x + s * 1.5, p.y - 1.4, -0.6))), w * (1 - 0.1 * q)))
        strands.append(f.limb(pts, sides=5, steps=2, lobes=2, depth=0.14, seed=i * 3.3))
    body = k.fuse(roots, voxel=0.26, triangles=1900, smooth=1, name="Roots")
    fibrous(body, 12, light=mix(FLESH, C["bark"], 0.35), dark=mix(FURROW, C["bark_dark"], 0.4), moss=0.6, moss_top=6)
    for ob in strands:
        fibrous(ob, 15, light=mix(FLESH, C["bark"], 0.15), dark=mix(FURROW, C["bark_dark"], 0.3), moss=0.5, moss_top=5)
    skin = k._tree_of(body)
    def lie(x, z):
        """Front of the roots at this place."""
        hit = skin.ray_cast(V((x, -9, z)), V((0, 1, 0)), 12)
        return V((x, (hit[0].y if hit[0] is not None else -2.0) - 0.07, z))
    parts = mat(STEM, [body] + strands)
    # rock that the roots hold
    for x, y, z, size, seed in ((-10.2, 2.6, 2.4, (5.4, 4.4, 8.4), 1), (-10.0, 3.0, 9.0, (5.2, 4.0, 7.0), 2), (-6.8, 3.0, 14.2, (7.4, 4.0, 5.4), 3), (0.4, 3.3, 16.0, (9.4, 4.0, 4.6), 4), (7.0, 3.0, 14.0, (7.2, 4.2, 5.8), 5), (10.2, 3.0, 8.6, (5.0, 4.0, 7.4), 6), (10.4, 2.6, 2.2, (5.4, 4.4, 7.8), 7), (-12.6, -2.2, 0.3, (2.8, 2.4, 2.2), 8), (12.8, -3.0, 0.3, (2.2, 2.6, 1.8), 9)):
        parts.append(qt.stone((x, y, z), size, seed, (rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-16, 16)), 0.05, mix(C["rock"], C["rock_dark"], 0.25)))
    # fungi on the left shoulder and on the crown
    for p, a, reach, side, tones, seed, g in ((arch(-1, 40, 2.6, -1.0), -112, 3.6, 3.1, UMBER, 3, 12), (arch(-1, 21, 2.9, -1.1), -122, 2.7, 2.4, UMBER, 6, 10), (arch(-1, 60, 2.9, -0.9), -100, 2.5, 2.3, TEALED, 9, 9), (arch(1, 58, 3.2, -1.0), -76, 2.9, 2.5, TEALED, 12, 10)):
        cap = Cap(tilted(p, rng.uniform(5, 12), a, a), reach, side, gills=g, sector=94, dome=0.2, drop=0.1, flesh=0.2, depth=0.09, inner=0.2, tears=((rng.uniform(-40, 40), 9, 0.3),), rows=4, under=2, tones=tones, seed=seed, zones=3, green=0.2)
        parts.append(cap.build())
        parts += cap.glow(2, -60, 60, width=0.014)
        if seed in (3, 12):
            parts += threads(cap, (-35, -5, 30), 1.9, rng)
    for x, y, h in ((-8.6, -4.2, 1.9), (-9.5, -4.8, 1.2), (-7.9, -5.0, 0.8), (9.0, -4.6, 1.4), (9.9, -4.0, 0.9)):
        parts += small_bonnet((x, y, 0), h, 0.42 * h ** 0.7, rng, UMBER, 7)
    for i, a in enumerate((38, 52, 63, 77, 101, 112, 127, 141)):  # fine roots hang from the arch, above every head
        p = arch(1 if a < 90 else -1, a if a < 90 else 180 - a, 0.9, rng.uniform(-0.6, 1.0))
        l = rng.uniform(1.0, 2.4)
        parts.append(mat(STEM, twig([(*(p + UP * 0.5), 0.14), (*(p - UP * l * 0.5 + V((0.12 * (-1) ** i, 0, 0))), 0.07), (*(p - UP * l), 0)], mix(C["bark"], FURROW, 0.3)))[0])
    # crystals in the cracks: dull, only their dust glimmers
    parts += crystals((7.6, -1.9, 1.3), (-0.25, -1, 0.5), 6, 2.6, rng) + crystals((-8.1, -1.4, 5.4), (0.35, -1, 0.3), 5, 1.9, rng) + crystals((3.2, -0.5, 14.6), (0.1, -1, 0.5), 5, 2.0, rng)
    # researchers: lamp on a bracket, cable on hooks, battery box, sill
    metal, soft = [], []
    lamp = [box((0, 0, 0), (1.5, 0.7, 1.0), C["paint"], bevel=0.07, edge=True), box((0, 0.42, 0), (1.1, 0.2, 0.75), C["metal_dark"], bevel=0), box((0, -0.42, 0.52), (1.6, 0.5, 0.07), C["metal_dark"], (-14, 0, 0), bevel=0)] + mat(GLOW, make([(-0.62, -0.37, -0.38), (0.62, -0.37, -0.38), (0.62, -0.37, 0.38), (-0.62, -0.37, 0.38)], [(0, 1, 2, 3)], mix(C["lamp"], (1, 1, 0.92), 0.3), face_out=(0, -1, 0)))
    put(lamp, (4.5, -2.5, 10.0), yaw=-24, pitch=26)
    metal += lamp + [beam((5.6, -0.9, 10.9), (4.55, -2.3, 10.75), 0.18, C["metal_dark"], bevel=0), rod((4.5, -2.35, 10.8), (4.5, -2.45, 10.2), 0.07, C["steel"], 4)]
    way = [V((4.6, -2.1, 10.3)), lie(6.3, 9.6), lie(7.2, 7.8), lie(8.0, 5.6), lie(8.6, 3.4), lie(8.4, 1.5), V((7.0, -4.6, 0.15)), V((6.2, -5.0, 0.3)), V((4.6, -4.4, 0.07)), V((3.4, -3.2, 0.1)), V((3.1, -2.7, 0.42)), V((2.9, 0.2, 0.42)), V((3.1, 3.4, 0.1))]
    for a, b in zip(way[:-1], way[1:]):
        m = (a + b) / 2 - UP * (0.12 if min(a.z, b.z) > 1 else 0) - V((0, 0.06, 0))
        metal += [o.tube([a, m, b], 0.085, C["rubber"], 3, 1)]
    metal += [box((6.1, -4.9, 0.75), (1.7, 1.1, 1.4), C["olive"], (0, 0, 14), bevel=0.08, edge=True), box((6.1, -4.9, 1.5), (1.8, 1.2, 0.14), C["metal_dark"], (0, 0, 14), bevel=0), box((5.75, -5.47, 0.9), (0.55, 0.08, 0.4), C["metal_dark"], (0, 0, 14), bevel=0)] + mat(GLOW, box((5.7, -5.53, 0.95), (0.16, 0.04, 0.12), C["glow"], (0, 0, 14), bevel=0))
    for q in (way[1], way[2], way[3]):
        metal.append(rod(q + V((0, 0.5, 0.1)), q + V((0, -0.2, 0.05)), 0.07, C["steel"], 4))
    wood = [box((x, -1.4 + 0.1 * math.sin(x * 3), 0.16), (1.35, 3.0 + 0.5 * math.sin(x * 2), 0.3), tint(OLD, rng, 0.16), (rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5), rng.uniform(-3, 3)), bevel=0, crook=0.06, seed=int(x * 9) + 80) for x in (-4.4, -3.0, -1.6, -0.2, 1.2, 2.6, 4.0)]
    # filter curtain: gathered at the left side, wound with a strap; one free corner
    fold = []
    for i in range(4):
        z = 10.4 - 2.7 * i
        wide = (2.5, 1.35, 0.85, 1.5)[i]
        fold.append([(-GATE_HALF + 0.15 + wide * t, 0.6 + 0.32 * (-1) ** j * (1 if i != 2 else 0.4), z + 0.25 * math.sin(j * 1.9 + i)) for j, t in enumerate((0, 0.2, 0.4, 0.6, 0.8, 1.0))])
    soft.append(cloth(fold, 0.07, C["canvas"], lambda t, q: mix(mix(C["canvas"], C["earth"], 0.55 * t * t), C["teal_deep"], 0.18 * (round(q * 5) % 2))))
    soft += [rod((-GATE_HALF - 0.6, 0.55, 10.5), (-GATE_HALF + 4.0, 0.55, 10.75), 0.1, C["steel"], 4)]
    soft += [o.tube([(-GATE_HALF - 0.3, 0.2, 5.1), (-GATE_HALF + 0.5, 0.05, 4.95), (-GATE_HALF + 1.15, 0.55, 5.05), (-GATE_HALF + 0.4, 1.15, 5.1)], 0.13, C["paint"], 3, 1)]
    parts += mat(METAL, [q for q in metal if "mat" not in q]) + [q for q in metal if "mat" in q] + mat(TIMBER, wood) + mat(FABRIC, soft)
    side = lambda s: [collider((s * 9.6, 0.6, 6.5), (4.8, 6.0, 14)), collider((s * 11.5, -2.6, 0.8), (3.4, 3.2, 1.8))]
    ANCHORS["spore_gate"] = {"anchors": {"entrance": anchor((0, -5, 0), (0, -1, 0)), "inside": anchor((0, 4, 0), (0, 1, 0)), "lamp": anchor((4.3, -3.2, 9.7), (-0.35, -0.85, 0)), "cable_in": anchor((3.1, 3.4, 0.2)), "crystal": anchor((7.2, -3, 2))},
                             "colliders": side(-1) + side(1) + [collider((0, 1.2, 15.4), (16, 5.2, 4.2)), collider((6.1, -4.9, 0.75), (1.9, 1.3, 1.5), (0, 14, 0)), collider((0, -1.4, 0.16), (10, 3, 0.3), walk=True)], "note": "Free opening 13 wide, 12 high at the crown. The front looks out of the cave."}
    return shaded(parts, reach=3.0, shade=0.56, ground=0.02)


# ---------------------------------------------------------------- spore collector of the researchers

COLLECTOR_HEAD = V((0, 0, 7.4))


def sample_jar(p, r, h, fill, rng, lit=False):
    """Glass with a metal lid; spores lie in it as a layer."""
    p = V(p)
    out = mat("glass", put(lathe([(r * 0.92, 0), (r, h * 0.12), (r, h * 0.8), (r * 0.7, h * 0.94)], rgb(150, 178, 170), 7, [rgb(110, 136, 128), rgb(140, 168, 160), rgb(168, 192, 184), rgb(150, 178, 170)]), p))
    out += mat(GLOW if lit else "glass", put(lathe([(r * 1.02, h * 0.06), (r * 1.03, h * fill), (0, h * fill * 1.08)], C["glow"] if lit else rgb(150, 122, 78), 7), p))
    out += mat(METAL, put(lathe([(r * 0.8, h * 0.92), (r * 0.8, h * 1.08), (0, h * 1.1)], C["metal_dark"], 7), p))
    return out


def spore_collector():
    """Foot of the collector: three legs, a column, a cyclone that the spores fall into, the rack with today's jars, a cloth that makes power."""
    rng = random.Random(29)
    dark, steel, bone = C["metal_dark"], C["steel"], qt.BONE
    metal, soft, extra = [], [], []
    for i in range(3):
        a = 90 + 120 * i
        metal += [beam(at(a, 0.35, 4.6), at(a, 3.0, 0.1), 0.26, dark, bevel=0), beam(at(a, 0.3, 1.9), at(a, 1.95, 1.95), 0.13, steel, bevel=0), put(box((0, 0, 0), (0.9, 0.8, 0.14), dark, bevel=0), at(a, 3.05, 0.07), yaw=a)[0], rod(at(a, 3.3, 0.5), at(a, 3.3, -0.4), 0.07, C["paint"], 4)]
    metal += [rod((0, 0, 1.3), (0, 0, 6.7), 0.24, steel, 8), lathe([(0.3, 6.5), (0.55, 6.6), (0.55, 7.0), (0.36, 7.05), (0.36, 7.4)], dark, 9), lathe([(0.3, 4.4), (0.48, 4.5), (0.48, 4.9), (0.3, 5.0)], C["paint"], 8)]
    # cyclone hangs at the column on the front: bellied top, long cone, jar below
    c = V((0.0, -1.35, 0))
    metal += put(lathe([(0.3, 2.75), (0.3, 3.1), (0.95, 4.7), (0.95, 5.55), (0.85, 5.8), (0, 5.9)], bone, 10, [dark, mix(bone, C["earth"], 0.25), bone, C["paint"], bone, bone]), c)
    metal += [box((0, -0.65, 5.2), (0.3, 1.0, 0.2), dark, bevel=0), box((0, -0.65, 3.4), (0.24, 1.0, 0.16), dark, bevel=0), box(c + V((0, 0, 1.45)), (1.3, 1.2, 0.12), dark, bevel=0), beam((0, -0.2, 1.4), (0, -1.5, 1.4), 0.14, dark, bevel=0)]
    extra += sample_jar(c + V((0, 0, 1.52)), 0.44, 1.2, 0.55, rng, lit=True)
    metal.append(o.tube([(0.45, 0.1, 7.1), (1.15, -0.1, 6.7), (1.2, -0.9, 5.9), (0.8, -1.3, 5.35)], 0.2, C["rubber"], 5, 2))
    # rack with jars on the right, one place is empty, a label on each
    x0 = 2.65
    metal += [beam((x0 - 0.85, y, 0), (x0 - 0.85, y, 3.6), 0.13, dark, bevel=0) for y in (-2.1, 1.1)] + [beam((x0 + 0.55, y, 0), (x0 + 0.55, y, 2.7), 0.13, dark, bevel=0) for y in (-2.1, 1.1)]
    for z in (0.75, 2.2):
        metal += [box((x0 - 0.15, -0.5, z), (1.5, 3.3, 0.1), steel, bevel=0), box((x0 + 0.58, -0.5, z + 0.35), (0.06, 3.3, 0.08), C["paint"] if z > 2 else dark, bevel=0)]
        for j in range(4):
            if (z, j) == (2.2, 2):
                continue
            extra += sample_jar((x0 - 0.1 + rng.uniform(-0.1, 0.1), -1.7 + 0.8 * j, z + 0.05), 0.31, 0.95, rng.uniform(0.2, 0.7), rng, lit=(z, j) in ((2.2, 0), (0.75, 2)))
    metal += [box((x0 - 0.85, -0.5, 3.1), (0.1, 2.9, 0.7), bone, bevel=0)] + [box((x0 - 0.78, -1.5 + 0.7 * j, 3.1), (0.05, 0.45, 0.4), (C["canvas"], C["teal"], C["canvas"], C["rust"])[j], (rng.uniform(-6, 6), 0, 0), bevel=0) for j in range(4)]
    # solar cloth: stretched from the column to two pegs on the left, hangs through, dark cells sewn on
    a0, a1, b0, b1 = V((-0.55, 1.1, 4.5)), V((-0.55, -1.0, 4.3)), V((-3.4, 1.7, 1.0)), V((-3.4, -1.7, 0.85))
    rows = []
    for i in range(5):
        t = i / 4
        rows.append([a0.lerp(b0, t).lerp(a1.lerp(b1, t), s) - UP * (0.55 * math.sin(math.pi * t) * (0.7 + 0.3 * math.sin(math.pi * s))) for s in (0, 0.25, 0.5, 0.75, 1)])
    cell = mix(C["teal_deep"], C["soot"], 0.35)
    soft.append(cloth(rows, 0.06, C["canvas"], lambda t, s: mix(C["canvas"], C["earth"], 0.25 * t)))
    for i in range(4):
        for j in range(4):
            if (i, j) == (3, 0):
                continue
            q = [rows[i + u][j + v] for u, v in ((0, 0), (0, 1), (1, 1), (1, 0))]
            mid = sum(q, V()) / 4
            n = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
            n = n if n.z > 0 else -n
            soft.append(make([mid + (v - mid) * 0.84 + n * 0.09 for v in q], [(0, 1, 2, 3)], tint(cell, rng, 0.12), face_out=n))
    for b, peg in ((b0, (-3.5, 1.9, 0)), (b1, (-3.5, -1.9, 0))):
        metal += [rod(V(peg) + V((0, 0, -0.4)), V(peg) + V((0.05, 0, 1.4)), 0.08, C["paint"], 5)]
        soft.append(rod(b, V(peg) + V((0.03, 0, 1.2)), 0.04, C["rope"], 3))
    for a in (a0, a1):
        soft.append(rod(a, (0, 0, 4.7), 0.045, C["rope"], 3))
    metal += [box((-0.1, 0.75, 1.3), (1.2, 0.7, 1.3), C["olive"], bevel=0.07, edge=True), box((-0.1, 1.12, 1.5), (0.7, 0.06, 0.4), dark, bevel=0), o.tube([(-0.5, 0.9, 4.2), (-0.35, 0.5, 3.0), (-0.3, 0.75, 1.9)], 0.06, C["rubber"], 3, 1), o.tube([(-0.2, 1.1, 0.8), (-0.6, 1.9, 0.1), (-1.8, 2.9, 0.07), (-2.6, 3.4, -0.2)], 0.08, C["rubber"], 3, 1)]
    extra += mat(GLOW, box((-0.3, 1.16, 1.5), (0.16, 0.03, 0.12), C["glow"], bevel=0))
    dust(metal, 0, 1.5)
    parts = mat(METAL, metal) + mat(FABRIC, soft) + extra
    ANCHORS["spore_collector"] = {"anchors": {"head": anchor(COLLECTOR_HEAD, (0, -1, 0)), "front": anchor((0, -4.5, 0), (0, -1, 0)), "jars": anchor((4.2, -0.5, 2.5), (1, 0, 0)), "lamp": anchor(c + V((0, 0, 2.2)))}, "colliders": [collider((0, -0.6, 3.4), (2.0, 2.8, 6.8)), collider((x0 - 0.1, -0.5, 1.8), (1.7, 3.5, 3.6)), slope((-0.6, 0, 4.4), (-3.4, 0, 0.9), 3.4, 0.3)], "note": "spore_collector_head stands with its origin at the anchor head and turns round the vertical axis, slowly, into the wind."}
    return shaded(parts, reach=1.1, shade=0.5, ground=0.03, smooth=35)


def spore_collector_head():
    """Turns on the column: one large funnel into the wind, two small ones, two filter sails behind, balance weight and a vane strip."""
    rng = random.Random(31)
    dark, steel, bone = C["metal_dark"], C["steel"], qt.BONE
    metal = [lathe([(0.34, 0), (0.5, 0.1), (0.5, 0.7), (0.3, 0.85), (0.2, 0.9)], dark, 9), rod((0, 0, 0.8), (0, 0, 4.2), 0.13, steel, 6), beam((0, -1.1, 1.3), (0, 2.3, 1.3), 0.2, dark, bevel=0)]
    soft = []

    def funnel(p, yaw, size, color):
        """Mouth to -Y; frilled lip on three hoops, neck bends down to the hub."""
        made = [lathe([(0.22, -1.5), (0.28, -0.9), (0.62, -0.25), (1.12, 0.1), (1.28, 0.12), (1.2, 0.0), (0.66, -0.4), (0.2, -0.95), (0, -1.0)], color, 11, [dark, color, color, color, o.worn(color), mix(color, C["soot"], 0.5), C["soot"], C["soot"], C["soot"]])]
        made.append(lathe([(0.66, -0.3), (0.74, -0.28), (0.74, -0.16), (0.68, -0.16)], dark, 11))
        for i in range(3):  # cross of wire in the mouth keeps the animals out
            a = i / 3 * math.pi
            made.append(rod((math.cos(a) * 1.18, math.sin(a) * 1.18, 0.07), (-math.cos(a) * 1.18, -math.sin(a) * 1.18, 0.07), 0.03, steel, 3))
        for ob in made:
            ob.data.transform(Matrix.Translation(p) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(80), 4, "X") @ Matrix.Scale(size, 4))
        return made

    metal += funnel((0, -1.9, 1.75), 0, 1.25, C["paint"]) + funnel((-1.35, -0.9, 2.9), 14, 0.72, bone) + funnel((1.25, -0.8, 3.1), -16, 0.66, bone)
    metal += [o.tube([(0, 0.0, 1.45), (0, 0.15, 1.1), (0, 0.05, 0.6)], 0.25, C["rubber"], 6, 2), o.tube([(-1.15, 0.0, 2.7), (-0.75, 0.3, 2.2), (-0.15, 0.25, 1.5)], 0.13, C["rubber"], 4, 2), o.tube([(1.05, 0.0, 2.9), (0.75, 0.35, 2.3), (0.15, 0.25, 1.5)], 0.13, C["rubber"], 4, 2), beam((-1.6, -0.1, 2.55), (1.5, -0.1, 2.75), 0.13, dark, bevel=0)]
    # filter sails: gauze in frames that spread like the blades of a fan, grey with spores at the lower edge
    for s, top in ((-1, 4.3), (1, 3.9)):
        foot, tip, end, low = V((0.15 * s, 0.9, 1.35)), V((0.9 * s, 1.5, top)), V((2.1 * s, 2.9, top - 0.9)), V((1.3 * s, 2.5, 1.3))
        for a, b in ((foot, tip), (tip, end), (end, low), (low, foot)):
            metal.append(rod(a, b, 0.055, steel, 4))
        rows = [[foot.lerp(tip, q * 0.94 + 0.03).lerp(low.lerp(end, q * 0.94 + 0.03), t) + V((0.3 * s * math.sin(math.pi * t) * math.sin(math.pi * q), 0.22 * math.sin(math.pi * q), 0)) for t in (0.04, 0.35, 0.68, 0.96)] for q in (1, 0.72, 0.36, 0)]
        soft.append(cloth(rows, 0.05, C["canvas"], lambda t, q: mix(mix(C["canvas"], (0.9, 0.9, 0.84), 0.35), rgb(116, 104, 72), clamp(t * 1.1 - 0.15 + rng.uniform(-0.08, 0.08)))))
    metal += [put(lathe([(0, -0.35), (0.3, -0.3), (0.34, 0.2), (0.12, 0.35)], C["paint"], 7), (0, 2.35, 1.3))[0], lathe([(0.1, 4.1), (0.2, 4.2), (0.14, 4.4), (0, 4.45)], C["paint"], 6)]
    soft.append(rag(V((0, 0.05, 4.3)), (0, 1, 0), 1.5, 0.5, rng, C["paint"], 3, (0.05, 0.6, 0.45)))
    return shaded(mat(METAL, metal) + mat(FABRIC, soft), reach=1.0, shade=0.45, smooth=38)


# ---------------------------------------------------------------- the hut below the fallen cap

def hill_hut():
    """A cap of the giant came down, one side stuck in the ground against a rock. Somebody put posts under the other side, wove walls between
    them and dries mushrooms here. 12 wide, 10 deep, 9 high, door 7 high."""
    rng = random.Random(36)
    roof = Cap(tilted((0, 0.5, 6.75), 23, 90, 0), 7.5, 6.9, gills=26, dome=0.2, umbo=0.05, drop=0.14, flesh=0.1, depth=0.09, inner=0.12, wave=0.04, tears=((212, 8, 0.28), (20, 9, 0.35), (100, 12, 0.3)), rows=5, under=2, tones=(rgb(74, 58, 48), rgb(120, 94, 68), rgb(160, 132, 94)), seed=6, green=0.42, curl=0.03)
    parts = [roof.build()] + roof.flakes(18, 1.6) + roof.veil(226, 250, 1.3, step=1.1) + roof.veil(300, 330, 1.5, step=1.1)
    wood, soft, metal, rock = [], [], [], []
    def under(x, y):
        """Lower side of the cap here; beside a tear the nearest skin towards the middle."""
        for t in (1, 0.94, 0.88, 0.8):
            hit = tree.ray_cast(V((x * t, y * t, -2)), UP, 30)
            if hit[0] is not None:
                return hit[0].z
        return 3.5

    tree = k._tree_of(parts[0])
    # rock that stopped the cap, and stones along the sunk side
    for x, y, z, size, seed in ((4.9, 4.6, 1.5, (4.8, 4.0, 4.8), 2), (1.4, 6.3, 0.9, (4.2, 2.6, 2.8), 3), (-2.6, 6.2, 0.8, (4.0, 2.6, 2.6), 5), (6.9, 1.3, 0.5, (2.2, 2.4, 2.0), 7), (-5.9, 4.9, 0.6, (2.6, 2.4, 2.2), 8)):
        rock.append(qt.stone((x, y, z), size, seed, (rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(0, 90)), 0.06, mix(C["rock"], C["rock_dark"], 0.2)))
    # plan of the wall: door between the third and the fourth post, looks to the front
    plan = [V((-4.9, 3.4, 0)), V((-5.3, 0.3, 0)), V((-4.3, -3.2, 0)), V((-1.25, -4.5, 0)), V((2.55, -4.5, 0)), V((4.9, -2.6, 0)), V((5.3, 0.6, 0)), V((3.4, 3.3, 0)), V((-0.8, 4.3, 0)), V((-4.9, 3.4, 0))]
    for i, p in enumerate(plan[:-1]):
        top = under(p.x, p.y)
        wood.append(pole([(*(p - UP * 0.5), 0.36), (*(p + UP * top * 0.5 + at(i * 70, 0.14)), 0.3), (*(p + UP * (top + 0.25)), 0.27)], tint(C["bark"], rng, 0.12), 6, i))
    for i in range(len(plan) - 1):
        a, b = plan[i], plan[i + 1]
        if i == 3:  # door
            wood += [pole([(*(a + V((-0.2, 0, 7.55))), 0.27), (*(b + V((0.2, 0, 7.65))), 0.25)], C["bark"], 6, 3)]
            for t in (0.3, 0.62):  # short struts above the lintel
                q = a.lerp(b, t)
                wood.append(pole([(q.x, q.y, 7.6, 0.14), (q.x, q.y, under(q.x, q.y) + 0.1, 0.13)], C["bark"], 4, t))
            continue
        # upright boards of split bark, ends uneven, window hole in one bay
        n = max(3, round((b - a).length / 0.95))
        for j in range(n):
            t0, t1 = (j + 0.06) / n, (j + 0.94) / n
            p, q = a.lerp(b, t0), a.lerp(b, t1)
            m = (p + q) / 2
            high = under(m.x, m.y) + 0.12
            c = tint(mix(OLD, C["canvas"], rng.choice((0.0, 0.12, 0.3))), rng, 0.14)
            cuts = ((-0.2, high),) if not (i == 1 and j in (1, 2)) else ((-0.2, 3.2), (5.3, high))
            for z0, z1 in cuts:
                wood.append(timber_board(p, q, z0, z1, 0.2, c, rng))
        for z, off in ((1.3, 0.2), (under(*((a + b) / 2).xy) * 0.72, 0.22)):  # withies hold the boards
            out = (b - a).cross(UP).normalized()
            out = out if out.dot((a + b) / 2) > 0 else -out
            wood.append(pole([(*(a + out * off + UP * z), 0.11), (*((a + b) / 2 + out * (off + 0.1) + UP * (z + 0.1)), 0.13), (*(b + out * off + UP * z), 0.1)], mix(C["canvas"], C["bark"], 0.5), 4, i))
    # window: round stick across, light behind
    a, b = plan[1], plan[2]
    w0, w1 = a.lerp(b, 1 / 4), a.lerp(b, 3 / 4)
    wood += [pole([(*(w0 + UP * 3.15), 0.13), (*(w1 + UP * 3.2), 0.13)], C["bark"], 4), pole([(*(w0 + UP * 5.3), 0.13), (*(w1 + UP * 5.35), 0.13)], C["bark"], 4), pole([(*(w0.lerp(w1, 0.5) + UP * 3.1), 0.09), (*(w0.lerp(w1, 0.45) + UP * 5.4), 0.09)], C["bark"], 4)]
    # door of planks stands open to the outside, hangs on rope
    hinge = plan[3] + V((0.3, -0.1, 0))
    door = [box((0.42 + 0.82 * j, 0, 3.55 + 0.06 * math.sin(j * 4)), (0.78, 0.2, 6.6 + 0.2 * math.sin(j * 7)), tint(OLD, rng, 0.14), (0, rng.uniform(-0.5, 0.5), 0), bevel=0.04) for j in range(4)] + [beam((0.1, -0.16, z0), (3.25, -0.16, z1), 0.3, C["bark"], depth=0.16, bevel=0) for z0, z1 in ((1.3, 1.25), (5.7, 5.8), (1.5, 5.5))]
    door.append(f.limb([(2.95, -0.3, 3.1, 0.09), (3.0, -0.5, 3.6, 0.1), (2.95, -0.3, 4.1, 0.09)], sides=5, steps=1, lobes=2))
    wood += put(door, hinge, yaw=-146)
    for z in (1.3, 5.75):
        soft.append(qt.lashing(plan[3] + V((0.1, -0.05, z)), (0, 0, 1), 0.44, 2, 0.1, 6))
    wood += [box((0.65, -5.3, 0.14), (4.4, 1.6, 0.42), mix(OLD, C["bark_dark"], 0.3), (0, 0, 2), bevel=0.08, crook=0.08, seed=5), box((0.7, -0.6, 0.02), (9.0, 7.0, 0.16), mix(C["earth"], C["bark_dark"], 0.5), bevel=0)]
    # inside: bed of moss sacks, shelf; hanging strings of caps catch the eye through the door
    wood += [box((-2.4, 2.1, 0.8), (4.2, 2.3, 0.3), OLD, bevel=0), *[pole([(x, y, -0.1, 0.16), (x, y, 0.85, 0.15)], C["bark"], 4) for x in (-4.2, -0.6) for y in (1.3, 2.9)]]
    soft.append(cloth([[(-4.4 + 1.3 * i, 1.0 + 0.75 * j, 1.15 + 0.16 * math.sin(i * 2 + j) + 0.12 * (j in (1, 2))) for i in range(4)] for j in range(4)], 0.16, mix(C["teal"], C["canvas"], 0.5), lambda t, s: mix(mix(C["teal"], C["canvas"], 0.5), C["rust"], 0.5 * (round(s * 3) % 2))))
    extra = jar_lamp((0.9, -1.4, under(0.9, -1.4) - 0.1), rng, 1.05, 1.3)
    # work place outside: split log on legs, tray, knife, strings of drying caps on a frame
    bx, by = -7.3, -5.6
    bench = [box((0, 0, 2.55), (4.6, 1.7, 0.3), OLD, (0, 1, 0), bevel=0.05, crook=0.06, seed=9)] + [pole([(x * 1.08, y * 1.2, -0.3, 0.2), (x, y, 2.5, 0.17)], tint(C["bark"], rng, 0.1), 5, x) for x in (-1.9, 1.9) for y in (-0.6, 0.6)]
    bench += [pole([(-2.2, 1.1, -0.4, 0.2), (-2.35, 1.15, 6.3, 0.14)], C["bark"], 5), pole([(2.1, 1.2, -0.4, 0.2), (2.3, 1.1, 6.0, 0.14)], C["bark"], 5), pole([(-2.9, 1.1, 5.9, 0.13), (2.9, 1.15, 5.65, 0.1)], C["bark"], 5)]
    bench += [lathe([(0.55, 2.72), (0.8, 2.78), (0.86, 3.05), (0.74, 2.98), (0, 2.86)], C["bark"], 8, [C["bark_dark"], C["bark"], OLD, C["bark"], C["bark_dark"]])]
    bench[-1].data.transform(Matrix.Translation((-1.1, 0, 0)))
    bench_metal = [make([(0.9, -0.3, 2.74), (1.9, -0.1, 2.74), (1.95, 0.05, 2.74), (1.0, 0.0, 2.74)], [(0, 1, 2, 3)], C["steel"], face_out=UP)]
    food, strings = [], []
    for p, s in (((-1.3, -0.2, 2.95), 0.32), ((-0.85, 0.2, 2.95), 0.28), ((0.35, 0.3, 2.72), 0.34), ((1.3, 0.45, 2.72), 0.26)):
        food.append(slice_(p, s, rng, flat_=True))
    for i, x in enumerate((-1.9, -1.15, -0.35, 0.5, 1.3, 1.95)):
        z0, l = 5.85 - 0.04 * i, rng.uniform(1.5, 2.7)
        strings.append(rod((x, 1.12, z0), (x + 0.05, 1.12, z0 - l), 0.03, C["rope"], 3))
        for j in range(int(l / 0.5)):
            food.append(slice_((x + 0.04, 1.12, z0 - 0.4 - 0.5 * j), rng.uniform(0.2, 0.33), rng))
    for group, ob in ((wood, bench), (metal, bench_metal), (soft, strings)):
        put(ob, (bx, by, 0), yaw=-16)
        group += ob
    put(food, (bx, by, 0), yaw=-16)
    parts += mat(CAP, food)
    # basket, water jar, smoke pipe from rocket sheet: the only metal, found and reused
    wood += put([lathe([(0.7, 0), (1.0, 1.1), (1.05, 1.5), (0.85, 1.42), (0, 1.0)], OLD, 9, [C["bark_dark"], C["bark"], OLD, C["bark"], C["bark_dark"]])], (4.6, -5.0, 0))
    for p, s in (((4.5, -4.8, 1.35), 0.42), ((4.9, -5.3, 1.3), 0.36), ((4.3, -5.4, 1.3), 0.3)):
        parts += mat(CAP, [slice_(p, s, rng, flat_=True)])
    q = roof.point(0.45, math.radians(25))
    metal += [o.tube([q - UP * 0.8, q + UP * 0.9, q + V((0.12, 0, 1.9))], 0.3, mix(C["metal"], C["rust"], 0.35), 7, 1), put(lathe([(0.62, -0.1), (0.1, 0.32), (0, 0.34), (0, 0.1)], C["rust"], 7), q + V((0.15, 0, 2.15)), roll=8)[0]]
    extra += jar_lamp(plan[4] + V((0.5, -0.6, 7.0)), rng, 0.95, 0.5)
    wood.append(pole([(*(plan[4] + UP * 6.7), 0.12), (*(plan[4] + V((0.65, -0.8, 7.05))), 0.08)], C["bark"], 4))
    for ob in flat(wood):
        ob["mat"] = TIMBER
    for a, r, h in ((150, 6.9, 1.6), (158, 7.6, 1.0), (28, 7.5, 1.3)):
        parts += small_bonnet(at(a, r), h, 0.42 * h ** 0.7, rng, UMBER, 7)
    parts += wood + mat(FABRIC, soft) + mat(METAL, metal) + rock + extra
    walls = [qt.solid((a + b) / 2 + UP * 3.4, ((b - a).length, 0.6, 6.8), Matrix.Rotation(math.atan2(b.y - a.y, b.x - a.x), 3, "Z")) for i, (a, b) in enumerate(zip(plan, plan[1:])) if i != 3]
    ANCHORS["hill_hut"] = {"anchors": {"door": anchor((0.65, -5.6, 0.3), (0, -1, 0)), "inside": anchor((0.8, -1, 0.1), (0, -1, 0)), "lamp_inside": anchor((0.9, -1.4, under(0.9, -1.4) - 2.3)), "lamp_door": anchor(plan[4] + V((0.5, -0.6, 5.9))), "bench": anchor((bx + 0.5, by - 1.9, 0), (0, 1, 0)), "smoke": anchor(q + UP * 2.6)},
                           "colliders": walls + [collider((-0.4, 6.2, 1.0), (7.5, 2.4, 2.2)), collider((4.9, 4.6, 1.9), (4.2, 3.6, 3.8)), slope(roof.point(0.9, math.radians(90)), roof.point(0.9, math.radians(270)), 11, 0.8), collider((bx, by, 1.4), (4.8, 1.9, 2.8), (0, -16, 0)), collider((0.7, -0.6, 0.02), (9, 7, 0.2), walk=True)], "note": "Front with the door looks to -Z. The roof can be landed on."}
    return shaded(parts, reach=1.5, shade=0.44, ground=0.03)


def timber_board(p, q, z0, z1, thick, color, rng):
    """Split bark between two points of the wall, upright, top and bottom uneven: 12 triangles."""
    out = (q - p).cross(UP).normalized() * thick / 2
    lift = [rng.uniform(-0.14, 0.14) if z0 > 0 else 0, rng.uniform(-0.1, 0.1)]
    verts = []
    for s in (-1, 1):
        verts += [p + out * s + UP * (z0 + lift[0]), q + out * s + UP * z0, q + out * s + UP * (z1 + lift[1]), p + out * s + UP * z1]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    low = mix(color, C["bark_dark"], 0.35)
    ob = make(verts, faces, color, [low, low, color, color] * 2)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def slice_(p, size, rng, flat_=False):
    """A cap cut for drying: half a mushroom, both sides, 12 triangles."""
    m = Matrix.Translation(p) @ Matrix.Rotation(rng.uniform(0, TAU), 4, "Z") @ (Matrix.Rotation(rng.uniform(-0.3, 0.3), 4, "X") if flat_ else Matrix.Rotation(math.pi / 2 + rng.uniform(-0.4, 0.4), 4, "X"))
    n = 7
    wob = [rng.uniform(0.72, 1.12) for _ in range(n)]
    rim = [m @ V((math.cos(i / n * TAU) * size * wob[i], math.sin(i / n * TAU) * size * 0.8 * wob[i], (-0.25 + 0.5 * (wob[i] - 0.9)) * size)) for i in range(n)]
    c0, c1 = rng.choice((UMBER[1], RUSTY[1], OCHRE[1])), PALE
    ob = make([m @ V((0, 0, 0.3 * size)), m @ V((0, 0, -0.1 * size))] + rim, [(0, 2 + i, 2 + (i + 1) % n) for i in range(n)] + [(1, 2 + (i + 1) % n, 2 + i) for i in range(n)], c0, [c0, mix(GILL_DEEP, GILL, 0.5)] + [c1] * n)
    return ob


# ---------------------------------------------------------------- standing stones between the fungi of the Mushroom Ring

# Roblox angle, distance, height, width, thickness, lean. They stand in the gaps of RING; free as there: 135 to 165 (entrance) and 275 to 318 (bouncer)
STONES = ((28.5, 14.9, 7.6, 2.3, 1.5, 4), (48, 15.6, 5.2, 2.0, 1.3, -7), (68, 15.2, 8.4, 2.6, 1.6, 3), (88, 15.3, 6.0, 2.1, 1.5, 9), (104, 15.5, 4.3, 1.9, 1.4, -4), (180, 15.5, 6.9, 2.3, 1.5, -6), (195.5, 15.5, 4.9, 2.0, 1.4, 11), (213.5, 15.4, 7.9, 2.5, 1.6, 2), (252, 15.4, 5.6, 2.1, 1.5, -9), (331, 15.4, 6.4, 2.2, 1.5, 5))


def spore_ring():
    """Ring of weathered stones, older than the fungi: 27 across, flat inside. One stone fell, the researchers measure why: tape, pegs, two lamps."""
    rng = random.Random(38)
    side = lambda a: 180 - a  # Roblox angle to Blender angle
    rocks, moss, soft, metal, extra, boxes = [], [], [], [], [], []

    def menhir(seed, high, wide, thick):
        """Slab with a broken shoulder; four rings of six points, worn edges, a seam of lichen."""
        r = random.Random(seed)
        n = 7
        rows = ((-0.9, 1.08), (0.1 * high, 1.0), (0.36 * high, r.uniform(0.8, 0.95)), (0.6 * high, r.uniform(0.84, 1.06)), (0.82 * high, r.uniform(0.66, 0.9)), (0.95 * high, r.uniform(0.42, 0.62)))
        verts, colors, faces = [], [], []
        shift = V((0, 0, 0))
        slant = r.choice((-1, 1)) * r.uniform(0.25, 0.6)
        corner = [r.uniform(0.74, 1.2) for _ in range(n)]
        notch = r.randrange(n)
        for i, (z, w) in enumerate(rows):
            shift += V((r.uniform(-0.16, 0.16), r.uniform(-0.08, 0.08), 0)) * (i > 0)
            for j in range(n):
                a = (j + 0.3 * (j % 2)) / n * TAU
                c, s = math.cos(a), math.sin(a)
                bite = 0.68 if j == notch and i in (3, 4) else 1
                own = corner[j] * r.uniform(0.9, 1.1) * bite
                p = V((c * wide / 2 * w * own, s * thick / 2 * (0.45 + 0.55 * w) * corner[(j + 3) % n] * bite, z + slant * c * wide * 0.5 * (i / 5) ** 2 + r.uniform(-0.16, 0.16) * (0 < i))) + shift
                verts.append(p)
                tone = mix(C["rock"], C["rock_dark"], clamp(0.3 + r.uniform(-0.25, 0.3) + 0.3 * (i % 2)))
                colors.append(mix(tone, C["earth"], 0.45 if i == 0 else 0.2 if i == 1 else 0))
        m = len(rows)
        verts.append(sum(verts[(m - 1) * n :], V()) / n + UP * 0.05 * high)
        colors.append(mix(C["rock"], C["rock_dark"], 0.1))
        for i in range(m - 1):
            for j in range(n):
                b = (j + 1) % n
                faces.append((i * n + j, i * n + b, (i + 1) * n + b, (i + 1) * n + j))
        faces += [((m - 1) * n + j, (m - 1) * n + (j + 1) % n, m * n) for j in range(n)]
        ob = make(verts, faces, C["rock"], colors)
        # groove marks, cut in by somebody: three short lines, no letters
        return ob

    for i, (a, r, high, wide, thick, lean) in enumerate(STONES):
        p = at(side(a), r)
        ob = menhir(i * 7 + 3, high, wide, thick)
        put(ob, p, yaw=side(a) - 90 + rng.uniform(-14, 14), pitch=lean, roll=rng.uniform(-4, 4))
        rocks.append(ob)
        boxes.append(collider(p + UP * high * 0.45, (wide, thick, high * 0.95), (0, side(a) - 90, 0)))
        # low fungi and a cushion of mycelium at its lee side
        foot = p + at(side(a) + 180, thick * 0.55 + 0.3)
        for q in range(2 if i % 2 else 3):
            moss += small_bonnet(foot + at(side(a) + 90, -0.9 + 0.75 * q + rng.uniform(-0.2, 0.2)), rng.uniform(0.5, 1.25), rng.uniform(0.25, 0.42), rng, (UMBER, SLATE, RUSTY)[(i + q) % 3], 6)
        if i in (2, 5, 7):  # shelves on the stone
            for q in range(3):
                h = high * (0.3 + 0.17 * q)
                cap = Cap(tilted(p + UP * h + at(side(a) + 180, thick * 0.3), 8, side(a) + 180, side(a) + 180 + 24 * (q - 1)), 1.25 - 0.2 * q, 1.1 - 0.15 * q, gills=6, sector=88, dome=0.25, drop=0.1, flesh=0.25, depth=0.1, inner=0.2, rows=2, under=1, tones=TEALED if i == 5 else UMBER, seed=i * 3 + q, green=0.2)
                moss.append(cap.build())
                moss += lit_gills(cap, 1, -40, 40, width=0.03)
    # the fallen one: lies outward of its hole beside the entrance, cracked in two
    for dx, high, seed, yaw, z in ((0.0, 4.4, 51, 0, 0.55), (4.9, 2.7, 53, 9, 0.45)):
        ob = menhir(seed, high, 2.4, 1.5)
        put(ob, (0, 0, 0), pitch=90)
        put(ob, at(side(118.5), 15.3) + at(side(118.5) + 62 + yaw, dx - 1.5) + UP * z, yaw=side(118.5) + 152 + yaw)
        rocks.append(ob)
    boxes.append(collider(at(side(118.5), 15.3) + at(side(118.5) + 62, 2.2) + UP * 0.6, (7.6, 2.2, 1.5), (0, side(118.5) + 62, 0)))
    # tape of the researchers: pegs with a sagging orange band from stone to stone, marks every stride
    line = [at(side(a), r) for a, r in ((60, 14.2), (76, 13.7), (92, 13.9), (108, 14.0))]
    tape = []
    for a, b in zip(line, line[1:]):
        for s in (0, 1):
            pass
        m = (a + b) / 2
        pts = [a + UP * 1.7, m + UP * 1.45, b + UP * 1.7]
        for q, r_ in zip(pts, pts[1:]):
            for d in (1, -1):
                n = (r_ - q).cross(UP).normalized() * d
                v = [q + UP * 0.09 + n * 0.012, r_ + UP * 0.09 + n * 0.012, r_ - UP * 0.09 + n * 0.012, q - UP * 0.09 + n * 0.012]
                tape.append(make(v, [(0, 1, 2, 3)], C["paint"], [C["paint"], mix(C["paint"], C["canvas"], 0.5), mix(C["paint"], C["canvas"], 0.5), C["paint"]], face_out=n))
    soft += tape
    for p in line:
        metal += [rod(p - UP * 0.5, p + UP * 1.95, 0.07, C["steel"], 4), rod(p + UP * 1.95, p + UP * 2.15, 0.1, C["paint"], 4)]
    for a, r, yaw in ((36, 15.9, 20), (219, 16.0, -30)):  # lamps on short stakes, cable between lamp and battery
        p = at(side(a), r)
        inward_ = side(a) + 180
        head = [box((0, 0, 0), (1.0, 0.45, 0.7), C["metal"], bevel=0.05, edge=True), box((0, 0.3, 0), (0.7, 0.16, 0.5), C["metal_dark"], bevel=0)] + mat(GLOW, make([(-0.4, -0.24, -0.25), (0.4, -0.24, -0.25), (0.4, -0.24, 0.25), (-0.4, -0.24, 0.25)], [(0, 1, 2, 3)], mix(C["lamp"], (1, 1, 0.92), 0.3), face_out=(0, -1, 0)))
        put(head, p + UP * 3.1, yaw=inward_ + 90, pitch=14)
        metal += [q for q in head if "mat" not in q] + [rod(p - UP * 0.5, p + UP * 2.8, 0.09, C["metal_dark"], 5), box(p + at(side(a) + 80, 0.8) + UP * 0.35, (0.9, 0.6, 0.7), C["olive"], (0, 0, yaw), bevel=0.05), o.tube([p + UP * 2.7, p + at(side(a) + 50, 0.35) + UP * 1.4, p + at(side(a) + 80, 0.8) + UP * 0.7], 0.05, C["rubber"], 3, 1)]
        extra += [q for q in head if "mat" in q]
    parts = mat(STONE, rocks) + moss + mat(FABRIC, soft) + mat(METAL, metal) + extra
    ANCHORS["spore_ring"] = {"anchors": {"entrance": anchor(at(side(150), 15), at(side(150), 1)), "middle": anchor((0, 0, 0)), "lamp_1": anchor(at(side(36), 15.4, 3.1), at(side(36) + 180, 1)), "lamp_2": anchor(at(side(219), 15.5, 3.1), at(side(219) + 180, 1)), "fallen": anchor(at(side(118.5), 13.5), at(side(118.5) + 180, 1))}, "colliders": boxes, "note": "Yaw 0 on the same middle as the fungi of ring_places(): the stones fill their gaps. Entrance at 150 degrees, bouncer BM-02 at 297 stay free. Needs flat ground up to radius 16.5."}
    return shaded(parts, reach=1.6, shade=0.5, ground=0.03, smooth=30)


# ---------------------------------------------------------------- table and pictures

BUILD = {
    "mycel_giant": (mycel_giant, ["stem", "cap_low", "cap_top", "timber", "fabric", "glow", "metal"]),
    "mycel_giant_far": (mycel_giant_far, ["far"]),
    **{name: (function, ["flesh", "glow"]) for name, function in (("ring_parasol", ring_parasol), ("ring_inkcap", ring_inkcap), ("ring_funnel", ring_funnel), ("ring_fallen", ring_fallen), ("ring_young", ring_young))},
    "pinwheel_tower": (pinwheel_tower, ["metal", "fabric", "glow", "stone"]),
    "pinwheel_tower_rotor": (pinwheel_tower_rotor, ["metal", "fabric"]),
    "crown_nest": (crown_nest, ["timber", "shell", "lining"]),
    "mycel_tall_a": (mycel_tall_a, ["stem", "cap", "glow"]),
    "mycel_tall_a_far": (mycel_tall_a_far, ["far"]),
    "mycel_tall_b": (mycel_tall_b, ["stem", "cap", "glow"]),
    "mycel_tall_c": (mycel_tall_c, ["stem", "cap", "glow", "water"]),
    "mycel_cluster_a": (mycel_cluster_a, ["cap", "glow"]),
    "mycel_cluster_b": (mycel_cluster_b, ["cap"]),
    "mycel_wall": (mycel_wall, ["cap", "glow"]),
    "spore_gate": (spore_gate, ["stem", "stone", "cap", "glass", "metal", "timber", "fabric", "glow"]),
    "spore_collector": (spore_collector, ["metal", "fabric", "glass", "glow"]),
    "spore_collector_head": (spore_collector_head, ["metal", "fabric"]),
    "hill_hut": (hill_hut, ["cap", "timber", "fabric", "metal", "stone", "glow"]),
    "spore_ring": (spore_ring, ["stone", "cap", "fabric", "metal", "glow"]),
}
VIEWS = {
    "mycel_giant": {"far": ((60, -245, -70), (-6, 0, 36), 50), "black": ((60, -245, -70), (-6, 0, 36), 50), "blackside": ((-250, -60, -70), (0, 0, 36), 50), "path": ((27, -40, 5), (-4, 0, 36), 17), "foot": ((-7, -30, 5), (0, 0, 10), 24), "hollow": ((-2.5, -19, 5), (-0.5, -6, 4.5), 22), "under": ((-30, -12, 5), (-10, 2, 44), 17),
                    "deck": ((-24, -1.5, 45), (-46, 1, 41), 18), "arm": ((-62, -34, 30), (-20, 0, 42), 24), "look": ((5, -19, 65), (18, 0, 61), 18), "way": ((15, -18, 12), (8, 12, 25), 18), "right": ((72, -34, 20), (4, 0, 42), 24), "above": ((70, -95, 120), (0, 0, 55), 34), "back": ((40, 75, 10), (0, 0, 42), 22)},
}
VIEWS["crown_nest"] = {"front": ((5, -19, 5), (0, 0, 1), 26), "high": ((-10, -15, 13), (0, 0, 0.5), 26), "inside": ((0.5, -6.5, 5), (0, 2, 0.6), 18)}
VIEWS["pinwheel_tower"] = {"front": ((11, -26, 5), (0, 0, 7.6), 26), "side": ((-24, -9, 5), (0, 1, 7.6), 26), "back": ((15, 20, 5), (0, 1, 7.6), 26), "station": ((1.5, -8, 5), (0, 0, 3.2), 26), "black": ((60, -110, 5), (0, 0, 8), 110)}
VIEWS["mycel_giant_far"] = {key: VIEWS["mycel_giant"][key] for key in ("far", "black", "blackside")}
VIEWS["spore_gate"] = {"front": ((7, -24, 5), (0, 0, 7.5), 26), "left": ((-17, -17, 5), (0, 0, 7.5), 26), "near": ((3, -9.5, 5), (7.5, -1, 5.5), 22), "through": ((0, 9, 5), (1, -4, 6), 20)}
VIEWS["spore_collector"] = {"front": ((6, -13, 5), (0, 0, 5.6), 28), "jars": ((9, -5, 4.5), (1, 0, 3.5), 28), "cloth": ((-10, -6, 5), (0, 0, 5.0), 28), "back": ((-5, 13, 5), (0, 0, 5.6), 28)}
VIEWS["hill_hut"] = {"front": ((9, -21, 5), (-1, 0, 4.4), 28), "left": ((-17, -12, 5), (-1, 0, 4.2), 28), "door": ((2.5, -11.5, 5), (-0.6, 0, 3.6), 22), "right": ((18, -5, 5), (0, 0, 4.2), 28), "back": ((8, 19, 6), (0, 0, 4.2), 28), "bench": ((-5, -12, 5), (-6.2, -5, 3), 26)}
VIEWS["spore_ring"] = {"enter": ((-20, 11, 5), (4, -2, 3), 18), "inside": ((0, 2, 5), (9, -12, 3.2), 18), "other": ((1, 3, 5), (-9, 10, 3), 18), "above": ((-24, -26, 24), (0, 0, 0), 24)}
VIEWS["mycel_wall"] = {"front": ((3, -11, 4), (0, 0, 3.6), 30), "side": ((-8, -6, 3), (0, -1, 3.6), 30)}
VIEWS["mycel_cluster_a"] = VIEWS["mycel_cluster_b"] = {"front": ((1.5, -6.5, 4), (0, 0, 0.9), 30), "low": ((-3.5, -4.5, 1.2), (0, 0, 0.9), 30)}
GROUND = {"mycel_giant": giant_ground, "mycel_giant_far": giant_ground}
FIGURES = {"mycel_giant": [(3, -23, 0), (-44, 2, DECK), (*(at(-6, 16) + UP * LOOK),), (*(giant_way()[0][2] + UP * 0.45),), (-21, -14, 0)]}
SIZE = {"mycel_giant": (1000, 900)}
FIGURES |= {"spore_gate": [(-1.5, -4, 0)], "hill_hut": [(4.5, -7.5, 0)], "spore_ring": [(2, -6, 0)], "mycel_wall": [(5.5, -1, 0)], "mycel_cluster_a": [(3.4, 1, 0)], "mycel_cluster_b": [(3.4, 1, 0)], "spore_collector": [(5.2, 2.5, 0)]}
MODES = {"black", "blackside"}


COMPANION = {"pinwheel_tower": ("pinwheel_tower_rotor", WHEEL_HUB), "spore_collector": ("spore_collector_head", COLLECTOR_HEAD)}


def cliff(name):
    """Only for the pictures: rock behind what is meant to stand in a wall."""
    verts, faces, colors, n, m = [], [], [], 44, 26
    for i in range(m + 1):
        for j in range(n + 1):
            x, z = -22 + j, -1 + i
            verts.append(V((x, (2.0 if name == "spore_gate" else 0.1) + 1.0 * noise.noise(V((x * 0.16, z * 0.11, 1))) + 0.5 * noise.noise(V((x * 0.5, z * 0.4, 5))), z)))
            colors.append(mix(C["rock"], C["rock_dark"], clamp(0.5 + noise.noise(V((x * 0.1, z * 0.6, 3))))))
    for i in range(m):
        for j in range(n):
            x, z = -21.5 + j, -0.5 + i
            if name == "spore_gate" and (x / (GATE_HALF + 2)) ** 2 + (max(z - 1.8, 0) / (GATE_HIGH + 0.2)) ** 2 < 1:
                continue
            faces.append((i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j))
    ob = make(verts, faces, C["rock"], colors, face_out=(0, -1, 0))
    ob["look"] = "rock"


BACKDROP = {"spore_gate", "mycel_wall"}


def look(name, mode):
    m = bpy.data.materials.new("Look")
    m.use_nodes = True
    m.use_backface_culling = True
    tree, shader = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    kind = name.split("_")[0]
    shader.inputs["Roughness"].default_value = 0.5 if kind == "metal" else 0.85
    if mode == "black" and name != "Floor":
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
        shader.inputs["Specular IOR Level"].default_value = 0
    elif name == "Floor":
        shader.inputs["Base Color"].default_value = (0.055, 0.06, 0.06, 1) if bpy.data.objects.get("mycel_giant_stem") or bpy.data.objects.get("mycel_giant_far") else (0.11, 0.15, 0.06, 1)
    elif mode == "clay":
        shader.inputs["Base Color"].default_value = (0.5, 0.48, 0.46, 1)
    else:
        node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
        node.layer_name = "Col"
        gamma.inputs[1].default_value = 2.2
        tree.links.new(node.outputs[0], gamma.inputs[0])
        out = gamma.outputs[0]
        if kind in ("stone", "rock"):  # Studio tints the rock to slate
            grey = tree.nodes.new("ShaderNodeMix")
            grey.data_type, grey.blend_type = "RGBA", "MULTIPLY"
            grey.inputs[0].default_value = 1
            grey.inputs[7].default_value = (0.42, 0.52, 0.66, 1)
            tree.links.new(out, grey.inputs[6])
            out = grey.outputs[2]
        tree.links.new(out, shader.inputs["Base Color"])
        if kind == "glow":
            tree.links.new(out, shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.1
    return m


def shoot(name, pieces, folder, only=None, clay=True, extra=()):
    """`extra`: objects that already stand in the scene under other names (the turning head)."""
    points = [v.co for ob in pieces.values() for v in list(ob.data.vertices)[::5]]
    high = max(p.z for p in points)
    wide = max(max(abs(p.x) for p in points), max(abs(p.y) for p in points))
    big = max(wide, high * 0.6)
    views = VIEWS.get(name) or ({"front": ((big * 0.9 + 1, -big * 2.4 - 3, 4.5), (0.4, 0, high * 0.47), 34), "low": ((-big * 1.5 - 1, -big * 1.7 - 2, 2.2), (0, 0, high * 0.5), 34), "back": ((big * 1.3, big * 2 + 3, 4.5), (0, 0, high * 0.47), 34)} if name.startswith("ring_") else {"front": ((wide * 1.3 + 5, -wide * 2.4 - 8, 5), (0, 0, high * 0.47), 30), "side": ((-wide * 2.4 - 7, -wide * 1.5 - 6, 5), (0, 0, high * 0.47), 30), "back": ((wide * 1.6 + 5, wide * 2.4 + 8, 5), (0, 0, high * 0.47), 30)})
    qv.scene_for(pieces, GROUND.get(name) or (lambda x, y: 0.0), FIGURES.get(name, [(wide + 2.2, -1, 0)]))
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = SIZE.get(name, (900, 720))
    meshes = [(ob, next((m for m, p in pieces.items() if p == ob), ob.get("look") or ob.name.split(".")[0])) for ob in bpy.data.objects if ob.type == "MESH"]
    for ob, kind in meshes:
        if kind.startswith("Dummy"):
            recolor(ob, lambda p, c: (0.75, 0.6, 0.45) if p.z > 4 else (0.25, 0.35, 0.5))
    first = True
    for key, (eye, goal, lens) in views.items():
        if only and key not in only:
            continue
        for mode in ["black"] if key in MODES else ["color", "clay"] if clay and first and not only else ["color"]:
            for ob, kind in meshes:
                ob.data.materials.clear()
                ob.data.materials.append(look(kind, mode))
                ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
            scene.camera.data.lens = lens
            scene.camera.location = eye
            scene.camera.rotation_euler = (V(goal) - V(eye)).to_track_quat("-Z", "Y").to_euler()
            sky = scene.world.node_tree.nodes["Background"].inputs[0]
            sky.default_value = (1, 1, 1, 1) if mode == "black" else (0.5, 0.66, 0.8, 1)
            scene.render.filepath = str(folder / f"{name}_{key}{'_clay' if mode == 'clay' else ''}.png")
            bpy.ops.render.render(write_still=True)
        first = False


def ring_scene(folder):
    """The whole catch spot as the list places it, on grass."""
    meshes = {}
    k.reset()
    for name in sorted({row[0] for row in RING}):
        meshes[name] = BUILD[name][0]()
    for name, x, z, yaw, size in ring_places(0, 0):
        for m, ob in meshes[name].items():
            new = bpy.data.objects.new(f"At_{name}", ob.data.copy())
            bpy.context.collection.objects.link(new)
            new["look"], new.location, new.rotation_euler, new.scale = m, (-x, z, 0), (0, 0, math.radians(yaw)), (size,) * 3
    for pieces in meshes.values():
        for ob in pieces.values():
            bpy.data.objects.remove(ob)
    for m, ob in spore_ring().items():
        ob["look"] = m
    VIEWS["scene_ring"] = {"enter": ((17, 11, 5), (-6, -3, 2.4), 20), "above": ((26, 24, 24), (0, 0, 0), 30), "inside": ((2, 4, 5), (-10, -4, 3), 20)}
    FIGURES["scene_ring"] = [(4, 0, 0)]
    marker = k._object("None", bmesh.new(), (0, 0, 0))
    marker.data.from_pydata([(0, 0, 0), (1, 0, 9), (0, 1, 0)], [], [])
    shoot("scene_ring", {"none": marker}, folder, clay=False)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    file = Path(__file__).resolve().parents[2] / "world" / "anchors" / "hill.json"
    only = next((a[7:].split(",") for a in arguments if a.startswith("--view=")), None)
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
        if name == "scene_ring":
            ring_scene(folder)
            continue
        k.reset()
        function, kinds = BUILD[name]
        pieces = function(True) if name == "mycel_giant" and "--quick" in arguments else function()
        if set(pieces) != set(kinds):
            print("ERROR pieces of", name, sorted(pieces))
        counts = {}
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}" if m != "far" else name
            k.export(ob, folder / f"{ob.name}.json", {"material": ROBLOX[m.split("_")[0]]})
            counts[m] = len(ob.data.loop_triangles)
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        low, high = ([fn(p[i] for p in points) for i in range(3)] for fn in (min, max))
        print("TOTAL", name, sum(counts.values()), counts, "low", [round(v, 1) for v in low], "high", [round(v, 1) for v in high])
        if name in ANCHORS and "--quick" not in arguments:
            entry = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "triangles": counts, **ANCHORS[name]}
            print("COLLIDERS", name, len(entry["colliders"]))
            file.parent.mkdir(parents=True, exist_ok=True)
            known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
            known[name] = entry
            file.write_text(json.dumps(known, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")
        if "--dry" not in arguments:
            if name in BACKDROP:
                cliff(name)
            if name in COMPANION:  # the turning part stands in its place on the pictures
                other, place = COMPANION[name]
                for m, ob in BUILD[other][0]().items():
                    ob["look"], ob.location = m, place
            shoot(name, pieces, folder, only, clay="--quick" not in arguments)


if __name__ == "__main__":
    main()
