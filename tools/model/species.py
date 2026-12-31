"""Animals of the highland: believable species with a skeleton, cut into rigid pieces for Roblox.

  blender -b --factory-startup --python tools/model/species.py -- OUT_DIR hopper glider ridgeback   all pieces + <name>_rig.json
  ... -- OUT_DIR hopper_whole                                                                       one mesh with pictures
  ... -- OUT_DIR hopper_test                                                                        joints turned to their working range

ANIMALS[species] lists the pieces in Blender axes (ground z = 0, animal looks to -Y, 1 unit = 1 stud); every mesh has its origin at
its joint. Exported files are already in ROBLOX axes with the front at -Z: no extra turn is needed. <name>_rig.json, per piece:
  parent, joint    the piece it hangs on (null = root) and the joint in the space of the whole animal, ground at Y = 0
  axis             unit vector, right-hand rule. For all X axes: positive = nose or chin down, leg or tail end backwards/up.
  swing            [from, to] degrees that were modelled to stay closed
  amplitude, speed, phase       moving: angle = offset + amplitude * sin(2 pi * (speed * t + phase)); speed in cycles per second
  idle             the same four numbers for standing still
  weld             true = never turns by itself, goes with its parent (_eyes, _plates, _film, _glow)
  material, clear  Roblox material and Transparency; colours are vertex colours, so leave part.Color white
  middle           centre of the mesh seen from its joint: CFrame of the MeshPart = joint frame * CFrame.new(middle)
`_l` is the animal's own left, `_r` its mirror image; the same angle on both sides is a mirrored movement.

How they move
  hopper     Idle: sits back on its long feet, grazes, one feeler always turns to and fro on its own; every few seconds the head
             snaps up and it chews. Move: both hind legs push at once, body tips forward, tail swings up against it, small arms tucked in;
             short low hops, never a waddle. Startled: freezes with both feelers up, thumps one foot, then three long zigzag leaps with
             the rust-coloured tail vane shown.
  glider     Idle: hangs in the air, wings nearly still, only the outer panels breathe; tendrils drift behind every turn. Move: one slow
             deep stroke, inner wing first, outer panel a third of a beat later, then a long glide with banking. Startled: folds the wings
             down like an umbrella, drops a body length, the glow lines flash once from head to tail, and it shoots off.
  ridgeback  Idle: stands like a rock, one breath every six seconds lifts the back plates; only the eyes follow you. Move: one foot at a time
             (hind left, front left, hind right, front right), shoulders roll, head stays low and level. Startled: it does not flee. It
             stops, lowers the horn shield to the ground, rattles the back plates in a wave from neck to tail and stares.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.append(str(Path(__file__).parent))
import kit as k

A = np.array
SHADE = (0.45, 0.42, 0.5)
C = {
    "rock_light": k.rgb(186, 158, 122), "rock": k.rgb(146, 120, 94), "rock_dark": k.rgb(88, 78, 74), "earth": k.rgb(104, 82, 62), "grass": k.rgb(100, 124, 70),
    "dry": k.rgb(156, 148, 92), "moss": k.rgb(72, 98, 60), "teal": k.rgb(50, 108, 100), "teal_deep": k.rgb(30, 70, 74), "olive": k.rgb(122, 130, 68),
    "rust": k.rgb(200, 106, 52), "bark_dark": k.rgb(58, 48, 46), "bone": k.rgb(206, 190, 158), "glow": k.rgb(96, 240, 220), "ember": k.rgb(255, 138, 58), "black": k.rgb(24, 22, 26),
}

# Distance fields: p is an (n, 3) array, the answer is < 0 inside -----------------------------------------------------------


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


# From field to mesh ----------------------------------------------------------------------------------------------------------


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


def auto_box(sdf, low, high, step=0.12):
    axes = [np.arange(l, h + step, step) for l, h in zip(low, high)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    p = grid[sdf(grid) < step * 0.9]
    return p.min(axis=0) - step * 0.6, p.max(axis=0) + step * 0.6


def light_up(ob, shade=0.45, reach=None):
    k.finish(ob, shade=shade, shade_color=SHADE, light=0.05, ground=0, reach=reach, mottled=0.05, smooth_angle=180)


def sculpt(sdf, triangles, paint, region, cell=None, shade=0.45, fine=0.12):
    """Field -> even quads -> back onto the exact surface -> colour that follows the body."""
    low, high = auto_box(sdf, *region, fine)
    cell = cell or max(high - low) / 60
    verts, faces = skin(sdf, low, high, cell)
    ob = mesh_object("Piece", verts, faces)
    whole_mesh = ob.data.copy()
    whole = coords(ob)
    for again in (0, 1, 2, 3, 4):
        if again:
            ob.data = whole_mesh.copy()
        k._select([ob])
        if again in (1, 3):
            m = ob.modifiers.new("Close", "REMESH")
            m.mode, m.voxel_size = "VOXEL", cell * (0.8 if again == 1 else 1.1)
            bpy.ops.object.modifier_apply(modifier=m.name)
        if again == 4:
            print("MODEL decimated instead of quads", sdf.__name__)
            m = ob.modifiers.new("Less", "DECIMATE")
            m.ratio = min(triangles / (len(ob.data.polygons) * 2), 1)
            bpy.ops.object.modifier_apply(modifier=m.name)
            break
        bpy.ops.object.quadriflow_remesh(mode="FACES", target_faces=int(triangles / 2 * (1, 1, 1.12, 0.92)[again]), use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=False, seed=1)
        now = coords(ob)  # the remesher sometimes swallows a whole toe or finger
        lost = max(np.abs(now.min(axis=0) - whole.min(axis=0)).max(), np.abs(now.max(axis=0) - whole.max(axis=0)).max()) if len(now) else 9
        if triangles * 0.3 < len(ob.data.polygons) < triangles * 0.85 and lost < cell * 4:
            break
    p = coords(ob)
    for _ in range(4):
        p = p - np.clip(sdf(p), -cell * 2, cell * 2)[:, None] * slope(sdf, p) * 0.9
    ob.data.vertices.foreach_set("co", p.ravel())
    ob.data.update()
    n = slope(sdf, p, cell * 0.4)
    k._paint(ob, [tuple(c) for c in np.clip(paint(p, n), 0, 1)])
    light_up(ob, shade)
    write_normals(ob, n)
    smooth_normals(ob)
    return ob


def plain(ob, paint, crisp=None, shade=0.4):
    """Finish for swept and plated forms; `crisp` = angle from which an edge stays hard."""
    if crisp:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(crisp)])
        bm.to_mesh(ob.data)
        bm.free()
    ob.data.update()
    n = A([v.vector[:] for v in ob.data.vertex_normals])
    k._paint(ob, [tuple(c) for c in np.clip(paint(coords(ob), n), 0, 1)])
    light_up(ob, shade)
    write_normals(ob, n)
    smooth_normals(ob)
    return ob


def sweep(points, side, sides=6, steps=3):
    """Limb, feeler or rib along (x, y, z, half width, half thickness); the width lies along `side`."""
    path = [Vector(q) for q in k.curve([p for p in points], steps)]
    verts, faces = [], []
    for i, q in enumerate(path):
        ahead = (Vector(path[min(i + 1, len(path) - 1)][:3]) - Vector(path[max(i - 1, 0)][:3])).normalized()
        across = (Vector(side) - ahead * ahead.dot(Vector(side))).normalized()
        up = across.cross(ahead)
        for s in range(sides):
            a = s / sides * math.tau
            verts.append(Vector(q[:3]) + across * math.cos(a) * max(q[3], 0.004) + up * math.sin(a) * max(q[4], 0.004))
    for i in range(len(path) - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces += [tuple(range(sides))[::-1], tuple(range(len(verts) - sides, len(verts)))]
    return tidy(mesh_object("Sweep", verts, faces))


def tidy(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def plate(points, m, thick, keel=0.0, bend=lambda u, v: 0.0, rough=0.0, seed=0, rings=(0.0, 0.55, 1.0)):
    """Horn or slate plate: outline through (u, v) points in the frame `m` (u = X, v = Z, thickness = Y), thin worn rim, raised middle."""
    n = len(points)
    middle = Vector((sum(p[0] for p in points) / n, sum(p[1] for p in points) / n))
    verts, faces = [], []
    for face in (-1, 1):
        for t in rings[:-1]:
            for p in points[: 1 if t == 0 else n]:
                q = middle.lerp(Vector(p), t)
                jag = noise.noise(Vector((q.x * 1.7 + seed, q.y * 1.7, face))) * rough
                verts.append(m @ Vector((q.x, bend(q.x, q.y) + face * (thick * (1 - 0.45 * t) + keel * (1 - t) + jag), q.y)))
    rim = len(verts)
    for face in (-1, 1):  # a real edge, not a knife
        for p in points:
            verts.append(m @ Vector((p[0], bend(*p) + face * thick * 0.3, p[1])))
    half, last = rim // 2, len(rings) - 1
    for side in (0, 1):
        def row(r, i):
            return side * half if r == 0 else rim + side * n + i % n if r == last else side * half + 1 + (r - 1) * n + i % n
        for r in range(last):
            for i in range(n):
                faces.append((row(r, i), row(r + 1, i), row(r + 1, i + 1)) if r == 0 else (row(r, i), row(r + 1, i), row(r + 1, i + 1), row(r, i + 1)))
    for i in range(n):
        j = (i + 1) % n
        faces.append((rim + i, rim + j, rim + n + j, rim + n + i))
    return tidy(mesh_object("Plate", verts, faces))


def film(points, thick=0.018):
    """Membrane from a grid of points (rows, columns, 3): two skins with a closed rim."""
    rows, columns = points.shape[:2]
    du, dv = np.gradient(points, axis=0), np.gradient(points, axis=1)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    verts = np.concatenate([(points + n * thick).reshape(-1, 3), (points - n * thick).reshape(-1, 3)])
    faces, size = [], rows * columns
    for r in range(rows - 1):
        for c in range(columns - 1):
            a = r * columns + c
            quad = (a, a + 1, a + columns + 1, a + columns)
            faces += [quad, tuple(i + size for i in quad[::-1])]
    edge = [c for c in range(columns)] + [r * columns + columns - 1 for r in range(1, rows)] + [(rows - 1) * columns + c for c in range(columns - 2, -1, -1)] + [r * columns for r in range(rows - 2, 0, -1)]
    faces += [(a, a + size, b + size, b) for a, b in zip(edge, edge[1:] + edge[:1])]
    ob = mesh_object("Film", verts, faces)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(ob.data)
    bm.free()
    return tidy(ob)


def eyeball(at, r, out, paint, detail=2):
    """The half that looks out of the head, with one small highlight."""
    ob = k.blob(at, (2 * r,) * 3, (1, 1, 1), detail=detail)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(Vector(out)) < -0.1], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    parts = [plain(ob, paint, shade=0.05)]
    if r > 0.07:
        way = (Vector(out).normalized() + Vector((0, -0.35, 0.5))).normalized()
        x = way.cross(Vector((0, 0, 1))).normalized()
        y = x.cross(way)
        spot = [Vector(at) + (way + x * math.cos(a) * 0.17 + y * math.sin(a) * 0.17).normalized() * r * 1.015 for a in (i / 6 * math.tau for i in range(6))]
        parts.append(plain(mesh_object("Glint", spot, [tuple(range(6))]), only(k.rgb(232, 236, 226)), shade=0))
    return join(parts)


def lid(p, at, out, r, w):
    """Edge of the eyelid: a ring of skin around the eye."""
    out = A(out, float) / np.linalg.norm(out)
    q = p - A(at, float)
    h = q @ out
    return np.hypot(np.linalg.norm(q - h[:, None] * out, axis=1) - r * 0.93, h - r * 0.3) - w


def strand(points, a, b, side, paint, sides=8, steps=4, shade=0.4):
    """Part of a long tapering form between two of its joints. Both neighbours reach past the joint into each other, a little
    slimmer there, so that no gap opens and no two skins lie in the same place."""
    path = [list(q) for q in k.curve(points, steps)]
    first, last = a * steps, b * steps
    part = [path[i][:] for i in range(first, last + 1)]
    if a > 0:
        near = path[first - 1]
        part = [[*near[:3], near[3] * 0.45, near[4] * 0.45], *part]
        part[1] = [*part[1][:3], part[1][3] * 1.04, part[1][4] * 1.04]
    if b < len(points) - 1:
        beyond = path[last + 1]
        part[-1] = [*part[-1][:3], part[-1][3] * 0.86, part[-1][4] * 0.86]
        part.append([*beyond[:3], beyond[3] * 0.5, beyond[4] * 0.5])
    return plain(sweep(part, side, sides, 1), paint, shade=shade)


def join(objects):
    ob = k.keep(objects)
    smooth_normals(ob)
    return ob


def step(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def blend(a, b, t):
    a, b = (A(C[c] if isinstance(c, str) else c, float) for c in (a, b))
    a = a if a.ndim == 2 else a[None]
    b = b if b.ndim == 2 else b[None]
    return a + (b - a) * np.clip(t, 0, 1)[:, None]


def only(color):
    return lambda p, n: np.tile(A(C[color] if isinstance(color, str) else color, float), (len(p), 1))


# HOPPER: grazes on the high meadows. Spine arched over strong hips, zigzag hind legs, small gripping arms, two long feelers. ------

HOP = ((-1.2, -2.3, 0.0), (1.2, 3.8, 4.2))


def hopper_body(p):
    s = both(p)
    trunk = chain(flat(p, 0, 0.84), ((0, 1.0, 1.44, 0.42), (0, 0.5, 1.64, 0.58), (0, -0.1, 1.72, 0.54), (0, -0.56, 1.86, 0.42), (0, -0.82, 2.06, 0.3))) * 0.88
    d = su(0.25, trunk, ell(p, (0, 0.0, 1.38), (0.4, 0.66, 0.36)))
    d = su(0.06, d, ell(s, (0.31, -0.5, 1.74), (0.15, 0.24, 0.36), (0.45, 0, 0)))  # shoulder blade
    d = su(0.1, d, ell(s, (0.27, 0.82, 1.7), (0.2, 0.42, 0.24), (-0.35, 0, 0)))  # hip
    return su(0.15, d, cone(p, (0, 1.05, 1.44), (0, 1.5, 1.3), 0.32, 0.2))


def hopper_neck(p):
    d = chain(flat(p, 0, 0.85), ((0, -0.66, 1.96, 0.33), (0, -0.88, 2.24, 0.26), (0, -1.02, 2.54, 0.22))) * 0.9
    return su(0.06, d, chain(p, ((0, -0.94, 1.98, 0.13), (0, -1.12, 2.08, 0.2), (0, -1.2, 2.26, 0.15), (0, -1.2, 2.42, 0.08))))  # throat pouch


def hopper_head(p):
    s = both(p)
    d = ell(p, (0, -1.1, 2.64), (0.29, 0.37, 0.3))
    d = su(0.12, d, chain(flat(p, 0, 0.84), ((0, -1.16, 2.62, 0.28), (0, -1.44, 2.53, 0.215), (0, -1.68, 2.38, 0.17), (0, -1.78, 2.23, 0.135)), 5) * 0.9)
    jaw = chain(s, ((0.12, -1.08, 2.44, 0.14), (0.095, -1.38, 2.3, 0.115), (0.085, -1.6, 2.19, 0.085), (0.07, -1.74, 2.15, 0.04)), 5)  # two halves, each works alone
    d = su(0.025, d, jaw)
    d = su(0.05, d, ell(s, (0.17, -1.07, 2.5), (0.14, 0.23, 0.21)))
    d = su(0.1, d, cone(s, (0.19, -1.42, 2.8), (0.23, -1.08, 2.87), 0.04, 0.09))  # brow
    for at, out, r in HOP_EYES:
        d = cut(0.02, d, np.linalg.norm(s - A(at) - A(out) * r * 0.45, axis=1) - r * 0.98)
        d = su(0.02, d, lid(s, at, out, r, r * 0.17))
    return cut(0.03, d, ell(s, (0.09, -1.89, 2.32), (0.035, 0.07, 0.03)))


HOP_EYES = (((0.225, -1.25, 2.7), (0.94, -0.32, 0.1), 0.155), ((0.2, -0.93, 2.79), (0.86, 0.35, 0.36), 0.075))  # a second small pair watches the sky behind


def hopper_thigh(p):
    q = p.copy()
    q[:, 0] = 0.5 + (p[:, 0] - 0.5) / 0.55
    d = chain(q, ((0.42, 0.66, 1.46, 0.4), (0.5, 0.42, 1.24, 0.44), (0.62, 0.05, 1.0, 0.22), (0.66, -0.06, 0.95, 0.14))) * 0.62
    return su(0.05, d, chain(p, ((0.52, 0.36, 1.62, 0.12), (0.63, 0.1, 1.32, 0.15), (0.6, -0.06, 1.0, 0.1))))


def hopper_shank(p):
    return su(0.05, chain(p, ((0.59, -0.08, 0.95, 0.2), (0.6, 0.2, 0.84, 0.205), (0.59, 0.56, 0.65, 0.15), (0.58, 0.88, 0.5, 0.11))), chain(p, ((0.59, 0.24, 0.98, 0.1), (0.585, 0.6, 0.8, 0.08), (0.58, 0.94, 0.55, 0.06))))


HOP_TOES = (((0.5, 0.12, 0.14), (0.38, -0.3, 0.1), (0.25, -0.66, 0.06)), ((0.58, 0.1, 0.15), (0.6, -0.42, 0.11), (0.62, -0.9, 0.06)), ((0.66, 0.12, 0.14), (0.82, -0.26, 0.1), (0.98, -0.58, 0.06)))


def hopper_foot(p):
    """Long raised heel, three splayed toes that lie flat, each with its own pad and claw."""
    d = chain(p, ((0.58, 0.9, 0.5, 0.14), (0.58, 0.55, 0.34, 0.105), (0.58, 0.18, 0.17, 0.12)))
    for a, b, c in HOP_TOES:
        d = su(0.025, d, chain(p, ((*a, 0.1), (*b, 0.095), (c[0], c[1], 0.075, 0.085)), 4))
    return sx(0.03, d, 0.0 - p[:, 2])


def hopper_claws():
    parts = []
    for _, b, c in HOP_TOES:
        way = (Vector(c) - Vector(b)).normalized()
        a, m, t = Vector(c) + way * 0.0 + Vector((0, 0, 0.02)), Vector(c) + way * 0.13 + Vector((0, 0, 0.02)), Vector(c) + way * 0.27
        parts.append(plain(sweep([(*a, 0.05, 0.05), (*m, 0.042, 0.045), (t.x, t.y, 0.015, 0.008, 0.01)], (1, 0, 0), 5, 1), only("black"), shade=0.2))
    return parts


def hopper_arm(p):
    return chain(p, ((0.27, -0.55, 1.62, 0.13), (0.37, -0.5, 1.44, 0.1), (0.4, -0.41, 1.26, 0.06)))


def hopper_hand(p):
    d = chain(p, ((0.4, -0.4, 1.26, 0.08), (0.39, -0.6, 1.13, 0.068), (0.35, -0.8, 1.08, 0.075)))
    for a, b in (((0.3, -1.0, 1.05), (0.26, -1.12, 0.92)), ((0.38, -1.03, 1.07), (0.39, -1.17, 0.94)), ((0.46, -0.96, 1.05), (0.52, -1.06, 0.93)), ((0.25, -0.84, 1.0), (0.19, -0.9, 0.88))):
        d = su(0.02, d, chain(p, ((0.35, -0.82, 1.07, 0.05), (*a, 0.04), (*b, 0.022)), 3))
    return d


def hopper_coat(p, n):
    """Moss back, earth flanks, pale belly; oblique dark bars over the rump, a dark line through the eye."""
    x, y, z = p.T
    spine = np.interp(y, (-2, -1.6, -1.1, -0.8, -0.1, 0.5, 1.2, 2, 3, 3.6), (2.5, 2.7, 2.95, 2.35, 2.2, 2.15, 1.75, 1.3, 1.4, 1.8))
    down = spine - z + (0.25 - n[:, 2] * 0.25)
    c = blend("moss", "earth", step(down, 0.25, 0.75))
    c = blend(c, "rock_light", step(-n[:, 2] + (down - 0.75) * 0.6, 0.05, 0.55))
    bars = np.clip(np.sin((y + down * 0.7) * 8.0) * 3 - 0.4, 0, 1) * step(y, -0.35, 0.3) * (1 - step(down, 0.8, 1.2)) * (z > 0.8)
    c = blend(c, "bark_dark", bars * 0.85)
    head = y < -1.02
    stripe = np.clip(1 - np.abs(z - 2.7 - (y + 1.23) * 0.4) / 0.13, 0, 1) * head * (y > -1.62) * (np.abs(x) > 0.1)
    c = blend(c, "bark_dark", stripe * 0.85)
    c = blend(c, "bark_dark", step(-y, 1.74, 1.86) * (z > 2.2) * 0.8)
    c = blend(c, "rust", np.clip(1 - np.hypot(x * 1.2, y + 1.22) / 0.24, 0, 1) * (z < 2.4) * (z > 1.95) * step(-n[:, 1] - n[:, 2], 0.2, 0.9) * 0.9)  # pouch shows when it calls
    leg = (1 - step(z, 0.75, 0.95)) * (y > -1.05) * (y < 1.1)
    c = blend(c, blend("rock_light", "earth", step(n[:, 2], -0.1, 0.7) * 0.75), leg * 0.8)  # pale feet: they must read against grass
    return c


def hopper_eyes():
    parts = []
    for side in (-1, 1):
        for at, out, r in HOP_EYES:
            way = A((side * out[0], out[1], out[2]))
            def paint(p, n, way=way, r=r):
                face = n @ way
                c = blend("black", k.rgb(176, 112, 40), step(face, 0.4, 0.62) * (r > 0.1))
                return blend(c, "black", (np.abs(n[:, 2] - 0.1) < 0.3) * (face > 0.66) * 1.0)  # level pupil of a grazer
            parts.append(eyeball((side * at[0], at[1], at[2]), r, way, paint, 2 if r > 0.1 else 1))
    return join(parts)


def hopper_scutes():
    """Keeled plates along the spine, largest over the hips."""
    parts = []
    for i in range(11):
        y = -0.62 + i * 0.2
        big = 0.6 + 0.4 * math.sin(math.pi * (i + 1) / 12)
        at = Vector(hits(hopper_body, (0, y, 1.4), (0, 0.0, 1))[0])
        n = Vector(slope(hopper_body, A([at], float))[0])
        back = Vector((1, 0, 0)).cross(n).normalized() * -1
        back = back if back.y > 0 else -back
        w, l, h = 0.13 * big, 0.17 * big, 0.12 * big
        v = [at - back * l - n * 0.03, at + Vector((w, 0, 0)) - n * 0.05, at + back * l * 1.5 + n * h * 0.9, at - Vector((w, 0, 0)) - n * 0.05, at + n * h * 0.75, at + back * l * 0.7 - n * 0.05]
        parts.append(plain(tidy(mesh_object("Scute", v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 5, 2), (5, 3, 2)])), lambda p, n: blend("bark_dark", "rock", step(n[:, 2], 0.2, 0.9)), crisp=20))
    return join(parts)


FEELER = ((0.14, -1.0, 2.8, 0.055, 0.05), (0.22, -0.9, 3.1, 0.075, 0.035), (0.36, -0.62, 3.46, 0.2, 0.03), (0.54, -0.14, 3.72, 0.25, 0.025), (0.72, 0.44, 3.72, 0.15, 0.015), (0.8, 0.9, 3.54, 0.012, 0.01))


def feeler_paint(p, n):
    along = p[:, 1] + 1.0
    c = blend("moss", "earth", step(along, 0.2, 1.4))
    c = blend(c, "bark_dark", np.clip(np.sin(along * 13) * 3, 0, 1) * 0.7 * step(along, 0.3, 0.6))
    return blend(c, "rust", step(-n[:, 2], 0.1, 0.5) * step(along, 0.3, 0.6))


def hopper_vane():
    m = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))  # stands along the tail
    ob = plate([(2.86, 1.28), (3.05, 1.24), (3.35, 1.28), (3.72, 1.52), (3.98, 1.86), (3.74, 1.94), (3.42, 1.86), (3.14, 1.64), (2.94, 1.44)], m, 0.025, keel=0.035)
    return plain(ob, lambda p, n: blend(blend("rust", "bark_dark", step(p[:, 2] - p[:, 1] * 0.62, -0.62, -0.5) * 0.0 + step(p[:, 1], 3.6, 3.8) * 0.85), "bark_dark", (np.abs(p[:, 0]) > 0.045) * 0.5))


TAIL_H = ((0, 1.24, 1.38, 0.24, 0.26), (0, 1.62, 1.2, 0.17, 0.19), (0, 2.02, 1.1, 0.12, 0.135), (0, 2.46, 1.14, 0.09, 0.1), (0, 2.86, 1.3, 0.07, 0.075), (0, 3.2, 1.52, 0.045, 0.045))
ACROSS = (1, 0, 0)


def hop(field, triangles, **more):
    return lambda: sculpt(field, triangles, hopper_coat, HOP, **more)


HOPPER = [  # name, parent, joint, axis, swing, material, clear, maker
    ("body", None, (0, 0.35, 1.5), (1, 0, 0), (-25, 25), "SmoothPlastic", 0, lambda: join([hop(hopper_body, 760)(), hopper_scutes()])),
    ("neck", "body", (0, -0.72, 2.02), (1, 0, 0), (-25, 60), "SmoothPlastic", 0, hop(hopper_neck, 170)),
    ("head", "neck", (0, -1.0, 2.5), (1, 0, 0), (-30, 35), "SmoothPlastic", 0, hop(hopper_head, 700, fine=0.08)),
    ("head_eyes", "head", (0, -1.0, 2.5), None, None, "SmoothPlastic", 0, hopper_eyes),
    ("feeler_l", "head", (0.13, -1.02, 2.8), (1, 0, 0), (-35, 40), "SmoothPlastic", 0, lambda: strand(FEELER, 0, 3, (0.8, 0.0, 0.5), feeler_paint, 6, 3)),
    ("feeler_tip_l", "feeler_l", FEELER[3][:3], (1, 0, 0), (-30, 30), "SmoothPlastic", 0, lambda: strand(FEELER, 3, 5, (0.8, 0.0, 0.5), feeler_paint, 6, 4)),
    ("thigh_l", "body", (0.42, 0.56, 1.42), (1, 0, 0), (-45, 50), "SmoothPlastic", 0, hop(hopper_thigh, 260)),
    ("shank_l", "thigh_l", (0.59, -0.08, 0.95), (1, 0, 0), (-60, 40), "SmoothPlastic", 0, hop(hopper_shank, 170)),
    ("foot_l", "shank_l", (0.58, 0.89, 0.5), (1, 0, 0), (-40, 70), "SmoothPlastic", 0, lambda: join([hop(hopper_foot, 400, cell=0.028, fine=0.08)(), *hopper_claws()])),
    ("arm_l", "body", (0.3, -0.56, 1.64), (1, 0, 0), (-50, 40), "SmoothPlastic", 0, hop(hopper_arm, 120)),
    ("hand_l", "arm_l", (0.4, -0.4, 1.26), (1, 0, 0), (-50, 60), "SmoothPlastic", 0, hop(hopper_hand, 220, cell=0.016, fine=0.06)),
    ("tail_1", "body", (0, 1.32, 1.36), (1, 0, 0), (-30, 30), "SmoothPlastic", 0, lambda: strand(TAIL_H, 0, 2, ACROSS, hopper_coat, 9, 3)),
    ("tail_2", "tail_1", TAIL_H[2][:3], (1, 0, 0), (-30, 30), "SmoothPlastic", 0, lambda: strand(TAIL_H, 2, 4, ACROSS, hopper_coat, 8, 3)),
    ("tail_3", "tail_2", TAIL_H[4][:3], (1, 0, 0), (-30, 30), "SmoothPlastic", 0, lambda: join([strand(TAIL_H, 4, 5, ACROSS, hopper_coat, 7, 3), hopper_vane()])),
]

# GLIDER: rides the updraughts along the cliffs. Keeled chest, arm and finger bones that stretch the membranes, feeding tendrils. ----

AIR = ((-1.0, -2.6, 2.6), (1.0, 4.6, 5.2))
WRIST = Vector((1.72, -1.3, 4.24))
TIPS = [Vector(t) for t in ((3.6, -0.5, 3.36), (3.4, 0.75, 3.18), (2.62, 1.75, 3.32), (1.55, 1.85, 3.62))]


def glider_body(p):
    s = both(p)
    d = chain(flat(p, 0, 0.8), ((0, -0.98, 3.62, 0.2), (0, -0.55, 3.64, 0.34), (0, 0.15, 3.6, 0.34), (0, 0.85, 3.54, 0.19), (0, 1.42, 3.5, 0.11))) * 0.88
    d = su(0.12, d, ell(p, (0, -0.32, 3.3), (0.13, 0.56, 0.34), (0.12, 0, 0)))  # keel of the chest
    return su(0.06, d, ell(s, (0.27, -0.45, 3.76), (0.2, 0.46, 0.13), (0.1, 0.5, 0.12)))  # flight muscle


def glider_head(p):
    s = both(p)
    d = chain(flat(p, 0, 0.82), ((0, -0.95, 3.64, 0.19), (0, -1.24, 3.7, 0.22), (0, -1.6, 3.6, 0.14), (0, -2.0, 3.38, 0.075), (0, -2.24, 3.14, 0.025)), 6) * 0.9
    d = su(0.025, d, chain(flat(p, 0, 0.8), ((0, -1.18, 3.52, 0.13), (0, -1.55, 3.42, 0.07), (0, -1.86, 3.3, 0.03)), 5) * 0.9)
    d = su(0.03, d, cone(s, (0.1, -1.56, 3.76), (0.2, -1.14, 3.87), 0.035, 0.07))  # brow
    for at, out, r in AIR_EYES:
        d = cut(0.015, d, np.linalg.norm(s - A(at) - A(out) * r * 0.45, axis=1) - r * 0.98)
        d = su(0.015, d, lid(s, at, out, r, r * 0.2))
    return d


AIR_EYES = (((0.14, -1.34, 3.7), (0.93, -0.36, 0.02), 0.095), ((0.165, -1.08, 3.74), (0.95, 0.2, 0.2), 0.05))


def glider_coat(p, n):
    x, y, z = p.T
    c = blend("teal_deep", "teal", step(-n[:, 2], -0.5, 0.2))
    c = blend(c, "bone", step(-n[:, 2], 0.25, 0.85) * 0.75)
    c = blend(c, "bone", step(-y, 1.62, 2.0) * 0.8)  # horn of the beak
    return blend(c, "black", np.clip(1 - np.hypot(y + 1.33, (z - 3.71) * 1.2) / 0.19, 0, 1) * (np.abs(x) > 0.08) * 0.8)


def film_paint(root, far):
    """Dark skin at the bones, thinner and lighter towards the free edge, a narrow dark hem."""
    def paint(p, n):
        r = np.linalg.norm(p - A(root, float), axis=1) / far
        c = blend("teal_deep", k.rgb(58, 128, 116), step(r, 0.08, 0.5))
        c = blend(c, "olive", step(r, 0.5, 0.8) * 0.8)
        c = blend(c, k.rgb(190, 176, 112), step(r, 0.72, 1.0) * 0.9)
        return blend(c, C["bone"], step(-n[:, 2], 0.1, 0.8) * 0.25)
    return paint


def inner_point(s, t):
    root = Vector((0.16, -0.78, 3.72)).lerp(Vector((0.05, 1.12, 3.52)), t)
    seam = WRIST.lerp(TIPS[3], t)
    q = root.lerp(seam, s)
    q.z += 0.16 * math.sin(math.pi * s) + 0.12 * math.sin(math.pi * s) * math.sin(math.pi * t)
    q.y += 0.2 * math.sin(math.pi * s) * (1 - t) ** 2 - 0.42 * math.sin(math.pi * s) * t**3
    return q


def outer_point(r, f):
    """r: wrist to rim, f: 0..3 from the leading finger to the seam."""
    i = min(int(f), 2)
    t = f - i
    reach = TIPS[i].lerp(TIPS[i + 1], t) - WRIST
    q = WRIST + reach * r * (1 - 0.2 * math.sin(math.pi * t) * r)
    q.z += (0.34 * math.sin(math.pi * min(r, 1) * 0.92) * (1 - f / 3) + 0.07 * math.sin(math.pi * t) * math.sin(math.pi * r))
    return q


def wing_inner():
    arm = [(*(inner_point(s, 0) + Vector((0, 0, 0.01))), r, r) for s, r in ((0, 0.15), (0.3, 0.14), (0.55, 0.09), (0.8, 0.075), (0.97, 0.07), (1.03, 0.05))]
    parts = [plain(sweep(arm, (0, 0, 1), 6, 2), glider_coat)]
    for t0, t1 in ((0.1, 0.45), (0.3, 0.8)):
        rib = [(*inner_point(s, t0 + (t1 - t0) * s), r, r) for s, r in ((0.05, 0.045), (0.4, 0.035), (0.75, 0.026), (0.98, 0.014))]
        parts.append(plain(sweep(rib, (0, 0, 1), 5, 2), bone_paint((0.2, -0.6, 3.7), 2.6)))
    return join(parts)


def bone_paint(root, far):
    return lambda p, n: blend("teal_deep", "bone", step(np.linalg.norm(p - A(root, float), axis=1) / far, 0.35, 0.8) * 0.85)


def wing_inner_film():
    grid = [[inner_point(s / 5, t / 6) for t in range(7)] for s in range(6)]
    grid.append([inner_point(1, t / 6) + Vector((0.09, 0, -0.03)) for t in range(7)])  # tucked under the outer panel
    return plain(film(A(grid)), film_paint((0.2, -0.6, 3.7), 4.2), shade=0.2)


def wing_outer():
    parts = []
    for f in range(4):
        thick = 0.095 if f < 3 else 0.06
        parts.append(plain(sweep([(*outer_point(r, f), w, w) for r, w in ((-0.03, thick * 0.7), (0.03, thick), (0.3, 0.055), (0.65, 0.036), (1.05, 0.008))], (0, 0, 1), 5, 2 if f < 3 else 1), bone_paint(WRIST, 2.6)))
    return join(parts)


def wing_outer_film():
    return plain(film(A([[outer_point(0.02 + 0.98 * r / 5, f / 4) for f in range(13)] for r in range(6)])), film_paint((0.6, -1.2, 4.0), 3.2), shade=0.2)


def line(points, r, lift=0.03):
    """A thin glowing vein, just above the skin."""
    return plain(sweep([(p[0], p[1], p[2] + lift, r, r * 0.7) for p in points], (1, 0, 0), 4, 1), only("glow"), shade=0)


def wing_inner_glow():
    return join([line([inner_point(s, t + 0.08 * math.sin(s * 5)) for s in (0.2, 0.36, 0.52, 0.68, 0.84, 0.97)], 0.013) for t in (0.3, 0.52, 0.72)])


def wing_outer_glow():
    parts = [line([outer_point(r, f) for r in (0.18, 0.4, 0.6, 0.78, 0.93)], 0.012) for f in (0.5, 1.5, 2.5)]
    parts += [line([outer_point(0.62 + 0.24 * abs(f - m) / 0.32, f) for f in (m - 0.32, m, m + 0.32)], 0.01) for m in (0.5, 1.5, 2.5)]
    return join(parts)


def glider_crest():
    m = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    ob = plate([(-1.5, 3.72), (-1.36, 3.98), (-1.05, 4.3), (-0.62, 4.62), (-0.08, 4.82), (-0.3, 4.5), (-0.34, 4.28), (-0.62, 4.12), (-0.66, 3.92), (-0.95, 3.76), (-1.2, 3.7)], m, 0.022, keel=0.02)
    parts = [plain(ob, film_paint((0, -1.3, 3.8), 1.5), shade=0.2)]
    for a, b, c in (((-1.46, 3.78), (-1.0, 4.36), (-0.06, 4.84)), ((-1.3, 3.8), (-0.85, 4.1), (-0.33, 4.29)), ((-1.2, 3.76), (-0.95, 3.86), (-0.65, 3.93))):
        parts.append(plain(sweep([(0, *a, 0.05, 0.05), (0, *b, 0.035, 0.035), (0, *c, 0.008, 0.008)], (1, 0, 0), 5, 3), glider_coat))
    return join(parts)


def glider_eyes():
    parts = []
    for side in (-1, 1):
        for at, out, r in AIR_EYES:
            way = A((side * out[0], out[1], out[2]))
            paint = lambda p, n, way=way: blend(blend("black", k.rgb(196, 128, 44), step(n @ way, 0.35, 0.55)), "black", step(n @ way, 0.7, 0.8))
            parts.append(eyeball((side * at[0], at[1], at[2]), r, way, paint, 2 if r > 0.07 else 1))
    return join(parts)


def hind_fin(skin_only=False):
    root = Vector((0.08, 0.95, 3.54))
    tips = [Vector(t) for t in ((1.35, 1.75, 3.3), (1.15, 2.5, 3.18), (0.38, 2.75, 3.3))]
    def at(r, f):
        i = min(int(f), 1)
        t = f - i
        q = root + (tips[i].lerp(tips[i + 1], t) - root) * r * (1 - 0.18 * math.sin(math.pi * t) * r)
        q.z += 0.1 * math.sin(math.pi * r)
        return q
    if skin_only:
        return plain(film(A([[at(0.02 + 0.98 * r / 4, f / 3) for f in range(7)] for r in range(5)])), film_paint(root, 2.0), shade=0.2)
    parts = [plain(sweep([(*at(r, f), w, w) for r, w in ((-0.04, 0.05), (0.5, 0.034), (1.05, 0.006))], (0, 0, 1), 5, 2), bone_paint(root, 1.9)) for f in (0, 1, 2)]
    return join(parts)


G_TAIL = tuple((x, y, z, r, r) for x, y, z, r in ((0, 1.24, 3.51, 0.13), (0, 1.75, 3.48, 0.09), (0, 2.3, 3.42, 0.068), (0, 2.95, 3.42, 0.05), (0, 3.6, 3.52, 0.036), (0, 4.2, 3.64, 0.014)))


def streamers():
    parts = [strand(G_TAIL, 4, 5, ACROSS, glider_coat, 6, 3)]
    for side in (-1, 1):
        parts.append(plain(sweep([(0, 3.55, 3.51, 0.03, 0.02), (side * 0.18, 4.0, 3.54, 0.085, 0.014), (side * 0.5, 4.6, 3.38, 0.12, 0.012), (side * 0.56, 5.3, 3.08, 0.01, 0.006)], ACROSS, 6, 2), film_paint((0, 3.2, 3.5), 1.9), shade=0.2))
    return join(parts)


def tail_glow(a, b):
    path = k.curve([Vector(q[:4]) for q in G_TAIL], 4)
    return line([Vector((q[0], q[1], q[2] + q[3])) for q in path[a * 4 : b * 4 + 1]], 0.014, 0.0)


def streamer_glow():
    return join([line(k.curve([Vector(q) for q in ((side * 0.1, 3.8, 3.54), (side * 0.3, 4.25, 3.5), (side * 0.5, 4.65, 3.36), (side * 0.55, 5.1, 3.18))], 2), 0.012, 0.02) for side in (-1, 1)])


# Two pairs of feeding ribbons: a long one from the chest, a short one far behind it. They stream back and never read as legs.
TENDRILS = {
    "a": ((0.1, -0.62, 3.12, 0.05, 0.05), (0.2, -0.42, 2.7, 0.034, 0.032), (0.18, 0.06, 2.3, 0.036, 0.024), (0.42, 0.56, 1.98, 0.09, 0.014), (0.34, 1.3, 1.42, 0.008, 0.006)),
    "b": ((0.08, 0.74, 3.42, 0.042, 0.042), (0.12, 1.0, 3.14, 0.03, 0.028), (0.1, 1.4, 3.0, 0.03, 0.02), (0.24, 1.85, 2.78, 0.07, 0.012), (0.16, 2.4, 2.66, 0.008, 0.006)),
}


def tendril(key, a, b):
    q = TENDRILS[key]
    return strand(q, a, b, ACROSS, lambda p, n: blend("teal_deep", k.rgb(190, 176, 112), step(p[:, 1], q[1][1], q[4][1]) * 0.85), 5, 3)


def tendril_glow(key):
    path = k.curve([Vector(q[:3]) for q in TENDRILS[key][2:]], 3)
    return line(path[1:6], 0.012, 0.018)


def glider_body_glow():
    rows = []
    for side in (-1, 1):
        at = [hits(glider_body, (0, y, 3.6 - 0.04 * (y + 0.6)), (side, 0, 0.12))[0] for y in np.linspace(-0.85, 1.35, 9)]
        rows.append(plain(sweep([(*q, 0.016, 0.02) for q in at], (1, 0, 0), 4, 1), only("glow"), shade=0))
    return join(rows)


def glide(field, triangles, **more):
    return lambda: sculpt(field, triangles, glider_coat, AIR, **more)


SEAM = tuple(round(v, 3) for v in (TIPS[3] - WRIST).normalized())
SHOULDER = (0.16, 0.0, 3.68)
GLIDER = [
    ("body", None, (0, 0, 3.6), (1, 0, 0), (-20, 20), "SmoothPlastic", 0, glide(glider_body, 460)),
    ("body_glow", "body", (0, 0, 3.6), None, None, "Neon", 0, glider_body_glow),
    ("head", "body", (0, -0.95, 3.64), (1, 0, 0), (-30, 30), "SmoothPlastic", 0, lambda: join([glide(glider_head, 400, fine=0.08)(), glider_crest()])),
    ("head_eyes", "head", (0, -0.95, 3.64), None, None, "SmoothPlastic", 0, glider_eyes),
    ("wing_inner_l", "body", SHOULDER, (0, 1, 0), (-30, 25), "SmoothPlastic", 0, wing_inner),
    ("wing_inner_film_l", "wing_inner_l", SHOULDER, None, None, "SmoothPlastic", 0.3, wing_inner_film),
    ("wing_inner_glow_l", "wing_inner_l", SHOULDER, None, None, "Neon", 0, wing_inner_glow),
    ("wing_outer_l", "wing_inner_l", tuple(WRIST), SEAM, (-30, 30), "SmoothPlastic", 0, wing_outer),
    ("wing_outer_film_l", "wing_outer_l", tuple(WRIST), None, None, "SmoothPlastic", 0.3, wing_outer_film),
    ("wing_outer_glow_l", "wing_outer_l", tuple(WRIST), None, None, "Neon", 0, wing_outer_glow),
    ("fin_l", "body", (0.08, 0.95, 3.54), (0, 1, 0), (-25, 25), "SmoothPlastic", 0, hind_fin),
    ("fin_film_l", "fin_l", (0.08, 0.95, 3.54), None, None, "SmoothPlastic", 0.3, lambda: hind_fin(True)),
    ("tail_1", "body", (0, 1.38, 3.5), (1, 0, 0), (-25, 25), "SmoothPlastic", 0, lambda: strand(G_TAIL, 0, 2, ACROSS, glider_coat, 6, 3)),
    ("tail_1_glow", "tail_1", (0, 1.38, 3.5), None, None, "Neon", 0, lambda: tail_glow(0, 2)),
    ("tail_2", "tail_1", G_TAIL[2][:3], (1, 0, 0), (-25, 25), "SmoothPlastic", 0, lambda: strand(G_TAIL, 2, 4, ACROSS, glider_coat, 6, 3)),
    ("tail_2_glow", "tail_2", G_TAIL[2][:3], None, None, "Neon", 0, lambda: tail_glow(2, 4)),
    ("tail_3", "tail_2", G_TAIL[4][:3], (1, 0, 0), (-30, 30), "SmoothPlastic", 0, streamers),
    ("tail_3_glow", "tail_3", G_TAIL[4][:3], None, None, "Neon", 0, streamer_glow),
]
for key in "ab":
    top, low = TENDRILS[key][0][:3], TENDRILS[key][2][:3]
    GLIDER += [
        (f"tendril_{key}_l", "body", top, (1, 0, 0), (-30, 40), "SmoothPlastic", 0, lambda key=key: tendril(key, 0, 2)),
        (f"tendril_{key}_low_l", f"tendril_{key}_l", low, (1, 0, 0), (-35, 45), "SmoothPlastic", 0, lambda key=key: tendril(key, 2, 4)),
        (f"tendril_{key}_low_glow_l", f"tendril_{key}_low_l", low, None, None, "Neon", 0, lambda key=key: tendril_glow(key)),
    ]

# RIDGEBACK: the old one of the ridge. Weight in the shoulders, low head behind a shield of horn, slate plates grown over with moss. ----

RIDGE = ((-4.2, -6.0, 0.0), (4.2, 6.8, 6.5))


def folds(p, at, axis, places, width, reach):
    """Rolls of skin across a limb: 0..1, fading out `reach` studs from `at`."""
    axis = A(axis, float) / np.linalg.norm(axis)
    q = p - A(at, float)
    t = q @ axis
    side = q - t[:, None] * axis
    t = t + 0.05 * np.sin(np.arctan2(side[:, 2] + side[:, 1], side[:, 0]) * 3)
    bump = sum(np.exp(-(((t - place) / width) ** 2)) for place in places)
    return bump * (1 - step(np.linalg.norm(q, axis=1), reach * 0.6, reach))


NECK_FOLDS = ((0, -3.2, 2.8), (0, -1, -0.3), (-0.42, -0.08, 0.26, 0.6), 0.1, 1.7)
ELBOW_FOLDS = ((1.9, -1.35, 1.8), (0.05, -0.35, -0.94), (0.02, 0.26, 0.48), 0.075, 1.0)
KNEE_FOLDS = ((1.45, 1.8, 1.42), (0, 0.6, -0.8), (0.0, 0.22, 0.42), 0.07, 0.85)


def ridge_trunk(p):
    s = both(p)
    d = chain(flat(p, 0, 0.88), ((0, -2.7, 3.05, 1.05), (0, -1.75, 3.4, 1.5), (0, -0.3, 3.1, 1.36), (0, 1.2, 2.78, 1.1), (0, 2.6, 2.62, 0.95), (0, 3.2, 2.5, 0.72))) * 0.92
    d = su(0.3, d, ell(p, (0, -1.6, 4.35), (0.62, 1.5, 0.6), (-0.12, 0, 0)))  # hump
    d = su(0.12, d, ell(s, (1.05, -1.85, 3.35), (0.55, 0.85, 1.2), (0.2, 0, 0)))
    for i in range(4):  # ribs under the hide
        y = -0.75 + i * 0.56
        d = su(0.14, d, chain(s, ((0.95, y - 0.1, 3.85 - i * 0.16, 0.12), (1.17 - i * 0.06, y + 0.06, 3.05 - i * 0.1, 0.16), (0.85 - i * 0.05, y + 0.26, 2.15 - i * 0.03, 0.1)), 4))
    return su(0.18, d, ell(s, (0.7, 2.3, 2.9), (0.5, 0.85, 0.75), (-0.2, 0, 0)))


def ridge_body(p):
    """The trunk with a swollen collar of skin around the root of every back plate."""
    d = ridge_trunk(p)
    for m, wide, tall, _ in plate_frames():
        q = (p - A(m.translation)) @ A(m.to_3x3())
        d = su(0.16, d, ell(q, (0, 0.02, 0.0), (wide * 0.66, 0.27, 0.24)))
    return d - 0.05 * folds(both(p), (1.2, -2.6, 3.0), (0.3, -1, -0.2), (-0.35, 0.0), 0.12, 1.0)


def ridge_neck(p):
    return -0.075 * folds(p, *NECK_FOLDS) + su(0.12, chain(p, ((0, -2.5, 3.05, 1.0), (0, -3.1, 2.86, 0.9), (0, -3.75, 2.62, 0.7))), chain(both(p), ((0.35, -2.5, 3.7, 0.45), (0.32, -3.1, 3.36, 0.4), (0.25, -3.7, 3.0, 0.36))))


def ridge_head(p):
    s = both(p)
    d = chain(flat(p, 0, 0.92), ((0, -3.6, 2.64, 0.72), (0, -4.2, 2.52, 0.74), (0, -4.8, 2.1, 0.52), (0, -5.4, 1.62, 0.34)), 6) * 0.94
    jaw = chain(flat(p, 0, 1.12), ((0, -3.9, 1.95, 0.5), (0, -4.6, 1.52, 0.4), (0, -5.24, 1.22, 0.25)), 5) * 0.95
    d = su(0.02, d, jaw)  # hard line of the jaw
    d = su(0.05, d, ell(s, (0.55, -3.95, 2.1), (0.27, 0.5, 0.52), (0.35, 0, 0)))  # chewing muscle
    d = cut(0.08, d, cone(s, (0.44, -5.06, 2.02), (0.86, -4.3, 2.42), 0.13, 0.19))  # deep sockets
    return su(0.05, d, cone(s, (0.24, -5.12, 2.33), (0.74, -4.15, 2.88), 0.13, 0.25))  # brow hangs over them


def ridge_arm(p):
    d = chain(p, ((1.25, -1.9, 3.35, 0.72), (1.6, -1.6, 2.7, 0.62), (1.85, -1.31, 1.98, 0.36)))
    return su(0.1, d, chain(p, ((1.45, -1.3, 3.2, 0.4), (1.72, -1.05, 2.5, 0.36), (1.88, -1.16, 2.02, 0.24))))


def ridge_forearm(p):
    return -0.05 * folds(p, *ELBOW_FOLDS) + su(0.1, chain(p, ((1.86, -1.26, 1.95, 0.46), (1.95, -1.5, 1.45, 0.46), (1.92, -1.85, 0.8, 0.31), (1.9, -1.96, 0.46, 0.25))), chain(p, ((2.12, -1.3, 1.85, 0.2), (2.16, -1.62, 1.35, 0.23), (2.0, -1.95, 0.75, 0.15))))


def ridge_paw(p, x=1.9, y=-1.98, size=1.0):
    q = (p - A((x, y, 0))) / size
    d = su(0.08, ell(q, (0, 0.02, 0.4), (0.34, 0.36, 0.34)), ell(q, (0, -0.1, 0.18), (0.46, 0.44, 0.2)))
    for a in (-0.62, 0.0, 0.62):
        way = A((math.sin(a), -math.cos(a), 0))
        d = su(0.04, d, chain(q, ((*(way * 0.2 + A((0, 0, 0.25))), 0.2), (*(way * 0.52 + A((0, 0, 0.2))), 0.17), (*(way * 0.8 + A((0, 0, 0.06))), 0.08)), 3))
    return sx(0.04, d, 0.0 - q[:, 2]) * size


def ridge_thigh(p):
    q = p.copy()
    q[:, 0] = 1.1 + (p[:, 0] - 1.1) / 0.8
    return su(0.1, chain(q, ((0.85, 2.35, 2.75, 0.8), (1.2, 2.05, 2.2, 0.68), (1.5, 1.66, 1.57, 0.33))) * 0.82, chain(p, ((1.15, 1.75, 2.75, 0.32), (1.45, 1.55, 2.1, 0.32), (1.45, 1.6, 1.58, 0.22))))


def ridge_shank(p):
    return -0.045 * folds(p, *KNEE_FOLDS) + su(0.08, chain(p, ((1.43, 1.65, 1.55, 0.41), (1.48, 2.0, 1.2, 0.36), (1.44, 2.4, 0.75, 0.25), (1.42, 2.41, 0.42, 0.21))), cone(p, (1.45, 2.3, 1.35), (1.43, 2.72, 0.72), 0.16, 0.13))


HIDE, BELLY = k.rgb(90, 80, 72), k.rgb(114, 100, 86)


def ridge_coat(p, n):
    """Warm dark hide, paler below and on worn edges, dark only in creases, sockets and at the claws."""
    x, y, z = p.T
    c = blend(k.rgb(76, 67, 61), HIDE, step(n[:, 2] + (z - 2.6) * 0.25, -0.6, 0.6))
    c = blend(c, BELLY, step(-n[:, 2] + (2.4 - z) * 0.15, 0.1, 0.8) * (z > 0.9))
    c = blend(c, "rock", step(np.abs(x) * 0.5 + n[:, 2], 1.2, 1.7) * 0.3)
    s = both(p)
    for fold in (NECK_FOLDS, ELBOW_FOLDS, KNEE_FOLDS):
        bump = folds(s, *fold)
        near = 1 - step(np.linalg.norm(s - A(fold[0]), axis=1), fold[4] * 0.55, fold[4] * 0.9)
        c = blend(c, "bark_dark", near * np.clip(0.55 - bump, 0, 1) * 0.6)
        c = blend(c, BELLY, np.clip(bump, 0, 1) * 0.45)
    c = blend(c, k.rgb(52, 45, 42), (1 - step(z, 0.05, 0.3)) * 0.8)
    return blend(c, k.rgb(36, 31, 32), np.clip(1 - np.hypot((y + 4.7) * 0.6, z - 2.22) / 0.34, 0, 1) * (np.abs(x) > 0.25) * 0.9)  # deep sockets


def leathery(ob, amount=0.5):
    """Soft facets: every quad keeps part of its own plane, so that the hide looks tough and not polished."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    layer = bm.verts.layers.float_vector["NN"]
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2])
    bm.normal_update()
    for f in bm.faces:
        for v in f.verts:
            v[layer] = (v[layer] * (1 - amount) + f.normal * amount).normalized()
    bm.to_mesh(ob.data)
    bm.free()
    smooth_normals(ob)
    return ob


