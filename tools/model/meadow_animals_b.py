"""Animals of Bubble Meadow, second half: glubbin, hummbo, noctulip, pearlo, solmellow. One skinned mesh per species.

  blender -b --factory-startup --python tools/model/meadow_animals_b.py -- OUT_DIR [glubbin hummbo ...] [quick]

Writes per species <species>_skin.json (and <species>_glow_skin.json, same bones), world/rigs/<species>.json and pictures:
  <species>_look.png   clay above, colour below, seen from the slant, the side and the front
  <species>_poses.png  rest, curious, shy, step (real skinning), from two sides
  outline.png          all species as black shapes (every run: the species of that run)

How it works. A species is a list of `Part`s in Blender axes (front -Y, up Z, its own left +X). `flesh` turns a distance field into
even triangles of a wished size (own remesher: long edges split, short ones collapsed, then pulled back onto the field), so joints,
lips and lids get small triangles and the belly large ones. Everything else (fins, feathers, toes, fur) is swept and starts inside
the flesh. Weights: every point belongs to groups (trunk, limb ...) by its distance to their fields and is shared between the
bones of a group by soft planes through the joints.

Rig file: joints and angles are in ROBLOX axes (right +X, up +Y, front -Z). All bones are unturned at bind time, so
  bone.Transform = CFrame.Angles(math.rad(rx), math.rad(ry), math.rad(rz))
gives the pose. +rx lifts what lies in front of the joint, +ry turns the front to the animal's own left, +rz leans the top to its left.
`root_move` is a shift of the root bone in studs for that pose.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.kdtree import KDTree

sys.path.append(str(Path(__file__).parent))
import kit as k
import species as s
from species import blend, both, chain, cone, cut, ell, flat, step, su, sx, turned

A = np.array
ROOT = Path(__file__).resolve().parents[2]
SHADE = (0.45, 0.42, 0.5)


def hexa(code):
    return tuple(int(code[i : i + 2], 16) / 255 for i in (0, 2, 4))


def unit(v):
    v = A(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def bumps(p, scale, seed=0.0):
    """Soft noise, about -1..1, one value per point."""
    return A([noise.noise(Vector(q) * scale + Vector((seed, seed * 1.7, seed * 0.3))) for q in p]) * 1.6


# Parts ------------------------------------------------------------------------------------------------------------------------


class Part:
    def __init__(self, v, f, n, c, w=None, lit=True):
        self.v, self.f, self.n, self.c, self.w, self.lit = A(v, float), [tuple(int(i) for i in q) for q in f], A(n, float), A(c, float), w, lit

    def mirrored(self, rig):
        flip = A((-1, 1, 1))
        return Part(self.v * flip, [q[::-1] for q in self.f], self.n * flip, self.c, self.w[:, rig.swap], self.lit)


def together(parts):
    v, f, n, c, w, lit, first = [], [], [], [], [], [], 0
    for q in parts:
        v.append(q.v)
        n.append(q.n)
        c.append(q.c)
        w.append(q.w)
        lit.append(np.full(len(q.v), q.lit))
        for face in q.f:
            face = [i + first for i in face]
            f += [(face[0], face[i], face[i + 1]) for i in range(1, len(face) - 1)]
        first += len(q.v)
    whole = Part(np.concatenate(v), f, unit(np.concatenate(n)), np.concatenate(c), np.concatenate(w))
    whole.lit = np.concatenate(lit)
    flat_ones = A([np.linalg.norm(np.cross(whole.v[b] - whole.v[a], whole.v[c] - whole.v[a])) for a, b, c in whole.f])
    whole.f = [q for q, area in zip(whole.f, flat_ones) if area > 1e-7]
    return whole


class Rig:
    """rows: (name, parent, joint in Blender axes, purpose); a row that ends in _l brings its mirror image _r."""

    def __init__(self, rows):
        self.rows = []
        for name, parent, joint, purpose in rows:
            self.rows.append((name, parent, tuple(joint), purpose))
            if name.endswith("_l"):
                self.rows.append((name[:-2] + "_r", parent[:-2] + "_r" if parent.endswith("_l") else parent, (-joint[0], *joint[1:]), purpose))
        self.names = [r[0] for r in self.rows]
        self.at = {n: i for i, n in enumerate(self.names)}
        self.joint = {r[0]: A(r[2], float) for r in self.rows}
        self.parent = [self.at[r[1]] if r[1] else -1 for r in self.rows]
        other = lambda n: n[:-2] + ("_r" if n.endswith("_l") else "_l") if n[-2:] in ("_l", "_r") else n
        self.swap = [self.at[other(n)] for n in self.names]
        assert len(self.names) <= 28, len(self.names)

    def only(self, name, count):
        w = np.zeros((count, len(self.names)))
        w[:, self.at[name]] = 1
        return w

    def along(self, p, names, cuts):
        """Shares points between the bones `names`; cuts[i] = (point, direction, half width) is the soft plane before names[i + 1]."""
        w, rest = np.zeros((len(p), len(self.names))), np.ones(len(p))
        for i, name in enumerate(names):
            go = 0.0
            if i < len(cuts):
                at, way, soft = cuts[i]
                go = step((p - A(at, float)) @ unit(way), -soft, soft)
            w[:, self.at[name]] += rest * (1 - go)
            rest = rest * go
        return w

    def limb(self, p, names, soft, ends=None):
        """Bones that follow each other; every plane halves the angle at its joint."""
        joints = [self.joint[n] for n in names] + ([A(ends, float)] if ends is not None else [])
        cuts = []
        for i in range(1, len(names)):
            way = unit(joints[i] - joints[i - 1])
            if i + 1 < len(joints):
                way = way + unit(joints[i + 1] - joints[i])
            cuts.append((joints[i], way, soft[i - 1] if isinstance(soft, (tuple, list)) else soft))
        return self.along(p, names, cuts)


def share(groups, soft):
    """groups: (distance to the field of the group, its weights)."""
    d = np.stack([g[0] for g in groups], axis=1)
    m = np.exp(-(d - d.min(axis=1, keepdims=True)) / soft)
    m /= m.sum(axis=1, keepdims=True)
    return sum(m[:, i : i + 1] * g[1] for i, g in enumerate(groups))


# Flesh: distance field -> triangles of a wished size ---------------------------------------------------------------------------


def settle(sdf, p, times=3, reach=0.06):
    for _ in range(times):
        p = p - np.clip(sdf(p), -reach, reach)[:, None] * s.slope(sdf, p) * 0.9
    return p


def remesh(bm, sdf, size, rounds, reach):
    pin = bm.verts.layers.int["pin"]
    for turn in range(rounds):
        co = lambda: A([v.co[:] for v in bm.verts])

        def measure():
            bm.verts.index_update()
            p = co()
            ends = A([(e.verts[0].index, e.verts[1].index) for e in bm.edges])
            return np.linalg.norm(p[ends[:, 0]] - p[ends[:, 1]], axis=1) / size((p[ends[:, 0]] + p[ends[:, 1]]) / 2)

        ratio = measure()
        for e in [e for e, r in zip(list(bm.edges), ratio) if r > 1.38]:
            bmesh.utils.edge_split(e, e.verts[0], 0.5)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        for _ in range(12 if turn == 0 else 3):
            ratio = measure()
            order = np.argsort(ratio)
            edges, touched, target = list(bm.edges), set(), {}
            limit = size(co())
            for i in order:
                if ratio[i] > 0.74:
                    break
                a, b = edges[i].verts
                if a in touched or b in touched or (a[pin] and b[pin]):
                    continue
                if a[pin]:
                    a, b = b, a
                na, nb = {e.other_vert(a) for e in a.link_edges}, {e.other_vert(b) for e in b.link_edges}
                if len(na & nb) != 2 or len(na | nb) > 11:
                    continue
                middle = b.co.copy() if b[pin] else (a.co + b.co) / 2
                if max((v.co - middle).length for v in na | nb) > 1.45 * limit[a.index]:
                    continue
                good = True
                for f in {*a.link_faces, *b.link_faces}:
                    if a in f.verts and b in f.verts:
                        continue
                    q = [middle if v in (a, b) else v.co for v in f.verts]
                    if (q[1] - q[0]).cross(q[2] - q[0]).normalized().dot(f.normal) < 0.35:
                        good = False
                        break
                if good:
                    touched |= na | nb | {a, b}
                    target[a] = b
                    b.co = middle
            if not target:
                break
            bmesh.ops.weld_verts(bm, targetmap=target)
            bm.normal_update()
        for e in list(bm.edges):
            if not e.is_valid or len(e.link_faces) != 2 or e.calc_face_angle(0) > 0.75:
                continue
            a, b = e.verts
            c, d = (next(v for v in f.verts if v not in (a, b)) for f in e.link_faces)
            va, vb, vc, vd = (len(v.link_edges) for v in (a, b, c, d))
            if abs(va - 6) + abs(vb - 6) + abs(vc - 6) + abs(vd - 6) <= abs(va - 7) + abs(vb - 7) + abs(vc - 5) + abs(vd - 5) or va < 5 or vb < 5:
                continue
            if any(x.other_vert(c) is d for x in c.link_edges) or (c.co - d.co).length > 1.5 * (a.co - b.co).length:
                continue
            bmesh.utils.edge_rotate(e, True)
        bm.verts.index_update()
        p = co()
        ends = A([(e.verts[0].index, e.verts[1].index) for e in bm.edges])
        total, count = np.zeros_like(p), np.zeros(len(p))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(total, ends[:, a], p[ends[:, b]])
            np.add.at(count, ends[:, a], 1)
        way = total / np.maximum(count, 1)[:, None] - p
        n = s.slope(sdf, p)
        p = settle(sdf, p + (way - n * (way * n).sum(axis=1, keepdims=True)) * 0.6, 2, reach)
        for v, q in zip(bm.verts, p):
            if not v[pin]:
                v.co = q
        bm.normal_update()


def pieces_of(count, ends):
    up = list(range(count))

    def top(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i

    for a, b in ends:
        up[top(a)] = top(b)
    return len({top(i) for i in range(count)})


def thickness(sdf, p, low, pitch=0.05):
    """Look-up of the thickness of the body near a point: thin limbs and tips get small triangles and are never eaten."""
    n, r, good, last, before = s.slope(sdf, p), np.full(len(p), 0.03), np.ones(len(p), bool), np.zeros(len(p)), 0.0
    for t in (0.03, 0.045, 0.06, 0.08, 0.1, 0.125, 0.15, 0.2):  # inwards until the field turns round: the middle of the limb
        now = sdf(p - n * t)
        good &= now < last - 0.3 * (t - before)
        r, last, before = np.where(good, t, r), now, t
    origin = p.min(axis=0) - pitch * 3
    shape = tuple(((p.max(axis=0) - origin) / pitch).astype(int) + 4)
    grid = np.full(shape, 0.2)
    i = ((p - origin) / pitch).astype(int)
    np.minimum.at(grid, tuple(i.T), r)
    for axis in range(3):
        grid = np.minimum(grid, np.minimum(np.roll(grid, 1, axis), np.roll(grid, -1, axis)))

    def look(q):
        j = np.clip(((q - origin) / pitch).astype(int), 0, A(shape) - 1)
        return grid[tuple(j.T)]
    return look


def tips(p, n, ball=0.12, sharp=0.21, apart=0.08):
    """Points on the ends of limbs, on lips and thin edges. The remesher never moves them, so that nothing gets shorter."""
    tree = KDTree(len(p))
    for i, q in enumerate(p):
        tree.insert(q, i)
    tree.balance()
    bend = A([-(np.mean([p[j] for _, j, _ in tree.find_range(q, ball)], axis=0) - q) @ m / ball for q, m in zip(p, n)])
    chosen, taken = [], np.zeros(len(p), bool)
    for i in np.argsort(-bend):
        if bend[i] < sharp:
            break
        if not taken[i]:
            chosen.append(i)
            taken[[j for _, j, _ in tree.find_range(p[i], apart)]] = True
    return chosen


def flesh(sdf, region, triangles, paint, weigh, spots=(), cell=0.03, base=0.13, soften=3, normal_reach=0.02, slim=1.25, sharp=0.2):
    """spots: (point, radius, size relative to the rest); both sides of the body get them."""
    low, high = s.auto_box(sdf, *region, 0.1)
    v, f = s.skin(sdf, low, high, cell)
    ob = s.mesh_object("Flesh", v, f)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bpy.data.objects.remove(ob)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    # crumbs that the field throws off are not part of the animal
    left, islands = set(bm.verts), []
    while left:
        todo, seen = [left.pop()], set()
        while todo:
            v0 = todo.pop()
            seen.add(v0)
            for e in v0.link_edges:
                o = e.other_vert(v0)
                if o in left:
                    left.discard(o)
                    todo.append(o)
        islands.append(seen)
    big = max(islands, key=len)
    bmesh.ops.delete(bm, geom=[q for i in islands if i is not big for q in i], context="VERTS")
    if len(islands) > 1:
        print("   crumbs removed", len(islands) - 1)
    scale = [base]
    dense = A([v.co[:] for v in bm.verts])
    thick = thickness(sdf, dense, low)
    pin = bm.verts.layers.int.new("pin")
    ends = list(bm.verts)
    pins = tips(dense, s.slope(sdf, dense), sharp=sharp)
    for i in pins:
        ends[i][pin] = 1
    print("   dense", len(dense), "points,", len(pins), "tips kept")

    def size(p):
        d = np.ones(len(p))
        for at, reach, fine in spots:
            near = 1 - step(np.linalg.norm(both(p) - A(at, float), axis=1), reach * 0.7, reach * 1.35)
            d = np.minimum(d, 1 - near * (1 - fine))
        return np.minimum(d * base, np.maximum(thick(p) * slim, base * 0.35)) * scale[0] / base

    span = lambda: [round(float(q), 2) for q in A([v.co[:] for v in bm.verts]).max(axis=0)]
    was = span()
    remesh(bm, sdf, size, 6, cell * 1.5)
    print("   reach before and after", was, span())
    for _ in range(5):
        have = len(bm.faces)
        if triangles * 0.93 < have <= triangles:
            break
        scale[0] *= math.sqrt(have / triangles / 0.965)
        remesh(bm, sdf, size, 3, cell * 1.5)
    bm.verts.index_update()
    p = settle(sdf, A([v.co[:] for v in bm.verts]), 3, cell)
    faces = [tuple(v.index for v in q.verts) for q in bm.faces]
    ends = A([(e.verts[0].index, e.verts[1].index) for e in bm.edges])
    bm.free()
    n = s.slope(sdf, p, normal_reach)
    w = weigh(p)
    count = np.bincount(ends.ravel(), minlength=len(p))[:, None]
    for _ in range(soften):
        total = np.zeros_like(w)
        np.add.at(total, ends[:, 0], w[ends[:, 1]])
        np.add.at(total, ends[:, 1], w[ends[:, 0]])
        w = w * 0.5 + total / np.maximum(count, 1) * 0.5
    pinched = pieces_of(len(p), ends)
    print("   flesh", len(faces), "triangles, size", round(scale[0], 3), "genus", (2 * pinched - len(p) + len(ends) - len(faces)) / 2, "PINCHED INTO %d" % pinched if pinched > 1 else "")
    return Part(p, faces, n, np.clip(paint(p, n), 0, 1), w)


# Swept and folded pieces ------------------------------------------------------------------------------------------------------


def horn(points, side, sides, steps, paint, weigh, cap=False, lit=True):
    """Tapering form along (x, y, z, half width, half thickness); closed to a point, open where it starts inside the flesh."""
    path = [A(q) for q in k.curve(points, steps)]
    v, n, f = [], [], []
    for i, q in enumerate(path[:-1]):
        ahead = unit(path[i + 1][:3] - path[max(i - 1, 0)][:3])
        across = unit(A(side, float) - ahead * (ahead @ A(side, float)))
        up = np.cross(across, ahead)
        for j in range(sides):
            a = j / sides * math.tau
            v.append(q[:3] + across * math.cos(a) * q[3] + up * math.sin(a) * q[4])
            n.append(across * math.cos(a) / max(q[3], 0.01) + up * math.sin(a) / max(q[4], 0.01))
    v.append(path[-1][:3])
    n.append(unit(path[-1][:3] - path[-2][:3]) * 10)
    rows = len(path) - 1
    for i in range(rows - 1):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            f.append((a, a + sides, b + sides, b))
    f += [((rows - 1) * sides + j, len(v) - 1, (rows - 1) * sides + (j + 1) % sides) for j in range(sides)]
    if cap:
        f.append(tuple(range(sides)))
    v, n = A(v), unit(A(n))
    return outward(Part(v, f, n, np.clip(paint(v, n), 0, 1), weigh(v), lit))


def outward(part):
    """Turns faces so that they agree with the normals."""
    f = []
    for q in part.f:
        a, b, c = part.v[q[0]], part.v[q[1]], part.v[q[2]]
        f.append(q if np.cross(b - a, c - a) @ (part.n[q[0]] + part.n[q[1]] + part.n[q[2]]) > 0 else q[::-1])
    part.f = f
    return part


def sheet(grid, thick, paint, weigh, rim=(True, True, True, True), lit=True):
    """Skin or leaf from a grid of points (rows, columns, 3). thick: half thickness per point. rim: closes first row, last row, first
    column, last column."""
    grid = A(grid, float)
    rows, columns = grid.shape[:2]
    thick = np.broadcast_to(A(thick, float), (rows, columns))
    n = unit(np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1)))
    v = np.concatenate([(grid + n * thick[..., None]).reshape(-1, 3), (grid - n * thick[..., None]).reshape(-1, 3)])
    m, size, f = np.concatenate([n.reshape(-1, 3), -n.reshape(-1, 3)]), rows * columns, []
    at = lambda r, c: r * columns + c
    for r in range(rows - 1):
        for c in range(columns - 1):
            q = (at(r, c), at(r + 1, c), at(r + 1, c + 1), at(r, c + 1))
            f += [q, tuple(i + size for i in q[::-1])]
    edges = [[at(0, c) for c in range(columns)], [at(rows - 1, c) for c in range(columns)][::-1], [at(r, 0) for r in range(rows)][::-1], [at(r, columns - 1) for r in range(rows)]]
    for wanted, line in zip(rim, edges):
        if wanted:
            f += [(a, b, b + size, a + size) for a, b in zip(line, line[1:])]
    side = np.concatenate([np.ones(size), -np.ones(size)])
    return Part(v, f, m, np.clip(paint(v, m, side), 0, 1), weigh(v), lit)


def tuft(at, out, way, long, wide, colors, weigh, lift=0.35, curl=0.25, sink=0.05, soft=0.6):
    """One broad tongue of fur: ridge on top, closed below, tip bent back to the body."""
    at, out = A(at, float), unit(out)
    way = unit(A(way, float) - out * (A(way, float) @ out))
    side = np.cross(way, out)
    base = at - out * sink
    mid = at + way * long * 0.42 + out * long * lift * 0.5
    tip = at + way * long + out * long * (lift * 0.75 - curl * 0.5)
    high = wide * 0.3
    v = [base - side * wide * 0.38, base + side * wide * 0.38, base + out * (sink + high * 0.7), mid - side * wide * 0.5, mid + side * wide * 0.5, mid + out * high, tip]
    f = [(0, 2, 5, 3), (2, 1, 4, 5), (3, 5, 6), (5, 4, 6), (0, 3, 4, 1), (3, 6, 4)]
    n = [out * soft - side, out * soft + side, out, out * soft * 1.3 - side, out * soft * 1.3 + side, out + way * 0.2, out * 0.8 + way]
    v = A(v)
    c = blend(colors[0], colors[1], A([0, 0, 0.1, 0.45, 0.45, 0.6, 1.0]))
    return outward_convex(Part(v, f, unit(A(n)), c, weigh(v)))


def outward_convex(part):
    middle = part.v.mean(axis=0)
    f = []
    for q in part.f:
        a, b, c = part.v[q[0]], part.v[q[1]], part.v[q[2]]
        f.append(q if np.cross(b - a, c - a) @ ((a + b + c) / 3 - middle) > 0 else q[::-1])
    part.f = f
    return part


def eye(rig, bone, at, out, r, colors, pupil=None, rings=(0.62, 1.0, 1.35, 1.62), sides=12, glint=True, up=(0, 0, 1), lidded=False, shine=(-0.12, 0.62)):
    """Round cap that looks along `out`. colors: (pupil, iris, rim). pupil(angle) = opening angle of the pupil in radians; without it the
    eye is one dark pearl that gets a little warmer towards the bottom. One dull edge of light at the top, nothing else."""
    out = unit(out)
    x = unit(np.cross(A(up, float), out))
    y = np.cross(out, x)
    dirs = lambda a, t: out * math.cos(t) + (x * math.cos(a) + y * math.sin(a)) * math.sin(t)
    v, c, f = [out], [colors[0]], []

    def ring(size, color):
        first = len(v)
        for j in range(sides):
            a = j / sides * math.tau
            t = size(a) if callable(size) else size
            v.append(dirs(a, t))
            c.append(color(a) if callable(color) else color)
        return first

    def join(a, b):
        f.extend((a + j, b + j, b + (j + 1) % sides, a + (j + 1) % sides) for j in range(sides))

    dark = A(colors[0], float)
    if pupil:
        a = ring(pupil, colors[0])
        f += [(0, a + j, a + (j + 1) % sides) for j in range(sides)]
        b = ring(lambda q: pupil(q) + 0.03, colors[1])
        join(a, b)
        d = ring(rings[1], lambda q: A(colors[1]) * (0.8 - 0.25 * math.sin(q)))
        join(b, d)
    else:
        warm = lambda t: lambda q: dark + (A(colors[1]) - dark) * max(-math.sin(q), 0) * t
        a = ring(rings[0], warm(0.35))
        f += [(0, a + j, a + (j + 1) % sides) for j in range(sides)]
        d = ring(rings[1], warm(0.9))
        join(a, d)
    if not lidded:  # the part that a socket would hide
        e = ring(rings[2], colors[2])
        join(d, e)
        join(e, ring(rings[3], colors[2]))
    n = A(v)
    parts = [outward(Part(A(at, float) + n * r, f, n, c, rig.only(bone, len(n)), False))]
    if glint:
        way = unit(out + y * shine[1] + x * shine[0])
        gx = unit(np.cross(y, way))
        gy = np.cross(way, gx)
        spot = [unit(way + gx * math.cos(q) * 0.2 + gy * math.sin(q) * 0.1) for q in (i / 6 * math.tau for i in range(6))]
        spot = A(spot)
        parts.append(outward(Part(A(at, float) + spot * r * 1.02, [tuple(range(6))], spot, np.tile(A(k.rgb(150, 160, 156)), (6, 1)), rig.only(bone, 6), False)))
    return parts


def socket(rig, bone, at, out, r, colors, sides=12, crest=1.13, opening=1.12, up=(0, 0, 1), heavy=0.0):
    """Skin around an eye: a rounded roll that starts on the eyeball and sinks into the head. heavy: the upper part hangs lower."""
    out = unit(out)
    x = unit(np.cross(A(up, float), out))
    y = np.cross(out, x)
    v, n, c, f = [], [], [], []
    for i, (t, size, lean, tone) in enumerate(((opening, 0.985, 0.2, 0.0), (opening + 0.16, crest, 0.75, 0.4), (opening + 0.46, crest * 0.985, 1.5, 0.8), (opening + 0.85, 0.9, 1.9, 1.0))):
        for j in range(sides):
            a = j / sides * math.tau
            close = t - heavy * max(math.sin(a), 0) ** 1.5 * (1 - i / 3.5)
            d = lambda q: out * math.cos(q) + (x * math.cos(a) + y * math.sin(a)) * math.sin(q)
            v.append(A(at, float) + d(close) * r * size)
            n.append(d(lean))
            c.append(A(colors[0]) + (A(colors[1]) - A(colors[0])) * tone)
            if i:
                b = (i - 1) * sides
                k2 = (j + 1) % sides
                f.append((b + j, b + sides + j, b + sides + k2, b + k2))
    return outward(Part(v, f, unit(A(n)), c, rig.only(bone, len(v))))


def surface(sdf, start, way, far=3.0):
    """First point of the body on the way from `start`, and its normal."""
    way, at = unit(way), A(start, float)
    for _ in range(160):
        d = float(sdf(at[None])[0])
        if d < 0.002:
            break
        at = at + way * max(d * 0.7, 0.003)
    return at, s.slope(sdf, at[None], 0.02)[0]


def tint(color):
    return lambda p, n, *_: np.tile(A(color, float), (len(p), 1))


# Finish, pose, export, pictures -----------------------------------------------------------------------------------------------


def to_object(part, name="Animal", v=None, n=None, colors=None):
    ob = s.mesh_object(name, part.v if v is None else v, part.f)
    k._paint(ob, [tuple(c) for c in (part.c if colors is None else colors)])
    s.write_normals(ob, part.n if n is None else n)
    s.smooth_normals(ob)
    return ob


def light_up(whole, shade=0.5, reach=None):
    ob = to_object(whole)
    k.finish(ob, shade=shade, shade_color=SHADE, light=0.05, ground=0, reach=reach, mottled=0.06, smooth_angle=180)
    lit = A([d.color[:3] for d in ob.data.color_attributes["Col"].data])
    whole.c = np.where(whole.lit[:, None], lit, whole.c)
    bpy.data.objects.remove(ob)
    return whole


ROBLOX = A(((-1, 0, 0), (0, 0, 1), (0, 1, 0)), float)  # Blender -> Roblox, a pure turn


def angles(rx, ry, rz):
    x, y, z = (Matrix.Rotation(math.radians(a), 3, q) for a, q in ((rx, "X"), (ry, "Y"), (rz, "Z")))
    return A(x @ y @ z)


def euler(m):
    """The three angles of CFrame.Angles for a turn in Roblox axes."""
    return [round(math.degrees(a), 1) for a in (math.atan2(-m[1][2], m[2][2]), math.asin(max(min(m[0][2], 1), -1)), math.atan2(-m[0][1], m[0][0]))]


def about(axis, degrees):
    """Turn around an axis given in Blender axes, as Roblox angles."""
    return euler(A(Matrix.Rotation(math.radians(degrees), 3, Vector(ROBLOX @ unit(axis)))))


def aim(start, goal, much=1.0):
    """Turn that brings direction `start` to `goal` (Blender axes)."""
    q = Vector(ROBLOX @ unit(start)).rotation_difference(Vector(ROBLOX @ unit(goal)))
    axis, angle = q.to_axis_angle()
    return euler(A(Matrix.Rotation(angle * much, 3, axis)))


def reach(rig, names, end, goals, before=()):
    """Turns for bones that follow each other so that each one points along its goal (Blender axes, seen from the root bone).
    before: turns of the bones above the first one."""
    up = np.eye(3)
    for a in before:
        up = up @ angles(*a)
    joints, pose = [rig.joint[n] for n in names] + [A(end, float)], {}
    for name, a, b, goal in zip(names, joints, joints[1:], goals):
        q = Vector(ROBLOX @ unit(b - a)).rotation_difference(Vector(ROBLOX @ unit(goal)))
        whole = A(q.to_matrix())
        pose[name] = euler(up.T @ whole)
        up = whole
    return pose


def pair(pose):
    """name_l stands for both sides; the other side gets the mirrored turn unless it is given."""
    full = {}
    for name, a in pose.items():
        full[name] = a
        if name.endswith("_l") and name[:-2] + "_r" not in pose:
            full[name[:-2] + "_r"] = [a[0], -a[1], -a[2]]
    return full


def posed(whole, rig, pose, move=(0, 0, 0)):
    """Linear blend skinning in Roblox axes, the way the game does it."""
    v, n = whole.v @ ROBLOX.T, whole.n @ ROBLOX.T
    joints = [ROBLOX @ rig.joint[name] for name in rig.names]
    turns, places = [], []
    for i, name in enumerate(rig.names):
        r, up = angles(*pose.get(name, (0, 0, 0))), rig.parent[i]
        if up < 0:
            turns.append(r)
            places.append(joints[i] + A(move, float))
        else:
            turns.append(turns[up] @ r)
            places.append(places[up] + turns[up] @ (joints[i] - joints[up]))
    out, way = np.zeros_like(v), np.zeros_like(n)
    for i in range(len(joints)):
        w = whole.w[:, i : i + 1]
        out += w * ((v - joints[i]) @ turns[i].T + places[i])
        way += w * (n @ turns[i].T)
    return out @ ROBLOX, unit(way) @ ROBLOX


def tidy_weights(whole):
    w = whole.w.copy()
    small = np.argsort(w, axis=1)[:, :-4]
    np.put_along_axis(w, small, 0, axis=1)
    w[w < 0.02] = 0
    whole.w = w / w.sum(axis=1, keepdims=True)
    return whole


def export(whole, rig, name, folder, info):
    v, n = whole.v @ ROBLOX.T, whole.n @ ROBLOX.T
    keys, normals, index = {}, [], []
    for q in n:
        key = tuple(round(float(x), 2) + 0.0 for x in q)
        if key not in keys:
            keys[key] = len(normals)
            normals.append(list(key))
        index.append(keys[key])
    weights = []
    for row in whole.w:
        got = [[int(i) + 1, round(float(row[i]), 3)] for i in np.argsort(-row)[:4] if row[i] > 0]
        got[0][1] = round(got[0][1] + 1 - sum(q[1] for q in got), 3)
        weights.append(got)
    low, high = v.min(axis=0), v.max(axis=0)
    data = {
        "name": name, "v": [[round(float(x), 3) for x in q] for q in v], "c": [[int(round(float(x) * 255)) for x in q] for q in np.clip(whole.c, 0, 1)], "n": normals,
        "f": [[*q, *(index[i] for i in q)] for q in whole.f],
        "bones": [{"name": b, "parent": rig.parent[i] + 1, "joint": [round(float(x), 3) + 0.0 for x in ROBLOX @ rig.joint[b]]} for i, b in enumerate(rig.names)],
        "w": weights, "info": {**info, "triangles": len(whole.f), "size": [round(float(x), 2) for x in high - low], "low": [round(float(x), 2) for x in low], "high": [round(float(x), 2) for x in high]},
    }
    (folder / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")))
    print("SKIN", name, "triangles", len(whole.f), "points", len(whole.v), "bones", len(rig.names), "size", data["info"]["size"], "low", data["info"]["low"])


def paper(kind):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    tree = m.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.6
    if kind == "clay":
        shader.inputs["Base Color"].default_value = (0.5, 0.47, 0.45, 1)
        return m
    if kind == "black":
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
        shader.inputs["Specular IOR Level"].default_value = 0
        return m
    node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
    node.layer_name = "Col"
    gamma.inputs[1].default_value = 2.2
    tree.links.new(node.outputs[0], gamma.inputs[0])
    if kind == "glow":
        tree.links.new(gamma.outputs[0], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 1.6
        shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    else:
        tree.links.new(gamma.outputs[0], shader.inputs["Base Color"])
    return m


def picture(rows, path, cell=520, wide=1.0, night=False, outline=False, lift=0.17, zoom=1.0, middle=None, shift=0):
    """rows of (list of (part, v, n, kind), yaw): every entry is one animal in one cell; all cells share one scale."""
    k.reset()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    sky = world.node_tree.nodes["Background"].inputs
    sky[0].default_value = (1, 1, 1, 1) if outline else (0.05, 0.09, 0.16, 1) if night else (0.62, 0.78, 0.92, 1)
    sky[1].default_value = 1.0 if outline else 0.8
    scene.world = world
    paints, spans = {}, []
    for row in rows:
        for layers, yaw in row:
            for part, v, n, kind in layers:
                spans.append(v if v is not None else part.v)
    p = np.concatenate(spans)
    tall = p[:, 2].max() + 0.0
    reach = max(np.hypot(p[:, 0], p[:, 1]).max() * 2 * 1.04, tall * 1.05) / zoom
    up_step = reach * wide
    for r, row in enumerate(rows):
        for c, (layers, yaw) in enumerate(row):
            turn = Matrix.Rotation(math.radians(yaw), 3, "Z")
            place = A((c * reach, 0, -r * up_step * 1.0))
            for part, v, n, kind in layers:
                v, n = part.v if v is None else v, part.n if n is None else n
                ob = to_object(part, "Cell", v @ A(turn).T + place, n @ A(turn).T)
                ob.data.materials.append(paints.setdefault(kind, paper(kind)))
            if not outline:
                bpy.ops.mesh.primitive_circle_add(vertices=40, radius=reach * 0.49, fill_type="NGON", location=(place[0], 0, place[2]))
                ground = paints.get("ground") or bpy.data.materials.new("ground")
                paints["ground"] = ground
                ground.use_nodes = True
                ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.2, 0.08, 1)
                bpy.context.object.data.materials.append(ground)
    if not outline:
        for energy, color, turn in ((0.5 if night else 3.2, (0.6, 0.75, 1) if night else (1, 0.95, 0.86), (0.75, 0.2, 0.7)),):
            sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
            sun.data.energy, sun.data.angle, sun.data.color, sun.rotation_euler = energy, 0.1, color, turn
            bpy.context.collection.objects.link(sun)
    columns = max(len(r) for r in rows)
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(columns * reach, len(rows) * up_step)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    away = Vector((0, -math.cos(lift), math.sin(lift)))
    at = Vector(((columns - 1) * reach / 2 + shift, 0, -(len(rows) - 1) * up_step / 2 + (tall / 2 if middle is None else middle)))
    camera.location = at + away * 60
    camera.data.clip_end = 200
    camera.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = int(columns * cell), int(len(rows) * cell * wide)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


YAWS = (38, 90, 0)  # slant, side (looks left... to the viewer's left), front


def run(name, folder, quick=False):
    k.reset()
    spec = ANIMALS[name]()
    rig = spec["rig"]
    whole = tidy_weights(light_up(together(spec["parts"]), spec.get("shade", 0.5), spec.get("reach")))
    glow = tidy_weights(together(spec["glow"])) if spec.get("glow") else None
    total = len(whole.f) + (len(glow.f) if glow else 0)
    print("TOTAL", name, total, "of", spec["limit"], "TOO MANY" if total > spec["limit"] else "")
    info = {"species": name, "limit": spec["limit"], "rig": f"world/rigs/{name}.json"}
    export(whole, rig, f"{name}_skin", folder, {**info, "material": "SmoothPlastic"})
    if glow:
        export(glow, rig, f"{name}_glow_skin", folder, {**info, "material": "Neon"})
    poses = {key: pair(pose) for key, pose in spec["poses"].items()}
    moves = {key: spec.get("move", {}).get(key, (0, 0, 0)) for key in poses}
    file = {
        "name": name, "height": spec["height"], "triangles": total,
        "axes": "Roblox: right +X, up +Y, front -Z, ground Y = 0; bone.Transform = CFrame.Angles(rad rx, rad ry, rad rz); +rx lifts what lies in front of the joint, +ry turns the front to the animal's own left (-X), +rz leans the top to its left",
        "meshes": [f"{name}_skin"] + ([f"{name}_glow_skin"] if glow else []),
        "bones": {b: {"parent": r[1] or None, "joint": [round(float(x), 3) + 0.0 for x in ROBLOX @ rig.joint[b]], "for": r[3]} for b, r in zip(rig.names, rig.rows)},
        "poses": {key: {b: [round(x, 1) + 0.0 for x in a] for b, a in pose.items() if any(abs(x) > 0.05 for x in a)} for key, pose in poses.items()},
        "root_move": {key: list(m) for key, m in moves.items()},
        "notes": spec.get("notes", ""),
    }
    for pose in poses.values():
        assert all(b in rig.at for b in pose), [b for b in pose if b not in rig.at]
    target = ROOT / "world" / "rigs"
    target.mkdir(parents=True, exist_ok=True)
    (target / f"{name}.json").write_text(json.dumps(file, indent=1))

    def layers(pose=None, clay=False):
        rows = []
        for part, kind in ((whole, "clay" if clay else "paint"), (glow, "clay" if clay else "glow")):
            if part:
                v, n = posed(part, rig, poses[pose], moves[pose]) if pose else (part.v, part.n)
                rows.append((part, v, n, kind))
        return rows

    for key in poses:
        v, _ = posed(whole, rig, poses[key], moves[key])
        lows = {b: round(float(v[whole.w[:, i] > 0.8, 2].min()), 2) for i, b in enumerate(rig.names) if (whole.w[:, i] > 0.8).any()}
        print("  ", key, "lowest", {b: z for b, z in sorted(lows.items(), key=lambda q: q[1])[:7]}, "top", round(float(v[:, 2].max()), 2))

    wide = spec.get("wide", 0.8)
    picture([[(layers("rest", clay), yaw) for yaw in YAWS] for clay in (True, False)], folder / f"{name}_look.png", 620, wide)
    order = ("rest", "curious", "shy", "step")
    picture([[(layers(pose), yaw) for pose in order] for yaw in (spec.get("yaws", (38, 90)))], folder / f"{name}_poses.png", 500, wide)
    face = spec.get("face", (30, 3.0, 1.0))
    picture([[(layers("rest"), face[0])]], folder / f"{name}_face.png", 760, 0.8, zoom=face[1], middle=face[2], shift=spec.get("shift", 0))
    if spec.get("night"):
        picture([[(layers("curious"), 38), (layers("rest"), 0), (layers("shy"), 38)]], folder / f"{name}_night.png", 520, wide, night=True)
    if not quick:
        picture([[(layers(pose), yaw) for pose in order] for yaw in (0, 180)], folder / f"{name}_poses2.png", 500, wide)
    return [(part, v, n, "black") for part, v, n, _ in layers("rest")]


# GLUBBIN: lies on the ground of ponds and listens. Broad flat head, three pairs of feathered gills, a fin drawn out of the back line. ---

G = {"back": hexa("206A6B"), "belly": hexa("DCD2B4"), "marble": hexa("123E43"), "gill": hexa("D6583C"), "deep": hexa("7C2E2A"), "rim": k.rgb(126, 156, 132), "fin": k.rgb(58, 128, 116), "mouth": k.rgb(50, 32, 36)}
G_BOX = ((-1.3, -2.0, -0.1), (1.3, 2.6, 1.6))
G_EYE = ((0.385, -1.26, 0.955), (0.84, -0.4, 0.36), 0.135)
G_FRONT = ((0.32, -0.42, 0.46), (0.63, -0.32, 0.44), (0.7, -0.58, 0.15), (0.72, -0.66, 0.08))
G_HIND = ((0.28, 0.64, 0.45), (0.62, 0.5, 0.45), (0.7, 0.8, 0.15), (0.73, 0.71, 0.08))
G_SPINE = ((-0.68, 0.74), (-0.2, 0.55), (0.42, 0.48), (0.92, 0.52), (1.36, 0.6), (1.8, 0.7))


def g_mouth(p):
    return 0.715 - 0.32 * p[:, 0] ** 2


def g_trunk(p):
    d = chain(flat(p, 0, 1.22), ((0, -0.8, 0.77, 0.3), (0, -0.42, 0.6, 0.335), (0, 0.1, 0.47, 0.375), (0, 0.55, 0.46, 0.33), (0, 0.95, 0.52, 0.25)))
    tail = chain(flat(p, 0, 0.62), ((0, 0.7, 0.5, 0.3), (0, 1.2, 0.57, 0.28), (0, 1.7, 0.68, 0.2), (0, 2.1, 0.8, 0.09))) * 0.7
    d = su(0.12, d, tail)
    ridge = chain(flat(p, 0, 0.5), ((0, -0.35, 0.89, 0.05), (0, 0.1, 0.85, 0.07), (0, 0.6, 0.8, 0.08), (0, 1.2, 0.86, 0.07), (0, 1.75, 0.89, 0.05))) * 0.6
    d = su(0.16, d, ridge)  # the fin grows out of this
    for y, r in ((-0.12, 0.05), (0.14, 0.055), (0.4, 0.05)):  # ribs, only a hint
        d = su(0.07, d, chain(both(p), ((0.3, y, 0.75, r * 0.6), (0.45, y + 0.04, 0.49, r), (0.32, y + 0.09, 0.23, r * 0.6)), 4))
    return d


def g_head(p):
    q = both(p)
    d = ell(p, (0, -1.08, 0.83), (0.56, 0.52, 0.29))
    d = su(0.14, d, ell(p, (0, -1.4, 0.76), (0.47, 0.32, 0.2)))
    d = su(0.12, d, ell(q, (0.36, -0.86, 0.78), (0.2, 0.26, 0.24)))  # where the gills sit
    d = su(0.1, d, ell(p, (0, -1.25, 0.62), (0.42, 0.42, 0.14)))  # floor of the mouth
    at, out, r = G_EYE
    d = su(0.09, d, np.linalg.norm(q - A(at) + A(out) * 0.08, axis=1) - r * 0.97)
    return d


def g_leg(p, path, thick):
    return chain(both(p), [(*a, r) for a, r in zip(path, thick)], 5)


def g_front(p):
    return g_leg(p, G_FRONT, (0.17, 0.125, 0.1, 0.095))


def g_hind(p):
    return g_leg(p, G_HIND, (0.19, 0.13, 0.1, 0.095))


def g_field(p):
    d = su(0.2, g_trunk(p), g_head(p))
    d = su(0.12, d, g_front(p))
    d = su(0.13, d, g_hind(p))
    slot = np.maximum(np.abs(p[:, 2] - g_mouth(p)) - 0.021, p[:, 1] + 1.02 + 0.25 * p[:, 0] ** 2)
    return cut(0.02, d, slot)


def g_paint(p, n):
    x, y, z = p.T
    spine = np.interp(y, (-1.6, -1.1, -0.7, 0, 0.6, 1.2, 2.2), (0.9, 1.05, 1.0, 0.87, 0.81, 0.86, 0.95))
    low = np.interp(y, (-1.7, -1.0, -0.5, 0.5, 1.2, 2.2), (0.69, 0.6, 0.46, 0.36, 0.38, 0.64))
    b = bumps(p, 2.6, 3)
    c = blend(G["back"], k.rgb(46, 126, 118), step(z - (spine + low) / 2 + 0.1 * b, -0.25, 0.12) * 0.55)
    marble = step(bumps(p * A((1, 0.75, 1)), 3.1, 11) + 0.35 * bumps(p, 6.5, 5), 0.12, 0.42)
    c = blend(c, G["marble"], marble * 0.92)
    c = blend(c, k.rgb(116, 164, 142), step(bumps(p, 4.2, 23), 0.62, 0.85) * (1 - marble) * step(z, low, low + 0.2) * 0.8)
    belly = step(low + 0.07 * b - z, -0.05, 0.12) * step(-n[:, 2], -0.55, 0.0)
    c = blend(c, G["belly"], belly)
    c = blend(c, G["back"], step(y, 0.4, 0.9) * (1 - step(np.abs(x), 0.05, 0.13)) * (z > 0.5))
    limb = np.minimum(g_front(p), g_hind(p)) < np.minimum(g_trunk(p), g_head(p)) - 0.02
    c = blend(c, blend(G["back"], G["marble"], step(b, 0.1, 0.5) * 0.7), limb * step(n[:, 2], -0.5, 0.1) * 0.9)
    c = blend(c, G["belly"], limb * step(-n[:, 2], 0.1, 0.7) * 0.8)
    c = blend(c, k.rgb(170, 154, 112), (1 - step(z, 0.05, 0.17)) * limb * 0.7)
    at, out, r = G_EYE
    c = blend(c, G["rim"], 1 - step(np.linalg.norm(both(p) - A(at), axis=1), r * 1.12, r * 1.5))
    q = p[:, 2] - g_mouth(p)
    c = blend(c, k.rgb(190, 192, 164), step(-y, 0.95, 1.15) * step(-q, -0.01, 0.01))
    c = blend(c, G["back"], step(-y, 0.95, 1.1) * step(q, -0.01, 0.01) * (1 - step(q, 0.06, 0.16)) * 0.6)
    inside = (np.abs(q) < 0.045) * (y < -0.98) * (g_head_solid(p) < -0.06)
    return blend(c, G["mouth"], inside * 1.0)


def g_head_solid(p):
    """The head without mouth and sockets: tells what lies inside the mouth."""
    d = ell(p, (0, -1.08, 0.83), (0.56, 0.52, 0.29))
    d = su(0.14, d, ell(p, (0, -1.4, 0.76), (0.47, 0.32, 0.2)))
    return su(0.1, d, ell(p, (0, -1.25, 0.62), (0.42, 0.42, 0.14)))


# root, bend, tip and the direction in which the feather is broad
G_GILLS = {
    "gill_top": (((0.36, -0.86, 0.92), (0.5, -0.68, 1.34), (0.58, -0.28, 1.84), (0.54, 0.2, 2.2)), (0.35, 0.75, -0.55), 0.38, 0.085),
    "gill_mid": (((0.46, -0.84, 0.84), (0.68, -0.6, 1.06), (0.82, -0.2, 1.32), (0.86, 0.26, 1.46)), (0.1, -0.35, 0.95), 0.33, 0.08),
    "gill_low": (((0.44, -0.84, 0.7), (0.7, -0.62, 0.74), (0.86, -0.26, 0.81), (0.88, 0.14, 0.78)), (0.1, -0.1, 0.95), 0.27, 0.07),
}


def glubbin():
    rig = Rig([
        ("body", "", (0, 0.1, 0.47), "root: breathing, up and down"),
        ("chest", "body", (0, -0.2, 0.53), "front half of the trunk, sideways wave"),
        ("head", "chest", (0, -0.68, 0.74), "listens: tilts and turns"),
        ("jaw", "head", (0, -1.0, 0.68), "lower jaw, negative rx opens"),
        ("hips", "body", (0, 0.42, 0.48), "rear half of the trunk, sideways wave"),
        ("tail_1", "hips", (0, 0.92, 0.52), "tail root with fin"),
        ("tail_2", "tail_1", (0, 1.36, 0.6), "middle of the tail with the highest fin"),
        ("tail_3", "tail_2", (0, 1.8, 0.7), "tip of the tail"),
        ("gill_top_l", "head", G_GILLS["gill_top"][0][0], "upper gill branch: fans when curious"),
        ("gill_mid_l", "head", G_GILLS["gill_mid"][0][0], "middle gill branch"),
        ("gill_low_l", "head", G_GILLS["gill_low"][0][0], "lower gill branch"),
        ("arm_l", "chest", G_FRONT[0], "front leg, shoulder"),
        ("forearm_l", "arm_l", G_FRONT[1], "front leg, elbow"),
        ("hand_l", "forearm_l", G_FRONT[2], "front foot with four fingers"),
        ("leg_l", "hips", G_HIND[0], "hind leg, hip"),
        ("shank_l", "leg_l", G_HIND[1], "hind leg, knee"),
        ("foot_l", "shank_l", G_HIND[2], "hind foot with four toes"),
    ])
    spine = ["head", "chest", "body", "hips", "tail_1", "tail_2", "tail_3"]

    def back(p):
        return rig.along(p, spine, [((0, y, z), (0, 1, 0), soft) for (y, z), soft in zip(G_SPINE, (0.2, 0.22, 0.24, 0.2, 0.2, 0.2))])

    def weigh(p):
        w = back(p)
        jaw = step(-(p[:, 2] - g_mouth(p)), -0.012, 0.012) * step(-p[:, 1], 0.92, 1.16)
        w[:, rig.at["jaw"]] = w[:, rig.at["head"]] * jaw
        w[:, rig.at["head"]] *= 1 - jaw
        left = p[:, 0] > 0
        groups = [(np.minimum(g_trunk(p), g_head(p)), w)]
        for field, bones in ((g_front, ("arm", "forearm", "hand")), (g_hind, ("leg", "shank", "foot"))):
            sides = [rig.limb(p, [f"{b}_{q}" for b in bones], (0.1, 0.07)) for q in "lr"]
            groups.append((field(p), np.where(left[:, None], *sides)))
        return share(groups, 0.05)

    parts = [flesh(g_field, G_BOX, 1430, g_paint, weigh, spots=[((0.22, -1.45, 0.72), 0.42, 0.45), ((0.7, -0.5, 0.26), 0.34, 0.58), ((0.7, 0.7, 0.26), 0.34, 0.58), ((0, 2.08, 0.8), 0.25, 0.55)], cell=0.02, base=0.15)]
    for side in (1, -1):
        parts += eye(rig, "head", A(G_EYE[0]) * (side, 1, 1), A(G_EYE[1]) * (side, 1, 1), G_EYE[2], (k.rgb(16, 17, 19), k.rgb(92, 62, 34), k.rgb(26, 30, 30)), rings=(0.62, 1.3), lidded=True)
        parts.append(socket(rig, "head", A(G_EYE[0]) * (side, 1, 1), A(G_EYE[1]) * (side, 1, 1), G_EYE[2], (G["rim"], G["back"])))

    def toe_paint(p, n):
        return blend(blend(G["back"], G["marble"], 0.35 * np.ones(len(p))), k.rgb(196, 176, 130), step(np.linalg.norm(p[:, :2] - p[0, :2], axis=1), 0.12, 0.36))

    for (ankle, foot), bone, fans in ((G_FRONT[2:], "hand_l", ((-28, 0.27), (4, 0.36), (34, 0.36), (68, 0.27))), (G_HIND[2:], "foot_l", ((-20, 0.28), (12, 0.38), (42, 0.36), (76, 0.27)))):
        for a, long in fans:
            a = math.radians(a)
            way = A((math.sin(a), -math.cos(a), 0))
            b = A((foot[0], foot[1], 0.075))
            pts = [(*(b + way * -0.02), 0.05, 0.045), (*(b + way * long * 0.5 + (0, 0, 0.03)), 0.045, 0.04), (*(b + way * long * 0.88 - (0, 0, 0.028)), 0.05, 0.034), (*(b + way * long - (0, 0, 0.05)), 0.01, 0.01)]
            t = horn(pts, np.cross(way, (0, 0, 1)), 4, 1, toe_paint, lambda p, bone=bone: rig.only(bone, len(p)))
            parts += [t, t.mirrored(rig)]

    # fin: base just under the back line, once around the tail, higher where the tail pushes the water
    stations = []
    for y, high in ((-0.42, 0.0), (-0.2, 0.09), (0.05, 0.17), (0.3, 0.24), (0.55, 0.3), (0.8, 0.38), (1.05, 0.48), (1.3, 0.58), (1.55, 0.62), (1.76, 0.6)):
        top = np.interp(y, (-0.5, 0.0, 0.6, 1.2, 1.75, 2.1), (0.89, 0.85, 0.8, 0.85, 0.87, 0.84))
        stations.append(((0, y, top - 0.09), (0, 0.34, 1), high))
    stations += [((0, 1.86, 0.79), (0, 0.6, 0.8), 0.6), ((0, 1.9, 0.78), (0, 0.95, 0.5), 0.6), ((0, 1.92, 0.77), (0, 1, 0.12), 0.56), ((0, 1.92, 0.75), (0, 0.9, -0.3), 0.5), ((0, 1.9, 0.73), (0, 0.8, -0.75), 0.46), ((0, 1.82, 0.7), (0, 0.45, -0.9), 0.4), ((0, 1.62, 0.64), (0, 0.3, -1), 0.39), ((0, 1.4, 0.53), (0, 0.25, -1), 0.31), ((0, 1.15, 0.47), (0, 0.2, -1), 0.24), ((0, 0.98, 0.42), (0, 0.2, -1), 0.12)]
    grid, thick = [], []
    for t, half in ((0.0, 0.05), (0.45, 0.034), (0.86, 0.026), (1.0, 0.02)):
        row = []
        for i, (at, way, high) in enumerate(stations):
            ragged = 1 + (0.08 if i % 2 else -0.05) * t - (0.3 if i == 6 else 0) * t * t
            q = A(at, float) + unit(way) * (high * ragged * t)
            q[0] = 0.014 * (1 if i % 2 else -1) * t * (1 - t) * 4 + 0.05 * math.sin(i * 0.9) * t * t
            row.append(q)
        grid.append(row)
        thick.append([half] * len(stations))
    count = len(stations)

    def fin_paint(p, n, side):
        t = np.tile(np.repeat((0.0, 0.45, 0.86, 1.0), count), 2)
        ray = np.tile(np.tile(np.arange(count) % 2, 4), 2)
        c = blend(blend(G["back"], G["marble"], ray * 0.6), G["fin"], step(t, 0.0, 0.6))
        c = blend(c, G["back"], (t < 0.1) * 1.0)
        c = blend(c, k.rgb(176, 168, 116), step(t, 0.55, 0.95) * 0.7)
        return blend(c, G["gill"], (t > 0.95) * 0.75)

    parts.append(sheet(grid, thick, fin_paint, back, rim=(False, True, False, False)))

    glow = []
    for key, (path, broad, long, thick) in G_GILLS.items():
        bone = key + "_l"
        far = np.linalg.norm(A(path[-1]) - A(path[0]))

        def feather_paint(p, n, root=A(path[0]), far=far):
            t = np.linalg.norm(p - root, axis=1) / far
            c = blend(G["back"], G["deep"], step(t, 0.02, 0.2))
            return blend(c, G["gill"], step(t, 0.12, 0.45))

        own = lambda p, bone=bone, root=A(path[0]): (lambda go: rig.only("head", len(p)) * (1 - go)[:, None] + rig.only(bone, len(p)) * go[:, None])(step(np.linalg.norm(p - root, axis=1), 0.02, 0.16))
        for side in "lr":
            short = 0.8 if (key, side) == ("gill_mid", "r") else 1.0  # an old bite: this one stayed shorter
            curve = [A(q) for q in k.curve(path, 4)]
            curve = curve[: int(round((len(curve) - 1) * short)) + 1]
            m = len(curve) - 1
            made = [horn([(*q, thick * (1 - 0.72 * i / m), thick * (0.9 - 0.65 * i / m)) for i, q in list(enumerate(curve))[::2] + ([(m, curve[-1])] if m % 2 else [])], broad, 4, 1, feather_paint, own)]
            for i in range(6):
                for way in (-1, 1):
                    t = 0.2 + 0.13 * i + (0.045 if way > 0 else 0)
                    j = min(t * m, m - 1.001)
                    at = curve[int(j)] + (curve[int(j) + 1] - curve[int(j)]) * (j % 1)
                    ahead = unit(curve[int(j) + 1] - curve[int(j)])
                    out = unit(A(broad) - ahead * (A(broad) @ ahead))
                    reach = long * (0.62 + 0.5 * math.sin(math.pi * min(t * 1.05, 1))) * (0.92 + 0.12 * ((i * 7 + (way > 0) * 3) % 3 - 1))
                    drop = np.cross(ahead, out) * 0.12 * reach
                    pts = [(*(at - out * way * 0.02), 0.06, 0.03), (*(at + out * way * reach * 0.72 + ahead * reach * 0.42 + drop), 0.085, 0.028), (*(at + out * way * reach * 0.95 + ahead * reach * 0.85 + drop * 0.6), 0.01, 0.01)]

                    def fringe_paint(p, n, at=at, reach=reach):
                        return blend(blend(G["deep"], G["gill"], step(np.linalg.norm(p - at, axis=1) / reach, 0.0, 0.5)), k.rgb(236, 142, 92), step(np.linalg.norm(p - at, axis=1) / reach, 0.6, 1.1) * 0.8)

                    made.append(horn(pts, ahead, 3, 1, fringe_paint, own))
            off = unit(np.cross(A(path[-1]) - A(path[0]), broad))
            off = off * (1 if off @ A((1, -0.2, 0.3)) > 0 else -1)  # the side that looks away from the body
            pick = list(range(2, m, 2))
            vein = horn([(*(curve[i] + off * (thick * (0.9 - 0.65 * i / m) + 0.004)), 0.034 * (1 - 0.5 * i / m), 0.022) for i in pick] + [(*curve[m], 0.01, 0.01)], broad, 3, 1, tint(k.rgb(255, 138, 70)), own, lit=False)
            parts += made if side == "l" else [q.mirrored(rig) for q in made]
            glow.append(vein if side == "l" else vein.mirrored(rig))

    top, mid, low = (unit(A(G_GILLS[g][0][-1]) - A(G_GILLS[g][0][0])) for g in ("gill_top", "gill_mid", "gill_low"))
    poses = {
        "rest": {"chest": [0, 5, 0], "head": [3, 8, 6], "hips": [0, 7, 0], "tail_1": [2, 12, 0], "tail_2": [2, 14, 0], "tail_3": [2, 14, 0], "gill_top_l": [0, 0, 0], "arm_l": [0, -8, 0], "leg_l": [0, 6, 0]},
        "curious": {
            "body": [3, 0, 0], "chest": [6, 0, 0], "head": [8, -6, 16], "jaw": [-13, 0, 0], "hips": [-2, -5, 0], "tail_1": [4, -9, 0], "tail_2": [6, -12, 0], "tail_3": [8, -14, 0],
            "gill_top_l": aim(top, (0.42, -0.1, 1)), "gill_mid_l": aim(mid, (0.95, -0.1, 0.72)), "gill_low_l": aim(low, (1, -0.15, 0.1)), "arm_l": [0, 0, 4], "forearm_l": [0, 0, -4],
        },
        "shy": {
            "chest": [-3, -7, 0], "head": [-5, -10, 0], "hips": [0, 12, 0], "tail_1": [0, 22, 0], "tail_2": [0, 26, 0], "tail_3": [0, 28, 0],
            "gill_top_l": aim(top, (0.02, 0.95, 0.24)), "gill_mid_l": aim(mid, (0.12, 1, 0.12)), "gill_low_l": aim(low, (0.12, 1, -0.02)),
            "arm_l": [0, 26, -20], "forearm_l": [0, 6, 4], "hand_l": [0, -20, 16], "leg_l": [0, -14, -20], "shank_l": [0, 0, 4], "foot_l": [0, 0, 16],
        },
        "step": {
            "chest": [0, 12, 0], "head": [2, -14, 0], "hips": [0, -13, 0], "tail_1": [0, -10, 0], "tail_2": [0, 12, 0], "tail_3": [0, 18, 0],
            "arm_l": [0, 30, 0], "forearm_l": [0, 6, 0], "hand_l": [0, -20, 0], "arm_r": [0, 24, 0], "forearm_r": [0, 8, 0], "hand_r": [0, -12, 0],
            "leg_l": [0, -26, 0], "shank_l": [0, -6, 0], "foot_l": [0, 16, 0], "leg_r": [0, -28, 0], "shank_r": [0, -4, 0], "foot_r": [0, 16, 0],
            "gill_top_l": aim(top, (0.3, 0.9, 0.8), 0.6), "gill_mid_l": aim(mid, (0.6, 1, 0.3), 0.6),
        },
    }
    return {"rig": rig, "parts": parts, "glow": glow, "limit": 3300, "height": 2.3, "poses": poses, "move": {"shy": (0, -0.12, 0.05)}, "wide": 0.72, "face": (30, 2.6, 0.95), "shift": 0.5}


# HUMMBO: hangs in the air like a heavy drum and hums. Small furry front, a belly of horn plates with singing skin between them. --------

H = {"plate": hexa("B87F2C"), "dark": hexa("3A2A20"), "fur": hexa("7F5A2A"), "skin": hexa("E8743A"), "pale": k.rgb(214, 176, 104), "crease": k.rgb(104, 50, 30), "wing": k.rgb(176, 160, 116), "glow": k.rgb(255, 142, 62)}
H_BOX = ((-1.0, -1.1, -0.1), (1.0, 1.4, 2.2))
H_BELLY = ((0, 0.16, 1.4, 0.15), (0, 0.33, 1.2, 0.42), (0, 0.45, 0.9, 0.6), (0, 0.42, 0.6, 0.56), (0, 0.28, 0.35, 0.37), (0, 0.1, 0.2, 0.1))
H_LINE = [A(q) for q in k.curve(H_BELLY, 8)]


def h_ring(t):
    """Middle, direction, back direction and radius of the belly at t = 0..1."""
    i = min(t, 0.9999) * (len(H_LINE) - 1)
    a, b = H_LINE[int(i)], H_LINE[int(i) + 1]
    q = a + (b - a) * (i % 1)
    lo, hi = H_LINE[max(int(i) - 1, 0)], H_LINE[min(int(i) + 2, len(H_LINE) - 1)]
    ahead = unit(hi[:3] - lo[:3])
    back = unit(np.cross(ahead, (1, 0, 0)))
    return q[:3], ahead, back if back[1] > 0 else -back, q[3]


def h_skin(t, a, off=0.0):
    """Point and normal on the belly; a = angle from the back."""
    q, ahead, back, r = h_ring(t)
    way = back * math.cos(a) + A((1.06, 0, 0)) * math.sin(a)
    return q + way * (r + off), unit(way)


def h_belly(p):
    d = np.full(len(p), 9.0)
    for i, (a, b) in enumerate(zip(H_LINE, H_LINE[1:])):
        t = (i + 0.5) / (len(H_LINE) - 1)
        swell = 1 if t < 0.16 else 0.97
        d = np.minimum(d, cone(p * A((1 / 1.06, 1, 1)), a[:3], b[:3], a[3] * swell, b[3] * swell))
    line = A(H_LINE)
    d = d - 0.026 * np.cos((p[:, 2] - 0.42) / 0.2 * math.tau) * step(-p[:, 1], -0.35, 0.0) * step(p[:, 2], 0.25, 0.4) * (1 - step(p[:, 2], 1.05, 1.2))  # bellows of the drum
    return d + 0.07 * step(p[:, 1] - np.interp(p[:, 2], line[::-1, 2], line[::-1, 1]), -0.4, -0.05) * (1 - step(p[:, 2], 1.3, 1.5))  # room under the plates


def h_front(p):
    q = both(p)
    d = ell(p, (0, -0.06, 1.55), (0.4, 0.42, 0.36), (0.25, 0, 0))
    head = ell(p, (0, -0.54, 1.56), (0.29, 0.24, 0.25), (-0.2, 0, 0))
    head = su(0.08, head, ell(q, (0.17, -0.6, 1.62), (0.17, 0.15, 0.17)), ell(p, (0, -0.7, 1.43), (0.13, 0.12, 0.13)))
    return su(0.07, d, head)


def h_field(p):
    return su(0.1, h_front(p), h_belly(p))


def h_paint(p, n):
    x, y, z = p.T
    c = blend(H["fur"], H["dark"], step(-y, 0.28, 0.42))
    c = blend(c, H["dark"], step(1.45 - z, 0.0, 0.2) * 0.8)
    face = np.linalg.norm((both(p) - A((0.2, -0.68, 1.65))) / A((0.15, 0.2, 0.15)), axis=1)
    c = blend(c, H["pale"], (1 - step(face, 0.7, 1.35)) * 0.62)  # light field, so that the dark points can be read
    belly = h_belly(p) < h_front(p)
    near = A([np.argmin([np.linalg.norm(q - a[:3]) for a in H_LINE]) for q in p]) / (len(H_LINE) - 1)
    wave = 0.5 + 0.5 * np.cos((z - 0.42) / 0.2 * math.tau)
    skin = blend(H["crease"], H["skin"], step(wave, 0.15, 0.7))
    skin = blend(skin, H["dark"], np.maximum(1 - step(near, 0.08, 0.2), step(y, 0.3, 0.5)))
    return np.where(belly[:, None], skin, c)


H_LEGS = {  # hip, knee, heel, tip
    "front": ((0.2, -0.24, 1.3), (0.4, -0.52, 1.12), (0.34, -0.58, 0.72), (0.27, -0.7, 0.55)),
    "mid": ((0.3, -0.1, 1.28), (0.72, -0.26, 1.1), (0.78, -0.24, 0.6), (0.7, -0.36, 0.42)),
    "hind": ((0.32, 0.08, 1.3), (0.82, 0.14, 1.16), (0.92, 0.26, 0.52), (0.84, 0.2, 0.3)),
}
H_WINGS = {  # root, tip, direction of the chord, width, camber
    "wing_front": ((0.27, -0.05, 1.78), (1.3, -0.3, 2.14), (0.05, 0.85, -0.6), 0.38),
    "wing_hind": ((0.28, 0.16, 1.7), (1.18, 0.62, 1.72), (-0.3, 0.85, -0.65), 0.33),
}


def hummbo():
    rows = [
        ("body", "", (0, 0.0, 1.55), "root: thorax, hovers and sags after every note"),
        ("head", "body", (0, -0.36, 1.56), "small head, tilts while it listens"),
        ("trunk", "head", (0, -0.72, 1.4), "short drinking tube"),
        ("feeler_l", "head", (0.12, -0.6, 1.78), "feeler with a leaf-shaped tip"),
        ("belly_1", "body", (0, 0.2, 1.36), "the drum hangs here and swings after every move"),
        ("belly_2", "belly_1", (0, 0.44, 0.94), "middle of the drum"),
        ("belly_3", "belly_2", (0, 0.38, 0.48), "tip of the drum, curls up when shy"),
        ("wing_front_l", "body", H_WINGS["wing_front"][0], "front wing, beats around the long axis of the body (rz)"),
        ("wing_hind_l", "body", H_WINGS["wing_hind"][0], "hind wing, a third of a beat later"),
    ]
    for key, (hip, knee, *_) in H_LEGS.items():
        rows += [(f"leg_{key}_l", "body", hip, f"{key} leg, hangs in flight"), (f"shin_{key}_l", f"leg_{key}_l", knee, f"{key} leg below the knee")]
    rig = Rig(rows)

    def belly_weights(p):
        return rig.along(p, ["body", "belly_1", "belly_2", "belly_3"], [(rig.joint["belly_1"], (0, 0.5, -0.85), 0.07), (rig.joint["belly_2"], (0, 0.1, -1), 0.2), (rig.joint["belly_3"], (0, -0.4, -1), 0.16)])

    def weigh(p):
        front = rig.along(p, ["body", "head"], [((0, -0.37, 1.56), (0, -1, 0), 0.07)])
        return share([(h_front(p), front), (h_belly(p), belly_weights(p))], 0.05)

    parts = [flesh(h_field, H_BOX, 1060, h_paint, weigh, spots=[((0.18, -0.62, 1.6), 0.25, 0.6)], cell=0.026, base=0.16)]

    # horn plates: each one starts under its neighbour and ends in a worn, slightly lifted edge
    for i, (a, b, open_) in enumerate(((0.08, 0.33, 128), (0.27, 0.49, 142), (0.43, 0.65, 144), (0.59, 0.81, 140), (0.75, 1.0, 130))):
        v, n, c, columns = [], [], [], 11
        stations = ((a, 0.0, 0.94), (a + (b - a) * 0.35, 0.04, 1.0), (a + (b - a) * 0.78, 0.065, 1.0), (b, 0.09, 0.95), (b - 0.005, 0.0, 0.93))
        for row, (t, off, wide) in enumerate(stations):
            for j in range(columns):
                u = j / (columns - 1) * 2 - 1
                angle = math.radians(open_) * u * (wide - (0.06 if row >= 3 else 0))
                chip = 0.05 if (i, j) in ((2, 8), (2, 9)) and row >= 3 else 0.0  # an old chip in the third plate
                keel = 0.045 * max(1 - abs(u) * 5, 0) * (row in (1, 2, 3))
                q, m = h_skin(t - chip - 0.025 * abs(u) ** 2 * (row >= 2), angle, off * (1.1 - 0.45 * abs(u) ** 3) + keel)
                v.append(q)
                n.append(m + h_ring(t)[1] * (-0.35, 0.05, 0.15, 0.7, 1.2)[row])
                tone = blend(blend(H["dark"], H["plate"], A([(0.0, 0.75, 1.0, 1.0, 0.1)[row]])), H["pale"], A([(0, 0, 0.1, 0.6, 0)[row]]))[0]
                spot = noise.noise(Vector((u * 3.3 + i * 5, t * 9, i))) > 0.12 and row in (1, 2)
                tone = blend(tone, H["dark"], A([0.5 * spot + (0.62 if abs(u) < 0.15 and row < 3 else 0)]))[0]
                c.append(tone)
        f = [(r0 * columns + j, r0 * columns + j + 1, (r0 + 1) * columns + j + 1, (r0 + 1) * columns + j) for r0 in range(4) for j in range(columns - 1)]
        v = A(v)
        parts.append(outward(Part(v, f, unit(A(n)), c, belly_weights(v))))

    # four narrow wings: stiff front edge, two veins, a ragged hind edge
    for key, (root, tip, chord, wide) in H_WINGS.items():
        root, tip, bone = A(root), A(tip), key + "_l"
        along = unit(tip - root)
        chord = unit(A(chord) - along * (A(chord) @ along))
        up = unit(np.cross(along, chord))
        up = up if up[2] > 0 else -up
        grid, thick = [], []
        for i, t in enumerate((-0.03, 0.1, 0.26, 0.44, 0.6, 0.76, 0.9, 1.0)):
            w = wide * (0.28 + 1.15 * math.sin(math.pi * min(max(t, 0.02), 1) ** 0.72 * 0.93) ** 0.8 * 0.72) * (0.04 if t == 1 else 0.6 if t == 0.9 else 0.9 if t == 0.76 else 1)
            row = []
            for j, u in enumerate((0.0, 0.14, 0.42, 0.7, 1.0)):
                ragged = (0.05 if i % 2 else -0.03) * (u == 1.0)
                q = root + (tip - root) * t + chord * (w * (u - 0.3) + ragged) + up * (0.1 * math.sin(math.pi * max(t, 0)) + 0.07 * math.sin(math.pi * u) - 0.05 * u)
                row.append(q)
            grid.append(row)
            thick.append([0.034 if t < 0.9 else 0.02, 0.03 if t < 0.5 else 0.02, 0.014, 0.014, 0.01])

        def wing_paint(p, n, side):
            t = np.tile(np.repeat(np.arange(8) / 7, 5), 2)
            j = np.tile(np.tile(np.arange(5), 8), 2)
            c = blend(H["fur"], H["wing"], step(t, 0.0, 0.4))
            c = blend(c, k.rgb(206, 190, 140), (j == 2) * step(t, 0.2, 0.5) * 0.5)
            c = blend(c, H["dark"], ((j == 0) + (j == 1) * 0.45 + (j == 3) * 0.55) * 0.9)
            return blend(c, H["dark"], ((t > 0.9) * 0.3 + (t == 0) * 0.8))

        w = sheet(grid, thick, wing_paint, lambda p, bone=bone: rig.only(bone, len(p)), rim=(False, True, False, False))
        parts += [w, w.mirrored(rig)]

    for key, (hip, knee, heel, tip) in H_LEGS.items():
        hip, knee, heel, tip = (A(q) for q in (hip, knee, heel, tip))
        fat = 1.25 if key == "hind" else 1.0
        path = [(*hip, 0.07, 0.07), (*(hip * 0.45 + knee * 0.55), 0.085, 0.07), (*knee, 0.052, 0.052), (*(knee * 0.55 + heel * 0.45), 0.085 * fat, 0.055), (*heel, 0.045, 0.045), (*((heel + tip) / 2), 0.045, 0.04), (*tip, 0.01, 0.01)]

        def leg_weights(p, key=key, knee=knee, hip=hip, heel=heel):
            return rig.along(p, [f"leg_{key}_l", f"shin_{key}_l"], [(knee, unit(knee - hip) + unit(heel - knee), 0.05)])

        def leg_paint(p, n, knee=knee, heel=heel):
            c = blend(H["dark"], H["fur"], (1 - step(np.linalg.norm(p - (knee * 0.55 + heel * 0.45), axis=1), 0.08, 0.26)) * 0.8)
            return blend(c, H["plate"], (1 - step(np.linalg.norm(p - knee, axis=1), 0.03, 0.11)) * 0.8)

        leg = horn(path, unit(np.cross(heel - knee, knee - hip)) if key != "hind" else (0, 1, 0), 5, 1, leg_paint, leg_weights)
        parts += [leg, leg.mirrored(rig)]

    # eyes: two fields of five dark points, one of them large
    for side in (1, -1):
        for (x, z), size in (((0.0, 0.0), 0.088), ((0.19, 0.1), 0.046), ((0.05, 0.17), 0.042), ((0.24, -0.02), 0.038), ((-0.09, 0.13), 0.034)):
            at, _ = surface(h_field, A((0.13, -0.5, 1.6)) + unit((0.5 + 3.2 * x, -1, 0.1 + 3.2 * z)) * 0.6, -unit((0.5 + 3.2 * x, -1, 0.1 + 3.2 * z)))
            out = s.slope(h_field, at[None], 0.03)[0]
            flip = A((side, 1, 1))
            parts += eye(rig, "head", (at - out * size * 0.35) * flip, out * flip, size, (k.rgb(18, 15, 14), k.rgb(120, 66, 26), H["dark"]), rings=(0.7, 1.45) if size > 0.08 else (0.8, 1.45), sides=10 if size > 0.08 else 6, glint=size > 0.08, lidded=True)

    tube = horn([(0, -0.7, 1.44, 0.07, 0.07), (0, -0.84, 1.33, 0.05, 0.05), (0, -0.87, 1.16, 0.038, 0.038), (0, -0.8, 1.02, 0.05, 0.045), (0, -0.78, 0.99, 0.01, 0.01)], (1, 0, 0), 5, 1, lambda p, n: blend(H["dark"], H["fur"], step(1.2 - p[:, 2], 0, 0.2)), lambda p: rig.only("trunk", len(p)))
    parts.append(tube)
    path = [(0.11, -0.6, 1.74, 0.04, 0.04), (0.17, -0.72, 1.98, 0.03, 0.03), (0.3, -0.84, 2.1, 0.032, 0.03), (0.42, -0.94, 2.13, 0.058, 0.034), (0.54, -1.03, 2.12, 0.046, 0.03), (0.64, -1.1, 2.08, 0.01, 0.01)]
    feeler = horn(path, (0.1, 0.5, 1), 5, 1, lambda p, n: blend(H["dark"], H["plate"], step(p[:, 0], 0.3, 0.42)), lambda p: rig.only("feeler_l", len(p)))
    parts += [feeler, feeler.mirrored(rig)]

    # collar of fur: three layers of broad tongues that run back and down over the shoulders
    for row, (ring_y, long, wide, count, tone) in enumerate(((-0.34, 0.3, 0.16, 15, (H["dark"], k.rgb(168, 126, 70))), (-0.16, 0.36, 0.18, 15, (H["dark"], H["fur"])), (0.04, 0.4, 0.2, 14, (H["fur"], k.rgb(176, 130, 66))))):
        for i in range(count):
            a = math.radians(-150 + 300 * (i + 0.5 * (row % 2)) / (count - 1 + 0.5 * (row % 2)))
            way = A((math.sin(a), 0.0, math.cos(a)))
            at, _ = surface(h_front, A((0, ring_y, 1.55)) + way * 1.0, -way)
            out = s.slope(h_front, at[None], 0.04)[0]
            wild = 1 + 0.18 * math.sin(i * 2.7 + row)
            parts.append(tuft(at, out, (way[0] * 0.25, 1, -0.28), long * wild, wide, tone, lambda p: share([(h_front(p), rig.only("body", len(p)))], 0.05), lift=0.2, curl=0.12))

    glow = []
    for high, reach in ((1.02, 46), (0.82, 50), (0.62, 48), (0.42, 40)):
        v, n, f, columns = [], [], [], 9
        for row, sign in enumerate((-1, 0, 1)):
            for j in range(columns):
                u = j / (columns - 1) * 2 - 1
                a = math.radians(reach) * u
                way = A((math.sin(a), -math.cos(a), 0))
                q, m = surface(h_field, A((0, 0.35, high - 0.07 * u * u + sign * 0.034 * (1 - u * u) + 0.01 * math.sin(u * 2))) + way * 1.3, -way)
                v.append(q + m * (0.012 + 0.03 * (sign == 0) * (1 - u * u) - 0.02 * u * u))
                n.append(m)
        f = [(r0 * columns + j, r0 * columns + j + 1, (r0 + 1) * columns + j + 1, (r0 + 1) * columns + j) for r0 in range(2) for j in range(columns - 1)]
        glow.append(outward(Part(v, f, n, np.tile(A(H["glow"]), (len(v), 1)), belly_weights(A(v)), False)))

    tuck = {"leg_front_l": [30, 0, 20], "shin_front_l": [60, 0, 0], "leg_mid_l": [0, 0, -45], "shin_mid_l": [10, 0, 85], "leg_hind_l": [0, 0, -40], "shin_hind_l": [0, 0, 95]}
    poses = {
        "rest": {"body": [4, 0, 0], "head": [-8, 6, 5], "belly_1": [-3, 0, 0], "wing_front_l": [0, 0, -6], "wing_hind_l": [0, 0, 4], "feeler_r": [6, 0, 8]},
        "curious": {
            "body": [10, 0, 0], "head": [-4, -8, 15], "trunk": [26, 0, 0], "feeler_l": [-12, 10, 0], "feeler_r": [14, -6, 0], "belly_1": [16, 0, 0], "belly_2": [8, 0, 0], "belly_3": [10, 0, 0],
            "wing_front_l": [0, 8, -24], "wing_hind_l": [0, 6, -20], "leg_front_l": [26, 0, 0], "shin_front_l": [18, 0, 0], "leg_mid_l": [10, 0, 0], "leg_hind_l": [-8, 0, 0],
        },
        "shy": {"body": [-14, 145, 0], "head": [-24, 0, 0], "trunk": [-30, 0, 0], "feeler_l": [-46, 0, 0], "belly_1": [14, 0, 0], "belly_2": [12, 0, 0], "belly_3": [22, 0, 0], "wing_front_l": [0, -52, 26], "wing_hind_l": [0, -28, 20], **tuck},
        "step": {
            "body": [-16, 0, 0], "head": [12, 0, 0], "feeler_l": [24, 0, 0], "belly_1": [-20, 0, 0], "belly_2": [-8, 0, 0], "belly_3": [-6, 0, 0], "wing_front_l": [0, 10, 44], "wing_hind_l": [0, 0, 30],
            "leg_front_l": [-20, 0, 0], "shin_front_l": [-18, 0, 0], "leg_mid_l": [-26, 0, 0], "shin_mid_l": [-16, 0, 0], "leg_hind_l": [-30, 0, 0], "shin_hind_l": [-20, 0, 0],
        },
    }
    return {"rig": rig, "parts": parts, "glow": glow, "limit": 3300, "height": 2.2, "shade": 0.34, "poses": poses, "move": {"curious": (0, 0.05, 0)}, "wide": 0.9, "face": (28, 2.6, 1.5), "shift": 0.25}


# NOCTULIP: half animal, half plant. Walks on six roots, carries a heavy head of five leathery lobes around a light for moths. ----------

N = {"lobe": hexa("4B3050"), "stem": hexa("3D5A3E"), "root": hexa("8A6A3C"), "glow": hexa("CFE88A"), "inner": k.rgb(122, 84, 110), "edge": k.rgb(138, 104, 96), "dark": k.rgb(38, 30, 44), "olive": k.rgb(116, 128, 72)}
N_BOX = ((-1.3, -1.3, -0.1), (1.3, 1.5, 2.6))
N_STEM = ((0, 0.12, 0.55, 0.27), (0, 0.3, 0.92, 0.17), (0, 0.33, 1.28, 0.125), (0, 0.18, 1.64, 0.11), (0, -0.08, 1.88, 0.125), (0, -0.25, 1.92, 0.19))
N_HEAD, N_AXIS = A((0, -0.3, 1.91)), unit((0, -0.95, -0.2))
N_UP = unit(np.cross((1, 0, 0), N_AXIS)) * -1
N_ROOTS = ((-62, 0.86, 0.0), (62, 0.84, 0.3), (-118, 0.8, 0.5), (116, 0.9, 0.1), (-12, 0.86, 0.7), (170, 0.78, 0.9))  # degrees from the front, reach, own shape
N_OPEN, N_CURL = 40.0, 22.0
if N_UP[2] < 0:
    N_UP = -N_UP


def n_root(i):
    a, far, own = N_ROOTS[i]
    a = math.radians(a)
    way, side = A((math.sin(a), -math.cos(a), 0)), A((math.cos(a), math.sin(a), 0))
    at = A((0, 0.1, 0))
    wave = 0.1 * math.sin(own * 7 + 1)
    pts = [at + way * 0.12 + (0, 0, 0.52), at + way * 0.38 + side * wave * 0.5 + (0, 0, 0.56 + 0.06 * own), at + way * far * 0.72 + side * wave + (0, 0, 0.27), at + way * far * 0.95 + side * wave * 0.3 + (0, 0, 0.085)]
    return pts, way, side


def n_root_field(p, i):
    pts, _, _ = n_root(i)
    return chain(p, [(*q, r) for q, r in zip(pts, (0.15, 0.12, 0.085, 0.07))], 4)


def n_body(p):
    d = chain(p, N_STEM, 5)
    d = su(0.12, d, ell(p, (0, 0.14, 0.52), (0.33, 0.36, 0.25)))
    q = both(p)
    return su(0.06, d, chain(q, ((0.16, -0.08, 0.66, 0.06), (0.13, 0.1, 0.9, 0.05), (0.06, 0.2, 1.15, 0.03)), 4))  # two cords run up the neck


def n_field(p):
    d = n_body(p)
    for i in range(6):
        d = su(0.13, d, n_root_field(p, i))
    return d


def n_paint(p, n):
    x, y, z = p.T
    b = bumps(p, 3.2, 4)
    c = blend(N["stem"], N["olive"], step(b, 0.1, 0.7) * 0.6)
    front = step(-n[:, 1], 0.1, 0.8) * step(z, 0.7, 1.0)
    c = blend(c, k.rgb(132, 140, 92), front * 0.6)
    bars = step(np.sin((z * 1.0 + y * 0.25) * 17 + b * 1.2), 0.25, 0.7) * step(n[:, 1], -0.2, 0.4) * step(z, 0.75, 0.95)
    c = blend(c, k.rgb(36, 52, 42), bars * 0.75)
    c = blend(c, N["lobe"], step(np.linalg.norm(p - N_HEAD, axis=1) * -1, -0.42, -0.2) * 0.9)
    c = blend(c, N["root"], 1 - step(z + 0.06 * b - 0.16 * n[:, 2], 0.42, 0.66))
    c = blend(c, N["dark"], (1 - step(z + 0.1 * b, 0.34, 0.5)) * step(-n[:, 2], 0.0, 0.7) * 0.5)
    return blend(c, k.rgb(196, 170, 120), (1 - step(z, 0.06, 0.2)) * 0.6)


def n_lobe(i, s_, u, open_=N_OPEN, curl=N_CURL):
    """Point of lobe i: s_ along 0..1, u across -1..1. The lobes lie over each other like tiles around the bud."""
    a = math.radians(90 + 72 * i)
    e1 = A((1, 0, 0), float)
    ray = e1 * math.cos(a) + N_UP * math.sin(a)
    side = np.cross(N_AXIS, ray)
    long = (0.8, 0.74, 0.78, 0.72, 0.77)[i]
    at, ahead = N_HEAD + N_AXIS * 0.05 + ray * 0.15, N_AXIS
    steps = 24
    for j in range(int(round(s_ * steps)) + 1):
        t = j / steps
        lean = np.interp(t, (0, 0.2, 0.45, 0.75, 1), (48, 26, 2, -26, -44)) + open_ + curl * step(A([t]), 0.3, 0.75)[0]
        ahead = N_AXIS * math.cos(math.radians(lean)) + ray * math.sin(math.radians(lean))
        if j:
            at = at + ahead * long / steps
    out = ray * math.cos(math.radians(lean)) - N_AXIS * math.sin(math.radians(lean))
    half = np.interp(s_, (0, 0.15, 0.4, 0.62, 0.82, 0.94, 1), (0.13, 0.21, 0.285, 0.27, 0.19, 0.1, 0.02))
    half *= 1 + 0.07 * math.sin(s_ * 19 + i * 2) * abs(u)
    if i == 2 and u > 0.5 and 0.5 < s_ < 0.8:
        half *= 0.66  # a moth's bite, long healed
    bow = np.interp(s_, (0, 0.5, 1), (0.16, 0.3, 0.3))
    f = u * half / bow
    return at + side * bow * math.sin(f) - out * bow * (1 - math.cos(f)) + out * (0.03 * u + 0.02 * (1 - abs(u)) * math.sin(math.pi * s_)), out, side


def noctulip():
    rows = [("body", "", (0, 0.13, 0.5), "root: glides level above the roots")]
    for i in range(6):
        pts, way, _ = n_root(i)
        rows.append((f"root_{i + 1}", "body", pts[0], f"root foot {i + 1}, {N_ROOTS[i][0]} degrees from the front (+ = own left)"))
        rows.append((f"root_{i + 1}_low", f"root_{i + 1}", pts[1] * 0.35 + pts[2] * 0.65, "its lower half"))
    rows += [
        ("neck_1", "body", N_STEM[1][:3], "neck, lowest third"), ("neck_2", "neck_1", N_STEM[2][:3], "neck, middle"), ("neck_3", "neck_2", N_STEM[3][:3], "neck, upper bend"),
        ("head", "neck_3", (0, -0.12, 1.9), "cup with the light and the five eye points"),
    ]
    for i in range(5):
        rows.append((f"lobe_{i + 1}", "head", n_lobe(i, 0, 0)[0], f"lobe {i + 1} (1 = top, then towards its own left and round), closes the bud"))
        rows.append((f"lobe_{i + 1}_tip", f"lobe_{i + 1}", n_lobe(i, 0.5, 0)[0], "outer half of it, curls"))
    rig = Rig(rows)

    def neck(p):
        return rig.along(p, ["body", "neck_1", "neck_2", "neck_3", "head"], [(N_STEM[1][:3], (0, 0.3, 1), 0.18), (N_STEM[2][:3], (0, -0.1, 1), 0.17), (N_STEM[3][:3], (0, -0.8, 1), 0.15), ((0, -0.12, 1.9), (0, -1, 0.15), 0.09)])

    def weigh(p):
        groups = [(n_body(p), neck(p))]
        for i in range(6):
            own = rig.limb(p, [f"root_{i + 1}", f"root_{i + 1}_low"], 0.12, n_root(i)[0][3])
            groups.append((n_root_field(p, i), own))
        return share(groups, 0.05)

    parts = [flesh(n_field, N_BOX, 1900, n_paint, weigh, cell=0.024, base=0.13)]

    for i in range(6):  # every root ends in two or three feeling tips
        pts, way, side = n_root(i)
        for fan, long in (((-0.75, 0.2), (0.1, 0.27), (0.85, 0.18)) if i % 2 else ((-0.5, 0.25), (0.55, 0.22))):
            go = unit(way + side * fan)
            at = pts[3]
            path = [(*(at - go * 0.03), 0.055, 0.05), (*(at + go * long * 0.55 + (0, 0, -0.01)), 0.045, 0.04), (at[0] + go[0] * long, at[1] + go[1] * long, 0.02, 0.01, 0.01)]
            parts.append(horn(path, (0, 0, 1), 4, 2, lambda p, n, at=at, long=long: blend(blend(N["root"], k.rgb(196, 170, 120), 0.5 * np.ones(len(p))), k.rgb(214, 196, 150), step(np.linalg.norm(p - at, axis=1), 0.05, long)), lambda p, i=i: rig.only(f"root_{i + 1}_low", len(p))))

    rows_, columns = (0.0, 0.14, 0.3, 0.47, 0.64, 0.8, 0.92, 1.0), (-1, -0.6, 0, 0.6, 1)
    glow = []
    for i in range(5):
        grid = [[n_lobe(i, q, u)[0] for u in columns] for q in rows_]
        thick = [[0.032, 0.045, 0.055, 0.045, 0.032]] * 6 + [[0.026, 0.034, 0.04, 0.034, 0.026]] + [[0.015] * 5]
        tone = (0.0, 0.16, 0.05, 0.2, 0.1)[i]

        def lobe_paint(p, n, side, i=i, tone=tone):
            q = np.tile(np.repeat(rows_, 5), 2)
            u = np.abs(np.tile(np.tile(columns, 8), 2))
            outer = (n * (p - (N_HEAD + N_AXIS * 0.3))).sum(axis=1) > 0
            skin = blend(N["lobe"], N["stem"], (1 - step(q, 0.02, 0.35)) * 0.85)
            skin = blend(skin, k.rgb(92, 62, 84), step(bumps(p, 6, i), 0.1, 0.6) * 0.7 + tone)
            skin = blend(skin, N["dark"], (u == 0.6) * 0.45 + (u == 0) * 0.15)
            skin = blend(skin, N["edge"], (u == 1) * 0.55 + step(q, 0.85, 1.0) * 0.5)
            lining = blend(N["glow"], N["inner"], step(q, 0.05, 0.42))
            lining = blend(lining, N["lobe"], step(q, 0.55, 1.0) * 0.55 + (u == 0.6) * 0.25)
            return np.where(outer[:, None], skin, blend(lining, N["edge"], (u == 1) * 0.5))

        def lobe_weights(p, i=i):
            q = np.tile(np.repeat(rows_, 5), 2)
            go = step(q, 0.28, 0.72)[:, None]
            return rig.only(f"lobe_{i + 1}", len(p)) * (1 - go) + rig.only(f"lobe_{i + 1}_tip", len(p)) * go

        lobe = sheet(grid, thick, lobe_paint, lobe_weights, rim=(False, True, True, True))
        parts.append(lobe)
        # light that runs out into the lobe: a forked vein on the inside
        for fork, ends in ((0.0, 0.74), (0.5, 0.56), (-0.5, 0.52)):
            line = []
            for j in range(5):
                q = 0.1 + (ends - 0.1) * j / 4
                u = fork * max(q - 0.16, 0) / 0.4
                at, out, side = n_lobe(i, q, u)
                w = (0.024 if fork == 0 else 0.017) * (1 - 0.75 * j / 4)
                line.append((*(at - out * (0.058 if fork == 0 else 0.054)), max(w, 0.006), 0.012))

            def vein_weights(p, i=i):
                base, mid, tip = (n_lobe(i, q, 0)[0] for q in (0, 0.5, 1))
                go = step((p - mid) @ unit(tip - base), -0.17, 0.17)[:, None]
                return rig.only(f"lobe_{i + 1}", len(p)) * (1 - go) + rig.only(f"lobe_{i + 1}_tip", len(p)) * go

            glow.append(horn(line, side, 3, 1, tint(N["glow"]), vein_weights, lit=False))

    # the light: a fluted organ, and feelers that hold small lights out for the moths
    only_head = lambda p: rig.only("head", len(p))
    v, n, sides = [], [], 15
    for t, size in ((0.0, 0.1), (0.14, 0.145), (0.3, 0.155), (0.46, 0.125), (0.58, 0.07), (0.66, 0.02)):
        for j in range(sides):
            a = j / sides * math.tau
            flute = 1 + 0.16 * math.cos(5 * a + math.pi / 2 + t * 2.5)
            way = A((1, 0, 0)) * math.cos(a) + N_UP * math.sin(a)
            v.append(N_HEAD + N_AXIS * (0.0 + t * 0.72) + way * size * flute)
            n.append(way + N_AXIS * (t - 0.25) * 2)
    f = [(r0 * sides + j, r0 * sides + (j + 1) % sides, (r0 + 1) * sides + (j + 1) % sides, (r0 + 1) * sides + j) for r0 in range(5) for j in range(sides)] + [tuple(5 * sides + j for j in range(sides))]
    v, n = A(v), unit(A(n))
    heart = outward(Part(v, f, n, np.tile(A(N["glow"]), (len(v), 1)), only_head(v), False))
    groove = A([0.5 + 0.5 * math.cos(5 * (j % sides) / sides * math.tau + math.pi / 2) for j in range(len(v))])
    heart.c = blend(k.rgb(150, 190, 84), k.rgb(230, 246, 176), groove)
    glow.append(heart)
    for i in range(5):
        a = math.radians(90 + 72 * i + 36)
        ray = A((1, 0, 0)) * math.cos(a) + N_UP * math.sin(a)
        far = (0.52, 0.44, 0.56, 0.47, 0.5)[i]
        path = [N_HEAD + N_AXIS * 0.05 + ray * 0.1, N_HEAD + N_AXIS * far * 0.55 + ray * 0.19, N_HEAD + N_AXIS * far + ray * 0.15 + N_UP * -0.03]
        parts.append(horn([(*path[0], 0.032, 0.032), (*path[1], 0.022, 0.022), (*path[2], 0.01, 0.01)], N_UP if abs(ray @ N_UP) < 0.9 else (1, 0, 0), 4, 2, tint(N["olive"]), only_head))
        tip = path[2]
        glow.append(horn([(*(tip - N_AXIS * 0.03), 0.02, 0.02), (*(tip + N_AXIS * 0.02), 0.045, 0.045), (*(tip + N_AXIS * 0.1), 0.01, 0.01)], (1, 0, 0), 5, 1, tint(k.rgb(222, 242, 160)), only_head, cap=True, lit=False))
        # one eye point between two lobes each
        out = unit(ray * 0.45 + N_AXIS)
        at = N_HEAD + N_AXIS * 0.15 + ray * 0.18
        size = (0.076, 0.064, 0.058, 0.064, 0.076)[i]
        parts += eye(rig, "head", at, out, size, (k.rgb(18, 16, 20), k.rgb(92, 110, 50), N["dark"]), rings=(0.7, 1.35), sides=8, glint=i in (0, 4), lidded=True)
        parts.append(socket(rig, "head", at, out, size, (k.rgb(150, 134, 96), N["lobe"]), sides=8, crest=1.25))
        # leathery sepals under the lobes
        b = math.radians(90 + 72 * i + 30)
        ray2 = A((1, 0, 0)) * math.cos(b) + N_UP * math.sin(b)
        side = np.cross(N_AXIS, ray2)
        long = (0.19, 0.25, 0.17, 0.22, 0.2)[i]
        base = N_HEAD - N_AXIS * 0.12 + ray2 * 0.13
        parts.append(horn([(*base, 0.13, 0.04), (*(base + ray2 * long * 0.5 + N_AXIS * 0.05), 0.125, 0.04), (*(base + ray2 * long * 0.72 + N_AXIS * 0.17), 0.085, 0.032), (*(base + ray2 * long * 0.7 + N_AXIS * 0.31), 0.01, 0.01)], side, 4, 1, lambda p, n, base=base, long=long: blend(N["stem"], N["olive"], step(np.linalg.norm(p - base, axis=1) / long, 0.2, 1.0)), only_head))

    def lobes(opening, curl):
        pose = {}
        for i in range(5):
            _, _, side = n_lobe(i, 0, 0)
            pose[f"lobe_{i + 1}"] = about(side, opening[i])
            pose[f"lobe_{i + 1}_tip"] = about(side, curl[i])
        return pose

    def roots(turn, lift):
        pose = {}
        for i in range(6):
            _, way, side = n_root(i)
            a, b = A(Matrix.Rotation(math.radians(turn[i]), 3, "Z")), A(Matrix.Rotation(math.radians(lift[i]), 3, Vector(side)))
            pose[f"root_{i + 1}"] = euler(ROBLOX @ (a @ b) @ ROBLOX.T)
            pose[f"root_{i + 1}_low"] = about(side, -lift[i] * 0.6)
        return pose

    poses = {
        "rest": {"neck_1": [0, 0, -3], "neck_2": [-4, 4, -3], "neck_3": [-4, 4, 4], "head": [-4, 5, 4], **lobes((-6, -12, -24, -14, -2), (0, -8, -12, -6, 4))},
        "curious": {"neck_1": [-8, 0, 0], "neck_2": [-8, 0, 6], "neck_3": [6, 0, 8], "head": [10, 0, 10], **lobes((12, 10, 14, 8, 12), (12, 16, 12, 18, 14)), **roots((8, -8, 0, 0, 0, 0), (0,) * 6)},
        "shy": {"neck_1": [14, 0, 0], "neck_2": [-16, 0, 0], "neck_3": [-26, 0, 0], "head": [-22, 0, 0], **lobes((-39, -41, -40, -41, -40), (-22, -24, -21, -24, -22)), **roots((0,) * 6, (-10,) * 6)},
        "step": {"neck_1": [-4, 0, 0], "neck_2": [3, 0, 0], "head": [2, 0, 0], **lobes((-10, -12, -16, -12, -8), (-4,) * 5), **roots((18, 16, -18, -16, 14, -14), (0, -16, -16, 0, -16, 0))},
    }
    return {"rig": rig, "parts": parts, "glow": glow, "limit": 4500, "height": 2.5, "poses": poses, "move": {"shy": (0, -0.09, 0)}, "shade": 0.42, "wide": 1.05, "face": (30, 2.6, 1.85), "shift": 0.3, "night": True}


# PEARLO: a crab that has grown together with its shell. Carries it crooked and half open, so that everybody sees the light inside. -----

P = {"shell": hexa("5C5A45"), "inner": hexa("E2D6BF"), "rim": hexa("6E9FA3"), "pearl": hexa("FFE9B0"), "moss": k.rgb(72, 92, 62), "pale": k.rgb(150, 140, 108), "dark": k.rgb(54, 50, 44), "flesh": k.rgb(168, 128, 104), "leg": k.rgb(112, 92, 72), "joint": k.rgb(192, 150, 106)}
P_HINGE, P_TILT, P_OPEN = Vector((0.02, 0.74, 0.98)), -13.0, 50.0
P_LOW = Matrix.Translation(P_HINGE) @ Matrix.Rotation(math.radians(-7), 4, "Y") @ Matrix.Rotation(math.radians(P_TILT), 4, "X")
P_TOP = P_LOW @ Matrix.Rotation(math.radians(-P_OPEN), 4, "X")
P_BOX = ((-1.1, -1.2, 0.2), (1.1, 1.1, 1.6))


def p_shell(top, r, a, inside=False):
    """Point of a shell: r = 0 at the beak near the hinge, 1 at the rim; a = angle around, 0 at the hinge."""
    edge = A((1.1 * math.sin(a), -0.74 + 0.8 * math.cos(a)))
    edge *= 1 + 0.03 * math.sin(a * 3 + 1) + (0.02 if top else -0.01) * math.sin(a * 5)
    beak = A((0.06, -0.2))
    wave = math.cos(12 * a) * (1 - math.exp(-((math.sin(a / 2)) ** 2) * 6))
    if top:  # a broken corner at the front, on its right
        r *= 1 - 0.13 * math.exp(-(((a - math.radians(232)) / 0.17) ** 2)) * step(A([r]), 0.6, 1.0)[0]
    q = beak + (edge - beak) * r
    deep = (0.6 if top else 0.56) * max(1 - r**2.3, 0) ** 0.72
    terrace = 0.018 * (abs((r * 4.6) % 1 - 0.5) * 2 - 0.5)
    high = deep * (1 + 0.11 * wave * r) + terrace + 0.045 * wave * r * r * (1 - 0.85 * r**5)
    lip = 0.04 * math.cos(5 * a + 0.5) * r**6 * math.sin(a / 2) ** 2  # both rims follow the same wave, so that they shut
    if inside:
        q = beak + (edge - beak) * r * 0.97
        high = max(deep - 0.075, 0.012) + 0.012 * wave * r
    v = Vector((q[0], q[1], (high if top else -high) + lip))
    return A((P_TOP if top else P_LOW) @ v)


def p_low(v):
    return A(P_LOW @ Vector(v))


P_ARM = (p_low((0.62, -0.72, -0.1)), A((0.98, -0.66, 1.34)), A((0.7, -0.86, 1.62)), A((0.5, -0.62, 1.55)))
P_STALK = (p_low((0.24, -1.1, -0.1)), A((0.33, -0.62, 1.36)), A((0.42, -0.76, 1.66)), A((0.45, -0.84, 1.84)))
P_LEGS = {"front": ((0.34, -0.3, 0.54), (0.96, -0.52, 0.76), (1.12, -0.66, 0.34), (1.06, -0.72, 0.0)), "hind": ((0.34, 0.3, 0.56), (0.94, 0.56, 0.8), (1.1, 0.78, 0.36), (1.02, 0.88, 0.0))}


def p_bed(p):
    q = (p - A(P_LOW.translation)) @ A(P_LOW.to_3x3())
    return su(0.1, ell(q, (0, -0.68, -0.16), (0.8, 0.56, 0.16)), np.hypot(np.linalg.norm((q[:, :2] - A((0, -0.8))) / A((1.12, 1.0)), axis=1) - 0.33, q[:, 2] + 0.04) - 0.085)


def p_under(p):
    q = (p - A(P_LOW.translation)) @ A(P_LOW.to_3x3())
    d = ell(q, (0, -0.68, -0.5), (0.52, 0.62, 0.17))
    for hip, *_ in P_LEGS.values():
        d = su(0.1, d, np.linalg.norm(both(p) - A(hip) * (0.95, 1, 1), axis=1) - 0.14)
    return d


def pearlo():
    rows = [("body", "", (0, 0.05, 0.62), "root: lower shell and body, carried level"), ("shell", "body", tuple(P_HINGE), "upper shell, turns in the lock at the back; +rx opens")]
    for key, joints in P_LEGS.items():
        rows += [(f"leg_{key}_l", "body", joints[0], f"{key} leg, set down very exactly"), (f"shin_{key}_l", f"leg_{key}_l", joints[1], f"{key} leg below the knee")]
    rows += [
        ("arm_l", "body", P_ARM[0], "cleaning arm, shoulder inside the shell"), ("forearm_l", "arm_l", P_ARM[1], "cleaning arm, elbow"), ("brush_l", "forearm_l", P_ARM[2], "brush that circles over the pearl"),
        ("stalk_l", "body", P_STALK[0], "eye stalk, lower half"), ("eye_l", "stalk_l", P_STALK[1], "eye stalk, upper half with the eye"),
    ]
    rig = Rig(rows)
    only = lambda bone: lambda p: rig.only(bone, len(p))
    parts = []

    # shells: outside with ribs and growth steps, inside smooth, a real edge between them
    sides, outer, inner = 24, (0.0, 0.2, 0.42, 0.6, 0.76, 0.9, 1.0), (1.0, 0.85, 0.6, 0.3, 0.0)
    for top in (True, False):
        v, n, c, rings = [], [], [], []
        middle = A((P_TOP if top else P_LOW) @ Vector((0, -0.75, 0)))
        for inside, line in ((False, outer), (True, inner)):
            for q in line:
                ring = []
                for j in range(sides if q else 1):
                    a = j / sides * math.tau
                    ring.append(len(v))
                    here = p_shell(top, q, a, inside)
                    v.append(here)
                    e = 0.02
                    du = p_shell(top, min(q + e, 1), a, inside) - p_shell(top, max(q - e, 0.01), a, inside)
                    dv = p_shell(top, max(q, 0.1), a + e, inside) - p_shell(top, max(q, 0.1), a - e, inside)
                    m = unit(np.cross(du, dv)) if q else unit(here - middle)
                    m = m if (m @ (here - middle) > 0) else -m
                    n.append(-m if inside else m)
                    rib = 0.5 + 0.5 * math.cos(12 * a)
                    b = noise.noise(Vector(here) * 2.3)
                    if inside:
                        tone = blend(P["inner"], P["rim"], step(A([q]), 0.62, 0.95))
                        tone = blend(tone, k.rgb(196, 168, 176), A([0.35 * step(A([math.sin(q * 9 + a * 2)]), 0.2, 0.9)[0]]))
                    else:
                        tone = blend(P["shell"], P["pale"], A([rib * 0.55 + 0.25 * b]))
                        tone = blend(tone, P["dark"], A([0.65 if outer.index(q) in (2, 4) else 0.0]))
                        tone = blend(tone, P["moss"], A([step(A([b + 0.35 * m[2]]), 0.05, 0.4)[0] * (0.85 if top else 0.3) * (1 - q * 0.6)]))
                        tone = blend(tone, P["rim"], A([0.55 if q == 1 else 0.0]))
                    c.append(tone[0])
                rings.append(ring)
        f = []
        for ring, following in zip(rings, rings[1:]):
            if len(ring) == 1:
                f += [(ring[0], following[j], following[(j + 1) % sides]) for j in range(sides)]
            elif len(following) == 1:
                f += [(ring[j], following[0], ring[(j + 1) % sides]) for j in range(sides)]
            else:
                f += [(ring[j], following[j], following[(j + 1) % sides], ring[(j + 1) % sides]) for j in range(sides)]
        v = A(v)
        parts.append(outward(Part(v, f, unit(A(n)), c, only("shell" if top else "body")(v))))

    def bed_paint(p, n):
        b = bumps(p, 4, 2)
        c = blend(P["flesh"], k.rgb(196, 160, 130), step(n[:, 2], 0.3, 0.9) * 0.7)
        return blend(c, k.rgb(112, 84, 84), step(b, 0.15, 0.6) * 0.5)

    def under_paint(p, n):
        return blend(blend(P["leg"], P["dark"], step(-n[:, 2], 0.1, 0.8)), P["joint"], step(bumps(p, 5, 1), 0.3, 0.7) * 0.3)

    parts.append(flesh(p_bed, P_BOX, 380, bed_paint, only("body"), cell=0.035, base=0.16))
    parts.append(flesh(p_under, P_BOX, 300, under_paint, only("body"), cell=0.035, base=0.16))

    # mantle: a ruffled seam between flesh and shell, the colour of mother of pearl
    columns, grid = 41, []
    for t, high in ((0.0, -0.1), (0.5, 0.0), (1.0, 0.035)):
        row = []
        for j in range(columns):
            a = math.radians(38 + 284 * j / (columns - 1))
            edge = A((1.1 * math.sin(a), -0.74 + 0.8 * math.cos(a)))
            ruffle = 0.036 * math.sin(j / 8 * math.tau + 0.6) * t
            r_ = 0.74 + 0.17 * t
            row.append(p_low((edge[0] * r_, (edge[1] + 0.3) * r_ - 0.3, high + ruffle + 0.03 * math.sin(a * 3) * t)))
        grid.append(row)

    def frill_paint(p, n, side):
        t = np.tile(np.repeat((0.0, 0.5, 1.0), columns), 2)
        return blend(blend(P["flesh"], P["rim"], step(t, 0.1, 0.7)), P["inner"], (t == 1) * 0.6)

    parts.append(sheet(grid, [[0.03] * columns, [0.024] * columns, [0.014] * columns], frill_paint, only("body"), rim=(False, True, True, True)))

    def chitin(joints, dark=0.0):
        def paint(p, n):
            c = blend(P["leg"], P["dark"], dark + 0.35 * step(-n[:, 2], 0.0, 0.8))
            for q in joints:
                c = blend(c, P["joint"], (1 - step(np.linalg.norm(p - A(q), axis=1), 0.04, 0.15)) * 0.85)
            return c
        return paint

    for key, (hip, knee, heel, tip) in P_LEGS.items():
        hip, knee, heel, tip = (A(q, float) for q in (hip, knee, heel, tip))
        path = [(*hip, 0.095, 0.095), (*(hip * 0.5 + knee * 0.5 + (0, 0, 0.03)), 0.105, 0.085), (*(hip * 0.1 + knee * 0.9 + (0, 0, 0.01)), 0.075, 0.07), (*knee, 0.085, 0.08), (*(knee * 0.6 + heel * 0.4 + unit(heel - hip) * 0.03), 0.09, 0.07), (*heel, 0.052, 0.05), (*(heel * 0.4 + tip * 0.6), 0.04, 0.038), (*tip, 0.012, 0.012)]
        leg = horn(path, unit(np.cross(knee - hip, heel - knee)), 6, 2, chitin((knee, heel)), lambda p, key=key, hip=hip, knee=knee, heel=heel: rig.along(p, [f"leg_{key}_l", f"shin_{key}_l"], [(knee, unit(knee - hip) + unit(heel - knee), 0.07)]))
        parts += [leg, leg.mirrored(rig)]

    a, b, c_, d = P_ARM
    arm = horn([(*a, 0.09, 0.09), (*(a * 0.45 + b * 0.55 + (0.04, 0, -0.03)), 0.085, 0.075), (*b, 0.07, 0.07), (*(b * 0.45 + c_ * 0.55 + (0.02, 0, 0.05)), 0.085, 0.065), (*c_, 0.055, 0.055), (*(c_ * 0.5 + d * 0.5), 0.075, 0.05), (*d, 0.02, 0.02)], (0, 1, 0.2), 6, 2, chitin((b, c_)), lambda p: rig.limb(p, ["arm_l", "forearm_l", "brush_l"], (0.07, 0.05), d))
    parts += [arm, arm.mirrored(rig)]
    way = unit(d - c_)
    for i in range(9):  # the brush: soft broad bristles in a fan
        fan = (i - 4) / 4
        go = unit(way + A((0.1, 0.75, 0.25)) * fan * 0.8 + A((0, 0, -0.55)) * (0.6 - 0.3 * abs(fan)))
        at = c_ * 0.35 + d * 0.65 + way * 0.03 * (1 - abs(fan))
        long = 0.25 - 0.05 * abs(fan) + 0.02 * (i % 2)
        hair = horn([(*at, 0.03, 0.022), (*(at + go * long * 0.6), 0.034, 0.02), (*(at + go * long + (0, 0, -0.02)), 0.01, 0.01)], np.cross(go, (1, 0, 0)), 3, 1, lambda p, n, at=at, long=long: blend(P["leg"], k.rgb(226, 206, 160), step(np.linalg.norm(p - at, axis=1), 0.03, long * 0.9)), only("brush_l"))
        parts += [hair, hair.mirrored(rig)]

    # eyes: dark pearls on stalks, a soft lid of skin hangs over the upper edge
    s0, s1, s2, s3 = P_STALK
    size = 0.135
    stalk = horn([(*s0, 0.1, 0.1), (*((s0 + s1) / 2), 0.07, 0.07), (*s1, 0.056, 0.056), (*s2, 0.062, 0.062), (*(s3 - (0, 0, 0.03)), 0.1, 0.1), (*(s3 + (0, 0, 0.02)), 0.02, 0.02)], (1, 0, 0), 7, 2, lambda p, n: blend(blend(P["flesh"], P["rim"], step(p[:, 2], 1.1, 1.7) * 0.75), P["dark"], 0.3 * step(np.sin(p[:, 2] * 34), 0.3, 0.8)), lambda p: rig.limb(p, ["stalk_l", "eye_l"], 0.1, s3))
    parts += [stalk, stalk.mirrored(rig)]
    for side in (1, -1):
        flip = A((side, 1, 1))
        bone = "eye_l" if side > 0 else "eye_r"
        out = unit((0.28, -1, 0.02)) * flip
        parts += eye(rig, bone, s3 * flip, out, size, (k.rgb(18, 18, 20), k.rgb(70, 92, 96), P["dark"]), rings=(0.7, 1.6), lidded=True)
        parts.append(socket(rig, bone, s3 * flip, out, size, (k.rgb(132, 140, 128), P["rim"]), sides=12, crest=1.12, opening=1.5, heavy=0.72))
        back = unit(-out + A((0, 0, 0.1)))
        x = unit(np.cross((0, 0, 1), back))
        y = np.cross(back, x)
        v, n = [s3 * flip + back * size * 1.02], [back]
        for turn in (0.75, 1.35):
            for j in range(12):
                q = j / 12 * math.tau
                m = back * math.cos(turn) + (x * math.cos(q) + y * math.sin(q)) * math.sin(turn)
                v.append(s3 * flip + m * size * 1.02)
                n.append(m)
        f = [(0, 1 + j, 1 + (j + 1) % 12) for j in range(12)] + [(1 + j, 13 + j, 13 + (j + 1) % 12, 1 + (j + 1) % 12) for j in range(12)]
        v, n = A(v), A(n)
        parts.append(outward(Part(v, f, n, np.tile(A(P["rim"]) * 0.9, (len(v), 1)), only(bone)(v))))

    # the pearl: grown, not turned on a lathe
    at, v, n, c, sides = p_low((0.0, -0.8, 0.15)), [], [], [], 14
    for i in range(9):
        t = i / 8 * math.pi
        for j in range(sides):
            a = j / sides * math.tau
            m = A((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
            v.append(at + m * A((0.285, 0.27, 0.25)) * (1 + 0.07 * noise.noise(Vector(m) * 1.3 + Vector((3, 1, 0)))))
            n.append(m)
            c.append(blend(P["pearl"], k.rgb(226, 190, 150), A([0.5 * step(A([-m[2] + 0.25 * math.sin(m[0] * 5 + m[2] * 4)]), 0.0, 0.9)[0]]))[0])
    f = [(i * sides + j, (i + 1) * sides + j, (i + 1) * sides + (j + 1) % sides, i * sides + (j + 1) % sides) for i in range(8) for j in range(sides)]
    parts.append(outward(Part(v, f, n, c, only("body")(A(v)))))
    glow = []  # the light sits in growth lines that wind around it, so the pearl keeps its form
    for turn, low, high, wide in ((0.2, -0.5, 1.15, 0.03), (2.3, -0.3, 1.0, 0.022), (4.2, -0.6, 1.2, 0.027)):
        line = []
        for i in range(9):
            q = i / 8
            a, e = turn + q * 2.3, low + (high - low) * q
            m = A((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
            line.append((*(at + m * A((0.285, 0.27, 0.25)) * (1 + 0.07 * noise.noise(Vector(m) * 1.3 + Vector((3, 1, 0)))) * 1.005), max(wide * math.sin(math.pi * (0.06 + 0.88 * q)), 0.006), 0.012))
        glow.append(horn(line, (0, 0, 1), 4, 1, tint(k.rgb(255, 226, 150)), only("body"), lit=False))

    lock = A(P_LOW.to_3x3() @ Vector((1, 0, 0)))
    gap = lambda angle: about(lock, -angle)  # + opens
    inside = lambda *q: A(P_LOW.to_3x3() @ Vector(q))
    folded = {**reach(rig, ["stalk_l", "eye_l"], P_STALK[3], (inside(0.8, 0.25, 0.1), inside(0.15, 1, 0.12))), **reach(rig, ["arm_l", "forearm_l", "brush_l"], P_ARM[3], (inside(-0.3, -0.75, -0.42), inside(-0.95, 0.12, 0.1), inside(-0.6, 0.6, 0)))}
    folded.update(reach(rig, ["stalk_r", "eye_r"], P_STALK[3] * (-1, 1, 1), (inside(-0.8, 0.25, 0.1), inside(-0.15, 1, 0.12))))
    folded.update(reach(rig, ["arm_r", "forearm_r", "brush_r"], P_ARM[3] * (-1, 1, 1), (inside(0.3, -0.75, -0.42), inside(0.95, 0.12, 0.1), inside(0.6, 0.6, 0))))
    poses = {
        "rest": {"shell": gap(0), "eye_r": [4, 0, -6], "arm_r": [0, 14, 6], "forearm_r": [0, 18, 0]},
        "curious": {"shell": gap(17), "stalk_l": [-5, 0, 6], "eye_l": [-4, 0, 4], "stalk_r": [-9, 0, 0], "eye_r": [-8, 0, 4], "arm_l": [0, -6, 10], "forearm_l": [0, 0, 10], "brush_l": [10, 0, 0]},
        "shy": {"shell": gap(-48), **folded},
        "step": {
            "shell": gap(-5), "leg_front_l": [0, 14, -16], "shin_front_l": [0, 0, 10], "leg_front_r": [0, 12, 0], "leg_hind_l": [0, 12, 0], "leg_hind_r": [0, 14, 16], "shin_hind_r": [0, 0, -10],
            "stalk_l": [0, 0, 7], "stalk_r": [0, 0, 7],
        },
    }
    return {"rig": rig, "parts": parts, "glow": glow, "limit": 4500, "height": 2.4, "poses": poses, "shade": 0.42, "wide": 0.95, "face": (20, 2.2, 1.4), "shift": 0.0, "night": True}


# SOLMELLOW: hangs in its own warm air like a sloth in a tree. No legs, very long arms, a collar of eleven thick rays that breathes. -------

L = {"fur": hexa("6A3B20"), "tip": k.rgb(156, 98, 50), "ray": hexa("D8902E"), "rayend": hexa("F3C566"), "glow": hexa("FFC65A"), "dark": k.rgb(58, 34, 24), "mask": k.rgb(190, 142, 88), "skin": k.rgb(92, 62, 48), "nose": k.rgb(44, 32, 30), "iris": k.rgb(206, 134, 44)}
L_BOX = ((-2.1, -1.2, -0.1), (2.1, 1.1, 2.9))
L_BODY = ((0, 0.08, 2.1, 0.3), (0, 0.04, 1.78, 0.45), (0, 0.06, 1.38, 0.43), (0, 0.16, 1.0, 0.31), (0, 0.28, 0.66, 0.2), (0, 0.32, 0.36, 0.13), (0, 0.24, 0.12, 0.075), (0, 0.1, 0.05, 0.05))
L_ARM = (A((0.4, 0.04, 1.93)), A((0.95, 0.1, 1.5)), A((1.42, -0.04, 1.0)), A((1.58, -0.12, 0.76)), A((1.76, -0.2, 0.42)))
L_EYE, L_LOOK, L_SIZE = A((0.205, -0.6, 2.4)), unit((0.36, -1, -0.02)), 0.118
L_COLLAR, L_FACE = A((0, 0.1, 2.16)), unit((0, -1, 0.12))
L_RAYS = (  # degrees from the top (+ = own left), length, lean to the front, twist
    (4, 1.14, -6, 8), (36, 0.74, 8, -12), (62, 1.06, -4, 10), (91, 0.7, 10, 6), (117, 0.94, 2, -10), (143, 0.62, 12, 8),
    (-27, 0.8, 9, 12), (-57, 1.1, -5, -8), (-88, 0.76, 7, 10), (-112, 1.0, 0, -6), (-141, 0.66, 12, -10),
)


def l_mouth(p):
    return 2.135 - 0.25 * p[:, 0] ** 2


def l_trunk(p):
    d = chain(flat(p, 0, 1.12), L_BODY, 5)
    d = su(0.15, d, ell(both(p), (0.3, 0.06, 1.95), (0.24, 0.28, 0.24)))  # shoulders
    return su(0.1, d, ell(both(p), (0.17, -0.22, 1.72), (0.22, 0.2, 0.3)))


def l_skull(p):
    q = both(p)
    d = ell(p, (0, -0.3, 2.36), (0.43, 0.38, 0.36))
    d = su(0.1, d, ell(p, (0, -0.6, 2.22), (0.24, 0.22, 0.17)))
    d = su(0.06, d, ell(p, (0, -0.74, 2.26), (0.13, 0.09, 0.08)))  # blunt nose
    d = su(0.1, d, ell(q, (0.26, -0.42, 2.2), (0.17, 0.2, 0.16)))  # cheek
    return su(0.08, d, chain(q, ((0.08, -0.62, 2.52, 0.05), (0.22, -0.6, 2.56, 0.075), (0.37, -0.42, 2.48, 0.06)), 4))  # brow


def l_head(p):
    d = cut(0.03, l_skull(p), np.linalg.norm(both(p) - L_EYE, axis=1) - L_SIZE * 1.0)
    for x in (-1, 1):
        d = cut(0.02, d, ell(p, (x * 0.05, -0.83, 2.25), (0.022, 0.03, 0.018)))
    return d


def l_arm(p):
    q = both(p)
    a, b, c, h, _ = L_ARM
    return chain(q, ((*a, 0.23), (*(a * 0.45 + b * 0.55), 0.19), (*b, 0.155), (*(b * 0.55 + c * 0.45), 0.175), (*c, 0.115), (*h, 0.125)), 4)


def l_field(p):
    d = su(0.16, l_trunk(p), l_head(p))
    d = su(0.14, d, l_arm(p))
    slot = np.maximum(np.abs(p[:, 2] - l_mouth(p)) - 0.02, p[:, 1] + 0.56 + 0.6 * p[:, 0] ** 2)
    return cut(0.02, d, np.maximum(slot, np.abs(p[:, 0]) - 0.2))


def l_paint(p, n):
    x, y, z = p.T
    b = bumps(p, 3.0, 7)
    c = blend(L["fur"], L["tip"], step(b + n[:, 2] * 0.4, 0.1, 1.0) * 0.45)
    c = blend(c, L["dark"], step(-n[:, 2] - b * 0.2, 0.3, 0.9) * 0.5)
    q = both(p)
    head = l_skull(p) < np.minimum(l_trunk(p), l_arm(p)) + 0.03
    face = np.linalg.norm((q - A((0.0, -0.74, 2.34))) / A((0.36, 0.34, 0.31)), axis=1)
    c = blend(c, L["mask"], (1 - step(face, 0.75, 1.1)) * head)
    a, e = L_EYE + (-0.02, 0, 0), L_EYE + (0.2, 0.16, -0.13)  # the dark stripe runs from the eye down to the cheek
    t = np.clip((q - a) @ (e - a) / ((e - a) @ (e - a)), 0, 1)
    stripe = np.linalg.norm(q - a - t[:, None] * (e - a), axis=1)
    c = blend(c, L["dark"], (1 - step(stripe, 0.11, 0.19)) * head * 0.9)
    c = blend(c, L["nose"], (1 - step(np.linalg.norm((p - A((0, -0.82, 2.285))) / A((1.2, 1, 0.8)), axis=1), 0.05, 0.12)))
    inside = (np.abs(z - l_mouth(p)) < 0.04) * (y < -0.5) * (l_skull(p) < -0.05)
    c = blend(c, L["nose"], inside * 1.0)
    hand = step(np.linalg.norm(q - L_ARM[3], axis=1) * -1, -0.3, -0.14)
    return blend(c, L["skin"], hand)


def solmellow():
    rows = [
        ("body", "", (0, 0.05, 1.72), "root: chest with the glow, rises and sinks with every breath"),
        ("head", "body", (0, -0.06, 2.16), "calm head, turns slowly"),
        ("jaw", "head", (0, -0.5, 2.14), "lower jaw, negative rx opens"),
        ("lids", "head", (0, L_EYE[1], L_EYE[2]), "both upper eyelids; negative rx shuts them"),
        ("belly", "body", (0, 0.1, 1.24), "lower body, swings after"), ("tail_1", "belly", (0, 0.2, 0.84), "tail"), ("tail_2", "tail_1", (0, 0.31, 0.5), "tail"), ("tail_3", "tail_2", (0, 0.28, 0.22), "tip of the tail"),
        ("arm_l", "body", L_ARM[0], "upper arm"), ("forearm_l", "arm_l", L_ARM[1], "forearm with the long fur"), ("hand_l", "forearm_l", L_ARM[2], "hand"), ("fingers_l", "hand_l", L_ARM[3], "three long blunt fingers, curl together"),
    ]
    roots, ways = [], []
    up = unit(np.cross(L_FACE, (-1, 0, 0)))
    up = up if up[2] > 0 else -up
    for i, (a, long, lean, twist) in enumerate(L_RAYS):
        a = math.radians(a)
        way = A((1, 0, 0)) * math.sin(a) + up * math.cos(a)
        roots.append(L_COLLAR + way * A((0.3, 0.3, 0.26)))
        ways.append(unit(way + L_FACE * math.sin(math.radians(lean))))
        rows.append((f"ray_{i + 1}", "body", tuple(roots[-1]), f"ray of the collar at {L_RAYS[i][0]} degrees from the top (+ = own left); all breathe together"))
    rig = Rig(rows)
    trunk_bones = ["head", "body", "belly", "tail_1", "tail_2", "tail_3"]
    cuts = [((0, -0.06, 2.13), (0, 0.55, -1), 0.13), ((0, 0.08, 1.24), (0, 0.15, -1), 0.24), ((0, 0.2, 0.84), (0, 0.3, -1), 0.17), ((0, 0.31, 0.5), (0, 0.1, -1), 0.14), ((0, 0.28, 0.22), (0, -0.5, -1), 0.1)]

    def weigh(p):
        w = rig.along(p, trunk_bones, cuts)
        h = rig.at["head"]
        jaw = step(-(p[:, 2] - l_mouth(p)), -0.01, 0.01) * step(-p[:, 1], 0.5, 0.62) * (p[:, 2] > 1.95)
        w[:, rig.at["jaw"]] = w[:, h] * jaw
        w[:, h] *= 1 - jaw
        left = p[:, 0] > 0
        arms = [rig.limb(p, [f"{b}_{q}" for b in ("arm", "forearm", "hand")], (0.13, 0.08), L_ARM[3] * ((1, 1, 1) if q == "l" else (-1, 1, 1))) for q in "lr"]
        return share([(np.minimum(l_trunk(p), l_skull(p)), w), (l_arm(p), np.where(left[:, None], *arms))], 0.06)

    parts = [flesh(l_field, L_BOX, 2170, l_paint, weigh, spots=[((0.08, -0.72, 2.14), 0.3, 0.36), (tuple(L_EYE), 0.26, 0.5)], cell=0.022, base=0.17, sharp=0.2)]

    # eyes: amber with a level pupil, half hidden under the lid
    def level(a):
        c, s_ = abs(math.cos(a)), abs(math.sin(a))
        return 1 / ((c / 0.56) ** 4 + (s_ / 0.2) ** 4) ** 0.25

    for side in (1, -1):
        flip = A((side, 1, 1))
        parts += eye(rig, "head", L_EYE * flip, L_LOOK * flip, L_SIZE, (k.rgb(18, 14, 14), L["iris"], L["nose"]), pupil=level, rings=(0.5, 0.86, 1.15, 1.7), sides=14, shine=(-0.3, 0.27))
        parts.append(socket(rig, "head", L_EYE * flip, L_LOOK * flip, L_SIZE, (L["nose"], L["dark"]), sides=12, crest=1.16, opening=1.08))
        v, n, c = [], [], []
        for i, high in enumerate((29, 35, 58, 85, 115)):  # eyelid: part of a sphere around the axis through both eyes
            for j in range(9):
                a, b = math.radians(-78 + 156 * j / 8), math.radians(high)
                b += math.radians((7, 7, 3, 0, 0)[i]) * (0.6 - math.sin(a))  # the outer corner hangs: a mild look
                m = A((math.sin(a), -math.cos(a) * math.cos(b), math.cos(a) * math.sin(b)))
                v.append(L_EYE * flip + m * L_SIZE * (1.035 if i == 0 else 1.1))
                n.append(m + A((0, 0, -0.8 if i == 0 else 0)))
                c.append(blend(L["dark"], L["mask"], A([(0.15, 0.55, 0.5, 0.3, 0.2)[i]]))[0])
        f = [(i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j) for i in range(4) for j in range(8)]
        parts.append(outward(Part(v, f, unit(A(n)), c, rig.only("lids", len(v)))))

    # fingers: long, blunt, padded at the end
    hand, far = L_ARM[3], unit(L_ARM[4] - L_ARM[3])
    across = unit(np.cross(far, (0.35, 0.2, 0.3)))

    def finger_weights(p):
        go = step((p - hand) @ far, -0.03, 0.13)[:, None]
        return rig.only("hand_l", len(p)) * (1 - go) + rig.only("fingers_l", len(p)) * go

    for i, (spread, long) in enumerate(((-0.34, 0.37), (0.0, 0.43), (0.34, 0.36))):
        go = unit(far + across * spread)
        at = hand + across * spread * 0.24 + far * 0.02
        bend = unit(np.cross(across, far)) * 0.05
        path = [(*at, 0.075, 0.07), (*(at + go * long * 0.45 + bend), 0.064, 0.06), (*(at + go * long * 0.85 + bend * 0.6), 0.07, 0.062), (*(at + go * long), 0.045, 0.04), (*(at + go * long * 1.06), 0.01, 0.01)]
        finger = horn(path, across, 6, 1, lambda p, n, at=at, long=long: blend(L["skin"], L["nose"], step(np.linalg.norm(p - at, axis=1), long * 0.55, long)), finger_weights)
        parts += [finger, finger.mirrored(rig)]

    # collar: thick rays of skin, a keel on the sunny side, every one bent in its own way
    glow = []
    for i, (a, long, lean, twist) in enumerate(L_RAYS):
        root, way = roots[i], ways[i]
        face = unit(L_FACE - way * (L_FACE @ way))
        side = unit(np.cross(way, face))
        sway = (0.14 if i % 2 else -0.11) * long
        line, wide = [], 0.118 if long > 0.9 else 0.098
        for t, w, thick in ((-0.12, 0.7, 0.07), (0.1, 0.85, 0.075), (0.32, 1.12, 0.07), (0.56, 1.1, 0.058), (0.78, 0.74, 0.045), (0.93, 0.36, 0.034), (1.0, 0.08, 0.015)):
            at = root + way * long * t + side * sway * t * t - face * 0.2 * long * max(t, 0) ** 2.2 + face * 0.08 * math.sin(math.pi * max(t, 0))
            line.append((at, wide * w, thick))

        def own(p, bone=f"ray_{i + 1}", root=root, way=way):
            go = step((p - root) @ way, -0.08, 0.14)[:, None]
            return rig.only("body", len(p)) * (1 - go) + rig.only(bone, len(p)) * go

        v, n, c, sides = [], [], [], 6
        for j, (at, w, thick) in enumerate(line):
            turn = math.radians(twist) * j / 3
            s2, f2 = side * math.cos(turn) + face * math.sin(turn), face * math.cos(turn) - side * math.sin(turn)
            t = j / (len(line) - 1)
            for u, h in ((-1, 0.0), (-0.42, 0.55), (0, 1.0), (0.42, 0.55), (1, 0.0), (0, -0.7)):
                v.append(at + s2 * u * w + f2 * h * thick)
                n.append(s2 * u * 0.9 + f2 * (h * 1.1 + (0.25 if h >= 0 else -0.2)))
                tone = blend(L["fur"], L["ray"], step(A([t]), 0.05, 0.38))
                tone = blend(tone, L["rayend"], step(A([t]), 0.5, 1.0) * 0.9)
                tone = blend(tone, k.rgb(168, 86, 36), A([0.5 if h < 0 else 0.45 * (abs(u) == 0.42) * (1 - t)]))
                c.append(tone[0])
        f = [(j * sides + q, j * sides + (q + 1) % sides, (j + 1) * sides + (q + 1) % sides, (j + 1) * sides + q) for j in range(len(line) - 1) for q in range(sides)]
        v = A(v)
        parts.append(outward_rows(Part(v, f, unit(A(n)), c, own(v)), [q[0] for q in line], sides))
        path = []
        for j, (at, w, thick) in list(enumerate(line))[1:6]:
            turn = math.radians(twist) * j / 3
            f2 = face * math.cos(turn) - side * math.sin(turn)
            path.append((*(at + f2 * (thick + 0.006)), (0.034, 0.032, 0.026, 0.018, 0.01)[j - 1], 0.016))
        glow.append(horn(path, side, 4, 1, tint(L["glow"]), own, lit=False))

    # fur: broad layered tongues. Rings around the body, rows along the arms; a tongue is stiff and goes with the skin under it
    def coat(at, out, way, long, wide, light, lift=0.22, curl=0.14):
        base = weigh(at[None])
        parts.append(tuft(at, out, way, long, wide, (blend(L["dark"], L["fur"], A([0.55 + 0.45 * light]))[0], blend(L["fur"], L["tip"], A([light]))[0]), lambda p: np.repeat(base, len(p), axis=0), lift, curl, 0.05, 1.7))

    for row, (z, count, long, wide) in enumerate(((2.06, 15, 0.42, 0.19), (1.88, 18, 0.48, 0.2), (1.66, 20, 0.5, 0.2), (1.44, 20, 0.5, 0.2), (1.22, 18, 0.48, 0.19), (1.02, 16, 0.44, 0.18), (0.82, 13, 0.42, 0.17), (0.63, 10, 0.38, 0.15), (0.45, 8, 0.32, 0.13), (0.28, 5, 0.28, 0.11))):
        y = np.interp(z, [q[2] for q in L_BODY[::-1]], [q[1] for q in L_BODY[::-1]])
        for i in range(count):
            a = (i + 0.5 * (row % 2)) / count * math.tau + 0.13 * math.sin(i * 3.1 + row)
            way = A((math.sin(a), -math.cos(a), 0))
            if 1.3 < z < 2.0 and way[1] < -0.8:
                continue  # here the chest glows
            at, out = surface(l_trunk, A((0, y, z)) + way * 1.2, -way)
            if float(l_arm(at[None])[0]) < 0.02 or float(l_skull(at[None])[0]) < 0.03:
                continue
            wild = 1 + 0.2 * math.sin(i * 2.3 + row * 1.7)
            coat(at, out, A((-way[0] * 0.25 + 0.2 * math.sin(i * 1.9), 0.1, -1)), long * wild, wide, 0.35 + 0.3 * math.sin(i * 4.1 + row))
    for side in (1, -1):
        flip = A((side, 1, 1))
        for a, b, spots, hang in ((L_ARM[0], L_ARM[1], ((0.12, 6), (0.34, 7), (0.56, 6), (0.8, 6)), 0.4), (L_ARM[1], L_ARM[2], ((0.02, 6), (0.22, 7), (0.42, 7), (0.62, 6), (0.82, 6)), 0.42)):
            go = unit(b - a)
            x = unit(np.cross(go, (0, 1, 0)))
            y = np.cross(go, x)
            for row, (t, count) in enumerate(spots):
                for i in range(count):
                    q = (i + 0.5 * (row % 2)) / count * math.tau + 0.3 * side
                    way = x * math.cos(q) + y * math.sin(q)
                    at, out = surface(l_arm, a + (b - a) * t + way * 0.6, -way)
                    if float(l_trunk(at[None])[0]) < 0.02:
                        continue
                    long = hang * (1 + 0.18 * math.sin(i * 2.9 + row * 2 + side)) * (1.15 if way[1] > 0.2 else 0.95)
                    coat(at * flip, out * flip, (go + A((0, 0, -0.35))) * flip, long, 0.165, 0.3 + 0.35 * math.sin(i * 3.7 + row))
        for x, y, z, way, long, wide in ((0.1, -0.56, 2.6, (0.25, 0.3, 0.6), 0.26, 0.17), (0.24, -0.5, 2.62, (0.7, 0.3, 0.4), 0.28, 0.17), (0.36, -0.36, 2.52, (0.9, 0.5, 0.05), 0.28, 0.17), (0.42, -0.34, 2.34, (0.8, 0.5, -0.5), 0.3, 0.18), (0.36, -0.42, 2.18, (0.6, 0.5, -0.8), 0.28, 0.18), (0.22, -0.52, 2.06, (0.3, 0.3, -1), 0.24, 0.16), (0.14, -0.3, 2.7, (0.3, 1, 0.5), 0.3, 0.2)):
            start = A((x, y, z))
            out = unit(start - A((0, -0.25, 2.34)))
            at, out = surface(l_skull, start + out * 0.4, -out)
            parts.append(tuft(at * flip, out * flip, A(way) * flip, long, wide, (L["fur"], blend(L["tip"], L["mask"], A([0.5]))[0]), lambda p: rig.only("head", len(p)), 0.2, 0.1, 0.04, 0.9))

    for row, (high, count) in enumerate(((66, 3), (44, 6), (22, 7))):  # nape and top of the back, behind the collar
        for i in range(count):
            a, e = math.radians(-72 + 144 * (i + 0.5) / count + (7 if row % 2 else -4)), math.radians(high)
            way = A((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
            at, out = surface(l_trunk, A((0, 0.1, 1.98)) + way, -way)
            coat(at, out, (way[0] * 0.5, 0.45, -0.75), 0.42 + 0.05 * math.sin(i * 2.7 + row), 0.24, 0.4 + 0.3 * math.sin(i * 3.3 + row))
    for row, (z, deep, count) in enumerate(((2.58, 0.05, 7), (2.42, 0.1, 8), (2.26, 0.1, 8))):  # back of the head, in front of the collar
        for i in range(count):
            a = math.radians(-105 + 210 * (i + 0.5 * (row % 2)) / count)
            way = A((math.sin(a), math.cos(a), 0.15))
            at, out = surface(l_skull, A((0, -0.25, z)) + way, -way)
            parts.append(tuft(at, out, (0.1 * way[0], 0.35, -1), 0.34 + 0.05 * math.sin(i * 3 + row), 0.19, (L["fur"], blend(L["fur"], L["tip"], A([0.5]))[0]), lambda p: rig.only("head", len(p)), 0.2, 0.1, 0.04, 1.7))

    # the glow in the chest: warm folds between the fur, like embers behind bars
    for x, top, low, wide in ((0.01, 1.93, 1.12, 0.055), (0.17, 1.95, 1.24, 0.045), (-0.15, 1.92, 1.2, 0.045), (0.36, 1.93, 1.42, 0.036), (-0.35, 1.95, 1.38, 0.036)):
        v, n, rows_ = [], [], 8  # they rise from one place and run up to the collar
        for j in range(rows_):
            t = j / (rows_ - 1)
            w = wide * math.sin(math.pi * min(max(t * 0.9 + 0.06, 0.02), 0.98)) ** 0.8
            for u in (-1, 0, 1):
                at, out = surface(l_field, (x * (1 - t) ** 1.4 + 0.015 * math.sin(t * 8 + x * 20) + u * w, -1.0, top + (low - top) * t), (0, 1, 0))
                v.append(at + out * (0.03 if u == 0 else 0.004))
                n.append(out)
        f = [(j * 3 + q, j * 3 + q + 1, (j + 1) * 3 + q + 1, (j + 1) * 3 + q) for j in range(rows_ - 1) for q in range(2)]
        v = A(v)
        glow.append(outward(Part(v, f, n, blend(L["glow"], k.rgb(255, 150, 60), A([0.0 if q % 3 == 1 else 0.7 for q in range(len(v))])), weigh(v), False)))

    def collar(much):
        """+ opens the rays to the front, - lays them back and together."""
        pose = {}
        for i, way in enumerate(ways):
            goal = unit(way * 0.55 + A((0, 1, 0.3))) if much < 0 else unit(way + L_FACE * 0.5)
            if much > 0 and way[2] < -0.15:  # the lowest ones make room for the lifted arms
                goal = unit(way * A((0.5, 1, 1)) + A((0, 0.9, -0.3)))
            pose[f"ray_{i + 1}"] = aim(way, goal, abs(much) * (1 + 0.15 * math.sin(i * 2.1)))
        return pose

    arms = ["arm_{}", "forearm_{}", "hand_{}", "fingers_{}"]

    def hold(left, right=None, body=(0, 0, 0)):
        pose = reach(rig, [q.format("l") for q in arms], L_ARM[4], left, (body,))
        pose.update(reach(rig, [q.format("r") for q in arms], L_ARM[4] * (-1, 1, 1), [A(q) * (-1, 1, 1) for q in (right or left)], (body,)))
        return pose

    poses = {
        "rest": {"head": [-4, 7, 5], "belly": [3, 0, 0], "tail_1": [4, 0, 3], "tail_2": [6, 0, 3], "tail_3": [8, 0, 0], **hold(((0.5, -0.04, -0.86), (0.24, -0.32, -0.92), (0.1, -0.3, -0.95), (0.0, -0.15, -1)), ((0.42, 0.04, -0.9), (0.2, -0.2, -0.96), (0.1, -0.2, -0.95), (-0.05, -0.2, -1)))},
        "curious": {"body": [6, 0, 0], "head": [-2, -6, 12], "jaw": [-7, 0, 0], "lids": [16, 0, 0], "belly": [-8, 0, 0], "tail_1": [-8, 0, 0], "tail_2": [-8, 0, 0], "tail_3": [-10, 0, 0], **collar(0.5), **hold(((0.95, -0.3, 0.02), (0.72, -0.72, 0.1), (0.5, -0.85, 0.15), (0.35, -0.92, -0.1)), ((0.95, -0.25, -0.1), (0.75, -0.68, 0.0), (0.5, -0.85, 0.1), (0.35, -0.92, -0.15)), (6, 0, 0))},
        "shy": {"body": [-4, 0, 0], "head": [-16, 0, 0], "lids": [-22, 0, 0], "belly": [12, 0, 0], "tail_1": [18, 0, 0], "tail_2": [24, 0, 0], "tail_3": [30, 0, 0], **collar(-0.8), **hold(((0.3, -0.5, -0.78), (-0.72, -0.62, 0.34), (-0.85, 0.05, 0.3), (-0.8, 0.45, 0.15)), ((0.32, -0.42, -0.86), (-0.78, -0.6, 0.12), (-0.9, -0.1, 0.1), (-0.8, 0.5, 0.1)), (-4, 0, 0))},
        "step": {"body": [-14, 0, 0], "head": [12, 0, 0], "belly": [-10, 0, 0], "tail_1": [-12, 0, 0], "tail_2": [-14, 0, 0], "tail_3": [-16, 0, 0], **collar(-0.35), **hold(((0.5, 0.45, -0.75), (0.3, 0.5, -0.8), (0.15, 0.55, -0.8), (0.0, 0.7, -0.7)), ((0.55, -0.35, -0.75), (0.3, -0.6, -0.7), (0.15, -0.6, -0.7), (0.0, -0.3, -0.9)), (-14, 0, 0))},
    }
    return {"rig": rig, "parts": parts, "glow": glow, "limit": 6500, "height": 3.4, "poses": poses, "move": {"rest": (0, 0.14, 0)}, "shade": 0.36, "wide": 1.08, "face": (24, 2.9, 2.3), "shift": 0.2, "night": True}


def outward_rows(part, centres, sides):
    """Faces of a swept form look away from its own line."""
    f = []
    for q in part.f:
        m = part.v[list(q)].mean(axis=0)
        row = min(q) // sides
        c = (centres[row] + centres[row + 1]) / 2
        a, b, d = part.v[q[0]], part.v[q[1]], part.v[q[2]]
        f.append(q if np.cross(b - a, d - a) @ (m - c) > 0 else q[::-1])
    part.f = f
    return part


ANIMALS = {"glubbin": glubbin, "hummbo": hummbo, "noctulip": noctulip, "pearlo": pearlo, "solmellow": solmellow}


def main():
    words = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(words[0])
    folder.mkdir(parents=True, exist_ok=True)
    quick = "quick" in words
    names = [w for w in words[1:] if w != "quick"] or list(ANIMALS)
    shapes = [run(name, folder, quick) for name in names]
    if len(names) > 1:
        for yaw, tag in ((60, ""), (0, "_front")):
            picture([[(shape, yaw) for shape in shapes]], folder / f"outline{tag}.png", 256, 1.0, outline=True, lift=0.05)


if __name__ == "__main__":
    main()
