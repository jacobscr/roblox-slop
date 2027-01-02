"""blender -b --factory-startup --python tools/model/outpost.py -- OUT_DIR [models]

Explorers' outpost and lander on an alien highland (docs/STIL.md version 2, tools/model/STILPROBE.md). Every object has a purpose
and signs of use: machines are exactly symmetric, wear and later additions break it.

A builder collects parts with a material each. `done` shades all of them together and splits them again, so MODELS holds one mesh
per Roblox material, `<model>_<material>`, all with the same origin. Front is -Y, ground is z = 0.
"""
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import kit as k

mix, rgb, TAU = k.mix, k.rgb, math.tau
C = {
    "rock_light": rgb(186, 158, 122), "rock": rgb(146, 120, 94), "rock_dark": rgb(88, 78, 74), "earth": rgb(104, 82, 62),
    "bark": rgb(98, 80, 66), "bark_dark": rgb(58, 48, 46), "metal": rgb(188, 184, 172), "metal_dark": rgb(66, 70, 74),
    "paint": rgb(200, 106, 52), "canvas": rgb(172, 152, 114), "glow": rgb(96, 240, 220), "lamp": rgb(255, 190, 112),
    "teal_deep": rgb(30, 70, 74), "soot": rgb(38, 35, 35), "olive": rgb(122, 130, 68), "teal": rgb(50, 108, 100),
}
C["steel"] = mix(C["metal"], C["metal_dark"], 0.5)
C["wood"] = mix(C["bark"], C["canvas"], 0.35)
C["rope"] = mix(C["canvas"], C["bark"], 0.35)
C["rust"] = mix(C["paint"], C["bark_dark"], 0.55)
C["rubber"] = mix(C["metal_dark"], C["soot"], 0.6)
METAL, WOOD, FABRIC, GLOW, STONE = "metal", "wood", "fabric", "glow", "stone"
ROBLOX = {METAL: "Metal", WOOD: "Wood", FABRIC: "Fabric", GLOW: "Neon", STONE: "Slate"}


# ---------------------------------------------------------------- helpers

def tint(color, rng, amount=0.05):
    t = rng.uniform(-amount, amount)
    return mix(color, (1, 0.98, 0.93), t) if t > 0 else mix(color, (0.12, 0.1, 0.1), -t)


def worn(color):
    """Edge of a used piece: a little lighter and dustier than its face."""
    return mix(color, C["metal"], 0.28) if sum(color) < 1.6 else mix(color, (1, 0.97, 0.9), 0.35)


def flat(items):
    out = []
    for item in items if isinstance(items, (list, tuple)) else [items]:
        out += flat(item) if isinstance(item, (list, tuple)) else [item]
    return out


def matrix(at=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0):
    r = math.radians
    return Matrix.Translation(at) @ Matrix.Rotation(r(yaw), 4, "Z") @ Matrix.Rotation(r(pitch), 4, "X") @ Matrix.Rotation(r(roll), 4, "Y")


def put(objects, at=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0):
    objects = flat(objects)
    for ob in objects:
        ob.data.transform(matrix(at, yaw, pitch, roll))
    return objects


def warp(objects, f):
    objects = flat(objects)
    for ob in objects:
        for v in ob.data.vertices:
            v.co = f(v.co.copy())
        ob.data.update()
    return objects


def mat(material, objects):
    objects = flat(objects)
    for ob in objects:
        ob["mat"] = material
    return objects


def make(verts, faces, color, colors=None, face_out=None, name="Piece"):
    """`face_out`: open shells turn so that most of their area looks this way; closed ones find it themselves."""
    bm = bmesh.new()
    points = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([points[i] for i in f])
    if face_out is None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    else:
        bm.normal_update()
        if sum(f.normal.dot(Vector(face_out)) * f.calc_area() for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ob = k._object(name, bm, color)
    if colors:
        k._paint(ob, colors)
    return ob


def recolor(objects, f):
    """f(position, colour) -> colour, for every point."""
    objects = flat(objects)
    for ob in objects:
        layer = ob.data.color_attributes.get("Col")
        old = [tuple(d.color[:3]) for d in layer.data] if layer else [tuple(ob["color"])] * len(ob.data.vertices)
        k._paint(ob, [f(v.co, c) for v, c in zip(ob.data.vertices, old)])
    return objects


def dust(objects, low, high, color="earth", amount=0.55):
    """Dirt that climbs up from the ground, uneven."""
    def f(p, c):
        t = 1 - (p.z - low) / (high - low) + noise.noise(p * 0.7) * 0.5
        return mix(c, C[color], amount * min(max(t, 0), 1))
    return recolor(objects, f)


def box(at, size, color, turn=(0, 0, 0), bevel=None, crook=0.0, taper=1.0, edge=False, cuts=0, seed=0):
    """Block with broken edges. `edge` adds a worn, lighter rim on every face; `crook` is for wood and stone only."""
    rng = random.Random(seed * 31 + round(at[0] * 13 + at[1] * 7 + at[2] * 5))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    small = min(size)
    for v in bm.verts:
        s = taper if v.co.z > 0 else 1
        v.co = Vector((v.co.x * size[0] * s, v.co.y * size[1] * s, v.co.z * size[2]))
        if crook:
            v.co += Vector([rng.uniform(-crook, crook) * min(small * 1.4, d) for d in size])
    offset = small * 0.08 if bevel is None else bevel
    if max(size) < 1 or small < 0.35 and offset < 0.06:
        offset = 0  # nobody sees such a chamfer
    if offset:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=offset, segments=1, affect="EDGES", profile=0.5)
    inner = set()
    if edge:
        sides = sorted(bm.faces, key=lambda f: -f.calc_area())[:6]
        bmesh.ops.inset_individual(bm, faces=sides, thickness=min(small * 0.16, 0.14), use_even_offset=True)
        inner = {v for f in sides for v in f.verts}
    axis = max(range(3), key=lambda i: size[i])
    for i in range(cuts):
        normal = Vector([1 if j == axis else 0 for j in range(3)])
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=normal * size[axis] * ((i + 1) / (cuts + 1) - 0.5), plane_no=normal)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    bm.verts.ensure_lookup_table()
    light = worn(color)
    paints = [color if v in inner else light for v in bm.verts] if edge else None
    r = [math.radians(a) for a in turn]
    bm.transform(Matrix.Translation(at) @ Matrix.Rotation(r[2], 4, "Z") @ Matrix.Rotation(r[1], 4, "Y") @ Matrix.Rotation(r[0], 4, "X"))
    ob = k._object("Box", bm, color)
    if paints:
        k._paint(ob, paints)
    return ob


def along(ob, a, b):
    a, b = Vector(a), Vector(b)
    ob.data.transform(Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return ob


def beam(a, b, width, color, depth=None, **more):
    return along(box((0, 0, 0), (width, depth or width, (Vector(b) - Vector(a)).length), color, **more), a, b)


def rod(a, b, radius, color, sides=6, end=None):
    """Straight round bar with flat ends."""
    a, b = Vector(a), Vector(b)
    h = (b - a).length / 2
    verts = [(math.cos(q / sides * TAU) * r, math.sin(q / sides * TAU) * r, z) for z, r in ((-h, radius), (h, end or radius)) for q in range(sides)]
    faces = [(q, (q + 1) % sides, sides + (q + 1) % sides, sides + q) for q in range(sides)] + [tuple(range(sides))[::-1], tuple(range(sides, 2 * sides))]
    return along(make(verts, faces, color, name="Rod"), a, b)


def lathe(profile, color, sides=12, colors=None, name="Lathe", start=0.0):
    """Turned form around Z, (radius, z) from bottom to top. `colors`: one per ring."""
    verts, faces, paints = [], [], []
    for i, (r, z) in enumerate(profile):
        for s in range(sides):
            a = (s + start) / sides * TAU
            verts.append((math.cos(a) * r, math.sin(a) * r, z))
            paints.append(colors[i] if colors else color)
    for i in range(len(profile) - 1):
        for s in range(sides):
            e = (s + 1) % sides
            faces.append((i * sides + s, i * sides + e, (i + 1) * sides + e, (i + 1) * sides + s))
    bm = bmesh.new()
    layer = bm.verts.layers.float_vector.new("paint")
    points = [bm.verts.new(v) for v in verts]
    for p, c in zip(points, paints):
        p[layer] = c
    for f in faces:
        bm.faces.new([points[i] for i in f])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.verts.index_update()
    kept = [tuple(v[layer]) for v in bm.verts]
    bm.verts.layers.float_vector.remove(layer)
    ob = k._object(name, bm, color)
    k._paint(ob, kept)
    return ob


def panel(points, color, thick=0.12, gap=0.04, bevel=0.06, rim=0.16, edge=None, out=None):
    """Metal sheet on a flat face given by its corners: gap to its neighbours, broken edge, worn rim. No back."""
    pts = [Vector(p) for p in points]
    middle = sum(pts, Vector()) / len(pts)
    normal = Vector()
    for a, b in zip(pts, pts[1:] + pts[:1]):
        normal += (a - middle).cross(b - middle)
    normal.normalize()
    if out is not None and normal.dot(Vector(out)) < 0:
        pts.reverse()
        normal = -normal

    def inset(by):
        ring, n = [], len(pts)
        for i in range(n):
            e1, e2 = (pts[i] - pts[i - 1]).normalized(), (pts[(i + 1) % n] - pts[i]).normalized()
            n1, n2 = normal.cross(e1), normal.cross(e2)
            half = n1 + n2
            ring.append(pts[i] + half / max(half.length_squared / 2, 0.4) * by)
        return ring

    n = len(pts)
    rings = [(inset(gap), 0), (inset(gap), thick - bevel), (inset(gap + bevel), thick)] + ([(inset(gap + bevel + rim), thick)] if rim else [])
    last = len(rings) - 1
    verts = [p + normal * h for ring, h in rings for p in ring]
    light = edge or worn(color)
    colors = [mix(color, C["metal_dark"], 0.5)] * n + [light] * n + ([light] * n + [color] * n if rim else [color] * n)
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(last) for i in range(n)]
    faces.append(tuple(range(last * n, (last + 1) * n)))
    return make(verts, faces, color, colors, face_out=normal, name="Panel")


def plate(outline, depth, color, bevel=0.06, y=0.0, edge=True):
    """Thick piece from an (x, z) outline; front face at y - depth."""
    n = len(outline)
    back = make([(x, y, z) for x, z in outline], [tuple(range(n))], mix(color, C["metal_dark"], 0.3), face_out=(0, 1, 0))
    return [panel([(x, y, z) for x, z in outline], color, depth, 0, bevel, min(0.12, depth), None if edge else color, out=(0, -1, 0)), back]


def slab(outline, z, height, color, bevel=0.1, rim=0.25, edge=None):
    return panel([(x, y, z) for x, y in outline], color, height, 0, bevel, rim, edge, out=(0, 0, 1))


def tube(points, radius, color, sides=5, steps=4):
    return k.tube([(*p, radius) for p in points], color, sides=sides, steps=steps)


def hang(a, b, sag, radius, color, sides=4, cells=6):
    """Rope or cable between two points."""
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, i / cells) - Vector((0, 0, sag * 4 * (i / cells) * (1 - i / cells))) for i in range(cells + 1)]
    return k.tube([(*p, radius) for p in pts], color, sides=sides, steps=1)


def cloth(rows, thick, color, f=None):
    """Closed sheet from a grid of points; f(i, j) in 0..1 gives own colours."""
    ni, nj = len(rows), len(rows[0])
    up = [[Vector() for _ in range(nj)] for _ in range(ni)]
    grid = [[Vector(p) for p in row] for row in rows]
    for i in range(ni):
        for j in range(nj):
            a = grid[min(i + 1, ni - 1)][j] - grid[max(i - 1, 0)][j]
            b = grid[i][min(j + 1, nj - 1)] - grid[i][max(j - 1, 0)]
            up[i][j] = a.cross(b).normalized()
    verts = [grid[i][j] + up[i][j] * s * thick / 2 for s in (1, -1) for i in range(ni) for j in range(nj)]
    colors = [(f(i / (ni - 1), j / (nj - 1)) if f else color) for _ in range(2) for i in range(ni) for j in range(nj)]
    q = ni * nj
    at = lambda i, j, s=0: s * q + i * nj + j
    faces = []
    for i in range(ni - 1):
        for j in range(nj - 1):
            faces += [(at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)), (at(i, j, 1), at(i, j + 1, 1), at(i + 1, j + 1, 1), at(i + 1, j, 1))]
    for i in range(ni - 1):
        faces += [(at(i, 0), at(i, 0, 1), at(i + 1, 0, 1), at(i + 1, 0)), (at(i, nj - 1), at(i + 1, nj - 1), at(i + 1, nj - 1, 1), at(i, nj - 1, 1))]
    for j in range(nj - 1):
        faces += [(at(0, j), at(0, j + 1), at(0, j + 1, 1), at(0, j, 1)), (at(ni - 1, j), at(ni - 1, j, 1), at(ni - 1, j + 1, 1), at(ni - 1, j + 1))]
    return make(verts, faces, color, colors, name="Cloth")


def chip(at, size, seed=0, color="metal_dark"):
    """Spot where paint is gone, on a wall that looks to -Y."""
    rng = random.Random(seed)
    pts = [(math.cos(a) * size * rng.uniform(0.45, 1), 0, math.sin(a) * size * 0.7 * rng.uniform(0.45, 1)) for a in [q / 7 * TAU for q in range(7)]]
    return put(make(pts, [tuple(range(7))], C[color], face_out=(0, -1, 0)), at)


def bolts(points, normal, radius=0.09, color=None):
    """Hexagon heads."""
    way = Vector(normal).normalized()
    return [rod(Vector(p) - way * 0.02, Vector(p) + way * radius * 0.7, radius, color or C["steel"], 6) for p in points]


def louvre(width, height, slats, color):
    """Air vent looking to -Y: frame, dark inside, slanted slats."""
    out = [box((0, 0.02, 0), (width, 0.1, height), C["soot"], bevel=0)]
    for x in (-1, 1):
        out.append(box((x * (width / 2), -0.08, 0), (0.16, 0.3, height + 0.16), color, bevel=0.03))
    for z in (-1, 1):
        out.append(box((0, -0.08, z * height / 2), (width, 0.3, 0.16), color, bevel=0.03))
    for i in range(slats):
        out.append(box((0, -0.1, (-0.5 + (i + 0.5) / slats) * height), (width - 0.14, 0.05, height / slats * 0.8), mix(color, C["metal_dark"], 0.25), turn=(-38, 0, 0), bevel=0))
    return out


