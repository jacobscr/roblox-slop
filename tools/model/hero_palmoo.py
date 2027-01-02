"""Hero piece Palmoo (uncommon), after docs/konzept-art/palmoo.png. Shapes and places from tools/concept/species/palmoo.py, see hero_drawn.py for the words.

A heavy humped walker with a lowered head: water lies in the hump on its neck and six fronds root in it. Upper lip like a trunk, broad soles,
thick knees. At rest the head is turned to its left, as in the drawing. Curious: head and lip up, one frond bends aside. Shy: it sinks on
its knees, pulls the head in and lets all fronds fall over its face like a curtain.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))
import hero as h
import hero_drawn as d
import hero_dunes_a as u
import kit as k
from hero_drawn import V, back, hexa, ink, lay, step, unit
from hero_dunes_a import X, Y, Z, r_, turn

A, rot = np.array, ink.rot
ID, HEIGHT, SIZE = "palmoo", 2.3, 0.996
FUR, PALE, DARK, FROND = (hexa(c) for c in ("AE744D", "D8B68C", "6B4532", "8FA657"))
HP = V(0, 1.52, 0.20)
NECK = [V(0.04, 1.12, 0.62), V(0.42, 1.14, 0.98), V(0.84, 1.08, 1.12)]
H, T = V(0.94, 1.08, 1.22), rot(Y, 22) @ rot(X, 24)
at = lambda x, y, z: H + T @ V(x, y, z)
DROP = [at(0, -0.05, 0.48), at(0.01, -0.15, 0.60), at(0.02, -0.28, 0.62), at(0.03, -0.37, 0.56)]
EYE, R, LOOK = (0.168, 0.058, 0.090), 0.070, rot(X, -26) @ unit(V(0.84, 0.10, 0.54))
WHERE = {s: (at(EYE[0] * sg, *EYE[1:]), unit(T @ (LOOK * (sg, 1, 1)))) for s, sg in u.SIDES}
EAR = {s: (lambda e0, dr: [e0, e0 + dr * 0.35 + V(0, 0.03, 0), e0 + dr * 0.78 + V(0, -0.05, 0), e0 + dr * 1.08 + V(0, -0.22, 0)])(at(sg * 0.13, 0.12, -0.10), V(sg * 0.52, 0.06, -0.06)) for s, sg in u.SIDES}
TAIL = [V(0, 1.16, -1.16), V(0.06, 1.02, -1.38) + V(-0.95, 0.34, 0) * 0.35, V(0.10, 0.72, -1.44) + V(-0.95, 0.34, 0) * 0.8, V(0.10, 0.50, -1.42) + V(-0.95, 0.34, 0)]
LEG = {f"{name}_{s}": [V(sg * 0.36, 1.04, z), V(sg * 0.55, 0.56, z + 0.07 * slack), V(sg * 0.57, 0.16, z - 0.03)] for s, sg in u.SIDES for name, z, slack in (("fore", 0.34, 1), ("hind", -0.78, 1.3))}
FRONDS = []  # (points, angle, length)
for i_, (ang_, L_, fz_) in enumerate([(-80, 1.00, 0.10), (-50, 1.16, -0.20), (-20, 1.16, 0.22), (13, 1.20, -0.22), (45, 1.16, 0.16), (78, 0.96, -0.12)]):
    g_ = math.radians(ang_)
    sd_, up_, p0_ = V(math.sin(g_), 0, fz_ * 1.3), math.cos(g_ * 0.84) * 1.12, HP + V(math.sin(g_) * 0.16, -0.06, fz_ * 0.5)
    FRONDS.append(([p0_, *(p0_ + sd_ * L_ * a + V(0, b * L_ * up_ + c, 0) for a, b, c in ((0.24, 0.34, 0.06), (0.56, 0.52, 0.06), (0.86, 0.44, 0), (1.04, 0.20, -0.05)))], g_, L_))
BONES = [
    ("body", None, V(0, 1.10, -0.25), "heavy trunk with the hump, rocks when it walks"),
    ("neck", "body", NECK[0], "lifts and swings the head"), ("head", "neck", V(0.72, 1.10, 1.08), "nods, turns"),
    ("lip1", "head", DROP[0], "upper lip like a trunk, feels on its own"), ("lip2", "lip1", DROP[1] * 0.5 + DROP[2] * 0.5, "tip of the lip, grips"),
    ("lid_l", "head", WHERE["l"][0], "blink"), ("lid_r", "head", WHERE["r"][0], "blink"),
    ("ear_l", "head", EAR["l"][0], "long ear"), ("ear_r", "head", EAR["r"][0], "long ear"),
    ("tail1", "body", TAIL[0], "thin tail"), ("tail2", "tail1", ink.spline(TAIL, 11)[5], "tail with its tassel"),
]
for i_, (pts_, _, _) in enumerate(FRONDS, 1):
    BONES += [(f"frond{i_}", "body", pts_[0], f"frond {i_} of 6, counted from its right"), (f"tip{i_}", f"frond{i_}", pts_[2], "outer half of the frond, sways later")]
for key_, q_ in LEG.items():
    BONES += [(f"thigh_{key_}", "body", q_[0], "leg, upper half"), (f"shin_{key_}", f"thigh_{key_}", q_[1], "thick knee"), (f"foot_{key_}", f"shin_{key_}", q_[2], "keeps the broad sole flat")]


def trunk_tex(p, n, a):
    x, y, z = back(p).T
    soft, jag = h.noise(p, 2.2, 4), h.noise(p, 6.0, 7, 2)
    c = u.toned(FUR, n, soft, 1.18, 0.80, 0.55, -0.20)
    hair = h.noise(np.stack([x * 15, y * 4, z * 15], axis=1), 1, 21, 2)
    c = lay(c, FUR * 0.76, step(hair, 0.44, 0.56) * 0.35)
    c = lay(c, u.toned(PALE * (0.94, 0.92, 0.90), n, soft, 1.05, 0.82, 0.4, 0.75), step(0.90 + 0.05 * jag - y, -0.01, 0.01))
    far = ((z - 0.16) / 0.50) ** 2 + ((y - 1.64) / 0.34) ** 2 - 0.18 * jag
    hump = 1 - step(far, 0.98, 1.02)
    _, gap, who = h.cells(back(p), 5.0, 3)
    plates = PALE * (0.95 + 0.14 * who)[:, None]
    plates = lay(plates, FUR * 0.95, 1 - step(gap, 0.030, 0.050))
    c = lay(c, FUR * 0.62, h.line(far - 1.10, 0.09) * 0.5)
    # shaggy collar below the plates: three rows of hair tips, painted
    way = np.arctan2(z - 0.16, x * 1.4) * 7.0
    for row in range(3):
        place = way * (0.72 + 0.13 * row) + 0.9 * h.noise(p, 2.1, 30 + row, 2) + 0.5 * row
        tooth = np.floor(place)
        long = 0.10 + 0.34 * np.abs(np.sin(tooth * 12.9 + row * 4.1))  # every tip of hair of its own length
        edge = 1.38 + 0.42 * row + 0.12 * soft + long * (1 - np.abs((place % 1) * 2 - 1) ** 1.5) - far
        c = lay(c, FUR * (0.50, 0.46, 0.45), step(edge, -0.02, 0.0) * (1 - step(edge, 0.03, 0.03 + 0.5 * long)) * step(y, 0.95, 1.05) * 0.62)
    return lay(c, plates, hump)


def neck_tex(p, n, a):
    w = back(p)
    q = (w - H) @ T
    soft, jag = h.noise(p, 2.6, 4), h.noise(p, 8.0, 7, 2)
    c = u.toned(FUR * 1.03, n, soft, 1.18, 0.80, 0.50, -0.15)
    hair = h.noise(np.stack([w[:, 0] * 14, w[:, 1] * 5, w[:, 2] * 14], axis=1), 1, 21, 2)
    c = lay(c, FUR * 0.76, step(hair, 0.46, 0.58) * 0.35 * step(0.02 - q[:, 2], 0, 0.1))
    c = lay(c, u.toned(PALE * 0.95, n, soft, 1.05, 0.80, 0.4, 0.45), step(-q[:, 1] - 0.10 + 0.02 * jag, -0.006, 0.006) * step(0.19 - q[:, 2], 0, 0.02))
    muzzle = step(q[:, 2] - 0.20 - 0.025 * jag, -0.006, 0.006)
    dark = u.toned(DARK, n, soft, 1.32, 0.80, 0.45, -0.1)
    fold = h.line((q[:, 1] * 16 + 0.3 * np.sin(q[:, 0] * 30)) % 1 - 0.5, 0.09) * step(q[:, 2], 0.36, 0.40) * step(-q[:, 1], 0.10, 0.13)
    dark = lay(dark, FUR * 0.95, fold * 0.8)
    c = lay(c, dark, muzzle)
    for s, sg in u.SIDES:
        rel = w - WHERE[s][0]
        far = np.linalg.norm(rel, axis=1)
        low = step(-(rel @ T[:, 1]), 0.0, 0.03)
        for j, tone in enumerate((PALE, FUR * 0.62, PALE * 0.96, FUR * 0.62)):  # sandy folds under the eye
            c = lay(c, tone, h.line(far - R * (1.42 + 0.27 * j), 0.011, 0.3) * low * 0.9)
        c = lay(c, DARK * 0.62, (1 - step(far, R * 1.18, R * 1.30)) * 0.95)
    return c


def leg_tex(p, n, a):
    w = back(p)
    s_ = np.abs(w[:, 0])
    y, z = w[:, 1], w[:, 2]
    knee = np.where(z > -0.25, 0.41, -0.69)
    soft, jag = h.noise(p, 2.6, 4), h.noise(p, 9.0, 7, 2)
    c = u.toned(FUR * 0.98, n, soft, 1.14, 0.80, 0.50, -0.05)
    border = 0.585 + 0.045 * jag - y
    c = lay(c, u.toned(DARK, n, soft, 1.30, 0.80, 0.45, -0.05), step(border, -0.006, 0.006))
    pad = (1 - step(((y - 0.56) / 0.062) ** 2 + ((s_ - 0.55) / 0.085) ** 2, 0.85, 1.0)) * step(z - knee, 0.06, 0.085)
    c = lay(c, PALE * 0.95, pad)
    toes = step(0.095 - y, -0.004, 0.004) * step(z - knee, 0.10, 0.11)
    for j in (-1, 1):  # two pale nails in front
        far = ((s_ - 0.57 - j * 0.078) / 0.056) ** 2 + ((y - 0.055) / 0.055) ** 2
        c = lay(c, PALE, (1 - step(far, 0.85, 1.0)) * step(z - knee, 0.06, 0.08))
    return lay(c, DARK * 0.7, step(0.02 - y, 0, 0.01) * (1 - toes) * 0.6)


def frond_tex(p, n, a):
    v, x, low, number = a.T
    s = x * 2 - 1
    ax = np.abs(s)
    c = np.tile(FROND * (0.97 + 0.05 * math.sin(number[0] * 4)), (len(p), 1))
    c = lay(c, hexa("B4C878"), step(n[:, 2] + 0.15 * h.noise(p, 2.5, 3), 0.55, 0.62) * 0.55)
    c = lay(c, FROND * (0.66, 0.74, 0.70), h.line((v * 15 - ax * 2.2) % 1 - 0.5, 0.07) * step(ax, 0.10, 0.16) * 0.45)
    c = lay(c, FROND * (0.74, 0.80, 0.72), low * 0.45)
    c = lay(c, hexa("DCD3A0"), 1 - step(ax, 0.075 * (1.4 - v.mean()), 0.11))
    return lay(c, hexa("D9CF98"), np.maximum(step(ax, 0.90, 0.93) * step(v, 0.30, 0.36), step(v, 0.96, 0.975)) * 0.9)


def stem_tex(p, n, a):
    return lay(u.toned(PALE, n, 0, 1.05, 0.8, 0.4, 0), DARK, 1 - step(a[:, 0], 0.22, 0.30))


def ear_tex(p, n, a):
    t, x, y, _ = a.T
    c = u.toned(FUR, n, h.noise(p, 4, 3), 1.15, 0.80, 0.45, -0.1)
    c = lay(c, PALE, step(y, 0.15, 0.3) * (1 - step(np.abs(x), 0.56, 0.62)) * step(t, 0.14, 0.18) * (1 - step(t, 0.76, 0.82)))
    return lay(c, DARK, step(t, 0.88, 0.90))


def tuft_tex(p, n, a):
    return lay(u.toned(FUR * 0.98, n, 0, 1.12, 0.84, 0.4, -0.1), DARK, step(a[:, 0], 0.60, 0.68))


def tail_tex(p, n, a):
    return u.toned(FUR, n, h.noise(p, 4, 3), 1.15, 0.8, 0.4, -0.1)


def tassel_tex(p, n, a):
    return u.toned(DARK, n, 0, 1.35, 0.8, 0.4, -0.1)


def neck_share(q):
    line_ = u.along([*NECK, H], [("neck", 0), ("head", 0.60)], 0.10)(q)
    drop = ink.spline(DROP, 40)
    far = np.linalg.norm(q[:, None] - drop[None], axis=2)
    t, near = far.argmin(axis=1) / 39, 1 - step(far.min(axis=1), 0.10, 0.135)
    one, two = near * step(t, 0.05, 0.32), near * step(t, 0.42, 0.66)
    return {"neck": line_["neck"] * (1 - one), "head": line_["head"] * (1 - one), "lip1": one - two, "lip2": two}


def leaf(i):
    pts, g, long = FRONDS[i]
    cen = ink.spline(pts, 40)
    _, sd, tp = ink.frames(cen, V(-math.sin(g) * 0.45, 0.8, 0.95))
    cut = [(1, 0.50 + 0.05 * (i % 3)), (-1, 0.72 - 0.06 * (i % 2))]

    def fn(x, v):
        x = x * 2 - 1
        kk = (0.13 + 0.87 * v) * 39
        j = np.clip(kk.astype(int), 0, 38)
        f = (kk - j)[:, None]
        c, s_, n_ = (ink.lerp(m_[j], m_[j + 1], f) for m_ in (cen, sd, tp))
        ax = np.abs(x)
        w = 0.142 * long * np.sin(np.pi * np.clip(0.02 + 0.97 * v**0.85, 0, 1)) ** 0.62
        for sg, place in cut:
            w = np.where(np.sign(x) == sg, w * (1 - 0.62 * np.exp(-(((v - place) / 0.018) ** 2)) * ink.smooth(0.55, 0.95, ax)), w)
        return c + s_ * (x * w)[:, None] + n_ * (-0.256 * ax**2 * w + 0.02 * (ax > 0.9))[:, None]
    places = sorted([0, 0.18, 0.38, *(q for _, c_ in cut for q in (c_, c_ + 0.045)), 0.88, 0.96, 1])
    return u.grid(fn, places, (0, 0.28, 0.5, 0.72, 1)), pts


FLAT = [(1, 0), (0, 0.8), (-1, 0), (0, -0.5)]


def build(folder, paint):
    k.reset()
    rig = u.rigged(BONES)
    b = ink.Blob(0.20)
    b.ell((0, 1.13, -0.42), (0.47, 0.39, 0.66)).ell((0, 1.14, 0.22), (0.50, 0.40, 0.52)).ell((0, 1.34, 0.16), (0.36, 0.36, 0.42)).ell((0, 1.06, -0.86), (0.40, 0.37, 0.36))
    b.cone((0, 1.14, 0.45), 0.36, (0, 1.08, 0.78), 0.26)
    trunk = d.skinned(rig, b, 530, trunk_tex, ((-0.8, 0.5, -1.5), (0.8, 2.0, 1.3)), lambda q: 0 * q[:, 0], cell=0.045, weigh="body", room=0.95)
    m_ = ink.Blob(0.09).chain(NECK, [0.27, 0.185, 0.165])
    m_.ell(at(0, 0.02, 0.0), (0.195, 0.185, 0.24), R=T)
    m_.cone(at(0, -0.02, 0.16), 0.145, at(0, -0.05, 0.40), 0.120)
    m_.ell(at(0, -0.055, 0.44), (0.150, 0.115, 0.11), R=T, k=0.05)
    for s in (-1, 1):
        m_.ell(at(s * 0.135, 0.105, 0.05), (0.062, 0.05, 0.085), k=0.05)
    m_.chain(DROP, [0.105, 0.088, 0.070, 0.050], k=0.05)
    m_.cone(at(0, -0.15, 0.20), 0.075, at(0, -0.17, 0.40), 0.065, k=0.05)
    head = d.skinned(rig, m_, 880, neck_tex, ((-0.4, 0.3, 0.2), (1.6, 1.6, 2.2)), lambda q: 0.45 * step((q - H) @ T[:, 2], -0.1, 0.1), cell=0.026, even=False, weigh=neck_share, room=1.5)
    holes = [d.spot(rig, "head", [head], at(x, 0.0, 0.9), T @ V(0, 0, -1), T @ V(0, 1, 0), 0.034, 0.024, hexa("1E120D")) for x in (0.075, -0.075)]
    eyes, _ = u.eyes(rig, H, T, EYE, R, LOOK, hexa("8F5E34"), DARK * 1.15, DARK * 0.55, start=50, under=False, sides=16, pupil=(52, 32), wide=62)
    parts = [*u.named("trunk", trunk), *u.named("head", head, holes), *u.named("eyes", eyes)]
    for s, sg in u.SIDES:
        parts += u.named("ears", d.loft(rig, f"ear_{s}", EAR[s], [0.045, 0.085, 0.100, 0.012], [0.035, 0.030, 0.022, 0.006], ear_tex, n=(0, 0.2, 0.4, 0.6, 0.78, 0.92, 1), sec=d.ROUND(8), up=V(0, 0.45, 1), sharp=60))
    leg = ink.Blob(0.05)
    for name in ("fore", "hind"):
        hip, knee, ank = LEG[f"{name}_l"]
        one = ink.Blob(0.05).cone(hip, 0.235, knee, 0.118).cone(knee, 0.112, ank, 0.088)
        one.ell(knee + V(0, 0, 0.03), (0.125, 0.115, 0.115), k=0.04).ell(ank + V(0, -0.085, 0.05), (0.165, 0.095, 0.185), k=0.05)
        for j in (-1, 1):
            one.ell(ank + V(j * 0.078, -0.105, 0.20), (0.055, 0.046, 0.055), k=0.015)
        one.ground()
        leg.ops.append((one.d, 0.02, False))
    legs = lambda q: leg.d(np.column_stack([np.abs(q[:, 0]), q[:, 1:]]))

    def leg_share(q):
        out = {}
        for key, (hip, knee, ank) in LEG.items():
            mine = (q[:, 0] * (1 if key.endswith("l") else -1) > 0) & ((q[:, 2] > -0.22) == key.startswith("fore"))
            low, sole = step(knee[1] - q[:, 1], -0.09, 0.09), step(ank[1] - q[:, 1], -0.07, 0.05)
            out.update({f"thigh_{key}": mine * (1 - low), f"shin_{key}": mine * (low - sole), f"foot_{key}": mine * sole})
        return out
    parts += u.named("legs", d.skinned(rig, legs, 1040, leg_tex, ((-1, -0.05, -1.3), (1, 1.4, 0.8)), lambda q: 0.25 * step(0.7 - q[:, 1], 0, 0.1) + 0.50 * step(0.24 - q[:, 1], 0, 0.06), cell=0.03, weigh=leg_share, room=0.95))
    for i in range(6):
        g, pts = leaf(i)
        share = u.along(pts, [(f"frond{i + 1}", 0), (f"tip{i + 1}", 0.48)], 0.12)
        parts += u.named("fronds", d.plate(rig, share, g, 0.016, frond_tex, number=i, sharp=60, room=0.85))
        parts += u.named("stems", d.loft(rig, f"frond{i + 1}", pts[:3], [0.060, 0.040, 0.016], [0.060, 0.040, 0.016], stem_tex, n=4, sec=d.ROUND(6), sharp=180, room=0.7))
    ground = [trunk, head]
    faces, first = [], 0
    for q in ground:
        faces.append(q["f"] + first)
        first += len(q["v"])
    tree = d.BVHTree.FromPolygons([tuple(q) for q in np.concatenate([q["v"] for q in ground])], [tuple(int(j) for j in f) for f in np.concatenate(faces)])

    def tuft(bone, place, flow, long, wide):
        p, n, _, _ = tree.find_nearest(d.Vector(u.w3(place)))
        p, n = back(A(p)), back(A(n))
        way = unit(unit(flow - n * (flow @ n) * 0.9) + n * 0.30)
        o = p - n * wide * 0.5 - way * 0.02
        return d.loft(rig, bone, [o, o + way * long * 0.5, o + way * long - n * 0.02], [wide * 0.6, wide, 0.004], [wide * 0.3, wide * 0.35, 0.003], tuft_tex, n=(0, 0.45, 1), sec=FLAT, up=n, sharp=30, room=0.7, ends=(0.1, 0.1))
    for j in range(6):
        o = ink.spline(NECK, 9)[1 + j] + V(0.03 * (-1) ** j, -0.3, 0.02)
        parts += u.named("tufts", tuft("neck" if j < 4 else "head", o, V(0.1, -1, 0.1 * (-1) ** j), 0.22 + 0.04 * (j % 2), 0.062))
    parts += u.named("tail", d.loft(rig, u.along(TAIL, [("tail1", 0), ("tail2", 0.5)], 0.1), TAIL, [0.070, 0.042, 0.032, 0.026], [0.070, 0.042, 0.032, 0.026], tail_tex, n=6, sec=d.ROUND(6), sharp=180, room=0.7))
    rng = np.random.default_rng(3)
    for j in range(6):
        way = unit(V(rng.normal() * 0.34 - 0.5, -1, rng.normal() * 0.34))
        o = TAIL[3]
        parts += u.named("tail", d.loft(rig, "tail2", [o - way * 0.02, o + way * 0.13, o + way * 0.28], [0.022, 0.044, 0.004], [0.014, 0.022, 0.003], tassel_tex, n=(0, 0.45, 1), sec=FLAT, up=(0.3, 0, 1), sharp=30, room=0.7, ends=(0.1, 0.1)))
    d.finish(ID, folder, rig, parts, None, HEIGHT, paint)


LEGS = {key: ((f"thigh_{key}", f"shin_{key}", f"foot_{key}"), q, V(0, 0, 1)) for key, q in LEG.items()}
ABOUT = V(0, 1.10, -0.25)
up_t, up_m = u.stance("body", ABOUT, turn((X, -7)), (0, 0.02, 0.02), LEGS, {"fore_r": ((0.02, 0.24, 0.16), rot(X, 16))}, SIZE)
low_t, low_m = u.stance("body", ABOUT, turn((X, 9)), (0, -0.34, -0.06), LEGS, {}, SIZE)
go_t, go_m = u.stance("body", ABOUT, turn((Z, 4)), (-0.03, 0.0, 0.05), LEGS, {"fore_l": ((0, 0.16, 0.30), rot(X, 14)), "hind_l": ((0, 0.13, 0.28), rot(X, 14)), "fore_r": (0, 0, -0.16), "hind_r": (0, 0, -0.16)}, SIZE)


def frame(a, b):
    a = unit(a)
    b = unit(b - a * (a @ b))
    return np.stack([a, b, np.cross(a, b)], axis=1)


def swung(i, to, bend, trunk):
    """Frond i laid into the direction `to` (world) so that it hangs down from there, its outer half bent down further by `bend` degrees."""
    pts, to = FRONDS[i][0], unit(A(to, float))
    first = frame(to, V(0, -1, 0)) @ frame(pts[2] - pts[0], pts[4] - pts[2]).T
    more = rot(np.cross(to, V(0, -1, 0)), bend)
    return {f"frond{i + 1}": d.turns(trunk.T @ first), f"tip{i + 1}": d.turns(first.T @ more @ first)}


CURTAIN = {}
for i_, x_ in enumerate((-0.75, -0.42, -0.14, 0.14, 0.42, 0.75)):
    CURTAIN.update(swung(i_, (x_, 0.42 - 0.62 * abs(x_), 1.0 - 0.2 * abs(x_)), 24, turn((X, 9))))
POSES = {
    "rest": {"head": r_((X, 2)), "tail1": r_((Y, 3))},
    "curious": {**up_t, "neck": r_((X, -20), (Y, -22)), "head": r_((X, 2), (Y, -8), (Z, 12)), "lip1": r_((X, -34)), "lip2": r_((X, -44)), "ear_l": r_((Z, 22), (Y, -18)), "ear_r": r_((Z, -22), (Y, 18)),
                "frond1": r_((Z, -8)), "frond2": r_((Z, -6)), "frond3": r_((X, -10)), "frond5": r_((Z, -26), (X, 12)), "tip5": r_((Z, -22)), "frond6": r_((Z, -14)), "tail1": r_((X, 22)), **u.shut(WHERE, -12)},
    "shy": {**low_t, "neck": r_((Y, -46), (X, 4)), "head": r_((Y, 4), (X, 4)), "lip1": r_((X, -26)), "lip2": r_((X, -10)), "ear_l": r_((Z, -38)), "ear_r": r_((Z, 38)), **CURTAIN, "tail1": r_((Y, -44), (Z, 20)), "tail2": r_((Z, 24)), **u.shut(WHERE, 26, 24)},
    "step": {**go_t, "neck": r_((X, 6), (Y, -12)), "head": r_((X, -6)), "lip1": r_((X, -10)), **{f"frond{i + 1}": r_((X, -10), (Z, -5)) for i in range(6)}, **{f"tip{i + 1}": r_((X, -12)) for i in range(6)}, "tail1": r_((Y, 16)), "ear_l": r_((Z, -12)), "ear_r": r_((Z, -10))},
}
MOVES = {"curious": up_m, "shy": {**low_m, **u.moved(SIZE, neck=(0, -0.02, -0.34), head=(-0.06, 0.02, -0.16))}, "step": go_m}


def rig_of(folder):
    d.write_rig(ID, folder, {b[0]: b[3] for b in BONES}, POSES, MOVES, u.shut(WHERE, 104), tuple(f"foot_{key}" for key in LEG))


if __name__ == "__main__":
    u.run(ID, build, rig_of, (0.15, 1.12, 0.1), 2.15, (0.95, 1.1, 1.3, 0.62, 50, 8))
