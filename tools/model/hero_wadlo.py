"""Hero piece Wadlo (common), after docs/konzept-art/wadlo.png. Shapes and places from tools/concept/species/wadlo.py, see hero_drawn.py for the words.

A wader with a boat-shaped trunk, a spoon bill, stiff rudder flaps and feet that are far too big. Common: clean outline, calm planes, no spectacle.

Departs from the drawing on purpose, after the blind test of the outline (01.01.2027: read as an ordinary bird):
  flaps    folded against the flank with a shoulder and real thickness, only the tip stands free
  bill     spoon 1.25 times as wide and round (0.65 instead of 0.5 studs), narrower neck before it; the bill runs level, the spoon hangs
           about 50 degrees; the halves lie together at the base and open only at the spoon
  trunk    hull: narrower below with a round bottom, wider above; legs about 15 percent slimmer, feet 1.15 times as large and a little further apart
  neck     longer and thinner (head 0.35 higher, two thirds of the thickness): small head, notch, broad paddle from the front
  tail     fan 1.2 times as long and wider; at rest it lies low, so that the neck stands free from the front, curious it rises
"""
import json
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
ID, HEIGHT = "wadlo", 1.8
BACK, BELLY, CAP, FOOT = (hexa(c) for c in ("527086", "DDD2B3", "334754", "E08A36"))  # a touch lighter than on the sheet: the light of the game swallows dark blue
PALE = hexa("F0E8CE")
HEAD = V(0, 1.91, 0.58)
BILL = HEAD + V(0, -0.02, 0.12)
EYE, LOOK, R = HEAD + V(0.158, 0.035, 0.085), unit(V(0.9, 0.08, 0.42)), 0.074
HIP, KNEE, ANKLE = V(0.22, 0.76, -0.06), V(0.325, 0.50, 0.08), V(0.36, 0.15, -0.08)
BIG = 1.15  # feet
TOES = [(sp, long, V(math.sin(sp) * long + 0.03, -0.085, math.cos(sp) * long) * BIG) for sp, long in ((-0.48, 0.50), (0.06, 0.60), (0.60, 0.50))]
FLAP = V(0.30, 1.04, 0.16)

w3 = lambda p: tuple(float(x) for x in world(A(p, float)))
limb = lambda a, b, r0, r1: (w3(a), w3(b), r0, r1)
BONES = [
    ("body", None, V(0, 0.95, -0.18), "trunk, all weight hangs here", [limb((0, 0.92, -0.6), (0, 0.9, 0.2), 0.3, 0.32)]),
    ("neck", "body", V(0, 1.08, 0.26), "swings the spoon to and fro", [limb((0, 1.22, 0.46), (0, 1.64, 0.5), 0.12, 0.12)]),
    ("head", "neck", V(0, 1.81, 0.46), "nods, turns", [limb(HEAD, HEAD + V(0, 0, 0.1), 0.19, 0.17)]),
    ("jaw", "head", BILL + V(0, -0.045, 0.0), "lower half of the spoon claps"),
    ("lid_l", "head", EYE, "blink"), ("lid_r", "head", EYE * (-1, 1, 1), "blink"),
    ("tail", "body", V(0, 1.0, -0.68), "fan of the tail"),
    ("crest", "head", HEAD + V(0, 0.13, -0.07), "feathers on the head: up when curious, flat when shy"),
]
for side, sg in (("l", 1), ("r", -1)):
    f = A((sg, 1, 1))
    ank = ANKLE * f
    BONES += [
        (f"flap_{side}", "body", FLAP * f, "rudder flap"),
        (f"thigh_{side}", "body", HIP * f, "lifts the knee to the belly", [limb(HIP * f + V(0, -0.06, 0.03), KNEE * f + V(0, 0.07, -0.02), 0.17, 0.12)]),
        (f"shank_{side}", f"thigh_{side}", KNEE * f, "knee", [limb(KNEE * f + V(0, -0.06, -0.02), ank, 0.08, 0.07)]),
        (f"foot_{side}", f"shank_{side}", ank, "keeps the sole flat", ),
        (f"toes_{side}", f"foot_{side}", ank + V(0.01 * sg, -0.06, 0.24), "toes bend and slap down"),
    ]


# Forms -------------------------------------------------------------------------------------------------------------------------


