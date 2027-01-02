"""Hero piece Fennip (rare), after docs/konzept-art/fennip.png. Shapes and places from tools/concept/species/fennip.py, see hero_drawn.py for the words.

A light desert hopper that stands upright on its toes: two ear sails of three folds, larger than its trunk, red inside with dark veins, each
turning on its own. Legs folded in a Z, long feet with hair soles, tiny paws, thin tail with a tassel. Every ear has a base, a tip and two rims:
curious, both open to the front; shy, the rims roll in to tubes and the ears lie back.
"""
import math
import sys
import types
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
ID, HEIGHT, SIZE = "fennip", 2.2, 0.8737
FUR, BELLY, DARK, EAR = (hexa(c) for c in ("D9B27C", "EAD5B4", "5A3B30", "B2463A"))
ABOUT = V(0, 0.80, -0.12)
H, T = V(0, 1.45, 0.27), rot(Y, -4) @ rot(X, 3)
at = lambda x, y, z: H + T @ V(x, y, z)
EYE, R, LOOK = (0.185, 0.055, 0.125), 0.076, (0.80, 0.14, 0.58)
WHERE = {s: (at(EYE[0] * sg, *EYE[1:]), unit(T @ unit(V(LOOK[0] * sg, *LOOK[1:])))) for s, sg in u.SIDES}
TAIL = [V(0, 0.74, -0.44), V(0.02, 0.42, -0.90), V(0.12, 0.14, -1.36), V(0.46, 0.09, -1.72), V(0.80, 0.28, -1.74), V(0.98, 0.66, -1.58)]
LEG = {s: [V(sg * 0.20, 0.84, -0.14), V(sg * 0.415, 0.72, 0.26), V(sg * 0.37, 0.39, -0.33), V(sg * 0.33, 0.055, 0.25)] for s, sg in u.SIDES}
ARM = {s: [V(sg * 0.19, 1.13, 0.13), V(sg * 0.285, 0.95, 0.20), V(sg * 0.17, 0.93, 0.40)] for s, sg in u.SIDES}
FOOT = {s: unit((q[3] - q[2]) * V(1, 0, 1)) for s, q in LEG.items()}


def sail(s):
    """(points of the ear sail over (across, along), root, axis, across, open side)"""
    sg = 1 if s == "l" else -1
    way, face, long = (V(0.50, 1.0, -0.08), V(-0.10, 0.10, 1.0), 1.06) if sg > 0 else (V(-0.66, 1.0, -0.12), V(-0.80, 0.05, 0.46), 1.00)
    a = T @ unit(way)
    e = unit(np.cross(a, T @ face))
    n, root = np.cross(e, a), at(sg * 0.125, 0.145, -0.075)

    def fn(x, v):
        x = x * 2 - 1
        w = 0.315 * np.sin(np.pi * np.clip(0.055 + 0.925 * v**0.82, 0, 1)) ** 0.72
        if sg < 0:  # an old nick in the rim
            w = np.where(x * sg < 0, w * (1 - 0.30 * np.exp(-(((v - 0.66) / 0.035) ** 2)) * ink.smooth(0.55, 0.95, np.abs(x))), w)
        cup = ink.lerp(1.25, 0.42, ink.smooth(0.0, 0.38, v)) * x * x * w
        fold = 0.046 * np.cos(3 * np.pi * x) * ink.smooth(0.06, 0.30, v) * (1 - 0.55 * v)
        roll = 0.030 * ink.smooth(0.82, 1.0, np.abs(x)) * ink.smooth(0.2, 0.5, v)
        return root + a * (v * long)[:, None] + e * (x * w * (1 - 0.06 * np.abs(x)) + 0.05 * sg * v**2)[:, None] + n * (cup + fold - roll - 0.17 * v**2.2)[:, None]
    return fn, root, a, e, n


