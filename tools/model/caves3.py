"""blender -b --factory-startup --python tools/model/caves3.py -- OUT_DIR [columns fungus rootwall arch amber rill] [--quick] [--dry] [--alone] [--shot=NAME]

What gives each cave of Bubble Meadow its own shape: one piece per cave that stands in the room, and a rill for the floor of all.
  cave_columns_sinter   Glow Cave    dripstone columns from floor to roof
  cave_fungus_flesh     Spore Cave   the giant, new: fibres, ring, bulb, fans, threads (takes the place of cave_spore_flesh)
  cave_rootwall_wood    Root Cellar  a curtain of roots (takes the place of cave_root_wood, its store is in here again)
  cave_arch_stone       Blue Grotto  an arch that the water wore out of the wall, with worn steps behind it
  cave_amber_resin      Mole Run     one flow of old resin out of a cleft (takes the place of cave_mole_glass and cave_mole_glow)
  cave_rill_stone/water all          a seep with three rimstone pools
Every cave piece has the origin of its cave, yaw 0, 1:1. Axes as in caves.py: Blender (x, y, z) = (middle X - X, Z - middle Z, Y - floor).
The rooms come from the finished linings (OUT_DIR/../q_caves/final and final2).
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
from mathutils.bvhtree import BVHTree

import caves as cv
import geology as geo
import kit as k
import quarter_falls as qf
import quarter_terraces as qt
from outpost import C, make

mix, rgb, TAU, V, UP = k.mix, k.rgb, math.tau, Vector, Vector((0, 0, 1))
polar = lambda a: V((math.cos(a), math.sin(a), 0))
SHADE = (0.46, 0.42, 0.46)


# ---------------------------------------------------------------- forms


def spline(points, steps):
    """Catmull-Rom through tuples of any length."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for s in range(steps):
            t = s / steps
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    out.append(p[-2])
    return np.array(out)


def rope(points, sides, shape=None, color=None, steps=1, spin=0.0, flat=None, name="Rope"):
    """Skin round a path of (x, y, z, r). shape(i, q, angle, t) widens single corners, color(p, i, q, t) paints them.
    `flat` keeps every ring level (columns). The ends stay open: they sit in rock or ground; radius 0 closes one."""
    path = spline(points, steps) if steps > 1 else np.array(points, float)
    n, verts, paints, faces, side = len(path), [], [], [], None
    for i in range(n):
        at, r = V(path[i][:3]), path[i][3]
        way = V(path[min(i + 1, n - 1)][:3]) - V(path[max(i - 1, 0)][:3])
        way = UP if flat or way.length < 1e-6 else way.normalized()
        side = (V((1, 0, 0)) if abs(way.x) < 0.9 else V((0, 1, 0))) if side is None else side
        side = (side - way * side.dot(way)).normalized()
        other, t = way.cross(side), i / (n - 1)
        for q in range(sides):
            a = q / sides * TAU + spin * t
            w = max(r * (shape(i, q, a, t) if shape else 1), 0.0)
            p = at + (side * math.cos(a) + other * math.sin(a)) * w
            verts.append(p)
            paints.append(color(p, i, q, t) if color else (0.5, 0.5, 0.5))
    for i in range(n - 1):
        for q in range(sides):
            a, b, c, d = i * sides + q, i * sides + (q + 1) % sides, (i + 1) * sides + (q + 1) % sides, (i + 1) * sides + q
            faces += [(a, b, c), (a, c, d)] if (i + q) % 2 else [(a, b, d), (b, c, d)]
    return solid(verts, faces, paints, name)


def solid(verts, faces, paints, name="Form", merge=1e-4):
    bm = bmesh.new()
    layer = bm.verts.layers.float_vector.new("paint")
    points = []
    for p, c in zip(verts, paints):
        v = bm.verts.new(p)
        v[layer] = c[:3]
        points.append(v)
    for f in faces:
        try:
            bm.faces.new([points[i] for i in f])
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    tones = [tuple(v[layer]) for v in bm.verts]
    bm.verts.layers.float_vector.remove(layer)
    ob = k._object(name, bm, (0.5, 0.5, 0.5))
    k._paint(ob, tones)
    return ob


def sheet(rows, paints, out=None, name="Sheet", close=False):
    """Skin over rows of points; `out` is the side it shows."""
    m = len(rows[0])
    verts, tones = [p for row in rows for p in row], [c for row in paints for c in row]
    faces = []
    for j in range(len(rows) - 1):
        for i in range(m if close else m - 1):
            a, b, c, d = j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i
            faces += [(a, b, c), (a, c, d)] if (i + j) % 2 else [(a, b, d), (b, c, d)]
    ob = solid(verts, faces, tones, name)
    if out is not None:
        out = V(out)
        if sum(p.normal.dot(out) * p.area for p in ob.data.polygons) < 0:
            ob.data.flip_normals()
    return ob


def wave(p, size, seed=0):
    return noise.noise(V(p) / size + V((seed * 7.3, seed * 3.1, seed * 5.7)))


def into_roof(ob, c, start, band=0.05):
    """The uppermost ring goes up into the rock, each corner as far as it has to."""
    top = max(v.co.z for v in ob.data.vertices)
    for v in ob.data.vertices:
        if v.co.z > top - band:
            hit = c.tree.ray_cast(V((v.co.x, v.co.y, start)), UP, 40)[0]
            v.co.z = max((hit.z if hit else top) + 0.45, start + 0.3)
    return ob


def tris(obs):
    return sum(len(ob.data.polygons) for ob in (obs if isinstance(obs, list) else [obs]))


def load(path, name=None, only=None, look="plain"):
    """A finished mesh back into the scene. only(component: array of points) -> keep it?"""
    d = json.loads(Path(path).read_text())
    v, f = np.array(d["v"], float), np.array(d["f"])[:, :3]
    v = np.stack([-v[:, 0], v[:, 2], v[:, 1]], -1)
    if only:
        spot, root = {}, list(range(len(v)))

        def find(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i
        for i, p in enumerate(v):
            root[i] = spot.setdefault(tuple(np.round(p, 2)), i)
        for a, b, c in f:
            root[find(a)] = find(b)
            root[find(b)] = find(c)
        label = np.array([find(i) for i in range(len(v))])
        good = {g for g in set(label) if only(v[label == g])}
        f = np.array([t for t in f if label[t[0]] in good])
    mesh = bpy.data.meshes.new(name or d["name"])
    used = np.unique(f)
    new = np.zeros(len(v), int)
    new[used] = np.arange(len(used))
    mesh.from_pydata(v[used].tolist(), [], new[f].tolist())
    ob = bpy.data.objects.new(name or d["name"], mesh)
    bpy.context.collection.objects.link(ob)
    k._paint(ob, [tuple(x / 255 for x in c) for c in np.array(d["c"])[used]])
    ob["look"] = look
    return ob


class Room(cv.Cave):
    """A cave with its finished lining: roof, walls and ground can be asked for."""

    def __init__(self, name, folder):
        super().__init__(name, folder.parent / "q_caves")
        self.files = {}
        for where in ("final", "final2"):
            for file in sorted((folder.parent / "q_caves" / where).glob(f"cave_{name}_*.json")):
                self.files[file.stem.split("_")[-1]] = file
        d = json.loads(self.files["stone"].read_text())
        self.tree = BVHTree.FromPolygons([V((-v[0], v[2], v[1])) for v in d["v"]], [t[:3] for t in d["f"]])

    def roof(self, x, y, z=5.0):
        p = self.tree.ray_cast(V((x, y, z)), UP, 60)[0]
        return p.z if p else 12.0

    def over(self, x, y, r):
        """Highest and lowest rock above a ring: what hangs there has to reach up to the first."""
        z = [self.roof(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, TAU, 8, False)] + [self.roof(x, y)]
        return max(z), min(z)

    def wall(self, at, way):
        p, n = self.tree.ray_cast(V(at), V(way).normalized(), 60)[:2]
        return (p, n) if p else (V(at) + V(way).normalized() * 12, -V(way).normalized())


def done(parts, name, shade=0.45, reach=1.6, smooth=40, mottled=0.06, ground=0.0, tint=SHADE, light=0.05):
    ob = k.keep([p for p in parts if p], name=name)
    return k.finish(ob, shade=shade, shade_color=tint, light=light, reach=reach, ground=ground, mottled=mottled, smooth_angle=smooth)


def box(at, size, turn=0.0, walk=False):
    """Collision box given in Blender axes, `turn` degrees about the vertical."""
    row = {"at": [round(-at[0], 2), round(at[2], 2), round(at[1], 2)], "size": [round(size[0], 2), round(size[2], 2), round(size[1], 2)], "turn": [0.0, round(turn, 1), 0.0], "walk": walk}
    return row


# ---------------------------------------------------------------- Glow Cave: the columns

CREAM, OCHRE, WET, LIME = rgb(204, 194, 172), rgb(168, 146, 116), rgb(104, 100, 90), rgb(228, 220, 202)


def column(c, x, y, r, seed, sides=16, rows=15, strands=5):
    """A bundle of strands that grew together: some hang from the roof and end in the air, some rose from the floor in mounds, two go through.
    Seen from the side they make the long folds; where one ends the column steps back."""
    rng = random.Random(seed)
    low, high = c.ground(x, y) - 0.9, max(c.over(x, y, r * 1.6)[0], c.roof(x, y)) + 0.3
    tall = high - low
    bundle = []
    for k_ in range(strands):
        a, kind = k_ / strands * TAU + rng.uniform(-0.3, 0.3), ("both", "down", "up", "down", "up", "both", "down")[k_ % 7]
        end = rng.uniform(0.16, 0.5) if kind == "down" else rng.uniform(0.2, 0.56) if kind == "up" else 0
        bundle.append((a, kind, end, rng.uniform(0.5, 0.72), rng.uniform(0.27, 0.42), rng.uniform(-0.6, 0.6), rng.uniform(0, 6)))
    lean = V((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), 0)) * min(r, 1)
    levels = [0.0, 0.05, 0.1, *np.linspace(0.17, 0.9, rows - 5), 0.955, 1.0]
    verts, paints, faces, n = [], [], [], len(levels)
    for i, t in enumerate(levels):
        z = low + tall * t
        mid = V((x, y, z)) + lean * math.sin(t * math.pi * 1.1)
        foot, head = math.exp(-max(z - low - 0.9, 0) / 0.7), math.exp(-(1 - t) * tall / 1.4)
        ring = []
        for a, kind, end, off, fat, spin, ph in bundle:
            if kind == "down":
                f = min(max((t - end) / 0.16, 0), 1) ** 0.5 * (0.75 + 0.45 * t)
            elif kind == "up":
                f = min(max((end - t) / 0.1, 0), 1) ** 0.5 * (1.3 - 0.9 * t)
            else:
                f = 0.8 + 0.5 * abs(t - 0.5)
            f *= 1 + 0.15 * math.sin(z * 1.9 + ph) + 0.09 * math.sin(z * 4.1 + ph * 2)
            ring.append((a + spin * t, off * (0.75 + 0.35 * abs(2 * t - 1)), fat * f))
        for q in range(sides):
            a = q / sides * TAU
            w, groove = 0.46 + 0.08 * math.sin(2 * a + seed), 1.0
            for b, off, fat in ring:
                side_ = off * math.sin(a - b)
                if abs(side_) < fat and math.cos(a - b) > 0:
                    d = off * math.cos(a - b) + math.sqrt(fat * fat - side_ * side_)
                    if d > w:
                        w, groove = d, abs(side_) / fat
            w *= 1 if r > 0.8 else (0.66 + 0.55 * abs(2 * t - 1.05) ** 1.5) * (1 + 0.13 * math.sin(z * 2.1 + seed) + 0.07 * math.sin(z * 5.2))
            w = w * (1 + 0.9 * head) + foot * (0.85 + 0.2 * math.sin(3 * a + seed))
            p = mid + V((math.cos(a), math.sin(a), 0)) * r * w * (1 + 0.05 * wave((math.cos(a) * 2, math.sin(a) * 2, z * 0.8), 1.0, seed))
            if 0 < i < n - 1:
                p.z += 0.14 * math.sin(2 * a + seed + i * 0.9)
            streak = wave((p.x * 1.1, p.y * 1.1, p.z * 0.12), 0.8, seed)
            tone = mix(LIME, CREAM, min(max(0.45 + streak, 0), 1))
            tone = mix(tone, OCHRE, min(max(groove * 0.95 + wave((p.x, p.y, p.z * 0.1), 1.2, seed + 5) * 0.8 - 0.1, 0), 0.9))
            tone = mix(tone, WET, min(max((groove - 0.45) * 1.7 + wave((p.x, p.y, p.z * 0.1), 1.3, seed + 3) * 0.7, 0), 0.8))
            verts.append(p)
            paints.append(mix(tone, WET, 0.75 * math.exp(-max(z - low - 0.9, 0) / 0.6)))
    for i in range(n - 1):
        for q in range(sides):
            a, b, e, d = i * sides + q, i * sides + (q + 1) % sides, (i + 1) * sides + (q + 1) % sides, (i + 1) * sides + q
            faces += [(a, b, e), (a, e, d)] if (i + q) % 2 else [(a, b, d), (b, e, d)]
    return into_roof(solid(verts, faces, paints, "Column"), c, low + tall * 0.72)


