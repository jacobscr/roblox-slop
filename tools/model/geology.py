"""Sandstone, slate and water for the highland (docs/STIL.md, version 2; tools/model/STILPROBE.md).
blender -b --factory-startup --python tools/model/geology.py -- OUT_DIR [names]

The terrain gives the big soft masses, these meshes are the sharp rock in front of it.
All rock follows one rule of layers (`LAYERS`), counted in studs above the model's origin and repeating every 24 studs. Pieces that
stand on the same height, or 24 studs higher, therefore continue each other's bands. Hard layers stand out, slate is eaten away.
Rock is carved as a distance field on a grid: fracture planes stay planes, ledges stay ledges, edges are worn.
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

rgb, mix = k.rgb, k.mix
TAU = math.tau

LIGHT, STONE, DARK = rgb(186, 158, 122), rgb(146, 120, 94), rgb(88, 78, 74)
EARTH, MOSS, GRASS, DRY = rgb(104, 82, 62), rgb(72, 98, 60), rgb(100, 124, 70), rgb(156, 148, 92)
WARM, DULL = mix(LIGHT, STONE, 0.5), mix(STONE, DARK, 0.28)  # neighbours of the main tones
GLOW, GLOW_DEEP = rgb(96, 240, 220), rgb(44, 150, 146)
WATER, WATER_DEEP, FOAM = rgb(146, 184, 182), rgb(84, 132, 134), rgb(240, 246, 242)

# from, colour, how far the layer is eaten back (studs), how much its blocks differ
# Three neighbouring sandstone tones in uneven heights, parted by few thin slate seams.
LAYERS = [(0.0, STONE, 0.35, 0.5), (4.9, DARK, 1.3, 0.15), (5.6, WARM, -0.1, 0.55), (12.3, LIGHT, -0.2, 0.45), (14.6, DARK, 0.85, 0.1),
          (14.95, WARM, 0.15, 0.55), (19.9, DULL, 0.8, 0.3), (21.2, DARK, 1.5, 0.15), (21.7, LIGHT, -0.35, 0.45)]
PERIOD = 24.0
BEDS = (2.2, 8.1, 10.6, 17.2, 22.9)  # thin joints inside the thick layers


# Fields: every shape is a function of an array of points ----------------------------------------------------------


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

    def mesh(self, d, triangles, drop=None, relax=0, crumbs=0.02, name="Rock"):
        """`drop(points)`: faces that nobody can see (back, underside). `crumbs`: loose bits under this share disappear."""
        d = d.copy()
        for axis in range(3):  # closed at the border of the block
            for end in (0, -1):
                index = [slice(None)] * 3
                index[axis] = end
                d[tuple(index)] = np.maximum(d[tuple(index)], 0.01)
        points, faces = _skin(d, self.low, self.cell)
        faces = _without_crumbs(faces, len(points), crumbs)
        if drop is not None:
            faces = faces[~drop(points[faces].mean(1))]
        used = np.unique(faces)
        renumber = np.zeros(len(points), np.int64)
        renumber[used] = np.arange(len(used))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points[used].tolist(), [], renumber[faces].tolist())
        mesh.validate()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        ob["color"] = STONE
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


def cut(ob, fields, tiny=0.02, only=None, keep_as=None, least=0.0):
    """New edges where a field is zero, parted there, so that two colours meet in a clean line. Points closer than `tiny` slide onto it.
    `only(face)`: which faces take part. `keep_as`: stores the side of every point under this name, patches
    with less area than `least` do not count."""
    for field in fields:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        mark = bm.verts.layers.float.new(keep_as) if keep_as else None  # first: a new layer makes all earlier points invalid
        layer = bm.verts.layers.float.new("cut")
        if keep_as:
            mark = bm.verts.layers.float[keep_as]
        bm.verts.ensure_lookup_table()
        value = field(np.array([v.co[:] for v in bm.verts], np.float32))
        for v, x in zip(bm.verts, value):
            v[layer] = 0.0 if abs(x) < tiny else float(x)
        bm.normal_update()
        chosen = {f for f in bm.faces if only(f)} if only else None
        for e in list(bm.edges):
            a, b = e.verts
            if a[layer] * b[layer] < 0 and (chosen is None or any(f in chosen for f in e.link_faces)):
                _, new = bmesh.utils.edge_split(e, a, a[layer] / (a[layer] - b[layer]))
                new[layer] = 0.0
        for f in list(bm.faces):
            on = [v for v in f.verts if v[layer] == 0.0]
            if len(f.verts) > 3 and len(on) == 2 and not any(set(e.verts) == set(on) for e in f.edges):
                bmesh.utils.face_split(f, on[0], on[1])
        line = [e for e in bm.edges if e.verts[0][layer] == 0.0 and e.verts[1][layer] == 0.0 and len(e.link_faces) == 2
                and sum(v[layer] for v in e.link_faces[0].verts) * sum(v[layer] for v in e.link_faces[1].verts) < 0]
        bmesh.ops.split_edges(bm, edges=line)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        if keep_as:
            bm.normal_update()
            inside = {f for f in bm.faces if (only is None or only(f)) and sum(v[layer] for v in f.verts) < 0}
            left = set(inside)
            while left:
                patch, todo = set(), [left.pop()]
                while todo:
                    f = todo.pop()
                    patch.add(f)
                    for e in f.edges:
                        for g in e.link_faces:
                            if g in left:
                                left.discard(g)
                                todo.append(g)
                if sum(f.calc_area() for f in patch) < least:
                    inside -= patch
            bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and (e.link_faces[0] in inside) != (e.link_faces[1] in inside)])
            for v in bm.verts:
                v[mark] = -1.0 if any(f in inside for f in v.link_faces) else 1.0
        bm.verts.layers.float.remove(layer)
        bm.to_mesh(ob.data)
        bm.free()
    return ob


def inside_of(ob, p):
    """Points on a parted line, moved a little into their own faces: tells which colour they belong to."""
    total, count = np.zeros_like(p), np.zeros(len(p))
    for f in ob.data.polygons:
        middle = p[list(f.vertices)].mean(0)
        for v in f.vertices:
            total[v] += middle
            count[v] += 1
    return p + (total / np.maximum(count, 1)[:, None] - p) * 0.08


def paint(ob, fn):
    """fn(points, normals) -> (n, 3) colours."""
    p = places(ob)
    colors = np.broadcast_to(np.asarray(fn(p, normals(ob)), np.float32), p.shape)
    k._paint(ob, [tuple(float(x) for x in c) for c in np.clip(colors, 0, 1)])
    return ob


def blend(a, b, t):
    t = np.asarray(t)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


# Layers -----------------------------------------------------------------------------------------------------------


def wavy(p):
    """Height of a point in the pile of layers. Almost level, so that turned neighbours still match."""
    return p[..., 2] + noise(p * np.array([1, 1, 0.05], np.float32), 9, 3) * 0.22


def band_edges(low, high):
    """Heights where slate begins or ends: only there the colour changes with a hard line."""
    out = []
    for turn in range(-1, 4):
        for (_, before, *_), (start, color, *_) in zip([LAYERS[-1]] + LAYERS[:-1], LAYERS):
            if (before is DARK or color is DARK) and low < turn * PERIOD + start < high:
                out.append(turn * PERIOD + start)
    return out


def cap_floor(top_):
    """Underside of the hard layer that ends at this height."""
    return max([edge for edge in band_edges(-1, 90) if edge < top_ - 1 and band_color(np.array([edge + 0.1]))[0][0] != DARK[0]], default=0)


def layer_index(z):
    return np.floor(z / PERIOD).astype(int) * len(LAYERS) + np.digitize(np.mod(z, PERIOD), [start for start, *_ in LAYERS]) - 1


def sideways(z, seed, much):
    """Every layer ends somewhere else: ragged flanks instead of straight upright seams."""
    index = layer_index(z)
    out = np.zeros(z.shape, np.float32)
    for i in np.unique(index):
        out[index == i] = random.Random(seed * 17 + int(i)).uniform(-much, much)
    return out


def bedding(z, soft=0.14):
    """How far the rock is eaten back at this height: slate undercuts the hard layer above it and slopes out below."""
    h = np.mod(z, PERIOD)
    out = np.full(z.shape, LAYERS[0][2], np.float32)
    for (_, _, before, _), (start, color, depth, _), end in zip(LAYERS, LAYERS[1:], [layer[0] for layer in LAYERS[2:]] + [PERIOD]):
        value = depth
        if color is DARK:
            value = depth * (0.45 + 0.55 * np.clip((h - start) / (end - start), 0, 1))
        out = out + (value - out) * step(start - soft, start + soft, h)
    out = out + (LAYERS[0][2] - out) * step(PERIOD - soft, PERIOD, h)
    for bed in BEDS:
        out = out + 0.2 * np.exp(-(((h - bed) / 0.26) ** 2))
    return out


def joints(u, z, seed, spacing=(3.5, 9.0), span=60, strength=1.0, groove=0.4, calm_from=None):
    """Upright cracks part each layer into blocks that stand a little further out or in and face slightly apart."""
    rng = random.Random(seed)
    lines, at = [], -span
    while at < span:
        at += rng.uniform(*spacing)
        lines.append(at)
    u = u + z * 0.05
    layer = layer_index(z)
    out = np.zeros(u.shape, np.float32)
    for index in np.unique(layer):
        mask = layer == index
        here = random.Random(seed * 131 + int(index))
        uneven = LAYERS[int(index) % len(LAYERS)][3] * strength
        mine = [line + here.uniform(-0.25, 0.25) for line in lines if here.random() < 0.68]
        x = u[mask]
        cell = np.digitize(x, mine)
        shift = np.array([here.uniform(-1, 1) * uneven for _ in range(len(mine) + 1)], np.float32)
        slope = np.array([here.uniform(-0.11, 0.11) for _ in range(len(mine) + 1)], np.float32)
        middle = np.array([mine[0]] + [(a + b) / 2 for a, b in zip(mine, mine[1:])] + [mine[-1]], np.float32)
        value = shift[cell] + slope[cell] * np.clip(x - middle[cell], -4, 4)
        for line in mine:
            if here.random() < 0.5:
                value = value + groove * np.exp(-(((x - line) / 0.3) ** 2))
        out[mask] = value
    if calm_from is not None:  # the top surface stays level
        out = out * step(calm_from, calm_from - 0.9, z)
    return out


def hew(p, planes, worn=0.3):
    """Convex block from planes ((normal), (point))."""
    d = None
    for normal, point in planes:
        n = np.array(normal, np.float32)
        n = n / math.sqrt(float(n @ n))
        e = (p - np.array(point, np.float32)) @ n
        d = e if d is None else smax(d, e, worn)
    return d


def buttress(p, x, front, half, yaw, top, seed, lean=0.05, worn=0.35):
    """One upright mass of a cliff: a broken front with chamfered flanks. It ends on a bedding plane."""
    rng = random.Random(seed)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    out = lambda a: (math.sin(math.radians(yaw + a)), -math.cos(math.radians(yaw + a)), lean)
    middle = (x, front, 0)
    left, right = (x - c * half, front - s * half, 0), (x + c * half, front + s * half, 0)
    planes = [(out(0), middle), (out(-rng.uniform(38, 55)), (left[0] + rng.uniform(0.6, 2.2), left[1], 0)), (out(rng.uniform(38, 55)), (right[0] - rng.uniform(0.6, 2.2), right[1], 0)),
              (out(-rng.uniform(80, 98)), left), (out(rng.uniform(80, 98)), right), ((rng.uniform(-0.03, 0.03), 0.03, 1), (x, front, top))]
    return hew(p, planes, worn)


# Finish -----------------------------------------------------------------------------------------------------------


def band_color(z):
    h = np.mod(z, PERIOD)
    return np.array([layer[1] for layer in LAYERS])[np.digitize(h, [layer[0] for layer in LAYERS]) - 1]


def edges_of(ob):
    """Per point: above 0 on worn outer edges, below 0 in cracks."""
    out = np.zeros(len(ob.data.vertices))
    count = np.zeros(len(ob.data.vertices))
    for e in ob.data.edges:
        a, b = (ob.data.vertices[i] for i in e.vertices)
        way = b.co - a.co
        if way.length > 1e-6:
            way.normalize()
            out[a.index] -= a.normal.dot(way)
            out[b.index] += b.normal.dot(way)
            count[a.index] += 1
            count[b.index] += 1
    return out / np.maximum(count, 1)


def refine(ob, only, longest):
    """More points on the chosen faces, so that a ragged line has something to hold on to."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for _ in range(3):
        bm.normal_update()
        long = [e for e in bm.edges if e.calc_length() > longest and any(only(f) for f in e.link_faces)]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def growth(seed):
    """Below 0: here turf and moss hold on, if the face looks up. Patches, and not on every ledge."""
    return lambda p: 0.10 - noise(p * np.array([1, 1, 0.5], np.float32), 2.6, seed + 7) * 0.7 - noise(p * np.array([0.5, 0.5, 1.6], np.float32), 7, seed + 3)


