"""blender -b --factory-startup --python tools/model/cave_frames.py -- OUT_DIR [glow spore root mole blue falls] [--dry]

Rock frames for every opening of the caves (docs/STIL.md, "Höhleneingänge"). The lining of a cave is one skin, drawn from inside only. Where it ends in a
tunnel its rim stands free in the corridor and one looks past it. A frame is a body: it takes the real rim of the uploaded skin and the real terrain out of the
last `placement.py export`, swallows the rim and fills everything between it and the terrain, three studs deep into the rock all round. It widens towards the
tunnel like a broken portal, so nothing gets narrower. Same strata, colours and material as the wall it continues. One mesh per cave, same origin and yaw as the cave.
Needs OUT_DIR/../caves/<Name>.json like tools/model/caves.py. Writes OUT_DIR/cave_<name>_frames_stone.json and world/anchors/caves_frames.json."""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

for old in ("", ".multiarray", ".numeric"):  # shapes.pkl was written by a newer numpy than the one in Blender
    sys.modules.setdefault("numpy._core" + old, sys.modules["numpy.core" + old])

import caves as cv
import check_caves as cc
import geology as geo
import kit as k
import placement as pl

EYE, TURNS = 4.5, 72  # height of the axis over the floor, directions round it
DEEP = 3.2  # studs the body goes into the terrain; faces further in than SEEN are left out
SEEN = 2.5
# middle of the mouth (x, floor, z) and a point further out in the tunnel
OPENINGS = {
    "glow": {"south": ((-63.5, 2.5, -227), (-60, -1, -205)), "east": ((-50, 3, -246), (-30, 2, -235))},
    "spore": {"east": ((-200, 16, 5), (-186, 16, 24)), "west": ((-245, 19, -6.5), (-262, 25.5, 4))},
    "root": {"east": ((36, -26, -62.5), (62, -26, -57)), "west": ((-5, -26, -66), (-30, -25, -66))},
    "mole": {"east": ((46, -6.5, 217), (66, -5.3, 215)), "river": ((22.5, -9, 202), (17.5, -16, 182))},
    "blue": {"west": ((233, -48.5, -36), (219, -48, -49)), "south": ((253, -48, -6), (260, -39.5, 16))},
}
SHAFTS = {"glow": {"shaft": (-70, 27.5, -256)}}  # the axis points up, middle of the hole in the skin
# Stones that are open below or above and hang over a mouth or a shaft: every open end that is in the air gets a lid. (mesh, place, how far round it)
LIDS = {"blue": [("lighthouse_rock", (259, -25, 16), 14)],
        "falls": [("grotto_hang_a_sinter", (215.2, -2.3, -199.3), 20), ("grotto_hang_a_sinter", (195.5, -6.4, -212.9), 20), ("grotto_column_sinter", (217, -15.6, -214), 20),
                  ("grotto_hang_b_sinter", (212.3, -2.9, -210.9), 20), ("grotto_hang_b_sinter", (193.8, -2.4, -199.1), 20), ("grotto_hang_b_sinter", (200.6, -4.3, -190.7), 20)]}
# Blocks in the niches left and right behind the flowstone: (x, y, z), size
BLOCKS = {"falls": [((208.9, -20.5, -224.9), (4.2, 9.5, 5.5)), ((208.6, -12.2, -224.6), (3.8, 9.5, 5.0)), ((207.9, -5.6, -223.6), (3.6, 6.5, 5.0)),
                    ((200.4, -20.5, -224.9), (4.2, 9.5, 5.5)), ((200.8, -12.2, -224.6), (3.8, 9.5, 5.0)), ((201.5, -5.6, -223.6), (3.6, 6.5, 5.0))]}
PLUGS = Path(__file__).with_name("cave_plugs.json")  # cracks found by tools/check_caves.py --leaks: a stone as big as a fist in each
TRIANGLES = 2450  # each opening


class Hall:
    """Stand-in for caves.Cave where there is no lining: only what the strata and the colours ask for."""

    def __init__(self, name):
        self.name, self.seed, self.dip, self.half = name, 5, (2.0, -2.5), np.array([24.0, 22.0, 24.0], np.float32)