def keel(q):
    """The hull: squeezes the trunk sideways below and lets it bulge above."""
    wide = np.interp(q[:, 1], [0.48, 0.60, 0.74, 0.90, 1.04, 1.20, 1.34], [0.66, 0.74, 0.88, 1.06, 1.16, 1.06, 1.0])
    return q / np.stack([wide, np.ones_like(wide), np.ones_like(wide)], axis=1), np.minimum(wide, 1)


def body_form():
    """(trunk with neck and head, legs)"""
    b = ink.Blob(0.14)
    b.chain([(0, 0.98, -0.66), (0, 0.90, -0.34), (0, 0.88, 0.06), (0, 0.96, 0.33)], [0.16, 0.34, 0.37, 0.235])
    b.chain([(0, 0.98, 0.34), (0, 1.20, 0.47), (0, 1.42, 0.50), (0, 1.71, 0.50), HEAD], [0.21, 0.112, 0.088, 0.090, 0.185], k=0.06)
    b.ell(HEAD + V(0, 0.01, 0.0), (0.195, 0.185, 0.22), k=0.06)
    b.ell(HEAD + V(0.10, -0.06, 0.06), (0.10, 0.085, 0.13), k=0.05, both=True)  # cheeks: here the bill is anchored
    b.ell(FLAP + V(0.0, -0.01, -0.03), (0.085, 0.09, 0.14), k=0.07, both=True)  # shoulders of the flaps
    b.ell(EYE - LOOK * R * 0.36, (R * 1.13,) * 3, k=0.03, both=True)  # ring of skin around the eye
    leg = ink.Blob(0.05)
    leg.cone(HIP, 0.175, KNEE, 0.088, both=True)
    leg.cone(KNEE, 0.070, ANKLE + V(0, 0.01, 0), 0.058, k=0.04, both=True)
    leg.ell(KNEE + V(-0.004, 0.030, -0.008), (0.108, 0.075, 0.108), k=0.04, both=True)  # feathered cuff over the knee
    leg.ell(KNEE + V(0.005, 0.01, 0.03), (0.066, 0.076, 0.062), k=0.03, both=True)  # knee cap
    return b, leg


def body_field(q):
    squeezed, slow = keel(q)
    a, b = TRUNK.d(squeezed) * slow, LEG.d(q)
    mix = np.maximum(0.07 - np.abs(a - b), 0) / 0.07
    return np.minimum(a, b) - mix * mix * 0.07 / 4


def foot_form():
    """One big swimming foot, standing at the ankle: three long toes with knuckles, a heel spur."""
    b = ink.Blob(0.05)
    at = lambda q: ANKLE + V(*q)
    b.cone(at((0, 0.03, 0)), 0.066, at((0, -0.055, 0.10)), 0.078)
    b.ell(at((0, 0.004, 0)), (0.079, 0.079, 0.079), k=0.03)  # a ball around the joint: no notch when the foot bends
    for _, _, t in TOES:
        b.chain([at((0, -0.045, 0.05)), at(t * V(0.55, 0.4, 0.55) + V(0, 0.012, 0)), at(t)], [0.070, 0.058, 0.052], k=0.03)
        b.ell(at(t * V(0.58, 0.4, 0.58) + V(0, 0.016, 0)), (0.067, 0.058, 0.069), k=0.03)  # knuckles
        b.ell(at(t * V(0.97, 1, 0.97)), (0.058, 0.053, 0.067), k=0.02)  # ball behind the claw
    b.cone(at((0, -0.05, -0.02)), 0.057, at((-0.03, -0.108, -0.225)), 0.036)
    b.ground(float(ANKLE[1] - 0.150), 0.02)
    return b


(TRUNK, LEG), SOLE = body_form(), foot_form()
toes_share = lambda q: np.clip(step((q - ANKLE)[:, 2], 0.14, 0.32), 0, 1)


def foot_weights(side):
    return lambda q: {f"foot_{side}": 1 - toes_share(q), f"toes_{side}": toes_share(q)}


# Paint -------------------------------------------------------------------------------------------------------------------------


def line_of(q):
    """Height of the border between blue and cream."""
    return np.interp(q[:, 2], [-0.9, -0.4, 0.2, 0.42, 0.6, 0.9], [1.02, 0.90, 0.86, 1.06, 1.52, 1.54])


DROPS = [(0.27, 1.17, 0.19, 0.062, 0.042), (0.20, 1.235, 0.03, 0.040, 0.030), (0.31, 1.13, -0.02, 0.045, 0.030), (0.16, 1.25, -0.17, 0.050, 0.032), (0.27, 1.16, -0.25, 0.038, 0.026), (0.12, 1.24, -0.36, 0.042, 0.026), (0.22, 1.14, -0.45, 0.032, 0.022)]