def grown(field, start, way, lean, twist=0.0, sink=0.1):
    """Frame of a plate that grows out of the hide: Z leans back by `lean`, X runs across."""
    at = hits(field, start, way)[0]
    n = Vector(slope(field, A([at]), 0.15)[0])
    back = (Vector((0, 1, 0)) - n * n.y).normalized()
    z = (n * math.cos(lean) + back * math.sin(lean)).normalized()
    x = back.cross(n).normalized()
    m = Matrix((x, z.cross(x), z)).transposed()
    return Matrix.Translation(Vector(at) - n * sink) @ m.to_4x4() @ Matrix.Rotation(twist, 4, "Z")


SCALES = (  # outline across (u) and along (v); one worn notch each
    [(-0.5, -0.25), (-0.68, 0.18), (-0.56, 0.6), (-0.24, 0.9), (0.06, 1.0), (0.3, 0.8), (0.62, 0.52), (0.66, 0.14), (0.5, -0.25)],
    [(-0.5, -0.25), (-0.66, 0.12), (-0.6, 0.5), (-0.34, 0.74), (-0.08, 1.0), (0.28, 0.88), (0.58, 0.58), (0.68, 0.2), (0.5, -0.25)],
)
PLATES = [  # x, y, width, height, lean, twist: a middle row that shrinks towards the tail, a lower row on each side, set between
    (0.1, -2.45, 1.0, 1.1, 0.82, 0.08), (-0.12, -1.8, 1.3, 1.65, 0.72, -0.1), (0.12, -1.05, 1.45, 1.9, 0.78, 0.1), (-0.1, -0.25, 1.35, 1.7, 0.88, -0.08), (0.1, 0.5, 1.2, 1.45, 0.96, 0.08), (-0.08, 1.2, 1.02, 1.2, 1.02, -0.06), (0.06, 1.85, 0.85, 0.98, 1.08, 0.05), (0, 2.42, 0.68, 0.8, 1.1, 0),
    (1.0, -2.2, 0.85, 1.05, 1.02, 0.16), (-1.0, -2.15, 0.88, 1.1, 1.02, -0.16), (1.05, -1.4, 0.95, 1.2, 1.05, 0.12), (-1.05, -1.32, 0.92, 1.15, 1.05, -0.12), (0.98, -0.6, 0.85, 1.05, 1.1, 0.1), (-0.98, -0.52, 0.86, 1.05, 1.1, -0.1), (0.85, 0.2, 0.7, 0.9, 1.14, 0.08), (-0.85, 0.28, 0.7, 0.88, 1.14, -0.08),
]
_frames = []


