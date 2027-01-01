"""blender -b --factory-startup --python tools/model/quarter_forest.py -- OUT_DIR [models] [--quick] [--dry] [--check] [--view=a,b]

Forest of Bubble Meadow (docs/STIL.md version 2, tools/model/AUFTRAG.md): the three giants of the Canopy Village with their decks,
rope bridge, hollow stump, leaning giant and the small things of the forest floor.
A model returns its pieces, one per mesh; the name starts with the Roblox material, see ROBLOX. `<model>_far` is one mesh for the distance.
Blender (x, y, z) stands at Roblox (-x, z, y). The trees are turned so that yaw 0 fits the plan: -Y here is north (the ravine).
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import flora2 as f
import kit as k
import outpost as o
import quarter_terraces as t
import quarter_village as q
from outpost import FABRIC, GLOW, METAL, STONE, WOOD, box, flat, hang, lathe, make, mat, put, recolor, rod, tint
from quarter_village import OLD, UP, anchor, at, collider, drop_below, far_mesh, slope, split_at

mix, rgb, TAU, V = k.mix, k.rgb, math.tau, Vector
C = dict(q.C)
ROBLOX = {**q.ROBLOX, "husk": "Wood"}
ANCHORS = {}
PALE = mix(C["bark"], C["metal"], 0.34)  # smooth grey bark of the giants
VINE = mix(mix(C["bark_dark"], C["bark"], 0.45), C["rust"], 0.12)  # stranglers
HUSK = (mix(C["bark_dark"], C["rust"], 0.3), mix(C["bark"], C["rust"], 0.28), mix(C["canvas"], C["bark"], 0.45))
CREAM = mix(C["canvas"], C["metal"], 0.35)
TONES = (mix(C["deep"], C["bark_dark"], 0.12), mix(C["teal"], C["moss"], 0.25), mix(C["teal"], C["olive"], 0.55))


# ---------------------------------------------------------------- helpers


def pole(points, color, sides=4, steps=1):
    return k.tube([tuple(p) if len(p) == 4 else (*p[0], p[1]) for p in points], color, sides=sides, steps=steps)


def grown(points, rng, sides=5, steps=1, color=None):
    """Peeled, slightly ribbed branch through (point, radius) pairs."""
    ob = f.limb([(*p, r) for p, r in points], sides=sides, steps=steps, lobes=2, depth=0.1, seed=rng.random() * 9)
    return recolor(ob, lambda p, c, tone=tint(color or mix(C["bark"], OLD, rng.uniform(0.1, 0.6)), rng, 0.1): tone)[0]


def slat(corners, thick, color):
    """Board with a free outline; `corners` = upper side."""
    top = [V(p) for p in corners]
    n = len(top)
    verts = top + [p - UP * thick for p in top]
    faces = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return make(verts, faces, color)


def lamp(p, rng, size=1.0, cord=1.4):
    """Residents' lamp, light version: resin pane in a bark hood."""
    p = V(p)
    top = p - UP * cord
    r = 0.55 * size
    hood = put(lathe([(r * 1.5, -0.25 * size), (r * 0.7, 0.14 * size), (0.0, 0.4 * size)], C["bark_dark"], 6, [C["bark"], C["bark_dark"], C["bark"]]), top, yaw=rng.uniform(0, 60))
    pane = put(lathe([(0, -1.5 * size), (r * 0.85, -1.15 * size), (r * 0.8, -0.1 * size)], C["lamp"], 5, [mix(C["lamp"], C["paint"], 0.45), C["lamp"], mix(C["lamp"], C["paint"], 0.25)]), top)
    return mat(FABRIC, rod(p, top + UP * 0.3 * size, 0.06 * size, C["rope"], 3)) + mat(WOOD, hood) + mat(GLOW, pane)


def strand(points, radius, color):
    """Rope without end caps, three sides: cheap enough for a whole village of railings."""
    skin = f.Skin(1)
    skin.stick([(V(p), radius) for p in points], color, 3)
    ob = skin.object("Rope")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def slack(a, b, sag, radius, color, cells=2):
    return strand([a.lerp(b, i / cells) - UP * (sag * 4 * (i / cells) * (1 - i / cells)) for i in range(cells + 1)], radius, color)


def line(points):
    return [(*at(a, r, z), w) for a, r, z, w in points]


def turned(p, angle):
    return Matrix.Rotation(math.radians(angle), 3, "Z") @ V(p)


def railing(a, b, rng, high=3.4, ends=(True, True), gap=5.0, mesh=0.0):
    """Posts, a hand pole and two ropes from a to b (feet). Returns wood, ropes."""
    a, b = V(a), V(b)
    n = max(round((b - a).length / gap), 1)
    wood, ropes, tops = [], [], []
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        top = p + UP * (high + rng.uniform(-0.05, 0.3)) + V((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 0))
        tops.append((p, top))
        if (i == 0 and not ends[0]) or (i == n and not ends[1]):
            continue
        wood.append(rod(p - UP * 0.95, top, 0.2, tint(mix(C["bark"], OLD, rng.uniform(0, 0.7)), rng, 0.1), 4, end=0.13))
    for (p, x), (r, y) in zip(tops, tops[1:]):
        x, y = x - UP * 0.25, y - UP * 0.25
        ropes.append(slack(x, y, rng.uniform(0.12, 0.3), 0.12, tint(C["rope"], rng, 0.1)))
        ropes.append(slack(p.lerp(x, 0.5), r.lerp(y, 0.5), 0, 0.08, tint(C["rope"], rng, 0.1), 1))
        if rng.random() < mesh:  # withies woven between the ropes
            for j in range(4):
                u = (j + 0.5) / 4
                ropes.append(strand([p.lerp(r, u + rng.uniform(-0.06, 0.06)) + UP * 0.1, x.lerp(y, u) - UP * 0.1], 0.07, C["bark"]))
    return wood, ropes


def rail_box(a, b):
    return slope(V(a) + UP * 3.4, V(b) + UP * 3.4, 0.5, 3.7, walk=False)


class Way:
    """Stair in straight flights through corners; treads fan out at the bends."""

    def __init__(self, corners):
        self.p = [V(c) for c in corners]
        self.far = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.far.append(self.far[-1] + (b - a).length)
        self.long = self.far[-1]

    def on(self, d):
        d = min(max(d, 0), self.long - 1e-3)
        i = max(j for j in range(len(self.p) - 1) if self.far[j] <= d + 1e-6)
        return self.p[i].lerp(self.p[i + 1], (d - self.far[i]) / (self.far[i + 1] - self.far[i]))

    def heading(self, d):
        a, b = self.on(d - 2.6), self.on(d + 2.6)
        return math.degrees(math.atan2(b.y - a.y, b.x - a.x))

    def gap(self, p):
        """Flat distance and height of the way where it is nearest in the flat, over flights near this height."""
        best = (99, 0)
        for a, b in zip(self.p, self.p[1:]):
            if a.z - 4 < p.z < b.z + 12:
                g = q.segment_gap(p, a, b)
                if g[0] < best[0] and g[1] - 2.5 < p.z < g[1] + 9:
                    best = g
        return best


def stair(way, rng, wide=6.0, inner_from=8.0, first=0):
    """Treads on two grown stringers, ropes on posts. Returns wood, ropes, colliders."""
    wood, ropes, boxes = [], [], []
    rise = way.p[-1].z - way.p[0].z
    n = round(rise / 1.16)
    going = math.sqrt(max(way.long**2 - rise**2, 1)) / n
    for s in range(n):
        d = (s + 0.5) * way.long / n
        p = way.on(d)
        tone = mix(C["canvas"], C["bark"], 0.15) if rng.random() < 0.05 else tint(OLD, rng, 0.14)
        wood.append(put(box((0, 0, 0), (going * 1.12, wide + rng.uniform(-0.3, 0.35), 0.32), tone, (rng.uniform(-1.2, 1.2), rng.uniform(-2, 2), rng.uniform(-2, 2)), bevel=0, crook=0.05, seed=s), p + UP * 0.1, yaw=way.heading(d))[0])
    for i, (a, b) in enumerate(zip(way.p, way.p[1:])):
        flat_way = V((b.x - a.x, b.y - a.y, 0)).normalized()
        out = flat_way.cross(UP)
        if out.dot((a + b) / 2) < 0:
            out = -out
        for s in (-2.2, 2.2):
            wood.append(grown([(a + out * s - UP * 0.5, 0.36), (a.lerp(b, 0.5) + out * s - UP * 0.72, 0.33), (b + out * s - UP * 0.5, 0.36)], rng))
        boxes.append(slope(a + UP * 0.22, b + UP * 0.22, wide, 0.8, extra=1.6))
        boxes.append(slope(a + out * (wide / 2 + 0.1) + UP * 3.4, b + out * (wide / 2 + 0.1) + UP * 3.4, 0.4, 3.6, walk=False, extra=0.8))
        if i >= first:
            boxes.append(slope(a - out * (wide / 2 + 0.1) + UP * 3.4, b - out * (wide / 2 + 0.1) + UP * 3.4, 0.4, 3.6, walk=False))
    for side in (1, -1):
        m = round(way.long / 6.2)
        tops = []
        for j in range(m + 1):
            d = min(max(way.long * j / m, 0.5), way.long - 0.5)
            p = way.on(d)
            if side < 0 and p.z - way.p[0].z < inner_from * 0.5 - 1:
                continue
            h = math.radians(way.heading(d))
            out = V((math.sin(h), -math.cos(h), 0)) * side
            if out.dot(V((p.x, p.y, 0))) * side < 0:
                out = -out
            foot = p + out * (wide / 2 - 0.05)
            top = foot + UP * rng.uniform(3.4, 3.8) + out * rng.uniform(0, 0.25)
            wood.append(rod(foot - UP * 0.8, top, 0.18, tint(mix(C["bark"], OLD, rng.uniform(0, 0.7)), rng, 0.1), 4, end=0.12))
            tops.append((foot, top - UP * 0.25))
        for (p, x), (r, y) in zip(tops, tops[1:]):
            ropes.append(slack(x, y, rng.uniform(0.15, 0.35), 0.11, tint(C["rope"], rng, 0.1)))
            ropes.append(slack(p.lerp(x, 0.5), r.lerp(y, 0.5), 0, 0.07, tint(C["rope"], rng, 0.1), 1))
    return wood, ropes, boxes


