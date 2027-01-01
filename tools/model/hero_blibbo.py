"""Hero piece Blibbo (common), after docs/konzept-art/blibbo.png.

  blender -b --factory-startup --python tools/model/hero_blibbo.py -- OUT_DIR [form|paint|look|moods]

Places and sizes come from tools/concept/species/blibbo.py, with four wanted changes after the blind check of the black outline: the sac is
wider than the head and hangs in front of the chest, it grows out of the throat in one skin, the eyes sit further apart on a wider head,
the prop tail is a short taper that points back instead of down between the legs, the knees stand up to the line of the back. The legs are closed skins of their own: they turn in the
flank like a ball in its socket and come out of a haunch of the body skin.
The sac hangs on four bones; their shares grow evenly with the distance from the throat, so the moves scale it about the throat like one clean form.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_flock as q_
import kit as k
import meadow_animals_a as m
from hero_flock import at
from species import both, cone, cut, ell, step, su

A, unit, hexa, lay = np.array, h.unit, h.hexa, h.lay
BACK, BELLY, SPOT, SAC = (hexa(c) for c in ("3E7A6E", "C6CFA6", "25493F", "5CCFC4"))
MOSS, DEEP, INK = hexa("6F9480"), hexa("27565A"), hexa("12201E")  # the light top and the cool shade of the drawing
EYE, LOOK, R = at(0.372, 1.415, 0.255), unit(at(0.80, 0.22, 0.55)), 0.130
SAC_R = A((0.56, 0.36, 0.40))  # half width, depth, height
SC = at(0, 0.735, 0.700)
THROAT, REACH, SHARE = at(0, 1.05, 0.34), A((0.56, 0.69, 0.72)), 0.46  # the sac grows from here; how far it goes to the side, front, down
ROOT = at(0, 1.10, 0.42)  # where the folds of the sac come together
HIP, KNEE, ANKLE, TOE = at(0.28, 0.50, -0.34), at(0.60, 1.03, -0.41), at(0.55, 0.19, -0.50), at(0.61, 0.075, -0.06)
TOES = tuple((a, TOE + at(math.sin(a) * L + 0.02, -0.01, math.cos(a) * L)) for a, L in ((-0.38, 0.28), (0.03, 0.35), (0.44, 0.28)))


def core(p):
    """Trunk without the warts; the haunches take the thighs up."""
    d = su(0.16, cone(p, at(0, 0.56, -0.32), at(0, 0.80, -0.06), 0.27, 0.34), cone(p, at(0, 0.80, -0.06), at(0, 1.06, 0.16), 0.34, 0.33))
    d = su(0.14, d, ell(both(p), HIP + at(0.01, 0.03, 0.01), (0.21, 0.24, 0.24)))
    return su(0.13, d, cone(p, at(0, 0.58, -0.48), at(0, 0.49, -0.70), 0.155, 0.090), cone(p, at(0, 0.49, -0.70), at(0, 0.42, -0.86), 0.090, 0.038))


def plain(p):
    """Trunk and head without warts, lips and sockets: clean lines are cut against it."""
    return su(0.16, core(p), ell(p, at(0, 1.245, 0.30), (0.42, 0.34, 0.215), (math.radians(6), 0, 0)))


def warts():
    rng, out = np.random.default_rng(4), []  # spread as in the drawing
    for _ in range(44):
        t = rng.uniform(0, 1)
        q = A((0, 0.56, -0.38)) * (1 - t) + A((0, 1.20, 0.10)) * t
        a = rng.uniform(-1.15, 1.15)
        c = q_.land(core, at(*(q + A((math.sin(a), math.cos(a) * 0.78, -math.cos(a) * 0.62)) * 0.36)))[0]
        out.append((c, rng.uniform(0.02, 0.05)))
    return out


WARTS = warts()
mouth = lambda p: p[:, 2] - (1.165 + 0.055 * np.abs(p[:, 0]) - 0.12 * np.maximum(0.60 + p[:, 1], 0))  # above the line of the mouth > 0


def trunk_field(p):
    q = both(p)
    d = core(p)
    d = su(0.16, d, ell(p, at(0, 1.245, 0.30), (0.42, 0.34, 0.215), (math.radians(6), 0, 0)))
    d = su(0.10, d, ell(p, at(0, 1.195, 0.55), (0.42, 0.20, 0.118)))
    d = su(0.09, d, ell(q, at(0.340, 1.395, 0.215), (0.150, 0.150, 0.145)))
    for c, r in WARTS:
        d = d - r * 0.62 * np.exp(-((p - c) ** 2).sum(axis=1) / (2 * (r * 1.15) ** 2))
    d = cut(0.02, d, np.linalg.norm(q - EYE - LOOK * 0.03, axis=1) - R * 1.095)
    up, front = mouth(p), step(-p[:, 1], 0.24, 0.34)
    d = d + front * (0.011 * step(-up, 0.0, 0.03) * (1 - step(-up, 0.05, 0.16)) - 0.012 * step(up, -0.026, 0.0) * (1 - step(up, 0.03, 0.1)))  # the upper lip hangs over the lower one
    return np.maximum(d, 0.012 - p[:, 2])


def thigh_field(p):
    return su(0.10, cone(p, HIP, HIP + (KNEE - HIP) * 0.45, 0.222, 0.205), cone(p, HIP + (KNEE - HIP) * 0.45, KNEE, 0.200, 0.092))  # full muscle, slim towards the knee


def shank_field(p):
    """Shank and foot; its upper end is the round knee that takes up the thigh."""
    way = ANKLE - KNEE
    d = su(0.06, cone(p, KNEE, KNEE + way * 0.32, 0.098, 0.116), cone(p, KNEE + way * 0.32, ANKLE, 0.116, 0.056), ell(p, KNEE + way * 0.30 + at(0, 0, -0.035), (0.098, 0.105, 0.19)))  # calf
    d = su(0.05, d, cone(p, ANKLE, TOE, 0.066, 0.074), ell(p, ANKLE + at(0, -0.05, -0.050), (0.062, 0.062, 0.060)))  # heel
    d = su(0.06, d, ell(p, TOE + at(0.01, -0.02, 0.04), (0.125, 0.13, 0.050)))  # flat pad
    for _, end in TOES:
        d = su(0.03, d, cone(p, TOE, end, 0.056, 0.036))
        d = su(0.025, d, ell(p, end + at(0, -0.012, 0.0), (0.066, 0.088, 0.040)))
    for (_, a), (_, b) in zip(TOES, TOES[1:]):  # a little web
        mid = (a + b) / 2 * 0.62 + TOE * 0.38
        d = su(0.05, d, ell(p, mid + at(0, -0.026, 0), (0.085, 0.10, 0.022)))
    return cut(0.03, d, p[:, 2])


def sac_shape(p):
    d = ell(p, SC, SAC_R)
    return su(0.24, d, cone(p, at(0, 1.00, 0.36), SC, 0.23, 0.26))


def body_field(p):
    line, strong = fold(p)
    sac = sac_shape(p) + 0.030 * (1 - step(line, 0.0, 0.75)) * step(strong, 0.05, 0.6) * step(-mouth(p), 0.03, 0.14)
    return su(0.022 + 0.070 * step(p[:, 2], 0.72, 0.98) + 0.07 * step(p[:, 2], 0.98, 1.10), trunk_field(p), sac)  # one skin: jaw, sac and chest flow into each other


def on_sac(p, soft=0.008):
    """Coloured skin: 1 on the free sac. Clean borders: one line below the lip, one where the ball meets the chest."""
    return step(plain(p) - sac_shape(p), -soft, soft) * step(-mouth(p) - 0.004, -soft * 0.5, soft * 0.5) * step(-p[:, 1], 0.05, 0.15)


def fold(p):
    """0 on a fold of the sac .. 1 between, and how strong the folds are there."""
    d = p - ROOT
    t, a = np.linalg.norm(d / SAC_R, axis=1) / 1.85, np.arctan2(d[:, 0], -d[:, 1])
    return np.abs((a * 11 / math.tau + 0.5 + 0.10 * np.sin(t * 11 + a * 5)) % 1 - 0.5) * 2, np.clip(0.86 - t, 0, 1)


def frog_skin(p, n):
    """Three calm tones that run into each other, no hard planes."""
    c = np.tile(BACK, (len(p), 1))
    up = n[:, 2] + 0.10 * h.noise(p, 2.6, 11)
    c = lay(c, BACK * 0.45 + MOSS * 0.60, step(up, 0.12, 0.62))
    c = lay(c, MOSS, step(up, 0.60, 1.0) * 0.55)
    return lay(c, DEEP, step(-up, -0.05, 0.70) * 0.85)


# x, y, z, size, side: 0 = on both sides, else only there. On the back never two alike beside each other, they would look like a face or a heart.
SPOTS = [(at(x, y, z), r, side) for x, y, z, r, side in (
    (0.42, 1.25, 0.06, 0.085, 0), (0.42, 1.11, 0.16, 0.050, 0), (0.30, 1.34, 0.45, 0.040, 0), (0.30, 1.08, -0.06, 0.050, 0), (0.33, 0.95, -0.20, 0.050, 0),
    (0.07, 1.49, 0.02, 0.050, -1), (0.13, 1.53, 0.14, 0.032, 1), (0.13, 1.34, -0.12, 0.060, 1), (0.22, 1.29, -0.10, 0.034, -1), (0.22, 1.16, -0.24, 0.078, -1), (0.21, 1.12, -0.28, 0.044, 1),
    (0.02, 1.13, -0.28, 0.030, 1), (0.17, 0.93, -0.40, 0.080, 1), (0.12, 0.98, -0.37, 0.034, -1), (0.15, 0.78, -0.52, 0.064, -1), (0.02, 0.80, -0.51, 0.036, 1), (0.16, 0.70, -0.54, 0.046, 1))]


LANDED = []


def spotted(p):
    """Distance to the next blot; rims a little uneven, never the same left and right."""
    wob = 1 + 0.22 * h.noise(p, 9, 5)
    out = np.full(len(p), 9.0)
    if not LANDED:
        LANDED.extend(q_.land(trunk_field, c)[0] for c, *_ in SPOTS)
    for i, (c, r) in enumerate(zip(LANDED, [(r, side) for _, r, side in SPOTS])):
        r, only = r
        for side in ((1, -1) if only == 0 else (only,)):
            big = r * (1 + 0.28 * math.sin(i * 2.1 + side * 1.3))
            e = A((c[0] * side, c[1] + 0.03 * side * math.sin(i * 1.7), c[2] + 0.025 * side * math.cos(i)))
            out = np.minimum(out, np.linalg.norm(p - e, axis=1) * wob - big)
    return out


def body_tex(p, n, a):
    c = frog_skin(p, n)
    for w, r in WARTS:  # every wart a light cap
        d = np.linalg.norm(p - w, axis=1)
        c = lay(c, MOSS * 1.12, (1 - step(d, r * 0.55, r * 0.85)) * 0.7)
        c = lay(c, DEEP, h.line(d - r * 1.05, r * 0.16) * step(-n[:, 2] + 0.6, 0, 0.5) * 0.45)
    back = (p - at(0, 0.55, -0.52)) @ unit(at(0, -0.35, -1))  # along the tail: two bands and a dark tip, so that it reads as a tail from behind too
    bands = np.min([np.abs(back - 0.13) - 0.018, np.abs(back - 0.21) - 0.016, 0.275 - back], axis=0)
    c = lay(c, SPOT, (1 - step(bands, -0.006, 0.006)) * step(back, 0.08, 0.10) * step(p[:, 1], 0.5, 0.55))
    blot = spotted(p)
    c = lay(c, SPOT, 1 - step(blot, -0.006, 0.004))
    c = lay(c, SPOT * 1.35, (1 - step(blot, -0.030, -0.024)) * step(n[:, 2], 0.1, 0.5) * 0.6)
    y, z, line = p[:, 2], -p[:, 1], mouth(p)
    w = h.noise(p, 3.5, 6)
    low = (y - 0.95) * 0.62 - (z - 0.28) * 0.95
    belly = step(-low, 0.10, 0.125) * step(-line, -0.002, 0.004)
    pale = lay(np.tile(BELLY, (len(p), 1)), BELLY * (0.72, 0.80, 0.80), step(0.95 - y, 0.0, 0.25))
    pale = lay(pale, BELLY * 1.12, step(-line, 0.0, 0.01) * (1 - step(-line, 0.030, 0.036)) * 0.7)
    c = lay(c, pale, belly * 0.0 + step(-low, 0.05, 0.40) * step(-line, 0.0, 0.03) * step(-n[:, 2], -0.4, 0.5) * 0.22)  # a paler underside, no edge
    c = lay(c, MOSS * 1.1, step(line, 0.010, 0.014) * (1 - step(line, 0.030, 0.038)) * step(z, 0.30, 0.36) * 0.55)  # light on the rim of the lip
    c = lay(c, INK * 1.5, (1 - step(np.abs(line), 0.005, 0.011)) * step(z, 0.25, 0.27) * 0.8)  # below the crisp line of its own
    skin = sac_tex(p, n, a)
    hang = plain(p) - sac_shape(p)
    skin = lay(skin, hexa("2F7C84"), (1 - step(hang, 0.0, 0.16)) * step(1.00 - y, 0.0, 0.2) * 0.7)  # deeper colour where it grows out of the throat
    c = lay(c, skin, on_sac(p))
    far = np.linalg.norm(both(p) - EYE, axis=1)
    return lay(c, DEEP * 0.72, (1 - step(far, R * 1.14, R * 1.20)) * 0.95)  # shade in the socket; not black, or it looks like a slit when the lids are closed


def leg_tex(p, n, a):
    c = frog_skin(p, n)
    x, y, z = p[:, 0], p[:, 2], -p[:, 1]
    w = h.noise(p, 3.0, 8)
    bar = np.abs(((y + z * 0.45) * 4.3 + 0.30 + 0.16 * w) % 1 - 0.15)
    bars = (1 - step(bar, 0.135, 0.155)) * step(n[:, 0] + n[:, 2] * 0.6, -0.15, 0.0) * step(y, 0.22, 0.235) * (1 - step(y, 0.915, 0.925))
    c = lay(c, SPOT, bars)
    c = lay(c, SPOT * 1.35, (1 - step(bar, 0.05, 0.07)) * bars * step(n[:, 2], 0.25, 0.5) * 0.5)
    inner = step(-n[:, 0], 0.35, 0.80) * step(y, 0.24, 0.27) * step(0.9 - y, 0, 0.2)
    c = lay(c, BELLY * (0.80, 0.86, 0.84), inner)
    foot = step(0.225 + 0.018 * w - y, 0.0, 0.05)
    dark = lay(np.tile(SPOT, (len(p), 1)), SPOT + MOSS * 0.16, step(n[:, 2] + 0.06 * w, 0.35, 0.80))
    for _, end in TOES:
        pad = np.linalg.norm((p - end - at(0, 0.03, 0.01)) * (1, 0.9, 1), axis=1)
        dark = lay(dark, SPOT * 0.9 + MOSS * 0.42, 1 - step(pad, 0.030, 0.056))  # light pads
    return lay(c, dark, foot)


def sac_tex(p, n, a):
    line, strong = fold(p)
    c = np.tile(SAC, (len(p), 1))
    up = n[:, 2] + 0.05 * h.noise(p, 2.2, 21)
    c = lay(c, hexa("8DE5D3"), step(up, 0.05, 0.62) * 0.9)
    c = lay(c, hexa("B4F0DE"), step(up + 0.25 * -n[:, 1], 0.55, 0.98) * 0.85)
    c = lay(c, hexa("49AFB0"), step(-up, 0.05, 0.60) * 0.9)
    c = lay(c, hexa("3F8E9C"), step(-up, 0.50, 1.0) * 0.9)
    d = p - SC  # thin vessels in the stretched skin: a second, quiet pattern
    around, high = np.arctan2(d[:, 0], -d[:, 1]), d[:, 2] / SAC_R[2]
    vein = np.abs(np.sin(around * 5.5 + 0.9 * np.sin(high * 3.1 + around) + 0.5 * h.noise(p, 4, 23)))
    c = lay(c, hexa("3FA9A8"), (1 - step(vein, 0.05, 0.11)) * step(high, -0.85, -0.5) * (1 - step(high, 0.1, 0.45)) * 0.45)
    width = 0.34 * np.clip(strong, 0, 1)
    return lay(c, SPOT * 1.1, (1 - step(line, width * 0.8, width)) * step(strong, 0.16, 0.22))


def body_detail(p):
    eye = 1 - step(np.linalg.norm(both(p) - EYE, axis=1), 0.14, 0.24)
    lips = step(0.06 - np.abs(mouth(p) + 0.01), 0, 0.03) * step(-p[:, 1], 0.2, 0.3)
    face = step(-p[:, 1], 0.1, 0.3) * 0.35
    lump = np.max([(1 - step(np.linalg.norm(p - c, axis=1), r * 1.2, r * 2.2)) * 0.5 for c, r in WARTS if r > 0.034], axis=0)
    return np.max([eye * 0.95, lips * 0.92, face, lump, step(p[:, 1], 0.25, 0.45) * 0.55, on_sac(p, 0.05) * 0.45, np.full(len(p), 0.1)], axis=0)


def leg_detail(p):
    return np.max([step(p[:, 2], 0.90, 1.0) * 0.8, step(0.2 - p[:, 2], 0, 0.06) * 0.85, step(0.45 - p[:, 2], 0, 0.15) * 0.6, np.full(len(p), 0.15)], axis=0)


BONES = [
    ("body", None, at(0, 0.56, -0.30), "root: hips and trunk; tips forward in a jump"),
    ("head", "body", at(0, 1.06, -0.02), "looks around"),
    ("hump_l", "head", at(0.355, 1.33, -0.08), "eye on its hump: looks on its own, sinks into the head with the blink"),
    ("hump_r", "head", at(-0.355, 1.33, -0.08), "eye on its hump"),
    ("lid_l", "hump_l", EYE, "blinks"), ("lid_r", "hump_r", EYE * (-1, 1, 1), "blinks"),
    ("sac", "head", at(0, 1.08, 0.34), "throat sac, root"),
    ("sac_front", "sac", SC + at(0, 0, SAC_R[1]), "blows the sac up: move it forward"), ("sac_l", "sac", SC + at(SAC_R[0], 0, 0), "move it to the side"), ("sac_r", "sac", SC - at(SAC_R[0], 0, 0), "move it to the side"),
    ("sac_low", "sac", SC - at(0, SAC_R[2], 0), "move it down"),
    ("tail", "body", at(0, 0.55, -0.52), "short prop, balances the jump"),
    *[b for end, j in (("l", 1), ("r", -1)) for b in (
        (f"thigh_{end}", "body", HIP * (j, 1, 1), "hip"), (f"shank_{end}", f"thigh_{end}", KNEE * (j, 1, 1), "knee"),
        (f"foot_{end}", f"shank_{end}", ANKLE * (j, 1, 1), "ankle"), (f"toes_{end}", f"foot_{end}", TOE * (j, 1, 1), "toes, roll off last"))],
]


def body_weights(rig):
    def share(v):
        head = step((v - at(0, 1.06, -0.02)) @ unit(at(0, 0.62, 0.78)), -0.10, 0.13)
        hump = 1 - step(np.linalg.norm(both(v) - at(0.352, 1.41, 0.23), axis=1), 0.15, 0.25)
        tail = step((v - at(0, 0.55, -0.56)) @ unit(at(0, -0.35, -1)), -0.08, 0.12)
        w = np.zeros((len(v), len(rig.names)))
        for name, value in (("body", (1 - head) * (1 - tail)), ("tail", (1 - head) * tail), ("head", head * (1 - hump)), ("hump_l", head * hump * (v[:, 0] > 0)), ("hump_r", head * hump * (v[:, 0] <= 0))):
            w[:, rig.names.index(name)] = value
        d = (v - THROAT) / A((REACH[0], REACH[1], REACH[2]))
        hung = np.zeros_like(w)
        for name, value in (("sac_front", -d[:, 1]), ("sac_l", d[:, 0]), ("sac_r", -d[:, 0]), ("sac_low", -d[:, 2])):
            hung[:, rig.names.index(name)] = np.clip(value, 0, 1.1) * SHARE
        hung /= np.maximum(hung.sum(axis=1, keepdims=True), 1)
        hung[:, rig.names.index("sac")] = 1 - hung.sum(axis=1)
        free = (step(plain(v) - sac_shape(v), -0.05, 0.13) * step(-mouth(v), 0.02, 0.24) * step(-v[:, 1], 0.05, 0.20))[:, None]
        return w * (1 - free) + hung * free
    return share


def leg_weights(rig):
    def share(v):
        foot = np.minimum(cone(v, ANKLE, TOE, 0.066, 0.074), cone(v, TOE, TOES[1][1], 0.1, 0.1))
        return q_.chained(rig, len(v), ("shank_l", "foot_l", "toes_l"), (q_.nearer(cone(v, KNEE, ANKLE, 0.110, 0.060), foot, 0.05), step(-(v - TOE)[:, 1], -0.02, 0.10)))
    return share


LID = (38, 232, -0.24)


def extras(rig):
    lid, edge = (BACK * 0.72 + MOSS * 0.28) * 0.96, SPOT * 0.7
    one = q_.bead(rig, "hump_l", EYE, R, LOOK, (0.055, 0.060, 0.070), (0.13, 0.30, 0.30))
    upper = m.visor(rig, "lid_l", EYE, R, LOOK, LID[0], LID[1], lid, edge, across=12, rows=6, tilt=LID[2], bulge=1.075, reach=90)
    lower = m.visor(rig, "hump_l", EYE, R, LOOK, -33, -160, lid, edge, rows=5, across=12, bulge=1.05, tilt=LID[2], reach=90)

    def tex(q, n, a):
        return lay(np.tile(lid, (len(q), 1)), edge, step(a[:, 0], 0.20, 0.40))  # one colour, as the skin around it; only the rim has a fine line
    for p in (upper, lower):
        q_.snug(p, EYE, LOOK, LID[2], r=R)
        p["lit"] = False  # the part that lies in the head when the eye is open must not get its shadow
        p["a"], p["tex"] = (np.abs(p["c"] - edge).sum(axis=1) < 1e-6).astype(float)[:, None], tex
    one += [upper, lower, q_.mark(rig, body_field, {"head": 1}, at(0.070, 1.262, 0.78), 0.019, 0.015, hexa("101413"), across=(1, 0.3, 0.35), lift=0.005)]
    line = []
    for a in np.linspace(-1.42, 1.42, 35):  # from outside towards the middle of the head until the skin is met, always at the height of the mouth
        r = np.linspace(0.95, 0.2, 400)
        p = np.stack([math.sin(a) * r, -0.18 - math.cos(a) * r, np.zeros(400)], axis=1)
        p[:, 2] = 0.009 - mouth(p)  # on the rim of the upper lip
        line.append(p[np.argmax(trunk_field(p) < 0)])
    smile = q_.seam(rig, body_field, None, line, 0.011, INK, body_weights(rig), 0.005)
    return [smile] + one + [q_.mirror(p, rig) for p in one]


def build(folder, form=False):
    k.reset()
    rig = m.Rig(BONES)
    box = ((-1.0, -1.3, -0.1), (1.0, 1.2, 1.8))
    body = q_.skin(rig, body_field, 4250, body_tex, box, body_detail, 0.030, body_weights(rig), edges=[(mouth, 0.014, lambda p: p[:, 1] < -0.27)])
    room = ((0.05, -0.7, -0.1), (0.95, 0.9, 1.3))
    thigh = q_.skin(rig, thigh_field, 580, leg_tex, room, lambda p: step(0.30 - np.linalg.norm(p - KNEE, axis=1), 0, 0.15) * 0.3, 0.028, lambda v: rig.only(len(v), thigh_l=1), even=False)
    shank = q_.skin(rig, shank_field, 1040, leg_tex, room, leg_detail, 0.026, leg_weights(rig), even=False)
    all_ = h.whole([body, thigh, shank, q_.mirror(thigh, rig), q_.mirror(shank, rig), *extras(rig)])
    uv, colors = q_.bake(all_, 256 if form else 1024, folder / "blibbo_skin.png", 0.45, 0.8, {1: (1.5, 0, 0), 2: (2.5, 0, 0), 3: (-1.5, 0, 0), 4: (-2.5, 0, 0)})
    grow = 1.70 / np.ptp(all_["v"][:, 2])  # the sheet scales the finished drawing to its height
    all_["v"], rig.joint = all_["v"] * grow, rig.joint * grow
    extent = all_["v"].max(axis=0) - all_["v"].min(axis=0)
    info = {"species": "blibbo", "height": round(float(extent[2]), 2), "triangles": len(all_["f"]), "size": [round(float(extent[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    data = h.export(folder, "blibbo_skin", all_, uv, colors, rig, info)
    tilt = lambda side, deg: m.blink(EYE * (side, 1, 1), LOOK * (side, 1, 1), deg, tilt=LID[2] * side)
    def blow(front, wide, low):
        """Size of the sac as factors of the full one."""
        side, fore, down = (A((1 - wide, 1 - front, 1 - low)) * REACH / SHARE * grow).round(3).tolist()
        return {"sac_front": [0, 0, fore], "sac_l": [side, 0, 0], "sac_r": [-side, 0, 0], "sac_low": [0, down, 0]}
    poses = {
        "rest": {},
        "curious": {"body": [17, 0, 0], "head": [2, 9, 14], "hump_l": [7, 6, 0], "hump_r": [-3, -8, 0], "tail": [-7, 0, 0], "lid_l": tilt(1, -14), "lid_r": tilt(-1, -6)},
        "shy": {"body": [-13, 14, 0], "head": [6, 24, -7], "hump_l": [-10, 0, 0], "hump_r": [-10, 0, 0], "tail": [-10, 0, 0], "lid_l": tilt(1, 10), "lid_r": tilt(-1, 10)},
        "step": {"body": [-24, 0, 0], "head": [20, 0, 0], "sac": [10, 0, 0], "thigh_l": [-136, 0, 0], "thigh_r": [-124, 0, 0], "shank_l": [112, 0, 0], "shank_r": [100, 0, 0], "foot_l": [-66, 0, 0], "foot_r": [-58, 0, 0],
                 "toes_l": [-20, 0, 0], "toes_r": [-14, 0, 0], "tail": [-10, 0, 0]}}
    moves = {"rest": {}, "curious": blow(1.20, 1.14, 1.10), "shy": {**blow(0.68, 0.70, 0.60), "head": [0, -0.05, 0.10]}, "step": blow(0.95, 0.95, 0.95)}
    offsets = {"rest": [0, 0, 0], "curious": [0, 0.17, -0.14], "shy": [0, -0.20, 0.10], "step": [0, 0.5, 0]}
    legs = [("thigh_l", "shank_l", "foot_l"), ("thigh_r", "shank_r", "foot_r")]
    poses["drawing"], moves["drawing"], offsets["drawing"] = {}, blow(1.08, 1.05, 1.06), [0, 0, 0]
    poses["drawing"] = q_.plant(data, {}, [0, 0, 0], {}, [("thigh_l", "shank_l", "foot_l", (0, 0, -0.1 * grow))])
    for pose in ("curious", "shy"):
        poses[pose] = q_.plant(data, poses[pose], offsets[pose], moves[pose], legs if pose == "shy" else [(*legs[0], (0, 0.20, -0.16), (16, 0, 0)), legs[1]])
    offsets["step"][1] = round(0.45 + 0.5 - q_.lowest(data, poses["step"], offsets["step"], moves["step"]), 3)
    blink = {"lid_l": tilt(1, 76), "lid_r": tilt(-1, 76), "hump_l": [-13, 0, 0], "hump_r": [-13, 0, 0]}
    rig_out = q_.rig_file(folder, "blibbo", data, rig, info, poses, offsets, moves, blink, ["blibbo_skin"])
    print("BUILT", info, "bones", len(rig.names), {p: round(float(q_.lowest(data, poses[p], offsets[p], moves[p])), 3) for p in rig_out['poses']})


if __name__ == "__main__":
    q_.main("blibbo", build, (0, -0.1, 0.84), 1.45, ((0.02, -0.5, 1.22), 0.62, 35, 10))