def body_tex(p, n, a):
    q, s_ = back(p), back(both(p))
    x, y, z = q.T
    up = n[:, 2]
    soft = h.noise(p, 2.6, 4)
    jag = h.noise(p, 9.0, 8, 2)
    calm = 1 - step(y, 1.10, 1.22)  # no strokes and patches on neck and head, only flat areas
    jag = jag * (0.25 + 0.75 * calm)
    # blue back: three calm tones, light falls on the spine
    c = np.tile(BACK, (len(p), 1))
    c = lay(c, BACK * 1.22, step(up + 0.18 * soft, 0.52, 0.60) * 0.75 * calm)
    c = lay(c, BACK * 0.80, step(0.10 - up + 0.15 * soft, 0.0, 0.07) * 0.7 * calm)
    long = h.noise(np.stack([x * 16, y * 16, z * 2.4], axis=1), 1, 21, 2)  # wet hide: fine strokes along the body
    c = lay(c, BACK * 1.32, step(long, 0.42, 0.55) * 0.35 * calm)
    c = lay(c, BACK * 0.72, step(-long, 0.45, 0.58) * 0.30 * calm)
    for dx, dy, dz, long_, high in DROPS:  # dark drops in two loose rows
        far = np.sqrt(((s_[:, 2] - dz) / long_) ** 2 + (np.hypot(s_[:, 0] - dx, s_[:, 1] - dy) / high) ** 2)
        c = lay(c, BACK * 1.25, (1 - step(far, 1.28, 1.42)) * 0.45)
        c = lay(c, CAP * 0.8, 1 - step(far, 0.96, 1.08))
    # cream belly
    low = line_of(q) + 0.035 * jag - y
    cream = np.tile(BELLY, (len(p), 1))
    cream = lay(cream, PALE, step(-p[:, 1] - 0.25 + 0.1 * soft, 0.0, 0.05) * step(n[:, 1] * -1 + 0.2 * soft, 0.45, 0.55) * 0.8)
    cream = lay(cream, hexa("B5A888"), step(-up + 0.16 * soft, 0.34, 0.42) * 0.75)
    cream = lay(cream, hexa("998C74"), step(-up + 0.12 * soft, 0.72, 0.80) * 0.6)
    bar = np.abs(((y * 9.5 - np.abs(x) * 3.2 + 0.25 * soft) % 1) - 0.5)  # a few pale chevrons on the chest
    cream = lay(cream, hexa("C3B592"), (1 - step(bar, 0.05, 0.10)) * step(z, 0.18, 0.30) * step(1.30 - y, 0.0, 0.1) * step(y, 0.72, 0.85) * 0.55)
    c = lay(c, cream, step(low, -0.006, 0.006))
    c = lay(c, CAP * 1.1, h.line(low, 0.011) * 0.55)  # crisp dark border
    # dark cap with the nape stripe
    at = q - HEAD
    edge = at[:, 1] - (0.045 + 0.022 * jag - 0.15 * at[:, 2])
    cap = np.maximum(step(edge, -0.005, 0.005) * (y > 1.55), (z < 0.50) * step(y, 1.17, 1.22) * step(0.078 + 0.02 * jag - np.abs(x), -0.004, 0.004))
    dark = np.tile(CAP, (len(p), 1))
    dark = lay(dark, CAP * 1.25, step(up, 0.45, 0.75) * step(y, 1.5, 1.6) * 0.7)
    c = lay(c, dark, cap)
    # legs: cream thighs, orange from the knee, rows of scutes in front
    around = np.arctan2(s_[:, 0] - KNEE[0], z - KNEE[2])
    leg = LEG.d(q) < TRUNK.d(keel(q)[0]) + 0.01
    tips = np.abs((around * 1.15 + 0.35 * np.sin(around * 2 + 1)) % 1 - 0.5) * 2  # feathers of uneven breadth and length run out over the knee
    border = KNEE[1] - 0.030 + (0.022 + 0.014 * np.sin(around * 3.1 + 0.7)) * tips**2 + 0.005 * jag - 0.045 * step(KNEE[2] - z, 0.0, 0.05) - y
    c = lay(c, FOOT, step(border, -0.010, 0.010) * leg)
    c = lay(c, scaled(s_, n, y * 15.5 + 0.8 * (z - KNEE[2])), step(border, 0.0, 0.01) * leg)
    c = lay(c, FOOT * 0.55, h.line(border, 0.007) * leg * 0.25)
    # ring around the eye
    far = np.linalg.norm(s_ - EYE, axis=1)
    c = lay(c, CAP * 0.55, (1 - step(far, R * 1.25, R * 1.36)) * 0.9)
    return c