def plate_frames():
    if not _frames:
        for i, (x, y, wide, tall, lean, twist) in enumerate(PLATES):
            _frames.append((grown(ridge_trunk, (x * 0.6, y, 3.0), (x * 0.62, 0, 1), lean, twist, 0.02), wide, tall, i))
    return _frames


def horny(points, m, core, base, edge, bend=lambda u, v: 0.0, rings=((0.0, 1.0), (0.55, 0.74), (0.62, 0.5), (1.0, 0.0)), under=0.35, seed=0, rough=0.02):
    """A plate that grows: thick at `core`, stepped growth rings around it, a bevelled edge. The outside looks to -Y of `m`."""
    n, core, verts, faces = len(points), Vector(core), [], []
    for t, high in rings:
        for q in points[: 1 if t == 0 else n]:
            at = core.lerp(Vector(q), t)
            jag = noise.noise(Vector((at.x * 2.3 + seed, at.y * 2.3, t))) * rough * (0 < t)
            verts.append(m @ Vector((at.x, bend(at.x, at.y) - (edge + (base - edge) * high) + jag, at.y)))
    row = lambda r, i: 0 if r == 0 else 1 + (r - 1) * n + i % n
    for r in range(len(rings) - 1):
        for i in range(n):
            faces.append((row(r, i), row(r + 1, i), row(r + 1, i + 1)) if r == 0 else (row(r, i), row(r + 1, i), row(r + 1, i + 1), row(r, i + 1)))
    low = len(verts)
    for q in points:
        at = core.lerp(Vector(q), 0.93)
        verts.append(m @ Vector((at.x, bend(at.x, at.y) + edge * 0.6, at.y)))
    verts.append(m @ Vector((core.x, bend(*core) + base * under, core.y)))
    for i in range(n):
        faces += [(row(len(rings) - 1, i), low + i, low + (i + 1) % n, row(len(rings) - 1, i + 1)), (low + i, len(verts) - 1, low + (i + 1) % n)]
    return tidy(mesh_object("Horn", verts, faces))


