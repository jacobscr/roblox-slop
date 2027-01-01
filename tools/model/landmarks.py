"""Rocks, crystals, rocket, landing pad, landmarks and tools for Bubble Meadow.
blender -b --factory-startup --python tools/model/landmarks.py -- OUT_DIR [names]

Two ways of making a form:
- stone, turf, giants: a distance field on a grid (`Clay`), skinned and reduced. Planes stay planes, edges are worn.
- machines: turned profiles (`lathe`), bevelled plates (`plate`) and tubes, exactly symmetric.
`cut` + `paint` give clean colour borders without textures: the mesh gets an edge where the colour changes.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.append(str(Path(__file__).parent))
import kit as k

P = k.PALETTE
rgb, mix = k.rgb, k.mix
TAU = math.tau

GOLD, GOLD_DARK = rgb(255, 200, 84), rgb(226, 150, 62)  # only on things the player can use
TURF, TURF_LIP, TURF_LIGHT = rgb(104, 212, 190), rgb(58, 164, 160), rgb(160, 236, 206)
BANDS = [rgb(212, 184, 228), rgb(150, 128, 204), rgb(188, 160, 220), rgb(122, 106, 186), rgb(226, 194, 226), rgb(166, 140, 210)]


# Fields: every shape is a function of an (n, 3) or grid array of points --------------------------------------------


def length(q):
    return np.sqrt((q * q).sum(-1))


def smin(a, b, r):
    h = np.clip(0.5 + 0.5 * (b - a) / r, 0, 1)
    return b + (a - b) * h - r * h * (1 - h)


def smax(a, b, r):
    return -smin(-a, -b, r)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(p, size=1.0, seed=0):
    """Smooth value noise, -1..1."""
    q = p / size + np.array([seed * 17.3 + 100, seed * 5.1 + 100, seed * 9.7 + 100], np.float32)
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    total = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[..., 0] + dx) * 374761393 + (i[..., 1] + dy) * 668265263 + (i[..., 2] + dz) * 2147483647) & 0xFFFFFFFF
                h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
                h = ((h ^ (h >> 16)) & 0xFFFF) / 65535.0
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                total = total + h * w
    return (total * 2 - 1).astype(np.float32)


def spin(x=0, y=0, z=0):
    """Rotation in degrees as a matrix for row vectors (world to local)."""
    m = Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X")
    return np.array(m, np.float32)


def ball(p, at, size, turn=None):
    q = p - np.array(at, np.float32)
    if turn is not None:
        q = q @ turn
    half = np.array(size, np.float32) / 2 if np.ndim(size) else np.full(3, size / 2, np.float32)
    a = length(q / half)
    return a * (a - 1) / np.maximum(length(q / (half * half)), 1e-6)


def box(p, at, size, turn=None, worn=0.5):
    q = p - np.array(at, np.float32)
    if turn is not None:
        q = q @ turn
    q = np.abs(q) - np.array(size, np.float32) / 2 + worn
    return length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - worn


def limb(p, a, b, ra, rb):
    a, b = np.array(a, np.float32), np.array(b, np.float32)
    h = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return length(p - a - h[..., None] * (b - a)) - (ra + (rb - ra) * h)


def facets(p, at, size, count=13, seed=0, worn=0.25, turn=None, cut=(0.76, 1.0)):
    """A stone broken along planes: the planes touch or cut an ellipsoid of this size, `worn` rounds the edges."""
    rng = random.Random(seed)
    q = p - np.array(at, np.float32)
    if turn is not None:
        q = q @ turn
    half = [s / 2 for s in size]
    d = None
    for i in range(count):
        z = 1 - 2 * (i + 0.5) / count + rng.uniform(-0.12, 0.12)
        z = min(max(z, -1), 1)
        a = i * 2.399963 + rng.uniform(-0.35, 0.35) + seed
        r = math.sqrt(1 - z * z)
        n = np.array([math.cos(a) * r, math.sin(a) * r, z], np.float32)
        reach = math.sqrt(sum((c * h) ** 2 for c, h in zip(n, half))) * rng.uniform(*cut)
        e = q @ n - reach
        d = e if d is None else smax(d, e, worn)
    return d


class Strata:
    """Tilted, slightly wavy layers with real ledges, the same idea as the banded terrain."""

    def __init__(self, tall, layers, seed=0, tilt=(0.1, 0.06), wave=0.03, low=-1.0):
        rng = random.Random(seed)
        parts = [rng.uniform(0.6, 1.5) for _ in range(layers)]
        self.edges, z = [], low
        for part in parts[:-1]:
            z += part / sum(parts) * (tall - low)
            self.edges.append(z)
        self.tilt, self.wave, self.size, self.seed = tilt, wave * tall, tall * 0.45, seed
        self.colors = [BANDS[(i + seed) % len(BANDS)] for i in range(layers)]
        self.inset = [(0.0 if (i + seed) % 2 == 0 else 1.0) for i in range(layers)]

    def at(self, p):
        return p[..., 2] + p[..., 0] * self.tilt[0] + p[..., 1] * self.tilt[1] + noise(p * np.array([1, 1, 0.1], np.float32), self.size, self.seed) * self.wave

    def ledge(self, p, deep, soft):
        s, value = self.at(p), np.full(p.shape[:-1], self.inset[0], np.float32)
        for i, edge in enumerate(self.edges):
            value = value + (self.inset[i + 1] - self.inset[i]) * step(-soft, soft, s - edge)
        return value * deep

    def cuts(self):
        return [lambda p, e=e: self.at(p) - e for e in self.edges]

    def color(self, p):
        return np.array(self.colors)[np.digitize(self.at(p), self.edges)]


# Skin -------------------------------------------------------------------------------------------------------------


def _skin(values, low, cell):
    """Surface nets: one point per mixed cell, one quad per crossed grid edge."""
    inside = values < 0
    shape = tuple(n - 1 for n in values.shape)
    corner = lambda a, o: a[o[0] : o[0] + shape[0], o[1] : o[1] + shape[1], o[2] : o[2] + shape[2]]
    offsets = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    count = sum(corner(inside, o).astype(np.int8) for o in offsets)
    active = (count > 0) & (count < 8)
    where = np.argwhere(active)
    index = np.full(shape, -1, np.int64)
    index[active] = np.arange(len(where))
    place, hits = np.zeros((len(where), 3)), np.zeros(len(where))
    for o in offsets:
        for axis in range(3):
            if o[axis]:
                continue
            e = tuple(1 if i == axis else c for i, c in enumerate(o))
            va = values[where[:, 0] + o[0], where[:, 1] + o[1], where[:, 2] + o[2]]
            vb = values[where[:, 0] + e[0], where[:, 1] + e[1], where[:, 2] + e[2]]
            mixed = (va < 0) != (vb < 0)
            t = np.where(mixed, va / np.where(mixed, va - vb, 1), 0)
            point = np.array(o)[None] + t[:, None] * (np.array(e) - np.array(o))[None]
            place += point * mixed[:, None]
            hits += mixed
    points = (where + place / hits[:, None]) * cell + np.array(low)
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        a = inside[tuple(slice(0, -1) if i == axis else slice(1, -1) for i in range(3))]
        b = inside[tuple(slice(1, None) if i == axis else slice(1, -1) for i in range(3))]
        for flip, mask in ((False, a & ~b), (True, ~a & b)):
            at = np.argwhere(mask) + np.array([0 if i == axis else 1 for i in range(3)])
            quad = []
            for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                c = at.copy()
                c[:, u] += du
                c[:, v] += dv
                quad.append(index[c[:, 0], c[:, 1], c[:, 2]])
            quad = np.stack(quad, 1)
            faces.append(quad[:, ::-1] if flip else quad)
    return points, np.concatenate(faces)


class Clay:
    """A block of space. `mesh` turns any field over it into a reduced mesh."""

    def __init__(self, low, high, cell):
        self.low, self.cell = np.array(low, np.float32) - cell * 2, cell
        n = [int((b - a) / cell) + 5 for a, b in zip(low, high)]
        axes = [self.low[i] + np.arange(n[i], dtype=np.float32) * cell for i in range(3)]
        self.p = np.stack(np.meshgrid(*axes, indexing="ij"), -1)

    def upness(self, d, drip):
        """How much the surface looks up; smeared downwards by `drip` studs so that turf hangs over edges."""
        g = np.gradient(d, self.cell)
        up = g[2] / np.maximum(np.sqrt(g[0] ** 2 + g[1] ** 2 + g[2] ** 2), 1e-4)
        n = max(int(drip / self.cell), 1)
        total = np.concatenate([np.cumsum(up, 2), np.repeat(up.sum(2, keepdims=True), n, 2)], 2)
        smeared = (total[..., n:] - total[..., :-n]) / n
        for axis in (0, 1):
            for _ in range(2):
                smeared = (np.roll(smeared, 1, axis) + smeared * 2 + np.roll(smeared, -1, axis)) / 4
        return smeared

    def turf(self, d, thick, at=0.45, drip=2.0, lobes=2.0, ragged=0.35, seed=0, extra=None):
        flat = self.p * np.array([1, 1, 0.12], np.float32)
        w = self.upness(d, drip) - at + noise(flat, lobes, seed) * ragged + noise(flat, lobes * 3, seed + 5) * ragged * 0.8
        if extra is not None:
            w = w + extra
        return d - thick * np.clip(w * 3.5, -1, 1) * (1 + 0.25 * noise(self.p, lobes * 1.6, seed + 9))

    def mesh(self, d, triangles, color, hidden=None, below=0.0, drop=None, relax=0, crumbs=0.0, name="Clay"):
        """`hidden`: a field; faces deeper inside it than `below` are dropped before reducing. `relax` rounds of smoothing.
        `crumbs`: loose bits smaller than this share of the biggest piece disappear."""
        d = d.copy()
        for axis in range(3):  # closed at the border of the block
            for end in (0, -1):
                index = [slice(None)] * 3
                index[axis] = end
                d[tuple(index)] = np.maximum(d[tuple(index)], 0.01)
        points, faces = _skin(d, self.low, self.cell)
        if hidden is not None:
            middle = points[faces].mean(1)
            faces = faces[sample(hidden, self, middle) > -below]
        if drop is not None:
            faces = faces[~drop(points[faces].mean(1))]
        if crumbs:
            faces = _without_crumbs(faces, len(points), crumbs)
        used = np.unique(faces)
        renumber = np.zeros(len(points), np.int64)
        renumber[used] = np.arange(len(used))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points[used].tolist(), [], renumber[faces].tolist())
        mesh.validate()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        ob["color"] = color
        if relax:
            k._select([ob])
            m = ob.modifiers.new("Soft", "SMOOTH")
            m.factor, m.iterations = 0.5, relax
            bpy.ops.object.modifier_apply(modifier=m.name)
        return reduce(ob, triangles)


def _without_crumbs(faces, count, share):
    label = np.arange(count)
    while True:  # every face pulls its corners to the lowest label
        low = label[faces].min(1)
        new = label.copy()
        for c in range(4):
            np.minimum.at(new, faces[:, c], low)
        new = new[new]
        if (new == label).all():
            break
        label = new
    pieces, piece, size = np.unique(label[faces[:, 0]], return_inverse=True, return_counts=True)
    return faces[size[piece] >= size.max() * share]


def sample(values, clay, points):
    q = np.clip((points - clay.low) / clay.cell, 0, np.array(values.shape) - 1.001)
    i = q.astype(np.int64)
    f = q - i
    total = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                total = total + values[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz] * w
    return total


def reduce(ob, triangles):
    k._select([ob])
    ob.data.calc_loop_triangles()
    have = len(ob.data.loop_triangles)
    if have > triangles:
        m = ob.modifiers.new("Less", "DECIMATE")
        m.ratio = triangles / have
        bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


# Paint ------------------------------------------------------------------------------------------------------------


def places(ob):
    out = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", out)
    return out.reshape(-1, 3)


def normals(ob):
    return np.array([v.normal[:] for v in ob.data.vertices], np.float32)


def cut(ob, fields, width=0.05):
    """New edges where a field is zero, as a thin strip, so that a colour change stays a clean line."""
    for field in fields:
        for level in (-width / 2, width / 2):
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bm.verts.ensure_lookup_table()
            value = field(np.array([v.co[:] for v in bm.verts], np.float32)) - level
            tiny = width * 0.05
            layer = bm.verts.layers.float.new("cut")
            for v, x in zip(bm.verts, value):
                v[layer] = 0.0 if abs(x) < tiny else float(x)
            for e in list(bm.edges):
                a, b = e.verts
                if a[layer] * b[layer] < 0:
                    t = a[layer] / (a[layer] - b[layer])
                    _, new = bmesh.utils.edge_split(e, a, t)
                    new[layer] = 0.0
            for f in list(bm.faces):
                on = [v for v in f.verts if v[layer] == 0.0]
                if len(f.verts) > 3 and len(on) == 2:
                    if not any(set(e.verts) == set(on) for e in f.edges):
                        bmesh.utils.face_split(f, on[0], on[1])
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bm.verts.layers.float.remove(layer)
            bm.to_mesh(ob.data)
            bm.free()
    return ob


def paint(ob, fn):
    """fn(points, normals) -> (n, 3) colours."""
    p = places(ob)
    colors = np.broadcast_to(np.asarray(fn(p, normals(ob)), np.float32), p.shape)
    k._paint(ob, [tuple(float(x) for x in c) for c in np.clip(colors, 0, 1)])
    return ob


def blend(a, b, t):
    t = np.asarray(t)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def crisp(ob, angle=48):
    """Big faces rule the normals, so planes look flat and only the worn edges turn."""
    mesh = ob.data
    hard = math.cos(math.radians(angle))
    soft = mesh.attributes.get("Soft")
    soft = [x.value > 0.5 for x in soft.data] if soft else [False] * len(mesh.vertices)
    around = [[] for _ in mesh.vertices]
    for f in mesh.polygons:
        for v in f.vertices:
            around[v].append((f.normal.copy(), f.area))
    out = []
    for f in mesh.polygons:
        n = f.normal
        limit = -0.2 if soft[f.vertices[0]] else hard
        for v in f.vertices:
            total = Vector()
            for other, area in around[v]:
                if other.dot(n) > limit:
                    total += other * area
            out.append(total.normalized() if total.length > 1e-9 else n.copy())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.normals_split_custom_set(out)
    return ob


def soften(ob):
    """Marks a form as soft: its normals run round every edge (turf, moss, flesh)."""
    layer = ob.data.attributes.new("Soft", "FLOAT", "POINT")
    layer.data.foreach_set("value", [1.0] * len(ob.data.vertices))
    return ob


def dress(ob, angle=48, **values):
    return crisp(k.finish(ob, **values), angle)


# Rocks ------------------------------------------------------------------------------------------------------------


def stone(field, low, high, cell, triangles, strata, deep, thick, turf_share=0.35, seed=0, soft=None, turf=None, turf_extra=None, crumbs=0.12, name="Rock"):
    """Rock from a field with ledges in the strata, clean colour bands and a mint turf cap that hangs over the edges."""
    clay = Clay(low, high, cell)
    soft = soft or cell * 1.2
    d = field(clay.p) + strata.ledge(clay.p, deep, soft)
    d = np.maximum(d, -0.3 - clay.p[..., 2])
    parts = []
    grass = None
    if thick:
        extra = turf_extra(clay.p) if turf_extra else None
        grass = clay.turf(d, thick, seed=seed, extra=extra, **(turf or {}))
        cap = clay.mesh(grass, int(triangles * turf_share), TURF, hidden=d, below=thick * 0.3, relax=5, crumbs=crumbs, name="Turf")
        soften(paint(cap, turf_paint))
        under = k._tree_of(cap)
    room = triangles - (len(cap.data.polygons) if thick else 0)
    aim = room * 0.72
    for attempt in range(4):  # the colour cuts cost triangles too
        rock = clay.mesh(d, int(aim), BANDS[0], drop=(lambda c: (sample(grass, clay, c) < -thick * 0.6) & near(under, c, thick * 2)) if thick else None, name="Stone")
        cut(rock, strata.cuts(), width=clay.cell * 0.25)
        have = len(rock.data.polygons)
        if have <= room or attempt == 3:
            break
        aim *= room / have * 0.97
        bpy.data.objects.remove(rock)
    paint(rock, lambda p, n: strata.color(p))
    return [rock] + ([cap] if thick else [])


def near(tree, points, reach):
    return np.array([(tree.find_nearest(Vector(p), reach)[0] is not None) for p in points.tolist()])


def turf_paint(p, n):
    c = blend(TURF_LIP, TURF, step(-0.1, 0.65, n[:, 2]))
    return blend(c, TURF_LIGHT, step(0.86, 1.0, n[:, 2]) * 0.55)


def top(p, height, lean=(0.0, 0.0)):
    """Everything above a slanted plane: gives a stone the flat, turfed head of the terrain."""
    n = np.array([-lean[0], -lean[1], 1], np.float32)
    return (p @ n - height) / math.sqrt(float(n @ n))


def boulder_small():
    def field(p):
        d = smax(facets(p, (-0.3, 0.2, 1.4), (5.4, 4.8, 7), 13, 3, 0.16), top(p, 3.5, (0.22, 0.1)), 0.25)
        return smin(d, smax(facets(p, (2.3, -1.1, 0.4), (2.7, 2.5, 3.2), 10, 8, 0.14), top(p, 1.9, (-0.2, 0.1)), 0.15), 0.1)

    parts = stone(field, (-3.6, -3.2, -0.3), (4.2, 3.2, 4.8), 0.1, 500, Strata(4, 3, 2, (0.16, -0.08)), 0.14, 0.34, 0.6, seed=4, turf=dict(drip=0.9, lobes=1.3, ragged=0.3, at=0.5))
    return dress(k.keep(parts), shade=0.7, reach=1.6)


def boulder_medium():
    def field(p):
        d = smax(facets(p, (0, 0.3, 2.6), (9.6, 8.2, 14), 13, 11, 0.3, spin(0, 6, 0)), top(p, 7.4, (-0.2, 0.12)), 0.4)
        d = smin(d, smax(facets(p, (-3.8, -1.6, 1.2), (5.4, 5, 8), 11, 5, 0.25), top(p, 4.0, (0.2, 0.1)), 0.3), 0.15)
        return smin(d, smax(facets(p, (3.7, -2.6, 0.4), (3.8, 3.4, 5), 10, 9, 0.2), top(p, 2.0, (-0.15, 0.1)), 0.2), 0.15)

    parts = stone(field, (-7, -5.5, -0.3), (6.5, 5.5, 9.5), 0.17, 1000, Strata(8.2, 5, 1, (0.14, 0.08)), 0.28, 0.6, 0.55, seed=2, turf=dict(drip=1.6, lobes=2.4, ragged=0.28, at=0.5))
    return dress(k.keep(parts), shade=0.75, reach=3)


def boulder_large():
    def field(p):
        d = smax(facets(p, (0.5, 0.5, 4), (16, 13, 25), 14, 21, 0.45, spin(4, -8, 0)), top(p, 13.2, (0.18, 0.1)), 0.6)
        d = smin(d, smax(facets(p, (-6, -2, 2), (9.5, 8.6, 17), 12, 14, 0.4, spin(0, 8, 0)), top(p, 8.0, (-0.12, 0.14)), 0.5), 0.25)
        d = smin(d, smax(facets(p, (5.8, -4, 0.8), (7, 6.4, 9.6), 11, 4, 0.35), top(p, 4.4, (0.1, 0.16)), 0.35), 0.25)
        return smin(d, facets(p, (-1.8, -6.4, 0.3), (4, 3.4, 3.4), 10, 6, 0.25), 0.2)

    parts = stone(field, (-12, -9, -0.3), (11, 9, 16.5), 0.27, 1500, Strata(14, 5, 4, (0.12, 0.1)), 0.5, 0.9, 0.5, seed=7, turf=dict(drip=2.4, lobes=4, ragged=0.2, at=0.62), crumbs=0.2)
    return dress(k.keep(parts), shade=0.8, reach=5)


def rock_slab():
    def field(p):
        d = smax(facets(p, (0.4, 0, 0.2), (11.5, 8.4, 6), 13, 17, 0.2, cut=(0.84, 1)), top(p, 1.9, (0.07, 0.03)), 0.25)
        return smin(d, smax(facets(p, (-4.6, -2.6, 0), (4.4, 3.6, 3.4), 10, 2, 0.15), top(p, 1.0, (-0.1, 0.05)), 0.2), 0.1)

    parts = stone(field, (-7.4, -5.4, -0.3), (7, 5.4, 3.4), 0.14, 500, Strata(2.4, 3, 3, (0.05, 0.03), low=-0.3), 0.26, 0.36, 0.6, seed=3, turf=dict(drip=0.6, lobes=2.4, ragged=0.22, at=0.55))
    return dress(k.keep(parts), shade=0.6, reach=1.5, ground=0.35)


def rock_needle():
    def pillar(p, count, seed, worn):
        rng, d = random.Random(seed), None
        for i in range(count):
            a = (i + rng.uniform(-0.28, 0.28)) / count * TAU
            e = p[..., 0] * math.cos(a) + p[..., 1] * math.sin(a) + p[..., 2] * rng.uniform(-0.03, 0.03) - rng.uniform(0.84, 1.0)
            d = e if d is None else smax(d, e, worn)
        return d

    def field(p):
        # bent like a thorn: every layer slides a little further than the one below
        z = np.maximum(p[..., 2], 0)
        wide = 5.4 * (1 - 0.72 * np.clip(z / 31, 0, 1) ** 0.8)
        q = np.stack([(p[..., 0] - 0.0085 * z * z - 0.03 * z) / wide, (p[..., 1] - 0.03 * z) / (wide * 0.86), z / 30], -1)
        d = pillar(q, 5, 9, 0.05) * wide * 0.85
        d = smax(d, top(p, 35.4, (-0.7, 0.1)), 0.4)
        d = smin(d, smax(facets(p, (-3.6, -1.4, 2), (6.4, 6, 24), 12, 13, 0.35, spin(0, 8, 0)), top(p, 10, (-0.2, 0.12)), 0.4), 0.3)
        return smin(d, smax(facets(p, (3.4, -2.8, 1), (5, 4.6, 10), 11, 22, 0.3), top(p, 4.6, (0.15, 0.15)), 0.3), 0.25)

    parts = stone(field, (-8.5, -7, -0.3), (15, 8, 33), 0.27, 1500, Strata(30, 8, 9, (0.34, 0.1), wave=0.015), 0.34, 0.7, 0.34, seed=5, turf=dict(drip=2.0, lobes=3.4, ragged=0.15, at=0.6), crumbs=0.15)
    return dress(k.keep(parts), shade=0.8, reach=6, ground=0.3)


def cliff_rubble():
    stones = [((-1, 3.4, 2.5), (10, 7.4, 16), 1, 9.4, (0.16, 0.1)), ((-7.4, 1.8, 1.4), (7.8, 6.6, 11), 2, 5.8, (-0.2, 0.1)), ((6.4, 2.4, 1.6), (8, 6.6, 12), 3, 5.4, (-0.24, 0.1)),
              ((2.6, -2, 0.8), (5.6, 5, 7.6), 4, 3.4, (0.12, 0.2)), ((-4, -2.8, 0.6), (4.6, 4.2, 6), 5, 2.4, (0.2, 0.1)), ((9, -2.4, 0.4), (3.6, 3, 3), 6, 9, (0, 0)),
              ((-9.8, -2.6, 0.2), (3, 2.6, 2.4), 7, 9, (0, 0)), ((-0.6, -5.4, 0.1), (2.6, 2.4, 2), 8, 9, (0, 0))]

    def field(p):
        d = None
        for at, size, seed, high, lean in stones:
            e = smax(facets(p, at, size, 11, seed * 3 + 1, 0.28, spin(seed * 7 % 11, -5 + seed * 5 % 11, 0)), top(p, high + at[0] * -lean[0] + at[1] * -lean[1], lean), 0.35)
            d = e if d is None else smin(d, e, 0.12)
        return d

    parts = stone(field, (-13, -8, -0.3), (12, 8, 11.5), 0.25, 1500, Strata(9, 4, 0, (0.1, 0.12), wave=0.05), 0.33, 0.65, 0.52, seed=9, turf=dict(drip=1.5, lobes=2.6, ragged=0.25, at=0.5), crumbs=0.05)
    return dress(k.keep(parts), shade=0.85, reach=3.5)


def stepping_stone():
    def field(p):
        return smax(facets(p, (0, 0, 0), (5.8, 5.2, 5), 13, 12, 0.14, cut=(0.88, 1)), top(p, 0.95, (0.02, 0.01)), 0.18)

    # turf only grows on one side, the middle is worn bare by feet
    side = lambda p: step(-1.2, 1.4, p[..., 0] * 0.8 + p[..., 1] * 0.6) * 1.2 - 1.0
    parts = stone(field, (-3.4, -3.2, -0.3), (3.4, 3.2, 1.7), 0.085, 400, Strata(1.1, 2, 0, (0.05, 0.04), low=-0.2), 0.1, 0.2, 0.6, seed=11, turf=dict(drip=0.3, lobes=1.6, at=0.45, ragged=0.25), turf_extra=side)
    return dress(k.keep(parts), shade=0.5, reach=0.8, ground=0.4)


# Crystals ---------------------------------------------------------------------------------------------------------


def crystal(foot, height, radius, lean, seed, colors, sides=6):
    """Six-sided prism with a crooked point. Every facet has its own flat tone, worn edges catch the light."""
    rng = random.Random(seed)
    bm = bmesh.new()
    angles = [(i + rng.uniform(-0.16, 0.16)) / sides * TAU + rng.uniform(0, 0.4) * 0 + seed for i in range(sides)]
    tip_at = height * rng.uniform(0.95, 1.0)
    off = rng.uniform(0, TAU)
    low = [bm.verts.new((math.cos(a) * radius * 0.8, math.sin(a) * radius * 0.8, -height * 0.06)) for a in angles]
    top_ring = [bm.verts.new((math.cos(a) * radius, math.sin(a) * radius, height * (0.72 + 0.1 * math.cos(a - off)))) for a in angles]
    tip = bm.verts.new((math.cos(off) * radius * 0.3, math.sin(off) * radius * 0.3, tip_at))
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((low[i], low[j], top_ring[j], top_ring[i]))
        bm.faces.new((top_ring[i], top_ring[j], tip))
    edges = [e for e in bm.edges if not (e.verts[0] in low and e.verts[1] in low)]
    big = set()
    made = bmesh.ops.bevel(bm, geom=edges, offset=radius * 0.055, segments=1, affect="EDGES", clamp_overlap=True)
    worn = set(made["faces"])
    bm.normal_update()
    tone = {}
    light = Vector((-0.5, -0.62, 0.6)).normalized()
    for f in bm.faces:
        tone[f.index if f.index >= 0 else id(f)] = 0
    layer = bm.verts.layers.float_color.new("Col")
    faces = [(f, f in worn, max(f.normal.dot(light), -0.4) * 0.5 + 0.5 + rng.uniform(-0.12, 0.12)) for f in bm.faces]
    bmesh.ops.split_edges(bm, edges=bm.edges)
    dark, middle, pale = colors
    for f, edge, t in faces:
        if not f.is_valid:
            continue
        for v in f.verts:
            up = min(max(v.co.z / height, 0), 1)
            c = mix(dark, middle, min(up * 1.7 + 0.1, 1))
            c = mix(c, pale, max(up - 0.5, 0) * 1.3)
            c = mix(mix(c, dark, 0.45), mix(c, pale, 0.35), min(max(t, 0), 1))
            if edge:
                c = mix(c, pale, 0.65)
            v[layer] = (*c, 1)
    turn = Vector((0, 0, 1)).rotation_difference(Vector((lean[0], lean[1], 1)).normalized()).to_matrix().to_4x4()
    bm.transform(Matrix.Translation(foot) @ turn)
    return k._object("Crystal", bm, middle)


ROSE = (rgb(170, 58, 132), rgb(255, 128, 176), rgb(255, 232, 236))
AQUA = (rgb(56, 120, 196), rgb(112, 212, 240), rgb(236, 255, 255))


def crystal_cluster():
    base = lambda p: smin(facets(p, (0, 0, 0), (5, 4.4, 2.6), 11, 3, 0.12), facets(p, (1.6, -1, 0), (2.4, 2.2, 1.8), 10, 5, 0.1), 0.1)
    parts = stone(base, (-3, -3, -0.3), (3.4, 3, 1.8), 0.12, 160, Strata(1.6, 2, 1, (0.1, 0.1), low=-0.3), 0.08, 0, seed=1)
    list_ = [((0.1, 0.3, 0.6), 5.5, 0.95, (0.06, 0.04), ROSE), ((-1.0, -0.1, 0.5), 3.9, 0.72, (-0.42, -0.1), ROSE), ((1.1, 0.2, 0.5), 3.3, 0.66, (0.5, 0.06), ROSE),
             ((0.4, -0.9, 0.4), 2.4, 0.55, (0.2, -0.5), ROSE), ((-0.9, -1.0, 0.3), 1.7, 0.42, (-0.5, -0.6), AQUA), ((1.9, -0.8, 0.3), 1.5, 0.38, (0.6, -0.4), AQUA), ((-0.3, 1.3, 0.4), 2.6, 0.6, (-0.1, 0.55), ROSE)]
    parts += [crystal(at, h, r, lean, i + 2, c) for i, (at, h, r, lean, c) in enumerate(list_)]
    return dress(k.keep(parts), shade=0.45, reach=1.6, light=0.06, mottled=0.02)


def crystal_giant():
    def base(p):
        d = smax(facets(p, (0, 0.6, 0.5), (17, 14, 13), 13, 5, 0.4), top(p, 4.4, (0.06, 0.08)), 0.4)
        d = smin(d, smax(facets(p, (6, -3.6, 0), (8.6, 7.4, 8), 11, 8, 0.3), top(p, 2.0, (0.1, 0.1)), 0.3), 0.3)
        return smin(d, facets(p, (-6.6, -3.4, 0), (7.4, 6.4, 6), 11, 2, 0.3), 0.3)

    parts = stone(base, (-12, -10, -0.3), (12, 10, 6.5), 0.33, 290, Strata(5, 2, 1, (0.08, 0.05), low=0.3), 0.35, 0, seed=6)
    list_ = [((0.4, 1.4, 2.2), 24.2, 3.7, (0.07, 0.03), ROSE), ((-4.2, 0.4, 1.6), 16.5, 2.7, (-0.34, -0.03), ROSE), ((4.8, 0.6, 1.6), 13, 2.4, (0.46, 0.05), ROSE),
             ((1.6, -4, 1.4), 9.2, 1.9, (0.14, -0.5), ROSE), ((-3.6, -3.6, 1.0), 6.4, 1.4, (-0.42, -0.5), AQUA), ((7.4, -2.8, 0.8), 5.2, 1.25, (0.55, -0.35), AQUA), ((-1, 5.4, 1.4), 11, 2.2, (-0.1, 0.45), ROSE)]
    parts += [crystal(at, h, r, lean, i + 5, c) for i, (at, h, r, lean, c) in enumerate(list_)]
    return dress(k.keep(parts), shade=0.45, reach=6, light=0.06, mottled=0.02)


# Machines ---------------------------------------------------------------------------------------------------------


def place(ob, at=(0, 0, 0), turn=(0, 0, 0), scale=1.0):
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X")
    ob.data.transform(m @ Matrix.Diagonal((scale, scale, scale, 1)))
    return ob


def _rows(name, rows, colors, close=True):
    """Skin between rows of points; a row of one point is a pole."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("Col")
    made = []
    for row, c in zip(rows, colors):
        made.append([bm.verts.new(p) for p in row])
        for v in made[-1]:
            v[layer] = (*c, 1)
    for a, b in zip(made, made[1:]):
        n = max(len(a), len(b))
        for i in range(n if close else n - 1):
            j = (i + 1) % n
            corners = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            corners = [c for c in dict.fromkeys(corners)]
            if len(corners) > 2:
                bm.faces.new(corners)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._object(name, bm, colors[0])


