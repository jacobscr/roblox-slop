"""Planets, moons, rocks and large beings of the Starsea, written as mesh JSON.

  blender -b --factory-startup --python tools/model/space_bodies.py -- OUT_DIR [name ...]

Axes as in Roblox: 1 unit = 1 stud, Y up, front -Z, origin in the middle. Colours are meant for a white part (no tint).
space_globe_*   radius 420, pieces _rock, _cloud, and _ice (torn ring of Pompom) or _glow (fissures of Glimmer)
space_rock_*    about 40 large, made to be scaled from 10 to 160; space_rock_hole has a free passage along Z, 90 wide
space_moon_*, space_isle, space_comet, space_whale_* (pieces turn around the anchors), space_shoal, space_pillar_*
Anchors and sizes: world/anchors/space_bodies.json
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
from backdrop import nets, noise

A = lambda *v: np.array(v, float)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
ANCHORS = {}


def hue(code):
    return A(*(int(code[i : i + 2], 16) for i in (1, 3, 5)))


def blend(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def fbm(p, size, octaves=5, seed=0.0, keep=0.5):
    total, loud = 0, 1.0
    for i in range(octaves):
        total = total + noise(p[..., 0] * size + seed * 1.7, p[..., 1] * size + seed * 2.3, p[..., 2] * size + seed + i * 7.1) * loud
        size, loud = size * 2.03, loud * keep
    return total


def ridges(p, size, octaves=4, seed=0.0):
    """Sharp crests, 0..1: folded noise, small crests only on the large ones."""
    total, loud, weight, whole = 0, 1.0, 1.0, 0
    for i in range(octaves):
        r = np.clip(1 - np.abs(noise(p[..., 0] * size + seed, p[..., 1] * size - seed, p[..., 2] * size + i * 5.3)) * 1.7, 0, 1) ** 2
        total, whole = total + r * weight * loud, whole + loud
        weight = np.clip(r * 1.6, 0, 1)
        size, loud = size * 2.1, loud * 0.5
    return total / whole


def warped(p, size, by, seed=0.0):
    return p + by * np.stack([noise(p[..., 0] * size + seed + 31 * i, p[..., 1] * size, p[..., 2] * size - 17 * i) for i in range(3)], -1)


# Triangles: every corner has its own normal and colour, `write` joins what is equal ---------------------------------

class Soup:
    def __init__(self, p=None, n=None, c=None):
        none = np.zeros((0, 3, 3))
        self.p, self.n, self.c = (none if a is None else np.asarray(a, float) for a in (p, n, c))

    def __add__(self, other):
        return Soup(*(np.concatenate([getattr(self, k), getattr(other, k)]) for k in "pnc"))

    def moved(self, by=(0, 0, 0), turn=None, scale=1.0):
        turn = np.eye(3) if turn is None else turn
        return Soup(self.p * scale @ turn.T + A(*by), self.n @ turn.T, self.c)

    def mirrored(self):
        flip = A(-1, 1, 1)
        return Soup((self.p * flip)[:, ::-1], (self.n * flip)[:, ::-1], self.c[:, ::-1])


def write(folder, name, soup, material="SmoothPlastic", double=False, most=15000):
    p, n, c = soup.p.round(2), unit(soup.n).round(3), np.clip(soup.c, 0, 255).round()
    size = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    if not double:  # a soft normal must not look away from its own triangle: dark specks
        own = unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))[:, None]
        dot = (n * own).sum(-1, keepdims=True)
        n = np.where(dot < 0.12, unit(n + own * (0.25 - dot)), n).round(3)
    p, n, c = (a[size > 2e-2] for a in (p, n, c))
    points, at = np.unique(np.concatenate([p, c], -1).reshape(-1, 6), axis=0, return_inverse=True)
    normals, own = np.unique(n.reshape(-1, 3), axis=0, return_inverse=True)
    faces = np.concatenate([at.reshape(-1, 3), own.reshape(-1, 3)], 1)
    info = {"material": material, **({"double": True} if double else {})}
    data = {"name": name, "v": points[:, :3].round(2).tolist(), "c": points[:, 3:].astype(int).tolist(), "n": normals.round(3).tolist(), "f": faces.tolist(), "info": info}
    (folder / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")))
    box = points[:, :3]
    print("MADE", name, len(faces), "triangles,", len(points), "points, size", np.ptp(box, 0).round(1).tolist(), "middle", ((box.max(0) + box.min(0)) / 2).round(1).tolist(), "" if len(faces) <= most else "TOO MANY")
    ANCHORS.setdefault("_pieces", {})[name] = {"triangles": len(faces), "low": box.min(0).round(1).tolist(), "high": box.max(0).round(1).tolist(), "material": material}


def cross_of(v, f):
    return np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])


def smooth_normals(v, f, rounds=0):
    n = np.zeros_like(v)
    c = cross_of(v, f)
    for i in range(3):
        np.add.at(n, f[:, i], c)
    n = unit(n)
    for _ in range(rounds):
        wide = n * 1.0
        for i in range(3):
            for j in (1, 2):
                np.add.at(wide, f[:, i], n[f[:, (i + j) % 3]] * 0.5)
        n = unit(wide)
    return n


def bent(v, f, limit=35, soft=1.0):
    """One normal per corner: soft over flat bends, hard where two faces meet at more than `limit` degrees."""
    c = cross_of(v, f)
    size = np.linalg.norm(c, axis=1)
    own = c / np.maximum(size, 1e-9)[:, None]
    near = [[] for _ in v]
    for k, t in enumerate(f):
        for i in t:
            near[i].append(k)
    out, low = np.zeros((len(f), 3, 3)), math.cos(math.radians(limit))
    for k, t in enumerate(f):
        for i in range(3):
            g = np.array(near[t[i]])
            g = g[own[g] @ own[k] > low]
            out[k, i] = (own[g] * np.sqrt(size[g])[:, None]).sum(0) if len(g) else own[k]
    return unit(unit(out) * soft + own[:, None] * (1 - soft))


def thinner(v, f, goal, relax=0.3):
    import bpy

    mesh = bpy.data.meshes.new("m")
    used = np.unique(f)
    at = np.full(len(v), -1)
    at[used] = np.arange(len(used))
    mesh.from_pydata(v[used].tolist(), [], at[f].tolist())
    ob = bpy.data.objects.new("m", mesh)
    bpy.context.scene.collection.objects.link(ob)
    if relax:
        m = ob.modifiers.new("relax", "SMOOTH")
        m.factor, m.iterations = relax, 1
    m = ob.modifiers.new("less", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = min(1, goal / len(f)), True
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = np.array([p.co for p in done.vertices], float), np.array([p.vertices for p in done.polygons])
    bpy.data.objects.remove(ob)
    size = np.linalg.norm(cross_of(*out), axis=1)
    return out[0], out[1][size > 1e-3]


def largest(v, f):
    group = np.arange(len(v))
    while True:
        least, after = group[f].min(1), group.copy()
        for i in range(3):
            np.minimum.at(after, f[:, i], least)
        if (after == group).all():
            return v, f[group[f[:, 0]] == np.bincount(group[f[:, 0]]).argmax()]
        group = after


def ball(steps):
    """Points and faces of an evenly divided ball (20 * 4^steps faces)."""
    g = (1 + 5 ** 0.5) / 2
    v = unit(A(*[[-1, g, 0], [1, g, 0], [-1, -g, 0], [1, -g, 0], [0, -1, g], [0, 1, g], [0, -1, -g], [0, 1, -g], [g, 0, -1], [g, 0, 1], [-g, 0, -1], [-g, 0, 1]]))
    f = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    for _ in range(steps):
        edges = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        pairs, at = np.unique(edges, axis=0, return_inverse=True)
        a, b, c = (at.reshape(-1).reshape(3, -1) + len(v))
        v = np.concatenate([v, unit(v[pairs[:, 0]] + v[pairs[:, 1]])])
        f = np.concatenate([np.stack(t, 1) for t in ((f[:, 0], a, c), (f[:, 1], b, a), (f[:, 2], c, b), (a, b, c))])
    return v, f


def direction(latitude, longitude):  # as Forms.direction
    a, b = math.radians(latitude), math.radians(longitude)
    return A(math.cos(a) * math.sin(b), math.sin(a), -math.cos(a) * math.cos(b))


def crater(p, at, wide, deep, rim=0.3, floor=0.0, rays=0):
    """Height added by one impact (in units of `deep`), and how much bright dust lies there. `wide` is its radius on the unit ball."""
    d = np.linalg.norm(p - at, axis=-1) / wide
    bowl = np.where(d < 1, np.maximum(d * d - 1, -1 + floor) * (1 + rim) + rim, 0)
    wall = np.where(d >= 1, rim * np.exp(-(d - 1) * 3.2), 0)
    return (bowl + wall) * deep, d


def pits(p, count, wide, seed, deep=0.2, avoid=()):
    """Many impacts: few large, many small, younger ones cut the older ones. Returns height and a mark of the fresh ones."""
    rng = np.random.default_rng(seed)
    high, fresh = np.zeros(p.shape[:-1]), np.zeros(p.shape[:-1])
    sizes = np.sort(wide[0] * (wide[1] / wide[0]) ** rng.random(count) ** 0.55)[::-1]
    for k, r in enumerate(sizes):
        at = unit(rng.normal(size=3))
        if any(at @ a > math.cos(r + w) for a, w in avoid):
            continue
        ragged = np.linalg.norm(p - at, axis=-1) < r * 3
        q = p[ragged]
        q = q + 0.16 * r * np.stack([noise(q[:, 0] * 1.4 / r, q[:, 1] * 1.4 / r, q[:, 2] * 1.4 / r + 9 * i + k) for i in range(3)], -1)  # no perfect circles
        h, d = crater(q, at, r, r * deep * (0.5 if r > wide[0] * 0.7 else 1), floor=0.35 if r > wide[0] * 0.5 else 0.05)
        old = high[ragged]
        high[ragged] = np.where(d < 1, old * smooth(0.5, 1.0, d) * 0.9, old) + h
        if rng.random() < 0.18:
            fresh[ragged] = np.maximum(fresh[ragged], smooth(1.9, 0.9, d + 0.5 * noise(q[:, 0] * 3 / r, q[:, 1] * 3 / r, q[:, 2] * 3 / r)))
    return high, fresh


class Impacts:
    """Craters that bring their own points: floor, foot of the wall, rim and slope are real edges of the mesh."""

    def __init__(self, seed, count, sizes, avoid=(), fixed=(), deep=0.22):
        rng = np.random.default_rng(seed)
        self.list, self.deep = [(unit(A(*at)), w) for at, w in fixed], deep
        free = [(at, w) for at, w in avoid] + self.list
        for w in np.sort(sizes[0] * (sizes[1] / sizes[0]) ** rng.random(count * 3) ** 0.5)[::-1]:
            at = unit(rng.normal(size=3))
            far = [math.acos(float(np.clip(at @ a, -1, 1))) for a, _ in free]
            if len(self.list) < count + len(fixed) and all(d > 1.2 * (w + u) or (d < 0.5 * u and w < 0.3 * u and k >= len(avoid)) or (0.95 * u < d < 1.15 * u and w < 0.5 * u and k >= len(avoid)) for k, (d, (_, u)) in enumerate(zip(far, free))):
                self.list.append((at, w))
                free.append((at, w))
        self.fresh = [rng.random() < 0.16 for _ in self.list]

    def place(self, p, k):
        """Distance from the middle in radii; the rim is not a circle."""
        at, w = self.list[k]
        q = p - at * (p @ at)[:, None]
        east = unit(np.cross(at, A(0.3, 1, 0.2)))
        x, y = q @ east, q @ np.cross(at, east)
        a = np.arctan2(y, x)
        edge = 1 + 0.13 * noise(np.cos(a) * 1.3 + k, np.sin(a) * 1.3, 0.5) + 0.07 * noise(np.cos(a) * 3.1, np.sin(a) * 3.1, k + 0.5)
        return np.where(p @ at > 0, np.hypot(x, y) / (w * edge), 99)

    def height(self, p, h):
        """Cuts the craters into the heights `h` (units of the ball); also the nearest crater and the place in it."""
        which, where = np.full(len(p), -1), np.full(len(p), 99.0)
        for k, (at, w) in enumerate(self.list):
            d = self.place(p, k)
            here = d < 2.2
            e = d[here]
            deep = w * self.deep * (0.62 if w > 0.2 else 1)
            bowl = np.interp(e, [0, 0.5, 0.68, 1.0, 1.2, 1.6, 2.2], [-0.78, -0.85, -0.72, 0.34, 0.2, 0.05, 0]) * deep
            base = h[here]
            level = (base * np.clip(e - 1, 0, 1)).sum() / max(np.clip(e - 1, 0, 1).sum(), 1e-9)  # the ground inside is levelled first
            h[here] = level + (base - level) * smooth(0.6, 1.3, e) + bowl
            nearer = np.flatnonzero(here)[e < np.minimum(1.25, where[here])]
            which[nearer], where[nearer] = k, d[nearer]
        return h, which, where

    def points(self, gap):
        rows = []
        for k, (at, w) in enumerate(self.list):
            small = w < 0.13
            count = 12 if small else int(np.clip(round(math.tau * w / gap), 14, 26))
            east = unit(np.cross(at, A(0.3, 1, 0.2)))
            north = np.cross(at, east)
            own = [at] if w < 0.2 else []
            for radius, share in ((0.62, 0.67), (1.0, 1)) if small else ((0.36, 0.5), (0.68, 1), (1.0, 1), (1.3, 1)) if w < 0.2 else ((0.3, 0.5), (0.66, 1), (0.84, 1), (1.0, 1), (1.24, 1)):
                n = int(count * share)
                a = np.arange(n) / n * math.tau
                edge = 1 + 0.13 * noise(np.cos(a) * 1.3 + k, np.sin(a) * 1.3, 0.5) + 0.07 * noise(np.cos(a) * 3.1, np.sin(a) * 3.1, k + 0.5)
                r = (w * edge * radius)[:, None]
                own += list(at * np.sqrt(np.maximum(1 - r * r, 0)) + (np.cos(a)[:, None] * east + np.sin(a)[:, None] * north) * r)
            own = np.array(own)
            if rows:  # younger craters push the points of older ones away
                old = np.concatenate(rows)
                rows = [old[self.place(old, k) > 1.42]]
            rows.append(own)
        return np.concatenate(rows)

    def outside(self, p):
        return np.all([self.place(p, k) > 1.42 for k in range(len(self.list))], axis=0)


def woven(groups, gap, seed=0, free=None):
    """Even triangles over the unit ball through given points (first groups win) and a loose filling in between."""
    import bmesh
    from mathutils import kdtree

    count = int(4 * math.pi / (gap * gap * 0.866))
    i = np.arange(count) + 0.5
    lat, lon = np.arcsin(1 - 2 * i / count), i * math.pi * (1 + 5 ** 0.5)
    fill = unit(np.stack([np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)], 1) + np.random.default_rng(seed).normal(0, 0.14 * gap, (count, 3)))
    fill = fill[free(fill)] if free else fill
    kept = []
    for points, space in [*groups, (fill, 0.72 * gap)]:
        tree = kdtree.KDTree(max(len(kept), 1))
        for k, q in enumerate(kept):
            tree.insert(q, k)
        tree.balance()
        fresh = []
        for q in unit(points):
            if kept and tree.find(q)[2] < space:
                continue
            fresh.append(q)
        kept += fresh
    bm = bmesh.new()
    for q in kept:
        bm.verts.new((q * 100).tolist())
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.index_update()
    p, f = unit(np.array([x.co for x in bm.verts], float)), np.array([[x.index for x in t.verts] for t in bm.faces])
    bm.free()
    flip = (cross_of(p, f) * p[f[:, 0]]).sum(1) < 0
    f[flip] = f[flip][:, ::-1]
    return p, f


# Globes -------------------------------------------------------------------------------------------------------------

GLOBE = 420


def cover(height, goal, steps=7, calm=2, relief=1.7, light=None, radius=GLOBE):
    """A ball with `height(p)` studs of relief, thinned. Normals come from the fine ball (from `light(p)` if given), with more relief than is built."""
    from mathutils import kdtree

    p, f = ball(steps)
    h = height(p)
    n = smooth_normals(p * (radius + (light(p) if light else h) * relief)[:, None], f, calm)
    v, t = thinner(p * (radius + h)[:, None], f, goal, relax=0)
    tree = kdtree.KDTree(len(p))
    for i, q in enumerate(p):
        tree.insert(q, i)
    tree.balance()
    return v, t, n[np.array([tree.find(q)[1] for q in unit(v)])]


def borders(v, n, t, fields):
    """Cuts the triangles along the zero lines of `fields` ([values per point, only where this earlier field is > 0 or None]).
    Returns points, normals, triangles, and one column of sides (bool) per field."""
    marks = np.stack([f for f, _ in fields], 1).astype(float)
    marks = np.where(np.abs(marks) < 1e-4, 1e-4, marks)
    sides = np.zeros((len(t), len(fields)), bool)
    for k, (_, inside) in enumerate(fields):
        want = np.ones(len(t), bool) if inside is None else sides[:, inside]
        m, cuts, points, normals, rows = marks[:, k].copy(), {}, [], [], []
        for i, j in np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]):  # a line that passes close to a point goes through it: no slivers
            if m[i] * m[j] < 0:
                s = m[i] / (m[i] - m[j])
                if s < 0.24:
                    m[i] = 0
                elif s > 0.76:
                    m[j] = 0
        for a, b, c in t[want]:
            for i, j in ((a, b), (b, c), (c, a)):
                key = (min(i, j), max(i, j))
                if m[i] * m[j] < 0 and key not in cuts:
                    i, j = key
                    s = m[i] / (m[i] - m[j])
                    cuts[key] = len(v) + len(points)
                    points.append(v[i] + (v[j] - v[i]) * s)
                    normals.append(unit(n[i] + (n[j] - n[i]) * s))
                    rows.append(marks[i] + (marks[j] - marks[i]) * s)
        new, flags = [], []
        for tri, flag, mine in zip(t, sides, want):
            ring = []
            for i in range(3):
                a, b = tri[i], tri[(i + 1) % 3]
                ring.append(a)
                if (min(a, b), max(a, b)) in cuts:
                    ring.append(cuts[(min(a, b), max(a, b))])
            fresh = [i for i, q in enumerate(ring) if q >= len(v)]
            if len(fresh) == 2:  # the tip, and the rest as two
                i, j = fresh
                if (j - i) != 2:
                    i, j = j, i
                size = len(ring)
                parts = [(ring[i], ring[(i + 1) % size], ring[j])]
                rest = [ring[(j + q) % size] for q in range(size - 1)]
                parts += [(rest[0], rest[1], rest[2]), (rest[0], rest[2], rest[3])]
            elif len(fresh) == 1:
                i = fresh[0]
                parts = [(ring[i], ring[(i + 1) % 4], ring[(i + 2) % 4]), (ring[i], ring[(i + 2) % 4], ring[(i + 3) % 4])]
            else:
                parts = [tuple(tri)]
            for q in parts:
                old = [m[x] for x in q if x < len(v)]
                row = flag.copy()
                row[k] = mine and max(old, key=abs) > 0
                new.append(q)
                flags.append(row)
        if points:
            v, n, marks = np.concatenate([v, points]), np.concatenate([n, normals]), np.concatenate([marks, rows])
        t, sides = np.array(new), np.array(flags)
    return v, n, t, sides


def parted(v, t, n, kinds, color):
    """Colours of a kind stop at its border: a coast stays a line. kinds: per face, color(points, normals, kind)."""
    c = np.zeros((len(t), 3, 3))
    for kind in np.unique(kinds):
        here = kinds == kind
        c[here] = color(v[t[here]].reshape(-1, 3), n[t[here]].reshape(-1, 3), kind).reshape(-1, 3, 3)
    return Soup(v[t], n[t], c)


def shell(mask, lift, goal, color, steps=6, radius=GLOBE, tilt=None):
    """Loose sheets above the ground where mask(p) > 0, cut exactly along their edge."""
    p, f = ball(steps)
    m = mask(p)
    keep = (m[f] > 0).any(1)
    f = f[keep]
    points, faces, known = list(p), [], {}
    value = list(m)

    def cut(a, b):
        key = (min(a, b), max(a, b))
        if key not in known:
            s = m[a] / (m[a] - m[b])
            points.append(unit(p[a] + (p[b] - p[a]) * np.clip(s, 0.04, 0.96)))
            value.append(0.0)
            known[key] = len(points) - 1
        return known[key]

    for tri in f:
        ring = []
        for i in range(3):
            a, b = tri[i], tri[(i + 1) % 3]
            if m[a] > 0:
                ring.append(a)
            if (m[a] > 0) != (m[b] > 0):
                ring.append(cut(a, b))
        faces += [(ring[0], ring[i], ring[i + 1]) for i in range(1, len(ring) - 1)]
    p, m, f = np.array(points), np.array(value), np.array(faces)
    used = np.unique(f)
    at = np.full(len(p), -1)
    at[used] = np.arange(len(used))
    p, m, f = p[used], m[used], at[f]
    # crumbs of cloud cost triangles and read as dirt
    group = np.arange(len(p))
    while True:
        least, after = group[f].min(1), group.copy()
        for i in range(3):
            np.minimum.at(after, f[:, i], least)
        if (after == group).all():
            break
        group = after
    area = np.bincount(group[f[:, 0]], np.linalg.norm(cross_of(p, f), axis=1) / 2, len(p))
    f = f[area[group[f[:, 0]]] > 0.006]
    v, t = thinner(p * (radius + lift(p, m))[:, None], f, goal, relax=0)
    from mathutils import kdtree

    tree = kdtree.KDTree(len(p))
    for i, q in enumerate(p):
        tree.insert(q, i)
    tree.balance()
    near = np.array([tree.find(q)[1] for q in unit(v)])
    n = smooth_normals(p * (radius + lift(p, m))[:, None], f, 2)[near] * 0.4 + unit(v) * 0.6  # a veil, no cushion
    flip = (cross_of(v, t) * v[t[:, 0]]).sum(1) < 0
    t[flip] = t[flip][:, ::-1]
    return Soup(v[t], n[t], color(unit(v), m[near])[t])


def globe_pompom(folder):
    meadow, dunes = direction(8, 115), direction(8, 174)
    belt = unit(A(0.5, 0.85, -0.15))
    sea_level = [None]

    def parts(p):
        q = warped(p, 2.0, 0.2, 4.0)
        dry = 0.2 - np.abs(p @ belt + 0.02 + 0.13 * noise(p[..., 0] * 2.3, p[..., 1] * 2.3, p[..., 2] * 2.3 + 2)) + 0.05 * noise(p[..., 0] * 8, p[..., 1] * 8, p[..., 2] * 8 + 2)
        land = fbm(q, 1.35, 3, 11.0, 0.55) + 0.34 * smooth(-0.08, 0.06, dry)
        for at, wide in ((meadow, 0.42), (dunes, 0.36)):
            land = land + 0.5 * np.exp(-((p - at) ** 2).sum(-1) / wide ** 2)
        if sea_level[0] is None:
            sea_level[0] = np.quantile(land, 0.47)
        land = land - sea_level[0]
        chain = smooth(0.02, 0.42, noise(q[..., 0] * 1.7 + 5, q[..., 1] * 1.7, q[..., 2] * 1.7)) * smooth(0.03, 0.18, land)  # mountain country, plains between
        return q, dry, land, chain

    def height(p, step=1.0):
        q, dry, land, chain = parts(p)
        h = np.where(land > 0, 2 * step + np.clip(land, 0, 0.6) * 8, -2 * step + np.clip(land, -0.4, 0) * 3)
        h = h + chain * (2 + 27 * ridges(q, 4.0, 3, 3.0))
        t = np.clip(fbm(q, 3.4, 2, 8.0), -1, 1) * 2.4  # table land in the desert: flat tops, short steep sides
        mesa = (np.floor(t) + smooth(0.72, 1.0, t - np.floor(t))) * 5
        h = h + np.maximum(mesa, -2) * smooth(-0.02, 0.05, dry) * smooth(0.03, 0.1, land) * (1 - chain)
        for lat, lon, wide, deep in ((-34, 62, 0.16, 13), (31, -40, 0.12, 12), (-8, -118, 0.2, 13), (48, 150, 0.09, 9), (-52, -160, 0.13, 10), (20, 20, 0.07, 8)):
            dent, d = crater(q * 0.2 + p * 0.8, direction(lat, lon), wide, deep, 0.5, 0.3)
            h = np.where(d < 1, h * smooth(0.6, 1, d) + dent, h + dent)
        return np.clip(h, -12, 32)

    v, t, n = cover(height, 6750, light=lambda p: height(p, 0.0), calm=6, relief=1.9)
    p = unit(v)
    q, dry, land, chain = parts(p)
    spot = fbm(p, 4.2, 2, 21.0)
    high = np.linalg.norm(v, axis=1) - GLOBE
    v, n, t, sides = borders(v, n, t, [(land, None), (dry, 0), (high + spot * 4 - 10.5 - 30 * (dry > 0), 0), (np.maximum(high + spot * 4 - 21, (np.abs(p[:, 1]) + spot * 0.07 - 0.88) * 90), 0)])
    sea, shelf = hue("#1D4654"), hue("#35747A")
    green, moss, dry_green = hue("#618D6C"), hue("#3E6956"), hue("#8A8F68")
    salmon, rust, sand = hue("#9E7264"), hue("#7B544A"), hue("#AE917D")
    stone, ice = hue("#6A675F"), hue("#B4C1C2")
    land, arid, bare, white = sides.T
    kinds = np.select([~land, white, bare, arid], [0, 4, 3, 2], 1)

    def color(points, normals, kind):
        p = unit(points)
        high = np.linalg.norm(points, axis=1) - GLOBE
        fine, broad = fbm(p, 9, 2, 40.0), fbm(p, 2.6, 2, 50.0)
        mixed = smooth(-0.35, 0.45, broad + 0.5 * fine)
        if kind == 0:
            return blend(sea * 0.85, shelf, smooth(-0.3, -0.01, parts(p)[2] + 0.05 * fine))
        if kind == 1:
            return blend(blend(moss, green, smooth(-0.3, 0.05, broad + 0.5 * fine)), dry_green, smooth(0.05, 0.5, broad + 0.4 * fine))
        if kind == 2:
            return blend(blend(rust, salmon, smooth(-0.4, 0.05, broad + 0.6 * fine)), sand, smooth(0.0, 0.5, broad + 0.6 * fine)) * (1 - 0.1 * smooth(-0.3, 0.7, np.sin(high * 1.3)))[:, None]
        return blend(stone, hue("#85796A"), mixed) if kind == 3 else blend(ice, hue("#8FA5AD"), mixed * 0.8)

    write(folder, "space_globe_pompom_rock", parted(v, t, n, kinds, color))

    def bands(p):
        """Long streaks along the latitudes, curled up where storms turn."""
        q = p * 1.0
        for lat, lon, wide, by in ((38, 95, 0.3, 2.6), (-30, 150, 0.34, -2.4), (-44, -60, 0.3, -2.6), (24, -75, 0.26, 2.4), (52, -150, 0.24, 2.2)):
            at = direction(lat, lon)
            d = np.linalg.norm(p - at, axis=-1)
            a = by * np.exp(-(d / wide) ** 2)[..., None]
            q = q * np.cos(a) + np.cross(at, q) * np.sin(a) + at * (q @ at)[..., None] * (1 - np.cos(a))
        w = warped(q, 2.4, 0.13, 9.0)
        s = noise(w[..., 0] * 1.5, w[..., 1] * 5.5, w[..., 2] * 1.5 + 3) + 0.5 * noise(w[..., 0] * 4, w[..., 1] * 13, w[..., 2] * 4) + 0.4 * noise(w[..., 0] * 9, w[..., 1] * 24, w[..., 2] * 9)
        belts = 0.2 * np.cos(p[..., 1] * 9.5 + 0.6)
        open_sky = sum(0.5 * np.exp(-((p - a) ** 2).sum(-1) / 0.2 ** 2) for a in (meadow, dunes))  # landing places stay in sight
        return s + belts - 0.3 - open_sky

    clouds = shell(bands, lambda p, m: 13 + 7 * smooth(0, 0.6, m), 2200, lambda p, m: blend(hue("#7F979D"), hue("#B2BCBB"), smooth(0.0, 0.4, m)))
    write(folder, "space_globe_pompom_cloud", clouds)
    write(folder, "space_globe_pompom_ice", ring())
    sites("space_globe_pompom", v, t, {"pompom_meadow": meadow, "pompom_dunes": dunes})
    ANCHORS["space_globe_pompom"] |= {"ring": {"axis": AXIS.round(3).tolist(), "inner": 517, "outer": 700}}


def sites(name, v, t, places):
    """Where the landing sites lie on the real relief."""
    from mathutils import bvhtree

    ground = bvhtree.BVHTree.FromPolygons(v.tolist(), t.tolist())
    ANCHORS[name] = {"radius": GLOBE, "sites": {k: {"at": np.array(ground.ray_cast((p * 900).tolist(), (-p).tolist())[0]).round(1).tolist(), "up": p.round(4).tolist()} for k, p in places.items()}}


AXIS = unit(A(0.34, 1.0, 0.44))  # the ring dives under the landing gates (+X and +Z side)


def frame(axis):
    right = unit(np.cross(axis, A(0, 0, 1)))
    return np.stack([right, axis, np.cross(right, axis)], 1)


def shard(rng, size, color, flat=(1, 1, 1)):
    """A broken piece: hull of a few points on a squashed ball."""
    import bmesh

    bm = bmesh.new()
    for q in unit(rng.normal(size=(11, 3))) * rng.uniform(0.75, 1.1, (11, 1)) * A(*flat) * size:
        bm.verts.new(q)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.index_update()
    v, f = np.array([x.co for x in bm.verts], float), np.array([[x.index for x in t.verts] for t in bm.faces])
    bm.free()
    p = v[f]
    c = np.asarray(color, float) * rng.uniform(0.82, 1.1, (len(f), 1))
    return Soup(p, np.repeat(unit(cross_of(v, f))[:, None], 3, 1), np.repeat(c[:, None], 3, 1))


def spun(rng):
    from mathutils import Quaternion

    return np.array(Quaternion(unit(rng.normal(size=4)).tolist()).to_matrix(), float)


def ring():
    """Thin sheets of ice dust, torn into arcs, with broken slabs along their edges."""
    rng = np.random.default_rng(4)
    turn, soup = frame(AXIS), Soup()
    pale, dusk = hue("#A9BDC4"), hue("#5F7380")
    steps = 112
    a = np.arange(steps) / steps * math.tau
    x, z = np.cos(a), np.sin(a)
    for number, (inner, outer, lift, gap, tint) in enumerate(((524, 541, 1, -0.2, 0.25), (545, 574, 0, -0.38, 0.85), (586, 618, 2, -0.5, 0.55), (620, 648, 1, -0.3, 1.0), (664, 680, -1, -0.02, 0.4))):
        strong = noise(x * 1.4 + number * 0.35, z * 1.4, 0.3) + 0.4 * noise(x * 6, z * 6, inner * 0.1)
        full = smooth(gap - 0.02, gap + 0.22, strong)  # 0: torn away
        torn = (1 - full) * (outer - inner) * 0.5
        low = inner + torn * (1 + noise(x * 2, z * 2, number)) + noise(x * 21, z * 21, 1.0 + inner) * 7 * smooth(0, 0.5, full)
        high = outer - torn * (1 - noise(x * 2, z * 2, number)) + noise(x * 21, z * 21, 5.0 + inner) * 8 * smooth(0, 0.5, full)
        high = np.maximum(high, low + 0.6)
        wave = lift + noise(x * 3, z * 3, 2.0) * 2.5
        rows = np.stack([np.stack([x * r, wave, z * r], -1) for r in (low, high)])
        tone = blend(dusk, pale, tint * (0.8 + 0.5 * noise(x * 9, z * 9, inner)))
        tone = np.stack([tone * 0.93, tone])
        for i in range(steps):
            j = (i + 1) % steps
            if min(full[i], full[j]) <= 0.02:
                continue
            for side in (1, -1):
                for tri in (((0, i), (0, j), (1, j)), ((0, i), (1, j), (1, i))):
                    p = np.array([rows[k] for k in tri])
                    if np.cross(p[1] - p[0], p[2] - p[0])[1] * side < 0:
                        p, tri = p[::-1], tri[::-1]
                    soup += Soup((p + A(0, 0.4 * side, 0))[None], np.repeat(A(0, side, 0)[None], 3, 0)[None], np.array([tone[k] for k in tri])[None])
    for k in range(26):  # slabs in loose groups
        a = (k // 6) / 11 * math.tau + rng.normal(0, 0.1) + 0.2
        r = rng.choice([532, 580, 655, 690]) + rng.normal(0, 7)
        size = 4 + 12 * rng.random() ** 2.5
        piece = shard(rng, size, blend(dusk, hue("#BCCBCF"), rng.uniform(0.3, 1)), (1, 0.5, 0.8)).moved((math.cos(a) * r, rng.normal(0, 5), math.sin(a) * r), spun(rng))
        soup += piece
    return soup.moved(turn=turn)


def fissures(seed, avoid=()):
    """Lines across the ball: main faults that wander, with branches. Each one: points (unit ball) and half widths in studs."""
    rng = np.random.default_rng(seed)
    lines = []

    def walk(at, way, length, wide, depth):
        step, points = 13 / GLOBE, [at]
        off, count = 0.0, int(length / 13)
        for i in range(count):
            # kinks like broken glass, but the line always comes back to its course
            a = rng.normal(0, 0.12) - off * 0.3 + (rng.choice([-1, 1]) * rng.uniform(0.4, 0.8) if rng.random() < 0.24 else 0)
            off += a
            way = unit(way * math.cos(a) + np.cross(at, way) * math.sin(a))
            at = unit(at + way * step)
            way = unit(way - at * (way @ at))
            points.append(at)
            if depth < 2 and 3 < i < count - 5 and rng.random() < 0.075:
                side = rng.choice([-1, 1]) * rng.uniform(0.7, 1.3)
                walk(at, unit(way * math.cos(side) + np.cross(at, way) * math.sin(side)), length * rng.uniform(0.2, 0.5), wide * 0.6, depth + 1)
        s = np.linspace(0, 1, len(points))
        half = wide * (1 - s) ** 0.6 if depth else wide * np.sin(np.pi * s) ** 0.6
        half = half * (1 + 0.45 * np.array([noise(i * 0.37, seed + depth, wide) for i in range(len(points))]))
        half[-1] = 0
        if not depth:
            half[0] = 0
        lines.append((np.array(points), np.maximum(half, 0)))

    for lat, lon, turn, length, wide in ((26, -35, 3.6, 900, 5.6), (-30, -115, 0.35, 900, 6.0), (-16, 8, 5.4, 560, 4.4), (34, 120, 3.3, 860, 5.4), (-12, 178, 5.9, 760, 5.0), (-52, 40, 0.5, 620, 4.6), (12, 60, 4.2, 520, 4.0), (2, -150, 1.9, 560, 4.6), (46, 30, 5.5, 380, 3.6), (-62, -60, 2.2, 480, 4.4)):
        at = direction(lat, lon)
        east = unit(np.cross(A(0, 1, 0), at))
        walk(at, unit(east * math.cos(turn) + np.cross(at, east) * math.sin(turn)), length, wide, 0)
    return lines


def globe_glimmer(folder):
    from mathutils import bvhtree, kdtree

    hollow, lake = direction(6, -69), direction(6, -6)
    lines = fissures(5)
    marks = [(p, w) for points, half in lines for a, b, u, w in zip(points, points[1:], half, half[1:]) for p, w in ((a, u), ((a + b) / 2, (u + w) / 2))]
    tree = kdtree.KDTree(len(marks))
    for i, (p, _) in enumerate(marks):
        tree.insert(p, i)
    tree.balance()
    cap = unit(A(0.2, 1, -0.28))

    def far_from(p):  # studs to the next fissure, and how wide it is there
        found = [tree.find(q)[1:] for q in p]
        return np.array([d for _, d in found]) * GLOBE, np.array([marks[i][1] for i, _ in found])

    def parts(p):
        q = warped(p, 2.0, 0.14, 7.0)
        high_land = fbm(q, 1.5, 3, 33.0, 0.5)
        frozen = p @ cap + 0.10 * fbm(p, 3.2, 4, 5.0) - 0.83
        return q, high_land, frozen

    holes = Impacts(8, 52, (0.24, 0.07), avoid=((hollow, 0.1), (cap, 0.5)), fixed=((lake, 0.15),), deep=0.25)

    def height(p):
        q, land, frozen = parts(p)
        h = smooth(-0.08, 0.1, land) * 7 - 3 + 2 * noise(p[:, 0] * 7, p[:, 1] * 7, p[:, 2] * 7)
        h = h + smooth(0.2, 0.04, np.abs(noise(q[:, 0] * 1.3, q[:, 1] * 1.3 + 4, q[:, 2] * 1.3))) * smooth(0, 0.2, land) * 26 * ridges(q, 4.0, 2, 9.0)
        h, which, where = holes.height(p, h / GLOBE)
        h = h * GLOBE
        d, wide = far_from(p)
        h = h + (5 * np.exp(-(((d - wide - 14) / 9) ** 2)) - 7 * np.exp(-((d / (wide + 7)) ** 2))) * smooth(0.5, 2, wide)  # raised lips, sunk bed
        h = np.where(frozen > 0, np.maximum(h * 0.3 + 8, 6) + 6 * ridges(p, 5, 2, 4.0), h)
        return np.clip(h, -20, 30), which, where

    sides = []
    for points, half in lines:
        way = unit(np.gradient(points, axis=0))
        across = np.cross(points, way)
        for i in range(0, len(points), 2):
            if half[i] > 1:
                sides += [unit(points[i] + across[i] * s * (half[i] + o) / GLOBE) for o in (3.5, 15) for s in (-1, 1)]
    p, t = woven([(np.array(sides), 9 / GLOBE), (holes.points(0.05), 5 / GLOBE)], 0.0825, 3, holes.outside)
    h, which, where = height(p)
    v = p * (GLOBE + h)[:, None]
    n = smooth_normals(p * (GLOBE + h * 1.5)[:, None], t)
    _, land, frozen = parts(p)
    spot = fbm(p, 3.6, 2, 3.0)
    v, n, t, sides = borders(v, n, t, [(-frozen, None), (land, 0)])
    plain, crust, dust, violet = hue("#232435"), hue("#413D4D"), hue("#5B5662"), hue("#4D466A")
    ice, blue, teal = hue("#B0BFCB"), hue("#7F98B2"), hue("#35606E")
    bare, upper = sides.T

    def color(points, normals, kind):
        p = unit(points)
        fine, broad = fbm(p, 8, 2, 40.0), fbm(p, 2.4, 2, 3.0)
        high = np.linalg.norm(points, axis=1) - GLOBE
        if kind == 0:
            return blend(ice, blue, smooth(-0.1, 0.6, broad + fine * 0.5) * 0.7)
        c = blend(plain, hue("#302E44"), smooth(-0.3, 0.4, broad + fine * 0.4)) if kind == 1 else blend(blend(crust, violet, smooth(-0.1, 0.5, broad)), dust, smooth(7, 20, high + fine * 6))
        _, which, where = height(p)
        young = np.array([*holes.fresh, False])[which]
        c = blend(c, c * 0.72, smooth(0.8, 0.66, where))  # dark floors, worn pale rims
        c = blend(c, dust * 1.2, np.exp(-(((where - 1) / 0.16) ** 2)) * np.where(young, 0.85, 0.4))
        c = blend(c, teal, (which == 0) * smooth(0.82, 0.68, where))
        d, wide = far_from(p)
        return blend(c, hue("#5B4FA0"), np.exp(-((d / 15) ** 2)) * smooth(0.3, 2.5, wide) * 0.75)  # the rock glows back a little

    write(folder, "space_globe_glimmer_rock", parted(v, t, n, np.select([~bare, upper], [0, 2], 1), color))

    ground = bvhtree.BVHTree.FromPolygons(v.tolist(), t.tolist())
    on = lambda p: max(np.linalg.norm(ground.ray_cast((p * 600).tolist(), (-p).tolist())[0]), 300)
    soup = Soup()
    core, edge = hue("#AFA2F5"), hue("#6A5BC6")
    for points, half in lines:
        seen = parts(points)[2] < 0.02  # not under the ice
        level = np.array([max(on(p), *(on(unit(p + s * w / GLOBE * np.cross(p, way))) for s in (-1, 1))) for p, w, way in zip(points, half, unit(np.gradient(points, axis=0)))])
        level = np.maximum(level, np.maximum(np.append(level[1:], 0), np.append(0, level[:-1])) - 2.5) + 1.3
        way = unit(np.gradient(points, axis=0))
        side = np.cross(points, way) * (half / GLOBE)[:, None]
        left, right = unit(points + side) * level[:, None], unit(points - side) * level[:, None]
        for i in range(len(points) - 1):
            if not (seen[i] and seen[i + 1]) or half[i] + half[i + 1] < 1.5:
                continue
            quad = np.array([left[i], left[i + 1], right[i + 1], right[i]])
            tone = blend(edge, core, smooth(1, 4.5, np.array([half[i], half[i + 1], half[i + 1], half[i]])))
            for tri in ((0, 1, 2), (0, 2, 3)):
                tri = list(tri)
                if np.cross(quad[tri[1]] - quad[tri[0]], quad[tri[2]] - quad[tri[0]]) @ points[i] < 0:
                    tri = tri[::-1]
                soup += Soup(quad[tri][None], unit(quad[tri])[None], tone[tri][None])
    write(folder, "space_globe_glimmer_glow", soup, "Neon")

    def haze(p):
        w = warped(p, 2.1, 0.16, 14.0)
        s = noise(w[..., 0] * 1.7, w[..., 1] * 7.5, w[..., 2] * 1.7 + 6) + 0.45 * noise(w[..., 0] * 4.5, w[..., 1] * 17, w[..., 2] * 4.5)
        return s - 0.42 - sum(0.4 * np.exp(-((p - a) ** 2).sum(-1) / 0.2 ** 2) for a in (hollow, lake))

    write(folder, "space_globe_glimmer_cloud", shell(haze, lambda p, m: 13 + 6 * smooth(0, 0.5, m), 800, lambda p, m: blend(hue("#4A4A66"), hue("#77779A"), smooth(0.02, 0.4, m))))
    sites("space_globe_glimmer", v, t, {"glimmer_hollow": hollow, "glimmer_lake": lake})


MAKE = {"space_globe_pompom": globe_pompom, "space_globe_glimmer": globe_glimmer}


# Rock ---------------------------------------------------------------------------------------------------------------

def grid(half, cell):
    half = A(*half)
    shape = np.ceil(2 * half / cell).astype(int) + 3
    low = -half - cell
    return np.stack(np.meshgrid(*(low[i] + np.arange(shape[i]) * cell for i in range(3)), indexing="ij"), -1), low


def opened(inside):
    """Without fins, needles and crumbs thinner than two cells."""
    def grow(a):
        b = a.copy()
        for axis in range(3):
            b |= np.roll(a, 1, axis) | np.roll(a, -1, axis)
        return b

    return grow(grow(~grow(~inside))) & inside


def carved(solid, low, cell, goal, relax=0.25, one=True):
    for axis in range(3):  # closed at the edge of the grid
        for end in (0, -1):
            solid[tuple(end if i == axis else slice(None) for i in range(3))] = -9
    solid = np.where(opened(solid > 0), solid, np.minimum(solid, -0.5 * cell))
    solid = np.where(opened(solid <= 0), solid, np.maximum(solid, 0.5 * cell))  # no slits narrower than two cells either
    v, f = nets(solid, low, cell)
    if one:
        v, f = largest(v, f)
    return thinner(v, f, goal, relax)


def planes(p, rng, count, reach, soft):
    """A block: the room between planes. Softly joined, so worn edges stay broken but never sharp as a knife."""
    ways = unit(rng.normal(size=(count, 3)))
    far = [np.linalg.norm(reach * w) * rng.uniform(0.62, 0.95) for w in ways]
    d = np.stack([d - p @ w for w, d in zip(ways, far)] + [(1.3 - np.linalg.norm(p / reach, axis=-1)) * reach.mean()])
    return -soft * np.log(np.exp(-np.clip(d / soft, -50, 50)).sum(0)), d.argmin(0), ways


def own_crater(p, at, out, wide, deep):
    """Dent in a distance field: round bowl with a raised, ragged rim."""
    q = p - at
    along = q @ out
    side = np.linalg.norm(q - along[..., None] * out, axis=-1) / wide
    side = side * (1 + 0.14 * noise(p[..., 0] / wide * 1.5, p[..., 1] / wide * 1.5, p[..., 2] / wide * 1.5))
    near = np.abs(along) < wide * 1.3
    return np.where(near, np.where(side < 1, -deep * (1 - side ** 2), 0) + deep * 0.3 * np.exp(-((side - 1.08) / 0.22) ** 2), 0)


ROCKS = {  # seed, half size, planes, rubble (size, strength), dents (count, wide, deep), colours: dark, rock, fresh, accent
    "coal_a": (3, (21, 15, 17), 9, (7, 3.4), (4, 0.3, 0.3), ("#2C2B2E", "#45413F", "#5E574F", "#7A6C5E")),
    "coal_b": (11, (15, 13, 23), 11, (6, 3.0), (5, 0.34, 0.3), ("#29282C", "#403C3B", "#58524C", "#73655A")),
    "metal_a": (21, (20, 14, 16), 9, (26, 0.5), (6, 0.5, 0.13), ("#3A3A40", "#5C5754", "#84796C", "#6E4F3E")),
    "metal_b": (34, (13, 17, 20), 10, (24, 0.5), (6, 0.46, 0.14), ("#37383F", "#57545A", "#7E766F", "#694D40")),
    "ice_a": (41, (17, 22, 14), 10, (13, 0.55), (1, 0.3, 0.2), ("#56758A", "#7493A4", "#97B2BE", "#3F4A54")),
    "ice_b": (57, (22, 12, 17), 9, (12, 0.6), (1, 0.3, 0.2), ("#50708A", "#6F8EA2", "#93AFBC", "#434C54")),
}


def rock(folder, name):
    seed, half, count, (rough, strong), (dents, wide, deep), codes = ROCKS[name]
    kind = name.split("_")[0]
    rng = np.random.default_rng(seed)
    half = A(*half)
    p, low = grid(half * 1.45 + 2, 0.9)
    q = warped(p / 24, 1.3, 0.18 if kind == "ice" else 0.24, seed) * 24
    solid, side, ways = planes(q, rng, count, half, {"coal": 1.1, "metal": 2.2, "ice": 0.5}[kind])
    places = [(unit(rng.normal(size=3)), rng.uniform(0.6, 1)) for _ in range(dents)]
    middle = half.mean()
    marks = np.zeros(p.shape[:-1])
    for out, size in places:
        # from outside to the surface
        t = np.linspace(0, half.max() * 1.4, 60)
        idx = np.clip(((t[:, None] * out - low) / 0.9).round().astype(int), 0, np.array(solid.shape) - 1)
        r = t[np.flatnonzero(solid[tuple(idx.T)] > 0).max()]
        solid = solid + own_crater(p, out * r, out, middle * wide * size, middle * deep * size)
    if kind == "coal":
        solid = solid + strong * (ridges(p / rough, 0.55, 2, seed) - 0.45) + noise(p[..., 0] / 2.6, p[..., 1] / 2.6, p[..., 2] / 2.6) * 0.5
        cleft = np.abs(noise(p[..., 0] / 17 + seed, p[..., 1] / 17, p[..., 2] / 30))
        solid = solid - 3.4 * np.clip(1 - cleft / 0.09, 0, 1)
    elif kind == "metal":
        solid = solid + strong * noise(p[..., 0] / 9, p[..., 1] / 9, p[..., 2] / 9 + seed)
    else:
        bed = (p @ unit(A(0.3, 1, 0.2)) + 2 * noise(p[..., 0] / 15, p[..., 1] / 15, p[..., 2] / 15)) / 6.5
        solid = solid + strong * np.where(bed - np.floor(bed) < 0.5, 1, -1) * np.minimum(1, 4 * np.minimum((bed * 2) % 1, 1 - (bed * 2) % 1))
    v, f = carved(solid, low, 0.9, 690, 0.3 if kind != "metal" else 0.6)
    n = bent(v, f, {"coal": 24, "metal": 42, "ice": 20}[kind], {"coal": 0.7, "metal": 1, "ice": 0.8}[kind])
    dark, base, fresh, accent = (hue(c) for c in codes)
    q = v[f]
    flat = unit(cross_of(v, f))
    reach = np.linalg.norm(q / half, axis=-1)
    spot = fbm(q / 24, 1.6, 2, seed)
    c = blend(blend(dark, base, smooth(0.55, 0.95, reach + 0.3 * spot)), fresh, smooth(0.95, 1.3, reach + 0.2 * spot) * 0.8)  # worn corners are paler, hollows dark
    if kind == "metal":
        c = blend(c, accent, smooth(0.15, 0.6, spot) * 0.4)
    elif kind == "ice":
        frost = smooth(0.1, 0.7, flat @ unit(A(-0.4, 0.8, 0.3)))[:, None] * np.ones(3)
        c = blend(blend(c, hue("#A9C0C9"), frost * 0.5), accent, smooth(0.2, 0.4, fbm(q / 24, 1.1, 2, seed + 5)) * 0.85)  # dirt frozen in
    else:
        c = blend(c, accent, smooth(0.25, 0.5, fbm(q / 24, 2.2, 2, seed + 9)) * 0.5)
    c = c * (0.93 + 0.12 * np.random.default_rng(seed).random(len(f)))[:, None, None]  # break faces differ a little
    size = 40 / np.ptp(v, axis=0).max()
    mid = (v.max(0) + v.min(0)) / 2
    write(folder, "space_rock_" + name, Soup((q - mid) * size, n, c), {"coal": "Slate", "metal": "Metal", "ice": "Glacier"}[kind], most=700)


def space_rock_hole(folder):
    """A boulder that something went through: a ragged passage along Z, free for a tube of radius 45."""
    cell = 3.4
    p, low = grid((168, 168, 104), cell)
    rng = np.random.default_rng(6)
    q = warped(p / 110, 1.1, 0.22, 2.0) * 110
    solid, _, _ = planes(q - A(5, -4, 0), rng, 15, A(119, 112, 66), 4)
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    solid = solid + 10 * (ridges(p / 110, 2.6, 3, 4.0) - 0.4)
    bed = (y + 0.35 * x + 9 * noise(x / 60, y / 60, z / 60)) / 19
    solid = solid + 2.2 * np.where(bed % 1 < 0.55, 1, -1)
    ang = np.arctan2(y, x)
    out = np.clip((z + 50) / 100, 0, 1)  # it came in at the front and tore the back open
    fray = 9 + 9 * noise(np.cos(ang) * 2.2, np.sin(ang) * 2.2, z / 40) + 11 * np.abs(noise(np.cos(ang) * 5, np.sin(ang) * 5, z / 70 + 4)) + 20 * out ** 2
    hole = np.hypot(x, y) - 46 - np.maximum(fray, 2)
    solid = np.minimum(solid, hole)
    for at, wide, deep in (((84, 46, -40), 24, 11), ((-88, -30, -42), 30, 13), ((-60, 78, -30), 16, 8), ((60, -84, -20), 19, 9), ((92, -20, 36), 26, 11)):
        solid = solid + own_crater(p, A(*at), unit(A(*at) * A(1, 1, 1.4)), wide, deep)
    v, f = carved(solid, low, cell, 4350, 0.35)
    n = bent(v, f, 30, 0.85)
    q = v[f]
    dark, base, fresh, rust = hue("#35332F"), hue("#5A5249"), hue("#8C7C69"), hue("#7B563F")
    flat = unit(cross_of(v, f))
    r = np.hypot(q[..., 0], q[..., 1])
    spot = fbm(q / 110, 3.0, 3, 3.0)
    strata = 0.5 + 0.5 * np.sin((q[..., 1] + 0.35 * q[..., 0]) / 19 * math.tau)
    c = blend(blend(dark, base, smooth(-0.5, 0.3, spot)), fresh, strata * 0.35)
    inner = smooth(0.1, -0.5, (flat[:, None, :2] * q[..., :2]).sum(-1) / np.maximum(r, 1)) * smooth(92, 70, r)
    c = blend(c, blend(fresh, rust, smooth(-0.1, 0.5, spot)), inner * 0.85)  # the break is fresh and a little scorched
    moss = smooth(0.15, 0.4, fbm(q / 110, 2.4, 2, 9.0)) * smooth(0.2, 0.7, flat[:, 1])[:, None] * (1 - inner)
    c = blend(c, hue("#5B6A4C"), moss * 0.7)
    soup = Soup(q, n, c)
    for k in range(20):  # splinters still hang behind the wound
        a, far = rng.uniform(0, math.tau), rng.uniform(70, 100)
        size = 2.5 + 7 * rng.random() ** 2
        soup += shard(rng, size, blend(base, fresh, rng.random()), (1, 0.55, 0.8)).moved((math.cos(a) * far, math.sin(a) * far * 0.95, 58 + rng.uniform(0, 34)), spun(rng))
    write(folder, "space_rock_hole", soup, "Slate", most=5000)
    nearest = np.hypot(soup.p[..., 0], soup.p[..., 1]).min()
    edges = soup.p[:, [0, 1, 2, 0], :2]
    for a, b in ((0, 1), (1, 2), (2, 3)):  # also between the corners
        u, w = edges[:, a], edges[:, b]
        t = np.clip(-(u * (w - u)).sum(1) / np.maximum(((w - u) ** 2).sum(1), 1e-9), 0, 1)
        nearest = min(nearest, np.linalg.norm(u + (w - u) * t[:, None], axis=1).min())
    print("FREE radius of the passage", round(nearest, 1))
    ANCHORS["space_rock_hole"] = {"way_in": {"at": [0, 0, -66]}, "middle": {"at": [0, 0, 0]}, "way_out": {"at": [0, 0, 66]}, "free_radius": round(float(nearest), 1), "axis": [0, 0, 1]}


def moon_color(p, high, spot, tones, fresh):
    dark, base, pale = tones
    c = blend(blend(dark, base, smooth(-0.35, 0.2, spot)), pale, smooth(0.15, 0.6, spot) * 0.7)
    return blend(c, pale * 1.12, fresh)


def space_moon_lost(folder):
    radius = 70
    basin, big = direction(24, 28), direction(-30, -95)
    holes = Impacts(31, 78, (0.3, 0.07), avoid=((basin, 0.4),), fixed=((basin, 0.4), (direction(38, -38), 0.15), (direction(-42, 130), 0.12)), deep=0.3)
    holes.fresh[:3] = [False, True, True]

    def height(p):
        h, which, where = holes.height(p, fbm(p, 1.7, 2, 6.0) * 0.04)
        cut = np.minimum(0, (0.84 + 0.05 * fbm(p, 3, 2, 4.0)) / np.maximum(p @ big, 1e-3) - 1)  # the damaged side: a piece is gone
        cut = np.where(p @ big > 0.3, cut, 0)
        gone = smooth(-0.005, -0.02, cut)
        return (h * (1 - gone) + cut + gone * 0.075 * (ridges(p, 3.6, 2, 2.0) - 0.4)) * radius, which, np.where(gone > 0.5, 99, where), gone

    p, t = woven([(holes.points(0.075), 0.012)], 0.084, 5, holes.outside)
    h, which, where, gone = height(p)
    v = p * (radius + h)[:, None]
    n = bent(v, t, 50, 0.9)
    spot = fbm(p, 2.4, 3, 12.0)
    white = np.zeros(len(p))
    for k in (1, 2):  # bright rays of the two youngest impacts
        at, wide = holes.list[k]
        q = p - at * (p @ at)[:, None]
        east = unit(np.cross(A(0, 1, 0), at))
        a = np.arctan2(q @ np.cross(at, east), q @ east)
        far = np.linalg.norm(p - at, axis=1) / wide
        ray = smooth(0.0, 0.35, noise(np.cos(a) * 2.3, np.sin(a) * 2.3, k * 4.0) + 0.3 * noise(np.cos(a) * 5, np.sin(a) * 5, 2.0))
        white = np.maximum(white, np.maximum(smooth(1.7, 1.0, far), ray * smooth(7, 1.2, far)) * (p @ at > 0))
    c = moon_color(p, 0, spot, (hue("#5A5953"), hue("#7C7A70"), hue("#98958A")), white * 0.95)
    c = blend(c, c * 0.68, smooth(0.8, 0.66, where))
    c = blend(c, hue("#A8A598"), np.exp(-(((where - 1) / 0.15) ** 2)) * 0.5)
    c = blend(c, hue("#5E5A55"), gone * 0.85)
    write(folder, "space_moon_lost", Soup(v[t], n, c[t]), "Slate", most=7000)
    # one lamp on a mast at the rim, left by somebody
    from mathutils import bvhtree

    ground = bvhtree.BVHTree.FromPolygons(v.tolist(), t.tolist())
    east = unit(np.cross(A(0, 1, 0), basin))
    up = unit(basin * math.cos(0.43) + np.cross(basin, east) * math.sin(0.43))
    foot = np.array(ground.ray_cast((up * 200).tolist(), (-up).tolist())[0])
    turn = frame(up)
    steel, lamp = Soup(), Soup()
    steel += tube([A(0, -1.5, 0), A(0.1, 3, 0), A(0.2, 7.2, 0)], [0.34, 0.27, 0.2], 6, hue("#4A5058"))
    steel += tube([A(0.2, 7.0, 0), A(0.9, 7.7, 0), A(1.9, 7.6, 0)], [0.16, 0.15, 0.14], 5, hue("#4A5058"))
    for a in (0.4, 2.5, 4.6):
        steel += tube([A(0.12, 3.2, 0), A(math.cos(a) * 1.9, -0.9, math.sin(a) * 1.9)], [0.13, 0.13], 4, hue("#3B4046"))
    steel += turned([(0.05, 7.55), (0.7, 7.2), (0.78, 6.95), (0.55, 6.9)], 8, hue("#5A5F64")).moved((1.9, 0, 0))
    steel += turned([(0.5, 5.5), (0.62, 5.4), (0.62, 5.15), (0.05, 5.1)], 8, hue("#5A5F64")).moved((1.9, 0, 0))
    lamp += turned([(0.1, 6.92), (0.48, 6.85), (0.52, 6.2), (0.45, 5.5), (0.1, 5.45)], 8, hue("#FFC27A")).moved((1.9, 0, 0))
    write(folder, "space_moon_lost_metal", steel.moved(foot, turn), "Metal")
    write(folder, "space_moon_lost_glow", lamp.moved(foot, turn), "Neon")
    ANCHORS["space_moon_lost"] = {"lamp": {"at": (foot + turn @ A(1.9, 6.2, 0)).round(2).tolist()}, "lamp_foot": {"at": foot.round(2).tolist(), "up": up.round(3).tolist()}, "crater": {"at": (basin * (radius - 5)).round(1).tolist(), "up": basin.round(3).tolist()}}


def rings_of(points, radii, sides):
    """Rows of points around a path."""
    points = np.array(points, float)
    way = unit(np.gradient(points, axis=0))
    side = unit(np.cross(way[0], A(0.3, 0.2, 1) if abs(way[0][2]) < 0.9 else A(1, 0.2, 0)))
    rows = []
    for p, w, r in zip(points, way, radii):
        side = unit(side - w * (side @ w))
        other = np.cross(w, side)
        a = np.arange(sides) / sides * math.tau
        rows.append(p + (np.cos(a)[:, None] * side + np.sin(a)[:, None] * other) * r)
    return np.array(rows)


def loft(rows, color, limit=45, caps=True):
    """Skin over closed rows of points; colour: one, or per row, or per point."""
    rows = np.asarray(rows, float)
    m, k = rows.shape[:2]
    v, f = rows.reshape(-1, 3), []
    for i in range(m - 1):
        for j in range(k):
            a, b, c, d = i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j
            f += [(a, b, c), (a, c, d)]
    if caps:
        v = np.concatenate([v, [rows[0].mean(0), rows[-1].mean(0)]])
        f += [(m * k, (j + 1) % k, j) for j in range(k)] + [(m * k + 1, (m - 1) * k + j, (m - 1) * k + (j + 1) % k) for j in range(k)]
    f = np.array(f)
    color = np.asarray(color, float)
    if color.ndim == 1:
        c = np.broadcast_to(color, (len(v), 3))
    else:
        c = (np.repeat(color, k, 0) if color.ndim == 2 else color.reshape(-1, 3))
        if caps:
            c = np.concatenate([c, c[:1], c[-1:]])
    keep = np.linalg.norm(cross_of(v, f), axis=1) > 1e-6
    f = f[keep]
    inside = (v[f].mean(1) - v[f].mean((0, 1)))
    if (cross_of(v, f) * v[f].mean(1)).sum() < (cross_of(v, f) * v[f].mean((0, 1))).sum():  # volume below zero: turned inside out
        f = f[:, ::-1]
    _, first, same = np.unique(v.round(4), axis=0, return_index=True, return_inverse=True)
    n = bent(v[first], same.reshape(-1)[f], limit)
    return Soup(v[f], n, c[f])


def tube(points, radii, sides, color, limit=60):
    return loft(rings_of(points, radii, sides), color, limit)


def turned(profile, sides, color, limit=40):
    a = np.arange(sides) / sides * math.tau
    return loft([np.stack([np.cos(a) * r, np.full(sides, y), np.sin(a) * r], -1) for r, y in profile], color, limit)


def space_moon_quarry(folder):
    """Half eaten: an open pit with a spiral of steps from the front and above, and one side sawn off in benches."""
    cell, radius = 3.0, 120
    p, low = grid((radius * 1.06,) * 3, cell)
    r = np.linalg.norm(p, axis=-1)
    flat = p.reshape(-1, 3)
    near = np.abs(r.reshape(-1) - radius) < 34
    h = np.zeros(len(flat))
    u = unit(flat[near])
    holes, _ = pits(u, 34, (0.36, 0.13), 77, 0.34)
    h[near] = (holes + fbm(u, 1.8, 3, 3.0) * 0.045) * radius
    solid = radius - 4 + h.reshape(r.shape) - r
    axis = unit(A(0.34, 0.5, -0.8))
    turn = frame(axis)
    step, bench = 13.0, 15.5

    def pit(p):
        """Height of the quarry floor along `axis`, its smooth version, and the place inside a step."""
        q = (p + 5 * np.stack([noise(p[..., 0] / 50 + 9 * i, p[..., 1] / 50, p[..., 2] / 50) for i in range(3)], -1)) @ turn
        far, a = np.hypot(q[..., 0] * 0.94, q[..., 2] * 1.06), np.arctan2(q[..., 2], q[..., 0])
        level = np.maximum((far - 16) / bench + a / math.tau, 0)  # the turn of the angle makes the road: one step per round
        part = level - np.floor(level)
        slide = smooth(0.35, 0.1, np.abs((a - 2.2 + math.pi) % math.tau - math.pi))  # one sector slid down
        floor = 6 + step * (np.floor(level) + smooth(0.74, 0.96, part))
        loose = 6 + step * (level - 0.1) + 3 * noise(p[..., 0] / 11, p[..., 1] / 11, p[..., 2] / 11)
        return floor * (1 - slide) + loose * slide, part, slide, p @ axis

    floor, part, slide, along = pit(p)
    solid = np.minimum(solid, np.where(along > 0, floor - along, 40))
    side = unit(A(-0.93, 0.1, -0.36))  # the sawn side
    down = unit(A(0, 1, 0) - side * side[1])
    s, t = p @ side, p @ down + 0.25 * (p @ np.cross(side, down))
    w = (t + 7) / 27
    benches = 62 + 13 * np.abs(np.floor(w) + smooth(0.8, 1.0, w % 1))
    solid = np.minimum(solid, benches - s)
    v, f = carved(solid, low, cell, 6500, 0.2)
    n = bent(v, f, 30)
    q = v[f]
    face = unit(cross_of(v, f))
    mid = q.mean(1)
    fl, pa, sl, al = pit(mid)
    inside = (al > 0) & (al > fl - 5)
    sawn = ((mid @ side) > 56) & (face @ side > 0.5) | ((mid @ side) > 56) & (np.abs(face @ down) > 0.75) & (np.linalg.norm(mid, axis=1) < radius - 7)
    spot = fbm(q / radius, 2.4, 3, 12.0)
    _, fresh = pits(unit(q.reshape(-1, 3)), 34, (0.36, 0.13), 77, 0.34)
    c = moon_color(q, 0, spot, (hue("#4B4642"), hue("#665D53"), hue("#85786A")), fresh.reshape(spot.shape) * 0.5)
    bands = np.sin(q @ axis / 13.0 * 2.1 + 2 * noise(q[..., 0] / 60, q[..., 1] / 60, q[..., 2] / 60))
    cut = blend(hue("#8C7B66"), hue("#6F5F51"), smooth(-0.3, 0.6, bands))
    cut = blend(cut, hue("#8A6650"), smooth(0.75, 0.97, np.sin(q @ unit(A(0.2, 1, 0.5)) / 17 + spot)) * 0.7)  # the vein they dug for
    top = smooth(0.6, 0.85, face @ axis)[:, None]
    cut = blend(cut, hue("#A3937C"), top * 0.6 * np.ones(3))
    here = (inside | sawn)[:, None, None]
    c = np.where(here, cut, c)
    write(folder, "space_moon_quarry", Soup(q, n, c), "Slate", most=7000)
    # lamps along the road: they show how large it is
    from mathutils import bvhtree

    ground = bvhtree.BVHTree.FromPolygons(v.tolist(), f.tolist())
    steel, lamps, places = Soup(), Soup(), []
    for k, a in enumerate((0.3, 1.25, 3.1, 3.9, 4.9, 6.0, 7.1, 8.2, 10.1, 11.4)):
        a0 = (a + math.pi) % math.tau - math.pi
        far = 16 + bench * (1 + a / math.tau + 0.3 - a0 / math.tau) if False else 16 + bench * (1.28 + int(a // 2.9) - a0 / math.tau)
        start = turn @ A(math.cos(a0) * far / 0.94, 150, math.sin(a0) * far / 1.06)
        hit = ground.ray_cast(start.tolist(), (-axis).tolist())
        if hit[0] is None or np.linalg.norm(hit[0]) > radius - 4 or np.array(hit[1]) @ axis < 0.8:
            continue
        foot = np.array(hit[0])
        steel += tube([A(0, -1, 0), A(0, 6, 0)], [0.35, 0.22], 4, hue("#4A5058")).moved(foot, turn)
        lamps += turned([(0.1, 7.4), (0.75, 7.1), (0.8, 6.3), (0.1, 6.0)], 6, hue("#FFC27A")).moved(foot, turn)
        places.append((foot + axis * 6.7).round(1).tolist())
    write(folder, "space_moon_quarry_metal", steel, "Metal")
    write(folder, "space_moon_quarry_glow", lamps, "Neon")
    bottom = ground.ray_cast((axis * 150).tolist(), (-axis).tolist())[0]
    ANCHORS["space_moon_quarry"] = {"pit_floor": {"at": np.array(bottom).round(1).tolist(), "up": axis.round(3).tolist()}, "pit_mouth": {"at": (axis * 125).round(1).tolist()}, "sawn_side": {"at": (side * 74).round(1).tolist(), "up": side.round(3).tolist()}, "lamps": [{"at": x} for x in places]}


def space_comet(folder):
    """Nucleus: dirty crust, bright broken ice, slabs coming off towards the back (+Z). It flies to -Z."""
    rng = np.random.default_rng(14)
    p, low = grid((30, 27, 40), 1.0)
    q = warped(p / 26, 1.2, 0.2, 5.0) * 26
    solid, _, _ = planes(q, rng, 10, A(20, 18, 28), 0.7)
    solid = solid + 2.6 * (ridges(p / 26, 2.4, 2, 1.0) - 0.4)
    solid = solid + own_crater(p, A(-4, 9, -12), unit(A(-0.3, 0.8, -0.5)), 7.5, 4) + own_crater(p, A(10, -3, -11), unit(A(0.7, -0.2, -0.6)), 5.5, 2.6)
    for w, d, wide in (((0.25, 0.3, 1), 9, 1.3), ((0.5, 0.2, 1), 17, 1.5), ((-0.7, 0.35, 0.6), 9.5, 1.1)):  # clefts where the next slabs will break off
        w = unit(A(*w))
        solid = np.minimum(solid, np.maximum(np.abs(p @ w - d + 1.2 * noise(p[..., 0] / 8, p[..., 1] / 8, p[..., 2] / 8)) - wide / 2, 8.5 - np.linalg.norm(np.cross(p, w), axis=-1)))
    v, f = carved(solid, low, 1.0, 1500, 0.15)
    n = bent(v, f, 22, 0.85)
    q, face = v[f], unit(cross_of(v, f))
    spot = fbm(q / 26, 1.7, 3, 4.0)
    crust = smooth(-0.1, 0.12, spot + 0.45 * (-face[:, 2])[:, None] - 0.05)  # the front is dusty, the back is fresh
    ice = blend(hue("#5D889F"), hue("#93B1BD"), smooth(0.1, 0.9, 0.5 + 0.5 * face @ unit(A(0.3, 0.8, 0.4)))[:, None] * np.ones(3))
    c = blend(ice, blend(hue("#2E3338"), hue("#4B5157"), smooth(-0.3, 0.4, fbm(q / 26, 4, 2, 7.0))), crust * 0.92)
    soup = Soup(q, n, c)
    for k in range(40):  # slabs, near ones large
        far = rng.random() ** 1.5
        a = rng.uniform(0, math.tau)
        r = 7 + 13 * rng.random() + 5 * far
        size = (6.8 - 5.4 * far) * rng.uniform(0.6, 1.1)
        tone = blend(hue("#678FA4"), hue("#98B5C0"), rng.random()) if rng.random() < 0.72 else hue("#50565C")
        soup += shard(rng, size, tone, (1, 0.3, 0.75)).moved((math.cos(a) * r, math.sin(a) * r * 0.9, 15 + 19 * far), spun(rng))
    write(folder, "space_comet", soup, "Glacier", most=2500)
    ANCHORS["space_comet"] = {"head": {"at": [0, 0, -24]}, "tail": {"at": [0, 0, 20]}, "flies_to": [0, 0, -1]}


def space_isle(folder):
    """A torn off piece of the meadow: soil and rock, roots that reach out below, grass on all sides, dead where no sun comes (+Z)."""
    from mathutils import bvhtree

    rng = np.random.default_rng(9)
    p, low = grid((52, 46, 46), 1.9)
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    q = warped(p / 45, 1.6, 0.16, 3.0) * 45
    top = 7 + 6 * noise(x / 26, z / 26, 2.0) + 7 * np.exp(-((x + 15) ** 2 + (z - 5) ** 2) / 240) - 7 * smooth(20, 44, x + 0.3 * z)
    ang = np.arctan2(z, x)
    edge = 1 + 0.34 * noise(np.cos(ang) * 1.6, np.sin(ang) * 1.6, 0.5) + 0.3 * noise(x / 15, z / 15, 5.0)
    wide = np.hypot(q[..., 0] / 42, q[..., 2] / 34) / edge
    below = 8 - 38 * np.clip(1 - wide ** 1.6, 0, 1) * (0.75 + 0.5 * ridges(p / 45, 1.5, 2, 8.0)) + 0
    solid = np.minimum(np.minimum(top - y, (y - below) * 0.8), (1 - wide) * 34)
    hard = smooth(4, -6, y)
    solid = solid + hard * 3.2 * (ridges(p / 45, 3.2, 2, 1.0) - 0.4) + (1 - hard) * 0.6 * noise(x / 6, y / 6, z / 6)
    v, f = carved(solid, low, 1.9, 1250, 0.3)
    n = bent(v, f, 32, 0.9)
    q, face = v[f], unit(cross_of(v, f))
    mid = q.mean(1)
    grassy = (face[:, 1] > 0.45) & (mid[:, 1] > 1)
    dead = smooth(-4, 16, q[..., 2] + 9 * noise(q[..., 0] / 14, q[..., 2] / 14, 1.0))
    meadow = blend(blend(hue("#3C5C4C"), hue("#587A5E"), smooth(-0.3, 0.4, fbm(q / 45, 3, 2, 5.0))), hue("#75684F"), dead)
    soil = blend(hue("#5A4638"), hue("#433630"), smooth(2, -6, q[..., 1]))
    stone = blend(hue("#57534E"), hue("#7A6C5E"), smooth(-0.2, 0.5, fbm(q / 45, 3, 2, 15.0)))
    c = np.where(grassy[:, None, None], meadow, blend(soil, stone, smooth(0, -9, q[..., 1] + 5 * noise(q[..., 0] / 9, q[..., 1] / 9, q[..., 2] / 9))))
    write(folder, "space_isle_rock", Soup(q, n, c), "Slate")
    tree = bvhtree.BVHTree.FromPolygons(v.tolist(), f.tolist())
    roots = Soup()
    bark, tip = hue("#6B5443"), hue("#8C7358")
    for k in range(23):  # out of the torn soil: a few thick ones, many thin ones, in bundles
        thickset = k % 5 == 0
        a = (k // 4) / 6 * math.tau + rng.normal(0, 0.28)
        down = rng.uniform(0.1, 1.5)
        out = unit(A(math.cos(a), -down, math.sin(a)))
        hit = tree.ray_cast((out * 75 + A(0, 2, 0)).tolist(), (-out).tolist())
        if hit[0] is None or hit[0][1] > 5:
            continue
        normal = np.array(hit[1])
        at, heading = np.array(hit[0]) - normal * 2.5, unit(normal * 0.5 + out + A(0, -0.5, 0))
        long = rng.uniform(26, 40) if thickset else rng.uniform(9, 22)
        thick, path = (rng.uniform(1.5, 2.1) if thickset else rng.uniform(0.35, 0.8)), [at]
        count = 7 if thickset else 5
        for i in range(count):
            heading = unit(heading + 0.5 * unit(rng.normal(size=3)) + A(0, -0.12, 0))
            at = at + heading * long / count
            path.append(at)
        radii = thick * np.linspace(1, 0.1, count + 1) ** 0.9
        roots += tube(path, radii, 5 if thickset else 3, blend(bark, tip, np.linspace(0, 1, count + 1)))
        for j in range(2, count - 1) if thickset else (2,):
            way = unit(heading + unit(rng.normal(size=3)) * 1.2)
            span = long * rng.uniform(0.16, 0.34)
            roots += tube([path[j], path[j] + way * span * 0.5, path[j] + unit(way + A(0, -0.4, 0)) * span], [radii[j] * 0.6, radii[j] * 0.35, 0.05], 3, tip)
    # what is left of a shrub on the hump, dry and bent
    foot = np.array(tree.ray_cast([-15, 40, 5], [0, -1, 0])[0])
    wood = blend(hue("#8C7F6C"), hue("#A89A82"), np.linspace(0, 1, 5))
    stem = [foot + A(*o) for o in ((0, -1.5, 0), (0.6, 2.2, 0.3), (-0.5, 4.8, 0.8), (-2.4, 7.0, 0.5), (-5.0, 8.4, -0.4))]
    roots += tube(stem, [1.25, 0.85, 0.66, 0.42, 0.08], 6, wood)
    for base, *way in ((stem[1], (2.0, 1.2, -1.2), (4.0, 3.4, -1.5)), (stem[2], (1.6, 2.2, 1.2), (1.9, 4.8, 2.6)), (stem[3], (-0.6, 1.8, 1.4), (-0.2, 3.6, 2.2)), (stem[2], (-1.6, 0.9, -1.8), (-3.6, 1.4, -2.7))):
        roots += tube([base, *(base + A(*w) for w in way)], [0.4, 0.25, 0.05], 4, wood[3])
    write(folder, "space_isle_wood", roots, "Wood")
    blades = Soup()
    for k in range(700):
        if len(blades.p) > 1040:
            break
        # clumps on the top, some on the broken sides: without weight it grows away from the ground, wherever that is
        a, r = rng.uniform(0, math.tau), 40 * math.sqrt(rng.random())
        if k % 5:
            start, ray = A(math.cos(a) * r, 40, math.sin(a) * r * 0.85), A(0, -1, 0)
        else:
            out = unit(rng.normal(size=3) * A(1, 0.7, 1) - A(0, 0.3, 0))
            start, ray = out * 70, -out
        hit = tree.ray_cast(start.tolist(), ray.tolist())
        if hit[0] is None or noise(hit[0][0] / 13, hit[0][1] / 13, hit[0][2] / 13 + 3) < -0.02:
            continue
        foot, up = np.array(hit[0]), np.array(hit[1])
        brown = float(smooth(-4, 16, foot[2] + 9 * noise(foot[0] / 14, foot[2] / 14, 1.0)))
        tall = rng.uniform(3.2, 7.5) * (0.7 if k % 5 == 0 else 1) * (1 - 0.35 * brown)
        low_, high_ = blend(hue("#3F6A55"), hue("#6A5A44"), brown), blend(hue("#8DB183"), hue("#B19C74"), brown)
        turn = frame(up)
        for b in range(rng.integers(5, 9)):
            t = rng.uniform(0, math.tau)
            lean = (0.35 + 0.5 * rng.random()) * (1 + 0.7 * brown)
            d, s = A(math.cos(t), 0, math.sin(t)), A(-math.sin(t), 0, math.cos(t))
            h, w = tall * rng.uniform(0.6, 1.1), rng.uniform(0.3, 0.55)
            root, bend = d * 0.5 * rng.random() - A(0, 0.3, 0), d * lean * h * 0.35 + A(0, h * 0.62, 0)
            end = d * lean * h * 1.0 + A(0, h * (1 - 0.25 * lean), 0)
            q = np.array([[root - s * w, root + s * w, bend + s * w * 0.8], [root - s * w, bend + s * w * 0.8, bend - s * w * 0.8], [bend - s * w * 0.8, bend + s * w * 0.8, end]])
            m = blend(low_, high_, 0.5)
            col = np.array([[low_, low_, m], [low_, m, m], [m, m, high_]])
            blades += Soup(q, np.broadcast_to(unit(A(0, 1, 0) + d * 0.35), q.shape), col).moved(foot, turn)
    write(folder, "space_isle_leaves", blades, double=True)
    ground = tree.ray_cast([0, 40, 0], [0, -1, 0])[0]
    ANCHORS["space_isle"] = {"top": {"at": np.array(ground).round(1).tolist()}, "sun_side": [0, 0, -1]}


MAKE |= {**{f"space_rock_{k}": (lambda folder, k=k: rock(folder, k)) for k in ROCKS}, "space_rock_hole": space_rock_hole, "space_isle": space_isle,
         "space_moon_quarry": space_moon_quarry, "space_moon_lost": space_moon_lost, "space_comet": space_comet}


# Large beings -------------------------------------------------------------------------------------------------------

BACK, FLANK, BELLY, WORN, TIP = hue("#2C3545"), hue("#465162"), hue("#8B877C"), hue("#76808A"), hue("#9AA0A0")
GLEAM = hue("#9FD3E4")
# The star whale, front to back: z, middle, half width, height of the back, depth of the throat
SHAPE = A([-119, 5, 7, 2.5, 2], [-113, 5, 19, 6, 4], [-102, 4, 30, 11.5, 10], [-86, 2, 37, 17, 22], [-64, 0, 40, 22.5, 33], [-38, 0, 38.5, 26, 35], [-12, 1, 33, 26, 29], [12, 2, 26.5, 23.5, 21],
          [32, 3, 20.5, 19.5, 15], [52, 4, 15.5, 15.5, 11], [74, 5, 11.5, 11.5, 8], [97, 6.5, 8, 8, 5.8], [120, 9, 5, 5, 3.8], [140, 12, 2.5, 2.2, 1.8])


def whale_at(z):
    """Smooth curve through SHAPE: middle, half width, back, throat."""
    z = np.asarray(z, float)
    knots, slopes = SHAPE[:, 0], np.gradient(SHAPE[:, 1:], SHAPE[:, 0], axis=0)
    i = np.clip(np.searchsorted(knots, z) - 1, 0, len(knots) - 2)
    h = knots[i + 1] - knots[i]
    t = np.clip((z - knots[i]) / h, 0, 1)[..., None]
    h = h[..., None]
    return (2 * t ** 3 - 3 * t ** 2 + 1) * SHAPE[i, 1:] + (t ** 3 - 2 * t ** 2 + t) * h * slopes[i] + (3 * t ** 2 - 2 * t ** 3) * SHAPE[i + 1, 1:] + (t ** 3 - t ** 2) * h * slopes[i + 1]


def skin(p, rim=0.0):
    """Dark above, pale below, clouded like old hide; `rim` = worn edge of a plate."""
    mid, wide, up, down = np.moveaxis(whale_at(p[..., 2]), -1, 0)
    high = np.clip((p[..., 1] - mid) / np.maximum(np.where(p[..., 1] > mid, up, down), 1), -1.2, 1.2)
    spot = noise(p[..., 0] / 15, p[..., 1] / 15, p[..., 2] / 24 + 3) + 0.6 * noise(p[..., 0] / 7, p[..., 1] / 7, p[..., 2] / 9)
    c = blend(blend(BELLY, FLANK, smooth(-0.75, -0.1, high + 0.25 * spot)), BACK, smooth(0.1, 0.75, high + 0.25 * spot))
    c = blend(c, hue("#5D6A70"), smooth(0.15, 0.75, spot) * 0.6 * smooth(0, 0.5, high))  # paler clouds on the back
    return blend(c, WORN, np.asarray(rim) * (0.6 + 0.3 * np.clip(spot, -1, 1)))


def stations(joints, front, back, gap):
    """Rows along the body: at every joint a plate ends, flared, and the next one comes out from under it. Returns z, flare, worn edge."""
    rows, edges = [], [front, *joints, back]
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        count = max(2, int(round((b - a) / gap)))
        for i in range(count + 1):
            t = i / count
            if k == 0 and len(joints) == len(edges) - 2 and i < count:
                rows.append((a + (b - a) * t, 1.0 + 0.05 * smooth(0.6, 1, t), 0.0))
            else:
                rows.append((a + (b - a) * t + (0.25 if i == 0 and k else 0), 0.965 + 0.085 * t, 0.9 if i == count else 0.25 * t))
    return rows


def plates(rows, arc=19, under=0.84):
    """The armour of the back: a thick shell over the body, its rim hangs over the flank."""
    rings, colors = [], []
    s = np.linspace(-1, 1, arc)
    for z, flare, worn in rows:
        mid, wide, up, down = whale_at(z)
        a = s * math.pi / 2
        keel = 1 + 0.1 * np.exp(-((s / 0.12) ** 2))
        old = smooth(-112, -92, z)
        ridge = 1 - 0.035 * old * np.exp(-(((np.abs(s) - 0.45) / 0.1) ** 2))  # a shallow fold along each side
        ridge = ridge + 0.028 * old * noise(s * 3.1, np.full(arc, z / 13), 4.0) + 0.016 * old * noise(s * 7, np.full(arc, z / 7), 9.0)  # dents of a long life
        x = np.sign(a) * np.abs(np.sin(a)) ** 0.88 * wide * 1.05 * flare * ridge
        y = mid + np.cos(a) ** 0.85 * up * flare * keel * ridge
        drop = min(4.0, 0.16 * wide)
        y = y - drop * np.abs(s) ** 6
        ring = np.stack([x, y, np.full(arc, z) + 5 * np.abs(s) ** 2 * (1 - old) + old * (worn > 0.05) * (1.5 * noise(s * 4.3, np.full(arc, round(z / 17) * 3.7), 2.0) + 0.7 * noise(s * 11, np.full(arc, round(z / 17) * 1.7), 6.0))], -1)
        inner = np.stack([A(0.6, 0, -0.6) * 0 + A(under, 0.45, -under) * wide * flare * A(1, 0, 1) + A(0, 0, 0), mid + A(-0.45, 0.35 * up / max(drop, 1e-6) * 0 + 0.3 * up, -0.45) * A(drop, 1, drop), np.full(3, z) + A(4, 0, 4) * (1 - smooth(-119, -100, z))], -1)
        rings.append(np.concatenate([ring, inner]))
        edge = np.concatenate([np.abs(s) ** 10 * 0.8, np.zeros(3)])
        colors.append(skin(rings[-1], np.maximum(edge, worn * 0.9)) * np.concatenate([np.ones(arc), np.full(3, 0.45)])[:, None])
    return loft(rings, np.array(colors), 48)


def hull(zs, folds, sides=26, size=0.9, lift=0.0):
    """Body under the armour. `folds(z)`: depth of the pleats of the throat there."""
    rings, colors = [], []
    for z in zs:
        mid, wide, up, down = whale_at(z)
        a = np.linspace(0, math.pi, sides - 5)
        deep = 1 - folds(z) / wide * (np.arange(len(a)) % 2) * np.sin(a) ** 0.6
        wide, down = wide * (1 - 0.16 * smooth(-80, -107, z)), down * (1 - 0.1 * smooth(-90, -107, z))  # the lower jaw lies inside the upper one
        x = np.cos(a) * wide * size * deep
        y = mid - lift - np.sin(a) ** 0.82 * down * deep
        b = np.linspace(math.pi, math.tau, 7)[1:-1]
        ring = np.stack([np.concatenate([x, np.cos(b) * wide * 0.82]), np.concatenate([y, mid - lift - np.sin(b) * up * 0.5]), np.full(len(a) + 5, z)], -1)
        rings.append(ring)
        c = skin(ring)
        c[: len(a)] *= np.where(np.arange(len(a)) % 2 == 1, 1 - 0.3 * min(1, folds(z)), 1)[:, None]
        colors.append(c)
    low = rings[0].mean(0)  # the jaw is a lip with a dark hollow behind it
    rings[:0] = [low + (rings[0] - low) * 0.62 + A(0, -1, 11), low + (rings[0] - low) * 0.9 + A(0, -0.3, 1.2)]
    colors[:0] = [colors[0] * 0.12, colors[0] * 0.5]
    return loft(rings, np.array(colors), 32)


def blade(foot, tall, chord, back, thick, broken=1.0, color=None, lean=0.0):
    """A plate standing on the back, swept to the tail."""
    rows, colors = [], []
    for t in np.linspace(0, broken, 5 if broken == 1 else 4):
        c = chord * (1 - t) ** 0.75 + 0.25
        u = A(-0.5, -0.28, 0.05, 0.38, 0.5, 0.38, 0.05, -0.28) * c
        w = A(0, 0.75, 1, 0.5, 0, -0.5, -1, -0.75) * thick * (1 - 0.8 * t) / 2
        jag = 0.9 * np.sin(np.arange(8) * 2.4) * (t == broken) * (broken < 1)
        rows.append(np.stack([w + lean * t * tall, np.full(8, t * tall) + jag - 1.5 * (t == 0), u + back * t ** 1.4], -1) + foot)
        colors.append(blend(BACK, TIP, smooth(0.25, 1, t) * 0.75 + 0.1 * (broken < 1) * (t == broken)))
    return loft(rows, np.array(colors), 50)


def wing(path, chords, thicks, twist, scallop, seed, tear=None):
    """Long fin: sections along `path`; rays stand out, the skin between them is scalloped and torn at the back."""
    path = np.array(path, float)
    s = np.linspace(0, 1, len(path))
    t = np.linspace(0, 1, 17)
    at = np.stack([np.interp(t, s, path[:, i]) for i in range(3)], -1)
    for _ in range(2):
        at[1:-1] = at[1:-1] * 0.5 + (at[:-2] + at[2:]) * 0.25
    chord, thick = np.interp(t, s, chords), np.interp(t, s, thicks)
    u = A(0, 0.06, 0.24, 0.5, 0.78, 1, 0.78, 0.5, 0.24, 0.06)
    w = A(0, 0.6, 1, 0.8, 0.4, 0, -0.35, -0.6, -0.7, -0.45)
    rows, colors = [], []
    for i in range(17):
        ray = i % 2 == 0
        c = chord[i] * (1 if ray else 1 - scallop * (0.6 + 0.4 * math.sin(i * 1.7 + seed)))
        if tear and i in tear:
            c *= tear[i]
        front = 0.045 * chord[i] * math.sin(i * 2.3 + seed) * (1 - t[i])  # knobs of the leading edge
        z = u * c - front * (u < 0.1)
        y = w * thick[i] * (1 if ray else 0.72) * 0.5
        a = twist * (1 - t[i])
        rows.append(at[i] + np.stack([0 * u, y * math.cos(a) - z * math.sin(a), z * math.cos(a) + y * math.sin(a)], -1))
        tone = blend(blend(BACK, FLANK, u * 0.9), BELLY, (w < 0) * 0.55)
        tone = blend(tone, TIP, smooth(0.72, 1, t[i]) * 0.5 + (u == 0) * 0.22)
        colors.append(tone * (1 if ray else 0.86))
    return loft(rows, np.array(colors), 46)


def spark(at, out, size, color=GLEAM, long=1.0, way=(0, 0, 1)):
    """A small lit spot lying on the skin."""
    side = unit(np.cross(out, A(*way)))
    way = np.cross(side, out)
    rim = [at + way * size * long - out * 0.1, at + side * size * 0.6 - out * 0.1, at - way * size * long - out * 0.1, at - side * size * 0.6 - out * 0.1]
    f = np.array([[rim[i], rim[(i + 1) % 4], at + out * size * 0.35] for i in range(4)])
    n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
    f = np.where((n @ out < 0)[:, None, None], f[:, ::-1], f)
    return Soup(f, np.repeat(unit(np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]))[:, None], 3, 1), np.broadcast_to(color, f.shape))


def ground_of(soup):
    from mathutils import bvhtree

    tree = bvhtree.BVHTree.FromPolygons(soup.p.reshape(-1, 3).tolist(), np.arange(len(soup.p) * 3).reshape(-1, 3).tolist())

    def cast(start, way):
        at, n, *_ = tree.ray_cast(A(*start).tolist(), unit(A(*way)).tolist())
        return (None, None) if at is None else (np.array(at), np.array(n))

    return cast


def space_whale(folder):
    rng = np.random.default_rng(23)
    joint_1, joint_2 = A(0, whale_at(52.0)[0], 52), A(0, whale_at(97.0)[0], 97)
    # body: armour, throat, standing plates
    armour = plates(stations([-46, -28, -10, 7, 23, 38], -119, 54, 9))
    throat = hull([-107, -104, -98, -90, -80, -68, -55, -41, -27, -13, 1, 15, 29, 42, 50], lambda z: float(2.3 * smooth(-107, -94, z) * smooth(18, -25, z)), lift=1.2)
    body = armour + throat
    top = lambda z: A(0, whale_at(z)[0] + whale_at(z)[2] * 1.08, z)
    for z, tall, chord, broken in ((-66, 6, 17, 1), (-44, 11, 20, 1), (-22, 17, 22, 0.55), (-2, 15, 19, 1), (16, 11, 15, 1), (31, 8, 12, 1)):
        body += blade(top(z), tall, chord, tall * 0.9, 4.2, broken, lean=0.06 * math.sin(z))
    # the small second pair of fins does not move
    for side in (1, -1):
        small = wing([(15, -8, 14), (26, -14, 20), (35, -18, 30), (41, -19, 42)], [15, 12, 8, 2], [4, 2.6, 1.5, 0.5], 0.25, 0.16, 2)
        body += small if side > 0 else small.mirrored()
    cast = ground_of(body)
    for side in (1, -1):  # feelers from under the prow
        for k, (x, long) in enumerate(((11, 62), (18, 44 if side > 0 else 27))):
            z0 = -101 + 5 * k
            at, _ = cast((side * x, -60, z0), (0, 1, 0))
            knots = np.array([at + A(0, 5, -1), at + A(side * 0.8, -1.2, 5), at + A(side * 3, -6, long * 0.22), at + A(side * 5.5, -11 - 3 * k, long * 0.5), at + A(side * 4, -12 - 2 * k, long * 0.78), at + A(side * 1, -8, long)])
            t, fine = np.arange(6), np.linspace(0, 5, 13)
            path = np.stack([np.interp(fine, t, knots[:, i]) for i in range(3)], -1)
            for _ in range(3):
                path[1:-1] = path[1:-1] * 0.4 + (path[:-2] + path[2:]) * 0.3
            body += tube(path, 1.35 * np.linspace(1, 0.06, 13) ** 0.75, 5, blend(BELLY * 0.75, TIP, np.linspace(0, 1, 13)), 80)
        for z, size in ((-88, 1.7), (-81, 1.1), (-75.5, 0.9)):  # three small dark eyes under the edge of the armour
            at, n = cast((side * 80, whale_at(z)[0] - 7.5, z), (-side, 0, 0))
            n = unit(n * A(1, 0.3, 0.6))
            turn = frame(n)
            long = turn.T @ A(0, 0, 1)
            a = np.arange(8) / 8 * math.tau
            fore = unit(A(long[0], 0, long[2]))
            cross = np.cross(A(0, 1, 0), fore)
            ring = lambda r, y: (np.cos(a)[:, None] * fore * 1.45 + np.sin(a)[:, None] * cross) * r * size + A(0, y * size, 0)
            body += loft([ring(0.15, 0.62), ring(0.62, 0.45), ring(1, -0.1)], np.array([hue("#20222A"), hue("#101218"), hue("#101218")]), 80).moved(at, turn)
            high = turn.T @ A(0, 1, 0)
            lid = [fore * c * 1.7 * size + unit(A(high[0], 0, high[2])) * (1.25 - 0.9 * c * c) * size + A(0, 0.25 * size, 0) for c in np.linspace(-1, 1, 5)]  # a heavy fold of skin above
            body += tube(lid, A(0.1, 0.5, 0.65, 0.5, 0.1) * size, 5, blend(FLANK, BACK, 0.3), 80).moved(at, turn)
    for start, end, wide in (((-13, -84), (-33, -50), 1.6), ((-19, -80), (-35, -57), 1.0), ((20, -35), (30, -8), 1.2)):  # old scars on the armour
        path = []
        for t in np.linspace(0, 1, 7):
            at, n = cast((start[0] + (end[0] - start[0]) * t + math.sin(t * 5) * 1.2, 90, start[1] + (end[1] - start[1]) * t), (0, -1, 0))
            path.append(at - n * wide * 0.62)
        body += tube(path, wide * np.sin(np.linspace(0.12, math.pi - 0.12, 7)) ** 0.7, 5, hue("#73777A"))
    for x, z, count, size in ((14, -98, 6, 2.1), (-23, -42, 5, 1.8), (9, -8, 4, 1.6), (25, -64, 3, 1.4)):  # crusts of ice, in patches
        for k in range(count):
            at, n = cast((x + rng.normal(0, 3.2), 90, z + rng.normal(0, 4)), (0, -1, 0))
            if at is not None:
                body += shard(rng, size * rng.uniform(0.5, 1.15), blend(hue("#7F9DAE"), hue("#B5CBD3"), rng.random()), (0.7, 1, 0.7)).moved(at + n * 0.3, frame(unit(n + 0.3 * rng.normal(size=3))))
    write(folder, "space_whale_body", body)

    def tail(joints, front, back, pivot, end=None):
        """Starts as a round knuckle inside the plate before it, so that it can swing."""
        rows = []
        mid, wide, up, down = whale_at(front)
        rings, colors = [], []
        knuckle = [(-0.62, 0.45), (-0.4, 0.72), (-0.1, 0.86)]
        s = np.arange(18) / 18 * math.tau
        listing = [(pivot[2] + z * wide, size, 0) for z, size in knuckle] + [(z, f * 0.93, w) for z, f, w in stations(joints, front + 3, back, 8)]
        for z, size, worn in listing:
            m, w, u, d = whale_at(z)
            x, y = np.sin(s), np.cos(s)
            above = y > -0.15
            k = np.where(above, size, min(size, 0.9))
            ring = np.stack([np.sign(x) * np.abs(x) ** 0.92 * w * k, m + np.where(y > 0, y * u, y * d) * k * (1 + 0.08 * (np.arange(18) == 0)), np.full(18, z)], -1)
            rings.append(ring)
            colors.append(skin(ring, worn * above))
        return loft(rings, np.array(colors), 38)

    first = tail([66, 80], 52, 99, joint_1)
    for z, tall, chord in ((62, 6, 10), (77, 5, 8.5), (91, 3.6, 7)):
        first += blade(top(z) - A(0, 1, 0), tall, chord, tall, 2.6)
    write(folder, "space_whale_tail_1", first)
    last = tail([109, 120], 97, 138, joint_2)
    for z, tall, chord in ((105, 3, 6), (116, 2.4, 5)):
        last += blade(top(z) - A(0, 0.6, 0), tall, chord, tall, 1.8)
    for side in (1, -1):  # broad lobes, drawn out into long streamers; the left one has lost its tip
        lobe = wing([(1, 10, 117), (14, 11, 121), (29, 13, 128), (41, 16, 138), (47, 19, 149)], [20, 17, 12, 7, 1.6], [5, 3.2, 2, 1.2, 0.4], 0.0, 0.2, 5, None if side > 0 else {9: 0.45, 10: 0.6})
        last += lobe if side > 0 else lobe.mirrored()
        long = 1.0 if side > 0 else 0.55
        last += tube([A(side * 46, 18.6, 148), A(side * 47.5, 20, 148 + 9 * long), A(side * 46, 20, 148 + 20 * long), A(side * 43, 18.5, 148 + 30 * long)], [0.8, 0.6, 0.4, 0.08], 4, TIP)
    last += tube([A(0, 11.5, 136), A(0.6, 12.5, 146), A(-0.6, 12, 156), A(0, 10, 166)], [1.9, 1.1, 0.6, 0.1], 5, FLANK)
    write(folder, "space_whale_tail_2", last)

    shoulder = A(31, -13, -40)
    reach = [(27, -12, -62), (43, -17, -58), (62, -24, -45), (80, -29, -24), (95, -29, 2), (104, -24, 26)]
    fin = wing(reach, [42, 37, 28, 20, 12, 2.5], [11, 7.5, 5, 3.2, 1.8, 0.5], 0.16, 0.17, 1)
    write(folder, "space_whale_fin_r", fin)
    torn = wing(reach, [42, 37, 28, 20, 12, 2.5], [11, 7.5, 5, 3.2, 1.8, 0.5], 0.16, 0.17, 1, {7: 0.62, 8: 0.5, 9: 0.78})
    write(folder, "space_whale_fin_l", torn.mirrored())

    # slow lights: a line along the flank, loose rows in the folds of the throat, a few on the back
    def lit(cast, zs, low):
        soup = Soup()
        for side in (1, -1):
            for z in zs:
                z = z + rng.uniform(-1.2, 1.2)
                mid, wide, up, down = whale_at(z)
                at, n = cast((side * (wide + 30), mid - low * down + 0.9 * math.sin(z * 0.14), z), (-side, 0, 0))
                if at is not None and rng.random() < 0.9:
                    soup += spark(at, n, (0.75 + 1.0 * rng.random() ** 2) * (0.55 + 0.45 * min(1, wide / 30)), long=1.5)
        return soup

    glow = lit(cast, np.arange(-70, 46, 4.3), 0.36)
    for a in (0.95, 1.25, 1.55, 1.85, 2.2):
        for z in np.arange(-88 + 9 * abs(a - 1.55), 2, 7.5):
            if rng.random() < 0.72:
                mid, wide, up, down = whale_at(z)
                way = A(math.cos(a), -math.sin(a), 0)
                at, n = cast(A(0, mid - 2, z + rng.uniform(-2, 2)) + way * 90, -way)
                if at is not None:
                    glow += spark(at, n, rng.uniform(0.6, 1.15), long=1.7)
    for z in np.arange(-96, 30, 9.0):
        for side in (1, -1):
            if rng.random() < 0.7:
                at, n = cast((side * whale_at(z)[1] * 0.52, 90, z + rng.uniform(-3, 3)), (0, -1, 0))
                glow += spark(at, n, rng.uniform(0.5, 0.95), long=1.2)
    write(folder, "space_whale_glow", glow, "Neon")
    write(folder, "space_whale_tail_1_glow", lit(ground_of(first), np.arange(60, 98, 4.5), 0.2), "Neon")
    write(folder, "space_whale_tail_2_glow", lit(ground_of(last), np.arange(104, 117, 4.5), 0.1), "Neon")
    near = lambda *v: {"at": [round(float(x), 2) for x in v]}
    ANCHORS["space_whale"] = {"pivot_tail_1": near(*joint_1), "pivot_tail_2": near(*joint_2), "pivot_fin_r": near(*shoulder), "pivot_fin_l": near(*(shoulder * A(-1, 1, 1))),
                              "feed_point": near(0, -4, -134), "ride_along_r": near(135, 4, -10), "ride_along_l": near(-135, 4, -10), "belly_light": near(0, -42, -45),
                              "_note": "pieces share one origin; tail_2 and its lights hang on tail_1. Swing: tail 1 and 2 around X up to 9 degrees each, around Y up to 5; fins around Z up to 14."}


def space_shoal(folder):
    """24 small swimmers of one kind on a bent, rising band around the middle. They swim counterclockwise seen from above."""
    rng = np.random.default_rng(12)
    soup = Soup()
    dark, pale, tip = hue("#2F4656"), hue("#8FA9AE"), hue("#B9C6BE")
    places = []
    for k in range(24):
        t = (k // 3) / 7.0  # threes behind each other, tight at the head, drawn out at the end
        lane = k % 3
        a = 0.35 + 3.9 * t ** 1.15 + 0.1 * lane + rng.normal(0, 0.035)
        r = 66 + 9 * (lane - 1) * (1 + 0.6 * t) + 8 * math.sin(t * 5) + rng.normal(0, 2)
        y = 15 * math.sin(a * 0.9 - 0.4) + 8 * (lane == 1) + rng.normal(0, 2.2) - 4
        places.append((a, r, y, (1.15 if k % 7 == 2 else 1) * rng.uniform(0.78, 1.05)))
    for a, r, y, size in places:
        bend = rng.uniform(-0.5, 0.5) + 0.6
        rows, colors = [], []
        for z, wide, up, down in ((-9, 0.5, 0.5, 0.5), (-7.4, 1.5, 1.5, 1.7), (-4.2, 2.1, 2.5, 2.3), (-0.5, 1.8, 2.3, 1.7), (3.2, 1.0, 1.3, 0.9), (7, 0.4, 0.55, 0.4)):
            off = A(bend * (max(z, 0) / 7) ** 1.6 * 1.7, 0, 0)
            rows.append(A([0, up, z], [wide * 0.8, 0.55 * up, z], [wide, -0.25 * down, z], [0, -down, z], [-wide, -0.25 * down, z], [-wide * 0.8, 0.55 * up, z]) + off)
            half = blend(dark, pale, 0.3)
            colors.append(np.array([dark, half, pale, pale, pale, half]))
        one = loft(rows, np.array(colors), 62)
        off = A(bend * 1.7, 0, 0)

        def fin(points, tone):
            """A skin over a row of points: front edge and back edge by turns."""
            p = np.array([points[i : i + 3] for i in range(len(points) - 2)], float)
            p[1::2] = p[1::2, ::-1]
            n = np.repeat(unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).sum(0))[None], 3, 0)
            shade = blend(dark, tone, np.linspace(0.15, 1, len(points)))
            c = np.array([shade[i : i + 3] for i in range(len(points) - 2)])
            c[1::2] = c[1::2, ::-1]
            return Soup(np.concatenate([p, p[:, ::-1]]), np.concatenate([[n] * len(p), [-n] * len(p)]), np.concatenate([c, c[:, ::-1]]))

        one += fin([(0, 2.1, -4.4), (0, 1.9, 0.4), (0, 4.9, -0.8), (0, 5.6, 2.6)], tip)
        for s in (1, -1):  # long side fins like a swallow, and a tail drawn out into two threads
            one += fin([(s * 1.8, -0.5, -5.2), (s * 1.6, -0.7, -1.8), (s * 5.4, 0.3, -2.6), (s * 5.0, 0.2, -0.4), (s * 9.4, 1.5, 3.6)], pale)
            one += fin([off + A(0, s * 0.3, 6.4), off + A(bend * 0.5, 0, 8.6), off + A(bend * 0.8, s * 2.6, 9.6), off + A(bend * 1.4, s * (3.7 if s > 0 else 2.9), 16.0 if s > 0 else 14.0)], tip)
        way = A(-math.sin(a), 0.12 * math.cos(a * 0.9), -math.cos(a))  # position (cos, -sin): turns counterclockwise from above
        back = -unit(way)
        right = unit(np.cross(A(0.25 * math.cos(a), 1, -0.25 * math.sin(a)), back))
        turn = np.stack([right, np.cross(back, right), back], 1)
        soup += one.moved((math.cos(a) * r, y, -math.sin(a) * r), turn, size)
    write(folder, "space_shoal", soup, most=2500)
    ANCHORS["space_shoal"] = {"spot_point": {"at": [0, 0, 0]}, "turns": "around +Y, positive angle (CFrame.Angles(0, t, 0)): heads go first"}


def space_pillar(folder, name, seed, spine, knobs):
    """A column of dust: dense billows, drawn out to one side by the light. Lit side +X and above, shadow -X and below."""
    cell = 6.0
    p, low = grid((126, 172, 92), cell)
    rng = np.random.default_rng(int(seed * 10))
    spine = np.array(spine, float)  # y, x, z, radius
    domes = []
    for y in np.arange(-132, spine[-1, 0], 13):  # a core, and round heads that swell out of it, larger and looser below
        cx, cz, r = (np.interp(y, spine[:, 0], spine[:, i]) for i in (1, 2, 3))
        domes.append((cx, y, cz, r * 0.8))
        for k in range(4):
            a = k * 2.4 + y * 0.31 + rng.uniform(-0.5, 0.5)
            size = r * rng.uniform(0.3, 0.55)
            far = r * 1.02 - size * 0.5
            domes.append((cx + math.cos(a) * far * 1.08, y + rng.uniform(-6, 6), cz + math.sin(a) * far * 0.85, size))
    for kx, ky, kz, kr, long, lean in knobs:  # smaller towers that stand at its side and run out into tips
        for t in np.linspace(0, 1, 9):
            size = kr * (1 - 0.8 * t ** 1.3)
            x0, y0 = kx + lean * long * t, ky + long * t
            domes.append((x0, y0, kz, size))
            for side in (-1, 1):
                domes.append((x0 + side * size * rng.uniform(0.3, 0.75), y0 + rng.uniform(-4, 4), kz + rng.uniform(-0.6, 0.6) * size, size * rng.uniform(0.4, 0.66)))
    q = warped(p / 60, 1.0, 0.1, seed) * 60
    total = np.zeros(p.shape[:-1])
    for dx, dy, dz, size in domes:
        d = size - np.linalg.norm((q - A(dx, dy, dz)) * A(1, 0.9, 1.05), axis=-1)
        total += np.exp(np.clip(d / 3.2, -40, 12))
    solid = np.log(np.maximum(total, 1e-12)) * 3.2
    solid = solid + 2.4 * noise(p[..., 0] / 15, p[..., 1] / 15, p[..., 2] / 15 + seed) 
    v, f = carved(solid, low, cell, 2420, 0.5)
    n = smooth_normals(v, f, 1)
    light = unit(A(0.8, 0.55, 0.1))
    shine = n @ light
    rust, ember, petrol, deep = hue("#94503C"), hue("#C98563"), hue("#3A6E78"), hue("#2A3C4B")
    spot = fbm(v / 60, 1.5, 2, seed)
    high = (v[:, 1] + 150) / 300
    c = blend(blend(deep, petrol, smooth(-0.9, -0.2, shine + 0.3 * spot)), rust, smooth(-0.35, 0.35, shine + 0.35 * spot + 0.25 * (high - 0.5)))
    c = blend(c, ember, smooth(0.5, 0.95, shine + 0.2 * spot) * smooth(0.1, 0.6, high))  # bright edges where the light eats the dust
    c = blend(c, deep, smooth(0.22, 0.0, high) * 0.6)
    write(folder, name, Soup(v[f], n[f], c[f]), most=2500)
    ANCHORS[name] = {"lit_side": [1, 0, 0], "foot": {"at": [0, -148, 0]}, "_note": "turn so that +X looks to the brightest star; transparency about 0.35 to 0.5"}


MAKE |= {"space_whale": space_whale, "space_shoal": space_shoal,
         "space_pillar_a": lambda f: space_pillar(f, "space_pillar_a", 3.1, [(-150, -8, 0, 72), (-95, -8, 2, 57), (-30, -6, 0, 45), (35, 0, -4, 36), (85, 8, -2, 30), (122, 15, 0, 17), (142, 19, 0, 7)], [(48, -96, 8, 36, 138, 0.1), (-46, -60, -4, 27, 108, -0.08), (-14, 52, 6, 17, 52, -0.15)]),
         "space_pillar_b": lambda f: space_pillar(f, "space_pillar_b", 8.7, [(-150, -6, 0, 66), (-105, -2, -4, 52), (-55, 8, 0, 38), (0, 18, 4, 30), (45, 30, 2, 24), (85, 43, 0, 14), (108, 50, 0, 5)], [(-44, -104, 6, 33, 148, 0.06), (54, -110, -8, 26, 74, 0.2), (6, 2, -6, 15, 74, 0.16)])}


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(args[0])
    folder.mkdir(parents=True, exist_ok=True)
    file = Path(__file__).resolve().parents[2] / "world" / "anchors" / "space_bodies.json"
    known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    for name in args[1:] or MAKE:
        ANCHORS.clear()
        MAKE[name](folder)
        pieces = ANCHORS.pop("_pieces")
        low, high = np.min([p["low"] for p in pieces.values()], 0), np.max([p["high"] for p in pieces.values()], 0)
        known[name] = {"size": (high - low).round(1).tolist(), "middle": ((high + low) / 2).round(1).tolist(), "pieces": pieces, "anchors": ANCHORS.get(name, {})}
        print("TOTAL", name, sum(p["triangles"] for p in pieces.values()))
    rows = []
    for name in [n for n in MAKE if n in known]:  # one line for each piece and each anchor
        entry = known[name]
        part = lambda d: "{\n" + ",\n".join(f"   {json.dumps(k)}: {json.dumps(x)}" for k, x in d.items()) + "\n  }" if d else "{}"
        rows.append(f' "{name}": {{\n  "size": {json.dumps(entry["size"])},\n  "middle": {json.dumps(entry["middle"])},\n  "pieces": {part(entry["pieces"])},\n  "anchors": {part(entry["anchors"])}\n }}')
    file.write_text("{\n" + ",\n".join(rows) + "\n}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