def horny_paint(points, m, core, moss=0.0, pale="rock_light"):
    """Hide colour where it leaves the skin, grey-brown horn, pale worn edge, dark line in every growth step."""
    back, line = m.inverted(), [Vector(q) - Vector(core) for q in points]
    angles = sorted((math.atan2(q.y, q.x), q.length) for q in line)
    a = A([q[0] for q in angles])
    far = A([q[1] for q in angles])

    def paint(p, n):
        q = A([back @ Vector(v) for v in p])
        u, v = q[:, 0] - core[0], q[:, 2] - core[1]
        t = np.hypot(u, v) / np.interp(np.arctan2(v, u), a, far, period=math.tau)
        c = blend(HIDE, "rock", step(t, 0.22, 0.75))
        c = blend(c, pale, step(t, 0.78, 1.0) * 0.85)
        c = blend(c, "bark_dark", (np.abs(t - 0.62) < 0.035) * 0.45)
        return blend(c, "moss", step(n[:, 2], 0.35, 0.85) * step(t, 0.2, 0.5) * (1 - step(t, 0.7, 0.92)) * moss)
    return paint


def ridge_plates():
    """Horn scales that grow out of the back and overlap towards the tail, steep over the shoulders, flat on the hip."""
    parts = []
    for m, wide, tall, i in plate_frames():
        shape = [(u * wide, v * tall) for u, v in SCALES[i % 2]]
        core = (0.0, 0.02)
        parts.append(plain(horny(shape, m, core, 0.27, 0.05, lambda u, v: 0.22 * u * u - 0.05 * v * v, seed=i * 3, rough=0.04), horny_paint(shape, m, core, 0.75 if i in (1, 2, 3, 5, 10, 13) else 0.3), crisp=24))
    return join(parts)


