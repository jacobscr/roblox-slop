"""blender -b --factory-startup --python tools/model/flora2.py -- OUT_DIR [plants]     (plants = keys of PLANTS)

Plants of one alien highland (docs/STIL.md, tools/model/STILPROBE.md). Every plant is built from its growth: limbs with ribs,
twigs on limbs, real leaf shapes on twigs. A plant returns its pieces, one per Roblox material, all with the same origin:
_wood (Wood), _stalk (SmoothPlastic), _leaves (SmoothPlastic, DoubleSided = true), _glow (Neon).
Leaves are single skins with soft normals. MODELS holds the single pieces under `<plant>_<piece>` for export.py.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.kdtree import KDTree

sys.path.append(str(Path(__file__).parent))
import kit as k

rgb, mix = k.rgb, k.mix
TAU = math.tau
SUNK = -0.3
UP = Vector((0, 0, 1))
C = {
    "rock_light": rgb(186, 158, 122), "rock": rgb(146, 120, 94), "rock_dark": rgb(88, 78, 74), "earth": rgb(104, 82, 62), "grass": rgb(100, 124, 70),
    "dry": rgb(156, 148, 92), "moss": rgb(72, 98, 60), "teal": rgb(50, 108, 100), "deep": rgb(30, 70, 74), "olive": rgb(122, 130, 68),
    "violet": rgb(112, 80, 78), "plum": rgb(98, 78, 58), "stem": rgb(70, 62, 40), "rust": rgb(172, 94, 52), "bark": rgb(98, 80, 66), "bark_dark": rgb(58, 48, 46), "canvas": rgb(172, 152, 114), "paint": rgb(200, 106, 52),
    "glow": rgb(96, 240, 220),
}
SHADE = (0.45, 0.42, 0.5)

# ---------------------------------------------------------------- leaves


def about(v, axis, angle):
    return Matrix.Rotation(angle, 3, axis) @ v


def polar(a, up=0.0):
    return Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up)))


class Skin:
    """Collects leaves with their own colours and soft normals, that is why a crown shades as a mass and does not flicker."""

    def __init__(self, seed=1):
        self.points, self.colors, self.normals, self.faces = [], [], [], []
        self.rng = random.Random(seed)

    def patch(self, points, faces, colors, normal, centre=None, soft=0.65):
        start = len(self.points)
        for p, c in zip(points, colors):
            n = normal
            if centre is not None:
                n = (normal * (1 - soft) + (p - centre).normalized() * soft).normalized()
            self.points.append(p)
            self.colors.append(c)
            self.normals.append(n)
        for f in faces:
            a, b, c = (points[i] for i in f[:3])
            flip = (b - a).cross(c - a).dot(self.normals[start + f[0]]) < 0
            self.faces.append([start + i for i in (f[::-1] if flip else f)])

    def frame(self, way, up):
        way = way.normalized()
        side = way.cross(up)
        side = side.normalized() if side.length > 1e-3 else way.orthogonal().normalized()
        return way, side, side.cross(way).normalized()

    def leaf(self, at, way, up, long, wide, low, tip, centre=None, fold=0.22, droop=0.1, broad=False, soft=0.65):
        """Pointed leaf, folded along the rib: 2 triangles, broad: 4."""
        way, side, n = self.frame(way, up)
        tone = self.rng.uniform(-0.1, 0.1)
        low, tip = (mix(c, (0.9, 0.86, 0.7) if tone > 0 else (0.05, 0.08, 0.1), abs(tone)) for c in (low, tip))
        end = at + way * long - n * droop * long
        half = wide / 2
        if broad:
            points = [at, at + way * long * 0.28 + side * half * 0.85 + n * fold * half, at + way * long * 0.62 + side * half - n * droop * long * 0.3 + n * fold * half, end,
                      at + way * long * 0.62 - side * half - n * droop * long * 0.3 + n * fold * half, at + way * long * 0.28 - side * half * 0.85 + n * fold * half]
            middle = mix(low, tip, 0.5)
            self.patch(points, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)], [low, middle, middle, tip, middle, middle], n, centre, soft)
        else:
            points = [at, at + way * long * 0.42 + side * half + n * fold * half, end, at + way * long * 0.42 - side * half + n * fold * half]
            middle = mix(low, tip, 0.45)
            self.patch(points, [(0, 1, 2), (0, 2, 3)], [low, middle, tip, middle], n, centre, soft)

    def spray(self, at, way, up, long, wide, low, tip, centre=None, spread=0.75, **more):
        """Twig end with three leaves: 6 triangles."""
        way, side, n = self.frame(way, up)
        self.leaf(at, way, n, long, wide, low, tip, centre, **more)
        first = self.rng.choice((-1, 1))
        for s in (-1, 1):
            turn = s * spread * self.rng.uniform(0.8, 1.35)
            self.leaf(at + way * long * (0.05 if s == first else 0.36), about(way, n, turn), n, long * self.rng.uniform(0.62, 0.86), wide * 0.9, low, tip, centre, **more)

    def strip(self, points, side, width, colors, normal=UP, centre=None, shape=None, soft=0.5):
        """Blade along points, ends in a tip: 2 triangles a step, 1 for the tip."""
        side = Vector(side).normalized()
        n = len(points) - 1
        dots, tones, faces = [], [], []
        for i, p in enumerate(points):
            t = i / n
            c = ramp(colors, t)
            if i == n:
                dots.append(Vector(p))
                tones.append(c)
                break
            w = width / 2 * (shape(t) if shape else 1 - 0.45 * t**1.5)
            dots += [Vector(p) - side * w, Vector(p) + side * w]
            tones += [c, c]
        for i in range(n - 1):
            faces += [(2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2)]
        faces.append((2 * n - 2, 2 * n - 1, 2 * n))
        self.patch(dots, faces, tones, normal, centre, soft)

    def thick(self, points, side, width, height, colors, shape, keel=None):
        """Fleshy leaf: grooved top, keel below, 6 triangles a step."""
        side = Vector(side).normalized()
        n = len(points) - 1
        for skin in (1, -1):
            dots, tones, faces = [], [], []
            for i, p in enumerate(points):
                t = i / n
                ahead = (Vector(points[min(i + 1, n)]) - Vector(points[max(i - 1, 0)])).normalized()
                up = side.cross(ahead).normalized()
                up = -up if (up.z < 0 if abs(up.z) > 0.2 else False) else up
                w, h = width / 2 * shape(t), height * shape(t)
                c = ramp(colors, t)
                dots += [Vector(p) - side * w, Vector(p) - up * h * (0.25 if skin > 0 else 1), Vector(p) + side * w]
                tones += [mix(c, C["dry"], 0.18), c, mix(c, C["dry"], 0.18)] if skin > 0 else [mix(c, C["bark_dark"], 0.35)] * 3
            for i in range(n):
                a = i * 3
                for j in (0, 1):
                    faces += [(a + j, a + j + 1, a + j + 4), (a + j, a + j + 4, a + j + 3)] if skin > 0 or j == 0 else [(a + 1, a + 2, a + 5), (a + 1, a + 5, a + 4)]
            middle = sum((Vector(p) for p in points), Vector()) / len(points)
            up = side.cross((Vector(points[-1]) - Vector(points[0])).normalized()).normalized()
            up = -up if up.z < 0 else up
            self.patch(dots, faces, tones, up * skin, middle - up * skin * width * 1.5, 0.5)

    def stick(self, points, color, sides=3):
        """Thin round stem through (point, radius) pairs."""
        rings, a = [], None
        for i, (p, r) in enumerate(points):
            ahead = (Vector(points[min(i + 1, len(points) - 1)][0]) - Vector(points[max(i - 1, 0)][0])).normalized()
            a = ahead.orthogonal() if a is None else a - ahead * a.dot(ahead)  # carried along, so the stem never twists
            a.normalize()
            b = ahead.cross(a)
            row = []
            for j in range(sides):
                d = a * math.cos(j / sides * TAU) + b * math.sin(j / sides * TAU)
                row.append(len(self.points))
                self.points.append(Vector(p) + d * r)
                self.normals.append(d)
                self.colors.append(color if not isinstance(color, list) else ramp(color, i / (len(points) - 1)))
            rings.append(row)
        for x, y in zip(rings, rings[1:]):
            for j in range(sides):
                self.faces.append([x[j], x[(j + 1) % sides], y[(j + 1) % sides], y[j]])

    def object(self, name):
        mesh = bpy.data.meshes.new(name)
        points = [(p.x, p.y, max(p.z, SUNK)) for p in self.points]
        mesh.from_pydata(points, [], self.faces)
        mesh.update()
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        ob["color"] = self.colors[0]
        k._paint(ob, [tuple(min(max(x, 0), 1) for x in c) for c in self.colors])
        mesh.normals_split_custom_set_from_vertices([tuple(n) for n in self.normals])
        return ob


def ramp(colors, t):
    t = min(max(t, 0), 1) * (len(colors) - 1)
    i = min(int(t), len(colors) - 2)
    return mix(colors[i], colors[i + 1], t - i)


# ---------------------------------------------------------------- wood


def limb(points, sides=12, steps=5, lobes=4, depth=0.14, twist=0.5, rings=0.0, seed=0, flat=1.0, name="Limb"):
    """Grown wood through (x, y, z, radius): ribs wind along it, so it never reads as a cylinder."""
    path = k.curve([tuple(p) for p in points], steps)
    bm = bmesh.new()
    rows, up, far = [], None, 0.0
    for i, p in enumerate(path):
        at = Vector(p[:3])
        ahead = (Vector(path[min(i + 1, len(path) - 1)][:3]) - Vector(path[max(i - 1, 0)][:3])).normalized()
        far += (at - Vector(path[max(i - 1, 0)][:3])).length
        if up is None:
            up = UP if abs(ahead.z) < 0.9 else Vector((0, 1, 0))
        side = ahead.cross(up).normalized()
        up = side.cross(ahead).normalized()
        r = max(p[3], 0.02) * (1 + rings * (1 if i % 2 else -1))
        row = []
        for j in range(sides):
            a = j / sides * TAU
            rib = math.cos(lobes * a + twist * far + seed) + 0.5 * math.cos((lobes + 3) * a - twist * far * 0.7 + seed * 2)
            row.append(bm.verts.new(at + (side * math.cos(a) + up * math.sin(a) * flat) * r * (1 + depth * rib * 0.7)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(sides):
            bm.faces.new((a[j], a[(j + 1) % sides], b[(j + 1) % sides], b[j]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._object(name, bm, C["bark"])


def cut(ob):
    """Everything below the ground line goes away, the edge lies flat at SUNK."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for v in bm.verts:
        v.co.z = max(v.co.z, SUNK)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z <= SUNK + 1e-4 for v in f.verts)], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def barked(ob, seed=1, moss=0.0, light=None, dark=None, shade=0.5, reach=None, moss_low=0.0, hollows=()):
    """Bark by form: ribs worn light, furrows dark, moss on what looks up, earth at the foot."""
    light, dark = light or C["bark"], dark or C["bark_dark"]
    cut(ob)
    mesh = ob.data
    around = [[] for _ in mesh.vertices]
    for e in mesh.edges:
        around[e.vertices[0]].append(e.vertices[1])
        around[e.vertices[1]].append(e.vertices[0])
    colors = []
    for i, v in enumerate(mesh.vertices):
        bend = 0.0
        if around[i]:
            middle = sum((mesh.vertices[j].co for j in around[i]), Vector()) / len(around[i])
            edge = sum((mesh.vertices[j].co - v.co).length for j in around[i]) / len(around[i])
            bend = (v.co - middle).dot(v.normal) / max(edge, 1e-4)
        worn = 0.55 + bend * 2.4 + 0.12 * noise.noise(Vector((v.co.x, v.co.y, v.co.z * 0.3)) * 1.3)
        c = mix(dark, light, min(max(worn, 0), 1))
        if worn > 0.95:
            c = mix(c, C["rock_light"], min((worn - 0.95) * 0.9, 0.32))
        c = mix(c, C["earth"], min(max(1 - (v.co.z - SUNK) / 1.6, 0), 1) * 0.6)
        if moss:
            wet = v.normal.z * 1.1 + (noise.noise(v.co * 0.4 + Vector((seed * 3.1, 0, 0))) + 0.6 * noise.noise(v.co * 1.3)) * 0.95 - (1 - moss) - max(v.co.z - 9, 0) * 0.05 + moss_low * max(1 - v.co.z / 4, 0)
            c = mix(c, mix(mix(C["moss"], C["bark"], 0.25), C["olive"], min(max(v.normal.z, 0), 1) * 0.3), min(max(wet * 6, 0), 0.92))
        for at, size in hollows:
            if (v.co - Vector(at)).length < size:
                c = mix(C["bark_dark"], (0, 0, 0), 0.45)
        colors.append(c)
    k._paint(ob, colors)
    return k.finish(ob, shade=shade, shade_color=SHADE, light=0.05, ground=0.12, reach=reach, mottled=0.05, smooth_angle=70, seed=seed)