def porthole(width, height, color, corner=0.3, bars=0):
    """Small window looking to -Y with thick frame; the pane is the glowing piece."""
    def outline(w, h, c):
        return [(-w, -h + c), (-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c)]
    w, h = width / 2, height / 2
    inner, outer = outline(w, h, corner), outline(w + 0.24, h + 0.24, corner + 0.1)
    verts, faces, paints = [], [], []
    for ring, y, c in ((outer, 0.05, color), (outer, -0.16, worn(color)), (inner, -0.24, color), (inner, 0.05, C["soot"])):
        verts += [(x, y, z) for x, z in ring]
        paints += [c] * 8
    faces = [(j * 8 + i, j * 8 + (i + 1) % 8, (j + 1) * 8 + (i + 1) % 8, (j + 1) * 8 + i) for j in range(3) for i in range(8)]
    frame = make(verts, faces, color, paints)
    frame.data.update()
    if sum(p.area * p.normal.y for p in frame.data.polygons if abs(p.normal.y) > 0.6) > 0:
        frame.data.flip_normals()
    pane = make([(x, 0.0, z) for x, z in inner], [tuple(range(8))], C["lamp"], face_out=(0, -1, 0))
    recolor(pane, lambda p, c: mix(mix(C["lamp"], C["paint"], 0.35), mix(C["lamp"], (1, 1, 0.9), 0.3), min(max(p.z / height + 0.5, 0), 1)))
    out = [frame, mat(GLOW, pane)]
    for i in range(bars):
        out.append(box((-w + (i + 1) * width / (bars + 1), -0.1, 0), (0.09, 0.1, height), color, bevel=0))
    return out


def stake(at, way=(0, 0, 0)):
    x, y, z = at
    return rod((x, y, z - 0.6), (x + way[0], y + way[1], z + 0.55), 0.09, C["metal_dark"], 5)


def done(parts, reach=2.5, shade=0.55, ground=0.12, smooth=35):
    """Shades all parts together and returns {material: mesh}."""
    parts = flat(parts)
    for ob in parts:
        name = ob.get("mat", METAL)
        ob.data.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
        if name == GLOW:
            k._paint(ob, [tuple(d.color[:3]) for d in ob.data.color_attributes["Col"].data] if ob.data.color_attributes.get("Col") else [tuple(ob["color"])] * len(ob.data.vertices))
        layer = ob.data.attributes.new("Lit", "FLOAT", "POINT")
        layer.data.foreach_set("value", [1.0 if name == GLOW else 0.0] * len(ob.data.vertices))
    if "--count" in sys.argv:
        kinds = {}
        for ob in parts:
            ob.data.calc_loop_triangles()
            key = ob.name.split(".")[0]
            kinds[key] = [kinds.get(key, [0, 0])[0] + 1, kinds.get(key, [0, 0])[1] + len(ob.data.loop_triangles)]
        print("COUNT", kinds)
    ob = k.keep(parts, name="All")
    own = [tuple(d.color[:3]) for d in ob.data.color_attributes["Col"].data]
    k.finish(ob, shade=shade, shade_color=(0.45, 0.42, 0.5), light=0.05, reach=reach, ground=ground, mottled=0.05, smooth_angle=smooth)
    for c, glow, d in zip(own, ob.data.attributes["Lit"].data, ob.data.color_attributes["Col"].data):
        if glow.value > 0.5:
            d.color = (*c, 1)
    m = ob.modifiers.new("Crisp", "WEIGHTED_NORMAL")
    m.keep_sharp, m.weight = True, 60
    bpy.ops.object.modifier_apply(modifier=m.name)
    before = set(bpy.data.objects) - {ob}  # other models may already be in the scene
    if len(ob.data.materials) > 1:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="MATERIAL")
        bpy.ops.object.mode_set(mode="OBJECT")
    out = {}
    for piece in set(bpy.data.objects) - before:
        out[piece.data.materials[piece.data.polygons[0].material_index].name] = piece
    return out


# ---------------------------------------------------------------- shelter

SECTION = [(-4.5, 3.4), (-4.5, 9.7), (-3.4, 10.8), (3.4, 10.8), (4.5, 9.7), (4.5, 3.4), (3.7, 2.3), (-3.7, 2.3)]  # (y, z)


def hoop(section, x, width, depth, color):
    """Frame rib around a section at x, standing `depth` proud."""
    n = len(section)
    mid = Vector((sum(p[0] for p in section) / n, sum(p[1] for p in section) / n))
    ring = []
    for i, p in enumerate(section):
        a, b, c = Vector(section[i - 1]), Vector(p), Vector(section[(i + 1) % n])
        n1 = Vector((-(b - a).y, (b - a).x)).normalized()
        n2 = Vector((-(c - b).y, (c - b).x)).normalized()
        half = (n1 + n2) / max((n1 + n2).length_squared / 2, 0.4)
        if half.dot(b - mid) < 0:
            half = -half
        ring.append((b, half))
    verts, paints = [], []
    for dx, d, c in ((-width / 2, -0.35, C["soot"]), (-width / 2, depth - 0.06, worn(color)), (-width / 2 + 0.06, depth, color), (width / 2 - 0.06, depth, color), (width / 2, depth - 0.06, worn(color)), (width / 2, -0.35, C["soot"])):
        for b, half in ring:
            q = b + half * d
            verts.append((x + dx, q.x, q.y))
            paints.append(c)
    faces = [(j * n + i, j * n + (i + 1) % n, ((j + 1) % 6) * n + (i + 1) % n, ((j + 1) % 6) * n + i) for j in range(6) for i in range(n)]
    return make(verts, faces, color, paints)


def outrigger(root, foot, color):
    """Adjustable leg: sleeve, bright piston, joint, wide foot plate, brace."""
    root, foot = Vector(root), Vector(foot)
    knee = Vector((foot.x, foot.y, root.z - 0.2))
    out = [beam(root, knee, 0.75, color, edge=True), box(knee + Vector((0, 0, -0.55)), (0.95, 0.95, 2.1), color, edge=True)]
    out.append(rod(knee + Vector((0, 0, -1.5)), foot + Vector((0, 0, 0.2)), 0.24, C["metal"], 8))
    out.append(rod(knee + Vector((0, 0, -1.75)), knee + Vector((0, 0, -1.5)), 0.38, C["metal_dark"], 8))
    out.append(lathe([(0.95, -0.25), (0.95, 0.05), (0.8, 0.16), (0.32, 0.22), (0.3, 0.5), (0, 0.5)], C["metal_dark"], 8, [C["earth"], worn(C["metal_dark"]), C["metal_dark"], C["metal_dark"], C["metal_dark"], C["metal_dark"]], start=0.5))
    put(out[-1], foot)
    return out


