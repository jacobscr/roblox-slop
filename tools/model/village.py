"""blender -b --factory-startup --python tools/model/village.py -- OUT_DIR [names]

Houses, landmarks and street furniture of the village. Crisp bevelled wood and stone (helpers below) next to soft masses.
Everything is built in local space with the front at -Y and moved with `put`; `warp` makes it crooked at the end.
"""
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import kit as k

P = k.PALETTE
mix, rgb = k.mix, k.rgb
TAU = math.tau
P = {
    **P,
    "wood": rgb(196, 138, 128), "wood_light": rgb(226, 176, 156), "wood_dark": rgb(122, 78, 100), "teal": rgb(40, 138, 148),
    "glow": rgb(255, 214, 178), "gold": rgb(255, 200, 70), "pearl": rgb(240, 232, 255), "iron": rgb(92, 78, 128),
    "leaf": rgb(96, 200, 160), "grass": rgb(84, 190, 166),
}


# ---------------------------------------------------------------- helpers

def tint(color, rng, amount=0.06):
    """Same colour, a little lighter or darker: neighbouring boards and stones must differ."""
    t = rng.uniform(-amount, amount)
    return mix(color, (1, 0.97, 0.92), t) if t > 0 else mix(color, (0.3, 0.16, 0.4), -t)


def make(verts, faces, color, outward=None, name="Piece"):
    """Mesh from points and faces. `outward(center, normal)` -> True or a number turns the piece if most faces look inward."""
    bm = bmesh.new()
    points = [bm.verts.new(v) for v in verts]
    for f in faces:
        ring = []
        for i in f:
            if points[i] not in ring:
                ring.append(points[i])
        if len(ring) > 2:
            try:
                bm.faces.new(ring)
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    if outward is None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    else:
        bm.normal_update()
        vote = sum((outward(f.calc_center_median(), f.normal) or -0.5) * f.calc_area() for f in bm.faces)
        if vote < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return k._object(name, bm, color)


def flat(items):
    out = []
    for item in items if isinstance(items, (list, tuple)) else [items]:
        out += flat(item) if isinstance(item, (list, tuple)) else [item]
    return out


def put(objects, at=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
    """Turns (roll around the view axis Y, pitch around X, yaw around Z), then moves. Degrees."""
    objects = flat(objects)
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Scale(scale, 4)
    for ob in objects:
        ob.data.transform(m)
    return objects


def warp(objects, f):
    objects = flat(objects)
    for ob in objects:
        for v in ob.data.vertices:
            v.co = f(v.co.copy())
        ob.data.update()
    return objects


def paint(ob, f):
    """Own colour per point: f(position, normal) -> colour."""
    k._paint(ob, [f(v.co, v.normal) for v in ob.data.vertices])
    return ob


def box(at, size, color, turn=(0, 0, 0), bevel=None, crook=0.05, taper=1.0, cuts=0, seed=0, drop=None):
    """Bevelled, slightly crooked block. `taper` narrows its top, `cuts` divides the longest side so that it can be bent,
    `drop` leaves out the hidden side that looks this way (after turning)."""
    rng = random.Random(seed * 31 + round(at[0] * 13 + at[1] * 7 + at[2] * 5))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    small = min(size)
    for v in bm.verts:
        s = taper if v.co.z > 0 else 1
        v.co = Vector((v.co.x * size[0] * s, v.co.y * size[1] * s, v.co.z * size[2]))
        v.co += Vector([rng.uniform(-crook, crook) * min(small * 1.4, d) for d in size])
    offset = small * 0.14 if bevel is None else bevel
    if offset:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=offset, segments=1, affect="EDGES", profile=0.5)
    axis = max(range(3), key=lambda i: size[i])
    for i in range(cuts):
        normal = Vector([1 if j == axis else 0 for j in range(3)])
        where = normal * size[axis] * ((i + 1) / (cuts + 1) - 0.5)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=where, plane_no=normal)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    r = [math.radians(a) for a in turn]
    bm.transform(Matrix.Translation(at) @ Matrix.Rotation(r[2], 4, "Z") @ Matrix.Rotation(r[1], 4, "Y") @ Matrix.Rotation(r[0], 4, "X"))
    if drop:
        bm.normal_update()
        way = Vector(drop).normalized()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(way) > 0.5], context="FACES")
    return k._object("Box", bm, color)


def beam(a, b, width, color, depth=None, bevel=None, crook=0.04, taper=1.0, cuts=0, seed=0):
    """Block from point a to point b."""
    a, b = Vector(a), Vector(b)
    way = b - a
    ob = box((0, 0, 0), (width, depth or width, way.length), color, bevel=bevel, crook=crook, taper=taper, cuts=cuts, seed=seed + round(a.x * 3 + b.z))
    ob.data.transform(Matrix.Translation((a + b) / 2) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4())
    return ob


def stone(at, size, color, turn=(0, 0, 0), seed=0):
    return box(at, size, color, turn, bevel=min(size) * 0.2, crook=0.09, seed=seed)


def lathe(profile, color, sides=32, steps=1, wave=None, out=True, name="Lathe"):
    """Turned form around Z from (radius, z) points, bottom to top. `wave(angle, t, r, z)` -> (r, z) makes it uneven."""
    line = [(max(p[0], 0), p[2]) for p in k.curve([(r, 0, z) for r, z in profile], steps)] if steps > 1 else list(profile)
    verts, faces = [], []
    n = len(line)
    for i, (r, z) in enumerate(line):
        for s in range(sides):
            a = s / sides * TAU
            rr, zz = wave(a, i / (n - 1), r, z) if wave else (r, z)
            verts.append((math.cos(a) * rr, math.sin(a) * rr, zz))
    for i in range(n - 1):
        for s in range(sides):
            e = (s + 1) % sides
            faces.append((i * sides + s, i * sides + e, (i + 1) * sides + e, (i + 1) * sides + s))
    bm = bmesh.new()
    points = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([points[i] for i in f])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    if not out:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return k._object(name, bm, color)


def rail(path, profile, color, closed=False, name="Rail"):
    """Sweeps an open profile of (outward, y) points along a flat path of ((x, z), (nx, nz)) points."""
    verts, faces = [], []
    m = len(profile)
    for (x, z), (nx, nz) in path:
        for o, y in profile:
            verts.append((x + nx * o, y, z + nz * o))
    n = len(path)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for p in range(m - 1):
            faces.append((i * m + p, j * m + p, j * m + p + 1, i * m + p + 1))
    if not closed:
        faces += [tuple(range(m)), tuple((n - 1) * m + p for p in range(m))]
    return make(verts, faces, color, name=name) if not closed else make(verts, faces, color, outward=lambda c, q: -q.y if abs(q.y) > 0.3 else 1e-9, name=name)


def frame_profile(width, front, back, bevel):
    return [(0, back), (0, front + bevel), (bevel, front), (width - bevel, front), (width, front + bevel), (width, back)]


def circle_path(radius, sides, squash=1.0, wob=0.0, seed=0):
    rng = random.Random(seed)
    out = []
    for i in range(sides):
        a = -i / sides * TAU
        r = radius * (1 + rng.uniform(-wob, wob))
        out.append(((math.cos(a) * r, math.sin(a) * r * squash), (math.cos(a), math.sin(a))))
    return out


def arch_path(width, height, round_steps=8, straight=2):
    """Door outline from the left foot over the round top to the right foot."""
    r = width / 2
    spring = height - r
    out = [((-r, spring * i / straight), (-1, 0)) for i in range(straight)]
    for i in range(round_steps + 1):
        a = math.pi - i / round_steps * math.pi
        out.append(((math.cos(a) * r, spring + math.sin(a) * r), (math.cos(a), math.sin(a))))
    out += [((r, spring * (straight - 1 - i) / straight), (1, 0)) for i in range(straight)]
    return out