def drapery(c, a, b, drop, seed, n=11, rows=4):
    """A sheet of sinter that hangs from the roof between two points, in folds, banded, its lower edge in points."""
    a, b = V((*a, 0)), V((*b, 0))
    along = (b - a).normalized()
    across = V((-along.y, along.x, 0))
    front, back, tf, tb = [], [], [], []
    for j in range(rows):
        t = j / (rows - 1)
        f, g, pf, pb = [], [], [], []
        for i in range(n):
            u = i / (n - 1)
            p = a.lerp(b, u) + across * (0.36 * math.sin(u * 11 + seed) * (0.35 + 0.65 * t) + 0.18 * math.sin(u * 21 + t * 1.5))
            top = c.over(p.x, p.y, 0.4)[0] + 0.4
            under = min(c.roof(a.x, a.y), c.roof(b.x, b.y))
            long = top - under + drop * (0.3 + 0.7 * math.sin(math.pi * min(u * 1.2 + 0.05, 1)) ** 0.8) * (1 + 0.14 * (i % 2)) * (1 + 0.15 * math.sin(i * 2.1 + seed))
            p = p + UP * (top - long * t)
            thick = 0.17 * (1 - t * 0.75)
            f.append(p + across * thick)
            g.append(p - across * thick)
            band = 0.5 + 0.5 * math.sin(t * long * 2.6 + u * 2.5 + seed)
            tone = mix(mix(CREAM, OCHRE, 0.8 * band), LIME if t > 0.9 else WET, 0.45 if t > 0.9 else 0.35 * (1 - t))
            pf.append(tone)
            pb.append(mix(tone, WET, 0.2))
        front.append(f), back.append(g), tf.append(pf), tb.append(pb)
    return [sheet(front, tf, across), sheet(back, tb, -across), sheet([front[-1], back[-1]], [tf[-1], tb[-1]], -UP)]


def straw(c, x, y, long, r, seed, down=True):
    """Smooth, slim dripstone that has not met its partner yet."""
    base = c.roof(x, y) + 0.4 if down else c.ground(x, y) - 0.5
    way, rng = -1 if down else 1, random.Random(seed)
    bow = V((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0))
    pts = [(x + bow.x * t * t, y + bow.y * t * t, base + way * (long + 0.4) * t, r * w) for t, w in (((0, 2.3), (0.12, 1.35), (0.3, 1.0), (0.55, 0.72), (0.8, 0.42), (1, 0)) if down else ((0, 2.1), (0.16, 1.45), (0.4, 1.1), (0.7, 0.85), (0.92, 0.5), (1, 0)))]
    ob = rope(pts, 6, lambda i, q, a, t: 1 + 0.1 * math.sin(3 * a + seed), lambda p, i, q, t: mix(mix(WET, OCHRE, min(t * 2.5, 1)), LIME, max(t - 0.5, 0) * 1.3), flat=True, name="Straw")
    if down:
        ob.data.flip_normals()
    return ob


def columns(c):
    parts, boxes, spots = [], [], []
    plan = [  # x, y, radius, sides, rows, strands: the grove between pool and lift, two in front of the fungi
        (-8.3, -6.6, 1.55, 22, 17, 7), (-10.2, -7.9, 0.95, 15, 14, 5), (-12.7, -4.4, 1.1, 17, 15, 5), (-6.4, -2.9, 0.62, 11, 14, 3), (-7.0, -11.0, 0.85, 13, 13, 4), (-14.4, -7.4, 0.5, 9, 11, 3),
        (9.6, 8.9, 1.15, 17, 15, 5), (10.4, 7.0, 0.55, 10, 13, 3),
    ]
    for i, (x, y, r, sides, rows, tiers) in enumerate(plan):
        parts.append(column(c, x, y, r, 40 + i, sides, rows, tiers))
        low, high = c.ground(x, y), c.roof(x, y)
        boxes.append(box((x, y, (low + high) / 2), (r * 1.8, r * 1.8, high - low)))
        spots.append((x, y, r))
    for a, b, drop, seed in (((-9.2, -5.6), (-12.2, -4.5), 4.2, 3), ((-8.0, -8.2), (-7.2, -10.6), 3.4, 5), ((9.9, 7.8), (10.9, 4.8), 3.2, 8)):
        parts += drapery(c, a, b, drop, seed)
    rng = random.Random(6)
    for x, y, long, r in ((-5.2, -5.6, 3.6, 0.24), (-4.7, -6.5, 2.2, 0.17), (-11.6, -9.6, 3.0, 0.22), (-9.2, -4.0, 2.6, 0.2), (-12.0, -6.1, 3.8, 0.24), (-8.8, -9.2, 2.0, 0.17), (11.2, 9.0, 2.6, 0.2), (8.7, 6.5, 1.8, 0.16)):
        parts.append(straw(c, x, y, long, r, int(x * 10) % 97))
    for x, y, long, r in ((-5.3, -5.5, 1.7, 0.42), (-11.7, -9.5, 1.3, 0.36), (-9.1, -3.9, 1.1, 0.34), (-12.0, -6.2, 2.0, 0.42), (11.1, 8.9, 0.9, 0.3), (-15.6, -5.6, 0.9, 0.3)):
        parts.append(straw(c, x, y, long, r, int(x * 10) % 89, False))
    return {"sinter": done(parts, "Columns", 0.5, 1.8, 44)}, {"colliders": boxes, "anchors": {}, "note": "Dripstone columns of GlowCave."}


# ---------------------------------------------------------------- Spore Cave: the giant

PALE, SKIN, OLD = rgb(168, 150, 132), rgb(122, 96, 90), rgb(72, 56, 56)