class Deck:
    """Platform with `n` sides round the trunk. `turn` = direction of the first side, `ap` = distance of the sides from the middle."""

    def __init__(self, z, n, turn, ap, bridges=(), landings=(), huts=(), square=False):
        self.z, self.n, self.turn, self.ap, self.bridges, self.landings, self.huts, self.square = z, n, turn, ap, bridges, landings, huts, square
        self.half = ap * math.tan(math.pi / n)

    def spot(self, side, out, along, up=0.0):
        """side = direction in degrees; out from the middle, along = counter-clockwise."""
        return turned((out, along, self.z + up), side)

    def sides(self):
        return [self.turn + i * 360 / self.n for i in range(self.n)]

    def side_of(self, angle):
        return min(self.sides(), key=lambda s: abs((s - angle + 180) % 360 - 180))

    def gaps(self, side):
        """Free intervals of the rail along this side."""
        same = lambda s: abs((s - side + 180) % 360 - 180) < 0.1
        if any(same(l[0]) for l in self.landings):
            return []
        cuts = []
        for b in self.bridges:
            if same(self.side_of(b)):
                c = self.ap * math.tan(math.radians((b - side + 180) % 360 - 180))
                cuts.append((c - 3.4, c + 3.4))
        if any(same(h) for h in self.huts):
            cuts.append((-3.6, 3.6))
        left, x = [], -self.half
        for a, b in sorted(cuts):
            if a - x > 0.9:
                left.append((x, a))
            x = max(x, b)
        if self.half - x > 0.9:
            left.append((x, self.half))
        return left


DEPTH = 6.5  # how far a landing stands out


def build_deck(d, trunk, rng, struts=True, rim_mesh=0.2):
    wood, ropes, boxes = [], [], []
    inner = trunk(d.z)[1] + 0.55
    rows = round((d.ap - inner) / 2.05)
    tan = math.tan(math.pi / d.n)
    for side in d.sides():
        for i in range(rows):
            a, b = (inner + (d.ap - inner) * j / rows for j in (i, i + 1))
            b += rng.uniform(0, 0.28) if i == rows - 1 else -0.07
            up = rng.uniform(-0.05, 0.05)
            pts = [d.spot(side, a, -a * tan + 0.05, up), d.spot(side, a, a * tan - 0.05, up + rng.uniform(-0.03, 0.03)), d.spot(side, b, b * tan - 0.05 - rng.uniform(0, 0.12), up), d.spot(side, b, -b * tan + 0.05 + rng.uniform(0, 0.12), up)]
            wood.append(slat(pts[::-1], 0.32, tint(OLD, rng, 0.15)))
        corner = d.ap / math.cos(math.pi / d.n)
        ca = side + 180 / d.n
        r0 = trunk(d.z)[1]
        wood.append(grown([(at(ca, r0 - 0.6, d.z - 0.85), 0.5), (at(ca, corner + 0.5, d.z - 0.72), 0.36)], rng))
        wood.append(t.timber(d.spot(side, d.ap - 0.25, -d.half - 0.2, -0.7), d.spot(side, d.ap - 0.25, d.half + 0.2, -0.7), 0.45, rng.randrange(999), 0.72, tint(mix(C["bark"], OLD, 0.4), rng, 0.1), edge=False))
        if struts:
            low = d.z - rng.uniform(8.5, 10.5)
            wood.append(grown([(at(ca, trunk(low)[1] - 0.4, low), 0.62), (at(ca, corner * 0.5, d.z - 5.6), 0.52), (at(ca, corner * 0.84, d.z - 1.0), 0.42)], rng, 5, 1))
        before = d.gaps(side - 360 / d.n)
        for x, y in d.gaps(side):
            shared = x < 0.1 - d.half and bool(before) and before[-1][1] > d.half - 0.1  # the corner post stands already
            w, s = railing(d.spot(side, d.ap - 0.15, x + 0.15), d.spot(side, d.ap - 0.15, y - 0.15), rng, ends=(not shared, True), mesh=rim_mesh)
            wood += w
            ropes += s
            if y - x > 2.4 and side not in d.huts:
                boxes.append(rail_box(d.spot(side, d.ap, x), d.spot(side, d.ap, y)))
    for z in (-9.4,):  # ropes that hold the struts round the stem; the tree can grow
        r = trunk(d.z + z)[1] + 0.35
        ropes += [strand([at(a * 40, r + 0.25, d.z + z + lift + 0.2 * math.sin(a * 1.3 + lift)) for a in range(10)], 0.3, tint(C["rope"], rng, 0.1)) for lift in (0, 0.55)]
    for side, way_in, way_out in d.landings:  # way_in/out: -1 stair at the clockwise end, 1 at the other, 0 none
        h = min(d.half, 6.6)
        x0, x1 = (-h, h) if way_in and way_out else (-h, d.half) if (way_in or way_out) < 0 else (-d.half, h)
        single = None if way_in and way_out else (way_in or way_out)
        for i in range(4):
            r0, r1 = (d.ap + 0.1 + DEPTH * j / 4 for j in (i, i + 1))
            a0, b0, a1, b1 = x0, x1, x0, x1
            if single:  # a triangle: the rail runs from the outer corner of the stair to the corner of the deck
                cut0, cut1 = ((j / 4) * (x1 - x0) * 0.94 for j in (i, i + 1))
                if single < 0:
                    b0, b1 = x1 - cut0, x1 - cut1
                else:
                    a0, a1 = x0 + cut0, x0 + cut1
            up = rng.uniform(-0.05, 0.03)
            wood.append(slat([d.spot(side, r0, a0, up), d.spot(side, r0, b0, up), d.spot(side, r1 - 0.08, b1, up), d.spot(side, r1 - 0.08, a1, up)][::-1], 0.32, tint(OLD, rng, 0.15)))
        ends = (d.spot(side, d.ap + DEPTH, x0), d.spot(side, d.ap + DEPTH, x1)) if not single else (d.spot(side, d.ap + DEPTH, x0), d.spot(side, d.ap, x1)) if single < 0 else (d.spot(side, d.ap, x0), d.spot(side, d.ap + DEPTH, x1))
        w, s = railing(ends[0], ends[1], rng)
        wood += w
        ropes += s
        boxes.append(rail_box(*ends))
        for x in (x0 * 0.7, x1 * 0.7):
            wood.append(grown([(d.spot(side, d.ap - 7, x * 0.9, -0.95), 0.36), (d.spot(side, d.ap + (DEPTH if not single or x * single > 0 else 2.2), x, -0.62), 0.32)], rng))
        if not d.square:
            boxes.append(collider(d.spot(side, d.ap + DEPTH / 2, (x0 + x1) / 2, -0.55), (DEPTH + 0.6, x1 - x0, 1.1), (0, side, 0), True))
    if d.square:  # octagon: one square that stands on its corner and one strip that carries both landings
        boxes.append(collider((0, 0, d.z - 0.55), (2 * d.ap, 2 * d.ap, 1.1), (0, d.turn + 45, 0), True))
        long = 2 * (d.ap + DEPTH)
        boxes.append(collider((0, 0, d.z - 0.55), (long, 2 * d.half, 1.1), (0, d.turn, 0), True))
    else:
        for i in range(d.n // 2):
            boxes.append(collider((0, 0, d.z - 0.55), (2 * d.ap, 2 * d.half, 1.1), (0, d.turn + i * 360 / d.n, 0), True))
    return wood, ropes, boxes


def landing_end(d, side, end):
    """Where a stair touches the landing: middle of its edge."""
    h = min(d.half, 6.6)
    return d.spot(side, d.ap + 3.35, end * h)


def husk(rng, size=1.0, holes=((5, 5), (13, 4)), lean=1.2, seed=0):
    """Dried seed husk of the giants, split open along its seam: the residents' house. Door to -Y, floor at z = 0."""
    cols, rows = 19, 12
    profile = [(-3.9, 0.35), (-3.2, 1.7), (-1.7, 3.7), (0.2, 4.9), (2.4, 5.45), (4.8, 5.35), (7.0, 5.0), (9.0, 4.4), (10.9, 3.5), (12.7, 2.4), (14.3, 1.25), (15.8, 0.25)]
    split = [0, 0, 5, 21, 25, 26, 27, 24, 17, 8, 0, 0]
    outer, inner, c_out, c_in = [], [], [], []
    for i, (z, r) in enumerate(profile):
        g = split[i]
        for j in range(cols):
            u = j / (cols - 1)
            a = math.radians(-90 + g + u * (360 - 2 * g))
            rib = 1 + (0.05 if j % 2 else -0.05) * min(r / 2, 1)
            edge = max(1 - min(u, 1 - u) * (cols - 1) / 1.5, 0) * min(g / 15, 1)
            rr = r * rib * (1 + 0.14 * edge) * (1 + 0.05 * noise.noise(V((math.cos(a), math.sin(a), z * 0.2 + seed))))
            sway = lean * max(z - 5, 0) ** 1.7 * 0.034
            p = V((math.cos(a) * rr * 1.02, math.sin(a) * rr * 0.95 - edge * 0.35 - sway, z))
            way = V((math.cos(a), math.sin(a), 0))
            outer.append(p * size)
            inner.append((p - way * 0.3) * size)
            tone = f.ramp(HUSK, 0.25 + (0.45 if j % 2 else 0.0) + 0.25 * noise.noise(V((a * 2, z * 0.35, seed))) + 0.3 * edge)
            c_out.append(mix(tone, C["moss"], min(max((z - 7.5) * 0.09 + 0.5 * noise.noise(V((a, z * 0.3, seed + 4))), 0), 0.55)))
            c_in.append(mix(CREAM, C["bark"], 0.25 + 0.03 * max(z, 0)))
    n = len(outer)
    gone = {(i, j) for i, j in holes}
    faces = []
    idx = lambda i, j: i * cols + j
    tri = lambda a, b, c_, d_: faces.append((a, b, c_, d_))
    for i in range(rows - 1):
        for j in range(cols - 1):
            if (j, i) in gone:
                continue
            tri(idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j))
            tri(n + idx(i, j), n + idx(i + 1, j), n + idx(i + 1, j + 1), n + idx(i, j + 1))
            for (a, b), nb in ((((i, j), (i, j + 1)), (j, i - 1)), (((i + 1, j + 1), (i + 1, j)), (j, i + 1)), (((i + 1, j), (i, j)), (j - 1, i)), (((i, j + 1), (i + 1, j + 1)), (j + 1, i))):
                if nb in gone or nb[0] < 0 or nb[0] > cols - 2:
                    tri(idx(*b), idx(*a), n + idx(*a), n + idx(*b))
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in outer + inner]
    for face in faces:
        bm.faces.new([vs[i] for i in face])
    ob = k._object("Husk", bm, HUSK[1])
    k._paint(ob, c_out + c_in)
    return mat(WOOD, ob)


