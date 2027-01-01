"""Far versions of buildings and other big pieces: ONE mesh <name>_far for everything a model is made of.

  blender -b --factory-startup --python tools/model/far_build.py -- SOURCES.json OUT [name ...]

SOURCES.json = {"pod_house_timber": "path of the finished near piece.json", ...}. The near model falls into its loose parts. Rays
from 24 sides tell how much of each part is ever seen. Every part gets a few coarse versions (box, three-sided rod, hull, decimated,
and own surfaces for planks or leaves that lie side by side), and the triangles of the budget always go where they win most area.
The result needs DoubleSided = true: cloth and leaves stay single skins.
"""
import heapq
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.append(str(Path(__file__).parent))

# name: triangles, own surfaces. A surface replaces many planks or leaves that lie side by side: (way, pieces, test on the box of
# a loose part, numbers). Ways: funnel = rings of a cup on a stem
# (sides, rings as part of the way from foot to rim, steps from the rim to the middle of the cup), round = seen from all sides towards the middle (sides, heights, torn rim), lid = seen from above
# (x lines, y lines), barrel = arched roof along x (lines, turns, axis), disc = seen from above in rings (sides, radii), core = dark shrunken hull behind panels.
wide = lambda a, b: max((b - a)[:2])
reach = lambda a, b: np.hypot(*((a + b) / 2)[:2])
PLAN = {
    "pod_house": (500, [("round", ("leaves",), lambda a, b: True, (16, (10.5, 12.4, 14.7, 17.2, 18.4), 1.2, 0)), ("round", ("timber",), lambda a, b: a[2] > 2.2 and b[2] < 14 and (b - a)[2] < 3.2 and reach(a, b) > 4, (16, (3.5, 7.2, 11.0), 0, 0.3))]),
    "market_stall_a": (350, [("lid", ("leaves", "fabric"), lambda a, b: b[2] > 8.5 and a[2] > 5, (9, 4))]),
    "market_stall_b": (350, []),
    "market_awning": (250, []),
    "stilt_house": (400, [("barrel", ("wood", "fabric"), lambda a, b: b[2] > 8.5 and wide(a, b) > 2, (5, 9, (0.6, 5.6)))]),
    "shelter": (400, [("core", ("metal",), lambda a, b: a[2] > 2 and b[2] < 11.05 and (b - a)[1] > 9 and abs(a[1] + b[1]) < 0.2, (28, 0.3))]),
    "kiosk": (350, []),
    "signal_tower": (500, []),
    "spore_gate": (300, []),
    "mycel_tall_b": (140, []),
    "mycel_tall_c": (140, [("funnel", ("cap",), lambda a, b, h=h: h < b[2] < h + 5, n) for h, n in ((16, (7, (0, 0.38, 0.62), 3)), (10, (6, (0, 0.38, 0.62), 3)), (5, (5, (0, 0.5), None)))]),
    "mycel_shelf_rock": (200, []),
    "root_gate": (250, []),
    "crown_nest": (150, []),
    "pinwheel_tower": (200, []),
    "elder_tree": (1600, [("round", ("timber",), lambda a, b: a[2] > 89 and b[2] < 104 and reach(a, b) < 16, (14, (91.5, 94, 98, 100.2), 0, 0))]),
}
DRAWN = {"landing_field": "landing_field_far"}  # far versions drawn by hand in landing2.py, SOURCES.json is not read for them
AT = {"pinwheel_tower_rotor": (0, -1.25, 11.6)}  # pieces with an origin of their own (Blender axes)
WOOD = 600  # triangles for trunk and limbs of the elder tree
SKIP = ("signal_tower_hand",)