SAIL = {s: sail(s) for s in "lr"}
spot_of = lambda s, x, v: SAIL[s][0](A([x]), A([v]))[0]
BONES = [
    ("body", None, ABOUT, "light trunk, leans and bobs"), ("chest", "body", V(0, 0.99, -0.02), "upper half of the trunk"),
    ("head", "chest", V(0, 1.34, 0.20), "turns and tilts"),
    ("lid_l", "head", WHERE["l"][0], "blink"), ("lid_r", "head", WHERE["r"][0], "blink"),
]
for s_ in "lr":
    BONES += [(f"ear_{s_}", "head", SAIL[s_][1], "ear sail, turns on its own"), (f"eartip_{s_}", f"ear_{s_}", spot_of(s_, 0.5, 0.52), "upper half of the sail, sways later"),
              (f"rimin_{s_}", f"ear_{s_}", spot_of(s_, 0.32 if s_ == "l" else 0.68, 0.40), "fold of the sail on the side of the head, rolls in"),
              (f"rimout_{s_}", f"ear_{s_}", spot_of(s_, 0.68 if s_ == "l" else 0.32, 0.40), "outer fold of the sail, rolls in"),
              (f"arm_{s_}", "chest", ARM[s_][0], "tiny front paw"), (f"paw_{s_}", f"arm_{s_}", ARM[s_][1], "elbow and paw"),
              (f"thigh_{s_}", "body", LEG[s_][0], "jumping leg, thigh"), (f"shin_{s_}", f"thigh_{s_}", LEG[s_][1], "knee, thin shin"), (f"foot_{s_}", f"shin_{s_}", LEG[s_][2], "long foot"),
              (f"toes_{s_}", f"foot_{s_}", LEG[s_][3], "toes, the only part on the sand")]
TAILS = [("tail1", 0), ("tail2", 0.24), ("tail3", 0.48), ("tail4", 0.72)]
for i_, (name_, t_) in enumerate(TAILS):
    BONES.append((name_, TAILS[i_ - 1][0] if i_ else "body", ink.spline(TAIL, 101)[int(t_ * 100)], "thin tail with its tassel, balances"))


def seg(p, a, b):
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1), t


def near(table, soft):
    """Weights by the nearest stretches: table = {bone: (a, b, radius)}."""
    def share(q):
        far = np.stack([seg(q, a, b)[0] - r for a, b, r in table.values()], axis=1)
        w = np.exp(-(far - far.min(axis=1, keepdims=True)) / soft)
        w[w < 0.04] = 0
        w /= w.sum(axis=1, keepdims=True)
        return {bone: w[:, i] for i, bone in enumerate(table)}
    return share


def halves(one):
    """Weights of a mirrored pair: one(side) -> weights for that side."""
    def share(q):
        out = {}
        for s, sg in u.SIDES:
            out.update({bone: w * ((q[:, 0] >= 0) == (sg > 0)) for bone, w in one(s)(q).items()})
        return out
    return share


leg_share = lambda s: near({f"thigh_{s}": (LEG[s][0], LEG[s][1], 0.14), f"shin_{s}": (LEG[s][1], LEG[s][2], 0.06), f"foot_{s}": (LEG[s][2], LEG[s][3], 0.05), f"toes_{s}": (LEG[s][3], LEG[s][3] + FOOT[s] * 0.2, 0.05)}, 0.030)
arm_share = lambda s: near({f"arm_{s}": (ARM[s][0], ARM[s][1], 0.06), f"paw_{s}": (ARM[s][1], ARM[s][2] + V(0, 0, 0.08), 0.04)}, 0.025)


# Paint -------------------------------------------------------------------------------------------------------------------------


def furry(p, n, base, along=(1, 0.32, 1), freq=16):
    c = u.toned(base, n, h.noise(p, 2.8, 4), 1.13, 0.80, 0.50, -0.15)
    hair = h.noise(back(p) * A(along) * freq, 1, 21, 2)
    c = lay(c, A(base) * (0.78, 0.74, 0.70), step(hair, 0.44, 0.56) * 0.40)
    return lay(c, np.clip(A(base) * 1.16, 0, 1), step(-hair, 0.46, 0.58) * 0.35)


def trunk_tex(p, n, a):
    q = back(p)
    jag = h.noise(p, 9.0, 7, 2)
    belly = np.maximum(step(q[:, 2] - 0.075 - 0.035 * jag - 0.32 * np.abs(q[:, 0]), -0.006, 0.006), step(0.62 + 0.03 * jag - q[:, 1], -0.006, 0.006))
    return lay(furry(p, n, FUR), furry(p, n, BELLY), belly)