def hut(d, angle, rng, trunk, seed=0, size=1.0, mirror=False):
    """Husk house that hangs on the outside of a deck. Returns parts, colliders, anchors."""
    out = d.ap + 4.9 * size
    base = at(angle, out, d.z)
    yaw = angle - 90
    parts = husk(rng, size, ((6, 4), (14, 5)) if not mirror else ((15, 4), (5, 5)), 1.3, seed)
    for i in range(6):  # floor
        x = (-3.75 + 1.5 * i) * size
        h = math.sqrt(max((4.75 * size) ** 2 - x * x, 1)) * 0.93
        parts += mat(WOOD, slat([(x - 0.7 * size, -h - 0.9, 0), (x - 0.7 * size, h, 0), (x + 0.7 * size, h, 0), (x + 0.7 * size, -h - 0.9, 0)][::1], 0.3, tint(OLD, rng, 0.14)))
    # bed of woven stuff, chest, lamp, things on a hook
    side = -1 if mirror else 1
    rows = [[((side * (1.5 + 0.62 * a)), -1.6 + 1.25 * b, 0.55 + 0.12 * math.sin(a * 2 + b)) for b in range(5)] for a in range(4)]
    parts += mat(FABRIC, o.cloth(rows, 0.3, C["teal"], lambda u, v: mix(mix(C["teal"], C["bark"], 0.3), C["canvas"], 0.75 if 0.6 < v < 0.8 else 0.1)))
    parts += mat(WOOD, box((side * -2.5, 1.9, 0.75), (1.9, 1.3, 1.5), C["bark"], (0, 0, 20 * side), bevel=0.06, edge=True))
    parts += lamp((0, 0.5, 8.6 * size), rng, 1.25, 1.2)
    # threshold and rope lashing at the tip
    parts += mat(WOOD, slat([(-3.1, -5.9 * size, 0.06), (-2.6, -4.2 * size, 0.06), (2.6, -4.2 * size, 0.06), (3.1, -5.9 * size, 0.06)][::-1], 0.3, tint(OLD, rng, 0.1)))
    put(parts, base, yaw=yaw)
    tip = base + turned((0, -2.3 * size, 15.3 * size), yaw)
    hook = at(angle, trunk(tip.z + 7)[1] - 0.3, tip.z + 7)
    parts += mat(FABRIC, [hang(tip, hook, 0.5, 0.14, C["rope"], 4, 4)])
    for s in (-1, 1):  # two bent arms carry it
        low = at(angle + s * 9, trunk(d.z - 11)[1] - 0.4, d.z - 12)
        end = base + turned((s * 2.6, 1.6, -1.2), yaw)
        parts += mat(WOOD, [grown([(low, 0.72), (low.lerp(end, 0.55) - UP * 1.8, 0.6), (end, 0.42)], rng, 6, 2), grown([(at(angle + s * 13, d.ap - 6, d.z - 1.0), 0.34), (base + turned((s * 3.4, 1.0, -0.62), yaw), 0.3)], rng)])
    w = 5.2 * size
    boxes = [collider(base - UP * 0.5, (9.4 * size, 9.6 * size, 1.0), (0, yaw, 0), True)]
    for s in (-1, 1):
        boxes.append(slope(base + turned((s * 7.0, -4.6 * size, 10), yaw), base + turned((s * 1.6, w, 10), yaw), 0.8, 10.4, walk=False))
    return parts, boxes, anchor(base + turned((0, -5.4 * size, 0), yaw), turned((0, -1, 0), yaw))


# ---------------------------------------------------------------- giants: wood


def fin(angle, far, high, bend, rng, depth=-9.0, thick=0.82):
    """Plank buttress: a thin wall that runs out from the stem in a slow S and dives into the ground."""
    n, rows = 10, []
    for i in range(n + 1):
        s = i / n
        r = 2.5 + (far - 2.5) * s
        h = high * (1 - s) ** 2.1 + 0.9 * (1 - s**6) * (1 if s < 1 else 0) - (3.2 * max(s - 0.86, 0) / 0.14)
        off = bend * (math.sin(s * 3.6 + 0.4) * s * 2.4)
        a = at(angle, r) + at(angle + 90, off)
        w = thick * (1 - 0.35 * s)
        side = at(angle + 90, 1)
        ring = []
        for x, z in ((-2.0 * w, depth), (-1.15 * w, min(0, h - 1)), (-0.6 * w, h * 0.35 if h > 2 else h - 0.6), (-0.42 * w, h - 0.45), (0, h), (0.42 * w, h - 0.45), (0.6 * w, h * 0.35 if h > 2 else h - 0.6), (1.15 * w, min(0, h - 1)), (2.0 * w, depth)):
            ring.append(a + side * x + UP * z)
        rows.append(ring)
    m = len(rows[0])
    verts = [p for row in rows for p in row]
    faces = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)]
    faces += [tuple(range(m))[::-1], tuple(range(n * m, (n + 1) * m))]
    return make(verts, faces, PALE)


def giant_bark(ob, pale, dark, seed, moss=0.45, moss_top=42.0):
    """Smooth grey stem, dark stranglers on it; moss on the weather side and on everything flat, earth at the foot."""
    mesh = ob.data
    around = [[] for _ in mesh.vertices]
    for e in mesh.edges:
        around[e.vertices[0]].append(e.vertices[1])
        around[e.vertices[1]].append(e.vertices[0])
    colors = []
    for i, v in enumerate(mesh.vertices):
        p = v.co
        bend = 0.0
        if around[i]:
            middle = sum((mesh.vertices[j].co for j in around[i]), V()) / len(around[i])
            edge = sum((mesh.vertices[j].co - p).length for j in around[i]) / len(around[i])
            bend = (p - middle).dot(v.normal) / max(edge, 1e-4)
        near_dark = min((tr.find_nearest(p, 4)[3] or 9) for tr in dark) if dark else 9
        near_pale = min((tr.find_nearest(p, 4)[3] or 9) for tr in pale)
        vine = min(max((near_pale - near_dark) * 4 + 0.4, 0), 1)
        ring = noise.noise(V((p.x * 0.06, p.y * 0.06, p.z * 0.42 + seed)))  # faint growth bands across the stem
        c = mix(mix(PALE, C["bark"], 0.45), PALE, min(max(0.55 + bend * 2.2 + 0.5 * ring, 0), 1))
        c = mix(c, mix(C["bark_dark"], VINE, min(max(0.6 + bend * 2.5, 0), 1)), vine)
        if not vine:
            c = mix(c, C["bark_dark"], max(0.5 - near_dark, 0) * 0.9)  # dirt along the stranglers
        c = mix(c, C["earth"], min(max(1 - (p.z + 1.0) / 3.2, 0), 1) * 0.7)
        north = 0.35 * (-p.y) / max(math.hypot(p.x, p.y), 1)
        wet = v.normal.z * 1.1 + north + (noise.noise(p * 0.12 + V((seed * 3.1, 0, 0))) + 0.6 * noise.noise(p * 0.45)) * 0.95 - (1 - moss) - max(p.z - moss_top, 0) * 0.02 + max(1 - p.z / 16, 0) * 0.16
        c = mix(c, mix(mix(C["moss"], C["bark"], 0.42), C["olive"], min(max(v.normal.z, 0), 1) * 0.4), min(max(wet * 3.2, 0), 0.8))
        colors.append(c)
    k._paint(ob, colors)
    return k.finish(ob, shade=0.55, shade_color=f.SHADE, light=0.05, ground=0.0, reach=5, mottled=0.05, smooth_angle=38, seed=seed)


def rosette(skin, p, up, reach, tones, count=7, lift=0.1):
    """Parasol of drooping leaves round a twig end: the leaf of the giants."""
    rng = skin.rng
    start = rng.uniform(0, TAU)
    up = V(up).normalized()
    u = up.orthogonal().normalized()
    w = up.cross(u)
    for i in range(count):
        a = start + (i + rng.uniform(-0.22, 0.22)) / count * TAU
        d = (u * math.cos(a) + w * math.sin(a) + up * (lift + rng.uniform(-0.1, 0.16))).normalized()
        long = reach * rng.uniform(0.78, 1.1)
        skin.leaf(p + d * 0.2, d, up, long, long * 0.42, tones[0], mix(tones[1], tones[2], rng.uniform(0.1, 0.9)), p - up * reach * 0.9, fold=0.3, droop=rng.uniform(0.16, 0.34), broad=True, soft=0.55)


def parasol(leaves, twigs, hub, reach, count, tones, rng, dome=0.2, size=4.5, lower=0.16):
    """One clump of the umbrella: branches radiate from the hub, rosettes stand on a shallow dome, a few hang below its rim."""
    hub = V(hub)
    arms = []
    n = 5 if reach < 8 else 6
    start = rng.uniform(0, TAU)
    for i in range(n):
        a = start + (i + rng.uniform(-0.2, 0.2)) / n * TAU
        end = hub + f.polar(a) * reach * 0.66 + UP * (dome * reach * 0.55)
        mid = hub + f.polar(a + 0.12) * reach * 0.34 + UP * (dome * reach * 0.2)
        twigs.stick([(hub - UP * 0.4, 0.4), (mid, 0.28), (end, 0.14)], C["bark"], 3)
        arms += [hub, mid, end]
    top = UP * (dome * reach)
    for i in range(count):
        under = i >= count * (1 - lower)
        s = math.sqrt((i + 0.5) / (count * (1 - lower))) if not under else rng.uniform(0.55, 0.95)
        a = i * 2.399963 + start
        wave = 1 + 0.13 * math.sin(3 * a + start * 5)
        p = hub + f.polar(a) * reach * s * wave * 0.9 + top * (1 - s * s) * 1.0 + UP * (rng.uniform(-0.45, 0.45) - (1.9 if under else 0))
        near = min(arms, key=lambda m: (m - p).length)
        lean = (UP * 1.6 + f.polar(a) * s * (0.5 if not under else 0.9)).normalized()
        if leaves.avoid and leaves.avoid(p):
            continue
        if (near - p).length > 2.6:
            twigs.stick([(near, 0.14), (p - lean * 0.1, 0.07)], C["bark"], 3)
        shade = 0.55 if under else 0.0
        tone = tuple(mix(mix(c, C["deep"], shade), C["olive"], (0.34 * (1 - s) + 0.06) if not under else 0) for c in tones)
        rosette(leaves, p, lean, size * rng.uniform(0.82, 1.12), tone, 7 if not under else 6)


