"""Hero piece Breezlo (common), after docs/konzept-art/breezlo.png. Shapes and places from tools/concept/species/breezlo.py, see hero_drawn.py for the words.

A flyer that weighs nothing: twelve stiff feathered quills spring from a knob, below hangs on a stalk a small hollow seed of a body with four
hooked feet. Every quill has its own bone at the knob, so the umbrella opens and shuts. Shy: it shuts downwards over the body like a tent.
Curious: it tips the wide umbrella back like a hat and reaches out with one hook. Ground (y = 0) is the lowest hook; it floats 0.45 above the sand.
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
ID, HEIGHT = "breezlo", 1.8
VANE, BODY, HOOK, TIP = (hexa(c) for c in ("E6D8BF", "9E5843", "5B3A35", "F26A2A"))
B, K = V(0, 0.56, 0), V(0, 1.27, -0.10)
STALK = [B + V(0, 0.40, -0.09), B + V(0.01, 0.56, -0.11), ink.lerp(B, K, 0.86), K]
EYE, R, LOOK = (0.222, 0.090, 0.130), 0.070, (0.80, -0.02, 0.60)
WHERE = {s: (B + V(EYE[0] * sg, *EYE[1:]), unit(V(LOOK[0] * sg, *LOOK[1:]))) for s, sg in u.SIDES}
_rng = np.random.default_rng(10)
QUILLS = []  # (angle, out, across, points of the shaft)
for i_ in range(12):
    t_ = math.radians(30 * i_ + 15 + _rng.uniform(-2, 2))
    o_, q_ = V(math.sin(t_), 0, math.cos(t_)), V(math.cos(t_), 0, -math.sin(t_))
    L_ = _rng.uniform(0.97, 1.04)
    G_ = 1.22 - 0.42 * abs(math.sin(t_))
    QUILLS.append((t_, o_, q_, [K + V(0, 0.01, 0), K + o_ * 0.24 * L_ + V(0, 0.13 * G_, 0), K + o_ * 0.52 * L_ + V(0, 0.25 * G_, 0), K + o_ * (0.80 - 0.10 * (G_ - 1)) * L_ + V(0, 0.42 * G_, 0)]))
LEG = {}
for s_, sg_ in u.SIDES:
    for i_, z_ in enumerate((0.10, -0.13)):
        d_ = V(sg_ * (0.30 - 0.03 * i_), 0, 0.22 if i_ == 0 else -0.20)
        LEG[f"{'front' if i_ == 0 else 'hind'}_{s_}"] = [B + V(sg_ * 0.13, -0.11, z_), B + V(sg_ * 0.24, -0.13, z_ * 1.3) + d_ * 0.35, B + V(sg_ * 0.25, -0.34, z_ * 1.2) + d_ * 0.55, B + V(sg_ * 0.17, -0.48, z_) + d_ * 0.62,
                                                          B + V(sg_ * 0.12, -0.55, z_) + d_ * 0.80, B + V(sg_ * 0.15, -0.47, z_) + d_ * 1.10]
BONES = [
    ("body", None, B, "hollow seed, hangs on the stalk"),
    ("stalk", "body", STALK[0], "swings; the body swings later than the umbrella"),
    *((f"quill{i + 1}", "stalk", K, f"quill {i + 1} of 12, counted from the front to its left") for i in range(12)),
    ("lid_l", "body", WHERE["l"][0], "blink"), ("lid_r", "body", WHERE["r"][0], "blink"),
]
for key_, q_ in LEG.items():
    BONES += [(f"leg_{key_}", "body", q_[0], "hooked leg"), (f"hook_{key_}", f"leg_{key_}", q_[1] + (q_[2] - q_[1]) * 0.15, "knee and hook, grips first")]


def vane_tex(p, n, a):
    v, x, low, number = a.T
    x = np.abs(x * 2 - 1)
    comb = (v * 12 + 0.55 * x) % 1
    c = np.tile(VANE, (len(p), 1)) * (0.95 + 0.09 * (np.sin(number * 5.3) * 0.5 + 0.5))[:, None]
    c = lay(c, VANE * (0.80, 0.77, 0.78), step(0.34 - v, 0, 0.05) * 0.6)
    tip = step(v - 0.62 + 0.12 * x + 0.02 * np.cos(x * 9), -0.006, 0.006)
    c = lay(c, TIP, tip)
    c = lay(c, hexa("FFA45C"), tip * step(v + 0.10 * x, 0.90, 0.915) * 0.8)
    line_ = h.line(comb - 0.95, 0.055) * step(x, 0.12, 0.2)
    c = lay(c, c * (0.56, 0.47, 0.45), line_ * 0.75)
    return lay(c, c * 0.80, low * 0.8)


def shaft_tex(p, n, a):
    c = u.toned(HOOK, n, 0, 1.25, 0.85, 0.5, -0.3)
    return lay(c, TIP, step(a[:, 0], 0.90, 0.915))


def stalk_tex(p, n, a):
    c = u.toned(VANE, n, h.noise(p, 5, 3), 1.04, 0.84, 0.3, -0.1)
    return lay(c, HOOK, step(a[:, 0], 0.93, 0.95))


def body_tex(p, n, a):
    q = back(p) - B
    soft, jag = h.noise(p, 3.0, 4), h.noise(p, 10.0, 6)
    ang = np.arctan2(q[:, 0], -(q[:, 2] + 0.05))
    c = u.toned(BODY * (0.90, 0.92, 0.94), n, soft, 1.15, 0.78, 0.40, -0.10)
    rib = h.line((ang * 2.55 + 0.5) % 1 - 0.5, 0.075, 0.35)
    c = lay(c, HOOK, rib * (1 - step(np.abs(ang), 2.2, 2.4)) * step(q[:, 1], -0.06, -0.03) * 0.85)
    c = lay(c, VANE, step(q[:, 1] - 0.33 - 0.05 * np.cos(ang * 16), -0.006, 0.006))
    under = step(-q[:, 1] - 0.085 + 0.02 * jag, -0.005, 0.005) * step(q[:, 2], -0.26, -0.24)
    c = lay(c, u.toned(VANE, n, soft, 1.04, 0.84, 0.4, 0.5), under)
    c = lay(c, HOOK, h.line(q[:, 1] + 0.072 + 0.08 * np.abs(q[:, 0]) * 2, 0.006) * step(q[:, 2], 0.22, 0.26) * 0.7)  # the mouth falls off to both sides
    for s, sg in u.SIDES:
        far = np.linalg.norm(back(p) - WHERE[s][0], axis=1)
        c = lay(c, HOOK * 0.7, (1 - step(far, R * 1.25, R * 1.42)) * 0.9)
    return c


def leg_tex(p, n, a):
    c = u.toned(HOOK * 1.1, n, h.noise(p, 4, 3), 1.35, 0.8, 0.4, -0.1)
    return lay(c, u.toned(BODY * 0.90, n, h.noise(p, 4, 3), 1.15, 0.8, 0.4, -0.1), 1 - step(a[:, 0], 0.27, 0.29))


def vane(i):
    _, _, across, prof = QUILLS[i]
    cen = ink.spline(prof, 30)
    way = unit(cen[29] - cen[9])

    def fn(x, v):
        x = x * 2 - 1
        k_ = (0.30 + 0.70 * v) * 29
        j = np.clip(k_.astype(int), 0, 28)
        c = ink.lerp(cen[j], cen[j + 1], (k_ - j)[:, None])
        w = (0.020 + 0.185 * v**0.85) * (1 - 0.55 * ink.smooth(0.80, 1.0, v)) * (1 - 0.06 * np.abs(x))
        return c + across * (x * w)[:, None] + (way * 0.50 + V(0, 0.10, 0)) * (np.abs(x) * w)[:, None]
    return fn


def build(folder, paint):
    k.reset()
    rig = u.rigged(BONES)
    parts = u.named("stalk", d.loft(rig, "stalk", [*STALK, K + V(0, 0.03, 0)], [0.055, 0.028, 0.022, 0.055, 0.030], [0.055, 0.028, 0.022, 0.055, 0.030], stalk_tex, n=7, sec=d.ROUND(8), up=(0, 0, 1), sharp=180))
    rows = (0, 0.28, 0.52, 0.72, 0.84, 0.92, 0.97, 1)
    for i, (_, _, across, prof) in enumerate(QUILLS):
        fat = {0: 0.020, 0.5: 0.015, 0.88: 0.012, 0.935: 0.027, 0.985: 0.022, 1: 0.006}
        parts += u.named("quills", d.loft(rig, f"quill{i + 1}", prof, fat, fat, shaft_tex, n=(0, 0.45, 0.90, 0.945, 0.985, 1), sec=d.ROUND(5), sharp=180, room=0.9))
        skin = u.grid(vane(i), rows, 5)
        skin[1::2, [0, -1]] += (skin[1::2, [1, -2]] - skin[1::2, [0, -1]]) * 0.16  # barbs of uneven length
        parts += u.named("vanes", d.plate(rig, f"quill{i + 1}", skin, 0.011, vane_tex, number=i, sharp=60, room=0.8))
    b = ink.Blob(0.08)
    b.chain([B + V(0, 0.46, -0.10), B + V(0, 0.31, -0.09), B + V(0, 0.20, -0.07)], [0.040, 0.115, 0.160], k=0.05)
    b.cone(B + V(0, 0.20, -0.07), 0.160, B + V(0, 0.02, 0.0), 0.200, k=0.05)
    b.ell(B + V(0, -0.02, -0.07), (0.20, 0.18, 0.20))
    b.cone(B + V(0, 0.01, 0.12), 0.145, B + V(0, -0.045, 0.33), 0.078)
    for s in (-1, 1):
        b.ell(B + V(s * 0.190, 0.080, 0.10), 0.088, k=0.05)
    b.cone(B + V(0, -0.02, -0.22), 0.080, B + V(0, 0.00, -0.385), 0.028, k=0.07)
    body = d.skinned(rig, b, 900, body_tex, ((-0.5, 0.2, -0.6), (0.5, 1.15, 0.6)), lambda q: 0.5 * (1 - step(np.linalg.norm(np.column_stack([np.abs(q[:, 0]), q[:, 1:]]) - WHERE["l"][0], axis=1), 0.1, 0.16)), cell=0.02, room=1.8, weigh="body")
    holes = [d.spot(rig, "body", [body], B + V(x, -0.030, 0.8), (0, 0, -1), (1, 0, 0), 0.016, 0.015, hexa("24130F")) for x in (0.032, -0.032)]
    eyes, _ = u.eyes(rig, B, np.eye(3), EYE, R, LOOK, hexa("3A1E16"), BODY * 0.85, HOOK * 0.6, start=52, under=False, sides=16, bone="body")
    parts += [*u.named("body", body, holes), *u.named("eyes", eyes)]
    for key, q in LEG.items():
        sg = 1 if key.endswith("l") else -1
        fat = [0.046, 0.036, 0.030, 0.034, 0.028, 0.006]
        parts += u.named("legs", d.loft(rig, u.along(q, [(f"leg_{key}", 0), (f"hook_{key}", 0.23)], 0.06), q, fat, fat, leg_tex, n=(0, 0.14, 0.24, 0.34, 0.48, 0.60, 0.70, 0.78, 0.86, 0.93, 1), sec=d.ROUND(7), up=(0, 0, 1), sharp=180))
        g = q[3]
        parts += u.named("legs", d.loft(rig, f"hook_{key}", [g, g + V(-sg * 0.05, -0.04, -0.03), g + V(-sg * 0.09, 0.01, -0.05)], [0.026, 0.020, 0.005], [0.026, 0.020, 0.005], leg_tex, n=(0.28, 0.6, 1), sec=d.ROUND(6), sharp=180))
    d.finish(ID, folder, rig, parts, None, HEIGHT, paint)


def umbrella(of):
    """of(out of the quill, number) -> degrees the quill turns down (positive) at the knob."""
    return {f"quill{i + 1}": r_((tuple(across), of(out, i))) for i, (_, out, across, _) in enumerate(QUILLS)}


POSES = {
    "rest": {"body": r_((X, 2)), "stalk": r_((Z, 2))},
    "curious": {"body": r_((Z, -9), (X, -6), (Y, 10)), "stalk": r_((Z, 15), (X, -16)), **umbrella(lambda out, i: 15 - 12 * max(out[2], 0)), "leg_front_l": r_((Y, -25), (Z, 52)), "hook_front_l": r_((Z, 46), (X, -18)),
                "leg_front_r": r_((Z, -6)), "leg_hind_l": r_((Z, 10)), "leg_hind_r": r_((Z, -10)), **u.shut(WHERE, -10)},
    "shy": {"body": r_((X, 14), (Y, -12)), "stalk": r_((X, -10)), **umbrella(lambda out, i: (83 if i % 2 else 76) - (12 if out[2] > 0.9 else 0)),
            **{f"leg_{key}": r_((Z, (-12 if key.endswith("l") else 12))) for key in LEG}, **{f"hook_{key}": r_((Z, (-14 if key.endswith("l") else 14))) for key in LEG}, **u.shut(WHERE, 24, 22)},
    "step": {"body": r_((X, 16)), "stalk": r_((X, -6), (Z, -5)), **umbrella(lambda out, i: -26 + 6 * out[2]), **{f"leg_{key}": r_((X, 24), (Z, (-14 if key.endswith("l") else 14))) for key in LEG},
             **{f"hook_{key}": r_((X, 30 if "hind" in key else 18)) for key in LEG}},
}


def rig_of(folder):
    d.write_rig(ID, folder, {b[0]: b[3] for b in BONES}, POSES, {}, u.shut(WHERE, 106), tuple(f"hook_{key}" for key in LEG))


if __name__ == "__main__":
    u.run(ID, build, rig_of, (0, 0.92, -0.05), 1.5, (0, 0.66, 0.15, 0.42, 30, 6))