def fungus(c):
    """Bulb with a torn sheath, a stem of fibres, a ring, a hat with real gills; fans in groups, threads that go into the ground."""
    parts = []
    path = [(1.8, -19.3, -1.0, 2.2), (1.75, -19.1, 0.2, 2.75), (1.6, -18.8, 1.6, 2.7), (1.25, -18.3, 3.1, 2.05), (0.6, -17.7, 5.4, 1.72), (-0.1, -16.9, 8.2, 1.62), (-0.7, -15.8, 11.2, 1.55), (-0.6, -14.4, 14.2, 1.6), (-0.2, -13.1, 16.8, 1.85), (0.1, -12.6, 18.7, 2.3)]
    sides, phase = 22, 1.3

    def fibre(i, q, a, t):
        ridge = (0.05 if q % 2 else -0.05) * (1 + 0.5 * math.sin(q * 1.7))
        return 1 + ridge + 0.07 * math.sin(3 * a + phase + t * 4) + 0.05 * math.sin(5 * a - t * 6) + (0.05 * math.sin(7 * a + 2) if t < 0.3 else 0)

    def bark(p, i, q, t):
        tone = mix(PALE, SKIN, 0.35 + 0.4 * wave((p.x * 2, p.y * 2, p.z * 0.22), 1.0, 2))
        tone = mix(tone, OLD, 0.55 if q % 2 == 0 else 0.0)
        tone = mix(tone, OLD, min(max(wave((p.x * 1.2, p.y * 1.2, p.z * 0.5), 1.4, 5) - 0.1, 0) * 1.4, 0.6))
        return mix(tone, cv.GAP, max(1 - p.z / 2.2, 0) * 0.55)
    stem = rope(path, sides, fibre, bark, steps=2, spin=0.5, name="Stem")
    parts.append(stem)
    skin = k._tree_of(stem)
    fine = spline(path, 8)

    def axis(z):
        i = int(np.argmin(np.abs(fine[:, 2] - z)))
        return V(fine[i][:3]), fine[i][3]

    def on_stem(z, a, out=0.0):
        mid, r = axis(z)
        d = polar(a)
        p = skin.ray_cast(mid + d * 6, -d, 8)[0]
        return (p if p else mid + d * r) + d * out

    # the sheath it grew out of: a thick torn cup round the bulb, its rim in broad soft tongues
    n = 30
    rows, tones = [], []
    tear = [0.5 + 0.34 * math.sin(i / n * TAU * 4 + 0.6) + 0.2 * math.sin(i / n * TAU * 9 + 2) for i in range(n)]
    for h, o, rel in ((-0.35, 0.34, 0), (0.55, 0.3, 0), (1.25, 0.26, 0.35), (1.7, 0.42, 1.0), (1.66, 0.3, 1.0), (1.2, 0.02, 0.3)):
        row, paint = [], []
        for i in range(n):
            z = h + rel * 1.1 * (tear[i] - 0.5)
            row.append(on_stem(max(z, 0.1), i / n * TAU, o + 0.06 * (i % 2)) + UP * min(z, 0))
            paint.append(mix(mix(SKIN, PALE, min(max(z / 2.2, 0), 0.9)), OLD, 0.35 * (i % 2) + 0.35 * (h < 0.3) + 0.3 * (rel == 0.3)))
        rows.append(row), tones.append(paint)
    cup = sheet(rows, tones, None, "Sheath", True)
    parts.append(outward(cup, V((1.6, -18.8, 1))))
    # the ring: a skirt that hangs from the stem, pleated, torn at its edge
    n = 28
    rows, tones = [], []
    for j, (z, o) in enumerate(((14.15, 0.02), (14.0, 0.5), (13.5, 1.0), (12.9, 1.22), (12.95, 1.12), (13.7, 0.62), (13.8, 0.0))):
        row, paint = [], []
        for i in range(n):
            a = i / n * TAU
            pleat, torn = (0.1 if i % 2 else -0.1) * (j in (2, 3, 4, 5)), 0.34 * math.sin(a * 3 + 1) + 0.24 * math.sin(a * 7)
            row.append(on_stem(14.0, a, max(o * (1 + 0.16 * math.sin(a * 2)) + pleat, 0)) + UP * (z - 14.0 + (torn if j in (3, 4) else 0.3 * torn if j == 2 else 0)))
            paint.append(mix(PALE, SKIN, (0.5, 0.3, 0.2, 0.0, 0.25, 0.6, 0.9)[j]) if i % 2 else mix(SKIN, PALE, (0.3, 0.45, 0.5, 0.8, 0.5, 0.2, 0.0)[j]))
        rows.append(row), tones.append(paint)
    ring = sheet(rows, tones, None, "Ring", True)
    outward(ring, axis(13.3)[0])
    parts.append(ring)
    parts.append(hat())
    # fans of bracket fungus: groups that climb round the stem, the lowest the widest
    rng = random.Random(4)
    for z0, a0, count, big in ((3.5, 1.0, 4, 2.2), (6.4, 2.45, 3, 1.5), (9.3, 0.95, 3, 1.25)):
        for i in range(count):
            z, a = z0 + i * big * 0.34 + rng.uniform(-0.06, 0.06), a0 + (0.0, 0.5, -0.42, 0.14)[i] + rng.uniform(-0.08, 0.08)
            parts.append(bracket(on_stem(z, a), polar(a), big * (1.0, 0.7, 0.62, 0.42)[i] * rng.uniform(0.92, 1.08), int(z * 10)))
    # threads that run over the ground, fork and go in
    for i in range(10):
        a = -0.35 + i / 9 * (math.pi + 0.7)
        d, long = polar(a), rng.uniform(3.2, 7.6) * (1 if 0.3 < a < 2.9 else 0.6)
        q, line, r0 = V((1.65, -18.9, 0)), [], rng.uniform(0.2, 0.42)
        side, curl = V((-d.y, d.x, 0)), rng.uniform(-0.9, 0.9)
        for j, (t, w) in enumerate(((0.0, 1.5), (0.18, 1.1), (0.4, 0.8), (0.62, 0.6), (0.82, 0.42), (1.0, 0.2))):
            p = q + d * (2.2 + long * t) + side * (curl * t * t * 2 + 0.3 * math.sin(t * 9 + i))
            z = 1.0 if j == 0 else c.ground(p.x, p.y) + (0.16 if j < 4 else 0.0 if j == 4 else -0.4)
            line.append((p.x, p.y, max(z, 0.5) if j == 1 else z, r0 * w))
        paint = lambda p, i, q, t: mix(mix(PALE, SKIN, 0.5), OLD, 0.5 if q % 2 else 0.15)
        parts.append(rope(line, 4, None, paint, steps=2, name="Thread"))
        s = -1 if i % 2 else 1  # the fork
        b = V(line[2][:3])
        e = b + d * long * 0.3 + side * s * long * 0.22
        f = b + d * long * 0.48 + side * s * long * 0.44
        parts.append(rope([(*b, r0 * 0.5), (e.x, e.y, c.ground(e.x, e.y) + 0.08, r0 * 0.34), (f.x, f.y, c.ground(f.x, f.y) - 0.35, r0 * 0.12)], 3, None, paint, steps=2, name="Thread"))
    small = load(c.files["flesh"], "Small", lambda p: np.hypot(p[:, 0].mean() - 0.8, p[:, 1].mean() + 16) > 10)
    parts.append(small)
    print("FUNGUS", {ob.name: len(ob.data.polygons) for ob in parts})
    boxes = [box((1.6, -18.8, 2.0), (4.6, 4.2, 5.0)), box((0.6, -17.7, 7.0), (3.2, 3.2, 6.0)), box((-0.5, -15.2, 13.0), (3.0, 3.6, 7.0))]
    return {"flesh": done(parts, "Fungus", 0.5, 1.5, 40)}, {"colliders": boxes, "anchors": {"spores": {"at": [-0.1, 15.5, -12.0]}, "stem": {"at": [-1.4, 0, -15.5]}}, "note": "Takes the place of cave_spore_flesh (the small groups at the wall are in here again), same hat edge: cave_spore_leaves and cave_spore_glow still fit."}


def outward(ob, middle):
    """Turns a skin round a middle right side out."""
    if sum(p.normal.dot(p.center - middle) * p.area for p in ob.data.polygons) < 0:
        ob.data.flip_normals()
    return ob