def giant(spec, quick=False):
    """Stem, buttresses, stranglers, limbs, umbrella. spec: see TREES."""
    rng = random.Random(spec["seed"])
    top, girth = spec["top"], spec["girth"]
    table = [(-9, 6.6), (-3, 6.0), (2, 5.6), (9, 5.3), (30, 5.0), (55, 4.6), (80, 4.1), (top, 3.4), (top + 9, 2.0), (top + 15, 0.9)]
    sway = spec["sway"]

    def trunk(z):
        bow = sway * math.sin(min(max(z / top, 0), 1.15) * math.pi * 1.4)
        return V((bow, bow * 0.6, z)), t.lerp_table(table, z) * girth

    decks, ways = spec["decks"], spec["ways"]
    lines_out = [(at(b, d.ap, d.z), at(b, 62, d.z)) for d in decks for b in d.bridges]
    hut_spots = [at(h, d.ap + 5, d.z + 6) for d in decks for h in d.huts]

    def keep_out(p, more=0.0):
        r = math.hypot(p.x, p.y)
        for d in decks:
            if d.z - 1.5 < p.z < d.z + 10 + more and r < d.ap + 2 + more:
                return True
        for w in ways:
            if w.gap(p)[0] < 4.4 + more:
                return True
        for a, b in lines_out:
            if a.z - 5 < p.z < a.z + 9.5 and q.segment_gap(p, a, b)[0] < 4.8 + more:
                return True
        if any((V((p.x - h.x, p.y - h.y, (p.z - h.z) * 0.75))).length < 8 + more for h in hut_spots):
            return True
        return bool(spec.get("avoid") and spec["avoid"](p))

    stem = [(*trunk(z)[0], trunk(z)[1]) for z in (-9, -3, 2, 9, 20, 34, 50, 66, 80, top, top + 9, top + 15)]
    pale = [f.limb(stem, sides=20, steps=3, lobes=5, depth=0.075, twist=0.02, seed=spec["seed"])]
    for a, far, high, bend in spec["fins"]:
        pale.append(fin(a, far, high, bend, rng))
        if high > 9:  # a smaller fold beside the big one
            pale.append(fin(a + rng.choice((-1, 1)) * rng.uniform(13, 19), far * 0.55, high * 0.42, -bend, rng, thick=0.65))
    hubs = []
    for a, r, z, reach, z0 in spec["clumps"]:
        c0, w0 = trunk(z0)
        low = z0 > top - 6
        w = (1.75 if low else 1.35) * (0.8 + reach / 45) * girth
        b = a + rng.uniform(-7, 7)
        pts = [(*(c0 + at(b, 0.5) - UP * 3), w * 0.9), (*(c0 + at(b, w0 * 0.8)), w), (*(c0 + at(b, r * 0.36) + UP * ((z - z0) * (0.55 if low else 0.25))), w * 0.78),
               (*(c0 + at(a + rng.uniform(-4, 4), r * 0.7) + UP * ((z - z0) * (0.84 if low else 0.55))), w * 0.55), (*(at(a, r, z)), w * 0.3)]
        pale.append(f.limb(pts, sides=10, steps=4, lobes=3, depth=0.12, twist=0.15, seed=a))
        for s in (-1, 1):  # fork
            m = V(pts[3][:3])
            e = at(a + s * 400 / max(r, 12), r * rng.uniform(0.84, 1.0), z - rng.uniform(0.8, 1.6))
            if not keep_out(e):
                pale.append(f.limb([(*m, w * 0.42), (*(m.lerp(e, 0.5) - UP * 0.4), w * 0.32), (*e, w * 0.16)], sides=7, steps=3, lobes=2, depth=0.1, seed=a + s))
        hubs.append((at(a, r, z), reach))
    dark = []
    for a, z0, z1, turn, w in spec["vines"]:  # stranglers: they meet, cross and part again
        pts = []
        for s in range(10):
            u = s / 9
            z = z1 + (z0 - z1) * u
            c0, r0 = trunk(z)
            ang = a + turn * u + 13 * math.sin(u * 7.5 + a) * (1 - u * 0.4)
            r = r0 * (1.0 if z > 9 else 1 + (9 - z) * 0.045) + w * 0.75
            pts.append((*(c0 + at(ang, r)), w * 1.25 * (0.62 + 0.55 * u) * (0.35 if s == 0 else 1)))
        dark.append(f.limb(pts, sides=7, steps=4, lobes=2, depth=0.12, seed=a))
    for a, z, r0, r1, bow in spec["props"]:  # aerial roots that came down from a limb and hold it now
        dark.append(f.limb([(*at(a, r0, z + 1.6), 0.75), (*at(a + bow, r0 * 0.6 + r1 * 0.4, z * 0.6), 0.62), (*at(a + bow * 0.3, r1 - 0.6, z * 0.25), 0.72), (*at(a, r1 + 0.4, 3), 0.95), (*at(a - 2, r1 + 1.6, -4), 1.7)], sides=7, steps=4, lobes=3, depth=0.14, twist=0.25, seed=a))
        for s in (-1, 1):  # it splits before it reaches the ground
            dark.append(f.limb([(*at(a + bow * 0.3, r1 - 0.5, z * 0.27), 0.5), (*at(a + s * 4, r1 + 0.4, 5), 0.5), (*at(a + s * 7.5, r1 + 1.8 - s, -4), 0.8)], sides=6, steps=3, lobes=2, depth=0.1, seed=a + s))
    trees_pale, trees_dark = [k._tree_of(x) for x in pale], [k._tree_of(x) for x in dark]
    body = k.fuse(pale + dark, voxel=0.5 if quick else 0.3, triangles=spec["body"], smooth=1, name="Wood")
    drop_below(body, lambda x, y: 0, 8)
    giant_bark(body, trees_pale, trees_dark, spec["seed"])
    tree = k._tree_of(body)

    twigs = q.Leaves(spec["seed"] + 1)
    low_skin, high_skin = q.Leaves(spec["seed"] + 2, keep_out), q.Leaves(spec["seed"] + 3, keep_out)
    for i, (hub, reach) in enumerate(hubs):
        own = rng.uniform(-0.12, 0.3)
        tones = tuple(mix(c, C["olive"], own) if own > 0 else mix(c, C["deep"], -own * 2) for c in TONES)
        high = hub.z > top
        parasol(high_skin if high else low_skin, twigs, hub, reach, round(reach * reach * spec.get("dense", 0.186)), tones, rng, dome=0.24 if high else 0.16)
    hangers = (C["moss"], mix(C["moss"], C["dry"], 0.4), mix(C["dry"], C["moss"], 0.3))
    for a, r, z in spec["beards"]:
        for s in range(3):
            p = at(a + rng.uniform(-4, 4), r + rng.uniform(-3, 3), z - 12)
            hit = tree.ray_cast(p, UP, 20)[0]
            if hit is not None and not keep_out(hit, 1):
                f.beard(low_skin, hit, rng.uniform(4, 11), hangers, width=0.55, threads=2)
    for a, r, z, long in spec["lianas"]:  # bare ropes of the forest
        hit = tree.ray_cast(at(a, r, z - 14), UP, 24)[0]
        if hit is not None:
            sway_ = at(rng.uniform(0, 360), long * 0.05)
            pts = [hit + UP * 0.4, hit - UP * long * 0.35 + sway_, hit - UP * long * 0.7 - sway_, hit - UP * long + sway_ * 1.5]
            if not any(keep_out(p_) for p_ in pts):
                twigs.stick([(p_, 0.17 - 0.03 * i) for i, p_ in enumerate(pts)], VINE, 4)
                for p_ in pts[1:]:
                    for s in range(3):
                        low_skin.leaf(p_ + UP * s, f.polar(rng.uniform(0, TAU), -0.3), UP, 1.5, 0.75, TONES[0], TONES[2], p_, droop=0.3)
    for a, r, z in spec["ferns"]:
        hit, n, _, _ = tree.ray_cast(at(a, r, z), -UP, 30)
        if hit is not None and n.z > 0.3 and not keep_out(hit + UP * 2):
            for j in range(5):
                d = f.polar(j * 1.26 + a)
                f.frond(low_skin, hit - UP * 0.2, [(0, 0, 0), d * 1.2 + UP * 1.6, d * 2.6 + UP * 1.6, d * 3.6 + UP * 0.2], 1.0, 5, (C["moss"], C["grass"], C["olive"]), C["moss"], wide=0.55, hang=0.12, thick=0.08, first=0.3)
    parts = split_at(body, lambda p: p.z > spec.get("split", 42), ("wood_low", "wood_high"))
    parts["wood_high"] = k.keep([parts["wood_high"], twigs.object("Twigs")], name="High")
    parts["leaves_low"], parts["leaves_high"] = low_skin.object("Low"), high_skin.object("High")
    return parts, trunk, tree, rng, keep_out


# ---------------------------------------------------------------- what stands on the decks


def coil(p, r, rng, turns=3):
    return mat(FABRIC, [strand([V(p) + at(a * 60 + 20 * j, r * (1 - 0.06 * j), 0.14 + 0.2 * j) for a in range(7)], 0.14, tint(C["rope"], rng, 0.1)) for j in range(turns)])


def workbench(p, yaw, rng):
    """Split trunk as a bench: a half-made ladder in the vice, tools on a board, shavings."""
    wood = [slat([(-2.9, -1.05, 3.1), (2.7, -1.2, 3.1), (3.0, 1.0, 3.1), (-2.6, 1.15, 3.1)], 0.42, tint(OLD, rng, 0.1))]
    for x, y in ((-2.1, -0.7), (-2.0, 0.8), (2.1, -0.7), (2.2, 0.7)):
        wood.append(grown([(V((x * 1.12, y * 1.15, 0)), 0.24), (V((x, y, 2.75)), 0.18)], rng))
    wood += [box((0, 1.25, 4.5), (4.6, 0.16, 2.2), C["bark"], (-6, 0, 1), bevel=0, crook=0.06), box((-1.9, -0.95, 3.4), (0.8, 0.9, 0.6), C["bark"], bevel=0.05)]
    for s in (-0.5, 0.5):
        wood.append(rod((-3.6, -0.8 + s, 3.55), (2.4, -0.3 + s, 3.6), 0.1, tint(C["canvas"], rng, 0.1), 4))
    for i in range(5):
        wood.append(rod((-2.9 + i * 1.1, -1.35 + 0.09 * i, 3.6), (-2.9 + i * 1.1, -0.15 + 0.09 * i, 3.6), 0.08, OLD, 4))
    steel = []
    for x, h in ((-1.5, 1.2), (-0.7, 0.9), (0.2, 1.3), (1.1, 0.8)):
        wood.append(rod((x, 1.05, 5.2), (x, 1.0, 5.2 - h * 0.55), 0.09, C["bark_dark"], 4))
        steel.append(box((x, 1.0, 5.2 - h * 0.8), (0.34, 0.08, h * 0.55), C["steel"], bevel=0, taper=0.6))
    return put(mat(WOOD, wood) + mat(METAL, steel), p, yaw=yaw)


