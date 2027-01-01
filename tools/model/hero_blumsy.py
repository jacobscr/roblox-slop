"""Hero piece Blumsy (uncommon), after docs/konzept-art/blumsy.png.

  blender -b --factory-startup --python tools/model/hero_blumsy.py -- OUT_DIR [form|paint|look|moods]

Places and sizes come from tools/concept/species/blumsy.py. Wanted departures from the drawing, after two blind checks of the black outline:
  1. frill: seven broad petals with a soft ragged tip and clear notches instead of pointed stars, the lower ones smaller, a wider gap at the bottom for the trunk;
  2. the frill is a shallow bowl that opens to the front, its rims bent outwards, so the side view shows a blossom and not a line;
  3. the trunk swings about 30 degrees to its right side and curls its tip outwards, a little shorter than drawn;
  4. longer eye stalks, both eyes stand free above the frill;
  5. the rear leg stands 15 degrees to its left, the front legs a little wider: three separate legs from the front;
  6. legs taper and have soft thickenings where the drawing has balls;
  7. the end of the trunk is an open mouth with a soft lip (the drawing leaves the end open).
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
BODY, FAN, VEIN, TIP = (hexa(c) for c in ("8A9468", "E0AE3C", "8C5A22", "8E3F73"))
LIGHT, SHADE, DEEP, INK = hexa("A9B183"), hexa("66745A"), hexa("4C5C52"), hexa("171310")
SUN, HONEY = hexa("F0C862"), hexa("C98A2C")
NECK = at(0, 1.47, 0.26)
N = lambda x, y, z: NECK + at(x, y, z)
R = 0.090


def frame(way):
    fwd = unit(A(way, float))
    right = unit(np.cross((0, 1, 0), fwd))
    return right, np.cross(fwd, right), fwd


RIGHT, UP, FORE = frame((0.0, 0.16, 1.0))  # the frill looks a little up (axes of the drawing)
TURNS = [math.radians(a) for a in (-136, -95, -47, 1, 48, 97, 138)]
LONG = (0.43, 0.53, 0.58, 0.60, 0.57, 0.54, 0.41)
WIDE = (0.160, 0.190, 0.205, 0.205, 0.205, 0.190, 0.155)


def half_width(v):
    """Petal: narrow at the throat, widest beyond the middle, round end. 1 = widest."""
    v = np.clip(v, 0, 1)
    return np.where(v < 0.6, 0.50 + 0.50 * np.sin(v / 0.6 * np.pi / 2), 1 - 0.10 * ((v - 0.6) / 0.4) ** 2)



OUT = [RIGHT * math.sin(t) + UP * math.cos(t) for t in TURNS]
ACROSS = [RIGHT * math.cos(t) - UP * math.sin(t) for t in TURNS]
turned = lambda v: at(*v)

# The trunk, seven places from the face to the tip
TRUNK = [N(0, 0.0, 0.11), N(-0.02, -0.10, 0.34), N(-0.12, -0.33, 0.45), N(-0.24, -0.54, 0.45), N(-0.335, -0.69, 0.48), N(-0.405, -0.70, 0.56), N(-0.41, -0.60, 0.60)]
THICK = (0.118, 0.106, 0.082, 0.069, 0.061, 0.060, 0.066)
RINGS = 21
LINE = q_.spline([[*p, r] for p, r in zip(TRUNK, THICK)], RINGS * 2 + 1)


FROM = 3  # the head carries the trunk up to this groove
T0 = FROM / (RINGS * 2)


def along(v):
    """Place on the trunk, 0 .. 1, by the nearest point of its line."""
    return np.argmin(np.linalg.norm(v[:, None] - LINE[None, :, :3], axis=2), axis=1) / (RINGS * 2)


def eye_places(s):
    p = N(s * 0.080, 0.09, 0.11)
    e = N(s * 0.290, 0.72 if s > 0 else 0.655, 0.33)
    return p, e, unit(at(s * 0.35, 0.05, 1))


LEG = []
for deg, r in ((66, 0.62), (-70, 0.64), (165, 0.70)):
    t = math.radians(deg)
    o = A((math.sin(t), 0, math.cos(t)))
    hip, knee, ankle, foot = A((0, 1.20, -0.12)) + o * 0.15, A((0, 1.30, -0.10)) + o * 0.57, A((0, 0.52, -0.08)) + o * 0.66, A((0, 0.05, -0.06)) + o * (r + 0.15)
    d = unit((foot - ankle) * (1, 0, 1))
    toes = [foot + A((d[0] * math.cos(a) + d[2] * math.sin(a), d[1], d[2] * math.cos(a) - d[0] * math.sin(a))) * (0.175 if a == 0 else 0.150) + (0, -0.014, 0) for a in (-0.90, 0, 0.90)]
    LEG.append([at(*q) for q in (hip, knee, ankle, foot, *toes)])


def body_field(p):
    d = su(0.10, ell(p, at(0, 1.28, -0.12), (0.25, 0.33, 0.235), (math.radians(-18), 0, 0)), cone(p, at(0, 1.34, 0.05), NECK, 0.19, 0.15), ell(p, N(0, 0.02, 0.10), (0.165, 0.17, 0.155)))
    d = su(0.10, d, cone(p, at(0, 1.20, -0.38), at(0, 1.24, -0.56), 0.10, 0.035))
    d = su(0.05, d, cone(p, N(0, 0.0, 0.10), LINE[3][:3], 0.14, LINE[3][3] * 0.935))
    ahead = unit(LINE[FROM + 1][:3] - LINE[FROM - 1][:3])
    off = p - LINE[FROM][:3]
    d = np.where(np.linalg.norm(off, axis=1) < 0.25, np.maximum(d, off @ ahead - 0.004), d)  # ends in the groove
    q = both(p)
    for s in (1, -1):  # brow: the stalks grow out of the head
        a, e, _ = eye_places(s)
        d = su(0.05, d, cone(p, a, a + (e - a) * 0.10, 0.060, 0.050))
    return d


def foot_field(i):
    """Only the foot; above it the leg is a tube."""
    hip, knee, ankle, foot, *toes = LEG[i]
    way = unit(foot - ankle)

    def field(p):
        d = su(0.03, cone(p, foot - way * 0.080, foot, 0.039, 0.046), ell(p, foot + at(0, -0.012, 0), (0.058, 0.058, 0.040)))
        for end in toes:
            d = su(0.010, d, cone(p, foot + at(0, -0.014, 0), end, 0.034, 0.026), ell(p, end, (0.037, 0.037, 0.034)))
        return cut(0.010, d, p[:, 2])
    return field


def leg_tube(rig, i, end):
    """Thigh and shin in one skin: tapered, with soft thickenings at the joints."""
    hip, knee, ankle, foot, *_ = LEG[i]
    a, b, c = unit(knee - hip), unit(ankle - knee), unit(foot - ankle)
    top = knee + unit(a - b) * 0.004
    path = [(hip - a * 0.02, 0.118), (hip + a * 0.12, 0.100), (hip + a * 0.24, 0.078)]
    path += [((knee - a * 0.11) * (1 - s) ** 2 + top * 2 * s * (1 - s) + (knee + b * 0.11) * s ** 2, 0.068 + 0.008 * math.sin(math.pi * s)) for s in np.linspace(0, 1, 6)]
    far = np.linalg.norm(ankle - knee)
    path += [(knee + b * far * 0.38, 0.060), (knee + b * far * 0.66, 0.050), (ankle - b * 0.085, 0.047), (ankle - b * 0.035, 0.054), (ankle + c * 0.015, 0.056), (ankle + c * 0.065, 0.048), (ankle + c * 0.15, 0.040), (ankle + c * 0.28, 0.036), (foot - c * 0.085, 0.037), (foot - c * 0.035, 0.041), (foot - c * 0.005, 0.030)]
    places, r = A([q for q, _ in path]), [s for _, s in path]
    return q_.tube(rig, places, r, 9, lambda v, t: leg_weights(rig, i, end)(v), leg_tex(i), across=np.cross(a, b) + 1e-6, caps=(False, False))


def hide(p, n, seed=11):
    """Warm green hide: light from above, cool shade below, clear rims."""
    c = np.tile(BODY, (len(p), 1))
    up = n[:, 2] + 0.09 * h.noise(p, 3.0, seed)
    c = lay(c, LIGHT, step(up, 0.42, 0.56) * 0.9)
    c = lay(c, SHADE, step(-up, 0.05, 0.18) * 0.9)
    return lay(c, DEEP, step(-up, 0.50, 0.66) * 0.75)


SPOTS = [(at(x, y, z), r) for x, y, z, r in ((0.13, 1.45, -0.10, 0.030), (-0.10, 1.47, -0.16, 0.046), (0.06, 1.46, -0.26, 0.026), (0.21, 1.33, -0.22, 0.044), (-0.23, 1.32, -0.06, 0.028), (-0.18, 1.34, -0.30, 0.036), (0.24, 1.22, -0.06, 0.024), (-0.02, 1.38, -0.40, 0.032), (-0.25, 1.20, -0.22, 0.022), (0.12, 1.22, -0.44, 0.024))]


def body_tex(p, n, a):
    c = hide(p, n)
    w = h.noise(p, 9, 5)
    for q, r in SPOTS:
        d = np.linalg.norm(p - q_.land(body_field, q)[0], axis=1) * (1 + 0.2 * w)
        c = lay(c, VEIN * 0.9 + BODY * 0.15, 1 - step(d, r - 0.004, r + 0.004))
    for i in (1, 3):  # first rings of the trunk
        ahead = unit(LINE[i + 1][:3] - LINE[i - 1][:3])
        d = p - LINE[i][:3]
        c = lay(c, VEIN, (1 - step(np.abs(d @ ahead), 0.0075, 0.0095)) * (1 - step(np.linalg.norm(d, axis=1), 0.15, 0.16)))
    t = np.linalg.norm((p - NECK) - np.outer((p - NECK) @ turned(FORE), turned(FORE)), axis=1)
    collar = np.abs((p - NECK) @ turned(FORE) - 0.03)
    return lay(c, TIP * 0.75, (1 - step(collar, 0.045, 0.060)) * step(t, 0.10, 0.12) * 0.85)  # where the frill grows out


def trunk_tex(p, n, a):
    w = h.noise(p, 3.0, 11)
    c = np.tile(BODY * 1.04, (len(p), 1))  # warm down to the tip, the painted shade is enough
    c = lay(c, LIGHT, step(n[:, 2] + 0.09 * w, 0.36, 0.50) * 0.85)
    c = lay(c, SHADE * 1.08, step(-n[:, 2] + 0.09 * w, 0.30, 0.45) * 0.6)
    t = T0 + (1 - T0) * a[:, 0]
    wave = np.cos(t * 2 * np.pi * RINGS)  # 1 on a ridge, -1 in a groove
    tip = step(t, 0.795, 0.800)
    c = lay(c, LIGHT * 1.05, step(wave, 0.55, 0.85) * step(n[:, 2] + 0.35, 0.0, 0.5) * 0.45)
    c = lay(c, VEIN, step(-wave, 0.62, 0.74) * (1 - tip))
    up = n[:, 2] + 0.08 * h.noise(p, 4, 3)
    nose = np.tile(TIP, (len(p), 1))
    nose = lay(nose, hexa("A2528A"), step(up, 0.25, 0.40) * 0.9)
    nose = lay(nose, hexa("672C57"), step(-up, 0.25, 0.40) * 0.85)
    nose = lay(nose, hexa("5A2349"), step(-wave, 0.45, 0.7) * 0.7)
    return lay(c, nose, tip)


def leg_tex(i):
    hip, knee, ankle, foot, *toes = LEG[i]

    def tex(p, n, a):
        c = hide(p, n, 20 + i)
        w = h.noise(p, 3.5, 30 + i)
        side = n[:, 0] * 0.5 + n[:, 2] + 0.15 * w  # a long calm shade down the tube
        c = lay(c, LIGHT, step(side, 0.28, 0.36) * 0.7)
        c = lay(c, SHADE, step(-side, 0.28, 0.36) * 0.7)
        for joint, full in ((knee, False), (ankle, True)):
            d = np.linalg.norm(p - joint, axis=1)
            if full:
                ball = np.tile(VEIN, (len(p), 1))
                ball = lay(ball, hexa("AD7733"), step(n[:, 2] + 0.1 * w, 0.28, 0.40) * 0.9)
                ball = lay(ball, hexa("5E3C1C"), step(-n[:, 2] + 0.1 * w, 0.35, 0.5) * 0.8)
                c = lay(c, ball, 1 - step(d, 0.060, 0.066))
            c = lay(c, VEIN, h.line(d - (0.105 if full else 0.150), 0.0125, 0.25))
            c = lay(c, VEIN, h.line(d - (0.142 if full else 0.190), 0.0085, 0.3))
        low = step(0.10 - p[:, 2], 0.0, 0.05)
        c = lay(c, SHADE * 1.05, low * 0.45)
        for q in toes:  # every toe a light back
            c = lay(c, LIGHT, (1 - step(np.linalg.norm((p - q - at(0, 0.03, 0)) * (1, 1, 0.8), axis=1), 0.024, 0.030)) * 0.85)
        c = lay(c, DEEP * 0.55, np.maximum(step(0.016 - p[:, 2], 0, 0.006), step(-n[:, 2], 0.5, 0.7) * low) * 0.9)  # dark sole
        return c
    return tex


def lobe(rig, i):
    """One petal of skin: two sheets that meet in a thin rim. a = (across -1..1, along 0..1, number, side)."""
    o, q, long = OUT[i], ACROSS[i], LONG[i]
    xs = A([-1, -0.88, -0.66, -0.42, -0.20, 0, 0.20, 0.42, 0.66, 0.88, 1]) if i != 5 else A([-1, -0.84, -0.5, -0.1, 0.16, 0.27, 0.35, 0.43, 0.58, 0.86, 1])
    vs = A([0, 0.16, 0.36, 0.56, 0.74, 0.90, 1.0])

    def point(x, v):
        wide = WIDE[i] * half_width(v) * (1 + 0.03 * np.sin(v * 15 + i))
        reach = long * (v - 0.44 * (1 - np.sqrt(np.maximum(1 - (0.97 * x) ** 2, 0))) * step(v, 0.25, 1.15) / step(1.0, 0.25, 1.15)) * (1 + 0.012 * np.cos(x * 9 + i * 2) * step(v, 0.7, 1))
        reach = reach + long * 0.085 * np.exp(-((x - 0.10 * math.sin(i * 2.1)) / 0.24) ** 2) * step(v, 0.72, 1)  # soft tip
        ragged = np.sin(x * 13 + i * 1.7) * 0.022 + np.sin(x * 29 + i * 4.1) * 0.018
        reach = reach + long * ragged * step(v, 0.80, 1)
        if i == 5:  # the torn one
            reach = reach * (1 - 0.20 * np.exp(-((x - 0.35) / 0.11) ** 2) * step(v, 0.5, 1))
        bowl = 0.225 * np.sin(np.clip(v, 0, 1) * 1.95) * long / 0.6
        lift = 0.01 + bowl + 0.060 * x + 0.022 * (x * x) * np.sin(np.pi * v) + 0.005 * np.cos(x * 9) * np.sin(np.pi * np.clip(v, 0, 1))
        g = A((0, 1.47, 0.26)) + o * (0.10 + reach)[..., None] + q * (x * wide)[..., None] + FORE * lift[..., None]
        return np.stack([g[..., 0], -g[..., 2], g[..., 1]], axis=-1)
    X, V = np.meshgrid(xs, vs)
    mid = point(X, V)
    n = np.cross(point(X + 1e-3, V) - point(X - 1e-3, V), point(X, V + 1e-3) - point(X, V - 1e-3))
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if n[3, 4] @ turned(FORE) < 0:
        n = -n
    thick = 0.014 * (1 - np.abs(X) ** 6) * (1 - V ** 8) * (1.5 - V)
    v, f, normal, a = [], [], [], []
    cols = len(xs)
    for side in (1, -1):
        first = len(v) * 1
        v += list((mid + n * (thick * side)[..., None]).reshape(-1, 3))
        normal += list((n * side).reshape(-1, 3))
        a += [(x, t, i, side) for x, t in zip(X.ravel(), V.ravel())]
        for r in range(len(vs) - 1):
            for c in range(cols - 1):
                quad = [first + r * cols + c, first + r * cols + c + 1, first + (r + 1) * cols + c + 1, first + (r + 1) * cols + c]
                p0, p1, p2 = (v[quad[j]] for j in (0, 1, 2))
                f.append(quad if np.cross(p1 - p0, p2 - p0) @ normal[quad[0]] > 0 else quad[::-1])
    a = A(a, float)
    share = step(0.10 + a[:, 1] * long, 0.12, 0.20)
    p = m.part(v, f, FAN, q_.chained(rig, len(v), ("head", f"fan_{i + 1}"), (share,)), normal)
    p["a"], p["tex"] = a, fan_tex
    return p


def fan_tex(p, n, a):
    x, v, i, side = a.T
    w = h.noise(p, 5, 7)
    wide = A(WIDE)[np.clip(np.round(i).astype(int), 0, 6)] * half_width(v)
    ax = np.abs(x)
    c = np.tile(FAN, (len(p), 1))
    c = lay(c, HONEY, (1 - step(v + 0.05 * w, 0.30, 0.44)) * 0.85)  # darker towards the throat
    c = lay(c, SUN, step(v - 0.22 * ax + 0.05 * w, 0.50, 0.58) * (1 - step(ax, 0.80, 0.9)) * 0.85)
    c = lay(c, HONEY, step(ax + 0.05 * w, 0.74, 0.80) * 0.6)
    vein = 1 - step(ax * wide - 0.011 * (1.25 - v), 0.0, 0.0035)
    for share, start, stop, half in ((0.34, 0.10, 0.97, 0.0080), (0.72, 0.10, 0.92, 0.0070)):  # side veins spread from the throat to the rim
        line = share * (0.66 + 0.50 * v) + 0.025 * np.sin(v * 9 + i * 2 + np.sign(x))
        d = np.abs(ax - line) * wide
        vein = np.maximum(vein, (1 - step(d - half * (1.25 - v), 0.0, 0.0035)) * step(v, start, start + 0.01) * (1 - step(v, stop - 0.01, stop)))
    for start, slope in ((0.46, 0.62), (0.70, 0.75)):  # short forks
        t = np.clip(v - start, 0, 1)
        d = np.abs(ax - slope * t ** 0.8) * wide
        vein = np.maximum(vein, (1 - step(d - 0.0055 * (1.2 - v), 0.0, 0.003)) * step(v, start, start + 0.01) * (1 - step(t, 0.17, 0.18)))
    c = lay(c, VEIN * 1.05, vein * 0.95)
    rim = np.maximum(step(v + 0.02 * w + 0.03 * ax, 0.955, 0.968), step(ax + 0.015 * w, 0.945, 0.96))
    c = lay(c, VEIN * 0.85, rim)
    c = lay(c, TIP, 1 - step(v + 0.05 * x * x, 0.185, 0.197))
    back = lay(c * (0.80, 0.78, 0.80), HONEY * 0.8, np.full(len(p), 0.25))
    return np.where((side < 0)[:, None], back, c)


BONES = [("body", None, at(0, 1.22, -0.14), "root: small trunk high up"), ("head", "body", at(0, 1.42, 0.14), "turns frill, eyes and trunk towards you")]
BONES += [(f"trunk_{j + 1}", f"trunk_{j}" if j else "head", LINE[int(round(t * RINGS * 2))][:3], "trunk, root to tip: feels, rolls up") for j, t in enumerate((0.05, 0.24, 0.43, 0.61, 0.79))]
for end, s in (("l", 1), ("r", -1)):
    p_, e_, _ = eye_places(s)
    BONES += [(f"eye_{end}", "head", p_ + (e_ - p_) * 0.12, "eye stalk"), (f"ball_{end}", f"eye_{end}", e_, "eyeball on its stalk, looks around"), (f"lid_{end}", f"ball_{end}", e_, "blinks")]
BONES += [(f"fan_{i + 1}", "head", NECK + turned(OUT[i]) * 0.15, f"lobe of the frill at {math.degrees(TURNS[i]):.0f} degrees (0 = top, + = its left)") for i in range(7)]
for end, i, why in (("l", 0, "front stilt"), ("r", 1, "front stilt"), ("b", 2, "rear stilt")):
    BONES += [(f"thigh_{end}", "body", LEG[i][0], f"hip of a {why}"), (f"shin_{end}", f"thigh_{end}", LEG[i][1], "knee"), (f"foot_{end}", f"shin_{end}", LEG[i][2], "lower joint")]


def body_weights(rig):
    return lambda v: q_.chained(rig, len(v), ("body", "head", "trunk_1"), (step((v - at(0, 1.42, 0.16)) @ unit(at(0, 0.4, 1)), -0.10, 0.08), step(along(v), 0.01, 0.12)))


def leg_weights(rig, i, end):
    hip, knee, ankle, foot, *_ = LEG[i]
    return lambda v: q_.chained(rig, len(v), (f"thigh_{end}", f"shin_{end}", f"foot_{end}"), (q_.hinge(v, knee, hip, ankle, 0.08), q_.hinge(v, ankle, knee, foot, 0.07)))


LID = (34, 232, -0.26)


def eye(rig, s, end):
    a, e, look = eye_places(s)
    path = q_.spline([[*a, 0.062], [*(a + (e - a) * 0.28 + at(s * 0.030, 0, 0.035)), 0.047], [*(a + (e - a) * 0.62 + at(s * 0.035, 0, 0.040)), 0.041], [*(e - at(0, 0.055, 0.02)), 0.056]], 7)
    stalk = q_.tube(rig, path[:, :3], path[:, 3], 9, lambda v, t: q_.chained(rig, len(v), ("head", f"eye_{end}"), (step(t[:, 0], 0.05, 0.30),)), lambda p, n, t: hide(p, n, 40), caps=(False, True))
    parts = [stalk] + q_.bead(rig, f"ball_{end}", e, R, look, (0.050, 0.046, 0.052), (0.46, 0.31, 0.15), sides=14, light=(17, 12))
    upper = m.visor(rig, f"lid_{end}", e, R, look, LID[0], LID[1], BODY, DEEP, across=10, rows=6, tilt=LID[2] * s, bulge=1.075, reach=90)
    lower = m.visor(rig, f"ball_{end}", e, R, look, -50, -216, BODY, DEEP, across=10, rows=6, tilt=LID[2] * s, bulge=1.02, reach=90)
    for p in (upper, lower):
        q_.snug(p, e, look, LID[2] * s, r=R)
        p["lit"] = False
        p["a"] = (np.abs(p["c"] - DEEP).sum(axis=1) < 1e-6).astype(float)[:, None]
        p["tex"] = lambda q, n, a: lay(hide(q, (q - e) / np.linalg.norm(q - e, axis=1, keepdims=True), 41), DEEP * 0.8, step(a[:, 0], 0.10, 0.25))
    return parts + [upper, lower]


def snout(rig):
    """Soft lip and dark opening at the end of the trunk. a = ring."""
    end, ahead, r = LINE[-1][:3], unit(LINE[-1][:3] - LINE[-2][:3]), LINE[-1][3] * 1.055
    x = unit(np.cross(ahead, (0.3, 1, 0)))
    y, sides, v, a = np.cross(ahead, x), 18, [], []
    rings = ((0.97, -0.006), (1.06, 0.006), (0.98, 0.021), (0.78, 0.014), (0.56, -0.022), (0.34, -0.050))
    for j, (wide, high) in enumerate(rings):
        for i in range(sides):
            t = i / sides * math.tau
            soft = 1 if j in (0, 5) else 1 + 0.07 * math.sin(2 * t + 0.7) + 0.045 * math.sin(3 * t + 2.0)  # an uneven living lip
            v.append(end + (x * math.cos(t) + y * math.sin(t)) * r * wide * soft + ahead * (high + (0.014 * math.sin(2 * t + 2.2) + 0.008 * math.sin(3 * t) if 0 < j < 4 else 0)))
            a.append((j,))
    f = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(len(rings) - 1) for i in range(sides)]
    v.append(end - ahead * 0.055)
    a.append((6,))
    f += [(5 * sides + i, 5 * sides + (i + 1) % sides, len(v) - 1) for i in range(sides)]
    p = m.part(v, f, TIP, rig.only(len(v), trunk_5=1))
    if p["n"][-1] @ ahead < 0:
        p["f"], p["n"] = p["f"][:, ::-1], -p["n"]
    p["a"] = A(a, float)
    p["tex"] = lambda q, n, a: lay(lay(np.tile(hexa("A2528A"), (len(q), 1)), hexa("5A2349"), step(a[:, 0], 2.6, 3.1)), hexa("220B1C"), step(a[:, 0], 3.5, 3.9))
    return [p]


def rb(x, y, z):
    return A((-x, y, -z), float)  # drawing -> Roblox


def between(a, b):
    """Turn that brings direction a to b, both in the axes of the drawing, as Roblox angles."""
    a, b = unit(at(*a)), unit(at(*b))
    return q_.about(np.cross(a, b), math.degrees(math.acos(np.clip(a @ b, -1, 1))))


def tuck(data, rig, pose, offset, moves, grow, curl):
    """Looks for the turns that roll the trunk up under the chin: close to the throat, without cutting body, petals or itself."""
    names = [b["name"] for b in data["bones"]]
    chain = ["head"] + [f"trunk_{j}" for j in range(1, 6)]
    line, r = LINE[::2, :3], LINE[::2, 3]
    w = q_.links(rig, chain, np.arange(len(line)) / (len(line) - 1), (0.05, 0.24, 0.43, 0.61, 0.79), 0.055)
    start = line @ m.TURN.T * grow + (A(data["bones"][0]["joint"]) - m.TURN @ rig.joint[0])
    head = names.index("head")
    back = lambda v, turn, move, joint: ((v - move[head]) @ turn[head] + joint[head] - (A(data["bones"][0]["joint"]) - m.TURN @ rig.joint[0])) @ m.TURN / grow
    full = A(m.posed(data, pose, offset, moves)[0])
    fans = [i + 1 for i, n in enumerate(names) if n.startswith("fan_")]
    turn, move, joint = q_.chain_of(data, pose, offset, moves)
    petals = back(full[[max(q, key=lambda e: e[1])[0] in fans for q in data["w"]]], turn, move, joint)
    far = np.abs(np.arange(len(line))[:, None] - np.arange(len(line))) > 4
    goal = N(-0.03, -0.33, 0.14)

    def turns(x):
        axis = curl / np.linalg.norm(curl)
        out = {"trunk_1": [float(q) for q in x[:3]]}
        out.update({f"trunk_{i + 2}": q_.about(axis, float(a)) for i, a in enumerate(x[3:])})
        return out

    def cost(x):
        turn, move, joint = q_.chain_of(data, {**pose, **turns(x)}, offset, moves)
        v = sum(w[:, i, None] * ((start - joint[i]) @ turn[i].T + move[i]) for i in range(len(names)) if w[:, i].any())
        v = back(v, turn, move, joint)
        bad = np.maximum(r[5:] * 1.05 - body_field(v[5:]), 0).sum() * 30
        gap = np.linalg.norm(v[:, None] - v[None], axis=2)
        bad += (np.maximum((r[:, None] + r) * 0.97 - gap, 0) * far).sum() * 15
        bad += np.maximum(r[3:] + 0.012 - np.linalg.norm(v[3:, None] - petals[None], axis=2).min(axis=1), 0).sum() * 12
        bad += np.maximum(v[7:, 2] + r[7:] - (NECK[2] - 0.10), 0).sum() * 6  # never before the face
        bad += np.maximum(-x[3:], 0).sum() * 0.05  # rolls the way its hook is bent
        return np.linalg.norm(v[8:] - goal, axis=1).mean() * 7 + bad + (np.abs(x) > 78).sum() * 2 + np.abs(x).sum() * 0.0006
    dice = np.random.default_rng(3)
    best = min(((cost(x), tuple(x)) for x in dice.uniform(-70, 70, (1500, 7)) * (1, 0.8, 0.8, 1, 1, 1, 1)), key=lambda e: e[0])
    wide = 25.0
    for _ in range(1800):
        x = A(best[1]) + dice.normal(0, wide, 7) * (dice.random(7) < 0.5)
        c = cost(x)
        if c < best[0]:
            best = c, tuple(x)
        wide = max(wide * 0.998, 1.0)
    print(" line tuck:", round(best[0], 3), [round(q) for q in best[1]])
    return {k_: [round(float(q), 1) for q in v] for k_, v in turns(A(best[1])).items()}


def touching(data, rig, poses, offsets, moves, grow):
    """Says how deep a petal cuts into an eyeball, in every pose."""
    names = [b["name"] for b in data["bones"]]
    f = A(data["f"])[:, :3]
    for pose in ("rest", "curious", "shy", "step"):
        v = A(m.posed(data, poses[pose], offsets[pose], moves[pose])[0])
        turn, move, _ = q_.chain_of(data, poses[pose], offsets[pose], moves[pose])
        for end in "lr":
            c = move[names.index(f"lid_{end}")]
            for i in range(7):
                mine = A([max(q, key=lambda e: e[1])[0] == names.index(f"fan_{i + 1}") + 1 for q in data["w"]])
                t = f[mine[f - f.min()].all(axis=1)] - f.min()
                pts = np.concatenate([v[t[:, 0]] * a + v[t[:, 1]] * b + v[t[:, 2]] * (1 - a - b) for a in (0, .25, .5, .75, 1) for b in (0, .25, .5, .75, 1) if a + b <= 1])
                deep = R * 1.08 * grow - np.linalg.norm(pts - c, axis=1).min()
                if deep > 0:
                    print(" line petal in the eye:", pose, end, i + 1, round(float(deep), 3))


def build(folder, form=False):
    k.reset()
    rig = m.Rig(BONES)
    body = q_.skin(rig, body_field, 1050, body_tex, ((-0.45, -0.95, 0.85), (0.45, 0.75, 1.85)), lambda p: step(-p[:, 1], 0.2, 0.35) * 0.45, 0.026, body_weights(rig))
    chain = ["head"] + [f"trunk_{j}" for j in range(1, 6)]
    trunk = q_.tube(rig, LINE[FROM:, :3], LINE[FROM:, 3], 13, lambda v, a: q_.links(rig, chain, T0 + (1 - T0) * a[:, 0], (0.065, 0.24, 0.43, 0.61, 0.79), 0.055), trunk_tex, ribs=lambda t: 1 + 0.055 * math.cos((T0 + (1 - T0) * t) * math.tau * RINGS), caps=(False, False))
    parts = [body, trunk]
    for i, end in enumerate("lrb"):
        pts = A(LEG[i][3:])
        low, high = pts.min(axis=0) - 0.14, pts.max(axis=0) + (0.14, 0.14, 0.16)
        parts += [leg_tube(rig, i, end), q_.skin(rig, foot_field(i), 480, leg_tex(i), (tuple(low), tuple(high)), lambda p: step(0.09 - p[:, 2], 0, 0.03) * 0.6, 0.010, lambda v, end=end: rig.only(len(v), **{f"foot_{end}": 1}), even=False)]
    parts += [lobe(rig, i) for i in range(7)] + snout(rig) + eye(rig, 1, "l") + eye(rig, -1, "r")
    all_ = h.whole(parts)
    uv, colors = q_.bake(all_, 256 if form else 1024, folder / "blumsy_skin.png", 0.35, 0.8, {2: (1, 0, 0), 3: (1, 0, -1), 4: (-1, 0, 0), 5: (-1, 0, -1), 6: (0, 1, 0), 7: (0, 1, -1)})
    grow = 2.10 / np.ptp(all_["v"][:, 2])
    all_["v"], rig.joint = all_["v"] * grow, rig.joint * grow
    extent = all_["v"].max(axis=0) - all_["v"].min(axis=0)
    info = {"species": "blumsy", "height": round(float(extent[2]), 2), "triangles": len(all_["f"]), "size": [round(float(extent[i]), 2) for i in (0, 2, 1)], "axes": "Roblox: up +Y, front -Z, ground Y = 0"}
    data = h.export(folder, "blumsy_skin", all_, uv, colors, rig, info)
    tilt = lambda s, deg: m.blink(eye_places(s)[1], eye_places(s)[2], deg, tilt=LID[2] * s)
    fold = lambda angles: {f"fan_{i + 1}": q_.about(np.cross(turned(OUT[i]), turned(FORE)), a) for i, a in enumerate(angles)}
    curl = np.cross(LINE[20][:3] - LINE[14][:3], LINE[-1][:3] - LINE[-5][:3])  # the trunk rolls up in the plane of its own hook
    winding = lambda *a: {f"trunk_{i + 1}": q_.about(curl, q) for i, q in enumerate(a)}
    roll = lambda *a: {f"trunk_{i + 1}": list(q) for i, q in enumerate(a)}
    poses = {
        "rest": {},
        "curious": {"body": [14, 0, 0], "head": [2, 10, 15], **fold((-12, -14, -10, -16, -10, -14, -12)), **roll((26, 4, 0), (24, 0, 0), (26, 0, 0), (18, 0, 0), (-20, 0, 0)), "eye_l": [-10, 0, 0], "eye_r": [-16, 0, 6], "lid_l": tilt(1, -14), "lid_r": tilt(-1, -8)},
        "shy": {"body": [-8, 16, 0], "head": [-10, 20, -6], **fold((34, 44, 44, 38, 34, 32, 34)), "lid_l": tilt(1, -4), "lid_r": tilt(-1, -4)},
        "step": {"body": [-5, 0, -6], "head": [6, -4, 7], **fold((6, -4, 4, -8, 4, -4, 6)), **roll((8, 10, 0), (10, 0, 8), (8, 0, 0), (4, 0, 0), (0, 0, 0)), "eye_l": [5, 0, -4], "eye_r": [5, 0, -4], "thigh_l": [26, 0, 0], "shin_l": [34, 0, 0], "foot_l": [-62, 0, 0]}}
    offsets = {"rest": [0, 0, 0], "curious": [0, 0.07, -0.18], "shy": [0, -0.36, 0.10], "step": [0.05, -0.03, -0.14], "drawing": [0, 0, 0]}
    moves = {p: {} for p in offsets}
    moves["curious"]["head"], moves["shy"]["head"] = [0, 0.04, -0.07], [0, -0.03, 0.10]
    for s, end in ((1, "l"), (-1, "r")):  # the stalks slide into the head
        a, e, _ = eye_places(s)
        goal, root = N(s * 0.096, 0.120, 0.225), a + (e - a) * 0.12
        was, now = unit(e - root), unit(goal - at(s * 0.03, 1.33, -0.10))  # the stalk lies back in the neck, only the ball turns to the front
        axis, deg = np.cross(was, now), math.degrees(math.acos(was @ now))
        lay_ = A(m.Matrix.Rotation(math.radians(deg), 3, m.Vector(unit(axis))))
        glance = A(m.Matrix.Rotation(math.radians(16), 3, "Z")) @ A(m.Matrix.Rotation(math.radians(4), 3, "X"))
        poses["shy"][f"eye_{end}"] = q_.about(axis, deg)
        poses["shy"][f"ball_{end}"] = m.angles(m.TURN @ (lay_.T @ glance) @ m.TURN.T)
        moves["shy"][f"eye_{end}"] = (m.TURN @ (goal - root - lay_ @ (e - root)) * grow).round(3).tolist()
    for i in range(7):  # the lobes close around the eyes, so their roots go out a little
        moves["shy"][f"fan_{i + 1}"] = (m.TURN @ turned(OUT[i]) * (0.02 if i in (0, 6) else 0.06 if i in (4, 5) else 0.035) * grow).round(3).tolist()
    poses["shy"].update(tuck(data, rig, poses["shy"], offsets["shy"], moves["shy"], grow, curl))
    names = {end: (f"thigh_{end}", f"shin_{end}", f"foot_{end}") for end in "lrb"}
    for pose in ("curious", "shy"):
        poses[pose] = q_.plant(data, poses[pose], offsets[pose], moves[pose], [names["l"] if pose == "shy" else (*names["l"], (0, 0.30, -0.22), (12, 0, 0)), names["r"], names["b"]])
    poses["step"] = q_.plant(data, poses["step"], offsets["step"], {}, [names["r"], names["b"]])
    poses["drawing"] = q_.plant(data, {}, [0, 0, 0], {}, [
        (*names["l"], rb(0.34 - 0.603, 0.66 - 0.52, 0.44 - 0.188) * grow, between((0.11, -0.47, 0.06), (-0.44, -0.34, 0.18))),
        (*names["r"], rb(-0.62 + 0.620, 0.56 - 0.52, 0.22 - 0.146) * grow, between((-0.13, -0.47, 0.06), (-0.20, -0.51, 0.14)))])
    touching(data, rig, poses, offsets, moves, grow)
    blink = {"lid_l": tilt(1, 84), "lid_r": tilt(-1, 84)}
    low = {p: round(float(q_.lowest(data, poses[p], offsets[p], moves[p])), 3) for p in poses}
    q_.rig_file(folder, "blumsy", data, rig, info, poses, offsets, moves, blink, ["blumsy_skin"])
    print("BUILT", info, "bones", len(rig.names), low)


if __name__ == "__main__":
    q_.main("blumsy", build, (0, -0.05, 1.03), 1.75, ((0, -0.5, 1.55), 0.72, 25, 5))
