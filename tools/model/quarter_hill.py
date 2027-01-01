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
ROBLOX = {"stem": "Wood", "cap": "SmoothPlastic", "timber": "Wood", "fabric": "Fabric", "metal": "Metal", "stone": "Slate", "glow": "Neon", "far": "SmoothPlastic", "rock": "Slate"}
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
        q = self.seed * 2.1
        z = self.dome * (1 - t ** (1.3 if self.sector else 1.9)) + self.umbo * math.exp(-((t / 0.2) ** 2)) - self.drop * t**5
        z += self.wave * t * t * (math.sin(self.waves * a + q) + 0.5 * math.sin((2 * self.waves + 1) * a - q))
        z += self.curl * t**4 * max(noise.noise(V((math.cos(a) * 1.3, math.sin(a) * 1.3, q))), 0) * 2
        if self.zones:
            z += 0.016 * self.reach * math.cos(t * self.zones * TAU) * t
        return z * (1 - self.flat_top) + self.flat_top * self.dome * 0.5 * (1 - t**6)

    def body(self, t):
        return self.edge + self.flesh * (1 - t) ** 1.4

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
    """Flat summit of the plan (radius 30), then the mountain falls away."""
    r = math.hypot(x, y)
    return -max(r - 31, 0) * 1.25 if r < 90 else -73.75


def giant_line(points):
    return [(*at(a, r, z), w) for a, r, z, w in points]


def stem_reach(z):
    """Outer radius of the living stem, without its ribs."""
    return qt.lerp_table([(0, 11.2), (4, 9.6), (10, 8.6), (20, 7.8), (30, 7.3), (40, 6.9), (52, 6.2), (62, 5.6), (72, 5.4)], z)


def giant_way():
    """Corners of the way: two runs, each with one slope."""
    runs = []
    for (a0, a1), (z0, z1), n, first in ((TURN_A, (0.1, DECK), 7, 21.5), (TURN_B, (DECK, LOOK), 5, None)):
        pts = []
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            z = z0 + (z1 - z0) * i / n
            r = stem_reach(z) + 4.3
            if first:
                r += (first - 15.5) * max(1 - i / 2, 0) + 2.4 * math.exp(-(((a - 44) / 32) ** 2))  # round the dead stipe
            pts.append(at(a, r, 0))
        far = [0.0]
        for a, b in zip(pts, pts[1:]):
            far.append(far[-1] + (b - a).length)
        for p, d in zip(pts, far):
            p.z = z0 + (z1 - z0) * d / far[-1]
        runs.append(pts)
    return runs