def scaled(q, n, count):
    """Orange skin with broad scutes in front; `count` runs along the limb."""
    c = np.tile(FOOT, (len(q), 1))
    soft = h.noise(q, 3.0, 12)
    c = lay(c, hexa("F2AE62"), step(n[:, 2] * 0.55 - n[:, 1] * 0.5 + n[:, 0] * 0.3 + 0.2 * soft, 0.55, 0.64) * 0.7)
    c = lay(c, hexa("B4622A"), step(-n[:, 2] * 0.5 + n[:, 1] * 0.7 + 0.2 * soft, 0.42, 0.52) * 0.65)
    front = step(-n[:, 1] + n[:, 2] * 0.6, 0.25, 0.45)
    cell = np.abs(count % 1 - 0.5)
    return lay(c, hexa("A85A26"), step(cell, 0.415, 0.46) * front * 0.75)


def sole_tex(p, n, a):
    q = back(both(p)) - ANKLE
    way = np.arctan2(q[:, 0] - 0.03, q[:, 2] + 0.12)
    c = scaled(back(both(p)), n, np.hypot(q[:, 0], q[:, 2]) * 15)
    c = lay(c, hexa("8E4C24"), step(-n[:, 2], 0.35, 0.6) * 0.7)
    dirt = step(0.05 - p[:, 2], 0.0, 0.03)
    return lay(c, hexa("A3602F"), dirt * 0.45)


def web_tex(p, n, a):
    t, u = a[:, 0], a[:, 1]
    c = np.tile(hexa("C26A2C"), (len(p), 1))
    c = lay(c, hexa("DD8A44"), step(t + 0.06 * np.sin(u * 9), 0.52, 0.60) * 0.8)
    for at in (0.3, 0.5, 0.7):  # folds run out like the ribs of an umbrella
        c = lay(c, hexa("934E22"), h.line((u - at) * (0.25 + t), 0.018) * step(t, 0.2, 0.35) * 0.6)
    c = lay(c, hexa("F0B070"), step(t, 0.93, 0.965) * 0.8)
    return lay(c, hexa("7E4420"), a[:, 2] * 0.6)


def bill_tex(p, n, a):
    t, x, y, _ = a.T
    c = np.tile(CAP, (len(p), 1))
    c = lay(c, CAP * 1.4, step(0.34 - np.abs(x), 0.0, 0.05) * step(n[:, 2], 0.4, 0.5) * 0.55)
    c = lay(c, CAP * 0.75, step(-np.sin(x * 26), 0.55, 0.85) * step(0.88 - t, 0, 0.1) * 0.30)
    rim = np.abs(x) - (0.80 + 0.28 * (1 - step(t, 0.16, 0.42))) * np.sqrt(np.clip(1 - (np.clip(t - 0.72, 0, 1) / 0.215) ** 2, 0, 1))
    signal = np.maximum(step(rim, -0.012, 0.012), step(t, 0.915, 0.925)) * step(t, 0.20, 0.22)
    orange = np.tile(FOOT, (len(p), 1))
    orange = lay(orange, hexa("F4B36A"), step(n[:, 2], 0.45, 0.6) * 0.6)
    orange = lay(orange, hexa("F4B36A"), step(t, 0.93, 0.95) * 0.6)
    c = lay(c, orange, signal)
    under = np.tile(hexa("C87338"), (len(p), 1))
    sieve = np.abs(np.sin(t * 74))
    under = lay(under, hexa("8C4722"), (1 - step(sieve, 0.15, 0.4)) * step(np.abs(x), 0.52, 0.6) * 0.8)  # the sieve along the rim
    under = lay(under, hexa("9A5028"), step(0.24 - np.abs(x), 0, 0.06) * 0.5)
    return lay(c, under, step(-y, 0.02, 0.06))


