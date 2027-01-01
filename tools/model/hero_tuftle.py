"""Hero piece Tuftle (common), after docs/konzept-art/tuftle.png.

  blender -b --factory-startup --python tools/model/hero_tuftle.py -- OUT_DIR [form|paint]

Sizes and places of the parts come from tools/concept/species/tuftle.py. Common, so no spectacle: clean outline, real layers in the
mat, two tones per surface, a good stance.
Same bones as before (Config/Beasts), the poses stay valid. Blender axes: looks to -Y, ground z = 0.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import kit as k
import meadow_animals_a as m
import species as s
from species import both, chain, cone, cut, ell, slope, step, su

A, unit, hexa, lay = np.array, h.unit, h.hexa, h.lay
DEEP, LEAF, TIP, SKIN, LIP, IRIS = (hexa(c) for c in ("2C3A1E", "6B7A3C", "A8AE62", "7C6653", "C2959B", "D9A441"))  # skin and lip lighter than on the sheet: the light of the game swallows them (measured at the catch ground)
PALE = hexa("CDD08A")  # the light side of a tip, as in the drawing
at = lambda x, y, z: A((x, -z, y), float)  # the drawing has y up and looks to +z
EYE, LOOK, R = at(0.325, 0.765, 1.055), unit(at(0.88, 0.04, 0.55)), 0.108
LEGS = ((-0.56, 0.50), (0.75, 0.50))  # a little wider than drawn: two clear feet with a gap from the front
NOSTRIL = at(0.1, 0.665, 1.46)
top = lambda z: 1.44 - 0.34 * ((z + 0.25) / 1.25) ** 2  # line of the back in the drawing
wid = lambda z: 0.74 - 0.20 * ((z + 0.15) / 1.25) ** 2


def lip_field(p):
    """Broad upper lip that hangs over the lower one: seven thick fingers side by side, grown together."""
    q, parts = both(p), []
    for i in range(4):
        t_ = i / 3
        x = 0.345 * t_  # wider than drawn, it is the sign of the animal from afar
        parts.append(cone(q, at(x * 0.82, 0.62 - 0.05 * t_ * t_, 1.35 - 0.20 * t_ * t_), at(x * 1.06, 0.41 + 0.02 * t_ * t_, 1.475 - 0.24 * t_ * t_), 0.125, 0.102))
    d = su(0.1, *parts, ell(p, at(0, 0.57, 1.28), (0.32, 0.2, 0.18)))
    d = cut(0.035, d, cone(p, at(0, 0.50, 1.63), at(0, 0.33, 1.63), 0.035, 0.06))  # the cleft in the middle, with it the lip plucks
    return cut(0.02, d, ell(q, at(0.1, 0.665, 1.475), (0.05, 0.03, 0.034)))  # nostrils lie in small hollows


def head_field(p):
    q = both(p)
    d = su(0.14, ell(p, at(0, 0.8, 0.86), (0.4, 0.4, 0.38)), cone(p, at(0, 0.72, 0.9), at(0, 0.54, 1.28), 0.35, 0.25))
    d = su(0.08, d, ell(q, at(0.27, 0.58, 0.98), (0.12, 0.2, 0.15)))  # cheek muscle, it chews all day
    brow = chain(q, tuple((*(EYE + w), r) for w, r in ((at(-0.1, 0.075, 0.07), 0.03), (at(-0.015, 0.105, 0.045), 0.042), (at(0.05, 0.075, -0.04), 0.036), (at(0.05, 0.02, -0.12), 0.03))), 4)
    d = su(0.035, d, brow)
    return cut(0.02, d, np.linalg.norm(q - EYE, axis=1) - R * 0.97)


def leg_field(p, y, x):
    q = both(p)
    d = su(0.1, cone(q, (x, y, 0.64), (x * 1.06, y, 0.2), 0.25, 0.2), ell(q, (x * 1.06, y - 0.05, 0.13), (0.235, 0.26, 0.135)))
    d = su(0.03, d, *[ell(q, (x * 1.06 + j * 0.115, y - 0.2 + 0.03 * abs(j), 0.1), (0.07, 0.11, 0.085)) for j in (-1, 0, 1)])  # three toes
    d = su(0.02, d, ell(q, (x * 1.05, y - 0.01, 0.3), (0.222, 0.222, 0.026)), ell(q, (x * 1.04, y - 0.01, 0.385), (0.226, 0.226, 0.026)))  # folds over the foot
    return np.maximum(d, -q[:, 2])


def field(p):
    d = su(0.16, ell(p, at(0, 0.86, -0.2), (0.70, 1.0, 0.62)), ell(p, at(0, 0.92, -0.62), (0.62, 0.62, 0.54)), cone(p, at(0, 0.88, 0.55), at(0, 0.72, 0.9), 0.5, 0.38))
    d = su(0.14, d, head_field(p))
    d = su(0.03, d, lip_field(p))
    d = np.minimum(cut(0.02, d, ell(p, at(0, 0.34, 1.15), (0.24, 0.27, 0.1))), ell(p, at(0, 0.345, 1.11), (0.22, 0.27, 0.088)))  # lower jaw with a real gap under the lip
    for y, x in LEGS:
        d = su(0.09, d, leg_field(p, y, x))
    return d


def skin_tex(p, n, a):
    q = both(p)
    c = np.tile(SKIN * 0.93, (len(p), 1))
    patch = h.noise(p * (1, 1, 0.6), 3.0, 3)
    c = lay(c, SKIN * 1.2, step(patch, 0.02, 0.12) * 0.7)  # two tones in patches with a clear rim, as drawn
    c = lay(c, SKIN * 1.28, step(patch, 0.34, 0.42) * step(n[:, 2] + n[:, 0] * np.sign(p[:, 0]) * 0.5, 0.0, 0.6) * 0.6)
    c = lay(c, SKIN * 0.7, step(-patch, 0.25, 0.36) * 0.7)
    c = lay(c, SKIN * 1.1, h.noise(p, 16, 9) * 0.5)
    c = lay(c, SKIN * 0.45, step(-p[:, 2], -0.55, -0.3) * step(-n[:, 2], 0.0, 0.8) * 0.85)  # belly and throat
    c = lay(c, DEEP * 1.5, step(p[:, 2], 0.55, 0.95) * step(p[:, 1], -0.84, -0.62) * 0.92)  # under the mat
    c = lay(c, SKIN * 0.55, step(0.2 - p[:, 2], 0.0, 0.2) * 0.5)  # earth on the feet
    folds = np.abs(np.sin(p[:, 2] * 37 + h.noise(p, 3, 5) * 2.4))
    c = lay(c, SKIN * 0.48, (1 - step(folds, 0.05, 0.25)) * step(0.62 - p[:, 2], 0, 0.1) * step(p[:, 2], 0.2, 0.25) * step(p[:, 1], -0.95, -0.9) * 0.55)
    far = np.linalg.norm((q - EYE) * (1, 0.9, 1.0), axis=1)
    wrinkle = np.abs(np.sin(far * 70 + h.noise(p, 5, 6) * 1.6))
    c = lay(c, SKIN * 0.5, (1 - step(wrinkle, 0.1, 0.5)) * (1 - step(far, 0.15, 0.27)) * 0.65)
    c = lay(c, SKIN * 0.34, (1 - step(far, R * 1.0, R * 1.4)) * 0.9)
    rim = lip_field(p)
    lip = np.tile(LIP, (len(p), 1))  # broad calm planes: light on top, the signal colour, dark below
    soft = 0.04 * h.noise(p, 2.2, 14)
    lip = lay(lip, hexa("D8B1B3"), step(n[:, 2] * 0.8 - n[:, 1] * 0.45 + soft, 0.60, 0.65) * 0.85)
    lip = lay(lip, LIP * 0.8, step(-n[:, 2] + soft, 0.1, 0.15) * 0.8)
    pleat = np.abs(np.sin(p[:, 0] * 15 + 0.4))
    lip = lay(lip, LIP * 0.72, (1 - step(pleat, 0.02, 0.2)) * step(0.48 - p[:, 2], 0.0, 0.1) * 0.5)  # a few pleats, with them it plucks
    lip = lay(lip, LIP * 0.86, step(0.54 - p[:, 2] + soft, 0.0, 0.03) * 0.6)  # deeper pink towards the edge
    lip = lay(lip, hexa("8C5A68"), step(0.43 - p[:, 2] - 0.03 * (p[:, 0] / 0.35) ** 2, 0.0, 0.012) * 0.85)  # the crease of the mouth
    back = (p[:, 2] - 0.67) * 0.8 - (-p[:, 1] - 1.34) * 0.75 + 0.012 * h.noise(p, 5, 31)  # where the pink ends
    c = lay(c, lip, (1 - step(rim, 0.05, 0.075)) * (1 - step(back, 0.064, 0.084)))
    return c


def detail(p):
    q = both(p)
    face = step(-p[:, 1], 0.72, 0.95) * 0.66
    eye = 1 - step(np.linalg.norm(q - EYE, axis=1), 0.15, 0.28)
    lip = 1 - step(lip_field(p), 0.03, 0.12)
    legs = step(0.55 - p[:, 2], 0, 0.15) * 0.6 + step(0.2 - p[:, 2], 0, 0.06) * step(-np.minimum(p[:, 1] + 0.62, 1), 0, 0.1) * 0.2
    return np.maximum.reduce([face, eye * 0.95, lip * 0.8, legs])


def blade_tex(p, n, a):
    t, u, number, under = a.T
    hue, two = np.sin(number * 12.9) * 0.5 + 0.5, np.sin(number * 78.2) * 0.5 + 0.5  # every bristle its own
    leaf = LEAF * (0.82 + 0.34 * hue)[:, None]
    c = lay(leaf, leaf * 0.62 + DEEP * 0.15, step(-u, -0.04, 0.04) * 0.8)  # one half in its own shade
    fibre = np.sin(u * 14 + number * 5 + h.noise(np.stack([t * 3, u * 5, number * 7], axis=1), 1, 3) * 1.4)
    c = lay(c, leaf * 1.35, step(fibre, 0.5, 0.95) * 0.35)
    c = lay(c, leaf * 0.55, step(-fibre, 0.6, 0.95) * 0.35)
    c = lay(c, DEEP, (1 - step(t, 0.0, 0.3)) * 0.85)
    jag = h.noise(np.stack([u * 2.4, number * 11, t * 1.2], axis=1), 1, 7)
    dry = step(t + jag * 0.07 + np.abs(u) * 0.1 - 0.2 * two, 0.63, 0.70)  # the pale tip starts somewhere else on every strip
    straw = np.tile(TIP, (len(t), 1)) * (0.94 + 0.14 * hue)[:, None]
    straw = lay(straw, PALE, step(u, -0.02, 0.02) * step(t, 0.72, 0.8) * 0.75)
    straw = lay(straw, TIP * 0.72, step(-fibre, 0.3, 0.9) * 0.5)
    c = lay(c, straw, dry * (1 - under * 2.2))
    c = lay(c, hexa("7A6A3A"), step(t + jag * 0.03, 0.95, 0.985) * 0.8)  # brown at the very end
    c = lay(c, DEEP, h.line(u, 0.16) * (0.34 - 0.25 * dry) * step(0.9 - t, 0, 0.1))  # the keel
    c = lay(c, DEEP * 0.9, step(np.abs(u), 0.86, 0.97) * (1 - dry) * 0.55)  # dark rims part the strips from each other
    return lay(c, DEEP, under * 0.8)


def strip(rig, bone, path, ups, half, number, high=0.34):
    """Stiff bristle: a keel on top, flat below, a real tip."""
    return h.blade({bone: 1}, path, ups, half, high, blade_tex, number, rig)


def mat(rig):
    """The mat of the drawing: long strips from the parting over both flanks in four layers, two over the rump, fringe, ruff."""
    rng = np.random.default_rng(5)
    parts, count = [], [0]
    wide, spear = A((0.62, 0.95, 1.05, 0.82, 0.0)), A((0.62, 1.0, 1.0, 0.6, 0.0))

    def put(bone, path, out, half, high=0.34, dark=0.0):
        path, out = A(path), A(out)
        number = count[0] * 0.3719
        count[0] += 1
        parts.append(strip(rig, bone, path, out, half, number, high))
        parts[-1]["a"][:, 3] = dark

    for layer, many, first in ((0, 17, 0.5), (1, 16, 0.34), (2, 13, 0.16), (3, 10, 0.0)):
        for side in (1, -1):
            for i in range(many):
                z = 0.74 - 0.05 * layer + (-1.78 + 0.1 * layer) * (i + 0.25 * (side > 0)) / (many - 0.75) + rng.uniform(-0.03, 0.03)
                reach = (1.02, 0.84, 0.64, 0.42)[layer] * rng.uniform(0.78, 1.08) * (0.93 if z < -0.45 else 1)
                push = 0.015 + 0.05 * layer
                sweep = 0.16 * (z + 0.15) + (rng.uniform(-0.07, 0.04) if layer < 2 else rng.uniform(-0.42, -0.02))  # the upper ones lie across each other, all a little backwards
                over = rng.uniform(0.0, 0.16) if layer == 3 else 0  # some begin beyond the parting: from above there is no combed line
                high, out_x = top(z), wid(z)
                path, ups = [], []
                for t in np.linspace(min(first, reach * 0.45), reach, 5):
                    angle = min(t * 1.72, 1.6)
                    flare = 0.05 * max(0, t - 0.7) * (1 + math.sin(z * 9))
                    x = 0.02 + (out_x + 0.06 + push) * math.sin(angle) + flare
                    y = 0.84 + (high - 0.84 + push) * math.cos(angle) - max(0, t - 0.55) * 1.22
                    x = side * (x - over * (1 - t) ** 3) + (0.06 * math.sin(z * 6.1) + 0.03 * math.sin(z * 15)) * (1 - t) ** 2  # the parting wanders
                    path.append(at(x, max(y + over * 0.25 * (1 - t) ** 3, 0.1), z + sweep * t ** 1.2))
                    ups.append(at(side * (0.35 + math.sin(angle)), math.cos(angle) + 0.1, 0))
                put(("mane_" if z > -0.1 else "mat_") + ("l" if side > 0 else "r"), path, ups, wide * rng.uniform(*((0.065, 0.1), (0.07, 0.105), (0.085, 0.115), (0.1, 0.125))[layer]), dark=(0, 0.02, 0.08, 0.14)[layer])
    for layer, many in ((0, 11), (1, 9), (2, 7)):  # rump: they fall backwards
        for i in range(many):
            t = (i - (many - 1) / 2) / ((many - 1) / 2) * (1 - 0.12 * layer) + (0.06 if layer == 1 else 0)
            x, y, long = 0.5 * t, top(-0.92) - 0.02 + 0.06 * layer, (1 - 0.18 * abs(t)) * (0.95, 0.66, 0.37)[layer] * rng.uniform(0.9, 1.06)
            z = -1.24 - 0.03 * layer
            line = [(x * 0.35, y + 0.03, -0.72), (x * 0.85, y - 0.035, -1.0), (x * 1.1, y - 0.2 * long - 0.04, z + 0.07), (x * 1.22, y - 0.62 * long, z + 0.08 * t * t), (x * 1.3, y - 1.08 * long, z + 0.05 + 0.1 * t * t)]
            put("mat_l" if t > 0 else "mat_r", [at(*q) for q in line], [at(x * 0.4, 1, -0.2), at(x * 0.6, 0.9, -0.4), at(x, 0.5, -0.9), at(x, 0.1, -1), at(x, 0, -1)], wide * rng.uniform(0.098, 0.118), dark=0)
    # fringe: falls over brow and cheeks, parted so that one eye looks out
    for x, dx, long, y, w in ((-0.06, -0.20, 0.44, 0.02, 0.10), (0.06, 0.02, 0.34, 0.03, 0.09), (-0.16, -0.20, 0.50, 0.0, 0.10), (0.16, 0.20, 0.36, 0.0, 0.09), (0.26, 0.18, 0.56, -0.03, 0.10), (-0.26, -0.14, 0.60, -0.03, 0.10),
                              (0.36, 0.22, 0.62, -0.08, 0.10), (-0.36, -0.20, 0.66, -0.08, 0.10), (0.44, 0.26, 0.66, -0.14, 0.10), (-0.44, -0.24, 0.66, -0.14, 0.10), (0.0, -0.08, 0.28, 0.06, 0.08), (0.11, 0.13, 0.26, 0.05, 0.08)):
        far = abs(x) > 0.3
        f, p = 0.20 if far else 0.30, A((x, 1.33 + y, 0.5))
        line = [p, p + (dx * 0.35, 0.04, f), p + (dx * 0.65, -0.03 - 0.12 * long * far, f + long * (0.16 if far else 0.36)), p + (dx * 0.95, -0.15 - 0.32 * long * far, f + long * (0.25 if far else 0.62)), p + (dx * 1.2, -0.34 - 0.75 * long * far, f - 0.02 + long * (0.22 if far else 0.8))]
        put("fringe", [at(*q) for q in line], [at(x * (2.0 if far else 0.4), 1, 0.3), at(x * (2.0 if far else 0.4), 1, 0.5)] + [at(x * (3 if far else 0.4), 0.7, 0.8)] * 3, wide * w * 1.15)
    # the ruff never lies flat: three uneven bunches (tall, middle, low), one strip of it is snapped over
    for i, (x, z, lean, back, long) in enumerate(((-0.05, 0.20, -0.50, -0.22, 0.50), (0.04, 0.16, -0.05, -0.30, 0.82), (0.09, 0.10, 0.42, -0.34, 0.62), (0.02, 0.05, 0.16, -0.52, 0.66),
                                                  (-0.10, -0.24, -0.55, -0.50, 0.52), (-0.04, -0.30, -0.24, -0.62, 0.60), (0.06, -0.30, 0.36, -0.60, 0.50),
                                                  (0.02, -0.62, 0.10, -0.85, 0.50), (0.08, -0.66, 0.34, -0.95, 0.40), (-0.06, -0.60, -0.28, -0.90, 0.42),
                                                  (-0.02, 0.28, -0.16, 0.10, 0.30), (0.07, 0.26, 0.28, 0.02, 0.28), (0.0, -0.14, -0.2, -0.7, 0.34), (0.05, -0.16, 0.3, -0.7, 0.32), (0.02, -0.48, -0.1, -0.9, 0.3), (-0.08, 0.02, -0.7, -0.4, 0.34))):
        d = unit((lean, 1.0, back))
        p = A((x, top(z) - 0.03, z))
        end = p + d * long * 0.86 + A((lean * 0.5, -0.10, back * 0.55 - 0.03)) * long if i != 6 else p + d * long * 0.62 + (0.30, -0.10, -0.05)
        mid = p + d * long * 0.5
        line = [p, (p + mid) / 2 + d * 0.01, mid, (mid + end) / 2 + d * 0.03 * (3 if i == 6 else 1), end]
        put(("mane_" if z > -0.3 else "mat_") + ("l" if x > 0 else "r"), [at(*q) for q in line], [at(0, 0.3, 1)] * 5, spear * (0.1 + 0.05 * (long - 0.5)), 0.4)
    return parts


def claw_tex(p, n, a):
    c = np.tile(TIP * 1.05, (len(p), 1))
    c = lay(c, PALE * 1.05, step(n[:, 2], 0.3, 0.6) * 0.8)
    return lay(c, SKIN * 0.9, (1 - step(a[:, 0], 0.0, 0.35)) * 0.9)


def nostril(rig):
    """Small crisp dark oval lying on the lip, as drawn."""
    slope = lambda q: unit(A([field(A([q + d]))[0] - field(A([q - d]))[0] for d in np.eye(3) * 0.01]))
    def land(q):
        for _ in range(12):
            q = q - slope(q) * field(A([q]))[0]
        return q
    c = land(NOSTRIL)
    out = slope(c)
    x = unit(np.cross((0, 0, 1), out))
    y = np.cross(out, x)
    ring = [land(c + x * math.cos(w) * 0.046 + y * math.sin(w) * 0.03) + out * 0.006 for w in np.arange(12) / 12 * math.tau]
    return m.part([c + out * 0.006, *ring], [(0, 1 + i, 1 + (i + 1) % 12) for i in range(12)], hexa("1E1418"), rig.only(13, head=0.4, lip=0.6), [out] * 13, lit=False)


def extras(rig):
    lid, edge = SKIN * 1.02, SKIN * 0.45
    one = m.eye(rig, "head", EYE, R, unit(at(0.88, -0.08, 0.55)), IRIS, pupil=(33, 11), wide=60, sides=14)
    one += [m.visor(rig, "lid_l", EYE, R, LOOK, 19, 140, lid, edge, across=8), m.visor(rig, "head", EYE, R, LOOK, -40, -115, lid, edge, rows=1, across=8)]
    one.append(nostril(rig))
    for y, x in LEGS:
        for j in (-1, 0, 1):
            p = A((x * 1.06 + j * 0.115, y - 0.25 + 0.04 * abs(j), 0.105))
            line = [(*(p + (0, 0.05, 0.01)), 0.05, 0.044), (*p, 0.056, 0.048), (*(p + (j * 0.012, -0.065, -0.012)), 0.048, 0.04), (*(p + (j * 0.02, -0.12, -0.06)), 0.016, 0.014)]
            one.append(h.hose(line, 7, {"foot_f_l" if y < 0 else "foot_h_l": 1}, rig, claw_tex, sharp=50))
    return mat(rig) + one + [h.mirror(p, rig) for p in one]


OLD = m.TUFTLE
JOINTS = {"body": (0, 0.45, 0.85), "chest": (0, 0.05, 0.88), "head": (0, -0.6, 0.86), "lip": (0, -1.24, 0.62), "jaw": (0, -0.95, 0.46), "lid_l": tuple(EYE), "lid_r": (-EYE[0], *EYE[1:]), "fringe": (0, -0.5, 1.33),
          "mane_l": (0.04, -0.25, 1.42), "mane_r": (-0.04, -0.25, 1.42), "mat_l": (0.04, 0.45, 1.36), "mat_r": (-0.04, 0.45, 1.36)}
LIMBS = {"body": [((0, 0.25, 0.95), (0, 0.8, 0.9), 0.5, 0.45)], "chest": [((0, -0.1, 0.98), (0, -0.42, 0.95), 0.46, 0.42)], "head": [((0, -0.88, 0.82), (0, -1.2, 0.64), 0.38, 0.26)],
         "lip": [((-0.28, -1.42, 0.5), (0.28, -1.42, 0.5), 0.14, 0.14)], "jaw": [((0, -1.05, 0.37), (0, -1.3, 0.37), 0.09, 0.08)]}


def bones():
    out = []
    for name, parent, joint, why, *limbs in OLD["bones"]:
        if name.startswith(("leg", "foot")):
            part, where, side = name.split("_")
            y, x = LEGS[0] if where == "f" else LEGS[1]
            x *= 1 if side == "l" else -1
            joint = (x, y, 0.66) if part == "leg" else (x, y, 0.33)
            limbs = [[((x, y, 0.56), (x, y, 0.42), 0.21, 0.2)]] if part == "leg" else [[((x * 1.06, y, 0.25), (x * 1.06, y - 0.08, 0.08), 0.2, 0.22)]]
        else:
            joint, limbs = JOINTS[name], [LIMBS[name]] if name in LIMBS else []
        out.append((name, parent, joint, why, *limbs))
    return out


def build(folder, size=1024):
    k.reset()
    rig = m.Rig(bones())
    body = m.skin(rig, field, 2300, lambda p, n: skin_tex(p, n, None), ((-1.2, -2.0, -0.1), (1.2, 1.5, 1.8)), detail, 0.035, 0.12)
    body["tex"] = skin_tex
    body["a"] = np.zeros((len(body["v"]), 1))
    rig.body = body
    all_ = h.whole([body, *extras(rig)])
    uv, colors = h.bake(all_, size, folder / "tuftle_skin.png", 0.55, 0.85)
    grow = 1.0  # the parts already have the sizes of the drawing
    all_["v"], rig.joint = all_["v"] * grow, rig.joint * grow
    extent = all_["v"].max(axis=0) - all_["v"].min(axis=0)
    info = {"species": "tuftle", "height": round(float(extent[2]), 2), "triangles": len(all_["f"]), "size": [round(float(extent[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    data = h.export(folder, "tuftle_skin", all_, uv, colors, rig, info)
    poses = {**OLD["poses"], "rest": {"head": [2, 7, 4], "leg_f_l": [7, 0, 0], "leg_f_r": [-5, 0, 0], "leg_h_l": [-4, 0, 0], "leg_h_r": [4, 0, 0]}}
    blink = {"lid_l": m.blink(EYE, LOOK, 67), "lid_r": m.blink((-EYE[0], *EYE[1:]), (-LOOK[0], *LOOK[1:]), 67)}
    poses["shy"] = {**poses["shy"], "lid_l": m.blink(EYE, LOOK, 32), "lid_r": m.blink((-EYE[0], *EYE[1:]), (-LOOK[0], *LOOK[1:]), 32)}
    # shy = it lies down on its belly, the legs vanish under the mat: a tussock again
    poses["shy"].update(head=[-5, 0, 0], lip=[-4, 0, 0], fringe=[-20, 0, 0], mane_l=[0, 0, -8], mane_r=[0, 0, 8], mat_l=[0, 0, -8], mat_r=[0, 0, 8])
    for leg in ("f_l", "f_r", "h_l", "h_r"):
        poses["shy"]["leg_" + leg], poses["shy"]["foot_" + leg] = [0, 0, -10 if leg.endswith("l") else 10], [0, 0, 10 if leg.endswith("l") else -10]
    down = 0.25
    lift, floats = {}, {i + 1 for i, n in enumerate(rig.names) if n.startswith(("mat_", "mane_", "fringe"))}
    for pose, turns in poses.items():
        low = min(p[1] for p, w in zip(m.posed(data, turns)[0], data["w"]) if w[0][0] not in floats)
        lift[pose] = [0, round(-(0.05 if pose == "shy" else 0) - low, 3), 0]
    lift["shy"] = [0, -down, 0]
    old = json.loads((m.ROOT / "world/rigs/tuftle.json").read_text())
    old.update(height=info["height"], moves={"shy": {"leg_" + leg: [0, down, 0] for leg in ("f_l", "f_r", "h_l", "h_r")}}, size=info["size"], poses=poses, root_offset=lift, blink=blink,
               bones=[{"name": n, "parent": rig.names[rig.parent[i]] if rig.parent[i] >= 0 else None, "joint": data["bones"][i]["joint"], "purpose": rig.why[i]} for i, n in enumerate(rig.names)])
    (folder / "tuftle_rig.json").write_text(json.dumps(old, indent=1))
    print("BUILT", info, "bones", len(rig.names), "skin", len(body["f"]), "lift", lift)


def look(folder, what):
    data, rig = json.loads((folder / "tuftle_skin.json").read_text()), json.loads((folder / "tuftle_rig.json").read_text())
    layer = (data, rig["poses"]["rest"], rig["root_offset"]["rest"], None, folder / "tuftle_skin.png", False)
    face = ("face", (0.05, -1.05, 0.7), 0.62, 38, 13)
    h.pictures(folder / "look", "tuftle", [layer], (0, -0.2, 0.82), 2.15, what, zoom=(face,))


def moods(folder):
    data, rig = json.loads((folder / "tuftle_skin.json").read_text()), json.loads((folder / "tuftle_rig.json").read_text())
    for pose in ("curious", "shy", "step", "blink"):
        turns = rig["blink"] if pose == "blink" else rig["poses"][pose]
        layer = (data, turns, rig["root_offset"].get(pose, [0, 0, 0]), rig["moves"].get(pose), folder / "tuftle_skin.png", False)
        h.k.reset()
        scene, camera = h.stage()
        ob = h.stand(*layer[:4])
        ob.data.materials.clear()
        ob.data.materials.append(h.stuff("Paint", picture=layer[4]))
        h.around(scene, camera, (0, -0.2, 0.82), 1.9, [h.SIDES[1], h.SIDES[2]], 480, lambda n: folder / "look" / f"mood_{pose}_{n}.png")


if __name__ == "__main__":
    words = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(words[0])
    out.mkdir(parents=True, exist_ok=True)
    if "look" not in words and "moods" not in words:
        build(out)
    if "moods" in words:
        moods(out)
        sys.exit()
    look(out, ("form", "black") if "form" in words else ("done", "black", "grey", "plain"))