def giant_caps():
    """All caps of the giant with their places. Angles in the cap frame: 0 = the way it looks to."""
    caps = {}
    caps["top"] = Cap(tilted((2.5, 1, 68.5), 11, 214, 0), 33, 29, gills=70, dome=0.2, umbo=0.06, drop=0.13, flesh=0.085, depth=0.08, inner=0.15, wave=0.05, waves=3, edge=0.018,
                      tears=((238, 7, 0.44), (262, 4, 0.2), (18, 6, 0.3), (52, 9, 0.5), (118, 5, 0.25), (176, 7, 0.4), (318, 5, 0.22)), rows=8, under=5, tones=UMBER, seed=3, green=0.2, curl=0.05)
    caps["crown"] = Cap(tilted((-11.5, 4.5, 81.5), 15, 190, 0), 14.5, 13, gills=32, dome=0.3, umbo=0.12, drop=0.16, flesh=0.1, depth=0.09, inner=0.18, wave=0.06, tears=((200, 11, 0.4), (80, 8, 0.25), (292, 9, 0.35)), rows=5, under=3, tones=SLATE, seed=5, green=0.16)
    caps["north"] = Cap(tilted(at(122, 3, 52.5), 9, 122, 122), 21, 17, gills=32, sector=84, dome=0.18, drop=0.1, flesh=0.18, depth=0.08, inner=0.14, wave=0.05, tears=((20, 6, 0.34), (-46, 9, 0.4)), rows=6, under=4, tones=SLATE, seed=11, zones=3, green=0.24)
    caps["deck"] = Cap(tilted((-36.5, 0, 37.0), 3, 250, 0), 15.5, 14.5, gills=44, dome=0.1, drop=0.1, flesh=0.17, depth=0.11, inner=0.2, wave=0.03, waves=3, tears=((75, 9, 0.3), (250, 8, 0.36), (290, 6, 0.2)), rows=5, under=4, tones=TEALED, seed=14, green=0.25, flat_top=0.7)
    caps["front_low"] = Cap(tilted(at(-118, 5.5, 12.5), 8, -118, -118), 15, 12.5, gills=24, sector=100, dome=0.24, drop=0.12, flesh=0.24, depth=0.09, inner=0.15, tears=((28, 8, 0.3),), rows=6, under=3, tones=TEALED, seed=17, zones=3, green=0.34)
    caps["front_mid"] = Cap(tilted(at(-100, 4, 25), 9, -100, -100), 20, 15.5, gills=30, sector=102, dome=0.2, drop=0.12, flesh=0.2, depth=0.085, inner=0.15, tears=((-30, 7, 0.38), (14, 4, 0.2)), rows=6, under=3, tones=UMBER, seed=19, zones=4, green=0.22)
    caps["back"] = Cap(tilted(at(2, 4, 34.5), 7, 2, 2), 18, 14, gills=24, sector=84, dome=0.2, drop=0.1, flesh=0.2, depth=0.08, inner=0.15, tears=((-24, 9, 0.4),), rows=4, under=3, tones=TEALED, seed=27, zones=2, green=0.28)
    caps["look"] = Cap(tilted(at(20, 3, 56.0), 4, 0, 20), 20, 12, gills=22, sector=62, dome=0.08, drop=0.08, flesh=0.18, depth=0.09, inner=0.15, tears=((30, 9, 0.4),), rows=4, under=3, tones=ASHEN, seed=29, zones=2, green=0.0, dead=0.45)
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
    for i, (a, far, w) in enumerate(((-112, 27, 1.5), (-140, 24, 1.25), (-168, 29, 1.7), (163, 25, 1.2), (138, 29, 1.6), (112, 25, 1.25), (84, 28, 1.5), (58, 25, 1.2), (34, 29, 1.7), (8, 26, 1.35), (-20, 22, 1.0))):
        bend = (1 if i % 2 else -1) * rng.uniform(6, 14)
        high = rng.uniform(7, 13)
        pts = [(a - bend * 0.3, 8.0, high, w * 0.6), (a, 10.4, high * 0.45, w * 0.95), (a + bend * 0.3, 13.5, high * 0.14 + 0.5, w), (a + bend * 0.9, 18, 0.35, w * 0.82), (a + bend * 0.6, far - 3, 0.1, w * 0.55), (a + bend, far, -1.2, w * 0.3)]
        wood.append(f.limb(giant_line(pts), sides=9, steps=5, lobes=2, depth=0.12, twist=0.1, seed=a, flat=1.1))
        side = -1 if bend > 0 else 1
        fork = [(a + bend * 0.5, 14.5, 0.9, w * 0.7), (a + bend * 0.5 + side * 9, 18.5, 0.25, w * 0.5), (a + bend * 0.5 + side * 13, 22.5, 0.05, w * 0.38), (a + bend * 0.5 + side * 12, 26, -1.0, w * 0.2)]
        wood.append(f.limb(giant_line(fork), sides=7, steps=4, lobes=2, depth=0.1, seed=a + 1))
    body = k.fuse(wood, voxel=0.5 if quick else 0.32, triangles=4200 if quick else 5300, smooth=1, name="Stem")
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
    for i in range(9):  # splinters
        q = i / 9 * 360
        foot = p + at(q, 1.5, -1.6)
        tall = (6.5 if i in (2, 3) else 4.4 if i in (1, 4) else 2.4) * rng.uniform(0.8, 1.15)
        parts.append(mat(STEM, k.tube([(*foot, 0.95), (*(foot + UP * tall * 0.5 + at(q, 0.25)), 0.62), (*(foot + UP * tall + at(q + 40, 0.7)), 0.05)], mix(DEAD, DEAD_DARK, rng.uniform(0.1, 0.5)), sides=5, steps=1))[0])
    place = tilted(at(a, r - 0.6, z - 3.5), 14, 62, 0)
    bones, _ = ribs(place, 19, 28, -98, 132, 0.1, rng, dome=0.2, inner=0.08, whole=0.4)
    parts += bones
    left = Cap(place, 18.4, gills=22, sector=50, dome=0.2, drop=0.04, flesh=0.012, depth=0.02, inner=0.2, edge=0.012, tears=((-22, 8, 0.45), (12, 6, 0.3), (38, 6, 0.4)), rows=4, under=2, tones=ASHEN, seed=41, green=-0.1, dead=0.9)
    left.m = place @ Matrix.Rotation(math.radians(82), 4, "Z")
    parts.append(left.build("cap_top"))
    parts += left.veil(-34, -6, 6.5, "cap_top", DEAD) + left.veil(14, 34, 4.5, "cap_top", DEAD)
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
    parts.append(caps["top"].scales(58, 3.0, "cap_top"))
    parts.append(caps["crown"].scales(16, 1.9, "cap_top"))
    for a0, a1, long in ((196, 224, 6.5), (243, 258, 5.0), (272, 300, 7.5), (326, 344, 4.5), (28, 43, 6.0), (74, 104, 6.5), (132, 160, 7.0)):
        parts += caps["top"].veil(a0, a1, long, "cap_top")
    for a0, a1, long in ((214, 250, 3.8), (305, 335, 2.6), (20, 60, 3.0)):
        parts += caps["crown"].veil(a0, a1, long, "cap_top")
    for name, a0, a1, long in (("north", -32, -6, 5.5), ("north", 34, 56, 4.0), ("deck", 262, 285, 3.4), ("deck", 86, 118, 4.0), ("deck", 205, 232, 3.0), ("front_mid", -14, 10, 3.6), ("front_mid", 24, 50, 2.6)):
        parts += caps[name].veil(a0, a1, long, "cap_low" if name in GIANT_LOW else "cap_top")
    parts += giant_dead(rng)
    # the old veil below the top cap and round the arm of the deck
    parts.append(skirt((1.2, 0.6, 65.5), (0.1, 0.05, 1), 5.4, 5.4, 5, cols=15, flare=0.62, name="cap_top"))
    parts.append(skirt((-27.5, 0, 34.6), (-1, 0, 0.35), 2.5, 2.6, 9, cols=11, flare=0.8, name="cap_low"))
    # light on few gills only
    parts += caps["top"].glow(9, 200, 330) + caps["front_mid"].glow(3, -60, 60) + caps["deck"].glow(4, 200, 330) + caps["front_low"].glow(2, -50, 50) + caps["north"].glow(3, -50, 50)
    parts += giant_build(tree, caps, rng)
    return shaded(parts, reach=7.0, shade=0.52)


