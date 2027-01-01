"""blender -b --factory-startup --python tools/model/plants.py -- OUT_DIR [names]

Trees, giant plants and ground cover. Soft masses come from kit.fuse; everything crisp (petals, leaves, caps, bells) is built
here directly as clean closed surfaces, so that a clump costs a few hundred triangles and colour borders stay sharp.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.append(str(Path(__file__).parent))
import kit as k

P = k.PALETTE
TAU = math.tau
SUNK = -0.3

# ---------------------------------------------------------------- helpers


def build(points, faces, color, name="Piece", upward=False):
    """Closed mesh from points and (indices, tag) faces. Equal points are welded, normals point outwards, and points are
    split again where the tag changes: that is what keeps a colour border sharp. Faces with the tag None close the form for the
    normals and are left out of the result. color(tag, point index) -> rgb."""
    seen, back = {}, []
    for i, p in enumerate(points):
        key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        back.append(seen.setdefault(key, i))
    bm = bmesh.new()
    made, tags, used = {}, [], set()
    for face, tag in faces:
        row = []
        for i in face:
            i = back[i]
            if i not in row:
                row.append(i)
        if len(row) < 3 or frozenset(row) in used:
            continue
        used.add(frozenset(row))
        for i in row:
            if i not in made:
                made[i] = bm.verts.new(points[i])
        bm.faces.new([made[i] for i in row])
        tags.append(tag)
    names = {v: i for i, v in made.items()}
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if not any(e.is_boundary for e in bm.edges) and bm.calc_volume(signed=True) < 0:  # thin leaves fool the line above
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if upward:  # single skins that are only seen from above
        bm.normal_update()
        bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0])
    split, out_points, out_faces, colors = {}, [], [], []
    for face, tag in zip(bm.faces, tags):
        if tag is None:  # hidden helper faces only served the direction
            continue
        row = []
        for v in face.verts:
            key = (names[v], tag)
            if key not in split:
                split[key] = len(out_points)
                out_points.append(v.co.copy())
                colors.append(color(tag, names[v]))
            row.append(split[key])
        out_faces.append(row)
    bm.free()
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(out_points, [], out_faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob["color"] = colors[0]
    k._paint(ob, colors)
    return ob


def tint(ob, color):
    """Colour by place: color(point) -> rgb."""
    k._paint(ob, [color(v.co) for v in ob.data.vertices])
    return ob


def ramp(colors, t):
    t = min(max(t, 0), 1) * (len(colors) - 1)
    i = min(int(t), len(colors) - 2)
    return k.mix(colors[i], colors[i + 1], t - i)


def even(points, count):
    """count + 1 points evenly spaced along the smooth curve."""
    path = k.curve(points, 10)
    far = [0.0]
    for a, b in zip(path, path[1:]):
        far.append(far[-1] + (b - a).length)
    result, i = [], 0
    for s in range(count + 1):
        want = far[-1] * s / count
        while i < len(path) - 2 and far[i + 1] < want:
            i += 1
        gap = far[i + 1] - far[i]
        result.append(path[i].lerp(path[i + 1], (want - far[i]) / gap if gap > 1e-9 else 0))
    return result


SHAPES = {
    "grass": lambda t: (1 - t**2.4) * (0.72 + 0.5 * t),
    "leaf": lambda t: max(math.sin(math.pi * t**0.8), 0) ** 0.85 if 0 < t < 1 else (0.12 if t == 0 else 0),
    "spear": lambda t: max(math.sin(math.pi * t**0.6), 0) if 0 < t < 1 else (0.2 if t == 0 else 0),
    "petal": lambda t: 0.3 + 0.7 * math.sin(math.pi / 2 * min(t / 0.62, 1)) if t <= 0.62 else math.sqrt(max(1 - ((t - 0.62) / 0.38) ** 2, 0)),
    "spoon": lambda t: 0.28 + 0.72 * math.sin(math.pi / 2 * min(t / 0.6, 1)) if t <= 0.6 else 1 - 0.45 * ((t - 0.6) / 0.4) ** 2,
    "pointed": lambda t: 0.35 + 0.65 * math.sin(math.pi / 2 * min(t / 0.5, 1)) if t <= 0.5 else max(1 - ((t - 0.5) / 0.5) ** 1.7, 0),
    "lock": lambda t: min(0.45 + 1.6 * t, 1) * (1 - t**3.2),
}


def blade(points, side, width, colors, shape="leaf", count=4, ridge=0.12, cup=0.0, thin=True, twist=0.0, rib=None, under=None, columns=2):
    """Leaf, petal or grass blade along a curve. `side` = direction of its width. thin: triangular section with a raised
    middle, 6 triangles a step; otherwise a real upper and lower skin. `cup` lifts the borders. `rib` = crisp middle colour."""
    path = even(points, count)
    side = Vector(side).normalized()
    across = [-1 + 2 * j / columns for j in range(columns + 1)]
    if rib:
        across = [-1, -0.5, -0.09, 0.09, 0.5, 1]
    wide_row = len(across)
    dots, where = [], []
    for level in (1, -1):
        for i, at in enumerate(path):
            t = i / count
            ahead = (path[min(i + 1, count)] - path[max(i - 1, 0)]).normalized()
            s = side - ahead * side.dot(ahead)
            s = (Matrix.Rotation(twist * t, 3, ahead) @ s).normalized()
            up = ahead.cross(s)
            w = width / 2 * SHAPES[shape](t)
            for v in across:
                lift = cup * abs(v) ** 1.5 * w + level * ridge * (1 - v * v) * min(w * 3 / width, 1) * (1 if thin or 0 < i < count else 0)
                dots.append(at + s * v * w + up * lift)
                where.append((t, v, level))
    faces, n = [], (count + 1) * wide_row
    if thin:  # close both ends, otherwise the outside is ambiguous
        for i in (0, count):
            faces.append((tuple(i * wide_row + j for j in range(wide_row)), 0))
    for i in range(count):
        for j in range(wide_row - 1):
            tag = 1 if rib and j == 2 else 0
            a = i * wide_row + j
            faces.append(((a, a + 1, a + wide_row + 1, a + wide_row), tag))
            if not thin:
                faces.append(((n + a, n + a + wide_row, n + a + wide_row + 1, n + a + 1), 2 if under else 0))
        if thin:
            a, b = i * wide_row, i * wide_row + wide_row - 1
            faces.append(((a, a + wide_row, b + wide_row, b), 2 if under else 0))

    def color(tag, i):
        t, v, _ = where[i]
        if tag == 1:
            return ramp(rib, t)
        return ramp(under if tag == 2 else colors, t)

    return build(dots, faces, color, "Blade")


def heading(a):
    return Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))


def sprout(at, a, profile, width, colors, sway=0.0, **more):
    """Blade that leaves `at` towards the angle a; profile = (outwards, up) pairs; sway bends it sideways."""
    out, side = heading(a)
    at = Vector(at)
    n = len(profile) - 1
    points = [at + out * r + Vector((0, 0, z)) + side * sway * (i / n) ** 2 for i, (r, z) in enumerate(profile)]
    return blade(points, side, width, colors, **more)


def lathe(profile, sides, color, warp=None, tags=None, matrix=None, name="Turned"):
    """Turned form through (radius, z). warp(angle, radius, z, ring) -> (radius, z). color(tag, ring, angle) -> rgb."""
    dots = []
    for i, (r, z) in enumerate(profile):
        for j in range(sides):
            a = j / sides * TAU
            rr, zz = warp(a, r, z, i) if warp else (r, z)
            p = Vector((math.cos(a) * rr, math.sin(a) * rr, zz))
            dots.append(matrix @ p if matrix else p)
    faces = []
    for i in range(len(profile) - 1):
        for j in range(sides):
            faces.append(((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j), tags[i] if tags else 0))
    return build(dots, faces, lambda tag, i: color(tag, i // sides, i % sides / sides * TAU), name)


def bead(at, r, color, sides=6, tall=1.0, light=None, rings=2):
    top = light or color
    m = Matrix.Translation(at)
    ring = [(0, r * tall), (r * 0.86, r * 0.5 * tall), (r * 0.86, -r * 0.5 * tall), (0, -r * tall)]
    if rings == 3:
        ring = [(0, r * tall), (r * 0.74, r * 0.68 * tall), (r, 0), (r * 0.72, -r * 0.7 * tall), (0, -r * tall)]
    return lathe(ring, sides, lambda tag, i, a: top if i < 2 else color, matrix=m, name="Bead")


def stem(points, colors, sides=5, steps=2):
    low, high = min(p[2] for p in points), max(p[2] for p in points)
    return tint(k.tube(points, colors[0], sides=sides, steps=steps), lambda p: ramp(colors, (p.z - low) / max(high - low, 0.01)))


def spots(cap, places, color, lift=0.3, sides=None, rings=((0, 1.0), (0.55, 0.88), (0.9, 0.45), (1.0, -0.25))):
    """Raised cushions that follow the surface below them: (x, y, radius)."""
    tree = k._tree_of(cap)
    result = []
    for index, (x, y, r) in enumerate(places):
        hit, n, _, _ = tree.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))
        if hit is None:
            continue
        if n.z < 0:
            n = -n
        s = n.cross(Vector((0, 1, 0))).normalized()
        u = s.cross(n)
        around = sides or (13 if r > 1.6 else 9)
        dots, faces = [], []
        for q, h in rings:
            for j in range(around):
                a = j / around * TAU
                wobble = 1 + 0.09 * math.sin(2 * a + index * 1.7) + 0.05 * math.sin(3 * a + index)
                at = hit + (s * math.cos(a) + u * math.sin(a)) * r * q * wobble
                on, m, _, _ = tree.ray_cast(at + n * r * 2, -n)
                dots.append((on if on is not None else at) + n * lift * h)
        for i in range(len(rings) - 1):
            for j in range(around):
                faces.append(((i * around + j, i * around + (j + 1) % around, (i + 1) * around + (j + 1) % around, (i + 1) * around + j), 0))
        # the patch is open below, so give it a floor for clean outward normals
        dots.append(hit - n * min(0.4, r * 0.4))
        for j in range(around):
            faces.append((((len(rings) - 1) * around + j, (len(rings) - 1) * around + (j + 1) % around, len(dots) - 1), None))
        result.append(build(dots, faces, lambda tag, i: color, "Spot"))
    return result


def roots(count, start, reach, thick, color, rng, lift=0.045):
    result = []
    for i in range(count):
        a = i / count * TAU + rng.uniform(-0.35, 0.35)
        r = reach * rng.uniform(0.75, 1.15)
        b = a + rng.uniform(-0.25, 0.25)
        result.append(k.tube([(0, 0, start, thick * 0.9), (math.cos(a) * r * 0.45, math.sin(a) * r * 0.45, start * 0.36, thick), (math.cos(b) * r, math.sin(b) * r, SUNK, thick * 0.5)], color, sides=8))
    return result


def whole(parts, name, **light):
    """Joins, cuts everything off flat at SUNK (nobody sees the rest, and boxes stay honest) and paints the light."""
    ob = k.keep(parts, name=name)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for v in bm.verts:
        v.co.z = max(v.co.z, SUNK)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z <= SUNK + 1e-4 for v in f.verts)], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return k.finish(ob, **light)


# ---------------------------------------------------------------- trees


def willow():
    """Idea: a jellyfish of hair. Long locks fall over a leaning trunk, bead strings hang out below them."""
    rng = random.Random(4)
    wood = [k.tube([(0, 0, SUNK - 0.3, 2.1), (0.7, 0, 3, 1.4), (2.0, 0.3, 8, 1.1), (1.2, 0.2, 14, 0.95), (-0.6, 0, 19, 0.75), (-0.8, 0, 22, 0.4)], P["bark"], sides=12)]
    wood += roots(5, 3.2, 4.2, 0.75, P["bark"], rng)
    for a, z in ((0.3, 14), (2.3, 15.5), (3.9, 13), (5.2, 16)):
        out, _ = heading(a)
        wood.append(k.tube([(0.9, 0.1, z, 0.55), (out.x * 3, out.y * 3, z + 4, 0.42), (out.x * 6, out.y * 6, z + 5.5, 0.25)], P["bark"], sides=8))
    parts = [k.fuse(wood, voxel=0.24, triangles=850, smooth=5, name="Trunk")]
    dome = [k.blob((-0.6, 0, 21.2), (13, 12, 7), P["deep"], lumps=0.1, detail=3, flat_below=0.4), k.blob((3.6, 1, 20), (8, 8, 5), P["deep"], detail=2, flat_below=0.4)]
    parts.append(k.fuse(dome, voxel=0.5, triangles=220, smooth=4, name="Dome"))
    tones = [(P["deep"], P["forest"], P["mint"]), (P["forest"], P["mint"], k.mix(P["mint"], P["cream"], 0.45)), (P["deep"], P["forest"], k.mix(P["forest"], P["mint"], 0.6))]
    # three layers: long dark ones inside, wide light ones over them, a parting on top
    layers = ((13, 5.0, 5.8, 8.6, 2.8, 2), (13, 6.3, 7.3, 12.5, 3.6, 0), (11, 6.4, 8.6, 17.6, 4.0, 1))
    for layer, (count, r1, r2, drop, wide, tone) in enumerate(layers):
        for i in range(count):
            a = i / count * TAU + layer * 0.35 + rng.uniform(-0.1, 0.1)
            side_long = 2.2 * math.cos(a - 0.2)  # leans to +X: longer and wider there
            r1i, r2i = r1 + side_long * 0.5, r2 + side_long * 0.7
            low = drop + rng.uniform(-1.8, 1.8) - side_long * 0.6
            top = 25.6 if layer == 2 else 24.2
            profile = [(0.6, top), (r1i * 0.62, top - 0.7), (r1i, top - 3.4), (r2i, (top + low) / 2 - 0.5), (r2i - (0.5 if layer < 2 else -0.3), low)]
            parts.append(sprout((-0.7, 0, 0), a, profile, wide, tones[tone], sway=rng.uniform(-1.2, 1.2), shape="lock", count=6, ridge=0.5))
    for i in range(13):
        a = i / 13 * TAU + rng.uniform(-0.12, 0.12)
        out, _ = heading(a)
        r = rng.choice((4.6, 5.8, 7.0)) + 1.2 * math.cos(a)
        low = 4.0 + (i * 5 % 7) * 0.75
        x, y = out.x * r - 0.6, out.y * r
        parts.append(k.tube([(x, y, 17, 0.07), (x, y, low, 0.07)], P["cream"], sides=3, steps=1))
        for b in range(4):
            r_bead = (0.34, 0.42, 0.52, 0.72)[b]
            tone = (P["cream"], P["blush"], P["pink"], P["berry"])[b]
            parts.append(bead((x, y, low + (3 - b) * 1.7), r_bead, tone, sides=8, rings=3 if b > 1 else 2, tall=1.0 if b < 3 else 1.3, light=k.mix(tone, P["white"], 0.35)))
    return whole(parts, "Willow", reach=4.5, shade=0.75, light=0.16, ground=0.2)


def swirl(at, big, thick, turns, strands, colors, steps, lean=0.0, puffs=7, tip=0.5):
    """Whipped candy ball: thick puffy ropes wound from the stalk to a curled tip."""
    parts = []
    at = Vector(at)
    turn = Matrix.Rotation(lean, 3, "Y")
    for s in range(strands):
        count = int(steps * turns)
        points = []
        for i in range(count + 1):
            t = i / count
            phi = math.pi * (0.1 + 0.9 * t)
            a = t * turns * TAU + s / strands * TAU
            r = big * math.sin(phi) ** 0.8 if t < 1 else 0
            z = -math.cos(phi) * big * 1.0
            fat = thick * (0.72 + 0.28 * math.sin(math.pi * t)) * (0.9 + 0.2 * abs(math.sin(a * puffs / 2)))
            if t > 0.86:
                q = (t - 0.86) / 0.14
                fat *= 1 - q * 0.72
                z += q * q * tip * (1.0 if s == 0 else 0.1)
            points.append((*(at + turn @ Vector((math.cos(a) * r, math.sin(a) * r, z))), fat))
        parts.append(k.tube(points, colors[s], sides=8, steps=1))
        tone = colors[s]
        tint(parts[-1], lambda p, tone=tone: k.mix(tone[0], tone[1], min(max(((turn.inverted() @ (p - at)).z / big + 0.9) / 1.7, 0), 1)))
    return parts


def lollipop():
    """Idea: a real lollipop. Two puffy ropes, raspberry and cream, wound into a ball on a thin bent stick."""
    rng = random.Random(9)
    wood = [k.tube([(0, 0, SUNK - 0.3, 1.25), (0.25, 0, 1.8, 0.7), (0.9, 0, 4.4, 0.52), (0.35, 0, 7.2, 0.5), (-0.2, 0, 10, 0.45)], P["bark"], sides=12)]
    wood += roots(4, 1.7, 2.5, 0.45, P["bark"], rng)
    wood.append(k.tube([(0.8, 0, 4.2, 0.35), (2.6, -0.5, 4.9, 0.27), (3.9, -0.8, 6.0, 0.2)], P["bark"], sides=8))
    parts = [k.fuse(wood, voxel=0.14, triangles=750, smooth=5, name="Trunk")]
    berry, cream = (P["raspberry"], P["pink"]), (P["blush"], P["cream"])
    parts += swirl((-0.3, 0, 10.6), 3.75, 1.5, 2.35, 2, (berry, cream), 32, lean=-0.14, tip=1.5)
    parts += swirl((4.2, -0.9, 7.0), 0.85, 0.5, 1.6, 2, (cream, berry), 14, lean=0.3, puffs=5, tip=0.3)
    for i in range(6):  # a ruff of leaves where the stick meets the ball
        a = i / 6 * TAU + 0.3
        parts.append(sprout((0.2, 0, 6.9), a, [(0.2, 0.2), (1.8, -0.1), (3.3 + 0.5 * math.sin(i * 2), -1.1 - 0.4 * (i % 2))], 1.8, (P["deep"], P["forest"], P["mint"]), ridge=0.2, count=4))
    return whole(parts, "LollipopTree", reach=2.2, shade=0.85, light=0.16, ground=0.2)


def coral_tree():
    """Idea: the wind has combed it. A trunk bent like a drawn bow, all foliage streams to +X in layered plumes like breaking waves."""
    rng = random.Random(12)
    red = P["raspberry"]
    trunk = [(0, 0, SUNK - 0.3, 1.9), (-0.9, 0, 2.6, 1.25), (-2.0, 0, 6.2, 1.0), (-1.5, 0.1, 9.8, 0.85), (0.8, 0.2, 12.6, 0.68), (3.6, 0, 14.0, 0.45)]
    tubes = [k.tube(trunk, red, sides=12)] + roots(5, 2.6, 3.8, 0.7, red, rng)
    plumes = (  # x, y, z, length, width, lift
        (-3.4, -1.7, 12.0, 6.6, 4.6, 0.1), (-2.6, 1.9, 13.8, 7.6, 4.8, 0.12), (3.0, -1.9, 13.4, 7.4, 4.4, 0.02), (3.6, 1.8, 14.4, 7.6, 4.4, 0.05),
        (-1.0, -0.9, 16.0, 8.4, 5.4, 0.1), (-1.8, 0.8, 18.1, 6.6, 4.2, 0.12),
    )
    joints = ((-1.9, 0, 7.4), (-1.6, 0, 9.4), (0.6, 0.2, 12.4), (2.4, 0.1, 13.5), (-1.2, 0.1, 10.6), (-1.4, 0.1, 10.2))
    for (x, y, z, *_), (a, b, c) in zip(plumes, joints):
        tubes.append(k.tube([(a, b, c, 0.55), ((a + x) / 2 - 0.7, (b + y) / 2 + y * 0.2, (c + z) / 2 + 0.1, 0.42), (x + 0.4, y, z + 0.1, 0.3)], red, sides=8))
    parts = [k.fuse(tubes, voxel=0.15, triangles=1500, smooth=4, blend=0.2, name="Coral")]
    warm = ((red, P["coral"], P["coral"], P["blush"]), (P["berry"], P["pink"], P["blush"], P["cream"]), (red, P["berry"], P["pink"], P["pink"]))
    for index, (x, y, z, long, wide, lift) in enumerate(plumes):
        for layer, (count, stretch, height) in enumerate(((6, 1.0, 0.0), (5, 0.86, 0.45), (3, 0.62, 0.85))):
            for i in range(count):
                v = (i / (count - 1) * 2 - 1) * (1 - layer * 0.16)
                far = long * stretch * (1 - 0.24 * v * v) * rng.uniform(0.9, 1.08)
                half = wide / 2
                drop = -0.95 * v * v + height
                points = [(x - 0.5 + abs(v) * 0.5, y + v * half * 0.25, z + height * 0.6), (x + far * 0.24, y + v * half * 0.85, z + drop + long * (0.1 + lift)), (x + far * 0.62, y + v * half * 1.05, z + drop + long * (0.05 + lift)), (x + far, y + v * half * 1.1, z + drop + long * (0.1 + lift * 1.3))]
                side = Vector((0, 1, -0.75 * v))
                parts.append(blade(points, side, wide * (0.42 - 0.03 * layer), warm[(2, 0, 1)[layer]], shape="lock", count=5, ridge=0.24))
    for ob in parts:
        ob.data.transform(Matrix.Diagonal((1, 1, 0.92, 1)))
    return whole(parts, "CoralTree", reach=2.6, shade=0.7, light=0.14, ground=0.2)


def cushion(x, y, z, size, tones, seed, triangles, fringe=0):
    """Leaf cushion: a lumpy cloud with an own edge of crisp leaves pointing out and down."""
    rng = random.Random(seed)
    dark, middle, light = tones
    tufts = [k.blob((x, y, z), (size, size * 0.92, size * 0.55), middle, lumps=0.2, scale=1.4, seed=seed, flat_below=0.45)]
    count = 13
    for i in range(count):
        a = i / count * TAU + seed
        r, s = size * rng.uniform(0.4, 0.5), size * rng.uniform(0.17, 0.32)
        tufts.append(k.blob((x + math.cos(a) * r, y + math.sin(a) * r, z + rng.uniform(-0.05, 0.03) * size), (s, s, s * 0.8), dark if i % 3 == 0 else middle, lumps=0.25, detail=2, seed=i + seed * 10))
    for i in range(6):
        a = i / 6 * TAU + seed * 1.3
        r, s = size * rng.uniform(0.12, 0.3), size * rng.uniform(0.22, 0.38)
        tufts.append(k.blob((x + math.cos(a) * r, y + math.sin(a) * r, z + size * 0.2), (s, s, s * 0.8), light, lumps=0.25, detail=2, seed=i * 3 + seed))
    parts = [k.fuse(tufts, voxel=size * 0.032, triangles=triangles, smooth=2, blend=size * 0.08, name="Cushion")]
    low, high = z - size * 0.16, z + size * 0.4
    colors = parts[0].data.color_attributes["Col"].data
    for v, c in zip(parts[0].data.vertices, colors):  # value runs from the dark belly to the light crown, tufts stay readable
        c.color = (*k.mix(ramp((dark, k.mix(dark, middle, 0.6), middle, light, P["cream"]), (v.co.z - low) / (high - low)), tuple(c.color[:3]), 0.2), 1)
    for group in range(fringe):  # blossom tassels hang in uneven groups of three under the rim
        a = group / fringe * TAU + seed * 0.7 + rng.uniform(-0.5, 0.5)
        for i, share in enumerate((1.0, 0.62, 0.42)):
            b = a + (i - 0.6) * 0.21 * (1 if group % 2 else -1)
            out, _ = heading(b)
            q = size * (0.39 - 0.05 * i)
            long, fat = size * 0.24 * share * rng.uniform(0.85, 1.15), size * (0.028 + 0.012 * share)
            m = Matrix.Translation((x + out.x * q, y + out.y * q * 0.92, z - size * 0.1)) @ Matrix.Rotation(rng.uniform(-0.12, 0.12), 4, "X")
            ring = [(0, 0.6), (fat * 1.15, -long * 0.1), (fat * 1.45, -long * 0.42), (fat * 0.95, -long * 0.82), (0, -long)]
            parts.append(lathe(ring, 6, lambda tag, i, a: ramp((P["violet"], P["lilac"], P["lilac"], P["cream"]), i / 4), matrix=m, name="Tassel"))
    return parts


def hero_tree():
    """Idea: the old mother tree. Braided trunk on arched roots one walks under, three mossy branch roads, open cloud tiers."""
    rng = random.Random(21)
    bark, dark = P["bark"], P["bark_dark"]
    wood = []

    def middle(z):  # the trunk leans in a slow S
        return Vector((2.6 * math.sin(z / 14), 1.6 * math.sin(z / 19 + 1) - 1.3, z))

    for s in range(4):  # braided strands
        points = []
        for i in range(9):
            t = i / 8
            z = -1.5 + t * 53
            a = s / 4 * TAU + t * 3.4
            off = 3.9 * (1 - t) ** 0.9 + 0.7
            c = middle(z)
            points.append((c.x + math.cos(a) * off, c.y + math.sin(a) * off, z, (3.0 - 0.6 * (s % 2)) * (1 - t) + 1.15))
        wood.append(k.tube(points, k.mix(bark, P["blush"], 0.12) if s % 2 else k.mix(bark, dark, 0.55), sides=12, steps=3))
    wood.append(k.tube([(0, 0, -1.5, 4.4), (0.4, 0, 6, 4.0), (*middle(16), 3.9), (*middle(28), 3.1)], bark, sides=14))
    arches = ((0.55, 23, 13.5, 2.2), (2.15, 21, 12.0, 1.9), (3.65, 24, 14.5, 2.3), (5.05, 21, 12.5, 2.0))
    for a, far, top, r in arches:
        out, side = heading(a)
        bend = rng.uniform(-3, 3)
        points = [(*(out * 3 + Vector((0, 0, top + 7))), r * 1.35), (*(out * 8.5 + Vector((0, 0, top + 2.5))), r * 1.15), (*(out * far * 0.66 + side * bend * 0.4 + Vector((0, 0, top - 2.5))), r), (*(out * far * 0.9 + side * bend + Vector((0, 0, 3.5))), r * 0.9), (*(out * far * 1.04 + side * bend * 1.4 + Vector((0, 0, -1.6))), r * 0.75)]
        wood.append(k.tube(points, bark, sides=10, steps=5))
        for turn, long in ((0.75, 0.3), (-0.6, 0.24)):  # every arch ends in toes
            toe, _ = heading(a + turn)
            start = out * far * 0.86 + side * bend * 0.9 + Vector((0, 0, 4.6))
            wood.append(k.tube([(*start, r * 0.8), (*(start + toe * far * long * 0.6 + Vector((0, 0, -3.0))), r * 0.62), (*(start + toe * far * long + Vector((0, 0, -5.8))), r * 0.34)], bark, sides=8, steps=4))
    for i in range(5):  # low toes between the arches
        a = 1.3 + i * 1.32
        out, side = heading(a)
        r = rng.uniform(9, 13)
        wood.append(k.tube([(*(out * 2.5 + Vector((0, 0, 5))), 2.0), (*(out * r * 0.55 + side * 0.8 + Vector((0, 0, 0.8))), 1.35), (*(out * r + side * -0.6 + Vector((0, 0, -0.9))), 0.7)], k.mix(bark, dark, 0.4), sides=8))
    roads = [  # broad flat branches: x, y, z, radius
        [(1.5, 0, 22, 3.4), (-6, -2, 26.5, 3.0), (-14, -4.5, 28.5, 2.7), (-22, -5, 32.5, 1.9)],
        [(1.5, 0, 30, 3.0), (8, 2, 34.5, 2.7), (15, 5.5, 36.5, 2.4), (22, 8, 40, 1.7)],
        [(0, 0, 38, 2.6), (1, -6, 42, 2.3), (4, -12, 43.5, 2.0), (6, -17, 46.5, 1.4)],
    ]
    for road in roads:
        wood.append(k.tube(road, bark, sides=12, steps=5, flat=0.72))
    for points in (  # twigs that carry the upper tiers
        [(-14, -4.5, 28.5, 1.4), (-17, -9, 33, 1.1), (-19, -12, 36, 0.8)],
        [(-1.5, 1, 44, 1.9), (-8, 7, 49, 1.4), (-12, 11, 53, 0.9)],
        [(0, 0, 50, 1.9), (6, 1, 54, 1.4), (11, -1, 58, 0.9)],
        [(0.5, 0.5, 40, 1.8), (4, 9, 44, 1.4), (6, 17, 47, 0.9)],
        [(-1, 0, 50, 1.7), (-2.5, 0, 58, 1.2), (-3, 0, 63, 0.7)],
    ):
        wood.append(k.tube(points, bark, sides=8, steps=4))
    parts = [k.fuse(wood, voxel=0.4, triangles=3600, smooth=3, blend=0.5, name="Wood")]
    hit, n, _, _ = k._tree_of(parts[0]).ray_cast(Vector((middle(25).x - 0.5, -60, 25)), Vector((0, 1, 0)))  # an owl hole with a bark rim
    n = -n if n.y > 0 else n
    s = n.cross(Vector((0, 0, 1))).normalized()
    u = s.cross(n)
    loop = [hit + n * 0.1 + s * math.cos(i / 9 * TAU) * 1.7 + u * math.sin(i / 9 * TAU) * (2.3 if i < 5 else 1.9) for i in range(9)]
    parts.append(k.tube([(*loop[i % 9], 0.62) for i in range(10)], k.mix(bark, P["blush"], 0.25), sides=6, steps=2))
    parts.append(build([hit + n * 0.35] + loop + [hit - n], [((0, i + 1, (i + 1) % 9 + 1), 0) for i in range(9)] + [((10, i + 1, (i + 1) % 9 + 1), 0) for i in range(9)], lambda tag, i: k.mix(P["ink"], dark, 0.3), "Hollow"))
    for index, road in enumerate(roads):  # moss marks where one can walk
        rug = []
        path = even(road, 9)
        for i, p in enumerate(path[1:-1]):
            wide = p[3]
            rug.append(k.blob((p[0] + rng.uniform(-0.3, 0.3), p[1] + rng.uniform(-0.4, 0.4), p[2] + wide * 0.62), (wide * 1.75, wide * 1.75, 1.7), P["mint"] if i % 3 else P["forest"], lumps=0.2, detail=2, seed=i + index * 9))
        parts.append(k.fuse(rug, voxel=0.35, triangles=260, smooth=4, blend=0.5, name="Moss"))
    tones = (P["raspberry"], P["pink"], k.mix(P["blush"], P["cream"], 0.5))
    tiers = ((-25, -7, 37.5, 25), (24, 9, 44.5, 25), (7, -20, 50, 21), (-13, 12, 52.5, 25), (13, -2, 55.5, 24), (6, 20, 48, 21), (-4, -1, 61.5, 19))
    for i, (x, y, z, size) in enumerate(tiers):
        parts += cushion(x, y, z, size, tones, 31 + i * 3, 680, fringe=2)
    for i, (x, y, z, long) in enumerate(((-14, -6.5, 27, 9), (-19, -3, 29, 6), (13, 3.2, 34, 11), (18, 8, 36, 7), (3, -11.5, 41.5, 8), (-30, -10, 34, 8), (31, 8, 41, 9))):
        parts.append(k.tube([(x, y, z, 0.16), (x + 0.5, y, z - long * 0.5, 0.13), (x, y, z - long, 0.1)], P["forest"], sides=3, steps=2))
        for j in range(5):
            parts.append(sprout((x + 0.3, y, z - long * (0.25 + j * 0.17)), j * 2.5 + i, [(0, 0), (0.8, -0.1), (1.5, -0.9)], 0.95, (P["forest"], P["mint"]), count=2, ridge=0.12))
        parts.append(bead((x, y, z - long - 0.7), 0.8, P["lilac"], sides=8, tall=1.3, light=P["cream"]))
    return whole(parts, "HeroTree", reach=11, shade=0.8, light=0.2, ground=0.12)


# ---------------------------------------------------------------- giant plants


def toadstool(at, tall, wide, tones, spots_at, sides=48, rounds=1.0, lean=(0.0, 0.0), gills=30, bend=0.0, seed=0, skirt=True, stalk=0.1, ripple=0.03):
    """Mushroom with a domed cap, rolled lip and real gills. tones: cap top, cap rim, spots, gill light, gill dark, stalk."""
    x, y = at
    r, rim = wide / 2, tall * 0.68
    dome = tall - rim
    m = Matrix.Translation((x + bend, y, rim)) @ Matrix.Rotation(lean[0], 4, "Y") @ Matrix.Rotation(lean[1], 4, "X")

    def wave(a, rr, z, ring):
        q = (rr / r) ** 2
        w = math.sin(2 * a + seed) + 0.6 * math.sin(5 * a + seed * 2)
        return rr * (1 + ripple * w * q), z + ripple * r * 0.8 * math.sin(3 * a + seed * 3) * q

    outline = [(0, 1), (0.2, 0.995), (0.42, 0.97), (0.6, 0.9), (0.76, 0.76), (0.89, 0.54), (0.97, 0.28), (1.0, 0.06), (0.985, -0.08), (0.93, -0.12), (0.86, -0.07)]
    cap = lathe([(q * r, h * dome * rounds) for q, h in outline], sides, lambda tag, i, a: k.mix(tones[0][0], tones[2], 0.55) if tag else ramp(tones[0], min(i / 7, 1)), warp=wave, tags=[0] * 7 + [1] * 3, matrix=m, name="Cap")
    folds = [(0.88, -0.07), (0.74, 0.0), (0.46, 0.1), (0.16, 0.24)]

    def pleat(a, rr, z, ring):
        j = round(a / TAU * gills * 2)
        rr, z = wave(a, rr, z, ring)
        return rr, z - (0.0 if j % 2 else (0.0, 0.16, 0.15, 0.05)[ring] * dome)

    under = lathe([(q * r, h * dome) for q, h in folds], gills * 2, lambda tag, i, a: tones[3] if round(a / TAU * gills * 2) % 2 else tones[2], warp=pleat, matrix=m, name="Gills")
    s = tall * stalk
    top = m @ Vector((0, 0, dome * 0.22))
    leg = k.tube([(x, y, SUNK - s * 0.2, s * 1.2), (x - bend * 0.1, y, tall * 0.07, s * 1.42), (x - bend * 0.35, y, tall * 0.24, s * 1.0), (x + bend * 0.2, y, tall * 0.46, s * 0.8), (*top, s * 0.95)], tones[4][0], sides=max(sides // 3, 8), steps=3 if tall > 8 else 2)
    tint(leg, lambda p: ramp(tones[4], (p.z - SUNK) / rim))
    parts = [cap, under, leg]
    if skirt:
        z = tall * 0.5
        ring = [(0.7, 0.05), (1.05, 0.0), (1.55, -0.32), (1.9, -0.72), (1.8, -0.74), (1.3, -0.4), (0.7, -0.2)]
        n = max(sides * 2 // 3, 12)
        parts.append(lathe([(q * s, h * s * 1.3) for q, h in ring], n, lambda tag, i, a: k.mix(tones[0][0], tones[2], 0.55) if tag else tones[4][-1], tags=[0, 0, 0, 1, 1, 1], warp=lambda a, rr, zz, i: (rr, zz + 0.12 * s * math.sin(3 * a + seed) * max(rr / s - 1, 0)), matrix=Matrix.Translation((x + bend * 0.28, y, z))))
    c, q = m.translation, r
    parts += spots(cap, [(c.x + math.cos(a) * d * q, c.y + math.sin(a) * d * q, size * q) for a, d, size in spots_at], tones[1], lift=0.045 * r ** 0.75 if r > 3 else 0.06)
    return parts


CREAM_LEG = (k.mix(P["blush"], P["bark"], 0.25), k.mix(P["blush"], P["cream"], 0.6), P["cream"])


def mushroom_big():
    """Idea: the classic toadstool as a building: broad flat-topped cap, deep gills to look up into, two children at its foot."""
    red = ((k.mix(P["coral"], P["pink"], 0.4), P["raspberry"], k.mix(P["raspberry"], P["ink"], 0.2)), P["cream"], P["blush"], k.mix(P["berry"], P["blush"], 0.25), CREAM_LEG)
    dots = [(0.6, 0.2, 0.2), (2.5, 0.5, 0.15), (4.1, 0.42, 0.11), (5.2, 0.6, 0.17), (1.35, 0.72, 0.13), (3.35, 0.76, 0.16), (0.15, 0.78, 0.1), (4.45, 0.83, 0.09), (5.95, 0.52, 0.07), (2.0, 0.86, 0.07)]
    parts = toadstool((0, 0), 29.4, 33, red, dots, lean=(0.07, -0.03), bend=1.2, seed=1, gills=26, stalk=0.115, sides=40)
    kid = [(0.5, 0.25, 0.24), (3.0, 0.55, 0.2), (4.6, 0.62, 0.24), (1.7, 0.7, 0.16)]
    parts += toadstool((6.8, -3.6), 9.2, 7.6, red, kid, sides=22, gills=11, lean=(0.2, 0.1), bend=1.0, seed=3, skirt=False, stalk=0.11)
    parts += toadstool((3.4, -6.4), 5.2, 4.2, red, kid[1:], sides=16, gills=8, lean=(-0.12, 0.16), bend=-0.3, seed=5, skirt=False, stalk=0.13)
    return whole(parts, "MushroomBig", reach=9, shade=0.5, light=0.16, ground=0.2)


def funnel(at, tall, wide, sides, seed, turn, waves=5):
    """Trumpet mushroom: ribs run up the stalk into a frilled bowl."""
    r = wide / 2
    m = Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(turn[0], 4, "Y") @ Matrix.Rotation(turn[1], 4, "X")
    outside = [(0.24, SUNK / tall - 0.02), (0.25, 0.05), (0.17, 0.2), (0.145, 0.36), (0.2, 0.53), (0.36, 0.68), (0.62, 0.8), (0.88, 0.9), (1.0, 0.97)]
    inside = [(1.0, 1.0), (0.93, 0.985), (0.8, 0.945), (0.6, 0.91), (0.38, 0.885), (0.18, 0.865), (0, 0.86)]
    profile = [(q * r, h * tall) for q, h in outside + inside]
    n = len(outside)

    def warp(a, rr, z, ring):
        q = max(rr / r - 0.35, 0) ** 1.5 * 1.9
        frill = math.sin(waves * a + seed + 0.7 * math.sin(2 * a))
        z += (frill * 0.05 + 0.03 * math.sin(2 * a + seed)) * tall * q
        rr *= 1 + 0.07 * q * math.cos(waves * a + seed + 1)
        if 2 <= ring < n - 1:
            j = round(a / TAU * sides)
            rr *= 1 + (0.05 if j % 2 else -0.05) * (1 if ring > 3 else 0.5)
        return rr, z

    tags = [0] * (n - 1) + [1, 1, 2, 2, 3, 3, 3]

    def color(tag, i, a):
        if tag == 0:
            j = round(a / TAU * sides)
            c = ramp((P["cream"], P["blush"], P["lilac"]), (i / (n - 1)) ** 1.3)
            return c if j % 2 or i < 3 else k.mix(c, P["violet"], 0.55)
        return (None, P["cream"], P["lilac"], P["violet"])[tag]

    return lathe(profile, sides, color, warp=warp, tags=tags, matrix=m, name="Funnel")


def mushroom_small():
    """Idea: a frilled trumpet, the opposite of a toadstool: a shallow violet bowl to stand in, ribs below."""
    parts = [funnel((0, 0), 13.4, 15.5, 60, 0.4, (0.08, 0.04)), funnel((3.0, -2.2), 6.6, 6.4, 32, 2.0, (0.34, 0.26), waves=4), funnel((-2.4, -2.0), 3.8, 3.4, 22, 3.0, (-0.32, 0.22), waves=3)]
    return whole(parts, "MushroomSmall", reach=4, shade=0.75, light=0.14, ground=0.2)


def bell(at, tall, turn, sides=36, lobes=6, tones=None):
    """Hanging bell with ribs and curled points. The opening shows a lighter inside and three stamens."""
    tones = tones or ((P["lilac"], P["violet"], k.mix(P["violet"], P["ink"], 0.15), k.mix(P["violet"], P["berry"], 0.45)), (P["berry"], P["blush"]))
    m = Matrix.Translation(at) @ Matrix.Rotation(turn[0], 4, "Y") @ Matrix.Rotation(turn[1], 4, "X")
    outside = [(0, 0.0), (0.12, -0.015), (0.235, -0.09), (0.3, -0.22), (0.325, -0.38), (0.35, -0.54), (0.4, -0.68), (0.49, -0.79), (0.56, -0.83)]
    inside = [(0.545, -0.825), (0.465, -0.785), (0.375, -0.675), (0.3, -0.38), (0, -0.2)]
    n = len(outside)

    def warp(a, rr, z, ring):
        saw = abs((a / TAU * lobes) % 1 - 0.5) * 2  # 1 at a point of the rim, 0 in a notch
        point = saw**1.25
        deep = ((ring if ring < n else (8, 7, 6, 4, 0)[ring - n]) / (n - 1)) ** 3
        rr = rr * (1 + 0.09 * (saw - 0.5)) + deep * (point - 0.35) * 0.17
        z = z - deep * (point - 0.35) * 0.13 + deep * point**3 * 0.07
        return rr * tall, z * tall

    top, low = tones
    parts = [lathe(outside + inside, sides, lambda tag, i, a: ramp(low, 1 - (i - n) / 4) if tag == 1 else ramp((P["pink"], P["blush"]), i - n + 2) if tag else ramp(top, (i / (n - 1)) ** 1.4), warp=warp, tags=[0] * (n - 2) + [2] + [1] * 5, matrix=m, name="Bell")]
    for i in range(3):
        out, _ = heading(i / 3 * TAU + 0.4)
        a, b = m @ (Vector((0, 0, -0.25)) * tall), m @ ((out * 0.13 + Vector((0, 0, -0.9 - 0.05 * i))) * tall)
        parts.append(k.tube([(*a, tall * 0.022), (*b, tall * 0.018)], P["cream"], sides=5, steps=1))
        parts.append(bead(b, tall * 0.055, P["blush"], sides=7, light=P["cream"]))
    for i in range(5):  # green collar
        a = i / 5 * TAU + 0.2
        out, side = heading(a)
        points = [m @ (v * tall) for v in (Vector((0, 0, 0.03)), out * 0.2 + Vector((0, 0, -0.03)), out * 0.34 + Vector((0, 0, -0.24 - 0.05 * (i % 2))))]
        parts.append(blade(points, m.to_3x3() @ side, tall * 0.2, (P["deep"], P["mint"]), shape="pointed", count=3, ridge=tall * 0.012))
    return parts


def bell_flower():
    """Idea: a street lamp grown by nature: tall crook, one huge bell, a smaller one lower on the other side, one bud."""
    green = (P["deep"], P["forest"], P["mint"])
    main = [(0, 0, SUNK - 0.2, 1.0), (-1.6, 0, 6, 0.78), (-3.0, 0, 13, 0.66), (-1.9, 0, 19.5, 0.56), (1.4, 0, 23.1, 0.48), (4.8, 0, 22.2, 0.4), (5.9, 0, 19.9, 0.34)]
    parts = [stem(main, green, sides=10, steps=4)]
    parts.append(stem([(-2.9, 0, 11.5, 0.5), (-4.6, -0.6, 14.6, 0.4), (-7.2, -1.2, 15.2, 0.32), (-8.0, -1.4, 13.6, 0.26)], (P["forest"], P["mint"]), sides=7, steps=3))
    parts.append(stem([(-2.2, 0, 18.5, 0.36), (-4.4, 0.8, 21.2, 0.26), (-6.2, 1.2, 21.0, 0.2)], (P["forest"], P["mint"]), sides=6, steps=3))
    parts += bell((5.95, 0, 20.0), 10.6, (-0.14, 0.05))
    parts += bell((-8.0, -1.4, 13.7), 5.8, (0.16, 0.08), sides=30, lobes=5)
    parts.append(lathe([(0, 0.5), (0.5, 0.1), (0.85, -0.8), (0.7, -1.7), (0, -2.8)], 10, lambda t, i, a: ramp((P["mint"], P["lilac"], P["pink"]), i / 4), matrix=Matrix.Translation((-6.4, 1.2, 20.8)) @ Matrix.Rotation(0.5, 4, "Y")))
    for a, long, high, wide in ((0.35, 8.6, 6.4, 3.3), (2.7, 7.6, 7.4, 3.0), (4.4, 7.8, 4.4, 3.4), (5.6, 5.4, 3.0, 2.6), (1.5, 6.6, 5.0, 2.9)):
        parts.append(sprout((0, 0, SUNK), a, [(0.3, 0), (long * 0.3, high * 0.72), (long * 0.68, high), (long, high * 0.55)], wide, green, sway=0.8, shape="spear", count=9, ridge=0.16, cup=0.3, thin=False, rib=(P["mint"], P["cream"])))
    return whole(parts, "BellFlower", reach=4, shade=0.7, light=0.16, ground=0.2)


def crozier(at, a, tall, big, turns, thick, leaflets, tones, lean=0.16):
    """One rolled-up fern frond with a double comb of leaflets along its back."""
    out, side = heading(a)
    at = Vector(at)
    centre = at + out * (tall * lean + big) + Vector((0, 0, tall - big))
    points = [at + Vector((0, 0, SUNK)), at - out * tall * 0.05 + Vector((0, 0, tall * 0.28)), at + Vector((0, 0, tall * 0.56))]
    total = turns * TAU
    n = int(turns * 12)
    for i in range(n + 1):
        t = i / n
        ang = math.pi - t * total
        r = big * (1 - t) ** 0.8 * 0.94 + big * 0.06
        points.append(centre + out * math.cos(ang) * r + Vector((0, 0, math.sin(ang) * r)))
    steps = 40
    path = even(points, steps)
    parts = [k.tube([(*p, thick * (1 - 0.66 * (i / steps) ** 0.8)) for i, p in enumerate(path)], tones[0], sides=6, steps=1)]
    k._paint(parts[0], [ramp(tones, min(j // 6 / steps, 1)) for j in range(len(parts[0].data.vertices))])
    parts.append(k.blob(path[-1], (thick * 1.5,) * 3, P["berry"], detail=2))
    for i in range(leaflets):
        t = 0.2 + 0.62 * i / leaflets
        q = t * steps
        p = path[int(q)].lerp(path[int(q) + 1], q % 1)
        ahead = (path[int(q) + 1] - path[int(q) - 1]).normalized()
        back = side.cross(ahead)
        if back.dot(p - centre) < 0:
            back = -back
        long = tall * 0.17 * math.sin(math.pi * min(max((t - 0.12) / 0.76, 0.05), 0.95)) ** 0.7
        for s in (-1, 1):
            way = (back * 0.55 + side * s).normalized()
            tip = p + way * long + ahead * long * 0.55
            parts.append(blade([p, p + way * long * 0.55 + ahead * long * 0.12, tip], ahead, long * 0.5, (P["deep"], P["forest"], P["mint"]), shape="spoon", count=2, ridge=long * 0.06))
    return parts


def fern():
    """Idea: three snail shells on stalks, tall, middle and small like a family, over a skirt of open fronds."""
    tones = (P["violet"], P["lilac"], P["pink"], P["blush"])
    parts = crozier((0, 0.3, 0), 0.25, 14.8, 3.0, 1.75, 0.72, 19, tones, lean=0.1)
    parts += crozier((-0.9, -0.5, 0), 3.5, 11, 2.2, 1.6, 0.55, 13, tones, lean=0.14)
    parts += crozier((0.5, -1.0, 0), 5.3, 6.6, 1.35, 1.5, 0.38, 8, tones, lean=0.25)
    for a, long, high in ((1.9, 7.5, 5.0), (4.3, 6.5, 3.4), (0.1, 6.8, 3.0), (2.9, 5.6, 2.4)):
        out, side = heading(a)
        spine = even([out * 0.3 + Vector((0, 0, SUNK)), out * long * 0.4 + Vector((0, 0, high)), out * long * 0.8 + Vector((0, 0, high * 0.86)), out * long + Vector((0, 0, high * 0.35))], 10)
        parts.append(k.tube([(*p, 0.2 * (1 - 0.07 * i)) for i, p in enumerate(spine)], P["lilac"], sides=4, steps=1))
        for i in range(3, 10):
            ahead = (spine[i] - spine[i - 1]).normalized()
            size = 2.1 * math.sin(math.pi * (i - 1.5) / 10) ** 0.8
            for s in (-1, 1):
                parts.append(blade([spine[i], spine[i] + side * s * size * 0.6 + ahead * size * 0.2 + Vector((0, 0, 0.1)), spine[i] + side * s * size + ahead * size * 0.6 - Vector((0, 0, size * 0.25))], ahead, size * 0.46, (P["deep"], P["forest"], P["mint"]), shape="spoon", count=2, ridge=0.08))
    return whole(parts, "Fern", reach=3, shade=0.7, light=0.18, ground=0.25)


def big_leaf(at, a, long, wide, tilt, droop, tones, veins=6, thick=0.28):
    """Heart leaf one can stand on: quilted between the veins, crisp midrib, light border, only the end hangs."""
    out, side = heading(a)
    at = Vector(at)
    rows = veins * 2 + 1
    across = [-1, -0.9, -0.5, -0.055, 0.055, 0.5, 0.9, 1]
    m = len(across)
    dots, where = [], []
    for level in (1, -1):
        for i in range(rows + 1):
            t = i / rows
            w = wide / 2 * (0.62 + 0.38 * math.sin(math.pi / 2 * min(t / 0.3, 1))) * (1 if t < 0.3 else max(1 - ((t - 0.3) / 0.7) ** 2.1, 0))
            for v in across:
                along = (t - 0.18) * long + (-0.62 + 1.25 * t) * w * abs(v) ** 1.3
                far = along / long
                z = tilt * along - droop * max(far - 0.3, 0) ** 2 * long - 0.05 * wide * abs(v) ** 2 + 0.09 * wide * abs(v) * (1 - t**2) * min(0.4 + t * 5, 1)
                puff = 0.018 * wide * (1 if i % 2 else -1) * (1 - abs(abs(v) * 2 - 1)) if 0 < i < rows else 0
                edge = (1 - v**4) if 0 < i < rows else 0
                dots.append(at + out * along + side * v * w + Vector((0, 0, z + puff + level * thick * edge)))
                where.append((t, v, i))
    faces, n = [], (rows + 1) * m
    for i in range(rows):
        for j in range(m - 1):
            b = i * m + j
            tag = 1 if j == 3 else 2 if j in (0, m - 2) else 0
            faces.append(((b, b + 1, b + m + 1, b + m), tag))
            faces.append(((n + b, n + b + m, n + b + m + 1, n + b + 1), 3))

    def color(tag, i):
        t, v, row = where[i]
        if tag == 1:
            return ramp((P["berry"], P["pink"], P["blush"]), t)
        if tag == 2:
            return tones[2]
        if tag == 3:
            return tones[3]
        return tones[1] if row % 2 else k.mix(tones[0], P["ink"], 0.12)

    return build(dots, faces, color, "BigLeaf")


def leaf_plant():
    """Idea: a spiral stair of hearts. Five leaves, each a jump higher than the last, on pink stalks."""
    tones = (P["deep"], P["forest"], P["mint"], k.mix(P["deep"], P["violet"], 0.35))
    parts = []
    stairs = ((3.75, 4.6, 3.6, 11.0), (5.2, 7.6, 3.8, 11.5), (0.35, 10.8, 3.7, 11.5), (1.9, 13.8, 3.2, 10.5), (3.35, 16.9, 2.3, 9.4))
    for i, (a, high, far, long) in enumerate(stairs):
        out, side = heading(a)
        foot = out * 0.9
        at = out * far + Vector((0, 0, high))
        r = 0.62 - 0.05 * i
        points = [(*(foot + Vector((0, 0, SUNK - 0.2))), r * 1.35), (*(out * 0.45 + side * 0.5 + Vector((0, 0, high * 0.45))), r), (*(out * far * 0.45 + Vector((0, 0, high * 0.86))), r * 0.85), (*(at - Vector((0, 0, 0.1))), r * 0.75)]
        parts.append(tint(k.tube(points, P["berry"], sides=8, steps=4), lambda p, high=high: ramp((P["raspberry"], P["berry"], P["pink"]), p.z / high)))
        parts.append(big_leaf(at, a, long, long * 0.94, 0.03, 0.42, tones))
    # one leaf still rolled up in the middle, and a cuff of small leaves at the foot
    parts.append(stem([(0, 0, SUNK, 0.5), (0.4, -0.2, 9, 0.42), (0.9, -0.3, 14, 0.62), (1.2, -0.3, 17.4, 0.12)], (P["berry"], P["forest"], P["mint"]), sides=8, steps=4))
    for i in range(6):
        a = i * 1.05 + 0.5
        parts.append(sprout((0, 0, SUNK), a, [(0.5, 0), (1.7, 1.7), (3.4 + (i % 2), 1.9 - 0.4 * (i % 3))], 1.7, (P["deep"], P["forest"], P["mint"]), count=4, ridge=0.2))
    return whole(parts, "LeafPlant", reach=5, shade=0.75, light=0.14, ground=0.2, mottled=0.02)


# ---------------------------------------------------------------- ground cover


def grass_soft():
    """Fountain of slim blades, all combed a little to one side."""
    rng = random.Random(2)
    parts = []
    for i in range(18):
        a = i * 2.4
        ring = (i / 18) ** 0.7
        tall = 3.4 - 1.7 * ring + rng.uniform(-0.3, 0.3)
        out = 0.35 + 1.15 * ring
        at = (math.cos(a) * 0.24 * ring, math.sin(a) * 0.24 * ring, SUNK)
        tone = (P["deep"], P["mint"], k.mix(P["mint"], P["cream"], 0.6)) if i % 3 == 0 else (P["deep"], P["forest"], P["mint"])
        parts.append(sprout(at, a, [(0, 0), (out * 0.2, tall * 0.5), (out * 0.62, tall * 0.88), (out * 1.25, tall * 0.94)], 0.42, tone, sway=0.45, shape="grass", count=4, ridge=0.07))
    return whole(parts, "GrassSoft", reach=1.0, shade=0.55, light=0.14, ground=0.3)


def grass_broad():
    """Few broad ribbon leaves in an open rosette, light ones lying over dark ones."""
    parts = []
    for i in range(12):
        a = i * 2.4 + 0.4
        inner = i < 5
        tall = (2.7 - i * 0.12) if inner else 1.75 - (i - 5) * 0.1
        out = (0.6 + i * 0.1) if inner else 1.45 + (i % 3) * 0.2
        profile = [(0.05, 0), (out * 0.3, tall * 0.62), (out * 0.72, tall), (out * 1.15, tall * 0.82)] if inner else [(0.1, 0), (out * 0.4, tall * 0.8), (out * 0.9, tall * 0.95), (out * 1.25, tall * 0.55)]
        tone = (P["deep"], P["mint"], k.mix(P["mint"], P["cream"], 0.65)) if inner else (P["deep"], P["deep"], P["forest"])
        parts.append(sprout((0, 0, SUNK), a, profile, 0.85 if inner else 1.05, tone, sway=0.25, shape="spear", count=5, ridge=0.12))
    return whole(parts, "GrassBroad", reach=1.0, shade=0.55, light=0.14, ground=0.3)


def grass_plume():
    """Thin stalks with soft drop-shaped plumes over a low tuft."""
    rng = random.Random(7)
    parts = []
    for i in range(13):
        a = i * 2.4
        tall = rng.uniform(1.5, 2.5)
        out = rng.uniform(0.8, 1.7)
        parts.append(sprout((0, 0, SUNK), a, [(0.05, 0), (out * 0.3, tall * 0.65), (out * 0.8, tall), (out * 1.2, tall * 0.85)], 0.36, (P["deep"], P["forest"], P["mint"]), sway=0.3, shape="grass", count=3, ridge=0.07))
    for a, out, tall, size in ((0.3, 0.9, 3.7, 1.0), (2.2, 0.8, 3.0, 0.85), (4.4, 0.9, 2.6, 0.9)):
        o, side = heading(a)
        top = o * out + Vector((0.25, 0, tall))
        lean = o * 0.35 + Vector((0.3, 0, 1.0))
        parts.append(stem([(0, 0, SUNK, 0.07), (*(o * out * 0.35 + Vector((0, 0, tall * 0.6))), 0.06), (*top, 0.05)], (P["forest"], P["mint"]), sides=3, steps=2))
        turn = Vector((0, 0, 1)).rotation_difference(lean).to_matrix().to_4x4()
        parts.append(lathe([(0, -0.15), (0.24, 0.12), (0.27, 0.45), (0.15, 0.95), (0, 1.45)], 7, lambda t, i, b: ramp((P["berry"], P["pink"], P["blush"], P["cream"]), i / 4), warp=lambda b, r, z, i, size=size: (r * size, z * size), matrix=Matrix.Translation(top) @ turn))
    return whole(parts, "GrassPlume", reach=1.0, shade=0.6, light=0.14, ground=0.3)


def daisy(at, r, petals, tones, heart, tilt, turn=0.0):
    """Open flower: crisp overlapping petals round a domed heart, facing up and a little to the side."""
    out, side = heading(turn)
    normal = (Vector((0, 0, 1)) + out * tilt).normalized()
    x = side
    y = normal.cross(x)
    parts = []
    for i in range(petals):
        a = i / petals * TAU + 0.2
        way, over = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
        size = r * (1 + 0.1 * math.sin(i * 2.4))
        points = [Vector(at) + way * r * 0.12, Vector(at) + way * size * 0.6 + normal * r * 0.16, Vector(at) + way * size + normal * r * (0.02 - 0.1 * (i % 2))]
        parts.append(blade(points, over, r * TAU / petals * 0.86, tones, shape="spoon", count=2, ridge=r * 0.06))
    m = Matrix.Translation(at) @ Vector((0, 0, 1)).rotation_difference(normal).to_matrix().to_4x4()
    parts.append(lathe([(0, 0.27 * r), (0.2 * r, 0.2 * r), (0.31 * r, 0.03 * r), (0, -0.12 * r)], 7, lambda t, i, b: heart[0] if i < 2 else heart[1], matrix=m))
    return parts


def flower_daisy():
    parts = []
    for a, out, tall, r, petals in ((4.4, 0.7, 3.2, 1.05, 7), (0.5, 0.95, 2.3, 0.85, 6), (2.6, 0.9, 1.6, 0.72, 5)):
        o, _ = heading(a)
        top = o * out + Vector((0, 0, tall))
        parts.append(stem([(0, 0, SUNK, 0.1), (*(o * out * 0.3 + Vector((0, 0, tall * 0.55))), 0.08), (*top, 0.07)], (P["deep"], P["forest"]), sides=3, steps=2))
        parts += daisy(top, r, petals, (P["raspberry"], P["pink"], P["blush"]), (P["cream"], k.mix(P["cream"], P["coral"], 0.6)), 0.5, a)
    for i in range(4):
        parts.append(sprout((0, 0, SUNK), i * 1.6 + 0.8, [(0.1, 0), (0.7, 0.85), (1.5, 0.55 + 0.2 * (i % 2))], 0.66, (P["deep"], P["forest"], P["mint"]), count=3, ridge=0.08))
    return whole(parts, "FlowerDaisy", reach=0.9, shade=0.55, light=0.12, ground=0.25)


def flower_tulip():
    """Closed cups with three pointed petals over broad upright leaves."""
    parts = []
    for a, out, tall, size, tone in ((3.6, 0.35, 3.5, 1.0, 0), (5.3, 0.95, 2.6, 0.88, 1), (0.9, 0.95, 2.1, 0.8, 0)):
        o, _ = heading(a)
        top = o * out + Vector((0, 0, tall - 1.0))
        warm = ((P["raspberry"], P["coral"], P["blush"]), (P["berry"], P["blush"], P["cream"]))[tone]
        parts.append(stem([(0, 0, SUNK, 0.1), (*(o * out * 0.4 + Vector((0, 0, tall * 0.35))), 0.09), (*top, 0.08)], (P["deep"], P["mint"]), sides=4, steps=2))

        def warp(b, r, z, i, size=size):
            saw = abs((b / TAU * 3) % 1 - 0.5) * 2
            up = {3: 0.32, 4: 0.3}.get(i, 0) * saw
            return r * size * (1 + 0.1 * (saw - 0.5)), (z + up) * size

        cup = [(0, -0.05), (0.36, 0.12), (0.47, 0.5), (0.36, 0.95), (0.29, 0.93), (0, 0.4)]
        parts.append(lathe(cup, 12, lambda t, i, b, warm=warm: P["raspberry"] if t else ramp(warm, i / 3), warp=warp, tags=[0, 0, 0, 1, 1], matrix=Matrix.Translation(top) @ Matrix.Rotation(0.2, 4, Vector((-o.y, o.x, 0)))))
    for a, out, tall in ((0.0, 1.15, 1.9), (2.1, 1.0, 2.2), (4.3, 1.2, 1.7), (5.9, 1.5, 1.2), (3.1, 1.5, 1.1)):
        parts.append(sprout((0, 0, SUNK), a, [(0.1, 0), (out * 0.4, tall * 0.65), (out, tall)], 0.78, (P["deep"], P["forest"], P["mint"]), sway=0.3, shape="spear", count=3, ridge=0.12))
    return whole(parts, "FlowerTulip", reach=0.9, shade=0.55, light=0.12, ground=0.25)


def flower_spire():
    """Lupins: pointed towers of scalloped little cups, deep violet below and cream on top."""
    parts = []
    for a, out, low, tall, rows in ((1.2, 0.3, 1.0, 3.1, 5), (3.7, 0.95, 0.75, 2.2, 4), (5.6, 1.05, 0.6, 1.5, 3)):
        o, _ = heading(a)
        lean = Matrix.Translation(o * out + Vector((0, 0, low))) @ Matrix.Rotation(0.1, 4, Vector((-o.y, o.x, 0)))
        parts.append(k.tube([(o.x * 0.1, o.y * 0.1, SUNK, 0.1), (o.x * out, o.y * out, low + 0.2, 0.1)], P["forest"], sides=4, steps=1))
        step = tall / rows
        for r in range(rows):
            t = r / rows
            wide = 0.66 * (1 - t * 0.62)

            def warp(b, rr, z, i, r=r, step=step):
                saw = abs(((b + r * 0.8) / TAU * 4) % 1 - 0.5) * 2
                return (rr * (0.88 + 0.24 * saw), z + (step * 0.42 * saw if i == 2 else 0))

            dark = ramp((k.mix(P["violet"], P["ink"], 0.25), P["violet"], P["lilac"]), t)
            light = ramp((P["lilac"], P["blush"], P["cream"]), t)
            cup = [(0, -step * 0.3), (wide * 0.92, step * 0.12), (wide, step * 0.8), (0, step * 1.05)]
            parts.append(lathe(cup, 8, lambda tag, i, b, dark=dark, light=light: k.mix(dark, P["ink"], 0.25) if tag else ramp((dark, dark, light), i / 2), warp=warp, tags=[0, 0, 1], matrix=lean @ Matrix.Translation((0, 0, step * r))))
        parts.append(lathe([(0, tall * 1.22), (0.17, tall * 0.98), (0, tall * 0.85)], 4, lambda t, i, b: P["cream"], matrix=lean))
    for i in range(4):
        parts.append(sprout((0, 0, SUNK), i * 1.6 + 0.5, [(0.1, 0), (0.7, 0.85), (1.6, 0.6)], 0.7, (P["deep"], P["forest"], P["mint"]), shape="pointed", count=2, ridge=0.1))
    return whole(parts, "FlowerSpire", reach=0.7, shade=0.5, light=0.08, ground=0.2)


def bush_leafy():
    """Two leaning heads of overlapping leaves, laid like roof tiles, two open blossoms."""
    rng = random.Random(3)
    parts = []
    heads = (((-0.75, 0.1, 0.35), 2.15, 1.45, ((0.1, 5), (0.42, 6), (0.9, 7), (1.38, 7))), ((1.75, -0.55, 0.15), 1.45, 1.25, ((0.12, 4), (0.62, 5), (1.3, 5))))
    for head, ((x, y, z), r, high, rows) in enumerate(heads):
        def on(polar, a, far, x=x, y=y, z=z, r=r, high=high):
            return Vector((x + math.cos(a) * math.sin(polar) * r * far, y + math.sin(a) * math.sin(polar) * r * far, z + math.cos(polar) * r * high * far))

        parts.append(lathe([(0, r * high * 0.86), (r * 0.62, r * high * 0.55), (r * 0.84, 0), (r * 0.6, -0.6)], 8, lambda t, i, a: P["deep"], matrix=Matrix.Translation((x, y, z))))
        for ring, (polar, count) in enumerate(rows):
            for i in range(count):
                a = i / count * TAU + ring * 0.42 + rng.uniform(-0.1, 0.1)
                grow = rng.uniform(0.92, 1.12)
                _, side = heading(a)
                end = min(polar + 0.72 * grow, 1.95)
                points = [on(polar - 0.05, a, 0.8), on((polar + end) / 2, a, 1.06), on(end, a + 0.06, 1.2 if ring else 1.1)]
                wide = 1.5 * r * max(math.sin((polar + end) / 2), 0.4) * TAU / count
                light = k.mix(P["mint"], P["cream"], 0.45) if ring == 0 else P["mint"]
                parts.append(blade(points, side, min(wide, r * 0.95), (P["deep"], P["forest"] if (i + ring) % 3 else P["mint"], light), shape="pointed", count=3, ridge=0.12))
    for at, a in (((-1.45, -2.05, 2.35), 4.35), ((2.4, -1.75, 1.45), 5.2)):
        parts += daisy(at, 0.78, 5, (P["raspberry"], P["pink"], P["blush"]), (P["cream"], P["coral"]), 1.3, a)
    return whole(parts, "BushLeafy", reach=1.2, shade=0.6, light=0.14, ground=0.3)


def bush_berry():
    """Shaggy violet mop: long leaves fall from a crooked parting, berry bunches peep out."""
    rng = random.Random(6)
    tones = ((k.mix(P["violet"], P["ink"], 0.35), P["violet"], P["lilac"]), (P["violet"], P["lilac"], P["cream"]), (P["violet"], P["violet"], k.mix(P["lilac"], P["pink"], 0.5)))
    parts = [lathe([(0, 2.2), (1.2, 1.6), (1.75, 0.5), (1.6, SUNK)], 7, lambda t, i, a: k.mix(P["violet"], P["ink"], 0.4))]
    for layer, (count, far, top, low, wide) in enumerate(((13, 2.5, 2.3, -0.25, 2.0), (8, 2.35, 2.95, 0.9, 2.1), (6, 1.6, 3.35, 2.05, 1.5))):
        for i in range(count):
            a = i / count * TAU + layer * 0.5 + rng.uniform(-0.14, 0.14)
            r = far * rng.uniform(0.9, 1.12) * (1 + 0.18 * math.cos(a))
            end = low + rng.uniform(-0.1, 0.35)
            parts.append(sprout((0.15 * layer, 0, 0), a, [(0.1, top - 0.5), (r * 0.5, top + 0.05), (r * 0.96, (top + end) / 2 + 0.45), (r * 1.06, end)], wide, tones[layer if layer != 1 else 2 - i % 2], sway=rng.uniform(-0.4, 0.4), shape="lock", count=4 if layer else 3, ridge=0.16))
    for x, y, z in ((-1.25, -2.5, 1.35), (2.55, -2.2, 1.4)):
        for i, (dx, dz) in enumerate(((-0.24, 0.12), (0.24, 0.16), (0.02, -0.25))):
            parts.append(bead((x + dx, y - 0.06 * i, z + dz), 0.32, P["raspberry"], sides=8, light=P["coral"], rings=3))
    return whole(parts, "BushBerry", reach=1.2, shade=0.6, light=0.14, ground=0.25)


def mushrooms_tiny():
    """A family leaning away from each other: one tall, one fat, two children."""
    parts = []
    for (x, y), tall, wide, bend, tone, dots in (((0, 0.2), 2.7, 2.0, 0.25, "coral", ((4.4, 0.45, 0.32), (0.2, 0.5, 0.24), (2.6, 0.55, 0.26))), ((-1.0, -0.3), 1.5, 1.7, -0.25, "lilac", ((4.9, 0.4, 0.3),)), ((0.75, -0.75), 1.1, 1.0, 0.15, "coral", ((4.6, 0.4, 0.3),)), ((-0.3, -1.1), 0.75, 0.75, -0.05, "lilac", ())):
        r, rim = wide / 2, tall * 0.62
        dark = {"coral": P["raspberry"], "lilac": P["violet"]}[tone]
        m = Matrix.Translation((x + bend, y, rim)) @ Matrix.Rotation(bend * 0.9, 4, "Y") @ Matrix.Rotation(0.1, 4, "X")
        d = tall - rim
        n = 11 if tall > 1.3 else 8
        cap = lathe([(0, d), (r * 0.5, d * 0.86), (r * 0.88, d * 0.42), (r, -0.02), (0, d * 0.12)], n, lambda tag, i, a, tone=tone, dark=dark: ramp((P["berry"], P["blush"]), i - 3) if tag else ramp((P[tone], P[tone], dark), i / 3), tags=[0, 0, 0, 1], matrix=m)
        parts.append(cap)
        parts.append(stem([(x, y, SUNK, tall * 0.13 + 0.05), (x - bend * 0.2, y, tall * 0.25, tall * 0.09 + 0.04), (x + bend, y, rim + 0.1 * d, tall * 0.07 + 0.03)], CREAM_LEG, sides=5, steps=1))
        parts += spots(cap, [(x + bend + math.cos(a) * q * r, y + math.sin(a) * q * r, size * r) for a, q, size in dots], P["cream"], lift=0.035, sides=7, rings=((0, 1.0), (0.8, 0.8), (1.0, -0.5)))
    return whole(parts, "MushroomsTiny", reach=0.8, shade=0.6, light=0.14, ground=0.2)


def reeds():
    """Shore reeds: sword blades in a tight stand, three velvet heads, one blade broken over."""
    rng = random.Random(8)
    parts = []
    for i in range(11):
        a = i * 2.4
        tall = rng.uniform(3.6, 6.4)
        out = rng.uniform(0.5, 1.5)
        at = (math.cos(a) * 0.45, math.sin(a) * 0.4, SUNK)
        parts.append(sprout(at, a, [(0, 0), (out * 0.25, tall * 0.55), (out, tall)], 0.44, (P["deep"], P["forest"], P["mint"]), sway=0.4, shape="spear", count=3, ridge=0.08))
    parts.append(sprout((0.4, -0.3, SUNK), 5.6, [(0, 0), (0.5, 3.4), (1.0, 4.0), (2.3, 2.3)], 0.42, (P["deep"], P["forest"], P["mint"]), shape="spear", count=5, ridge=0.08))
    for (x, y), tall, lean in (((0.1, 0.1), 7.2, 0.35), ((-0.7, -0.2), 5.9, -0.45), ((0.7, -0.4), 5.0, 0.6)):
        top = Vector((x + lean, y, tall))
        d = (top - Vector((x + lean * 0.4, y, tall * 0.5))).normalized()
        parts.append(stem([(x, y, SUNK, 0.09), (x + lean * 0.35, y, tall * 0.5, 0.08), (*top, 0.04)], (P["forest"], P["mint"], P["cream"]), sides=4, steps=1))
        m = Matrix.Translation(top - d * 1.75) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
        parts.append(lathe([(0, -0.1), (0.25, 0.08), (0.29, 0.6), (0.24, 1.1), (0, 1.3)], 7, lambda t, i, b: ramp((P["bark_dark"], P["raspberry"], P["berry"]), i / 4), matrix=m))
    return whole(parts, "Reeds", reach=1.6, shade=0.6, light=0.12, ground=0.3)


def clover():
    """Low cushion of overlapping cloverleaves, each three hearts with a pale chevron. One of them has four. One blossom."""
    rng = random.Random(10)
    parts = []
    places = ((0.05, 0, 1.0, 0.82, 4), (0.95, 0.4, 0.8, 0.72, 3), (-0.9, 0.5, 0.85, 0.74, 3), (0.5, -0.9, 0.7, 0.72, 3), (-0.75, -0.75, 0.6, 0.7, 3), (0.15, 1.2, 0.62, 0.66, 3), (1.6, -0.45, 0.42, 0.6, 3), (-1.7, -0.15, 0.42, 0.6, 3), (1.35, 1.15, 0.36, 0.5, 3), (-0.3, -1.6, 0.34, 0.52, 3))
    for index, (x, y, z, r, count) in enumerate(places):
        parts.append(k.tube([(x * 0.85, y * 0.85, SUNK, 0.05), (x, y, z, 0.04)], P["deep"], sides=3, steps=1))
        spin = rng.uniform(0, 2)
        for i in range(count):
            o, s = heading(i / count * TAU + spin)
            wide = r * (0.68 if count == 3 else 0.54)
            tilt = Vector((x, y, 0)) * -0.22  # the cushion falls off to its edge
            flat = [(0, 0, 0), (0.55, -0.74, 0.8), (0.95, -0.86, 0.5), (1.14, -0.45, 0.5), (0.97, 0, 0.1), (1.14, 0.45, 0.5), (0.95, 0.86, 0.5), (0.55, 0.74, 0.8), (0.5, 0, 0.3)]
            dots = []
            for q, v, h in flat:
                off = o * q * r + s * v * wide
                dots.append(Vector((x, y, z + h * 0.2 * r + off.dot(tilt))) + off)
            faces = [((0, 1, 8), 1), ((0, 8, 7), 1), ((8, 1, 2), 0), ((8, 2, 3), 0), ((8, 3, 4), 0), ((8, 4, 5), 0), ((8, 5, 6), 0), ((8, 6, 7), 0)]
            lit = k.mix(P["deep"], P["mint"], (0.95, 0.55, 0.75)[index % 3])
            parts.append(build(dots, faces, lambda tag, j, lit=lit: k.mix(P["mint"], P["cream"], 0.75) if tag else k.mix(lit, P["deep"], 0.35) if j == 8 else lit, "Clover", upward=True))
    top = Vector((-0.45, -0.45, 1.5))
    parts.append(k.tube([(-0.3, -0.3, SUNK, 0.05), (*top, 0.05)], P["forest"], sides=3, steps=1))
    for r, (count, far, high) in enumerate(((6, 0.42, 0.3), (5, 0.24, 0.55))):
        for i in range(count):
            parts.append(sprout(top, i / count * TAU + r * 0.5, [(0.02, -0.02 + r * 0.1), (far, high * 0.4), (far * 0.85, high + 0.12)], 0.42, ((P["raspberry"], P["pink"]), (P["berry"], P["cream"]))[r], shape="pointed", count=2, ridge=0.07))
    return whole(parts, "Clover", reach=0.6, shade=0.5, light=0.1, ground=0.25)


def lily_pad():
    """Large notched pad with a turned-up rim, a small one half under it, a lotus sitting off the middle."""
    parts = []

    def pad(x, y, z, r, spin, sides, tilt):
        rings = ((0, 0.0), (0.42, 0.02), (0.86, 0.05), (1.0, 0.3))
        dots = []
        for level in (0, 1):
            for q, h in rings:
                for j in range(sides + 1):
                    a = spin + 0.2 + (TAU - 0.4) * j / sides
                    rr = q * r * (1 + 0.035 * math.sin(3 * a + spin) * q)
                    at = Vector((math.cos(a) * rr, math.sin(a) * rr, h * (0.8 + 0.35 * math.sin(2 * a + spin)) - (0.14 * (1 if q < 1 else 0) if level else 0) + q * tilt * math.cos(a) * r))
                    dots.append(Vector((x, y, z)) + at)
        faces, m = [], sides + 1
        n = len(rings) * m
        for i in range(3):
            for j in range(sides):
                b = i * m + j
                tag = 1 if i == 2 else 0
                faces.append(((b, b + 1, b + m + 1, b + m), tag))
                if i == 2:
                    faces.append(((n + b, n + b + m, n + b + m + 1, n + b + 1), 2))
            faces.append(((i * m, i * m + m, n + i * m + m, n + i * m), 2))
            faces.append(((i * m + sides, n + i * m + sides, n + i * m + m + sides, i * m + m + sides), 2))

        def color(tag, i):
            j = i % n % m
            ring = i % n // m
            if tag == 1:
                return k.mix(P["mint"], P["cream"], 0.3) if ring == 2 else P["pink"]
            if tag == 2:
                return P["berry"]
            return k.mix(P["deep"], P["forest"], 0.3) if j % 2 and ring else P["forest"]

        return build(dots, faces, color, "Pad")

    parts.append(pad(0, 0, 0.12, 3.1, 0.9, 19, 0.0))
    parts.append(pad(-3.1, -1.9, 0.02, 1.35, 3.6, 11, 0.03))
    centre = Vector((-0.5, 0.35, 0.15))
    for ring, (count, r, h, wide, tone) in enumerate(((8, 1.45, 0.75, 0.95, (P["raspberry"], P["pink"], P["blush"])), (6, 0.95, 1.25, 0.85, (P["berry"], P["blush"], P["cream"])))):
        for i in range(count):
            a = i / count * TAU + ring * 0.4
            parts.append(sprout(centre, a, [(0.1, 0.05 + 0.1 * ring), (r * 0.75, h * 0.4), (r, h)], wide, tone, shape="pointed", count=3, ridge=0.1))
    parts.append(lathe([(0, 0.75), (0.3, 0.68), (0.36, 0.4), (0, 0.2)], 8, lambda t, i, b: P["cream"] if i < 2 else P["coral"], matrix=Matrix.Translation(centre)))
    parts.append(k.tube([(0, 0, SUNK, 0.12), (0, 0, 0.1, 0.12)], P["forest"], sides=3, steps=1))
    return whole(parts, "LilyPad", reach=1.0, shade=0.5, light=0.1, ground=0.0)


MODELS = {
    "willow": willow, "lollipop_tree": lollipop, "coral_tree": coral_tree, "hero_tree": hero_tree,
    "mushroom_big": mushroom_big, "mushroom_small": mushroom_small, "bell_flower": bell_flower, "fern": fern, "leaf_plant": leaf_plant,
    "grass_soft": grass_soft, "grass_broad": grass_broad, "grass_plume": grass_plume,
    "flower_daisy": flower_daisy, "flower_tulip": flower_tulip, "flower_spire": flower_spire,
    "bush_leafy": bush_leafy, "bush_berry": bush_berry, "mushrooms_tiny": mushrooms_tiny, "reeds": reeds, "clover": clover, "lily_pad": lily_pad,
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