def _colored(points, start):
    """(…, colour) points: the colour counts for the part that follows; a thin extra row keeps the border clean."""
    out, now = [], points[0][-1]
    for i, p in enumerate(points):
        out.append((*p[:-1], now))
        if p[-1] != now and i + 1 < len(points):
            a, b = Vector(p[:-1]), Vector(points[i + 1][:-1])
            c = a + (b - a).normalized() * min(start, (b - a).length * 0.3)
            now = p[-1]
            out.append((*c, now))
    return out


def lathe(points, sides=32, phase=0.0, name="Lathe"):
    """Turned form around Z from (radius, height, colour) points, bottom to top."""
    points = _colored(points, 0.02)
    rows = []
    for r, z, _ in points:
        rows.append([(0, 0, z)] if r < 1e-4 else [(math.cos((i + phase) / sides * TAU) * r, math.sin((i + phase) / sides * TAU) * r, z) for i in range(sides)])
    return _rows(name, rows, [p[-1] for p in points])


def arc(points, color, steps=5):
    """Soft profile through (radius, height) points."""
    return [(max(p[0], 0), p[1], color) for p in k.curve([(r, z, 0) for r, z in points], steps)]


def badge(outline, rings, at=(0, 0), radius=None, name="Badge"):
    """Plate with a shaped rim. outline: (x, z) points round the middle; rings: (scale, height, colour) from the rim in.
    `radius(z)`: the plate is bent round a hull of that radius, else it stands flat, facing -Y."""
    rings = _colored(rings, 0.012)
    rows = []
    for s, h, _ in rings:
        row = []
        for x, z in ([(0, 0)] if s < 1e-4 else [(x * s, z * s) for x, z in outline]):
            x, z = x + at[0], z + at[1]
            if radius:
                r = radius(z)
                row.append((math.sin(x / r) * (r + h), -math.cos(x / r) * (r + h), z))
            else:
                row.append((x, -h, z))
        rows.append(row)
    return _rows(name, rows, [r[-1] for r in rings])