def head_tex(p, n, a):
    w = back(p)
    q = (w - H) @ T
    jag = h.noise(p, 11.0, 7, 2)
    c = furry(p, n, FUR * 1.02, (1, 1, 0.35), 15)
    low = -0.075 + 0.02 * jag - 0.10 * ink.smooth(0.18, 0.40, q[:, 2]) - q[:, 1]
    c = lay(c, furry(p, n, BELLY, (1, 1, 0.35), 15), step(low, -0.005, 0.005) * step(q[:, 2], -0.13, -0.11))
    c = lay(c, DARK, step(0.018 * ink.smooth(-0.04, 0.06, q[:, 2]) - np.abs(q[:, 0]), -0.003, 0.003) * step(q[:, 1], 0.05, 0.06) * (1 - step(q[:, 2], 0.16, 0.18)) * step(q[:, 2], -0.05, -0.03))
    c = lay(c, FUR * 0.70, step(q[:, 2] - 0.29 - 0.02 * jag, 0, 0.05) * step(q[:, 1] + 0.10, -0.01, 0.02) * 0.45)
    c = lay(c, DARK * 1.2, h.line(q[:, 1] + 0.135 + 0.25 * np.abs(q[:, 0]), 0.006) * step(q[:, 2], 0.33, 0.35) * 0.8)  # the mouth falls off to both sides
    for s, sg in u.SIDES:
        far = np.linalg.norm(w - WHERE[s][0], axis=1)
        c = lay(c, BELLY * 1.02, (1 - step(far, R * 1.58, R * 1.75)) * 0.75)
        c = lay(c, DARK * 0.75, (1 - step(far, R * 1.22, R * 1.36)) * 0.95)
    return c


def leg_tex(p, n, a):
    w = back(p)
    q = np.column_stack([np.abs(w[:, 0]), w[:, 1:]])
    jag = h.noise(p, 11.0, 7, 2)
    hip, knee, ank, toe = LEG["l"]
    c = furry(p, n, FUR)
    d1, t1 = seg(q, knee, ank)
    d2, t2 = seg(q, ank, toe + unit(toe - ank) * 0.3)
    c = lay(c, furry(p, n, BELLY), step(0.095 - d1, -0.004, 0.004) * step(t1 - 0.30 - 0.10 * jag, -0.02, 0.02))
    return lay(c, u.toned(DARK, n, h.noise(p, 4, 4), 1.35, 0.8, 0.45, -0.1), step(0.074 + 0.012 * jag - d2, -0.003, 0.003))


def arm_tex(p, n, a):
    w = back(p)
    q = np.column_stack([np.abs(w[:, 0]), w[:, 1:]])
    return lay(furry(p, n, FUR), u.toned(DARK, n, 0, 1.3, 0.8, 0.4, -0.1), step(0.085 - np.linalg.norm(q - ARM["l"][2] - V(0, -0.03, 0.05), axis=1), -0.004, 0.004))


def ear_tex(p, n, a):
    v, x, inside, number = a.T
    x = x * 2 - 1
    ax = np.abs(x)
    jag = h.noise(p, 8.0, 7, 2)
    c = furry(p, n, FUR, (1, 0.3, 1), 13)
    c = lay(c, BELLY, h.line(ax - 0.36, 0.022) * step(v, 0.10, 0.16) * (1 - step(v, 0.80, 0.86)) * 0.9)  # the folds show on the back
    red = np.tile(EAR, (len(p), 1))
    red = lay(red, EAR * (1.20, 1.45, 1.35), step(np.cos(3 * np.pi * x) + 0.3 * jag, 0.25, 0.45) * 0.45)
    red = lay(red, EAR * (0.70, 0.62, 0.66), (1 - step(v, 0.16, 0.34)) * 0.8)
    vein = np.maximum(h.line(x, 0.024 * (1.5 - v.mean())), h.line(ax - 0.36 - 0.12 * v, 0.017))
    twig = h.line((v * 6.5 - ax * 1.7) % 1 - 0.5, 0.045) * step(ax, 0.02, 0.05) * (1 - step(ax, 0.72, 0.80)) * step(v, 0.13, 0.16)
    red = lay(red, DARK * (1.15, 0.85, 0.85), np.maximum(vein, twig * 0.85) * (1 - step(v, 0.90, 0.94)))
    rim = np.maximum.reduce([step(ax - 0.85 + 0.03 * np.sin(v * 40), -0.01, 0.01), 1 - step(v, 0.07, 0.10), step(v, 0.970, 0.978)])
    c = lay(c, lay(red, BELLY, rim), step(inside, 0.45, 0.55))
    return lay(c, DARK, step(v - 0.935 + 0.03 * np.cos(x * 3), -0.005, 0.005))