def shelter():
    """Cargo module that was set down and opened: the long wall is folded down as a deck, a tarp gives shade in front."""
    rng = random.Random(3)
    shell, cream = [], C["metal"]
    xs = [-8, -4, 0, 4, 8]
    n = len(SECTION)
    for s in range(4):  # skin: one sheet per field, the front of the two middle fields is open
        x0, x1 = xs[s] + 0.2, xs[s + 1] - 0.2
        for i in range(n):
            a, b = SECTION[i], SECTION[(i + 1) % n]
            if i == 6 or (s in (1, 2) and i in (0, 7)):
                continue
            c = tint(cream, rng, 0.05)
            if s == 3 and i == 0:
                c = tint(C["paint"], rng, 0.05)  # one marked field
            if (s, i) in ((0, 1), (2, 4)):
                c = tint(C["steel"], rng, 0.05)  # sheets replaced later
            quad = [(x0, a[0], a[1]), (x1, a[0], a[1]), (x1, b[0], b[1]), (x0, b[0], b[1])]
            out = (0, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 6.6)
            shell.append(panel(quad, c, 0.16, 0.05, 0.06, 0.2, out=out))
    for x in xs:
        shell.append(hoop(SECTION, x, 0.42, 0.24, C["metal_dark"]))
    for side in (-1, 1):  # end walls, three fields each
        x = side * 8.1
        top = [(x, y, z) for y, z in [(-4.2, 7.4), (-4.2, 9.6), (-3.3, 10.5), (3.3, 10.5), (4.2, 9.6), (4.2, 7.4)]]
        shell.append(panel(top, C["paint"] if side > 0 else cream, 0.16, 0.04, 0.06, 0.2, out=(side, 0, 0)))
        for y0, y1 in ((-4.2, 0), (0, 4.2)):
            low = [(x, y0, 7.4), (x, y1, 7.4), (x, y1, 3.5 if y1 > 0 else 2.6), (x, y0, 2.6 if y0 == 0 else 3.5)]
            shell.append(panel(low, tint(cream, rng, 0.06), 0.16, 0.04, 0.06, 0.2, out=(side, 0, 0)))
        shell.append(make([(x, y, z) for y, z in SECTION], [tuple(range(n))], C["soot"], face_out=(side, 0, 0)))
    # inside: floor, liner, ceiling
    liner = mix(C["metal"], C["teal_deep"], 0.35)
    inside = [(-4.1, 9.6), (-3.2, 10.4), (3.2, 10.4), (4.1, 9.6), (4.1, 3.4), (3.6, 2.62)]
    for a, b in zip(inside, inside[1:]):
        shell.append(make([(-7.8, *a), (7.8, *a), (7.8, *b), (-7.8, *b)], [(0, 1, 2, 3)], liner, face_out=(0, -(a[0] + b[0]), 6.5 - (a[1] + b[1]) / 2)))
    for side in (-1, 1):
        shell.append(make([(side * 7.8, y, z) for y, z in SECTION], [tuple(range(n))], liner, face_out=(-side, 0, 0)))
        shell.append(make([(side * 4.0, y, z) for y, z in ((-4.3, 2.5), (-4.3, 9.7), (-3.4, 10.4), (-2.6, 10.4), (-2.6, 2.5))], [(0, 1, 2, 3, 4)], C["steel"], face_out=(-side, 0, 0)))
        shell.append(make([(side * 4.0, -4.15, 2.5), (side * 7.8, -4.15, 2.5), (side * 7.8, -4.15, 9.8), (side * 4.0, -4.15, 9.8)], [(0, 1, 2, 3)], liner, face_out=(0, 1, 0)))
    for i in range(4):
        shell.append(slab([(-7.8 + i * 3.9, -4.4), (-3.9 + i * 3.9, -4.4), (-3.9 + i * 3.9, 3.7), (-7.8 + i * 3.9, 3.7)], 2.4, 0.22, tint(C["steel"], rng, 0.07), 0.04, 0.3))
    # belly beams and legs
    for y in (-2.6, 2.6):
        shell.append(box((0, y, 2.0), (15.6, 0.6, 0.6), C["metal_dark"], edge=True))
    for sx in (-1, 1):
        for sy in (-1, 1):
            shell += outrigger((sx * 6.6, sy * 2.6, 2.1), (sx * 8.3, sy * 4.7, 0), C["steel"])
    # folded wall = deck, held by two cables, trestle under its outer edge
    for i in range(2):
        shell.append(slab([(-3.85 + i * 3.85, -9.9), (i * 3.85, -9.9), (i * 3.85, -4.75), (-3.85 + i * 3.85, -4.75)], 2.1, 0.32, tint(cream, rng, 0.05), 0.06, 0.35))
        for j in range(4):
            shell.append(box((-1.92 + i * 3.85, -9.1 + j * 1.2, 2.45), (3.0, 0.16, 0.08), mix(cream, C["metal_dark"], 0.35), bevel=0))
    shell.append(box((0, -7.3, 1.95), (7.7, 5.1, 0.3), C["metal_dark"], bevel=0.05))
    for x in (-3.4, 3.4):
        shell += [beam((x, -9.4, 1.8), (x * 1.08, -9.7, -0.3), 0.3, C["metal_dark"], bevel=0), rod((x * 1.12, -9.8, 2.4), (x * 1.12, -4.75, 9.3), 0.06, C["steel"], 5)]
        shell.append(rod((x, -4.75, 2.2), (x * 0.7, -4.75, 2.2), 0.2, C["metal_dark"], 8))
    shell.append(beam((-3.5, -9.55, 0.7), (3.5, -9.55, 0.7), 0.16, C["metal_dark"], bevel=0))
    # steps at the right side of the deck
    for y in (-9.3, -6.9):
        shell.append(beam((3.8, y, 2.2), (6.4, y, -0.1), 0.18, C["metal_dark"], depth=0.45, bevel=0.03))
    for i in range(3):
        shell.append(box((4.45 + i * 0.68, -8.1, 1.72 - i * 0.58), (0.78, 2.3, 0.12), C["steel"], bevel=0.03))
    # end walls: windows, vent, cooler
    parts = put(porthole(2.3, 1.7, C["metal_dark"]), (-8.27, -1.9, 8.2), yaw=-90)
    parts += put(porthole(1.9, 1.5, C["metal_dark"]), (6.0, -4.68, 7.4))
    parts += put(porthole(1.9, 1.5, C["metal_dark"], bars=2), (-6.0, -4.68, 7.4))
    parts += put(louvre(2.2, 1.3, 5, C["steel"]), (-8.3, 2.1, 5.3), yaw=-90)
    parts += put(louvre(2.4, 1.0, 4, C["steel"]), (-6.0, -4.7, 4.6))
    cooler = [box((0, -0.8, 0), (3.2, 1.5, 2.5), C["steel"], edge=True), lathe([(0.95, 0), (0.95, 0.14), (0.8, 0.14), (0.78, 0.02), (0, 0.02)], C["metal_dark"], 12)]
    put(cooler[1], (0, -1.54, 0.05), pitch=90)
    cooler += [box((0, -1.62, 0.05), (1.6, 0.05, 0.1), C["steel"], turn=(0, a, 0), bevel=0) for a in (20, 80, 140)]
    parts += put(cooler, (8.15, 1.6, 5.2), yaw=90)
    # ladder and roof
    for y in (-2.6, -1.3):
        parts.append(rod((8.75, y, 0.2), (8.6, y, 11.6), 0.1, C["metal_dark"], 5))
    for i in range(9):
        parts.append(rod((8.72 - i * 0.013, -2.6, 1.1 + i * 1.15), (8.72 - i * 0.013, -1.3, 1.1 + i * 1.15), 0.07, C["steel"], 5))
    hatch = [lathe([(1.55, 0), (1.55, 0.45), (1.42, 0.55), (0, 0.55)], C["steel"], 10, [C["metal_dark"], worn(C["steel"]), C["steel"], C["steel"]]),
             lathe([(1.25, 0.55), (1.25, 0.72), (1.15, 0.8), (0, 0.88)], C["paint"], 10, [C["paint"], worn(C["paint"]), C["paint"], C["paint"]]),
             lathe([(0.42, 0.98), (0.5, 1.04), (0.42, 1.1), (0.34, 1.04), (0.42, 0.98)], C["metal_dark"], 10), rod((0, 0, 0.8), (0, 0, 1.05), 0.08, C["metal_dark"], 5), box((0, 0, 1.04), (0.8, 0.08, 0.06), C["metal_dark"], bevel=0), box((0, 1.5, 0.55), (0.9, 0.4, 0.3), C["metal_dark"], bevel=0.04)]
    parts += put(hatch, (5.4, 0.6, 10.9))
    parts += put([box((0, 0, 0.45), (2.4, 1.7, 0.9), C["steel"], edge=True)] + put(louvre(1.6, 0.5, 3, C["metal_dark"]), (0, -0.86, 0.45)), (-1.2, 1.6, 10.9))
    parts += [rod((-6.9, 2.6, 10.8), (-6.9, 2.6, 13.3), 0.09, C["metal_dark"], 5, 0.04), box((-6.9, 2.6, 11.05), (0.5, 0.5, 0.4), C["metal_dark"], bevel=0.05)]
    # roof rack with rolled canvas
    for x in (-6.4, -3.4):
        parts.append(box((x, -0.8, 11.1), (0.2, 3.6, 0.2), C["metal_dark"], bevel=0))
    roll = [lathe([(0, -2.1), (0.42, -2.08), (0.55, -1.9), (0.5, -1.0), (0.56, 0), (0.5, 1.0), (0.55, 1.9), (0.42, 2.08), (0, 2.1)], C["canvas"], 9)]
    roll += [lathe([(0.55, z - 0.09), (0.6, z), (0.55, z + 0.09)], C["bark_dark"], 9) for z in (-1.3, 1.2)]
    parts += mat(FABRIC, put(put(roll, pitch=90, yaw=90), (-4.9, -1.5, 11.65)))
    parts += mat(FABRIC, put(put([lathe([(0, -1.6), (0.32, -1.55), (0.4, -1.3), (0.38, 1.3), (0.32, 1.55), (0, 1.6)], C["olive"], 8)], pitch=90, yaw=90), (-4.7, -0.4, 11.55), yaw=0))
    for i, (x, z, s) in enumerate(((4.5, 4.2, 0.3), (4.45, 4.85, 0.16), (7.5, 3.8, 0.24), (4.5, 9.3, 0.2), (7.4, 9.1, 0.14))):
        parts += chip((x, -4.7, z), s, i, "metal")
    for i, (y, z, s) in enumerate(((-3.6, 4.1, 0.26), (3.7, 4.0, 0.3), (3.3, 4.6, 0.15), (0.3, 7.0, 0.2))):
        parts += put(chip((0, 0, 0), s, i + 9, "steel"), (8.29, y, z), yaw=90)
    # life inside: locker wall, desk with screen, bunk, lamp strip
    for i in range(3):
        parts.append(box((-2.9 + i * 1.35, 3.2, 5.3), (1.28, 1.5, 5.3), tint(C["teal"], rng, 0.07), bevel=0.05))
        parts.append(box((-2.5 + i * 1.35, 2.4, 5.4), (0.12, 0.12, 0.7), C["metal_dark"], bevel=0))
    parts.append(box((2.8, 2.9, 5.1), (3.4, 2.0, 0.22), C["steel"], edge=True))
    parts += [box((1.3, 2.9, 3.8), (0.2, 1.8, 2.5), C["metal_dark"], bevel=0), box((4.2, 2.9, 3.8), (0.2, 1.8, 2.5), C["metal_dark"], bevel=0)]
    parts += [box((2.6, 3.6, 6.7), (2.2, 0.35, 1.5), C["metal_dark"], (-8, 0, 0), bevel=0.08), box((2.6, 3.75, 5.6), (0.5, 0.4, 0.9), C["metal_dark"], bevel=0)]
    screen = make([(-0.9, 0, -0.55), (0.9, 0, -0.55), (0.9, 0, 0.55), (-0.9, 0, 0.55)], [(0, 1, 2, 3)], mix(C["glow"], C["teal_deep"], 0.35), face_out=(0, -1, 0))
    parts += mat(GLOW, put(screen, (2.6, 3.36, 6.72), pitch=-8))
    parts += [box((-6.1, 1.7, 3.9), (3.3, 3.8, 0.3), C["steel"], bevel=0.05), *mat(FABRIC, box((-6.1, 1.7, 4.3), (3.1, 3.6, 0.6), C["olive"], bevel=0.16))]
    parts += [box((0, 0.2, 10.28), (4.2, 0.6, 0.2), C["metal_dark"], bevel=0.04), *mat(GLOW, box((0, 0.2, 10.15), (3.8, 0.34, 0.1), C["lamp"], bevel=0))]
    # tarp: tied to the roof rib, over two poles, ropes to pegs
    def sag(i, j):
        t, s = i / 7, j / 8
        x = -4.7 + 9.4 * s + (s - 0.5) * 1.6 * t
        y = -3.6 - 6.9 * t - 0.5 * math.sin(s * math.pi) * -t
        z = 11.05 - 2.3 * t - 0.75 * math.sin(s * math.pi) * (0.35 + 0.65 * t) - 0.45 * math.sin(t * math.pi) + 0.1 * noise.noise(Vector((s * 6, t * 5, 1)))
        return (x, y, z)
    seams = lambda t, s: mix(C["canvas"], C["bark_dark"], 0.3) if t > 0.95 or t < 0.05 else mix(C["canvas"], C["earth"], 0.16 * max(math.sin(s * math.pi), 0) * t + 0.06 * (round(s * 8) % 2))
    parts += mat(FABRIC, cloth([[sag(i, j) for j in range(9)] for i in range(8)], 0.09, C["canvas"], seams))
    patch = [[Vector(sag(4.2 + a * 0.75, 1.3 + b * 0.8)) + Vector((0, -0.03, 0.12)) for b in range(3)] for a in range(3)]
    parts += mat(FABRIC, cloth(patch, 0.05, C["olive"]))
    for s in (-1, 1):
        top = Vector((s * 5.5, -10.5, 8.85))
        parts.append(rod((s * 5.75, -10.9, -0.4), (top.x, top.y, 9.35), 0.13, C["steel"], 7))
        parts.append(rod((top.x, top.y, 8.72), (top.x, top.y, 8.95), 0.2, C["metal_dark"], 7))
        parts += mat(FABRIC, [hang(top, (s * 8.2, -12.2, 0.3), 0.12, 0.05, C["rope"], cells=4), hang(top, (s * 5.0, -13.0, 0.3), 0.1, 0.05, C["rope"], cells=4)])
        parts += [stake((s * 8.2, -12.2, 0), (s * 0.15, -0.1)), stake((s * 5.0, -13.0, 0), (0, -0.2))]
    # cables: cooler to the ground, roof box along the back
    parts += [tube([(9.3, 2.6, 4.2), (9.7, 2.9, 2.0), (9.5, 3.4, 0.2), (8.4, 5.6, 0.08), (6.0, 6.6, 0.08)], 0.12, C["rubber"]), tube([(9.3, 2.2, 4.1), (9.9, 2.2, 1.6), (9.9, 3.2, 0.12), (8.8, 6.0, 0.1), (6.6, 7.2, 0.08)], 0.09, C["paint"])]
    parts += [tube([(-1.2, 2.5, 11.2), (-1.2, 3.5, 11.05), (-1.3, 4.7, 9.6), (-1.3, 4.85, 5.0), (-1.4, 4.4, 2.6)], 0.11, C["rubber"]), box((-1.3, 4.85, 6.8), (0.5, 0.2, 0.25), C["steel"], bevel=0)]
    # crate and bag left on the deck
    parts += put(supply_box(1.9, 1.3, 1.1, C["olive"]), (-2.6, -6.0, 2.45), yaw=14)
    shell = dust(shell, 0.2, 6.0)
    for ob in flat(parts):
        if ob.get("mat", METAL) == METAL:
            dust(ob, 0, 3.0)
    return done(shell + parts, reach=3.0, shade=0.6)


# ---------------------------------------------------------------- mast

DISH = (0, -1.55, 19.6)  # joint of the dish on the mast


def mast():
    """Lattice mast 26 high on a ballast frame, three guy ropes, rungs on one side; the dish is its own piece."""
    parts, high = [], 24.0
    wide = lambda z: 1.35 - 0.75 * z / high
    corner = lambda q, z: Vector((math.cos(math.radians(90 + 120 * q)) * wide(z), math.sin(math.radians(90 + 120 * q)) * wide(z), z))
    for q in range(3):
        for z0, z1, c in ((0.3, 10.9, "steel"), (10.9, 13.5, "paint"), (13.5, 21.2, "steel"), (21.2, high, "paint")):
            parts.append(rod(corner(q, z0), corner(q, z1), 0.17 - 0.002 * z0, C[c], 6, 0.17 - 0.002 * z1))
    levels = [0.6 + i * 2.6 for i in range(10)]
    for i, z in enumerate(levels):
        for q in range(3):
            a, b = corner(q, z), corner((q + 1) % 3, z)
            parts.append(rod(a, b, 0.08, C["steel"], 4))
            if i + 1 < len(levels):
                up = levels[i + 1]
                parts.append(rod(corner((q + i) % 3, z), corner((q + i + 1) % 3, up), 0.07, C["metal_dark"], 4))
    for q in range(3):  # ballast frame
        a = math.radians(90 + 120 * q)
        way = Vector((math.cos(a), math.sin(a), 0))
        parts.append(beam(way * 0.2 + Vector((0, 0, 0.35)), way * 3.2 + Vector((0, 0, 0.35)), 0.5, C["metal_dark"], edge=True))
        parts.append(put(box((0, 0, 0), (1.5, 1.2, 0.8), C["rock_dark"], bevel=0.1, crook=0.03, seed=q), way * 2.7 + Vector((0, 0, 0.8)), yaw=math.degrees(a)))
        parts += bolts([way * 1.6 + Vector((0, 0, 0.6))], (0, 0, 1), 0.13)
    parts.append(lathe([(1.7, 0.1), (1.7, 0.6), (1.6, 0.7), (0, 0.7)], C["steel"], 6, [C["earth"], worn(C["steel"]), C["steel"], C["steel"]], start=0.5))
    # rungs, head with lamp, whip antennas
    for i in range(16):
        z = 1.6 + i * 1.15
        a, b = corner(1, z), corner(2, z)
        parts.append(rod(a.lerp(b, 0.25) + Vector((0, -0.12, 0)), a.lerp(b, 0.75) + Vector((0, -0.12, 0)), 0.06, C["metal"], 4))
    parts += [box((0, 0, 24.1), (1.5, 1.5, 0.3), C["metal_dark"], edge=True), rod((0, 0, 24.2), (0, 0, 25.2), 0.12, C["steel"], 6), lathe([(0.3, 25.15), (0.34, 25.3), (0.22, 25.3)], C["metal_dark"], 8)]
    parts += mat(GLOW, lathe([(0.22, 25.3), (0.26, 25.55), (0.18, 25.85), (0, 25.95)], C["lamp"], 8))
    parts += [rod((0.6, 0.4, 24.2), (0.75, 0.5, 26.6), 0.05, C["metal_dark"], 4, 0.02), rod((-0.6, 0.4, 24.2), (-0.7, 0.45, 25.9), 0.05, C["metal_dark"], 4, 0.02)]
    for z, yaw in ((22.3, 60), (17.0, 180)):  # flat panel aerials
        a = math.radians(yaw - 90)
        parts += put([box((0, -0.3, 0), (0.6, 0.25, 2.2), C["metal"], edge=True), box((0, 0, 0.5), (0.15, 0.6, 0.15), C["metal_dark"], bevel=0)], (math.cos(a) * 1.0, math.sin(a) * 1.0, z), yaw=yaw)
    # joint for the dish
    parts += [beam((0, -0.3, DISH[2]), (0, DISH[1] + 0.25, DISH[2]), 0.32, C["metal_dark"]), beam((0, -0.4, DISH[2] - 1.6), (0, DISH[1] + 0.3, DISH[2] - 0.1), 0.16, C["metal_dark"], bevel=0), rod((-0.45, DISH[1] + 0.12, DISH[2]), (0.45, DISH[1] + 0.12, DISH[2]), 0.24, C["steel"], 8)]
    # guy ropes with tensioners
    for q in range(3):
        a = math.radians(30 + 120 * q)
        foot = Vector((math.cos(a) * 9, math.sin(a) * 9, 0.4))
        head = Vector((math.cos(a) * 0.6, math.sin(a) * 0.6, 18.6))
        parts += mat(FABRIC, hang(head, foot, 0.25, 0.06, C["rope"], cells=6))
        parts.append(rod(foot.lerp(head, 0.09), foot.lerp(head, 0.16), 0.13, C["paint"], 6))
        parts += [rod(foot + Vector((0, 0, -1)), foot + Vector((0, 0, 0.12)), 0.14, C["metal_dark"], 6), put(box((0, 0, 0), (1.1, 1.1, 0.5), C["rock_dark"], bevel=0.1, crook=0.06, seed=q + 4), foot + Vector((0, 0, -0.25)), yaw=30 + 120 * q)]
    # switch box and cable
    parts += [box((0, -1.35, 3.6), (1.3, 0.55, 1.7), C["paint"], edge=True), box((0, -1.65, 3.9), (0.8, 0.08, 0.6), C["metal_dark"], bevel=0), tube([(0.3, -1.3, 2.8), (0.5, -1.5, 1.4), (1.0, -1.9, 0.75), (1.8, -3.0, 0.08), (3.4, -3.6, 0.08)], 0.09, C["rubber"])]
    parts.append(k.tube([(0.1, -0.75, 4.4, 0.07), (0.12, -0.6, 10, 0.07), (0.05, -0.45, 16, 0.07), (0, -0.4, 19.3, 0.07)], C["rubber"], sides=4, steps=1))
    dust([p for p in flat(parts) if p.get("mat", METAL) == METAL], 0, 2.2)
    return done(parts, reach=0.8, ground=0.05, shade=0.35)


