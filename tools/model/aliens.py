"""Aliens of Star Pals as reusable sculpted pieces.
CONTRACT-PLACEHOLDER
"""
import math
import re
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.append(str(Path(__file__).parent))
import kit as k

INK, WHITE = k.rgb(44, 30, 70), (1.0, 1.0, 1.0)
BLUSH, PEACH = k.rgb(255, 132, 152), k.rgb(255, 196, 200)
TINT_SHADE = (0.66, 0.58, 0.80)  # shade of tinted pieces: multiplied with any candy colour it stays clean, never grey
A = np.array

# Distance fields ---------------------------------------------------------------------------------------------------------
# Every soft form is a distance field: p is an (n, 3) array, the answer is < 0 inside.


def turned(p, at, turn=(0, 0, 0)):
    """Points in the frame of a form that sits at `at` and is turned by Euler XYZ."""
    m = Matrix.Rotation(turn[2], 3, "Z") @ Matrix.Rotation(turn[1], 3, "Y") @ Matrix.Rotation(turn[0], 3, "X")
    return (p - A(at, float)) @ A(m)


def ell(p, at, r, turn=None):
    q = turned(p, at, turn) if turn else p - A(at, float)
    r = A(r, float)
    k0, k1 = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / r**2, axis=1)
    return np.where(k1 > 1e-9, k0 * (k0 - 1) / np.maximum(k1, 1e-9), -r.min())


def cone(p, a, b, ra, rb):
    a, b = A(a, float), A(b, float)
    ab = b - a
    t = np.clip((p - a) @ ab / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)


def chain(p, points, steps=5):
    """Round form of changing thickness along (x, y, z, radius) points."""
    path = k.curve(points, steps)
    return np.min([cone(p, a[:3], b[:3], max(a[3], 0.01), max(b[3], 0.01)) for a, b in zip(path, path[1:])], axis=0)


def su(soft, *ds):
    out = ds[0]
    for d in ds[1:]:
        h = np.maximum(soft - np.abs(out - d), 0) / soft
        out = np.minimum(out, d) - h * h * soft / 4
    return out


def sx(soft, a, b):  # what both have in common
    return -su(soft, -a, -b)


def cut(soft, a, b):  # a without b
    return sx(soft, a, -b)


def slab(p, axis, low=None, high=None):
    d = np.full(len(p), -1e3)
    if low is not None:
        d = np.maximum(d, low - p[:, axis])
    if high is not None:
        d = np.maximum(d, p[:, axis] - high)
    return d


def flat(p, axis, amount):
    """Squeezes everything that follows to `amount` along one axis; multiply the distance with `amount` afterwards."""
    q = p.copy()
    q[:, axis] /= amount
    return q


def both(p):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return q


def slope(sdf, p, e=2e-3):
    g = np.stack([sdf(p + A(o) * e) - sdf(p - A(o) * e) for o in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], axis=1)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


# From field to mesh --------------------------------------------------------------------------------------------------------