def read(path, offset=(0, 0, 0)):
    d = json.loads(Path(path).read_text())
    v = np.array(d["v"], float)
    v = np.stack((-v[:, 0], v[:, 2], v[:, 1]), 1) + offset
    c = np.array(d["c"], float)
    if "_glow" in str(path):  # the far material does not shine: paler, and a little in front of what it sits in
        c += (255 - c) * 0.12
        flat = v[:, :2] - (0, 0)
        v[:, :2] += flat / np.maximum(np.linalg.norm(flat, axis=1), 1)[:, None] * 0.3
    return v, c, np.array([f[:3] for f in d["f"]])


class Part:
    """Some triangles with a colour per point."""

    def __init__(self, v, c, f, piece=""):
        used = np.unique(f)
        at = np.full(len(v), -1)
        at[used] = np.arange(len(used))
        self.v, self.c, self.f, self.piece = v[used], c[used], at[f], piece
        self.low, self.high = self.v.min(0), self.v.max(0)
        self.seen, self.weight = 0.0, 5 if piece == "glow" else 1  # lamps catch the eye
        self.versions = []  # (triangles, error, v, f)
        self._tree = None

    @property
    def tree(self):
        self._tree = self._tree or BVHTree.FromPolygons(self.v.tolist(), self.f.tolist())
        return self._tree

    def color(self, p):
        q, _, i, _ = self.tree.find_nearest(Vector(p))
        a, b, c = self.v[self.f[i]]
        m = np.stack((b - a, c - a), 1)
        uw = np.linalg.lstsq(m, np.array(q) - a, rcond=None)[0]
        w = np.clip((1 - uw.sum(), *uw), 0, 1)
        return (self.c[self.f[i]] * w[:, None]).sum(0) / max(w.sum(), 1e-9)