def weathered(ob, color, pile, seed=0, green=True, tone=0.06, wear=0.2):
    """Planned values: layer colour, stains running down below the seams, light worn edges, dark cracks, turf on some ledges."""
    edge = edges_of(ob)
    seams = np.array([e for e in band_edges(-30, 90)] + [turn * PERIOD + 19.9 for turn in range(-1, 4)])
    seams.sort()

    def fn(p, n):
        q = inside_of(ob, p)
        z = pile(q)
        c = np.asarray(color(q), np.float32)
        c = c * (1 + noise(p * np.array([1, 1, 1.8], np.float32), 5, seed)[:, None] * tone)
        below = seams[np.clip(np.searchsorted(seams, z + 0.05), 0, len(seams) - 1)] - z  # studs under the next seam
        run = np.clip(noise(p * np.array([1, 1, 0.12], np.float32), 1.9, seed + 11) * 1.8 + 0.1, 0, 1)
        upright = step(0.55, 0.25, np.abs(n[:, 2]))
        c = blend(c, c * np.array((0.66, 0.64, 0.66)), run * np.exp(-below / 3.8) * upright)
        above = z - seams[np.clip(np.searchsorted(seams, z + 0.05) - 1, 0, len(seams) - 1)]
        c = blend(c, np.minimum(c * 1.18 + 0.02, 1), np.clip(edge * 2.2, 0, 1) * wear * 2 * step(-0.1, 0.4, above))
        c = blend(c, c * 0.62, np.clip(-edge * 2.4, 0, 1) * 0.7)
        flat = step(0.7, 0.92, n[:, 2])
        c = blend(c, np.minimum(c * 1.08, 1), flat * 0.5)
        if green:
            here = (np.array([x.value for x in ob.data.attributes["turf"].data]) < 0)
            sort = np.clip(noise(p, 3.5, seed + 2) * 0.9 + 0.5, 0, 1)
            turf = blend(blend(np.array(MOSS), np.array(GRASS), sort), np.array(DRY), np.clip(noise(p, 2.4, seed + 5) * 1.2 - 0.35, 0, 0.6))
            c = np.where(here[:, None], turf, c)
        return c

    return paint(ob, fn)