def mast_dish():
    """Origin at the joint, looks to -Y and 25 degrees up."""
    bowl, ribs = [(0.35, 0.0), (1.1, 0.16), (1.9, 0.52), (2.6, 1.05)], []
    inner = C["metal"]
    parts = [lathe(bowl + [(2.72, 1.1), (2.66, 1.18)], inner, 18, [C["steel"], C["steel"], inner, inner, worn(inner), worn(inner)])]
    parts.append(lathe([(0, 0.12), (1.1, 0.26), (1.9, 0.62), (2.66, 1.18)][::-1], inner, 18, [worn(inner), inner, mix(inner, C["steel"], 0.35), C["steel"]]))
    for i in range(6):
        a = i / 6 * TAU
        w = Vector((math.cos(a), math.sin(a), 0))
        ribs += [beam(w * 0.4 + Vector((0, 0, -0.08)), w * 1.5 + Vector((0, 0, 0.18)), 0.12, C["metal_dark"], bevel=0), beam(w * 1.5 + Vector((0, 0, 0.18)), w * 2.6 + Vector((0, 0, 0.96)), 0.12, C["metal_dark"], bevel=0)]
    for i in range(3):
        a = i / 3 * TAU + math.pi / 2
        parts.append(rod((math.cos(a) * 2.3, math.sin(a) * 2.3, 0.95), (math.cos(a) * 0.16, math.sin(a) * 0.16, 2.7), 0.06, C["metal_dark"], 5))
    parts += ribs + [lathe([(0, 2.35), (0.2, 2.4), (0.3, 2.62), (0.3, 3.0), (0.18, 3.15), (0, 3.15)], C["paint"], 8, [C["metal_dark"], C["metal_dark"], worn(C["paint"]), C["paint"], C["paint"], C["paint"]]), lathe([(0.5, -0.45), (0.55, -0.4), (0.55, 0.0), (0, 0.05)], C["metal_dark"], 8)]
    sheet = put(panel([(-0.45, -0.35, 0), (0.45, -0.35, 0), (0.45, 0.35, 0), (-0.45, 0.35, 0)], C["steel"], 0.05, 0, 0.02, 0.06, out=(0, 0, 1)), (0.95, 0.85, 0.36), yaw=20, pitch=-14)
    put(parts + sheet, (0, 0, 0.5))
    put(parts + sheet, pitch=90 - 25)
    parts += [box((s * 0.36, 0, 0), (0.18, 0.7, 0.7), C["metal_dark"], bevel=0.05) for s in (-1, 1)]
    return done(parts + sheet, reach=1.2, ground=0)


# ---------------------------------------------------------------- field equipment

def supply_box(w, d, h, color, straps=True):
    """Hard transport case: ribs that lock into the next case, latches, corner guards; stacks with a pitch of h."""
    out = [box((0, 0, h / 2), (w - 0.12, d - 0.12, h - 0.1), color, bevel=0.07, edge=True)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (0.14, h - 0.14):
                out.append(box((sx * (w / 2 - 0.13), sy * (d / 2 - 0.13), z), (0.3, 0.3, 0.28), C["metal_dark"], bevel=0.04))
    out.append(box((0, 0, h * 0.68), (w - 0.05, d - 0.05, 0.09), C["metal_dark"], bevel=0))
    for x in (-w * 0.27, w * 0.27):
        out.append(box((x, -d / 2 + 0.02, h * 0.66), (0.22, 0.16, 0.36), C["steel"], bevel=0.03))
    return out


def crate_case():
    """Hard case 4 x 3 x 2.5."""
    w, d, h = 4.0, 3.0, 2.5
    body = mix(C["olive"], C["metal_dark"], 0.3)
    parts = supply_box(w, d, h, body)
    for x in (-0.95, 0, 0.95):  # pressed ribs front and back
        for s in (-1, 1):
            parts.append(box((x, s * (d / 2 - 0.04), h * 0.36), (0.5, 0.1, h * 0.4), mix(body, C["canvas"], 0.2), bevel=0.04))
    for s in (-1, 1):
        parts += [box((s * (w / 2 - 0.02), 0, h * 0.42), (0.12, 1.3, 0.7), C["metal_dark"], bevel=0.03), rod((s * (w / 2 + 0.12), -0.45, h * 0.46), (s * (w / 2 + 0.12), 0.45, h * 0.46), 0.07, C["steel"], 5)]
        parts += [box((s * (w / 2 + 0.05), y, h * 0.46), (0.2, 0.1, 0.14), C["steel"], bevel=0) for y in (-0.45, 0.45)]
        parts.append(box((s * 1.05, 0, h - 0.03), (0.5, 2.0, 0.1), mix(body, C["canvas"], 0.2), bevel=0.03))
    label = panel([(-0.7, -d / 2 + 0.05, h * 0.75), (0.1, -d / 2 + 0.05, h * 0.75), (0.1, -d / 2 + 0.05, h * 0.92), (-0.7, -d / 2 + 0.05, h * 0.92)], C["paint"], 0.05, 0, 0.01, 0.05, out=(0, -1, 0))
    parts.append(label)
    return done(dust(parts, 0, 1.8), reach=0.6)


def crate_frame():
    """Open transport crate 4 x 3 x 2.5: metal frame, wooden slats, one replaced, cargo under canvas."""
    rng = random.Random(4)
    w, d, h = 4.0, 3.0, 2.5
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box((sx * (w / 2 - 0.12), sy * (d / 2 - 0.12), h / 2), (0.24, 0.24, h), C["metal_dark"], bevel=0.03))
    for z in (0.12, h - 0.12):
        for s in (-1, 1):
            parts += [box((0, s * (d / 2 - 0.12), z), (w - 0.4, 0.22, 0.24), C["metal_dark"], bevel=0.03), box((s * (w / 2 - 0.12), 0, z), (0.22, d - 0.4, 0.24), C["metal_dark"], bevel=0.03)]
    wood = []
    for i, z in enumerate((0.55, 1.04, 1.53, 1.98)):
        for s in (-1, 1):
            old = (i == 2 and s < 0)
            wood.append(box((0, s * (d / 2 - 0.14), z), (w - 0.36, 0.13, 0.37), C["canvas"] if old else tint(C["wood"], rng, 0.1), (0, rng.uniform(-1, 1) if not old else 2.5, 0), bevel=0.03, crook=0.03, seed=i))
            wood.append(box((s * (w / 2 - 0.14), 0, z), (0.13, d - 0.36, 0.37), tint(C["wood"], rng, 0.1), (rng.uniform(-1, 1), 0, 0), bevel=0, crook=0.03, seed=i + 9))
    wood.append(box((0, 0, 0.18), (w - 0.4, d - 0.4, 0.14), C["bark"], bevel=0))
    def cover(i, j):
        x, y = -1.72 + 3.44 * i / 5, -1.22 + 2.44 * j / 4
        rim = max(abs(x) / 1.72, abs(y) / 1.22)
        return (x, y, 2.28 - 0.5 * rim ** 5 + 0.3 * noise.noise(Vector((x * 0.9, y * 0.9, 3))))
    cloths = [cloth([[cover(i, j) for j in range(5)] for i in range(6)], 0.06, C["canvas"], lambda t, s: mix(C["canvas"], C["earth"], 0.25 if t in (0, 1) or s in (0, 1) else 0.05))]
    cloths += [hang((x, -1.36, 2.42), (x + 0.1, 1.36, 2.42), -0.02, 0.05, C["rope"], cells=3) for x in (-0.8, 0.9)]
    return done(dust(parts, 0, 1.5) + mat(WOOD, dust(wood, 0, 1.4)) + mat(FABRIC, cloths), reach=0.8)


def fuel_drum():
    """Pressure tank 5 high in a carrying frame with valve and gauge."""
    r = 1.2
    skin, light, dark = C["metal"], worn(C["metal"]), C["steel"]
    rows = [(0.5, 0.5, dark), (0.95, 0.62, dark), (r, 0.95, light), (r, 1.7, skin), (r + 0.08, 1.75, light), (r + 0.08, 1.93, light), (r, 1.98, skin), (r, 2.02, C["paint"]), (r, 2.7, C["paint"]), (r, 2.74, skin), (r + 0.08, 2.79, light), (r + 0.08, 2.97, light), (r, 3.02, skin), (r, 3.6, light), (0.95, 3.93, skin), (0.4, 4.05, skin), (0, 4.05, dark)]
    parts = [lathe([(a, z) for a, z, _ in rows], skin, 14, [c for _, _, c in rows])]
    for i in range(4):
        a = math.radians(45 + 90 * i)
        x, y = math.cos(a) * 1.42, math.sin(a) * 1.42
        parts += [box((x, y, 2.2), (0.2, 0.2, 4.4), C["metal_dark"], bevel=0.03), box((x, y, 0.06), (0.5, 0.5, 0.14), C["metal_dark"], bevel=0.03)]
        b = a + math.pi / 2
        x2, y2 = math.cos(b) * 1.42, math.sin(b) * 1.42
        for z in (0.45, 4.3):
            parts.append(beam((x, y, z), (x2, y2, z), 0.15, C["metal_dark"], bevel=0))
    parts += [rod((0, 0, 4.0), (0, 0, 4.5), 0.2, C["steel"], 8), rod((-0.45, 0, 4.45), (0.55, 0, 4.45), 0.11, C["steel"], 6), lathe([(0.3, 4.62), (0.38, 4.68), (0.3, 4.74), (0.22, 4.68), (0.3, 4.62)], C["paint"], 10), rod((0, 0, 4.45), (0, 0, 4.72), 0.06, C["steel"], 5), box((0, 0, 4.68), (0.62, 0.07, 0.05), C["paint"], bevel=0)]
    parts += put([lathe([(0.3, 0), (0.3, 0.14), (0.24, 0.17), (0, 0.17)], C["metal_dark"], 10, [C["metal_dark"], C["metal_dark"], C["metal"], C["metal"]])], (0.62, -0.1, 4.45), pitch=90)
    parts += [tube([(-0.45, 0, 4.45), (-0.95, -0.1, 4.45), (-1.25, -0.5, 3.8), (-1.35, -0.95, 2.4), (-1.3, -1.3, 0.8), (-1.9, -1.9, 0.12), (-2.6, -1.4, 0.1)], 0.1, C["rubber"])]
    return done(dust(parts, 0, 2.2), reach=0.9)


def field_lamp():
    """Flood lamp 8 high on a tripod; battery hangs in the middle as ballast."""
    parts = []
    head = Vector((0, 0, 4.6))
    for i in range(3):
        a = math.radians(90 + 120 * i)
        w = Vector((math.cos(a), math.sin(a), 0))
        parts += [rod(head + w * 0.2, w * 1.25 + Vector((0, 0, 2.2)), 0.12, C["metal_dark"], 6), rod(w * 1.2 + Vector((0, 0, 2.35)), w * 2.15 + Vector((0, 0, 0.05)), 0.08, C["metal"], 6), box(w * 2.17 + Vector((0, 0, 0.05)), (0.4, 0.4, 0.12), C["rubber"], (0, 0, math.degrees(a)), bevel=0.03)]
        parts += [rod(w * 1.27 + Vector((0, 0, 2.15)), w * 1.17 + Vector((0, 0, 2.4)), 0.17, C["paint"], 6), rod(Vector((0, 0, 2.6)), w * 1.1 + Vector((0, 0, 2.6)), 0.05, C["steel"], 4)]
    parts += [lathe([(0.2, 4.3), (0.34, 4.4), (0.34, 4.85), (0.2, 4.95)], C["paint"], 8), rod((0, 0, 2.4), (0, 0, 7.0), 0.12, C["steel"], 7), rod((0, 0, 5.7), (0, 0, 5.95), 0.2, C["metal_dark"], 7)]
    parts += [box((0, 0, 1.75), (0.95, 0.6, 0.75), C["olive"], edge=True), rod((0, 0, 2.1), (0, 0, 2.5), 0.05, C["metal_dark"], 4)]
    # yoke and two heads that share it, one turned away
    parts.append(box((0, 0, 7.05), (3.0, 0.22, 0.22), C["metal_dark"], bevel=0.03))
    for x, yaw, tilt in ((-0.95, -9, 14), (0.95, 22, 24)):
        lamp = [box((0, 0.1, 0), (1.6, 0.5, 1.15), C["metal"], bevel=0.08, edge=True)]
        lamp += [box((0, 0.42, -0.36 + i * 0.24), (1.3, 0.25, 0.07), C["metal_dark"], bevel=0) for i in range(4)]
        lamp += [box((0, -0.28, s * 0.52), (1.5, 0.4, 0.07), C["metal_dark"], (-s * 12, 0, 0), bevel=0) for s in (-1, 1)] + [box((s * 0.74, -0.28, 0), (0.07, 0.4, 1.0), C["metal_dark"], (0, 0, -s * 12), bevel=0) for s in (-1, 1)]
        glass = make([(-0.66, -0.17, -0.42), (0.66, -0.17, -0.42), (0.66, -0.17, 0.42), (-0.66, -0.17, 0.42)], [(0, 1, 2, 3)], mix(C["lamp"], (1, 1, 0.92), 0.35), face_out=(0, -1, 0))
        lamp += mat(GLOW, glass)
        put(lamp, pitch=tilt)
        lamp += [box((s * 0.88, 0.1, -0.3), (0.08, 0.25, 0.85), C["metal_dark"], bevel=0) for s in (-1, 1)] + [box((0, 0.1, -0.7), (1.84, 0.25, 0.08), C["metal_dark"], bevel=0)]
        parts += put(lamp, (x, 0, 7.9), yaw=yaw)
    parts.append(tube([(0.9, 0.5, 7.7), (0.5, 0.45, 6.6), (0.16, 0.14, 5.2), (0.2, 0.15, 3.6), (0.3, 0.1, 2.1)], 0.06, C["rubber"], 4, 3))
    return done(dust(parts, 0, 1.6), reach=0.8, ground=0.05)