def tail_tex(p, n, a):
    c = lay(furry(p, n, FUR), BELLY, step(-n[:, 2], 0.35, 0.5) * 0.9)
    return lay(c, BELLY, step(a[:, 0], 0.77, 0.81))


def solid(color, tip=None):
    def tex(p, n, a):
        c = u.toned(color, n, 0, 1.10, 0.82, 0.45, -0.1)
        return lay(c, tip, step(a[:, 0], 0.62, 0.70)) if tip is not None else c
    return tex


hairsole, cream, creamtip, black_, brown = solid(hexa("B08D70")), solid(BELLY), solid(BELLY * 1.03, FUR * 0.95), solid(DARK), solid(DARK * 1.05)


# Parts -------------------------------------------------------------------------------------------------------------------------

FLAT = [(1, 0), (0, 0.8), (-1, 0), (0, -0.5)]


def blade(rig, bone, line, wide, thick, up, tex, room=0.7):
    return d.loft(rig, bone, line, [wide * 0.6, wide, 0.003], [thick, thick, 0.002], tex, n=(0, 0.5, 1), sec=FLAT, up=up, sharp=30, room=room, ends=(0.1, 0.1))


def tufts(rig, skin, bone, count, keep, flow, long, wide, lift, seed, tex):
    """Layered tufts on a finished skin, spread as in the drawing."""
    mesh = types.SimpleNamespace(v=back(skin["v"]), f=skin["f"], n=back(skin["n"]))
    p, n = ink.spread(mesh, count, lambda q: keep(q) * 1.0, seed=seed)
    rng, out = np.random.default_rng(seed), []
    for o, m_ in zip(p, n):
        g = unit(unit(A(flow, float) - m_ * (A(flow, float) @ m_) * 0.9) + 0.12 * rng.normal(size=3))
        size = long * rng.uniform(0.8, 1.2)
        way = unit(g + m_ * lift)
        o = o - m_ * wide * 0.4
        out.append(blade(rig, bone, [o, o + way * size * 0.5, o + way * size * 0.72 + g * size * 0.28 - m_ * size * lift * 0.25], wide, wide * 0.28, m_, tex))
    return out


def leg_form():
    hip, knee, ank, toe = LEG["l"]
    mid, ft = ink.lerp(hip, knee, 0.55), FOOT["l"]
    b = ink.Blob(0.045).cone(hip, 0.205, mid, 0.165).cone(mid, 0.165, knee, 0.095)
    b.cone(knee, 0.085, ank, 0.046, k=0.03).ell(ank, 0.062, k=0.03).cone(ank, 0.050, toe, 0.052, k=0.025)
    side = np.cross(V(0, 1, 0), ft)
    tips = [toe + ft * (0.20 - 0.03 * abs(j)) + side * j * 0.075 + V(0, -0.02, 0) for j in (-1, 0, 1)]
    for j, tip in zip((-1, 0, 1), tips):
        b.cone(toe + side * j * 0.02, 0.040, tip, 0.032, k=0.02)
    b.ground()
    return b, tips