def ridge_cracks():
    """Embers that show in the hide between the slabs: few, thin, jagged."""
    parts = []
    for y, side, angles in ((-1.72, 1, (25, 38, 50, 60, 73)), (-1.6, -1, (30, 42, 55, 68)), (-0.38, 1, (18, 32, 44, 58, 66)), (-0.3, -1, (28, 40, 50, 64, 76)), (0.95, 1, (14, 30, 46, 58)), (1.0, -1, (20, 36, 50)), (2.2, 1, (16, 34, 50))):
        path = []
        for i, a in enumerate(angles):
            a = math.radians(a)
            jag = (0.13 if i % 2 else -0.11) * (1 + 0.3 * side)
            q = hits(ridge_body, (0, y + jag + i * 0.07, 2.9), (side * math.sin(a), 0, math.cos(a)))[0]
            w = 0.045 * math.sin(math.pi * (i + 0.7) / (len(angles) + 0.4))
            path.append((*q, max(w, 0.008), 0.02))
        parts.append(plain(sweep(path, (0, 1, 0), 4, 1), only("ember"), shade=0))
    return join(parts)


def ridge_horns():
    """A shield of horn grown in yearly rings: a broad shelf on each side of the brow with worn tines, a keeled mask between them."""
    shelf = [(-0.12, -0.3), (0.62, -0.44), (1.3, -0.16), (2.1, 0.06), (2.76, 0.26), (2.9, 0.56), (2.52, 0.76), (2.8, 1.3), (2.5, 1.52), (1.92, 1.16), (1.98, 1.7), (1.66, 1.7), (1.22, 1.08), (1.14, 1.36), (0.78, 1.3), (0.46, 0.64), (-0.12, 0.3)]
    years = ((0.0, 1.0), (0.42, 0.78), (0.49, 0.62), (0.76, 0.42), (0.83, 0.26), (1.0, 0.0))
    parts, core = [], (0.5, 0.1)

    def aged(points, m, core):
        coat = horny_paint(points, m, core)
        back = m.inverted()
        def paint(p, n):
            far = np.abs(A([(back @ Vector(v))[0] for v in p]))
            return blend(coat(p, n), "rock_light", step(far, 1.4, 3.0) * 0.35)
        return paint

    for side in (-1, 1):
        m = Matrix.Translation((0, -4.0, 2.98)) @ Matrix.Rotation(0.5, 4, "X") @ Matrix.Diagonal((side, 1, 1, 1)) @ Matrix.Translation((0.32, 0, 0)) @ Matrix.Rotation(0.32, 4, "Z")
        parts.append(plain(horny(shelf, m, core, 0.36, 0.06, lambda u, v: -0.13 * max(u, 0) ** 1.7 - 0.12 * v * v, years, 0.6, 5 + side, 0.03), aged(shelf, m, core), crisp=24))
    mask = [(-0.3, 1.02), (-0.56, 0.66), (-0.42, 0.42), (-0.46, 0.05), (-0.3, -0.55), (-0.12, -0.98), (0.12, -0.98), (0.3, -0.55), (0.46, 0.05), (0.42, 0.42), (0.56, 0.66), (0.3, 1.02)]
    m = grown(ridge_head, (0, -4.5, 2.0), (0, -0.25, 1), math.pi / 2, 0, -0.02)
    core = (0.0, 0.42)
    rings = ((0.0, 1.0), (0.42, 0.8), (0.48, 0.6), (0.72, 0.46), (0.78, 0.26), (1.0, 0.0))
    parts.append(plain(horny(mask, m, core, 0.24, 0.05, lambda u, v: 0.7 * u * u, rings, 0.5, 2, 0.02), aged(mask, m, core), crisp=24))
    return join(parts)


