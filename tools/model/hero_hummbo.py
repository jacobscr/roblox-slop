"""Hero piece Hummbo (rare), after docs/konzept-art/hummbo.png. Two meshes: hummbo_skin (texture) and hummbo_glow_skin (Neon, vertex colours).

  blender -b --factory-startup --python tools/model/hero_hummbo.py -- OUT_DIR [form|paint|look|moods]

Places and sizes come from tools/concept/species/hummbo.py. Wanted departures from the drawing, after the blind check of his black outline:
  1. head 1.4 times larger on a short narrow neck, above the shoulder line, two eye domes that bump the outline;
  2. feelers 1.5 times longer, bent outwards;
  3. drum about a tenth smaller, flatter from front to back, narrow at the waist, deeper notches between the rings, thicker hoop;
  4. legs without thorns: full thigh, one soft knee, slim ankle, small flat pad with two toes; the front pair stands outside the hoop, the hind pair behind the drum;
  5. the ruff is long soft tufts of uneven length, over the shoulder, up the neck and round the back of the head;
  6. wings broader and rounder; front pair up, hind pair flat and swept back, so they part in the side view;
  7. the two big eyes are bright painted rings around a dark pupil with a light, and they have lids (the sheet has plain glowing dots); they are not Neon, so they stay alive when the drum goes dark.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_flock as q_
import kit as k
import meadow_animals_a as m
import species as s_
from hero_flock import at
from species import both, cone, ell, step, su

A, unit, hexa, lay = np.array, h.unit, h.hexa, h.lay
RING, DARK, FUR, WING = (hexa(c) for c in ("B87F2C", "3A2A20", "7F5A2A", "D9C48E"))
GOLD, UMBER, SOOT, HORN = hexa("D6A04A"), hexa("8A5A20"), hexa("221817"), hexa("5A4332")
HOT, WARM = hexa("E8681F"), hexa("D24F12")  # Neon brightens them
TAU = math.tau


def rot(axis, deg):
    return A(m.Matrix.Rotation(math.radians(deg), 3, m.Vector(axis)))


SWING = rot((1, 0, 0), -10)  # axes of the drawing
TOP = A((0, 1.33, -0.05))
WIDE, LONG, FLAT, HOOP = 0.595, 1.24, 0.84, 0.425  # drum: half width, height, depth against width, radius of the hoop
FACE = SWING @ rot((1, 0, 0), 3)
MID = SWING @ A((0, -0.60, 0.515)) + TOP
drum_at = lambda x, y, z: at(*(SWING @ A((x, y, z)) + TOP))
face_at = lambda x, y, z: at(*(FACE @ A((x, y, z)) + MID))
H, BIG = A((0, 1.95, 0.50)), 1.4
Hx = lambda x, y, z: at(H[0] + x * BIG, H[1] + y * BIG, H[2] + z * BIG)
EYE, EYE_R, LOOK = Hx(0.140, 0.052, 0.108), 0.102, unit(at(0.42, 0.10, 1))
COUNT = 6


# The drum ----------------------------------------------------------------------------------------------------------------------


def barrel(v):
    return WIDE * math.sin(math.pi * min(max(0.065 + 0.885 * v, 0), 1)) ** 0.66


def lathe(rig, rows, sides, bone, tex=None, color=(0.5, 0.5, 0.5), number=0.0, dent=0.0, lit=True, close=False):
    """Rows (v, factor of the barrel radius, mark). a = (around, mark, v, number)."""
    v, a, f = [], [], []
    for height, wide, mark in rows:
        for i in range(sides):
            t = i / sides * TAU
            r = barrel(height) * wide * (1 + dent * math.sin(5 * t + 9 * number))
            v.append(drum_at(math.sin(t) * r, -height * LONG, math.cos(t) * r * FLAT))
            a.append((i / sides, mark, height, number))
    for j in range(len(rows) - 1):
        for i in range(sides):
            f.append((j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i))
    if close:
        v.append(drum_at(0, -rows[-1][0] * LONG - 0.015, 0))
        a.append((0, rows[-1][2], rows[-1][0], number))
        f += [((len(rows) - 1) * sides + i, (len(rows) - 1) * sides + (i + 1) % sides, len(v) - 1) for i in range(sides)]
    v = A(v)
    p = m.part(v, f, color, rig.only(len(v), **{bone: 1}), lit=lit)
    q = p["f"][sides]
    if np.cross(p["v"][q[1]] - p["v"][q[0]], p["v"][q[2]] - p["v"][q[0]]) @ (p["v"][q[0]] - drum_at(0, -rows[0][0] * LONG, 0)) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["a"] = A(a, float)
    if tex:
        p["tex"] = tex
    return p


def ring_tex(p, n, a):
    f, v, number = a[:, 1], a[:, 2], a[:, 3]
    w = h.noise(p, 2.6, 4)
    c = np.tile(RING, (len(p), 1))
    c = lay(c, GOLD, step(f + 0.05 * w, 0.20, 0.25) * (1 - step(f + 0.05 * w, 0.44, 0.49)) * 0.85)  # a calm light band on the swell
    c = lay(c, UMBER, step(f + 0.05 * w, 0.64, 0.68) * 0.9)
    c = lay(c, UMBER * 0.72, step(f, 0.80, 0.83))
    d, edge, who = h.cells(p * (7, 7, 16), 1.0, 7)  # short scars along the ring
    nick = (who > 0.80) * (1 - step(d, 0.20, 0.26)) * step(f, 0.22, 0.26) * (1 - step(f, 0.74, 0.78))
    c = lay(c, UMBER * 0.9, nick * 0.9)
    c = lay(c, SOOT, step(v + 0.006 * w, 0.915, 0.922))
    return lay(c, DARK, 1 - step(v, 0.05, 0.055))


def drum(rig):
    skin, glow = [], []
    for j in range(COUNT):
        bone = "belly_2" if j == COUNT - 1 else "belly_1"
        rows = [((j + f) / COUNT, wide, f) for f, wide in ((-0.02, 0.935), (0.10, 0.995), (0.34, 1.075), (0.72, 1.100), (0.865, 1.060), (0.85, 0.945))]
        if j == COUNT - 1:
            rows = rows[:3] + [((j + 0.6) / COUNT, 1.06, 0.6), ((j + 0.85) / COUNT, 1.03, 0.85), ((j + 0.97) / COUNT, 0.86, 0.97)]
        skin.append(lathe(rig, rows, 22, bone, ring_tex, number=j, dent=0.010, close=j == COUNT - 1))
        if j < COUNT - 1:
            glow.append(lathe(rig, [((j + f) / COUNT, 0.985, f) for f in (0.84, 1.07)], 22, bone, color=WARM, number=j, lit=False))
    return skin, glow


def rim(rig):
    """Hard hoop that holds the drum skin, lashed eleven times."""
    sides, ring = 60, 7
    v, a = [], []
    for i in range(sides):
        t = i / sides * TAU
        for j in range(ring):
            q = j / ring * TAU
            r = HOOP + 0.074 * math.cos(q)
            v.append(face_at(math.sin(t) * r, math.cos(t) * r * 1.02, 0.045 + 0.095 * math.sin(q) - 0.85 * (math.sin(t) * HOOP) ** 2 - 0.35 * (math.cos(t) * HOOP) ** 2))
            a.append((t * 11, q, 0, 0))
    f = [(i * ring + j, ((i + 1) % sides) * ring + j, ((i + 1) % sides) * ring + (j + 1) % ring, i * ring + (j + 1) % ring) for i in range(sides) for j in range(ring) if j not in (3, 4)]  # without the strips under the drum skin
    p = m.part(v, f, DARK, rig.only(len(v), belly_1=1))
    if p["n"][ring // 4 + 1] @ (face_at(0, 0, 1) - face_at(0, 0, 0)) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]

    def tex(q, n, x):
        local = (q - face_at(0, 0, 0)) @ A([face_at(1, 0, 0) - face_at(0, 0, 0), face_at(0, 1, 0) - face_at(0, 0, 0)]).T
        t = np.arctan2(local[:, 0], local[:, 1])
        c = np.tile(DARK, (len(q), 1))
        c = lay(c, HORN, step(n[:, 2] + 0.1 * h.noise(q, 3, 2), 0.35, 0.45) * 0.8)
        band = np.cos(t * 11)
        gold = lay(np.tile(RING, (len(q), 1)), GOLD, step(n[:, 2], 0.30, 0.42) * 0.9)
        c = lay(c, SOOT, step(band, 0.55, 0.60) * 0.8)
        return lay(c, gold, step(band, 0.68, 0.72))
    p["a"], p["tex"] = A(a, float), tex
    return p


SKIN = HOOP - 0.022


def skin_z(x, y):
    """Height of the drum skin over its hoop."""
    v = np.hypot(x, y / 1.02) / SKIN
    return 0.098 + 0.080 * (1 - v ** 2) - 0.85 * x ** 2 - 0.35 * y ** 2


def bulge(rig, v):
    return lambda w: q_.chained(rig, len(v), ("belly_1", "drum"), (np.clip(1 - A(w) ** 2, 0, 1),))


def membrane(rig):
    """Glowing skin, and on it dark lacing and two rings as raised strips."""
    sides, rows = 22, (0.30, 0.56, 0.80, 1.0)
    v, c, w = [face_at(0, 0, skin_z(0, 0))], [HOT], [0]
    for r in rows:
        for i in range(sides):
            t = i / sides * TAU
            x, y = math.sin(t) * r * SKIN, math.cos(t) * r * SKIN * 1.02
            v.append(face_at(x, y, skin_z(x, y)))
            c.append(HOT * (1 - r * 0.7) + WARM * r * 0.7)
            w.append(r)
    f = [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)]
    f += [(1 + j * sides + i, 1 + (j + 1) * sides + i, 1 + (j + 1) * sides + (i + 1) % sides, 1 + j * sides + (i + 1) % sides) for j in range(3) for i in range(sides)]
    out = unit(face_at(0, 0, 1) - face_at(0, 0, 0))
    glow = m.part(v, f, A(c), bulge(rig, v)(w), lit=False)
    if glow["n"][0] @ out < 0:
        glow["f"], glow["n"] = glow["f"][:, ::-1], -glow["n"]
    strips = []

    def strip(points, half, closed=False, high=0.012):
        pts = A(points, float)
        v, w, f, n = [], [], [], len(pts)
        for i in range(n):
            ahead = unit(pts[(i + 1) % n if closed else min(i + 1, n - 1)] - pts[i - 1 if closed else max(i - 1, 0)])
            side = A((ahead[1], -ahead[0]))
            for e, lift in ((-1, 0.002), (0, high), (1, 0.002)):
                x, y = pts[i] + side * e * half[i]
                v.append(face_at(x, y, skin_z(x, y) + lift))
                w.append(min(np.hypot(x, y) / SKIN, 1))
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            f += [(3 * i + e, 3 * i + e + 1, 3 * j + e + 1, 3 * j + e) for e in (0, 1)]
        p = m.part(v, f, hexa("A0521C"), bulge(rig, v)(w))
        if p["n"][1] @ out < 0:
            p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
        p["a"] = np.zeros((len(v), 1))
        p["tex"] = lambda q, n, a: lay(np.tile(hexa("8E4416"), (len(q), 1)), hexa("B8682A"), step(n[:, 2], 0.25, 0.45) * 0.8)
        strips.append(p)
    for i in range(22):
        v = np.linspace(0.57, 0.965, 3)
        t = (i + 0.5 + 0.25 * np.sin(v * 7)) / 22 * TAU
        strip(np.stack([np.sin(t) * v * SKIN, np.cos(t) * v * SKIN * 1.02], axis=1), SKIN * v * (0.020 + 0.040 * v))
    for r, half, wave in ((0.56, 0.0075, 0.0), (0.30, 0.0070, 0.012)):
        t = np.linspace(0, TAU, 25)[:-1]
        rr = (r + wave * np.sin(5 * t)) * SKIN
        strip(np.stack([np.sin(t) * rr, np.cos(t) * rr * 1.02], axis=1), np.full(24, half), True, 0.009)
    return strips, glow


# Shoulder and head --------------------------------------------------------------------------------------------------------------


def chest_field(p):
    q = both(p)
    d = su(0.10, ell(p, at(0, 1.52, 0.02), (0.34, 0.37, 0.24)), ell(p, at(0, 1.38, -0.04), (0.23, 0.22, 0.16)), ell(q, at(0.20, 1.60, -0.06), (0.16, 0.20, 0.12)))
    d = su(0.07, d, cone(p, at(0, 1.38, -0.04), at(0, 1.20, -0.04), 0.195, 0.165))  # waist, reaches into the drum
    return su(0.08, d, cone(p, at(0, 1.58, 0.16), at(0, 1.84, 0.42), 0.155, 0.110))  # neck


def chest_weights(rig):
    def share(v):
        w = q_.chained(rig, len(v), ("body", "head"), (step(v @ unit(at(0, 0.7, 0.7)), 1.36, 1.52),))
        low = step(1.37 - v[:, 2], 0.0, 0.12)[:, None]
        return w * (1 - low) + rig.only(len(v), belly_1=1) * low
    return share


def head_field(p):
    q = both(p)
    B = BIG
    d = ell(p, Hx(0, 0, 0), (0.190 * B, 0.175 * B, 0.165 * B))
    d = su(0.09, d, ell(p, Hx(0, -0.085, 0.085), (0.105 * B, 0.090 * B, 0.075 * B)))  # soft muzzle
    jaw = cone(q, Hx(0.060, -0.125, 0.118), Hx(0.046, -0.163, 0.152), 0.040 * B, 0.030 * B)
    d = su(0.04, d, jaw)
    d = su(0.06, d, np.linalg.norm(q - EYE + LOOK * 0.018, axis=1) - EYE_R * 1.13)  # dome
    return s_.cut(0.015, d, np.linalg.norm(q - EYE - LOOK * 0.030, axis=1) - EYE_R * 1.02)


def fur_tex(p, n, a):
    c = np.tile(FUR, (len(p), 1))
    c = lay(c, DARK, step(1.40 - p[:, 2], 0, 0.02))
    c = lay(c, FUR * 0.68, step(-n[:, 2], 0.0, 0.2) * 0.9)
    return lay(c, FUR * 1.25, step(n[:, 2], 0.6, 0.75) * 0.6)


def dark_tex(p, n, a):
    w = h.noise(p, 3, 6)
    c = np.tile(DARK, (len(p), 1))
    c = lay(c, HORN, step(n[:, 2] + 0.12 * w, 0.34, 0.44) * 0.85)
    c = lay(c, HORN * 1.3, step(n[:, 2] + 0.12 * w, 0.80, 0.88) * 0.6)
    return lay(c, SOOT, step(-n[:, 2] + 0.1 * w, 0.22, 0.34) * 0.85)


def head_tex(p, n, a):
    c = dark_tex(p, n, a)
    x, y, z = p[:, 0], p[:, 2] - H[1], -p[:, 1] - H[2]
    c = lay(c, FUR, (1 - step(np.abs(x) - 0.042 + 0.10 * np.maximum(y, 0), 0.0, 0.008)) * step(y, 0.03, 0.045) * 0.85)  # light blaze on the brow
    low = step(-y, 0.225, 0.235)
    return lay(c, FUR * 0.9, low * 0.7)  # worn tips of the jaws


def tufts():
    """Places of the ruff: (foot, way out, way of the hair, length, half width)."""
    out, golden = [], math.pi * (3 - math.sqrt(5))
    for j in range(114):  # shoulder
        y = 1 - 2 * (j + 0.5) / 114
        r = math.sqrt(1 - y * y)
        way = unit(at(math.cos(j * golden) * r, y, math.sin(j * golden) * r))
        lo, hi = 0.0, 1.0
        for _ in range(24):
            mid = (lo + hi) / 2
            inside = chest_field((at(0, 1.52, 0.0) + way * mid)[None])[0] < 0
            lo, hi = (mid, hi) if inside else (lo, mid)
        q = at(0, 1.52, 0.0) + way * lo
        n = s_.slope(chest_field, q[None])[0]
        x, high, z = q[0], q[2], -q[1]
        if high < 1.44 or (z > 0.10 and (abs(x) < 0.20 or high < 1.52)) or n[2] < -0.35 or z > 0.24:
            continue
        flow = at(x * 1.5 + 0.35 * math.sin(j * 5.1), -0.05 + 0.25 * math.sin(j * 3.7), -0.85)
        out.append((q, n, flow, 0.335 + 0.085 * math.sin(j * 2.4), 0.052 + 0.008 * math.sin(j * 1.3), 0.42 + 0.16 * math.sin(j * 4.3)))
    a, b = at(0, 1.58, 0.16), at(0, 1.84, 0.42)
    axis = unit(b - a)
    side, top = at(1, 0, 0), unit(np.cross(at(1, 0, 0), axis))
    top = top if top[2] > 0 else -top
    for row, (place, count, long, flare) in enumerate(((0.16, 11, 0.29, 0.45), (0.46, 12, 0.28, 0.62), (0.74, 13, 0.27, 0.95))):  # up the neck, the last ring stands like a collar
        for i in range(count):
            t = (i + 0.5 * (row % 2)) / count * TAU + 0.10 * math.sin(i * 3.3 + row)
            n = side * math.sin(t) + top * math.cos(t)
            q = q_.land(chest_field, a + (b - a) * place + n * 0.13, 6)[0]
            below = max(-math.cos(t), 0)  # shorter under the chin
            out.append((q, n, -axis + at(0.30 * math.sin(i * 4.7), 0, 0), long * (1 - 0.38 * below) * (1 + 0.20 * math.sin(i * 2.9 + row)), 0.046 + 0.006 * math.sin(i * 1.7), flare))
    return out


def locks(rig):
    """Long soft tufts of hair. a = (along, number)."""
    v, f, a, normal = [], [], [], []
    places = tufts()
    for j, (q, n, flow, size, wide, lift) in enumerate(places):
        flow = unit(flow - n * (flow @ n))
        ahead = unit(flow + n * lift)
        side = unit(np.cross(n, flow))
        up = np.cross(ahead, side)
        up = up if up @ n > 0 else -up
        base, droop = len(v), at(0, -0.05, 0) * size / 0.3
        for along, half, thick in ((-0.12, 0.85, 0.016), (0.42, 1.0, 0.036)):  # full in the middle, a soft point
            e = q + ahead * size * along + droop * max(along, 0) ** 2
            v += [e - side * wide * half, e + up * thick, e + side * wide * half]
            normal += [unit(up - side * 0.9), up, unit(up + side * 0.9)]
            a += [(along, j)] * 3
        v.append(q + ahead * size + droop)
        normal.append(unit(up + ahead))
        a.append((1.0, j))
        under = len(v)
        v += [v[base + s] for s in (0, 2, 3, 5, 6)]
        normal += [-up] * 5
        a += [(-0.10, j)] * 2 + [(0.42, j)] * 2 + [(1.0, j)]
        faces = [(base + s, base + s + 1, base + s + 4, base + s + 3) for s in (0, 1)]
        faces += [(base + 3, base + 4, base + 6), (base + 4, base + 5, base + 6), (under, under + 2, under + 3, under + 1), (under + 2, under + 4, under + 3)]
        for g in faces:
            p0, p1, p2 = (A(v[g[t]]) for t in (0, 1, 2))
            f.append(g if np.cross(p1 - p0, p2 - p0) @ normal[g[0]] > 0 else g[::-1])
    roots = np.repeat(A([e[0] for e in places]), 12, axis=0)  # every tuft moves as one with the skin it stands on
    p = m.part(v, f, FUR, chest_weights(rig)(roots), normal)

    def tex(q, n, a):
        t, shade = a[:, 0], 0.5 + 0.5 * np.sin(np.round(a[:, 1]) * 1.9)
        c = FUR * (0.80 + 0.30 * shade)[:, None]
        c = lay(c, FUR * 0.50, (1 - step(t, 0.0, 0.45)) * 0.9)
        c = lay(c, FUR * 1.25, step(t, 0.35, 0.80) * 0.6)
        c = lay(c, RING, step(t, 0.60, 1.0) * 0.75)
        return lay(c, FUR * 0.5, step(-n[:, 2], 0.3, 0.5) * 0.5)
    p["a"], p["tex"] = A(a, float), tex
    print(" line locks", len(places))
    return p


def spike(rig, start, way, long, thick, bend, share, color):
    """Small curved thorn with three sides."""
    way, bend = unit(way), A(bend, float)
    x = unit(np.cross(way, (0.31, 0.5, 0.81)))
    y = np.cross(way, x)
    v = []
    for along, r in ((0.0, 1.0), (0.5, 0.72)):
        c = A(start) + way * long * along + bend * along ** 2
        v += [c + (x * math.cos(t) + y * math.sin(t)) * thick * r for t in (0, TAU / 3, TAU * 2 / 3)]
    v.append(A(start) + way * long + bend)
    f = [(i, (i + 1) % 3, 3 + (i + 1) % 3, 3 + i) for i in range(3)] + [(3 + i, 3 + (i + 1) % 3, 6) for i in range(3)]
    p = m.part(v, f, color, share(len(v)))
    mid = (A(v[0]) + v[1] + v[2]) / 3
    if p["n"][0] @ (v[0] - mid) < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["a"], p["tex"] = np.zeros((len(v), 1)), dark_tex
    return p


def feeler(rig):
    pts = [at(*(H + q)) for q in ((0.105, 0.17, 0.05), (0.25, 0.47, 0.15), (0.55, 0.68, 0.24), (0.89, 0.57, 0.30))]
    path = q_.spline([[*p, r] for p, r in zip(pts, (0.038, 0.030, 0.024, 0.013))], 11)
    parts = [q_.tube(rig, path[:, :3], path[:, 3], 7, lambda v, a: rig.only(len(v), feeler_l=1), dark_tex, caps=(False, True))]
    fine = q_.spline([[*p, 0] for p in pts], 20)[:, :3]
    for i in range(8, 20):
        if i % 4 == 3:
            continue
        d = unit(fine[min(i + 1, 19)] - fine[i - 1])
        g = unit(at(0, -1, 0) * 0.95 + d * 0.5 + at(0.15, 0, 0))
        long = 0.075 + 0.175 * math.sin(math.pi * (i - 7) / 13)
        parts.append(spike(rig, fine[i], g, long, 0.019, d * 0.04, lambda n: rig.only(n, feeler_l=1), DARK))
    return parts


def small_eyes(rig):
    parts = []
    x, y = unit(np.cross((0, 0, 1), LOOK)), None
    y = np.cross(LOOK, x)
    for dx, dy, r in ((-0.020, 0.150, 0.036), (-0.122, 0.090, 0.031), (0.118, 0.098, 0.030), (-0.125, -0.075, 0.027)):
        q, n = q_.land(head_field, EYE + LOOK * 0.05 + x * dx + y * dy)
        v, f, sides = [q + n * r * 0.85], [], 14
        X = unit(np.cross(n, (0.2, 0.3, 1)))
        Y = np.cross(n, X)
        for high, wide in ((0.87, 0.50), (0.47, 0.88), (-0.10, 0.995), (-0.75, 0.66)):
            v += [q + n * r * high * 0.85 + (X * math.cos(t) + Y * math.sin(t)) * r * wide for t in np.linspace(0, TAU, sides + 1)[:-1]]
        f += [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)]
        f += [(1 + j * sides + i, 1 + (j + 1) * sides + i, 1 + (j + 1) * sides + (i + 1) % sides, 1 + j * sides + (i + 1) % sides) for j in (0, 1, 2) for i in range(sides)]
        p = m.part(v, f, WING, rig.only(len(v), head=1))
        if p["n"][0] @ n < 0:
            p["f"] = p["f"][:, ::-1]
        ball = p["v"] - q
        p["n"] = ball + n * (ball @ n)[:, None] * (1 / 0.85 ** 2 - 1)
        p["n"] /= np.linalg.norm(p["n"], axis=1)[:, None]  # round like the ball it stands for
        p["a"] = np.zeros((len(v), 1))
        p["tex"] = lambda P, N, a: lay(lay(np.tile(WING, (len(P), 1)), hexa("F3E6BE"), step(N[:, 2], 0.35, 0.5)), FUR, step(-N[:, 2], 0.45, 0.6) * 0.6)
        parts.append(p)
    return parts


LID = (40, 252, -0.30)


def eyes(rig):
    """Dark ball with lights (skin) and a glowing ring (glow), a lid above, a fixed one below."""
    ball = q_.bead(rig, "eye_l", EYE, EYE_R, LOOK, (0.055, 0.035, 0.030), (0.35, 0.16, 0.06), sides=20, light=(17, 13), end=140)
    wet = ball[0]["tex"]
    ball[0]["tex"] = lambda q, n, a: lay(wet(q, n, a), DARK * 1.05, step(0.26 - (q - EYE) @ LOOK / EYE_R, 0.0, 0.05))  # skin in the corner behind the lids
    upper = m.visor(rig, "lid_l", EYE, EYE_R, LOOK, LID[0], LID[1], HORN, SOOT, across=12, rows=7, tilt=LID[2], bulge=1.085, reach=90)
    lower = m.visor(rig, "head", EYE, EYE_R, LOOK, -46, -205, HORN, SOOT, across=12, rows=3, tilt=LID[2], bulge=1.055, reach=90)
    for p in (upper, lower):
        q_.snug(p, EYE, LOOK, LID[2], least=1.025 if p is upper else 1.045, r=EYE_R)
        p["lit"] = False
        p["a"] = (np.abs(p["c"] - SOOT).sum(axis=1) < 1e-6).astype(float)[:, None]
        corner = np.abs((p["v"] - EYE) @ unit(np.cross((0, 0, 1), LOOK))) / EYE_R
        p["a"] = p["a"] * (corner < 0.9)[:, None]  # no dark rim in the corners, it looked like a notch
        p["tex"] = lambda q, n, a: lay(lay(np.tile(DARK * 1.15, (len(q), 1)), HORN * 1.15, step(((q - EYE) / EYE_R)[:, 2], 0.45, 0.55) * 0.9), SOOT, step(a[:, 0], 0.10, 0.25))
    x = unit(np.cross((0, 0, 1), LOOK))
    y, v, c, sides = np.cross(LOOK, x), [], [], 24
    for deg, color in ((20, hexa("F7A046")), (33, hexa("F08A30")), (47, hexa("C9561A"))):
        b = math.radians(deg)
        v += [EYE + EYE_R * 1.008 * (LOOK * math.cos(b) + (x * math.cos(t) + y * math.sin(t)) * math.sin(b)) for t in np.linspace(0, TAU, sides + 1)[:-1]]
        c += [color] * sides
    f = [(j * sides + i, (j + 1) * sides + i, (j + 1) * sides + (i + 1) % sides, j * sides + (i + 1) % sides) for j in (0, 1) for i in range(sides)]
    ring = m.part(v, f, A(c), rig.only(len(v), eye_l=1), (A(v) - EYE) / (EYE_R * 1.008), lit=False)
    a, b, d = (ring["v"][ring["f"][0][t]] for t in range(3))
    if np.cross(b - a, d - a) @ LOOK < 0:
        ring["f"] = ring["f"][:, ::-1]
    for p in ball[1:]:  # the lights lie over the glowing ring
        p["v"] = EYE + (p["v"] - EYE) * 1.008
    ring["a"], ring["tex"] = np.repeat(A([[0.0], [0.5], [1.0]]), sides, axis=0), lambda q, n, a: lay(lay(np.tile(hexa("FFB45A"), (len(q), 1)), hexa("F08A30"), step(a[:, 0], 0.1, 0.5)), hexa("B84C16"), step(a[:, 0], 0.55, 1.0))
    return ball[:1] + [ring] + ball[1:2] + [upper, lower]


# Wings and legs -----------------------------------------------------------------------------------------------------------------

WINGS = {"front": (25, 1.36, 0.225, 0.04, 0.36), "hind": (-7, 1.12, 0.215, -0.16, 0.95)}  # lift, length, half width, place, sweep


def wing_frame(name):
    lift, long, half, z, back = WINGS[name]
    g = math.radians(lift)
    d = unit(A((math.cos(g), math.sin(g), -back)))
    e = unit(A((0, 0, -0.62)) + np.cross(d, (0, 0, 1)) * -0.78)
    return d, unit(e - d * (e @ d)), A((0.24, 1.66 if name == "front" else 1.56, z)), long, half


def wing(rig, name):
    """Two sheets of wing skin that meet in a thin rim; stiff leading edge. a = (across, along, number, side)."""
    d, e, root, long, half = wing_frame(name)
    X, V = np.meshgrid(A([-1, -0.80, -0.32, 0.30, 0.80, 1.0]), A([0, 0.10, 0.25, 0.42, 0.59, 0.75, 0.88, 0.965, 1.0]))

    def point(x, v):
        wide = half * np.where(v < 0.68, 0.34 + 0.66 * np.sin(np.clip(v, 0, 0.68) / 0.68 * np.pi / 2), 1 - 0.12 * ((v - 0.68) / 0.32) ** 2)
        reach = long * (v - 0.17 * (1 - np.sqrt(np.maximum(1 - (0.97 * x) ** 2, 0))) * step(v, 0.35, 1.0))
        nrm = np.cross(d, e)
        g = root + d * reach[..., None] + e * (x * wide + 0.05 * v)[..., None] + nrm * (0.05 * np.sin(np.pi * np.clip(v, 0, 1)) * (1 - x * x) + 0.016 * np.sin(x * 9) * v)[..., None] + A((0, -0.10, 0)) * (v ** 2)[..., None]
        return np.stack([g[..., 0], -g[..., 2], g[..., 1]], axis=-1)
    mid = point(X, V)
    n = np.cross(point(X + 1e-3, V) - point(X - 1e-3, V), point(X, V + 1e-3) - point(X, V - 1e-3))
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    thick = np.where(np.abs(X) > 0.99, 0.0, np.where(X < -0.5, 0.020, 0.007)) * (1.15 - 0.6 * V) * np.where(V > 0.99, 0, 1)
    v, f, normal, a, cols = [], [], [], [], X.shape[1]
    for side in (1, -1):
        first = len(v)
        v += list((mid + n * (thick * side)[..., None]).reshape(-1, 3))
        normal += list((n * side).reshape(-1, 3))
        a += [(x, t, name == "hind", side) for x, t in zip(X.ravel(), V.ravel())]
        for r in range(X.shape[0] - 1):
            for c in range(cols - 1):
                quad = [first + r * cols + c, first + r * cols + c + 1, first + (r + 1) * cols + c + 1, first + (r + 1) * cols + c]
                p0, p1, p2 = (v[quad[j]] for j in (0, 1, 2))
                f.append(quad if np.cross(p1 - p0, p2 - p0) @ normal[quad[0]] > 0 else quad[::-1])
    p = m.part(v, f, WING, rig.only(len(v), **{f"wing_{name}_l": 1}), normal)
    p["a"], p["tex"] = A(a, float), wing_tex
    return p


def wing_tex(p, n, a):
    x, v, number, side = a.T
    w = h.noise(p, 4, 9)
    c = np.tile(WING, (len(p), 1))
    c = lay(c, hexa("EFE0B2"), step(x + 0.25 * np.sin(v * 6) + 0.08 * w, -0.25, -0.19) * (1 - step(x + 0.1 * w, 0.30, 0.36)) * 0.85)
    c = lay(c, hexa("C2A769"), (1 - step(v + 0.04 * w, 0.24, 0.30)) * 0.8)
    _, edge, _ = h.cells(np.stack([x * 1.5, v * 6.5, number * 11.0 + 0.5], axis=1), 1.0, 3, 0.8)
    c = lay(c, FUR, 1 - step(edge, 0.030, 0.045))
    gold = step(v, 0.79 + 0.05 * np.cos(x * 7), 0.80 + 0.05 * np.cos(x * 7)) * (1 - step(v, 0.90, 0.91))
    c = lay(c, lay(np.tile(RING, (len(p), 1)), GOLD, step(w, 0.1, 0.25) * 0.5), gold * 0.9)
    for d, half in ((np.abs(x + 0.15), 0.045 * (1.1 - v)), (np.abs(x - 0.45 + 0.3 * v), np.full(len(x), 0.030))):
        c = lay(c, DARK, 1 - step(d - half, 0.0, 0.02))
    rim = np.maximum.reduce([step(-x, 0.82 + 0.03 * np.cos(v * 20), 0.85 + 0.03 * np.cos(v * 20)), step(v + 0.012 * np.cos(x * 9), 0.945, 0.955), step(x, 0.94, 0.965), 1 - step(v, 0.10, 0.13)])
    c = lay(c, DARK, rim)
    return np.where((side < 0)[:, None], c * (0.86, 0.84, 0.84), c)


LEGS = {"front": [(0.22, 1.43, 0.16), (0.62, 1.44, 0.46), (0.77, 0.80, 0.58)], "mid": [(0.24, 1.42, 0.02), (0.78, 1.45, 0.04), (0.97, 0.76, 0.06)], "hind": [(0.20, 1.42, -0.14), (0.52, 1.44, -0.53), (0.68, 0.80, -0.80)]}
LEGS = {key: [at(*p) for p in value] for key, value in LEGS.items()}


def leg(rig, name):
    """Hanging leg in one skin: full thigh, soft knee, slim ankle, and a small flat pad with two toes."""
    hip, knee, foot = LEGS[name]
    a, b = unit(knee - hip), unit(foot - knee)
    rows = [(0.0, 0.090), (0.50, 0.088), (0.80, 0.068), (0.95, 0.064), (1.09, 0.062), (1.32, 0.056), (1.55, 0.046), (1.78, 0.034), (1.97, 0.029)]

    def share(v, t):
        return q_.chained(rig, len(v), (f"leg_{name}_l", f"shin_{name}_l"), (q_.hinge(v, knee, hip, foot, 0.08),))

    def tex(p, n, a_):
        col = dark_tex(p, n, a_)
        d = np.linalg.norm(p - knee, axis=1)
        gold = lay(np.tile(RING, (len(p), 1)), GOLD, step(n[:, 2], 0.1, 0.6) * 0.9)
        col = lay(col, gold, 1 - step(np.abs(d - 0.135), 0.024, 0.029))
        return lay(col, FUR, step((p - foot) @ b, 0.0, 0.05) * 0.7)
    out = unit(hip * (0, 0, 0) + (foot - hip) * (1, 1, 0))
    way = unit(b * 0.9 + out * 0.75)  # the pad hangs loosely outwards
    up = unit(out - b * 0.5)
    tube = q_.limb(rig, (hip, knee, foot), rows, 8, share, tex, soften=0.10, across=np.cross(a, b) + 1e-6, caps=(False, False))
    side, parts = np.cross(up, way), [tube]
    for turn in (-0.50, 0.50):  # two flat soft toes that grow out of the ankle
        d = unit(way * math.cos(turn) + side * math.sin(turn))
        path = [foot - b * 0.045, foot + b * 0.010 + d * 0.012, foot + d * 0.085, foot + d * 0.145]
        parts.append(q_.tube(rig, path, (0.026, 0.038, 0.039, 0.022), 5, lambda v, t: rig.only(len(v), **{f"shin_{name}_l": 1}), tex, across=np.cross(up, d), caps=(False, True), squeeze=0.68))
    return parts


BONES = [("body", None, at(0, 1.50, 0), "root: shoulder, hovers and sags after every note"), ("head", "body", at(0, 1.60, 0.34), "small head, tilts while it listens"),
         ("belly_1", "body", at(0, 1.36, -0.05), "the drum hangs here, swings after every move, tips forward when it lands"), ("belly_2", "belly_1", drum_at(0, -LONG * 5 / 6, 0), "tip of the drum, curls"),
         ("drum", "belly_1", face_at(0, 0, 0.12), "drum skin: move it along z to let it bulge (forward = -z) in time with the hum")]
for end, j in (("l", 1), ("r", -1)):
    f_ = lambda p: A(p) * (j, 1, 1)
    BONES += [(f"eye_{end}", "head", f_(EYE), "looks around"), (f"lid_{end}", "head", f_(EYE), "blinks"), (f"feeler_{end}", "head", f_(at(*(H + (0.105, 0.17, 0.05)))), "comb feeler, swings")]
    for name in ("front", "hind"):
        BONES.append((f"wing_{name}_{end}", "body", f_(at(*wing_frame(name)[2])), f"{name} wing, beats around rz, the pairs one after the other"))
    for name in ("front", "mid", "hind"):
        BONES += [(f"leg_{name}_{end}", "body", f_(LEGS[name][0]), f"{name} leg, hangs in flight"), (f"shin_{name}_{end}", f"leg_{name}_{end}", f_(LEGS[name][1]), "knee")]


def deepest(data, turns, offset, moves, grow, low):
    """How deep legs, wings and feelers stick in the drum in a pose: {bone: studs}."""
    names = [b["name"] for b in data["bones"]]
    v = A(m.posed(data, turns, offset, moves)[0])
    turn, move, joint = q_.chain_of(data, turns, offset, moves)
    i = names.index("belly_1")
    rest = ((v - move[i]) @ turn[i] + joint[i]) @ m.TURN  # back into the place the drum has at rest, axes of Blender
    rest = (rest / grow + (0, 0, low)) @ A([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).T
    rest = np.stack([rest[:, 0], rest[:, 1], rest[:, 2]], axis=1)
    local = (rest - TOP) @ SWING
    high = -local[:, 1] / LONG
    wide = A([barrel(t) if 0 <= t <= 1 else 0 for t in high]) * 1.05
    deep = wide - np.hypot(local[:, 0], local[:, 2] / FLAT)
    front = (rest - MID) @ FACE
    hoop = (np.hypot(front[:, 0], front[:, 1]) < HOOP + 0.07) & (np.abs(front[:, 2] + 0.85 * front[:, 0] ** 2 + 0.35 * front[:, 1] ** 2 - 0.02) < 0.10)
    out = {}
    for j, w in enumerate(data["w"]):
        name = names[w[0][0] - 1]
        if name.startswith(("leg", "shin", "wing", "feeler", "head")):
            d = max(float(deep[j]), 0.05 if hoop[j] else 0)
            if d > 0.01:
                out[name] = max(out.get(name, 0), round(d, 3))
    return out


def build(folder, form=False):
    k.reset()
    rig = m.Rig(BONES)
    chest = q_.skin(rig, chest_field, 200, fur_tex, ((-0.6, -0.75, 1.0), (0.6, 0.6, 2.0)), lambda p: np.zeros(len(p)), 0.035, chest_weights(rig))
    head = q_.skin(rig, head_field, 685, head_tex, ((-0.5, -1.05, 1.5), (0.5, -0.1, 2.4)), lambda p: np.maximum(step(0.19 - np.linalg.norm(both(p) - EYE, axis=1), 0, 0.05) * 0.8, step(H[1] - 0.17 - p[:, 2], 0, 0.05) * step(-p[:, 1] - H[2], 0, 0.05) * 0.7), 0.016, lambda v: rig.only(len(v), head=1))
    rings, gaps = drum(rig)
    strips, glow_skin = membrane(rig)
    eye = eyes(rig)
    one = feeler(rig) + small_eyes(rig) + eye + [wing(rig, "front"), wing(rig, "hind")] + leg(rig, "front") + leg(rig, "mid") + leg(rig, "hind")
    hair = locks(rig)
    first = len(chest["v"]) + len(head["v"]) + len(hair["v"])
    parts = [chest, head, hair, rim(rig)] + rings + strips + one + [q_.mirror(p, rig) for p in one]
    glow = h.whole(gaps + [glow_skin])
    all_ = h.whole(parts)
    print(" line triangles:", np.bincount(all_["kind"]).tolist())
    uv, colors = q_.bake(all_, 256 if form else 1024, folder / "hummbo_skin.png", 0.35, 0.75, {})
    grow, low = 2.20 / np.ptp(all_["v"][:, 2]), all_["v"][:, 2].min()
    low_was = low
    for v in (all_["v"], glow["v"], rig.joint):
        v -= (0, 0, low)
        v *= grow
    extent = all_["v"].max(axis=0) - all_["v"].min(axis=0)
    info = {"species": "hummbo", "height": round(float(extent[2]), 2), "triangles": len(all_["f"]) + len(glow["f"]), "size": [round(float(extent[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    data = h.export(folder, "hummbo_skin", all_, uv, colors, rig, info)
    (folder / "hummbo_glow_skin.json").write_text(json.dumps(m.to_json("hummbo_glow_skin", glow, rig, {**info, "material": "Neon"}), separators=(",", ":")))
    tilt = lambda s, deg: m.blink(EYE * (s, 1, 1), LOOK * (s, 1, 1), deg, tilt=LID[2] * s)

    sad = lambda s, deg: q_.slanted(EYE * (s, 1, 1), LOOK * (s, 1, 1), deg, LID[2] * s, 16)

    def pair(**turns):
        """Angles of the left side, mirrored to the right."""
        out = {}
        for name, (x, y, z) in turns.items():
            out[f"{name}_l"], out[f"{name}_r"] = [x, y, z], [x, -y, -z]
        return out
    poses = {
        "rest": {},
        "curious": {"body": [17, 0, 0], "head": [0, 10, 16], "belly_1": [6, 0, 0], "belly_2": [4, 0, 0], **pair(wing_front=(0, 0, -30), wing_hind=(0, 0, -16), leg_front=(14, 0, 0), shin_front=(12, 0, -6), leg_mid=(0, 0, -8), shin_mid=(6, 0, -6), leg_hind=(-6, 0, 0)),
                    "leg_front_l": [40, 0, 0], "shin_front_l": [26, 0, -6], "feeler_l": [-34, 0, -6], "feeler_r": [-14, 0, 20], "lid_l": tilt(1, -14), "lid_r": tilt(-1, -12)},
        "shy": {"body": [-20, 22, 0], "head": [-8, 18, -8], "eye_l": [-4, 15, 0], "eye_r": [-4, 15, 0], "belly_1": [10, 0, 0], "belly_2": [6, 0, 0], **pair(wing_front=(0, 58, 40), wing_hind=(0, 36, 26), leg_front=(16, 0, -6), shin_front=(6, 0, 10), leg_mid=(14, 0, -8), shin_mid=(4, 0, 16), leg_hind=(20, 0, 0), shin_hind=(14, 0, 8)), "lid_l": sad(1, 2), "lid_r": sad(-1, 2)},
        "step": {"body": [-14, 0, 0], "head": [12, 0, 0], "belly_1": [-10, 0, 0], "belly_2": [-4, 0, 0], **pair(wing_front=(0, 0, 50), wing_hind=(0, 0, 14), feeler=(-16, 0, 0), leg_front=(-16, 0, 20), shin_front=(-14, 0, -12), leg_mid=(-16, 0, 22), shin_mid=(-18, 0, -14), leg_hind=(-8, 0, 16), shin_hind=(-20, 0, -8))}}
    was = unit(at(0.785, 0.40, 0.25))
    for s, end in ((1, "l"), (-1, "r")):  # shy: the feelers lie back over the collar
        a, b = was * (s, 1, 1), unit(at(0.38 * s, -0.12, -0.92))
        poses["shy"][f"feeler_{end}"] = q_.about(np.cross(a, b), math.degrees(math.acos(a @ b)))
    out = lambda d: (m.TURN @ unit(face_at(0, 0, 1) - face_at(0, 0, 0)) * d * grow).round(3).tolist()
    moves = {"rest": {}, "curious": {"drum": out(0.07), "head": [0, 0.05, -0.05]}, "shy": {"drum": out(-0.055), "head": [0, -0.01, 0.05]}, "step": {"drum": out(0.02)}, "drawing": {}}
    poses["drawing"] = {"belly_1": [0, 0, -6], **pair(wing_front=(0, 0, -14), wing_hind=(0, 0, -12))}
    offsets = {p: [0, 0, 0] for p in poses}
    for p in ("curious", "shy", "step"):
        offsets[p] = [0, round(float(0.03 - q_.lowest(data, poses[p], [0, 0, 0], moves[p])), 3), 0]
    offsets["step"][1] = round(offsets["step"][1] + 0.45, 3)  # in flight
    blink = {"lid_l": tilt(1, 90), "lid_r": tilt(-1, 90)}
    low = {p: round(float(q_.lowest(data, poses[p], offsets[p], moves[p])), 3) for p in poses}
    q_.rig_file(folder, "hummbo", data, rig, info, poses, offsets, moves, blink, ["hummbo_skin", "hummbo_glow_skin"], "It hovers: lift the whole animal about 0.9 studs. Glow goes dark and still when shy, the game has to dim the Neon part.")
    for p in ("rest", "curious", "shy", "step"):
        v, owner = A(m.posed(data, poses[p], offsets[p], moves[p])[0]), A([max(q, key=lambda e: e[1])[0] - 1 for q in data["w"]])
        chin, hoop = v[owner == rig.names.index("head")], v[first : first + 462]
        print(" line chin to hoop:", p, round(float(np.linalg.norm(chin[:, None] - hoop[None], axis=2).min()), 3))
        print(" line in the drum:", p, deepest(data, poses[p], offsets[p], moves[p], grow, low_was))
    print("BUILT", info, "glow", len(glow["f"]), "bones", len(rig.names), low)


if __name__ == "__main__":
    q_.main("hummbo", build, (0, 0, 1.1), 1.75, ((0, -0.55, 1.62), 0.62, 30, 8))