def calm(ob):
    """Takes back points that the reduction threw over their neighbours: no spikes, no folded triangles."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for _ in range(6):
        bm.normal_update()
        bad = []
        for v in bm.verts:
            if v.is_boundary or len(v.link_faces) < 3:
                continue
            total = Vector()
            for f in v.link_faces:
                total += f.normal * f.calc_area()
            if total.length < 1e-9 or min(f.normal.dot(total.normalized()) for f in v.link_faces) < 0.0:
                bad.append((v, sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)))
        if not bad:
            break
        for v, co in bad:
            v.co = v.co.lerp(co, 0.8)
    bmesh.ops.dissolve_degenerate(bm, dist=0.02, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def crisp(ob, angle=34):
    """Big faces rule the normals: planes look flat, only the worn edges turn."""
    mesh = ob.data
    hard = math.cos(math.radians(angle))
    spots = {}  # points parted by a colour line still shade as one
    here = [spots.setdefault((round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3)), []) for v in mesh.vertices]
    for f in mesh.polygons:
        for v in f.vertices:
            here[v].append((f.normal.copy(), f.area))
    out = []
    for f in mesh.polygons:
        n = f.normal
        for v in f.vertices:
            total = Vector()
            for other, area in here[v]:
                if other.dot(n) > hard:
                    total += other * area
            out.append(total.normalized() if total.length > 1e-9 else n.copy())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.normals_split_custom_set(out)
    return ob


def dress(ob, angle=34, **values):
    settings = dict(shade=0.6, shade_color=(0.45, 0.42, 0.5), light=0.05, ground=0.12, mottled=0.0)
    settings.update(values)
    return crisp(k.finish(ob, **settings), angle)


def carve(field, low, high, cell, triangles, drop=None, seed=0, green=True, pile=wavy, tint=None, relax=1, loose=(), name="Rock", **light):
    """Field to finished rock. `pile(p)`: height of a point in the pile of layers. `tint(p, colours)` changes them at the end. The
    colour lines cost triangles too, so the reduction is repeated until the sum fits. `loose()`: more stones that belong to the mesh."""
    clay = Clay(low, high, cell)
    d = field(clay.p)
    aim = triangles * 0.7
    heights = pile(clay.p)[np.abs(d) < cell * 2]
    edges = band_edges(float(heights.min()) + 0.25, float(heights.max()) - 0.25)
    for attempt in range(4):
        ob = calm(clay.mesh(d, int(aim), drop, relax, name=name))
        cut(ob, [lambda p, e=e: pile(p) - e for e in edges])
        if green:
            up = lambda f: f.normal.z > 0.76
            wide = max((high[0] - low[0]) / 14, 0.8)
            refine(ob, up, wide)
            cut(ob, [growth(seed)], only=up, keep_as="turf", least=wide**2 * 3)
        have = len(ob.data.polygons)
        if have <= triangles * 1.02 or attempt == 3:
            break
        aim *= triangles / have * 0.98
        bpy.data.objects.remove(ob)
    base = lambda p: band_color(pile(p))
    weathered(ob, (lambda p: tint(p, base(p))) if tint else base, pile, seed, green)
    if loose:
        ob = k.keep([ob] + loose())
    return dress(ob, **light)


def debris(stones, seed):
    """Fallen stones at the foot: ((at), (size), (turn))."""
    return lambda: [piece(at, size, seed * 9 + i, turn, None, 0.05, None, 6) for i, (at, size, turn) in enumerate(stones)]


# Cliffs -----------------------------------------------------------------------------------------------------------

BACK, SUNK = 4.0, -1.5  # facings end open here: this side stands in the terrain
unseen = lambda c: (c[:, 1] > BACK - 0.4) | (c[:, 2] < SUNK + 0.2)


def chip(p, at, normal, size, turn=0):
    """A piece that broke off: what is taken away behind a slanted plane. The fresh face runs flat through all layers."""
    n = Vector(normal).normalized()
    side = n.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(n)
    a = math.radians(turn)
    side, up = side * math.cos(a) + up * math.sin(a), up * math.cos(a) - side * math.sin(a)
    q = p - np.array(at, np.float32)
    return smax(-(q @ np.array(n, np.float32)), smax(np.abs(q @ np.array(side, np.float32)) - size[0] / 2, np.abs(q @ np.array(up, np.float32)) - size[1] / 2, 0.2), 0.15)


# Broken sandstone in calm planned tones: tops, sides, cracks
TOP, SIDE, GAP = rgb(190, 165, 125), rgb(150, 125, 95), rgb(85, 70, 60)
TURF, WET = rgb(112, 112, 74), rgb(88, 76, 62)


class Strata:
    """Tilted layers of very different thickness. `faults` (x, lean, shift) move the pile up or down from there on, so that no course
    runs through. `layers`: (thickness, eaten back, dark seam or not), from `start` upwards."""

    def __init__(self, start, layers, dip, seed, faults=(), bite=1.0, least=0.12):
        self.dip, self.seed, self.faults, self.bite, self.least = dip, seed, faults, bite, least
        self.starts = np.cumsum([start] + [t for t, *_ in layers[:-1]])
        self.depth = np.array([d for _, d, _ in layers], np.float32)
        self.dark = np.array([bool(x) for *_, x in layers])
        self.tone = np.array([1 + random.Random(seed * 7 + i).uniform(-0.07, 0.06) for i in range(len(layers))])

    def height(self, p):
        h = p[..., 2] - math.tan(math.radians(self.dip[0])) * p[..., 0] - math.tan(math.radians(self.dip[1])) * p[..., 1]
        h = h + noise(p * np.array([1, 1, 0.05], np.float32), 12, self.seed) * 0.35
        for x, lean, shift in self.faults:
            h = h + shift * (p[..., 0] - x - lean * p[..., 2] > 0)
        return h

    def index(self, h):
        return np.clip(np.searchsorted(self.starts, h, side="right") - 1, 0, len(self.starts) - 1)

    def strength(self, p):
        """Ledges come and go: here deep, there the wall is whole."""
        return np.clip(0.6 + noise(p, 10, self.seed + 4) * 1.3, self.least, 1.15)

    def eaten(self, p, h, soft=0.16):
        at, depth = [], []
        for start, before, now in zip(self.starts[1:], self.depth, self.depth[1:]):
            at += [start - soft, start + soft]
            depth += [before, now]
        return np.interp(h, at, depth).astype(np.float32) * self.strength(p) * self.bite

    def blocks(self, u, h, spacing=(3.5, 9.0), uneven=1.0):
        """Joints cut through two or three layers together; the blocks between them stand out or in and face a little apart."""
        rng = random.Random(self.seed + 50)
        lines, at = [], -60
        while at < 60:
            at += rng.uniform(*spacing)
            lines.append(at)
        index, out = self.index(h), np.zeros(h.shape, np.float32)
        for i in np.unique(index):
            mask, group = index == i, (int(i) + self.seed) // 3
            here, own = random.Random(self.seed * 131 + group), random.Random(self.seed * 77 + int(i))
            mine = [line + here.uniform(-0.4, 0.4) for line in lines if here.random() < 0.72] or [0]
            x = u[mask]
            cell = np.digitize(x, mine)
            shift = np.array([here.uniform(-0.9, 0.9) + own.uniform(-0.25, 0.25) for _ in range(len(mine) + 1)], np.float32) * uneven
            slope = np.array([here.uniform(-0.14, 0.14) for _ in range(len(mine) + 1)], np.float32) * uneven
            middle = np.array([mine[0]] + [(a + b) / 2 for a, b in zip(mine, mine[1:])] + [mine[-1]], np.float32)
            out[mask] = shift[cell] + slope[cell] * np.clip(x - middle[cell], -4, 4)
        return out


def fissure(d, p, x, lean, low, high, wide, deep):
    """Upright wedge through all layers between two heights: widest at the surface, closed `deep` studs inside."""
    along = np.minimum(p[..., 2] - low, high - p[..., 2])
    u = p[..., 0] - x - lean * p[..., 2] - 0.35 * np.sin(p[..., 2] * 0.55 + x)
    return np.maximum(d, np.minimum(wide * (1 + np.minimum(d, 0) / deep) - np.abs(u), along * 0.5))


def missing(d, p, h, at, size, yaw=0, worn=0.25):
    """A block fell out: floor and roof follow the layers (`at[2]` counts in the pile)."""
    q = np.stack([p[..., 0], p[..., 1], h], -1)
    return smax(d, -box(q, at, size, spin(0, 0, yaw), worn), 0.15)


def outline(x, z, points):
    """Signed distance to a closed outline in the picture plane."""
    best, inside = np.full(x.shape, 1e9, np.float32), np.zeros(x.shape, bool)
    for (ax, az), (bx, bz) in zip(points, points[1:] + points[:1]):
        ex, ez = bx - ax, bz - az
        t = np.clip(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * ex, z - az - t * ez))
        if az != bz:
            inside ^= ((az > z) != (bz > z)) & (x < ex * (z - az) / ez + ax)
    return np.where(inside, -best, best).astype(np.float32)


def quarry(field, strata, low, high, cell, triangles, drop, seed, turf=None, loose=(), relax=1, grain=None, cover=None, tone=1.0, **light):
    """Like `carve`, for tilted layers and with planned tones: every plane keeps its own value up to its edge."""
    clay = Clay(low, high, cell)
    d = field(clay.p)
    heights = strata.height(clay.p)[np.abs(d) < cell * 2]
    edges = [float(strata.starts[i + o]) for i in np.flatnonzero(strata.dark) for o in (0, 1) if i + o < len(strata.starts)]
    edges = [e for e in edges if heights.min() + 0.25 < e < heights.max() - 0.25]
    up = lambda f: f.normal.z > 0.7
    aim = triangles * 0.8
    for attempt in range(4):
        ob = calm(clay.mesh(d, int(aim), drop, relax, 0.05, "Rock"))
        cut(ob, [lambda p, e=e: strata.height(p) - e for e in edges])
        if turf:
            wide = grain or max((high[0] - low[0]) / 14, 0.8)
            refine(ob, up, wide)
            grow = turf
            if cover:  # share of the upper faces that is overgrown
                p = places(ob)
                flat = [(float(turf(p[list(f.vertices)].mean(0)[None])[0]), f.area) for f in ob.data.polygons if f.normal.z > 0.7]
                flat.sort()
                total, line = 0, 0.0
                for value, area in flat:
                    total += area
                    line = value
                    if total > cover * sum(a for _, a in flat):
                        break
                grow = lambda p, line=line: turf(p) - line
            cut(ob, [grow], only=up, keep_as="turf", least=wide**2 * (0.7 if cover else 2))
        have = len(ob.data.polygons)
        if have <= triangles * 1.02 or attempt == 3:
            break
        aim = max(aim * triangles / have * 0.98, triangles * 0.45)  # fewer would only leave splinters
        bpy.data.objects.remove(ob)
    edge = ob.data.attributes.new("edge", "FLOAT", "POINT")
    edge.data.foreach_set("value", np.asarray(edges_of(ob), np.float32))
    bm = bmesh.new()  # parted at hard corners, so that top and side do not run into each other
    bm.from_mesh(ob.data)
    bm.normal_update()
    hard = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(38)]
    bmesh.ops.split_edges(bm, edges=hard)
    bm.to_mesh(ob.data)
    bm.free()
    corner = np.array([x.value for x in ob.data.attributes["edge"].data], np.float32)
    grown = np.array([x.value for x in ob.data.attributes["turf"].data]) < 0 if turf else None

    def fn(p, n):
        q = inside_of(ob, p)
        i = strata.index(strata.height(q))
        side = np.array(SIDE) * strata.tone[i][:, None]
        c = blend(side, side * 0.8, step(-0.2, -0.7, n[:, 2]))
        c = blend(c, np.array(TOP), step(0.35, 0.75, n[:, 2]))
        c = np.where(strata.dark[i][:, None] & (n[:, 2] < 0.6)[:, None], blend(c, np.array(GAP), np.clip(strata.strength(q) * 1.6, 0, 1)), c)
        c = blend(c, np.array(TOP), np.clip(corner * 2, 0, 1) * 0.35 * (n[:, 2] > -0.2))
        c = blend(c, np.array(GAP), np.clip(-corner * 2.2, 0, 1) * 0.75)
        if turf:
            c = np.where(grown[:, None], np.array(TURF) * (1 + 0.14 * noise(p, 2.5, seed)[:, None]), c)
        return c * tone

    paint(ob, fn)
    if loose:
        ob = k.keep([ob] + loose())
    return dress(ob, **{"shade": 0.5, **light})


def tumbled(stones, seed):
    """Fallen blocks in the same tones."""
    rng = random.Random(seed)
    return lambda: [piece(at, size, seed * 9 + i, turn, mix(SIDE, TOP, rng.uniform(0.0, 0.5)), 0.05, None, 6) for i, (at, size, turn) in enumerate(stones)]


def facing(masses, strata, fallen, triangles, low, high, seed, cracks=(), gone=(), gap=None, cell=0.26, chips=(), uneven=0.9, **more):
    def field(p):
        h = strata.height(p)
        d = None
        for index, (x, front, half, yaw, top_) in enumerate(masses):
            rng = random.Random(seed * 10 + index)
            e = buttress(p, x, front, half, yaw, 99, seed * 10 + index, 0.04, 0.2)
            # its top follows the layers and has lost its corners
            e = smax(e, hew(p, [((-math.tan(math.radians(strata.dip[0])) + rng.uniform(-0.05, 0.05), 0.05, 1), (x, front, top_)),
                                ((rng.choice((-1, 1)) * 0.8, -0.35, rng.uniform(0.7, 1.1)), (x + 0, front, top_ + half * rng.uniform(0.30, 0.5)))], 0.15), 0.15)
            d = e if d is None else np.minimum(d, e)
        back = np.maximum(d + 0.7, 0.4 + 0.3 * np.sin(p[..., 2] * 0.5) - p[..., 1])  # whole rock behind: no crack is open to the sky
        d = d + strata.eaten(p, h) + strata.blocks(p[..., 0] + p[..., 1] * 0.35, h, uneven=uneven)
        for values in gone:
            d = missing(d, p, h, *values)
        for values in cracks:
            d = fissure(d, p, *values)
        if gap:
            d = np.maximum(d, -gap(p))
        d = np.minimum(d, back)
        for values in chips:
            d = smax(d, -chip(p, *values), 0.15)
        return np.maximum(np.maximum(d, p[..., 1] - BACK), SUNK - p[..., 2])

    return quarry(field, strata, low, high, cell, triangles, unseen, seed, None if more else growth(seed), tumbled(fallen, seed) if fallen else (), reach=5, **more)


def cliff_wide():
    """30 x 25: a high left shoulder, from there the top breaks down to the right in uneven steps."""
    strata = Strata(-9, [(6, 0, 0), (4.6, 0.2, 0), (0.8, 1.6, 1), (8.6, -0.3, 0), (1.5, 0.8, 0), (2.6, -0.4, 0), (0.7, 1.4, 1), (6.4, 0.3, 0), (1.8, -0.5, 0), (9, 0.2, 0), (9, 0, 0)], (-6, 3), 4, [(-8.4, 0.05, 2.6), (1.0, -0.06, -3.2), (8.4, 0.08, 2.2)])
    masses = [(-5.2, -5.2, 4.6, -12, 25), (2.8, -3.0, 4.6, 7, 20.5), (9.4, -4.4, 3.4, 22, 16.4), (-12.0, -2.4, 3.2, -27, 14.2), (13.8, -1.0, 2.4, 36, 8.6), (-0.4, -6.6, 2.6, 4, 7.4)]
    cracks = [(-8.6, 0.05, 1, 12.5, 0.7, 4), (1.0, -0.06, 4, 16, 0.9, 5), (6.6, 0.03, -2, 12, 0.6, 3.5), (-3.4, 0.04, 10, 26, 0.5, 2.5)]
    gone = [((4.0, -3.6, 13.2), (4.6, 5.0, 4.4), 8), ((-15.4, -3.6, 9.5), (5.0, 6.0, 4.6), -20)]
    fallen = [((-9.5, -7.4, 0.7), (5.4, 4.0, 3.8), (12, 20, 30)), ((-6.2, -8.8, 0.2), (2.6, 2.2, 1.9), (0, 15, 70)), ((9.6, -7.0, 0.3), (3.2, 2.6, 2.4), (24, 0, 10))]
    return facing(masses, strata, fallen, 2700, (-17, -11, SUNK), (17.5, BACK, 28), 4, cracks, gone, chips=[((8.6, -6, 13.5), (0.4, -0.75, 0.5), (12, 9), 10)])


def cliff_tall():
    """40 x 36 with the deep crack: a slab has moved away from the wall, one can squeeze in. Rock closes the crack at the back."""
    strata = Strata(-10, [(8, 0, 0), (2.0, 1.0, 0), (6.4, 0.1, 0), (0.8, 1.7, 1), (3.0, -0.4, 0), (11.5, 0.2, 0), (1.6, 1.3, 0), (3.2, -0.5, 0), (0.8, 1.5, 1), (7.4, 0.2, 0), (2.4, -0.3, 0), (10, 0.3, 0), (9, 0, 0)], (7, 2), 7, [(-14.4, 0.04, -2.4), (-2.6, 0.0, 4.2), (8.4, 0.07, -3.0)])
    masses = [(-9.6, -4.8, 5.6, -8, 31), (-16.4, -3.0, 3.6, -25, 23.5), (4.4, -6.2, 5.4, 6, 35.6), (11.8, -4.4, 4.0, 17, 28.5), (17.0, -1.8, 3.2, 32, 17.5), (-20.0, -1.2, 2.4, -36, 10.5), (9.2, -8.0, 3.2, 12, 11.8), (-12.8, -6.6, 3.0, -14, 7.6), (-2.4, 0.4, 5.0, 0, 29)]
    cracks = [(-13.4, 0.04, 2, 19, 0.9, 5), (8.4, 0.07, 9, 34, 1.0, 5), (2.2, -0.04, -2, 17, 0.7, 4), (-7.6, 0.03, 14, 33, 0.6, 3)]
    gone = [((13.4, -5.0, 19.0), (6.0, 5.5, 6.0), 15), ((-10.4, -6.4, 19.0), (5.0, 4.6, 4.2), -8), ((3.6, -7.6, 26.5), (5.0, 4.4, 3.6), 8)]
    fallen = [((-3.4, -9.8, 0.8), (5.8, 4.6, 4.6), (18, -14, 20)), ((0.6, -11.6, 0.1), (3, 2.6, 2.2), (0, 20, 50)), ((15.0, -8.0, 0.6), (4.6, 3.8, 3.4), (-14, 12, 0)), ((-17, -7.6, 0.2), (3, 2.4, 2.2), (10, 0, 40))]
    line_z, line_x = [-2, 6, 13, 20, 28, 36], [-2.9, -2.2, -3.4, -2.3, -3.1, -1.9]

    def gap(p):  # below 0 inside, narrows to nothing at y = 1.6
        middle = np.interp(p[..., 2], line_z, line_x)
        wide = np.interp(p[..., 2], [0, 34], [1.4, 2.6]) * np.interp(p[..., 1], [-8, -1, 1.6, 4], [1.0, 0.6, 0.0, -1.0])
        return np.abs(p[..., 0] - middle + (p[..., 1] + 6) * 0.12) - wide

    return facing(masses, strata, fallen, 3500, (-23, -13.5, SUNK), (21.5, BACK, 39), 7, cracks, gone, gap, 0.29, [((-17, -4.4, 20), (-0.62, -0.62, 0.48), (12, 12), 10)])


def cliff_narrow():
    """18 x 41: a leaning pillar with lower companions, parted by one long crack."""
    strata = Strata(-8, [(7, 0, 0), (9.0, 0.1, 0), (0.8, 1.3, 1), (2.6, -0.3, 0), (1.6, 0.7, 0), (12.5, 0.1, 0), (3.0, -0.4, 0), (0.7, 1.2, 1), (6.0, 0.2, 0), (2.0, -0.3, 0), (9, 0.2, 0), (9, 0, 0)], (-8, 2), 12, [(1.8, 0.05, 3.6), (-4.4, 0.03, -2.6)], 0.8)
    masses = [(-1.4, -5.2, 4.2, -7, 41), (4.2, -4.0, 3.2, 17, 33.5), (-6.2, -2.4, 2.8, -24, 26), (7.4, -1.4, 2.2, 34, 17), (-3.0, -7.0, 2.6, -11, 11), (3.6, -6.4, 2.2, 15, 5.6)]
    cracks = [(1.4, 0.05, 4, 36, 0.8, 4.5), (-4.6, 0.03, -2, 24, 0.7, 4), (-1.8, -0.03, 22, 36, 0.5, 2.5)]
    gone = [((-3.2, -6.4, 18.5), (4.0, 4.0, 5.0), -8), ((5.0, -4.6, 24.5), (4.0, 4.0, 4.0), 16)]
    fallen = [((5.8, -7.8, 0.5), (4.2, 3.6, 3.4), (10, 22, 15)), ((-6.6, -8.0, 0.2), (3.2, 2.6, 2.3), (0, -18, 60))]
    return facing(masses, strata, fallen, 2600, (-11.5, -11, SUNK), (11.5, BACK, 44), 12, cracks, gone, None, 0.25, [((-4.6, -5.6, 35), (-0.7, -0.5, 0.5), (9, 12), 0)], 0.75)


def crag(strata, blocks, size, cell, triangles, seed, fallen=(), cracks=(), uneven=0.2, cover=0.28):
    """Broken blocks that stand in the ground: walls widen all the way down to 2.4 below the origin, tops are convex.
    blocks: x, y, half width, half depth, yaw, top, tilt of the top to the right and to the back (degrees), slope of the walls."""
    floor = -2.4

    def field(p):
        h, d = strata.height(p), None
        for index, (x, y, half, deep, yaw, top_, right, back, wall) in enumerate(blocks):
            rng = random.Random(seed * 31 + index)
            sides = []
            for a, r in ((0, deep), (90, half), (180, deep), (270, half), (rng.uniform(35, 55), (half + deep) * 0.62), (rng.uniform(125, 145), (half + deep) * 0.66), (rng.uniform(215, 235), (half + deep) * 0.6), (rng.uniform(305, 325), (half + deep) * 0.64)):
                b = math.radians(yaw + a - 90 + rng.uniform(-8, 8))
                n = (math.cos(b), math.sin(b))
                sides.append(((*n, wall * rng.uniform(0.6, 1.5)), (x + n[0] * r, y + n[1] * r, top_ * 0.5)))
            e = hew(p, sides, 0.12)
            e = e + strata.eaten(p, h, 0.1) * step(0.2, 1.2, p[..., 2]) + strata.blocks(p[..., 0] + p[..., 1] * 0.4, h, (2.5, 6), uneven)
            for a in cracks:
                e = fissure(e, p, *a)
            tr, tb = math.tan(math.radians(right)), math.tan(math.radians(back))  # one bedding plane, broken off towards two sides
            lid = hew(p, [((tr, tb, 1), (x, y, top_)), ((tr + 0.55, tb - 0.25, 1), (x + half * 0.35, y, top_ - tr * half * 0.35)), ((tr - 0.35, tb - 0.6, 1), (x, y - deep * 0.35, top_ + tb * deep * 0.35)),
                          ((tr - 0.5, tb + 0.4, 1), (x - half * 0.4, y + deep * 0.3, top_ + tr * half * 0.4 - tb * deep * 0.3))], 0.12)
            e = smax(e, lid, 0.12)
            d = e if d is None else np.minimum(d, e)
        return np.maximum(d, floor - p[..., 2])

    turf = lambda p: -noise(p, max(size[0] / 6, 0.9), seed + 3) - 0.6 * noise(p, max(size[0] / 14, 0.5), seed + 8) - 0.05 * p[..., 1]
    return quarry(field, strata, (-size[0], -size[1], floor), (size[0], size[1], size[2]), cell, triangles, lambda c: c[:, 2] < floor + 0.25, seed, turf, tumbled(fallen, seed) if fallen else (), grain=size[0] / 5, cover=cover, reach=size[2] * 0.4)


def outcrop_a():
    """14 wide, 6 high: tilted slabs side by side, the left one stands highest; behind they dip into the slope."""
    strata = Strata(-6, [(6.4, 0, 0), (2.6, 0.15, 0), (0.5, 0.55, 0), (1.9, -0.05, 0), (0.45, 0.5, 0), (3, 0, 0), (9, 0, 0)], (-9, -14), 3, (), 0.6, 0.6)
    blocks = [(-3.6, 0.8, 2.7, 3.6, -8, 5.6, 9, 20, 0.14), (0.9, 0.6, 2.6, 3.4, 5, 4.1, 9, 19, 0.16), (4.6, 0.0, 2.1, 2.8, 14, 2.5, 10, 17, 0.2)]
    stones = [((2.4, -4.4, 0.3), (2.0, 1.6, 1.4), (10, 16, 20)), ((4.2, -4.9, 0.1), (1.0, 0.9, 0.7), (0, 0, 60))]
    return crag(strata, blocks, (9.4, 7.5, 7.8), 0.16, 690, 3, stones, [(-1.3, 0.05, -2, 6, 0.3, 1.8)])


def outcrop_b():
    """8 wide, 3.5 high: two slabs, the right one higher."""
    strata = Strata(-4, [(5.4, 0, 0), (0.4, 0.4, 0), (4.0, 0, 0), (9, 0, 0)], (6, -8), 8, (), 0.6, 0.8)
    blocks = [(1.5, 0.3, 2.0, 2.6, 8, 3.4, -8, 19, 0.16), (-2.1, 0.5, 1.7, 2.2, -10, 2.0, -8, 17, 0.2)]
    stones = [((-0.8, -3.0, 0.15), (1.3, 1.0, 0.9), (0, 14, 20))]
    return crag(strata, blocks, (6, 5.2, 5), 0.11, 560, 8, stones, uneven=0.12)


def cliff_back():
    """40 x 34, plain dark wall for the gaps between the facings: a few layers and long cracks, little relief."""
    strata = Strata(-10, [(9, 0, 0), (7.4, 0.3, 0), (0.9, 1.3, 1), (11.5, -0.1, 0), (1.6, 0.9, 0), (8.2, 0.2, 0), (0.8, 1.2, 1), (12, 0, 0), (9, 0, 0)], (5, 2), 31, [(-5, 0.05, 2.8), (9, -0.04, -2.2)])
    masses = [(-11.5, -1.6, 8.4, -4, 31), (3.5, -2.4, 7.4, 3, 34), (14.4, -1.4, 5.6, 7, 28.5), (-2.0, 0.0, 12, 0, 29)]
    cracks = [(-5, 0.05, -2, 30, 0.9, 3.5), (9, -0.04, 2, 33, 0.9, 3.5), (-14, 0.03, 8, 32, 0.6, 2.5), (2.5, 0.02, -2, 17, 0.6, 2.5)]
    return facing(masses, strata, (), 1150, (-22, -5.5, SUNK), (22, BACK, 37), 31, cracks, cell=0.42, uneven=0.8, tone=0.6)


# Free standing rock ------------------------------------------------------------------------------------------------


def rock_arch():
    """A natural arch, opening about 30 wide and 24 high. The heavy left leg carries a high shoulder, the span thins out towards the
    slim right leg. The top is a rough path, 6 studs wide at its narrowest."""
    strata = Strata(-14, [(9, 0, 0), (2.0, 0.35, 0), (11.0, 0, 0), (0.9, 0.8, 1), (2.2, -0.3, 0), (1.3, 0.45, 0), (5.2, 0, 0), (1.6, -0.3, 0), (0.8, 0.7, 1), (3.6, 0.1, 0), (1.2, 0.4, 0), (15, 0, 0), (9, 0, 0)], (-8, 3), 21, [(-20.5, 0.10, 1.6)], 0.95, 0.55)
    over = [(-41, -4.5), (-36.5, 2.5), (-32, 7), (-30.6, 14), (-27.4, 18.5), (-26.6, 27), (-23, 33), (-18.5, 37.2), (-12.6, 36.4), (-10.6, 33.2), (-5.5, 32.2), (-1.5, 30.2), (4.5, 29.6), (8, 30.8), (13, 29.4), (15, 27.6), (19.5, 27.2), (22.4, 22.5), (23.6, 16), (26.4, 10), (31, 5.4), (35.5, 1), (39, -4.5)]
    under = [(7.5, -4.5), (11.6, 0.5), (14.4, 4.5), (15.4, 9), (14.4, 14.5), (11.8, 19.4), (8.0, 22.6), (3.4, 24.6), (-1.6, 24.2), (-6.4, 21.4), (-10.6, 17.2), (-13.4, 11), (-13.6, 4), (-11.5, -4.5)]

    def field(p):
        x, y, z, h = p[..., 0], p[..., 1], p[..., 2], strata.height(p)
        flat = outline(x[:, 0, :], z[:, 0, :], over + under)[:, None, :]
        half = np.interp(x, [-34, -24, -14, 0, 6, 14, 22, 30], [5.6, 7.4, 6.4, 4.4, 4.0, 4.6, 5.4, 4.4]) + np.interp(z, [-4, 0, 5, 11, 24, 38], [5.2, 3.2, 1.4, 0.4, 0, -1.6])
        middle = np.interp(x, [-34, -20, 0, 14, 30], [1.6, -0.6, 1.3, 0.2, -2.0])
        thick = np.abs(y - middle) - half
        lost = 1.2 + 0.7 * np.sin(strata.index(h) * 2.4) + 0.5 * noise(p, 9, 3)  # corners are knocked off, layer by layer
        d = np.maximum(np.maximum(flat, thick), (flat + thick) * 0.7071 + lost)
        firm = np.clip(-(np.abs(x - 3) - 12) / 6, 0, 1)  # the thin span loses less
        d = d + strata.eaten(p, h) * (1 - 0.25 * firm) + strata.blocks(x + y * 0.3, h, (6, 13), 0.8) * (1 - 0.65 * firm)
        d = missing(d, p, h, (-24.5, -8.0, 16.6 - 0.14 * -24.5 - 6), (8.0, 7.0, 6.5), -10, 0.4)
        for values in ((-20.4, 0.10, 3, 29, 0.9, 5), (-9.2, -0.15, 20, 30, 0.45, 2), (21.6, -0.08, 4, 17, 0.6, 3)):
            d = fissure(d, p, *values)
        for values in (((-28, -5.4, 11), (-0.62, -0.68, 0.36), (14, 16), -10), ((23.5, -4.2, 12), (0.72, -0.6, 0.3), (12, 18), 14), ((-13, -5.2, 34), (0.25, -0.7, 0.66), (12, 9), 8), ((14, 4.6, 27), (0.3, 0.7, 0.6), (12, 10), 0)):
            d = smax(d, -chip(p, *values), 0.15)
        d = smax(d, -box(p, (11.4, 0, 6.6), (4.0, 30, 5.4), None, 0.2), 0.1)  # no splinters on the slim leg's inner side
        # rubble has settled round both feet
        d = np.minimum(d, facets(p, (25.5, -2.0, -2.8), (31, 25, 9.0), 26, 4, 0.5, cut=(0.92, 1)))
        d = np.minimum(d, facets(p, (-27, -1.0, -3.0), (32, 25, 8.0), 24, 9, 0.5, cut=(0.92, 1)))
        return np.maximum(d, -3.4 - z)

    stones = [((25.6, -9.4, 1.5), (7.4, 5.6, 5.4), (16, 22, 20)), ((18.6, -8.8, 0.9), (4.8, 4.0, 3.8), (-14, 10, 70)), ((31.8, -7.0, 0.8), (4.6, 3.6, 3.4), (8, -20, 0)), ((21.6, -12.2, 0.4), (3.0, 2.6, 2.2), (0, 14, 30)), ((28.8, -13.0, 0.2), (2.4, 2.0, 1.7), (12, 0, 0)), ((15.0, -10.8, 0.1), (1.8, 1.5, 1.3), (0, 0, 40)), ((34.4, -10, 0.1), (1.6, 1.4, 1.1), (0, 9, 0)), ((13.6, 5.6, 0.7), (3.8, 3.2, 2.9), (0, 18, 15)), ((-15.0, -8.2, 0.2), (2.4, 2.0, 1.8), (0, 12, 60)), ((36.6, -3.0, 0.4), (3.0, 2.4, 2.2), (0, 20, 10)), ((33.6, 5.8, 0.6), (3.8, 3.2, 3.0), (12, 0, 50)), ((24.4, 9.0, 0.7), (4.4, 3.6, 3.4), (0, 16, 80)), ((10.6, -6.0, 0.3), (2.6, 2.2, 1.9), (0, 0, 30)), ((8.8, 1.6, 0.0), (1.9, 1.6, 1.4), (10, 0, 0)), ((-37.5, -6.4, 0.3), (3.0, 2.4, 2.2), (10, 0, 20))]
    return quarry(field, strata, (-43, -15, -3.4), (41, 13, 39.5), 0.36, 3300, lambda c: c[:, 2] < -3.1, 21, growth(21), tumbled(stones, 21), reach=6)


def rock_tower():
    """44 high: the soft layers wear away faster than the hard cap, which now sits on a thin neck."""
    def ring(p, sides, r, worn):
        d = None
        for a, q in sides:
            e = p[..., 0] * math.cos(math.radians(a)) + p[..., 1] * math.sin(math.radians(a)) - r * q
            d = e if d is None else smax(d, e, worn)
        return d

    def field(p):
        z = wavy(p)
        r = np.interp(z, [-2, 5, 12, 20, 28, 34, 38], [11.0, 9.6, 8.6, 7.4, 6.2, 5.7, 5.9])
        q = p - np.stack([np.interp(p[..., 2], [0, 20, 44], [0, -0.8, 0.6]), np.zeros_like(z), np.zeros_like(z)], -1).astype(np.float32)
        d = ring(q, [(8, 1.0), (61, 0.93), (118, 1.0), (160, 0.96), (214, 1.02), (262, 0.92), (316, 1.0)], r, 0.35)
        d = smax(d, p[..., 2] - 40, 0.2)
        cap = hew(p, [((1, -0.2, -0.12), (9.6, 0, 40)), ((0.5, -0.9, -0.1), (5.6, -6.0, 40)), ((-0.5, -0.85, -0.06), (-4.8, -6.2, 40)), ((-1, 0.1, -0.14), (-7.6, 0, 40)), ((-0.4, 0.9, -0.1), (-3.6, 6.6, 40)), ((0.6, 0.8, -0.1), (5.8, 6.0, 40)), ((0.05, -0.06, 1), (0, 0, 43.9)), ((0, 0, -1), (0, 0, 38.4)), ((0.75, -0.3, 0.7), (7.8, -1, 42.6)), ((-0.6, -0.5, 0.7), (-5.6, -3.4, 42.8))], 0.3)
        d = np.minimum(d, cap)
        shoulder = np.maximum(buttress(p, -7.4, -4.6, 4.2, -30, 14.6, 41), p[..., 1] - 6)
        spur = np.maximum(buttress(p, 7.0, -5.6, 3.6, 26, 12.3, 47), p[..., 1] - 5)
        d = np.minimum(np.minimum(d, shoulder), spur)
        turn = np.arctan2(p[..., 1], p[..., 0])
        d = d + bedding(z) * 0.72 + joints(turn * 9, z, 33, strength=0.8, calm_from=42.6)
        d = smax(d, -chip(p, (4.4, -5.0, 27), (0.5, -0.8, 0.12), (7, 15), 10), 0.15)
        d = smax(d, -chip(p, (-6.4, 2.6, 24), (-0.8, 0.5, 0.2), (9, 12), -8), 0.15)
        return np.maximum(d, SUNK - p[..., 2])

    stones = [((10.6, -7.6, 0.9), (5.4, 4.4, 4.2), (14, 24, 10)), ((14.0, -4.6, 0.2), (2.8, 2.4, 2), (0, 12, 60)), ((-11.8, 5.8, 0.6), (4.6, 4, 3.4), (-18, 0, 20)), ((1.6, -11.8, 0.3), (3.2, 2.8, 2.4), (10, 16, 0)), ((3.8, -12.8, 0.1), (1.6, 1.4, 1.1), (0, 0, 40))]
    return carve(field, (-14, -12, SUNK), (14.5, 12, 45.5), 0.27, 2700, lambda c: c[:, 2] < SUNK + 0.25, 8, loose=debris(stones, 8), reach=5)


# Fallen stones -----------------------------------------------------------------------------------------------------


def seated(ob, low, high):
    """Stretches a finished stone by the last few percent into the box it has to fill."""
    points = np.array([v.co for v in ob.data.vertices])
    was, tall = points.min(0), points.max(0)
    print("SEATED", np.round(was, 2), np.round(tall, 2))
    for v in ob.data.vertices:
        v.co = [lo + (x - p) * (hi - lo) / (q - p) for x, lo, hi, p, q in zip(v.co, low, high, was, tall)]
    return ob


def boulder_small():
    """Three leaning slabs of one bed, the steep layers between them open only here and there."""
    strata = Strata(-5, [(4.3, 0, 0), (1.2, 0.2, 0), (0.3, 0.42, 0), (1.0, 0.05, 0), (0.7, 0.24, 0), (1.3, -0.04, 0), (0.25, 0.4, 0), (9, 0.1, 0)], (20, -12), 14, (), 0.9, 0.3)
    blocks = [(0.15, 0.25, 1.9, 1.65, 14, 3.5, 12, 8, 0.2), (-0.9, -0.5, 1.4, 1.5, -24, 2.5, 16, 4, 0.24), (1.3, -0.7, 1.1, 1.2, 38, 1.5, 10, 12, 0.3)]
    ob = crag(strata, blocks, (4.4, 4, 4.6), 0.1, 380, 14, [((2.9, -1.7, 0.15), (1.4, 1.1, 1.0), (6, 10, 30))], uneven=0.1, cover=0.45)
    return seated(ob, (-2.66, -2.51, -2.16), (3.58, 2.78, 3.61))


def boulder_medium():
    strata = Strata(-6, [(4.6, 0, 0), (1.6, 0.35, 0), (0.45, 0.75, 1), (2.3, 0, 0), (0.9, 0.4, 0), (1.9, 0.05, 0), (0.4, 0.5, 0), (9, 0.15, 0)], (-18, 9), 26, (), 0.9, 0.0)
    stones = [((5.6, -3.2, 0.5), (3.0, 2.5, 2.3), (8, 14, 20)), ((3.9, -4.6, 0.1), (1.5, 1.3, 1.0), (0, 0, 50))]
    blocks = [(0.7, 0.3, 3.3, 3.0, -12, 7.2, -13, 7, 0.15), (-2.4, -0.6, 3.0, 2.7, 16, 5.0, -16, 4, 0.22), (1.6, -1.8, 2.3, 1.9, -34, 3.4, -10, 9, 0.24)]
    ob = crag(strata, blocks, (7.8, 6.6, 9), 0.17, 700, 26, stones, uneven=0.1)
    return seated(ob, (-6.97, -5.36, -2.15), (7.13, 4.3, 7.43))


def boulder_large():
    strata = Strata(-8, [(12.6, 0, 0), (0.7, 0.55, 1), (4.6, 0, 0), (0.6, 0.4, 0), (9, 0.1, 0), (9, 0, 0)], (9, -4), 5, (), 0.9, 0.7)
    stones = [((-8.8, -5.4, 0.9), (4.6, 3.8, 3.6), (12, 10, 30)), ((-5.4, -8.0, 0.3), (2.6, 2.2, 1.9), (0, 16, 0)), ((-7.4, -8.2, 0.1), (1.3, 1.1, 0.9), (0, 0, 70))]
    return crag(strata, [(0.6, 0.4, 6.2, 5.2, 10, 13.4, 8, 5, 0.13), (-4.4, -2.2, 3.6, 3.4, -18, 6.4, 8, 9, 0.18)], (12, 10.5, 15.5), 0.27, 1000, 5, stones, uneven=0.35)


def slab_tilted():
    """A thick plate of hard rock came down flat and tipped: its long upper side rises to the right, broken blocks fill the space under it."""
    strata = Strata(-7, [(8.0, 0, 0), (0.5, 0.45, 1), (6, 0, 0), (9, 0, 0)], (17, -5), 3, (), 0.8, 0.8)
    stones = [((2.2, -5.2, 0.3), (2.4, 2.0, 1.7), (10, 0, 15)), ((4.2, -5.8, 0.1), (1.2, 1.0, 0.8), (0, 0, 0))]
    return crag(strata, [(0.6, 0, 7.0, 3.9, 4, 3.4, -17, 5, 0.12), (-3.2, -1.8, 3.4, 2.8, -14, 1.5, -12, 6, 0.2)], (10.5, 7.5, 7.5), 0.17, 760, 3, stones, uneven=0.2)


def piece(at, size, seed, turn=None, tone=None, worn=0.0, wet=None, corners=5):
    """One loose stone from few triangles: the hull round a knocked-about block. `worn` breaks the edges."""
    rng = random.Random(seed * 77 + 5)
    bm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                bm.verts.new((sx * rng.uniform(0.5, 1) * size[0] / 2, sy * rng.uniform(0.5, 1) * size[1] / 2, sz * rng.uniform(0.45, 0.95) * size[2] / 2))
    for _ in range(corners):
        a, h = rng.uniform(0, TAU), rng.uniform(-0.6, 0.7)
        bm.verts.new((math.cos(a) * size[0] / 2, math.sin(a) * size[1] / 2, h * size[2] / 2))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(9), verts=bm.verts, edges=bm.edges)
    if worn:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(size) * worn, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    turn = turn or (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360))
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X")
    bm.transform(m)
    bm.normal_update()  # recalc reads the old normals: without this every second turned stone came out inside out
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:  # a sliver from the bevel can still fool it
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    tone = tone or rng.choices((LIGHT, WARM, STONE, DULL), (3, 6, 5, 1))[0]
    much = rng.uniform(0.92, 1.04)  # lighter or darker, never another hue
    c = tuple(x * much for x in tone)
    ob = k._object("Piece", bm, c)
    edge = edges_of(ob)

    def fn(p, n):
        out = np.tile(np.array(c, np.float32), (len(p), 1))
        if worn:
            out = blend(out, np.minimum(out * 1.2 + 0.02, 1), np.clip(edge * 1.6, 0, 1) * 0.5)
        if wet is not None:  # dark and cool up to the water line
            out = blend(out, out * np.array((0.5, 0.56, 0.58)), step(wet + 0.35, wet - 0.1, p[:, 2]))
        return out

    return paint(ob, fn)


def gather(parts, reach, angle=30, shade=0.45, **light):
    ob = k.keep(parts)
    ob.name = "Stones"
    return dress(ob, angle, reach=reach, shade=shade, **light)


def scree_fan():
    """Everything that fell off the cliff: the big ones rolled furthest, fine rubble stays at the top. The back leans on the wall."""
    rng = random.Random(9)

    def slope(x, y):  # y = 8 at the wall, -8 at the front
        t = min(max((y + 7.5) / 15.5, 0), 1)
        side = max(1 - (abs(x - 0.8) / (15.5 - 5.5 * t)) ** 2.2, 0)
        return (8.4 * t**1.25) * side - 0.35 + 0.5 * math.sin(x * 0.7 + y * 0.3) * side * t

    bm = bmesh.new()
    squeeze = lambda y: 1 - 0.22 * (y + 8) / 16
    rows = [[bm.verts.new((x * squeeze(y) + rng.uniform(-0.4, 0.4), y + rng.uniform(-0.4, 0.4) * (y < 7), slope(x * squeeze(y), y) + rng.uniform(-0.25, 0.25))) for x in np.linspace(-15, 15, 13)] for y in np.linspace(-8, 8, 8)]
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    base = k._object("Base", bm, EARTH)
    paint(base, lambda p, n: blend(np.array(mix(EARTH, STONE, 0.45)), np.array(mix(EARTH, DARK, 0.5)), np.clip(noise(p, 3, 2) * 0.8 + 0.4, 0, 1)))
    parts, taken = [base], []
    plan = [(4.6, -5.2, 9), (3.0, -4.0, 9), (2.1, -1.0, 13), (1.4, 2.0, 18), (0.95, 4.6, 24)]  # size, where on the slope, how many
    for index, (size, middle, count) in enumerate(plan):
        done = tries = 0
        while done < count and tries < 900:
            tries += 1
            x, y = rng.gauss(0.8 + 3.2 * math.sin(index * 2.1), 6.2), rng.gauss(middle, 1.9)
            y = min(max(y, -8.6), 7.2)
            much = size * rng.uniform(0.75, 1.25)
            if slope(x, y) < (-0.33 if size > 2 else -0.1) or any(math.hypot(x - a, y - b) < (much + r) * 0.40 for a, b, r in taken):
                continue
            taken.append((x, y, much))
            big = size > 2.5
            parts.append(piece((x, y, slope(x, y) + much * 0.16), (much * 1.25, much, much * 0.8), index * 50 + done, None, None, 0.05 if big else 0, None, 5 if big else 2))
            done += 1
    return gather(parts, 2.5, ground=0)


def rubble_cluster():
    """One block broke on impact: three large parts still lean together, the splinters lie on the downhill side."""
    big = [((-1.6, 0.8, 1.9), (5.4, 4.2, 4.8), 1, (6, -18, 20), LIGHT), ((2.8, 0.4, 1.3), (4.4, 3.8, 3.6), 2, (-10, 24, -15), WARM), ((0.4, -2.6, 0.9), (3.8, 3.0, 2.6), 3, (22, 8, 60), STONE),
           ((-4.6, -1.4, 0.7), (2.8, 2.4, 2.2), 4, (0, 20, 10), STONE), ((5.2, -2.0, 0.5), (2.2, 1.9, 1.7), 5, (14, 0, 40), DULL)]
    parts = [piece(at, size, seed, turn, tone, 0.045, None, 6) for at, size, seed, turn, tone in big]
    for i, (x, y, r) in enumerate(((-2.4, -3.8, 1.2), (3.0, -3.8, 1.4), (4.6, -4.3, 0.8), (1.4, -4.9, 0.9), (-3.9, -3.5, 0.7), (6.4, -3.4, 0.8), (2.2, -5.6, 0.55), (0.2, -5.0, 0.6), (-5.6, -3.0, 0.6))):
        parts.append(piece((x, y, r * 0.22), (r * 1.3, r, r * 0.8), 30 + i, None, None, 0, None, 3))
    return gather(parts, 2, ground=0.05)


def worn_stone(at, size, seed, turn=(0, 0, 0), water=0.2, triangles=90, level=None):
    """Rolled by the river: round and flattened, but still with a few planes. `at` = middle on the bed. It reaches 1.6 below the water.
    `level`: flat top at this height."""
    rng = random.Random(seed * 13 + 1)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3 if triangles > 80 else 2, radius=1)
    planes = [(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 1))).normalized(), rng.uniform(0.72, 0.88)) for _ in range(5)]
    for v in bm.verts:
        n = v.co.normalized()
        r = (abs(n.x) ** 2.6 + abs(n.y) ** 2.6 + abs(n.z) ** 2.4) ** (-1 / 2.5)
        c = n * r * (1 + 0.10 * math.sin(n.x * 3.1 + seed) + 0.07 * math.cos(n.y * 4.3 + seed * 2))
        for normal, reach in planes:
            over = c.dot(normal) - reach
            if over > 0:
                c -= normal * over * 0.85
        v.co = Vector((c.x * size[0] / 2, c.y * size[1] / 2, c.z * size[2] / 2))
    bm.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X"))
    low = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        if level is not None and v.co.z > level - 0.12:
            v.co.z = level - 0.12 + (v.co.z - level + 0.12) * 0.12
        if v.co.z < at[2]:  # the buried part goes straight down
            v.co.z = at[2] + (v.co.z - at[2]) / (low - at[2]) * (water - 1.6 - at[2])
            out = Vector((v.co.x - at[0], v.co.y - at[1], 0))
            v.co += out * 0.25 * min((at[2] - v.co.z) / 1.6, 1)
    ob = k._object("Worn", bm, SIDE)
    reduce(ob, triangles)
    dry = np.array(mix(SIDE, TOP, rng.uniform(0.1, 0.75))) * rng.uniform(0.94, 1.03)

    def fn(p, n):
        c = blend(np.tile(dry, (len(p), 1)), np.minimum(dry * 1.14, 1), step(0.4, 0.9, n[:, 2]))
        line = water + 0.4 * max(p[:, 2].max() - water, 0.4)  # the lower third is wet
        return blend(c, np.tile(np.array(WET), (len(p), 1)), step(line + 0.22, line - 0.12, p[:, 2] + 0.1 * np.sin(p[:, 0] * 2 + seed)))

    return paint(ob, fn)


def stepping_stones():
    """Seven stones across a stream, along Y. Tops at about 1.0, water line at 0.2."""
    row = [(-0.6, -14.2, 5.0, 3.9), (0.9, -9.4, 3.8, 3.4), (-0.5, -4.8, 5.4, 4.0), (1.3, -0.1, 3.7, 3.2), (0.2, 4.4, 4.7, 3.6), (-1.4, 9.0, 3.8, 3.4), (-0.4, 13.8, 5.2, 4.2)]
    parts = [worn_stone((x, y, 0.1), (w, d, 2.4), i + 3, (0, 0, i * 47 % 60 - 30), 0.2, 110, 1.0 + (i % 3 - 1) * 0.06) for i, (x, y, w, d) in enumerate(row)]
    for i, (x, y, r, z) in enumerate(((3.2, -8.2, 1.9, 0.1), (-3.6, -6.4, 1.1, 0.1), (3.6, 1.2, 2.0, 0.1), (4.6, 2.6, 1.0, 0.1), (-2.6, 5.4, 1.8, 0.1), (-4.0, 12.0, 1.1, 0.1), (2.7, 13.0, 1.8, 0.15))):
        parts.append(worn_stone((x, y, z), (r * 1.35, r, r * 0.8), 60 + i, (0, 14, i * 61), 0.2, 44))
    return gather(parts, 1.5, 24, ground=0)


def by_the_water(spots, seed, water=0.3):
    """Groups of one big stone, middle ones that lean on it and small ones in the gaps. spots: x, y, size, direction."""
    rng = random.Random(seed)
    parts = []
    for g, (x, y, much, way) in enumerate(spots):
        parts.append(worn_stone((x, y, much * 0.10), (much * 1.45, much, much * 0.66), seed + g * 20, (rng.uniform(-6, 6), rng.uniform(-6, 6), way), water, 104))
        # the current leaves the others in a trail on one side, each smaller and deeper; all round it they look like the flippers of a turtle
        trail = rng.uniform(0, 360)
        for i, share in enumerate((0.62, 0.36, 0.24, 0.17)[: 4 if much > 3.6 else 3]):
            a = math.radians(trail + rng.uniform(-22, 22) + i * 9)
            m = max(much * share * rng.uniform(0.9, 1.1), 0.55)
            far = much * (0.86 + 0.34 * i) + m * 0.4
            parts.append(worn_stone((x + math.cos(a) * far, y + math.sin(a) * far, m * (0.16 - 0.03 * i)), (m * rng.uniform(1.15, 1.7), m, m * rng.uniform(0.5, 0.72)), seed + g * 20 + i + 1, (rng.uniform(-8, 8), rng.uniform(-8, 8), way + rng.uniform(-50, 50)), water, 56 if share > 0.3 else 28))
    return gather(parts, 1.6, 24, ground=0)


def river_bank_stones():
    """A 32 stud row along the water (front = water side), three groups with gaps. Water line at 0.3."""
    return by_the_water([(-11.4, 0.3, 3.7, 8), (0.8, 0.2, 4.5, -6), (11.6, 0.1, 3.2, 14)], 4)


def plunge_stones():
    """Stones round the plunge pool, open to the front where the stream leaves. Water line at 0.3."""
    spots = [(8, 4.8), (62, 3.0), (112, 2.8), (152, 5.0), (203, 3.8), (-32, 3.6)]
    return by_the_water([(math.cos(math.radians(a)) * 12, math.sin(math.radians(a)) * 9, much, a + 90) for a, much in spots], 17)


# Waterfall ---------------------------------------------------------------------------------------------------------

LIP_HEIGHT = 30.0


def channel(x, y):
    """Floor of the chute, seen from the edge (0, 0, 0): worn deepest off the middle, dips towards the drop."""
    return -0.25 + 0.03 * (x + 0.8) ** 2 + 0.05 * np.maximum(y, 0) - 0.15 * np.maximum(-y - 0.6, 0) ** 2 + 0.1 * np.sin(x * 1.9 + 0.5)


def waterfall_lip():
    """The hard layer over which the water leaves: broken shoulders left and right, between them a smooth chute. The edge is (0, 0, 0)."""
    pile = lambda p: wavy(p) + LIP_HEIGHT

    def field(p):
        x, y, up = p[..., 0], p[..., 1], p[..., 2]
        z = pile(p)
        d = np.minimum(buttress(p, -8.2, -2.6, 4.0, -12, 3.0, 5, 0.02), buttress(p, 8.4, -1.6, 3.8, 16, 4.6, 8, 0.02))
        d = np.minimum(d, hew(p, [((0.05, -1, -0.10), (-3, -0.1, 0)), ((0, 0, 1), (0, 0, 1.4)), ((1, -0.4, 0), (1.2, 0, 0)), ((-1, 0, 0), (-9, 0, 0))], 0.12))
        d = np.minimum(d, hew(p, [((-0.10, -1, -0.16), (4, 0.2, 0)), ((0, 0, 1), (0, 0, 1.4)), ((1, 0, 0), (9, 0, 0)), ((-1, 0, 0), (-2, 0, 0))], 0.12))
        d = d + (bedding(z) + 0.15) * 0.9 + joints(x, z, 14, (3, 6), 30, 0.9, 0.3)
        d = smax(d, -chip(p, (-10.2, -2.6, 0.6), (-0.6, -0.65, 0.45), (6, 7), 15), 0.12)
        d = smax(d, -chip(p, (10.6, -2.2, 2.2), (0.66, -0.6, 0.4), (6, 8), -12), 0.12)
        walls = np.abs(x + 0.3 * np.sin(y * 0.8)) - 6.0 - 0.12 * np.clip(up, 0, 4)
        d = smax(d, -smax(channel(x, y) - up, walls, 1.0), 0.3)
        return np.maximum(np.maximum(d, y - 7), -7.5 - up)

    def wet(p, c):
        near_ = step(7.4, 5.4, np.abs(p[:, 0])) * step(1.5, 0.6, p[:, 2] - channel(p[:, 0], p[:, 1]))
        return blend(c, c * np.array((0.5, 0.56, 0.58)), near_)

    return carve(field, (-13, -5.5, -7.5), (13.2, 7, 5.6), 0.2, 1500, lambda c: (c[:, 1] > 6.7) | (c[:, 2] < -7.2), 6, False, pile, wet, reach=3, ground=0)


def fall_path(t, throw=0.0):
    """Middle line of the water: out of the chute, over the edge, then a throw parabola. t = 0..1, origin on the pool."""
    if t < 0.14:
        q = t / 0.14
        return 5.0 - 5.0 * q, LIP_HEIGHT + 0.35 - 0.12 * q
    drop = ((t - 0.14) / 0.86) ** 1.25
    return -(math.sqrt(max(drop, 0)) * (4.0 + throw)), LIP_HEIGHT + 0.23 - drop * (LIP_HEIGHT + 0.35)


def waterfall_sheet():
    """12 wide, 30 high, six uneven strands that share one skin at the lip and tear apart on the way down. One layer: use DoubleSided."""
    rng = random.Random(12)
    # left and right end at the lip, how much it draws together, forward throw, how far it reaches down, foam
    strands = [(-6.0, -5.0, 0.5, -1.2, 0.72, 0.6), (-5.0, -2.7, 1.12, 0.25, 1.0, 0.4), (-2.7, -1.0, 0.8, -0.7, 0.88, 0.65), (-1.0, 1.7, 1.18, 0.9, 1.0, 0.35), (1.7, 3.2, 0.85, -0.4, 1.0, 0.55), (3.2, 5.0, 1.05, 0.5, 1.0, 0.45), (5.0, 6.0, 0.5, -1.0, 0.5, 0.7)]
    parts = []
    for index, (left, right, tight, throw, reach, foamy) in enumerate(strands):
        rows, columns = 20, 5 if right - left > 1.75 else 3
        middle, half = (left + right) / 2, (right - left) / 2
        drift = rng.uniform(-0.5, 0.5)
        thread = [rng.uniform(0, 1) ** 1.6 for _ in range(columns + 1)]  # white threads run the whole way down
        tooth = [rng.uniform(-0.2, 1.6) for _ in range(columns + 1)]  # the lower end is ragged
        bm = bmesh.new()
        layer = bm.verts.layers.float_color.new("Col")
        grid = []
        for i in range(rows + 1):
            t = i / rows * (0.14 + 0.86 * reach)
            y, z = fall_path(t, throw)
            fall = max(t - 0.14, 0) / 0.86
            part = float(step(0.03, 0.4, fall))
            wide = half * (1 + (tight - 1) * part) * (1 + 0.45 * max(fall - 0.72, 0) / 0.28 * (reach == 1.0))  # spreads where it hits
            if reach < 1 and i >= rows - 3:
                wide *= (rows - i + 0.15) / 3.6  # thin strands fray out in the air
            fray = (0.16 + 0.34 * (i % 2)) * part  # torn edge
            ends = [middle + drift * fall - wide + rng.uniform(-1, 1) * fray, middle + drift * fall + wide + rng.uniform(-1, 1) * fray]
            if part == 0:
                ends = [left, right]
            row = []
            for j in range(columns + 1):
                u = j / columns
                x = ends[0] + (ends[1] - ends[0]) * u
                bulge = math.sin(u * math.pi) * 0.38 * part * min(half, 1.4)
                ripple = 0.12 * math.sin(x * 2.1 + i * 0.7) * (0.3 + part)
                v = bm.verts.new((x, y - bulge - ripple, z + (float(channel(x, max(y, 0))) + 0.25) * 0.5 * (1 - part) + (tooth[j] * (0.6 if reach == 1 else 2.0) if i == rows else 0)))
                edge = 1.0 if j in (0, columns) else 0.0
                white = max(math.exp(-(((t - 0.16) / 0.035) ** 2)) * 0.95, float(step(0.72, 1.0, fall / reach)) * 0.95, part * (foamy * 0.6 + thread[j] * 0.55 + 0.12 * math.sin(i * 0.9 + j * 2.1)), edge * part * 0.6)
                v[layer] = (*mix(mix(WATER_DEEP, WATER, 0.5 + 0.5 * math.sin(x * 1.7 + 0.4)), FOAM, min(max(white, 0), 1)), 1)
                row.append(v)
            grid.append(row)
        for a, b in zip(grid, grid[1:]):
            for j in range(columns):
                bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.normal_update()
        parts.append(k._object("Strand", bm, WATER))
    ob = k.keep(parts)
    if sum(f.normal.y * f.area for f in ob.data.polygons) > 0:
        ob.data.flip_normals()
    return crisp(ob, 80)


def foam_ring():
    """Foam on the plunge pool, a torn ring 18 x 13 with lanes that drift off to the front. The water comes down in the middle."""
    rng = random.Random(6)
    n = 64
    wobble = [rng.uniform(-1, 1) for _ in range(n)]
    smooth = [(wobble[i - 1] + 2 * wobble[i] + wobble[(i + 1) % n]) / 4 for i in range(n)]
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("Col")
    rows = []
    for ring, (q, z, white) in enumerate(((0.44, 0.03, 0.35), (0.56, 0.16, 1.0), (0.76, 0.2, 0.9), (0.92, 0.08, 0.7), (1.0, 0.02, 0.3))):
        row = []
        for i in range(n):
            a = i / n * TAU
            lane = max(-math.sin(a), 0) ** 3  # the current runs to the front
            r = q + smooth[i] * (0.10 if ring in (0, 4) else 0.05) + (0.07 * math.sin(a * 7 + 1) + 0.05 * math.sin(a * 13)) * (q > 0.9) + lane * 0.16 * (q > 0.7) * math.sin(a * 11)
            v = bm.verts.new((math.cos(a) * r * 9, math.sin(a) * r * 6.5, z + 0.05 * wobble[(i * 3 + ring) % n]))
            v[layer] = (*mix(WATER, FOAM, white * (0.85 + 0.15 * smooth[i])), 1)
            row.append(v)
        rows.append(row)
    gaps = {5, 6, 21, 38, 39, 52}  # torn places
    for ring, (a, b) in enumerate(zip(rows, rows[1:])):
        for i in range(n):
            if (i in gaps and ring != 1) or (i + 1 in gaps and ring == 3):
                continue
            j = (i + 1) % n
            bm.faces.new((a[i], b[i], b[j], a[j]))
    for x, y, r in ((-3.4, -8.4, 1.1), (1.8, -9.0, 1.5), (4.8, -7.8, 0.8), (0.0, -10.6, 0.7), (-5.6, -7.2, 0.6)):  # flakes that broke off
        middle = bm.verts.new((x, y, 0.1))
        middle[layer] = (*FOAM, 1)
        rim = []
        for j in range(9):
            a = j / 9 * TAU
            v = bm.verts.new((x + math.cos(a) * r * rng.uniform(0.6, 1.1), y + math.sin(a) * r * 0.6 * rng.uniform(0.6, 1.1), 0.02))
            v[layer] = (*mix(WATER, FOAM, 0.6), 1)
            rim.append(v)
        for j in range(9):
            bm.faces.new((middle, rim[j], rim[(j + 1) % 9]))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    down = [f for f in bm.faces if f.normal.z < 0]
    bmesh.ops.reverse_faces(bm, faces=down)
    return crisp(k._object("Foam", bm, FOAM), 70)


# Crystals ----------------------------------------------------------------------------------------------------------


def seam(small):
    """Where the crystals stand: along one crack in the rock, all leaning much the same way. (foot, height, radius, lean)"""
    if small:
        return [((-0.2, 0.05, 0.7), 2.5, 0.34, (0.22, -0.16)), ((0.45, -0.1, 0.65), 1.7, 0.26, (0.46, -0.2)), ((-0.75, 0.2, 0.6), 1.5, 0.24, (-0.12, -0.3)), ((1.0, -0.2, 0.5), 0.9, 0.17, (0.6, -0.1)), ((-1.2, 0.3, 0.5), 0.8, 0.15, (-0.4, -0.2)), ((0.15, -0.35, 0.6), 0.8, 0.15, (0.2, -0.7))]
    return [((-0.4, 0.2, 1.8), 5.4, 0.66, (0.20, -0.14)), ((0.8, -0.1, 1.7), 3.9, 0.50, (0.42, -0.18)), ((-1.5, 0.5, 1.6), 3.2, 0.46, (-0.06, -0.26)), ((1.9, -0.4, 1.4), 2.2, 0.34, (0.62, -0.12)), ((-2.4, 0.8, 1.3), 1.8, 0.30, (-0.3, -0.2)), ((0.2, -0.6, 1.6), 1.7, 0.28, (0.2, -0.66)), ((2.7, -0.7, 1.0), 1.2, 0.22, (0.5, -0.4)), ((-3.1, 1.0, 1.0), 0.9, 0.18, (-0.5, 0.1)), ((-0.9, -0.3, 1.6), 1.2, 0.2, (-0.2, -0.7))]


def crystal_rock(small):
    scale = 0.5 if small else 1.0
    pile = lambda p: wavy(p) / scale + 4.1

    def field(p):
        q = p / scale
        d = hew(q, [((-0.25, -1, 0.35), (0, -2.9, 0)), ((-1, -0.2, 0.3), (-4.4, 0, 0)), ((0.15, 1, 0.3), (0, 3.0, 0)), ((1, 0.1, 0.35), (4.5, 0, 0)), ((0.8, -0.7, 0.3), (3.2, -2.2, 0)), ((-0.12, 0.2, 1), (0, 0, 2.5)), ((-0.7, -0.6, 0.6), (-3.0, -1.6, 1.0)), ((0.6, 0.6, 0.8), (2.6, 1.6, 1.4))], 0.16)
        d = np.minimum(d, facets(q, (-1.8, 1.9, 1.4), (4.6, 3.0, 4.6), 11, 8, 0.16, spin(-12, 6, 0), cut=(0.8, 1)))
        d = np.minimum(d, facets(q, (3.6, -2.7, 0.3), (2.4, 2.0, 1.9), 10, 3, 0.12))
        crack = np.maximum(np.abs(q[..., 1] + 0.32 * q[..., 0] - 0.05 + 0.18 * np.sin(q[..., 0] * 2.2)) - 0.42 - 0.1 * q[..., 2], 0.9 - q[..., 2])
        d = np.maximum(d, -crack) + bedding(pile(p), 0.1) * 0.35
        return np.maximum(d * scale, -0.5 - p[..., 2])

    glowing = lambda p, c: blend(c, np.array(mix(DARK, GLOW_DEEP, 0.45)), step(0.75, 0.2, np.abs(p[:, 1] / scale + 0.32 * p[:, 0] / scale - 0.05)) * step(0.8, 1.2, p[:, 2] / scale) * 0.7)
    low, high = (-5.6 * scale, -4.6 * scale, -0.5), (5.8 * scale, 4.4 * scale, 5.2 * scale)
    return carve(field, low, high, 0.072 if small else 0.12, 320 if small else 700, lambda c: c[:, 2] < -0.4, 2, False, pile, glowing, reach=1.6 * scale)


def crystal_glow(small):
    parts = []
    for i, (foot, height, radius, lean) in enumerate(seam(small)):
        height *= 0.82
        rng = random.Random(i + (40 if small else 3))
        sides = 5 if radius < 0.25 else 6
        turn, way = rng.uniform(0, TAU), rng.uniform(0, TAU)
        bm = bmesh.new()
        layer = bm.verts.layers.float_color.new("Col")
        around = [turn + (j + rng.uniform(-0.2, 0.2)) / sides * TAU for j in range(sides)]
        low = [Vector((math.cos(a) * radius * 0.85, math.sin(a) * radius * 0.7, -0.4)) for a in around]
        high = [Vector((math.cos(a) * radius, math.sin(a) * radius * 0.82, height * (0.74 + 0.14 * math.cos(a - way)))) for a in around]
        tip = Vector((math.cos(way) * radius * 0.45, math.sin(way) * radius * 0.4, height))
        for j in range(sides):
            m = (j + 1) % sides
            tone = 0.72 + 0.28 * math.cos(around[j] + 2.2) + rng.uniform(-0.06, 0.06)
            for corners in ((low[j], low[m], high[m], high[j]), (high[j], high[m], tip)):
                row = [bm.verts.new(c) for c in corners]
                for v in row:
                    up = min(max(v.co.z / height, 0), 1)
                    v[layer] = (*(max(min(x * tone, 1), 0) for x in mix(GLOW_DEEP, GLOW, up**1.5)), 1)
                bm.faces.new(row)
        rotation = Vector((0, 0, 1)).rotation_difference(Vector((lean[0], lean[1], 1)).normalized()).to_matrix().to_4x4()
        bm.transform(Matrix.Translation(foot) @ rotation)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.normal_update()
        parts.append(k._object("Crystal", bm, GLOW))
    return crisp(k.keep(parts), 5)


MODELS = {
    "cliff_wide": cliff_wide, "cliff_tall": cliff_tall, "cliff_narrow": cliff_narrow, "cliff_back": cliff_back, "rock_arch": rock_arch, "rock_tower": rock_tower, "outcrop_a": outcrop_a, "outcrop_b": outcrop_b,
    "boulder_small": boulder_small, "boulder_medium": boulder_medium, "boulder_large": boulder_large, "slab_tilted": slab_tilted,
    "scree_fan": scree_fan, "rubble_cluster": rubble_cluster, "stepping_stones": stepping_stones, "river_bank_stones": river_bank_stones,
    "waterfall_lip": waterfall_lip, "plunge_stones": plunge_stones, "waterfall_sheet": waterfall_sheet, "foam_ring": foam_ring,
    "crystal_small_rock": lambda: crystal_rock(True), "crystal_small_glow": lambda: crystal_glow(True),
    "crystal_medium_rock": lambda: crystal_rock(False), "crystal_medium_glow": lambda: crystal_glow(False),
}
MATERIALS = {"waterfall_sheet": "SmoothPlastic", "foam_ring": "SmoothPlastic", "crystal_small_glow": "Neon", "crystal_medium_glow": "Neon"}  # all others Rock
GROUND = {"waterfall_lip": -7.0}  # height of the ground in the pictures, where it is not 0


# Pictures ---------------------------------------------------------------------------------------------------------


def dummy(at):
    """A grey figure, 5 studs tall, for scale."""
    out = []
    for x, z, sx, sz in ((-0.5, 1, 0.92, 2), (0.5, 1, 0.92, 2), (0, 3, 1.95, 2), (-1.5, 3, 0.92, 2), (1.5, 3, 0.92, 2), (0, 4.5, 1.1, 1)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0] + x, at[1], at[2] + z))
        bpy.context.object.scale = (sx, 0.95, sz)
        out.append(bpy.context.object)
    return out


def material(name, glow=False, clay=False, color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    shader = m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.85
    if color or clay:
        shader.inputs["Base Color"].default_value = (*[x**2.2 for x in (color or (0.62, 0.62, 0.62))], 1)
        return m
    node = m.node_tree.nodes.new("ShaderNodeVertexColor")
    node.layer_name = "Col"
    gamma = m.node_tree.nodes.new("ShaderNodeGamma")
    gamma.inputs[1].default_value = 2.2
    m.node_tree.links.new(node.outputs[0], gamma.inputs[0])
    m.node_tree.links.new(gamma.outputs[0], shader.inputs["Base Color"])
    if glow:
        m.node_tree.links.new(gamma.outputs[0], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 0.9
    return m


def show(objects, path, eye=5.0, size=760, ground=0.0, figure=True):
    """_0 three quarter view from player height, _1 front, _2 the first view in clay, _3 seen from above."""
    scene = bpy.context.scene
    engines = [e.identifier for e in type(scene.render).bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.56, 0.72, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.4, 0.03, (1, 0.93, 0.82)
    sun.rotation_euler = (math.radians(48), math.radians(-6), math.radians(-38))
    scene.collection.objects.link(sun)
    points = np.concatenate([places(ob) for ob in objects])
    low, high = points.min(0), points.max(0)
    middle, reach = Vector((low + high) / 2), float(np.linalg.norm(high - np.maximum(low, ground)))
    bpy.ops.mesh.primitive_plane_add(size=reach * 40, location=(0, 0, ground))
    bpy.context.object.data.materials.append(material("Grass", color=(100 / 255, 124 / 255, 70 / 255)))
    if figure:
        grey = material("Dummy", color=(0.75, 0.75, 0.78))
        for ob in dummy((float(low[0]) - 2.6, float(low[1]) + 0.5, ground)):
            ob.data.materials.append(grey)
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.lens = 42
    camera.data.clip_end = 2000
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x = scene.render.resolution_y = size
    aim = Vector((middle.x - (1.2 if figure else 0), middle.y, (max(low[2], ground) + high[2]) / 2))
    for index, (way, clay) in enumerate((((0.75, -1, 0), False), ((0, -1, 0), False), ((0.75, -1, 0), True), ((-0.6, -0.9, 0.75), False))):
        for ob in objects:
            ob.data.materials.clear()
            ob.data.materials.append(material("Paint", ob.name.endswith("_glow"), clay))
        away = Vector(way).normalized() * reach * (1.5 if reach > 12 else 1.7)
        camera.location = aim + away
        if way[2] == 0:
            camera.location.z = ground + min(eye, max(reach * 0.45, 1.5))
        camera.rotation_euler = (aim - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{path}_{index}.png"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in arguments[1:] or MODELS:
        if name.endswith("_glow") and name[:-5] + "_rock" in (arguments[1:] or MODELS):
            continue  # shown together with its rock
        k.reset()
        pieces = [name] + ([name[:-5] + "_glow"] if name.endswith("_rock") else [])
        done = []
        for key in pieces:
            ob = MODELS[key]()
            ob.name = key
            k.export(ob, folder / f"{key}.json", {"material": MATERIALS.get(key, "Rock")})
            done.append(ob)
        show(done, folder / name, ground=GROUND.get(name, 0.0))