def workbench():
    """Folding bench 7 wide: vice, tools on a rail, sample box with stones, lamp."""
    rng = random.Random(9)
    parts, wood = [], []
    for i in range(4):
        wood.append(box((0, -1.05 + i * 0.7, 3.2), (7.0 + rng.uniform(-0.08, 0.08), 0.66, 0.24), tint(C["wood"], rng, 0.1), bevel=0.04, crook=0.02, seed=i))
    for s in (-1, 1):
        parts += [beam((s * 3.0, -1.2, 0), (s * 3.0, 1.0, 3.05), 0.2, C["metal_dark"], bevel=0.03), beam((s * 2.8, 1.2, 0), (s * 2.8, -1.0, 3.05), 0.2, C["metal_dark"], bevel=0.03), rod((s * 2.7, 0, 1.52), (s * 3.12, 0, 1.52), 0.14, C["steel"], 6), box((s * 2.9, 0, 3.0), (0.3, 2.6, 0.16), C["metal_dark"], bevel=0.03)]
    parts.append(rod((-2.8, 1.05, 0.35), (2.8, 1.05, 0.35), 0.08, C["steel"], 5))
    wood.append(box((0, 0.75, 1.0), (5.5, 1.0, 0.14), C["bark"], bevel=0.03))
    # back rail with tools
    parts += [box((s * 3.2, 1.35, 4.5), (0.16, 0.16, 2.6), C["metal_dark"], bevel=0.03) for s in (-1, 1)]
    parts.append(panel([(-3.15, 1.3, 3.9), (3.15, 1.3, 3.9), (3.15, 1.3, 5.7), (-3.15, 1.3, 5.7)], C["steel"], 0.1, 0, 0.03, 0.12, out=(0, -1, 0)))
    parts.append(make([(-3.15, 1.31, 3.9), (3.15, 1.31, 3.9), (3.15, 1.31, 5.7), (-3.15, 1.31, 5.7)], [(0, 1, 2, 3)], C["metal"], [mix(C["metal"], C["earth"], a) for a in (0.45, 0.4, 0.12, 0.2)], face_out=(0, 1, 0)))
    # behind, the sheet is folded stiff and bolted to the posts
    parts += [box((0, 1.36, z), (6.3, 0.09, 0.16), C["steel"], bevel=0) for z in (3.98, 5.62)] + [box((x, 1.35, 4.8), (0.13, 0.07, 1.5), C["steel"], bevel=0) for x in (-1.05, 1.05)]
    parts += [box((x, 1.4, z), (0.12, 0.05, 0.1), C["metal_dark"], bevel=0) for x in (-2.9, 2.9) for z in (3.98, 5.62)]
    def hammer(x, z, a):
        return put([box((0, 0, -0.45), (0.14, 0.12, 1.1), C["paint"], bevel=0.02), box((0, 0, 0.12), (0.62, 0.2, 0.22), C["metal_dark"], bevel=0.04)], (x, 1.1, z), roll=a)
    def wrench(x, z, a, s=1.0):
        return put(plate([(-0.07 * s, -0.7 * s), (0.07 * s, -0.7 * s), (0.08 * s, 0.35 * s), (0.24 * s, 0.5 * s), (0.22 * s, 0.75 * s), (0.08 * s, 0.6 * s), (-0.08 * s, 0.6 * s), (-0.22 * s, 0.75 * s), (-0.24 * s, 0.5 * s), (-0.08 * s, 0.35 * s)], 0.08, C["metal"], 0.02), (x, 1.17, z), roll=a)
    parts += hammer(-2.4, 5.1, 3) + wrench(-1.6, 4.75, 0) + wrench(-1.0, 4.8, 2, 0.8)
    parts += put([box((0, 0, 0), (0.12, 0.1, 1.0), C["steel"], bevel=0), box((0, 0, 0.62), (0.2, 0.18, 0.5), C["paint"], bevel=0.04)], (-0.4, 1.12, 4.7))
    parts += mat(FABRIC, tube([(0.5, 1.1, 5.3), (0.2, 1.05, 4.7), (0.55, 1.05, 4.2), (0.95, 1.05, 4.7), (0.65, 1.1, 5.25)], 0.07, C["rope"], 4, 3))
    # vice
    parts += [box((-2.6, -1.0, 3.6), (0.7, 0.9, 0.55), C["teal"], bevel=0.06, edge=True), box((-2.6, -1.35, 4.0), (0.9, 0.22, 0.5), C["steel"], bevel=0.03), box((-2.6, -0.95, 4.0), (0.9, 0.22, 0.5), C["steel"], bevel=0.03), rod((-2.6, -2.0, 3.7), (-2.6, -1.3, 3.7), 0.09, C["metal"], 6), rod((-2.95, -1.95, 3.7), (-2.25, -1.95, 3.7), 0.05, C["metal"], 5)]
    # sample box: open, six compartments, four stones
    case = [box((0, 0, 0.08), (2.3, 1.5, 0.16), C["olive"], bevel=0)] + [box((0, s * 0.72, 0.32), (2.3, 0.1, 0.5), C["olive"], bevel=0.02) for s in (-1, 1)] + [box((s * 1.12, 0, 0.32), (0.1, 1.5, 0.5), C["olive"], bevel=0.02) for s in (-1, 1)]
    case += [box((x, 0, 0.28), (0.05, 1.4, 0.36), C["metal_dark"], bevel=0) for x in (-0.37, 0.37)] + [box((0, 0, 0.28), (2.2, 0.05, 0.36), C["metal_dark"], bevel=0), box((0, 1.05, 0.98), (2.3, 0.1, 1.45), C["olive"], (-18, 0, 0), bevel=0.02)]
    for i, (x, y, c, s) in enumerate(((-0.75, -0.36, "rock_light", 0.5), (0, 0.36, "rock_dark", 0.52), (0.75, -0.36, "rock", 0.46))):
        case.append(box((x, y, 0.36), (s, s * 0.85, s * 0.9), C[c], (12, 20, i * 40), bevel=0.1, crook=0.16, seed=i))
    case += mat(GLOW, make([(-0.12, -0.12, 0.15), (0.14, -0.1, 0.15), (0.0, 0.15, 0.15), (0.05, 0.0, 0.75)], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)], C["glow"]))
    put(case[-1:], (0, -0.36, 0))
    parts += put(case, (1.6, -0.15, 3.32), yaw=-7)
    # notebook, mug, clamp lamp
    parts += [box((-0.75, -0.55, 3.38), (1.0, 0.72, 0.09), C["metal_dark"], (0, 0, 12), bevel=0), *mat(FABRIC, box((-0.73, -0.55, 3.44), (0.9, 0.64, 0.05), mix(C["metal"], (1, 1, 1), 0.3), (0, 0, 15), bevel=0)), lathe([(0.19, 3.32), (0.21, 3.75), (0.17, 3.75), (0.15, 3.4), (0, 3.4)], C["paint"], 8)]
    put(parts[-1:], (-1.65, 0.35, 0))
    parts += put(supply_box(1.7, 0.9, 0.95, C["paint"]), (-1.4, 0.75, 1.07), yaw=-4)
    return done(dust(parts, 0, 1.2) + mat(WOOD, wood), reach=0.9)


def solar_panel():
    """Eight cells in a folding frame, aimed at the sun; charge box and cable on the stand."""
    rng = random.Random(2)
    cell = mix(C["teal_deep"], C["metal_dark"], 0.35)
    top = [box((0, 0.06, 0), (7.3, 0.14, 4.1), C["metal_dark"], bevel=0)]
    for i in range(4):
        for j in range(2):
            x0, z0 = -3.55 + i * 1.78, -1.95 + j * 1.95
            top.append(panel([(x0, 0, z0), (x0 + 1.76, 0, z0), (x0 + 1.76, 0, z0 + 1.93), (x0, 0, z0 + 1.93)], tint(cell, rng, 0.05), 0.1, 0.04, 0.02, 0.1, edge=C["steel"], out=(0, -1, 0)))
            for q in (0.6, 1.16):
                top.append(box((x0 + q, -0.11, z0 + 0.96), (0.035, 0.02, 1.7), C["steel"], bevel=0))
    for z in (-2.05, 2.05):
        top.append(box((0, 0, z), (7.5, 0.3, 0.18), C["metal"], bevel=0.03))
    for x in (-3.72, 0, 3.72):
        top.append(box((x, 0.02, 0), (0.18 if x else 0.12, 0.3, 4.1), C["metal"], bevel=0.03))
    put(top, (0, 0, 3.3), pitch=-52)
    parts = top
    for x in (-2.4, 2.4):
        parts += [beam((x, -1.7, 0.05), (x, 0.35, 3.5), 0.2, C["metal_dark"], bevel=0.03), beam((x, 1.9, 0.05), (x, 0.9, 4.0), 0.2, C["metal_dark"], bevel=0.03), beam((x, -1.75, 0.12), (x, 2.0, 0.12), 0.2, C["metal_dark"], bevel=0.03)]
        parts += [box((x, y, 0.05), (0.7, 0.6, 0.12), C["steel"], bevel=0.03) for y in (-1.8, 1.95)]
    parts += [rod((-2.4, 1.45, 1.9), (2.4, 1.45, 1.9), 0.08, C["steel"], 5), rod((-2.4, -1.2, 0.85), (2.4, -1.2, 0.85), 0.08, C["steel"], 5)]
    parts += [box((1.2, 1.6, 1.4), (1.5, 0.7, 1.2), C["paint"], edge=True), box((1.2, 1.98, 1.55), (0.9, 0.06, 0.5), C["metal_dark"], bevel=0)]
    parts += [tube([(0.7, 1.7, 0.9), (0.6, 2.0, 0.3), (0.0, 2.6, 0.08), (-1.6, 3.0, 0.08), (-3.0, 2.6, 0.08)], 0.09, C["rubber"]), tube([(0.6, 1.5, 1.9), (0.3, 1.5, 2.4), (0.05, 1.2, 3.0)], 0.06, C["rubber"], 4)]
    parts.append(put(box((0, 0, 0), (1.1, 0.9, 0.7), C["rock_dark"], bevel=0.1, crook=0.1, seed=3), (-2.4, 0.2, 0.45), yaw=20))
    return done(dust(parts, 0, 1.6), reach=0.9)


def folding_chair():
    parts = []
    for s in (-1, 1):
        parts += [rod((s * 1.05, -1.0, 0.05), (s * 1.05, 0.85, 1.95), 0.09, C["steel"], 6), rod((s * 0.95, 0.95, 0.05), (s * 0.95, -0.85, 1.75), 0.09, C["steel"], 6), rod((s * 1.05, 0.65, 1.75), (s * 1.05, 1.2, 4.0), 0.09, C["steel"], 6)]
        parts += [rod((s * 1.15, 0.0, 0.98), (s * 0.88, 0.0, 0.98), 0.13, C["metal_dark"], 6), rod((s * 1.05, -0.85, 1.75), (s * 1.05, -0.95, 2.65), 0.08, C["steel"], 6)]
        parts.append(box((s * 1.08, 0.0, 2.72), (0.3, 2.1, 0.12), C["bark"], bevel=0.04))
        parts += [box((s * 1.0, y, 0.05), (0.24, 0.24, 0.12), C["rubber"], bevel=0) for y in (-1.02, 0.96)]
    parts += [rod((-0.95, 0.85, 0.35), (0.95, 0.85, 0.35), 0.07, C["steel"], 5), rod((-1.05, -0.88, 0.2), (1.05, -0.88, 0.2), 0.07, C["steel"], 5)]
    dusk = lambda t, s: mix(C["olive"], C["earth"], 0.45 if t in (0, 1) else 0.1 + 0.2 * math.sin(t * math.pi) * math.sin(s * math.pi))
    seat = cloth([[(-1.06 + 2.12 * i / 6, -0.9 + 1.75 * j / 4, 1.86 - 0.2 * math.sin(i / 6 * math.pi) + 0.02 * j) for j in range(5)] for i in range(7)], 0.07, C["olive"], dusk)
    back = cloth([[(-1.08 + 2.16 * i / 6, 0.85 + 0.38 * j / 3 + 0.14 * math.sin(i / 6 * math.pi), 2.45 + 1.5 * j / 3) for j in range(4)] for i in range(7)], 0.07, C["olive"], dusk)
    rag = cloth([[(0.35 + 0.55 * i, 1.0 + 0.1 * j + (0.16 if j < 4 else 0.0) * -1, 4.05 - 0.28 * abs(j - 3) + 0.0) for j in range(1, 7)] for i in range(2)], 0.05, C["canvas"])
    warp(rag, lambda p: Vector((p.x, p.y + 0.12, p.z)))
    return done(dust(parts, 0, 1.0) + mat(FABRIC, [seat, back, rag]), reach=0.7)


def cable_reel():
    """Wooden drum in a crank stand; half of the cable is already laid."""
    rng = random.Random(8)
    wood, parts = [], []
    r, mid = 1.75, 2.15
    for s in (-1, 1):
        disc = []
        for i in range(5):  # boards cut to a circle
            x0, x1 = -r + i * r * 0.4, -r + (i + 1) * r * 0.4
            f = lambda x: math.sqrt(max(r * r - x * x, 0.06))
            m = (x0 + x1) / 2
            shape = [(x0 + 0.02, -f(x0)), (m, -f(m)), (x1 - 0.02, -f(x1)), (x1 - 0.02, f(x1)), (m, f(m)), (x0 + 0.02, f(x0))]
            disc += plate(shape, 0.2, tint(C["wood"], rng, 0.12), 0.04, y=0.1)
        disc += plate([(-1.4, -0.22), (1.4, -0.22), (1.4, 0.22), (-1.4, 0.22)], 0.12, C["bark"], 0.03, y=-0.1)
        wood += put(disc, (s * 1.15, 0, mid), yaw=90 * s, roll=25 + 20 * s)
        parts += bolts([(s * 1.36, math.cos(a) * 0.5, mid + math.sin(a) * 0.5) for a in (0.5, 2.6, 4.7)], (s, 0, 0), 0.1)
    ribs, x = [(0.6, -1.06)], -1.05
    while x < 1.0:
        ribs += [(1.19, x + 0.02), (1.32, x + 0.14)]
        x += 0.26
    ribs.append((0.6, 1.06))
    parts += put(lathe(ribs, C["rubber"], 14, [mix(C["rubber"], C["steel"], 0.22 if i % 2 == 0 else 0) for i in range(len(ribs))]), (0, 0, mid), pitch=90, yaw=90)
    parts.append(rod((-2.0, 0, mid), (2.0, 0, mid), 0.13, C["steel"], 7))
    for s in (-1, 1):
        parts += [beam((s * 1.75, y, 0.05), (s * 1.75, 0, mid + 0.1), 0.2, C["paint"], bevel=0.03) for y in (-1.5, 1.5)]
        parts += [box((s * 1.75, 0, 0.12), (0.24, 3.4, 0.24), C["metal_dark"], bevel=0.04), box((s * 1.75, 0, mid), (0.3, 0.5, 0.5), C["metal_dark"], bevel=0.05)]
    parts += [rod((-1.75, y, 0.14), (1.75, y, 0.14), 0.09, C["metal_dark"], 5) for y in (-1.35, 1.35)]
    parts += [beam((2.05, 0, mid), (2.05, -0.55, mid + 0.65), 0.14, C["steel"], bevel=0), rod((2.0, -0.55, mid + 0.65), (2.6, -0.55, mid + 0.65), 0.1, C["wood"], 6)]
    parts.append(tube([(0.4, -1.28, mid - 0.2), (0.42, -1.45, 0.9), (0.6, -1.9, 0.15), (1.2, -2.8, 0.09), (0.5, -3.7, 0.09), (-1.2, -3.6, 0.09), (-2.4, -4.3, 0.09)], 0.1, C["rubber"], 5, 4))
    return done(dust(parts, 0, 1.2) + mat(WOOD, dust(wood, 0.2, 1.4)), reach=0.8)