def plate(outline, depth, color, bevel=0.12, y=0.0, puff=0.0):
    """Thick flat piece from an (x, z) outline, front face at y - depth with a bevelled rim. `puff` domes the front."""
    n = len(outline)
    area = sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1] for i in range(n))
    if area < 0:
        outline = outline[::-1]
    inner = []
    for i in range(n):
        a, b, c = Vector(outline[i - 1]), Vector(outline[i]), Vector(outline[(i + 1) % n])
        e1, e2 = (b - a).normalized(), (c - b).normalized()
        n1, n2 = Vector((-e1.y, e1.x)), Vector((-e2.y, e2.x))
        half = (n1 + n2)
        half = half / max(half.length_squared / 2, 0.5)
        inner.append(b + half * bevel)
    verts = [(x, y, z) for x, z in outline] + [(x, y - depth + bevel, z) for x, z in outline] + [(p.x, y - depth, p.y) for p in inner]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, n + j, n + i), (n + i, n + j, 2 * n + j, 2 * n + i)]
    if puff:
        middle = sum(inner, Vector((0, 0))) / n
        verts.append((middle.x, y - depth - puff, middle.y))
        faces += [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
    else:
        faces.append(tuple(range(2 * n, 3 * n)))
    faces.append(tuple(range(n)))
    return make(verts, faces, color, name="Plate")


def lying(outline, z, height, color, bevel=0.15):
    """Plate lying on the ground: outline in (x, y), top at z + height."""
    ob = plate([(x, y) for x, y in outline], height, color, bevel)
    ob.data.transform(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
    return ob


def rounded(width, depth, sides=12, power=3.0, wob=0.05, seed=0, at=(0, 0)):
    """Outline of a worn slab: between an ellipse (power 2) and a box."""
    rng = random.Random(seed)
    out = []
    for i in range(sides):
        a = (i + 0.5) / sides * TAU
        c, s = math.cos(a), math.sin(a)
        r = (abs(c) ** power + abs(s) ** power) ** (-1 / power) * (1 + rng.uniform(-wob, wob))
        out.append((at[0] + c * r * width / 2, at[1] + s * r * depth / 2))
    return out


def shingles(profile, width, rows, colors, thick=0.24, seed=0, skip=None, lap=1.65, ragged=0.12, tip=0.62):
    """Hand-cut rounded shingles on a turned roof; `profile` runs from the eaves (radius, z) to the top. One mesh."""
    rng = random.Random(seed)
    line = [(p[0], p[2]) for p in k.curve([(r, 0, z) for r, z in profile], 8)]
    lengths = [0.0]
    for a, b in zip(line, line[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    total = lengths[-1]

    def at(s):
        s = min(max(s, 0), total)
        i = next((i for i in range(1, len(lengths)) if lengths[i] >= s), len(lengths) - 1)
        t = (s - lengths[i - 1]) / max(lengths[i] - lengths[i - 1], 1e-6)
        a, b = line[i - 1], line[i]
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        return Vector((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)), d

    step = total / rows
    verts, faces, paints = [], [], []
    for row in range(rows):
        s0 = row * step
        base, up = at(s0 + step * 0.4)
        count = max(round(TAU * max(at(s0)[0].x, 0.4) / width), 5)
        for i in range(count):
            a = (i + (row % 2) * 0.5 + rng.uniform(-0.08, 0.08)) / count * TAU
            if skip and skip(a % TAU, base.y):
                continue
            w = TAU * at(s0)[0].x / count * rng.uniform(1.0, 1.12)
            long = step * lap * rng.uniform(1 - ragged, 1 + ragged)
            out2 = Vector((up.y, -up.x))
            radial, around = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            down = -(radial * up.x + Vector((0, 0, up.y)))
            normal = radial * out2.x + Vector((0, 0, out2.y))
            swing = rng.uniform(-0.09, 0.09)
            lift = rng.uniform(0, thick * 0.4)
            start = base + up * (long - step * 0.4 - step * 0.35)
            origin = radial * start.x + Vector((0, 0, start.y))
            narrow = min(max(start.x, 0.1) / max(at(s0)[0].x, 0.1), 1)

            def spot(x, l, d):
                x *= narrow + (1 - narrow) * l
                x += swing * l * w
                bend = x * x * w * w / (2 * max(base.x, w))
                return origin + around * (x * w) + down * (l * long) + normal * (d - bend * 0.8)

            edge = [(0.5, tip), (0.34, 0.9), (0.0, 1.0), (-0.34, 0.9), (-0.5, tip)]
            n = len(verts)
            verts += [spot(-0.5, 0, 0.0), spot(0.5, 0, 0.0)] + [spot(x, l, thick * (0.4 + 0.6 * l) + lift * l) for x, l in edge]
            verts += [spot(0, 0.6, thick * 1.35 + lift)]
            verts += [spot(x, l, -0.06) for x, l in edge]
            ring = [n + q for q in range(7)]
            faces += [(ring[q], ring[(q + 1) % 7], n + 7) for q in range(7)]
            faces += [(n + 2 + q, n + 8 + q, n + 9 + q, n + 3 + q) for q in range(4)]
            c = colors[min(int((row + rng.uniform(0, 0.99)) / rows * len(colors)), len(colors) - 1)]
            c = tint(c, rng, 0.13)
            paints += [mix(c, (0.3, 0.14, 0.42), 0.25)] * 2 + [c] * 5 + [mix(c, (1, 0.96, 0.92), 0.1)] + [mix(c, (0.3, 0.14, 0.42), 0.35)] * 5
    bm = bmesh.new()
    points = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([points[i] for i in f])
    ob = k._object("Shingles", bm, colors[0])
    k._paint(ob, paints)
    ob.data.update()
    up = sum(p.area * (1 if p.normal.dot(Vector((p.center.x, p.center.y, 0)).normalized() + Vector((0, 0, 0.4))) > 0 else -1) for p in ob.data.polygons)
    if up < 0:
        ob.data.flip_normals()
    return ob


def decal(surface, start, way, radius, height, color, sides=11, wob=0.08, stretch=(1, 1), spin=0.0, seed=0):
    """Raised patch that follows a surface, found with a ray from `start` along `way`."""
    tree = BVHTree.FromPolygons([v.co for v in surface.data.vertices], [p.vertices for p in surface.data.polygons])
    hit, normal, _, _ = tree.ray_cast(Vector(start), Vector(way).normalized())
    if hit is None:
        raise ValueError(f"no surface at {start}")
    if normal.dot(Vector(way)) > 0:
        normal = -normal
    side = normal.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
    up = side.cross(normal).normalized()
    if up.z < 0:
        up, side = -up, -side
    rng = random.Random(seed)
    rings = []
    for scale, lift in ((1.0, -0.04), (0.97, height * 0.6), (0.78, height)):
        ring = []
        for i in range(sides):
            a = i / sides * TAU
            r = radius * scale * (1 + math.sin(a * 2 + seed) * wob + math.sin(a * 3 + seed * 2) * wob * 0.6)
            x, z = math.cos(a) * r * stretch[0], math.sin(a) * r * stretch[1]
            x, z = x * math.cos(spin) - z * math.sin(spin), x * math.sin(spin) + z * math.cos(spin)
            p, n, _, _ = tree.find_nearest(hit + side * x + up * z)
            if n.dot(normal) < 0:
                n = -n
            ring.append(p + n * lift)
        rings.append(ring)
    verts = [p for ring in rings for p in ring] + [hit + normal * height * 1.15]
    faces = []
    for j in range(2):
        for i in range(sides):
            e = (i + 1) % sides
            faces.append((j * sides + i, j * sides + e, (j + 1) * sides + e, (j + 1) * sides + i))
    faces += [(2 * sides + i, 2 * sides + (i + 1) % sides, 3 * sides) for i in range(sides)]
    return make(verts, faces, color, outward=lambda c, q: q.dot(normal) > 0, name="Decal")


def blade(base, tip, width, color, bow=0.3, cells=3):
    """Cheap grass or leaf blade with two sides."""
    a, b = Vector(base), Vector(tip)
    way = b - a
    side = way.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.1 * way.length else Vector((1, 0, 0))
    lift = side.cross(way).normalized()
    if lift.z < 0:
        lift = -lift
    verts, faces = [], []
    for i in range(cells + 1):
        t = i / cells
        c = a + way * t + lift * math.sin(t * math.pi * 0.8) * way.length * bow
        w = width / 2 * (1 - t) ** 0.7 * (0.7 + 0.6 * math.sin(t * math.pi))
        verts += [c - side * w, c + lift * width * 0.18 * (1 - t), c + side * w, c - lift * width * 0.12 * (1 - t)]
    for i in range(cells):
        for q in range(4):
            e = (q + 1) % 4
            faces.append((i * 4 + q, i * 4 + e, i * 4 + 4 + e, i * 4 + 4 + q))
    return make(verts, faces, color, name="Blade")


def tuft(at, size, color, count=5, seed=0):
    rng = random.Random(seed)
    out = []
    for i in range(count):
        a = i / count * TAU + rng.uniform(-0.4, 0.4)
        r = size * rng.uniform(0.35, 0.6)
        out.append(blade(at, (at[0] + math.cos(a) * r, at[1] + math.sin(a) * r, at[2] + size * rng.uniform(0.7, 1.1)), size * 0.3, tint(color, rng, 0.1), bow=0.12))
    return out


def little_mushroom(at, size, cap, stem=None, lean=0.0, sides=12):
    s = size
    foot = lathe([(0.24 * s, -0.1 * s), (0.17 * s, 0.3 * s), (0.15 * s, 0.7 * s)], stem or P["cream"], 8)
    top = lathe([(0.12 * s, 0.6 * s), (0.5 * s, 0.52 * s), (0.56 * s, 0.6 * s), (0.44 * s, 0.86 * s), (0.2 * s, 1.02 * s), (0, 1.05 * s)], cap, sides)
    return put([foot, top], at, roll=lean)


def flower(at, size, color, middle=None, yaw=0.0, pitch=-55.0, petals=5):
    """Open blossom looking up and forward."""
    out = []
    for i in range(petals):
        a = i / petals * TAU
        c, s = math.cos(a), math.sin(a)
        q = [(0.1, 0), (0.28, -0.17), (0.5, -0.21), (0.66, -0.1), (0.66, 0.1), (0.5, 0.21), (0.28, 0.17)]
        verts = [(size * (x * c - w * s), -size * (0.05 + 0.25 * x * x), size * (x * s + w * c)) for x, w in q] + [(size * 0.36 * c, size * 0.04, size * 0.36 * s)]
        out.append(make(verts, [(0, 1, 2, 3, 4, 5, 6)] + [(j, (j + 1) % 7, 7) for j in range(7)], color, name="Petal"))
    out.append(k.blob((0, -size * 0.1, 0), (size * 0.4, size * 0.28, size * 0.4), middle or P["cream"], detail=1))
    return put(out, at, yaw=yaw, pitch=pitch)


def window(radius, frame, seed=0, sides=16, bars=True, sill=None, glass=None, depth=0.7):
    """Round window looking to -Y: deep frame, glass set back, crossbars, sill."""
    w = radius * 0.3
    out = [rail(circle_path(radius, sides, wob=0.02, seed=seed), frame_profile(w, -depth, 0.8, w * 0.3), frame, closed=True)]
    pane = plate([p for p, _ in circle_path(radius * 1.04, sides)], 0.3, glass or P["glow"], 0.05, y=0.2, puff=0.05)
    low, high = mix(glass or P["glow"], P["coral"], 0.45), mix(glass or P["glow"], (1, 1, 1), 0.45)
    paint(pane, lambda c, n: mix(low, high, min(max((c.z - c.x * 0.5) / radius * 0.5 + 0.5, 0), 1)))
    out.append(lit(pane))
    if bars:
        out.append(box((0.03 * radius, -0.2, 0), (radius * 0.17, 0.35, radius * 2.02), frame, bevel=0.05, seed=seed))
        out.append(box((0, -0.24, radius * 0.08), (radius * 2.02, 0.35, radius * 0.17), frame, bevel=0.05, seed=seed + 1))
    if sill:
        out.append(box((0, -depth * 0.9, -radius * 1.32), (radius * 2.3, depth * 1.8, radius * 0.3), sill, turn=(0, 2, 0), seed=seed))
    return out


def door(width, height, leaf, planks=5, seed=0, metal=None, eye=True, back=None):
    """Arched door leaf of upright boards, front at y = -0.3, with straps, a knob and a little round window."""
    rng = random.Random(seed)
    r, spring = width / 2, height - width / 2
    out = []
    top = lambda x: spring + math.sqrt(max(r * r - x * x, 0))
    w = width / planks
    for i in range(planks):
        a, b = -r + i * w + 0.03, -r + (i + 1) * w - 0.03
        shape = [(a, 0), (b, 0), (b, top(b)), ((a + b) / 2, top((a + b) / 2)), (a, top(a))]
        out.append(lit(plate(shape, 0.3 + rng.uniform(0, 0.07), tint(leaf, rng, 0.12), 0.07), 0.5))
    out.append(plate([(-r, 0), (r, 0), (r, spring), (r * 0.7, spring + r * 0.7), (0, height), (-r * 0.7, spring + r * 0.7), (-r, spring)], 0.05, back or P["ink"], 0.01, y=0.03))
    metal = metal or P["iron"]
    for z in (height * 0.2, height * 0.56):
        strap = [(-r, z - 0.24), (r * 0.35, z - 0.17), (r * 0.62, z), (r * 0.35, z + 0.17), (-r, z + 0.24)]
        out.append(plate(strap, 0.16, metal, 0.05, y=-0.32))
    out.append(k.blob((r * 0.62, -0.62, height * 0.42), (0.55, 0.5, 0.55), metal, detail=1))
    if eye:
        out += put(window(width * 0.13, metal, sides=10, bars=False, depth=0.3), (0, -0.3, height * 0.77))
    return out


def stone_arch(width, height, size, depth, color, count=11, seed=0, y=0.0):
    """Door frame of single wedge stones, keystone bigger."""
    rng = random.Random(seed)
    r, spring = width / 2, height - width / 2
    total = 2 * spring + math.pi * r
    out = []
    for i in range(count):
        s = (i + 0.5) / count * total
        long = total / count
        if s < spring:
            x, z, a = -r, s, 180.0
        elif s > total - spring:
            x, z, a = r, total - s, 0.0
        else:
            a = 180 - math.degrees((s - spring) / r)
            x, z = math.cos(math.radians(a)) * r, spring + math.sin(math.radians(a)) * r
            long *= 1.12
        key = 1.28 if i == count // 2 else rng.uniform(0.9, 1.12)
        nx, nz = math.cos(math.radians(a)), math.sin(math.radians(a))
        piece = stone((0, 0, 0), (size * key, depth * rng.uniform(0.94, 1.06) * (1.12 if key > 1.2 else 1), long * 0.98), tint(color, rng, 0.14), seed=seed + i)
        out += put(piece, (x + nx * size * 0.5, y, z + nz * size * 0.5), roll=-a)
    return out


def wood_arch(width, height, thick, front, back, color, seed=0):
    path = arch_path(width, height)
    return [rail(path, frame_profile(thick, front, back, thick * 0.22), color)]


def steps(width, count, color, y, rise=0.45, run=1.5, seed=0):
    """Worn slabs down from the door; y = front of the house, the lowest reaches furthest."""
    rng = random.Random(seed)
    out = []
    for i in range(count):
        w = width + (count - 1 - i) * 1.3
        d = run * (count - i) + 1.2
        out.append(lying(rounded(w, d, 12, 4, 0.035, seed + i, (rng.uniform(-0.2, 0.2), y - d / 2 + 1.2)), i * rise - 0.3, rise + 0.3, tint(color, rng, 0.1), 0.13))
    return out


def chimney(at, height, color, layers=4, radius=1.0, seed=0, pot=None):
    """Crooked stack of stones with a clay pot."""
    rng = random.Random(seed)
    out = []
    h = height / layers
    for i in range(layers):
        n = 4
        for j in range(n):
            a = (j + (i % 2) * 0.5) / n * 360 + rng.uniform(-5, 5)
            r = radius * 0.55
            x, y = math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r
            out.append(stone((x + math.sin(i * 1.3) * 0.12, y, h * (i + 0.5)), (radius * 0.95, radius * 1.35, h * 1.04), tint(color, rng, 0.16), (0, 0, a), seed + i * 5 + j))
    out.append(lying(rounded(radius * 2.7, radius * 2.7, 8, 3, 0.05, seed), height - 0.05, 0.4, color, 0.1))
    out.append(put(lathe([(radius * 0.7, 0), (radius * 0.6, 0.7), (radius * 0.78, 0.85), (radius * 0.78, 1.15), (radius * 0.5, 1.15), (radius * 0.45, 0.6), (0, 0.6)], pot or P["coral"], 10), (0, 0, height + 0.3)))
    return put(out, at)


def lit(ob, amount=0.85):
    """Glass and lamps keep their own colour, no matter how deep they sit; small amounts brighten boards under a roof."""
    for one in flat(ob):
        one["lit"] = amount
    return ob


def done(parts, name, **light):
    parts = flat(parts)
    for ob in parts:
        layer = ob.data.attributes.new("Lit", "FLOAT", "POINT")
        layer.data.foreach_set("value", [ob.get("lit", 0.0)] * len(ob.data.vertices))
    ob = k.keep(parts, name=name)
    own = [tuple(d.color[:3]) for d in ob.data.color_attributes["Col"].data]
    settings = {"shade": 0.75, "light": 0.2, "ground": 0.16, "mottled": 0.03, "smooth_angle": 46}
    k.finish(ob, **{**settings, **light})
    for own_color, glow, d in zip(own, ob.data.attributes["Lit"].data, ob.data.color_attributes["Col"].data):
        if glow.value:
            d.color = (*k.mix(tuple(d.color[:3]), own_color, glow.value), 1)
    m = ob.modifiers.new("Crisp", "WEIGHTED_NORMAL")  # flat faces stay flat, only the bevels turn
    m.keep_sharp, m.weight = True, 60
    bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


# ---------------------------------------------------------------- houses

def mushroom_house():
    """A plump toadstool that leans a little; the cap droops at the sides and lifts like an eyebrow over the door."""
    rng = random.Random(5)
    stem = lathe([(7.0, -0.4), (7.7, 0.8), (7.5, 2.6), (6.7, 5.5), (6.0, 8.5), (5.6, 11.6)], P["cream"], 36, 2,
                 wave=lambda a, t, r, z: (r * (1 + 0.025 * math.sin(a * 3 + 1) + 0.02 * math.sin(a * 5 + z * 0.3)), z))
    paint(stem, lambda c, n: mix(mix(P["blush"], P["pink"], 0.25), P["cream"], min(max(c.z / 5, 0), 1)))

    def droop(c):
        a, r = math.atan2(c.y, c.x), math.hypot(c.x, c.y)
        edge = min(r / 11.0, 1.1) ** 3
        front = max(math.cos(a + math.pi / 2), 0) ** 2
        c.z += edge * (-1.0 + 2.5 * front + 0.45 * math.sin(a * 3 + 0.6) + 0.25 * math.sin(a * 7))
        s = 1 + edge * (0.05 * math.sin(a * 4 + 2) - 0.06 * front)
        lean = max(c.z - 9, 0)
        return Vector((c.x * s + lean * 0.09 + lean ** 2 * 0.012, c.y * s, c.z))

    sides = 56
    under = lathe([(5.0, 11.4), (7.6, 10.7), (10.0, 9.7)], P["pink"], sides, 1, out=False,
                  wave=lambda a, t, r, z: (r, z - (0.34 if round(a / TAU * sides) % 2 else 0) * (0.4 + t)))
    paint(under, lambda c, n: mix(P["blush"], P["pink"], 0.35))
    cap = lathe([(9.9, 9.7), (10.8, 9.35), (11.2, 10.0), (10.7, 11.6), (9.2, 14.2), (6.8, 16.6), (3.6, 18.2), (0, 18.8)], P["raspberry"], 44, 2)
    paint(cap, lambda c, n: mix(mix(P["raspberry"], P["violet"], 0.12), mix(P["coral"], P["raspberry"], 0.3), min(max((c.z - 9.5) / 8, 0), 1)))
    warp([under, cap], droop)
    parts = [stem, under, cap]
    spots = [(-4.6, -4.6, 1.75), (-7.6, -2.2, 1.15), (-1.2, -6.9, 0.85), (6.6, -4.4, 1.5), (4.6, -1.2, 0.8), (3.0, 5.4, 1.9), (-4.4, 5.6, 1.2), (8.6, 1.2, 0.95), (-1.2, 0.6, 1.5), (-9.2, 1.8, 0.8), (9.3, -3.1, 0.6)]
    for i, (x, y, r) in enumerate(spots):
        parts.append(decal(cap, (x * 1.6, y * 1.6, 30), Vector((-x * 0.6, -y * 0.6, -15)), r, 0.34, mix(P["cream"], P["blush"], 0.12), sides=13, seed=i))
    parts += put(door(5.2, 7.7, P["teal"], seed=2), (0, -7.5, 0.9))
    parts += put(stone_arch(5.2, 7.7, 1.25, 2.3, P["stone"], 11, seed=4), (0, -7.4, 0.9))
    parts += steps(7.4, 2, P["stone"], -8.2, seed=3)
    for yaw, z, r in ((47, 6.0, 1.45), (-52, 5.4, 1.15), (150, 5.8, 1.3)):
        a = math.radians(yaw - 90)
        parts += put(window(r, P["wood_dark"], sill=P["wood"], seed=yaw % 7), (math.cos(a) * 6.55, math.sin(a) * 6.55, z), yaw=yaw, pitch=-6)
    parts += put(chimney((0, 0, 0), 4.6, P["stone"], 4, 1.15, 7), (4.6, 2.6, 15.0), roll=6)
    # a shed-like dormer in the cap
    parts += put(window(1.3, P["wood_dark"], sides=14, depth=0.9), (2.0, -9.6, 14.9), yaw=14, pitch=-4)
    parts += put(put(lathe([(1.6, -0.4), (1.6, 5.5)], P["cream"], 16), pitch=-90), (2.0, -9.6, 14.9), yaw=14, pitch=-4)
    hood = [plate([(-2.1, -0.5), (-1.5, 0.75), (0, 1.5), (1.6, 0.8), (2.0, -0.3), (1.55, -0.3), (1.2, 0.45), (0, 1.0), (-1.15, 0.4), (-1.65, -0.5)], 4.4, P["wood"], 0.14, y=2.6)]
    parts += put(hood, (2.0, -9.6, 15.55), yaw=14, pitch=-4)
    for x, y, s, lean in ((-7.6, -5.4, 2.6, -9), (-6.2, -6.8, 1.7, 8), (-8.7, -4.0, 1.4, -14)):
        parts += little_mushroom((x, y, 0), s, P["coral"], lean=lean)
    for i, (x, y, s) in enumerate(((7.0, -5.4, 2.6), (8.3, -3.6, 1.9), (-5.0, -8.0, 1.6), (4.6, 7.4, 2.4))):
        parts += tuft((x, y, -0.1), s, P["grass"], seed=i)
    return done(warp(parts, lambda c: Vector((c.x - 0.02 * c.z + 0.0016 * c.z ** 2, c.y, c.z))), "MushroomHouse", reach=4.5)


def sheet(rows, thick, color, f=None, name="Sheet"):
    """Bent cloth, leaf or husk from a grid of points, closed all around. `f(i, j)` 0..1 gives own colours."""
    bm = bmesh.new()
    grid = [[bm.verts.new(p) for p in row] for row in rows]
    for a, b in zip(grid, grid[1:]):
        for q in range(len(a) - 1):
            bm.faces.new((a[q], a[q + 1], b[q + 1], b[q]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    points = {}
    if f:
        for i, row in enumerate(grid):
            for j, v in enumerate(row):
                points[tuple(round(c, 5) for c in v.co)] = f(i / (len(grid) - 1), j / (len(row) - 1))
    tree = [(Vector(p), c) for p, c in points.items()]
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = k._object(name, bm, color)
    if f:
        paint(ob, lambda c, n: min(tree, key=lambda t: (t[0] - c).length_squared)[1])
    return ob


def carve(ob, cutter):
    m = ob.modifiers.new("Cut", "BOOLEAN")
    m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", cutter
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter)
    return ob


def awning(width, stripes, profile, colors, drop=1.2, thick=0.18, flare=1.0, dip=0.0, seed=0, steps=2):
    """Striped cloth over (y, z) points from back to front; every stripe ends in its own round scallop."""
    rng = random.Random(seed)
    line = [(p[1], p[2]) for p in k.curve([(0, y, z) for y, z in profile], steps)]
    out = []
    for i in range(stripes):
        rows = []
        for j, (y, z) in enumerate(line):
            t = j / (len(line) - 1)
            w = width * (1 + (flare - 1) * t)
            a, b = (-0.5 + i / stripes) * w, (-0.5 + (i + 1) / stripes) * w
            sag = lambda x: dip * ((2 * x / w) ** 2 - 1) * math.sin(t * math.pi * 0.9)
            m = (a + b) / 2
            rows.append([(a, y, z + sag(a)), (m, y, z + sag(m) + 0.07), (b, y, z + sag(b))])
        y, z = line[-1]
        d = drop * rng.uniform(0.9, 1.12)
        m, h = (a + b) / 2, (b - a) / 2
        rows.append([(a, y - 0.1, z - d * 0.55), (m, y - 0.16, z - d * 0.55), (b, y - 0.1, z - d * 0.55)])
        rows.append([(m - h * 0.62, y - 0.06, z - d * 0.92), (m, y - 0.1, z - d), (m + h * 0.62, y - 0.06, z - d * 0.92)])
        out.append(sheet(rows, thick, colors[i % len(colors)]))
    return out


def ring(at, radius, thick, color, sides=20, tubes=6, pitch=0.0, yaw=0.0):
    pts = [(radius + math.cos(-q / tubes * TAU) * thick, math.sin(-q / tubes * TAU) * thick) for q in range(tubes)]
    pts.append(pts[0])
    return put(lathe(pts[::-1], color, sides), at, pitch=pitch, yaw=yaw)


def pod_house():
    """A giant pea pod lies in the meadow, burst open in front: the peas are its windows, the upper husk is the roof."""
    long = 14.0

    def core(u):
        r = 6.8 * max(1 - abs(u) ** 2.2, 0) ** 0.68 * (1 + 0.05 * math.cos(u / 0.5 * TAU))
        return r, 6.1 + 2.4 * u * u + (0.8 * u if u > 0 else 0)

    def husk(u, deg, m):
        r, z = core(u)
        a = math.radians(deg)
        return Vector((long * u, -math.cos(a) * r * m * 0.98, z + math.sin(a) * r * m))

    nu, na = 46, 6

    def shell(first, last, m, thick, color, f):
        rows = []
        for i in range(nu + 1):
            u = -math.cos(i / nu * math.pi) * 0.55 + (i / nu * 2 - 1) * 0.45
            u *= 0.999
            a, b = first(u), last(u)
            rows.append([husk(u, a + (b - a) * j / na, m(u, j / na)) for j in range(na + 1)])
        return sheet(rows, thick, color, f)

    lobes = lambda u: 13 * (1 - abs(math.sin(u * 9.4 + 0.45)) ** 0.7) + 3 * math.sin(u * 5)
    over = lambda u: 23 + lobes(u) + 24 * math.exp(-((u + 0.04) / 0.26) ** 2)
    vein = lambda i: 0.5 + 0.5 * math.cos(i * TAU * 7)
    roof = shell(over, lambda u: 172, lambda u, t: 1.14 - 0.07 * min(t * 3, 1) + (0.05 * (1 - t * 5) if t < 0.2 else 0), 0.4, P["forest"],
                 lambda i, t: mix(mix(P["mint"], (1, 1, 0.9), 0.25), mix(P["forest"], P["mint"], 0.25 * vein(i)), min(t * 4, 1)))
    hull = shell(lambda u: -30 + 5 * math.sin(u * 9) + 26 * abs(u) ** 3 - 25 * math.exp(-((u + 0.04) / 0.22) ** 2), lambda u: -190, lambda u, t: 1.0 + (0.1 * (1 - t * 6) if t < 0.17 else 0), 0.35, P["deep"],
                 lambda i, t: mix(P["forest"], P["deep"], min(t * 3.4, 1)))
    wall = shell(lambda u: 74, lambda u: -62, lambda u, t: 0.93, 0.2, P["cream"], lambda i, t: mix(P["cream"], P["blush"], t * 0.9))
    lit(wall, 0.45)
    parts = [roof, hull, wall]
    parts.append(k.tube([(*husk(q / 10 * 0.985, 97, 1.075), 0.14 + 0.36 * (1 - abs(q / 10))) for q in range(-10, 11)], P["teal"], sides=6, steps=1))
    # door
    parts += put(door(5.2, 7.7, P["berry"], seed=6), (-0.6, -7.5, 0.7))
    parts += put(wood_arch(5.2, 7.7, 1.05, -1.2, 4.6, P["wood"]), (-0.6, -7.5, 0.7))
    parts += steps(6.6, 2, P["stone"], -8.2, rise=0.36, seed=9)
    # peas
    for u, r in ((0.45, 2.15), (-0.5, 1.8), (0.71, 1.15)):
        rr, z = core(u)
        at = (long * u, -rr * 0.94, z - 0.1)
        turn = u * 26
        parts += put(rail(circle_path(r, 18, wob=0.015, seed=3), frame_profile(r * 0.24, -0.6, 1.7, 0.14), P["wood"], closed=True), at, yaw=turn)
        pea = k.blob((0, 0.3, 0), (r * 2.02, r * 1.9, r * 2.02), P["mint"], detail=2)
        low, high = rgb(120, 214, 140), rgb(236, 255, 196)
        paint(pea, lambda c, n: mix(low, high, min(max(n.z * 0.5 - n.x * 0.35 + 0.45, 0), 1)))
        parts += put(lit(pea, 0.75), at, yaw=turn)
    for i, (x, y, w) in enumerate(((6.6, -2.4, 2.4), (8.4, -1.2, 1.8), (-7.0, -2.2, 2.2), (-8.6, -0.6, 1.7), (7.4, 2.6, 2.2), (-7.4, 2.6, 2.2))):  # wedged with stones
        parts.append(stone((x, y, w * 0.42), (w, w * 0.9, w * 1.05), tint(P["stone"], random.Random(i), 0.18), (0, 0, i * 37), seed=i))
    for x, y, q in ((4.6, -8.3, 1.5), (6.0, -7.7, 1.05)):  # two peas rolled out
        pea = k.blob((x, y, q * 0.44), (q, q, q), P["mint"], detail=2)
        parts.append(paint(pea, lambda c, n: mix(rgb(96, 196, 130), rgb(226, 252, 180), min(max(n.z * 0.5 + 0.5, 0), 1))))
    # stalk with calyx and a lantern, tendril at the other end
    root = husk(-0.985, 90, 1)
    parts.append(k.tube([(root.x + 1.2, 0, root.z, 0.95), (root.x - 0.9, 0, root.z + 1.2, 0.72), (root.x - 1.9, -0.2, root.z + 4.2, 0.55), (root.x - 0.9, -0.5, root.z + 6.6, 0.46), (root.x + 1.2, -0.9, root.z + 6.9, 0.4), (root.x + 2.1, -1.1, root.z + 5.7, 0.34)], P["teal"], sides=9, steps=4))
    for i in range(5):
        a = i / 5 * TAU + 0.3
        parts.append(blade((root.x - 0.3, math.sin(a) * 0.4, root.z + 0.6 + math.cos(a) * 0.4), (root.x + 3.6, math.sin(a) * 3.2, root.z + 0.7 + math.cos(a) * 2.9), 2.0, P["deep"], bow=0.25))
    lamp = (root.x + 2.1, -1.1, root.z + 3.9)
    parts += put([lit(k.blob((0, 0, 0), (1.7, 1.7, 1.9), P["glow"], detail=2)), lathe([(1.0, 0.45), (0.95, 0.7), (0.3, 1.3), (0.12, 1.9), (0, 1.9)], P["raspberry"], 10), lathe([(0, -1.15), (0.5, -1.1), (0.55, -0.75), (0, -0.7)], P["raspberry"], 10)], lamp)
    end = husk(0.97, 60, 1)
    spiral = [(end.x - 0.6 + 0.1 * i, -0.2, end.z + 0.2 * i, 0.3 - 0.012 * i) for i in range(4)]
    for i in range(13):
        a = -math.pi / 2 + i * 0.75
        r = 1.5 - i * 0.095
        spiral.append((end.x + 1.0 + math.cos(a) * r, -0.2 - i * 0.05, end.z + 2.6 + math.sin(a) * r, 0.24 - i * 0.009))
    parts.append(k.tube(spiral, P["forest"], sides=6, steps=2))
    # crooked stove pipe
    parts.append(k.tube([(5.0, 1.8, 11.0, 0.72), (5.0, 1.8, 13.2, 0.7), (5.5, 1.8, 14.6, 0.68), (5.4, 1.8, 15.6, 0.66)], P["iron"], sides=10, steps=2))
    parts += put(lathe([(0.72, 0), (0.95, 0.05), (0.95, 0.35), (0.72, 0.4)], P["stone_dark"], 10), (5.0, 1.8, 13.0))
    parts += put(lathe([(0.1, 0), (1.5, 0.1), (1.35, 0.35), (0, 1.25)], P["iron"], 10), (5.4, 1.8, 16.1), roll=8)
    for i, (x, y, s) in enumerate(((6.4, -5.2, 2.3), (7.8, -4.3, 1.7), (-6.6, -4.8, 2.0))):
        parts += tuft((x, y, -0.1), s, P["grass"], seed=i + 5)
    for x, y, s in ((-7.6, -4.6, 1.1), (-8.9, -3.7, 0.8), (-8.0, -3.2, 1.3)):
        parts += [k.tube([(x, y, -0.1, 0.09), (x, y - 0.1, s * 1.5, 0.07)], P["forest"], sides=4, steps=1)] + flower((x, y - 0.1, s * 1.5), s, P["pink"])
    return done(parts, "PodHouse", reach=4.0)


def teapot_house():
    """Somebody left a teapot on its saucer and moved in: the lid is the roof, the spout is the chimney."""
    pot = lathe([(0, 0.4), (6.6, 0.4), (7.3, 0.9), (8.5, 3.4), (8.9, 6.2), (8.2, 9.4), (6.6, 11.8), (5.6, 12.6), (0, 12.8)], P["lilac"], 48, 2)
    spout = k.tube([(5.5, 0, 3.4, 2.7), (9.6, 0, 4.4, 2.1), (11.4, 0, 7.6, 1.5), (12.6, 0, 11.4, 1.15), (14.4, 0, 13.6, 1.2)], P["lilac"], sides=18, steps=5)
    grip = k.tube([(-6.6, 0, 10.4, 0.95), (-10.4, 0, 11.7, 0.85), (-13.0, 0, 10.2, 0.8), (-13.2, 0, 7.0, 0.8), (-11.2, 0, 4.4, 0.85), (-7.6, 0, 3.4, 1.0)], P["lilac"], sides=12, steps=5)
    body = k.fuse([pot, spout, grip], voxel=0.3, triangles=2200, smooth=6, name="Pot")
    paint(body, lambda c, n: mix(mix(P["lilac"], P["violet"], 0.35), mix(P["lilac"], P["pearl"], 0.55), min(max((c.z - 1) / 9.5, 0), 1)))
    parts = [body]
    # spout lip with a dark mouth
    lip = [lathe([(1.0, -0.6), (1.45, -0.1), (1.6, 0.3), (1.5, 0.6), (1.1, 0.62), (0.95, 0.2)], P["cream"], 14), lathe([(0.98, 0.25), (0, 0.25)], P["ink"], 14)]
    parts += put(put(lip, roll=38), (14.75, 0, 14.0))
    # belt
    parts.append(lathe([(8.0, 9.35), (8.42, 9.45), (8.36, 10.0), (7.7, 10.15)], P["cream"], 40))
    # lid
    eaves = lambda c: Vector((c.x + max(c.z - 12, 0) ** 1.6 * 0.035, c.y, c.z - 0.5 * math.sin(math.atan2(c.y, c.x) * 3 + 0.4) * min(math.hypot(c.x, c.y) / 8.6, 1) ** 3))
    slope = [(8.9, 11.2), (8.0, 12.6), (6.0, 14.6), (3.6, 16.5), (1.5, 17.9), (0.9, 18.5)]
    roof = lathe([(6.0, 11.4), (8.8, 11.0)] + slope + [(0, 18.5)], P["violet"], 28)
    tiles = shingles(slope, 2.12, 7, [P["violet"], mix(P["violet"], P["lilac"], 0.35), P["berry"], mix(P["berry"], P["pink"], 0.55)], thick=0.3, seed=4)
    knob = [lathe([(1.0, 18.2), (1.55, 18.45), (1.5, 18.9), (0.8, 19.1), (0.75, 19.5)], P["cream"], 14), k.blob((0, 0, 20.5), (2.7, 2.7, 2.5), P["coral"], detail=2)]
    parts += warp([roof, tiles] + knob, eaves)
    # saucer
    dish = lathe([(0, -0.2), (11.2, -0.2), (12.2, 0.55), (12.5, 1.05), (12.2, 1.2), (11.6, 0.95), (10.4, 0.5), (0, 0.5)], P["cream"], 44)
    paint(dish, lambda c, n: P["cream"] if math.hypot(c.x, c.y) < 11.4 else P["pink"])
    parts += put(dish, (0.4, -0.8, 0))
    # door and windows
    parts += put(door(5.2, 7.6, P["coral"], seed=11), (0, -8.9, 0.5))
    parts += put(wood_arch(5.2, 7.6, 1.0, -1.1, 2.8, P["cream"]), (0, -8.9, 0.5))
    parts += steps(5.6, 2, P["stone"], -11.6, rise=0.6, run=1.7, seed=2)
    for yaw, z, r in ((44, 6.3, 1.6), (-46, 6.3, 1.35), (172, 6.6, 1.6)):
        a = math.radians(yaw - 90)
        parts += put(window(r, P["cream"], sill=P["coral"], seed=yaw % 5, glass=P["glow"]), (math.cos(a) * 8.85, math.sin(a) * 8.85, z), yaw=yaw)
    # painted blossoms on the side, one group
    for i, (yaw, z, s) in enumerate(((68, 3.4, 1.25), (74, 7.7, 0.8), (-72, 3.0, 0.95))):
        a = math.radians(yaw - 90)
        for q in range(5):
            b = q / 5 * TAU
            way = Vector((-math.cos(a), -math.sin(a), 0))
            side = Vector((-math.sin(a), math.cos(a), 0))
            start = -way * 20 + side * math.cos(b) * s * 0.62 + Vector((0, 0, z + math.sin(b) * s * 0.62))
            parts.append(decal(body, start, way, s * 0.42, 0.13, P["pink"] if i % 2 == 0 else P["cream"], sides=7, seed=q))
        parts.append(decal(body, -way * 20 + Vector((0, 0, z)), way, s * 0.34, 0.2, P["cream"] if i % 2 == 0 else P["coral"], sides=7))
    return done(parts, "TeapotHouse", reach=4.5)


# ---------------------------------------------------------------- kiosk and landmarks

def star(radius, depth, color, inner=0.52, bevel=0.14, puff=0.3):
    pts = []
    for i in range(10):
        a = math.pi / 2 + i / 10 * TAU
        r = radius * (1 if i % 2 == 0 else inner)
        pts.append((math.cos(a) * r, math.sin(a) * r))
    return [plate(pts, depth / 2, color, bevel, puff=puff), put(plate(pts, depth / 2, color, bevel, puff=puff), yaw=180)]


def kiosk():
    """Market booth under one big candy cloth, star on top. Golden trim, because this is where players sell."""
    rng = random.Random(3)
    parts = [lying(rounded(18, 13, 20, 5, 0.02, 1), -0.3, 0.75, P["stone"], 0.16)]
    w, d = 7.0, 4.4
    for i in range(9):  # floor boards
        parts.append(box((-6.4 + i * 1.6, 0, 0.5), (1.55, 9.6, 0.25), tint(P["wood_light"], rng, 0.1), bevel=0.05))
    for x, y, h in ((-w, -d, 11.1), (w, -d, 11.1), (-w, d, 10.9), (w, d, 10.9)):
        parts.append(box((x, y, h / 2 + 0.3), (1.15, 1.15, h), P["wood"], taper=0.84, bevel=0.18, crook=0.09, seed=int(x + y)))
        parts.append(box((x, y, 0.85), (1.6, 1.6, 0.9), P["stone_dark"], bevel=0.2, seed=2))
    for i in range(8):  # back wall boards, uneven tops
        parts.append(box((-6.1 + i * 1.74, d, 5.4), (1.7, 0.4, 10.0 + rng.uniform(-0.3, 0.3)), tint(P["deep"], rng, 0.12), bevel=0.08, seed=i))
        lit(parts[-1], 0.4)
    parts.append(box((0, d + 0.1, 5.2), (14.0, 0.15, 9.6), P["teal"], bevel=0, crook=0))
    parts.append(box((0, -d, 10.9), (14.2, 0.5, 0.6), P["wood"], bevel=0.1))
    for side in (-1, 1):  # side walls up to the hip
        for i in range(5):
            parts.append(box((side * w, -3.0 + i * 1.5, 2.4), (0.4, 1.46, 3.9 + rng.uniform(-0.15, 0.15)), tint(P["deep"], rng, 0.12), bevel=0.08, seed=i))
        parts.append(box((side * w, 0, 4.45), (0.7, 8.0, 0.45), P["wood"], bevel=0.1))
    # counter
    for i in range(8):
        parts.append(box((-5.7 + i * 1.63, -d - 0.5, 2.2), (1.58, 0.45, 3.5), tint(P["coral"] if i % 2 else P["cream"], rng, 0.05), bevel=0.09, seed=i))
        lit(parts[-1], 0.6)
    parts.append(box((0, -d - 0.6, 4.1), (15.6, 2.7, 0.55), P["wood_light"], bevel=0.14, crook=0.03))
    parts.append(box((0, -d - 2.0, 4.08), (15.8, 0.3, 0.42), P["gold"], bevel=0.1, crook=0.03))
    parts.append(box((0, -d - 0.85, 0.95), (13.4, 0.35, 0.5), P["gold"], bevel=0.1))
    # cloth
    cloth = awning(17.4, 9, [(5.6, 10.6), (3.0, 13.6), (-0.4, 14.4), (-4.4, 12.4), (-7.6, 9.9)], [P["coral"], P["cream"]], drop=1.9, flare=1.08, dip=0.5, seed=2)
    parts += cloth
    # blank sign, hung a little crooked
    board = [lit(plate(rounded(9.6, 3.0, 16, 3.2, 0.012, 4), 0.55, P["cream"], 0.14), 0.9), rail([(p, (Vector(p).normalized().x, Vector(p).normalized().y)) for p in rounded(9.4, 2.8, 16, 3.2, 0.0, 4)][::-1], frame_profile(0.42, -0.8, 0.1, 0.12), P["gold"], closed=True)]
    parts += put(board, (0, -6.0, 13.6), pitch=-8, roll=-2.5)
    parts += [beam((x, -5.7, 13.8), (x * 0.9, -2.2, 13.6), 0.4, P["wood"]) for x in (-3.2, 3.2)]
    parts += [beam((x, -5.75, 14.4), (x, -5.5, 11.6), 0.45, P["wood"]) for x in (-3.4, 3.4)]
    lit(cloth, 0.3)
    parts += put(star(1.75, 0.9, P["gold"]), (0, -1.2, 16.0), roll=9)
    parts.append(beam((0, -0.9, 13.8), (0, -1.1, 15.0), 0.4, P["wood"]))
    # goods, one group on the left; the right half of the counter stays free
    def jar(x, y, z, s, fill):
        glass = lathe([(0.55 * s, 0), (0.75 * s, 0.15 * s), (0.75 * s, 1.0 * s), (0.5 * s, 1.25 * s)], fill, 12)
        return put([lit(glass, 0.4), lathe([(0.62 * s, 1.2 * s), (0.62 * s, 1.5 * s), (0.2 * s, 1.6 * s), (0.2 * s, 1.8 * s), (0, 1.8 * s)], P["wood"], 12)], (x, y, z))
    parts += jar(-6.0, -4.9, 4.37, 1.25, P["pink"]) + jar(-4.4, -4.6, 4.37, 0.95, P["water"]) + jar(-5.2, -5.9, 4.37, 0.75, P["mint"])
    parts.append(box((0, 3.6, 7.0), (12.6, 1.5, 0.35), P["wood"], bevel=0.08))
    for x, s, c in ((-4.6, 1.2, "water"), (-2.7, 0.9, "coral"), (0.6, 1.3, "lilac"), (2.4, 0.85, "mint"), (4.6, 1.1, "pink")):
        parts += jar(x, 3.4, 7.17, s, P[c])
    parts += put(lathe([(0.9, 0), (1.05, 0.9), (0.85, 0.9), (0.8, 0.6), (0, 0.6)], P["wood_dark"], 12), (8.9, -6.0, 0.0))
    parts += tuft((8.9, -6.0, 0.6), 1.6, P["leaf"], 6, 3) + flower((8.6, -6.3, 1.9), 0.9, P["pink"]) + flower((9.4, -6.1, 1.6), 0.75, P["blush"])
    return done(parts, "Kiosk", reach=3.5, shade=0.65)


def lighthouse():
    """Hollow tower on rocks (inside radius 5, floor to balcony), a ribbon winds up, a twisted sea shell is the roof."""
    rng = random.Random(8)
    deck = 39.5
    outer = [(10.0, -0.5), (9.7, 2), (8.6, 8), (7.7, 17), (7.1, 28), (6.8, deck - 1)]
    line = [(p[0], p[2]) for p in k.curve([(r, 0, z) for r, z in outer], 3)]
    tower = lathe(line + [(5.0, deck - 1), (5.0, 24), (5.0, 9), (5.0, -0.5), (10.0, -0.5)], P["pearl"], 36)
    hole = plate([p for p, _ in arch_path(5.6, 8.6)] , 12, P["ink"], 0.0)
    carve(tower, put(hole, (0, 0, 0.4))[0])
    paint(tower, lambda c, n: mix(P["lilac"], P["cream"], 0.25) if math.hypot(c.x, c.y) < 5.2 else mix(P["lilac"], P["pearl"], min(max(c.z / 15, 0.35), 1)))

    def radius(z):
        return next((a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(line, line[1:]) if a[1] <= z <= b[1]), 6.8)

    parts = [tower]
    verts, faces = [], []
    n = 84
    for i in range(n + 1):  # the ribbon
        t = i / n
        a = math.radians(-60) + t * TAU * 1.75
        z = 12.0 + t * (deck - 18)
        w = 2.5 * (1 - 0.25 * t) * min(1, t * 14 + 0.15, (1 - t) * 14 + 0.15)
        for dz, o in ((-w, 0.02), (-w + 0.12, 0.3), (w - 0.12, 0.3), (w, 0.02)):
            r = radius(z + dz) + o
            verts.append((math.cos(a) * r, math.sin(a) * r, z + dz))
    for i in range(n):
        faces += [(i * 4 + q, i * 4 + 4 + q, i * 4 + 5 + q, i * 4 + 1 + q) for q in range(3)]
    ribbon = make(verts, faces, P["coral"], outward=lambda c, q: q.x * c.x + q.y * c.y > 0)
    parts.append(paint(ribbon, lambda c, q: mix(P["raspberry"], P["coral"], min(max(c.z / 36, 0), 1))))
    parts += put(stone_arch(5.6, 8.6, 1.5, 2.8, P["stone"], 11, seed=8), (0, -9.4, 0.4))
    parts.append(lathe([(5.3, 0.42), (0, 0.42)], mix(P["stone"], P["cream"], 0.4), 18))
    leaf = put(door(5.4, 8.4, P["teal"], seed=3, back=P["teal"]), (2.7, 0, 0))
    parts += put(leaf, (-2.8, -10.2, 0.4), yaw=-112)
    parts += steps(7.4, 2, P["stone"], -10.4, rise=0.42, seed=3)
    for yaw, z, r in ((16, 15.0, 1.6), (-30, 29.0, 1.45), (112, 24.0, 1.5), (-120, 21.5, 1.5)):
        a = math.radians(yaw - 90)
        q = radius(z) - 0.1
        parts += put(window(r, P["wood_dark"], sides=12, seed=yaw % 7), (math.cos(a) * q, math.sin(a) * q, z), yaw=yaw, pitch=-3)
        cap = [((r * 1.75) * math.cos(b), r * 1.62 * math.sin(b)) for b in [math.radians(20 + 14 * s) for s in range(11)]]
        cap += [((r * 1.36) * math.cos(b), r * 1.3 * math.sin(b)) for b in [math.radians(160 - 20 * s) for s in range(8)]]
        parts += put(plate(cap, 1.9, P["stone"], 0.1, y=0.6), (math.cos(a) * q, math.sin(a) * q, z), yaw=yaw)
    # balcony on curved brackets, a hole for the bubble in the middle
    parts.append(lathe([(6.7, deck - 1.6), (9.6, deck - 0.9), (10.6, deck - 0.7), (10.7, deck - 0.1), (10.3, deck + 0.05), (5.0, deck + 0.05), (5.0, deck - 1.2)], P["cream"], 36))
    for i in range(10):
        a = i / 10 * 360
        arm = plate([(6.4, deck - 4.6), (7.0, deck - 4.4), (8.2, deck - 2.6), (10.0, deck - 1.5), (10.0, deck - 0.7), (6.4, deck - 0.9)], 0.9, P["wood"], 0.12, y=0.45)
        parts += put(arm, yaw=a + 18)
    for i in range(14):
        a = math.radians(i / 14 * 360 + 6)
        parts.append(box((math.cos(a) * 9.9, math.sin(a) * 9.9, deck + 1.5), (0.8, 0.8, 3.0), tint(P["coral"], rng, 0.1), turn=(0, 0, math.degrees(a)), taper=0.75, bevel=0.12, seed=i))
    parts.append(lathe([(9.5, deck + 2.9), (10.3, deck + 2.9), (10.42, deck + 3.2), (10.2, deck + 3.45), (9.6, deck + 3.45), (9.42, deck + 3.2), (9.5, deck + 2.9)], P["raspberry"], 26))
    # lamp room
    for i in range(6):
        a = math.radians(i * 60 + 30)
        parts.append(beam((math.cos(a) * 5.7, math.sin(a) * 5.7, deck - 0.1), (math.cos(a) * 5.4, math.sin(a) * 5.4, deck + 8.4), 0.85, P["wood"], bevel=0.12))
    parts.append(lathe([(5.0, deck + 7.6), (6.3, deck + 7.5), (6.5, deck + 8.0), (6.2, deck + 8.4), (4.6, deck + 8.4), (5.0, deck + 7.6)], P["cream"], 28))
    parts.append(lit(paint(k.blob((0, 0, deck + 6.6), (4.6, 4.6, 5.0), P["glow"], detail=2), lambda c, q: mix(P["glow"], (1, 1, 0.94), min(max(q.z * 0.5 + 0.5, 0), 1))), 0.95))
    parts.append(lathe([(0, deck + 8.2), (0.9, deck + 8.4), (0.7, deck + 9.6), (0, deck + 9.8)], P["wood_dark"], 8))
    # the shell
    base = deck + 8.0

    high, turns = 12.0, 3.4

    def swirl(a, t, r, z):  # whorls like a whelk: every turn bulges and overhangs the one below
        h = (z - base) / high
        q = (h * turns + a / TAU) % 1.0
        bulge = math.sin(min(q / 0.82, 1) * math.pi) ** 0.6 if q < 0.82 else 0
        return max(r * (0.86 + 0.26 * bulge), 0.02 if t < 1 else 0), z

    rings = 26
    outline = [(8.0 * (1 - (i / rings)) ** 0.85 + 0.25 * (i < rings), base + high * i / rings) for i in range(rings + 1)]
    shell = lathe([(5.0, base + 0.6)] + outline, P["coral"], 28, wave=lambda a, t, r, z: swirl(a, t, r, z) if t > 0 else (r, z))

    def bands(c, q):
        h = (c.z - base) / high
        q = (h * turns + (math.atan2(c.y, c.x) % TAU) / TAU) % 1.0
        light = mix(P["coral"], P["blush"], min(max(h * 1.1, 0), 1))
        return mix(mix(P["raspberry"], light, 0.25), light, min(max(math.sin(min(q / 0.82, 1) * math.pi), 0) * 1.6, 1))

    paint(shell, bands)
    parts += warp(shell, lambda c: Vector((c.x + max(c.z - base - 3, 0) ** 2 * 0.03, c.y, c.z)))
    # rocks, heavier on the left
    for i, (deg, s, h) in enumerate(((205, 5.6, 5.4), (228, 4.0, 3.0), (182, 4.4, 3.6), (330, 3.6, 3.2), (350, 4.6, 4.4), (12, 3.2, 2.4), (90, 5.0, 4.2), (115, 3.8, 2.8), (62, 3.4, 2.4), (150, 3.6, 3.0))):
        a = math.radians(deg)
        parts.append(stone((math.cos(a) * 10.4, math.sin(a) * 10.4, h * 0.36), (s, s * 0.85, h), tint(P["stone_dark"], rng, 0.18), turn=(rng.uniform(-9, 9), rng.uniform(-12, 12), deg + rng.uniform(-20, 20)), seed=i))
    return done(parts, "Lighthouse", reach=4, ground=0.1)


def clock_face(radius):
    face = lit(plate([p for p, _ in circle_path(radius, 32)], 0.3, P["cream"], 0.05, puff=0.12), 0.92)
    out = [face]
    for i in range(12):
        a = i * 30
        big = i % 3 == 0
        r = radius * (0.8 if big else 0.84)
        out.append(put(box((0, -0.42, r), (0.55 if big else 0.32, 0.25, 1.25 if big else 0.7), P["ink"], bevel=0.05 if big else 0, crook=0.02), roll=a))
    return out


def town_clock(hand=True):
    """A giant alarm clock with two bells sits on a twisted wooden post; the village runs by it."""
    parts = []
    parts.append(lying(rounded(12.5, 12.5, 14, 2.4, 0.03, 2), -0.4, 1.2, P["stone"], 0.2))
    parts.append(lying(rounded(9.2, 9.2, 12, 2.4, 0.03, 3), 0.7, 1.0, mix(P["stone"], P["pearl"], 0.35), 0.2))
    post = box((0, 0, 6.6), (4.3, 4.3, 10.4), P["wood"], taper=0.66, bevel=0.55, crook=0.02, cuts=9)
    twist = lambda c: Vector((c.x * math.cos((c.z - 1.6) * 0.09) - c.y * math.sin((c.z - 1.6) * 0.09), c.x * math.sin((c.z - 1.6) * 0.09) + c.y * math.cos((c.z - 1.6) * 0.09), c.z))
    parts += warp(post, twist)
    parts.append(box((0, 0, 2.3), (5.2, 5.2, 1.3), P["wood_dark"], bevel=0.3, crook=0.02))
    parts.append(box((0, 0, 11.6), (4.6, 4.2, 0.9), P["wood_dark"], bevel=0.22, crook=0.03))
    parts.append(box((0, 0, 6.9), (4.05, 4.05, 0.8), P["iron"], (0, 0, 27), bevel=0.15, crook=0.02))
    kerb = random.Random(4)
    for i in range(13):  # single kerb stones, one is missing
        if i != 8:
            a = i / 13 * 360
            parts.append(stone((math.cos(math.radians(a)) * 6.1, math.sin(math.radians(a)) * 6.1, 0.55), (1.5, 2.6 * kerb.uniform(0.9, 1.02), 1.5 * kerb.uniform(0.85, 1.1)), tint(mix(P["stone"], P["stone_dark"], 0.35), kerb, 0.16), (0, 0, a), i))
    for s in (-1, 1):  # braces that curl
        parts.append(k.tube([(s * 1.4, 0, 7.4, 0.5), (s * 3.4, 0, 8.4, 0.5), (s * 4.9, 0, 10.4, 0.5), (s * 5.0, 0, 12.6, 0.5), (s * 4.2, 0, 13.4, 0.45)], P["wood"], sides=7, steps=3))
    z, r = 18.4, 5.7
    drum = lathe([(0, -2.0), (r * 0.9, -2.0), (r + 0.5, -1.5), (r + 0.75, 0), (r + 0.5, 1.5), (r * 0.9, 2.0), (0, 2.0)], P["coral"], 40)
    paint(drum, lambda c, n: mix(P["coral"], P["raspberry"], 0.35))
    head = put(drum, pitch=90)
    for yaw in (0, 180):
        head += put([rail(circle_path(r - 0.35, 36), frame_profile(1.0, -2.75, -1.1, 0.28), P["coral"], closed=True)] + put(clock_face(r - 0.3), (0, -1.95, 0)), yaw=yaw)
        head += put([beam((0, 0, -0.5), (0, 0, 2.7), 0.75, P["ink"], depth=0.3, bevel=0.08, taper=0.5)], (0, -2.52 if yaw == 0 else 2.52, 0), roll=-55)
        head += put(lathe([(0.75, 0), (0.7, 0.45), (0.3, 0.6), (0, 0.6)], P["raspberry"], 10), (0, -2.35 if yaw == 0 else 2.35, 0), pitch=90 if yaw == 0 else -90)
    for s in (-1, 1):
        bell = [lathe([(2.35, 0), (2.5, 0.15), (2.45, 0.5), (2.1, 1.35), (1.2, 2.15), (0, 2.4)], P["lilac"], 20), lathe([(2.3, 0.02), (0, 0.4)], P["violet"], 20, out=False), k.blob((0, 0, 2.55), (0.85, 0.85, 0.85), P["cream"], detail=2), lathe([(0.35, -1.3), (0.3, 0.5)], P["wood_dark"], 8)]
        head += put(put(bell, (0, 0, r + 1.3)), roll=s * 33)
        head += put(k.tube([(0, 0, -r - 0.2, 0.75), (0, 0, -r - 1.3, 0.6), (0, 0, -r - 1.9, 0.85)], P["wood_dark"], sides=8, steps=2), roll=s * 28)
    head += put([beam((0, 0, r + 0.4), (0, 0, r + 2.6), 0.45, P["wood_dark"]), box((0, 0, r + 2.8), (1.5, 0.9, 0.9), P["cream"], bevel=0.22)], roll=6)
    parts += put(head, (0, 0, z), roll=-4)
    # flowers around one foot of the post
    for i, (x, y, s, c) in enumerate(((3.4, -2.6, 1.3, "pink"), (2.2, -3.4, 1.0, "blush"), (4.0, -1.2, 0.95, "lilac"), (-3.3, 2.4, 1.2, "pink"))):
        parts += [k.tube([(x, y, 1.5, 0.1), (x + 0.1, y - 0.1, 1.7 + s * 1.3, 0.08)], P["forest"], sides=4, steps=1)] + flower((x + 0.1, y - 0.1, 1.7 + s * 1.3), s, P[c])
        parts += tuft((x, y, 1.6), s * 1.2, P["leaf"], 4, i)
    return done(parts, "TownClock", reach=4)


def clock_hand():
    """Minute hand on its own, origin in the middle of the clock face, points up."""
    return done([plate([(-0.32, -1.3), (0.32, -1.3), (0.22, 0), (0.42, 2.6), (0, 4.3), (-0.42, 2.6), (-0.22, 0)], 0.3, P["ink"], 0.08)], "ClockHand", ground=0)


HUB = (0, -11.5, 25.6)  # where the centre of the wheel goes


def windmill():
    """A round mill in a long night cap that has slipped to the side. The wheel is its own model (pinwheel_wheel)."""
    rng = random.Random(12)
    outer = [(8.8, -0.4), (8.7, 1.5), (7.9, 7), (6.9, 15), (6.2, 23), (6.0, 30)]
    tower = lathe(outer, P["cream"], 40, 3)
    paint(tower, lambda c, n: mix(P["blush"], P["cream"], min(max((c.z - 6) / 10, 0), 1)))
    line = [(p[0], p[2]) for p in k.curve([(r, 0, z) for r, z in outer], 4)]
    radius = lambda z: next((a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(line, line[1:]) if a[1] <= z <= b[1]), 6.0)
    parts = [tower]
    for layer in range(5):  # stone foot, breaking up towards the top
        z = 0.7 + layer * 1.25
        count = 17 - layer
        for i in range(count):
            a = (i + (layer % 2) * 0.5) / count * 360
            if abs((a + 90 + 180) % 360 - 180) < 28 or (layer == 3 and rng.random() < 0.45) or (layer == 4 and rng.random() < 0.72):
                continue
            q, b = radius(z) + 0.12, math.radians(a)
            parts.append(box((math.cos(b) * q, math.sin(b) * q, z), (1.1, TAU * q / count * rng.uniform(0.86, 0.96), 1.2), tint(P["stone"] if layer % 2 else mix(P["stone"], P["stone_dark"], 0.4), rng, 0.16), (0, -5, a), bevel=0.2, crook=0.06, seed=i + layer * 20, drop=(-math.cos(b), -math.sin(b), 0)))
    for z, w in ((13.2, 0.9), (22.2, 0.8)):  # hoops and braces of timber
        q = radius(z)
        parts.append(lathe([(q - 0.1, z - w / 2), (q + 0.4, z - w / 2 + 0.1), (q + 0.38, z + w / 2 - 0.1), (q - 0.2, z + w / 2)], P["wood"], 32))
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        lean = 0.16 if i % 2 else -0.16
        pts = [(math.cos(a + lean * t) * (radius(z) + 0.12), math.sin(a + lean * t) * (radius(z) + 0.12), z) for t, z in ((-1, 13.4), (1, 22.0))]
        parts.append(beam(pts[0], pts[1], 0.75, tint(P["wood"], rng, 0.08), depth=0.75, bevel=0.12))
    parts += put(door(5.2, 7.7, P["teal"], seed=9), (0, -9.3, 0.7))
    parts += put(wood_arch(5.2, 7.7, 1.1, -1.2, 2.8, P["wood"]), (0, -9.3, 0.7))
    parts += steps(6.8, 2, P["stone"], -10.0, rise=0.36, seed=6)
    for yaw, z, r in ((40, 17.4, 1.5), (-42, 10.0, 1.25), (-90, 17.6, 1.4), (90, 9.6, 1.4), (180, 17.0, 1.5)):
        a = math.radians(yaw - 90)
        q = radius(z) - 0.05
        parts += put(window(r, P["wood_dark"], sill=P["wood"], sides=14, seed=yaw % 7), (math.cos(a) * q, math.sin(a) * q, z), yaw=yaw, pitch=-4)
    # night cap of shingles
    slope = [(8.3, 28.4), (7.6, 30.0), (6.2, 32.6), (4.6, 35.6), (3.1, 38.8), (1.8, 42.0), (0.9, 44.6)]
    under = lathe([(5.4, 29.2), (8.2, 28.2)] + slope + [(0, 45.0)], P["raspberry"], 24, 1)
    tiles = shingles(slope, 2.45, 10, [P["raspberry"], mix(P["raspberry"], P["berry"], 0.6), P["berry"], mix(P["berry"], P["pink"], 0.6), P["pink"]], thick=0.32, seed=7)
    tip = k.blob((0, 0, 45.4), (3.0, 3.0, 3.0), P["cream"], lumps=0.12, scale=2, detail=2)

    def slip(c):  # the axis bends along an arc to the right
        z0, bend = 30.5, 0.135
        s = c.z - z0
        wave = 0.4 * math.sin(math.atan2(c.y, c.x) * 3) * min(math.hypot(c.x, c.y) / 8, 1) ** 3
        if s <= 0:
            return Vector((c.x, c.y, c.z + wave))
        a = bend * s * min(s / 9, 1)
        a = min(a, 1.9)
        steps_ = 24
        x = z = 0.0
        for i in range(steps_):
            q = s * (i + 0.5) / steps_
            b = min(bend * q * min(q / 9, 1), 1.9)
            x += math.sin(b) * s / steps_
            z += math.cos(b) * s / steps_
        return Vector((x + c.x * math.cos(a), c.y, z0 + z - c.x * math.sin(a) + wave))

    parts += warp([under, tiles, tip], slip)
    # housing of the axle
    parts.append(box((0, -7.2, HUB[2]), (3.4, 4.6, 3.4), P["wood"], bevel=0.3, crook=0.04))
    parts += put(plate([(-2.5, 0), (2.5, 0), (2.1, 0.5), (0, 2.1), (-2.1, 0.5)], 5.6, P["wood_dark"], 0.16, y=2.8), (0, -7.2, HUB[2] + 1.6))
    parts += put(lathe([(0.75, 0), (0.7, 2.4), (0, 2.4)], P["iron"], 12), (0, -9.4, HUB[2]), pitch=90)
    for x, y, s, lean in ((7.6, -6.2, 2.6, 9), (8.9, -4.9, 1.8, -6)):
        parts += little_mushroom((x, y, 0), s, P["lilac"], lean=lean)
    for i, (x, y, s) in enumerate(((-7.4, -6.6, 2.6), (-8.6, -5.2, 1.9), (6.4, -7.6, 1.8))):
        parts += tuft((x, y, -0.1), s, P["grass"], seed=i + 11)
    return done(parts, "Windmill", reach=5, ground=0.1)


def pinwheel_wheel(radius=13.0):
    """Folded paper pinwheel, six sails; centre at the origin, turns around Y, front -Y."""
    parts = []
    colors = [(P["pink"], P["raspberry"]), (P["cream"], P["blush"]), (P["lilac"], P["violet"])]
    for s in range(6):
        light, dark = colors[s % 3]
        rows = []
        for i in range(8):
            t = i / 7
            row = []
            for j in range(7):
                u = j / 6
                r = 1.0 + (radius - 1.0) * t * (1 - 0.95 * abs(u - 0.42) ** 2.3)
                a = math.radians(-1 + 60 * u * (0.55 + 0.45 * t))
                y = 0.5 - 4.2 * t ** 0.9 * u ** 1.7 + (1.7 * t * max(u - 0.72, 0) / 0.28 if u > 0.72 else 0)
                row.append((math.cos(a) * r, y, math.sin(a) * r))
            rows.append(row)
        sail = [sheet(rows, 0.24, light, lambda t, u: mix(mix(dark, light, min(t * 1.5, 1)), dark, 0.85 if u > 0.8 else 0))]
        sail.append(beam((0.8, 0.62, 0.1), (radius * 0.8, 0.62, 0.1), 0.6, P["wood"], bevel=0.1, taper=0.6))
        parts += put(sail, roll=s * 60)
    for s in range(6):  # a small blossom in the middle
        petal = plate([(0.4, -0.5), (2.2, -1.25), (3.9, -1.0), (4.6, 0), (3.9, 1.0), (2.2, 1.25), (0.4, 0.5)], 0.35, P["cream"] if s % 3 != 1 else P["coral"], 0.12, puff=0.1)
        parts += put(put(petal, (0, 0, 0)), (0, -0.9, 0), roll=s * 60 + 25)
    parts += put([lathe([(0, -1.1), (1.9, -1.1), (2.1, -0.6), (1.9, 0.0), (1.2, 0.2)], P["wood"], 18), lathe([(1.5, 0.0), (1.75, 0.5), (1.5, 1.6), (0.8, 2.1), (0, 2.25)], P["raspberry"], 18)], pitch=90)
    return done(parts, "PinwheelWheel", ground=0, reach=4)


# ---------------------------------------------------------------- street furniture

def stones_around(radius, count, size, color, seed=0, z=0.15):
    rng = random.Random(seed)
    out = []
    for i in range(count):
        a = i / count * 360 + rng.uniform(-14, 14)
        s = size * rng.uniform(0.75, 1.25)
        out.append(stone((math.cos(math.radians(a)) * radius, math.sin(math.radians(a)) * radius, z * s), (s, s * 0.9, s * 0.8), tint(color, rng, 0.16), (rng.uniform(-10, 10), 0, a), seed + i))
    return out


def street_lamp():
    """A giant bellflower bows over the path and glows."""
    parts = [k.tube([(0, 0, -0.3, 0.62), (0.1, 0, 1.6, 0.4), (-0.35, 0, 5.0, 0.31), (0.0, 0, 8.6, 0.28), (1.3, 0, 10.6, 0.25), (2.9, 0, 10.5, 0.22), (3.3, 0, 9.6, 0.2)], P["teal"], sides=8, steps=4)]
    parts += stones_around(0.85, 5, 1.05, P["stone"], 3)
    n = 20
    scallop = lambda a, t, r, z: (r * (1 + 0.13 * (1 - t) ** 3 * math.cos(a * 5)), z - 0.32 * (1 - t) ** 3 * math.cos(a * 5))
    bell = lathe([(1.75, -2.5), (1.35, -1.7), (1.2, -0.8), (0.8, -0.1), (0, 0.15)], P["berry"], n, wave=scallop)
    paint(bell, lambda c, q: mix(P["pink"], P["raspberry"], min(max((c.z + 2.6) / 2.4, 0), 1)))
    inside = lathe([(1.7, -2.48), (1.25, -1.65), (0.9, -0.6), (0, -0.4)], P["glow"], n, wave=scallop, out=False)
    lamp = [bell, lit(inside), lit(k.blob((0, 0, -2.2), (1.5, 1.5, 1.9), (1, 0.95, 0.8), detail=2), 1.0)]
    for i in range(5):
        a = i / 5 * TAU
        lamp.append(blade((0, 0, 0.2), (math.cos(a) * 1.25, math.sin(a) * 1.25, -0.55), 0.7, P["forest"], bow=0.35, cells=2))
    parts += put(lamp, (3.35, 0, 9.5), roll=-7)
    parts += [blade((-0.1, 0, 2.4), (-2.4, -0.9, 4.2), 1.3, P["forest"], bow=0.25, cells=4), blade((-0.25, 0, 3.6), (1.6, -0.7, 5.4), 1.0, P["mint"], bow=0.25, cells=4)]
    return done(warp(parts, lambda c: Vector((c.x - 1.0, c.y, c.z))), "StreetLamp", reach=2)


def bench():
    """Park bench: two carved ends that curl, crooked boards."""
    rng = random.Random(2)
    parts = []
    side = [(-1.6, 0), (-1.0, 0), (-0.75, 1.2), (0.75, 1.25), (1.0, 0), (1.65, 0), (1.55, 1.5), (1.85, 3.0), (2.2, 4.3), (1.95, 4.75), (1.5, 4.4), (1.15, 3.1), (0.95, 2.05), (-0.8, 1.95), (-1.0, 2.9), (-0.6, 3.25), (-0.75, 3.6), (-1.35, 3.5), (-1.6, 2.8)]
    for x in (-3.2, 3.2):
        parts += put(plate(side, 0.55, P["wood_dark"], 0.12, y=0.27), (x, 0, 0), yaw=90)
    for i, y in enumerate((-0.95, -0.2, 0.55)):
        parts.append(box((rng.uniform(-0.1, 0.1), y, 2.15 - i * 0.05), (7.9, 0.68, 0.32), tint(P["coral"], rng, 0.12), bevel=0.09, cuts=0, seed=i))
    for i, z in enumerate((3.05, 3.95)):
        parts.append(box((rng.uniform(-0.1, 0.1), 1.12 + i * 0.32, z), (7.9 - i * 0.3, 0.3, 0.72), tint(P["coral"], rng, 0.12), (-18, rng.uniform(-1, 1), 0), bevel=0.09, seed=i + 5))
    parts += little_mushroom((-4.1, 0.9, 0), 1.0, P["lilac"], lean=8, sides=9)
    return done(parts, "Bench", reach=1.2)


def signpost():
    """Three blank boards on a crooked post, a toadstool grows on top."""
    rng = random.Random(4)
    post = box((0, 0, 4.45), (1.0, 1.0, 10.0), P["wood"], taper=0.72, bevel=0.17, crook=0.02, cuts=5)
    parts = warp(post, lambda c: Vector((c.x + 0.28 * math.sin(c.z * 0.55), c.y, c.z)))
    for z, w, turn, tilt, flip, c in ((8.6, 5.6, 8, -4, 1, P["cream"]), (6.5, 4.9, -14, 3, -1, mix(P["wood_light"], P["cream"], 0.4)), (4.6, 4.2, 5, -2, 1, P["blush"])):
        h = 0.78
        shape = [(-w * 0.42, -h), (w * 0.42, -h * 1.05), (w * 0.62, 0.05), (w * 0.4, h * 1.04), (-w * 0.44, h * 0.95), (-w * 0.38, 0.1)]
        shape = [(x * flip, q) for x, q in shape]
        parts += put(plate(shape, 0.42, tint(c, rng, 0.05), 0.12), (flip * 0.9, -0.5, z), yaw=turn, roll=tilt)
        parts.append(k.blob((flip * 0.15, -1.0, z), (0.34, 0.3, 0.34), P["iron"], detail=1))
    parts += little_mushroom((-0.22, 0, 9.2), 2.6, P["raspberry"], lean=7, sides=14)
    parts += stones_around(0.95, 5, 1.15, P["stone"], 9)
    parts += tuft((-1.4, -0.7, 0), 1.7, P["grass"], 4, 4)
    return done(parts, "Signpost", reach=1.8)


def crate():
    rng = random.Random(6)
    frame = mix(P["wood"], P["wood_dark"], 0.35)
    a, parts = 1.6, [box((0, 0, 1.6), (2.7, 2.7, 2.7), P["wood_dark"], bevel=0, crook=0)]
    for s in range(4):
        face = []
        for i in range(4):
            face.append(box((-1.08 + i * 0.72, -1.38, 1.6), (0.68, 0.25, 2.7), tint(mix(P["wood_light"], P["cream"], 0.25), rng, 0.16), bevel=0, crook=0.03, seed=i + s * 9))
            lit(face[-1], 0.8)
        face.append(box((0, -a + 0.05, 0.3), (3.3, 0.32, 0.6), frame, bevel=0.08, seed=s))
        face.append(box((0, -a + 0.05, 2.9), (3.3, 0.32, 0.6), frame, bevel=0.08, seed=s + 5))
        face.append(box((-1.42, -1.42, 1.6), (0.62, 0.62, 2.2), frame, bevel=0.08, seed=s + 9))
        if s % 2 == 0:
            face.append(beam((-1.15, -a + 0.1, 0.65), (1.15, -a + 0.1, 2.55), 0.62, frame, depth=0.36, bevel=0.06))
        parts += put(face, yaw=s * 90)
    for i in range(4):
        parts.append(box((-1.08 + i * 0.72, 0, 2.95), (0.68, 2.8, 0.25), tint(mix(P["wood_light"], P["cream"], 0.25), rng, 0.16), bevel=0.06, seed=i + 40))
    return done(parts, "Crate", reach=0.8)


def staves(profile, color, count, groove=0.07):
    """Turned body that shows its staves."""
    ob = lathe(profile, color, count * 3, wave=lambda a, t, r, z: (r * (1 - (groove if round(a / TAU * count * 3) % 3 == 0 else 0)), z))
    rng = random.Random(count)
    shades = [tint(color, rng, 0.14) for _ in range(count)]
    return paint(ob, lambda c, n: mix(color, P["wood_dark"], 0.6) if round(math.atan2(c.y, c.x) % TAU / TAU * count * 3) % 3 == 0 else shades[int((math.atan2(c.y, c.x) % TAU) / TAU * count) % count])


def barrel():
    parts = [staves([(1.35, 0), (1.62, 0.9), (1.72, 1.9), (1.62, 2.9), (1.35, 3.8), (1.15, 3.8), (1.13, 3.55)], P["wood"], 12)]
    for z, r in ((0.55, 1.52), (3.25, 1.52)):
        parts.append(lathe([(r - 0.06, z - 0.24), (r + 0.12, z - 0.2), (r + 0.12, z + 0.2), (r - 0.06, z + 0.24)], P["iron"], 20))
    for i in range(4):
        parts.append(box((-0.84 + i * 0.56, 0, 3.5), (0.53, 2.25 if i in (1, 2) else 1.5, 0.2), tint(P["wood_light"], random.Random(i), 0.12), bevel=0.05, seed=i))
    parts += put([lathe([(0.24, 0), (0.2, 0.5), (0.3, 0.55), (0.26, 0.75), (0, 0.75)], P["wood_dark"], 8)], (0, -1.65, 1.1), pitch=90)
    return done(parts, "Barrel", reach=1)


def flower_tub():
    parts = [staves([(1.55, 0), (1.95, 1.7), (1.75, 1.7), (1.7, 1.4)], P["wood"], 11)]
    for z, r in ((0.35, 1.62), (1.25, 1.84)):
        parts.append(lathe([(r - 0.05, z - 0.18), (r + 0.1, z - 0.14), (r + 0.1, z + 0.14), (r - 0.05, z + 0.18)], P["iron"], 18))
    parts.append(lathe([(1.75, 1.45), (0.9, 1.75), (0, 1.85)], P["wood_dark"], 12))
    rng = random.Random(3)
    for i, (x, y, h, s, c) in enumerate(((-0.3, 0.2, 2.6, 1.25, "pink"), (0.8, 0.5, 2.0, 1.0, "berry"), (-1.05, -0.35, 1.7, 1.0, "blush"), (0.35, -0.75, 1.6, 1.1, "pink"), (1.3, -0.35, 1.2, 0.8, "lilac"), (-0.75, 0.95, 1.7, 0.85, "lilac"))):
        parts.append(k.tube([(x * 0.7, y * 0.7, 1.5, 0.08), (x, y, 1.6 + h * 0.8, 0.07)], P["forest"], sides=4, steps=1))
        parts += flower((x, y, 1.6 + h * 0.8), s, P[c], yaw=x * 25, pitch=-50)
    for i in range(8):
        a = i / 8 * TAU + 0.2
        parts.append(blade((math.cos(a) * 0.9, math.sin(a) * 0.9, 1.6), (math.cos(a) * 2.35, math.sin(a) * 2.35, 1.7 + rng.uniform(0, 0.9)), 0.9, tint(P["leaf"], rng, 0.15), bow=0.4))
    return done(parts, "FlowerTub", reach=1)


def well():
    """Wishing well: thick stone ring, sagging shingle roof on two bent posts, bucket."""
    rng = random.Random(5)
    parts = []
    for layer in range(2):
        for i in range(9):
            a = (i + layer * 0.5) / 9 * 360
            b = math.radians(a)
            parts.append(box((math.cos(b) * 2.6, math.sin(b) * 2.6, 0.55 + layer * 1.15), (1.1, 1.9, 1.2), tint(P["stone"] if layer else mix(P["stone"], P["stone_dark"], 0.5), rng, 0.17), (0, 0, a), bevel=0.2, crook=0.07, seed=i + layer * 10, drop=(-math.cos(b), -math.sin(b), 0) if not layer else (0, 0, -1)))
    water = lathe([(2.3, 1.35), (0, 1.35)], P["water"], 12)
    parts += [lit(water, 0.7), lathe([(2.2, 0), (2.2, 2.0)], P["stone_dark"], 14, out=False)]
    for s in (-1, 1):
        parts.append(beam((s * 2.75, 0, 1.4), (s * 2.55, 0, 7.4), 0.62, P["wood"], bevel=0.11, seed=s))
        parts.append(plate([(-1.9, 0), (0, 1.75), (1.9, 0), (1.5, 0), (0, 1.25), (-1.5, 0)], 0.4, P["wood"], 0.08))
        put(parts[-1], (s * 2.55 - 0.2, 0, 6.6), yaw=90)
    for s in (-1, 1):
        for row in range(3):
            for i in range(5):
                t = (row + 0.5) / 3
                y, z = s * (2.75 - t * 2.55), 6.35 + t * 2.4
                c = mix(P["raspberry"], P["berry"], row / 2)
                parts.append(box((-2.72 + i * 1.36 + rng.uniform(-0.06, 0.06), y, z + 0.1 + row * 0.05 - 0.22 * math.cos((i - 2) / 2 * 1.3)), (1.33, 1.5 + rng.uniform(-0.15, 0.15), 0.24), tint(c, rng, 0.17), (s * -43 + s * 6, 0, rng.uniform(-3, 3)), bevel=0, crook=0.05, seed=i + row * 5))
    parts.append(beam((-3.5, 0, 8.72), (3.5, 0, 8.72), 0.5, P["wood_dark"], bevel=0.1))
    parts.append(beam((-3.3, 0, 5.1), (3.3, 0, 5.1), 0.42, P["wood_dark"], bevel=0))
    parts.append(beam((0.3, 0, 5.1), (0.3, 0, 3.6), 0.12, P["cream"], bevel=0))
    parts += put(lathe([(0.45, 0), (0.62, 1.0), (0.5, 1.0), (0, 0.8)], P["wood_light"], 8), (0.3, 0, 2.6))
    return done(parts, "Well", reach=1.8)


def fence():
    """8 studs, tiles along X."""
    rng = random.Random(7)
    parts = []
    for x in (-3.65, 3.65):
        parts.append(box((x, 0.1, 1.9), (0.7, 0.7, 4.0), P["wood"], taper=0.85, bevel=0.13, seed=int(x)))
        parts += put(lathe([(0.2, 0), (0.62, 0.05), (0.55, 0.35), (0, 0.65)], P["coral"], 9), (x, 0.1, 3.85))
    for z in (1.05, 2.45):
        parts.append(box((0, 0.12, z), (8.0, 0.3, 0.42), P["wood"], (0, rng.uniform(-0.6, 0.6), 0), bevel=0.07))
    for i in range(6):
        x = -2.6 + i * 1.04
        h = 3.2 + 0.45 * math.sin(i * 1.4) + rng.uniform(-0.15, 0.15)
        w = 0.36
        shape = [(-w, 0), (w, 0), (w * 0.95, h - 0.5), (0.05, h), (-w, h - 0.42)]
        parts += put(plate(shape, 0.26, tint(P["cream"], rng, 0.1), 0.07), (x, -0.02, 0.15), roll=11 if i == 4 else rng.uniform(-3, 3))
    parts += tuft((-1.0, -0.35, 0), 1.5, P["grass"], 4, 1) + flower((1.5, -0.5, 1.2), 0.8, P["pink"]) + [k.tube([(1.4, -0.3, 0, 0.06), (1.5, -0.45, 1.2, 0.05)], P["forest"], sides=4, steps=1)]
    return done(parts, "Fence", reach=1)


def stone_bridge():
    """24 studs along Y, 8 wide between the walls, highest point 2.9: gentle enough to walk."""
    rng = random.Random(9)
    top = lambda y: 0.25 + 2.35 * math.cos(y / 24 * math.pi)
    slope = lambda y: math.degrees(math.atan(-2.35 * math.pi / 24 * math.sin(y / 24 * math.pi)))
    ys = [-12 + i * 2 for i in range(13)]
    outline = [(y, top(y) - 0.15) for y in ys] + [(12, -1.2), (6.4, -1.2)]
    outline += [(math.cos(a) * 6.0, -1.2 + math.sin(a) * 2.75) for a in [math.radians(18 * i) for i in range(1, 10)]] + [(-6.4, -1.2), (-12, -1.2)]
    parts = put(plate(outline, 9.4, P["stone_dark"], 0.05, y=4.7), yaw=90)
    count = 11
    for i in range(count):  # flagstones across
        y = -12 + (i + 0.5) * 24 / count
        parts.append(box((rng.uniform(-0.08, 0.08), y, top(y) + 0.05), (8.6, 24 / count * 0.965, 0.55), tint(mix(P["cream"], P["stone"], 0.3), rng, 0.1), (slope(y), 0, rng.uniform(-0.8, 0.8)), bevel=0.12, crook=0.03, seed=i, drop=(0, 0, -1)))
        lit(parts[-1], 0.35)
    for s in (-1, 1):
        for i in range(6):  # low walls, end stones stand up like bollards
            y = -10.8 + i * 21.6 / 5
            end = i in (0, 5)
            h = 3.0 if end else 1.7 + rng.uniform(-0.12, 0.12)
            size = (1.5, 1.9, h) if end else (1.1, 4.42, h)
            y2 = y if end else -6.6 + (i - 1) * 4.4
            parts.append(box((s * 4.75, y2, top(y2) + h / 2 - 0.25), size, tint(P["stone"], rng, 0.15), (0 if end else slope(y2), 0, 0), bevel=0.24, crook=0.04, taper=0.9 if end else 0.99, seed=i + s, drop=(0, 0, -1)))
        curve = [(math.cos(math.radians(q)) * 6.3, -1.2 + math.sin(math.radians(q)) * 3.05) for q in range(181)]
        long = [0.0]
        for a, b in zip(curve, curve[1:]):
            long.append(long[-1] + math.dist(a, b))
        for i in range(11):  # ring of the arch
            q = next(q for q in range(181) if long[q] >= long[-1] * (i + 0.5) / 11)
            a, b = curve[max(q - 1, 0)], curve[min(q + 1, 180)]
            tilt = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) - 180
            key = i == 5
            parts.append(box((s * 4.72, curve[q][0], curve[q][1]), (0.5 if key else 0.36, long[-1] / 11 * 0.93, 1.25 if key else 0.85), tint(P["cream"] if key else P["stone"], rng, 0.13), (tilt, 0, 0), bevel=0, crook=0.04, seed=i))
    return done(parts, "StoneBridge", reach=2.5, ground=0.1)


def market_stall():
    """Fruit stall: slanted table with three trays, striped cloth, blank board."""
    rng = random.Random(11)
    parts = []
    for x, y, h in ((-4.6, -1.9, 7.6), (4.6, -1.9, 7.6), (-4.6, 2.2, 9.2), (4.6, 2.2, 9.2)):
        parts.append(box((x, y, h / 2), (0.6, 0.6, h), P["wood"], taper=0.85, bevel=0.11 if y < 0 else 0, seed=int(x + y)))
    parts += awning(10.6, 7, [(2.9, 9.4), (0.6, 9.15), (-1.4, 8.45), (-3.3, 7.4)], [P["mint"], P["cream"]], drop=1.3, flare=1.06, dip=0.35, seed=5, steps=1)
    parts.append(box((0, -0.2, 1.7), (8.8, 3.4, 2.9), P["wood_dark"], bevel=0, crook=0))
    for i in range(6):
        parts.append(box((-3.95 + i * 1.58, -2.0, 1.75), (1.5, 0.28, 3.1), tint(P["wood_light"], rng, 0.14), bevel=0, crook=0.03, seed=i))
        lit(parts[-1], 0.55)
    tray = []
    for i, c in enumerate(("coral", "lilac", "pink")):
        x = -3.05 + i * 3.05
        tray.append(box((x, 0, 0), (2.9, 3.6, 0.7), P["wood"], bevel=0, seed=i))
        for a, b in ((-0.66, -0.75), (0.68, -0.6), (-0.05, 0.65))[: 2 if i == 2 else 3]:
            fruit = lathe([(0.55, 0.2), (0.75, 0.6), (0.62, 1.0), (0.32, 1.22), (0, 1.27)], tint(P[c], rng, 0.14), 8)
            tray += put(lit(fruit, 0.6), (x + a, b, 0))
    parts += put(tray, (0, -0.8, 3.75), pitch=16)
    board = plate(rounded(4.4, 1.5, 10, 4, 0.02, 2), 0.3, P["cream"], 0.09)
    parts += put(board, (0, -2.45, 1.8), roll=-3)
    return done(parts, "MarketStall", reach=2, smooth_angle=70)


def mailbox():
    """Round-backed letter box, a letter sticks out and the flag is up."""
    post = box((0, 0, 2.0), (0.62, 0.62, 4.6), P["wood"], taper=0.85, bevel=0.1, crook=0.02, cuts=3)
    parts = warp(post, lambda c: Vector((c.x + 0.16 * math.sin(c.z * 0.9), c.y, c.z)))
    outline = [p for p, _ in arch_path(2.1, 2.3, 7, 1)]
    lid = [(x * 1.12, z * 1.1 - 0.1) for x, z in outline]
    body = [lit(plate(outline, 3.0, P["teal"], 0.12, y=1.5), 0.4), plate(lid, 0.35, mix(P["mint"], P["cream"], 0.25), 0.1, y=-1.35), plate(lid, 0.3, mix(P["mint"], P["cream"], 0.25), 0.1, y=1.65)]
    body.append(box((0, -1.72, 1.45), (1.35, 0.12, 0.26), P["ink"], bevel=0))
    body += put(plate([(-0.55, -0.4), (0.55, -0.4), (0.55, 0.45), (-0.55, 0.45)], 0.12, P["cream"], 0.03), (0.05, -1.72, 1.8), roll=9, pitch=12)
    body += put(k.blob((0, 0, 0), (0.34, 0.16, 0.34), P["raspberry"], detail=1), (0.05, -1.92, 1.92))
    body.append(box((1.16, 0.2, 1.9), (0.14, 0.28, 2.0), P["wood_dark"], bevel=0))
    body.append(box((1.18, -0.2, 2.65), (0.18, 1.1, 0.7), P["raspberry"], bevel=0.05))
    parts += put(body, (0.1, 0, 4.1), roll=-3)
    parts.append(box((0.1, 0, 4.05), (1.6, 2.4, 0.25), P["wood"], bevel=0.06))
    parts += stones_around(0.65, 4, 0.8, P["stone"], 5) + tuft((-0.8, -0.4, 0), 1.3, P["grass"], 4, 2) + flower((0.9, -0.7, 0.9), 0.75, P["pink"])
    parts.append(k.tube([(0.85, -0.5, 0, 0.06), (0.9, -0.65, 0.9, 0.05)], P["forest"], sides=4, steps=1))
    return done(parts, "Mailbox", reach=1)


def pennant_pole():
    """Bent pole with one long swallow-tailed banner in the wind and a small one above."""
    parts = [k.tube([(0, 0, -0.3, 0.36), (0.1, 0, 5, 0.27), (0.0, 0, 11, 0.21), (-0.35, 0, 16.2, 0.15)], P["wood"], sides=8, steps=3)]
    parts += stones_around(0.8, 5, 1.05, P["stone"], 12)
    parts += [k.blob((-0.36, 0, 16.6), (0.95, 0.95, 0.95), P["cream"], detail=2), lathe([(0.3, 1.5), (0.5, 1.6), (0.48, 2.0), (0.28, 2.1)], P["wood_dark"], 8)]

    def banner(z, long, high, colors, cut, seed):
        out, bands = [], 3
        for b in range(bands):
            rows = []
            for i in range(9):
                t = i / 8
                row = []
                for j in range(2):
                    q = (b + j) / bands  # 0 below, 1 on top
                    h = high * (1 - 0.35 * t)
                    x = t * long * (1 - cut * (1 - abs(q * 2 - 1)) * t ** 3)
                    row.append((x, math.sin(t * 7 + seed) * 0.55 * t ** 0.7 - t * 0.7, z + (q - 0.5) * h - 0.9 * t * t + 0.35 * math.sin(t * 6 + seed)))
                rows.append(row)
            out.append(sheet(rows, 0.1, colors[b % len(colors)]))
        return out

    parts += banner(12.6, 7.0, 3.3, [P["raspberry"], P["cream"], P["raspberry"]], 0.32, 0.4)
    parts += put(banner(15.2, 3.0, 1.2, [P["mint"]], 0.3, 1.5), (-0.25, 0, 0))
    return done(parts, "PennantPole", reach=1.5)


def lantern():
    """Paper lantern on a wooden foot, for path edges."""
    parts = [box((0, 0, 0.22), (1.7, 1.7, 0.5), P["wood_dark"], bevel=0.12), lathe([(0.62, 0.4), (0.8, 0.6), (0.7, 0.85)], P["wood"], 10)]
    ribs = lambda a, t, r, z: (r, z)
    line = []
    for i in range(11):
        t = i / 10
        r = 0.62 + 0.62 * math.sin(math.pi * t) ** 0.8
        line.append((r * (0.93 if i % 2 else 1.03), 0.8 + 2.0 * t))
    paper = lathe(line, P["glow"], 14, wave=ribs)
    paint(paper, lambda c, n: mix(mix(P["glow"], (1, 1, 0.9), 0.55), P["coral"], min(abs(c.z - 1.75) * 0.55, 0.7)))
    parts.append(lit(paper, 0.85))
    parts.append(lathe([(0.6, 2.7), (1.15, 2.72), (1.08, 2.98), (0.35, 3.45), (0.2, 3.5), (0, 3.5)], P["raspberry"], 10))
    parts += ring((0, 0, 3.75), 0.32, 0.08, P["iron"], 10, 4, pitch=90)
    return done(warp(parts, lambda c: Vector((c.x + c.z * 0.03, c.y, c.z))), "Lantern", reach=0.9)


MODELS = {
    "mushroom_house": mushroom_house, "pod_house": pod_house, "teapot_house": teapot_house, "kiosk": kiosk, "lighthouse": lighthouse,
    "town_clock": town_clock, "clock_hand": clock_hand, "windmill": windmill, "pinwheel_wheel": pinwheel_wheel, "street_lamp": street_lamp,
    "bench": bench, "signpost": signpost, "crate": crate, "barrel": barrel, "flower_tub": flower_tub, "well": well, "fence": fence,
    "stone_bridge": stone_bridge, "market_stall": market_stall, "mailbox": mailbox, "pennant_pole": pennant_pole, "lantern": lantern,
}


# ---------------------------------------------------------------- run

@bpy.app.handlers.persistent
def _cull(*_):
    """Studio draws only the front of a face: flipped pieces must show up as holes in the pictures."""
    for m in bpy.data.materials:
        m.use_backface_culling = True
    floor = bpy.data.objects.get("Plane")
    if floor and -3 < floor.location.z < 0:  # the ground is at 0, feet may reach below it
        floor.location.z = 0


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in arguments[1:] or MODELS:
        k.reset()
        bpy.app.handlers.render_pre.append(_cull)
        ob = MODELS[name]()
        ob.name = name
        k.export(ob, folder / f"{name}.json")
        k.render(ob, folder / name)