def split(v, c, f, piece):
    keys, weld, at = {}, [], 0  # points of one place are one, unless two colours meet there: a seam of cloth stays a seam
    for p, tone in zip(v.round(2), c):
        here = keys.setdefault(tuple(p), [])
        same = next((i for i, t in here if np.abs(t - tone).max() < 45), None)
        if same is None:
            same, at = at, at + 1
            here.append((same, tone))
        weld.append(same)
    weld, size = np.array(weld), at
    points, colors, count = np.zeros((size, 3)), np.zeros((size, 3)), np.zeros(size)
    for i, w in enumerate(weld):
        points[w] = v[i]
        colors[w] += c[i]
        count[w] += 1
    colors /= count[:, None]
    f = weld[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    up = np.arange(size)

    def top(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a

    for a, b, d in f:
        up[top(a)] = top(b)
        up[top(b)] = top(d)
    group = np.array([top(a) for a in f[:, 0]])
    return [Part(points, colors, f[group == g], piece) for g in np.unique(group)]


def look_at(parts, steps=130):
    """Visible area of every part, mean of 24 views from low and high."""
    v, f, owner, n = [], [], [], 0
    for i, p in enumerate(parts):
        v += p.v.tolist()
        f += (p.f + n).tolist()
        owner += [i] * len(p.f)
        n += len(p.v)
    tree = BVHTree.FromPolygons(v, f)
    low, high = np.array(v).min(0), np.array(v).max(0)
    middle, size = (low + high) / 2, np.linalg.norm(high - low) / 2
    hits = np.zeros(len(parts))
    cell = 2 * size / steps
    views = [(a / 12 * math.tau + e, e) for a in range(12) for e in (0.03, 0.35)]
    for a, e in views:
        way = np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        side = np.array((-math.sin(a), math.cos(a), 0))
        up = np.cross(way, side)
        for i in range(steps):
            for j in range(steps):
                p = middle + way * (size + 5) + side * ((i + 0.5) * cell - size) + up * ((j + 0.5) * cell - size)
                hit = tree.ray_cast(Vector(p), Vector(-way))
                if hit[2] is not None:
                    hits[owner[hit[2]]] += 1
    for p, h in zip(parts, hits):
        p.seen = h * cell * cell / len(views) * p.weight


def mesh_of(v, f):
    m = bpy.data.meshes.new("m")
    m.from_pydata(v.tolist(), [], f.tolist())
    m.validate()
    ob = bpy.data.objects.new("m", m)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def baked(ob):
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    done.calc_loop_triangles()
    v = np.array([p.co for p in done.vertices]).reshape(-1, 3)
    f = np.array([t.vertices for t in done.loop_triangles]).reshape(-1, 3)
    bpy.data.meshes.remove(done)
    return v, f


def fewer(v, f, counts):
    ob = mesh_of(v, f)
    less = ob.modifiers.new("less", "DECIMATE")
    less.use_collapse_triangulate = True
    for n in counts:
        if n < len(f):
            less.ratio = (n + 0.5) / len(f)
            x, y = baked(ob)
            if len(y):
                yield x, y
    bpy.data.objects.remove(ob)


def box(part):
    """Tightest box along the two strongest face directions; a long thin one also as a three-sided rod."""
    a, b, c = (part.v[part.f[:, i]] for i in range(3))
    n = np.cross(b - a, c - a)
    size = np.linalg.norm(n, axis=1)
    n = n / np.maximum(size, 1e-9)[:, None]
    best = None
    spread = part.v - part.v.mean(0)
    long = np.linalg.eigh(spread.T @ spread)[1][:, 2]
    for first in [n[i] for i in np.argsort(-size)[:4]] + [long]:
        rest = size * (np.abs(n @ first) < 0.25)
        second = n[rest.argmax()] if rest.max() > 0 else np.cross(first, (0.3, 0.2, 1))
        second = second - first * (second @ first)
        if np.linalg.norm(second) < 1e-6:
            continue
        second /= np.linalg.norm(second)
        axes = np.stack((first, second, np.cross(first, second)))
        q = part.v @ axes.T
        low, high = q.min(0), q.max(0)
        much = np.prod(np.maximum(high - low, 0.02))
        if best is None or much < best[0]:
            best = (much, axes, low, high)
    if best is None:
        return
    _, axes, low, high = best
    corners = np.array([[(low, high)[i][0], (low, high)[j][1], (low, high)[m][2]] for i in (0, 1) for j in (0, 1) for m in (0, 1)])
    yield corners @ axes, np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    size = high - low
    i = int(size.argmax())
    j, m = (i + 1) % 3, (i + 2) % 3
    if size[i] > 2.5 * max(size[j], size[m]):
        ring = []
        for end in (low[i], high[i]):
            for t in range(3):
                p = np.zeros(3)
                p[i] = end
                p[j] = (low[j] + high[j]) / 2 + math.cos(t / 3 * math.tau) * size[j] * 0.58
                p[m] = (low[m] + high[m]) / 2 + math.sin(t / 3 * math.tau) * size[m] * 0.58
                ring.append(p)
        yield np.array(ring) @ axes, np.array([(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)])


def hull(part):
    bm = bmesh.new()
    for p in part.v:
        bm.verts.new(p)
    try:
        bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.verts.index_update()
        v, f = np.array([p.co for p in bm.verts]).reshape(-1, 3), np.array([[p.index for p in g.verts] for g in bm.faces]).reshape(-1, 3)
    finally:
        bm.free()
    return v, f


def spots(v, f, count, rng):
    a, b, c = (v[f[:, i]] for i in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    i = rng.choice(len(f), count, p=area / area.sum())
    u, w = rng.random((2, count))
    flip = u + w > 1
    u[flip], w[flip] = 1 - u[flip], 1 - w[flip]
    return a[i] + (b - a)[i] * u[:, None] + (c - a)[i] * w[:, None]


def judge(part, v, f, rng, own):
    """Studs2 that look wrong: how far the surfaces lie apart along everything that forms an outline."""
    tree = BVHTree.FromPolygons(v.tolist(), f.tolist())
    there = np.array([tree.find_nearest(Vector(p))[3] for p in own])
    back = np.array([part.tree.find_nearest(Vector(p))[3] for p in spots(v, f, 60, rng)])
    size = part.high - part.low
    off = max(there.mean(), back.mean()) + 0.35 * max(np.percentile(there, 95), np.percentile(back, 95))
    off = max(off - 0.12, 0) + off * 0.1  # less than a pixel from 130 studs hardly counts
    return min(off * (np.sort(size)[1] + size.max()) * 1.2 * part.weight, part.seen)


def prepare(part, rng, counts):
    own = spots(part.v, part.f, 90, rng)
    tries = list(box(part)) + list(fewer(part.v, part.f, counts))
    if len(part.f) > 12:
        v, f = hull(part)
        if len(f):
            tries += [(v, f)] * (len(f) <= 40) + list(fewer(v, f, (8, 12, 18, 28)))
    if len(part.f) <= 24:
        tries.append((part.v, part.f))
    found = sorted(((len(f), judge(part, v, f, rng, own), v, f) for v, f in tries if len(f)), key=lambda t: (t[0], t[1]))
    part.versions, least = [(0, part.seen, None, None)], part.seen
    for one in found:  # only what is better than everything cheaper
        if one[1] < least - 1e-6:
            least = one[1]
            part.versions.append(one)


def surface(way, one, numbers):
    """Few points laid on the near parts by rays."""
    low, high = one.low, one.high

    def ray(p, d, far=60):
        q, _, _, gap = one.tree.ray_cast(Vector(p), Vector(d), far)
        return gap

    if way == "core":
        v, f = hull(one)
        v, f = list(fewer(v, f, (numbers[0],)))[-1] if len(f) > numbers[0] else (v, f)
        middle = v.mean(0)
        return v - np.sign(v - middle) * np.minimum(np.abs(v - middle), numbers[1]), f
    if way == "funnel":  # rings around the bent stem, the rim as wavy as it is, a low middle inside the cup
        sides, parts_up, cup = numbers
        names = {}
        same = np.array([names.setdefault(tuple(p), len(names)) for p in one.v.round(2)])
        dots = np.array(list(names))
        beside = [set() for _ in names]
        for t in same[one.f]:
            for i in range(3):
                beside[t[i]].update((t[i - 1], t[i - 2]))
        now, left, layers = {i for i in range(len(dots)) if dots[i, 2] < low[2] + 0.15}, set(range(len(dots))), []
        while now:  # from the foot up the stem, over the rim and down into the cup, edge by edge
            layers.append(dots[sorted(now)])
            left -= now
            now = {j for i in now for j in beside[i]} & left
        size = [np.linalg.norm(x - x.mean(0), axis=1).mean() for x in layers]
        rim = int(np.argmax(size))
        rows = []
        for t in (*parts_up, 1):
            ring = layers[round(t * rim)]
            middle = ring.mean(0)
            way_out = np.arctan2(ring[:, 1] - middle[1], ring[:, 0] - middle[0])
            row = []
            for i in range(sides):
                turn = np.abs((way_out - i / sides * math.tau + math.pi) % math.tau - math.pi)
                near = ring[turn <= max(math.pi / sides, turn.min() + 0.01)]
                gap = np.linalg.norm(near - middle, axis=1)
                row.append(middle + (near[gap >= np.percentile(gap, 50)].mean(0) - middle) * 1.12)  # a ring of few corners cuts inside
            rows.append(row)
        v = [p for row in rows for p in row]
        f = [t for h in range(len(rows) - 1) for i in range(sides) for a, b in [(h * sides + i, h * sides + (i + 1) % sides)] for t in ((a, b, b + sides), (a, b + sides, a + sides))]
        if cup:
            v.append(layers[min(rim + cup, len(layers) - 1)].mean(0))
            f += [(len(v) - 1 - sides + i, len(v) - 1 - sides + (i + 1) % sides, len(v) - 1) for i in range(sides)]
        return np.array(v), np.array(f)
    grid = []
    if way == "round":
        sides, heights, torn, door = numbers
        for h, z in enumerate(heights):
            row = []
            for i in range(sides):
                a = (i + 0.5 * (h % 2)) / sides * math.tau
                hits = []
                for da in (-0.25, 0, 0.25):
                    for dz in (-0.25, 0.1, 0.4):
                        d = np.array((math.cos(a + da / sides * math.tau), math.sin(a + da / sides * math.tau), 0))
                        gap = ray(d * 50 + (0, 0, z + dz), -d)
                        if gap is not None and gap < 48.5:  # else it went through a door to the other side
                            hits.append(50 - gap)
                lift = torn if h == 0 and i % 2 else 0
                row.append(np.array((math.cos(a) * np.percentile(hits, 70), math.sin(a) * np.percentile(hits, 70), z + lift)) if len(hits) > 3 else None)
            known = [np.hypot(*p[:2]) for p in row if p is not None]
            for i in range(sides):
                a = (i + 0.5 * (h % 2)) / sides * math.tau
                if row[i] is None and abs((a + math.pi / 2 + math.pi) % math.tau - math.pi) > door:
                    row[i] = np.array((math.cos(a) * np.median(known), math.sin(a) * np.median(known), z))
                elif row[i] is not None and abs((a + math.pi / 2 + math.pi) % math.tau - math.pi) < door:
                    row[i] = None
            grid.append(row + row[:1])
    elif way == "barrel":
        lines, turns, (y, z) = numbers
        for x in np.linspace(low[0] + 0.5, high[0] - 0.5, lines):
            row = []
            for a in np.linspace(0.02, math.pi - 0.02, turns):
                for near in range(25):  # the eaves do not reach the axis everywhere: the lowest ray that still hits
                    t = a + near * 0.05 * (1 if a < math.pi / 2 else -1)
                    d = np.array((0, math.cos(t), math.sin(t)))
                    hits = [30 - g for dx in (-0.3, 0, 0.3) for dz in (0, 0.15) if (g := ray((x + dx, y, z + dz) + d * 30, -d)) is not None and g < 29]
                    if hits:
                        break
                row.append((x, y, z) + d * np.percentile(hits, 80))
            grid.append(row)
    elif way == "disc":
        sides, radii = numbers
        for h, r in enumerate(radii):
            row = []
            for i in range(sides):
                a = (i + 0.5 * (h % 2)) / sides * math.tau
                gap = ray((math.cos(a) * r, math.sin(a) * r, high[2] + 5), (0, 0, -1))
                row.append(np.array((math.cos(a) * r, math.sin(a) * r, high[2] + 5 - gap if gap is not None else low[2])))
            grid.append(row + row[:1])
        grid.append([p * (1.02, 1.02, 0) + (0, 0, low[2]) for p in grid[-1]])
    else:
        for x in np.linspace(low[0] + 0.5, high[0] - 0.5, numbers[0]):
            def top(y):
                return [high[2] + 5 - g for dx in (-0.3, 0, 0.3) for dy in (-0.25, 0, 0.25) if (g := ray((x + dx, y + dy, high[2] + 5), (0, 0, -1))) is not None]

            there = [y for y in np.linspace(low[1], high[1], 80) if len(top(y)) > 3]
            row = []
            for y in np.linspace(there[0], there[-1], numbers[1]):
                hits = top(min(there, key=lambda t: abs(t - y)))
                row.append(np.array((x, y, np.median(hits))))
            grid.append(row)
    v, f, at = [], [], {}

    def dot(i, j):
        key = (i, j % (len(grid[0]) - 1)) if way in ("round", "disc") else (i, j)
        if key not in at:
            at[key] = len(v)
            v.append(grid[i][j])
        return at[key]

    for i in range(len(grid) - 1):
        for j in range(len(grid[0]) - 1):
            q = [c for c in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)) if grid[c[0]][c[1]] is not None]
            if len(q) < (4 if way == "round" else 3):
                continue
            q = [dot(*c) for c in q]
            f.append((q[0], q[1], q[2]))
            if len(q) == 4:
                f.append((q[0], q[2], q[3]))
    if way == "round" and all(p is not None for p in grid[-1]):  # closed on top
        ring = [dot(len(grid) - 1, j) for j in range(len(grid[0]) - 1)]
        v.append((*np.mean([v[i] for i in ring], 0)[:2], max(high[2], v[ring[0]][2]) + 0.3))
        f += [(a, b, len(v) - 1) for a, b in zip(ring, ring[1:] + ring[:1])]
    v, f = np.array(v), np.array(f)
    a, b, c = (v[f[:, i]] for i in range(3))
    n = np.cross(b - a, c - a)
    wrong = (n @ (0, 0, 1) < 0) if way in ("lid", "disc") else (n * ((a + b + c) / 3 - v.mean(0))).sum(1) < 0
    f[wrong] = f[wrong][:, ::-1]
    return v, f[np.linalg.norm(n, axis=1) > 1e-4]


def spend(parts, budget):
    """Greedy: the step that saves most wrong area per triangle, over all parts."""
    at = [0] * len(parts)
    heap = []

    def push(i):
        here = parts[i].versions[at[i]]
        best = max(((here[1] - x[1]) / (x[0] - here[0]), j) for j, x in enumerate(parts[i].versions) if j > at[i]) if at[i] + 1 < len(parts[i].versions) else None
        if best:
            heapq.heappush(heap, (-best[0], i, best[1], at[i]))

    for i in range(len(parts)):
        push(i)
    left = budget
    for i, p in enumerate(parts):  # lamps first
        if p.piece == "glow" and len(p.versions) > 1 and p.seen > sum(q.seen for q in parts) * 0.01 and p.versions[1][0] <= left:
            at[i] = 1
            left -= p.versions[1][0]
            push(i)
    while heap:
        _, i, j, old = heapq.heappop(heap)
        if old != at[i]:
            continue
        cost = parts[i].versions[j][0] - parts[i].versions[at[i]][0]
        if cost > left:  # too dear: a smaller step of the same part
            smaller = [x for x in range(at[i] + 1, j) if parts[i].versions[x][0] - parts[i].versions[at[i]][0] <= left]
            if not smaller:
                continue
            j = smaller[-1]
            cost = parts[i].versions[j][0] - parts[i].versions[at[i]][0]
        at[i] = j
        left -= cost
        push(i)
    return [p.versions[a] for p, a in zip(parts, at)], budget - left


class Out:
    def __init__(self):
        self.v, self.c, self.n, self.f, self._v, self._n = [], [], [], [], {}, {}

    def point(self, p, c):
        key = (tuple(np.round(p, 3)), tuple(int(round(x)) for x in np.clip(c, 0, 255)))
        if key not in self._v:
            self._v[key] = len(self.v)
            self.v.append([round(float(-p[0]), 3), round(float(p[2]), 3), round(float(p[1]), 3)])
            self.c.append(list(key[1]))
        return self._v[key]

    def normal(self, n):
        n = n / max(np.linalg.norm(n), 1e-9)
        key = (round(float(-n[0]), 2), round(float(n[2]), 2), round(float(n[1]), 2))
        if key not in self._n:
            self._n[key] = len(self.n)
            self.n.append(list(key))
        return self._n[key]

    def add(self, v, f, color, hard=38):
        a, b, c = (v[f[:, i]] for i in range(3))
        flat = np.cross(b - a, c - a)
        area = np.linalg.norm(flat, axis=1)
        unit = flat / np.maximum(area, 1e-9)[:, None]
        around = [[] for _ in v]
        for i, g in enumerate(f):
            for p in g:
                around[p].append(i)
        for i, g in enumerate(f):
            if area[i] < 1e-5:
                continue
            middle = v[g].mean(0)
            row, normals = [], []
            for p in g:
                row.append(self.point(v[p], color(v[p], middle, unit[i])))
                normals.append(self.normal(sum(flat[j] for j in around[p] if unit[j] @ unit[i] > math.cos(math.radians(hard)))))
            self.f.append([*row, *normals])

    def write(self, path):
        Path(path).write_text(json.dumps({"name": Path(path).stem, "v": self.v, "c": self.c, "n": self.n, "f": self.f, "info": {"material": "SmoothPlastic"}}, separators=(",", ":")))


def paint(part, mixed):
    """Colour of a far corner: the near surface a little inside the triangle, for common skins seen from outside and averaged."""
    def color(p, middle, n):
        if not mixed:
            return (part.color(p + (middle - p) * 0.15) + part.color(p + (middle - p) * 0.4) + part.color(p + (middle - p) * 0.6)) / 3  # not only the worn or dark rim
        return sum(part.color(p + (middle - p) * t + n * 0.35) for t in (0.2, 0.4, 0.65)) / 3
    return color


def build(name, sources, out):
    if name in DRAWN:
        import kit as k
        import landing2
        ob = getattr(landing2, DRAWN[name])()
        k.export(ob, Path(out) / f"{name}_far.json", {"material": "SmoothPlastic"})
        return
    budget, groups = PLAN[name]
    rng = np.random.default_rng(4)
    pieces = {p: s for p, s in sources.items() if p.startswith(name + "_") and not p.endswith("_far") and not p.startswith(SKIP)}
    parts, result = [], Out()
    for piece, path in pieces.items():
        move = next((a for n, a in AT.items() if piece.startswith(n)), (0, 0, 0))
        if name == "elder_tree" and "leaves" in piece:
            continue
        parts += split(*read(path, move), piece[len(name) + 1 :])
    if name == "elder_tree":
        budget -= storeys(sources, result, 760)
    look_at(parts)
    total = sum(p.seen for p in parts)
    for way, kinds, test, numbers in groups:
        mine = [p for p in parts if p.piece in kinds and test(p.low, p.high)]
        if way != "core":
            parts = [p for p in parts if not any(p is m for m in mine)]
        whole, n = [], 0
        for m in mine:
            whole.append(m.f + n)
            n += len(m.v)
        one = Part(np.concatenate([m.v for m in mine]), np.concatenate([m.c for m in mine]), np.concatenate(whole), "")
        v, f = surface(way, one, numbers)
        dark = one.c.mean(0) * 0.8
        result.add(v, f, (lambda *_: dark) if way == "core" else paint(one, True))
        budget -= len(f)
        print(f"  {way} for {len(mine)} parts, {sum(len(m.f) for m in mine)} -> {len(f)} triangles, {sum(m.seen for m in mine) / total:.2f} of what is seen")
    if name == "elder_tree":
        budget -= stairs(result)
        budget -= trunk(sources, result)
        parts = [p for p in parts if not p.piece.startswith("wood")]
    parts = sorted((p for p in parts if p.seen > total * 0.0004), key=lambda p: -p.seen)[:260]
    for p in parts:
        prepare(p, rng, (2, 4, 6, 8, 12, 16, 22, 30, 42, 60, 85, 120, 170, 240, 340, 480, 640))
    chosen, used = spend(parts, budget)
    for p, (n, _, v, f) in zip(parts, chosen):
        if n:
            result.add(v, f, paint(p, False))
    result.write(Path(out) / f"{name}_far.json")
    print(f"FAR {name:18} {len(result.f):5} of {PLAN[name][0]}, parts {sum(1 for c in chosen if c[0])} of {len(parts)}, wrong area {sum(c[1] for c in chosen) / total:.2f}")


def storeys(sources, result, budget):
    """Crown of the elder tree: every twig one fan, like the meadow trees in far.py."""
    import far
    import quarter_village as q

    notes, real = [], q.f.crown

    def crown(leaves, twigs, at, reach, count, sprays, tones, **more):
        start = len(leaves.points)
        real(leaves, twigs, at, reach, count, sprays, tones, **more)
        dots = np.array([tuple(p) for p in leaves.points[start:]])
        if len(dots):
            a = np.arctan2(dots[:, 1] - at[1], dots[:, 0] - at[0])
            own = np.round((a - more["face"]) / (math.tau / count)).astype(int) % count
            notes.append({"at": tuple(at), "reach": reach, "parts": [dots[own == i] for i in range(count) if (own == i).sum() > 11]})

    class Done(Exception):
        pass

    def stop(*_):
        raise Done

    q.f.crown, cut, q.split_at = crown, q.split_at, stop
    try:
        q.elder_tree(True)
    except Done:
        pass
    q.f.crown, q.split_at = real, cut
    near = far.Near.__new__(far.Near)
    v, c = [], []
    for piece in ("low", "mid", "top"):
        x, y, _ = read(sources[f"elder_tree_leaves_{piece}"])
        v.append(x)
        c.append(y)
    near.v, near.c = np.concatenate(v), np.concatenate(c)
    near.under = np.zeros(len(near.v), bool)
    mesh = far.Mesh()
    far.fans(mesh, near, notes, budget, 0.92, 1.8)
    for f in mesh.f:
        result.f.append([*(result.point(mesh.v[i], mesh.c[i]) for i in f), *(result.normal(mesh.n[i]) for i in f)])
    print("  storeys", len(notes), "fans", sum(len(n["parts"]) for n in notes), "triangles", len(mesh.f))
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    return len(mesh.f)


def trunk(sources, result):
    """Trunk and limbs of the elder tree: closed, melted into one clean skin, then thinned out."""
    sets = [read(sources[f"elder_tree_wood_{piece}"]) for piece in ("low", "high")]
    v, c = np.concatenate([x[0] for x in sets]), np.concatenate([x[1] for x in sets])
    one = Part(v, c, np.concatenate((sets[0][2], sets[1][2] + len(sets[0][0]))))
    ob = mesh_of(one.v, one.f)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.011)
    bmesh.ops.holes_fill(bm, edges=bm.edges, sides=0)
    bm.to_mesh(ob.data)
    bm.free()
    m = ob.modifiers.new("skin", "REMESH")
    m.mode, m.voxel_size = "VOXEL", 0.5
    v, f = baked(ob)
    bpy.data.objects.remove(ob)
    skin = max(split(v, np.zeros_like(v), f, ""), key=lambda p: len(p.f))
    v, f = next(fewer(skin.v, skin.f, (WOOD,)))
    result.add(v, f, paint(one, False), 50)
    return len(f)


def stairs(result, steps=24):
    """The way up the elder tree: treads as one band, its outer edge as another."""
    import quarter_village as q

    path = np.array([tuple(p) for p in q.tree_way()])
    far = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))))
    line = np.stack([np.interp(np.linspace(0, far[-1], steps + 1), far, path[:, i]) for i in range(3)], 1)
    v, f = [], []
    for p, ahead in zip(line, np.gradient(line, axis=0)):
        side = np.array((-ahead[1], ahead[0], 0)) / max(np.hypot(ahead[0], ahead[1]), 1e-9)
        side = side if side @ p > 0 else -side
        v += [p - side * 1.7, p + side * 1.7 - (0, 0, 0.3), p + side * 1.8 + (0, 0, 0.9)]
    for i in range(steps):
        for j in (0, 1):
            a = i * 3 + j
            f += [(a, a + 3, a + 4), (a, a + 4, a + 1)]
    wood = np.array((84.0, 68, 56))
    result.add(np.array(v), np.array(f), lambda *_: wood)
    return len(f)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sources = json.loads(Path(args[0]).read_text())
    for name in args[2:] or [*PLAN, *DRAWN]:
        build(name, sources, args[1])