class Place:
    """The cave as it stands on the map, in the axes of the model (Blender: X - x, z - Z, y - floor)."""

    def __init__(self, name):
        self.name, self.at = name, np.array(cc.PIVOT[name], float)
        parts, (v, f), way, shaft = cc.shown(name)
        self.parts = [(n, self.model(p), t) for n, p, t in parts if "_frames" not in n]
        self.ground = pl.Ground()
        self.land = BVHTree.FromPolygons(self.model(v).tolist(), f.tolist())
        skins = [(p, t) for n, p, t in self.parts if n == f"cave_{name}_stone"]
        if skins:
            self.skin_v, self.skin_f = skins[0]
            self.skin = BVHTree.FromPolygons(self.skin_v.tolist(), self.skin_f.tolist())
            self.edges = self.borders(self.skin_v, self.skin_f)

    def mesh(self, name, near):
        """The placed mesh of this name that is closest to a point of the map."""
        q = self.model(near)
        return min(((p, t) for n, p, t in self.parts if n == name), key=lambda m: np.linalg.norm((m[0].min(0) + m[0].max(0)) / 2 - q))

    def model(self, p):
        p = np.asarray(p, float)
        return np.stack([self.at[0] - p[..., 0], p[..., 2] - self.at[2], p[..., 1] - self.at[1]], -1)

    def map(self, p):
        p = np.asarray(p, float)
        return np.stack([self.at[0] - p[..., 0], p[..., 2] + self.at[1], p[..., 1] + self.at[2]], -1)

    @staticmethod
    def borders(v, f):
        """Open edges of a mesh, as pairs of points."""
        u, number = np.unique(np.round(v, 2), axis=0, return_inverse=True)
        f, count = number.ravel()[f], Counter()
        for a, b in ((0, 1), (1, 2), (2, 0)):
            count.update(tuple(sorted(e)) for e in zip(f[:, a].tolist(), f[:, b].tolist()))
        return np.array([(u[a], u[b]) for (a, b), n in count.items() if n == 1 and a != b])

    def air(self, p):
        """Studs to the terrain, below 0 inside it. Exact up to 5, that is all the field needs."""
        flat = p.reshape(-1, 3)
        rock = self.ground._take(self.ground.solid, self.map(flat)) > self.ground.ISO
        out = np.empty(len(flat), np.float32)
        for i, q in enumerate(flat.tolist()):
            near = self.land.find_nearest(q, 5.0)[3]
            out[i] = 5.0 if near is None else near
        return np.where(rock, -out, out).reshape(p.shape[:-1])