def sample_rack():
    """Three sealed sample tubes in a carrying rack: rock core, plant, glowing spores."""
    parts, glow = [], []
    for z in (0.18, 1.75):
        parts += [box((0, s * 0.62, z), (3.9, 0.14, 0.2), C["metal_dark"], bevel=0.03) for s in (-1, 1)]
        parts += [box((s * 1.9, 0, z), (0.14, 1.38, 0.2), C["metal_dark"], bevel=0.03) for s in (-1, 1)]
    parts += [box((0, 0, 0.12), (3.8, 1.2, 0.1), C["steel"], bevel=0)]
    for sx in (-1, 1):
        parts += [box((sx * 1.9, sy * 0.62, 0.95), (0.16, 0.16, 1.9), C["metal_dark"], bevel=0.02) for sy in (-1, 1)]
        parts += [rod((sx * 1.9, 0, 1.8), (sx * 1.9, 0, 3.15), 0.09, C["steel"], 5)]
    parts.append(rod((-2.0, 0, 3.15), (2.0, 0, 3.15), 0.12, C["paint"], 7))
    for i, x in enumerate((-1.2, 0, 1.2)):
        r = 0.5
        tube_ = [lathe([(r, 0.18), (r, 0.5), (r * 0.9, 0.56), (0, 0.56)], C["metal"], 10, [C["metal"], worn(C["metal"]), C["metal"], C["metal"]]),
                 lathe([(0, 2.0), (r * 0.9, 2.0), (r, 2.06), (r, 2.4), (r * 0.8, 2.5), (r * 0.35, 2.52), (r * 0.35, 2.68), (0, 2.68)], [C["paint"], C["metal"], C["metal"]][i], 10)]
        tube_ += [rod((math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, 0.5), (math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, 2.05), 0.05, C["metal_dark"], 4) for a in (0.8, 2.35, 3.9, 5.5)]
        if i == 0:  # drilled core in layers
            zs = [0.56, 0.9, 0.92, 1.25, 1.27, 1.5, 1.52, 2.0]
            tube_.append(lathe([(0.33, z) for z in zs], C["rock"], 9, [C["rock_dark"], C["rock_dark"], C["rock_light"], C["rock_light"], C["rock"], C["rock"], C["earth"], C["earth"]]))
        elif i == 1:
            tube_ += [lathe([(0.36, 0.56), (0.3, 0.75), (0, 0.8)], C["earth"], 8), tube([(0, 0, 0.75), (0.05, 0, 1.2), (-0.04, 0.03, 1.75)], 0.035, C["olive"], 4, 2)]
            for q in range(6):
                a, z = q * 2.1, 0.95 + q * 0.14
                w = Vector((math.cos(a), math.sin(a), 0))
                side = Vector((-w.y, w.x, 0)) * 0.1
                b = Vector((0, 0, z))
                p = [b, b + w * 0.18 + side + Vector((0, 0, 0.12)), b + w * 0.36 + Vector((0, 0, 0.1)), b + w * 0.18 - side + Vector((0, 0, 0.12))]
                tube_ += [make(p, [(0, 1, 2, 3)], C["teal"], face_out=(0, 0, 1)), make([v - Vector((0, 0, 0.01)) for v in p], [(0, 1, 2, 3)], C["teal_deep"], face_out=(0, 0, -1))]
        else:
            tube_.append(lathe([(0.36, 0.56), (0.3, 0.7), (0, 0.75)], C["rock_dark"], 8))
            for q, (dx, dy, z, s) in enumerate(((0.05, 0, 1.0, 0.2), (-0.12, 0.08, 1.3, 0.14), (0.1, -0.08, 1.5, 0.11), (-0.03, 0.02, 1.72, 0.07))):
                tube_ += mat(GLOW, k.blob((dx, dy, z), (s, s, s * 1.2), C["glow"], detail=1))
        parts += put(tube_, (x, 0, 0.02), yaw=i * 25)
    return done(dust(parts, 0, 0.8), reach=0.5)


def rope_post(x, rng, lean=0.0, high=3.7):
    post = [rod((x, 0, -0.8), (x + lean, 0.02, high), 0.17, C["steel"], 7), rod((x + lean * 0.9, 0.02, high - 0.02), (x + lean, 0.02, high + 0.16), 0.22, C["paint"], 7)]
    post += [lathe([(0.26, 0), (0.33, 0.08), (0.26, 0.16)], C["rope"], 7), lathe([(0.26, 0), (0.33, 0.08), (0.26, 0.16)], C["rope"], 7)]
    put(post[2], (x + lean * 0.88, 0.02, high - 0.62))
    put(post[3], (x + lean * 0.45, 0.01, high - 1.9))
    mat(FABRIC, post[2:])
    post.append(put(box((0, 0, 0), (0.95, 0.85, 0.5), tint(C["rock_dark"], rng, 0.1), bevel=0.09, crook=0.12, seed=int(x * 3)), (x + 0.1, 0.1, 0.1), yaw=x * 40)[0])
    return post


def rope_fence():
    """8 studs long, repeats along X: the second rope end lies on the first post of the next piece."""
    rng = random.Random(5)
    parts = rope_post(-4, rng) + rope_post(0, rng, 0.22)
    ropes = [hang((-4, 0, 3.12), (0.19, 0.02, 3.12), 0.34, 0.07, C["rope"], 5, 5), hang((0.19, 0.02, 3.12), (4, 0, 3.12), 0.5, 0.07, C["rope"], 5, 5), hang((-4, 0, 1.85), (0.1, 0.01, 1.85), 0.25, 0.07, C["rope"], 5, 5), hang((0.1, 0.01, 1.85), (4, 0, 1.85), 0.3, 0.07, C["rope"], 5, 5)]
    rag = cloth([[(1.7 + 0.32 * i, 0.02 + 0.07 * math.sin(j * 1.4 + i), 2.68 - 0.27 * j - 0.04 * i * j) for j in range(4)] for i in range(2)], 0.04, C["paint"], lambda t, s: mix(C["paint"], C["canvas"], 0.5 * s))
    return done(dust(parts, 0, 1.4) + mat(FABRIC, ropes + [rag]), reach=0.7)


def footbridge():
    """24 long along Y, 8 wide, top at z = 0.4 at both ends: two steel girders, planks laid across, rope rails."""
    rng = random.Random(6)
    top = lambda y: 0.4 + 0.75 * math.cos(y / 24 * math.pi)
    wood, parts, ropes = [], [], []
    count = 21
    for i in range(count):
        y = -12 + (i + 0.5) * 24 / count
        new = i in (6, 13)
        wood.append(box((rng.uniform(-0.12, 0.12), y, top(y) - 0.15), (8.0 + rng.uniform(-0.25, 0.25), 24 / count - 0.09, 0.32), C["canvas"] if new else tint(C["wood"], rng, 0.13), (math.degrees(math.atan(-0.75 * math.pi / 24 * math.sin(y / 24 * math.pi))), rng.uniform(-0.6, 0.6), rng.uniform(-0.8, 0.8)), bevel=0.05, crook=0.03, seed=i))
    cells = 8
    for s in (-1, 1):
        for i in range(cells):
            y0, y1 = -12 + i * 24 / cells, -12 + (i + 1) * 24 / cells
            hi0, hi1 = top(y0) - 0.52, top(y1) - 0.52
            lo0, lo1 = -0.35 - 1.0 * math.sin(i / cells * math.pi) ** 0.6 if i else -0.35, -0.35 - 1.0 * math.sin((i + 1) / cells * math.pi) ** 0.6 if i + 1 < cells else -0.35
            parts += [beam((s * 3.1, y0, hi0), (s * 3.1, y1, hi1), 0.34, C["metal_dark"], bevel=0.04), beam((s * 3.1, y0, lo0), (s * 3.1, y1, lo1), 0.26, C["metal_dark"], bevel=0)]
            parts.append(beam((s * 3.1, y0 if i % 2 else y1, hi0 if i % 2 else hi1), (s * 3.1, y1 if i % 2 else y0, lo1 if i % 2 else lo0), 0.16, C["steel"], bevel=0))
            if i:
                parts.append(beam((s * 3.1, y0, hi0), (s * 3.1, y0, lo0), 0.16, C["steel"], bevel=0))
        posts = [-11.3, -5.7, 0, 5.7, 11.3]
        for j, y in enumerate(posts):
            end = j in (0, 4)
            z, h = top(y), 3.7 if end else 3.2
            parts.append(rod((s * 3.95, y, z - 0.75), (s * 4.0, y, z + h), 0.18 if end else 0.13, C["paint"] if end else C["steel"], 7))
            parts.append(box((s * 3.75, y, z - 0.45), (0.8, 0.4, 0.3), C["metal_dark"], bevel=0.04))
            ropes += put(lathe([(0.2, 0), (0.28, 0.1), (0.2, 0.2)], C["rope"], 7), (s * 3.99, y, z + 2.9))
        for a, b in zip(posts, posts[1:]):
            for h, sag in ((3.0, 0.32), (1.6, 0.22)):
                ropes.append(hang((s * 3.99, a, top(a) + h), (s * 3.99, b, top(b) + h), sag, 0.09, C["rope"], 4, 4))
    for i in range(1, cells, 2):
        y = -12 + i * 24 / cells
        parts.append(beam((-3.1, y, top(y) - 0.55), (3.1, y, top(y) - 0.55), 0.24, C["metal_dark"], bevel=0))
    stones = []
    for sy in (-1, 1):  # footings
        for i, (x, w, h) in enumerate(((-3.2, 2.6, 1.6), (-0.4, 3.1, 1.4), (2.8, 2.9, 1.7))):
            stones.append(box((x, sy * 11.9, -0.95), (w, 1.9, h), tint(C["rock"], rng, 0.12), (rng.uniform(-4, 4), rng.uniform(-3, 3), rng.uniform(-7, 7)), bevel=0.16, crook=0.07, seed=i + sy * 5))
    return done(parts + mat(WOOD, wood) + mat(FABRIC, ropes) + mat(STONE, stones), reach=1.4, ground=0.05)


def signpost():
    """Three blank metal plates clamped to the front of a pipe, all level: the writing (front only, from the game) has to sit straight."""
    rng = random.Random(1)
    parts = [rod((0, 0, -0.8), (0.1, 0, 9.6), 0.2, C["steel"], 8), lathe([(0.27, 9.5), (0.27, 9.75), (0.15, 9.85), (0, 9.85)], C["metal_dark"], 8)]
    put(parts[-1], (0.1, 0, 0))
    for z, w, h, yaw, roll, way, c in ((8.4, 5.4, 1.5, 9, 0, 1, "metal"), (6.5, 4.8, 1.4, -16, 0, -1, "paint"), (4.6, 4.2, 1.3, 4, 0, 1, "metal")):
        shape = [(-0.9, -h / 2), (w - 1.6, -h / 2), (w - 0.95, 0), (w - 1.6, h / 2), (-0.9, h / 2)]
        shape = [(x * way, q) for x, q in shape]
        sign = plate(shape, 0.14, tint(C[c], rng, 0.03), 0.03, y=-0.24)
        sign += [box((0, 0, s * h * 0.28), (0.62, 0.56, 0.18), C["metal_dark"], bevel=0.03) for s in (-1, 1)]
        sign += bolts([(x * way, -0.38, q) for x in (-0.68, w - 1.75) for q in (-h * 0.32, h * 0.32)], (0, -1, 0), 0.09)
        parts += put(sign, (0.008 * z, 0, z), yaw=yaw, roll=roll)
    parts += [tube([(0.32, 0.05, 9.2), (0.36, 0.1, 7.6), (0.3, 0.12, 4.0), (0.32, 0.1, 0.6), (0.9, 0.6, 0.06), (2.0, 1.2, 0.06)], 0.05, C["rubber"], 4, 3)]
    stones = [put(box((0, 0, 0), (s, s * 0.85, s * 0.7), tint(C["rock"] if i % 2 else C["rock_dark"], rng, 0.12), (rng.uniform(-14, 14), rng.uniform(-14, 14), 0), bevel=s * 0.12, crook=0.12, seed=i), (math.cos(a) * 0.85, math.sin(a) * 0.85, s * 0.24), yaw=math.degrees(a)) for i, (a, s) in enumerate(((0.2, 1.3), (1.4, 0.9), (2.5, 1.2), (3.8, 1.5), (5.2, 1.0)))]
    return done(dust(parts, 0, 2.0) + mat(STONE, stones), reach=1.0, ground=0.06)


# ---------------------------------------------------------------- lander and landing field

def ring_panels(low, high, sides, color, rng, skip=(), colors=None, thick=0.12, amount=0.04, rim=0.13):
    """One row of plates around a faceted hull between (radius, z) and (radius, z); facet 0 looks to -Y."""
    out = []
    at = lambda i, r, z: (math.cos((i - 0.5) / sides * TAU - math.pi / 2) * r, math.sin((i - 0.5) / sides * TAU - math.pi / 2) * r, z)
    for i in range(sides):
        if i in skip:
            continue
        quad = [at(i, *low), at(i + 1, *low), at(i + 1, *high), at(i, *high)]
        a = i / sides * TAU - math.pi / 2
        c = (colors or {}).get(i, color)
        out.append(panel(quad, tint(c, rng, amount), thick, 0.035, 0.05, rim, out=(math.cos(a), math.sin(a), (low[0] - high[0]) / max(high[1] - low[1], 0.01))))
    return out