def ridge_eyes():
    parts = []
    for side in (-1, 1):
        for a, b, w in (((0.44, -5.0, 2.1), (0.68, -4.56, 2.32), 0.05), ((0.7, -4.42, 2.42), (0.78, -4.2, 2.52), 0.032)):
            a, b = Vector((side * a[0], *a[1:])), Vector((side * b[0], *b[1:]))
            parts.append(plain(sweep([(*a, 0.01, 0.01), (*a.lerp(b, 0.5), w, w), (*b, 0.01, 0.01)], (0, 0, 1), 4, 2), only("ember"), shade=0))
    return join(parts)


def larger(maker, size=1.13):
    """The head stayed too small for this body: grow it around its joint."""
    def make():
        ob = maker()
        ob.data.transform(Matrix.Translation((0, -3.65, 2.65)) @ Matrix.Scale(size, 4) @ Matrix.Translation((0, 3.65, -2.65)))
        return ob
    return make


def ridge_barbels():
    parts = []
    for side in (-1, 1):
        for x, y, z, long in ((0.2, -5.0, 1.25, 0.8), (0.32, -4.55, 1.4, 0.95), (0.4, -4.1, 1.62, 0.8)):
            parts.append(plain(sweep([(side * x, y, z + 0.1, 0.07, 0.07), (side * (x + 0.06), y + 0.04, z - long * 0.45, 0.045, 0.045), (side * (x + 0.02), y + 0.2, z - long, 0.01, 0.01)], (1, 0, 0), 4, 2), only("bark_dark")))
    return join(parts)