def root(a, far, thick, rng, start=2.2, near=0.6, wave=0.5):
    """Exposed root: leaves the trunk high, runs over the ground, dives in."""
    out, side = polar(a), polar(a + math.pi / 2)
    w = [rng.uniform(-wave, wave) for _ in range(3)]
    at = [(near, start, 0.8), (near + far * 0.25, start * 0.42, 1.0), (near + far * 0.5, 0.35, 0.8), (near + far * 0.78, 0.22, 0.6), (near + far, -0.7, 0.3)]
    points = []
    for i, (r, z, t) in enumerate(at):
        p = out * r + side * (w[min(i, 2)] * r * 0.3 if i else 0)
        points.append((p.x, p.y, z, thick * t))
    return limb(points, sides=9, steps=4, lobes=3, depth=0.12, seed=a)


def carve(ob, at, size, turn=0.0):
    """Hollow in the wood."""
    tool = k.blob(at, size, C["bark_dark"], lumps=0.25, detail=2, turn=(0, 0, turn))
    m = ob.modifiers.new("Hollow", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", tool, "EXACT"
    k._select([ob])
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(tool)
    return ob


def crown(leaves, twigs, at, reach, count, sprays, tones, rise=(0.05, 0.35), flat=0.0, wind=0.0, long=2.2, wide=0.85, droop=0.12, start=0.3, sweep=TAU, face=0.0, sink=0.9, spread=0.75, wood=None, straight=False):
    """One leaf storey: twigs fan out from the branch end, leaf sprays stand on both sides of every twig."""
    rng = leaves.rng
    at = Vector(at)
    centre = at - UP * reach * sink
    for i in range(count):
        a = face + (i + rng.uniform(-0.3, 0.3)) / count * sweep
        way = polar(a, rng.uniform(*rise))
        size = reach * rng.uniform(0.72, 1.08) * (1 + wind * math.cos(a))
        middle = at + way * size * 0.55 + UP * size * 0.05
        end = at + way * size * 0.92 - UP * size * flat
        thick = 0.028 * reach
        twigs.stick([(at, thick), (end, thick * 0.3)] if straight else [(at, thick), (middle, thick * 0.65), (end, thick * 0.2)], wood or C["bark"])
        for s in range(sprays):
            t = start + (1 - start) * (s + rng.uniform(-0.2, 0.2)) / max(sprays - 1, 1)
            t = min(max(t, 0.12), 1)
            p = at.lerp(middle, t * 2) if t < 0.5 else middle.lerp(end, t * 2 - 1)
            flank = 0 if s == sprays - 1 else (0.95 if s % 2 else -0.95) * rng.uniform(0.6, 1.15)
            go = about(way, UP, flank)
            go = (go + UP * rng.uniform(-0.1, 0.22) + Vector((wind * 0.5, 0, 0))).normalized()
            inner = 1 - t
            low, tip = mix(tones[0], tones[1], t * 0.6), mix(tones[1], tones[2], min(max(t * 0.9 - 0.1 + rng.uniform(-0.25, 0.25), 0), 1))
            leaves.spray(p, go, UP, long * rng.uniform(0.8, 1.15) * (0.85 + 0.25 * inner), wide, low, tip, centre, spread=spread, droop=droop)


def frond(leaves, at, points, long, pairs, tones, stem, wide=0.5, hang=0.6, shape=None, thick=0.11, first=0.16, fold=0.15):
    """Feather leaf: rib with paired leaflets that hang by `hang`."""
    rng = leaves.rng
    path = even([Vector(at) + Vector(p) for p in points], max(5, min(pairs // 2 + 1, 8)))
    n = len(path) - 1
    leaves.stick([(p, thick * (1 - 0.8 * i / n)) for i, p in enumerate(path)], stem)
    flat = Vector((path[-1].x - path[0].x, path[-1].y - path[0].y, 0))
    side = Vector((-flat.y, flat.x, 0)).normalized()
    centre = path[0].lerp(path[-1], 0.4) - UP * long * 1.5
    for i in range(pairs):
        t = first + (1 - first) * i / (pairs - 1)
        q = min(t * n, n - 1e-4)
        p = path[int(q)].lerp(path[int(q) + 1], q % 1)
        ahead = (path[int(q) + 1] - path[int(q)]).normalized()
        size = long * (shape(t) if shape else math.sin(math.pi * min(0.12 + t * 0.86, 1)) ** 0.7)
        for s in (-1, 1):
            way = (side * s * (1 - hang * 0.55) + ahead * 0.55 - UP * hang).normalized()
            leaves.leaf(p, way, about(UP, ahead, -s * 0.3), size * rng.uniform(0.85, 1.12), wide, tones[0], ramp(tones[1:], t + rng.uniform(-0.2, 0.2)), centre, fold=fold, droop=0.12)


def even(points, count):
    path = k.curve(points, 8)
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


def beard(leaves, at, long, tones, width=0.32, threads=2):
    """Hanging moss: a few uneven threads."""
    rng = leaves.rng
    for i in range(threads):
        a = rng.uniform(0, TAU)
        p = Vector(at) + polar(a) * 0.22 * i
        far = long * rng.uniform(0.5, 1.1)
        bow = polar(rng.uniform(0, TAU)) * 0.16 * far
        leaves.strip([p + UP * 0.15, p - UP * far * 0.35 + bow * 0.5, p - UP * far * 0.7 + bow, p - UP * far + bow * 0.7], polar(a + 1.2), width * rng.uniform(0.7, 1.3), tones, polar(a), shape=lambda t: 0.6 + 0.8 * t if t < 0.5 else 0.8)


def scaled(size):
    """Moves the points of a plan, that gives a second stance from the same growth."""
    return lambda *p: (p[0] * size[0], p[1] * size[1], p[2] * size[2], *p[3:])


def pieces(name, **parts):
    result = {}
    for key, ob in parts.items():
        ob.name = f"{name}_{key}"
        result[key] = ob
    return result


TEAL = (C["deep"], C["teal"], mix(C["teal"], C["olive"], 0.5))
OLIVE = (mix(C["moss"], C["bark_dark"], 0.35), mix(C["moss"], C["olive"], 0.5), mix(C["olive"], C["dry"], 0.35))
GREEN = (mix(C["moss"], C["bark_dark"], 0.4), mix(C["moss"], C["grass"], 0.55), mix(C["olive"], C["grass"], 0.3))
STRAW = (mix(C["olive"], C["bark_dark"], 0.4), mix(C["olive"], C["dry"], 0.15), mix(C["dry"], C["olive"], 0.3))
RUST = (mix(C["rust"], C["bark_dark"], 0.55), mix(C["rust"], C["bark_dark"], 0.25), mix(C["rust"], C["dry"], 0.35))

# ---------------------------------------------------------------- tree A: highland tree


def tree_highland(name="tree_highland", tones=TEAL, size=(1, 1, 1), seed=5):
    """Two stems wound round each other, split and pulled downwind (+X). Flat storeys of leaves, one dead arm, roots gripping the ground."""
    g = scaled(size)
    rng = random.Random(seed)
    leaves, twigs = Skin(seed), Skin(seed + 1)
    one = [(-0.5, 0, -0.8, 1.55), (-0.95, 0.5, 2.4, 1.2), (-0.2, 1.0, 5, 1.05), (0.95, 0.5, 8, 0.98), (0.5, -0.4, 11.5, 0.86), (1.7, -0.9, 15, 0.7), (4.2, -0.6, 18.4, 0.5), (5.6, 0.4, 22.4, 0.28)]
    two = [(0.7, 0.1, -0.8, 1.45), (0.95, -0.45, 2.4, 1.15), (0.2, -0.85, 5, 1.05), (-0.95, -0.2, 8, 0.92), (-2.7, 0.7, 10.6, 0.72), (-4.0, 1.0, 13.6, 0.52), (-3.4, 1.2, 17.2, 0.28)]
    wood = [limb([g(*p) for p in one], seed=1), limb([g(*p) for p in two], seed=2)]
    storeys = (  # end of the branch, reach, where it leaves the stem
        ((8.6, -1.6, 19.4), 5.0, (4.0, -0.6, 18.0)), ((5.8, 0.5, 23.6), 5.4, (5.3, 0.2, 21.5)), ((3.4, -5.0, 15.9), 4.2, (1.4, -0.8, 14.0)),
        ((3.6, 4.4, 18.2), 4.3, (1.9, -0.8, 15.4)), ((-3.2, 1.2, 18.0), 4.7, (-3.5, 1.2, 16.6)), ((-6.6, -1.6, 14.6), 3.5, (-3.6, 0.9, 12.6)), ((9.0, 3.0, 15.7), 3.2, (2.6, -0.9, 16.2)),
    )
    for end, reach, start in storeys:
        (x, y, z), (a, b, c) = g(*end), g(*start)
        wood.append(limb([(a, b, c, 0.4), ((a + x) / 2, (b + y) / 2, c + (z - c) * 0.25 - 0.2, 0.3), (x, y, z, 0.15)], sides=7, steps=4, lobes=2, depth=0.1))
        crown(leaves, twigs, (x, y, z), reach, 6 if reach > 4 else 5, 7, tones, rise=(0.0, 0.24), wind=0.16, flat=0.02, long=2.05, wide=0.8, face=rng.uniform(0, 1))
    wood.append(limb([g(-2.4, 0.6, 10.3, 0.5), g(-4.6, -0.2, 11.0, 0.36), g(-6.2, -1.2, 10.6, 0.26), g(-7.3, -1.5, 11.5, 0.12)], sides=7, steps=4, lobes=2))
    wood.append(limb([g(-5.4, -0.7, 10.8, 0.22), g(-6.0, 0.2, 11.9, 0.15), g(-6.0, 0.6, 12.9, 0.05)], sides=6, steps=3, lobes=2))
    for i in range(7):
        a = i / 7 * TAU + rng.uniform(-0.3, 0.3)
        wood.append(root(a, rng.uniform(3.4, 6.2) * (1.25 if math.cos(a) < -0.3 else 1), rng.uniform(0.5, 0.75), rng, start=rng.uniform(1.6, 2.8)))
    trunk = k.fuse(wood, voxel=0.15, triangles=1370, smooth=2, name="Wood")
    barked(trunk, 5, moss=0.35, moss_low=0.4, reach=3)
    return pieces(name, wood=k.keep([trunk, twigs.object("Twigs")]), leaves=leaves.object("Leaves"))


def tree_highland_olive():
    """Green-olive form: leans to the other side in depth, wider and lower, other roots and leaves."""
    return tree_highland("tree_highland_olive", GREEN, (1.12, -1, 0.92), 25)


def tree_highland_young():
    """One whip pressed over by the wind, three small storeys only on the lee side."""
    leaves, twigs = Skin(15), Skin(16)
    wood = [limb([(0, 0, -0.6, 0.5), (-0.55, 0.1, 1.8, 0.34), (-0.5, 0.0, 4.2, 0.27), (0.6, -0.1, 6.6, 0.19), (2.3, 0, 8.4, 0.08)], sides=8, lobes=3)]
    for a, far in ((0.4, 1.5), (2.4, 1.9), (4.3, 1.4)):
        wood.append(root(a, far, 0.2, leaves.rng, start=0.7, near=0.15))
    for (x, y, z), reach, (a, b, c) in (((2.5, 0, 8.6), 2.5, (1.9, 0, 8.1)), ((1.4, -1.2, 5.6), 2.1, (-0.3, 0, 4.8)), ((0.9, 1.3, 6.8), 1.8, (0.3, 0, 6.1)), ((-1.3, -0.3, 4.3), 1.2, (-0.55, 0, 3.6))):
        wood.append(limb([(a, b, c, 0.16), (x, y, z, 0.07)], sides=6, steps=3, lobes=2))
        crown(leaves, twigs, (x, y, z), reach, 5 if reach > 1.5 else 4, 4, (C["teal"], C["teal"], C["olive"]), rise=(0.0, 0.35), wind=0.2, long=1.4, wide=0.6)
    trunk = k.fuse(wood, voxel=0.07, triangles=420, smooth=2, name="Wood")
    barked(trunk, 7, moss=0.15, reach=1.2)
    return pieces("tree_highland_young", wood=k.keep([trunk, twigs.object("Twigs")]), leaves=leaves.object("Leaves"))


# ---------------------------------------------------------------- tree B: rust tree


def whorl(leaves, at, count, long, tones, rng, up=0.45, pairs=15, leaflet=2.0, old=0):
    """Fronds round a growing point: young ones stand, old ones hang."""
    for i in range(count):
        a = i * 2.4 + rng.uniform(-0.25, 0.25)
        age = i / max(count - 1, 1)
        size = long * (0.72 + 0.35 * math.sin(math.pi * min(age + 0.25, 1))) * rng.uniform(0.9, 1.1)
        rise = size * (up * (1 - age) + 0.1)
        out, side = polar(a), polar(a + math.pi / 2) * rng.uniform(-0.12, 0.12) * size
        points = [(0, 0, 0), out * size * 0.16 + UP * rise * 0.72, out * size * 0.44 + UP * rise * 0.85 + side * 0.4, out * size * 0.66 - UP * size * (0.06 + 0.2 * age) + side, out * size * 0.74 - UP * size * (0.36 + 0.24 * age) + side]
        shade = tones if i >= 2 else (mix(tones[0], C["olive"], 0.4), mix(tones[1], C["olive"], 0.45), C["olive"])
        frond(leaves, at, points, leaflet, pairs, shade, mix(C["rust"], C["bark_dark"], 0.55), wide=0.6, hang=0.5, thick=0.11)


def tree_rust():
    """Mast tree on stilt roots: thin ringed stem, three heads of hanging rust fronds at different heights."""
    rng = random.Random(9)
    leaves = Skin(9)
    main = [(0.0, 0, 2.6, 0.85), (-0.5, 0.1, 7, 0.68), (-0.7, 0.2, 13, 0.58), (0.1, 0.1, 19, 0.5), (1.3, 0, 25, 0.44), (1.8, 0, 29.6, 0.5)]
    wood = [limb(main, sides=11, steps=9, lobes=5, depth=0.07, twist=0.05, rings=0.055)]
    wood.append(limb([(-0.3, 0.1, 16.4, 0.42), (-2.0, -0.7, 17.6, 0.36), (-3.4, -1.3, 20.0, 0.34), (-3.7, -1.4, 22.2, 0.38)], sides=9, steps=6, lobes=4, depth=0.07, rings=0.05))
    wood.append(limb([(0.7, 0, 21.6, 0.36), (2.6, 1.2, 22.4, 0.3), (4.0, 1.9, 24.2, 0.28), (4.2, 2.0, 25.4, 0.32)], sides=9, steps=5, lobes=4, depth=0.07, rings=0.05))
    for i in range(7):  # stilts
        a = i / 7 * TAU + rng.uniform(-0.25, 0.25)
        far, high = rng.uniform(2.1, 3.3), rng.uniform(3.2, 5.6)
        out = polar(a)
        wood.append(limb([(out.x * 0.3 - 0.2, out.y * 0.3, high, 0.32), (out.x * far * 0.62, out.y * far * 0.62, high * 0.62, 0.27), (out.x * far, out.y * far, high * 0.12, 0.25), (out.x * far * 1.06, out.y * far * 1.06, -0.8, 0.2)], sides=7, steps=4, lobes=2, depth=0.1))
    trunk = k.fuse(wood, voxel=0.13, triangles=1080, smooth=1, name="Wood")
    barked(trunk, 9, moss=0.1, moss_low=0.3, reach=2, light=mix(C["bark"], C["rock"], 0.35))
    whorl(leaves, (1.8, 0, 29.7), 11, 9.6, RUST, rng, up=0.5)
    whorl(leaves, (-3.7, -1.4, 22.3), 7, 7.2, RUST, rng, pairs=12, leaflet=1.7)
    whorl(leaves, (4.2, 2.0, 25.5), 5, 5.8, RUST, rng, pairs=10, leaflet=1.5)
    dead = (C["bark_dark"], C["bark"], C["canvas"])
    for a, at in ((0.8, (1.7, 0, 29.0)), (2.9, (1.6, 0, 28.7)), (5.0, (1.7, 0, 28.8))):  # last year's fronds hang along the stem
        out = polar(a)
        frond(leaves, at, [(0, 0, 0), out * 1.3 - UP * 0.6, out * 1.6 - UP * 3.5, out * 1.2 - UP * 6.2], 1.0, 9, dead, C["bark_dark"], wide=0.4, hang=0.95, thick=0.09)
    return pieces("tree_rust", wood=trunk, leaves=leaves.object("Leaves"))


def tree_rust_young():
    """No stem yet: a stub on first stilts, a tall vase of upright fronds, tips just turning over."""
    rng = random.Random(19)
    leaves = Skin(19)
    wood = [limb([(-0.12, 0, 0.0, 0.62), (0.0, 0, 1.2, 0.48), (0.1, 0, 2.6, 0.52)], sides=9, steps=5, lobes=5, depth=0.08, rings=0.07)]
    for i in range(5):
        a = i / 5 * TAU + rng.uniform(-0.3, 0.3)
        out = polar(a)
        wood.append(limb([(out.x * 0.2, out.y * 0.2, 1.0 + 0.25 * (i % 3), 0.2), (out.x * 0.95, out.y * 0.95, 0.5, 0.17), (out.x * 1.7, out.y * 1.7, -0.6, 0.1)], sides=6, steps=3, lobes=2))
    trunk = k.fuse(wood, voxel=0.08, triangles=380, smooth=1, name="Wood")
    barked(trunk, 19, moss=0.1, reach=1)
    for i in range(9):
        a = i * 2.4 + rng.uniform(-0.2, 0.2)
        size = 7.6 * rng.uniform(0.8, 1.08) * (0.8 if i > 6 else 1)
        lean = 0.12 + 0.5 * i / 9
        out = polar(a)
        points = [(0, 0, 0), out * size * lean * 0.3 + UP * size * 0.4, out * size * lean * 0.75 + UP * size * (0.86 - 0.25 * lean), out * size * (lean * 1.15 + 0.12) + UP * size * (0.98 - 0.55 * lean), out * size * (lean * 1.3 + 0.2) + UP * size * (0.86 - 0.8 * lean)]
        frond(leaves, (0.1, 0, 2.5), points, 1.35, 13, RUST if i > 3 else (C["moss"], C["olive"], mix(C["olive"], C["rust"], 0.6)), mix(C["rust"], C["bark_dark"], 0.5), wide=0.45, hang=0.25, thick=0.08, first=0.26)
    for a in (0.5, 2.3, 3.7, 5.4):
        out = polar(a)
        frond(leaves, (0.1, 0, 2.4), [(0, 0, 0), out * 0.8 + UP * 0.2, out * 1.25 - UP * 0.9, out * 1.3 - UP * 2.1], 1.05, 6, (C["bark_dark"], C["bark"], C["canvas"]), C["bark_dark"], wide=0.34, hang=0.55, thick=0.05)
    return pieces("tree_rust_young", wood=trunk, leaves=leaves.object("Leaves"))


# ---------------------------------------------------------------- tree C: old moss tree


def tree_moss(name="tree_moss", tones=OLIVE, size=(1, 1, 1), seed=13):
    """Very old and wide: fat hollow trunk, arms almost lying in the air, olive crown with holes, beards of moss."""
    g = scaled(size)
    rng = random.Random(seed)
    leaves, twigs = Skin(seed), Skin(seed + 1)
    wood = [limb([g(0, 0, -0.8, 3.0), g(-0.3, 0.1, 2, 2.2), g(-0.7, 0.1, 4.6, 1.95), g(-0.4, 0, 7, 1.75)], sides=18, lobes=5, depth=0.2, twist=0.22, seed=3)]
    arms = (
        [(-0.7, 0, 5.4, 1.25), (-3.6, -1.0, 7.4, 0.95), (-6.8, -2.6, 7.8, 0.72), (-9.6, -2.8, 9.6, 0.42)], [(0.1, 0, 5.8, 1.3), (3.0, 0.8, 8.4, 1.0), (6.4, 1.0, 8.8, 0.74), (9.2, 0.0, 10.8, 0.4)],
        [(-0.4, 0, 6.2, 1.15), (0.6, -2.6, 9.0, 0.85), (2.4, -5.4, 9.8, 0.6), (3.0, -7.4, 11.4, 0.34)], [(-0.5, 0, 6.2, 1.2), (-1.6, 2.4, 9.4, 0.9), (-3.4, 4.8, 11.0, 0.6), (-4.0, 6.6, 12.8, 0.34)], [(-0.4, 0, 6.6, 1.0), (0.4, 0.6, 10.0, 0.72), (-0.4, 0.4, 13.0, 0.42)],
    )
    arms = [[g(*p) for p in arm] for arm in arms]
    for i, arm in enumerate(arms):
        wood.append(limb(arm, sides=11, steps=5, lobes=3, depth=0.16, twist=0.3, seed=i))
    heads = (
        ((-10.0, -3.0, 10.2), 3.6, (-8.4, -2.7, 8.7)), ((-6.4, -5.0, 10.6), 3.2, (-5.8, -2.1, 7.7)), ((-6.0, 0.6, 11.4), 3.5, (-4.4, -1.4, 7.6)), ((9.6, -0.4, 11.4), 3.7, (8.4, 0.3, 10.2)), ((6.4, 3.8, 11.4), 3.4, (5.2, 1.0, 8.7)),
        ((3.3, -7.8, 12.0), 3.5, (2.9, -7.0, 11.0)), ((5.6, -3.6, 12.6), 3.3, (1.6, -4.2, 9.5)), ((-4.2, 7.0, 13.4), 3.6, (-3.9, 6.3, 12.5)), ((-0.6, 0.4, 15.0), 4.2, (-0.3, 0.4, 12.6)), ((1.8, 4.0, 13.8), 3.2, (0.2, 0.6, 10.8)),
    )
    for end, reach, start in heads:
        (x, y, z), (a, b, c) = g(*end), g(*start)
        wood.append(limb([(a, b, c, 0.36), ((a + x) / 2 + 0.3, (b + y) / 2, (c + z) / 2 - 0.2, 0.26), (x, y, z - 0.4, 0.14)], sides=6, steps=3, lobes=2))
        crown(leaves, twigs, (x, y, z - 0.5), reach, 6, 5, tones, rise=(0.0, 0.95), straight=True, long=1.75, wide=0.72, droop=0.16, sink=0.45, face=rng.uniform(0, 1), start=0.42)
    for i in range(8):
        a = i / 8 * TAU + rng.uniform(-0.25, 0.25)
        wood.append(root(a, rng.uniform(3.0, 5.2), rng.uniform(0.75, 1.15), rng, start=rng.uniform(1.8, 3.0), near=1.5))
    trunk = k.fuse(wood, voxel=0.18, triangles=1000, smooth=1, name="Wood")
    carve(trunk, g(-0.6, -2.3, 2.5), (1.7, 2.3, 3.4))
    barked(trunk, 13, moss=0.62, moss_low=0.3, reach=3.5, hollows=((g(-0.6, -1.35, 2.5), 1.15),))
    hang = (C["moss"], mix(C["moss"], C["dry"], 0.45), mix(C["dry"], C["moss"], 0.3))
    for arm in arms[:4]:
        path = even([Vector(p[:3]) for p in arm], 8)
        for i in (3, 4, 5, 6, 7):
            if rng.random() < 0.7:
                beard(leaves, path[i] - UP * 0.35 + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0)), rng.uniform(1.6, 4.8), hang, width=0.24, threads=3)
    return pieces(name, wood=k.keep([trunk, twigs.object("Twigs")]), leaves=leaves.object("Leaves"))


def tree_moss_olive():
    """Dry yellow-olive form, mirrored and lower."""
    return tree_moss("tree_moss_olive", STRAW, (-1.08, 1, 0.93), 33)


def tree_moss_young():
    """Several thin stems from one foot, open at the bottom, loose olive tops. No moss yet."""
    leaves, twigs = Skin(23), Skin(24)
    rng = leaves.rng
    wood = [limb([(0, 0, -0.6, 0.75), (0, 0, 0.6, 0.55)], sides=9, lobes=4)]
    stems = (((-2.6, -0.4, 7.4), 2.1), ((1.9, 0.9, 8.2), 2.3), ((0.6, -2.3, 5.8), 1.9), ((-0.6, 2.2, 6.4), 1.8))
    for i, ((x, y, z), reach) in enumerate(stems):
        wood.append(limb([(x * 0.06, y * 0.06, 0, 0.42), (x * 0.22, y * 0.22, z * 0.35, 0.3), (x * 0.75, y * 0.6, z * 0.7, 0.21), (x, y, z - 0.3, 0.1)], sides=7, steps=4, lobes=3, seed=i))
        crown(leaves, twigs, (x, y, z - 0.4), reach, 6, 4, (C["moss"], C["olive"], C["dry"]), rise=(0.0, 0.95), long=1.35, wide=0.72, sink=0.4, face=i, start=0.35)
    crown(leaves, twigs, (0.75, 0.35, 5.2), 1.3, 4, 3, (C["moss"], C["olive"], C["dry"]), rise=(0.0, 0.5), long=1.2, wide=0.66)
    for i in range(4):
        wood.append(root(i * 1.6 + 0.4, rng.uniform(1.2, 2.0), 0.24, rng, start=0.7, near=0.3))
    trunk = k.fuse(wood, voxel=0.09, triangles=520, smooth=2, name="Wood")
    barked(trunk, 23, moss=0.3, moss_low=0.3, reach=1.2)
    return pieces("tree_moss_young", wood=k.keep([trunk, twigs.object("Twigs")]), leaves=leaves.object("Leaves"))


# ---------------------------------------------------------------- the giant


def shelf(at, a, long, wide, pose, seed, tones):
    """Broad leaf to stand on: firm along the midrib, border thin and torn, edges droop and the tip hangs. `pose` = rise, roll,
    droop of the edges, hang of the tip, sideways sweep. Gives the leaf, its rib lines and the underside of its midrib."""
    rng = random.Random(seed)
    rise, roll, droop, hang, sweep = pose
    out, side = polar(a), polar(a + math.pi / 2)
    at = Vector(at)
    rows = 12
    across = (-1, -0.72, -0.4, -0.06, 0.06, 0.4, 0.72, 1)
    m = len(across) - 1
    under = mix(mix(tones[1], tones[2], 0.7), C["canvas"], 0.22)
    bm = bmesh.new()
    tone, grids = {}, []
    tears, shift = {}, {}
    for s in (-1, 1):  # long quiet stretches, one wide bite and one or two slits, all leaning
        tears[s] = [0.05 + 0.05 * math.sin(i * 0.8 + seed * s) + rng.uniform(0, 0.03) for i in range(rows + 1)]
        shift[s] = [rng.uniform(-0.34, 0.34) for _ in range(rows + 1)]
        bite = rng.choice((3, 4, 7, 8))
        tears[s][bite] = rng.uniform(0.24, 0.34)
        tears[s][bite + 1] = rng.uniform(0.16, 0.24)
        for i in rng.sample([i for i in (3, 5, 6, 9, 10, 11) if abs(i - bite - 0.5) > 1.6], rng.choice((1, 1, 2))):
            tears[s][i] = rng.uniform(0.3, 0.42)
    sheet = []  # the middle of the blade: place, thickness, thickness of the keel
    for i in range(rows + 1):
        t = i / rows
        w = wide / 2 * (0.3 + 0.7 * math.sin(math.pi / 2 * min(t / 0.32, 1))) * (1 if t < 0.42 else math.sqrt(max(1 - ((t - 0.42) / 0.6) ** 2, 0)))
        row = []
        for v in across:
            s = 1 if v > 0 else -1
            reach = abs(v)
            rib = reach < 0.1
            if reach > 0.65:
                reach *= 1 - tears[s][i]
            along = t * long + reach * w * (0.32 if t > 0.1 else -0.4 * (1 - t * 10))
            if 0 < i < rows and abs(v) > 0.65:
                along += shift[s][i] * (1 if abs(v) > 0.9 else 0.45) * long / rows
            off = s * reach * w * (1 if not rib else 0.35 / max(w, 0.35) / 0.06 * (1 - 0.7 * t))
            q = along / long
            z = rise * along + roll * off * min(q * 2, 1) - hang * long * max(q - 0.55, 0) ** 2
            z += 0.05 * wide * math.sin(math.pi * min(reach / 0.8, 1)) - droop * wide * max(reach - 0.42, 0) ** 2 * min(t * 4, 1)
            z += (1 if i % 2 else -1) * 0.05 * math.sin(math.pi * min(reach, 1)) + (0.1 if rib else 0) + math.sin(q * 5 + seed + s) * 0.16 * reach
            body = 0.045 + 0.27 * max(1 - reach, 0) ** 1.4 * (1 - 0.65 * t)
            row.append((at + out * along + side * (off + sweep * long * q * q) + UP * z, body, reach, 0.6 * (1 - t) ** 1.2 if rib else 0))
        sheet.append(row)
    for level in (1, -1):
        grid = []
        for i in range(rows + 1):
            row = []
            for x, v in enumerate(across):
                p, body, reach, keel_ = sheet[i][x]
                rib = abs(v) < 0.1
                along = sheet[min(i + 1, rows)][x][0] - sheet[max(i - 1, 0)][x][0]
                aside = sheet[i][min(x + 1, m)][0] - sheet[i][max(x - 1, 0)][0]
                n = along.cross(aside).normalized()
                n = -n if n.z < 0 else n
                corner = bm.verts.new(p + n * (level * body - (keel_ if level < 0 else 0)))
                if level > 0:
                    c = mix(tones[1], tones[2], 0.62) if rib else mix(mix(tones[1], tones[2], 0.35 + 0.3 * reach), tones[0], 0.0 if i % 2 else 0.09)
                else:
                    c = mix(under, C["canvas"], 0.08) if rib else mix(under, tones[1], 0.25 * reach)
                edge = max(0 if rib else (abs(v) - 0.4) / 0.6, (i / rows - 0.72) / 0.28 * 0.9, 0)
                c = mix(c, C["plum"], min(edge ** 1.9 * 0.95, 0.95)) if level > 0 else mix(c, C["violet"], min(0.14 + 0.78 * edge + 0.2 * i / rows, 0.92))
                tone[corner] = c
                row.append(corner)
            grid.append(row)
        grids.append(grid)
    top, low = grids
    holes = set()
    while len(holes) < 2:
        cell = (rng.choice((3, 4, 5, 6, 7, 8)), rng.choice((1, 5)))
        if all(abs(cell[0] - h[0]) > 1 for h in holes):
            holes.add(cell)
    for i in range(rows):
        for j in range(m):
            skins = [(g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]) for g in (top, low)]
            if (i, j) not in holes:
                for q in ((0, 1, 2), (0, 2, 3)):  # both sides split along the same line, so they never cross
                    bm.faces.new([skins[0][x] for x in q])
                    bm.faces.new([skins[1][x] for x in q[::-1]])
                continue
            pull = [rng.uniform(0.3, 0.75) for _ in range(6)]
            rims = []
            for q in skins:  # six-sided hole, its wall dark like a cut
                middle = sum((v.co for v in q), Vector()) / 4
                corners = [q[0].co, (q[0].co + q[1].co) / 2, q[1].co, q[2].co, (q[2].co + q[3].co) / 2, q[3].co]
                rim = [bm.verts.new(x.lerp(middle, f if n % 3 != 1 else f * 0.6)) for n, (x, f) in enumerate(zip(corners, pull))]
                for v in rim:
                    tone[v] = mix(tones[1], C["bark_dark"], 0.35)
                rims.append(rim)
            for (n, o), around in (((0, 1), (2, 1, 0)), ((1, 2), (3, 2)), ((2, 3), (5, 4, 3)), ((3, 0), (0, 5))):
                bm.faces.new((skins[0][n], skins[0][o], *(rims[0][x] for x in around)))
                bm.faces.new((skins[1][o], skins[1][n], *(rims[1][x] for x in around[::-1])))
            for n in range(6):
                o = (n + 1) % 6
                bm.faces.new((rims[0][n], rims[0][o], rims[1][o], rims[1][n]))
        for j in (0, m):
            bm.faces.new((top[i][j], low[i][j], low[i + 1][j], top[i + 1][j]))
    for i in (0, rows):
        for j in range(m):
            bm.faces.new((top[i][j], low[i][j], low[i][j + 1], top[i][j + 1]))
    ribs = []
    for i in range(1, rows - 1, 2):
        for x, y, z in ((3, 2, 1), (4, 5, 6)):
            ribs.append((out, 1 - 0.5 * i / rows, [low[i][x].co.copy(), low[i][y].co.copy(), low[i][y].co.lerp(low[i][z].co, 0.75)]))
    keel = [(low[i][3].co + low[i][4].co) / 2 for i in range(rows)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.verts.index_update()
    colors = [tone[v] for v in bm.verts]
    ob = k._object("Shelf", bm, tones[1])
    k._paint(ob, colors)
    return ob, ribs, keel


def rib_lines(skin, blades, ribs):
    """Ribs below the leaves in the leaf's own painted colour and normal, a little lighter at the keel, gone before the border."""
    mesh = blades.data
    paint_ = mesh.color_attributes["Col"].data
    tree = KDTree(len(mesh.vertices))
    for v in mesh.vertices:
        if v.normal.z < 0.1:
            tree.insert(v.co, v.index)
    tree.balance()
    for out, size, line in ribs:
        points, colors, normals = [], [], []
        for p, deep, half, more in zip(line, (0.26, 0.17, 0.0), (0.2, 0.14, 0.02), (0.13, 0.08, 0.0)):
            i = tree.find(p)[1]
            base, n = tuple(paint_[i].color[:3]), mesh.vertices[i].normal
            n = n if n.z < 0 else -UP
            for step, d in ((1, -0.05), (0, deep * size), (-1, -0.05)):
                points.append(p + out * half * size * step + n * (d if deep else 0.012))
                colors.append(tuple(min(x * (1 + (more if step == 0 else 0)), 1) for x in base))
                normals.append((n + out * 0.22 * step).normalized())
        start = len(skin.points)
        for a in (0, 3):
            for b in (0, 1):
                for f in ((a + b, a + b + 1, a + b + 4), (a + b, a + b + 4, a + b + 3)):
                    u, v, w = (points[x] for x in f)
                    skin.faces.append([start + x for x in (f if (v - u).cross(w - u).dot(normals[f[0]]) > 0 else f[::-1])])
        skin.points += points
        skin.colors += colors
        skin.normals += normals


def sliver(skin, at, way, normal, long, wide, high, color):
    """Closed drop of light, pointed at both ends, lies half in the surface."""
    way = (way - normal * way.dot(normal)).normalized()
    side = way.cross(normal).normalized()
    points = [at - way * long / 2, at + way * long / 2]
    ring = [at + side * wide / 2, at + normal * high, at - side * wide / 2, at - normal * high]
    start = len(skin.points)
    for p in points + ring:
        skin.points.append(p)
        skin.normals.append((p - at).normalized())
        skin.colors.append(color)
    for n in range(4):
        o = (n + 1) % 4
        for end in (0, 1):
            f = (end, 2 + n, 2 + o)
            u, v, w = ((points + ring)[x] for x in f)
            skin.faces.append([start + x for x in (f if (v - u).cross(w - u).dot((u + v + w) / 3 - at) > 0 else f[::-1])])


def plume(skin, at, a, long, wide, up, fall, tones, steps=5):
    """Smaller arched leaf with a folded midrib: rises by `up`, falls over by `fall`."""
    out, side = polar(a), polar(a + math.pi / 2)
    path = even([at, at + out * long * 0.22 + UP * long * up * 0.6, at + out * long * 0.62 + UP * long * up, at + out * long + UP * long * (up - fall)], steps)
    points, colors, normals, faces = [], [], [], []
    for i, p in enumerate(path):
        t = i / steps
        ahead = (path[min(i + 1, steps)] - path[max(i - 1, 0)]).normalized()
        n = ahead.cross(side)
        half = wide / 2 * (0.16 + 0.84 * math.sin(math.pi * min(0.08 + t * 0.92, 1)) ** 0.8) if 0 < i < steps else wide * 0.09 * (i == 0)
        jag = skin.rng.uniform(0.7, 1.05)
        for x in (-1, 0, 1):
            points.append(p + side * half * x * jag - n * (0.18 * half * abs(x) - 0.02))
            colors.append(mix(ramp(tones, t), C["plum"], max(t - 0.5, 0) * 1.5 if x == 0 else 0.12 + 0.75 * t * t))
            normals.append((n + side * 0.3 * x).normalized())
    for i in range(steps):
        for b in (0, 1):
            q = i * 3 + b
            faces += [(q, q + 1, q + 4)] + ([(q, q + 4, q + 3)] if i < steps - 1 else [])
    start = len(skin.points)
    for f in faces:
        u, v, w = (points[x] for x in f)
        skin.faces.append([start + x for x in (f if (v - u).cross(w - u).dot(normals[f[1]]) > 0 else f[::-1])])
    skin.points += points
    skin.colors += colors
    skin.normals += normals


def drop(at, way, long, wide, color, dark, sides=6):
    """Spore pod: pear shape hanging along `way`."""
    bm = bmesh.new()
    way = Vector(way).normalized()
    a = way.orthogonal().normalized()
    b = way.cross(a)
    rows, tone = [], {}
    for t, r in ((0.12, 0.3), (0.5, 0.85), (0.78, 0.9)):
        row = []
        for j in range(sides):
            q = j / sides * TAU
            v = bm.verts.new(Vector(at) + way * long * t + (a * math.cos(q) + b * math.sin(q)) * wide / 2 * r)
            tone[v] = mix(dark, color, t)
            row.append(v)
        rows.append(row)
    ends = [bm.verts.new(Vector(at)), bm.verts.new(Vector(at) + way * long)]
    tone[ends[0]], tone[ends[1]] = dark, color
    for x, y in zip(rows, rows[1:]):
        for j in range(sides):
            bm.faces.new((x[j], x[(j + 1) % sides], y[(j + 1) % sides], y[j]))
    for row, end in ((rows[0], ends[0]), (rows[-1], ends[1])):
        for j in range(sides):
            bm.faces.new((row[j], row[(j + 1) % sides], end))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    colors = [tone[v] for v in bm.verts]
    ob = k._object("Pod", bm, color)
    k._paint(ob, colors)
    return ob


def giant():
    """Shelf plant: a ribbed stalk one circles upwards on broad leaves, about 5 studs from one to the next. Every leaf hangs its
    own way, a side shoot and arching upper leaves close the crown. Light runs as short dashes under the midribs."""
    rng = random.Random(31)
    path = [(0, 0, -1.0, 3.3), (0.2, 0.1, 3, 2.35), (0.9, 0.2, 9, 1.95), (0.7, -0.4, 16, 1.7), (-0.4, -0.3, 23, 1.4), (-0.3, 0.3, 29, 0.9), (0.5, 0.5, 33.0, 0.35)]
    shoot_ = [(0.5, -0.4, 16.5, 1.0), (2.4, -1.9, 19.5, 0.8), (4.6, -3.6, 23.5, 0.62), (5.4, -4.2, 27.6, 0.3)]
    stem = [(x, y, z, r * (1 + (0.24 * math.sin((z - 1.2) / 4.8 * TAU) if 1 < z < 31 else 0))) for x, y, z, r in k.curve([tuple(p) for p in path], 5)]  # swells between the shelves
    middle = k.curve(stem, 4)

    def stalk_at(z):
        return min(middle, key=lambda p: abs(p[2] - z))

    wood = [limb(stem, sides=24, steps=2, lobes=5, depth=0.3, twist=0.2), limb(shoot_, sides=12, steps=5, lobes=4, depth=0.2, twist=0.3)]
    bulbs = []
    for a, z, size in ((2.3, 4.6, 2.1), (5.2, 6.2, 1.25), (3.0, 9.2, 1.8), (4.9, 13.4, 1.7), (2.2, 15.6, 1.15), (0.2, 19.8, 1.5), (4.6, 23.4, 1.35), (1.3, 27.0, 1.1)):  # hollow bulbs grown into the ribs
        c = stalk_at(z)
        d = polar(a)
        at = Vector((c[0], c[1], z)) + d * (c[3] + size * 0.22)
        wood.append(limb([(*(at - d * size * 0.5 + UP * size * 1.9), size * 0.2), (*(at - d * size * 0.1 + UP * size * 0.9), size * 0.7), (*at, size * 0.98), (*(at - UP * size * 0.8), size * 0.72), (*(at - d * size * 0.45 - UP * size * 1.9), size * 0.2)], sides=12, steps=3, lobes=5, depth=0.12, twist=0.5, seed=a))
        bulbs.append((at, (d - UP * 0.35).normalized(), size))
    greens, ribs, keels = [], [], []
    leaf_tones = (C["deep"], C["teal"], mix(C["teal"], C["olive"], 0.45))
    shelves = (  # angle, height, length, width, (rise, roll, droop of the edges, hang of the tip, sweep)
        (4.1, 5.0, 12.5, 11.0, (0.04, 0.05, 0.42, 1.15, 0.05)), (5.35, 9.6, 13.0, 11.5, (0.12, -0.07, 0.5, 2.3, -0.08)), (0.35, 14.6, 13.0, 11.5, (0.0, 0.1, 0.36, 1.9, 0.1)),
        (1.65, 19.2, 12.0, 10.5, (0.16, -0.04, 0.48, 2.3, -0.04)), (2.95, 24.0, 10.5, 9.5, (0.05, 0.09, 0.45, 2.2, 0.12)), (4.3, 28.0, 8.6, 8.0, (0.18, -0.08, 0.46, 2.4, -0.1)),
    )
    for i, (a, z, long, wide, pose) in enumerate(shelves):
        c = stalk_at(z - 1.6)
        out = polar(a)
        foot = Vector((c[0], c[1], z))
        join = foot + out * (c[3] + 1.5)
        wood.append(limb([(*(foot + out * 0.2 - UP * 2.6), 1.15), (*(foot + out * (c[3] + 0.4) - UP * 1.0), 0.92), (*(join + out * 0.8 - UP * 0.45), 0.6), (*(join + out * 3.4 + UP * (pose[0] * 4 - 0.02)), 0.14)], sides=10, steps=4, lobes=3, depth=0.1, flat=1.25))
        ob, lines, keel = shelf(join - out * 0.6, a, long, wide, pose, 40 + i, leaf_tones)
        greens.append(ob)
        ribs += lines
        keels.append(keel)
    for i in range(7):
        wood.append(root(i / 7 * TAU + 0.2, rng.uniform(3.4, 5.4), rng.uniform(0.75, 1.05), rng, start=2.6, near=1.6))
    stalk = k.fuse(wood, voxel=0.2, triangles=1310, smooth=1, name="Stalk")
    for at, d, size in bulbs:
        tool = k.blob(at + d * size * 0.75, (size * 1.05, size * 1.05, size * 1.75), C["bark_dark"], lumps=0.2, detail=1, turn=(0, -0.25, math.atan2(d.y, d.x)))
        k._select([stalk])
        m = stalk.modifiers.new("Hollow", "BOOLEAN")
        m.operation, m.object, m.solver = "DIFFERENCE", tool, "EXACT"
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(tool)
    barked(stalk, 31, hollows=[(at + d * size * 0.45, size * 0.5) for at, d, size in bulbs], moss=0.25, moss_low=0.5, light=mix(C["moss"], C["olive"], 0.55), dark=mix(C["deep"], C["bark_dark"], 0.35), reach=5, shade=0.55)
    k.keep(greens, name="Greens")
    leaves = k.finish(greens[0], shade=0.22, shade_color=SHADE, light=0.04, ground=0.0, reach=5, mottled=0.03, smooth_angle=75)
    lines, crown_, light = Skin(32), Skin(33), Skin(34)
    rib_lines(lines, leaves, ribs)
    young = (mix(C["deep"], C["teal"], 0.4), C["teal"], mix(C["teal"], C["olive"], 0.6))
    for i in range(14):  # crown, the outer leaves hang furthest
        age = i / 13
        a = i * 2.4 + rng.uniform(-0.2, 0.2)
        plume(crown_, Vector((0.45, 0.45, 33.1 - 2.6 * age)) + polar(a) * 0.3, a, 4.2 + 4.6 * age + rng.uniform(-0.5, 0.5), 1.7 + 1.1 * age, 0.85 - 0.6 * age + rng.uniform(-0.06, 0.06), 0.15 + 0.65 * age, young)
    for i in range(8):  # side shoot
        age = i / 7
        a = i * 2.4 + 5.6 + rng.uniform(-0.2, 0.2)
        plume(crown_, Vector((5.38, -4.18, 27.5 - 1.8 * age)) + polar(a) * 0.2, a, 3.2 + 2.9 * age, 1.4 + 0.8 * age, 0.8 - 0.55 * age, 0.15 + 0.7 * age, young)
    for i, (a, z) in enumerate(((0.9, 11.6), (2.2, 25.6), (0.3, 25.2), (5.4, 28.8), (3.3, 29.4))):  # between the shelves
        c = stalk_at(z)
        plume(crown_, Vector((c[0], c[1], z)) + polar(a) * c[3] * 0.8, a, rng.uniform(4.2, 6.0), rng.uniform(1.7, 2.4), rng.uniform(0.2, 0.45), rng.uniform(0.5, 0.95), young)
    below, around = k._tree_of(leaves), k._tree_of(stalk)
    for keel in keels:
        for i in range(3, 9):
            p = keel[i].lerp(keel[i + 1], rng.uniform(0.2, 0.7))
            hit, n, _, _ = below.ray_cast(p - UP * 2, UP)
            if hit is not None and n.z < 0:
                sliver(light, hit, keel[i + 1] - keel[i], n, rng.uniform(0.45, 0.85) * (1.1 - 0.06 * i), 0.1, 0.045, C["glow"])
    for at, d, size in bulbs:  # a few sparks deep in every bulb
        side = d.cross(UP).normalized()
        for x, y in ((0.0, 0.1), (0.16, -0.22), (-0.15, -0.12))[: 3 if size > 1.3 else 2]:
            hit, n, _, _ = around.ray_cast(at + d * size * 1.6 + side * x * size + UP * y * size, -d)
            if hit is not None:
                sliver(light, hit, UP, n, 0.24, 0.17, 0.07, C["glow"])
    for i in range(6):  # dots climb the stalk
        z = 3.0 + 4.6 * i + rng.uniform(-0.4, 0.4)
        c = stalk_at(z)
        d = polar(i * 2.4 + rng.uniform(-0.3, 0.3))
        hit, n, _, _ = around.ray_cast(Vector((c[0], c[1], z)) + d * 5, -d)
        if hit is not None:
            size = rng.uniform(0.16, 0.26)
            sliver(light, hit, UP, n, size, size * 0.8, size * 0.35, C["glow"])
    return pieces("giant", stalk=stalk, leaves=k.keep([leaves, lines.object("Lines"), crown_.object("Crown")]), glow=light.object("Glow"))


# ---------------------------------------------------------------- bushes


def bush_broad():
    """Teal understorey bush: canes from one foot, large leaves in storeys, dark inside."""
    leaves, twigs = Skin(41), Skin(42)
    rng = leaves.rng
    for i in range(15):
        a = i * 2.4 + rng.uniform(-0.2, 0.2)
        far, high = 0.5 + 2.3 * (i / 15) ** 0.7, 4.0 - 2.4 * i / 15 + rng.uniform(-0.3, 0.4)
        end = polar(a) * far + UP * high
        twigs.stick([(polar(a) * 0.15 + UP * SUNK, 0.13), (end * 0.55 + UP * 0.5, 0.09), (end, 0.04)], [C["bark_dark"], C["bark"]])
        for s in range(6):
            t = 0.42 + 0.58 * s / 5
            p = (end * 0.55 + UP * 0.5).lerp(end, max(t * 2 - 1, 0)) if t > 0.5 else (end * 0.55 + UP * 0.5) * (t * 2)
            b = a + s * 2.4 if s < 5 else a
            leaves.leaf(p, polar(b, rng.uniform(0.0, 0.7) - 0.12 * (5 - s)), UP, rng.uniform(1.35, 1.95) * (0.75 + 0.25 * t), 1.15, mix(C["deep"], C["teal"], t * 0.6), mix(C["teal"], C["olive"], rng.uniform(0.1, 0.6) * t), Vector((0, 0, 0.4)), broad=True, droop=0.22)
    return pieces("bush_broad", wood=twigs.object("Wood"), leaves=leaves.object("Leaves"))


def bush_dry():
    """Wind-cut heath bush: more twig than leaf, crooked grey wood, small olive leaves only outside, low to one side."""
    leaves, twigs = Skin(43), Skin(44)
    rng = leaves.rng
    for i in range(8):
        a = i * 2.4 + rng.uniform(-0.3, 0.3)
        far, high = rng.uniform(1.0, 2.4), rng.uniform(1.6, 3.0)
        end = polar(a) * far + UP * high + Vector((0.8, 0, 0))
        knee = polar(a + 0.7) * far * 0.5 + UP * high * 0.45
        twigs.stick([(polar(a) * 0.2 + UP * SUNK, 0.17), (knee, 0.12), (end, 0.05)], [C["bark_dark"], C["bark"], C["rock"]])
        for q in range(3):
            b = a + (q - 1) * 0.9
            tip = end + polar(b, rng.uniform(0.0, 0.7)) * rng.uniform(0.7, 1.3) + Vector((0.25, 0, 0))
            start = knee.lerp(end, 0.55 + 0.2 * q)
            twigs.stick([(start, 0.05), (tip, 0.02)], C["rock"])
            for s in range(3):
                leaves.spray(start.lerp(tip, 0.5 + 0.25 * s), polar(b + (s - 1) * 0.9, 0.35), UP, rng.uniform(0.6, 0.9), 0.36, C["moss"], mix(C["olive"], C["dry"], rng.uniform(0.1, 0.7)), Vector((0.3, 0, 0)), spread=0.9)
    return pieces("bush_dry", wood=twigs.object("Wood"), leaves=leaves.object("Leaves"))


def bush_cane():
    """Long bowed canes with paired leaves like a wild rose, rust at the tips, spilling over to all sides."""
    leaves, twigs = Skin(45), Skin(46)
    rng = leaves.rng
    for i in range(10):
        a = i * 2.4 + rng.uniform(-0.25, 0.25)
        far, high = rng.uniform(2.2, 3.8), rng.uniform(2.6, 4.4)
        out = polar(a)
        path = even([out * 0.15 + UP * SUNK, out * far * 0.25 + UP * high * 0.75, out * far * 0.62 + UP * high, out * far + UP * high * 0.62], 6)
        twigs.stick([(p, 0.09 * (1 - 0.13 * j)) for j, p in enumerate(path[::2])], [C["bark_dark"], mix(C["rust"], C["bark"], 0.5)])
        for s in range(2, 7):
            ahead = (path[s] - path[s - 1]).normalized()
            for d in (-1, 1):
                leaves.leaf(path[s], (polar(a + d * 1.15) + ahead * 0.4 + UP * 0.1), UP, rng.uniform(0.95, 1.35) * (1.15 - 0.08 * s), 0.62, C["moss"], mix(C["grass"], C["rust"], min(max((s - 3) / 4 + rng.uniform(-0.15, 0.2), 0), 0.9)), Vector((0, 0, 0.5)), broad=s % 2 == 0, droop=0.2)
        leaves.leaf(path[6], (path[6] - path[5]), UP, 1.0, 0.5, C["olive"], C["rust"], Vector((0, 0, 0.5)))
    return pieces("bush_cane", wood=twigs.object("Wood"), leaves=leaves.object("Leaves"))


# ---------------------------------------------------------------- grasses


def tuft(leaves, count, high, spread, width, tones, wind=0.35, segments=3, foot=0.35, broken=0.12, at=(0, 0)):
    rng = leaves.rng
    for i in range(count):
        a = i * 2.39996 + rng.uniform(-0.3, 0.3)
        ring = math.sqrt((i + 0.5) / count)
        tall = high * (1.08 - 0.55 * ring) * rng.uniform(0.78, 1.15) + 0.3
        far = spread * (0.15 + 0.85 * ring) * rng.uniform(0.75, 1.2)
        base = Vector((at[0], at[1], SUNK)) + polar(a) * foot * ring
        out = polar(a)
        blow = Vector((wind * tall * 0.4, wind * tall * 0.1, 0))
        points = []
        snapped = rng.random() < broken
        for s in range(segments + 1):
            t = s / segments
            z = tall * (1 - (1 - t) ** 1.7) - (tall * 0.4 * ring * t**3)
            if snapped and t > 0.6:
                z -= tall * (t - 0.55) * 1.3
            points.append(base + out * far * t**1.7 + blow * t**2 + UP * z)
        n = (UP + out * 0.6).normalized()
        warm = rng.uniform(-0.15, 0.2)
        leaves.strip(points, polar(a + math.pi / 2 + rng.uniform(-0.5, 0.5)), width * rng.uniform(0.75, 1.2), [mix(c, C["dry"], max(warm, 0)) for c in tones], n)


def grass_meadow():
    """Fine meadow tuft with a smaller one beside it."""
    leaves = Skin(51)
    tones = (mix(C["moss"], C["earth"], 0.4), C["grass"], mix(C["grass"], C["dry"], 0.6))
    tuft(leaves, 34, 2.7, 1.15, 0.115, tones)
    tuft(leaves, 15, 1.6, 0.8, 0.1, tones, at=(1.15, -0.65), foot=0.22)
    return pieces("grass_meadow", leaves=leaves.object("Leaves"))


def grass_sedge():
    """Broad teal blades that fold over, the highland's own grass."""
    leaves = Skin(52)
    tuft(leaves, 20, 3.3, 2.2, 0.36, (C["deep"], C["teal"], mix(C["teal"], C["olive"], 0.55)), wind=0.2, segments=4, broken=0.2)
    tuft(leaves, 10, 1.6, 1.5, 0.3, (C["bark"], C["dry"], C["canvas"]), wind=0.15, broken=0)
    return pieces("grass_sedge", leaves=leaves.object("Leaves"))


def grass_tussock():
    """Low old cushion: dead straw below, short green above."""
    leaves = Skin(53)
    tuft(leaves, 20, 0.95, 1.6, 0.15, (C["earth"], C["dry"], C["canvas"]), wind=0.1, segments=2, foot=0.4, broken=0)
    tuft(leaves, 34, 1.85, 1.0, 0.125, (C["moss"], C["olive"], C["dry"]), wind=0.4, foot=0.6, broken=0.05)
    return pieces("grass_tussock", leaves=leaves.object("Leaves"))


def grass_tall():
    """Tall dry grass, all stems bowed downwind, loose seed heads."""
    leaves = Skin(54)
    rng = leaves.rng
    tuft(leaves, 16, 2.6, 1.3, 0.11, (C["earth"], mix(C["grass"], C["dry"], 0.5), C["dry"]), wind=0.35)
    for i in range(9):
        a = i * 2.4
        tall = rng.uniform(3.6, 5.9)
        base = polar(a) * 0.3 + UP * SUNK
        lean = Vector((rng.uniform(0.9, 1.6), rng.uniform(-0.2, 0.4), 0)) + polar(a) * 0.6
        path = even([base, base + lean * 0.18 + UP * tall * 0.5, base + lean * 0.6 + UP * tall * 0.88, base + lean * 1.25 + UP * tall * 0.97], 4)
        leaves.strip(path, polar(a + 1.2), 0.055, (C["olive"], C["dry"], C["canvas"]), (UP + Vector((0, -0.6, 0))).normalized(), shape=lambda t: 1.0)
        for s in range(4):
            p = path[3].lerp(path[4], s / 3) if s else path[2].lerp(path[3], 0.75)
            leaves.leaf(p, (path[4] - path[3]).normalized() + polar(a + s * 2.2) * 0.5 - UP * 0.35, UP, 0.66 - 0.07 * s, 0.13, C["dry"], mix(C["canvas"], C["rock_light"], 0.5), droop=0.2)
    return pieces("grass_tall", leaves=leaves.object("Leaves"))


# ---------------------------------------------------------------- ground plants


def ground_rosette():
    """Fleshy rosette, leaves grooved and rust-tipped, a dead ring below, slightly tilted."""
    leaves = Skin(61)
    rng = leaves.rng
    rows = ((6, 2.0, 0.3, 0.72), (6, 1.65, 0.95, 0.66), (4, 1.05, 1.25, 0.5))
    for row, (count, far, high, wide) in enumerate(rows):
        for i in range(count):
            a = i / count * TAU + row * 0.55 + rng.uniform(-0.12, 0.12)
            r = far * rng.uniform(0.85, 1.12) * (1 + 0.12 * math.cos(a))
            out = polar(a)
            points = [out * 0.02 + UP * (0.1 + 0.08 * row), out * r * 0.55 + UP * high * 0.62, out * r + UP * high * rng.uniform(0.9, 1.15)]
            leaves.thick(points, polar(a + math.pi / 2), wide, 0.17, (C["deep"], mix(C["teal"], C["moss"], 0.3 * row), mix(mix(C["teal"], C["olive"], 0.5), C["rust"], 0.45)), lambda t: (0.55 + 0.9 * t) if t < 0.6 else max(1.09 - ((t - 0.6) / 0.4) ** 1.3 * 1.05, 0.04))
    leaves.stick([(Vector((0, 0, SUNK)), 0.2), (Vector((0, 0, 0.12)), 0.12)], C["bark"])  # root, holds on slopes
    return pieces("ground_rosette", leaves=leaves.object("Leaves"))


def ground_creeper():
    """Runners over the ground with small standing leaves, thick in the middle, single shoots reaching out."""
    leaves = Skin(62)
    rng = leaves.rng
    for i in range(6):
        a = i / 6 * TAU + rng.uniform(-0.35, 0.35)
        far = rng.uniform(1.9, 3.6)
        path = even([Vector((0, 0, 0.0)), polar(a) * far * 0.35 + UP * 0.16, polar(a + rng.uniform(-0.4, 0.4)) * far * 0.7 + UP * 0.05, polar(a + rng.uniform(-0.5, 0.5)) * far + UP * 0.1], 6)
        leaves.strip(path, polar(a + math.pi / 2), 0.1, (C["bark"], mix(C["rust"], C["bark"], 0.4), C["olive"]))
        for s in range(1, 7):
            for d in (-1, 1) if s < 6 else (0,):
                size = rng.uniform(0.55, 0.85) * (1.15 - 0.09 * s)
                leaves.leaf(path[s], polar(a + d * rng.uniform(0.8, 1.4), rng.uniform(0.25, 0.7)), UP, size, size * 0.8, C["moss"], mix(C["moss"], C["olive"], rng.uniform(0.2, 0.9)), Vector((0, 0, -1.5)), broad=s < 3, droop=0.15)
    for i in range(6):
        leaves.leaf(polar(i * 1.05) * 0.1 + UP * 0.05, polar(i * 1.05 + 0.5, 0.45), UP, 0.85, 0.7, C["moss"], C["olive"], Vector((0, 0, -1.5)), droop=0.15)
    leaves.stick([(Vector((0, 0, SUNK)), 0.2), (Vector((0, 0, 0.12)), 0.12)], C["bark"])  # root, holds on slopes
    return pieces("ground_creeper", leaves=leaves.object("Leaves"))


def ground_spiky():
    """Stiff thorn plant: sword leaves of very uneven length, dead ones broken down outside, one dry flower stalk."""
    leaves = Skin(63)
    rng = leaves.rng
    for i in range(13):
        a = i * 2.4 + rng.uniform(-0.2, 0.2)
        up = 1.25 - 1.0 * (i / 13) ** 0.8
        far = rng.uniform(1.7, 2.7) * (0.9 if i > 10 else 1)
        way = polar(a, up)
        points = [polar(a) * 0.03 + UP * 0.05, way * far * 0.45 + UP * 0.1, way * far - UP * 0.12 * i / 15]
        tones = (mix(C["deep"], C["moss"], 0.4), mix(C["teal"], C["grass"], 0.35), C["dry"]) if i < 10 else (C["earth"], C["canvas"], C["dry"])
        leaves.thick(points, polar(a + math.pi / 2), 0.34, 0.1, tones, lambda t: 0.8 + 0.5 * t if t < 0.5 else max(1.05 * (1 - (t - 0.5) * 2) ** 0.8, 0.03))
    leaves.stick([(Vector((0, 0, 0)), 0.08), (Vector((0.15, 0, 2.2)), 0.06), (Vector((0.5, 0.1, 4.2)), 0.03)], [C["olive"], C["bark"]])
    for i in range(7):
        t = i / 6
        leaves.leaf(Vector((0.22 + 0.26 * t, 0.03 + 0.07 * t, 2.7 + 1.5 * t)), polar(i * 2.4, 0.7), UP, 0.5 - 0.2 * t, 0.22, C["bark"], C["rust"])
    leaves.stick([(Vector((0, 0, SUNK)), 0.2), (Vector((0, 0, 0.12)), 0.12)], C["bark"])  # root, holds on slopes
    return pieces("ground_spiky", leaves=leaves.object("Leaves"))


def ground_moss():
    """Flat turf of several moss cushions with a ragged border under the soil, short sprigs, covers the seam of rock and earth."""
    leaves = Skin(68)
    rng = leaves.rng
    humps = [(Vector((x, y, 0)), size, high) for x, y, size, high in ((-0.85, 0.3, 1.15, 0.4), (0.9, 0.55, 1.0, 0.34), (0.25, -0.75, 0.85, 0.27), (1.85, -0.3, 0.75, 0.22), (-1.9, -0.45, 0.7, 0.2))]

    def ground(p):
        return max(high * max(1 - ((Vector((p.x, p.y, 0)) - at).length / size) ** 2, 0) ** 0.6 for at, size, high in humps)

    sides, rings = 15, (0.34, 0.66, 0.92)
    points = [Vector((0, 0, 0))]
    border = [rng.uniform(0.78, 1.15) for _ in range(sides)]
    for ring in rings:
        for j in range(sides):
            a = (j + 0.5 * (ring == 0.66)) / sides * TAU
            points.append(Vector((math.cos(a) * 2.9, math.sin(a) * 1.75, 0)) * ring * (border[j] if ring > 0.4 else 1))
    colors = []
    for i, p in enumerate(points):
        p.z = SUNK if i > sides * 2 else ground(p) + 0.03
        colors.append(mix(mix(C["moss"], C["earth"], 0.6), mix(C["olive"], C["grass"], rng.uniform(0.2, 0.8)), min(max(p.z * 3.2 - 0.1, 0), 1)))
    faces = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    for q in (1, 1 + sides):
        for j in range(sides):
            o = (j + 1) % sides
            faces += [(q + j, q + sides + j, q + sides + o), (q + j, q + sides + o, q + o)]
    leaves.patch(points, faces, colors, UP, Vector((0, 0, -2.5)), 0.6)
    for i in range(20):  # sprigs in threes, thick along the border, few on the cushions
        a = i * 2.4 + rng.uniform(-0.3, 0.3)
        far = 0.74 if i % 4 else rng.uniform(0.3, 0.6)
        j = a / TAU * sides % sides
        p = Vector((math.cos(a) * 2.9, math.sin(a) * 1.75, 0)) * far * (border[int(j)] * (1 - j % 1) + border[(int(j) + 1) % sides] * (j % 1) if i % 4 else 1)
        p.z = -0.06 if i % 4 else ground(p) - 0.08
        for q in (-1, 0, 1):
            leaves.leaf(p + polar(a + 1.57) * q * 0.1, polar(a + q * 0.8, rng.uniform(0.5, 0.95)), UP, rng.uniform(0.36, 0.6) if i % 4 else 0.26, 0.17, C["moss"], mix(C["grass"], C["dry"], rng.uniform(0.0, 0.7)), Vector((0, 0, -2)), droop=0.2)
    return pieces("ground_moss", leaves=leaves.object("Leaves"))


def glow_reed():
    """Six thin jointed stalks bending apart, on each a slender bud held by three husks. By day only a slit of light shows."""
    leaves = Skin(69)
    rng = leaves.rng
    glow = []
    for i, high in enumerate((3.7, 2.5, 3.1, 2.0, 2.8, 2.2)):
        a = i * 2.4 + rng.uniform(-0.2, 0.2)
        far = 0.35 + 0.1 * i
        path = [polar(a) * 0.12 + UP * SUNK, polar(a) * (0.12 + far * 0.3) + UP * high * 0.55, polar(a) * far + Vector((0.15, 0, 0)) + UP * high * 0.86]
        way = (path[2] - path[1]).normalized()
        leaves.stick([(path[0], 0.075), (path[1], 0.055), (path[2], 0.035)], [C["deep"], mix(C["teal"], C["olive"], 0.4), C["olive"]])
        long = 0.62 + 0.05 * high
        glow.append(drop(path[2], way, long, 0.12, C["glow"], mix(C["glow"], C["teal"], 0.55), 4))
        for q in range(3):
            b = polar(q / 3 * TAU + i)
            b = (b - way * b.dot(way)).normalized()
            leaves.leaf(path[2] - way * 0.05 + b * 0.05, way + b * 0.07, b, long * (0.86 if q else 1.08), 0.15, C["moss"], mix(C["rust"], C["bark"], 0.4), droop=-0.04)
        leaves.leaf(path[1], polar(a + 1.5, 0.9), UP, 0.8, 0.12, C["teal"], C["dry"], droop=0.25)
    for i in range(9):
        a = i * 2.4 + 0.6
        far = rng.uniform(0.6, 1.15)
        leaves.strip([polar(a) * 0.08 + UP * SUNK, polar(a) * far * 0.45 + UP * rng.uniform(0.7, 1.2), polar(a) * far + UP * rng.uniform(0.45, 0.9)], polar(a + 1.57), 0.14, (C["deep"], C["teal"], C["dry"]), (UP + polar(a) * 0.5).normalized(), shape=lambda t: 0.8 + 0.4 * t)
    return pieces("glow_reed", leaves=leaves.object("Leaves"), glow=k.keep(glow))


def glow_shelf():
    """Bracket fungus in tiers on a bit of dead root, open to -Y, back flat for trunks and rocks. Light sits below the lip and in the gills."""
    leaves, glow = Skin(70), Skin(71)
    rng = leaves.rng
    leaves.stick([(Vector((-1.2, 0.25, -0.3)), 0.3), (Vector((-0.4, 0.2, 0.35)), 0.42), (Vector((0.5, 0.25, 0.5)), 0.36), (Vector((1.35, 0.3, -0.3)), 0.2)], [C["bark_dark"], C["bark"], C["bark_dark"]], 6)
    for x, z, size, turn in ((-0.35, 0.5, 1.15, -0.15), (0.6, 0.82, 0.85, 0.35), (-0.55, 1.12, 0.75, -0.3), (0.95, 0.32, 0.6, 0.5)):
        root = Vector((x, 0.2, z))
        n = 8
        lip, belt = [], []
        for i in range(n + 1):
            a = math.pi * (1.0 + i / n) + turn * 0.6
            wave = 1 + 0.09 * math.sin(i * 2.3 + x * 9) + rng.uniform(-0.05, 0.05)
            d = Vector((math.cos(a) * 1.0, math.sin(a) * 0.95, 0))
            lip.append(root + d * size * wave + UP * (0.02 + 0.06 * math.sin(i * 1.7 + z * 5)) * size)
            belt.append(root + d * size * wave * 0.6 + UP * 0.3 * size)
        crest, under = root + UP * 0.42 * size, root - UP * 0.42 * size
        out = Vector((0, -1, 0))
        points = [crest, *belt, *lip]
        colors = [C["bark_dark"]] + [mix(C["bark"], C["rust"], 0.2)] * (n + 1) + [mix(C["canvas"], C["bark"], 0.35)] * (n + 1)
        faces = [(0, 1 + i, 2 + i) for i in range(n)]
        for i in range(n):
            faces += [(1 + i, n + 2 + i, n + 3 + i), (1 + i, n + 3 + i, 2 + i)]
        leaves.patch(points, faces, colors, (UP + out * 0.2).normalized(), root - UP * size, 0.4)
        inner = [p.lerp(root, 0.07) - UP * 0.09 * size for p in lip]  # pale gills below the lip
        leaves.patch([under, *inner], [(0, 1 + i, 2 + i) for i in range(n)], [C["bark"]] + [C["canvas"]] * (n + 1), (out * 0.3 - UP).normalized(), root + UP * size, 0.3)
        for i in range(n):  # lip: thin line of light
            d = ((lip[i] + lip[i + 1]) / 2 - root).normalized()
            glow.patch([lip[i], lip[i + 1], inner[i + 1], inner[i]], [(0, 1, 2), (0, 2, 3)], [C["glow"], C["glow"], mix(C["glow"], C["teal"], 0.35), mix(C["glow"], C["teal"], 0.35)], d)
        for i in range(1, n):  # gills
            p, q = under.lerp(inner[i], 0.35) - UP * 0.02, under.lerp(inner[i], 0.93) - UP * 0.02
            t = (q - p).cross(UP).normalized() * 0.03 * size
            glow.patch([p, q - t, q + t], [(0, 1, 2)], [mix(C["glow"], C["teal"], 0.7), C["glow"], C["glow"]], -UP)
    return pieces("glow_shelf", leaves=leaves.object("Leaves"), glow=glow.object("Glow"))


def flower_umbel():
    """Pale umbels on dark round stems like cow parsley, at three heights, one still closed."""
    leaves = Skin(64)
    dark, green = C["stem"], mix(C["stem"], C["olive"], 0.35)
    for a, out, high, rays in ((4.2, 0.6, 3.6, 6), (0.6, 0.8, 2.7, 5), (2.4, 0.5, 2.1, 0)):
        top = polar(a) * out + UP * high
        leaves.stick([(Vector((0, 0, SUNK)) + polar(a) * 0.05, 0.083), (polar(a) * out * 0.35 + UP * high * 0.5, 0.065), (top + UP * 0.03, 0.05)], [dark, green])
        for i in range(rays):
            b = i / rays * TAU + a
            p = top + polar(b) * (0.6 if i % 2 else 0.36) + UP * (0.28 if i % 2 else 0.42)
            leaves.stick([(top, 0.036), (p, 0.028)], green)
            for q in range(3):
                leaves.leaf(p, polar(b + q * 2.1, 0.15), UP, 0.3, 0.28, mix(C["canvas"], C["olive"], 0.35), mix(C["canvas"], (1, 1, 0.95), 0.35), droop=0.1)
        if not rays:
            for q in range(4):
                leaves.leaf(top, polar(q * 1.57, 1.1), polar(q * 1.57), 0.5, 0.26, C["olive"], C["canvas"])
    for i in range(4):
        a = i * 1.7
        path = [polar(a) * 0.05 + UP * SUNK, polar(a) * 0.8 + UP * 0.85, polar(a) * 1.5 + UP * 0.75]
        for s in range(2):
            leaves.spray(path[1].lerp(path[2], 0.1 + s * 0.7), polar(a, -0.1), UP, 0.72 - 0.14 * s, 0.28, C["moss"], C["grass"], Vector((0, 0, -0.5)), spread=1.0)
        leaves.strip(path, polar(a + 1.57), 0.09, (C["stem"], C["olive"]), shape=lambda t: 1)
    return pieces("flower_umbel", leaves=leaves.object("Leaves"))


def flower_nod():
    """Bowed dark stems, from each a few ember-coloured cups on short curved stalks, narrow grey-green leaves below."""
    leaves = Skin(65)
    rng = leaves.rng
    dark, green = C["stem"], mix(C["stem"], C["olive"], 0.3)
    for a, far, high, cups in ((5.4, 1.5, 3.3, 3), (3.6, 1.2, 2.5, 3), (1.2, 1.0, 2.0, 2)):
        out, side = polar(a), polar(a + 1.57)
        path = even([UP * SUNK + out * 0.05, out * far * 0.18 + UP * high * 0.62, out * far * 0.55 + UP * high, out * far + UP * high * 0.95], 4)
        radii = (0.085, 0.076, 0.066, 0.057, 0.047)
        leaves.stick(list(zip(path, radii)), [dark, green])
        for i in range(cups):
            at = 4 - i * 0.62  # the last cup hangs from the very end, the others from the bow
            low = min(int(at), 3)
            p = path[low].lerp(path[low + 1], at - low)
            s = (0, 1, -1)[i]
            away = side * 0.24 * s + out * (0.2 if i == 0 else 0.08)
            end = p + away * 1.25 - UP * 0.2
            leaves.stick([(p, 0.045), (p + away + UP * 0.03, 0.043), (end, 0.04)], green)
            size = 0.4 + 0.04 * i
            for q in range(4):
                b = q / 4 * TAU + i
                leaves.leaf(end + UP * 0.04, polar(b) * 0.42 - UP, polar(b), size, size * 0.76, mix(C["rust"], C["bark_dark"], 0.4), mix(C["paint"], C["canvas"], 0.25), fold=-0.1, droop=-0.18)
    for i in range(6):
        a = i * 2.4
        far = rng.uniform(0.9, 1.5)
        leaves.strip([polar(a) * 0.08 + UP * SUNK, polar(a) * far * 0.5 + UP * 1.0, polar(a) * far + UP * 0.8], polar(a + 1.57), 0.2, (C["deep"], C["moss"], mix(C["teal"], C["dry"], 0.4)), (UP + polar(a) * 0.4).normalized(), shape=lambda t: 0.7 + 0.6 * t)
    return pieces("flower_nod", leaves=leaves.object("Leaves"))


def fern():
    """Shade fern: open funnel of seven fronds, the oldest lying down, one still rolled."""
    leaves = Skin(66)
    rng = leaves.rng
    for i in range(7):
        a = i * 2.4 + rng.uniform(-0.2, 0.2)
        size = rng.uniform(2.6, 3.5)
        low = i / 7
        out = polar(a)
        points = [out * 0.1 + UP * SUNK, out * size * 0.3 + UP * size * (0.62 - 0.35 * low), out * size * 0.7 + UP * size * (0.7 - 0.48 * low), out * size + UP * size * (0.42 - 0.36 * low)]
        path = even([Vector(p) for p in points], 4)
        leaves.strip(path, polar(a + 1.57), 0.09, (C["bark"], C["moss"], C["olive"]), UP, shape=lambda t: 1 - 0.6 * t)
        for s in range(7):
            t = 0.28 + 0.72 * s / 7
            p = path[int(t * 4)].lerp(path[min(int(t * 4) + 1, 4)], t * 4 % 1)
            ahead = (path[min(int(t * 4) + 1, 4)] - path[int(t * 4)]).normalized()
            long = size * 0.36 * math.sin(math.pi * (0.2 + 0.74 * s / 7)) ** 0.9
            for d in (-1, 1):
                leaves.leaf(p, polar(a + d * 1.57) + ahead * 0.55 - UP * 0.12, UP, long, 0.32, C["moss"] if i % 3 else mix(C["moss"], C["teal"], 0.6), mix(C["grass"], C["olive"], t), Vector((0, 0, -1)), fold=0.1)
    return pieces("fern", leaves=leaves.object("Leaves"))


def reeds():
    """Shore reeds: jointed stems leaning together, narrow leaves streaming off, ragged brown plumes."""
    leaves = Skin(67)
    rng = leaves.rng
    for i in range(15):
        a = i * 2.4
        r = 1.15 * math.sqrt((i + 0.4) / 15)
        tall = rng.uniform(4.6, 7.6) * (1.05 - 0.2 * r)
        base = polar(a) * r + UP * SUNK
        lean = Vector((0.55, 0.1, 0)) + polar(a) * 0.35
        path = [base, base + lean * 0.35 + UP * tall * 0.45, base + lean * 1.1 + UP * tall]
        leaves.strip(path, polar(rng.uniform(0, 3)), 0.1, (C["moss"], C["olive"], C["dry"]), polar(-1.3), shape=lambda t: 1)
        for s in range(2):
            p = path[0].lerp(path[1], 0.75) if not s else path[1].lerp(path[2], 0.45)
            b = a + s * 2.6 + rng.uniform(-0.5, 0.5)
            out = polar(b) + Vector((0.4, 0, 0))
            size = rng.uniform(1.3, 2.1)
            leaves.strip([p, p + out * size * 0.45 + UP * size * 0.5, p + out * size + UP * size * 0.3], polar(b + 1.57), 0.2, (C["teal"], mix(C["teal"], C["olive"], 0.6), C["dry"]), (UP + polar(b)).normalized(), shape=lambda t: 0.8 + 0.4 * t)
        if i % 3 != 2:
            for s in range(5):
                p = path[2] - UP * 0.24 * s - lean * 0.03 * s
                leaves.leaf(p, polar(s * 2.4 + i) * 0.45 + UP * 0.8 + Vector((0.4, 0, 0)), polar(s * 2.4), 0.7, 0.17, mix(C["bark"], C["rust"], 0.25), mix(C["canvas"], C["bark"], 0.3), droop=0.15)
    return pieces("reeds", leaves=leaves.object("Leaves"))


# ---------------------------------------------------------------- dead wood and roots


def log():
    """Fallen trunk, broken open at one end, torn root foot at the other, sunk into the soil, moss and shelf fungus on top."""
    rng = random.Random(71)
    leaves = Skin(71)
    body = [(-7.0, 0.5, 1.1, 1.75), (-3.5, 0.1, 1.05, 1.55), (0.5, -0.2, 0.95, 1.45), (4, 0.1, 0.9, 1.3), (7.2, 0.6, 0.85, 1.18)]
    wood = [limb(body, sides=18, steps=6, lobes=6, depth=0.26, twist=0.1, seed=2)]
    for i in range(7):  # torn root foot
        a = i / 7 * TAU + rng.uniform(-0.3, 0.3)
        d = Vector((-0.55, math.cos(a), math.sin(a)))
        far = rng.uniform(1.5, 2.9)
        p = Vector((-6.7, 0.5, 1.2))
        wood.append(limb([(*(p + d * 0.5), 0.85), (*(p + d * far * 0.65), 0.45), (*(p + d * far + Vector((-0.5, 0.3, -0.2))), 0.12)], sides=8, steps=3, lobes=3))
    wood.append(limb([(1.5, -0.3, 1.6, 0.55), (2.1, -0.9, 3.0, 0.38), (2.8, -1.0, 4.2, 0.24)], sides=8, steps=4, lobes=3))
    wood.append(limb([(-2.2, 0.6, 1.4, 0.5), (-2.4, 2.0, 1.9, 0.33), (-2.0, 3.0, 1.7, 0.18)], sides=8, steps=4, lobes=3))
    trunk = k.fuse(wood, voxel=0.12, triangles=1050, smooth=1, name="Wood")
    carve(trunk, (7.6, 0.65, 0.95), (4.4, 1.75, 1.75))
    bm = bmesh.new()  # splintered rim
    bm.from_mesh(trunk.data)
    for v in bm.verts:
        if v.co.x > 6.5:
            v.co.x += noise.noise(Vector((0, v.co.y * 2.1, v.co.z * 2.1)) + Vector((3, 0, 0))) * 1.5
    bm.to_mesh(trunk.data)
    bm.free()
    barked(trunk, 71, moss=0.5, moss_low=0.2, reach=1.6, hollows=(((6.3, 0.6, 0.95), 0.95),))
    parts = [trunk]
    for x, z, a, s in ((-0.4, 1.35, -1.6, 1.0), (0.5, 1.65, -1.4, 0.75), (-1.1, 1.75, -1.5, 0.62), (3.6, 1.3, -1.6, 0.8)):  # shelf fungus
        c = Vector((x, -1.25 - 0.02 * x, z))
        bm = bmesh.new()
        edge, tone = [], {}
        n = 8
        top, low = bm.verts.new(c + UP * 0.12 * s), bm.verts.new(c - UP * 0.22 * s)
        tone[top], tone[low] = C["rock"], C["rock_dark"]
        for i in range(n + 1):
            b = math.pi + math.pi * i / n
            v = bm.verts.new(c + Vector((math.cos(b) * 0.95, math.sin(b) * (0.75 + 0.1 * math.sin(i * 2.1)) + 0.15, -0.05)) * s)
            tone[v] = C["rock_light"]
            edge.append(v)
        for u, v in zip(edge, edge[1:]):
            bm.faces.new((top, u, v))
            bm.faces.new((low, v, u))
        bm.verts.index_update()
        colors = [tone[v] for v in bm.verts]
        shelf_ob = k._object("Fungus", bm, C["rock"])
        k._paint(shelf_ob, colors)
        parts.append(shelf_ob)
    tree = k._tree_of(trunk)
    for i in range(30):
        x = rng.uniform(-6, 5.6)
        hit, n, _, _ = tree.ray_cast(Vector((x, 0.1 + rng.uniform(-0.7, 0.7), 9)), Vector((0, 0, -1)))
        if hit is None or n.z < 0.4:
            continue
        for q in range(2):
            leaves.spray(hit - n * 0.05, polar(rng.uniform(0, TAU), 0.6), n, rng.uniform(0.35, 0.6), 0.22, C["moss"], mix(C["grass"], C["olive"], rng.random()), hit - n, spread=1.1)
    for x, y in ((-4.2, 0.2), (2.9, 0.1)):
        hit, n, _, _ = tree.ray_cast(Vector((x, y, 9)), Vector((0, 0, -1)))
        for i in range(5):
            a = i * 1.3 + x
            frond(leaves, hit - UP * 0.1, [(0, 0, 0), polar(a) * 0.45 + UP * 0.6, polar(a) * 1.0 + UP * 0.6, polar(a) * 1.4 + UP * 0.2], 0.42, 5, (C["moss"], C["grass"], C["olive"]), C["moss"], wide=0.22, hang=0.1, thick=0.03, first=0.3)
    return pieces("log", wood=k.keep(parts), leaves=leaves.object("Leaves"))


def root_arch():
    """Three old roots wound into a gate, 11 wide and 10 high inside, moss on the back, threads hanging in the opening."""
    rng = random.Random(81)
    leaves = Skin(81)
    lines = (
        [(-8.2, 0.6, -1.2, 1.9), (-7.4, 0.3, 3.2, 1.35), (-5.6, -0.3, 8.0, 1.15), (-1.6, -0.3, 11.8, 1.05), (2.6, 0.2, 12.0, 1.0), (6.2, 0.4, 8.6, 1.0), (7.7, 0.0, 3.6, 1.1), (8.6, -0.4, -1.2, 1.4)],
        [(-7.6, -2.4, -1.2, 1.2), (-7.6, -1.9, 3.4, 0.95), (-6.8, 1.2, 7.8, 0.85), (-2.2, 1.7, 12.2, 0.8), (2.4, -1.5, 13.0, 0.75), (7.4, -1.5, 8.8, 0.8), (8.0, 1.7, 3.8, 0.85), (8.4, 2.6, -1.2, 0.9)],
        [(-9.6, 1.4, -1.2, 0.9), (-8.8, 1.9, 4.0, 0.68), (-6.9, -1.7, 9.4, 0.58), (-1.8, -2.0, 12.6, 0.5), (3.4, 1.7, 12.6, 0.46), (7.9, 1.2, 7.0, 0.36)],
    )
    wood = [limb(line, sides=14, steps=6, lobes=4, depth=0.17, twist=0.25, seed=i) for i, line in enumerate(lines)]
    for x, y, a, far in ((-8, 0.4, 3.0, 4.2), (-8, -0.6, 4.2, 3.4), (-7.6, 0.8, 1.9, 3.2), (8.2, -0.2, 0.1, 4.0), (8, 0.8, 1.3, 3.2), (8, -0.6, 5.0, 3.0)):
        out = polar(a)
        wood.append(limb([(x, y, 2.9, 0.6), (x + out.x * far * 0.35, y + out.y * far * 0.35, 1.0, 0.55), (x + out.x * far * 0.75, y + out.y * far * 0.75, 0.25, 0.42), (x + out.x * far * 1.15, y + out.y * far * 1.15, -0.7, 0.2)], sides=9, steps=4, lobes=3))
    for line in ([(-3.0, -0.6, 11.6, 0.4), (-3.9, -1.3, 9.0, 0.24), (-4.3, -1.2, 7.4, 0.08)], [(4.4, 0.4, 10.4, 0.45), (6.9, 2.0, 12.2, 0.3), (8.4, 2.6, 14.4, 0.1)], [(-5.0, 0, 9.2, 0.5), (-7.6, 1.2, 10.8, 0.32), (-8.9, 1.4, 13.0, 0.1)]):
        wood.append(limb(line, sides=7, steps=4, lobes=2))
    trunk = k.fuse(wood, voxel=0.15, triangles=2000, smooth=1, name="Wood")
    barked(trunk, 81, moss=0.55, moss_low=0.2, reach=3)
    tree = k._tree_of(trunk)
    for i in range(16):
        x = -5 + 10 * (i + rng.uniform(-0.3, 0.3)) / 15
        hit, n, _, _ = tree.ray_cast(Vector((x, rng.uniform(-0.8, 0.8), 4)), UP)
        if hit is not None and hit.z > 7:
            beard(leaves, hit, rng.uniform(1.0, 2.6), (C["moss"], mix(C["moss"], C["dry"], 0.5), C["dry"]), width=0.3, threads=2)
    for i in range(30):
        hit, n, _, _ = tree.ray_cast(Vector((rng.uniform(-6.5, 6.5), rng.uniform(-1, 1), 30)), -UP)
        if hit is not None and n.z > 0.35:
            leaves.spray(hit - n * 0.05, polar(rng.uniform(0, TAU), 0.5), n, rng.uniform(0.6, 1.0), 0.34, C["moss"], mix(C["grass"], C["olive"], rng.random()), hit - n, spread=1.0)
    for x in (-3.4, 1.2, 4.0):
        hit, n, _, _ = tree.ray_cast(Vector((x, 0, 30)), -UP)
        for i in range(5):
            a = i * 1.3 + x
            frond(leaves, hit - UP * 0.15, [(0, 0, 0), polar(a) * 0.8 + UP * 1.0, polar(a) * 1.7 + UP * 0.9, polar(a) * 2.3 + UP * 0.1], 0.7, 6, (C["moss"], C["grass"], C["olive"]), C["moss"], wide=0.34, hang=0.1, thick=0.05, first=0.3)
    return pieces("root_arch", wood=trunk, leaves=leaves.object("Leaves"))


PLANTS = {
    "tree_highland": tree_highland, "tree_highland_young": tree_highland_young, "tree_rust": tree_rust, "tree_rust_young": tree_rust_young, "tree_moss": tree_moss,
    "tree_moss_young": tree_moss_young, "giant": giant, "bush_broad": bush_broad, "bush_dry": bush_dry, "bush_cane": bush_cane, "grass_meadow": grass_meadow,
    "grass_sedge": grass_sedge, "grass_tussock": grass_tussock, "grass_tall": grass_tall, "ground_rosette": ground_rosette, "ground_creeper": ground_creeper,
    "ground_spiky": ground_spiky, "flower_umbel": flower_umbel, "flower_nod": flower_nod, "fern": fern, "log": log, "root_arch": root_arch, "reeds": reeds, "tree_highland_olive": tree_highland_olive,
    "tree_moss_olive": tree_moss_olive, "ground_moss": ground_moss, "glow_reed": glow_reed, "glow_shelf": glow_shelf,
}
WOODEN = ("tree_highland", "tree_highland_young", "tree_rust", "tree_rust_young", "tree_moss", "tree_moss_young", "tree_highland_olive", "tree_moss_olive", "bush_broad", "bush_dry", "bush_cane", "log", "root_arch")
PARTS = {name: ("stalk", "leaves", "glow") if name == "giant" else ("wood", "leaves") if name in WOODEN else ("leaves", "glow") if name.startswith("glow_") else ("leaves",) for name in PLANTS}
MODELS = {f"{name}_{part}": (lambda name=name, part=part: PLANTS[name]()[part]) for name in PLANTS for part in PARTS[name]}

# ---------------------------------------------------------------- pictures


def paint(clay, glow=False):
    m = bpy.data.materials.new("Paint")
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.85
    if clay:
        shader.inputs["Base Color"].default_value = (0.45, 0.43, 0.41, 1)
        return m
    node, gamma = nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeGamma")
    node.layer_name = "Col"
    gamma.inputs[1].default_value = 2.2
    links.new(node.outputs[0], gamma.inputs[0])
    links.new(gamma.outputs[0], shader.inputs["Base Color"])
    if glow:
        links.new(gamma.outputs[0], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 1.0
    return m


def shoot(parts, path, size=560):
    """From player height next to a 5 stud figure, the same in clay, and from above."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = scene.render.resolution_y = size
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.74, 0.86, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.4, 0.05, (1, 0.93, 0.82)
    sun.rotation_euler = (0.85, 0.15, 0.6)
    scene.collection.objects.link(sun)
    points = [v.co for ob in parts.values() for v in ob.data.vertices]
    low, high = (Vector([f(p[i] for p in points) for i in range(3)]) for f in (min, max))
    middle = (low + high) / 2
    bpy.ops.mesh.primitive_plane_add(size=3000)
    floor = bpy.context.object
    ground = bpy.data.materials.new("Ground")
    ground.use_nodes = True
    ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.15, 0.07, 1)
    floor.data.materials.append(ground)
    figure = []
    small = high.z < 6
    spot = Vector((low.x * (0.8 if small else 0.55) - (2.0 if small else 1.0), low.y * 0.6 - 1.5, 0))
    for at, s in (((0, 0, 3), (2, 1, 2)), ((-0.5, 0, 1), (0.95, 0.95, 2)), ((0.5, 0, 1), (0.95, 0.95, 2)), ((-1.5, 0, 3), (0.95, 0.95, 2)), ((1.5, 0, 3), (0.95, 0.95, 2)), ((0, 0, 4.55), (1.1, 1.1, 1.1))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=spot + Vector(at))
        bpy.context.object.scale = s
        figure.append(bpy.context.object)
    camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    wide = max(high.x - low.x, high.y - low.y)
    reach = max(1.25 * high.z, 1.35 * wide, 6.5)
    for ob, key in ((ob, key) for key, ob in parts.items()):
        ob.data.materials.clear()
    for index, (way, eye, clay) in enumerate((((0.45, -1), 5, False), ((0.9, -0.5), 5, True), ((0.6, -0.8), None, False), *([((0.45, -1), 5, False)] if "glow" in parts else []))):
        for key, ob in parts.items():
            ob.data.materials.clear()
            ob.data.materials.append(paint(clay, key == "glow"))
        night = index == 3
        if night:
            sun.data.energy, world.node_tree.nodes["Background"].inputs[1].default_value = 0.12, 0.05
        for ob in figure:
            ob.hide_render = clay
        d = Vector((*way, 0)).normalized()
        camera.location = Vector((middle.x, middle.y, 0)) + d * reach * 1.15 + UP * eye if eye else middle + (d * 0.75 + UP) * reach * 1.1
        look = (middle - camera.location).normalized()
        fit = points[:: max(len(points) // 900, 1)] + ([spot + UP * 5, spot] if not small and eye else [])
        angle = max(math.acos(min(look.dot((p - camera.location).normalized()), 1)) for p in fit)
        camera.data.angle = min(angle * 2.08, 2.4)
        camera.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{path}_{index}.png"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in arguments[1:] or PLANTS:
        k.reset()
        parts = PLANTS[name]()
        total = 0
        for part in PARTS[name]:
            k.export(parts[part], folder / f"{name}_{part}.json")
            total += sum(len(p.vertices) - 2 for p in parts[part].data.polygons)
        spread = [(min(v.co[i] for o in parts.values() for v in o.data.vertices), max(v.co[i] for o in parts.values() for v in o.data.vertices)) for i in range(3)]
        print("PLANT", name, "triangles", total, "size", [round(b - a, 1) for a, b in spread], "low", round(spread[2][0], 2), "high", round(spread[2][1], 1))
        shoot(parts, folder / name)