def rocket():
    """Small exploration lander, 13.8 high. Front is the hatch with its ladder; feet stand 5 from the middle."""
    rng = random.Random(7)
    n, body = 12, []
    core = [(1.9, 2.55), (2.95, 3.2), (3.2, 3.6), (3.2, 6.0), (2.85, 6.35), (2.85, 6.55), (3.0, 6.75), (2.85, 9.1), (2.05, 11.3), (1.35, 12.2), (0, 12.25)]
    body.append(lathe([(r - 0.03, z) for r, z in core[:-1]] + [(0, 12.25)], C["soot"], n, start=0.5))
    body.append(lathe([(0, 2.55), (1.9, 2.55)], C["soot"], n, start=0.5))
    cream, steel, paint = C["metal"], C["steel"], C["paint"]
    body += ring_panels((1.95, 2.6), (2.95, 3.2), n, C["metal_dark"], rng, rim=0)
    body += ring_panels((3.2, 3.6), (3.2, 6.0), n, cream, rng, skip=(0,), colors={1: steel, 11: steel, 2: steel, 10: steel, 3: steel, 9: steel})
    body += ring_panels((3.0, 6.75), (2.85, 9.05), n, cream, rng, skip=(0,), colors={4: steel, 8: paint, 7: cream})
    body += ring_panels((2.85, 9.15), (2.05, 11.25), n, cream, rng, skip=(0, 1, 11))
    body += ring_panels((2.05, 11.35), (1.35, 12.2), n, paint, rng, rim=0)
    for (r, z), h, c in (((3.32, 3.42), 0.3, C["metal_dark"]), ((3.32, 6.18), 0.26, C["metal_dark"]), ((3.06, 6.62), 0.2, C["metal_dark"]), ((2.96, 9.1), 0.14, C["metal_dark"]), ((2.16, 11.3), 0.14, C["metal_dark"])):
        body.append(lathe([(r - 0.3, z - h / 2), (r, z - h / 2), (r, z + h / 2), (r - 0.3, z + h / 2)], c, n, [c, worn(c), worn(c), c], start=0.5))
    # cockpit: three sloping panes in a heavy frame
    glow = []
    at = lambda i, r, z: Vector((math.cos((i - 0.5) / n * TAU - math.pi / 2) * r, math.sin((i - 0.5) / n * TAU - math.pi / 2) * r, z))
    for i in (-1, 0, 1):
        quad = [at(i, 2.87, 9.15), at(i + 1, 2.87, 9.15), at(i + 1, 2.07, 11.25), at(i, 2.07, 11.25)]
        mid = sum(quad, Vector()) / 4
        a = i / n * TAU - math.pi / 2
        out = Vector((math.cos(a), math.sin(a), 0.36)).normalized()
        inner = [mid + (p - mid) * 0.78 for p in quad]
        verts = quad + [p + out * 0.2 for p in quad] + [p + out * 0.2 for p in inner] + [p - out * 0.02 for p in inner]
        dark, edge = C["metal_dark"], worn(C["metal_dark"])
        faces = [(j * 4 + q, j * 4 + (q + 1) % 4, (j + 1) * 4 + (q + 1) % 4, (j + 1) * 4 + q) for j in range(3) for q in range(4)]
        frame = make(verts, faces, dark, [dark] * 4 + [edge] * 8 + [C["soot"]] * 4)
        frame.data.update()
        if sum(p.area * p.normal.dot(out) for p in frame.data.polygons if p.normal.dot(out) > 0.8 or p.normal.dot(out) < -0.8) < 0:
            frame.data.flip_normals()
        body.append(frame)
        pane = make([p + out * 0.06 for p in inner], [(0, 1, 2, 3)], C["lamp"], [mix(C["lamp"], paint, 0.45)] * 2 + [mix(C["teal_deep"], C["lamp"], 0.35)] * 2, face_out=out)
        glow += mat(GLOW, pane)
    body.append(box((0, -2.75, 11.35), (2.0, 0.6, 0.14), C["metal_dark"], (-20, 0, 0), bevel=0.03))
    # airlock with hatch, sill and ladder
    lock = [box((0, -2.75, 6.25), (2.9, 1.5, 5.1), cream, bevel=0.22, edge=True)]
    frame = [(-1.02, 4.1), (-0.78, 3.86), (0.78, 3.86), (1.02, 4.1), (1.02, 7.95), (0.6, 8.4), (-0.6, 8.4), (-1.02, 7.95)]
    lock += plate([(x * 1.17, (z - 6.1) * 1.08 + 6.1) for x, z in frame], 0.16, C["metal_dark"], 0.04, y=-3.48)
    lock += plate(frame, 0.14, paint, 0.05, y=-3.6)
    lock += put(porthole(0.85, 0.7, C["metal_dark"], 0.18), (0, -3.76, 7.35))
    lock += [put(lathe([(0.32, 0), (0.4, 0.05), (0.32, 0.1), (0.25, 0.05), (0.32, 0)], steel, 8), (0, -3.92, 5.85), pitch=90), rod((0, -3.7, 5.85), (0, -3.98, 5.85), 0.07, steel, 5), box((0, -3.94, 5.85), (0.62, 0.05, 0.07), steel, bevel=0), box((0, -3.94, 5.85), (0.07, 0.05, 0.62), steel, bevel=0)]
    lock += [box((-1.12, -3.66, z), (0.22, 0.3, 0.5), steel, bevel=0.03) for z in (4.7, 7.4)]
    lock += [box((0, -3.95, 3.72), (2.5, 1.2, 0.16), C["metal_dark"], bevel=0.04, edge=True), beam((-1.0, -4.4, 3.65), (-1.0, -3.2, 2.9), 0.14, C["metal_dark"], bevel=0), beam((1.0, -4.4, 3.65), (1.0, -3.2, 2.9), 0.14, C["metal_dark"], bevel=0)]
    for s in (-1, 1):
        lock += [rod((s * 0.62, -4.5, 3.75), (s * 0.62, -5.1, -0.05), 0.085, steel, 6), rod((s * 1.3, -3.62, 5.0), (s * 1.3, -3.62, 6.9), 0.06, C["metal_dark"], 5)]
        lock += [box((s * 1.3, -3.52, z), (0.09, 0.2, 0.09), C["metal_dark"], bevel=0) for z in (5.0, 6.9)]
    lock += [rod((-0.62, -4.56 - i * 0.092, 3.3 - i * 0.58), (0.62, -4.56 - i * 0.092, 3.3 - i * 0.58), 0.07, steel, 5) for i in range(6)]
    lamp = [box((0, -3.7, 8.85), (0.9, 0.35, 0.16), C["metal_dark"], bevel=0.03), *mat(GLOW, box((0, -3.72, 8.75), (0.7, 0.22, 0.06), C["lamp"], bevel=0))]
    # tanks at both sides
    side = []
    for s in (-1, 1):
        r = 0.98
        rows = [(0, 3.5, steel), (0.55, 3.55, steel), (r, 3.95, worn(cream)), (r, 5.0, cream), (r, 5.03, paint), (r, 5.55, paint), (r, 5.58, cream), (r, 7.35, worn(cream)), (0.55, 7.8, cream), (0, 7.85, steel)]
        tank = [lathe([(a, z) for a, z, _ in rows], cream, 10, [c for *_, c in rows])]
        tank += [lathe([(r - 0.05, z - 0.12), (r + 0.09, z - 0.12), (r + 0.09, z + 0.12), (r - 0.05, z + 0.12)], C["metal_dark"], 10) for z in (4.35, 6.8)]
        tank += [box((-s * 0.85, 0, z), (0.9, 0.7, 0.3), C["metal_dark"], bevel=0.04) for z in (4.35, 6.8)]
        tank += [tube([(0, 0, 7.75), (0, 0, 8.25), (-s * 0.5, 0, 8.5), (-s * 0.95, 0, 8.4)], 0.13, steel, 5, 2), tube([(0, 0, 3.6), (0, 0, 3.2), (-s * 0.7, 0, 2.95), (-s * 1.3, 0, 2.95)], 0.13, C["metal_dark"], 5, 2)]
        side += put(tank, (s * 3.75, 0, 0))
    # legs on the diagonals
    legs = []
    for q in range(4):
        a = math.radians(45 + 90 * q)
        w, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        root, foot = w * 3.15 + Vector((0, 0, 5.5)), w * 5.0 + Vector((0, 0, 0.45))
        joint = root.lerp(foot, 0.62)
        legs += [box((0, 0, 0), (0.7, 0.9, 1.0), C["metal_dark"], bevel=0.07, edge=True)]
        put(legs[-1], root - w * 0.05, yaw=math.degrees(a))
        legs += [rod(root, joint, 0.36, cream, 7, 0.31), rod(joint, foot, 0.19, C["metal"], 7), rod(joint + (root - joint) * 0.05, joint - (root - joint) * 0.05, 0.42, paint, 7)]
        for s in (-1, 1):
            legs.append(rod(w * 2.6 + t * s * 1.0 + Vector((0, 0, 3.3)), joint + (foot - joint) * 0.12, 0.13, steel, 6))
        legs += [put(lathe([(0.55, -0.12), (0.95, 0.0), (0.95, 0.1), (0.55, 0.26), (0.26, 0.36), (0.24, 0.62), (0, 0.66)], steel, 8, [C["earth"], C["earth"], worn(steel), steel, C["metal_dark"], C["metal_dark"], C["metal_dark"]]), foot - Vector((0, 0, 0.45)))]
        legs.append(k.tube([(*(root + w * 0.1 + t * 0.42), 0.06), (*(joint + t * 0.46), 0.06), (*(foot + t * 0.2 + Vector((0, 0, 0.3))), 0.05)], C["rubber"], sides=3, steps=2))
    # engine and two helpers
    bell = [(0.55, 2.7), (0.6, 2.3), (0.85, 2.05), (1.2, 1.5), (1.45, 0.92), (1.38, 0.95), (1.0, 1.7), (0, 2.3)][::-1]
    heat = [C["soot"], C["soot"], C["rust"], C["rust"], C["rust"], C["metal_dark"], C["steel"], C["metal_dark"]]
    engine = [lathe(bell, C["metal_dark"], 12, heat)]
    engine += [put(lathe([(0, 2.62), (0.3, 2.6), (0.5, 1.95), (0.46, 1.95), (0.2, 2.5), (0, 2.5)][::-1], C["metal_dark"], 8), (0, y, 0)) for y in (-1.45, 1.45)]
    engine += [tube([(math.cos(a) * 1.5, math.sin(a) * 1.5, 2.6), (math.cos(a) * 1.35, math.sin(a) * 1.35, 2.15), (math.cos(a) * 0.72, math.sin(a) * 0.72, 2.2)], 0.09, C["steel"], 5, 2) for a in (0.4, 2.74)]
    # back: service pack with radiator, pipes, one bag strapped on
    rear = [box((0, 3.25, 5.0), (3.0, 1.1, 2.4), steel, bevel=0.12, edge=True)] + [box((x, 3.95, 5.0), (0.09, 0.45, 1.9), C["metal_dark"], bevel=0) for x in (-1.1, -0.66, -0.22, 0.22, 0.66, 1.1)]
    rear += [tube([(x, 3.2, 6.15), (x, 3.25, 7.0), (x * 1.1, 2.98, 7.6), (x * 1.1, 2.86, 9.0)], 0.1, c, 5, 2) for x, c in ((-0.7, C["metal_dark"]), (-0.4, paint), (0.75, C["metal_dark"]))]
    rear += put(louvre(1.1, 0.8, 4, steel), (0, 3.08, 8.0), yaw=180)
    bag = [lathe([(0, -1.0), (0.4, -0.95), (0.55, -0.7), (0.52, 0), (0.55, 0.7), (0.4, 0.95), (0, 1.0)], C["canvas"], 9)]
    bag += [lathe([(0.55, z - 0.07), (0.6, z), (0.55, z + 0.07)], C["bark_dark"], 9) for z in (-0.5, 0.5)]
    fabric = mat(FABRIC, put(put(bag, pitch=90, yaw=90), (0, 3.45, 6.75)))
    # attitude thrusters, nose: docking ring, whip, blade aerial
    nose = [lathe([(1.05, 12.2), (1.05, 12.55), (0.95, 12.65), (0.7, 12.65), (0.66, 12.5), (0, 12.75)], steel, 12, [C["metal_dark"], worn(steel), steel, steel, C["metal_dark"], steel], start=0.5)]
    nose += [rod((0.75, 0.55, 12.3), (0.85, 0.62, 14.3), 0.05, C["metal_dark"], 5, 0.02), box((-0.8, 0.5, 12.75), (0.08, 0.5, 0.9), paint, (8, 0, 0), bevel=0.02)]
    for q in range(4):
        a = math.radians(45 + 90 * q)
        pod = [box((0, -0.15, 0), (0.55, 0.5, 0.75), C["metal_dark"], bevel=0.06)] + [put(lathe([(0.1, 0), (0.18, 0.24), (0, 0.1)], steel, 6), at_, yaw=y_, pitch=p_) for at_, y_, p_ in (((0.26, -0.2, 0), 90, 90), ((-0.26, -0.2, 0), -90, 90))]
        nose += put(flat(pod), (math.cos(a) * 2.62, math.sin(a) * 2.62, 10.05), yaw=math.degrees(a) + 90, pitch=-18)
    repair = [panel([(-0.55, 0, -0.4), (0.5, 0, -0.45), (0.55, 0, 0.35), (-0.5, 0, 0.42)], steel, 0.05, 0, 0.015, 0.1, out=(0, -1, 0))] + bolts([(x, -0.05, z) for x in (-0.38, 0.38) for z in (-0.28, 0.24)], (0, -1, 0), 0.06)
    body += put(repair, (math.cos(math.radians(-30)) * 3.04, math.sin(math.radians(-30)) * 3.06, 7.95), yaw=60, roll=4, pitch=-3.5)
    metal = body + lock + lamp[:1] + side + legs + engine + rear + nose

    def scorch(p, c):  # soot climbs from the engine, strongest in the middle and on the inner side of the legs
        t = (5.4 - p.z) / 3.0 + noise.noise(p * 0.9) * 0.55 - max(math.hypot(p.x, p.y) - 3.3, 0) * 0.45
        return mix(c, C["soot"], 0.8 * min(max(t, 0), 1))
    recolor([ob for ob in flat(metal) if ob.get("mat", METAL) == METAL], scorch)
    dust(legs, 0, 1.3, amount=0.4)
    return done(metal + lamp[1:] + glow + fabric, reach=1.6, shade=0.5, ground=0.05)