def jaw_tex(p, n, a):
    t, x, y, _ = a.T
    c = np.tile(FOOT, (len(p), 1))
    c = lay(c, hexa("B9652B"), step(-y, 0.45, 0.6) * 0.7)
    inner = np.tile(hexa("B96330"), (len(p), 1))
    inner = lay(inner, hexa("7C3E1E"), (1 - step(np.abs(np.sin(t * 74)), 0.15, 0.4)) * step(np.abs(x), 0.5, 0.58) * 0.8)
    inner = lay(inner, hexa("D98A62"), step(0.3 - np.abs(x), 0.0, 0.04) * step(0.82 - t, 0.0, 0.03) * 0.8)  # the tongue
    return lay(c, inner, step(0.9 - np.abs(x), 0.0, 0.05) * step(n[:, 2], 0.2, 0.5))


def flap_tex(p, n, a):
    t, x, y, _ = a.T
    c = np.tile(BACK * 1.06, (len(p), 1))
    wave = h.noise(p, 3.0, 17)
    c = lay(c, BACK * 1.34, step(x + 0.5 * t + 0.25 * wave, 0.52, 0.60) * 0.55)
    c = lay(c, BACK * 0.80, step(-x - 0.3 * t + 0.25 * wave, 0.42, 0.50) * 0.6)
    for at in RIBS:
        c = lay(c, CAP, h.line(x - at, 0.045) * step(t, 0.24, 0.42) * step(y, 0.0, 0.1) * 0.9)
    tip = step(t - 0.845 - 0.035 * np.cos(x * 8.5), -0.008, 0.008)
    c = lay(c, CAP * (0.95 + 0.1 * wave[:, None]), tip)
    c = lay(c, BACK * 1.45, h.line(t - 0.825 - 0.035 * np.cos(x * 8.5), 0.014) * 0.7)
    return lay(c, CAP * 0.9, step(-y, 0.1, 0.4) * 0.5)


def fan_tex(p, n, a):
    t, x, y, number = a.T
    tone = (0.92 + 0.22 * (np.sin(number * 7.1) * 0.5 + 0.5))[:, None]
    c = np.tile(CAP, (len(p), 1)) * tone
    c = lay(c, CAP * 1.5, step(t, 0.90, 0.93) * 0.8)
    c = lay(c, CAP * 0.6, h.line(x, 0.10) * 0.7)
    return lay(c, CAP * 0.65, step(-y, 0.05, 0.3) * 0.6)


def claw_tex(p, n, a):
    c = np.tile(CAP * 0.85, (len(p), 1))
    return lay(c, CAP * 1.7, step(n[:, 2], 0.55, 0.7) * step(a[:, 0], 0.15, 0.3) * 0.7)


# Parts -------------------------------------------------------------------------------------------------------------------------

DIP = ((0, 0, 0), (0, 0.012, 0.23), (0, -0.045, 0.47), (0, -0.200, 0.69), (0, -0.405, 0.85))  # the bill runs level, the spoon at its end hangs: from the front one sees its face
SPOON = {0: 0.084, 0.13: 0.065, 0.26: 0.056, 0.38: 0.062, 0.48: 0.104, 0.57: 0.186, 0.65: 0.266, 0.74: 0.323, 0.83: 0.334, 0.90: 0.299, 0.955: 0.232, 0.987: 0.136, 1: 0.050}  # half width along the bill
_at = np.array([0, 0.13, 0.26, 0.37, 0.45, 0.50, 0.545, 0.59, 0.635, 0.68, 0.73, 0.78, 0.825, 0.865, 0.90, 0.93, 0.953, 0.972, 0.987, 0.996, 1])
_t = np.array(list(SPOON))
_w, _s = np.array(list(SPOON.values())), np.gradient(np.array(list(SPOON.values())), _t)
_i = np.clip(np.searchsorted(_t, _at, side="right") - 1, 0, len(_t) - 2)
_h = _t[_i + 1] - _t[_i]
_u = (_at - _t[_i]) / _h
SPOON = dict(zip(_at.tolist(), ((2 * _u**3 - 3 * _u**2 + 1) * _w[_i] + (_u**3 - 2 * _u**2 + _u) * _h * _s[_i] + (3 * _u**2 - 2 * _u**3) * _w[_i + 1] + (_u**3 - _u**2) * _h * _s[_i + 1]).tolist()))  # a round curve through these widths
SPOON = {t: w if t < 0.82 else 0.333 * math.sqrt(1 - ((t - 0.815) / 0.187) ** 2) for t, w in SPOON.items()}  # the end is a true half round
RIBS = (-0.48, 0.02, 0.50)
UPPER = [(1, 0), (0.80, 0.50), (0.52, 0.80), (0.24, 0.90), (0, 1.12), (-0.24, 0.90), (-0.52, 0.80), (-0.80, 0.50), (-1, 0), (-0.62, -0.18), (0, -0.05), (0.62, -0.18)]
LOWER = [(1, 0.55), (0.66, 0.10), (0, 0.0), (-0.66, 0.10), (-1, 0.55), (-0.86, -0.30), (-0.45, -0.85), (0, -1.0), (0.45, -0.85), (0.86, -0.30)]
FLAPS = [(1, 0), (0.86, 0.45), (0.60, 0.66), (0.50, 1.0), (0.40, 0.72), (0.12, 0.76), (0.02, 1.1), (-0.08, 0.76), (-0.38, 0.72), (-0.48, 1.0), (-0.58, 0.66), (-0.86, 0.42), (-1, 0), (-0.5, -0.7), (0, -0.9), (0.5, -0.7)]
LEAFY = [(1, 0), (0.45, 0.8), (0, 0.45), (-0.45, 0.8), (-1, 0), (0, -0.5)]