def hat():
    """Same edge as the old one at every second point, because the threads of cave_spore hang there."""
    top, way = V((0.1, -12.4, 18.4)), V((0.06, 0.2, 1)).normalized()
    a0 = way.orthogonal().normalized()
    b0, n = way.cross(a0), 52
    rim = lambda q: 1 + 0.1 * math.sin(2 * q + 1) + 0.06 * math.sin(5 * q) - 0.24 * math.exp(-(((q - 1.1 + math.pi) % TAU - math.pi) / 0.2) ** 2)
    rows, tones = [[top + way * 3.5] * n], [[OLD] * n]
    plan = ((0.3, 3.25, 0), (0.66, 2.05, 0), (0.83, 0.85, 0), (0.93, -0.55, 0), (1.0, -1.7, 0), (0.965, -1.78, 2), (0.9, -1.2, 1), (0.66, -0.35, 1), (0.42, 0.0, 1), (0.22, 0.1, 0))
    for j, (f, h, under) in enumerate(plan):
        row, paint = [], []
        for i in range(n):
            q = i / n * TAU
            w = f * (1 + (rim(q) - 1) * f)
            sag, old_odd = 0.5 * math.sin(3 * q + 0.7) * f**3, i % 4 == 2
            lift = 0.0
            if under == 1:
                lift = 0.42 if i % 2 else -0.3
            elif j < 4:  # bosses and furrows on top
                lift = 0.16 * math.sin(q * 9 + j) * f + 0.22 * wave((math.cos(q) * f * 4, math.sin(q) * f * 4, 0), 0.7, 3)
            elif j == 4:
                lift = (0 if i % 2 == 0 else -0.1)
            p = top + (a0 * math.cos(q) + b0 * math.sin(q)) * 8.4 * w + way * (h - sag + lift)
            row.append(p)
            if j < 5:
                t = mix(OLD, SKIN, 0.25 + 0.4 * f + 0.35 * wave(p * 1.0, 0.9, 1))
                t = mix(t, PALE, 0.5 * max(f - 0.86, 0) / 0.14 + (0.35 if wave(p, 1.1, 8) > 0.28 else 0))
            else:
                t = mix(PALE, OLD, (0.1 if i % 2 == 0 else 0.8)) if under == 1 else mix(PALE, SKIN, 0.4)
            paint.append(t)
        rows.append(row), tones.append(paint)
    rows.append([top + way * 0.3] * n), tones.append([OLD] * n)
    ob = sheet(rows, tones, None, "Hat", True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    if bm.calc_volume(signed=True) < 0:
        ob.data.flip_normals()
    bm.free()
    return ob


def bracket(at, d, size, seed):
    """Thin fan with growth rings, its edge wavy and a little turned up; pale and porous below."""
    side, rng = V((-d.y, d.x, 0)), random.Random(seed)
    n, tilt, phase = 11, rng.uniform(-0.3, -0.14), rng.uniform(0, 6)
    zones = (OLD, mix(OLD, rgb(150, 96, 62), 0.5), rgb(156, 112, 74), mix(OLD, SKIN, 0.5), rgb(196, 170, 134))
    upper, lower, tu, tl = [], [], [], []
    for j, f in enumerate((0.0, 0.36, 0.64, 0.86, 1.0)):
        u, l, pu, pl = [], [], [], []
        for i in range(n):
            a = (i / (n - 1) - 0.5) * math.pi * 1.06
            w = 1 + 0.07 * math.sin(a * 4 + phase) + 0.03 * math.sin(a * 9)
            reach = size * f * w
            p = at - d * 0.35 + d * (math.cos(a) * reach + 0.12) + side * math.sin(a) * reach * 1.12
            up = size * (0.1 * f + tilt * f + 0.07 * f * f * math.sin(a * 4 + phase)) + (0.05 if j % 2 else 0)
            u.append(p + UP * up)
            thick = size * (0.34 * (1 - f) ** 1.2 + 0.07)
            l.append(p + UP * (up - thick) - d * 0.03)
            pu.append(mix(zones[j], OLD, 0.12 * (i % 2)))
            pl.append(mix(PALE, SKIN, 0.55 * (1 - f) + 0.1 * (i % 2)))
        upper.append(u), lower.append(l), tu.append(pu), tl.append(pl)
    return k.keep([sheet(upper, tu, UP), sheet([lower[1], lower[4]], [tl[1], tl[4]], -UP), sheet([upper[-1], lower[-1]], [tu[-1], tl[-1]], d)], "Bracket")


# ---------------------------------------------------------------- Root Cellar: the curtain

BARK, DARK, INNER = rgb(138, 110, 82), rgb(70, 54, 44), rgb(168, 140, 106)


def rootwall(c):
    """The tree above sent its roots through the roof: a few thick ones carry, between them hang many that got thinner on the way to the water."""
    parts, boxes, rng = [], [], random.Random(8)

    def skin(seed, young=0.0):
        def f(p, i, q, t):
            tone = mix(DARK, BARK, min(max(0.55 + 0.9 * wave((p.x * 2, p.y * 2, p.z * 0.35), 0.8, seed), 0), 1))
            tone = mix(tone, INNER, young + (0.2 if q % 2 else 0))
            tone = mix(tone, DARK, 0.35 if q % 2 == 0 else 0)
            return mix(tone, C["earth"], max(1 - (p.z + 0.3) / 1.4, 0) * 0.5)
        return f

    def ridged(seed, much=0.14):
        return lambda i, q, a, t: 1 + (much if q % 2 else -much) * (0.7 + 0.3 * math.sin(q + seed)) + 0.1 * math.sin(2 * a + seed + t * 5)

    line = lambda u: V((-9.0 + 24.0 * u, -8.1 - 1.5 * math.sin(u * math.pi) + 0.5 * math.sin(u * 9), 0))  # the curtain on the floor plan
    big = ((0.16, 0.66, 11), (0.47, 1.02, 12), (0.73, 0.78, 13), (0.95, 0.5, 14))
    trunks = {}
    for u, r, seed in big:
        p, q = line(u), random.Random(seed)
        g, h = c.ground(p.x, p.y), c.over(p.x, p.y, r * 1.2)[1]
        peak = c.over(p.x, p.y, r * 2.2)[0] + 0.5
        s = [q.uniform(-0.55, 0.55) for _ in range(6)]
        pts = [(p.x + s[0] * 1.5, p.y + 0.2, max(peak, h + 1.0), r * 2.5), (p.x + s[0] * 1.2, p.y + 0.1, h + 0.1, r * 1.8), (p.x + s[0], p.y, h - 0.9, r * 1.25), (p.x + s[1], p.y + s[4] * 0.6, h * 0.66, r), (p.x + s[2], p.y + s[5] * 0.6, h * 0.42, r * 0.92), (p.x + s[3] * 0.6, p.y, h * 0.22, r * 1.0), (p.x, p.y, g + 0.75, r * 1.25), (p.x, p.y, g - 0.5, r * 1.45)]
        parts.append(into_roof(rope(pts, 12, ridged(seed), skin(seed), steps=2, spin=1.4, name="Big"), c, h - 1.0, 0.5))
        trunks[u] = spline(pts, 6)
        for j in range(4):  # toes that grip the floor
            a = j / 4 * TAU + seed
            d, long = polar(a), r * q.uniform(2.0, 3.4)
            b, m, e = p + d * r * 0.7, p + d * (r + long * 0.45) + polar(a + 1.57) * 0.3 * s[j], p + d * (r + long)
            if c.off_way(e.x, e.y) < 5.0:
                continue
            parts.append(rope([(*(p + d * r * 0.35).to_2d(), g + 1.9 * r + 0.5, r * 0.34), (*(p + d * (r * 1.25)).to_2d(), g + 0.62 * r, r * 0.44), (m.x, m.y, c.ground(m.x, m.y) + 0.1, r * 0.3), (e.x, e.y, c.ground(e.x, e.y) - 0.35, r * 0.12)], 4, None, skin(seed + j), steps=2, name="Toe"))
        boxes.append(box((p.x, p.y, h / 2), (r * 2.1, r * 2.1, h)))
        for j, turn in enumerate((q.uniform(0.2, 1.0), q.uniform(2.2, 3.0), q.uniform(3.6, 5.6))):  # arms along the roof that go back into the rock
            d = polar(turn)
            e, m = p + d * (2.6 + r), p + d * (1.2 + r * 0.6)
            parts.append(rope([(p.x + s[0], p.y, h - 1.3, r * 0.55), (m.x, m.y, (h - 1.3) * 0.45 + c.roof(e.x, e.y) * 0.55 + 0.1, r * 0.42), (e.x, e.y, c.roof(e.x, e.y) + 0.45, r * 0.28)], 5, None, skin(seed + j), steps=2, name="Arm"))
    # the hanging ones
    place, n = [], 21
    for i in range(n):
        u = (i + 0.5) / n + rng.uniform(-0.012, 0.012)
        if any(abs(u - b) * 24 < r + 0.35 for b, r, _ in big):
            continue
        place.append(u)
    for i, u in enumerate(place):
        p = line(u) + V((0, rng.uniform(-0.55, 0.55), 0))
        r = rng.choice((0.13, 0.17, 0.22, 0.3))
        g, h = c.ground(p.x, p.y), c.over(p.x, p.y, 0.5)[0]
        down = g - 0.4 if i % 3 != 1 else g + rng.uniform(1.2, 3.6)
        bow, swing, f = rng.uniform(0.25, 0.6), rng.uniform(0, 6), rng.uniform(4.5, 7.5)
        pts = []
        for t in (0, 0.07, 0.22, 0.42, 0.64, 0.84, 1.0):
            w = (1.9, 1.35, 1.0, 0.9, 0.8, 0.65, 0.45 if down < g else 0.0)[len(pts)]
            pts.append((p.x + bow * math.sin(t * f + swing) * min(t * 4, 1), p.y + bow * 0.6 * math.cos(t * f * 0.8 + swing) * min(t * 4, 1), h + 0.5 + (down - h - 0.5) * t, r * w))
        parts.append(rope(pts, 5 if r > 0.2 else 4, None, skin(i, 0.2), steps=2 if r > 0.15 else 1, name="Strand"))
        mid = V(pts[3][:3])
        for j in range(1 + i % 2):  # finer ones that part from it
            a, long = rng.uniform(0, TAU), rng.uniform(1.6, 3.6)
            s = V(pts[2 + j][:3])
            d = polar(a)
            if s.z - long < g + 0.4:
                long = max(s.z - g - 0.6, 0.6)
            parts.append(rope([(*s, r * 0.5), (*(s + d * 0.45 - UP * long * 0.25), r * 0.4), (*(s + d * 0.7 - UP * long * 0.62 + polar(a + 1.5) * 0.2), r * 0.3), (*(s + d * 0.62 - UP * long), 0)], 3, None, skin(i + j, 0.45), steps=1, name="Hair"))
    for a, b, za, zb, r, seed in ((0.16, 0.47, 7.4, 4.4, 0.3, 3), (0.47, 0.73, 7.6, 5.2, 0.36, 4), (0.73, 0.95, 3.2, 5.6, 0.24, 5), (0.16, 0.47, 2.6, 6.0, 0.2, 6)):  # those that crossed over and hold the others together
        p, q = (V(min(trunks[u], key=lambda w: abs(w[2] - z))[:3]) for u, z in ((a, za), (b, zb)))
        pts = [(*p.lerp(q, t).to_2d(), za + (zb - za) * t - 1.0 * math.sin(t * math.pi) + 0.3 * math.sin(t * 9 + seed) * math.sin(t * math.pi), r * w) for t, w in ((0, 1.3), (0.14, 1.15), (0.34, 1.0), (0.55, 0.9), (0.8, 0.9), (1, 1.0))]
        pts = [(x, y + (0.0, 0.6, 0.8, 0.7, 0.45, 0.0)[j] * (1 if seed % 2 else -1), z, w) for j, (x, y, z, w) in enumerate(pts)]
        parts.append(rope(pts, 6, ridged(seed, 0.06), skin(seed), steps=2, spin=1.2, name="Cross"))
    # what the old piece had besides the stump: the store at the other wall and the roots that creep along the roof
    store = load(c.files["wood"], "Store", lambda p: p[:, 1].min() > 8.4 and p[:, 2].max() < 8.6)
    parts.append(store)
    print("ROOTS", {n: sum(len(ob.data.polygons) for ob in parts if ob.name.startswith(n)) for n in ("Big", "Toe", "Arm", "Strand", "Hair", "Cross", "Store")})
    return {"wood": done(parts, "Roots", 0.5, 1.4, 42)}, {"colliders": boxes, "anchors": {}, "note": "Takes the place of cave_root_wood (rack, crates, tub and lantern post are in here again)."}


# ---------------------------------------------------------------- Blue Grotto: the arch


def arch(c):
    """The water got behind a rib of rock and left an arch: smooth, full of scallops, the beds show as bands. Worn steps lead along the wall through it."""
    low, high = (-16.5, -13.0, -1.6), (-0.4, 0.4, 11.8)
    clay = geo.Clay(low, high, 0.2)
    p = clay.p
    q = p + np.stack([geo.noise(p, 2.6, 2), geo.noise(p, 2.6, 5), geo.noise(p, 2.6, 8)], -1) * 0.34
    d = None
    for line in (((-7.6, -3.4, -1.2, 2.9), (-7.6, -3.4, 1.2, 2.25), (-7.5, -3.5, 4.0, 1.75), (-7.5, -3.5, 7.0, 2.05), (-7.6, -3.5, 11.5, 2.9)),  # the old pier is inside this one
                 ((-7.4, -3.8, 7.3, 1.7), (-6.1, -5.3, 8.0, 1.2), (-4.9, -7.0, 7.7, 0.98), (-4.1, -8.3, 6.3, 0.95), (-3.7, -9.1, 4.2, 1.05), (-3.6, -9.5, 2.0, 1.45), (-3.6, -9.7, -1.2, 2.3)),
                 ((-3.9, -8.9, 5.2, 0.95), (-3.7, -9.3, 7.6, 1.0), (-3.5, -9.7, 9.4, 1.6), (-3.4, -9.9, 11.8, 2.8))):
        part = None
        for a, b in zip(line, line[1:]):
            e = geo.limb(q, a[:3], b[:3], a[3], b[3])
            part = e if part is None else geo.smin(part, e, 0.7)
        d = part if d is None else geo.smin(d, part, 0.9)
    for x, y, rx, ry, top in ((-11.6, -8.2, 3.3, 2.6, 0.75), (-12.5, -8.7, 2.7, 2.3, 1.7), (-13.4, -8.9, 2.2, 2.0, 2.75)):  # worn steps behind it, flat on top
        flat = np.hypot((q[..., 0] - x) / rx, (q[..., 1] - y) / ry)
        disc = geo.smax((flat - 1) * min(rx, ry), q[..., 2] - top, 0.35)
        d = geo.smin(d, disc, 0.28)
    h = p[..., 2] + 0.16 * p[..., 0] + geo.noise(p, 5, 3) * 0.6
    steps = np.array([-3.5, -1.2, 0.3, 1.0, 2.5, 2.95, 4.3, 5.0, 5.3, 6.6, 7.3, 8.4, 8.8, 10.0, 12.5])
    push = np.array([0.0, 0.12, -0.1, 0.1, -0.16, 0.06, -0.05, 0.16, -0.06, 0.1, -0.1, 0.12, -0.05, 0.05])
    which = np.clip(np.searchsorted(steps, h) - 1, 0, len(push) - 1)
    f = np.clip((h - steps[which]) / 0.22, 0, 1)
    before = push[np.maximum(which - 1, 0)]
    d = d - (before + (push[which] - before) * f) * np.clip(0.45 + 1.5 * geo.noise(p, 2.6, 12), 0, 1.5) - 0.12 * geo.noise(p, 1.3, 7)
    for i, (at, n) in enumerate((((-5.9, -2.5, 3), (0.75, 0.62, 0.2)), ((-9.1, -3.0, 4), (-0.9, 0.35, 0.1)), ((-2.6, -8.8, 3.6), (0.85, 0.5, -0.1)), ((-4.4, -8.5, 2.2), (-0.7, 0.7, 0.15)), ((-5.3, -5.2, 8.6), (0.5, 0.45, 0.74)), ((-6.0, -2.3, 8.3), (0.7, 0.6, -0.35)), ((-7.3, -1.2, 1.4), (0.2, 0.9, 0.35)))):  # faces where slabs came off
        n = np.array(n) / np.linalg.norm(n)
        q = p - np.array(at)
        d = geo.smax(d, np.minimum(q @ n + 0.15, 2.2 - np.linalg.norm(q, axis=-1)), 0.1)
    rng = np.random.default_rng(4)
    skin_ = np.argwhere(np.abs(d) < 0.12)
    for i in rng.choice(len(skin_), 70, False):  # scallops of the current
        at = clay.p[tuple(skin_[i])]
        if at[2] < 0.6:
            continue
        s = float(rng.uniform(0.55, 1.3))
        grad = np.array([d[tuple(np.minimum(skin_[i] + step, np.array(d.shape) - 1))] - d[tuple(np.maximum(skin_[i] - step, 0))] for step in np.eye(3, dtype=int)], np.float32)
        out = grad / max(np.linalg.norm(grad), 1e-6)
        d = geo.smax(d, s - np.linalg.norm(p - (at + out * (s - 0.36 * s)), axis=-1), 0.14)
    near = np.argwhere((np.hypot(p[..., 0] + 7.6, p[..., 1] + 3.4) < 3.4) & (p[..., 2] > 0.9) & (p[..., 2] < 10.5) & (d > -0.5) & (d < 1.5))
    for i in near:  # never thinner than the old pier it goes round
        i = tuple(i)
        at, n, _, far = c.tree.find_nearest(V([float(x) for x in p[i]]), 2.0)
        if at is not None:
            old = far if (V([float(x) for x in p[i]]) - at).dot(n) > 0 else -far
            d[i] = min(d[i], old - 0.16)
    gap = c.gap(p)[0]
    hidden = lambda v: (geo.sample(gap, clay, v) > 0.3) | (v[:, 2] < -1.2)
    ob = geo.calm(clay.mesh(d, 2100, hidden, 1, 0.01, "Arch"))
    for f in ob.data.polygons:
        f.use_smooth = True

    def tone(v, n):
        h = v[:, 2] + 0.16 * v[:, 0] + geo.noise(v, 5, 3) * 0.6
        which = np.clip(np.searchsorted(steps, h) - 1, 0, len(push) - 1)
        light = np.array([0.5, 0.75, 0.1, 0.85, 0.0, 0.6, 0.35, 1.0, 0.1, 0.7, 0.2, 0.9, 0.3, 0.5])[which] + geo.noise(v, 1.6, 21) * 0.35
        band = np.clip(light, 0, 1)
        col = geo.blend(np.array(rgb(146, 122, 106)), np.array(rgb(244, 226, 196)), band)
        up = geo.step(0.4, 0.85, n[:, 2]) * np.clip(0.55 + geo.noise(v, 1.6, 4), 0, 1)
        col = geo.blend(col, np.array(rgb(126, 150, 108)), up * 0.55)  # algae
        return geo.blend(col, np.array(cv.GAP), geo.step(-0.3, -0.9, n[:, 2]) * 0.35)
    geo.paint(ob, tone)
    ob = done([ob], "Arch", 0.6, 1.5, 50, 0.06, 0, (0.5, 0.48, 0.52))
    boxes = [box((-7.5, -3.5, 5.0), (3.4, 3.4, 11.0)), box((-3.6, -9.4, 2.6), (2.5, 2.5, 6.0)), box((-5.6, -6.2, 8.0), (4.6, 1.9, 1.9), -52), box((-3.3, -10.6, 7.2), (2.2, 3.0, 3.0)),
             box((-11.6, -8.2, 0.2), (5.2, 4.0, 1.1), 0, True), box((-12.5, -8.7, 0.7), (4.2, 3.5, 2.0), 0, True), box((-13.4, -8.9, 1.2), (3.3, 3.0, 3.1), 0, True)]
    return {"stone": ob}, {"colliders": boxes, "anchors": {"gate": {"at": [5.6, 0, -6.3]}}, "note": "Arch in BlueGrotto, about 4 wide and 6 high inside, one leg is the old pier; the three worn steps are boxes to walk on."}


# ---------------------------------------------------------------- Mole Run: the amber

RIND, AMBER, LIGHT, INK = rgb(34, 25, 19), rgb(58, 37, 21), rgb(106, 68, 32), rgb(12, 9, 8)
CRUST = rgb(92, 78, 62)
WINDOWS = ((-2.75, 4.9, 0.95, "leaf", 0.5, 1.15), (-1.15, 3.75, 0.95, "fly", -0.35, 1.0), (-1.75, 6.9, 0.6, "fly", 2.6, 0.5), (-3.0, 1.9, 0.85, "leaf", -0.9, 1.0))  # x, z, radius: clear places, and what sits in them


def amber(c):
    """One flow: it comes out of a cleft high in the wall, runs down over the beds in sheets and noses and has set on the floor as a cake.
    Leaves and insects that it caught are dark shapes in the places where it is thin."""
    rng, parts = random.Random(12), []
    x0, top = -1.9, 9.6
    cols, rows = 25, 36
    # where the wall is, smoothed: the flow does not follow every joint
    zs, us = np.linspace(top, 0.15, rows), np.linspace(-1, 1, cols)
    half = lambda z: 0.42 + 2.5 * (1 - min(max((z - 0.1) / (top - 0.1), 0), 1)) ** 0.8 + (0.35 * math.exp(-((z - 6.1) / 0.6) ** 2) + 0.5 * math.exp(-((z - 3.2) / 0.7) ** 2))
    mid = lambda z: x0 + 0.35 * math.sin(z * 0.55 + 0.6) + 0.05 * z
    deep = np.zeros((rows, cols))
    for j, z in enumerate(zs):
        for i, u in enumerate(us):
            p, _ = c.wall((mid(z) + u * half(z), 4.0, max(z, 0.9)), (0, 1, 0))
            deep[j, i] = p.y
    rock = deep.copy()
    for _ in range(5):
        pad = np.pad(deep, 1, mode="edge")
        deep = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:] + 2 * deep) / 6
    for j in range(1, rows):  # below an edge it hangs free for a while
        deep[j] = np.maximum(np.minimum(deep[j], deep[j - 1] + 0.1), deep[j] - 1.0)
    strands = [(rng.uniform(-0.9, 0.9), rng.uniform(0, 6), rng.uniform(0.1, 0.17), rng.uniform(0.45, 1.0)) for _ in range(11)]
    fronts = [(7.7, 0.9, 0.3), (6.0, 1.7, 0.5), (4.6, 0.4, 0.35), (3.1, 2.6, 0.6), (1.5, 4.0, 0.4)]  # where a later run stopped over an older one
    thick, clear = np.zeros((rows, cols)), np.zeros((rows, cols))
    for j, z in enumerate(zs):
        t = (top - z) / top
        for i, u in enumerate(us):
            ridge = max(a * math.exp(-((u - (s * (0.25 + 0.75 * min(t * 1.6, 1)) + 0.07 * math.sin(z * 1.1 + f))) / w) ** 2) for s, f, w, a in strands)
            body = (1 - abs(u) ** 2.6)
            run = 0
            for zf, f, a in fronts:
                edge = zf + 0.55 * math.sin(u * 3.1 + f) + 0.35 * math.sin(u * 7.3 + f * 2) - 0.5 * ridge
                over = z - edge
                if over > 0:
                    run = max(run, a * math.exp(-over / 1.1) * min(over / 0.12, 1))
            thick[j, i] = body * (0.28 + 0.42 * ridge + run * (0.6 + 0.6 * ridge)) * min(0.35 + t * 2.2, 1) - 0.5 * abs(u) ** 9 - 0.06
            clear[j, i] = max(math.exp(-(((mid(z) + u * half(z) - wx) ** 2 + (z - wz) ** 2) / wr**2) ** 2) for wx, wz, wr, *_ in WINDOWS)
            thick[j, i] += (0.72 - thick[j, i]) * clear[j, i] * 0.9
    grid, tones, out = [], [], []
    lit = np.zeros((rows, cols))
    for j, z in enumerate(zs):
        row, paint, o = [], [], []
        for i, u in enumerate(us):
            x = mid(z) + u * half(z) + 0.05 * math.sin(z * 3 + i)
            e = abs(u) > 0.97
            y = min(deep[j, i], rock[j, i] + 0.0) - thick[j, i] if not e else rock[j, i] + 0.35
            y = min(y, rock[j, i] - 0.03) if abs(u) < 0.86 else y
            p = V((x, y, z))
            row.append(p)
            stand = max(rock[j, i] - y, 0)
            f = 0.3 + 0.55 * wave((x * 1.6, 0, z * 0.45), 1.0, 3) + 0.35 * min(stand / 1.0, 1)
            lit[j, i] = f
            tone = mix(RIND, AMBER, min(max(f * 1.5, 0), 1))
            tone = mix(tone, LIGHT, min(max(f - 0.5, 0) * 1.5, 0.75))
            dust = min(max(0.35 + 1.5 * wave((x * 1.1, 0, z * 0.6), 0.9, 11) + 0.9 * wave((x * 3, 0, z * 1.5), 0.9, 12), 0), 0.85)
            tone = mix(tone, CRUST, dust * (1 - min(clear[j, i] * 1.3, 1)))
            tone = mix(tone, LIGHT, clear[j, i] * 0.85)
            under = thick[j, i] - (thick[j + 1, i] if j + 1 < rows else thick[j, i])
            tone = mix(tone, RIND, min(min(max(under, 0) * 1.8, 0.6) + 0.7 * max(abs(u) - 0.72, 0) / 0.28, 1))
            paint.append(tone)
        grid.append(row), tones.append(paint)
    body = sheet(grid, tones, (0, -1, 0), "Flow")
    parts.append(body)
    # the cleft: two lips of dark rock, the flow wells up between them
    dull = lambda col: tuple(a * b * 0.9 for a, b in zip(col, cv.SLATE))
    for i, (s, z, w, h, out_) in enumerate(((-1, 10.9, 1.0, 1.5, 0.15), (-1, 9.5, 1.15, 1.7, 0.3), (-1, 7.9, 0.95, 1.5, 0.2), (1, 10.6, 0.9, 1.3, 0.2), (1, 9.1, 0.8, 1.6, 0.3), (1, 7.7, 0.7, 1.2, 0.15))):  # broken edges of the cleft
        x = mid(min(z, top)) + s * (w * 0.5 + (0.28 if z > 10 else 0.42 if z > 8.5 else 0.72))
        y = c.wall((x, 4.0, z), (0, 1, 0))[0].y
        lip = cv.lump((x, y + 0.45 - out_, z), (w, 1.5, h), 60 + i, 10, 1.0, None, V((0.15 * s, -0.2, 1)).normalized())
        col = lip.data.color_attributes["Col"].data
        for d in col:
            d.color = (*dull(d.color[:3]), 1)
        lip.name = "Lip"
        parts.append(lip)
    dark = [[V((mid(top) + u * w, c.wall((mid(top) + u * w, 4.0, z), (0, 1, 0))[0].y - 0.1, z)) for u in (-1, 0, 1)] for z, w in ((top + 1.5, 0.05), (top + 0.9, 0.3), (top, 0.5), (top - 0.8, 0.6))]
    parts.append(sheet(dark, [[(0.05, 0.035, 0.03)] * 3] * 4, (0, -1, 0), "Cleft"))
    hull = k._tree_of(body)

    def nose(p, long, fat, seed):
        """Drop that set while it ran: neck, belly, tip."""
        pts = [(p.x, p.y + 0.45, p.z + 0.5, fat * 1.3), (p.x, p.y + 0.06, p.z + 0.05, fat * 1.2), (p.x + 0.02, p.y - 0.02, p.z - long * 0.4, fat * 0.55), (p.x, p.y - 0.03, p.z - long * 0.74, fat * 0.72), (p.x, p.y - 0.03, p.z - long * 0.93, fat * 0.5), (p.x, p.y - 0.03, p.z - long, 0)]
        return rope(pts, 6, None, lambda q, i, s, t: mix(mix(RIND, AMBER, min(t * 2, 1)), LIGHT, max(t - 0.5, 0) * 1.2), flat=True, name="Nose")
    used = []
    for zf, f, a in fronts[:4]:
        for u in np.linspace(-0.82, 0.82, 9):
            edge = zf + 0.55 * math.sin(u * 3.1 + f) + 0.35 * math.sin(u * 7.3 + f * 2)
            i, j = int(round((u + 1) / 2 * (cols - 1))), int(np.argmin(np.abs(zs - edge)))
            p = grid[max(j - 1, 0)][i]
            if thick[max(j - 1, 0), i] < 0.42 or rng.random() < 0.25 or any((p - q).length < 0.75 for q in used) or p.z < 2.0 or clear[j, i] > 0.3 or clear[min(j + 2, rows - 1), i] > 0.3:
                continue
            used.append(p)
            long = rng.uniform(0.5, 1.7)
            ob = nose(p, long, rng.uniform(0.13, 0.24), len(used))
            ob.data.flip_normals()
            parts.append(ob)
    # thin curtains that hang free in front of the flow, from the edges where a run stopped; gathered in folds, the lower edge in drips
    for z0, u0, u1, long, seed in ((6.15, 0.1, 0.96, 1.7, 2), (5.5, -0.98, -0.5, 2.1, 3), (2.9, 0.1, 0.9, 1.1, 5)):
        tongues = max(round((u1 - u0) * 4.2), 2)
        n = tongues * 4 + 1
        front, back, tf = [], [], []
        for j in range(5):
            t = j / 4
            f, g, paint = [], [], []
            for i in range(n):
                u, e = u0 + (u1 - u0) * i / (n - 1), i / (n - 1)
                bow = abs(math.sin(e * math.pi * tongues)) ** 0.7  # 1 in the middle of a tongue
                which = int(min(e * tongues, tongues - 1))
                z = z0 + 0.25 * math.sin(u * 5 + seed)
                x = mid(z) + u * half(z)
                jj, ii = int(np.argmin(np.abs(zs - z))), int(round((u + 1) / 2 * (cols - 1)))
                skin_y = min(grid[max(jj - 1, 0)][ii].y, grid[jj][ii].y)
                drop = long * (0.42 + 0.58 * bow) * (0.55 + 0.45 * math.sin(which * 2.3 + seed) ** 2) * t
                out_ = (0.14 + 0.2 * bow) * math.sin(min(t * 1.5, 1) * math.pi / 2)
                f.append(V((x, skin_y + 0.1 - out_, z - drop)))
                g.append(V((x, skin_y + 0.16, z - drop + 0.04)))
                paint.append(mix(mix(RIND, AMBER, 0.3 + 0.7 * bow), LIGHT, 0.6 * t * bow))
            front.append(f), back.append(g), tf.append(paint)
        parts += [sheet(front, tf, (0, -1, 0), "Veil"), sheet([front[-1], back[-1]], [tf[-1], tf[-1]], -UP, "Veil"), sheet([[row[0] for row in front], [row[0] for row in back]], [[row[0] for row in tf]] * 2, (-1, 0, 0), "Veil"), sheet([[row[-1] for row in front], [row[-1] for row in back]], [[row[-1] for row in tf]] * 2, (1, 0, 0), "Veil")]
    # the cake on the floor: lobes that pushed forward, a rounded rim, folds like those of cooling lava
    n, cx, cy = 30, mid(0) - 0.5, float(deep[-1].mean()) - 0.5
    reach = lambda a: 1 + 0.16 * math.sin(3 * a + 0.5) + 0.12 * math.sin(5 * a + 2) + 0.05 * math.sin(9 * a)
    rowsc, tc = [], []
    for f, h in ((0.0, 0.62), (0.25, 0.56), (0.45, 0.42), (0.52, 0.46), (0.7, 0.3), (0.77, 0.34), (0.9, 0.24), (0.98, 0.1), (1.02, -0.35)):
        row, paint = [], []
        for i in range(n):
            a = i / n * TAU
            x, y = cx + math.cos(a) * 3.9 * reach(a) * f, cy + math.sin(a) * (2.7 if math.sin(a) < 0 else 1.6) * reach(a) * f
            row.append(V((x, y, c.ground(x, y) + h + 0.05 * wave((x, y, 0), 0.5, 2))))
            tone = mix(mix(AMBER, LIGHT, 0.35 * (0.5 + wave((x, y, 0), 0.9, 6))), CRUST, min(max(0.3 + 1.6 * wave((x, y, 0), 1.3, 14), 0), 0.8))
            tone = mix(tone, RIND, 0.75 * f**3 + (0.25 if f in (0.45, 0.7) else 0))
            paint.append(tone)
        rowsc.append(row), tc.append(paint)
    cake = sheet(rowsc, tc, UP, "Cake", True)
    parts.append(cake)
    floor = k._tree_of(cake)
    # what it caught
    def caught(points, faces, at, turn, size, tree, way, tone=INK, mixin=0.25):
        """Flat shape laid on the skin of the resin, in a tone between ink and amber: reads as something inside."""
        verts = []
        for x, y in points:
            x, y = x * size, y * size
            x, y = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
            start = at + (V((x, 0, y)) if abs(way.y) > 0.5 else V((x, y, 0))) - way * 3
            p = tree.ray_cast(start, way, 9)[0]
            if p is None:
                return None
            verts.append(p - way * 0.035)
        ob = solid(verts, faces, [mix(tone, LIGHT, mixin)] * len(verts), "Caught")
        if sum(p.normal.dot(way) for p in ob.data.polygons) > 0:
            ob.data.flip_normals()
        return ob

    def leaf(lobes=6):
        """Two halves with a clear midrib between them, a toothed edge, a stalk."""
        pts, faces = [], []
        for s in (-1, 1):
            b = len(pts)
            for i in range(lobes + 1):
                t = i / lobes
                w = 0.27 * math.sin(math.pi * min(t * 0.9 + 0.06, 1)) ** 0.8 * (1 if i % 2 else 0.72)
                bend = 0.07 * math.sin(t * 2.6)
                pts += [(bend + s * 0.018, t - 0.5), (bend + s * w, t - 0.5 + (0.09 if i % 2 else 0))]
            faces += [f for i in range(lobes) for f in ((b + 2 * i, b + 2 * i + 1, b + 2 * i + 3), (b + 2 * i, b + 2 * i + 3, b + 2 * i + 2))]
        m = len(pts)
        pts += [(-0.02, -0.5), (0.02, -0.5), (0.1, -0.85), (0.06, -0.86)]
        return pts, faces + [(m, m + 1, m + 2), (m, m + 2, m + 3)]

    def fly():
        pts, faces = [], []
        for cx_, cy_, rx, ry in ((0, 0.42, 0.11, 0.1), (0, 0.16, 0.14, 0.18), (0, -0.25, 0.13, 0.27)):
            b = len(pts)
            pts += [(cx_, cy_)] + [(cx_ + rx * math.cos(q * TAU / 7), cy_ + ry * math.sin(q * TAU / 7)) for q in range(7)]
            faces += [(b, b + 1 + q, b + 1 + (q + 1) % 7) for q in range(7)]
        for s in (-1, 1):
            for y, ex, ey, fx, fy in ((0.24, 0.42, 0.5, 0.58, 0.74), (0.14, 0.52, 0.1, 0.78, 0.02), (0.04, 0.42, -0.3, 0.6, -0.62)):  # legs with a knee
                b = len(pts)
                pts += [(s * 0.1, y), (s * 0.1, y - 0.05), (s * ex, ey), (s * ex, ey - 0.05), (s * fx, fy)]
                faces += [(b, b + 1, b + 2), (b + 1, b + 3, b + 2), (b + 2, b + 3, b + 4)]
            b = len(pts)
            pts += [(s * 0.03, 0.52), (s * 0.06, 0.5), (s * 0.26, 0.86)]
            faces += [(b, b + 1, b + 2)]
        return pts, faces

    def wing():
        pts, faces = [], []
        for s in (-1, 1):
            b = len(pts)
            pts += [(s * 0.08, 0.2), (s * 0.5, 0.02), (s * 0.62, -0.34), (s * 0.44, -0.62), (s * 0.18, -0.3)]
            faces += [(b, b + 1, b + 4), (b + 1, b + 2, b + 4), (b + 2, b + 3, b + 4)]
        return pts, faces
    into, down = V((0, 1, 0)), V((0, 0, -1))
    for x, z, _, what, turn, size in WINDOWS:
        for kind, much in ((("wing", 0.72), ("fly", 0.0)) if what == "fly" else (("leaf", 0.22),)):
            pts, faces = {"leaf": leaf, "wing": wing, "fly": fly}[kind]()
            parts.append(caught(pts, faces, V((x, 9, z)), turn, size, hull, into, INK, much))
    for what, x, y, turn, size, much in (("leaf", cx + 1.9, cy - 1.5, 0.8, 1.2, 0.2), ("fly", cx - 1.9, cy - 1.2, -0.5, 0.85, 0.05)):
        pts, faces = {"leaf": leaf, "fly": fly}[what]()
        parts.append(caught(pts, faces, V((x, y, 1)), turn, size, floor, down, INK, much))
    inside = [p for p in parts if p and p.name.startswith("Caught")]
    parts = [p for p in parts if p and p not in inside]
    print("AMBER", {n: sum(len(ob.data.polygons) for ob in parts if ob.name.startswith(n)) for n in ("Flow", "Lip", "Cleft", "Nose", "Veil", "Cake", "Caught")}, "cake at", round(cx, 1), round(cy, 1), "way", round(min(c.off_way(*v.co[:2]) for v in cake.data.vertices), 2))
    boxes = [box((cx, cy + 0.2, 0.0), (5.6, 3.0, 0.9), 0, True)]
    for a, b in ((0.3, 3.4), (3.4, 7.0)):  # the flow itself
        here = np.array([p for row in grid for p in row if a <= p.z <= b and p.y < 90])
        x0_, x1_, y0_, y1_ = *np.percentile(here[:, 0], (8, 92)), np.percentile(here[:, 1], 12), here[:, 1].max()
        boxes.append(box(((x0_ + x1_) / 2, (y0_ + y1_) / 2, (a + b) / 2), (x1_ - x0_, y1_ - y0_, b - a)))
    ob = done(parts, "Amber", 0.4, 0.9, 50, 0.05, 0, (0.5, 0.36, 0.3), 0.03)
    for p in inside:
        k._select([p])
        bpy.ops.object.shade_smooth()
    return {"resin": k.keep([ob, *inside], "Amber")}, {"colliders": boxes, "anchors": {"drip": {"at": [round(-x0, 2), 0.9, round(cy - 1, 2)]}}, "note": "Takes the place of cave_mole_glass and cave_mole_glow."}