def landing_field():
    """30 wide: steel mats on a bed of gravel, edged with rough stone, half swallowed by the ground. Walkable, highest step 0.55."""
    rng = random.Random(11)
    metal, stones, parts = [], [], []
    rough = lambda a: 13.6 + 1.0 * math.sin(a * 2 + 0.6) + 0.7 * math.sin(a * 5 + 2)
    verts, faces, paints = [(0, 0, 0.12)], [], [mix(C["earth"], C["soot"], 0.6)]
    rings, sides = 6, 30
    for i in range(1, rings + 1):
        for q in range(sides):
            a, t = q / sides * TAU, i / rings
            r = rough(a) * t
            p = Vector((math.cos(a) * r, math.sin(a) * r, 0))
            p.z = 0.12 - 0.02 * i + 0.1 * noise.noise(p * 0.5) if i < rings else -0.45
            verts.append(p)
            c = mix(C["earth"], C["rock_light"], 0.35 + 0.35 * noise.noise(p * 0.35))
            paints.append(mix(c, C["soot"], 0.65 * max(1 - r / 8.5, 0)))
    faces += [(0, 1 + q, 1 + (q + 1) % sides) for q in range(sides)]
    faces += [(1 + (i - 1) * sides + q, 1 + i * sides + q, 1 + i * sides + (q + 1) % sides, 1 + (i - 1) * sides + (q + 1) % sides) for i in range(1, rings) for q in range(sides)]
    stones.append(make(verts, faces, C["earth"], paints, face_out=(0, 0, 1)))
    # steel mats 3.6 x 3.6 in a clipped square; three are gone, some have sunk
    size, gone = 3.6, {(2, -1), (-2, 2), (0, -2)}
    for i in range(-2, 3):
        for j in range(-2, 3):
            if abs(i) + abs(j) > 3 or (i, j) in gone:
                continue
            x, y = i * size, j * size
            h = size / 2
            base = tint(mix(C["steel"], C["metal"], 0.35), rng, 0.12) if (i, j) != (1, 1) else C["metal"]
            shape = [(-h, -h), (h, -h), (h, h), (-h, h)]
            if (i, j) == (-1, -2):
                shape = [(-h, -h), (h * 0.3, -h), (h, -h * 0.2), (h, h), (-h, h)]
            mat_ = [slab(shape, 0.08, 0.26, base, 0.06, 0.32)]
            for q in range(3):
                mat_.append(box((0, (q - 1) * 0.95, 0.36), (2.5, 0.2, 0.09), mix(base, C["metal_dark"], 0.3), bevel=0))
            mat_ += bolts([(sx * 1.45, sy * 1.45, 0.34) for sx, sy in ((-1, -1), (1, 1))], (0, 0, 1), 0.13)
            edge = abs(i) + abs(j) >= 3
            metal += put(mat_, (x, y, -0.05 if edge else 0), yaw=rng.uniform(-0.8, 0.8) * (3 if edge else 1), pitch=rng.uniform(-1, 1) * (1.4 if edge else 0.2), roll=rng.uniform(-1, 1) * (1.4 if edge else 0.2))
    # corner marks for the feet, worn paint
    for q in range(4):
        a = 45 + 90 * q
        w = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        mark = [slab([(-0.18, -1.25), (0.18, -1.25), (0.18, 1.25), (-0.18, 1.25)], 0, 0.05, C["paint"], 0.01, 0.06), slab([(-1.25, -0.18), (-0.2, -0.18), (-0.2, 0.18), (-1.25, 0.18)], 0, 0.05, C["paint"], 0.01, 0.06)]
        metal += put(mark, w * 6.2 + Vector((0, 0, 0.42)), yaw=a)
    # rough edging stones: two broken rings
    for r0, r1, count, drop in ((10.3, 12.4, 15, 0.12), (12.5, 14.6, 19, 0.4)):
        for i in range(count):
            if rng.random() < drop:
                continue
            a0, a1 = (i + 0.05) / count * TAU, (i + 0.95) / count * TAU
            m = (a0 + a1) / 2
            grow = rough(m) / 14.2
            pts = []
            for r, a in ((r0, a0), (r1, a0), (r1 * 1.02, m), (r1, a1), (r0, a1)):
                r = (r + rng.uniform(-0.35, 0.35)) * grow
                a += rng.uniform(-0.025, 0.025)
                pts.append((math.cos(a) * r, math.sin(a) * r))
            shade = tint(mix(C["rock"], C["rock_light"], rng.choice((0, 0.2, 0.5))), rng, 0.12)
            stones.append(slab(pts, -0.35, 0.35 + rng.uniform(0.18, 0.52), shade, 0.14, 0.3, mix(shade, C["rock_light"], 0.4)))
    for i in range(14):  # rubble in the gaps
        a, r, s = rng.uniform(0, TAU), rng.uniform(9.3, 14.4), rng.uniform(0.35, 0.9)
        stones.append(box((math.cos(a) * r, math.sin(a) * r, 0.12), (s, s * 0.8, s * 0.6), tint(C["rock_dark"], rng, 0.15), (rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(0, 90)), bevel=0, crook=0.18, seed=i))
    # six edge lamps
    for i in range(6):
        a = math.radians(30 + 60 * i)
        lean = -7 if i == 4 else 0
        lamp = [box((0, 0, 0.3), (1.0, 1.0, 0.7), C["rock_dark"], bevel=0.1, crook=0.04, seed=i), rod((0, 0, 0.6), (0, 0, 1.5), 0.2, C["metal_dark"], 7), lathe([(0.2, 1.48), (0.42, 1.55), (0.28, 1.68)], C["paint"], 6), lathe([(0.2, 2.28), (0.44, 2.3), (0.36, 2.46), (0, 2.54)], C["metal_dark"], 6)]
        lamp += [rod((math.cos(b) * 0.36, math.sin(b) * 0.36, 1.6), (math.cos(b) * 0.36, math.sin(b) * 0.36, 2.35), 0.04, C["metal_dark"], 4) for b in (0.5, 2.6, 4.7)]
        lamp += mat(GLOW, lathe([(0.26, 1.62), (0.26, 2.32)], C["lamp"], 6))
        parts += put(lamp, (math.cos(a) * 12.9, math.sin(a) * 12.9, 0), yaw=math.degrees(a), roll=lean)
    # pump with two hoses, one lies coiled
    pump = [box((0, 0, 1.25), (2.6, 1.6, 2.0), C["paint"], bevel=0.1, edge=True), box((0, 0, 0.2), (3.0, 2.0, 0.4), C["metal_dark"], bevel=0.05), box((0.3, 0, 2.35), (1.5, 1.2, 0.3), C["metal_dark"], bevel=0.05), rod((-0.95, 0, 2.2), (-0.95, 0, 3.1), 0.16, C["steel"], 7)]
    pump += put(louvre(1.1, 0.8, 4, C["steel"]), (0.5, -0.84, 1.35)) + [rod((s * 0.4 - 0.8, -0.8, 0.95), (s * 0.4 - 0.8, -1.15, 0.95), 0.2, C["steel"], 8) for s in (-1, 1)]
    parts += put(pump, (9.6, 9.0, 0.15), yaw=-42)
    parts.append(tube([(8.4, 8.9, 1.05), (7.8, 8.2, 0.9), (7.2, 7.0, 0.55), (6.9, 5.6, 0.52), (5.6, 5.4, 0.52), (3.6, 6.4, 0.52), (1.4, 5.8, 0.52), (1.2, 3.4, 0.52)], 0.2, C["rubber"], 6, 3))
    parts += [rod((1.2, 3.45, 0.56), (1.15, 2.7, 0.56), 0.28, C["steel"], 8), rod((1.17, 3.0, 0.56), (1.16, 2.85, 0.56), 0.36, C["paint"], 8)]
    coil = [(math.cos(i * 0.7) * (1.35 - i * 0.012), math.sin(i * 0.7) * (1.35 - i * 0.012), 0.5 + 0.024 * i) for i in range(24)]
    parts += put(tube([(-1.9, 2.4, 1.05), (-1.6, 1.4, 0.6)] + coil, 0.17, C["rubber"], 5, 1), (7.0, 10.2, 0))
    # cable between the lamps, half buried
    for i in (0, 1, 3, 4):
        a, b = math.radians(30 + 60 * i), math.radians(90 + 60 * i)
        parts.append(tube([(math.cos(a + (b - a) * t) * (12.7 + w), math.sin(a + (b - a) * t) * (12.7 + w), z) for t, w, z in ((0.03, 0, 0.4), (0.25, 1.2, 0.15), (0.5, 1.5, 0.08), (0.75, 1.0, 0.15), (0.97, 0, 0.4))], 0.08, C["rubber"], 3, 2))

    def scorch(p, c):
        r = math.hypot(p.x, p.y)
        a = math.atan2(p.y, p.x)
        t = 1.15 - r / (6.2 + 2.2 * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, 0))))
        return mix(mix(c, C["soot"], 0.8 * min(max(t, 0), 1)), C["earth"], 0.35 * min(max((r - 6.5) / 6, 0), 1))
    recolor(metal, scorch)
    return done(metal + parts + mat(STONE, stones), reach=1.2, ground=0, shade=0.5)


# ---------------------------------------------------------------- table and pictures

BUILD = {}  # model: (function, materials)


def _register(name, function, *materials):
    BUILD[name] = (function, materials)


_register("shelter", shelter, METAL, FABRIC, GLOW)
_register("mast", mast, METAL, FABRIC, GLOW)
_register("mast_dish", mast_dish, METAL)
_register("crate_case", crate_case, METAL)
_register("crate_frame", crate_frame, METAL, WOOD, FABRIC)
_register("fuel_drum", fuel_drum, METAL)
_register("field_lamp", field_lamp, METAL, GLOW)
_register("workbench", workbench, METAL, WOOD, FABRIC, GLOW)
_register("solar_panel", solar_panel, METAL)
_register("folding_chair", folding_chair, METAL, FABRIC)
_register("cable_reel", cable_reel, METAL, WOOD)
_register("sample_rack", sample_rack, METAL, GLOW)
_register("rope_fence", rope_fence, METAL, FABRIC)
_register("footbridge", footbridge, METAL, WOOD, FABRIC, STONE)
_register("signpost", signpost, METAL, STONE)
_register("rocket", rocket, METAL, FABRIC, GLOW)


def _landing_field():
    import landing2  # the plates of the village deck on natural stone; `landing_field` above is the first version
    return landing2.landing_field()


_register("landing_field", _landing_field, METAL, STONE, GLOW)

MODELS = {f"{name}_{m}": (lambda f=function, m=m: f()[m]) for name, (function, materials) in BUILD.items() for m in materials}


def picture(pieces, path, views, size=(960, 720), clay=False, ground=0.0, lens=45, near=1.0):
    """All pieces of a model on highland ground, a 5 stud dummy beside them, seen from player height."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    if not scene.world:
        world = bpy.data.worlds.new("Sky")
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.66, 0.8, 1)
        world.node_tree.nodes["Background"].inputs[1].default_value = 0.65
        scene.world = world
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        sun.data.energy, sun.data.angle, sun.data.color = 3.4, 0.05, (1, 0.93, 0.82)
        sun.rotation_euler = (0.8, 0.15, -0.75)
        bpy.context.collection.objects.link(sun)
        camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
        bpy.context.collection.objects.link(camera)
        scene.camera = camera
    points = [v.co for ob in pieces.values() for v in ob.data.vertices]
    low = Vector([min(p[i] for p in points) for i in range(3)])
    high = Vector([max(p[i] for p in points) for i in range(3)])
    if not bpy.data.objects.get("Dummy"):
        body = [box((0, 0, 3.0), (2, 1, 2), (0.5, 0.5, 0.5), bevel=0.1), box((0, 0, 4.5), (1.1, 1.1, 1.0), (0.6, 0.6, 0.6), bevel=0.2)]
        body += [box((s * 0.5, 0, 1), (0.95, 0.95, 2), (0.4, 0.4, 0.4), bevel=0.08) for s in (-1, 1)] + [box((s * 1.5, 0, 3), (0.95, 0.95, 2), (0.55, 0.55, 0.55), bevel=0.08) for s in (-1, 1)]
        dummy = k.keep(body, "Dummy")
        dummy.location = (high.x + 2.2, high.y - min(1.0, (high.y - low.y) / 2), 0)
        bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, ground))
        bpy.context.object.name = "Floor"
    for ob in [*pieces.values(), bpy.data.objects["Dummy"], bpy.data.objects["Floor"]]:
        name = next((m for m, p in pieces.items() if p == ob), ob.name)
        m = bpy.data.materials.new("Look")
        m.use_nodes = True
        m.use_backface_culling = True
        tree, shader = m.node_tree, m.node_tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = {METAL: 0.5}.get(name, 0.8)
        if ob.name == "Floor":
            shader.inputs["Base Color"].default_value = (0.13, 0.16, 0.075, 1)
        elif clay:
            shader.inputs["Base Color"].default_value = (0.5, 0.48, 0.46, 1)
        else:
            node, gamma = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeGamma")
            node.layer_name = "Col"
            gamma.inputs[1].default_value = 2.2
            tree.links.new(node.outputs[0], gamma.inputs[0])
            tree.links.new(gamma.outputs[0], shader.inputs["Base Color"])
            if name == GLOW:
                tree.links.new(gamma.outputs[0], shader.inputs["Emission Color"])
                shader.inputs["Emission Strength"].default_value = 1.0
        ob.data.materials.clear()
        ob.data.materials.append(m)
    camera = scene.camera
    camera.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = size
    middle, reach = (low + high) / 2, (high - low).length
    span = max(high.z - low.z, 0.75 * max(high.x - low.x, (high.y - low.y))) + 1.5
    for i, view in enumerate(views):
        away = Vector((view[0], view[1], 0)).normalized() * span * lens / 36 * 1.55 * near
        camera.location = Vector((middle.x, middle.y, 0)) + away + Vector((0, 0, max(5.0, high.z * 0.3) + view[2] * reach))
        camera.rotation_euler = (middle - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{path}_{i}.png"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
        k.reset()
        pieces = BUILD[name][0]()
        if set(pieces) != set(BUILD[name][1]):
            print("ERROR materials of", name, sorted(pieces))
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}"
            k.export(ob, folder / f"{name}_{m}.json", {"material": ROBLOX[m]})
        ground = {"footbridge": -4.0}.get(name, 0.0)
        picture(pieces, folder / f"{name}_clay", [(0.75, -1, 0)], clay=True, ground=ground)
        picture(pieces, folder / name, [(0.75, -1, 0), (-0.9, -0.8, 0.12), (-0.5, 1, 0.1)])