R_TAIL = ((0, 3.0, 2.52, 0.74), (0, 3.7, 2.2, 0.56), (0, 4.35, 1.85, 0.42), (0, 5.0, 1.52, 0.3), (0, 5.6, 1.3, 0.2), (0, 6.3, 1.22, 0.07))


R_WIDE = tuple((x, y, z, r, r) for x, y, z, r in R_TAIL)


def tail_plates(places):
    parts = []
    for i, (y, tall) in enumerate(places):
        field = lambda p: chain(p, R_TAIL)
        at = Vector(hits(field, (0, y, 1.0), (0, 0, 1))[0])
        m = Matrix.Translation(at - Vector((0, 0, 0.04))) @ Matrix.Rotation(-1.05, 4, "X")
        shape = [(u * tall * 0.95, v * tall) for u, v in SCALES[i % 2]]
        parts.append(plain(horny(shape, m, (0, 0.02), 0.13, 0.03, lambda u, v: 0.4 * u * u, ((0.0, 1.0), (0.6, 0.6), (1.0, 0.0))), horny_paint(shape, m, (0, 0.02)), crisp=24))
    return join(parts)


def ridge(field, triangles, **more):
    return lambda: leathery(sculpt(field, triangles, ridge_coat, RIDGE, fine=0.2, **more))


RIDGEBACK = [
    ("body", None, (0, 0, 3.0), (1, 0, 0), (-8, 8), "SmoothPlastic", 0, ridge(ridge_body, 960)),
    ("body_plates", "body", (0, 0, 3.0), None, None, "Slate", 0, ridge_plates),
    ("body_glow", "body", (0, 0, 3.0), None, None, "Neon", 0, ridge_cracks),
    ("neck", "body", (0, -2.7, 3.0), (1, 0, 0), (-15, 20), "SmoothPlastic", 0, ridge(ridge_neck, 360)),
    ("head", "neck", (0, -3.65, 2.65), (1, 0, 0), (-20, 25), "SmoothPlastic", 0, larger(lambda: join([ridge(ridge_head, 620)(), ridge_barbels()]))),
    ("head_plates", "head", (0, -3.65, 2.65), None, None, "Slate", 0, larger(ridge_horns)),
    ("head_glow", "head", (0, -3.65, 2.65), None, None, "Neon", 0, larger(ridge_eyes)),
    ("arm_l", "body", (1.25, -1.88, 3.3), (1, 0, 0), (-30, 30), "SmoothPlastic", 0, ridge(ridge_arm, 170)),
    ("forearm_l", "arm_l", (1.86, -1.26, 1.95), (1, 0, 0), (-45, 25), "SmoothPlastic", 0, ridge(ridge_forearm, 210)),
    ("paw_l", "forearm_l", (1.9, -1.97, 0.45), (1, 0, 0), (-35, 35), "SmoothPlastic", 0, ridge(ridge_paw, 230)),
    ("thigh_l", "body", (0.95, 2.32, 2.72), (1, 0, 0), (-30, 30), "SmoothPlastic", 0, ridge(ridge_thigh, 160)),
    ("shank_l", "thigh_l", (1.44, 1.66, 1.55), (1, 0, 0), (-25, 40), "SmoothPlastic", 0, ridge(ridge_shank, 180)),
    ("hoof_l", "shank_l", (1.42, 2.42, 0.42), (1, 0, 0), (-35, 35), "SmoothPlastic", 0, ridge(lambda p: ridge_paw(p, 1.42, 2.42, 0.86), 210)),
    ("tail_1", "body", (0, 3.15, 2.46), (1, 0, 0), (-15, 15), "SmoothPlastic", 0, lambda: leathery(strand(R_WIDE, 0, 2, ACROSS, ridge_coat, 10, 3))),
    ("tail_1_plates", "tail_1", (0, 3.15, 2.46), None, None, "Slate", 0, lambda: tail_plates(((3.3, 0.62), (3.85, 0.5)))),
    ("tail_2", "tail_1", R_TAIL[2][:3], (1, 0, 0), (-20, 20), "SmoothPlastic", 0, lambda: leathery(strand(R_WIDE, 2, 4, ACROSS, ridge_coat, 9, 3))),
    ("tail_2_plates", "tail_2", R_TAIL[2][:3], None, None, "Slate", 0, lambda: tail_plates(((4.5, 0.42), (5.0, 0.34)))),
    ("tail_3", "tail_2", R_TAIL[4][:3], (1, 0, 0), (-25, 25), "SmoothPlastic", 0, lambda: leathery(strand(R_WIDE, 4, 5, ACROSS, ridge_coat, 8, 3))),
]

# Rig, pieces, whole animals -------------------------------------------------------------------------------------------------------

ANIMALS = {"hopper": HOPPER, "glider": GLIDER, "ridgeback": RIDGEBACK}


MOTION = {  # name: ((amplitude, speed, phase, offset) moving, the same for idle)
    "hopper": {
        "body": ((9, 1.6, 0.0, 4), (1.2, 0.25, 0.0, 0)), "neck": ((7, 1.6, 0.45, -6), (10, 0.09, 0.0, 8)), "head": ((5, 1.6, 0.55, 2), (6, 0.18, 0.2, 4)),
        "feeler_l": ((9, 1.6, 0.6, 16), (13, 0.23, 0.0, 0)), "feeler_r": ((9, 1.6, 0.6, 16), (9, 0.37, 0.4, -6)), "feeler_tip": ((12, 1.6, 0.72, 8), (8, 0.3, 0.2, 0)),
        "thigh": ((32, 1.6, 0.0, 4), (1.2, 0.25, 0.5, 0)), "shank": ((30, 1.6, 0.5, -8), (0, 0, 0, 0)), "foot": ((32, 1.6, 0.0, 14), (0, 0, 0, 0)),
        "arm": ((8, 1.6, 0.3, 14), (4, 0.2, 0.1, 0)), "hand": ((8, 1.6, 0.4, -18), (6, 0.33, 0.3, 0)),
        "tail_1": ((14, 1.6, 0.5, 4), (3, 0.2, 0.0, 0)), "tail_2": ((12, 1.6, 0.62, 0), (5, 0.2, 0.12, 0)), "tail_3": ((14, 1.6, 0.74, 0), (8, 0.2, 0.24, 0)),
    },
    "glider": {
        "body": ((4, 0.45, 0.5, 0), (2, 0.16, 0.0, 0)), "head": ((5, 0.45, 0.05, 0), (6, 0.11, 0.3, 4)),
        "wing_inner": ((20, 0.45, 0.0, 0), (4, 0.16, 0.0, -2)), "wing_outer": ((24, 0.45, 0.83, 0), (8, 0.16, 0.85, 0)), "fin": ((12, 0.45, 0.7, 0), (6, 0.16, 0.6, 0)),
        "tail_1": ((7, 0.45, 0.6, 0), (4, 0.16, 0.5, 0)), "tail_2": ((10, 0.45, 0.45, 0), (6, 0.16, 0.35, 0)), "tail_3": ((14, 0.45, 0.3, 0), (9, 0.16, 0.2, 0)),
        "tendril_a": ((8, 0.45, 0.4, 14), (8, 0.13, 0.0, 0)), "tendril_a_low": ((14, 0.45, 0.2, 12), (13, 0.13, 0.8, 0)),
        "tendril_b": ((8, 0.45, 0.3, 8), (7, 0.17, 0.3, 0)), "tendril_b_low": ((14, 0.45, 0.1, 6), (12, 0.17, 0.1, 0)),
    },
    "ridgeback": {  # walk: hind left, front left, hind right, front right
        "body": ((1.5, 0.9, 0.0, 0), (0.8, 0.16, 0.0, 0)), "neck": ((4, 0.9, 0.2, 0), (3, 0.16, 0.1, 0)), "head": ((4, 0.9, 0.6, 0), (4, 0.08, 0.0, 2)),
        "thigh_l": ((18, 0.45, 0.0, 0), (0, 0, 0, 0)), "shank_l": ((14, 0.45, 0.75, 6), (0, 0, 0, 0)), "hoof_l": ((14, 0.45, 0.4, 0), (0, 0, 0, 0)),
        "arm_l": ((18, 0.45, 0.75, 0), (0, 0, 0, 0)), "forearm_l": ((16, 0.45, 0.5, -8), (0, 0, 0, 0)), "paw_l": ((14, 0.45, 0.15, 0), (0, 0, 0, 0)),
        "thigh_r": ((18, 0.45, 0.5, 0), (0, 0, 0, 0)), "shank_r": ((14, 0.45, 0.25, 6), (0, 0, 0, 0)), "hoof_r": ((14, 0.45, 0.9, 0), (0, 0, 0, 0)),
        "arm_r": ((18, 0.45, 0.25, 0), (0, 0, 0, 0)), "forearm_r": ((16, 0.45, 0.0, -8), (0, 0, 0, 0)), "paw_r": ((14, 0.45, 0.65, 0), (0, 0, 0, 0)),
        "tail_1": ((5, 0.45, 0.0, 0), (3, 0.12, 0.0, 0)), "tail_2": ((7, 0.45, 0.85, 0), (5, 0.12, 0.85, 0)), "tail_3": ((9, 0.45, 0.7, 0), (7, 0.12, 0.7, 0)),
    },
}