def jar_lamp(p, rng, size=1.0, cord=1.2, post=None):
    """Lamp of this quarter: luminous spores in an old sample jar, bark lid, held by a net of cord."""
    p = V(p)
    top = p - UP * cord
    out = mat(FABRIC, [rod(p, top, 0.06 * size, C["rope"], 3)])
    r = 0.42 * size
    out += mat(TIMBER, put(lathe([(0.1 * size, 0.2 * size), (r * 1.15, 0.02), (r * 1.1, -0.2 * size)], C["bark"], 7, [OLD, C["bark"], C["bark_dark"]]), top))
    out += mat(GLOW, put(lathe([(0, -1.25 * size), (r * 0.8, -1.2 * size), (r, -0.95 * size), (r, -0.45 * size), (r * 0.8, -0.18 * size)], C["glow"], 6, [C["glow"], C["glow"], mix(C["glow"], C["teal"], 0.1), mix(C["glow"], C["teal"], 0.45), mix(C["teal"], C["teal_deep"], 0.4)]), top))
    for i in range(3):
        d = at(120 * i + rng.uniform(0, 40), 1)
        out += mat(FABRIC, k.tube([(*(top + d * r * 1.1 - UP * 0.15 * size), 0.045 * size), (*(top + d * r * 1.12 - UP * 0.75 * size), 0.05 * size), (*(top - UP * 1.3 * size), 0.05 * size)], C["rope"], sides=3, steps=1))
    return out