def build(folder, paint):
    k.reset()
    rig = u.rigged(BONES)
    pair = lambda b: lambda q: b.d(np.column_stack([np.abs(q[:, 0]), q[:, 1:]]))
    b = ink.Blob(0.13)
    b.ell((0, 0.86, -0.12), (0.29, 0.31, 0.35)).ell((0, 1.07, 0.06), (0.225, 0.25, 0.25))
    b.cone((0, 1.17, 0.12), 0.165, (0, 1.34, 0.22), 0.13)
    up_ = lambda q: step(q[:, 1] + 0.25 * q[:, 2], 0.86, 1.10)
    trunk = d.skinned(rig, b, 700, trunk_tex, ((-0.5, 0.4, -0.7), (0.5, 1.6, 0.6)), lambda q: 0 * q[:, 0], cell=0.032, weigh=lambda q: {"body": 1 - up_(q), "chest": up_(q)})
    m_ = ink.Blob(0.07)
    m_.ell(at(0, 0, 0), (0.225, 0.205, 0.245), R=T)
    m_.cone(at(0, -0.045, 0.14), 0.135, at(0, -0.105, 0.385), 0.062)
    for s in (-1, 1):
        m_.ell(at(s * 0.125, -0.085, 0.12), (0.10, 0.085, 0.12), R=T).ell(at(s * 0.17, 0.075, 0.10), (0.075, 0.06, 0.09), R=T, k=0.04)
    head = d.skinned(rig, m_, 900, head_tex, ((-0.5, 1.1, -0.2), (0.5, 1.8, 0.9)), lambda q: 0.45 * step(q[:, 2], 0.3, 0.42), cell=0.022, even=False, weigh="head", room=1.8)
    nose = u.ball(rig, "head", at(0, -0.095, 0.425), (0.048, 0.038, 0.036), black_, 6, 9, T)
    eyes, _ = u.eyes(rig, H, T, EYE, R, LOOK, hexa("3A2018"), FUR * 0.92, DARK * 0.9, start=50, under=False, sides=20)
    parts = [*u.named("trunk", trunk), *u.named("head", head, nose), *u.named("eyes", eyes)]
    parts += u.named("ruff", tufts(rig, trunk, "chest", 30, lambda q: (q[:, 2] > 0.12) & (q[:, 1] > 0.94) & (q[:, 1] < 1.24), V(0, -1, 0.15), 0.15, 0.040, 0.32, 2, cream))
    for s, sg in u.SIDES:
        parts += u.named("ruff", tufts(rig, head, "head", 5, lambda q: ((q - at(sg * 0.20, -0.09, 0.02)) ** 2).sum(1) < 0.016, T @ V(sg * 0.8, -0.5, -0.5), 0.13, 0.038, 0.30, 6 + sg, cream))
        for j in range(3):
            o, way, long = at(sg * 0.085, -0.065 - 0.014 * j, 0.31 - 0.02 * j), T @ unit(V(sg, 0.34 - 0.24 * j, 0.10 - 0.16 * j)), 0.27 - 0.03 * abs(j - 1)
            parts += u.named("whiskers", d.loft(rig, "head", [o, o + way * long * 0.5 + V(0, 0.01, 0), o + way * long + V(0, -0.03, 0)], [0.0065, 0.005, 0.002], [0.0065, 0.005, 0.002], black_, n=3, sec=d.ROUND(3), sharp=180, room=0.3))
        # ear sail: base, tip and the two rims share the weight by place on the sail
        rows, cols = A((0, 0.06, 0.14, 0.24, 0.36, 0.48, 0.60, 0.66, 0.72, 0.84, 0.93, 1)), np.linspace(0, 1, 13)
        g = u.grid(SAIL[s][0], rows, cols)
        v, x = (np.tile(q.ravel(), 2) for q in np.meshgrid(rows, cols * 2 - 1, indexing="ij"))
        inner = -x if sg > 0 else x  # > 0 on the side of the head
        rim = lambda e: step(e, 0.18, 0.62) * step(v, 0.02, 0.20)
        tip = step(v, 0.36, 0.72)
        keep = 1 - rim(inner) - rim(-inner)
        weights = {f"ear_{s}": keep * (1 - tip), f"eartip_{s}": keep * tip, f"rimin_{s}": rim(inner), f"rimout_{s}": rim(-inner)}
        parts += u.named("ears", d.plate(rig, lambda q: weights, g, 0.014, ear_tex, sharp=70, room=1.15))
    form, tips = leg_form()
    legs = d.skinned(rig, pair(form), 1340, leg_tex, ((-0.8, -0.05, -0.6), (0.8, 1.2, 0.7)), lambda q: 0.30 * step(0.62 - q[:, 1], 0, 0.1) + 0.40 * step(0.14 - q[:, 1], 0, 0.06), cell=0.022, soft=0.05, weigh=halves(leg_share))
    parts += u.named("legs", legs)
    arm = ink.Blob(0.03).cone(ARM["l"][0], 0.075, ARM["l"][1], 0.052).cone(ARM["l"][1], 0.05, ARM["l"][2], 0.036).ell(ARM["l"][2] + V(0, -0.01, 0.03), (0.042, 0.032, 0.05))
    for j in (-1, 0, 1):
        arm.cone(ARM["l"][2] + V(j * 0.022, -0.015, 0.05), 0.018, ARM["l"][2] + V(j * 0.036, -0.075, 0.10), 0.013, k=0.012)
    parts += u.named("arms", d.skinned(rig, pair(arm), 520, arm_tex, ((-0.5, 0.7, -0.05), (0.5, 1.3, 0.65)), lambda q: 0.6 * step(q[:, 2], 0.32, 0.42), cell=0.012, soft=0.04, weigh=halves(arm_share), room=1.0))
    rng = np.random.default_rng(11)
    for s, sg in u.SIDES:
        hip, knee, ank, toe = LEG[s]
        ft = FOOT[s]
        for tip in tips:
            o = tip * (sg, 1, 1) + ft * 0.012
            parts += u.named("claws", d.loft(rig, f"toes_{s}", [o, o + ft * 0.04 + V(0, -0.003, 0), o + ft * 0.078 + V(0, -0.016, 0)], [0.021, 0.016, 0.004], [0.021, 0.016, 0.004], cream, n=3, sec=d.ROUND(6), sharp=180, room=0.5))
        ax = unit(toe - ank)
        side = unit(np.cross(V(0, 1, 0), ax))
        down = unit(V(0, -1, 0) - ax * (V(0, -1, 0) @ ax))
        for f in np.linspace(0.20, 1.14, 6):  # hair soles: a fringe along both sides of the foot
            o = ink.lerp(ank, toe, f) if f <= 1 else toe + ft * (f - 1)
            for j in (-1, 1):
                g = unit(side * j * 0.45 + down * 0.55 - ax * 0.80 + rng.normal(size=3) * 0.12) if f < 0.86 else unit(side * j + V(0, -0.15, 0) - ft * 0.3)
                long = 0.135 * rng.uniform(0.75, 1.25)
                end = o + g * long
                end[1] = max(end[1], 0.012)
                parts += u.named("soles", blade(rig, f"foot_{s}" if f < 0.9 else f"toes_{s}", [o + side * j * 0.03, o + side * j * 0.012 + g * long * 0.55, end], 0.046, 0.011, ax, hairsole))
    share = u.along(TAIL, TAILS, 0.07)
    parts += u.named("tail", d.loft(rig, share, TAIL, [0.060, 0.040, 0.030, 0.026, 0.024, 0.020], [0.060, 0.040, 0.030, 0.026, 0.024, 0.020], tail_tex, n=17, sec=d.ROUND(7), sharp=180, room=0.8))
    line = ink.spline(TAIL, 80)
    for i in range(58, 80, 2):  # the tassel: a flat flag in two rows, pale at the root, dark to the tip
        way, f = unit(line[i] - line[i - 1]), (i - 58) / 21
        g0 = unit(np.cross(way, V(0.45, 0, 1)))
        for j in (-1, 1):
            g = rot(way, rng.uniform(-9, 9)) @ g0 * j
            long = 0.24 * math.sin(math.pi * (0.10 + 0.62 * f)) ** 0.8 * rng.uniform(0.92, 1.1) + 0.035
            end = line[i] + unit(g * (1 - 0.75 * f) + way * (0.7 + 1.2 * f)) * long
            parts += u.named("tassel", blade(rig, "tail4", [line[i], ink.lerp(line[i], end, 0.5) + g * 0.015, end], 0.048, 0.013, np.cross(way, g), brown if f > 0.2 else creamtip, 0.8))
    d.finish(ID, folder, rig, parts, None, HEIGHT, paint)


