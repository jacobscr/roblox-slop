"""Razkorn (mythic) as a hero piece, after docs/konzept-art/razkorn.png and tools/concept/species/razkorn.py.

  blender -b --factory-startup --python tools/model/hero_razkorn.py -- OUT_DIR [form] [look WHAT ...]

Built the way the animal is: a dark under-skin with separate basalt plates on it. Every plate is one stiff stone that moves with the skin below it,
so at the joints the stones slide apart and the glow comes out between them, and no rock is ever stretched.
Three meshes: razkorn_skin (texture), razkorn_glow_skin (Neon, vertex colours: the seams, the light on the walls of the seams, the feet of the columns)
and razkorn_eyes_skin (Neon, the four slits), so that the glow can go dark alone when he closes to a heap of stones (`dim` in the rig).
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
FINGERS = []  # three, each of another width; the knuckles are pushed far forward, the last joint goes back to the ground
for x, wide, out_ in ((-0.315, 0.168, -0.02), (0.045, 0.176, 0.06), (0.365, 0.124, -0.08)):  # from the inside outwards
    x += FIST[0]
    FINGERS.append((V(x, FIST[1] + 0.12, FIST[2] + 0.24), V(x, FIST[1] + 0.02, FIST[2] + 0.58 + out_), V(x, 0.0, FIST[2] + 0.32 + out_ * 0.6), wide))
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
    return s.sx(0.03, d, -0.05 - p[:, 1])  # flat where it stands on the ground


def head_field(p):
    """A heavy wedge: broad slab of a forehead, straight flanks, blunt broken front. Nothing on it that could be a nose or lips."""
    q = (p - HEAD) @ NOD
    q = both(q)
    d = ell(q, (0, 0.06, -0.10), (0.56, 0.47, 0.54))
    d = su(0.14, d, rod(q, (0.14, -0.02, 0.10), 0.36, (0.07, -0.26, 0.66), 0.25))
    d = su(0.08, d, rod(q, (0.10, -0.30, 0.10), 0.30, (0.08, -0.46, 0.64), 0.18))
    return su(0.10, d, ell(q, (0.36, 0.17, 0.22), (0.20, 0.13, 0.26)))


EYES = V(0.300, 0.190, 0.44)  # middle of the two slits of a side, axes of the head


def eye_frame(side):
    """Place, outward, along the slits (falls outwards), up."""
    here = HEAD + NOD @ (EYES * (side, 1, 1))
    for _ in range(6):
        n = slope(head_field, here[None], 0.12)[0]
        here = here - n * head_field(here[None])[0]
    along = NOD @ V(side, -0.40, -0.50)
    along = unit(along - n * (along @ n))
    up = np.cross(n, along)
    return here, n, along, up if up[1] > 0 else -up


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
        here, n, _, up = eye_frame(f)
        for name, why, u in (("lid", "upper eye slit", 0.11), ("lido", "lower eye slit", -0.01)):  # hinged deep in the head: the slab slides along the face
            rows.append((f"{name}_{end}", "head", here + up * u - n * 0.50, f"stone brow over the {why}; negative rx lowers it", []))
    for name, j, why in CROWNS:
        rows.append((name, "chest", j, why, []))
    for end, f in (("l", 1), ("r", -1)):
        f = V(f, 1, 1)
        rows += [
            (f"shoulder_{end}", "chest", ARM[0] * f, "upper arm", [((ARM[0] * 0.55 + ARM[1] * 0.45) * f, ARM[1] * f, 0.50, 0.42)]),
            (f"forearm_{end}", f"shoulder_{end}", ARM[1] * f, "forearm, the heaviest part", [((ARM[1] * 0.85 + ARM[2] * 0.15) * f, ARM[2] * f, 0.50, 0.42)]),
            (f"hand_{end}", f"forearm_{end}", ARM[2] * f, "fist, stands on its knuckles", [(FIST * f, (FIST + V(0, 0, 0.1)) * f, 0.36, 0.36)]),
            (f"fingers_{end}", f"hand_{end}", FINGERS[1][0] * f, "three folded stone fingers", []),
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


def block(a, b, side, wide, thick, share, rig, tex, seed, chamfer=0.3, rough=0.10, edges=False):
    """Roughly cut block from a to b: wide/thick = half sizes at both ends, all long edges broken off."""
    rng = np.random.default_rng(seed)
    d = unit(b - a)
    x = unit(side - d * (side @ d))
    y = np.cross(d, x)
    pts = []
    for t, go in ((0.0, 0.74), (0.16, 1.0), (0.84, 1.0), (1.0, 0.76)):
        c, w, q = a + (b - a) * t, wide[0] + (wide[1] - wide[0]) * t, thick[0] + (thick[1] - thick[0]) * t
        for sx in (-1, 1):
            for sy in (-1, 1):
                cut_ = chamfer * rng.uniform(0.7, 1.3)
                if go < 1:
                    pts.append(c + x * sx * w * go * (1 - cut_ * 0.3) + y * sy * q * go * (1 - cut_ * 0.3))
                else:
                    pts += [c + x * sx * w * (1 - cut_ * 0.6) + y * sy * q, c + x * sx * w + y * sy * q * (1 - cut_ * 0.6)] if edges else [c + x * sx * w + y * sy * q]
    pts = A(pts) + rng.normal(size=(len(pts), 3)) * rough * min(*wide, *thick) * 0.35
    return hull(pts, share, rig, tex, seed * 0.173, d)


def column(base, top, r, share, rig, spin=0.0, cap=0.0, taper=1.0, seed=0, number=0.0, ledge=0.0):
    """Six-sided basalt column, broken slantwise at the top; `ledge` = where the upper drum sits a little off the lower one.
    a = (along, 0/1 at the corners by turns, number, 1 = broken top)."""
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
        a += [(along[i], j % 2, number, flag[i]) for j in range(6)]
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

    def __init__(self, field, low, high, size, keep, seed, fixed=None, cell=0.045, full=0.650):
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


LIMIT = (0.085, 0.20)
LOOSE = []  # for the count: seams whose stones part in a pose
HOT = []  # glowing seams: (from, to, strength), axes of the drawing


def parting(rig):
    """How far two stones that share an edge drift apart there: the worst of the poses. Shy counts half, the glow is dark then."""
    poses = []
    for make, much in ((curious, 1.0), (step_, 1.0), (shy, 0.35)):
        st = Stand(rig)
        make(st)
        R, at_ = zip(*[st.world(n) for n in rig.names])
        poses.append((A(R), A(at_), much))
    joint = A([st.joint[n] for n in rig.names])

    def apart(q, wa, wb):
        out = 0
        for R, at_, much in poses:
            x = np.einsum("bij,bj->bi", R, q - joint) + at_
            out = max(out, much * np.linalg.norm((wa - wb) @ x))
        return out

    return apart


def plates(net, rig, share, heat, seed, gap=0.030, high=(0.0, 0.075), tex=None):
    """One stone per cell, and the glowing strips between them."""
    apart, weight = parting(rig), {q[0]: share(q[1]) for q in net.cells}
    rng = np.random.default_rng(seed)
    skins, shine, done = [], [], set()
    table, ends = {}, {}
    for i, middle, normal, x, y, ring, other in net.cells:
        for c, e in zip(ring, ring[1:] + ring[:1]):
            key = tuple(sorted((c, e)))
            if key not in table:  # main veins stay broad, side veins thin out or are cold: no honeycomb
                dice = rng.random()
                warm = float(heat((net.corners[c] + net.corners[e])[None] / 2, normal[None])[0])
                table[key] = warm * (0 if dice < 0.30 else 0.62 if dice < 0.55 else 1.05)
                for q in key:
                    ends.setdefault(q, []).append(table[key])
    ends = {q: min(1.0, float(np.sum(x)) / max(2.0, sum(y > 0.3 for y in x))) for q, x in ends.items()}  # a vein that ends, ends dim
    there = {q[0] for q in net.cells}
    for i, middle, normal, x, y, ring, other in net.cells:
        pts = net.corners[ring] - middle
        flat, z = pts @ np.stack([x, y], axis=1), pts @ normal
        long = np.linalg.norm(flat - np.roll(flat, -1, axis=0), axis=1)
        keep = long > 0.055  # very short edges melt away
        if keep.sum() < 3:
            continue
        nxt = np.roll(np.arange(len(ring)), -1)
        warm = A([min(table[tuple(sorted((ring[a], ring[b])))], 1) for a, b in zip(range(len(ring)), nxt)])
        flat, z, warm, rr, oo = flat[keep], z[keep], warm[keep], [r for r, q in zip(ring, keep) if q], [o for o, q in zip(other, keep) if q]
        n = len(flat)
        size = math.sqrt(abs(np.sum(flat[:, 0] * np.roll(flat[:, 1], -1) - flat[:, 1] * np.roll(flat[:, 0], -1))) / 2)
        by = (gap * (0.50 + 1.75 * warm**2)) * rng.uniform(0.85, 1.2, n)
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
        v[:, 1] = np.maximum(v[:, 1], 0)  # stands flat
        edge_heat = (warm + np.roll(warm, 1)) / 2
        number = rng.random()
        a = [(0, w_, number, 0) for w_ in edge_heat] + [(1, w_, number, 0) for w_ in edge_heat] + [(2, w_, number, 0) for w_ in edge_heat]
        f = []
        for r in (0, 1):
            f += [(r * n + j, r * n + (j + 1) % n, r * n + n + (j + 1) % n, r * n + n + j) for j in range(n)]
        f.append(tuple(range(2 * n, 3 * n)))
        if middle[1] < 0.40:  # a lifted foot is seen from below: these stones are closed
            f.append(tuple(range(n))[::-1])
        w = share(middle)
        skins.append(solid(v, f, a, w, rig, tex or plate_tex, 17))
        for j in range(n):
            e = (j + 1) % n
            if warm[j] < 0.33 or oo[j] not in there:
                continue
            c0, c1 = net.corners[rr[j]], net.corners[rr[e]]
            drift = max(apart(c, w, weight[oo[j]]) for c in (c0, c1))
            if abs(middle[0]) < 1.05 and middle[2] > 0.1 and middle[1] < (2.15 if middle[2] > 0.75 else 1.75):  # the throat folds like scales when the head comes up
                drift *= 3
            if drift > LIMIT[1]:  # the stones slide over each other here: a lit edge would hang in the air
                LOOSE.append(2)
                continue
            # light on the wall of the seam: bright below, dark red above
            out = 0.006 * unit(V(rim[e][1] - rim[j][1], rim[j][0] - rim[e][0]))
            lowq, highq = put(rim[[j, e]] + out, z[[j, e]] - 0.055), put(rim[[j, e]] + out, rise[[j, e]] + 0.005)
            g0, g1 = (min(1, 0.5 * warm[j] + 0.6 * ends[rr[q]], warm[j] + 0.12) for q in (j, e))
            shine.append(strip(A([lowq, highq]), [[glowing(g0 * 0.85), glowing(g1 * 0.85)], [RIM * g0 + DULL * (1 - g0), RIM * g1 + DULL * (1 - g1)]], w, rig, lowq.mean(axis=0) + x * out[0] * 99 + y * out[1] * 99))
            if warm[j] > 0.48 and drift < LIMIT[0]:  # the hot rim of the stone, fades out over the broken edge
                part = lambda q: put(rim[[j, e]] * (1 - q) + face[[j, e]] * q, rise[[j, e]] * (1 - q) + top[[j, e]] * q + 0.005)
                shine.append(strip(A([highq, part(0.75)]), [[RIM * g0 + DULL * (1 - g0), RIM * g1 + DULL * (1 - g1)], [COOL, COOL]], w, rig, middle + normal * 3))
            key = tuple(sorted((rr[j], rr[e])))
            if key in done:
                continue
            done.add(key)
            HOT.append((c0, c1, float(warm[j])))
            if drift > LIMIT[0]:  # only the walls of the stones glow, no strip between them
                LOOSE.append(1)
                continue
            along = unit(c1 - c0)
            across = np.cross(normal, along)
            half = by[j] + 0.012
            deep = -0.040 * normal
            mid = (c0 + c1) / 2 + normal * 0.25 * np.linalg.norm(c1 - c0) ** 2 * 0.5
            line, tint = [c0 - along * 0.01, mid, c1 + along * 0.01], [glowing(g0), glowing((g0 + g1) / 2 + 0.08), glowing(g1)]
            if np.linalg.norm(c1 - c0) < 0.24:
                line, tint = line[::2], tint[::2]
            cols = A([[c - across * half + deep, c + across * half + deep] for c in line])
            shine.append(strip(cols, tint, share((c0 + c1) / 2), rig, mid + normal))
    return skins, shine


SEAM, CORE, DULL, RIM, COOL = (hexa(c) for c in ("FF5A2E", "FF8A48", "4A1A16", "9A3420", "44282A"))
DARK, JAW = hexa("2B1D22"), hexa("331C1D")


def glowing(t):
    """Colour of a seam, 0 = almost cold .. 1 = hottest."""
    return A([np.interp(t, [0, 0.35, 0.75, 1.0], q) for q in zip(DULL, hexa("B8341C"), SEAM, CORE)])


def strip(rows, colors, w, rig, seen_from):
    """Row of quads; rows = (rows x 2 x 3)."""
    n = len(rows)
    v = rows.reshape(-1, 3)
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)]
    c = np.clip(A(colors), 0, 1)
    c = np.repeat(c, 2, axis=0) if c.ndim == 2 else c.reshape(-1, 3)
    p = m.part(at(v), f, c, np.repeat(w[None], len(v), axis=0), lit=False)
    q = p["v"][p["f"]].reshape(-1, 3, 3)
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (at(A(seen_from)) - q.mean(axis=1))).sum() < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return p


# Where it glows ------------------------------------------------------------------------------------------------------------------

JOINTS = [(ARM[1] + V(-0.1, 0, 0.05), 0.70, 0.95), (ARM[2] + V(0, 0.10, -0.02), 0.60, 1.0), (V(1.02, 2.18, 1.0), 0.62, 0.95), (LEG[1] + V(0, 0, 0.05), 0.62, 0.9), (LEG[2] + V(0, 0.05, 0), 0.46, 0.85), (V(0, 1.90, 1.34), 0.66, 1.0), (V(0, 1.22, -2.05), 0.66, 0.6)]
HEART = V(0, 2.2, 0.6)


def heat(p, n):
    """0 = cold seam, 1 = brightest. Strong at the joints and around the heart, cold on the outer stones, in connected veins."""
    q = both(p)
    near = np.max([much * (1 - step(np.linalg.norm(q - j, axis=1), r * 0.45, r * 1.15)) for j, r, much in JOINTS], axis=0)
    far = np.linalg.norm((p - HEART) * (0.8, 1, 0.75), axis=1)
    vein = h.noise(p, 1.15, 9, 2)
    body = (1 - step(far, 0.9, 2.3)) * step(vein, -0.02, 0.28) * 0.9
    lone = step(vein, 0.30, 0.50) * 0.7 * (p[:, 2] > -2.3)
    lone = lone * (1 - 0.7 * step(-n[:, 1], 0.5, 0.9))
    out = np.clip(np.maximum.reduce([near * step(h.noise(p, 1.6, 4, 2), -0.75, -0.15), body, lone]), 0, 1)
    nape = 1 - step(np.linalg.norm(p - V(0.1, 2.5, 1.25), axis=1), 0.55, 0.85)  # right above the eyes: nothing there may outshine them
    return np.minimum(out, 1 - 0.42 * nape)


# Paint -------------------------------------------------------------------------------------------------------------------------

TONES = [hexa(c) for c in ("332D36", "3D363D", "494047")]  # the black of the drawing, lifted so that it is still rock at night
WORN, FRESH, PIT = hexa("6A5C61"), hexa("7C6D70"), hexa("151118")


def light(p, n, reach=0.15):
    """Light of the glowing seams on a place: near, and only where the surface can see the seam."""
    q, n = back(p), back(n)
    out = np.zeros(len(q))
    segs = [(a, b, w) for a, b, w in HOT]
    a, b, w = (A([x[i] for x in segs]) for i in range(3))
    mid, half = (a + b) / 2, np.linalg.norm(b - a, axis=1) / 2
    order = np.lexsort((np.round(q[:, 0] / 0.4), np.round(q[:, 1] / 0.4), np.round(q[:, 2] / 0.4)))
    for piece in np.array_split(order, max(len(q) // 2500, 1)):
        x = q[piece]
        c = (x.min(axis=0) + x.max(axis=0)) / 2
        wide = np.linalg.norm(x - c, axis=1).max()
        near = np.linalg.norm(mid - c, axis=1) - half - wide < reach * 7
        if not near.any():
            continue
        a_, d_, w_ = a[near], (b - a)[near], w[near]
        u = np.clip(((x[:, None] - a_) * d_).sum(axis=2) / (d_**2).sum(axis=1), 0, 1)
        way = a_ + u[:, :, None] * d_ - x[:, None]
        far = np.linalg.norm(way, axis=2)
        sees = np.clip(0.55 + 0.75 * (way * n[piece][:, None]).sum(axis=2) / (far + 0.03), 0, 1)
        got = w_ * np.exp(-far / reach) * sees
        wide_ = (w_ * np.exp(-far / (reach * 2.6)) * sees * half[near] * 4).sum(axis=1)
        out[piece] = got.max(axis=1) + 0.15 * (got.sum(axis=1) - got.max(axis=1)) + 0.12 * np.minimum(wide_, 1.6)
    # the ember bed lights the feet of the columns
    x, y, z = q.T
    e = (x / 1.35) ** 2 + ((z - 0.45) / 0.95) ** 2
    ground = 3.06 - 0.42 * e
    rim = np.minimum(np.abs(np.abs(x) - 0.60), np.minimum(np.abs(z - 0.88), np.abs(z - 0.02)))
    bed = np.exp(-np.clip(y - ground, 0, 9) / 0.46) * (1 - step(e, 0.95, 1.5)) * step(y - ground, -0.35, -0.10) * (0.25 + 0.75 * np.exp(-rim / 0.16)) * (1 - step(np.abs(n[:, 1]), 0.45, 0.85))
    return np.clip(np.maximum(out, bed), 0, 1)


def grain(p, c, much=1.0, pits=0.7):
    """Basalt: calm, a little lighter and darker in broad patches, few small pits."""
    broad = h.noise(p, 1.7, 31, 2)
    c = c * (1 + 0.13 * broad * much)[:, None]
    fine = h.noise(p, 26, 7, 2)
    c = c * (1 + 0.055 * fine * much)[:, None]
    f1, _, who = h.cells(p, 8.5, 12)
    return lay(c, PIT, (1 - step(f1, 0.10, 0.15)) * (who > 0.86) * (broad > -0.1) * pits)


def tone(number):
    x = np.clip(number, 0, 0.999)[:, None]
    return np.where(x < 0.42, TONES[0], np.where(x < 0.78, TONES[1], TONES[2]))


def plate_tex(p, n, a):
    level, warm, number, _ = a.T
    c = grain(p, tone(number))
    up = np.clip(back(n)[:, 1], -1, 1)
    chip = h.noise(p, 5.5, 3, 2)
    bevel = step(level, 0.97, 1.0) * (1 - step(level, 1.995, 2.0))
    c = lay(c, c * 1.18 + (WORN - c) * 0.5, bevel * (0.62 + 0.30 * np.clip(up, -0.6, 1)) * (0.75 + 0.25 * step(chip, -0.1, 0.05)))
    hair = h.cells(p, 1.15, 77)[1]  # a hair crack on a few of the stones
    c = lay(c, PIT, (1 - step(hair, 0.006, 0.014)) * (number > 0.62) * (level > 1.99) * 0.65)
    c = lay(c, PIT * 1.15, 1 - step(level, 0.35, 0.95))
    return c


def column_tex(p, n, a):
    t, corner, number, top = a.T
    c = grain(p, tone((number * 3.7) % 1) * 0.97, 1.0, 0)
    chip = h.noise(p, 6.5, 5, 2)
    rim = np.minimum(corner, 1 - corner)
    side = top < 0.01
    c = lay(c, WORN, (1 - step(rim + 0.05 * chip, 0.045, 0.060)) * side * step(chip, -0.45, -0.3) * 0.62)  # worn long edges
    joint = np.abs((t * 2.6 + number * 7 + 0.02 * chip) % 1 - 0.5)
    c = lay(c, PIT, (1 - step(joint, 0.026, 0.070)) * side * (t < 0.93) * (t > 0.12) * 0.8)  # cooling joints
    c = lay(c, c * 1.15, step(t, 0.55, 0.95) * side * 0.6)
    c = lay(c, lay(np.tile(FRESH * 0.92, (len(p), 1)), WORN * 0.85, step(chip, 0.10, 0.18) * 0.8), step(top, 0.02, 0.06))  # broken top
    return c


def stone_tex(p, n, a):
    """Knuckles and brows: worn smooth, lighter on the back."""
    t, number, _, _ = a.T
    c = grain(p, lay(tone((number * 5.3) % 1), TONES[2], np.full(len(p), 0.5)))
    chip = h.noise(p, 6, 9, 2)
    up = back(n)[:, 1]
    return lay(c, WORN, step(up + 0.35 * chip, 0.42, 0.50) * 0.72)


def under_tex(p, n, a):
    """What shows between the stones: soot, with dull cracks where the columns stand."""
    q = back(p)
    c = grain(p, np.tile(PIT * 0.95, (len(p), 1)), 0.6)
    crack = h.cells(p, 4.2, 21)[1]
    place = (1 - step((q[:, 0] / 1.3) ** 2 + ((q[:, 2] - 0.45) / 0.95) ** 2, 0.8, 1.1)) * step(q[:, 1], 2.5, 2.7)
    place = np.maximum(place, np.max([1 - step(np.linalg.norm(both(q) - j, axis=1), r * 0.8, r * 1.3) for j, r, _ in JOINTS + [(ARM[0], 0.7, 1)]], axis=0))  # where the stones part in a pose
    c = lay(c, PIT * 2.1, step(crack, 0.05, 0.09) * place * 0.8)
    return lay(c, hexa("A8341C"), (1 - step(crack, 0.015, 0.05)) * place)


_seen = {}


def with_light(paint_all):
    def run(all_, faces, share):
        c, p, n = paint_all(all_, faces, share)
        _seen["light"] = light(p, n)
        return c, p, n

    return run


def shaded(c, n, open_, lit, strength=0.75, cool=(0.20, 0.17, 0.30), warm=(1.05, 1.02, 0.97)):
    """As hero.shaded, but the light of the seams comes after the contact shade: a wall beside a seam is bright, not dark."""
    c = _plain_shaded(c, n, open_, lit, strength, cool, warm)
    g = _seen["light"][:, None]
    return np.clip(c + hexa("B02A16") * np.clip(g * 1.1, 0, 1) * 0.50 + hexa("FF6A2C") * np.clip(g - 0.34, 0, 1) * 0.85, 0, 1)


_plain_shaded = h.shaded


def bake(all_, size, path):
    plain = h.unwrap, h.paint_all, h.shaded
    sm.DENSITY["of"] = sm.density
    h.unwrap, h.paint_all, h.shaded = (lambda a, s_, *_: sm.roomy_unwrap(a, s_, 1.6)), with_light(h.paint_all), shaded
    out = h.bake(all_, size, path, 0.45, 0.60)
    h.unwrap, h.paint_all, h.shaded = plain
    return out


# Parts -------------------------------------------------------------------------------------------------------------------------


def body_size(p, n):
    """How broad the stones are: slabs on shoulders, forearms and back, small ones at the joints and along the tail."""
    q = both(p)
    size = np.full(len(p), 0.56)
    near = np.min([np.linalg.norm(q - j, axis=1) / r for j, r, _ in JOINTS], axis=0)
    size *= 1 - 0.30 * (1 - step(near, 0.45, 0.95))
    size *= 1 + 0.22 * step(p[:, 1], 2.0, 2.5) * (np.abs(p[:, 0]) > 0.5)
    size *= 1 - 0.30 * step(-p[:, 2], 2.0, 3.0)
    size *= 1 + 0.25 * step(-n[:, 1], 0.5, 0.9)  # underneath, few
    return size


def body_keep(p, n):
    skull = np.linalg.norm((p - hd(0, 0.0, -0.1)) / (0.56, 0.52, 0.56), axis=1) < 0.88
    sole = (p[:, 1] < 0.07) & (n[:, 1] < -0.8)
    crown = ((p[:, 0] / 1.18) ** 2 + ((p[:, 2] - 0.45) / 0.78) ** 2 < 1) & (n[:, 1] > 0.75)
    q = both(p)
    under_fingers = (q[:, 0] > 1.05) & (p[:, 2] > FIST[2] + 0.20) & (p[:, 1] < 0.56)
    return ~(skull | sole | crown | under_fingers)


# The first stone of each side is left out: there lie the slabs with the slits. No stone lies on the middle line of the front: the two halves of the head meet in one crooked seam from the brow to the blunt tip.
# That is the closed mouth of the text. A plate on the middle line reads as a nose, a joint across it as a mouth.
HEAD_SITES = [(0, 0.54, -0.35), (-0.03, -0.46, -0.20),
              (0.22, 0.45, 0.12), (-0.18, 0.50, 0.00), (0.10, 0.06, 0.70), (-0.08, 0.20, 0.58), (0.17, -0.26, 0.88), (-0.16, -0.08, 0.78), (0.16, -0.58, 0.80), (-0.16, -0.40, 0.92),
              (0.18, -0.68, 0.36), (-0.17, -0.70, 0.62), (0.18, -0.62, 0.02), (-0.18, -0.64, 0.16)]
HEAD_SIDE = [(0.30, 0.19, 0.44), (0.50, 0.34, 0.02), (0.56, 0.08, 0.02), (0.50, 0.12, -0.36), (0.44, -0.22, 0.34), (0.36, -0.44, 0.60), (0.46, -0.46, 0.14), (0.50, -0.26, -0.16)]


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
            if e < 0.40 or (z > 0.9 and abs(x) < 0.7):
                tops.append((base, base + d * tall, thick, crown_of(x, z)))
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
    return skins, tops


def ember_bed(rig):
    """Hot ground between the feet of the columns: a few red gaps at rest, a glowing ring when the crown opens."""
    rows, rays = 3, 14
    v, c, f = [], [], []
    for i in range(rows + 1):
        for j in range(rays):
            q, e = j / rays * math.tau, i / rows
            x, z = 1.20 * e * math.cos(q), 0.45 + 0.80 * e * math.sin(q)
            y = np.linspace(3.4, 2.0, 141)
            d = body_field(np.stack([y * 0 + x, y, y * 0 + z], axis=1))
            v.append(V(x, y[int(np.argmax(d < 0))] + 0.015, z))
            edge = min(abs(abs(x) - 0.60), abs(z - 0.88), abs(z - 0.02)) if e < 1 else 1
            c.append(glowing(float(np.clip(1.0 - edge / 0.55, 0.15, 1))))
    for i in range(rows):
        for j in range(rays):
            e = (j + 1) % rays
            f.append((i * rays + j, i * rays + e, (i + 1) * rays + e, (i + 1) * rays + j))
    w = np.concatenate([rig.only(1, **{"chest": 0.3, crown_of(q[0], q[2]): 0.7}) for q in v])
    p = m.part(at(A(v)), f, c, w, lit=False)
    q = p["v"][p["f"]]
    if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 2].sum() < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return p


def warm_feet(rig, tops):
    """Light of the ember bed on the feet of the columns, so that the crown does not go out at night: thin sleeves that fade upwards."""
    out = []
    for base, top, r, bone in tops:
        t = unit(top - base)
        x = unit(np.cross(t, V(0.3, 0.1, 1.0)))
        y = np.cross(x, t)
        q = np.arange(7) / 6 * math.tau + math.pi / 6
        ring = (np.cos(q)[:, None] * x + np.sin(q)[:, None] * y) * (r + 0.006)
        line = np.linspace(0, 1.0, 101)
        foot = [line[int(np.argmax(body_field(base + o + line[:, None] * t) > -0.07))] for o in ring]  # every corner down to the stones
        for j in range(6):
            n = unit(ring[j] + ring[j + 1])
            low = [[base + t * foot[e] + ring[e], base + t * min(foot[e] + 0.32, np.linalg.norm(top - base) * 0.80) + ring[e]] for e in (j, j + 1)]
            out.append(strip(A([[low[0][0], low[1][0]], [low[0][1], low[1][1]]]), [RIM * 0.92, DARK], rig.only(1, **{bone: 1})[0], rig, base + n * 9))
    return out


def jaw_light(rig, face):
    """The glow of the throat on the underside of the jaw: thin skins over the lowest stones of the head, fading upwards. So the head has an edge at night."""
    out = []
    for p in face:
        v, tri = back(p["v"]), p["f"]
        q = (v - HEAD) @ NOD
        for f in tri:
            n = np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])
            if np.linalg.norm(n) < 0.006:
                continue
            n, mid = unit(n), q[f].mean(axis=0)
            way = unit(v[f].mean(axis=0) - hd(0, -0.1, 0.2))
            if n @ way < 0.35 or n[1] > 0.1 or v[f][:, 1].min() > 1.02 or mid[2] < 0.0 or p["a"][f][:, 0].min() < 0.5:
                continue
            much = 1 - step(v[f][:, 1], 0.84, 1.14)
            tint = A([DARK * 0.72 * (1 - x) + JAW * x for x in much])
            part = m.part(at(v[f] + n * 0.005), [(0, 1, 2)], tint, rig.only(3, head=1), lit=False)
            g = part["v"][part["f"][0]]
            if np.cross(g[1] - g[0], g[2] - g[0]) @ at(n) < 0:
                part["f"], part["n"] = part["f"][:, ::-1], -part["n"]
            out.append(part)
    return out


def fingers(rig):
    """Three folded stones of clearly different widths, leaning forward over their knuckles: a foot of rock, not a human fist."""
    out = []
    for side in (1, -1):
        f, end = V(side, 1, 1), "l" if side > 0 else "r"
        for j, (k0, k1, k2, w) in enumerate(FINGERS):
            seed = 200 + j + 10 * (side < 0)
            dice = np.random.default_rng(seed)
            high, far, yaw = dice.uniform(-0.03, 0.05), dice.uniform(-0.03, 0.03), dice.uniform(-0.03, 0.03)
            k1 = k1 + V(yaw * 0.5, high, far)
            k2 = k2 + V(yaw, 0, far * 0.7)
            across = V(1, dice.uniform(-0.12, 0.12), dice.uniform(-0.12, 0.12))
            out.append(block((k0 + V(0, 0.02, -0.16)) * f, (k1 + V(0, 0.03, 0.03)) * f, across * f, (w, w + 0.004), (0.16, 0.145), {f"hand_{end}": 0.5, f"fingers_{end}": 0.5}, rig, stone_tex, seed, 0.3, 0.20, True))
            out.append(block((k1 + V(0, 0.05 - high * 0.4, -0.02)) * f, k2 * f, across * f, (w + 0.004, w - 0.014), (0.145, 0.125), {f"fingers_{end}": 1}, rig, stone_tex, seed + 50, 0.3, 0.16, True))
    return out


def eyes(rig):
    """Four narrow slits of ember, two on each side, the lower one short and far out: the joints between flat slabs.
    They fall outwards (calm, not angry) and lie on the upper side of the wedge, because a player looks down at this low head.
    Two slabs of a side are brows, each slides over the slit below it."""
    skins, shine = [], []
    for side in (1, -1):
        f, end = V(side, 1, 1), "l" if side > 0 else "r"
        here, n, along, up = eye_frame(side)
        put = lambda a, u, o: here + along * a + up * u + n * o
        # (inner end, outer end, half heights there, bone, how far it stands out)
        for number, (i0, i1, h0, h1, lid, top) in enumerate((
            ((-0.215, 0.119), (0.235, 0.107), 0.053, 0.039, "lid", 0.068),
            ((-0.010, -0.014), (0.245, -0.072), 0.034, 0.026, "lido", 0.050),
            ((-0.190, -0.070), (0.005, -0.095), 0.082, 0.050, None, 0.032),
            ((-0.160, -0.190), (0.245, -0.222), 0.052, 0.050, None, 0.040),
        )):
            seed = 300 + number + 5 * (side < 0)
            skins.append(block(put(*i0, top - 0.10), put(*i1, top - 0.13), n, (0.10, 0.10), (h0, h1), {f"{lid}_{end}" if lid else "head": 1}, rig, stone_tex, seed, 0.25, 0.10))
        for (a0, u0), (a1, u1), half, points in (((-0.175, 0.046), (0.185, 0.036), 0.025, 7), ((0.020, -0.074), (0.228, -0.139), 0.020, 6)):  # the lower one short, far out, falling more
            x = np.linspace(0, 1, points)
            go = unit(V(a1 - a0, u1 - u0))
            rows = []
            for q, w in zip(x, half * np.sin(np.pi * np.clip(x * 0.94 + 0.03, 0, 1)) ** 0.55):
                a, u = a0 + (a1 - a0) * q, u0 + (u1 - u0) * q
                rows.append([put(a + go[1] * w, u - go[0] * w, 0.007 - 0.083 * a), put(a - go[1] * w, u + go[0] * w, 0.007 - 0.083 * a)])
            shine.append(strip(A(rows), [EYE_RIM] + [EYE] * (points - 2) + [EYE_RIM], rig.only(1, head=1)[0], rig, here + n * 2))
    return skins, shine


EYE, EYE_RIM = hexa("FFC07A"), hexa("FF6A34")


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


# Poses -------------------------------------------------------------------------------------------------------------------------

T = np.diag([-1.0, 1, -1])  # drawing -> Roblox
FEET = {**{f"hand_{e}": ARM[2] * (f, 1, 1) for e, f in (("l", 1), ("r", -1))}, **{f"foot_{e}": LEG[2] * (f, 1, 1) for e, f in (("l", 1), ("r", -1))}}


class Stand:
    """Puts the animal into a pose in axes of the drawing: turns are added to the parent, hands and feet go where they are told."""

    def __init__(self, rig):
        self.rig, self.joint = rig, {n: back(rig.joint[i][None])[0] for i, n in enumerate(rig.names)}
        self.up = {n: rig.names[rig.parent[i]] if rig.parent[i] >= 0 else None for i, n in enumerate(rig.names)}
        self.own, self.move, self.lift = {}, {}, V(0, 0, 0)

    def world(self, name):
        """Turn and place of a joint."""
        own, up = self.own.get(name, np.eye(3)), self.up[name]
        if up is None:
            return own, self.joint[name] + self.lift
        R, p = self.world(up)
        return R @ own, p + R @ (self.joint[name] - self.joint[up] + self.move.get(name, V(0, 0, 0)))

    def set(self, name, x=0, y=0, z=0, world=False):
        """Degrees: x = front up, y = front to its left, z = top to its left (falls over to +x)."""
        R = turn((0, 1, 0), y) @ turn((1, 0, 0), -x) @ turn((0, 0, 1), -z)
        self.own[name] = self.world(self.up[name])[0].T @ R if world else R

    def reach(self, upper, lower, end, goal, pole, flat=None):
        """Two-part limb: its end joint goes to `goal`, the middle joint leans towards `pole`; `flat` = world turn of hand or foot."""
        j = self.joint
        R, start = self.world(self.up[upper])
        start = self.world(upper)[1]
        a, b = np.linalg.norm(j[lower] - j[upper]), np.linalg.norm(j[end] - j[lower])
        way = goal - start
        far = np.linalg.norm(way)
        if far > (a + b) * 0.998:
            print("  TOO FAR", upper, round(float(far), 3), "of", round(float(a + b), 3))
            far = (a + b) * 0.998
        way = unit(way)
        pole = unit(pole - way * (pole @ way))
        angle = math.acos(max(min((a * a + far * far - b * b) / (2 * a * far), 1), -1))
        middle = start + (way * math.cos(angle) + pole * math.sin(angle)) * a
        stop = start + way * far
        rest_way = unit(j[end] - j[upper])
        rest_pole = j[lower] - j[upper]
        rest_pole = unit(rest_pole - rest_way * (rest_pole @ rest_way))

        def frame(d, e):
            d = unit(d)
            e = unit(e - d * (e @ d))
            return np.stack([d, e, np.cross(d, e)], axis=1)

        side, rest_side = np.cross(way, pole), np.cross(rest_way, rest_pole)
        W1 = frame(middle - start, side) @ frame(j[lower] - j[upper], rest_side).T
        W2 = frame(stop - middle, side) @ frame(j[end] - j[lower], rest_side).T
        self.own[upper] = R.T @ W1
        self.own[lower] = W1.T @ W2
        self.own[end] = W2.T @ (np.eye(3) if flat is None else flat)

    def angles(self):
        return {n: m.angles(T @ R @ T) for n, R in self.own.items()}

    def moves(self, grow):
        return {n: [round(float(q), 3) + 0.0 for q in T @ x * grow] for n, x in self.move.items()}


POLE = {"arm": V(0.75, -0.1, -0.45), "leg": V(0.55, 0.1, 0.85)}


def limbs(st, hands=None, feet=None, hand_turn=None, foot_turn=None, arm_pole=None, leg_pole=None):
    for end, f in (("l", 1), ("r", -1)):
        f = V(f, 1, 1)
        get = lambda table, other: (table or {}).get(end, other)
        st.reach(f"shoulder_{end}", f"forearm_{end}", f"hand_{end}", ARM[2] * f + get(hands, V(0, 0, 0)), (POLE["arm"] if arm_pole is None else arm_pole) * f, get(hand_turn, None))
        st.reach(f"thigh_{end}", f"shank_{end}", f"foot_{end}", LEG[2] * f + get(feet, V(0, 0, 0)), (POLE["leg"] if leg_pole is None else leg_pole) * f, get(foot_turn, None))


def curious(st):
    """The body stays where it is. The head comes up and tilts, the crown opens, one hand is being set down beside something small."""
    st.lift = V(-0.05, 0.14, 0)
    st.set("chest", x=5, z=-2)
    st.set("neck", x=16, y=8)
    st.set("head", x=10, y=12, z=13)
    st.set("crown_l", z=13)
    st.set("crown_r", z=-13)
    st.set("crown_f", x=-13)
    st.set("crown_b", x=12)
    st.move["crown_m"] = V(0, 0.16, 0)
    for n in ("lid_l", "lid_r"):
        st.set(n, x=3)
    st.set("club_1", y=10)
    st.set("club_2", y=16)
    st.set("club_3", y=18, x=-6)
    limbs(st, hands={"l": V(0.02, 0.34, 0.82)}, hand_turn={"l": turn((1, 0, 0), -8)})
    st.set("fingers_l", x=22)


def shy(st):
    """He is not afraid, he closes: body down, head under the crown, arms before it, tail round the side, columns sunk into the back. A heap of stones."""
    st.lift = V(0, -0.58, -0.05)
    st.set("chest", x=-3)
    st.set("neck", x=10)
    st.set("head", x=-10)
    st.move["head"] = V(0, 0.08, -0.26)
    st.move["crown_m"] = V(0, -0.98, 0.03)
    st.move["crown_f"] = V(0, -0.42, -0.12)
    st.move["crown_b"] = V(0, -0.58, 0.14)
    st.move["crown_l"], st.move["crown_r"] = V(-0.08, -0.42, 0), V(0.08, -0.42, 0)
    st.set("crown_l", z=10)
    st.set("crown_r", z=-10)
    for n in ("lid_l", "lid_r", "lido_l", "lido_r"):
        st.set(n, x=-4.5 if n[3] == "_" else -3.5)
    st.set("club_1", y=-26, x=-18)
    st.set("club_2", y=-44, x=-13)
    st.set("club_3", y=-48, x=-6)
    limbs(st, hands={"l": V(-0.42, 0, 0.30), "r": V(0.42, 0, 0.16)}, hand_turn={"l": turn((0, 1, 0), -28), "r": turn((0, 1, 0), 28)}, arm_pole=V(0.62, 0.25, 0.75), leg_pole=V(0.9, 0.2, 0.7))


def step_(st):
    """Amble: both limbs of the left side go, both of the right side carry. The fist is put down first, the weight comes after."""
    st.lift = V(-0.10, 0.03, 0.05)
    st.set("body", y=-3, z=-3)
    st.set("chest", y=-4, z=-1)
    st.set("neck", y=4, x=-3)
    st.set("head", y=3, z=3)
    st.set("club_1", y=8)
    st.set("club_2", y=10)
    st.set("club_3", y=8)
    limbs(st, hands={"l": V(-0.04, 0.24, 0.46), "r": V(-0.02, 0, -0.42)}, feet={"l": V(0.0, 0.16, 0.44), "r": V(0, 0.07, -0.30)},
          hand_turn={"l": turn((1, 0, 0), -6)}, foot_turn={"l": turn((1, 0, 0), -10), "r": turn((1, 0, 0), 16)})
    st.set("fingers_l", x=10)


MESHES = ("skin", "glow_skin", "eyes_skin")
DIM = {"shy": 0.12}  # share of the colour of the glow mesh that is left in a pose


def write_rig(folder, rig, total, size, grow):
    """`rig` in axes of the drawing. Same format as world/rigs/solmellow.json."""
    table, moves, lift = {"rest": {}}, {}, {"rest": [0, 0, 0]}
    for name, make in (("curious", curious), ("shy", shy), ("step", step_)):
        st = Stand(rig)
        make(st)
        table[name] = {b: q for b, q in st.angles().items() if max(abs(x) for x in q) > 0.05}
        lift[name] = [round(float(q), 3) + 0.0 for q in T @ st.lift * grow]
        if st.move:
            moves[name] = st.moves(grow)
    low = A([0, 0, json.loads((folder / "scale.json").read_text())[0]])
    out = {
        "name": ID, "height": HEIGHT, "triangles": total,
        "axes": json.loads((m.ROOT / "world/rigs/solmellow.json").read_text())["axes"],
        "meshes": [f"{ID}_{q}" for q in MESHES],
        "bones": {n: {"parent": rig.names[rig.parent[i]] if rig.parent[i] >= 0 else None, "joint": [round(float(x), 3) + 0.0 for x in m.TURN @ ((rig.joint[i] - low) * grow)], "for": rig.why[i]} for i, n in enumerate(rig.names)},
        "poses": table, "root_move": lift, "moves": moves,
        "dim": DIM,
        "notes": "dim: share of the colour of razkorn_glow_skin that is left in a pose, the eyes (razkorn_eyes_skin) keep theirs. He never blinks, so `blink` is empty. Tail bones are called club_, upper arms shoulder_, so that the idle sway for tail/arm does not move planted fists.",
        "size": size,
        "blink": {},
    }
    (folder / f"{ID}_rig.json").write_text(json.dumps(out, indent=1))
    data = [json.loads((folder / f"{ID}_{q}.json").read_text()) for q in MESHES]
    for pose, turns in table.items():
        v = np.concatenate([m.posed(d, turns, lift[pose], moves.get(pose))[0] for d in data])
        feet = m.posed(data[0], turns, lift[pose], moves.get(pose))[0]
        names = [b["name"] for b in data[0]["bones"]]
        lead = A([row[0][0] - 1 for row in data[0]["w"]])
        under = {n: round(float(feet[lead == names.index(n)][:, 1].min()), 2) for n in ("fingers_l", "fingers_r", "foot_l", "foot_r", "club_3", "head", "body")}
        deep = {names[x]: round(float(feet[lead == x][:, 1].min()), 3) for x in set(lead.astype(int)) if feet[lead == x][:, 1].min() < -0.001}
        print("POSE", pose, "under ground", deep, "low", round(float(v[:, 1].min()), 3), "size", (v.max(axis=0) - v.min(axis=0)).round(2), under)


def build(folder, size=1024, paint=True):
    k.reset()
    rig = m.Rig(bones())
    grey = lambda q, n: np.full((len(q), 3), 0.5)
    body = m.skin(rig, blender(body_field, DEEP), 1560, grey, ((-2.8, -2.0, -0.2), (2.8, 4.3, 3.4)), None, 0.055, 0.20)
    skull = m.skin(rig, blender(head_field, DEEP * 0.9), 300, grey, ((-0.9, -3.2, 0.6), (0.9, -1.2, 2.5)), None, 0.035, 0.05)
    skull["w"] = rig.only(len(skull["v"]), head=1)
    for p in (body, skull):
        p["tex"], p["a"] = under_tex, np.zeros((len(p["v"]), 4))
    share = sharer(rig, body)
    HOT.clear()
    net = Net(body_field, V(-2.8, -0.1, -4.3), V(2.8, 3.4, 2.2), body_size, body_keep, 11)
    stones, seams = plates(net, rig, share, heat, 5)
    sites = [hd(*q) for q in HEAD_SITES] + [hd(x * f, y, z) for x, y, z in HEAD_SIDE for f in (1, -1)]
    head_net = Net(head_field, V(-0.9, 0.6, 1.2), V(0.9, 2.5, 3.2), lambda p, n: np.full(len(p), 0.3), lambda p, n: np.ones(len(p), bool), 3, sites, 0.03)
    first = len(HEAD_SITES)
    head_net.cells = [q for q in head_net.cells if q[0] not in (first, first + 1)]
    face, _ = plates(head_net, rig, lambda p: rig.only(1, head=1)[0], lambda p, n: np.zeros(len(p)), 8, 0.020, (0.0, 0.03))
    for _, _, _, _, _, ring, _ in head_net.cells:
        for c, e in zip(ring, ring[1:] + ring[:1]):
            q = (head_net.corners[[c, e]] - HEAD) @ NOD
            if c < e and np.abs(q[:, 0]).max() < 0.10 and q[:, 2].min() > 0.25:
                HOT.append((head_net.corners[c], head_net.corners[e], 0.42))
    eye_skin, eye_glow = eyes(rig)
    pillars, tops = crown(rig)
    groups = {"under": [body], "skull": [skull], "plates": stones, "face": face, "columns": pillars, "fingers": fingers(rig), "brows": eye_skin}
    shine = {"seams": seams, "jaw": jaw_light(rig, face), "bed": [ember_bed(rig)], "feet": warm_feet(rig, tops)}
    print("PARTING", {q: LOOSE.count(q) for q in (1, 2)}, "of", len(HOT))
    finish(folder, rig, groups, shine, eye_glow, size, paint)


ROOM = {"under": 0.45, "skull": 0.5, "plates": 1.0, "face": 1.5, "columns": 0.95, "fingers": 1.3, "brows": 1.6}


def finish(folder, rig, groups, shine, slits, size, paint):
    count = lambda ps: sum(len(p["f"]) for p in ps)
    print("PARTS", {n: (len(ps), count(ps)) for n, ps in {**groups, **shine, "eyes": slits}.items()})
    for n, ps in groups.items():
        for p in ps:
            p["room"] = ROOM[n]
    all_, glow = h.whole([p for ps in groups.values() for p in ps]), h.whole([p for ps in shine.values() for p in ps])
    eyes_ = h.whole(slits)
    if paint:
        uv, colors = bake(all_, size, folder / f"{ID}_skin.png")
    low, high = all_["v"][:, 2].min(), all_["v"][:, 2].max()
    grow = HEIGHT / (high - low)
    for q in (all_["v"], glow["v"], eyes_["v"], rig.joint):
        q -= (0, 0, low)
        q *= grow
    extent = all_["v"].max(axis=0) - all_["v"].min(axis=0)
    total = len(all_["f"]) + len(glow["f"]) + len(eyes_["f"])
    info = {"species": ID, "height": HEIGHT, "triangles": total, "size": [round(float(extent[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    if paint:
        h.export(folder, f"{ID}_skin", all_, uv, colors, rig, {**info, "material": "SmoothPlastic"})
    else:
        (folder / f"{ID}_skin.json").write_text(json.dumps(m.to_json(f"{ID}_skin", all_, rig, info), separators=(",", ":")))
    for name, mesh in (("glow_skin", glow), ("eyes_skin", eyes_)):
        (folder / f"{ID}_{name}.json").write_text(json.dumps(m.to_json(f"{ID}_{name}", mesh, rig, {**info, "material": "Neon"}), separators=(",", ":")))
    (folder / "scale.json").write_text(json.dumps([float(low), float(grow)]))
    write_rig(folder, m.Rig(bones()), total, info["size"], float(grow))
    print("BUILT", info, "points", len(all_["v"]), "+", len(glow["v"]), "skin", len(all_["f"]), "glow", len(glow["f"]), "eyes", len(eyes_["f"]), "bones", len(rig.names), "grow", round(float(grow), 4), "low", round(float(low), 3))


if __name__ == "__main__":
    words = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(words[0])
    out.mkdir(parents=True, exist_ok=True)
    if "rig" in words:  # only the poses anew
        info = json.loads((out / f"{ID}_skin.json").read_text())["info"]
        write_rig(out, m.Rig(bones()), info["triangles"], info["size"], json.loads((out / "scale.json").read_text())[1])
    else:
        build(out, paint="form" not in words)