def named(name, parts):
    for p in parts if isinstance(parts, list) else [parts]:
        p["name"] = name
    return parts if isinstance(parts, list) else [parts]


def body_detail(q):
    a = np.abs(q[:, 0])
    eye = np.linalg.norm(np.stack([a, q[:, 1], q[:, 2]], axis=1) - EYE, axis=1)
    head = step(q[:, 1], 1.25, 1.4) * 0.52
    legs = step(0.66 - q[:, 1], 0, 0.1) * step(a, 0.1, 0.2) * 0.55
    return np.maximum.reduce([np.full(len(q), 0.05), head, legs, (1 - step(eye, 0.10, 0.15)) * 0.9])


def sole_detail(q):
    return np.maximum(step(np.hypot(np.abs(q[:, 0]) - ANKLE[0], q[:, 2] - ANKLE[2]), 0.2, 0.5) * 0.25, step(-q[:, 2], 0.13, 0.2) * 0.5)


def hang(v):
    """The rims of the spoon hang a little, so that it has a face from the front."""
    return v - V(0, 1, 0) * (0.030 * np.clip(np.abs(v[:, :1]) / 0.334, 0, 1.1) ** 2)


def bill(rig):
    o, f, dn = BILL, V(0, 0, 1), V(0, -0.055, 0)
    up = d.loft(rig, "head", [o + V(*q) for q in DIP], SPOON, {0: 0.085, 0.27: 0.058, 0.5: 0.060, 0.75: 0.082, 0.95: 0.066, 1: 0.040},
                bill_tex, n=list(SPOON), sec=UPPER, sharp=48, room=1.5, ends=(0.35, 0.05), bend=hang)
    low = d.loft(rig, "jaw", [o + V(*q) * V(1, 1, 0.965) + dn * g for q, g in zip(DIP, (0.55, 0.46, 0.66, 1.20, 1.70))], {t: w * 0.87 for t, w in SPOON.items()}, {0: 0.05, 0.3: 0.034, 0.75: 0.056, 0.95: 0.046, 1: 0.030},
                 jaw_tex, n=list(SPOON), sec=LOWER, sharp=48, room=1.3, ends=(0.35, 0.05), bend=hang)
    at = o + f * 0.27
    holes = [d.spot(rig, "head", [up], at + V(x, 0.3, 0), (0, -1, 0), unit(f + V(x * 2, 0, 0)), 0.036, 0.0105, hexa("10161B")) for x in (0.030, -0.030)]
    return named("bill", [up, low, *holes])


def eyes(rig):
    one = d.eyeball(rig, "head", EYE, R, LOOK, hexa("F0932E"), (31, 31), 66, 20, glint=False)
    one += d.glints(rig, "head", EYE, R, LOOK, [(0.40, 0.20, 0.15, (0.86, 0.89, 0.86)), (-0.26, -0.22, 0.07, (0.42, 0.42, 0.44))])
    one.append(d.lid(rig, "lid_l", EYE, R, LOOK, 46, 175, BACK * 0.84, CAP * 0.55, bulge=1.095, across=9, rows=5))
    one[-1]["lit"] = False  # one colour: no baked stripe when closed
    one.append(d.lid(rig, "head", EYE, R, LOOK, -52, -130, BACK * 0.95, CAP * 0.55, rows=1, bulge=1.055, across=8))
    return named("eyes", one + [h.mirror(p, rig) for p in one])