# Poses -------------------------------------------------------------------------------------------------------------------------

LEGS = {s: ((f"thigh_{s}", f"shin_{s}", f"foot_{s}"), q[:3], V(0.35 if s == "l" else -0.35, 0.1, 1)) for s, q in LEG.items()}


def heel(s, degrees, by=(0, 0, 0)):
    """Goal of the ankle when the foot tips over its toes (positive: heel up), the toes moved by `by`."""
    q, r = LEG[s], rot(X, degrees)
    return q[3] + r @ (q[2] - q[3]) - q[2] + A(by, float), r


def legs(pose, trunk, shift, left, right):
    t, m_ = u.stance("body", ABOUT, trunk, shift, LEGS, {"l": heel("l", *left), "r": heel("r", *right)}, SIZE)
    t.update({"toes_l": r_((X, -left[0])), "toes_r": r_((X, -right[0]))})
    return t, m_


def roll(s, degrees, tilt, back_, out=0):
    """Rims of a sail rolled in by `degrees` to a tube, the ear turned by `tilt` about its own axis and laid back by `back_`."""
    _, _, axis, across, _ = SAIL[s]
    sg = 1 if s == "l" else -1
    left = d.turns(rot(axis, -degrees))  # the rim on the side of +across
    right = d.turns(rot(axis, degrees))
    return {f"rimout_{s}": left if sg > 0 else right, f"rimin_{s}": right if sg > 0 else left, f"ear_{s}": d.turns(rot(X, -back_) @ rot(Z, -sg * out) @ rot(axis, tilt))}