def build_rigs():
    rigs = {}
    for animal, rows in ANIMALS.items():
        rig = rigs[animal] = {}
        for name, parent, joint, axis, swing, material, clear, _ in rows:
            row = dict(parent=parent, joint=tuple(joint), axis=axis, swing=swing, material=material, clear=clear)
            rig[name] = row
            if name.endswith("_l"):
                other = dict(row, joint=(-joint[0], *joint[1:]), axis=axis and (axis[0], -axis[1], -axis[2]))
                other["parent"] = parent[:-2] + "_r" if parent and parent.endswith("_l") else parent
                rig[name[:-2] + "_r"] = other
        for name, row in rig.items():
            row["weld"] = row["axis"] is None
            if row["axis"]:
                table = MOTION[animal]
                go, idle = table.get(name) or table[name[:-2]]
                row.update(zip(("amplitude", "speed", "phase", "offset"), go))
                row["idle"] = dict(zip(("amplitude", "speed", "phase", "offset"), idle))
    return rigs


RIGS = build_rigs()


def mirrored(ob):
    copy = ob.copy()
    copy.data = ob.data.copy()
    bpy.context.collection.objects.link(copy)
    n = np.empty(len(copy.data.vertices) * 3)
    copy.data.attributes["NN"].data.foreach_get("vector", n)
    copy.data.transform(Matrix.Diagonal((-1, 1, 1, 1)))
    copy.data.flip_normals()
    write_normals(copy, n.reshape(-1, 3) * A((-1, 1, 1)))
    smooth_normals(copy)
    return copy


def piece(animal, name):
    """The piece with its origin at the joint."""
    base = name[:-2] + "_l" if name.endswith("_r") else name
    maker = next(row[-1] for row in ANIMALS[animal] if row[0] == base)
    ob = maker()
    if name.endswith("_r"):
        ob = mirrored(ob)
    ob.data.transform(Matrix.Translation(-Vector(RIGS[animal][name]["joint"])))
    return ob


def posed(animal, pose=None, pieces=None):
    """All pieces as one mesh; pose = {piece: degrees} turns joints the way the game will."""
    rig, pose = RIGS[animal], pose or {}

    def place(name):
        row = rig[name]
        above = rig[row["parent"]]["joint"] if row["parent"] else (0, 0, 0)
        m = Matrix.Translation(Vector(row["joint"]) - Vector(above))
        if row["axis"]:
            m = m @ Matrix.Rotation(math.radians(pose.get(name, 0)), 4, Vector(row["axis"]))
        return (place(row["parent"]) if row["parent"] else Matrix.Identity(4)) @ m

    parts, made = [], {}
    for name in rig:
        base = name[:-2] + "_l" if name.endswith("_r") else name
        if base not in made:
            made[base] = piece(animal, base)
        ob = mirrored(made[base]) if name.endswith("_r") else made[base]
        m = place(name)
        n = np.empty(len(ob.data.vertices) * 3)
        ob.data.attributes["NN"].data.foreach_get("vector", n)
        if not name.endswith("_r"):
            ob = ob.copy()
            ob.data = ob.data.copy()
            bpy.context.collection.objects.link(ob)
        ob.data.transform(m)
        write_normals(ob, n.reshape(-1, 3) @ A(m.to_3x3()).T)
        smooth_normals(ob)
        print("   ", name, sum(len(f.vertices) - 2 for f in ob.data.polygons))
        parts.append(ob)
    for ob in made.values():
        bpy.data.objects.remove(ob)
    return join(parts)


def testing(animal, way):
    """Every joint turned to 25 degrees (or its own limit): gaps would show here."""
    return posed(animal, {name: max(min(25 * way, row["swing"][1]), row["swing"][0]) * (0.4 if name in ("body", "neck") else 1) for name, row in RIGS[animal].items() if row["axis"]})


def striding(animal, t):
    pose = {}
    for name, row in RIGS[animal].items():
        if row["axis"]:
            pose[name] = row["offset"] + row["amplitude"] * math.sin(math.tau * (row["speed"] * t + row["phase"]))
    return posed(animal, pose)


def lineup():
    """All three beside a player of 5 studs."""
    parts = []
    for animal, x, y, turn in (("ridgeback", 3.6, 2.5, 0.5), ("hopper", -5.0, -1.5, 0.6), ("glider", -8.5, 3.5, 0.45)):
        ob = posed(animal)
        ob.data.transform(Matrix.Translation((x, y, 2.6 if animal == "glider" else 0)) @ Matrix.Rotation(turn, 4, "Z"))
        write_normals(ob, [v.vector[:] for v in ob.data.vertex_normals])
        parts.append(ob)
    for at, size in (((0, 0, 1), (0.95, 0.95, 2)), ((0, 0, 3), (2, 1, 2)), ((-1.5, 0, 3), (0.95, 0.95, 2)), ((1.5, 0, 3), (0.95, 0.95, 2)), ((0, 0, 4.5), (1.1, 1.1, 1.0))):
        x, y, z = (v / 2 for v in size)
        verts = [(at[0] - 2.6 + a * x, at[1] - 4 + b * y, at[2] + c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        parts.append(plain(tidy(mesh_object("Player", verts, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])), only((0.72, 0.72, 0.74)), crisp=20))
    return join(parts)


MODELS = {f"{animal}_{name}": (lambda a=animal, n=name: piece(a, n)) for animal in ANIMALS for name in RIGS[animal]}
PICTURES = {}
for _animal in ANIMALS:
    PICTURES[f"{_animal}_whole"] = lambda a=_animal: posed(a)
    PICTURES[f"{_animal}_test"] = lambda a=_animal: testing(a, 1)
    PICTURES[f"{_animal}_test2"] = lambda a=_animal: testing(a, -1)
    PICTURES[f"{_animal}_idle"] = lambda a=_animal: posed(a, {name: row["swing"] and MOTION[a].get(name.removesuffix("_l").removesuffix("_r"), ((0,) * 4,) * 2)[1][3] for name, row in RIGS[a].items() if row["axis"]})
    PICTURES[f"{_animal}_stride"] = lambda a=_animal: striding(a, 0.25)
PICTURES["lineup"] = lineup
MODELS.update({f"{animal}_whole": PICTURES[f"{animal}_whole"] for animal in ANIMALS})

SIDE, FRONT, SLANT = (1, -0.02, 0.06), (0, -1, 0.08), (0.75, -1, 0.3)


def roblox(v):
    """Blender (front -Y, up Z) to Roblox (front -Z, up Y): a pure turn, nothing is mirrored."""
    return v and [round(-v[0], 4) + 0.0, round(v[2], 4) + 0.0, round(v[1], 4) + 0.0]


def export_animal(animal, folder):
    """All pieces and the rig file."""
    rig = {}
    for name, row in RIGS[animal].items():
        k.reset()
        ob = piece(animal, name)
        ob.name = f"{animal}_{name}"
        p = coords(ob)
        middle = (p.min(axis=0) + p.max(axis=0)) / 2
        size = p.max(axis=0) - p.min(axis=0)
        ob.data.calc_loop_triangles()
        rig[name] = {**row, "joint": roblox(row["joint"]), "axis": roblox(row["axis"]), "middle": roblox(tuple(float(v) for v in middle)),
                     "size": [round(float(size[i]), 3) for i in (0, 2, 1)], "triangles": len(ob.data.loop_triangles), "mesh": f"{ob.name}.json"}
        k.export(ob, folder / f"{ob.name}.json", rig[name])
    total = sum(r["triangles"] for r in rig.values())
    (folder / f"{animal}_rig.json").write_text(json.dumps({"name": animal, "axes": "Roblox: up +Y, front -Z, ground Y = 0", "triangles": total, "pieces": rig}, indent=1))
    print("RIG", animal, len(rig), "pieces", total, "triangles")


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in arguments[1:] or [*ANIMALS, *(f"{animal}_whole" for animal in ANIMALS)]:
        if name in ANIMALS:
            export_animal(name, folder)
            continue
        k.reset()
        ob = (PICTURES.get(name) or MODELS[name])()
        ob.name = name
        k.render(ob, folder / name, size=900 if name in PICTURES else 420, views=(SLANT, SIDE, FRONT))
        if name.endswith("_whole"):
            for lamp in [o for o in bpy.data.objects if o.type == "LIGHT"]:
                bpy.data.objects.remove(lamp)
            k.render(ob, folder / f"{name}_clay", size=600, clay=True, views=(SLANT, SIDE))
        if name in MODELS:
            k.export(ob, folder / f"{name}.json", {"rig": f"{name.split('_')[0]}_rig.json"})