def hammock(a, b, rng, color, foot=None):
    """Woven net bed between two points, with a folded blanket."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    side = way.cross(UP).normalized()
    rows = []
    for i in range(7):
        u = i / 6
        p = a.lerp(b, 0.2 + 0.6 * u) - UP * (2.5 * 4 * (0.2 + 0.6 * u) * (0.8 - 0.6 * u))
        w = 1.35 * (0.35 + 0.65 * math.sin(math.pi * (0.12 + 0.76 * u)))
        rows.append([p + side * w * s + UP * (0.6 * abs(s) ** 2) for s in (-1, 0, 1)])
    parts = mat(FABRIC, o.cloth(rows, 0.14, color, lambda u, v: mix(color, C["canvas"], 0.65 if int(u * 6.01) % 3 == 1 else 0.1)))
    for end, row in ((a, rows[0]), (b, rows[-1])):
        parts += mat(FABRIC, [rod(end, row[j], 0.06, C["rope"], 3) for j in range(3)])
    if foot is not None:
        parts += mat(WOOD, grown([(V(foot) - UP * 0.9, 0.3), (V(foot) + UP * 3, 0.26), (b + UP * 0.5, 0.17)], rng))
    return parts


def watch_post(p, yaw, rng):
    """Researchers' gear: weatherproof case as a desk, spotting scope, folding mast with cups and aerial."""
    dark = mix(C["metal_dark"], C["olive"], 0.2)
    m = [box((0, 0, 1.3), (3.2, 1.5, 2.3), dark, bevel=0.14, edge=True), box((0, -0.02, 2.58), (3.35, 1.65, 0.3), mix(C["paint"], C["bark"], 0.25), bevel=0.06), box((0.6, -0.2, 2.95), (1.3, 0.9, 0.5), C["metal"], (12, 0, 0), bevel=0.05)]
    m += [box((x, -0.82, 1.6), (0.3, 0.14, 0.5), C["steel"], bevel=0) for x in (-1.1, 1.1)]
    m += mat(GLOW, box((0.6, -0.68, 3.02), (0.95, 0.06, 0.34), C["glow"], (12, 0, 0), bevel=0))
    s = [rod((-3.1, 0, 4.15), (-2.6, -1.7, 4.45), 0.3, C["metal"], 7, end=0.36), rod((-2.63, -1.62, 4.43), (-2.52, -1.98, 4.5), 0.42, C["metal_dark"], 7), rod((-3.1, 0, 4.15), (-3.2, 0.4, 4.07), 0.2, C["metal_dark"], 6)]
    s += [rod((-2.95, -0.5, 4.1), (-2.95 + math.cos(a) * 1.15, -0.5 + math.sin(a) * 1.15, 0), 0.09, C["metal_dark"], 4) for a in (0.5, 2.6, 4.7)]
    a = [rod((2.3, 0.3, 0), (2.3, 0.3, 8.6), 0.13, C["steel"], 5), rod((1.3, 0.3, 7.6), (3.3, 0.3, 7.6), 0.06, C["steel"], 3)]
    a += [put(lathe([(0.3, 0), (0.24, 0.24), (0.0, 0.34)], C["metal"], 5), (2.3 + d, 0.3, 7.45), pitch=90, yaw=90 * (d > 0))[0] for d in (-1.0, 1.0)]
    a += [rod((2.3 + y, 0.3, 5.9 + 0.1 * abs(y)), (2.3 + y, 1.3, 5.9), 0.05, C["metal_dark"], 3) for y in (-0.8, 0, 0.8)]
    metal = [x for x in m + s + a if "mat" not in x]
    return put(mat(METAL, metal) + [x for x in m if x not in metal], p, yaw=yaw)


def kitchen(p, yaw, rng):
    """Clay stove with a bent pipe, a low table with what the forest gave, stools cut from a branch."""
    clay = mix(C["rock_light"], C["earth"], 0.4)
    stove = lathe([(1.5, 0), (1.62, 0.9), (1.35, 1.9), (0.85, 2.5), (0.5, 2.75), (0.42, 2.4)], clay, 9, [C["bark_dark"], clay, mix(clay, C["bark_dark"], 0.2), clay, C["bark_dark"], C["soot"]])
    o.warp([stove], lambda v: V((v.x * (1.08 if v.x > 0 else 1), v.y * 0.92, v.z + 0.05 * v.x)))
    parts = mat(STONE, [stove, box((0, 0, -0.02), (4.2, 3.8, 0.3), mix(C["rock_dark"], C["rock"], 0.4), (0, 0, 8), bevel=0.06, crook=0.12)])
    parts += mat(METAL, [box((0, -1.42, 0.95), (1.0, 0.2, 0.9), C["soot"], (-6, 0, 0), bevel=0), pole([(0.2, 0.1, 2.5, 0.27), (0.25, 0.2, 5.2, 0.25), (0.9, 0.6, 6.4, 0.25), (1.0, 0.7, 8.2, 0.24)], C["rust"], 6), put(lathe([(0.75, 0), (0.1, 0.45)], C["rust"], 6), (1.0, 0.7, 8.5))[0]])
    parts += mat(GLOW, box((0, -1.5, 0.82), (0.55, 0.12, 0.36), mix(C["lamp"], C["paint"], 0.5), (-6, 0, 0), bevel=0))
    table = [slat([(3.0, -1.6, 2.1), (6.9, -1.3, 2.1), (7.2, 1.2, 2.1), (3.3, 1.5, 2.1)], 0.3, tint(OLD, rng, 0.1))] + [grown([(V((x, y, 0)), 0.22), (V((x * 0.97 + 0.15, y * 0.9, 1.9)), 0.17)], rng) for x, y in ((3.6, -1.1), (6.6, -0.9), (3.8, 1.1), (6.7, 0.9))]
    for x, y in ((4.2, -3.0), (6.6, -2.8), (5.4, 3.0)):
        table.append(put(lathe([(0.62, 0), (0.5, 0.6), (0.68, 1.35), (0.0, 1.32)], C["bark"], 7, [C["bark_dark"], C["bark"], OLD, OLD]), (x, y, 0))[0])
    parts += mat(WOOD, table)
    for i, (x, y, kind) in enumerate(((4.3, 0.2, "bulb"), (4.9, -0.4, "bulb"), (5.8, 0.3, "tuber"))):
        parts += mat(WOOD, q.fruit((x, y, 2.15), 0.75, kind, rng))
    parts += mat(WOOD, put(lathe([(0.5, 0), (0.75, 0.42), (0.66, 0.4), (0.0, 0.12)], C["bark"], 8, [C["bark_dark"], OLD, OLD, C["bark_dark"]]), (6.3, -0.5, 2.1)))
    return put(parts, p, yaw=yaw)


def rack(p, yaw, rng, goods="shelf"):
    """Drying rack: slices of shelf fungus and seed pods on withies."""
    wood = []
    for x in (-2.3, 2.3):
        wood += [grown([(V((x, -0.7, 0)), 0.2), (V((x * 0.97, 0.1, 5.9)), 0.13)], rng), grown([(V((x, 0.9, 0)), 0.2), (V((x * 0.97, 0.05, 5.5)), 0.13)], rng)]
    for z, y in ((5.3, 0.05), (3.6, -0.22), (2.0, -0.45)):
        wood.append(grown([(V((-2.7, y, z)), 0.11), (V((0, y, z - 0.15)), 0.1), (V((2.7, y, z + 0.05)), 0.1)], rng))
        for i in range(6):
            x = -2.0 + i * 0.8 + rng.uniform(-0.15, 0.15)
            s = rng.uniform(0.42, 0.66)
            pts = [(x + math.cos(a) * s * (0.8 if math.cos(a) < 0 else 1), y - 0.12, z - 0.62 + math.sin(a) * s) for a in (0.2, 1.3, 2.4, 3.4, 4.6, 5.6)]
            tone = tint(rng.choice((C["canvas"], mix(C["rust"], C["bark"], 0.35), CREAM)), rng, 0.1)
            wood.append(make(pts + [(a, b + 0.16, c) for a, b, c in pts], [tuple(range(6)), tuple(range(6, 12))[::-1]] + [(j, 6 + j, 6 + (j + 1) % 6, (j + 1) % 6) for j in range(6)], tone))
    return put(mat(WOOD, wood), p, yaw=yaw)


def leaf_awning(points, high, skin, rng, tones):
    """Roof of three to four big cured leaves on bent poles; `points`: feet."""
    wood = [grown([(V(p), 0.24), (V(p) + UP * high * 0.6, 0.2), (V(p) + UP * high, 0.14)], rng) for p in points]
    return mat(WOOD, wood)


def hoist(d, side, rng, drop):
    """Bent arm with a wooden sheave; the load hangs beside the deck, its rope goes down to the forest floor."""
    foot = d.spot(side, d.ap - 1.2, 3.0)
    tip = d.spot(side, d.ap + 5.0, 0.6, 8.4)
    out = (d.spot(side, 1, 0) - d.spot(side, 0, 0)).normalized()
    wood = [grown([(foot - UP * 0.9, 0.5), (foot + UP * 4.6, 0.46), (foot.lerp(tip, 0.45) + UP * 4.6, 0.38), (tip, 0.24)], rng, 6, 2), grown([(d.spot(side, d.ap - 6.5, 4.2), 0.3), (foot + UP * 5.6, 0.22)], rng)]
    wheel = lathe([(0.3, -0.16), (0.72, -0.16), (0.58, 0), (0.72, 0.16), (0.3, 0.16)], C["bark"], 9, [C["bark_dark"], OLD, C["bark_dark"], OLD, C["bark_dark"]])
    wood += put(wheel, tip - UP * 0.8, pitch=90, yaw=side)
    load = tip + out * 0.7 - UP * drop
    ropes = [rod(tip + out * 0.7 - UP * 0.9, load + UP * 3.2, 0.09, C["rope"], 3), pole([(*(tip - out * 0.7 - UP * 0.9), 0.08), (*(foot + UP * 2.2 + out * 0.5), 0.08), (*(foot + UP * 1.4), 0.1)], C["rope"], 3)]
    crate = [box(load + UP * 0.9, (2.4, 2.0, 1.6), tint(OLD, rng, 0.1), (0, 0, side + 14), bevel=0.05, edge=True)]
    ropes += [rod(load + UP * 3.3, load + turned((x, y, 1.7), side + 14), 0.06, C["rope"], 3) for x in (-1.1, 1.1) for y in (-0.9, 0.9)]
    return mat(WOOD, wood + crate) + mat(FABRIC, ropes), load


