"""Hero piece Pebbo (common), after docs/konzept-art/pebbo.png. Shapes and places from tools/concept/species/pebbo.py, see hero_drawn.py for the words.

A large woodlouse: five broad leathery back plates like pebbles, amber skin between them, blunt head that hangs low, two strings of gravel as
feelers, six short legs. Every plate has its own bone. Shy: it drops to the ground, legs and head go in, the outer plates fold down over front
and rump, and it is a stone. Curious: the front of the body and the first plate rise, the feelers reach up.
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
ID, HEIGHT, SIZE = "pebbo", 1.7, 0.8823
PLATE, EDGE, SKIN, JOINT = (hexa(c) for c in ("6E6661", "8F857C", "DDBB9F", "D8963A"))
C, RX, RY, RZ = V(0, 0.56, -0.08), 0.76, 1.10, 1.00
H, T = V(0, 0.30, 1.02), rot(X, 10)
at = lambda x, y, z: H + T @ V(x, y, z)
SPAN = 176 / 5
MID = [math.radians(4 + (i + 0.4) * SPAN) for i in range(5)]
EYE, R, LOOK = (0.185, 0.085, 0.170), 0.058, (0.74, 0.26, 0.64)
WHERE = {s: (at(EYE[0] * sg, *EYE[1:]), unit(T @ unit(V(LOOK[0] * sg, *LOOK[1:])))) for s, sg in u.SIDES}
FEEL = {s: [at(sg * 0.13, 0.16, 0.10) + V(sg * x, y, z) for x, y, z in ((0, 0, 0), (0.26, 0.26, 0.20), (0.66, 0.50, 0.18), (1.08, 0.80, 0.04))] for s, sg in u.SIDES}
LEG = {}
for s_, sg_ in u.SIDES:
    for i_, (z_, dz_) in enumerate(((0.52, 0.16), (-0.06, 0.02), (-0.62, -0.16)), 1):
        LEG[f"{i_}_{s_}"] = [V(sg_ * 0.44, 0.62, z_), V(sg_ * 0.74, 0.60, z_ + dz_ * 0.7), V(sg_ * 0.86, 0.26, z_ + dz_ * 1.2), V(sg_ * 0.82, 0.045, z_ + dz_ * 1.2 + 0.06)]


def on(phi, psi, k_=1.0):
    """Point of the back: phi runs from the nose over the back to the rump, psi to the side."""
    c, s = np.cos(psi) ** 0.80, np.sin(np.clip(phi, 0, np.pi))
    sx = RX * np.sin(psi) * k_ * (0.74 + 0.26 * s)
    return C + np.stack([sx + 0.05 * np.sin(phi), RY * np.sin(phi) * c * k_ - 0.16 * (1 - c) * s, RZ * np.cos(phi) * k_ * (0.90 + 0.10 * c)], -1)


hinge = lambda i: C + V(0, RY * math.sin(MID[i]) * 0.62, RZ * math.cos(MID[i]) * 0.72)
BONES = [
    ("body", None, V(0, 0.66, -0.06), "soft body under the plates, all weight hangs here"),
    *((f"plate{i + 1}", "body", hinge(i), f"back plate {i + 1} of 5, from the front") for i in range(5)),
    ("head", "body", V(0, 0.50, 0.74), "hangs low, goes in when shy"),
    ("lid_l", "head", WHERE["l"][0], "blink"), ("lid_r", "head", WHERE["r"][0], "blink"),
]
for s_ in "lr":
    BONES += [(f"feeler_{s_}", "head", FEEL[s_][0], "string of gravel, feels its way"), (f"tip_{s_}", f"feeler_{s_}", ink.spline(FEEL[s_], 11)[5], "outer half of the feeler")]
for key_, q_ in LEG.items():
    BONES += [(f"thigh{key_}", "body", q_[0], "leg, upper half"), (f"shin{key_}", f"thigh{key_}", q_[1], "leg, lower half with claws")]


def plate(i):
    f0, f1 = math.radians(4 + i * SPAN - 1), math.radians(4 + (i + 0.80) * SPAN)
    size, ps, rise = (0.93, 1.02, 1.07, 1.02, 0.92)[i], (0.96, 1.06, 1.10, 1.06, 0.96)[i] * 1.25, 0.07 if i == 0 else 0

    def fn(x, v):
        w = np.where(x < 0.46, x / 0.46, np.where(x < 0.54, 1, (1 - x) / 0.46))
        inner = ink.smooth(0.46, 0.54, x)
        s = v * 2 - 1
        psi = np.sign(s) * np.abs(s) ** 0.92 * ps * (1 - 0.10 * np.abs(2 * w - 1) ** 2)
        th = 0.115 * np.sqrt(np.clip(1 - np.abs(s) ** 6, 0, 1)) * np.sqrt(np.clip(1 - (2 * w - 1) ** 8, 0, 1))
        k_ = size + 0.085 * w + rise * (1 - w) + th * (1 - inner) - 0.02 * inner
        p = on(f0 + (f1 - f0) * w, psi, k_)
        lump = (ink.noise(p, 3.2, int(i * 3.7) + 1) - 0.5) * 0.085
        return p + unit(p - C) * (lump * (1 - inner))[:, None], np.column_stack([w, s, inner])
    return fn


def plate_tex(p, n, a):
    w, x, inner, number = a.T
    soft = h.noise(p, 2.2, 4)
    c = u.toned(PLATE * 1.04, n, soft * 0.35, 1.16, 0.80, 0.62, 0.0)
    c = lay(c, EDGE * 1.06, step(h.noise(p, 5.5, 5, 2), 0.36, 0.40) * 0.75)  # lichen like flecks, few and large
    _, gap, _ = h.cells(p, 2.4, 4)
    crack = (1 - step(gap, 0.008, 0.022)) * step(h.noise(p, 2.0, 9), 0.05, 0.15) * step(0.84 - w, 0, 0.03)
    c = lay(c, PLATE * 0.42, crack * 0.85)
    rim = np.maximum.reduce([step(w + 0.03 * soft, 0.87, 0.89), step(np.abs(x), 0.93, 0.95), 1 - step(w, 0.05, 0.08)])
    c = lay(c, EDGE * 1.18, rim * 0.9)
    return lay(c, SKIN * 0.80, step(inner, 0.35, 0.65))


def joint_tex(p, n, a):
    c = np.tile(JOINT, (len(p), 1))
    return lay(c, JOINT * (0.80, 0.68, 0.60), h.line((a[:, 0] * 30) % 1 - 0.5, 0.16) * 0.8)


def belly_tex(p, n, a):
    y, z = p[:, 2], -p[:, 1]
    c = u.toned(SKIN, n, h.noise(p, 2.6, 3), 1.08, 0.80, 0.5, 0.25)
    c = lay(c, JOINT * 0.95, h.line((z * 3.2) % 1 - 0.5, 0.05) * 0.8)
    return lay(c, JOINT, step(y, 0.83, 0.85))


def head_tex(p, n, a):
    q = (back(p) - H) @ T
    soft, jag = h.noise(p, 3.0, 4), h.noise(p, 9.0, 6)
    c = u.toned(SKIN, n, soft, 1.09, 0.80, 0.45, -0.1)
    c = lay(c, JOINT, step(-q[:, 2], 0.05, 0.07) * h.line((q[:, 2] * 9) % 1 - 0.5, 0.12) * 0.85)
    cap = step(q[:, 1] + 0.02 * jag, 0.150, 0.162) * step(q[:, 2], -0.08, -0.05)
    c = lay(c, EDGE, cap * 0.95)
    c = lay(c, SKIN * 0.62, h.line(q[:, 1] + 0.118 + 0.10 * np.abs(q[:, 0]), 0.008) * step(q[:, 2], 0.20, 0.23) * 0.8)  # the mouth falls off to both sides
    for s, sg in u.SIDES:
        far = np.linalg.norm(back(p) - WHERE[s][0], axis=1)
        c = lay(c, PLATE * 0.62, (1 - step(far, R * 1.35, R * 1.55)) * 0.9)
    return c


def bead_tex(p, n, a):
    i = np.minimum(np.floor(a[:, 0] * 11), 10)
    base = np.where((i % 3 == 0)[:, None], EDGE * 1.1, np.where((i % 3 == 1)[:, None], PLATE, SKIN * 0.97))
    f = (a[:, 0] * 11) % 1
    c = lay(base, np.clip(base * 1.22, 0, 1), step(n[:, 2], 0.45, 0.55) * 0.7)
    return lay(c, base * 0.55, np.maximum(1 - step(f, 0.06, 0.14), step(f, 0.86, 0.94)) * 0.9)


def leg_tex(p, n, a):
    t, y = a[:, 0], p[:, 2]
    c = u.toned(SKIN, n, h.noise(p, 3.5, 3), 1.08, 0.80, 0.5, 0.0)
    for place, wide in ((0.40, 0.050), (0.74, 0.030)):
        c = lay(c, JOINT, h.line(t - place, wide, 0.2) * 0.95)
    return lay(c, PLATE, step(t, 0.95, 0.965) * 0.8)


def claw_tex(p, n, a):
    return u.toned(PLATE * 0.9, n, h.noise(p, 6.0, 3), 1.35, 0.8, 0.4, -0.1)


def build(folder, paint):
    k.reset()
    rig = u.rigged(BONES)
    parts = []
    outer = (0, 0.03, 0.12, 0.25, 0.37, 0.445, 0.50, 0.60, 0.90)
    ends = (np.linspace(-1, 1, 14) + 0.14 * np.sin(np.linspace(-1, 1, 14) * np.pi)) / 2 + 0.5
    for i in range(5):
        parts += u.named("plates", u.ringed(rig, f"plate{i + 1}", plate(i), outer, ends, plate_tex, number=i, room=1.0, sharp=55))

    def under(q):  # the amber skin follows the plates above it
        phi = np.arctan2((q[:, 1] - C[1]) / RY, (q[:, 2] - C[2]) / RZ)
        place = np.clip((phi - MID[0]) / (MID[1] - MID[0]), 0, 4)
        return {f"plate{i + 1}": np.clip(1 - np.abs(place - i), 0, 1) for i in range(5)}
    phi, psi = np.meshgrid(np.radians(np.linspace(6, 174, 15)), np.linspace(-1.30, 1.30, 11), indexing="ij")
    sheet = on(phi.ravel(), psi.ravel() * (0.74 + 0.26 * np.clip(np.sin(phi.ravel()) * 1.9, 0, 1)), 1.035)
    f = [(r * 11 + c, r * 11 + c + 1, r * 11 + c + 12, r * 11 + c + 11) for r in range(14) for c in range(10)]
    parts += u.named("joint", d.made(rig, under, sheet, f, joint_tex, np.column_stack([(np.degrees(phi.ravel()) - 6) / 168, psi.ravel(), 0 * psi.ravel(), 0 * psi.ravel()]), sharp=180, room=0.6))
    b = ink.Blob(0.16)
    for j in range(9):
        g = math.radians(14 + 152 * j / 8)
        b.ell(C + V(0.05 * math.sin(g), 0.16 + RY * math.sin(g) * 0.44, RZ * math.cos(g) * 0.66), (0.60 - 0.08 * abs(j - 4) / 4, 0.24 + 0.20 * math.sin(g), 0.32))
    b.ell((0, 0.68, -0.05), (0.54, 0.16, 0.84))
    parts += u.named("belly", d.skinned(rig, b, 330, belly_tex, ((-0.9, 0.3, -1.2), (0.9, 1.6, 1.1)), lambda q: 0.35 * step(0.9 - q[:, 1], 0, 0.1), cell=0.05, room=0.6, weigh="body"))
    m_ = ink.Blob(0.07)
    m_.cone((0, 0.64, 0.66), 0.19, at(0, 0.04, -0.05), 0.20)
    m_.ell(at(0, 0.02, 0.04), (0.255, 0.205, 0.22), R=T)
    m_.ell(at(0, -0.06, 0.17), (0.19, 0.125, 0.12), R=T)
    for s in (-1, 1):
        m_.ell(at(s * 0.10, -0.155, 0.18), (0.055, 0.045, 0.06), k=0.03)
    head = d.skinned(rig, m_, 560, head_tex, ((-0.4, -0.05, 0.4), (0.4, 1.0, 1.5)), lambda q: 0.5 * step(q[:, 2], 1.0, 1.15), cell=0.024, room=1.8, weigh="head")
    holes = [d.spot(rig, "head", [head], at(x, -0.03, 0.6), T @ V(0, 0, -1), V(1, 0, 0), 0.019, 0.017, hexa("3A2A22")) for x in (0.05, -0.05)]
    eyes, _ = u.eyes(rig, H, T, EYE, R, LOOK, hexa("2E211C"), SKIN * 0.78, PLATE * 0.55, start=58, under=False, sides=14)
    parts += [*u.named("head", head, holes), *u.named("eyes", eyes)]
    places = sorted({0.0, 1.0, *((i + f_) / 11 for i in range(11) for f_ in (0.0, 0.24, 0.72))})
    fat = lambda t: 0.030 if (t * 11) % 1 < 0.03 or (t * 11) % 1 > 0.97 else 0.066 * (1 - 0.035 * int(t * 11)) * (1.0 if int(t * 11) % 2 else 0.86)
    for s, sg in u.SIDES:
        width = {t: fat(t) for t in places}
        parts += u.named("feelers", d.loft(rig, u.along(FEEL[s], [(f"feeler_{s}", 0), (f"tip_{s}", 0.5)], 0.08), FEEL[s], width, width, bead_tex, n=places, sec=d.ROUND(7), sharp=180, room=1.2, ends=(0.3, 0.3)))
    for key, q in LEG.items():
        sg = 1 if key.endswith("l") else -1
        line = [q[0], q[1], q[2], q[3] + V(0, 0.012, 0)]
        share = u.along(line, [(f"thigh{key}", 0), (f"shin{key}", 0.34)], 0.07)
        parts += u.named("legs", d.loft(rig, share, line, {0: 0.13, 0.33: 0.105, 0.42: 0.100, 0.66: 0.074, 0.74: 0.080, 1: 0.050}, {0: 0.13, 0.33: 0.105, 0.42: 0.100, 0.66: 0.074, 0.74: 0.080, 1: 0.050}, leg_tex, n=(0.1, 0.27, 0.37, 0.5, 0.66, 0.75, 0.88, 1), sec=d.ROUND(8), up=(0, 0, 1), sharp=70, room=0.9, ends=(0.1, 0.5)))
        for j in (-1, 1):
            g = q[3] + V(sg * 0.03 + j * 0.03, 0.004, 0.03)
            parts += u.named("claws", d.loft(rig, f"shin{key}", [g, g + V(sg * 0.02 + j * 0.02, 0, 0.065), g + V(sg * 0.03 + j * 0.03, -0.035, 0.100)], [0.038, 0.030, 0.008], [0.038, 0.030, 0.008], claw_tex, n=(0, 0.5, 1), sec=d.ROUND(6), sharp=80, room=0.8))
    d.finish(ID, folder, rig, parts, None, HEIGHT, paint)


LEGS = {key: ((f"thigh{key}", f"shin{key}"), (q[0], q[1], q[3]), V(1 if key.endswith("l") else -1, 0.9, 0)) for key, q in LEG.items()}
ABOUT = V(0, 0.66, -0.06)
up_t, up_m = u.stance("body", ABOUT, turn((X, -17)), (0, 0.10, -0.05), LEGS, {"1_l": ((0.10, 0.34, 0.16), np.eye(3))}, SIZE)
go_t, go_m = u.stance("body", ABOUT, turn((Z, 4), (X, 2)), (0, 0.03, 0.04), LEGS, {"1_l": (0.04, 0.13, 0.20), "3_l": (0.02, 0.13, 0.20), "2_r": (-0.04, 0.13, 0.20), "1_r": (0, 0, -0.12), "3_r": (0, 0, -0.10), "2_l": (0, 0, -0.12)}, SIZE)
fold = {}
for key_ in LEG:
    sg_ = 1 if key_.endswith("l") else -1
    fold.update({f"thigh{key_}": r_((Z, -sg_ * 40)), f"shin{key_}": r_((Z, -sg_ * 55))})
SHUT, STONE, DROP = (20, 7, 0, -7, -20), {}, -0.60
for i_ in range(5):  # every plate comes down until its rim lies on the ground
    q_, w_ = plate(i_)(*(g.ravel() for g in np.meshgrid(np.linspace(0, 0.9, 13), np.linspace(0, 1, 17))))
    STONE[f"plate{i_ + 1}"] = (0, -((q_ - hinge(i_)) @ rot(X, SHUT[i_]).T + hinge(i_))[:, 1].min() - DROP, (-0.10, -0.05, 0, 0.05, 0.10)[i_])
POSES = {
    "rest": {"head": r_((X, 2))},
    "curious": {**up_t, "plate1": r_((X, -24)), "plate2": r_((X, -7)), "plate5": r_((X, 6)), "head": r_((X, -16), (Z, 12), (Y, 8)), "feeler_l": r_((Z, 24), (Y, -14)), "feeler_r": r_((Z, -10), (Y, 20)), "tip_l": r_((Z, 26)), "tip_r": r_((Z, -18)), **u.shut(WHERE, -8)},
    "shy": {**fold, **{f"plate{i + 1}": r_((X, SHUT[i])) for i in range(5)}, "head": r_((X, 20)), "feeler_l": r_((Y, 70), (Z, -40)), "feeler_r": r_((Y, -70), (Z, 40)), "tip_l": r_((Y, 60)), "tip_r": r_((Y, -60)), **u.shut(WHERE, 40, 20)},
    "step": {**go_t, "plate2": r_((X, 3)), "plate4": r_((X, -4)), "head": r_((Y, -12)), "feeler_l": r_((Z, 14)), "feeler_r": r_((Z, -4), (Y, -16)), "tip_l": r_((Z, 10)), "tip_r": r_((Z, -8))},
}
MOVES = {"curious": {**up_m, **u.moved(SIZE, plate1=(0, 0.05, 0.02))}, "step": go_m,
         "shy": u.moved(SIZE, body=(0, DROP, 0), head=(0, 0.26, -0.55), **STONE)}


def rig_of(folder):
    shins = tuple(f"shin{key}" for key in LEG)
    d.write_rig(ID, folder, {b[0]: b[3] for b in BONES}, POSES, MOVES, u.shut(WHERE, 112), shins, on={"shy": tuple(f"plate{i}" for i in range(1, 6))})


if __name__ == "__main__":
    u.run(ID, build, rig_of, (0, 0.80, 0.05), 1.55, (0, 0.5, 0.9, 0.6, 30, 10))