def crest(rig):
    out = []
    for i, (dx, long) in enumerate(((-0.065, 0.20), (0.01, 0.27), (0.08, 0.18))):
        p = HEAD + V(dx, 0.13, -0.10)
        line = [p, p + V(dx * 0.6 + 0.02, 0.05, -long * 0.6), p + V(dx * 1.2 + 0.05, 0.03 + 0.03 * i, -long * 1.2)]
        out.append(d.loft(rig, "crest", line, [0.048, 0.064, 0.008], [0.040, 0.038, 0.006], fan_tex, n=5, sec=LEAFY, number=i * 0.7, sharp=30, ends=(0.3, 0.5)))
    return named("crest", out)


def tail(rig):
    out = []
    for i in range(7):
        t = (i - 3) / 3
        p = V(0.07 * t, 1.00 - 0.02 * abs(t) - 0.006 * (i % 2), -0.70)
        long = 0.50 - 0.07 * abs(t)
        way = unit(V(1.05 * t, 0.95 - 0.12 * abs(t), -1))
        line = [p - way * 0.06, p + way * long * 0.55, p + way * long * 0.88 + V(0, 0.035, 0), p + way * long + V(0, 0.05, 0)]
        out.append(d.loft(rig, "tail", line, [0.045, 0.100, 0.096, 0.045], [0.022, 0.02, 0.014, 0.008], fan_tex, n=5, sec=LEAFY, up=(0, 1, 0.3), number=i, sharp=30))
    return named("tail", out)


def flaps(rig):
    r0 = FLAP
    pts = [r0 + V(0.02, 0, 0.05), V(0.415, 1.035, -0.02), V(0.462, 0.985, -0.30), V(0.475, 0.925, -0.60), V(0.515, 0.875, -0.86)]  # lies on the flank, the tip stands free

    def smooth(t, sec):  # the ribs rise only behind the shoulder
        plain = np.stack([sec[:, 0], np.where(sec[:, 1] < 0, -1, 1) * 0.72 * np.sqrt(np.clip(1 - sec[:, 0] ** 2, 0, 1))], axis=1)
        keep = float(step(A([t]), 0.16, 0.50)[0])
        return sec * keep + plain * (1 - keep)
    one = d.loft(rig, "flap_l", pts, {0: 0.095, 0.14: 0.130, 0.28: 0.160, 0.42: 0.182, 0.56: 0.196, 0.70: 0.198, 0.81: 0.184, 0.90: 0.152, 0.955: 0.112, 0.988: 0.070, 1: 0.035}, [0.070, 0.066, 0.056, 0.042, 0.022], flap_tex, n=(0, 0.14, 0.28, 0.42, 0.56, 0.7, 0.81, 0.90, 0.955, 0.988, 1), sec=FLAPS, flare=smooth, up=V(1, 0.30, 0.10), sharp=50, room=1.15, ends=(0.35, 2.2))
    return named("flaps", [one, h.mirror(one, rig)])


def feet(rig):
    both_feet = lambda q: SOLE.d(np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], axis=1))  # normals of the mirrored foot come from the form, so the form needs both
    skin = d.skinned(rig, both_feet, 1400, sole_tex, ((-0.9, -0.1, -0.5), (0.9, 0.3, 0.8)), sole_detail, cell=0.016, soft=0.05, room=1.0,
                     weigh=lambda q: {key: w * (q[:, 0] * sg > 0) for sg, side in ((1, "l"), (-1, "r")) for key, w in foot_weights(side)(q).items()})
    one = []
    for (_, _, a), (_, _, b) in zip(TOES, TOES[1:]):  # the webbing sags between the toes
        grid, hub = [], V(0, -0.045, 0.05)
        for v in np.linspace(0.12, 1, 5):
            row = []
            for u in np.linspace(0, 1, 6):
                edge = 1.0 - 0.17 * math.sin(math.pi * u)
                row.append(ANKLE + hub + (a + (b - a) * u - hub) * v * edge + V(0, -0.016 * math.sin(math.pi * u) * v + 0.045 * math.sin(math.pi * v), 0))
            grid.append(row)
        one.append(d.plate(rig, foot_weights("l"), grid, 0.022, web_tex, sharp=60))
    for _, _, t in TOES:
        o = unit(t)
        q = ANKLE + t + o * 0.022
        one.append(d.loft(rig, "toes_l", [q, q + o * 0.055, q + o * 0.10, q + o * 0.135 + V(0, -0.026, 0)], [0.046, 0.041, 0.028, 0.006], [0.048, 0.041, 0.028, 0.006], claw_tex, n=5, sec=d.ROUND(8), sharp=60))
    return named("feet", [skin, *one, *(h.mirror(p, rig) for p in one)])