# ---------------------------------------------------------------- the rill, for every floor

RILL = ((-4.3, 0.5, 1.15, 0.9, 0.66), (-0.9, -0.5, 1.45, 1.05, 0.36), (2.9, 0.4, 1.8, 1.2, 0.1))  # pools: x, y, half sizes, level of the water


def rill(_):
    """Seep that comes out from under stones at -X and steps down through three pools with rims of lime; it ends where the ground takes it."""
    path = [V((-6.3, 0.2)), V((-4.3, 0.5)), V((-2.6, 0.1)), V((-0.9, -0.5)), V((1.0, -0.2)), V((3.1, 0.45)), V((5.2, 0.25)), V((6.9, -0.2))]
    half_wide = lambda x: 3.1 * max(1 - abs(x / 7.25) ** 3.2, 0.0) ** 0.5 * (1 + 0.1 * math.sin(x * 1.3) + 0.08 * math.sin(x * 2.9 + 1)) + 0.12
    ring = lambda a, one: 1 + 0.12 * math.sin(3 * a + one[0]) + 0.08 * math.sin(5 * a + 1 + one[0])

    def pool(x, y, one):
        a = math.atan2((y - one[1]) / one[3], (x - one[0]) / one[2])
        return math.hypot((x - one[0]) / one[2], (y - one[1]) / one[3]) / ring(a, one)

    def height(x, y):
        """(ground, distance to the nearest pool, 1 = its shore, distance to the run)"""
        off = min((V((x, y)) - a.lerp(b, min(max((V((x, y)) - a).dot(b - a) / (b - a).length_squared, 0), 1))).length for a, b in zip(path, path[1:]))
        edges = (-2.75 + 0.35 * math.sin(y * 2), 0.95 + 0.4 * math.sin(y * 1.7 + 1))
        z = 0.74 if x < edges[0] else 0.43 if x < edges[1] else 0.17  # flat treads, a short riser between them
        z += 0.07 * wave((x, y, 0), 0.9, 1) - 0.1 * min(off / 2.5, 1)
        best = 9
        for one in RILL:
            d = pool(x, y, one)
            best = min(best, d)
            rim = one[4] + 0.06 + 0.07 * min((d - 1) / 0.12, 1)
            if d < 1.0:
                return one[4] + 0.06 - 0.4 * (1 - d**3), d, off
            if d < 1.42:
                f = max(d - 1.12, 0) / 0.3
                z = rim + (z - rim) * f * f
        if off < 0.36 and best > 0.97:
            z -= 0.16 * (1 - (off / 0.36) ** 2)
        return z, best, off

    nx, ny, rows, tones = 42, 17, [], []
    for i in range(nx):
        row, paint = [], []
        for j in range(ny):
            x = -7.2 + 14.4 * i / (nx - 1)
            v = -1 + 2 * j / (ny - 1)
            y = v * half_wide(x) + 0.1 * math.sin(x)
            for one in RILL:  # corners near a shore go onto it
                d = pool(x, y, one)
                if 0.84 < d < 1.13:
                    x, y = one[0] + (x - one[0]) / d, one[1] + (y - one[1]) / d
            z, d, off = height(x, y)
            rim = max(abs(v), 0)
            fall = geo.step(0.5, 1.0, np.float64(rim)) if d > 1.1 else 0.0
            tail = max(geo.step(4.9, 7.2, np.float64(x)), geo.step(5.9, 7.2, np.float64(-x)))
            fall = max(float(fall), float(tail))
            z = z * (1 - fall) - 0.55 * fall
            row.append(V((x, y, z)))
            tone = mix(cv.SIDE, cv.TOP, 0.45 + 0.6 * wave((x, y, 0), 1.2, 3))
            tone = mix(tone, cv.GAP, 0.5 * max(wave((x, y, 0), 2.0, 5) + 0.1, 0))
            if d < 0.97:
                tone = mix(rgb(84, 92, 86), rgb(150, 144, 122), d**3)
            elif d < 1.2:
                tone = mix(tone, rgb(226, 206, 170), 0.55 * (1.2 - d) / 0.2 * (0.6 + 0.8 * wave((x, y, 3), 0.7, 2)))  # a little lime at the shore
            elif off < 0.5:
                tone = mix(rgb(112, 112, 102), tone, off / 0.5)
            paint.append(mix(tone, rgb(98, 82, 70), min(max(0.24 - z, 0) * 2.2, 0.85) if d > 1.1 else 0))
        rows.append(row), tones.append(paint)
    bed = sheet(rows, tones, UP, "Bed")
    parts, rng = [bed], random.Random(2)
    for x, y, s, h in ((-6.0, 1.15, 1.9, 1.5), (-6.35, -0.7, 1.6, 1.25), (-5.2, -1.7, 1.0, 0.8), (-4.9, 2.1, 0.9, 0.6), (-2.7, 1.9, 1.1, 0.55), (0.9, 1.6, 1.2, 0.5), (1.2, -1.75, 0.9, 0.5), (4.9, -1.5, 1.0, 0.45), (5.7, 1.3, 0.8, 0.4)):
        z = max(height(x, y)[0] * 0.7, -0.1)
        parts.append(cv.lump((x, y, z + h * 0.06), (s * 1.25, s, h), int(x * 31) % 101 + 7, 10, 1.0, None, V((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 1)).normalized()))
    stone = done(parts, "Rill", 0.45, 0.8, 42, 0.05, 0, (0.5, 0.48, 0.52))
    ground = k._tree_of(stone)
    wet, shallow, deep = [], rgb(104, 124, 116), rgb(38, 62, 64)
    for one in RILL:
        n, rings, paints = 20, [], []
        for f in (0.0, 0.62, 1.0):
            a = [i / n * TAU for i in range(n)]
            rings.append([V((one[0] + math.cos(q) * one[2] * ring(q, one) * f, one[1] + math.sin(q) * one[3] * ring(q, one) * f, one[4])) for q in a])
            paints.append([mix(deep, shallow, f**2)] * n)
        wet.append(sheet(rings, paints, UP, "Pool", True))
    fine, run, paints = spline([(p.x, p.y, 0) for p in path], 6), [], []

    def close():
        if len(run) > 1:
            wet.append(sheet(list(run), list(paints), UP, "Run"))
        run.clear(), paints.clear()
    for i, p in enumerate(fine):  # a film that lies on the bed from one pool to the next
        d = V(fine[min(i + 1, len(fine) - 1)][:2]) - V(fine[max(i - 1, 0)][:2])
        s = V((-d.y, d.x)).normalized() * (0.32 + 0.06 * math.sin(i * 1.3))
        if min(pool(p[0], p[1], one) for one in RILL) < 0.9 or p[0] < -5.0:
            close()
            continue
        line = []
        for q in (-1, 0, 1):
            x, y = p[0] + s.x * q, p[1] + s.y * q
            hit = ground.ray_cast(V((x, y, 4)), -UP, 9)[0]
            line.append(V((x, y, (hit.z if hit else 0) + (0.07 if q == 0 else 0.035))))
        run.append(line), paints.append([shallow, mix(shallow, deep, 0.4), shallow])
    close()
    water = k.keep(wet, "Water")
    k._select([water])
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(60))
    boxes = [box((-4.4, 0.1, 0.1), (3.2, 3.2, 1.1), 0, True), box((-0.9, 0.0, -0.05), (3.8, 3.4, 0.8), 0, True)]
    return {"stone": stone, "water": water}, {"colliders": boxes, "anchors": {"spring": {"at": [6.0, 1.0, 0.1]}, "end": {"at": [-6.8, 0, -0.3]}}, "note": "Origin on the ground in the middle; the spring is at +X, the water runs towards -X. Its border ends 0.55 below the ground."}