def skin(sdf, low, high, cell):
    """Surface nets: one point per cell that the surface crosses, one quad per crossed grid edge."""
    axes = [np.arange(l - cell * 2, h + cell * 3, cell) for l, h in zip(low, high)]
    shape = tuple(len(a) for a in axes)
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    d = np.concatenate([sdf(part) for part in np.array_split(grid, max(len(grid) // 200000, 1))]).reshape(shape)
    small = tuple(s - 1 for s in shape)
    total, count = np.zeros((*small, 3)), np.zeros(small)
    corner = lambda o: d[o[0] : shape[0] - 1 + o[0], o[1] : shape[1] - 1 + o[1], o[2] : shape[2] - 1 + o[2]]
    for axis in range(3):
        for i in (0, 1):
            for j in (0, 1):
                a = [i, j]
                a.insert(axis, 0)
                b = list(a)
                b[axis] = 1
                da, db = corner(a), corner(b)
                hit = (da < 0) != (db < 0)
                t = np.where(hit, da / np.where(hit, da - db, 1), 0)
                point = np.broadcast_to(A(a, float), (*small, 3)).copy()
                point[..., axis] = t
                total += point * hit[..., None]
                count += hit
    used = count > 0
    index = np.full(small, -1)
    index[used] = np.arange(used.sum())
    base = np.stack(np.nonzero(used), axis=1)
    verts = (base + total[used] / count[used][:, None]) * cell + A([a[0] for a in axes])
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        here = [slice(None)] * 3
        there = [slice(None)] * 3
        here[axis], there[axis] = slice(0, -1), slice(1, None)
        inside, beyond = d[tuple(here)] < 0, d[tuple(there)] < 0
        for flip, where in ((False, inside & ~beyond), (True, ~inside & beyond)):
            at = np.stack(np.nonzero(where), axis=1)
            at = at[(at[:, u] > 0) & (at[:, v] > 0) & (at[:, u] < shape[u] - 1) & (at[:, v] < shape[v] - 1)]
            ring = []
            for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                c = at.copy()
                c[:, u] += du
                c[:, v] += dv
                ring.append(index[c[:, 0], c[:, 1], c[:, 2]])
            quad = np.stack(ring, axis=1)
            faces.append(quad[:, ::-1] if flip else quad)
    return verts, np.concatenate(faces)


def coords(ob):
    data = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", data)
    return data.reshape(-1, 3)


def write_normals(ob, normals):
    layer = ob.data.attributes.get("NN") or ob.data.attributes.new("NN", "FLOAT_VECTOR", "POINT")
    layer.data.foreach_set("vector", np.asarray(normals, float).ravel())


def smooth_normals(ob):
    """Uses the exact normals of the distance field, so that few triangles still shade like clay."""
    data = np.empty(len(ob.data.vertices) * 3)
    ob.data.attributes["NN"].data.foreach_get("vector", data)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    sharp = ob.data.attributes.get("sharp_edge")
    if sharp:
        ob.data.attributes.remove(sharp)
    ob.data.normals_split_custom_set_from_vertices(data.reshape(-1, 3))


def mesh_object(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    mesh.validate()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def sculpt(sdf, low, high, triangles, paint=None, cell=None, hide=None, shade=0.55, light=0.2, ground=0.0, reach=None, real=False, sharp=None):
    """Field -> even quads -> back onto the exact surface -> painted light. `hide(p)` < 0 drops faces nobody can see."""
    cell = cell or max(h - l for l, h in zip(low, high)) / 64
    ob = mesh_object("Piece", *skin(sdf, low, high, cell))
    k._select([ob])
    goal = triangles
    if hide:
        p = coords(ob)
        faces = A([f.vertices[:] for f in ob.data.polygons])
        seen = 1 - (hide(p)[faces].max(axis=1) < 0).mean()
        goal = triangles / max(seen, 0.2)
    for again in (False, True):
        if again:  # two surfaces met in one cell: Blender's own remesh closes that
            m = ob.modifiers.new("Close", "REMESH")
            m.mode, m.voxel_size = "VOXEL", cell * 0.8
            bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.ops.object.quadriflow_remesh(mode="FACES", target_faces=int(goal / 2), use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=False, seed=1)
        if goal * 0.2 < len(ob.data.polygons) < goal:
            break
    else:
        print("quadriflow gave up, decimate instead")
        m = ob.modifiers.new("Less", "DECIMATE")
        m.ratio = min(goal / (len(ob.data.polygons) * 2), 1)
        bpy.ops.object.modifier_apply(modifier=m.name)
    p = coords(ob)
    for _ in range(4):
        p = p - np.clip(sdf(p), -0.08, 0.08)[:, None] * slope(sdf, p) * 0.9
    ob.data.vertices.foreach_set("co", p.ravel())
    if hide:
        gone = hide(p) < 0
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(gone[v.index] for v in f.verts)], context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
        p = coords(ob)
    ob.data.update()
    normals = slope(sdf, p)
    colors = np.full((len(p), 3), 0.93) if paint is None else np.clip(paint(p, normals), 0, 1)
    k._paint(ob, [tuple(c) for c in colors])
    k.finish(ob, shade=shade, shade_color=(0.62, 0.45, 0.72) if real else TINT_SHADE, light=light, ground=ground, reach=reach, mottled=0.015)
    write_normals(ob, normals)
    smooth_normals(ob)
    return ob


def grey(value):
    return lambda p, n: np.full((len(p), 3), value)


def fade(p, axis, low, high, a, b):
    """Colours or greys from a to b along an axis."""
    t = np.clip((p[:, axis] - low) / (high - low), 0, 1)
    t = (t * t * (3 - 2 * t))[:, None]
    a, b = (A(c if isinstance(c, tuple) else (c,) * 3, float) for c in (a, b))
    return a + (b - a) * t


def over(colors, mask, color):
    color = A(color if isinstance(color, tuple) else (color,) * 3, float)
    return colors + (color - colors) * np.clip(mask, 0, 1)[:, None]


def near(d, width):  # 1 inside, soft edge, 0 outside
    return np.clip(0.5 - d / width, 0, 1)


def disc(outline, height, paint, depth=None, rings=(0, 0.4, 0.7, 0.9, 1.0), sides=24, at=(0, 0), under=0.0):
    """Lens on a surface, seen from -Y: outline(angle) -> (u, v), height(t, u, v) above the surface, depth(u, v) = the surface."""
    depth = depth or (lambda u, v: 0.0)
    verts, colors, faces = [], [], []
    for r, t in enumerate(rings):
        for s in range(1 if t == 0 else sides):
            u, v = outline(s / sides * math.tau)
            u, v = at[0] + u * t, at[1] + v * t
            verts.append((u, -(height(t, u, v) + depth(u, v) - (under if t == 1 else 0)), v))
            colors.append(paint(t, u, v))
    row = lambda r, s: 0 if r == 0 else 1 + (r - 1) * sides + s % sides
    for r in range(len(rings) - 1):
        for s in range(sides):
            a, b, c, d = row(r, s), row(r + 1, s), row(r + 1, s + 1), row(r, s + 1)
            faces.append((a, b, c) if r == 0 else (a, b, c, d))
    ob = mesh_object("Disc", verts, faces)
    k._paint(ob, colors)
    ob.data.update()
    write_normals(ob, [n.vector for n in ob.data.vertex_normals])
    smooth_normals(ob)
    return ob


def done(objects, name="Piece"):
    ob = k.keep(objects, name)
    smooth_normals(ob)
    return ob


def sheet(sdf, starts, ways, thick, value=0.96, closed=True, outside=4.5):
    """A second skin with a clean edge: a grid of rays (rows, columns, 3) laid on the surface. The first row of a closed
    sheet is its middle, the last one the edge that dips into the body."""
    rows, columns = ways.shape[:2]
    p = hits(sdf, starts.reshape(-1, 3), ways.reshape(-1, 3), outside)
    n = slope(sdf, p, 0.02)
    p = (p + n * thick.reshape(-1, 1)).reshape(rows, columns, 3)
    verts, faces = p.reshape(-1, 3), []
    for r in range(rows - 1):
        for c in range(columns if closed else columns - 1):
            a, b = r * columns + c, r * columns + (c + 1) % columns
            faces.append((a, a + columns, b + columns, b))
    ob = mesh_object("Sheet", verts, faces)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(ob.data)
    bm.free()
    if sum(f.normal.dot(Vector(slope(sdf, A([f.center], float), 0.02)[0])) for f in list(ob.data.polygons)[::7]) < 0:
        ob.data.flip_normals()
    k._paint(ob, [(value,) * 3] * len(ob.data.vertices))
    k.finish(ob, shade=0.2, shade_color=TINT_SHADE, light=0.2, ground=0, mottled=0.015, reach=0.3)
    write_normals(ob, [n.vector for n in ob.data.vertex_normals])
    smooth_normals(ob)
    return ob


def cap(sdf, middle, axis, reach, thick=0.045, sides=20, rings=4, value=0.96, outside=4.5):
    """Round patch: everything within reach(angle) radians around `axis`, seen from `middle` inside the body."""
    z = Vector(axis).normalized()
    x = (Vector((1, 0, 0)) if abs(z.x) < 0.8 else Vector((0, 0, 1))).cross(z).normalized()
    y = z.cross(x)
    x, y, z = A(x), A(y), A(z)
    ts = [i / rings * 0.93 for i in range(rings)] + [0.95, 1.0]
    lift = [1] * rings + [0.85, -0.35]
    around = [i / sides * math.tau for i in range(sides)]
    ways = A([[z * math.cos(reach(a) * t) + (x * math.cos(a) + y * math.sin(a)) * math.sin(reach(a) * t) for a in around] for t in ts])
    return sheet(sdf, np.broadcast_to(A(middle, float), ways.shape), ways, np.repeat(A(lift) * thick, sides), value, outside=outside)


# Bodies ----------------------------------------------------------------------------------------------------------------------
# One strong idea each. All 3 studs tall, front -Y, origin at the ground middle.


def floor(p, d, soft=0.2, at=0.0):
    return sx(soft, d, at - p[:, 2])


def blob_body(p):
    """A melting pudding: heavy dome whose hem runs out in soft drips, glaze runs down from the top."""
    d = su(0.6, ell(p, (0, 0.02, 1.62), (1.62, 1.5, 1.32)), ell(p, (0, 0, 0.8), (1.74, 1.62, 0.7)))
    d = su(0.4, d, ell(both(p), (0.95, -0.85, 1.0), (0.62, 0.6, 0.52)))
    for i, (angle, r, far) in enumerate(((-118, 0.46, 1.42), (-62, 0.5, 1.4), (-15, 0.4, 1.62), (28, 0.5, 1.55), (75, 0.42, 1.5), (118, 0.5, 1.5), (160, 0.42, 1.62), (200, 0.48, 1.58))):
        a = math.radians(angle)
        d = su(0.2, d, ell(p, (math.cos(a) * far, math.sin(a) * far * 0.94, 0.3), (r, r, 0.4)))
    return floor(p, d, 0.16)


def blob_glaze():
    drips = ((0.0, 0.44, 0.24), (0.62, 0.7, 0.27), (1.25, 0.5, 0.25), (1.85, 0.72, 0.28), (2.55, 0.5, 0.26), (3.2, 0.66, 0.28), (3.85, 0.86, 0.27), (4.4, 0.36, 0.2), (4.86, 0.46, 0.19), (5.42, 0.9, 0.3))

    def reach(a):
        far = lambda b: abs((a - b + math.pi) % math.tau - math.pi)
        hang = [long * math.sqrt(max(1 - (far(b) / wide) ** 2, 0)) for b, long, wide in drips]
        return 0.74 + 0.94 * sum(h**4 for h in hang) ** 0.25

    return cap(blob_body, (0, 0, 1.45), (0, 0.1, 1), reach, 0.075, sides=84, rings=3)


def bean_body(p):
    """A baby peanut: big head with pouch cheeks on a small sitting tummy, a separate tuft of hair."""
    d = su(0.35, ell(p, (0, 0, 2.02), (1.4, 1.2, 0.98)), ell(both(p), (0.68, -0.22, 1.62), (0.78, 0.86, 0.62)))
    tummy = su(0.3, ell(p, (0, 0.06, 0.72), (0.9, 0.84, 0.72)), ell(p, (0, 0.42, 0.5), (0.72, 0.62, 0.5)))
    d = su(0.3, d, tummy)
    return floor(p, d, 0.14)


def bean_tuft():
    """Three wisps of baby hair, blown to one side."""
    d = lambda p: su(0.07, chain(p, ((0, 0.05, -0.12, 0.17), (0.04, -0.06, 0.2, 0.15), (0.26, -0.22, 0.42, 0.09), (0.46, -0.3, 0.38, 0.03)), 4), chain(p, ((-0.05, 0.05, -0.12, 0.15), (-0.12, -0.04, 0.18, 0.12), (-0.3, -0.16, 0.3, 0.03)), 4), chain(p, ((0.02, 0.1, -0.12, 0.14), (0.0, 0.1, 0.3, 0.12), (0.12, 0.04, 0.56, 0.03)), 4))
    return sculpt(d, (-0.5, -0.5, -0.35), (0.65, 0.4, 0.75), 260, lambda p, n: fade(p, 2, -0.1, 0.5, 0.9, 1.0), cell=0.025)


DROP_TIP = ((0.02, 0.05, 2.32, 0.66), (0.1, 0.03, 2.8, 0.46), (0.4, -0.02, 3.16, 0.31), (0.84, -0.08, 3.16, 0.22), (1.02, -0.12, 2.86, 0.14))


def drop_body(p):
    """A fat raindrop: pear with a heavy bottom, its tip curls over like a nightcap."""
    d = su(0.9, ell(p, (0, 0, 1.14), (1.52, 1.4, 1.14)), cone(p, (0, 0, 1.6), (0.03, 0.05, 2.4), 1.12, 0.6))
    d = su(0.4, d, ell(both(p), (0.98, -0.72, 0.88), (0.6, 0.6, 0.5)))
    return floor(p, d, 0.3)


def puff_core(p):
    return su(0.4, ell(p, (0, -0.12, 1.5), (1.3, 1.22, 1.26)), ell(both(p), (0.68, -0.78, 1.12), (0.6, 0.56, 0.5)))


def puff_fluff(p):
    """A cloud lamb: a mane of cumulus tufts around a heart-shaped bare face."""
    d = ell(p, (0, 0.25, 1.55), (1.42, 1.18, 1.36))
    tufts = [  # x, y, z, radius
        (0.12, -0.62, 2.66, 0.44), (-0.5, -0.5, 2.58, 0.4), (0.68, -0.4, 2.5, 0.42), (0.16, 0.0, 2.88, 0.42), (-0.36, 0.15, 2.8, 0.4),
        (1.2, -0.3, 1.98, 0.46), (1.42, -0.18, 1.3, 0.44), (1.18, -0.3, 0.66, 0.46), (-1.12, -0.34, 2.06, 0.42), (-1.42, -0.2, 1.42, 0.47), (-1.24, -0.28, 0.72, 0.43),
        (0.56, -0.42, 0.36, 0.4), (-0.6, -0.4, 0.38, 0.42), (0.0, -0.4, 0.3, 0.36),
        (0.85, 0.5, 2.4, 0.5), (-0.8, 0.6, 2.35, 0.52), (0.0, 0.85, 2.45, 0.52), (1.3, 0.6, 1.5, 0.52), (-1.3, 0.62, 1.4, 0.52),
        (0.62, 1.1, 1.7, 0.54), (-0.6, 1.14, 1.62, 0.54), (0.95, 0.75, 0.62, 0.5), (-0.95, 0.75, 0.6, 0.5), (0.0, 1.12, 0.85, 0.56), (0.0, 0.4, 0.3, 0.5),
    ]
    for x, y, z, r in tufts:
        d = su(0.13, d, ell(p, (x, y, z), (r, r, r * 0.94)))
    return floor(p, d, 0.12, 0.02)


STAR_ARMS = (  # root, tip, radii: the top one nods, one hand waves
    ((0, 0, 1.75), (0.3, -0.02, 2.72), 0.72, 0.3), ((0.45, 0, 1.6), (1.55, -0.12, 2.02), 0.62, 0.3), ((-0.45, 0, 1.5), (-1.62, -0.06, 1.52), 0.62, 0.3),
    ((0.35, 0, 1.0), (0.92, -0.12, 0.36), 0.66, 0.36), ((-0.35, 0, 1.0), (-0.92, -0.12, 0.36), 0.66, 0.36),
)


def star_body(p):
    """A plump star that stands on two points and waves with a third."""
    d = su(0.3, ell(p, (0, 0, 1.38), (1.02, 0.72, 0.95)), ell(p, (0, -0.28, 1.26), (0.9, 0.62, 0.78)))
    for a, b, ra, rb in STAR_ARMS:
        q = flat(p, 1, 0.86)
        d = su(0.32, d, cone(q, A(a) / (1, 0.86, 1), A(b) / (1, 0.86, 1), ra, rb) * 0.9)
    return floor(p, d, 0.12)


def star_tips():
    rows = []
    for i, (a, b, _, rb) in enumerate(STAR_ARMS):
        way = (Vector(b) - Vector(a)).normalized()
        rows.append(cap(star_body, Vector(b) - way * 0.3, way, lambda t, i=i: 1.32 + 0.14 * math.cos(t * 4 + i), 0.045, sides=18, rings=4, outside=0.8))
    return done(rows)


def jelly_dome(p):
    """A mushroom bell with soft ribs; the frill and the ribbons hang below."""
    angle = np.arctan2(p[:, 1], p[:, 0])
    q = p.copy()
    ribs = 1 + 0.022 * np.cos(angle * 8) * np.clip(2.95 - p[:, 2], 0, 1)
    q[:, :2] /= ribs[:, None]
    d = su(0.5, ell(q, (0, 0, 1.94), (1.58, 1.5, 1.12)), ell(q, (0, 0, 1.62), (1.66, 1.58, 0.5)))
    return sx(0.25, d, 1.34 - p[:, 2])


def jelly_rim(p):
    angle, rho = np.arctan2(p[:, 1], p[:, 0]), np.hypot(p[:, 0], p[:, 1] * 1.05)
    wave = np.cos(angle * 10 + 0.4)
    lip = np.hypot(rho - 1.58 - wave * 0.07, p[:, 2] - 1.4 + wave * 0.03) - 0.17 - wave * 0.03
    skirt = np.hypot(rho - 1.66 - wave * 0.09, (p[:, 2] - 1.26 + wave * 0.05)) - 0.13
    return su(0.18, lip, skirt) * 0.85


def shell_soft(p):
    """A baby snail: big round head, a wavy sole and a little pointed end."""
    head = su(0.4, ell(p, (0, -0.86, 1.1), (1.24, 1.0, 0.96)), ell(both(p), (0.68, -1.28, 0.78), (0.58, 0.52, 0.46)))
    sole = ell(p, (0, 0.2, 0.34), (1.24, 1.55, 0.42))
    angle = np.arctan2(p[:, 1], p[:, 0])
    d = su(0.45, head, sole - 0.05 * np.cos(angle * 9))
    d = su(0.3, d, cone(p, (0, 1.2, 0.3), (0.12, 2.0, 0.24), 0.34, 0.12))
    return floor(p, d, 0.14)


SHELL_AXIS = Vector((0.2, 0.2, 1)).normalized()
SHELL_FOOT = Vector((-0.06, 0.62, 1.12))


def shell_path(out=0.0, count=64):
    """The coil of the house: every turn smaller and higher, leaning back and to one side."""
    side = SHELL_AXIS.cross(Vector((0, 1, 0))).normalized()
    ahead = SHELL_AXIS.cross(side)
    points = []
    for i in range(count + 1):
        t = i / count
        a = math.radians(-60) + t * math.tau * 2.75
        far = 0.84 * (1 - t) ** 0.85 + 0.02
        thick = 0.8 * (1 - t) ** 0.85 + 0.17
        way = side * math.cos(a) + ahead * math.sin(a)
        points.append((*(SHELL_FOOT + SHELL_AXIS * (2.0 * t**0.86) + way * (far + out * thick)), thick))
    return points


def shell_house(p):
    path = shell_path()
    turns = [np.min([cone(p, a[:3], b[:3], a[3], b[3]) for a, b in zip(path[i:], path[i + 1 : i + 24])], axis=0) for i in (0, 23, 46)]
    d = su(0.06, *turns)
    return su(0.1, d, cone(p, SHELL_FOOT, SHELL_FOOT + SHELL_AXIS * 1.3, 0.75, 0.25))


def shell_swirl():
    """A painted ribbon on the crest of the coil."""
    middle, crest = shell_path(0.0, 84), shell_path(1.0, 84)
    axis, starts, ways = A(SHELL_AXIS), [], []
    for i in range(4, 82):
        way = A(crest[i][:3]) - A(middle[i][:3])
        way /= np.linalg.norm(way)
        wide = 0.3 * min((i - 3) / 5, (82 - i) / 14, 1) ** 0.5
        starts.append([middle[i][:3]] * 5)
        ways.append([way * math.cos(b) + axis * math.sin(b) for b in (0.25 - wide * 1.15, 0.25 - wide, 0.25, 0.25 + wide, 0.25 + wide * 1.15)])
    thick = np.tile(A((-0.3, 0.9, 1, 0.9, -0.3)) * 0.04, len(ways))
    return sheet(shell_house, A(starts, float), A(ways, float), thick, closed=False)


def ring_of(p, at, wide, thick, turn=0.0):
    """A soft tyre, filled in the middle."""
    q = turned(p, at, (0, 0, turn))
    rho = np.maximum(np.hypot(q[:, 0], q[:, 1] * 1.06) - (wide - thick), 0)
    return np.hypot(rho, q[:, 2]) - thick


def worm_main(p):
    """A caterpillar sitting up: big head, soft tyres, the rest curls round to the side and ends in a heart."""
    head = su(0.4, ell(p, (0, -0.2, 2.1), (1.3, 1.16, 0.92)), ell(both(p), (0.7, -0.62, 1.78), (0.66, 0.62, 0.52)))
    d = su(0.05, head, ring_of(p, (0.0, 0.05, 0.72), 1.02, 0.26), ell(p, (1.4, 0.62, 0.42), (0.4, 0.5, 0.42), (0, 0, 0.5)))
    return floor(p, d, 0.1)


def worm_rings(p):
    d = su(0.05, ring_of(p, (0, 0, 1.14), 0.9, 0.25), ring_of(p, (0, 0.08, 0.26), 1.16, 0.28), ell(p, (0.98, 0.5, 0.46), (0.42, 0.58, 0.46), (0, 0, 0.3)))
    for side in (-1, 1):  # two tiny hands
        d = su(0.1, d, cone(p, (side * 0.6, -0.55, 1.12), (side * 0.7, -0.95, 1.02), 0.17, 0.18))
    return floor(p, d, 0.1)


def lit(p, n, low=0.0, high=3.0, belly=None):
    """Near-white coat: a touch deeper below, clear on top; `belly` = field of a lighter spot."""
    c = fade(p, 2, low, high, (0.83, 0.78, 0.89), (0.97, 0.96, 0.95))
    return c if belly is None else over(c, near(belly, 0.5), 1.0)


BOX = ((-2.2, -2.0, -0.05), (2.2, 2.0, 3.4))


SPOTS = {  # x, z or direction from the middle, radius: always three to five, never even
    "blob": ((0, 0, 1.6), ((-0.5, -0.45, 1, 0.42), (0.35, -0.62, 1, 0.27), (0.85, 0.1, 0.8, 0.36), (-0.9, 0.5, 0.45, 0.34), (0.1, 0.9, 0.6, 0.42))),
    "bean": ((0, 0, 2.0), ((-0.62, -0.5, 0.75, 0.34), (-0.95, 0.0, 0.42, 0.24), (0.8, 0.0, 0.7, 0.36), (0.3, 0.8, 0.5, 0.38), (-0.5, 0.9, 0.2, 0.28))),
    "drop": ((0, 0, 1.3), ((-0.6, -0.4, 0.95, 0.32), (0.9, -0.1, 0.65, 0.36), (-0.95, 0.4, 0.4, 0.38), (0.3, 1, 0.5, 0.4))),
    "puff": ((0, 0.2, 1.6), ((-0.55, -0.3, 1, 0.4), (0.4, -0.25, 1, 0.34), (1, 0.1, 0.5, 0.42), (-1, 0.2, 0.1, 0.36), (0.1, 1, 0.5, 0.46))),
    "star": ((0, 0, 1.5), ((0.14, -0.4, 1, 0.2), (-0.75, -0.42, 0.5, 0.17), (1.0, -0.3, 0.32, 0.18), (0.2, 1, 0.1, 0.34))),
    "jelly": ((0, 0, 1.6), ((-0.55, -0.6, 1, 0.3), (0.2, -0.45, 1, 0.38), (0.85, -0.2, 0.7, 0.34), (-0.9, 0.3, 0.6, 0.38), (0.2, 0.9, 0.6, 0.44))),
    "shell": ((-0.04, 0.5, 1.3), ((-0.8, -0.35, 0.35, 0.36), (-0.1, -0.5, 0.95, 0.3), (0.9, -0.2, 0.3, 0.36), (0.2, 1, 0.3, 0.42), (-0.7, 0.8, 0.5, 0.32))),
    "worm": ((0, -0.2, 2.05), ((-0.6, -0.3, 0.95, 0.3), (0.42, -0.42, 1, 0.23), (0.95, 0.15, 0.6, 0.34), (-0.4, 0.9, 0.5, 0.38))),
}


def whole(kind):
    """Everything that belongs to a body, as one field: extras are set onto this."""
    return {
        "blob": blob_body, "bean": bean_body, "star": star_body,
        "drop": lambda p: np.minimum(drop_body(p), chain(p, DROP_TIP)),
        "puff": lambda p: np.minimum(puff_core(p), puff_fluff(p)),
        "jelly": lambda p: np.minimum(jelly_dome(p), jelly_rim(p)),
        "shell": lambda p: np.minimum(shell_soft(p), shell_house(p)),
        "worm": lambda p: np.minimum(worm_main(p), worm_rings(p)),
    }[kind]


# Sockets -----------------------------------------------------------------------------------------------------------------------


def hits(sdf, starts, ways, outside=4.5):
    """First points of the surface when coming from far outside towards `starts`."""
    starts, ways = np.atleast_2d(A(starts, float)), np.atleast_2d(A(ways, float))
    ways = ways / np.linalg.norm(ways, axis=1, keepdims=True)
    far = np.full(len(ways), float(outside))
    for _ in range(140):
        d = sdf(starts + ways * far[:, None])
        far = np.where((d < 0.002) | (far < 0), far, far - np.maximum(d * 0.7, 0.003))
    return starts + ways * np.maximum(far, 0)[:, None]


def hit(sdf, start, way):
    return Vector(hits(sdf, start, way)[0])


def frame(at, out=None, up=None, roll=0.0):
    """`out`: -Y of the piece looks there (faces). `up`: +Z of the piece looks there (things that grow)."""
    if out is not None:
        y = -Vector(out).normalized()
        x = y.cross(Vector((0, 0, 1))).normalized()
    else:
        z = Vector(up).normalized()
        x = Vector((0, 1, 0)).cross(z).normalized()
        y = z.cross(x)
    m = Matrix((x, y, x.cross(y))).transposed()
    m = m @ Matrix.Rotation(roll, 3, "Y")
    return Matrix.Translation(at) @ m.to_4x4()


FACES = {  # eyes: x, z, width, height, roundness, lid (0..1 cut from above), tilt; mouth z; cheek x, z
    "blob": dict(eye=(0.8, 1.42), size=(0.78, 0.88), power=2.1, lid=0.0, tilt=0.0, mouth=1.1, cheek=(1.16, 1.02), kind="smile"),
    "bean": dict(eye=(0.7, 1.86), size=(0.72, 0.92), power=2.2, lid=0.0, tilt=0.06, mouth=1.52, cheek=(1.02, 1.46), kind="smile"),
    "drop": dict(eye=(0.7, 1.42), size=(0.76, 0.9), power=2.0, lid=0.08, tilt=-0.1, mouth=1.1, cheek=(1.1, 1.0), kind="o"),
    "puff": dict(eye=(0.6, 1.46), size=(0.74, 0.9), power=2.1, lid=0.0, tilt=0.08, mouth=1.16, cheek=(0.92, 1.06), kind="smile"),
    "star": dict(eye=(0.5, 1.6), size=(0.58, 0.8), power=2.3, lid=0.0, tilt=0.0, mouth=1.28, cheek=(0.78, 1.2), kind="tooth"),
    "jelly": dict(eye=(0.76, 2.0), size=(0.8, 0.82), power=2.0, lid=0.0, tilt=0.0, mouth=1.74, cheek=(1.14, 1.68), kind="o"),
    "shell": dict(eye=(0.64, 1.2), size=(0.74, 0.84), power=2.2, lid=0.12, tilt=0.08, mouth=0.88, cheek=(0.96, 0.78), kind="smile"),
    "worm": dict(eye=(0.68, 2.04), size=(0.78, 0.8), power=2.0, lid=0.0, tilt=0.0, mouth=1.7, cheek=(1.02, 1.64), kind="tooth"),
}
GROW = {  # middle of the head, directions for ears and antennae, the crown, places for the rest
    "blob": dict(head=(0, 0, 1.5), antenna=(0.42, -0.1, 1), ear=(0.85, 0, 1), top=(0, -0.1, 1), fin=(0, 0.35, 1), side=(1.2, 0.05, 1.15), back=(0, 1, 0.85), arm=None, foot=None, neck=0.62),
    "bean": dict(head=(0, 0, 2.0), antenna=(0.42, 0.1, 1), ear=(0.75, 0.1, 1), top=(0, 0.12, 1), fin=(0, 0.45, 1), side=(0.5, 0.2, 0.98), back=(0, 1, 0.62), arm=(0.5, -0.12, 0.95), foot=(0.52, -0.42), neck=1.12),
    "drop": dict(head=(0, 0, 1.3), antenna=(0.6, 0, 1), ear=(0.95, 0, 1), top=(-0.35, -0.1, 1), fin=(0, 1, 0.9), side=(1.2, 0, 1.1), back=(0, 1, 0.7), arm=(1.0, -0.3, 0.92), foot=(0.66, -0.98), neck=0.52),
    "puff": dict(head=(0, 0.1, 1.5), antenna=(0.36, -0.1, 1), ear=(0.75, -0.1, 1), top=(0, -0.05, 1), fin=(0, 0.4, 1), side=(1.1, 0.3, 1.4), back=(0, 1, 0.8), arm=None, foot=(0.55, -0.62), neck=0.6),
    "star": dict(head=(0, 0, 1.5), antenna=(0.24, 0, 1), ear=(0.42, 0.05, 1), top=(0.13, 0, 1), fin=(0.1, 0.5, 1), side=(0.55, 0.45, 1.5), back=(0, 1, 1.0), arm=None, foot=None, neck=0.8),
    "jelly": dict(head=(0, 0, 1.7), antenna=(0.42, -0.05, 1), ear=(0.85, 0, 1), top=(0, -0.05, 1), fin=(0, 0.35, 1), side=(1.3, 0, 1.3), back=(0, 1, 1.4), arm=None, foot=None, neck=1.2),
    "shell": dict(head=(0, -0.8, 1.2), antenna=(0.45, -0.1, 1), ear=(0.85, 0, 1), top=(0, -0.2, 1), fin=(0, 0.6, 1), side=(1.0, 0.4, 1.0), back=(0, 1, 0.35), arm=None, foot=(0.72, -1.28), neck=0.45),
    "worm": dict(head=(0, -0.2, 2.05), antenna=(0.42, 0, 1), ear=(0.62, 0, 1), top=(0, -0.05, 1), fin=(0, 0.45, 1), side=(0.7, 0.2, 1.5), back=(0, 1, 0.6), arm=None, foot=None, neck=1.08),
}


def sockets(kind):
    """Name -> 4x4 frame in body space (Blender). Paired sockets are given for the +X side (`_l`) and mirrored (`_r`)."""
    face, grow, sdf = FACES[kind], GROW[kind], whole(kind)
    skin_of = {"puff": puff_core, "shell": shell_soft, "worm": worm_main}.get(kind, sdf)
    out, pairs = {}, {}

    def on_face(x, z, roll=0.0, squash=1.0):
        at = hit(skin_of, (x, 0, z), (0, -1, 0))
        n = slope(skin_of, A([at], float), 0.05)[0]
        return frame(at, out=(n[0] * squash, n[1], n[2] * squash), roll=roll)

    def grown(way, sink=0.07, lean=0.6):
        at = hit(sdf, grow["head"], way)
        n = Vector(slope(sdf, A([at], float), 0.08)[0])
        n = n.lerp(Vector(way).normalized(), 1 - lean).normalized()
        return frame(at - n * sink, up=n)

    pairs["eye"] = on_face(*face["eye"], roll=face["tilt"], squash=0.85)
    pairs["cheek"] = on_face(*face["cheek"])
    out["mouth"] = on_face(0, face["mouth"], squash=0.7)
    pairs["antenna"] = grown(grow["antenna"])
    pairs["ear"] = grown(grow["ear"], 0.12)
    out["top"] = grown(grow["top"], 0.05, 0.4)  # leaf, crown
    out["fin_top"] = grown(grow["fin"], 0.1)
    x, y, z = grow["side"]
    at = hit(sdf, (0, y, z), (1, 0, 0))
    pairs["side"] = Matrix.Translation(at - Vector((0.1, 0, 0)))  # side fins
    back = hit(sdf, (x * 0.4, 0, max(z, 1.2)), (0, 1, 0))
    pairs["wing"] = Matrix.Translation(back - Vector((0, 0.12, 0)))
    at = hit(sdf, (0, 0, grow["back"][2]), (0, 1, 0))
    out["tail"] = Matrix.Translation(at - Vector((0, 0.14, 0))) @ Matrix.Rotation(-0.75, 4, "Z") @ Matrix.Scale(1.12, 4)  # peeks out at the side
    if grow["arm"]:
        x, y, z = grow["arm"]
        pairs["arm"] = Matrix.Translation(hit(sdf, (0, y, z), (1, 0, 0)) - Vector((0.1, 0, 0)))
    if grow["foot"]:
        pairs["foot"] = Matrix.Translation((*grow["foot"], 0)) @ Matrix.Rotation(0.18, 4, "Z")
    z = grow["neck"]
    out["scarf_end"] = frame(hit(sdf, (-0.55, 0, z), (0, -1, 0)) + Vector((0, -0.16, -0.05)), out=(-0.35, -1, 0))
    out["medal"] = frame(hit(sdf, (0, 0, z), (0, -1, 0)) + Vector((0, -0.2, -0.12)), out=(0, -1, 0))
    if kind == "drop":
        out["drop_tip"] = Matrix.Translation(DROP_TIP[0][:3])
    if kind == "worm":
        out["worm_tail"] = Matrix.Translation((1.5, 0.75, 0.45))
    if kind == "bean":
        out["tuft"] = Matrix.Translation(hit(sdf, (0, 0, 2.0), (0, -0.22, 1)) - Vector((0, 0, 0.04)))
        out["hat"] = Matrix.Translation((0, 0.05, 2.35))
        out["pompom"] = Matrix.Translation((0.05, 0.12, 3.24))
    if kind == "jelly":
        for i, (x, y) in enumerate(((-1.05, -0.6), (-0.36, -1.08), (0.44, -1.02), (1.08, -0.5), (0.5, 0.8), (-0.6, 0.75))):
            out[f"tentacle_{i + 1}"] = Matrix.Translation((x, y, 1.26)) @ Matrix.Rotation(math.atan2(y, x) + math.pi / 2, 4, "Z")
    if kind == "puff":
        for i in range(9):
            a = math.radians(-28 + i * 236 / 8)
            way = Vector((math.cos(a), 0, math.sin(a)))
            out[f"ray_{i + 1}"] = Matrix.Translation(Vector((0, 0.18, 1.52)) + Vector((way.x * 1.62, 0, way.z * 1.5))) @ Matrix.Rotation(math.pi / 2 - a, 4, "Y")
    mirror = Matrix.Diagonal((-1, 1, 1, 1))
    for name, m in pairs.items():
        out[name + "_l"], out[name + "_r"] = m, mirror @ m @ mirror
    return out


# Pieces ------------------------------------------------------------------------------------------------------------------------


def eye(kind):
    face = FACES[kind]
    w, h = face["size"]
    m = sockets(kind)["eye_l"]
    skin_of = {"puff": puff_core, "shell": shell_soft, "worm": worm_main}.get(kind, whole(kind))
    out = (m.to_3x3() @ Vector((0, -1, 0))).normalized()

    def ground(u, v):  # how far the body falls away under the eye, the same for both sides
        values = []
        for x in (u, -u):
            p = m @ Vector((x, 0, v))
            values.append(max((hit(skin_of, p - out * 0.6, out) - p).dot(out), -0.3))
        return sum(values) / 2

    def outline(a):
        c, s = math.cos(a), math.sin(a)
        q = 2 / face["power"]
        u, v = abs(c) ** q * math.copysign(w / 2, c), abs(s) ** q * math.copysign(h / 2, s)
        return u, min(v, h / 2 * (1 - face["lid"]) + 0.04 * (1 - (2 * u / w) ** 2))

    dome = lambda t: 0.105 * math.sqrt(max(1 - t**2.4, 0)) - 0.012
    top, low = k.rgb(38, 25, 62), k.rgb(92, 72, 158)

    def paint(t, u, v):
        c = k.mix(low, top, min(max((v / h + 0.42) / 0.5, 0), 1))
        return k.mix(c, k.rgb(30, 20, 50), max(t - 0.7, 0) * 2.4)

    cache = {}
    base = lambda u, v: cache.setdefault((round(u, 4), round(v, 4)), ground(u, v))
    above = lambda u, v: dome(min(math.hypot(2 * u / w, 2 * v / h), 1))
    parts = [disc(outline, lambda t, u, v: dome(t), paint, base, rings=(0, 0.45, 0.75, 0.92, 1), sides=24, under=0.03)]
    glint = lambda x, z, rx, rz: disc(lambda a: (math.cos(a) * rx, math.sin(a) * rz), lambda t, u, v: above(u, v) + 0.012 - t * 0.008, lambda t, u, v: WHITE, base, rings=(0, 1), sides=14, at=(x * w, z * h))
    parts += [glint(-0.16, 0.19 - face["lid"] * 0.5, w * 0.17, h * 0.155), glint(0.2, -0.1, w * 0.075, h * 0.065)]
    return done(parts)


def iris(kind):
    """Lower glow of the eye, tinted by the game: a crescent that makes the look warm."""
    face = FACES[kind]
    w, h = face["size"]
    m = sockets(kind)["eye_l"]
    skin_of = {"puff": puff_core, "shell": shell_soft, "worm": worm_main}.get(kind, whole(kind))
    out = (m.to_3x3() @ Vector((0, -1, 0))).normalized()

    def base(u, v):
        values = []
        for x in (u, -u):
            p = m @ Vector((x, 0, v))
            values.append(max((hit(skin_of, p - out * 0.6, out) - p).dot(out), -0.3))
        return sum(values) / 2 + 0.105 * math.sqrt(max(1 - min(math.hypot(2 * u / w, 2 * v / h), 1) ** 2.4, 0)) - 0.004

    verts, colors, faces = [], [], []
    for i in range(13):
        c = -1 + i / 6
        arch = math.sqrt(max(1 - c * c, 0))
        for j in range(3):
            t = j / 2  # 0 upper edge, 1 lower edge
            u, v = c * w * 0.36, (-0.15 - arch * (0.06 + t * 0.2)) * h
            verts.append((u, -(0.006 + base(u, v)), v))
            colors.append((0.62 + 0.38 * t,) * 3)
    for i in range(12):
        for j in range(2):
            a = i * 3 + j
            faces.append((a, a + 1, a + 4, a + 3))
    ob = mesh_object("Iris", verts, faces)
    k._paint(ob, colors)
    ob.data.update()
    write_normals(ob, [n.vector for n in ob.data.vertex_normals])
    return done([ob])


def eye_sparkle():
    """Four-point star, laid on the eye of species with style "sparkle"."""
    def outline(a):
        r = 0.035 + 0.085 * abs(math.cos(a * 2)) ** 5
        return math.cos(a) * r, math.sin(a) * r * 1.15
    return done([disc(outline, lambda t, u, v: 0.092 - t * 0.008, lambda t, u, v: WHITE, rings=(0, 1), sides=24, at=(0.17, 0.17))])


def bent(points, r=1.45):
    return [(x, (x * x + z * z) / (2 * r) + y, z, t) for x, y, z, t in points]


def eye_happy():
    arc = [(-0.36, 0, -0.13, 0.035), (-0.24, 0, 0.08, 0.065), (0, 0, 0.18, 0.08), (0.24, 0, 0.08, 0.065), (0.36, 0, -0.13, 0.035)]
    return sculpt(lambda p: chain(p, bent(arc), 4), (-0.5, -0.15, -0.3), (0.5, 0.25, 0.3), 260, shade=0.1, light=0)


def eye_sleepy():
    arc = [(-0.36, 0, 0.1, 0.035), (-0.22, 0, -0.07, 0.06), (0, 0, -0.14, 0.07), (0.22, 0, -0.07, 0.06), (0.36, 0, 0.1, 0.035)]
    lashes = [((-0.27, 0, -0.03, 0.045), (-0.42, -0.03, -0.14, 0.018)), ((0.27, 0, -0.03, 0.045), (0.42, -0.03, -0.14, 0.018)), ((-0.14, 0, -0.11, 0.045), (-0.22, -0.03, -0.25, 0.018)), ((0.14, 0, -0.11, 0.045), (0.22, -0.03, -0.25, 0.018))]
    return sculpt(lambda p: su(0.03, chain(p, bent(arc), 4), *[chain(p, bent(l), 1) for l in lashes]), (-0.5, -0.15, -0.3), (0.5, 0.25, 0.3), 380, shade=0.1, light=0)


def mouth(kind):
    dark, deep, tongue = k.rgb(140, 46, 78), k.rgb(98, 28, 62), k.rgb(255, 128, 140)
    curve = lambda u, v: 0.018 - (u * u + v * v) / 8  # nearly flat: the cheeks bulge beside it
    if kind == "o":
        ring = lambda w, h: (lambda a: (math.cos(a) * w, math.sin(a) * h))
        return done([
            disc(ring(0.115, 0.135), lambda t, u, v: 0.022 - 0.03 * t**6, lambda t, u, v: k.mix(deep, dark, t), curve, rings=(0, 0.6, 0.9, 1), sides=18, under=0.05),
            disc(ring(0.07, 0.05), lambda t, u, v: 0.036 - 0.012 * t, lambda t, u, v: tongue, curve, rings=(0, 0.6, 1), sides=14, at=(0, -0.065)),
        ])
    w, h = 0.27, 0.27

    def outline(a):  # a wide soft D: upper edge sags a little, corners turn up
        c, s = math.cos(a), math.sin(a)
        if s >= 0:
            return c * w, 0.055 * c * c - 0.012 * s
        return abs(c) ** 0.85 * math.copysign(w, c), -abs(s) ** 0.8 * h + 0.055 * c * c

    def lick(a):
        c, s = math.cos(a), math.sin(a)
        return c * 0.135, s * (0.06 if s > 0 else 0.062)

    parts = [
        disc(outline, lambda t, u, v: 0.024 - 0.034 * t**6, lambda t, u, v: k.mix(deep, dark, min(max(-v / h, 0), 1)), curve, rings=(0, 0.6, 0.9, 1), sides=26, at=(0, 0.06), under=0.05),
        disc(lick, lambda t, u, v: 0.044 - 0.02 * t * t, lambda t, u, v: k.mix(tongue, k.rgb(232, 96, 118), max(v + 0.12, 0) * 4), curve, rings=(0, 0.6, 1), sides=16, at=(0, -0.128)),
    ]
    if kind == "tooth":
        parts.append(disc(lambda a: (math.cos(a) * 0.05, max(math.sin(a), -1) * 0.055 if math.sin(a) < 0 else math.sin(a) * 0.015), lambda t, u, v: 0.05 - 0.016 * t * t, lambda t, u, v: k.rgb(255, 252, 246), curve, rings=(0, 0.6, 1), sides=12, at=(0.09, 0.05)))
    return done(parts)


def cheek():
    def paint(t, u, v):
        return k.mix(k.rgb(255, 128, 150), k.rgb(255, 158, 172), t)
    return done([disc(lambda a: (math.cos(a) * 0.2, math.sin(a) * 0.115), lambda t, u, v: 0.02 - 0.03 * t**4, paint, lambda u, v: -(u * u + v * v) / 1.9, rings=(0, 0.6, 0.88, 1), sides=16)])


def arm():
    d = lambda p: su(0.08, chain(p, ((-0.08, 0, 0.04, 0.2), (0.16, -0.05, -0.14, 0.2), (0.3, -0.14, -0.4, 0.25))), cone(p, (0.2, -0.2, -0.24), (0.14, -0.4, -0.22), 0.13, 0.1))
    return sculpt(d, (-0.35, -0.6, -0.75), (0.65, 0.3, 0.35), 280, lambda p, n: fade(p, 2, -0.6, 0, 0.98, 0.9))


def foot():
    def d(p):
        f = ell(p, (0, 0.02, 0.2), (0.35, 0.46, 0.27))
        for x, y in ((-0.2, -0.36), (0, -0.44), (0.2, -0.36)):
            f = su(0.05, f, ell(p, (x, y, 0.15), (0.135, 0.15, 0.15)))
        return floor(p, f, 0.08)
    return sculpt(d, (-0.5, -0.7, 0), (0.5, 0.6, 0.6), 300, lambda p, n: fade(p, 1, -0.6, 0.1, 0.99, 0.9))


def antenna_stem():
    d = lambda p: chain(p, ((0, 0, -0.1, 0.13), (0.02, 0, 0.2, 0.075), (0.12, -0.04, 0.5, 0.06), (0.26, -0.12, 0.72, 0.06)))
    return sculpt(d, (-0.2, -0.3, -0.25), (0.45, 0.2, 0.85), 180, grey(0.92))


def antenna_bulb():
    d = lambda p: su(0.12, ell(p, (0.33, -0.16, 0.86), (0.27, 0.26, 0.25)), cone(p, (0.36, -0.16, 0.98), (0.47, -0.13, 1.25), 0.17, 0.05))
    return sculpt(d, (0, -0.5, 0.55), (0.65, 0.15, 1.35), 220, lambda p, n: over(fade(p, 2, 0.6, 1.2, 0.82, 0.97), near(ell(p, (0.24, -0.4, 0.94), (0.09, 0.12, 0.08)), 0.06), 1.0))


def ear_shape(kind):
    """Outer form and hollow of an ear, root at the origin, for the +X side."""
    if kind == "round":
        q = lambda p: turned(p, (0.05, 0, 0.42), (0.1, 0.12, 0))
        outer = lambda p: su(0.2, ell(q(p), (0, 0, 0), (0.56, 0.21, 0.54)), cone(p, (0, 0, -0.12), (0, 0, 0.2), 0.3, 0.3))
        hollow = lambda p: ell(q(p), (0, -0.2, -0.01), (0.37, 0.16, 0.37))
    else:  # long: a leaf-shaped desert ear, its tip falls outwards
        path = ((-0.02, 0, -0.1, 0.26), (0.02, 0, 0.4, 0.5), (0.12, 0, 0.95, 0.47), (0.34, 0, 1.45, 0.26), (0.66, 0, 1.66, 0.07))
        inner = ((0.0, 0, 0.12, 0.1), (0.03, 0, 0.48, 0.33), (0.13, 0, 0.95, 0.3), (0.32, 0, 1.32, 0.12), (0.4, 0, 1.4, 0.05))
        outer = lambda p: chain(flat(p, 1, 0.42), path) * 0.6
        hollow = lambda p: chain(flat(p + A((0, 0.17, 0)), 1, 0.5), inner) * 0.6
    return outer, hollow


def ear(kind, inner=False):
    outer, hollow = ear_shape(kind)
    box = ((-0.65, -0.3, -0.3), (0.75, 0.3, 1.05)) if kind == "round" else ((-0.6, -0.35, -0.4), (0.85, 0.35, 1.85))
    cupped = lambda p: cut(0.06, outer(p), hollow(p))
    if inner:  # the soft lining lies in the hollow
        u0, v0 = (0.05, 0.42) if kind == "round" else (0.12, 0.72)

        def outline(a):
            way = A((math.cos(a), 0, math.sin(a)))
            r = np.arange(0.05, 1.0, 0.01)
            inside = hollow(A((u0, -0.17, v0)) + r[:, None] * way) < -0.015
            far = r[np.argmin(inside)] if not inside.all() else 1.0
            return way[0] * far, way[2] * far

        depth = lambda u, v: -hit(cupped, (u, 0.0, v), (0, -1, 0)).y
        return done([disc(outline, lambda t, u, v: 0.02 - 0.035 * t**4, lambda t, u, v: (0.84 + 0.16 * min(max(v / 1.2, 0), 1) - (1 - t) * 0.06,) * 3, depth, rings=(0, 0.4, 0.75, 0.93, 1), sides=22, at=(u0, v0))])
    return sculpt(cupped, *box, 360 if kind == "round" else 420, lambda p, n: fade(p, 2, 0, box[1][2], 0.9, 0.97), cell=0.025)


def ear_nub():
    d = lambda p: su(0.1, chain(p, ((0, 0, -0.1, 0.2), (0.05, 0, 0.2, 0.17), (0.16, -0.04, 0.42, 0.17))), ell(p, (0.2, -0.05, 0.54), (0.24, 0.22, 0.2)))
    return sculpt(d, (-0.3, -0.35, -0.35), (0.55, 0.3, 0.85), 240, lambda p, n: fade(p, 2, 0, 0.7, 0.84, 1.0))


def fan(p, ribs, thick, web):
    """A fin: round ribs that spread from the root, a thinner web between them."""
    q = flat(p, 1, thick)
    d = np.min([cone(q, a, b, ra, rb) for a, b, ra, rb in ribs], axis=0) * thick
    return su(0.1, d, *web(p)) if web else d


def fin_side():
    ribs = [((0, 0, 0), (0.86, 0.34, 0.42), 0.22, 0.24), ((0, 0, 0), (1.08, 0.44, 0.04), 0.22, 0.25), ((0, 0, 0), (0.88, 0.38, -0.32), 0.22, 0.22)]
    d = lambda p: su(0.16, *[cone(flat(p, 1, 0.55), a, b, ra, rb) * 0.7 for a, b, ra, rb in ribs], ell(p, (0.66, 0.25, 0.04), (0.56, 0.12, 0.5), (0, 0, 0.38)))
    return sculpt(d, (-0.3, -0.3, -0.7), (1.5, 0.75, 0.75), 340, lambda p, n: fade(p, 0, 0, 1.3, 0.82, 1.0))


def fin_top():
    ribs = [((0, -0.1, 0), (0, -0.1, 0.62), 0.2, 0.17), ((0, 0.05, 0), (0, 0.4, 0.78), 0.2, 0.18), ((0, 0.2, 0), (0, 0.78, 0.52), 0.2, 0.16)]
    d = lambda p: su(0.16, *[cone(flat(p, 0, 0.6), a, b, ra, rb) * 0.7 for a, b, ra, rb in ribs], ell(p, (0, 0.28, 0.32), (0.08, 0.42, 0.36)))
    return sculpt(d, (-0.3, -0.45, -0.3), (0.3, 1.1, 1.1), 340, lambda p, n: fade(p, 2, 0, 0.95, 0.82, 1.0))


def ear_fin():
    ribs = [((0, 0, 0), (0.62, 0.05, 0.98), 0.17, 0.13), ((0, 0, 0), (0.88, 0.05, 0.6), 0.17, 0.13), ((0, 0, 0), (0.22, 0.05, 1.05), 0.17, 0.12)]
    d = lambda p: su(0.14, *[cone(flat(p, 1, 0.6), a, b, ra, rb) * 0.7 for a, b, ra, rb in ribs], ell(p, (0.36, 0.02, 0.52), (0.36, 0.07, 0.42), (0, 0.5, 0)))
    return sculpt(d, (-0.35, -0.3, -0.3), (1.15, 0.35, 1.3), 320, lambda p, n: fade(p, 2, 0, 1.1, 0.82, 1.0))


def wing():
    """A plump little fairy wing: big upper lobe with a scalloped edge, small lower lobe."""
    def d(p):
        q = turned(p, (0, 0, 0), (0, 0, 0.32))
        lobes = su(0.12, ell(q, (0.95, 0, 0.62), (0.72, 0.1, 0.4), (0, -0.55, 0)), ell(q, (1.2, 0, 0.36), (0.42, 0.1, 0.3), (0, -0.1, 0)), ell(q, (0.45, 0, 0.2), (0.5, 0.11, 0.25), (0, -0.4, 0)))
        lower = su(0.1, ell(q, (0.62, 0.02, -0.26), (0.5, 0.095, 0.27), (0, 0.45, 0)), ell(q, (0.85, 0.02, -0.3), (0.24, 0.09, 0.22)))
        return su(0.07, lobes, lower, cone(q, (-0.05, 0, 0), (0.3, 0, 0.05), 0.12, 0.1))

    def paint(p, n):
        r = np.hypot(p[:, 0], p[:, 2])
        c = over(fade(p, 0, 0, 1.5, 0.84, 1.0), np.zeros(len(p)), 1.0)
        angle = np.arctan2(p[:, 2], p[:, 0])
        veins = np.max([np.clip(1 - np.abs(angle - a) * r / 0.05, 0, 1) for a in (0.62, 0.36, -0.42)], axis=0) * (r < 1.15) * (r > 0.3)
        return over(c, veins * 0.6, 0.78)

    return sculpt(d, (-0.25, -0.2, -0.75), (1.75, 0.8, 1.2), 460, paint, cell=0.028)


def leaf():
    """A sprout with two leaves of unequal size. Real greens, never tinted."""
    fresh, deep = k.rgb(150, 220, 92), k.rgb(104, 190, 86)
    stem = k.tube([(0, 0, -0.12, 0.13), (0.02, 0, 0.18, 0.075), (0.0, -0.02, 0.44, 0.07)], deep, sides=8, steps=3)
    big = k.leaf([(0.0, 0, 0.42), (0.42, -0.06, 0.78), (0.92, -0.1, 0.78), (1.2, -0.12, 0.5)], 0.72, fresh, thick=0.07, fold=0.3, cells=3)
    small = k.leaf([(0.0, 0, 0.42), (-0.32, -0.08, 0.72), (-0.68, -0.14, 0.76), (-0.92, -0.18, 0.6)], 0.56, k.mix(fresh, deep, 0.35), thick=0.065, fold=0.3, cells=3)
    ob = k.finish(k.keep([stem, big, small]), shade=0.5, light=0.3, ground=0, smooth_angle=180)
    write_normals(ob, [n.vector for n in ob.data.vertex_normals])
    smooth_normals(ob)
    return ob


def leaf_bud():
    """A closed blossom between the leaves."""
    def d(p):
        f = ell(p, (0, -0.03, 0.62), (0.15, 0.15, 0.24))
        for i in range(4):
            a = i / 4 * math.tau + 0.5
            f = su(0.03, f, ell(p, (math.cos(a) * 0.12, math.sin(a) * 0.12 - 0.03, 0.56), (0.13, 0.13, 0.19)))
        return f
    return sculpt(d, (-0.35, -0.4, 0.3), (0.35, 0.35, 0.95), 240, lambda p, n: fade(p, 2, 0.4, 0.85, 0.8, 1.0))


def crown_ring():
    """A soft royal band with five round points."""
    def d(p):
        a, rho = np.arctan2(p[:, 0], -p[:, 1]), np.hypot(p[:, 0], p[:, 1])
        up = np.abs(np.cos(a * 2.5)) ** 1.6
        high = 0.24 + 0.36 * up
        out = 0.6 + p[:, 2] * 0.16
        q = np.stack([np.abs(rho - out) - 0.045, np.abs(p[:, 2] - high / 2) - high / 2 + 0.05], axis=1)
        band = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - 0.05
        return su(0.05, band * 0.75, np.hypot(rho - 0.62, p[:, 2] - 0.03) - 0.105)
    return sculpt(d, (-0.9, -0.9, -0.15), (0.9, 0.9, 0.8), 620, lambda p, n: fade(p, 2, 0, 0.6, 0.86, 1.0), cell=0.03)


def crown_gems():
    """Drops on the points of the crown and one big heart stone in front."""
    def d(p):
        f = np.full(len(p), 9.0)
        for i in range(5):
            a = i / 5 * math.tau
            f = np.minimum(f, ell(p, (math.sin(a) * 0.69, -math.cos(a) * 0.69, 0.7), (0.125, 0.125, 0.14)))
        return np.minimum(f, ell(p, (0, -0.69, 0.28), (0.11, 0.09, 0.13)))
    return sculpt(d, (-0.9, -0.9, 0.05), (0.9, 0.9, 0.95), 420, lambda p, n: fade(p, 2, 0.5, 0.85, 0.8, 1.0), cell=0.026)


def ray():
    """One flame of the sun mane."""
    d = lambda p: chain(flat(p, 1, 0.62), ((0, 0, -0.15, 0.36), (0.0, 0, 0.16, 0.43), (0.05, 0, 0.5, 0.3), (0.16, 0, 0.8, 0.14)), 4) * 0.8
    return sculpt(d, (-0.55, -0.35, -0.6), (0.55, 0.35, 1.1), 200, lambda p, n: fade(p, 2, 0, 0.9, 0.82, 1.0))


def plume(p):
    """A fat brush of a tail that curls up."""
    d = chain(p, ((0, 0, 0, 0.17), (0.08, 0.42, 0.02, 0.26), (0.18, 0.86, 0.3, 0.42), (0.12, 0.98, 0.82, 0.42), (-0.06, 0.82, 1.26, 0.22), (-0.2, 0.62, 1.46, 0.05)))
    d = su(0.08, d, chain(p, ((0.3, 1.0, 0.62, 0.3), (0.46, 1.16, 1.0, 0.18), (0.5, 1.14, 1.24, 0.04)), 3), chain(p, ((0.0, 1.1, 0.4, 0.3), (-0.2, 1.36, 0.7, 0.16), (-0.24, 1.44, 0.92, 0.04)), 3))
    return d


def tail_dip(p):
    a = np.arctan2(p[:, 0] - 0.13, p[:, 1] - 0.95)
    return 0.86 + 0.13 * np.abs((a / math.tau * 7) % 1 * 2 - 1) - p[:, 2]


def tail(tip=False):
    box = ((-0.6, -0.3, -0.35), (0.8, 1.7, 1.65))
    if tip:
        return sculpt(lambda p: sx(0.1, plume(p) - 0.06, tail_dip(p)), *box, 380, lambda p, n: fade(p, 2, 0.8, 1.5, 0.9, 1.0), hide=lambda p: plume(p) - 0.005, cell=0.03)
    return sculpt(plume, *box, 380, lambda p, n: fade(p, 2, 0, 1.0, 0.86, 0.96), hide=lambda p: tail_dip(p) + 0.12, cell=0.032)


def scarf(kind):
    """Two loose wraps that follow the body at its neck."""
    z0, body = GROW[kind]["neck"], whole(kind)

    def d(p):
        a, out = np.arctan2(p[:, 1], p[:, 0]), body(p)
        f = [np.hypot((out - 0.05) * 1.05, p[:, 2] - z0 - lift - wave * np.sin(a + phase)) - r for lift, wave, phase, r in ((0.15, 0.06, 0.4, 0.2), (-0.15, 0.07, 2.6, 0.22))]
        folds = 0.012 * np.sin(a * 13 + p[:, 2] * 5)
        return (su(0.06, *f) + folds) * 0.85

    return sculpt(d, (-2.3, -2.2, z0 - 0.6), (2.3, 2.2, z0 + 0.6), 620, lambda p, n: fade(p, 2, z0 - 0.4, z0 + 0.35, 0.82, 0.96), hide=lambda p: body(p) + 0.01, cell=0.045, reach=0.4)


def scarf_end():
    """The loose end: hangs from the knot, two pale stripes, a fringe."""
    def d(p):
        q = turned(p, (0, 0, 0), (0.12, 0.14, 0))
        f = np.linalg.norm(np.maximum(np.abs(q - A((0, -0.04, -0.46))) - A((0.2 , 0.02, 0.4)), 0), axis=1) - 0.075
        f = su(0.12, f, ell(q, (0, -0.02, -0.02), (0.25, 0.17, 0.2)))
        for i in range(4):
            f = su(0.03, f, cone(q, (-0.2 + i * 0.133, -0.04, -0.9), (-0.22 + i * 0.147, -0.05, -1.12), 0.068, 0.05))
        return f

    def paint(p, n):
        stripes = np.max([near(np.abs(p[:, 2] + z) - 0.045, 0.03) for z in (0.62, 0.8)], axis=0)
        return over(np.full((len(p), 3), 0.8), stripes, 1.0)

    return sculpt(d, (-0.5, -0.4, -1.35), (0.5, 0.4, 0.3), 460, paint, cell=0.028)


def medal():
    d = lambda p: su(0.03, ell(p, (0, -0.02, 0), (0.27, 0.09, 0.27)), np.hypot(np.hypot(p[:, 0], p[:, 2]) - 0.22, p[:, 1] + 0.03) - 0.055)
    return sculpt(d, (-0.35, -0.2, -0.35), (0.35, 0.15, 0.35), 220, lambda p, n: over(np.full((len(p), 3), 0.84), near(np.hypot(p[:, 0], p[:, 2]) - 0.13, 0.04), 1.0))


def hat_shape(p):
    a = np.arctan2(p[:, 1], p[:, 0])
    dome = ell(p, (0, 0, 0.12), (1.33, 1.18, 0.84)) - 0.02 * np.cos(a * 16) * np.clip(1.1 - p[:, 2], 0, 1)
    return sx(0.1, su(0.2, dome, ell(p, (0.04, 0.06, 0.72), (0.5, 0.45, 0.3))), 0.0 - p[:, 2])


def hat():
    return sculpt(hat_shape, (-1.5, -1.4, -0.1), (1.5, 1.4, 1.1), 560, lambda p, n: fade(p, 2, 0, 0.9, 0.84, 0.97), cell=0.05, hide=lambda p: p[:, 2] - 0.02)


def hat_band():
    def d(p):
        a = np.arctan2(p[:, 1], p[:, 0])
        rho = np.hypot(p[:, 0] / 1.34, p[:, 1] / 1.19)
        return (np.hypot((rho - 1) * 1.26, (p[:, 2] - 0.06) * 0.8) - 0.15 - 0.014 * np.cos(a * 22)) * 0.85
    return sculpt(d, (-1.7, -1.5, -0.25), (1.7, 1.5, 0.35), 560, lambda p, n: fade(p, 2, -0.1, 0.2, 0.86, 1.0), cell=0.042, reach=0.3)


def pompom():
    def d(p):
        f = ell(p, (0, 0, 0.26), (0.3, 0.3, 0.29))
        for i in range(16):
            z = 1 - (i + 0.5) / 8
            a, r = i * 2.4, math.sqrt(1 - z * z)
            f = su(0.05, f, ell(p, (math.cos(a) * r * 0.25, math.sin(a) * r * 0.25, 0.26 + z * 0.25), (0.13, 0.13, 0.13)))
        return f
    return sculpt(d, (-0.45, -0.45, -0.2), (0.45, 0.45, 0.72), 320, lambda p, n: fade(p, 2, 0, 0.5, 0.88, 1.0))


def spots(kind):
    middle, places = SPOTS[kind]
    body = {"puff": puff_fluff, "shell": shell_house, "worm": worm_main, "jelly": jelly_dome}.get(kind, whole(kind))
    rows = []
    for i, (*way, r) in enumerate(places):
        far = (hit(body, middle, way) - Vector(middle)).length
        rows.append(cap(body, middle, way, lambda a, i=i: r / far * (1 + 0.07 * math.cos(a * 2 + i)), 0.035, sides=16, rings=2))
    return done(rows)


def tentacle(long=True):
    """A ribbon that ends in a curl; it hangs from the frill."""
    if long:
        path = ((0, 0, 0.1, 0.26), (0.06, -0.06, -0.3, 0.25), (-0.06, -0.02, -0.68, 0.2), (0.08, -0.12, -1.0, 0.16), (0.32, -0.16, -0.98, 0.13), (0.33, -0.16, -0.72, 0.08))
    else:
        path = ((0, 0, 0.1, 0.27), (-0.05, -0.05, -0.25, 0.26), (0.05, -0.08, -0.6, 0.22), (0.14, -0.12, -0.88, 0.13))
    return sculpt(lambda p: chain(p, path), (-0.35, -0.4, -1.2), (0.5, 0.35, 0.35), 260 if long else 200, lambda p, n: fade(p, 2, -1.0, 0, 1.0, 0.84))


def shifted(sdf, at):
    return lambda p: sdf(p + A(at, float))


def body(kind):
    paint = {
        "blob": lambda p, n: over(lit(p, n), near(ell(p, (0, -1.5, 0.7), (1.0, 0.7, 0.5)), 0.6), 1.0),
        "bean": lambda p, n: lit(p, n),
        "drop": lambda p, n: lit(p, n),
        "puff": lambda p, n: over(lit(p, n), near(ell(p, (0, -1.2, 1.2), (0.9, 0.6, 0.7)), 0.8), 1.0),
        "star": lambda p, n: over(lit(p, n), near(ell(p, (0, -0.8, 1.1), (0.7, 0.4, 0.5)), 0.5), 1.0),
        "jelly": lambda p, n: lit(p, n, 1.2, 2.8),
        "shell": lambda p, n: lit(p, n, 0, 2.0),
        "worm": lambda p, n: lit(p, n),
    }[kind]
    field = {"blob": blob_body, "bean": bean_body, "drop": drop_body, "puff": puff_core, "star": star_body, "jelly": jelly_dome, "shell": shell_soft, "worm": worm_main}[kind]
    count = {"blob": 1500, "bean": 1500, "drop": 1300, "puff": 600, "star": 1500, "jelly": 1000, "shell": 1000, "worm": 1100}[kind]
    hide = {"puff": lambda p: puff_fluff(p) + 0.08, "shell": lambda p: shell_house(p) + 0.1}.get(kind)
    return sculpt(field, *BOX, count, paint, ground=0.2, hide=hide, reach=0.8)


KINDS = tuple(FACES)
PIECES = {f"body_{kind}": lambda kind=kind: body(kind) for kind in KINDS}
PIECES.update({
    "blob_glaze": blob_glaze, "bean_tuft": bean_tuft,
    "bean_belly": lambda: cap(bean_body, (0, 0, 0.72), (0, -1, -0.12), lambda a: 0.68, 0.04, sides=24, rings=4, value=0.97),
    "drop_belly": lambda: cap(drop_body, (0, 0, 0.85), (0, -1, -0.46), lambda a: 0.36 + 0.24 * abs(math.cos(a)) ** 1.5, 0.04, sides=28, rings=4, value=0.97),
    "drop_tip": lambda: sculpt(shifted(lambda p: chain(p, DROP_TIP), DROP_TIP[0][:3]), (-0.8, -0.8, -0.8), (1.2, 0.8, 1.2), 320, lambda p, n: fade(p, 2, -0.4, 0.8, 0.93, 0.97), hide=lambda p: drop_body(p + A(DROP_TIP[0][:3])) + 0.12, shade=0.3),
    "puff_fluff": lambda: sculpt(puff_fluff, *BOX, 1700, lambda p, n: fade(p, 2, 0, 3, 0.84, 1.0), ground=0.2, hide=lambda p: puff_core(p) + 0.1, shade=0.8, reach=0.5),
    "star_tips": star_tips,
    "jelly_rim": lambda: sculpt(jelly_rim, (-2.2, -2.1, 0.8), (2.2, 2.1, 1.75), 900, lambda p, n: fade(p, 2, 1.05, 1.55, 0.88, 1.0), hide=lambda p: jelly_dome(p) + 0.03, cell=0.05, reach=0.5),
    "tentacle_long": lambda: tentacle(True),
    "tentacle_short": lambda: tentacle(False),
    "shell_house": lambda: sculpt(shell_house, *BOX, 1500, lambda p, n: fade(p, 2, 0.4, 3, 0.86, 0.98), hide=lambda p: shell_soft(p) + 0.1, shade=0.9, reach=0.5),
    "shell_swirl": shell_swirl,
    "worm_rings": lambda: sculpt(worm_rings, *BOX, 900, lambda p, n: lit(p, n, 0, 1.3), ground=0.2, hide=lambda p: worm_main(p) + 0.1, shade=0.7, reach=0.5),
    "worm_tail": lambda: sculpt(lambda p: chain(p, ((0, 0, 0, 0.36), (0.3, -0.04, 0.12, 0.33), (0.44, -0.1, 0.5, 0.26))), (-0.5, -0.6, -0.5), (0.9, 0.5, 0.9), 240, lambda p, n: fade(p, 2, -0.3, 0.7, 0.86, 0.96)),
    "worm_tail_tip": lambda: sculpt(lambda p: su(0.06, *[cone(p, (0.44, -0.1, 0.66), (0.44 + side * 0.2, -0.12, 1.02), 0.13, 0.22) for side in (-1, 1)]), (-0.05, -0.45, 0.4), (0.95, 0.25, 1.35), 240, lambda p, n: fade(p, 2, 0.6, 1.2, 0.84, 1.0)),
})
PIECES.update({f"eye_{kind}": lambda kind=kind: eye(kind) for kind in KINDS})
PIECES.update({f"iris_{kind}": lambda kind=kind: iris(kind) for kind in KINDS})
PIECES.update({
    "eye_sparkle": eye_sparkle, "eye_happy": eye_happy, "eye_sleepy": eye_sleepy,
    "mouth_smile": lambda: mouth("smile"), "mouth_tooth": lambda: mouth("tooth"), "mouth_o": lambda: mouth("o"), "cheek": cheek,
    "arm_l": arm, "foot": foot, "antenna_stem_l": antenna_stem, "antenna_bulb_l": antenna_bulb,
    "ear_round_l": lambda: ear("round"), "ear_round_in_l": lambda: ear("round", True), "ear_long_l": lambda: ear("long"), "ear_long_in_l": lambda: ear("long", True),
    "ear_fin_l": ear_fin, "ear_nub_l": ear_nub, "tail": tail, "tail_tip": lambda: tail(True), "wing_l": wing, "fin_side_l": fin_side, "fin_top": fin_top,
    "leaf": leaf, "leaf_bud": leaf_bud, "crown_ring": crown_ring, "crown_gems": crown_gems, "ray": ray,
    "scarf_end": scarf_end, "medal": medal, "hat": hat, "hat_band": hat_band, "pompom": pompom,
})
PIECES.update({f"scarf_{kind}": lambda kind=kind: scarf(kind) for kind in ("blob", "bean", "drop", "puff")})
PIECES.update({f"spots_{kind}": lambda kind=kind: spots(kind) for kind in KINDS})


def mirrored(ob):
    """The same piece for the other side."""
    copy = ob.copy()
    copy.data = ob.data.copy()
    bpy.context.collection.objects.link(copy)
    data = np.empty(len(copy.data.vertices) * 3)
    copy.data.attributes["NN"].data.foreach_get("vector", data)
    copy.data.transform(Matrix.Diagonal((-1, 1, 1, 1)))
    copy.data.flip_normals()
    write_normals(copy, data.reshape(-1, 3) * A((-1, 1, 1)))
    smooth_normals(copy)
    return copy


# Whole aliens, put together the way AlienBuilder does -------------------------------------------------------------------------


def species(name):
    text = (Path(__file__).parents[2] / "src/shared/Config/Aliens.luau").read_text(encoding="utf-8")
    part = text.split(f'id = "{name}"')[1].split("cute =")[0]
    color = lambda key: k.rgb(*(int(v) for v in re.search(key + r" = rgb\((\d+), (\d+), (\d+)\)", part).groups()))
    return dict(
        body=re.search(r'body = "(\w+)"', part)[1], primary=color("primary"), secondary=color("secondary"), accent=color("accent"),
        style=re.search(r'style = "(\w+)"', part)[1], size=float(re.search(r"size = ([\d.]+)", part)[1]),
        extras=re.findall(r'"(\w+)"', re.search(r"extras = \{(.*?)\}", part)[1]), motion=re.search(r'motion = "(\w+)"', part)[1],
    )


def darker(c, share):
    import colorsys
    h, s, v = colorsys.rgb_to_hsv(*c)
    return colorsys.hsv_to_rgb(h, min(1, s * (1 + share * 0.6)), v * (1 - share))


def recipe(look):
    """What the game has to do: a list of (piece, socket, colour or None, scale)."""
    kind, extras = look["body"], look["extras"]
    one, two, three = look["primary"], look["secondary"], look["accent"]
    has = lambda name: name in extras
    soft = two if kind == "shell" else one  # colour around the face
    rows = [(f"body_{kind}", None, soft)]
    rows += {
        "blob": [("blob_glaze", None, two)], "bean": [("bean_belly", None, two)] + ([("bean_tuft", "tuft", one)] if not (has("leaf") or has("crown") or extras == ["scarf"]) else []), "drop": [("drop_belly", None, two), ("drop_tip", "drop_tip", one)],
        "puff": [("puff_fluff", None, k.mix(one, three, 0.4) if has("crown") else k.mix(one, two, 0.45))], "star": [("star_tips", None, two)],
        "jelly": [("jelly_rim", None, two)] + [("tentacle_long" if i % 2 else "tentacle_short", f"tentacle_{i}", k.mix(three, two, 0.35)) for i in range(1, 7)],
        "shell": [("shell_house", None, one)] + ([] if has("spots") else [("shell_swirl", None, k.mix(one, three, 0.65))]),
        "worm": [("worm_rings", None, two), ("worm_tail", "worm_tail", two), ("worm_tail_tip", "worm_tail", three)],
    }.get(kind, [])
    size = look["size"] / 0.28
    pair = lambda piece, socket, color, scale=1.0: rows.extend(((piece + "_l", socket + "_l", color, scale), (piece + "_r", socket + "_r", color, scale)))
    same = lambda piece, socket, color, scale=1.0: rows.extend(((piece, socket + "_l", color, scale), (piece, socket + "_r", color, scale)))
    pale = max(three) - min(three) < 0.4 * max(three)
    if look["style"] in ("sleepy", "happy"):
        same("eye_" + look["style"], "eye", INK if max(soft) > 0.75 else k.mix(three, WHITE, 0.4), size)
    else:
        same(f"eye_{kind}", "eye", None, size)
        same(f"iris_{kind}", "eye", k.mix(k.mix(one, WHITE, 0.2) if pale else three, WHITE, 0.3 if look["style"] == "sparkle" else 0.12), size)
        if look["style"] == "sparkle":
            same("eye_sparkle", "eye", None, size)
    rows.append(("mouth_" + ("o" if look["style"] == "sleepy" else FACES[kind]["kind"]), "mouth", None))
    same("cheek", "cheek", None)
    places, walks = sockets(kind), look["motion"] not in ("float", "hover")
    if "foot_l" in places and walks:
        same("foot", "foot", darker(soft, 0.08))
    if "arm_l" in places and not (has("wings") or has("fin") or has("crown")):
        pair("arm", "arm", darker(soft, 0.05))
    if has("antenna"):
        pair("antenna_stem", "antenna", darker(one, 0.12))
        pair("antenna_bulb", "antenna", three)
    if has("ears"):
        ear_kind = "nub" if kind == "worm" else "fin" if has("fin") else "long" if kind in ("bean", "star") else "round"
        pair("ear_" + ear_kind, "ear", three if ear_kind in ("nub", "fin") else one)
        if ear_kind in ("round", "long"):
            pair(f"ear_{ear_kind}_in", "ear", k.mix(BLUSH, WHITE, 0.3))
    if has("tail"):
        rows += [("tail", "tail", soft), ("tail_tip", "tail", three)]
    if has("wings"):
        pair("wing", "wing", k.mix(three, WHITE, 0.4))
    if has("fin"):
        pair("fin_side", "side", three)
        rows.append(("fin_top", "fin_top", three))
    if has("leaf"):
        rows += [("leaf", "top", None), ("leaf_bud", "top", three)]
    if has("crown"):
        if kind == "puff":
            rows += [("ray", f"ray_{i + 1}", three if i % 2 == 0 else k.mix(three, k.rgb(255, 226, 120), 0.5), 1.0 if i % 2 == 0 else 0.82) for i in range(9)]
        else:
            rows += [("crown_ring", "top", three), ("crown_gems", "top", darker(two, 0.0))]
    if has("scarf") and kind in ("blob", "bean", "drop", "puff"):
        rows.append((f"scarf_{kind}", None, two if kind == "blob" else three))
        rows.append(("medal", "medal", three) if kind == "blob" else ("scarf_end", "scarf_end", darker(three, 0.04)))
        if kind == "bean" and len(extras) == 1:
            rows += [("hat", "hat", three), ("hat_band", "hat", two), ("pompom", "pompom", two)]
    if has("spots"):
        rows.append((f"spots_{kind}", None, three if kind == "shell" else k.mix(three, two, 0.25)))
    return rows


def alien(name):
    look = species(name)
    places, made, parts = sockets(look["body"]), {}, []
    for piece, socket, color, *scale in recipe(look):
        base = piece[:-2] + "_l" if piece.endswith("_r") else piece
        if base not in made:
            made[base] = PIECES[base]()
        ob = mirrored(made[base]) if piece.endswith("_r") else made[base].copy()
        if not piece.endswith("_r"):
            ob.data = ob.data.copy()
            bpy.context.collection.objects.link(ob)
        normals = np.empty(len(ob.data.vertices) * 3)
        ob.data.attributes["NN"].data.foreach_get("vector", normals)
        m = (places[socket] if socket else Matrix.Identity(4)) @ Matrix.Scale(scale[0] if scale else 1, 4)
        ob.data.transform(m)
        write_normals(ob, normals.reshape(-1, 3) @ A(m.to_3x3().normalized()).T)
        if color:
            layer = ob.data.color_attributes["Col"]
            for row in layer.data:
                row.color = (*(a * b for a, b in zip(row.color[:3], color)), 1)
        parts.append(ob)
    for ob in made.values():
        bpy.data.objects.remove(ob)
    return done(parts, name)


SHOWPIECES = ("fennip", "solmellow")
MODELS = {**PIECES, **{f"alien_{name}": lambda name=name: alien(name) for name in SHOWPIECES}}


def cframe(m):
    """Twelve numbers for CFrame.new in the space of the exported mesh (x, z, -y)."""
    turn = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    r, at = turn @ m.to_3x3() @ turn.transposed(), turn @ m.translation
    return [round(v, 4) for v in (*at, *r[0], *r[1], *r[2])]


def info(name, ob):
    p = coords(ob)
    low, high = p.min(axis=0), p.max(axis=0)
    middle = (low + high) / 2
    data = {"middle": [round(float(v), 4) for v in (middle[0], middle[2], -middle[1])]}  # of the mesh part, seen from its joint
    if name.startswith("body_"):
        data["sockets"] = {key: cframe(m) for key, m in sockets(name[5:]).items()}
    return data


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    small = "--fast" in arguments
    for name in [a for a in arguments[1:] if a != "--fast"] or MODELS:
        k.reset()
        ob = MODELS[name]() if name in MODELS else alien(name[6:])  # alien_<id> works for every cute species
        ob.name = name
        k.export(ob, folder / f"{name}.json", info(name, ob))
        k.render(ob, folder / name, size=400 if small else 720)
        if name.endswith("_l"):
            other = mirrored(ob)
            other.name = name[:-2] + "_r"
            k.export(other, folder / f"{other.name}.json", info(other.name, other))