def rope_ladder(a, b, rng):
    """From the floor b up to a."""
    a, b = V(a), V(b)
    side = V((a.y, -a.x, 0)).normalized()
    n = round((a - b).length / 1.25)
    parts = mat(FABRIC, [rod(a + side * s, b + side * s, 0.1, C["rope"], 3) for s in (-0.95, 0.95)])
    return parts + mat(WOOD, [rod(b.lerp(a, (i + 0.4) / n) - side * 1.1, b.lerp(a, (i + 0.4) / n) + side * 1.1, 0.13, tint(OLD, rng, 0.1), 4) for i in range(n)])


# ---------------------------------------------------------------- Canopy Village

# What it is: three giants on the shelf above the ravine, each older than any path; the residents live in the split husks of their seeds and
# have bound decks round the stems with rope, never nailed, so that the trees can go on growing.
# Silhouette: a tall pale mast on thin plank roots, rings with a broken line of stairs between them, one or two husks like hung boats, and far
# above, clear of everything, an umbrella of flat separate parasols with sky in the seams.


def sweep(a0, a1, z0, z1, n, r, first, last):
    """Corners of a stair from `first` to `last` with n flights over the directions a0..a1."""
    pts = [first]
    for i in range(1, n):
        u = i / n
        pts.append(at(a0 + (a1 - a0) * u, r, z0 + (z1 - z0) * u))
    return Way(pts + [last])


def between(d0, s0, e0, d1, s1, e1, n, r):
    a, b = landing_end(d0, s0, e0), landing_end(d1, s1, e1)
    a0, a1 = (math.degrees(math.atan2(p.y, p.x)) % 360 for p in (a, b))
    if a1 < a0:
        a1 += 360
    return sweep(a0, a1, d0.z, d1.z, n, r, a, b)


AB, AC, BA, BC, CB, CA = 55.3, 126.9, 235.3, 183.2, 3.2, 306.9  # directions between the trees, Blender degrees
JUMP = (V((-20, 16, 0)), V((-6, 8, 30)))  # bounce pad BM-05 to deck A30


def tree_specs(name):
    if name == "canopy_tree_a":
        d30 = Deck(30, 8, 0, 16, (AB, AC, 270), ((0, -1, 0), (180, 0, 1)), (90,), square=True)
        d55 = Deck(55, 6, 352, 14.5, (AC,), ((352, -1, 1),))
        d80 = Deck(80, 6, 164, 14, (AB,), ((164, -1, 0),))
        end = landing_end(d30, 0, -1)
        ground = sweep(181, 341, -5, 30, 3, 22.3, at(181, 23.5, -5), end)
        ways = [ground, between(d30, 180, 1, d55, 352, -1, 3, 22.6), between(d55, 352, 1, d80, 164, -1, 3, 22.2)]
        return dict(seed=11, top=96, girth=1.0, sway=0.55, body=6000, decks=[d30, d55, d80], ways=ways,
                    fins=[(18, 23, 24, 1), (70, 21, 15, -1), (122, 25, 27, 1), (160, 17, 11, -1), (211, 16.5, 21, 1), (262, 19.5, 15, -1), (314, 21, 25, 1)],
                    vines=[(-20, -6, 88, 210, 0.62), (40, -6, 93, -170, 0.75), (95, -6, 70, 150, 0.55), (150, -6, 90, -230, 0.7), (200, -6, 62, 120, 0.6), (250, -6, 92, 190, 0.8), (300, -6, 52, -130, 0.55)],
                    clumps=[(40, 5, 114.5, 11.5, 100), (2, 29, 107, 11.6, 90), (56, 31, 110, 12.4, 94), (109, 28, 107.5, 11.2, 89), (160, 31, 110.5, 12.6, 95), (211, 28.5, 106.5, 11.4, 90), (261, 31, 109.5, 12.2, 94), (311, 29, 107.5, 11.6, 91),
                            (30, 44, 99, 8.4, 88), (186, 45, 100.5, 9, 90), (286, 44, 98, 8.6, 87), (19, 32, 48, 8.6, 39), (206, 34, 73, 10, 64), (292, 32, 76, 8.4, 66)],
                    props=[(20, 44, 22, 27, 5)], beards=[(18, 20, 44), (206, 16, 66), (206, 26, 70), (292, 20, 71), (32, 24, 95), (284, 26, 94), (158, 18, 104), (4, 18, 102)],
                    lianas=[(200, 21, 69, 30), (211, 27, 70, 21), (290, 24, 73, 26), (297, 19, 70, 17), (15, 27, 46, 22), (100, 17, 101, 12), (180, 30, 97, 34), (35, 30, 96, 30), (288, 30, 95, 18), (160, 26, 108, 38), (262, 27, 106, 26)], ferns=[(206, 9, 72), (19, 10, 50), (19, 17, 52)], avoid=lambda p: p.z < 62 and q.segment_gap(p, *JUMP)[0] < 5)
    if name == "canopy_tree_b":
        d30 = Deck(30, 6, 0, 15, (BA, BC), ((0, 0, 1),), (300,))
        d80 = Deck(80, 6, 0, 14, (BA,), ((300, -1, 0),), (120,))
        d80.openings = {60: (-4.5, 2.0)}
        return dict(seed=23, top=91, girth=0.97, sway=-0.7, body=6000, decks=[d30, d80], ways=[between(d30, 0, 1, d80, 300, -1, 6, 21.8)],
                    fins=[(5, 20, 14, -1), (48, 24, 27, 1), (98, 20, 16, -1), (140, 24, 22, -1), (192, 18, 12, 1), (238, 23, 25, 1), (290, 21, 17, -1), (332, 17, 12, 1)],
                    vines=[(-40, -6, 86, 160, 0.8), (20, -6, 60, -120, 0.6), (75, -6, 90, 240, 0.65), (130, -6, 74, -150, 0.7), (180, -6, 88, 170, 0.55), (225, -6, 50, -90, 0.6), (285, -6, 90, -200, 0.75)],
                    clumps=[(200, 7, 109, 11.6, 97), (18, 27, 101, 11.4, 86), (76, 30, 104, 12.2, 90), (134, 27, 101, 11, 85), (187, 33, 104.5, 12.6, 91), (242, 30, 101.5, 11.6, 87), (300, 27, 103.5, 11.6, 90),
                            (340, 41, 93, 8.8, 84), (214, 45, 93.5, 9, 85), (106, 42, 92, 8.4, 84), (334, 31, 50, 8.8, 41), (322, 34, 73, 9.8, 63), (204, 31, 49.5, 7.8, 40)],
                    props=[(333, 46.5, 21, 25, -5), (336, 48, 27, 31, 5)], beards=[(334, 20, 48), (322, 20, 69), (322, 27, 71), (204, 20, 47), (340, 24, 90), (186, 20, 99), (78, 18, 98)],
                    lianas=[(318, 25, 71, 24), (328, 20, 68, 19), (338, 27, 49, 24), (200, 26, 48, 26), (345, 30, 91, 30), (212, 33, 92, 34), (110, 30, 90, 28), (80, 25, 100, 30), (186, 28, 102, 22)], ferns=[(334, 10, 52), (204, 9, 50), (322, 12, 73)])
    d30 = Deck(30, 6, 0, 15, (CB,), ((60, 0, 1),), ())
    d30.openings = {300: (-1.6, 1.6)}
    d55 = Deck(55, 6, 0, 14.5, (CA,), ((240, -1, 0),), (120,))
    return dict(seed=37, top=77, girth=0.92, sway=0.8, body=6000, decks=[d30, d55], ways=[between(d30, 60, 1, d55, 240, -1, 3, 22.4)],
                fins=[(12, 21, 19, 1), (60, 18, 12, -1), (104, 23, 23, 1), (158, 20, 15, -1), (208, 23, 21, 1), (255, 18, 13, -1), (322, 24, 25, -1)],
                vines=[(0, -6, 72, 150, 0.7), (55, -6, 76, -190, 0.6), (115, -6, 60, 130, 0.7), (170, -6, 76, 180, 0.55), (230, -6, 52, -110, 0.65), (290, -6, 74, -160, 0.8)],
                clumps=[(310, 6, 97.5, 11, 84), (26, 27, 90, 11.2, 73), (83, 30, 93, 12, 77), (140, 27, 89.5, 11, 72), (194, 31, 92.5, 12.2, 76), (248, 27, 90, 11, 73), (332, 31, 92, 11.6, 75),
                        (55, 42, 82, 8.4, 71), (168, 42, 82.5, 8.6, 71), (290, 40, 84, 9, 72), (332, 31, 49, 8.6, 40), (30, 32, 68, 9, 59), (204, 31, 72, 8.4, 62)],
                props=[(331, 45.5, 20, 25, 5), (333, 47, 27, 30, -5)], beards=[(332, 19, 47), (30, 20, 65), (30, 26, 67), (204, 20, 69), (84, 18, 87), (338, 20, 87), (168, 25, 80)],
                lianas=[(28, 25, 67, 24), (38, 20, 65, 18), (336, 27, 48, 22), (200, 25, 71, 30), (55, 30, 80, 26), (166, 31, 81, 26), (194, 27, 90, 34), (296, 28, 82, 20)], ferns=[(332, 10, 52), (30, 9, 70)])


_gaps = Deck.gaps


def _with_openings(self, side):
    left = _gaps(self, side)
    for s, (a, b) in getattr(self, "openings", {}).items():
        if abs((s - side + 180) % 360 - 180) < 0.1:
            left = [(x, y) for x, y in [(-self.half, a), (b, self.half)] if y - x > 0.9]
    return left


Deck.gaps = _with_openings