# ---------------------------------------------------------------- pictures, files

BUILD = {"columns": ("glow", columns), "fungus": ("spore", fungus), "rootwall": ("root", rootwall), "arch": ("blue", arch), "amber": ("mole", amber), "rill": ("glow", rill)}
GONE = {"fungus": ("flesh",), "rootwall": ("wood",), "amber": ("glass", "glow")}
MATERIAL = {"sinter": "Sandstone", "flesh": "SmoothPlastic", "wood": "Wood", "stone": "Slate", "resin": "SmoothPlastic", "water": "SmoothPlastic"}
LAMPS = {  # as in world/MeadowCaves.luau
    "glow": ((34, 1.6, (196, 222, 228)), (20, 1.1, (128, 200, 190)), (24, 1.1, (232, 184, 128))), "spore": ((34, 1.5, (208, 204, 210)), (16, 1.1, (176, 162, 214)), (30, 1.2, (236, 200, 160))),
    "root": ((28, 1.5, (255, 214, 168)), (26, 1.2, (168, 192, 200)), (20, 0.9, (236, 204, 168))), "mole": ((22, 1.1, (246, 206, 156)), (18, 0.9, (232, 190, 146)), (26, 1.2, (188, 200, 204))), "blue": ((26, 1.6, (140, 178, 222)), (24, 1.1, (140, 196, 204)), (18, 1.1, (168, 166, 204)))}
