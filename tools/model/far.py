"""Far versions of the meadow trees: the same outline, mass and colours from 90 studs on, for a tenth of the triangles.

  blender -b --factory-startup --python tools/model/far.py -- grow PLAN.json     writes down how every tree of flora2.py grew
  blender -b --factory-startup --python tools/model/far.py -- lighter OUT        bush_broad, bush_dry, bush_cane with fewer triangles
  python tools/model/far.py make PLAN.json MODELS OUT [name ...]                 builds <name>_far_leaves and <name>_far_wood
  blender -b --factory-startup --python tools/model/far.py -- trunks MODELS OUT [name ...]   <name>_far_wood again, from the near trunk itself (TRUNKS): after `make`
  python tools/model/far.py walls MODELS OUT CELL CLOSE name ...                 clean skin <name>_far_rock for leaner.py (angle 25);
                                                   used: cliff_wide 0.4 5, cliff_tall and cliff_narrow 0.7 1

`grow` lets flora2 build the trees and notes every limb, leaf storey, frond, beard and broad leaf with its real points. `make`
spends a fixed number of triangles on them. MODELS = folders with the finished near models (comma between), colours come from there.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

SUNK = -0.3
# triangles for the wood, then what a tree spends on its leaves: tips of a storey, sides of the folded fronds ...
NAMES = ("tree_moss", "tree_moss_olive", "tree_moss_young", "tree_highland", "tree_highland_olive", "tree_highland_young", "tree_rust", "tree_rust_young", "giant")


def grow(target):
    sys.path.append(str(Path(__file__).parent))
    import flora2 as f
    import kit as k

    notes = []
    real = {n: getattr(f, n) for n in ("limb", "root", "crown", "frond", "beard", "plume", "shelf")}
    row = lambda p: [round(float(x), 4) for x in p]

    def limb(points, *a, **more):
        notes.append({"kind": "limb", "points": [row(p) for p in points]})
        return real["limb"](points, *a, **more)

    def root(*a, **more):
        ob = real["root"](*a, **more)
        notes[-1]["kind"] = "root"
        return ob

    def leafy(kind, at_index):
        def run(skin, *a, **more):
            start, faces = len(skin.points), len(skin.faces)
            real[kind](skin, *a, **more)
            note = {"kind": kind, "at": row(a[at_index]), "dots": [row(p) for p in skin.points[start:]], "faces": [[i - start for i in g] for g in skin.faces[faces:]]}
            if kind == "crown":
                note["reach"], note["twigs"] = a[2], a[3]
            if kind == "frond":
                note["path"] = [row(f.Vector(a[0]) + f.Vector(p)) for p in a[1]]
            notes.append(note)
        return run

    def shelf(*a, **more):
        ob, ribs, keel = real["shelf"](*a, **more)
        notes.append({"kind": "shelf", "top": [[row(ob.data.vertices[i * 8 + x].co) for x in range(8)] for i in range(13)]})
        return ob, ribs, keel

    f.limb, f.root, f.shelf = limb, root, shelf
    for kind, index in (("crown", 1), ("frond", 0), ("beard", 0), ("plume", 0)):
        setattr(f, kind, leafy(kind, index))
    plan = {}
    for name in NAMES:
        k.reset()
        notes.clear()
        getattr(f, name)()
        plan[name] = list(notes)
        print("GROWN", name, len(notes))
    Path(target).write_text(json.dumps(plan))


def trunks(models, out, *names):
    """The near trunk without its twigs, brought down by collapsing edges: swells, bent arms and the flare of the roots stay, which
    tubes of four sides cannot show."""
    import bpy
    import bmesh

    for name in names or TRUNKS:
        budget, tone, kind = *TRUNKS[name], "_stalk" if name == "giant" else "_wood"
        path = Path(models) / f"{name}{kind}.json"
        data = json.loads(path.read_text())
        bm = bmesh.new()
        dots = [bm.verts.new((-x, z, y)) for x, y, z in data["v"]]
        for face in data["f"]:
            try:
                bm.faces.new([dots[i] for i in face[:3]])
            except ValueError:
                pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
        todo, lumps = set(bm.verts), []
        while todo:
            lump, edge = set(), [todo.pop()]
            while edge:
                v = edge.pop()
                lump.add(v)
                for e in v.link_edges:
                    o = e.other_vert(v)
                    if o in todo:
                        todo.discard(o)
                        edge.append(o)
            lumps.append(lump)
        area = lambda lump: sum(g.calc_area() for g in {g for v in lump for g in v.link_faces})
        most = max(area(l) for l in lumps)
        bmesh.ops.delete(bm, geom=[v for l in lumps if area(l) < most * 0.12 for v in l], context="VERTS")
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        m = ob.modifiers.new("Less", "DECIMATE")
        m.ratio = budget / len(me.polygons)
        bpy.ops.object.modifier_apply(modifier=m.name)
        near, mesh = Near(path), Mesh()
        me = ob.data
        spots, ups = [np.array(v.co) for v in me.vertices], [np.array(v.normal) for v in me.vertices]
        mesh.add(spots, [near.color(p, 3 if name == "giant" else 20) * tone for p in spots], ups, [tuple(p.vertices) for p in me.polygons])
        print("TRUNK", name, mesh.write(Path(out) / f"{name}_far_wood.json"))


def lighter(out):
    """The three bushes that stand by the hundred, grown again with the same shape: stems end in a point and lose rings, leaves
    are single kites, sprays are one larger leaf. Names stay the same, so they can take the place of the old files."""
    sys.path.append(str(Path(__file__).parent))
    import flora2 as f
    import kit as k

    leaf, stick = f.Skin.leaf, f.Skin.stick
    plan = {  # longer, wider, leaves per name that keep the full shape, share of side leaves in a spray, rings of a stem
        "bush_broad": dict(size=(1.02, 1.08), broad=8, sides=1, rings=3),
        "bush_dry": dict(size=(1.4, 1.6), broad=0, sides=9, rings=3),
        "bush_cane": dict(size=(1.04, 1.16), broad=0, sides=1, rings=4, row=11),  # of the 11 leaves of a cane the inner pair goes
    }
    Path(out).mkdir(parents=True, exist_ok=True)
    for name, how in plan.items():
        k.reset()
        count = {"leaf": 0, "broad": 0, "side": 0}

        def light_leaf(self, at, way, up, long, wide, low, tip, centre=None, fold=0.22, droop=0.1, broad=False, soft=0.65):
            a, b = how["size"]
            count["leaf"] += 1
            if "row" in how and (count["leaf"] - 1) % how["row"] < 2:
                self.rng.uniform(-0.1, 0.1)
                return
            if broad and count["broad"] < how["broad"] * 9 and count["broad"] % 9 == 0:
                count["broad"] += 1
                return leaf(self, at, way, up, long, wide, low, tip, centre, fold, droop, True, soft)
            count["broad"] += broad
            leaf(self, at, way, up, long * a, wide * b, low, tip, centre, fold, droop, False, soft)

        def light_spray(self, at, way, up, long, wide, low, tip, centre=None, spread=0.75, **more):
            way, side, n = self.frame(way, up)
            self.leaf(at - way * long * 0.15, way, n, long, wide, low, tip, centre, **more)
            first = self.rng.choice((-1, 1))
            for s in (-1, 1):
                turn = s * spread * self.rng.uniform(0.8, 1.35)
                size = long * self.rng.uniform(0.62, 0.86)
                count["side"] += 1
                if count["side"] % how["sides"] == 0:
                    self.leaf(at + way * long * (0.05 if s == first else 0.36), f.about(way, n, turn), n, size, wide * 0.9, low, tip, centre, **more)
                else:
                    self.rng.uniform(-0.1, 0.1)  # the same dice as before, so that every other leaf stays where it was

        def light_stick(self, points, color, sides=3):
            while len(points) > how["rings"]:
                del points[len(points) // 2]
            at, faces = len(self.points), len(self.faces)
            stick(self, points, color, sides)
            tip = len(self.points) - sides
            self.points[tip] = f.Vector(points[-1][0])
            self.normals[tip] = (f.Vector(points[-1][0]) - f.Vector(points[-2][0])).normalized()
            del self.points[tip + 1 :], self.normals[tip + 1 :], self.colors[tip + 1 :]
            last = [[i for i in g if i < tip] for g in self.faces[-sides:]]
            self.faces[-sides:] = [[a, b, tip] for a, b in last]

        f.Skin.leaf, f.Skin.spray, f.Skin.stick = light_leaf, light_spray, light_stick
        for key, ob in getattr(f, name)().items():
            k.export(ob, Path(out) / f"{name}_{key}.json")


# ---------------------------------------------------------------- far models


class Mesh:
    """Triangles in Blender axes, written out like kit.export."""

    def __init__(self):
        self.v, self.c, self.n, self.f = [], [], [], []

    def add(self, points, colors, normals, faces):
        start = len(self.v)
        self.v += [np.array((p[0], p[1], max(p[2], SUNK))) for p in points]
        self.c += [np.clip(c, 0, 255) for c in colors]
        self.n += [np.asarray(n) / max(np.linalg.norm(n), 1e-9) for n in normals]
        for a, b, c in faces:
            p, q, r = (np.asarray(points[i], float) for i in (a, b, c))
            way = np.cross(q - p, r - p)
            if np.linalg.norm(way) < 1e-5:
                continue
            if way.dot(self.n[start + a] + self.n[start + b] + self.n[start + c]) < 0:
                b, c = c, b
            self.f.append((start + a, start + b, start + c))

    def write(self, path, info=None):
        used = sorted({i for f in self.f for i in f})
        at = {i: k for k, i in enumerate(used)}
        turn = lambda p, d: [round(float(-p[0]), d), round(float(p[2]), d), round(float(p[1]), d)]
        data = {"name": Path(path).stem, "v": [turn(self.v[i], 3) for i in used], "c": [[round(float(x)) for x in self.c[i]] for i in used], "n": [turn(self.n[i], 2) for i in used],
                "f": [[*(at[i] for i in f), *(at[i] for i in f)] for f in self.f], "info": info or {}}
        Path(path).write_text(json.dumps(data, separators=(",", ":")))
        return len(self.f)


class Near:
    """The finished near model: where a far point takes its colour from."""

    def __init__(self, path):
        data = json.loads(Path(path).read_text())
        v = np.array(data["v"], float)
        self.v = np.stack((-v[:, 0], v[:, 2], v[:, 1]), 1)
        self.c = np.array(data["c"], float)
        self.under = np.zeros(len(v), bool)
        for a, b, c, *n in data["f"]:
            for i, m in zip((a, b, c), n):
                self.under[i] |= data["n"][m][1] < 0.2

    def color(self, p, count=12, above=False):
        """Mean of the nearest points. `above`: only from skins that look up, the underside has other colours."""
        d = ((self.v - np.asarray(p)) ** 2).sum(1) + (self.under * 1e4 if above else 0)
        i = np.argpartition(d, min(count, len(d) - 1))[:count]
        w = 1 / (np.sqrt(d[i]) + 0.3)
        return (self.c[i] * w[:, None]).sum(0) / w.sum()


def smooth(points, steps=6):
    """Catmull-Rom through the plan points, like kit.curve."""
    p = np.array(points, float)
    q = np.vstack((2 * p[0] - p[1], p, 2 * p[-1] - p[-2]))
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = q[i : i + 4]
        for s in range(steps):
            t = s / steps
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array(out + [p[-1]])


def simpler(path, slack):
    """Douglas-Peucker on place and radius."""
    keep = {0, len(path) - 1}
    todo = [(0, len(path) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        line = path[b] - path[a]
        t = np.clip(((path[a : b + 1, :3] - path[a, :3]) @ line[:3]) / max(line[:3] @ line[:3], 1e-9), 0, 1)
        off = np.linalg.norm(path[a : b + 1] - (path[a] + t[:, None] * line), axis=1)
        i = int(off.argmax())
        if off[i] > slack:
            keep.add(a + i)
            todo += [(a, a + i), (a + i, b)]
    return path[sorted(keep)]


FAT = {3: 1.21, 4: 1.11, 5: 1.07, 6: 1.05}  # so that a stem of few sides looks as wide as the round one


def tube(mesh, near, path, sides, tip=True, tone=1.0):
    a, rings = None, []
    for i, p in enumerate(path):
        ahead = path[min(i + 1, len(path) - 1)][:3] - path[max(i - 1, 0)][:3]
        ahead = ahead / max(np.linalg.norm(ahead), 1e-9)
        if a is None:
            a = np.cross(ahead, (0.3, 1, 0) if abs(ahead[2]) > 0.7 else (0, 0, 1))
        a = a - ahead * a.dot(ahead)
        a /= np.linalg.norm(a)
        b = np.cross(ahead, a)
        if tip and i == len(path) - 1:
            rings.append([(p[:3], ahead)])
        else:
            rings.append([(p[:3] + d * p[3] * FAT[sides], d) for d in (a * math.cos(j / sides * math.tau) + b * math.sin(j / sides * math.tau) for j in range(sides))])
    points = [x[0] for r in rings for x in r]
    normals = [x[1] for r in rings for x in r]
    faces, at = [], 0
    for r, s in zip(rings, rings[1:]):
        for j in range(len(r)):
            o = (j + 1) % len(r)
            if len(s) == 1:
                faces.append((at + j, at + o, at + len(r)))
            else:
                faces += [(at + j, at + o, at + len(r) + o), (at + j, at + len(r) + o, at + len(r) + j)]
        at += len(r)
    mesh.add(points, [near.color(p + n * 0.3, 14) * tone for p, n in zip(points, normals)], normals, faces)


def wood(notes, near, budget, sides, tone):
    """The same limbs with fewer rings. One slack for the whole tree, as small as the budget allows."""
    limbs = [(n["kind"], smooth(n["points"])) for n in notes if n["kind"] in ("limb", "root")]
    plan = []
    for kind, path in limbs:
        while len(path) > 3 and path[1][2] < SUNK:
            path = path[1:]
        while len(path) > 3 and path[-2][2] < SUNK:
            path = path[:-1]
        thick = float(path[:, 3].max())
        long = float(np.linalg.norm(np.diff(path[:, :3], axis=0), axis=1).sum())
        if path[:, 3].argmax() > len(path) * 0.3 and path[0][3] < thick * 0.4:
            continue  # bulbs of the giant
        if thick < 0.5 and kind == "limb":
            path[0][3] *= 0.4  # a branch never starts thicker than the arm it grows from
        plan.append((kind, path, next(s for least, s in sides if thick >= least), thick, long))
    best = None
    for slack in np.geomspace(4, 0.05, 60):
        mesh = Mesh()
        for kind, path, n, thick, long in plan:
            line = simpler(path, slack * (0.5 if n > 3 else 1.6 if kind == "root" else 1))
            tube(mesh, near, line, n, path[-1][3] < 0.9, tone)
        if len(mesh.f) > budget and best:
            break
        best = mesh
    return best


def fans(mesh, near, notes, budget, tone, wide):
    """Leaf storeys, drawn twig by twig: every twig of the near tree becomes one pointed fan through its own outermost leaf tips.
    Two triangles each, the biggest get a torn rim (four) until the budget is used up."""
    twigs = []
    for note in notes:
        at = np.array(note["at"])
        for part in note.get("parts") or np.split(np.array(note["dots"]), note["twigs"]):
            out = part[:, :2].mean(0) - at[:2]
            out = np.array((*out, 0)) / np.linalg.norm(out)
            side = np.array((-out[1], out[0], 0))
            along, off = (part - at) @ out, (part - at) @ side
            tip = part[along.argmax()]
            # one border is the low one, the other the high one: the fan stands rolled and never shows only its edge
            left = part[np.argsort(off)[: len(off) // 5]]
            right = part[np.argsort(-off)[: len(off) // 5]]
            left, right = left[left[:, 2].argmin()], right[right[:, 2].argmax()]
            inner, middle = at + (0, 0, 0.1), part.mean(0)
            left, right = middle + (left - middle) * wide, middle + (right - middle) * wide
            size = np.linalg.norm(np.cross(tip - inner, right - left))
            twigs.append((size, inner, left, tip, right, at - np.array((0, 0, note["reach"] * 0.6))))
    twigs.sort(key=lambda t: -t[0])
    spare = budget - 2 * len(twigs)
    for size, inner, left, tip, right, centre in twigs:
        points = [inner, left, tip, right]
        faces = [(0, 1, 2), (0, 2, 3)]
        if spare >= 2:
            spare -= 2
            cut = lambda a, b: inner + ((a + b) / 2 - inner) * 0.74
            points, faces = [inner, left, cut(left, tip), tip, cut(tip, right), right], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]
        normals = [np.array((0, 0, 0.45)) + (q - centre) / np.linalg.norm(q - centre) * 0.55 for q in points]
        mesh.add(points, [near.color(q, 10) * tone for q in points], normals, faces)


def storeys(mesh, near, notes, budget, tone, high):
    """Leaf storeys, each one star: its tips are those of the twigs, the notches between them stand against them in height (times `high`),
    so that the storey is closed from above and has the thickness of the near one from the side. Two triangles a twig, the
    longest twigs get a second tip until the budget is used up."""
    stars = []
    for note in notes:
        at = np.array(note["at"])
        rays = []
        for part in note.get("parts") or np.split(np.array(note["dots"]), note["twigs"]):
            d = part - at
            r = np.hypot(d[:, 0], d[:, 1])
            out = part[:, :2].mean(0) - at[:2]
            rays.append((math.atan2(out[1], out[0]), part, part[r.argmax()], float(r.max())))
        stars.append((at, note["reach"], sorted(rays, key=lambda x: x[0])))
    spare = budget - 2 * sum(len(s[2]) for s in stars)
    double = {id(ray[1]) for ray in sorted((ray for s in stars for ray in s[2]), key=lambda ray: -ray[3])[: max(spare // 2, 0)]}
    for index, (at, reach, rays) in enumerate(stars):
        points, tips = [at + (0, 0, 0.12)], []
        for i, (a, part, tip, far) in enumerate(rays):
            b = rays[(i + 1) % len(rays)][0] + (math.tau if i + 1 == len(rays) else 0)
            low, top, mid = np.percentile(part[:, 2], 8), np.percentile(part[:, 2], 92), part[:, 2].mean()
            level = lambda up: mid + ((top if up else low) - mid) * high
            up = (i + index) % 2
            spread = lambda w, r, z: np.array((at[0] + math.cos(w) * r, at[1] + math.sin(w) * r, z))
            ta = math.atan2(tip[1] - at[1], tip[0] - at[0])
            if id(part) in double:
                wide = min(0.5 * (b - a), 0.42)
                rows = [spread(ta - wide, far * 0.93, level(up)), spread(ta, far * 0.6, mid), spread(ta + wide * 0.8, far, level(not up))]
            else:
                rows = [spread(ta, far, level(up))]
            tips += rows
            gap = b - a
            tips.append(spread(a + gap / 2, min(far, rays[(i + 1) % len(rays)][3]) * (0.4 if gap < 1.9 else 0.22), level(not up) if gap < 1.9 else mid))
        points += tips
        n = len(tips)
        centre = at - np.array((0, 0, reach * 0.6))
        normals = [np.array((0, 0, 0.45)) + (q - centre) / np.linalg.norm(q - centre) * 0.55 for q in points]
        mesh.add(points, [near.color(q, 12) * tone * (0.86 if j == 0 else 1) for j, q in enumerate(points)], normals, [(0, j + 1, (j + 1) % n + 1) for j in range(n)])


def plumed(mesh, near, note, steps, tone, wide):
    """Young frond as a feather: to each side one pointed vane a step, notched between them, all on one bent rib."""
    dots, path = np.array(note["dots"]), smooth(note["path"])
    far = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))))
    want = np.array(steps) * far[-1]
    spine = np.stack([np.interp(want, far, path[:, j]) for j in range(3)], 1)
    flat = path[-1] - path[0]
    side = np.array((-flat[1], flat[0], 0)) / max(np.hypot(flat[0], flat[1]), 1e-9)
    along = np.array([far[((path - d) ** 2).sum(1).argmin()] for d in dots])
    for i in range(len(spine) - 1):
        a, b = spine[i], spine[i + 1]
        ahead = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        up = np.cross(side, ahead)
        up = up * (1 if up[2] > 0 else -1) + (0, 0, 0.4)
        here = np.abs(along - want[i + 1]) < (want[i + 1] - want[i]) * 0.6
        for s in (-1, 1):
            those = dots[here & ((dots - path[0]) @ side * s > 0.1)]
            if not len(those):
                continue
            w = np.percentile(np.abs((those - path[0]) @ side), 92) * wide * (0.45 if i == 0 and len(spine) > 3 else 1)
            tip = b + side * s * w + (0, 0, min(np.percentile(those[:, 2], 25) - b[2], 0) * 0.8) + ahead * 0.15
            points = [a, b + ahead * (0.45 if i == len(spine) - 2 else 0.0), tip]
            mesh.add(points, [near.color(p * 0.35 + tip * 0.65, 14, True) * tone for p in points], [up, up, up + side * s * 0.6], [(0, 1, 2)])


def feather(mesh, near, note, steps, fold, tone, full):
    """Frond: folded blade as wide as the leaflets really reach. Without fold it is rolled, so that no side sees only its edge."""
    cells = len(steps) - 1
    dots, path = np.array(note["dots"]), smooth(note["path"])
    far = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))))
    want = np.array(steps) * far[-1]
    spine = np.stack([np.interp(want, far, path[:, j]) for j in range(3)], 1)
    flat = path[-1] - path[0]
    side = np.array((-flat[1], flat[0], 0)) / max(np.hypot(flat[0], flat[1]), 1e-9)
    off = (dots - path[0]) @ side
    along = np.array([far[((path - d) ** 2).sum(1).argmin()] for d in dots])
    step = far[-1] / cells
    end = dots[along > far[-1] * 0.9].mean(0) if (along > far[-1] * 0.9).any() else spine[-1]
    spine[-1] = end
    points, normals, rows = [], [], []
    out = np.array((flat[0], flat[1], 0)) / max(np.hypot(flat[0], flat[1]), 1e-9)
    for i in range(cells + 1):
        ahead = spine[min(i + 1, cells)] - spine[max(i - 1, 0)]
        up = np.cross(side, ahead)
        up = up / max(np.linalg.norm(up), 1e-9) * (1 if up[2] > 0 or abs(up[2]) < 0.3 and up @ out > 0 else -1)
        up = (up + (0, 0, 0.4)) / np.linalg.norm(up + (0, 0, 0.4))
        if i in (0, cells):
            rows.append([len(points)])
            points.append(spine[i])
            normals.append(up)
            continue
        here = np.abs(along - want[i]) < step * 0.6
        row = []
        for s in (-1, 1):
            those = dots[here & (off * s > 0.1)]
            w = np.percentile(np.abs((those - path[0]) @ side), 88) * full[i - 1] if len(those) else 0.4
            z = np.percentile(those[:, 2], 30) if len(those) else spine[i][2]
            q = spine[i] + side * s * w
            q[2] = z * 0.7 + q[2] * 0.3 if fold else q[2] + w * 0.55 * s * (1 if flat[0] > 0 else -1)
            row.append((q, up + side * s * 0.5))
        rows.append(list(range(len(points), len(points) + (3 if fold else 2))))
        points += [row[0][0], *([spine[i]] if fold else []), row[1][0]]
        normals += [row[0][1], *([up] if fold else []), row[1][1]]
    faces = []
    for a, b in zip(rows, rows[1:]):
        if len(a) == 1:
            faces += [(a[0], b[j], b[j + 1]) for j in range(len(b) - 1)]
        elif len(b) == 1:
            faces += [(b[0], a[j], a[j + 1]) for j in range(len(a) - 1)]
        else:
            for j in range(len(a) - 1):
                faces += [(a[j], b[j], b[j + 1]), (a[j], b[j + 1], a[j + 1])]
    mesh.add(points, [near.color(p, 14) * tone for p in points], normals, faces)


def hanging(mesh, near, note, tone, wide):
    """A beard of moss: one long drop."""
    dots = np.array(note["dots"])
    top, low = dots[dots[:, 2].argmax()], dots[dots[:, 2].argmin()]
    middle = dots[np.abs(dots[:, 2] - (top[2] * 0.55 + low[2] * 0.45)) < 0.3 * (top[2] - low[2]) + 0.05].mean(0)
    a = hash(round(top[0] * 7)) % 7
    side = np.array((math.cos(a), math.sin(a), 0)) * wide
    mesh.add([middle * 0.4 + top * 0.6 - side, middle * 0.4 + top * 0.6 + side, low], [near.color(p, 8) * tone for p in (top, middle, low)], [np.cross(side, (0, 0, 1))] * 3, [(0, 1, 2)])


def blade(mesh, near, note, tone):
    """Small arched leaf of the giant: four triangles."""
    dots = np.array(note["dots"]).reshape(-1, 3, 3)
    pick = [dots[0][1], dots[2][0], dots[2][2], dots[4][0], dots[4][2], dots[5][1]]
    n = [np.array((0, 0, 1.0))] * 6
    mesh.add(pick, [near.color(p + (dots[2][1] - p) * 0.5, 8, True) * tone for p in pick], n, [(0, 1, 2), (1, 3, 4), (1, 4, 2), (3, 5, 4)])


def plate(mesh, near, note, tone, rows=(0, 4, 8, 12), cols=(0, 3, 7)):
    """Broad leaf of the giant: the real sheet, every fourth row."""
    top = np.array(note["top"])
    points, normals, faces = [], [], []
    for i in rows:
        for j in cols:
            points.append((top[i][3] + top[i][4]) / 2 if j == 3 else top[i][j])
            if j == 3 and i == rows[-1]:
                points[-1] = (points[-1] + top[i - 2][3]) / 2  # torn end
            d = points[-1] - top[5][3]
            normals.append(np.array((0, 0, 1.0)) + 0.35 * d / max(np.linalg.norm(d), 1e-6))
    m = len(cols)
    for i in range(len(rows) - 1):
        for j in range(m - 1):
            a = i * m + j
            faces += [(a, a + m, a + m + 1), (a, a + m + 1, a + 1)]
    mesh.add(points, [(near.color(p + (top[5][3] - p) * 0.2, 5, True) + near.color(p + (top[5][3] - p) * (0.2 if i % m == 1 and i < len(points) - m else 0.0), 5, i % m == 1 and i < len(points) - m)) / 2 * tone for i, p in enumerate(points)], normals, faces)  # plum rim, green middle


# ---------------------------------------------------------------- rock walls


def relief(path, cell):
    """Front and back of the near model as two depth maps over (x, z); nan where there is air."""
    data = json.loads(Path(path).read_text())
    v = np.array(data["v"], float)
    v = np.stack((-v[:, 0], v[:, 2], v[:, 1]), 1)
    low, high = v.min(0), v.max(0)
    xs, zs = np.arange(low[0] + cell / 2, high[0], cell), np.arange(max(low[2], SUNK) + cell / 2, high[2], cell)
    front, back = np.full((len(xs), len(zs)), np.nan), np.full((len(xs), len(zs)), np.nan)
    for f in data["f"]:
        a, b, c = v[f[0]], v[f[1]], v[f[2]]
        area = (b[0] - a[0]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[0] - a[0])
        if abs(area) < 1e-9:
            continue
        i = np.flatnonzero((xs >= min(a[0], b[0], c[0])) & (xs <= max(a[0], b[0], c[0])))
        j = np.flatnonzero((zs >= min(a[2], b[2], c[2])) & (zs <= max(a[2], b[2], c[2])))
        if not len(i) or not len(j):
            continue
        x, z = np.meshgrid(xs[i], zs[j], indexing="ij")
        u = ((x - a[0]) * (c[2] - a[2]) - (z - a[2]) * (c[0] - a[0])) / area
        w = ((b[0] - a[0]) * (z - a[2]) - (b[2] - a[2]) * (x - a[0])) / area
        y = np.where((u >= 0) & (w >= 0) & (u + w <= 1), a[1] + u * (b[1] - a[1]) + w * (c[1] - a[1]), np.nan)
        at = np.ix_(i, j)
        front[at], back[at] = np.fmin(front[at], y), np.fmax(back[at], y)
    return xs, zs, front, back


def walls(models, out, cell, close=3, *names):
    """Step one for a rock wall: one clean skin over its front, borders folded back. The near model is a heap of overlapping
    blocks without a back, decimating that tears it apart. leaner.py then brings the skin down to its triangles."""
    Path(out).mkdir(parents=True, exist_ok=True)
    for name in names:
        path = next(Path(d) / f"{name}.json" for d in models.split(",") if (Path(d) / f"{name}.json").exists())
        xs, zs, front, back = relief(path, cell)
        rock = ~np.isnan(front)
        for _ in range(2):  # pinholes
            pad_ = np.pad(rock, 1)
            around = sum(pad_[1 + i : pad_.shape[0] - 1 + i, 1 + j : pad_.shape[1] - 1 + j].astype(int) for i in (-1, 0, 1) for j in (-1, 0, 1)) - rock
            fill = ~rock & (around >= 5)
            for i, j in zip(*np.nonzero(fill)):
                front[i, j] = np.nanmax(front[max(i - 1, 0) : i + 2, max(j - 1, 0) : j + 2])
            rock = (rock & (around >= 3)) | fill
        front = np.where(rock, front, np.nan)
        if close > 1:  # joints narrower than this close, their dark paint stays
            half = close // 2
            slide = lambda f, how: how(np.stack([np.pad(f, ((half, half), (0, 0)), constant_values=np.nan)[k : k + len(f)] for k in range(close)]), axis=0)
            shut = slide(slide(front, np.nanmin), np.nanmax)
            front = np.where(rock, np.fmin(front, shut), np.nan)
        deep = float(np.nanpercentile(back, 90))
        near, mesh, at = Near(path), Mesh(), {}

        def dot(i, j, behind=False):
            key = (i, j, behind)
            if key not in at:
                x = xs[i] + (cell / 2 if i == len(xs) - 1 else -cell / 2 if i == 0 else 0)
                z = SUNK if j == 0 else zs[j] + (cell / 2 if j == len(zs) - 1 else 0)
                p = np.array((x, max(deep, front[i, j] + 1) if behind else front[i, j], z))
                at[key] = len(mesh.v)
                mesh.v.append(p)
                mesh.c.append(near.color((x, front[i, j], z), 2))
                mesh.n.append(np.array((0, -1.0, 0)))
            return at[key]

        edges = set()
        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                q = [c for c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)) if rock[c]]
                if len(q) < 3:
                    continue
                flip = len(q) == 4 and abs(front[q[0]] - front[q[2]]) > abs(front[q[1]] - front[q[3]])
                for t in ([(1, 2, 3), (1, 3, 0)] if flip else [(0, 1, 2), (0, 2, 3)][: len(q) - 2]):
                    c = [q[k] for k in t]
                    mesh.f.append(tuple(dot(*k) for k in c))
                    for e in zip(c, c[1:] + c[:1]):
                        edges.remove(e[::-1]) if e[::-1] in edges else edges.add(e)
        for a, b in edges:
            if a[1] or b[1]:  # not along the ground
                mesh.f += [(dot(*b), dot(*a), dot(*a, True)), (dot(*b), dot(*a, True), dot(*b, True))]
        print("SKIN", name, mesh.write(Path(out) / f"{name}_far_rock.json", {"material": "Rock"}))


STEPS = (0, 0.36, 0.7, 1)
TRUNKS = {"tree_moss": (104, 0.86), "tree_moss_olive": (100, 0.86), "tree_highland": (116, 0.88), "tree_highland_olive": (116, 0.88), "tree_rust_young": (50, 0.95), "giant": (88, 0.84)}  # triangles, tone
TREES = {  # wood: triangles, sides by radius, tone; leaves: triangles for the fans, `big` = fronds longer than this are folded
    "tree_moss": dict(wood=(96, ((1.6, 6), (0, 3)), 1.0), stars=156, high=1.0, tone=0.93, beard=0.2),
    "tree_moss_olive": dict(wood=(96, ((1.6, 6), (0, 3)), 1.0), stars=156, high=1.0, tone=0.93, beard=0.2),
    "tree_moss_young": dict(wood=(62, ((0.5, 4), (0, 3)), 1.0), fans=88, wide=1.35, tone=0.92),
    "tree_highland": dict(wood=(112, ((1.0, 4), (0, 3)), 1.0), stars=160, high=1.2, tone=0.95),
    "tree_highland_olive": dict(wood=(112, ((1.0, 4), (0, 3)), 1.0), stars=160, high=1.2, tone=0.95),
    "tree_highland_young": dict(wood=(72, ((0.4, 4), (0, 3)), 1.0), fans=76, wide=1.35, tone=0.94),
    "tree_rust": dict(wood=(104, ((0.8, 5), (0, 3)), 1.0), tone=0.9, big=10, full=(0.68, 0.68)),
    "tree_rust_young": dict(wood=(48, ((0.6, 4), (0, 3)), 1.0), tone=1.04, vanes=0.74, steps=(0.1, 0.34, 0.56, 0.78, 1)),
    "giant": dict(wood=(80, ((1.5, 6), (0, 3)), 1.15), tone=0.86),
}


def make(plan, models, out, only=()):
    plan = json.loads(Path(plan).read_text())
    near = lambda name: Near(next(Path(d) / f"{name}.json" for d in models.split(",") if (Path(d) / f"{name}.json").exists()))
    Path(out).mkdir(parents=True, exist_ok=True)
    for name, how in TREES.items():
        if only and name not in only:
            continue
        notes = plan[name]
        bark, leaves = near(name + ("_stalk" if name == "giant" else "_wood")), near(name + "_leaves")
        trunk = wood(notes, bark, *how["wood"])
        mesh, tone = Mesh(), how["tone"]
        if "fans" in how:
            fans(mesh, leaves, [n for n in notes if n["kind"] == "crown"], how["fans"], tone, how["wide"])
        if "stars" in how:
            storeys(mesh, leaves, [n for n in notes if n["kind"] == "crown"], how["stars"], tone, how["high"])
        for note in notes:
            kind = note["kind"]
            if kind == "frond" and "vanes" in how:
                plumed(mesh, leaves, note, how["steps"] if len(note["dots"]) > 100 else (0, 0.55, 1), tone, how["vanes"])
            elif kind == "frond":
                path = np.array(note["path"])
                long = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
                feather(mesh, leaves, note, how.get("steps", STEPS), long > how["big"], tone, how["full"])
            elif kind == "beard":
                hanging(mesh, leaves, note, tone, how["beard"])
            elif kind == "plume":
                blade(mesh, leaves, note, tone)
            elif kind == "shelf":
                plate(mesh, leaves, note, tone)
        a, b = mesh.write(Path(out) / f"{name}_far_leaves.json"), trunk.write(Path(out) / f"{name}_far_wood.json")
        print(f"FAR {name:22} leaves {a:4} wood {b:4} sum {a + b}")


if __name__ == "__main__":
    if "--" in sys.argv:
        rest = sys.argv[sys.argv.index("--") + 1 :]
        {"grow": grow, "lighter": lighter, "trunks": trunks}[rest[0]](*rest[1:])
    elif sys.argv[1] == "walls":
        walls(*sys.argv[2:4], float(sys.argv[4]), int(sys.argv[5]), *sys.argv[6:])
    else:
        make(*sys.argv[2:5], only=sys.argv[5:])