def circle(r, n=24, squash=1.0):
    return [(math.cos(i / n * TAU) * r, math.sin(i / n * TAU) * r * squash) for i in range(n)]


def rounded(w, h, r, n=5):
    out = []
    for cx, cz, start in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        out += [(cx + math.cos(math.radians(start + 90 * i / (n - 1))) * r, cz + math.sin(math.radians(start + 90 * i / (n - 1))) * r) for i in range(n)]
    return out


def star(r, inner=0.55, points=5, soft=4, turn=90):
    """Star with round tips and round valleys."""
    out = []
    for i in range(points * 2 * soft):
        t = i / (points * 2 * soft)
        wave = math.cos(t * points * TAU)
        wave = math.copysign(abs(wave) ** 0.85, wave)
        q = r * (inner + (1 - inner) * (0.5 + 0.5 * wave))
        a = t * TAU + math.radians(turn)
        out.append((math.cos(a) * q, math.sin(a) * q))
    return out


def plate(outline, thick, color, bevel=0.12, segments=2, name="Plate"):
    """Cut from a board: outline in (x, z), thickness along Y, rounded rim."""
    bm = bmesh.new()
    front = [bm.verts.new((x, -thick / 2, z)) for x, z in outline]
    back = [bm.verts.new((x, thick / 2, z)) for x, z in outline]
    n = len(outline)
    rim = [bm.faces.new((front[i], front[(i + 1) % n], back[(i + 1) % n], back[i])) for i in range(n)]
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        loops = [e for e in bm.edges if (e.verts[0].co.y < 0) == (e.verts[1].co.y < 0)]
        bmesh.ops.bevel(bm, geom=loops, offset=bevel, segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return k._object(name, bm, color)


def loop(points, radius, color, sides=8, name="Loop"):
    """Closed tube through 3D points (a hoop, a rim). `radius` may be a function of 0..1."""
    points = [Vector(p) for p in points]
    n = len(points)
    middle = sum(points, Vector()) / n
    axis = sum(((points[i] - middle).cross(points[(i + 1) % n] - middle) for i in range(n)), Vector()).normalized()
    rows = []
    for i, p in enumerate(points):
        ahead = (points[(i + 1) % n] - points[i - 1]).normalized()
        out = ahead.cross(axis).normalized()
        r = radius(i / n) if callable(radius) else radius
        rows.append([p + out * math.cos(s / sides * TAU) * r + axis * math.sin(s / sides * TAU) * r for s in range(sides)])
    rows.append(rows[0])
    ob = _rows(name, rows, [color] * len(rows))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def on_front(points):
    return [(x, 0, z) for x, z in points]


# Rocket -----------------------------------------------------------------------------------------------------------

CREAM, WHITE, INK = rgb(250, 232, 216), P["white"], P["ink"]
SHADE = rgb(232, 206, 206)
GLASS = [rgb(74, 126, 206), rgb(112, 200, 244), rgb(206, 246, 255)]


def hull_radius(profile):
    zs, rs = [z for _, z in profile], [r for r, _ in profile]
    fine = k.curve([(r, z, 0) for r, z in profile], 8)
    fz, fr = [p[1] for p in fine], [p[0] for p in fine]
    return lambda z: float(np.interp(z, fz, fr))


def porthole(radius, z, size, frame, ring_depth=0.34):
    """Deep round window: outer flange, thick ring, domed glass with sky gradient and one glint."""
    o = circle(size, 24)
    parts = [badge(o, [(1.28, -0.12, frame[1]), (1.28, 0.1, frame[1]), (1.22, 0.18, frame[0]), (1.12, ring_depth, frame[0]), (1.0, ring_depth + 0.04, frame[0]), (0.9, ring_depth - 0.06, frame[1]), (0.86, 0.12, GLASS[0]), (0.7, 0.24, GLASS[0]), (0.35, 0.36, GLASS[1]), (0, 0.4, GLASS[1])], (0, z), radius, "Porthole")]
    glint = [(x * 0.2 * size - 0.36 * size, y * 0.34 * size + 0.32 * size) for x, y in circle(1, 12)]
    middle = (sum(p[0] for p in glint) / 12, sum(p[1] for p in glint) / 12)
    parts.append(badge([((x - middle[0]), (y - middle[1])) for x, y in glint], [(1, 0.18, GLASS[2]), (0.9, 0.4, WHITE), (0, 0.42, WHITE)], (middle[0], z + middle[1]), radius, "Glint"))
    return parts


def door(radius, z, w, h, color, frame):
    o = rounded(w, h, w * 0.42, 5)
    parts = [badge(o, [(1.14, -0.1, frame), (1.14, 0.1, frame), (1.08, 0.18, frame), (1.0, 0.18, frame), (0.97, 0.04, INK), (0.93, 0.04, color), (0.91, 0.12, color), (0.6, 0.13, color), (0, 0.13, color)], (0, z), radius, "Door")]
    parts.append(badge(rounded(0.26, 0.7, 0.12, 3), [(1, 0.05, GOLD_DARK), (1, 0.3, GOLD), (0.6, 0.36, GOLD), (0, 0.36, GOLD)], (w * 0.28, z - 0.1), radius, "Handle"))
    parts.append(badge(circle(w * 0.2, 14), [(1.25, 0.1, frame), (1.2, 0.2, frame), (0.95, 0.2, GLASS[0]), (0.5, 0.18, GLASS[1]), (0, 0.18, GLASS[1])], (0, z + h * 0.24), radius, "DoorWindow"))
    return parts


def bead(at, r, color, sides=12):
    n = max(sides // 2, 4)
    return place(lathe([(math.sin(i / n * math.pi) * r if 0 < i < n else 0, -math.cos(i / n * math.pi) * r, color) for i in range(n + 1)], sides, name="Bead"), at)


def tint(ob, field, color, width=0.04):
    """Paints everything where the field is negative, with a clean border."""
    cut(ob, [field], width)
    inside = field(places(ob)) < 0
    layer = ob.data.color_attributes["Col"]
    for i, on in enumerate(inside):
        if on:
            layer.data[i].color = (*color, 1)
    return ob


def skirt(radius, low, high, lift, color, sides=32, rows=4):
    """Raised painted band on the hull; `high(angle)` draws its upper edge (0 = front)."""
    out = []
    for i in range(rows + 2):
        t = min(i / rows, 1)
        row = []
        for s_ in range(sides):
            a = s_ / sides * TAU
            z = low + (high(a if a < math.pi else a - TAU) - low) * t
            r = radius(z) + (lift if i <= rows else -0.05)
            row.append((math.sin(a) * r, -math.cos(a) * r, z + (0.03 if i > rows else 0)))
        out.append(row)
    return _rows("Skirt", out, [color] * len(out))


def around(ob, count, start=0.0, skip=()):
    """Copies round the Z axis."""
    out = []
    for i in range(count):
        if i in skip:
            continue
        copy = ob.copy()
        copy.data = ob.data.copy()
        bpy.context.collection.objects.link(copy)
        copy["color"] = ob["color"]
        out.append(place(copy, turn=(0, 0, start + 360 * i / count)))
    bpy.data.objects.remove(ob)
    return out


def fin(points, thick, color, panel, inner, turn, trim=None, window=None):
    """Swept fin in the (radius, height) plane, with a raised panel on both sides."""
    line = [(p[0], p[1]) for p in k.curve([(x, z, 0) for x, z in points + points[:1]], 3)[:-1]]
    cx, cz = sum(p[0] for p in line) / len(line), sum(p[1] for p in line) / len(line)
    small = [((x - cx) * inner + cx, (z - cz) * inner + cz) for x, z in line[::2]]
    if window:
        small = [(p[0], p[1]) for p in k.curve([(x, z, 0) for x, z in window + window[:1]], 2)[:-1]]
    parts = [plate(line, thick, color, bevel=thick * 0.3, segments=1)]
    parts.append(plate(small, thick + 0.14, panel, bevel=0.06, segments=1))
    if trim:
        parts.append(loop(on_front(line[:: 2]), thick * 0.3, trim, 5))
    return [place(p, turn=(0, 0, turn)) for p in parts]


def bell(r, z, h, inside, sides=20):
    return lathe([(r * 0.55, z + h, INK), (r * 0.7, z + h * 0.6, INK), (r, z + h * 0.12, rgb(120, 104, 160)), (r * 1.04, z, rgb(120, 104, 160)), (r * 0.9, z, INK), (r * 0.72, z + h * 0.4, inside), (0, z + h * 0.55, inside)], sides, name="Bell")


def booster(x, y, z, r, h, color, tip, inside):
    parts = [lathe(arc([(r * 0.8, 0), (r, h * 0.12), (r, h * 0.6)], color, 3)[:-1] + [(r, h * 0.6, WHITE), (r * 1.08, h * 0.61, WHITE), (r * 1.08, h * 0.67, WHITE), (r * 0.98, h * 0.68, tip)] + arc([(r * 0.98, h * 0.68), (r * 0.7, h * 0.88), (0, h)], tip, 3)[1:], 18)]
    parts.append(bell(r * 0.72, -r * 0.75, r * 0.9, inside, 14))
    return [place(p, (x, y, z)) for p in parts]


def rocket_1():
    """Pebble: a plump tin bean with a patch and a bent antenna."""
    main, dark = P["coral"], rgb(222, 92, 100)
    shape = [(1.7, 2.3), (2.75, 3.6), (3.2, 5.8), (3.1, 8.0), (2.45, 10.2), (1.3, 12.0), (0.0, 12.8)]
    radius = hull_radius(shape)
    points = [(0, 2.3, SHADE), (1.5, 2.25, SHADE)] + [(r, z, SHADE if z < 3.4 else CREAM) for r, z, _ in arc(shape, CREAM, 4) if z < 9.7]
    points += [(radius(9.7) + 0.02, 9.7, dark), (radius(9.7) + 0.2, 9.72, dark), (radius(9.95) + 0.24, 9.95, main)] + [(r + 0.17 * (1 if r > 0.1 else 0), z + (0.17 if r < 0.1 else 0), c) for r, z, c in arc(shape, main, 4) if z > 10.1]
    parts = [lathe(points, 30, name="Hull")]
    parts.append(lathe([(radius(3.55) - 0.05, 3.45, dark), (radius(3.6) + 0.16, 3.5, main), (radius(4.1) + 0.16, 4.05, main), (radius(4.2) - 0.05, 4.15, main)], 36, name="Belt"))
    parts += porthole(radius, 8.3, 1.08, (GOLD, GOLD_DARK))
    parts += door(radius, 5.55, 2.1, 2.7, main, rgb(250, 222, 206))
    rivet = lambda x, z: badge(circle(0.13, 8), [(1, -0.02, SHADE), (0.8, 0.09, SHADE), (0, 0.12, WHITE)], (x, z), radius, "Rivet")
    # the patch sits on the left cheek with its four rivets, one group of detail
    parts.append(place(badge(rounded(1.5, 1.3, 0.2, 3), [(1, -0.05, rgb(255, 190, 176)), (1, 0.08, rgb(255, 190, 176)), (0.9, 0.12, rgb(255, 190, 176)), (0.45, 0.12, rgb(255, 190, 176)), (0, 0.12, rgb(255, 190, 176))], (0, 0.0 + 6.9), radius), turn=(0, 0, -52)))
    for x, z in ((-0.55, 6.42), (0.55, 6.42), (-0.55, 7.38), (0.55, 7.38)):
        r = place(rivet(x, z), turn=(0, 0, -52))
        r.data.transform(Matrix.Translation((-0.1 * math.sin(math.radians(52)), -0.1 * math.cos(math.radians(52)), 0)))
        parts.append(r)
    line = [(2.3, 5.4), (3.3, 5.1), (4.3, 3.6), (4.75, 1.6), (4.55, 0.35), (3.95, 0.35), (3.5, 1.7), (2.2, 2.7)]
    for turn in (0, 90, 180):
        parts += fin(line, 0.85, main, rgb(255, 176, 162), 0.55, turn)
        parts.append(place(lathe([(0.0, -0.3, INK), (0.8, -0.3, INK), (0.86, 0.1, CREAM), (0.7, 0.42, CREAM), (0, 0.5, CREAM)], 14), (4.2 * math.cos(math.radians(turn)), 4.2 * math.sin(math.radians(turn)), 0)))
    parts.append(bell(1.5, 0.95, 1.5, rgb(255, 170, 120)))
    parts.append(k.tube([(0, 0, 12.7, 0.13), (0.05, 0, 13.2, 0.11), (0.35, 0, 13.6, 0.1)], INK, 8, 3))
    parts.append(bead((0.45, 0, 13.85), 0.38, rgb(255, 206, 196)))
    for z in (2.9, 1.9, 0.9):  # ladder up to the door
        parts.append(k.tube([(-0.62, -radius(3.6) - 0.5, z, 0.1), (0.62, -radius(3.6) - 0.5, z, 0.1)], GOLD, 6, 1))
    for x in (-0.62, 0.62):
        parts.append(k.tube([(x, -radius(3.9), 3.85, 0.11), (x, -radius(3.6) - 0.5, 3.4, 0.11), (x, -radius(3.6) - 0.5, 0.4, 0.11)], INK, 6, 3))
    return dress(k.keep(tally(parts)), angle=50, shade=0.62, reach=2.2, ground=0.12, mottled=0.0, light=0.14)


def bend_theta(p):
    return np.arctan2(p[:, 0], -p[:, 1])  # 0 = front


def rocket_2():
    """Bubble: a racer. Two boosters carry the swept fins, a wave of mint runs up the hull."""
    main, dark, pale = rgb(96, 210, 186), rgb(44, 148, 150), rgb(190, 246, 226)
    shape = [(1.5, 1.9), (2.45, 3.0), (2.85, 5.2), (2.8, 7.6), (2.3, 9.8), (1.25, 11.8), (0.0, 13.2)]
    radius = hull_radius(shape)
    body = [(0, 1.9, dark), (1.4, 1.85, dark)] + [(r, z, CREAM) for r, z, _ in arc(shape, CREAM, 3) if z < 9.1]
    lip = radius(9.2)
    body += [(lip + 0.02, 9.2, WHITE), (lip + 0.24, 9.22, WHITE), (lip + 0.24, 9.55, WHITE), (radius(9.6) + 0.1, 9.6, main), (radius(10.7) + 0.1, 10.7, WHITE), (radius(11.4) + 0.1, 11.4, main)]
    body += [(r + (0.1 if r > 0.1 else 0), z + (0.1 if r < 0.1 else 0), main) for r, z, _ in arc(shape, main, 4) if z > 11.7]
    parts = [lathe(body, 28, name="Hull")]
    parts.append(skirt(radius, 2.0, lambda a: 4.5 - 0.95 * math.cos(a * 4), 0.07, main))
    parts.append(skirt(radius, 1.95, lambda a: 3.35 - 0.6 * math.cos(a * 4), 0.13, dark, rows=3))
    parts += porthole(radius, 7.75, 1.2, (GOLD, GOLD_DARK), 0.42)
    visor = [(math.cos(math.radians(a)) * 1.72, math.sin(math.radians(a)) * 1.72) for a in range(20, 161, 14)]
    visor += [(math.cos(math.radians(a)) * 1.5, math.sin(math.radians(a)) * 1.5) for a in range(160, 19, -14)]
    path = [(math.sin(x / radius(7.75 + z)) * (radius(7.75 + z) + 0.3), -math.cos(x / radius(7.75 + z)) * (radius(7.75 + z) + 0.3), 7.75 + z, 0.2) for x, z in visor[:11]]
    parts.append(k.tube(path, dark, 8, 1))
    parts += door(radius, 4.7, 2.0, 2.9, main, WHITE)
    for side in (-1, 1):
        parts += booster(side * 3.5, 0.25, 2.3, 0.98, 6.2, CREAM, main, rgb(255, 208, 120))
        for z in (3.6, 6.4):  # clamps between hull and booster
            parts.append(k.tube([(side * 2.2, 0.25, z, 0.3), (side * 3.4, 0.25, z, 0.3)], dark, 8, 1))
        parts.append(place(lathe([(1.0, 3.1, main), (1.1, 3.14, main), (1.1, 3.7, main), (1.0, 3.74, main)], 18), (side * 3.5, 0.25, 0)))
    line = [(3.9, 6.6), (4.7, 6.1), (5.7, 4.2), (6.05, 1.8), (5.75, 0.3), (5.05, 0.3), (4.75, 1.9), (3.9, 3.2)]
    for turn in (0, 180):
        parts += [place(p, (0, 0.25, 0)) for p in fin(line, 0.75, main, pale, 0.52, turn, WHITE)]
        parts.append(place(lathe([(0.0, -0.3, INK), (0.78, -0.3, INK), (0.84, 0.08, WHITE), (0.66, 0.4, WHITE), (0, 0.46, WHITE)], 12), (5.4 * math.cos(math.radians(turn)), 0.25, 0)))
    back = [(2.2, 7.2), (3.1, 7.4), (4.4, 5.0), (5.1, 2.0), (4.9, 0.3), (4.2, 0.3), (3.7, 1.9), (2.0, 3.0)]
    parts += fin(back, 0.75, main, pale, 0.52, 90, WHITE)
    parts.append(place(lathe([(0.0, -0.3, INK), (0.78, -0.3, INK), (0.84, 0.08, WHITE), (0.66, 0.4, WHITE), (0, 0.46, WHITE)], 12), (0, 4.6, 0)))
    parts.append(bell(1.5, 0.55, 1.6, rgb(255, 208, 120), 18))
    parts.append(k.tube([(0, 0, 13.1, 0.13), (0, 0, 13.7, 0.1)], INK, 8, 1))
    parts.append(bead((0, 0, 13.95), 0.36, GOLD))
    return dress(k.keep(tally(parts)), angle=50, shade=0.62, reach=2.2, ground=0.1, mottled=0.0, light=0.14)


def rocket_3():
    """Aurora: a pearl star yacht with wide wings, glowing engines and its own planet ring."""
    main, dark, pale, glow = rgb(150, 106, 236), rgb(92, 66, 176), rgb(214, 190, 255), rgb(140, 255, 226)
    pearl = rgb(240, 232, 250)
    shape = [(1.7, 1.9), (2.5, 2.9), (2.95, 5.0), (2.9, 7.4), (2.3, 9.8), (1.15, 11.9), (0.0, 13.0)]
    radius = hull_radius(shape)
    body = [(0, 1.9, dark), (1.6, 1.85, dark)] + [(r, z, pearl) for r, z, _ in arc(shape, pearl, 3) if z < 9.9]
    lip = radius(10.0)
    body += [(lip + 0.16, 10.02, GOLD), (lip + 0.18, 10.25, GOLD), (radius(10.3) + 0.04, 10.3, main)] + [(r + (0.04 if r > 0.1 else 0), z, main) for r, z, _ in arc(shape, main, 3) if z > 10.5]
    parts = [lathe(body, 28, name="Hull")]
    flame = lambda a, n: (1 - abs(((a / TAU * n) % 1) * 2 - 1)) ** 1.5  # long pointed flames, a valley at the front
    parts.append(skirt(radius, 2.0, lambda a: 3.0 + 3.0 * flame(a, 6), 0.07, pale, 48))
    parts.append(skirt(radius, 1.95, lambda a: 2.5 + 2.4 * flame(a, 6), 0.13, main, 48, 3))
    parts += porthole(radius, 7.7, 1.36, (GOLD, GOLD_DARK), 0.5)
    parts += door(radius, 4.35, 2.0, 2.9, dark, GOLD)
    # the ring floats round the nose, tilted, with a small moon riding on it
    hoop = badge(circle(1, 36), [(3.55, 0, pale), (3.7, 0.13, pale), (4.05, 0.13, glow), (4.2, 0.13, main), (4.7, 0.05, main), (4.7, -0.05, main), (3.7, -0.13, pale), (3.55, 0, pale)], name="Ring")
    parts.append(place(place(hoop, turn=(-90, 0, 0)), (0, 0, 9.5), (-10, 14, 0)))
    parts.append(bead((-3.9, -1.0, 10.72), 0.62, GOLD, 12))
    lean = Matrix.Rotation(math.radians(14), 4, "Y") @ Matrix.Rotation(math.radians(-10), 4, "X")
    for a in (25, 155, 270):  # thin arms hold it
        away = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        end = lean @ (away * 3.7) + Vector((0, 0, 9.5))
        parts.append(k.tube([(away.x * 2.0, away.y * 2.0, 9.6, 0.11), (*end, 0.09)], GOLD, 5, 1))
    for side in (-1, 1):
        parts += booster(side * 3.35, 0.7, 2.2, 0.95, 5.6, pearl, main, glow)
        for z in (1.0, 1.7):
            parts.append(place(lathe([(0.97, z, GOLD), (1.08, z + 0.05, GOLD), (1.08, z + 0.25, GOLD), (0.97, z + 0.3, GOLD)], 16), (side * 3.35, 0.7, 2.2)))
    wing = [(2.2, 7.6), (3.2, 7.2), (5.2, 5.4), (6.9, 4.4), (7.1, 3.5), (6.2, 2.2), (5.9, 0.3), (5.15, 0.3), (4.9, 2.0), (3.6, 2.9), (2.2, 3.0)]
    for turn in (0, 180):
        parts += [place(p, (0, 0.7, 0)) for p in fin(wing, 0.62, main, pale, 0.5, turn, GOLD, [(3.7, 6.0), (5.1, 4.9), (6.3, 4.1), (5.7, 3.1), (4.7, 3.2), (3.7, 3.9)])]
        parts.append(place(lathe([(0.0, -0.3, INK), (0.74, -0.3, INK), (0.8, 0.08, GOLD), (0.62, 0.4, GOLD), (0, 0.46, GOLD)], 12), (5.5 * math.cos(math.radians(turn)), 0.7, 0)))
        side = math.cos(math.radians(turn))
        parts.append(place(lathe(arc([(0, -0.9), (0.34, -0.3), (0.3, 0.4), (0, 1.0)], glow, 3), 10), (7.1 * side, 0.7, 4.2)))
    tail = [(2.0, 8.4), (2.9, 8.9), (4.6, 7.4), (4.4, 5.6), (5.2, 2.2), (4.9, 0.3), (4.2, 0.3), (3.6, 2.0), (2.0, 3.0)]
    parts += fin(tail, 0.62, main, pale, 0.5, 90, GOLD)
    parts.append(place(lathe([(0.0, -0.3, INK), (0.74, -0.3, INK), (0.8, 0.08, GOLD), (0.62, 0.4, GOLD), (0, 0.46, GOLD)], 12), (0, 4.55, 0)))
    parts.append(bell(1.65, 0.5, 1.7, glow, 20))
    finial = star(0.95, 0.5, 5, 3)
    for turn in (0, 180):
        parts.append(place(badge(finial, [(1, 0, GOLD), (0.92, 0.16, GOLD), (0, 0.34, rgb(255, 226, 140))]), (0, 0, 13.5), (0, 0, turn)))
    return dress(k.keep(tally(parts)), angle=50, shade=0.62, reach=2.2, ground=0.1, mottled=0.0, light=0.12)


def landing_pad():
    """Eight petals of deck round a star. Top at 1.0, the ramp points to the front."""
    rim, rim_dark, deck, deck_line = rgb(112, 90, 176), INK, rgb(222, 214, 236), P["coral"]
    parts = [lathe([(0, -0.3, INK), (13.6, -0.3, INK), (14, 0.0, rim), (14, 0.42, rim), (13.75, 0.68, rim), (13.1, 0.74, rgb(80, 66, 136)), (12.6, 0.7, rgb(80, 66, 136)), (0, 0.7, rgb(80, 66, 136))], 64, name="Base")]
    # petals: rounded outside, a gap between them shows the dark base
    outline = []
    for r in (4.8, 12.55):
        half = 22.5 - math.degrees(0.24 / r)
        run = [r and (math.radians(a), r) for a in np.linspace(-half, half, 4 if r < 5 else 8)]
        outline += run if r < 5 else run[::-1]
    flat = [(math.sin(a) * r, math.cos(a) * r - 9) for a, r in outline]
    petal = badge(flat, [(1, -0.55, rgb(168, 152, 204)), (1, -0.12, rgb(168, 152, 204)), (0.985, 0, deck), (0.6, 0, deck), (0, 0, deck)])
    petal = place(place(petal, turn=(-90, 0, 0)), (0, 9, 1.0))
    parts += around(petal, 8)
    chevron = [(-1.5, 0.75), (0, -0.45), (1.5, 0.75), (1.5, 1.55), (0, 0.4), (-1.5, 1.55)]
    arrow = place(place(plate(chevron, 0.1, deck_line, 0.03, 1), turn=(-90, 0, 0)), (0, 9.7, 1.0))
    parts += around(arrow, 8)
    parts.append(lathe([(4.6, 0.6, WHITE), (4.6, 0.98, WHITE), (4.45, 1.08, WHITE), (3.95, 1.08, WHITE), (3.85, 1.0, rgb(255, 176, 162)), (0, 1.0, rgb(255, 176, 162))], 40, name="Middle"))
    medal = badge(star(3.3, 0.5, 5, 5), [(1, -0.1, WHITE), (1, 0.05, WHITE), (0.97, 0.08, WHITE), (0, 0.08, WHITE)])
    parts.append(place(medal, (0, 0, 1.0), (-90, 0, 180)))
    # four tulip lamps between the petals
    cup = [lathe([(0.75, 0.55, INK), (0.8, 0.95, INK), (0.42, 1.15, rim), (0.3, 1.4, rim), (0.26, 2.3, rim), (0.5, 2.5, WHITE), (0.86, 2.95, WHITE), (0.92, 3.2, WHITE), (0.8, 3.22, rgb(255, 214, 190)), (0.72, 3.5, rgb(255, 214, 190)), (0.45, 3.85, rgb(255, 238, 214)), (0, 3.98, rgb(255, 238, 214))], 16, name="Lamp")]
    cup += around(place(badge([(x, z) for x, z in ((-0.42, -0.2), (-0.34, 0.35), (0, 0.85), (0.34, 0.35), (0.42, -0.2), (0, -0.4))], [(1, 0, deck_line), (0.8, 0.12, deck_line), (0, 0.16, deck_line)]), (0, -0.88, 2.95), (-14, 0, 0)), 5)
    lamp = place(k.keep(cup), (0, 13.05, 0))
    parts += around(lamp, 4, 45)
    # ramp with side rails
    bm = bmesh.new()
    deck_edge, foot = -12.7, -17.4
    side = lambda x: [bm.verts.new((x, deck_edge, 1.0)), bm.verts.new((x, foot, -0.12)), bm.verts.new((x, foot, -0.3)), bm.verts.new((x, deck_edge, -0.3))]
    a, b = side(-3.7), side(3.7)
    bm.faces.new(a), bm.faces.new(b[::-1])
    for i in range(4):
        bm.faces.new((a[i], b[i], b[(i + 1) % 4], a[(i + 1) % 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ramp = k._object("Ramp", bm, deck)
    paint(ramp, lambda p, n: np.array(deck))
    slope = math.degrees(math.atan2(1.12, 4.7))
    for y in (-13.9, -15.5):
        mark = place(plate([(x, -z) for x, z in chevron], 0.1, deck_line, 0.03, 1), turn=(-90 + slope, 0, 0))
        parts.append(place(mark, (0, y, 1.0 - (-12.7 - y) * 1.12 / 4.7)))
    parts.append(ramp)
    for x in (-3.9, 3.9):
        parts.append(k.tube([(x, -12.9, 1.0, 0.42), (x, -15, 0.52, 0.42), (x, -17.3, -0.04, 0.42)], rim, 8, 1))
    return dress(k.keep(parts), angle=40, shade=0.55, reach=1.8, ground=0.0, mottled=0.0, light=0.1)


# Tools: the grip lies at the origin, the hoop is up, its mouth looks to the front --------------------------------


def film(outline, z, depth, colors):
    """Soap film in the hoop, already swelling into the next bubble."""
    rings = [(0.99, 0.0, colors[0]), (0.88, depth * 0.48, colors[0]), (0.58, depth * 0.86, colors[1]), (0, depth, colors[1])]
    skin = badge(outline, rings, (0, z), None, "Film")
    back = badge(outline, [(0.99, 0, colors[0]), (0, -0.05, colors[1])], (0, z), None, "FilmBack")
    # no hard rings: the film runs softly from one colour into the next
    paint(skin, lambda p, n: blend(blend(colors[0], colors[1], step(0, depth * 0.6, -p[:, 1])), colors[2], step(depth * 0.55, depth, -p[:, 1])))
    glint = place(badge(circle(1, 10, 0.55), [(1, 0, WHITE), (0.7, 0.05, WHITE), (0, 0.06, WHITE)]), scale=0.17)
    x, top_z = min(p[0] for p in outline) * 0.42, max(p[1] for p in outline) * 0.45
    return [skin, back, place(glint, (x, -depth * 0.78, z + top_z), (-28, 0, -30))]


def spiral(r, z0, z1, turns, thick, color, sides=4):
    n = int(turns * 8)
    return k.tube([(math.cos(i / n * turns * TAU) * r, math.sin(i / n * turns * TAU) * r, z0 + (z1 - z0) * i / n, thick) for i in range(n + 1)], color, sides, 1)


def tally(parts):
    """Prints what costs triangles."""
    cost = {}
    for ob in parts:
        ob.data.calc_loop_triangles()
        key = ob.name.split(".")[0]
        cost[key] = cost.get(key, 0) + len(ob.data.loop_triangles)
    print("COST", sum(cost.values()), sorted(cost.items(), key=lambda x: -x[1]))
    return parts


def wand_1():
    """A bent twig with a willow hoop, tied with string."""
    wood, wood_dark = rgb(196, 142, 138), P["bark_dark"]
    parts = [k.tube([(0.03, 0, -0.85, 0.15), (0, 0, -0.4, 0.17), (0.0, 0, 0.3, 0.15), (0.07, 0, 0.9, 0.12), (0.0, 0, 1.5, 0.11)], wood, 8, 3)]
    parts.append(k.tube([(0.05, 0, 0.72, 0.09), (0.3, 0, 0.92, 0.07), (0.4, 0.0, 1.05, 0.05)], wood, 6, 2))
    parts.append(k.leaf([(0.38, 0, 1.02), (0.62, -0.05, 1.2), (0.85, -0.08, 1.16)], 0.34, P["mint"], 0.03, 0.25, 3))
    parts.append(spiral(0.175, -0.42, 0.36, 5, 0.05, CREAM))
    ring = circle(0.86, 24)
    ring = [(x * (1 + 0.03 * math.sin(3 * i / 24 * TAU)), z * (1 + 0.04 * math.cos(2 * i / 24 * TAU))) for i, (x, z) in enumerate(ring)]
    parts.append(place(loop(on_front(ring), 0.11, wood, 6), (0, 0, 2.32)))
    parts.append(lathe([(0.12, 1.22, GOLD), (0.19, 1.25, GOLD), (0.19, 1.5, GOLD), (0.12, 1.55, GOLD)], 12))
    parts += film(ring, 2.32, 0.34, [rgb(120, 200, 240), rgb(170, 230, 250), rgb(228, 246, 255)])
    return dress(k.keep(tally(parts)), angle=50, shade=0.6, reach=0.5, ground=0.12, mottled=0.02, light=0.1)


def wand_2():
    """Turned candy handle, a blossom-shaped hoop and two leaf guards."""
    main, dark = P["coral"], rgb(214, 84, 110)
    handle = [(0, -1.0), (0.2, -0.92), (0.24, -0.76), (0.15, -0.6), (0.17, -0.3), (0.19, 0.0), (0.16, 0.42), (0.13, 0.62)]
    parts = [lathe(arc(handle, CREAM, 2), 10), lathe([(0.12, 0.6, WHITE), (0.12, 1.0, WHITE), (0.1, 1.4, WHITE)], 8)]
    parts.append(place(spiral(0.165, -0.62, 0.46, 2.6, 0.075, main), (0, 0, 0)))
    parts.append(lathe([(0.13, 0.52, GOLD), (0.24, 0.56, GOLD), (0.26, 0.66, GOLD), (0.2, 0.76, GOLD), (0.12, 0.8, GOLD)], 14))
    parts.append(lathe([(0.1, 1.22, GOLD), (0.2, 1.27, GOLD), (0.2, 1.42, GOLD), (0.1, 1.48, GOLD)], 12))
    for side in (-1, 1):
        parts.append(k.leaf([(side * 0.12, 0, 0.72), (side * 0.42, 0, 0.98), (side * 0.82, 0, 1.0), (side * 1.02, 0, 1.2)], 0.36, P["mint"], 0.05, 0.2, 3))
    petals = [(math.cos(t) * q, math.sin(t) * q) for t, q in ((i / 35 * TAU + math.pi / 2, 1.02 * (0.76 + 0.24 * abs(math.cos(i / 35 * TAU * 2.5)) ** 0.7)) for i in range(35))]
    parts.append(place(loop(on_front(petals), 0.125, main, 6), (0, 0, 2.36)))
    parts.append(place(loop([(x * 0.87, -0.05, z * 0.87) for x, z in petals], 0.05, WHITE, 3), (0, 0, 2.36)))
    parts += film([(x * 0.9, z * 0.9) for x, z in petals], 2.36, 0.5, [rgb(255, 160, 196), rgb(196, 200, 255), rgb(216, 244, 255)])
    return dress(k.keep(tally(parts)), angle=50, shade=0.55, reach=0.5, ground=0.08, mottled=0.0, light=0.1)


def wand_3():
    """Star hoop on a crescent moon, with an orbit ring and a crystal pommel."""
    main, dark, glow = rgb(140, 98, 230), rgb(84, 62, 168), rgb(140, 255, 226)
    stick = lathe(arc([(0.12, -0.74), (0.18, -0.6), (0.15, -0.3), (0.18, 0.05), (0.15, 0.45), (0.12, 0.6)], dark, 2), 10)
    parts = [stick, spiral(0.165, -0.55, 0.45, 3, 0.035, GOLD)]
    parts.append(lathe([(0.0, -1.12, glow), (0.17, -0.92, glow), (0.13, -0.72, glow)], 6))
    parts.append(lathe([(0.1, -0.8, GOLD), (0.22, -0.76, GOLD), (0.22, -0.64, GOLD), (0.12, -0.58, GOLD)], 12))
    parts.append(lathe([(0.12, 0.5, GOLD), (0.23, 0.55, GOLD), (0.23, 0.68, GOLD), (0.12, 0.74, GOLD)], 12))
    outer = [(math.cos(math.radians(a)) * 0.72, math.sin(math.radians(a)) * 0.72) for a in np.linspace(168, 372, 11)]
    inner = [(math.cos(math.radians(a)) * 0.62, math.sin(math.radians(a)) * 0.5 + 0.17) for a in np.linspace(366, 174, 9)]
    parts.append(place(plate([(x, z) for x, z in outer + inner], 0.24, GOLD, 0.06, 1), (0, 0, 1.4)))
    parts.append(place(bead((0, 0, 0), 0.13, glow, 10), (0, -0.12, 0.94)))
    shape = star(1.12, 0.62, 5, 3)
    parts.append(place(loop(on_front(shape), 0.12, main, 6), (0, 0, 2.38)))
    parts.append(place(loop([(x * 0.88, -0.03, z * 0.88) for x, z in shape], 0.055, GOLD, 3), (0, 0, 2.38)))
    parts += film([(x * 0.9, z * 0.9) for x, z in shape], 2.38, 0.5, [rgb(178, 140, 255), rgb(140, 226, 246), rgb(220, 255, 244)])
    orbit = place(loop([(math.cos(i / 24 * TAU) * 1.42, math.sin(i / 24 * TAU) * 1.42, 0) for i in range(24)], 0.045, GOLD, 4), turn=(16, -20, 0))
    parts.append(place(orbit, (0, 0, 2.38)))
    m = Matrix.Rotation(math.radians(-20), 4, "Y") @ Matrix.Rotation(math.radians(16), 4, "X")
    for a, r, c in ((205, 0.17, glow), (20, 0.12, WHITE)):
        at = m @ Vector((math.cos(math.radians(a)) * 1.42, math.sin(math.radians(a)) * 1.42, 0))
        parts.append(bead((at.x, at.y, at.z + 2.38), r, c, 10))
    return dress(k.keep(tally(parts)), angle=46, shade=0.55, reach=0.5, ground=0.05, mottled=0.0, light=0.1)


# Landmarks --------------------------------------------------------------------------------------------------------


def turf_mound(field, low, high, cell, triangles, seed=0):
    """Soft turf lying on the ground around a landmark."""
    clay = Clay(low, high, cell)
    d = np.maximum(field(clay.p) + noise(clay.p, 6, seed) * 0.5, -0.3 - clay.p[..., 2])
    ob = clay.mesh(d, triangles, TURF, drop=lambda c: c[:, 2] < -0.25, relax=2, name="Mound")
    return soften(paint(ob, turf_paint))


def spiral_shell():
    """A whelk as a staircase: the shoulder of every whorl is a path that climbs round to the tip, the mouth is a cave."""
    tall, wide, g = 80.0, 31.0, 0.56
    blush, shell, rose, wine = rgb(255, 206, 204), rgb(252, 232, 216), rgb(255, 150, 176), rgb(214, 84, 134)
    path_color = rgb(250, 214, 206)
    path = 0.727
    #           out, down from the tip, colour, knob out, knob up
    section = [(0.60, path - 0.01, rgb(214, 140, 168), 0, 0), (0.68, path, path_color, 0, 0), (0.90, path + 0.006, path_color, 0, 0), (0.935, path - 0.002, rose, 0.0, 0.01), (0.985, path - 0.012, wine, 0.035, 0.03),
               (1.045, path + 0.004, wine, 0.075, 0.03), (1.085, path + 0.04, wine, 0.05, 0.005), (1.10, path + 0.055, rose, 0.03, 0), (1.135, 0.85, shell, 0.02, 0), (1.155, 0.93, shell, 0.012, 0), (1.155, 0.945, rose, 0.012, 0), (1.155, 1.0, rose, 0.01, 0),
               (1.152, 1.015, shell, 0.01, 0), (1.13, 1.12, blush, 0, 0), (1.05, 1.31, blush, 0, 0)]
    ribs = 10

    def outline(t):
        size, a = g**t, t * TAU
        knob = max(math.cos(a * ribs), 0) ** 1.5
        points = [((out + kr * knob) * size * wide, tall - (down - kz * knob) * size * tall) for out, down, _, kr, kz in section]
        foot, deep = points[-1]
        if t <= 1.04:  # the first round reaches the ground; near the mouth it narrows to the column of the shell
            tuck = 0.72 if deep > 6 else 0.93
            points.append((foot * (0.86 if deep > 6 else 0.98), max(deep * 0.55, -0.2)))
            points.append((foot * tuck, -0.3))
        else:
            points += [(foot * 0.97, deep - 0.4 * size), (foot * 0.94, deep - 0.8 * size)]
        return a, points

    rows, tones, t, turns = [], [], 0.0, 4.75
    while t <= turns:
        a, points = outline(t)
        rib = 0.5 - 0.5 * math.cos(a * ribs)
        rows.append([(math.cos(a) * r, math.sin(a) * r, z) for r, z in points])
        colors = [mix(c, rose, 0.26 * rib) if c in (shell, blush) else c for _, _, c, _, _ in section] + [mix(rose, blush, 0.4), wine]
        tones.append(colors)
        t += 1 / 60 if t < 1.6 else 1 / 40
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("Col")
    made = []
    for row, colors in zip(rows, tones):
        made.append([bm.verts.new(p) for p in row])
        for v, c in zip(made[-1], colors):
            v[layer] = (*c, 1)
    for a, b in zip(made, made[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    bm.normal_update()
    probe = [f for f in bm.faces if f.verts[0] in made[5][1:3]]
    if probe[0].normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    parts = [k._object("Whorls", bm, shell)]
    last = g**turns
    parts.append(place(lathe(arc([(wide * last * 1.0, -2.2), (wide * last * 1.12, 0.2), (wide * last * 0.8, 2.6), (0, 4.4)], wine, 3), 16), (0, 0, tall * (1 - path * last))))
    # mouth: the lip rolls out to the front, behind it a cave follows the first whorl
    high = tall * (1 - path) - 0.4
    arch = [(0.50, -0.02), (0.505, 0.3), (0.53, 0.62), (0.60, 0.88), (0.74, 0.99), (0.92, 1.0), (1.05, 0.9), (1.13, 0.66), (1.155, 0.36), (1.14, -0.02)]
    arch = [(p[0], p[1]) for p in k.curve([(x, z, 0) for x, z in arch], 3)]
    pearl, deep = rgb(255, 196, 200), rgb(170, 84, 138)
    rows, tones = [], []
    for angle, grow, c in ((0.10, 1.0, shell), (0.02, 1.06, shell), (-0.07, 1.2, shell), (-0.13, 1.26, blush), (-0.15, 1.2, pearl), (-0.10, 1.03, pearl), (0.0, 0.92, rose), (0.2, 0.86, wine), (0.55, 0.84, deep), (1.1, 0.8, rgb(124, 62, 124)), (1.7, 0.72, rgb(98, 52, 108)), (2.1, 0.6, rgb(84, 48, 98))):
        size = g ** (max(angle, 0) / TAU)
        row = []
        for x, z in arch:
            r = (0.83 + (x - 0.83) * grow) * wide * size
            zz = z * high * (1 + (grow - 1) * 0.62)
            row.append((math.cos(angle) * r, math.sin(angle) * r, max(zz, -0.3)))
        rows.append(row)
        tones.append(c)
    rows.append([tuple(sum(p[i] for p in rows[-1]) / len(rows[-1]) for i in range(3))])
    tones.append(tones[-1])
    parts.append(_rows("Mouth", rows, tones, close=False))
    # cockle steps climb the outer wall up to the path
    count, first, gap = 15, 0.32, 0.135
    _, end = outline((first + count * gap) / TAU)
    goal = end[2][1]
    for i in range(count):
        a, points = outline((first + i * gap) / TAU)
        z = goal * (i + 1) / count
        wall = float(np.interp(-(z - 0.6), [-q[1] for q in points[4:]], [q[0] for q in points[4:]]))
        fan = [(math.cos(math.radians(b)) * 5.0 * (1 + 0.05 * math.cos(math.radians(b) * 12)), math.sin(math.radians(b)) * 3.5 * (1 + 0.05 * math.cos(math.radians(b) * 12))) for b in np.linspace(-90, 90, 13)]
        c = (wine, rose)[i % 2]
        cockle = _rows("Step", [[(x * 0.12 - 1.5, y * 0.4, -3.4) for x, y in fan], [(x * 0.8 - 0.4, y * 0.9, -1.3) for x, y in fan], [(x, y, -0.7) for x, y in fan], [(x, y, -0.25) for x, y in fan], [(x * 0.94, y * 0.94, 0) for x, y in fan], [(-2.6, 0, 0)]], [wine, c, c, c, shell, shell], close=False)
        parts.append(place(cockle, (math.cos(a) * wall, math.sin(a) * wall, z), (0, 0, math.degrees(a))))
    spots = [(2.55, 13, 9), (2.95, 16, 12), (3.4, 13, 7), (3.85, 15, 10), (4.3, 17, 14), (4.75, 13, 8), (5.15, 12, 6)]

    def ground(p):
        d = None
        for a, wide_, high_ in spots:
            _, points = outline(min(a / TAU, 1))
            r = points[-3][0] if a < 4 else points[-1][0] + 2
            e = ball(p, (math.cos(a) * r, math.sin(a) * r, -0.3), (wide_ * 1.35, wide_ * 1.35, high_))
            d = e if d is None else smin(d, e, 4)
        return d

    parts.append(turf_mound(ground, (-42, -36, -0.3), (20, 38, 9), 0.8, 900, 3))
    ob = place(k.keep(parts), turn=(0, 0, -24))
    ob.data.transform(Matrix(((1, 0, -0.06, 0), (0, 1, 0.03, 0), (0, 0, 1, 0), (0, 0, 0, 1))))  # leans a little, the path stays level
    return dress(ob, angle=60, shade=0.72, reach=9, ground=0.1, light=0.1, mottled=0.02)


def moon(at, r, phase, front, lit, dark):
    """Moon phase as an inlay: a dark disc and a lit sickle."""
    parts = [place(badge(circle(r, 18), [(1.12, -0.3, front), (1.12, 0.3, front), (1.0, 0.36, front), (0.97, 0.12, dark), (0, 0.12, dark)]), at)]
    if phase:
        edge = [(math.sin(a) * r * 0.9, math.cos(a) * r * 0.9) for a in np.linspace(0, math.pi, 9)]
        back = [(math.sin(a) * r * 0.9 * (1 - 2 * abs(phase)), math.cos(a) * r * 0.9) for a in np.linspace(math.pi, 0, 9)[1:-1]]
        line = [(x * math.copysign(1, phase), z) for x, z in edge + back]
        parts.append(place(plate(line, 0.5, lit, 0.1, 1), (at[0], at[1] - 0.12, at[2])))
    return parts


def ring_gate():
    """The stone giant lost his ring: it stands in the turf, the way leads through it, its gem shines over the meadow."""
    pearl, pearl_dark, line, night = rgb(232, 218, 244), rgb(188, 166, 220), rgb(255, 146, 134), rgb(92, 76, 168)
    R, z0 = 27.0, 27.6
    parts = []
    # band: thin at the foot, broad and thick at the shoulders under the gem
    band = [(-1, -0.86, pearl_dark), (-0.84, -1, pearl), (-0.3, -1, pearl), (-0.24, -0.97, line), (0.24, -0.97, pearl), (0.3, -1, pearl), (0.78, -1, pearl), (1, -0.8, pearl), (1.0, -0.36, night), (0.92, -0.28, night), (0.92, 0.28, pearl), (1.0, 0.36, pearl),
            (1, 0.8, pearl), (0.78, 1, pearl), (0.3, 1, pearl), (0.24, 0.97, line), (-0.24, 0.97, pearl), (-0.3, 1, pearl), (-0.84, 1, pearl_dark), (-1, 0.86, pearl_dark)]
    n = 72
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("Col")
    rows = []
    for i in range(n):
        a = i / n * TAU
        up = (1 + math.cos(a)) / 2  # 1 at the top
        thick, deep = 2.6 + 1.9 * up ** 1.5, 5.0 + 2.6 * up ** 1.5
        row, before = [], band[-1][2]
        for out, y, c in band:
            r = R + thick * out
            v = bm.verts.new((math.sin(a) * r, y * deep, z0 + math.cos(a) * r))
            v[layer] = (*before, 1)
            r2, q = R + thick * (out), y * deep
            before = c
            row.append(v)
        rows.append(row)
    for i in range(n):
        a, b = rows[i], rows[(i + 1) % n]
        for j in range(len(band)):
            m = (j + 1) % len(band)
            bm.faces.new((a[j], a[m], b[m], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # colour belongs to the strip, so strips get their own points where it changes
    strip = [c for _, _, c in band]
    faces = list(bm.faces)
    wanted = {f: strip[idx % len(band)] for idx, f in enumerate(faces)}
    border = [e for e in bm.edges if len(e.link_faces) == 2 and wanted[e.link_faces[0]] != wanted[e.link_faces[1]]]
    bmesh.ops.split_edges(bm, edges=border)
    for f, c in wanted.items():
        for v in f.verts:
            v[layer] = (*c, 1)
    parts.append(k._object("Band", bm, pearl))
    phases = [(-150, 0.12), (-120, 0.3), (-90, 0.5), (-58, 0.75), (58, -0.75), (90, -0.5), (120, -0.3), (150, -0.12)]
    glow, unlit = rgb(214, 255, 244), rgb(92, 76, 168)
    for a, phase in phases:
        up = (1 + math.cos(math.radians(a))) / 2
        deep, size = 5.0 + 2.6 * up ** 1.5, 1.7 + 1.2 * up
        x, z = math.sin(math.radians(a)) * R, z0 + math.cos(math.radians(a)) * R
        for turn in (0, 180):
            parts += [place(p, turn=(0, 0, turn)) for p in moon((x if turn == 0 else -x, -deep, z), size, phase if turn == 0 else -phase, pearl_dark, glow, unlit)]
    # setting and gem
    gem_z = z0 + R + 11.5
    girdle = 13.0
    parts.append(place(lathe([(4.5, -9.5, pearl_dark), (7.6, -8.2, pearl), (8.4, -7.2, pearl), (8.0, -6.2, line), (8.4, -5.4, line), (8.0, -4.8, night), (0, -5.5, night)], 32), (0, 0, gem_z)))
    for a in range(30, 390, 60):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        parts.append(k.tube([(c * 6.6, s_ * 6.6, gem_z - 7.4, 1.5), (c * 11.6, s_ * 11.6, gem_z - 3.4, 1.35), (c * 13.7, s_ * 13.7, gem_z + 0.6, 1.2), (c * 11.6, s_ * 11.6, gem_z + 3.0, 0.9)], pearl, 8, 3))
    parts.append(place(gem(girdle), (0, 0, gem_z)))
    for p in parts:
        place(p, (0, 0, -1.0), (4, -5, 0))
    # turf swells up both sides of the foot; flat steps lead through
    def ground(p):
        d = smin(ball(p, (-17, 1, -0.3), (30, 24, 15)), ball(p, (18, -1, -0.3), (27, 25, 12)), 4)
        d = smin(d, ball(p, (0, 0, -0.3), (40, 36, 6.6)), 5)
        way = np.maximum(np.abs(p[..., 0] - np.sin(p[..., 1] * 0.12) * 1.5) - 5.2, 1.1 - p[..., 2])
        return smax(d, -way, 0.8)

    parts.append(turf_mound(ground, (-34, -20, -0.3), (34, 20, 9), 0.7, 1100, 5))
    for i, (y, z, w) in enumerate(((-17.5, 0.5, 9.4), (-12.8, 1.2, 8.8), (-8.0, 1.9, 9.6), (-2.8, 2.5, 9.0), (2.8, 2.5, 9.6), (8.0, 1.9, 8.8), (12.8, 1.2, 9.6), (17.5, 0.5, 9.0))):
        x = math.sin(y * 0.12) * 1.5
        outline = [(px * w * 0.56 * (1 + 0.05 * math.sin(i * 2 + t)), pz * 2.35) for t, (px, pz) in enumerate(rounded(2, 2, 0.6, 3))]
        slab = plate(outline, 1.8, BANDS[(0, 2, 4)[i % 3]], 0.28, 1)
        parts.append(place(place(slab, turn=(-90, 0, 0)), (x, y, z - 0.9), (0, 0, (-4, 3, -2, 5)[i % 4])))
    return dress(k.keep(parts), angle=46, shade=0.7, reach=9, ground=0.1, light=0.1, mottled=0.0)


def observatory():
    """A telescope far too big for its little house, on a banded rock with stairs cut all the way round."""
    high = 26.0
    cream, plum, plum_dark, line, night = rgb(244, 226, 218), rgb(150, 112, 214), rgb(98, 74, 170), rgb(255, 146, 134), rgb(70, 60, 120)
    strata = Strata(high, 6, 1, (0.07, 0.04), wave=0.02)
    rng = random.Random(12)
    sides = [((i + rng.uniform(-0.2, 0.2)) / 11 * TAU, rng.uniform(0.94, 1.03)) for i in range(11)]
    start, sweep_ = math.radians(-112), math.radians(318)

    def column(p, r):
        d = None
        for a, q in sides:
            e = p[..., 0] * math.cos(a) + p[..., 1] * math.sin(a) - r * q
            d = e if d is None else smax(d, e, 0.8)
        return d

    def field(p):
        z = p[..., 2]
        core = smax(column(p, 17.5 + 0.5 * (1 - np.clip(z / high, 0, 1)) ** 2 * 6), z - high, 0.6)
        turn = (np.arctan2(p[..., 1], p[..., 0]) - start) % TAU
        stage = np.floor(np.clip(turn / sweep_, 0, 0.9999) * 13) + 1
        lift = np.where(turn < sweep_, stage * high / 13, 0.0)
        stairs = np.maximum(column(p, 24.2), z - lift)
        d = smin(core, stairs, 0.3)
        for at, size, seed in (((-22, -12, 1), (11, 10, 9), 3), ((21, 13, 1), (12, 10, 11), 6), ((-14, 21, 0.5), (9, 8, 6), 8)):
            d = smin(d, facets(p, at, size, 12, seed, 0.4), 0.5)
        return d

    def bare(p):  # no turf on the steps, a bald ring in the middle where the house stands
        r = length(p[..., :2])
        onstairs = step(16.8, 18.0, r) * step(high - 1.0, high - 2.5, p[..., 2]) * step(26.0, 24.5, r)
        return -1.6 * onstairs

    parts = stone(field, (-30, -27, -0.3), (29, 28, 30), 0.5, 6300, strata, 0.45, 1.0, 0.24, seed=3, turf=dict(drip=2.4, lobes=5, ragged=0.22, at=0.5), turf_extra=bare, crumbs=0.02)
    # house
    top_ = high + 0.6
    wall = 10.6
    parts.append(place(lathe([(wall + 1.2, -1.5, plum_dark), (wall + 1.2, 0.8, plum_dark), (wall + 0.8, 1.2, cream), (wall, 1.3, cream), (wall - 0.4, 9.4, cream), (wall + 0.2, 9.8, line), (wall + 0.9, 10.2, line), (wall + 0.9, 10.9, plum_dark), (wall + 0.2, 11.2, plum_dark), (0, 11.2, plum_dark)], 40, name="House"), (0, 0, top_)))
    radius = lambda z: wall - 0.4 * z / 9.4
    door_line = [(x, z) for x, z in [(2.3, -3.4), (2.3, 1.2)] + [(math.cos(a) * 2.3, 1.2 + math.sin(a) * 2.3) for a in np.linspace(0.3, math.pi - 0.3, 7)] + [(-2.3, 1.2), (-2.3, -3.4)]]
    parts.append(place(badge(door_line, [(1.24, -0.3, plum), (1.24, 0.6, plum), (1.05, 0.7, plum), (1.0, 0.15, night), (0.9, 0.1, line), (0.0, 0.1, line)], (0, 4.7), radius, "Door"), (0, 0, top_)))
    parts.append(place(bead((1.3, -wall - 0.25, 3.9), 0.28, cream, 8), (0, 0, top_)))
    window = lambda: badge(circle(1.35, 16), [(1.3, -0.2, plum), (1.3, 0.35, plum), (1.05, 0.45, plum), (1.0, 0.1, rgb(255, 222, 150)), (0, 0.1, rgb(255, 240, 200))], (0, 5.8), radius, "Window")
    for turn in (-52, 52, 104, 180, 256):
        parts.append(place(window(), (0, 0, top_), (0, 0, turn)))
    for z in range(2):  # doorsteps
        parts.append(place(plate(rounded(6.4 - z, 2.4, 0.5, 3), 0.7, BANDS[0], 0.15, 1), (0, -wall - 1.7 + z * 0.9, top_ + 0.25 + z * 0.6), (-90, 0, 0)))
    # the dome stands open like two halves of a nut, the tube looks out between them
    aim, tilt = 27.0, 40.0  # the tube points to the right and a little forward
    pivot = Vector((0, 0, top_ + 15.5))
    dome_r, gap = 10.6, 5.6
    shell_line = [(math.cos(a) * dome_r, math.sin(a) * dome_r) for a in np.linspace(0, math.pi / 2, 8)] + [(math.cos(a) * (dome_r - 1.1), math.sin(a) * (dome_r - 1.1)) for a in np.linspace(math.pi / 2, 0, 6)]
    for side in (0, 180):
        rows = []
        for r, z in shell_line:
            rows.append([(math.cos(a) * r, math.sin(a) * r, z) for a in np.linspace(0, math.pi, 19)])
        half = _rows("Dome", rows, [plum] * 8 + [plum_dark] * 6, close=False)
        parts.append(place(place(half, (0, gap - 1.6, 11.0)), (0, 0, top_), (0, 0, side - aim)))
        rim = [(math.cos(a) * (dome_r - 0.5), 0, math.sin(a) * (dome_r - 0.5), 0.75) for a in np.linspace(0, math.pi, 17)]
        parts.append(place(place(k.tube(rim, cream, 6, 1), (0, gap - 1.6, 11.0)), (0, 0, top_), (0, 0, side - aim)))
        parts.append(place(place(k.tube([(4.4, 0.2, 0, 1.5), (3.0, 0, 3, 1.2), (0, 0, 5.0, 1.35)], plum_dark, 8, 2), (0, 5.9, 10.6)), (0, 0, top_), (0, 0, side - aim)))
        bolt = lathe([(2.3, 0, line), (2.3, 1.0, line), (1.9, 1.3, line), (1.3, 1.3, cream), (1.1, 1.7, cream), (0, 1.8, cream)], 18, name="Bolt")
        parts.append(place(place(bolt, (0, 0, 0), (-90, 0, 0)), (0, 0, 0)))
        place(parts[-1], (0, 5.6, 0))
        place(parts[-1], pivot, (0, 0, side - aim))
    tube_line = [(0, -19.5, night), (1.5, -19.5, night), (2.0, -19.2, line), (2.0, -17.2, line), (1.5, -17.0, cream), (1.5, -13.5, cream), (2.6, -13.0, plum_dark), (3.3, -12.6, plum_dark), (3.3, -11.4, plum), (3.3, -11.3, plum), (3.7, 1.8, plum), (4.6, 2.2, line), (4.6, 4.0, line), (4.3, 4.4, cream), (4.9, 17.0, cream), (5.9, 17.4, plum_dark), (5.9, 19.2, plum_dark), (5.6, 19.6, plum),
                 (6.2, 29.0, plum), (7.6, 30.4, line), (8.0, 31.4, line), (8.0, 33.4, line), (7.5, 34.0, night), (6.6, 34.0, night), (6.4, 31.6, GLASS[0]), (5.0, 32.6, rgb(96, 190, 240)), (2.6, 33.4, GLASS[1]), (0, 33.7, GLASS[1])]
    tube_ = lathe(tube_line, 32, name="Tube")
    glint = place(badge(circle(1, 12, 0.5), [(1, 0, GLASS[2]), (0.8, 0.12, WHITE), (0, 0.14, WHITE)]), (0, 0, 0), (-90, 0, 0), 1.9)
    finder = [lathe([(0, -7, night), (0.8, -7, line), (0.8, -5.6, cream), (1.0, 2, plum), (1.5, 2.6, plum), (1.5, 3.6, night), (1.2, 3.6, GLASS[1]), (0, 3.8, GLASS[1])], 12, name="Finder"), k.tube([(0, 0, -3.5, 0.35), (0, 3.0, -3.5, 0.35)], plum_dark, 6, 1), k.tube([(0, 0, 1, 0.35), (0, 3.0, 1, 0.35)], plum_dark, 6, 1)]
    tube_ = k.keep([tube_, place(glint, (-2.4, 2.6, 33.0), (0, 0, 35))] + [place(p, (0, -6.6, 6)) for p in finder])
    # tube axis: Z becomes "right and up"
    place(tube_, turn=(0, 0, 90))
    place(tube_, turn=(0, 90 - tilt, 0))
    parts.append(place(tube_, pivot, (0, 0, -aim)))
    # railing round the terrace
    posts = [math.radians(a) for a in range(-60, 247, 18)]
    for a in posts:
        parts.append(k.tube([(math.cos(a) * 15.6, math.sin(a) * 15.6, high, 0.36), (math.cos(a) * 15.6, math.sin(a) * 15.6, high + 4.2, 0.3)], cream, 6, 1))
    parts.append(k.tube([(math.cos(a) * 15.6, math.sin(a) * 15.6, high + 4.2, 0.42) for a in np.linspace(posts[0], posts[-1], 35)], plum, 6, 1))
    return dress(k.keep(tally(parts)), angle=46, shade=0.75, reach=8, ground=0.15, light=0.12, mottled=0.02)


def sweep(points, shape, colors, sides, steps, name="Sweep"):
    """Skin along a path; `shape(t, angle)` is the radius. Colours: function of t."""
    path = k.curve(points, steps)
    rows, tones, up = [], [], None
    for i, p in enumerate(path):
        ahead = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        if up is None:
            up = Vector((0, 0, 1)) if abs(ahead.z) < 0.9 else Vector((0, 1, 0))
        side = ahead.cross(up).normalized()
        up = side.cross(ahead).normalized()
        t = i / (len(path) - 1)
        rows.append([p + (side * math.cos(a) + up * math.sin(a)) * shape(t, a) for a in (j / sides * TAU for j in range(sides))])
        tones.append(colors(t))
    return rows, tones, side, up, ahead, path[-1]


def horn_flower(path, reach, neck, petals, sides, steps, colors, stem):
    """Stem that curls and opens into a scalloped horn; the inside runs back down the throat."""
    rows, tones, side, up, ahead, end = sweep(path, lambda t, a: stem(t), lambda t: mix(colors[0], colors[1], step(0.45, 0.95, t)), sides, steps)
    for forward, r, lobe, c in ((0.16, 0.24, 0.0, colors[1]), (0.34, 0.33, 0.02, colors[2]), (0.52, 0.47, 0.05, colors[2]), (0.66, 0.68, 0.10, colors[2]), (0.72, 0.90, 0.16, colors[2]), (0.68, 1.02, 0.19, colors[3]), (0.62, 1.04, 0.2, colors[3]), (0.66, 0.95, 0.17, colors[3]), (0.66, 0.84, 0.13, colors[4]), (0.58, 0.63, 0.07, colors[4]), (0.40, 0.40, 0.03, colors[5]), (0.18, 0.26, 0.0, colors[5]), (0.0, 0.18, 0.0, colors[6])):
        row = []
        for j in range(sides):
            a = j / sides * TAU
            wave = abs(math.cos(a * petals / 2)) ** 0.7
            q = r * reach * (1 - lobe + lobe * 1.5 * wave)
            row.append(end + ahead * (forward * reach - (1 - wave) * lobe * reach * 0.5) + (side * math.cos(a) + up * math.sin(a)) * max(q, neck))
        rows.append(row)
        tones.append(c)
    rows.append([end])
    tones.append(colors[6])
    return soften(_rows("Horn", rows, tones)), end, ahead


def bubble_flower():
    """A gramophone of a flower: the stem makes one full curl, then opens into a horn that blows bubbles over the meadow."""
    green, green_dark, light_green = rgb(64, 176, 150), rgb(34, 118, 128), rgb(150, 226, 160)
    out, rim, inside, throat, hole = rgb(255, 140, 164), rgb(255, 226, 222), rgb(255, 178, 176), rgb(226, 84, 130), rgb(120, 44, 104)
    colors = (green_dark, green, out, rim, inside, throat, hole)
    path = [(6, 3, -1), (5.4, 3, 6), (8.6, 3.4, 13), (8.4, 3.6, 20), (3, 3.2, 24.6), (-3.6, 1.8, 22), (-4.4, 0.2, 15.6), (0.4, -1.2, 12.6), (4.4, -2.0, 16.4), (2.6, -2.8, 23), (-1.2, -4.0, 27.4)]
    stem = lambda t: 2.7 - 1.0 * t + 1.6 * max(1 - t * 9, 0) + 0.4 * math.exp(-((t - 0.93) / 0.05) ** 2)
    parts = []
    horn, end, ahead = horn_flower(path, 12.6, 1.4, 7, 28, 4, colors, stem)
    parts.append(horn)
    # little sister on her own stalk
    second = [(4.6, 3.6, 2.5), (11.5, 5.0, 5.0), (16.0, 4.6, 9.4), (17.2, 2.4, 14.2)]
    horn2, _, _ = horn_flower(second, 5.8, 0.7, 5, 20, 4, colors, lambda t: 1.35 - 0.45 * t)
    parts.append(horn2)
    # film in the throat, a bubble is about to leave
    film_ = place(lathe(arc([(4.2, 0), (3.9, 2.4), (2.4, 4.4), (0, 5.2)], rgb(170, 232, 250), 3), 20, name="Bubble"))
    paint(film_, lambda p, n: blend(blend(rgb(206, 178, 255), rgb(150, 226, 250), step(0, 3, p[:, 2])), rgb(236, 252, 255), step(3.4, 5.2, p[:, 2])))
    turn = Vector((0, 0, 1)).rotation_difference(ahead).to_matrix().to_4x4()
    film_.data.transform(Matrix.Translation(end + ahead * 4.0) @ turn)
    parts.append(soften(film_))
    # broad leaves to climb on, all from one root, each at its own height
    for points, width in (([(4.5, 2, 1.5), (-3, -3, 8.2), (-11, -7, 9.6), (-18, -10, 6.6)], 10.5), ([(6, 1.5, 1.5), (9, -6, 6.0), (13, -13, 6.6), (17, -19, 3.4)], 9.5), ([(5, 4, 1.5), (0, 11, 10.5), (-5, 17, 12.4), (-10, 22, 9.8)], 10), ([(6.5, 4, 1), (13, 11, 7.4), (19, 16, 8.0), (24, 19, 5.0)], 9)):
        blade = k.leaf(points, width, green, 0.5, 0.22, 5)
        paint(blade, lambda p, n: blend(green, light_green, step(0.2, 0.9, n[:, 2]) * 0.75))
        parts.append(soften(blade))
    def ground(p):
        d = smin(ball(p, (5, 3, -0.3), (25, 22, 8)), ball(p, (-3, -4, -0.3), (17, 15, 4.6)), 3)
        return smin(d, ball(p, (13, 8, -0.3), (15, 13, 4)), 3)
    parts.append(turf_mound(ground, (-14, -14, -0.3), (22, 17, 6), 0.55, 450, 2))
    return dress(k.keep(tally(parts)), angle=60, shade=0.7, reach=6, ground=0.18, light=0.14, mottled=0.02)


def gem(r, sides=8):
    """Brilliant cut: table, star, crown, girdle, pavilion; each facet has its own tone."""
    aqua = (rgb(40, 128, 200), rgb(96, 214, 240), rgb(232, 255, 255))
    ring = lambda q, z, half: [(math.cos((i + half) / sides * TAU) * q, math.sin((i + half) / sides * TAU) * q, z) for i in range(sides)]
    levels = [ring(r * 0.56, r * 0.42, 0), ring(r * 0.82, r * 0.27, 0.5), ring(r, r * 0.04, 0), ring(r, r * 0.04, 0.5), ring(r, -r * 0.04, 0), ring(r, -r * 0.04, 0.5), ring(r * 0.6, -r * 0.44, 0.5), [(0, 0, -r * 0.8)]]
    bm = bmesh.new()
    t, m, g0, g1, h0, h1, p, tip = [[bm.verts.new(c) for c in level] for level in levels]
    bm.faces.new(t)
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((t[i], m[i], t[j]))
        bm.faces.new((t[i], m[i - 1], g0[i], m[i]))
        bm.faces.new((m[i], g0[i], g1[i]))
        bm.faces.new((m[i], g1[i], g0[j]))
        bm.faces.new((g0[i], h0[i], h1[i], g1[i]))
        bm.faces.new((g1[i], h1[i], h0[j], g0[j]))
        bm.faces.new((h0[i], p[i], h1[i]))
        bm.faces.new((h1[i], p[i], h0[j]))
        bm.faces.new((h0[i], p[i - 1], tip[0], p[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    made = bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r * 0.012, segments=1, affect="EDGES", clamp_overlap=True)
    worn = set(made["faces"])
    bm.normal_update()
    light_ = Vector((-0.45, -0.6, 0.66)).normalized()
    rng = random.Random(3)
    layer = bm.verts.layers.float_color.new("Col")
    faces = [(f, f in worn, f.normal.dot(light_) * 0.5 + 0.45 + rng.uniform(-0.2, 0.2)) for f in bm.faces]
    bmesh.ops.split_edges(bm, edges=list(bm.edges))
    for f, edge, tone in faces:
        c = mix(aqua[0], aqua[1], min(max(tone * 1.6, 0), 1))
        c = mix(c, aqua[2], min(max(tone - 0.55, 0) * 1.5, 1))
        c = mix(c, aqua[2], 0.7) if edge else c
        for v in f.verts:
            v[layer] = (*c, 1)
    return k._object("Gem", bm, aqua[1])


MODELS = {
    "boulder_small": boulder_small, "boulder_medium": boulder_medium, "boulder_large": boulder_large, "rock_slab": rock_slab,
    "rock_needle": rock_needle, "cliff_rubble": cliff_rubble, "stepping_stone": stepping_stone,
    "crystal_cluster": crystal_cluster, "crystal_giant": crystal_giant, "rocket_1": rocket_1,
    "rocket_2": rocket_2, "rocket_3": rocket_3, "landing_pad": landing_pad, "wand_1": wand_1, "wand_2": wand_2, "wand_3": wand_3,
    "spiral_shell": spiral_shell, "ring_gate": ring_gate,
    "observatory": observatory, "bubble_flower": bubble_flower,
}

if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in arguments[1:] or MODELS:
        k.reset()
        ob = MODELS[name]()
        ob.name = name
        k.export(ob, folder / f"{name}.json")
        k.render(ob, folder / name)