RILLS = {"spore": (-7, -8, 0.0, 75, 1.0), "root": (-11, -5, 0.12, 345, 0.85), "mole": (11, -4, 0.46, 285, 0.7)}  # cave: x, y, z, yaw, scale (Blender axes; the yaw is the same in Roblox)


def dress(ob, kind):
    """Paint plus the grain that Studio lays over slate, sandstone and wood."""
    key = "Dress_" + kind
    m = bpy.data.materials.get(key)
    if not m:
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        m.use_backface_culling = kind not in ("leaves",)
        t, s = m.node_tree, m.node_tree.nodes["Principled BSDF"]
        a, g = t.nodes.new("ShaderNodeVertexColor"), t.nodes.new("ShaderNodeGamma")
        a.layer_name, g.inputs[1].default_value = "Col", 2.2
        t.links.new(a.outputs[0], g.inputs[0])
        out = g.outputs[0]
        if kind == "stone":
            x = t.nodes.new("ShaderNodeMix")
            x.data_type, x.blend_type = "RGBA", "MULTIPLY"
            x.inputs[0].default_value, x.inputs[7].default_value = 1, tuple(v**2.2 for v in cv.SLATE) + (1,)
            t.links.new(out, x.inputs[6])
            out = x.outputs[2]
        s.inputs["Roughness"].default_value = {"resin": 0.42, "water": 0.1, "metal": 0.45, "flesh": 0.6}.get(kind, 0.85)
        if kind in ("stone", "sinter", "wood", "plain", "floor"):
            c, n, b = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeBump")
            w = t.nodes.new("ShaderNodeMapping")
            w.inputs["Scale"].default_value = (0.5, 0.5, 1.4) if kind != "wood" else (2.5, 2.5, 0.35)
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.6, 6
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.55 if kind != "sinter" else 0.3, 0.25
            t.links.new(c.outputs["Object"], w.inputs[0]), t.links.new(w.outputs[0], n.inputs["Vector"])
            t.links.new(n.outputs[0], b.inputs["Height"]), t.links.new(b.outputs[0], s.inputs["Normal"])
        t.links.new(out, s.inputs["Base Color"])
        if kind == "glow":
            t.links.new(out, s.inputs["Emission Color"])
            s.inputs["Emission Strength"].default_value = 1.5
        if kind == "water":
            s.inputs["Alpha"].default_value = 0.75
    ob.data.materials.clear()
    ob.data.materials.append(m)