def canopy_tree(name, quick=False):
    spec = tree_specs(name)
    pieces, trunk, tree, rng, keep_out = giant(spec, quick)
    decks, ways = spec["decks"], spec["ways"]
    wood, ropes, extra, boxes, points = [], [], [], [], {}
    for d in decks:
        w, r, b = build_deck(d, trunk, rng)
        wood += w
        ropes += r
        boxes += b
        key = f"deck_{round(d.z)}"
        points[key] = anchor(at(d.turn + 180 / d.n, 10.5, d.z))
        for b_ in d.bridges:
            side = d.side_of(b_)
            along = d.ap * math.tan(math.radians((b_ - side + 180) % 360 - 180))
            goal = {AB: "b", AC: "c", BA: "a", BC: "c", CB: "b", CA: "a", 270: "ravine"}[b_]
            points[f"bridge_{round(d.z)}_{goal}"] = anchor(d.spot(side, d.ap, along), at(b_, 1))
        for side, _, _ in d.landings:
            for s in (-1, 1):  # gate posts with a lamp
                p = d.spot(side, d.ap - 0.3, s * (d.half - 0.1))
                wood.append(grown([(p - UP * 0.9, 0.3), (p + UP * 3, 0.26), (p + UP * 5.6 + at(side, 0.5), 0.16)], rng))
            extra += lamp(d.spot(side, d.ap + 0.5, d.half - 0.1, 5.5), rng, 0.95, 0.4)
            points[f"lamp_{round(d.z)}_{round(side)}"] = anchor(d.spot(side, d.ap + 0.5, d.half - 0.1, 4.2))
    names = {"canopy_tree_a": ("stair_ground", "stair_30_55", "stair_55_80"), "canopy_tree_b": ("stair_30_80",), "canopy_tree_c": ("stair_30_55",)}[name]
    for w_, label in zip(ways, names):
        w, r, b = stair(w_, rng, first=(2 if name == "canopy_tree_a" and w_ is not ways[0] else 1))
        wood += w
        ropes += r
        boxes += b
        points[label + "_foot"], points[label + "_top"] = anchor(w_.p[0], w_.p[1] - w_.p[0]), anchor(w_.p[-1], w_.p[-1] - w_.p[-2])
        for c in w_.p[1:-1]:  # every bend rests on a spoke from the stem and hangs on a rope
            a = math.degrees(math.atan2(c.y, c.x))
            r0 = trunk(c.z)[1]
            out = math.hypot(c.x, c.y)
            if c.z < 12:  # low bends stand on legs
                for s in (out - 2.6, out + 2.6):
                    wood.append(grown([(at(a, s * 1.03, -7), 0.5), (at(a, s, c.z * 0.5), 0.42), (at(a, s, c.z - 0.5), 0.34)], rng))
                wood.append(grown([(at(a, out - 3.4, c.z - 0.95), 0.34), (at(a, out + 3.5, c.z - 0.95), 0.3)], rng))
                continue
            over = next((d for d in decks if 0 < d.z - c.z < 7), None)
            wood.append(grown([(at(a, r0 - 0.5, c.z - 1.5), 0.6), (at(a, out * 0.55, c.z - 1.2), 0.5), (at(a, out + 3.9, c.z - 0.95), 0.34)], rng, 6))
            hook = tree.ray_cast(at(a, 20, c.z + 15), -at(a, 1), 30)[0]
            if hook is not None and not over:
                for s in (out - 3.4, out + 3.4):
                    ropes.append(rod(at(a, s, c.z - 0.9), hook - at(a, 0.3), 0.1, tint(C["rope"], rng, 0.1), 3))
    for d in decks:
        for i, a in enumerate(d.huts):
            parts, b, door = hut(d, a, rng, trunk, seed=spec["seed"] + i, size=(1.0, 0.94)[i % 2], mirror=bool(i % 2) or name == "canopy_tree_c")
            extra += parts
            boxes += b
            points[f"hut_{round(d.z)}"] = door
    # --- furniture, each deck has its work
    if name == "canopy_tree_a":  # A: workshop, sleeping deck, watch deck
        d30, d55, d80 = decks
        extra += workbench(at(225, 12.6, 30), 225 + 90, rng) + coil(at(247, 13.6, 30), 0.95, rng) + coil(at(203, 9.0, 30), 0.8, rng, 2)
        for i in range(4):
            wood.append(slat([turned((11.4 + 0.75 * i, -3.6, 30.36 + 0.3 * (i % 2)), 315), turned((11.4 + 0.75 * i, 3.1 + 0.3 * i, 30.36 + 0.3 * (i % 2)), 315), turned((12.0 + 0.75 * i, 3.1 + 0.3 * i, 30.36 + 0.3 * (i % 2)), 315), turned((12.0 + 0.75 * i, -3.6, 30.36 + 0.3 * (i % 2)), 315)][::-1], 0.3, tint(mix(C["canvas"], C["bark"], 0.25), rng, 0.1)))
        for a, tone in ((232, mix(C["teal"], C["bark"], 0.25)), (292, mix(C["rust"], C["bark"], 0.2)), (52, mix(C["olive"], C["bark"], 0.2))):
            extra += hammock(at(a - 6, 4.7, 61.4), at(a, 13.9, 61), rng, tone, at(a, 13.9, 55))
        extra += mat(WOOD, put(q.basket(0.9, 1.3, rng), at(262, 12.4, 55)))
        extra += watch_post(at(284, 10.6, 80), 284 + 90, rng)
        wood.append(slat([turned(p, 224) for p in ((11.6, -3.4, 81.6), (11.6, 3.4, 81.6), (12.9, 3.5, 81.6), (12.9, -3.5, 81.6))][::1], 0.3, OLD))
        wood += [grown([(turned((12.2, y, 80), 224), 0.28), (turned((12.2, y, 81.4), 224), 0.24)], rng) for y in (-2.6, 2.6)]
        points |= {"launch_arrival": anchor(JUMP[1]), "launch_start": anchor(JUMP[0] + UP * 2.9), "workbench": anchor(at(225, 9.8, 30), at(225, 1)), "hammocks": anchor(at(262, 9.5, 55)), "watch": anchor(at(284, 8.4, 80), at(284, 1))}
    elif name == "canopy_tree_b":  # B: store of the village, hoist
        d30, d80 = decks
        for i, (a, r, s) in enumerate(((62, 12.2, 1.15), (75, 12.7, 0.9), (51, 12.9, 0.85))):
            extra += mat(WOOD, put(q.basket(s, s * 1.35, rng), at(a, r, 30)))
        extra += rack(at(120, 12.2, 30), 120 + 90, rng)
        parts, load = hoist(d80, 60, rng, 14)
        extra += parts + coil(at(44, 11.2, 80), 0.9, rng)
        extra += hammock(at(176, 4.3, 86.2), at(182, 13.3, 85.8), rng, mix(C["teal"], C["bark"], 0.3), at(182, 13.3, 80))
        wood += [box(at(a, r, 80 + z), (1.9, 1.5, 1.4), tint(OLD, rng, 0.12), (0, 0, a + 8), bevel=0.05, edge=True) for a, r, z in ((20, 11.8, 0.7), (11, 12.2, 0.7), (16, 12.0, 2.1))]
        points |= {"hoist_top": anchor(d80.spot(60, 14, -1.2), at(60, 1)), "hoist_load": anchor(load), "hoist_ground": anchor(V((load.x, load.y, 0))), "store": anchor(at(62, 9.4, 30)), "rack": anchor(at(120, 9.4, 30), at(120, 1))}
    else:  # C: kitchen, drying deck
        d30, d55 = decks
        extra += kitchen(at(171, 11.4, 30), 171 + 110, rng)
        extra += rope_ladder(d30.spot(300, d30.ap + 0.35, 0, 3.0), d30.spot(300, d30.ap + 1.3, 0.4, -31), rng)
        wood += [grown([(d30.spot(300, d30.ap - 0.2, s, -0.9), 0.3), (d30.spot(300, d30.ap + 0.2, s, 5.2), 0.2)], rng) for s in (-1.5, 1.5)]
        extra += rack(at(0, 12.0, 55), 90, rng) + hammock(at(62, 4.4, 61.2), at(58, 13.9, 60.8), rng, mix(C["rust"], C["bark"], 0.25), at(58, 13.9, 55))
        extra += mat(WOOD, put(q.basket(1.0, 1.35, rng), at(38, 12.4, 55)))
        points |= {"ladder_foot": anchor(d30.spot(300, d30.ap + 1.3, 0.4, -30), -at(300, 1)), "ladder_top": anchor(d30.spot(300, d30.ap - 1.5, 0), -at(300, 1)), "kitchen": anchor(at(171, 8.4, 30)), "rack": anchor(at(0, 9.4, 55), at(0, 1))}
    # lamps below the limbs
    for i, (a, r, z) in enumerate({"canopy_tree_a": ((19, 15, 38), (206, 18, 58), (292, 17, 62)), "canopy_tree_b": ((334, 16, 38), (322, 18, 58)), "canopy_tree_c": ((332, 15, 37), (30, 17, 56))}[name]):
        hit = tree.ray_cast(at(a, r, z), UP, 24)[0]
        if hit is not None:
            extra += lamp(hit + UP * 0.3, rng, 1.5, 4.5)
            points[f"lamp_limb_{i + 1}"] = anchor(hit - UP * 5.6)
    boxes.append(collider((0, 0, spec["top"] / 2 - 2), (8.6, 8.6, spec["top"] + 6), (0, 20, 0)))
    boxes.append(collider((0, 0, 4), (13.5, 13.5, 15), (0, 20, 0)))
    for a, far, high, _ in sorted(spec["fins"], key=lambda x: -x[2])[: max(min(60 - len(boxes), len(spec["fins"])), 0)]:
        boxes.append(slope(at(a, 6, high * 0.55), at(a, far * 0.92, 1.0), 1.9, high * 0.55 + 2, walk=False))
    points["foot"] = anchor((0, 0, 0))
    ANCHORS[name] = {"anchors": points, "colliders": boxes, "note": {
        "canopy_tree_a": "Origin = foot of the stem at y 15 of the plan, x -40, z -168, yaw 0. Wood and roots reach 8 below the origin, the ground stair 5: sink the ground, never lift the tree. bridge_30_ravine carries CanopyCrossing. BM-05 flies in between bridge_30_c and the landing at 180.",
        "canopy_tree_b": "Origin at x -76, y 15, z -116, yaw 0. Reached over the bridges; the hoist carries goods only.",
        "canopy_tree_c": "Origin at x -4, y 15, z -120, yaw 0. Rope ladder: TrussPart 2 x 32 x 2 from ladder_foot to ladder_top."}[name]}
    if "--check" in sys.argv:
        check(name, spec, tree, decks, ways)
    built = o.done(mat(WOOD, wood) + mat(FABRIC, ropes) + flat(extra), reach=3.5, ground=0.0, shade=0.55, smooth=40)
    pieces.update({{"wood": "timber"}.get(m, m): ob for m, ob in built.items()})
    return pieces