class Mouth:
    """One opening: u runs out into the tunnel, w to its side, the axis stands EYE over the floor."""

    def __init__(self, place, name, middle, beyond=None):
        self.name, self.place, self.up = name, place, beyond is None
        if self.up:
            self.middle = place.model(middle)
            self.rim()
            return
        a, b = place.model(middle), place.model(beyond)
        way = np.array([b[0] - a[0], b[1] - a[1], 0.0])
        self.out = way / np.linalg.norm(way)
        self.side = np.array([-self.out[1], self.out[0], 0.0])
        self.middle = a + [0, 0, EYE]
        self.rim()

    def split(self, p):
        q = p - self.middle
        if self.up:
            r, turn = np.hypot(q[..., 0], q[..., 1]), np.arctan2(q[..., 1], q[..., 0])
            return q[..., 2], r, turn, turn * 8, q[..., 2]
        u, w, z = q @ self.out, q @ self.side, q[..., 2]
        # an arch above the axis, straight walls below it: `turn` runs up one wall, over the roof and down the other
        low = np.minimum(z, 0)
        turn = np.where(z >= 0, np.arctan2(z, w), np.where(w >= 0, low * 0.11, math.pi - low * 0.11))
        return u, np.hypot(w, np.maximum(z, 0)), np.where(turn > math.pi, turn - 2 * math.pi, turn), w, z

    def rim(self):
        """Where the skin ends in this tunnel, per direction round the axis."""
        e = self.place.edges
        u, r, turn, w, z = self.split(e.mean(1))
        ok = (np.abs(u) < 5) & (r < 12) if self.up else (np.abs(u) < 13) & (np.abs(w) < 13) & (z > -EYE - 3.5) & (z < 16)
        # the chain that runs round the axis, not the open collars of the dripstones
        e = e[ok]
        label = {}
        def root(a):
            while label.setdefault(a, a) != a:
                a = label[a]
            return a
        keys = [[tuple(np.round(q, 2)) for q in pair] for pair in e]
        for a, b in keys:
            label[root(a)] = root(b)
        groups = {}
        for i, (a, _) in enumerate(keys):
            groups.setdefault(root(a), []).append(i)
        def reach(ids):
            t = self.split(e[ids].mean(1))[2]
            return len(np.unique(((t + math.pi) / (2 * math.pi) * 36).astype(int)))
        ranked = sorted(groups.values(), key=reach, reverse=True)
        self.rims = np.concatenate([e[ids] for ids in ranked if reach(ids) >= 6])
        steps = np.linspace(0, 1, 6)
        self.line = (self.rims[:, None, 0] * (1 - steps[None, :, None]) + self.rims[:, None, 1] * steps[None, :, None]).reshape(-1, 3)
        u, r, turn, w, z = self.split(self.line)
        index = ((turn + math.pi) / (2 * math.pi) * TURNS).astype(int) % TURNS
        self.ru, self.rr = np.full(TURNS, np.nan), np.full(TURNS, np.nan)
        for i in range(TURNS):
            mine = index == i
            if mine.sum() > 2:
                mine &= u > np.percentile(u[mine], 95) - 2  # not the foot of the skin that runs on round the hall
                self.ru[i], self.rr[i] = np.percentile(u[mine], 60), np.median(r[mine])
        known = ~np.isnan(self.ru)
        at = np.arange(TURNS)
        gap = np.abs((at[:, None] - at[known][None] + TURNS // 2) % TURNS - TURNS // 2)
        for row in (self.ru, self.rr):
            row[~known] = row[known][gap[~known].argmin(1)]
            row[:] = (np.roll(row, 1) + 2 * row + np.roll(row, -1)) / 4
        t = (at + 0.5) / TURNS * 2 * math.pi - math.pi  # height over the axis and side of every direction
        self.sideways = np.where(np.abs(t) <= math.pi / 2, 1, -1)
        self.height = np.where((t >= 0), np.sin(t) * self.rr, np.where(t > -math.pi / 2, t, -math.pi - t) / 0.11)
        close = np.abs(u - self.at_turn(self.ru, turn)) < 3
        self.line, u, r = self.line[close], u[close], r[close]
        print("RIM", self.place.name, self.name, "parts", [(len(ids), reach(ids)) for ids in ranked[:5]], "directions", known.sum(), "u %.1f..%.1f" % (u.min(), u.max()), "r %.1f..%.1f" % (self.rr[known].min(), self.rr[known].max()))
        land = np.array([self.place.land.find_nearest(q.tolist())[3] for q in self.line])
        rock = self.place.ground._take(self.place.ground.solid, self.place.map(self.line)) > pl.Ground.ISO
        open_ = np.where(rock, 0, land)[(self.line[:, 2] > 0.5)]
        print("   rim to terrain, studs: middle %.1f, widest %.1f, free over 1 stud: %d %%" % (np.median(open_), open_.max(), (open_ > 1).mean() * 100))

    def at_turn(self, row, turn):
        x = (turn + math.pi) / (2 * math.pi) * TURNS - 0.5
        return np.interp(x, np.arange(TURNS), row, period=TURNS).astype(np.float32)


def body(c, place, mouth, strata):
    """Distance field of a frame on a block of clay round the mouth."""
    corners = mouth.line
    low, high = corners.min(0) - [9, 9, 2], corners.max(0) + [9, 9, 7]
    low[2] -= 8 if not mouth.up else 0
    clay = geo.Clay(low, high, 0.5)
    p = clay.p
    u, r, turn, w, z = mouth.split(p)
    ru, rr = mouth.at_turn(mouth.ru, turn), mouth.at_turn(mouth.rr, turn)
    near = (np.abs(u - ru) < 11) & (r > rr - 2.5)
    air = np.full(p.shape[:-1], 5.0, np.float32)
    air[near] = place.air(p[near])
    # the front leans out to the tunnel: beds stand out and back, blocks differ
    h = strata.height(p)
    face = -strata.eaten(p, h, 0.2) * 0.9 + strata.blocks(w * 1.0, h, (2.6, 5.5), 0.8) * 0.8 + cv.slabs(p[..., [2, 0, 1]], 3.4, c.seed + 9, 0.4) + geo.noise(p, 3.2, c.seed + 21) * 0.5
    over = np.maximum(r - rr, 0)
    front = ru + 0.55 + over * 0.75 + face * geo.step(0.0, 1.4, over)
    solid = np.maximum(u - front, (rr - 0.45) - r)
    solid = np.maximum(np.maximum(solid, (ru - 3.0) - u), over - 8.5)  # and never into another hollow above
    # behind the skin where there is one
    tree = KDTree(len(mouth.line))
    for i, q in enumerate(mouth.line.tolist()):
        tree.insert(q, i)
    tree.balance()
    own, keep = mouth.split(mouth.line)[1], np.full(solid.shape, -9.0, np.float32)
    flat = np.argwhere((solid < 1.5) | (np.abs(r - rr) + np.abs(u - ru) < 4))
    bead = np.full(solid.shape, 9.0, np.float32)
    behind = np.full(solid.shape, -9.0, np.float32)
    for i in flat.tolist():
        i = tuple(i)
        q = V(p[i].tolist())
        _, k_, bead[i] = tree.find(q)
        keep[i] = own[k_] - 0.3 - r[i]  # the opening stays as wide as it is
        if u[i] < ru[i] - 0.4:
            at, n, _, far = place.skin.find_nearest(q, 4.0)
            if at is not None:
                behind[i] = (1 if (q - at).dot(n) > 0 else -1) * far + 0.3
    solid = np.maximum(solid, behind)
    bead = np.maximum(bead, keep + 0.8)
    solid = geo.smin(solid, bead - 0.8 - geo.noise(p, 1.9, c.seed + 4) * 0.15, 0.5)
    solid = np.maximum(solid, -air - DEEP)
    return clay, solid, air


def lids(place, name, near, reach):
    """Stones of this mesh whose open end hangs in the air: the end continues as a blunt block, closed all round."""
    v, f = place.mesh(name, near)
    u, number = np.unique(np.round(v, 2), axis=0, return_inverse=True)
    f = number.ravel()[f]
    label = np.arange(len(u))
    while True:
        low, new = label[f].min(1), label.copy()
        for c in range(3):
            np.minimum.at(new, f[:, c], low)
        new = new[new]
        if (new == label).all():
            break
        label = new
    count, middle, out = Counter(), place.model(near), []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        count.update(tuple(sorted(e)) for e in zip(f[:, a].tolist(), f[:, b].tolist()))
    rims = {}
    for (a, b), n in count.items():
        if n == 1 and a != b:
            rims.setdefault(label[a], {}).setdefault(a, []).append(b)
            rims[label[a]].setdefault(b, []).append(a)
    for part, links in rims.items():
        left = set(links)
        while left:  # every open end of the stone for itself
            todo, ring = [left.pop()], []
            while todo:
                a = todo.pop()
                ring.append(a)
                new = [b for b in links[a] if b in left]
                left.difference_update(new)
                todo += new
            p = u[ring]
            if len(p) < 3 or np.linalg.norm(p.mean(0) - middle) > reach or place.air(p).max() < 0.25:
                continue
            body_ = u[label == part]
            way = np.linalg.svd(p - p.mean(0))[2][2]
            way = way if way @ (p.mean(0) - body_.mean(0)) > 0 else -way
            size = np.linalg.norm(p - p.mean(0), axis=1).mean()
            core = p.mean(0) + (p - p.mean(0)) * 1.02
            points = [*(core - way * 0.25), *(core + way * 0.3), *(p.mean(0) + (p - p.mean(0)) * 0.6 + way * min(0.45 + size * 0.15, 1.2))]
            out.append(hull(points))
    print("LIDS", name, len(out))
    return out


def hull(points):
    bm = bmesh.new()
    for q in points:
        bm.verts.new(V([float(x) for x in q]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(6), verts=bm.verts, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return k._object("Lid", bm, cv.SIDE)


def skinned(clay, solid, air, triangles):
    drop = lambda q: geo.sample(air, clay, q.astype(np.float32)) < -SEEN
    ob = geo.calm(clay.mesh(solid, triangles, drop, 1, 0.04, "Frame"))
    cv.settle(ob, clay, solid)
    return ob


def painted(c, ob, strata):
    """The colours of caves.lining."""
    bend = np.asarray(geo.edges_of(ob), np.float32)
    layer = ob.data.attributes.new("edge", "FLOAT", "POINT")
    layer.data.foreach_set("value", bend)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(34)])
    bm.to_mesh(ob.data)
    bm.free()
    corner = np.array([x.value for x in ob.data.attributes["edge"].data], np.float32)
    ob.data.attributes.remove(ob.data.attributes["edge"])

    def fn(p, n):
        q = geo.inside_of(ob, p)
        i = strata.index(strata.height(q))
        side = np.array(cv.SIDE) * np.clip(strata.tone[i] ** 1.5, 0.74, 1.16)[:, None]
        col = geo.blend(side, np.array(cv.GAP), geo.step(-0.35, -0.9, n[:, 2]) * 0.3)
        col = np.where((strata.dark[i] & (n[:, 2] < 0.6))[:, None], geo.blend(col, np.array(cv.GAP), np.full(len(p), 0.55)), col)
        col = geo.blend(col, np.array(cv.TOP), geo.step(0.3, 0.75, n[:, 2]))
        wet = geo.noise(np.stack([p[:, 0], p[:, 1], p[:, 2] * 0.12], -1), 2.2, c.seed + 8)
        col = geo.blend(col, np.array(cv.GAP), np.clip(wet - 0.3, 0, 1) * 0.7 * (np.abs(n[:, 2]) < 0.6))
        if "tone" in cv.LOOK.get(c.name, {}):
            col = geo.blend(col, *cv.LOOK[c.name]["tone"](c, p, n))
        col = geo.blend(col, np.array(cv.WORN), np.clip(corner * 2.6, 0, 1) * 0.65)
        return geo.blend(col, np.array(cv.GAP), np.clip(-corner * 2.2, 0, 1) * 0.6)

    geo.paint(ob, fn)
    return ob


# ---------------------------------------------------------------- what one bumps into, lamps, and whether the way is still free


def to_game(d):
    return np.array([-d[0], d[2], d[1]])


def solid_box(place_, at, axes, size):
    """Invisible box: middle, three axes (Blender) and the size along them. Turn as world/Place.luau reads it: fromOrientation, that is Y * X * Z."""
    r = np.stack([to_game(a) for a in axes], 1)
    if np.linalg.det(r) < 0:
        r[:, 0] *= -1
    rx, ry, rz = math.asin(max(min(-r[1, 2], 1), -1)), math.atan2(r[0, 2], r[2, 2]), math.atan2(r[1, 0], r[1, 1])
    m = np.array(Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(rz, 3, "Z"))
    assert np.abs(m - r).max() < 1e-4, (m, r)
    return {"at": [round(float(x), 2) + 0.0 for x in to_game(at)], "size": [round(float(x), 2) for x in size], "turn": [round(math.degrees(a), 2) + 0.0 for a in (rx, ry, rz)], "walk": False}


def boxes_of(place, mouth, clay, solid, air):
    """Two walls in two steps and the arch in five pieces, never in front of what one sees."""
    out = []
    up = np.array([0, 0, 1.0])

    def depth(points):
        return geo.sample(solid, clay, points.astype(np.float32)), geo.sample(air, clay, points.astype(np.float32))

    def put(base, radial, tangent, half, back_, ahead):
        """base + radial * r: from where the rock begins for most of the face to where the terrain begins."""
        us, ts = np.linspace(back_ + 0.6, ahead - 0.3, 5), np.linspace(-half * 0.85, half * 0.85, 5)
        r = np.arange(1.0, 20, 0.2)
        grid = base + us[:, None, None, None] * mouth.out + ts[None, :, None, None] * tangent + r[None, None, :, None] * radial
        rock, rest = depth(grid.reshape(-1, 3))
        rock, rest = rock.reshape(5, 5, -1), rest.reshape(5, 5, -1)
        hit = (rock < 0) | (rest < 0)
        first = np.where(hit.any(-1), r[hit.argmax(-1)], 20.0)
        land = rest < -1.0
        last = np.where(land.any(-1), r[land.argmax(-1)], 14.0)
        a, b = float(np.percentile(first[first < 19], 96)) + 0.1 if (first < 19).any() else 20.0, float(np.percentile(last, 75))
        if a > 17 or b - a < 0.5:
            return
        middle = base + mouth.out * (back_ + ahead) / 2 + radial * (a + b) / 2
        out.append(solid_box(place, middle, (radial, tangent, mouth.out), (b - a, half * 2, ahead - back_)))

    for s in (1, -1):
        bins = [i for i in range(TURNS) if -4 < mouth.height[i] < 2.5 and (mouth.sideways[i] > 0) == (s > 0)]
        u = float(np.median(mouth.ru[bins]))
        for step in (0.0, 2.4, 4.6):  # the front leans out, so the box does in three steps
            base = mouth.middle - up * 1.0 + 0.0 * mouth.out
            put(base, mouth.side * s, up, 5.0, u - 2.6 + step * 0.9, u + 0.2 + step * 0.75)
    for angle in range(36, 145, 27):
        a = math.radians(angle)
        radial, tangent = mouth.side * math.cos(a) + up * math.sin(a), -mouth.side * math.sin(a) + up * math.cos(a)
        row = int((a + math.pi) / (2 * math.pi) * TURNS)
        put(mouth.middle, radial, tangent, float(mouth.rr[row]) * 0.25, float(mouth.ru[row]) - 2.6, float(mouth.ru[row]) + 0.3)
    return out


def inside_box(box, q):
    """Which points (axes of the game, origin of the model) lie in it, grown by nothing."""
    rx, ry, rz = (math.radians(a) for a in box["turn"])
    m = np.array(Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X") @ Matrix.Rotation(rz, 3, "Z"))
    return (np.abs((q - np.array(box["at"])) @ m) <= np.array(box["size"]) / 2).all(-1)


def way_free(place, name, ob, boxes, mouths):
    """How wide every mouth is before and after, in studs to the left and right of the way, and how far a box stands out of the rock at most."""
    tree, old = k._tree_of(ob), BVHTree.FromPolygons(np.concatenate([m[1] for m in place.parts]).tolist(), (np.concatenate([m[2] + n for m, n in zip(place.parts, np.cumsum([0] + [len(m[1]) for m in place.parts]))])).tolist())
    way = [V(place.model(q).tolist()) for q in cc.WAYS[name]["way"]]
    narrow, out = {}, [(0.0, None)]
    for a, b in zip(way, way[1:]):
        side = (b - a).cross(V((0, 0, 1))).normalized()
        for t in np.linspace(0, 1, max(int((b - a).length * 2), 2)):
            q = a.lerp(b, t)
            low = place.land.ray_cast(q + V((0, 0, 4)), V((0, 0, -1)), 12)[0]
            if low is None:
                continue
            tag = next((m.name for m in mouths if abs((np.array(low[:]) - m.middle) @ m.out - np.median(m.ru)) < 7 and abs((np.array(low[:]) - m.middle) @ m.side) < 8), None)
            for h in (1.5, 3, 5, 7):
                for n, s in enumerate((side, -side)):
                    eye = low + V((0, 0, h))
                    before = min(x for x in (old.ray_cast(eye, s, 30)[3], place.land.ray_cast(eye, s, 30)[3], 30) if x is not None)
                    after = min(before, tree.ray_cast(eye, s, 30)[3] or 30)
                    if tag:
                        row = narrow.setdefault((tag, h, n), [30, 30])
                        row[0], row[1] = min(row[0], before), min(row[1], after)
                    line = np.array([to_game(eye + s * d) for d in np.arange(0, after, 0.2)])
                    for i, box in enumerate(boxes):
                        hit = np.flatnonzero(inside_box(box, line))
                        if len(hit):
                            out.append((round(after - hit[0] * 0.2, 1), (i, h, [round(float(x), 1) for x in place.map(np.array(eye[:]))])))
    for tag in dict.fromkeys(key[0] for key in narrow):
        rows = {key[1:]: row for key, row in narrow.items() if key[0] == tag}
        print("WAY", name, tag, "narrowest at 1.5 / 3 / 5 / 7 studs height:", " ".join("%.1f>%.1f" % tuple(sum(rows[h, n][i] for n in (0, 1)) for i in (0, 1)) for h in (1.5, 3, 5, 7)))
    print("BOX", name, len(boxes), "stands out of the rock by at most", max(out, key=lambda x: x[0]), "more than half a stud:", sum(x > 0.5 for x, _ in out))


def count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def run(folder, names, args):
    path = pl.ROOT / "world" / "anchors" / "caves_frames.json"
    facts = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for name in names:
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob)
        place = Place(name)
        c = cv.Cave(name, folder) if name in cv.CAVES else Hall(name)
        strata = cv.strata_of(c)
        parts, boxes, marks, mouths = [], [], {}, []
        for tag, where in [*OPENINGS.get(name, {}).items(), *SHAFTS.get(name, {}).items()]:
            mouth = Mouth(place, tag, *(where if tag != "shaft" else (where,)))
            clay, solid, air = body(c, place, mouth, strata)
            parts.append(painted(c, skinned(clay, solid, air, TRIANGLES if tag != "shaft" else 1000), strata))
            print("FRAME", name, tag, count(parts[-1]))
            if tag != "shaft":
                mouths.append(mouth)
                boxes += boxes_of(place, mouth, clay, solid, air)
                top = mouth.middle + mouth.out * (float(np.median(mouth.ru)) + 7.5)  # out in the tunnel, so that it falls on the front
                roof = place.land.ray_cast(top.tolist(), (0, 0, 1), 30)[3] or 6
                lamp = top + [0, 0, min(roof - 1.5, 5.0)]
                while place.air(lamp[None])[0] < 1.4 and lamp[2] > top[2] - 9:  # a tunnel that leads down has its roof lower
                    lamp = lamp - [0, 0, 0.5]
                marks[f"lamp_{tag}"] = {"at": [round(float(x), 2) for x in to_game(lamp)]}
        loose = []
        for mesh, near, reach in LIDS.get(name, []):
            loose += lids(place, mesh, near, reach)
        for i, (at, (x, y, z)) in enumerate(BLOCKS.get(name, [])):
            loose.append(cv.lump(place.model(at).tolist(), (x, z, y), 900 + i, 14, turn=0.1 * (-1) ** i))
        plugs = json.loads(PLUGS.read_text()).get(name, []) if PLUGS.exists() else []
        for i, (*at, dx, dy, dz) in enumerate(plugs):
            q = place.model(np.array(at) + np.array([dx, dy, dz]) * 0.5)
            loose.append(cv.lump(q.tolist(), (1.7, 1.7, 1.7), 1200 + i, 7))
        if loose:
            parts.append(painted(c, k.keep(loose, "Loose"), strata))
            print("FRAME", name, "lids, blocks and plugs", len(loose), count(parts[-1]))
        ob = k.keep(parts, "Frames")
        ob = cv.lifted(k.finish(ob, shade=0.3, shade_color=(0.5, 0.48, 0.52), light=0.05, ground=0.0, reach=4, mottled=0.05, smooth_angle=34))
        ob.name = f"cave_{name}_frames_stone"
        way_free(place, name, ob, boxes, mouths)
        k.export(ob, folder / f"cave_{name}_frames_stone.json", {"material": "Slate"})
        facts[f"cave_{name}_frames"] = {"size": [round(x, 1) for x in (ob.dimensions.x, ob.dimensions.z, ob.dimensions.y)], "triangles": {"stone": count(ob)}, "materials": {"stone": "Slate"}, "anchors": marks, "colliders": boxes}
    text = json.dumps(facts, indent=1)
    for _ in range(2):
        text = re.sub(r"\[\s+(-?[\d.]+),\s+(-?[\d.]+),\s+(-?[\d.]+)\s+\]", r"[\1, \2, \3]", text)
    if "--dry" not in args:
        path.write_text(text + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    run(Path(args[0]), [a for a in args[1:] if not a.startswith("--")] or list(cc.WAYS), args)