up_t, up_m = legs("curious", turn((X, -12)), (0, 0.13, -0.02), (16,), (16,))
low_t, low_m = legs("shy", turn((X, 26)), (0, -0.27, -0.06), (-20,), (-20,))
go_t, go_m = legs("step", turn((X, 24)), (0, 0.06, 0.14), (-14, (0, 0.20, 0.34)), (24, (0, 0, -0.10)))
POSES = {
    "rest": {"head": r_((Y, 4)), "tail2": r_((X, 1))},
    "curious": {**up_t, "chest": r_((X, 4)), "head": r_((X, 10), (Z, 14), (Y, 6)), **roll("l", -8, 8, -6, 4), **roll("r", -8, 52, -6, 4), "arm_l": r_((X, -42), (Z, 20)), "paw_l": r_((X, -22)), "arm_r": r_((X, 8)),
                "tail1": r_((X, 14)), "tail2": r_((X, 22)), "tail3": r_((X, 10), (Z, 24)), "tail4": r_((Z, 44)), **u.shut(WHERE, -12)},
    "shy": {**low_t, "chest": r_((X, 12)), "head": r_((X, -22), (Y, 30)), **roll("l", 74, 0, 86, 8), **roll("r", 74, 40, 86, 8), "arm_l": r_((X, 14)), "arm_r": r_((X, 14)),
            "tail1": r_((Y, -24), (X, -4)), "tail2": r_((Y, -42), (X, 8)), "tail3": r_((Y, -30)), "tail4": r_((Y, -24)), **u.shut(WHERE, 28, 24)},
    "step": {**go_t, "chest": r_((X, 4)), "head": r_((X, -22)), **roll("l", 10, 0, 34), **roll("r", 10, 30, 34), "arm_l": r_((X, -20)), "arm_r": r_((X, 10)), "tail1": r_((X, 4)), "tail2": r_((X, 18)), "tail3": r_((X, 12)), **u.shut(WHERE, -4)},
}
MOVES = {"curious": up_m, "shy": low_m, "step": go_m}


def rig_of(folder):
    d.write_rig(ID, folder, {b[0]: b[3] for b in BONES}, POSES, MOVES, u.shut(WHERE, 104), ("toes_l", "toes_r"))


if __name__ == "__main__":
    u.run(ID, build, rig_of, (0.1, 1.12, -0.3), 1.75, (0, 1.3, 0.25, 0.5, 30, 6))