def rope_rail(points, rng, high=3.5, lean=0.25, out=None, sink=0.9, ropes=(1.0, 0.52)):
    """Crooked posts with two ropes along points on the floor."""
    parts, tops = [], []
    for i, p in enumerate(points):
        p = V(p)
        q = p + V((rng.uniform(-lean, lean), rng.uniform(-lean, lean), high * rng.uniform(0.94, 1.1)))
        parts.append(mat(TIMBER, f.limb([(*(p - UP * sink), 0.24), (*p.lerp(q, 0.5), 0.19), (*q, 0.15)], sides=5, steps=1, lobes=2, depth=0.12, seed=i * 1.3))[0])
        tops.append((p, q))
    for (p0, q0), (p1, q1) in zip(tops, tops[1:]):
        for t in ropes:
            h = t * 0.93
            parts.append(mat(FABRIC, hang(p0.lerp(q0, h), p1.lerp(q1, h), rng.uniform(0.12, 0.35), 0.1 if t == ropes[0] else 0.08, C["rope"], 3, 3 if t == ropes[0] else 2))[0])
    return parts


def young(p, high, reach, lean, rng, tones=UMBER, seed=1, closed=0.0, kind="cap_low", gills=14):
    """Young parasol: stipe with a bulb, cap still bell-shaped."""
    p = V(p)
    d = at(lean, 1)
    top = p + UP * high + d * high * 0.16
    stipe = f.limb([(*(p - UP * 0.6), 0.16 * high ** 0.8), (*(p + UP * high * 0.12), 0.15 * high ** 0.8), (*(p + UP * high * 0.55 + d * high * 0.03), 0.075 * high ** 0.85), (*top, 0.07 * high ** 0.85)], sides=7, steps=2, lobes=3, depth=0.14, seed=seed)
    fibrous(stipe, seed, moss=0.5, moss_top=1.5)
    cap = Cap(tilted(top, 9, lean, rng.uniform(0, 360)), reach, gills=gills, dome=0.5 + closed, umbo=0.14, drop=0.3 + closed * 0.5, flesh=0.14, depth=0.1, inner=0.2, wave=0.05, tears=((rng.uniform(0, 360), 14, 0.35),), rows=4, under=2, tones=tones, seed=seed, green=0.1)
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
            if s % 2 == 0 and p.length > 1:  # peg: driven into the stipe, sticks out a hand beyond the plank
                hit, _ = inward(p, p.z - 0.15)
                reach = (V((p.x, p.y, 0)) - V((hit.x, hit.y, 0))).length
                end = p + radial * (3.45 + rng.uniform(0, 0.5)) - UP * 0.12
                if reach < 7.5:
                    wood.append(k.tube([(*(hit - radial * 1.3 - UP * 0.55), 0.42), (*(p - UP * 0.2), 0.36), (*end, 0.27)], tint(C["bark"], rng, 0.16), sides=6, steps=1))
                elif p.z > 1.2:  # first part of the way: trestles
                    wood.append(k.tube([(*(p - radial * 3.3 - UP * 0.15), 0.28), (*end, 0.28)], tint(C["bark"], rng, 0.14), sides=5, steps=1))
                    for q in (-2.6, 2.7):
                        foot = p + radial * (q * 1.15)
                        wood.append(f.limb([(foot.x, foot.y, -0.8, 0.36), (*(p + radial * q - UP * 0.1), 0.27)], sides=5, steps=1, lobes=2, depth=0.12, seed=s))
            if s % 6 == 3 and p.z > 8:  # long prop down to the stipe
                hit, _ = inward(p, p.z - 7.5)
                wood.append(f.limb([(*(hit - radial * 0.8), 0.42), (*(p + radial * 1.9 - UP * 0.45), 0.3)], sides=6, steps=2, lobes=2, depth=0.12, seed=s))
        for a, b in zip(way, way[1:]):
            boxes.append(slope(a + UP * 0.46, b + UP * 0.46, 6.4, 0.8, extra=1.6))
            out = (b - a).cross(UP).normalized()
            out = -out if out.dot((a + b) / 2) < 0 else out
            boxes.append(slope(a + out * 3.2 + UP * 2.8, b + out * 3.2 + UP * 2.8, 0.4, 3.4, walk=False, extra=0.6))
        posts = []
        count = round(long / 4.6)
        for j in range(count + 1):
            d = min(max(long * j / count, 0.4), long - (3.6 if w == 0 else 0.5))
            p = on_way(d)
            posts.append(p + V((p.x, p.y, 0)).normalized() * 3.15)
        rail = rope_rail(posts, rng, 3.7, 0.3, sink=1.1)
        wood += [q for q in rail if q["mat"] == TIMBER]
        ropes += [q for q in rail if q["mat"] == FABRIC]
        for j in range(1 + w, len(posts), 4):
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
        wood.append(f.limb([(-7.5, y * 0.8, DECK - 0.9, 0.5), (-22, y, DECK - 0.85, 0.55), (-37, y * 1.3, DECK - 0.8, 0.5), (-x1, y * 1.1, DECK - 0.8, 0.42)], sides=7, steps=2, lobes=2, depth=0.12, seed=y))
    for x_, w in ((31, 6.6), (38, 9.2), (45, 9.0)):
        wood.append(k.tube([(-x_, -w - 0.4, DECK - 0.8, 0.32), (-x_, 0, DECK - 0.72, 0.4), (-x_ - 0.3, w + 0.5, DECK - 0.8, 0.3)], tint(C["bark"], rng, 0.1), sides=6, steps=1))
    for s in (-1, 1):  # props from the arm up to the neck of the deck
        for x_ in (16, 24):
            wood.append(f.limb([(-x_ + 2.5, s * 1.0, 32.5, 0.42), (-x_ - 0.5, s * 3.0, DECK - 0.5, 0.3)], sides=6, steps=2, lobes=2, seed=x_))
    for s in (-1, 1):
        edge_ = [(-16.2, s * 3.2, DECK)] + [(-x_, s * (wide(x_) - 0.1), DECK) for x_ in (21, 26, 30.5, 35.5, 40.5, 45.5, 49.4)] + [(-51.6, s * 4.0, DECK)]
        rail = rope_rail(edge_, rng, 3.5, 0.2)
        wood += [q for q in rail if q["mat"] == TIMBER]
        ropes += [q for q in rail if q["mat"] == FABRIC]
        for a, b in ((edge_[0], edge_[2]), (edge_[2], edge_[4]), (edge_[4], edge_[6]), (edge_[6], edge_[8])):
            boxes.append(slope(V(a) + UP * 3.5, V(b) + UP * 3.5, 0.4, 3.5, walk=False))
        # gate of the slide: two taller posts, worn where the hands hold, a narrow golden ring (usable)
        wood.append(f.limb([(-51.7, s * 3.4, DECK - 1.2, 0.42), (-51.9, s * 3.5, DECK + 3.5, 0.36), (-51.6, s * 3.1, DECK + 7.2, 0.3)], sides=8, steps=3, lobes=3, depth=0.13, seed=s))
        extra += mat(METAL, put(lathe([(0.36, -0.16), (0.47, 0), (0.36, 0.16)], qv.GOLD, 8), (-51.88, s * 3.48, DECK + 3.3)))
        ropes.append(qt.lashing((-51.65, s * 3.15, DECK + 6.5), (0, 0, 1), 0.34, 3, 0.12, 7))
    wood.append(f.limb([(-51.5, -4.6, DECK + 6.5, 0.24), (-51.6, 0, DECK + 7.3, 0.3), (-51.5, 4.5, DECK + 6.7, 0.22)], sides=6, steps=2, lobes=2))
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
    wood += [f.limb([(-44.5, -8.0, DECK + 1.45, 0.66), (-41, -8.3, DECK + 1.5, 0.72), (-37.6, -8.0, DECK + 1.4, 0.62)], sides=8, steps=2, lobes=3, flat=0.45, seed=3)] + [f.limb([(x_, -8.1, DECK - 0.1, 0.5), (x_, -8.1, DECK + 1.3, 0.55)], sides=7, steps=1, lobes=3, seed=x_) for x_ in (-43.2, -38.9)]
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
        wood.append(f.limb([(*spin(5.5 if v0 > -2 else 13, v0, LOOK - 0.85), 0.45), (*spin(21.6, v1, LOOK - 0.8), 0.36)], sides=7, steps=2, lobes=2, seed=v0))
    for uu, v, d in ((20, -3.4, 4.6), (20, 2.8, 4.6), (12, 3.8, 5)):
        wood.append(f.limb([(*spin(uu - 6.5, v * 0.5, LOOK - 1 - d), 0.5), (*spin(uu, v, LOOK - 0.9), 0.34)], sides=7, steps=2, lobes=2, seed=uu + v))
    edge_ = [spin(13.6, -5.2, LOOK), spin(18.6, -5.3, LOOK), spin(21.8, -3.9, LOOK), spin(22.0, 0.0, LOOK), spin(21.6, 2.9, LOOK), spin(17.5, 5.1, LOOK), spin(12, 5.2, LOOK), spin(7.2, 5.1, LOOK)]
    rail = rope_rail(edge_, rng, 3.5, 0.2)
    wood += [q for q in rail if q["mat"] == TIMBER]
    ropes += [q for q in rail if q["mat"] == FABRIC]
    for a, b in ((edge_[0], edge_[1]), (edge_[1], edge_[3]), (edge_[3], edge_[5]), (edge_[5], edge_[7])):
        boxes.append(slope(a + UP * 3.5, b + UP * 3.5, 0.4, 3.5, walk=False))
    boxes += [collider(spin(14, 2.1, LOOK - 0.5), (15.6, 6.4, 1), (0, turn, 0), True), collider(spin(17.5, -3.2, LOOK - 0.5), (8.4, 4.4, 1), (0, turn, 0), True)]
    # spotting scope of the researchers on a residents' post, seat, lamp
    p = spin(19.3, -1.2, LOOK)
    wood.append(f.limb([(*(p - UP * 0.3), 0.42), (*(p + UP * 2.0), 0.3), (*(p + UP * 3.5), 0.34)], sides=7, steps=2, lobes=3, seed=5))
    scope = [lathe([(0, -1.5), (0.2, -1.5), (0.22, -0.9), (0.3, -0.85), (0.3, 0.9), (0.42, 1.0), (0.42, 1.7), (0.34, 1.7), (0.34, 1.5), (0, 1.5)], C["metal_dark"], 9, [C["soot"], C["soot"], C["metal"], C["metal"], C["metal"], C["paint"], C["paint"], C["metal_dark"], C["soot"], C["soot"]])]
    put(scope, pitch=84)
    scope.append(box((0, 0.1, -0.35), (0.3, 0.5, 0.5), C["metal_dark"], bevel=0))
    extra += put(scope, p + UP * 4.15, yaw=turn + 75)
    wood += [f.limb([(*spin(9.0, 3.9, LOOK + 1.4), 0.6), (*spin(14.5, 3.9, LOOK + 1.45), 0.66)], sides=8, steps=2, lobes=3, flat=0.45, seed=6)] + [f.limb([(*spin(q, 3.9, LOOK - 0.1), 0.45), (*spin(q, 3.9, LOOK + 1.3), 0.5)], sides=6, steps=1, lobes=3, seed=q) for q in (9.9, 13.5)]
    hook = spin(21.7, 2.6, LOOK)
    wood.append(f.limb([(*(hook - UP * 1), 0.3), (*(hook + UP * 4), 0.24), (*(hook + UP * 7.2 - at(turn, 0.8)), 0.17), (*(hook + UP * 7.6 - at(turn, 2.4)), 0.1)], sides=6, steps=3, lobes=2, seed=8))
    extra += jar_lamp(hook + UP * 7.55 - at(turn, 2.2), rng, 1.2, 0.6)
    points |= {"lookout": anchor(spin(17, 0, LOOK), at(turn, 1)), "scope": anchor(p, at(turn, 1)), "lamp_lookout": anchor(hook + UP * 6 - at(turn, 2.2)), "way_end": anchor(run_b[-1] + UP * 0.1)}

    # --- foot: hollow with a store, young fungi, rope of the residents
    hollow = V((-1.2, -8.6, 0))
    extra += jar_lamp(hollow + V((0.4, 1.3, 8.0)), rng, 1.5, 1.6)
    for dx, dy, s in ((-1.7, -0.9, 1.15), (0.3, 0.3, 0.9), (1.5, -1.3, 1.0)):
        wood += put(qv.basket(0.85 * s, 1.3 * s, rng), hollow + V((dx, dy, 0.05 if dy < 0 else 0.5)))
    for i, (a, r, h, w, tones) in enumerate(((207, 22.5, 10.5, 4.6, UMBER), (214, 25.5, 6.2, 3.0, SLATE), (152, 22, 8.2, 3.7, TEALED), (64, 24, 9.0, 4.2, UMBER), (71, 26.8, 4.6, 2.3, UMBER))):
        extra += young(at(a, r), h, w, a, rng, tones, 50 + i, closed=0.25 if h < 7 else 0.0, gills=12)
    points |= {"hollow": anchor(hollow, (0, -1, 0)), "lamp_hollow": anchor(hollow + V((0.4, 1.3, 5.2))), "front": anchor((-1, -21, 0), (0, -1, 0)), "zip_ZB02": anchor((2, -24, 0), (0, -1, 0)), "path_end": anchor(at(-54, 29), at(-54, 1)), "top": anchor(caps["top"].point(0, 0))}
    # spore trap of the researchers: funnel and cable strapped to the stipe beside the hollow
    hit, normal = inward(at(-124, 20), 5.4)
    yaw = math.degrees(math.atan2(normal.y, normal.x)) + 90
    case = [box((0, -0.35, 0), (1.6, 0.9, 2.2), C["metal"], bevel=0.1, edge=True), box((0, -0.85, 0.5), (1.0, 0.1, 0.5), C["metal_dark"], bevel=0), lathe([(0.25, 1.1), (0.3, 1.9), (1.15, 2.9), (1.1, 2.9), (0.2, 1.95)], C["paint"], 9, [C["steel"], C["steel"], C["paint"], o.worn(C["paint"]), C["soot"]])]
    case += mat(GLOW, box((-0.3, -0.92, 0.5), (0.25, 0.05, 0.16), C["glow"], bevel=0))
    extra += put(case, hit - normal * 0.2, yaw=yaw)
    d = at(-124, 1)
    extra.append(o.tube([hit - UP * 1, hit - UP * 3 + d * 0.8, V((*(d * 14).xy, 0.5)), V((*(d * 20).xy, 0.12)), V((*at(-131, 27).xy, 0.08)), V((*at(-133, 32).xy, -1.5))], 0.13, C["rubber"], 4, 2))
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
    ANCHORS["mycel_giant"] = {"anchors": points, "colliders": boxes, "note": "Yaw 0 on the summit: the deck looks east and slide_start lies exactly on the first point of SL-01; way_start opens to the arrival of the path, zip_ZB02 is free. Flat ground up to radius 30."}
    return mat(TIMBER, wood) + mat(FABRIC, ropes) + flat(extra)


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
    way = lambda pts, sides=5: mat("far", f.limb(pts, sides=sides, steps=1, lobes=2, depth=0.06))[0]
    parts.append(way([(0, 0, -2, 12.5), (0, 0, 5, 9.2), (0.6, 0.5, 20, 7.6), (0.5, 0, 44, 6.4), (1.5, 1, 66, 5.4), (2, 1, 74, 2.5)], 8))
    parts.append(way([(-1, 1, 62, 3.5), (-6, 3, 72, 2.6), (-8, 3, 81, 2)]))
    parts.append(way(giant_line([(42, 4, 16, 3.5), (45, 7, 27, 3.0), (50, 16, 41, 2.5), (52, 23, 54, 2.0), (54, 23.5, 60, 0.2)])))
    parts.append(way([(-2, 0, 23, 2.3), (-13, 0, 31, 2.5), (-28, 0, 34, 2.5), (-36, 0, 37, 3.5)]))
    for a in (-112, -168, 138, 84, 34, -20):
        p = [V((*at(a - 9, 9.5).xy, -1)), V((*at(a + 9, 9.5).xy, -1)), V((*at(a, 8.5).xy, 7)), V((*at(a + 6, 25).xy, -1))]
        parts.append(make(p, [(0, 1, 2), (1, 3, 2), (3, 0, 2), (0, 3, 1)], FURROW))
    for name, cap in giant_caps().items():
        n = {"top": 16, "crown": 9}.get(name, 9)
        if cap.sector:
            angles = [cap.sector * (-0.94 + 1.88 * i / n) for i in range(n + 1)]
        else:
            angles = [i / n * TAU for i in range(n)]
        for a, w, d in cap.tears:
            if d > 0.3:
                j = min(range(len(angles)), key=lambda i: abs((angles[i] - a + math.pi) % TAU - math.pi))
                angles[j] = a
        rim = [cap.point(1, a) for a in angles]
        mid = [cap.point(0.5, a) for a in angles]
        crest, low = cap.point(0, 0), cap.point(cap.inner, 0, 1) - UP * cap.depth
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
    bones, _ = ribs(tilted(at(a, r - 0.6, z - 3.5), 14, 62, 0), 19, 9, -95, 155, 0.12, random.Random(3), dome=0.2, inner=0.08, whole=0.6, steps=2)
    parts += bones
    return {"far": qv.far_mesh(parts, 5)}