def shoot(path, eye, to, lens=17, size=(1200, 800)):
    s = bpy.context.scene
    s.camera.data.lens, s.camera.location = lens, eye
    s.camera.rotation_euler = (V(to) - V(eye)).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = size
    s.render.filepath = f"{path}.png"
    bpy.ops.render.render(write_still=True)


def studio(power):
    qt.studio()
    bpy.data.objects["Sun"].data.energy = power
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.24 if power == 0 else 0.55


VIEWS = {
    "columns": {"way": ((-17, 4.5, 5), (-5, -8, 5)), "lift": ((3, 1, 5), (-12, -7, 6)), "door": ((0, 15, 5), (-7, -6, 6)), "under": ((-5.5, 0, 5), (-9, -7.5, 9)), "right": ((-4, 2, 5), (10, 8, 5)), "heads": ((-3.5, -2, 5), (-9.5, -7, 13))},
    "fungus": {"way": ((3, 0, 5), (0, -17, 8)), "near": ((5, -9, 5), (1, -18, 5)), "left": ((-12, -6, 5), (0, -17, 9)), "foot": ((3, -11.5, 4), (1.5, -19, 1.5)), "door": ((-14, 15, 5), (0, -15, 9)), "hat": ((9, 3, 6), (0, -14, 15)), "rill": ((-3, 3, 5), (-6, -9, 1))},
    "rootwall": {"way": ((-8, 3, 5), (5, -9, 5)), "mid": ((2, 2, 5), (3, -10, 5)), "door": ((16, 0, 5), (0, -9, 5)), "near": ((6, -4, 5), (1, -9.5, 6)), "behind": ((-13, -2, 5), (3, -9, 5)), "store": ((2, 0, 5), (0, 13, 4)), "heads": ((1, -1, 5), (2, -9, 9.5)), "rill": ((-3, 2, 5), (-11, -5.5, 1))},
    "arch": {"way": ((6, -5, 5), (-9, -7, 5)), "mid": ((1, 1, 5), (-8, -8, 4.5)), "door": ((-3, 8, 5), (-8, -8, 5)), "near": ((-5.5, -3.2, 5), (-8.5, -8.5, 4)), "mouth": ((12, -14, 5), (-8, -6, 5))},
    "amber": {"way": ((-2, -1, 5), (-1.6, 12, 4.5)), "left": ((-8, 1, 5), (-1, 11, 4)), "right": ((5, 1, 5), (-2, 11, 4)), "near": ((-2, 5.2, 4.5), (-2, 11, 4)), "foot": ((-3.5, 4.5, 5), (-2, 9.5, 0.5)), "cleft": ((-3.2, 4.0, 5), (-1.8, 11, 8.5)), "rill": ((2, -1.5, 5), (11, -4, 1))},
}


def scene(c, folder, new, gone, args, tag):
    """The cave as it is in the game with the new pieces in it."""
    for piece, file in c.files.items():
        if piece in gone:
            continue
        ob = load(file, f"old_{piece}")
        k._select([ob])
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(34))
        if piece == "floor":  # its paint is slate already
            dress(ob, "floor")
        else:
            dress(ob, {"glass": "flesh"}.get(piece, piece))
    ground = cv.terrain(c)
    dress(ground, "plain")
    for piece, ob in new:
        dress(ob, piece)
    if c.name in RILLS:
        x, y, z, yaw, size = RILLS[c.name]
        for piece in ("stone", "water"):
            ob = load(folder / "final" / f"cave_rill_{piece}.json", f"rill_{piece}")
            ob.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(size, 4))
            k._select([ob])
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(42))
            dress(ob, piece)
    studio(0)
    bpy.data.objects["Sun"].hide_render = True
    facts = json.loads((cv.ROOT / "world/anchors/caves.json").read_text(encoding="utf-8"))[f"cave_{c.name}"]["anchors"]
    for i, (reach, bright, color) in enumerate(LAMPS[c.name]):
        x, z, y = facts[f"lamp_{i + 1}"]["at"]
        cv.lamp((-x, y, z), 3.9 * bright * reach**2, rgb(*color), 0.8)


def run(folder, names, args):
    (folder / "final").mkdir(exist_ok=True)
    table = {}
    for name in names:
        cv.clear()
        cave, build = BUILD[name]
        c = Room(cave, folder)
        pieces, facts = build(c)
        for m, ob in pieces.items():
            ob.name = f"cave_{name}_{m}"
            k.export(ob, folder / "final" / f"{ob.name}.json", {"material": MATERIAL[m]})
        print("TOTAL", name, {m: tris(ob) for m, ob in pieces.items()})
        if name != "rill":
            cv.way_of_detail(c, pieces, facts["colliders"])
        size = np.array([v.co[:] for ob in pieces.values() for v in ob.data.vertices])
        size = size.max(0) - size.min(0)
        table[f"cave_{name}"] = {"size": [round(float(size[i]), 1) for i in (0, 2, 1)], "triangles": {m: tris(ob) for m, ob in pieces.items()}, "materials": {m: MATERIAL[m] for m in pieces}, "anchors": facts["anchors"], "colliders": facts["colliders"], "far": False,
                                 "place": None if name == "rill" else [c.middle[0], c.floor, c.middle[2]], "note": facts["note"]}
        if "--quick" in args:
            continue
        want = [a[7:] for a in args if a.startswith("--shot=")]
        if "--alone" in args or name == "rill":
            studio(3.0)
            for m, ob in pieces.items():
                dress(ob, m)
            points = np.array([v.co[:] for ob in pieces.values() for v in ob.data.vertices])
            mid, far = (points.max(0) + points.min(0)) / 2, float(np.linalg.norm(points.max(0) - points.min(0)))
            for n, d in (("a", (0.5, 1, 0.45)), ("b", (-0.9, 0.7, 0.35)), ("c", (0.2, 0.7, 1.2))) if name != "rill" else (("a", (0.6, -1, 0.7)), ("b", (-0.9, -0.5, 0.35)), ("c", (0.1, -0.5, 1.5))):
                d = V(d).normalized()
                if not want or n in want:
                    shoot(folder / f"{name}_alone_{n}", V(mid) + d * far * (1.0 if name != "rill" else 0.85), mid, 35)
        else:
            scene(c, folder, list(pieces.items()), GONE.get(name, ()), args, name)
            for n, (eye, to) in VIEWS[name].items():
                if not want or n in want:
                    shoot(folder / f"{name}_{n}", eye, to)
    return table


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    want = [a for a in args[1:] if not a.startswith("--")] or list(BUILD)
    table = run(Path(args[0]), want, args)
    file = cv.ROOT / "world/anchors/caves3.json"
    old = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    if "cave_rill" in table:
        table["cave_rill"]["places"] = {}
        for name, (x, y, z, yaw, size) in RILLS.items():
            c = Room(name, Path(args[0]))
            table["cave_rill"]["places"][name] = {"at": [round(c.middle[0] - x, 2), round(c.floor + z, 2), round(c.middle[2] + y, 2)], "yaw": yaw, "scale": size}
    if "--dry" not in args:
        file.write_text(json.dumps({**old, **table}, indent=1) + "\n", encoding="utf-8")
