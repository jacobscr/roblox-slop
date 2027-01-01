"""Razkorn (mythic) as a hero piece, after docs/konzept-art/razkorn.png and tools/concept/species/razkorn.py.

  blender -b --factory-startup --python tools/model/hero_razkorn.py -- OUT_DIR [form] [look WHAT ...]

Built the way the animal is: a dark under-skin with separate basalt plates on it. Every plate is one stiff stone that moves with the skin below it,
so at the joints the stones slide apart and the glow comes out between them, and no rock is ever stretched.
Two meshes: razkorn_skin (texture) and razkorn_glow_skin (Neon, vertex colours: the seams, the light on the walls of the seams, the eyes).
All measures are those of the drawing (x sideways, y up, z to the front; +x = its own left); `at` turns them into Blender axes, K brings them to 4 studs.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_solmellow as sm
import kit as k
import meadow_animals_a as m
import species as s
from hero_solmellow import at, back, spline
from species import cone, slope, step, su

A, unit, hexa, lay = np.array, h.unit, h.hexa, h.lay
V = lambda *q: np.array(q, float)
ID, HEIGHT = "razkorn", 4.0
PLATE, EDGE, HOTRIM, GLOW = (hexa(c) for c in ("2A242B", "54454A", "7A2E22", "FF5A2E"))


def turn(axis, degrees):
    t, (a, b, c) = math.radians(degrees), unit(A(axis, float))
    q = A([[0, -c, b], [c, 0, -a], [-b, a, 0]])
    return np.eye(3) + math.sin(t) * q + (1 - math.cos(t)) * q @ q


def ell(p, c, r, axes=None):
    q, r = p - A(c), A(r, float)
    q = q @ axes if axes is not None else q
    k0, k1 = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / r**2, axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def rod(p, a, ra, b, rb):
    a, b = A(a, float), A(b, float)
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1) - (ra + (rb - ra) * t)


# Measures of the drawing -------------------------------------------------------------------------------------------------------

ARM = [V(1.25, 2.30, 0.60), V(1.98, 1.42, 0.52), V(1.72, 0.62, 0.98)]
FIST = V(1.68, 0.36, 1.20)
LEG = [V(0.62, 1.32, -1.50), V(0.98, 0.84, -1.16), V(0.96, 0.30, -1.52)]
FOOT = V(0.98, 0.17, -1.38)
TAIL = [V(0, 1.30, -1.95), V(0, 0.98, -2.55), V(0, 0.66, -3.05), V(0, 0.55, -3.42)]
CLUB = V(0, 0.57, -3.58)
HEAD, NOD = V(0, 1.62, 2.08), turn((1, 0, 0), 20)
hd = lambda x, y, z: HEAD + NOD @ V(x, y, z)
FINGERS = []
for j in range(4):
    x = FIST[0] + (j - 1.5) * 0.245
    FINGERS.append((V(x, FIST[1] + 0.12, FIST[2] + 0.30), V(x, FIST[1] - 0.06, FIST[2] + 0.50 - 0.05 * abs(j - 1.5)), V(x, 0.0, FIST[2] + 0.36)))
both = lambda p: p * (np.where(p[:, 0] < 0, -1, 1)[:, None] * (1, 0, 0) + (0, 1, 1))


def body_field(p):
    """Distance to the outside of the stones, axes of the drawing."""
    q = both(p)
    d = su(0.34, ell(p, (0, 2.25, 0.52), (1.30, 0.80, 0.92)), ell(q, (0.88, 2.42, 0.48), (0.62, 0.62, 0.72)))
    d = su(0.34, d, rod(p, (0, 2.05, 0.1), 0.90, (0, 1.38, -1.45), 0.66))
    d = su(0.34, d, ell(p, (0, 1.34, -1.55), (0.80, 0.62, 0.66)))
    d = su(0.30, d, rod(p, (0, 2.05, 1.05), 0.60, (0, 1.72, 1.66), 0.43))
    d = su(0.16, d, tail_field(p))
    mid = ARM[1] + (ARM[2] - ARM[1]) * 0.55
    arm = su(0.16, rod(q, ARM[0], 0.58, ARM[1], 0.43), rod(q, ARM[1], 0.45, mid, 0.56), rod(q, mid, 0.56, ARM[2], 0.41))
    arm = su(0.14, arm, ell(q, FIST, (0.47, 0.34, 0.42)))
    leg = su(0.16, rod(q, LEG[0], 0.52, LEG[1], 0.41), rod(q, LEG[1], 0.39, LEG[2], 0.31), ell(q, FOOT, (0.38, 0.22, 0.46)))
    return sink(su(0.10, su(0.12, d, arm), leg), p)


def tail_field(p):
    d = su(0.14, rod(p, TAIL[0], 0.50, TAIL[1], 0.36), rod(p, TAIL[1], 0.36, TAIL[2], 0.27), rod(p, TAIL[2], 0.27, TAIL[3], 0.30))
    return su(0.10, d, ell(p, CLUB, (0.44, 0.38, 0.42)))


def sink(d, p):
    return s.sx(0.03, d, -p[:, 1])  # flat where it stands on the ground


def head_field(p):
    """A heavy wedge: broad slab of a forehead, straight flanks, blunt broken front. Nothing on it that could be a nose or lips."""
    q = (p - HEAD) @ NOD
    q = both(q)
    d = ell(q, (0, 0.06, -0.10), (0.56, 0.47, 0.54))
    d = su(0.14, d, rod(q, (0.14, -0.02, 0.10), 0.36, (0.07, -0.26, 0.66), 0.25))
    d = su(0.08, d, rod(q, (0.10, -0.30, 0.10), 0.30, (0.08, -0.46, 0.64), 0.18))
    return su(0.10, d, ell(q, (0.36, 0.17, 0.22), (0.20, 0.13, 0.26)))


DEEP = 0.060  # the under-skin lies this far below the stones
blender = lambda field, deep: lambda p: field(back(p)) + deep


# Bones -------------------------------------------------------------------------------------------------------------------------


def bones():
    flip = V(-1, 1, 1)
    rows = [
        ("body", "", V(0, 1.75, -0.55), "root: trunk and hips", [(V(0, 1.86, -0.55), V(0, 1.38, -1.50), 0.80, 0.62)]),
        ("chest", "body", V(0, 1.95, -0.25), "wall of the shoulders, carries the crown, breathes", [(V(0, 2.25, 0.52), V(0, 2.20, 0.30), 0.85, 0.85), (V(0.75, 2.4, 0.5), V(-0.75, 2.4, 0.5), 0.6, 0.6)]),
        ("neck", "chest", V(0, 2.00, 0.98), "low neck", [(V(0, 1.97, 1.20), V(0, 1.86, 1.42), 0.54, 0.50)]),
        ("head", "neck", V(0, 1.76, 1.62), "turns alone towards you, the body stays", [(V(0, 1.72, 1.68), V(0, 1.70, 1.8), 0.42, 0.40)]),
    ]
    for end, f in (("l", 1), ("r", -1)):
        for name, why in (("lid", "upper eye slit"), ("lido", "lower, outer eye slit")):
            rows.append((f"{name}_{end}", "head", hd(0, 0.05, 0.0), f"stone brow over the {why}; negative rx lowers it", []))
    for name, j, why in CROWNS:
        rows.append((name, "chest", j, why, []))
    for end, f in (("l", 1), ("r", -1)):
        f = V(f, 1, 1)
        rows += [
            (f"shoulder_{end}", "chest", ARM[0] * f, "upper arm", [((ARM[0] * 0.55 + ARM[1] * 0.45) * f, ARM[1] * f, 0.50, 0.42)]),
            (f"forearm_{end}", f"shoulder_{end}", ARM[1] * f, "forearm, the heaviest part", [((ARM[1] * 0.85 + ARM[2] * 0.15) * f, ARM[2] * f, 0.50, 0.42)]),
            (f"hand_{end}", f"forearm_{end}", ARM[2] * f, "fist, stands on its knuckles", [(FIST * f, (FIST + V(0, 0, 0.1)) * f, 0.36, 0.36)]),
            (f"fingers_{end}", f"hand_{end}", (FINGERS[1][0] + FINGERS[2][0]) / 2 * f, "four folded stone fingers", []),
        ]
    for end, f in (("l", 1), ("r", -1)):
        f = V(f, 1, 1)
        rows += [
            (f"thigh_{end}", "body", LEG[0] * f, "hind leg", [((LEG[0] * 0.5 + LEG[1] * 0.5) * f, LEG[1] * f, 0.44, 0.40)]),
            (f"shank_{end}", f"thigh_{end}", LEG[1] * f, "hind leg, lower part", [((LEG[1] * 0.8 + LEG[2] * 0.2) * f, LEG[2] * f, 0.38, 0.31)]),
            (f"foot_{end}", f"shank_{end}", LEG[2] * f, "hind foot", [((FOOT + V(0, 0, -0.05)) * f, (FOOT + V(0, 0, 0.15)) * f, 0.24, 0.24)]),
        ]
    rows += [
        ("club_1", "body", TAIL[0], "heavy tail", [(TAIL[0] * 0.6 + TAIL[1] * 0.4, TAIL[1], 0.42, 0.36)]),
        ("club_2", "club_1", TAIL[1], "tail", [(TAIL[1] * 0.8 + TAIL[2] * 0.2, TAIL[2], 0.34, 0.27)]),
        ("club_3", "club_2", TAIL[2], "end of the tail with the stone club", [(TAIL[2] * 0.6 + TAIL[3] * 0.4, CLUB, 0.30, 0.40)]),
    ]
    return [(n, p, tuple(at(j)), why, [(tuple(at(a)), tuple(at(b)), ra, rb) for a, b, ra, rb in limbs]) for n, p, j, why, limbs in rows]


CROWNS = [
    ("crown_m", V(0, 2.55, 0.45), "the tall columns in the middle; can sink into the back"),
    ("crown_l", V(0.62, 2.45, 0.45), "columns on its left; +rz leans them out"),
    ("crown_r", V(-0.62, 2.45, 0.45), "columns on its right; -rz leans them out"),
    ("crown_f", V(0, 2.45, 1.00), "low columns in front"),
    ("crown_b", V(0, 2.45, -0.10), "columns at the back and along the spine"),
]


def crown_of(x, z):
    if abs(x) > 0.60:
        return "crown_l" if x > 0 else "crown_r"
    return "crown_f" if z > 0.88 else "crown_b" if z < 0.02 else "crown_m"


# Stones ------------------------------------------------------------------------------------------------------------------------


def solid(v, f, a, share, rig, tex, sharp=24, number=0.0):
    """Closed stone from points in axes of the drawing; every face gets its own plane."""
    v = A(v, float)
    w = rig.only(len(v), **share) if isinstance(share, dict) else np.repeat(share[None], len(v), axis=0)
    p = m.part(at(v), f, (0.5, 0.5, 0.5), w)
    q = p["v"][p["f"]]
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q.mean(axis=1) - p["v"].mean(axis=0))).sum() < 0:
        p["f"] = p["f"][:, ::-1]
    p["a"], p["tex"] = A(a, float), tex
    return h.crisp(p, sharp)


def hull(points, share, rig, tex, number, axis, sharp=24):
    """Convex stone around points. a = (place along `axis` 0..1, number, 0, 0)."""
    bm = bmesh.new()
    for q in points:
        bm.verts.new(tuple(q))
    out = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[q for q in out["geom_interior"] if isinstance(q, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts, edges=bm.edges)
    bm.verts.index_update()
    v, f = A([q.co[:] for q in bm.verts]), [tuple(q.index for q in face.verts) for face in bm.faces]
    bm.free()
    t = v @ axis
    t = (t - t.min()) / max(np.ptp(t), 1e-9)
    return solid(v, f, np.stack([t, t * 0 + number, t * 0, t * 0], axis=1), share, rig, tex, sharp)


def block(a, b, side, wide, thick, share, rig, tex, seed, chamfer=0.3, rough=0.10):
    """Roughly cut block from a to b: wide/thick = half sizes at both ends, all long edges broken off."""
    rng = np.random.default_rng(seed)
    d = unit(b - a)
    x = unit(side - d * (side @ d))
    y = np.cross(d, x)
    pts = []
    for t, go in ((0.0, 0.72), (0.14, 1.0), (0.86, 1.0), (1.0, 0.74)):
        c, w, q = a + (b - a) * t, wide[0] + (wide[1] - wide[0]) * t, thick[0] + (thick[1] - thick[0]) * t
        for sx in (-1, 1):
            for sy in (-1, 1):
                cut_ = chamfer * rng.uniform(0.7, 1.3)
                if go < 1:
                    pts.append(c + x * sx * w * go * (1 - cut_ * 0.3) + y * sy * q * go * (1 - cut_ * 0.3))
                else:
                    pts.append(c + x * sx * w + y * sy * q * (1 - cut_))
                    pts.append(c + x * sx * w * (1 - cut_) + y * sy * q)
    pts = A(pts) + rng.normal(size=(len(pts), 3)) * rough * min(*wide, *thick) * 0.35
    return hull(pts, share, rig, tex, seed * 0.173, d)


def column(base, top, r, share, rig, spin=0.0, cap=0.0, taper=1.0, seed=0, number=0.0, ledge=0.0):
    """Six-sided basalt column, broken slantwise at the top; `ledge` = where the upper drum sits a little off the lower one.
    a = (along, corner 0..6, number, 1 = broken top)."""
    base, top = A(base, float), A(top, float)
    t = unit(top - base)
    x = unit(np.cross(t, V(0.3, 0.1, 1.0)))
    y = np.cross(x, t)
    rng = np.random.default_rng(seed)
    q = np.arange(6) / 6 * math.tau + spin
    ring = np.cos(q)[:, None] * x + np.sin(q)[:, None] * y
    tilt = rng.uniform(0, 2 * math.pi)
    long = np.linalg.norm(top - base)
    lo = base + ring * r
    hi = top + ring * r * taper + t * (cap * np.cos(q - tilt))[:, None]
    chip = ring * r * (taper - 0.17)
    inner = top + chip + t * (cap * 0.9 * np.cos(q - tilt) + 0.045 + 0.012 * np.cos(2 * q))[:, None]
    rows, along, flag = [lo], [0.0], [0.0]
    if ledge:
        off = (x * rng.uniform(-1, 1) + y * rng.uniform(-1, 1)) * 0.035
        mid = base + t * long * ledge + off
        rows += [base + t * long * (ledge - 0.02) + ring * r, mid + ring * r * 0.90]
        along += [ledge - 0.01, ledge]
        flag += [0, 0]
        hi, inner = hi + off - ring * r * 0.06, inner + off - ring * r * 0.06
    rows += [hi, inner]
    along += [0.97, 1.0]
    flag += [0, 1]
    v, a, f = np.concatenate(rows), [], []
    for i in range(len(rows)):
        a += [(along[i], j, number, flag[i]) for j in range(6)]
    for i in range(len(rows) - 1):
        for j in range(6):
            e = (j + 1) % 6
            f.append((i * 6 + j, i * 6 + e, i * 6 + 6 + e, i * 6 + 6 + j))
    last = (len(rows) - 1) * 6
    f.append(tuple(range(last, last + 6)))
    return solid(v, f, a, share, rig, column_tex, 24)


# The plates: a net of cells on the surface, each cell one stone ------------------------------------------------------------------


class Net:
    """Cells on a surface. corners[i] = places, cells[c] = (centre, normal, list of corners in order, neighbour behind every edge)."""

    def __init__(self, field, low, high, size, keep, seed, fixed=None, cell=0.045, full=0.60):
        v, quads = s.skin(field, low, high, cell)
        n = slope(field, v, cell * 0.4)
        tri = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
        rng = np.random.default_rng(seed)
        want = size(v, n)
        if fixed is None:
            pick = [int(rng.integers(len(v)))]
            d = np.linalg.norm(v - v[pick[0]], axis=1)
            while True:
                i = int(np.argmax(d / want * (1 + 0.25 * rng.random(len(v)))))
                if d[i] / want[i] < full:
                    break
                pick.append(i)
                d = np.minimum(d, np.linalg.norm(v - v[i], axis=1) + 0.20 * (1 - n @ n[i]))
            at_, na, weight = v[pick], n[pick], want[pick]
        else:
            pick = [int(np.argmin(np.linalg.norm(v - q, axis=1))) for q in fixed]
            at_, na, weight = A(fixed, float), n[pick], np.ones(len(pick))

        def label(at_, na, weight):
            best, who = np.full(len(v), 1e9), np.zeros(len(v), int)
            for i in range(len(at_)):
                d = (np.linalg.norm(v - at_[i], axis=1) + 0.16 * (1 - n @ na[i])) / weight[i] ** 0.5
                near = d < best
                best, who = np.where(near, d, best), np.where(near, i, who)
            return who

        who = label(at_, na, weight)
        for _ in range(3 if fixed is None else 0):  # the cells even out, not all the way: rock is not a honeycomb
            for i in range(len(at_)):
                mine = who == i
                if mine.any():
                    at_[i] = at_[i] * 0.4 + v[mine].mean(axis=0) * 0.6
                    na[i] = unit(n[mine].sum(axis=0))
            who = label(at_, na, weight)
        L = who[tri]
        three = (L[:, 0] != L[:, 1]) & (L[:, 1] != L[:, 2]) & (L[:, 0] != L[:, 2])
        self.corners, groups = [], {}
        for q, t in zip(L[three], v[tri[three]].mean(axis=1)):
            key = tuple(sorted(int(x) for x in q))
            for c in groups.setdefault(key, []):
                if np.linalg.norm(self.corners[c] - t) < 0.15:
                    break
            else:
                groups[key].append(len(self.corners))
                self.corners.append(t)
        self.corners = A(self.corners)
        names = [None] * len(self.corners)
        for key, cs in groups.items():
            for c in cs:
                names[c] = set(key)
        self.cells = []
        for i in range(len(at_)):
            mine = who == i
            ring = [c for c, q in enumerate(names) if i in q]
            if mine.sum() < 6 or len(ring) < 3:
                continue
            middle = v[mine].mean(axis=0)
            normal = unit(n[mine].sum(axis=0))
            j = int(np.argmin(np.linalg.norm(v - middle, axis=1)))
            x = unit(np.cross(normal, (0.31, 0.87, 0.38)))
            y = np.cross(normal, x)
            flat = (self.corners[ring] - middle) @ np.stack([x, y], axis=1)
            order = np.argsort(np.arctan2(flat[:, 1] - flat[:, 1].mean(), flat[:, 0] - flat[:, 0].mean()))
            ring = [ring[o] for o in order]
            other = []
            for c, e in zip(ring, ring[1:] + ring[:1]):
                common = (names[c] & names[e]) - {i}
                other.append(next(iter(common)) if len(common) == 1 else -1)
            if keep(v[j][None], normal[None])[0]:
                self.cells.append((i, v[j], normal, x, y, ring, other))


def inset(flat, by):
    """Moves every edge of a polygon inwards by its own amount."""
    n, out = len(flat), []
    mid = flat.mean(axis=0)
    for i in range(n):
        a, b, c = flat[i - 1], flat[i], flat[(i + 1) % n]
        d0, d1 = unit(b - a), unit(c - b)
        n0, n1 = V(-d0[1], d0[0]), V(-d1[1], d1[0])
        cross = d0[0] * d1[1] - d0[1] * d1[0]
        if abs(cross) < 0.25:
            go = unit(n0 + n1) * (by[i - 1] + by[i]) / 2
        else:
            t = ((n1 * by[i] - n0 * by[i - 1]) @ n1) / (d0 @ n1)
            go = n0 * by[i - 1] + d0 * t
        far = np.linalg.norm(mid - b)
        if np.linalg.norm(go) > 0.42 * far:
            go = unit(go) * 0.42 * far
        out.append(b + go)
    return A(out)


HOT = []  # glowing seams: (from, to, strength), axes of the drawing


def plates(net, rig, share, heat, seed, gap=0.030, high=(0.0, 0.075), tex=None):
    """One stone per cell, and the glowing strips between them."""
    rng = np.random.default_rng(seed)
    skins, shine, done = [], [], set()
    for i, middle, normal, x, y, ring, other in net.cells:
        pts = net.corners[ring] - middle
        flat, z = pts @ np.stack([x, y], axis=1), pts @ normal
        long = np.linalg.norm(flat - np.roll(flat, -1, axis=0), axis=1)
        keep = long > 0.055  # very short edges melt away
        if keep.sum() < 3:
            continue
        nxt = np.roll(np.arange(len(ring)), -1)
        warm = A([heat((net.corners[ring[a]] + net.corners[ring[b]])[None] / 2, normal[None])[0] for a, b in zip(range(len(ring)), nxt)])
        flat, z, warm, rr, oo = flat[keep], z[keep], warm[keep], [r for r, q in zip(ring, keep) if q], [o for o, q in zip(other, keep) if q]
        n = len(flat)
        size = math.sqrt(abs(np.sum(flat[:, 0] * np.roll(flat[:, 1], -1) - flat[:, 1] * np.roll(flat[:, 0], -1))) / 2)
        by = (gap * (0.55 + 1.35 * warm)) * rng.uniform(0.85, 1.2, n)
        rim = inset(flat, by)
        lift = rng.uniform(*high)
        sag = float(-z.mean())
        bevel = np.clip(size * rng.uniform(0.07, 0.24, n), 0.02, 0.13)
        face = inset(rim, bevel)
        slant = rng.normal(size=2) * 0.055
        top = -0.45 * max(sag, 0) + 0.030 + lift + face @ slant + rng.normal(size=n) * 0.008
        rise = z + 0.008 + lift * 0.55 + rng.uniform(-0.01, 0.015, n)
        rise = np.minimum(rise, top - 0.012)
        put = lambda q, hgt: middle + q[:, :1] * x + q[:, 1:] * y + np.reshape(hgt, (-1, 1)) * normal
        foot = put(rim * 0.985, z - 0.13)
        v = np.concatenate([foot, put(rim, rise), put(face, top)])
        edge_heat = (warm + np.roll(warm, 1)) / 2
        number = rng.random()
        a = [(0, w_, number, 0) for w_ in edge_heat] + [(1, w_, number, 0) for w_ in edge_heat] + [(2, w_, number, 0) for w_ in edge_heat]
        f = []
        for r in (0, 1):
            f += [(r * n + j, r * n + (j + 1) % n, r * n + n + (j + 1) % n, r * n + n + j) for j in range(n)]
        f.append(tuple(range(2 * n, 3 * n)))
        w = share(middle)
        skins.append(solid(v, f, a, w, rig, tex or plate_tex, 17))
        for j in range(n):
            e = (j + 1) % n
            if warm[j] < 0.30:
                continue
            c0, c1 = net.corners[rr[j]], net.corners[rr[e]]
            # light on the wall of the seam: bright below, dark red above
            out = 0.006 * unit(V(rim[e][1] - rim[j][1], rim[j][0] - rim[e][0]))
            lowq, highq = put(rim[[j, e]] + out, z[[j, e]] - 0.055), put(rim[[j, e]] + out, z[[j, e]] * 0.45 + rise[[j, e]] * 0.55)
            shine.append(strip(A([lowq, highq]), [SEAM * (0.55 + 0.45 * warm[j]), DULL], w, rig, lowq.mean(axis=0) + x * out[0] * 99 + y * out[1] * 99))
            key = tuple(sorted((rr[j], rr[e])))
            if key in done:
                continue
            done.add(key)
            HOT.append((c0, c1, float(warm[j])))
            along = unit(c1 - c0)
            across = np.cross(normal, along)
            half = by[j] + 0.012
            deep = -0.040 * normal
            mid = (c0 + c1) / 2 + normal * 0.25 * np.linalg.norm(c1 - c0) ** 2 * 0.5
            cols = A([[c - across * half + deep, c + across * half + deep] for c in (c0 - along * 0.01, mid, c1 + along * 0.01)])
            shine.append(strip(cols, [SEAM * (0.7 + 0.3 * warm[j]), CORE * warm[j] + SEAM * (1 - warm[j]), SEAM * (0.7 + 0.3 * warm[j])], share((c0 + c1) / 2), rig, mid + normal))
    return skins, shine


SEAM, CORE, DULL = hexa("FF5A2E"), hexa("FF8A48"), hexa("4A1A16")


def strip(rows, colors, w, rig, seen_from):
    """Row of quads; rows = (rows x 2 x 3)."""
    n = len(rows)
    v = rows.reshape(-1, 3)
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)]
    c = np.repeat(np.clip(A(colors), 0, 1), 2, axis=0)
    p = m.part(at(v), f, c, np.repeat(w[None], len(v), axis=0), lit=False)
    q = p["v"][p["f"]].reshape(-1, 3, 3)
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (at(A(seen_from)) - q.mean(axis=1))).sum() < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return p


# Where it glows ------------------------------------------------------------------------------------------------------------------

JOINTS = [(ARM[1], 0.50, 0.95), (ARM[2] + V(0, 0.02, -0.02), 0.40, 1.0), (V(1.02, 2.18, 1.0), 0.50, 0.9), (LEG[1], 0.46, 0.9), (LEG[2], 0.30, 0.8), (V(0, 1.90, 1.34), 0.50, 1.0), (V(0, 1.22, -2.05), 0.40, 0.6)]
HEART = V(0, 2.2, 0.6)


def heat(p, n):
    """0 = cold seam, 1 = brightest. Strong at the joints and around the heart, cold on the outer stones, in connected veins."""
    q = both(p)
    near = np.max([much * (1 - step(np.linalg.norm(q - j, axis=1), r * 0.45, r * 1.15)) for j, r, much in JOINTS], axis=0)
    far = np.linalg.norm((p - HEART) * (0.8, 1, 0.75), axis=1)
    vein = h.noise(p, 1.15, 9, 2)
    body = (1 - step(far, 0.9, 2.3)) * step(vein, -0.02, 0.28) * 0.9
    lone = step(vein, 0.30, 0.50) * 0.7 * (p[:, 2] > -2.3)
    return np.clip(np.maximum.reduce([near * step(h.noise(p, 2.2, 4, 2), -0.55, -0.1), body, lone]), 0, 1)


# Paint (first version: one grey per stone) -----------------------------------------------------------------------------------------


def plate_tex(p, n, a):
    return np.tile(PLATE * 1.2, (len(p), 1))


column_tex = stone_tex = under_tex = plate_tex


# Parts -------------------------------------------------------------------------------------------------------------------------


def body_size(p, n):
    """How broad the stones are: slabs on shoulders, forearms and back, small ones at the joints and along the tail."""
    q = both(p)
    size = np.full(len(p), 0.56)
    near = np.min([np.linalg.norm(q - j, axis=1) / r for j, r, _ in JOINTS], axis=0)
    size *= 1 - 0.34 * (1 - step(near, 0.6, 1.5))
    size *= 1 + 0.22 * step(p[:, 1], 2.0, 2.5) * (np.abs(p[:, 0]) > 0.5)
    size *= 1 - 0.30 * step(-p[:, 2], 2.0, 3.0)
    size *= 1 + 0.25 * step(-n[:, 1], 0.5, 0.9)  # underneath, few
    return size


def body_keep(p, n):
    skull = np.linalg.norm((p - hd(0, 0.0, -0.1)) / (0.56, 0.52, 0.56), axis=1) < 0.88
    sole = (p[:, 1] < 0.07) & (n[:, 1] < -0.8)
    crown = ((p[:, 0] / 1.18) ** 2 + ((p[:, 2] - 0.45) / 0.78) ** 2 < 1) & (n[:, 1] > 0.75)
    return ~(skull | sole | crown)


HEAD_SITES = [(0, 0.52, -0.35), (0, 0.50, 0.05), (0, 0.34, 0.42), (0, 0.02, 0.72), (0, -0.30, 0.94), (0, -0.60, 0.84), (0, -0.66, 0.40), (0, -0.50, -0.10)]
HEAD_SIDE = [(0.36, 0.42, -0.10), (0.36, 0.32, 0.36), (0.56, 0.16, 0.06), (0.50, 0.12, -0.34), (0.30, -0.02, 0.58), (0.44, -0.22, 0.28), (0.30, -0.32, 0.70), (0.30, -0.58, 0.62), (0.40, -0.52, 0.18), (0.50, -0.26, -0.18)]


def crown(rig):
    """The columns of the drawing, one by one (same dice)."""
    rng = np.random.default_rng(21)
    skins = []
    slabs = []
    for side in (-1, 1):
        for j in range(5):
            slabs.append((side, j, rng.uniform(0.14, 0.34), rng.uniform(0.17, 0.25), rng.uniform(0, 1)))
    knobs = []
    for j in range(9):
        knobs.append((unit(rng.normal(size=3) * V(1, 0.7, 0.9) + V(0, 0.55, -0.35)), rng.uniform(0.50, 0.72), rng.uniform(0.13, 0.19)))
    n, R0, tops = 0, 0.232, []
    for r in range(-3, 5):
        for c in range(-6, 7):
            x, z = (c + 0.5 * (r % 2)) * R0 * 1.80, 0.50 + r * R0 * 1.58
            e = (x / 1.42) ** 2 + ((z - 0.45) / 0.92) ** 2
            if e > 1.0:
                continue
            e += rng.uniform(-0.08, 0.08)
            base = V(x * 0.94, 2.62 - 0.35 * e, z)
            d = unit(V(x * 0.42, 1.0, (z - 0.55) * 0.34 - 0.12))
            tall = (1.62 - 1.30 * e) * rng.uniform(0.62, 1.15) + 0.30 + 0.22 * math.sin(x * 3.1 + 0.7) * (1 - e)
            if rng.random() < 0.14:
                tall *= 0.5
            thick = R0 * rng.uniform(0.93, 1.04)
            number = rng.random()
            tall = max(0.34, tall)
            skins.append(column(base, base + d * tall, thick, {crown_of(x, z): 1}, rig, math.pi / 6, 0.11, 0.96, n, number, 0.30 + 0.45 * number if tall > 1.0 and number > 0.35 else 0))
            tops.append((base, base + d * tall, thick))
            n += 1
    for j, (x, z, L, rr) in enumerate(((0.16, -0.62, 0.50, 0.20), (-0.20, -0.86, 0.42, 0.18), (0.10, -1.16, 0.36, 0.16), (-0.08, -1.48, 0.28, 0.14), (0.05, -1.78, 0.22, 0.12))):
        y = np.interp(z, [-1.8, -1.45, -0.5], [1.82, 1.96, 2.48])
        skins.append(column(V(x, y - 0.1, z), V(x * 1.3, y + L, z - 0.28 * L), rr, {"body": 1}, rig, 0, 0.08, 1, 90 + j, 0.1 + j * 0.2))
    for side, j, long, rr, spin in slabs:
        t = 0.12 + 0.19 * j
        q = ARM[0] * (side, 1, 1) * (1 - t) + ARM[1] * (side, 1, 1) * t + V(side * 0.50, 0.22 - 0.05 * j, 0)
        d = unit(V(side * 0.75, 0.75 - 0.15 * j, -0.25 + 0.1 * (j % 2)))
        end = "l" if side > 0 else "r"
        share = {f"shoulder_{end}": 1} if j > 1 else {"chest": 0.5, f"shoulder_{end}": 0.5}
        skins.append(column(q - d * 0.15, q + d * long, rr, share, rig, spin, 0.07, 1, j + 40, 0.07 + 0.19 * j))
    for j, (d, far, rr) in enumerate(knobs):
        if CLUB[1] + d[1] * far < 0.12:
            d = unit(d * (1, 0.3, 1))
        skins.append(column(CLUB + d * 0.22, CLUB + d * far, rr, {"club_3": 1}, rig, j, 0.06, 1, j, 0.1 * j))
    for j, (x, L, rr) in enumerate(((-0.34, 0.30, 0.115), (-0.14, 0.42, 0.125), (0.10, 0.34, 0.12), (0.31, 0.46, 0.115))):
        p = hd(x, 0.30, 0.02 - 0.3 * abs(x))
        d = NOD @ unit(V(x * 0.7, 0.9, -0.55))
        skins.append(column(p, p + d * L, rr, {"head": 1}, rig, 0, 0.06, 1, 60 + j, 0.2 + 0.2 * j))
    return skins


def fingers(rig):
    out = []
    for side in (1, -1):
        f, end = V(side, 1, 1), "l" if side > 0 else "r"
        for j, (k0, k1, k2) in enumerate(FINGERS):
            seed = 200 + j + 10 * (side < 0)
            up = V(0, 0.4, 1)
            out.append(block((k0 + V(0, 0.02, -0.16)) * f, (k1 + V(0, 0.03, 0.03)) * f, V(1, 0, 0), (0.108, 0.116), (0.15, 0.135), {f"hand_{end}": 0.5, f"fingers_{end}": 0.5}, rig, stone_tex, seed))
            out.append(block((k1 + V(0, 0.07, -0.015)) * f, (k2 + V(0, 0.0, 0)) * f, V(1, 0, 0), (0.116, 0.104), (0.135, 0.125), {f"fingers_{end}": 1}, rig, stone_tex, seed + 50))
    return out


def eyes(rig):
    """Four narrow slits of ember, two on each side, each under its own stone brow. They lie level and fall a little outwards: calm, not angry."""
    skins, shine = [], []
    for side in (1, -1):
        f, end = V(side, 1, 1), "l" if side > 0 else "r"
        for a, b, half, lid, seed in (((0.155, 0.050, 0.60), (0.395, 0.035, 0.395), 0.034, "lid", 1), ((0.235, -0.105, 0.555), (0.435, -0.130, 0.335), 0.024, "lido", 2)):
            a, b = V(*a) * f, V(*b) * f
            out = unit(V(0.62 * side, 0.02, 0.80))
            pick = lambda q: HEAD + NOD @ q
            lift = []
            for q in (a, b):  # onto the skin of the head
                t = np.linspace(0.3, -0.3, 121)
                d = head_field(pick(q) + t[:, None] * (NOD @ out))
                lift.append(t[int(np.argmax(d < 0))])
            a, b = a + out * (lift[0] + 0.05), b + out * (lift[1] + 0.05)
            up = V(0, 1, 0)
            along = unit(b - a)
            t = np.linspace(0, 1, 7)
            wide = half * np.sin(np.pi * np.clip(t * 0.86 + 0.07, 0, 1)) ** 0.7
            rows = A([[pick(a + (b - a) * u - up * w_ + out * 0.028 * math.sin(math.pi * u)), pick(a + (b - a) * u + up * w_ + out * 0.028 * math.sin(math.pi * u))] for u, w_ in zip(t, wide)])
            shine.append(strip(rows, [EYE_RIM, EYE, EYE, EYE, EYE, EYE, EYE_RIM], rig.only(1, head=1)[0], rig, pick(a + out * 2)))
            long = np.linalg.norm(b - a)
            skins.append(block(pick(a - along * 0.05 + up * (half + 0.045)), pick(b + along * 0.06 + up * (half + 0.030)), NOD @ out, (0.085, 0.085), (0.046, 0.040), {f"{lid}_{end}": 1}, rig, stone_tex, 300 + seed + 5 * (side < 0), 0.35, 0.06))
            skins.append(block(pick(a - along * 0.03 - up * (half + 0.030)), pick(b + along * 0.03 - up * (half + 0.030)), NOD @ out, (0.066, 0.066), (0.032, 0.030), {"head": 1}, rig, stone_tex, 320 + seed + 5 * (side < 0), 0.35, 0.06))
    return skins, shine


EYE, EYE_RIM = hexa("FFB56A"), hexa("FF6A34")


def sharer(rig, body):
    """Weights of the skin below a stone: few bones, one of them clearly in the lead."""
    v, w = back(body["v"]), body["w"]

    def share(p):
        d = np.linalg.norm(v - p, axis=1)
        near = np.argsort(d)[:5]
        row = (w[near] / (d[near, None] + 0.03)).sum(axis=0)
        row = (row / row.sum()) ** 1.8
        row[np.argsort(-row)[4:]] = 0
        row[row < 0.04 * row.max()] = 0
        return row / row.sum()

    return share


def build(folder, size=1024, paint=True):
    k.reset()
    rig = m.Rig(bones())
    grey = lambda q, n: np.full((len(q), 3), 0.5)
    body = m.skin(rig, blender(body_field, DEEP), 2300, grey, ((-2.8, -2.0, -0.2), (2.8, 4.3, 3.4)), None, 0.055, 0.20)
    skull = m.skin(rig, blender(head_field, DEEP * 0.9), 420, grey, ((-0.9, -3.2, 0.6), (0.9, -1.2, 2.5)), None, 0.035, 0.05)
    skull["w"] = rig.only(len(skull["v"]), head=1)
    for p in (body, skull):
        p["tex"], p["a"] = under_tex, np.zeros((len(p["v"]), 4))
    share = sharer(rig, body)
    HOT.clear()
    net = Net(body_field, V(-2.8, -0.1, -4.3), V(2.8, 3.4, 2.2), body_size, body_keep, 11)
    stones, seams = plates(net, rig, share, heat, 5)
    sites = [hd(*q) for q in HEAD_SITES] + [hd(x * f, y, z) for x, y, z in HEAD_SIDE for f in (1, -1)]
    head_net = Net(head_field, V(-0.9, 0.6, 1.2), V(0.9, 2.5, 3.2), lambda p, n: np.full(len(p), 0.3), lambda p, n: np.ones(len(p), bool), 3, sites, 0.03)
    face, _ = plates(head_net, rig, lambda p: rig.only(1, head=1)[0], lambda p, n: np.zeros(len(p)), 8, 0.020, (0.0, 0.03))
    eye_skin, eye_glow = eyes(rig)
    groups = {"under": [body], "skull": [skull], "plates": stones, "face": face, "columns": crown(rig), "fingers": fingers(rig), "eyes": eye_skin}
    shine = {"seams": seams, "slits": eye_glow}
    finish(folder, rig, groups, shine, size, paint)


ROOM = {"under": 0.45, "skull": 0.5, "plates": 1.0, "face": 1.5, "columns": 0.95, "fingers": 1.3, "eyes": 1.6}


def finish(folder, rig, groups, shine, size, paint):
    count = lambda ps: sum(len(p["f"]) for p in ps)
    print("PARTS", {n: (len(ps), count(ps)) for n, ps in {**groups, **shine}.items()})
    for n, ps in groups.items():
        for p in ps:
            p["room"] = ROOM[n]
    all_, glow = h.whole([p for ps in groups.values() for p in ps]), h.whole([p for ps in shine.values() for p in ps])
    if paint:
        uv, colors = bake(all_, size, folder / f"{ID}_skin.png")
    low, high = all_["v"][:, 2].min(), all_["v"][:, 2].max()
    grow = HEIGHT / (high - low)
    for q in (all_["v"], glow["v"], rig.joint):
        q -= (0, 0, low)
        q *= grow
    extent = all_["v"].max(axis=0) - all_["v"].min(axis=0)
    total = len(all_["f"]) + len(glow["f"])
    info = {"species": ID, "height": HEIGHT, "triangles": total, "size": [round(float(extent[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    if paint:
        h.export(folder, f"{ID}_skin", all_, uv, colors, rig, {**info, "material": "SmoothPlastic"})
    else:
        (folder / f"{ID}_skin.json").write_text(json.dumps(m.to_json(f"{ID}_skin", all_, rig, info), separators=(",", ":")))
    (folder / f"{ID}_glow_skin.json").write_text(json.dumps(m.to_json(f"{ID}_glow_skin", glow, rig, {**info, "material": "Neon"}), separators=(",", ":")))
    (folder / "scale.json").write_text(json.dumps([float(low), float(grow)]))
    print("BUILT", info, "points", len(all_["v"]), "+", len(glow["v"]), "skin", len(all_["f"]), "glow", len(glow["f"]), "bones", len(rig.names), "grow", round(float(grow), 4), "low", round(float(low), 3))


if __name__ == "__main__":
    words = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(words[0])
    out.mkdir(parents=True, exist_ok=True)
    build(out, paint="form" not in words)