# ---------------------------------------------------------------- table and pictures

BUILD = {
    "mycel_giant": (mycel_giant, ["stem", "cap_low", "cap_top", "timber", "fabric", "glow", "metal"]),
    "mycel_giant_far": (mycel_giant_far, ["far"]),
}
VIEWS = {
    "mycel_giant": {"far": ((60, -245, -70), (-6, 0, 36), 50), "black": ((60, -245, -70), (-6, 0, 36), 50), "blackside": ((-250, -60, -70), (0, 0, 36), 50), "path": ((27, -40, 5), (-4, 0, 36), 17), "foot": ((-7, -30, 5), (0, 0, 10), 24), "hollow": ((-2.5, -19, 5), (-0.5, -6, 4.5), 22), "under": ((-30, -12, 5), (-10, 2, 44), 17),
                    "deck": ((-24, -1.5, 45), (-46, 1, 41), 18), "arm": ((-62, -34, 30), (-20, 0, 42), 24), "look": ((5, -19, 65), (18, 0, 61), 18), "way": ((15, -18, 12), (8, 12, 25), 18), "right": ((72, -34, 20), (4, 0, 42), 24), "above": ((70, -95, 120), (0, 0, 55), 34), "back": ((40, 75, 10), (0, 0, 42), 22)},
}
VIEWS["mycel_giant_far"] = {key: VIEWS["mycel_giant"][key] for key in ("far", "black", "blackside")}
GROUND = {"mycel_giant": giant_ground, "mycel_giant_far": giant_ground}
FIGURES = {"mycel_giant": [(3, -23, 0), (-44, 2, DECK), (*(at(-6, 16) + UP * LOOK),), (*(giant_way()[0][2] + UP * 0.45),), (-21, -14, 0)]}
SIZE = {"mycel_giant": (1000, 900)}
MODES = {"black", "blackside"}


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
        shader.inputs["Base Color"].default_value = (0.055, 0.06, 0.06, 1)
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
    views = VIEWS.get(name) or {"front": ((wide * 1.3 + 5, -wide * 2.4 - 8, 5), (0, 0, high * 0.47), 30), "side": ((-wide * 2.4 - 7, -wide * 1.5 - 6, 5), (0, 0, high * 0.47), 30), "back": ((wide * 1.6 + 5, wide * 2.4 + 8, 5), (0, 0, high * 0.47), 30)}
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


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    file = Path(__file__).resolve().parents[2] / "world" / "anchors" / "hill.json"
    only = next((a[7:].split(",") for a in arguments if a.startswith("--view=")), None)
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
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
            shoot(name, pieces, folder, only, clay="--quick" not in arguments)


if __name__ == "__main__":
    main()