def build(folder, paint):
    k.reset()
    rig = m.Rig([(n, up, w3(at), why, *limbs) for n, up, at, why, *limbs in BONES])
    body = d.skinned(rig, body_field, 2500, body_tex, ((-0.8, 0.0, -1.1), (0.8, 1.9, 1.1)), body_detail, cell=0.026, soft=0.085, room=lambda q: np.where(q[:, 1] > 1.3, 1.5, 0.95))
    q = back(body["v"])  # the feathered thigh goes with the leg
    for side, sg in (("l", 1), ("r", -1)):
        mine = step(0.90 - q[:, 1], 0.0, 0.18) * step(q[:, 0] * sg, 0.07, 0.17) * step(TRUNK.d(keel(q)[0]) - LEG.d(q), -0.09, 0.0)
        trunk_, thigh = rig.names.index("body"), rig.names.index(f"thigh_{side}")
        give = body["w"][:, trunk_] * mine
        body["w"][:, trunk_] -= give
        body["w"][:, thigh] += give
    parts = [*named("body", body), *bill(rig), *eyes(rig), *crest(rig), *tail(rig), *flaps(rig), *feet(rig)]
    d.finish(ID, folder, rig, parts, None, HEIGHT, paint)


# Poses -------------------------------------------------------------------------------------------------------------------------


def sided(table):
    """name_ = both sides, the right one mirrored."""
    out = {}
    for bone, (x, y, z) in table.items():
        if bone.endswith("_"):
            out[bone + "l"], out[bone + "r"] = [x, y, z], [x, -y, -z]
        else:
            out[bone] = [x, y, z]
    return out


wide = lambda by: d.closing(EYE, LOOK, -by)
POSES = {
    "rest": {"neck": [0, 2, 0], "head": [6, 6, 3], "tail": [14, 0, 0]},
    "curious": {**sided({"body": [-9, 0, 0], "neck": [-7, -4, 0], "head": [27, 12, 15], "jaw": [-8, 0, 0], "tail": [-26, 0, 0], "crest": [-48, 0, 0], "flap_": [0, -12, -6], "thigh_l": [9, 0, 0]}),
                "thigh_r": [68, 0, 7], "shank_r": [-64, 0, 0], "foot_r": [-2, 0, -7], "toes_r": [-9, 0, 0], **wide(9)},
    "shy": {**sided({"body": [0, -24, 0], "neck": [50, 26, 0], "head": [-50, 74, 0], "tail": [22, 0, 0], "crest": [16, 0, 0], "thigh_": [42, 0, 0], "shank_": [-88, 0, 0], "foot_": [46, 0, 0]}), "flap_l": [0, 2, 0], "flap_r": [0, -2, 0], **d.droop(EYE, LOOK, 24, 32)},
    "step": {"body": [0, 0, 3], "neck": [-4, 0, -2], "head": [3, -8, 0], "jaw": [-2, 0, 0], "thigh_l": [55, 0, -8], "shank_l": [-66, 0, 0], "foot_l": [8, 0, 8], "toes_l": [-9, 0, 0], "thigh_r": [-10, 0, 0], "shank_r": [4, 0, 0],
             "foot_r": [6, 0, -3], "flap_l": [0, -8, -4], "flap_r": [0, 8, 4], "tail": [-6, 0, 0]},
}
MOVES = {"curious": {"head": [0, 0.07, -0.02]}, "shy": {"head": [0, -0.15, 0.02]}}
DRAWN = {"head": [0, -14, 0], "thigh_l": [57, 0, 0], "shank_l": [-36, 0, 0], "foot_l": [-51, 0, 0]}


def rig_of(folder):
    d.write_rig(ID, folder, {b[0]: b[3] for b in BONES}, POSES, MOVES, d.closing(EYE, LOOK, 98), ("foot_l", "foot_r", "toes_l", "toes_r"), extra={"drawn": DRAWN}, on={"drawn": ("foot_r", "toes_r"), "step": ("foot_r", "toes_r"), "curious": ("foot_l", "toes_l")})


if __name__ == "__main__":
    d.main(ID, build, rig_of, (0, 0.92, 0.28), 2.15, (0.05, 1.48, 0.85, 0.55, 42, 10))
