"""Hero piece Lillop (uncommon), after docs/konzept-art/lillop.png. Shapes and places from tools/concept/species/lillop.py, see hero_drawn.py for the words.

A flat water crawler under a living shield like a crooked water lily leaf: veins, turned-up rim, a notch behind for the breathing tube,
four eyes in a row under the rim, four rowing legs with fringed paddles.

Departs from the drawing on purpose, after the blind test of the outline (01.01.2027: no readable head, a table with a pole, bony hands):
  head     1.5 times as large, broad, on a short neck in front of the shield and a little raised; the four eyes are domes on its upper edge
  shield   one broad round lily pad, a flat bowl with a thin, gently wavy rim; its back stands up (18 degrees) and it rolls a little to its left, so that the
           green face looks at whoever stands in front; the narrow notch stays behind, the breathing tube stands in front of it
  stalk    short and broad, a shoulder hump that grows out of the back and flares into the pad
  legs     a third thicker, thighs more, feet stand a little closer to the body; each foot has four long toes joined by a web instead of six single fins,
           the whole sole from the heel on lies on the ground
  tube     leaves the rump backwards and rises behind the pad instead of through it; a closed bud at the end
  feelers  short and blunt, at the corners of the mouth and pointing forward and out, so that nothing hangs below the body; no pink tips (they read as a tongue)
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_drawn as d
import kit as k
import meadow_animals_a as m
from hero_drawn import V, back, both, hexa, ink, lay, step, unit, world

A = np.array
ID, HEIGHT = "lillop", 2.0
LEAF, EDGE, BODY, UNDER = (hexa(c) for c in ("357455", "9DB061", "84624F", "B8486A"))  # leaf and body a touch lighter than on the sheet: the light of the game
DARK, MOSS, FOOT = hexa("2E2320"), hexa("6A7A48"), hexa("94A85A")
HINGE = V(0, 1.58, -0.62)
TILT = ink.rot((0, 0, 1), -7) @ ink.rot((1, 0, 0), 18)
TILT_HERO = ink.rot((0, 0, 1), -17) @ ink.rot((1, 0, 0), -20)
WIDE, MIDDLE, NOTCH, OPEN = 1.04, 0.36, 0.085, math.radians(172)  # radius of the shield, its middle before the hinge, half of the notch in radians, where it points (0 = front, + = its left)
TOP = HINGE + TILT @ V(0, -0.28, 0.34)  # where the hump meets the shield
PIVOT = HINGE + TILT @ V(0, -0.10, 0.36)  # the pad turns on its stalk
EYES = [(V(0.190, 1.135, 1.03), 0.114, unit(V(0.22, 0.24, 1))), (V(0.375, 1.010, 0.95), 0.090, unit(V(0.80, 0.24, 0.75)))]
TUBE = [V(0, 0.62, -0.66), V(0.02, 0.60, -0.98), V(0.08, 0.74, -1.30), V(0.15, 1.10, -1.52), V(0.17, 1.62, -1.57), V(0.15, 2.16, -1.46)]
LEGS = {  # hip, knee, ankle, end of the paddle
    "f": (V(0.32, 0.60, 0.28), V(0.70, 0.79, 0.50), V(0.83, 0.33, 0.70), V(0.93, 0.040, 0.92)),
    "h": (V(0.34, 0.58, -0.42), V(0.71, 0.79, -0.62), V(0.80, 0.33, -0.86), V(0.87, 0.040, -1.09)),
}

onward = lambda which: unit((LEGS[which][3] - LEGS[which][2]) * V(1, 0, 1))  # where the foot points
palm = lambda which: LEGS[which][2] * V(1, 0, 1) + onward(which) * 0.10 + V(0, 0.056, 0)
w3 = lambda p: tuple(float(x) for x in world(A(p, float)))
limb = lambda a, b, r0, r1: (w3(a), w3(b), r0, r1)
BONES = [
    ("body", None, V(0, 0.62, -0.1), "root: flat trunk under the shield", [limb((0, 0.6, -0.7), (0, 0.6, 0.25), 0.34, 0.30)]),
    ("head", "body", V(0, 0.72, 0.60), "looks out from under the rim", [limb((0, 0.90, 0.94), (0, 0.82, 1.25), 0.34, 0.22)]),
    ("lid_l", "head", EYES[0][0], "blinks, inner eye"), ("lid_r", "head", EYES[0][0] * (-1, 1, 1), "blinks, inner eye"),
    ("lido_l", "head", EYES[1][0], "blinks, outer eye"), ("lido_r", "head", EYES[1][0] * (-1, 1, 1), "blinks, outer eye"),
    ("shield", "body", PIVOT, "turns on its stalk: opens towards the viewer, lies down like a lid", [limb(TOP, TOP + V(0, 0.1, 0.03), 0.12, 0.12)]),
    ("tube_1", "body", V(0, 0.62, -0.74), "breathing tube, root"), ("tube_2", "tube_1", V(0.15, 1.10, -1.52), "breathing tube, tip"),
]
for side, sg in (("l", 1), ("r", -1)):
    for which, (hip, knee, ankle, end) in LEGS.items():
        f = A((sg, 1, 1))
        BONES += [
            (f"arm_{which}_{side}", "body", hip * f, "shoulder" if which == "f" else "hip", [limb((hip * 0.72 + knee * 0.28) * f, (knee * 0.9 + hip * 0.1) * f, 0.1, 0.08)]),
            (f"shin_{which}_{side}", f"arm_{which}_{side}", knee * f, "knee", [limb((knee * 0.86 + ankle * 0.14) * f, (ankle * 0.9 + knee * 0.1) * f, 0.07, 0.05)]),
            (f"paddle_{which}_{side}", f"shin_{which}_{side}", ankle * f, "ankle, turns the foot", [limb((ankle - V(0, 0.05, 0)) * f, palm(which) * f, 0.06, 0.06)]),
        ]


# Forms -------------------------------------------------------------------------------------------------------------------------


def trunk():
    b = ink.Blob(0.10)
    b.ell((0, 0.60, -0.10), (0.44, 0.20, 0.72))
    b.ell((0, 0.62, 0.32), (0.33, 0.18, 0.32))
    b.cone((0, 0.66, 0.45), 0.185, (0, 0.84, 0.82), 0.165, k=0.07)  # neck
    b.ell((0, 0.90, 0.98), (0.40, 0.205, 0.30), k=0.06)  # broad head
    b.ell((0, 0.815, 1.22), (0.295, 0.135, 0.215), k=0.12)  # blunt snout
    b.ell((0.24, 0.80, 1.05), (0.15, 0.13, 0.20), k=0.07, both=True)  # jaw muscle
    b.cone((0, 0.66, -0.34), 0.30, TOP, 0.14, k=0.10)  # shoulder hump that carries the shield
    for at, r, out in EYES:
        b.ell(at - out * r * 0.45 - V(0, r * 0.2, 0), (r * 1.10,) * 3, k=0.035, both=True)  # cups of the eyes
    b.cone((0.20, 0.79, 1.16), 0.070, (0.295, 0.733, 1.26), 0.030, k=0.07, both=True)  # the barbels grow out of the lip
    b.cone((0.05, 0.755, 1.445), 0.012, (0.20, 0.778, 1.37), 0.012, k=0.03, both=True, cut=True)  # line of the mouth
    return b


def leg_form():
    b = ink.Blob(0.04)
    for which, (hip, knee, ankle, end) in LEGS.items():  # no ball at the knee: thigh and shin flow into each other
        b.cone(hip, 0.185, knee, 0.112, k=0.07 if which == "h" else 0.05, both=True)
        b.ell(ink.lerp(hip, knee, 0.45) + V(0, 0.012, 0), (0.172, 0.150, 0.165), k=0.10, both=True)  # muscle of the thigh
        b.cone(knee, 0.108, ankle, 0.066, k=0.09, both=True)
        b.ell(ink.lerp(knee, ankle, 0.30) + V(0.012, 0, 0), (0.100, 0.15, 0.100), k=0.09, both=True)  # and of the shin
        heel = ankle * V(1, 0, 1) + onward(which) * 0.015 + V(0, 0.085, 0)
        b.cone(ankle, 0.066, heel, 0.072, k=0.04, both=True)
        b.cone(heel - V(0, 0.01, 0), 0.066, palm(which), 0.058, k=0.05, both=True)
        b.ell(palm(which) + onward(which) * 0.03, (0.115, 0.054, 0.115), k=0.05, both=True)  # the sole lies on the ground
    return b


TRUNK, LIMBS = trunk(), leg_form()


def rings(q):
    """Plates of the trunk: place within a plate 0..1, the seam lies at 0.5."""
    return ((q[:, 2] + 0.05 * np.abs(q[:, 0])) * 4.6) % 1


def field(q):
    a, b = TRUNK.d(q), LIMBS.d(q)
    mix = np.maximum(0.06 - np.abs(a - b), 0) / 0.06
    return np.minimum(a, b) - mix * mix * 0.06 / 4


def leaf_point(u, r, low):
    """The shield of the drawing: u = 0..1 around from the notch, r = distance from the middle 0..1, low = 1 on the underside."""
    t = OPEN + NOTCH + u * (2 * np.pi - 2 * NOTCH)
    lip = ink.smooth(0.0, 0.11, u) * ink.smooth(0.0, 0.11, 1 - u)
    rr = r * WIDE * (1 + 0.012 * np.sin(3 * t + 0.6) + 0.012 * np.sin(5 * t)) * ink.lerp(0.90, 1.0, lip)
    high = 0.03 + 0.13 * r**2.2 + 0.05 * ink.smooth(0.78, 1.0, r) + 0.030 * np.sin(4 * t + 0.4) * r**4  # a calm bowl, the rim raised in soft waves
    vein = u * 13
    near = abs(vein - round(vein)) * 2
    high += (0.018 * (1 - near) ** 2 - 0.010) * math.sin(math.pi * min(r / 0.95, 1))  # thirteen main veins stand up, the skin sags between them
    high -= low * (0.085 - 0.040 * r**3)
    return V(np.sin(t) * rr, high, np.cos(t) * rr + MIDDLE) @ TILT.T + HINGE


# Paint -------------------------------------------------------------------------------------------------------------------------


def skin_tex(p, n, a):
    q, s_ = back(p), back(both(p))
    soft, fine = h.noise(p, 2.8, 3), h.noise(p, 11, 5, 2)
    up = n[:, 2]
    c = np.tile(BODY, (len(p), 1))
    c = lay(c, BODY * 1.30, step(up + 0.16 * soft * step(q[:, 2], 0.5, 0.8), 0.55, 0.72) * 0.75)
    c = lay(c, BODY * 0.72, step(-up + 0.05 * soft, 0.06, 0.22) * 0.7)
    c = lay(c, BODY * 0.86, step(fine, 0.34, 0.44) * 0.5 * step(q[:, 2], 0.80, 0.90))  # few dark flecks, only on the head
    trunk_ = TRUNK.d(q) < LIMBS.d(q)
    wave = h.noise(p * (1, 0.75, 1), 2.1, 21) * 0.9 + h.noise(p, 6, 22) * 0.10
    # one calm green saddle: it lies over the back and climbs the stalk to the pad
    lies = np.sqrt((q[:, 0] / 0.40) ** 2 + ((q[:, 2] + 0.20) / 0.56) ** 2) + 1.6 * np.clip(0.66 - q[:, 1], 0, 1)
    lies = np.where((q[:, 1] > 0.84) & (np.abs(q[:, 0]) < 0.30) & (q[:, 2] < 0.3), np.minimum(lies, 0.5), lies)
    moss = lay(np.tile(MOSS * 1.05, (len(p), 1)), MOSS * 1.28, step(up, 0.45, 0.80) * 0.6)
    c = lay(c, moss, step(1.0 - lies, -0.05, 0.05) * step(0.52 - q[:, 2], 0.0, 0.06) * (trunk_ | (lies < 0.9)))
    seam = np.abs((rings(q) + 0.35 * wave) % 1 - 0.5)
    low = q[:, 1] - 0.50 - 0.05 * wave - 0.13 * step(q[:, 2], 0.6, 0.9)
    belly = step(-low, -0.035, 0.035) * trunk_
    light = lay(np.tile(BODY * 0.35 + EDGE * 0.80, (len(p), 1)), BODY * 0.35 + EDGE * 0.62, step(-up + 0.15 * wave, 0.60, 0.85) * 0.6)
    light = lay(light, EDGE * 0.68, (1 - step(seam, 0.04, 0.10)) * step(0.55 - q[:, 2], 0.0, 0.1) * 0.25)
    c = lay(c, light, belly * step(0.62 - q[:, 2], 0.0, 0.08))
    c = lay(c, hexa("B98A6C"), belly * step(q[:, 2], 0.54, 0.62))  # light throat and chin
    mouth = np.abs(q[:, 1] - 0.755 - 0.004 * np.cos(q[:, 0] * 9) - 0.15 * np.clip(s_[:, 0] - 0.05, 0, 1))
    c = lay(c, DARK, (1 - step(mouth, 0.007, 0.013)) * step(q[:, 2], 1.16, 1.20) * step(0.27 - s_[:, 0], 0.0, 0.03))
    for hip, knee, ankle, end in LEGS.values():  # shins lighter towards the water, uneven dark saddles over the shin
        mine = ~trunk_ & (np.sign(s_[:, 2]) == np.sign(knee[2])) & (s_[:, 0] > 0.42)
        along = (s_ - knee) @ unit(ankle - knee) / np.linalg.norm(ankle - knee)
        outer = step((s_ - knee) @ unit(V(1, 0.5, 0.35 * np.sign(knee[2]))) + 0.07 * along, -0.06, 0.02)
        c = lay(c, BODY * 1.40, step(along + 0.14 * wave, 0.42, 0.55) * mine * 0.55)
        for at, wide in ((0.24, 0.085), (0.60, 0.060)):
            c = lay(c, BODY * 0.52, h.line(along - at - 0.30 * wave, wide * (0.6 + 0.4 * outer), 0.25) * mine * outer * 0.85)
    foot = ~trunk_ * step(0.34 - q[:, 1] + 0.05 * wave, 0.0, 0.20)  # skin of the leg runs softly into the green of the foot
    green = lay(np.tile(FOOT, (len(p), 1)), FOOT * 1.25, step(up, 0.45, 0.65) * 0.6)
    c = lay(c, lay(green, UNDER * 1.05, step(-up, 0.50, 0.65) * step(0.10 - q[:, 1], 0, 0.03)), foot)
    for at, r, _ in EYES:  # dark rims around the beads
        c = lay(c, BODY * 0.62, (1 - step(np.linalg.norm(s_ - at, axis=1), r * 1.13, r * 1.22)) * 0.8)
    return lay(c, BODY * 1.5, step(q[:, 2], 1.22, 1.27) * step(up, 0.1, 0.3) * 0.4)


def leaf_tex(p, n, a):
    u, r, low, wall = a.T
    count = u * 13
    near = np.abs(count - np.round(count)) * 2  # 0 on the main vein, 1 between two
    wave = h.noise(np.stack([np.sin(u * 6.283) * r * 3, np.cos(u * 6.283) * r * 3, r], axis=1), 1.0, 6)
    c = np.tile(LEAF, (len(p), 1))
    c = lay(c, LEAF * 1.28, step(wave + 0.35 * (near - 0.5), 0.12, 0.18) * 0.65)  # broad calm patches of light and dark green
    c = lay(c, LEAF * 0.74, step(-wave + 0.25 * (0.5 - near), 0.24, 0.31) * 0.65)
    rib = 1 - step(near * r, 0.062 * (1.15 - 0.55 * r), 0.085 * (1.15 - 0.55 * r))
    fork = h.line(near - 0.55 * np.clip((r - 0.50) / 0.42, 0, 1), 0.052 / np.maximum(r, 0.3), 0.35) * step(r, 0.49, 0.52)
    side = np.abs((r * 7.5 - near * 1.5) % 1 - 0.5)
    side = (1 - step(side, 0.050, 0.085)) * step(r, 0.17, 0.22) * step(0.92 - r, 0.0, 0.02)
    vein = EDGE * 1.10
    c = lay(c, LEAF * 0.62, step(0.17 - near * r, 0.0, 0.07) * 0.5 * step(r, 0.05, 0.2))  # the skin is darker right beside the vein
    c = lay(c, vein * 0.92, side * 0.72)
    c = lay(c, vein, np.maximum(rib, fork) * step(0.95 - r, 0.0, 0.01))
    c = lay(c, EDGE * 1.18, (1 - step(near * r, 0.018, 0.034)) * step(r, 0.02, 0.1) * 0.7)
    rim = step(r - 0.930 - 0.006 * np.sin(count * 2.2), -0.006, 0.006)
    border = lay(np.tile(EDGE * 1.10, (len(p), 1)), hexa("CBD592"), step(r, 0.965, 0.975) * 0.6)
    cut = np.minimum(u, 1 - u) * (2 * np.pi - 2 * NOTCH) * r * WIDE  # the rim runs on into the notch
    rim = np.maximum(rim, step(0.062 - cut, -0.005, 0.005) * step(r, 0.06, 0.12))
    c = lay(c, border, rim)
    c = lay(c, LEAF * 0.55, np.maximum(0, 1 - rim * 9) * h.line(r - 0.923 - 0.006 * np.sin(count * 2.2), 0.006) * 0.7)
    # underside: signal colour at the rim, brown skin in the middle, swollen veins
    b = np.tile(UNDER, (len(p), 1))
    b = lay(b, hexa("D96C86"), step(r, 0.90, 0.92) * 0.7)
    b = lay(b, hexa("A03E62"), step(wave, 0.10, 0.17) * 0.5)
    b = lay(b, hexa("7A4046"), (1 - step(r + 0.05 * wave, 0.10, 0.78)) * 0.9)  # towards the stalk the pink fades into warm brown
    b = lay(b, hexa("6B2A45"), (rib + fork * 0.6) * 0.85)
    return lay(lay(c, b, step(low, 0.45, 0.55)), EDGE * 0.92, wall)


def toe_tex(p, n, a):
    t = a[:, 0]
    c = lay(np.tile(FOOT, (len(p), 1)), FOOT * 1.25, step(n[:, 2], 0.45, 0.65) * 0.6)
    c = lay(c, FOOT * 0.78, h.line(t - 0.45, 0.02) * step(n[:, 2], 0.0, 0.3) * 0.6)
    c = lay(c, hexa("DDE2A4"), step(t, 0.80, 0.86) * 0.7)
    return lay(c, UNDER * 1.05, step(-n[:, 2], 0.45, 0.6))


def web_tex(p, n, a):
    t, u, low, _ = a.T
    c = lay(np.tile(FOOT * 0.84, (len(p), 1)), FOOT * 1.0, step(t, 0.55, 0.75) * 0.7)
    c = lay(c, hexa("DDE2A4"), step(t, 0.92, 0.96) * 0.5)
    return lay(c, hexa("8E3458"), step(low, 0.45, 0.55))


def feeler_tex(p, n, a):
    c = np.tile(BODY * 1.1, (len(p), 1))
    c = lay(c, BODY * 0.72, step(-n[:, 2], 0.1, 0.3) * 0.6)
    return lay(c, BODY * 0.72, step(a[:, 0], 0.55, 0.85) * 0.5)


def tube_tex(p, n, a):
    t = a[:, 0]
    ring = np.cos(t * math.tau * 11)
    c = np.tile(BODY * 1.05, (len(p), 1))
    c = lay(c, BODY * 1.4, step(ring, 0.35, 0.5) * step(n[:, 0] * 0.5 + n[:, 2] * 0.5 - n[:, 1] * 0.5, 0.0, 0.3) * 0.7)
    c = lay(c, DARK, 1 - step(ring, -0.90, -0.80))
    way = np.arctan2(a[:, 2], a[:, 1])
    leaf = np.abs((way / math.tau * 5 + 0.9 * (t - 0.9)) % 1 - 0.5)  # five petals wrapped around each other
    tip = lay(np.tile(UNDER * 1.08, (len(p), 1)), hexa("E08A9C"), step(t, 0.955, 0.985) * 0.7)
    tip = lay(tip, hexa("7E2C4A"), (1 - step(leaf, 0.035, 0.075)) * 0.85)
    return lay(c, tip, step(t, 0.898, 0.906))


# Parts -------------------------------------------------------------------------------------------------------------------------


def detail(q):
    a = np.abs(q[:, 0])
    s_ = np.stack([a, q[:, 1], q[:, 2]], axis=1)
    eye = np.min([np.linalg.norm(s_ - at, axis=1) - r for at, r, _ in EYES], axis=0)
    return np.maximum.reduce([np.full(len(q), 0.24), step(q[:, 2], 0.5, 0.7) * 0.42, step(q[:, 2], 1.2, 1.3) * 0.55, step(a, 0.42, 0.52) * 0.50, step(0.20 - q[:, 1], 0, 0.06) * 0.66, (1 - step(eye, 0.03, 0.08)) * 0.60])


def named(name, parts):
    for p in parts:
        p["name"] = name
    return parts


def shield(rig):
    us = np.linspace(0, 1, 53)
    rows = [(r, 0.0) for r in (0.16, 0.36, 0.58, 0.76, 0.88, 0.95, 1.0)] + [(r, 1.0) for r in (1.0, 0.90, 0.70, 0.40)]
    v, a = [leaf_point(0.5, 0.0, 0.0), leaf_point(0.5, 0.0, 1.0)], [(0.5, 0, 0, 0), (0.5, 0, 1, 0)]
    for r, under in rows:
        for u in us:
            v.append(leaf_point(float(u), r, under))
            a.append((u, r, under, 0))
    w, last, f = len(us), len(rows) - 1, []
    at = lambda row, j: 2 + row * w + j
    for j in range(w - 1):
        f += [(0, at(0, j), at(0, j + 1)), (1, at(last, j + 1), at(last, j))]
        f += [(at(row, j), at(row + 1, j), at(row + 1, j + 1), at(row, j + 1)) for row in range(last)]
    for j, way in ((0, 1), (w - 1, -1)):  # walls of the notch: pairs of a point above and its neighbour below
        top, low = [0] + [at(row, j) for row in range(7)], [1] + [at(row, j) for row in (10, 9, 8, 7)]
        for way_ in (top, low):  # own points: the cut has the colour of the rim, no squeezed veins
            for i, q in enumerate(way_):
                v.append(v[q])
                a.append((a[q][0], max(a[q][1], 0.3), 0.8, 1))
                way_[i] = len(v) - 1
        above, below = [0.0, 0.16, 0.36, 0.58, 0.76, 0.88, 0.95, 1.0], [0.0, 0.40, 0.70, 0.90, 1.0]
        x = y = 0
        while x < len(top) - 1 or y < len(low) - 1:
            if y == len(low) - 1 or (x < len(top) - 1 and above[x + 1] <= below[y + 1]):
                f.append((top[x], low[y], top[x + 1])[::way])
                x += 1
            else:
                f.append((top[x], low[y], low[y + 1])[::way])
                y += 1
    # the stalk flares into the pad: a collar that lies close around the hump, in its colour, and fades to the underside
    stalk = [HINGE + TILT @ V(0, y, 0.34) for y in (-0.335, -0.030)]
    skin = lambda p, n, a: lay(lay(np.tile(MOSS * 1.05, (len(p), 1)), MOSS * 0.80, step(-n[:, 2], 0.25, 0.6) * 0.5), hexa("6B2A45"), step(a[:, 0], 0.50, 0.92))
    wide = {0: 0.120, 0.14: 0.176, 0.42: 0.178, 0.62: 0.196, 0.80: 0.240, 0.92: 0.290, 1: 0.340}
    hub = d.loft(rig, "shield", stalk, wide, wide, skin, n=(0, 0.14, 0.42, 0.62, 0.80, 0.92, 1), sec=d.ROUND(14), up=(0, 0, 1), sharp=180, ends=(0.05, 0.05))
    return named("shield", [d.made(rig, "shield", v, f, leaf_tex, a, sharp=55, room=1.25), hub])


def eyes(rig):
    one = []
    for (at, r, out), bone in zip(EYES, ("lid_l", "lido_l")):
        one += d.eyeball(rig, "head", at, r, out, hexa("4A2430"), (44, 44), 64, 18, glint=False, room=2.0)
        one += d.glints(rig, "head", at, r, out, [(0.42, 0.28, 0.20, (0.90, 0.93, 0.92)), (-0.30, -0.35, 0.09, (0.42, 0.40, 0.45))])
        one.append(d.lid(rig, bone, at, r, out, 62, 185, BODY * 1.20, BODY * 0.62, bulge=1.105, across=9, rows=5))
        one[-1]["lit"] = False  # one colour: what lies folded away at rest would bake dark and show as a stripe when closed
        one.append(d.lid(rig, "head", at, r, out, 72, 200, BODY * 1.10, BODY * 0.95, bulge=1.045, across=8, rows=2))  # skin behind the eye, seen when the lid is down
        one[-1]["lit"] = False
    return named("eyes", one + [h.mirror(p, rig) for p in one])


def fins(rig):
    """Four long toes per foot with round tips, joined by a web that sags between them."""
    one = []
    for which in LEGS:
        way, mid = onward(which), palm(which)
        side, bone, tips = V(way[2], 0, -way[0]), f"paddle_{which}_l", []
        for turn, long in ((-0.62, 0.285), (-0.20, 0.345), (0.20, 0.345), (0.62, 0.285)):
            o = way * math.cos(turn) + side * math.sin(turn)
            a, e = mid + o * 0.045, mid + o * long
            a[1], e[1] = 0.056, 0.036
            tips.append((a, e))
            one.append(d.loft(rig, bone, [a, ink.lerp(a, e, 0.5) + V(0, 0.016, 0), e], {0: 0.044, 0.45: 0.036, 0.80: 0.045, 0.93: 0.040, 1: 0.022}, {0: 0.042, 0.45: 0.034, 0.80: 0.036, 0.93: 0.033, 1: 0.018}, toe_tex, n=(0, 0.45, 0.80, 0.93, 1), sec=d.ROUND(7), sharp=180, ends=(0, 0.8)))
        grid = []
        for v in (0.15, 0.58, 0.96):
            row = []
            for i in range(7):
                (a, e), f = tips[i // 2], i % 2
                q = ink.lerp(a, e, v)
                if f:
                    q = (q + ink.lerp(*tips[i // 2 + 1], v)) / 2 - way * 0.034 * v
                row.append(q * V(1, 0, 1) + V(0, 0.056 - 0.016 * v, 0))
            grid.append(row)
        one.append(d.plate(rig, bone, grid, 0.018, web_tex, sharp=70))
    return named("fins", one + [h.mirror(p, rig) for p in one])


def feelers(rig):
    one = d.loft(rig, "head", [V(0.235, 0.775, 1.17), V(0.305, 0.728, 1.27), V(0.375, 0.700, 1.35), V(0.445, 0.712, 1.41)], [0.048, 0.031, 0.019, 0.008], [0.048, 0.031, 0.019, 0.008], feeler_tex, n=7, sec=d.ROUND(10), sharp=180, ends=(0.5, 0.9))
    return named("feelers", [one, h.mirror(one, rig)])


def surface(at, way, far):
    """Where a ray from inside the trunk leaves the skin."""
    line = A(at, float) + np.linspace(0, far, 200)[:, None] * unit(A(way, float))
    out = np.flatnonzero(TRUNK.d(line) > 0)
    return line[out[0] if len(out) else -1]


def tube(rig):
    def share(v):
        t, root = step(v[:, 1], 0.90, 1.30), 1 - step(-v[:, 2], 0.72, 0.90)
        return {"body": root, "tube_1": (1 - root) * (1 - t), "tube_2": (1 - root) * t}
    ts = [0.0]
    for i in range(11):  # every ring: a dark groove, then a swelling
        ts += [(i + 0.42) / 11, (i + 0.58) / 11, (i + 0.95) / 11]
    ts = [t for t in ts if t < 0.88] + [0.89, 0.905, 0.92, 0.95, 0.98, 1.0]
    swell = lambda t, sec: sec * (1.13 - 0.15 * (math.cos(t * math.tau * 11) < -0.5) if t < 0.89 else 1.02)
    size = {0: 0.10, 0.25: 0.078, 0.5: 0.066, 0.8: 0.062, 0.89: 0.060, 0.92: 0.082, 0.95: 0.098, 0.98: 0.086, 1: 0.052}
    return named("tube", [d.loft(rig, share, TUBE, size, size, tube_tex, n=ts, sec=d.ROUND(11), flare=swell, sharp=180, ends=(0.2, 0.9))])


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, w3(at), why, *limbs) for n, up, at, why, *limbs in BONES])
    body = d.skinned(rig, field, 2740, skin_tex, ((-1.4, -0.05, -1.35), (1.4, 1.70, 1.6)), detail, cell=0.024, soft=0.07, room=lambda q: np.where(q[:, 2] > 0.62, 1.4, 1.0))
    for p in (body,):  # the upper half of the hump goes with the shield, so that the neck of the leaf bends instead of breaking
        q = back(p["v"])
        up = step(q[:, 1], 0.88, 1.16) * (np.abs(q[:, 0]) < 0.34) * step(0.10 - q[:, 2], 0.0, 0.1) * step(q[:, 2], -0.80, -0.70)
        p["w"] = p["w"] * (1 - up[:, None])
        p["w"][:, rig.names.index("shield")] += up
    holes = [d.spot(rig, "head", [body], V(x, 0.865, 1.8), (0, 0, -1), (1, 0.3 * np.sign(x), 0), 0.020, 0.014, DARK) for x in (0.075, -0.075)]  # nostrils
    parts = [*named("body", [body]), *named("nostrils", holes), *shield(rig), *eyes(rig), *fins(rig), *feelers(rig), *tube(rig)]
    d.finish(ID, folder, rig, parts, None, HEIGHT, paint)


# Poses -------------------------------------------------------------------------------------------------------------------------


def stand(body=(0, 0, 0), shift=(0, 0, 0), goals=None, pole=None):
    """All four legs planted although the trunk turns and moves. goals = change of the ankle per leg, x counted outward."""
    out, trunk_ = {"body": list(body)}, d.turned(body)
    for side, sg in (("l", 1), ("r", -1)):
        for which, (hip, knee, ankle, end) in LEGS.items():
            f = A((sg, 1, 1))
            change = A((goals or {}).get(f"{which}_{side}", (goals or {}).get(which, (0, 0, 0))), float)
            bow = A((pole or {}).get(which, (0.45, 1, 0.3 if which == "f" else -0.15)), float)
            out.update(d.planted([f"{bone}_{which}_{side}" for bone in ("arm", "shin", "paddle")], [q * f for q in (hip, knee, ankle)], (ankle + change) * f, bow * f, trunk_, shift, BONES[0][2]))
    return out


def shut():
    return {**d.closing(EYES[0][0], EYES[0][2], 118), **d.closing(EYES[1][0], EYES[1][2], 118, ("lido_l", "lido_r"))}


def poses():
    return {
        "rest": {**stand(goals={"f_l": (0, 0, 0.06), "f_r": (0, 0, -0.05), "h_l": (0, 0, -0.03), "h_r": (0, 0, 0.05)}), "head": [3, 6, 3]},
        "curious": {**stand((8, 5, 0), (0, 0.06, 0.06), {"f_r": (0.02, 0.26, 0.16)}), "shield": [-24, 4, 0], "head": [9, 8, 15], "tube_1": [0, 0, 0], "tube_2": [-8, 0, 10], **{n: [round(-0.09 * v, 1) for v in t] for n, t in shut().items()}},
        "shy": {**stand((0, -16, 0), (0, -0.346, 0), {"f": (-0.20, 0, 0.10), "h": (-0.22, 0, -0.02)}, {"f": (1, 0.0, -0.1), "h": (1, 0.0, 0.1)}), "shield": [12, 0, 0], "head": [3, -12, 0], "tube_1": [22, 0, 0], "tube_2": [34, 0, 0],
                **d.droop(EYES[0][0], EYES[0][2], 34, 46), **d.droop(EYES[1][0], EYES[1][2], 34, 46, ("lido_l", "lido_r"))},
        "step": {**stand((8, 0, 0), (0, 0.15, 0.15), {"f": (0, 0, -0.16), "h": (0, 0, -0.08)}), "shield": [-4, 0, 0], "head": [-2, 0, 0], "tube_1": [-4, 0, 0], "tube_2": [10, 0, 0]},
    }, {"drawn": {**stand(goals={"f_l": (0, 0, 0.25), "f_r": (0, 0, -0.25), "h_l": (0, 0, -0.15), "h_r": (0, 0, 0.15)}), "shield": d.turns(TILT_HERO @ TILT.T)}}


def rig_of(folder):
    table, extra = poses()
    soles = [f"paddle_{w}_{s}" for w in "fh" for s in "lr"]
    d.write_rig(ID, folder, {b[0]: b[3] for b in BONES}, table, {"curious": {"head": [0, 0.07, -0.08], "shield": [0, 0.19, 0.05]}, "shy": {"head": [0, -0.235, 0.30], "shield": [0, -0.34, -0.05]}}, shut(), soles, extra=extra, on={"curious": [s for s in soles if s != "paddle_f_r"]})


if __name__ == "__main__":
    d.main(ID, build, rig_of, (0, 0.92, -0.16), 2.25, (0.1, 0.94, 1.03, 0.75, 30, 8))
