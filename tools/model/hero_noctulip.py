"""Noctulip as a hero piece, after docs/konzept-art/noctulip.png and tools/concept/species/noctulip.py.

  blender -b --factory-startup --python tools/model/hero_noctulip.py -- OUT_DIR [form]

Departures from the drawing (after the outline checks, so that the drawing can follow):
  - lobes broad, round and cupped like a tulip, each of another length (the two lower ones longest); closed they roll over each other to a clean bud; the green tips are small and round
  - the stiff lashes are a soft fringe: fewer, short, curved backwards along the lobes, each broad and flat where it grows out of the edge
  - the stalk is longer; at rest the flower nods and looks slightly down, when it opens the stalk straightens and lifts the head; shy it bows and turns the bud aside
  - eight short blunt leaf scars, bent down, instead of eleven thorns
  - the five eyes are larger and stand on short stalks around the heart instead of outside at the cup, so that one sees a face from the front; each has a lid; the irises belong to the glow mesh
  - the heart is larger and rounder, the ground around it is lit instead of dark
  - seven small light drops between the eyes; the other light spots are painted, as is the light of the heart on the lobes
  - shy the uppermost lobe lifts its end a little and one eye looks out of the slit

All measures are those of the drawing (x sideways, y up, z to the front; +x = its own left); K brings them to 2.5 studs at the end.
The flower is modelled as the closed bud of `shy`: five lobes on one egg, rolled over each other in a spiral. `rest` and `curious` open it by turning four bones per lobe.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_solmellow as sm
import kit as k
import meadow_animals_a as m
from hero_solmellow import at, back, loft, spline
from species import cone, cut, step, su, sx

V = lambda *q: np.array(q, float)
A = np.array
unit, hexa = m.unit, m.hexa
ID, HEIGHT, K = "noctulip", 2.5, 1.0678
OUT, INN, STEM, ROOT, GLOW = (hexa(q) for q in ("4B3050", "8C5B86", "3D5A3E", "8A6A3C", "CFE88A"))
BEAD, SHINE = hexa("18131C"), hexa("E9F2C8")
HEART, CRACK = hexa("B2D262"), hexa("789A3C")  # the light of the drawing, one step darker

# Lines of the drawing ----------------------------------------------------------------------------------------------------------

STALK = {"rest": [(0, 0.38, -0.06), (0.05, 0.90, -0.33), (0.05, 1.40, -0.44), (0.01, 1.81, -0.26), (0, 1.90, 0.0)],
         "curious": [(0, 0.38, -0.06), (0.03, 0.98, -0.20), (0.04, 1.62, -0.24), (0.02, 2.08, -0.08), (0, 2.20, 0.18)],
         "shy": [(0, 0.38, -0.06), (-0.10, 0.86, -0.36), (-0.12, 1.36, -0.50), (0.05, 1.68, -0.32), (0.18, 1.54, -0.04)],  # bowed, turned to one side
         "step": [(0, 0.38, -0.06), (0.17, 0.86, -0.34), (0.27, 1.34, -0.44), (0.20, 1.76, -0.20), (0.10, 1.84, 0.10)]}
AXIS = {"rest": unit(V(0, 0.03, 1)), "curious": unit(V(0.05, 0.10, 1)), "shy": unit(V(0.50, -0.48, 0.75)), "step": unit(V(-0.30, -0.12, 1))}
ROLL = {"curious": 9}  # the flower tilts its head
HEAD = V(0, 1.90, 0.04)
AX = AXIS["rest"]


def frame(axis):
    x = unit(np.cross(V(0, 1, 0), axis))
    return np.stack([x, np.cross(axis, x), axis], axis=1)


X, Y, _ = frame(AX).T
LONG = (0.965, 1.01, 1.035, 1.03, 1.0)  # how far up the egg each lobe reaches; the two lower ones are the longest
BROAD = (0.98, 1.0, 1.02, 1.04, 0.98)
BUILT = 0.0  # the lobes are modelled closed
OPENS = {"rest": (0.33, 0.41, 0.45, 0.44, 0.41), "curious": (0.90, 0.88, 0.93, 0.90, 0.88), "shy": (0, 0, 0, 0, 0), "step": (0.33, 0.39, 0.43, 0.42, 0.39)}
HINGES = (0.04, 0.30, 0.54, 0.77)  # the four joints along a lobe
PARTS = ("", "_mid", "_far", "_tip")
EGG = spline([(0.15, 0.0, 0), (0.37, 0.13, 0), (0.465, 0.33, 0), (0.44, 0.54, 0), (0.33, 0.73, 0), (0.17, 0.855, 0), (0.015, 0.90, 0)], 400)
WALK = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(EGG, axis=0), axis=1))])
ray = lambda degrees: X * math.sin(math.radians(degrees)) + Y * math.cos(math.radians(degrees))
turn_of = lambda i: 72 * i + 4


GRID = np.linspace(0, 1, 201)
LINES = {}


def profile(s, op, long):
    """Middle line of a lobe: distance from the axis and height over the cup. Bud (0) and open flower (1) are the two lines of the drawing, in between the curvature is mixed."""
    if (op, long) not in LINES:
        q = np.linspace(-0.0025, 1.0025, 202)
        r0, z0 = (np.interp(np.clip(q, -1, 2) * long * WALK[-1] / 1.03, WALK, EGG[:, n]) for n in (0, 1))
        r1 = 0.16 + long * 0.90 * (np.sin(0.45 + 0.95 * q) - math.sin(0.45)) * 1.25 + 0.05 * q
        z1 = long * (0.62 * np.sin(np.pi * np.clip(q * 0.62, 0, 1)) - 0.16 * np.maximum(q, 0) ** 2.5)
        way = [(np.arctan2(np.diff(r), np.diff(z)), np.hypot(np.diff(r), np.diff(z))) for r, z in ((r0, z0), (r1, z1))]
        turn_, far = (way[0][n] + (way[1][n] - way[0][n]) * op for n in (0, 1))
        LINES[op, long] = 0.15 + np.cumsum(np.sin(turn_) * far), np.cumsum(np.cos(turn_) * far)
    return tuple(np.interp(s, GRID, line) for line in LINES[op, long])


def half_angle(s, x, i):
    """How far a lobe reaches round the bud, in radians: broad at the belly, a round end."""
    round_ = np.sqrt(np.clip(1 - (np.clip(s - 0.66, 0, 1) / 0.344) ** 3.2, 0, 1))
    wave = 1 + 0.045 * np.sin(s * 13 + i * 2.3 + np.sign(x)) * np.abs(x)
    return 1.06 * BROAD[i] * round_ * wave * (0.72 + 0.28 * step(s, 0.05, 0.35)) + 0.004


def lobe_at(x, s, inner, i):
    """Point of lobe i as it is modelled; x = -1..1 across, s = 0..1 along, inner = 1 on the side of the light."""
    x, s, inner = (np.asarray(q, float) for q in (x, s, inner))
    r, z = profile(s, BUILT, LONG[i])
    (r0, z0), (r1, z1) = profile(s - 0.01, BUILT, LONG[i]), profile(s + 0.01, BUILT, LONG[i])
    dr, dz = r1 - r0, z1 - z0
    far = np.maximum(np.hypot(dr, dz), 1e-6)
    dr, dz = dr / far, dz / far
    thick = 0.026 * np.sqrt(np.clip(1 - x * x, 0, 1)) * (1 - 0.5 * s) + 0.004
    fold = np.exp(-((x / 0.15) ** 2)) + 0.8 * np.exp(-(((np.abs(x) - 0.42 * np.sin(np.pi * s)) / 0.15) ** 2)) * step(s, 0.15, 0.3)
    layer = 0.044 * x * step(s, 0.0, 0.25)  # one edge lies over its neighbour, the other one under it
    push = np.where(inner > 0.5, -1, 1) * thick + 0.008 * fold * np.sin(np.pi * s) + layer
    r, z = np.maximum(r + push * dz, 0.004), z - push * dr
    t = math.radians(turn_of(i)) + x * half_angle(s, x, i)
    return HEAD + np.outer(np.sin(t) * r, X) + np.outer(np.cos(t) * r, Y) + np.outer(z, AX)


# Bones -------------------------------------------------------------------------------------------------------------------------


def root_lines():
    """The six root feet exactly as the drawing throws them: (curve, radii, side roots, name)."""
    rng = np.random.default_rng(12)
    thorns = [rng.uniform(0.09, 0.15) for _ in range(11)]
    rows = []
    for i in range(6):
        t = 2 * math.pi * i / 6 + 0.3 + rng.uniform(-0.15, 0.15)
        o, q = V(math.sin(t), 0, math.cos(t)), V(math.cos(t), 0, -math.sin(t))
        long, w = rng.uniform(0.74, 0.92), rng.uniform(-0.16, 0.16)
        pts = [V(0, 0.34, -0.08) + o * 0.12, V(0, 0.42, -0.08) + o * 0.34 + q * w * 0.3, V(0, 0.14, -0.08) + o * 0.58 + q * w, V(0, 0.05, -0.08) + o * long + q * w * 0.4]
        c = spline(pts, 9)
        r = np.interp(np.linspace(0, 1, 9), [0, 0.35, 0.7, 1], [0.140, 0.116, 0.080, 0.022])
        side = []
        for sd in (-1, 1):
            e = c[6] + (q * sd * 0.9 + o * (0.75 if sd > 0 else 0.45)) * (0.29 if sd > 0 else 0.24)
            e[1] = 0.03
            side.append(e)
        rows.append((c, r, side, (5, 2, 4, 6, 3, 1)[i], o))
    return rows, thorns


ROOTS, THORNS = root_lines()
STEPS = (0.10, 0.36, 0.64, 0.90)  # joints along the stalk
LINE = spline(STALK["rest"], 60)


def stalk_point(pose, t):
    return spline(STALK[pose], 201)[int(round(t * 200))]


def hinge(i, j):
    r, z = profile(HINGES[j], BUILT, LONG[i])
    return HEAD + ray(turn_of(i)) * r + AX * z


EYE_R = 0.104
eye_foot = lambda i: HEAD + ray(turn_of(i) + 36) * 0.17 + AX * 0.10
eye_at = lambda i: HEAD + ray(turn_of(i) + 36) * (0.335 if i != 2 else 0.385) + AX * (0.50 + 0.02 * math.sin(i * 2.4) + (0.05 if i == 2 else 0))
eye_out = lambda i: unit(AX + ray(turn_of(i) + 36) * 0.20)
thread_foot = lambda j: HEAD + ray(turn_of(j)) * 0.13 + AX * 0.08


def bones():
    rows = [("body", None, V(0, 0.45, -0.08), "root: glides level above the roots", [(V(0, 0.28, -0.08), V(0, 0.46, -0.08), 0.20, 0.17)])]
    for n in range(1, 7):
        c = next(q for q in ROOTS if q[3] == n)[0]
        rows.append((f"root_{n}", "body", c[2], f"root foot {n}", [(c[2], c[5], 0.11, 0.08)]))
        rows.append((f"root_{n}_low", f"root_{n}", c[5], "its lower half", [(c[5], c[8], 0.08, 0.03)]))
    for j in range(3):
        rows.append((f"neck_{j + 1}", "body" if j == 0 else f"neck_{j}", stalk_point("rest", STEPS[j]), ("neck, lowest third", "neck, middle", "neck, upper bend")[j]))
    rows.append(("head", "neck_3", stalk_point("rest", STEPS[3]), "cup with the light and the five eye points"))
    for i in range(5):
        rows += [(f"lobe_{i + 1}{tail}", f"lobe_{i + 1}{PARTS[j - 1]}" if j else "head", hinge(i, j), (f"lobe {i + 1} (1 = top, then towards its own left and round), opens the bud", "middle of the lobe, bends", "upper part of the lobe, bends", "end of the lobe, curls")[j]) for j, tail in enumerate(PARTS)]
    for i in range(5):
        rows += [(f"eye_{i + 1}", "head", eye_foot(i), f"stalk of eye point {i + 1}, folds in with the bud"), (f"lid_{i + 1}", f"eye_{i + 1}", eye_at(i), f"lid of eye point {i + 1}")]
    for j in range(5):
        rows.append((f"thread_{j + 1}", "head", thread_foot(j), "two threads with lights, fold in with the bud"))
    return [(n, up, at(p), why, [(at(a), at(b), ra, rb) for a, b, ra, rb in (limbs[0] if limbs else [])]) for n, up, p, why, *limbs in rows]


def along(rig, t, knots, names, soft):
    """Weights that pass from bone to bone along a line."""
    t = np.asarray(t, float)
    w = np.zeros((len(t), len(rig.names)))
    over = [np.ones(len(t))] + [step(t, q - soft, q + soft) for q in knots] + [np.zeros(len(t))]
    for j, name in enumerate(names):
        w[:, rig.names.index(name)] += over[j] - over[j + 1] if j + 1 < len(names) else over[j]
    return w / w.sum(axis=1, keepdims=True)


def stalk_share(rig):
    def share(v):
        d = np.linalg.norm(back(A(v))[:, None] - LINE[None], axis=2)
        return along(rig, d.argmin(axis=1) / 59, STEPS, ("body", "neck_1", "neck_2", "neck_3", "head"), 0.13)

    return share


lobe_share = lambda rig, s, i: along(rig, s, HINGES[1:], [f"lobe_{i + 1}{tail}" for tail in PARTS], 0.15)


# Parts -------------------------------------------------------------------------------------------------------------------------


def root_field(p):
    w = back(p)
    d = sm.ball(w, (0, 0.36, -0.08), (0.23, 0.20, 0.23))
    for c, r, side, _, o in ROOTS:
        leg = sm.strand(w, c, r, 0.03)
        end = unit((c[8] - c[7]) * (1, 0.3, 1))
        leg = su(0.02, leg, cone(w, c[8] - end * 0.02, c[8] + end * 0.11 - V(0, 0.018, 0), 0.030, 0.008))
        for e in side:
            leg = su(0.03, leg, cone(w, c[6] * (1, 0.8, 1), e, 0.058, 0.014))
        d = su(0.07, d, leg)
    return sx(0.008, d, -w[:, 1])


def root_detail(p):
    w = back(p)
    return np.clip(0.85 * (1 - step(w[:, 1], 0.08, 0.18)) + 0.10, 0, 1)


def roots(rig):
    grey = lambda q, n: np.full((len(q), 3), 0.5)
    p = m.skin(rig, root_field, 900, grey, ((-1.1, -1.1, -0.1), (1.1, 1.1, 0.8)), root_detail, 0.030, 0.085, even=False)
    p["tex"], p["a"] = root_tex, np.zeros((len(p["v"]), 4))
    return p


def stalk(rig):
    parts = []
    ribs = lambda t, j: 1 + (0.085 if j % 2 else -0.05) * (1 - step(t, 0.70, 0.92))
    p, _ = loft(STALK["rest"], [0.18, 0.125, 0.112, 0.125, 0.15], [0.18, 0.125, 0.112, 0.125, 0.15], V(0, 1, 0.2), 16, 14, stalk_share(rig), rig, stalk_tex, 70, ribs)
    parts.append(p)
    c = spline(STALK["rest"], 40)
    for i, (j, turn_, size) in enumerate(((7, 0.3, 1.25), (11, 3.3, 1.1), (15, 1.9, 1.2), (18, 5.1, 1.0), (22, 0.1, 1.15), (26, 3.0, 1.05), (29, 4.3, 0.95), (32, 1.2, 1.0))):  # blunt scars of old leaves, bent down
        t = unit(c[j + 1] - c[j])
        g = V(math.cos(turn_), 0, math.sin(turn_))
        g = unit(g - t * (g @ t))
        q = c[j] + g * 0.085
        w = stalk_share(rig)(at(q)[None])
        p, _ = loft([q + t * 0.05 * size, q + g * 0.054 * size + t * 0.012, q + g * 0.095 * size - t * 0.060 * size], A([0.030, 0.050, 0.024]) * size, A([0.020, 0.036, 0.020]) * size, g, 4, 5, lambda v, w=w: np.repeat(w, len(v), axis=0), rig, thorn_tex, number=i)
        parts.append(p)
    return parts


def sheaths(rig):
    """Two leaves at the foot of the stalk."""
    parts = []
    for n, (s, long, tw) in enumerate(((-1, 0.62, 0.5), (1, 0.48, -0.9))):
        d, p = V(s * math.cos(tw), 0, math.sin(tw)), V(0, 0.42, -0.08)
        pts = [p + d * 0.08, p + d * 0.24 + V(0, long * 0.58, 0), p + d * 0.46 + V(0, long * 1.02, 0), p + d * 0.66 + V(0, long * 1.05, 0), p + d * 0.84 + V(0, long * 0.74, 0)]
        keel = lambda t, j: (1, 1, 0.55, 1, 1, 1, 1.25, 1)[j]  # a groove above, a keel below
        q, _ = loft(pts, [0.10, 0.155, 0.150, 0.095, 0.010], [0.050, 0.036, 0.032, 0.024, 0.005], -d + V(0, 0.6, 0), 7, 8, {"body": 1}, rig, sheath_tex, mod=keel, number=n)
        parts.append(q)
    return parts


CUP = math.radians(0)


def cup(rig):
    pts = [HEAD - AX * 0.20 + Y * -0.02, HEAD - AX * 0.08, HEAD + AX * 0.04, HEAD + AX * 0.13, HEAD + AX * 0.17]
    five = lambda t, j: 1 + 0.16 * math.cos(math.tau * 5 * j / 15 + CUP) * t
    p, _ = loft(pts, [0.12, 0.215, 0.255, 0.290, 0.20], [0.12, 0.215, 0.255, 0.290, 0.20], Y, 8, 15, {"head": 1}, rig, cup_tex, mod=five)
    return p


ACROSS = A([-1, -0.80, -0.56, -0.34, -0.16, 0, 0.16, 0.34, 0.56, 0.80, 1])
ALONG = A([0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.69, 0.78, 0.86, 0.92, 0.97, 0.998])


def lobes(rig):
    parts = []
    for i in range(5):
        x = np.concatenate([ACROSS, ACROSS[::-1]])
        inner = np.repeat([0.0, 1.0], len(ACROSS))
        rim = len(x)
        v, a = [], []
        for s in ALONG:
            v.append(lobe_at(x, np.full(rim, s), inner, i))
            a.append(np.stack([x, np.full(rim, s), inner, np.full(rim, i)], axis=1))
        v, a = np.concatenate(v), np.concatenate(a)
        f = [(r * rim + j, r * rim + (j + 1) % rim, (r + 1) * rim + (j + 1) % rim, (r + 1) * rim + j) for r in range(len(ALONG) - 1) for j in range(rim)]
        p = m.part(at(v), f, OUT, lobe_share(rig, a[:, 1], i))
        mid = rim * 5 + 5  # outer side, middle
        if p["n"][mid] @ at(ray(turn_of(i))) < 0:
            p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
        p["a"], p["tex"] = a, lobe_tex
        p["lit"] = a[:, 2] < 0.5  # the inside has its own painted light; the baked shadow is that of the closed bud
        parts.append(p)
        e = lobe_at([0, 0, 0], [0.90, 0.985, 0.86], [0, 0, 0], i)
        d = unit(e[1] - e[0])
        o = unit(np.cross(d, np.cross(AX + ray(turn_of(i)) * 0.8, d)))
        size = (0.56, 0.38, 0.44, 0.40, 0.38)[i]
        q, _ = loft([e[2] - o * 0.012, e[1] - d * 0.02, e[1] + d * 0.035 * size, e[1] + (d * 0.075 + o * 0.016) * size], A([0.024, 0.060, 0.058, 0.030]) * size, A([0.012, 0.036, 0.042, 0.026]) * size, o, 6, 7, {f"lobe_{i + 1}_tip": 1}, rig, hook_tex, number=i)
        parts.append(q)
        for side in (-1, 1):
            parts.append(lashes(rig, i, side))
    return parts


FRINGE = {-1: ((0.80,), (0.80,), (0.70, 0.84), (0.72, 0.85), (0.78,)), 1: ((0.74, 0.86), (0.78,), (0.68, 0.82), (0.70, 0.83), (0.76,))}


def lashes(rig, i, side):
    """Soft fringe along one rim: short curved hairs that bend backwards and lie along the outside of the lobe."""
    v, f, w, a = [], [], [], []
    for j, s in enumerate(FRINGE[side][i]):
        s = s + 0.012 * math.sin(i * 3 + side)
        row = np.searchsorted(ALONG, s) - 1
        part_ = (s - ALONG[row]) / (ALONG[row + 1] - ALONG[row])
        on_edge = lambda x, side_: ((1 - part_) * lobe_at([x], ALONG[row : row + 1], [side_], i) + part_ * lobe_at([x], ALONG[row + 1 : row + 2], [side_], i))[0]
        deep_ = (on_edge(side * 0.80, 0) + on_edge(side * 0.80, 1)) / 2  # inside the lobe: here the hair begins as a point
        rim, foot = ((1 - part_) * a_ + part_ * b_ for a_, b_ in (lobe_at([x, x], ALONG[row : row + 2], [0, 0], i) for x in (side, side * 0.8)))  # on the built edge, so that the root sits in it
        before, after = lobe_at([side, side], [s - 0.04, s + 0.04], [0, 0], i)
        go = unit(after - before)
        out = unit(rim - foot)
        out = unit(out - go * (out @ go))
        away = np.cross(go, out)
        away = unit(away * np.sign(away @ (foot - HEAD - AX * 0.40)))  # to the outer side of the lobe
        long = (0.17, 0.13, 0.19, 0.15)[(j + i) % 4]
        fat = (0.0135, 0.0115, 0.0140)[(j + 2 * i) % 3]
        curve = lambda q: out * 0.78 * math.sin(1.5 * q) + away * (-0.12 if side > 0 else 0.02) * q - go * (0.05 * q + 0.50 * q * q)
        line_ = [deep_, rim - out * 0.004] + [rim + curve(q) * long for q in (0.28, 0.56, 0.80, 1.0)]
        b = len(v)
        for n, c in enumerate(line_):
            thin, high = ((0.15, 0.1), (2.3, 0.55), (1.25, 1.1), (1.0, 1.1), (0.72, 0.8), (0.30, 0.35))[n]  # broad and flat where it leaves the rim
            v += [c - go * fat * thin, c + go * fat * thin, c + away * fat * high * 1.7]
        for n in range(5):
            for q in range(3):
                e = (q + 1) % 3
                f.append((b + 3 * n + q, b + 3 * n + e, b + 3 * n + 3 + e, b + 3 * n + 3 + q))
        f.append((b + 15, b + 16, b + 17))
        a += [(n / 5, 0, 0, i) for n in range(6) for _ in range(3)]
        w.append(np.repeat((1 - part_) * lobe_share(rig, ALONG[row : row + 1], i) + part_ * lobe_share(rig, ALONG[row + 1 : row + 2], i), 18, axis=0))  # moves exactly like the edge it grows on
    p = m.part(at(A(v)), f, OUT, np.concatenate(w))
    q = p["f"][0]
    if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ (p["v"][q].mean(axis=0) - p["v"][:6].mean(axis=0)) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["a"], p["tex"] = A(a, float), lash_tex
    return p


def lid(rig, bone, *about, **more):
    """Upper lid: m.visor with a dark rim and one soft change of tone."""
    p = m.visor(rig, bone, *about, **more)
    across = more["across"] + 1
    p["a"] = A([(row, -1 + 2 * j / (across - 1), 0, 0) for row in range(len(p["v"]) // across) for j in range(across)], float)
    p["tex"] = lid_tex
    c = A(about[0])
    p["v"][:across] = c + (p["v"][:across] - c) * (1.004 / (more["bulge"] * 0.965))  # the rim is thick and lies on the ball
    p["lit"] = np.zeros_like(p["lit"])  # no baked shadow: open, the lid lies against the cup and would keep a ragged dark patch
    return p


IRIS = []


def cut(p, low, high):
    """Takes the faces between two points of the list out of a part and gives them back as a part that glows."""
    f = np.asarray(p["f"])
    mine = ((f >= low) & (f < high)).all(axis=1)
    print("IRIS", int(mine.sum()))
    q = {key: (np.array(x[low:high]) if isinstance(x, np.ndarray) and len(x) == len(p["v"]) else x) for key, x in p.items()}
    q["f"], p["f"] = f[mine] - low, f[~mine]
    q["c"] = np.concatenate([mix(hexa("7FA93A"), hexa("A9D054"), 0.5 - 0.5 * np.sin(np.arange(20) / 20 * math.tau))] * 2)  # lighter below, where the heart shines up
    q["lit"] = False
    return q


def eyes(rig):
    """Calm eyes on short stalks around the heart, a lid over the upper third."""
    parts = []
    for i in range(5):
        q, out, foot, bone = eye_at(i), eye_out(i), eye_foot(i), f"eye_{i + 1}"
        side = ray(turn_of(i) + 36)
        p, _ = loft([foot - side * 0.02 - AX * 0.03, (foot + q) / 2 + side * 0.035, q - out * 0.078, q - out * 0.034], [0.046, 0.042, 0.090, EYE_R * 1.07], [0.046, 0.042, 0.090, EYE_R * 1.07], Y, 6, 10, {bone: 1}, rig, socket_tex, number=i, dome=0)
        parts.append(p)
        ball = m.eye(rig, bone, at(q), EYE_R, at(out), hexa("ECFF9C"), pupil=(33, 33), wide=55, sides=20, up=at(Y), rim=tuple(BEAD), glint=False)
        IRIS.append(cut(ball[0], 21, 61))  # the iris glows by itself, or it goes dull at night
        ball[0]["room"] = 2.6  # a sharp edge for the pupil
        parts += ball
        parts.append(glint(rig, q, out, bone))
        parts.append(lid(rig, f"lid_{i + 1}", at(q), EYE_R, at(out), 31, 188, PALE * 0.98, INN * 0.62, up=at(Y), across=12, rows=6, bulge=1.13, reach=89))
    return parts


def glint(rig, q, out, bone):
    """One small light, always on the upper side of the bead."""
    up = unit(V(0, 1, 0) - out * out[1])
    way = unit(out + up * 0.30 + np.cross(up, out) * 0.24)
    x, y = unit(np.cross(up, way)), unit(np.cross(way, np.cross(up, way)))
    g = [q + unit(way + x * math.cos(t) * 0.17 + y * math.sin(t) * 0.19) * EYE_R * 1.02 for t in (j / 12 * math.tau for j in range(12))]
    p = m.part(at(A(g)), [tuple(range(12))], SHINE, rig.only(12, **{bone: 1}), [at(way)] * 12, lit=False)
    f = p["f"][0]
    if np.cross(p["v"][f[1]] - p["v"][f[0]], p["v"][f[2]] - p["v"][f[0]]) @ at(way) < 0:
        p["f"] = p["f"][:, ::-1]
    return p


CORE = HEAD + AX * 0.25


def heart_field(p):
    w = back(p)
    d = []
    for i in range(5):
        d.append(sm.ball(w, CORE + ray(72 * i + 40) * 0.096 + AX * 0.02, 0.122 if i != 2 else 0.134))
    body = su(0.045, *d, cone(w, CORE, CORE + AX * 0.17 + Y * 0.02, 0.10, 0.060))
    return body + 0.016 * np.exp(-((np.min([seam_gap(w - CORE, i) for i in range(5)], axis=0) / 0.018) ** 2))


def heart(rig):
    """Five swollen chambers; the dark seams between them lie on top as ribbons of their own."""
    grey = lambda q, n: np.full((len(q), 3), 0.5)
    low, high = at(CORE) - 0.36, at(CORE) + 0.36
    q = m.skin(rig, heart_field, 600, grey, (low, high), None, 0.014, 0.05, even=False)
    q["w"] = rig.only(len(q["v"]), head=1)
    w = back(q["v"]) - CORE
    deep = np.min([seam_gap(w, i) for i in range(5)], axis=0)
    q["c"] = mix(mix(CRACK, HEART * 0.86, step(deep, 0.006, 0.040)), HEART * 1.10, step(deep, 0.045, 0.085))
    q["lit"] = False
    return [seam_ribbon(rig, i) for i in range(5)], [q]


swing_ = lambda z, i: 0.20 * np.sin(z * 22 + 1.3 + i * 1.9) + 0.09 * np.sin(z * 47 + i)


def seam_gap(w, i):
    z = w @ AX
    t = np.arctan2(w @ X, w @ Y) - math.radians(72 * i + 76) - swing_(z, i)
    return np.hypot(w @ X, w @ Y) * np.abs(np.sin(np.clip((t + np.pi) % math.tau - np.pi, -1.5, 1.5)))


def seam_ribbon(rig, i, count=10):
    """From the apex down one furrow of the heart."""
    v, f = [], []
    for j in range(count):
        down = math.radians(14 + 118 * j / (count - 1))
        z = 0.16 * math.cos(down)
        wide = 0.0135 * math.sin(math.pi * (0.12 + 0.80 * j / (count - 1))) ** 0.6 * (1.25 if (i + j) % 3 else 0.8)
        t = math.radians(72 * i + 76) + swing_(z, i)
        side = X * math.cos(t) - Y * math.sin(t)
        way = (X * math.sin(t) + Y * math.cos(t)) * math.sin(down) + AX * math.cos(down)
        for s in (-1, 0, 1):
            a, b = 0.0, 0.4
            for _ in range(18):  # where the ray leaves the heart
                mid = (a + b) / 2
                a, b = (mid, b) if heart_field(at((CORE + way * mid + side * s * wide)[None]))[0] < 0 else (a, mid)
            v.append(CORE + way * (a + (0.022 if s == 0 else 0.010)) + side * s * wide)
        if j:
            for s in (0, 1):
                b = 3 * j + s
                f.append((b - 3, b - 2, b + 1, b))
    p = m.part(at(A(v)), f, STEM * 0.5, rig.only(len(v), head=1))
    if p["n"][3 * 4 + 1] @ (p["v"][3 * 4 + 1] - at(CORE)) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return p


def sphere(rig, c, r, share, color, sides=6, rings=3):
    v = [c + V(0, r, 0)] + [c + r * V(math.sin(b) * math.cos(a), math.cos(b), math.sin(b) * math.sin(a)) for b in (math.pi * (j + 1) / (rings + 1) for j in range(rings)) for a in (math.tau * i / sides for i in range(sides))] + [c - V(0, r, 0)]
    f = [(0, 1 + (i + 1) % sides, 1 + i) for i in range(sides)]
    f += [(1 + j * sides + i, 1 + j * sides + (i + 1) % sides, 1 + (j + 1) * sides + (i + 1) % sides, 1 + (j + 1) * sides + i) for j in range(rings - 1) for i in range(sides)]
    f += [(len(v) - 1, 1 + (rings - 1) * sides + i, 1 + (rings - 1) * sides + (i + 1) % sides) for i in range(sides)]
    p = m.part(at(A(v)), f, color, rig.only(len(v), **share), [at(unit(q - c)) for q in v], lit=False)
    q = p["f"][0]
    if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ p["n"][0] < 0:
        p["f"] = p["f"][:, ::-1]
    return p


def threads(rig):
    """Two stamens per lobe, between the eyes, each with a drop of light; the stalk runs into the drop."""
    lines, lights = [], []
    for i in range(7):
        j = (0, 1, 2, 2, 3, 3, 4)[i]
        o = ray(turn_of(j) + (0, 3, -10, 10, -10, 10, -3)[i])
        high, wide = ((0.56, 0.31), (0.50, 0.27))[i % 2]
        p0, p3 = HEAD + o * 0.16 + AX * 0.12, HEAD + o * wide + AX * high
        mid = (p0 * 0.45 + p3 * 0.55) + o * 0.045
        share = {f"thread_{j + 1}": 1}
        p, _ = loft([p0, mid, p3], [0.024, 0.018, 0.016], [0.024, 0.018, 0.016], V(0, 1, 0.1), 5, 5, share, rig, thread_tex, number=i)
        lines.append(p)
        lights.append(drop(rig, p3, unit(p3 - mid), 0.030 if i % 2 == 0 else 0.026, share))
    return lines, lights


def drop(rig, c, way, r, share, sides=10):
    """Drop of light, narrow where the stalk enters."""
    u = unit(np.cross(way, V(1, 0.2, 0)))
    w = np.cross(way, u)
    rows = ((-1.25, 0.42), (-0.55, 0.80), (0.15, 1.0), (0.70, 0.74))
    v = [c + way * r * z + (u * math.cos(q) + w * math.sin(q)) * r * b for z, b in rows for q in (math.tau * n / sides for n in range(sides))] + [c + way * r, c - way * r * 1.35]
    f = [(i * sides + n, i * sides + (n + 1) % sides, (i + 1) * sides + (n + 1) % sides, (i + 1) * sides + n) for i in range(3) for n in range(sides)]
    f += [(3 * sides + n, 3 * sides + (n + 1) % sides, 4 * sides) for n in range(sides)] + [((n + 1) % sides, n, 4 * sides + 1) for n in range(sides)]
    p = m.part(at(A(v)), f, HEART * 0.72, rig.only(len(v), **share), [at(unit(q - c)) for q in v], lit=False)
    q = p["f"][0]
    if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ p["n"][0] < 0:
        p["f"] = p["f"][:, ::-1]
    return p


SPOTS = ((-0.46, 0.46, 1.0), (0.44, 0.60, 1.1), (-0.16, 0.72, 0.75), (0.30, 0.80, 0.6))  # painted light organs: across, along, size


# Paint -------------------------------------------------------------------------------------------------------------------------

DARK, PALE, MOSS, DUST = hexa("2E1B34"), hexa("B184AC"), hexa("587A4A"), hexa("A98A54")


def mix(a, b, share):
    share = np.clip(np.asarray(share, float), 0, 1)[:, None]
    return np.asarray(a, float) * (1 - share) + np.asarray(b, float) * share


def line(d, half, soft=0.35):
    """1 on a line of half width `half`, clear edge."""
    return 1 - step(np.abs(d), half * (1 - soft), half * (1 + soft))


def root_tex(p, n, a):
    """Green knot, ochre bark with long furrows, violet creeping ends; clear edges between them."""
    w = back(p)
    flat_ = np.hypot(w[:, 0], w[:, 2] + 0.08)
    turn_ = np.arctan2(w[:, 0], w[:, 2] + 0.08)
    near = A([h.dash(w, c[2], c[8]) for c, *_ in ROOTS])
    who = near.argmin(axis=0)
    o = A([q[4] for q in ROOTS])[who]
    side = o[:, 2] * w[:, 0] - o[:, 0] * (w[:, 2] + 0.08)  # across the root
    wave = 0.030 * np.sin(turn_ * 9 + 1) + 0.016 * np.sin(turn_ * 23)
    furrow = line(((side + 0.010 * np.sin(flat_ * 17 + who)) / 0.046 + 0.5 * np.sin(who * 3)) % 1 - 0.5, 0.11) * step(w[:, 1], 0.03, 0.09)
    c = mix(ROOT * 0.86, DUST, step(n[:, 2], 0.15, 0.55))
    c = mix(c, ROOT * 0.50, furrow * 0.85)
    c = mix(c, mix(STEM * 0.95, MOSS, step(n[:, 2], 0.35, 0.75)) * (1 - 0.28 * furrow[:, None]), step(w[:, 1] + wave, 0.335, 0.350))
    c = mix(c, STEM * 0.55, line(w[:, 1] + wave - 0.338, 0.008) * 0.8)
    toe = flat_ + 0.04 * np.sin(side * 60 + who * 2) - 0.28 * (w[:, 1] - 0.05)
    c = mix(c, mix(OUT * 0.95, INN * 0.95, step(n[:, 2], 0.25, 0.7)), step(toe, 0.665, 0.680))
    return mix(c, DARK, line(toe - 0.668, 0.008) * 0.8)


def stalk_tex(p, n, a):
    """Seven ribs, brown in the grooves, small lights between them."""
    t, turn_ = a[:, 0], np.arctan2(a[:, 2], a[:, 1])
    rib = np.cos(7 * turn_)  # +1 on a groove side, -1 on a rib
    c = mix(STEM * 0.80, MOSS, step(-rib, -0.1, 0.6))
    c = mix(c, ROOT * 0.85, line(rib - 1, 0.16) * 0.9)
    c = mix(c, c * 0.72, step(t, 0.45, 0.95) * 0.6)
    cell, place = np.floor(t * 21), (t * 21) % 1 - 0.5
    pick = h._hash(np.stack([cell, np.round(turn_ / math.tau * 7), cell * 0], axis=1).astype(np.int64), 5)
    off = ((turn_ / math.tau * 7) + 0.5) % 1 - 0.5
    dot = np.hypot(place * 1.0, off * 1.15) / (0.24 + 0.10 * pick)
    c = mix(c, STEM * 0.5, (1 - step(dot, 1.25, 1.4)) * (pick > 0.66))
    c = mix(c, hexa("E4F6A0"), (1 - step(dot, 0.85, 1.10)) * (pick > 0.66))
    return mix(c, OUT, step(t + 0.02 * np.cos(7 * turn_), 0.90, 0.915))


def sheath_tex(p, n, a):
    t, across, up = a[:, 0], a[:, 1], a[:, 2]
    c = mix(STEM * 0.78, MOSS, step(-up, -0.1, 0.5) * 0.75)
    c = mix(c, ROOT * 0.95, line(across, 0.055 * 1.2) * (1 - step(t, 0.72, 0.9)) * (up < 0))
    veins = line((t * 7 - np.abs(across) * 1.5) % 1 - 0.5, 0.055)
    c = mix(c, c * 0.72, veins * 0.8)
    c = mix(c, DUST, step(np.abs(across), 0.93, 0.965) * 0.55)
    return mix(c, OUT, step(t, 0.86, 0.875))


def hook_tex(p, n, a):
    return mix(mix(STEM * 0.9, MOSS, step(a[:, 2], -0.1, 0.5)), hexa("7F9E5C"), step(a[:, 0], 0.66, 0.69))


def thorn_tex(p, n, a):
    return mix(mix(ROOT * 0.75, DUST, step(n[:, 2], 0.0, 0.5)), ROOT * 0.35, step(a[:, 0], 0.72, 0.76))


def cup_tex(p, n, a):
    """Dark bowl, ribs running up to a green brim; black throat under the heart."""
    t, turn_ = a[:, 0], np.arctan2(a[:, 2], a[:, 1])
    c = mix(OUT * 0.85, OUT * 1.45, line(((turn_ / math.tau * 15) % 1) - 0.5, 0.13) * 0.8)
    c = mix(c, mix(STEM * 0.9, MOSS, 0.5 + 0.5 * np.cos(turn_ * 15)), step(t + 0.05 * np.cos(turn_ * 10), 0.60, 0.62) * (1 - step(t, 0.86, 0.88)))
    return mix(c, mix(INN * 0.9, hexa("9DB84E"), 0.45 + 0.0 * t), step(t, 0.80, 0.82))


def veins_of(x, s):
    """Middle vein, two that swing out, finer ones branching off."""
    ax = np.abs(x)
    swing = 0.42 * np.sin(np.pi * np.clip(s, 0, 1))
    big = np.maximum(line(x, 0.050 * (1.25 - s)), line(ax - swing, 0.042 * (1.2 - 0.6 * s)))
    fine = line((s * 7.5 - np.abs(ax - swing) * 1.9) % 1 - 0.5, 0.060) * step(np.abs(ax - swing), 0.03, 0.10)
    return big, fine


def lobe_tex(p, n, a):
    """Leather: outside dark with a light net, inside violet that pales towards the rim, with dark veins and the green light of the heart at the foot."""
    x, s, inner = a[:, 0], a[:, 1], a[:, 2]
    i = np.round(a[:, 3])
    ax = np.abs(x)
    big, fine = veins_of(x, s)
    # inside
    field = mix(INN * 0.95, INN * 1.20, step(s + 0.10 * np.sin(x * 5 + i), 0.34, 0.37))
    field = mix(field, PALE, step(s + 0.10 * np.cos(x * 4.2 + i * 2), 0.68, 0.71) * 0.85)
    field = mix(field, INN * 0.62, step(ax, 0.84, 1.0) * 0.9)
    field = mix(field, OUT * 0.80, np.maximum(big, fine * 0.45) * step(s, 0.10, 0.16) * (1 - step(s, 0.90, 0.95)))
    light = (1 - step(s, 0.14, 0.86)) * (0.70 + 0.30 * (1 - ax)) * (1 - 0.5 * np.maximum(big, fine * 0.5))  # the light of the heart runs out over the lobe
    field = mix(field * (0.80 + 0.20 * step(s, 0.1, 0.5))[:, None], hexa("E2FF7C"), light)
    # outside
    back_ = mix(OUT * 0.82, OUT * 1.22, step(s + 0.08 * np.sin(x * 6 + i * 3), 0.40, 0.43))
    back_ = mix(back_, INN * 0.95, np.maximum(big, fine * 0.8) * step(s, 0.12, 0.2))
    back_ = mix(back_, mix(STEM * 0.9, MOSS, 1 - ax), 1 - step(s + 0.05 * ax, 0.15, 0.17))
    for j, (sx_, ss, size) in enumerate(SPOTS):  # painted organs with a dark ring
        cx, cs = sx_ * np.where(i % 2 > 0, -1, 1) + 0.06 * np.sin(i * 7 + j), ss + 0.03 * np.sin(i * 5 + j * 3)
        d = np.hypot((x - cx) * 0.38, (s - cs) * 0.72) / (0.036 * size)
        field = mix(field, OUT * 0.8, 1 - step(d, 1.10, 1.42))
        field = mix(field, mix(hexa("E6FA9C"), hexa("CFEC7C"), step(d, 0.3, 0.9)), 1 - step(d, 0.84, 1.10))
    c = np.where((inner > 0.5)[:, None], field, back_)
    return mix(c, mix(STEM * 0.9, MOSS, 1 - ax), step(s - 0.10 * ax, 0.930, 0.940))


def lid_tex(p, n, a):
    """Skin of the lobes: a pale lip with a seam behind it, fine veins that run back from it."""
    row, x = a[:, 0], a[:, 1]
    c = mix(INN * 0.80, mix(INN * 1.06, PALE, 0.35 + 0 * x), step(n[:, 2], -0.6, 0.7))
    vein = line(((x + 0.05 * np.sin(row * 1.7)) * 2.5) % 1 - 0.5, 0.050) * step(row, 2.4, 3.2)
    c = mix(c, OUT * 0.95, vein * 0.45 * (1 - step(row, 5.5, 7.5) * 0.7))
    c = mix(c, PALE * 1.02, 1 - step(row, 1.9, 2.3))
    return mix(c, OUT * 0.75, line(row - 2.35, 0.16) * 0.85)


def lash_tex(p, n, a):
    return mix(mix(OUT, INN, step(a[:, 0], 0.1, 0.6)), PALE * 1.08, step(a[:, 0], 0.62, 0.72))


def socket_tex(p, n, a):
    return mix(INN * 0.60, INN * 1.02, step(a[:, 0], 0.1, 0.85))


def thread_tex(p, n, a):
    return mix(INN * 0.75, PALE, step(a[:, 0], 0.1, 0.9))


def ribbon_tex(p, n, a):
    return np.tile(STEM * 0.45, (len(p), 1))


# Poses -------------------------------------------------------------------------------------------------------------------------


def turned(axis, degrees):
    t, (a, b, c) = math.radians(degrees), unit(A(axis, float))
    q = A([[0, -c, b], [c, 0, -a], [-b, a, 0]])
    return np.eye(3) + math.sin(t) * q + (1 - math.cos(t)) * q @ q


def between(a, b):
    """Shortest turn from one direction to the other."""
    a, b = unit(a), unit(b)
    x = np.cross(a, b)
    s = np.linalg.norm(x)
    return np.eye(3) if s < 1e-9 else turned(x / s, math.degrees(math.atan2(s, a @ b)))


THREADS = {"rest": 0, "curious": 12, "shy": -12, "step": -2}
TIPS = {"rest": 8, "curious": -6, "shy": 0, "step": 8}
FEET = {"rest": 0, "curious": 4, "shy": 0, "step": 0}  # the hooked ends bend outward a little more than the line asks for


CURL = ((56, 72, 84, 96), (56, 72, 84, 96), (56, 72, 84, 96), (56, 72, 84, 96), (56, 72, 84, 96))  # curious: how far each part of a lobe leans out, one smooth curve backwards


PEEK = (0, 0, 2, 11)  # shy: the uppermost lobe lifts its end a little, one eye looks out of the slit


PINWHEEL = {"rest": (3, 3, 3, 3), "curious": (9, 8, 8, 8), "shy": (3, 3, 2, 2), "step": (3, 3, 3, 3)}  # every lobe lies with one edge over its neighbour


PEEP = HEAD + AX * 0.70 + Y * 0.11 + X * 0.02, unit(AX + Y * 0.22)  # shy: place and look of the eye in the slit


def flower(pose, world):
    """Stalk, head, lobes and threads of a pose."""
    marks = [*STEPS, 1.0]
    for j in range(3):
        a, b = (stalk_point("rest", marks[j + 1]) - stalk_point("rest", marks[j]), stalk_point(pose, marks[j + 1]) - stalk_point(pose, marks[j]))
        world[f"neck_{j + 1}"] = between(a, b)
    top = turned(AXIS[pose], ROLL.get(pose, 0)) @ frame(AXIS[pose]) @ frame(AX).T
    world["head"] = top
    for i in range(5):
        ends = [*HINGES, 1.0]
        over = 0
        for j, tail in enumerate(PARTS):
            way = []
            for op in (BUILT, OPENS[pose][i]):
                (r0, z0), (r1, z1) = profile(ends[j], op, LONG[i]), profile(ends[j + 1], op, LONG[i])
                way.append(math.degrees(math.atan2(r1 - r0, z1 - z0)))
            if pose == "curious":
                way[1] = CURL[i][j] - FEET[pose] * (tail != "_tip") - TIPS[pose] * (tail == "_tip")
            if pose == "shy" and i == 0:
                way[1] += PEEK[j]
            hinge_ = turned(np.cross(AX, ray(turn_of(i))), way[1] - way[0] + (TIPS[pose] if tail == "_tip" else FEET[pose]))
            go = ray(turn_of(i)) * math.sin(math.radians(way[0])) + AX * math.cos(math.radians(way[0]))
            world[f"lobe_{i + 1}{tail}"] = top @ turned(hinge_ @ go, PINWHEEL[pose][j]) @ hinge_
    for i in range(5):
        world[f"eye_{i + 1}"] = top @ turned(np.cross(AX, ray(turn_of(i) + 36)), {"curious": 5, "shy": -6}.get(pose, 0))
    if pose == "shy":
        world["eye_1"] = top @ between(eye_out(0), PEEP[1])
    for j in range(5):
        world[f"thread_{j + 1}"] = top @ turned(np.cross(AX, ray(turn_of(j))), THREADS[pose])


SINK = 0.10
SWEEP = {1: -15, 4: -15, 5: 13, 2: 15, 3: 15, 6: -13}
RISE = {"shy": {n: round(SINK * K, 3) for n in range(1, 7)}}  # shy: the body lies down between its feet, they stay where they are


def poses(rig):
    out = {}
    for pose in ("rest", "curious", "shy", "step"):
        world = {}
        flower(pose, world)
        if pose == "step":  # the roots sweep flat over the ground
            world.update({f"root_{n}": turned((0, 1, 0), SWEEP[n]) for n in SWEEP})
            for n in (5, 6):  # two roots in the air, one in front and one behind, their ends hang; the game plays the other half of the step with y and z turned round
                o = next(q[4] for q in ROOTS if q[3] == n)
                over = np.cross(unit(o * (1, 0, 1)), (0, 1, 0))
                world[f"root_{n}"] = turned((0, 1, 0), SWEEP[n] * 1.3) @ turned(over, 34)
                world[f"root_{n}_low"] = turned((0, 1, 0), SWEEP[n] * 1.3) @ turned(over, -4)
        out[pose] = sm.solve(rig, {"body": np.eye(3), **world}, {})
    return out


def shifts(rig, turns, pose):
    """Small moves of the neck bones, so that the joints lie exactly on the line of the pose (the stalk stretches a little)."""
    goal = {f"neck_{j + 1}" if j < 3 else "head": stalk_point(pose, STEPS[j]) for j in range(4)}
    world, place, out = {}, {}, {}
    sink = V(0, SINK if pose == "shy" else 0, 0)
    for i, name in enumerate(rig.names):
        up = rig.parent[i]
        own = m.turning(turns.get(name, (0, 0, 0)))
        if up < 0:
            world[name], place[name] = own, m.TURN @ rig.joint[i]
            continue
        over = rig.names[up]
        world[name] = world[over] @ own
        plain = m.TURN @ (rig.joint[i] - rig.joint[up])
        place[name] = place[over] + world[over] @ plain
        if name in goal:
            want = m.TURN @ ((at(goal[name] + sink) - (0, 0, LOW[0])) * K)
            move = world[over].T @ (want - place[name])
            out[name] = [round(float(x), 3) + 0.0 for x in move]
            place[name] = want
    return {n: q for n, q in out.items() if max(abs(x) for x in q) > 0.002}


def tucked():
    """Shy: the eyes draw back into the bud."""
    peep = PEEP[0] - eye_foot(0) - between(eye_out(0), PEEP[1]) @ (eye_at(0) - eye_foot(0))
    return {f"eye_{i + 1}": [round(float(q), 3) + 0.0 for q in m.TURN @ at(peep if i == 0 else AX * -0.20 - ray(turn_of(i) + 36) * 0.07) * K] for i in range(5)} | {f"thread_{i + 1}": [round(float(q), 3) + 0.0 for q in m.TURN @ at(AX * -0.34 - ray(turn_of(i)) * 0.05) * K] for i in range(5)}


LOW = [0.0]


def write_rig(folder, rig, total, size):
    old = json.loads((m.ROOT / f"world/rigs/{ID}.json").read_text())
    out = lambda i: unit(eye_out(i))
    table = poses(rig)
    for i in range(5):  # shy: the eyes are closed inside the bud
        table["curious"][f"lid_{i + 1}"] = m.blink(at(eye_at(i)), at(out(i)), -13, at(Y))  # wide open
        table["shy"][f"lid_{i + 1}"] = m.blink(at(eye_at(i)), at(out(i)), BLINK if i else 24, at(Y))
    old.update(
        height=HEIGHT, triangles=total, size=size,
        poses={name: {bone: [round(x, 1) + 0.0 for x in a] for bone, a in pose.items() if any(abs(x) > 0.05 for x in a)} for name, pose in table.items()},
        bones={n: {"parent": rig.names[rig.parent[i]] if rig.parent[i] >= 0 else None, "joint": [round(float(x), 3) + 0.0 for x in m.TURN @ rig.joint[i]], "for": rig.why[i]} for i, n in enumerate(rig.names)},
        root_move={"rest": [0, 0, 0], "curious": [0, 0, 0], "shy": [0, round(-SINK * K, 3), 0], "step": [0, 0, 0]},
        moves={name: {**shifts(rig, pose, name), **{f"root_{n}": [0, q, 0] for n, q in RISE.get(name, {}).items()}, **(tucked() if name == "shy" else {})} for name, pose in table.items() if name != "rest"},
        blink={f"lid_{i + 1}": m.blink(at(eye_at(i)), at(out(i)), BLINK, at(Y)) for i in range(5)},
    )
    (folder / f"{ID}_rig.json").write_text(json.dumps(old, indent=1))


BLINK = 110


def build(folder, size=1024, paint=True):
    k.reset()
    rig = m.Rig(bones())
    groups = {"roots": [roots(rig)], "stalk": stalk(rig), "sheaths": sheaths(rig), "cup": [cup(rig)], "lobes": lobes(rig), "eyes": eyes(rig)}
    core, chambers = heart(rig)
    lines, lights = threads(rig)
    groups["threads"] = [*core, *lines]
    shine = {"heart": chambers, "lights": lights, "irises": IRIS}
    finish(folder, rig, groups, shine, size, paint, ROOM, 0.45, 0.62)


ROOM = {"roots": 0.8, "stalk": 1.0, "sheaths": 1.0, "cup": 0.8, "lobes": 1.15, "eyes": 1.3, "threads": 0.8}


def finish(folder, rig, groups, shine, size, paint, room, reach, strength, ident=ID, height=HEIGHT, scale=K, write=None):
    """Joins, paints, scales and writes an animal made of named groups of parts."""
    count = lambda ps: sum(len(p["f"]) for p in ps)
    print("PARTS", {n: count(ps) for n, ps in {**groups, **shine}.items()})
    for n, ps in groups.items():
        for p in ps:
            p.setdefault("room", room.get(n, 1.0))
    all_, glow = h.whole([p for ps in groups.values() for p in ps]), h.whole([p for ps in shine.values() for p in ps])
    if paint:
        sm.DENSITY["of"] = sm.density
        plain, h.unwrap = h.unwrap, lambda a, s, *_: sm.roomy_unwrap(a, s)
        uv, colors = h.bake(all_, size, folder / f"{ident}_skin.png", reach, strength)
        h.unwrap = plain
    low = min(all_["v"][:, 2].min(), glow["v"][:, 2].min())
    LOW[0] = low
    for q in (all_["v"], glow["v"], rig.joint):
        q -= (0, 0, low)
        q *= scale
    extent = all_["v"].max(axis=0) - all_["v"].min(axis=0)
    total = len(all_["f"]) + len(glow["f"])
    info = {"species": ident, "height": height, "triangles": total, "size": [round(float(extent[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    if paint:
        h.export(folder, f"{ident}_skin", all_, uv, colors, rig, {**info, "material": "SmoothPlastic"})
    else:
        (folder / f"{ident}_skin.json").write_text(json.dumps(m.to_json(f"{ident}_skin", all_, rig, info), separators=(",", ":")))
    (folder / f"{ident}_glow_skin.json").write_text(json.dumps(m.to_json(f"{ident}_glow_skin", glow, rig, {**info, "material": "Neon"}), separators=(",", ":")))
    (write or write_rig)(folder, rig, total, info["size"])
    print("BUILT", info, "points", len(all_["v"]), "+", len(glow["v"]), "glow triangles", len(glow["f"]), "bones", len(rig.names), "sunk", round(float(low), 3))
    check(folder, ident)


def check(folder, ident):
    """Lowest points and size in every pose."""
    data, glow, rig = (json.loads((folder / f"{ident}_{q}.json").read_text()) for q in ("skin", "glow_skin", "rig"))
    for pose, turns in rig["poses"].items():
        v = np.concatenate([m.posed(d, turns, rig["root_move"][pose], rig.get("moves", {}).get(pose))[0] for d in (data, glow)])
        print("POSE", pose, "low", v.min(axis=0).round(3), "high", v.max(axis=0).round(3))


if __name__ == "__main__":
    words = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(words[0])
    out.mkdir(parents=True, exist_ok=True)
    build(out, paint="form" not in words)