def check(name, spec, tree, decks, ways):
    """Headroom over stairs, decks and bridges; steepness."""
    for i, w in enumerate(ways):
        for a, b in zip(w.p, w.p[1:]):
            print("FLIGHT", i, "degrees", round(math.degrees(math.atan2(b.z - a.z, math.hypot(b.x - a.x, b.y - a.y)))), "from", round(a.z, 1))
        d_ = 0
        while d_ < w.long:
            p, h = w.on(d_), math.radians(w.heading(d_))
            for s in (-2.6, 0, 2.6):
                p_ = p + V((math.sin(h), -math.cos(h), 0)) * s
                hit = tree.ray_cast(p_ + UP * 0.5, UP, 7)
                if hit[0] is not None:
                    print("BLOCKED stair", i, [round(x, 1) for x in p_], "above", round(hit[3], 1))
                for d in decks:
                    a = math.degrees(math.atan2(p_.y, p_.x))
                    side = d.side_of(a)
                    if p_.z + 1 < d.z < p_.z + 7.5 and math.hypot(p_.x, p_.y) * math.cos(math.radians(a - side)) < d.ap:
                        print("BLOCKED by deck", d.z, "stair", i, [round(x, 1) for x in p_])
                    for b in d.bridges:
                        gap, _ = q.segment_gap(p_, at(b, d.ap), at(b, 60))
                        if gap < 3.5 and -4 < d.z - p_.z < 7.5:
                            print("BLOCKED by bridge", d.z, round(b), "stair", i, [round(x, 1) for x in p_])
            d_ += 1.5
        for j, other in enumerate(ways):
            for u in range(40):
                p = w.on(w.long * u / 39)
                for v in range(60):
                    r = other.on(other.long * v / 59)
                    if (i != j) and math.hypot(p.x - r.x, p.y - r.y) < 5.5 and 1.2 < r.z - p.z < 7.5 and u % 5 == 0 and v % 3 == 0:
                        print("STAIRS close", i, j, [round(x, 1) for x in p], round(r.z, 1))
    for d in decks:
        for a in range(0, 360, 10):
            for r in (7.5, 11, d.ap - 1.5):
                hit = tree.ray_cast(at(a, r, d.z + 0.5), UP, 7)
                if hit[0] is not None:
                    print("BLOCKED deck", d.z, a, r, round(hit[3], 1))
        for b in d.bridges:
            for r in range(16, 50, 3):
                for s in (-2.5, 2.5):
                    hit = tree.ray_cast(at(b, r, d.z - 1.5) + at(b + 90, s), UP, 9)
                    if hit[0] is not None:
                        print("BLOCKED bridge", d.z, round(b), r, round(hit[3], 1))


def canopy_far(name):
    """At most 700 triangles: mast, fins, rings, stairs as ribbons, husks, one bent plate per parasol."""
    spec = tree_specs(name)
    rng = random.Random(spec["seed"])
    top, g = spec["top"], spec["girth"]
    parts = [f.limb([(0, 0, z, r * g) for z, r in ((-7, 8.4), (4, 6.4), (16, 5.6), (50, 4.9), (top, 3.5), (top + 12, 1.0))], sides=7, steps=1, lobes=3, depth=0.06)]
    recolor(parts, lambda p, c: mix(PALE, C["moss"], 0.35 if p.z < 10 else 0.05))
    for a, far, high, _ in spec["fins"]:
        parts.append(make([at(a - 11, 4.5, -7), at(a + 11, 4.5, -7), at(a, 4.3, high), at(a, far * 0.55, high * 0.35), at(a, far, -5)], [(0, 3, 2), (1, 2, 3), (0, 4, 3), (1, 3, 4)], mix(PALE, C["moss"], 0.35), face_out=at(a, 1)))
    for a, r, z, reach, z0 in spec["clumps"]:
        parts.append(f.limb([(*at(a, 2, z0), 1.7), (*at(a, r * 0.45, z0 + (z - z0) * 0.6), 1.2), (*at(a, r, z), 0.5)], sides=3, steps=1, lobes=1, depth=0))
        p, n = at(a, r, z), 8 if reach > 8 else 7
        rim = [p + at(j / n * 360 + a, reach * rng.uniform(0.82, 1.12), -rng.uniform(1.4, 2.6)) for j in range(n)]
        tone = mix(TONES[1], TONES[2], min(max((z - 40) / 70, 0), 1))
        parts.append(make([p + UP * (0.24 * reach + 1), p + UP * 0.1, *rim], [(0, 2 + j, 2 + (j + 1) % n) for j in range(n)] + [(1, 2 + (j + 1) % n, 2 + j) for j in range(n)], tone))
    for d in spec["decks"]:
        parts.append(put(lathe([(4, -6.5), (d.ap * 1.02, -0.9), (d.ap * 1.04, 0), (4, 0)], OLD, d.n, [C["bark_dark"], C["bark"], OLD, OLD], start=0.5), (0, 0, d.z), yaw=d.turn)[0])
        for h in d.huts:
            b = at(h, d.ap + 4.9, d.z)
            parts.append(put(lathe([(0.3, -3.8), (4.2, -1.2), (5.5, 2.5), (4.6, 7.5), (2.3, 11.5), (0.2, 15.4)], HUSK[1], 6, [HUSK[0], HUSK[1], HUSK[2], HUSK[1], HUSK[1], HUSK[0]]), b)[0])
    for w in spec["ways"]:
        for a, b in zip(w.p, w.p[1:]):
            parts.append(k.along(box((0, 0, 0), (1.0, 5.6, (b - a).length), OLD, bevel=0), a, b) if hasattr(k, "along") else o.beam(a, b, 0.9, OLD, 5.6, bevel=0))
    return {"far": far_mesh(parts, 5)}


# ---------------------------------------------------------------- table and pictures

WOODEN = ["wood_low", "wood_high", "leaves_low", "leaves_high", "timber", "fabric", "glow"]
BUILD = {
    "canopy_tree_a": (lambda quick=False: canopy_tree("canopy_tree_a", quick), WOODEN + ["metal"]),
    "canopy_tree_b": (lambda quick=False: canopy_tree("canopy_tree_b", quick), WOODEN),
    "canopy_tree_c": (lambda quick=False: canopy_tree("canopy_tree_c", quick), WOODEN + ["metal", "stone"]),
    "canopy_tree_a_far": (lambda: canopy_far("canopy_tree_a"), ["far"]),
    "canopy_tree_b_far": (lambda: canopy_far("canopy_tree_b"), ["far"]),
    "canopy_tree_c_far": (lambda: canopy_far("canopy_tree_c"), ["far"]),
}
_tree_views = {
    "front": ((30, -92, 5), (0, 0, 52), 22), "far": ((90, -235, 5), (0, 0, 56), 42), "black": ((90, -235, 5), (0, 0, 56), 42), "foot": ((26, -36, 5), (0, 0, 13), 22), "back": ((-60, 78, 5), (0, 0, 52), 22)}
VIEWS = {
    "canopy_tree_a": {**_tree_views, "deck30": ((9.5, -11, 35.2), (-9, 2, 33), 15), "hut": ((-15, -3, 42), (1, 20, 35), 20), "deck55": ((12, 4, 60.2), (-9, -6, 58), 15), "deck80": ((-12, 3, 85), (6, -8, 82.5), 15), "above": ((70, -60, 130), (0, 0, 66), 30), "up": ((14, -24, 4), (0, 0, 60), 15), "side": ((62, -40, 62), (0, 0, 52), 24)},
    "canopy_tree_b": {**_tree_views, "deck30": ((-9.5, 9, 35.2), (9, -9, 33), 15), "deck80": ((-12, -2, 85), (6, 10, 83), 15), "side": ((62, 40, 62), (0, 0, 55), 24)},
    "canopy_tree_c": {**_tree_views, "deck30": ((4, -11, 35.2), (-11, 3, 32.5), 15), "deck55": ((6, -11, 60), (4, 8, 58), 15), "side": ((62, -40, 50), (0, 0, 45), 24)},
}
FIGURES = {
    "canopy_tree_a": [(14, -24, 0), (8, -12.6, 30), (-3, 12.5, 30), (-9, -6, 80), (1, 17, 30)], "canopy_tree_b": [(14, -24, 0), (6, -11, 30), (-6, 9, 80)], "canopy_tree_c": [(14, -24, 0), (-7, -6, 30), (9, 8, 55)],
}
SIZE = {n: (900, 1000) for n in ("canopy_tree_a", "canopy_tree_b", "canopy_tree_c")}
GROUND = {}


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    file = Path(__file__).parents[2] / "world" / "anchors" / "forest.json"
    only = next((a[7:].split(",") for a in arguments if a.startswith("--view=")), None)
    q.VIEWS, q.FIGURES, q.SIZE, q.GROUND = VIEWS, FIGURES, SIZE, GROUND  # its camera and light, our subjects
    for name in [a for a in arguments[1:] if a[0] != "-"] or BUILD:
        k.reset()
        function, kinds = BUILD[name]
        quick = "--quick" in arguments
        pieces = function(True) if quick and "quick" in function.__code__.co_varnames else function()
        if "timber" in kinds and "wood" in pieces:
            pieces["timber"] = pieces.pop("wood")
        if set(pieces) != set(kinds):
            print("ERROR pieces of", name, sorted(pieces))
        counts = {}
        for m, ob in pieces.items():
            ob.name = f"{name}_{m}" if m != "far" else name
            k.export(ob, folder / f"{ob.name}.json", {"material": ROBLOX[m.split("_")[0]]})
            counts[m] = len(ob.data.loop_triangles)
        points = [v.co for ob in pieces.values() for v in ob.data.vertices]
        low, high = ([fn(p[i] for p in points) for i in range(3)] for fn in (min, max))
        print("TOTAL", name, sum(counts.values()), counts, "low", [round(v, 1) for v in low], "high", [round(v, 1) for v in high])
        if name in ANCHORS and not quick:
            entry = {"size": [round(high[0] - low[0], 1), round(high[2] - low[2], 1), round(high[1] - low[1], 1)], "triangles": counts, "materials": {m: ROBLOX[m.split("_")[0]] for m in counts}, **ANCHORS[name]}
            print("COLLIDERS", name, len(entry["colliders"]))
            known = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
            known[name] = entry
            file.write_text(json.dumps(known, indent=1, ensure_ascii=False).replace("\n    ", " ").replace("\n   ]", "]") + "\n", encoding="utf-8")
        elif name in ANCHORS:
            print("COLLIDERS", name, len(ANCHORS[name]["colliders"]))
        if "--dry" not in arguments:
            q.shoot(name, pieces, folder, clay=not quick, only=only)


if __name__ == "__main__":
    main()
