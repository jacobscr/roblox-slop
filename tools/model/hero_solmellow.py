"""Hero piece Solmellow (legendary), after docs/konzept-art/solmellow.png.

  blender -b --factory-startup --python tools/model/hero_solmellow.py -- OUT_DIR [form|paint|look|poses|night ...]

Sizes and places of the parts come from tools/concept/species/solmellow.py. What stays in mind: eleven uneven, cracked ember rays and a
small sun behind horn ribs in the open chest. Arms longer than the trunk, a fur tail instead of legs, three fingers with pale claws.
Two meshes: solmellow_skin (texture) and solmellow_glow_skin (Neon, vertex colours: cracks, sun, eyes). Bones as in world/rigs/solmellow.json.
Built in the units and axes of the drawing (x sideways, y up, z forward), at() turns them into Blender axes (looks to -Y).
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.append(str(Path(__file__).parent))
import hero as h
import kit as k
import meadow_animals_a as m
import meadow_animals_b as b
from species import both, cone, cut, step, su

A, unit, hexa, lay = np.array, h.unit, h.hexa, h.lay
V = lambda *q: np.array(q, float)
FUR, RAY, TIP, SKIN, GLOW = (hexa(c) for c in ("6A3B20", "D8902E", "F3C566", "35252A", "FFC65A"))
INK, HOT, EMBER = hexa("17110F"), hexa("FFE0A0"), hexa("F08A3A")
AMBER = hexa("FFA93A")  # Neon brightens everything, so the glow is kept a step darker and more orange
FUR_LIGHT, FUR_DARK = hexa("8A5430"), hexa("2E1812")
HEIGHT = 3.4


def at(*q):
    q = A(q if len(q) == 3 else q[0], float)
    return np.stack([q[..., 0], -q[..., 2], q[..., 1]], axis=-1)


def back(p):
    """Blender axes -> axes of the drawing."""
    return np.stack([p[:, 0], p[:, 2], -p[:, 1]], axis=1)


def spline(pts, n):
    """Curve through the points, as in the drawing kit."""
    p = A(pts, float)
    p = p[:, None] if p.ndim == 1 else p
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    t = np.linspace(0, len(p) - 1, n)
    i = np.minimum(t.astype(int), len(p) - 2)
    u = (t - i)[:, None]
    a, b_, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return 0.5 * (2 * b_ + (c - a) * u + (2 * a - 5 * b_ + 4 * c - d) * u**2 + (3 * b_ - a - 3 * c + d) * u**3)


def ball(p, c, r, axes=None):
    """Ellipsoid; axes = columns of its own frame."""
    q, r = p - A(c), A(r, float) * np.ones(3)
    q = q @ axes if axes is not None else q
    k0, k1 = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / r**2, axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def strand(p, pts, radii, soft):
    """Cones one after the other that melt into each other."""
    return su(soft, *[cone(p, pts[i], pts[i + 1], radii[i], radii[i + 1]) for i in range(len(pts) - 1)])


# Measures of the drawing -------------------------------------------------------------------------------------------------------

H = V(0, 2.18, 0.30)  # middle of the head
C = V(0, 1.50, 0.40)  # the small sun
SUN = 0.235
SPINE = [V(0, 1.78, -0.02), V(0, 1.42, -0.02), V(0, 0.98, -0.08), V(0, 0.55, -0.20), V(0, 0.22, -0.34)]
SPINE_R = [0.44, 0.46, 0.33, 0.19, 0.07]
ARM = [V(0.46, 1.80, 0.02), V(1.10, 1.48, -0.02), V(1.52, 1.00, 0.10), V(1.66, 0.50, 0.34)]
ARM_LINE = spline(ARM, 9)
ARM_R = np.interp(np.linspace(0, 1, 9), [0, 0.35, 0.6, 0.85, 1], [0.235, 0.165, 0.185, 0.205, 0.15])
WRIST, OUT = ARM[3], unit(V(0.10, -0.85, 0.42))
PALM = V(-0.9, 0.0, 0.5)
PALM = unit(PALM - OUT * (PALM @ OUT))
CROSS = np.cross(OUT, PALM)
FINGERS = []
for off, spl, long in ((-0.125, -0.34, 0.46), (0.0, 0.02, 0.54), (0.125, 0.36, 0.44)):
    f0 = WRIST + OUT * 0.26 + CROSS * off
    d1 = unit(OUT + CROSS * spl)
    FINGERS.append((f0, f0 + d1 * long * 0.5 - PALM * 0.03, f0 + d1 * long * 0.95 + PALM * 0.20))
EYE, LOOK, R = H + V(0.172, 0.030, 0.262), unit(V(0.42, 0.0, 0.9)), 0.082
NOSTRIL = H + V(0.062, -0.07, 0.575)
RIBS = []
for side in (1, -1):
    for j, (y, long) in enumerate(((0.21, 0.27), (0.07, 0.25 if side < 0 else 0.17), (-0.07, 0.27), (-0.20, 0.25))):
        p0 = C + V(side * 0.37, y * 1.2 + 0.04, -0.08)
        RIBS.append((p0, p0 + V(-side * 0.07, 0.01, 0.25), C + V(side * (0.31 - long), y * 0.85 - 0.02, 0.275 - 0.35 * abs(y)), side))
RAYS = ((0, 1.16, 0.20, 0.10), (30, 0.94, 0.17, 0.16), (-27, 0.98, 0.18, -0.14), (57, 1.20, 0.20, 0.12), (-55, 1.24, 0.20, -0.08), (86, 0.90, 0.17, 0.18),
        (-83, 0.80, 0.17, -0.20), (114, 1.12, 0.19, 0.10), (-112, 1.10, 0.19, -0.16), (143, 0.78, 0.16, 0.14), (-141, 0.62, 0.17, -0.1))
RAY_BONE = (1, 2, 7, 3, 8, 4, 9, 5, 10, 6, 11)  # the old order: own left from the top down, then the right side


# Form --------------------------------------------------------------------------------------------------------------------------

_spine, _arm = [at(q) for q in SPINE], [at(q) for q in ARM_LINE]
_hand_axes = np.stack([at(CROSS), at(OUT), at(PALM)], axis=1)


def trunk_field(p):
    q = both(p)
    d = strand(p, _spine, SPINE_R, 0.18)
    d = su(0.18, d, ball(q, at(0.40, 1.78, 0.02), (0.30, 0.27, 0.25)))
    d = su(0.18, d, cone(p, at(0, 1.9, 0.02), at(H - V(0, 0, 0.1)), 0.30, 0.33))
    d = cut(0.05, d, ball(p, at(C + V(0, 0, 0.08)), (0.27, 0.30, 0.31)))
    roots = [ball(q, at(p0 * (1, 1, 1) + V(-0.005, 0.0, 0.05)), (0.062, 0.085, 0.062)) for p0, _, _, side in RIBS if side > 0]  # every rib sits in its own flesh
    return su(0.035, d, *roots)


def arm_field(p):
    return strand(both(p), _arm, ARM_R - 0.014 * (np.arange(9) < 8), 0.10)


def hand_field(p):
    q, w = both(p), WRIST
    d = su(0.07, cone(q, at(w - OUT * 0.05), at(w + OUT * 0.20), 0.145, 0.165), ball(q, at(w + OUT * 0.16 - PALM * 0.03), (0.19, 0.19, 0.13), _hand_axes))
    d = su(0.05, d, ball(q, at(w + OUT * 0.13 + PALM * 0.09 - CROSS * 0.085), (0.075, 0.12, 0.06), _hand_axes), ball(q, at(w + OUT * 0.11 + PALM * 0.09 + CROSS * 0.085), (0.07, 0.13, 0.055), _hand_axes))  # pads of the palm
    for f0, f1, f2 in FINGERS:
        d = su(0.05, d, cone(q, at(f0), at(f1), 0.090, 0.078), cone(q, at(f1), at(f2), 0.078, 0.066))
        d = su(0.03, d, ball(q, at(f0 - PALM * 0.03), 0.088), ball(q, at(f1 - PALM * 0.014), 0.080))  # knuckles
    return d


def body_field(p):
    return su(0.07, su(0.14, trunk_field(p), arm_field(p)), hand_field(p))


mouth_y = lambda x: -0.186 - 1.7 * x * x  # the closed mouth, its corners hang


def skull_field(p):
    q = both(p)
    d = ball(p, at(H), (0.37, 0.31, 0.34))
    d = su(0.09, d, cone(p, at(H + V(0, -0.09, 0.17)), at(H + V(0, -0.14, 0.42)), 0.22, 0.150))
    d = su(0.04, d, ball(p, at(H + V(0, -0.065, 0.50)), (0.135, 0.075, 0.075)))
    brow = [at(H + V(0.33, 0.07, 0.13)), at(H + V(0.285, 0.145, 0.225)), at(H + V(0.17, 0.158, 0.288)), at(H + V(0.05, 0.115, 0.318))]
    d = su(0.05, d, strand(q, brow, [0.05, 0.068, 0.072, 0.052], 0.03))
    return su(0.07, d, ball(q, at(H + V(0.225, -0.13, 0.20)), (0.13, 0.11, 0.10)))


def head_field(p):
    q = both(p)
    d = skull_field(p)
    d = cut(0.02, d, np.linalg.norm(q - at(EYE), axis=1) - R * 1.10)
    d = su(0.03, d, ball(p, at(H + V(0, -0.262, 0.40)), (0.130, 0.165, 0.056)))  # lower jaw
    w = back(p) - H
    below = step(mouth_y(w[:, 0]) - w[:, 1], -0.007, 0.007) * step(w[:, 2], 0.16, 0.26) * (1 - step(np.abs(w[:, 0]), 0.16, 0.22))
    d = d + 0.014 * below - 0.007 * step(w[:, 1] - mouth_y(w[:, 0]), -0.007, 0.003) * (1 - step(w[:, 1] - mouth_y(w[:, 0]), 0.02, 0.05)) * step(w[:, 2], 0.2, 0.3)
    return cut(0.014, d, ball(q, at(NOSTRIL), (0.030, 0.045, 0.020)))


def head_detail(p):
    w = back(both(p)) - H
    eye = 1 - step(np.linalg.norm(w - (EYE - H), axis=1), 0.10, 0.2)
    mouth = step(w[:, 2], 0.18, 0.28) * (1 - step(np.abs(w[:, 1] - mouth_y(w[:, 0])), 0.025, 0.07))
    nose = step(w[:, 2], 0.44, 0.52)
    return np.maximum.reduce([step(w[:, 2], 0.0, 0.2) * 0.45, eye * 0.85, mouth * 1.0, nose * 0.8])


def body_detail(p):
    w = back(both(p))
    hand = step((w - WRIST) @ OUT, 0.0, 0.1) * step(w[:, 0], 1.2, 1.3)
    chest = 1 - step(np.linalg.norm((w - C) / V(1, 1.1, 1), axis=1), 0.40, 0.52)
    return np.maximum(hand * 0.78, chest * 0.62)


# Parts made along a line -------------------------------------------------------------------------------------------------------


def loft(pts, rx, ry, up, n, sides, share, rig, tex=None, twist=0.0, mod=None, number=0.0, color=(0.5, 0.5, 0.5), dome=0.3):
    """Round form along a curve, as in the drawing kit. a = (along, cos, sin, number); also gives back the grid of its points."""
    c, rx, ry = spline(pts, n), np.maximum(spline(rx, n)[:, 0], 0), np.maximum(spline(ry, n)[:, 0], 0)
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    u = unit(up - (up @ t[0]) * t[0])
    grid, a = np.zeros((n, sides, 3)), []
    for i in range(n):
        u = unit(u - (u @ t[i]) * t[i])
        side, turn = np.cross(t[i], u), math.radians(twist * i / (n - 1))
        s_, o = side * math.cos(turn) + u * math.sin(turn), u * math.cos(turn) - side * math.sin(turn)
        for j in range(sides):
            q = j / sides * math.tau
            grow = mod(i / (n - 1), j) if mod else 1
            grid[i, j] = c[i] + (s_ * math.cos(q) * rx[i] + o * math.sin(q) * ry[i]) * grow
            a.append((i / (n - 1), math.cos(q), math.sin(q), number))
    v = list(grid.reshape(-1, 3)) + [c[0] - t[0] * rx[0] * dome, c[-1] + t[-1] * rx[-1] * 0.6]
    a += [(0, 0, 0, number), (1, 0, 0, number)]
    f = [(i * sides + j, (i + 1) * sides + j, (i + 1) * sides + (j + 1) % sides, i * sides + (j + 1) % sides) for i in range(n - 1) for j in range(sides)]
    f += [(n * sides, j, (j + 1) % sides) for j in range(sides)] + [(n * sides + 1, (n - 1) * sides + (j + 1) % sides, (n - 1) * sides + j) for j in range(sides)]
    v = at(A(v))
    p = m.part(v, f, color, rig.only(len(v), **share) if isinstance(share, dict) else share(v))
    q = p["f"][0]
    if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ (p["v"][q].mean(axis=0) - at(c[:2].mean(axis=0))) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["a"] = A(a)
    if tex:
        p["tex"] = tex
    return p, grid


def bezier(a, c, e, n=4):
    t = np.linspace(0, 1, n)[:, None]
    return a * (1 - t) ** 2 + 2 * c * t * (1 - t) + e * t * t


# Collar: the rays and their cracks ---------------------------------------------------------------------------------------------


def ray_line(i):
    deg, long, w, bend = RAYS[i]
    t = math.radians(deg)
    o, q = V(math.sin(t), math.cos(t), 0), V(math.cos(t), -math.sin(t), 0)
    down = max(0, abs(deg) - 95) / 50
    long *= 0.97
    z = -0.20 + 0.05 * (i % 2) + 0.16 * down
    up = V(0, 0, 1)
    pts = [H + o * 0.20 + up * z, H + o * (0.24 + long * 0.35) + up * (z - 0.10 + 0.22 * down), H + o * (0.24 + long * 0.72) + q * bend * 1.1 + up * (z - 0.06 + 0.22 * down), H + o * (0.18 + long) + q * bend * 0.4 + up * (z + 0.14 + 0.16 * down)]
    return pts, w, long, o


def cracks(i):
    """Net of cracks on both faces of ray i: (line, half widths, glows) in the flat picture x = -1 .. 1, v = 0 .. 1."""
    rng = np.random.default_rng(40 + i)
    _, w, long, _ = ray_line(i)
    out = {}
    for face in (1, -1):
        pts = []
        for row in range(-1, 7):
            for col in range(-2, 3):
                pts.append(((col + 0.5 * (row % 2) + rng.uniform(-0.42, 0.42)) * 0.175, (row + 0.5 + rng.uniform(-0.42, 0.42)) * 0.235))
        pts = A(pts)
        scale = A((w * 1.05, long))
        pieces = []
        for a in range(len(pts)):
            for c in range(a + 1, len(pts)):
                mid, way = (pts[a] + pts[c]) / 2, pts[c] - pts[a]
                line = unit(A((-way[1], way[0])))
                low, high = -1.0, 1.0
                for e in range(len(pts)):  # the part of the border that no other cell takes
                    if e in (a, c):
                        continue
                    n = pts[e] - pts[a]
                    side, room = line @ n, ((pts[e] + pts[a]) / 2 - mid) @ n
                    if abs(side) < 1e-9:
                        if room < 0:
                            high = low
                    elif side > 0:
                        high = min(high, room / side)
                    else:
                        low = max(low, room / side)
                if high - low < 0.02:
                    continue
                p0, p1 = (mid + line * low) / scale, (mid + line * high) / scale
                if max(p0[1], p1[1]) < 0.12 or min(p0[1], p1[1]) > 0.80 or min(abs(p0[0]), abs(p1[0])) > 1:
                    continue
                v_, x_ = (p0[1] + p1[1]) / 2, abs(p0[0] + p1[0]) / 2
                half = (0.0035 + 0.0125 * np.clip(1 - v_ / 0.78, 0, 1) ** 1.5) * rng.uniform(0.55, 1.3) * (1.7 if x_ < 0.4 else 1)  # the seam along the middle is the widest
                if i in (3, 7) and 0.12 < v_ < 0.42 and face > 0:
                    half *= 1.6  # two rays are torn open, as in the drawing
                half = min(half * np.interp(v_, [0.2, 0.5], [1.9, 1]), np.interp(v_, [0.2, 0.45, 0.7], [0.032, 0.019, 0.010]))
                bow = line[::-1] * (1, -1) * rng.uniform(-0.018, 0.018) / scale  # no crack runs dead straight
                mids = [p0, p0 + (p1 - p0) * 0.36 + bow, p0 + (p1 - p0) * 0.68 + bow * rng.uniform(-0.4, 0.8), p1] if high - low > 0.09 else [p0, (p0 + p1) / 2 + bow * 0.5, p1]
                shines = (0.42 if i > 8 else 0.16) < v_ < 0.60 and half > 0.0046 and rng.random() < 0.92
                line_ = spline(mids, max(3, int(round((high - low) / 0.10)) + 1))
                wide = half * np.interp(np.linspace(0, 1, len(line_)), [0, 0.3, 0.7, 1], [0.75, 1.1, 1.1, 0.75]) * rng.uniform(0.85, 1.15, len(line_))
                pieces.append((np.clip(line_, (-0.99, 0), (0.99, 1)), wide, shines))
        out[face] = pieces
    return out


CRACKS = [cracks(i) for i in range(len(RAYS))]


def molten(i):
    """One molten patch on each face of ray i where its veins meet: (middle in studs of the drawing, reach(angle)), or None."""
    _, w, long, _ = ray_line(i)
    scale, out = A((w * 1.05, long)), {}
    for face in (1, -1):
        size = (0.100 if i in (3, 7) else 0.062 if i < 9 else 0) if face > 0 else (0.060 if i < 9 else 0)
        ends = [(q, q_ - q) for line, _, _ in CRACKS[i][face] for q, q_ in ((line[0], line[1]), (line[-1], line[-2])) if abs(q[0]) < 0.6]
        if not size or not ends:
            out[face] = None
            continue
        aim = A((0, 0.40 if face > 0 else 0.34))
        spot = min((q for q, _ in ends), key=lambda q: np.linalg.norm((q - aim) * scale))
        ways = [math.atan2(*((d * scale)[::-1])) for q, d in ends if np.linalg.norm((q - spot) * scale) < 0.012]

        def reach(t, size=size, ways=ways, i=i):
            return size * (0.60 + 0.09 * np.sin(3 * t + i) + 0.62 * np.max([np.clip(np.cos(t - w_), 0, 1) ** 7 for w_ in ways], axis=0))

        out[face] = (spot * scale, reach)
    return out


MOLTEN = [molten(i) for i in range(len(RAYS))]


def near_cracks(x, v, i, face):
    """Distance of points on a ray to the nearest crack (studs of the drawing), and the half width of that crack."""
    _, w, long, _ = ray_line(i)
    scale = A((w * 1.05, long))
    p = np.stack([x, v], axis=1) * scale
    best, half = np.full(len(p), 9.0), np.zeros(len(p))
    for line, wide, _ in CRACKS[i][face]:
        for q0, q1, w0, w1 in zip(line * scale, line[1:] * scale, wide, wide[1:]):
            if np.linalg.norm(q1 - q0) < 1e-6:
                continue
            d = h.dash(p, q0, q1)
            near = d - w0 < best - half
            best, half = np.where(near, d, best), np.where(near, (w0 + w1) / 2, half)
    if MOLTEN[i][face]:
        spot, reach = MOLTEN[i][face]
        d, size = np.linalg.norm(p - spot, axis=1), reach(np.arctan2(p[:, 1] - spot[1], p[:, 0] - spot[0]))
        near = d - size < best - half
        best, half = np.where(near, d, best), np.where(near, size, half)
    return best, half


def ray_tex(p, n, a):
    v, x, over, number = a.T
    x = x / np.maximum(np.hypot(x, over), 1e-6)
    c = np.zeros((len(p), 3))
    tag = np.round(number)
    wide = np.interp(v, [0, 0.3, 0.62, 0.8, 1], [1, 1.12, 0.8, 0.5, 0.12])
    grain = h.noise(np.stack([x * wide * 5.5, v * 1.3, tag * 31 + np.sign(over) * 3], axis=1), 1, 2, 2)  # fibres run along the ray
    patch = h.noise(np.stack([x * 2.4, v * 6.0, tag * 17 + np.sign(over) * 5], axis=1), 1, 4, 2)
    way = v + 0.15 * grain + 0.20 * patch * (1 - step(v, 0.55, 0.75)) + 0.04 * np.abs(x)
    c[:] = SKIN * 1.15
    c = lay(c, FUR * 0.95, step(way, 0.27, 0.30))
    c = lay(c, FUR_LIGHT * 1.08, step(way, 0.38, 0.41) * 0.85)
    c = lay(c, RAY * 1.05, step(way, 0.44, 0.46))
    c = lay(c, hexa("EFA94C"), step(way, 0.57, 0.59) * 0.85)
    c = lay(c, TIP * 1.03, step(way, 0.76, 0.78))
    c = lay(c, hexa("FFD890"), step(way, 0.90, 0.92))
    fibre = np.abs((x * wide * 2.6 + 0.22 * np.sin(v * 6 + tag * 9)) % 1 - 0.5)
    c = lay(c, c * 0.55, (1 - step(fibre, 0.05, 0.10 + 0.05 * np.clip(grain, 0, 1))) * step(v + 0.2 * grain, 0.42, 0.50) * (1 - step(v, 0.88, 0.97)) * 0.8)
    c = lay(c, c * 1.18 + 0.03, step(grain, 0.25, 0.32) * step(v, 0.45, 0.6) * 0.6)
    c = lay(c, FUR_DARK, step(np.abs(x), 0.88, 1.0) * (1 - step(v, 0.45, 0.75)) * 0.5)  # the rim is singed
    for i in range(len(RAYS)):
        for face in (1, -1):
            mine = (tag == i) & ((over >= 0) == (face > 0))
            if not mine.any():
                continue
            d, half = near_cracks(x[mine], v[mine], i, face)
            part = c[mine]
            deep = 1 - step(v[mine], 0.70, 0.88)
            halo = np.exp(-np.clip(d, 0, 1) / 0.030) * np.clip(half / 0.010, 0.25, 1) * (1 - step(v[mine], 0.55, 0.8))
            part = part * (1 + 0.55 * halo[:, None]) + EMBER * halo[:, None] * 0.34
            part = lay(part, SKIN * 0.7, (1 - step(d - half, 0.002, 0.008)) * 0.75 * deep)  # burnt rim
            part = lay(part, EMBER, (1 - step(d - half, -0.002, 0.006)) * 0.9 * (1 - step(v[mine], 0.74, 0.9)))
            part = lay(part, GLOW, (1 - step(d - half * 0.9, -0.003, 0.003)) * (1 - step(v[mine], 0.78, 0.88)))
            c[mine] = part
    return c


def rays(rig):
    skin_parts, glow_parts = [], []
    for i in range(len(RAYS)):
        pts, w, long, o = ray_line(i)
        bone, n, sides = f"ray_{RAY_BONE[i]}", 8, 10
        root, way = at(H + o * 0.26 + V(0, 0, pts[0][2] - H[2])), at(o)

        def own(p, root=root, way=way, bone=bone):
            go = step((p - root) @ way, -0.05, 0.16)[:, None]
            return rig.only(len(p), body=1) * (1 - go) + rig.only(len(p), **{bone: 1}) * go

        def ribbed(t, j, i=i):  # flutes along both faces, calm towards the tip
            flat = abs(math.sin(j / sides * math.tau)) > 0.4
            return (0.72 if t == 0 else 1) * (1 + 0.045 * math.sin(t * 13 + i * 2)) + (0.10 * (1 if j % 2 else -1) * (1 - t * 0.7) if flat and t < 0.95 else 0)

        p, grid = loft(pts, [w * 1.05, w * 1.12, w * 0.66, 0.012], [0.12, 0.11, 0.075, 0.01], V(0, 0, 1) + o * 0.2, n, sides, own, rig, ray_tex, 10 * (-1) ** i, ribbed, float(i), dome=0.35)
        skin_parts.append(p)
        glow_parts.append(crack_strips(i, p, grid, own))
    return skin_parts, glow_parts


def crack_strips(i, ray, grid, own):
    """The glowing part of the cracks: narrow strips that lie on the real faces of the ray."""
    n, sides = grid.shape[:2]
    _, w, long, _ = ray_line(i)
    scale = A((w * 1.05, long))
    tree = BVHTree.FromPolygons([tuple(q) for q in ray["v"]], [tuple(int(x) for x in f) for f in ray["f"]])

    def on(x, v, face):
        q = math.acos(max(min(x, 1), -1)) * face / math.tau * sides % sides
        r = min(max(v, 0), 0.999) * (n - 1)
        i0, j0 = int(r), int(q)
        u, t = r - i0, q - j0
        j1 = (j0 + 1) % sides
        return at((grid[i0, j0 % sides] * (1 - t) + grid[i0, j1] * t) * (1 - u) + (grid[i0 + 1, j0 % sides] * (1 - t) + grid[i0 + 1, j1] * t) * u)

    def lifted(p, much=0.005):
        near, normal, _, _ = tree.find_nearest(Vector(p))
        return A(near) + A(normal) * much, A(normal)

    v, f, c, normals = [], [], [], []
    for face in (1, -1):
        for line, wide, glows in CRACKS[i][face]:
            if not glows:
                continue
            ok = (np.abs(line[:, 0]) < 0.86) & (line[:, 1] > 0.13)  # at the rim and in the round root the crack is only painted
            runs = np.split(np.arange(len(ok)), np.flatnonzero(np.diff(ok.astype(int))) + 1)
            run = max((q for q in runs if ok[q[0]]), key=len, default=[])
            if len(run) < 2:
                continue
            line, wide = line[run] * scale, wide[run]
            fore = np.gradient(line, axis=0)
            fore /= np.maximum(np.linalg.norm(fore, axis=1, keepdims=True), 1e-9)
            line[0] -= fore[0] * wide[0] * 0.4
            line[-1] += fore[-1] * wide[-1] * 0.4
            first = len(v)
            for q, d_, half in zip(line, fore, wide):
                for turn in (-1, 1):
                    x, y = (q + A((-d_[1], d_[0])) * half * turn) / scale
                    spot, normal = lifted(on(min(max(x, -0.91), 0.91), y, face))
                    v.append(spot)
                    normals.append(normal)
                    c.append(AMBER + (GLOW - AMBER) * (1 - step(A([y]), 0.22, 0.52)[0]))
            for s_ in range(len(line) - 1):
                q = (first + 2 * s_, first + 2 * s_ + 1, first + 2 * s_ + 3, first + 2 * s_ + 2)
                for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    a_, b_, d_ = (v[x] for x in tri)
                    f.append(tri if np.cross(b_ - a_, d_ - a_) @ normals[tri[0]] > 0 else tri[::-1])
        if MOLTEN[i][face]:
            spot, reach = MOLTEN[i][face]
            first, many = len(v), 10
            for ring in (0, 0.55, 1):
                for j in range(many if ring else 1):
                    t = j / many * math.tau
                    x, y = (spot + A((math.cos(t), math.sin(t))) * ring * reach(t)) / scale
                    q, normal = lifted(on(min(max(x, -0.9), 0.9), y, face), 0.008)
                    v.append(q)
                    normals.append(normal)
                    c.append(GLOW + (HOT - GLOW) * 0.5 * (ring == 0) + (AMBER - GLOW) * (ring == 1))
            for j in range(many):
                e = (j + 1) % many
                a0, a1, b0, b1 = first + 1 + j, first + 1 + e, first + 1 + many + j, first + 1 + many + e
                for tri in ((first, a0, a1), (a0, b0, b1), (a0, b1, a1)):
                    a_, b_, d_ = (v[x] for x in tri)
                    f.append(tri if np.cross(b_ - a_, d_ - a_) @ normals[tri[0]] > 0 else tri[::-1])
    v = A(v)
    for _ in range(3):  # lift every strip that dives through an edge of the ray
        for tri in f:
            mid = v[list(tri)].mean(axis=0)
            near, normal, _, _ = tree.find_nearest(Vector(mid))
            low = 0.004 - (mid - A(near)) @ A(normal)
            if low > 0:
                v[list(tri)] += A(normal) * min(low, 0.02) * 0.7
    return m.part(v, f, np.clip(A(c), 0, 1), own(v), A(normals), lit=False)


# Sun, ribs, eyes ---------------------------------------------------------------------------------------------------------------


def sun(rig):
    """Glowing core; towards its rim the crust breaks into plates, the middle is white-hot. Only what can be seen."""
    rng = np.random.default_rng(8)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for q in bm.verts:
        q.co = (q.co + Vector(rng.normal(size=3) * 0.21)).normalized()
    middle, v, f, c = at(C - V(0, 0, 0.02)), [], [], []
    front = unit(V(0.10, -1, 0.05))
    heat = lambda d: step(d @ front + 0.16 * h.noise(d, 2.6, 3), 0.60, 0.98)
    for q in bm.verts:
        ring = [A(x.calc_center_median().normalized()) for x in q.link_faces]
        out = A(q.co)
        hot = heat(out[None])[0]
        if out @ front < -0.25 or hot > 0.75:
            continue
        x = unit(np.cross(out, (0.3, 0.2, 1)))
        y = np.cross(out, x)
        ring.sort(key=lambda r: math.atan2(r @ y, r @ x))
        color = (AMBER + (GLOW - AMBER) * hot) * (0.86 + 0.14 * hot + 0.14 * rng.random()) * (1 - hot * 0.6) + HOT * hot * 0.6
        first, size = len(v), rng.uniform(0.74, 0.88)
        v += [middle + unit(out * (1 - size) + r * size) * SUN * 1.006 for r in ring] + [middle + out * SUN * 1.035]
        c += [color * 0.95] * len(ring) + [np.minimum(color * 1.06, 1)]
        f += [(first + j, first + (j + 1) % len(ring), first + len(ring)) for j in range(len(ring))]
    plates = m.part(v, f, np.clip(c, 0, 1), rig.only(len(v), body=1), lit=False)
    bmesh.ops.delete(bm, geom=[q for q in bm.verts if q.co.y > 0.35], context="VERTS")
    bm.verts.index_update()
    spots = A([q.co[:] for q in bm.verts])
    hot = heat(spots)[:, None]
    core = m.part(middle + spots * SUN * (1 + 0.035 * hot), [tuple(q.index for q in x.verts) for x in bm.faces], EMBER * 0.92 * (1 - hot) + HOT * hot, rig.only(len(spots), body=1), lit=False)
    bm.free()
    for p in (plates, core):
        q = p["f"][0]
        if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ (p["v"][q[0]] - middle) < 0:
            p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    return [core, plates]


def horn_tex(p, n, a):
    t, x, y, number = a.T
    jag = h.noise(np.stack([x * 1.3, y * 1.3, number * 3 + t], axis=1), 2, 5, 2)
    c = np.tile(TIP * 1.03 + 0.01, (len(p), 1))
    c = lay(c, hexa("FFE3A4"), step(t + jag * 0.05 + 0.10 * y, 0.50, 0.54) * 0.85)
    c = lay(c, hexa("E0A348"), (1 - step(t + jag * 0.10, 0.30, 0.34)) * 0.8)
    c = lay(c, hexa("B87430"), (1 - step(np.abs(np.sin(t * 26 + jag * 1.2)), 0.05, 0.22)) * (1 - step(t, 0.34, 0.52)) * 0.55)  # growth rings
    return lay(c, SKIN, 1 - step(t + jag * 0.06, 0.15, 0.18))


def ribs(rig):
    out = []
    for i, (p0, p1, p2, side) in enumerate(RIBS):
        out.append(loft([p0, p1, p2], [0.047, 0.052, 0.006], [0.047, 0.052, 0.006], V(0, 1, 0), 6, 7, {"rib_l" if side > 0 else "rib_r": 1}, rig, horn_tex, number=float(i))[0])
    return out


def claw_tex(p, n, a):
    t, x, y, number = a.T
    jag = h.noise(np.stack([x * 2, y * 2, number * 5], axis=1), 1.5, 8)
    c = np.tile(TIP * 1.02, (len(p), 1))
    c = lay(c, hexa("FFE3A4"), step(y + 0.3 * x + jag * 0.1, 0.2, 0.26) * 0.85)
    c = lay(c, RAY * 0.9, (1 - step(t + 0.10 * jag, 0.30, 0.42)) * 0.45)
    return lay(c, SKIN * 1.05, 1 - step(t + 0.14 * jag, 0.18, 0.24))


def claws(rig):
    out = []
    for j, (f0, f1, f2) in enumerate(FINGERS):
        d = unit(f2 - f1)
        pts = [f2 - d * 0.05 - PALM * 0.008, f2 + d * 0.085 - PALM * 0.004, f2 + d * 0.185 + PALM * 0.05]
        p = loft(pts, [0.046, 0.058, 0.014], [0.044, 0.054, 0.012], -PALM, 5, 8, {"fingers_l": 1}, rig, claw_tex, number=float(j))[0]
        out += [p, h.mirror(p, rig)]
    return out


def eyes(rig):
    """Dark ball with a glowing iris around a level pupil; the upper lids hang on their own bone."""
    skin_parts, glow_parts = [], []
    out, here = at(LOOK), at(EYE)
    right = unit(np.cross((0, 0, 1), out))
    top = np.cross(out, right)
    sides = 18
    v, f, c = [here + out * R * 0.97], [], [INK]
    for ring, angle in enumerate((35, 72, 104)):
        for j in range(sides):
            q, w = j / sides * math.tau, math.radians(angle)
            v.append(here + R * 0.97 * (out * math.cos(w) + (right * math.cos(q) + top * math.sin(q)) * math.sin(w)))
            c.append(INK)
            e = (j + 1) % sides
            f.append((0, 1 + j, 1 + e) if ring == 0 else (1 + (ring - 1) * sides + j, 1 + ring * sides + j, 1 + ring * sides + e, 1 + (ring - 1) * sides + e))
    dark = m.part(v, f, c, rig.only(len(v), head=1), lit=False)
    v, f, c = [], [], []
    for ring in range(4):
        for j in range(sides):
            q = j / sides * math.tau
            x, y = math.cos(q), math.sin(q)
            hole = 1 / (abs(x / 0.62) ** 2.3 + abs(y / 0.165) ** 2.3) ** (1 / 2.3)
            far = math.sin(math.radians(56))
            r = hole + (far - hole) * (0, 0.34, 0.74, 1)[ring]
            v.append(here + R * 1.0 * (out * math.sqrt(max(1 - r * r, 0)) + (right * x + top * y) * r))
            c.append((GLOW, AMBER, hexa("DB7A22"), hexa("7A3412"))[ring] * (1 - 0.30 * max(y, 0)))  # amber, dark at the rim and below the lid
            e = (j + 1) % sides
            if ring:
                f.append(((ring - 1) * sides + j, ring * sides + j, ring * sides + e, (ring - 1) * sides + e))
    iris = m.part(v, f, c, rig.only(len(v), head=1), lit=False)
    for p in (dark, iris):
        q = p["f"][0]
        if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ out < 0:
            p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    lid = m.visor(rig, "lids", here, R, at(V(0.30, 0, 1)), 27, 138, SKIN * 1.15, SKIN * 0.55, across=8, rows=2, tilt=0.04, bulge=1.17, reach=89)  # hinged like its bone, else the outer corner stays open
    low = m.visor(rig, "head", here, R, out, -44, -112, SKIN * 1.15, SKIN * 0.7, across=8, rows=1, bulge=1.10)
    for p, where in ((dark, skin_parts), (lid, skin_parts), (low, skin_parts), (iris, glow_parts)):
        where += [p, h.mirror(p, rig)]
    return skin_parts, glow_parts


# Fur ---------------------------------------------------------------------------------------------------------------------------


def fur_tex(p, n, a):
    t, u, number, under = a.T
    one, two = np.sin(number * 12.9898) * 0.5 + 0.5, np.sin(number * 78.233) * 0.5 + 0.5  # every tuft its own
    base = FUR * (0.94 + 0.44 * one)[:, None]
    hair = h.noise(np.stack([u * 4.2, t * 0.55, number * 7], axis=1), 1, 3, 2)
    c = lay(base, base * 0.78, step(-u, -0.03, 0.03) * 0.75)  # one half lies in its own shade
    c = lay(c, FUR_LIGHT * (1.0 + 0.2 * two)[:, None], step(hair, 0.10, 0.18) * step(t, 0.20, 0.45) * 0.75)
    c = lay(c, base * 0.66, step(-hair, 0.26, 0.34) * 0.6)
    c = lay(c, FUR_DARK, (1 - step(t + 0.10 * hair, 0.02, 0.24)) * 0.6)  # deep at the root
    c = lay(c, FUR_LIGHT * 1.2, step(t + 0.12 * hair, 0.74, 0.79) * 0.5)
    c = lay(c, RAY * 0.95, step(t + 0.08 * hair, 0.90, 0.94) * step(two, 0.72, 0.76) * 0.85)  # a few tips are singed golden
    c = lay(c, FUR_DARK, step(np.abs(u), 0.86, 0.99) * (1 - step(t, 0.75, 0.95)) * 0.42)  # dark rim parts the tufts
    return lay(c, FUR_DARK, under * 0.75)


def spread(v, f, count, keep, seed):
    """Evenly spread points on a mesh: places and normals."""
    rng = np.random.default_rng(seed)
    a, b_, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    across = np.cross(b_ - a, c - a)
    area = np.linalg.norm(across, axis=1) * keep((a + b_ + c) / 3)
    i = rng.choice(len(f), count * 14, p=area / area.sum())
    r = np.sort(rng.random((len(i), 2)), axis=1)
    p = a[i] * r[:, :1] + b_[i] * (r[:, 1:] - r[:, :1]) + c[i] * (1 - r[:, 1:])
    got, d = [0], np.linalg.norm(p - p[0], axis=1)
    for _ in range(count - 1):
        j = int(np.argmax(d))
        got.append(j)
        d = np.minimum(d, np.linalg.norm(p - p[j], axis=1))
    return p[got], across[i[got]] / np.maximum(np.linalg.norm(across[i[got]], axis=1, keepdims=True), 1e-12)


class Coat:
    """Lays tufts on the finished skin; every tuft moves like the skin at its root."""

    def __init__(self, rig, body):
        self.rig, self.body, self.parts, self.count = rig, body, [], 0
        self.v = back(body["v"])
        self.rng = np.random.default_rng(3)

    def share(self, p):
        j = int(np.argmin(np.linalg.norm(self.v - p, axis=1)))
        return {n: float(w) for n, w in zip(self.rig.names, self.body["w"][j]) if w > 0.02}

    def put(self, path, up, widths, share=None, high=0.34):
        path = A(path)
        share = share or self.share(path[0])
        self.count += 1
        ups = np.broadcast_to(at(A(up, float)), (len(path), 3))
        self.parts.append(h.blade(share, at(path), ups, widths, high, fur_tex, self.count * 0.3719, self.rig))

    def tufts(self, p, n, flow, length, width, lift=0.2, kink=0.13, rows=4, sink=0.2, clumps=True):
        rng = self.rng
        lean = np.stack([h.noise(p, 2.2, 60 + j) for j in range(3)], axis=1) * clumps  # neighbours lean together
        for q, o, side_ in zip(p, n, lean):
            g = unit(flow(q, o)) + side_
            g = unit(g - (g @ o) * o * 0.9)
            g = unit(g + kink * rng.normal(size=3))
            long, wide = length(q) * rng.uniform(0.8, 1.2), width(q) * rng.uniform(0.88, 1.14)
            if clumps:  # three sizes: small locks, normal ones, a few big slabs on top
                big = rng.choice(3, p=(0.30, 0.70 - 0.20 * clumps, 0.20 * clumps))
                long, wide, lift_ = long * (0.76, 1, 1.30)[big], wide * (0.70, 1, 1.36)[big], lift * (0.8, 1, 0.95)[big]
            else:
                lift_ = lift
            d = unit(g + o * lift_)
            a = q - o * wide * sink
            self.put(bezier(a, a + d * long * 0.55, a + d * long * 0.72 + g * long * 0.28 - o * long * lift_ * 0.25, rows), o, wide * np.interp(np.linspace(0, 1, rows), [0, 0.35, 0.68, 1], [0.62, 1, 0.74, 0]))


def coat(rig, body):
    fur = Coat(rig, body)
    rng = fur.rng
    d_trunk, d_arm = trunk_field, arm_field
    smooth = lambda a, b_, x: float(step(A([x]), min(a, b_), max(a, b_))[0]) if a < b_ else 1 - float(step(A([x]), b_, a)[0])
    v, f = body["v"], body["f"]

    # mane between the face and the collar
    many = 28
    for ring, (r0, long, w, zz) in enumerate(((0.31, 0.34, 0.100, -0.04), (0.27, 0.25, 0.088, 0.05))):
        for i in range(many):
            t = math.tau * (i + 0.5 * ring) / many + rng.normal() * 0.04
            o = V(math.sin(t), math.cos(t), 0)
            if o[1] < -0.80:
                continue
            much = long * rng.uniform(0.82, 1.2) * (1 + 0.35 * max(0, -o[1]))
            p = H + o * r0 * V(1.05, 0.95, 1) + V(0, 0, zz)
            if ring:  # the inner ring grows out of the skull, behind the brows
                line_ = np.stack([at(H + o * r_ * V(1.05, 0.95, 1) + V(0, 0, 0.08)) for r_ in np.linspace(0.50, 0.10, 41)])
                hit = np.flatnonzero(head_field(line_) < 0)
                p = H + o * (0.50 - 0.01 * (hit[0] if len(hit) else 25) - 0.045) * V(1.05, 0.95, 1) + V(0, 0, 0.08)
            fur.put(bezier(p, p + o * much * 0.50 + V(0, 0, 0.085 - 0.035 * ring), p + o * much + V(0, -0.05, -0.03)), V(0, 0, 1) + o * 0.15, A((0.55, 1, 0.72, 0)) * w, {"head": 1}, 0.30)

    def bare(p):
        q = back(p)
        chest = np.linalg.norm((q - C) / V(1, 1.1, 1), axis=1) > 0.44
        neck = (np.linalg.norm(q - H, axis=1) > 0.42) | (q[:, 2] < H[2] - 0.12)
        pit = (np.abs(q[:, 0]) > 0.46) & (q[:, 1] < 1.52)
        return chest & neck & ~pit & (q[:, 1] > 0.34) & (d_trunk(p) < d_arm(p) + 0.01) & (d_trunk(p) < hand_field(p))

    p, n = spread(v, f, 142, bare, 2)
    flow = lambda q, o: V(0.45 * np.sign(q[0]) * (abs(q[0]) < 0.5) * (q[1] > 1.2), -1, -0.25)
    fur.tufts(back(p), back(n), flow, lambda q: 0.36 + 0.14 * smooth(1.3, 0.3, q[1]), lambda q: 0.088 - 0.016 * smooth(1.2, 0.2, q[1]))

    def nape(p):  # the parting on the upper back is closed
        q = back(p)
        return (np.abs(q[:, 0]) < 0.24) & (q[:, 1] > 1.35) & (q[:, 1] < 2.30) & (q[:, 2] < -0.16)

    p, n = spread(v, f, 17, nape, 9)
    fur.tufts(back(p), back(n), lambda q, o: V(0.25 * np.sign(q[0]), -1, -0.1), lambda q: 0.42, lambda q: 0.100, 0.26, sink=0.05)

    for p0, p1, p2, side in RIBS:  # locks close round the root of every rib and move half with it
        for t in (0.1, 1.5):
            o = V(side * math.cos(t), math.sin(t), 0)
            q = p0 + o * 0.085 + V(0, 0, -0.06)
            long = 0.36 * rng.uniform(0.9, 1.15)
            go = V(-side * 0.10, -0.10, 1)
            fur.put(bezier(q, q + unit(go) * long * 0.55 + o * 0.030, q + unit(go) * long - o * 0.030), o, A((0.85, 1, 0.74, 0)) * 0.088, {"body": 0.6, "rib_l" if side > 0 else "rib_r": 0.4})

    line = spline(SPINE, 50)  # loose ends of the tail, like a slow flame
    for i in range(13):
        t = math.tau * i / 13
        y = rng.uniform(0.30, 0.75)
        q = line[np.argmin(np.abs(line[:, 1] - y))]
        r, o, long = 0.05 + 0.16 * (y - 0.2), V(math.cos(t), 0, math.sin(t)), rng.uniform(0.38, 0.54)
        fur.put(bezier(q + o * r * 0.8, q + o * (r + 0.09) + V(0, -long * 0.45, -0.03), q + o * (r + 0.10) + V(0, -long, -0.14), 5), o, A((0.65, 1, 0.86, 0.5, 0)) * 0.078)

    half = spline(ARM, 40)
    for side in (1, -1):
        flip = V(side, 1, 1)

        def on_arm(p, side=side):
            return (p[:, 0] * side > 0) & (d_arm(p) < d_trunk(p) + 0.01) & (d_arm(p) < hand_field(p) + 0.01)

        def sleeve(q, o, side=side, flip=flip):
            i = int(np.clip(np.argmin(np.linalg.norm(ARM_LINE * flip - q, axis=1)), 0, 7))
            return unit((ARM_LINE[i + 1] - ARM_LINE[i]) * flip) * 0.9 + V(0, -0.85, 0)

        p, n = spread(v, f, 69, on_arm, 5 + side)
        fur.tufts(back(p), back(n), sleeve, lambda q: 0.37 - 0.17 * smooth(0.42, 0.10, float(np.linalg.norm(q * flip - WRIST))), lambda q: 0.088, 0.20, sink=0.08, clumps=0.25)
        for i in range(13):  # the long fringe of the forearm
            j = 9 + int(i * 2.2)
            d = unit(half[min(j + 1, 39)] - half[j])
            g = V(0.50, -0.3, -0.45)
            g = unit(unit(g - d * (g @ d)) * 0.80 + d * 0.60)
            q = half[j] + g * 0.10
            long = (0.47 + 0.27 * math.sin(i / 12 * math.pi)) * rng.uniform(0.85, 1.12)
            fur.put(bezier(q, q + g * long * 0.5 + d * 0.02, q + g * long + d * 0.05, 5) * flip, np.cross(d, g) * flip * (1, 1, 1), A((0.7, 1, 0.9, 0.55, 0)) * 0.074)
    return fur.parts


# Paint of the two skins --------------------------------------------------------------------------------------------------------


_roots = [[at(q) for q in spline(A(ray_line(i)[0]), 9)[1:5]] for i in range(len(RAYS))]


def warmth(p, n):
    """How much of the little sun, and of the molten roots of the rays, falls on a place."""
    d = at(C + V(0, 0, 0.10)) - p
    r = np.linalg.norm(d, axis=1)
    sun_ = np.clip(1 - r / 1.25, 0, 1) ** 1.35 * np.clip(0.35 + 0.65 * (n * d).sum(axis=1) / (r + 1e-9), 0, 1)
    near = np.min([h.dash(p, a_, b_) for line in _roots for a_, b_ in zip(line, line[1:])], axis=0)
    return np.clip(sun_ + 0.50 * np.exp(-((near / 0.20) ** 2)), 0, 1)


def lit_by_sun(tex, much=1.0):
    def paint(p, n, a):
        c = tex(p, n, a)
        g = np.clip(warmth(p, n) * much, 0, 1)[:, None]
        return c * (1 - g * 0.5) + (c * 1.5 + 0.10) * hexa("F0A458") * 1.25 * g + hexa("E8923C") * g * 0.17

    return paint


def tail_shade(p):
    """The fur gets darker towards the tail."""
    w = back(p)
    return 1 - 0.48 * (1 - step(w[:, 1], 0.25, 1.45)) * (np.abs(w[:, 0]) < 0.62)


def hide(p, seed=0):
    """Dark skin of the face and hands: three tones in patches."""
    patch = h.noise(p, 4.2, 11 + seed)
    c = np.tile(SKIN, (len(p), 1))
    c = lay(c, hexa("46343A"), step(patch, 0.06, 0.12) * 0.8)
    c = lay(c, hexa("231820"), step(-patch, 0.16, 0.26) * 0.8)
    return lay(c, SKIN * 1.2, h.noise(p, 22, 5) * 0.35)


def strands(p, seed=0):
    """Short fur below the tufts."""
    flow = h.noise(p * (1, 1, 0.28), 15, 21 + seed, 2)
    c = np.tile(FUR * 0.86, (len(p), 1))
    c = lay(c, FUR_LIGHT, step(flow, 0.18, 0.34) * 0.65)
    return lay(c, FUR_DARK, step(-flow, 0.18, 0.34) * 0.6)


def body_tex(p, n, a):
    w = back(both(p))
    fuzz = h.noise(p * (1, 1, 0.5), 9, 6)
    c = strands(p) * tail_shade(p)[:, None]
    hand = step((w - WRIST) @ OUT + 0.05 * fuzz, -0.035, -0.015) * step(w[:, 0], 1.2, 1.3)
    bare = hide(p)
    along = (w - WRIST) @ OUT
    bare = lay(bare, hexa("5B444A"), step((n * np.stack([np.sign(p[:, 0]), p[:, 0] * 0 + 1, p[:, 0] * 0 + 1], axis=1)) @ at(-PALM), 0.45, 0.75) * step(h.noise(p, 6, 31), -0.1, 0.1) * 0.55)  # worn backs of the fingers
    fold = np.abs(np.sin(along * 46 + h.noise(p, 4, 9) * 1.5))
    bare = lay(bare, INK, (1 - step(fold, 0.05, 0.30)) * step(along, 0.30, 0.36) * 0.55)
    c = lay(c, bare, hand)
    far = np.linalg.norm((w - C) / V(1, 1.12, 1), axis=1)
    flesh = hide(p, 3)
    vein = h.cells(p, 7.5, 5)[1]
    flesh = lay(flesh, EMBER * 0.8, (1 - step(vein, 0.02, 0.05)) * 0.6 * (1 - step(far, 0.28, 0.34)))
    c = lay(c, flesh, 1 - step(far + 0.03 * fuzz, 0.365, 0.385))
    return lay(c, FUR_DARK, (1 - step(np.abs(far + 0.03 * fuzz - 0.40), 0.015, 0.045)) * 0.7)


def head_tex(p, n, a):
    w = back(p) - H
    x, y, z = np.abs(w[:, 0]), w[:, 1], w[:, 2]
    fuzz = h.noise(p * (17, 17, 5), 1, 4, 2) * 0.5
    hair = h.noise(p * (26, 7, 7), 1, 23, 2)  # runs from the brow to the back
    fur = lay(lay(np.tile(FUR * 1.02, (len(p), 1)), FUR_LIGHT * 1.08, step(hair, 0.10, 0.20) * 0.6), FUR_DARK, step(-hair, 0.22, 0.34) * 0.5)
    c = hide(p, 1)
    c = lay(c, hexa("56424A"), step(n[:, 2], 0.35, 0.7) * step(z, 0.36, 0.44) * step(h.noise(p, 7, 8), -0.2, 0.0) * 0.6)  # bridge of the nose
    top = step(y - (0.19 + 0.16 * fuzz - 0.25 * x), -0.008, 0.008)
    edge = step(x - (0.32 + 0.06 * fuzz), -0.008, 0.008)
    chin = step(-0.06 - 0.45 * x + 0.14 * fuzz - y, -0.008, 0.008) * (1 - step(z, 0.33, 0.37))
    stripe = step(0.035 + 0.05 * fuzz + 0.10 * np.clip(y, 0, 1) - x, -0.006, 0.006) * step(y, 0.045, 0.055)
    c = lay(c, fur, np.maximum.reduce([top, edge, chin, stripe]))
    eye = np.linalg.norm(np.stack([x, y, z], axis=1) - (EYE - H), axis=1)
    c = lay(c, INK, (1 - step(eye, R * 1.10, R * 1.75)) * 0.9)
    wrinkle = np.abs(np.sin(eye * 95 + h.noise(p, 6, 6) * 1.4))
    c = lay(c, INK, (1 - step(wrinkle, 0.08, 0.4)) * (1 - step(eye, 0.14, 0.2)) * step(-y, -0.05, 0.02) * 0.5)
    c = lay(c, INK, (1 - step(np.abs(y - mouth_y(x) + 0.004), 0.008, 0.014)) * step(z, 0.18, 0.22) * (1 - step(x, 0.18, 0.20)))
    c = lay(c, hexa("5E4A50"), (1 - step(np.abs(y - mouth_y(x) - 0.026), 0.006, 0.014)) * step(z, 0.24, 0.3) * (1 - step(x, 0.13, 0.17)) * 0.7)  # rim of the upper lip
    return lay(c, INK, 1 - step(np.linalg.norm((np.stack([x, y, z], axis=1) - (NOSTRIL - H)) / (1.25, 0.9, 1.6), axis=1), 0.030, 0.038))


# Rig ---------------------------------------------------------------------------------------------------------------------------


def bones():
    ab = lambda *limbs: [(tuple(at(p)), tuple(at(q)), r0, r1) for p, q, r0, r1 in limbs]
    rows = [
        ("body", "", V(0, 1.60, 0.0), "root: chest with the sun, rises and sinks with every breath", ab((V(0, 1.85, 0), V(0, 1.42, 0), 0.5, 0.48), (V(0.3, 1.8, 0), V(-0.3, 1.8, 0), 0.3, 0.3))),
        ("head", "body", V(0, 1.98, 0.14), "calm head, turns slowly", []),
        ("jaw", "head", H + V(0, -0.20, 0.10), "lower jaw, negative rx opens", []),
        ("lids", "head", V(0, EYE[1], EYE[2]), "both upper eyelids; negative rx shuts them", []),
        ("belly", "body", V(0, 1.14, -0.05), "lower body, swings after", ab((V(0, 1.05, -0.07), V(0, 0.9, -0.1), 0.36, 0.32))),
        ("tail_1", "belly", V(0, 0.82, -0.12), "tail", ab((V(0, 0.76, -0.14), V(0, 0.62, -0.18), 0.27, 0.22))),
        ("tail_2", "tail_1", V(0, 0.55, -0.20), "tail", ab((V(0, 0.5, -0.22), V(0, 0.38, -0.27), 0.18, 0.13))),
        ("tail_3", "tail_2", V(0, 0.31, -0.30), "tip of the tail", ab((V(0, 0.27, -0.32), V(0, 0.2, -0.35), 0.1, 0.07))),
    ]
    for end, s_ in (("l", 1), ("r", -1)):
        rows.append((f"rib_{end}", "body", C + V(s_ * 0.37, 0.04, -0.08), f"four ribs of this side; {'+' if s_ > 0 else '-'}ry opens them", []))
    knuckle = WRIST + OUT * 0.27
    for end, s_ in (("l", 1), ("r", -1)):
        f = V(s_, 1, 1)
        rows += [
            (f"arm_{end}", "body", ARM[0] * f, "upper arm", ab((ARM_LINE[1] * f, ARM_LINE[2] * f, 0.2, 0.17))),
            (f"forearm_{end}", f"arm_{end}", ARM_LINE[3] * f, "forearm with the long fur", ab(*[(ARM_LINE[i] * f, ARM_LINE[i + 1] * f, 0.18, 0.19) for i in (3, 4, 5, 6)])),
            (f"hand_{end}", f"forearm_{end}", WRIST * f, "hand", ab(((WRIST + OUT * 0.06) * f, (WRIST + OUT * 0.18) * f, 0.16, 0.18))),
            (f"fingers_{end}", f"hand_{end}", knuckle * f, "three long blunt fingers, curl together", ab(*[(((a_ + c_) / 2 if j == 0 else a_) * f, e_ * f, 0.085, 0.07) for a_, c_, e_ in FINGERS for j in (0,)])),
        ]
    for i in sorted(range(len(RAYS)), key=lambda i: RAY_BONE[i]):
        pts, _, _, o = ray_line(i)
        rows.append((f"ray_{RAY_BONE[i]}", "body", H + o * 0.26 + V(0, 0, pts[0][2] - H[2]), f"ray of the collar at {RAYS[i][0]} degrees from the top (+ = own left); all breathe together", []))
    return [(n, p, tuple(at(j)), why, limbs) for n, p, j, why, limbs in rows]


def frame(d, perp):
    d = unit(d)
    e = unit(perp - d * (perp @ d))
    return np.stack([d, e, np.cross(d, e)], axis=1)


def solve(rig, world, local):
    """Pose in Roblox angles. world = {bone: turn from the built pose, seen from outside, axes of the drawing}, local = {bone: angles}."""
    T = m.TURN @ A([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # drawing -> Roblox
    turns, pose = {}, {}
    for i, name in enumerate(rig.names):
        up = turns[rig.names[rig.parent[i]]] if rig.parent[i] >= 0 else np.eye(3)
        if name in world:
            turns[name] = T @ world[name] @ T.T
            own = up.T @ turns[name]
            pose[name] = m.angles(own)
        else:
            own = m.turning(local.get(name, (0, 0, 0)))
            turns[name] = up @ own
            if name in local:
                pose[name] = [float(x) for x in local[name]]
    return pose


REST_UPPER = frame(ARM_LINE[3] - ARM[0], V(0.50, -0.3, -0.45))
REST_FORE = frame(WRIST - ARM_LINE[3], V(0.50, -0.3, -0.45))
REST_HAND = frame(OUT, PALM)


def arm(side, upper, fore, hand, hang=(0, -1, -0.15), curl=0):
    """World turns of one arm: directions of both halves, hand = (fingers, palm); hang = where the long fringe falls."""
    f, end = V(side, 1, 1), "l" if side > 0 else "r"
    M = np.diag(f)
    put = lambda goal, rest: M @ goal @ rest.T @ M  # solved for the left arm, mirrored afterwards
    hang = A(hang, float)
    out = {f"arm_{end}": put(frame(A(upper, float), hang), REST_UPPER), f"forearm_{end}": put(frame(A(fore, float), hang), REST_FORE), f"hand_{end}": put(frame(A(hand[0], float), A(hand[1], float)), REST_HAND)}
    if curl:
        t = math.radians(curl)
        x = CROSS
        K = A([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
        out[f"fingers_{end}"] = out[f"hand_{end}"] @ M @ (np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K) @ M
    return out


def bend(shoulder, goal, pole):
    """Directions of both halves of an arm so that the wrist gets to `goal`, the elbow sinks towards `pole`."""
    a, c = np.linalg.norm(ARM_LINE[3] - ARM[0]), np.linalg.norm(WRIST - ARM_LINE[3])
    way = goal - shoulder
    far = min(np.linalg.norm(way), (a + c) * 0.995)
    way = unit(way)
    pole = unit(pole - way * (pole @ way))
    angle = math.acos((a * a + far * far - c * c) / (2 * a * far))
    upper = way * math.cos(angle) + pole * math.sin(angle)
    return upper, unit(way * far - upper * a)


def collar(much, local):
    """+ opens the rays to the front, - lays them back."""
    for i in range(len(RAYS)):
        o = ray_line(i)[3]
        axis = np.cross(o, V(0, 0, 1))
        t = math.radians(much * (1 + 0.18 * math.sin(i * 2.1)))
        K = A([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
        T = m.TURN @ A([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
        local[f"ray_{RAY_BONE[i]}"] = m.angles(T @ (np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K) @ T.T)
    return local


def poses(rig):
    hero = {}
    for s_ in (1, -1):  # the large picture: one arm a little higher than the other
        up, low = bend(V(0.46, 1.80, 0.02), V(1.80, 1.53 + 0.20 * (s_ < 0), 0.80), V(0, -0.30, -1))
        hero.update(arm(s_, up, low, (V(0.25, 0.45, 0.75), V(-0.25, 0.80, -0.35))))
    shy = {}
    for s_ in (1, -1):  # both hands side by side before the sun, the backs to the front
        up, low = bend(V(0.46, 1.80, 0.02), V(0.64, 1.02 + 0.05 * s_, 1.00 + 0.05 * s_), V(0.9, -0.5, 0.1))
        shy.update(arm(s_, up, low, ((-0.52, 0.80, 0.10), (-0.25, -0.05, -1)), (0.45, -0.85, -0.2), 4))
    go = {}
    for s_, up, low in ((1, (0.55, -0.55, -0.45), (0.25, -0.72, -0.62)), (-1, (0.60, -0.62, 0.20), (0.22, -0.90, 0.25))):
        go.update(arm(s_, up, low, ((0.05, -0.8, -0.55) if s_ > 0 else (0.0, -0.9, 0.3), (-0.9, 0.0, 0.45)), (0.5, -0.3, -0.5)))
    return {
        "rest": {},
        "curious": solve(rig, hero, collar(1, {"rib_l": [0, 25, 0], "rib_r": [0, -25, 0], "head": [2, 0, 0], "lids": [4, 0, 0], "belly": [0, 0, -4], "tail_1": [0, 0, -12], "tail_2": [0, 0, -14], "tail_3": [0, 0, -10]})),
        "shy": solve(rig, shy, collar(-30, {"rib_l": [0, -8, 0], "rib_r": [0, 8, 0], "body": [-5, 0, 0], "head": [-14, 0, 0], "lids": [-34, 0, 0], "belly": [10, 0, 0], "tail_1": [16, 0, 0], "tail_2": [20, 0, 0], "tail_3": [22, 0, 0]})),
        "step": solve(rig, go, collar(-12, {"body": [-14, 0, 0], "head": [12, 0, 0], "belly": [-8, 0, 0], "tail_1": [-10, 0, 0], "tail_2": [-12, 0, 0], "tail_3": [-14, 0, 0]})),
    }


# Texture: the face gets more room, the hidden undersides less ------------------------------------------------------------------


DENSITY = {}
SHARED = 110  # so many tufts are painted on their own, the others wear the picture of the one that lies most like them


def openness(tree, p, n, reach=0.45):
    """How much of the sky over a point is free (rays against the whole animal)."""
    golden = [(math.acos(1 - 2 * (i + 0.5) / 40), i * 2.39996) for i in range(40)]
    ways = [V(math.sin(a) * math.cos(c), math.sin(a) * math.sin(c), math.cos(a)) for a, c in golden]
    ways = [w for w in ways if w @ n > 0.1]
    return sum(tree.ray_cast(Vector(p + n * 0.012), Vector(w), reach)[0] is None for w in ways) / len(ways)


def twins(all_):
    """For every face of a tuft the same face of the tuft whose picture it wears."""
    tree = BVHTree.FromPolygons([tuple(q) for q in all_["v"]], [tuple(int(x) for x in f) for f in all_["f"]])
    faces, marks, rows = [], [], []
    for i, part in enumerate(all_["parts"]):
        if not part.get("fur"):
            continue
        mine = np.flatnonzero(all_["kind"] == i)
        v, n, a = (all_[key][all_["f"][mine]].reshape(-1, all_[key].shape[1]) for key in ("v", "n", "a"))
        top = a[:, 3] < 0.5
        mark = []
        for t in (0.35, 0.7, 1.0):
            j = np.flatnonzero(top)[np.argmin(np.abs(a[top, 0] - t) + np.abs(a[top, 1]))]
            mark += [openness(tree, v[j], n[j]) * 1.4]
        mark += [n[top, 2].mean() * 0.8, float(warmth(v[top], n[top]).mean()) * 5, part["a"][0, 2] % 1 * 0.25, float(tail_shade(v[top]).mean()) * 4]
        faces.append(mine)
        marks.append(mark)
        rows.append(len(mine))
    marks, rows = A(marks), A(rows)
    marks = np.concatenate([marks, rows[:, None] * 10.0], axis=1)
    chosen = [0, int(np.argmax(rows != rows[0]))]
    d = np.minimum(*(np.linalg.norm(marks - marks[j], axis=1) for j in chosen))
    while len(chosen) < SHARED:
        j = int(np.argmax(d))
        chosen.append(j)
        d = np.minimum(d, np.linalg.norm(marks - marks[j], axis=1))
    twin = np.arange(len(all_["f"]))
    for i, mine in enumerate(faces):
        j = chosen[int(np.argmin([np.linalg.norm(marks[i] - marks[c]) for c in chosen]))]
        same = all_["a"][all_["f"][mine]][:, :, [0, 1, 3]] - all_["a"][all_["f"][faces[j]]][:, :, [0, 1, 3]]
        if np.abs(same).max() > 1e-6:
            raise RuntimeError("tufts are built differently")
        twin[mine] = faces[j]
    return twin


def part_of(all_, keep):
    """The same mesh with only some of its faces."""
    return {**all_, "f": all_["f"][keep], "kind": all_["kind"][keep]}


def bake(all_, size, path, reach, strength):
    """hero.bake, with the twins laid beside the picture while it is painted."""
    twin = twins(all_)
    own = np.flatnonzero(twin == np.arange(len(twin)))
    place = np.zeros(len(twin), int)
    place[own] = np.arange(len(own))

    def unwrap(whole_, size_, *_):
        uv = roomy_unwrap(part_of(whole_, own), size_)[place[twin]]
        uv[twin != np.arange(len(twin))] += 4.0
        return uv

    plain = h.unwrap
    h.unwrap = unwrap
    uv, colors = h.bake(all_, size, path, reach, strength)
    h.unwrap = plain
    other = twin != np.arange(len(twin))
    uv[other] -= 4.0
    for j in range(3):  # the plain colours of the twins as well
        colors[all_["f"][other, j]] = colors[all_["f"][twin[other], j]]
    return uv, colors


def roomy_unwrap(all_, size, margin=1.6, angle=62):
    """As hero.unwrap, but every face has its own density before the islands are packed."""
    ob = h._object(all_)
    k._select([ob])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=5e-6)
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin / size, correct_aspect=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    if len(ob.data.polygons) != len(all_["f"]):
        raise RuntimeError(f"faces got lost: {len(ob.data.polygons)} of {len(all_['f'])}")
    flat = np.empty(len(ob.data.loops) * 2)
    layer = ob.data.uv_layers.active.data
    layer.foreach_get("uv", flat)
    uv = flat.reshape(-1, 3, 2)
    want = DENSITY["of"](all_)
    # islands: faces that share a uv edge
    loops = np.empty(len(ob.data.loops), int)
    ob.data.loops.foreach_get("vertex_index", loops)
    loops = loops.reshape(-1, 3)
    boss = np.arange(len(uv))

    def find(i):
        while boss[i] != i:
            boss[i] = boss[boss[i]]
            i = boss[i]
        return i

    seen = {}
    for i in range(len(uv)):
        for j in range(3):
            ends = sorted((int(loops[i, x]), *np.round(uv[i, x], 6)) for x in (j, (j + 1) % 3))
            key = tuple(ends[0] + ends[1])
            if key in seen and abs(want[i] - want[seen[key]]) < 1e-6:  # room changes at a seam
                boss[find(i)] = find(seen[key])
            seen[key] = i
    group = A([find(i) for i in range(len(uv))])
    for g in np.unique(group):
        mine = group == g
        mid = uv[mine].reshape(-1, 2).mean(axis=0)
        uv[mine] = mid + (uv[mine] - mid) * want[mine][0]
    layer.foreach_set("uv", uv.reshape(-1))
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=margin / size)
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.data.uv_layers.active.data.foreach_get("uv", flat)
    uv = flat.reshape(-1, 3, 2).copy()
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    ob.data.loops.foreach_get("vertex_index", loops_ := np.empty(len(ob.data.loops), int))
    theirs, ours = co.reshape(-1, 3)[loops_.reshape(-1, 3)], all_["v"][all_["f"]]
    best, order = np.full(len(ours), 1e9), np.zeros((len(ours), 3), int)
    for turn in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        d = np.abs(theirs[:, turn] - ours).sum(axis=(1, 2))
        order[d < best] = turn
        best = np.minimum(best, d)
    bpy.data.objects.remove(ob)
    return np.take_along_axis(uv, order[:, :, None], axis=1)


def density(all_):
    """Room in the picture, 1 = normal: much for the face, hands and rays, little for what lies under the fur."""
    out = np.ones(len(all_["f"]))
    under = all_["a"][all_["f"]][:, :, 3].min(axis=1)
    for i, part in enumerate(all_["parts"]):
        mine = all_["kind"] == i
        room = part.get("room", 1.0)
        out[mine] = room(all_["v"][all_["f"][mine]].mean(axis=1)) if callable(room) else room
        if part.get("fur"):
            out[mine & (under > 0.5)] = 0.3
    return out


def body_room(p):
    w = back(both(p))
    hand = ((w - WRIST) @ OUT > -0.06) & (w[:, 0] > 1.2)
    chest = np.linalg.norm((w - C) / V(1, 1.1, 1), axis=1) < 0.48
    return np.where(hand, 1.25, np.where(chest, 1.1, 0.6))


# Build -------------------------------------------------------------------------------------------------------------------------


def head(rig):
    p = m.skin(rig, head_field, 1400, lambda q, n: np.full((len(q), 3), 0.5), ((-0.7, -1.1, 1.6), (0.7, 0.3, 2.8)), head_detail, 0.022, 0.05)
    w = back(p["v"]) - H
    jaw = (w[:, 1] < mouth_y(np.abs(w[:, 0]))) * step(w[:, 2], 0.14, 0.24)
    p["w"] = rig.only(len(p["v"]), head=1) * (1 - jaw[:, None]) + rig.only(len(p["v"]), jaw=1) * jaw[:, None]
    p["tex"], p["a"], p["room"] = lit_by_sun(head_tex, 1.1), np.zeros((len(w), 4)), 1.8
    return p


def build(folder, size=1024, paint=True):
    k.reset()
    rig = m.Rig(bones())
    grey = lambda q, n: np.full((len(q), 3), 0.5)
    body = m.skin(rig, body_field, 2550, grey, ((-2.2, -1.3, -0.4), (2.2, 0.9, 2.7)), body_detail, 0.032, 0.11)
    body["tex"], body["a"] = lit_by_sun(body_tex), np.zeros((len(body["v"]), 4))
    body["room"] = body_room
    face = head(rig)
    ray_skin, ray_glow = rays(rig)
    eye_skin, eye_glow = eyes(rig)
    fur = coat(rig, body)
    horn = [*ribs(rig), *claws(rig)]
    for p in fur:
        p["fur"], p["tex"] = True, lit_by_sun(lambda q, o, a: fur_tex(q, o, a) * tail_shade(q)[:, None], 1.0)
    for p in ray_skin:
        p["room"] = 1.45
    for p in horn:
        p["room"] = 1.3
    parts = [body, face, *ray_skin, *eye_skin, *horn, *fur]
    count = lambda ps: sum(len(p["f"]) for p in ps)
    print("BUILT body", count([body]), "head", count([face]), "rays", count(ray_skin), "cracks", count(ray_glow), "eyes", count(eye_skin + eye_glow), "horn", count(horn), "fur", count(fur), "tufts", len(fur))
    all_, shine = h.whole(parts), h.whole([*sun(rig), *ray_glow, *eye_glow])
    if paint:
        DENSITY["of"] = density
        uv, colors = bake(all_, size, folder / "solmellow_skin.png", 0.40, 0.62)
    low, high = min(all_["v"][:, 2].min(), shine["v"][:, 2].min()), all_["v"][:, 2].max()
    grow = HEIGHT / (high - low)
    for q in (all_["v"], shine["v"], rig.joint):
        q -= (0, 0, low)
        q *= grow
    extent = all_["v"].max(axis=0) - all_["v"].min(axis=0)
    total = len(all_["f"]) + len(shine["f"])
    info = {"species": "solmellow", "height": HEIGHT, "triangles": total, "size": [round(float(extent[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    if paint:
        h.export(folder, "solmellow_skin", all_, uv, colors, rig, {**info, "material": "SmoothPlastic"})
    else:
        (folder / "solmellow_skin.json").write_text(json.dumps(m.to_json("solmellow_skin", all_, rig, info), separators=(",", ":")))
    (folder / "solmellow_glow_skin.json").write_text(json.dumps(m.to_json("solmellow_glow_skin", shine, rig, {**info, "material": "Neon"}), separators=(",", ":")))
    write_rig(folder, rig, total, info["size"])
    (folder / "fit.json").write_text(json.dumps({pose: [0, 0, float(0.9 * low - 0.9 / grow * lift), float(0.9 / grow)] for pose, lift in (("rest", 0.14), ("hero", 0.0))}))
    print("BUILT", info, "points", len(all_["v"]), "+", len(shine["v"]), "glow triangles", len(shine["f"]), "bones", len(rig.names))


def write_rig(folder, rig, total, size):
    old = json.loads((m.ROOT / "world/rigs/solmellow.json").read_text())
    table = poses(rig)
    old.update(
        triangles=total, size=size, poses={name: {bone: [round(x, 1) + 0.0 for x in a] for bone, a in pose.items() if any(abs(x) > 0.05 for x in a)} for name, pose in table.items()},
        bones={n: {"parent": rig.names[rig.parent[i]] if rig.parent[i] >= 0 else None, "joint": [round(float(x), 3) + 0.0 for x in m.TURN @ rig.joint[i]], "for": rig.why[i]} for i, n in enumerate(rig.names)},
        root_move={"rest": [0, 0.14, 0], "curious": [0, 0, 0], "shy": [0, 0, 0], "step": [0, 0, 0]}, blink={"lids": [-86, 0, 0]},
    )
    (folder / "solmellow_rig.json").write_text(json.dumps(old, indent=1))


def look(folder, what, pose="rest", tag="", size=480):
    data, shine, rig = (json.loads((folder / f"solmellow_{q}.json").read_text()) for q in ("skin", "glow_skin", "rig"))
    picture = folder / "solmellow_skin.png" if "uv" in data else None
    layers = [(data, rig["poses"][pose], rig["root_move"][pose], None, picture, False), (shine, rig["poses"][pose], rig["root_move"][pose], None, None, True)]
    zoom = (("face", (0.0, -0.45, 2.45), 0.62, 30, 2), ("chest", (0.0, -0.35, 1.72), 0.55, 20, -4))
    h.pictures(folder / "look", f"solmellow{tag}", layers, (0, -0.1, 1.85), 2.0, what, size, zoom if pose == "rest" else ())


if __name__ == "__main__":
    words = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(words[0])
    out.mkdir(parents=True, exist_ok=True)
    if "look" not in words and "rig" not in words:
        build(out, paint="form" not in words)
    if "rig" in words:  # only the poses anew
        data = json.loads((out / "solmellow_skin.json").read_text())
        write_rig(out, m.Rig(bones()), data["info"]["triangles"], data["info"]["size"])
    look(out, ("form",) if "form" in words else ("done", "grey"))
    if "poses" in words:
        for pose in ("curious", "shy", "step"):
            look(out, ("form" if "form" in words else "done",), pose, "_" + pose)
    if "night" in words:
        look(out, ("night",))
        look(out, ("night",), "curious", "_curious")
